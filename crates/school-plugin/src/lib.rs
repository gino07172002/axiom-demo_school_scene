//! The school as a playable place: walking, things to use, lamps, the time of day, the guided
//! tour and the HUD. Content comes from `school-build`; nothing here knows a room by name.
mod hud;
mod map;
mod play;
mod probes;
mod walk;

use anyhow::Result;
use axiom_core::{Registry, SystemDescriptor};
use axiom_runtime::world::{Plugin, RuntimeRegistry, RuntimeSystem};
use school_schema::{Interact, Site, CAPABILITY, INTERACT, SITE, SYSTEM};
use serde_json::{json, Value};

pub struct SchoolPlugin;

impl Plugin for SchoolPlugin {
    fn id(&self) -> &str {
        "school"
    }
    fn version(&self) -> &str {
        env!("CARGO_PKG_VERSION")
    }
    fn register(&self, r: &mut RuntimeRegistry) {
        authoring(&mut r.authoring);
        r.factories.insert(SYSTEM.into(), |state| {
            Ok(Box::new(play::Play::new(state)?) as Box<dyn RuntimeSystem>)
        });
    }
}

/// The arguments of the actions: checked when a command is accepted, read when it runs.
mod args {
    use anyhow::{ensure, Result};
    use serde::{de::DeserializeOwned, Deserialize};
    use serde_json::Value;

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct SetMode {
        pub mode: crate::play::Mode,
        #[serde(default)]
        pub fade: bool,
    }
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct Go {
        pub id: String,
        #[serde(default)]
        pub fade: bool,
    }
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct ShowSheet {
        pub building: Option<String>,
        #[serde(default)]
        pub level: usize,
    }
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct SetTime {
        pub id: Option<String>,
        pub seconds: Option<f32>,
    }
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct SetQuality {
        pub level: crate::play::Quality,
    }
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct UseIt {
        pub id: String,
    }
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct Tour {
        pub step: i64,
    }
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct Nothing {}

    pub fn read<T: DeserializeOwned>(v: &Value) -> Result<T> {
        Ok(serde_json::from_value(v.clone())?)
    }
    pub fn time(v: &Value) -> Result<SetTime> {
        let args: SetTime = read(v)?;
        let ok = args.seconds.map_or(true, |s| (0.0..=10.0).contains(&s));
        ensure!(ok, "seconds must be 0..10");
        Ok(args)
    }
    pub fn place(v: &Value) -> Result<school_schema::Pose> {
        let pose: school_schema::Pose = read(v)?;
        let all = [pose.yaw, pose.pitch];
        ensure!(
            pose.at.iter().chain(&all).all(|v| v.is_finite()),
            "a pose must be finite"
        );
        Ok(pose)
    }
    pub fn tour(v: &Value) -> Result<Tour> {
        let args: Tour = read(v)?;
        ensure!(args.step.abs() == 1, "step must be 1 or -1");
        Ok(args)
    }
}

fn authoring(r: &mut Registry) {
    r.capabilities.insert(CAPABILITY.into(), 1);
    r.component(
        INTERACT,
        CAPABILITY,
        json!({
            "name": "shown in the prompt",
            "center": "[x,y,z] middle of the part to look at, in the entity's space",
            "half": "[x,y,z] its half size",
            "action": "{kind: slide, offset, seconds} | {kind: swing, degrees, seconds, both_ways} | {kind: switch, group}"
        }),
        |v| serde_json::from_value::<Interact>(v.clone())?.validate(),
    );
    r.resource(
        SITE,
        CAPABILITY,
        json!({"note": "written by school-build: spawn, areas, places, colliders, lamps, times, tour"}),
        |v| serde_json::from_value::<Site>(v.clone())?.validate(),
    );
    let mut action = |name: &str, schema: Value, check: fn(&Value) -> Result<()>| {
        r.action(name, CAPABILITY, schema, check);
    };
    action("school.mode", json!({"mode": "title | tour | walk | map | photo", "fade?": "through black"}), |v| {
        args::read::<args::SetMode>(v).map(drop)
    });
    action(
        "school.time",
        json!({"id?": "a time of day; absent = the next one", "seconds?": "0..10, the change"}),
        |v| args::time(v).map(drop),
    );
    action("school.quality", json!({"level": "high | low: no ambient occlusion, half the lamps"}), |v| {
        args::read::<args::SetQuality>(v).map(drop)
    });
    action("school.use", json!({"id": "entity with school.interact"}), |v| {
        args::read::<args::UseIt>(v).map(drop)
    });
    action(
        "school.place",
        json!({"at": "[x,y,z] feet", "yaw": "degrees clockwise from north", "pitch?": "degrees up"}),
        |v| args::place(v).map(drop),
    );
    action(
        "school.go",
        json!({"id": "a place of school.site: a room, corridor or roof", "fade?": "through black, and walk there"}),
        |v| args::read::<args::Go>(v).map(drop),
    );
    action(
        "school.map",
        json!({"building?": "its name in school.site; absent = the whole campus", "level?": "0 = the lowest"}),
        |v| args::read::<args::ShowSheet>(v).map(drop),
    );
    action("school.close_map", json!({}), |v| args::read::<args::Nothing>(v).map(drop));
    action("school.tour", json!({"step": "1 | -1"}), |v| args::tour(v).map(drop));
    action("school.inspect", json!({}), |v| args::read::<args::Nothing>(v).map(drop));
    r.systems.insert(
        SYSTEM.into(),
        SystemDescriptor {
            id: SYSTEM.into(),
            capability: CAPABILITY.into(),
            phase: 20,
            reads: vec![INTERACT.into(), SITE.into()],
            writes: vec!["core.transform".into(), "render.light".into()],
            after: vec![],
        },
    );
}
