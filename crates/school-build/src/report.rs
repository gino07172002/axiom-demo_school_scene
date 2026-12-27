//! content/campus/report.json: what the campus costs, against the limits of docs/ACCEPTANCE.md.
use crate::{
    check::{room_file, Problems, CAMPUS, LIGHT},
    compose::Built,
    cost::Costs,
    describe::Source,
};
use anyhow::Result;
use serde_json::{json, Map, Value};
use std::collections::BTreeSet;

/// Triangles: A3-1, A3-2, A3-3 and A3-4 (all of the campus from
/// outside: whoever is near enough to something for its better version has most of the rest behind them).
const SHELL: usize = 3_000;
const FURNITURE: usize = 12_000;
const SMALL: usize = 800;
const ALL: usize = 600_000;
/// What the engine takes (docs/ENGINE-GAPS.md E-28, E-11).
const FILES: usize = 512;
const PARTS: usize = 65_536;
const ENTITIES: usize = 2_048;
const VERTICES: usize = 2_000_000;
/// Pictures of the lamps' light by blender/light.py: the engine takes 8 M texels, and each has 2048 x
/// 2048 of 8 bytes.
const LIGHT_MAPS: usize = 2;
const LIGHT_MAP: f64 = 33.6;
/// Megabytes of textures and meshes, C-4 with room for what the engine itself needs.
const VIDEO_MEMORY: f64 = 1_100.0;

pub fn report(source: &Source, built: &Built, costs: &Costs, problems: &mut Problems) -> Result<Value> {
    let kit = &source.kit.modules;
    let mut rooms = Map::new();
    for (kind, room) in &source.rooms {
        let (mut shell, mut furniture, mut small) = (0, 0, 0);
        for part in &room.parts {
            let n = kit[&part.mesh_at(0)].triangles;
            if part.mesh.ends_with(".shell") {
                shell += n;
            } else if part.small {
                small = small.max(n);
            } else {
                furniture += n;
            }
        }
        for part in &room.uses {
            small = small.max(kit[&part.mesh].triangles);
        }
        for (what, n, most) in [("shell", shell, SHELL), ("furniture", furniture, FURNITURE), ("largest small part", small, SMALL)] {
            if n > most {
                problems.add(room_file(kind), "parts", format!("the {what} has {n} triangles, at most {most}"));
            }
        }
        let count = built.site.areas.iter().filter(|a| a.kind == *kind).count();
        rooms.insert(kind.clone(), json!({"count": count, "shell": shell, "furniture": furniture, "small": small}));
    }
    let mut meshes = Map::new();
    for name in built.placed.iter().map(|(_, mesh)| mesh).collect::<BTreeSet<_>>() {
        let count = built.placed.iter().filter(|(_, mesh)| mesh == name).count();
        meshes.insert(name.clone(), json!({"count": count, "triangles": kit[name].triangles}));
    }
    let maps = source.light.maps.len();
    if maps > LIGHT_MAPS {
        problems.add(LIGHT, "maps", format!("{maps} pictures, at most {LIGHT_MAPS}: give modules fewer texels (blender/kit.py)"));
    }
    let memory = (((costs.pictures + costs.geometry) as f64 / 1e6 + maps as f64 * LIGHT_MAP) * 10.0).round() / 10.0;
    if memory > VIDEO_MEMORY {
        problems.add(CAMPUS, "buildings", format!("the campus needs {memory} MB on the graphics card, at most {VIDEO_MEMORY}"));
    }
    // Of something with a stand-in for the distance only one is drawn.
    let all = |hidden: &dyn Fn(&str) -> bool| -> usize {
        built.placed.iter().filter(|(id, _)| !hidden(id)).map(|(_, mesh)| kit[mesh].triangles).sum()
    };
    let triangles = all(&|id| built.site.distant.iter().any(|d| d.near == id));
    let closest = all(&|id| built.site.distant.iter().any(|d| d.far == id));
    if triangles > ALL {
        problems.add(CAMPUS, "buildings", format!("the campus has {triangles} triangles, at most {ALL}"));
    }
    // A picture of every kind of room, from the end of its first camera move.
    let mut kinds = BTreeSet::new();
    let mut views = vec![];
    for place in &built.site.places {
        let area = built.site.areas.iter().find(|a| a.id == place.id);
        let Some(area) = area.filter(|a| a.kind != "corridor" && kinds.insert(&a.kind)) else { continue };
        views.push(json!({"kind": area.kind, "id": place.id, "at": place.pose}));
    }
    let entities = built.world["entities"].as_array().map_or(0, Vec::len);
    // With the sun.
    let lights = built.site.lamps.iter().map(|g| g.lights.len()).sum::<usize>() + built.site.daylights.len() + 1;
    for (what, n, most) in [
        ("model files", costs.files, FILES), ("parts", costs.parts, PARTS), ("entities", entities, ENTITIES),
        ("vertices", costs.vertices, VERTICES),
    ] {
        if n > most {
            problems.add(CAMPUS, "buildings", format!("the campus needs {n} {what}, the engine takes {most}"));
        }
    }
    Ok(json!({
        "total": {
            "entities": entities, "modules": meshes.len(), "parts": costs.parts,
            "triangles": triangles, "triangles_all_near": closest, "vertices": costs.vertices, "video_mb": memory, "colliders": built.site.colliders.len(),
            "probes": built.site.probes.len(), "lights": lights, "places": built.site.places.len()
        },
        "limits": {"shell": SHELL, "furniture": FURNITURE, "small": SMALL, "triangles": ALL, "video_mb": VIDEO_MEMORY,
            "files": FILES, "parts": PARTS, "entities": ENTITIES, "vertices": VERTICES},
        "rooms": rooms,
        "meshes": meshes,
        "views": views,
    }))
}

/// A few lines of it for the terminal.
pub fn summary(report: &Value) -> String {
    let (total, limits) = (&report["total"], &report["limits"]);
    let mut text = format!(
        "{} entities, {} modules, {} parts, {} places, {} colliders, {} lights, {} probes\n{} triangles (at most {}), {} vertices, about {} MB of video memory (at most {})\n",
        total["entities"], total["modules"], total["parts"], total["places"], total["colliders"], total["lights"], total["probes"],
        total["triangles"], limits["triangles"], total["vertices"], total["video_mb"], limits["video_mb"],
    );
    for (kind, room) in report["rooms"].as_object().into_iter().flatten() {
        text += &format!(
            "  {kind}: {} placed, triangles: shell {}/{}, furniture {}/{}, small {}/{}\n",
            room["count"], room["shell"], limits["shell"], room["furniture"], limits["furniture"], room["small"], limits["small"],
        );
    }
    text
}
