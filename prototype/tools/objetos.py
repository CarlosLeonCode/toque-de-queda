"""Gathers everything that can be picked up in public/models/objetos.glb, and the
clothes as he wears them in public/models/ropa.glb:
python3 -B prototype/tools/objetos.py

The models come from several files of art/models, each with its own palette, and
keep it. Every thing becomes one node with nothing under it, its origin at its
base. A new item needs its name here and one line in src/items.ts.

Clothes have the father's bones, by number, and no skeleton of their own. Some
hide what he had on: `hide` says which bones and colours of his mesh. The jacket
and the shoes that he starts with are cut out of him by the same rule.
"""
import io
import json
import re
import struct
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "prototype/public/models"

# Cooked dishes stay out until there is cooking.
SOURCES = {
    "objetos": None,  # all of it
    "colombianos": """sarten palo_escoba radio_portatil casete_salsa casete_vallenato casete_cumbia
        leche_polvo huevos lata_vacia platano chicharron cilantro""",
    "comida": "harina_maiz gallina aceite papa papa_criolla mazorca guascas queso tamal_cerrado",
    "tienda_parodias": "cerveza_lotter malta ponque chancla",
    # Here they are only things that lie around, in one piece. Whoever fires them needs art/models/armas.glb, where the parts move.
    "armas": "revolver pistola escopeta_celador escopeta_doble bolillo martillo tubo pata_de_cabra cauchera balas_revolver balas_pistola cartuchos",
    "ropa": "ruana_doblada sombrero_suelto carriel_suelto alpargatas_par camiseta_doblada",
    "padre": "chaqueta tenis",
}
WORN = "ruana tirantes_ruana tirantes_ruana_chico sombrero_vueltiao carriel alpargatas camiseta_amarilla"
# His own clothes, and the garment that takes their place.
OWN = {"chaqueta": "camiseta_amarilla", "tenis": "alpargatas"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
FORMAT = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}


def read(path):
    data = path.read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + length]), data[28 + length:]


class Glb:
    """One file under construction."""

    def __init__(self):
        self.data = bytearray()
        self.json = {"asset": {"version": "2.0", "generator": "zompol tools/objetos.py"}, "scene": 0, "scenes": [{"nodes": []}],
                     "nodes": [], "meshes": [], "accessors": [], "bufferViews": [], "materials": [], "textures": [], "images": [],
                     "samplers": [{"magFilter": 9728, "minFilter": 9728}]}

    def add(self, kind, value):
        self.json[kind].append(value)
        return len(self.json[kind]) - 1

    def view(self, data, **more):
        self.data += b"\0" * (-len(self.data) % 4)
        self.data += data
        return self.add("bufferViews", {"buffer": 0, "byteOffset": len(self.data) - len(data), "byteLength": len(data), **more})

    def write(self, path):
        self.data += b"\0" * (-len(self.data) % 4)
        self.json["buffers"] = [{"byteLength": len(self.data)}]
        head = json.dumps(self.json, separators=(",", ":"), ensure_ascii=False).encode()
        head += b" " * (-len(head) % 4)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(self.data)) + struct.pack("<I4s", len(head), b"JSON") + head
                         + struct.pack("<I4s", len(self.data), b"BIN\0") + self.data)


def raw(source, blob, index):
    old = source["accessors"][index]
    view = source["bufferViews"][old["bufferView"]]
    size = WIDTH[old["type"]] * struct.calcsize(FORMAT[old["componentType"]])
    assert view.get("byteStride", size) == size and "sparse" not in old
    start = view.get("byteOffset", 0) + old.get("byteOffset", 0)
    return blob[start:start + old["count"] * size]


def rows(source, blob, index):
    old = source["accessors"][index]
    return list(struct.iter_unpack(f"<{WIDTH[old['type']]}{FORMAT[old['componentType']]}", raw(source, blob, index)))


def colours(names):
    """What the palette of art/src/kit.py calls by these names."""
    text = (ROOT / "art/src/kit.py").read_text()
    return {int(re.search(rf'"{name}": "([0-9A-F]{{6}})"', text)[1], 16) for name in names}


def palette(source, blob):
    """The picture that a model takes its colours from: colour at u, v."""
    view = source["bufferViews"][source["images"][0]["bufferView"]]
    image = Image.open(io.BytesIO(blob[view["byteOffset"]:view["byteOffset"] + view["byteLength"]])).convert("RGB")
    return lambda u, v: int.from_bytes(image.getpixel((int(u * image.width), int(v * image.height))), "big")


def joints(source):
    return [source["nodes"][i]["name"] for i in source["skins"][0]["joints"]]


def covered(source, blob, part, rule):
    """Triangles of the father that a garment hides: each belongs to the bone that weighs most on it."""
    names, colour_at = joints(source), palette(source, blob)
    wanted = colours(rule["swatches"]) if "swatches" in rule else None
    attributes = part["attributes"]
    bones, shares, uvs = (rows(source, blob, attributes[key]) for key in ("JOINTS_0", "WEIGHTS_0", "TEXCOORD_0"))
    index = [i for i, in rows(source, blob, part["indices"])]
    for at in range(0, len(index), 3):
        corners, sums = index[at:at + 3], {}
        for i in corners:
            for bone, share in zip(bones[i], shares[i]):
                sums[names[bone]] = sums.get(names[bone], 0) + share
        bone = max(sums, key=sums.get)
        if bone in rule.get("bones", names) and bone not in rule.get("not_bones", []) and (wanted is None or colour_at(*uvs[corners[0]]) in wanted):
            yield corners


