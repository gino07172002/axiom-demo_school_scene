"""Bakes the light of the lamps: `blender -b --factory-startup -P light.py -- OUT_DIR [ROOT [KIND...]]`.
With kinds of rooms only those are worked out and kept for the next run without: several can work
side by side.

Only a few lamps of the engine can shine, and nothing in a room casts a shadow in their light
(docs/ENGINE-GAPS.md E-02, E-03). So at night
all rooms have their light from pictures. For each kind of room (kit/rooms) and each thing in it
there is the light of the night sky, of the corridor's lamps and of its own, each worked out by
itself; the pictures of the four states of the lamps are sums of them. A room with a size stands
where the first building that has it says (site/buildings), and what is beside it there is its
corridor.

Writes OUT_DIR/light/rooms-*.hdr and OUT_DIR/light.json. What each picture depends on is kept beside
it in OUT_DIR/light/parts, and only what changed is worked out again."""
import glob
import hashlib
import json
import math
import os
import re
import sys
import time

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402

ATLAS = 2048
SAMPLES = 32
# Change this when the way it is worked out changes.
RECIPE = 13
# Materials with holes that have a colour. They keep no light off, but are seen in it.
FILMS = ("court.lines", "net", "wire")
# The walls where a building ends; every storey has them.
ENDS = ("end.west", "end.east")
# By picture: its name and size, so names must tell pictures apart.
AVERAGES = {}


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def several(one):
    """One of something or a list, as a list."""
    return one if isinstance(one, list) else [one]


def holds(on, level, levels):
    bottom, top = level == 0, level + 1 == levels
    return {"all": True, "bottom": bottom, "not_bottom": not bottom, "top": top, "not_top": not top}[on]


def share(w, h, d):
    """How much of what a point sees is a rectangle of that size, straight above it."""
    x, y = w / 2 / d, h / 2 / d
    p, q = math.sqrt(1 + x * x), math.sqrt(1 + y * y)
    return 4 / (2 * math.pi) * (x / p * math.atan(y / p) + y / q * math.atan(x / q))


