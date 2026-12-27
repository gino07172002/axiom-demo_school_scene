"""The sports grounds: the school yard with its running track, tennis and basketball courts, a corner
for baseball, bars and a sand pit. Nothing here has lamps (kit/rooms: "moonlit"). z = 0 is the ground."""
import math
import random

from annex import bench, hurdle
from gym import ball, hoop, level
from parts import letters, module, plate
from shapes import Module
from special import put
from surfaces import INNER, LANES, STRAIGHT, TRACK

YARD = (99.5, 75.0)
MIDDLE = (47.5, 23.0)  # of the track


def fence(m, points, high, step=2.5, key="paint.green", thick=0.03, rails=3, wire="wire", mesh=1.0, solid=True):
    """Posts and wire along (x, y) points. `mesh`: the holes are so many times those of a common one."""
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        long = math.dist((ax, ay), (bx, by))
        n = max(1, round(long / step))
        for i in range(n + ((bx, by) == points[-1])):
            x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
            m.tube((x, y, 0), (x, y, high), thick, key, sides=5)
        for k in range(rails):
            z = 0.06 + (high - 0.1) * k / max(1, rails - 1)
            m.tube((ax, ay, z), (bx, by, z), thick * 0.6, key)
        m._face(wire, [(ax, ay, 0.05), (bx, by, 0.05), (bx, by, high - 0.04), (ax, ay, high - 0.04)], [(0, 0), (long / mesh, 0), (long / mesh, high / mesh), (0, high / mesh)])
        if solid:
            if min(abs(ax - bx), abs(ay - by)) < 0.01:
                m.solid(min(ax, bx) - 0.04, min(ay, by) - 0.04, 0, max(ax, bx) + 0.04, max(ay, by) + 0.04, max(high, 3.0))
            else:
                # a slanting one, in short steps
                k = max(2, round(long / 0.5))
                for i in range(k):
                    x, y = ax + (bx - ax) * (i + 0.5) / k, ay + (by - ay) * (i + 0.5) / k
                    m.solid(x - 0.2, y - 0.2, 0, x + 0.2, y + 0.2, max(high, 3.0))


def netting(m, corners, wide, high):
    """A net between four corners, with holes 12 cm wide."""
    m._face("net", corners, [(0, 0), (wide / 0.12, 0), (wide / 0.12, high / 0.12), (0, high / 0.12)])


def podium(m, x, y):
    """Where the head stands at the morning assembly and looks south, with the steps behind."""
    w, d, h = 2.4, 1.8, 0.96
    m.box(x - w / 2, y - d / 2, h - 0.07, x + w / 2, y + d / 2, h, "steel.white", "")
    m.box(x - w / 2 + 0.05, y - d / 2 + 0.05, h, x + w / 2 - 0.05, y + d / 2 - 0.05, h + 0.004, "grip", "bottom")
    for a in (-w / 2 + 0.03, w / 2 - 0.08):
        for b in (-d / 2 + 0.03, d / 2 - 0.08):
            m.box(x + a, y + b, 0, x + a + 0.05, y + b + 0.05, h - 0.07, "steel.white", "top bottom")
        m.tube((x + a + 0.025, y - d / 2 + 0.05, 0.08), (x + a + 0.025, y + d / 2 - 0.05, h - 0.1), 0.016, "steel.white")
        m.tube((x + a + 0.025, y - d / 2 + 0.05, h - 0.1), (x + a + 0.025, y + d / 2 - 0.05, 0.08), 0.016, "steel.white")
    # rails left, right and behind, beside the steps
    s = 0.45
    for line in ([(-w / 2 + 0.03, -d / 2 + 0.5), (-w / 2 + 0.03, d / 2 - 0.03), (-s, d / 2 - 0.03)], [(w / 2 - 0.03, -d / 2 + 0.5), (w / 2 - 0.03, d / 2 - 0.03), (s, d / 2 - 0.03)]):
        for a, b in zip(line, line[1:]):
            for z in (0.5, 0.95):
                m.tube((x + a[0], y + a[1], h + z), (x + b[0], y + b[1], h + z), 0.019, "steel.white", sides=5)
        for a in line:
            m.tube((x + a[0], y + a[1], h), (x + a[0], y + a[1], h + 0.95), 0.019, "steel.white", sides=5)
    for i in range(4):
        z, b = h - 0.2 * (i + 1), y + d / 2 + 0.26 * i
        m.box(x - s, b, z - 0.035, x + s, b + 0.27, z, "grip", "")
    for a in (-s, s):
        m.tube((x + a, y + d / 2, h - 0.15), (x + a, y + d / 2 + 1.1, 0), 0.025, "steel.white")
    m.solid(x - w / 2, y - d / 2, 0, x + w / 2, y + d / 2, h)
    m.ramp(x - s, x + s, (y + d / 2 + 1.55, 0), (y + d / 2, h))


