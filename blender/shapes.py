"""A module is one GLB plus the colliders that belong to it.

Module space is metres, x along the building, y into it (north), z up, with the origin on the
finished floor at the south-west corner. The exporter and `Module.colliders` turn that into the
engine's space: (x, y, z) -> (x, z, -y)."""
import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

import layout
from surfaces import SURFACES

FACES = {
    "bottom": ((0, 2, 3, 1), (0, 1)),
    "top": ((4, 5, 7, 6), (0, 1)),
    "south": ((0, 1, 5, 4), (0, 2)),
    "north": ((2, 6, 7, 3), (0, 2)),
    "west": ((0, 4, 6, 2), (1, 2)),
    "east": ((1, 3, 7, 5), (1, 2)),
}


class Module:
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.uv, self.no, self.mi, self.keys, self.colliders = [], [], [], [], [], [], []
        # The box all eyes are in, (low corner, high corner): faces nobody in it can see are left
        # out. None: seen from everywhere.
        self.eyes = None
        self.hidden, self.unseen = 0, []
        self.shade = None
        # Middles of clock faces, the way each looks, and the name of its hands.
        self.clocks = []

    def _face(self, key, points, uvs, normals=None):
        """`normals`: one for every corner where the surface is round, or None."""
        flat = _normal(points)
        hidden = bool(self.eyes) and _behind(points[0], flat, self.eyes)
        self.hidden += (len(points) - 2) * hidden
        if key not in self.keys:
            self.keys.append(key)
        scale = SURFACES[key].scale
        # Tangents exist only for triangles and quads.
        parts = [range(len(points))]
        if len(points) > 4:
            parts = tessellate_polygon([[Vector(p) for p in points]])
            parts = [t if _normal([points[i] for i in t]).dot(flat) > 0 else t[::-1] for t in parts]
        for part in parts:
            k = len(self.v)
            self.v += [points[i] for i in part]
            self.f.append(list(range(k, k + len(part))))
            self.unseen.append(hidden)
            self.mi.append(self.keys.index(key))
            self.uv += [(uvs[i][0] * scale, uvs[i][1] * scale) for i in part]
            self.no += [tuple(normals[i]) if normals else tuple(flat) for i in part]

    def adopt(self, part, move, turn):
        """Takes the faces of another module: `move` for their corners, `turn` for what is at right
        angles to them. Its colliders stay behind."""
        k = len(self.v)
        self.keys += [key for key in part.keys if key not in self.keys]
        self.v += [move(p) for p in part.v]
        self.f += [[i + k for i in f] for f in part.f]
        self.uv += part.uv
        self.no += [turn(n) for n in part.no]
        self.mi += [self.keys.index(part.keys[i]) for i in part.mi]
        self.unseen += part.unseen
        self.clocks += [(move(at), turn(facing), hands) for at, facing, hands in part.clocks]

    def box(self, x0, y0, z0, x1, y1, z1, key, skip="", solid=False, yaw=None, turn=False, shift=(0.0, 0.0), whole=False):
        """`skip`: faces nobody can see, `yaw`: (degrees, x, y) turn about a vertical line,
        `turn`: the grain runs up instead of along, `whole`: every side shows the whole picture."""
        assert x1 > x0 and y1 > y0 and z1 > z0, (self.name, key, x0, y0, z0, x1, y1, z1)
        c = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        p = c
        if yaw:
            a, ox, oy = math.radians(yaw[0]), yaw[1], yaw[2]
            p = [
                (
                    ox + (x - ox) * math.cos(a) - (y - oy) * math.sin(a),
                    oy + (x - ox) * math.sin(a) + (y - oy) * math.cos(a),
                    z,
                )
                for x, y, z in c
            ]
        for side, (quad, (u, v)) in FACES.items():
            if side in skip:
                continue
            uv = [(c[i][u] + shift[1], c[i][v] + shift[0]) for i in quad] if side in ("top", "bottom") else [(c[i][u], c[i][v]) for i in quad]
            if whole:
                low, high = (min(q[k] for q in uv) for k in (0, 1)), (max(q[k] for q in uv) for k in (0, 1))
                (ua, va), (ub, vb) = low, high
                uv = [((a - ua) / (ub - ua), (b - va) / (vb - va)) for a, b in uv]
            self._face(key, [p[i] for i in quad], [(b, a) for a, b in uv] if turn else uv)
        if solid:
            self.solid(x0, y0, z0, x1, y1, z1)

    def slab(self, x0, y0, z0, x1, y1, z1, key, corner=0.03, yaw=None, edge=None, skip="", shift=(0.0, 0.0)):
        """A board lying flat with cut corners. The light runs round its edge as if that were
        round, at the cost of 16 triangles."""
        c = corner
        ring = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
        turn = _turner(yaw)
        n = len(ring)
        out = []
        for i in range(n):
            (ax, ay), (bx, by), (px, py) = ring[i], ring[(i + 1) % n], ring[i - 1]
            a, b = _unit(by - ay, ax - bx), _unit(ay - py, px - ax)
            out.append(_unit(a[0] + b[0], a[1] + b[1]))
        origin = turn(0, 0)
        out = [tuple(p - q for p, q in zip(turn(*o), origin)) for o in out]
        if "top" not in skip:
            self._face(key, [(*turn(x, y), z1) for x, y in ring], [(y + shift[0], x + shift[1]) for x, y in ring])
        self._face(key, [(*turn(x, y), z0) for x, y in ring[::-1]], [(y, x) for x, y in ring[::-1]])
        run = 0.0
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            step = math.dist(a, b)
            pa, pb, na, nb = turn(*a), turn(*b), out[i], out[(i + 1) % n]
            self._face(
                edge or key,
                [(*pa, z0), (*pb, z0), (*pb, z1), (*pa, z1)],
                [(run, z0), (run + step, z0), (run + step, z1), (run, z1)],
                [(*na, -0.2), (*nb, -0.2), (*nb, 0.7), (*na, 0.7)],
            )
            run += step

    def tube(self, a, b, radius, key, yaw=None, sides=4, whole=False):
        """A thin round bar between two points without its ends: few sides, but lit as if round.
        `whole`: the picture is stretched over its length."""
        turn = _turner(yaw)
        a, b = (Vector((*turn(p[0], p[1]), p[2])) for p in (a, b))
        along = (b - a).normalized()
        u = along.cross(Vector((0, 0, 1)) if abs(along.z) < 0.9 else Vector((*turn(1, 0), 0)) - Vector((*turn(0, 0), 0))).normalized()
        w = along.cross(u)
        ring = [u * math.cos(t) + w * math.sin(t) for t in ((i + 0.5) * 2 * math.pi / sides for i in range(sides))]
        # The flat sides lie as far out as a round bar would on the average.
        r, length = radius * (1.25 if sides == 4 else 1.1), (b - a).length
        for i in range(sides):
            p, q = ring[i], ring[(i + 1) % sides]
            self._face(
                key,
                [tuple(a + p * r), tuple(a + q * r), tuple(b + q * r), tuple(b + p * r)],
                [(0, i * radius), (0, (i + 1) * radius), (1 if whole else length, (i + 1) * radius), (1 if whole else length, i * radius)],
                [p, q, q, p],
            )

    def dial(self, region, middle, radius, sides, south=False):
        """A round picture of the atlas that looks east, or south."""
        key, size, x, y, w, h = _place(region)
        ring = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
        dx, dy = (1, 0) if south else (0, 1)
        self._face(
            key,
            [(middle[0] + a * radius * dx, middle[1] + a * radius * dy, middle[2] + b * radius) for a, b in ring],
            [((x + w / 2 + a * w * 0.48) / size, 1 - (y + h / 2 - b * h * 0.48) / size) for a, b in ring],
        )

    def prism_x(self, x, a, b, thick, key):
        """A flat strip from (y, z) `a` to `b` that looks east."""
        dy, dz = _unit(b[0] - a[0], b[1] - a[1])
        n = (dz * thick / 2, -dy * thick / 2)
        points = [(x, p[0] + s * n[0], p[1] + s * n[1]) for p, s in ((a, 1), (b, 1), (b, -1), (a, -1))]
        if _normal(points).x < 0:
            points.reverse()
        self._face(key, points, [(p[1], p[2]) for p in points])

    def inside(self, x0, y0, z0, x1, y1, z1, key, yaw=None):
        """The walls of a box seen from within it, without its east side."""
        turn = _turner(yaw)
        c = [turn(x0, y0), turn(x1, y0), turn(x1, y1), turn(x0, y1)]
        for (a, b), run in (((c[0], c[1]), x1 - x0), ((c[3], c[0]), y1 - y0), ((c[2], c[3]), x1 - x0)):
            self._face(key, [(*b, z0), (*a, z0), (*a, z1), (*b, z1)], [(0, z0), (run, z0), (run, z1), (0, z1)])

    def back(self, x, y0, y1, z0, z1, bend, thick, key, yaw=None, parts=3):
        """The back of a chair: a board that bends away towards the east in its middle."""
        turn = _turner(yaw)
        steps = [i / parts for i in range(parts + 1)]
        line = [(x + bend * math.sin(math.pi * t), y0 + (y1 - y0) * t) for t in steps]
        slope = [bend * math.pi * math.cos(math.pi * t) / (y1 - y0) for t in steps]
        o = turn(0, 0)
        for i in range(parts):
            (xa, ya), (xb, yb) = line[i], line[i + 1]
            for shift, sign in ((0.0, -1), (thick, 1)):
                a, b = turn(xa + shift, ya), turn(xb + shift, yb)
                na, nb = (tuple(p - q for p, q in zip(turn(sign, -sign * k), o)) for k in (slope[i], slope[i + 1]))
                points = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
                ua, ub = steps[i], steps[i + 1]
                uvs, normals = [(ua, 0), (ub, 0), (ub, 1), (ua, 1)], [(*na, 0), (*nb, 0), (*nb, 0), (*na, 0)]
                if sign < 0:
                    points, uvs, normals = points[::-1], uvs[::-1], normals[::-1]
                self._face(key, points, uvs, normals)
            # Its edges take a strip of the wood between the screws.
            top = [turn(xa, ya), turn(xa + thick, ya), turn(xb + thick, yb), turn(xb, yb)]
            self._face(key, [(*p, z1) for p in top], [(0.2 + ya % 0.3, 0.02), (0.2 + ya % 0.3, 0.08), (0.3 + ya % 0.3, 0.08), (0.3 + ya % 0.3, 0.02)])
        for (xe, ye), flip in ((line[0], False), (line[-1], True)):
            a, b = turn(xe, ye), turn(xe + thick, ye)
            if flip:
                a, b = b, a
            self._face(key, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0.3, 0.02), (0.3, 0.08), (0.6, 0.08), (0.6, 0.02)])

    def print(self, region, at, width, facing, height=None, tilt=0.0, part=(0.0, 1.0)):
        """A sheet of an atlas (prints.png, office.png) with its lower middle at `at`. `facing` is where
        its front looks: "west", "east", "south", "north", or "up" with its top towards the west.
        `part`: which part of its width is taken."""
        key, size, x, y, w, h = _place(region)
        x, w = x + part[0] * w, (part[1] - part[0]) * w
        height = height or width * h / w
        u0, u1, v0, v1 = x / size, (x + w) / size, 1 - (y + h) / size, 1 - y / size
        right, up = {
            "west": ((0, -1, 0), (0, 0, 1)),
            "east": ((0, 1, 0), (0, 0, 1)),
            "south": ((1, 0, 0), (0, 0, 1)),
            "north": ((-1, 0, 0), (0, 0, 1)),
            "up": ((0, 1, 0), (-1, 0, 0)),
        }[facing]
        t = math.radians(tilt)
        right, up = Vector(right), Vector(up)
        right, up = right * math.cos(t) + up * math.sin(t), up * math.cos(t) - right * math.sin(t)
        at = Vector(at)
        corners = [at - right * width / 2, at + right * width / 2, at + right * width / 2 + up * height, at - right * width / 2 + up * height]
        self._face(key, [tuple(c) for c in corners], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def contact(self, x0, y0, x1, y1, z=0.0025, texels=512, strength=0.95):
        """Darkens the floor below and beside what stands on it, by a picture of how much of the
        light around is kept off."""
        self.shade = (x0, y0, x1, y1, z, texels, strength)

    def prism(self, profile, x0, x1, key, edge=None):
        """Extrudes a (y, z) outline, counter-clockwise seen from the east, along x."""
        n = len(profile)
        self._face(key, [(x1, y, z) for y, z in profile], profile)
        self._face(key, [(x0, y, z) for y, z in reversed(profile)], list(reversed(profile)))
        run = 0.0
        for i in range(n):
            (ya, za), (yb, zb) = profile[i], profile[(i + 1) % n]
            length = math.hypot(yb - ya, zb - za)
            self._face(
                edge or key,
                [(x1, ya, za), (x0, ya, za), (x0, yb, zb), (x1, yb, zb)],
                [(x1, run), (x0, run), (x0, run + length), (x1, run + length)],
            )
            run += length

    def sheet(self, line, z0, z1, key):
        """A cloth hanging from a line of (x, y) points."""
        self.drape([(z1, line), (z0, line)], key)

    def drape(self, levels, key):
        """A cloth in folds through (z, [(x, y), ...]) from top to bottom."""
        def out(line):
            sides = [_unit(b[1] - a[1], a[0] - b[0]) for a, b in zip(line, line[1:])]
            sides = [sides[0], *sides, sides[-1]]
            return [_unit(a[0] + b[0], a[1] + b[1]) for a, b in zip(sides, sides[1:])]

        for (za, top), (zb, low) in zip(levels, levels[1:]):
            na, nb, run = out(top), out(low), 0.0
            for i in range(len(top) - 1):
                step = math.dist(top[i], top[i + 1])
                self._face(
                    key,
                    [(*low[i], zb), (*low[i + 1], zb), (*top[i + 1], za), (*top[i], za)],
                    [(run, zb), (run + step, zb), (run + step, za), (run, za)],
                    [(*nb[i], 0), (*nb[i + 1], 0), (*na[i + 1], 0), (*na[i], 0)],
                )
                run += step

    def rod(self, start, axis, length, radius, key, sides=8, caps=True):
        """A cylinder from `start` along `axis` ("x", "y" or "z")."""
        k = "xyz".index(axis)
        u, v = (k + 1) % 3, (k + 2) % 3

        def at(i, d):
            p = list(start)
            p[k] += d
            p[u] += radius * math.cos(2 * math.pi * i / sides)
            p[v] += radius * math.sin(2 * math.pi * i / sides)
            return tuple(p)

        for i in range(sides):
            self._face(
                key,
                [at(i, 0), at(i + 1, 0), at(i + 1, length), at(i, length)],
                [(0, i / sides), (0, (i + 1) / sides), (length, (i + 1) / sides), (length, i / sides)],
                [tuple(p - q for p, q in zip(at(j, 0), start)) for j in (i, i + 1, i + 1, i)],
            )
        if caps:
            ring = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides)]
            ring = [(a * radius, b * radius) for a, b in ring]
            self._face(key, [at(i, length) for i in range(sides)], ring)
            self._face(key, [at(-i, 0) for i in range(sides)], ring)

    def cone(self, base, height, radius, key, sides=16):
        x, y, z = base
        ring = [(math.cos(2 * math.pi * i / sides), math.sin(2 * math.pi * i / sides)) for i in range(sides + 1)]
        for a, b in zip(ring, ring[1:]):
            foot = [(x + p[0] * radius, y + p[1] * radius, z) for p in (a, b)]
            slant = math.hypot(radius, height)
            normals = [(q[0] * height / slant, q[1] * height / slant, radius / slant) for q in (a, b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))]
            self._face(key, [*foot, (x, y, z + height)], [(0, 0), (radius, 0), (radius / 2, height)], normals)

    def ball(self, middle, radius, key, sides=16, rings=8, high=1.0):
        """`high`: its height against its width."""

        def at(i, k):
            a, b = 2 * math.pi * i / sides, math.pi * (k / rings - 0.5)
            r = radius * math.cos(b)
            return (middle[0] + r * math.cos(a), middle[1] + r * math.sin(a), middle[2] + radius * high * math.sin(b))

        for k in range(rings):
            for i in range(sides):
                corners = [at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)]
                # The rows at the poles are triangles.
                if k == 0:
                    del corners[1]
                elif k == rings - 1:
                    del corners[2]
                self._face(key, corners, [(p[0], p[2]) for p in corners], [tuple(p - q for p, q in zip(c, middle)) for c in corners])

    def solid(self, x0, y0, z0, x1, y1, z1):
        self.colliders.append(
            {
                "center": _round((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2),
                "half": _round((x1 - x0) / 2, (z1 - z0) / 2, (y1 - y0) / 2),
            }
        )

    def ramp(self, x0, x1, low, high, thick=0.2):
        """A sloped slab whose top runs from `low` to `high`, both (y, z)."""
        (ya, za), (yb, zb) = low, high
        if yb < ya:
            (ya, za), (yb, zb) = (yb, zb), (ya, za)
        a = math.atan2(zb - za, yb - ya)
        y = (ya + yb) / 2 + math.sin(a) * thick / 2
        z = (za + zb) / 2 - math.cos(a) * thick / 2
        self.colliders.append(
            {
                "center": _round((x0 + x1) / 2, z, -y),
                "half": _round((x1 - x0) / 2, thick / 2, math.hypot(yb - ya, zb - za) / 2),
                "pitch": round(math.degrees(a), 4),
            }
        )

    def mesh(self):
        """An object of what was built so far, in the scene."""
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        for key in self.keys:
            me.materials.append(SURFACES[key].material)
        me.polygons.foreach_set("material_index", self.mi)
        me.uv_layers.new(name="surface").data.foreach_set("uv", np.array(self.uv, np.float32).ravel())
        me.attributes.new("unseen", "INT", "FACE").data.foreach_set("value", self.unseen)
        me.update()
        assert not me.validate(verbose=True), f"{self.name}: invalid geometry"
        me.normals_split_custom_set(np.array(self.no, np.float32) / np.linalg.norm(self.no, axis=1, keepdims=True))
        o = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(o)
        return o

    def export(self, folder, occlusion=0, beside=(), light=None):
        """`occlusion`: for a picture of how open each place is to the light around, how many times
        finer than `light`; 0 for none; `beside`: modules and where they stand that keep light off as well; `light`:
        texels along the side of the picture that light.py makes of the light of lamps on it, 0 for
        one on every face."""
        o = self.mesh()
        if self.shade:
            _contact(o, *self.shade)
        if occlusion:
            others = []
            for other, at in beside:
                others.append(other.mesh())
                others[-1].location = at
                _unglaze(others[-1])
            assert light, f"{self.name}: the picture lies on the coordinates of the one of light.py"
            tiles = _occlusion(o, light, occlusion)
            for other in others:
                bpy.data.objects.remove(other)
        # They kept light off while it was baked. KIT_KEEP_HIDDEN leaves them, for a comparison.
        if self.hidden and not os.environ.get("KIT_KEEP_HIDDEN"):
            _drop_unseen(o.data)
        if light is not None:
            if not occlusion:
                light, tiles = layout.lay_out(o.data, light, self.name)
            parts = os.path.join(os.path.dirname(folder), "light", "parts")
            os.makedirs(parts, exist_ok=True)
            np.save(os.path.join(parts, self.name + ".npy"), tiles)
        _only(o)
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(folder, self.name + ".glb"),
            use_selection=True,
            export_format="GLB",
            export_tangents=True,
        )
        me = o.data
        me.calc_loop_triangles()
        p = np.array(self.v)
        lo, hi = p.min(0), p.max(0)
        info = {
            "path": f"mesh/{self.name}.glb",
            "triangles": len(me.loop_triangles),
            "min": _round(lo[0], lo[2], -hi[1]),
            "max": _round(hi[0], hi[2], -lo[1]),
            "colliders": self.colliders,
        }
        if light is not None:
            info["lit"] = light
        if self.clocks:
            # The hands are modules that look south, as (0, -1, 0) does.
            info["clocks"] = [
                {"at": _round(at[0], at[2], -at[1]), "yaw": round(math.degrees(math.atan2(facing[0], -facing[1])), 4), "hands": hands}
                for at, facing, hands in self.clocks
            ]
        bpy.data.objects.remove(o)
        return info


