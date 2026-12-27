//! What the build tool writes into the world and the plugin reads back: the resource
//! `school.site` and the component `school.interact`. Engine space: metres, y up, z south.
use anyhow::{ensure, Result};
use serde::{Deserialize, Serialize};
use serde_json::Value;

pub const CAPABILITY: &str = "school";
pub const SITE: &str = "school.site";
pub const INTERACT: &str = "school.interact";
pub const SYSTEM: &str = "school.play";
/// Entities the plugin drives by name.
pub const CAMERA: &str = "camera";
pub const SUN: &str = "sun";
pub const STEPS: &str = "player.steps";
pub const WADING: &str = "player.wading";
/// After the name of a stream: what is heard while it flows.
pub const HUM: &str = "/hum";
/// After the name of a material: the same by the light of lamps.
pub const LIT: &str = ".lit";
/// Stays around the camera, if there is one.
pub const SKY: &str = "sky";
/// The one reflection probe of the world: enabled while the plugin has probes baked.
pub const PROBE: &str = "probe";

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Site {
    pub title: String,
    pub spawn: Pose,
    /// Named volumes; the first that holds a point names it.
    pub areas: Vec<Area>,
    /// Where one can be put: every room, corridor and roof.
    pub places: Vec<Place>,
    pub map: Map,
    pub colliders: Vec<Collider>,
    pub lamps: Vec<LampGroup>,
    pub daylights: Vec<Daylight>,
    pub distant: Vec<Distant>,
    pub probes: Vec<Probe>,
    /// Sorted by entity.
    pub baked: Vec<Baked>,
    pub clocks: Vec<Clock>,
    pub waters: Vec<Water>,
    pub times: Vec<TimeOfDay>,
    pub tour: Vec<Shot>,
    /// How many lamp lights may shine at once (the engine has no light culling by room,
    /// docs/ENGINE-GAPS.md E-02).
    pub lamp_budget: usize,
    /// The same for the light of windows.
    pub daylight_budget: usize,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Pose {
    /// Where the feet are.
    pub at: [f32; 3],
    /// Degrees clockwise from north.
    pub yaw: f32,
    #[serde(default)]
    pub pitch: f32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Area {
    pub id: String,
    pub name: String,
    /// What it is: a file name in kit/rooms, "corridor" or "roof".
    pub kind: String,
    /// The storey, or a building whose rooms stand freely.
    pub floor: String,
    pub min: [f32; 3],
    pub max: [f32; 3],
    /// Opposite corners of what the sun's shadow must cover for whoever is in it: a room, or all
    /// that can be seen from there. Absent: whatever is near them.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub shade: Option<[[f32; 3]; 2]>,
}

/// The plan of the campus. Lengths are metres east and south.
#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Map {
    /// Opposite corners of the plot.
    pub plot: [[f32; 2]; 2],
    pub buildings: Vec<MapBuilding>,
    /// Areas outdoors; those of a building are on its levels, too.
    pub outdoors: Vec<String>,
    pub trees: Vec<[f32; 2]>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct MapBuilding {
    pub name: String,
    /// From below.
    pub levels: Vec<Level>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Level {
    pub name: String,
    pub areas: Vec<String>,
}

/// `id` and `name` are those of the area.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Place {
    pub id: String,
    pub name: String,
    pub pose: Pose,
}

impl Area {
    pub fn holds(&self, p: [f32; 3]) -> bool {
        (0..3).all(|i| p[i] >= self.min[i] && p[i] <= self.max[i])
    }
}

/// How far a point is from a box, 0 inside.
pub fn distance(p: [f32; 3], min: [f32; 3], max: [f32; 3]) -> f32 {
    (0..3).map(|i| (p[i] - p[i].clamp(min[i], max[i])).powi(2)).sum::<f32>().sqrt()
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Collider {
    pub center: [f32; 3],
    pub half: [f32; 3],
    /// Quaternion; absent = upright.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub rotation: Option<[f32; 4]>,
}

/// Lamps that one switch controls. They are no entities: the engine takes 128 lights in a world, and
/// the plugin gives it those that shine around the viewer (docs/ENGINE-GAPS.md E-51).
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct LampGroup {
    pub id: String,
    pub floor: String,
    pub lights: Vec<Lamp>,
    /// Entities shown while the lamps are on.
    pub lit: Vec<String>,
    /// Entities with a shader of our own, drawn with their material's `LIT` one at night while the
    /// lamps are on: pictures of light (`Baked`) are not for them.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub shaded: Vec<String>,
}

/// Something with pictures of the light that falls on it at night (`render.lightmap`): of the sky,
/// and in `layers` of the lamps around it. Only a few lights can shine, and what stands in a room
/// casts no shadow in them (docs/ENGINE-GAPS.md E-02, E-03).
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Baked {
    pub entity: String,
    /// The lamp group of each of the `layers`.
    pub lamps: Vec<String>,
}

/// A pool one can wade in, from its bottom to its surface.
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Water {
    pub min: [f32; 3],
    pub max: [f32; 3],
}

/// Entities that turn about their origin's z axis; at 0 they show twelve.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Clock {
    pub hour: String,
    pub minute: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Lamp {
    pub id: String,
    /// The middle of a rectangle that shines along its -z.
    pub at: [f32; 3],
    pub rotation: [f32; 4],
    pub size: [f32; 2],
    pub color: [f32; 3],
    pub intensity: f32,
    pub range: f32,
    /// The box it stays in, along its axes: half its size, and its middle from `at`.
    pub half: [f32; 3],
    pub offset: [f32; 3],
    /// The box from which its distance counts.
    pub min: [f32; 3],
    pub max: [f32; 3],
}

/// The light of the sky that comes in through the windows of rooms next to each other. The time of
/// day gives it its colour and strength.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Daylight {
    pub light: Lamp,
    pub floor: String,
}

/// The light between the walls of a room, as a picture taken inside it. The engine keeps eight of
/// them and does not ask which are near (docs/ENGINE-GAPS.md E-11), so the plugin chooses.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Probe {
    pub id: String,
    pub floor: String,
    pub kind: ProbeKind,
    /// Where the picture is taken.
    pub at: [f32; 3],
    /// What it lights.
    pub min: [f32; 3],
    pub max: [f32; 3],
    /// The lamp groups that shine in it.
    pub lamps: Vec<String>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ProbeKind {
    Corridor,
    Room,
    /// For all rooms of a storey that have none of their own just then.
    Storey,
}

/// Something with a simpler stand-in for whoever is far from it (GAP: E-05).
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Distant {
    /// Entities, of which one is shown.
    pub near: String,
    pub far: String,
    /// Metres from this box at which the other one is shown.
    pub reach: f32,
    pub min: [f32; 3],
    pub max: [f32; 3],
}

/// How bright and of what colour the sky shines in.
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Sky {
    pub color: [f32; 3],
    pub intensity: f32,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct TimeOfDay {
    pub id: String,
    pub name: String,
    /// Hours and minutes on the clocks.
    pub clock: [u32; 2],
    pub sun: Sun,
    /// Absent: it is night. Nothing comes in through the windows, and rooms have the light of
    /// `Site.baked`.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub daylight: Option<Sky>,
    /// `render.set_environment` arguments: ambient, fog, sky, post.
    pub environment: Value,
    /// The state every lamp group starts this time of day in.
    pub lamps: bool,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Sun {
    /// Degrees clockwise from north where the light comes from.
    pub azimuth: f32,
    pub altitude: f32,
    pub color: [f32; 3],
    pub intensity: f32,
}

/// A camera move of the title and the guided tour.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Shot {
    pub name: String,
    pub from: Look,
    pub to: Look,
    pub seconds: f32,
    /// Vertical field of view in degrees.
    pub fov: f32,
}

#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Look {
    pub eye: [f32; 3],
    pub target: [f32; 3],
}

impl Site {
    pub fn validate(&self) -> Result<()> {
        ensure!(!self.times.is_empty(), "school.site needs a time of day");
        ensure!(!self.tour.is_empty(), "school.site needs a tour shot");
        for t in &self.times {
            ensure!(t.environment.is_object(), "the environment of {} is not an object", t.id);
            ensure!(t.clock[0] < 24 && t.clock[1] < 60, "there is no {:?} o'clock ({})", t.clock, t.id);
        }
        for s in &self.tour {
            ensure!(
                s.seconds.is_finite() && s.seconds >= 1.0,
                "tour shot {} is shorter than a second",
                s.name
            );
        }
        for p in &self.probes {
            for group in &p.lamps {
                ensure!(self.lamps.iter().any(|g| g.id == *group), "the probe {} has unknown lamps {group}", p.id);
            }
        }
        for b in &self.baked {
            for group in &b.lamps {
                ensure!(self.lamps.iter().any(|g| g.id == *group), "{} is lit by unknown lamps {group}", b.entity);
            }
        }
        for c in &self.colliders {
            ensure!(
                c.half.iter().all(|h| h.is_finite() && *h > 0.0),
                "a collider at {:?} has no volume",
                c.center
            );
        }
        Ok(())
    }
}

/// `school.interact`: something the player can use. Its collider moves with the entity.
#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Interact {
    pub name: String,
    /// Middle and half size of the part that is looked at, in the entity's space.
    pub center: [f32; 3],
    pub half: [f32; 3],
    pub action: Use,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Use {
    /// Slides by `offset` in the entity's space.
    Slide { offset: [f32; 3], seconds: f32 },
    /// Turns about the entity's origin; with `both_ways` always away from whoever opens it.
    Swing {
        degrees: f32,
        seconds: f32,
        #[serde(default)]
        both_ways: bool,
    },
    /// Turns a lamp group on or off.
    Switch { group: String },
    /// Lets water run: shows the entity `stream`, while that of the same name with `HUM` after it
    /// sounds. In a description of a room they are a module and a clip.
    Flow { stream: String, hum: String },
}

impl Interact {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.half.iter().all(|h| h.is_finite() && *h > 0.0),
            "school.interact half must be positive"
        );
        if let Use::Slide { seconds, .. } | Use::Swing { seconds, .. } = self.action {
            ensure!(
                seconds.is_finite() && seconds > 0.0,
                "school.interact seconds must be positive"
            );
        }
        Ok(())
    }
}
