//! Places the kit's modules and writes the world.
use crate::{
    check::{building_file, floor_file, room_file, Block, Problems, CAMPUS, CORRIDORS, PRESENTATION},
    describe::{Building, Floor, Lamps, Part, Placed, Room, Source, UsePart, Window},
};
use anyhow::{ensure, Context, Result};
use glam::{Quat, Vec3};
use school_schema::{
    distance, Area, Baked, Clock, Collider, Daylight, Distant, Interact, Lamp, LampGroup, Level, Look, Map, MapBuilding, Place, Pose, Probe, ProbeKind, Shot,
    Site, Use, Water, CAMERA, CAPABILITY, HUM, INTERACT, LIT, PROBE, SITE, SKY, STEPS, SUN, SYSTEM, WADING,
};
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};

/// The outer faces of a building, in metres north of its inner south wall.
const SOUTH: f32 = -0.18;
const NORTH: f32 = 10.18;
/// Where the files of site/materials.json are in the pack.
pub const SHADERS: &str = "shaders";
/// Lamps up to this far from somebody's head, in metres, must all be able to shine at once.
const SPILL: f32 = 6.0;
/// How far into the walls around it a light shines, so that its end does not show on them. Less than
/// half of the thinnest wall, or it would draw a line in the next room.
const WALL: f32 = 0.05;
/// Behind the wall of the corridor's windows.
const CORRIDOR: f32 = -10.0;

/// Opposite corners.
type Box3 = [[f32; 3]; 2];

/// The box around two.
fn both([a, b]: Box3, [c, d]: Box3) -> Box3 {
    [round(Vec3::from(a).min(c.into())), round(Vec3::from(b).max(d.into()))]
}

/// The box of a light that ends in the walls around a box in the world: half its size and its
/// middle, along the axes of the light.
fn clip(at: [f32; 3], turn: Quat, [min, max]: Box3) -> [[f32; 3]; 2] {
    let (min, max, back) = (Vec3::from(min) - WALL, Vec3::from(max) + WALL, turn.inverse());
    [round((back * ((max - min) / 2.0)).abs()), round(back * ((min + max) / 2.0 - Vec3::from(at)))]
}

pub struct Built {
    pub world: Value,
    pub manifest: Value,
    pub site: Site,
    /// Id and mesh of everything that is drawn.
    pub placed: Vec<(String, String)>,
}

/// Where in the descriptions something comes from.
#[derive(Clone)]
struct Origin {
    file: String,
    field: String,
}

/// Where something stands in the world.
#[derive(Clone, Copy)]
struct Frame {
    at: Vec3,
    turn: Quat,
}

impl Frame {
    fn new(at: [f32; 3], yaw: f32) -> Self {
        Self {
            at: at.into(),
            turn: Quat::from_rotation_y(yaw.to_radians()),
        }
    }
    fn child(self, at: [f32; 3], yaw: f32) -> Self {
        Self {
            at: self.at + self.turn * Vec3::from(at),
            turn: self.turn * Quat::from_rotation_y(yaw.to_radians()),
        }
    }
    fn point(self, p: [f32; 3]) -> [f32; 3] {
        round(self.at + self.turn * Vec3::from(p))
    }
    fn transform(self) -> Value {
        json!({"position": round(self.at), "rotation": self.rotation()})
    }
    fn rotation(self) -> [f32; 4] {
        self.turn.to_array().map(tidy)
    }
    fn pose(self, pose: &Pose) -> Pose {
        let turned = self.turn * Quat::from_rotation_y(-pose.yaw.to_radians()) * Vec3::NEG_Z;
        let yaw = tidy(turned.x.atan2(-turned.z).to_degrees());
        Pose { at: self.point(pose.at), yaw, pitch: pose.pitch }
    }
    /// The upright box around a box that may be turned by right angles.
    fn around(self, [a, b]: [[f32; 3]; 2]) -> [[f32; 3]; 2] {
        let (a, b) = (Vec3::from(self.point(a)), Vec3::from(self.point(b)));
        [round(a.min(b)), round(a.max(b))]
    }
    fn look(self, look: &Look) -> Look {
        Look { eye: self.point(look.eye), target: self.point(look.target) }
    }
}

fn tidy(v: f32) -> f32 {
    // `+ 0.0` turns -0 into 0.
    (v * 1e5).round() / 1e5 + 0.0
}
fn round(v: Vec3) -> [f32; 3] {
    v.to_array().map(tidy)
}

/// Where a room's probe counts: up to the middle of its floor and ceiling.
fn hollow([width, height, depth]: [f32; 3]) -> Box3 {
    [[0.0, -0.25, -depth - 0.05], [width, height + 0.25, 0.05]]
}

/// Where the picture for a room's probe is taken: at the height of eyes, in a hall above them.
fn eye_of([w, h, d]: [f32; 3]) -> [f32; 3] {
    [w / 2.0, (h * 0.4).max(1.7), -d / 2.0]
}

struct Composer<'a> {
    source: &'a Source,
    entities: Vec<Value>,
    ids: BTreeSet<String>,
    placed: Vec<(String, String)>,
    site: Site,
    groups: BTreeMap<String, LampGroup>,
    /// Entities whose material knows the light of lamps, each with a group that may light them.
    shaded: Vec<(String, String)>,
    /// Whose collider each of `site.colliders` is.
    owners: Vec<String>,
    /// Everything that can be used: its id, the space that must be free for that, and what goes
    /// wrong if it is not.
    free: Vec<(String, Block, &'static str, Origin)>,
    /// Where each place and area comes from.
    origins: BTreeMap<String, Origin>,
    rooms: BTreeMap<String, (Frame, &'a Room, String)>,
    /// The windows of the storey that is being filled.
    windows: Vec<Glass>,
    /// `render.lightmap` of entities that are not there yet.
    lit: BTreeMap<String, Value>,
}

/// What lights a thing: a kind of room (or "corridor") and the groups of lamps there.
#[derive(Clone, Copy)]
struct Lit<'s> {
    kind: &'s str,
    own: Option<&'s str>,
    corridor: Option<&'s str>,
    /// On the last storey, where some things have a light of their own.
    top: bool,
}

/// Windows from the first to the last metre of a storey, and the rooms behind them.
struct Glass {
    light: String,
    window: Window,
    glass: [f32; 2],
    rooms: [f32; 2],
    /// To the corridor.
    open: bool,
}

/// A room that is to be placed.
struct Entry<'a> {
    id: &'a str,
    /// A file in kit/rooms.
    kind: &'a str,
    /// Instead of that of its kind.
    name: Option<&'a str>,
    /// Where the storey's description names it.
    field: String,
    /// Where it begins on its storey, if that is a row of bays.
    x: Option<f32>,
    /// Where light gets from it, in the world: it, and what lies open to it.
    reach: Box3,
    /// `Area.shade`.
    shade: Option<Box3>,
}

