//! The system `school.play`.
use crate::{
    args,
    map::{view_of, View},
    probes::Probes,
    walk::{Input, Walker},
};
use anyhow::{ensure, Context, Result};
use axiom_core::{AreaLight, AreaShape, LightClip, LightKind, RenderLight};
use axiom_runtime::{
    plugin_hud::Hud,
    presentation::{RenderFrame, SceneLight},
    world::{ActionMap, RuntimeState, RuntimeSystem, FIXED_DT},
};
use glam::{Quat, Vec3};
use rapier3d::prelude::ColliderHandle;
use school_schema::{distance, Interact, Lamp, Pose, Site, Sky, TimeOfDay, Use, CAMERA, HUM, INTERACT, LIT, PROBE, SITE, SKY, STEPS, SUN, WADING};
use serde_json::{json, Value};
use std::{any::Any, collections::{BTreeMap, HashMap}, sync::Arc};

const REACH: f32 = 2.2;
/// Seconds of a tour shot that are spent fading in and, again, fading out.
const FADE: f32 = 0.7;
/// Seconds until the picture is black on the way to somewhere else, and until it is back.
const COVER: f32 = 0.35;
const UNCOVER: f32 = 0.45;
/// The longest it stays black for the reflections of the new place to be baked.
const HOLD: f32 = 2.5;
/// Half the width of what the sun's shadow covers around a room, or as much as a larger one needs.
const ROOM_SHADOW: f32 = 13.0;
/// The same elsewhere. The world has a larger one, by which the engine leaves out what casts a shadow.
const SHADOW: f32 = 26.0;
/// How long it takes to change to another time of day.
const DUSK: f32 = 3.0;
/// While the light outside changes, the probes are baked this often, in seconds.
const REBAKE: f32 = 0.5;

#[derive(Clone, Copy, PartialEq, Debug, serde::Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Mode {
    /// Camera moves between places, with the menu.
    Title,
    /// The same moves with captions.
    Tour,
    Walk,
    /// The plan of the campus lies over the picture.
    Map,
    /// Nothing is drawn over the picture (screenshots).
    Photo,
}

impl Mode {
    fn name(self) -> &'static str {
        match self {
            Mode::Title => "title",
            Mode::Tour => "tour",
            Mode::Walk => "walk",
            Mode::Map => "map",
            Mode::Photo => "photo",
        }
    }
}

/// Something to use, and how far it is opened.
pub struct Usable {
    pub id: String,
    pub what: Interact,
    slot: usize,
    at: Vec3,
    turn: Quat,
    handle: ColliderHandle,
    pub open: bool,
    /// 0 closed .. 1 open.
    amount: f32,
    /// Opens the other way round, away from somebody on the side it would turn to.
    other_way: bool,
}

impl Usable {
    fn pose(&self, amount: f32) -> (Vec3, Quat) {
        let eased = amount * amount * (3.0 - 2.0 * amount);
        match &self.what.action {
            Use::Slide { offset, .. } => (self.at + self.turn * Vec3::from(*offset) * eased, self.turn),
            Use::Swing { degrees, .. } => {
                let degrees = if self.other_way { -degrees } else { *degrees };
                (self.at, self.turn * Quat::from_rotation_y((degrees * eased).to_radians()))
            }
            Use::Switch { .. } | Use::Flow { .. } => (self.at, self.turn),
        }
    }
    fn middle(&self, (at, turn): (Vec3, Quat)) -> Vec3 {
        at + turn * Vec3::from(self.what.center)
    }
}

/// How much the picture may cost.
#[derive(Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Quality {
    High,
    /// No ambient occlusion, and fewer lamps shine at once.
    Low,
}

/// What changes little by little from one time of day to another; the environment does in the engine.
#[derive(Clone, Copy, Debug, PartialEq)]
struct Outside {
    /// Degrees: where the light comes from, clockwise from north, and how high.
    azimuth: f32,
    altitude: f32,
    color: Vec3,
    intensity: f32,
    sky_color: Vec3,
    sky: f32,
    /// Minutes since twelve.
    clock: f32,
}

impl Outside {
    fn of(time: &TimeOfDay) -> Self {
        let sky = time.daylight.unwrap_or(Sky { color: [1.0; 3], intensity: 0.0 });
        Self {
            azimuth: time.sun.azimuth,
            altitude: time.sun.altitude,
            color: time.sun.color.into(),
            intensity: time.sun.intensity,
            sky_color: sky.color.into(),
            sky: sky.intensity,
            clock: (time.clock[0] % 12 * 60 + time.clock[1]) as f32,
        }
    }

    /// `t` 0..1. By day the sun moves; to and from the night (`other_body`) one light sets and the
    /// other one rises, for the moon is no sun that went elsewhere.
    fn towards(self, to: Self, t: f32, other_body: bool) -> Self {
        let mix = |a: f32, b: f32| a + (b - a) * t;
        let clock = self.clock + (to.clock - self.clock).rem_euclid(720.0) * t;
        let common = Self { sky_color: self.sky_color.lerp(to.sky_color, t), sky: mix(self.sky, to.sky), clock, ..self };
        if other_body {
            let (body, share) = if t < 0.5 { (self, 1.0 - 2.0 * t) } else { (to, 2.0 * t - 1.0) };
            let (azimuth, altitude) = (body.azimuth, (body.altitude * (0.4 + 0.6 * share)).max(2.0));
            return Self { azimuth, altitude, color: body.color, intensity: body.intensity * share, ..common };
        }
        let turn = (to.azimuth - self.azimuth + 180.0).rem_euclid(360.0) - 180.0;
        Self {
            azimuth: self.azimuth + turn * t,
            altitude: mix(self.altitude, to.altitude),
            color: self.color.lerp(to.color, t),
            intensity: mix(self.intensity, to.intensity),
            ..common
        }
    }
}

