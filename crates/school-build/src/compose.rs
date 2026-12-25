//! Places the kit's modules and writes the world.
use crate::{
    check::{floor_file, room_file, Block, Problems, CAMPUS, CORRIDORS, PRESENTATION},
    describe::{Bay, Building, Floor, Lamps, Placed, Room, Source, UsePart, Window},
};
use anyhow::{ensure, Context, Result};
use glam::{Quat, Vec3};
use school_schema::{
    Area, Collider, Daylight, Distant, Interact, LampGroup, Look, Place, Pose, Shot, Site, Use, CAMERA, CAPABILITY,
    INTERACT, SITE, STEPS, SUN, SYSTEM,
};
use serde_json::{json, Map, Value};
use std::collections::{BTreeMap, BTreeSet};

/// A lamp shines into a room next to its own through doors and windows up to this far, in metres.
const SPILL: f32 = 2.5;
/// The engine's limit (docs/ENGINE-GAPS.md, E-11).
const PROBES: usize = 32;

pub struct Built {
    pub world: Value,
    pub manifest: Value,
    pub site: Site,
    /// Id and mesh of everything that is drawn.
    pub placed: Vec<(String, String)>,
    pub probes: usize,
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

struct Composer<'a> {
    source: &'a Source,
    entities: Vec<Value>,
    ids: BTreeSet<String>,
    placed: Vec<(String, String)>,
    site: Site,
    groups: BTreeMap<String, LampGroup>,
    /// Whose collider each of `site.colliders` is.
    owners: Vec<String>,
    /// Everything that can be used: its id, the space that must be free for that, and what goes
    /// wrong if it is not.
    free: Vec<(String, Block, &'static str, Origin)>,
    /// Where each place and area comes from.
    origins: BTreeMap<String, Origin>,
    rooms: BTreeMap<String, (Frame, &'a Room, String)>,
    probes: usize,
}

/// A storey while it is filled with rooms.
#[derive(Clone, Copy)]
struct Storey<'a> {
    id: &'a str,
    file: &'a str,
    corridor: &'a str,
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
            colliders: vec![],
            lamps: vec![],
            daylights: vec![],
            distant: vec![],
            times: p.times.clone(),
            tour: vec![],
            lamp_budget: p.lamp_budget,
            daylight_budget: p.daylight_budget,
            bounds: BTreeMap::new(),
        },
        groups: BTreeMap::new(),
        owners: vec![],
        free: vec![],
        origins: BTreeMap::new(),
        rooms: BTreeMap::new(),
        probes: 0,
    };
    for mesh in &source.campus.ground {
        c.place(format!("ground/{mesh}"), mesh, Frame::new([0.0; 3], 0.0), true)?;
    }
    for mesh in &source.campus.backdrop {
        c.place(format!("backdrop/{mesh}"), mesh, Frame::new([0.0; 3], 0.0), false)?;
    }
    for (placed, (building, floors)) in source.campus.buildings.iter().zip(&source.buildings) {
        c.building(placed, building, floors)?;
    }
    c.tour();
    c.site.lamps = std::mem::take(&mut c.groups).into_values().collect();
    c.examine(problems);
    c.finish()
}

impl<'a> Composer<'a> {
    fn entity(&mut self, id: String, components: Value) -> Result<()> {
        ensure!(self.ids.insert(id.clone()), "two entities are called {id}");
        self.entities.push(json!({"id": id, "components": components}));
        Ok(())
    }

    fn mesh(&mut self, id: &str, mesh: &str, shadow: bool) -> Result<Value> {
        let module = self.source.kit.modules.get(mesh);
        let module = module.with_context(|| format!("the kit has no module {mesh}"))?;
        self.placed.push((id.to_owned(), mesh.to_owned()));
        self.site.bounds.insert(mesh.to_owned(), [module.min, module.max]);
        Ok(json!({"mesh": mesh, "cast_shadow": shadow}))
    }