/// A storey while it is filled with rooms.
#[derive(Clone, Copy)]
struct Storey<'a> {
    id: &'a str,
    file: &'a str,
    /// The lamps that shine into its rooms besides their own.
    corridor: Option<&'a str>,
    /// Counted from 0, and how many there are for the stairs: an open roof is one of them.
    level: usize,
    levels: usize,
}

/// Places everything, and adds to `problems` what only shows in place.
pub fn compose(source: &Source, problems: &mut Problems) -> Result<Built> {
    let p = &source.presentation;
    let mut c = Composer {
        source,
        entities: vec![],
        ids: BTreeSet::new(),
        placed: vec![],
        site: Site {
            title: source.campus.title.clone(),
            spawn: p.spawn,
            areas: vec![],
            places: vec![],
            map: Map::default(),
            colliders: vec![],
            lamps: vec![],
            daylights: vec![],
            distant: vec![],
            probes: vec![],
            baked: vec![],
            clocks: vec![],
            waters: vec![],
            times: p.times.clone(),
            tour: vec![],
            lamp_budget: p.lamp_budget,
            daylight_budget: p.daylight_budget,
        },
        groups: BTreeMap::new(),
        shaded: vec![],
        owners: vec![],
        free: vec![],
        origins: BTreeMap::new(),
        rooms: BTreeMap::new(),
        windows: vec![],
        lit: BTreeMap::new(),
    };
    for (n, part) in source.campus.ground.iter().enumerate() {
        c.part(format!("ground/{}-{n}", part.mesh), None, part, &part.mesh, Frame::new([0.0; 3], 0.0))?;
    }
    for mesh in &source.campus.backdrop {
        c.place(format!("backdrop/{mesh}"), mesh, Frame::new([0.0; 3], 0.0), false)?;
    }
    if let Some(mesh) = &source.campus.sky {
        let visual = c.mesh(SKY, mesh, false)?;
        c.entity(SKY.into(), json!({"core.transform": Frame::new([0.0; 3], 0.0).transform(), "render.static_mesh": visual}))?;
    }
    for (placed, (building, floors)) in source.campus.buildings.iter().zip(&source.buildings) {
        if building.spaces.is_empty() {
            c.building(placed, building, floors)?;
        } else {
            c.spaces(placed, building)?;
        }
    }
    c.tour();
    c.map();
    // A roof has no corridor, and the head of the stairs may be without lamps.
    for probe in &mut c.site.probes {
        probe.lamps.retain(|g| c.groups.contains_key(g));
    }
    for (id, group) in std::mem::take(&mut c.shaded) {
        if let Some(group) = c.groups.get_mut(&group) {
            group.shaded.push(id);
        }
    }
    let groups = &c.groups;
    c.site.baked.retain(|b| b.lamps.iter().all(|g| groups.contains_key(g)));
    c.site.lamps = std::mem::take(&mut c.groups).into_values().collect();
    c.examine(problems);
    c.finish()
}

impl<'a> Composer<'a> {
    fn entity(&mut self, id: String, components: Value) -> Result<()> {
        ensure!(self.ids.insert(id.clone()), "two entities are called {id}");
        let mut components = components;
        if let Some(light) = self.lit.remove(&id) {
            components["render.lightmap"] = light;
        }
        let mesh = components.pointer("/render.static_mesh/mesh").and_then(Value::as_str).map(str::to_owned);
        if let Some(mesh) = mesh.filter(|m| self.source.materials.contains_key(m)) {
            components["render.material"] = json!({"id": mesh});
        }
        self.entities.push(json!({"id": id, "components": components}));
        Ok(())
    }

    fn mesh(&mut self, id: &str, mesh: &str, shadow: bool) -> Result<Value> {
        ensure!(self.source.kit.modules.contains_key(mesh), "the kit has no module {mesh}");
        self.placed.push((id.to_owned(), mesh.to_owned()));
        Ok(json!({"mesh": mesh, "cast_shadow": shadow}))
    }

    /// The light of the lamps on an entity that is about to be made: on what is at `place` of a room
    /// or corridor.
    fn light_of(&mut self, id: String, by: Lit, place: &str) {
        let room = self.source.light.rooms.get(by.kind);
        let top = room.filter(|_| by.top).and_then(|r| r.get(&format!("{place}/top")));
        if let Some(lit) = top.or_else(|| room?.get(place)) {
            let shining = [(by.corridor, &lit.corridor), (by.own, &lit.own)];
            let (lamps, layers): (Vec<_>, Vec<_>) = shining.into_iter().filter_map(|(g, l)| Some((g?.to_owned(), l.as_ref()?))).unzip();
            self.lit.insert(id.clone(), json!({"map": lit.sky.map, "scale_offset": lit.sky.scale_offset, "layers": layers}));
            self.site.baked.push(Baked { entity: id, lamps });
        }
    }

    /// The same for an entity with a shader of our own, which has no picture of the light.
    fn shade(&mut self, id: &str, mesh: &str, lamps: [Option<&str>; 2]) {
        if self.source.materials.get(mesh).is_some_and(|m| !m.lit.is_empty()) {
            self.shaded.extend(lamps.into_iter().flatten().map(|group| (id.to_owned(), group.to_owned())));
        }
    }

    /// A module with its colliders.
    fn place(&mut self, id: String, mesh: &str, frame: Frame, shadow: bool) -> Result<()> {
        let visual = self.mesh(&id, mesh, shadow)?;
        if mesh.starts_with("tree.") {
            let [x, _, z] = frame.point([0.0; 3]);
            self.site.map.trees.push([x, z]);
        }
        for solid in &self.source.kit.modules[mesh].colliders {
            let turn = frame.turn * Quat::from_rotation_x(solid.pitch.to_radians());
            self.owners.push(id.clone());
            self.site.colliders.push(Collider {
                center: frame.point(solid.center),
                half: solid.half,
                rotation: (!turn.is_near_identity()).then(|| turn.to_array().map(tidy)),
            });
        }
        for (n, dial) in self.source.kit.modules[mesh].clocks.iter().enumerate() {
            let at = frame.child(dial.at, dial.yaw);
            let [hour, minute] = ["hour", "minute"].map(|hand| (format!("{id}/clock-{n}-{hand}"), format!("{}.{hand}", dial.hands)));
            for (id, mesh) in [&hour, &minute] {
                let visual = self.mesh(id, mesh, false)?;
                self.entity(id.clone(), json!({"core.transform": at.transform(), "render.static_mesh": visual}))?;
            }
            self.site.clocks.push(Clock { hour: hour.0, minute: minute.0 });
        }
        self.entity(
            id,
            json!({"core.transform": frame.transform(), "render.static_mesh": visual}),
        )
    }