/// On the way to another time of day.
struct Change {
    from: Outside,
    /// From or to the night.
    other_body: bool,
    age: f32,
    seconds: f32,
}

/// Where a dark moment leads.
enum Next {
    Mode(Mode),
    /// To a place, to walk there.
    Go(Pose),
}

/// The picture goes black, something else happens, and it comes back.
struct Curtain {
    /// Absent once it has happened.
    next: Option<Next>,
    /// 0 = the picture, 1 = black.
    dark: f32,
    /// Seconds it has been black since.
    held: f32,
}

impl Curtain {
    fn to(next: Next) -> Self {
        Self { next: Some(next), dark: 0.0, held: 0.0 }
    }

    /// What is to happen now that nothing can be seen. `ready`: the new place can be shown.
    fn step(&mut self, seconds: f32, ready: bool) -> Option<Next> {
        if self.next.is_some() {
            self.dark = (self.dark + seconds / COVER).min(1.0);
            return if self.dark >= 1.0 { self.next.take() } else { None };
        }
        if self.is_closed() {
            self.held += seconds;
            // What is missing at the new place is known only after a step there.
            if self.held < 0.05 || !(ready || self.held >= HOLD) {
                return None;
            }
        }
        self.dark = (self.dark - seconds / UNCOVER).max(0.0);
        None
    }

    fn is_closed(&self) -> bool {
        self.dark >= 1.0
    }

    /// The person can do nothing until the picture comes back.
    fn holds(&self) -> bool {
        self.next.is_some() || self.is_closed()
    }

    fn is_over(&self) -> bool {
        self.next.is_none() && self.dark <= 0.0
    }
}

pub struct Play {
    pub site: Site,
    pub mode: Mode,
    pub time: usize,
    pub quality: Quality,
    pub usables: Vec<Usable>,
    /// Index of the usable the crosshair is on.
    pub focus: Option<usize>,
    /// By index of `site.lamps`.
    pub lamps: Vec<bool>,
    pub shot: usize,
    pub shot_time: f32,
    /// The sheet of the map that is open or was last.
    pub view: View,
    /// What the map lies over.
    behind: Mode,
    curtain: Option<Curtain>,
    /// Probes are being baked.
    baking: bool,
    walker: Walker,
    sun_slot: usize,
    camera_slot: usize,
    probe_slot: usize,
    sky_slot: Option<usize>,
    probes: Probes,
    held: BTreeMap<&'static str, bool>,
    outside: Outside,
    change: Option<Change>,
    /// The time of day whose lamps burn; it becomes `time` in the course of a change.
    lit_time: usize,
    /// By entity in `site.baked`, the lamp groups there.
    baked: HashMap<String, Vec<usize>>,
    /// The lamps and windows that light what the viewer sees.
    shining: Vec<SceneLight>,
}