class Scene:
    """Modules and lamps in Blender's space: x east, y north, z up."""

    def __init__(self, out):
        self.out = out
        self.meshes, self.objects, self.lamps = {}, [], {"corridor": [], "own": []}
        # By module, its faces with something of FILMS.
        self.films = {}
        # Where what is put up next belongs: a place and a turn, as in the descriptions.
        self.frame = ((0.0, 0.0, 0.0), 0.0)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = bpy.context.scene
        s.render.engine = "CYCLES"
        # The graphics card needs six seconds to begin, for every picture, and when it is short of
        # memory the picture stays black without a word.
        s.cycles.device = "CPU"
        s.cycles.samples = SAMPLES
        s.cycles.max_bounces = s.cycles.diffuse_bounces = 4
        s.cycles.use_adaptive_sampling = False
        s.cycles.seed = 1
        s.render.use_persistent_data = True
        # It would take the light of other tiles, too: layout.fill does it.
        s.render.bake.margin = 0
        s.render.bake.use_pass_color = False
        s.world = bpy.data.worlds.new("sky")

    def module(self, name):
        if name not in self.meshes:
            bpy.ops.object.select_all(action="DESELECT")
            bpy.ops.import_scene.gltf(filepath=os.path.join(self.out, "mesh", name + ".glb"))
            found = [o for o in bpy.context.selected_objects if o.type == "MESH"]
            assert len(found) == 1, (name, len(found))
            o = found[0]
            o.data.transform(o.matrix_world)
            thin = {i for i, m in enumerate(o.data.materials) if m.surface_render_method == "BLENDED"}
            films = {i for i in thin if re.sub(r"\.\d{3}$", "", o.data.materials[i].name) in FILMS}
            if films:
                self.films[name] = o.data.copy()
                self.keep(self.films[name], films)
            # Panes and the shade below things would keep light off.
            self.keep(o.data, set(range(len(o.data.materials))) - thin)
            for m in {m.name: m for m in o.data.materials}.values():
                self.plain(m)
            self.meshes[name] = o.data
            for other in list(bpy.context.selected_objects):
                bpy.data.objects.remove(other)
        return self.meshes[name]

    def keep(self, me, materials):
        b = bmesh.new()
        b.from_mesh(me)
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index not in materials], context="FACES")
        b.to_mesh(me)
        b.free()

    def plain(self, m):
        """Only what light needs to know: the average colour. Loading the pictures takes most of the time."""
        shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        color, ahead = np.array(shader.inputs["Base Color"].default_value[:3]), [shader.inputs["Base Color"]]
        if ahead[0].links:
            color = np.ones(3)
        while ahead:
            for link in ahead.pop().links:
                n = link.from_node
                if n.type == "TEX_IMAGE":
                    color = color * self.average(n.image)
                elif n.type == "MIX":
                    for given in (i for i in n.inputs if i.type == "RGBA" and i.enabled):
                        if given.links:
                            ahead.append(given)
                        else:
                            color = color * np.array(given.default_value[:3])
        m.node_tree.nodes.clear()
        out, flat = m.node_tree.nodes.new("ShaderNodeOutputMaterial"), m.node_tree.nodes.new("ShaderNodeBsdfDiffuse")
        flat.inputs["Color"].default_value = (*color, 1.0)
        m.node_tree.links.new(flat.outputs[0], out.inputs[0])

    def average(self, image):
        # Each file brings its own copies of the pictures.
        key = (image.name.split(".")[0], *image.size)
        if key not in AVERAGES:
            px = np.empty(len(image.pixels), np.float32)
            image.pixels.foreach_get(px)
            px = px.reshape(-1, image.channels)[::7, :3]
            if image.colorspace_settings.name == "sRGB":
                px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
            AVERAGES[key] = px.mean(axis=0)
        return AVERAGES[key]

    def put(self, name, x, z=0.0, at=(0, 0, 0), yaw=0.0):
        """`at` and `yaw` are those of the descriptions, in the engine's space."""
        o = bpy.data.objects.new(name, self.module(name))
        o["module"] = name
        o.location = self.point(x + at[0], z + at[1], at[2])
        o.rotation_euler = (0, 0, math.radians(yaw + self.frame[1]))
        bpy.context.collection.objects.link(o)
        self.objects.append(o)
        return o

    def point(self, x, y, z):
        """From the space of the descriptions, inside `frame`, to Blender's."""
        at, turn = self.frame[0], math.radians(self.frame[1])
        c, s = math.cos(turn), math.sin(turn)
        return (at[0] + x * c + z * s, -(at[2] - x * s + z * c), at[1] + y)

    def lamps_of(self, layer, lamps, x=0.0, z=0.0):
        for light in several(lamps["light"]):
            self.lamp(layer, light, x, z)

    def lamp(self, layer, light, x, z=0.0, width=None):
        w, h = width or light["size"][0], light["size"][1]
        data = bpy.data.lights.new("lamp", "AREA")
        data.shape, data.size, data.size_y = "RECTANGLE", w, h
        # As bright as in the engine at the height of a table: there light fades with (1 - d / range)^2.
        d = light["at"][1] - 0.75
        there = light["intensity"] * (1 - d / light["range"]) ** 2
        radiance = there / share(light["size"][0] if width is None else w, h, d)
        data.color = (1.0, 0.95, 0.86)
        data.energy = radiance * math.pi * w * h
        o = bpy.data.objects.new("lamp", data)
        o.location = self.point(x + light["at"][0], z + light["at"][1], light["at"][2])
        o.rotation_euler = (0, 0, math.radians(self.frame[1]))
        bpy.context.collection.objects.link(o)
        self.lamps[layer].append(o)

    def sky(self, ambient):
        tree = bpy.context.scene.world.node_tree
        if tree is None:
            bpy.context.scene.world.use_nodes = True
            tree = bpy.context.scene.world.node_tree
        tree.nodes.clear()
        out, light = tree.nodes.new("ShaderNodeOutputWorld"), tree.nodes.new("ShaderNodeBackground")
        ramp, place = tree.nodes.new("ShaderNodeValToRGB"), tree.nodes.new("ShaderNodeTexCoord")
        split, height = tree.nodes.new("ShaderNodeSeparateXYZ"), tree.nodes.new("ShaderNodeMapRange")
        height.inputs["From Min"].default_value = -1.0
        ramp.color_ramp.elements.new(0.5)
        for stop, at, key in zip(ramp.color_ramp.elements, (0.0, 0.5, 1.0), ("ground", "equator", "sky")):
            stop.position, stop.color = at, (*ambient[key], 1.0)
        light.inputs["Strength"].default_value = ambient.get("intensity", 1.0)
        for a, b in (
            (place.outputs["Generated"], split.inputs[0]), (split.outputs["Z"], height.inputs["Value"]),
            (height.outputs[0], ramp.inputs[0]), (ramp.outputs[0], light.inputs["Color"]), (light.outputs[0], out.inputs[0]),
        ):
            tree.links.new(a, b)
        self.light = light.inputs["Strength"]
        self.strength = self.light.default_value

    def bake(self, objects):
        """For everything in `objects`, by the same keys, one picture for each source of light."""
        kept = self.bake_faces(objects, False)
        films = {key: o for key, o in objects.items() if o["module"] in self.films}
        for key, more in (self.bake_faces(films, True) if films else {}).items():
            for name, a in more.items():
                if name in ("near", "joints"):
                    kept[key][name] = np.concatenate((kept[key][name], a))
                elif name != "tiles":
                    # Each face has a place of its own in the picture.
                    kept[key][name] = kept[key][name] + a
        return kept

    def bake_faces(self, objects, films):
        """What a white surface would send back in place of the faces that are `films` or of the others.
        All objects in one go, for the baker needs seconds to begin."""
        # Blender only now looks where things were put.
        bpy.context.view_layer.update()
        # Copies, so that others of their kind keep the light off without being baked on.
        copies, areas, wide = [], [], 0
        for key, o in objects.items():
            name = o["module"]
            side, tiles = KIT[name]["lit"], np.load(os.path.join(self.out, "light", "parts", name + ".npy"))
            me = (self.films[name] if films else o.data).copy()
            uv = np.empty(len(me.loops) * 2)
            me.uv_layers[1].data.foreach_get("uv", uv)
            uv, ids = uv.reshape(-1, 2), layout.owners(tiles, side)
            near, joints = layout.beside(me, uv, ids)
            uv = layout.spread(uv, tiles, ids) * side + (wide, 0)
            while me.uv_layers:
                me.uv_layers.remove(me.uv_layers[0])
            me.uv_layers.new(name="baker")
            copy = bpy.data.objects.new("baked", me)
            copy.matrix_world = o.matrix_world
            bpy.context.collection.objects.link(copy)
            copies.append((copy, uv))
            areas.append((key, wide, side, tiles, near, joints))
            wide += side
        high = max(area[2] for area in areas)
        for copy, uv in copies:
            copy.data.uv_layers[0].data.foreach_set("uv", (uv / (wide, high)).ravel())
        bpy.ops.object.select_all(action="DESELECT")
        for copy, _ in copies:
            copy.select_set(True)
        one = copies[0][0]
        bpy.context.view_layer.objects.active = one
        if len(copies) > 1:
            bpy.ops.object.join()
        image = bpy.data.images.new("bake", wide, high, float_buffer=True, is_data=True)
        nodes = []
        for m in {m.name: m for m in one.data.materials}.values():
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = image
            m.node_tree.nodes.active = node
            nodes.append((m.node_tree, node))
        for o in objects.values():
            o.hide_render = not films
        kept = {key: {} for key in objects}
        for source in ("sky", "corridor", "own"):
            if source != "sky" and not self.lamps[source]:
                continue
            self.light.default_value = self.strength if source == "sky" else 0.0
            for name, lamps in self.lamps.items():
                for lamp in lamps:
                    lamp.hide_render = name != source
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"})
            px = np.empty(wide * high * 4, np.float32)
            image.pixels.foreach_get(px)
            px = np.where(px[3::4, None] > 0, px.reshape(-1, 4)[:, :3], 0.0).reshape(high, wide, 3)
            assert px.any(), f"nothing has light: {', '.join(objects)}, {source}"
            for key, x, side, tiles, near, joints in areas:
                kept[key][source] = px[:side, x : x + side].copy()
                kept[key].update(tiles=tiles, near=near, joints=joints)
        for o in objects.values():
            o.hide_render = False
        for tree, node in nodes:
            tree.nodes.remove(node)
        bpy.data.images.remove(image)
        bpy.data.objects.remove(one)
        return kept


