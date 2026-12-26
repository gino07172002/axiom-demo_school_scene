"""The rooms around the hall of the gymnasium (gym.py): store, changing rooms, club room, entrance,
the hall to the covered way, that way itself, and the building from outside."""
import math
import random

from admin import UV, duckboard, folds, framed, notice_board, plant, trophies, umbrellas
from gym import (
    DOOR, EAVE, ESCAPE, GALLERY, HIGH, LIP, LONG, LOW, OUT, PLAN, RIDGE, SKIN, TO_ANNEX, TO_ENTRANCE, TO_HALL, TO_STORE, VENTS, WIDE, _flat, ball, bar, floor, glazed, level, named, swing_frame, wall,
)
from office import folding_chair, rack
from parts import BAY, STOREY, letters, loft, module, plate, wall_clock
from shapes import Module, _turner
from special import put

# Windows and doors in the outer walls, along the wall and in the space of the building.
WEST_DOORS = {"entrance": (4.98, 6.78, 0.0, 2.12), "hall": (36.98, 38.78, 0.0, 2.12)}
WEST_WINDOWS = {
    "entrance": [(1.2, 3.9, 0.9, 2.3)], "men": [(8.4, 10.6, 1.9, 2.6), (11.4, 13.6, 1.9, 2.6)], "women": [(15.4, 17.6, 1.9, 2.6), (18.4, 20.6, 1.9, 2.6)],
    "club-1": [(23.0, 26.0, 1.0, 2.4)], "club-2": [(29.0, 32.0, 1.0, 2.4)],
}
SOUTH_WINDOWS = {"entrance": [(1.0, 4.4, 0.9, 2.3), (5.4, 8.8, 0.9, 2.3)], "store": [(16.0, 19.4, 2.0, 2.6), (21.5, 24.9, 2.0, 2.6), (27.0, 30.4, 2.0, 2.6)]}
TILE = ((1.8, "tile.wall"), (99.0, "plaster"))


def there(hole, room, along):
    """A hole of the building in the space of a room; `along`: 0 for one along x, 1 along y."""
    at = PLAN[room][along]
    return (hole[0] - at, hole[1] - at, *hole[2:])


def hollow(m, room, ground, holes, bands, ceiling="ceiling.board", outer="", skirting="rubber"):
    """Floor, ceiling and the four walls of a room as seen from within. `holes`: by side; `outer`: the
    sides behind which is the weather."""
    _, _, w, d = PLAN[room]
    floor(m, ground, w, d)
    inner = {side: 0.02 if side in outer else SKIN for side in ("west", "east", "south", "north")}
    x0, x1, y0, y1 = inner["west"], w - inner["east"], inner["south"], d - inner["north"]
    level(m, ceiling, x0, y0, x1, y1, LOW, up=False)
    for side, front, back, a, b in (("west", x0, 0.0, y0, y1), ("east", x1, w, y0, y1), ("south", y0, 0.0, x0, x1), ("north", y1, d, x0, x1)):
        plane, cut = "x" if side in ("west", "east") else "y", holes.get(side, [])
        wall(m, plane, front, back, a, b, 0, LOW, cut, bands)
        run = a
        for s, t in [*sorted(h[:2] for h in cut if h[2] < 0.05), (b, b)]:
            if s - run > 0.02:
                lo, hi = sorted((front, front + (0.012 if front > back else -0.012)))
                m.box(*((lo, run, 0, hi, s, 0.09) if plane == "x" else (run, lo, 0, s, hi, 0.09)), skirting, "bottom")
            run = t


# --- entrance -----------------------------------------------------------------------------------


@module("gymhall.shell")
def gymhall_shell():
    m = Module("gymhall.shell")
    _, _, w, d = PLAN["entrance"]
    into = there((TO_ENTRANCE[0] + 6.0, TO_ENTRANCE[1] + 6.0, 0.0, DOOR), "entrance", 0)
    door, light = there(WEST_DOORS["entrance"], "entrance", 1), WEST_WINDOWS["entrance"]
    hollow(m, "entrance", "floor.pale", {"north": [into], "west": [door, *light], "south": SOUTH_WINDOWS["entrance"]}, ((1.0, "panel.wood"), (99.0, "plaster")), outer="west south", skirting="wood.dark")
    # where shoes come off
    level(m, "tile.porch", 0.02, 4.3, 2.6, 7.42, 0.004)
    m.box(2.6, 4.3, 0, 2.66, 7.42, 0.012, "alu", "bottom")
    m.box(0.02, 4.24, 0, 2.66, 4.3, 0.012, "alu", "bottom")
    for hole in light:
        glazed(m, "x", -0.1, -1, hole, 3)
    for hole in SOUTH_WINDOWS["entrance"]:
        glazed(m, "y", -0.1, -1, hole, 4)
        m.box(hole[0], -0.06, hole[2] - 0.04, hole[1], 0.05, hole[2] + LIP, "wood", "")
    frame_out(m, door)
    return m


def frame_out(m, hole):
    """Aluminium around a pair of glazed doors in the west wall."""
    a, b, _, high = hole
    for y in (a - 0.05 + LIP, b - LIP):
        m.box(-0.14, y, 0.008, -0.04, y + 0.05, high + 0.05, "alu", "bottom")
    m.box(-0.14, a, high - LIP, -0.04, b, high + 0.05, "alu", "north south")
    m.box(-OUT, a, 0, 0.02, b, 0.008, "terrazzo", "bottom")
    m.solid(-OUT, a, -0.2, 0.02, b, 0.008)


@module("gymhall.fit")
def gymhall_fit():
    """Shelves for shoes, what the clubs have won, notices, slippers."""
    m = Module("gymhall.fit")
    _, _, w, d = PLAN["entrance"]
    pick = random.Random(97)
    # open shelves for shoes along the south of the tiles, seen from the north
    x0, x1, y, deep, high = 0.35, 2.55, 4.2, 0.34, 1.26
    n = 7
    for i in range(n + 1):
        x = x0 + (x1 - x0 - 0.02) * i / n
        m.box(x, y - deep, 0, x + 0.02, y, high, "wood", "bottom", turn=True)
    for k in range(5):
        z = 0.06 + 0.296 * k
        m.box(x0 + 0.02, y - deep, z, x1 - 0.02, y, z + 0.018, "wood", "east west")
    m.box(x0, y - deep - 0.008, 0, x1, y - deep, high, "wood", "")
    m.solid(x0, y - deep, 0, x1, y, high)
    for i in range(n):
        for k in range(4):
            if pick.random() < 0.55:
                x, z = x0 + (x1 - x0) * (i + 0.5) / n, 0.078 + 0.296 * k
                key = pick.choice(("cloth.white", "cloth.white", "cloth.navy", "black", "cloth.red"))
                for s in (-0.055, 0.055):
                    shoe(m, x + s, y - 0.16, z, 90, key)
    duckboard(m, 0.5, 2.5, 4.4, 4.95)
    # a glass case with cups and shields between the doors to the hall
    a, b = 3.95, 6.75
    north = d - SKIN
    part = Module("case")
    case = 0.42
    part.box(-case, 0, 0, 0, b - a, 0.7, "wood", "west bottom")
    part.box(-case, 0, 0.7, -case + 0.012, b - a, 2.05, "felt", "west")
    part.box(-case, 0, 2.05, 0, b - a, 2.12, "wood", "west")
    for yy in (0.0, (b - a) / 2 - 0.015, b - a - 0.03):
        part.box(-0.03, yy, 0.7, 0, yy + 0.03, 2.05, "wood", "", turn=True)
    for yy in (0.0, b - a - 0.02):
        part.box(-case + 0.012, yy, 0.7, -0.03, yy + 0.02, 2.05, "wood", "", turn=True)
    part._face("glass", [(-0.012, 0.03, 0.7), (-0.012, b - a - 0.03, 0.7), (-0.012, b - a - 0.03, 2.05), (-0.012, 0.03, 2.05)], UV)
    for z in (1.15, 1.6):
        part.box(-case + 0.012, 0.02, z, -0.05, b - a - 0.02, z + 0.012, "glass.frost", "")
    for z, count in ((0.7, 7), (1.162, 8), (1.612, 7)):
        trophies(part, -case / 2, 0.12, b - a - 0.12, z, pick, count)
    part.solid(-case, 0, 0, 0, b - a, 2.12)
    # it looks south
    put(m, part, a, north - case, 3)
    # east wall: records, framed awards, a clock
    e = w - SKIN
    for y, name in ((1.0, "award.a"), (1.75, "award.b"), (2.5, "award.a"), (3.25, "award.b"), (4.0, "award.a")):
        framed(m, name, e, y, 1.55, 0.46, 0.33, -1)
    face = letters(RECORDS, 1.7, 1.0, 0.085, (0.93, 0.92, 0.88), (0.13, 0.27, 0.21), 0.7, "records")
    m.box(e - 0.03, 4.75, 1.05, e, 6.55, 2.15, "wood", "east")
    m._face(face, [(e - 0.0325, 6.5, 1.1), (e - 0.0325, 4.8, 1.1), (e - 0.0325, 4.8, 2.1), (e - 0.0325, 6.5, 2.1)], UV)
    bench(m, 7.8, 9.3, 1.2)
    clock = Module("clock")
    wall_clock(clock, 0, 0, 2.42)
    put(m, clock, e, 6.95, 2)
    # west: umbrellas; south: a drinking fountain, a plant, a rack with slippers
    umbrellas(m, 0.35, 1.5, 0.3, pick)
    plant(m, 9.45, 0.5, 1.7, pick)
    x, y = 4.85, 0.28
    m.slab(x - 0.17, y - 0.17, 0, x + 0.17, y + 0.17, 0.92, "steel", 0.03)
    m.slab(x - 0.18, y - 0.18, 0.92, x + 0.18, y + 0.18, 0.95, "alu", 0.03)
    m.tube((x - 0.08, y - 0.1, 0.95), (x - 0.08, y - 0.02, 1.04), 0.01, "alu", sides=6)
    m.solid(x - 0.18, y - 0.18, 0, x + 0.18, y + 0.18, 0.95)
    # an AED in its white box, and what it is
    m.box(3.42, north - 0.18, 1.05, 3.8, north, 1.6, "steel.white", "north", solid=True)
    plate(m, letters("AED", 0.34, 0.16, 0.13, (0.95, 0.94, 0.9), (0.8, 0.2, 0.08)), 3.44, 1.4, 3.78, 1.56, ("south", north - 0.1825))
    m.box(3.46, north - 0.184, 1.1, 3.76, north - 0.18, 1.35, "glass.sky", "north")
    # over the doors
    named(m, "体育館", "y", north, -1, 2.1, DOOR + 0.16, 0.2)
    m.contact(0.05, 0.05, w - 0.1, d - 0.1, 0.0065, strength=0.75)
    return m


