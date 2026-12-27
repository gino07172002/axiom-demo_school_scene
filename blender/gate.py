"""The way in: the gate with its avenue of cherry trees, the shed for bicycles, and the street outside,
where nobody gets. z = 0 is the ground, but in site.street, which lies in the space of the campus."""
import math
import random

from annex import bench
from court import crown
from gym import level, named
from parts import letters, module, plate
from shapes import Module

AVENUE = (50.0, 12.0)
ROAD = (2.75, 9.25)
OPENING = (2.5, 9.5)  # of the wall around the plot
POSTS = ((9.0, 2.2), (22.8, 9.8), (36.6, 2.2), (47.6, 9.8))  # where the lamps of the avenue stand
BIKES = (22.0, 9.0)
ROWS = (1.7, 7.3)  # y of the two rows of bicycles


@module("avenue.shell")
def avenue_shell():
    m = Module("avenue.shell")
    w, d = AVENUE
    pick = random.Random(161)
    a, b = ROAD
    m.box(0, a, 0, w, b, 0.012, "asphalt", "bottom")
    for y0, y1, edge in ((0.0, a - 0.12, a - 0.12), (b + 0.12, d, b)):
        m.box(0.6, y0, 0, w - 0.06, y1, 0.035, "lawn", "bottom")
        m.box(0.6, edge, 0, w, edge + 0.12, 0.06, "cement", "bottom")
    # what the trees have dropped so far, most of it along the kerbs
    for i in range(120):
        x, side, size = pick.uniform(1.6, w - 1.6), pick.random(), pick.uniform(1.0, 1.6)
        y = pick.uniform(0.8, 2.0) if side < 0.32 else pick.uniform(10.0, 11.2) if side < 0.64 else pick.choice((a + 0.72, b - 0.72)) if side < 0.9 else pick.uniform(a + 1.5, b - 1.5)
        s = size / 2 if a < y < b else 0.7 * size / 2
        z = (0.0155 if a < y < b else 0.0385) + 0.0009 * (i % 11)
        u, v = pick.choice((0, 0.5)), pick.choice((0, 0.5))
        uv = [(u + p, v + q) for p, q in ((0.01, 0.01), (0.49, 0.01), (0.49, 0.49), (0.01, 0.49))]
        k = pick.randrange(4)
        m._face("leaves.fallen", [(x - s, y - s, z), (x + s, y - s, z), (x + s, y + s, z), (x - s, y + s, z)], uv[k:] + uv[:k])
    # drains
    for x in (12.0, 30.0, 45.0):
        m.box(x, a + 0.03, 0.012, x + 0.5, a + 0.33, 0.0138, "steel", "bottom")
    return m