    fn building(&mut self, placed: &Placed, building: &'a Building, floors: &'a [Floor]) -> Result<()> {
        let (bay, storey) = (self.source.kit.bay, self.source.kit.storey);
        let base = Frame::new(placed.at, placed.yaw);
        let levels = floors.len() + usize::from(building.roof.is_some());
        let ends = |c: &mut Self, of: &str, kind: &str, frame: Frame, length: f32| -> Result<()> {
            for (end, x) in [("west", 0.0), ("east", length)] {
                let id = if kind == "end" { format!("{of}/end-{end}") } else { format!("{of}/{kind}/{end}") };
                let mesh = format!("{kind}.{end}");
                if kind == "end" {
                    c.light_of(id.clone(), Lit { kind: "corridor", own: None, corridor: Some(&format!("{of}/corridor")), top: false }, &mesh);
                }
                c.place(id, &mesh, frame.child([x, 0.0, 0.0], 0.0), true)?;
            }
            Ok(())
        };
        let mut length = 0.0;
        for (level, (floor, name)) in floors.iter().zip(&building.floors).enumerate() {
            let frame = base.child([0.0, level as f32 * storey, 0.0], 0.0);
            let bays = self.source.width(floor);
            length = bays as f32 * bay;
            self.floor(frame, floor, &floor_file(name), level, levels)?;
            if level == 0 {
                for i in 0..bays {
                    let at = frame.child([i as f32 * bay, 0.0, 0.0], 0.0);
                    self.place(format!("{}/base/{i}", building.id), "base.bay", at, true)?;
                }
                ends(self, &building.id, "base", frame, length)?;
            }
            ends(self, &floor.id, "end", frame, length)?;
        }
        let top = floors.last().context("a building without floors")?;
        let frame = base.child([0.0, floors.len() as f32 * storey, 0.0], 0.0);
        ends(self, &building.id, "roof", frame, length)?;
        let file = floor_file(building.floors.last().map_or("", String::as_str));
        let id = building.roof.as_ref().map_or("", |r| &r.id);
        let corridor = format!("{id}/corridor");
        let on = Storey { id, file: &file, corridor: Some(&corridor), level: floors.len(), levels };
        if building.roof.is_some() {
            let exits: Vec<bool> = top.bays.iter().map(|b| self.source.rooms[&b.room].roof.is_some()).collect();
            for (end, x, out) in [("west", 0.0, exits.first()), ("east", length, exits.last())] {
                // The house of the stairs stands at the edge itself.
                let (mesh, from) = if out == Some(&true) { ("roof.fence.side", NORTH - 2.5) } else { ("roof.fence.end", SOUTH) };
                let x = if end == "west" { -0.12 } else { x + 0.12 };
                self.place(format!("{id}/fence-{end}"), mesh, frame.child([x, 0.0, -from], 90.0), false)?;
            }
        }
        let mut first = 0;
        for (n, entry) in top.bays.iter().enumerate() {
            let room = &self.source.rooms[&entry.room];
            let at = frame.child([first as f32 * bay, 0.0, 0.0], 0.0);
            if let (Some(_), Some(exit)) = (&building.roof, &room.roof) {
                self.room(self.bay(entry, n, room, at, first as f32 * bay), room, at, on)?;
                let id = format!("{id}/{}", entry.id);
                let by = Lit { kind: &entry.room, own: None, corridor: Some(&corridor), top: true };
                self.light_of(format!("{id}/{}", exit.mesh), by, "roof");
                self.place(format!("{id}/{}", exit.mesh), &exit.mesh, at, true)?;
                for (k, part) in exit.uses.iter().enumerate() {
                    let from = Origin { file: room_file(&entry.room), field: format!("roof.use[{k}]") };
                    self.light_of(format!("{id}/{}", part.id), by, &format!("roof/{}", part.id));
                    self.usable(&id, &id, Some(&corridor), part, at, from)?;
                }
                if let (Some(roof), false) = (&building.roof, self.origins.contains_key(on.id)) {
                    let from = Origin { file: room_file(&entry.room), field: "roof.arrive".into() };
                    self.stop(&roof.id, &roof.name, at.pose(&exit.arrive), from);
                }
            } else {
                for i in first..first + room.bays {
                    let at = frame.child([i as f32 * bay, 0.0, 0.0], 0.0);
                    self.place(format!("{}/roof/{i}", building.id), "roof.bay", at, true)?;
                    if building.roof.is_some() {
                        self.place(format!("{id}/fence-south-{i}"), "roof.fence", at.child([0.0, 0.0, 0.02 - SOUTH], 0.0), false)?;
                    }
                }
            }
            for i in (first..first + room.bays).filter(|_| building.roof.is_some()) {
                let at = frame.child([i as f32 * bay, 0.0, -0.02 - NORTH], 0.0);
                self.place(format!("{id}/fence-north-{i}"), "roof.fence", at, false)?;
            }
            first += room.bays;
        }
        self.daylights(id, frame)?;
        if let Some(roof) = &building.roof {
            for (n, part) in roof.parts.iter().enumerate() {
                let name = format!("{}/{}-{n}", roof.id, part.mesh);
                self.part(name, None, part, &part.mesh, frame)?;
            }
            self.area(&roof.id, &roof.name, "roof", &roof.id, frame, [0.0, -0.3, -10.2], [length, 3.4, 0.2], None);
        }
        Ok(())
    }