RECORDS = """青葉台高等学校 体力記録

  握力      62 kg    平成29年度
  反復横とび   71 回    令和 2年度
  立ち幅とび   284 cm    平成30年度
  シャトルラン  157 回    令和 4年度"""


def shoe(m, x, y, z, yaw, key):
    """Its toe looks towards -x before it is turned."""
    turn = (yaw, x, y)
    m.slab(x - 0.13, y - 0.042, z, x + 0.13, y + 0.042, z + 0.025, "paper", 0.03, yaw=turn)
    m.box(x - 0.115, y - 0.034, z + 0.025, x, y + 0.034, z + 0.06, key, "bottom east", yaw=turn)
    m.box(x, y - 0.036, z + 0.025, x + 0.122, y + 0.036, z + 0.1, key, "bottom", yaw=turn)


def bench(m, x0, x1, y, key="wood", high=0.42):
    """Along x, its middle at `y`."""
    for i in range(3):
        m.box(x0, y - 0.15 + 0.105 * i, high - 0.03, x1, y - 0.06 + 0.105 * i, high, key, "")
    for x in (x0 + 0.15, x1 - 0.19):
        for s in (-0.13, 0.1):
            m.box(x, y + s, 0, x + 0.04, y + s + 0.03, high - 0.03, "steel", "bottom top")
        m.box(x, y - 0.1, 0.12, x + 0.04, y + 0.1, 0.15, "steel", "north south")
    m.solid(x0, y - 0.16, 0, x1, y + 0.16, high)


# --- store --------------------------------------------------------------------------------------


@module("gymstore.shell")
def gymstore_shell():
    m = Module("gymstore.shell")
    a, b, z0, z1 = TO_STORE
    into = there((a + 6.0, b + 6.0, z0, z1), "store", 0)
    lights = [there(h, "store", 0) for h in SOUTH_WINDOWS["store"]]
    hollow(m, "store", "cement", {"north": [into], "south": lights}, ((1.2, "panel.wood"), (99.0, "plaster")), "plaster", outer="south east")
    for hole in lights:
        glazed(m, "y", -0.1, -1, hole, 4, glass="glass.frost")
        for i in range(12):
            x = hole[0] + (hole[1] - hole[0]) * (i + 0.5) / 12
            m.tube((x, 0.045, hole[2] - 0.04), (x, 0.045, hole[3] + 0.04), 0.008, "steel", sides=3)
    return m


def vaulting_box(m, x, y, yaw, tiers=6):
    """A box of wooden tiers, each a little narrower, under a padded top."""
    long, wide, z, turn = 1.2, 0.76, 0.0, (yaw, x, y)
    for i in range(tiers):
        h = 0.3 if i == 0 else 0.14
        a, b = 0.045 * z / 0.14 * 0.55, 0.045 * (z + h) / 0.14 * 0.55
        c = [(-long / 2 + a * 0.5, -wide / 2 + a), (long / 2 - a * 0.5, -wide / 2 + a), (long / 2 - a * 0.5, wide / 2 - a), (-long / 2 + a * 0.5, wide / 2 - a)]
        d = [(-long / 2 + b * 0.5, -wide / 2 + b), (long / 2 - b * 0.5, -wide / 2 + b), (long / 2 - b * 0.5, wide / 2 - b), (-long / 2 + b * 0.5, wide / 2 - b)]
        at = _turner(turn)
        for k in range(4):
            p, q, r, s = c[k], c[(k + 1) % 4], d[(k + 1) % 4], d[k]
            run = math.dist(p, q)
            m._face("wood", [(*at(x + p[0], y + p[1]), z + 0.004), (*at(x + q[0], y + q[1]), z + 0.004), (*at(x + r[0], y + r[1]), z + h), (*at(x + s[0], y + s[1]), z + h)], [(0, z), (run, z), (run, z + h), (0, z + h)])
        for s in (-1, 1):
            # the holes to lift it by
            face = letters(str(tiers - i), 0.12, 0.09, 0.08, (0.12, 0.1, 0.09), (0.74, 0.6, 0.43), 0.6)
            t = wide / 2 - (a + b) / 2 + 0.004
            at2 = [(-0.45, z + h / 2 - 0.045), (-0.33, z + h / 2 - 0.045), (-0.33, z + h / 2 + 0.045), (-0.45, z + h / 2 + 0.045)]
            pts = [(*at(x + (u if s < 0 else -u), y + s * t), v) for u, v in at2]
            m._face(face, pts, UV)
        z += h
        last = d
    m.slab(x - long / 2 + 0.12, y + last[0][1] - 0.02, z, x + long / 2 - 0.12, y + last[2][1] + 0.02, z + 0.1, "canvas", 0.05, yaw=turn)
    m.solid(x - 0.62, y - 0.42, 0, x + 0.62, y + 0.42, z + 0.1)


def mats(m, x0, y0, x1, y1, z, count, pick, key="canvas", thick=0.055):
    """Gym mats on top of each other, none quite straight."""
    for i in range(count):
        dx, dy, yaw = pick.uniform(-0.02, 0.02), pick.uniform(-0.02, 0.02), pick.uniform(-0.7, 0.7)
        m.slab(x0 + dx, y0 + dy, z, x1 + dx, y1 + dy, z + thick, key, 0.03, yaw=(yaw, (x0 + x1) / 2, (y0 + y1) / 2))
        for t in (0.25, 0.75):
            y = y0 + (y1 - y0) * t
            for x, s in ((x0 + dx, -1), (x1 + dx, 1)):
                m.box(min(x, x + s * 0.02), y - 0.08, z + 0.015, max(x, x + s * 0.02), y + 0.08, z + 0.03, "cloth.navy", "")
        z += thick + 0.004
    return z


def hurdle(m, x, y, yaw):
    turn = (yaw, x, y)
    for s in (-0.55, 0.55):
        m.tube((x + s, y, 0.03), (x + s, y, 0.76), 0.014, "steel.white", turn)
        m.tube((x + s, y - 0.03, 0.02), (x + s, y + 0.6, 0.02), 0.014, "steel.white", turn)
    m.box(x - 0.6, y - 0.012, 0.76, x + 0.6, y + 0.012, 0.83, "paper", yaw=turn)
    for s in (-0.6, -0.1, 0.4):
        m.box(x + s, y - 0.0145, 0.762, x + s + 0.2, y + 0.0145, 0.828, "red", "east west top bottom", yaw=turn)


