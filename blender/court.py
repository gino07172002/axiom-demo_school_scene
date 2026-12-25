"""The court between the two buildings: beds with clipped shrubs, junipers and two camphor trees,
benches, a stone with the motto, flowers at the entrance. Lies on site.ground."""
import math
import random

from parts import letters, module, plate
from shapes import Module

GROUND = -0.16
BEDS = ((-4.2, 16.2, 7.6, 26.2), (15.0, 16.2, 33.0, 26.2), (36.0, 16.2, 61.0, 26.2))
SOIL = GROUND + 0.1


def _unit(v):
    long = math.hypot(*v) or 1.0
    return tuple(q / long for q in v)


def crown(m, x, y, rings, pick, sides=10, lump=0.14, key="hedge", twigs=0, long=0.5):
    """Leaves as a closed body through (radius, z) rings, uneven as clipped shrubs are. The last ring
    is a point; no ring may be hollow. `twigs`: how many cut-out sprays, `long` metres each, stand
    out of it and break its outline."""
    phase = pick.uniform(0, math.tau)
    points = []
    for r, z in rings:
        points.append([])
        for i in range(sides):
            a, k = phase + math.tau * i / sides, 1 + pick.uniform(-lump, lump)
            points[-1].append((x + r * k * math.cos(a), y + r * k * math.sin(a), z + (r * lump * pick.uniform(-0.5, 0.5) if r else 0)))
    low, high = rings[0][1], rings[-1][1]
    wide = max(r for r, _ in rings)

    def normal(p):
        up = ((p[2] - low) / (high - low) - 0.35) * wide
        far = math.hypot(p[0] - x, p[1] - y, up) or 1.0
        return ((p[0] - x) / far, (p[1] - y) / far, up / far)

    for k in range(len(rings) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            corners, turn = [points[k][i], points[k][j], points[k + 1][j], points[k + 1][i]], [i, i + 1, i + 1, i]
            if rings[k + 1][0] == 0:
                corners[2], turn = (x, y, high), [i, i + 1, i + 0.5]
                corners.pop()
            around = math.tau * wide / sides
            m._face(key, corners, [(t * around, p[2] * 1.2) for t, p in zip(turn, corners)], [normal(p) for p in corners])
    for _ in range(twigs):
        t, a = pick.uniform(0.3, len(rings) - 1.25), pick.uniform(0, math.tau)
        k = int(t)
        r, z = (rings[k][j] + (rings[k + 1][j] - rings[k][j]) * (t - k) for j in (0, 1))
        p = (x + r * math.cos(a), y + r * math.sin(a), z)
        n = normal(p)
        # one edge along the surface, the other out of it, both a little anyhow
        u = _unit([-math.sin(a) + pick.uniform(-0.6, 0.6), math.cos(a) + pick.uniform(-0.6, 0.6), pick.uniform(-0.9, 0.9)])
        v = _unit([q + pick.uniform(-0.8, 0.8) for q in n])
        at = lambda s, h: tuple(p[j] + long * (u[j] * s + v[j] * h) for j in range(3))
        m._face("twigs", [at(-0.5, -0.45), at(0.5, -0.45), at(0.5, 0.55), at(-0.5, 0.55)], [(0, 0), (1, 0), (1, 1), (0, 1)], [n] * 4)


def shrub(m, x, y, r, pick):
    """An azalea, clipped round."""
    h = r * pick.uniform(1.05, 1.3)
    crown(m, x, y, [(r * 0.8, SOIL), (r, SOIL + h * 0.35), (r * 0.78, SOIL + h * 0.78), (0, SOIL + h)], pick, 9, 0.07, twigs=12, long=0.3)
    m.solid(x - r * 0.7, y - r * 0.7, SOIL, x + r * 0.7, y + r * 0.7, SOIL + h * 0.8)


def juniper(m, x, y, high, pick):
    """The twisted columns that stand in front of so many schools."""
    m.tube((x, y, SOIL), (x, y, SOIL + 0.5), 0.08, "bark", sides=6)
    shape = ((0.4, 0.25), (0.72, 0.6), (0.8, 1.15), (0.74, 1.8), (0.66, 2.4), (0.5, 3.0), (0.3, 3.55), (0, 4.1))
    crown(m, x, y, [(r, SOIL + z * high / 4.1) for r, z in shape], pick, 10, 0.17, twigs=70, long=0.5)
    m.solid(x - 0.4, y - 0.4, SOIL, x + 0.4, y + 0.4, 3.0)


def camphor(m, x, y, pick):
    """A broad tree: a trunk, three boughs, a crown of several bodies."""
    top = (x + 0.1, y - 0.05, 2.7)
    m.tube((x, y, SOIL - 0.05), top, 0.19, "bark", sides=8)
    parts = [(0.0, 0.0, 5.3, 1.9), (1.5, 0.4, 4.3, 1.35), (-1.4, 0.7, 4.5, 1.4), (0.2, -1.5, 4.2, 1.35), (-0.3, 1.5, 4.8, 1.25)]
    for dx, dy, z, r in parts:
        m.tube(top, (x + dx * 0.8, y + dy * 0.8, z), 0.075, "bark", sides=5)
        crown(m, x + dx, y + dy, [(r * 0.45, z - r * 0.62), (r * 0.9, z - r * 0.35), (r, z + r * 0.05), (r * 0.78, z + r * 0.5), (r * 0.42, z + r * 0.78), (0, z + r * 0.92)], pick, 11, 0.13, twigs=46, long=0.95)
    m.solid(x - 0.2, y - 0.2, SOIL, x + 0.2, y + 0.2, 2.6)


def bench(m, x, y0, y1, way):
    """Slats on two concrete feet; whoever sits there looks towards `way` along x."""
    z = GROUND
    for y in (y0 + 0.25, y1 - 0.37):
        m.box(x - 0.2, y, z, x + 0.2, y + 0.12, z + 0.38, "cement", "bottom")
    for i in range(4):
        m.box(x - 0.22 + 0.115 * i, y0, z + 0.38, x - 0.125 + 0.115 * i, y1, z + 0.415, "wood", "", turn=True)
    for i in range(2):
        a, b = sorted((x - way * 0.25, x - way * 0.22))
        m.box(a, y0, z + 0.58 + 0.13 * i, b, y1, z + 0.67 + 0.13 * i, "wood", "", turn=True)
    for y in (y0 + 0.29, y1 - 0.33):
        a, b = sorted((x - way * 0.21, x - way * 0.27))
        m.box(a, y, z + 0.3, b, y + 0.04, z + 0.82, "steel", "bottom")
    m.solid(x - 0.27, y0, z, x + 0.25, y1, z + 0.45)


def flowers(m, x0, y, z, pick, colours):
    """A planter of plastic, 0.65 m long, that some class waters."""
    m.slab(x0, y - 0.12, z, x0 + 0.65, y + 0.12, z + 0.2, "wood.red", 0.02)
    m.box(x0 + 0.015, y - 0.105, z + 0.2, x0 + 0.635, y + 0.105, z + 0.203, "bark", "bottom north south east west")
    for i in range(5):
        x, yy = x0 + 0.08 + 0.12 * i, y + pick.uniform(-0.03, 0.03)
        crown(m, x, yy, [(0.07, z + 0.2), (0.095, z + 0.27), (0, z + 0.36)], pick, 6, 0.2, "leaf")
        for k in range(3):
            a, h = pick.uniform(0, math.tau), 0.32 + 0.02 * k + pick.uniform(0, 0.015)
            cx, cy = x + 0.05 * math.cos(a), yy + 0.05 * math.sin(a)
            m.rod((cx, cy, z + h), "z", 0.012, 0.024, pick.choice(colours), 6)
    m.solid(x0, y - 0.12, z, x0 + 0.65, y + 0.12, z + 0.3)


def stone(m, x, y):
    """The motto on a stone that a year of graduates left behind; read from the south."""
    m.slab(x - 1.0, y - 0.45, SOIL, x + 1.0, y + 0.45, SOIL + 0.22, "cement", 0.05)
    z = SOIL + 0.22
    outline = [(-0.82, 0), (0.8, 0), (0.86, 0.5), (0.7, 0.98), (0.2, 1.16), (-0.42, 1.1), (-0.78, 0.72)]
    front, back = y - 0.17, y + 0.17
    m._face("rock", [(x + a, front, z + b) for a, b in outline], outline)
    m._face("rock", [(x + a, back, z + b) for a, b in outline[::-1]], outline[::-1])
    for (a, b), (c, d) in zip(outline[1:], outline[2:] + outline[:1]):
        long = math.dist((a, b), (c, d))
        m._face("rock", [(x + a, back, z + b), (x + c, back, z + d), (x + c, front, z + d), (x + a, front, z + b)], [(0, 0), (long, 0), (long, 0.34), (0, 0.34)])
    m.box(x - 0.56, front - 0.012, z + 0.28, x + 0.56, front, z + 0.72, "black", "north")
    face = letters("自主創造", 1.12, 0.44, 0.24, (0.86, 0.85, 0.8), (0.1, 0.1, 0.11))
    plate(m, face, x - 0.56, z + 0.28, x + 0.56, z + 0.72, ("south", front - 0.0145))
    m.solid(x - 1.0, y - 0.45, SOIL, x + 1.0, y + 0.45, z + 1.1)


@module("site.court")
def site_court():
    m = Module("site.court")
    pick = random.Random(131)
    for x0, y0, x1, y1 in BEDS:
        m.box(x0 + 0.12, y0 + 0.12, SOIL - 0.05, x1 - 0.12, y1 - 0.12, SOIL, "lawn", "bottom north south east west")
        for a in ((x0, y0, x1, y0 + 0.12), (x0, y1 - 0.12, x1, y1), (x0, y0 + 0.12, x0 + 0.12, y1 - 0.12), (x1 - 0.12, y0 + 0.12, x1, y1 - 0.12)):
            m.box(*a[:2], GROUND, *a[2:], SOIL + 0.05, "cement", "bottom")
        m.solid(x0, y0, GROUND - 0.1, x1, y1, SOIL)
        # azaleas along the side to the entrance, with gaps; junipers at the corners
        for y in (y0 + 0.85, y1 - 0.85):
            x = x0 + 2.6
            while x < x1 - 2.4:
                if pick.random() < 0.72:
                    shrub(m, x, y + pick.uniform(-0.12, 0.12), pick.uniform(0.42, 0.62), pick)
                x += pick.uniform(1.15, 1.6)
        for x in (x0 + 1.15, x1 - 1.15):
            juniper(m, x, y1 - 1.2, pick.uniform(3.3, 3.9), pick)
    camphor(m, 24.2, 21.0, pick)
    camphor(m, 47.0, 21.3, pick)
    stone(m, 5.0, 22.6)
    for y in (17.2, 20.6):
        bench(m, 14.45, y, y + 1.8, -1)
    # flowers before the panes beside the doors of the entrance
    for bay in range(3):
        for x in (0.42, 3.42):
            flowers(m, 4.5 + 4.5 * bay + x, 31.45, 0.0, pick, (("red", "lemon"), ("lemon", "ceramic"), ("ceramic", "red"))[bay])
    return m
