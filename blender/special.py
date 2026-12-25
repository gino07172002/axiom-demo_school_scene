"""The special classrooms on the upper floors of the administration building: library, broadcasting,
cookery, computers, science with its preparation room, music with its store, and films."""
import math
import random

from admin import (
    NORTH, SOUTH, STAFF, WEST, blinds, bottles, cooler, corridor_board, cupboard, folds, framed, mug, notice_board, office_chair, pile, row_of_files,
    shell, telephone, turned,
)
from parts import BAY, CEILING, DEPTH, MODULES, OPENING, blackboard, letters, loft, module, plate, wall_clock
from shapes import Module

WIDE = STAFF  # three bays
ROOM = 2 * BAY
EAST3, EAST2, EAST1 = WIDE - WEST, ROOM - WEST, BAY - WEST
HIGH = OPENING + 0.06  # where the windows to the corridor begin


# --- helpers ------------------------------------------------------------------------------------


def put(m, part, x, y, quarter=0):
    """Stands `part`, built around its own origin, at (x, y), turned left by `quarter` right angles;
    with its colliders."""
    c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[quarter % 4]
    m.adopt(part, lambda p: (x + c * p[0] - s * p[1], y + s * p[0] + c * p[1], p[2]), lambda n: (c * n[0] - s * n[1], s * n[0] + c * n[1], n[2]))
    for o in part.colliders:
        (cx, cz, cy), (hx, hz, hy) = o["center"], o["half"]
        cx, cy = x + c * cx + s * cy, y + s * cx - c * cy
        if quarter % 2:
            hx, hy = hy, hx
        m.solid(cx - hx, cy - hy, cz - hz, cx + hx, cy + hy, cz + hz)


def spines(m, x, y0, y1, z, way, pick, full=0.92, high=0.25, deep=0.17):
    """Books from `y0` to `y1` on a board; their backs look towards `way`."""
    y = y0
    while y < y1 - 0.12:
        w = min(pick.uniform(0.34, 0.62), y1 - y)
        if pick.random() < full:
            first, h = pick.uniform(0, 1 - w / 0.65), high * pick.uniform(0.88, 1.0)
            m.print(pick.choice(("books", "books2", "books3")), (x, y + w / 2, z), w, "east" if way > 0 else "west", h, part=(first, first + w / 0.65))
            a, b = turned(way, x)(-deep, -0.004)
            cover = pick.choice(("cloth.navy", "cloth.red", "felt", "wood.dark", "leather.green"))
            m.box(a, y, z, b, y + w, z + h * 0.8, cover, "bottom top " + ("east" if way > 0 else "west"))
            m.box(a + 0.004, y + 0.004, z, b, y + w - 0.004, z + h * 0.8 - 0.006, "paper", "bottom north south east west")
        y += w + (0.0 if pick.random() < 0.7 else 0.05)


def bookcase(m, x, y0, y1, way, levels, pick, top, deep=0.24, key="wood", full=0.92, back=True):
    """Boards against the plane `x`, open towards `way`, an upright every 0.9 m or so."""
    rear = "west" if way > 0 else "east"
    n = max(1, round((y1 - y0) / 0.95))
    a, b = turned(way, x)(0, deep)
    for i in range(n + 1):
        y = y0 + (y1 - y0 - 0.025) * i / n
        m.box(a, y, 0, b, y + 0.025, top, key, "bottom " + rear, turn=True)
    s, t = turned(way, x)(0.0, deep - 0.012)
    for z in (*levels, top - 0.022):
        m.box(s, y0 + 0.025, z - 0.022, t, y1 - 0.025, z, key, "north south " + rear)
    s, t = turned(way, x)(0.05, deep - 0.03)
    m.box(s, y0, 0, t, y1, levels[0] - 0.022, "wood.dark", "bottom top north south " + rear)
    if back:
        s, t = turned(way, x)(0.0, 0.01)
        m.box(s, y0 + 0.02, levels[0], t, y1 - 0.02, top - 0.02, key, "north south top bottom " + rear)
    for k, z in enumerate(levels):
        room = ((*levels, top)[k + 1]) - z - 0.05
        for i in range(n):
            u, v = (y0 + (y1 - y0) * (i + j) / n for j in (0, 1))
            spines(m, x + way * (deep - 0.045), u + 0.04, v - 0.04, z, way, pick, full, min(0.26, room))


def stack(m, x, y0, y1, pick, signs):
    """A bookcase open on both sides, with what it holds written on its end."""
    levels = (0.1, 0.44, 0.78, 1.12, 1.46)
    for way in (-1, 1):
        bookcase(m, x, y0, y1, way, levels, pick, 1.86)
    m.slab(x - 0.26, y0 - 0.01, 1.86, x + 0.26, y1 + 0.01, 1.885, "wood.dark", 0.02)
    m.box(x - 0.24, y1, 0, x + 0.24, y1 + 0.018, 1.86, "wood", "south bottom", turn=True)
    for i, name in enumerate(signs):
        m.print(name, (x, y1 + 0.0205, 1.5 - 0.17 * i), 0.42, "north", 0.136)
    m.solid(x - 0.24, y0, 0, x + 0.24, y1 + 0.02, 1.9)


def chair(m, x, y, yaw, key="wood", seat=0.42):
    """Of wood and steel; whoever sits on it looks towards -x."""
    turn = (yaw, x, y)
    m.slab(x - 0.19, y - 0.19, seat, x + 0.19, y + 0.19, seat + 0.025, key, 0.04, yaw=turn)
    m.box(x + 0.175, y - 0.18, seat + 0.2, x + 0.195, y + 0.18, seat + 0.38, key, "", yaw=turn)
    for s in (-0.165, 0.165):
        m.tube((x - 0.15, y + s, 0), (x - 0.13, y + s, seat), 0.011, "steel", yaw=turn)
        m.tube((x + 0.19, y + s, 0), (x + 0.165, y + s, seat + 0.36), 0.011, "steel", yaw=turn)


def stool(m, x, y, yaw, high=0.45):
    """A square seat on four legs, as in every laboratory."""
    turn = (yaw, x, y)
    m.box(x - 0.15, y - 0.13, high - 0.03, x + 0.15, y + 0.13, high, "wood", yaw=turn)
    for a in (-1, 1):
        for b in (-1, 1):
            m.tube((x + a * 0.15, y + b * 0.13, 0), (x + a * 0.12, y + b * 0.1, high - 0.03), 0.012, "steel", yaw=turn)
    m.box(x - 0.13, y - 0.11, 0.16, x + 0.13, y + 0.11, 0.17, "steel", yaw=turn)


def tap(m, x, y, z, way, high=0.3, key="alu"):
    """A swan's neck that ends towards `way`, along x."""
    m.rod((x, y, z), "z", high, 0.012, key, 8, caps=False)
    m.tube((x, y, z + high), (x + way * 0.09, y, z + high + 0.05), 0.011, key, sides=6)
    m.tube((x + way * 0.09, y, z + high + 0.05), (x + way * 0.17, y, z + high - 0.03), 0.011, key, sides=6)
    m.box(x - 0.03, y - 0.008, z + 0.09, x + 0.03, y + 0.008, z + 0.105, key)


def trough(m, x0, y0, x1, y1, z, deep, key="steel", thick=0.03):
    """A hollow below a worktop, `thick`, whose hole is that large."""
    ring = ((x1, y0), (x0, y0), (x0, y1), (x1, y1), (x1, y0))
    for a, b in zip(ring, ring[1:]):
        run = math.dist(a, b)
        m._face(key, [(*a, z - deep), (*b, z - deep), (*b, z - thick), (*a, z - thick)], [(0, 0), (run, 0), (run, deep), (0, deep)])
    m.box(x0, y0, z - deep - 0.01, x1, y1, z - deep, key, "bottom north south east west")
    m.rod(((x0 + x1) / 2, (y0 + y1) / 2, z - deep), "z", 0.004, 0.035, "black", 10)


def holed(m, x0, y0, x1, y1, z0, z1, hole, key):
    """A worktop with a rectangular hole (x0, y0, x1, y1)."""
    a, b, c, d = hole
    for r in ((x0, y0, x1, b), (x0, d, x1, y1), (x0, b, a, d), (c, b, x1, d)):
        if r[2] - r[0] > 1e-6 and r[3] - r[1] > 1e-6:
            m.box(r[0], r[1], z0, r[2], r[3], z1, key)


def sheets_on(m, x, y, z, way, names, pick, w=0.36):
    """Posters side by side on the wall `x` that looks towards `way`."""
    for name in names:
        m.print(name, (x + way * 0.003, y + w / 2, z + pick.uniform(-0.01, 0.01)), w, "east" if way > 0 else "west", tilt=pick.uniform(-0.8, 0.8))
        y += w + 0.09


def absorber(m, a, b, z0, z1, side, face="panel.holes"):
    """Perforated board or cloth on a wall, in a frame. `side`: ("west", x), ("east", x), ("south", y) or
    ("north", y), the wall and where its face is; `a` to `b` along it."""
    wall, at = side
    way = 1 if wall in ("west", "south") else -1
    lo, hi = sorted((at, at + way * 0.03))
    rim = 0.03
    for (p, q, r, s, key, out) in ((a + rim, b - rim, z0 + rim, z1 - rim, face, 0.0), (a, b, z0, z0 + rim, "wood", 0.006), (a, b, z1 - rim, z1, "wood", 0.006), (a, a + rim, z0 + rim, z1 - rim, "wood", 0.006), (b - rim, b, z0 + rim, z1 - rim, "wood", 0.006)):
        l, h = (lo, hi + out) if way > 0 else (lo - out, hi)
        if wall in ("west", "east"):
            m.box(l, p, r, h, q, s, key, wall)
        else:
            m.box(p, l, r, q, h, s, key, wall)


def loudspeaker(m, x, y, z, way):
    """On a wall, looking towards `way`."""
    a, b = turned(way, x)(0.03, 0.27)
    m.slab(a, y - 0.15, z, b, y + 0.15, z + 0.46, "black", 0.02)
    front = x + way * 0.2725
    for dz, r in ((0.15, 0.1), (0.35, 0.045)):
        ring = [(front, y + way * r * math.cos(t), z + dz + r * math.sin(t)) for t in (2 * math.pi * i / 14 for i in range(14))]
        m._face("cloth.grey", ring, [(p[1], p[2]) for p in ring])


def lectern(m, x, y0, y1):
    """The teacher's table in front of a blackboard in the west."""
    m.box(x, y0, 0, x + 0.55, y1, 0.86, "wood", "bottom", solid=True, turn=True)
    m.slab(x - 0.04, y0 - 0.05, 0.86, x + 0.6, y1 + 0.05, 0.89, "wood.dark", 0.02)


# --- the library --------------------------------------------------------------------------------


def _wide_shell(name, floor, skirting="wood.dark", low=2.2):
    def build():
        m = Module(name)
        shell(m, WIDE, [(0.42, 2.22), (WIDE - 2.22, WIDE - 0.42)], [(2.5, 4.4, HIGH), (4.6, 6.65, HIGH), (6.85, 8.9, HIGH), (9.1, 11.0, HIGH)], floor, skirting)
        blinds(m, WIDE, low)
        return m

    return build


MODULES["wood3.shell"] = _wide_shell("wood3.shell", "floor.pale")
MODULES["felt3.shell"] = _wide_shell("felt3.shell", "carpet.grey", "rubber", 0.92)


@module("felt2.shell")
def felt2_shell():
    m = Module("felt2.shell")
    shell(m, ROOM, [(0.42, 2.22), (ROOM - 2.22, ROOM - 0.42)], [(2.42, 4.4, HIGH), (4.6, ROOM - 2.42, HIGH)], "carpet.grey")
    blinds(m, ROOM, 1.7)
    return m