def pole(m, x, y, high=2.5):
    """For a net: on a heavy foot with wheels."""
    m.box(x - 0.2, y - 0.28, 0.04, x + 0.2, y + 0.28, 0.14, "bin.blue", "", solid=True)
    for s in (-0.16, 0.16):
        m.rod((x + s - 0.015, y - 0.3, 0.05), "x", 0.03, 0.05, "black", 8)
    m.tube((x, y, 0.14), (x, y, high), 0.03, "paint.green", sides=8)
    m.rod((x, y, high), "z", 0.02, 0.04, "steel", 8)
    m.box(x - 0.05, y - 0.05, 0.95, x + 0.05, y + 0.05, 1.12, "steel", "")
    m.tube((x + 0.05, y, 1.0), (x + 0.16, y, 1.0), 0.01, "steel")


@module("gymstore.fit")
def gymstore_fit():
    """Vaulting boxes, mats on a cart, balls in cages, poles and nets, hurdles, cones, folded tables."""
    m = Module("gymstore.fit")
    _, _, w, d = PLAN["store"]
    pick = random.Random(101)
    e, north = w - 0.02, d - SKIN
    vaulting_box(m, 1.05, 1.0, 90, 7)
    vaulting_box(m, 2.35, 1.0, 88, 5)
    # a springboard leans on the smaller one
    m.prism([(1.75, 0.0), (2.75, 0.0), (2.75, 0.02), (2.0, 0.2), (1.75, 0.2)], 1.95, 2.6, "wood")
    m.box(1.96, 1.8, 0.2, 2.59, 2.35, 0.205, "carpet.grey", "bottom")
    m.solid(1.95, 1.75, 0, 2.6, 2.5, 0.2)
    # mats on a cart
    x0, y0, x1, y1 = 3.5, 0.45, 4.75, 2.85
    m.box(x0, y0, 0.12, x1, y1, 0.17, "steel", "")
    for x in (x0 + 0.12, x1 - 0.12):
        for y in (y0 + 0.15, y1 - 0.15):
            m.rod((x - 0.02, y, 0.06), "x", 0.04, 0.06, "black", 8)
    for x in (x0 + 0.05, x1 - 0.05):
        m.tube((x, y0 - 0.03, 0.15), (x, y0 - 0.03, 1.05), 0.018, "steel", sides=6)
    m.tube((x0 + 0.05, y0 - 0.03, 1.05), (x1 - 0.05, y0 - 0.03, 1.05), 0.018, "steel", sides=6)
    top = mats(m, x0 + 0.03, y0 + 0.02, x1 - 0.03, y1 - 0.02, 0.17, 11, pick)
    m.solid(x0, y0 - 0.05, 0, x1, y1, top)
    # two thick ones for the high jump stand against the wall
    for i in range(2):
        x = 5.35 + 0.42 * i
        m.slab(x, 0.12, 0.02, x + 0.36, 2.5, 1.75, "mat.green" if i else "bin.blue", 0.05)
        for z in (0.45, 1.2):
            m.box(x - 0.012, 0.6, z, x, 0.85, z + 0.05, "canvas", "east")
    m.solid(5.35, 0.12, 0, 6.13, 2.5, 1.75)
    # cages with balls
    for k, (cx, key) in enumerate(((7.5, "ball.orange"), (8.95, "ball.volley"))):
        r = 0.122 if k == 0 else 0.105
        a, b, c, f = cx - 0.6, 0.35, cx + 0.6, 1.05
        for x in (a, c):
            for y in (b, f):
                m.tube((x, y, 0.08), (x, y, 1.0), 0.015, "steel")
                m.rod((x - 0.015, y, 0.05), "x", 0.03, 0.05, "black", 8)
        for z in (0.14, 1.0):
            for p, q in (((a, b), (c, b)), ((c, b), (c, f)), ((c, f), (a, f)), ((a, f), (a, b))):
                m.tube((*p, z), (*q, z), 0.012, "steel")
        m.box(a, b, 0.12, c, f, 0.14, "steel")
        for p, q in (((a, b), (c, b)), ((c, b), (c, f)), ((c, f), (a, f)), ((a, f), (a, b))):
            m._face("wire", [(*p, 0.14), (*q, 0.14), (*q, 1.0), (*p, 1.0)], [(0, 0), (math.dist(p, q), 0), (math.dist(p, q), 0.86), (0, 0.86)])
        for z, rows in ((0.14 + r, 2), (0.14 + 2.7 * r, 2), (0.14 + 4.4 * r, 2)):
            for i in range(4):
                for j in range(rows):
                    if pick.random() < 0.9:
                        m.ball((a + 0.16 + 0.29 * i + pick.uniform(-0.02, 0.02), b + 0.18 + 0.32 * j + pick.uniform(-0.02, 0.02), z), r, key, 9, 5)
        m.solid(a, b, 0, c, f, 1.0)
    # table tennis, folded; a line marker; cones in a stack
    for i in range(3):
        y = 0.55 + 0.32 * i
        m.box(10.3, y, 0.15, 13.0, y + 0.03, 1.62, "leather.green", "")
        for a in ((10.3, 0.15, 13.0, 0.17), (10.3, 1.6, 13.0, 1.62), (10.3, 0.17, 10.32, 1.6), (12.98, 0.17, 13.0, 1.6)):
            plate(m, "paper", *a, ("north", y + 0.0325))
        for x in (10.7, 12.6):
            m.tube((x, y - 0.12, 0.05), (x, y + 0.15, 0.05), 0.015, "steel")
            m.tube((x, y + 0.015, 0.05), (x, y + 0.015, 0.16), 0.015, "steel")
    m.solid(10.3, 0.4, 0, 13.0, 1.35, 1.62)
    for i, x in enumerate((13.7, 14.15)):
        for k in range(5 - 2 * i):
            z = 0.05 * k
            m.box(x - 0.17, 0.43, z, x + 0.17, 0.77, z + 0.02, "red", "")
            m.cone((x, 0.6, z + 0.02), 0.44, 0.115, "red", 12)
    # poles for nets, in the corner by the outer wall
    for x, y in ((15.0, 0.65), (15.65, 0.65), (16.3, 0.65), (16.95, 0.65)):
        pole(m, x, y)
    m.tube((14.95, 0.95, 1.75), (16.95, 0.95, 1.72), 0.11, "cloth.white", sides=8)
    # hurdles pushed into each other along the east
    for i in range(6):
        hurdle(m, e - 0.75, 2.3 + 0.2 * i, 0)
    m.solid(e - 1.4, 2.2, 0, e - 0.1, 3.95, 0.85)
    # shelves on the north side, west and east of the door
    part = Module("rack")
    rack(part, 0, 0.45, 0, 3.4, (0.12, 0.62, 1.12, 1.62), pick)
    put(m, part, 7.4, north - 0.02, 3)
    shelf = Module("shelf")
    for x in (0.0, 1.28, 2.565):
        for y in (0.0, 0.415):
            shelf.box(x, y, 0, x + 0.035, y + 0.035, 2.0, "steel", "bottom")
    for z in (0.12, 0.65, 1.18, 1.7):
        shelf.box(0.004, 0.004, z - 0.03, 2.596, 0.446, z, "steel")
        x = 0.1
        while x < 2.3:
            what = pick.random()
            if what < 0.3:
                for k in range(pick.randint(2, 4)):
                    if x + 0.24 * k < 2.4:
                        shelf.ball((x + 0.11 + 0.24 * k, 0.2, z + 0.11), 0.11, pick.choice(("ball.volley", "ball.volley", "cloth.white")), 10, 6)
                x += 1.0
            elif what < 0.7:
                w_ = pick.uniform(0.3, 0.5)
                shelf.slab(x, 0.06, z, x + w_, 0.38, z + pick.uniform(0.16, 0.3), pick.choice(("bin.blue", "lemon", "paint.green", "cardboard")), 0.02)
                x += w_ + 0.08
            else:
                for k in range(3):
                    shelf.tube((x + 0.05, 0.08 + 0.1 * k, z + 0.04), (x + 0.62, 0.08 + 0.1 * k, z + 0.04), 0.035, pick.choice(("cloth.red", "cloth.navy", "canvas")), sides=6)
                x += 0.75
    shelf.solid(0, 0, 0, 2.6, 0.45, 2.0)
    put(m, shelf, 13.6, north - 0.47, 0)
    # tug of war: a rope in a coil
    for k in range(3):
        for i in range(18):
            a, b = 2 * math.pi * i / 18, 2 * math.pi * (i + 1) / 18
            r = 0.42 - 0.075 * k
            m.tube((1.25 + r * math.cos(a), 6.3 + r * math.sin(a), 0.04 + 0.06 * (k % 2)), (1.25 + r * math.cos(b), 6.3 + r * math.sin(b), 0.04 + 0.06 * (k % 2)), 0.036, "canvas", sides=5)
    # a balance beam
    m.slab(8.6, 2.6, 0.3, 12.4, 2.7, 0.42, "wood", 0.01)
    for x in (9.0, 11.9):
        m.box(x, 2.4, 0, x + 0.07, 2.9, 0.06, "steel", "bottom")
        m.box(x, 2.62, 0.06, x + 0.07, 2.68, 0.3, "steel", "bottom top")
    m.solid(8.6, 2.55, 0, 12.4, 2.75, 0.42)
    # the pit of the high jump: soft mats on pallets, and the bar on its stands
    for x in (10.6, 12.1):
        m.box(x, 3.6, 0.0, x + 1.45, 5.7, 0.1, "wood", "bottom")
        m.slab(x + 0.01, 3.62, 0.1, x + 1.44, 5.68, 0.62, "bin.blue", 0.05)
        m.slab(x + 0.01, 3.62, 0.62, x + 1.44, 5.68, 0.68, "canvas", 0.05)
    m.solid(10.6, 3.6, 0, 13.55, 5.7, 0.68)
    # chairs for ceremonies, folded, on their carts
    for x in (7.3, 8.5):
        m.box(x, 4.0, 0.08, x + 0.55, 5.9, 0.12, "steel", "")
        for dx in (0.05, 0.5):
            for y in (4.1, 5.8):
                m.rod((x + dx - 0.015, y, 0.045), "x", 0.03, 0.045, "black", 6)
        for y in (3.98, 5.9):
            m.tube((x + 0.06, y, 0.12), (x + 0.06, y, 1.05), 0.014, "steel")
            m.tube((x + 0.49, y, 0.12), (x + 0.49, y, 1.05), 0.014, "steel")
            m.tube((x + 0.06, y, 1.05), (x + 0.49, y, 1.05), 0.014, "steel")
        for i in range(16):
            y = 4.08 + 0.112 * i
            m.box(x + 0.05, y, 0.42, x + 0.5, y + 0.03, 0.78, "cloth.navy", "bottom")
            m.box(x + 0.05, y + 0.03, 0.8, x + 0.5, y + 0.045, 0.98, "cloth.navy", "bottom")
            for dx in (0.03, 0.51):
                m.box(x + dx, y, 0.12, x + dx + 0.015, y + 0.03, 0.98, "steel", "bottom")
        m.solid(x, 3.95, 0, x + 0.55, 5.95, 1.0)
    # where the umpire of a volleyball match sits
    x, y = 15.6, 5.2
    for dx in (-0.3, 0.3):
        m.tube((x + dx, y - 0.45, 0.0), (x + dx * 0.8, y - 0.12, 1.75), 0.02, "paint.green")
        m.tube((x + dx, y + 0.45, 0.0), (x + dx * 0.8, y + 0.12, 1.15), 0.02, "paint.green")
    for i in range(4):
        t = 0.17 + 0.17 * i
        m.box(x - 0.29, y - 0.45 + 0.33 * t - 0.03, 1.75 * t, x + 0.29, y - 0.45 + 0.33 * t + 0.03, 1.75 * t + 0.025, "steel", "")
    m.slab(x - 0.26, y - 0.2, 1.15, x + 0.26, y + 0.22, 1.19, "wood", 0.03)
    m.solid(x - 0.32, y - 0.46, 0, x + 0.32, y + 0.46, 1.6)
    # whose turn it is to tidy up
    named(m, "使用後は必ず元の場所へ", "y", north, -1, 12.0, 1.75, 0.16)
    m.contact(0.05, 0.05, w - 0.05, d - 0.1, 0.0025, 1024, strength=0.8)
    return m


