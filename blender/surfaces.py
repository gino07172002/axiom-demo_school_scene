"""PBR surfaces of the kit: base colour, normal and occlusion-roughness-metallic images made with
numpy, so the kit has no third-party textures and every surface can be regenerated.

UVs are in metres multiplied by the surface's `scale` (texture repeats per metre)."""
import math
import os

import bpy
import numpy as np

class Surfaces(dict):
    """Made when the first model asks for them: a few models need a few of them, and all take half a minute."""

    def __init__(self):
        super().__init__()
        self.recipes = {}

    def __missing__(self, key):
        make, scale, both = self.recipes[key]
        self[key] = Surface(make(), scale)
        if both:
            self[key].material.use_backface_culling = False
        return self[key]


SURFACES = Surfaces()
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
    h, w = rgb.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=False, is_data=data)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    image.pixels.foreach_set(px.ravel())
    image.pack()
    return image


def _srgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255.0


class Surface:
    def __init__(self, material, scale):
        self.material, self.scale = material, scale


def _cut_out(name, picture, rough):
    """What is drawn on nothing: the holes are cut out, not blended. `picture`: a file or an image."""
    m = _plain(name, (1, 1, 1), rough)
    tree = m.node_tree
    b, node, clip = tree.nodes["Principled BSDF"], tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeMath")
    node.image = bpy.data.images.load(picture) if isinstance(picture, str) else picture
    clip.operation = "ROUND"
    tree.links.new(node.outputs[0], b.inputs["Base Color"])
    tree.links.new(node.outputs[1], clip.inputs[0])
    tree.links.new(clip.outputs[0], b.inputs["Alpha"])
    return m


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

    # KIT_FLAT=normal or roughness leaves one kind of picture out, to see what it does (A2-2).
    without = os.environ.get("KIT_FLAT")
    if without == "normal":
        strength = 0
    elif without == "roughness":
        rough = 0.6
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


def _wood_floor(name="floor.wood", rgb=(168, 122, 82)):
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
    v = 0.92 + 0.19 * (tone - 0.5) + 0.10 * (streak - 0.5) + 0.12 * (wear - 0.5)
    base = _srgb(*rgb) * (v * (1 - 0.30 * gap))[..., None]
    return _textured(name, base, streak * 0.07 - gap * 0.6, 0.30 + 0.26 * wear + 0.2 * gap, 0, 1.0, 1)


def _figured_wood(name, rgb, rough, contrast, seed, n=1024, worn=0.0, rings=7):
    """Sliced veneer along x: arches of the year rings, pores, and wear. The lines stay faint:
    from where people stand, such a door has one colour."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    k = np.fft.fftfreq(n)
    drift = noise(n, seed, 1, 3)
    # Stretched along the grain.
    f = np.fft.fft2(np.random.default_rng(seed).standard_normal((n, n)))
    long = _unit(np.fft.ifft2(f * np.exp(-(k[None, :] * 420) ** 2 - (k[:, None] * 40) ** 2)).real)
    fine = np.fft.ifft2(f * np.exp(-(k[None, :] * 110) ** 2 - (k[:, None] * 2.2) ** 2)).real
    fine = np.clip(fine / fine.std(), -2.5, 2.5) / 5 + 0.5
    # Short dark strokes, which are what the eye takes for wood from near.
    g = np.fft.fft2(np.random.default_rng(seed + 1).standard_normal((n, n)))
    pores = np.fft.ifft2(g * np.exp(-(k[None, :] * 34) ** 2 - (k[:, None] * 1.6) ** 2)).real
    pores = np.clip(pores / pores.std() - 1.5, 0, 1.2) / 1.2
    rings = (0.5 + 0.5 * np.sin(2 * np.pi * (rings * yy + 0.6 * rings * long + 0.25 * rings * drift))) ** 2
    v = 1 + contrast * (0.7 * (0.5 - rings) + 0.25 * (long - 0.5) + 1.2 * (fine - 0.5) - 0.9 * pores)
    v += 0.12 * (noise(n, seed + 3, 2, 2) - 0.5)
    height, shine = 0.08 * fine - 0.22 * pores, rough + 0.06 * fine + 0.12 * pores + 0.10 * (drift - 0.5)
    if worn:
        rng = np.random.default_rng(seed + 9)
        marks = np.zeros((n, n))
        for _ in range(int(90 * worn)):
            x, y, a, long_ = rng.random(), rng.random(), rng.uniform(0, np.pi), rng.uniform(0.02, 0.12)
            t = np.linspace(0, 1, int(long_ * n * 1.5))
            bend = rng.uniform(-0.3, 0.3)
            px = ((x + long_ * t * np.cos(a + bend * t)) * n).astype(int) % n
            py = ((y + long_ * t * np.sin(a + bend * t)) * n).astype(int) % n
            marks[py, px] = np.maximum(marks[py, px], rng.uniform(0.3, 1) * np.sin(np.pi * t))
        marks = np.clip(_blur(marks, 0.6) * 1.6, 0, 1)
        rubbed = np.clip(noise(n, seed + 5, 3, 4) - 0.5, 0, 1) * 2
        v += worn * (0.035 * marks - 0.05 * rubbed)
        height, shine = height - 0.06 * marks, shine + 0.16 * marks - 0.12 * rubbed
    return _textured(name, _srgb(*rgb) * v[..., None], height, shine, 0, 0.7, 1)


def _capped_steel():
    """A bar whose ends, at u = 0 and 1, sit in black caps."""
    n = 128
    u = np.mgrid[0:n, 0:n][1] / n
    cap = np.clip((np.abs(u - 0.5) - 0.40) * 60, 0, 1)
    a = noise(n, 103, 12, 6)
    rgb = _srgb(164, 167, 167) * (1 + 0.05 * (a - 0.5))[..., None] * (1 - cap)[..., None] + _srgb(34, 34, 36) * cap[..., None]
    return _textured("steel.capped", rgb, a, 0.4 + 0.3 * cap, 0.55 * (1 - cap), 0.25, 1)


def _tray():
    """The side of a steel tray, 0 to 1 over its length and height: a folded rim, a pressed panel
    and its slots."""
    n = 256
    yy, xx = np.mgrid[0:n, 0:n] / n
    x, y = np.minimum(xx, 1 - xx) * 0.54, yy * 0.095
    rim = np.clip((0.009 - np.minimum(y, 0.095 - y)) / 0.002, 0, 1)
    press = np.minimum(np.minimum(x - 0.03, y - 0.020), 0.075 - y)
    groove = np.exp(-((press / 0.0022) ** 2))
    along = np.abs(((xx * 0.54 - 0.27) + 0.045) % 0.09 - 0.045)
    inside = np.hypot(np.maximum(along - 0.024, 0), y - 0.0475) < 0.0055
    slot = (inside & (np.abs(xx - 0.5) * 0.54 < 0.135)).astype(float)
    a = noise(n, 104, 12, 5)
    v = (1 + 0.05 * (a - 0.5) + 0.10 * rim - 0.16 * groove) * (1 - 0.82 * slot)
    return _textured("steel.tray", _srgb(158, 162, 164) * v[..., None], 1.5 * rim - 2.0 * groove - 2.0 * slot, 0.34 + 0.1 * a, 0.55 * (1 - slot), 0.5, 1)


def _screwed_wood():
    """The board of a chair's back, 0 to 1 over its width and height, with its screws."""
    n = 512
    m = _figured_wood("chair.back", (226, 206, 168), 0.36, 0.12, 231, n, 0.5)
    node = next(x for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image.name.startswith("chair.back.c"))
    px = np.empty(n * n * 4, np.float32)
    node.image.pixels.foreach_get(px)
    px = px.reshape(n, n, 4)
    yy, xx = np.mgrid[0:n, 0:n] / n
    for x in (0.07, 0.93):
        for y in (0.3, 0.7):
            r = np.hypot((xx - x) * 0.36, (yy - y) * 0.19)
            for size, tone in ((0.0085, 0.30), (0.0065, 0.62)):
                k = np.clip((size - r) / 0.0012, 0, 1)[..., None]
                px[..., :3] = px[..., :3] * (1 - k) + tone * k
            slot = (np.abs((yy - y) * 0.19) < 0.0009) & (r < 0.005)
            px[slot, :3] = 0.25
    node.image.pixels.foreach_set(px.ravel())
    node.image.pack()
    return m


