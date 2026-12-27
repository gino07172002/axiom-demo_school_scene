//! A person on foot: a capsule moved through the site's colliders.
use axiom_runtime::world::FIXED_DT;
use glam::{Quat, Vec3};
use rapier3d::{
    control::{CharacterLength, KinematicCharacterController},
    prelude::*,
};
use school_schema::{Collider as Solid, Pose};

const RADIUS: f32 = 0.24;
const HALF: f32 = 0.56;
/// From the feet to the middle of the capsule.
const MIDDLE: f32 = RADIUS + HALF;
/// From the feet to the eyes of somebody 1.65 m tall.
const EYE: f32 = 1.54;
const WALK: f32 = 2.3;
const RUN: f32 = 4.8;
/// Up to the hips in water one is this much slower.
const WADE: f32 = 0.45;
const LOOK_PER_COUNT: f32 = 0.0022;
/// Radians per second at full deflection of a stick or an arrow key.
const LOOK_RATE: f32 = 2.2;
const STRIDE: f32 = 0.78;
/// Longer boxes are laid in pieces of at most this length: against one of a hundred metres the
/// contacts of the capsule are so inexact that a person drifts sideways and slows down.
const PIECE: f32 = 8.0;
/// Whoever is this far down fell out of the site and starts again.
const LOST: f32 = -20.0;

pub struct Input {
    pub forward: f32,
    pub right: f32,
    pub look: [f32; 2],
    pub run: bool,
    pub wading: bool,
}

pub struct Walker {
    bodies: RigidBodySet,
    colliders: ColliderSet,
    query: QueryPipeline,
    controller: KinematicCharacterController,
    me: ColliderHandle,
    start: Pose,
    /// Middle of the capsule.
    position: Vec3,
    velocity: Vec3,
    pub yaw: f32,
    pub pitch: f32,
    pub grounded: bool,
    /// The eye lags behind steps, so stairs do not shake the view.
    eye_height: f32,
    stride: f32,
}

fn iso(at: Vec3, turn: Quat) -> Isometry<f32> {
    let q = rapier3d::na::Quaternion::new(turn.w, turn.x, turn.y, turn.z);
    Isometry::from_parts(
        Translation::new(at.x, at.y, at.z),
        rapier3d::na::UnitQuaternion::from_quaternion(q),
    )
}

impl Walker {
    pub fn new(solids: &[Solid], start: Pose) -> Self {
        let mut colliders = ColliderSet::new();
        for s in solids {
            let turn = s.rotation.map_or(Quat::IDENTITY, Quat::from_array);
            let whole = Vec3::from(s.half);
            let count = (whole * 2.0 / PIECE).ceil().max(Vec3::ONE);
            let half = whole / count;
            let [nx, ny, nz] = count.as_uvec3().to_array();
            for (x, y, z) in (0..nx).flat_map(|x| (0..ny).flat_map(move |y| (0..nz).map(move |z| (x, y, z)))) {
                let place = half * (2.0 * Vec3::new(x as f32, y as f32, z as f32) + 1.0) - whole;
                let at = Vec3::from(s.center) + turn * place;
                colliders.insert(ColliderBuilder::cuboid(half.x, half.y, half.z).position(iso(at, turn)));
            }
        }
        let me = colliders.insert(ColliderBuilder::capsule_y(HALF, RADIUS));
        let mut walker = Self {
            bodies: RigidBodySet::new(),
            colliders,
            query: QueryPipeline::new(),
            controller: KinematicCharacterController {
                offset: CharacterLength::Absolute(0.015),
                // The round foot of the capsule meets the edge of a low step like a slope: this
                // angle climbs steps up to 17 cm (RADIUS * (1 - cos)), without the controller's
                // own stepping, which gets stuck on them. The site has no steeper slopes than
                // its stairs.
                autostep: None,
                max_slope_climb_angle: 73f32.to_radians(),
                min_slope_slide_angle: 73f32.to_radians(),
                snap_to_ground: Some(CharacterLength::Absolute(0.18)),
                ..Default::default()
            },
            me,
            start,
            position: Vec3::ZERO,
            velocity: Vec3::ZERO,
            yaw: 0.0,
            pitch: 0.0,
            grounded: false,
            eye_height: 0.0,
            stride: 0.0,
        };
        walker.place(start);
        walker
    }

