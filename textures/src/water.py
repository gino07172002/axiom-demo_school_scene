"""`blender -b --factory-startup -P textures/src/water.py`: textures/water.png, small waves for
site/shaders/water.wgsl and stream.wgsl. It repeats every 3 m: in red and green how the surface leans
east and north (0.5: level, 1: by LEAN), in blue the light that the waves gather on a floor 1.2 m
below, a quarter of the picture's range being that of a still surface. The numbers are linear; the
file is sRGB, as the engine reads all pictures of materials."""
import math
import os

import bpy
import numpy as np

N, TILE, LEAN, DEPTH = 512, 3.0, 0.22, 1.2
random = np.random.default_rng(7)
yy, xx = np.mgrid[0:N, 0:N] * TILE / N
lean = np.zeros((2, N, N))
for _ in range(46):
    # Whole waves in a tile, or it would not repeat; most of them come from one side.
    turn, long = random.normal(0.7, 0.9), random.uniform(0.22, 1.3)
    k = np.round(np.array([math.cos(turn), math.sin(turn)]) * TILE / long) * 2 * math.pi / TILE
    if not k.any():
        continue
    slope = 0.0125 * random.uniform(0.6, 1.3) * (long / 0.6) ** 0.25
    wave = slope * np.cos(k[0] * xx + k[1] * yy + random.uniform(0, 2 * math.pi))
    lean += wave * (k / np.hypot(*k))[:, None, None]
print("steepest", np.abs(lean).max(), "usual", lean.std())
# Each point of the surface sends its light down, bent towards the upright by a quarter of its lean.
fine = 4
light = np.zeros((N, N))
for i in range(fine):
    for j in range(fine):
        shift = lambda a: a if not (i or j) else sum(
            np.roll(a, (-di, -dj), (0, 1)) * (w1 * w2)
            for di, w1 in ((0, 1 - i / fine), (1, i / fine)) for dj, w2 in ((0, 1 - j / fine), (1, j / fine)))
        x = xx + j * TILE / N / fine - shift(lean[0]) * 0.25 * DEPTH * 2.6
        y = yy + i * TILE / N / fine - shift(lean[1]) * 0.25 * DEPTH * 2.6
        at = (np.floor(y / TILE * N).astype(int) % N) * N + np.floor(x / TILE * N).astype(int) % N
        light += np.bincount(at.ravel(), minlength=N * N).reshape(N, N)
light /= light.mean()
soft = np.fft.fftfreq(N)
light = np.fft.ifft2(np.fft.fft2(light) * np.exp(-((soft[:, None] ** 2 + soft[None, :] ** 2) * 160))).real
print("light", light.min(), light.max(), np.percentile(light, [5, 50, 95]))
out = np.ones((N, N, 4), np.float32)
out[..., 0], out[..., 1] = (np.clip(0.5 + 0.5 * v / LEAN, 0, 1) for v in lean)
out[..., 2] = np.clip(light / 4, 0, 1)
out[..., :3] = np.where(out[..., :3] <= 0.0031308, out[..., :3] * 12.92, 1.055 * out[..., :3] ** (1 / 2.4) - 0.055)
image = bpy.data.images.new("water", N, N, alpha=False, is_data=True)
image.pixels.foreach_set(out.ravel())
image.filepath_raw = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "water.png")
image.file_format = "PNG"
image.save()