    /// A module with its colliders.
    fn place(&mut self, id: String, mesh: &str, frame: Frame, shadow: bool) -> Result<()> {
        let visual = self.mesh(&id, mesh, shadow)?;
        for solid in &self.source.kit.modules[mesh].colliders {
            let turn = frame.turn * Quat::from_rotation_x(solid.pitch.to_radians());
            self.owners.push(id.clone());
            self.site.colliders.push(Collider {
                center: frame.point(solid.center),
                half: solid.half,
                rotation: (!turn.is_near_identity()).then(|| turn.to_array().map(tidy)),
            });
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
                c.place(id, &format!("{kind}.{end}"), frame.child([x, 0.0, 0.0], 0.0), true)?;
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
        let on = Storey { id, file: &file, corridor: &corridor, level: floors.len(), levels };
        let mut first = 0;
        for (n, entry) in top.bays.iter().enumerate() {
            let room = &self.source.rooms[&entry.room];
            let at = frame.child([first as f32 * bay, 0.0, 0.0], 0.0);
            if let (Some(_), Some(exit)) = (&building.roof, &room.roof) {
                self.room(entry, n, room, at, on)?;
                let id = format!("{id}/{}", entry.id);
                self.place(format!("{id}/{}", exit.mesh), &exit.mesh, at, true)?;
                for (k, part) in exit.uses.iter().enumerate() {
                    let from = Origin { file: room_file(&entry.room), field: format!("roof.use[{k}]") };
                    self.usable(&id, &id, &corridor, part, at, from)?;
                }
                if let (Some(roof), false) = (&building.roof, self.origins.contains_key(on.id)) {
                    let from = Origin { file: room_file(&entry.room), field: "roof.arrive".into() };
                    self.stop(&roof.id, &roof.name, at.pose(&exit.arrive), from);
                }
            } else {
                for i in first..first + room.bays {
                    let at = frame.child([i as f32 * bay, 0.0, 0.0], 0.0);
                    self.place(format!("{}/roof/{i}", building.id), "roof.bay", at, true)?;
                }
            }
            first += room.bays;
        }
        if let Some(roof) = &building.roof {
            self.area(&roof.id, &roof.name, "roof", &roof.id, frame, [0.0, -0.3, -10.2], [length, 3.4, 0.2]);
        }
        Ok(())
    }

    fn room(&mut self, entry: &Bay, n: usize, room: &'a Room, at: Frame, on: Storey) -> Result<()> {
        let id = format!("{}/{}", on.id, entry.id);
        let file = room_file(&entry.room);
        let width = room.bays as f32 * self.source.kit.bay;
        for (n, part) in room.parts.iter().enumerate() {
            if !part.on.holds(on.level, on.levels) {
                continue;
            }
            let place = at.child(part.at, part.yaw);
            let name = format!("{id}/{}-{n}", part.mesh);
            if let Some([w, h, d]) = part.solid {
                self.owners.push(name.clone());
                self.site.colliders.push(Collider {
                    center: place.point([w / 2.0, h / 2.0, 0.0]),
                    half: [w / 2.0, h / 2.0, d / 2.0],
                    rotation: (!place.turn.is_near_identity()).then(|| place.rotation()),
                });
            }
            if let Some(mesh) = &part.far {
                let far = format!("{name}-far");
                let visual = self.mesh(&far, mesh, !part.small)?;
                self.entity(far.clone(), json!({"core.transform": place.transform(), "render.static_mesh": visual}))?;
                self.site.distant.push(Distant { area: id.clone(), near: name.clone(), far });
            }
            self.place(name, &part.mesh, place, !part.small)?;
        }
        if let Some(window) = &room.daylight {
            self.daylight(&id, window, at.child(window.at, 0.0), window.size[0])?;
        }
        for i in 0..room.bays {
            let place = at.child([i as f32 * self.source.kit.bay, 0.0, 0.0], 0.0);
            self.place(format!("{id}/facade-{i}"), &room.facade, place, true)?;
        }
        if let (Some(text), Some(hang)) = (room.plate_of(&entry.id), room.sign) {
            self.place(format!("{id}/sign"), &format!("sign.{text}"), at.child(hang, 0.0), false)?;
        }
        if let Some(lamps) = &room.lamps {
            let group = if lamps.group.is_some() { on.corridor } else { &id };
            self.lamps(&id, group, on.id, lamps, at, true)?;
        }
        for (i, part) in room.uses.iter().enumerate() {
            let from = Origin { file: file.clone(), field: format!("use[{i}]") };
            self.usable(&id, &id, on.corridor, part, at, from)?;
        }
        let name = room.title(&entry.id);
        let depth = if room.open { -7.58 } else { -7.5 };
        self.area(&id, &name, &entry.room, on.id, at, [0.0, -0.3, depth], [width, 3.4, 0.0]);
        // A probe holds the light of its room, so a closed room does not glow with the sky.
        self.probe(&id, at, [width / 2.0, 1.7, -3.75], [width / 2.0, 1.95, 3.8], 1)?;
        self.origins.insert(format!("{id} lamps"), Origin { file: on.file.into(), field: format!("bays[{n}]") });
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
        let on = Storey { id: &floor.id, file, corridor: &corridor, level, levels };
        let mut first = 0;
        for (n, entry) in floor.bays.iter().enumerate() {
            let room = &source.rooms[&entry.room];
            self.room(entry, n, room, frame.child([first as f32 * bay, 0.0, 0.0], 0.0), on)?;
            first += room.bays;
        }
        let lamps = &source.corridors.lamps;
        for i in 0..first {
            let name = floor.corridor.get(&i).map_or("window", String::as_str);
            let kind = source.corridors.kinds.get(name);
            let kind = kind.with_context(|| format!("no corridor kind {name}"))?;
            let at = frame.child([i as f32 * bay, 0.0, 0.0], 0.0);
            let id = format!("{corridor}/{i}");
            self.place(id.clone(), &kind.mesh, at, true)?;
            self.lamps(&id, &corridor, &floor.id, lamps, at, i % lamps.every == 0)?;
            for (k, part) in kind.uses.iter().enumerate() {
                let from = Origin { file: CORRIDORS.into(), field: format!("kinds.{name}.use[{k}]") };
                self.usable(&id, &corridor, &corridor, part, at, from)?;
            }
        }
        let length = first as f32 * bay;
        if let Some(window) = &source.corridors.daylight {
            let [x, y, z] = window.at;
            let at = frame.child([length / 2.0 + x, y, z], 180.0);
            self.daylight(&corridor, window, at, length - bay + window.size[0])?;
        }
        let name = format!("{} 走廊", floor.name);
        self.area(&corridor, &name, "corridor", &floor.id, frame, [0.0, -0.3, -10.0], [length, 3.4, -7.5]);
        self.origins.insert(format!("{corridor} lamps"), Origin { file: file.into(), field: "bays".into() });
        let middle = Pose { at: [length / 2.0, 0.0, -8.8], yaw: -90.0, pitch: 0.0 };
        self.stop(&corridor, &name, frame.pose(&middle), Origin { file: file.into(), field: "bays".into() });
        self.probe(&corridor, frame, [length / 2.0, 1.4, -8.79], [length / 2.0, 1.5, 1.23], 2)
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
            let near = |at: [f32; 3]| {
                let at = Vec3::from(at);
                at.distance(at.clamp(area.min.into(), area.max.into())) <= SPILL
            };
            let groups = self.site.lamps.iter().filter(|g| g.floor == area.floor);
            let lights = groups.flat_map(|g| &g.lights).filter(|(_, at)| near(*at)).count();
            let budget = self.site.lamp_budget;
            if let (true, Some(from)) = (lights > budget, self.origins.get(&format!("{} lamps", area.id))) {
                let why = format!(
                    "{lights} lamps shine in and beside {}, only {budget} can ({PRESENTATION}: lamp_budget): \
                     use fewer lights in the room, or a larger lamps.every in {CORRIDORS}",
                    area.id
                );
                problems.add(&from.file, &from.field, why);
            }
        }
        if self.probes > PROBES {
            let why = format!("{} rooms and corridors need a probe each, the engine has {PROBES}", self.probes);
            problems.add(CAMPUS, "buildings", why);
        }
        self.plots(problems);
    }

