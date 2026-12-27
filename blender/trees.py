"""Trees for the school grounds, about 600 triangles each. A trunk and boughs; around their ends leaves
on cards, of which both sides are made: the engine would turn the light round on the back of one. What
is cut out casts no shadow (docs/ENGINE-GAPS.md E-09); small pieces among the cards do that for them,
which site/shaders/tree.wgsl keeps out of sight. It also lets the sun through the leaves and moves
them, and knows the three apart by the first coordinate of the picture. A tree stands at the origin,
on z = 0."""
import math
import random

from mathutils import Vector

from parts import module
from shapes import Module

WOOD, SHADE = 20.0, -20.0
CELLS = ((0.0, 0.0), (0.5, 0.0), (0.0, 0.5), (0.5, 0.5))  # of a picture of leaves; the last is dark


def _any(pick):
    a, z = pick.uniform(0, math.tau), pick.uniform(-1, 1)
    r = math.sqrt(1 - z * z)
    return Vector((r * math.cos(a), r * math.sin(a), z))


def limb(m, points, sides, key="bark"):
    """A round piece of wood through (point, radius) pairs, lit as if smooth."""
    rings, run = [], 0.0
    for i, (p, r) in enumerate(points):
        along = (points[min(i + 1, len(points) - 1)][0] - points[max(i - 1, 0)][0]).normalized()
        u = along.cross(Vector((0.31, 0.95, 0.05))).normalized()
        w = along.cross(u)
        run += (p - points[i - 1][0]).length if i else 0
        ring = [u * math.cos(math.tau * k / sides) + w * math.sin(math.tau * k / sides) for k in range(sides)]
        rings.append(([tuple(p + q * r) for q in ring], [tuple(q) for q in ring], run))
    wide = max(1, round(math.tau * points[0][1] / 0.5)) / sides
    for (pa, na, va), (pb, nb, vb) in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            m._face(key, [pa[k], pa[j], pb[j], pb[k]], [(WOOD + u, v) for u, v in ((k * wide, va), ((k + 1) * wide, va), ((k + 1) * wide, vb), (k * wide, vb))], [na[k], na[j], nb[j], nb[k]])