    /// Rooms that stand freely in a building.
    fn spaces(&mut self, placed: &Placed, building: &'a Building) -> Result<()> {
        let source = self.source;
        let (base, file) = (Frame::new(placed.at, placed.yaw), building_file(&placed.file));
        for (n, part) in building.parts.iter().enumerate() {
            self.part(format!("{}/{}-{n}", building.id, part.mesh), None, part, &part.mesh, base)?;
        }
        let kit = &source.kit;
        let boxes = building.spaces.iter().map(|s| {
            let [w, h, d] = source.rooms[&s.room].extent(kit.bay);
            (s.id.as_str(), base.child(s.at, s.yaw).around([[0.0, 0.0, -d], [w, h, 0.0]]))
        });
        let boxes: BTreeMap<&str, Box3> = boxes.collect();
        // The large rooms are seen through the doors of the small ones.
        let indoors = || building.spaces.iter().filter(|s| !source.rooms[&s.room].outside);
        let all = indoors().map(|s| boxes[s.id.as_str()]).reduce(both);
        for (i, space) in building.spaces.iter().enumerate() {
            let room = &source.rooms[&space.room];
            let corridor = space.beside.as_ref().map(|b| format!("{}/{b}", building.id));
            let on = Storey { id: &building.id, file: &file, corridor: corridor.as_deref(), level: 0, levels: 1 };
            let own = boxes[space.id.as_str()];
            let entry = Entry {
                id: &space.id,
                kind: &space.room,
                name: space.name.as_deref(),
                field: format!("spaces[{i}]"),
                x: None,
                reach: space.beside.as_ref().filter(|_| room.open).map_or(own, |b| both(own, boxes[b.as_str()])),
                shade: all.filter(|_| !room.outside),
            };
            self.room(entry, room, base.child(space.at, space.yaw), on)?;
        }
        // The one that is always there is that of the largest room. A box around all rooms would
        // also hold what is outdoors: the walls above the low ones.
        let area = |s: &&crate::describe::Space| {
            let [w, _, d] = source.rooms[&s.room].extent(kit.bay);
            (w * d) as i32
        };
        let Some(largest) = indoors().max_by_key(area) else { return Ok(()) };
        let id = format!("{}/{}", building.id, largest.id);
        let lamps = if self.groups.contains_key(&id) { vec![id] } else { vec![] };
        let (frame, size) = (base.child(largest.at, largest.yaw), source.rooms[&largest.room].extent(kit.bay));
        self.probe(format!("{}/all", building.id), &building.id, ProbeKind::Storey, frame, eye_of(size), hollow(size), lamps);
        Ok(())
    }

