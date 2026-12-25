"""The ground floor of the administration building: the entrance with its shoe lockers, the office with
a counter, the principal, the staff room, the infirmary, and a wide toilet beside the tea kitchen."""
import math
import random

from parts import (
    BAY, CEILING, CORRIDOR_CEILING, DEPTH, OPENING, STOREY, WALL, letters, loft, module, outer_wall, plate, shell_walls, wall_clock, window,
)
from shapes import Module

WEST = 0.08
TOP = 2.86  # of the windows above the doors
SOUTH, NORTH = DEPTH - 0.08, DEPTH + 0.08  # faces of the wall to the corridor
UV = [(0, 0), (1, 0), (1, 1), (0, 1)]


# --- what the rooms are made of -----------------------------------------------------------------


def dado(m, a, b, high=1.1):
    """The green of the corridor's wall and its skirting, from `a` to `b`."""
    m.box(a, NORTH, 0.09, b, NORTH + 0.004, high, "wainscot", "bottom south")
    m.box(a, NORTH, 0, b, NORTH + 0.0075, 0.09, "rubber", "bottom south")


def corridor_board(m, x0, x1, sheets, pick, z0=1.22, z1=2.02):
    """Felt in a frame on the corridor's side of the wall, with sheets on it."""
    y = NORTH
    m.box(x0, y, z0, x1, y + 0.012, z1, "felt", "south")
    for a in ((x0 - 0.03, z0 - 0.03, x1 + 0.03, z0), (x0 - 0.03, z1, x1 + 0.03, z1 + 0.03), (x0 - 0.03, z0, x0, z1), (x1, z0, x1 + 0.03, z1)):
        m.box(a[0], y, a[1], a[2], y + 0.025, a[3], "alu", "south")
    x = x0 + 0.08
    for name, w, h in sheets:
        m.print(name, (x + w / 2, y + 0.0145, z1 - 0.06 - h + pick.uniform(-0.03, 0.02)), w, "north", h, tilt=pick.uniform(-1.2, 1.2))
        x += w + 0.07


def cooler(m, x, y):
    """Cooling in the ceiling, as in the classrooms."""
    m.slab(x - 0.47, y - 0.47, CEILING - 0.035, x + 0.47, y + 0.47, CEILING, "steel.white", 0.03)
    m.box(x - 0.24, y - 0.24, CEILING - 0.037, x + 0.24, y + 0.24, CEILING - 0.035, "cloth.grey", "top north south east west")
    for a in ((-0.36, -0.4, 0.36, -0.35), (-0.36, 0.35, 0.36, 0.4), (-0.4, -0.32, -0.35, 0.32), (0.35, -0.32, 0.4, 0.32)):
        m.box(x + a[0], y + a[1], CEILING - 0.037, x + a[2], y + a[3], CEILING - 0.035, "black", "top north south east west")


def shell(m, width, doors, lights, floor="floor.vinyl", skirting="rubber", glass="glass"):
    """Floor, ceiling and walls. `doors`: openings (x0, x1) to the corridor; `lights`: windows
    (x0, x1, z0) beside them, which reach from z0 to the height of those above the doors."""
    m.box(0, 0, -0.2, width, NORTH, 0, floor, "south north east west", solid=True)
    m.box(0, 0, CEILING, width, SOUTH, CEILING + 0.05, "ceiling.board", "top east west")
    shell_walls(m, width)
    m.box(0, SOUTH, TOP, width, NORTH, STOREY, "plaster", "top", solid=True)
    holes = sorted([(*d, None) for d in doors] + list(lights))
    ends = [0.0, *(x for hole in holes for x in hole[:2]), width]
    for a, b in zip(ends[::2], ends[1::2]):
        if b - a > 1e-6:
            m.box(a, SOUTH, 0, b, NORTH, TOP, "plaster", "bottom", solid=True)
            dado(m, a, b)
    for a, b, z in lights:
        dado(m, a, b, min(z, 1.1))
        m.box(a, SOUTH, 0, b, NORTH, z, "plaster", "bottom east west", solid=True)
        window(m, a, b, z, TOP, DEPTH, max(1, round((b - a) / 0.9)), 1.95 if z < 1.5 else None, glass, "wood", 0.12)
        m.solid(a, DEPTH - 0.05, z, b, DEPTH + 0.05, TOP)
    for a, b in doors:
        m.box(a, SOUTH - 0.01, OPENING, b, NORTH + 0.01, OPENING + 0.06, "wood")
        window(m, a, b, OPENING + 0.06, TOP, DEPTH, max(1, round((b - a) / 0.9)), glass=glass, frame="wood", depth=0.12)
        m.solid(a, DEPTH - 0.05, OPENING, b, DEPTH + 0.05, TOP)
        for x in (a - 0.04, b - 0.012):
            m.box(x, SOUTH - 0.01, 0, x + 0.052, NORTH + 0.01, OPENING, "wood", "bottom", turn=True)
        m.box(a, DEPTH - 0.05, 0, b, DEPTH + 0.05, 0.006, "alu", "bottom")
    for x0, x1 in ((WEST, WEST + 0.012), (width - WEST - 0.012, width - WEST)):
        m.box(x0, 0.015, 0, x1, SOUTH, 0.09, skirting, "bottom")


def blinds(m, width, low=2.05):
    for i in range(round(width / BAY)):
        a, b = BAY * i + 0.14, BAY * (i + 1) - 0.14
        m.box(a, 0.09, 2.62, b, 0.15, 2.68, "steel.white")
        m.box(a + 0.02, 0.115, low, b - 0.02, 0.12, 2.62, "curtain", "top")
        m.box(a + 0.02, 0.108, low - 0.02, b - 0.02, 0.127, low, "alu")


def folds(m, a, b, z0, z1, key, pick, step=0.09, deep=0.03):
    """A curtain from `a` to `b` in the plan, gathered into folds; seen from both sides."""
    length = math.dist(a, b)
    n = max(4, round(length / step))
    along = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    line = []
    for i in range(n + 1):
        t = length * (i + (pick.uniform(-0.2, 0.2) if 0 < i < n else 0)) / n
        side = deep * (1 if i % 2 else -1) * pick.uniform(0.7, 1.1)
        line.append((a[0] + along[0] * t - along[1] * side, a[1] + along[1] * t + along[0] * side))
    m.sheet(line, z0, z1, key)


def turned(way, base):
    """`span(d0, d1)`: the x between two distances from `base` in the direction `way`."""
    return lambda d0, d1: sorted((base + way * d0, base + way * d1))


def office_chair(m, x, y, yaw, key="cloth.grey"):
    """On castors; its user looks towards -x."""
    turn = (yaw, x, y)
    m.slab(x - 0.22, y - 0.23, 0.43, x + 0.22, y + 0.23, 0.485, key, 0.07, yaw=turn)
    m.slab(x + 0.2, y - 0.2, 0.62, x + 0.245, y + 0.2, 0.97, key, 0.015, yaw=turn)
    m.tube((x + 0.1, y, 0.42), (x + 0.255, y, 0.75), 0.018, "black", yaw=turn)
    m.rod((x, y, 0.09), "z", 0.34, 0.026, "steel", 6, caps=False)
    for i in range(5):
        a = math.radians(yaw + 72 * i + 20)
        m.tube((x, y, 0.115), (x + 0.28 * math.cos(a), y + 0.28 * math.sin(a), 0.06), 0.017, "black", sides=3)
        m.box(x + 0.27 * math.cos(a) - 0.02, y + 0.27 * math.sin(a) - 0.02, 0, x + 0.27 * math.cos(a) + 0.02, y + 0.27 * math.sin(a) + 0.02, 0.05, "black", "bottom")


def screen(m, x, y, z, way, picture, wide=0.5):
    """A display on its foot that looks towards `way`."""
    span, high = turned(way, x), wide * 0.6
    a, b = span(0, 0.03)
    m.box(a, y - wide / 2, z + 0.1, b, y + wide / 2, z + 0.1 + high, "black")
    a, b = span(-0.02, 0.0)
    m.box(a, y - 0.03, z + 0.01, b, y + 0.03, z + 0.2, "black", "bottom")
    a, b = span(-0.1, 0.1)
    m.box(a, y - 0.12, z, b, y + 0.12, z + 0.012, "black", "bottom")
    m.print(picture, (x + way * 0.0325, y, z + 0.112), wide - 0.024, "east" if way > 0 else "west", high - 0.024)


def row_of_files(m, x, y, z, way, w, high, pick, deep=0.23):
    """Books and files `w` wide from `y` on; their spines look towards `way`."""
    first = pick.uniform(0, 1 - w / 0.65)
    m.print(pick.choice(("books", "books2", "books3")), (x, y + w / 2, z), w, "east" if way > 0 else "west", high, part=(first, first + w / 0.65))
    a, b = turned(way, x)(-deep, -0.001)
    m.box(a, y, z, b, y + w, z + high * 0.8, "steel.desk", "bottom top " + ("east" if way > 0 else "west"))
    m.box(a + 0.008, y + 0.008, z, b - 0.008, y + w - 0.008, z + high * 0.8 - 0.012, "paper", "bottom north south east west")


def pile(m, x, y, z, pick, sheets=0.02):
    """Paper on a table."""
    turn = (pick.uniform(-12, 12), x, y)
    m.box(x - 0.15, y - 0.105, z, x + 0.15, y + 0.105, z + sheets, "paper", "bottom", yaw=turn)
    m.print(pick.choice(("sheet.a", "sheet.b", "sheet.c")), (x + 0.148 * math.cos(math.radians(turn[0])), y + 0.148 * math.sin(math.radians(turn[0])), z + sheets + 0.0025), 0.205, "up", 0.29, tilt=turn[0])


def mug(m, x, y, z, key):
    m.rod((x, y, z), "z", 0.09, 0.04, key, 10)
    m.rod((x, y, z + 0.0902), "z", 0.003, 0.034, "wood.dark", 10)


def telephone(m, x, y, z, way):
    a, b = turned(way, x)(-0.1, 0.1)
    m.slab(a, y - 0.09, z, b, y + 0.11, z + 0.045, "cloth.grey", 0.02)
    m.slab(a + 0.01, y - 0.085, z + 0.045, b - 0.01, y - 0.03, z + 0.085, "black", 0.015)


