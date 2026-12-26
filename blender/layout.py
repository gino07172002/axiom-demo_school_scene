"""Where on a square picture each place of a model has its light.

A model has thousands of small faces and the picture few texels, so they are not laid out like a
drawing: what lies in one plane and touches becomes a tile of whole texels, one at least, and the
edges of a tile are at the middle of its outer texels. So nothing lies between texels, no tile reads
from its neighbour, and none need space around them."""
import math

import numpy as np

# How far, in texels, a tile of a single one still reaches: from this one can tell where in it a place is.
LEAST = 0.02


def _tiles(me):
    """The faces that lie in one plane and touch: lists of (face, its corners in the plane)."""
    planes = {}
    for f in me.polygons:
        n = f.normal
        along = (1.0, 0.0) if abs(n.z) > 0.999 else (-n.y / math.hypot(n.x, n.y), n.x / math.hypot(n.x, n.y))
        up = (-n.z * along[1], n.z * along[0], n.x * along[1] - n.y * along[0])
        at = []
        for v in f.vertices:
            p = me.vertices[v].co
            at.append((p.x * along[0] + p.y * along[1], p.x * up[0] + p.y * up[1] + p.z * up[2]))
        key = (*(round(c, 3) for c in n), round(n.dot(me.vertices[f.vertices[0]].co), 3))
        a, b = zip(*at)
        planes.setdefault(key, []).append((f.index, at, min(a), min(b), max(a), max(b)))
    found = []
    for faces in planes.values():
        faces.sort(key=lambda f: f[2])
        parent = list(range(len(faces)))

        def top(i):
            while parent[i] != i:
                parent[i] = i = parent[parent[i]]
            return i

        near = 0.002
        for i, (_, _, a0, b0, a1, b1) in enumerate(faces):
            for j in range(i + 1, len(faces)):
                if faces[j][2] > a1 + near:
                    break
                if faces[j][3] <= b1 + near and faces[j][5] >= b0 - near:
                    parent[top(j)] = top(i)
        together = {}
        for i, f in enumerate(faces):
            together.setdefault(top(i), []).append(f)
        for tile in together.values():
            # Of a frame, mostly the hole would be laid out, and its thin sides lie between texels.
            area = (max(f[4] for f in tile) - min(f[2] for f in tile)) * (max(f[5] for f in tile) - min(f[3] for f in tile))
            filled = sum(me.polygons[f[0]].area for f in tile)
            found += [tile] if filled > 0.4 * area else [[f] for f in tile]
    return found


def _pack(sizes, density, side):
    """Rows of tiles, the highest first; (x, y, columns, rows, turned) of each, or None."""
    cells = []
    for i, (w, h) in enumerate(sizes):
        columns, rows = (1 if s * density < 0.35 else math.ceil(s * density) + 1 for s in (w, h))
        turned = rows > columns
        if turned:
            columns, rows = rows, columns
        if columns > side:
            return None
        cells.append((rows, columns, i, turned))
    places = [None] * len(sizes)
    x = y = high = 0
    for rows, columns, i, turned in sorted(cells, key=lambda c: (-c[0], -c[1], c[2])):
        if x + columns > side:
            x, y, high = 0, y + high, 0
        if y + rows > side:
            return None
        places[i] = (x, y, columns, rows, turned)
        x, high = x + columns, max(high, rows)
    return places