    pub fn place(&mut self, pose: Pose) {
        self.position = Vec3::from(pose.at) + Vec3::Y * (MIDDLE + 0.02);
        self.velocity = Vec3::ZERO;
        self.yaw = pose.yaw.to_radians();
        self.pitch = pose.pitch.to_radians().clamp(-1.5, 1.5);
        self.eye_height = pose.at[1] + EYE;
        self.sync();
    }

    fn sync(&mut self) {
        self.colliders[self.me].set_position(iso(self.position, Quat::IDENTITY));
        self.query.update(&self.colliders);
    }

    /// Adds something that can move (a door) or only be looked at (a switch).
    pub fn insert(&mut self, half: [f32; 3], at: Vec3, turn: Quat) -> ColliderHandle {
        let shape = ColliderBuilder::cuboid(half[0], half[1], half[2]).position(iso(at, turn));
        let handle = self.colliders.insert(shape);
        self.query.update(&self.colliders);
        handle
    }

    /// Moves a door, unless that would push it into the person. Somebody who only stands close
    /// to it does not hold it.
    pub fn try_move(&mut self, handle: ColliderHandle, at: Vec3, turn: Quat) -> bool {
        let pose = iso(at, turn);
        let gap = |pose: &Isometry<f32>| {
            let me = &self.colliders[self.me];
            let shape = self.colliders[handle].shape();
            // An unsupported pair of shapes cannot happen with a box and a capsule.
            rapier3d::parry::query::distance(pose, shape, me.position(), me.shape())
                .unwrap_or(f32::INFINITY)
        };
        let (before, after) = (gap(self.colliders[handle].position()), gap(&pose));
        if after < 0.03 && after < before - 1e-5 {
            return false;
        }
        self.colliders[handle].set_position(pose);
        self.query.update(&self.colliders);
        true
    }

    pub fn feet(&self) -> Vec3 {
        self.position - Vec3::Y * MIDDLE
    }
    pub fn eye(&self) -> Vec3 {
        Vec3::new(self.position.x, self.eye_height, self.position.z)
    }
    pub fn forward(&self) -> Vec3 {
        let (sy, cy) = self.yaw.sin_cos();
        let (sp, cp) = self.pitch.sin_cos();
        Vec3::new(sy * cp, sp, -cy * cp)
    }

    pub fn look(&mut self, dx: f32, dy: f32) {
        self.yaw = (self.yaw + dx * LOOK_PER_COUNT).rem_euclid(std::f32::consts::TAU);
        self.pitch = (self.pitch - dy * LOOK_PER_COUNT).clamp(-1.5, 1.5);
    }