def flagpole(m, x, y, high, flag=None):
    m.slab(x - 0.35, y - 0.35, 0, x + 0.35, y + 0.35, 0.18, "cement", 0.05)
    m.tube((x, y, 0.18), (x, y, high * 0.55), 0.06, "alu", sides=8)
    m.tube((x, y, high * 0.55), (x, y, high), 0.042, "alu", sides=8)
    m.ball((x, y, high + 0.05), 0.075, "brass", 8, 5)
    m.tube((x + 0.085, y, 1.0), (x + 0.06, y, high - 0.1), 0.006, "paper", sides=3)
    m.solid(x - 0.3, y - 0.3, 0, x + 0.3, y + 0.3, 3)
    if flag:
        # hardly any wind: it hangs in folds
        line = [(x + 0.07 + 0.13 * i, y + (0.07 if i % 2 else -0.07) * (i > 0)) for i in range(8)]
        low = [(x + 0.07 + 0.085 * i, y + (0.1 if i % 2 else -0.1) * (i > 0)) for i in range(8)]
        top = high - 0.2
        m.drape([(top, line), (top - 0.75, [((a + c) / 2, (b + d) / 2) for (a, b), (c, d) in zip(line, low)]), (top - 1.5, low)], flag)


def goal(m, x, y, way, wide=5.0, high=2.1):
    """For football; it opens towards `way` along x."""
    a, b, deep = y - wide / 2, y + wide / 2, 1.5
    back = x - way * deep
    for s in (a, b):
        m.tube((x, s, 0), (x, s, high), 0.05, "steel.white", sides=8)
        m.tube((x, s, 0.03), (back, s, 0.03), 0.028, "steel.white", sides=5)
        m.tube((x, s, high), (x - way * 0.7, s, high), 0.024, "steel.white", sides=5)
        m.tube((x - way * 0.7, s, high), (back, s, 0.03), 0.024, "steel.white", sides=5)
        netting(m, [(x, s, 0.02), (back, s, 0.02), (x - way * 0.7, s, high), (x, s, high)], deep, high)
    m.tube((x, a - 0.05, high), (x, b + 0.05, high), 0.05, "steel.white", sides=8)
    m.tube((back, a, 0.03), (back, b, 0.03), 0.028, "steel.white", sides=5)
    netting(m, [(back, a, 0.03), (back, b, 0.03), (x - way * 0.7, b, high), (x - way * 0.7, a, high)], wide, 2.2)
    netting(m, [(x - way * 0.7, a, high), (x - way * 0.7, b, high), (x, b, high), (x, a, high)], wide, 0.7)
    lo, hi = sorted((back, x))
    for s in (a, b):
        m.solid(lo, s - 0.05, 0, hi, s + 0.05, high)
    m.solid(back - 0.05, a, 0, back + 0.05, b, 1.6)
    for s in (a + 0.8, b - 0.8):
        m.slab(back - 0.3, s - 0.18, 0.06, back + 0.3, s + 0.18, 0.18, "canvas", 0.08)