# --- changing rooms -----------------------------------------------------------------------------


def steel_lockers(m, x, y0, y1, way, pick, doors=None):
    """A row against the wall `x`: narrow doors, some with a sticker, some not quite closed."""
    n = doors or round((y1 - y0) / 0.36)
    w, deep, high = (y1 - y0) / n, 0.5, 1.79
    front = x + way * deep
    a, b = sorted((x, front))
    back = "west" if way > 0 else "east"
    m.box(a, y0, 0.06, b, y1, high, "steel.desk", back + " bottom", solid=True)
    m.box(a + 0.02, y0 + 0.02, 0, b - 0.02, y1 - 0.02, 0.06, "black", back + " top bottom")
    look = "east" if way > 0 else "west"
    s = lambda d0, d1: sorted((front + way * d0, front + way * d1))
    for i in range(n):
        y = y0 + w * i
        p, q = s(0, 0.012)
        ajar = pick.random() < 0.1
        turn = (way * -14 if ajar else 0, front, y + 0.012)
        m.box(p, y + 0.012, 0.09, q, y + w - 0.012, high - 0.03, "steel.white", back + " bottom", yaw=turn if ajar else None)
        p, q = s(0.012, 0.0145)
        for k in range(3):
            m.box(p, y + 0.09, 1.52 + 0.05 * k, q, y + w - 0.09, 1.53 + 0.05 * k, "black", back + " top bottom north south", yaw=turn if ajar else None)
        p, q = s(0.012, 0.03)
        m.box(p, y + w - 0.075, 0.9, q, y + w - 0.05, 1.02, "steel", back, yaw=turn if ajar else None)
        p, q = s(0.012, 0.0145)
        m.box(p, y + w / 2 - 0.04, 1.36, q, y + w / 2 + 0.04, 1.4, "paper", back, yaw=turn if ajar else None)


def basins(m, y0, y1, x, way):
    """A counter with two bowls along the wall `x`, taps and a mirror."""
    span = lambda a, b: sorted((x + way * a, x + way * b))
    a, b = span(0, 0.52)
    m.slab(a, y0, 0.76, b, y1, 0.8, "ceramic", 0.02)
    p, q = span(0.02, 0.46)
    m.box(p, y0 + 0.03, 0.0, q, y1 - 0.03, 0.76, "steel.white", "bottom top")
    m.solid(a, y0, 0, b, y1, 0.8)
    n = 2
    for i in range(n):
        y = y0 + (y1 - y0) * (i + 0.5) / n
        cx = x + way * 0.27
        loft(m, [(cx, y, 0.17, 0.21, 0.803), (cx, y, 0.15, 0.185, 0.815), (cx, y, 0.13, 0.165, 0.806)], "ceramic", 18, 2.4, "ceramic.deep")
        s = x + way * 0.07
        m.rod((s, y, 0.8), "z", 0.16, 0.014, "alu", 8)
        m.tube((s, y, 0.95), (s + way * 0.14, y, 0.93), 0.011, "alu", sides=6)
        m.box(s - 0.03, y - 0.008, 0.965, s + 0.03, y + 0.008, 0.98, "alu")
    p, q = span(0, 0.012)
    side = "west" if way > 0 else "east"
    m.box(p, y0 + 0.05, 1.02, q, y1 - 0.05, 1.82, "alu", side)
    p, q = span(0.012, 0.016)
    m.box(p, y0 + 0.07, 1.04, q, y1 - 0.07, 1.8, "mirror", side)


def changing_shell(name, room, ground):
    m = Module(name)
    a, b = TO_ANNEX[room]
    y = PLAN[room][1]
    into = (a + 7.5 - y, b + 7.5 - y, 0.0, DOOR)
    lights = [there(h, room, 1) for h in WEST_WINDOWS[room]]
    hollow(m, room, ground, {"east": [into], "west": lights}, ((1.2, "tile.wall"), (99.0, "plaster")), outer="west")
    for hole in lights:
        glazed(m, "x", -0.1, -1, hole, 2, glass="glass.frost")
    return m


