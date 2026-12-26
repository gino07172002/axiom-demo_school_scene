"""The gymnasium: hall with its gallery, stage, store, changing rooms, club rooms, entrance, and the
covered way to the other buildings.

Rooms here are not rows of bays (site/buildings/c.json), so each module lies in the space of its
room: x east, y north from the room's south-west corner. PLAN has where those corners are in the
building, for what goes through the walls of several."""
import math
import random

from admin import UV, folds, framed, notice_board, trophies
from office import folding_chair
from parts import letters, module, plate, wall_clock, window
from shapes import Module
from special import lectern, loudspeaker, put
from surfaces import COURT

# Corners of the rooms in the building, metres east and north, and their sizes.
PLAN = {
    "arena": (6.0, 7.5, 26.0, 32.0), "stage": (6.0, 39.5, 26.0, 7.0), "entrance": (0.0, 0.0, 10.0, 7.5),
    "stairs": (10.0, 0.0, 4.5, 7.5), "store": (14.5, 0.0, 17.5, 7.5), "men": (0.0, 7.5, 6.0, 7.0),
    "women": (0.0, 14.5, 6.0, 7.0), "club-1": (0.0, 21.5, 6.0, 6.0), "club-2": (0.0, 27.5, 6.0, 6.0),
    "hall": (0.0, 33.5, 6.0, 6.0),
}
WIDE, LONG = 32.0, 46.5
SKIN, OUT = 0.08, 0.2  # half of a wall between two rooms; how thick an outer wall is
LIP = 0.0025  # by which one surface stands before another
LOW = 2.8  # ceiling of the rooms around the hall
EAVE, RIDGE = 8.2, 10.4  # inner height of the hall at its walls and in the middle
BAYS = [32.0 * k / 6 for k in range(7)]  # between its columns
GALLERY, DEEP = 3.6, 1.2
STAGE = 1.0
MOUTH = (5.0, 21.0, 6.2)  # of the stage: from, to, height
DOOR = 2.12

# Holes in walls: (from, to, low, high) along the wall, in the hall's space.
TO_STAIRS = [(4.08, 8.42, 0.0, 2.7 - LIP), (4.08, 8.42, GALLERY - LIP, GALLERY + 2.7 - LIP)]
TO_ENTRANCE = (1.2, 3.0, 0.0, DOOR)
TO_STORE = (12.0, 15.6, 0.0, 2.5)
TO_WINGS = [(1.6, 2.5, 0.0, DOOR), (23.5, 24.4, 0.0, DOOR)]
TO_ANNEX = {"men": (3.6, 4.5), "women": (7.9, 8.8), "club-1": (14.2, 15.1), "club-2": (20.2, 21.1)}
TO_HALL = (29.48, 31.28, 0.0, DOOR)
ESCAPE = (18.0, 19.8, 0.0, DOOR)
HIGH = [(a + 0.35, b - 0.35, 4.75, 7.15) for a, b in zip(BAYS, BAYS[1:])]
VENTS = [(a + 0.7, b - 0.7, 0.15, 0.6) for a, b in zip(BAYS, BAYS[1:]) if not a < ESCAPE[0] < b]


# --- walls --------------------------------------------------------------------------------------


def _flat(m, key, plane, at, facing, a, b, z0, z1):
    """An upright rectangle on the plane x or y = `at` that looks towards `facing` (1 or -1)."""
    if plane == "x":
        c, uv = [(at, a, z0), (at, b, z0), (at, b, z1), (at, a, z1)], [(a, z0), (b, z0), (b, z1), (a, z1)]
        turn = facing < 0
    else:
        c, uv = [(a, at, z0), (b, at, z0), (b, at, z1), (a, at, z1)], [(a, z0), (b, z0), (b, z1), (a, z1)]
        turn = facing > 0
    m._face(key, c[::-1] if turn else c, uv[::-1] if turn else uv)


def _cells(a0, a1, z0, z1, holes):
    """What is left of a wall beside its holes, as rectangles."""
    cuts = sorted({a0, a1, *(min(max(v, a0), a1) for h in holes for v in h[:2])})
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 1e-6:
            continue
        low = z0
        for h in sorted((h for h in holes if h[0] < (a + b) / 2 < h[1]), key=lambda h: h[2]):
            if h[2] - low > 1e-6:
                yield a, b, low, min(h[2], z1)
            low = max(low, h[3])
        if z1 - low > 1e-6:
            yield a, b, low, z1


def wall(m, plane, front, back, a0, a1, z0, z1, holes=(), bands=((99.0, "plaster"),), reveal=None, solid=True):
    """The side of a wall at `front`, with what is behind it as far as `back` where a hole shows it.
    `bands`: (up to which height, surface), from below."""
    facing = 1 if front > back else -1
    for a, b, low, high in _cells(a0, a1, z0, z1, holes):
        z = low
        for top, key in bands:
            if top > z + 1e-6 and z < high - 1e-6:
                _flat(m, key, plane, front, facing, a, b, z, min(top, high))
                z = min(top, high)
        if solid:
            lo, hi = sorted((front, back))
            m.solid(*((lo, a, low, hi, b, high) if plane == "x" else (a, lo, low, b, hi, high)))
    other = "y" if plane == "x" else "x"
    lo, hi = sorted((front, back))
    for a, b, low, high in holes:
        if high <= z0 or low >= z1:
            continue
        key = reveal or bands[-1][1]
        for at, way in ((a, 1), (b, -1)):
            _flat(m, key, other, at, way, lo, hi, low, high)
        level = [(lo, a), (hi, a), (hi, b), (lo, b)] if plane == "x" else [(a, lo), (b, lo), (b, hi), (a, hi)]
        m._face(key, [(*p, high) for p in level[::-1]], level[::-1])
        if low > z0 + 1e-6:
            m._face(key, [(*p, low) for p in level], level)