def lay_out(me, side, name):
    """Adds the coordinates "open" for a picture of side x side texels, or for the smallest one with
    a texel for each tile if `side` is 0. Returns the side and the tiles: (x, y, columns, rows)."""
    tiles = _tiles(me)
    boxes = [(min(f[2] for f in t), min(f[3] for f in t), max(f[4] for f in t), max(f[5] for f in t)) for t in tiles]
    sizes = [(a1 - a0, b1 - b0) for a0, b0, a1, b1 in boxes]
    low, high = 0.0, 400.0
    if not side:
        side, high = math.ceil(math.sqrt(len(tiles))), 0.0
    places = _pack(sizes, low, side)
    assert places, f"{name}: {side} x {side} texels are too few for {len(tiles)} tiles"
    # As many texels to a metre as there is space for.
    for _ in range(16 if high else 0):
        middle = (low + high) / 2
        packed = _pack(sizes, middle, side)
        if packed:
            low, places = middle, packed
        else:
            high = middle
    uv = np.zeros((len(me.loops), 2))

    def within(s, size, n):
        share = s / size if size > 1e-6 else 0.5
        return 0.5 + share * (n - 1) if n > 1 else 0.5 + (share - 0.5) * LEAST

    for tile, (a0, b0, _, _), size, (x, y, columns, rows, turned) in zip(tiles, boxes, sizes, places):
        for index, at, *_ in tile:
            for loop, (a, b) in zip(me.polygons[index].loop_indices, at):
                p, q = (a - a0, size[0]), (b - b0, size[1])
                if turned:
                    p, q = q, p
                uv[loop] = (x + within(*p, columns)) / side, (y + within(*q, rows)) / side
    me.uv_layers.new(name="open").data.foreach_set("uv", uv.ravel())
    print(f"KIT {name}: {len(tiles)} tiles, {low:.1f} texels to a metre")
    return side, np.array([p[:4] for p in places], np.int32)


def owners(tiles, side):
    """Which tile each texel belongs to, -1 for none; the first row is the lowest."""
    ids = np.full((side, side), -1, np.int32)
    for i, (x, y, columns, rows) in enumerate(tiles):
        ids[y : y + rows, x : x + columns] = i
    return ids


def spread(uv, tiles, ids):
    """The same coordinates with every tile as large as its texels, for the baker: it only sees
    faces that cover the middle of a texel."""
    side = ids.shape[0]
    p = uv * side
    cell = np.clip(p.astype(int), 0, side - 1)
    tile = tiles[ids[cell[:, 1], cell[:, 0]]]
    at, n = tile[:, :2], tile[:, 2:]
    inner = p - at - 0.5
    share = np.where(n > 1, inner / np.maximum(n - 1, 1), inner / LEAST + 0.5)
    return (at + np.clip(share, 0, 1) * n) / side


def gather(picture, tiles, side, times):
    """Brings a picture baked on `spread` coordinates, of side * times texels, to where the model's
    own coordinates look."""
    out = np.zeros_like(picture)
    for x, y, columns, rows in tiles:
        def look(start, n):
            inner = (np.arange(n * times) + 0.5) / times - 0.5
            share = np.clip(inner / (n - 1), 0, 1) if n > 1 else np.full(n * times, 0.5)
            return start * times + np.minimum((share * n * times).astype(int), n * times - 1)

        out[y * times : (y + rows) * times, x * times : (x + columns) * times] = picture[np.ix_(look(y, rows), look(x, columns))]
    return out


def beside(me, uv, ids):
    """Pairs of tiles that share a corner of the model, and pairs of texels where something round
    goes on from one tile to the next: (tile, texel, other texel). `uv`: the coordinates `spread` got."""
    side = ids.shape[0]
    cell = np.clip((uv * side).astype(int), 0, side - 1)
    texel = cell[:, 1] * side + cell[:, 0]
    tile = ids.ravel()[texel]
    corners = {}
    for f in me.polygons:
        for loop in f.loop_indices:
            at = tuple(round(c, 3) for c in me.vertices[me.loops[loop].vertex_index].co)
            corners.setdefault(at, []).append((int(tile[loop]), int(texel[loop]), f.normal))
    pairs, joints = set(), set()
    for found in corners.values():
        for a, p, n in found:
            for b, q, m in found:
                if a != b:
                    pairs.add((a, b))
                    if n.dot(m) > 0.7:
                        joints.add((a, p, q))
    return np.array(sorted(pairs), np.int32).reshape(-1, 2), np.array(sorted(joints), np.int32).reshape(-1, 3)


