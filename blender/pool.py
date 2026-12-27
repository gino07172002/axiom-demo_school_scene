"""The swimming pool: a raised deck with its fence, the house with the changing rooms, the showers
between them and the water, and the room of the filters behind it.

The pool stands on the ground instead of in it, as many on school grounds do: the deck is DECK above
the floor of the ground storey, and so are the rooms of the house except that of the filters. As in
gym.py each module lies in the space of its room; PLAN has where those are in the building. The water
and what is under it are made by site/shaders/water.wgsl: of the pool itself there is only the rim."""
import math
import random

from admin import UV, duckboard, folds, notice_board, turned
from annex import basins, bench, steel_lockers
from gym import DOOR, LIP, SKIN, _flat, glazed, level, named, swing_frame, wall
from office import folding_chair
from parts import letters, loft, module, plate, wall_clock
from shapes import Module
from special import put

DECK = 1.3
GROUND = -0.16
OUT = 0.2
HIGH = 2.5  # ceiling of the changing rooms and the showers
# Corners in the building, metres east and north, and sizes.
PLAN = {"plant": (0.0, 0.0, 8.5, 7.0), "men": (0.0, 7.0, 5.0, 6.5), "women": (0.0, 13.5, 5.0, 6.5), "shower": (5.0, 7.0, 3.5, 13.0), "pool": (8.5, 0.0, 31.5, 20.0)}
WIDE, DEEP = 40.0, 20.0
# In the space of the pool: the water, and how far below the deck it stands.
TANK = (3.5, 3.0, 28.5, 16.0)
WATER, DEPTH, LANES = 0.1, 1.2, 6
FENCE = 1.95
GATE = (0.55, 1.75)
# Doors and windows: (from, to, low, high) along the wall, in the space of the room.
INTO = (2.6, 3.5, 0.0, DOOR)
LIGHTS = [(0.5, 2.1, 1.75, 2.3), (4.1, 6.0, 1.75, 2.3)]
TO_SHOWER = {"men": (5.0, 5.9, 0.0, DOOR), "women": (0.6, 1.5, 0.0, DOOR)}
PLANT_DOOR = (6.3, 7.2, 0.0, DOOR)
LOUVRES = [(1.0, 2.2, 2.4, 3.1), (3.2, 4.4, 2.4, 3.1)]
HEADS = (-0.5, -1.4, -2.3, -3.2)  # of a row of showers, from its valve
TAPS = (4.45, 12.15)  # where those are along the wall
TOP = 3.7  # ceiling of the room of the filters, and of the storey above the deck


def lift(m, part, x, y, z, quarter=0):
    """`put` at a height."""
    raised = Module("raised")
    raised.adopt(part, lambda p: (p[0], p[1], p[2] + z), lambda n: n)
    raised.colliders = [{**c, "center": [c["center"][0], round(c["center"][1] + z, 5), c["center"][2]]} for c in part.colliders]
    put(m, raised, x, y, quarter)


def hollow(m, w, d, high, ground, holes, bands, outer="", ceiling="plaster", open_=""):
    """Floor, ceiling and walls of a room as seen from within; `open_`: the side without a wall."""
    level(m, ground, 0, 0, w, d, 0)
    m.solid(0, 0, -0.2, w, d, 0)
    inner = {side: 0.0 if side in open_ else 0.02 if side in outer else SKIN for side in ("west", "east", "south", "north")}
    x0, x1, y0, y1 = inner["west"], w - inner["east"], inner["south"], d - inner["north"]
    level(m, ceiling, x0, y0, x1, y1, high, up=False)
    for side, front, back, a, b in (("west", x0, 0.0, y0, y1), ("east", x1, w, y0, y1), ("south", y0, 0.0, x0, x1), ("north", y1, d, x0, x1)):
        if side not in open_:
            wall(m, "x" if side in ("west", "east") else "y", front, back, a, b, 0, high, holes.get(side, []), bands)


def steps(m, x0, x1, top, foot_way, high, risers=9, tread=0.3):
    """From the ground to `high` at y = `top`; `foot_way`: 1 if they go down to the north."""
    rise = (high - GROUND) / risers
    for i in range(risers - 1):
        a, b = sorted((top, top + foot_way * tread * (risers - 1 - i)))
        z = GROUND + rise * i
        m.box(x0, a, z, x1, b, z + rise, "cement", "bottom")
    far = top + foot_way * tread * (risers - 1)
    m.ramp(x0, x1, (far + foot_way * tread, GROUND), (top, high))
    return far


def rail(m, line, posts, high=0.9):
    """A hand rail through (x, y, z) points above the steps, with posts."""
    for a, b in zip(line, line[1:]):
        m.tube((*a[:2], a[2] + high), (*b[:2], b[2] + high), 0.021, "steel", sides=6)
        m.tube((*a[:2], a[2] + high * 0.5), (*b[:2], b[2] + high * 0.5), 0.014, "steel", sides=4)
    for x, y, foot in posts:
        m.tube((x, y, foot), (x, y, foot + high), 0.021, "steel", sides=6)


# --- the building from outside ------------------------------------------------------------------


@module("pool.outside")
def pool_outside():
    """Walls and roof of the house, the foot of the deck, the steps up to both."""
    m = Module("pool.outside")
    foot, roof = -0.5, DECK + HIGH + 0.25
    paint = "concrete"
    bands = ((0.2, "cement"), (99.0, paint))

    def raised(room, holes):
        y = PLAN[room][1]
        return [(a + y, b + y, low + DECK, high + DECK) for a, b, low, high in holes]

    west = raised("men", [INTO, *LIGHTS]) + raised("women", [INTO, *LIGHTS]) + [(a + 0.6, b + 0.6, c, d) for a, b, c, d in LOUVRES]
    wall(m, "x", -OUT, 0.0, -OUT, DEEP + OUT, foot, roof, west, bands)
    wall(m, "y", -OUT, 0.0, -OUT, 8.5 + OUT, 0, roof, [PLANT_DOOR, *LOUVRES], bands)
    wall(m, "y", -OUT, 0.0, -OUT, 8.5 + OUT, foot, -0.001, (), ((99.0, "cement"),))
    wall(m, "y", DEEP + OUT, DEEP, -OUT, 8.5 + OUT, foot, roof, (), bands)
    # towards the deck: closed beside the filters, a beam over the showers
    wall(m, "x", 8.5 + OUT, 8.5, 0.0, 7.0 + SKIN, DECK, roof, (), ((99.0, paint),))
    m.box(8.42, 7.0 + SKIN, DECK + HIGH - 0.004, 8.5 + OUT, DEEP, roof, paint, "north south")
    m.solid(8.42, 7.0, DECK + HIGH, 8.5 + OUT, DEEP, roof)
    wall(m, "x", 8.5 + OUT, 8.42, DEEP - SKIN, DEEP + OUT, DECK, roof, (), ((99.0, paint),))
    # the roof hangs over a little on all sides
    a = 0.35
    m.box(-OUT - a, -OUT - a, roof, 8.5 + OUT + 0.75, DEEP + OUT + a, roof + 0.16, "steel.white", "top")
    level(m, "roof.steel", -OUT - a, -OUT - a, 8.5 + OUT + 0.75, DEEP + OUT + a, roof + 0.16)
    m.solid(-OUT, -OUT, DECK + HIGH + 0.02, 8.5 + OUT, DEEP + OUT, roof + 0.16)
    for y in (0.5, DEEP - 0.5):
        m.rod((-OUT - 0.06, y, GROUND), "z", roof - GROUND, 0.04, "steel.white", 8, caps=False)
    # shade under the sills
    for a_, b_, low, high in west:
        if low > DECK + 0.1:
            m.box(-OUT - 0.05, a_ - 0.03, low - 0.04, -OUT, b_ + 0.03, low, "alu", "east")
            plate_x(m, "stain", -OUT - 0.004, a_, b_, low - 0.75, low - 0.05)
    # what the deck stands on; its joints are where the water gets out
    for plane, at, facing, x0, x1 in (("y", -OUT, -1, 8.5 + OUT, WIDE + OUT), ("y", DEEP + OUT, 1, 8.5 + OUT, WIDE + OUT), ("x", WIDE + OUT, 1, -OUT, DEEP + OUT)):
        _flat(m, "cement", plane, at, facing, x0, x1, foot, 0.0)
        _flat(m, paint, plane, at, facing, x0, x1, 0.0, DECK - 0.12)
        _flat(m, "cement", plane, at, facing, x0, x1, DECK - 0.12, DECK)
        n = round((x1 - x0) / 5.0)
        for i in range(1, n):
            s = x0 + (x1 - x0) * i / n
            lo, hi = sorted((at, at + facing * 0.012))
            m.box(*((s - 0.012, lo, 0.0, s + 0.012, hi, DECK - 0.12) if plane == "y" else (lo, s - 0.012, 0.0, hi, s + 0.012, DECK - 0.12)), "cement", "top bottom")
    m.solid(8.5 + OUT, -OUT, foot, WIDE + OUT, 0.0, DECK)
    m.solid(8.5 + OUT, DEEP, foot, WIDE + OUT, DEEP + OUT, DECK)
    m.solid(WIDE, 0.0, foot, WIDE + OUT, DEEP, DECK)
    # the landing before the changing rooms
    x0, x1, y0, y1 = -1.75, -OUT, 8.4, 18.3
    m.box(x0, y0, GROUND, x1, y1, DECK, paint, "bottom top east")
    level(m, "deck", x0, y0, x1, y1, DECK)
    m.box(x0, y0, DECK, x0 + 0.1, y1, DECK + 0.08, "cement", "bottom")
    m.solid(x0, y0, GROUND, x1, y1, DECK)
    for a_, b_, low, high in raised("men", [INTO]) + raised("women", [INTO]):
        level(m, "terrazzo", -OUT, a_, 0.02, b_, DECK + 0.002)
        m.solid(-OUT, a_, DECK - 0.2, 0.02, b_, DECK)
        m.box(-1.25, a_ - 0.5, high + 0.12, -OUT, b_ + 0.5, high + 0.2, "steel.white", "east")
        # the back of the frame, and a mat
        m.box(-1.15, a_ - 0.05, DECK, -0.45, b_ + 0.05, DECK + 0.012, "rubber", "bottom")
    far = steps(m, x0, x1, y1, 1, DECK)
    rx = x0 + 0.05
    rail(m, [(rx, far, GROUND + 0.16), (rx, y1, DECK), (rx, y0 + 0.05, DECK), (x1 - 0.05, y0 + 0.05, DECK)],
         [(rx, far, GROUND + 0.1), (rx, y1, DECK), *((rx, y0 + 0.05 + (y1 - y0) * i / 5, DECK) for i in range(5))])
    m.solid(x0, y0, DECK, x0 + 0.1, y1, DECK + 0.95)
    m.solid(x0, y0, DECK, x1, y0 + 0.1, DECK + 0.95)
    m.solid(x0 - 0.1, y1, GROUND, x0, far, DECK + 0.95)
    # the steps to the gate of the deck
    gx0, gx1 = 8.5 + GATE[0] - 0.15, 8.5 + GATE[1] + 0.15
    m.box(gx0, DEEP + OUT, GROUND, gx1, DEEP + 1.1, DECK, paint, "bottom top south")
    level(m, "deck", gx0, DEEP + OUT, gx1, DEEP + 1.1, DECK)
    m.solid(gx0, DEEP, GROUND, gx1, DEEP + 1.1, DECK)
    far = steps(m, gx0, gx1, DEEP + 1.1, 1, DECK)
    for x in (gx0 + 0.05, gx1 - 0.05):
        rail(m, [(x, far, GROUND + 0.16), (x, DEEP + 1.1, DECK), (x, DEEP + OUT + 0.05, DECK)], [(x, far, GROUND + 0.1), (x, DEEP + 1.1, DECK), (x, DEEP + OUT + 0.05, DECK)])
    for x in (gx0 - 0.05, gx1):
        m.solid(x, DEEP + OUT, GROUND, x + 0.05, far, DECK + 0.95)
    # what it is
    face = letters("プール", 2.6, 0.75, 0.66, (0.10, 0.27, 0.42), (0.737, 0.71, 0.647), 0.85)
    plate(m, face, 1.6, 2.75, 4.2, 3.5, ("north", DEEP + OUT + 0.006))
    # the meter and a tap at the back
    m.box(0.8, -OUT - 0.16, 1.1, 1.3, -OUT, 1.75, "steel.white", "north")
    m.box(0.9, -OUT - 0.164, 1.45, 1.2, -OUT - 0.16, 1.65, "glass.sky", "north")
    m.rod((1.05, -OUT - 0.08, 0.0), "z", 1.1, 0.025, "steel", 6, caps=False)
    for i in range(3):
        m.box(3.4 + 0.02 * i, -OUT - 0.75, GROUND + 0.42 * i, 4.4 - 0.02 * i, -OUT - 0.1, GROUND + 0.42 * i + 0.4, "bin.blue" if i % 2 else "lemon", "bottom")
    m.solid(3.4, -OUT - 0.75, GROUND, 4.4, -OUT - 0.1, GROUND + 1.24)
    return m