impl Play {
    pub fn new(state: &mut RuntimeState) -> Result<Self> {
        let site: Site = state.compiled.source.resource(SITE)?;
        let mut walker = Walker::new(&site.colliders, site.spawn);
        let mut usables = vec![];
        for (slot, entity) in state.compiled.entities.iter().enumerate() {
            let Some(value) = entity.components.get(INTERACT) else {
                continue;
            };
            let what: Interact = serde_json::from_value(value.clone())?;
            if let Use::Switch { group } = &what.action {
                let known = site.lamps.iter().any(|g| g.id == *group);
                ensure!(known, "{} switches unknown lamps {group}", entity.id);
            }
            if let Use::Flow { stream, .. } = &what.action {
                for id in [stream.clone(), format!("{stream}{HUM}")] {
                    ensure!(state.compiled.indices.contains_key(&id), "{} opens an unknown stream {id}", entity.id);
                }
            }
            let t = entity.transform.as_ref();
            let t = t.with_context(|| format!("{} needs core.transform", entity.id))?;
            let (at, turn) = (Vec3::from(t.position), Quat::from_array(t.rotation));
            let middle = at + turn * Vec3::from(what.center);
            usables.push(Usable {
                id: entity.id.clone(),
                handle: walker.insert(what.half, middle, turn),
                what,
                slot,
                at,
                turn,
                open: false,
                amount: 0.0,
                other_way: false,
            });
        }
        let lit = site.lamps.iter().flat_map(|g| &g.lit);
        let distant = site.distant.iter().flat_map(|d| [&d.near, &d.far]);
        for id in lit.chain(distant) {
            ensure!(state.compiled.indices.contains_key(id), "{SITE} names an unknown entity {id}");
        }
        let slot = |id: &str| state.compiled.indices.get(id).copied().with_context(|| format!("no entity {id}"));
        let sun_slot = slot(SUN)?;
        let camera_slot = slot(CAMERA)?;
        let probe_slot = slot(PROBE)?;
        ensure!(state.compiled.entities[probe_slot].reflection_probe.is_some(), "{PROBE} needs render.reflection_probe");
        slot(STEPS)?;
        slot(WADING)?;
        let group = |id: &str| site.lamps.iter().position(|g| g.id == id).with_context(|| format!("no lamps {id}"));
        let mut baked = HashMap::new();
        for b in &site.baked {
            baked.insert(b.entity.clone(), b.lamps.iter().map(|id| group(id)).collect::<Result<_>>()?);
        }
        for id in site.clocks.iter().flat_map(|c| [&c.hour, &c.minute]) {
            slot(id)?;
        }
        let mut play = Self {
            lamps: vec![false; site.lamps.len()],
            mode: Mode::Title,
            time: 0,
            quality: Quality::High,
            usables,
            focus: None,
            shot: 0,
            shot_time: 0.0,
            view: View::Campus,
            behind: Mode::Title,
            curtain: None,
            baking: false,
            walker,
            sun_slot,
            camera_slot,
            probe_slot,
            sky_slot: state.compiled.indices.get(SKY).copied(),
            probes: Probes::new(),
            held: BTreeMap::new(),
            outside: Outside::of(&site.times[0]),
            change: None,
            lit_time: 0,
            baked,
            shining: vec![],
            site,
        };
        for light in play.site.lamps.iter().flat_map(|g| &g.lights).chain(play.site.daylights.iter().map(|d| &d.light)) {
            scene_light(light).light.validate().with_context(|| format!("{SITE}: the light {}", light.id))?;
        }
        play.lamps.fill(play.site.times[0].lamps);
        play.apply_outside(state)?;
        play.apply_lamps(state)?;
        set_enabled(state, PROBE, false)?;
        for usable in &play.usables {
            if let Use::Flow { stream, .. } = &usable.what.action {
                set_enabled(state, stream, false)?;
            }
        }
        Ok(play)
    }

    /// The sun and the clocks.
    fn apply_outside(&self, state: &mut RuntimeState) -> Result<()> {
        let now = &self.outside;
        // Light shines along the entity's -z.
        let turn = Quat::from_rotation_y(-(now.azimuth + 180.0).to_radians())
            * Quat::from_rotation_x(-now.altitude.to_radians());
        let transform = state.transforms[self.sun_slot].as_mut();
        transform.context("the sun needs core.transform")?.rotation = turn.to_array();
        let light = state.compiled.entities[self.sun_slot].light.as_mut();
        let light = light.context("the sun needs render.light")?;
        (light.color, light.intensity) = (now.color.to_array(), now.intensity);
        for clock in &self.site.clocks {
            for (id, minutes) in [(&clock.hour, 720.0), (&clock.minute, 60.0)] {
                let slot = state.compiled.indices[id];
                let still = state.compiled.entities[slot].transform.as_ref().context("a clock needs core.transform")?;
                let turned = Quat::from_array(still.rotation) * Quat::from_rotation_z(-std::f32::consts::TAU * now.clock / minutes);
                state.transforms[slot].as_mut().context("a clock needs core.transform")?.rotation = turned.to_array();
            }
        }
        Ok(())
    }

    /// Whether rooms have the light of `site.baked`.
    fn night(&self) -> bool {
        self.site.times[self.lit_time].daylight.is_none()
    }

    fn set_time(&mut self, state: &mut RuntimeState, index: usize, seconds: f32) -> Result<()> {
        let other_body = self.night() != self.site.times[index].daylight.is_none();
        self.time = index;
        self.apply_environment(state, seconds)?;
        self.change = Some(Change { from: self.outside, other_body, age: 0.0, seconds });
        if seconds == 0.0 {
            self.go_on(state, 0.0)?;
        }
        self.apply_lamps(state)
    }

    /// The change to another time of day.
    fn go_on(&mut self, state: &mut RuntimeState, seconds: f32) -> Result<()> {
        let Some(change) = &mut self.change else { return Ok(()) };
        let before = (change.age / REBAKE) as u32;
        change.age += seconds;
        let t = if change.age < change.seconds { change.age / change.seconds } else { 1.0 };
        let eased = t * t * (3.0 - 2.0 * t);
        let time = &self.site.times[self.time];
        self.outside = change.from.towards(Outside::of(time), eased, change.other_body);
        // The light of `site.baked` goes with a night sky: lamps go on when it is almost dark and off
        // when it begins to dawn.
        let turning = match (change.other_body, time.daylight) {
            (false, _) => 0.5,
            (true, None) => 0.85,
            (true, Some(_)) => 0.15,
        };
        if eased >= turning && self.lit_time != self.time {
            self.lit_time = self.time;
            self.lamps.fill(time.lamps);
        }
        if t == 1.0 || (change.age / REBAKE) as u32 > before {
            self.probes.renew();
        }
        if t == 1.0 {
            self.change = None;
        }
        self.apply_outside(state)
    }

    fn apply_environment(&self, state: &mut RuntimeState, seconds: f32) -> Result<()> {
        let mut args = self.site.times[self.time].environment.clone();
        args["duration"] = json!(seconds);
        if self.quality == Quality::Low {
            if let Some(post) = args.get_mut("post").and_then(Value::as_object_mut) {
                post.remove("ssao");
            }
        }
        state.queue_call("render", "set_environment", args)
    }

