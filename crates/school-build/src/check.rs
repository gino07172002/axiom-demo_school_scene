//! What is wrong with the descriptions. Everything is reported at once, with the file, the field
//! and the reason, and nothing is written while a problem is left.
use crate::describe::{Lamps, Part, Room, Source, UsePart};
use glam::{Mat3, Quat, Vec3};
use school_schema::{Collider, Use};
use std::{
    collections::{BTreeMap, BTreeSet},
    fmt,
};

pub const PRESENTATION: &str = "site/presentation.json";
pub const CAMPUS: &str = "site/campus.json";
pub const CORRIDORS: &str = "kit/corridors.json";
pub const SOUNDS: &str = "audio/sounds.json";
pub const LIGHT: &str = "content/campus/light.json";

pub fn floor_file(name: &str) -> String {
    format!("site/floors/{name}.json")
}
pub fn building_file(name: &str) -> String {
    format!("site/buildings/{name}.json")
}
pub fn room_file(name: &str) -> String {
    format!("kit/rooms/{name}.json")
}

#[derive(Default)]
pub struct Problems {
    list: BTreeSet<(String, String, String)>,
    /// Modules the descriptions use and the kit does not have (yet).
    pub missing: BTreeSet<String>,
    /// How many of the problems are such modules.
    pub missing_named: usize,
    /// How many are rooms whose light is not baked (yet).
    pub dark: usize,
}

impl Problems {
    pub fn add(&mut self, file: impl Into<String>, field: impl Into<String>, why: impl Into<String>) {
        self.list.insert((file.into(), field.into(), why.into()));
    }
    fn check(&mut self, ok: bool, file: &str, field: impl Into<String>, why: impl FnOnce() -> String) {
        if !ok {
            self.add(file, field, why());
        }
    }
    pub fn is_empty(&self) -> bool {
        self.list.is_empty()
    }
    pub fn len(&self) -> usize {
        self.list.len()
    }
}

impl fmt::Display for Problems {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        for (file, field, why) in &self.list {
            let field = if field.is_empty() { String::new() } else { format!("{field}: ") };
            writeln!(f, "{file}: {field}{why}")?;
        }
        Ok(())
    }
}

/// `what[index]` appears twice.
fn twice<'a>(names: impl Iterator<Item = &'a str>) -> Vec<(usize, String)> {
    let mut seen = BTreeSet::new();
    names
        .enumerate()
        .filter(|(_, n)| !seen.insert(n.to_string()))
        .map(|(i, n)| (i, n.to_owned()))
        .collect()
}