@module("library.fit")
def library_fit():
    """Shelves along three walls, three stacks, tables at the windows, the counter by the door."""
    m = Module("library.fit")
    pick = random.Random(101)
    # the west wall, and in the south-east
    levels = (0.1, 0.44, 0.78, 1.12, 1.46)
    bookcase(m, WEST, 0.5, 5.2, 1, levels, pick, 1.86)
    m.solid(WEST, 0.5, 0, WEST + 0.24, 5.2, 1.86)
    bookcase(m, EAST3, 0.5, 5.2, -1, levels, pick, 1.86, full=0.8)
    m.solid(EAST3 - 0.24, 0.5, 0, EAST3, 5.2, 1.86)
    for x, way, first in ((WEST, 1, 0), (EAST3, -1, 7)):
        for i in range(3):
            y = 1.25 + 1.55 * i
            m.print(f"class.{(first + i) % 10}", (x + way * 0.2445, y, 1.875), 0.46, "east" if way > 0 else "west", 0.15)
            a, b = turned(way, x)(0.2, 0.242)
            m.box(a, y - 0.24, 1.86, b, y + 0.24, 2.03, "steel.white", "bottom")
    for x, signs in ((8.35, ("class.3", "class.4")), (9.85, ("class.5", "class.6")), (11.35, ("class.9", "class.8"))):
        stack(m, x, 1.0, 5.0, pick, signs)
    # below the windows
    low = Module("library.fit")
    bookcase(low, 0, 0, 4.2, 1, (0.08, 0.41), pick, 0.74)
    low.solid(0, 0, 0, 0.24, 4.2, 0.74)
    put(m, low, 7.35, 0.03, 1)
    m.slab(3.13, 0.02, 0.74, 7.37, 0.3, 0.765, "wood.dark", 0.02)
    # tables to read at
    for cx in (3.9, 6.1):
        for cy in (1.65, 3.85):
            m.slab(cx - 0.45, cy - 0.8, 0.69, cx + 0.45, cy + 0.8, 0.72, "desk", 0.05)
            m.box(cx - 0.36, cy - 0.7, 0.62, cx + 0.36, cy + 0.7, 0.69, "wood", "top")
            for a in (-0.36, 0.31):
                for b in (-0.7, 0.65):
                    m.box(cx + a, cy + b, 0, cx + a + 0.05, cy + b + 0.05, 0.62, "wood", "top bottom", turn=True)
            m.solid(cx - 0.45, cy - 0.8, 0, cx + 0.45, cy + 0.8, 0.72)
            for side in (-1, 1):
                for dy in (-0.4, 0.4):
                    out = pick.choice((0.5, 0.52, 0.62))
                    chair(m, cx + side * out, cy + dy + pick.uniform(-0.04, 0.04), (0 if side > 0 else 180) + pick.gauss(0, 8))
                a, b = turned(side, cx)(0.4, 0.72)
                m.solid(a, cy - 0.6, 0, b, cy + 0.6, 0.8)
    m.print("page", (3.95, 1.3, 0.7225), 0.36, "up", tilt=12)
    m.print("cover.0", (6.15, 1.95, 0.7225), 0.2, "up", tilt=-20)
    m.print("cover.5", (5.95, 4.2, 0.7225), 0.2, "up", tilt=160)
    m.slab(6.2, 3.35, 0.72, 6.36, 3.58, 0.76, "cloth.red", 0.008, yaw=(20, 6.28, 3.46))
    # the counter, and who is on duty
    m.box(3.0, 5.5, 0, 3.06, 7.1, 0.98, "wood", "bottom", turn=True)
    m.box(3.06, 5.5, 0, 3.5, 5.56, 0.98, "wood", "bottom west", turn=True)
    m.box(3.06, 5.56, 0.4, 3.45, 7.1, 0.42, "wood", "west north south")
    m.slab(2.92, 5.42, 0.98, 3.55, 7.15, 1.01, "wood.dark", 0.03)
    m.solid(2.92, 5.42, 0, 3.55, 7.15, 1.01)
    screen_at(m, 3.2, 6.2, 1.01, 1, "screen.type")
    m.print("keyboard", (3.52, 6.2, 1.013), 0.4, "up", 0.135)
    m.print("guide", (2.9975, 6.75, 0.32), 0.42, "west", 0.36)
    m.print("quiet", (2.9975, 6.0, 0.45), 0.6, "west", 0.2)
    m.box(3.1, 6.75, 1.01, 3.4, 7.0, 1.09, "bin.blue", "bottom")
    for i, key in enumerate(("cloth.red", "cloth.navy", "felt", "cloth.grey")):
        m.slab(3.06, 5.52, 1.01 + 0.03 * i, 3.24, 5.76, 1.038 + 0.03 * i, key, 0.006, yaw=(pick.uniform(-9, 9), 3.15, 5.64))
    office_chair(m, 4.05, 6.35, 5, "cloth.grey")
    m.solid(3.85, 6.1, 0, 4.3, 6.6, 0.8)
    # books that came back, on a trolley
    cart = Module("library.fit")
    for s in (0.0, 0.62):
        cart.box(0, s, 0.1, 0.36, s + 0.02, 0.95, "wood", "", turn=True)
    for z in (0.2, 0.58):
        cart.box(0.01, 0.02, z, 0.35, 0.62, z + 0.018, "wood", "north south")
        spines(cart, 0.31, 0.04, 0.6, z + 0.018, 1, pick, 1.0, 0.24)
    for a in (0.04, 0.32):
        for b in (0.03, 0.61):
            cart.ball((a, b, 0.05), 0.045, "black", 8, 4)
    cart.solid(0, 0, 0, 0.36, 0.64, 0.95)
    put(m, cart, 5.6, 6.35, 1)
    # what is new, on a rack that shows its covers, against the wall to the corridor
    x0, y = 6.9, SOUTH
    for i in range(3):
        z, back = 0.35 + 0.42 * i, 0.12 + 0.0 * i
        m.box(x0, y - 0.3 + 0.08 * i, z - 0.03, x0 + 1.9, y - 0.02, z, "wood", "north")
        for k in range(6):
            face = f"cover.{(k + 2 * i) % 6}"
            cx = x0 + 0.2 + 0.3 * k
            if (k * 5 + i * 3) % 7:
                m.print(face, (cx, y - 0.24 + 0.08 * i, z), 0.24, "south", 0.33)
                m.box(cx - 0.12, y - 0.238 + 0.08 * i, z, cx + 0.12, y - 0.225 + 0.08 * i, z + 0.33, "paper", "south bottom")
    for x in (x0 - 0.025, x0 + 1.9):
        m.box(x, y - 0.32, 0, x + 0.025, y, 1.62, "wood", "north bottom", turn=True)
    m.box(x0, y - 0.03, 0.05, x0 + 1.9, y, 1.62, "wood", "north bottom east west")
    m.solid(x0 - 0.03, y - 0.32, 0, x0 + 1.93, y, 1.62)
    face = letters("今月の新着", 0.8, 0.15, 0.11, (0.95, 0.95, 0.92), (0.16, 0.34, 0.27))
    plate(m, face, x0 + 0.55, 1.68, x0 + 1.35, 1.83, ("south", y - 0.004))
    for name, x in (("library", 9.4), ("news", 9.85), ("career", 10.3)):
        m.print(name, (x, y - 0.003, 1.25), 0.36, "south", tilt=pick.uniform(-1, 1))
    m.print("quiet", (4.75, y - 0.003, 1.6), 0.6, "south", 0.2)
    m.slab(9.3, y - 0.5, 0.36, 10.7, y - 0.06, 0.43, "leather.green", 0.04)
    for x in (9.4, 10.55):
        m.box(x, y - 0.45, 0, x + 0.05, y - 0.1, 0.36, "steel", "top bottom")
    m.solid(9.3, y - 0.5, 0, 10.7, y - 0.06, 0.43)
    wall_clock(m, WEST, 6.0, 2.3)
    cooler(m, 3.6, 3.7)
    cooler(m, 9.1, 3.7)
    corridor_board(m, 3.6, 6.4, (("library", 0.42, 0.594), ("guide", 0.42, 0.36), ("news", 0.36, 0.51), ("sheet.a", 0.21, 0.297), ("career", 0.36, 0.51)), pick)
    m.contact(0.1, 0.02, WIDE - 0.1, DEPTH - 0.1, 0.003, 1024, strength=0.75)
    return m


def screen_at(m, x, y, z, way, picture, wide=0.46):
    """A display with its foot; the picture looks towards `way`."""
    span, high = turned(way, x), wide * 0.62
    a, b = span(0, 0.028)
    m.box(a, y - wide / 2, z + 0.09, b, y + wide / 2, z + 0.09 + high, "black")
    a, b = span(-0.02, 0.0)
    m.box(a, y - 0.03, z + 0.01, b, y + 0.03, z + 0.16, "black", "bottom")
    a, b = span(-0.09, 0.09)
    m.box(a, y - 0.11, z, b, y + 0.11, z + 0.01, "black", "bottom")
    m.print(picture, (x + way * 0.0305, y, z + 0.102), wide - 0.024, "east" if way > 0 else "west", high - 0.024)


# --- broadcasting -------------------------------------------------------------------------------

GLASS = 3.3  # the wall between the studio at the window and the desk with the controls