    /// Buildings stand apart from each other and on the ground.
    fn plots(&self, problems: &mut Problems) {
        let kit = &self.source.kit;
        let plots: Vec<Block> = self
            .source
            .campus
            .buildings
            .iter()
            .zip(&self.source.buildings)
            .map(|(placed, (_, floors))| {
                let length = floors.first().map_or(0.0, |f| self.source.width(f) as f32 * kit.bay);
                let at = Frame::new(placed.at, placed.yaw);
                Block {
                    center: at.point([length / 2.0, 0.0, -5.0]).into(),
                    half: Vec3::new(length / 2.0 + 0.2, 1000.0, 5.7),
                    turn: at.turn,
                }
            })
            .collect();
        let ground = self.source.campus.ground.iter().filter_map(|m| kit.modules.get(m));
        let ground: Vec<_> = ground.map(|m| (m.min, m.max)).collect();
        for (i, plot) in plots.iter().enumerate() {
            let field = format!("buildings[{i}].at");
            for (k, other) in plots.iter().enumerate().skip(i + 1) {
                if plot.meets(other) {
                    problems.add(CAMPUS, format!("buildings[{k}].at"), format!("the building stands in buildings[{i}]"));
                }
            }
            let corners = [(-1.0, -1.0), (-1.0, 1.0), (1.0, -1.0), (1.0, 1.0)];
            let on_ground = corners.iter().all(|(x, z)| {
                let c = plot.center + plot.turn * Vec3::new(x * plot.half.x, 0.0, z * plot.half.z);
                ground.iter().any(|(lo, hi)| (lo[0]..=hi[0]).contains(&c.x) && (lo[2]..=hi[2]).contains(&c.z))
            });
            if !on_ground {
                problems.add(CAMPUS, field, "a corner of the building is outside the plot");
            }
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn area(&mut self, id: &str, name: &str, kind: &str, floor: &str, frame: Frame, a: [f32; 3], b: [f32; 3]) {
        let (a, b) = (Vec3::from(frame.point(a)), Vec3::from(frame.point(b)));
        self.site.areas.push(Area {
            id: id.to_owned(),
            name: name.to_owned(),
            kind: kind.to_owned(),
            floor: floor.to_owned(),
            min: round(a.min(b)),
            max: round(a.max(b)),
        });
    }

    fn probe(&mut self, id: &str, frame: Frame, at: [f32; 3], half: [f32; 3], priority: i32) -> Result<()> {
        self.probes += 1;
        self.entity(
            format!("{id}/probe"),
            json!({
                "core.transform": frame.child(at, 0.0).transform(),
                "render.reflection_probe": {
                    "box_extents": half, "blend_distance": 0.12, "priority": priority,
                    "intensity": 1.0, "diffuse_intensity": 1.6,
                    // Not "on_change": the camera moves the shadow's centre, which counts as a
                    // change, and every step would bake all probes again. The plugin asks for it. GAP: E-18
                    "refresh": "on_load",
                    "source": {"mode": "scene", "far": 40}
                }
            }),
        )
    }

    fn lamps(&mut self, id: &str, group: &str, floor: &str, lamps: &Lamps, at: Frame, light: bool) -> Result<()> {
        self.place(format!("{id}/lamps"), &lamps.fixture, at, false)?;
        let lit = format!("{id}/lamps-lit");
        let visual = self.mesh(&lit, &format!("{}.lit", lamps.fixture), false)?;
        self.entity(
            lit.clone(),
            json!({"core.transform": at.transform(), "render.static_mesh": visual}),
        )?;
        let entry = self
            .groups
            .entry(group.to_owned())
            .or_insert_with(|| LampGroup {
                id: group.to_owned(),
                floor: floor.to_owned(),
                lights: vec![],
                lit: vec![],
            });
        entry.lit.push(lit);
        if light {
            let l = &lamps.light;
            let name = format!("{id}/light");
            entry.lights.push((name.clone(), at.point(l.at)));
            let down = Quat::from_rotation_x(-std::f32::consts::FRAC_PI_2);
            self.entity(
                name,
                json!({
                    "core.transform": {"position": at.point(l.at), "rotation": (at.turn * down).to_array().map(tidy)},
                    "render.light": {
                        "kind": "area", "color": [1.0, 0.95, 0.86], "intensity": l.intensity,
                        "range": l.range, "area": {"shape": "rect", "size": l.size}
                    }
                }),
            )?;
        }
        Ok(())
    }

    /// The plugin gives it the colour and strength of the time of day.
    fn daylight(&mut self, area: &str, window: &Window, at: Frame, width: f32) -> Result<()> {
        let light = format!("{area}/daylight");
        self.site.daylights.push(Daylight { light: light.clone(), area: area.to_owned() });
        self.entity(
            light,
            json!({
                "core.transform": at.transform(),
                "render.light": {
                    "kind": "area", "intensity": 1.0, "range": window.range,
                    "area": {"shape": "rect", "size": [width, window.size[1]]}
                }
            }),
        )
    }

    fn usable(&mut self, id: &str, own: &str, corridor: &str, part: &UsePart, at: Frame, from: Origin) -> Result<()> {
        let action = match &part.action {
            Use::Switch { group } => Use::Switch {
                group: match group.as_str() {
                    "self" => own.to_owned(),
                    "corridor" => corridor.to_owned(),
                    other => anyhow::bail!("{}: unknown lamp group {other}", part.id),
                },
            },
            other => other.clone(),
        };
        let interact = Interact {
            name: part.name.clone(),
            center: part.center,
            half: part.half,
            action,
        };
        interact.validate()?;
        let id = format!("{id}/{}", part.id);
        let at = at.child(part.at, part.yaw);
        let ([x, y, z], [w, h, _]) = (part.center, part.half);
        let (middle, half, otherwise) = if matches!(interact.action, Use::Switch { .. }) {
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
        self.entity(SUN.into(), json!({
            "core.transform": {"position": [0, 60, 0]},
            "render.light": {"kind": "directional", "intensity": 1.0, "shadows": true}}))?;
        let eye = self.site.tour[0].from.eye;
        self.entity(CAMERA.into(), json!({
            "core.transform": {"position": eye},
            "render.camera": {"projection": {"kind": "perspective", "fov_degrees": 60},
                "near": 0.05, "far": 400, "viewport": [0, 0, 1, 1], "active": true}}))?;
        let mut library = Map::new();
        for mesh in self.site.bounds.keys() {
            library.insert(mesh.clone(), json!({"path": source.kit.modules[mesh].path}));
        }
        let capabilities = json!({"audio": 1, "core": 1, "render": 1, CAPABILITY: 1});
        let world = json!({
            "schema_version": 2,
            "id": "school-campus",
            "title": self.site.title,
            "capabilities": capabilities,
            "systems": ["static_mesh.prepare", SYSTEM, "audio.spatial"],
            "resources": {
                "audio.library": {"clips": sounds.clips},
                "input.bindings": bindings(),
                "render.settings": {"accent": [1, 1, 1], "shadow_extent": 26, "shadow_follow_camera": true},
                "render.environment": self.site.times[0].environment,
                "render.mesh_library": {"meshes": library},
                SITE: self.site,
            },
            "entities": self.entities,
        });
        Ok(Built {
            world,
            manifest: json!({"id": "school.campus", "version": 1, "world": "world.json", "capabilities": capabilities}),
            site: self.site,
            placed: self.placed,
            probes: self.probes,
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
        "buttons": {"use": "KeyE", "use.mouse": "MouseLeft", "run": "ShiftLeft", "time": "KeyT", "title": "KeyM"},
        "capture_pointer": true,
        "gamepad": {
            "axes": {
                "move.forward": {"positive": "PadLStickUp", "negative": "PadLStickDown"},
                "move.right": {"positive": "PadLStickRight", "negative": "PadLStickLeft"},
                "look.x": {"positive": "PadRStickRight", "negative": "PadRStickLeft"},
                "look.y": {"positive": "PadRStickUp", "negative": "PadRStickDown"}
            },
            "buttons": {"use": "PadA", "run": "PadLS", "time": "PadY", "title": "PadB"}
        }
    })
}
