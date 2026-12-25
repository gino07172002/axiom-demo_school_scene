//! Which reflection probes the engine gets. It has eight, and takes the ones of the highest
//! priority wherever they are (GAP: E-11); and while there is one in the world it draws everything
//! around it, seen or not (GAP: E-25). So the world has a single one, which is enabled only while
//! others are baked, and the eight that count for where the viewer is are put into the picture
//! here: the nearest corridors and rooms, and one for all other rooms of a storey.
use axiom_core::{ReflectionProbeSource, RenderReflectionProbe};
use axiom_runtime::{
    presentation::{RenderFrame, SceneLight, SceneProbe},
    world::RuntimeState,
};
use glam::{Quat, Vec3};
use school_schema::{distance, ProbeKind, Site};
use std::cell::Cell;

/// The places of each kind; earlier ones win where boxes overlap.
const PLACES: [(ProbeKind, usize); 3] = [(ProbeKind::Corridor, 2), (ProbeKind::Room, 3), (ProbeKind::Storey, 3)];
const SLOTS: usize = 8;
/// Another room must be nearer by this many metres to take the place of one.
const STAY: f32 = 0.8;
/// A room of another storey counts as this much further away: a slab is between.
const SLAB: f32 = 6.0;
/// The engine bakes this many in a picture.
const PER_PICTURE: usize = 2;
/// The engine's limit of lights in a picture is 32, the sun and what the viewer sees among them.
const LIGHTS: usize = 30;
/// Lamps further than this from where a probe is baked do not reach it.
const LAMP_REACH: f32 = 9.0;
/// Seconds after the start at which all are baked again: the engine still builds its pipelines
/// then, and does not say when it bakes.
const SETTLED: [f32; 3] = [2.0, 6.0, 15.0];

/// What a probe was baked with.
#[derive(Clone, PartialEq, Debug)]
struct Key {
    /// Which probe of `site.probes`.
    probe: usize,
    /// Counts the changes of the light outside.
    light: u32,
    lamps: Vec<bool>,
}

#[derive(Clone, Debug)]
struct Baked {
    key: Key,
    /// The engine bakes a probe again when its far plane is another; this makes it one.
    stamp: u32,
    /// Its lamps were out of sight, and the engine drops those (GAP: E-26).
    blind: bool,
}

/// Probes that are being baked: which place each gets.
struct Batch {
    places: Vec<(usize, Baked)>,
    floor: String,
    /// Pictures it still takes.
    left: Cell<usize>,
}

pub struct Probes {
    places: [Option<Baked>; SLOTS],
    batch: Option<Batch>,
    light: u32,
    stamp: u32,
    age: f32,
    /// How many probes were baked so far.
    bakes: usize,
}

impl Probes {
    pub fn new() -> Self {
        Self { places: Default::default(), batch: None, light: 0, stamp: 0, age: 0.0, bakes: 0 }
    }

    pub fn bakes(&self) -> usize {
        self.bakes
    }

    /// The light outside is another.
    pub fn renew(&mut self) {
        self.light += 1;
    }

    /// Looks what is missing for a viewer; true while probes are baked.
    pub fn step(&mut self, site: &Site, lamps: &[bool], eye: Vec3, forward: Vec3, seconds: f32) -> bool {
        let before = self.age;
        self.age += seconds;
        if SETTLED.iter().any(|s| before < *s && self.age >= *s) {
            self.renew();
        }
        if let Some(batch) = self.batch.take_if(|b| b.left.get() == 0) {
            self.bakes += batch.places.len();
            for (place, baked) in batch.places {
                self.places[place] = Some(baked);
            }
        }
        if self.batch.is_none() {
            self.batch = self.missing(site, lamps, eye, forward);
        }
        self.batch.is_some()
    }

