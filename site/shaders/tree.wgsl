// A tree of blender/trees.py. The first coordinate of its pictures tells the parts from each other:
// leaves have it from 0 to 1, wood from 20 on. Below 0 it is what only casts a shadow, because what is
// cut out of a picture casts none (docs/ENGINE-GAPS.md E-09): the shadow is drawn of a mesh as it was
// made, so what is moved into the ground here is seen nowhere and still keeps the sun off.
// The first parameter tells whether lamps beside the tree are on; pictures of their light are not for
// a shader of our own (E-48).
fn vertex_offset(p: vec3<f32>, n: vec3<f32>, uv: vec2<f32>, time: f32, params: vec4<f32>) -> vec3<f32> {
    if uv.x < -0.5 {
        return vec3<f32>(0.0, -3.0, 0.0);
    }
    let leaf = step(0.0, uv.x) * step(uv.x, 1.0);
    let far = smoothstep(0.3, 3.5, length(p.xz));
    let slow = sin(time * 1.1 + p.x * 0.5 + p.z * 0.4) * 0.05 + sin(time * 2.3 + p.z * 1.7) * 0.02;
    let quick = sin(time * 5.1 + p.x * 9.0 + p.y * 7.0 + p.z * 8.0) * 0.012;
    return p + vec3<f32>(slow + quick, quick * 0.7, slow * 0.5 - quick) * leaf * (0.3 + far);
}

fn surface(s: SurfaceInput) -> vec4<f32> {
    let leaf = 1.0 - step(10.0, s.uv.x);
    let base = s.base_color.rgb;
    let sun = axiom_sun(0u, s.world_position);
    let facing = dot(s.normal, sun.direction);
    // A crown is no ball: light goes round it, and through the leaves towards whoever looks at the sun.
    let front = mix(max(facing, 0.0), clamp((facing + 0.45) / 1.45, 0.0, 1.0), leaf);
    let against = max(dot(-s.view_direction, sun.direction), 0.0);
    let through = leaf * (0.16 + 0.5 * against * against * against) * (1.0 - 0.5 * front);
    let lamps = vec3<f32>(0.34, 0.33, 0.29) * s.params.x * (0.55 - 0.45 * s.normal.y);
    let around = axiom_ambient_light(s.normal) + axiom_local_light(s.world_position, s.normal) + lamps;
    let lit = base * (around + sun.color * sun.shadow * front) + base * vec3<f32>(1.25, 1.2, 0.55) * sun.color * mix(0.35, 1.0, sun.shadow) * through;
    return vec4<f32>(axiom_finish(lit, s.world_position), s.base_color.a);
}