def fill(a, known, tiles, near):
    """Gives light to texels that have none: those that no face covers and those inside something.
    They get it from their neighbours in the tile, or a whole tile from the tiles beside it."""
    a, known = np.where(known[..., None], a, 0.0), known.astype(np.float32)
    ids = owners(tiles, a.shape[0]).ravel()
    ids = np.where(ids < 0, len(tiles), ids)
    count = np.bincount(ids, known.ravel(), len(tiles) + 1)[:-1]
    means = np.stack([np.bincount(ids, a[..., c].ravel(), len(tiles) + 1)[:-1] for c in range(a.shape[2])], 1)
    means /= np.maximum(count, 1)[:, None]
    for x, y, columns, rows in tiles[(count > 0) & (count < tiles[:, 2] * tiles[:, 3])]:
        t, k = a[y : y + rows, x : x + columns], known[y : y + rows, x : x + columns]
        while not k.all():
            p, q = np.pad(t, ((1, 1), (1, 1), (0, 0))), np.pad(k, 1)
            total = p[1:-1, :-2] + p[1:-1, 2:] + p[:-2, 1:-1] + p[2:, 1:-1]
            near_by = q[1:-1, :-2] + q[1:-1, 2:] + q[:-2, 1:-1] + q[2:, 1:-1]
            new = (k == 0) & (near_by > 0)
            t[new] = total[new] / near_by[new][:, None]
            k[new] = 1
    for i in np.flatnonzero(count == 0):
        others = near[near[:, 0] == i, 1]
        others = others[count[others] > 0]
        x, y, columns, rows = tiles[i]
        a[y : y + rows, x : x + columns] = means[others].mean(0) if len(others) else 0.0
    return a


def soften(a, tiles, times):
    """Spreads what each texel has over its neighbours in the same tile."""
    ids = owners(tiles, a.shape[0])
    steps = []
    for axis, n in ((0, tiles[:, 3]), (1, tiles[:, 2])):
        # Only along sides of three texels or more; at an edge a texel is its own neighbour.
        wide = np.append(n >= 3, False)[ids]
        here = np.arange(ids.size).reshape(ids.shape)
        before, after = here.copy(), here.copy()
        same = (np.diff(ids, axis=axis) == 0) & (wide[1:] if axis == 0 else wide[:, 1:])
        if axis == 0:
            before[1:][same], after[:-1][same] = here[:-1][same], here[1:][same]
        else:
            before[:, 1:][same], after[:, :-1][same] = here[:, :-1][same], here[:, 1:][same]
        steps.append((before.ravel(), after.ravel()))
    t = a.reshape(ids.size, -1)
    for _ in range(times):
        for before, after in steps:
            t = (t[before] + 2 * t + t[after]) / 4
    return t.reshape(a.shape)


def join(a, tiles, joints):
    """Lets light go over from one small tile of something round to the next: each has a brightness
    of its own, and its edges would show. Where tiles meet they get what they have on average."""
    if not len(joints):
        return a
    a, side = a.copy(), a.shape[0]
    flat = a.reshape(-1, a.shape[2])
    small = (tiles[:, 2:] <= 6).all(axis=1)
    joints = joints[small[joints[:, 0]]]
    here, which = np.unique(joints[:, 1], return_inverse=True)
    count = np.bincount(which)[:, None]
    owner = np.zeros(len(here), int)
    owner[which] = joints[:, 0]
    # How much each texel of a tile follows each of those where it meets others.
    follow = []
    order = np.argsort(owner, kind="stable")
    for group in np.split(order, np.flatnonzero(np.diff(owner[order])) + 1) if len(order) else []:
        x, y, columns, rows = tiles[owner[group[0]]]
        v, u = (g.ravel() for g in np.mgrid[y : y + rows, x : x + columns])
        far = (v[:, None] - here[group] // side) ** 2 + (u[:, None] - here[group] % side) ** 2
        share = 1 / (far + 1e-3)
        follow.append((v * side + u, share / share.sum(axis=1, keepdims=True), group))
    for _ in range(3):
        others = np.stack([np.bincount(which, flat[joints[:, 2], c]) for c in range(a.shape[2])], 1)
        change = (flat[here] + others) / (1 + count) - flat[here]
        for texels, share, group in follow:
            flat[texels] += share @ change[group]
    return a


def calm(a, tiles):
    """Takes the grain of few samples out: small differences are grain, large ones edges of shadows."""
    little, much = soften(a, tiles, 2), soften(a, tiles, 10)
    apart = np.abs(little - much).max(axis=2, keepdims=True) / (much.max(axis=2, keepdims=True) + 1e-4)
    share = np.clip((apart - 0.1) / 0.15, 0, 1)
    return much + (little - much) * share
