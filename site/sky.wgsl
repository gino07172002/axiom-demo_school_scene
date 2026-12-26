// What is in the sky, over the gradient of the engine: clouds, the sun or the moon, and stars. It
// follows the light: `axiom_sun` is the sun by day and the moon by night, and the light from above
// tells which of them it is. The picture (textures/src/sky.mjs) has large clouds in red, small ones
// in green and stars in blue.
fn cover(p: vec2<f32>) -> f32 {
    return axiom_sample_tex0(p).r * 0.68 + axiom_sample_tex0(p * 3.3 + vec2<f32>(0.37, 0.61)).g * 0.32;
}

fn surface(s: SurfaceInput) -> vec4<f32> {
    let d = -s.view_direction;
    let up = max(d.y, 0.0);
    let sun = axiom_sun(0u, s.world_position);
    let above = axiom_ambient_light(vec3<f32>(0.0, 1.0, 0.0));
    let night = 1.0 - smoothstep(0.14, 0.4, dot(above, vec3<f32>(0.3, 0.5, 0.2)));

    // A flat layer of clouds, seen from below.
    let p = d.xz / (up + 0.2) * 0.2 + vec2<f32>(0.0006, 0.00022) * s.time;
    let here = cover(p);
    let beyond = cover(p + sun.direction.xz * 0.016);
    // More of them in the east than in the west: every time of day has a sky of its own.
    let most = 0.5 - 0.05 * sun.direction.z + 0.05 * abs(sun.direction.x) + 0.03 * night;
    let thick = smoothstep(most, most + 0.2, here);
    let clouds = thick * smoothstep(0.05, 0.24, up) * mix(0.92, 0.45, night);
    let open = clamp(0.75 - (beyond - most) * 2.6, 0.0, 1.0);
    let facing = max(dot(d, sun.direction), 0.0);
    let edge = pow(facing, 6.0) * (1.0 - thick);
    let cloud = above * mix(0.62, 0.95, open) + sun.color * (0.05 + 0.13 * open + 0.2 * edge);

    // The disc is a little larger than the real one, as in most pictures of it.
    let disc = mix(smoothstep(0.99985, 0.99992, facing), smoothstep(0.9998, 0.99986, facing), night);
    let glow = mix(0.5 * pow(facing, 900.0) + 0.26 * pow(facing, 48.0) + 0.16 * pow(facing, 7.0),
        0.3 * pow(facing, 1500.0) + 0.1 * pow(facing, 90.0), night);
    let stars = axiom_sample_tex0(d.xz / (1.0 + up) * 1.4).b * night * smoothstep(0.04, 0.35, up);
    let strength = min(dot(sun.color, vec3<f32>(0.4)), 1.0);
    let face = mix(sun.color * 5.0, sun.color * (5.2 - 2.4 * axiom_sample_tex0(d.xy * 9.0).r), night);

    let light = clamp(max(disc * strength, max(glow * mix(strength, 0.6, night), stars)), 0.0, 1.0);
    let hue = mix(mix(sun.color * mix(0.42, 1.6, night), vec3<f32>(0.75, 0.82, 1.0), clamp(stars * 4.0, 0.0, 1.0)), face, disc);
    let behind = light * (1.0 - clouds * mix(0.85, 0.4, disc));
    let alpha = clamp(clouds + behind * (1.0 - clouds), 0.0, 1.0);
    let color = (cloud * clouds + hue * behind * (1.0 - clouds)) / max(alpha, 0.0001);
    return vec4<f32>(color, alpha);
}
