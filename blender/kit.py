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
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surfaces  # noqa: E402
from parts import (  # noqa: E402
    BACK, BAY, CEILING, CORRIDOR_CEILING, DEPTH, END, INTO_FACADE, MODULES, OPENING, STOREY, WALL, battens, blackboard, letters, module, outer_wall, plate, wall_clock, window,
)
from shapes import Module, lettering  # noqa: E402
import admin  # noqa: E402,F401
import annex  # noqa: E402,F401
import clubhouse  # noqa: E402,F401
import court  # noqa: E402,F401
import gate  # noqa: E402,F401
import gym  # noqa: E402
import office  # noqa: E402,F401
import pool  # noqa: E402,F401
import roof  # noqa: E402,F401
import special  # noqa: E402,F401
import trees  # noqa: E402,F401
import wc  # noqa: E402,F401
import yard  # noqa: E402,F401

# Where the eyes of anybody are who sees the inside of a classroom, also from the corridor and
# through the windows: nobody sees the underside of a desk or the top of a lamp.
EYES = ((0.08, -0.1, 0.85), (8.92, 10.0, 2.6))

# Name of a module: how many times finer than that of light its picture of how open each place is
# shall be, and what stands beside it.
OCCLUSION = {
    "classroom.shell": (3, [("facade.window", 0.0), ("facade.window", BAY)]),
    "classroom.fit": (5, [("classroom.shell", 0.0), ("facade.window", 0.0), ("facade.window", BAY)]),
}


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
    window(m, 0.12, BAY - 0.12, 0.85, 2.6, -0.09, 4, 2.12, outside="south")
    m.solid(0.12, -0.12, 0.85, BAY - 0.12, -0.06, 2.6)
    m.box(0.12, -0.06, 0.82, BAY - 0.12, 0.06, 0.86, "wood")
    m.box(0.08, -0.24, 0.82, BAY - 0.08, -WALL, 0.85, "alu", "north")
    m.box(0, -0.62, 2.72, BAY, -WALL, 2.82, "concrete", "north")
    # What the rain left below the sill and at the edge of the eaves.
    plate(m, "stain", 0.24, 0.0, BAY - 0.24, 0.81, ("south", -WALL - 0.004))
    plate(m, "stain", 0.0, 2.72, BAY, 2.82, ("south", -0.624))
    m.rod((0.32, -0.235, 0), "z", STOREY, 0.045, "steel.white", 6, caps=False)
    for z in (1.15, 1.35):
        m.tube((0.22, -0.2, z), (BAY - 0.22, -0.2, z), 0.014, "alu")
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
    window(m, 0.75, BAY - 0.75, 2.35, 3.35, -0.09, 3, outside="south")
    m.solid(0.75, -0.12, 2.35, BAY - 0.75, -0.06, 3.35)
    m.box(0, -0.62, 3.42, BAY, -WALL, 3.52, "concrete", "north")
    m.box(0.7, -0.24, 2.32, BAY - 0.7, -WALL, 2.35, "alu", "north")
    plate(m, "stain", 0.5, 0.3, BAY - 0.5, 2.31, ("south", -WALL - 0.004))
    return m


@module("base.bay")
def base_bay():
    """The footing below a bay of the ground floor, down into the ground. It is flush with the wall."""
    m = Module("base.bay")
    for a, b in ((-WALL, 0), (BACK, BACK + WALL)):
        m.box(0, a, -0.5, BAY, b, -0.001, "cement", "bottom east west", solid=True)
    for x in (0.0, BAY - 0.22):
        m.box(x, -0.42, -0.5, x + 0.22, -WALL, -0.001, "cement", "bottom north")
    pilaster(m, -0.5, -0.001)
    return m


def base_end(name, side):
    m = Module(name)
    lo, hi = sorted((0, side * END))
    m.box(lo, -WALL, -0.5, hi, BACK + WALL, -0.001, "cement", "bottom", solid=True)
    return m


MODULES["base.west"] = lambda: base_end("base.west", -1)
MODULES["base.east"] = lambda: base_end("base.east", 1)


def corridor_shell(m):
    m.box(0, DEPTH + 0.08, -0.2, BAY, BACK, 0, "floor.vinyl", "south north", solid=True)
    m.box(0, DEPTH + 0.08, CORRIDOR_CEILING, BAY, BACK, CORRIDOR_CEILING + 0.05, "ceiling.board", "top")
    m.box(0, BACK - 0.012, 0, BAY, BACK, 0.09, "rubber", "north bottom")
    for y in (DEPTH + 0.28, BACK - 0.22):
        m.box(0, y, 0, BAY, y + 0.04, 0.002, "wainscot", "bottom")


def north_windows(name, end=BAY - 0.3):
    """A bay of corridor whose windows reach from 0.3 m to `end`."""
    m = Module(name)
    corridor_shell(m)
    out, inn = BACK + WALL, BACK
    outer_wall(m, 0, BAY, 0, 1.0, out, inn, "wainscot", "bottom")
    outer_wall(m, 0, BAY, 2.35, STOREY, out, inn, skip="top")
    for x0, x1 in ((0, 0.3), (end, BAY)):
        outer_wall(m, x0, x1, 1.0, 2.35, out, inn, skip="top bottom")
    window(m, 0.3, end, 1.0, 2.35, BACK + 0.09, round((end - 0.3) / 0.975), outside="north")
    m.solid(0.3, BACK + 0.06, 1.0, end, BACK + 0.12, 2.35)
    m.box(0.3, BACK - 0.05, 0.97, end, BACK + 0.06, 1.01, "wood")
    m.box(0.26, out, 0.97, end + 0.04, out + 0.06, 1.0, "alu", "south")
    plate(m, "stain", 0.3, 0.0, end, 0.96, ("north", out + 0.004))
    m.box(0, out, 2.72, BAY, out + 0.4, 2.82, "concrete", "south")
    pilaster(m, 0, STOREY)
    return m


def pilaster(m, z0, z1):
    """Between two bays on the north side."""
    m.box(0, BACK + WALL, z0, 0.22, BACK + WALL + 0.14, z1, "concrete" if z1 > 0 else "cement", "south")


def down_pipe(m, x):
    y = BACK + WALL + 0.055
    m.rod((x, y, 0), "z", STOREY, 0.045, "steel.white", 6, caps=False)
    for z in (0.6, 2.4):
        m.box(x - 0.06, BACK + WALL, z, x + 0.06, y + 0.05, z + 0.03, "steel", "south")


module("corridor.window")(lambda: north_windows("corridor.window"))