def level(m, key, x0, y0, x1, y1, z, up=True, turn=False):
    c = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    uv = [(p[1], p[0]) if turn else p[:2] for p in c]
    m._face(key, c if up else c[::-1], uv if up else uv[::-1])


def floor(m, key, w, d, turn=False):
    level(m, key, 0, 0, w, d, 0, turn=turn)
    m.solid(0, 0, -0.2, w, d, 0)


def glazed(m, plane, at, facing, hole, panes, transom=None, glass="glass", frame="alu", depth=0.07):
    """A window in a hole; `facing`: the side on which the weather is."""
    a, b, low, high = hole
    part = Module("window")
    window(part, 0, b - a, low, high, 0, panes, transom, glass, frame, depth, outside="south")
    quarter = {("y", -1): 0, ("x", 1): 1, ("y", 1): 2, ("x", -1): 3}[plane, facing]
    x, y = {0: (a, at), 1: (at, a), 2: (b, at), 3: (at, b)}[quarter]
    put(m, part, x, y, quarter)
    lo, hi = at - 0.03, at + 0.03
    m.solid(*((lo, a, low, hi, b, high) if plane == "x" else (a, lo, low, b, hi, high)))


def swing_frame(m, plane, middle, a, b, high, half=SKIN):
    """Steel around a doorway through a wall whose middle is at `middle`; `half` its thickness, if
    that is an outer wall all of it on the outer side. It hides the ends of the wall."""
    a, b, high = a + LIP, b - LIP, high - LIP
    lo, hi = (middle - half - 0.01, middle + half + 0.01) if half == SKIN else (middle - 0.03, middle + half + 0.01)
    for x0, x1, z0, z1 in ((a - 0.05, a, 0.0, high + 0.05), (b, b + 0.05, 0.0, high + 0.05), (a, b, high, high + 0.05)):
        c = (lo, x0, z0, hi, x1, z1) if plane == "x" else (x0, lo, z0, x1, hi, z1)
        m.box(*c, "paint.door", "bottom", turn=x1 - x0 < 0.1)
    c = (lo, a, 0.0, hi, b, 0.005) if plane == "x" else (a, lo, 0.0, b, hi, 0.005)
    m.box(*c, "alu", "bottom")


def bar(m, a, b, wide, high, key):
    """A steel section between two points: `wide` level across it, `high` upright."""
    d = [q - p for p, q in zip(a, b)]
    long = math.sqrt(sum(v * v for v in d))
    d = [v / long for v in d]
    flat = math.hypot(d[0], d[1])
    side = (-d[1] / flat, d[0] / flat, 0.0) if flat > 1e-6 else (1.0, 0.0, 0.0)
    up = (d[1] * side[2] - d[2] * side[1], d[2] * side[0] - d[0] * side[2], d[0] * side[1] - d[1] * side[0])
    up = tuple(-v for v in up)
    if up[2] < 0:
        up = tuple(-v for v in up)
    ring = [tuple(s * side[i] * wide / 2 + t * up[i] * high / 2 for i in range(3)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        c = [tuple(a[k] + p[k] for k in range(3)), tuple(b[k] + p[k] for k in range(3)), tuple(b[k] + q[k] for k in range(3)), tuple(a[k] + q[k] for k in range(3))]
        n = [(p[k] + q[k]) / 2 for k in range(3)]
        e, f = [c[1][k] - c[0][k] for k in range(3)], [c[3][k] - c[0][k] for k in range(3)]
        cross = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0])
        uv = [(0, i * 0.2), (long, i * 0.2), (long, i * 0.2 + 0.2), (0, i * 0.2 + 0.2)]
        if sum(x * y for x, y in zip(cross, n)) < 0:
            c, uv = c[::-1], uv[::-1]
        m._face(key, c, uv)


# --- the hall -----------------------------------------------------------------------------------

PANEL = ((0.12, "wood.dark"), (2.9, "panel.wood"), (99.0, "plaster"))


@module("arena.shell")
def arena_shell():
    """Floor, walls and roof from within."""
    m = Module("arena.shell")
    _, _, w, d = PLAN["arena"]
    e = w - 0.02
    # The rooms beside it bring their floors as far as its walls, and the stairs their own ends.
    south = SKIN + LIP
    level(m, "floor.court", 0, SKIN, w, d, 0, turn=True)
    m.solid(0, 0, -0.2, w, d, 0)
    annex = [(a, b, 0.0, DOOR) for a, b in TO_ANNEX.values()] + [TO_HALL]
    wall(m, "x", SKIN, 0.0, SKIN, d - SKIN, 0, EAVE, annex + HIGH, PANEL)
    wall(m, "x", e, w, SKIN, d - SKIN, 0, EAVE, [*HIGH, *VENTS, ESCAPE], PANEL)
    wall(m, "y", south, 0.0, SKIN, e, 0, EAVE, [*TO_STAIRS, TO_ENTRANCE, TO_STORE], PANEL)
    wall(m, "y", d - SKIN, d, SKIN, e, 0, EAVE, [*TO_WINGS, (MOUTH[0], MOUTH[1], 0.0, MOUTH[2])], PANEL)
    middle = w / 2
    for y, way in ((south, 1), (d - SKIN, -1)):
        c = [(SKIN, y, EAVE), (e, y, EAVE), (middle, y, RIDGE)]
        m._face("plaster", c[::-1] if way > 0 else c, [(p[0], p[2]) for p in (c[::-1] if way > 0 else c)])
    # the underside of the roof
    for x0, x1, z0, z1 in ((SKIN, middle, EAVE, RIDGE), (middle, e, RIDGE, EAVE)):
        c = [(x0, SKIN, z0), (x0, d - SKIN, z0), (x1, d - SKIN, z1), (x1, SKIN, z1)]
        m._face("board.wool", c, [(p[1], p[0]) for p in c])
    return m


