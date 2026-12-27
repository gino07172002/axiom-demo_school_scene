// The water of a swimming pool, and the pool below it: the engine cannot bend what is behind a
// surface, so the bottom and the walls are worked out here from the size of the pool, and nothing of
// them is modelled (docs/ENGINE-GAPS.md E-10, E-48). The mesh is flat; its first coordinates are
// metres from one corner. `textures/water.png` (textures/src/water.py) has waves in red and green and
// the light they gather on the floor in blue; `textures/sky.png` is that of the sky's clouds.
const LEAN: f32 = 0.22;
const TILE: f32 = 3.0;
// The showers are open towards the water: from where to where along the west side, and how high.
const OPEN: vec3<f32> = vec3<f32>(4.0, 17.0, 2.6);

// Two layers of the same waves that cross each other.
fn lean(p: vec2<f32>, t: f32) -> vec2<f32> {
    let a = axiom_sample_tex0(p / TILE + vec2<f32>(0.021, 0.012) * t).rg;
    let b = axiom_sample_tex0(vec2<f32>(-p.y, p.x) / (TILE * 1.7) + vec2<f32>(0.013, -0.017) * t).rg;
    return ((a - 0.5) + vec2<f32>(b.y - 0.5, 0.5 - b.x)) * 2.0 * LEAN;
}

fn gathered(p: vec2<f32>, t: f32) -> f32 {
    let a = axiom_sample_tex0(p / TILE + vec2<f32>(0.021, 0.012) * t).b;
    let b = axiom_sample_tex0(vec2<f32>(-p.y, p.x) / (TILE * 1.7) + vec2<f32>(0.013, -0.017) * t).b;
    return sqrt(a * b) * 4.0;
}

// The sky as site/shaders/sky.wgsl and the time of day have it, from what a surface is told of them.
fn heaven(d: vec3<f32>, t: f32, p: vec3<f32>) -> vec3<f32> {
    let sun = axiom_sun(0u, p);
    let above = axiom_ambient_light(vec3<f32>(0.0, 1.0, 0.0));
    let around = axiom_ambient_light(vec3<f32>(1.0, 0.0, 0.0));
    let night = 1.0 - smoothstep(0.14, 0.4, dot(above, vec3<f32>(0.3, 0.5, 0.2)));
    let high = smoothstep(0.25, 0.7, sun.direction.y);
    let low = mix(mix(sun.color * 0.33, around * vec3<f32>(0.97, 1.25, 1.53), high), sun.color * 0.33, night);
    let deep = above * mix(mix(vec3<f32>(0.42, 0.64, 0.96), vec3<f32>(0.11, 0.35, 0.84), high), vec3<f32>(0.07, 0.1, 0.155), night);
    let up = max(d.y, 0.0);
    let q = d.xz / (up + 0.2) * 0.2 + vec2<f32>(0.0006, 0.00022) * t;
    let here = axiom_sample_tex1(q).r * 0.68 + axiom_sample_tex1(q * 3.3 + vec2<f32>(0.37, 0.61)).g * 0.32;
    let most = 0.5 - 0.05 * sun.direction.z + 0.05 * abs(sun.direction.x) + 0.03 * night;
    let clouds = smoothstep(most, most + 0.2, here) * smoothstep(0.05, 0.24, up) * mix(0.92, 0.45, night);
    let facing = max(dot(d, sun.direction), 0.0);
    let glow = 0.26 * pow(facing, 48.0) + 0.16 * pow(facing, 7.0);
    return mix(mix(low, deep, pow(up, 0.6)), above * 0.8 + sun.color * 0.1, clouds) + sun.color * glow * mix(0.42, 0.6, night);
}

// How high the ray is when it gets as far as `away` in one direction; far up if it never does.
fn rise(speed: f32, away: f32, up: f32) -> f32 {
    return select(1000.0, away / max(speed, 0.0001) * up, speed > 0.0001);
}