@module("corridor.basin")
def corridor_basin():
    """A trough of terrazzo below the windows, where everybody washes their hands."""
    m = north_windows("corridor.basin")
    x0, x1, y0, y1, top = 0.4, 4.1, BACK - 0.48, BACK, 0.8
    m.box(x0 + 0.06, y0 + 0.08, 0, x1 - 0.06, y1, 0.1, "cement", "north bottom")
    m.box(x0, y0, 0.1, x1, y0 + 0.06, top, "terrazzo")
    for a in (x0, x1 - 0.06):
        m.box(a, y0 + 0.06, 0.1, a + 0.06, y1, top, "terrazzo", "south north")
    m.box(x0 + 0.06, y0 + 0.06, 0.52, x1 - 0.06, y1, 0.56, "terrazzo", "south north east west")
    m.box(x0, y1 - 0.02, top, x1, y1, 0.965, "tile.wall", "north bottom")
    m.box(x0 + 0.06, y1 - 0.02, 0.56, x1 - 0.06, y1, top, "tile.wall", "north bottom top east west")
    m.tube((x0 + 0.05, y1 - 0.05, 0.9), (x1 - 0.05, y1 - 0.05, 0.9), 0.013, "alu")
    for i in range(6):
        x = x0 + 0.37 + 0.6 * i
        m.rod((x, y1 - 0.2, 0.9), "y", 0.15, 0.013, "alu", 8)
        m.rod((x, y1 - 0.19, 0.82), "z", 0.08, 0.012, "alu", 8)
        m.box(x - 0.03, y1 - 0.115, 0.912, x + 0.03, y1 - 0.1, 0.926, "alu")
        if i % 2:
            # Soap in a net.
            m.tube((x + 0.05, y1 - 0.1, 0.9), (x + 0.05, y1 - 0.1, 0.8), 0.003, "red", sides=3)
            m.ball((x + 0.05, y1 - 0.1, 0.77), 0.032, "lemon", 8, 5, 1.25)
    down_pipe(m, BAY - 0.15)
    for x in (1.3, 3.1):
        m.rod((x, y0 + 0.24, 0.56), "z", 0.004, 0.035, "steel", 10)
    m.solid(x0, y0, 0, x1, y1, 0.9)
    return m


@module("corridor.hydrant")
def corridor_hydrant():
    """A fire hydrant in its cabinet and an extinguisher beside fewer windows."""
    m = north_windows("corridor.hydrant", 2.7)
    x0, x1, y, z0, z1 = 3.0, 3.75, BACK - 0.2, 0.3, 1.62
    m.box(x0, y, z0, x1, BACK, z1, "steel.white", "north", solid=True)
    m.box(x0 + 0.03, y - 0.008, z0 + 0.03, x1 - 0.03, y, 1.18, "steel.white", "north")
    m.box(x1 - 0.13, y - 0.02, 0.72, x1 - 0.07, y - 0.008, 0.86, "steel", "north")
    face = letters("消火栓", 0.6, 0.17, 0.15, (0.72, 0.06, 0.05), (0.89, 0.89, 0.86))
    plate(m, face, x0 + 0.075, 0.92, x1 - 0.075, 1.09, ("south", y - 0.0105))
    m.box(x0 + 0.03, y - 0.006, 1.23, x1 - 0.03, y, z1 - 0.03, "red", "north")
    m.ball((x0 + 0.2, y - 0.01, 1.42), 0.062, "red", 12, 6)
    m.rod((x1 - 0.2, y - 0.02, 1.42), "y", 0.015, 0.045, "ceramic", 12)
    m.rod((x1 - 0.2, y - 0.026, 1.42), "y", 0.008, 0.018, "red", 10)
    down_pipe(m, 4.2)
    # vents of the wall behind the cabinet
    for x in (3.15, 3.6):
        m.rod((x, BACK + WALL, 2.5), "y", 0.07, 0.09, "steel.white", 12)
        m.box(x - 0.1, BACK + WALL + 0.07, 2.5, x + 0.1, BACK + WALL + 0.09, 2.61, "steel.white")
    # the extinguisher on its stand
    x, y = 4.08, BACK - 0.15
    m.box(x - 0.12, y - 0.11, 0, x + 0.12, y + 0.11, 0.03, "red", "bottom")
    m.rod((x, y, 0.03), "z", 0.4, 0.08, "red", 14)
    m.cone((x, y, 0.43), 0.09, 0.08, "red", 14)
    m.rod((x, y, 0.49), "z", 0.05, 0.02, "steel", 8)
    m.box(x - 0.015, y - 0.13, 0.52, x + 0.015, y + 0.03, 0.54, "steel")
    m.tube((x + 0.03, y, 0.5), (x + 0.1, y, 0.36), 0.01, "black", sides=5)
    m.tube((x + 0.1, y, 0.36), (x + 0.1, y, 0.12), 0.01, "black", sides=5)
    m.box(x - 0.05, y - 0.0815, 0.16, x + 0.05, y - 0.078, 0.32, "paper", "north")
    face = letters("消火器", 0.3, 0.1, 0.085, (0.95, 0.94, 0.9), (0.72, 0.06, 0.05))
    m.box(x - 0.16, BACK - 0.008, 1.3, x + 0.16, BACK, 1.42, "red", "north")
    plate(m, face, x - 0.15, 1.31, x + 0.15, 1.41, ("south", BACK - 0.0105))
    m.solid(x - 0.12, y - 0.11, 0, x + 0.12, BACK, 0.55)
    return m


@module("corridor.exit")
def corridor_exit():
    """The way out to the back yard: a pair of glazed doors under a canopy."""
    m = Module("corridor.exit")
    corridor_shell(m)
    out, inn = BACK + WALL, BACK
    x0, x1 = 1.3, 3.2
    pilaster(m, 0, STOREY)
    outer_wall(m, 0, x0, 0, STOREY, out, inn, skip="top bottom")
    outer_wall(m, x1, BAY, 0, STOREY, out, inn, skip="top bottom")
    outer_wall(m, x0, x1, 2.6, STOREY, out, inn, skip="top")
    window(m, x0, x1, 2.12, 2.6, BACK + 0.07, 2, outside="north")
    # a lamp and the name of the door under the canopy
    m.slab((x0 + x1) / 2 - 0.16, out, 2.5 + 0.02, (x0 + x1) / 2 + 0.16, out + 0.12, 2.68, "steel.white", 0.03)
    face = letters("通用口", 0.45, 0.16, 0.12)
    m.box(x0 - 0.62, out, 1.5, x0 - 0.17, out + 0.012, 1.66, "steel.white", "south")
    plate(m, face, x0 - 0.62, 1.5, x0 - 0.17, 1.66, ("north", out + 0.0145))
    m.solid(x0, BACK + 0.04, 2.12, x1, BACK + 0.1, 2.6)
    for x in (x0, x1 - 0.05):
        m.box(x, BACK + 0.02, 0.008, x + 0.05, BACK + 0.12, 2.12, "alu", "top bottom")
    m.box(x0, BACK, -0.2, x1, out, 0.008, "terrazzo", "south north", solid=True)
    m.box(x0 - 0.5, out, -0.2, x1 + 0.5, out + 1.5, 0, "cement", "south", solid=True)
    m.ramp(x0 - 0.5, x1 + 0.5, (out + 2.1, -0.16), (out + 1.5, 0.0))
    m.box(x0 - 0.4, out, 2.72, x1 + 0.4, out + 1.7, 2.86, "concrete", "south")
    # its flashing
    for a, b, c, d in ((x0 - 0.42, out, x0 - 0.4, out + 1.72), (x1 + 0.4, out, x1 + 0.42, out + 1.72), (x0 - 0.4, out + 1.7, x1 + 0.4, out + 1.72)):
        m.box(a, b, 2.76, c, d, 2.885, "steel.white", "south")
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

    box(0, y0, 0, END, a, STOREY, "concrete", "top bottom", True)
    box(0, b, 0, END, y1, STOREY, "concrete", "top bottom", True)
    box(0, a, 0, END, b, 1.0, "concrete", "north south bottom", True)
    box(0, a, 2.35, END, b, STOREY, "concrete", "north south top", True)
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
    lo, hi = sorted((side * END, -side * 0.03))
    y0, y1 = -WALL - 0.1, BACK + WALL + 0.1
    m.box(lo, y0, -0.19, hi, y1, 0.55, "concrete", solid=True)
    m.box(lo - 0.02, y0 - 0.02, 0.55, hi + 0.02, y1 + 0.02, 0.605, "alu")
    return m