def plate_x(m, key, x, a, b, z0, z1):
    """A picture upright on a wall that looks west."""
    m._face(key, [(x, b, z0), (x, a, z0), (x, a, z1), (x, b, z1)], UV)


# --- the deck -----------------------------------------------------------------------------------


@module("pool.shell")
def pool_shell():
    """The deck, the rim of the pool with its gutter; what is under water has only colliders."""
    m = Module("pool.shell")
    _, _, w, d = PLAN["pool"]
    x0, y0, x1, y1 = TANK
    z, rim, gutter = DECK, 0.32, 0.24
    X0, Y0, X1, Y1 = x0 - rim - gutter, y0 - rim - gutter, x1 + rim + gutter, y1 + rim + gutter
    ring = lambda a, b: ((a[0], a[1], a[2], b[1]), (a[0], b[3], a[2], a[3]), (a[0], b[1], b[0], b[3]), (b[2], b[1], a[2], b[3]))
    e = OUT
    for c in ring((OUT, -e, w + e, d + e), (X0, Y0, X1, Y1)):
        level(m, "deck", *c, z)
    for c in ring((X0, Y0, X1, Y1), (x0 - rim, y0 - rim, x1 + rim, y1 + rim)):
        level(m, "grate", *c, z - 0.004, turn=c[2] - c[0] < 1)
    for c in ring((x0 - rim, y0 - rim, x1 + rim, y1 + rim), (x0, y0, x1, y1)):
        level(m, "tile.rim", *c, z)
    # the wall between the rim and the water, and the line at its height
    for plane, at, facing, a, b in (("x", x0, 1, y0, y1), ("x", x1, -1, y0, y1), ("y", y0, 1, x0, x1), ("y", y1, -1, x0, x1)):
        _flat(m, "tile.rim", plane, at, facing, a, b, z - WATER - 0.08, z)
    # joints of the coat
    for i in range(1, 6):
        x = X0 + (X1 - X0) * i / 6
        for a, b in ((-e, Y0), (Y1, d + e)):
            level(m, "rubber", x - 0.006, a, x + 0.006, b, z + LIP)
    for i in range(1, 4):
        y = Y0 + (Y1 - Y0) * i / 4
        for a, b in ((OUT, X0), (X1, w + e)):
            level(m, "rubber", a, y - 0.006, b, y + 0.006, z + LIP)
    for y in (Y0, Y1):
        for a, b in ((OUT, X0), (X1, w + e)):
            level(m, "rubber", a, y - 0.006, b, y + 0.006, z + LIP)
    # how deep it is, and what not to do
    for x, y, q in ((x0 + 2.5, y0 - 0.95, 0), (x1 - 2.5, y0 - 0.95, 0), (x0 + 2.5, y1 + 0.95, 2), (x1 - 2.5, y1 + 0.95, 2)):
        for k, (text, wide) in enumerate((("水深 1.2m", 1.3), ("とびこみ禁止", 1.5))):
            face = letters(text, wide, 0.3, 0.27, (0.10, 0.27, 0.42) if k == 0 else (0.62, 0.10, 0.08), (0.50, 0.56, 0.53), 0.85)
            part = Module("mark")
            c = -0.85 + 1.75 * k
            part._face(face, [(c - wide / 2, -0.15, 0), (c + wide / 2, -0.15, 0), (c + wide / 2, 0.15, 0), (c - wide / 2, 0.15, 0)], UV)
            lift(m, part, x, y, z + LIP * 1.6, q)
    for c in ring((0.0, 0.0, w, d), (x0, y0, x1, y1)):
        m.solid(c[0], c[1], z - 0.3, c[2], c[3], z)
    for c in ring((x0 - 0.3, y0 - 0.3, x1 + 0.3, y1 + 0.3), (x0, y0, x1, y1)):
        m.solid(c[0], c[1], -0.3, c[2], c[3], z - 0.3)
    floor_ = z - WATER - DEPTH
    m.solid(x0, y0, floor_ - 0.25, x1, y1, floor_)
    # Nobody sees what is below the water, so who wades to a ladder walks up a slope there.
    for x, way in LADDERS:
        y, back = (y0, 1) if way < 0 else (y1, -1)
        m.ramp(x - 0.6, x + 0.6, (y + back * 1.9, floor_), (y, z))
    return m


LADDERS = [(TANK[0] + 1.2, -1), (TANK[2] - 1.2, -1), (TANK[0] + 1.2, 1), (TANK[2] - 1.2, 1)]


@module("pool.water")
def pool_water():
    """The surface; site/materials.json has the shader for it."""
    m = Module("pool.water")
    x0, y0, x1, y1 = TANK
    z = DECK - WATER
    m._face("water", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 0), (x1 - x0, 0), (x1 - x0, y1 - y0), (0, y1 - y0)])
    return m


