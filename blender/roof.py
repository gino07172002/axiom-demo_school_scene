"""What stands on a roof people get to: the fence around it, water tank, cooling, clock, mast."""
import math

from parts import BACK, BAY, WALL, letters, loft, module
from shapes import Module

RAIL, HEAD = 0.6, 2.35  # top of the parapet, top of the fence


def fence(name, long, far):
    """Runs along x on the parapet. `far`: coarser wires, because the fine ones flicker from afar."""
    m = Module(name)
    n = max(1, round(long / 1.5))
    # The next bay of a long fence begins with the post at the end of this one.
    for i in range(n if name.startswith("roof.fence") and long == BAY else n + 1):
        x = min(max(long * i / n, 0.025), long - 0.025)
        if not far:
            m.box(x - 0.05, -0.05, RAIL, x + 0.05, 0.05, RAIL + 0.012, "steel", "bottom")
        m.tube((x, 0, RAIL), (x, 0, HEAD), 0.024, "steel.white", sides=3 if far else 4)
    for z in (HEAD, 1.5, RAIL + 0.08) if not far else (HEAD, RAIL + 0.08):
        m.tube((0, 0, z), (long, 0, z), 0.02, "steel.white", sides=3 if far else 4)
    z0, z1 = RAIL + 0.08, HEAD
    m._face("wire.far" if far else "wire", [(0, 0, z0), (long, 0, z0), (long, 0, z1), (0, 0, z1)], [(0, z0), (long, z0), (long, z1), (0, z1)])
    if not far:
        m.solid(0, -0.03, 0.5, long, 0.03, HEAD + 0.6)
    return m


for _name, _long in (("roof.fence", BAY), ("roof.fence.side", 2.5), ("roof.fence.end", BACK + 2 * WALL)):
    module(_name)(lambda n=_name, w=_long: fence(n, w, False))
    module(_name + ".far")(lambda n=_name + ".far", w=_long: fence(n, w, True))