def changing_fit(name, room, panel, seed):
    """Lockers on two walls and back to back in the middle, benches, a screen inside the door."""
    m = Module(name)
    _, _, w, d = PLAN[room]
    pick, e = random.Random(seed), w - SKIN
    a, b = (v + 7.5 - PLAN[room][1] for v in TO_ANNEX[room])
    steel_lockers(m, 0.02, 0.5, 4.8, 1, pick)
    # The door is nearer to one end; the other half of that wall has lockers too.
    far = (0.12, a - 0.75) if a > d / 2 else (b + 0.75, d - 0.12)
    steel_lockers(m, e, *far, -1, pick)
    middle = 3.05
    steel_lockers(m, middle, 1.7, 4.6, -1, pick)
    steel_lockers(m, middle, 1.7, 4.6, 1, pick)
    m.box(middle - 0.5, 4.6, 0.0, middle + 0.5, 4.615, 1.79, "steel.desk", "south bottom")
    m.slab(middle - 0.51, 1.69, 1.79, middle + 0.51, 4.62, 1.81, "steel.desk", 0.01)
    for x in (1.55, 4.45):
        part = Module("bench")
        bench(part, 0, 2.2, 0, "wood")
        put(m, part, x, 1.9, 1)
    # what somebody forgot: a towel, a bag, a bottle
    m.slab(1.42, 2.4, 0.42, 1.7, 2.85, 0.45, "cloth.white", 0.03, yaw=(8, 1.5, 2.6))
    m.slab(4.28, 3.2, 0.42, 4.6, 3.75, 0.68, "cloth.navy" if seed % 2 else "cloth.red", 0.08, yaw=(-6, 4.4, 3.5))
    m.rod((1.6, 3.6, 0.42), "z", 0.19, 0.034, "bin.blue", 10)
    m.rod((1.6, 3.6, 0.61), "z", 0.03, 0.018, "paper", 8)
    # basins at the north end, a scale, a basket for towels
    part = Module("basins")
    basins(part, 0, 1.9, 0, 1)
    put(m, part, 1.0, d - SKIN, 3)
    x, y = 3.6, d - 0.42
    m.slab(x - 0.17, y - 0.2, 0, x + 0.17, y + 0.2, 0.05, "steel.white", 0.03)
    m.box(x - 0.13, y - 0.1, 0.05, x + 0.13, y + 0.16, 0.054, "rubber", "bottom")
    m.tube((x, y + 0.19, 0.05), (x, y + 0.19, 1.0), 0.02, "steel.white", sides=6)
    m.box(x - 0.1, y + 0.14, 1.0, x + 0.1, y + 0.21, 1.12, "steel.white", "")
    # the screen: a curtain on a rail around the door
    cx = e - 1.05
    m.tube((cx, a - 0.35, 2.1), (cx, b + 0.35, 2.1), 0.014, "alu")
    for yy in (a - 0.35, b + 0.35):
        m.tube((cx, yy, 2.1), (cx, yy, LOW), 0.01, "alu")
    folds(m, (cx, a - 0.3), (cx, b - 0.25), 0.35, 2.09, panel, pick, 0.1, 0.04)
    # notices, a clock, a fan
    for i, name_ in enumerate(("notice.heat", "health")):
        m.print(name_, (0.023, 5.55 + 0.5 * i, 1.35), 0.38, "east", tilt=pick.uniform(-1, 1))
    clock = Module("clock")
    wall_clock(clock, 0, 0, 2.35)
    put(m, clock, 4.6, d - SKIN, 3)
    m.rod((middle, 5.6, LOW - 0.12), "z", 0.12, 0.09, "steel.white", 12)
    m.contact(0.03, 0.05, w - 0.1, d - 0.1, 0.0025, 1024, strength=0.8)
    return m


module("men.shell")(lambda: changing_shell("men.shell", "men", "floor.vinyl"))
module("women.shell")(lambda: changing_shell("women.shell", "women", "floor.vinyl"))
module("men.fit")(lambda: changing_fit("men.fit", "men", "panel.men", 103))
module("women.fit")(lambda: changing_fit("women.fit", "women", "panel.women", 104))


# --- club room ----------------------------------------------------------------------------------


@module("club.shell")
def club_shell():
    m = Module("club.shell")
    a, b = (v + 7.5 - PLAN["club-1"][1] for v in TO_ANNEX["club-1"])
    lights = [there(h, "club-1", 1) for h in WEST_WINDOWS["club-1"]]
    hollow(m, "club-1", "floor.vinyl", {"east": [(a, b, 0.0, DOOR)], "west": lights}, ((99.0, "plaster"),), outer="west")
    for hole in lights:
        glazed(m, "x", -0.1, -1, hole, 3, 2.0)
        m.box(-0.06, hole[0], hole[2] - 0.04, 0.06, hole[1], hole[2] + LIP, "wood", "")
    return m


@module("club.fit")
def club_fit():
    """Lockers, a table with folding chairs, uniforms on a line, shoes, comics, a plan on the board."""
    m = Module("club.fit")
    _, _, w, d = PLAN["club-1"]
    pick, e, north = random.Random(107), w - SKIN, d - SKIN
    part = Module("lockers")
    steel_lockers(part, 0, 0, 3.6, 1, pick)
    put(m, part, 0.5, north, 3)
    # what lies on top of them
    for x, key, h in ((0.9, "cardboard", 0.3), (1.6, "cloth.navy", 0.26), (2.5, "cardboard", 0.34), (3.3, "cloth.red", 0.24)):
        m.slab(x, north - 0.45, 1.79, x + pick.uniform(0.4, 0.6), north - 0.06, 1.79 + h, key, 0.03 if key == "cardboard" else 0.09)
    # table, chairs
    x0, y0, x1, y1 = 1.7, 1.9, 3.5, 2.8
    m.slab(x0, y0, 0.68, x1, y1, 0.71, "desk", 0.02)
    for x in (x0 + 0.08, x1 - 0.08):
        for y in (y0 + 0.08, y1 - 0.08):
            m.tube((x, y, 0), (x, y, 0.68), 0.014, "steel")
    m.solid(x0, y0, 0, x1, y1, 0.71)
    for x, y, yaw in ((2.1, 1.45, 95), (3.0, 1.5, 84), (2.2, 3.25, -88), (3.75, 2.4, 176)):
        folding_chair(m, x, y, yaw)
    m.print("notebook", (2.3, 2.3, 0.713), 0.2, "up", tilt=20)
    m.print("page", (2.95, 2.45, 0.7135), 0.36, "up", tilt=-8)
    for x, y, key in ((2.65, 2.62, "bin.blue"), (3.25, 2.1, "paint.green"), (1.95, 2.65, "ceramic")):
        m.rod((x, y, 0.71), "z", 0.19, 0.033, key, 10)
        m.rod((x, y, 0.9), "z", 0.025, 0.017, "paper", 8)
    ball(m, 3.3, 2.55, 0.122, "ball.orange", 0.832)
    # shelves in the west below the window: shoes, comics
    for z in (0.08, 0.36, 0.64):
        m.box(0.02, 1.0, z, 0.36, 4.4, z + 0.02, "wood", "west")
    for y in (1.0, 2.12, 3.24, 4.38):
        m.box(0.02, y, 0, 0.36, y + 0.02, 0.9, "wood", "west bottom", turn=True)
    m.slab(0.02, 0.98, 0.9, 0.38, 4.42, 0.925, "wood.dark", 0.01)
    m.solid(0.02, 1.0, 0, 0.36, 4.4, 0.92)
    for z in (0.1, 0.38):
        for i in range(9):
            if pick.random() < 0.75:
                y = 1.2 + 0.36 * i
                key = pick.choice(("cloth.white", "cloth.navy", "cloth.red", "black"))
                for s in (-0.05, 0.05):
                    shoe(m, 0.2, y + s, z, 180, key)
    for y in (1.35, 2.5, 3.6):
        m.print(pick.choice(("books", "books2", "books3")), (0.3, y + 0.15, 0.66), 0.62, "east", 0.19)
        m.box(0.12, y - 0.16, 0.66, 0.298, y + 0.46, 0.81, "paper", "east bottom")
    trophies(m, 0.19, 1.2, 2.4, 0.925, pick, 4)
    # uniforms on a line along the south wall
    y = 0.32
    m.tube((0.7, y, 2.05), (4.3, y, 2.05), 0.012, "steel")
    for x in (0.7, 4.3):
        m.tube((x, y, 2.05), (x, y, LOW), 0.008, "steel")
    for i in range(7):
        uniform(m, 1.0 + 0.48 * i + pick.uniform(-0.04, 0.04), y, 2.03, str(4 + i), pick)
    # the board with a plan, posters, a cork board
    m.print("whiteboard", (e - 0.012, 3.05, 1.0), 1.5, "west", 1.1)
    for a in ((2.27, 0.97, 3.83, 1.0), (2.27, 2.1, 3.83, 2.13), (2.27, 1.0, 2.3, 2.1), (3.8, 1.0, 3.83, 2.1)):
        m.box(e - 0.025, a[0], a[1], e, a[2], a[3], "alu", "east")
    m.print("club", (e - 0.003, 4.3, 1.35), 0.42, "west", tilt=-1)
    m.print("festival", (e - 0.003, 4.85, 1.3), 0.45, "west", tilt=0.8)
    face = letters("一日一汗", 1.5, 0.45, 0.33, (0.1, 0.09, 0.08), (0.9, 0.87, 0.78), 0.85)
    plate(m, face, 2.0, 2.2, 3.5, 2.65, ("north", SKIN + 0.003))
    # bags on the floor, a kettle for drinks, bin
    for x, yy, key, yaw in ((5.4, 4.5, "cloth.navy", 96), (5.3, 3.75, "black", 80), (4.75, 5.35, "cloth.red", 5)):
        m.slab(x - 0.3, yy - 0.16, 0, x + 0.3, yy + 0.16, 0.3, key, 0.09, yaw=(yaw, x, yy))
        m.box(x - 0.12, yy - 0.012, 0.3, x + 0.12, yy + 0.012, 0.33, "black", "bottom", yaw=(yaw, x, yy))
    x, yy = 5.4, 5.55
    m.slab(x - 0.16, yy - 0.16, 0, x + 0.16, yy + 0.16, 0.42, "lemon", 0.05)
    m.rod((x, yy, 0.42), "z", 0.05, 0.13, "paper", 14)
    m.rod((x, yy - 0.17, 0.1), "y", 0.03, 0.02, "red", 8)
    m.solid(x - 0.17, yy - 0.17, 0, x + 0.17, yy + 0.17, 0.47)
    m.contact(0.03, 0.05, w - 0.1, d - 0.1, 0.0025, 1024, strength=0.8)
    return m


