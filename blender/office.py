"""Rooms of one bay with a door: the store for teaching material and the pupils' council."""
import math
import random

from parts import BAY, CEILING, DEPTH, OPENING, STOREY, letters, module, shell_walls, window
from shapes import Module, _turner

EAST, WEST = BAY - 0.08, 0.08


@module("small.shell")
def small_shell():
    """Its sliding door has two leaves, like the western one of a classroom."""
    m = Module("small.shell")
    y0, y1, top = DEPTH - 0.08, DEPTH + 0.08, 2.86
    m.box(0, 0, -0.2, BAY, y1, 0, "floor.vinyl", "south north east west", solid=True)
    m.box(0, 0, CEILING, BAY, y0, CEILING + 0.05, "ceiling.board", "top east west")
    shell_walls(m, BAY)
    a, b = 0.42, 2.22
    for x0, x1 in ((0, a), (b, b + 0.2), (BAY - 0.3, BAY)):
        m.box(x0, y0, 0, x1, y1, top, "plaster", "bottom", solid=True)
    m.box(b + 0.2, y0, 0, BAY - 0.3, y1, OPENING, "plaster", "bottom", solid=True)
    m.box(0, y0, top, BAY, y1, STOREY, "plaster", "top", solid=True)
    window(m, b + 0.2, BAY - 0.3, OPENING, top, DEPTH, 2, frame="wood", depth=0.12)
    m.solid(b + 0.2, DEPTH - 0.05, OPENING, BAY - 0.3, DEPTH + 0.05, top)
    m.box(a, y0 - 0.01, OPENING, b, y1 + 0.01, OPENING + 0.06, "wood")
    window(m, a, b, OPENING + 0.06, top, DEPTH, 2, frame="wood", depth=0.12)
    m.solid(a, DEPTH - 0.05, OPENING, b, DEPTH + 0.05, top)
    for x in (a - 0.04, b - 0.012):
        m.box(x, y0 - 0.01, 0, x + 0.052, y1 + 0.01, OPENING, "wood", "bottom", turn=True)
    m.box(a, DEPTH - 0.05, 0, b, DEPTH + 0.05, 0.006, "alu", "bottom")
    for x0, x1 in ((WEST, WEST + 0.012), (EAST - 0.012, EAST)):
        m.box(x0, 0.015, 0, x1, y0, 0.09, "rubber", "bottom")
    # blinds, half let down
    m.box(0.14, 0.09, 2.62, BAY - 0.14, 0.15, 2.68, "steel.white")
    m.box(0.16, 0.115, 2.05, BAY - 0.16, 0.12, 2.62, "curtain", "top")
    m.box(0.16, 0.108, 2.03, BAY - 0.16, 0.127, 2.05, "alu")
    return m


LABELS = ("理科教材", "地理 掛図", "平成30年度", "文化祭 備品", "英語 カード")


def box(m, x0, x1, y, z, pick, high):
    """Something somebody put on a shelf between `x0` and `x1`; how wide it is."""
    what, front = pick.random(), x0 if x0 > 2 else x1
    looks = "west" if x0 > 2 else "east"
    deep = lambda a, b: sorted((front + (a if x0 > 2 else -a), front + (b if x0 > 2 else -b)))
    if what < 0.55:
        w, h = pick.uniform(0.28, 0.5), min(high - 0.04, pick.uniform(0.18, 0.36))
        a, b = deep(pick.uniform(0.02, 0.06), 0.38)
        turn = (pick.uniform(-4, 4), (a + b) / 2, y + w / 2)
        m.box(a, y, z, b, y + w, z + h, "cardboard", "bottom", yaw=turn)
        m.box(a - 0.001, y + w / 2 - 0.025, z + h, b + 0.001, y + w / 2 + 0.025, z + h + 0.002, "paper", "bottom", yaw=turn)
        edge = a - 0.0025 if x0 > 2 else b + 0.0005
        # a label that says what is in it
        text = pick.choice(LABELS)
        long, tall = min(0.2, w - 0.1), min(0.2, w - 0.1) * 0.4
        m.box(edge, y + 0.05, z + h * 0.35, edge + 0.002, y + 0.05 + long, z + h * 0.35 + tall, "paper", yaw=turn)
        at, rows = _turner(turn), ((0, 0), (1, 0), (1, 1), (0, 1))
        face, x = letters(text, 0.2, 0.08, 0.033, (0.12, 0.14, 0.3), (0.93, 0.92, 0.87), 0.9), edge - 0.003 if x0 > 2 else edge + 0.005
        side = [(1 - u if x0 > 2 else u, v) for u, v in rows]
        m._face(face, [(*at(x, y + 0.05 + long * u), z + h * 0.35 + tall * v) for u, v in side], rows)
        return w + 0.05
    if what < 0.8:
        w = pick.uniform(0.4, 0.62)
        h = min(high - 0.03, 0.23)
        m.print(pick.choice(("books", "books2", "books3")), (deep(0.05, 0.05)[0], y + w / 2, z), w, looks, h, part=(0.0, w / 0.65))
        a, b = deep(0.052, 0.25)
        m.box(a, y, z, b, y + w, z + h * 0.8, "paper", "bottom")
        return w + 0.04
    w = pick.uniform(0.3, 0.4)
    a, b = deep(0.03, 0.36)
    m.slab(a, y, z, b, y + w, z + min(high - 0.05, 0.16), pick.choice(("bin.blue", "paint.green", "steel.white", "cloth.grey")), 0.03)
    return w + 0.06