def in_the_dark(a):
    """Eyes get used to a room without lamps: what is almost black shows up to seven times brighter,
    what lies under the open sky as it is."""
    return a * (1 + 6 * np.exp(-a.mean(axis=2, keepdims=True) / 0.02))


def fill_row(s, first, last, bays, corridors, z=0.0, empty=()):
    """A storey from bay `first` to `last`: corridor everywhere, a small room beside it where the
    room that counts (bays 0 to `bays`) is not."""
    for i in range(first, last):
        s.put(corridors["kinds"]["window"]["mesh"], i * BAY, z)
        if not 0 <= i < bays or i in empty:
            s.put("small.shell", i * BAY, z)
            s.put("facade.window", i * BAY, z)


def corridor_lamp(s, corridors, first, last, z=0.0):
    for light in several(corridors["lamps"]["light"]):
        s.lamp("corridor", light, (first + last - 1) / 2 * BAY, z, (last - first - 1) * BAY + light["size"][0])


def a_sign():
    """Whatever is written on it, its faces are the same."""
    return min(n for n in KIT if n.startswith("sign."))


def furnish(s, uses, x=0.0, z=0.0, before=""):
    return {before + use["id"]: s.put(use["mesh"], x, z, use["at"], use.get("yaw", 0.0)) for use in uses}


