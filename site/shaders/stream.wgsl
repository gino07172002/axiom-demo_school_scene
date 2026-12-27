// Water that falls from a shower, and where it lands. The first coordinate of the mesh runs around a
// jet and the second one down it, in metres; upright faces are jets, level ones the wet floor.
// Lamps at night are only in the pictures of light, which a shader of our own does not get
// (docs/ENGINE-GAPS.md E-48); so the first parameter tells whether they are on.
fn surface(s: SurfaceInput) -> vec4<f32> {
    let sun = axiom_sun(0u, s.world_position);
    let light = axiom_ambient_light(vec3<f32>(0.0, 1.0, 0.0)) * 1.1 + axiom_local_light(s.world_position, vec3<f32>(0.0, 1.0, 0.0)) * 0.4
        + sun.color * sun.shadow * 0.25 + vec3<f32>(0.03, 0.03, 0.035) + vec3<f32>(0.62, 0.62, 0.60) * s.params.x;
    let down = 1.0 - s.uv.y;
    // Drops, drawn long by their fall.
    let a = axiom_sample_tex0(vec2<f32>(s.uv.x * 2.3, down * 0.22 - s.time * 1.9)).b * 4.0;
    let b = axiom_sample_tex0(vec2<f32>(s.uv.x * 3.7 + 0.4, down * 0.31 - s.time * 2.6)).b * 4.0;
    let drops = smoothstep(0.35, 1.5, a * b);
    // Bright drops in a film that is darker than a white wall, or one would not see it there.
    let jet = drops * 0.5 + 0.1;
    // Rings where it lands.
    let c = axiom_sample_tex0(s.uv * 1.6 + vec2<f32>(0.3, 0.17) * s.time).b * 4.0;
    let d = axiom_sample_tex0(s.uv.yx * 2.1 - vec2<f32>(0.23, 0.36) * s.time).b * 4.0;
    let splash = smoothstep(0.7, 3.0, c * d) * 0.45 + 0.06;
    let level = step(0.7, abs(s.normal.y));
    let alpha = mix(jet, splash, level);
    return vec4<f32>(axiom_finish(light * mix(mix(0.5, 1.3, drops), 1.3, level), s.world_position), alpha);
}