@module("pool.fence")
def pool_fence():
    """Posts around the deck, wire between them, boards towards the way to the gymnasium."""
    m = Module("pool.fence")
    _, _, w, d = PLAN["pool"]
    z, top, o = DECK, DECK + FENCE, 0.1
    for a, b, closed in (((OUT + 0.05, -o), (w + o, -o), False), ((w + o, -o), (w + o, d + o), False), ((w + o, d + o), (GATE[1] + 0.05, d + o), True), ((GATE[0] - 0.05, d + o), (OUT + 0.05, d + o), True)):
        long = math.dist(a, b)
        n = max(1, round(long / 2.05))
        at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        for i in range(n + 1):
            x, y = at(i / n)
            m.box(x - 0.025, y - 0.025, z, x + 0.025, y + 0.025, top + 0.03, "paint.green", "bottom", turn=True)
        for h in (z + 0.08, top - 0.02) if not closed else (z + 0.08, z + 0.95, top - 0.02):
            m.tube((*a, h), (*b, h), 0.018, "paint.green")
        if closed:
            along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
            assert along_x
            x0, x1 = sorted((a[0], b[0]))
            m.box(x0, d + o + 0.02, z + 0.1, x1, d + o + 0.035, top - 0.04, "screen", "")
        else:
            m._face("wire", [(*a, z + 0.08), (*b, z + 0.08), (*b, top - 0.02), (*a, top - 0.02)], [(0, 0), (long, 0), (long, FENCE - 0.1), (0, FENCE - 0.1)])
        (x0, x1), (y0, y1) = sorted((a[0], b[0])), sorted((a[1], b[1]))
        m.solid(x0 - 0.03, y0 - 0.03, z, x1 + 0.03, y1 + 0.03, z + 3.0)
    for x in GATE:
        s = -0.05 if x == GATE[0] else 0.0
        m.box(x + s, d + o - 0.04, z, x + s + 0.05, d + o + 0.04, top + 0.2, "paint.green", "bottom", turn=True)
    m.box(GATE[0], d + o - 0.03, top + 0.14, GATE[1], d + o + 0.03, top + 0.2, "paint.green", "east west")
    return m


@module("gate.pool")
def gate_pool():
    """The gate in the fence, 1.2 m wide; its origin is on the hinge."""
    m = Module("gate.pool")
    w, h = GATE[1] - GATE[0] - 0.01, FENCE + 0.1
    for x in (0.0, w - 0.045):
        m.box(x, -0.02, 0.04, x + 0.045, 0.02, h, "paint.green", "", turn=True)
    for z in (0.04, 1.0, h - 0.045):
        m.box(0.045, -0.018, z, w - 0.045, 0.018, z + 0.045, "paint.green", "east west")
    m._face("wire", [(0.045, 0, 0.085), (w - 0.045, 0, 0.085), (w - 0.045, 0, h - 0.045), (0.045, 0, h - 0.045)], [(0, 0), (w, 0), (w, h), (0, h)])
    m.box(w - 0.13, -0.035, 0.93, w - 0.05, 0.035, 1.07, "steel", "")
    for s in (-1, 1):
        m.tube((w - 0.09, s * 0.035, 1.02), (w - 0.09, s * 0.075, 1.02), 0.008, "steel")
        m.tube((w - 0.09, s * 0.075, 1.02), (w - 0.2, s * 0.075, 1.02), 0.009, "steel", sides=6)
    return m


def ladder(m, x, y, way):
    """Steel rails that go into the water, `way` that of the deck."""
    z = DECK
    for s in (-0.24, 0.24):
        line = [(0.42, 0.0), (0.42, 0.62), (0.32, 0.78), (0.12, 0.8), (-0.06, 0.66), (-0.1, 0.4), (-0.1, -0.2)]
        for (a, h), (b, k) in zip(line, line[1:]):
            m.tube((x + s, y + way * a, z + h), (x + s, y + way * b, z + k), 0.02, "steel", sides=8)
        m.rod((x + s, y + way * 0.42, z), "z", 0.012, 0.05, "steel", 10)
    m.box(x - 0.24, y - way * 0.1 - 0.03, z - 0.14, x + 0.24, y - way * 0.1 + 0.03, z - 0.115, "steel", "")


