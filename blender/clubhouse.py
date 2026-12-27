"""The clubhouse: two storeys of small rooms side by side, each with a door to an open gallery, stairs
at the east end (site/buildings/e.json). Its rooms are spaces, so each module lies in the space of its
room: x east, y north from the room's south-west corner."""
import math
import random

from annex import bench, mats, shoe, steel_lockers
from gym import DOOR, LIP, _cells, _flat, ball, floor, glazed, level, named, swing_frame, wall
from office import folding_chair
from parts import battens, letters, module, plate
from shapes import Module


ROOM = (4.5, 5.2)
HIGH = 2.55
STOREY = 2.9
GALLERY = (21.4, 1.8)
ROWS = 4  # rooms on each storey
IN, FRONT, REAR = 0.08, -0.07, 5.3  # faces of the walls in a room's space: inside, and outside
ENTRY = (0.35, 1.25, 0.0, DOOR)
SMALL = (1.9, 3.9, 1.35, 2.05)  # window to the gallery
LARGE = (0.8, 3.7, 0.95, 2.05)  # and to the north
GROUND = -0.16
STEPS, TREAD = 18, 0.28
FLIGHT = (18.9, 20.2)  # x of the stairs
PLATES = (("野球部", "サッカー部", "テニス部", "陸上部"), ("軽音楽部", "写真部", "漫画研究部", "天文部"))


@module("clubroom.shell")
def clubroom_shell():
    m = Module("clubroom.shell")
    w, d = ROOM
    x0, x1, y0, y1 = IN, w - IN, IN, d - IN
    floor(m, "floor.vinyl", w, d)
    level(m, "ceiling.board", x0, y0, x1, y1, HIGH, up=False)
    paint = ((99.0, "plaster"),)
    wall(m, "x", x0, 0.0, y0, y1, 0, HIGH, (), paint)
    wall(m, "x", x1, w, y0, y1, 0, HIGH, (), paint)
    wall(m, "y", y0, FRONT, x0, x1, 0, HIGH, [ENTRY, SMALL], paint)
    wall(m, "y", y1, REAR, x0, x1, 0, HIGH, [LARGE], paint)
    for a, b in ((x0, ENTRY[0] - 0.06), (ENTRY[1] + 0.06, x1)):
        m.box(a, y0, 0, b, y0 + 0.012, 0.08, "rubber", "bottom south")
    m.box(x0, y1 - 0.012, 0, x1, y1, 0.08, "rubber", "bottom north")
    for a, b, side in ((x0, x0 + 0.012, "west"), (x1 - 0.012, x1, "east")):
        m.box(a, y0 + 0.012, 0, b, y1 - 0.012, 0.08, "rubber", "bottom " + side)
    glazed(m, "y", REAR - 0.07, 1, LARGE, 2)
    glazed(m, "y", FRONT + 0.06, -1, SMALL, 2, glass="glass.frost")
    m.box(LARGE[0], y1 - 0.03, LARGE[2] - 0.03, LARGE[1], REAR - 0.12, LARGE[2] + LIP, "wood", "")
    swing_frame(m, "y", (IN + FRONT) / 2, ENTRY[0], ENTRY[1], DOOR)
    return m


def table(m, x0, y0, x1, y1, key="desk"):
    m.slab(x0, y0, 0.67, x1, y1, 0.7, key, 0.02)
    for x in (x0 + 0.07, x1 - 0.07):
        for y in (y0 + 0.07, y1 - 0.07):
            m.tube((x, y, 0), (x, y, 0.67), 0.014, "steel")
    m.solid(x0, y0, 0, x1, y1, 0.7)


def crate(m, x, y, key, z=0.0):
    """Of plastic, open; half a metre long."""
    m.box(x - 0.25, y - 0.18, z, x + 0.25, y + 0.18, z + 0.28, key, "top bottom")
    level(m, "black", x - 0.24, y - 0.17, x + 0.24, y + 0.17, z + 0.03)
    for a, b, c, e in ((-0.25, -0.18, 0.25, -0.165), (-0.25, 0.165, 0.25, 0.18), (-0.25, -0.165, -0.235, 0.165), (0.235, -0.165, 0.25, 0.165)):
        m.box(x + a, y + b, z + 0.26, x + c, y + e, z + 0.285, key, "bottom")


def bag(m, x, y, yaw, key, z=0.0):
    m.slab(x - 0.3, y - 0.15, z, x + 0.3, y + 0.15, z + 0.29, key, 0.09, yaw=(yaw, x, y))
    m.box(x - 0.12, y - 0.012, z + 0.29, x + 0.12, y + 0.012, z + 0.32, "black", "bottom", yaw=(yaw, x, y))