def room(s, kind, corridors):
    """Builds the scene of a kind of room; what to bake, by its place in the description."""
    bays, lamps, targets, sometimes = kind["bays"], kind.get("lamps"), {}, []
    # Stairs have light from the storeys above and below; the last one is the roof.
    levels = range(4) if kind.get("stairs") else range(1)
    for level in levels:
        z, here = level * STOREY, {}
        if level < 3:
            fill_row(s, -2, bays + 2, bays, corridors, z)
            corridor_lamp(s, corridors, -2, bays + 2, z)
        for i in range(bays):
            here[f"facade/{i}"] = s.put(kind["facade"], i * BAY, z)
        if lamps:
            s.lamps_of("corridor" if lamps.get("group") else "own", lamps, 0.0, z)
            here["lamps"] = s.put(lamps["fixture"], 0.0, z)
        for n, part in enumerate(kind["parts"]):
            if len(levels) > 1 and not holds(part.get("on", "all"), level, len(levels)):
                continue
            name = part["mesh"].replace("{level}", str(level + 1))
            here[f"parts/{n}"] = s.put(name, 0.0, z, part.get("at", (0, 0, 0)), part.get("yaw", 0.0))
            if part.get("small") and part.get("on", "all") != "all":
                sometimes.append((f"parts/{n}", here[f"parts/{n}"]))
        if level == 3 and kind.get("roof"):
            here["roof"] = s.put(kind["roof"]["mesh"], 0.0, z)
            here.update(furnish(s, kind["roof"].get("use", []), z=z, before="roof/"))
        here.update(furnish(s, kind.get("use", []), z=z))
        if kind.get("sign"):
            here["sign"] = s.put(a_sign(), 0.0, z, kind["sign"])
        # Of those that stand on several storeys the one in the middle; but no flight leads up from
        # the last storey, and none keeps the light off its walls.
        if level == 3:
            here.update({place + "/top": here.pop(place) for place in targets if place in here})
        targets = {**targets, **here} if level < 2 else {**here, **targets}
    for n, part in enumerate(kind["parts"]):
        if part.get("far"):
            o = s.put(part["far"], 0.0, 0.0, part.get("at", (0, 0, 0)), part.get("yaw", 0.0))
            targets[f"parts/{n}/far"] = (o, targets[f"parts/{n}"])
    # A picture hangs on the wall of one storey only: the wall must not look on all of them as if.
    for place, o in sometimes:
        o.hide_render = True
        if targets[place] == o:
            targets[place] = (o, None)
    return targets


def stand(s, space):
    s.frame = (space["at"], space.get("yaw", 0.0))


