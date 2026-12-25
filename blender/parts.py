"""Sizes, the list of modules, and what several files of the kit build with."""
import math

import surfaces
from shapes import lettering

BAY = 4.5
STOREY = 3.6
DEPTH = 7.5  # classroom side
BACK = 10.0  # inner face of the corridor's outer wall
# The engine takes the sun's shadow off whatever is within 0.34 m behind its cause, so a low sun
# shines through the foot of thin walls. GAP: E-24
WALL = 0.18
END = 0.28  # the walls at both ends of the building, which the evening sun meets squarely
CEILING = 3.0
CORRIDOR_CEILING = 2.7
OPENING = 2.05  # height of door openings
INTO_FACADE = -0.1  # cross walls end inside the facade, or the sun shines through the corner

MODULES = {}


def module(name):
    def register(build):
        MODULES[name] = build
        return build

    return register


def window(m, x0, x1, z0, z1, y, panes, transom=None, glass="glass", frame="alu", depth=0.07, outside=None):
    """Sliding sashes: an outer frame, a stile between panes, one pane of glass. `outside`: the side,
    "south" or "north", from which the glass shows some of the sky. GAP: E-10"""
    t = 0.045
    a, b = y - depth / 2, y + depth / 2
    m.box(x0, a, z0, x1, b, z0 + t, frame)
    m.box(x0, a, z1 - t, x1, b, z1, frame)
    m.box(x0, a, z0 + t, x0 + t, b, z1 - t, frame, "top bottom", turn=True)
    m.box(x1 - t, a, z0 + t, x1, b, z1 - t, frame, "top bottom", turn=True)
    if transom:
        m.box(x0 + t, a, transom - t / 2, x1 - t, b, transom + t / 2, frame, "east west")
    for i in range(1, panes):
        x = x0 + (x1 - x0) * i / panes
        m.box(x - t / 2, a + 0.01, z0 + t, x + t / 2, b - 0.01, z1 - t, frame, "top bottom", turn=True)
    south, north = ("glass.sky" if outside == side else glass for side in ("south", "north"))
    m._face(south, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    m._face(north, [(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def outer_wall(m, x0, x1, z0, z1, outside, inside, inner="plaster", skip=""):
    """Painted concrete outside and plaster inside. `outside`/`inside` are the y of the faces."""
    skin = 0.02 if inside > outside else -0.02
    lo, hi = sorted((outside, inside - skin))
    m.box(x0, lo, z0, x1, hi, z1, "concrete", skip)
    lo, hi = sorted((inside - skin, inside))
    m.box(x0, lo, z0, x1, hi, z1, inner, skip)
    lo, hi = sorted((outside, inside))
    m.solid(x0, lo, z0, x1, hi, z1)


def shell_walls(m, width, tiled=None):
    """Half of the walls to the rooms on both sides; `tiled` (key, height) covers their lower part."""
    for x0, x1, inner in ((0, 0.08, 1), (width - 0.08, width, -1)):
        m.box(x0, INTO_FACADE, 0, x1, DEPTH - 0.08, STOREY, "plaster", "top bottom", solid=True)
        if tiled:
            a, b = (x1, x1 + 0.012) if inner > 0 else (x0 - 0.012, x0)
            m.box(a, 0.012, 0, b, DEPTH - 0.08, tiled[1], tiled[0], "bottom")


def ellipse(cx, cy, rx, ry, sides, square=2.0):
    """Points around it; `square` above 2 makes it fuller towards the corners."""
    out = []
    for i in range(sides):
        c, s = math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)
        out.append((cx + rx * math.copysign(abs(c) ** (2 / square), c), cy + ry * math.copysign(abs(s) ** (2 / square), s)))
    return out


def loft(m, rings, key, sides=14, square=2.3, cap=None, within=()):
    """A round body through (cx, cy, rx, ry, z) rings, from its foot up its outside, over the rim and
    down its inside; lit as if smooth. `cap` closes the last ring; `within` are the surfaces of the
    last strips, for a hollow that the light does not reach."""
    p = [[(x, y, r[4]) for x, y in ellipse(*r[:4], sides, square)] for r in rings]
    n = len(p)

    def normal(k, i):
        a, b = p[k][(i + 1) % sides], p[k][i - 1]
        c, d = p[min(k + 1, n - 1)][i], p[max(k - 1, 0)][i]
        t, u = [a[j] - b[j] for j in range(3)], [c[j] - d[j] for j in range(3)]
        v = (t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0])
        r = math.sqrt(sum(q * q for q in v)) or 1.0
        return tuple(q / r for q in v)

    keys = [key] * (n - 1 - len(within)) + list(within)
    for k in range(n - 1):
        for i in range(sides):
            j = (i + 1) % sides
            corners = [(k, i), (k, j), (k + 1, j), (k + 1, i)]
            uvs = [(i / sides, k / n), ((i + 1) / sides, k / n), ((i + 1) / sides, (k + 1) / n), (i / sides, (k + 1) / n)]
            m._face(keys[k], [p[a][b] for a, b in corners], uvs, [normal(*c) for c in corners])
    if cap:
        m._face(cap, p[-1], [(x, y) for x, y, _ in p[-1]])


def wall_clock(m, x, y, z, r=0.17):
    """On a wall whose face looks east at `x`; it is half past four."""
    m.rod((x, y, z), "x", 0.05, r, "steel.white", 20)
    m.dial("clock", (x + 0.0525, y, z), r * 0.9, 20)
    for degrees, long, thick in ((135, 0.075, 0.007), (180, 0.115, 0.005)):
        a = math.radians(degrees)
        m.prism_x(x + 0.055, (y, z), (y + long * math.sin(a), z + long * math.cos(a)), thick, "black")


def letters(text, width, height, size, ink=(0.08, 0.08, 0.09), plate=(0.91, 0.91, 0.88), rough=0.45, name=None):
    """The name of a surface with these letters on it, 0 to 1 over a plate of that size. With a
    `name` of its own, `text` may be several lines."""
    face = "letters." + (name or text)
    if face not in surfaces.SURFACES:
        picture = surfaces.picture(face, lettering(text, width, height, size, 256 if name else 128, ink, plate, bool(name)), rough)
        surfaces.SURFACES[face] = surfaces.Surface(picture, 1.0)
    return face


def upright(m, key, points, facing, uvs=None):
    """A flat outline of (x, z) points at a wall that looks "south" or "north"; `facing` is (that, y)."""
    side, y = facing
    corners = [(x, y, z) for x, z in points]
    uvs = uvs or points
    turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, [*points[1:], points[0]]))
    if (turn > 0) != (side == "south"):
        corners, uvs = corners[::-1], uvs[::-1]
    m._face(key, corners, uvs)


def plate(m, key, x0, z0, x1, z1, facing):
    """A picture upright on a wall."""
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    if facing[0] == "north":
        uvs = [(1, 0), (0, 0), (0, 1), (1, 1)]
    upright(m, key, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], facing, uvs)