@module("radio.fit")
def radio_fit():
    """The controls look through a pane into the studio, where two microphones stand on a table."""
    m = Module("radio.fit")
    pick = random.Random(103)
    # the wall between them, with a way through in the east
    y0, y1, door = GLASS, GLASS + 0.1, 3.35
    for x0, x1, z0, z1 in ((WEST, door, 0, 1.0), (WEST, 0.45, 1.0, 2.05), (2.95, door, 1.0, 2.05), (WEST, EAST1, 2.05, CEILING), (4.3, EAST1, 0, 2.05)):
        m.box(x0, y0, z0, x1, y1, z1, "plaster", "west" if x0 == WEST else "")
    m.solid(WEST, y0, 0, door, y1, CEILING)
    m.solid(4.3, y0, 0, EAST1, y1, CEILING)
    m.solid(door, y0, 2.05, 4.3, y1, CEILING)
    for x in (door, 4.27):
        m.box(x, y0 - 0.012, 0, x + 0.03, y1 + 0.012, 2.05, "wood.dark", "bottom", turn=True)
    m.box(door, y0 - 0.012, 2.02, 4.3, y1 + 0.012, 2.05, "wood.dark")
    for a in ((0.42, 0.97, 2.98, 1.004), (0.42, 2.046, 2.98, 2.08), (0.42, 1.004, 0.454, 2.046), (2.946, 1.004, 2.98, 2.046)):
        m.box(a[0], y0 - 0.015, a[1], a[2], y1 + 0.015, a[3], "wood.dark")
    quad = [(0.45, y0 + 0.05, 1.0), (2.95, y0 + 0.05, 1.0), (2.95, y0 + 0.05, 2.05), (0.45, y0 + 0.05, 2.05)]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    m._face("glass", quad, uv)
    m._face("glass", [quad[1], quad[0], quad[3], quad[2]], uv)
    # walls that swallow sound
    for a, b in ((0.35, 1.75), (1.8, 3.2)):
        absorber(m, a, b, 0.5, 2.5, ("west", WEST))
        absorber(m, a, b, 0.5, 2.5, ("east", EAST1))
    absorber(m, 3.5, 5.0, 0.95, 2.5, ("west", WEST))
    m.box(WEST + 0.01, 0.05, 0.004, EAST1 - 0.01, y0, 0.012, "carpet.grey", "bottom")
    # the studio: a round-cornered table, two microphones, chairs
    m.slab(0.9, 1.55, 0.68, 2.9, 2.55, 0.71, "desk", 0.12)
    m.box(1.2, 1.95, 0.02, 1.26, 2.15, 0.68, "steel", "top")
    m.box(2.54, 1.95, 0.02, 2.6, 2.15, 0.68, "steel", "top")
    m.solid(0.9, 1.55, 0, 2.9, 2.55, 0.71)
    for x in (1.4, 2.4):
        chairs = Module("radio.fit")
        chair(chairs, 0, 0, 0, "cloth.navy")
        chairs.solid(-0.2, -0.2, 0, 0.2, 0.2, 0.8)
        put(m, chairs, x, 1.18, 3)
        m.rod((x, 2.0, 0.71), "z", 0.015, 0.07, "black", 14)
        m.tube((x, 2.0, 0.72), (x + 0.02, 1.98, 0.92), 0.007, "steel")
        m.tube((x + 0.02, 1.98, 0.92), (x, 1.86, 1.02), 0.007, "steel")
        m.ball((x, 1.83, 1.04), 0.036, "black", 10, 6, 1.25)
        pile(m, x + 0.24, 1.8, 0.71, pick, 0.003)
    m.slab(1.75, 2.2, 0.71, 1.98, 2.36, 0.76, "cloth.grey", 0.02)
    m.box(1.8, 2.27, 0.76, 1.93, 2.3, 0.763, "red", "bottom")
    # ON AIR, over the pane on both sides
    m.box(1.25, y0 - 0.09, 2.2, 2.15, y0, 2.5, "black", "north")
    m.print("onair", (1.7, y0 - 0.0925, 2.215), 0.86, "south", 0.27)
    m.box(1.25, y1, 2.2, 2.15, y1 + 0.09, 2.5, "black", "south")
    m.print("onair", (1.7, y1 + 0.0925, 2.215), 0.86, "north", 0.27)
    # the controls below the pane
    m.slab(0.35, y1 + 0.02, 0.69, 3.05, y1 + 0.85, 0.72, "steel.desk", 0.03)
    for x in (0.4, 1.68, 2.97):
        m.box(x, y1 + 0.05, 0, x + 0.03, y1 + 0.75, 0.69, "steel.white", "top bottom")
    m.solid(0.35, y1, 0, 3.05, y1 + 0.85, 0.72)
    a, b, lo, hi = 0.95, 2.05, 0.75, 0.9
    ya, yb = y1 + 0.78, y1 + 0.18
    desk = [(b, ya, lo), (a, ya, lo), (a, yb, hi), (b, yb, hi)]
    key, size, x, y, w, h = _region("mixer")
    m._face(key, desk, [((x + u * w) / size, 1 - (y + v * h) / size) for u, v in ((0, 1), (1, 1), (1, 0), (0, 0))])
    m.box(a, ya - 0.004, 0.72, b, ya, lo, "black", "bottom top south")
    m._face("black", [(a, ya, 0.72), (a, ya, lo), (a, yb, hi), (a, yb, 0.72)][::-1], uv)
    m._face("black", [(b, ya, 0.72), (b, ya, lo), (b, yb, hi), (b, yb, 0.72)], uv)
    m.box(a, yb - 0.004, 0.72, b, yb, hi, "black", "bottom top north")
    screens = Module("radio.fit")
    screen_at(screens, 0, 0, 0.72, 1, "screen.type", 0.5)
    put(m, screens, 2.55, y1 + 0.25, 1)
    m.box(2.37, y1 + 0.5, 0.72, 2.73, y1 + 0.62, 0.735, "black", "bottom top")
    m.print("keyboard", (2.55, y1 + 0.62, 0.7352), 0.36, "up", 0.12, tilt=90)
    m.rod((0.65, y1 + 0.3, 0.72), "z", 0.012, 0.06, "black", 12)
    m.tube((0.65, y1 + 0.3, 0.73), (0.72, y1 + 0.42, 1.05), 0.007, "steel")
    m.ball((0.73, y1 + 0.45, 1.06), 0.03, "black", 10, 6, 1.2)
    headphones(m, 0.6, y1 + 0.66, 0.72)
    office_chair(m, 1.5, 4.75, 78, "cloth.grey")
    m.solid(1.25, 4.5, 0, 1.75, 5.05, 0.8)
    # the rack, records, what is on this week
    for i, y in enumerate((3.65, 4.3)):
        m.box(EAST1 - 0.55, y, 0.05, EAST1 - 0.02, y + 0.62, 1.95, "black", "bottom", solid=True)
        for z in (0.12, 1.04):
            m.print("rack", (EAST1 - 0.5525, y + 0.31, z), 0.56, "west", 0.86, part=(0, 1))
    cupboard(m, EAST1, 5.05, 6.9, 0.0, 0.85, -1, 0.42, leaves=3)
    m.solid(EAST1 - 0.44, 5.05, 0, EAST1, 6.9, 0.85)
    row_of_files(m, EAST1 - 0.16, 5.15, 0.85, -1, 0.6, 0.18, pick, 0.13)
    row_of_files(m, EAST1 - 0.16, 5.78, 0.85, -1, 0.45, 0.18, pick, 0.13)
    m.slab(EAST1 - 0.38, 6.35, 0.85, EAST1 - 0.08, 6.75, 1.0, "steel.white", 0.02)
    m.print("onair.week", (EAST1 - 0.003, 5.7, 1.35), 0.6, "west", 0.42)
    m.print("notice.staff", (EAST1 - 0.003, 6.4, 1.38), 0.4, "west", 0.285, tilt=1)
    wall_clock(m, WEST, 5.6, 2.2)
    m.print("timetable", (WEST + 0.003, 5.6, 1.25), 0.62, "east")
    m.print("festival", (WEST + 0.003, 6.45, 1.2), 0.42, "east", tilt=-0.7)
    # a lamp beside the door outside tells when nobody may come in
    m.box(3.0, NORTH, 1.72, 3.5, NORTH + 0.05, 1.89, "black", "south")
    m.print("onair", (3.25, NORTH + 0.0525, 1.73), 0.47, "north", 0.15)
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.0145, strength=0.7)
    return m


def _region(name):
    from shapes import _place

    return _place(name)


def headphones(m, x, y, z):
    ring = [(x - 0.085 + 0.17 * i / 6, y + 0.1 * math.sin(math.pi * i / 6)) for i in range(7)]
    for a, b in zip(ring, ring[1:]):
        m.tube((*a, z + 0.03), (*b, z + 0.03), 0.009, "black")
    for s in (-1, 1):
        m.rod((x + s * 0.085 - 0.02, y, z + 0.045), "x", 0.04, 0.042, "black", 10)


# --- cookery ------------------------------------------------------------------------------------


def kitchen(m, cx, cy, pick, busy):
    """An island 1.9 m long and 1 m wide: a sink at its western end, two burners at its eastern one."""
    x0, x1, y0, y1, z = cx - 0.95, cx + 0.95, cy - 0.5, cy + 0.5, 0.8
    m.box(x0 + 0.06, y0 + 0.06, 0.08, x1 - 0.06, y1 - 0.06, z - 0.03, "paint.door", "top bottom")
    m.box(x0 + 0.1, y0 + 0.1, 0, x1 - 0.1, y1 - 0.1, 0.08, "black", "top bottom")
    hole = (x0 + 0.14, cy - 0.26, x0 + 0.66, cy + 0.26)
    holed(m, x0, y0, x1, y1, z - 0.03, z, hole, "steel")
    trough(m, *hole, z, 0.17)
    tap(m, x0 + 0.08, cy, z, 1)
    for side, look in ((y0 + 0.06, "north"), (y1 - 0.06, "south")):
        lo, hi = (side - 0.0025, side) if look == "north" else (side, side + 0.0025)
        for i in range(1, 3):
            x = x0 + 0.06 + (1.9 - 0.12) * i / 3
            m.box(x - 0.003, lo, 0.1, x + 0.003, hi, z - 0.05, "black", look + " top bottom")
        for i in range(3):
            x = x0 + 0.3 + 0.6 * i
            lo, hi = (side - 0.02, side) if look == "north" else (side, side + 0.02)
            m.box(x, lo, 0.62, x + 0.12, hi, 0.635, "steel", look)
    # a cooker with two burners
    m.slab(x1 - 0.68, cy - 0.27, z, x1 - 0.08, cy + 0.27, z + 0.07, "steel", 0.02)
    for x in (x1 - 0.53, x1 - 0.23):
        m.rod((x, cy, z + 0.07), "z", 0.012, 0.055, "black", 12)
        for k in range(4):
            a = math.pi * (k / 2 + 0.25)
            m.tube((x + 0.04 * math.cos(a), cy + 0.04 * math.sin(a), z + 0.085), (x + 0.11 * math.cos(a), cy + 0.11 * math.sin(a), z + 0.095), 0.006, "black", sides=3)
        m.rod((x, cy - 0.285, z + 0.035), "y", 0.016, 0.02, "black", 10)
    if busy:
        pot(m, x1 - 0.53, cy, z + 0.1, 0.12, 0.13, "alu")
        m.slab(cx - 0.18, cy - 0.4, z, cx + 0.2, cy - 0.16, z + 0.02, "ceramic", 0.02, yaw=(pick.uniform(-6, 6), cx, cy - 0.28))
        for k in range(3):
            loft(m, [(cx - 0.05 + 0.02 * k, cy + 0.27, 0.05, 0.05, z + 0.03 * k), (cx - 0.05 + 0.02 * k, cy + 0.27, 0.085, 0.085, z + 0.05 + 0.03 * k), (cx - 0.05 + 0.02 * k, cy + 0.27, 0.07, 0.07, z + 0.045 + 0.03 * k)], "ceramic", 14, 2.0, "ceramic.in")
    else:
        m.box(cx - 0.12, cy + 0.12, z, cx + 0.16, cy + 0.32, z + 0.012, "quilt.blue", "bottom", yaw=(14, cx, cy + 0.2))
    m.solid(x0, y0, 0, x1, y1, z)
    for side in (-1, 1):
        for i in (-1, 0, 1):
            # pushed below the overhanging edge
            stool(m, cx + 0.58 * i + pick.uniform(-0.05, 0.05), cy + side * (0.66 + pick.uniform(0, 0.05)), 90 + pick.gauss(0, 8))
        a, b = turned(side, cy)(0.5, 0.82)
        m.solid(cx - 0.75, a, 0, cx + 0.75, b, 0.45)


def pot(m, x, y, z, r, h, key):
    loft(m, [(x, y, r * 0.92, r * 0.92, z), (x, y, r, r, z + 0.02), (x, y, r, r, z + h), (x, y, r * 1.03, r * 1.03, z + h), (x, y, r * 0.8, r * 0.8, z + h + 0.02), (x, y, r * 0.2, r * 0.2, z + h + 0.03)], key, 16, 2.0, key)
    m.rod((x, y, z + h + 0.03), "z", 0.025, 0.016, "black", 8)
    for s in (-1, 1):
        m.box(x - 0.03, min(y + s * r, y + s * (r + 0.035)), z + h * 0.7, x + 0.03, max(y + s * r, y + s * (r + 0.035)), z + h * 0.7 + 0.012, "black")


def dishes(m, x, y0, y1, z, pick):
    """Plates in piles and bowls, behind glass."""
    y = y0
    while y < y1 - 0.1:
        r, n = pick.choice(((0.1, 5), (0.075, 4), (0.055, 3))), 0
        r, n = r
        key = pick.choice(("ceramic", "ceramic", "quilt.blue", "wood.red"))
        if r > 0.09:
            m.rod((x, y + r, z), "z", 0.018 * n, r, key, 10)
        else:
            m.rod((x, y + r, z), "z", 0.035 * (n - 1), r * 0.8, key, 8, caps=False)
            m.rod((x, y + r, z + 0.035 * (n - 1)), "z", 0.04, r, key, 8)
        y += 2 * r + pick.uniform(0.02, 0.06)