def uniform(m, x, y, z, number, pick):
    """A sleeveless shirt on a hanger, with its number to the north."""
    m.tube((x - 0.2, y, z - 0.09), (x, y, z - 0.03), 0.004, "steel", sides=3)
    m.tube((x + 0.2, y, z - 0.09), (x, y, z - 0.03), 0.004, "steel", sides=3)
    m.tube((x, y, z - 0.03), (x, y, z + 0.02), 0.003, "steel", sides=3)
    lean, low = pick.uniform(-0.03, 0.03), z - 0.78
    outline = [(-0.26, low), (0.26, low), (0.24, z - 0.36), (0.17, z - 0.26), (0.19, z - 0.09), (0.1, z - 0.07), (0.0, z - 0.19), (-0.1, z - 0.07), (-0.19, z - 0.09), (-0.17, z - 0.26), (-0.24, z - 0.36)]
    front = [(x + a, y + 0.05 + lean * (z - b), b) for a, b in outline]
    back = [(x + a, y - 0.05 + lean * (z - b), b) for a, b in outline]
    m._face("cloth.red", front[::-1], outline[::-1])
    m._face("cloth.red", back, outline)
    for i in range(len(outline)):
        k = (i + 1) % len(outline)
        m._face("cloth.red", [back[i], back[k], front[k], front[i]][::-1], [(0, 0), (0.2, 0), (0.2, 0.1), (0, 0.1)])
    face = letters(number, 0.24, 0.22, 0.24, (0.95, 0.94, 0.9), (0.56, 0.2, 0.19), 0.85)
    tilt = lambda b: y + 0.0535 + lean * (z - b)
    c = [(x + 0.12, tilt(z - 0.56), z - 0.56), (x - 0.12, tilt(z - 0.56), z - 0.56), (x - 0.12, tilt(z - 0.34), z - 0.34), (x + 0.12, tilt(z - 0.34), z - 0.34)]
    m._face(face, c, UV)


# --- the hall to the covered way ----------------------------------------------------------------


@module("lobby.shell")
def lobby_shell():
    m = Module("lobby.shell")
    door, y = WEST_DOORS["hall"], PLAN["hall"][1]
    into = (TO_HALL[0] + 7.5 - y, TO_HALL[1] + 7.5 - y, 0.0, DOOR)
    hollow(m, "hall", "floor.pale", {"east": [into], "west": [there(door, "hall", 1)], "north": []}, ((1.0, "panel.wood"), (99.0, "plaster")), outer="west north", skirting="wood.dark")
    frame_out(m, there(door, "hall", 1))
    return m


@module("lobby.fit")
def lobby_fit():
    """Mats, a rack for shoes, a vending machine, a bench, notices."""
    m = Module("lobby.fit")
    _, _, w, d = PLAN["hall"]
    pick, north, e = random.Random(109), d - 0.02, w - SKIN
    a, b = 36.98 - 33.5, 38.78 - 33.5
    m.box(0.25, a, 0.0025, 1.45, b, 0.014, "rubber", "bottom")
    # two machines that sell drinks, looking north
    for x, key in ((1.0, "red"), (2.2, "steel.white")):
        m.slab(x, SKIN + 0.05, 0.03, x + 1.05, SKIN + 0.78, 1.83, key, 0.03)
        y = SKIN + 0.78
        plate(m, "tube.off", x + 0.08, 0.98, x + 0.97, 1.72, ("north", y + 0.003))
        for row in range(3):
            for i in range(8):
                cx = x + 0.15 + 0.107 * i
                m.rod((cx, y + 0.006, 1.05 + 0.23 * row), "z", 0.13, 0.024, pick.choice(("red", "bin.blue", "paint.green", "lemon", "steel", "cloth.navy", "wood.dark")), 8)
                m.box(cx - 0.02, y, 1.02 + 0.23 * row, cx + 0.02, y + 0.008, 1.035 + 0.23 * row, "red", "south")
        m.box(x + 0.12, y, 0.2, x + 0.7, y + 0.012, 0.42, "black", "south")
        m.box(x + 0.78, y, 0.6, x + 0.95, y + 0.014, 0.9, "steel", "south")
        m.solid(x, SKIN, 0, x + 1.05, SKIN + 0.8, 1.83)
    m.slab(3.4, SKIN + 0.1, 0, 3.75, SKIN + 0.45, 0.8, "bin.blue", 0.03)
    m.rod((3.575, SKIN + 0.45, 0.62), "y", 0.004, 0.075, "black", 14)
    m.solid(3.4, SKIN + 0.1, 0, 3.75, SKIN + 0.45, 0.8)
    part = Module("bench")
    bench(part, 0, 2.4, 0, "wood")
    put(m, part, 2.0, north - 0.3, 0)
    board = Module("board")
    notice_board(board, 0, 0, 2.5, 1.0, 1.95, 1, [("news", 0.42, 0.59), ("club", 0.42, 0.59), ("career", 0.42, 0.59), ("notice.heat", 0.42, 0.59), ("library", 0.42, 0.59)], pick)
    put(m, board, 1.9, north, 3)
    plant(m, 0.45, 0.6, 1.5, pick)
    named(m, "体育館", "x", e, -1, sum(TO_HALL[:2]) / 2 + 7.5 - 33.5, DOOR + 0.16, 0.2)
    m.contact(0.05, 0.05, w - 0.1, d - 0.05, 0.002, strength=0.75)
    return m


# --- stairs -------------------------------------------------------------------------------------


@module("gymstair.lamps")
def gymstair_lamps():
    return stair_lamps("gymstair.lamps", False)


@module("gymstair.lamps.lit")
def gymstair_lamps_lit():
    return stair_lamps("gymstair.lamps.lit", True)


def stair_lamps(name, lit):
    """One on each storey."""
    m = Module(name)
    m.eyes = ((-60.0, -60.0, -8.0), (60.0, 60.0, 2.6))
    x, y = BAY / 2, 6.3
    for z in (2.7, 2 * STOREY - 0.3):
        if not lit:
            m.box(x - 0.62, y - 0.11, z - 0.05, x + 0.62, y + 0.11, z, "steel.white", "top")
        for side in (-0.055, 0.055):
            half = 0.593 if lit else 0.59
            m.rod((x - half, y + side, z - 0.075), "x", 2 * half, 0.0195 if lit else 0.016, "tube.on" if lit else "tube.off", 6)
    return m


@module("gymstair.shell")
def gymstair_shell():
    """What closes the stair (kit.py: stair.*) towards the rooms beside it and above."""
    m = Module("gymstair.shell")
    level(m, "ceiling.board", SKIN, 0.02, BAY - SKIN, 7.42, 2 * STOREY - 0.3, up=False)
    return m