@module("pool.fit")
def pool_fit():
    """Blocks to start from, ladders, lines between the lanes, a guard's chair, seats under a canvas."""
    m = Module("pool.fit")
    _, _, w, d = PLAN["pool"]
    x0, y0, x1, y1 = TANK
    z, pick = DECK, random.Random(131)
    lane = (y1 - y0) / LANES
    for x, way in LADDERS:
        ladder(m, x, y0 if way < 0 else y1, way)
    for i in range(LANES):
        y = y0 + lane * (i + 0.5)
        # a block, its top falling towards the water
        a, b = x1 + 0.08, x1 + 0.62
        part = Module("block")
        part.prism([(0.0, 0.0), (0.54, 0.0), (0.54, 0.46), (0.0, 0.38)], -0.25, 0.25, "concrete")
        part.prism([(-0.02, 0.385), (0.56, 0.465), (0.56, 0.5), (-0.02, 0.42)], -0.26, 0.26, "grip")
        face = letters(str(LANES - i), 0.3, 0.3, 0.29, (0.95, 0.95, 0.93), (0.07, 0.22, 0.42))
        plate(part, face, -0.15, 0.06, 0.15, 0.36, ("north", 0.5425))
        plate(part, face, -0.13, 0.08, 0.13, 0.34, ("south", -LIP))
        part.solid(-0.26, 0.0, 0.0, 0.26, 0.56, 0.48)
        # it looks west, over the water
        lift(m, part, a, y, z, 3)
    # lines on floats between the lanes; the last metres have another colour
    level_ = z - WATER + 0.018
    for i in range(1, LANES):
        y = y0 + lane * i
        for a, b, key in ((x0 + 0.05, x0 + 5, "float.red"), (x0 + 5, x1 - 5, "float.blue"), (x1 - 5, x1 - 0.05, "float.red")):
            m.tube((a, y, level_), (b, y, level_), 0.05, key, sides=6)
        for x, s in ((x0, 1), (x1, -1)):
            m.box(min(x, x + s * 0.03), y - 0.03, z - WATER - 0.05, max(x, x + s * 0.03), y + 0.03, z - 0.02, "steel", "")
    # little flags over the water for who swims on their back
    for x in (x0 + 5, x1 - 5):
        a, b = y0 - 1.15, y1 + 1.15
        for y in (a, b):
            m.rod((x, y, z), "z", 0.05, 0.14, "cement", 12)
            m.tube((x, y, z), (x, y, z + 1.95), 0.022, "steel.white", sides=6)
            m.solid(x - 0.14, y - 0.14, z, x + 0.14, y + 0.14, z + 1.95)
        n = 34
        sag = lambda t: z + 1.92 - 0.22 * (1 - (2 * t - 1) ** 2)
        for i in range(n):
            p, q = i / n, (i + 1) / n
            m.tube((x, a + (b - a) * p, sag(p)), (x, a + (b - a) * q, sag(q)), 0.004, "paper", sides=3)
            t = (p + q) / 2
            c = [(x, a + (b - a) * p + 0.05, sag(p) - 0.004), (x, a + (b - a) * q - 0.05, sag(q) - 0.004), (x + pick.uniform(-0.05, 0.05), a + (b - a) * t, sag(t) - 0.24)]
            key = ("cloth.red", "lemon", "bin.blue", "paper")[i % 4]
            m._face(key, c, [(0, 1), (1, 1), (0.5, 0)])
            m._face(key, c[::-1], [(0.5, 0), (1, 1), (0, 1)])
    # the chair of who watches, under a parasol, in the middle of the south side
    part = Module("chair")
    for sx in (-0.42, 0.42):
        for sy in (-0.4, 0.4):
            part.tube((sx, sy, 0), (sx * 0.72, sy * 0.72, 1.5), 0.021, "steel.white", sides=6)
        for h in (0.45, 0.95):
            k = 1 - 0.28 * h / 1.5
            part.tube((sx * k, -0.4 * k, h), (sx * k, 0.4 * k, h), 0.013, "steel.white")
        part.tube((sx * 0.72, 0.29, 1.74), (sx * 0.72, -0.29, 1.74), 0.018, "steel.white", sides=6)
        for sy in (-0.29, 0.29):
            part.tube((sx * 0.72, sy, 1.5), (sx * 0.72, sy, 1.76 if sy > 0 else 2.15), 0.018, "steel.white", sides=6)
    for i in range(4):
        h = 0.3 + 0.3 * i
        k = 1 - 0.28 * h / 1.5
        part.box(-0.42 * k, 0.4 * k - 0.03, h - 0.012, 0.42 * k, 0.4 * k + 0.03, h + 0.012, "steel.white", "")
    part.slab(-0.32, -0.3, 1.5, 0.32, 0.32, 1.53, "bin.blue", 0.04)
    part.slab(-0.32, -0.31, 1.7, 0.32, -0.28, 2.1, "bin.blue", 0.0125)
    part.tube((0.36, -0.36, 0.0), (0.36, -0.36, 3.1), 0.018, "steel.white", sides=6)
    n = 8
    for i in range(n):
        p, q = ((0.36 + 1.15 * math.cos(math.tau * k / n), -0.36 + 1.15 * math.sin(math.tau * k / n), 2.72) for k in (i, i + 1))
        top = (0.36, -0.36, 3.12)
        key = "cloth.white" if i % 2 else "float.cloth"
        part._face(key, [p, q, top], [(0, 0), (1, 0), (0.5, 1)])
        part._face(key, [q, p, top], [(0, 0), (1, 0), (0.5, 1)])
    part.solid(-0.45, -0.45, 0, 0.45, 0.45, 2.1)
    lift(m, part, 16.0, 1.35, z, 0)
    # a canvas on a frame over benches, along the north
    a, b, c, e = 9.0, 16.2, 17.55, 19.55
    for x in (a, (a + b) / 2, b):
        for y in (c, e):
            m.tube((x, y, z), (x, y, z + 2.15), 0.024, "steel.white", sides=6)
            m.box(x - 0.09, y - 0.09, z, x + 0.09, y + 0.09, z + 0.02, "steel", "bottom")
            m.solid(x - 0.04, y - 0.04, z, x + 0.04, y + 0.04, z + 2.15)
        m.tube((x, c, z + 2.15), (x, (c + e) / 2, z + 2.6), 0.02, "steel.white", sides=6)
        m.tube((x, e, z + 2.15), (x, (c + e) / 2, z + 2.6), 0.02, "steel.white", sides=6)
    for y in (c, e):
        m.tube((a, y, z + 2.15), (b, y, z + 2.15), 0.02, "steel.white", sides=6)
    r, f, k = (c + e) / 2, z + 2.165, 0.2
    for p, q in ((c - k, r), (e + k, r)):
        low = z + 2.165 - 0.45 * k / (r - c)
        quad = [(a - 0.15, p, low), (b + 0.15, p, low), (b + 0.15, q, z + 2.62), (a - 0.15, q, z + 2.62)]
        quad = quad if p < q else [quad[1], quad[0], quad[3], quad[2]]
        uv = [(0, 0), (b - a, 0), (b - a, 1.1), (0, 1.1)]
        m._face("canvas", quad, uv)
        m._face("canvas", [(x, y, h - 0.004) for x, y, h in quad[::-1]], uv[::-1])
        lo, hi = sorted((p, p + (0.003 if p < q else -0.003)))
        m.box(a - 0.15, lo, low - 0.2, b + 0.15, hi, low, "canvas", "")
    for x in (9.3, 11.35, 13.4):
        part = Module("bench")
        bench(part, 0, 1.85, 0, "bin.blue")
        lift(m, part, x + 0.1, 19.0, z, 0)
    # towels and bottles that were left there
    m.slab(9.7, 18.86, z + 0.42, 10.25, 19.12, z + 0.47, "cloth.white", 0.04, yaw=(6, 10, 19))
    m.slab(12.0, 18.88, z + 0.42, 12.5, 19.14, z + 0.46, "quilt.blue", 0.04, yaw=(-8, 12.2, 19))
    m.slab(14.2, 18.8, z + 0.42, 14.7, 19.12, z + 0.68, "cloth.navy", 0.09, yaw=(4, 14.4, 19))
    for x, key in ((10.9, "bin.blue"), (11.08, "paper"), (13.7, "lemon")):
        m.rod((x, 18.98, z + 0.42), "z", 0.2, 0.033, key, 10)
        m.rod((x, 18.98, z + 0.62), "z", 0.025, 0.018, "paper", 8)
    # boards and floats to learn with, on a rack beside the showers
    x, y = 1.55, 1.2
    for yy in (y - 0.75, y, y + 0.75):
        for dx in (-0.22, 0.22):
            m.tube((x + dx, yy, z), (x + dx, yy, z + 1.15), 0.014, "steel.white")
        for h in (0.18, 0.68):
            m.tube((x - 0.22, yy, z + h), (x + 0.22, yy, z + h), 0.012, "steel.white")
    for h in (0.18, 0.68):
        for dx in (-0.2, 0.0, 0.2):
            m.tube((x + dx, y - 0.75, z + h), (x + dx, y + 0.75, z + h), 0.01, "steel.white")
        for i in range(17):
            yy = y - 0.68 + 0.084 * i
            if pick.random() < 0.9:
                m.slab(x - 0.17, yy, z + h + 0.012, x + 0.17, yy + 0.034, z + h + 0.40, pick.choice(("bin.blue", "bin.blue", "lemon", "cloth.red", "foam.green")), 0.016, yaw=(pick.uniform(-3, 3), x, yy))
    m.solid(x - 0.25, y - 0.8, z, x + 0.25, y + 0.8, z + 1.15)
    # a reel for the lines, on wheels
    part = Module("reel")
    for yy in (-0.75, 0.75):
        for dx in (-0.35, 0.35):
            part.tube((dx, yy, 0.08), (0, yy, 0.72), 0.02, "steel.white", sides=6)
            part.rod((dx, yy - 0.024, 0.06), "y", 0.048, 0.06, "black", 10)
        part.tube((-0.35, yy, 0.1), (0.35, yy, 0.1), 0.016, "steel.white")
        part.rod((0, yy - 0.012, 0.72), "y", 0.024, 0.46, "steel.white", 18)
    part.rod((0, -0.75, 0.72), "y", 1.5, 0.05, "steel", 10)
    for i in range(12):
        part.rod((0, -0.7 + 0.117 * i, 0.72), "y", 0.1, 0.3 - 0.02 * (i % 2), "float.blue" if i % 3 else "float.red", 14, caps=False)
    part.solid(-0.46, -0.8, 0, 0.46, 0.8, 1.2)
    lift(m, part, w - 1.0, 1.5, z, 0)
    # rings on the fence, a pole with a net, a hose on its reel
    for x in (7.5, 22.5):
        ring(m, (x, 0.06, z + 1.25), 0.3, 0.06)
    m.tube((24.2, 0.1, z + 1.5), (28.6, 0.1, z + 1.5), 0.016, "steel", sides=6)
    m.tube((28.6, 0.1, z + 1.5), (28.85, 0.1, z + 1.68), 0.01, "steel")
    m.tube((28.6, 0.1, z + 1.5), (28.85, 0.1, z + 1.32), 0.01, "steel")
    m.box(28.85, 0.07, z + 1.3, 28.87, 0.12, z + 1.7, "bin.blue", "")
    # what the day is like, by the house
    board = letters(TODAY, 1.1, 0.8, 0.105, (0.09, 0.10, 0.12), (0.92, 0.93, 0.92), 0.4, "pool.today")
    for yy in (4.0, 5.14):
        m.tube((0.62, yy, z), (0.62, yy, z + 1.75), 0.018, "steel.white", sides=6)
        m.tube((0.35, yy, z + 0.02), (0.95, yy, z + 0.02), 0.018, "steel.white", sides=6)
    m.box(0.605, 4.0, z + 0.95, 0.63, 5.14, z + 1.77, "alu", "")
    m._face(board, [(0.6325, 4.02, z + 0.96), (0.6325, 5.12, z + 0.96), (0.6325, 5.12, z + 1.76), (0.6325, 4.02, z + 1.76)], UV)
    m.solid(0.35, 3.95, z, 0.95, 5.2, z + 1.8)
    rules = letters(RULES, 1.9, 1.15, 0.12, (0.93, 0.95, 0.95), (0.06, 0.22, 0.40), 0.5, "pool.rules")
    m.box(18.2, d + 0.06, z + 0.62, 20.14, d + 0.1, z + 1.8, "steel.white", "")
    plate(m, rules, 18.22, z + 0.635, 20.12, z + 1.785, ("south", d + 0.0575))
    # a loudspeaker on a post, a box for what was found, a bucket
    m.tube((w - 0.25, d - 0.25, z), (w - 0.25, d - 0.25, z + 3.1), 0.035, "steel.white", sides=8)
    m.solid(w - 0.3, d - 0.3, z, w - 0.2, d - 0.2, z + 3.1)
    horn(m, (w - 0.3, d - 0.3, z + 2.95), 225)
    m.slab(20.9, 19.2, z, 21.4, 19.65, z + 0.4, "bin.blue", 0.04)
    m.solid(20.9, 19.2, z, 21.4, 19.65, z + 0.4)
    m.rod((21.8, 19.4, z), "z", 0.28, 0.15, "lemon", 14)
    m.tube((22.0, 19.35, z), (22.3, 19.85, z + 1.35), 0.012, "wood")
    m.slab(21.97, 19.1, z, 22.2, 19.45, z + 0.07, "bin.blue", 0.02)
    return m


TODAY = """ 7月12日  天気 晴
 気温    31 ℃
 水温    27 ℃
 残留塩素  0.6
 監視    体育科"""

RULES = """ プールのきまり
 1 準備運動をしっかりする
 2 シャワーを浴びてから入る
 3 プールサイドを走らない
 4 とびこみをしない
 5 気分が悪いときは すぐ先生へ"""


def ring(m, middle, radius, thick, sides=16):
    """A life ring that hangs on a wall and looks north: white, with red bands."""
    for i in range(sides):
        a, b = (math.tau * k / sides for k in (i, i + 1))
        key = "red" if i % 4 == 0 else "paper"
        cross = [(math.cos(t), math.sin(t)) for t in (0, math.tau / 6, math.tau / 3, math.pi, math.tau * 2 / 3, math.tau * 5 / 6)]
        for j in range(6):
            (p, q), (r, s) = cross[j], cross[(j + 1) % 6]
            at = lambda t, u, v: (middle[0] + (radius + thick * u) * math.cos(t), middle[1] + thick * v, middle[2] + (radius + thick * u) * math.sin(t))
            no = lambda t, u, v: (u * math.cos(t), v, u * math.sin(t))
            m._face(key, [at(b, p, q), at(a, p, q), at(a, r, s), at(b, r, s)], UV, [no(b, p, q), no(a, p, q), no(a, r, s), no(b, r, s)])