// What is around the pool, as walls: params1 has how far they are in the west, east, south and north,
// params2 how high; params3 a larger one behind that in the north, and whether the lamps of the
// showers are on. `lit` is how the sun falls on each of the four.
fn mirrored(d: vec3<f32>, at: vec2<f32>, size: vec2<f32>, near: vec4<f32>, high: vec4<f32>, far: vec2<f32>, sky: vec3<f32>, shade: vec3<f32>, sunny: vec3<f32>, lit: vec4<f32>) -> vec3<f32> {
    let hit = vec4<f32>(
        rise(-d.x, at.x + near.x, d.z), rise(d.x, size.x - at.x + near.y, d.z),
        rise(-d.y, at.y + near.z, d.z), rise(d.y, size.y - at.y + near.w, d.z));
    let soft = vec4<f32>(0.18);
    let hidden = (vec4<f32>(1.0) - smoothstep(high - soft, high + soft, hit)) * step(vec4<f32>(0.01), high);
    let behind = 1.0 - smoothstep(far.y - 0.3, far.y + 0.3, rise(d.y, size.y - at.y + far.x, d.z));
    let least = max(max(hidden.x, hidden.y), max(hidden.z, hidden.w));
    let most = dot(hidden, lit) / max(dot(hidden, vec4<f32>(1.0)), 0.001);
    let house = (shade + sunny * lit.w) * vec3<f32>(0.86, 0.78, 0.64);
    return mix(mix(sky, house, behind * step(0.01, far.y)), shade + sunny * most, least);
}

// Stripes on the lanes' middles: along the floor, with a bar near both ends, and on the end walls.
fn stripes(p: vec3<f32>, size: vec2<f32>, lanes: f32, wall: f32, blur: f32) -> f32 {
    let wide = size.y / lanes;
    let side = abs(fract(p.y / wide) - 0.5) * wide;
    let end = min(p.x, size.x - p.x);
    let e = max(blur, 0.004);
    let along = (1.0 - smoothstep(0.125 - e, 0.125 + e, side)) * smoothstep(2.0 - e, 2.0 + e, end);
    let bar = (1.0 - smoothstep(0.45 - e, 0.45 + e, side)) * (1.0 - smoothstep(0.125 - e, 0.125 + e, abs(end - 2.0)));
    let cross = max((1.0 - smoothstep(0.125 - e, 0.125 + e, side)) * step(p.z, -0.3), (1.0 - smoothstep(0.25 - e, 0.25 + e, side)) * (1.0 - smoothstep(0.06, 0.07, abs(p.z + 0.42))));
    return mix(max(along, bar), cross, wall);
}