def rack(m, x0, x1, y0, y1, levels, pick):
    """Steel shelves, 0.45 m deep, with what schools keep."""
    for y in [y0 + (y1 - y0) * i / max(1, round((y1 - y0) / 1.5)) for i in range(max(1, round((y1 - y0) / 1.5)) + 1)]:
        for x in (x0, x1 - 0.035):
            m.box(x, min(y, y1 - 0.035), 0, x + 0.035, min(y, y1 - 0.035) + 0.035, levels[-1] + 0.35, "steel", "bottom")
    for i, z in enumerate(levels):
        m.box(x0 + 0.004, y0, z - 0.03, x1 - 0.004, y1, z, "steel")
        y, high = y0 + 0.08, (levels[i + 1] - z - 0.03) if i + 1 < len(levels) else 0.5
        while y < y1 - 0.66:
            y += box(m, x0, x1, y, z, pick, high) if pick.random() < 0.85 else 0.35
    m.solid(x0, y0, 0, x1, y1, levels[-1] + 0.35)


@module("store.fit")
def store_fit():
    """Shelves on both sides, a globe, maps on rollers, stacked chairs, a screen on a stand."""
    m = Module("store.fit")
    pick = random.Random(41)
    rack(m, WEST + 0.02, WEST + 0.47, 0.35, 5.3, (0.12, 0.6, 1.08, 1.56), pick)
    rack(m, EAST - 0.47, EAST - 0.02, 0.35, 3.85, (0.12, 0.6, 1.08, 1.56), pick)
    # a low cupboard at the window with a globe and plaster solids
    m.box(1.3, 0.12, 0, 3.1, 0.55, 0.74, "wood", "bottom south", solid=True)
    m.box(1.27, 0.1, 0.74, 3.13, 0.58, 0.765, "wood.dark", "south")
    m.box(2.196, 0.55, 0.04, 2.204, 0.553, 0.72, "black", "south top bottom")
    z = 0.765
    m.rod((1.65, 0.34, z), "z", 0.02, 0.11, "wood.dark", 16)
    m.rod((1.65, 0.34, z), "z", 0.1, 0.012, "alu", 8)
    m.ball((1.65, 0.34, z + 0.25), 0.16, "globe", 18, 10)
    m.cone((2.35, 0.32, z), 0.26, 0.11, "plaster", 20)
    m.rod((2.7, 0.34, z), "z", 0.2, 0.09, "plaster", 6)
    # maps standing in a crate
    x, y = EAST - 0.42, 4.05
    m.box(x, y, 0, x + 0.4, y + 0.5, 0.45, "cardboard", "bottom", solid=True)
    m.box(x + 0.012, y + 0.012, 0.45, x + 0.388, y + 0.488, 0.452, "black", "bottom north south east west")
    for _ in range(7):
        px, py = x + pick.uniform(0.06, 0.34), y + pick.uniform(0.07, 0.43)
        tip = (px + pick.uniform(-0.05, 0.05), py + pick.uniform(-0.05, 0.05), pick.uniform(1.15, 1.6))
        m.tube((px, py, 0.4), tip, 0.026, pick.choice(("paper", "paper", "curtain", "cloth.navy")), sides=6)
    # chairs in a stack
    x, y = EAST - 0.55, 4.95
    for i in range(5):
        lift, off = 0.105 * i, 0.012 * i
        m.slab(x + off, y, 0.41 + lift, x + 0.38 + off, y + 0.38, 0.43 + lift, "desk", 0.045)
        m.back(x + 0.355 + off, y + 0.01, y + 0.37, 0.6 + lift, 0.79 + lift, 0.022, 0.011, "chair.back")
        for dy in (0.03, 0.35):
            m.tube((x + 0.03 + off, y + dy, 0.02 + lift), (x + 0.03 + off, y + dy, 0.41 + lift), 0.0105, "steel")
            m.tube((x + 0.33 + off, y + dy, 0.02 + lift), (x + 0.352 + off, y + dy, 0.77 + lift), 0.0105, "steel")
    m.solid(x, y, 0, x + 0.45, y + 0.38, 1.25)
    # a rolled-up screen on its stand in the corner by the door
    x, y = EAST - 0.3, 6.6
    m.tube((x, y, 0.0), (x, y, 1.75), 0.018, "black")
    m.box(x - 0.05, y - 0.045, 0.3, x + 0.05, y + 0.045, 1.95, "steel.white")
    for t in (0.3, 2.4, 4.5):
        m.tube((x, y, 0.35), (x + 0.24 * math.cos(t), y + 0.24 * math.sin(t), 0.01), 0.01, "black", sides=3)
    m.solid(x - 0.2, y - 0.2, 0, x + 0.2, y + 0.2, 1.8)
    # boxes nobody has put away
    for x, y, w, d, h, a in ((0.75, 0.75, 0.42, 0.5, 0.34, 8), (0.78, 0.8, 0.36, 0.4, 0.28, -6)):
        z = 0.0 if h > 0.3 else 0.34
        m.box(x, y, z, x + w, y + d, z + h, "cardboard", "bottom", yaw=(a, x + w / 2, y + d / 2))
        m.box(x - 0.001, y + d / 2 - 0.03, z + h, x + w + 0.001, y + d / 2 + 0.03, z + h + 0.002, "paper", "bottom", yaw=(a, x + w / 2, y + d / 2))
    m.solid(0.74, 0.72, 0, 1.22, 1.3, 0.62)
    m.print("rules", (WEST + 0.003, 6.0, 1.35), 0.297, "east")
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.003, strength=0.75)
    return m