@module("avenue.fit")
def avenue_fit():
    m = Module("avenue.fit")
    w, d = AVENUE
    low, high = OPENING
    # pillars, clad like the porch; the name of the school towards the street, and inside again
    for y0, y1 in ((low - 0.72, low), (high, high + 0.72)):
        m.box(-0.1, y0, 0, 0.62, y1, 2.35, "tile.porch", "bottom top")
        m.slab(-0.16, y0 - 0.06, 2.35, 0.68, y1 + 0.06, 2.47, "cement", 0.03)
        m.solid(-0.1, y0, 0, 0.62, y1, 3.0)
    wide, tall = 0.23, 1.78
    face = letters("県\n立\n青\n葉\n台\n高\n等\n学\n校", wide, tall, 0.185, (0.9, 0.86, 0.7), (0.09, 0.09, 0.1), 0.3, name="gate")
    y = high + 0.36
    m._face(face, [(-0.1025, y + wide / 2, 0.45), (-0.1025, y - wide / 2, 0.45), (-0.1025, y - wide / 2, 0.45 + tall), (-0.1025, y + wide / 2, 0.45 + tall)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    m._face(face, [(0.6225, y - wide / 2, 0.45), (0.6225, y + wide / 2, 0.45), (0.6225, y + wide / 2, 0.45 + tall), (0.6225, y - wide / 2, 0.45 + tall)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    # the gate on its rail, shut
    x, z = 0.74, 0.07
    m.box(0.66, low - 1.2, 0.012, 0.82, high + 0.1, 0.02, "steel", "bottom")
    for h, k in ((z, 0.09), (0.78, 0.05), (1.5, 0.07)):
        m.box(x - 0.03, low - 0.1, h, x + 0.03, high + 0.05, h + k, "paint.green", "")
    n = 54
    for i in range(n + 1):
        y = low - 0.07 + (high - low + 0.07) * i / n
        t = 0.03 if i % 18 == 0 else 0.011
        m.box(x - t, y - t, z + 0.09, x + t, y + t, 1.5, "paint.green", "top bottom", turn=True)
    for y in (low + 0.4, (low + high) / 2, high - 0.4):
        m.rod((x - 0.02, y, 0.05), "x", 0.04, 0.05, "steel", 10)
    m.box(x + 0.03, low + 2.6, 0.95, x + 0.045, low + 4.4, 1.35, "steel.white", "west")
    sign = letters("登下校時以外は閉門します", 1.8, 0.4, 0.125, (0.7, 0.12, 0.1))
    m._face(sign, [(x + 0.0475, low + 2.6, 0.95), (x + 0.0475, low + 4.4, 0.95), (x + 0.0475, low + 4.4, 1.35), (x + 0.0475, low + 2.6, 1.35)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.solid(x - 0.05, low - 0.1, 0, x + 0.05, high + 0.1, 3.0)
    # posts of the lamps; what shines is avenue.lamps
    for px, py in POSTS:
        m.rod((px, py, 0), "z", 0.35, 0.09, "paint.green", 10)
        m.tube((px, py, 0.35), (px, py, 3.95), 0.045, "paint.green", sides=8)
        m.solid(px - 0.09, py - 0.09, 0, px + 0.09, py + 0.09, 3.0)
    # benches under the trees, a board with a small roof, a map of the grounds
    for x0 in (15.6, 29.4):
        bench(m, x0, x0 + 1.8, 2.0)
        bench(m, x0 + 0.5, x0 + 2.3, d - 2.0)
    x0, x1, y = 40.6, 43.4, d - 1.95
    for x in (x0, x1 - 0.08):
        m.box(x, y - 0.04, 0, x + 0.08, y + 0.04, 2.3, "alu", "bottom top", turn=True)
    m.box(x0 + 0.08, y - 0.02, 0.85, x1 - 0.08, y + 0.02, 2.05, "steel.white", "")
    m.box(x0 + 0.12, y - 0.025, 0.89, x1 - 0.12, y - 0.02, 2.01, "felt", "north")
    m.box(x0 - 0.1, y - 0.35, 2.3, x1 + 0.1, y + 0.2, 2.36, "roof.coat", "")
    for i, (name, wide, tilt) in enumerate((("festival", 0.52, 0.8), ("club", 0.5, -0.6), ("page", 0.36, 0.4), ("festival", 0.42, -1.2))):
        m.print(name, (x0 + 0.5 + 0.6 * i, y - 0.028, 1.12 + 0.05 * (i % 2)), wide, "south", tilt=tilt)
    m.solid(x0, y - 0.06, 0, x1, y + 0.06, 2.1)
    # round azaleas between the trees
    pick = random.Random(163)
    for i in range(6):
        for y in (0.75, d - 0.75):
            x, r = 8.95 + 6.9 * i + pick.uniform(-0.3, 0.3), pick.uniform(0.42, 0.55)
            crown(m, x, y, [(r * 0.8, 0.03), (r, 0.03 + r * 0.42), (r * 0.78, 0.03 + r * 0.9), (0, 0.03 + r * 1.18)], pick, 8, 0.07, twigs=5, long=0.3)
    return m


def lanterns(name, lit):
    """A lamp on each post, with a hood."""
    m = Module(name)
    for x, y in POSTS:
        if lit:
            m.rod((x, y, 3.972), "z", 0.306, 0.123, "tube.on", 10)
        else:
            m.rod((x, y, 3.95), "z", 0.03, 0.16, "paint.green", 10)
            m.rod((x, y, 3.98), "z", 0.29, 0.12, "tube.off", 10, caps=False)
            m.cone((x, y, 4.27), 0.16, 0.24, "paint.green", 10)
            m._face("paint.green", [(x + 0.24 * math.cos(t), y - 0.24 * math.sin(t), 4.27) for t in (math.tau * i / 10 for i in range(10))], [(math.cos(t), math.sin(t)) for t in (math.tau * i / 10 for i in range(10))])
    return m


module("avenue.lamps")(lambda: lanterns("avenue.lamps", False))
module("avenue.lamps.lit")(lambda: lanterns("avenue.lamps.lit", True))


# --- bicycles -----------------------------------------------------------------------------------


def bicycle(m, x, y, way, key, lean):
    """A shopping bicycle as pupils ride them, 1.75 m long, its front wheel towards `way` along y."""
    at = lambda s, h, side=0.0: (x + side + lean * h, y + way * s, h)
    r = 0.33
    for s in (-0.54, 0.54):
        mid = at(s, r)
        for flip in (1, -1):
            c = [(mid[0] - lean * r, mid[1] - r, 0.0), (mid[0] - lean * r, mid[1] + r, 0.0), (mid[0] + lean * r, mid[1] + r, 2 * r), (mid[0] + lean * r, mid[1] - r, 2 * r)]
            m._face("wheel", c[::flip], [(0, 0), (1, 0), (1, 1), (0, 1)][::flip])
        # the tyre from above, below its mudguard
        ring = [(mid[1] + (r + 0.012) * math.cos(t), r + (r + 0.012) * math.sin(t)) for t in (math.pi * i / 6 for i in range(7))]
        for (p, q), (u, v) in zip(ring, ring[1:]):
            m._face("steel", [(x + lean * q + 0.024, p, q), (x + lean * v + 0.024, u, v), (x + lean * v - 0.024, u, v), (x + lean * q - 0.024, p, q)], [(0, 0), (0.1, 0), (0.1, 0.05), (0, 0.05)])
    pedal, seat, head, axle = at(-0.1, 0.28), at(-0.26, 0.8), at(0.36, 0.78), at(-0.54, r)
    for a, b, t in (
        (pedal, seat, 0.016), (pedal, at(0.4, 0.62), 0.022), (at(-0.17, 0.5), at(0.38, 0.74), 0.016), (axle, pedal, 0.011), (axle, at(-0.22, 0.68), 0.01),
        (at(0.54, r), head, 0.014), (head, at(0.3, 0.98), 0.013), (at(0.28, 0.99, -0.27), at(0.28, 0.99, 0.27), 0.011), (at(-0.1, 0.28, -0.13), at(-0.1, 0.28, 0.13), 0.02),
    ):
        m.tube(a, b, t, key, sides=3)
    for side in (-0.25, 0.25):
        m.tube(at(0.28, 0.99, side), at(0.08, 0.97, side * 1.06), 0.014, "black", sides=3)
    sx, sy, sz = seat
    m.box(sx - 0.085, sy - 0.12, sz, sx + 0.085, sy + 0.12, sz + 0.055, "black", "")
    # carrier and basket
    m.box(axle[0] - 0.06, min(sy, axle[1] - way * 0.14), 0.7, axle[0] + 0.06, max(sy, axle[1] - way * 0.14), 0.715, "steel", "")
    bx, by, _ = at(0.56, 0.9)
    for c, u in (
        ([(-0.17, -0.12), (0.17, -0.12)], 0.34), ([(0.17, -0.12), (0.17, 0.12)], 0.24), ([(0.17, 0.12), (-0.17, 0.12)], 0.34), ([(-0.17, 0.12), (-0.17, -0.12)], 0.24)):
        (p, q), (s, t) = c
        m._face("wire", [(bx + p * 0.85, by + q * 0.85, 0.72), (bx + s * 0.85, by + t * 0.85, 0.72), (bx + s, by + t, 0.97), (bx + p, by + q, 0.97)], [(0, 0), (u * 2, 0), (u * 2, 0.5), (0, 0.5)])
        m.tube((bx + p, by + q, 0.97), (bx + s, by + t, 0.97), 0.006, "steel", sides=3)
    m._face("wire", [(bx - 0.145, by - 0.1, 0.72), (bx + 0.145, by - 0.1, 0.72), (bx + 0.145, by + 0.1, 0.72), (bx - 0.145, by + 0.1, 0.72)], [(0, 0), (0.6, 0), (0.6, 0.4), (0, 0.4)])


def bicycles(name, seed):
    """Eight places in a rack, not all of them taken; front wheels to the south, at the wall of the
    shed. The origin is between the fourth and the fifth."""
    m = Module(name)
    pick = random.Random(seed)
    for i in range(8):
        x = -2.8 + 0.8 * i
        m.tube((x - 0.045, -0.85, 0.012), (x - 0.045, -0.85, 0.42), 0.01, "steel")
        m.tube((x + 0.045, -0.85, 0.012), (x + 0.045, -0.85, 0.42), 0.01, "steel")
        if pick.random() < 0.86:
            bicycle(m, x, pick.uniform(-0.12, 0.1), -1, pick.choice(("alu", "alu", "steel", "cloth.navy", "black", "red", "paint.green", "pipe.blue")), pick.choice((-1, 1)) * pick.uniform(0.02, 0.09))
    m.box(-3.2, -0.88, 0.4, 3.2, -0.82, 0.44, "steel", "")
    m.solid(-3.2, -0.95, 0, 3.2, 0.9, 1.1)
    return m


for _n in (1, 2):
    module(f"bikes.row.{_n}")(lambda n=_n: bicycles(f"bikes.row.{n}", 170 + n))


@module("bikes.shell")
def bikes_shell():
    """Two roofs on posts, their backs to the south and to the north."""
    m = Module("bikes.shell")
    w, d = BIKES
    m.box(0, 0, 0, w, d, 0.012, "asphalt", "bottom")
    for back, way in ((0.3, 1), (d - 0.3, -1)):
        front = back + way * 2.3
        n = 5
        for i in range(n + 1):
            x = 0.6 + (w - 1.2) * i / n
            m.box(x - 0.045, back - 0.045, 0.012, x + 0.045, back + 0.045, 2.3, "paint.green", "bottom top", turn=True, solid=True)
            m.tube((x, back, 1.5), (x, back + way * 1.2, 2.34), 0.025, "paint.green")
            m.tube((x, back - way * 0.1, 2.28), (x, front, 2.52), 0.04, "paint.green")
        for t, z in ((0.0, 2.31), (1.15, 2.43), (2.2, 2.54)):
            m.tube((0.3, back + way * t, z), (w - 0.3, back + way * t, z), 0.028, "paint.green")
        a, b = back - way * 0.3, front + way * 0.15
        c = [(0.2, a, 2.31), (w - 0.2, a, 2.31), (w - 0.2, b, 2.6), (0.2, b, 2.6)]
        uv = [(0, 0), (0, w), (2.8, w), (2.8, 0)]
        up = [(p, q, z + 0.025) for p, q, z in c]
        m._face("roof.steel", up[::way], uv[::way])
        m._face("roof.steel", c[::-way], uv[::-way])
        for (p, q), (r, s) in zip(zip(c, up), zip(c[1:] + c[:1], up[1:] + up[:1])):
            side = [p, r, s, q]
            m._face("steel.white", side[::way], [(0, 0), (1, 0), (1, 0.03), (0, 0.03)])
        # a rail against which the wind leans what falls over
        m.tube((0.6, back, 0.9), (w - 0.6, back, 0.9), 0.02, "paint.green")
        m.solid(0.6, back - 0.05, 0, w - 0.6, back + 0.05, 1.0)
    part = Module("sign")
    named(part, "駐輪場", "x", w - 0.55, 1, 1.45, 1.75, 0.24)
    m.adopt(part, lambda p: p, lambda n: n)
    m.box(w - 0.56, 1.0, 1.72, w - 0.548, 1.9, 1.75, "steel", "")
    for y in (1.02, 1.88):
        m.tube((w - 0.57, y, 0), (w - 0.57, y, 2.0), 0.02, "steel")
    return m


# --- the street ---------------------------------------------------------------------------------

STREET = (-70.4, -64.4)  # the carriageway
WEST = -62.0  # the wall around the plot


def pole(m, x, y, z=-0.3, lamp=0):
    """Of concrete, with a transformer; `lamp`: towards which side of x one hangs."""
    m.tube((x, y, z), (x, y, 9.6), 0.15, "cement", sides=8)
    for h, half in ((9.1, 0.95), (8.3, 0.8)):
        m.box(x - half, y - 0.05, h, x + half, y + 0.05, h + 0.09, "steel", "")
        for s in (-half + 0.08, -half * 0.3, half - 0.08):
            m.tube((x + s, y, h + 0.09), (x + s, y, h + 0.27), 0.045, "ceramic", sides=5)
    m.rod((x + 0.36, y, 6.4), "z", 0.85, 0.24, "steel.desk", 10)
    for h in (1.6, 1.95):
        m.box(x - 0.17, y - 0.17, h, x + 0.17, y + 0.17, h + 0.12, "lemon" if h < 1.8 else "black", "top bottom")
    if lamp:
        m.tube((x, y, 5.3), (x + lamp * 0.8, y, 5.55), 0.025, "steel")
        m.slab(min(x + lamp * 0.7, x + lamp * 1.3), y - 0.1, 5.52, max(x + lamp * 0.7, x + lamp * 1.3), y + 0.1, 5.62, "steel.white", 0.04)


def wires(m, places):
    """Between the arms of poles, each of them hanging through a little."""
    for (ax, ay), (bx, by) in zip(places, places[1:]):
        across = abs(bx - ax) > abs(by - ay)
        for h, half in ((9.37, 0.95), (8.57, 0.0), (6.0, 0.0)):
            for s in ((-half + 0.08, half - 0.08) if half else (0.12,)):
                line = [(ax + (bx - ax) * t + (0 if across else s), ay + (by - ay) * t + (s if across else 0), h - 2.4 * t * (1 - t)) for t in (0, 0.33, 0.67, 1)]
                for a, b in zip(line, line[1:]):
                    m.tube(a, b, 0.014, "black", sides=3)


def vending(m, x, y, z, key, seed):
    """A machine with drinks; it looks east."""
    pick = random.Random(seed)
    m.box(x - 0.36, y - 0.5, z, x + 0.36, y + 0.5, z + 1.83, key, "bottom west")
    e = x + 0.36
    m.box(e, y - 0.44, z + 0.92, e + 0.012, y + 0.44, z + 1.7, "tube.off", "west")
    for row in range(3):
        for i in range(8):
            r, s = y - 0.38 + 0.108 * i, z + 0.98 + 0.24 * row
            m.box(e + 0.012, r - 0.028, s, e + 0.03, r + 0.028, s + 0.15, pick.choice(("red", "bin.blue", "paint.green", "lemon", "black", "wood.dark")), "west")
        m.box(e + 0.012, y - 0.42, z + 0.945 + 0.24 * row, e + 0.02, y + 0.42, z + 0.965 + 0.24 * row, "black", "west")
    m.box(e, y - 0.3, z + 0.3, e + 0.01, y + 0.3, z + 0.52, "black", "west")
    m.box(e, y + 0.28, z + 0.62, e + 0.012, y + 0.42, z + 0.84, "steel", "west")


@module("site.street")
def site_street():
    """The street along the west side, what stands on its other side, and wires on poles. From the
    grounds it shows through the gate and above the wall."""
    m = Module("site.street")
    m.eyes = ((WEST, -110.0, 0.0), (110.0, 60.0, 16.0))
    pick = random.Random(171)
    a, b = STREET
    y0, y1, z = -112.0, 62.0, -0.17
    m.box(a, y0, z - 0.2, b, y1, z, "asphalt", "bottom")
    m.box(b, y0, z - 0.2, WEST, y1, z + 0.03, "cement", "bottom")
    m.box(b - 0.14, y0, z, b, y1, z + 0.13, "cement", "bottom east")
    m.box(a - 0.3, y0, z - 0.2, a, y1, z + 0.02, "cement", "bottom")
    for x in (a + 0.35, b - 0.75):
        level(m, "paper", x, y0, x + 0.13, y1, z + 0.01)
    # painted on the street, to be read by whoever comes from the south
    face = letters("ス\nク\n|\nル\nゾ\n|\nン", 1.5, 10.0, 1.3, (0.86, 0.86, 0.83), (0.36, 0.357, 0.353), 0.9, name="zone")
    m._face(face, [(-68.2, 3.0, z + 0.012), (-66.7, 3.0, z + 0.012), (-66.7, 13.0, z + 0.012), (-68.2, 13.0, z + 0.012)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for i in range(7):
        level(m, "paper", a + 0.7 + 0.72 * i, 25.6, a + 1.06 + 0.72 * i, 28.6, z + 0.012)
    # walls and hedges of the houses across
    y = y0
    while y < y1 - 3:
        long = pick.uniform(8, 14)
        end = min(y + long, y1)
        # hedges only where they show through the gate
        kind = pick.random()
        x = a - 0.35
        if kind < 0.5:
            high = pick.uniform(1.15, 1.5)
            m.box(x - 0.15, y, z, x, end - 1.4, high, "block", "bottom west")
            m.box(x - 0.19, y, high, x + 0.04, end - 1.4, high + 0.06, "cement", "bottom")
        elif kind < 0.85 and -6 < y < 44:
            m.box(x - 0.15, y, z, x, end - 1.2, 0.45, "block", "bottom west")
            for k in range(int((end - 1.2 - y) / 1.1)):
                crown(m, x - 0.45, y + 0.6 + 1.1 * k, [(0.55, 0.2), (0.66, 0.8), (0.55, 1.45), (0, 1.75)], pick, 7, 0.12, twigs=4, long=0.4)
        y = end
    vending(m, a - 0.75, 19.6, z, "red", 1)
    vending(m, a - 0.75, 20.7, z, "steel.white", 2)
    m.box(a - 1.2, 18.6, z - 0.1, a - 0.3, 21.6, z + 0.03, "cement", "bottom")
    # a round mirror opposite the gate
    m.tube((a - 0.4, 23.4, z), (a - 0.4, 23.4, 2.9), 0.04, "ball.orange", sides=6)
    m.rod((a - 0.42, 23.4, 2.6), "x", 0.05, 0.36, "ball.orange", 14)
    ring = [(23.4 + 0.31 * math.cos(math.tau * i / 14), 2.6 + 0.31 * math.sin(math.tau * i / 14)) for i in range(14)]
    m._face("mirror", [(a - 0.3675, *p) for p in ring], ring)
    west = [(b + 0.45, y) for y in (-108, -76, -44, -12, 14, 40, 66)]
    for i, (x, y) in enumerate(west):
        pole(m, x, y, z + 0.025, lamp=-1 if i % 2 else 0)
    wires(m, west)
    south = [(x, -112.6) for x in (-63.9, -30, 4, 38, 72, 106)]
    for x, y in south[1:]:
        pole(m, x, y)
    wires(m, south)
    return m
