"""Toilets for boys and girls: one bay each, with the same walls and basins. Module space as in
shapes.py; the corridor is in the north, behind y = DEPTH."""
import math

from parts import BAY, CEILING, DEPTH, STOREY, WALL, loft, module, outer_wall, plate, shell_walls, upright, window
from shapes import Module

TILED = 2.0  # height of the tiles
EAST = BAY - 0.092  # faces of the tiles
WEST = 0.092
FRONT = 2.98  # the doors of the cubicles on the east side
PITCH = 0.92
HINGE = 0.15  # from the beginning of a cubicle
LEAF = 0.62


@module("facade.wc")
def facade_wc():
    """High windows of frosted glass."""
    m = Module("facade.wc")
    for x in (0.0, BAY - 0.22):
        m.box(x, -0.42, 0, x + 0.22, -WALL, STOREY, "concrete", "north")
    outer_wall(m, 0, BAY, 0, 1.55, -WALL, 0, "tile.wall", "bottom")
    outer_wall(m, 0, BAY, 2.6, STOREY, -WALL, 0, skip="top")
    for x0, x1 in ((0, 0.75), (BAY - 0.75, BAY)):
        outer_wall(m, x0, x1, 1.55, 2.6, -WALL, 0, skip="top bottom")
    window(m, 0.75, BAY - 0.75, 1.55, 2.6, -0.09, 3, glass="glass.frost")
    m.solid(0.75, -0.12, 1.55, BAY - 0.75, -0.06, 2.6)
    m.box(0.7, -0.24, 1.52, BAY - 0.7, -WALL, 1.55, "alu", "north")
    m.box(0, -0.62, 2.72, BAY, -WALL, 2.82, "concrete", "north")
    for x in (0.32, BAY - 0.42):
        m.rod((x, -0.235, 0), "z", STOREY, 0.045, "steel.white", 6, caps=False)
    plate(m, "stain", 0.5, 0.0, BAY - 0.5, 1.5, ("south", -WALL - 0.004))
    return m


def basin(m, x):
    """On the north wall, with its tap, its trap and a mirror."""
    y, back = DEPTH - 0.33, DEPTH - 0.092
    outside = [(x, y + 0.08, 0.09, 0.07, 0.58), (x, y + 0.02, 0.20, 0.16, 0.68), (x, y, 0.25, 0.205, 0.79), (x, y, 0.25, 0.205, 0.81)]
    inside = [(x, y, 0.21, 0.165, 0.81), (x, y + 0.01, 0.18, 0.135, 0.74), (x, y + 0.02, 0.06, 0.05, 0.69)]
    loft(m, outside + inside, "ceramic", 28, 2.6, "ceramic.deep", within=("ceramic.in", "ceramic.deep"))
    m.rod((x, y + 0.02, 0.69), "z", 0.006, 0.03, "steel", 12)
    m.rod((x, y + 0.146, 0.765), "y", 0.006, 0.012, "black", 8)
    m.box(x - 0.24, back - 0.1, 0.72, x + 0.24, back, 0.83, "ceramic", "north")
    m.rod((x, back - 0.05, 0.83), "z", 0.1, 0.014, "alu", 8)
    m.rod((x, back - 0.17, 0.92), "y", 0.13, 0.011, "alu", 8)
    m.rod((x, back - 0.165, 0.89), "z", 0.03, 0.009, "alu", 6)
    m.box(x - 0.03, back - 0.056, 0.935, x + 0.03, back - 0.044, 0.945, "alu")
    # the trap: down, up again, and into the wall
    m.rod((x, y + 0.04, 0.42), "z", 0.17, 0.016, "alu", 8)
    m.tube((x, y + 0.04, 0.42), (x, y + 0.10, 0.40), 0.018, "alu", sides=6)
    m.tube((x, y + 0.10, 0.40), (x, y + 0.13, 0.47), 0.018, "alu", sides=6)
    m.rod((x, y + 0.12, 0.47), "y", back - y - 0.12, 0.016, "alu", 8, caps=False)
    m.rod((x, back - 0.012, 0.47), "y", 0.012, 0.036, "alu", 12)
    m.rod((x, y + 0.04, 0.53), "z", 0.03, 0.026, "alu", 8)
    m.box(x - 0.26, back - 0.012, 1.09, x + 0.26, back, 1.81, "alu", "north")
    m.box(x - 0.25, back - 0.016, 1.10, x + 0.25, back - 0.012, 1.80, "mirror", "north")


