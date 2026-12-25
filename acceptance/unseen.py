"""Which triangles nobody ever sees: `blender -b --factory-startup -P acceptance/unseen.py --
content/campus [MODULE]`. Puts the campus together and looks at every triangle from all over the
places one can get to. A triangle counts as unseen if none of the rays reaches it in any copy of its
module, so the numbers are what could still be left out at most. MODULE lists its triangles by
material and direction."""
import json
import os
import random
import struct
import sys

import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

pack, *detail = sys.argv[sys.argv.index("--") + 1 :]


def read(path):
    """Corners (n, 3, 3), a material for each triangle, and whether one can look through it."""
    data = open(path, "rb").read()
    size = struct.unpack_from("<I", data, 12)[0]
    g, start = json.loads(data[20 : 20 + size]), 28 + size
    kinds = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

    def numbers(i, width):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        return np.frombuffer(data, kinds[a["componentType"]], a["count"] * width, start + v.get("byteOffset", 0) + a.get("byteOffset", 0))

    corners, names, clear = [], [], []
    for mesh in g["meshes"]:
        for p in mesh["primitives"]:
            at = numbers(p["attributes"]["POSITION"], 3).reshape(-1, 3)
            t = at[numbers(p["indices"], 1).reshape(-1, 3)]
            m = g["materials"][p["material"]]
            corners.append(t)
            names += [m["name"].split(".0")[0]] * len(t)
            clear += [(m.get("alphaMode", "OPAQUE") != "OPAQUE", m.get("doubleSided", False))] * len(t)
    return np.concatenate(corners).astype(float), names, clear


world = json.load(open(os.path.join(pack, "world.json"), encoding="utf-8"))
paths = {k: m["path"] for k, m in json.load(open(os.path.join(pack, "modules.json"), encoding="utf-8"))["modules"].items()}
kits, copies = {}, {}
solid, faces = [], []
for e in world["entities"]:
    mesh = (e["components"].get("render.static_mesh", {}).get("tags") or [None])[0]
    if mesh not in paths:
        continue
    if mesh not in kits:
        kits[mesh] = read(os.path.join(pack, paths[mesh]))
    at = e["components"]["core.transform"]
    x, y, z, w = at["rotation"]
    turn = np.array(Quaternion((w, x, y, z)).to_matrix())
    corners = kits[mesh][0] @ turn.T + np.array(at["position"])
    copies.setdefault(mesh, []).append(corners)
    # Doors move, and stand-ins are not there together with what they stand for.
    if not (mesh.startswith("door.") or mesh.endswith((".far", ".lit"))):
        for t, (clear, _) in zip(corners, kits[mesh][2]):
            if not clear:
                faces.append((len(solid), len(solid) + 1, len(solid) + 2))
                solid += [Vector(p) for p in t]
tree = BVHTree.FromPolygons(solid, faces)

rng = random.Random(1)
eyes = [(x, y, z) for x in np.arange(0.3, 22.4, 0.7) for z in np.arange(-9.8, 0, 0.7) for y in (0.85, 1.3, 1.7, 2.1, 4.45, 4.9, 5.3, 5.7, 8.2, 9.0)]
eyes += [(x, y, z) for x in np.arange(0.4, 4.4, 0.5) for z in np.arange(-7, 0, 0.5) for y in np.arange(0.9, 9, 0.4)]
eyes += [(x, 1.6, z) for x in np.arange(-88, 108, 5) for z in np.arange(-58, 108, 5) if not (-0.5 < x < 23 and -10.5 < z < 0.5)]
eyes += [(x, 1.6, z) for x in np.arange(-3, 26, 0.8) for z in (-14, -12, -10.8, 0.8, 2, 4)]
eyes += [(x, 1.6, z) for z in np.arange(-13, 3, 0.8) for x in (-4, -2, -0.8, 23.4, 24.5, 27)]
eyes = np.array(eyes)


def seen(t, double):
    normal = np.cross(t[1] - t[0], t[2] - t[0])
    size = np.linalg.norm(normal)
    if size < 1e-12:
        return False
    normal /= size
    middle = t.mean(0)
    front = eyes if double else eyes[(eyes - middle) @ normal > 1e-4]
    if not len(front):
        return False
    away = ((front - middle) ** 2).sum(1)
    near = np.argsort(away)[: min(400, len(front))]
    pick = [front[i] for i in rng.sample(list(near), min(70, len(near)))] + [front[rng.randrange(len(front))] for _ in range(50)]
    points = [middle, *(0.9 * p + 0.1 * middle for p in t)]
    for k, eye in enumerate(pick):
        p = points[k % 4]
        ray = Vector(p - eye)
        long = ray.length
        if tree.ray_cast(Vector(eye), ray.normalized(), long - 2e-3)[0] is None:
            return True
    return False


total = lost = 0
rows = []
for mesh, places in copies.items():
    corners, names, clear = kits[mesh]
    tops = places if len(places) < 5 else rng.sample(places, 4)
    never = [i for i in range(len(corners)) if not any(seen(c[i], clear[i][1]) for c in tops)]
    rows.append((len(never) * len(places), mesh, len(never), len(corners), len(places)))
    if mesh in detail:
        kinds = {}
        for i in never:
            n = np.cross(corners[i][1] - corners[i][0], corners[i][2] - corners[i][0])
            axis = int(np.abs(n).argmax())
            key = (names[i], "-+"[int(n[axis] > 0)] + "xyz"[axis])
            kinds.setdefault(key, []).append(corners[i].mean(0).round(2).tolist())
        for key, at in sorted(kinds.items(), key=lambda k: -len(k[1])):
            print("  UNSEEN", mesh, *key, len(at), at[:4])
for all_, mesh, never, of, times in sorted(rows, reverse=True):
    total, lost = total + of * times, lost + all_
    print(f"UNSEEN {mesh:22} {never:5} of {of:5}  x {times}")
print(f"UNSEEN all {lost} of {total}")
