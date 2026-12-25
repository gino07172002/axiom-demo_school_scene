//! `school`: the campus as a game. Without arguments it starts to play; with arguments it is the
//! engine's whole command line (play, snapshot, scenario, call, ...) that knows the school.
use anyhow::{Context, Result};
use axiom_runtime::{world::RuntimeRegistry, RunMode, RunOptions};
use std::path::{Path, PathBuf};

fn registry() -> RuntimeRegistry {
    axiom_runtime::standard_registry().with(school_plugin::SchoolPlugin)
}

/// `content/campus` beside the executable or in a folder above it, or in the working folder.
fn pack() -> Result<PathBuf> {
    let exe = std::env::current_exe()?;
    let here = std::env::current_dir()?;
    let mut folders = exe.ancestors().skip(1).chain([here.as_path()]);
    folders
        .find(|dir| dir.join("content/campus/manifest.json").is_file())
        .map(|dir| dir.join("content/campus"))
        .context("content/campus is missing (run scripts/build.ps1 -Kit)")
}

fn play(pack: &Path) -> Result<()> {
    let registry = registry();
    let package = axiom_core::ContentPackage::load(pack, &registry.authoring)?;
    let title = package.world.title.clone();
    let data = pack.join("../../data");
    std::fs::create_dir_all(&data)?;
    let options = RunOptions {
        mode: RunMode::Play { player: Some(title) },
        db: data.join("play.sqlite"),
        replace_world: true,
        start_play: true,
        ..Default::default()
    };
    axiom_runtime::run(options, registry, package.world)
}

fn main() {
    if std::env::args_os().len() > 1 {
        return axiom::main_with(registry());
    }
    if let Err(error) = pack().and_then(|pack| play(&pack)) {
        eprintln!("{error:#}");
        std::process::exit(1);
    }
}