@module("wc.shell")
def wc_shell():
    """Walls, floor, basins and the wall that keeps the corridor from looking in."""
    m = Module("wc.shell")
    y0, y1, top = DEPTH - 0.08, DEPTH + 0.08, 2.1
    a, b = 0.45, 1.45
    m.box(0, 0, -0.2, BAY, y1, 0, "tile.floor", "south north east west", solid=True)
    m.box(0, 0, CEILING, BAY, y0, CEILING + 0.05, "ceiling.board", "top east west")
    shell_walls(m, BAY, ("tile.wall", TILED))
    for x0, x1 in ((0, a), (b, BAY)):
        m.box(x0, y0, 0, x1, y1, STOREY, "plaster", "top bottom", solid=True)
        m.box(max(x0, 0.08), y0 - 0.012, 0, min(x1, BAY - 0.08), y0, TILED, "tile.wall", "bottom north")
    m.box(a, y0, top, b, y1, STOREY, "plaster", "top east west", solid=True)
    for x in (a, b - 0.05):
        m.box(x, y0 - 0.02, 0, x + 0.05, y1 + 0.01, top, "alu", "bottom", turn=True)
    m.box(a + 0.05, y0 - 0.02, top - 0.05, b - 0.05, y1 + 0.01, top, "alu", "east west")
    m.box(a + 0.05, DEPTH - 0.05, 0, b - 0.05, DEPTH + 0.05, 0.006, "alu", "bottom")
    # the screen
    x1, ya, yb = 1.95, 6.0, 6.1
    m.box(WEST, ya, 0, x1, yb, TILED, "tile.wall", "bottom west top", solid=True)
    m.box(0.08, ya + 0.012, TILED, x1 - 0.012, yb - 0.012, CEILING, "plaster", "bottom west top")
    m.box(WEST, ya - 0.004, TILED, x1 + 0.004, yb + 0.004, TILED + 0.02, "alu", "west")
    m.solid(WEST, ya, TILED, x1, yb, CEILING)
    for x in (2.45, 3.15, 3.85):
        basin(m, x)
    m.solid(2.18, DEPTH - 0.55, 0, 4.12, y0, 0.84)
    # paper towels, soap
    m.slab(1.02, yb, 1.15, 1.30, yb + 0.1, 1.55, "steel.white", 0.015)
    for x in (2.80, 3.50):
        m.slab(x - 0.04, y0 - 0.1, 1.0, x + 0.04, y0 - 0.012, 1.16, "ceramic", 0.012)
        m.rod((x, y0 - 0.07, 0.97), "z", 0.03, 0.008, "black", 6)
    # how to wash one's hands, who cleans, a bin
    m.print("health", (EAST - 0.003, 6.75, 1.28), 0.32, "west")
    m.print("cleaning", (EAST - 0.003, 6.25, 1.3), 0.36, "west")
    m.slab(EAST - 0.32, 5.75, 0, EAST - 0.03, 6.1, 0.6, "bin.blue", 0.04)
    m.slab(EAST - 0.335, 5.735, 0.6, EAST - 0.015, 6.115, 0.66, "steel.white", 0.04)
    m.solid(EAST - 0.33, 5.73, 0, EAST, 6.12, 0.66)
    # for the mops, behind the screen
    m.box(0.1, 5.48, 0.05, 0.62, 5.97, 1.8, "steel.white", "bottom", solid=True)
    m.box(0.62, 5.72, 0.1, 0.6225, 5.726, 1.75, "black", "west")
    m.box(0.62, 5.66, 0.92, 0.638, 5.68, 1.05, "steel", "west")
    # a drain, a fan
    m.rod((2.2, 4.4, 0.0), "z", 0.008, 0.07, "steel", 12)
    m.slab(2.05, 3.3, CEILING - 0.03, 2.45, 3.7, CEILING, "steel.white", 0.02)
    m.box(2.11, 3.36, CEILING - 0.032, 2.39, 3.64, CEILING - 0.03, "cloth.grey", "top north south east west")
    return m


