"""Final previews: models on a plain ground, strong warm sun, blue sky.

Run after the exports: every model is loaded from its own GLB, so the
pictures show the delivered files.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

import kit

V = Vector
OUT = os.path.join(kit.ROOT, "previews")


def load(name, at=(0, 0, 0), turn=0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, f"{name}.glb"))
    for obj in [o for o in bpy.data.objects if o not in before and o.parent is None]:
        obj.rotation_mode = "XYZ"
        obj.location = V(at) + obj.location
        obj.rotation_euler.z += math.radians(turn)


# name: (models as (file, position, turn), eye, target, lens)
SHOTS = {
    "taxi": ([("taxi", (0, 0, 0), 0)], (3.9, -5.4, 2.35), (0, -.05, .72), 52),
    "casa_candelaria": ([("casa_candelaria", (0, 0, 0), 0)], (7.6, -14.6, 3.3), (0, -.6, 3.15), 39),
    "zombie_ruana": ([("zombie_ruana", (0, 0, 0), 0)], (.95, -3.95, 1.45), (0, -.12, .80), 43),
    "bus_articulado": ([("bus_articulado", (0, 0, 0), 0)], (12.5, -22, 5.6), (.1, -2.4, 1.2), 46),
    "carrito_arepas": ([("carrito_arepas", (0, 0, 0), 0)], (2.9, -5.6, 2.2), (0, 0, 1.18), 50),
    "zombies_fondo": ([("zombie_hincha", (-.75, 0, 0), 10), ("zombie_senora", (.75, 0, 0), -8)], (.6, -4.6, 1.45), (0, -.1, .84), 55),
    "casas": ([("casa_ocre", (-10.2, 0, 0), 0), ("casa_blanca", (-3.9, 0, 0), 0), ("casa_terracota", (3.6, 0, 0), 0), ("casa_verde", (10.0, 0, 0), 0)], (3.5, -27, 3.2), (.5, 0, 3.0), 32),
    "lineup": ([("casa_candelaria", (0, 3.2, 0), 0), ("taxi", (1.75, -3.7, 0), 48), ("zombie_ruana", (-1.75, -4.4, 0), 12)], (.9, -13.8, 2.3), (0, 0, 2.45), 34),
}

if __name__ == "__main__":
    for name in kit.args() or SHOTS:
        kit.reset()
        models, eye, target, lens = SHOTS[name]
        for model in models:
            load(*model)
        kit.stage()
        bpy.data.objects["sun"].data.energy = 4.6
        kit.shoot(os.path.join(OUT, f"{name}.png"), eye, target, lens, (1600, 1000), 128)
        print("SHOT", name)