def steel_desk(m, x, y, way, pick, computer=True):
    """The desk of a teacher, 0.7 m deep and 1 m wide from `y` on, with what lies on it. Its back is at
    `x`, whoever works there sits on the side `way`."""
    span = turned(way, x)
    a, b = span(0.004, 0.7)
    m.slab(a, y + 0.004, 0.69, b, y + 0.996, 0.72, "steel.desk", 0.012)
    a, b = span(0.01, 0.03)
    m.box(a, y + 0.03, 0.12, b, y + 0.97, 0.69, "steel.white", "top")
    a, b = span(0.03, 0.66)
    m.box(a, y + 0.02, 0.03, b, y + 0.05, 0.69, "steel.white", "top")
    m.box(a, y + 0.57, 0.06, b, y + 0.98, 0.69, "steel.white", "top")
    front = "west" if way > 0 else "east"
    for z in (0.27, 0.48):
        s, t = span(0.66, 0.6625)
        m.box(s, y + 0.58, z - 0.003, t, y + 0.97, z + 0.003, "black", front)
    for z in (0.21, 0.43, 0.64):
        s, t = span(0.66, 0.672)
        m.box(s, y + 0.7, z, t, y + 0.85, z + 0.018, "steel", front)
    z = 0.72
    # files at the back, all sorts of paper in front of them
    w = pick.uniform(0.3, 0.5)
    left = pick.random() < 0.5
    row_of_files(m, x + way * 0.27, y + (0.03 if left else 0.97 - w), z, way, w, pick.uniform(0.25, 0.3), pick)
    if computer:
        yy = y + (0.68 if left else 0.32)
        screen(m, x + way * 0.2, yy, z, way, pick.choice(("screen.table", "screen.mail", "screen.off")), 0.46)
        a, b = span(0.42, 0.55)
        m.box(a, yy - 0.2, z, b, yy + 0.2, z + 0.016, "black", "bottom")
        m.box(span(0.44, 0.53)[0], yy + 0.23, z, span(0.44, 0.53)[1], yy + 0.28, z + 0.025, "black", "bottom")
    else:
        for _ in range(2):
            pile(m, x + way * pick.uniform(0.4, 0.5), y + pick.uniform(0.3, 0.7), z, pick, pick.uniform(0.004, 0.01))
    pile(m, x + way * 0.44, y + (0.19 if left else 0.83), z, pick, pick.choice((0.012, 0.03, 0.07)))
    if pick.random() < 0.6:
        mug(m, x + way * 0.36, y + (0.4 if left else 0.6), z, pick.choice(("ceramic", "red", "bin.blue", "paint.green")))
    if pick.random() < 0.35:
        telephone(m, x + way * 0.5, y + (0.12 if not left else 0.9), z + 0.0, way)


def cupboard(m, x, y0, y1, z0, z1, way, deep, key="steel.white", leaves=2, glass=False):
    """Against a wall at `x`, its doors look towards `way`."""
    span = turned(way, x)
    a, b = span(0, deep)
    back, front = ("west", "east") if way > 0 else ("east", "west")
    if glass:
        for y in (y0, y1 - 0.02):
            m.box(a, y, z0, b, y + 0.02, z1, key, back + " bottom")
        m.box(a, y0 + 0.02, z1 - 0.02, b, y1 - 0.02, z1, key, back + " north south")
        s, t = span(0, 0.012)
        m.box(s, y0 + 0.02, z0, t, y1 - 0.02, z1 - 0.02, key, back + " north south top bottom")
        x1 = x + way * (deep - 0.012)
        quad = [(x1, y0 + 0.02, z0), (x1, y1 - 0.02, z0), (x1, y1 - 0.02, z1 - 0.02), (x1, y0 + 0.02, z1 - 0.02)]
        m._face("glass", quad if way > 0 else [quad[1], quad[0], quad[3], quad[2]], UV)
        s, t = span(deep - 0.02, deep)
        for i in range(1, leaves):
            y = y0 + (y1 - y0) * i / leaves
            m.box(s, y - 0.012, z0, t, y + 0.012, z1 - 0.02, "alu", "top bottom")
        return
    m.box(a, y0, z0, b, y1, z1, key, back + (" bottom" if z0 <= 0.1 else ""))
    for i in range(leaves):
        w = (y1 - y0) / leaves
        s, t = span(deep, deep + 0.0025)
        if i:
            m.box(s, y0 + w * i - 0.003, z0 + 0.03, t, y0 + w * i + 0.003, z1 - 0.03, "black", back)
        s, t = span(deep, deep + 0.014)
        y = y0 + w * i + (w - 0.09 if i % 2 == 0 else 0.06)
        m.box(s, y, (z0 + z1) / 2 - 0.05, t, y + 0.03, (z0 + z1) / 2 + 0.05, "steel", back)


def plant(m, x, y, high, pick, leaves=26):
    """A rubber tree in a pot."""
    loft(m, [(x, y, 0.12, 0.12, 0.0), (x, y, 0.17, 0.17, 0.3), (x, y, 0.15, 0.15, 0.3), (x, y, 0.145, 0.145, 0.27)], "ceramic", 14, 2.0, "wood.dark")
    m.tube((x, y, 0.26), (x + 0.03, y, high * 0.92), 0.014, "wood.dark")
    for i in range(leaves):
        a, z = 2.4 * i + pick.uniform(-0.3, 0.3), 0.5 + (high - 0.5) * i / leaves
        long, wide, droop = pick.uniform(0.2, 0.3), pick.uniform(0.05, 0.075), pick.uniform(-0.08, 0.1)
        u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        at = lambda d, s, up: (x + 0.02 + u[0] * d + v[0] * s, y + u[1] * d + v[1] * s, z + up)
        blade = [at(0.03, 0, 0), at(long * 0.55, -wide, 0.05), at(long, 0, 0.05 + droop), at(long * 0.55, wide, 0.05)]
        m._face("leaf", blade, [(0, 0.5), (0.5, 0), (1, 0.5), (0.5, 1)])


def framed(m, picture, x, y, z, w, h, way, key="wood.dark"):
    """A picture behind glass on a wall at `x`."""
    a, b = turned(way, x)(0, 0.02)
    m.box(a, y - w / 2 - 0.025, z - 0.025, b, y + w / 2 + 0.025, z + h + 0.025, key, "west" if way > 0 else "east")
    m.print(picture, (x + way * 0.0225, y, z), w, "east" if way > 0 else "west", h)


def notice_board(m, x, y0, y1, z0, z1, way, sheets, pick):
    """Felt in an aluminium frame, with sheets pinned to it."""
    side = "west" if way > 0 else "east"
    a, b = turned(way, x)(0, 0.012)
    m.box(a, y0, z0, b, y1, z1, "felt", side)
    a, b = turned(way, x)(0, 0.025)
    for c in ((y0 - 0.03, z0 - 0.03, y1 + 0.03, z0), (y0 - 0.03, z1, y1 + 0.03, z1 + 0.03), (y0 - 0.03, z0, y0, z1), (y1, z0, y1 + 0.03, z1)):
        m.box(a, c[0], c[1], b, c[2], c[3], "alu", side)
    y = y0 + 0.08
    for name, w, h in sheets:
        m.print(name, (x + way * 0.0145, y + w / 2, z1 - 0.06 - h + pick.uniform(-0.03, 0.02)), w, "east" if way > 0 else "west", h, tilt=pick.uniform(-1.2, 1.2))
        y += w + 0.06


# --- the entrance -------------------------------------------------------------------------------

HALL = 3 * BAY
CANOPY = 2.7  # how far it reaches from the wall
LOCKERS = (1.7, 4.9)  # from south to north


@module("facade.entrance")
def facade_entrance():
    """A pair of doors between fixed panes, below a deep canopy, with two steps' worth of terrace."""
    m = Module("facade.entrance")
    for x in (0.0, BAY - 0.22):
        m.box(x, -0.42, 0, x + 0.22, -WALL, STOREY, "concrete", "north")
    outer_wall(m, 0, BAY, 2.6, STOREY, -WALL, 0, skip="top")
    for x0, x1 in ((0, 0.3), (BAY - 0.3, BAY)):
        outer_wall(m, x0, x1, 0, 2.6, -WALL, 0, skip="top bottom")
    x0, x1, y = 1.3, 3.2, -0.09
    window(m, 0.3, BAY - 0.3, 2.12, 2.6, y, 4, outside="south")
    for a, b in ((0.3, x0 + 0.045), (x1 - 0.045, BAY - 0.3)):
        window(m, a, b, 0.008, 2.12, y, 1, 0.9, outside="south")
        m.solid(a, y - 0.04, 0, b, y + 0.04, 2.6)
    m.solid(0.3, y - 0.03, 2.12, BAY - 0.3, y + 0.03, 2.6)
    m.box(0.3, -WALL, -0.2, BAY - 0.3, 0, 0.008, "terrazzo", "south north", solid=True)
    # the terrace, down to the yard in one step
    m.box(0, -CANOPY - 0.3, -0.2, BAY, -WALL, 0.003, "tile.porch", "bottom east west", solid=True)
    m.box(0, -CANOPY - 0.303, -0.004, BAY, -CANOPY - 0.22, 0.006, "grip", "bottom")
    m.ramp(0, BAY, (-CANOPY - 0.85, -0.16), (-CANOPY - 0.3, 0.0))
    # the canopy
    m.box(0, -CANOPY, 2.95, BAY, -WALL, 3.3, "concrete", "north")
    m.box(0, -CANOPY - 0.02, 2.93, BAY, -CANOPY, 3.33, "steel.white", "north")
    m.slab(BAY / 2 - 0.3, -1.6, 2.90, BAY / 2 + 0.3, -1.3, 2.95, "steel.white", 0.03)
    plate(m, "stain", 0.0, 2.95, BAY, 3.3, ("south", -CANOPY - 0.0235))
    m.box(x0 + 0.15, -1.5, 0.002, x1 - 0.15, -0.5, 0.012, "rubber", "bottom")
    return m


@module("entrance.shell")
def entrance_shell():
    """Tiles as far as people walk in the shoes they came in, then the floor of the school."""
    m = Module("entrance.shell")
    edge = LOCKERS[1] + 0.35
    m.box(0, 0, -0.2, HALL, edge, 0, "tile.porch", "south north east west", solid=True)
    m.box(0, edge, -0.2, HALL, NORTH, 0, "floor.vinyl", "south north east west", solid=True)
    m.box(WEST, edge - 0.02, 0, HALL - WEST, edge + 0.02, 0.006, "alu", "bottom")
    m.box(0, 0, CEILING, HALL, SOUTH, CEILING + 0.05, "ceiling.board", "top east west")
    m.box(0, SOUTH, CORRIDOR_CEILING, HALL, NORTH, STOREY, "plaster", "top")
    for x0, x1, inner in ((0, 0.08, 1), (HALL - 0.08, HALL, -1)):
        m.box(x0, -0.1, 0, x1, NORTH, STOREY, "plaster", "top bottom", solid=True)
        a, b = (x1, x1 + 0.006) if inner > 0 else (x0 - 0.006, x0)
        m.box(a, 0.0, 0, b, NORTH, 1.1, "wainscot", "bottom south")
    for x in (BAY, 2 * BAY):
        m.box(x - 0.2, SOUTH - 0.24, 0, x + 0.2, NORTH, CORRIDOR_CEILING + 0.02, "plaster", "bottom top", solid=True)
        m.box(x - 0.206, SOUTH - 0.246, 0, x + 0.206, NORTH + 0.006, 1.1, "wainscot", "bottom")
    return m