@module("clubroom.field")
def clubroom_field():
    """Of a team that plays outdoors with bats and gloves, or could: lockers, a bench, crates, helmets."""
    m = Module("clubroom.field")
    w, d = ROOM
    pick, e, n = random.Random(181), w - IN, d - IN
    steel_lockers(m, e, 1.5, 4.5, -1, pick, 7)
    bench(m, 1.55, 3.35, 2.75)
    bag(m, 2.0, 2.75, 4, "cloth.navy", 0.42)
    bag(m, 3.45, 1.0, 92, "black")
    # a rack with bats against the west wall
    for z in (0.12, 0.62):
        m.box(IN, 2.2, z, IN + 0.24, 3.5, z + 0.03, "wood", "west")
    for y in (2.2, 3.47):
        m.box(IN, y, 0, IN + 0.24, y + 0.03, 0.9, "wood", "west bottom", turn=True)
    for i in range(7):
        y, lean = 2.36 + 0.17 * i, pick.uniform(-0.02, 0.02)
        m.tube((IN + 0.13, y, 0.15), (IN + 0.12, y + lean, 0.7), 0.03, pick.choice(("wood", "steel", "black", "wood")), sides=6)
        m.tube((IN + 0.12, y + lean, 0.7), (IN + 0.11, y + lean, 0.97), 0.013, "black", sides=5)
    m.solid(IN, 2.2, 0, IN + 0.26, 3.5, 0.95)
    # helmets on a shelf above it, gloves on hooks below
    m.box(IN, 2.1, 1.55, IN + 0.32, 3.7, 1.575, "wood", "west")
    for i in range(5):
        y = 2.28 + 0.31 * i
        m.ball((IN + 0.17, y, 1.655), 0.115, "cloth.navy", 10, 6, 0.95)
        m.slab(IN + 0.2, y - 0.09, 1.6, IN + 0.35, y + 0.09, 1.615, "cloth.navy", 0.04)
    for i in range(4):
        y = 2.35 + 0.36 * i
        m.slab(IN + 0.02, y - 0.11, 1.12, IN + 0.1, y + 0.1, 1.38, "leather" if i % 2 else "wood.red", 0.03)
    # crates with balls, buckets, a broom for the yard
    for x, key in ((0.62, "bin.blue"), (1.2, "bin.blue")):
        crate(m, x, n - 0.24, key)
        for k in range(8):
            m.ball((x - 0.17 + 0.11 * (k % 4) + pick.uniform(-0.01, 0.01), n - 0.33 + 0.15 * (k // 4), 0.24 + pick.uniform(0, 0.03)), 0.037, "ceramic", 7, 5)
    m.tube((2.05, n - 0.3, 0.02), (2.2, n - 0.05, 1.5), 0.014, "wood", sides=5)
    m.box(1.7, n - 0.36, 0.0, 2.4, n - 0.28, 0.08, "wood.dark", "")
    m.slab(2.75, n - 0.5, 0, 3.4, n - 0.1, 0.26, "canvas", 0.12)
    for i, key in enumerate(("cloth.white", "cloth.navy", "cloth.white", "black")):
        for s in (0.0, 0.11):
            shoe(m, 1.75 + 0.36 * i + s, 2.33 + pick.uniform(-0.02, 0.02), 0, 90 + pick.uniform(-12, 12), key)
    face = letters("全力疾走", 1.5, 0.42, 0.31, (0.1, 0.09, 0.08), (0.9, 0.87, 0.78), 0.85)
    plate(m, face, 2.1, 2.1, 3.6, 2.5, ("north", IN + 0.003))
    m.print("whiteboard", (IN + 0.012, 1.35 + 0.25, 1.1), 0.9, "east", 0.66)
    m.contact(0.1, 0.1, w - 0.1, d - 0.1, 0.0025, 512, strength=0.8)
    return m


@module("clubroom.track")
def clubroom_track():
    """Shelves of balls and cones, a mat, a bench, a bicycle pump: for running and kicking."""
    m = Module("clubroom.track")
    w, d = ROOM
    pick, e, n = random.Random(183), w - IN, d - IN
    # shelves of steel along the east wall
    a, b = e - 0.5, e
    for y in (1.6, 3.1, 4.6):
        for x in (a, b - 0.035):
            m.box(x, y, 0, x + 0.035, y + 0.035, 1.9, "steel", "bottom")
    for z in (0.15, 0.72, 1.29, 1.86):
        m.box(a + 0.004, 1.6, z - 0.025, b - 0.004, 4.635, z, "steel", "")
        for i in range(5):
            y = 1.92 + 0.6 * i
            kind = pick.random()
            if z < 0.8 or kind < 0.4:
                r = 0.11
                m.ball((a + 0.25, y - 0.12, z + r), r, pick.choice(("ceramic", "ball.volley", "ball.orange")), 9, 6)
                m.ball((a + 0.22, y + 0.13, z + r), r, pick.choice(("ceramic", "ceramic", "ball.volley", "bin.blue")), 9, 6)
            elif kind < 0.75:
                m.slab(a + 0.05, y - 0.22, z, b - 0.05, y + 0.2, z + pick.uniform(0.2, 0.36), "cardboard", 0.012)
            else:
                m.slab(a + 0.08, y - 0.2, z, b - 0.08, y + 0.2, z + 0.2, pick.choice(("cloth.navy", "cloth.red", "cloth.white")), 0.07)
    m.solid(a, 1.6, 0, b, 4.64, 1.9)
    mats(m, 0.35, 3.3, 1.35, 4.95, 0, 3, pick, "mat.green")
    m.solid(0.35, 3.3, 0, 1.35, 4.95, 0.18)
    bench(m, 1.7, 3.2, n - 0.3)
    bag(m, 2.1, n - 0.3, 3, "cloth.red", 0.42)
    bag(m, 2.9, 1.0, 12, "cloth.navy")
    # cones inside each other, a ladder for quick feet, stopwatches on hooks
    for x, k in ((0.45, 5), (0.8, 4)):
        for i in range(k):
            m.slab(x - 0.14, 2.7 - 0.14, 0.05 * i, x + 0.14, 2.7 + 0.14, 0.05 * i + 0.02, "red", 0.03)
        m.cone((x, 2.7, 0.05 * (k - 1) + 0.02), 0.32, 0.1, "red", 10)
    m.box(IN, 1.5, 1.6, IN + 0.02, 2.6, 1.68, "wood", "west")
    for i in range(5):
        y = 1.6 + 0.22 * i
        m.tube((IN + 0.03, y, 1.6), (IN + 0.03, y, 1.32), 0.004, "red", sides=3)
        m.rod((IN + 0.02, y, 1.28), "x", 0.02, 0.035, "black", 10)
    m.print("club", (IN + 0.003, 3.2, 1.25), 0.5, "east", tilt=-1)
    m.print("festival", (IN + 0.003, 4.0, 1.3), 0.48, "east", tilt=1)
    face = letters("自己新", 1.2, 0.42, 0.31, (0.1, 0.09, 0.08), (0.9, 0.87, 0.78), 0.85)
    plate(m, face, 2.2, 2.1, 3.4, 2.5, ("north", IN + 0.003))
    m.contact(0.1, 0.1, w - 0.1, d - 0.1, 0.0025, 512, strength=0.8)
    return m


def guitar(m, x, y, z, key, way=1):
    """On a stand, its strings towards `way` along x."""
    lean = lambda h: x - way * 0.22 * h
    body = [(-0.17, 0.0), (0.17, 0.0), (0.2, 0.12), (0.14, 0.24), (0.17, 0.4), (0.06, 0.38), (-0.06, 0.38), (-0.15, 0.46), (-0.14, 0.24), (-0.2, 0.12)]
    front = [(lean(h) + way * 0.022, y + a * way, z + 0.2 + h) for a, h in body]
    back = [(lean(h) - way * 0.022, y + a * way, z + 0.2 + h) for a, h in body]
    m._face(key, front, body)
    m._face(key, back[::-1], body[::-1])
    for i in range(len(body)):
        k = (i + 1) % len(body)
        m._face(key, [back[i], back[k], front[k], front[i]], [(0, 0), (0.1, 0), (0.1, 0.04), (0, 0.04)])
    a, b = (lean(0.36) + way * 0.03, y, z + 0.56), (lean(0.98) + way * 0.03, y, z + 1.18)
    m.tube(a, b, 0.022, "wood.red")
    m.box(b[0] - 0.015, y - 0.045, b[2] - 0.01, b[0] + 0.015, y + 0.045, b[2] + 0.16, "wood.dark", "")
    m.box(lean(0.2) + (0.022 if way > 0 else -0.026), y - 0.05, z + 0.34, lean(0.2) + (0.026 if way > 0 else -0.022), y + 0.05, z + 0.48, "black", "")
    for s in (-0.14, 0.14):
        m.tube((x + way * 0.12, y + s, z), (x - way * 0.1, y + s * 0.6, z + 0.5), 0.01, "black")
    m.tube((x + way * 0.05, y - 0.13, z + 0.18), (x + way * 0.05, y + 0.13, z + 0.18), 0.01, "black")


def drums(m, x, y):
    """The drummer sits in the north and looks south."""
    def skin(at, r, z0, z1, key):
        m.rod((*at, z0), "z", z1 - z0, r, key, 14, caps=False)
        ring = [(math.cos(math.tau * i / 14), math.sin(math.tau * i / 14)) for i in range(14)]
        m._face("paper", [(at[0] + r * a, at[1] + r * b, z1) for a, b in ring], ring)

    m.rod((x, y - 0.2, 0.29), "y", 0.4, 0.28, "cloth.red", 18)
    m.rod((x, y - 0.205, 0.29), "y", 0.02, 0.262, "paper", 18)
    for sx, sy, r, z0, z1 in ((-0.24, 0.0, 0.15, 0.62, 0.82), (0.17, 0.0, 0.165, 0.62, 0.84), (-0.52, 0.42, 0.18, 0.5, 0.63), (0.62, 0.36, 0.2, 0.18, 0.58)):
        skin((x + sx, y + sy), r, z0, z1, "steel" if z1 == 0.63 else "cloth.red")
        for k in range(3):
            t = math.tau * k / 3 + 0.4
            m.tube((x + sx + 0.8 * r * math.cos(t), y + sy + 0.8 * r * math.sin(t), 0), (x + sx + 0.8 * r * math.cos(t), y + sy + 0.8 * r * math.sin(t), z0 + 0.02), 0.009, "steel", sides=3)
    for sx, sy, r, z in ((-0.75, 0.15, 0.18, 0.86), (-0.7, -0.25, 0.22, 1.18), (0.72, -0.2, 0.25, 1.12)):
        m.tube((x + sx, y + sy, 0.02), (x + sx, y + sy, z + 0.05), 0.011, "steel")
        for k in range(3):
            t = math.tau * k / 3
            m.tube((x + sx + 0.2 * math.cos(t), y + sy + 0.2 * math.sin(t), 0.0), (x + sx, y + sy, 0.3), 0.008, "steel", sides=3)
        m.cone((x + sx, y + sy, z), 0.035, r, "brass", 14)
        ring = [(math.cos(math.tau * i / 14), -math.sin(math.tau * i / 14)) for i in range(14)]
        m._face("brass", [(x + sx + r * a, y + sy + r * b, z) for a, b in ring], ring)
    m.rod((x + 0.05, y + 0.72, 0.43), "z", 0.07, 0.16, "black", 12)
    m.tube((x + 0.05, y + 0.72, 0), (x + 0.05, y + 0.72, 0.43), 0.025, "steel", sides=6)
    m.solid(x - 0.85, y - 0.45, 0, x + 0.9, y + 0.55, 1.1)


@module("clubroom.band")
def clubroom_band():
    """Drums, amplifiers, guitars, egg boxes on the wall for the neighbours' sake."""
    m = Module("clubroom.band")
    w, d = ROOM
    pick, e, n = random.Random(187), w - IN, d - IN
    mats(m, 1.35, 3.0, 3.95, 5.0, 0, 1, pick, "carpet", 0.008)
    drums(m, 2.65, 3.85)
    for y, h, key in ((1.7, 0.55, "black"), (2.45, 0.8, "black")):
        a = e - 0.34
        m.slab(a, y - 0.3, 0.02, e - 0.03, y + 0.3, h, key, 0.02)
        m.box(a - 0.004, y - 0.26, 0.06, a, y + 0.26, h - 0.14, "cloth.grey", "east")
        m.box(a - 0.006, y - 0.26, h - 0.11, a, y + 0.26, h - 0.03, "steel", "east")
        for k in range(6):
            m.rod((a - 0.022, y - 0.2 + 0.08 * k, h - 0.07), "x", 0.016, 0.012, "black", 6)
    m.solid(e - 0.38, 1.4, 0, e, 2.75, 0.8)
    for y, key in ((2.0, "cloth.red"), (2.62, "ceramic"), (3.25, "wood.dark")):
        guitar(m, IN + 0.38, y, 0, key)
    m.solid(IN, 1.8, 0, IN + 0.5, 3.45, 1.0)
    # an old sofa below the window to the gallery
    m.slab(2.0, IN + 0.05, 0.1, 3.7, IN + 0.8, 0.4, "leather", 0.06)
    m.slab(2.0, IN + 0.02, 0.4, 3.7, IN + 0.24, 0.78, "leather", 0.06)
    for x in (2.0, 3.56):
        m.slab(x, IN + 0.05, 0.4, x + 0.14, IN + 0.8, 0.56, "leather", 0.05)
    m.solid(2.0, IN, 0, 3.7, IN + 0.8, 0.45)
    m.print("page", (2.7, IN + 0.55, 0.403), 0.3, "up", tilt=24)
    # a stand for notes, a microphone, cables
    x, y = 1.55, 2.35
    m.tube((x, y, 0.02), (x, y, 1.42), 0.011, "black")
    m.rod((x, y, 0), "z", 0.03, 0.14, "black", 12)
    m.tube((x, y, 1.42), (x + 0.1, y - 0.05, 1.5), 0.016, "steel", sides=5)
    m.ball((x + 0.12, y - 0.06, 1.515), 0.03, "steel", 8, 5)
    line = [(e - 0.4, 2.2), (3.3, 1.75), (2.6, 2.1), (2.1, 1.6), (1.6, 2.2)]
    for (a, b), (c, f) in zip(line, line[1:]):
        m.tube((a, b, 0.008), (c, f, 0.008), 0.006, "black", sides=3)
    # egg boxes and posters
    for i in range(5):
        for k in range(2):
            m.box(e - 0.025, 3.05 + 0.4 * i, 1.0 + 0.55 * k, e, 3.42 + 0.4 * i, 1.5 + 0.55 * k, "board.wool", "east")
    m.print("festival", (IN + 0.003, 1.75 + 0.4, 1.4), 0.5, "east", tilt=-1.4)
    m.print("club", (IN + 0.003, 3.0, 1.45), 0.46, "east", tilt=1)
    m.print("festival", (IN + 0.003, 4.2, 1.2), 0.55, "east", tilt=0.6)
    m.contact(0.1, 0.1, w - 0.1, d - 0.1, 0.0025, 512, strength=0.8)
    return m


@module("clubroom.study")
def clubroom_study():
    """Tables pushed together, a wall of comics and albums, prints on a line, a small screen."""
    m = Module("clubroom.study")
    w, d = ROOM
    pick, e, n = random.Random(191), w - IN, d - IN
    table(m, 1.35, 2.0, 2.95, 2.75)
    table(m, 1.35, 2.77, 2.95, 3.52)
    for x, y, yaw in ((1.7, 1.65, 88), (2.6, 1.6, 97), (1.75, 3.9, -86), (2.6, 3.95, -95)):
        folding_chair(m, x, y, yaw)
    m.print("page", (1.85, 2.3, 0.7025), 0.4, "up", tilt=8)
    m.print("notebook", (2.45, 2.4, 0.7025), 0.2, "up", tilt=-15)
    m.print("page", (2.3, 3.1, 0.7025), 0.4, "up", tilt=170)
    m.rod((1.6, 2.72, 0.7), "z", 0.1, 0.04, "bin.blue", 10)
    for k in range(4):
        m.tube((1.59 + 0.012 * k, 2.72, 0.72), (1.55 + 0.035 * k, 2.71 + 0.01 * k, 0.88), 0.004, "red" if k % 2 else "lemon", sides=3)
    # shelves in the east, full
    a = e - 0.3
    for z in (0.06, 0.42, 0.78, 1.14, 1.5, 1.86):
        m.box(a, 1.4, z - 0.02, e, 4.4, z, "wood", "east")
    for y in (1.4, 2.39, 3.39, 4.38):
        m.box(a, y, 0, e, y + 0.02, 1.86, "wood", "east bottom", turn=True)
    for i in range(3):
        for z in (0.06, 0.42, 0.78, 1.14, 1.5):
            y, wide = 1.44 + i, pick.uniform(0.62, 0.92)
            m.print(pick.choice(("books", "books2", "books3")), (a + 0.04, y + wide / 2, z), wide, "west", 0.2)
            m.box(a + 0.042, y, z, e - 0.02, y + wide, z + 0.2, "paper", "east bottom")
    m.solid(a, 1.4, 0, e, 4.4, 1.86)
    # a cabinet below the window with a screen on it, and a globe
    m.box(0.9, n - 0.42, 0, 2.9, n, 0.72, "steel.desk", "bottom north", solid=True)
    for x in (1.4, 1.9, 2.4):
        m.box(x - 0.004, n - 0.4225, 0.05, x + 0.004, n - 0.42, 0.68, "black", "north")
    m.slab(1.2, n - 0.32, 0.72, 1.7, n - 0.1, 0.74, "black", 0.02)
    m.box(1.43, n - 0.2, 0.74, 1.47, n - 0.17, 0.82, "black", "")
    m.box(1.15, n - 0.22, 0.8, 1.75, n - 0.19, 1.16, "black", "")
    m.box(1.17, n - 0.224, 0.82, 1.73, n - 0.22, 1.14, "lacquer", "north")
    m.slab(2.1, n - 0.36, 0.72, 2.6, n - 0.08, 0.95, "cardboard", 0.01)
    # prints on a line along the west wall
    m.tube((IN + 0.06, 1.5, 1.72), (IN + 0.06, 4.6, 1.72), 0.003, "black", sides=3)
    for i in range(9):
        y = 1.7 + 0.33 * i
        m.print(pick.choice(("festival", "club", "page")), (IN + 0.05, y, 1.36 + pick.uniform(-0.01, 0.01)), 0.24, "east", tilt=pick.uniform(-3, 3))
        m.box(IN + 0.045, y - 0.012, 1.68, IN + 0.075, y + 0.012, 1.74, "wood", "")
    bag(m, 3.6, 0.85, 80, "cloth.navy")
    m.contact(0.1, 0.1, w - 0.1, d - 0.1, 0.0025, 512, strength=0.8)
    return m


# --- the building -------------------------------------------------------------------------------


@module("clubgallery.shell")
def clubgallery_shell():
    """In front of the rooms of one storey: its ceiling is the slab above. Railing and posts belong to
    the building."""
    m = Module("clubgallery.shell")
    w, d = GALLERY
    level(m, "grip", 0, 0, w, d, 0.003)
    wide = ROWS * ROOM[0]
    holes = [(i * ROOM[0] + h[0], i * ROOM[0] + h[1], *h[2:]) for i in range(ROWS) for h in (ENTRY, SMALL)]
    for a, b, low, high in _cells(-0.1, wide + 0.1, 0, HIGH, holes):
        _flat(m, "concrete", "y", d + FRONT, -1, a, b, low, high)
    level(m, "concrete", 0, 0, wide + 0.1, d + FRONT, HIGH, up=False)
    for i in range(ROWS):
        # what everybody leaves beside the door: an umbrella stand, a box of shoes
        x = i * ROOM[0] + 1.45
        if i % 2:
            m.box(x, d - 0.4, 0.003, x + 0.4, d - 0.1, 0.4, "steel", "bottom top")
            for k in range(3):
                m.tube((x + 0.08 + 0.11 * k, d - 0.25, 0.02), (x + 0.12 + 0.1 * k, d - 0.2, 0.86), 0.018, ("cloth.navy", "black", "cloth.red")[k], sides=5)
        else:
            m.slab(x, d - 0.42, 0.003, x + 0.75, d - 0.1, 0.36, "wood", 0.01)
    return m


@module("clubhouse.outside")
def clubhouse_outside():
    """Walls, slabs, roof, the railing of the upper gallery and the stairs. Doors and windows belong to
    the rooms."""
    m = Module("clubhouse.outside")
    wide, deep = ROWS * ROOM[0], GALLERY[1] + REAR
    y0, top = GALLERY[1] + FRONT, 2 * STOREY
    m.box(-0.1, -0.1, GROUND, GALLERY[0] - 2.6, deep, -0.004, "cement", "bottom", solid=True)
    for x0, x1, low, high in ((-0.1, GALLERY[0] - 2.6, (-0.7, GROUND), (-0.1, 0.0)),):
        m.ramp(x0, x1, low, high)
    paint = ((99.0, "concrete"),)
    for x, facing in ((-0.1, -1), (wide + 0.1, 1)):
        _flat(m, "concrete", "x", x, facing, y0, deep, -0.004, top)
        lo, hi = sorted((x, x - facing * 0.18))
        m.solid(lo, y0, GROUND, hi, deep, top)
    holes = [(i * ROOM[0] + LARGE[0], i * ROOM[0] + LARGE[1], LARGE[2] + s * STOREY, LARGE[3] + s * STOREY) for i in range(ROWS) for s in (0, 1)]
    # The rooms bring what is inside the window openings, all but the one that nobody gets into.
    shut = (3 * ROOM[0], wide + 0.1, STOREY, top)
    for a, b, low, high in _cells(-0.1, wide + 0.1, -0.004, top, holes[:-1] + [shut]):
        _flat(m, "concrete", "y", deep, 1, a, b, low, high)
    wall(m, "y", deep, deep - 0.12, *shut, holes[-1:], paint, solid=False)
    # what shows of the wall above the galleries' ceilings is slab
    m.box(-0.1, -0.1, STOREY - 0.35, GALLERY[0], 0.0, STOREY + 0.04, "concrete", "")
    m.box(wide + 0.1, 0.0, STOREY - 0.2, GALLERY[0], GALLERY[1], STOREY, "concrete", "south west")
    m.solid(-0.1, -0.1, STOREY - 0.3, GALLERY[0], GALLERY[1], STOREY)
    m.box(-0.12, 0.0, STOREY - 0.35, -0.1, GALLERY[1] + FRONT, STOREY + 0.0, "concrete", "east")
    # roof, with a gutter in the south
    z = top - 0.1
    m.box(-0.45, -0.55, z, GALLERY[0] + 0.2, deep + 0.35, z + 0.16, "roof.coat", "bottom")
    level(m, "concrete", -0.45, -0.55, GALLERY[0] + 0.2, 0.0, z, up=False)
    level(m, "concrete", wide + 0.1, 0.0, GALLERY[0] + 0.2, deep + 0.35, z, up=False)
    level(m, "concrete", -0.45, deep, wide + 0.1, deep + 0.35, z, up=False)
    level(m, "concrete", -0.45, 0.0, -0.1, deep, z, up=False)
    # between the ceiling of the upper gallery and the roof
    m.box(-0.1, -0.02, STOREY + HIGH - 0.04, wide + 0.12, 0.0, z, "concrete", "top")
    for x in (-0.12, wide + 0.1):
        m.box(x, 0.0, STOREY + HIGH - 0.04, x + 0.02, y0, z, "concrete", "top north south")
    m.box(-0.45, -0.66, z + 0.02, GALLERY[0] + 0.2, -0.55, z + 0.14, "steel.white", "north")
    for x in (0.0, wide):
        m.rod((x, -0.12, GROUND), "z", z - GROUND, 0.04, "steel.white", 8, caps=False)
    # steel posts, and the railing of the upper storey
    for i in range(6):
        x = 0.0 + (GALLERY[0] - 0.1) * i / 5
        m.box(x, 0.0, GROUND if x > wide + 0.2 else -0.004, x + 0.1, 0.1, STOREY - 0.35, "paint.green", "bottom top", turn=True, solid=True)
        m.box(x, 0.0, STOREY + 0.04, x + 0.1, 0.1, z, "paint.green", "bottom top", turn=True)
    f = STOREY
    lines = [((0.1, 0.05), (GALLERY[0] - 0.05, 0.05)), ((GALLERY[0] - 0.05, 0.05), (GALLERY[0] - 0.05, GALLERY[1])), ((FLIGHT[1] + 0.05, GALLERY[1] - 0.05), (GALLERY[0] - 0.05, GALLERY[1] - 0.05)), ((wide + 0.1, GALLERY[1] - 0.05), (FLIGHT[0] - 0.05, GALLERY[1] - 0.05)), ((0.05, 0.1), (0.05, y0))]
    for (ax, ay), (bx, by) in lines:
        long = math.dist((ax, ay), (bx, by))
        m.tube((ax, ay, f + 1.12), (bx, by, f + 1.12), 0.028, "paint.green", sides=6)
        m.tube((ax, ay, f + 0.14), (bx, by, f + 0.14), 0.016, "paint.green")
        n = max(1, round(long / 0.16))
        for i in range(n + 1):
            x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
            m.tube((x, y, f + 0.14), (x, y, f + 1.12), 0.009, "paint.green", sides=3)
        m.solid(min(ax, bx) - 0.03, min(ay, by) - 0.03, f, max(ax, bx) + 0.03, max(ay, by) + 0.03, f + 1.2)
    # the flight comes up from the north
    rise, (a, b) = (STOREY - GROUND) / STEPS, FLIGHT
    foot = GALLERY[1] + TREAD * (STEPS - 1)
    for i in range(STEPS - 1):
        y, h = foot - TREAD * (i + 1), GROUND + rise * (i + 1)
        m.box(a, y - 0.02, h - 0.045, b, y + TREAD, h, "grip", "")
    for x in (a - 0.04, b):
        ends = [(foot + 0.12, GROUND), (foot + 0.12, GROUND + 0.16), (GALLERY[1], STOREY + 0.02), (GALLERY[1], STOREY - 0.24), (foot - 0.12, GROUND)]
        m.prism(ends, x, x + 0.04, "paint.green")
        mid = x + 0.02
        for h, r in ((0.95, 0.024), (0.5, 0.014)):
            m.tube((mid, foot + 0.05, GROUND + h + 0.1), (mid, GALLERY[1], STOREY + h + 0.05), r, "paint.green", sides=5)
        for i in range(7):
            t = i / 6
            y, h = foot + 0.05 + (GALLERY[1] - foot - 0.05) * t, GROUND + 0.1 + (STOREY - GROUND - 0.05) * t
            m.tube((mid, y, h - 0.05), (mid, y, h + 0.95), 0.016, "paint.green")
        for i in range(8):
            t0, t1 = i / 8, (i + 1) / 8
            q, r = foot + (GALLERY[1] - foot) * t0, foot + (GALLERY[1] - foot) * t1
            low = GROUND + (STOREY - GROUND) * t0
            m.solid(x, min(q, r), max(GROUND, low - 0.4), x + 0.04, max(q, r), low + 1.3)
    m.ramp(a, b, (foot + 0.0, GROUND), (GALLERY[1], STOREY))
    # names beside the doors; meters on the end wall
    for s, names in enumerate(PLATES):
        for i, name in enumerate(names):
            part = Module("plate")
            named(part, name, "y", y0, -1, i * ROOM[0] + 1.6, 1.72, min(0.17, 0.46 / len(name)))
            m.adopt(part, lambda p, h=s * STOREY: (p[0], p[1], p[2] + h), lambda n: n)
    # nobody has had the key to the last room for years
    x, h = 3 * ROOM[0] + ENTRY[0], STOREY
    m.box(x, y0 + 0.03, h, x + 0.9, y0 + 0.07, h + DOOR, "paint.door", "bottom north")
    m.box(x + 0.79, y0 - 0.02, h + 0.98, x + 0.85, y0 + 0.03, h + 1.1, "steel", "north")
    m.box(x - 0.03, y0 - 0.012, h + 1.2, x + 0.93, y0 + 0.0, h + 1.24, "lemon", "")
    a, b = 3 * ROOM[0] + SMALL[0], 3 * ROOM[0] + SMALL[1]
    m.box(a - 0.05, y0 - 0.02, h + SMALL[2] - 0.05, b + 0.05, y0 + 0.02, h + SMALL[3] + 0.05, "wood", "north")
    c = 3 * ROOM[0]
    part = Module("window")
    glazed(part, "y", deep - 0.07, 1, (c + LARGE[0], c + LARGE[1], LARGE[2] + h, LARGE[3] + h), 2)
    m.adopt(part, lambda p: p, lambda n: n)
    m.box(c + LARGE[0], deep - 0.16, LARGE[2] + h, c + LARGE[1], deep - 0.12, LARGE[3] + h, "curtain.black", "south top bottom east west")
    m.solid(c, y0, h, c + ROOM[0], deep, h + HIGH)
    for z in (0.75, 1.35):
        m.box(wide + 0.1, 2.6, z, wide + 0.24, 2.95, z + 0.45, "steel.desk", "west")
        m.rod((wide + 0.24, 2.775, z + 0.24), "x", 0.03, 0.1, "steel.white", 12)
    # an outdoor tap, a laundry line with bibs, boots at the foot of the wall
    m.box(-0.75, 3.0, GROUND, -0.15, 3.7, GROUND + 0.45, "cement", "bottom", solid=True)
    m.tube((-0.13, 3.35, GROUND), (-0.13, 3.35, 0.75), 0.02, "steel", sides=6)
    m.tube((-0.13, 3.35, 0.72), (-0.35, 3.35, 0.68), 0.014, "steel", sides=6)
    return m


for _n, _places, _axis in (("clubroom.lamps", [(1.5, 2.6), (3.0, 2.6)], "y"), ("clubgallery.lamps", [(2.4 + 4.5 * i, 0.9) for i in range(4)], "x")):
    module(_n)(lambda n=_n, p=_places, a=_axis: battens(n, p, a, HIGH, False))
    module(_n + ".lit")(lambda n=_n + ".lit", p=_places, a=_axis: battens(n, p, a, HIGH, True))
