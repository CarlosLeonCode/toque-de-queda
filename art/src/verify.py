"""Re-import every GLB into an empty scene and report what survived."""
import glob
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

import kit


def embedded(path):
    """Names and pixel sizes of what the file itself carries."""
    with open(path, "rb") as f:
        data = f.read()
    length = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20:20 + length])
    return len(doc.get("images", [])), len(doc.get("meshes", []))


print("%-20s %8s  %-24s %7s %7s %6s  %s" % ("model", "tris", "x, y, z (m)", "min z", "objects", "KB", "materials"))
for path in sorted(glob.glob(os.path.join(kit.MODELS, "*.glb"))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    low = [min(c[i] for c in corners) for i in range(3)]
    high = [max(c[i] for c in corners) for i in range(3)]
    tris = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
    names = sorted({s.material.name for o in meshes for s in o.material_slots if s.material})
    images, _ = embedded(path)
    size = ", ".join("%.3f" % (b - a) for a, b in zip(low, high))
    print("%-20s %8d  %-24s %7.3f %7d %6d  %s, %d texture" % (os.path.basename(path)[:-4], tris, size, low[2], len(meshes), os.path.getsize(path) / 1024, "+".join(n.replace("zp_", "") for n in names), images))