def toilet(m, back, y, way):
    """Its lid is up. `way`: -1 if whoever sits on it looks west, 1 if east."""
    at = lambda d: back + way * d
    ring = lambda d, rx, ry, z: (at(d), y, rx, ry, z)
    outside = [ring(0.35, 0.27, 0.135, 0.0), ring(0.35, 0.265, 0.13, 0.12), ring(0.39, 0.25, 0.155, 0.27), ring(0.43, 0.245, 0.185, 0.37), ring(0.43, 0.245, 0.185, 0.395)]
    inside = [ring(0.44, 0.18, 0.125, 0.395), ring(0.44, 0.15, 0.10, 0.30), ring(0.42, 0.06, 0.05, 0.24)]
    loft(m, outside + inside, "ceramic", 22, 2.2, "water", within=("ceramic.in", "ceramic.deep"))
    loft(m, [ring(0.43, 0.25, 0.19, 0.398), ring(0.43, 0.25, 0.19, 0.418), ring(0.44, 0.17, 0.115, 0.418), ring(0.44, 0.17, 0.115, 0.398)], "seat", 22, 2.2)
    for side in (-0.08, 0.08):
        m.rod((min(at(0.19), at(0.25)), y + side, 0.41), "x", 0.06, 0.013, "seat", 6)
    n = 22
    lid = [(y + 0.185 * math.cos(2 * math.pi * i / n), 0.63 + 0.215 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    m.prism(lid, *sorted((at(0.215), at(0.235))), "seat")
    lo, hi = sorted((at(0), at(0.19)))
    m.slab(lo, y - 0.2, 0.40, hi, y + 0.2, 0.80, "ceramic", 0.03)
    m.slab(lo, y - 0.21, 0.80, hi, y + 0.21, 0.835, "ceramic", 0.03)
    m.box(at(0.1) - 0.05, y - 0.05, 0.835, at(0.1) + 0.05, y + 0.05, 0.842, "steel", "bottom")
    m.rod((at(0.05), y - 0.26, 0.0), "z", 0.62, 0.01, "alu", 6, caps=False)
    m.solid(*sorted((at(0), at(0.66)))[:1], y - 0.2, 0, sorted((at(0), at(0.66)))[1], y + 0.2, 0.5)


def squat(m, back, y):
    """The older kind, set into the floor, its hood at the wall."""
    x = back - 0.62
    loft(m, [(x, y, 0.36, 0.155, 0.0), (x, y, 0.36, 0.155, 0.03), (x, y, 0.35, 0.145, 0.04), (x, y, 0.30, 0.095, 0.04), (x, y, 0.27, 0.07, 0.008)], "ceramic", 16, 3.0, "stone", ("ceramic.deep",))
    n = 8
    # A quarter of a ball, open towards whoever squats.
    at = lambda i, k: (x + 0.18 + 0.17 * math.cos(math.pi * (k / 4 - 0.0) / 2) * math.sin(math.pi * i / n), y - 0.14 * math.cos(math.pi * i / n) * math.cos(math.pi * k / 8), 0.035 + 0.19 * math.sin(math.pi * k / 8))
    for k in range(4):
        for i in range(n):
            quad = [at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)]
            if k == 3:
                quad = quad[:3]
            m._face("ceramic", quad, [(p[1], p[2]) for p in quad])
            m._face("ceramic", quad[::-1], [(p[1], p[2]) for p in quad[::-1]])
    m.rod((back - 0.06, y, 0.1), "z", 0.75, 0.014, "alu", 8, caps=False)
    m.rod((back - 0.13, y, 0.85), "x", 0.12, 0.014, "alu", 8)


def cubicles(m, front, back, count, panel, first_squat=False):
    """In a row from the south wall on, between the line of their doors and the wall behind."""
    way = -1 if back > front else 1
    lo, hi = sorted((front, back))
    t = 0.015
    for k in range(count + 1):
        y = 0.06 + PITCH * k
        if k:
            m.box(lo, y - t, 0.09, hi, y + t, 2.0, panel, "west" if way > 0 else "east", solid=True)
        m.box(front - 0.03, y - 0.03, 0, front + 0.03, y + 0.03, 0.09, "steel", "bottom")
    for k in range(count):
        y = 0.06 + PITCH * k
        for a, b in ((y if k else 0.012, y + HINGE - 0.003), (y + HINGE + LEAF + 0.003, y + PITCH)):
            m.box(front - t, a, 0.09, front + t, b, 2.0, panel, "")
            m.solid(front - t, a, 0, front + t, b, 2.0)
        middle = y + PITCH / 2
        if first_squat and k == 0:
            squat(m, back, middle)
        else:
            toilet(m, back, middle, way)
        # a roll of paper, a bin
        x = back + way * 0.72
        m.box(x - 0.07, y + PITCH - 0.1, 0.72, x + 0.07, y + PITCH - t, 0.76, "steel", "north")
        m.rod((x - 0.055, y + PITCH - 0.075, 0.68), "x", 0.11, 0.05, "paper", 10)
        if k != 0 or not first_squat:
            m.slab(back + way * 0.03 - 0.0 if way > 0 else back - 0.2, y + 0.04, 0, back + 0.2 if way > 0 else back - 0.03, y + 0.2, 0.26, panel, 0.03)
    m.box(front - 0.02, 0.012, 2.0, front + 0.02, 0.06 + PITCH * count + t, 2.035, "alu", "bottom")


def urinal(m, y):
    """It stands on the floor at the west wall and is hollow in front."""
    arc = [(0.31 - 0.22 * math.cos(math.radians(t)), 0.135 * math.sin(math.radians(t))) for t in range(-90, 91, 15)]
    line = [(0, -0.19), (0.27, -0.19), (0.31, -0.175), *arc, (0.31, 0.175), (0.27, 0.19), (0, 0.19)]
    line = [(WEST + a, y + b) for a, b in line]
    z0, z1 = 0.0, 0.98
    out = lambda a: (WEST + 0.31 - a[0], y - a[1], 0.0)
    hollow = range(3, 3 + len(arc) - 1)
    for i in range(len(line) - 1):
        a, b = line[i], line[i + 1]
        normals = [out(a), out(b), out(b), out(a)] if i in hollow else None
        m._face("ceramic.in" if i in hollow[1:-1] else "ceramic", [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(a[1], z0), (b[1], z0), (b[1], z1), (a[1], z1)], normals)
    m._face("ceramic", [(*p, z1) for p in line], line)
    # the bowl, with a lip that comes forward
    x = WEST + 0.215
    outside = [(x, y, 0.20, 0.17, 0.0), (x, y, 0.205, 0.18, 0.1), (x, y, 0.215, 0.193, 0.24), (x, y, 0.21, 0.19, 0.27)]
    inside = [(x, y, 0.175, 0.15, 0.27), (x, y, 0.16, 0.135, 0.2), (x, y, 0.1, 0.09, 0.15)]
    loft(m, outside + inside, "ceramic", 20, 3.2, "ceramic.deep", within=("ceramic.in", "ceramic.deep"))
    m.ball((x, y, 0.148), 0.045, "steel", 10, 4, 0.5)
    # Its top is dull: the evening sun reached it through the wall and glared before
    # the engine was mended (E-24).
    m.slab(WEST, y - 0.19, z1, WEST + 0.2, y + 0.19, z1 + 0.05, "paper", 0.03, edge="ceramic")
    m.rod((WEST + 0.05, y, z1 + 0.05), "z", 0.16, 0.012, "alu", 6)
    m.box(WEST, y - 0.05, z1 + 0.2, WEST + 0.03, y + 0.05, z1 + 0.32, "steel", "west")
    m.box(WEST + 0.03, y - 0.015, z1 + 0.25, WEST + 0.032, y + 0.015, z1 + 0.28, "black", "west")
    m.solid(WEST, y - 0.19, 0, WEST + 0.35, y + 0.19, 1.0)


def figure(m, x, z, key, skirt):
    """Who may go in, on the wall beside the way in from the corridor."""
    y = DEPTH + 0.08
    m.box(x - 0.19, y, z - 0.19, x + 0.19, y + 0.012, z + 0.23, "ceramic", "south")
    wall = ("north", y + 0.0135)
    head = [(x + 0.036 * math.cos(math.pi * i / 6), z + 0.145 + 0.036 * math.sin(math.pi * i / 6)) for i in range(12)]
    upright(m, key, head, wall)
    if skirt:
        upright(m, key, [(x - 0.105, z - 0.055), (x + 0.105, z - 0.055), (x + 0.03, z + 0.095), (x - 0.03, z + 0.095)], wall)
    else:
        upright(m, key, [(x - 0.03, z - 0.055), (x + 0.03, z - 0.055), (x + 0.085, z + 0.095), (x - 0.085, z + 0.095)], wall)
    for side in (-0.026, 0.026):
        upright(m, key, [(x + side - 0.018, z - 0.15), (x + side + 0.018, z - 0.15), (x + side + 0.018, z - 0.055), (x + side - 0.018, z - 0.055)], wall)


@module("wc.men")
def wc_men():
    m = Module("wc.men")
    cubicles(m, FRONT, EAST, 4, "panel.men", True)
    for k in range(5):
        urinal(m, 0.62 + 0.8 * k)
    for k in range(4):
        y = 1.02 + 0.8 * k
        m.slab(WEST + 0.02, y - 0.015, 0.55, WEST + 0.44, y + 0.015, 1.35, "panel.men", 0.01)
        for z in (0.7, 1.16):
            m.box(WEST, y - 0.035, z, WEST + 0.07, y + 0.035, z + 0.04, "alu", "west")
    figure(m, 1.75, 1.6, "sign.men", False)
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.003, strength=0.75)
    return m