MODULES["roof.west"] = lambda: roof_end("roof.west", -1)
MODULES["roof.east"] = lambda: roof_end("roof.east", 1)


def parapet(m, a, b):
    """The edge of a roof bay; `a` and `b` are the y of its faces."""
    m.box(0, a, -0.12, BAY, b, 0.55, "concrete", "east west", solid=True)
    m.box(0, a - 0.03, 0.55, BAY, b + 0.03, 0.6, "alu", "east west bottom")
    side, y = ("south", a - 0.004) if a < 0 else ("north", b + 0.004)
    plate(m, "stain", 0.0, -0.11, BAY, 0.54, (side, y))


@module("roof.bay")
def roof_bay():
    m = Module("roof.bay")
    y0, y1 = -WALL, BACK + WALL
    m.box(0, y0 + 0.02, -0.2, BAY, y1 - 0.02, 0.06, "roof.coat", "east west bottom", solid=True)
    # the seam of the coating, the gutter along both edges
    m.box(-0.02, y0 + 0.3, 0.06, 0.02, y1 - 0.3, 0.066, "cement", "bottom")
    for a in (y0 + 0.08, y1 - 0.28):
        m.box(0, a, 0.06, BAY, a + 0.2, 0.063, "cement", "bottom east west")
    parapet(m, y0 - 0.1, y0 + 0.08)
    parapet(m, y1 - 0.08, y1 + 0.1)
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
    m.box(0, out, -0.2, BAY, BACK + WALL - 0.02, 0.06, "roof.coat", "east west bottom south", solid=True)
    y1 = BACK + WALL
    parapet(m, y1 - 0.08, y1 + 0.1)
    plate(m, "stain", 0.0, 0.7, BAY, top, ("south", y0 - 0.004))
    return m


# --- classroom ----------------------------------------------------------------------------------

ROOM = 2 * BAY
DOORS = ((0.42, 2.22), (ROOM - 2.22, ROOM - 0.42))


@module("classroom.shell")
def classroom_shell():
    m = Module("classroom.shell")
    m.eyes = ((0.0, -60.0, -8.0), (ROOM, 60.0, 12.0))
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
    window(m, a1 + 0.2, b0 - 0.2, 0.95, OPENING, DEPTH, 4, frame="wood", depth=0.12)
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
    """Gathered beside the columns on a rail, held together by a band."""
    y = 0.135
    m.box(0.1, y - 0.015, 2.67, ROOM - 0.1, y + 0.015, 2.7, "alu", "east west")
    for x0, x1 in ((0.12, 0.74), (BAY - 0.55, BAY + 0.55), (ROOM - 0.74, ROOM - 0.12)):
        k = max(8, int((x1 - x0) / 0.07))
        middle = (x0 + x1) / 2 if x0 == BAY - 0.55 else (0.3 if x0 < 1 else ROOM - 0.3)

        sway = random.Random(round(x0 * 100))
        loose = [(sway.uniform(-0.25, 0.25), sway.uniform(0.6, 1.25)) for _ in range(k + 1)]

        def folds(narrow, deep):
            # From east to west: its front looks into the room.
            return [
                (middle + (x1 - (x1 - x0) * (i + loose[i][0]) / k - middle) * narrow, y + (deep if i % 2 else -deep) * min(loose[i][1], 1.1))
                for i in range(k + 1)
            ]

        m.drape([(2.67, folds(1.0, 0.045)), (1.9, folds(0.86, 0.045)), (1.32, folds(0.36, 0.03)), (0.9, folds(0.5, 0.045)), (0.7, folds(0.56, 0.05))], "curtain")
        m.slab(middle - (x1 - x0) * 0.19 - 0.01, y - 0.045, 1.29, middle + (x1 - x0) * 0.19 + 0.01, y + 0.045, 1.35, "curtain", 0.02)


def shelf(m, x0, y, z, pick):
    """What somebody left in a compartment 0.4 m wide, open to the west."""
    what = pick.random()
    if what < 0.3:
        # Some of the sixteen spines, and what is behind them.
        w = pick.uniform(0.16, 0.34)
        first = pick.uniform(0, 1 - w / 0.65)
        off = pick.uniform(-0.5, 0.5) * (0.36 - w)
        m.print(pick.choice(("books", "books2", "books3")), (x0 + 0.07, y + off, z), w, "west", 0.21, part=(first, first + w / 0.65))
        m.box(x0 + 0.071, y + off - w / 2, z, x0 + 0.25, y + off + w / 2, z + 0.165, "paper", "west bottom")
    elif what < 0.55:
        h = 0.17 + 0.07 * pick.random()
        key = pick.choice(("cloth.navy", "cloth.navy", "cloth.grey", "cloth.red", "cloth.grey", "felt"))
        m.slab(x0 + 0.05, y - 0.16, z, x0 + 0.33, y + 0.16, z + h, key, 0.04, yaw=(pick.uniform(-6, 6), x0 + 0.2, y))
        m.box(x0 + 0.042, y - 0.05, z + h * 0.45, x0 + 0.056, y + 0.05, z + h * 0.6, "black", "east")
    elif what < 0.7:
        # Lying books: a row of spines on its side.
        high = pick.uniform(0.07, 0.14)
        first = pick.uniform(0, 1 - high / 0.55)
        m.print(pick.choice(("books", "books2", "books3")), (x0 + 0.06, y - 0.12, z + high / 2), high, "west", 0.23, tilt=90, part=(first, first + high / 0.55))
        m.box(x0 + 0.061, y - 0.12, z, x0 + 0.24, y + 0.11, z + high, pick.choice(("paper", "cloth.navy", "cloth.grey", "cloth.red")), "west bottom east")


