//! content/campus/report.json: what the campus costs, against the limits of docs/ACCEPTANCE.md.
use crate::{
    check::{room_file, Problems, CAMPUS},
    compose::Built,
    describe::Source,
};
use anyhow::{ensure, Context, Result};
use serde_json::{json, Map, Value};
use std::{collections::BTreeSet, path::Path};

/// Triangles: A3-1, A3-2, A3-3 and A3-4 (all of the campus, which is more than any view shows).
const SHELL: usize = 3_000;
const FURNITURE: usize = 12_000;
const SMALL: usize = 800;
const ALL: usize = 600_000;
/// What the engine takes (docs/ENGINE-GAPS.md E-27, E-11).
const MODULES: usize = 128;
const LIGHTS: usize = 128;
const ENTITIES: usize = 2_048;
/// Megabytes of textures and meshes, C-4 with room for what the engine itself needs.
const VIDEO_MEMORY: f64 = 1_100.0;

/// Bytes a GLB takes on the graphics card: its pictures as RGBA8 without mip levels (GAP: E-01,
/// E-08) and its geometry. Modules do not share pictures (GAP: E-07).
fn video_memory(glb: &[u8]) -> Result<usize> {
    let word = |at: usize| -> Result<usize> {
        let bytes = glb.get(at..at + 4).context("the file ends early")?;
        Ok(u32::from_le_bytes(bytes.try_into()?) as usize)
    };
    ensure!(glb.starts_with(b"glTF"), "not a GLB");
    let json_end = 20 + word(12)?;
    let gltf: Value = serde_json::from_slice(glb.get(20..json_end).context("the file ends early")?)?;
    let data = glb.get(json_end + 8..).context("no binary part")?;
    let mut bytes = data.len();
    for image in gltf["images"].as_array().into_iter().flatten() {
        let view = image["bufferView"].as_u64().context("a picture outside the file")? as usize;
        let view = &gltf["bufferViews"][view];
        let at = view["byteOffset"].as_u64().unwrap_or(0) as usize;
        let length = view["byteLength"].as_u64().context("a view without a length")? as usize;
        let picture = data.get(at..at + length).context("a picture beyond the end")?;
        ensure!(picture.starts_with(b"\x89PNG") && length > 24, "a picture that is not PNG");
        let side = |at: usize| u32::from_be_bytes([picture[at], picture[at + 1], picture[at + 2], picture[at + 3]]) as usize;
        bytes += side(16) * side(20) * 4;
        bytes -= length;
    }
    Ok(bytes)
}

pub fn report(source: &Source, built: &Built, pack: &Path, problems: &mut Problems) -> Result<Value> {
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
    let mut memory = 0;
    for name in built.placed.iter().map(|(_, mesh)| mesh).collect::<BTreeSet<_>>() {
        let path = pack.join(&kit[name].path);
        let glb = std::fs::read(&path).with_context(|| format!("read {}", path.display()))?;
        let bytes = video_memory(&glb).with_context(|| format!("in {}", path.display()))?;
        let count = built.placed.iter().filter(|(_, mesh)| mesh == name).count();
        memory += bytes;
        let mb = (bytes as f64 / 1e4).round() / 100.0;
        meshes.insert(name.clone(), json!({"count": count, "triangles": kit[name].triangles, "video_mb": mb}));
    }
    let memory = (memory as f64 / 1e5).round() / 10.0;
    if memory > VIDEO_MEMORY {
        problems.add(CAMPUS, "buildings", format!("the campus needs {memory} MB on the graphics card, at most {VIDEO_MEMORY}"));
    }
    // Of something with a stand-in for the distance only one is drawn; the larger one counts.
    let stands_in = |id: &str| built.site.distant.iter().any(|d| d.far == id);
    let shown = built.placed.iter().filter(|(id, _)| !stands_in(id));
    let triangles: usize = shown.map(|(_, mesh)| kit[mesh].triangles).sum();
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
    for (what, n, most) in [("modules", meshes.len(), MODULES), ("lights", lights, LIGHTS), ("entities", entities, ENTITIES)] {
        if n > most {
            problems.add(CAMPUS, "buildings", format!("the campus needs {n} {what}, the engine takes {most}"));
        }
    }
    Ok(json!({
        "total": {
            "entities": entities, "modules": meshes.len(),
            "triangles": triangles, "video_mb": memory, "colliders": built.site.colliders.len(),
            "probes": built.site.probes.len(), "lights": lights, "places": built.site.places.len()
        },
        "limits": {"shell": SHELL, "furniture": FURNITURE, "small": SMALL, "triangles": ALL, "video_mb": VIDEO_MEMORY,
            "modules": MODULES, "lights": LIGHTS, "entities": ENTITIES},
        "rooms": rooms,
        "meshes": meshes,
        "views": views,
    }))
}

/// A few lines of it for the terminal.
pub fn summary(report: &Value) -> String {
    let (total, limits) = (&report["total"], &report["limits"]);
    let mut text = format!(
        "{} entities, {} modules, {} places, {} colliders, {} lights, {} probes\n{} triangles (at most {}), about {} MB of video memory (at most {})\n",
        total["entities"], total["modules"], total["places"], total["colliders"], total["lights"], total["probes"],
        total["triangles"], limits["triangles"], total["video_mb"], limits["video_mb"],
    );
    for (kind, room) in report["rooms"].as_object().into_iter().flatten() {
        text += &format!(
            "  {kind}: {} placed, triangles: shell {}/{}, furniture {}/{}, small {}/{}\n",
            room["count"], room["shell"], limits["shell"], room["furniture"], limits["furniture"], room["small"], limits["small"],
        );
    }
    text
}