    /// One fixed step. True when a foot comes down.
    pub fn step(&mut self, input: &Input) -> bool {
        let dt = FIXED_DT;
        let turn = LOOK_RATE * dt / LOOK_PER_COUNT;
        self.look(input.look[0] * turn, -input.look[1] * turn);
        let (sin, cos) = self.yaw.sin_cos();
        let wish = Vec3::new(sin, 0.0, -cos) * input.forward + Vec3::new(cos, 0.0, sin) * input.right;
        let wish = wish.clamp_length_max(1.0) * if input.run { RUN } else { WALK } * if input.wading { WADE } else { 1.0 };
        let flat = Vec3::new(self.velocity.x, 0.0, self.velocity.z);
        let flat = flat + (wish - flat) * (1.0 - (-12.0 * dt).exp());
        let fall = if self.grounded { 0.0 } else { self.velocity.y } - 9.81 * dt;
        self.velocity = Vec3::new(flat.x, fall.max(-30.0), flat.z);
        let wanted = self.velocity * dt;
        let mut walls: Vec<Vec3> = vec![];
        let moved = self.controller.move_shape(
            dt,
            &self.bodies,
            &self.colliders,
            &self.query,
            self.colliders[self.me].shape(),
            self.colliders[self.me].position(),
            vector![wanted.x, wanted.y, wanted.z],
            QueryFilter::default().exclude_collider(self.me),
            |hit| {
                // A wall takes away the speed towards it; a slope does not slow anybody down.
                let n = hit.hit.normal1;
                let n = Vec3::new(n.x, 0.0, n.z);
                if n.length() > 73f32.to_radians().sin() {
                    walls.push(n.normalize());
                }
            },
        );
        let t = Vec3::new(moved.translation.x, moved.translation.y, moved.translation.z);
        self.position += t;
        self.grounded = moved.grounded;
        if self.feet().y < LOST {
            self.place(self.start);
            return false;
        }
        for n in walls {
            let towards = self.velocity.dot(n);
            let away = t.dot(n) / dt;
            if towards.abs() > away.abs() {
                self.velocity -= n * (towards - away);
            }
        }
        self.colliders[self.me].set_position(iso(self.position, Quat::IDENTITY));
        let target = self.feet().y + EYE;
        self.eye_height += (target - self.eye_height) * (1.0 - (-14.0 * dt).exp());
        if (target - self.eye_height).abs() > 0.6 {
            self.eye_height = target;
        }
        if !self.grounded {
            return false;
        }
        self.stride += Vec3::new(t.x, 0.0, t.z).length();
        let stride = if input.run { STRIDE * 1.5 } else { STRIDE };
        if self.stride < stride {
            return false;
        }
        self.stride = 0.0;
        true
    }