@module("kitchen.fit")
def kitchen_fit():
    """Six islands, the teacher's one in front of the blackboard, china behind glass, a refrigerator."""
    m = Module("kitchen.fit")
    pick = random.Random(107)
    blackboard(m, WEST, False)
    m.print("recipe", (WEST + 0.0325, 4.75, 1.3), 1.25, "east", 0.64)
    m.print("notice.food", (WEST + 0.0325, 2.4, 1.2), 0.6, "east", 0.8)
    for cx in (4.6, 7.35, 10.1):
        for cy in (1.75, 4.75):
            kitchen(m, cx, cy, pick, (cx, cy) in ((4.6, 4.75), (7.35, 1.75), (10.1, 4.75)))
    # the teacher's: a worktop with a mirror over it, so that everybody sees
    m.box(1.55, 2.6, 0, 2.2, 4.5, 0.82, "steel.white", "top bottom")
    m.slab(1.5, 2.55, 0.82, 2.25, 4.55, 0.85, "steel", 0.02)
    m.solid(1.5, 2.55, 0, 2.25, 4.55, 0.85)
    m.slab(1.65, 3.75, 0.85, 2.1, 4.35, 0.92, "steel", 0.02)
    for y in (3.9, 4.2):
        m.rod((1.88, y, 0.92), "z", 0.012, 0.055, "black", 12)
    pot(m, 1.88, 3.9, 0.94, 0.1, 0.1, "brass")
    m.slab(1.7, 2.8, 0.85, 1.98, 3.25, 0.87, "ceramic", 0.02)
    m.box(1.8, 3.0, 0.8701, 1.83, 3.2, 0.874, "steel", "bottom")
    m.box(1.8, 2.88, 0.87, 1.825, 3.0, 0.89, "wood.dark", "bottom")
    # china in the east, all sorts of machines beside it
    for a, b in ((0.5, 2.4), (2.42, 4.32)):
        cupboard(m, EAST3, a, b, 0.0, 0.85, -1, 0.45, "wood", 3)
        cupboard(m, EAST3, a, b, 0.86, 1.95, -1, 0.4, "wood", 2, glass=True)
        for z in (0.88, 1.24, 1.6):
            if z > 0.9:
                m.box(EAST3 - 0.36, a + 0.02, z - 0.014, EAST3 - 0.012, b - 0.02, z, "wood", "east north south")
            dishes(m, EAST3 - 0.22, a + 0.06, b - 0.05, z, pick)
    m.solid(EAST3 - 0.47, 0.5, 0, EAST3, 4.32, 1.95)
    m.slab(EAST3 - 0.68, 4.5, 0.02, EAST3 - 0.02, 5.25, 1.78, "steel.white", 0.03)
    m.box(EAST3 - 0.6825, 4.51, 1.15, EAST3 - 0.68, 5.24, 1.158, "black", "east")
    for z0, z1 in ((0.7, 1.1), (1.2, 1.5)):
        m.box(EAST3 - 0.705, 4.55, z0, EAST3 - 0.68, 4.57, z1, "steel", "east")
    m.solid(EAST3 - 0.68, 4.5, 0, EAST3, 5.25, 1.78)
    m.print("notice.food", (EAST3 - 0.6828, 4.98, 1.22), 0.21, "west", tilt=1.5)
    cupboard(m, EAST3, 5.35, 6.35, 0.0, 0.85, -1, 0.45, "steel.white", 2)
    m.solid(EAST3 - 0.47, 5.35, 0, EAST3, 6.35, 0.85)
    m.slab(EAST3 - 0.42, 5.4, 0.85, EAST3 - 0.06, 5.88, 1.14, "steel.white", 0.02)
    m.box(EAST3 - 0.4225, 5.43, 0.89, EAST3 - 0.42, 5.75, 1.1, "black", "east")
    loft(m, [(EAST3 - 0.25, 6.12, 0.13, 0.13, 0.85), (EAST3 - 0.25, 6.12, 0.15, 0.15, 0.95), (EAST3 - 0.25, 6.12, 0.14, 0.14, 1.06), (EAST3 - 0.25, 6.12, 0.05, 0.05, 1.1)], "ceramic", 16, 3.0, "black")
    # aprons at the wall to the corridor, posters
    y = SOUTH
    m.box(3.0, y - 0.03, 1.72, 5.2, y, 1.79, "wood", "north")
    for i in range(9):
        x = 3.12 + 0.245 * i
        m.tube((x, y - 0.03, 1.755), (x, y - 0.075, 1.77), 0.006, "steel", sides=3)
        if i not in (2, 6):
            key = pick.choice(("quilt.blue", "quilt.pink", "cloth.white", "felt", "cloth.navy"))
            wide = pick.uniform(0.075, 0.1)
            m.drape([(1.76, [(x - 0.02, y - 0.06), (x, y - 0.075), (x + 0.02, y - 0.06)]), (1.45, [(x - wide, y - 0.03), (x - 0.02, y - 0.075), (x + wide, y - 0.035)]), (0.95, [(x - wide, y - 0.03), (x + 0.02, y - 0.08), (x + wide, y - 0.03)])], key)
    for name, x in (("notice.knife", 6.1), ("notice.wash", 6.6), ("notice.food", 7.1), ("health", 7.6), ("escape", 9.6)):
        m.print(name, (x, y - 0.003, 1.2), 0.4, "south", tilt=pick.uniform(-0.8, 0.8))
    m.box(8.1, y - 0.16, 1.05, 8.5, y, 1.6, "red", "north")
    m.print("notice.call", (8.3, y - 0.1625, 1.2), 0.3, "south", 0.18)
    m.slab(8.75, y - 0.42, 0, 9.1, y - 0.06, 0.6, "paint.green", 0.04)
    m.slab(8.73, y - 0.44, 0.6, 9.12, y - 0.04, 0.65, "black", 0.04)
    m.solid(8.75, y - 0.42, 0, 9.1, y, 0.65)
    # hoods over the islands
    for cx in (4.6, 7.35, 10.1):
        for cy in (1.75, 4.75):
            x = cx + 0.57
            m.box(x - 0.38, cy - 0.34, 2.42, x + 0.38, cy + 0.34, 2.5, "steel.white", "")
            m.box(x - 0.34, cy - 0.3, 2.415, x + 0.34, cy + 0.3, 2.42, "cloth.grey", "top")
            m.rod((x, cy, 2.5), "z", CEILING - 2.5, 0.09, "steel", 12, caps=False)
    corridor_board(m, 3.6, 6.4, (("notice.food", 0.4, 0.544), ("notice.wash", 0.4, 0.567), ("festival", 0.42, 0.594), ("notice.knife", 0.4, 0.567)), pick)
    m.contact(0.1, 0.02, WIDE - 0.1, DEPTH - 0.1, 0.003, 1024, strength=0.75)
    return m


# --- computers ----------------------------------------------------------------------------------


@module("computer.fit")
def computer_fit():
    """Four rows of six, a screen beside the whiteboard, the server behind glass."""
    m = Module("computer.fit")
    pick = random.Random(109)
    west = WEST
    # the whiteboard and a screen that is let down in front of its end
    m.box(west, 0.9, 0.9, west + 0.03, 4.3, 2.1, "ceramic", "west")
    m.print("whiteboard", (west + 0.0325, 1.95, 0.98), 1.3, "east", 1.05)
    for a in ((0.87, 0.87, 4.33, 0.9), (0.87, 2.1, 4.33, 2.13), (0.87, 0.9, 0.9, 2.1), (4.3, 0.9, 4.33, 2.1)):
        m.box(west, a[0], a[1], west + 0.045, a[2], a[3], "alu", "west")
    m.box(west, 1.4, 0.85, west + 0.1, 3.9, 0.865, "alu", "west")
    for y, key in ((1.6, "red"), (1.8, "black"), (2.05, "bin.blue")):
        m.rod((west + 0.06, y, 0.875), "y", 0.13, 0.009, key, 6)
    m.box(west + 0.06, 2.9, 2.6, west + 0.16, 5.3, 2.7, "steel.white")
    m.box(west + 0.1, 3.0, 1.15, west + 0.105, 5.2, 2.6, "cloth.white", "top")
    m.print("screen.code", (west + 0.1075, 4.1, 1.24), 2.04, "east", 1.3)
    m.rod((west + 0.1025, 2.98, 1.14), "y", 2.24, 0.014, "black", 8)
    # the projector
    m.slab(3.0, 3.9, 2.62, 3.35, 4.3, 2.74, "steel.white", 0.03)
    m.rod((3.17, 4.1, 2.74), "z", CEILING - 2.74, 0.025, "steel.white", 8, caps=False)
    m.rod((2.975, 4.02, 2.68), "x", 0.03, 0.035, "black", 12)
    # the teacher sits with the back to the window
    m.slab(1.0, 0.55, 0.69, 1.7, 2.0, 0.72, "steel.desk", 0.03)
    for y in (0.6, 1.92):
        m.box(1.05, y, 0, 1.65, y + 0.03, 0.69, "steel.white", "top bottom")
    m.solid(1.0, 0.55, 0, 1.7, 2.0, 0.72)
    for y, picture in ((0.95, "screen.code"), (1.5, "screen.type")):
        screen_at(m, 1.5, y, 0.72, -1, picture, 0.5)
    m.print("keyboard", (1.3, 1.2, 0.7225), 0.4, "up", 0.135, tilt=180)
    office_chair(m, 0.6, 1.25, 176, "cloth.navy")
    m.solid(0.4, 1.0, 0, 0.85, 1.5, 0.8)
    # the rows: everybody looks west
    for i, x in enumerate((2.75, 4.2, 5.65, 7.1)):
        for y0 in (0.45, 3.4):
            m.slab(x, y0, 0.67, x + 0.65, y0 + 2.4, 0.7, "desk", 0.02)
            m.box(x + 0.02, y0 + 0.03, 0.25, x + 0.04, y0 + 2.37, 0.67, "steel.white", "top")
            for y in (y0 + 0.03, y0 + 2.34):
                m.box(x + 0.05, y, 0, x + 0.6, y + 0.03, 0.67, "steel.white", "top bottom")
            m.solid(x, y0, 0, x + 0.65, y0 + 2.4, 0.7)
            for k in range(3):
                y = y0 + 0.4 + 0.8 * k
                screen_at(m, x + 0.2, y, 0.7, 1, pick.choice(("screen.desktop", "screen.desktop", "screen.code", "screen.type", "screen.off")))
                m.box(x + 0.36, y - 0.19, 0.7, x + 0.49, y + 0.19, 0.716, "black", "bottom top")
                m.print("keyboard", (x + 0.49, y, 0.7162), 0.38, "up", 0.13)
                m.box(x + 0.4, y + 0.24, 0.7, x + 0.47, y + 0.285, 0.725, "black", "bottom")
                m.box(x + 0.1, y + 0.2, 0.1, x + 0.5, y + 0.36, 0.47, "black", "bottom")
                m.box(x + 0.08, y + 0.18, 0.06, x + 0.52, y + 0.38, 0.1, "steel.white", "bottom")
                away = pick.choice((0.88, 0.92, 1.0))
                office_chair(m, x + away, y + pick.uniform(-0.04, 0.04), pick.gauss(0, 14), "cloth.grey")
            m.solid(x + 0.68, y0 + 0.2, 0, x + 1.05, y0 + 2.2, 0.5)
    # a cabinet for the server, a printer, rules
    m.box(EAST2 - 0.6, 0.35, 0.05, EAST2 - 0.02, 0.95, 1.85, "black", "bottom", solid=True)
    m.print("rack", (EAST2 - 0.6025, 0.65, 0.15), 0.52, "west", 0.8)
    m.print("rack", (EAST2 - 0.6025, 0.65, 0.98), 0.52, "west", 0.8)
    notice_board(m, EAST2, 2.0, 4.6, 1.1, 2.0, -1, (("notice.staff", 0.45, 0.32), ("sheet.b", 0.21, 0.297), ("news", 0.36, 0.51), ("year", 0.42, 0.594), ("sheet.c", 0.21, 0.297), ("career", 0.36, 0.51)), pick)
    m.box(EAST2 - 0.55, 5.3, 0, EAST2 - 0.02, 6.2, 0.7, "steel.white", "bottom", solid=True)
    m.box(EAST2 - 0.5525, 5.747, 0.04, EAST2 - 0.55, 5.753, 0.67, "black", "east")
    m.slab(EAST2 - 0.5, 5.4, 0.7, EAST2 - 0.06, 6.0, 1.05, "cloth.grey", 0.03)
    m.box(EAST2 - 0.62, 5.5, 0.82, EAST2 - 0.5, 5.9, 0.835, "steel.white", "east")
    m.box(EAST2 - 0.6, 5.55, 0.835, EAST2 - 0.5, 5.85, 0.842, "paper", "bottom east")
    wall_clock(m, WEST, 6.4, 2.35)
    m.print("rules", (WEST + 0.003, 6.1, 1.3), 0.36, "east")
    cooler(m, 3.2 + 1.6, 3.6)
    cooler(m, 7.4, 3.6)
    corridor_board(m, 2.6, 4.9, (("news", 0.36, 0.51), ("notice.staff", 0.45, 0.32), ("career", 0.36, 0.51), ("sheet.a", 0.21, 0.297), ("council", 0.36, 0.51)), pick)
    m.contact(0.1, 0.02, ROOM - 0.1, DEPTH - 0.1, 0.003, 1024, strength=0.75)
    return m


# --- science ------------------------------------------------------------------------------------


def beaker(m, x, y, z, r, h, water=None, sides=12):
    """Glass, with something in it."""
    m.rod((x, y, z), "z", h, r, "glass", sides)
    if water:
        m.rod((x, y, z + 0.004), "z", h * 0.45, r * 0.93, water, sides)


def burner(m, x, y, z):
    m.rod((x, y, z), "z", 0.015, 0.045, "steel", 12)
    m.rod((x, y, z + 0.015), "z", 0.13, 0.011, "brass", 8)
    m.rod((x, y, z + 0.05), "z", 0.025, 0.02, "steel", 8)