def horn(m, at, yaw):
    """A loudspeaker for outdoors."""
    turn = (yaw, at[0], at[1])
    x, y, z = at
    n, r0, r1 = 12, 0.05, 0.19
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    place = lambda a, r, t: (x + a * c - r * math.cos(t) * s, y + a * s + r * math.cos(t) * c, z + r * math.sin(t))
    for i in range(n):
        t, u = math.tau * i / n, math.tau * (i + 1) / n
        quad = [place(0.05, r0, t), place(0.05, r0, u), place(0.36, r1, u), place(0.36, r1, t)]
        m._face("steel.white", quad[::-1], UV)
        m._face("steel.desk", quad, UV)
    m.box(x - 0.1, y - 0.06, z - 0.06, x + 0.06, y + 0.06, z + 0.06, "steel.white", "", yaw=turn)


# --- the showers --------------------------------------------------------------------------------


@module("poolshower.shell")
def shower_shell():
    """Open towards the water."""
    m = Module("poolshower.shell")
    _, y, w, d = PLAN["shower"]
    doors = [(a + PLAN[room][1] - y, b + PLAN[room][1] - y, low, high) for room, (a, b, low, high) in TO_SHOWER.items()]
    hollow(m, w, d, HIGH, "tile.deck", {"west": doors}, ((2.0, "tile.pool"), (99.0, "plaster")), open_="east")
    for a, b, _, high in doors:
        swing_frame(m, "x", 0.0, a, b, high)
    # the last step to the deck: a grating over the drain
    level(m, "grate", w - 0.28, SKIN, w + OUT + 0.02, d - SKIN, LIP + 0.002)
    for y_ in (4.3, 8.7):
        m.box(w - 0.12, y_ - 0.06, 0, w, y_ + 0.06, HIGH, "concrete", "bottom top", solid=True, turn=True)
    # where the water of the showers goes
    for tap in TAPS:
        a, b = tap + HEADS[-1] - 0.45, tap + HEADS[0] + 0.35
        level(m, "grate", 1.35, a, 1.5, b, LIP)
    return m


@module("poolshower.fit")
def shower_fit():
    """Two rows of heads on a pipe, taps to rinse the eyes, rules, hooks, a rack for sandals."""
    m = Module("poolshower.fit")
    _, _, w, d = PLAN["shower"]
    s, pick = SKIN, random.Random(137)
    for tap in TAPS:
        a, b = tap + HEADS[-1] - 0.25, tap
        m.rod((s + 0.05, a, 2.05), "y", b - a, 0.021, "steel", 8)
        m.rod((s + 0.05, tap, 0.25), "z", 1.8, 0.021, "steel", 8)
        m.rod((s + 0.05, tap, 0.25), "x", 0.001, 0.04, "steel", 8)
        for h in HEADS:
            y = tap + h
            m.tube((s + 0.05, y, 2.05), (s + 0.3, y, 2.16), 0.012, "steel", sides=6)
            m.tube((s + 0.3, y, 2.16), (s + 0.42, y, 2.1), 0.012, "steel", sides=6)
            loft(m, [(s + 0.43, y, 0.018, 0.018, 2.12), (s + 0.45, y, 0.055, 0.055, 2.06), (s + 0.455, y, 0.055, 0.055, 2.045)][::-1], "steel", 12, 2.0)
            m.box(s, y - 0.02, 2.02, s + 0.05, y + 0.02, 2.08, "steel", "west")
        for y in (a + 0.5, b - 1.4):
            m.box(s, y - 0.12, 1.02, s + 0.1, y + 0.12, 1.035, "alu", "west")
            m.slab(s + 0.02, y - 0.05, 1.035, s + 0.08, y + 0.03, 1.06, "ceramic", 0.015)
    # a trough with taps that spout upwards, on the north wall
    x0, x1, n = 0.75, 3.0, d - s
    m.box(x0, n - 0.5, 0.0, x1, n, 0.62, "tile.pool", "bottom top north")
    m.box(x0 - 0.02, n - 0.54, 0.62, x1 + 0.02, n - 0.46, 0.8, "stone", "")
    for x in (x0 - 0.02, x1 - 0.06):
        m.box(x, n - 0.46, 0.62, x + 0.08, n, 0.8, "stone", "bottom")
    level(m, "stone", x0, n - 0.46, x1, n, 0.66)
    m.solid(x0 - 0.02, n - 0.54, 0, x1 + 0.02, n, 0.8)
    m.rod((x0 + 0.1, n - 0.06, 1.0), "x", x1 - x0 - 0.2, 0.018, "steel", 8)
    for i in range(5):
        x = x0 + 0.3 + 0.42 * i
        m.tube((x, n - 0.06, 1.0), (x, n - 0.2, 1.0), 0.012, "steel", sides=6)
        m.rod((x, n - 0.21, 0.94), "z", 0.1, 0.017, "alu", 8)
        for a in (-0.02, 0.02):
            m.rod((x + a, n - 0.21, 1.04), "z", 0.03, 0.01, "rubber", 6)
        m.box(x - 0.03, n - 0.24, 0.92, x + 0.03, n - 0.18, 0.94, "alu", "")
    m.box(x0 + 0.1, n - 0.012, 1.25, x1 - 0.1, n, 1.85, "alu", "north")
    m.box(x0 + 0.12, n - 0.016, 1.27, x1 - 0.12, n - 0.012, 1.83, "mirror", "north")
    # over the doors, and what to do first
    west = lambda room: (sum(TO_SHOWER[room][:2]) / 2 + PLAN[room][1] - PLAN["shower"][1])
    named(m, "男子更衣室", "x", s, 1, west("men"), DOOR + 0.1, 0.18, (0.93, 0.95, 0.96), (0.03, 0.09, 0.30))
    named(m, "女子更衣室", "x", s, 1, west("women"), DOOR + 0.1, 0.18, (0.96, 0.94, 0.94), (0.52, 0.04, 0.06))
    order = letters("シャワーを浴びてからプールへ", 2.9, 0.26, 0.19, (0.93, 0.95, 0.95), (0.06, 0.22, 0.40))
    m.box(0.35, s, 1.75, 3.27, s + 0.012, 2.03, "steel.white", "south")
    plate(m, order, 0.36, 1.76, 3.26, 2.02, ("north", s + 0.0145))
    # towels on hooks along the south wall, sandals on boards below
    m.box(0.4, s, 1.4, 3.2, s + 0.02, 1.48, "wood", "south")
    for i in range(9):
        x = 0.55 + 0.31 * i
        m.tube((x, s + 0.02, 1.43), (x, s + 0.09, 1.45), 0.006, "steel")
        if pick.random() < 0.55:
            key = pick.choice(("cloth.white", "quilt.blue", "quilt.pink", "lemon", "curtain.pale"))
            folds(m, (x + 0.09, s + 0.075), (x - 0.09, s + 0.075), 1.43 - pick.uniform(0.5, 0.75), 1.44, key, pick, 0.05, 0.018)
    duckboard(m, 0.35, 3.25, s + 0.05, s + 0.5)
    for i in range(6):
        if i != 3:
            x = 0.62 + 0.44 * i
            for a in (-0.055, 0.055):
                sandal(m, x + a, s + 0.28 + pick.uniform(-0.03, 0.03), 0.048, 90 + pick.uniform(-14, 14), ("bin.blue", "cloth.navy", "red")[i % 3])
    return m


def sandal(m, x, y, z, yaw, key):
    turn = (yaw, x, y)
    m.slab(x - 0.13, y - 0.045, z, x + 0.13, y + 0.045, z + 0.022, key, 0.03, yaw=turn)
    m.box(x - 0.07, y - 0.047, z + 0.022, x + 0.03, y + 0.047, z + 0.055, key, "bottom", yaw=turn)


@module("poolshower.stream")
def shower_stream():
    """What falls from the heads of a row while its valve is open; in the space of the valve."""
    m = Module("poolshower.stream")
    out, top, foot = -(0.45), 0.95, -1.09
    for h in HEADS:
        # Three sheets through each other for the jets, wider at the foot.
        for k in range(3):
            a = math.pi * k / 3 + 0.3
            c, s = math.cos(a), math.sin(a)
            quad = [(h - c * 0.17, out - s * 0.17, foot), (h + c * 0.17, out + s * 0.17, foot), (h + c * 0.045, out + s * 0.045, top), (h - c * 0.045, out - s * 0.045, top)]
            u = 0.37 * k + h
            uv = [(u, 0), (u + 0.34, 0), (u + 0.34, top - foot), (u, top - foot)]
            m._face("glass", quad, uv)
            m._face("glass", quad[::-1], uv[::-1])
    a, b = HEADS[-1] - 0.42, HEADS[0] + 0.42
    m._face("glass", [(a, out - 0.45, foot), (b, out - 0.45, foot), (b, out + 0.33, foot), (a, out + 0.33, foot)], [(a, 0), (b, 0), (b, 0.78), (a, 0.78)])
    return m


