//! Places the kit's modules and writes the world.
use crate::describe::{Building, Floor, Lamps, Placed, Source, UsePart};
use anyhow::{ensure, Context, Result};
use glam::{Quat, Vec3};
use school_schema::{
    Area, Collider, Interact, LampGroup, Site, Use, CAMERA, CAPABILITY, INTERACT, SITE, STEPS, SUN,
    SYSTEM,
};
use serde_json::{json, Map, Value};
use std::collections::{BTreeMap, BTreeSet};

pub struct Built {
    pub world: Value,
    pub manifest: Value,
    pub summary: String,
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
    meshes: BTreeSet<String>,
    site: Site,
    groups: BTreeMap<String, LampGroup>,
    triangles: usize,
}

pub fn compose(source: &Source) -> Result<Built> {
    let p = &source.presentation;
    let mut c = Composer {
        source,
        entities: vec![],
        ids: BTreeSet::new(),
        meshes: BTreeSet::new(),
        site: Site {
            title: source.campus.title.clone(),
            spawn: p.spawn,
            areas: vec![],
            colliders: vec![],
            lamps: vec![],
            times: p.times.clone(),
            tour: p.tour.clone(),
            lamp_budget: p.lamp_budget,
            bounds: BTreeMap::new(),
        },
        groups: BTreeMap::new(),
        triangles: 0,
    };
    for mesh in &source.campus.ground {
        c.place(format!("ground/{mesh}"), mesh, Frame::new([0.0; 3], 0.0), true)?;
    }
    for (placed, (building, floors)) in source.campus.buildings.iter().zip(&source.buildings) {
        c.building(placed, building, floors)?;
    }
    c.finish()
}