def _unit(x, y):
    r = math.hypot(x, y)
    return (x / r, y / r) if r > 1e-9 else (0.0, 0.0)


def _normal(points):
    """Of a flat outline, by Newell's method."""
    n = [0.0, 0.0, 0.0]
    for a, b in zip(points, [*points[1:], points[0]]):
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return Vector(n).normalized()


def _behind(point, normal, eyes):
    """The whole box of eyes lies behind the plane of a face."""
    far = [eyes[1][i] if normal[i] > 0 else eyes[0][i] for i in range(3)]
    return sum(normal[i] * (far[i] - point[i]) for i in range(3)) <= 1e-6


def _turner(yaw):
    if not yaw:
        return lambda x, y: (x, y)
    a, ox, oy = math.radians(yaw[0]), yaw[1], yaw[2]
    c, s = math.cos(a), math.sin(a)
    return lambda x, y: (ox + (x - ox) * c - (y - oy) * s, oy + (x - ox) * s + (y - oy) * c)


_places = {}


def _place(region):
    """The surface a printed sheet is on, how large that is, and x, y, w, h."""
    if not _places:
        for name in ("prints", "office", "special"):
            path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures", name + ".json")
            with open(path, encoding="utf-8") as f:
                atlas = json.load(f)
            # Three pixels less all around, or the paper below the sheet shines through at its edge.
            _places.update({k: (name, atlas["size"], x + 3, y + 3, w - 6, h - 6) for k, (x, y, w, h) in atlas["regions"].items()})
    return _places[region]