def fountain(m, x, y):
    """Taps on both sides of a trough, for a whole class at once."""
    w, d = 4.2, 1.1
    m.box(x - w / 2 - 0.5, y - d / 2 - 0.8, 0, x + w / 2 + 0.5, y + d / 2 + 0.8, 0.03, "cement", "bottom")
    m.box(x - w / 2, y - d / 2, 0.03, x + w / 2, y + d / 2, 0.66, "tile.wall", "bottom top")
    for a, b in ((-d / 2, -d / 2 + 0.09), (d / 2 - 0.09, d / 2)):
        m.box(x - w / 2, y + a, 0.66, x + w / 2, y + b, 0.76, "cement", "bottom")
    for a, b in ((-w / 2, -w / 2 + 0.09), (w / 2 - 0.09, w / 2)):
        m.box(x + a, y - d / 2 + 0.09, 0.66, x + b, y + d / 2 - 0.09, 0.76, "cement", "bottom north south")
    level(m, "cement", x - w / 2 + 0.09, y - d / 2 + 0.09, x + w / 2 - 0.09, y + d / 2 - 0.09, 0.662)
    m.box(x - w / 2 + 0.09, y - 0.07, 0.662, x + w / 2 - 0.09, y + 0.07, 1.12, "tile.wall", "bottom east west")
    m.slab(x - w / 2 + 0.05, y - 0.1, 1.12, x + w / 2 - 0.05, y + 0.1, 1.16, "cement", 0.02)
    for i in range(6):
        for way in (-1, 1):
            t, s = x - w / 2 + 0.45 + 0.66 * i, y + way * 0.07
            m.tube((t, s, 1.0), (t, s + way * 0.12, 1.0), 0.014, "steel", sides=6)
            m.tube((t, s + way * 0.11, 1.0), (t, s + way * 0.13, 0.92), 0.012, "steel", sides=6)
            m.box(t - 0.035, s + way * 0.06 - 0.008, 1.02, t + 0.035, s + way * 0.06 + 0.008, 1.035, "steel", "")
            if i in (1, 4):
                m.ball((t + 0.03, s + way * 0.1, 0.84), 0.036, "lemon", 8, 6, 1.4)
    m.solid(x - w / 2, y - d / 2, 0, x + w / 2, y + d / 2, 0.76)
    m.solid(x - w / 2, y - 0.1, 0, x + w / 2, y + 0.1, 1.16)


def shed(m, x, y):
    """A steel shed on blocks, its doors to the south."""
    w, d, h = 3.6, 2.2, 2.25
    for a in (-w / 2 + 0.1, -0.1, w / 2 - 0.3):
        for b in (-d / 2 + 0.05, d / 2 - 0.25):
            m.box(x + a, y + b, 0, x + a + 0.2, y + b + 0.2, 0.1, "cement", "bottom top")
    m.box(x - w / 2, y - d / 2 + 0.06, 0.1, x + w / 2, y + d / 2, h, "steel.desk", "top bottom")
    for side in range(3):
        t = x - w / 2 + 0.03 + side * (w - 0.06) / 3
        front = y - d / 2 + (0.03 if side == 1 else 0.0)
        m.box(t, front, 0.14, t + (w - 0.06) / 3 + 0.03, front + 0.028, h - 0.08, "paint.door", "north")
        for k in range(3):
            m.box(t + 0.18 + 0.33 * k, front - 0.012, 0.25, t + 0.26 + 0.33 * k, front, h - 0.2, "paint.door", "north", turn=True)
        m.box(t + (1.07 if side == 0 else 0.05), front - 0.02, 1.0, t + (1.1 if side == 0 else 0.08), front, 1.2, "steel", "north")
    m.box(x - w / 2 - 0.02, y - d / 2 - 0.02, 0.1, x + w / 2 + 0.02, y - d / 2 + 0.06, 0.14, "steel", "")
    m.box(x - w / 2 - 0.08, y - d / 2 - 0.12, h - 0.08, x + w / 2 + 0.08, y + d / 2 + 0.08, h + 0.05, "roof.coat", "")
    m.solid(x - w / 2, y - d / 2, 0, x + w / 2, y + d / 2, h)


def roller(m, x, y):
    """Two hundred kilos of concrete that somebody has to pull across the yard."""
    m.rod((x - 0.45, y, 0.32), "x", 0.9, 0.32, "cement", 18)
    for a in (-0.5, 0.5):
        m.tube((x + a, y, 0.32), (x + a * 0.55, y - 1.25, 0.78), 0.018, "steel", sides=5)
    m.tube((x - 0.275, y - 1.25, 0.78), (x + 0.275, y - 1.25, 0.78), 0.018, "steel", sides=5)
    m.rod((x - 0.52, y, 0.32), "x", 1.04, 0.025, "steel", 8)
    m.solid(x - 0.5, y - 0.35, 0, x + 0.5, y + 0.35, 0.64)