    fn missing(&mut self, site: &Site, lamps: &[bool], eye: Vec3, forward: Vec3) -> Option<Batch> {
        let mut places: Vec<(usize, Key, bool)> = vec![];
        for (place, probe) in self.wanted(site, eye).into_iter().enumerate() {
            let Some(probe) = probe else { continue };
            let p = &site.probes[probe];
            let on = |id: &String| site.lamps.iter().position(|g| g.id == *id).is_some_and(|i| lamps[i]);
            let key = Key { probe, light: self.light, lamps: p.lamps.iter().map(on).collect() };
            let blind = !in_sight(eye, forward, p.at.into());
            let done = self.places[place].as_ref().is_some_and(|b| b.key == key && (blind || !b.blind));
            if !done {
                places.push((place, key, blind));
            }
        }
        // One storey at a time, so that its lamps can all shine; what is in sight comes first.
        places.sort_by_key(|(place, _, blind)| (*blind, *place));
        let floor = &site.probes[places.first()?.1.probe].floor;
        places.retain(|(_, key, _)| site.probes[key.probe].floor == *floor);
        self.stamp = (self.stamp + 1) % 1000;
        let baked = |(place, key, blind)| (place, Baked { key, stamp: self.stamp, blind });
        let places: Vec<_> = places.into_iter().map(baked).collect();
        // One more, for the picture in which the world does not have the probe yet.
        let left = Cell::new(places.len().div_ceil(PER_PICTURE) + 1);
        Some(Batch { left, places, floor: floor.clone() })
    }

    /// The probe for each place.
    fn wanted(&self, site: &Site, eye: Vec3) -> [Option<usize>; SLOTS] {
        let here = site.areas.iter().find(|a| a.holds(eye.to_array())).map(|a| &a.floor);
        let mut all = [None; SLOTS];
        let mut first = 0;
        for (kind, count) in PLACES {
            let have: Vec<_> = self.places[first..first + count].iter().map(|b| b.as_ref().map(|b| b.key.probe)).collect();
            let candidates = site.probes.iter().enumerate().filter(|(_, p)| p.kind == kind).map(|(i, p)| {
                let slab = if here.is_some_and(|f| *f != p.floor) { SLAB } else { 0.0 };
                (i, distance(eye.to_array(), p.min, p.max) + slab)
            });
            all[first..first + count].copy_from_slice(&choose(&have, candidates.collect()));
            first += count;
        }
        all
    }

    /// Replaces the probes of the picture; true while it must show everything around.
    pub fn extract(&self, site: &Site, lamps: &[bool], state: &RuntimeState, template: &RenderReflectionProbe, frame: &mut RenderFrame) -> bool {
        // Before the world has its probe, the meshes of the picture are only those in sight.
        let batch = self.batch.as_ref().filter(|b| !frame.probes.is_empty() || b.left.get() == 0);
        let now = batch.filter(|b| b.left.get() > 0);
        frame.probes.clear();
        for place in 0..SLOTS {
            let fresh = batch.and_then(|b| b.places.iter().find(|(p, _)| *p == place)).map(|(_, b)| b);
            let mut probe = template.clone();
            probe.enabled = true;
            // Every place is always taken: the engine bakes a probe again that moves up.
            probe.priority = (SLOTS - place) as i32;
            let Some(baked) = fresh.or(self.places[place].as_ref()) else {
                probe.source = ReflectionProbeSource::Gradient { sky: [0.0; 3], equator: [0.0; 3], ground: [0.0; 3] };
                probe.box_extents = [0.1; 3];
                frame.probes.push(SceneProbe { id: format!("nobody-{place}"), probe, position: Vec3::Y * -1000.0 });
                continue;
            };
            let p = &site.probes[baked.key.probe];
            let (min, max, at) = (Vec3::from(p.min), Vec3::from(p.max), Vec3::from(p.at));
            if let ReflectionProbeSource::Scene { far, .. } = &mut probe.source {
                *far += baked.stamp as f32 * 0.001;
            }
            // It is baked in the middle of its box, which afterwards may go elsewhere.
            let (position, half) = if fresh.is_some() && now.is_some() { (at, (at - min).min(max - at)) } else { ((min + max) / 2.0, (max - min) / 2.0) };
            probe.box_extents = half.to_array();
            probe.box_projection &= p.kind != ProbeKind::Storey;
            frame.probes.push(SceneProbe { id: p.id.clone(), probe, position });
        }
        let Some(batch) = now else { return self.batch.is_some() };
        batch.left.set(batch.left.get() - 1);
        self.light_up(batch, site, lamps, state, frame);
        true
    }

