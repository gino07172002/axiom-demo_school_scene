//! `school-build [ROOT]`: composes the content pack of the campus from its descriptions.
//!
//! site/campus.json -> site/buildings/*.json -> site/floors/*.json -> kit/rooms/*.json, plus the
//! modules Blender made (content/campus/modules.json). The output is one seamless world: every
//! room, storey and building is placed in it, nothing is loaded while walking.
//!
//! Exits with 1 and writes nothing when something is wrong with the descriptions; with 3 when all
//! that is wrong are modules the kit does not have, which are then named on standard output for
//! scripts/build.ps1 to make, or those and light of the lamps that is not baked; with 4 when it is
//! only that light.
mod check;
mod compose;
mod cost;
mod describe;
mod report;

use anyhow::{Context, Result};
use std::path::PathBuf;

fn main() -> Result<()> {
    let root = std::env::args_os()
        .nth(1)
        .map_or_else(|| PathBuf::from("."), PathBuf::from);
    let pack = root.join("content/campus");
    let mut problems = check::Problems::default();
    let source = describe::Source::load(&root, &mut problems)?;
    check::descriptions(&source, &mut problems);
    if !problems.missing.is_empty() && problems.len() == problems.missing_named + problems.dark {
        println!("{}", problems.missing.iter().map(String::as_str).collect::<Vec<_>>().join(","));
        eprint!("{problems}");
        std::process::exit(3);
    }
    // Light takes a while to bake: whatever else is wrong is said first.
    if problems.len() > problems.dark {
        refuse(&problems);
    }
    let built = compose::compose(&source, &mut problems)?;
    if problems.len() > problems.dark {
        refuse(&problems);
    }
    if problems.dark > 0 {
        eprint!("{problems}");
        std::process::exit(4);
    }
    let costs = cost::count(&source.kit, &built, &pack)?;
    let report = report::report(&source, &built, &costs, &mut problems)?;
    refuse(&problems);
    copy_audio(&source, &root, &pack)?;
    std::fs::create_dir_all(pack.join(compose::SHADERS))?;
    for m in source.materials.values() {
        let files = m.textures.iter().map(|t| ("textures", t)).chain([("site/shaders", &m.shader)]);
        for (folder, file) in files {
            std::fs::copy(root.join(folder).join(file), pack.join(compose::SHADERS).join(file)).with_context(|| format!("copy {folder}/{file}"))?;
        }
    }
    let write = |name: &str, value: &serde_json::Value| -> Result<()> {
        let path = pack.join(name);
        let mut text = serde_json::to_string_pretty(&shortest(value))?;
        text.push('\n');
        std::fs::write(&path, text).with_context(|| format!("write {}", path.display()))
    };
    write("world.json", &built.world)?;
    write("manifest.json", &built.manifest)?;
    write("report.json", &report)?;
    print!("{}", report::summary(&report));
    Ok(())
}

fn refuse(problems: &check::Problems) {
    if !problems.is_empty() {
        eprint!("The campus was not built:\n{problems}");
        std::process::exit(1);
    }
}

/// Numbers as short as their `f32` allows (3.4, not 3.4000000953674316), for readable diffs.
fn shortest(value: &serde_json::Value) -> serde_json::Value {
    use serde_json::Value;
    match value {
        Value::Number(n) if n.is_f64() => n
            .as_f64()
            .and_then(|v| (v as f32).to_string().parse::<f64>().ok())
            .map_or_else(|| value.clone(), Value::from),
        Value::Array(items) => items.iter().map(shortest).collect(),
        Value::Object(map) => map.iter().map(|(k, v)| (k.clone(), shortest(v))).collect(),
        other => other.clone(),
    }
}

fn copy_audio(source: &describe::Source, root: &std::path::Path, pack: &std::path::Path) -> Result<()> {
    std::fs::create_dir_all(pack.join("audio"))?;
    for file in source.sounds.files() {
        let from = root.join("audio").join(file);
        std::fs::copy(&from, pack.join("audio").join(file))
            .with_context(|| format!("copy {}", from.display()))?;
    }
    Ok(())
}