    /// A room of a storey that is a row of them.
    fn bay<'b>(&self, bay: &'b crate::describe::Bay, n: usize, room: &Room, at: Frame, x: f32) -> Entry<'b> {
        let [w, h, d] = room.extent(self.source.kit.bay);
        let reach = at.around([[0.0, 0.0, if room.open { CORRIDOR } else { -d }], [w, h, 0.0]]);
        let shade = Some(at.around([[0.0, 0.0, -d], [w, h, 0.0]]));
        Entry { id: &bay.id, kind: &bay.room, name: None, field: format!("bays[{n}]"), x: Some(x), reach, shade }
    }

    /// Something that stands somewhere, with its stand-in for the distance: that from `space`, or
    /// from the thing itself.
    fn part(&mut self, name: String, space: Option<[[f32; 3]; 2]>, part: &Part, mesh: &str, frame: Frame) -> Result<()> {
        let place = frame.child(part.at, part.yaw);
        if let Some([w, h, d]) = part.solid {
            self.owners.push(name.clone());
            self.site.colliders.push(Collider {
                center: place.point([w / 2.0, h / 2.0, 0.0]),
                half: [w / 2.0, h / 2.0, d / 2.0],
                rotation: (!place.turn.is_near_identity()).then(|| place.rotation()),
            });
        }
        if let Some(far) = &part.far {
            self.stand_in(&name, far, place, !part.small, part.reach, space.map(|s| frame.around(s)))?;
        }
        self.place(name, mesh, place, !part.small)
    }

    /// The simpler one that is shown further than `reach` from `space` or from itself.
    fn stand_in(&mut self, near: &str, mesh: &str, at: Frame, shadow: bool, reach: f32, space: Option<[[f32; 3]; 2]>) -> Result<()> {
        let far = format!("{near}-far");
        let visual = self.mesh(&far, mesh, shadow)?;
        self.entity(far.clone(), json!({"core.transform": at.transform(), "render.static_mesh": visual}))?;
        let itself = &self.source.kit.modules[mesh];
        let [min, max] = space.unwrap_or_else(|| at.around([itself.min, itself.max]));
        self.site.distant.push(Distant { near: near.to_owned(), far, reach, min, max });
        Ok(())
    }

    fn room(&mut self, entry: Entry, room: &'a Room, at: Frame, on: Storey) -> Result<()> {
        let id = format!("{}/{}", on.id, entry.id);
        let file = room_file(entry.kind);
        let [width, height, depth] = room.extent(self.source.kit.bay);
        let beyond = if room.open { 0.08 } else { 0.0 };
        let space = [[0.0, -0.3, -depth - beyond], [width, height, 0.0]];
        let own = room.lamps.as_ref().filter(|l| l.group.is_none()).map(|_| id.as_str());
        let by = Lit { kind: entry.kind, own, corridor: on.corridor, top: on.level + 1 == on.levels };
        for (n, part) in room.parts.iter().enumerate() {
            if !part.on.holds(on.level, on.levels) {
                continue;
            }
            let mesh = part.mesh_at(on.level);
            let name = format!("{id}/{mesh}-{n}");
            self.light_of(name.clone(), by, &format!("parts/{n}"));
            self.shade(&name, &mesh, [own, on.corridor]);
            if part.far.is_some() {
                self.light_of(format!("{name}-far"), by, &format!("parts/{n}/far"));
            }
            self.part(name, Some(space), part, &mesh, at)?;
        }
        for (i, window) in room.daylight.iter().enumerate() {
            let light = if i == 0 { format!("{id}/daylight") } else { format!("{id}/daylight-{i}") };
            if let Some(x) = entry.x {
                let (middle, half) = (x + window.at[0], window.size[0] / 2.0);
                let (glass, rooms) = ([middle - half, middle + half], [x, x + width]);
                self.windows.push(Glass { light, window: *window, glass, rooms, open: room.open });
            } else {
                self.daylight(light, on.id, window, at.child(window.at, window.yaw), window.size[0], at.around(space), entry.reach);
            }
        }
        for (i, facade) in (0..room.bays).filter_map(|i| Some((i, room.facade.as_ref()?))) {
            let place = at.child([i as f32 * self.source.kit.bay, 0.0, 0.0], 0.0);
            self.light_of(format!("{id}/facade-{i}"), by, &format!("facade/{i}"));
            self.place(format!("{id}/facade-{i}"), facade, place, true)?;
        }
        if let (Some(text), Some(hang)) = (room.plate_of(entry.id), room.sign) {
            self.light_of(format!("{id}/sign"), by, "sign");
            self.place(format!("{id}/sign"), &format!("sign.{text}"), at.child(hang, 0.0), false)?;
        }
        if let Some(lamps) = &room.lamps {
            let group = on.corridor.filter(|_| lamps.group.is_some()).unwrap_or(&id);
            self.light_of(format!("{id}/lamps"), by, "lamps");
            self.fixture(&id, group, on.id, lamps, at)?;
            // At night light comes from pictures, and by day nobody sees that of a street lamp.
            if !room.outside {
                self.light(&id, group, lamps, at, None, entry.reach)?;
            }
        }
        for (i, part) in room.uses.iter().enumerate() {
            let from = Origin { file: file.clone(), field: format!("use[{i}]") };
            self.light_of(format!("{id}/{}", part.id), by, &part.id);
            self.usable(&id, &id, on.corridor, part, at, from)?;
        }
        if let Some(water) = &room.water {
            let [min, max] = at.around([water.from, water.to]);
            self.site.waters.push(Water { min, max });
        }
        let name = entry.name.map_or_else(|| room.title(entry.id), str::to_owned);
        self.area(&id, &name, entry.kind, on.id, at, space[0], space[1], entry.shade);
        // A probe holds the light of its room, so a closed room does not glow with the sky.
        if !room.outside {
            let lamps = by.own.into_iter().chain(on.corridor).map(str::to_owned).collect();
            let size = [width, height, depth];
            self.probe(id.clone(), on.id, ProbeKind::Room, at, eye_of(size), hollow(size), lamps);
        }
        self.origins.insert(format!("{id} lamps"), Origin { file: on.file.into(), field: entry.field });
        self.stop(&id, &name, at.pose(&room.arrive), Origin { file, field: "arrive".into() });
        self.rooms.insert(id, (at, room, name));
        Ok(())
    }

    fn stop(&mut self, id: &str, name: &str, pose: Pose, from: Origin) {
        self.site.places.push(Place { id: id.into(), name: name.into(), pose });
        self.origins.insert(id.into(), from);
    }

    fn floor(&mut self, frame: Frame, floor: &'a Floor, file: &str, level: usize, levels: usize) -> Result<()> {
        let source = self.source;
        let bay = source.kit.bay;
        let corridor = format!("{}/corridor", floor.id);
        let on = Storey { id: &floor.id, file, corridor: Some(&corridor), level, levels };
        let mut first = 0;
        for (n, entry) in floor.bays.iter().enumerate() {
            let room = &source.rooms[&entry.room];
            let x = first as f32 * bay;
            let at = frame.child([x, 0.0, 0.0], 0.0);
            self.room(self.bay(entry, n, room, at, x), room, at, on)?;
            first += room.bays;
        }
        self.daylights(&floor.id, frame)?;
        let lamps = &source.corridors.lamps;
        for i in 0..first {
            let name = floor.corridor.get(&i).map_or("window", String::as_str);
            let kind = source.corridors.kinds.get(name);
            let kind = kind.with_context(|| format!("no corridor kind {name}"))?;
            let at = frame.child([i as f32 * bay, 0.0, 0.0], 0.0);
            let id = format!("{corridor}/{i}");
            let by = Lit { kind: "corridor", own: None, corridor: Some(&corridor), top: false };
            self.light_of(id.clone(), by, name);
            self.light_of(format!("{id}/lamps"), by, &format!("{name}/lamps"));
            self.place(id.clone(), &kind.mesh, at, true)?;
            self.fixture(&id, &corridor, &floor.id, lamps, at)?;
            for (k, part) in kind.uses.iter().enumerate() {
                let from = Origin { file: CORRIDORS.into(), field: format!("kinds.{name}.use[{k}]") };
                self.light_of(format!("{id}/{}", part.id), by, &format!("{name}/{}", part.id));
                self.usable(&id, &corridor, Some(&corridor), part, at, from)?;
            }
        }
        let length = first as f32 * bay;
        // The lamps of a corridor are one long light, or a long one would need more than there are.
        // Some of the rooms beside it are open, so it does not end at their walls.
        let reach = frame.around([[0.0, 0.0, CORRIDOR], [length, 3.4, 0.0]]);
        self.light(&corridor, &corridor, lamps, frame.child([(length - bay) / 2.0, 0.0, 0.0], 0.0), Some(length - bay), reach)?;
        if let Some(window) = &source.corridors.daylight {
            let [x, y, z] = window.at;
            let at = frame.child([length / 2.0 + x, y, z], 180.0);
            let hall = frame.around([[0.0, -0.3, CORRIDOR], [length, 3.4, -7.5]]);
            self.daylight(format!("{corridor}/daylight"), &floor.id, window, at, length - bay + window.size[0], hall, reach);
        }
        let name = format!("{} 走廊", floor.name);
        self.area(&corridor, &name, "corridor", &floor.id, frame, [0.0, -0.3, -10.0], [length, 3.4, -7.5], None);
        self.origins.insert(format!("{corridor} lamps"), Origin { file: file.into(), field: "bays".into() });
        let middle = Pose { at: [length / 2.0, 0.0, -8.8], yaw: -90.0, pitch: 0.0 };
        self.stop(&corridor, &name, frame.pose(&middle), Origin { file: file.into(), field: "bays".into() });
        let hall = [[0.0, -0.1, -10.02], [length, 2.9, -7.56]];
        self.probe(corridor.clone(), &floor.id, ProbeKind::Corridor, frame, [length / 2.0, 1.4, -8.79], hall, vec![corridor.clone()]);
        // The one for all rooms is taken in the widest near the middle.
        let nearest = |x: f32| ((x - length / 2.0).abs() * 10.0) as i32;
        let mut first = 0;
        let mut rooms = vec![];
        for entry in &floor.bays {
            let room = &source.rooms[&entry.room];
            let middle = (first as f32 + room.bays as f32 / 2.0) * bay;
            rooms.push((room.open, -(room.bays as i32), nearest(middle), middle, entry));
            first += room.bays;
        }
        let (.., middle, entry) = rooms.into_iter().min_by_key(|r| (r.0, r.1, r.2)).context("a floor without rooms")?;
        let own = format!("{}/{}", floor.id, entry.id);
        let lamps = if self.groups.contains_key(&own) { own } else { corridor };
        let all = [[0.0, -0.25, -10.02], [length, 3.65, 0.05]];
        self.probe(format!("{}/all", floor.id), &floor.id, ProbeKind::Storey, frame, [middle, 1.7, -3.75], all, vec![lamps]);
        Ok(())
    }

    /// The windows of a storey: one light for those that are alike and next to each other.
    fn daylights(&mut self, floor: &str, frame: Frame) -> Result<()> {
        let mut runs: Vec<Glass> = vec![];
        for next in std::mem::take(&mut self.windows) {
            let alike = |g: &Glass| {
                let same = |a: f32, b: f32| (a - b).abs() < 1e-3;
                let (a, b) = (&g.window, &next.window);
                same(g.rooms[1], next.rooms[0])
                    && g.open == next.open
                    && [(a.at[1], b.at[1]), (a.at[2], b.at[2]), (a.size[1], b.size[1]), (a.range, b.range)].iter().all(|(a, b)| same(*a, *b))
            };
            match runs.last_mut().filter(|g| alike(g)) {
                Some(run) => (run.glass[1], run.rooms[1]) = (next.glass[1], next.rooms[1]),
                None => runs.push(next),
            }
        }
        for Glass { light, window, glass: [from, to], rooms: [west, east], open } in runs {
            let at = frame.child([(from + to) / 2.0, window.at[1], window.at[2]], 0.0);
            let rooms = |depth| frame.around([[west, -0.3, depth], [east, 3.4, 0.0]]);
            self.daylight(light, floor, &window, at, to - from, rooms(-7.5), rooms(if open { CORRIDOR } else { -7.5 }));
        }
        Ok(())
    }

    /// The plan of the campus: what the descriptions say belongs together.
    fn map(&mut self) {
        let source = self.source;
        let mut map = std::mem::take(&mut self.site.map);
        let mut outdoors = vec![];
        let mut level = |name: &str, areas: Vec<String>| {
            // "本館 1階": the building, then the storey.
            let (building, level) = name.split_once(' ').unwrap_or((name, ""));
            let level = Level { name: level.trim().to_owned(), areas };
            match map.buildings.iter_mut().find(|b| b.name == building) {
                Some(b) => b.levels.push(level),
                None => map.buildings.push(MapBuilding { name: building.to_owned(), levels: vec![level] }),
            }
        };
        let on = |floor: &str| self.site.areas.iter().filter(|a| a.floor == floor).map(|a| a.id.clone()).collect::<Vec<_>>();
        for (building, floors) in &source.buildings {
            for floor in floors {
                level(&floor.name, on(&floor.id));
            }
            if let Some(roof) = &building.roof {
                level(&roof.name, on(&roof.id));
            }
            let id = |s: &crate::describe::Space| format!("{}/{}", building.id, s.id);
            let outside = |s: &&crate::describe::Space| source.rooms[&s.room].outside;
            outdoors.extend(building.spaces.iter().filter(outside).map(id));
            let size = |s: &&crate::describe::Space| {
                let [w, _, d] = source.rooms[&s.room].extent(source.kit.bay);
                (w * d) as i32
            };
            // One without indoors is a part of the grounds.
            if let Some(largest) = building.spaces.iter().filter(|s| !outside(s)).max_by_key(size) {
                let name = building.name.as_ref().or(largest.name.as_ref()).unwrap_or(&source.rooms[&largest.room].name);
                level(name, building.spaces.iter().map(id).collect());
            }
        }
        let boxes = source.campus.ground.iter().filter_map(|g| Some((g, source.kit.modules.get(&g.mesh)?)));
        let boxes: Vec<_> = boxes.map(|(g, m)| (g, Frame::new(g.at, g.yaw).around([m.min, m.max]))).collect();
        let area = |[lo, hi]: &Box3| (hi[0] - lo[0]) * (hi[2] - lo[2]);
        if let Some((_, [lo, hi])) = boxes.iter().max_by(|a, b| area(&a.1).total_cmp(&area(&b.1))) {
            map.plot = [[lo[0], lo[2]], [hi[0], hi[2]]];
        }
        map.outdoors = outdoors;
        self.site.map = map;
    }

    /// The moves of the presentation, those of rooms put where the rooms are.
    fn tour(&mut self) {
        for stop in &self.source.presentation.tour {
            if let Some(view) = &stop.view {
                self.site.tour.push(view.clone());
            }
            let Some((at, room, name)) = stop.room.as_ref().and_then(|r| self.rooms.get(r)) else { continue };
            let shot = &room.shots[stop.shot % room.shots.len()];
            self.site.tour.push(Shot {
                name: name.clone(),
                from: at.look(&shot.from),
                to: at.look(&shot.to),
                seconds: shot.seconds,
                fov: shot.fov,
            });
        }
    }

    /// What only shows once everything stands in its place.
    fn examine(&self, problems: &mut Problems) {
        let solids: Vec<Block> = self.site.colliders.iter().map(Block::from).collect();
        let hit = |block: &Block| solids.iter().position(|s| s.meets(block)).map(|i| self.owners[i].as_str());
        for (id, space, otherwise, from) in &self.free {
            if let Some(what) = hit(space) {
                let why = format!("{what} is in the way of {id}: {otherwise}");
                problems.add(&from.file, format!("{}.at", from.field), why);
            }
        }
        let spawn = Origin { file: PRESENTATION.into(), field: "spawn".into() };
        let places = self.site.places.iter().map(|p| (p.id.as_str(), &p.pose, &self.origins[&p.id]));
        for (id, pose, from) in places.chain([("the start", &self.site.spawn, &spawn)]) {
            let body = |up: f32, half: Vec3| Block { center: Vec3::from(pose.at) + Vec3::Y * up, half, turn: Quat::IDENTITY };
            // Higher than a step, so that a sill below the feet does not count.
            if let Some(what) = hit(&body(0.9, Vec3::new(0.24, 0.7, 0.24))) {
                problems.add(&from.file, &from.field, format!("who arrives at {id} stands inside {what}"));
            } else if hit(&body(0.0, Vec3::new(0.1, 0.15, 0.1))).is_none() {
                problems.add(&from.file, &from.field, format!("who arrives at {id} falls: there is no floor"));
            }
        }
        for area in &self.site.areas {
            let Some(from) = self.origins.get(&format!("{} lamps", area.id)) else { continue };
            let lights: Vec<&Lamp> = self.site.lamps.iter().filter(|g| g.floor == area.floor).flat_map(|g| &g.lights).collect();
            let budget = self.site.lamp_budget;
            let steps = |i: usize| (0..).map(move |n| area.min[i] + n as f32).take_while(move |v| *v <= area.max[i]);
            let heads = steps(0).flat_map(|x| steps(2).map(move |z| [x, area.min[1] + 1.8, z]));
            let most = heads.map(|head| lights.iter().filter(|l| distance(head, l.min, l.max) <= SPILL).count()).max().unwrap_or(0);
            if most > budget {
                let why = format!(
                    "{most} lamps shine around somebody in {}, only {budget} can ({PRESENTATION}: lamp_budget): \
                     put fewer narrow rooms next to each other",
                    area.id
                );
                problems.add(&from.file, &from.field, why);
            }
        }
        self.plots(problems);
    }

    /// Buildings stand apart from each other and on the ground.
    fn plots(&self, problems: &mut Problems) {
        let kit = &self.source.kit;
        // Which building it is, where that is said, and the ground it takes.
        let plots: Vec<(usize, String, String, Block)> = self
            .source
            .campus
            .buildings
            .iter()
            .zip(&self.source.buildings)
            .enumerate()
            .flat_map(|(i, (placed, (building, floors)))| {
                let at = Frame::new(placed.at, placed.yaw);
                let whole = floors.first().map(|f| {
                    let length = self.source.width(f) as f32 * kit.bay;
                    let center = at.point([length / 2.0, 0.0, -5.0]).into();
                    let half = Vec3::new(length / 2.0 + 0.2, 1000.0, 5.7);
                    (i, CAMPUS.to_owned(), format!("buildings[{i}].at"), Block { center, half, turn: at.turn })
                });
                let spaces = building.spaces.iter().enumerate().map(move |(k, space)| {
                    let [w, h, d] = self.source.rooms[&space.room].extent(kit.bay);
                    let at = at.child(space.at, space.yaw);
                    let (center, half) = (at.point([w / 2.0, h / 2.0, -d / 2.0]).into(), Vec3::new(w, h, d) / 2.0);
                    (i, building_file(&placed.file), format!("spaces[{k}].at"), Block { center, half, turn: at.turn })
                });
                whole.into_iter().chain(spaces)
            })
            .collect();
        let ground = self.source.campus.ground.iter().filter_map(|g| Some((g, kit.modules.get(&g.mesh)?)));
        let ground = ground.map(|(g, m)| Frame::new(g.at, g.yaw).around([m.min, m.max]));
        // The largest thing on the list is what all others stand on; a crown may hang over the wall.
        let area = |[lo, hi]: &Box3| (hi[0] - lo[0]) * (hi[2] - lo[2]);
        let ground = ground.max_by(|a, b| area(a).total_cmp(&area(b)));
        for (n, (i, file, field, plot)) in plots.iter().enumerate() {
            for (k, other_file, other_field, other) in &plots[n + 1..] {
                if plot.meets(other) {
                    let (what, whose) = if k == i { ("room", field.trim_end_matches(".at").to_owned()) } else { ("building", format!("buildings[{i}]")) };
                    problems.add(other_file, other_field, format!("the {what} stands in {whose}"));
                }
            }
            let corners = [(-1.0, -1.0), (-1.0, 1.0), (1.0, -1.0), (1.0, 1.0)];
            let on_ground = corners.iter().all(|(x, z)| {
                let c = plot.center + plot.turn * Vec3::new(x * plot.half.x, 0.0, z * plot.half.z);
                ground.iter().any(|[lo, hi]: &Box3| (lo[0]..=hi[0]).contains(&c.x) && (lo[2]..=hi[2]).contains(&c.z))
            });
            if !on_ground {
                problems.add(file, field, "a corner of the building is outside the plot");
            }
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn area(&mut self, id: &str, name: &str, kind: &str, floor: &str, frame: Frame, a: [f32; 3], b: [f32; 3], shade: Option<Box3>) {
        let [min, max] = frame.around([a, b]);
        self.site.areas.push(Area {
            id: id.to_owned(),
            name: name.to_owned(),
            kind: kind.to_owned(),
            floor: floor.to_owned(),
            min,
            max,
            shade,
        });
    }

    #[allow(clippy::too_many_arguments)]
    fn probe(&mut self, id: String, floor: &str, kind: ProbeKind, frame: Frame, at: [f32; 3], space: [[f32; 3]; 2], lamps: Vec<String>) {
        let [min, max] = frame.around(space);
        self.site.probes.push(Probe { id, floor: floor.to_owned(), kind, at: frame.point(at), min, max, lamps });
    }

    /// What hangs from the ceiling, dark and lit.
    fn fixture(&mut self, id: &str, group: &str, floor: &str, lamps: &Lamps, at: Frame) -> Result<()> {
        self.place(format!("{id}/lamps"), &lamps.fixture, at, false)?;
        let lit = format!("{id}/lamps-lit");
        let visual = self.mesh(&lit, &format!("{}.lit", lamps.fixture), false)?;
        self.entity(
            lit.clone(),
            json!({"core.transform": at.transform(), "render.static_mesh": visual}),
        )?;
        let group = group.to_owned();
        let new = || LampGroup { id: group.clone(), floor: floor.to_owned(), lights: vec![], lit: vec![], shaded: vec![] };
        self.groups.entry(group.clone()).or_insert_with(new).lit.push(lit);
        Ok(())
    }

    /// What shines, for the fixtures of a group that is there already; `longer` than described by so
    /// much, and as far as `reach`.
    fn light(&mut self, id: &str, group: &str, lamps: &Lamps, at: Frame, longer: Option<f32>, reach: Box3) -> Result<()> {
        for (n, l) in lamps.light.iter().enumerate() {
            let width = l.size[0] + longer.unwrap_or(0.0);
            let ([x, y, z], [w, d]) = (l.at, [width / 2.0, l.size[1] / 2.0]);
            let id = if n == 0 { format!("{id}/light") } else { format!("{id}/light-{n}") };
            let [min, max] = at.around([[x - w, y, z - d], [x + w, y, z + d]]);
            let group = self.groups.get_mut(group).with_context(|| format!("{id} belongs to no lamps"))?;
            let (at, turn) = (at.point(l.at), at.turn * Quat::from_rotation_x(-std::f32::consts::FRAC_PI_2));
            let [half, offset] = clip(at, turn, reach);
            group.lights.push(Lamp {
                id, at, rotation: turn.to_array().map(tidy), size: [width, l.size[1]], color: [1.0, 0.95, 0.86],
                intensity: l.intensity, range: l.range, half, offset, min, max,
            });
        }
        Ok(())
    }

    /// The plugin gives it the colour and strength of the time of day.
    #[allow(clippy::too_many_arguments)]
    fn daylight(&mut self, id: String, floor: &str, window: &Window, at: Frame, width: f32, [min, max]: Box3, reach: Box3) {
        let [half, offset] = clip(round(at.at), at.turn, reach);
        let light = Lamp {
            id, at: round(at.at), rotation: at.turn.to_array().map(tidy), size: [width, window.size[1]], color: [1.0; 3],
            intensity: 1.0, range: window.range, half, offset, min, max,
        };
        self.site.daylights.push(Daylight { light, floor: floor.to_owned() });
    }

    fn usable(&mut self, id: &str, own: &str, corridor: Option<&str>, part: &UsePart, at: Frame, from: Origin) -> Result<()> {
        let id = format!("{id}/{}", part.id);
        let at = at.child(part.at, part.yaw);
        let action = match &part.action {
            Use::Switch { group } => Use::Switch {
                group: match group.as_str() {
                    "self" => own.to_owned(),
                    "corridor" => corridor.with_context(|| format!("{}: there is no corridor", part.id))?.to_owned(),
                    other => anyhow::bail!("{}: unknown lamp group {other}", part.id),
                },
            },
            Use::Flow { stream, hum } => {
                let flowing = format!("{id}/stream");
                let visual = self.mesh(&flowing, stream, false)?;
                self.shade(&flowing, stream, [Some(own), corridor]);
                self.entity(flowing.clone(), json!({"core.transform": at.transform(), "render.static_mesh": visual}))?;
                // The stream itself is away while it does not flow, and so could not be told to be silent.
                self.entity(format!("{flowing}{HUM}"), json!({
                    "core.transform": at.transform(),
                    "audio.source": {"clip": hum, "loop": true, "min_distance": 1.5, "max_distance": 18},
                }))?;
                Use::Flow { stream: flowing, hum: hum.clone() }
            }
            other => other.clone(),
        };
        let interact = Interact {
            name: part.name.clone(),
            center: part.center,
            half: part.half,
            action,
        };
        interact.validate()?;
        let ([x, y, z], [w, h, _]) = (part.center, part.half);
        let (middle, half, otherwise) = if matches!(interact.action, Use::Switch { .. } | Use::Flow { .. }) {
            // Where somebody stands and reaches for it.
            ([x, y, z + 0.4], Vec3::new(0.15, 0.2, 0.3), "nobody can reach it")
        } else {
            // The middle of the opening and half a metre before and behind it, without the frame.
            ([x, y, z], Vec3::new(w * 0.6, h * 0.6, 0.5), "nobody can walk through")
        };
        let space = Block { center: at.point(middle).into(), half, turn: at.turn };
        self.free.push((id.clone(), space, otherwise, from));
        let visual = self.mesh(&id, &part.mesh, true)?;
        self.entity(
            id,
            json!({
                "core.transform": at.transform(),
                "render.static_mesh": visual,
                "audio.source": {"clip": part.sound, "min_distance": 1.5, "max_distance": 25},
                INTERACT: interact,
            }),
        )
    }

    fn finish(mut self) -> Result<Built> {
        let source = self.source;
        self.site.validate()?;
        let sounds = &source.sounds;
        self.entity("music".into(), json!({"audio.source": {
            "clip": sounds.music, "loop": true, "autoplay": true, "spatial": false,
            "volume": sounds.music_volume, "priority": 100}}))?;
        self.entity(STEPS.into(), json!({"audio.source": {
            "clip": sounds.steps, "spatial": false, "volume": 0.35}}))?;
        self.entity(WADING.into(), json!({"audio.source": {
            "clip": sounds.wading, "spatial": false, "volume": 0.5}}))?;
        self.entity(SUN.into(), json!({
            "core.transform": {"position": [0, 60, 0]},
            "render.light": {"kind": "directional", "intensity": 1.0, "shadows": true}}))?;
        // The plugin bakes with it what `school.site` has in `probes`. GAP: E-11
        self.entity(PROBE.into(), json!({
            "core.transform": {"position": [0, 2, 0]},
            "render.reflection_probe": {
                "box_extents": [1, 1, 1], "blend_distance": 0.12, "intensity": 1.0, "diffuse_intensity": 1.6,
                // The plugin decides when each of them is baked again, by what lights it.
                "refresh": "on_load",
                "source": {"mode": "scene", "far": 40}
            }}))?;
        let eye = self.site.tour[0].from.eye;
        self.entity(CAMERA.into(), json!({
            "core.transform": {"position": eye},
            "render.camera": {"projection": {"kind": "perspective", "fov_degrees": 60},
                "near": 0.05, "far": 400, "viewport": [0, 0, 1, 1], "active": true}}))?;
        ensure!(self.lit.is_empty(), "light for things that are not there: {:?}", self.lit.keys());
        self.site.baked.sort_by(|a, b| a.entity.cmp(&b.entity));
        let maps: BTreeMap<_, _> = source.light.maps.iter().map(|m| (m, json!({"path": format!("light/{m}.hdr")}))).collect();
        let mut capabilities = json!({"audio": 1, "core": 1, "render": 1, CAPABILITY: 1});
        let mut shaders = json!({"shaders": {}, "materials": {}});
        let shown: BTreeSet<&str> = self.placed.iter().map(|(_, m)| m.as_str()).collect();
        for (name, m) in source.materials.iter().filter(|(name, _)| shown.contains(name.as_str())) {
            capabilities["shader"] = json!(1);
            let slots: BTreeMap<_, _> = m.parameters.iter().enumerate().map(|(i, (name, v))| {
                let lit = *m.lit.get(name).unwrap_or(v);
                (name, json!({"slot": i, "default": v, "min": v.min(lit), "max": v.max(lit)}))
            }).collect();
            shaders["shaders"][name] = json!({"file": format!("{SHADERS}/{}", m.shader), "parameters": slots});
            let mut material = json!({
                "shader": name, "alpha": if m.blend { "blend" } else if m.mask { "inherit" } else { "opaque" },
                "textures": m.textures.iter().map(|t| format!("{SHADERS}/{t}")).collect::<Vec<_>>()
            });
            shaders["materials"][name] = material.clone();
            if !m.lit.is_empty() {
                material["parameters"] = json!(m.lit);
                shaders["materials"][format!("{name}{LIT}")] = material;
            }
        }
        let files: BTreeMap<_, _> = self.placed.iter().map(|(_, m)| (m, json!({"path": source.kit.modules[m].path}))).collect();
        let world = json!({
            "schema_version": 2,
            "id": "school-campus",
            "title": self.site.title,
            "capabilities": capabilities,
            "systems": ["static_mesh.prepare", SYSTEM, "audio.spatial"],
            "resources": {
                "audio.library": {"clips": sounds.clips},
                "input.bindings": bindings(),
                "render.settings": {"accent": [1, 1, 1], "shadow_extent": 40, "shadow_follow_camera": true},
                "render.environment": self.site.times[0].environment,
                "render.mesh_library": {"meshes": files},
                "render.lightmaps": {"maps": maps},
                "render.shaders": shaders,
                SITE: self.site,
            },
            "entities": self.entities,
        });
        Ok(Built {
            world,
            manifest: json!({"id": "school.campus", "version": 1, "world": "world.json", "capabilities": capabilities}),
            site: self.site,
            placed: self.placed,
        })
    }
}

fn bindings() -> Value {
    json!({
        "axes": {
            "move.forward": {"positive": "KeyW", "negative": "KeyS"},
            "move.right": {"positive": "KeyD", "negative": "KeyA"},
            "look.x": {"positive": "ArrowRight", "negative": "ArrowLeft"},
            "look.y": {"positive": "ArrowUp", "negative": "ArrowDown"}
        },
        "buttons": {"use": "KeyE", "use.mouse": "MouseLeft", "run": "ShiftLeft", "time": "KeyT", "map": "KeyM", "title": "Backspace"},
        "capture_pointer": true,
        "gamepad": {
            "axes": {
                "move.forward": {"positive": "PadLStickUp", "negative": "PadLStickDown"},
                "move.right": {"positive": "PadLStickRight", "negative": "PadLStickLeft"},
                "look.x": {"positive": "PadRStickRight", "negative": "PadRStickLeft"},
                "look.y": {"positive": "PadRStickUp", "negative": "PadRStickDown"}
            },
            "buttons": {"use": "PadA", "run": "PadLS", "time": "PadY", "map": "PadBack", "title": "PadB"}
        }
    })
}