@module("valve.wheel")
def valve_wheel():
    """A hand wheel on a pipe; faces south, its origin the middle of its back."""
    m = Module("valve.wheel")
    m.rod((0, -0.09, 0), "y", 0.09, 0.028, "brass", 8)
    m.rod((0, -0.13, 0), "y", 0.05, 0.012, "steel", 6)
    n = 10
    at = [(0.062 * math.cos(math.tau * i / n), 0.062 * math.sin(math.tau * i / n)) for i in range(n + 1)]
    for (a, b), (c, d) in zip(at, at[1:]):
        m.tube((a, -0.13, b), (c, -0.13, d), 0.011, "bin.blue", sides=5)
    for i in range(3):
        a = math.tau * i / 3
        m.tube((0, -0.13, 0), (0.06 * math.cos(a), -0.13, 0.06 * math.sin(a)), 0.007, "bin.blue")
    return m


# --- changing rooms -----------------------------------------------------------------------------


def changing_shell(name, room):
    m = Module(name)
    _, _, w, d = PLAN[room]
    a, b, _, high = INTO
    hollow(m, w, d, HIGH, "tile.deck", {"west": [INTO, *LIGHTS], "east": [TO_SHOWER[room]]}, ((1.2, "tile.pool"), (99.0, "plaster")), outer="west")
    for hole in LIGHTS:
        glazed(m, "x", -0.1, -1, hole, 2, glass="glass.frost")
    swing_frame(m, "x", 0.0, a, b, high, OUT)
    return m


def cubbies(m, long, columns, rows, pick):
    """Open shelves along x against y = 0, looking south, with baskets in some places."""
    deep, low, cell = 0.42, 0.12, 0.36
    top = low + rows * cell
    for i in range(columns + 1):
        x = (long - 0.018) * i / columns
        m.box(x, -deep, 0, x + 0.018, 0, top, "wood", "bottom north", turn=True)
    for k in range(rows + 1):
        m.box(0, -deep + 0.002, low + cell * k - 0.018, long, 0, low + cell * k, "wood", "north")
    m.box(0, -0.006, low, long, -0.001, top, "wood", "north top bottom east west")
    wide = long / columns
    for i in range(columns):
        for k in range(rows):
            what, x, z = pick.random(), wide * i + 0.03, low + cell * k
            if what < 0.55:
                basket(m, x, -deep + 0.03, z, x + wide - 0.045, -0.05, 0.17, pick)
            elif what < 0.68:
                m.slab(x + 0.03, -deep + 0.06, z, x + wide - 0.1, -0.1, z + pick.uniform(0.16, 0.25), pick.choice(("cloth.navy", "cloth.red", "bin.blue", "black")), 0.06, yaw=(pick.uniform(-6, 6), x + wide / 2, -0.2))
    m.solid(0, -deep, 0, long, 0, top)


def basket(m, x0, y0, z, x1, y1, high, pick):
    """Of plastic; in some lie clothes."""
    key = pick.choice(("bin.blue", "bin.blue", "foam.green", "lemon"))
    m.box(x0, y0, z, x1, y1, z + high, key, "top bottom")
    m._face(key, [(x0 + 0.004, y0 + 0.004, z + high * 0.45), (x1 - 0.004, y0 + 0.004, z + high * 0.45), (x1 - 0.004, y1 - 0.004, z + high * 0.45), (x0 + 0.004, y1 - 0.004, z + high * 0.45)], UV)
    m.inside(x0 + 0.004, y0 + 0.004, z + high * 0.45, x1 - 0.004, y1 - 0.004, z + high, key)
    if pick.random() < 0.7:
        m.slab(x0 + 0.03, y0 + 0.03, z + high * 0.45, x1 - 0.03, y1 - 0.03, z + high * pick.uniform(0.8, 1.1), pick.choice(("cloth.white", "cloth.white", "cloth.navy", "quilt.blue")), 0.05, yaw=(pick.uniform(-7, 7), (x0 + x1) / 2, (y0 + y1) / 2))


def changing_fit(name, room, panel, seed):
    """Shelves on two walls, benches on boards that let the water through, a curtain at the doors."""
    m = Module(name)
    _, _, w, d = PLAN[room]
    pick, e = random.Random(seed), w - SKIN
    # shelves on the north and the south wall
    part = Module("north")
    cubbies(part, 3.9, 9, 4, pick)
    put(m, part, 0.45, d - SKIN, 0)
    part = Module("south")
    cubbies(part, 3.9, 9, 4, pick)
    put(m, part, 4.35, SKIN, 2)
    # hooks between the windows and the door, benches in the middle, boards below them
    a, b = TO_SHOWER[room][:2]
    south, north = 1.05, d - 1.05
    lanes = ((1.35, 2.35), (4.05, 5.05)) if room == "men" else ((1.75, 2.45), (4.05, 5.05))
    for y0, y1 in lanes:
        duckboard(m, 1.1, 3.6, y0 - 0.2, y1 + 0.1)
        part = Module("bench")
        bench(part, 0, 2.2, 0, "bin.blue")
        lift(m, part, 1.25, (y0 + y1) / 2, 0.048, 0)
    # what somebody forgot
    y = sum(lanes[0]) / 2
    m.slab(1.5, y - 0.12, 0.468, 1.95, y + 0.12, 0.51, "quilt.blue" if room == "men" else "quilt.pink", 0.04, yaw=(9, 1.7, y))
    m.rod((2.9, y + 0.02, 0.468), "z", 0.2, 0.033, "paper", 10)
    y = sum(lanes[1]) / 2
    for s in (-0.035, 0.035):
        m.rod((2.2 + s, y - 0.04, 0.475), "z", 0.018, 0.028, "black", 10)
    m.ball((2.65, y, 0.468), 0.1, "cloth.navy" if room == "men" else "cloth.red", 10, 6, 0.55)
    # basins and a mirror on the wall towards the showers
    part = Module("basins")
    basins(part, 0, 1.7, 0, -1)
    put(m, part, e, 1.9 if room == "men" else 3.1, 0)
    # curtains before both doors
    c0, c1 = INTO[0] - 0.25, INTO[1] + 0.25
    m.tube((0.95, c0, 2.1), (0.95, c1, 2.1), 0.013, "alu")
    for yy in (c0, c1):
        m.tube((0.95, yy, 2.1), (0.95, yy, HIGH), 0.01, "alu")
    folds(m, (0.95, c0 + 0.02), (0.95, c0 + 0.52), 0.35, 2.09, panel, pick, 0.07, 0.04)
    # notices, a clock, a fan, a mop
    m.print("notice.heat", (0.0225, 3.75, 1.3), 0.3, "east", tilt=pick.uniform(-1, 1))
    clock = Module("clock")
    wall_clock(clock, 0, 0, 2.28)
    put(m, clock, 2.4, d - SKIN, 3)
    named(m, "忘れ物はありませんか", "x", e, -1, (a + b) / 2, DOOR + 0.08, 0.13)
    x, y = 0.3, 0.75 if room == "women" else d - 0.75
    m.slab(x - 0.14, y - 0.18, 0, x + 0.14, y + 0.18, 0.3, "lemon", 0.04)
    m.tube((x, y, 0.1), (x - 0.18, y + 0.1, 1.3), 0.012, "wood")
    m.contact(0.03, 0.08, w - 0.1, d - 0.1, 0.0025, 1024, strength=0.75)
    return m


module("poolmen.shell")(lambda: changing_shell("poolmen.shell", "men"))
module("poolwomen.shell")(lambda: changing_shell("poolwomen.shell", "women"))
module("poolmen.fit")(lambda: changing_fit("poolmen.fit", "men", "panel.men", 139))
module("poolwomen.fit")(lambda: changing_fit("poolwomen.fit", "women", "panel.women", 149))


# --- the room of the filters --------------------------------------------------------------------


@module("poolplant.shell")
def plant_shell():
    m = Module("poolplant.shell")
    _, _, w, d = PLAN["plant"]
    west = [(a + 0.6, b + 0.6, c, e) for a, b, c, e in LOUVRES]
    hollow(m, w, d, TOP, "cement", {"south": [PLANT_DOOR, *LOUVRES], "west": west}, ((1.1, "paint.grey"), (99.0, "concrete")), outer="south west", ceiling="concrete")
    swing_frame(m, "y", 0.0, PLANT_DOOR[0], PLANT_DOOR[1], DOOR, OUT)
    m.solid(PLANT_DOOR[0], -OUT, -0.2, PLANT_DOOR[1], 0.02, 0.0)
    level(m, "terrazzo", PLANT_DOOR[0], -OUT, PLANT_DOOR[1], 0.0, 0.002)
    for plane, holes in (("y", LOUVRES), ("x", west)):
        for a, b, low, high in holes:
            n = 9
            for i in range(n):
                z = low + (high - low) * (i + 0.5) / n
                quad = [(a, -0.16, z - 0.045), (b, -0.16, z - 0.045), (b, -0.06, z + 0.045), (a, -0.06, z + 0.045)]
                quad = quad if plane == "y" else [(y, x, h) for x, y, h in quad[::-1]]
                uv = [(a, 0), (b, 0), (b, 0.13), (a, 0.13)]
                m._face("steel.white", quad, uv)
                m._face("steel.white", [(x, y, h - 0.004) for x, y, h in quad[::-1]], uv[::-1])
            m.solid(*((a, -0.16, low, b, -0.04, high) if plane == "y" else (-0.16, a, low, -0.04, b, high)))
    # a gutter in the floor with its grating, and the lid of the pit
    level(m, "grate", 0.4, 2.62, 8.0, 2.82, LIP + 0.002, turn=True)
    m.box(6.7, 4.4, 0, 7.7, 5.4, 0.012, "steel", "bottom")
    for x in (6.85, 7.45):
        m.box(x, 4.87, 0.012, x + 0.1, 4.93, 0.02, "black", "bottom")
    return m


