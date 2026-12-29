"""The metal barrier that closes a street for a while: light, a bus knocks it over.

Runs along X, its middle at the origin on the ground. Run: blender ... --python valla.py
Writes art/models/valla.glb and nothing else.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kit
from ayuelos import bar
from kit import Part

LONG, TALL = 2.3, 1.10


def barrier():
    part, x = Part(), LONG / 2 - .03
    for a, b in (((-x, 0, .16), (-x, 0, TALL - .05)), ((x, 0, .16), (x, 0, TALL - .05)), ((-x, 0, TALL - .05), (x, 0, TALL - .05)), ((-x, 0, .18), (x, 0, .18))):
        bar(part, a, b, .024, "steel")
    for k in range(1, 14):
        at = -x + 2 * x * k / 14
        bar(part, (at, 0, .18), (at, 0, TALL - .05), .009, "steel")
    part.box((.86, .03, .26), (0, 0, .74), "orange", .01)
    for s in (-1, 1):
        part.box((.20, .036, .26), (s * .20, 0, .74), "plate", .01)
        foot = s * (x - .32)
        part.box((.06, .62, .035), (foot, 0, .018), "steel_dk", .008)
        bar(part, (foot, 0, .02), (foot, 0, .20), .022, "steel_dk")
    return part


if __name__ == "__main__":
    kit.reset()
    obj = barrier().finish("valla")
    kit.export("valla", [obj])
    print("VALLA", len(obj.data.polygons), "faces", [round(v, 3) for v in obj.dimensions])