fn surface(s: SurfaceInput) -> vec4<f32> {
    let size = s.params.xy;
    let depth = s.params.z;
    let up = vec3<f32>(0.0, 1.0, 0.0);
    let east = normalize(s.tangent.xyz);
    let north = cross(up, east);
    // glTF counts the second coordinate downwards.
    let at = vec2<f32>(s.uv.x, 1.0 - s.uv.y);
    let view = vec3<f32>(dot(s.view_direction, east), dot(s.view_direction, north), s.view_direction.y);

    // Waves smaller than a pixel would only sparkle.
    let pixel = max(length(dpdx(at)), length(dpdy(at)));
    let calm = 1.0 / (1.0 + pixel * 14.0);
    let slope = lean(at, s.time) * calm;
    let n = normalize(vec3<f32>(-slope, 1.0));

    // Into the water, to the bottom or a wall.
    let ray = refract(-view, n, 0.75);
    let down = depth / max(-ray.z, 0.05);
    let ex = select(at.x, size.x - at.x, ray.x > 0.0) / max(abs(ray.x), 0.0001);
    let ey = select(at.y, size.y - at.y, ray.y > 0.0) / max(abs(ray.y), 0.0001);
    let way = min(down, min(ex, ey));
    let side = step(way + 0.0001, down);
    let end = side * step(ex, ey);
    let hit = vec3<f32>(at, 0.0) + ray * way;

    let sun = axiom_sun(0u, s.world_position);
    let above = axiom_ambient_light(up);
    let light_there = gathered(hit.xy, s.time);
    let sunny = sun.color * sun.shadow * max(sun.direction.y, 0.0);
    let deep = exp(-vec3<f32>(0.32, 0.055, 0.035) * (way + 0.6 * abs(hit.z)));
    let worn = axiom_sample_tex1(hit.xy * 0.09).g;
    let paint = mix(vec3<f32>(0.26, 0.60, 0.72), vec3<f32>(0.30, 0.62, 0.70), worn) * (0.86 + 0.2 * worn);
    let line = stripes(hit, size, s.params.w, side, pixel * 1.5) * mix(1.0, end, side);
    let floor_ = mix(paint, vec3<f32>(0.018, 0.045, 0.11), line * 0.92);
    let lit = above * mix(0.8, 0.5, side) + sunny * mix(0.35 + 0.65 * light_there, 0.28 + 0.2 * light_there, side);
    let corner = mix(0.72 + 0.28 * smoothstep(0.0, 0.5, min(min(hit.x, size.x - hit.x), min(hit.y, size.y - hit.y))), 0.75 + 0.25 * smoothstep(-depth, -depth + 0.5, hit.z), side);
    let day = floor_ * lit * deep * corner + (vec3<f32>(1.0) - deep) * vec3<f32>(0.03, 0.20, 0.24) * (above * 0.7 + sunny * 0.5);

    // By the moon one sees hardly any colour.
    let luma = vec3<f32>(0.3, 0.5, 0.2);
    let dim = 1.0 - smoothstep(0.14, 0.4, dot(above, luma));
    let body = mix(day, dot(day, luma) * vec3<f32>(0.75, 0.95, 1.2), 0.5 * dim) * mix(1.0, 0.7, dim);

    // Off the water, to the sky and what stands around.
    var off = reflect(-view, n);
    off.z = max(off.z, 0.015);
    off = normalize(off);
    let out_ = east * off.x + north * off.y + up * off.z;
    let sky = heaven(out_, s.time, s.world_position);
    let wall = vec3<f32>(0.74, 0.76, 0.72);
    let facing = vec2<f32>(dot(sun.direction, east), dot(sun.direction, north));
    let around = mirrored(off, at, size, s.params1, s.params2, s.params3.xy, sky,
        wall * axiom_ambient_light(vec3<f32>(1.0, 0.0, 0.0)) * 0.6, wall * sun.color * 0.8, max(vec4<f32>(facing, -facing).xzyw, vec4<f32>(0.0)));
    let west = (at.x + s.params1.x) / max(-off.x, 0.0001);
    let there = vec2<f32>(at.y + off.y * west, off.z * west);
    let inside = step(off.x, -0.0001) * smoothstep(OPEN.x - 0.2, OPEN.x + 0.2, there.x) * (1.0 - smoothstep(OPEN.y - 0.2, OPEN.y + 0.2, there.x)) * (1.0 - smoothstep(OPEN.z - 0.15, OPEN.z + 0.15, there.y));
    let seen = mix(around, vec3<f32>(0.30, 0.44, 0.46), inside * s.params3.z);
    let fresnel = 0.02 + 0.98 * pow(1.0 - clamp(dot(n, view), 0.0, 1.0), 5.0);
    let glint = min(pow(max(dot(out_, sun.direction), 0.0), mix(900.0, 220.0, 1.0 - calm)) * 14.0, 14.0) * sun.shadow;
    // The rim of the pool, where the water touches it.
    let rim = 1.0 - smoothstep(0.0, 0.03 + pixel, min(min(at.x, size.x - at.x), min(at.y, size.y - at.y)));
    let color = mix(body, seen, fresnel) + sun.color * glint * (0.15 + fresnel);
    return vec4<f32>(axiom_finish(color * (1.0 - 0.25 * rim), s.world_position), 1.0);
}