def folding_chair(m, x, y, yaw):
    """Its user looks towards -x."""
    turn = (yaw, x, y)
    m.slab(x - 0.2, y - 0.2, 0.42, x + 0.2, y + 0.2, 0.46, "cloth.navy", 0.05, yaw=turn)
    m.slab(x + 0.215, y - 0.2, 0.64, x + 0.245, y + 0.2, 0.82, "cloth.navy", 0.01, yaw=turn)
    for side in (-0.21, 0.21):
        m.tube((x - 0.2, y + side, 0.0), (x + 0.23, y + side, 0.84), 0.011, "steel", yaw=turn)
        m.tube((x + 0.22, y + side, 0.0), (x - 0.12, y + side, 0.43), 0.011, "steel", yaw=turn)
    m.tube((x + 0.12, y - 0.21, 0.2), (x + 0.12, y + 0.21, 0.2), 0.009, "steel", yaw=turn)


@module("council.fit")
def council_fit():
    """Two long tables pushed together, a white board, cupboards with folders, a desk with a computer."""
    m = Module("council.fit")
    pick = random.Random(53)
    # the white board on the west wall
    y0, y1, z0, z1 = 1.3, 4.3, 0.95, 2.05
    m.box(WEST, y0, z0, WEST + 0.03, y1, z1, "ceramic", "west")
    for a in ((y0 - 0.03, z0 - 0.03, y1 + 0.03, z0), (y0 - 0.03, z1, y1 + 0.03, z1 + 0.03)):
        m.box(WEST, a[0], a[1], WEST + 0.045, a[2], a[3], "alu", "west")
    for y in (y0 - 0.03, y1):
        m.box(WEST, y, z0, WEST + 0.045, y + 0.03, z1, "alu", "west top bottom")
    m.box(WEST, y0 + 0.3, z0 - 0.05, WEST + 0.1, y1 - 0.3, z0 - 0.04, "alu", "west")
    x = WEST + 0.033
    # what was decided
    white = (0.918, 0.922, 0.906)  # that of the board
    for i, (left, wide, ink, text) in enumerate((
        (1.36, 0.95, (0.10, 0.16, 0.42), "文化祭 反省会\n・来場者 1240人\n・ごみの分別 △\n・案内図を大きく\n・来年は9月5日"),
        (2.38, 0.92, (0.09, 0.09, 0.10), "10月の予定\n 8日 生徒総会\n15日 あいさつ運動\n22日 清掃活動\n29日 部長会"),
        (3.36, 0.88, (0.62, 0.10, 0.10), "本日の議題\n1 予算案\n2 目安箱の回答\n3 次回 16:30〜"),
    )):
        face = letters(text, wide, 0.86, 0.092, ink, white, 0.22, name=f"meeting.{i}")
        z = 1.12
        m._face(face, [(x, left, z), (x, left + wide, z), (x, left + wide, z + 0.86), (x, left, z + 0.86)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for name, y, w in (("festival", 4.62, 0.36), ("council", 0.95, 0.3)):
        m.print(name, (WEST + 0.003, y, 1.25), w, "east", tilt=pick.uniform(-1, 1))
    m.print("calendar", (WEST + 0.003, 5.2, 1.3), 0.4, "east")
    # tables
    x0, x1 = 1.75, 2.65
    for a, b in ((1.15, 2.95), (2.97, 4.77)):
        for xa in (x0, x0 + 0.455):
            m.slab(xa, a, 0.69, xa + 0.445, b, 0.72, "desk", 0.02, shift=(pick.random(), pick.random()))
            for y in (a + 0.12, b - 0.12):
                m.tube((xa + 0.05, y, 0.0), (xa + 0.05, y, 0.69), 0.013, "steel")
                m.tube((xa + 0.39, y, 0.0), (xa + 0.39, y, 0.69), 0.013, "steel")
                m.tube((xa + 0.05, y, 0.12), (xa + 0.39, y, 0.12), 0.011, "steel")
    m.solid(x0, 1.15, 0, x1, 4.77, 0.72)
    for i, y in enumerate((1.6, 2.4, 3.45, 4.3)):
        folding_chair(m, x1 + 0.2 + pick.uniform(0, 0.08), y, pick.gauss(0, 5))
        folding_chair(m, x0 - 0.2 - pick.uniform(0, 0.08), y + 0.03, 180 + pick.gauss(0, 5))
        m.solid(x1, y - 0.2, 0, x1 + 0.42, y + 0.2, 0.8)
        m.solid(x0 - 0.42, y - 0.17, 0, x0, y + 0.23, 0.8)
    top = 0.72
    for x, y, name, tilt in ((2.42, 1.62, "page", 5), (2.0, 2.4, "page", 176), (2.45, 3.5, "news", -4), (2.05, 4.35, "page", 186)):
        m.print(name, (x + (0.16 if tilt < 90 else -0.16), y, top + 0.002), 0.21, "up", 0.297, tilt=tilt)
    m.slab(2.08, 3.05, top, 2.32, 3.4, top + 0.018, "steel", 0.01)
    m.prism([(3.4, top + 0.018), (3.41, top + 0.018), (3.49, top + 0.23), (3.48, top + 0.23)], 2.06, 2.34, "black")
    m.rod((2.2, 1.9, top), "z", 0.1, 0.035, "paint.green", 10)
    for i in range(4):
        m.tube((2.2 + 0.015 * i - 0.02, 1.9, top + 0.05), (2.2 + 0.03 * i - 0.05, 1.9 + 0.02 * i, top + 0.17), 0.004, ("red", "black", "bin.blue", "black")[i], sides=3)
    # cupboards on the east wall
    x0, x1, y0, y1 = EAST - 0.42, EAST, 0.35, 4.55
    m.box(x0, y0, 0.05, x1, y1, 0.9, "steel.white", "bottom east", solid=True)
    m.box(x0 + 0.03, y0 + 0.02, 0, x1, y1 - 0.02, 0.05, "black", "east top bottom")
    m.box(x0 + 0.05, y0, 0.9, x1, y1, 0.915, "steel.white", "east bottom")
    for y in (y0, y0 + 1.39, y0 + 2.785, y1 - 0.02):
        m.box(x0 + 0.05, y, 0.915, x1, y + 0.02, 1.95, "steel.white", "east bottom")
    for z in (1.42, 1.93):
        m.box(x0 + 0.05, y0 + 0.02, z, x1, y1 - 0.02, z + 0.02, "steel.white", "east north south")
    m.box(x1 - 0.01, y0 + 0.02, 0.915, x1, y1 - 0.02, 1.93, "steel.white", "east north south top bottom")
    m.solid(x0 + 0.05, y0, 0.9, x1, y1, 1.95)
    for i in range(6):
        y = y0 + 0.7 * i
        m.box(x0 - 0.0025, y + 0.697, 0.09, x0, y + 0.703, 0.87, "black", "east")
        m.box(x0 - 0.012, y + (0.62 if i % 2 == 0 else 0.05), 0.46, x0, y + (0.65 if i % 2 == 0 else 0.08), 0.56, "steel", "east")
    for z, rows in ((0.915, 6), (1.44, 5)):
        for i in range(rows):
            y = y0 + 0.36 + 0.69 * i
            w = pick.uniform(0.4, 0.6)
            m.print(pick.choice(("books", "books2", "books3")), (x0 + 0.11, y, z), w, "west", 0.3, part=(0.0, w / 0.65))
            m.box(x0 + 0.111, y - w / 2, z, x0 + 0.33, y + w / 2, z + 0.24, "paper", "west bottom")
    # the box for ballots, and what is left of the last festival
    m.box(x0 + 0.08, 0.6, 1.95, x0 + 0.36, 0.98, 2.27, "ceramic", "bottom")
    m.box(x0 + 0.2, 0.7, 2.27, x0 + 0.215, 0.88, 2.272, "black", "bottom")
    m.box(x0 + 0.078, 0.66, 2.05, x0 + 0.08, 0.92, 2.13, "red", "east")
    m.box(x0 + 0.05, 1.4, 1.95, x0 + 0.4, 1.95, 2.22, "cardboard", "bottom")
    m.box(x0 + 0.06, 2.2, 1.95, x0 + 0.38, 2.6, 2.25, "cardboard", "bottom", yaw=(5, x0 + 0.2, 2.4))
    for i, key in enumerate(("cloth.red", "paper", "cloth.navy")):
        m.rod((x0 + 0.12 + 0.09 * i, 3.0, 1.99), "y", 1.2, 0.04, key, 8)
    # the desk by the window
    x, y = 0.95, 0.2
    m.slab(x, y, 0.69, x + 1.2, y + 0.6, 0.72, "steel.white", 0.02)
    for a in (x + 0.03, x + 0.86):
        m.box(a, y + 0.05, 0, a + (0.03 if a < x + 0.5 else 0.31), y + 0.57, 0.69, "steel.white", "bottom top")
    m.solid(x, y, 0, x + 1.2, y + 0.6, 0.72)
    m.slab(x + 0.3, y + 0.1, 0.72, x + 0.62, y + 0.3, 0.735, "black", 0.02)
    m.box(x + 0.44, y + 0.18, 0.735, x + 0.48, y + 0.2, 0.86, "black", "bottom")
    m.slab(x + 0.2, y + 0.19, 0.84, x + 0.72, y + 0.23, 1.16, "black", 0.005)
    m.slab(x + 0.27, y + 0.36, 0.72, x + 0.64, y + 0.48, 0.735, "black", 0.01)
    m.slab(x + 0.7, y + 0.38, 0.72, x + 0.76, y + 0.47, 0.745, "black", 0.02)
    m.slab(x + 0.85, y + 0.1, 0.72, x + 1.15, y + 0.45, 0.93, "steel.white", 0.02)
    m.contact(0.1, 0.02, BAY - 0.1, DEPTH - 0.1, 0.003, strength=0.75)
    return m