def pipe(m, points, radius, key, sides=10):
    """Through several points, with a flange at each bend."""
    for a, b in zip(points, points[1:]):
        m.tube(a, b, radius, key, sides=sides)
    for p in points[1:-1]:
        m.ball(p, radius * 1.28, key, 10, 6)


def flange(m, at, axis, radius, key="steel"):
    p = list(at)
    p["xyz".index(axis)] -= 0.015
    m.rod(tuple(p), axis, 0.03, radius * 1.7, key, 12)


def tank(m, x, y, key, number):
    """A filter: a steel vessel on feet, with its manhole, gauge and plate."""
    r = 0.68
    for i in range(4):
        a = math.pi / 4 + math.pi / 2 * i
        cx, cy = x + 0.52 * math.cos(a), y + 0.52 * math.sin(a)
        m.box(cx - 0.05, cy - 0.05, 0, cx + 0.05, cy + 0.05, 0.5, "steel.desk", "bottom top", turn=True)
    body = [(x, y, 0.12, 0.12, 0.27), (x, y, 0.42, 0.42, 0.32), (x, y, 0.61, 0.61, 0.43), (x, y, r, r, 0.6), (x, y, r, r, 2.0), (x, y, 0.61, 0.61, 2.17), (x, y, 0.42, 0.42, 2.28), (x, y, 0.12, 0.12, 2.33)]
    loft(m, body, key, 24, 2.0, key)
    for h in (0.62, 1.98):
        loft(m, [(x, y, r + 0.02, r + 0.02, h - 0.02), (x, y, r + 0.02, r + 0.02, h + 0.02), (x, y, r - 0.01, r - 0.01, h + 0.02)], key, 24, 2.0)
    # the manhole looks south
    m.rod((x, y - r - 0.1, 1.0), "y", 0.14, 0.2, key, 16)
    m.rod((x, y - r - 0.13, 1.0), "y", 0.035, 0.25, key, 16)
    for i in range(8):
        a = math.tau * i / 8
        m.rod((x + 0.215 * math.cos(a), y - r - 0.15, 1.0 + 0.215 * math.sin(a)), "y", 0.03, 0.014, "steel", 6)
    gauge(m, x + 0.18, y - r - 0.02, 1.72)
    plate(m, letters("ろ過機 " + number, 0.5, 0.15, 0.12, (0.94, 0.95, 0.95), (0.06, 0.22, 0.40)), x - 0.42, 1.5, x + 0.08, 1.65, ("south", y - r - 0.004))
    m.solid(x - 0.6, y - 0.6, 0, x + 0.6, y + 0.6, 2.33)


def gauge(m, x, y, z):
    """Looks south."""
    m.rod((x, y, z), "y", 0.06, 0.012, "brass", 6)
    m.rod((x, y - 0.03, z), "y", 0.035, 0.06, "steel", 14)
    m._face("paper", [(x + 0.05 * math.cos(-math.tau * i / 14), y - 0.0325, z - 0.05 * math.sin(-math.tau * i / 14)) for i in range(14)][::-1], [(0.05 * math.cos(math.tau * i / 14), 0.05 * math.sin(math.tau * i / 14)) for i in range(14)])
    m.box(x - 0.002, y - 0.036, z - 0.005, x + 0.002, y - 0.034, z + 0.036, "red", "north", yaw=None)


def wheel(m, x, y, z, key="red", r=0.09):
    """A valve on a pipe that runs level, its wheel on top."""
    m.rod((x, y, z), "z", 0.2, 0.014, "steel", 6)
    m.rod((x, y, z - 0.07), "z", 0.14, 0.075, "steel.desk", 10)
    n = 10
    at = [(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n), z + 0.2) for i in range(n + 1)]
    for a, b in zip(at, at[1:]):
        m.tube(a, b, 0.01, key, sides=5)
    for i in range(3):
        a = math.tau * i / 3
        m.tube((x, y, z + 0.2), (x + r * math.cos(a), y + r * math.sin(a), z + 0.2), 0.007, key)


def pump(m, x, y):
    """On its plinth, the motor to the west."""
    m.box(x - 0.55, y - 0.24, 0, x + 0.45, y + 0.24, 0.14, "cement", "bottom")
    m.box(x - 0.46, y - 0.13, 0.14, x + 0.3, y + 0.13, 0.18, "steel.desk", "bottom")
    m.rod((x - 0.45, y, 0.36), "x", 0.42, 0.13, "paint.green", 16)
    for i in range(7):
        m.rod((x - 0.4 + 0.05 * i, y, 0.36), "x", 0.012, 0.143, "paint.green", 16)
    m.rod((x - 0.5, y, 0.36), "x", 0.06, 0.12, "black", 14)
    m.box(x - 0.33, y - 0.07, 0.48, x - 0.17, y + 0.07, 0.55, "paint.green", "bottom")
    m.rod((x - 0.03, y, 0.36), "x", 0.12, 0.035, "steel", 8)
    m.rod((x + 0.09, y, 0.36), "x", 0.14, 0.19, "bin.blue", 18)
    m.rod((x + 0.23, y, 0.36), "x", 0.12, 0.075, "bin.blue", 12)
    flange(m, (x + 0.35, y, 0.36), "x", 0.07)
    m.rod((x + 0.16, y, 0.5), "z", 0.14, 0.06, "bin.blue", 12)
    flange(m, (x + 0.16, y, 0.64), "z", 0.06)
    m.solid(x - 0.55, y - 0.24, 0, x + 0.45, y + 0.24, 0.62)