@module("arena.lines")
def arena_lines():
    """What is painted on the floor, in its middle."""
    m = Module("arena.lines")
    (_, _, w, d), (a, b) = PLAN["arena"], (v / 2 for v in COURT)
    c = [(w / 2 + x * a, d / 2 + y * b, 0.004) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m._face("court.lines", c, UV)
    return m


def ball(m, x, y, r, key, z=None, seams=True):
    """One for basketball shows its seams."""
    z = r if z is None else z
    m.ball((x, y, z), r, key, 12, 7)
    if key == "ball.orange" and seams:
        for turn in range(2):
            ring = [2 * math.pi * i / 12 for i in range(13)]
            for a, b in zip(ring, ring[1:]):
                p, q = ((x + r * math.cos(t), y, z + r * math.sin(t)) if turn else (x + r * 0.7 * math.cos(t), y + r * 0.7 * math.sin(t), z + r * 0.714) for t in (a, b))
                m.tube(p, q, 0.0025, "black", sides=3)


def hoop(rear, high=None):
    """A basketball goal that looks north, the middle of the ring above the origin; its frame goes back
    `rear` metres to a wall, or up to `high`."""
    m = Module("hoop")
    y, z = -0.375, 3.05
    m.box(-0.9, y - 0.03, z - 0.15, 0.9, y, z + 0.9, "steel.white")
    for a in ((-0.9, z - 0.15, 0.9, z - 0.1), (-0.9, z + 0.85, 0.9, z + 0.9), (-0.9, z - 0.1, -0.85, z + 0.85), (0.85, z - 0.1, 0.9, z + 0.85), (-0.295, z, 0.295, z + 0.05), (-0.295, z + 0.4, 0.295, z + 0.45), (-0.295, z + 0.05, -0.245, z + 0.4), (0.245, z + 0.05, 0.295, z + 0.4)):
        plate(m, "black", *a, ("north", y + 0.003))
    m.box(-0.1, y + 0.002, z - 0.09, 0.1, -0.215, z - 0.01, "red")
    r, n = 0.225, 12
    ring = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    for (a, b), (c, d) in zip(ring, ring[1:]):
        m.tube((a, b, z), (c, d, z), 0.01, "red")
        k, low = 0.55, z - 0.42
        # seen from both sides
        m._face("net", [(a * k, b * k, low), (c * k, d * k, low), (c, d, z), (a, b, z)], [(0, 0), (1, 0), (1, 4), (0, 4)])
    if high:
        for x in (-0.6, 0.6):
            m.tube((x, y - 0.06, z), (x, y - 0.06, high), 0.035, "steel.white", sides=6)
            m.tube((x, y - 0.06, z + 0.75), (x, y - 1.6, high), 0.025, "steel.white", sides=6)
        m.tube((-0.6, y - 0.06, 5.2), (0.6, y - 0.06, high - 0.2), 0.02, "steel.white", sides=5)
        m.tube((0.6, y - 0.06, 5.2), (-0.6, y - 0.06, high - 0.2), 0.02, "steel.white", sides=5)
    else:
        for x in (-0.6, 0.6):
            for h in (z + 0.05, z + 0.4):
                m.tube((x, y - 0.03, h), (x, -rear, h), 0.028, "steel.white", sides=6)
            m.tube((x, y - 0.05, z + 0.05), (x, -rear, z + 0.4), 0.02, "steel.white", sides=5)
        m.tube((-0.6, y - 0.06, z + 0.42), (0.6, y - 0.06, z + 0.42), 0.025, "steel.white", sides=5)
    return m


def railing(m, points, key="steel.white"):
    """Along the edge of the gallery: posts, a rail and four bars below it."""
    z = GALLERY
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        long = math.dist((ax, ay), (bx, by))
        n = max(1, round(long / 1.6))
        for i in range(n):
            x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
            m.box(x - 0.02, y - 0.02, z, x + 0.02, y + 0.02, z + 1.08, key, "top bottom")
        for h, r in ((1.1, 0.028), (0.88, 0.011), (0.66, 0.011), (0.44, 0.011), (0.22, 0.011)):
            m.tube((ax, ay, z + h), (bx, by, z + h), r, key)
        lo, hi = (min(ax, bx) - 0.04, min(ay, by) - 0.04), (max(ax, bx) + 0.04, max(ay, by) + 0.04)
        m.solid(*lo, z, *hi, z + 1.2)


@module("arena.frame")
def arena_frame():
    """Columns and trusses, the gallery, windows and doorways."""
    m = Module("arena.frame")
    _, _, w, d = PLAN["arena"]
    e, middle = w - 0.02, w / 2
    for y in BAYS[1:-1]:
        for x0, x1, skip in ((SKIN, 0.36, "west"), (e - 0.28, e, "east")):
            m.box(x0, y - 0.14, 0, x1, y + 0.14, EAVE - 0.1, "steel.white", skip + " bottom top", solid=True, turn=True)
        low, slope = EAVE - 0.55, (RIDGE - EAVE) / (middle - SKIN)
        top = lambda x: RIDGE - 0.12 - abs(x - middle) * slope
        for x0, x1 in ((SKIN + 0.02, middle), (middle, e - 0.02)):
            bar(m, (x0, y, top(x0)), (x1, y, top(x1)), 0.16, 0.14, "steel.white")
        bar(m, (0.3, y, low), (e - 0.3, y, low), 0.16, 0.14, "steel.white")
        n = 8
        at = [0.3 + (w - 0.62) * i / n for i in range(n + 1)]
        for i in range(1, n):
            bar(m, (at[i], y, low), (at[i], y, top(at[i])), 0.07, 0.07, "steel.white")
            to = at[i - 1] if i <= n // 2 else at[i + 1]
            bar(m, (at[i], y, low + 0.03), (to, y, top(to) - 0.05), 0.07, 0.07, "steel.white")
    # purlins from truss to truss
    for i in range(1, 6):
        for x in (middle * i / 6, w - middle * i / 6):
            z = RIDGE - 0.04 - abs(x - middle) * (RIDGE - EAVE) / (middle - SKIN)
            bar(m, (x, SKIN, z), (x, d - SKIN, z), 0.06, 0.08, "steel.white")
    # the gallery, on brackets
    z = GALLERY
    for x0, y0, x1, y1, skip in (
        (SKIN, SKIN, DEEP, d - SKIN, "west north south"), (e - DEEP + SKIN, SKIN, e, d - SKIN, "east north south"), (DEEP, SKIN, e - DEEP + SKIN, DEEP, "east west south"),
    ):
        m.box(x0, y0, z - 0.16, x1, y1, z - 0.003, "plaster", skip + " top")
        level(m, "floor.vinyl", x0, y0, x1, y1, z)
        m.solid(x0, y0, z - 0.16, x1, y1, z)
    for y in BAYS[1:-1]:
        for a, b in ((0.3, DEEP - 0.05), (e - 0.3, e - DEEP + SKIN + 0.05)):
            bar(m, (a, y, z - 0.75), (b, y, z - 0.2), 0.09, 0.09, "steel.white")
    inner = DEEP - 0.04
    railing(m, [(inner, d - 0.12), (inner, inner), (e - inner + SKIN, inner), (e - inner + SKIN, d - 0.12)])
    # windows; from the hall one sees frames, from outside the sky in them
    for hole in HIGH:
        glazed(m, "x", -0.08, -1, hole, 5, 5.55)
        glazed(m, "x", w + 0.08, 1, hole, 5, 5.55)
        for x0, x1 in ((SKIN, SKIN + 0.05), (e - 0.05, e)):
            m.box(x0, hole[0] - 0.1, hole[2] - 0.05, x1, hole[1] + 0.1, hole[2], "wood", "west" if x0 < 1 else "east", turn=True)
    for hole in VENTS:
        glazed(m, "x", w + 0.1, 1, hole, 3, glass="glass.frost")
        for i in range(4):
            z1 = hole[2] + 0.09 + 0.09 * i
            m.tube((e - 0.03, hole[0] - 0.06, z1), (e - 0.03, hole[1] + 0.06, z1), 0.011, "alu")
        for y in (hole[0] - 0.06, (hole[0] + hole[1]) / 2, hole[1] + 0.06):
            m.box(e - 0.045, y - 0.015, hole[2], e, y + 0.015, hole[3], "alu", "east")
    # frames around the doors, on this side of the wall
    for a, b in TO_ANNEX.values():
        swing_frame(m, "x", 0.0, a, b, DOOR)
    swing_frame(m, "x", 0.0, *TO_HALL[:2], DOOR)
    swing_frame(m, "x", w, *ESCAPE[:2], DOOR, 0.2)
    swing_frame(m, "y", 0.0, *TO_ENTRANCE[:2], DOOR)
    for hole in TO_WINGS:
        swing_frame(m, "y", d, *hole[:2], DOOR)
    a, b, _, top = TO_STORE
    for x in (a - 0.09, b):
        m.box(x, SKIN + LIP, 0, x + 0.09, SKIN + 0.05, top + 0.09, "steel", "south bottom", turn=True)
    m.box(a - 1.9, SKIN + LIP, top, b + 1.9, SKIN + 0.09, top + 0.09, "steel", "south")
    m.box(a, -SKIN, 0, b, SKIN, 0.004, "steel", "bottom")
    # the border of the stage's mouth
    a, b, high = MOUTH
    y = d - SKIN
    for x0, x1, z0, z1 in ((a - 0.18, a, STAGE, high + 0.18), (b, b + 0.18, STAGE, high + 0.18), (a, b, high, high + 0.18)):
        m.box(x0, y - 0.05, z0, x1, y, z1, "wood.dark", "north", turn=x1 - x0 < 1)
    return m


def named(m, text, plane, at, facing, middle, z, high=0.16, ink=(0.08, 0.08, 0.09), back=(0.91, 0.91, 0.88)):
    """A plate on a wall with a few letters on it."""
    wide = max(0.4, high * 0.95 * len(text) + 0.12)
    face = letters(text, wide, high, high * 0.72, ink, back)
    part = Module("plate")
    part.box(-wide / 2, -0.012, z, wide / 2, 0, z + high, "steel.white", "north")
    plate(part, face, -wide / 2, z, wide / 2, z + high, ("south", -0.0145))
    quarter = {("y", -1): 0, ("x", 1): 1, ("y", 1): 2, ("x", -1): 3}[plane, facing]
    x, y = (at, middle) if plane == "x" else (middle, at)
    put(m, part, x, y, quarter)


SONG = """青葉台高等学校 校歌

一  青葉の丘に 朝日さし
    学びの窓に 風かおる
    友よ集いて 手をとりて
    あすを開かん われらの道

二  緑の谷に 川の声
    鍛えし腕に 汗ひかる
    友よ励みて 胸はりて
    夢を描かん われらの空"""


@module("arena.fit")
def arena_fit():
    """What hangs, stands and lies in the hall."""
    m = Module("arena.fit")
    _, _, w, d = PLAN["arena"]
    e, pick = w - 0.02, random.Random(83)
    # goals: at the south end on the gallery, at the north end from the roof, four at the sides
    put(m, hoop(3.575 - DEEP), 13.0, 3.575, 0)
    put(m, hoop(0, EAVE - 0.6), 13.0, 28.425, 2)
    for y in (8.0, 24.0):
        put(m, hoop(0.8), DEEP + 0.8, y, 3)
        put(m, hoop(0.8), e - DEEP + SKIN - 0.8, y, 1)
    # curtains gathered between the windows of the gallery
    for a, b in zip(BAYS, BAYS[1:]):
        for y0, y1 in ((a + 0.2, a + 0.75), (b - 0.75, b - 0.2)):
            folds(m, (SKIN + 0.14, y1), (SKIN + 0.14, y0), 4.55, 7.35, "curtain.gym", pick, 0.11, 0.045)
            folds(m, (e - 0.14, y0), (e - 0.14, y1), 4.55, 7.35, "curtain.gym", pick, 0.11, 0.045)
    for x in (SKIN + 0.14, e - 0.14):
        m.tube((x, SKIN, 7.37), (x, d - SKIN, 7.37), 0.015, "alu")
    # beside the stage: the school's song and its motto, loudspeakers, a clock behind bars
    y = d - SKIN
    face = letters(SONG, 2.5, 1.9, 0.125, (0.1, 0.09, 0.08), (0.86, 0.79, 0.66), 0.6, "song")
    m.box(22.0, y - 0.03, 3.15, 24.6, y, 5.15, "wood.dark", "north")
    plate(m, face, 22.05, 3.2, 24.55, 5.1, ("south", y - 0.0325))
    face = letters("自主創造", 2.3, 0.66, 0.5, (0.1, 0.09, 0.08), (0.88, 0.85, 0.77), 0.8)
    m.box(1.45, y - 0.03, 3.65, 3.85, y, 4.41, "wood.dark", "north")
    plate(m, face, 1.5, 3.7, 3.8, 4.36, ("south", y - 0.0325))
    face = letters("県立青葉台高等学校", 5.0, 0.6, 0.46, (0.86, 0.74, 0.42), (0.2, 0.1, 0.11), 0.8)
    m.box(10.45, y - 0.06, 6.55, 15.55, y, 7.25, "curtain.wine", "north")
    plate(m, face, 10.5, 6.6, 15.5, 7.2, ("south", y - 0.0625))
    speaker = Module("speaker")
    loudspeaker(speaker, 0, 0, 0, 1)
    for x in (4.4, 21.6):
        lifted = Module("speaker")
        lifted.adopt(speaker, lambda p: (p[0], p[1], p[2] + 5.1), lambda n: n)
        put(m, lifted, x, y, 3)
    clock = Module("clock")
    wall_clock(clock, 0, 0, 5.75, 0.3)
    for k in range(-2, 3):
        s = 0.14 * k
        long = math.sqrt(max(0.0, 0.36**2 - s * s))
        clock.tube((0.1, s, 5.75 - long), (0.1, s, 5.75 + long), 0.005, "steel")
    for z in (5.39, 6.11):
        clock.tube((0.0, 0, z), (0.1, 0, z), 0.008, "steel")
    put(m, clock, 13.0, SKIN, 1)
    # banners the clubs hang from the gallery
    for text, y, key in (("一球入魂", 5.6, (0.55, 0.1, 0.1)), ("文武両道", 13.4, (0.1, 0.17, 0.36)), ("努力は裏切らない", 21.3, (0.1, 0.32, 0.2))):
        long, high = 3.2, 0.62
        face = letters(text, long, high, 0.42 if len(text) < 5 else 0.34, (0.94, 0.92, 0.86), key, 0.85)
        x, z = e - DEEP + SKIN - 0.02, GALLERY + 0.3
        c = [(x, y + long, z), (x, y, z), (x, y, z + high), (x, y + long, z + high)]
        m._face(face, c, [(0, 0), (1, 0), (1, 1), (0, 1)])
    # names above the doors, and what one must know
    for name, text in (("men", "男子更衣室"), ("women", "女子更衣室"), ("club-1", "バスケットボール部"), ("club-2", "バレーボール部")):
        a, b = TO_ANNEX[name]
        ink = {"men": (0.13, 0.3, 0.58), "women": (0.76, 0.22, 0.27)}.get(name, (0.08, 0.08, 0.09))
        named(m, text, "x", SKIN, 1, (a + b) / 2, DOOR + 0.16, 0.18, ink)
    named(m, "渡り廊下", "x", SKIN, 1, sum(TO_HALL[:2]) / 2, DOOR + 0.16, 0.18)
    named(m, "玄関", "y", SKIN, 1, sum(TO_ENTRANCE[:2]) / 2, DOOR + 0.16, 0.18)
    named(m, "体育倉庫", "y", SKIN, 1, sum(TO_STORE[:2]) / 2, 2.72, 0.2)
    for a, b, *_ in TO_WINGS:
        named(m, "舞台袖", "y", d - SKIN, -1, (a + b) / 2, DOOR + 0.16, 0.18)
    # the way out: a green lamp above it
    face = letters("非常口", 0.62, 0.22, 0.17, (0.95, 0.97, 0.95), (0.05, 0.42, 0.24), 0.4)
    lamp = Module("exit")
    lamp.box(-0.33, -0.06, DOOR + 0.15, 0.33, 0, DOOR + 0.41, "steel.white", "north")
    plate(lamp, face, -0.31, DOOR + 0.17, 0.31, DOOR + 0.39, ("south", -0.0625))
    put(m, lamp, e, sum(ESCAPE[:2]) / 2, 3)
    notice_board(m, SKIN, 10.95, 13.7, 1.0, 1.95, 1, [("club", 0.42, 0.59), ("news", 0.42, 0.59), ("council", 0.42, 0.59), ("notice.heat", 0.42, 0.59), ("festival", 0.42, 0.59)], pick)
    # balls in their cart, some that were left lying, the score board, mops, a bench of chairs
    cart = Module("cart")
    for x in (-0.55, 0.55):
        for yy in (-0.35, 0.35):
            cart.tube((x, yy, 0.1), (x, yy, 0.95), 0.016, "steel")
            cart.rod((x - 0.015, yy, 0.05), "x", 0.03, 0.05, "black", 8)
    for z in (0.18, 0.56, 0.95):
        for a, b in (((-0.55, -0.35), (0.55, -0.35)), ((0.55, -0.35), (0.55, 0.35)), ((0.55, 0.35), (-0.55, 0.35)), ((-0.55, 0.35), (-0.55, -0.35))):
            cart.tube((*a, z), (*b, z), 0.012, "steel")
    cart.box(-0.55, -0.35, 0.16, 0.55, 0.35, 0.18, "steel")
    for level_, count in ((0, 8), (1, 8), (2, 5)):
        for i in range(count):
            ball(cart, -0.4 + 0.265 * (i % 4) + pick.uniform(-0.02, 0.02), (-0.18 if i < 4 else 0.17) + pick.uniform(-0.02, 0.02), 0.122, "ball.orange", 0.305 + 0.235 * level_, level_ == 2)
    cart.solid(-0.58, -0.38, 0, 0.58, 0.38, 1.0)
    put(m, cart, 10.0, 0.75, 0)
    for x, yy in ((9.1, 1.9), (17.8, 9.4), (4.0, 19.2)):
        ball(m, x, yy, 0.122, "ball.orange")
    ball(m, 20.6, 21.7, 0.105, "ball.volley")
    score = Module("score")
    score.box(-0.6, -0.02, 0.75, 0.6, 0.02, 1.55, "steel.white")
    for side, at in (("south", -0.0225), ("north", 0.0225)):
        for x, text in ((-0.34, "24"), (0.34, "17")):
            plate(score, letters(text, 0.42, 0.5, 0.42, (0.93, 0.93, 0.9), (0.1, 0.1, 0.11)), x - 0.21, 0.95, x + 0.21, 1.45, (side, at))
    for x in (-0.55, 0.55):
        score.tube((x, 0, 0.05), (x, 0, 0.76), 0.018, "steel")
        score.tube((x, -0.28, 0.05), (x, 0.28, 0.05), 0.018, "steel")
    score.solid(-0.6, -0.25, 0, 0.6, 0.25, 1.55)
    put(m, score, e - 0.75, 15.1, 1)
    for i in range(3):
        x, yy = e - 0.16, 21.75 + 0.26 * i
        m.tube((x, yy, 0.04), (e - 0.03, yy, 1.45), 0.012, "wood")
        m.box(x - 0.1, yy - 0.11, 0.0, x + 0.04, yy + 0.11, 0.07, ("cloth.navy", "cloth.red", "cloth.grey")[i], "bottom")
    for i in range(6):
        folding_chair(m, 24.9, 10.95 + 0.52 * i, 180 + pick.uniform(-5, 5))
    # a fire extinguisher in its stand
    for x, yy in ((0.32, 6.4), (e - 0.3, 17.4)):
        m.rod((x, yy, 0.02), "z", 0.42, 0.08, "red", 14)
        m.cone((x, yy, 0.44), 0.09, 0.08, "red", 14)
        m.box(x - 0.015, yy - 0.08, 0.52, x + 0.015, yy + 0.05, 0.54, "steel")
        m.solid(x - 0.1, yy - 0.1, 0, x + 0.1, yy + 0.1, 0.55)
    return m


def high_bays(name, places, z, r, lit):
    """Round lamps on stems; the glow is a module of its own, shown while they are on."""
    m = Module(name)
    m.eyes = ((-60.0, -60.0, -8.0), (60.0, 60.0, z - 0.6))
    for x, y in places:
        if not lit:
            m.tube((x, y, z + 0.25), (x, y, z + 0.9), 0.012, "steel")
            m.rod((x, y, z + 0.08), "z", 0.17, 0.09, "steel.white", 10)
            ring = [(math.cos(2 * math.pi * i / 14), math.sin(2 * math.pi * i / 14)) for i in range(15)]
            for a, b in zip(ring, ring[1:]):
                m._face("steel.white", [(x + a[0] * r, y + a[1] * r, z), (x + b[0] * r, y + b[1] * r, z), (x + b[0] * 0.09, y + b[1] * 0.09, z + 0.14), (x + a[0] * 0.09, y + a[1] * 0.09, z + 0.14)], [(0, 0), (0.1, 0), (0.1, 0.2), (0, 0.2)])
        at = z + (0.0 if lit else 0.004)
        disc = [(x + r * 0.93 * math.cos(-2 * math.pi * i / 14), y + r * 0.93 * math.sin(-2 * math.pi * i / 14), at) for i in range(14)]
        m._face("tube.on" if lit else "tube.off", disc, [p[:2] for p in disc])
    return m


ARENA_LAMPS = [(x, y) for x in (4.6, 10.2, 15.8, 21.4) for y in (2.67, 8.0, 13.33, 18.67, 24.0, 29.33)]
MODULES_OF_LAMPS = {
    "arena.lamps": (ARENA_LAMPS, 7.45, 0.27),
    "stage.lamps": ([(x, y) for x in (6.5, 9.75, 13.0, 16.25, 19.5) for y in (1.3, 3.4)] + [(2.6, 4.4), (23.4, 4.4)], 5.75, 0.16),
}
for _name, (_places, _z, _r) in MODULES_OF_LAMPS.items():
    module(_name)(lambda n=_name, p=_places, z=_z, r=_r: high_bays(n, p, z, r, False))
    module(_name + ".lit")(lambda n=_name + ".lit", p=_places, z=_z, r=_r: high_bays(n, p, z, r, True))


# --- the stage ----------------------------------------------------------------------------------


@module("stage.shell")
def stage_shell():
    """One metre up, with a wing on either side that steps lead to from a door in the hall."""
    m = Module("stage.shell")
    _, _, w, d = PLAN["stage"]
    e, a, b, high = w - 0.02, MOUTH[0], MOUTH[1], MOUTH[2]
    top, z = 7.2, STAGE
    # The boards; before the doors to the wings the floor of the hall goes on.
    pits = [(1.3, 2.8), (23.2, 24.7)]
    deep = 1.3 + 6 * 0.28
    xs = [SKIN, pits[0][0], pits[0][1], pits[1][0], pits[1][1], e]
    for i, (x0, x1) in enumerate(zip(xs, xs[1:])):
        y0 = deep if i in (1, 3) else (0.0 if i == 2 else SKIN)
        level(m, "floor.pale", x0, y0, x1, d, z)
        m.solid(x0, y0 if i in (1, 3) else -0.1 if i == 2 else 0.0, 0, x1, d, z)
        if i in (1, 3):
            level(m, "floor.pale", x0, 0, x1, deep, 0)
            m.solid(x0, 0, -0.2, x1, 1.3, 0)
            _flat(m, "wood", "x", x0, 1, 0, deep, 0, z)
            _flat(m, "wood", "x", x1, -1, 0, deep, 0, z)
            _flat(m, "wood", "y", deep, -1, x0, x1, 0, z)
    # its front, with the hatches behind which the carts with the chairs stand
    m.box(a, -SKIN - 0.06, z - 0.05, b, 0.0, z, "wood.dark", "north bottom")
    n = 8
    for i in range(n):
        x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        m.box(x0 + 0.012, -SKIN - 0.03, 0.06, x1 - 0.012, -SKIN, z - 0.06, "panel.wood", "north")
        for x in (x0 + 0.35, x1 - 0.45):
            m.box(x, -SKIN - 0.034, 0.62, x + 0.1, -SKIN - 0.03, 0.66, "black", "north")
    m.box(a, -SKIN, 0, b, 0, z - 0.05, "wood.dark", "north bottom top")
    # walls, and the ceiling out of sight above
    bands = ((99.0, "plaster"),)
    wall(m, "x", SKIN, 0.0, SKIN, d - 0.02, 0, top, (), bands)
    wall(m, "x", e, w, SKIN, d - 0.02, 0, top, (), bands)
    wall(m, "y", d - 0.02, d, SKIN, e, 0, top, (), bands)
    wall(m, "y", SKIN, 0.0, SKIN, e, 0, top, [*TO_WINGS, (a, b, 0.0, high)], bands, solid=False)
    level(m, "curtain.black", SKIN, SKIN, e, d, top, up=False)
    # steps up to the wings
    for x0, x1 in pits:
        for i in range(6):
            y, h = 1.3 + 0.28 * i, STAGE * (i + 1) / 6
            m.box(x0 + 0.02, y, 0, x1 - 0.02, deep, h, "wood", "bottom north east west")
            m.box(x0 + 0.05, y - 0.003, h - 0.02, x1 - 0.05, y + 0.04, h + 0.004, "grip", "bottom")
        m.ramp(x0, x1, (1.3 - 0.28, 0.0), (deep, STAGE))
        for x in (x0, x1):
            m.tube((x, deep + 0.05, z), (x, deep + 0.05, z + 0.9), 0.018, "steel.white")
            m.tube((x, SKIN + 0.05, z), (x, SKIN + 0.05, z + 0.9), 0.018, "steel.white")
            m.tube((x, SKIN + 0.05, z + 0.9), (x, deep + 0.05, z + 0.9), 0.02, "steel.white")
            m.tube((x, SKIN + 0.05, z + 0.45), (x, deep + 0.05, z + 0.45), 0.012, "steel.white")
            m.solid(x - 0.03, 0, z, x + 0.03, deep, z + 1.0)
    # The walls between the stage and its wings end before its front.
    for x0, x1 in ((a - 0.6, a - 0.5), (b + 0.5, b + 0.6)):
        m.box(x0, 4.6, z, x1, d - 0.02, top, "curtain.black", "north top bottom", solid=True)
    return m


def drapery(m, x0, x1, y, z0, z1, key, pick, step=0.16, deep=0.07):
    """A heavy curtain along x, seen from both sides."""
    folds(m, (x0, y), (x1, y), z0, z1, key, pick, step, deep)


@module("stage.fit")
def stage_fit():
    """Curtains, the lectern, what was left from the last play in the wings."""
    m = Module("stage.fit")
    _, _, w, d = PLAN["stage"]
    a, b, high = MOUTH
    z, pick = STAGE, random.Random(89)
    # drawn aside, and a valance with a fringe
    drapery(m, a - 0.25, a + 1.7, 0.32, z + 0.03, high + 0.4, "curtain.wine", pick, 0.13, 0.1)
    drapery(m, b - 1.7, b + 0.25, 0.32, z + 0.03, high + 0.4, "curtain.wine", pick, 0.13, 0.1)
    drapery(m, a - 0.1, b + 0.1, 0.16, high - 0.85, high + 0.3, "curtain.wine", pick, 0.2, 0.06)
    m.box(a - 0.1, 0.075, high - 0.93, b + 0.1, 0.085, high - 0.83, "curtain.gold", "north")
    # legs that hide the wings, and the back
    for y in (2.2, 4.3):
        drapery(m, a - 0.3, a + 0.75, y, z + 0.03, high + 0.8, "curtain.black", pick)
        drapery(m, b - 0.75, b + 0.3, y, z + 0.03, high + 0.8, "curtain.black", pick)
        drapery(m, a, b, y - 0.1, high - 0.35, high + 0.8, "curtain.black", pick, 0.3, 0.05)
    drapery(m, a - 0.4, b + 0.4, d - 0.45, z + 0.03, high + 0.8, "curtain.grey", pick, 0.24, 0.07)
    # the flag of the school
    m._face("flag", [(9.7, d - 0.62, 3.7), (11.9, d - 0.62, 3.7), (11.9, d - 0.62, 5.2), (9.7, d - 0.62, 5.2)], [(0, 0), (2.2, 0), (2.2, 1.5), (0, 1.5)])
    m.tube((9.6, d - 0.62, 5.22), (12.0, d - 0.62, 5.22), 0.015, "wood")
    crest = letters("青葉", 0.8, 0.8, 0.36, (0.88, 0.8, 0.5), (0.055, 0.155, 0.26), 0.8)
    plate(m, crest, 10.4, 4.05, 11.2, 4.85, ("south", d - 0.6235))
    # where the headmaster speaks: a lectern with a cloth and a microphone, a vase
    desk = Module("desk")
    desk.box(-0.55, -0.32, 0, 0.55, 0.32, 1.0, "wood.red", "bottom", solid=True, turn=True)
    desk.slab(-0.62, -0.37, 1.0, 0.62, 0.37, 1.04, "wood.red", 0.02)
    for x in (-0.36, 0.36):
        desk.box(x - 0.13, -0.33, 0.16, x + 0.13, -0.32, 0.86, "wood.dark", "north", turn=True)
    desk.tube((0.1, 0.0, 1.04), (0.1, -0.05, 1.3), 0.007, "black")
    desk.tube((0.1, -0.05, 1.3), (0.1, 0.06, 1.38), 0.016, "black", sides=6)
    desk.tube((0.1, 0.02, 1.04), (0.1, 0.02, 1.055), 0.06, "black", sides=10)
    raised = Module("desk")
    raised.adopt(desk, lambda p: (p[0], p[1], p[2] + z), lambda n: n)
    put(m, raised, 13.0, 1.75, 0)
    m.solid(12.4, 1.4, z, 13.6, 2.1, z + 1.05)
    # an upright piano under its cloth in the west, stacked chairs in the wings
    x, y = 7.4, 4.9
    m.box(x - 0.75, y - 0.3, z + 0.02, x + 0.75, y + 0.3, z + 1.22, "lacquer", "bottom")
    m.solid(x - 0.75, y - 0.62, z, x + 0.75, y + 0.3, z + 1.25)
    m.box(x - 0.75, y - 0.58, z + 0.58, x + 0.75, y - 0.3, z + 0.76, "lacquer", "north")
    for s in (-0.7, 0.62):
        m.box(x + s, y - 0.58, z, x + s + 0.08, y - 0.5, z + 0.58, "lacquer", "bottom top")
    m.slab(x - 0.78, y - 0.33, z + 1.22, x + 0.78, y + 0.33, z + 1.25, "cloth.red", 0.02)
    m.box(x - 0.78, y - 0.335, z + 0.98, x + 0.78, y - 0.325, z + 1.22, "cloth.red", "north")
    m.box(x - 0.32, y - 1.2, z + 0.44, x + 0.32, y - 0.88, z + 0.5, "leather", "")
    for dx in (-0.28, 0.24):
        for dy in (-1.17, -0.94):
            m.box(x + dx, y + dy, z, x + dx + 0.04, y + dy + 0.04, z + 0.44, "lacquer", "bottom top")
    for i in range(7):
        put_up(m, 24.95, 3.45 + 0.11 * i, z)
    m.solid(24.6, 3.3, z, 25.4, 4.35, z + 1.0)
    # painted scenery against the wall, a ladder, a box of ropes
    for i, key in enumerate(("cloth.navy", "felt", "cardboard")):
        x0 = 0.35 + 0.06 * i
        m.box(x0, 3.4 + 0.12 * i, z, x0 + 0.03, 5.6 + 0.1 * i, z + 2.1 - 0.15 * i, key, "bottom")
        for yy in (3.6, 5.2):
            m.box(x0 - 0.03, yy, z, x0, yy + 0.05, z + 1.9 - 0.15 * i, "wood", "bottom east", turn=True)
    m.solid(0.3, 3.4, z, 0.55, 5.8, z + 2.1)
    for x in (4.05, 4.35):
        m.tube((x, d - 0.7, z), (x, d - 0.12, z + 3.2), 0.022, "alu")
    for i in range(10):
        t = 0.08 + 0.09 * i
        m.tube((4.05, d - 0.7 + 0.58 * t, z + 3.2 * t), (4.35, d - 0.7 + 0.58 * t, z + 3.2 * t), 0.014, "alu")
    m.box(22.2, 5.9, z, 23.1, 6.5, z + 0.55, "cardboard", "bottom", solid=True)
    # the ropes and switches for the curtain
    m.box(4.82, SKIN, z + 1.0, 4.95, SKIN + 0.12, z + 1.5, "steel.white", "south")
    for i in range(3):
        m.rod((4.885, SKIN + 0.12, z + 1.12 + 0.12 * i), "y", 0.012, 0.018, ("red", "paint.green", "black")[i], 8)
    return m


def put_up(m, x, y, z):
    """A folded steel chair that leans against the next."""
    part = Module("folded")
    part.box(-0.22, -0.02, 0.3, 0.22, 0.02, 0.62, "cloth.grey")
    part.box(-0.2, -0.015, 0.72, 0.2, 0.015, 0.92, "cloth.grey")
    for s in (-0.23, 0.23):
        part.tube((s, 0, 0), (s, 0, 0.95), 0.011, "steel")
    lifted = Module("folded")
    lifted.adopt(part, lambda p: (p[0], p[1] + 0.12 * p[2], p[2] + z), lambda n: n)
    put(m, lifted, x, y, 0)