    /// Where the picture is taken from.
    pub fn look(&self) -> (Vec3, Vec3, Option<f32>) {
        if !matches!(self.scene(), Mode::Title | Mode::Tour) {
            return (self.walker.eye(), self.walker.forward(), None);
        }
        let shot = &self.site.tour[self.shot];
        let t = (self.shot_time / shot.seconds).clamp(0.0, 1.0);
        // Mostly even speed with a soft start and end.
        let t = t * 0.75 + t * t * (3.0 - 2.0 * t) * 0.25;
        let mix = |a: [f32; 3], b: [f32; 3]| Vec3::from(a).lerp(b.into(), t);
        let eye = mix(shot.from.eye, shot.to.eye);
        let forward = (mix(shot.from.target, shot.to.target) - eye).normalize_or(Vec3::NEG_Z);
        (eye, forward, Some(shot.fov))
    }

    /// 0 = the picture, 1 = black, between two shots.
    pub fn fade(&self) -> f32 {
        let curtain = self.curtain.as_ref().map_or(0.0, |c| c.dark);
        if !matches!(self.mode, Mode::Title | Mode::Tour) {
            return curtain;
        }
        let left = self.site.tour[self.shot].seconds - self.shot_time;
        (1.0 - self.shot_time.min(left) / FADE).clamp(curtain, 1.0)
    }

    /// On the way to somewhere else: no menu is shown.
    pub fn leaving(&self) -> bool {
        self.curtain.is_some()
    }

    /// What is seen, be it through the map.
    fn scene(&self) -> Mode {
        if self.mode == Mode::Map { self.behind } else { self.mode }
    }

    /// Where the person stands and which way they look, in radians clockwise from north.
    pub fn stand(&self) -> (Vec3, f32) {
        let forward = self.walker.forward();
        (self.walker.feet(), forward.x.atan2(-forward.z))
    }

    pub fn area(&self) -> Option<&school_schema::Area> {
        let p = (self.walker.feet() + Vec3::Y).to_array();
        self.site.areas.iter().find(|a| a.holds(p))
    }

    /// Lit tubes follow the switches. At night no light shines, for rooms have that of `site.baked`.
    /// By day only a few can (GAP: E-03): indoors the nearest of the same storey, outdoors first those
    /// that may be in the picture.
    fn apply_lamps(&mut self, state: &mut RuntimeState) -> Result<()> {
        let (eye, forward, _) = self.look();
        let area = self.site.areas.iter().find(|a| a.holds(eye.to_array()));
        let here = area.map(|a| &a.floor);
        let shines = |floor: &String| here.map_or(true, |f| f == floor);
        let night = self.night();
        let mut lamps = vec![];
        for (group, on) in self.site.lamps.iter().zip(&self.lamps) {
            for id in &group.lit {
                set_enabled(state, id, *on)?;
            }
            // From a corridor one sees the halls at both its ends, but little of the rooms beside it.
            let own = if area.is_some_and(|a| a.id == group.id) { 1.0 / 3.0 } else { 1.0 };
            for lamp in &group.lights {
                if *on && !night && shines(&group.floor) {
                    let unseen = area.is_none() && out_of_view(eye, forward, lamp.min, lamp.max);
                    let last = if unseen { 1000.0 } else { 0.0 };
                    lamps.push((last + own * distance(eye.to_array(), lamp.min, lamp.max), lamp));
                }
            }
        }
        let budget = match self.quality {
            Quality::High => self.site.lamp_budget,
            Quality::Low => self.site.lamp_budget.div_ceil(2),
        };
        let mut windows = vec![];
        for window in &self.site.daylights {
            if self.outside.sky > 0.0 && shines(&window.floor) {
                windows.push((distance(eye.to_array(), window.light.min, window.light.max), &window.light));
            }
        }
        let sky = (self.outside.sky_color, self.outside.sky);
        let windows = nearest(windows, self.site.daylight_budget).map(|l| window_light(l, sky));
        self.shining = nearest(lamps, budget).map(scene_light).chain(windows).collect();
        for thing in &self.site.distant {
            // A little further back than there, so that it does not flicker at the border.
            let was_far = state.disabled_entities.contains(&thing.near);
            let reach = if was_far { thing.reach - 0.5 } else { thing.reach };
            let far = distance(eye.to_array(), thing.min, thing.max) > reach;
            set_enabled(state, &thing.near, !far)?;
            set_enabled(state, &thing.far, far)?;
        }
        Ok(())
    }

    fn activate(&mut self, state: &mut RuntimeState, index: usize) -> Result<()> {
        let usable = &mut self.usables[index];
        if let Use::Switch { group } = &usable.what.action {
            let lamp = self.site.lamps.iter().position(|g| g.id == *group);
            let lamp = lamp.context("a switch without lamps")?;
            self.lamps[lamp] = !self.lamps[lamp];
        } else {
            usable.open = !usable.open;
            if matches!(usable.what.action, Use::Swing { both_ways: true, .. }) && usable.amount == 0.0 {
                let user = self.walker.eye();
                let room = [true, false].map(|other| {
                    usable.other_way = other;
                    usable.middle(usable.pose(1.0)).distance_squared(user)
                });
                usable.other_way = room[0] > room[1];
            }
            if let Use::Flow { stream, .. } = &usable.what.action {
                set_enabled(state, stream, usable.open)?;
                let hum = json!({"id": format!("{stream}{HUM}")});
                state.queue_call("audio", if usable.open { "play" } else { "stop" }, hum)?;
            }
        }
        state.queue_call("audio", "play", json!({"id": usable.id, "restart": true}))
    }

