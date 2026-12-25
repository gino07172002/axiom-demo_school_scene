"""How much pictures of the same cameras differ: `blender -b --factory-startup -P acceptance/differ.py
-- DIR_A DIR_B [OUT.png]`. Prints for every camera the share of pixels that differ by more than 8 of
255 and the largest difference; OUT shows them eight times as strong, one below the other."""
import os
import sys

import bpy
import numpy as np

a, b, *out = sys.argv[sys.argv.index("--") + 1 :]


def load(path):
    image = bpy.data.images.load(os.path.abspath(path))
    w, h = image.size
    px = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(px)
    bpy.data.images.remove(image)
    # Without the engine's bar at the top.
    return px.reshape(h, w, 4)[: h - 34, :, :3]


rows = []
for name in sorted(set(os.listdir(a)) & set(os.listdir(b))):
    if name.endswith(".png"):
        d = np.abs(load(os.path.join(a, name)) - load(os.path.join(b, name))).max(-1)
        print(f"DIFF {name[:-4]:34} {100 * (d > 8 / 255).mean():7.3f}%  largest {d.max() * 255:4.0f}  mean {d.mean() * 255:.3f}")
        rows.append(d[::2, ::2])
if out and rows:
    d = np.clip(np.concatenate(rows[::-1]) * 8, 0, 1)
    image = bpy.data.images.new("diff", d.shape[1], d.shape[0])
    px = np.ones((*d.shape, 4), np.float32)
    px[..., :3] = d[..., None]
    image.pixels.foreach_set(px.ravel())
    image.file_format = "PNG"
    image.save(filepath=os.path.abspath(out[0]))