def _mottled(name, rgb, contrast, rough, strength, seed, size=512, metal=0, first=4):
    a, b = noise(size, seed, first, 6), noise(size, seed + 1, 2, 3)
    v = 1 + contrast * (0.6 * (a - 0.5) + 0.8 * (b - 0.5))
    return _textured(name, _srgb(*rgb) * v[..., None], a, rough + 0.12 * (a - 0.5), metal, strength, 1)


def _perforated():
    """Board against echoes, 0.9 m wide: a hole every 56 mm."""
    n, step = 512, 32
    yy, xx = np.mgrid[0:n, 0:n]
    far = np.hypot(xx % step - step / 2 + 0.5, yy % step - step / 2 + 0.5)
    hole = np.clip(5.5 - far, 0, 1)
    joint = np.clip(1.5 - np.minimum(xx, n - 1 - xx), 0, 1)
    v = (0.98 + 0.04 * (noise(n, 241, 24, 4) - 0.5)) * (1 - 0.55 * hole) * (1 - 0.35 * joint)
    return _textured("panel.holes", _srgb(216, 203, 176) * v[..., None], -hole - joint, 0.85, 0, 0.6, 1)


def _concrete_paint():
    """Exterior paint on concrete: faint formwork joints and rain streaks."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n] / n
    a = noise(n, 31, 4, 6)
    k = np.fft.fftfreq(n)
    g = np.random.default_rng(33).standard_normal((n, n))
    rain = _unit(np.fft.ifft2(np.fft.fft2(g) * np.exp(-(k[:, None] * 150) ** 2 - (k[None, :] * 9) ** 2)).real)
    joint = np.clip(1.5 - np.minimum(yy, 1 - yy) * n, 0, 1)
    v = 1 + 0.05 * (a - 0.5) - 0.12 * np.clip(rain - 0.5, 0, 1) - 0.14 * joint
    return _textured("ext.concrete", _srgb(188, 181, 165) * v[..., None], a * 0.4 - joint * 0.4, 0.86 + 0.1 * a, 0, 0.7, 1)


def _folded():
    """A roof of folded steel sheets, 0.6 m from one seam to the next, painted; the seams run along y."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n] / n
    seam = np.clip(1 - np.abs(xx - 0.5) * n / 14, 0, 1)
    rib = np.clip(1 - np.abs((xx * 4) % 1 - 0.5) * n / 4 / 8, 0, 1) * (np.abs(xx - 0.5) > 0.1)
    a = noise(n, 257, 4, 5)
    v = 1 + 0.1 * (a - 0.5) - 0.12 * np.clip(np.abs(xx - 0.5) * n / 20 - 0.7, 0, 1) * (np.abs(xx - 0.5) * n < 34)
    return _textured("roof.steel", _srgb(104, 124, 120) * v[..., None], seam * 5 + rib, 0.5 + 0.15 * a, 0.1, 1.2, 1)