    /// The first thing on the line of sight.
    pub fn sight(&self, reach: f32) -> Option<ColliderHandle> {
        let (o, d) = (self.eye(), self.forward());
        self.query
            .cast_ray(
                &self.bodies,
                &self.colliders,
                &Ray::new(point![o.x, o.y, o.z], vector![d.x, d.y, d.z]),
                reach,
                true,
                QueryFilter::default().exclude_collider(self.me),
            )
            .map(|(handle, _)| handle)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn slab(center: [f32; 3], half: [f32; 3]) -> Solid {
        Solid { center, half, rotation: None }
    }
    const NORTH: Pose = Pose { at: [0.0; 3], yaw: 0.0, pitch: 0.0 };
    fn go(w: &mut Walker, seconds: f32) {
        let ahead = Input { forward: 1.0, right: 0.0, look: [0.0; 2], run: false, wading: false };
        for _ in 0..(seconds / FIXED_DT) as usize {
            w.step(&ahead);
        }
    }

    #[test]
    fn walks_north_and_stops_at_a_wall() {
        let floor = slab([0.0, -0.1, 0.0], [20.0, 0.1, 20.0]);
        let mut open = Walker::new(&[floor.clone()], NORTH);
        go(&mut open, 2.0);
        assert!(open.grounded && open.feet().z < -4.0, "{:?}", open.feet());
        let mut shut = Walker::new(&[floor, slab([0.0, 1.0, -2.0], [2.0, 1.0, 0.1])], NORTH);
        go(&mut shut, 2.0);
        assert!((-1.68..-1.6).contains(&shut.feet().z), "{:?}", shut.feet());
    }

    #[test]
    fn walks_straight_on_large_ground() {
        for half in [20.0, 60.0, 86.0, 100.0] {
            let ground = Solid { center: [24.0, -0.2, 25.0], half: [half, 0.2, half], rotation: None };
            for k in 0..12 {
                let at = [16.3 + 1.37 * k as f32, 0.0, 19.1 + 0.83 * k as f32];
                let yaw = [0.0, 90.0, 180.0, 270.0, 33.0, 146.0][k % 6];
                let mut w = Walker::new(&[ground.clone()], Pose { at, yaw, pitch: 0.0 });
                go(&mut w, 4.0);
                let way = w.feet() - Vec3::from(at);
                let on = way.dot(w.forward());
                let aside = (way - w.forward() * on).with_y(0.0).length();
                assert!(aside < 0.005 && on > 8.95, "{half} m, {yaw}: {on} on, {aside} aside");
            }
        }
    }

    #[test]
    fn wades_slowly_even_when_running() {
        let floor = slab([0.0, -0.1, 0.0], [40.0, 0.1, 40.0]);
        let far = |wading, run| {
            let mut w = Walker::new(&[floor.clone()], NORTH);
            for _ in 0..(2.0 / FIXED_DT) as usize {
                w.step(&Input { forward: 1.0, right: 0.0, look: [0.0; 2], run, wading });
            }
            w.feet().length()
        };
        let (dry, wet, hurried) = (far(false, false), far(true, false), far(true, true));
        assert!((wet / dry - WADE).abs() < 0.05, "{wet} of {dry}");
        assert!(hurried < dry, "{hurried} of {dry}");
    }

    #[test]
    fn starts_again_after_falling_out_of_the_site() {
        let mut walker = Walker::new(&[slab([0.0, -0.1, 0.0], [2.0, 0.1, 2.0])], NORTH);
        go(&mut walker, 1.5);
        assert!(walker.feet().y < -0.5, "{:?}", walker.feet());
        for _ in 0..600 {
            walker.step(&Input { forward: 0.0, right: 0.0, look: [0.0; 2], run: false, wading: false });
        }
        assert!(walker.grounded && walker.feet().length() < 0.1, "{:?}", walker.feet());
    }

    #[test]
    fn climbs_a_platform_but_not_a_desk() {
        let floor = slab([0.0, -0.1, 0.0], [20.0, 0.1, 20.0]);
        let mut low = Walker::new(&[floor.clone(), slab([0.0, 0.08, -3.0], [2.0, 0.08, 1.5])], NORTH);
        go(&mut low, 1.5);
        assert!((low.feet().y - 0.16).abs() < 0.04, "{:?}", low.feet());
        let mut high = Walker::new(&[floor, slab([0.0, 0.35, -3.0], [2.0, 0.35, 1.5])], NORTH);
        go(&mut high, 1.5);
        assert!(high.feet().y < 0.05, "{:?}", high.feet());
    }

    #[test]
    fn climbs_and_descends_a_flight_of_stairs() {
        // As steep as the school's stairs: 1.8 m over 3.3 m, then a landing.
        let a = 1.8f32.atan2(3.3);
        let (length, half) = (3.3f32.hypot(1.8), 0.1);
        let middle = Vec3::new(0.0, 0.9, -2.65) - Vec3::new(0.0, a.cos(), a.sin()) * half;
        let ramp = Solid {
            center: middle.to_array(),
            half: [1.0, half, length / 2.0],
            rotation: Some(Quat::from_rotation_x(a).to_array()),
        };
        let floor = slab([0.0, -0.1, 0.0], [20.0, 0.1, 20.0]);
        let landing = slab([0.0, 0.9, -5.3], [2.0, 0.9, 1.0]);
        let mut w = Walker::new(&[floor, ramp, landing], NORTH);
        go(&mut w, 2.9);
        assert!((w.feet().y - 1.8).abs() < 0.05, "up {:?}", w.feet());
        w.yaw = std::f32::consts::PI;
        go(&mut w, 2.9);
        assert!(w.feet().y < 0.05 && w.grounded, "down {:?}", w.feet());
    }

    #[test]
    fn a_door_does_not_close_on_the_person() {
        let floor = slab([0.0, -0.1, 0.0], [20.0, 0.1, 20.0]);
        let mut w = Walker::new(&[floor], NORTH);
        let door = w.insert([0.45, 1.0, 0.03], Vec3::new(2.0, 1.0, 0.0), Quat::IDENTITY);
        assert!(!w.try_move(door, Vec3::new(0.3, 1.0, 0.0), Quat::IDENTITY));
        assert!(w.try_move(door, Vec3::new(1.5, 1.0, 0.0), Quat::IDENTITY));
        // Standing right in front of a door does not stop it from sliding aside.
        let near = w.insert([0.45, 1.0, 0.03], Vec3::new(0.0, 1.0, -0.285), Quat::IDENTITY);
        assert!(w.try_move(near, Vec3::new(0.1, 1.0, -0.285), Quat::IDENTITY));
    }
}