/// Everything that can be told without placing anything.
pub fn descriptions(s: &Source, p: &mut Problems) {
    p.check(!s.campus.buildings.is_empty(), CAMPUS, "buildings", || "the campus needs a building".into());
    for (i, mesh) in s.campus.ground.iter().enumerate() {
        module(s, p, mesh, CAMPUS, format!("ground[{i}]"));
    }
    for (i, mesh) in s.campus.backdrop.iter().enumerate() {
        module(s, p, mesh, CAMPUS, format!("backdrop[{i}]"));
    }
    if let Some(mesh) = &s.campus.sky {
        module(s, p, mesh, CAMPUS, "sky".into());
    }
    for name in ["base.bay", "base.west", "base.east", "end.west", "end.east", "roof.bay", "roof.west", "roof.east"] {
        module(s, p, name, CAMPUS, "buildings".into());
    }
    for (i, id) in twice(s.buildings.iter().map(|(b, _)| b.id.as_str())) {
        p.add(CAMPUS, format!("buildings[{i}].file"), format!("another building has the id {id}"));
    }
    let mut storeys: BTreeMap<&str, String> = BTreeMap::new();
    for (placed, (building, floors)) in s.campus.buildings.iter().zip(&s.buildings) {
        let file = building_file(&placed.file);
        p.check(!floors.is_empty(), &file, "floors", || "a building needs a floor".into());
        for (i, (name, floor)) in building.floors.iter().zip(floors).enumerate() {
            match storeys.insert(&floor.id, floor_file(name)) {
                Some(other) if other == floor_file(name) => {
                    p.add(&file, format!("floors[{i}]"), format!("{name} is used twice: every storey needs a file of its own"));
                }
                Some(other) => p.add(floor_file(name), "id", format!("{} is also the id in {other}", floor.id)),
                None => {}
            }
            self::floor(s, p, &floor_file(name), floor);
            for room in floor.bays.iter().filter_map(|b| Some((&b.room, s.rooms.get(&b.room)?))) {
                numbered(s, p, room, i, floors.len() + usize::from(building.roof.is_some()));
            }
            let Some(below) = i.checked_sub(1).map(|i| &floors[i]) else { continue };
            // A room without a description has no width; that it has none is reported already.
            if [floor, below].iter().any(|f| f.bays.iter().any(|b| !s.rooms.contains_key(&b.room))) {
                continue;
            }
            let (here, under) = (s.width(floor), s.width(below));
            p.check(here == under, &floor_file(name), "bays", || {
                let beyond = if here > under { "its last rooms would stand on nothing" } else { "the storey below would lie open" };
                format!("the floor is {here} bays wide and the one below it ({}) {under}: {beyond}", below.id)
            });
            let (up, down) = (s.stairs(floor), s.stairs(below));
            p.check(up == down, &floor_file(name), "bays", || {
                format!("stairs at bay {up:?}, but the floor below ({}) has them at {down:?}: they would not meet", below.id)
            });
        }
        let climbs = floors.len() > 1 || building.roof.is_some();
        if let (true, Some(floor)) = (climbs, floors.first()) {
            p.check(!s.stairs(floor).is_empty(), &floor_file(&building.floors[0]), "bays", || {
                "no room with stairs: nobody gets to the storey above".into()
            });
        }
        if let Some(roof) = &building.roof {
            for name in ["roof.fence", "roof.fence.side", "roof.fence.end"].iter().flat_map(|n| [n.to_string(), format!("{n}.far")]) {
                module(s, p, &name, &file, "roof".into());
            }
            for (i, part) in roof.parts.iter().enumerate() {
                self::part(s, p, &file, format!("roof.parts[{i}]"), part);
            }
            if let Some(other) = storeys.insert(&roof.id, file.clone()) {
                p.add(&file, "roof.id", format!("{} is also the id in {other}", roof.id));
            }
            for bay in floors.last().into_iter().flat_map(|f| &f.bays) {
                let room = s.rooms.get(&bay.room);
                let shut = room.is_some_and(|r| r.stairs && r.roof.is_none());
                p.check(!shut, &room_file(&bay.room), "roof", || {
                    format!("{file} opens the roof, but these stairs would end below it")
                });
            }
        }
    }
    for (name, room) in &s.rooms {
        let file = room_file(name);
        let parts = room.parts.iter().enumerate();
        let far = parts.clone().filter_map(|(i, part)| Some((format!("parts/{i}/far"), part.far.as_deref()?)));
        let places = parts.map(|(i, part)| (format!("parts/{i}"), part.mesh.as_str())).chain(far);
        let places = places.chain((0..room.bays).map(|i| (format!("facade/{i}"), room.facade.as_str())));
        let places = places.chain(room.uses.iter().map(|u| (u.id.clone(), u.mesh.as_str())));
        let places = places.chain(room.sign.map(|_| ("sign".into(), "sign")));
        let roof = room.roof.iter().flat_map(|r| r.uses.iter().map(|u| (format!("roof/{}", u.id), u.mesh.as_str())).chain([("roof".into(), r.mesh.as_str())]));
        let places = places.chain(roof);
        light(s, p, name, &file, places.chain(room.lamps.as_ref().map(|l| ("lamps".into(), l.fixture.as_str()))));
        p.check(room.bays > 0, &file, "bays", || "a room is at least one bay wide".into());
        module(s, p, &room.facade, &file, "facade".into());
        for (i, part) in room.parts.iter().enumerate() {
            self::part(s, p, &file, format!("parts[{i}]"), part);
        }
        p.check(room.sign.is_some() == room.plate.is_some(), &file, "sign", || {
            "sign (where the plate hangs) and plate (its text) go together".into()
        });
        p.check(!room.shots.is_empty(), &file, "shots", || "a room needs a camera move for the tour".into());
        for (i, shot) in room.shots.iter().enumerate() {
            p.check(shot.seconds >= 1.0, &file, format!("shots[{i}].seconds"), || "shorter than a second".into());
        }
        if let Some(lamps) = &room.lamps {
            self::lamps(s, p, &file, lamps);
        }
        window(p, &file, room.daylight.as_ref());
        uses(s, p, &file, "use", &room.uses, room.lamps.is_some());
        if let Some(roof) = &room.roof {
            p.check(room.stairs, &file, "roof", || "only a room with stairs leads to the roof".into());
            module(s, p, &roof.mesh, &file, "roof.mesh".into());
            uses(s, p, &file, "roof.use", &roof.uses, room.lamps.is_some());
        }
    }
    self::lamps(s, p, CORRIDORS, &s.corridors.lamps);
    window(p, CORRIDORS, s.corridors.daylight.as_ref());
    light(s, p, "corridor", CORRIDORS, ["end.west", "end.east"].map(|end| (end.to_owned(), end)).into_iter());
    for (name, kind) in &s.corridors.kinds {
        module(s, p, &kind.mesh, CORRIDORS, format!("kinds.{name}.mesh"));
        let places = kind.uses.iter().map(|u| (format!("{name}/{}", u.id), u.mesh.as_str()));
        let lamps = (format!("{name}/lamps"), s.corridors.lamps.fixture.as_str());
        light(s, p, "corridor", CORRIDORS, places.chain([lamps, (name.clone(), kind.mesh.as_str())]));
        uses(s, p, CORRIDORS, &format!("kinds.{name}.use"), &kind.uses, true);
    }
    let show = &s.presentation;
    p.check(show.lamp_budget > 0, PRESENTATION, "lamp_budget", || "at least one lamp must shine".into());
    p.check(!show.times.is_empty(), PRESENTATION, "times", || "the campus needs a time of day".into());
    p.check(!show.tour.is_empty(), PRESENTATION, "tour", || "the title needs a camera move".into());
    for (i, id) in twice(show.times.iter().map(|t| t.id.as_str())) {
        p.add(PRESENTATION, format!("times[{i}].id"), format!("{id} appears twice"));
    }
    for (i, time) in show.times.iter().enumerate() {
        let ok = time.environment.is_object();
        p.check(ok, PRESENTATION, format!("times[{i}].environment"), || "must be an object".into());
    }
    let rooms: BTreeSet<String> = s.room_ids().collect();
    for (i, stop) in show.tour.iter().enumerate() {
        let field = format!("tour[{i}]");
        match (&stop.room, &stop.view) {
            (Some(room), None) => p.check(rooms.contains(room), PRESENTATION, field + ".room", || format!("there is no room {room}")),
            (None, Some(view)) => p.check(view.seconds >= 1.0, PRESENTATION, field + ".view.seconds", || "shorter than a second".into()),
            _ => p.add(PRESENTATION, field, "either a room or a view"),
        }
    }
    for (field, id) in [("music", &s.sounds.music), ("steps", &s.sounds.steps)] {
        p.check(s.sounds.clips.contains_key(id), SOUNDS, field, || format!("there is no clip {id}"));
    }
}

