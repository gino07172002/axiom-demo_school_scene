//! `school-build [ROOT]`: composes the content pack of the campus from its descriptions.
//!
//! site/campus.json -> site/buildings/*.json -> site/floors/*.json -> kit/rooms/*.json, plus the
//! modules Blender made (content/campus/modules.json). The output is one seamless world: every
//! room, storey and building is placed in it, nothing is loaded while walking.
mod compose;
mod describe;

use anyhow::{Context, Result};
use std::path::PathBuf;

fn main() -> Result<()> {
    let root = std::env::args_os()
        .nth(1)
        .map_or_else(|| PathBuf::from("."), PathBuf::from);
    let source = describe::Source::load(&root)?;
    let pack = root.join("content/campus");
    let built = compose::compose(&source)?;
    copy_audio(&source, &root, &pack)?;
    let write = |name: &str, value: &serde_json::Value| -> Result<()> {
        let path = pack.join(name);
        let mut text = serde_json::to_string_pretty(&shortest(value))?;
        text.push('\n');
        std::fs::write(&path, text).with_context(|| format!("write {}", path.display()))
    };
    write("world.json", &built.world)?;
    write("manifest.json", &built.manifest)?;
    println!("{}", built.summary);
    Ok(())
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