def tripod(m, x, y, z):
    for k in range(3):
        a = 2.1 * k + 0.4
        m.tube((x + 0.11 * math.cos(a), y + 0.11 * math.sin(a), z), (x + 0.07 * math.cos(a), y + 0.07 * math.sin(a), z + 0.2), 0.004, "black", sides=3)
    m.box(x - 0.075, y - 0.075, z + 0.2, x + 0.075, y + 0.075, z + 0.204, "cloth.grey")


def microscope(m, x, y, z, yaw):
    turn = (yaw, x, y)
    m.slab(x - 0.09, y - 0.06, z, x + 0.09, y + 0.06, z + 0.03, "black", 0.02, yaw=turn)
    m.box(x + 0.04, y - 0.02, z + 0.03, x + 0.08, y + 0.02, z + 0.26, "steel.white", "bottom", yaw=turn)
    m.box(x - 0.06, y - 0.05, z + 0.11, x + 0.05, y + 0.05, z + 0.122, "black", yaw=turn)
    m.box(x - 0.03, y - 0.02, z + 0.24, x + 0.07, y + 0.02, z + 0.28, "steel.white", yaw=turn)
    m.tube((x - 0.01, y, z + 0.14), (x - 0.01, y, z + 0.25), 0.014, "steel", yaw=turn, sides=6)
    m.tube((x + 0.0, y, z + 0.27), (x + 0.075, y, z + 0.39), 0.016, "black", yaw=turn, sides=6)


def bench(m, cx, cy, pick, what):
    """A black worktop 1.8 x 1.2 m for four, with a sink at one end and the gas in its middle."""
    x0, x1, y0, y1, z = cx - 0.9, cx + 0.9, cy - 0.6, cy + 0.6, 0.76
    hole = (x1 - 0.42, cy - 0.17, x1 - 0.1, cy + 0.17)
    holed(m, x0, y0, x1, y1, z - 0.035, z, hole, "worktop")
    trough(m, *hole, z, 0.16, "ceramic", 0.035)
    tap(m, x1 - 0.06, cy, z, -1, 0.26)
    m.box(x0 + 0.3, cy - 0.28, 0, x1 - 0.05, cy + 0.28, z - 0.17, "wood", "top bottom")
    m.box(x0 + 0.05, y0 + 0.06, z - 0.17, x1 - 0.05, y1 - 0.06, z - 0.035, "wood", "top")
    for x in (x0 + 0.06, x1 - 0.12):
        for y in (y0 + 0.07, y1 - 0.13):
            m.box(x, y, 0, x + 0.06, y + 0.06, z - 0.17, "wood", "top bottom", turn=True)
    for side in (y0 + 0.06, y1 - 0.06):
        lo, hi = (side - 0.0025, side) if side < cy else (side, side + 0.0025)
        for x in (cx - 0.4, cx, cx + 0.4):
            m.box(x - 0.003, lo, z - 0.16, x + 0.003, hi, z - 0.045, "black", ("north" if side < cy else "south") + " top bottom")
    # gas and a socket
    m.rod((cx - 0.05, cy, z), "z", 0.07, 0.022, "steel", 10)
    for s in (-1, 1):
        m.tube((cx - 0.05, cy, z + 0.055), (cx - 0.05, cy + s * 0.075, z + 0.055), 0.008, "brass", sides=6)
        m.box(cx - 0.055, cy + s * 0.045 - 0.006, z + 0.063, cx - 0.045 + 0.02, cy + s * 0.045 + 0.006, z + 0.075, "lemon")
    m.solid(x0, y0, 0, x1, y1, z)
    if what == "heat":
        burner(m, cx - 0.35, cy - 0.2, z)
        tripod(m, cx - 0.35, cy - 0.2, z)
        beaker(m, cx - 0.35, cy - 0.2, z + 0.204, 0.045, 0.11, "bin.blue")
        beaker(m, cx - 0.62, cy + 0.12, z, 0.04, 0.1)
        beaker(m, cx - 0.5, cy + 0.2, z, 0.028, 0.07, "red")
        pile(m, cx - 0.55, cy - 0.38, z, pick, 0.003)
    elif what == "look":
        microscope(m, cx - 0.45, cy - 0.25, z, 90)
        microscope(m, cx + 0.1, cy + 0.3, z, -90)
        m.print("notebook", (cx - 0.1, cy - 0.35, z + 0.0025), 0.18, "up", tilt=80)
    else:
        m.box(cx - 0.62, cy - 0.12, z, cx - 0.34, cy + 0.1, z + 0.05, "wood", "bottom")
        for k in range(5):
            m.rod((cx - 0.58 + 0.05 * k, cy - 0.01, z + 0.02), "z", 0.13, 0.009, "glass", 6)
    for side in (-1, 1):
        for i in (-0.5, 0.35):
            stool(m, cx + i + pick.uniform(-0.05, 0.05), cy + side * (0.68 + pick.uniform(0, 0.08)), 90 + pick.gauss(0, 10))
        a, b = turned(side, cy)(0.6, 0.86)
        m.solid(cx - 0.68, a, 0, cx + 0.54, b, 0.45)