@module("classroom.fit")
def classroom_fit():
    """What is fixed to the room: blackboard, platform, lockers, boards, clock, curtains."""
    m = Module("classroom.fit")
    m.eyes = EYES
    w = 0.08
    m.box(w, 1.5, 0, 1.25, 5.9, 0.16, "floor.wood", "bottom west", solid=True)
    m.box(1.23, 1.495, 0.02, 1.262, 5.905, 0.165, "wood.dark", "bottom")
    blackboard(m, w, True)
    m.box(w, 2.05, 2.34, w + 0.03, 3.05, 2.7, "wood", "west")
    m.print("motto", (w + 0.032, 2.55, 2.375), 0.93, "east", 0.29)
    # beside the blackboard: the week, a calendar, the year
    m.print("timetable", (w + 0.003, 1.08, 1.42), 0.72, "east")
    m.print("calendar", (w + 0.003, 1.2, 1.05), 0.4, "east", tilt=0.6)
    m.print("rules", (w + 0.003, 5.93, 1.35), 0.297, "east")
    # teacher's desk
    m.box(1.45, 3.2, 0, 1.95, 4.1, 0.9, "wood", "bottom", solid=True, turn=True)
    m.box(1.945, 3.26, 0.08, 1.956, 4.04, 0.84, "wood", "west bottom")
    m.slab(1.4, 3.14, 0.9, 2.0, 4.16, 0.93, "wood.dark", 0.02)
    m.slab(1.5, 3.3, 0.93, 1.72, 3.6, 0.945, "cloth.navy", 0.006, yaw=(8, 1.6, 3.45))
    m.print("textbook", (1.8, 3.9, 0.932), 0.182, "up", tilt=12)
    m.slab(1.55, 3.78, 0.93, 1.66, 3.95, 0.97, "paper", 0.01)
    # lockers along the back wall
    x0, x1, y0, y1, n = ROOM - 0.5, ROOM - 0.08, 0.35, 5.95, 14
    m.solid(x0, y0, 0, x1, y1, 1.02)
    m.box(x1 - 0.01, y0, 0, x1, y1, 1.0, "wood", "east south north top")
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        m.box(x0, max(y0, y - 0.01), 0, x1 - 0.01, min(y1, y + 0.01), 0.98, "wood", "top bottom east", turn=True)
    for z in (0.04, 0.35, 0.665):
        m.box(x0, y0, z, x1 - 0.01, y1, z + 0.02, "wood", "east north south")
    m.box(x0 + 0.03, y0, 0, x0 + 0.04, y1, 0.04, "wood.dark", "east north south top bottom")
    m.slab(x0 - 0.02, y0 - 0.02, 0.98, x1, y1 + 0.02, 1.01, "wood.dark", 0.01)
    pick = random.Random(3)
    for i in range(n):
        for z in (0.06, 0.37, 0.685):
            shelf(m, x0, y0 + (y1 - y0) * (i + 0.5) / n, z, pick)
    # on top of them
    for y, row in ((1.1, "books2"), (2.6, "books")):
        m.print(row, (x0 + 0.1, y, 1.01), 0.62, "west", 0.24)
        m.box(x0 + 0.101, y - 0.31, 1.01, x0 + 0.29, y + 0.31, 1.01 + 0.18, "paper", "west bottom")
        for side in (-0.325, 0.31):
            m.box(x0 + 0.1, y + side, 1.01, x0 + 0.29, y + side + 0.015, 1.18, "steel", "bottom")
    m.slab(x0 + 0.08, 4.2, 1.01, x1 - 0.1, 4.55, 1.13, "paint.green", 0.02)
    m.print("page", (x0 + 0.3, 5.1, 1.014), 0.36, "up", tilt=7)
    # notice board
    x = ROOM - 0.1
    m.box(x, 0.6, 1.2, ROOM - 0.08, 5.9, 2.35, "felt", "east north south top bottom")
    for z in (1.15, 2.35):
        m.box(ROOM - 0.12, 0.55, z, ROOM - 0.08, 5.95, z + 0.05, "wood", "east")
    for y in (0.55, 5.9):
        m.box(ROOM - 0.12, y, 1.2, ROOM - 0.08, y + 0.05, 2.35, "wood", "east top bottom", turn=True)
    x -= 0.003
    slip = lambda: pick.uniform(-1.6, 1.6)
    for i in range(8):
        m.print(f"shodo.{i}", (x, 5.62 - 0.3 * i, 1.93 + pick.uniform(-0.01, 0.01)), 0.243, "west", tilt=slip())
    for i, name in enumerate(("news", "career", "library", "health", "council", "club")):
        m.print(name, (x, 5.6 - 0.36 * i + pick.uniform(-0.03, 0.03), 1.36 + pick.uniform(-0.03, 0.05)), 0.21, "west", tilt=slip())
    m.print("news", (x, 3.42, 1.33), 0.21, "west", tilt=slip())
    m.print("year", (x, 2.82, 1.45), 0.5, "west", tilt=0.5)
    m.print("cleaning", (x, 2.15, 1.55), 0.55, "west", tilt=-0.4)
    m.print("festival", (x, 1.5, 1.42), 0.515, "west", tilt=0.8)
    m.print("escape", (x, 0.95, 1.72), 0.297, "west")
    m.print("library", (x, 0.97, 1.33), 0.21, "west", tilt=slip())
    m.print("goal", (ROOM - 0.083, 3.25, 2.47), 1.2, "west")
    # broom cupboard and bins in the corner by the door
    x0, y0, y1 = ROOM - 0.56, 6.03, 6.5
    m.box(x0, y0, 0.04, ROOM - 0.08, y1, 1.79, "steel.white", "east bottom", solid=True)
    m.box(x0 + 0.03, y0 + 0.02, 0, ROOM - 0.1, y1 - 0.02, 0.04, "black", "east top bottom")
    m.box(x0 - 0.004, (y0 + y1) / 2 - 0.0025, 0.08, x0, (y0 + y1) / 2 + 0.0025, 1.75, "black", "east")
    for y in (-0.05, 0.035):
        m.box(x0 - 0.02, (y0 + y1) / 2 + y, 0.86, x0, (y0 + y1) / 2 + y + 0.015, 1.02, "steel", "east")
    for side in (0.05, 0.27):
        for k in range(4):
            m.box(x0 - 0.002, y0 + side, 1.5 + 0.03 * k, x0, y0 + side + 0.15, 1.508 + 0.03 * k, "black", "east top bottom north south")
    m.print("broom", (x0 - 0.0025, y0 + 0.235, 1.3), 0.26, "west")
    for y, key, label in ((6.62, "paint.green", "sort"), (6.95, "bin.blue", "sort2")):
        m.slab(ROOM - 0.36, y, 0, ROOM - 0.1, y + 0.27, 0.46, key, 0.045, skip="top")
        m.slab(ROOM - 0.37, y - 0.01, 0.44, ROOM - 0.09, y + 0.28, 0.47, "black", 0.05, edge=key)
        m.print(label, (ROOM - 0.3625, y + 0.135, 0.24), 0.15, "west")
        m.solid(ROOM - 0.36, y, 0, ROOM - 0.1, y + 0.27, 0.46)
    # cooling in the ceiling, a smoke detector, sockets
    for x in (3.2, 5.8):
        m.slab(x - 0.47, 3.53, CEILING - 0.035, x + 0.47, 4.47, CEILING, "steel.white", 0.03)
        m.box(x - 0.24, 3.76, CEILING - 0.037, x + 0.24, 4.24, CEILING - 0.035, "cloth.grey", "top north south east west")
        for a in ((x - 0.36, 3.6, x + 0.36, 3.65), (x - 0.36, 4.35, x + 0.36, 4.4), (x - 0.4, 3.68, x - 0.35, 4.32), (x + 0.35, 3.68, x + 0.4, 4.32)):
            m.box(a[0], a[1], CEILING - 0.037, a[2], a[3], CEILING - 0.035, "black", "top north south east west")
    m.rod((4.5, 5.1, CEILING - 0.045), "z", 0.045, 0.05, "steel.white", 12)
    m.box(w, 0.8, 0.25, w + 0.008, 0.87, 0.37, "steel.white", "west")
    curtains(m)
    m.contact(0.08, 0.02, ROOM - 0.08, DEPTH - 0.08, 0.002, strength=0.7)
    return m


def desk(m, x, y, yaw, far, shift=(0.0, 0.0)):
    """0.65 x 0.45 m, its user sits in the east. `far`: what is left of it some rooms away."""
    foot = {"yaw": yaw, "sides": 3 if far else 4}
    if far:
        m.box(x, y, 0.68, x + 0.45, y + 0.65, 0.705, "desk", yaw=yaw, turn=True, shift=shift)
        m.box(x + 0.03, y + 0.055, 0.585, x + 0.42, y + 0.595, 0.68, "steel.tray", "top bottom", yaw=yaw, whole=True)
    else:
        m.slab(x, y, 0.68, x + 0.45, y + 0.65, 0.705, "desk", 0.028, yaw=yaw, shift=shift)
        # The tray is open towards the user.
        m.box(x + 0.03, y + 0.055, 0.585, x + 0.42, y + 0.595, 0.68, "steel.tray", "top bottom east", yaw=yaw, whole=True)
        m.box(x + 0.034, y + 0.059, 0.58, x + 0.418, y + 0.591, 0.589, "steel", "bottom east west north south", yaw=yaw)
        m.inside(x + 0.034, y + 0.059, 0.589, x + 0.42, y + 0.591, 0.68, "steel", yaw)
    for dy in (0.07, 0.58):
        for dx in (0.05, 0.4):
            m.tube((x + dx, y + dy, 0.02), (x + dx, y + dy, 0.68), 0.0125, "steel", **foot)
        if not far:
            m.tube((x + 0.005, y + dy, 0.013), (x + 0.445, y + dy, 0.013), 0.0125, "steel.capped", yaw, whole=True)


