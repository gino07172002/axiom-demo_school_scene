//! `school`: the campus as a game. Without arguments it starts to play; with arguments it is the
//! engine's whole command line (play, snapshot, scenario, call, ...) that knows the school.
use anyhow::{Context, Result};
use axiom_core::{Store, World};
use axiom_runtime::{world::RuntimeRegistry, RunMode, RunOptions};
use std::{
    path::{Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};

/// Nearly all of the GPU's time goes into lighting pixels, and a laptop slows down when it gets hot,
/// so the window starts small. It can be made larger; the engine does not go below 960 x 600 logical
/// pixels, 1440 x 900 on a display at 150 %.
const WINDOW: (u32, u32) = (1280, 720);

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

/// Moves a database aside that this version cannot open. The engine checks the world stored in it
/// before it takes the new one, so a change to the format of the site would end the game at the
/// start. GAP: E-19
fn set_aside_if_stale(db: &Path, registry: &RuntimeRegistry, world: &World) -> Result<()> {
    if !db.is_file() {
        return Ok(());
    }
    let Err(error) = Store::open_with(db, registry.authoring.clone(), world.clone()) else {
        return Ok(());
    };
    let seconds = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    let old = db.with_extension(format!("old-{seconds}.sqlite"));
    // Fails while another program has the file open, which is then what is wrong with it.
    std::fs::rename(db, &old).with_context(|| format!("{}: {error:#}", db.display()))?;
    for end in ["-wal", "-shm"] {
        let side = |path: &Path| PathBuf::from(format!("{}{end}", path.display()));
        if side(db).is_file() {
            std::fs::rename(side(db), side(&old))?;
        }
    }
    eprintln!("{} is from another version ({error:#}); kept as {}", db.display(), old.display());
    Ok(())
}

fn play(pack: &Path) -> Result<()> {
    let registry = registry();
    let package = axiom_core::ContentPackage::load(pack, &registry.authoring)?;
    let title = package.world.title.clone();
    let data = pack.join("../../data");
    std::fs::create_dir_all(&data)?;
    let db = data.join("play.sqlite");
    set_aside_if_stale(&db, &registry, &package.world)?;
    let options = RunOptions {
        mode: RunMode::Play { player: Some(title) },
        db,
        replace_world: true,
        start_play: true,
        window_size: Some(WINDOW),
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