def space_of(s, kind, space, building, kinds):
    """The same for a room that stands in `building` as `space`, among the other rooms there."""
    for part in building.get("parts", []):
        s.put(part["mesh"], 0.0, 0.0, part.get("at", (0, 0, 0)), part.get("yaw", 0.0))
    for other in building["spaces"]:
        if other["id"] == space["id"]:
            continue
        there = kinds[other["room"]]
        stand(s, other)
        whole = other["id"] == space.get("beside")
        for part in there["parts"]:
            if whole or part["mesh"].endswith(".shell"):
                s.put(part["mesh"], 0.0, 0.0, part.get("at", (0, 0, 0)), part.get("yaw", 0.0))
        furnish(s, there.get("use", []))
        if whole:
            s.lamps_of("corridor", there["lamps"])
            s.put(there["lamps"]["fixture"], 0.0)
    stand(s, space)
    targets, lamps = {}, kind.get("lamps")
    if lamps:
        s.lamps_of("corridor" if lamps.get("group") else "own", lamps)
        targets["lamps"] = s.put(lamps["fixture"], 0.0)
    for n, part in enumerate(kind["parts"]):
        where = (0.0, 0.0, part.get("at", (0, 0, 0)), part.get("yaw", 0.0))
        targets[f"parts/{n}"] = s.put(part["mesh"].replace("{level}", "1"), *where)
        if part.get("far"):
            targets[f"parts/{n}/far"] = (s.put(part["far"], *where), targets[f"parts/{n}"])
    targets.update(furnish(s, kind.get("use", [])))
    if kind.get("sign"):
        targets["sign"] = s.put(a_sign(), 0.0, 0.0, kind["sign"])
    return targets


def described(kind, corridors):
    """By place, the model that the description names there; for the corridor `kind` is None."""
    if not kind:
        found = {}
        for sort, part in corridors["kinds"].items():
            found.update({sort: part["mesh"], f"{sort}/lamps": corridors["lamps"]["fixture"]})
            found.update({f"{sort}/{use['id']}": use["mesh"] for use in part.get("use", [])})
        return {**found, **{end: end for end in ENDS}}
    found = {f"facade/{i}": kind["facade"] for i in range(kind.get("bays", 0))}
    for n, part in enumerate(kind["parts"]):
        found.update({f"parts/{n}": part["mesh"], f"parts/{n}/far": part.get("far")})
    if kind.get("lamps"):
        found["lamps"] = kind["lamps"]["fixture"]
    found.update({use["id"]: use["mesh"] for use in kind.get("use", [])})
    if kind.get("roof"):
        found["roof"] = kind["roof"]["mesh"]
        found.update({"roof/" + use["id"]: use["mesh"] for use in kind["roof"].get("use", [])})
    # What is written on it does not matter.
    found["sign"] = "sign"
    return found


def layers(s, targets):
    # What stands in for something else, or is only sometimes there, is away while the others are baked.
    stand_ins = {name: t for name, t in targets.items() if isinstance(t, tuple)}
    for o, _ in stand_ins.values():
        o.hide_render = True
    done = s.bake({name: o for name, o in targets.items() if name not in stand_ins})
    for name, (o, instead) in stand_ins.items():
        if instead:
            instead.hide_render = True
        done.update(s.bake({name: o}))
        o.hide_render = True
        if instead:
            instead.hide_render = False
    return done