def chair(m, x, y, yaw, far, shift=(0.0, 0.0)):
    if far:
        m.box(x, y, 0.41, x + 0.38, y + 0.38, 0.43, "desk", yaw=yaw, turn=True, shift=shift)
        m.box(x + 0.365, y + 0.01, 0.6, x + 0.378, y + 0.37, 0.79, "desk", "north south", yaw=yaw)
    else:
        m.slab(x, y, 0.41, x + 0.38, y + 0.38, 0.43, "desk", 0.045, yaw=yaw, shift=shift)
        m.back(x + 0.355, y + 0.01, y + 0.37, 0.6, 0.79, 0.022, 0.011, "chair.back", yaw)
    foot = {"yaw": yaw, "sides": 3 if far else 4}
    for dy in (0.03, 0.35):
        m.tube((x + 0.03, y + dy, 0.02), (x + 0.03, y + dy, 0.41), 0.0105, "steel", **foot)
        m.tube((x + 0.33, y + dy, 0.02), (x + 0.352, y + dy, 0.77), 0.0105, "steel", **foot)
        if not far:
            m.tube((x, y + dy, 0.011), (x + 0.37, y + dy, 0.011), 0.0105, "steel.capped", yaw, whole=True)


def desks(name, far):
    """Six rows of six, facing the blackboard with the windows on the left. The aisles between the
    columns are for walking: people brush past a desk, so its collider is narrower than its top."""
    m = Module(name)
    m.eyes = EYES
    jitter, pick = random.Random(7), random.Random(19)
    for row in range(6):
        for col in range(6):
            x, y = 2.5 + row * 0.92, 0.5 + col * 1.13
            yaw = (jitter.gauss(0, 1.3), x + 0.22, y + 0.32)
            vary = lambda: (jitter.random(), jitter.random())
            desk(m, x, y, yaw, far, vary())
            m.solid(x, y + 0.06, 0, x + 0.45, y + 0.59, 0.7)
            # A few were left as somebody got up.
            hurry = jitter.random() < 0.12
            pull = jitter.uniform(0.14, 0.2) if hurry else jitter.uniform(0.0, 0.06)
            m.solid(x + 0.45, y + 0.135, 0, x + 0.63 + pull, y + 0.515, 0.76)
            chair(m, x + 0.25 + pull, y + 0.135, (jitter.gauss(0, 9 if hurry else 2.5), x + 0.44 + pull, y + 0.325), far, vary())
            if not far:
                # Whose desk it is: a sticker at the upper right of whoever sits there.
                k = (row * 5 + col * 3) % 14
                m.print("names", (x + 0.075, y + 0.545, 0.707), 0.1, "up", 0.0735, part=(k / 14, (k + 1) / 14))
            left = pick.random()
            if left < 0.2:
                m.print("page", (x + 0.36, y + 0.3, 0.7071), 0.36, "up", tilt=pick.uniform(-8, 8))
                if not far:
                    a = (pick.uniform(-30, 30), x + 0.2, y + 0.55)
                    m.slab(x + 0.17, y + 0.5, 0.705, x + 0.23, y + 0.63, 0.735, pick.choice(("cloth.red", "bin.blue", "cloth.grey")), 0.02, yaw=a)
            elif left < 0.4:
                tilt = pick.uniform(-14, 14)
                top = 0.714
                m.slab(x + 0.12, y + 0.2, 0.705, x + 0.377, y + 0.382, top, "paper", 0.003, yaw=(tilt, x + 0.377, y + 0.291))
                m.print(pick.choice(("textbook", "notebook")), (x + 0.377, y + 0.291, top + 0.002), 0.182, "up", 0.257, tilt=tilt)
            if pick.random() < 0.28:
                # A bag on the hook.
                key = pick.choice(("cloth.navy", "cloth.navy", "black"))
                m.slab(x + 0.06, y + 0.64, 0.26, x + 0.41, y + 0.72, 0.53, key, 0.03, yaw=yaw)
                if not far:
                    m.tube((x + 0.17, y + 0.68, 0.53), (x + 0.2, y + 0.655, 0.63), 0.006, "black", yaw, 3)
                    m.tube((x + 0.3, y + 0.68, 0.53), (x + 0.27, y + 0.655, 0.63), 0.006, "black", yaw, 3)
                    m.tube((x + 0.2, y + 0.655, 0.63), (x + 0.27, y + 0.655, 0.63), 0.006, "black", yaw, 3)
    m.contact(2.2, 0.2, ROOM - 0.55, DEPTH - 0.1, 0.004, 1024)
    return m


MODULES["classroom.desks"] = lambda: desks("classroom.desks", False)
MODULES["classroom.desks.far"] = lambda: desks("classroom.desks.far", True)


# --- art room: the shell of a classroom with other furniture ----------------------------------


@module("art.fit")
def art_fit():
    """Blackboard, sinks along the back wall, shelves with plaster solids, pictures, easels."""
    m = Module("art.fit")
    w = 0.08
    blackboard(m, w, False)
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
    # pictures by pupils on the wall above the sinks
    for i in range(8):
        x, y = ROOM - 0.08, 0.9 + 0.47 * i
        m.box(x - 0.02, y - 0.215, 1.46, x, y + 0.215, 2.02, "wood", "east")
        m.print(f"art.{i}", (x - 0.0225, y, 1.485), 0.39, "west", 0.51)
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