    /// Whether the thing is on or open, for the prompt.
    pub fn is_on(&self, usable: &Usable) -> bool {
        match &usable.what.action {
            Use::Switch { group } => {
                let lamp = self.site.lamps.iter().position(|g| g.id == *group);
                lamp.is_some_and(|i| self.lamps[i])
            }
            _ => usable.open,
        }
    }

    fn move_doors(&mut self, state: &mut RuntimeState) {
        for i in 0..self.usables.len() {
            let u = &self.usables[i];
            let (Use::Slide { seconds, .. } | Use::Swing { seconds, .. }) = u.what.action else {
                continue;
            };
            let goal = f32::from(u8::from(u.open));
            if u.amount == goal {
                continue;
            }
            let step = FIXED_DT / seconds;
            let next = if goal > u.amount { (u.amount + step).min(1.0) } else { (u.amount - step).max(0.0) };
            let pose = u.pose(next);
            // Somebody in the way: the door waits.
            if self.walker.try_move(u.handle, u.middle(pose), pose.1) {
                if let Some(t) = state.transforms[u.slot].as_mut() {
                    (t.position, t.rotation) = (pose.0.to_array(), pose.1.to_array());
                }
                self.usables[i].amount = next;
            }
        }
    }

    /// Goes there through black; what is asked for meanwhile is not heard.
    fn leave_for(&mut self, next: Next) {
        if self.curtain.is_none() {
            self.curtain = Some(Curtain::to(next));
        }
    }

    /// The heading of the map.
    pub fn sheet_name(&self) -> String {
        match self.view {
            View::Campus => self.site.title.clone(),
            View::Level(building, level) => {
                let building = &self.site.map.buildings[building];
                format!("{} {}", building.name, building.levels[level].name).trim_end().to_owned()
            }
        }
    }

    fn close_map(&mut self) {
        self.mode = self.behind;
    }

    fn draw_curtain(&mut self) {
        let Some(curtain) = &mut self.curtain else { return };
        let next = curtain.step(FIXED_DT, !self.baking);
        if curtain.is_over() {
            self.curtain = None;
        }
        match next {
            Some(Next::Mode(mode)) => self.set_mode(mode),
            Some(Next::Go(pose)) => {
                self.set_mode(Mode::Walk);
                self.walker.place(pose);
            }
            None => {}
        }
    }

    fn set_mode(&mut self, mode: Mode) {
        if mode == Mode::Map {
            if self.mode != Mode::Map {
                self.behind = self.mode;
            }
            self.view = view_of(&self.site.map, self.area().map(|a| a.id.as_str()));
        }
        self.mode = mode;
        self.focus = None;
        if matches!(mode, Mode::Title | Mode::Tour) {
            (self.shot, self.shot_time) = (0, 0.0);
        }
    }

    fn turn_page(&mut self, step: i64) {
        let n = self.site.tour.len() as i64;
        self.shot = (self.shot as i64 + step).rem_euclid(n) as usize;
        self.shot_time = 0.0;
    }

    /// True on the step a button goes down.
    fn pressed(&mut self, input: &ActionMap, name: &'static str) -> bool {
        let now = input.pressed(name);
        let before = self.held.insert(name, now).unwrap_or(false);
        now && !before
    }

    fn advance(&mut self, state: &mut RuntimeState, input: &ActionMap) -> Result<()> {
        let use_it = self.pressed(input, "use") | self.pressed(input, "use.mouse");
        if self.pressed(input, "time") {
            let next = (self.time + 1) % self.site.times.len();
            self.set_time(state, next, DUSK)?;
        }
        let (title, map) = (self.pressed(input, "title"), self.pressed(input, "map"));
        self.draw_curtain();
        let held = self.curtain.as_ref().is_some_and(Curtain::holds);
        if self.curtain.is_none() {
            match self.mode {
                Mode::Map if title || map => self.close_map(),
                Mode::Title | Mode::Walk | Mode::Tour if map => self.set_mode(Mode::Map),
                Mode::Walk | Mode::Tour if title => self.leave_for(Next::Mode(Mode::Title)),
                _ => {}
            }
        }
        match self.mode {
            _ if held => {}
            Mode::Title | Mode::Tour => {
                self.shot_time += FIXED_DT;
                if self.shot_time >= self.site.tour[self.shot].seconds {
                    self.turn_page(1);
                }
            }
            Mode::Walk => {
                let wading = self.site.waters.iter().any(|w| in_water(self.walker.feet(), w.min, w.max));
                let stepped = self.walker.step(&Input {
                    forward: input.axis("move.forward"),
                    right: input.axis("move.right"),
                    look: [input.axis("look.x"), input.axis("look.y")],
                    run: input.pressed("run"),
                    wading,
                });
                if stepped {
                    let sound = if wading { WADING } else { STEPS };
                    state.queue_call("audio", "play", json!({"id": sound, "restart": true}))?;
                }
                self.find_focus();
                if let (true, Some(index)) = (use_it, self.focus) {
                    self.activate(state, index)?;
                }
            }
            Mode::Map | Mode::Photo => {}
        }
        self.move_doors(state);
        self.go_on(state, FIXED_DT)?;
        self.apply_lamps(state)?;
        let (eye, forward, _) = self.look();
        self.baking = self.probes.step(&self.site, &self.lamps, eye, forward, FIXED_DT);
        if let Some(t) = state.transforms[self.probe_slot].as_mut() {
            t.position = eye.to_array();
        }
        set_enabled(state, PROBE, self.baking)
    }