# --- the covered way ----------------------------------------------------------------------------

WAY = (15.0, 2.4)


@module("way.shell")
def way_shell():
    """A roof on steel posts over a strip of concrete, from the porch of a building to the gymnasium;
    x along it, from its west end."""
    m = Module("way.shell")
    w, d = WAY
    m.box(0, 0, -0.16, w, d, 0, "cement", "bottom", solid=True)
    m.box(0.0, d / 2 - 0.55, 0, w, d / 2 + 0.55, 0.003, "grip", "bottom")
    m.ramp(0, w, (-0.6, -0.16), (0, 0))
    m.ramp(0, w, (d + 0.6, -0.16), (d, 0))
    n = 5
    for i in range(n + 1):
        x = 0.12 + (w - 0.3) * i / n
        for y in (0.1, d - 0.1):
            m.box(x - 0.045, y - 0.045, 0.012, x + 0.045, y + 0.045, 2.95, "paint.green", "bottom top", solid=True, turn=True)
            m.box(x - 0.1, y - 0.095, 0, x + 0.1, y + 0.095, 0.012, "steel", "bottom")
        m.box(x - 0.04, -0.15, 2.95, x + 0.04, d + 0.15, 3.05, "paint.green", "")
    for y in (0.06, d / 2 - 0.04, d - 0.14):
        m.box(0, y, 3.05, w, y + 0.08, 3.11, "paint.green", "")
    m.box(-0.1, -0.3, 3.11, w + 0.02, d + 0.3, 3.15, "roof.steel", "", turn=True)
    # the gutter, and its pipe
    m.box(-0.1, d + 0.3, 3.05, w + 0.02, d + 0.4, 3.15, "steel.white", "")
    m.rod((w - 0.4, d + 0.35, 0), "z", 3.05, 0.035, "steel.white", 8, caps=False)
    # planks on the windy side, up to the hip
    for i in range(n):
        x0, x1 = 0.12 + (w - 0.3) * i / n + 0.06, 0.12 + (w - 0.3) * (i + 1) / n - 0.06
        for z in (0.35, 0.62, 0.89):
            m.box(x0 - 0.02, d - 0.12, z, x1 + 0.02, d - 0.08, z + 0.2, "wood", "east west")
        m.solid(x0, d - 0.13, 0, x1, d - 0.07, 1.15)
    return m


# --- the building from outside ------------------------------------------------------------------


@module("gym.outside")
def gym_outside():
    """Outer walls and roofs. Windows and doors in them belong to the rooms behind."""
    m = Module("gym.outside")
    ax, ay, aw, ad = PLAN["arena"]
    low, high, foot = 3.5, EAVE + 0.35, -0.5
    end = LONG
    paint, base = "concrete", ((0.35, "cement"), (99.0, "concrete"))

    def face(plane, front, back, a, b, z0, z1, holes=(), bands=base):
        wall(m, plane, front, back, a, b, z0, z1, holes, bands, reveal=paint)

    def footing(plane, front, back, a, b, holes=()):
        for s, t in _between(a, b, [h for h in holes if h[2] < 0.05]):
            wall(m, plane, front, back, s, t, foot, -0.001, (), ((99.0, "cement"),))
        for h in holes:
            if h[2] < 0.05:
                wall(m, plane, front, back, h[0], h[1], foot, -0.001, (), ((99.0, "cement"),))

    west = [h for hs in WEST_WINDOWS.values() for h in hs] + list(WEST_DOORS.values())
    south = [h for hs in SOUTH_WINDOWS.values() for h in hs]
    # the low part: west, its north end, and the south except where the stairs have their own front
    face("x", -OUT, 0.0, -OUT, 39.5 + OUT, 0, low, west)
    footing("x", -OUT, 0.0, -OUT, 39.5 + OUT, west)
    face("y", 39.5 + OUT, 39.5, -OUT, ax - OUT, 0, low)
    footing("y", 39.5 + OUT, 39.5, -OUT, ax - OUT)
    for a, b in ((-OUT, 10.0), (14.5, WIDE + OUT)):
        face("y", -OUT, 0.0, a, b, 0, low, south)
        footing("y", -OUT, 0.0, a, b)
    face("x", WIDE + OUT, WIDE, -OUT, ay - OUT, 0, low)
    footing("x", WIDE + OUT, WIDE, -OUT, ay - OUT)
    # the tower of the stairs above them
    tower = 2 * STOREY + 0.1
    for x, way in ((10.0, -1), (14.5, 1)):
        wall(m, "x", x + way * 0.12, x, -OUT, ay - OUT, low - 0.2, tower, (), ((99.0, paint),))
    m.box(10.0 - 0.3, -0.55, tower, 14.5 + 0.3, ay - OUT, tower + 0.16, paint, "north")
    m.solid(9.7, -0.5, tower, 14.8, ay, tower + 0.16)
    wall(m, "y", -OUT + 0.02, 0.0, 10.0, 14.5, 2 * STOREY, tower, (), ((99.0, paint),), solid=False)
    # roofs of the low part, behind a parapet
    for x0, y0, x1, y1 in ((0.0, 0.0, 9.88, ay - OUT), (14.62, 0.0, WIDE, ay - OUT), (0.0, ay - OUT, ax - OUT, 39.5)):
        level(m, "roof.coat", x0, y0, x1, y1, low - 0.25)
        m.solid(x0, y0, low - 0.45, x1, y1, low - 0.25)
    for c in (("x", 0.0, -OUT, 0.0, 39.5, 1), ("x", WIDE, WIDE + OUT, 0.0, ay - OUT, -1), ("y", 0.0, -OUT, 0.0, 9.88, 1), ("y", 0.0, -OUT, 14.62, WIDE, 1), ("y", 39.5, 39.5 + OUT, 0.0, ax - OUT, -1)):
        _flat(m, paint, c[0], c[1], c[5], c[3], c[4], low - 0.25, low)
    cap = lambda x0, y0, x1, y1: m.box(x0, y0, low, x1, y1, low + 0.05, "steel.white", "bottom")
    cap(-OUT - 0.04, -OUT - 0.04, 0.03, 39.5 + OUT + 0.04)
    cap(0.03, 39.47, ax - OUT, 39.5 + OUT + 0.04)
    cap(0.03, -OUT - 0.04, 9.88, 0.03)
    cap(14.62, -OUT - 0.04, WIDE + OUT + 0.04, 0.03)
    cap(WIDE - 0.03, 0.03, WIDE + OUT + 0.04, ay - OUT)
    # the high part
    shift = lambda holes: [(h[0] + ay, h[1] + ay, *h[2:]) for h in holes]
    upper, lower = shift(HIGH), shift([*VENTS, ESCAPE])
    face("x", WIDE + OUT, WIDE, ay - OUT, end + OUT, 0, high, upper + lower)
    footing("x", WIDE + OUT, WIDE, ay - OUT, end + OUT, lower)
    face("x", ax - OUT, ax, ay - OUT, 39.5 + OUT, low - 0.25, high, upper)
    face("x", ax - OUT, ax, 39.5 + OUT, end + OUT, 0, high)
    footing("x", ax - OUT, ax, 39.5 + OUT, end + OUT)
    face("y", end + OUT, end, ax - OUT, WIDE + OUT, 0, high)
    footing("y", end + OUT, end, ax - OUT, WIDE + OUT)
    face("y", ay - OUT, ay, ax - OUT, 9.88, low - 0.25, high)
    face("y", ay - OUT, ay, 14.62, WIDE + OUT, low - 0.25, high)
    face("y", ay - OUT, ay, 9.88, 14.62, tower, high)
    middle, top = (ax + WIDE) / 2, RIDGE + 0.35
    for y, way in ((ay - OUT, -1), (end + OUT, 1)):
        c = [(ax - OUT, y, high), (WIDE + OUT, y, high), (middle, y, top)]
        c = c if way < 0 else c[::-1]
        m._face(paint, c, [(p[0], p[2]) for p in c])
    slope = (top - high) / (middle - ax + OUT)
    y0, y1, lap, thick = ay - 0.9, end + 0.9, 0.6, 0.16
    for way in (-1, 1):
        x1 = middle + way * (middle - ax + OUT + lap)
        z1 = high - slope * lap
        over = [(middle, y0, top + thick), (x1, y0, z1 + thick), (x1, y1, z1 + thick), (middle, y1, top + thick)]
        under = [(middle, y0, top), (x1, y0, z1), (x1, y1, z1), (middle, y1, top)]
        uv = [(p[1], abs(p[0] - middle)) for p in over]
        if way < 0:
            m._face("roof.steel", over[::-1], uv[::-1])
            m._face("steel.white", under, uv)
        else:
            m._face("roof.steel", over, uv)
            m._face("steel.white", under[::-1], uv[::-1])
        for y, looks in ((y0, -1), (y1, 1)):
            c = [(middle, y, top), (x1, y, z1), (x1, y, z1 + thick), (middle, y, top + thick)]
            flip = (looks < 0) == (way > 0)
            m._face("steel.white", c if flip else c[::-1], [(p[0], p[2]) for p in (c if flip else c[::-1])])
        a, b = sorted((x1, x1 + way * 0.16))
        m.box(a, y0, z1 + 0.0, b, y1, z1 + thick, "steel.white", "")
        for y in (ay + 5.33, ay + 21.33, end - 1.2) if way > 0 else (ay + 5.33, ay + 21.33):
            wall_x = WIDE + OUT + 0.06 if way > 0 else ax - OUT - 0.06
            down = 0.0 if way > 0 else low - 0.2
            m.rod((wall_x, y + 0.35, down), "z", z1 - down + 0.05, 0.045, "steel.white", 6, caps=False)
            m.tube((wall_x, y + 0.35, z1 + 0.02), (x1, y + 0.35, z1 + 0.05), 0.045, "steel.white", sides=6)
    m.box(middle - 0.2, y0 - LIP, top + thick - 0.02, middle + 0.2, y1 + LIP, top + thick + 0.07, "roof.steel", "bottom")
    m.solid(ax - OUT, ay - OUT, high, WIDE + OUT, end + OUT, top + thick)
    # columns, sills, what the rain left
    for k in range(7):
        y = ay + 32.0 * k / 6
        m.box(WIDE + OUT, y - 0.2, 0, WIDE + OUT + 0.22, y + 0.2, high - 0.05, paint, "west bottom")
        m.box(WIDE + OUT, y - 0.22, foot, WIDE + OUT + 0.24, y + 0.22, 0.0, "cement", "west bottom")
        m.box(ax - OUT - 0.22, y - 0.2, low - 0.25, ax - OUT, y + 0.2, high - 0.05, paint, "east bottom")
    for a, b, z0, z1 in upper:
        m.box(WIDE + OUT, a - 0.03, z0 - 0.05, WIDE + OUT + 0.07, b + 0.03, z0, "alu", "west")
        m.box(ax - OUT - 0.07, a - 0.03, z0 - 0.05, ax - OUT, b + 0.03, z0, "alu", "east")
        for x, way in ((WIDE + OUT + 0.004, 1), (ax - OUT - 0.004, -1)):
            c = [(x, a, 3.4), (x, b, 3.4), (x, b, z0 - 0.06), (x, a, z0 - 0.06)]
            m._face("stain", c if way > 0 else c[::-1], UV if way > 0 else UV[::-1])
    for a, b, z0, z1 in [h for hs in WEST_WINDOWS.values() for h in hs]:
        m.box(-OUT - 0.06, a - 0.03, z0 - 0.04, -OUT, b + 0.03, z0, "alu", "east")
    for a, b, z0, z1 in south:
        m.box(a - 0.03, -OUT - 0.06, z0 - 0.04, b + 0.03, -OUT, z0, "alu", "north")
        plate(m, "stain", a, 0.0, b, z0 - 0.05, ("south", -OUT - 0.004))
    # louvres below the ridge and what the building is
    m.box(middle - 0.9, ay - OUT - 0.04, 9.75, middle + 0.9, ay - OUT, 10.25, "steel.white", "north")
    for i in range(5):
        m.box(middle - 0.84, ay - OUT - 0.06, 9.8 + 0.085 * i, middle + 0.84, ay - OUT - 0.04, 9.84 + 0.085 * i, "steel", "north")
    face_ = letters("体育館", 4.4, 1.3, 1.15, (0.16, 0.2, 0.24), (0.737, 0.71, 0.647), 0.85)
    plate(m, face_, middle - 2.2, 7.2, middle + 2.2, 8.5, ("south", ay - OUT - 0.006))
    # canopies over the doors to the covered ways, above their roofs' ends
    for a, b, *_ in WEST_DOORS.values():
        m.box(-OUT - 0.5, a - 0.5, 2.62, -OUT, b + 0.5, 2.74, paint, "east")
    a, b = ESCAPE[0] + ay, ESCAPE[1] + ay
    m.box(WIDE + OUT, a - 0.4, 2.3, WIDE + OUT + 1.0, b + 0.4, 2.4, paint, "west")
    m.box(WIDE + OUT, a - 0.3, -0.5, WIDE + OUT + 1.2, b + 0.3, 0, "cement", "west bottom", solid=True)
    m.ramp(WIDE + OUT, WIDE + OUT + 1.2, (b + 0.9, -0.16), (b + 0.3, 0))
    m.ramp(WIDE + OUT, WIDE + OUT + 1.2, (a - 0.9, -0.16), (a - 0.3, 0))
    m.box(WIDE, a, -0.2, WIDE + OUT, b, 0.002, "terrazzo", "bottom", solid=True)
    return m