def card(m, key, at, up, side, size, normals, cell):
    """Leaves on both sides of a square whose lower middle is `at`."""
    a, b = CELLS[cell]
    e = 0.004
    uv = [(a + e, b + e), (a + 0.5 - e, b + e), (a + 0.5 - e, b + 0.5 - e), (a + e, b + 0.5 - e)]
    corners = [at + side * (s * size / 2) + up * (t * size) for s, t in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
    normal = [tuple(normals(c)) for c in corners]
    corners = [tuple(c) for c in corners]
    m._face(key, corners, uv, normal)
    m._face(key, corners[::-1], uv[::-1], normal[::-1])


def tree(name, seed, leaves, low, high, wide, shape, fork, girth, boughs, cards, size, droop=0.0, clear=0.42, lumps=0.16, shades=4):
    """`low`, `high`: where the leaves begin and end, `wide`: the largest radius, `shape`: how much of
    it at a height from 0 to 1, `fork`: where the trunk ends, `clear`: how much of the inside is
    empty, `droop`: how far the outer leaves hang."""
    m = Module(name)
    pick = random.Random(seed)
    waves = [(pick.uniform(0, math.tau), n) for n in (2, 3, 5)]

    def reach(a, t):
        """The radius of the crown in one direction at a height from 0 to 1."""
        lump = sum(math.sin(n * a + p + 2.2 * t * n) / n for p, n in waves)
        return wide * shape(t) * (1 + lumps * 1.6 * lump)

    middle = Vector((0, 0, low + (high - low) * 0.42))

    def normal(p):
        out = p - middle
        out.z *= wide * 2 / (high - low)
        return (out.normalized() + Vector((0, 0, 0.35))).normalized()

    # the trunk, a little crooked; it goes on inside the crown when it does not fork
    lean = Vector((pick.uniform(-0.05, 0.05), pick.uniform(-0.05, 0.05), 0))
    foot = [(Vector((0, 0, -0.12)), girth * 1.5), (Vector((0, 0, 0.18)), girth * 1.08), (lean * fork * 0.6 + Vector((0, 0, fork * 0.55)), girth * 0.9)]
    end = lean * fork + Vector((0, 0, fork))
    top = Vector((lean.x * high, lean.y * high, low + (high - low) * 0.8))
    limb(m, [*foot, (end, girth * 0.8)] + ([(top, girth * 0.2)] if shape(1) < 0.2 else []), 7)
    for i in range(boughs):
        a = math.tau * (i + pick.uniform(0.2, 0.8)) / boughs
        t = pick.uniform(0.3, 0.75) if shape(1) >= 0.2 else (i + 0.5) / boughs * 0.7
        begin = end if shape(1) >= 0.2 else end.lerp(top, t * 0.9)
        far = Vector((math.cos(a), math.sin(a), 0)) * reach(a, t) * 0.74 + Vector((0, 0, low + (high - low) * t))
        half = begin.lerp(far, 0.5) + Vector((0, 0, 0.12 * (far - begin).length))
        thick = girth * (0.42 if shape(1) >= 0.2 else 0.25)
        limb(m, [(begin, thick), (half, thick * 0.66), (far, thick * 0.25)], 5)
        for k in (-1, 1):
            b = a + k * pick.uniform(0.35, 0.6)
            t2 = min(0.92, t + pick.uniform(0.05, 0.3))
            tip = Vector((math.cos(b), math.sin(b), 0)) * reach(b, t2) * 0.8 + Vector((0, 0, low + (high - low) * t2))
            limb(m, [(half, thick * 0.5), (tip, thick * 0.12)], 3)

    # Places for the leaves: each new one is that of a few which is the farthest from the others.
    places = []
    for i in range(cards):
        best = None
        for _ in range(14):
            t = pick.random()
            a, r = pick.uniform(0, math.tau), math.sqrt(pick.uniform(clear**2, 1))
            p = Vector((math.cos(a), math.sin(a), 0)) * reach(a, t) * r * 0.86 + Vector((0, 0, low + (high - low) * (0.06 + 0.86 * t)))
            near = min(((p - q).length for q, _ in places), default=9.0)
            # Nobody misses leaves where the crown is narrow.
            if best is None or near * (0.4 + shape(t)) > best[0]:
                best = (near * (0.4 + shape(t)), p, r)
        places.append((best[1], best[2]))
    for i, (p, r) in enumerate(places):
        out = normal(p)
        up = (out * 0.8 + _any(pick) * 0.75 + Vector((0, 0, 0.25 - droop * r))).normalized()
        side = up.cross(_any(pick)).normalized()
        s = size * pick.uniform(0.82, 1.2)
        card(m, leaves, p - up * s * 0.45, up, side, s, normal, 3 if r < 0.6 else i % 3)
        # what keeps the sun off
        for _ in range(shades):
            q, u = p + _any(pick) * s * pick.uniform(0.1, 0.5), _any(pick)
            v = u.cross(_any(pick)).normalized()
            k = s * pick.uniform(0.1, 0.19)
            m._face("shade", [tuple(q + (u * math.cos(b) + v * math.sin(b)) * k * pick.uniform(0.7, 1.4)) for b in (0.2, 2.3, 4.4)], [(SHADE, 0), (SHADE, 1), (SHADE - 1, 1)])
    g = girth * 0.95
    m.solid(-g, -g, -0.1, g, g, 2.4)
    return m


def _vase(t):
    return math.sin(math.pi * min(1.0, 0.16 + 0.72 * t)) ** 0.8


def _egg(t):
    return math.sin(math.pi * (0.1 + 0.82 * t**0.85)) ** 0.7


def _cone(t):
    return min(1.0, 3.2 * t + 0.35) * (1 - t) ** 0.75 + 0.04


for _n in range(3):
    # cherry trees, some of their leaves already red; one can walk below them
    MODULE = f"tree.cherry.{_n + 1}"
    module(MODULE)(lambda n=MODULE, i=_n: tree(n, 401 + i, "leaves.cherry", 2.15, 6.3 + 0.4 * i, 3.3 + 0.15 * i, _vase, 1.75, 0.17, 5, 70, 1.5, droop=0.35))
for _n in range(2):
    # evergreen oaks along the walls
    MODULE = f"tree.oak.{_n + 1}"
    module(MODULE)(lambda n=MODULE, i=_n: tree(n, 421 + i, "leaves.oak", 1.5, 6.6 + 0.9 * i, 2.0 + 0.2 * i, _egg, 2.0, 0.13, 4, 58, 1.35, clear=0.55, shades=2))
module("tree.ginkgo")(lambda: tree("tree.ginkgo", 441, "leaves.ginkgo", 2.0, 10.6, 2.5, _cone, 2.0, 0.19, 7, 78, 1.35, clear=0.5))
