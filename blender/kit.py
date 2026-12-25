"""Builds the school kit: `blender -b --factory-startup -P kit.py -- OUT_DIR [NAME... | @FILE]`;
the file has a name on every line.

Writes OUT_DIR/mesh/*.glb and OUT_DIR/modules.json. With names, only those modules are rebuilt
and the rest of modules.json is kept. To replace a part of the school, change its function here
or drop another GLB with the same name into the output. Sizes: docs/RESEARCH.md."""
import glob
import json
import math
import os
import random
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surfaces  # noqa: E402
from shapes import Module  # noqa: E402

BAY = 4.5
STOREY = 3.6
DEPTH = 7.5  # classroom side
BACK = 10.0  # inner face of the corridor's outer wall
WALL = 0.15
CEILING = 3.0
CORRIDOR_CEILING = 2.7
OPENING = 2.05  # height of door openings
INTO_FACADE = -0.1  # cross walls end inside the facade, or the sun shines through the corner

MODULES = {}


def module(name):
    def register(build):
        MODULES[name] = build
        return build

    return register


def window(m, x0, x1, z0, z1, y, panes, transom=None, glass="glass", frame="alu", depth=0.07):
    """Sliding sashes: an outer frame, a stile between panes, one pane of glass."""
    t = 0.045
    a, b = y - depth / 2, y + depth / 2
    m.box(x0, a, z0, x1, b, z0 + t, frame)
    m.box(x0, a, z1 - t, x1, b, z1, frame)
    m.box(x0, a, z0 + t, x0 + t, b, z1 - t, frame, "top bottom", turn=True)
    m.box(x1 - t, a, z0 + t, x1, b, z1 - t, frame, "top bottom", turn=True)
    if transom:
        m.box(x0 + t, a, transom - t / 2, x1 - t, b, transom + t / 2, frame, "east west")
    for i in range(1, panes):
        x = x0 + (x1 - x0) * i / panes
        m.box(x - t / 2, a + 0.01, z0 + t, x + t / 2, b - 0.01, z1 - t, frame, "top bottom", turn=True)
    m._face(glass, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    m._face(glass, [(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def outer_wall(m, x0, x1, z0, z1, outside, inside, inner="plaster", skip=""):
    """Painted concrete outside and plaster inside. `outside`/`inside` are the y of the faces."""
    skin = 0.02 if inside > outside else -0.02
    lo, hi = sorted((outside, inside - skin))
    m.box(x0, lo, z0, x1, hi, z1, "concrete", skip)
    lo, hi = sorted((inside - skin, inside))
    m.box(x0, lo, z0, x1, hi, z1, inner, skip)
    lo, hi = sorted((outside, inside))
    m.solid(x0, lo, z0, x1, hi, z1)


# --- facades ------------------------------------------------------------------------------------


def south_column(m):
    for x in (0.0, BAY - 0.22):
        m.box(x, -0.42, 0, x + 0.22, -WALL, STOREY, "concrete", "north")


@module("facade.window")
def facade_window():
    m = Module("facade.window")
    south_column(m)
    outer_wall(m, 0, BAY, 0, 0.85, -WALL, 0, "wainscot", "bottom")
    outer_wall(m, 0, BAY, 2.6, STOREY, -WALL, 0, skip="top")
    for x0, x1 in ((0, 0.12), (BAY - 0.12, BAY)):
        outer_wall(m, x0, x1, 0.85, 2.6, -WALL, 0, skip="top bottom")
    window(m, 0.12, BAY - 0.12, 0.85, 2.6, -0.09, 4, 2.12)
    m.solid(0.12, -0.12, 0.85, BAY - 0.12, -0.06, 2.6)
    m.box(0.12, -0.06, 0.82, BAY - 0.12, 0.06, 0.86, "wood")
    m.box(0, -0.62, 2.72, BAY, -WALL, 2.82, "concrete", "north")
    m.rod((0.32, -0.21, 0), "z", STOREY, 0.045, "steel.white", caps=False)
    for z in (1.15, 1.35):
        m.rod((0.22, -0.2, z), "x", BAY - 0.44, 0.014, "alu", 6, caps=False)
    return m


@module("facade.stair")
def facade_stair():
    """The window sits above the half landing (1.8 m)."""
    m = Module("facade.stair")
    south_column(m)
    outer_wall(m, 0, BAY, 0, 2.35, -WALL, 0, skip="bottom")
    for x0, x1 in ((0, 0.75), (BAY - 0.75, BAY)):
        outer_wall(m, x0, x1, 2.35, 3.35, -WALL, 0, skip="top bottom")
    outer_wall(m, 0, BAY, 3.35, STOREY, -WALL, 0, skip="top")
    window(m, 0.75, BAY - 0.75, 2.35, 3.35, -0.09, 3)
    m.solid(0.75, -0.12, 2.35, BAY - 0.75, -0.06, 3.35)
    m.box(0, -0.62, 3.42, BAY, -WALL, 3.52, "concrete", "north")
    return m


@module("base.bay")
def base_bay():
    """The footing below a bay of the ground floor, down into the ground."""
    m = Module("base.bay")
    for a, b in ((-WALL - 0.03, 0), (BACK, BACK + WALL + 0.03)):
        m.box(0, a, -0.5, BAY, b, -0.001, "cement", "bottom east west", solid=True)
    for x in (0.0, BAY - 0.22):
        m.box(x, -0.44, -0.5, x + 0.22, -WALL, -0.001, "cement", "bottom north")
    return m


def base_end(name, side):
    m = Module(name)
    lo, hi = sorted((0, side * (WALL + 0.03)))
    m.box(lo, -WALL - 0.03, -0.5, hi, BACK + WALL + 0.03, -0.001, "cement", "bottom", solid=True)
    return m


MODULES["base.west"] = lambda: base_end("base.west", -1)
MODULES["base.east"] = lambda: base_end("base.east", 1)


def corridor_shell(m):
    m.box(0, DEPTH + 0.08, -0.2, BAY, BACK, 0, "floor.vinyl", "south north", solid=True)
    m.box(0, DEPTH + 0.08, CORRIDOR_CEILING, BAY, BACK, CORRIDOR_CEILING + 0.05, "ceiling.board", "top")
    m.box(0, BACK - 0.012, 0, BAY, BACK, 0.09, "rubber", "north bottom")
    for y in (DEPTH + 0.28, BACK - 0.22):
        m.box(0, y, 0, BAY, y + 0.04, 0.002, "wainscot", "bottom")


@module("corridor.window")
def corridor_window():
    m = Module("corridor.window")
    corridor_shell(m)
    out, inn = BACK + WALL, BACK
    outer_wall(m, 0, BAY, 0, 1.0, out, inn, "wainscot", "bottom")
    outer_wall(m, 0, BAY, 2.35, STOREY, out, inn, skip="top")
    for x0, x1 in ((0, 0.3), (BAY - 0.3, BAY)):
        outer_wall(m, x0, x1, 1.0, 2.35, out, inn, skip="top bottom")
    window(m, 0.3, BAY - 0.3, 1.0, 2.35, BACK + 0.09, 4)
    m.solid(0.3, BACK + 0.06, 1.0, BAY - 0.3, BACK + 0.12, 2.35)
    m.box(0.3, BACK - 0.05, 0.97, BAY - 0.3, BACK + 0.06, 1.01, "wood")
    return m


@module("corridor.exit")
def corridor_exit():
    """The way out to the back yard: a pair of glazed doors under a canopy."""
    m = Module("corridor.exit")
    corridor_shell(m)
    out, inn = BACK + WALL, BACK
    x0, x1 = 1.3, 3.2
    outer_wall(m, 0, x0, 0, STOREY, out, inn, skip="top bottom")
    outer_wall(m, x1, BAY, 0, STOREY, out, inn, skip="top bottom")
    outer_wall(m, x0, x1, 2.6, STOREY, out, inn, skip="top")
    window(m, x0, x1, 2.12, 2.6, BACK + 0.07, 2)
    m.solid(x0, BACK + 0.04, 2.12, x1, BACK + 0.1, 2.6)
    for x in (x0, x1 - 0.05):
        m.box(x, BACK + 0.02, 0.008, x + 0.05, BACK + 0.12, 2.12, "alu", "top bottom")
    m.box(x0, BACK, -0.2, x1, out, 0.008, "terrazzo", "south north", solid=True)
    m.box(x0 - 0.5, out, -0.2, x1 + 0.5, out + 1.5, 0, "cement", "south", solid=True)
    m.ramp(x0 - 0.5, x1 + 0.5, (out + 2.1, -0.16), (out + 1.5, 0.0))
    m.box(x0 - 0.4, out, 2.72, x1 + 0.4, out + 1.7, 2.86, "concrete", "south")
    m.box(x0 + 0.1, BACK - 1.0, 0.002, x1 - 0.1, BACK - 0.1, 0.012, "rubber", "bottom")
    return m


def end_wall(name, east):
    """Closes one end of a storey. The origin is the end's inner face."""
    m = Module(name)
    y0, y1 = -WALL, BACK + WALL
    a, b = DEPTH + 0.55, BACK - 0.45
    side = 1 if east else -1

    def box(d0, ya, z0, d1, yb, z1, key, skip="", solid=False):
        """`d` is the distance outwards from the inner face."""
        lo, hi = sorted((side * d0, side * d1))
        m.box(lo, ya, z0, hi, yb, z1, key, skip, solid)

    box(0, y0, 0, WALL, a, STOREY, "concrete", "top bottom", True)
    box(0, b, 0, WALL, y1, STOREY, "concrete", "top bottom", True)
    box(0, a, 0, WALL, b, 1.0, "concrete", "north south bottom", True)
    box(0, a, 2.35, WALL, b, STOREY, "concrete", "north south top", True)
    x, t, mid = side * 0.08, 0.045, (a + b) / 2
    m.solid(x - 0.03, a, 1.0, x + 0.03, b, 2.35)
    for p in (
        (a, 1.0, b, 1.0 + t),
        (a, 2.35 - t, b, 2.35),
        (a, 1 + t, a + t, 2.35 - t),
        (b - t, 1 + t, b, 2.35 - t),
        (mid - t / 2, 1 + t, mid + t / 2, 2.35 - t),
    ):
        m.box(x - 0.035, p[0], p[1], x + 0.035, p[2], p[3], "alu")
    quad = [(x, a, 1.0), (x, b, 1.0), (x, b, 2.35), (x, a, 2.35)]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    m._face("glass", quad, uv)
    m._face("glass", quad[::-1], uv)
    for ya, z0, yb, z1 in (
        (DEPTH + 0.08, 0, a, CORRIDOR_CEILING),
        (b, 0, BACK, CORRIDOR_CEILING),
        (a, 0, b, 1.0),
        (a, 2.35, b, CORRIDOR_CEILING),
    ):
        box(-0.012, ya, z0, 0, yb, z1, "plaster", "east" if east else "west")
    return m


MODULES["end.west"] = lambda: end_wall("end.west", False)
MODULES["end.east"] = lambda: end_wall("end.east", True)


def roof_end(name, side):
    m = Module(name)
    lo, hi = sorted((side * WALL, -side * 0.03))
    y0, y1 = -WALL - 0.1, BACK + WALL + 0.1
    m.box(lo, y0, -0.19, hi, y1, 0.55, "concrete", solid=True)
    m.box(lo - 0.02, y0 - 0.02, 0.55, hi + 0.02, y1 + 0.02, 0.605, "alu")
    return m


MODULES["roof.west"] = lambda: roof_end("roof.west", -1)
MODULES["roof.east"] = lambda: roof_end("roof.east", 1)


def parapet(m, y, a, b):
    """The edge of a roof bay with its railing; `a` and `b` are the y of its faces."""
    m.box(0, a, -0.12, BAY, b, 0.55, "concrete", "east west", solid=True)
    m.box(0, a - 0.03, 0.55, BAY, b + 0.03, 0.6, "alu", "east west bottom")
    for x in (0.4, BAY - 0.4):
        m.box(x - 0.02, y - 0.02, 0.6, x + 0.02, y + 0.02, 1.3, "alu", "bottom")
    for z in (0.85, 1.28):
        m.rod((0, y, z), "x", BAY, 0.02, "alu", 6, caps=False)


@module("roof.bay")
def roof_bay():
    m = Module("roof.bay")
    y0, y1 = -WALL, BACK + WALL
    m.box(0, y0 + 0.02, -0.2, BAY, y1 - 0.02, 0.06, "cement", "east west bottom", solid=True)
    parapet(m, y0, y0 - 0.1, y0 + 0.08)
    parapet(m, y1, y1 - 0.08, y1 + 0.1)
    return m


@module("roof.house")
def roof_house():
    """Around the stairs where they come out on the roof: the outside of the last storey of stairs,
    a wall with a door towards the roof, and the roof beside it. The door is on the line of the
    upper flight."""
    m = Module("roof.house")
    y0, inn, out, top = -WALL, DEPTH, DEPTH + WALL, STOREY
    for x0, x1, inner in ((-0.12, 0, "east"), (BAY, BAY + 0.12, "west")):
        m.box(x0, y0, -0.1, x1, out, top, "concrete", "top bottom " + inner, solid=True)
    a, b, head = 2.88, 3.88, 2.2
    outer_wall(m, 0, a, 0, top, out, inn, skip="top bottom")
    outer_wall(m, b, BAY, 0, top, out, inn, skip="top bottom")
    outer_wall(m, a, b, head, top, out, inn, skip="top")
    for x in (a, b - 0.05):
        m.box(x, inn + 0.02, 0.08, x + 0.05, inn + 0.12, head, "alu", "top bottom")
    m.box(a + 0.05, inn + 0.02, head - 0.02, b - 0.05, inn + 0.12, head, "alu", "top east west")
    m.box(a, inn, 0, b, out + 0.02, 0.08, "terrazzo", "bottom", solid=True)
    m.box(-0.2, y0 - 0.32, top, BAY + 0.2, out + 0.6, top + 0.16, "concrete", solid=True)
    m.box(0, DEPTH + 0.08, -0.2, BAY, out, 0, "cement", "south north east west top bottom", solid=True)
    m.box(0, out, -0.2, BAY, BACK + WALL - 0.02, 0.06, "cement", "east west bottom south", solid=True)
    y1 = BACK + WALL
    parapet(m, y1, y1 - 0.08, y1 + 0.1)
    return m


# --- classroom ----------------------------------------------------------------------------------

ROOM = 2 * BAY
DOORS = ((0.42, 2.22), (ROOM - 2.22, ROOM - 0.42))


@module("classroom.shell")
def classroom_shell():
    m = Module("classroom.shell")
    y0, y1 = DEPTH - 0.08, DEPTH + 0.08
    m.box(0, 0, -0.2, ROOM, y1, 0, "floor.wood", "south north east west", solid=True)
    m.box(0, 0, CEILING, ROOM, y0, CEILING + 0.05, "ceiling.board", "top east west")
    for x0, x1 in ((0, 0.08), (ROOM - 0.08, ROOM)):
        m.box(x0, INTO_FACADE, 0, x1, y0, STOREY, "plaster", "top bottom", solid=True)
    (a0, a1), (b0, b1) = DOORS
    top = 2.86
    for x0, x1 in ((0, a0), (a1, a1 + 0.2), (b0 - 0.2, b0), (b1, ROOM)):
        m.box(x0, y0, 0, x1, y1, top, "plaster", "bottom", solid=True)
    m.box(0, y0, top, ROOM, y1, STOREY, "plaster", "top", solid=True)
    m.box(a1 + 0.2, y0, 0, b0 - 0.2, y1, 0.95, "wainscot", "bottom", solid=True)
    window(m, a1 + 0.2, b0 - 0.2, 0.95, OPENING, DEPTH, 4, glass="glass.frost", frame="wood", depth=0.12)
    window(m, a1 + 0.2, b0 - 0.2, OPENING + 0.06, top, DEPTH, 4, frame="wood", depth=0.12)
    m.box(a1 + 0.2, y0, OPENING, b0 - 0.2, y1, OPENING + 0.06, "wood")
    m.solid(a1 + 0.2, DEPTH - 0.05, 0.95, b0 - 0.2, DEPTH + 0.05, top)
    for x0, x1 in DOORS:
        m.box(x0, y0 - 0.01, OPENING, x1, y1 + 0.01, OPENING + 0.06, "wood")
        window(m, x0, x1, OPENING + 0.06, top, DEPTH, 2, frame="wood", depth=0.12)
        m.solid(x0, DEPTH - 0.05, OPENING, x1, DEPTH + 0.05, top)
        # The jambs stand a little proud of the plaster beside them on every side.
        for x in (x0 - 0.04, x1 - 0.012):
            m.box(x, y0 - 0.01, 0, x + 0.052, y1 + 0.01, OPENING, "wood", "bottom", turn=True)
        m.box(x0, DEPTH - 0.05, 0, x1, DEPTH + 0.05, 0.006, "alu", "bottom")
    # skirting
    m.box(0.08, 0.0, 0, ROOM - 0.08, 0.015, 0.1, "wood.dark", "bottom south")
    for x0, x1 in ((0.08, 0.095), (ROOM - 0.095, ROOM - 0.08)):
        m.box(x0, 0.015, 0, x1, y0, 0.1, "wood.dark", "bottom")
    return m


def curtains(m):
    """Gathered beside the columns, on a rail."""
    m.box(0.1, 0.05, 2.66, ROOM - 0.1, 0.09, 2.7, "alu")
    for x0, x1 in ((0.12, 0.72), (BAY - 0.55, BAY + 0.55), (ROOM - 0.72, ROOM - 0.12)):
        k = max(6, int((x1 - x0) / 0.075))
        line = [(x0 + (x1 - x0) * i / k, 0.07 + (0.055 if i % 2 else -0.035)) for i in range(k + 1)]
        m.sheet(line, 0.72, 2.66, "curtain")


def blackboard(m, w):
    """On the west wall, whose face is at x = `w`, with a speaker and a clock above it."""
    y0, y1, z0, z1 = 1.75, 5.65, 0.92, 2.12
    m.box(w, y0, z0, w + 0.03, y1, z1, "chalkboard", "west")
    for a in ((y0 - 0.05, z0 - 0.05, y1 + 0.05, z0), (y0 - 0.05, z1, y1 + 0.05, z1 + 0.05)):
        m.box(w, a[0], a[1], w + 0.05, a[2], a[3], "wood", "west")
    for y in (y0 - 0.05, (y0 + y1) / 2 - 0.02, y1):
        m.box(w, y, z0, w + 0.045, y + (0.05 if y != (y0 + y1) / 2 - 0.02 else 0.03), z1, "wood", "west", turn=True)
    m.box(w, y0, z0 - 0.09, w + 0.12, y1, z0 - 0.06, "alu")
    for i, y in enumerate((2.3, 2.42, 5.1)):
        m.box(w + 0.05, y, z0 - 0.06, w + 0.065, y + 0.08, z0 - 0.045, "red" if i == 1 else "paper")
    m.box(w + 0.03, 4.4, z0 - 0.06, w + 0.1, 4.58, z0 - 0.02, "felt")
    # speaker and clock
    m.box(w, 3.3, 2.38, w + 0.16, 3.75, 2.68, "wood.dark")
    m.box(w + 0.16, 3.34, 2.42, w + 0.165, 3.71, 2.64, "black")
    m.rod((w, 4.35, 2.52), "x", 0.05, 0.17, "steel.white", 20)
    m.rod((w + 0.05, 4.35, 2.52), "x", 0.002, 0.15, "paper", 20)
    m.box(w + 0.052, 4.343, 2.52, w + 0.056, 4.357, 2.64, "black")
    m.box(w + 0.052, 4.27, 2.513, w + 0.056, 4.35, 2.527, "black")


@module("classroom.fit")
def classroom_fit():
    """What is fixed to the room: blackboard, platform, lockers, boards, clock, curtains."""
    m = Module("classroom.fit")
    w = 0.08
    m.box(w, 1.5, 0, 1.25, 5.9, 0.16, "floor.wood", "bottom west", solid=True)
    m.box(1.23, 1.495, 0.02, 1.262, 5.905, 0.165, "wood.dark", "bottom")
    blackboard(m, w)
    m.box(w, 2.1, 2.34, w + 0.03, 3.05, 2.7, "wood")
    m.box(w + 0.03, 2.14, 2.38, w + 0.032, 3.01, 2.66, "paper")
    m.text("自主  創造", w + 0.034, 2.575, 2.52, 0.17, "black", "east")
    # teacher's desk
    m.box(1.45, 3.2, 0, 1.95, 4.1, 0.9, "wood", "bottom", solid=True)
    m.box(1.4, 3.15, 0.9, 2.0, 4.15, 0.93, "wood.dark")
    # lockers along the back wall
    x0, x1, y0, y1, n = ROOM - 0.5, ROOM - 0.08, 0.35, 5.95, 14
    m.solid(x0, y0, 0, x1, y1, 1.02)
    m.box(x1 - 0.01, y0, 0, x1, y1, 1.0, "wood", "east")
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        m.box(x0, max(y0, y - 0.01), 0.06, x1 - 0.01, min(y1, y + 0.01), 0.98, "wood", "top bottom east")
    for z in (0.04, 0.35, 0.665):
        m.box(x0, y0, z, x1 - 0.01, y1, z + 0.02, "wood", "east")
    m.box(x0 - 0.02, y0 - 0.02, 0.98, x1, y1 + 0.02, 1.01, "wood.dark")
    bags = random.Random(3)
    for i in range(n):
        for row in range(3):
            if bags.random() < 0.3:
                y = y0 + (y1 - y0) * (i + 0.5) / n
                h = 0.12 + 0.1 * bags.random()
                z = (0.06, 0.37, 0.685)[row]
                m.box(x0 + 0.06, y - 0.15, z, x1 - 0.05, y + 0.14, z + h, bags.choice(("black", "wainscot", "red", "felt")), "bottom")
    # notice board with paper
    m.box(ROOM - 0.1, 0.6, 1.2, ROOM - 0.08, 5.9, 2.35, "felt", "east")
    m.box(ROOM - 0.115, 0.55, 2.35, ROOM - 0.08, 5.95, 2.4, "wood")
    m.box(ROOM - 0.115, 0.55, 1.15, ROOM - 0.08, 5.95, 1.2, "wood")
    for i in range(16):
        y, z = 0.8 + 0.31 * i, 1.33 + 0.45 * (i % 2) + bags.uniform(-0.02, 0.02)
        m.box(ROOM - 0.104, y, z, ROOM - 0.1, y + 0.21, z + 0.297, "paper", "east")
    curtains(m)
    return m


@module("classroom.desks")
def classroom_desks():
    """Six rows of six, facing the blackboard with the windows on the left. The aisles between the
    columns are for walking: people brush past a desk, so its collider is narrower than its top."""
    m = Module("classroom.desks")
    jitter = random.Random(7)
    for row in range(6):
        for col in range(6):
            x, y = 2.5 + row * 0.92, 0.5 + col * 1.13
            yaw = (jitter.gauss(0, 1.3), x + 0.22, y + 0.32)
            m.box(x, y, 0.68, x + 0.45, y + 0.65, 0.705, "desk", yaw=yaw)
            m.box(x + 0.03, y + 0.05, 0.54, x + 0.42, y + 0.6, 0.555, "steel", yaw=yaw)
            for dy in (0.04, 0.585):
                for dx in (0.03, 0.395):
                    m.box(x + dx, y + dy, 0.02, x + dx + 0.025, y + dy + 0.025, 0.68, "steel", "top bottom", yaw=yaw)
                m.box(x, y + dy, 0, x + 0.45, y + dy + 0.025, 0.022, "steel", "bottom", yaw=yaw)
            m.solid(x, y + 0.06, 0, x + 0.45, y + 0.59, 0.7)
            pull = jitter.uniform(0.0, 0.06)
            m.solid(x + 0.45, y + 0.135, 0, x + 0.63 + pull, y + 0.515, 0.76)
            x, y, yaw = x + 0.25 + pull, y + 0.135, (jitter.gauss(0, 2.5), x + 0.55, y + 0.32)
            m.box(x, y, 0.41, x + 0.38, y + 0.38, 0.428, "desk", yaw=yaw)
            m.box(x + 0.36, y + 0.01, 0.6, x + 0.375, y + 0.37, 0.78, "desk", yaw=yaw)
            for dy in (0.015, 0.345):
                m.box(x + 0.02, y + dy, 0.0, x + 0.04, y + dy + 0.02, 0.41, "steel", "top bottom", yaw=yaw)
                m.box(x + 0.34, y + dy, 0.0, x + 0.36, y + dy + 0.02, 0.76, "steel", "bottom", yaw=yaw)
    return m


# --- art room: the shell of a classroom with other furniture ----------------------------------


@module("art.fit")
def art_fit():
    """Blackboard, sinks along the back wall, shelves with plaster solids, pictures, easels."""
    m = Module("art.fit")
    w = 0.08
    blackboard(m, w)
    curtains(m)
    m.box(1.1, 0.9, 0, 1.75, 2.3, 0.86, "wood", "bottom", solid=True)
    m.box(1.05, 0.85, 0.86, 1.8, 2.35, 0.89, "wood.dark")
    # sinks: a metal trough on a cupboard, taps, a splashback
    x0, x1, y0, y1 = ROOM - 0.63, ROOM - 0.08, 0.6, 4.2
    m.solid(x0, y0, 0, x1, y1, 0.86)
    m.box(x0 + 0.05, y0 + 0.02, 0.08, x1, y1 - 0.02, 0.62, "paint.door", "top bottom east")
    m.box(x0 + 0.1, y0 + 0.05, 0, x1, y1 - 0.05, 0.08, "black", "top bottom east")
    for i in range(1, 6):
        y = y0 + (y1 - y0) * i / 6
        m.box(x0 + 0.046, y - 0.004, 0.1, x0 + 0.05, y + 0.004, 0.6, "black", "east top bottom")
        m.box(x0 + 0.03, y - 0.075, 0.5, x0 + 0.045, y - 0.06, 0.58, "steel")
    m.box(x0, y0, 0.62, x0 + 0.03, y1, 0.86, "alu", "")
    m.box(x1 - 0.06, y0, 0.62, x1, y1, 0.86, "alu", "east")
    for y in (y0, y1 - 0.03):
        m.box(x0 + 0.03, y, 0.62, x1 - 0.06, y + 0.03, 0.86, "alu", "east west")
    m.box(x0 + 0.03, y0 + 0.03, 0.62, x1 - 0.06, y1 - 0.03, 0.65, "alu", "bottom east west north south")
    m.box(x1 - 0.02, y0, 0.86, x1, y1, 1.35, "steel.white", "east bottom")
    for i in range(6):
        y = y0 + 0.3 + 0.6 * i
        m.rod((x1 - 0.18, y, 1.1), "x", 0.16, 0.012, "alu", 8)
        m.rod((x1 - 0.17, y, 1.0), "z", 0.1, 0.011, "alu", 8)
        m.box(x1 - 0.1, y - 0.03, 1.112, x1 - 0.085, y + 0.03, 1.124, "alu")
    # drying shelves with boards and paper
    y0, y1 = 4.5, 6.2
    m.solid(x0, y0, 0, x1, y1, 1.9)
    for y in (y0, (y0 + y1) / 2 - 0.015, y1 - 0.03):
        m.box(x0, y, 0, x1, y + 0.03, 1.9, "wood", "bottom east")
    for i in range(7):
        z = 0.08 + 0.3 * i
        m.box(x0 + 0.01, y0 + 0.03, z, x1, y1 - 0.03, z + 0.018, "wood", "east north south")
    pick = random.Random(11)
    for i in range(6):
        for y in (y0 + 0.08, (y0 + y1) / 2 + 0.06):
            for k in range(pick.randint(1, 3)):
                z = 0.099 + 0.3 * i + 0.012 * k
                yaw = (pick.uniform(-3, 3), x0 + 0.25, y + 0.3)
                key = pick.choice(("paper", "desk", "paper", "wainscot"))
                m.box(x0 + 0.04, y, z, x1 - 0.06, y + 0.6, z + 0.01, key, "bottom", yaw=yaw)
    # plaster solids on a low cupboard below the windows
    m.box(3.1, 0.12, 0, 5.9, 0.5, 0.72, "wood", "bottom south", solid=True)
    m.box(3.07, 0.1, 0.72, 5.93, 0.53, 0.745, "wood.dark", "south")
    for i in range(1, 4):
        x = 3.1 + 0.7 * i
        m.box(x - 0.004, 0.5, 0.04, x + 0.004, 0.503, 0.7, "black", "south top bottom")
    z = 0.745
    m.box(3.3, 0.2, z, 3.52, 0.42, z + 0.22, "plaster", "bottom", yaw=(24, 3.41, 0.31))
    m.rod((3.86, 0.31, z), "z", 0.3, 0.09, "plaster", 20)
    m.rod((4.25, 0.31, z), "z", 0.26, 0.12, "plaster", 6)
    m.cone((4.68, 0.31, z), 0.32, 0.12, "plaster", 20)
    m.cone((5.08, 0.31, z), 0.26, 0.14, "plaster", 4)
    m.ball((5.5, 0.31, z + 0.115), 0.115, "plaster")
    # studies on the wall above the sinks
    for i in range(5):
        x, y, z = ROOM - 0.08, 0.72 + 0.7 * i, 1.5
        m.box(x - 0.02, y, z, x, y + 0.55, z + 0.42, "wood", "east")
        m.box(x - 0.022, y + 0.025, z + 0.025, x - 0.02, y + 0.525, z + 0.395, "paper", "east")
        lo = y + 0.07 + 0.05 * (i % 3)
        m.box(x - 0.024, lo, z + 0.07, x - 0.022, y + 0.3, z + 0.2 + 0.03 * i, ("red", "felt", "chalkboard", "wood.dark", "wainscot")[i], "east")
        m.box(x - 0.026, y + 0.26, z + 0.12, x - 0.024, y + 0.45, z + 0.34 - 0.02 * i, ("wainscot", "desk", "red", "felt", "black")[i], "east")
    # easels
    for x, y, key in ((1.55, 3.0, "paper"), (1.5, 4.15, "desk")):
        easel(m, x, y, key)
    return m


def easel(m, x, y, key):
    """Stands on three legs, with a canvas that leans back towards the north."""
    lean = 0.24
    for dx in (-0.28, 0.25):
        m.prism([(y, 0), (y + 0.03, 0), (y + lean + 0.03, 1.5), (y + lean, 1.5)], x + dx, x + dx + 0.03, "wood")
    m.prism([(y + 0.62, 0), (y + 0.65, 0), (y + lean + 0.03, 1.42), (y + lean, 1.42)], x - 0.015, x + 0.015, "wood")
    z = 0.62
    at = y + lean * z / 1.5
    m.box(x - 0.36, at - 0.07, z - 0.03, x + 0.36, at + 0.01, z, "wood")
    top = y + lean * (z + 0.72) / 1.5
    m.prism([(at - 0.025, z), (at - 0.004, z), (top - 0.004, z + 0.72), (top - 0.025, z + 0.72)], x - 0.27, x + 0.27, key)
    m.solid(x - 0.3, y, 0, x + 0.3, y + 0.6, 1.4)


@module("art.tables")
def art_tables():
    """Six work tables with six stools each."""
    m = Module("art.tables")
    jitter = random.Random(5)
    for cx in (3.3, 6.2):
        for cy in (1.55, 3.6, 5.65):
            m.box(cx - 0.9, cy - 0.45, 0.68, cx + 0.9, cy + 0.45, 0.72, "desk")
            m.box(cx - 0.82, cy - 0.37, 0.6, cx + 0.82, cy + 0.37, 0.68, "steel", "top")
            for dx in (-0.82, 0.78):
                for dy in (-0.37, 0.33):
                    m.box(cx + dx, cy + dy, 0, cx + dx + 0.04, cy + dy + 0.04, 0.6, "steel", "top bottom")
            m.solid(cx - 0.9, cy - 0.45, 0, cx + 0.9, cy + 0.45, 0.72)
            for i in (-1, 0, 1):
                for side in (-1, 1):
                    x = cx + 0.56 * i + jitter.uniform(-0.03, 0.03)
                    y = cy + side * (0.5 + jitter.uniform(0, 0.06))
                    yaw = (jitter.gauss(0, 7), x, y)
                    m.box(x - 0.16, y - 0.14, 0.41, x + 0.16, y + 0.14, 0.44, "wood", yaw=yaw)
                    m.box(x - 0.13, y - 0.11, 0.14, x + 0.13, y + 0.11, 0.155, "wood", yaw=yaw)
                    for dx in (-0.14, 0.11):
                        for dy in (-0.12, 0.09):
                            m.box(x + dx, y + dy, 0, x + dx + 0.03, y + dy + 0.03, 0.41, "wood", "top bottom", yaw=yaw, turn=True)
                m.solid(cx + 0.56 * i - 0.17, cy - 0.66, 0, cx + 0.56 * i + 0.17, cy + 0.66, 0.44)
    return m


# --- lamps, doors, switches ---------------------------------------------------------------------


def battens(name, places, axis, z, lit):
    """Twin-tube fluorescent battens. The lit tubes are their own module, shown while on."""
    m = Module(name)
    for x, y in places:
        half = (0.62, 0.11) if axis == "x" else (0.11, 0.62)
        if not lit:
            m.box(x - half[0], y - half[1], z - 0.05, x + half[0], y + half[1], z, "steel.white", "top")
        for side in (-0.055, 0.055):
            # The glow covers the dark tube on every side.
            half = 0.593 if lit else 0.59
            start = (x - half, y + side, z - 0.075) if axis == "x" else (x + side, y - half, z - 0.075)
            m.rod(start, axis, 2 * half, 0.0195 if lit else 0.016, "tube.on" if lit else "tube.off", 8)
    return m


CLASSROOM_LAMPS = [(x, y) for x in (1.9, 4.5, 7.1) for y in (1.7, 4.0, 6.2)]
CORRIDOR_LAMPS = [(BAY / 2, (DEPTH + BACK) / 2)]
STAIR_LAMPS = [(BAY / 2, 6.3)]
for _name, _places, _axis, _z in (
    ("classroom.lamps", CLASSROOM_LAMPS, "x", CEILING),
    ("corridor.lamps", CORRIDOR_LAMPS, "x", CORRIDOR_CEILING),
    ("stair.lamps", STAIR_LAMPS, "x", CORRIDOR_CEILING),
):
    MODULES[_name] = lambda n=_name, p=_places, a=_axis, z=_z: battens(n, p, a, z, False)
    MODULES[_name + ".lit"] = lambda n=_name + ".lit", p=_places, a=_axis, z=_z: battens(n, p, a, z, True)


@module("door.slide")
def door_slide():
    """One leaf of a sliding classroom door, 0.93 m wide; its origin is its lower west corner."""
    m = Module("door.slide")
    w, h, t = 0.93, OPENING - 0.01, 0.034
    a, b = -t / 2, t / 2
    for x0, x1 in ((0, 0.1), (w - 0.1, w)):
        m.box(x0, a, 0.008, x1, b, h, "paint.door")
    for z0, z1 in ((0.008, 0.95), (1.72, h)):
        m.box(0.1, a, z0, w - 0.1, b, z1, "paint.door", "east west")
    m.box(0.1, a - 0.004, 0.10, w - 0.1, b + 0.004, 0.2, "steel", "east west")
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    quad = [(0.1, 0, 0.95), (w - 0.1, 0, 0.95), (w - 0.1, 0, 1.72), (0.1, 0, 1.72)]
    m._face("glass", quad, uv)
    m._face("glass", [quad[1], quad[0], quad[3], quad[2]], uv)
    for x in (0.035, w - 0.065):
        m.box(x, a - 0.003, 0.95, x + 0.03, b + 0.003, 1.12, "steel")
    return m


@module("door.swing")
def door_swing():
    """One leaf of the glazed yard doors, 0.9 m wide; its origin is on the hinge."""
    m = Module("door.swing")
    w, h, t = 0.895, 2.1, 0.045
    a, b = -t / 2, t / 2
    for x0, x1 in ((0, 0.09), (w - 0.09, w)):
        m.box(x0, a, 0.012, x1, b, h, "alu")
    for z0, z1 in ((0.012, 0.28), (1.0, 1.1), (h - 0.09, h)):
        m.box(0.09, a, z0, w - 0.09, b, z1, "alu", "east west")
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    quad = [(0.09, 0, 0.28), (w - 0.09, 0, 0.28), (w - 0.09, 0, h - 0.09), (0.09, 0, h - 0.09)]
    m._face("glass", quad, uv)
    m._face("glass", [quad[1], quad[0], quad[3], quad[2]], uv)
    for y in (a - 0.05, b + 0.035):
        m.box(w - 0.075, y, 0.85, w - 0.05, y + 0.015, 1.25, "steel")
        for z in (0.86, 1.22):
            m.box(w - 0.07, min(y, a) if y < 0 else b, z, w - 0.055, a if y < 0 else y, z + 0.015, "steel")
    return m


@module("switch.plate")
def switch_plate():
    """Faces south; its origin is the middle of its back."""
    m = Module("switch.plate")
    m.box(-0.06, -0.008, -0.06, 0.06, 0, 0.06, "steel.white", "north")
    for x in (-0.035, 0.005):
        m.box(x, -0.014, -0.035, x + 0.03, -0.008, 0.035, "paper", "north")
    m.box(-0.026, -0.0155, 0.018, -0.014, -0.014, 0.024, "red", "north")
    return m


# --- stairs -------------------------------------------------------------------------------------

RISERS, TREAD = 22, 0.30
RISE = STOREY / RISERS
HALF = STOREY / 2
FOOT = 4.9  # y where the flights meet the storey
LANDING = FOOT - TREAD * (RISERS // 2 - 1)
LANES = ((0.1, 2.17), (2.33, 4.4))


def stair_walls(m):
    for x0, x1 in ((0, 0.08), (BAY - 0.08, BAY)):
        m.box(x0, INTO_FACADE, 0, x1, DEPTH + 0.08, STOREY, "plaster", "top bottom", solid=True)
        inner = (x1, x1 + 0.006) if x0 == 0 else (x0 - 0.006, x0)
        m.box(inner[0], FOOT, 0, inner[1], DEPTH + 0.08, 1.1, "wainscot", "bottom")
    m.box(0.08, FOOT + 0.6, CORRIDOR_CEILING, BAY - 0.08, DEPTH + 0.08, CORRIDOR_CEILING + 0.05, "ceiling.board", "top")
    m.box(0.08, FOOT + 0.55, CORRIDOR_CEILING, BAY - 0.08, FOOT + 0.6, STOREY - 0.2, "plaster", "top")


@module("stair.shell")
def stair_shell():
    m = Module("stair.shell")
    stair_walls(m)
    return m


@module("stair.floor")
def stair_floor():
    """The lowest storey: floor everywhere, also below the flights."""
    m = Module("stair.floor")
    m.box(0, 0, -0.2, BAY, DEPTH + 0.08, 0, "floor.vinyl", "north south", solid=True)
    return m


@module("stair.slab")
def stair_slab():
    m = Module("stair.slab")
    m.box(0, FOOT, -0.2, BAY, DEPTH + 0.08, 0, "floor.vinyl", "north", solid=True)
    m.box(LANES[1][0], FOOT - 0.002, -0.004, LANES[1][1], FOOT + 0.06, 0.003, "rubber", "bottom")
    return m


def rail(m, x, points):
    """Posts and two rails that follow (y, z) points of the stair's edge."""
    for (ya, za), (yb, zb) in zip(points, points[1:]):
        for h, r, key in ((0.88, 0.028, "wood"), (0.45, 0.014, "steel.white"), (0.16, 0.014, "steel.white")):
            line = [(ya, za + h - r), (yb, zb + h - r), (yb, zb + h + r), (ya, za + h + r)]
            m.prism(line if yb > ya else [line[1], line[0], line[3], line[2]], x - r, x + r, key)
        n = max(1, round(math.hypot(yb - ya, zb - za) / 0.62))
        for i in range(n + 1):
            y, z = ya + (yb - ya) * i / n, za + (zb - za) * i / n
            m.box(x - 0.014, y - 0.014, z, x + 0.014, y + 0.014, z + 0.86, "steel.white", "bottom top")


@module("stair.flight")
def stair_flight():
    """Two flights and a half landing up to the next storey."""
    m = Module("stair.flight")
    n = RISERS // 2
    waist = 0.16

    def flight(x0, x1, base, sign, start):
        """Climbs from y = `start` towards `sign`."""
        steps = []
        for i in range(n - 1):
            y, z = start + sign * TREAD * i, base + RISE * i
            steps += [(y, z), (y, z + RISE)]
        end = start + sign * TREAD * (n - 1)
        # The last riser is the edge of the landing or of the next floor.
        steps += [(end, base + HALF - RISE), (end, base + HALF - RISE - waist)]
        steps.append((start, base - 0.2) if base > 0 else (start + sign * 0.28, base))
        m.prism(steps if sign < 0 else steps[::-1], x0, x1, "terrazzo")
        for i in range(n):
            y, z = start + sign * TREAD * i, base + RISE * (i + 1)
            lo, hi = sorted((y - sign * 0.004, y + sign * 0.045))
            m.box(x0 + 0.03, lo, z - 0.02, x1 - 0.03, hi, z + 0.004, "rubber", "bottom")
        m.ramp(x0, x1, (start - sign * TREAD, base), (end, base + HALF))

    flight(*LANES[0], 0.0, -1, FOOT)
    flight(*LANES[1], HALF, 1, LANDING)
    m.box(0.08, 0, HALF - 0.2, BAY - 0.08, LANDING, HALF, "terrazzo", "east west south", solid=True)
    m.box(LANES[0][1], LANDING - 0.0, HALF - 0.2, LANES[1][0], LANDING + 0.04, HALF, "terrazzo", "south")
    mid = (LANES[0][1] + LANES[1][0]) / 2
    rail(m, LANES[0][1] + 0.03, [(FOOT - 0.02, RISE), (LANDING - 0.05, HALF)])
    rail(m, LANES[1][0] - 0.03, [(LANDING - 0.05, HALF), (FOOT - 0.02, STOREY - RISE)])
    # the dado follows the flights
    dado = 1.1
    west = [(0, HALF), (LANDING, HALF), (FOOT, 0.02), (FOOT, dado), (LANDING, HALF + dado), (0, HALF + dado)]
    east = [(0, HALF), (LANDING, HALF), (FOOT, STOREY), (FOOT, STOREY + dado), (LANDING, HALF + dado), (0, HALF + dado)]
    m.prism(west, 0.08, 0.086, "wainscot")
    m.prism(east, BAY - 0.086, BAY - 0.08, "wainscot")
    m.box(0.086, 0, HALF, BAY - 0.086, 0.006, HALF + dado - 0.56, "wainscot", "bottom south")
    m.box(LANES[0][1] + 0.002, LANDING - 0.08, HALF + 0.852, LANES[1][0] - 0.002, LANDING - 0.024, HALF + 0.908, "wood")
    # The well is narrow: one sloped barrier for both flights is enough for walking.
    m.ramp(mid - 0.06, mid + 0.06, (FOOT, 0.95), (LANDING, HALF + 0.95), 1.0)
    m.ramp(mid - 0.06, mid + 0.06, (LANDING, HALF + 0.95), (FOOT, STOREY + 0.95), 1.0)
    return m


@module("stair.guard")
def stair_guard():
    """The top storey: a balustrade where no flight goes up."""
    m = Module("stair.guard")
    x0, x1, y = LANES[0][0], LANES[1][0] - 0.03, FOOT + 0.05
    for h, r, key in ((0.95, 0.028, "wood"), (0.14, 0.016, "steel.white")):
        m.box(x0, y - r, h - r, x1, y + r, h + r, key)
    k = 17
    for i in range(k + 1):
        x = x0 + (x1 - x0) * i / k
        m.box(x - 0.011, y - 0.011, 0.0 if i in (0, k) else 0.14, x + 0.011, y + 0.011, 0.93, "steel.white", "bottom top")
    m.solid(x0, y - 0.05, 0, x1, y + 0.05, 1.1)
    m.box(x0, FOOT - 0.01, -0.2, x1, FOOT + 0.02, 0.05, "terrazzo", "bottom")
    m.box(0.08, 0, CEILING, BAY - 0.08, FOOT + 0.55, CEILING + 0.05, "ceiling.board", "top")
    return m


# --- site ---------------------------------------------------------------------------------------


@module("site.ground")
def site_ground():
    m = Module("site.ground")
    z = -0.16
    x0, y0, x1, y1 = -90, -110, 110, 60
    m.box(x0, y0, z - 0.4, x1, y1, z, "ground.sand", "bottom", solid=True)
    m.box(-6, -4.2, z, 30, 14.5, z + 0.012, "asphalt", "bottom")
    for y in (-4.32, 14.5):
        m.box(-6, y, z, 30, y + 0.12, z + 0.05, "cement", "bottom")
    # the lanes of the sports field
    for i in range(3):
        m.box(-30, -30 - 1.25 * i, z, 60, -29.95 - 1.25 * i, z + 0.006, "paper", "bottom")
    # concrete block wall around the plot
    for a in ((x0, y0, x1, y0 + 0.15), (x0, y1 - 0.15, x1, y1), (x0, y0 + 0.15, x0 + 0.15, y1 - 0.15), (x1 - 0.15, y0 + 0.15, x1, y1 - 0.15)):
        m.box(a[0], a[1], z, a[2], a[3], 1.5, "cement", "bottom")
        m.solid(a[0], a[1], z, a[2], a[3], 4.0)
    return m


def sign(text):
    """A room name plate that juts out over the corridor, readable from both ends."""
    m = Module("sign." + text)
    y, z = DEPTH + 0.08, 2.32
    # About 13 cm for every Japanese character, half of it for a Latin one.
    long = max(0.42, 0.1 + 0.13 * sum(1.0 if ord(c) > 0x2E80 else 0.55 for c in text))
    m.box(-0.012, y, z, 0.012, y + long, z + 0.2, "steel.white")
    for x, facing in ((-0.0135, "west"), (0.0135, "east")):
        m.text(text, x, y + long / 2, z + 0.1, 0.13, "black", facing)
    return m


def poster(name, path):
    """A sheet pinned to a wall, facing south; its origin is its lower middle."""
    image = bpy.data.images.load(path)
    w, h = image.size
    image.scale(512, round(512 * h / w / 4) * 4)
    image.pack()
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    tree = material.node_tree
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    tree.links.new(node.outputs[0], tree.nodes["Principled BSDF"].inputs["Base Color"])
    tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.65
    surfaces.SURFACES[name] = surfaces.Surface(material, 1.0)
    m = Module(name)
    a, b = 0.515 / 2, 0.728  # B2
    quad = [(-a, -0.003, 0), (a, -0.003, 0), (a, -0.003, b), (-a, -0.003, b)]
    m._face(name, quad, [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box(-a, -0.0025, 0, a, 0, b, "paper", "north south")
    return m


def register_from_site(root, wanted):
    """Name plates for every kind of room and for the numbers of the site's rooms, plates that were
    asked for by name, and posters from textures/poster-*."""
    plates, names = {}, {name[5:] for name in wanted if name.startswith("sign.")}
    for path in glob.glob(os.path.join(root, "kit", "rooms", "*.json")):
        with open(path, encoding="utf-8") as f:
            plates[os.path.splitext(os.path.basename(path))[0]] = json.load(f).get("plate") or ""
    names |= {text for text in plates.values() if text and "{id}" not in text}
    for path in glob.glob(os.path.join(root, "site", "floors", "*.json")):
        with open(path, encoding="utf-8") as f:
            for bay in json.load(f)["bays"]:
                if "{id}" in plates.get(bay["room"], ""):
                    names.add(plates[bay["room"]].replace("{id}", bay["id"]))
    for text in sorted(names):
        MODULES["sign." + text] = lambda t=text: sign(t)
    for path in sorted(glob.glob(os.path.join(root, "textures", "poster-*.png"))):
        name = os.path.splitext(os.path.basename(path))[0].replace("poster-", "poster.")
        MODULES[name] = lambda n=name, p=path: poster(n, p)


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    out, only = args[0], set(args[1:])
    if args[1:] and args[1].startswith("@"):
        with open(args[1][1:], encoding="utf-8-sig") as f:
            only = set(f.read().split())
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    register_from_site(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), only)
    unknown = only - set(MODULES)
    assert not unknown, f"unknown modules {sorted(unknown)}"
    surfaces.build()
    print(f"KIT surfaces {time.time() - started:.1f}s")
    os.makedirs(os.path.join(out, "mesh"), exist_ok=True)
    index = os.path.join(out, "modules.json")
    kept = {}
    if only and os.path.exists(index):
        with open(index, encoding="utf-8") as f:
            kept = json.load(f)["modules"]
    for name, build in MODULES.items():
        if not only or name in only:
            kept[name] = build().export(os.path.join(out, "mesh"))
    kept = {k: kept[k] for k in sorted(kept) if k in MODULES or (only and k.startswith("sign."))}
    with open(index, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"bay": BAY, "storey": STOREY, "modules": kept}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"KIT {len(kept)} modules, {sum(m['triangles'] for m in kept.values())} triangles, {time.time() - started:.1f}s")


main()