    fn find_focus(&mut self) {
        let seen = self.walker.sight(REACH);
        self.focus = seen.and_then(|h| self.usables.iter().position(|u| u.handle == h));
    }

    fn inspect(&self) -> Value {
        let (eye, forward, _) = self.look();
        json!({
            "mode": self.mode.name(),
            "time": self.site.times[self.time].id,
            "quality": self.quality,
            "feet": self.walker.feet().to_array(),
            "grounded": self.walker.grounded,
            "eye": eye.to_array(),
            "forward": forward.to_array(),
            "area": self.area().map(|a| a.id.as_str()),
            "area_kind": self.area().map(|a| a.kind.as_str()),
            "area_name": self.area().map(|a| a.name.as_str()),
            "focus": self.focus.map(|i| self.usables[i].id.as_str()),
            "shot": self.shot,
            "sheet": (self.mode == Mode::Map).then(|| self.sheet_name()),
            "dark": self.fade(),
            "bakes": self.probes.bakes(),
            "open": self.usables.iter().filter(|u| u.open).map(|u| u.id.as_str()).collect::<Vec<_>>(),
            "lamps_on": self.site.lamps.iter().zip(&self.lamps).filter(|(_, on)| **on).map(|(g, _)| g.id.as_str()).collect::<Vec<_>>(),
        })
    }

    fn run(&mut self, state: &mut RuntimeState, action: &str, args: &Value) -> Result<Value> {
        match action {
            "mode" => {
                let wanted = args::read::<args::SetMode>(args)?;
                if wanted.fade {
                    self.leave_for(Next::Mode(wanted.mode));
                } else {
                    self.curtain = None;
                    self.set_mode(wanted.mode);
                }
            }
            "map" => {
                let wanted = args::read::<args::ShowSheet>(args)?;
                let view = match &wanted.building {
                    None => View::Campus,
                    Some(name) => {
                        let index = self.site.map.buildings.iter().position(|b| b.name == *name);
                        let index = index.with_context(|| format!("the map has no building {name}"))?;
                        ensure!(wanted.level < self.site.map.buildings[index].levels.len(), "{name} has no level {}", wanted.level);
                        View::Level(index, wanted.level)
                    }
                };
                if self.mode != Mode::Map {
                    self.set_mode(Mode::Map);
                }
                self.view = view;
            }
            "close_map" => {
                if self.mode == Mode::Map {
                    self.close_map();
                }
            }
            "time" => {
                let wanted = args::time(args)?;
                let index = match wanted.id {
                    Some(id) => self.site.times.iter().position(|t| t.id == id),
                    None => Some((self.time + 1) % self.site.times.len()),
                };
                let index = index.context("unknown time of day")?;
                self.set_time(state, index, wanted.seconds.unwrap_or(DUSK))?;
            }
            "quality" => {
                self.quality = args::read::<args::SetQuality>(args)?.level;
                self.apply_environment(state, 0.0)?;
                self.apply_lamps(state)?;
            }
            "use" => {
                let id = args::read::<args::UseIt>(args)?.id;
                let index = self.usables.iter().position(|u| u.id == id);
                self.activate(state, index.with_context(|| format!("{id} cannot be used"))?)?;
                self.apply_lamps(state)?;
            }
            "place" => {
                self.walker.place(args::place(args)?);
                self.find_focus();
                self.apply_lamps(state)?;
            }
            "go" => {
                let args::Go { id, fade } = args::read(args)?;
                let place = self.site.places.iter().find(|p| p.id == id);
                let pose = place.with_context(|| format!("there is no place {id}"))?.pose;
                if fade {
                    self.leave_for(Next::Go(pose));
                } else {
                    self.walker.place(pose);
                    self.find_focus();
                    self.apply_lamps(state)?;
                }
            }
            "tour" => self.turn_page(args::tour(args)?.step),
            "inspect" => {}
            other => anyhow::bail!("unknown school action {other}"),
        }
        Ok(self.inspect())
    }
}

fn set_enabled(state: &mut RuntimeState, id: &str, on: bool) -> Result<()> {
    // Setting it again costs a scene update, and nearly every step changes nothing.
    if state.disabled_entities.contains(id) == on {
        state.set_entity_enabled(id, on)?;
    }
    Ok(())
}

/// Whether somebody whose feet are at `p` stands more than ankle-deep in a pool.
fn in_water(p: Vec3, min: [f32; 3], max: [f32; 3]) -> bool {
    let deep = (min[1] - 0.2..max[1] - 0.15).contains(&p.y);
    deep && [0, 2].into_iter().all(|i| (min[i]..=max[i]).contains(&p[i]))
}