def _only(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def _bake(o, uv, texels, distance, samples):
    """How open each place is to the light around, as texels x texels numbers."""
    scene = bpy.context.scene
    if not scene.world:
        scene.world = bpy.data.worlds.new("world")
    scene.world.light_settings.distance = distance
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.render.bake.margin = 4
    image = bpy.data.images.new("bake", texels, texels, is_data=True)
    nodes = []
    for slot in o.material_slots:
        tree = slot.material.node_tree
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        tree.nodes.active = node
        nodes.append((tree, node))
    o.data.uv_layers.active = o.data.uv_layers[uv]
    _only(o)
    bpy.ops.object.bake(type="AO")
    px = np.empty(texels * texels * 4, np.float32)
    image.pixels.foreach_get(px)
    for tree, node in nodes:
        tree.nodes.remove(node)
    bpy.data.images.remove(image)
    o.data.uv_layers.active = o.data.uv_layers["surface"]
    return px.reshape(texels, texels, 4)[..., 0]


def _unglaze(o):
    """Takes the panes out: the baker would let no light through them."""
    glass = {i for i, slot in enumerate(o.material_slots) if slot.material.surface_render_method == "BLENDED"}
    shape = bmesh.new()
    shape.from_mesh(o.data)
    bmesh.ops.delete(shape, geom=[f for f in shape.faces if f.material_index in glass], context="FACES")
    shape.to_mesh(o.data)
    shape.free()


def _soft(a):
    """Takes the grain of few samples out."""
    p = np.pad(a, 1, mode="edge")
    return (4 * a + 2 * (p[1:-1, :-2] + p[1:-1, 2:] + p[:-2, 1:-1] + p[2:, 1:-1]) + p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]) / 16