@module("science.fit")
def science_fit():
    """Six benches, the one for showing, the elements on the wall, glass behind glass, a fume cupboard."""
    m = Module("science.fit")
    pick = random.Random(113)
    blackboard(m, WEST, False)
    m.print("notice.lab", (WEST + 0.003, 6.25, 1.25), 0.42, "east")
    m.print("timetable", (WEST + 0.003, 1.1, 1.4), 0.7, "east")
    for i, (cx, cy) in enumerate((x, y) for x in (4.55, 7.2, 9.85) for y in (1.65, 4.7)):
        bench(m, cx, cy, pick, ("heat", "look", "tubes", "heat", "look", "tubes")[i])
    # the teacher's bench
    m.box(1.45, 2.4, 0, 2.15, 4.7, 0.83, "wood", "top bottom", turn=True)
    m.slab(1.4, 2.35, 0.83, 2.2, 4.75, 0.87, "worktop", 0.02)
    m.solid(1.4, 2.35, 0, 2.2, 4.75, 0.87)
    burner(m, 1.8, 3.1, 0.87)
    tripod(m, 1.8, 3.1, 0.87)
    beaker(m, 1.8, 3.1, 1.074, 0.055, 0.14, "paint.green")
    m.slab(1.65, 3.7, 0.87, 1.95, 4.05, 0.95, "steel.white", 0.02)
    dial = _region("dials")
    m.print("dials", (1.9525, 3.875, 0.875), 0.3, "east", 0.07, part=(0, 1))
    m.rod((1.8, 3.87, 0.95), "z", 0.012, 0.09, "steel", 14)
    stand(m, 1.75, 4.45, 0.87)
    # the elements, over a sideboard on the wall to the corridor
    y = SOUTH
    m.box(3.1, y - 0.42, 0, 5.9, y, 0.8, "wood", "north bottom", solid=True)
    m.slab(3.07, y - 0.45, 0.8, 5.93, y, 0.83, "worktop", 0.02)
    for i in range(1, 4):
        x = 3.1 + 0.7 * i
        m.box(x - 0.003, y - 0.4225, 0.04, x + 0.003, y - 0.42, 0.77, "black", "north")
    m.print("periodic", (4.5, y - 0.003, 0.95), 1.98, "south", 1.095)
    for i, x in enumerate((3.35, 3.75, 5.3, 5.7)):
        microscope(m, x, y - 0.22, 0.83, 90)
    # a model of the earth, minerals in trays
    m.rod((6.35, y - 0.25, 0.0), "z", 0.75, 0.16, "wood.dark", 14)
    m.rod((6.35, y - 0.25, 0.75), "z", 0.12, 0.012, "brass", 8)
    m.ball((6.35, y - 0.25, 1.03), 0.17, "globe", 18, 10)
    m.solid(6.18, y - 0.42, 0, 6.52, y - 0.08, 1.2)
    for name, x in (("human", 7.0), ("notice.scope", 7.5), ("notice.lab", 7.98), ("escape", 8.46)):
        m.print(name, (x, y - 0.003, 1.15), 0.42, "south", tilt=pick.uniform(-0.6, 0.6))
    m.box(9.0, y - 0.14, 1.25, 9.35, y, 1.8, "paint.green", "north")
    m.print("notice.call", (9.175, y - 0.1425, 1.38), 0.28, "south", 0.17)
    # a basin for the eyes and another for the hands
    m.slab(9.0, y - 0.42, 0.72, 9.9, y - 0.01, 0.8, "ceramic", 0.05)
    m.rod((9.45, y - 0.22, 0), "z", 0.72, 0.06, "ceramic", 12, caps=False)
    for x in (9.3, 9.6):
        m.rod((x, y - 0.22, 0.8), "z", 0.09, 0.012, "alu", 8)
        m.ball((x, y - 0.22, 0.91), 0.03, "paint.green", 10, 5, 0.6)
    m.solid(9.0, y - 0.42, 0, 9.9, y, 0.8)
    # in the east: cupboards with glass, and the one with a fan
    for a, b in ((0.5, 2.3), (2.32, 4.12)):
        cupboard(m, EAST3, a, b, 0.0, 0.85, -1, 0.45, "wood", 3)
        cupboard(m, EAST3, a, b, 0.86, 1.95, -1, 0.4, "wood", 2, glass=True)
        for z in (0.88, 1.24, 1.6):
            if z > 0.9:
                m.box(EAST3 - 0.36, a + 0.02, z - 0.014, EAST3 - 0.012, b - 0.02, z, "wood", "east north south")
            yy = a + 0.1
            while yy < b - 0.1:
                r, h = pick.uniform(0.025, 0.055), pick.uniform(0.08, 0.22)
                beaker(m, EAST3 - 0.18 - pick.uniform(0, 0.08), yy, z, r, h, pick.choice((None, None, "bin.blue", "red", "paint.green")), 7)
                yy += 2 * r + pick.uniform(0.03, 0.07)
    m.solid(EAST3 - 0.47, 0.5, 0, EAST3, 4.12, 1.95)
    a, b, x0 = 4.4, 5.7, EAST3 - 0.75
    m.box(x0, a, 0, EAST3, b, 0.8, "steel.white", "east bottom")
    m.box(x0 - 0.02, a, 0.8, EAST3, b, 0.83, "worktop", "east")
    for yy in (a, b - 0.05):
        m.box(x0, yy, 0.83, EAST3, yy + 0.05, 2.0, "steel.white", "east top bottom")
    m.box(x0, a, 2.0, EAST3, b, 2.45, "steel.white", "east")
    m.box(EAST3 - 0.02, a + 0.05, 0.83, EAST3, b - 0.05, 2.0, "cloth.grey", "east top bottom north south")
    quad = [(x0 + 0.03, b - 0.05, 1.25), (x0 + 0.03, a + 0.05, 1.25), (x0 + 0.03, a + 0.05, 2.0), (x0 + 0.03, b - 0.05, 2.0)]
    m._face("glass", quad, [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box(x0 + 0.01, a + 0.05, 1.22, x0 + 0.05, b - 0.05, 1.255, "alu", "north south")
    face = letters("ドラフト", 0.5, 0.12, 0.09)
    m._face(face, [(x0 - 0.0025, (a + b) / 2 + 0.25, 2.2), (x0 - 0.0025, (a + b) / 2 - 0.25, 2.2), (x0 - 0.0025, (a + b) / 2 - 0.25, 2.32), (x0 - 0.0025, (a + b) / 2 + 0.25, 2.32)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    beaker(m, x0 + 0.35, a + 0.4, 0.83, 0.06, 0.16, "red")
    m.solid(x0 - 0.02, a, 0, EAST3, b, 2.45)
    # black curtains, gathered
    m.box(0.12, 0.17, 2.72, WIDE - 0.12, 0.2, 2.75, "alu")
    for a, b in ((0.14, 0.62), (BAY - 0.3, BAY + 0.3), (2 * BAY - 0.3, 2 * BAY + 0.3), (WIDE - 0.62, WIDE - 0.14)):
        folds(m, (a, 0.2), (b, 0.2), 0.75, 2.72, "curtain.black", pick, 0.06, 0.04)
    corridor_board(m, 3.6, 6.4, (("notice.lab", 0.4, 0.567), ("club", 0.36, 0.51), ("notice.scope", 0.4, 0.567), ("sheet.c", 0.21, 0.297), ("cover.2", 0.36, 0.49)), pick)
    m.contact(0.1, 0.02, WIDE - 0.1, DEPTH - 0.1, 0.003, 1024, strength=0.75)
    return m


def stand(m, x, y, z):
    """A retort stand with a flask."""
    m.box(x - 0.08, y - 0.06, z, x + 0.12, y + 0.06, z + 0.015, "black", "bottom")
    m.tube((x + 0.09, y, z), (x + 0.09, y, z + 0.55), 0.006, "steel")
    m.tube((x + 0.09, y, z + 0.33), (x - 0.02, y, z + 0.33), 0.006, "steel")
    m.ball((x - 0.04, y, z + 0.2), 0.055, "glass", 12, 8)
    m.ball((x - 0.04, y, z + 0.185), 0.045, "lemon", 10, 6, 0.7)
    m.rod((x - 0.04, y, z + 0.25), "z", 0.12, 0.014, "glass", 8)


# --- where experiments are prepared --------------------------------------------------------------


def skeleton(m, x, y):
    """Hangs from a hook; it looks west."""
    bone = "bone"
    m.rod((x + 0.12, y, 0.05), "z", 1.8, 0.012, "steel", 8)
    m.box(x - 0.2, y - 0.2, 0.03, x + 0.24, y + 0.2, 0.05, "black", "bottom")
    m.tube((x + 0.12, y, 1.84), (x, y, 1.82), 0.008, "steel")
    loft(m, [(x - 0.02, y, 0.045, 0.028, 1.535), (x - 0.025, y, 0.056, 0.04, 1.56), (x - 0.015, y, 0.062, 0.05, 1.6), (x, y, 0.08, 0.062, 1.65), (x + 0.005, y, 0.094, 0.072, 1.7), (x + 0.005, y, 0.09, 0.07, 1.745), (x + 0.005, y, 0.06, 0.05, 1.785), (x + 0.005, y, 0.02, 0.018, 1.8)], bone, 16, 2.0, bone)
    for s in (-1, 1):
        m.slab(x - 0.083, y + s * 0.03 - 0.018, 1.655, x - 0.06, y + s * 0.03 + 0.018, 1.688, "black", 0.01)
    m.box(x - 0.079, y - 0.008, 1.62, x - 0.06, y + 0.008, 1.642, "black")
    m.box(x - 0.0825, y - 0.026, 1.578, x - 0.06, y + 0.026, 1.584, "black")
    for k in range(11):
        z = 0.98 + 0.05 * k
        m.box(x + 0.02, y - 0.022, z, x + 0.055, y + 0.022, z + 0.038, bone)
    for k in range(7):
        w, z = (0.09, 0.11, 0.125, 0.13, 0.13, 0.12, 0.1)[k], 1.42 - 0.042 * k
        ring = [(x - 0.03 - 0.075 * math.cos(t), y + w * math.sin(t)) for t in (2 * math.pi * i / 10 for i in range(10))]
        for i in range(10):
            m.tube((*ring[i], z), (*ring[(i + 1) % 10], z - (0.0 if i < 9 else 0)), 0.006, bone, sides=3)
    m.box(x - 0.115, y - 0.014, 1.2, x - 0.1, y + 0.014, 1.42, bone)
    m.slab(x - 0.04, y - 0.13, 0.9, x + 0.06, y + 0.13, 0.99, bone, 0.04)
    for s in (-1, 1):
        m.tube((x + 0.01, y, 1.47), (x + 0.0, y + s * 0.17, 1.45), 0.009, bone)
        m.tube((x, y + s * 0.18, 1.44), (x + 0.01, y + s * 0.21, 1.14), 0.013, bone)
        m.tube((x + 0.01, y + s * 0.21, 1.13), (x - 0.03, y + s * 0.22, 0.88), 0.011, bone)
        m.box(x - 0.05, y + s * 0.22 - 0.03, 0.72, x - 0.02, y + s * 0.22 + 0.03, 0.88, bone)
        m.tube((x, y + s * 0.09, 0.92), (x - 0.01, y + s * 0.08, 0.52), 0.017, bone)
        m.ball((x - 0.012, y + s * 0.08, 0.51), 0.026, bone, 8, 6)
        m.tube((x - 0.01, y + s * 0.08, 0.5), (x + 0.01, y + s * 0.08, 0.13), 0.014, bone)
        m.box(x - 0.14, y + s * 0.08 - 0.03, 0.09, x + 0.04, y + s * 0.08 + 0.03, 0.13, bone)
    m.solid(x - 0.2, y - 0.24, 0, x + 0.24, y + 0.24, 1.85)


@module("prep.fit")
def prep_fit():
    """Bottles by the hundred, balances, a skeleton, and a curtain before the old darkroom."""
    m = Module("prep.fit")
    pick = random.Random(127)
    # chemicals in the west, locked
    for a, b in ((0.5, 2.1), (2.12, 3.72)):
        cupboard(m, WEST, a, b, 0.0, 0.8, 1, 0.42, "steel.white", 3)
        cupboard(m, WEST, a, b, 0.81, 1.95, 1, 0.38, "steel.white", 2, glass=True)
        for z in (0.83, 1.1, 1.37, 1.64):
            if z > 0.9:
                m.box(WEST + 0.012, a + 0.02, z - 0.012, WEST + 0.35, b - 0.02, z, "steel.white", "west north south")
            for deep in (0.16, 0.29):
                bottles(m, WEST + deep, a + 0.05, b - 0.05, z, pick)
    m.solid(WEST, 0.5, 0, WEST + 0.44, 3.72, 1.95)
    face = letters("薬品庫  施錠", 0.6, 0.12, 0.08, (0.95, 0.95, 0.92), (0.68, 0.16, 0.13))
    m._face(face, [(WEST + 0.383, 1.8, 1.99), (WEST + 0.383, 2.4, 1.99), (WEST + 0.383, 2.4, 2.11), (WEST + 0.383, 1.8, 2.11)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box(WEST, 1.78, 1.95, WEST + 0.38, 2.42, 2.13, "steel.white", "west bottom")
    # a bench along the window with the balances
    m.box(1.0, 0.1, 0, 4.3, 0.75, 0.78, "wood", "bottom south", solid=True)
    m.box(0.95, 0.06, 0.78, 4.35, 0.8, 0.81, "worktop", "south")
    for i in range(1, 5):
        m.box(1.0 + 0.66 * i - 0.003, 0.75, 0.04, 1.0 + 0.66 * i + 0.003, 0.7525, 0.75, "black", "south")
    for x in (1.4, 2.0):
        m.slab(x - 0.12, 0.3, 0.81, x + 0.12, 0.62, 0.88, "steel.white", 0.02)
        m.print("dials", (x, 0.6225, 0.815), 0.22, "north", 0.06)
        m.rod((x, 0.45, 0.88), "z", 0.012, 0.07, "steel", 14)
    stand(m, 2.6, 0.45, 0.81)
    tripod(m, 3.0, 0.4, 0.81)
    burner(m, 3.0, 0.4, 0.81)
    for k in range(7):
        beaker(m, 3.35 + 0.12 * k, 0.32 + 0.12 * (k % 2), 0.81, 0.045, 0.1 + 0.012 * k, (None, "bin.blue", None, "lemon")[k % 4])
    # a table in the middle with what the next lesson needs
    m.slab(1.75, 2.2, 0.74, 2.75, 3.8, 0.78, "worktop", 0.03)
    for x in (1.8, 2.65):
        for y in (2.25, 3.7):
            m.box(x, y, 0, x + 0.05, y + 0.05, 0.74, "wood", "top bottom", turn=True)
    m.box(1.82, 2.27, 0.25, 2.68, 3.73, 0.27, "wood", "north south east west")
    for y in (2.4, 2.95):
        m.box(1.95, y, 0.27, 2.45, y + 0.42, 0.52, "cardboard", "bottom", yaw=(pick.uniform(-5, 5), 2.2, y + 0.2))
    m.solid(1.75, 2.2, 0, 2.75, 3.8, 0.78)
    m.slab(1.85, 2.35, 0.78, 2.2, 2.85, 0.8, "bin.blue", 0.03)
    for k in range(6):
        beaker(m, 1.95 + 0.13 * (k % 2), 2.45 + 0.14 * (k // 2), 0.8, 0.045, 0.11, ("red", None, "paint.green", None, None, "bin.blue")[k])
    microscope(m, 2.5, 2.55, 0.78, 170)
    pile(m, 2.3, 3.3, 0.78, pick, 0.02)
    m.print("notice.lab", (2.6, 3.45, 0.7825), 0.21, "up", 0.297, tilt=-160)
    # shelves in the east with boxes, and what is left of a rib cage's owner
    from office import rack

    rack(m, EAST1 - 0.45, EAST1 - 0.01, 1.1, 3.4, (0.12, 0.62, 1.1, 1.58), pick)
    skeleton(m, 3.95, 3.95)
    m.print("human", (EAST1 - 0.003, 4.85, 1.0), 0.62, "west", 0.95)
    # a curtain before the door that nobody opens any more
    m.tube((3.2, 5.35, 2.15), (EAST1, 5.35, 2.15), 0.012, "steel")
    folds(m, (3.25, 5.35), (EAST1 - 0.05, 5.35), 0.02, 2.14, "curtain.black", pick, 0.09, 0.04)
    folds(m, (3.22, 5.38), (3.22, 7.3), 0.02, 2.14, "curtain.black", pick, 0.09, 0.04)
    m.tube((3.22, 5.35, 2.15), (3.22, SOUTH, 2.15), 0.012, "steel")
    m.solid(3.18, 5.3, 0, EAST1, SOUTH, 2.15)
    face = letters("暗室", 0.3, 0.13, 0.1, (0.95, 0.3, 0.2), (0.1, 0.1, 0.11))
    m._face(face, [(3.17, 6.5, 2.2), (3.17, 6.2, 2.2), (3.17, 6.2, 2.33), (3.17, 6.5, 2.33)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box(3.1725, 6.18, 2.18, 3.19, 6.52, 2.35, "black", "")
    # a desk for one, beside the way in
    m.slab(WEST + 0.02, 4.2, 0.69, WEST + 0.7, 5.4, 0.72, "steel.desk", 0.02)
    for y in (4.22, 5.35):
        m.box(WEST + 0.03, y, 0, WEST + 0.65, y + 0.03, 0.69, "steel.white", "top bottom")
    m.solid(WEST, 4.2, 0, WEST + 0.7, 5.4, 0.72)
    screen_at(m, WEST + 0.2, 4.6, 0.72, 1, "screen.table")
    m.print("keyboard", (WEST + 0.52, 4.6, 0.7225), 0.38, "up", 0.13)
    pile(m, WEST + 0.4, 5.12, 0.72, pick, 0.05)
    mug(m, WEST + 0.55, 4.95, 0.72, "bin.blue")
    office_chair(m, WEST + 0.82, 4.7, 10, "cloth.grey")
    m.solid(WEST + 0.62, 4.5, 0, WEST + 1.04, 5.0, 0.8)
    m.print("periodic", (WEST + 0.003, 4.75, 1.35), 1.0, "east", 0.55)
    m.print("notice.lab", (WEST + 0.003, 5.65, 1.3), 0.3, "east")
    wall_clock(m, WEST, 4.75, 2.25)
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.003, strength=0.75)
    return m


# --- music --------------------------------------------------------------------------------------

STEPS = (9.7, 10.75, 11.8)  # where the platforms for the choir begin
STEP = 0.18


def grand(m, x, y):
    """A grand piano: its keys look south from (x, y), the middle of the keyboard, its tail is in the
    north; the lid is open towards the east."""
    key = "lacquer"
    out = [(-0.74, 0.0), (0.74, 0.0), (0.74, 0.62), (0.7, 0.85), (0.52, 1.08), (0.36, 1.3), (0.28, 1.55), (0.14, 1.78), (-0.1, 1.86), (-0.36, 1.84), (-0.56, 1.7), (-0.72, 1.4), (-0.74, 1.1)]
    ring = [(x + a, y + 0.28 + b) for a, b in out]
    z0, z1 = 0.66, 0.96
    n = len(ring)
    sides = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        sides.append(((b[1] - a[1]) / d, (a[0] - b[0]) / d))
    run = 0.0
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        step = math.dist(a, b)
        # Round where it bends, sharp at the corners of the keyboard.
        smooth = lambda k: sides[i] if k in (0, 1, 2) else tuple(u + v for u, v in zip(sides[k - 1], sides[k]))
        na, nb = smooth(i), smooth((i + 1) % n)
        m._face(key, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(run, 0), (run + step, 0), (run + step, 0.3), (run, 0.3)], [(*na, 0), (*nb, 0), (*nb, 0), (*na, 0)])
        run += step
    m._face(key, [(*p, z0) for p in ring[::-1]], ring[::-1])
    # the inside: a golden plate, strings, dampers
    inner = [(x + a * 0.94, y + 0.31 + b * 0.955) for a, b in out]
    m._face("brass", [(*p, z1 - 0.09) for p in inner], inner)
    for i in range(n):
        a, b, c, d = ring[i], ring[(i + 1) % n], inner[(i + 1) % n], inner[i]
        m._face(key, [(*a, z1), (*b, z1), (*c, z1), (*d, z1)], [a, b, c, d])
        m._face(key, [(*c, z1 - 0.09), (*d, z1 - 0.09), (*d, z1), (*c, z1)], [(0, 0), (1, 0), (1, 0.1), (0, 0.1)])
    for i in range(22):
        a = -0.64 + 1.28 * i / 21
        long = 1.45 if a < -0.1 else 1.45 - (a + 0.1) * 1.35
        m.box(x + a - 0.002, y + 0.62, z1 - 0.07, x + a + 0.002, y + 0.55 + long, z1 - 0.067, "steel", "bottom north south east west")
    m.box(x - 0.66, y + 0.56, z1 - 0.075, x + 0.66, y + 0.6, z1 - 0.03, "black", "bottom")
    # the keyboard between its cheeks
    for a in (-0.74, 0.62):
        m.box(x + a, y, z0, x + a + 0.12, y + 0.28, z0 + 0.13, key, "north")
    m.box(x - 0.62, y, z0, x + 0.62, y + 0.28, z0 + 0.06, key, "north east west")
    region = _region("piano")
    k, size, rx, ry, rw, rh = region
    m._face(k, [(x - 0.62, y + 0.03, z0 + 0.075), (x + 0.62, y + 0.03, z0 + 0.075), (x + 0.62, y + 0.19, z0 + 0.077), (x - 0.62, y + 0.19, z0 + 0.077)], [((rx + u * rw) / size, 1 - (ry + v * rh) / size) for u, v in ((0, 1), (1, 1), (1, 0), (0, 0))])
    m.box(x - 0.62, y + 0.028, z0 + 0.06, x + 0.62, y + 0.03, z0 + 0.075, "paper", "north top bottom east west")
    m.box(x - 0.62, y + 0.19, z0 + 0.06, x + 0.62, y + 0.28, z0 + 0.2, key, "north east west bottom")
    # music on its desk
    m.box(x - 0.36, y + 0.5, z1, x + 0.36, y + 0.515, z1 + 0.24, key, "bottom")
    for a in (-0.12, 0.12):
        m.print("score", (x + a, y + 0.4975, z1 + 0.01), 0.23, "south", 0.21)
    # the lid, held up by a stick: hinged in the west
    tilt = math.radians(36)
    lid = [(-0.74, 0.42), (0.74, 0.42), *out[2:]]
    top = [(x - 0.74 + (a + 0.74) * math.cos(tilt), y + 0.28 + b, z1 + 0.012 + (a + 0.74) * math.sin(tilt)) for a, b in lid]
    up = (-math.sin(tilt) * 0.02, math.cos(tilt) * 0.02)
    m._face(key, [(p[0] + up[0], p[1], p[2] + up[1]) for p in top], lid)
    m._face(key, top[::-1], lid[::-1])
    for i in range(len(top)):
        a, b = top[i], top[(i + 1) % len(top)]
        m._face(key, [a, b, (b[0] + up[0], b[1], b[2] + up[1]), (a[0] + up[0], a[1], a[2] + up[1])], [(0, 0), (1, 0), (1, 0.02), (0, 0.02)])
    m.tube((x + 0.66, y + 0.95, z1 - 0.02), (x + 0.42, y + 0.95, z1 + (1.16) * math.sin(tilt) / math.cos(tilt) * 1.0), 0.009, "black")
    for a, b in ((-0.6, 0.45), (0.6, 0.45), (-0.28, 1.85)):
        m.tube((x + a, y + b, 0.05), (x + a, y + b, z0), 0.055, key, sides=8)
        m.rod((x + a - 0.02, y + b, 0.035), "x", 0.04, 0.035, "brass", 10)
    m.box(x - 0.08, y + 0.42, 0.05, x + 0.08, y + 0.5, z0, key, "top bottom")
    for a in (-0.055, -0.008, 0.04):
        m.box(x + a, y + 0.3, 0.05, x + a + 0.02, y + 0.42, 0.062, "brass", "north")
    m.solid(x - 0.74, y, 0, x + 0.74, y + 2.14, 1.0)
    # its stool
    m.slab(x - 0.28, y - 0.5, 0.43, x + 0.28, y - 0.16, 0.5, "black", 0.03)
    for a in (-0.23, 0.2):
        for b in (-0.46, -0.23):
            m.box(x + a, y + b, 0, x + a + 0.035, y + b + 0.035, 0.43, "black", "top bottom")
    m.solid(x - 0.28, y - 0.5, 0, x + 0.28, y - 0.16, 0.5)


def music_stand(m, x, y, yaw, sheet=True):
    """Whoever reads from it stands in the east of it."""
    turn = (yaw, x, y)
    for k in range(3):
        a = 2.094 * k
        m.tube((x, y, 0.16), (x + 0.24 * math.cos(a), y + 0.24 * math.sin(a), 0.01), 0.008, "black", yaw=turn, sides=3)
    m.tube((x, y, 0.1), (x, y, 1.05), 0.01, "black", yaw=turn)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    at = lambda a, b, z: (x + a * c - b * s, y + a * s + b * c, z)
    for back in (False, True):
        q = [at(0.06, -0.24, 1.0), at(0.06, 0.24, 1.0), at(-0.09, 0.24, 1.32), at(-0.09, -0.24, 1.32)]
        m._face("black", q[::-1] if back else q, [(0, 0), (1, 0), (1, 1), (0, 1)])
    if sheet:
        k, size, rx, ry, rw, rh = _region("score")
        for b in (-0.215, 0.005):
            q = [at(0.062, b, 1.012), at(0.062, b + 0.21, 1.012), at(-0.06, b + 0.21, 1.272), at(-0.06, b, 1.272)]
            m._face(k, [(p[0] + 0.004 * c, p[1] + 0.004 * s, p[2] + 0.002) for p in q], [((rx + u * rw) / size, 1 - (ry + v * rh) / size) for u, v in ((0, 1), (1, 1), (1, 0), (0, 0))])


@module("music.fit")
def music_fit():
    """A grand piano before staves on the blackboard, a choir's platforms, composers looking down."""
    m = Module("music.fit")
    pick = random.Random(131)
    blackboard(m, WEST, False)
    m.print("stave", (WEST + 0.0325, 3.7, 0.93), 3.62, "east", 1.18)
    for y in (0.95, 6.35):
        loudspeaker(m, WEST, y, 1.75, 1)
    piano = Module("music.fit")
    grand(piano, 0, 0)
    # The keyboard looks east, so that who plays sees the choir.
    put(m, piano, 3.6, 4.55, 1)
    # platforms, and chairs on them
    for i, x in enumerate(STEPS):
        z0, z1 = STEP * i, STEP * (i + 1)
        end = EAST3
        m.box(x, 0.45, 0, end, 5.9, z1, "floor.pale", "bottom east", solid=True)
        m.box(x - 0.004, 0.446, z1 - 0.03, x + 0.03, 5.904, z1 + 0.003, "wood.dark", "bottom east")
    for x, z in ((8.95, 0.0), *((s + 0.55, STEP * (i + 1)) for i, s in enumerate(STEPS))):
        for k in range(8):
            y = 0.85 + 0.62 * k
            part = Module("music.fit")
            chair(part, 0, 0, pick.gauss(0, 4), "wood.dark")
            m.adopt(part, lambda p, x=x, y=y, z=z: (x + p[0], y + p[1], z + p[2]), lambda n: n)
        m.solid(x - 0.2, 0.6, z, x + 0.2, 5.45, z + 0.8)
    for x, y, yaw in ((7.95, 1.4, 8), (7.8, 2.7, -4), (7.85, 4.0, 6)):
        music_stand(m, x, y, yaw)
        m.solid(x - 0.15, y - 0.2, 0, x + 0.15, y + 0.2, 1.3)
    # whoever conducts
    m.box(5.6, 2.3, 0, 6.5, 3.2, 0.2, "wood", "bottom", solid=True)
    m.box(5.62, 2.32, 0.2, 6.48, 3.18, 0.206, "carpet.grey", "bottom")
    music_stand(m, 6.85, 2.75, 180)
    m.solid(6.7, 2.55, 0, 7.0, 2.95, 1.3)
    # timpani and a big drum in the corner behind the choir's way
    for x, y, r in ((6.4, 6.55, 0.36), (7.25, 6.6, 0.32)):
        loft(m, [(x, y, r * 0.35, r * 0.35, 0.3), (x, y, r * 0.8, r * 0.8, 0.42), (x, y, r, r, 0.68), (x, y, r * 1.03, r * 1.03, 0.7), (x, y, r * 1.03, r * 1.03, 0.77), (x, y, r * 0.99, r * 0.99, 0.765)], "brass", 20, 2.0, "paper")
        for k in range(3):
            a = 2.094 * k + 0.5
            m.tube((x + r * math.cos(a), y + r * math.sin(a), 0.66), (x + r * 0.8 * math.cos(a), y + r * 0.8 * math.sin(a), 0.02), 0.014, "steel")
        m.solid(x - r, y - r, 0, x + r, y + r, 0.77)
    # sound swallowed at the walls: panels between the windows' height and the floor
    for a in (0.6, 2.35, 4.1):
        absorber(m, a, a + 1.7, 1.0, 2.6, ("east", EAST3))
    y = SOUTH
    for i in range(3):
        absorber(m, 2.7 + 1.75 * i, 4.4 + 1.75 * i, 0.55, 1.55, ("north", y))
    for i in range(6):
        x = 2.95 + 0.72 * i
        m.box(x - 0.17, y - 0.018, 1.62, x + 0.17, y, 2.06, "wood.dark", "north")
        m.print(f"composer.{i}", (x, y - 0.0205, 1.64), 0.3, "south", 0.4)
    # a cupboard with the hi-fi
    m.box(8.35, y - 0.5, 0, 9.45, y, 0.85, "wood", "north bottom", solid=True)
    m.print("rack", (8.62, y - 0.5025, 0.1), 0.46, "south", 0.7)
    m.box(9.16, y - 0.5025, 0.04, 9.166, y - 0.5, 0.82, "black", "north")
    spine = Module("music.fit")
    row_of_files(spine, 0, 0, 0, 1, 0.6, 0.18, pick, 0.13)
    put(m, spine, 9.05, y - 0.2, 3)
    m.slab(8.4, y - 0.42, 0.85, 8.62, y - 0.12, 0.98, "black", 0.02)
    cooler(m, 5.0, 2.4)
    cooler(m, 8.9, 4.0)
    m.box(0.12, 0.17, 2.72, WIDE - 0.12, 0.2, 2.75, "alu")
    for a, b in ((0.14, 0.75), (BAY - 0.4, BAY + 0.4), (2 * BAY - 0.4, 2 * BAY + 0.4), (WIDE - 0.75, WIDE - 0.14)):
        folds(m, (a, 0.2), (b, 0.2), 0.62, 2.72, "curtain.gold", pick, 0.07, 0.04)
    corridor_board(m, 3.6, 6.4, (("festival", 0.42, 0.594), ("club", 0.36, 0.51), ("score", 0.4, 0.3), ("news", 0.36, 0.51), ("council", 0.36, 0.51)), pick)
    m.contact(0.1, 0.02, WIDE - 0.1, DEPTH - 0.1, 0.003, 1024, strength=0.75)
    return m


def case(m, x, y, z, w, h, deep, pick, key="black"):
    """A case for an instrument, standing with its back to a wall in the east; its handle looks west."""
    turn = (pick.uniform(-3, 3), x, y)
    m.slab(x - deep / 2, y - w / 2, z, x + deep / 2, y + w / 2, z + h, key, min(0.05, w / 4), yaw=turn)
    m.box(x - deep / 2 - 0.02, y - 0.06, z + h * 0.55, x - deep / 2 - 0.004, y + 0.06, z + h * 0.55 + 0.02, "steel", yaw=turn)
    for s in (-1, 1):
        m.box(x - deep / 2 - 0.006, y + s * w * 0.3 - 0.015, z + h * 0.45, x - deep / 2, y + s * w * 0.3 + 0.015, z + h * 0.52, "brass", "east", yaw=turn)


def bass(m, x, y):
    """A double bass in its cloth, leaning into a corner."""
    loft(m, [(x, y, 0.2, 0.1, 0.1), (x, y, 0.33, 0.14, 0.28), (x, y, 0.32, 0.14, 0.55), (x, y, 0.23, 0.12, 0.78), (x + 0.01, y, 0.27, 0.12, 0.98), (x + 0.02, y, 0.2, 0.1, 1.12), (x + 0.03, y, 0.065, 0.05, 1.22), (x + 0.05, y, 0.05, 0.045, 1.78), (x + 0.06, y, 0.075, 0.06, 1.86), (x + 0.06, y, 0.03, 0.03, 1.94)], "cloth.navy", 18, 2.0, "cloth.navy")
    m.rod((x, y, 0), "z", 0.1, 0.012, "steel", 6)
    m.solid(x - 0.33, y - 0.15, 0, x + 0.33, y + 0.15, 1.9)


@module("instruments.fit")
def instruments_fit():
    """Cases from the floor to the ceiling, a marimba, basses, and a box to practise in."""
    m = Module("instruments.fit")
    pick = random.Random(137)
    # shelves in the east full of cases
    x0, x1 = EAST1 - 0.62, EAST1
    levels = (0.1, 0.62, 1.12, 1.62)
    for y in (0.35, 1.75, 3.15, 4.55):
        m.box(x0, y, 0, x1, y + 0.03, 2.2, "wood", "bottom east", turn=True)
    for z in (*levels, 2.2):
        m.box(x0 + 0.01, 0.38, z - 0.025, x1, 4.55, z, "wood", "east north south")
    for z in levels:
        y = 0.5
        while y < 4.4:
            w = pick.choice((0.2, 0.26, 0.34, 0.5, 0.62))
            if any(y < p < y + w + 0.05 for p in (1.75, 3.15)) or y + w > 4.5:
                y += 0.12
                continue
            if pick.random() < 0.88:
                case(m, x0 + 0.3, y + w / 2, z, w, pick.uniform(0.26, 0.42), 0.5, pick, pick.choice(("black", "black", "leather", "cloth.navy", "wood.dark")))
            y += w + pick.uniform(0.02, 0.06)
    m.solid(x0, 0.35, 0, x1, 4.58, 2.2)
    # a marimba under the window
    a, b, y = 0.75, 3.1, 1.0
    for x in (a, b):
        m.box(x, y - 0.4, 0.06, x + 0.04, y + 0.4, 0.78, "wood", "bottom")
        for s in (-0.36, 0.36):
            m.ball((x + 0.02, y + s, 0.03), 0.035, "black", 8, 4)
    m.box(a, y - 0.03, 0.25, b, y + 0.03, 0.3, "wood", "east west")
    n = 34
    for i in range(n):
        t = i / (n - 1)
        x, long = a + 0.07 + (b - a - 0.1) * t, 0.36 - 0.16 * t
        w = 0.052
        m.box(x, y - 0.02 - long, 0.82, x + w, y - 0.02, 0.838, "wood.red", "bottom")
        if i % 7 not in (2, 6) and i < n - 1:
            m.box(x + 0.034, y + 0.02, 0.85, x + 0.034 + w, y + 0.02 + long * 0.9, 0.868, "wood.red", "bottom")
        m.rod((x + w / 2, y - 0.02 - long / 2, 0.8 - 0.5 * (1 - t) - 0.08), "z", 0.5 * (1 - t) + 0.06, 0.022, "brass", 6, caps=False)
    for s in (y - 0.38, y + 0.3):
        m.box(a, s, 0.76, b + 0.04, s + 0.03, 0.8, "wood", "east west")
    m.solid(a, y - 0.4, 0, b + 0.04, y + 0.4, 0.88)
    # the basses in a row, a drum in its cover
    for y in (1.9, 2.5):
        turned_bass = Module("instruments.fit")
        bass(turned_bass, 0, 0)
        put(m, turned_bass, 0.33, y, 1)
    m.rod((0.32, 3.45, 0.42), "x", 0.36, 0.4, "wood.red", 22, caps=False)
    for x in (0.3, 0.65):
        m.rod((x, 3.45, 0.42), "x", 0.05, 0.415, "steel", 22, caps=False)
        m.rod((x + 0.005, 3.45, 0.42), "x", 0.04, 0.412, "paper", 22)
    m.box(0.36, 3.2, 0, 0.42, 3.7, 0.08, "wood", "bottom")
    m.box(0.58, 3.2, 0, 0.64, 3.7, 0.08, "wood", "bottom")
    m.solid(WEST, 3.05, 0, 0.7, 3.85, 0.82)
    for y in (4.02, 4.3):
        music_stand(m, 0.4, y, 0, False)
    m.solid(WEST, 3.9, 0, 0.65, 4.45, 1.3)
    # the box to practise in: a heavy door with a small pane
    x0, y0 = 2.55, 4.75
    m.box(x0, y0, 0, EAST1, y0 + 0.1, 2.35, "wood", "east bottom", turn=True)
    m.box(x0, y0 + 0.1, 0, x0 + 0.1, SOUTH, 2.35, "wood", "south north bottom", turn=True)
    m.box(x0, y0, 2.35, EAST1, SOUTH, 2.42, "wood.dark", "north east")
    m.solid(x0, y0, 0, EAST1, SOUTH, 2.42)
    m.box(x0 - 0.05, 5.35, 0.02, x0, 6.25, 2.05, "paint.door", "bottom east")
    m.box(x0 - 0.054, 5.62, 1.3, x0 - 0.05, 5.98, 1.7, "black", "east")
    m.box(x0 - 0.1, 6.06, 0.95, x0 - 0.05, 6.09, 1.2, "steel", "east")
    face = letters("練習室", 0.42, 0.14, 0.11)
    m._face(face, [(x0 - 0.0535, 6.01, 1.78), (x0 - 0.0535, 5.59, 1.78), (x0 - 0.0535, 5.59, 1.92), (x0 - 0.0535, 6.01, 1.92)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    # sheet music on the west wall, by the way in
    bookcase(m, WEST, 4.7, 6.6, 1, (0.1, 0.44, 0.78, 1.12, 1.46), pick, 1.86, full=0.9)
    m.solid(WEST, 4.7, 0, WEST + 0.24, 6.6, 1.86)
    m.print("composer.2", (WEST + 0.003, 3.4, 1.4), 0.36, "east", 0.48)
    m.print("cleaning", (WEST + 0.003, 4.15, 1.45), 0.4, "east", tilt=1)
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.003, strength=0.75)
    return m


# --- films --------------------------------------------------------------------------------------


@module("film.fit")
def film_fit():
    """A wide screen, long tables with folding seats that look at it, the desk with the machines."""
    m = Module("film.fit")
    pick = random.Random(139)
    # the screen in its case, with a lesson on it
    m.box(WEST, 1.0, 2.62, WEST + 0.18, 6.0, 2.78, "steel.white", "west")
    m.box(WEST + 0.1, 1.2, 0.78, WEST + 0.106, 5.8, 2.62, "black", "top")
    m.print("slide", (WEST + 0.1085, 3.5, 0.86), 2.72, "east", 1.7)
    m.box(WEST + 0.106, 1.28, 0.86, WEST + 0.1085, 2.138, 2.56, "cloth.white", "west")
    m.box(WEST + 0.106, 4.862, 0.86, WEST + 0.1085, 5.72, 2.56, "cloth.white", "west")
    for y in (0.62, 6.45):
        loudspeaker(m, WEST, y, 1.7, 1)
    # the desk beside it
    m.box(1.15, 4.4, 0, 1.8, 5.6, 0.88, "wood.dark", "bottom", solid=True)
    m.slab(1.1, 4.35, 0.88, 1.85, 5.65, 0.91, "black", 0.02)
    m.print("rack", (1.8025, 4.8, 0.06), 0.52, "east", 0.8)
    screen_at(m, 1.65, 4.8, 0.91, -1, "screen.table")
    m.tube((1.5, 5.4, 0.91), (1.42, 5.38, 1.2), 0.007, "steel")
    m.ball((1.41, 5.37, 1.22), 0.03, "black", 10, 6, 1.2)
    lectern(m, 1.3, 1.1, 1.9)
    # rows of tables, seats fixed to the floor behind them
    for x in (3.3, 4.75, 6.2, 7.65, 9.1, 10.55):
        for y0, y1 in ((0.5, 3.0), (3.95, 6.0)):
            m.slab(x, y0, 0.68, x + 0.42, y1, 0.71, "desk", 0.02)
            m.box(x + 0.02, y0 + 0.04, 0.2, x + 0.045, y1 - 0.04, 0.68, "wood.dark", "top")
            for y in (y0 + 0.04, (y0 + y1) / 2 - 0.02, y1 - 0.08):
                m.box(x + 0.05, y, 0, x + 0.35, y + 0.04, 0.68, "steel", "top bottom")
            m.solid(x, y0, 0, x + 0.42, y1, 0.71)
            n = round((y1 - y0) / 0.62)
            w = (y1 - y0) / n
            for k in range(n):
                y, down = y0 + w * (k + 0.5), pick.random() < 0.3
                s = x + 0.86
                m.box(s - 0.03, y - 0.03, 0, s + 0.03, y + 0.03, 0.42, "steel", "bottom top")
                m.slab(s - 0.02, y - 0.23, 0.5, s + 0.06, y + 0.23, 0.86, "cloth.navy", 0.02)
                if down:
                    m.slab(s - 0.42, y - 0.22, 0.4, s - 0.02, y + 0.22, 0.47, "cloth.navy", 0.05)
                else:
                    m.slab(s - 0.1, y - 0.22, 0.42, s - 0.022, y + 0.22, 0.8, "cloth.navy", 0.02)
            m.solid(x + 0.74, y0, 0, x + 0.94, y1, 0.86)
    # the projector looks at the screen
    m.slab(4.9, 3.25, 2.5, 5.4, 3.75, 2.66, "steel.white", 0.04)
    m.rod((4.87, 3.42, 2.58), "x", 0.04, 0.05, "black", 14)
    m.rod((5.15, 3.5, 2.66), "z", CEILING - 2.66, 0.03, "steel.white", 8, caps=False)
    # blackout curtains, drawn back; walls that swallow sound
    m.box(0.12, 0.17, 2.72, WIDE - 0.12, 0.2, 2.75, "alu")
    for a, b in ((0.14, 1.3), (BAY - 0.55, BAY + 0.55), (2 * BAY - 0.55, 2 * BAY + 0.55), (WIDE - 1.3, WIDE - 0.14)):
        folds(m, (a, 0.2), (b, 0.2), 0.1, 2.72, "curtain.wine", pick, 0.075, 0.04)
    for a in (0.5, 2.25, 4.0):
        absorber(m, a, a + 1.7, 0.5, 2.6, ("east", EAST3), "panel.cloth")
    for i in range(4):
        absorber(m, 2.7 + 2.05 * i, 4.7 + 2.05 * i, 0.55, 2.0, ("north", SOUTH), "panel.cloth")
    corridor_board(m, 3.6, 6.4, (("festival", 0.42, 0.594), ("career", 0.36, 0.51), ("news", 0.36, 0.51), ("cover.3", 0.36, 0.49), ("sheet.b", 0.21, 0.297)), pick)
    cooler(m, 3.9, 1.9)
    cooler(m, 8.7, 3.5)
    m.contact(0.1, 0.02, WIDE - 0.1, DEPTH - 0.1, 0.003, 1024, strength=0.75)
    return m