fn window(p: &mut Problems, file: &str, window: Option<&crate::describe::Window>) {
    let ok = window.map_or(true, |w| w.size.iter().chain([&w.range]).all(|v| *v > 0.0));
    p.check(ok, file, "daylight", || "size and range must be positive".into());
}

fn floor(s: &Source, p: &mut Problems, file: &str, floor: &crate::describe::Floor) {
    p.check(!floor.bays.is_empty(), file, "bays", || "a floor needs a room".into());
    for (i, id) in twice(floor.bays.iter().map(|b| b.id.as_str())) {
        p.add(file, format!("bays[{i}].id"), format!("{id} appears twice on this floor"));
    }
    for (i, bay) in floor.bays.iter().enumerate() {
        p.check(bay.id != "corridor" && !bay.id.contains('/'), file, format!("bays[{i}].id"), || {
            format!("{} cannot be the id of a room", bay.id)
        });
        if let Some(plate) = s.rooms.get(&bay.room).and_then(|r| r.plate_of(&bay.id)) {
            module(s, p, &format!("sign.{plate}"), file, format!("bays[{i}].id"));
        }
    }
    let width = s.width(floor);
    for (bay, kind) in &floor.corridor {
        let field = format!("corridor.{bay}");
        p.check(*bay < width, file, &field, || format!("the floor is only {width} bays wide, counted from 0"));
        p.check(s.corridors.kinds.contains_key(kind), file, &field, || format!("{CORRIDORS} has no kind {kind}"));
    }
}

fn module(s: &Source, p: &mut Problems, name: &str, file: &str, field: String) {
    if !s.kit.modules.contains_key(name) {
        let before = p.len();
        p.missing.insert(name.to_owned());
        p.add(file, field, format!("the kit has no module {name}"));
        p.missing_named += p.len() - before;
    }
}

/// Whether blender/light.py has seen these modules at these places of the room.
fn light<'a>(s: &Source, p: &mut Problems, room: &str, file: &str, places: impl Iterator<Item = (String, &'a str)>) {
    let lit = s.light.rooms.get(room);
    let seen = |place: &str, mesh: &str| lit.and_then(|r| r.get(place)).is_some_and(|l| l.mesh == mesh);
    let dark: Vec<String> = places.filter(|(place, mesh)| !seen(place, mesh)).map(|(place, _)| place).collect();
    if !dark.is_empty() {
        let before = p.len();
        p.add(file, "", format!("no light is baked for {}: scripts/build.ps1 -Light", dark.join(", ")));
        p.dark += p.len() - before;
    }
}