def _picture(name, grey, alpha=None):
    n = grey.shape[0]
    image = bpy.data.images.new(name, n, n, alpha=alpha is not None, is_data=True)
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = np.clip(grey, 0, 1)[..., None]
    if alpha is not None:
        px[..., 3] = np.clip(alpha, 0, 1)
    image.pixels.foreach_set(px.ravel())
    image.pack()
    return image


_shades = {}


def _drop_unseen(me):
    b = bmesh.new()
    b.from_mesh(me)
    mark = b.faces.layers.int["unseen"]
    bmesh.ops.delete(b, geom=[f for f in b.faces if f[mark]], context="FACES")
    b.to_mesh(me)
    b.free()


def _contact(o, x0, y0, x1, y1, z, texels, strength):
    me = bpy.data.meshes.new("contact")
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="surface").data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    m = bpy.data.materials.new(o.name + ".contact")
    m.use_nodes = True
    m.use_backface_culling = True
    me.materials.append(m)
    floor = bpy.data.objects.new("contact", me)
    bpy.context.collection.objects.link(floor)
    # The stand-in of a module for the distance has the shade of the module itself.
    key = o.name.removesuffix(".far")
    if key not in _shades:
        # What keeps the light off from around, and what touches the floor.
        wide = _soft(_soft(_soft(1 - _bake(floor, "surface", texels, 0.6, 14))))
        close = _soft(1 - _bake(floor, "surface", texels, 0.07, 10))
        _shades[key] = 1 - (1 - wide) * (1 - 0.75 * close)
    kept = _shades[key]
    # Nothing at the rim, or the sheet would show.
    rim = np.minimum(np.arange(texels), np.arange(texels)[::-1]) / 8
    kept = kept * np.clip(np.minimum(rim[None, :], rim[:, None]), 0, 1) * strength
    node = m.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = _picture(o.name + ".contact", np.zeros_like(kept), kept)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    m.node_tree.links.new(node.outputs[0], bsdf.inputs["Base Color"])
    m.node_tree.links.new(node.outputs[1], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    m.surface_render_method = "BLENDED"
    bpy.ops.object.select_all(action="DESELECT")
    floor.select_set(True)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()


def _occlusion(o, side, times):
    """A picture of side * times texels on the second coordinates; the engine takes it off the light
    around. Returns the tiles of those coordinates."""
    _, tiles = layout.lay_out(o.data, side, o.name)
    uv = np.empty(len(o.data.loops) * 2)
    o.data.uv_layers["open"].data.foreach_get("uv", uv)
    wide = layout.spread(uv.reshape(-1, 2), tiles, layout.owners(tiles, side))
    o.data.uv_layers.new(name="baker").data.foreach_set("uv", wide.ravel())
    grey = _bake(o, "baker", side * times, 0.7, 16)
    o.data.uv_layers.remove(o.data.uv_layers["baker"])
    grey = layout.gather(layout.soften(grey, tiles * times, 3), tiles, side, times)
    # The materials of the kit are shared; those with this module's picture are its own.
    for slot in o.material_slots:
        slot.material = slot.material.copy()
    image = _picture(o.name + ".open", 0.3 + 0.7 * grey)
    group = bpy.data.node_groups.get("glTF Material Output")
    if not group:
        group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        group.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    for slot in o.material_slots:
        if slot.material.surface_render_method == "BLENDED":
            continue
        tree = slot.material.node_tree
        place, node, out = (tree.nodes.new(k) for k in ("ShaderNodeUVMap", "ShaderNodeTexImage", "ShaderNodeGroup"))
        place.uv_map, node.image, out.node_tree = "open", image, group
        split = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(place.outputs[0], node.inputs[0])
        tree.links.new(node.outputs[0], split.inputs[0])
        tree.links.new(split.outputs[0], out.inputs[0])
    return tiles


def _round(*v):
    return [round(float(a), 4) for a in v]


_loaded = []


def _font():
    """BIZ UDGothic, as school signs use."""
    if not _loaded:
        path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "BIZ-UDGothicB.ttc")
        _loaded.append(bpy.data.fonts.load(path))
    return _loaded[0]