def shoe_lockers(m, x, sides, name, first):
    """Five rows of ten little doors on every side that is open; `x` is the middle."""
    y0, y1 = LOCKERS
    a, b = x - (0.35 if -1 in sides else 0.0), x + (0.35 if 1 in sides else 0.0)
    m.box(a + 0.02, y0 + 0.02, 0, b - 0.02, y1 - 0.02, 0.09, "black", "top bottom")
    m.box(a, y0, 0.09, b, y1, 1.62, "wood", "", solid=False)
    m.box(a - 0.012, y0 - 0.012, 1.62, b + 0.012, y1 + 0.012, 1.65, "wood.dark")
    m.solid(a, y0, 0, b, y1, 1.65)
    z0, z1, n, rows = 0.13, 1.6, 10, 5
    for k, way in enumerate(sides):
        face = b if way > 0 else a
        m.print("lockers" if (first + k) % 2 == 0 else "lockers.b", (face + way * 0.0025, (y0 + y1) / 2, z0), y1 - y0 - 0.06, "east" if way > 0 else "west", z1 - z0)
        lo, hi = sorted((face, face + way * 0.014))
        back = "west" if way > 0 else "east"
        for i in range(n + 1):
            y = y0 + 0.03 + (y1 - y0 - 0.06) * i / n
            m.box(lo, y - 0.008, z0 - 0.03, hi, y + 0.008, z1 + 0.015, "wood", back + " bottom", turn=True)
        for i in range(rows + 1):
            z = z0 + (z1 - z0) * i / rows
            m.box(lo, y0, z - 0.009, hi, y1, z + 0.009, "wood", back)
    # whose they are, on the end that people come from
    m.box(x - 0.13, y0 - 0.026, 1.66, x + 0.13, y0 - 0.014, 1.84, "steel.white", "") if len(sides) == 2 else None
    if len(sides) == 2:
        face = letters(name, 0.26, 0.18, 0.1)
        for y, looks in ((y0 - 0.0285, "south"), (y0 - 0.0115, "north")):
            plate(m, face, x - 0.13, 1.66, x + 0.13, 1.84, (looks, y))


def duckboard(m, x0, x1, y0, y1):
    for y in (y0 + 0.06, y1 - 0.1):
        m.box(x0 + 0.02, y, 0, x1 - 0.02, y + 0.04, 0.03, "wood", "bottom top")
    n = round((x1 - x0) / 0.115)
    for i in range(n):
        x = x0 + (x1 - x0) * i / n
        m.box(x, y0, 0.03, x + 0.085, y1, 0.048, "wood", "", turn=True)


def umbrellas(m, x0, x1, y, pick):
    """A rack, with those that were left on some rainy day."""
    y0, y1, h = y, y + 0.32, 0.55
    for x in (x0, x1):
        for yy in (y0, y1):
            m.tube((x, yy, 0), (x, yy, h), 0.012, "steel")
    for yy in (y0, y1, (y0 + y1) / 2):
        m.tube((x0, yy, h), (x1, yy, h), 0.01, "steel")
    m.box(x0, y0, 0.02, x1, y1, 0.05, "steel", "bottom")
    for _ in range(5):
        px, py, t = pick.uniform(x0 + 0.1, x1 - 0.1), y0 + pick.choice((0.08, 0.24)), pick.uniform(-0.06, 0.06)
        key = pick.choice(("cloth.navy", "black", "glass.frost", "cloth.red", "black"))
        m.tube((px, py, 0.06), (px + t, py, 0.66), 0.022, key, sides=6)
        m.tube((px + t, py, 0.66), (px + t * 1.3, py, 0.84), 0.008, "wood.dark")
    m.solid(x0, y0, 0, x1, y1, 0.7)


@module("entrance.fit")
def entrance_fit():
    """Lockers for shoes, duckboards, umbrellas, a plan of the school, cups in a case."""
    m = Module("entrance.fit")
    pick = random.Random(61)
    rows = [0.1, 2.25, 4.5, 6.75, 9.0, 11.25, HALL - 0.1]
    for i, x in enumerate(rows):
        sides = (1,) if i == 0 else (-1,) if i == len(rows) - 1 else (-1, 1)
        shoe_lockers(m, x, sides, ("", "1年", "1年", "2年", "2年", "3年", "")[i], i)
        if i:
            a = rows[i - 1] + (0.35 if i > 0 else 0)
            duckboard(m, a + 0.12, x - 0.35 - 0.12, LOCKERS[1] + 0.42, LOCKERS[1] + 0.95)
    for x in (3.55, 8.05):
        umbrellas(m, x, x + 1.9, 0.3, pick)
    # yellow tiles for whoever feels the way with a stick
    m.box(6.6, 0.02, 0.0, 6.9, LOCKERS[0] - 0.5, 0.005, "lemon", "bottom south")
    # the west wall: a plan of the school, notices
    m.box(WEST, 5.5, 1.05, WEST + 0.03, 7.0, 2.05, "alu", "west")
    m.print("plan", (WEST + 0.0325, 6.25, 1.08), 1.44, "east", 0.94)
    # the east wall: what the clubs have won
    x = HALL - WEST
    cupboard(m, x, 5.35, 7.05, 0.0, 0.8, -1, 0.42, "wood", 3)
    cupboard(m, x, 5.35, 7.05, 0.8, 2.1, -1, 0.42, "wood", 2, glass=True)
    m.box(x - 0.4, 5.37, 1.42, x - 0.012, 7.03, 1.435, "wood", "east north south")
    trophies(m, x - 0.21, 5.5, 6.95, 0.8, pick, 5)
    trophies(m, x - 0.21, 5.55, 6.9, 1.435, pick, 4)
    m.solid(x - 0.42, 5.35, 0, x, 7.05, 2.1)
    # notices on the pillars, a bin, what somebody lost
    m.print("health", (BAY - 0.0, SOUTH - 0.2495, 1.3), 0.3, "south")
    m.print("notice.shoes", (2 * BAY, SOUTH - 0.2495, 1.3), 0.3, "south")
    m.box(4.72, 6.95, 0, 5.32, 7.3, 0.62, "wood", "bottom", solid=True)
    m.box(4.75, 6.98, 0.62, 5.29, 7.27, 0.63, "cardboard", "bottom")
    face = letters("落とし物", 0.42, 0.14, 0.1)
    plate(m, face, 4.81, 0.36, 5.23, 0.5, ("south", 6.9475))
    plant(m, 8.62, 6.95, 1.5, pick)
    m.solid(8.45, 6.8, 0, 8.8, 7.12, 1.0)
    # the name of the school on the canopy
    name = letters("県立青葉台高等学校", 3.3, 0.3, 0.27, (0.16, 0.16, 0.17), (0.87, 0.87, 0.84))
    plate(m, name, HALL / 2 - 1.65, 2.98, HALL / 2 + 1.65, 3.28, ("south", -CANOPY - 0.026))
    m.contact(0.1, 0.02, HALL - 0.1, DEPTH, 0.0085, strength=0.75)
    return m


def trophies(m, x, y0, y1, z, pick, count):
    for i in range(count):
        y = y0 + (y1 - y0) * (i + 0.5) / count
        r, h, kind = pick.uniform(0.045, 0.07), pick.uniform(0.2, 0.36), pick.random()
        m.box(x - r, y - r, z, x + r, y + r, z + 0.05, pick.choice(("wood.dark", "black")), "bottom")
        z1 = z + 0.05
        if kind < 0.65:
            loft(m, [(x, y, r * 0.6, r * 0.6, z1), (x, y, r * 0.18, r * 0.18, z1 + h * 0.2), (x, y, r * 0.2, r * 0.2, z1 + h * 0.4), (x, y, r * 0.9, r * 0.9, z1 + h * 0.62), (x, y, r, r, z1 + h), (x, y, r * 0.85, r * 0.85, z1 + h), (x, y, r * 0.5, r * 0.5, z1 + h * 0.7)], "brass", 12, 2.0, "brass")
            for s in (-1, 1):
                m.tube((x, y + s * r * 0.85, z1 + h * 0.6), (x, y + s * r * 1.5, z1 + h * 0.8), 0.005, "brass")
                m.tube((x, y + s * r * 1.5, z1 + h * 0.8), (x, y + s * r * 0.95, z1 + h * 0.95), 0.005, "brass")
        else:
            m.box(x - 0.012, y - 0.075, z1, x + 0.012, y + 0.075, z1 + 0.2, "wood.red", "bottom")
            m.box(x - 0.0145, y - 0.05, z1 + 0.05, x - 0.012, y + 0.05, z1 + 0.15, "brass", "east")


# --- the office with a counter -------------------------------------------------------------------


@module("office.shell")
def office_shell():
    m = Module("office.shell")
    shell(m, BAY, [(0.42, 2.22)], [(2.6, 4.1, 1.0)])
    blinds(m, BAY)
    # a counter through the wall, and what it is for
    m.box(2.55, SOUTH - 0.42, 0.955, 4.15, NORTH + 0.2, 1.012, "wood")
    for x in (2.75, 3.95):
        m.box(x - 0.02, NORTH, 0.8, x + 0.02, NORTH + 0.16, 0.955, "wood", "south top")
    m.solid(2.55, SOUTH - 0.42, 0.9, 4.15, NORTH + 0.2, 1.012)
    face = letters("事務室  受付", 1.0, 0.16, 0.11, (0.95, 0.95, 0.92), (0.16, 0.34, 0.27))
    m.box(2.85, NORTH, 2.02, 3.85, NORTH + 0.012, 2.18, "steel.white", "")
    plate(m, face, 2.85, 2.02, 3.85, 2.18, ("north", NORTH + 0.0145))
    return m


