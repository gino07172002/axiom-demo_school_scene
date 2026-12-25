"""PBR surfaces of the kit: base colour, normal and occlusion-roughness-metallic images made with
numpy, so the kit has no third-party textures and every surface can be regenerated.

UVs are in metres multiplied by the surface's `scale` (texture repeats per metre)."""
import bpy
import numpy as np

SURFACES = {}
_noise = {}


def _blur(a, sigma):
    n = a.shape[0]
    f = np.fft.fft2(a)
    k = np.fft.fftfreq(n)
    yy, xx = np.meshgrid(k, k, indexing="ij")
    return np.fft.ifft2(f * np.exp(-2 * (np.pi * sigma) ** 2 * (xx * xx + yy * yy))).real


def _unit(a):
    return (a - a.min()) / (a.max() - a.min())


def noise(n, seed, first=2, octaves=5):
    """Tileable fractal noise, 0..1."""
    key = (n, seed, first, octaves)
    if key not in _noise:
        rng = np.random.default_rng(seed)
        r = np.zeros((n, n))
        for o in range(octaves):
            sigma = n / (first * 2**o) / 2.5
            r += _unit(_blur(rng.standard_normal((n, n)), max(sigma, 0.6))) * 0.55**o
        _noise[key] = _unit(r)
    return _noise[key]