def lettering(body, width, height, size, texels, ink=(0.08, 0.08, 0.09), plate=(0.91, 0.91, 0.88), lines=False):
    """Letters on a plate of width x height metres, as a picture with `texels` rows. `lines`: they
    begin at its upper left instead of standing in the middle."""
    curve = bpy.data.curves.new(body, "FONT")
    curve.body, curve.size, curve.resolution_u = body, size, 6
    curve.align_x, curve.align_y, curve.font = ("LEFT", "TOP", _font()) if lines else ("CENTER", "CENTER", _font())
    dx, dy = (0.02 - width / 2, height / 2 - 0.02) if lines else (0, 0)
    o = bpy.data.objects.new(body, curve)
    bpy.context.collection.objects.link(o)
    mesh = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    mesh.calc_loop_triangles()
    fine = 3
    rows, columns = texels * fine, round(texels * width / height / 4) * 4 * fine
    drawn = np.zeros((rows, columns), bool)
    for t in mesh.loop_triangles:
        p = [mesh.vertices[i].co for i in t.vertices]
        p = np.array([(((c.x + dx) / width + 0.5) * columns, ((c.y + dy) / height + 0.5) * rows) for c in p])
        (x0, y0), (x1, y1) = np.floor(p.min(0)).astype(int), np.ceil(p.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0)
        if x0 >= columns or y0 >= rows or x1 <= 0 or y1 <= 0:
            continue  # beyond the plate
        yy, xx = np.mgrid[y0 : min(y1, rows), x0 : min(x1, columns)] + 0.5
        side = [(b[0] - a[0]) * (yy - a[1]) - (b[1] - a[1]) * (xx - a[0]) for a, b in zip(p, np.roll(p, -1, 0))]
        inside = np.all([v >= 0 for v in side], 0) | np.all([v <= 0 for v in side], 0)
        drawn[y0 : y0 + inside.shape[0], x0 : x0 + inside.shape[1]] |= inside
    bpy.data.objects.remove(o)
    cover = drawn.reshape(texels, fine, -1, fine).mean((1, 3))[..., None]
    return np.array(plate) * (1 - cover) + np.array(ink) * cover