/// Whether somebody at `eye` who looks `forward` sees nothing of a box, because all of it is behind
/// them or beside the picture. Who looks steeply up or down might see any.
fn out_of_view(eye: Vec3, forward: Vec3, min: [f32; 3], max: [f32; 3]) -> bool {
    /// Half the widest picture, and some more, so that lights change before they come into it.
    const SIDE: f32 = 58.0;
    if forward.y.abs() > 0.6 {
        return false;
    }
    let level = Vec3::new(forward.x, 0.0, forward.z).normalize();
    // Beyond one of the two planes through the eye that bound the picture on its sides.
    [SIDE - 90.0, 90.0 - SIDE].into_iter().any(|turn| {
        let inward = Quat::from_rotation_y(turn.to_radians()) * level;
        let foremost = Vec3::select(inward.cmpgt(Vec3::ZERO), max.into(), min.into());
        (foremost - eye).dot(inward) < 0.0
    })
}

/// So many of these lights, those with the least distance.
fn nearest(mut lights: Vec<(f32, &Lamp)>, budget: usize) -> impl Iterator<Item = &Lamp> {
    lights.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.id.cmp(&b.1.id)));
    lights.into_iter().take(budget).map(|(_, light)| light)
}

/// The same of a window through which a sky of this colour and strength shines.
pub fn window_light(l: &Lamp, (color, intensity): (Vec3, f32)) -> SceneLight {
    let mut light = scene_light(l);
    (light.light.color, light.light.intensity) = (color.to_array(), intensity);
    light
}

/// As the engine makes one of an entity with `render.light`.
pub fn scene_light(l: &Lamp) -> SceneLight {
    let turn = Quat::from_array(l.rotation);
    let light = RenderLight {
        kind: LightKind::Area,
        range: Some(l.range),
        area: Some(AreaLight { shape: AreaShape::Rect, size: l.size }),
        clip: Some(LightClip { half: l.half, offset: l.offset }),
        ..RenderLight::directional(l.color, l.intensity, false)
    };
    SceneLight { id: l.id.clone(), light, position: l.at.into(), direction: turn * Vec3::NEG_Z, right: turn * Vec3::X }
}