def digest(out, names, *what):
    h = hashlib.sha1(json.dumps([RECIPE, SAMPLES, *what], sort_keys=True).encode())
    for name in sorted(names):
        with open(os.path.join(out, "mesh", name + ".glb"), "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def write_hdr(path, a):
    """Radiance RGBE; every scanline as runs that repeat nothing."""
    high = np.maximum(a.max(axis=2), 1e-9)
    fraction, power = np.frexp(high)
    scale = np.where(high < 1e-8, 0.0, fraction * 256.0 / high)
    rgbe = np.zeros((*high.shape, 4), np.uint8)
    rgbe[..., :3] = np.clip(a * scale[..., None], 0, 255)
    rgbe[..., 3] = np.where(high < 1e-8, 0, power + 128)
    rows, width = a.shape[0], a.shape[1]
    out = bytearray(f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {rows} +X {width}\n".encode())
    for row in rgbe:
        out += bytes((2, 2, width >> 8, width & 255))
        for channel in range(4):
            line = row[:, channel].tobytes()
            for k in range(0, width, 128):
                run = line[k : k + 128]
                out += bytes((len(run),)) + run
    with open(path, "wb") as f:
        f.write(out)


def pack(blocks):
    """Puts (key, picture) into as few squares of ATLAS as it takes, the tallest first, each as high up
    as it goes; where each is."""
    sheets, full, places = [], [], {}
    for key, a in sorted(blocks, key=lambda p: (-p[1].shape[0], -p[1].shape[1], p[0])):
        rows, columns = a.shape[:2]
        for n in range(len(sheets) + 1):
            if n == len(sheets):
                sheets.append(np.zeros((ATLAS, ATLAS, 3), np.float32))
                full.append(np.zeros(ATLAS, np.int64))  # how far down each column is taken
            steps = np.flatnonzero(np.diff(full[n])) + 1
            starts = {0, ATLAS - columns, *steps.tolist(), *(steps - columns).tolist()}
            y, x = min((int(full[n][x : x + columns].max()), x) for x in starts if 0 <= x <= ATLAS - columns)
            if y + rows <= ATLAS:
                break
        sheets[n][y : y + rows, x : x + columns] = a
        full[n][x : x + columns] = y + rows
        places[key] = (n, x, y)
    return sheets, places


def main():
    global BAY, STOREY, KIT
    args = sys.argv[sys.argv.index("--") + 1 :]
    out = args[0]
    root = args[1] if len(args) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    started = time.time()
    kit = read(os.path.join(out, "modules.json"))
    BAY, STOREY, KIT = kit["bay"], kit["storey"], kit["modules"]
    corridors = read(os.path.join(root, "kit", "corridors.json"))
    night = next(t for t in read(os.path.join(root, "site", "presentation.json"))["times"] if not t.get("daylight"))
    ambient = night["environment"]["ambient"]
    beside = {"small.shell", "facade.window", *(k["mesh"] for k in corridors["kinds"].values())}
    parts = os.path.join(out, "light", "parts")
    os.makedirs(parts, exist_ok=True)
    kinds = {os.path.splitext(os.path.basename(p))[0]: read(p) for p in sorted(glob.glob(os.path.join(root, "kit", "rooms", "*.json")))}
    campus = read(os.path.join(root, "site", "campus.json"))
    buildings = [read(os.path.join(root, "site", "buildings", b["file"] + ".json")) for b in campus["buildings"]]
    # Where each room with a size stands.
    spaces = {}
    for building in buildings:
        for space in building.get("spaces", []):
            if "size" in kinds.get(space["room"], {}):
                spaces.setdefault(space["room"], (space, building))
    # One that stands nowhere has no light.
    kinds = {name: kind for name, kind in kinds.items() if "size" not in kind or name in spaces}
    names = [*kinds, "corridor"]
    found = {}
    for name in [n for n in names if len(args) < 3 or n in args[2:]]:
        kind = kinds.get(name)
        if kind:
            uses = {p["mesh"] for p in kind["parts"] + kind.get("use", [])} | {p["far"] for p in kind["parts"] if p.get("far")}
            roof = kind.get("roof", {})
            uses |= {roof["mesh"], *(use["mesh"] for use in roof.get("use", []))} if roof else set()
            uses = {u.replace("{level}", str(n)) for u in uses for n in range(1, 5)} | {kind[k]["fixture"] for k in ("lamps",) if k in kind}
            uses |= {kind["facade"]} if "facade" in kind else set()
            uses |= {a_sign()} if kind.get("sign") else set()
            # Not all numbers exist; room() only puts up those that do.
            uses &= set(KIT)
            places = [[p[k] for k in ("mesh", "far", "at", "yaw", "on", "small") if k in p] for p in kind["parts"] + kind.get("use", []) + roof.get("use", [])]
            if name in spaces:
                space, building = spaces[name]
                around, others = set(), []
                for other in (kinds[o["room"]] for o in building["spaces"]):
                    around |= {p["mesh"] for p in other["parts"] + other.get("use", [])}
                    others.append([other["parts"], other.get("use"), other.get("lamps")])
                around |= {p["mesh"] for p in building.get("parts", [])}
                key = digest(out, (uses | around) & set(KIT), places, space, building, others, kind.get("sign"), kind.get("lamps"), ambient)
            else:
                key = digest(out, uses | beside, places, kind["bays"], kind.get("stairs"), kind.get("sign"), kind.get("lamps"), corridors["lamps"], ambient)
        else:
            uses = {use["mesh"] for k in corridors["kinds"].values() for use in k.get("use", [])}
            key = digest(out, uses | beside | {corridors["lamps"]["fixture"], *ENDS}, corridors, ambient)
        file = os.path.join(parts, name + ".npz")
        if os.path.exists(file):
            kept = np.load(file)
            if str(kept["digest"]) == key:
                found[name] = kept
                continue
        begun = time.time()
        s = Scene(out)
        s.sky(ambient)
        if name in spaces:
            result = layers(s, space_of(s, kind, *spaces[name], kinds))
        elif kind:
            result = layers(s, room(s, kind, corridors))
        else:
            result = {}
            fill_row(s, -3, 3, 0, corridors)
            corridor_lamp(s, corridors, -3, 3)
            middle = next(o for o in s.objects if o["module"] == corridors["kinds"]["window"]["mesh"] and abs(o.location.x) < 0.01)
            middle.hide_render = True
            for sort, part in corridors["kinds"].items():
                there = {sort: s.put(part["mesh"], 0.0), f"{sort}/lamps": s.put(corridors["lamps"]["fixture"], 0.0)}
                there.update(furnish(s, part.get("use", []), before=sort + "/"))
                result.update(layers(s, there))
                for o in there.values():
                    o.hide_render = True
            for end, first in zip(ENDS, (0, -4)):
                s = Scene(out)
                s.sky(ambient)
                fill_row(s, first, first + 4, 0, corridors)
                corridor_lamp(s, corridors, first, first + 4)
                result.update(s.bake({end: s.put(end, 0.0)}))
        flat = {f"{place}|{source}": a for place, by in result.items() for source, a in by.items()}
        np.savez_compressed(file, digest=key, **flat)
        found[name] = np.load(file)
        print(f"LIGHT {name}: {len(result)} things in {time.time() - begun:.0f}s", flush=True)
    if len(args) > 2:
        return
    # The states of one thing lie together, so that the game only has to look elsewhere in a file.
    blocks, shapes, index = [], {}, {}
    for name, kept in found.items():
        for place in sorted({k.split("|")[0] for k in kept.files if "|" in k}):
            layer = {k.split("|")[1]: kept[k] for k in kept.files if k.startswith(place + "|")}
            tiles, near, joints = (layer.pop(k) for k in ("tiles", "near", "joints"))
            known = sum(layer.values()).any(axis=2)
            # All layers at once, as more colours: that is faster.
            a = layout.fill(np.concatenate(list(layer.values()), axis=2), known, tiles, near)
            a = np.concatenate([layout.calm(part, tiles) for part in np.split(a, len(layer), axis=2)], axis=2)
            # The first row of a picture in a file is the uppermost.
            a = layout.join(a, tiles, joints)[::-1]
            layer = dict(zip(layer, np.split(a, len(layer), axis=2)))
            layer["sky"] = in_the_dark(layer["sky"])
            side = layer["sky"].shape[0]
            # Tiles are laid from the lowest row on; what is empty above them is left out.
            empty = int(np.argmax(sum(layer.values()).any(axis=(1, 2))))
            layer = {k: a[empty:] for k, a in layer.items()}
            block = layer["sky"]
            if "corridor" in layer:
                block = np.concatenate((block, block + layer["corridor"]), axis=1)
            if "own" in layer:
                block = np.concatenate((block, block + np.tile(layer["own"], (1, block.shape[1] // side, 1))))
            blocks.append(((name, place), block))
            shapes[name, place] = (side, empty, "own" in layer, "corridor" in layer)
    sheets, places = pack(blocks)
    meshes = {name: described(kinds.get(name), corridors) for name in names}
    for name, place in sorted(places):
        sheet, x, y = places[name, place]
        side, empty, own, beside = shapes[name, place]
        rows, columns = [0, side - empty if own else 0], [0, side if beside else 0]
        # Night sky, the corridor's lamps, its own, both.
        states = [[side / ATLAS, side / ATLAS, (x + dx) / ATLAS, (y - empty + dy) / ATLAS] for dy in rows for dx in columns]
        index.setdefault(name, {})[place] = {"mesh": meshes[name][place.removesuffix("/top")], "map": f"rooms-{sheet}", "states": states}
    for i, sheet in enumerate(sheets):
        used = max(y for y in range(ATLAS) if sheet[y].any()) + 1
        write_hdr(os.path.join(out, "light", f"rooms-{i}.hdr"), sheet)
        print(f"LIGHT rooms-{i}: {used} of {ATLAS} rows, mean {sheet[:used].mean():.3f}, highest {sheet.max():.2f}")
    # An earlier run may have needed more of them.
    for path in glob.glob(os.path.join(out, "light", "rooms-*.hdr")):
        if int(os.path.basename(path)[len("rooms-") : -len(".hdr")]) >= len(sheets):
            os.remove(path)
    text = {"maps": [f"rooms-{i}" for i in range(len(sheets))], "rooms": index}
    with open(os.path.join(out, "light.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(text, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"LIGHT {len(blocks)} things in {len(sheets)} files, {time.time() - started:.0f}s")


main()