    /// Adds the lamps and windows of the storey that is baked: the viewer's picture only has the
    /// few that shine where they are.
    fn light_up(&self, batch: &Batch, site: &Site, lamps: &[bool], state: &RuntimeState, frame: &mut RenderFrame) {
        let from: Vec<[f32; 3]> = batch.places.iter().map(|(_, b)| site.probes[b.key.probe].at).collect();
        let away = |min, max| from.iter().map(|p| distance(*p, min, max)).fold(f32::MAX, f32::min);
        let on = site.lamps.iter().zip(lamps).filter(|(g, on)| **on && g.floor == batch.floor);
        let lit = on.flat_map(|(g, _)| &g.lights).map(|l| (away(l.min, l.max), &l.id));
        let sky = frame.scene_lights.iter().any(|l| site.daylights.iter().any(|d| d.light == l.id));
        let windows = site.daylights.iter().filter(|d| sky && d.floor == batch.floor);
        let mut add: Vec<_> = lit.chain(windows.map(|d| (away(d.min, d.max), &d.light))).filter(|(d, _)| *d < LAMP_REACH).collect();
        add.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(b.1)));
        for (_, id) in add {
            if frame.scene_lights.len() >= LIGHTS {
                break;
            }
            let Some(&slot) = state.compiled.indices.get(id) else { continue };
            let (Some(light), Some(t)) = (&state.compiled.entities[slot].light, &state.transforms[slot]) else { continue };
            if frame.scene_lights.iter().any(|l| l.id == *id) {
                continue;
            }
            let turn = Quat::from_array(t.rotation);
            frame.scene_lights.push(SceneLight {
                id: id.clone(),
                light: light.clone(),
                position: t.position.into(),
                direction: turn * Vec3::NEG_Z,
                right: turn * Vec3::X,
            });
        }
    }
}

/// The nearest candidates, each in the place it already has if it had one.
fn choose(have: &[Option<usize>], mut candidates: Vec<(usize, f32)>) -> Vec<Option<usize>> {
    for (i, d) in &mut candidates {
        if have.contains(&Some(*i)) {
            *d -= STAY;
        }
    }
    candidates.sort_by(|a, b| a.1.total_cmp(&b.1).then(a.0.cmp(&b.0)));
    candidates.truncate(have.len());
    let stays = |h: &Option<usize>| h.filter(|h| candidates.iter().any(|(i, _)| i == h));
    let mut places: Vec<_> = have.iter().map(stays).collect();
    for (i, _) in &candidates {
        if !places.contains(&Some(*i)) {
            if let Some(free) = places.iter_mut().find(|p| p.is_none()) {
                *free = Some(*i);
            }
        }
    }
    places
}

/// Whether the lamps around a point are among those the engine keeps for a view: it drops lights
/// that do not reach into the picture.
fn in_sight(eye: Vec3, forward: Vec3, at: Vec3) -> bool {
    let to = at - eye;
    let reach = 5.0;
    to.length() < reach || to.normalize().dot(forward).clamp(-1.0, 1.0).acos() - (reach / to.length()).asin() < 0.5
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_probe_keeps_its_place_until_another_is_clearly_nearer() {
        let have = [Some(4), Some(7), Some(2)];
        let near = |d4, d5| vec![(2, 3.0), (4, d4), (5, d5), (7, 0.0)];
        assert_eq!(choose(&have, near(5.0, 4.5)), have, "half a metre is not enough");
        assert_eq!(choose(&have, near(5.0, 4.0)), [Some(5), Some(7), Some(2)], "the others do not move");
        assert_eq!(choose(&[None, None, None], vec![(9, 1.0)]), [Some(9), None, None]);
    }

    #[test]
    fn what_is_behind_is_out_of_sight_unless_it_is_near() {
        let sees = |z| in_sight(Vec3::ZERO, Vec3::NEG_Z, Vec3::new(0.0, 0.0, z));
        assert!(sees(-50.0) && sees(4.0));
        assert!(!sees(12.0));
    }
}
