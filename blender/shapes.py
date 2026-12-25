"""A module is one GLB plus the colliders that belong to it.

Module space is metres, x along the building, y into it (north), z up, with the origin on the
finished floor at the south-west corner. The exporter and `Module.colliders` turn that into the
engine's space: (x, y, z) -> (x, z, -y)."""
import math
import os

import bmesh
import bpy
import numpy as np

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
        self.v, self.f, self.uv, self.mi, self.keys, self.colliders = [], [], [], [], [], []

    def _face(self, key, points, uvs):
        if key not in self.keys:
            self.keys.append(key)
        k = len(self.v)
        self.v += points
        self.f.append(list(range(k, k + len(points))))
        self.mi.append(self.keys.index(key))
        scale = SURFACES[key].scale
        self.uv += [(u * scale, v * scale) for u, v in uvs]

    def box(self, x0, y0, z0, x1, y1, z1, key, skip="", solid=False, yaw=None, turn=False):
        """`skip`: faces nobody can see, `yaw`: (degrees, x, y) turn about a vertical line,
        `turn`: the grain runs up instead of along."""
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
            uv = [(c[i][u], c[i][v]) for i in quad]
            self._face(key, [p[i] for i in quad], [(b, a) for a, b in uv] if turn else uv)
        if solid:
            self.solid(x0, y0, z0, x1, y1, z1)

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
        run = 0.0
        for (xa, ya), (xb, yb) in zip(line, line[1:]):
            step = math.hypot(xb - xa, yb - ya)
            self._face(
                key,
                [(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)],
                [(run, z0), (run + step, z0), (run + step, z1), (run, z1)],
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
            self._face(key, [*foot, (x, y, z + height)], [(0, 0), (radius, 0), (radius / 2, height)])

    def ball(self, middle, radius, key, sides=16, rings=8):
        def at(i, k):
            a, b = 2 * math.pi * i / sides, math.pi * (k / rings - 0.5)
            r = radius * math.cos(b)
            return (middle[0] + r * math.cos(a), middle[1] + r * math.sin(a), middle[2] + radius * math.sin(b))

        for k in range(rings):
            for i in range(sides):
                corners = [at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)]
                # The rows at the poles are triangles.
                if k == 0:
                    del corners[1]
                elif k == rings - 1:
                    del corners[2]
                self._face(key, corners, [(p[0], p[2]) for p in corners])

    def text(self, body, x, y, z, size, key, facing="north"):
        """Flat text centred at a point, read by somebody who looks at it from `facing`."""
        curve = bpy.data.curves.new(body, "FONT")
        curve.body, curve.size = body, size
        curve.align_x, curve.align_y, curve.resolution_u = "CENTER", "CENTER", 3
        curve.font = _font()
        o = bpy.data.objects.new(body, curve)
        bpy.context.collection.objects.link(o)
        mesh = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        place = {
            "south": lambda a, b: (x + a, y, z + b),
            "north": lambda a, b: (x - a, y, z + b),
            "west": lambda a, b: (x, y - a, z + b),
            "east": lambda a, b: (x, y + a, z + b),
        }[facing]
        for poly in mesh.polygons:
            pts = [mesh.vertices[i].co for i in poly.vertices]
            if poly.normal.z < 0:
                pts.reverse()
            self._face(key, [place(p.x, p.y) for p in pts], [(p.x, p.y) for p in pts])
        bpy.data.objects.remove(o)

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

    def export(self, folder):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        for key in self.keys:
            me.materials.append(SURFACES[key].material)
        me.polygons.foreach_set("material_index", self.mi)
        layer = me.uv_layers.new()
        layer.data.foreach_set("uv", np.array(self.uv, np.float32).ravel())
        me.update()
        # Tangents exist only for triangles and quads.
        shape = bmesh.new()
        shape.from_mesh(me)
        bmesh.ops.triangulate(shape, faces=[f for f in shape.faces if len(f.verts) > 4])
        shape.to_mesh(me)
        shape.free()
        assert not me.validate(verbose=True), f"{self.name}: invalid geometry"
        o = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(o)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.gltf(
            filepath=os.path.join(folder, self.name + ".glb"),
            use_selection=True,
            export_format="GLB",
            export_tangents=True,
        )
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
        bpy.data.objects.remove(o)
        return info


def _round(*v):
    return [round(float(a), 4) for a in v]


_loaded = []


def _font():
    """BIZ UDGothic, as school signs use; only outlines of the used glyphs are exported. Not a
    variable font: Blender reads those too small and too thin."""
    if not _loaded:
        path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "BIZ-UDGothicB.ttc")
        _loaded.append(bpy.data.fonts.load(path))
    return _loaded[0]