@module("office.fit")
def office_fit():
    """Two desks that face each other, cupboards, a safe, a copier, keys."""
    m = Module("office.fit")
    pick = random.Random(67)
    east = BAY - WEST
    for y in (1.2, 2.2):
        for way in (-1, 1):
            steel_desk(m, 2.3, y, way, pick, computer=y < 2)
            office_chair(m, 2.3 + way * 0.98, y + 0.45, (0 if way > 0 else 180) + pick.uniform(-25, 25))
            m.solid(*turned(way, 2.3)(0.7, 1.2)[:1], y + 0.2, 0, turned(way, 2.3)(0.7, 1.2)[1], y + 0.7, 0.9)
    m.solid(1.6, 1.2, 0, 3.0, 3.2, 0.72)
    cupboard(m, WEST, 0.4, 3.1, 0.0, 0.9, 1, 0.42, leaves=4)
    cupboard(m, WEST, 0.4, 3.1, 0.92, 1.95, 1, 0.38, leaves=4, glass=True)
    for z in (0.93, 1.44):
        if z > 1:
            m.box(WEST + 0.012, 0.42, z - 0.015, WEST + 0.36, 3.08, z, "steel.white", "west north south")
        y = 0.5
        while y < 2.5:
            w = pick.uniform(0.35, 0.58)
            row_of_files(m, WEST + 0.3, y, z, 1, w, 0.31, pick, 0.25)
            y += w + pick.uniform(0.02, 0.12)
    m.solid(WEST, 0.4, 0, WEST + 0.44, 3.1, 1.95)
    # the safe, the keys above it
    m.slab(WEST + 0.016, 3.45, 0.04, WEST + 0.6, 4.1, 0.95, "paint.green", 0.02)
    m.rod((WEST + 0.6, 3.8, 0.55), "x", 0.03, 0.05, "steel", 14)
    m.box(WEST + 0.6, 3.6, 0.5, WEST + 0.64, 3.63, 0.62, "steel", "west")
    m.solid(WEST, 3.45, 0, WEST + 0.6, 4.1, 0.95)
    framed(m, "keys", WEST, 3.78, 1.25, 0.62, 0.62, 1, "steel.white")
    m.print("calendar", (WEST + 0.003, 4.75, 1.35), 0.4, "east")
    m.print("sheet.b", (WEST + 0.003, 5.25, 1.5), 0.21, "east", 0.297, tilt=1)
    # the copier
    x0 = east - 0.62
    m.slab(x0, 3.5, 0.03, east - 0.02, 4.45, 0.92, "steel.white", 0.03)
    m.slab(x0 + 0.02, 3.53, 0.92, east - 0.04, 4.42, 1.05, "cloth.grey", 0.03)
    m.slab(x0 - 0.02, 4.0, 1.05, x0 + 0.2, 4.4, 1.09, "black", 0.02)
    for z in (0.25, 0.45, 0.65):
        m.box(x0 - 0.0025, 3.54, z, x0, 4.41, z + 0.006, "black", "east")
    m.box(x0 - 0.18, 3.62, 0.76, x0, 4.0, 0.775, "steel.white", "east")
    m.box(x0 - 0.16, 3.66, 0.775, x0 - 0.0, 3.96, 0.785, "paper", "bottom east")
    m.solid(x0, 3.5, 0, east, 4.45, 1.05)
    # low cupboards below the counter, and what lies on it
    cupboard(m, east, 5.0, 6.9, 0.0, 0.85, -1, 0.42, leaves=3)
    m.solid(east - 0.44, 5.0, 0, east, 6.9, 0.85)
    row_of_files(m, east - 0.12, 5.1, 0.85, -1, 0.55, 0.3, pick, 0.1)
    m.slab(east - 0.36, 5.85, 0.85, east - 0.06, 6.2, 1.02, "steel.white", 0.02)
    m.print("notice.visit", (3.2, SOUTH - 0.15, 1.014), 0.26, "up", 0.19, tilt=-90)
    m.rod((3.75, SOUTH - 0.2, 1.012), "z", 0.012, 0.045, "brass", 14)
    m.ball((3.75, SOUTH - 0.2, 1.024), 0.036, "brass", 12, 6, 0.8)
    telephone(m, 2.82, SOUTH - 0.22, 1.012, 1)
    # opposite the cupboards: what is due, a clock
    notice_board(m, east, 1.2, 3.1, 1.15, 2.0, -1, (("notice.staff", 0.45, 0.32), ("year", 0.42, 0.594), ("sheet.a", 0.21, 0.297), ("news", 0.3, 0.42)), pick)
    dial = Module("office.fit")
    wall_clock(dial, 0, 0, 0)
    m.adopt(dial, lambda p: (east - p[0], 4.2 - p[1], 2.15 + p[2]), lambda n: (-n[0], -n[1], n[2]))
    m.print("notice.visit", (3.35, NORTH + 0.007, 0.42), 0.42, "north", 0.31)
    plant(m, 0.42, 6.7, 1.25, pick, 18)
    m.solid(0.27, 6.55, 0, 0.57, 6.85, 0.9)
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.003, strength=0.75)
    return m


# --- the principal ------------------------------------------------------------------------------


@module("principal.shell")
def principal_shell():
    m = Module("principal.shell")
    shell(m, BAY, [(0.42, 1.36)], [(2.2, 4.1, OPENING + 0.06)], "carpet", "wood.dark", "glass.frost")
    # panels of wood below, a rail on them
    for x0, x1, skip in ((WEST, WEST + 0.018, "west"), (BAY - WEST - 0.018, BAY - WEST, "east")):
        m.box(x0, 0.02, 0.09, x1, SOUTH, 0.95, "wood.red", skip + " bottom", turn=True)
        a, b = (x0, x1 + 0.012) if skip == "west" else (x0 - 0.012, x1)
        m.box(a, 0.02, 0.95, b, SOUTH, 0.99, "wood.dark", skip)
    m.box(1.42, SOUTH - 0.018, 0, BAY - WEST - 0.018, SOUTH, 0.95, "wood.red", "north bottom", turn=True)
    m.box(1.42, SOUTH - 0.03, 0.95, BAY - WEST - 0.03, SOUTH, 0.99, "wood.dark", "north")
    pick = random.Random(71)
    m.tube((0.12, 0.16, 2.66), (BAY - 0.12, 0.16, 2.66), 0.016, "brass")
    for a, b in ((0.14, 0.75), (BAY - 0.75, BAY - 0.14)):
        folds(m, (a, 0.16), (b, 0.16), 0.06, 2.65, "curtain.gold", pick, 0.075, 0.035)
    return m


def sofa(m, x, y0, y1, way, key="leather"):
    """Its back is towards -`way`."""
    span = turned(way, x)
    a, b = span(0.0, 0.8)
    m.box(a + 0.04, y0 + 0.04, 0, b - 0.04, y1 - 0.04, 0.12, "black", "top bottom")
    m.slab(a, y0, 0.12, b, y1, 0.3, key, 0.03)
    n = max(1, round((y1 - y0 - 0.3) / 0.62))
    w = (y1 - y0 - 0.3) / n
    for i in range(n):
        a, b = span(0.2, 0.79)
        m.slab(a, y0 + 0.155 + w * i, 0.3, b, y0 + 0.145 + w * (i + 1), 0.43, key, 0.05)
        a, b = span(0.05, 0.25)
        m.slab(a, y0 + 0.155 + w * i, 0.43, b, y0 + 0.145 + w * (i + 1), 0.78, key, 0.05)
    for y in (y0, y1 - 0.15):
        a, b = span(0.0, 0.78)
        m.slab(a, y, 0.3, b, y + 0.15, 0.58, key, 0.04)
    m.solid(*span(0, 0.8)[:1], y0, 0, span(0, 0.8)[1], y1, 0.75)