@module("poolplant.fit")
def plant_fit():
    """Two filters, two pumps, the pipes between them, tanks of chlorine, switches, sacks, a log."""
    m = Module("poolplant.fit")
    _, _, w, d = PLAN["plant"]
    pick, north, east = random.Random(151), d - SKIN, w - SKIN
    tank(m, 1.3, 5.7, "tank.blue", "1")
    tank(m, 3.2, 5.7, "tank.blue", "2")
    pump(m, 1.4, 3.6)
    pump(m, 3.3, 3.6)
    # from the pool through the strainers and the pumps, up, along and into the filters
    blue, green = "pipe.blue", "paint.green"
    for x in (1.4, 3.3):
        pipe(m, [(x + 0.16, 3.6, 0.65), (x + 0.16, 3.6, 2.75), (x + 0.16, 4.35, 2.75)], 0.055, blue)
        wheel(m, x + 0.16, 4.1, 2.8)
        flange(m, (x + 0.16, 3.6, 1.5), "z", 0.055)
        gauge(m, x + 0.16, 3.53, 1.2)
        pipe(m, [(x + 0.38, 3.6, 0.36), (x + 0.75, 3.6, 0.36), (x + 0.75, 3.6, 0.28), (x + 0.75, 3.15, 0.28)], 0.065, green)
        # the strainer, with a lid that is screwed down
        m.rod((x + 0.75, 3.15, 0.0), "z", 0.58, 0.16, "steel.desk", 16)
        m.rod((x + 0.75, 3.15, 0.58), "z", 0.03, 0.2, "steel", 16)
        m.solid(x + 0.58, 2.98, 0, x + 0.92, 3.32, 0.62)
    pipe(m, [(0.45, 4.35, 2.75), (5.0, 4.35, 2.75), (5.0, 4.35, 3.3), (east + 0.05, 4.35, 3.3)], 0.065, blue)
    for x in (1.3, 3.2):
        pipe(m, [(x - 0.25, 4.35, 2.75), (x - 0.25, 5.7, 2.75), (x, 5.7, 2.75), (x, 5.7, 2.32)], 0.055, blue)
        flange(m, (x, 5.7, 2.5), "z", 0.055)
        pipe(m, [(x, 5.7, 0.28), (x, 5.7, 0.18), (x, 6.62, 0.18)], 0.055, green)
    pipe(m, [(0.7, 6.62, 0.18), (5.3, 6.62, 0.18), (5.3, 6.62, 1.6), (east + 0.05, 6.62, 1.6)], 0.065, green)
    wheel(m, 4.75, 6.62, 0.24, "bin.blue")
    flange(m, (6.4, 6.62, 1.6), "x", 0.065)
    for x in (2.25, 4.4):
        m.tube((x, 4.35, 2.82), (x, 4.35, TOP), 0.01, "steel")
    for x, y, z, text, to in ((2.45, 4.35, 2.75, "プールより →", blue), (6.9, 6.62, 1.6, "プールへ →", green)):
        face = letters(text, 0.62, 0.11, 0.085, (0.94, 0.95, 0.95), (0.05, 0.05, 0.06))
        plate(m, face, x - 0.31, z - 0.055, x + 0.31, z + 0.055, ("south", y - 0.078))
    # chlorine: two tanks in a tray, small pumps, thin hoses, a warning
    m.box(6.1, 6.0 - 0.75, 0, 6.12, 6.35, 0.16, "bin.blue", "bottom")
    m.box(8.28, 6.0 - 0.75, 0, 8.3, 6.35, 0.16, "bin.blue", "bottom")
    m.box(6.12, 5.25, 0, 8.28, 5.27, 0.16, "bin.blue", "bottom east west")
    m.box(6.12, 6.33, 0, 8.28, 6.35, 0.16, "bin.blue", "bottom east west")
    level(m, "bin.blue", 6.12, 5.27, 8.28, 6.33, 0.006)
    for x, key in ((6.68, "tank.yellow"), (7.72, "tank.yellow")):
        loft(m, [(x, 5.8, 0.4, 0.4, 0.01), (x, 5.8, 0.42, 0.42, 0.05), (x, 5.8, 0.42, 0.42, 0.95), (x, 5.8, 0.39, 0.39, 1.02), (x, 5.8, 0.18, 0.18, 1.07)], key, 22, 2.0, key)
        m.rod((x, 5.8, 1.07), "z", 0.05, 0.14, "red", 16)
        for h in (0.35, 0.65):
            loft(m, [(x, 5.8, 0.42, 0.42, h - 0.03), (x, 5.8, 0.437, 0.437, h - 0.015), (x, 5.8, 0.437, 0.437, h + 0.015), (x, 5.8, 0.42, 0.42, h + 0.03)], key, 22, 2.0)
        m.box(x - 0.1, 5.98, 1.05, x + 0.1, 6.16, 1.24, "steel.white", "bottom")
        m.rod((x, 5.96, 1.15), "y", 0.03, 0.045, "black", 10)
        pipe(m, [(x + 0.05, 6.1, 1.24), (x + 0.05, 6.1, 1.5), (x + 0.05, 6.62, 1.6)], 0.009, "paper", 5)
        m.box(x - 0.2, 5.355, 0.42, x + 0.2, 5.375, 0.66, "paper", "north")
        face = letters("次亜塩素酸\nナトリウム", 0.36, 0.2, 0.07, (0.65, 0.08, 0.06), (0.95, 0.95, 0.92), 0.6, "chlorine")
        plate(m, face, x - 0.18, 0.44, x + 0.18, 0.64, ("south", 5.352))
    m.solid(6.1, 5.25, 0, 8.3, 6.35, 1.2)
    # the board with the switches, on the east wall
    a, b = 2.9, 3.9
    m.box(east - 0.28, a, 0.75, east, b, 2.05, "steel.white", "east", solid=True)
    m.box(east - 0.292, a + 0.03, 0.78, east - 0.28, b - 0.03, 2.02, "steel.white", "east")
    m.box(east - 0.31, a + 0.07, 1.35, east - 0.292, a + 0.1, 1.47, "black", "east")
    for i, key in enumerate(("red", "paint.green", "red", "paint.green", "lemon")):
        yy = a + 0.18 + 0.15 * i
        m.rod((east - 0.31, yy, 1.78), "x", 0.02, 0.024, key, 10)
        m.rod((east - 0.315, yy, 1.62), "x", 0.025, 0.02, "black", 8)
        m.box(east - 0.2945, yy - 0.045, 1.84, east - 0.292, yy + 0.045, 1.87, "paper", "east")
    for yy in (a + 0.3, a + 0.65):
        m.box(east - 0.3, yy - 0.08, 1.12, east - 0.292, yy + 0.08, 1.28, "black", "east")
        m.box(east - 0.302, yy - 0.07, 1.14, east - 0.3, yy + 0.07, 1.26, "paper", "east")
    for yy in (a + 0.25, a + 0.5, a + 0.75):
        m.rod((east - 0.14, yy, 2.05), "z", TOP - 2.05, 0.018, "steel", 6, caps=False)
    named(m, "ろ過機制御盤", "x", east - 0.28, -1, (a + b) / 2, 2.07, 0.11)
    # a desk with the log, a chair, a lamp of the caretaker's, a calendar
    x0, y0 = 7.45, 0.55
    m.box(x0, y0, 0.68, east, y0 + 1.15, 0.71, "steel.desk", "")
    for yy in (y0 + 0.02, y0 + 1.1):
        m.box(x0 + 0.03, yy, 0, east - 0.03, yy + 0.03, 0.68, "steel.desk", "bottom top")
    m.solid(x0, y0, 0, east, y0 + 1.15, 0.71)
    m.print("notebook", (7.95, y0 + 0.45, 0.7135), 0.24, "up", tilt=6)
    m.rod((8.15, y0 + 0.9, 0.71), "z", 0.1, 0.04, "ceramic", 12)
    m.tube((7.75, y0 + 0.7, 0.717), (7.87, y0 + 0.78, 0.717), 0.004, "red")
    folding_chair(m, 7.05, y0 + 0.6, 180)
    m.box(east - 0.012, y0 + 0.2, 1.3, east, y0 + 0.8, 2.0, "paper", "east")
    log = letters(LOG, 0.56, 0.66, 0.062, (0.1, 0.12, 0.2), (0.93, 0.93, 0.9), 0.8, "pool.log")
    m._face(log, [(east - 0.0145, y0 + 0.78, 1.32), (east - 0.0145, y0 + 0.22, 1.32), (east - 0.0145, y0 + 0.22, 1.98), (east - 0.0145, y0 + 0.78, 1.98)], UV)
    # sacks of sand on a pallet, buckets, a brush, a hose in a coil
    x, y = 0.95, 1.25
    m.box(x - 0.55, y - 0.5, 0, x + 0.55, y + 0.5, 0.11, "wood", "bottom")
    for k in range(4):
        for i in range(2):
            c = x - 0.27 + 0.54 * i + pick.uniform(-0.02, 0.02)
            m.slab(c - 0.26, y - 0.44, 0.11 + 0.13 * k, c + 0.26, y + 0.42, 0.235 + 0.13 * k, "canvas" if (i + k) % 3 else "paper", 0.09, yaw=(pick.uniform(-3, 3), c, y))
    m.solid(x - 0.55, y - 0.5, 0, x + 0.55, y + 0.5, 0.63)
    for x, y, key in ((2.1, 0.45, "bin.blue"), (2.5, 0.42, "lemon"), (2.3, 0.8, "bin.blue")):
        loft(m, [(x, y, 0.11, 0.11, 0), (x, y, 0.145, 0.145, 0.28), (x, y, 0.13, 0.13, 0.28), (x, y, 0.105, 0.105, 0.06)], key, 14, 2.0, key)
    m.solid(1.95, 0.27, 0, 2.65, 0.95, 0.28)
    for i in range(3):
        for k in range(16):
            a, b = (math.tau * (k + s) / 16 for s in (0, 1))
            r = 0.3 - 0.04 * i
            m.tube((4.6 + r * math.cos(a), 0.62 + r * math.sin(a), 0.02 + 0.035 * i), (4.6 + r * math.cos(b), 0.62 + r * math.sin(b), 0.02 + 0.035 * i), 0.018, "foam.green", sides=5)
    for x, tilt in ((5.4, 0.12), (5.62, 0.05)):
        m.tube((x, 0.3, 0.05), (x + tilt, 0.05, 1.5), 0.013, "wood", sides=5)
        m.box(x - 0.14, 0.26, 0, x + 0.14, 0.33, 0.07, "bin.blue", "")
    # a shelf over the sacks with tins and tools
    m.box(0.02, 0.35, 1.55, 0.32, 2.3, 1.575, "wood", "west")
    for y in (0.6, 2.0):
        m.box(0.02, y, 1.35, 0.3, y + 0.03, 1.55, "steel", "west")
    y = 0.42
    while y < 2.15:
        r, key = pick.uniform(0.05, 0.085), pick.choice(("red", "steel", "bin.blue", "lemon", "paint.green"))
        m.rod((0.17, y + r, 1.575), "z", pick.uniform(0.1, 0.22), r, key, 12)
        y += 2 * r + pick.uniform(0.02, 0.12)
    warn = letters("関係者以外立入禁止", 1.2, 0.2, 0.12, (0.95, 0.95, 0.93), (0.60, 0.07, 0.05))
    m.box(4.55, 0.02, 1.62, 5.79, 0.032, 1.86, "steel.white", "south")
    plate(m, warn, 4.57, 1.64, 5.77, 1.84, ("north", 0.0345))
    m.contact(0.03, 0.03, w - 0.1, d - 0.1, 0.0025, 1024, strength=0.75)
    return m


LOG = """ ろ過機 点検表 7月
  8日 0.18MPa 0.6
  9日 0.19MPa 0.5
 10日 0.20MPa 0.6
 11日 逆洗 済 0.7
 12日 0.17MPa 0.6"""


# --- lamps --------------------------------------------------------------------------------------

SHOWER_LAMPS = [(1.9, y) for y in (2.2, 6.5, 10.8)]
ROOM_LAMPS = [(1.7, 1.9), (3.4, 4.6)]
PLANT_LAMPS = [(2.3, 2.2), (6.2, 3.4)]