CLASSROOM_LAMPS = [(x, y) for x in (1.9, 4.5, 7.1) for y in (1.7, 4.0, 6.2)]
CORRIDOR_LAMPS = [(BAY / 2, (DEPTH + BACK) / 2)]
STAIR_LAMPS = [(BAY / 2, 6.3)]
SMALL_LAMPS = [(BAY / 2, 1.9), (BAY / 2, 4.9)]
# One on either side of the wall between the toilet and the kitchen.
WIDE_LAMPS = [(1.35, 6.15), (3.55, 4.8)]
HALL_LAMPS = [(BAY * (i + 0.5), y) for i in range(3) for y in (1.3, 3.3, 5.9)]
GYM_HALL_LAMPS = [(x, y) for x in (2.0, 5.0, 8.0) for y in (2.2, 5.4)]
GYM_STORE_LAMPS = [(x, y) for x in (3.0, 8.75, 14.5) for y in (2.2, 5.4)]
CHANGING_LAMPS = [(1.55, 2.2), (1.55, 5.2), (4.45, 2.2), (4.45, 5.2)]
CLUB_LAMPS = [(1.6, 3.0), (4.2, 3.0)]
BIKE_LAMPS = [(x, y) for x in (3.0, 8.3, 13.7, 19.0) for y in gate.ROWS]
WAY_LAMPS = [(x, 1.2) for x in (2.6, 7.5, 12.4)]
STAFF_LAMPS = [(x, y) for x in (1.7, 3.1, 4.7, 6.3, 7.9, 9.5, 11.7) for y in (2.2, 4.6, 6.4)]
for _name, _places, _axis, _z in (
    ("classroom.lamps", CLASSROOM_LAMPS, "x", CEILING),
    ("corridor.lamps", CORRIDOR_LAMPS, "x", CORRIDOR_CEILING),
    ("stair.lamps", STAIR_LAMPS, "x", CORRIDOR_CEILING),
    ("small.lamps", SMALL_LAMPS, "y", CEILING),
    ("wide.lamps", WIDE_LAMPS, "y", CEILING),
    ("hall.lamps", HALL_LAMPS, "x", CEILING),
    ("staff.lamps", STAFF_LAMPS, "y", CEILING),
    ("gymhall.lamps", GYM_HALL_LAMPS, "x", gym.LOW),
    ("gymstore.lamps", GYM_STORE_LAMPS, "x", gym.LOW),
    ("changing.lamps", CHANGING_LAMPS, "y", gym.LOW),
    ("club.lamps", CLUB_LAMPS, "y", gym.LOW),
    ("way.lamps", WAY_LAMPS, "x", 3.05),
    ("bikes.lamps", BIKE_LAMPS, "x", 2.4),
    ("poolshower.lamps", pool.SHOWER_LAMPS, "y", pool.HIGH),
    ("poolroom.lamps", pool.ROOM_LAMPS, "y", pool.HIGH),
    ("poolplant.lamps", pool.PLANT_LAMPS, "x", pool.TOP),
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
    m.box(-0.06, -0.008, -0.06, 0.06, 0, 0.06, "steel.white", "north south")
    # The front around the two keys: a face has its light from its middle, which must not be hidden.
    k = 0.035
    for x0, x1, z0, z1 in ((-0.06, 0.06, k, 0.06), (-0.06, 0.06, -0.06, -k), (-0.06, -k, -k, k), (k, 0.06, -k, k), (-0.005, 0.005, -k, k)):
        m._face("steel.white", [(x0, -0.008, z0), (x1, -0.008, z0), (x1, -0.008, z1), (x0, -0.008, z1)], [(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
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
    # Where to run to, who cleans, what the library has.
    m.print("escape", (0.0835, 6.25, 1.36), 0.3, "east")
    m.print("cleaning", (BAY - 0.0835, 6.65, 1.3), 0.42, "west", tilt=0.6)
    m.print("library", (BAY - 0.0835, 6.05, 1.34), 0.34, "west", tilt=-0.8)
    m.print("club", (BAY - 0.0835, 5.6, 1.36), 0.34, "west", tilt=0.5)
    return m


@module("stair.floor")
def stair_floor():
    """The lowest storey: floor everywhere, also below the flights."""
    m = Module("stair.floor")
    m.box(0, 0, -0.2, BAY, DEPTH + 0.08, 0, "floor.vinyl", "north south", solid=True)
    # the dado below the landing, where no flight comes up
    m.box(BAY - 0.086, 0.006, 0, BAY - 0.08, FOOT, 1.1, "wainscot", "bottom east south")
    m.box(0.08, 0.006, 0, 0.086, LANDING, 1.1, "wainscot", "bottom west south")
    m.box(0.08, 0, 0, BAY - 0.08, 0.006, 1.1, "wainscot", "bottom south east west")
    return m


@module("stair.slab")
def stair_slab():
    m = Module("stair.slab")
    m.box(0, FOOT, -0.2, BAY, DEPTH + 0.08, 0, "floor.vinyl", "north east", solid=True)
    m.box(LANES[1][0], FOOT - 0.002, -0.004, LANES[1][1], FOOT + 0.06, 0.003, "grip", "bottom")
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
            r = 0.024 if i in (0, n) else 0.015
            m.box(x - r, y - r, z, x + r, y + r, z + 0.86, "steel.white", "bottom top")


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
            m.box(x0 + 0.03, lo, z - 0.02, x1 - 0.03, hi, z + 0.004, "grip", "bottom")
        # painted from below
        low, high = ((start, base - 0.2) if base > 0 else (start + sign * 0.28, base)), (end, base + HALF - RISE - waist)
        soffit = [low, (low[0], low[1] - 0.006), (high[0], high[1] - 0.006), high]
        m.prism(soffit if sign > 0 else soffit[::-1], x0, x1, "plaster")
        m.ramp(x0, x1, (start - sign * TREAD, base), (end, base + HALF))

    flight(*LANES[0], 0.0, -1, FOOT)
    flight(*LANES[1], HALF, 1, LANDING)
    m.box(0.08, 0, HALF - 0.2, BAY - 0.08, LANDING, HALF, "terrazzo", "east west south", solid=True)
    m.box(0.08, 0, HALF - 0.206, BAY - 0.08, LANDING, HALF - 0.2, "plaster", "top east west south")
    m.box(LANES[0][1], LANDING - 0.0, HALF - 0.2, LANES[1][0], LANDING + 0.04, HALF, "terrazzo", "south")
    mid = (LANES[0][1] + LANES[1][0]) / 2
    rail(m, LANES[0][1] + 0.03, [(FOOT - 0.02, RISE), (LANDING - 0.05, HALF)])
    rail(m, LANES[1][0] - 0.03, [(LANDING - 0.05, HALF), (FOOT - 0.02, STOREY - RISE)])
    # the dado follows the flights
    dado = 1.1
    # down to the inner corners of the steps
    low = RISE + 0.03
    west = [(0, HALF), (LANDING, HALF), (LANDING, HALF - low), (FOOT - 0.05, 0), (FOOT, 0), (FOOT, dado), (LANDING, HALF + dado), (0, HALF + dado)]
    east = [(0, HALF), (LANDING, HALF), (FOOT, STOREY - low), (FOOT, STOREY), (FOOT, STOREY + dado), (LANDING, HALF + dado), (0, HALF + dado)]
    m.prism(west, 0.08, 0.086, "wainscot")
    m.prism(east, BAY - 0.086, BAY - 0.08, "wainscot")
    m.box(0.086, 0, HALF, BAY - 0.086, 0.006, HALF + dado - 0.56, "wainscot", "bottom south")
    for x0, x1 in ((0.086, 0.74), (BAY - 0.74, BAY - 0.086)):
        m.box(x0, 0, HALF + dado - 0.56, x1, 0.006, HALF + dado, "wainscot", "bottom south")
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


def stair_number(level):
    """Which storey this is, on the wall one sees coming up."""
    m = Module(f"stair.number.{level}")
    face = letters(f"{level}F", 0.42, 0.3, 0.24, (0.93, 0.93, 0.9), (0.16, 0.34, 0.27))
    x, y, z = 0.0865, 5.75, 1.45
    m.box(0.08, y - 0.21, z, x, y + 0.21, z + 0.3, "steel.white", "west")
    m._face(face, [(x + 0.0025, y - 0.21, z), (x + 0.0025, y + 0.21, z), (x + 0.0025, y + 0.21, z + 0.3), (x + 0.0025, y - 0.21, z + 0.3)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    return m


for _level in range(1, 7):
    MODULES[f"stair.number.{_level}"] = lambda n=_level: stair_number(n)


# --- site ---------------------------------------------------------------------------------------


PLOT = (-62, -110, 110, 60)
GATE = (17.7, 24.7)  # the opening in its west wall (gate.py)


@module("site.ground")
def site_ground():
    m = Module("site.ground")
    z = -0.16
    x0, y0, x1, y1 = PLOT
    m.box(x0, y0, z - 0.4, x1, y1, z, "ground.sand", "bottom", solid=True)
    # Lies on all of it, in strips: what is near and what is far away at once is drawn in poor order.
    for a, b, c, d in ((x0, y0, x1, -4.3), (x0, -4.3, -12, 60), (-12, 46.7, x1, 60), (65, 6.4, x1, 46.7), (-4.3, 14.7, 9, 27.8), (13.5, 14.7, 65, 27.8)):
        gym.level(m, "ground.worn", a, b, c, d, z + 0.004)
    # around the main building, around the administration building, and between them
    m.box(-12, -4.2, z, 65, 14.5, z + 0.012, "asphalt", "bottom")
    m.box(-12, 28.0, z, 65, 46.5, z + 0.012, "asphalt", "bottom")
    m.box(-12, 14.5, z, -4.42, 28.0, z + 0.012, "asphalt", "bottom north south")
    m.box(9.2, 14.62, z, 13.3, 28.0, z + 0.012, "asphalt", "bottom north south")
    for a, y, b in ((-12, -4.32, 65), (-4.3, 14.5, 9.2), (13.3, 14.5, 65), (-4.3, 27.88, 9.2), (13.3, 27.88, 65), (-12, 46.5, 65)):
        m.box(a, y, z, b, y + 0.12, z + 0.05, "cement", "bottom")
    for x, a, b in ((-12.12, -4.32, 17.95), (-12.12, 24.45, 31.0), (-12.12, 40.0, 46.62), (-4.42, 14.5, 28.0), (9.08, 14.62, 28.0), (13.3, 14.62, 28.0)):
        m.box(x, a, z, x + 0.12, b, z + 0.05, "cement", "bottom")
    # the gutter below the eaves, with its gratings
    m.box(-0.5, -1.05, z + 0.012, 59, -0.75, z + 0.03, "cement", "bottom")
    for i in range(14):
        m.box(1.5 + 4.5 * i - 0.25 if i < 13 else 58.2, -1.02, z + 0.03, 1.5 + 4.5 * i + 0.25 if i < 13 else 58.7, -0.78, z + 0.034, "steel", "bottom")
    # to the swimming pool and the gymnasium
    m.box(65, -1.2, z, 104, 6.2, z + 0.012, "asphalt", "bottom west")
    for x0_, x1_, y in ((65, 104, 6.2), (69.5, 75.6, -1.32), (77.2, 104, -1.32)):
        m.box(x0_, y, z, x1_, y + 0.12, z + 0.05, "cement", "bottom")
    # a wall of concrete blocks around the plot
    walls = [(x0, y0, x1, y0 + 0.15), (x0, y1 - 0.15, x1, y1), (x1 - 0.15, y0 + 0.15, x1, y1 - 0.15), (x0, y0 + 0.15, x0 + 0.15, GATE[0] - 0.3), (x0, GATE[1] + 0.3, x0 + 0.15, y1 - 0.15)]  # into the pillars
    for a, b, c, d in walls:
        m.box(a, b, z, c, d, 1.44, "block", "bottom")
        m.box(a - 0.04, b - 0.04, 1.44, c + 0.04, d + 0.04, 1.51, "cement")
        m.solid(a, b, z, c, d, 4.0)
    return m


# Places in textures/far.png (textures/src/make.mjs, paintFar): x, y, w, h from its upper left.
FAR = {
    "trees": [(256 * i, 0, 256, 256) for i in range(4)],
    "fronts": [(256 * i, 256, 256, 160) for i in range(3)],
    "side": (768, 256, 256, 160),
    "low": (0, 432, 256, 96),
    "flats": (272, 432, 256, 192),
    "roofs": [(544 + 160 * i, 432, 160, 96) for i in range(3)],
}


def drawn(m, place, corners, normals=None):
    """A face with a part of far.png on it: lower left, lower right, upper right, upper left, or
    without the last one."""
    x, y, w, h = place
    a, b, c, d = (x + 1) / 1024, (x + w - 1) / 1024, 1 - (y + h - 1) / 1024, 1 - (y + 1) / 1024
    uvs = [(a, c), (b, c), (b, d), (a, d)] if len(corners) == 4 else [(a, d - 0.02), (b, d - 0.02), ((a + b) / 2, d - 0.01)]
    m._face("far", corners, uvs, normals)


@module("sky.dome")
def sky_dome():
    """What site/sky.wgsl paints clouds, sun and stars on; it goes along with the camera, almost as
    far away as anything can be seen. A picture behind everything would be a blur. GAP: E-32"""
    m = Module("sky.dome")
    r, sides, rings = 388.0, 20, 7
    low = math.radians(-4)

    def at(i, k):
        a, b = 2 * math.pi * i / sides, low + (math.pi / 2 - low) * k / rings
        return (r * math.cos(a) * math.cos(b), r * math.sin(a) * math.cos(b), r * math.sin(b))

    for k in range(rings):
        for i in range(sides):
            points = [at(i + 1, k), at(i, k), at(i, k + 1), at(i + 1, k + 1)]
            if k == rings - 1:
                points = points[:3]
            m._face("paper", points, [(0, 0), (1, 0), (1, 1), (0, 1)][: len(points)])
    return m


@module("site.far")
def site_far():
    """What shows above the wall around the plot: fields, houses, trees, and hills behind them.
    Nobody gets there."""
    m = Module("site.far")
    pick = random.Random(23)
    x0, y0, x1, y1 = PLOT
    cx, cy, z = 24, -25, -0.3
    m.eyes = ((x0, y0, 0.0), (x1, y1, 16.0))
    m.box(-340, -340, z - 1, 360, y0, z, "far.field", "bottom north south east west")
    m.box(-340, y1, z - 1, 360, 330, z, "far.field", "bottom north south east west")
    m.box(-340, y0, z - 1, x0, y1, z, "far.field", "bottom north south east west")
    m.box(x1, y0, z - 1, 360, y1, z, "far.field", "bottom north south east west")

    def outside(low, high):
        """A place some metres beyond the wall."""
        away, side = pick.uniform(low, high), pick.random()
        if side < 0.4:
            return pick.uniform(-120, x1 + 30), y0 - 6 - away
        if side < 0.7:
            return pick.uniform(-120, x1 + 30), y1 + away
        return (x0 - 12 - away if side < 0.85 else x1 + away), pick.uniform(y0, y1)

    def house(x, y, pick):
        w, d, h = pick.uniform(3.5, 6), pick.uniform(3, 4.5), pick.choice((3.2, 5.8, 5.8, 6.2))
        roof = pick.choice(FAR["roofs"])
        flats = pick.random() < 0.12
        if flats:
            w, h = 2 * w, 2.2 * h
        front = FAR["flats"] if flats else pick.choice(FAR["fronts"]) if h > 5 else FAR["low"]
        side = front if flats else FAR["side"] if h > 5 else FAR["low"]
        # North, south, east, west; hidden ones are left out like everywhere.
        ring = [(x - w, y - d), (x + w, y - d), (x + w, y + d), (x - w, y + d)]
        for k in range(4):
            a, b = ring[k], ring[(k + 1) % 4]
            drawn(m, side if k % 2 else front, [(*a, z), (*b, z), (*b, z + h), (*a, z + h)])
        if flats:
            m._face("cement", [(*p, z + h) for p in ring], ring)
            return
        top, e, o = z + h + 1.9, w + 0.4, d + 0.5
        drawn(m, roof, [(x - e, y - o, z + h), (x + e, y - o, z + h), (x + e, y, top), (x - e, y, top)])
        drawn(m, roof, [(x + e, y + o, z + h), (x - e, y + o, z + h), (x - e, y, top), (x + e, y, top)])
        drawn(m, side, [(x + w, y - d, z + h), (x + w, y + d, z + h), (x + w, y, top - 0.1)])
        drawn(m, side, [(x - w, y + d, z + h), (x - w, y - d, z + h), (x - w, y, top - 0.1)])

    for _ in range(90):
        house(*outside(8, 75), pick)
    for _ in range(90):
        x, y = outside(3, 60)
        w, h, tree = pick.uniform(2.4, 3.8), pick.uniform(5.2, 8.4), pick.choice(FAR["trees"])
        a = pick.uniform(0, math.pi)
        # Two pictures that cross, seen from both sides; lit alike, or the seam shows.
        for turn in (a, a + math.pi / 2, a + math.pi, a + 1.5 * math.pi):
            c, o = math.cos(turn), math.sin(turn)
            foot = [(x - w * c, y - w * o), (x + w * c, y + w * o)]
            corners = [(*foot[0], z), (*foot[1], z), (*foot[1], z + h), (*foot[0], z + h)]
            drawn(m, tree, corners, [(0, 0, 1)] * 4)
    # across the street
    more = random.Random(29)
    for _ in range(12):
        house(x0 - more.uniform(18, 40), more.uniform(y0, y1), more)
    n = 60
    # No corner of the plot may be further from them than sky.dome is wide.
    for radius, low, high, key in ((216, 8, 21, "far.hill"), (264, 20, 44, "far.hill.b")):
        tops = [low + (high - low) * (0.5 + 0.32 * math.sin(5 * t) + 0.18 * math.sin(11 * t + radius)) for t in (2 * math.pi * i / n for i in range(n))]
        ring = [(cx + radius * math.cos(2 * math.pi * i / n), cy + radius * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            (ax, ay), (bx, by), (ta, tb) = ring[i], ring[(i + 1) % n], (tops[i], tops[(i + 1) % n])
            m._face(key, [(bx, by, z), (ax, ay, z), (ax, ay, ta), (bx, by, tb)], [(0.4 * i + 0.4, 0), (0.4 * i, 0), (0.4 * i, ta / 60), (0.4 * i + 0.4, tb / 60)], [(0, 0, 1)] * 4)
    return m


def sign(text):
    """A room name plate that juts out over the corridor, readable from both ends."""
    m = Module("sign." + text)
    y, z, high = DEPTH + 0.08, 2.32, 0.2
    # About 13 cm for every Japanese character, half of it for a Latin one.
    long = max(0.42, 0.1 + 0.13 * sum(1.0 if ord(c) > 0x2E80 else 0.55 for c in text))
    face = "letters." + text
    surfaces.SURFACES[face] = surfaces.Surface(surfaces.picture(face, lettering(text, long, high, 0.13, 128), 0.45), 1.0)
    x = 0.012
    m.box(-x, y, z, x, y + long, z + high, "steel.white", "east west south")
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    m._face(face, [(x, y, z), (x, y + long, z), (x, y + long, z + high), (x, y, z + high)], uv)
    m._face(face, [(-x, y + long, z), (-x, y, z), (-x, y, z + high), (-x, y + long, z + high)], uv)
    return m


def poster(name, path):
    """A sheet pinned to a wall, facing south; its origin is its lower middle."""
    image = bpy.data.images.load(path)
    w, h = image.size
    image.scale(512, round(512 * h / w / 4) * 4)
    w, h = image.size
    pixels = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    material = surfaces.picture(name, pixels.reshape(h, w, 4)[..., :3], 0.62)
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


with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site", "materials.json"), encoding="utf-8") as _f:
    OWN_SHADER = set(json.load(_f))

# Of one large room, and of small ones, which have such a picture for each of the lights on them.
TEXELS = {
    "arena.shell": 256, "arena.lines": 64, "gymstair.shell": 32, "classroom.desks.far": 64,
    **{room + ".shell": 144 for room in ("men", "women", "club", "lobby", "gymhall", "gymstore", "way", "poolmen", "poolwomen", "poolshower", "poolplant")},
    "avenue.shell": 256, "avenue.fit": 160, "bikes.shell": 128, "bikes.row.1": 72, "bikes.row.2": 72, "clubroom.shell": 144, "clubgallery.shell": 112,
    "pool.shell": 256, "pool.fence": 96, "pool.fit": 192,
    **{room + ".shell": 160 for room in ("office", "principal", "wide", "wc", "small")},
}


def texels_of_light(name):
    """Along the side of the picture; 0: one for each face. Light changes slowly, but a floor should
    have a texel every 20 cm."""
    if name in TEXELS:
        return TEXELS[name]
    if name.endswith(".shell"):
        return 192
    if name.startswith(("door.", "wc.door.")):
        return 32
    if name.startswith(("facade.", "end.")):
        return 64
    return 0 if name.startswith(("sign.", "poster.", "stair.number.", "switch.")) or name.endswith(".lamps") else 128


def lit_by_lamps(root):
    """Beginnings of the names of the modules that get the light of lamps from a picture (light.py):
    all that rooms and corridors consist of."""
    found = {"sign.", "end."}

    def of(room):
        found.update(part[key] for part in room.get("parts", []) + room.get("use", []) for key in ("mesh", "far") if key in part)
        found.update(room[key] for key in ("mesh", "facade") if key in room)
        if "lamps" in room:
            found.add(room["lamps"]["fixture"])
        if "roof" in room:
            of(room["roof"])

    for path in glob.glob(os.path.join(root, "kit", "rooms", "*.json")):
        with open(path, encoding="utf-8") as f:
            room = json.load(f)
        if not room.get("moonlit"):
            of(room)
    with open(os.path.join(root, "kit", "corridors.json"), encoding="utf-8") as f:
        corridors = json.load(f)
    for kind in [corridors, *corridors["kinds"].values()]:
        of(kind)
    return found


def is_lit(name, lit):
    # Nor does the light of a picture show on what has a shader of its own.
    if name in OWN_SHADER:
        return False
    # Those with {level} in their name are one for every storey.
    return name in lit or any(name.startswith(n.split("{")[0]) for n in lit if n.endswith((".", "}")))


def main():
    args = sys.argv[sys.argv.index("--") + 1 :]
    out, only = args[0], set(args[1:])
    if args[1:] and args[1].startswith("@"):
        with open(args[1][1:], encoding="utf-8-sig") as f:
            only = set(f.read().split())
    started = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    register_from_site(root, only)
    lit = lit_by_lamps(root)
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
            texels, beside = OCCLUSION.get(name, (0, ()))
            m = build()
            kept[name] = m.export(os.path.join(out, "mesh"), texels, [(MODULES[n](), (x, 0, 0)) for n, x in beside], texels_of_light(name) if is_lit(name, lit) else None)
            if m.hidden:
                print(f"KIT {name}: {m.hidden} triangles nobody can see left out")
    kept = {k: kept[k] for k in sorted(kept) if k in MODULES or (only and k.startswith("sign."))}
    with open(index, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"bay": BAY, "storey": STOREY, "modules": kept}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"KIT {len(kept)} modules, {sum(m['triangles'] for m in kept.values())} triangles, {time.time() - started:.1f}s")


main()