@module("principal.fit")
def principal_fit():
    """A heavy desk with its back to the window, sofas for visitors, cups, and the flag of the school."""
    m = Module("principal.fit")
    pick = random.Random(73)
    east = BAY - WEST
    # the desk: whoever sits behind it sees the door
    x0, x1, y0, y1 = 1.35, 3.15, 1.35, 2.2
    m.slab(x0, y0, 0.71, x1, y1, 0.75, "wood.red", 0.02)
    m.box(x0 + 0.08, y1 - 0.09, 0.05, x1 - 0.08, y1 - 0.06, 0.71, "wood.red", "top")
    for a in (x0 + 0.05, x1 - 0.5):
        m.box(a, y0 + 0.06, 0.03, a + 0.45, y1 - 0.09, 0.71, "wood.red", "top north")
        for z in (0.26, 0.48):
            m.box(a + 0.02, y0 + 0.0575, z, a + 0.43, y0 + 0.06, z + 0.005, "black", "north")
        for z in (0.16, 0.38, 0.6):
            m.box(a + 0.17, y0 + 0.045, z, a + 0.28, y0 + 0.06, z + 0.015, "brass", "north")
    m.solid(x0, y0, 0, x1, y1, 0.75)
    m.box(1.95, 1.42, 0.75, 2.55, 1.84, 0.754, "leather", "bottom")
    m.print("sheet.a", (2.24, 1.5, 0.7555), 0.21, "up", 0.297, tilt=-90)
    m.box(1.5, 1.98, 0.75, 1.92, 2.1, 0.80, "wood.dark", "bottom")
    m.box(2.4, 2.0, 0.75, 2.75, 2.05, 0.82, "wood.dark", "bottom")
    face = letters("校 長", 0.33, 0.06, 0.05, (0.92, 0.86, 0.68), (0.16, 0.12, 0.09))
    plate(m, face, 2.41, 0.755, 2.74, 0.815, ("north", 2.0525))
    telephone(m, 2.95, 1.62, 0.75, -1)
    for x, key in ((1.6, "paper"), (1.6, "paper")):
        m.box(x - 0.14, 1.5, 0.75, x + 0.14, 1.85, 0.80, "wood.red", "bottom")
    m.box(1.49, 1.53, 0.8, 1.71, 1.82, 0.812, "paper", "bottom")
    # an armchair of leather
    cx, cy = 2.25, 0.86
    turn = (-90, cx, cy)
    m.slab(cx - 0.27, cy - 0.27, 0.40, cx + 0.27, cy + 0.27, 0.5, "leather", 0.07, yaw=turn)
    m.slab(cx + 0.2, cy - 0.27, 0.5, cx + 0.32, cy + 0.27, 1.12, "leather", 0.04, yaw=turn)
    for s in (-0.29, 0.29):
        m.slab(cx - 0.2, cy + s - 0.035, 0.63, cx + 0.22, cy + s + 0.035, 0.68, "leather", 0.02, yaw=turn)
        m.tube((cx, cy + s, 0.42), (cx, cy + s, 0.63), 0.016, "black", yaw=turn)
    m.rod((cx, cy, 0.1), "z", 0.3, 0.03, "steel", 8, caps=False)
    for i in range(5):
        a = math.radians(72 * i + 18)
        m.tube((cx, cy, 0.12), (cx + 0.32 * math.cos(a), cy + 0.32 * math.sin(a), 0.05), 0.022, "steel")
    m.solid(cx - 0.32, cy - 0.34, 0, cx + 0.32, cy + 0.28, 1.1)
    # sofas on both sides of a low table
    sofa(m, 0.3, 3.25, 5.0, 1)
    sofa(m, BAY - 0.3, 3.25, 5.0, -1)
    a, b = (1.92, 3.5), (2.58, 4.75)
    m.slab(a[0], a[1], 0.4, b[0], b[1], 0.44, "wood.red", 0.02)
    for x in (a[0] + 0.05, b[0] - 0.1):
        for y in (a[1] + 0.05, b[1] - 0.1):
            m.box(x, y, 0, x + 0.05, y + 0.05, 0.4, "wood.red", "top bottom", turn=True)
    m.box(a[0] + 0.07, a[1] + 0.07, 0.16, b[0] - 0.07, b[1] - 0.07, 0.175, "wood.red")
    m.solid(*a, 0, *b, 0.44)
    m.slab(2.05, 3.98, 0.44, 2.45, 4.28, 0.446, "ceramic.in", 0.1)
    loft(m, [(2.25, 4.13, 0.05, 0.05, 0.446), (2.25, 4.13, 0.075, 0.075, 0.52), (2.25, 4.13, 0.04, 0.04, 0.6), (2.25, 4.13, 0.034, 0.034, 0.6), (2.25, 4.13, 0.03, 0.03, 0.56)], "ceramic", 14, 2.0, "black")
    for i in range(7):
        t = 2 * math.pi * i / 7
        tip = (2.25 + 0.1 * math.cos(t), 4.13 + 0.1 * math.sin(t), 0.78 + 0.04 * math.sin(3 * t))
        m.tube((2.25, 4.13, 0.58), tip, 0.003, "paint.green", sides=3)
        m.ball(tip, 0.022, ("lemon", "red", "paper")[i % 3], 6, 4)
    # a case with cups and albums, the safe beside it
    cupboard(m, east, 5.35, 7.1, 0.0, 0.8, -1, 0.42, "wood.red", 3)
    cupboard(m, east, 5.35, 7.1, 0.8, 2.05, -1, 0.42, "wood.red", 2, glass=True)
    m.box(east - 0.4, 5.37, 1.4, east - 0.012, 7.08, 1.415, "wood.red", "east north south")
    trophies(m, east - 0.2, 5.5, 7.0, 1.415, pick, 5)
    y = 5.45
    while y < 6.5:
        w = pick.uniform(0.35, 0.5)
        row_of_files(m, east - 0.14, y, 0.8, -1, w, 0.32, pick, 0.24)
        y += w + 0.04
    m.solid(east - 0.42, 5.35, 0, east, 7.1, 2.05)
    # a flag that is carried in at the entrance ceremony
    x, y = 0.38, 0.62
    m.rod((x, y, 0), "z", 0.06, 0.17, "wood.dark", 16)
    m.rod((x, y, 0.06), "z", 2.1, 0.016, "wood.dark", 8)
    m.ball((x, y, 2.2), 0.04, "brass", 10, 6)
    folds(m, (x + 0.02, y), (x + 0.32, y + 0.08), 1.05, 2.05, "flag", pick, 0.05, 0.03)
    m.solid(x - 0.17, y - 0.17, 0, x + 0.17, y + 0.17, 1.8)
    # on the walls
    framed(m, "motto", WEST, 4.1, 1.62, 1.35, 0.55, 1)
    for i, (y, name) in enumerate(((2.0, "award.a"), (2.62, "award.b"))):
        framed(m, name, WEST, y, 1.5, 0.46, 0.33, 1)
    for i in range(6):
        framed(m, f"head.{i}", east, 1.25 + 0.5 * i, 2.1, 0.27, 0.35, -1)
    framed(m, "landscape", east, 3.95, 1.25, 1.1, 0.68, -1, "brass")
    plant(m, 4.0, 0.62, 1.7, pick, 30)
    m.solid(3.83, 0.45, 0, 4.17, 0.8, 1.2)
    m.contact(0.12, 0.02, BAY - 0.12, DEPTH - 0.12, 0.003, strength=0.75)
    return m


# --- the staff room -----------------------------------------------------------------------------

STAFF = 3 * BAY


@module("staff.shell")
def staff_shell():
    m = Module("staff.shell")
    high = OPENING + 0.06
    shell(m, STAFF, [(0.42, 2.22), (STAFF - 2.22, STAFF - 0.42)], [(2.5, 4.4, high), (4.6, 6.65, high), (6.85, 8.9, high), (9.1, 11.0, high)])
    blinds(m, STAFF, 2.2)
    return m


@module("staff.desks")
def staff_desks():
    """Three blocks of desks, eight teachers each, everyone with an own disorder."""
    m = Module("staff.desks")
    pick = random.Random(79)
    for x in (3.1, 6.3, 9.5):
        for i in range(4):
            for way in (-1, 1):
                steel_desk(m, x, 1.35 + i, way, pick, pick.random() < 0.75)
                away = pick.choice((0.86, 0.95, 1.05))
                office_chair(m, x + way * away, 1.8 + i + pick.uniform(-0.05, 0.05), (0 if way > 0 else 180) + pick.gauss(0, 22), pick.choice(("cloth.grey", "cloth.grey", "cloth.navy")))
        m.solid(x - 0.7, 1.35, 0, x + 0.7, 5.35, 0.9)
        for way in (-1, 1):
            a, b = turned(way, x)(0.7, 1.12)
            m.solid(a, 1.55, 0, b, 5.1, 0.7)
    return m


@module("staff.fit")
def staff_fit():
    """The plan of the month, the desk of the vice principal, keys, a printer, cupboards, a sofa corner."""
    m = Module("staff.fit")
    pick = random.Random(83)
    east = STAFF - WEST
    # what happens this month, on the west wall
    m.box(WEST, 1.5, 0.95, WEST + 0.03, 5.1, 2.15, "ceramic", "west")
    m.print("month", (WEST + 0.0325, 3.3, 0.97), 3.54, "east", 1.16)
    for a in ((1.47, 0.92, 5.13, 0.95), (1.47, 2.15, 5.13, 2.18), (1.47, 0.95, 1.5, 2.15), (5.1, 0.95, 5.13, 2.15)):
        m.box(WEST, a[0], a[1], WEST + 0.045, a[2], a[3], "alu", "west")
    m.box(WEST, 1.9, 0.90, WEST + 0.1, 4.7, 0.915, "alu", "west")
    for y, key in ((2.4, "red"), (2.6, "black"), (2.85, "bin.blue")):
        m.rod((WEST + 0.06, y, 0.925), "y", 0.13, 0.009, key, 6)
    wall_clock(m, WEST, 3.3, 2.5)
    # the vice principal sees everybody
    steel_desk(m, 1.45, 2.85, -1, pick)
    office_chair(m, 0.45, 3.3, 180 + 12, "leather")
    m.solid(0.75, 2.85, 0, 1.45, 3.85, 0.9)
    m.solid(0.3, 3.05, 0, 0.7, 3.55, 0.9)
    # cupboards along the east wall
    for a, b in ((0.5, 2.3), (2.32, 4.12)):
        cupboard(m, east, a, b, 0.0, 0.9, -1, 0.42, leaves=3)
        cupboard(m, east, a, b, 0.92, 1.95, -1, 0.38, leaves=3, glass=True)
        m.box(east - 0.36, a + 0.02, 1.425, east - 0.012, b - 0.02, 1.44, "steel.white", "east north south")
        for z in (0.93, 1.44):
            y = a + 0.08
            while y < b - 0.6:
                w = pick.uniform(0.32, 0.56)
                row_of_files(m, east - 0.12, y, z, -1, w, 0.31, pick, 0.25)
                y += w + pick.uniform(0.02, 0.1)
    m.solid(east - 0.44, 0.5, 0, east, 4.12, 1.95)
    for y, h in ((0.75, 0.3), (1.4, 0.24), (3.0, 0.32)):
        m.box(east - 0.4, y, 1.95, east - 0.03, y + 0.5, 1.95 + h, "cardboard", "bottom", yaw=(pick.uniform(-4, 4), east - 0.2, y + 0.25))
    # the printer
    x0 = east - 0.66
    m.slab(x0, 4.45, 0.03, east - 0.02, 5.45, 0.95, "steel.white", 0.03)
    m.slab(x0 + 0.02, 4.48, 0.95, east - 0.04, 5.42, 1.09, "cloth.grey", 0.03)
    m.slab(x0 - 0.03, 4.95, 1.09, x0 + 0.2, 5.38, 1.13, "black", 0.02)
    for z in (0.25, 0.45, 0.65):
        m.box(x0 - 0.0025, 4.49, z, x0, 5.41, z + 0.006, "black", "east")
    m.box(x0 - 0.2, 4.55, 0.78, x0, 4.95, 0.795, "steel.white", "east")
    m.box(x0 - 0.18, 4.6, 0.795, x0, 4.9, 0.81, "paper", "bottom east")
    m.solid(x0, 4.45, 0, east, 5.45, 1.1)
    for i in range(3):
        m.box(east - 0.42, 5.62, 0.24 * i, east - 0.1, 6.05, 0.24 * (i + 1) - 0.004, "cardboard", "bottom", yaw=(pick.uniform(-5, 5), east - 0.26, 5.83))
    m.solid(east - 0.44, 5.6, 0, east - 0.05, 6.1, 0.72)
    # along the wall to the corridor: pigeonholes, keys, notices
    y = SOUTH
    x0, x1 = 3.0, 5.4
    m.box(x0, y - 0.36, 0, x1, y, 0.1, "black", "north top bottom")
    m.box(x0, y - 0.38, 0.1, x1, y, 1.3, "steel.white", "north bottom", solid=True)
    m.print("trays", ((x0 + x1) / 2, y - 0.3825, 0.14), x1 - x0 - 0.06, "south", 1.12)
    for i, key in ((0, "paint.green"), (1, "bin.blue"), (2, "cloth.grey")):
        m.box(x0 + 0.1 + 0.5 * i, y - 0.33, 1.3, x0 + 0.5 + 0.5 * i, y - 0.05, 1.3 + 0.12 + 0.05 * i, key, "bottom north")
    m.box(6.0, y - 0.07, 1.15, 6.72, y, 1.8, "steel.white", "north")
    m.print("keys", (6.36, y - 0.0725, 1.18), 0.64, "south", 0.58)
    for name, x, w in (("notice.staff", 7.35, 0.45), ("escape", 7.95, 0.3), ("news", 8.4, 0.3), ("year", 8.95, 0.42)):
        m.print(name, (x, y - 0.003, 1.2), w, "south", tilt=pick.uniform(-1, 1))
    # a table to talk at, beside the eastern door
    m.slab(9.7, 6.35, 0.68, 10.7, 6.95, 0.71, "desk", 0.05)
    m.rod((10.2, 6.65, 0.02), "z", 0.66, 0.035, "steel", 8, caps=False)
    m.rod((10.2, 6.65, 0.0), "z", 0.02, 0.25, "steel", 16)
    pile(m, 10.05, 6.6, 0.71, pick, 0.01)
    mug(m, 10.4, 6.75, 0.71, "paint.green")
    m.solid(9.7, 6.35, 0, 10.7, 6.95, 0.71)
    cooler(m, 3.9, 3.4)
    cooler(m, 8.7, 3.4)
    corridor_board(m, 3.6, 6.4, (("year", 0.42, 0.594), ("notice.staff", 0.45, 0.32), ("news", 0.36, 0.51), ("sheet.c", 0.21, 0.297), ("festival", 0.42, 0.594)), pick)
    # below the windows
    for a, b in ((4.4, 5.6), (7.6, 8.8)):
        m.box(a, 0.03, 0, b, 0.36, 0.7, "steel.white", "bottom south", solid=True)
        m.box(a + (b - a) / 2 - 0.003, 0.36, 0.03, a + (b - a) / 2 + 0.003, 0.3625, 0.67, "black", "south")
    for x in (4.7, 5.2, 8.0, 8.5):
        loft(m, [(x, 0.2, 0.06, 0.06, 0.7), (x, 0.2, 0.085, 0.085, 0.84), (x, 0.2, 0.075, 0.075, 0.84), (x, 0.2, 0.07, 0.07, 0.82)], pick.choice(("ceramic", "wood.red", "paint.green")), 12, 2.0, "wood.dark")
        for i in range(9):
            t, up = 2.4 * i, 0.06 + 0.018 * i
            tip = (x + (0.16 - 0.01 * i) * math.cos(t), 0.2 + (0.13 - 0.01 * i) * math.sin(t), 0.84 + up + 0.04)
            side = (-0.03 * math.sin(t), 0.03 * math.cos(t))
            mid = (x + 0.07 * math.cos(t), 0.2 + 0.07 * math.sin(t), 0.85 + up + 0.03)
            m._face("leaf", [(x, 0.2, 0.83), (mid[0] + side[0], mid[1] + side[1], mid[2]), tip, (mid[0] - side[0], mid[1] - side[1], mid[2])], [(0, 0.5), (0.5, 0), (1, 0.5), (0.5, 1)])
    m.contact(0.1, 0.02, STAFF - 0.1, DEPTH - 0.1, 0.003, 1024, strength=0.75)
    return m