impl RuntimeSystem for Play {
    fn as_any(&self) -> &dyn Any {
        self
    }
    fn as_any_mut(&mut self) -> Option<&mut dyn Any> {
        Some(self)
    }
    fn step(&mut self, state: &mut RuntimeState, input: &ActionMap) {
        if let Err(error) = self.advance(state, input) {
            // Only a full call queue or a poisoned state ends here; the next step tries again.
            eprintln!("school.play: {error:#}");
        }
        // The camera's entity goes along: sounds are heard from it, and meshes are culled for it
        // before `extract` below runs.
        let (eye, forward, _) = self.look();
        if let Some(t) = state.transforms[self.camera_slot].as_mut() {
            let turn = Quat::from_rotation_y(-forward.x.atan2(-forward.z))
                * Quat::from_rotation_x(forward.y.clamp(-1.0, 1.0).asin());
            (t.position, t.rotation) = (eye.to_array(), turn.to_array());
        }
        if let Some(t) = self.sky_slot.and_then(|slot| state.transforms[slot].as_mut()) {
            t.position = eye.to_array();
        }
    }
    fn command(
        &mut self,
        state: &mut RuntimeState,
        capability: &str,
        action: &str,
        args: &Value,
    ) -> Option<Result<Value>> {
        (capability == school_schema::CAPABILITY).then(|| self.run(state, action, args))
    }
    fn pointer(&mut self, dx: f32, dy: f32) {
        self.walker.look(dx, dy);
    }
    fn pointer_allowed(&self) -> bool {
        self.mode == Mode::Walk && !self.curtain.as_ref().is_some_and(Curtain::holds)
    }
    fn hud(&self) -> Option<&dyn Hud> {
        Some(self)
    }
    fn metrics(&self) -> BTreeMap<String, Value> {
        BTreeMap::from([("school".into(), self.inspect())])
    }
    fn extract(&self, state: &RuntimeState, frame: &mut RenderFrame) {
        let Some(view) = frame.views.iter_mut().find(|v| v.id == CAMERA) else {
            return;
        };
        let (eye, forward, fov) = self.look();
        (view.eye, view.forward, view.up) = (eye, forward, Vec3::Y);
        if let Some(fov) = fov {
            view.camera.projection = axiom_core::Projection::Perspective { fov_degrees: fov };
            // From high up everything is far away, and lines on the ground would flicker through it.
            view.camera.near = view.camera.near.max(eye.y * 0.04);
        }
        frame.scene_lights.extend(self.shining.iter().cloned());
        let template = &state.compiled.entities[self.probe_slot].reflection_probe;
        let shining: &[bool] = if self.night() { &[] } else { &self.lamps };
        let sky = (self.outside.sky_color, self.outside.sky);
        let baking = template.as_ref().is_some_and(|t| self.probes.extract(&self.site, shining, sky, t, frame));
        let area = self.site.areas.iter().find(|a| a.holds(eye.to_array()));
        for mesh in &mut frame.meshes {
            if let (Some(material), true) = (&mut mesh.material, self.night()) {
                let mut lamps = self.site.lamps.iter().zip(&self.lamps);
                if lamps.any(|(g, on)| *on && g.shaded.contains(&mesh.id)) {
                    material.push_str(LIT);
                }
            }
            let Some(light) = &mut mesh.lightmap else { continue };
            match self.baked.get(&mesh.id).filter(|_| self.night()) {
                Some(groups) => {
                    // The first layer is the light of the sky.
                    let mut shines = std::iter::once(true).chain(groups.iter().map(|g| self.lamps[*g]));
                    Arc::make_mut(light).layers.retain(|_| shines.next() == Some(true));
                }
                None => mesh.lightmap = None,
            }
        }
        // The one shadow picture is spread over the room the viewer is in and what shows through
        // its doors. While probes are baked it covers all rooms, or the sun would shine into
        // those outside of it. GAP: E-14
        frame.settings.shadow_extent = SHADOW;
        if let (false, Some(shade)) = (baking, area.and_then(|a| a.shade)) {
            let [min, max] = shade.map(Vec3::from);
            frame.settings.shadow_extent = ROOM_SHADOW.max((max - min).with_y(0.0).length() / 2.0);
            frame.shadow_center = Some((min + max) / 2.0);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_change_begins_and_ends_with_the_two_times_of_day() {
        let noon = Outside { azimuth: 350.0, altitude: 46.0, color: Vec3::ONE, intensity: 3.0, sky_color: Vec3::ONE, sky: 3.0, clock: 10.0 };
        let evening = Outside { azimuth: 20.0, altitude: 10.0, color: Vec3::X, intensity: 4.0, sky_color: Vec3::Y, sky: 1.0, clock: 700.0 };
        for body in [false, true] {
            assert_eq!(noon.towards(evening, 0.0, body), noon);
            let end = noon.towards(evening, 1.0, body);
            assert_eq!((end.altitude, end.intensity, end.color, end.sky, end.clock), (10.0, 4.0, Vec3::X, 1.0, 700.0));
            assert_eq!(end.azimuth.rem_euclid(360.0), 20.0);
        }
        let half = noon.towards(evening, 0.5, false);
        assert_eq!((half.azimuth, half.altitude), (365.0, 28.0), "the short way round");
        assert_eq!(noon.towards(evening, 0.5, true).intensity, 0.0, "one light sets before the other rises");
        assert_eq!(evening.towards(noon, 0.5, false).clock, 715.0, "clocks do not run backwards");
    }

    #[test]
    fn a_curtain_opens_only_when_the_new_place_is_ready() {
        let mut c = Curtain::to(Next::Mode(Mode::Walk));
        let run = |c: &mut Curtain, seconds: f32, ready| (0..(seconds / FIXED_DT) as usize).filter_map(|_| c.step(FIXED_DT, ready)).count();
        assert_eq!(run(&mut c, COVER * 0.9, true), 0, "nothing happens before it is black");
        assert!(c.holds() && !c.is_closed());
        assert_eq!(run(&mut c, 1.0, false), 1, "it happens once");
        assert!(c.is_closed(), "it waits for what is baked");
        run(&mut c, UNCOVER * 0.5, true);
        assert!(!c.holds() && !c.is_over() && c.dark > 0.3 && c.dark < 0.7);
        run(&mut c, UNCOVER, true);
        assert!(c.is_over());
        let mut stuck = Curtain::to(Next::Mode(Mode::Walk));
        run(&mut stuck, COVER + HOLD + UNCOVER + 0.2, false);
        assert!(stuck.is_over(), "but not for ever");
    }

    #[test]
    fn whoever_stands_on_the_deck_is_not_in_the_water() {
        let wet = |x: f32, y: f32| in_water(Vec3::new(x, y, -5.0), [3.0, -0.1, -16.0], [28.0, 1.2, -3.0]);
        assert!(wet(10.0, 0.0) && wet(10.0, 0.9));
        assert!(!wet(10.0, 1.3) && !wet(2.0, 0.0) && !wet(10.0, 1.1), "on the deck, beside the pool, on the last rung");
    }

    #[test]
    fn a_lamp_is_out_of_view_only_when_all_of_it_is() {
        let eye = Vec3::new(19.0, 1.5, -13.2);
        let to_the_entrance = Vec3::new(-0.42, 0.0, -0.91).normalize();
        let unseen = |forward, x: [f32; 2], z: [f32; 2]| out_of_view(eye, forward, [x[0], 2.5, z[0]], [x[1], 3.0, z[1]]);
        // The rooms behind, also those far to the left; not the ones in front.
        assert!(unseen(to_the_entrance, [4.5, 13.5], [-7.0, -1.0]));
        assert!(unseen(to_the_entrance, [30.0, 40.0], [-7.0, -1.0]));
        assert!(!unseen(to_the_entrance, [4.5, 18.0], [-38.0, -33.0]));
        assert!(!unseen(Vec3::Z, [4.5, 40.0], [-7.0, -1.0]));
        assert!(!unseen(to_the_entrance, [0.0, 58.0], [-20.0, -1.0]), "the viewer stands in the middle of it");
        assert!(!unseen(Vec3::new(0.0, -0.8, -0.6), [4.5, 13.5], [-7.0, -1.0]));
    }
}