def _normal(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    v = np.stack([-dx, -dy, np.ones_like(h)], -1)
    return v / np.linalg.norm(v, axis=-1, keepdims=True) * 0.5 + 0.5


def _image(name, rgb, data):
    n = rgb.shape[0]
    image = bpy.data.images.new(name, n, n, alpha=False, is_data=data)
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    image.pixels.foreach_set(px.ravel())
    image.pack()
    return image


def _srgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255.0


class Surface:
    def __init__(self, material, scale):
        self.material, self.scale = material, scale


def _textured(name, base, height, rough, metal, strength, ao, double=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not double
    tree = m.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    link = tree.links.new

    def tex(image):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        return node.outputs[0]

    n = base.shape[0]
    link(tex(_image(name + ".c", base, False)), bsdf.inputs["Base Color"])
    bump = tree.nodes.new("ShaderNodeNormalMap")
    link(tex(_image(name + ".n", _normal(height, strength * n / 512), True)), bump.inputs["Color"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    flat = np.ones((n, n))
    orm = np.stack([flat * ao, np.clip(rough, 0.04, 1) * flat, flat * metal], -1)
    split = tree.nodes.new("ShaderNodeSeparateColor")
    link(tex(_image(name + ".r", orm, True)), split.inputs[0])
    link(split.outputs[1], bsdf.inputs["Roughness"])
    link(split.outputs[2], bsdf.inputs["Metallic"])
    return m


def _plain(name, color, rough, metal=0.0, alpha=1.0, emission=0.0, double=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = not double
    b = m.node_tree.nodes["Principled BSDF"]
    linear = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in color]
    b.inputs["Base Color"].default_value = (*linear, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    if emission:
        b.inputs["Emission Color"].default_value = (*linear, 1)
        b.inputs["Emission Strength"].default_value = emission
    return m


def _wood_floor():
    """Strip flooring worn along the grain: boards 9 cm wide running along x."""
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n] / n
    rows = 22
    row = np.floor(yy * rows)
    rng = np.random.default_rng(5)
    shift, tone = rng.random(rows)[row.astype(int)], rng.random((rows, 4))
    along = (xx + shift) * 2
    tone = tone[row.astype(int), np.floor(along).astype(int) % 4]
    seam = np.minimum((yy * rows) % 1, 1 - (yy * rows) % 1) / rows * n
    butt = np.minimum(along % 1, 1 - along % 1) / 2 * n
    gap = np.clip(1.4 - np.minimum(seam, butt), 0, 1)
    grain = _unit(_blur(np.random.default_rng(6).standard_normal((n, n)), 0.8))
    k = np.fft.fftfreq(n)
    streak = _unit(np.fft.ifft2(np.fft.fft2(grain) * np.exp(-(k[None, :] * 260) ** 2)).real)
    wear = noise(n, 11, 2, 4)
    v = 0.80 + 0.17 * (tone - 0.5) + 0.32 * (streak - 0.5) + 0.12 * (wear - 0.5)
    base = _srgb(158, 116, 82) * (v * (1 - 0.55 * gap))[..., None]
    return _textured("floor.wood", base, streak * 0.25 - gap * 0.9, 0.36 + 0.22 * wear + 0.2 * gap, 0, 1.2, 1)


def _grain_wood(name, rgb, rough, contrast=0.3):
    n = 512
    k = np.fft.fftfreq(n)
    g = np.random.default_rng(len(name)).standard_normal((n, n))
    streak = _unit(np.fft.ifft2(np.fft.fft2(g) * np.exp(-(k[None, :] * 200) ** 2 - (k[:, None] * 5) ** 2)).real)
    v = 0.9 + contrast * (streak - 0.5) + 0.08 * (noise(n, 21) - 0.5)
    return _textured(name, _srgb(*rgb) * v[..., None], streak * 0.3, rough + 0.15 * streak, 0, 1.0, 1)


def _mottled(name, rgb, contrast, rough, strength, seed, size=512, metal=0, first=4):
    a, b = noise(size, seed, first, 6), noise(size, seed + 1, 2, 3)
    v = 1 + contrast * (0.6 * (a - 0.5) + 0.8 * (b - 0.5))
    return _textured(name, _srgb(*rgb) * v[..., None], a, rough + 0.12 * (a - 0.5), metal, strength, 1)


def _concrete_paint():
    """Exterior paint on concrete: faint formwork joints and rain streaks."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n] / n
    a = noise(n, 31, 4, 6)
    k = np.fft.fftfreq(n)
    g = np.random.default_rng(33).standard_normal((n, n))
    rain = _unit(np.fft.ifft2(np.fft.fft2(g) * np.exp(-(k[:, None] * 150) ** 2 - (k[None, :] * 9) ** 2)).real)
    joint = np.clip(1.5 - np.minimum(yy, 1 - yy) * n, 0, 1)
    v = 1 + 0.05 * (a - 0.5) - 0.10 * np.clip(rain - 0.55, 0, 1) - 0.10 * joint
    return _textured("ext.concrete", _srgb(206, 200, 186) * v[..., None], a * 0.4 - joint * 0.4, 0.86 + 0.1 * a, 0, 0.7, 1)


def _ceiling_board():
    """Rock-wool ceiling board, 45 x 90 cm: worm marks are shallow, so they stay calm without
    mipmaps (docs/ENGINE-GAPS.md E-01)."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n] / n
    worm = np.clip(noise(n, 41, 24, 2) - 0.68, 0, 1) * 2.2
    joint = np.clip(1.3 - np.minimum((yy * 2) % 1, 1 - (yy * 2) % 1) / 2 * n, 0, 1)
    joint = np.maximum(joint, np.clip(1.3 - np.minimum(xx, 1 - xx) * n, 0, 1))
    v = 1 - 0.16 * worm - 0.22 * joint
    return _textured("ceiling.board", _srgb(232, 230, 222) * v[..., None], -worm - joint, 0.93, 0, 0.8, 1)


def _vinyl():
    n = 512
    a, b = noise(n, 51, 40, 2), noise(n, 52, 2, 4)
    v = 1 + 0.10 * (a - 0.5) + 0.10 * (b - 0.5)
    return _textured("floor.vinyl", _srgb(150, 163, 146) * v[..., None], b * 0.15, 0.24 + 0.2 * b, 0, 0.6, 1)


def _sand():
    n = 1024
    a, b = noise(n, 61, 60, 3), noise(n, 62, 2, 5)
    v = 1 + 0.16 * (a - 0.5) + 0.07 * (b - 0.5)
    return _textured("ground.sand", _srgb(176, 158, 130) * v[..., None], a * 0.5 + b * 0.3, 0.94, 0, 1.4, 1)


def build():
    def add(key, material, scale=1.0):
        SURFACES[key] = Surface(material, scale)

    add("floor.wood", _wood_floor(), 0.5)
    add("floor.vinyl", _vinyl(), 0.5)
    add("ceiling.board", _ceiling_board(), 1 / 0.9)
    add("plaster", _mottled("plaster", (228, 224, 212), 0.03, 0.82, 0.25, 71), 0.6)
    add("wainscot", _mottled("wainscot", (176, 190, 176), 0.03, 0.55, 0.2, 73), 0.6)
    add("concrete", _concrete_paint(), 1 / 1.8)
    add("cement", _mottled("cement", (158, 154, 146), 0.12, 0.9, 0.9, 75), 0.5)
    add("terrazzo", _mottled("terrazzo", (168, 163, 152), 0.22, 0.42, 0.4, 77, first=48), 0.8)
    add("wood", _grain_wood("wood", (196, 150, 98), 0.42), 1.0)
    add("wood.dark", _grain_wood("wood.dark", (128, 88, 54), 0.45), 1.0)
    # Pale laminate: desks stand out from the floor.
    add("desk", _grain_wood("desk", (232, 214, 178), 0.38, 0.12), 1.0)
    add("ground.sand", _sand(), 0.25)
    add("asphalt", _mottled("asphalt", (92, 91, 90), 0.3, 0.92, 2.4, 81, first=40), 0.5)
    add("curtain", _mottled("curtain", (229, 219, 194), 0.03, 0.95, 0.2, 83, first=60), 1.0)
    SURFACES["curtain"].material.use_backface_culling = False
    add("alu", _plain("alu", (0.76, 0.76, 0.75), 0.42, 0.5))
    add("steel", _plain("steel", (0.42, 0.43, 0.44), 0.42, 0.85))
    add("steel.white", _plain("steel.white", (0.88, 0.88, 0.85), 0.45))
    add("paint.door", _plain("paint.door", (0.80, 0.77, 0.67), 0.5))
    add("paint.green", _plain("paint.green", (0.33, 0.47, 0.42), 0.5))
    add("rubber", _plain("rubber", (0.30, 0.28, 0.26), 0.85))
    add("chalkboard", _mottled("chalkboard", (58, 98, 80), 0.10, 0.72, 0.2, 85), 0.35)
    add("felt", _mottled("felt", (104, 128, 98), 0.12, 0.96, 0.8, 87, first=60), 1.0)
    add("paper", _plain("paper", (0.93, 0.92, 0.88), 0.9))
    add("red", _plain("red", (0.72, 0.12, 0.10), 0.5))
    add("black", _plain("black", (0.05, 0.05, 0.05), 0.4))
    add("glass", _plain("glass", (0.78, 0.88, 0.88), 0.05, alpha=0.16))
    add("glass.frost", _plain("glass.frost", (0.88, 0.92, 0.91), 0.55, alpha=0.62))
    add("tube.off", _plain("tube.off", (0.86, 0.87, 0.86), 0.3))
    add("tube.on", _plain("tube.on", (1.0, 0.98, 0.93), 0.3, emission=9.0))
    return SURFACES