# --- the infirmary ------------------------------------------------------------------------------

SICK = 2 * BAY


@module("health.shell")
def health_shell():
    m = Module("health.shell")
    high = OPENING + 0.06
    shell(m, SICK, [(0.42, 2.22)], [(2.5, 4.4, high), (4.6, 6.5, high), (6.7, 8.6, high)], glass="glass.frost")
    blinds(m, SICK, 1.75)
    return m


def bed(m, x0, x1, y, quilt, pick):
    """Its head is in the east."""
    w = 0.95
    for x in (x0, x1 - 0.03):
        for yy in (y, y + w - 0.03):
            m.box(x, yy, 0, x + 0.03, yy + 0.03, 0.9 if x > x0 else 0.6, "steel.white", "bottom")
        m.box(x, y + 0.03, 0.55 if x == x0 else 0.85, x + 0.03, y + w - 0.03, 0.6 if x == x0 else 0.9, "steel.white", "north south")
        for k in range(1, 5):
            yy = y + w * k / 5
            m.box(x + 0.008, yy - 0.008, 0.3, x + 0.022, yy + 0.008, 0.55 if x == x0 else 0.85, "steel.white", "top bottom")
    m.box(x0 + 0.03, y + 0.01, 0.25, x1 - 0.03, y + w - 0.01, 0.31, "steel.white")
    m.slab(x0 + 0.035, y + 0.015, 0.31, x1 - 0.035, y + w - 0.015, 0.45, "cloth.white", 0.04)
    m.slab(x0 + 0.05, y - 0.012, 0.28, x1 - 0.72, y + w + 0.012, 0.49, quilt, 0.05)
    m.slab(x1 - 0.78, y - 0.014, 0.40, x1 - 0.58, y + w + 0.014, 0.505, "cloth.white", 0.04)
    m.slab(x1 - 0.42, y + 0.2, 0.45, x1 - 0.1, y + w - 0.2, 0.55, "cloth.white", 0.09)
    m.solid(x0, y, 0, x1, y + w, 0.6)


@module("health.fit")
def health_fit():
    """Three beds behind curtains, medicine, scales, an eye chart, and a desk where one is asked."""
    m = Module("health.fit")
    pick = random.Random(89)
    east = SICK - WEST
    # the beds
    for i, y in enumerate((0.75, 3.0, 5.25)):
        bed(m, east - 2.08, east - 0.05, y, ("quilt.blue", "quilt.pink", "quilt.blue")[i], pick)
        m.box(east - 0.42, y + 1.05, 0, east - 0.04, y + 1.43, 0.55, "steel.white", "bottom", solid=True)
        m.box(east - 0.4225, y + 1.07, 0.27, east - 0.42, y + 1.41, 0.276, "black", "east")
    x0, high = east - 2.45, 2.35
    for y in (0.4, 2.62, 4.87, 7.1):
        m.tube((x0, y, high), (east, y, high), 0.012, "alu")
        for x in (x0 + 0.6, east - 0.5):
            m.tube((x, y, high), (x, y, CEILING), 0.006, "alu", sides=3)
    m.tube((x0, 0.4, high), (x0, 7.1, high), 0.012, "alu")
    for y in (0.4, 7.1):
        m.tube((x0, y, high), (x0, y, CEILING), 0.006, "alu", sides=3)
    folds(m, (east - 0.05, 2.62), (x0 + 0.02, 2.62), 0.32, high, "curtain.pale", pick, 0.1, 0.035)
    folds(m, (east - 0.05, 4.87), (x0 + 0.02, 4.87), 0.32, high, "curtain.pale", pick, 0.1, 0.035)
    # one of them is asleep behind it
    folds(m, (x0, 2.66), (x0, 4.7), 0.32, high, "curtain.pale", pick, 0.1, 0.035)
    folds(m, (x0, 0.45), (x0, 0.95), 0.32, high, "curtain.pale", pick, 0.045, 0.05)
    folds(m, (x0, 6.6), (x0, 7.05), 0.32, high, "curtain.pale", pick, 0.045, 0.05)
    # the desk at the window
    steel_desk(m, 2.35, 0.5, 1, pick)
    office_chair(m, 3.35, 0.98, 25, "cloth.navy")
    m.solid(2.35, 0.5, 0, 3.05, 1.5, 0.9)
    m.solid(3.12, 0.75, 0, 3.58, 1.22, 0.9)
    for x, y in ((3.9, 1.7), (2.95, 2.05)):
        m.rod((x, y, 0.4), "z", 0.06, 0.17, "leather", 16)
        m.rod((x, y, 0.05), "z", 0.35, 0.025, "steel", 8, caps=False)
        for i in range(4):
            a = math.pi * (i / 2 + 0.25)
            m.tube((x, y, 0.09), (x + 0.21 * math.cos(a), y + 0.21 * math.sin(a), 0.01), 0.012, "steel")
        m.solid(x - 0.17, y - 0.17, 0, x + 0.17, y + 0.17, 0.46)
    # medicine and files on the west wall
    cupboard(m, WEST, 0.4, 1.9, 0.0, 0.85, 1, 0.42, leaves=3)
    cupboard(m, WEST, 0.4, 1.9, 0.86, 1.95, 1, 0.38, leaves=2, glass=True)
    for z in (0.87, 1.4):
        if z > 1:
            m.box(WEST + 0.012, 0.42, z - 0.012, WEST + 0.36, 1.88, z, "steel.white", "west north south")
        bottles(m, WEST + 0.12, 0.5, 1.8, z, pick)
        bottles(m, WEST + 0.24, 0.5, 1.8, z, pick)
    m.solid(WEST, 0.4, 0, WEST + 0.44, 1.9, 1.95)
    # a basin with a mirror
    y = 2.6
    m.box(WEST, 2.1, 0.82, WEST + 0.012, 3.1, 1.9, "tile.wall", "west")
    m.box(WEST, 2.15, 0.0, WEST + 0.5, 3.05, 0.78, "steel.white", "west bottom", solid=True)
    m.box(WEST + 0.5, 2.597, 0.05, WEST + 0.5025, 2.603, 0.74, "black", "west")
    loft(m, [(WEST + 0.27, y, 0.27, 0.45, 0.78), (WEST + 0.27, y, 0.27, 0.45, 0.82), (WEST + 0.29, y, 0.19, 0.3, 0.82), (WEST + 0.29, y, 0.16, 0.26, 0.72), (WEST + 0.29, y, 0.05, 0.08, 0.68)], "ceramic", 24, 5.0, "ceramic.deep", ("ceramic.in", "ceramic.deep"))
    m.rod((WEST + 0.06, y, 0.82), "z", 0.14, 0.014, "alu", 8)
    m.rod((WEST + 0.06, y, 0.95), "x", 0.17, 0.011, "alu", 8)
    m.box(WEST + 0.012, 2.33, 1.12, WEST + 0.022, 2.87, 1.8, "mirror", "west")
    m.slab(WEST + 0.05, 2.9, 0.82, WEST + 0.13, 2.98, 1.0, "ceramic", 0.02)
    m.box(WEST + 0.012, 2.93, 1.15, WEST + 0.022, 3.07, 1.5, "cloth.white", "west")
    # how tall, how heavy, how well one sees
    m.box(WEST + 0.05, 3.5, 0, WEST + 0.5, 3.95, 0.05, "steel.white", "bottom")
    m.box(WEST + 0.05, 3.69, 0.05, WEST + 0.09, 3.76, 2.05, "steel.white", "bottom")
    m.print("ruler", (WEST + 0.0925, 3.725, 0.06), 0.05, "east", 1.96)
    m.box(WEST + 0.09, 3.68, 1.66, WEST + 0.36, 3.77, 1.69, "wood")
    m.slab(WEST + 0.09, 4.15, 0.0, WEST + 0.49, 4.5, 0.06, "cloth.grey", 0.03)
    m.box(WEST + 0.09, 4.29, 0.06, WEST + 0.13, 4.36, 0.95, "steel.white", "bottom")
    m.slab(WEST + 0.07, 4.2, 0.95, WEST + 0.15, 4.45, 1.12, "steel.white", 0.02)
    m.box(WEST + 0.15, 4.23, 0.99, WEST + 0.1525, 4.42, 1.08, "black", "west")
    m.solid(WEST, 3.5, 0, WEST + 0.5, 4.5, 1.2)
    m.box(WEST, 4.82, 1.0, WEST + 0.05, 5.18, 1.95, "steel.white", "west")
    m.print("eyes", (WEST + 0.0525, 5.0, 1.02), 0.32, "east", 0.9)
    m.print("health", (WEST + 0.003, 5.6, 1.25), 0.36, "east")
    m.print("notice.wash", (WEST + 0.003, 6.1, 1.25), 0.36, "east")
    # where one waits
    a, b = (WEST + 0.1, 5.35), (WEST + 0.6, 6.85)
    m.slab(a[0], a[1], 0.3, b[0], b[1], 0.42, "leather.green", 0.04)
    for y in (a[1] + 0.1, b[1] - 0.14):
        for x in (a[0] + 0.05, b[0] - 0.09):
            m.box(x, y, 0, x + 0.04, y + 0.04, 0.3, "steel", "top bottom")
    m.solid(*a, 0, *b, 0.42)
    # a table with a trolley beside it, a folding screen, scales of another kind
    x, y = 3.0, 4.2
    m.slab(x - 0.7, y - 0.5, 0.67, x + 0.7, y + 0.5, 0.7, "desk", 0.05)
    for dx in (-0.55, 0.55):
        for dy in (-0.35, 0.35):
            m.tube((x + dx, y + dy, 0), (x + dx, y + dy, 0.67), 0.018, "steel")
    m.solid(x - 0.7, y - 0.5, 0, x + 0.7, y + 0.5, 0.7)
    pile(m, x - 0.3, y + 0.1, 0.7, pick, 0.006)
    m.print("health", (x + 0.35, y - 0.15, 0.7025), 0.21, "up", 0.297, tilt=170)
    m.box(x + 0.02, y + 0.12, 0.7, x + 0.26, y + 0.24, 0.79, "paper", "bottom", yaw=(12, x + 0.14, y + 0.18))
    for dx, yaw in ((-0.4, 88), (0.35, 95)):
        for side in (-1, 1):
            cx, cy = x + dx, y + side * 0.78
            m.rod((cx, cy, 0.40), "z", 0.04, 0.16, "leather.green", 14)
            for i in range(4):
                a = math.pi * (i / 2 + 0.25)
                m.tube((cx + 0.1 * math.cos(a), cy + 0.1 * math.sin(a), 0.4), (cx + 0.17 * math.cos(a), cy + 0.17 * math.sin(a), 0), 0.011, "steel")
            m.solid(cx - 0.16, cy - 0.16, 0, cx + 0.16, cy + 0.16, 0.44)
    trolley(m, 4.75, 5.6, pick)
    cooler(m, 3.2, 4.0)
    cooler(m, 5.8, 4.0)
    corridor_board(m, 4.4, 6.6, (("health", 0.36, 0.51), ("notice.heat", 0.36, 0.51), ("notice.wash", 0.36, 0.51), ("escape", 0.42, 0.297)), pick)
    # a refrigerator for ice, a stretcher against the wall to the corridor
    m.slab(2.62, SOUTH - 0.6, 0.02, 3.17, SOUTH - 0.03, 1.35, "steel.white", 0.03)
    m.box(2.63, SOUTH - 0.6025, 0.46, 3.16, SOUTH - 0.6, 0.468, "black", "north")
    m.box(2.67, SOUTH - 0.625, 0.55, 2.69, SOUTH - 0.6, 0.85, "steel", "north")
    m.solid(2.62, SOUTH - 0.6, 0, 3.17, SOUTH, 1.35)
    m.slab(2.72, SOUTH - 0.45, 1.35, 3.05, SOUTH - 0.2, 1.52, "red", 0.03)
    m.box(2.82, SOUTH - 0.4525, 1.42, 2.95, SOUTH - 0.45, 1.45, "paper", "north")
    m.box(2.87, SOUTH - 0.4525, 1.37, 2.9, SOUTH - 0.45, 1.5, "paper", "north")
    for x in (3.55, 4.05):
        m.tube((x, SOUTH - 0.08, 0.02), (x, SOUTH - 0.08, 2.1), 0.017, "wood")
    m.box(3.57, SOUTH - 0.09, 0.2, 4.03, SOUTH - 0.075, 1.92, "leather.green", "")
    m.solid(3.5, SOUTH - 0.12, 0, 4.1, SOUTH, 2.0)
    m.print("notice.heat", (4.75, SOUTH - 0.003, 1.25), 0.36, "south")
    m.print("library", (5.25, SOUTH - 0.003, 1.27), 0.32, "south", tilt=1)
    m.contact(0.1, 0.02, SICK - 0.1, DEPTH - 0.1, 0.003, 1024, strength=0.75)
    return m