@module("roof.tank")
def roof_tank():
    """Drinking water: a tank of plastic panels on a steel frame, 2.6 x 1.9 m."""
    m = Module("roof.tank")
    w, d, base, high = 2.6, 1.9, 0.75, 1.5
    for x in (0.0, w / 2 - 0.15, w - 0.3):
        m.box(x, 0.0, 0.0, x + 0.3, d, 0.35, "cement", "bottom")
    for y in (0.12, d - 0.24):
        m.box(-0.05, y, 0.35, w + 0.05, y + 0.12, 0.55, "steel.white")
    for x in (0.1, w / 2 - 0.05, w - 0.2):
        m.box(x, 0.05, 0.55, x + 0.1, d - 0.05, base, "steel.white")
    x0, x1, y0, y1, z0, z1 = 0.08, w - 0.08, 0.1, d - 0.1, base, base + high
    m.box(x0, y0, z0, x1, y1, z1, "tank")
    # flanges between the panels
    for i in range(1, 5):
        x = x0 + (x1 - x0) * i / 5
        m.box(x - 0.012, y0 - 0.03, z0, x + 0.012, y1 + 0.03, z1 + 0.03, "tank", "bottom")
    for i in range(1, 4):
        y = y0 + (y1 - y0) * i / 4
        m.box(x0 - 0.03, y - 0.012, z0, x1 + 0.03, y + 0.012, z1 + 0.029, "tank", "bottom")
    for z in (z0, z0 + high / 2 - 0.012, z1 - 0.024):
        m.box(x0 - 0.032, y0 - 0.032, z, x1 + 0.032, y1 + 0.032, z + 0.024, "tank")
    m.rod((x1 - 0.45, y1 - 0.45, z1), "z", 0.12, 0.26, "tank", 14)
    m.rod((x0 + 0.4, y0 + 0.4, z1), "z", 0.22, 0.05, "steel.white", 8)
    m.ball((x0 + 0.4, y0 + 0.4, z1 + 0.22), 0.09, "steel.white", 8, 4)
    # pipes and a ladder
    for y, r in ((0.5, 0.045), (0.75, 0.03)):
        m.rod((-0.12, y, 0.0), "z", 1.1, r, "steel.white", 8)
        m.rod((-0.12, y, 1.1), "x", 0.2, r, "steel.white", 8)
    for y in (1.15, 1.5):
        m.tube((-0.12, y, 0.0), (-0.12, y, z1 + 0.45), 0.018, "steel")
    for i in range(8):
        m.tube((-0.12, 1.15, 0.3 + 0.26 * i), (-0.12, 1.5, 0.3 + 0.26 * i), 0.012, "steel")
    for y in (1.15, 1.5):
        m.box(-0.17, y - 0.05, 0, -0.07, y + 0.05, 0.02, "steel", "bottom")
        for z in (z0 + 0.12, z1 - 0.15):
            m.tube((-0.12, y, z), (x0, y, z), 0.014, "steel")
    for y, r in ((0.5, 0.045), (0.75, 0.03)):
        m.box(-0.22, y - 0.1, 0, -0.02, y + 0.1, 0.08, "cement", "bottom")
        m.rod((-0.12, y, 0.55), "z", 0.12, r + 0.02, "steel", 8)
        m.rod((-0.2, y, 0.61), "x", 0.08, 0.012, "steel", 6)
        m.rod((-0.21, y, 0.61), "x", 0.015, 0.06, "red", 12)
        m.ball((-0.12, y, 1.1), r * 1.25, "steel.white", 8, 5)
        m.rod((x0 - 0.026, y, 1.1), "x", 0.02, r + 0.03, "steel", 12)
    # what it is
    face, a, b, z = letters("高置水槽", 0.4, 0.13, 0.085), 0.42, 0.82, z0 + 1.0
    m.box(x0 - 0.036, a, z, x0, b, z + 0.13, "steel.white", "east")
    m._face(face, [(x0 - 0.0385, b, z), (x0 - 0.0385, a, z), (x0 - 0.0385, a, z + 0.13), (x0 - 0.0385, b, z + 0.13)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.solid(-0.2, 0, 0, w + 0.05, d, z1)
    return m


@module("roof.units")
def roof_units():
    """Five outdoor units of the air conditioning in a row, blowing south, 5.6 m long."""
    m = Module("roof.units")
    m.box(-0.1, 0.05, 0, 5.6, 0.2, 0.12, "cement", "bottom")
    m.box(-0.1, 0.45, 0, 5.6, 0.6, 0.12, "cement", "bottom")
    for i in range(5):
        x, z = 1.12 * i, 0.12
        m.slab(x, 0.1, z, x + 0.95, 0.5, z + 1.32, "steel.white", 0.02)
        for k in (0.36, 0.97):
            m.rod((x + 0.38, 0.085, z + k), "y", 0.02, 0.27, "cloth.grey", 16)
            m.rod((x + 0.38, 0.078, z + k), "y", 0.01, 0.07, "steel.white", 10)
            for a in range(6):
                t = math.pi * a / 6
                c, s = 0.27 * math.cos(t), 0.27 * math.sin(t)
                m.tube((x + 0.38 - c, 0.08, z + k - s), (x + 0.38 + c, 0.08, z + k + s), 0.004, "steel.white", sides=3)
        m.box(x + 0.7, 0.096, z + 0.1, x + 0.9, 0.1, z + 0.5, "steel", "north")
        # the fins at the back, behind a guard
        m.box(x + 0.06, 0.5, z + 0.2, x + 0.89, 0.503, z + 1.25, "cloth.grey", "south")
        for k in range(8):
            m.box(x + 0.05, 0.5, z + 0.2 + 0.15 * k - 0.008, x + 0.9, 0.512, z + 0.2 + 0.15 * k + 0.008, "steel.white", "south")
        for y in (0.535, 0.565):
            m.rod((x + 0.85, y, 0.05), "z", 0.35, 0.016, "paper", 6)
    m.rod((-0.08, 0.54, 0.05), "x", 5.66, 0.03, "paper", 6)
    m.solid(-0.1, 0.05, 0, 5.6, 0.6, 1.45)
    return m


@module("roof.vent")
def roof_vent():
    """Where the toilets are aired: a cowl on a socket."""
    m = Module("roof.vent")
    m.box(-0.3, -0.3, 0, 0.3, 0.3, 0.4, "cement", "bottom", solid=True)
    m.rod((0, 0, 0.4), "z", 0.02, 0.23, "steel", 20)
    m.rod((0, 0, 0.42), "z", 0.33, 0.16, "steel", 20)
    for x, y in ((0.2, 0), (-0.2, 0), (0, 0.2), (0, -0.2)):
        m.rod((x, y, 0.42), "z", 0.012, 0.014, "alu", 6)
    m.rod((0, 0, 0.72), "z", 0.12, 0.3, "steel", 20)
    loft(m, [(0, 0, 0.3, 0.3, 0.84), (0, 0, 0.2, 0.2, 0.885), (0, 0, 0.1, 0.1, 0.92), (0, 0, 0.03, 0.03, 0.935)], "steel", 20, 2.0, "steel")
    return m


@module("roof.mast")
def roof_mast():
    """Lightning rod and aerial, on the house of the stairs."""
    m = Module("roof.mast")
    m.box(-0.15, -0.15, 0, 0.15, 0.15, 0.15, "cement", "bottom")
    m.tube((0, 0, 0.15), (0, 0, 3.2), 0.025, "steel")
    m.tube((0, 0, 3.2), (0, 0, 4.1), 0.01, "steel", sides=3)
    m.tube((-0.1, 0, 2.6), (1.1, 0, 2.6), 0.012, "steel", sides=3)
    for i in range(9):
        x, w = -0.05 + 0.135 * i, 0.34 - 0.016 * i
        m.tube((x, -w, 2.6), (x, w, 2.6), 0.007, "steel", sides=3)
    for a in range(3):
        t = 2 * math.pi * a / 3 + 0.4
        m.tube((0.9 * math.cos(t), 0.9 * math.sin(t), 0), (0, 0, 2.1), 0.004, "steel", sides=3)
    return m


@module("roof.clock")
def roof_clock():
    """The school's clock, looking south; its origin is the middle of its back."""
    m = Module("roof.clock")
    r = 0.62
    m.rod((0, -0.12, 0), "y", 0.12, r, "steel.white", 28)
    m.dial("clock", (0, -0.1215, 0), r * 0.93, 28, south=True)
    # Half past four, like the clocks in the rooms.
    for degrees, long, thick, y in ((135, 0.3, 0.036, -0.126), (180, 0.46, 0.024, -0.13)):
        a = math.radians(degrees)
        s, c = math.sin(a), math.cos(a)
        w = thick / 2
        corners = [(-w * c, w * s), (w * c, -w * s), (long * s + w * c, long * c - w * s), (long * s - w * c, long * c + w * s)]
        m._face("black", [(x, y, z) for x, z in corners], corners)
    return m
