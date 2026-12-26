//! The description files, as they are written by hand.
use crate::check::{building_file, floor_file, room_file, Problems, CAMPUS, CORRIDORS, LIGHT, PRESENTATION, SOUNDS};
use anyhow::{Context, Result};
use school_schema::{Look, Pose, Shot, TimeOfDay, Use};
use serde::{de::DeserializeOwned, Deserialize};
use serde_json::Value;
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Campus {
    pub title: String,
    pub ground: Vec<String>,
    /// What only shows in the distance, beyond where anybody gets.
    #[serde(default)]
    pub backdrop: Vec<String>,
    /// A dome for site/sky.wgsl; absent: only the sky of the time of day.
    pub sky: Option<String>,
    pub buildings: Vec<Placed>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Placed {
    pub file: String,
    pub at: [f32; 3],
    #[serde(default)]
    pub yaw: f32,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Building {
    pub id: String,
    /// Files in site/floors, from the ground up.
    pub floors: Vec<String>,
    /// The stairs go on to the roof. Absent: nobody gets there.
    pub roof: Option<Roof>,
}

/// The roof as a storey.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Roof {
    pub id: String,
    pub name: String,
    /// What stands on it, from its south-west corner.
    #[serde(default)]
    pub parts: Vec<Part>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Floor {
    pub id: String,
    pub name: String,
    /// Rooms from west to east.
    pub bays: Vec<Bay>,
    /// The kind of corridor at a bay's number; "window" elsewhere.
    #[serde(default)]
    pub corridor: BTreeMap<usize, String>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Bay {
    /// Stays the same when the kind of room changes.
    pub id: String,
    /// A file in kit/rooms.
    pub room: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Room {
    pub name: String,
    /// Its width in bays.
    pub bays: usize,
    pub facade: String,
    /// It is part of the corridor: no wall between them.
    #[serde(default)]
    pub open: bool,
    pub parts: Vec<Part>,
    pub lamps: Option<Lamps>,
    pub daylight: Option<Window>,
    /// Where the name plate hangs.
    pub sign: Option<[f32; 3]>,
    /// Its text; {id} stands for the id of the bay.
    pub plate: Option<String>,
    /// It has a flight up to the next storey, which must have such a room above it.
    #[serde(default)]
    pub stairs: bool,
    /// Where a visitor of the room arrives.
    pub arrive: Pose,
    /// Camera moves for the tour, in the room's space.
    pub shots: Vec<RoomShot>,
    /// What stands around the stairs on the roof.
    pub roof: Option<RoofExit>,
    #[serde(default, rename = "use")]
    pub uses: Vec<UsePart>,
}

fn four() -> f32 {
    4.0
}

impl Part {
    pub fn mesh_at(&self, level: usize) -> String {
        self.mesh.replace("{level}", &(level + 1).to_string())
    }
}

impl Room {
    pub fn plate_of(&self, id: &str) -> Option<String> {
        self.plate.as_ref().map(|p| p.replace("{id}", id))
    }
    /// "教室 1-1", but not "美術室 美術室".
    pub fn title(&self, id: &str) -> String {
        match &self.plate {
            Some(plate) if plate.contains("{id}") => format!("{}  {id}", self.name),
            _ => self.name.clone(),
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RoomShot {
    pub from: Look,
    pub to: Look,
    pub seconds: f32,
    pub fov: f32,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RoofExit {
    pub mesh: String,
    pub arrive: Pose,
    #[serde(default, rename = "use")]
    pub uses: Vec<UsePart>,
}

#[derive(Deserialize, Clone, Copy, Default, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum On {
    #[default]
    All,
    Bottom,
    NotBottom,
    Top,
    NotTop,
}

impl On {
    pub fn holds(self, storey: usize, storeys: usize) -> bool {
        let (bottom, top) = (storey == 0, storey + 1 == storeys);
        match self {
            On::All => true,
            On::Bottom => bottom,
            On::NotBottom => !bottom,
            On::Top => top,
            On::NotTop => !top,
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Part {
    /// {level} stands for the number of the storey, 1 for the ground floor.
    pub mesh: String,
    #[serde(default)]
    pub at: [f32; 3],
    #[serde(default)]
    pub yaw: f32,
    #[serde(default)]
    pub on: On,
    /// Size of a collider from the part's origin, for a mesh that has none of its own.
    pub solid: Option<[f32; 3]>,
    /// A simpler module for whoever is far from the room, or on a roof from the part itself.
    pub far: Option<String>,
    /// How many metres that is.
    #[serde(default = "four")]
    pub reach: f32,
    /// It casts no shadow.
    #[serde(default)]
    pub small: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Lamps {
    pub fixture: String,
    /// "corridor": switched with the storey's corridor. Absent: the room's own switch.
    pub group: Option<String>,
    /// In a corridor its size is that of the lamps in a bay; one light reaches from the first bay's
    /// to the last bay's.
    pub light: Light,
}

/// The windows of a room as one source of light, which shines north; in a corridor south, and its
/// `size` is that of a bay. Rooms next to each other with the same windows share one.
#[derive(Deserialize, Clone, Copy)]
#[serde(deny_unknown_fields)]
pub struct Window {
    pub at: [f32; 3],
    pub size: [f32; 2],
    /// How far the light reaches.
    pub range: f32,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Light {
    pub at: [f32; 3],
    pub size: [f32; 2],
    pub intensity: f32,
    pub range: f32,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct UsePart {
    pub id: String,
    pub name: String,
    pub mesh: String,
    pub at: [f32; 3],
    #[serde(default)]
    pub yaw: f32,
    pub center: [f32; 3],
    pub half: [f32; 3],
    pub action: Use,
    pub sound: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Corridors {
    pub lamps: Lamps,
    pub daylight: Option<Window>,
    pub kinds: BTreeMap<String, CorridorKind>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct CorridorKind {
    pub mesh: String,
    #[serde(default, rename = "use")]
    pub uses: Vec<UsePart>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Presentation {
    pub spawn: Pose,
    pub lamp_budget: usize,
    pub daylight_budget: usize,
    pub times: Vec<TimeOfDay>,
    pub tour: Vec<Stop>,
}

/// A stop of the tour: a camera move of a room, or one of its own.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Stop {
    /// "A-1F/1-1"
    pub room: Option<String>,
    /// Which of the room's moves; counted again from the first if it has fewer.
    #[serde(default)]
    pub shot: usize,
    pub view: Option<Shot>,
}

/// audio/sounds.json: the clips of `audio.library` and the music.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Sounds {
    pub clips: BTreeMap<String, Value>,
    pub music: String,
    pub music_volume: f32,
    pub steps: String,
}

impl Sounds {
    pub fn files(&self) -> BTreeSet<&str> {
        self.clips
            .values()
            .filter_map(|c| c.pointer("/file/path")?.as_str())
            .filter_map(|p| p.strip_prefix("audio/"))
            .collect()
    }
}

#[derive(Deserialize)]
pub struct Kit {
    pub bay: f32,
    pub storey: f32,
    pub modules: BTreeMap<String, Module>,
}

#[derive(Deserialize)]
pub struct Module {
    pub path: String,
    pub triangles: usize,
    /// Corners of the box around it.
    pub min: [f32; 3],
    pub max: [f32; 3],
    pub colliders: Vec<Solid>,
    /// Faces of clocks that still need hands.
    #[serde(default)]
    pub clocks: Vec<Dial>,
}

#[derive(Deserialize)]
pub struct Dial {
    pub at: [f32; 3],
    pub yaw: f32,
    /// The modules HANDS.hour and HANDS.minute.
    pub hands: String,
}

/// content/campus/light.json, by blender/light.py: where the light of the lamps on each module is.
#[derive(Deserialize, Default)]
pub struct Baked {
    pub maps: Vec<String>,
    /// By kind of room, or "corridor", and by the place there: `parts/N`, `parts/N/far`, `facade/BAY`,
    /// `sign`, `lamps`, the id of something to use, `roof` or `roof/ID`; in a corridor KIND, KIND/lamps,
    /// KIND/ID and the ends of the building. With `/top` after it, that of the last storey of stairs.
    pub rooms: BTreeMap<String, BTreeMap<String, Lit>>,
}

#[derive(Deserialize)]
pub struct Lit {
    /// The module that was there, as the description names it; for a sign only `sign`.
    pub mesh: String,
    pub map: String,
    /// Only the night sky, the corridor's lamps, its own, both.
    pub states: [[f32; 4]; 4],
}

#[derive(Deserialize)]
pub struct Solid {
    pub center: [f32; 3],
    pub half: [f32; 3],
    #[serde(default)]
    pub pitch: f32,
}

pub struct Source {
    pub kit: Kit,
    pub light: Baked,
    pub campus: Campus,
    pub buildings: Vec<(Building, Vec<Floor>)>,
    pub rooms: BTreeMap<String, Room>,
    pub corridors: Corridors,
    pub presentation: Presentation,
    pub sounds: Sounds,
}

fn read<T: DeserializeOwned>(path: &Path) -> Result<T> {
    let text =
        std::fs::read_to_string(path).with_context(|| format!("read {}", path.display()))?;
    serde_json::from_str(&text).with_context(|| format!("in {}", path.display()))
}

impl Source {
    /// Width in bays.
    pub fn width(&self, floor: &Floor) -> usize {
        floor.bays.iter().filter_map(|b| self.rooms.get(&b.room)).map(|r| r.bays).sum()
    }

    /// The bays at which stairs begin.
    pub fn stairs(&self, floor: &Floor) -> Vec<usize> {
        let mut first = 0;
        let mut found = vec![];
        for room in floor.bays.iter().filter_map(|b| self.rooms.get(&b.room)) {
            if room.stairs {
                found.push(first);
            }
            first += room.bays;
        }
        found
    }

    pub fn room_ids(&self) -> impl Iterator<Item = String> + '_ {
        let floors = self.buildings.iter().flat_map(|(_, floors)| floors);
        floors.flat_map(|f| f.bays.iter().map(move |b| format!("{}/{}", f.id, b.id)))
    }

    /// A room that has no description becomes a problem; a file that cannot be read ends it.
    pub fn load(root: &Path, problems: &mut Problems) -> Result<Self> {
        let campus: Campus = read(&root.join(CAMPUS))?;
        let mut buildings = vec![];
        let mut rooms = BTreeMap::new();
        for placed in &campus.buildings {
            let building: Building = read(&root.join(building_file(&placed.file)))?;
            let mut floors = vec![];
            for name in &building.floors {
                let floor: Floor = read(&root.join(floor_file(name)))?;
                for (i, bay) in floor.bays.iter().enumerate() {
                    let file = room_file(&bay.room);
                    if !root.join(&file).is_file() {
                        problems.add(floor_file(name), format!("bays[{i}].room"), format!("there is no {file}"));
                    } else if !rooms.contains_key(&bay.room) {
                        rooms.insert(bay.room.clone(), read(&root.join(file))?);
                    }
                }
                floors.push(floor);
            }
            buildings.push((building, floors));
        }
        Ok(Self {
            kit: read(&root.join("content/campus/modules.json"))?,
            // Without it every room is reported as one without light.
            light: match root.join(LIGHT) {
                file if file.is_file() => read(&file)?,
                _ => Baked::default(),
            },
            corridors: read(&root.join(CORRIDORS))?,
            presentation: read(&root.join(PRESENTATION))?,
            sounds: read(&root.join(SOUNDS))?,
            campus,
            buildings,
            rooms,
        })
    }
}