def bottles(m, x, y0, y1, z, pick):
    y = y0
    while y < y1 - 0.05:
        r, h = pick.uniform(0.022, 0.04), pick.uniform(0.09, 0.2)
        if pick.random() < 0.55:
            key = pick.choice(("wood.red", "ceramic", "ceramic", "paint.green", "bin.blue"))
            m.rod((x, y + r, z), "z", h, r, key, 8)
            m.rod((x, y + r, z + h), "z", 0.03, r * 0.6, pick.choice(("ceramic", "red", "black")), 6)
        else:
            m.box(x - 0.04, y, z, x + 0.04, y + 2 * r + 0.02, z + h, pick.choice(("paper", "red", "bin.blue", "paint.green", "lemon")), "bottom")
        y += 2 * r + pick.uniform(0.03, 0.08)


def trolley(m, x, y, pick):
    for dx in (-0.3, 0.3):
        for dy in (-0.2, 0.2):
            m.tube((x + dx, y + dy, 0.05), (x + dx, y + dy, 0.85), 0.012, "steel")
            m.ball((x + dx, y + dy, 0.03), 0.03, "black", 8, 4)
    for z in (0.25, 0.78):
        m.box(x - 0.31, y - 0.21, z, x + 0.31, y + 0.21, z + 0.015, "steel")
    bottles(m, x - 0.2, y - 0.18, y + 0.16, 0.795, pick)
    m.slab(x - 0.05, y - 0.14, 0.795, x + 0.24, y + 0.06, 0.83, "steel", 0.03)
    m.rod((x + 0.14, y + 0.13, 0.795), "z", 0.13, 0.05, "steel", 12)
    m.box(x - 0.2, y - 0.15, 0.265, x + 0.2, y + 0.15, 0.4, "cloth.white", "bottom")
    m.solid(x - 0.31, y - 0.21, 0, x + 0.31, y + 0.21, 0.85)


# --- the wide toilet and the tea kitchen --------------------------------------------------------

PARTITION = 2.62  # between the two, 0.1 m thick
BEHIND = 4.75  # the wall behind the toilet, 0.1 m thick


@module("wide.shell")
def wide_shell():
    """One bay for two rooms: a toilet with room for a wheelchair, and a kitchen as narrow as a boat's."""
    m = Module("wide.shell")
    m.box(0, 0, -0.2, PARTITION + 0.05, NORTH, 0, "tile.floor", "south north east west", solid=True)
    m.box(PARTITION + 0.05, 0, -0.2, BAY, NORTH, 0, "floor.vinyl", "south north east west", solid=True)
    m.box(0, 0, CEILING, BAY, SOUTH, CEILING + 0.05, "ceiling.board", "top east west")
    shell_walls(m, BAY)
    doors = ((0.42, 1.46), (2.95, 3.95))
    for a, b in ((0, doors[0][0]), (doors[0][1], doors[1][0]), (doors[1][1], BAY)):
        m.box(a, SOUTH, 0, b, NORTH, OPENING, "plaster", "bottom top", solid=True)
    m.box(0, SOUTH, OPENING, BAY, NORTH, STOREY, "plaster", "top", solid=True)
    for a, b in doors:
        for x in (a - 0.04, b - 0.012):
            m.box(x, SOUTH - 0.01, 0, x + 0.052, NORTH + 0.01, OPENING - 0.03, "alu", "bottom top")
        m.box(a - 0.04, SOUTH - 0.01, OPENING - 0.03, b + 0.04, NORTH + 0.01, OPENING + 0.02, "alu")
        m.box(a, DEPTH - 0.05, 0, b, DEPTH + 0.05, 0.006, "alu", "bottom")
    m.box(PARTITION, 0.0, 0, PARTITION + 0.1, SOUTH, CEILING, "plaster", "top bottom north", solid=True)
    m.box(WEST, BEHIND, 0, PARTITION, BEHIND + 0.1, CEILING, "plaster", "top bottom east west", solid=True)
    # tiles in the toilet
    high = 2.0
    m.box(WEST, BEHIND + 0.1, 0, WEST + 0.012, SOUTH, high, "tile.wall", "bottom west north south")
    m.box(PARTITION - 0.012, BEHIND + 0.1, 0, PARTITION, SOUTH, high, "tile.wall", "bottom east north south")
    m.box(WEST + 0.012, BEHIND + 0.1, 0, PARTITION - 0.012, BEHIND + 0.112, high, "tile.sage", "bottom south east west")
    m.box(1.54, SOUTH - 0.012, 0, PARTITION - 0.012, SOUTH, high, "tile.wall", "bottom north east")
    for a, b in ((0, 0.38), (1.5, 2.91), (3.99, BAY)):
        dado(m, a, b)
    m.box(PARTITION + 0.1, 0.015, 0, PARTITION + 0.112, SOUTH, 0.09, "rubber", "bottom west")
    m.box(BAY - WEST - 0.012, 5.6, 0, BAY - WEST, SOUTH, 0.09, "rubber", "bottom east")
    # the rail its door hangs on
    m.box(0.4, SOUTH - 0.1, OPENING + 0.02, 2.55, SOUTH - 0.012, OPENING + 0.12, "alu", "north")
    # who may go in
    m.box(1.75, NORTH, 1.42, 2.13, NORTH + 0.012, 1.84, "ceramic", "south")
    m.print("wheelchair", (1.94, NORTH + 0.0145, 1.44), 0.34, "north", 0.38)
    return m