@module("wc.women")
def wc_women():
    m = Module("wc.women")
    cubicles(m, FRONT, EAST, 5, "panel.women", True)
    cubicles(m, WEST + 1.35, WEST, 4, "panel.women")
    figure(m, 1.75, 1.6, "sign.women", True)
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.003, strength=0.75)
    return m


def leaf(name, panel):
    """The door of a cubicle; its origin is on the hinge, and it runs along x."""
    m = Module(name)
    m.box(0, -0.015, 0.09, LEAF, 0.015, 1.99, panel)
    for y in (-0.03, 0.015):
        back = "north" if y < 0 else "south"
        m.box(LEAF - 0.085, y + 0.007 if y < 0 else y, 0.94, LEAF - 0.025, y + 0.015 if y < 0 else y + 0.008, 1.16, "alu", back)
        m.box(LEAF - 0.066, y, 0.97, LEAF - 0.044, y + 0.015, 1.06, "steel", back)
        m.box(LEAF - 0.07, y + 0.004 if y < 0 else y, 1.105, LEAF - 0.04, y + 0.015 if y < 0 else y + 0.011, 1.13, "bin.blue", back)
    for z in (0.3, 1.75):
        m.rod((0.006, 0.0, z), "z", 0.08, 0.022, "steel", 6)
    return m


module("wc.door.men")(lambda: leaf("wc.door.men", "panel.men"))
module("wc.door.women")(lambda: leaf("wc.door.women", "panel.women"))