def marker(m, x, y, yaw=0):
    """The cart that draws lines of chalk."""
    turn = (yaw, x, y)
    m.box(x - 0.13, y - 0.2, 0.12, x + 0.13, y + 0.2, 0.36, "red", yaw=turn)
    m.box(x - 0.12, y - 0.19, 0.36, x + 0.12, y + 0.19, 0.375, "steel.white", "bottom", yaw=turn)
    for a in (-0.16, 0.16):
        for b in (-0.17, 0.17):
            m.tube((x + a - 0.012, y + b, 0.07), (x + a + 0.012, y + b, 0.07), 0.07, "black", turn, 8)
    for a in (-0.1, 0.1):
        m.tube((x + a, y - 0.18, 0.3), (x + a, y - 0.62, 0.86), 0.012, "steel", turn)
    m.tube((x - 0.1, y - 0.62, 0.86), (x + 0.1, y - 0.62, 0.86), 0.014, "rubber", turn)


@module("yard.lines")
def yard_lines():
    m = Module("yard.lines")
    x, y = MIDDLE
    w, h = TRACK[0] / 2, TRACK[1] / 2
    m._face("yard.lines", [(x - w, y - h, 0.008), (x + w, y - h, 0.008), (x + w, y + h, 0.008), (x - w, y + h, 0.008)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    return m


@module("yard.fit")
def yard_fit():
    m = Module("yard.fit")
    w, d = YARD
    cx, cy = MIDDLE
    podium(m, 62.5, d - 5.5)
    for i, high in enumerate((8.6, 9.6, 8.6)):
        flagpole(m, 68.5 + 1.7 * i, d - 4.6, high, "flag" if i == 1 else None)
    for way in (-1, 1):
        goal(m, cx - way * 24.1, cy, way)
    fountain(m, 41.0, d - 4.2)
    shed(m, 14.5, d - 3.4)
    roller(m, 18.2, d - 3.6)
    marker(m, 20.0, d - 3.9, 25)
    for x in (28.0, 31.2, 52.0):
        bench(m, x, x + 2.4, d - 4.0)
    # hurdles left out on two lanes, the last one kicked over by nobody yet
    for i in range(4):
        for lane in range(2):
            hurdle(m, cx - 14 + 7.5 * i, cy + INNER + 1.5 + lane, 90)
    ball(m, cx + 6.3, cy - 3.8, 0.11, "ceramic")
    ball(m, cx - 21.5, cy + 4.4, 0.11, "ceramic")
    # baskets with what the runners left
    for x, key in ((29.0, "cloth.navy"), (32.4, "cloth.red"), (52.7, "cloth.navy"), (53.6, "black")):
        m.slab(x - 0.25, d - 4.13, 0.421, x + 0.25, d - 3.87, 0.66, key, 0.08)
    for x in (29.7, 52.2):
        m.rod((x, d - 4.0, 0.421), "z", 0.2, 0.034, "bin.blue", 8)
    # a trolley with cones
    for i in range(4):
        x, y = cx + STRAIGHT / 2 - 2.0 + 0.55 * i, cy + INNER + LANES + 1.2
        m.slab(x - 0.14, y - 0.14, 0, x + 0.14, y + 0.14, 0.025, "red", 0.03)
        m.cone((x, y, 0.025), 0.42, 0.1, "red", 8)
    # the clock everybody runs against
    x, y = 46.6, d - 4.4
    m.tube((x, y, 0), (x, y, 3.2), 0.05, "steel.white", sides=8)
    m.rod((x, y - 0.09, 3.6), "y", 0.18, 0.44, "steel.white", 20)
    m.dial("clock", (x, y - 0.0925, 3.6), 0.4, 20, south=True)
    m.clocks.append(((x, y - 0.0925, 3.6), (0, -1, 0), "roof.clock"))
    m.solid(x - 0.08, y - 0.08, 0, x + 0.08, y + 0.08, 3.0)
    return m


# --- tennis -------------------------------------------------------------------------------------

TENNIS = (36.0, 36.0)
COURTS = (9.75, 26.25)  # x of their middles
TENNIS_GATE = (17.4, 18.6)


@module("tennis.shell")
def tennis_shell():
    """Two courts of artificial grass with sand in it, inside a fence."""
    m = Module("tennis.shell")
    w, d = TENNIS
    m.box(0, 0, 0, w, d, 0.012, "turf", "bottom")
    k, z = 0.05, 0.02
    for cx in COURTS:
        a, b, s = 5.485, 11.885, 4.115
        for x in (-a, -s, s, a):
            level(m, "paper", cx + x - k / 2, d / 2 - b, cx + x + k / 2, d / 2 + b, z)
        for y, half in ((-b, a), (b, a), (-6.4, s), (6.4, s)):
            level(m, "paper", cx - half + k / 2, d / 2 + y - k / 2, cx + half - k / 2, d / 2 + y + k / 2, z + 0.003)
        level(m, "paper", cx - k / 2, d / 2 - 6.4, cx + k / 2, d / 2 + 6.4, z)
        for y in (-b + 0.1, b - 0.1):
            level(m, "paper", cx - k / 2, d / 2 + y - 0.1, cx + k / 2, d / 2 + y + 0.1, z)
    g = TENNIS_GATE
    fence(m, [(g[1], d - 0.1), (w - 0.1, d - 0.1), (w - 0.1, 0.1), (0.1, 0.1), (0.1, d - 0.1), (g[0], d - 0.1)], 3.0, 3.0, wire="wire")
    m.tube((g[0], d - 0.1, 2.15), (g[1], d - 0.1, 2.15), 0.02, "paint.green")
    long = g[1] - g[0]
    m._face("wire", [(g[0], d - 0.1, 2.15), (g[1], d - 0.1, 2.15), (g[1], d - 0.1, 2.96), (g[0], d - 0.1, 2.96)], [(0, 0), (long, 0), (long, 0.8), (0, 0.8)])
    m.tube((g[0], d - 0.1, 2.96), (g[1], d - 0.1, 2.96), 0.018, "paint.green")
    return m


@module("tennis.fit")
def tennis_fit():
    m = Module("tennis.fit")
    w, d = TENNIS
    pick = random.Random(151)
    for cx in COURTS:
        a, b = cx - 6.4, cx + 6.4
        for x in (a, b):
            m.tube((x, d / 2, 0), (x, d / 2, 1.09), 0.04, "paint.green", sides=8)
            m.solid(x - 0.06, d / 2 - 0.06, 0, x + 0.06, d / 2 + 0.06, 1.1)
        # the net sags to 91 cm in the middle, where a strap holds it
        n = 8
        top = lambda t: 0.914 + 0.156 * (2 * t - 1) ** 2
        for i in range(n):
            s, t = i / n, (i + 1) / n
            p, q = a + (b - a) * s, a + (b - a) * t
            m._face("net", [(p, d / 2, 0.04), (q, d / 2, 0.04), (q, d / 2, top(t) - 0.05), (p, d / 2, top(s) - 0.05)], [(p / 0.06, 0), (q / 0.06, 0), (q / 0.06, 15), (p / 0.06, 15)])
            for y, side in ((-0.008, 1), (0.008, -1)):
                c = [(p, d / 2 + y, top(s) - 0.06), (q, d / 2 + y, top(t) - 0.06), (q, d / 2 + y, top(t)), (p, d / 2 + y, top(s))]
                m._face("cloth.white", c[::side], [(p, 0), (q, 0), (q, 0.06), (p, 0.06)][::side])
        m.box(cx - 0.025, d / 2 - 0.012, 0.02, cx + 0.025, d / 2 + 0.012, 0.915, "cloth.white", "bottom")
        m.solid(a, d / 2 - 0.05, 0, b, d / 2 + 0.05, 0.95)
    # the umpire's chair between the courts
    x, y = w / 2, d / 2
    for s in (-0.3, 0.3):
        for t in (-0.45, 0.35):
            m.tube((x + s * 1.2, y + t * 1.3, 0), (x + s, y + t * 0.6, 1.55), 0.02, "paint.green", sides=5)
        m.tube((x + s, y - 0.27, 1.55), (x + s, y - 0.27, 1.8), 0.016, "paint.green")
    m.slab(x - 0.3, y - 0.27, 1.55, x + 0.3, y + 0.21, 1.59, "wood", 0.03)
    m.box(x - 0.3, y + 0.2, 1.72, x + 0.3, y + 0.225, 2.05, "wood", "")
    for k in range(4):
        m.tube((x - 0.34 + 0.012 * k, y - 0.55 + 0.07 * k, 0.33 + 0.32 * k), (x + 0.34 - 0.012 * k, y - 0.55 + 0.07 * k, 0.33 + 0.32 * k), 0.015, "paint.green")
    m.solid(x - 0.4, y - 0.6, 0, x + 0.4, y + 0.5, 2.0)
    for x in (4.0, 13.0, 21.5, 29.5):
        bench(m, x, x + 2.0, 1.0)
        bench(m, x + 0.4, x + 2.4, d - 1.0)
    # rackets, a basket of balls, and the balls nobody picked up
    for x, y, yaw in ((4.6, 1.0, 20), (14.0, 1.02, 200), (30.4, d - 1.0, 170)):
        turn = (yaw, x, y)
        ring = [(x + 0.13 * math.cos(t), y + 0.1 * math.sin(t)) for t in (math.tau * i / 10 for i in range(11))]
        for p, q in zip(ring, ring[1:]):
            m.tube((*p, 0.432), (*q, 0.432), 0.009, "red", turn)
        m.tube((x + 0.13, y, 0.432), (x + 0.48, y, 0.432), 0.013, "black", turn)
        netting(m, [(x - 0.1, y - 0.07, 0.433), (x + 0.1, y - 0.07, 0.433), (x + 0.1, y + 0.07, 0.433), (x - 0.1, y + 0.07, 0.433)], 0.9, 0.7)
    for cx in COURTS:
        x, y = cx + 4.9, 2.4
        m.box(x - 0.18, y - 0.14, 0.35, x + 0.18, y + 0.14, 0.6, "steel", "top")
        level(m, "lemon", x - 0.17, y - 0.13, x + 0.17, y + 0.13, 0.57)
        for s in (-0.16, 0.16):
            for t in (-0.12, 0.12):
                m.tube((x + s, y + t, 0), (x + s, y + t, 0.35), 0.008, "steel")
        for _ in range(7):
            ball(m, cx + pick.uniform(-4.8, 4.8), pick.uniform(2.0, 9.0), 0.033, "lemon", 0.045)
    face = letters("テニスコート", 1.5, 0.3, 0.2, (0.93, 0.93, 0.9), (0.16, 0.34, 0.27))
    m.box(TENNIS_GATE[1] + 0.3, d - 0.06, 1.5, TENNIS_GATE[1] + 1.8, d - 0.04, 1.8, "steel.white", "south")
    plate(m, face, TENNIS_GATE[1] + 0.3, 1.5, TENNIS_GATE[1] + 1.8, 1.8, ("north", d - 0.0375))
    return m


@module("gate.tennis")
def gate_tennis():
    """A leaf of steel tube and wire, 1.16 m wide; its origin is on the hinge."""
    m = Module("gate.tennis")
    w, h = 1.13, 2.08
    for a, b in (((0, 0.06), (0, h)), ((w, 0.06), (w, h)), ((0, 0.06), (w, 0.06)), ((0, 1.05), (w, 1.05)), ((0, h), (w, h))):
        m.tube((a[0], 0, a[1]), (b[0], 0, b[1]), 0.02, "paint.green", sides=5)
    m._face("wire", [(0, 0, 0.06), (w, 0, 0.06), (w, 0, h), (0, 0, h)], [(0, 0), (w, 0), (w, h), (0, h)])
    m.box(w - 0.14, -0.03, 0.98, w + 0.02, 0.03, 1.12, "steel", "")
    return m


# --- basketball ---------------------------------------------------------------------------------

HOOPS = (17.0, 30.0)


@module("hoops.shell")
def hoops_shell():
    """An open court on painted asphalt."""
    m = Module("hoops.shell")
    w, d = HOOPS
    m.box(0, 0, 0, w, d, 0.012, "court.paint", "bottom")
    cx, cy, k, z = w / 2, d / 2, 0.05, 0.02

    def arc(y, r, a, b, n):
        for i in range(n):
            s, t = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            p = [(cx + q * math.cos(u), y + q * math.sin(u), z + 0.003) for q, u in ((r - k / 2, s), (r + k / 2, s), (r + k / 2, t), (r - k / 2, t))]
            m._face("paper", p if b > a else p[::-1], [v[:2] for v in (p if b > a else p[::-1])])

    for x in (-7.5, 7.5):
        level(m, "paper", cx + x - k / 2, cy - 14, cx + x + k / 2, cy + 14, z)
    for y in (-14, 0, 14):
        level(m, "paper", cx - 7.5 + k / 2, cy + y - k / 2, cx + 7.5 - k / 2, cy + y + k / 2, z)
    arc(cy, 1.8, 0, math.tau, 24)
    for way in (-1, 1):
        end, free, ring = cy - way * 14, cy - way * 8.2, cy - way * 12.425
        for x in (-2.45, 2.45):
            a, b = sorted((end + way * k / 2, free))
            level(m, "paper", cx + x - k / 2, a, cx + x + k / 2, b, z)
        level(m, "paper", cx - 2.45 + k / 2, free - k / 2, cx + 2.45 - k / 2, free + k / 2, z)
        turn = 0 if way > 0 else math.pi
        arc(free, 1.8, turn, turn + math.pi, 12)
        lean = math.asin(math.sqrt(6.75**2 - 6.6**2) / 6.75)
        for x in (-6.6, 6.6):
            a, b = sorted((end + way * k / 2, ring + way * 6.75 * math.sin(lean)))
            level(m, "paper", cx + x - k / 2, a, cx + x + k / 2, b, z)
        arc(ring, 6.75, turn + lean, turn + math.pi - lean, 20)
    return m


@module("hoops.fit")
def hoops_fit():
    m = Module("hoops.fit")
    w, d = HOOPS
    cx, cy = w / 2, d / 2
    for way, quarter in ((-1, 2), (1, 0)):
        ring = cy - way * 12.425
        part = Module("goal")
        part.adopt(hoop(1.15), lambda p: p, lambda n: n)
        # one bent post behind the end of the court
        line = [(-2.35, 0), (-2.35, 2.5), (-1.95, 3.15), (-1.15, 3.4)]
        for (a, b), (c, e) in zip(line, line[1:]):
            part.tube((0, a, b), (0, c, e), 0.085, "paint.green", sides=8)
        part.box(-0.62, -1.19, 3.06, 0.62, -1.13, 3.48, "paint.green", "")
        part.slab(-0.14, -2.49, 0.05, 0.14, -2.21, 1.75, "mat.green", 0.05)
        part.solid(-0.16, -2.5, 0, 0.16, -2.2, 3.0)
        put(m, part, cx, ring, quarter)
    for x, y in ((0.55, 8.0), (0.55, 19.0)):
        part = Module("bench")
        bench(part, -1.0, 1.0, 0)
        put(m, part, x, y, 1)
    ball(m, cx + 3.1, cy - 5.2, 0.122, "ball.orange", 0.134)
    ball(m, 0.6, 8.6, 0.122, "ball.orange", 0.545)
    m.slab(0.4, 18.4, 0.421, 0.7, 18.95, 0.68, "cloth.red", 0.08)
    fence(m, [(0.05, d - 0.05), (0.05, 0.05), (w - 0.05, 0.05)], 3.0, 3.0)
    return m


# --- baseball, bars, sand -----------------------------------------------------------------------


@module("yard.diamond")
def yard_diamond():
    """Soil around the plates, bases, and the screen behind the catcher. Its origin is home plate; the
    pitcher stands to the north."""
    m = Module("yard.diamond")

    def disc(x, y, r, z, n=20, key="soil"):
        ring = [(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n)) for i in range(n)]
        m._face(key, [(*p, z) for p in ring], ring)

    disc(0, 0, 4.0, 0.012)
    disc(0, 18.44, 2.4, 0.012)
    disc(0, 18.44, 1.4, 0.05, 16)
    s = 27.43 / math.sqrt(2)
    home = [(0.0, -0.22), (0.215, 0.0), (0.215, 0.215), (-0.215, 0.215), (-0.215, 0.0)]
    m._face("paper", [(*p, 0.022) for p in home], home)
    m.box(-0.3, 18.36, 0.05, 0.3, 18.52, 0.075, "paper", "bottom")
    for x, y in ((s, s), (0, 2 * s), (-s, s)):
        m.slab(x - 0.19, y - 0.19, 0, x + 0.19, y + 0.19, 0.08, "canvas", 0.04, yaw=(45, x, y))
    for way in (-1, 1):
        # the foul lines, and the boxes of the batters
        a, k = 1.2, 0.05
        far = 38 / math.sqrt(2)
        c = [(way * a, a - k, 0.018), (way * a, a + k, 0.018), (way * far, far + k, 0.018), (way * far, far - k, 0.018)]
        m._face("paper", c if way < 0 else c[::-1], [p[:2] for p in (c if way < 0 else c[::-1])])
        x0, x1 = sorted((way * 0.37, way * 1.59))
        for q in ((x0, -0.9, x1, -0.84), (x0, 0.84, x1, 0.9)):
            level(m, "paper", *q, 0.018)
        for x in (x0, x1 - 0.06):
            level(m, "paper", x, -0.84, x + 0.06, 0.84, 0.018)
    fence(m, [(-8.0, -1.5), (-4.5, -6.5), (4.5, -6.5), (8.0, -1.5)], 5.5, 3.0, thick=0.045, rails=4)
    m.box(-4.4, -6.44, 0.02, 4.4, -6.39, 1.0, "mat.green", "")
    return m


@module("yard.play")
def yard_play():
    """Bars of three heights and the pit for the long jump."""
    m = Module("yard.play")
    x = 0.0
    for wide, high in ((1.8, 1.2), (1.8, 1.6), (2.0, 2.1)):
        for a in (x, x + wide):
            m.tube((a, 0, 0), (a, 0, high + 0.06), 0.045, "tank.blue", sides=8)
            m.solid(a - 0.06, -0.06, 0, a + 0.06, 0.06, high)
        m.tube((x, 0, high), (x + wide, 0, high), 0.017, "steel", sides=6)
        x += wide + 0.1
    level(m, "soil", -0.8, -1.6, x + 0.7, 1.6, 0.009)
    # sand, a hand lower than its edge
    a, b, c, e = 0.0, -12.0, 2.9, -4.5
    m.box(a, b, 0, c, e, 0.02, "ground.sand", "bottom")
    for q in ((a - 0.12, b - 0.12, c + 0.12, b), (a - 0.12, e, c + 0.12, e + 0.12), (a - 0.12, b, a, e), (c, b, c + 0.12, e)):
        m.box(*q[:2], 0, *q[2:], 0.07, "wood.dark", "bottom")
    m.box(1.35, e + 1.6, 0, 1.55, e + 2.82, 0.015, "paper", "bottom")
    m.tube((2.2, -9.4, 0.05), (4.1, -9.1, 0.12), 0.016, "wood")
    m.box(1.75, -9.75, 0.022, 2.25, -9.15, 0.07, "wood", "", yaw=(8, 2.0, -9.45))
    return m


@module("yard.screen")
def yard_screen():
    """Tall posts and a net, 48 m of them, so that no ball ends up in the street; along x."""
    m = Module("yard.screen")
    high = 8.5
    for i in range(5):
        x = 12.0 * i
        m.tube((x, 0, 0), (x, 0, high), 0.085, "steel", sides=6)
        m.box(x - 0.2, -0.2, 0, x + 0.2, 0.2, 0.12, "cement", "bottom")
    for z in (1.7, high - 0.05):
        m.tube((0, 0, z), (48, 0, z), 0.012, "steel", sides=3)
    netting(m, [(0, 0, 1.7), (48, 0, 1.7), (48, 0, high - 0.05), (0, 0, high - 0.05)], 48, high - 1.75)
    return m