def _between(a, b, holes):
    """The stretches from `a` to `b` beside the holes."""
    run = a
    for s, t in sorted(h[:2] for h in holes):
        if s > run:
            yield run, s
        run = max(run, t)
    if b > run:
        yield run, b


# --- doors --------------------------------------------------------------------------------------


@module("door.steel")
def door_steel():
    """A flush steel door with a narrow pane, 0.9 m wide; its origin is on the hinge."""
    m = Module("door.steel")
    w, h, t = 0.895, DOOR - 0.01, 0.04
    a, b = -t / 2, t / 2
    x0, x1, z0, z1 = w - 0.27, w - 0.13, 1.1, 1.75
    for c in ((0, 0.012, x0, h), (x1, 0.012, w, h), (x0, 0.012, x1, z0), (x0, z1, x1, h)):
        m.box(c[0], a, c[1], c[2], b, c[3], "paint.door")
    quad = [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]
    m._face("glass.frost", quad, UV)
    m._face("glass.frost", [quad[1], quad[0], quad[3], quad[2]], UV)
    m.box(0.05, a - 0.002, 0.03, w - 0.05, b + 0.002, 0.2, "steel", "")
    for way in (-1, 1):
        y = b if way > 0 else a
        lo, hi = sorted((y, y + way * 0.01))
        m.box(w - 0.09, lo, 0.92, w - 0.045, hi, 1.08, "steel", "")
        lo, hi = sorted((y + way * 0.035, y + way * 0.05))
        m.box(w - 0.18, lo, 0.99, w - 0.055, hi, 1.01, "steel", "")
        lo, hi = sorted((y + way * 0.01, y + way * 0.036))
        m.box(w - 0.072, lo, 0.992, w - 0.058, hi, 1.008, "steel", "")
    return m


@module("door.store")
def door_store():
    """One leaf of the sliding doors to the store: ribbed steel, 1.82 m wide; its origin is its lower
    west corner."""
    m = Module("door.store")
    w, h, t = 1.82, 2.48, 0.045
    a, b = -t / 2, t / 2
    m.box(0, a, 0.015, w, b, h, "paint.green", "")
    for z in (0.015, 0.8, 1.6, h - 0.08):
        for y0, y1, skip in ((a - 0.012, a, "north"), (b, b + 0.012, "south")):
            m.box(0, y0, z, w, y1, z + 0.08, "paint.green", skip)
    for x in (0.0, w / 2 - 0.04, w - 0.08):
        for y0, y1, skip in ((a - 0.011, a, "north"), (b, b + 0.011, "south")):
            m.box(x, y0, 0.1, x + 0.08, y1, h - 0.08, "paint.green", skip, turn=True)
    for x in (0.1, w - 0.14):
        for y0, y1 in ((a - 0.05, a - 0.035), (b + 0.035, b + 0.05)):
            m.box(x, y0, 0.9, x + 0.03, y1, 1.25, "steel", "")
        for y0, y1 in ((a - 0.05, a), (b, b + 0.05)):
            for z in (0.92, 1.21):
                m.box(x + 0.005, y0, z, x + 0.025, y1, z + 0.018, "steel", "")
    for x in (0.25, w - 0.25):
        m.box(x - 0.03, -0.012, h, x + 0.03, 0.012, h + 0.06, "steel", "bottom")
    return m