def _ceiling_board():
    """Rock-wool ceiling board, 45 x 90 cm: with shallow worm marks."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n] / n
    worm = np.clip(noise(n, 41, 24, 2) - 0.68, 0, 1) * 2.2
    joint = np.clip(1.3 - np.minimum((yy * 2) % 1, 1 - (yy * 2) % 1) / 2 * n, 0, 1)
    joint = np.maximum(joint, np.clip(1.3 - np.minimum(xx, 1 - xx) * n, 0, 1))
    v = 1 - 0.09 * worm - 0.12 * joint
    return _textured("ceiling.board", _srgb(238, 237, 232) * v[..., None], -worm - joint, 0.93, 0, 0.3, 1)


def _vinyl():
    n = 512
    a, b = noise(n, 51, 40, 2), noise(n, 52, 2, 4)
    v = 1 + 0.10 * (a - 0.5) + 0.10 * (b - 0.5)
    return _textured("floor.vinyl", _srgb(150, 163, 146) * v[..., None], b * 0.15, 0.24 + 0.2 * b, 0, 0.6, 1)


def _sand():
    n = 1024
    a, b = noise(n, 61, 60, 3), noise(n, 62, 2, 5)
    # Little of the slow part: seen from the roof, it shows how the picture repeats.
    v = 1 + 0.07 * (a - 0.5) + 0.03 * (b - 0.5)
    return _textured("ground.sand", _srgb(176, 158, 130) * v[..., None], a * 0.5 + b * 0.3, 0.94, 0, 0.6, 1)


def _tiles(name, rgb, across, grout, vary, rough, n=512):
    """Glazed tiles, `across` of them in a picture. The joints stay pale, as in a room that is
    cleaned every day."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    u, v = (xx * across) % 1, (yy * across) % 1
    edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * n / across
    joint = np.clip(1.6 - edge, 0, 1)
    rng = np.random.default_rng(141)
    tone = rng.random((across, across))[(yy * across).astype(int), (xx * across).astype(int)]
    dirt = noise(n, 143, 2, 4)
    base = _srgb(*rgb) * (1 + vary * (tone - 0.5) + 0.05 * (dirt - 0.5))[..., None]
    base = base * (1 - joint)[..., None] + _srgb(*grout) * joint[..., None]
    # Every tile lies a little differently, which breaks up what it mirrors.
    lean = 0.05 * ((u - 0.5) * (tone - 0.5) + (v - 0.5) * (np.roll(tone, n // across) - 0.5))
    return _textured(name, base, lean - 0.5 * joint, rough + 0.08 * dirt + 0.5 * joint, 0, 0.8, 1)


def _beads(name, first, second):
    """Discs on a line along x, half a metre of them: four of one colour, four of another."""
    n = 256
    yy, xx = np.mgrid[0:n, 0:n] / n
    along = (xx * 8) % 1
    gap = np.clip((np.abs(along - 0.5) - 0.40) * 14, 0, 1)
    other = (xx >= 0.5)[..., None]
    rgb = np.where(other, _srgb(*second), _srgb(*first)) * (1 - 0.75 * gap)[..., None]
    return _textured(name, rgb, 3.0 * np.sqrt(np.clip(1 - (2 * along - 1) ** 2, 0, 1)), 0.45, 0, 0.6, 1)


def _slots(name, rgb, dark):
    """A grating of plastic bars, 10 cm of it: bars along x, a rib across them."""
    n = 64
    yy, xx = np.mgrid[0:n, 0:n] / n
    gap = np.clip((0.30 - np.abs((yy * 5) % 1 - 0.5)) * 12, 0, 1) * np.clip((0.44 - np.abs(xx - 0.5)) * 24, 0, 1)
    rgb = _srgb(*rgb) * (1 - gap)[..., None] + _srgb(*dark) * gap[..., None]
    return _textured(name, rgb, -2.0 * gap, 0.6 + 0.3 * gap, 0, 0.6, 1)


def _stain():
    """What the rain washes down a wall below a sill: streaks, 0 to 1 from the bottom up."""
    n = 256
    yy, xx = np.mgrid[0:n, 0:n] / n
    k = np.fft.fftfreq(n)
    g = np.random.default_rng(151).standard_normal((n, n))
    line = _unit(np.fft.ifft2(np.fft.fft2(g) * np.exp(-(k[:, None] * 300) ** 2 - (k[None, :] * 5) ** 2)).real)
    broad = noise(n, 153, 3, 3)
    length = 0.25 + 0.9 * _unit(noise(n, 155, 8, 2))[0][None, :]
    fall = np.clip(1 - (1 - yy) / length, 0, 1) ** 1.3
    alpha = np.clip(1.5 * (line - 0.42), 0, 1) * fall * 0.42 + 0.10 * broad * yy**3
    # Nothing at the rim, or the sheet would show.
    alpha *= np.clip(np.minimum(np.minimum(xx, 1 - xx) * 12, np.minimum(yy, 1 - yy) * 40), 0, 1)
    return _faded("stain", (0.20, 0.19, 0.17), alpha)


def _faded(name, color, alpha, rough=1.0, rgb=None):
    """One colour, or those of a picture, that cover what is behind them more or less."""
    m = _plain(name, color, rough)
    image = bpy.data.images.new(name + ".c", alpha.shape[1], alpha.shape[0], alpha=True)
    px = np.empty((*alpha.shape, 4), np.float32)
    px[..., :3], px[..., 3] = color if rgb is None else rgb, alpha
    image.pixels.foreach_set(px.ravel())
    image.pack()
    node = m.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    b = m.node_tree.nodes["Principled BSDF"]
    m.node_tree.links.new(node.outputs[0], b.inputs["Base Color"])
    m.node_tree.links.new(node.outputs[1], b.inputs["Alpha"])
    m.surface_render_method = "BLENDED"
    return m


COURT = (15.2, 28.2)  # metres that the picture of the lines covers
TRACK = (94.0, 42.0)  # and the one of the running track
STRAIGHT, INNER, LANES = 52.0, 15.3, 5  # 200 m along the inner edge, with a lane 1 m wide


class _Lines:
    """Lines on a floor, seen from above, north up. A picture, because from the other end of a hall a
    line is thinner than a pixel: its smaller copies fade, where surfaces would break up."""

    def __init__(self, size, wide, high, floor):
        self.step = size[0] / wide
        self.ys, self.xs = (np.arange(high) + 0.5) * size[1] / high - size[1] / 2, (np.arange(wide) + 0.5) * self.step - size[0] / 2
        # What is transparent has the colour of the floor: the smaller copies mix it in.
        self.rgb, self.alpha = np.empty((high, wide, 3), np.float32), np.zeros((high, wide), np.float32)
        self.rgb[:] = floor

    def paint(self, color, x0, y0, x1, y1, away):
        """`away`: how far from the line's edge, positive outside, on the points of a part."""
        cols = slice(*np.searchsorted(self.xs, (x0 - 0.05, x1 + 0.05)))
        rows = slice(*np.searchsorted(self.ys, (y0 - 0.05, y1 + 0.05)))
        cover = np.clip(0.5 - away(self.xs[None, cols], self.ys[rows, None]) / self.step, 0, 1)
        self.rgb[rows, cols] += (np.array(color, np.float32) - self.rgb[rows, cols]) * (cover > 0)[..., None]
        self.alpha[rows, cols] = np.maximum(self.alpha[rows, cols], cover * 0.95)

    def line(self, color, x0, y0, x1, y1, thick=0.05):
        (x0, x1), (y0, y1), h = sorted((x0, x1)), sorted((y0, y1)), thick / 2
        self.paint(color, x0 - h, y0 - h, x1 + h, y1 + h, lambda x, y: np.maximum(np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2, np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2) - h)

    def arc(self, color, cx, cy, r, low, up, thick=0.05):
        """The part of a circle between two heights."""
        self.paint(color, cx - r - 0.1, low, cx + r + 0.1, up, lambda x, y: np.where((y >= low) & (y <= up), np.abs(np.hypot(x - cx, y - cy) - r) - thick / 2, 1.0))


def _court():
    """The lines on the floor of a gymnasium: basketball, volleyball across it, and badminton twice."""
    lines = _Lines(COURT, 2048, 4096, _srgb(188, 160, 118))
    line, arc = lines.line, lines.arc
    green, white, black = (0.03, 0.24, 0.15), (0.92, 0.92, 0.9), (0.02, 0.02, 0.02)
    # badminton, 13.4 x 6.1 m
    for y in (-7.5, 7.5):
        for dy in (-3.05, -2.59, 2.59, 3.05):
            line(green, -6.7, y + dy, 6.7, y + dy, 0.04)
        for x in (-6.7, -5.94, -1.98, 1.98, 5.94, 6.7):
            line(green, x, y - 3.05, x, y + 3.05, 0.04)
        for x in (-1, 1):
            line(green, x * 6.7, y, x * 1.98, y, 0.04)
    # volleyball, 9 x 18 m
    for x in (-4.5, 4.5):
        line(white, x, -9, x, 9)
    for y in (-9, -3, 3, 9):
        line(white, -4.5, y, 4.5, y)
    # basketball, 15 x 28 m
    for x in (-7.5, 7.5):
        line(black, x, -14, x, 14)
    for y in (-14, 0, 14):
        line(black, -7.5, y, 7.5, y)
    arc(black, 0, 0, 1.8, -2, 2)
    for way in (-1, 1):
        end, free, ring = -way * 14, -way * 8.2, -way * 12.425
        for x in (-2.45, 2.45):
            line(black, x, end, x, free)
        line(black, -2.45, free, 2.45, free)
        arc(black, 0, free, 1.8, *sorted((free, free + way * 2)))
        corner = ring + way * math.sqrt(6.75**2 - 6.6**2)
        for x in (-6.6, 6.6):
            line(black, x, end, x, corner)
        arc(black, 0, ring, 6.75, *sorted((corner, ring + way * 7)))
    return _faded("court.lines", (0.6, 0.5, 0.35), lines.alpha, 0.45, lines.rgb)


def _yard():
    """Chalk on sand, a week old: five lanes round a small football field, and the ground that so many
    feet have made darker."""
    lines = _Lines(TRACK, 4096, 2048, _srgb(150, 130, 102))
    white, half = (0.86, 0.86, 0.83), STRAIGHT / 2
    for i in range(LANES + 1):
        r = INNER + i
        for way in (-1, 1):
            lines.line(white, -half, way * r, half, way * r, 0.1)
            lines.paint(white, *((half, -r - 0.1, half + r + 0.1, r + 0.1) if way > 0 else (-half - r - 0.1, -r - 0.1, -half, r + 0.1)), lambda x, y: np.where((x - way * half) * way >= 0, np.abs(np.hypot(x - way * half, y) - r) - 0.05, 1.0))
    # where they finish, start, and hand over
    for x in (-half + 4, half - 4):
        lines.line(white, x, INNER, x, INNER + LANES, 0.1)
    for i in range(LANES):
        x = half - 4 - 3.1 * (i + 1)
        lines.line(white, x, -INNER - i, x, -INNER - i - 1, 0.1)
    # football for whoever stays on during the break
    for x in (-24, 24):
        lines.line(white, x, -12, x, 12, 0.12)
        a, b = sorted((x, x - math.copysign(6.5, x)))
        for y in (-6.5, 6.5):
            lines.line(white, a, y, b, y, 0.12)
        lines.line(white, x - math.copysign(6.5, x), -6.5, x - math.copysign(6.5, x), 6.5, 0.12)
    for y in (-12, 12):
        lines.line(white, -24, y, 24, y, 0.12)
    lines.line(white, 0, -12, 0, 12, 0.12)
    lines.arc(white, 0, 0, 4.5, -5, 5, 0.12)
    big = noise(512, 463, 6, 5).repeat(4, 0).repeat(8, 1)
    small = np.tile(noise(1024, 465, 40, 4), (2, 4))
    chalk = lines.alpha * np.clip(0.5 + 1.6 * (big - 0.3) + 0.8 * (small - 0.5), 0.3, 1.0)
    # how far a place is from the middle of the lanes, and from that of the field
    x, y = np.maximum(np.abs(lines.xs) - half, 0)[None, :], lines.ys[:, None]
    lane = np.clip(1.25 - np.abs(np.hypot(x, y) - INNER - 2.2) / 3.2, 0, 1)
    field = np.clip(1.2 - np.hypot(lines.xs[None, :] / 26, y / 13), 0, 1)
    feet = np.maximum(lane, field) * (0.1 + 0.5 * np.clip(big - 0.25, 0, 1)) * (0.75 + 0.5 * small)
    return _faded("yard.lines", (0.3, 0.25, 0.18), np.maximum(chalk, feet * 0.95), 1.0, lines.rgb)


def _worn():
    """What years do to a yard: darker where it stays damp, paler where the wind has been."""
    n = 1024
    a, b = noise(n, 467, 3, 6), noise(n, 469, 24, 4)
    v = np.clip((a - 0.5) * 2.4, -1, 1)
    rgb = np.where(v[..., None] > 0, _srgb(118, 100, 78), _srgb(212, 196, 166)).astype(np.float32)
    return _faded("ground.worn", (0.3, 0.25, 0.18), np.clip(np.abs(v) * (0.42 + 0.5 * b), 0, 0.6).astype(np.float32), 1.0, rgb)


def _wheel():
    """Of a bicycle, from the side: tyre, rim, spokes, hub."""
    n = 256
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    r, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    tyre, rim, hub = (r > 0.89) & (r < 0.985), (r > 0.83) & (r <= 0.89), r < 0.1
    # each second spoke leaves the hub on the other side of it
    turn = np.arcsin(np.clip(0.09 / np.maximum(r, 0.12), -1, 1))
    spokes = np.zeros((n, n), bool)
    for way in (-1, 1):
        t = (a + way * turn) * 9 / math.pi
        spokes |= np.abs(t - np.round(t)) * math.pi / 9 * r < 0.011
    px = np.zeros((n, n, 4), np.float32)
    px[..., :3] = _srgb(150, 152, 152)
    px[tyre, :3] = _srgb(38, 38, 40)
    px[rim | hub, :3] = _srgb(196, 198, 198)
    px[..., 3] = tyre | rim | hub | (spokes & (r < 0.86))
    image = bpy.data.images.new("wheel.c", n, n, alpha=True)
    image.pixels.foreach_set(px.ravel())
    image.pack()
    return _cut_out("wheel", image, 0.6)


def _blocks():
    """A wall of concrete blocks, 40 x 20 cm, every second row half a block further; 1.6 m of it."""
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n] / n
    row = np.floor(yy * 8)
    u, v = (xx * 4 + 0.5 * (row % 2)) % 1, yy * 8 % 1
    edge = np.minimum(np.minimum(u, 1 - u) * 0.4, np.minimum(v, 1 - v) * 0.2)
    joint = np.clip(1 - (edge - 0.003) / 0.004, 0, 1)
    pick = np.random.default_rng(471).uniform(0.93, 1.05, (8, 4))
    each = pick[row.astype(int) % 8, np.floor(xx * 4 + 0.5 * (row % 2)).astype(int) % 4]
    a, b = noise(n, 473, 70, 3), noise(n, 475, 3, 5)
    shade = each * (1 + 0.16 * (a - 0.5) + 0.22 * (b - 0.5)) * (1 - 0.3 * joint)
    return _textured("block", _srgb(150, 147, 140) * shade[..., None], a * 0.35 - joint * 1.2, 0.93, 0, 1.0, 1)


def _twigs(name, rgb, n=256, leaves=95, seed=229):
    """Leaves that hang together, on nothing: what breaks the outline of a shrub or a tree."""
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n] / n - 0.5
    px = np.zeros((n, n, 4), np.float32)
    px[..., :3] = np.array(rgb) / 255
    for _ in range(leaves):
        away, a, turn = 0.4 * math.sqrt(r.random()), r.uniform(0, math.tau), r.uniform(0, math.tau)
        dx, dy = xx - away * math.cos(a), yy - away * math.sin(a)
        u, v = dx * math.cos(turn) + dy * math.sin(turn), dy * math.cos(turn) - dx * math.sin(turn)
        inside = (u / 0.062) ** 2 + (v / (0.026 * (1.05 - u / 0.13))) ** 2 < 1
        px[inside, :3] = np.array(rgb) / 255 * r.uniform(0.65, 1.5) * (1 - 0.18 * (np.abs(v[inside, None]) < 0.004))
        px[inside, 3] = 1
    image = bpy.data.images.new(name + ".c", n, n, alpha=True)
    image.pixels.foreach_set(px.ravel())
    image.pack()
    m = _cut_out(name, image, 0.9)
    m.use_backface_culling = False
    return m


def _leaves(name, kind, tones, long, wide, count, seed, n=1024, fallen=False):
    """Four squares of a twig with leaves, a square is 1.35 m; the last one is dark, for the inside
    of a crown. `fallen`: the leaves lie anywhere, without twigs. `tones`: (share, colour), `long`, `wide`: of a leaf in metres."""
    r = np.random.default_rng(seed)
    px = np.zeros((n, n, 4), np.float32)
    px[..., :3] = sum(share * _srgb(*rgb) for share, rgb in tones) / sum(share for share, _ in tones) * 0.8
    half, metre = n // 2, n / 2 / 1.35
    shares = np.cumsum([share for share, _ in tones]) / sum(share for share, _ in tones)

    def put(ox, oy, x, y, reach, shade):
        """The pixels around a point of a square, as offsets from it; `shade` tells colour and place."""
        k = int(reach) + 2
        x0, x1, y0, y1 = max(int(x) - k, 2), min(int(x) + k, half - 2), max(int(y) - k, 2), min(int(y) + k, half - 2)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1]
        color, there = shade(xx - x, yy - y)
        part = px[oy + y0 : oy + y1, ox + x0 : ox + x1]
        part[there, :3] = np.clip(color[there], 0, 1)
        part[there, 3] = 1

    def leaf(ox, oy, x, y, turn, light):
        rgb = _srgb(*tones[int(np.searchsorted(shares, r.random()))][1]) * light * r.uniform(0.82, 1.18)
        size, bent = r.uniform(0.75, 1.15) * metre, r.uniform(0.75, 1.0)

        def shade(dx, dy):
            u = (dx * math.cos(turn) + dy * math.sin(turn)) / (long * size)
            v = (dy * math.cos(turn) - dx * math.sin(turn)) / (wide * size * bent)
            if kind == "fan":
                away, a = np.hypot(u, v * wide / long), np.abs(np.arctan2(v * wide / long, u))
                there = (a < 0.95) & (away < 1 - 0.05 * np.cos(a * 14) - 0.22 * (a < 0.07)) | (a < 0.12) & (away < 0.3)
                vein = 0.06 * np.cos(np.arctan2(v, u) * 40)
                return rgb * (0.86 + 0.3 * away + vein)[..., None], there
            t = np.clip(u, 0, 1)
            edge = 0.5 * np.sin(np.pi * t**0.85) ** 0.85 * (1 - 0.15 * t)
            there = (u > 0) & (u < 1) & (np.abs(v) < edge)
            # Its two halves lean differently, and the rib between them is pale.
            tone = np.where(v > 0, 1.1, 0.9) - 0.12 * np.clip(np.abs(v) / np.maximum(edge, 0.01) - 0.7, 0, 1) + 0.22 * (np.abs(v) < 0.05)
            return rgb * tone[..., None], there

        put(ox, oy, x, y, long * size * 1.05, shade)

    for cell in range(4):
        ox, oy = (cell % 2) * half, (cell // 2) * half
        dark = 0.55 if cell == 3 else 1.0
        if fallen:
            for _ in range(count):
                leaf(ox, oy, *r.uniform(half * 0.05, half * 0.95, 2), r.uniform(0, math.tau), r.uniform(0.7, 1.1))
            continue
        # Twigs from the lower middle outwards; leaves along them, the ones behind first.
        twigs = []
        for k in range(9):
            a = math.pi / 2 + (k - 4) * 0.27 + r.uniform(-0.1, 0.1)
            length = half * (0.9 - 0.055 * abs(k - 4)) * r.uniform(0.82, 1.0)
            twigs.append((a, length, r.uniform(-0.4, 0.4)))

        def along(twig, t):
            a, length, bend = twig
            return half / 2 + math.cos(a + bend * t) * length * t * 0.92, half * 0.04 + math.sin(a + bend * t) * length * t

        for depth, light in ((0, 0.52), (1, 0.8), (2, 1.08)):
            if depth == 2:
                for twig in twigs:
                    for t in np.linspace(0, 0.95, 70):
                        x, y = along(twig, t)
                        thick = 3.2 * (1 - 0.7 * t)
                        put(ox, oy, x, y, thick, lambda dx, dy: (np.broadcast_to(_srgb(84, 66, 50) * dark, (*dx.shape, 3)), np.hypot(dx, dy) < thick))
            for _ in range(count):
                twig = twigs[r.integers(len(twigs))]
                t = r.uniform(0.12, 1.0) ** 0.7
                x, y = along(twig, t)
                spread = 0.05 * metre * (2.2 - depth * 0.6)
                turn = twig[0] + r.choice((-1, 1)) * r.uniform(0.35, 1.5)
                leaf(ox, oy, x + r.normal(0, spread), y + r.normal(0, spread), turn, light * dark)
    if fallen:
        # So few would vanish from a cut-out picture a few steps away.
        return _faded(name, (0.3, 0.2, 0.1), px[..., 3], 1.0, px[..., :3])
    image = bpy.data.images.new(name + ".c", n, n, alpha=True)
    image.pixels.foreach_set(px.ravel())
    image.pack()
    return _cut_out(name, image, 1.0)


def _wire(name, n, alpha, rgb=(0.55, 0.60, 0.57)):
    """Chain link, one mesh of it, with soft lines."""
    yy, xx = np.mgrid[0:n, 0:n] / n
    line = np.minimum(np.abs((xx + yy) % 1 - 0.5), np.abs((xx - yy) % 1 - 0.5))
    m = _faded(name, rgb, np.clip(1.6 - line * n / 1.1, 0, 1) * alpha)
    m.use_backface_culling = False
    return m


def load(path):
    image = bpy.data.images.load(path)
    w, h = image.size
    px = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    return px.reshape(h, w, 4)[..., :3]


def picture(name, rgb, rough):
    """What is printed or painted, with the relief of paper; `rgb` has its rows from below."""
    n = 256
    grain = noise(n, 91, 32, 3)
    m = _textured(name, np.ones((n, n, 3), np.float32), grain, rough + 0.1 * (grain - 0.5), 0, 0.25, 1)
    node = next(x for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image.name.startswith(name + ".c"))
    bpy.data.images.remove(node.image)
    node.image = _image(name + ".c", rgb, False)
    return m


def build():
    def add(key, make, scale=1.0, both=False):
        SURFACES.recipes[key] = (make, scale, both)

    add("floor.wood", lambda: _wood_floor(), 0.5)
    # Where no desks cover it: the darker one would colour the whole ceiling.
    add("floor.pale", lambda: _wood_floor("floor.pale", (190, 170, 142)), 0.5)
    add("floor.vinyl", lambda: _vinyl(), 0.5)
    # The gymnasium
    add("floor.court", lambda: _wood_floor("floor.court", (206, 176, 132)), 0.5)
    add("panel.wood", lambda: _figured_wood("panel.wood", (206, 174, 130), 0.5, 0.12, 245, 512, rings=4), 0.8)
    add("roof.steel", _folded, 1 / 0.6)
    add("board.wool", lambda: _mottled("board.wool", (176, 168, 148), 0.16, 0.95, 1.4, 259, 256, first=90), 1 / 0.91)
    add("curtain.gym", lambda: _mottled("curtain.gym", (74, 98, 84), 0.08, 0.9, 0.4, 247, 128, first=24), 1.0, both=True)
    add("court.lines", _court)
    add("yard.lines", _yard)
    add("ground.worn", _worn, 1 / 37)
    add("wheel", _wheel)
    add("block", _blocks, 1 / 1.6)
    add("turf", lambda: _mottled("turf", (84, 104, 68), 0.1, 0.97, 1.2, 477, 512, first=110), 0.6)
    add("court.paint", lambda: _mottled("court.paint", (84, 106, 98), 0.07, 0.9, 1.0, 479, 512, first=90), 0.5)
    add("soil", lambda: _mottled("soil", (124, 104, 82), 0.2, 0.97, 1.4, 481, 512, first=30), 0.4)
    add("net", lambda: _wire("net", 32, 0.95, (0.93, 0.93, 0.9)), 1.0)
    add("ball.orange", lambda: _mottled("ball.orange", (186, 96, 48), 0.08, 0.62, 0.6, 249, 128, first=48), 4.0)
    add("ball.volley", lambda: _mottled("ball.volley", (228, 214, 150), 0.08, 0.5, 0.2, 251, 64, first=6), 2.0)
    add("mat.green", lambda: _mottled("mat.green", (72, 112, 96), 0.08, 0.6, 0.4, 253, 128, first=24), 1.5)
    add("canvas", lambda: _mottled("canvas", (222, 214, 192), 0.07, 0.92, 0.8, 255, 256, first=60), 1.5)
    add("ceiling.board", lambda: _ceiling_board(), 1 / 0.9)
    add("plaster", lambda: _mottled("plaster", (234, 231, 222), 0.03, 0.82, 0.25, 71), 0.6)
    add("wainscot", lambda: _mottled("wainscot", (176, 190, 176), 0.03, 0.55, 0.2, 73), 0.6)
    add("concrete", lambda: _concrete_paint(), 1 / 1.8)
    add("cement", lambda: _mottled("cement", (158, 154, 146), 0.12, 0.9, 0.9, 75), 0.5)
    add("terrazzo", lambda: _mottled("terrazzo", (168, 163, 152), 0.22, 0.42, 0.4, 77, first=48), 0.8)
    add("wood", lambda: _figured_wood("wood", (190, 150, 106), 0.42, 0.15, 201, 512, rings=4), 1.6)
    add("wood.dark", lambda: _figured_wood("wood.dark", (122, 88, 60), 0.42, 0.17, 211, 512, rings=4), 1.6)
    # Pale laminate: desks stand out from the floor.
    add("desk", lambda: _figured_wood("desk", (222, 200, 160), 0.34, 0.14, 221, 1024, 1.0, rings=4), 1.5)
    add("chair.back", lambda: _screwed_wood(), 1.0)
    add("steel.tray", lambda: _tray(), 1.0)
    add("steel.capped", lambda: _capped_steel(), 1.0)
    add("ground.sand", lambda: _sand(), 0.25)
    add("asphalt", lambda: _mottled("asphalt", (92, 91, 90), 0.3, 0.92, 2.4, 81, first=40), 0.5)
    add("curtain", lambda: _mottled("curtain", (229, 219, 194), 0.03, 0.95, 0.2, 83, first=60), 1.0, both=True)
    add("alu", lambda: _mottled("alu", (196, 197, 196), 0.05, 0.4, 0.25, 101, 128, metal=0.6, first=12), 2.0)
    add("steel", lambda: _mottled("steel", (158, 162, 164), 0.06, 0.3, 0.25, 103, 128, metal=0.55, first=12), 2.0)
    add("steel.white", lambda: _mottled("steel.white", (226, 226, 219), 0.03, 0.45, 0.2, 105, 128, first=12), 2.0)
    add("paint.door", lambda: _mottled("paint.door", (206, 198, 174), 0.04, 0.5, 0.25, 107, 128, first=12), 2.0)
    add("paint.green", lambda: _mottled("paint.green", (84, 120, 107), 0.05, 0.5, 0.25, 109, 128, first=12), 2.0)
    add("rubber", lambda: _mottled("rubber", (77, 72, 67), 0.1, 0.85, 0.5, 111, 128, first=12), 2.0)
    add("chalkboard", lambda: _mottled("chalkboard", (58, 98, 80), 0.10, 0.72, 0.2, 85), 0.35)
    add("felt", lambda: _mottled("felt", (104, 128, 98), 0.12, 0.96, 0.8, 87, first=60), 1.0)
    add("paper", lambda: _mottled("paper", (237, 235, 225), 0.02, 0.9, 0.15, 113, 128, first=12), 2.0)
    add("red", lambda: _mottled("red", (176, 38, 32), 0.05, 0.5, 0.2, 115, 128, first=12), 2.0)
    add("black", lambda: _mottled("black", (44, 44, 47), 0.1, 0.5, 0.3, 117, 128, first=12), 2.0)
    add("glass", lambda: _plain("glass", (0.78, 0.88, 0.88), 0.05, alpha=0.11))
    add("glass.sky", lambda: _plain("glass.sky", (0.60, 0.70, 0.78), 0.05, alpha=0.4))
    add("water", lambda: _mottled("water", (150, 170, 172), 0.05, 0.04, 0.05, 177, 64, first=2), 1.0)
    add("grip", lambda: _mottled("grip", (104, 102, 96), 0.12, 0.8, 0.5, 179, 128, first=12), 2.0)
    add("glass.frost", lambda: _plain("glass.frost", (0.88, 0.92, 0.91), 0.55, alpha=0.62))
    add("tube.off", lambda: _plain("tube.off", (0.86, 0.87, 0.86), 0.3))
    add("tube.on", lambda: _plain("tube.on", (1.0, 0.98, 0.93), 0.3, emission=9.0))
    add("cloth.navy", lambda: _mottled("cloth.navy", (54, 66, 98), 0.12, 0.82, 0.8, 121, 256, first=48), 1.5)
    add("cloth.red", lambda: _mottled("cloth.red", (142, 52, 48), 0.12, 0.85, 0.8, 123, 256, first=48), 1.5)
    add("cloth.grey", lambda: _mottled("cloth.grey", (118, 122, 126), 0.12, 0.88, 0.8, 125, 256, first=48), 1.5)
    add("bin.blue", lambda: _mottled("bin.blue", (62, 104, 150), 0.04, 0.5, 0.2, 127, 128, first=12), 2.0)
    # Toilets
    add("tile.wall", lambda: _tiles("tile.wall", (232, 233, 228), 5, (196, 197, 192), 0.05, 0.12), 2.0)
    add("tile.floor", lambda: _tiles("tile.floor", (142, 154, 160), 8, (124, 133, 137), 0.10, 0.30), 1.25)
    add("ceramic", lambda: _mottled("ceramic", (234, 235, 231), 0.02, 0.22, 0.03, 145, 128, first=4), 1.0)
    # Inside a bowl, where less light arrives than the engine believes.
    add("ceramic.in", lambda: _mottled("ceramic.in", (208, 210, 207), 0.02, 0.22, 0.03, 181, 64, first=4), 1.0)
    add("ceramic.deep", lambda: _mottled("ceramic.deep", (172, 176, 174), 0.03, 0.22, 0.03, 183, 64, first=4), 1.0)
    add("seat", lambda: _mottled("seat", (230, 227, 217), 0.02, 0.32, 0.05, 167, 64, first=4))
    add("mirror", lambda: _mottled("mirror", (219, 227, 224), 0.01, 0.02, 0.0, 169, 64, metal=1, first=2))
    add("panel.men", lambda: _mottled("panel.men", (168, 188, 199), 0.03, 0.35, 0.15, 147, 128, first=8), 1.0)
    add("panel.women", lambda: _mottled("panel.women", (222, 196, 186), 0.03, 0.35, 0.15, 149, 128, first=8), 1.0)
    add("sign.men", lambda: _mottled("sign.men", (33, 76, 148), 0.03, 0.5, 0.05, 171, 64, first=4))
    add("sign.women", lambda: _mottled("sign.women", (194, 56, 69), 0.03, 0.5, 0.05, 173, 64, first=4))
    add("stone", lambda: _mottled("stone", (150, 153, 152), 0.16, 0.3, 0.1, 157, 256, first=48), 1.0)
    add("lemon", lambda: _mottled("lemon", (237, 204, 56), 0.05, 0.55, 0.2, 175, 64, first=4))
    # The administration building
    add("steel.desk", lambda: _mottled("steel.desk", (178, 182, 176), 0.04, 0.5, 0.2, 185, 128, first=12), 2.0)
    add("brass", lambda: _mottled("brass", (190, 152, 84), 0.08, 0.28, 0.1, 187, 64, metal=0.85, first=4))
    add("leather", lambda: _mottled("leather", (66, 43, 33), 0.16, 0.42, 0.5, 189, 256, first=40), 1.5)
    add("leather.green", lambda: _mottled("leather.green", (78, 108, 92), 0.08, 0.45, 0.4, 191, 128, first=24), 1.5)
    add("carpet", lambda: _mottled("carpet", (100, 72, 69), 0.16, 0.97, 0.9, 193, 512, first=80), 0.8)
    add("carpet.grey", lambda: _mottled("carpet.grey", (112, 116, 122), 0.16, 0.97, 0.9, 229, 512, first=80), 0.8)
    add("worktop", lambda: _mottled("worktop", (52, 55, 58), 0.08, 0.34, 0.15, 231, 128, first=24), 1.0)
    add("panel.holes", _perforated, 1 / 0.9)
    add("panel.cloth", lambda: _mottled("panel.cloth", (150, 138, 122), 0.1, 0.95, 0.8, 239, 256, first=60), 1.5)
    add("bone", lambda: _mottled("bone", (222, 210, 182), 0.06, 0.6, 0.2, 243, 64, first=6))
    add("lacquer", lambda: _mottled("lacquer", (20, 20, 22), 0.02, 0.09, 0.02, 233, 64, first=4))
    add("curtain.grey", lambda: _mottled("curtain.grey", (112, 116, 122), 0.08, 0.95, 0.4, 261, 128, first=24), 1.0, both=True)
    add("curtain.black", lambda: _mottled("curtain.black", (46, 46, 52), 0.08, 0.95, 0.4, 235, 128, first=24), 1.0, both=True)
    add("curtain.wine", lambda: _mottled("curtain.wine", (112, 44, 52), 0.08, 0.9, 0.4, 237, 128, first=24), 1.0, both=True)
    add("cloth.white", lambda: _mottled("cloth.white", (232, 233, 230), 0.03, 0.9, 0.5, 195, 128, first=16), 1.5)
    add("quilt.blue", lambda: _mottled("quilt.blue", (146, 172, 196), 0.07, 0.92, 0.6, 197, 128, first=16), 1.5, both=True)
    add("quilt.pink", lambda: _mottled("quilt.pink", (220, 184, 186), 0.06, 0.92, 0.6, 199, 128, first=16), 1.5)
    add("curtain.pale", lambda: _mottled("curtain.pale", (212, 226, 216), 0.03, 0.95, 0.2, 203, 128, first=24), 1.0, both=True)
    add("curtain.gold", lambda: _mottled("curtain.gold", (158, 130, 84), 0.08, 0.85, 0.4, 205, 256, first=40), 1.0, both=True)
    add("flag", lambda: _mottled("flag", (38, 78, 116), 0.05, 0.75, 0.2, 207, 128, first=16), 1.0, both=True)
    add("leaf", lambda: _mottled("leaf", (62, 98, 52), 0.25, 0.5, 0.2, 209, 64, first=6), 1.0, both=True)
    add("wood.red", lambda: _figured_wood("wood.red", (112, 68, 49), 0.36, 0.16, 213, 512, rings=4), 1.6)
    add("tile.porch", lambda: _tiles("tile.porch", (150, 137, 125), 7, (134, 125, 115), 0.12, 0.55), 0.95)
    add("tile.sage", lambda: _tiles("tile.sage", (150, 178, 160), 5, (186, 194, 186), 0.07, 0.14), 2.0)
    # The swimming pool
    add("deck", lambda: _mottled("deck", (156, 166, 158), 0.12, 0.86, 0.9, 263, 512, first=90), 0.7)
    add("tile.rim", lambda: _tiles("tile.rim", (214, 224, 224), 8, (176, 186, 186), 0.06, 0.4), 1.25)
    add("tile.deck", lambda: _tiles("tile.deck", (150, 176, 184), 10, (176, 188, 190), 0.12, 0.45), 1.0)
    add("tile.pool", lambda: _tiles("tile.pool", (148, 186, 200), 5, (196, 206, 208), 0.08, 0.16), 2.0)
    add("grate", lambda: _slots("grate", (206, 208, 202), (40, 44, 46)), 10.0)
    add("screen", lambda: _mottled("screen", (206, 214, 206), 0.03, 0.55, 0.15, 265, 128, first=12), 1.0)
    add("paint.grey", lambda: _mottled("paint.grey", (138, 146, 142), 0.05, 0.55, 0.25, 267, 128, first=12), 1.0)
    add("tank.blue", lambda: _mottled("tank.blue", (128, 166, 184), 0.05, 0.42, 0.25, 269, 256, first=10), 1.0)
    add("tank.yellow", lambda: _mottled("tank.yellow", (226, 200, 116), 0.05, 0.5, 0.2, 271, 128, first=8), 1.0)
    add("pipe.blue", lambda: _mottled("pipe.blue", (58, 104, 142), 0.05, 0.42, 0.2, 273, 128, first=12), 2.0)
    add("foam.green", lambda: _mottled("foam.green", (92, 160, 116), 0.05, 0.75, 0.3, 275, 128, first=16), 2.0)
    add("float.cloth", lambda: _mottled("float.cloth", (64, 132, 178), 0.05, 0.85, 0.3, 277, 128, first=16), 1.0)
    add("float.red", lambda: _beads("float.red", (214, 66, 52), (236, 234, 226)), 2.0)
    add("float.blue", lambda: _beads("float.blue", (48, 112, 178), (236, 234, 226)), 2.0)
    # Outside
    add("hedge", lambda: _mottled("hedge", (62, 84, 44), 0.95, 0.92, 4.0, 221, 256, first=24), 1.0)
    add("twigs", lambda: _twigs("twigs", (66, 90, 46)))
    # Trees in the middle of October. What casts the shadow of leaves is not seen itself.
    add("shade", lambda: _plain("shade", (0.2, 0.22, 0.12), 1.0, double=True))
    add("leaves.cherry", lambda: _leaves("leaves.cherry", "long", ((7, (84, 98, 50)), (3.2, (112, 110, 54)), (1.5, (146, 110, 54)), (0.7, (140, 78, 50))), 0.095, 0.048, 130, 451))
    add("leaves.oak", lambda: _leaves("leaves.oak", "long", ((6, (58, 82, 42)), (3, (76, 98, 48)), (1, (104, 118, 62))), 0.095, 0.036, 160, 453))
    add("leaves.ginkgo", lambda: _leaves("leaves.ginkgo", "fan", ((4, (150, 158, 58)), (4, (196, 178, 58)), (2, (112, 134, 54))), 0.07, 0.07, 150, 455))
    add("leaves.fallen", lambda: _leaves("leaves.fallen", "long", ((3, (178, 122, 56)), (3, (168, 88, 50)), (2, (198, 156, 78)), (1, (128, 118, 60))), 0.12, 0.06, 34, 457, fallen=True))
    add("lawn", lambda: _mottled("lawn", (104, 116, 66), 0.4, 0.95, 2.0, 223, 512, first=64), 0.4)
    add("bark", lambda: _mottled("bark", (92, 78, 64), 0.4, 0.92, 2.0, 225, 128, first=12), 1.0)
    add("rock", lambda: _mottled("rock", (132, 130, 124), 0.35, 0.85, 1.6, 227, 256, first=8), 0.6)
    add("stain", lambda: _stain())
    add("wire", lambda: _wire("wire", 32, 0.9), 1 / 0.07)
    add("tank", lambda: _mottled("tank", (214, 210, 194), 0.06, 0.55, 0.3, 159, 256), 0.5)
    add("roof.coat", lambda: _mottled("roof.coat", (128, 141, 134), 0.14, 0.8, 0.7, 161), 0.4)
    add("cardboard", lambda: _mottled("cardboard", (186, 150, 108), 0.07, 0.85, 0.4, 163, 256, first=24), 1.0)
    add("globe", lambda: _mottled("globe", (92, 136, 164), 0.5, 0.35, 0.1, 165, 128, first=3), 1.0)
    textures = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures")
    # Beyond the wall around the plot, too far away for a relief.
    add("far", lambda: _cut_out("far", os.path.join(textures, "far.png"), 0.95))
    add("far.field", lambda: _plain("far.field", (0.45, 0.47, 0.36), 1.0))
    add("far.hill", lambda: _mottled("far.hill", (74, 98, 78), 0.42, 1.0, 0, 131, 256, first=14))
    add("far.hill.b", lambda: _mottled("far.hill.b", (92, 112, 106), 0.2, 1.0, 0, 133, 256, first=14))
    add("prints", lambda: picture("prints", load(os.path.join(textures, "prints.png")), 0.82))
    add("office", lambda: picture("office", load(os.path.join(textures, "office.png")), 0.7))
    add("special", lambda: picture("special", load(os.path.join(textures, "special.png")), 0.7))
    add("board", lambda: picture("board", load(os.path.join(textures, "board.png")), 0.7))
    return SURFACES