def gather(out, path, names, more=None):
    source, blob = read(path)
    nodes = source["nodes"]
    materials = {}

    def material(index):
        if index not in materials:
            old = source["materials"][index]
            texture = source["textures"][old["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
            image = source["images"][texture["source"]]
            view = source["bufferViews"][image["bufferView"]]
            start = view.get("byteOffset", 0)
            png = out.add("images", {"mimeType": image["mimeType"], "bufferView": out.view(blob[start:start + view["byteLength"]])})
            texture = out.add("textures", {"sampler": 0, "source": png})
            materials[index] = out.add("materials", {"name": old["name"], "pbrMetallicRoughness": {"baseColorTexture": {"index": texture}, "metallicFactor": 0}})
        return materials[index]

    def accessor(index, shift, target):
        old, data = source["accessors"][index], raw(source, blob, index)
        new = {key: old[key] for key in ("componentType", "count", "type", "min", "max", "normalized") if key in old}
        if any(shift):
            values = struct.unpack(f"<{old['count'] * 3}f", data)
            data = struct.pack(f"<{len(values)}f", *(value + shift[i % 3] for i, value in enumerate(values)))
            new["min"], new["max"] = ([a + b for a, b in zip(new[end], shift)] for end in ("min", "max"))
        return out.add("accessors", {**new, "bufferView": out.view(data, target=target)})

    def faces(node, shift):
        for part in source["meshes"][node["mesh"]]["primitives"]:
            assert set(part["attributes"]) - {"JOINTS_0", "WEIGHTS_0"} == {"POSITION", "NORMAL", "TEXCOORD_0"}
            yield {"attributes": {key: accessor(at, shift if key == "POSITION" else (0, 0, 0), 34962) for key, at in part["attributes"].items()},
                   "indices": accessor(part["indices"], (0, 0, 0), 34963), "material": material(part["material"])}
        # Where a weapon is held is an empty, with nothing to see.
        for child in (nodes[i] for i in node.get("children", []) if "mesh" in nodes[i]):
            assert "rotation" not in child and "scale" not in child, child["name"]
            yield from faces(child, tuple(a + b for a, b in zip(shift, child.get("translation", (0, 0, 0)))))

    def cut(garment):
        """What a garment hides of him, as a thing of its own."""
        rule = json.loads(next(node for node in read(ROOT / "art/models/ropa.glb")[0]["nodes"] if node["name"] == garment)["extras"]["hide"])
        part, = source["meshes"][found["padre_mesh"]["mesh"]]["primitives"]
        index = [i for corners in covered(source, blob, part, rule) for i in corners]
        points, normals, uvs = (rows(source, blob, part["attributes"][key]) for key in ("POSITION", "NORMAL", "TEXCOORD_0"))
        used = [points[i] for i in index]
        low, high = [min(axis) for axis in zip(*used)], [max(axis) for axis in zip(*used)]
        shift = -(low[0] + high[0]) / 2, -low[1], -(low[2] + high[2]) / 2
        ends = {end: [a + b for a, b in zip(corner, shift)] for end, corner in (("min", low), ("max", high))}
        add = lambda kind, values, letter, component, target, **more: out.add("accessors", {
            "componentType": component, "count": len(values), "type": kind, **more, "bufferView": out.view(b"".join(struct.pack(f"<{len(row)}{letter}", *row) for row in values), target=target)})
        yield {"attributes": {"POSITION": add("VEC3", [[a + b for a, b in zip(point, shift)] for point in used], "f", 5126, 34962, **ends),
                              "NORMAL": add("VEC3", [normals[i] for i in index], "f", 5126, 34962), "TEXCOORD_0": add("VEC2", [uvs[i] for i in index], "f", 5126, 34962)},
               "indices": add("SCALAR", [[i] for i in range(len(index))], "H", 5123, 34963), "material": material(part["material"])}

    found = {node["name"]: node for node in nodes}
    for name in names.split() if names else [nodes[i]["name"] for i in source["scenes"][0]["nodes"]]:
        mesh = out.add("meshes", {"name": name, "primitives": list(cut(OWN[name]) if name in OWN else faces(found[name], (0, 0, 0)))})
        extras = {"extras": more(found[name])} if more and more(found[name]) else {}
        out.json["scenes"][0]["nodes"].append(out.add("nodes", {"name": name, "mesh": mesh, **extras}))


def hides(node):
    """The rule of a garment, with bones by number and colours as they are."""
    if "hide" not in node.get("extras", {}):
        return None
    rule, names = json.loads(node["extras"]["hide"]), joints(FATHER[0])
    return {"hide": {"bones": [i for i, name in enumerate(names) if name in rule.get("bones", names) and name not in rule.get("not_bones", [])],
                     "colours": sorted(colours(rule["swatches"])) if "swatches" in rule else None}}


def save(out, name):
    out.write(OUT / name)
    print(name, len(out.json["nodes"]), "models,", (OUT / name).stat().st_size // 1024, "KB")


FATHER = read(ROOT / "art/models/padre.glb")
things = Glb()
for source, names in SOURCES.items():
    gather(things, ROOT / f"art/models/{source}.glb", names)
save(things, "objetos.glb")

bones = joints(read(ROOT / "art/models/ropa.glb")[0])
assert joints(FATHER[0])[:len(bones)] == bones, "clothes made for other bones"
clothes = Glb()
gather(clothes, ROOT / "art/models/ropa.glb", WORN, hides)
save(clothes, "ropa.glb")