impl Composer<'_> {
    fn entity(&mut self, id: String, components: Value) -> Result<()> {
        ensure!(self.ids.insert(id.clone()), "two entities are called {id}");
        self.entities.push(json!({"id": id, "components": components}));
        Ok(())
    }

    fn mesh(&mut self, mesh: &str, shadow: bool) -> Result<Value> {
        let module = self
            .source
            .kit
            .modules
            .get(mesh)
            .with_context(|| format!("the kit has no module {mesh} (run blender/kit.py)"))?;
        self.meshes.insert(mesh.to_owned());
        self.site.bounds.insert(mesh.to_owned(), [module.min, module.max]);
        self.triangles += module.triangles;
        Ok(json!({"mesh": mesh, "cast_shadow": shadow}))
    }

    /// A module with its colliders.
    fn place(&mut self, id: String, mesh: &str, frame: Frame, shadow: bool) -> Result<()> {
        let visual = self.mesh(mesh, shadow)?;
        for solid in &self.source.kit.modules[mesh].colliders {
            let turn = frame.turn * Quat::from_rotation_x(solid.pitch.to_radians());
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

    fn building(&mut self, placed: &Placed, building: &Building, floors: &[Floor]) -> Result<()> {
        let (bay, storey) = (self.source.kit.bay, self.source.kit.storey);
        let base = Frame::new(placed.at, placed.yaw);
        let mut width = 0;
        for (level, floor) in floors.iter().enumerate() {
            let frame = base.child([0.0, level as f32 * storey, 0.0], 0.0);
            let bays = self
                .floor(frame, building, floor, level, floors.len())
                .with_context(|| format!("floor {}", floor.id))?;
            let length = bays as f32 * bay;
            if level == 0 {
                for i in 0..bays {
                    let at = frame.child([i as f32 * bay, 0.0, 0.0], 0.0);
                    self.place(format!("{}/base/{i}", building.id), "base.bay", at, true)?;
                }
                for (end, x) in [("west", 0.0), ("east", length)] {
                    let id = format!("{}/base/{end}", building.id);
                    self.place(id, &format!("base.{end}"), frame.child([x, 0.0, 0.0], 0.0), true)?;
                }
            }
            for (end, x) in [("west", 0.0), ("east", length)] {
                let id = format!("{}/end-{end}", floor.id);
                self.place(id, &format!("end.{end}"), frame.child([x, 0.0, 0.0], 0.0), true)?;
            }
            ensure!(
                level == 0 || bays <= width,
                "floor {} is wider than the one below",
                floor.id
            );
            width = bays;
            if level + 1 == floors.len() {
                let roof = base.child([0.0, floors.len() as f32 * storey, 0.0], 0.0);
                for i in 0..bays {
                    let at = roof.child([i as f32 * bay, 0.0, 0.0], 0.0);
                    self.place(format!("{}/roof/{i}", building.id), "roof.bay", at, true)?;
                }
                for (end, x) in [("west", 0.0), ("east", length)] {
                    let id = format!("{}/roof/{end}", building.id);
                    self.place(id, &format!("roof.{end}"), roof.child([x, 0.0, 0.0], 0.0), true)?;
                }
            }
        }
        Ok(())
    }

    /// Returns the floor's width in bays.
    fn floor(
        &mut self,
        frame: Frame,
        building: &Building,
        floor: &Floor,
        level: usize,
        levels: usize,
    ) -> Result<usize> {
        let source = self.source;
        let bay = source.kit.bay;
        let corridor = format!("{}/corridor", floor.id);
        let mut first = 0;
        for entry in &floor.bays {
            let room = &source.rooms[&entry.room];
            let id = format!("{}/{}", floor.id, entry.id);
            let at = frame.child([first as f32 * bay, 0.0, 0.0], 0.0);
            let width = room.bays as f32 * bay;
            for (n, part) in room.parts.iter().enumerate() {
                if !part.on.holds(level, levels) {
                    continue;
                }
                let place = at.child(part.at, part.yaw);
                self.place(format!("{id}/{}-{n}", part.mesh), &part.mesh, place, !part.small)?;
                if let Some([w, h, d]) = part.solid {
                    self.site.colliders.push(Collider {
                        center: place.point([w / 2.0, h / 2.0, 0.0]),
                        half: [w / 2.0, h / 2.0, d / 2.0],
                        rotation: (!place.turn.is_near_identity()).then(|| place.rotation()),
                    });
                }
            }
            for i in 0..room.bays {
                let place = at.child([i as f32 * bay, 0.0, 0.0], 0.0);
                self.place(format!("{id}/facade-{i}"), &room.facade, place, true)?;
            }
            if let (Some(text), Some(hang)) = (&entry.sign, room.sign) {
                self.place(format!("{id}/sign"), &format!("sign.{text}"), at.child(hang, 0.0), false)?;
            }
            let own = match room.lamps.as_ref().and_then(|l| l.group.as_deref()) {
                Some("corridor") => corridor.clone(),
                Some(other) => anyhow::bail!("room {}: unknown lamp group {other}", entry.room),
                None => id.clone(),
            };
            if let Some(lamps) = &room.lamps {
                self.lamps(&id, &own, &floor.id, lamps, at, true)?;
            }
            for part in &room.uses {
                self.usable(&id, &own, &corridor, part, at)?;
            }
            let name = match &entry.sign {
                Some(sign) => format!("{}  {}", room.name, sign),
                None => room.name.clone(),
            };
            let depth = if room.open { -7.58 } else { -7.5 };
            self.area(&id, &name, &floor.id, at, [0.0, -0.3, depth], [width, 3.4, 0.0]);
            // A probe holds the light of its room, so a closed room does not glow with the sky.
            self.probe(&id, at, [width / 2.0, 1.7, -3.75], [width / 2.0, 1.95, 3.8], 1)?;
            first += room.bays;
        }
        let lamps = &source.corridors.lamps;
        ensure!(lamps.every > 0, "kit/corridors.json: lamps.every must be at least 1");
        for i in 0..first {
            let kind = floor.corridor.get(&i).map_or("window", String::as_str);
            let kind = source
                .corridors
                .kinds
                .get(kind)
                .with_context(|| format!("no corridor kind {kind}"))?;
            let at = frame.child([i as f32 * bay, 0.0, 0.0], 0.0);
            let id = format!("{corridor}/{i}");
            self.place(id.clone(), &kind.mesh, at, true)?;
            self.lamps(&id, &corridor, &floor.id, lamps, at, i % lamps.every == 0)?;
            for part in &kind.uses {
                self.usable(&id, &corridor, &corridor, part, at)?;
            }
        }
        let length = first as f32 * bay;
        if let Some(beyond) = floor.corridor.keys().find(|i| **i >= first) {
            anyhow::bail!("the corridor has no bay {beyond}: the floor is {first} bays wide");
        }
        let name = format!("{} 走廊", floor.name);
        self.area(&corridor, &name, &floor.id, frame, [0.0, -0.3, -10.0], [length, 3.4, -7.5]);
        self.probe(&corridor, frame, [length / 2.0, 1.4, -8.79], [length / 2.0, 1.5, 1.23], 2)?;
        ensure!(first > 0, "building {} has an empty floor", building.id);
        Ok(first)
    }

    fn area(&mut self, id: &str, name: &str, floor: &str, frame: Frame, a: [f32; 3], b: [f32; 3]) {
        let (a, b) = (Vec3::from(frame.point(a)), Vec3::from(frame.point(b)));
        self.site.areas.push(Area {
            id: id.to_owned(),
            name: name.to_owned(),
            floor: floor.to_owned(),
            min: round(a.min(b)),
            max: round(a.max(b)),
        });
    }

    fn probe(&mut self, id: &str, frame: Frame, at: [f32; 3], half: [f32; 3], priority: i32) -> Result<()> {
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
        let visual = self.mesh(&format!("{}.lit", lamps.fixture), false)?;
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

    fn usable(&mut self, id: &str, own: &str, corridor: &str, part: &UsePart, at: Frame) -> Result<()> {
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
        ensure!(
            self.source.sounds.clips.contains_key(&part.sound),
            "{}: no sound {}",
            part.id,
            part.sound
        );
        let visual = self.mesh(&part.mesh, true)?;
        self.entity(
            format!("{id}/{}", part.id),
            json!({
                "core.transform": at.child(part.at, part.yaw).transform(),
                "render.static_mesh": visual,
                "audio.source": {"clip": part.sound, "min_distance": 1.5, "max_distance": 25},
                INTERACT: interact,
            }),
        )
    }

    fn finish(mut self) -> Result<Built> {
        let source = self.source;
        self.site.lamps = std::mem::take(&mut self.groups).into_values().collect();
        self.site.validate()?;
        let known: BTreeSet<_> = self.site.lamps.iter().map(|g| g.id.as_str()).collect();
        for e in &self.entities {
            let group = e.pointer(&format!("/components/{INTERACT}/action/group"));
            if let Some(group) = group.and_then(Value::as_str) {
                ensure!(known.contains(group), "a switch names no lamps: {group}");
            }
        }
        let sounds = &source.sounds;
        for id in [&sounds.music, &sounds.steps] {
            ensure!(sounds.clips.contains_key(id), "no sound {id}");
        }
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
        for mesh in &self.meshes {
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
        let summary = format!(
            "{} entities, {} meshes, {} triangles placed, {} colliders, {} lamp groups",
            self.entities.len(),
            self.meshes.len(),
            self.triangles,
            self.site.colliders.len(),
            self.site.lamps.len(),
        );
        Ok(Built {
            world,
            manifest: json!({"id": "school.campus", "version": 1, "world": "world.json", "capabilities": capabilities}),
            summary,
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