@module("wide.fit")
def wide_fit():
    from wc import basin, toilet

    m = Module("wide.fit")
    pick = random.Random(97)
    # the toilet at the wall behind, with rails to hold on to
    y0 = BEHIND + 0.112
    seat = Module("wide.fit")
    toilet(seat, y0, 0.0, 1)
    turn_into(m, seat, 1.75)
    for x in (1.75 - 0.42, 1.75 + 0.42):
        m.tube((x, y0, 0.7), (x, y0 + 0.72, 0.7), 0.017, "steel.white", sides=8)
        if x < 1.75:
            m.tube((x, y0, 0.48), (x, y0 + 0.72, 0.48), 0.017, "steel.white", sides=8)
            m.tube((x, y0 + 0.72, 0.48), (x, y0 + 0.72, 0.7), 0.017, "steel.white", sides=8)
    m.tube((1.75 + 0.42, y0 + 0.72, 0.7), (1.75 + 0.42, y0 + 0.72, 1.4), 0.017, "steel.white", sides=8)
    m.solid(1.3, y0, 0, 2.2, y0 + 0.75, 0.75)
    x = PARTITION - 0.012
    m.box(x - 0.1, y0 + 0.55, 0.85, x, y0 + 0.7, 0.88, "steel", "east")
    m.rod((x - 0.055, y0 + 0.56, 0.81), "y", 0.12, 0.05, "paper", 10)
    m.box(x - 0.02, y0 + 0.85, 0.95, x, y0 + 0.97, 1.07, "red", "east")
    m.print("notice.call", (x - 0.003, y0 + 0.91, 1.12), 0.2, "west", 0.12)
    # a basin one can roll under, and a table for babies
    small = Module("wide.fit")
    basin(small, 0.0)
    against_west(m, small, 5.95)
    m.solid(WEST, 5.68, 0.6, WEST + 0.55, 6.22, 0.84)
    m.box(WEST + 0.012, 5.0, 0.75, WEST + 0.16, 5.55, 1.5, "steel.white", "west")
    m.box(WEST + 0.16, 5.2, 1.0, WEST + 0.1625, 5.36, 1.16, "bin.blue", "west")
    m.slab(2.25, SOUTH - 0.32, 0, 2.55, SOUTH - 0.03, 0.4, "ceramic", 0.04)
    # the kitchen: a long worktop with a sink
    x0, x1, y0, y1 = BAY - WEST - 0.6, BAY - WEST, 1.5, 4.7
    m.box(x0 + 0.03, y0, 0.08, x1, y1, 0.82, "steel.white", "east top bottom")
    m.box(x0 + 0.08, y0 + 0.02, 0, x1, y1 - 0.02, 0.08, "black", "east top bottom")
    a, b, c, d = x0 + 0.1, x1 - 0.12, 2.0, 2.75
    for box in ((x0, y0, x1, c), (x0, d, x1, y1), (x0, c, a, d), (b, c, x1, d)):
        m.box(box[0], box[1], 0.82, box[2], box[3], 0.85, "steel", "bottom")
    m.box(a, c, 0.66, b, d, 0.67, "steel", "bottom north south east west")
    for box in ((a - 0.004, c, a, d), (b, c, b + 0.004, d), (a, c - 0.004, b, c), (a, d, b, d + 0.004)):
        m.box(box[0], box[1], 0.66, box[2], box[3], 0.82, "steel", "top bottom")
    m.rod(((a + b) / 2, (c + d) / 2, 0.67), "z", 0.004, 0.05, "alu", 12)
    m.rod((x1 - 0.06, 2.37, 0.85), "z", 0.24, 0.013, "alu", 8)
    m.tube((x1 - 0.06, 2.37, 1.08), (x1 - 0.26, 2.37, 1.06), 0.012, "alu", sides=8)
    m.box(x1 - 0.012, y0, 0.85, x1, y1, 1.45, "tile.wall", "east bottom")
    for y in (y0 + 0.8, y0 + 1.6, y0 + 2.4):
        m.box(x0 + 0.0275, y - 0.003, 0.1, x0 + 0.03, y + 0.003, 0.8, "black", "east")
    for y in (y0 + 0.62, y0 + 0.92, y0 + 2.22, y0 + 2.52):
        m.box(x0 + 0.015, y, 0.62, x0 + 0.03, y + 0.1, 0.64, "steel", "east")
    m.solid(x0, y0, 0, x1, y1, 0.85)
    # a cooker with a kettle, cups upside down on a tray, a cupboard above
    m.slab(x0 + 0.06, 3.75, 0.85, x1 - 0.08, 4.35, 0.93, "steel", 0.03)
    for y in (3.9, 4.2):
        m.rod((x0 + 0.28, y, 0.93), "z", 0.02, 0.09, "black", 12)
    loft(m, [(x0 + 0.28, 3.9, 0.1, 0.1, 0.95), (x0 + 0.28, 3.9, 0.11, 0.11, 1.0), (x0 + 0.28, 3.9, 0.07, 0.07, 1.1), (x0 + 0.28, 3.9, 0.03, 0.03, 1.115)], "brass", 16, 2.0, "black")
    m.tube((x0 + 0.28, 3.98, 1.02), (x0 + 0.28, 4.06, 1.09), 0.012, "brass")
    m.tube((x0 + 0.28, 3.82, 1.1), (x0 + 0.28, 3.98, 1.18), 0.008, "black")
    m.tube((x0 + 0.28, 3.98, 1.18), (x0 + 0.28, 3.96, 1.1), 0.008, "black")
    m.slab(x0 + 0.12, 2.95, 0.85, x0 + 0.42, 3.4, 0.865, "wood.red", 0.03)
    for i in range(8):
        m.rod((x0 + 0.19 + 0.08 * (i % 3), 3.02 + 0.11 * (i // 3) + 0.03 * (i % 2), 0.865), "z", 0.07, 0.034, pick.choice(("ceramic", "ceramic", "bin.blue", "paint.green")), 10)
    cupboard(m, x1, 1.5, 4.2, 1.75, 2.45, -1, 0.34, leaves=4)
    m.solid(x1 - 0.34, 1.5, 1.75, x1, 4.2, 2.45)
    m.slab(x1 - 0.2, 4.28, 1.4, x1 - 0.012, 4.64, 2.0, "steel.white", 0.02)
    m.box(x1 - 0.2025, 4.36, 1.5, x1 - 0.2, 4.44, 1.56, "black", "east")
    m.tube((x1 - 0.1, 4.46, 0.86), (x1 - 0.1, 4.46, 1.4), 0.009, "alu")
    # a refrigerator, a bin, towels
    m.slab(x0, 4.95, 0.02, x1 - 0.02, 5.55, 1.65, "steel.white", 0.03)
    m.box(x0 - 0.0025, 4.96, 1.05, x0, 5.54, 1.058, "black", "east")
    m.box(x0 - 0.025, 5.0, 0.6, x0, 5.02, 1.0, "steel", "east")
    m.solid(x0, 4.95, 0, x1, 5.55, 1.65)
    m.print("sheet.c", (x0 - 0.0025, 5.3, 1.25), 0.21, "west", 0.297, tilt=-2)
    m.slab(x0 + 0.1, 5.75, 0, x1 - 0.03, 6.1, 0.55, "bin.blue", 0.04)
    m.slab(x0 + 0.085, 5.735, 0.55, x1 - 0.015, 6.115, 0.6, "steel.white", 0.04)
    m.solid(x0 + 0.1, 5.75, 0, x1, 6.1, 0.6)
    m.tube((PARTITION + 0.15, 2.0, 1.2), (PARTITION + 0.15, 3.2, 1.2), 0.01, "alu")
    for y in (2.2, 2.7):
        m.box(PARTITION + 0.135, y, 0.75, PARTITION + 0.165, y + 0.34, 1.215, pick.choice(("cloth.white", "quilt.blue")), "")
    notice_board(m, PARTITION + 0.1, 3.7, 5.1, 1.15, 1.85, 1, (("rules", 0.3, 0.42), ("notice.staff", 0.45, 0.32), ("sheet.b", 0.21, 0.297)), pick)
    m.print("calendar", (PARTITION + 0.103, 5.75, 1.3), 0.4, "east")
    wall_clock(m, PARTITION + 0.1, 4.4, 2.25)
    # a short curtain in its doorway, as in a shop
    m.tube((2.97, NORTH - 0.03, 1.9), (3.93, NORTH - 0.03, 1.9), 0.01, "wood")
    for a in (2.98, 3.46):
        folds(m, (a, NORTH - 0.03), (a + 0.45, NORTH - 0.03), 1.45, 1.9, "quilt.blue", pick, 0.11, 0.012)
    face = letters("給湯室", 0.5, 0.18, 0.13)
    m.box(3.98, NORTH, 1.6, 4.4, NORTH + 0.012, 1.76, "steel.white", "south")
    plate(m, face, 3.98, 1.6, 4.4, 1.76, ("north", NORTH + 0.0145))
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.003, strength=0.75)
    return m


def turn_into(m, part, x):
    """What was built looking east from the wall x = y0 stands at `x` and looks north from y = y0."""
    m.adopt(part, lambda p: (x - p[1], p[0], p[2]), lambda n: (-n[1], n[0], n[2]))


def against_west(m, part, y):
    """What was built for the north wall hangs on the west wall, its middle at `y`."""
    face = DEPTH - 0.092
    m.adopt(part, lambda p: (WEST + 0.012 + face - p[1], y + p[0], p[2]), lambda n: (-n[1], n[0], n[2]))


# --- doors --------------------------------------------------------------------------------------


@module("door.wood")
def door_wood():
    """The door of the principal: 0.9 m wide, its origin on the hinge."""
    m = Module("door.wood")
    w, h, a, b = 0.89, OPENING - 0.01, -0.02, 0.02
    m.box(0, a, 0.008, w, b, h, "wood.red", "", turn=True)
    for z0, z1 in ((0.15, 0.85), (1.0, 1.9)):
        for y, side in ((a - 0.006, "north"), (b, "south")):
            m.box(0.12, y, z0, w - 0.12, y + 0.006, z1, "wood.dark", side, turn=True)
    for y, side in ((a - 0.012, "north"), (b, "south")):
        m.box(w - 0.09, y, 0.9, w - 0.04, y + 0.012, 1.1, "brass", side)
    for y0, y1 in ((a - 0.06, a - 0.012), (b + 0.012, b + 0.06)):
        m.box(w - 0.075, y0, 1.0, w - 0.055, y1, 1.02, "brass")
    for y in (a - 0.065, b + 0.05):
        m.box(w - 0.19, y, 0.998, w - 0.055, y + 0.015, 1.022, "brass")
    return m


@module("door.wide")
def door_wide():
    """Slides along the wall inside the wide toilet; its origin is its lower west corner."""
    m = Module("door.wide")
    w, h, a, b = 1.12, OPENING, -0.02, 0.02
    m.box(0, a, 0.01, w, b, h, "panel.women", "")
    for y in (a - 0.05, b + 0.03):
        m.tube((w - 0.12, y + 0.01, 0.7), (w - 0.12, y + 0.01, 1.4), 0.014, "steel", sides=8)
        for z in (0.75, 1.35):
            m.box(w - 0.13, min(y + 0.01, a) if y < 0 else b, z, w - 0.11, a if y < 0 else y + 0.01, z + 0.02, "steel")
    m.box(0, a - 0.0025, 0.05, w, a, 0.25, "steel", "north")
    m.box(0, b, 0.05, w, b + 0.0025, 0.25, "steel", "south")
    return m
