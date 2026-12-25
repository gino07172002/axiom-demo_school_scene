//! The description files, as they are written by hand.
use anyhow::{Context, Result};
use school_schema::{Pose, Shot, TimeOfDay, Use};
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
    pub room: String,
    pub id: String,
    pub sign: Option<String>,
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
    /// Where the name plate hangs.
    pub sign: Option<[f32; 3]>,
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
    pub mesh: String,
    #[serde(default)]
    pub at: [f32; 3],
    #[serde(default)]
    pub yaw: f32,
    #[serde(default)]
    pub on: On,
    /// Size of a collider from the part's origin, for a mesh that has none of its own.
    pub solid: Option<[f32; 3]>,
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
    pub light: Light,
    /// Corridors: one light for this many bays.
    #[serde(default = "one")]
    pub every: usize,
}

fn one() -> usize {
    1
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
    pub times: Vec<TimeOfDay>,
    pub tour: Vec<Shot>,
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
    pub fn load(root: &Path) -> Result<Self> {
        let campus: Campus = read(&root.join("site/campus.json"))?;
        let mut buildings = vec![];
        let mut rooms = BTreeMap::new();
        for placed in &campus.buildings {
            let file = format!("site/buildings/{}.json", placed.file);
            let building: Building = read(&root.join(file))?;
            let mut floors = vec![];
            for name in &building.floors {
                let floor: Floor = read(&root.join(format!("site/floors/{name}.json")))?;
                for bay in &floor.bays {
                    if !rooms.contains_key(&bay.room) {
                        let file = root.join(format!("kit/rooms/{}.json", bay.room));
                        rooms.insert(bay.room.clone(), read(&file)?);
                    }
                }
                floors.push(floor);
            }
            buildings.push((building, floors));
        }
        Ok(Self {
            kit: read(&root.join("content/campus/modules.json"))?,
            corridors: read(&root.join("kit/corridors.json"))?,
            presentation: read(&root.join("site/presentation.json"))?,
            sounds: read(&root.join("audio/sounds.json"))?,
            campus,
            buildings,
            rooms,
        })
    }
}
