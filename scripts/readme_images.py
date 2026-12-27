"""Makes docs/images from acceptance/out: cuts the engine's development bar off and writes JPEG.

blender -b --factory-startup -P scripts/readme_images.py [-- NAME...]
"""
import os
import sys

import bpy
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIDTH = 1200
# name: (picture, pixels to cut off the top)
PICTURES = {
    "title": ("live/title", 54),
    "classroom-morning": ("shots/morning-classroom-back", 34),
    "classroom-noon": ("shots/noon-classroom-back", 34),
    "classroom-evening": ("shots/evening-classroom-back", 34),
    "classroom-night": ("shots/night-classroom-back", 34),
    "corridor-morning": ("shots/morning-corridor-1f", 34),
    "facade-noon": ("shots/noon-facade-near", 34),
    "toilet-noon": ("shots/noon-men-near", 34),
    "council-noon": ("shots/noon-council-board", 34),
    "store-noon": ("shots/noon-store-window", 34),
    "roof-evening": ("shots/evening-roof-fence", 34),
    "stairs-noon": ("shots/noon-stairs-up", 34),
    "facade-night": ("shots/night-facade-south", 34),
    "facade-odd": ("shots/admin-odd", 34),
    "classroom-dark": ("shots/2-2-near", 34),
    "entrance-noon": ("shots/noon-entrance-front", 34),
    "lockers-evening": ("shots/evening-entrance-lockers", 34),
    "staff-noon": ("shots/noon-staff-near", 34),
    "principal-noon": ("shots/noon-principal-desk", 34),
    "health-noon": ("shots/noon-arrive-health", 34),
    "court-morning": ("shots/morning-court", 34),
    "library-noon": ("shots/noon-library-tables", 34),
    "music-noon": ("shots/noon-music-piano", 34),
    "science-noon": ("shots/noon-science-benches", 34),
    "kitchen-noon": ("shots/noon-kitchen-islands", 34),
    "computer-noon": ("shots/noon-computer-rows", 34),
    "radio-night": ("shots/night-radio-desk", 34),
    "prep-noon": ("shots/noon-prep-bench", 34),
    "film-night": ("shots/night-film-screen", 34),
    "gym-morning": ("shots/morning-gym-court", 34),
    "stage-noon": ("shots/noon-gym-stage", 34),
    "gallery-evening": ("shots/evening-gym-gallery", 34),
    "gymstore-noon": ("shots/noon-gym-store", 34),
    "changing-noon": ("shots/noon-gym-men", 34),
    "club-night": ("shots/night-gym-club", 34),
    "gym-night": ("shots/night-gym-south", 34),
    "way-evening": ("shots/evening-gym-way", 34),
    "pool-morning": ("shots/morning-pool-deck", 34),
    "water-morning": ("shots/morning-pool-surface", 34),
    "shower-noon": ("shots/noon-pool-shower-on", 34),
    "plant-noon": ("shots/noon-pool-plant", 34),
    "poolroom-noon": ("shots/noon-pool-men", 34),
    "pool-night": ("shots/night-pool-far", 34),
    "above-noon": ("shots/noon-out-above", 34),
    "avenue-noon": ("shots/noon-out-avenue", 34),
    "gate-evening": ("shots/evening-out-gate", 34),
    "podium-noon": ("shots/noon-out-podium", 34),
    "bikes-night": ("shots/night-out-bikes", 34),
    "hoops-noon": ("shots/noon-out-hoops", 34),
    "yard-evening": ("shots/evening-out-yard", 34),
    "clubs-morning": ("shots/morning-clubs-front", 34),
    "band-morning": ("shots/morning-clubs-band", 34),
    "map-campus": ("live/map-campus", 0),
    "map-level": ("live/map-office", 0),
    "prompt-door": ("live/prompt-door", 100),
}
only = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else PICTURES
for name in only:
    source, cut = PICTURES[name]
    image = bpy.data.images.load(os.path.join(ROOT, "acceptance", "out", source + ".png"))
    w, h = image.size
    pixels = np.empty(w * h * 4, np.float32)
    image.pixels.foreach_get(pixels)
    # Rows run from the bottom up.
    pixels = pixels.reshape(h, w, 4)[: h - cut]
    out = bpy.data.images.new(name, w, h - cut)
    out.pixels.foreach_set(pixels.ravel())
    out.scale(WIDTH, round((h - cut) * WIDTH / w))
    out.file_format = "JPEG"
    out.save(filepath=os.path.join(ROOT, "docs", "images", name + ".jpg"), quality=86)
