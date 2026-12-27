"""Sizes, the list of modules, and what several files of the kit build with."""
import math

import surfaces
from shapes import Module, lettering

BAY = 4.5
STOREY = 3.6
DEPTH = 7.5  # classroom side
BACK = 10.0  # inner face of the corridor's outer wall
# An older engine took the sun's shadow off whatever was within 0.34 m behind its cause (E-24, mended),
# and a low sun shone through the foot of thinner walls.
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
    """On a wall whose face looks east at `x`; the game puts its hands on."""
    m.rod((x, y, z), "x", 0.05, r, "steel.white", 20, caps=False)
    m.dial("clock", (x + 0.0525, y, z), r * 0.9, 20)
    # Only the edge of its front: the light of lamps on the rest would be that behind the dial.
    turns = [(math.cos(math.tau * i / 20), math.sin(math.tau * i / 20)) for i in range(21)]
    for (a, b), (c, d) in zip(turns, turns[1:]):
        ring = [(a * r, b * r), (c * r, d * r), (c * r * 0.88, d * r * 0.88), (a * r * 0.88, b * r * 0.88)]
        m._face("steel.white", [(x + 0.05, y + p, z + q) for p, q in ring], ring)
    m.clocks.append(((x + 0.0525, y, z), (1, 0, 0), "clock"))


def hand(name, long, thick, lift):
    """Of a clock that looks south, at twelve o'clock; it turns about its origin."""
    m = Module(name)
    w, tail = thick / 2, long * 0.18
    corners = [(-w, -tail), (w, -tail), (w * 0.6, long), (-w * 0.6, long)]
    m._face("black", [(x, -lift, z) for x, z in corners], corners)
    return m


for _name, _long, _thick, _lift in (
    ("clock.hour", 0.075, 0.009, 0.0025), ("clock.minute", 0.115, 0.006, 0.005),
    ("roof.clock.hour", 0.3, 0.042, 0.0045), ("roof.clock.minute", 0.46, 0.028, 0.0085),
):
    MODULES[_name] = lambda a=(_name, _long, _thick, _lift): hand(*a)


def blackboard(m, w, used):
    """On the west wall, whose face is at x = `w`, with a speaker and a clock above it. `used`:
    with the last lesson on it."""
    y0, y1, z0, z1 = 1.75, 5.65, 0.92, 2.12
    x = w + 0.03
    if used:
        m._face("board", [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    else:
        m.box(w, y0, z0, x, y1, z1, "chalkboard", "west")
    for a in ((y0 - 0.05, z0 - 0.05, y1 + 0.05, z0), (y0 - 0.05, z1, y1 + 0.05, z1 + 0.05)):
        m.box(w, a[0], a[1], w + 0.05, a[2], a[3], "wood", "west")
    for y in (y0 - 0.05, y1):
        m.box(w, y, z0, w + 0.05, y + 0.05, z1, "wood", "west top bottom", turn=True)
    m.box(w, y0, z0 - 0.1, w + 0.12, y1, z0 - 0.085, "alu", "west")
    m.box(w + 0.112, y0, z0 - 0.085, w + 0.12, y1, z0 - 0.065, "alu")
    for i, y in enumerate((2.3, 2.42, 2.55, 5.1)):
        m.box(w + 0.06, y, z0 - 0.085, w + 0.072, y + 0.07, z0 - 0.073, "red" if i == 1 else "paper", "bottom")
    for y in (4.4, 2.75):
        m.slab(w + 0.025, y, z0 - 0.085, w + 0.1, y + 0.16, z0 - 0.045, "felt", 0.012, edge="cloth.navy")
    # speaker and clock
    m.slab(w - 0.05, 3.3, 2.38, w + 0.16, 3.75, 2.68, "wood.dark", 0.015)
    m.print("speaker", (w + 0.162, 3.525, 2.42), 0.37, "east", 0.22)
    wall_clock(m, w, 4.35, 2.52)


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


def battens(name, places, axis, z, lit):
    """Twin-tube fluorescent battens. The lit tubes are their own module, shown while on."""
    m = Module(name)
    # Always above everybody.
    m.eyes = ((-60.0, -60.0, -8.0), (60.0, 60.0, min(2.6, z - 0.1)))
    for x, y in places:
        half = (0.62, 0.11) if axis == "x" else (0.11, 0.62)
        if not lit:
            m.box(x - half[0], y - half[1], z - 0.05, x + half[0], y + half[1], z, "steel.white", "top")
        for side in (-0.055, 0.055):
            # The glow covers the dark tube on every side.
            half = 0.593 if lit else 0.59
            start = (x - half, y + side, z - 0.075) if axis == "x" else (x + side, y - half, z - 0.075)
            m.rod(start, axis, 2 * half, 0.0195 if lit else 0.016, "tube.on" if lit else "tube.off", 6)
    return m