fn part(s: &Source, p: &mut Problems, file: &str, field: String, part: &Part) {
    // Which numbers there must be depends on the building.
    if !part.mesh.contains("{level}") {
        module(s, p, &part.mesh, file, format!("{field}.mesh"));
    }
    if let Some(far) = &part.far {
        module(s, p, far, file, format!("{field}.far"));
        p.check(part.reach >= 1.0, file, format!("{field}.reach"), || "must be at least 1 m".into());
    }
    let solid = part.solid.map_or(true, |v| v.iter().all(|v| *v > 0.0));
    p.check(solid, file, format!("{field}.solid"), || "every size must be positive".into());
}

/// The modules of a room that differ by storey.
fn numbered(s: &Source, p: &mut Problems, (name, room): (&String, &Room), level: usize, levels: usize) {
    for (i, part) in room.parts.iter().enumerate() {
        if part.mesh.contains("{level}") && part.on.holds(level, levels) {
            module(s, p, &part.mesh_at(level), &room_file(name), format!("parts[{i}].mesh"));
        }
    }
}

fn lamps(s: &Source, p: &mut Problems, file: &str, lamps: &Lamps) {
    module(s, p, &lamps.fixture, file, "lamps.fixture".into());
    module(s, p, &format!("{}.lit", lamps.fixture), file, "lamps.fixture".into());
    p.check(lamps.light.size.iter().chain([&lamps.light.range]).all(|v| *v > 0.0), file, "lamps.light", || {
        "size and range must be positive".into()
    });
    let group = lamps.group.as_deref();
    p.check(matches!(group, None | Some("corridor")), file, "lamps.group", || {
        format!("{} is not a lamp group: \"corridor\" or nothing", group.unwrap_or_default())
    });
}

fn uses(s: &Source, p: &mut Problems, file: &str, field: &str, uses: &[UsePart], lit: bool) {
    for (i, id) in twice(uses.iter().map(|u| u.id.as_str())) {
        p.add(file, format!("{field}[{i}].id"), format!("{id} appears twice"));
    }
    for (i, u) in uses.iter().enumerate() {
        let at = |name: &str| format!("{field}[{i}].{name}");
        module(s, p, &u.mesh, file, at("mesh"));
        p.check(u.half.iter().all(|v| *v > 0.0), file, at("half"), || "every size must be positive".into());
        p.check(s.sounds.clips.contains_key(&u.sound), file, at("sound"), || format!("{SOUNDS} has no clip {}", u.sound));
        match &u.action {
            Use::Slide { seconds, .. } | Use::Swing { seconds, .. } => {
                p.check(*seconds > 0.0, file, at("action.seconds"), || "must be positive".into());
            }
            Use::Switch { group } => {
                p.check(matches!(group.as_str(), "self" | "corridor"), file, at("action.group"), || {
                    format!("{group} is not a lamp group: \"self\" or \"corridor\"")
                });
                p.check(group != "self" || lit, file, at("action.group"), || "the room has no lamps".into());
            }
        }
    }
}

/// A box that can be turned.
#[derive(Clone, Copy)]
pub struct Block {
    pub center: Vec3,
    pub half: Vec3,
    pub turn: Quat,
}

impl From<&Collider> for Block {
    fn from(c: &Collider) -> Self {
        Self {
            center: c.center.into(),
            half: c.half.into(),
            turn: c.rotation.map_or(Quat::IDENTITY, Quat::from_array),
        }
    }
}

impl Block {
    /// Whether two boxes share more than a millimetre: there is no direction in which a gap
    /// separates them (separating axis theorem).
    pub fn meets(&self, other: &Self) -> bool {
        let (a, b) = (Mat3::from_quat(self.turn), Mat3::from_quat(other.turn));
        let apart = other.center - self.center;
        let reach = |m: &Mat3, half: Vec3, axis: Vec3| {
            (0..3).map(|i| (m.col(i).dot(axis) * half[i]).abs()).sum::<f32>()
        };
        let crossed = (0..9).map(|i| a.col(i / 3).cross(b.col(i % 3)));
        (0..3)
            .flat_map(|i| [a.col(i), b.col(i)])
            .chain(crossed)
            .filter_map(Vec3::try_normalize)
            .all(|axis| apart.dot(axis).abs() + 0.001 < reach(&a, self.half, axis) + reach(&b, other.half, axis))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn boxes_meet_only_when_they_share_space() {
        let block = |x: f32, turn: f32| Block {
            center: Vec3::new(x, 0.0, 0.0),
            half: Vec3::ONE,
            turn: Quat::from_rotation_y(turn.to_radians()),
        };
        assert!(block(0.0, 0.0).meets(&block(1.9, 0.0)));
        assert!(!block(0.0, 0.0).meets(&block(2.0, 0.0)), "side by side");
        assert!(block(0.0, 0.0).meets(&block(2.3, 45.0)), "a corner reaches in");
        assert!(!block(0.0, 0.0).meets(&block(2.5, 45.0)));
    }
}
