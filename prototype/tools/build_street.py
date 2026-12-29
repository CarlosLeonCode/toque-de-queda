"""Bake the walkable street for the browser from the approved concept scene.

Opens art/models/concepto.blend, removes the characters and its closed houses,
closes the street on every side with rows of open ones, street pieces and the
front of the tower, bakes soft sky light per corner and writes public/level/.
Some pieces stand there on Day 23 only, and others on Day 0 only (the property
"day"): light and walk grid are made for both days.
What stands behind the tower's entrance is baked by build_tower.py, and the rooms
of the houses by build_houses.py. Nothing under art/ is modified.

Run: Blender --background --factory-startup --python tools/build_street.py
"""
import json
import math
import os
import random
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from bake import CELL, PROJECT, Walk, arrays, bake, baked, border, both_days, bring, changes, encode, in_bytes, neutral_materials, own_colours, points_of, rows_of, scene, sky, split, write

import apartamento
import bus_articulado
import calle
import casas
import empedrado
import kit
import torre
from planes import apart as unstick
from homes import FRONT, GROUND, KINDS, ROOM, board, cut, house, openings, sizes

FACADE = calle.ROAD / 2 + calle.WALK
DEPTH = 2.6                      # half depth of every house
WEST = -16.6                     # front of the tower, which closes the street behind the start
SOUTH, NORTH = 18.75, 37.25      # facades of the square
EAST_X, WEST_X = 18.7, -38.0     # facades that close the square and the far arm
LOW, HIGH = Vector((-38, -22)), Vector((28, 42))      # walk grid
PLAN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "calle_dia23.json")))      # what stands in the street since Day 23
PLAN["placements"] = [e for e in PLAN["placements"] if "drive" not in e]      # the game puts those down itself
SOLID = ("solid_", "crate_", "bottles", "gas", "griddle", "bag_")


def pieces(root):
    """Meshes below an assembly with their matrix relative to its root."""
    top = bpy.data.objects[root]
    back = top.matrix_world.inverted()
    return [(o, back @ o.matrix_world) for o in top.children_recursive if o.type == "MESH"]


def pose(x, y, turn=0, z=0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def copy(parts, matrix, label):
    for source, local in parts:
        obj = bpy.data.objects.new(f"{label}_{source.name}", source.data)
        scene().collection.objects.link(obj)
        obj.matrix_world = matrix @ local


def new_piece(part, name, x, y, turn=0, z=0.0, tilt=0):
    obj = part.finish(name)
    obj.matrix_world = pose(x, y, turn, z) @ Matrix.Rotation(math.radians(tilt), 4, "X")
    return obj


# -- houses -----------------------------------------------------------------------------
def painted(base, paint):
    """Every colour of a front that another paint changes. Woodwork wins where a
    trim has the same colour."""
    return {base[k]: paint[k] for k in ("wall", "wall_dk", "base", "trim", "trim_dk", "wood", "wood_dk", "wood_lt") if base[k] != paint[k]}


COLORS = {name.removeprefix("casa_"): spec["colors"] for name, spec in casas.LAYOUTS.items()}
# Houses that are not painted like their model, or carry another sign.
LOOKS = {
    "viveres": ("terracota", painted(COLORS["terracota"], dict(COLORS["terracota"], wall="wall_green", wall_dk="wall_green_dk", base="zocalo_red", **casas.GREEN))),
    "terra_ocre": ("terracota", painted(COLORS["terracota"], COLORS["ocre"])),
    "crema": ("blanca", painted(COLORS["blanca"], dict(COLORS["blanca"], wall="wall_ochre", wall_dk="wall_ochre_dk", base="zocalo_red", trim="wall_white", trim_dk="wall_white_dk", **casas.WOOD))),
}
SIGNS = {"viveres": ("VIVERES", .10, 3.02)}


def rows():
    """Every house as (look, key, pose). The key is what the game calls it, for good:
    saves know its doors by it. Without one nobody gets in, and nothing is there."""
    off = FACADE + DEPTH
    west, east = lambda y: (-off, y, 90), lambda y: (off, y, -90)
    north, south = lambda x: (x, NORTH + DEPTH, 0), lambda x: (x, SOUTH - DEPTH, 180)
    plaza, arm = lambda y: (EAST_X + DEPTH, y, -90), lambda y: (WEST_X - DEPTH, y, 90)
    for start, step, place, names in (
        (5.05, 1, west, "blanca:casa-1 terracota:tienda verde:panaderia"),
        (5.05, -1, west, "candelaria_b:casa-2 viveres:viveres ocre:casa-3"),
        (2.4, 1, east, "ocre:casa-4 candelaria:casa-5 candelaria_b:casa-6"),
        (2.4, -1, east, "crema:casa-7"),
        (-6.2, -1, east, "terra_ocre:ocre"),
        # The square. Whatever turns a corner starts behind the yards of the street.
        (-17.5, 1, north, "verde:panaderia5 ocre:casa-9 terra_ocre:norte terracota:norte2 verde:panaderia2 blanca:casa-10 verde ocre"),
        (-17.5, -1, north, "candelaria_b viveres:oeste_drogueria blanca verde"),
        (-11.7, -1, south, "candelaria:casa-11 crema:oeste_casa terracota verde ocre"),
        (11.65, 1, south, "verde:panaderia3"),
        (SOUTH, 1, plaza, "candelaria:casa-12 terracota:oriente ocre:casa-13"),
        (SOUTH, 1, arm, "terra_ocre candelaria ocre"),
    ):
        at = start
        for name in names.split():
            look, _, key = name.partition(":")
            half = sizes(LOOKS.get(look, (look,))[0])[0]
            yield look, key, place(at + step * half)
            at += step * half * 2
    # Move casa-8 into the east stealth alley so the shortcut has a house to loot.
    yield "ocre", "casa-8", (EAST_X + DEPTH, 4.5, -90)


def repaint(obj, colors):
    """The same mesh in other colours."""
    swap = {kit.NAMES.index(a): kit.swatch_uv(b) for a, b in colors.items()}
    uv = obj.data.uv_layers[0].data
    for face in obj.data.polygons:
        u, v = uv[face.loop_start].uv
        new = swap.get(int(u * kit.GRID) + int((1 - v) * kit.GRID) * kit.GRID)
        if new:
            for loop in face.loop_indices:
                uv[loop].uv = new


def fronts():
    """What the street sees of every look, and what stands behind each kind."""
    signs, drawn, rooms = {}, {}, {}
    for look, sign in SIGNS.items():
        for obj in casas.build("casa_terracota", (0, 0, 0), 0, look, sign=sign):
            if obj.type == "MESH" and obj.name.endswith("_joinery"):
                signs[look] = cut(obj, f"{look}_sign", board(*sign))
    bpy.context.view_layer.update()
    for kind in KINDS:
        parts = house(kind)
        lamp = next(i for i, m in enumerate(parts["front"].data.materials) if m.name.startswith("zp_glow"))
        parts["lamp"] = cut(parts["front"], "lamp", lambda f: f.material_index == lamp)
        rooms[kind] = {name: obj for name, obj in parts.items() if obj.type == "MESH" and name not in ("front", "roof", "sign", "lamp") and not name.startswith("after_boards")}
        for look in (kind, *(k for k, (base, _) in LOOKS.items() if base == kind)):
            mine = {name: obj for name, obj in parts.items() if name in ("front", "roof", "lamp") or name.startswith(("after_boards", "door_street", "door_balcony", "shutter_"))}
            if look != kind:
                mine = {name: obj.copy() for name, obj in mine.items()}
                for obj in mine.values():
                    obj.data = obj.data.copy()
                    repaint(obj, LOOKS[look][1])
            drawn[look] = mine
        if kind == "terracota":
            signs["tienda"] = parts["sign"]                 # only one of them kept it
        elif "sign" in parts:
            signs[kind] = parts["sign"]
    return drawn, rooms, signs


def corner(matrix, x0, y0, x1, y1):
    """A rectangle of a house as one of the street."""
    a, b = matrix @ Vector((x0, y0, 0)), matrix @ Vector((x1, y1, 0))
    return min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y)


INSIDE = 1.0                     # the street's own grid goes on this far into a house


def build_houses():
    """Sets the rows down. Gives back the houses one can go into, for the browser;
    the pieces that only keep the light out; what blocks a body behind the doors; the
    ground that is not the street's; and a spot just inside every house."""
    before = set(scene().objects)
    drawn, rooms, signs = fronts()
    models = set(scene().objects) - before
    homes, unseen, solids, shut, doors = [], [], [], [], {}

    def put(obj, matrix, name):
        new = bpy.data.objects.new(name, obj.data)
        scene().collection.objects.link(new)
        new.matrix_world = matrix @ obj.matrix_world
        return new

    for turn, (look, key, spot) in enumerate(rows()):
        kind = LOOKS.get(look, (look,))[0]
        # Every other house stands a hair further out: plinths and eaves of neighbours
        # reach into each other, and would share their planes.
        place, label = pose(*spot) @ Matrix.Translation((0, -.005 * (turn % 2), 0)), key or f"far_house_{len(shut)}"
        sign = signs.get(key or look) or signs.get(look)
        pieces = {**drawn[look], **({"sign": sign} if sign else {})}
        boarded = len(shut) % 2 == 0
        for name, obj in pieces.items():
            leaf = name.startswith(("door_", "shutter_"))
            if name == "after_boards_door" and key or name == "after_boards_window" and not boarded:
                continue
            if leaf and key:
                continue                      # the browser draws and moves them
            new = put(obj, place, f"{label}_{name.removeprefix('after_')}")
            if name.startswith("after_"):
                new["day"] = 23
            if name == "shutter_shop":        # down to the ground: nothing is behind it
                low, high = (f(v.co.z for v in obj.data.vertices) + obj.matrix_world.translation.z for f in (min, max))
                stretch = (high - GROUND) / (high - low)
                new.matrix_world = place @ Matrix.Translation((0, 0, high)) @ Matrix.Diagonal((1, 1, stretch, 1)) @ Matrix.Translation((0, 0, -high)) @ obj.matrix_world
                # One sees between its slats, and there is no house behind them.
                x0, x1, _, z1 = next(q[1:] for q in openings(kind) if q[0] == "shop")
                sheet = kit.Part()
                sheet.box((x1 - x0, .012, z1 - GROUND + .04), ((x0 + x1) / 2, FRONT + .150, (z1 + GROUND) / 2 - .02), "steel_dk")
                sheet.finish(f"{label}_shutter_sheet").matrix_world = place
        wide = sizes(kind)[0]
        if not key:
            shut.append(corner(place, -wide, FRONT + .1, wide, -FRONT))
            continue
        back = max((obj.matrix_world @ v.co).y for name, obj in rooms[kind].items() if name in ("patio", "floor_0") for v in obj.data.vertices)
        shut.append(corner(place, -wide, ROOM + INSIDE, wide, back + .1))
        for name, obj in rooms[kind].items():
            unseen.append(put(obj, place, f"{label}_{name}"))
            if not name.startswith(("door_", "shutter_")):
                pack = arrays(obj.data)
                corners = points_of(pack, obj.matrix_world)[pack["tri"].reshape(-1, 3)]
                near = corners[(corners[:, :, 1].min(1) < ROOM + INSIDE) & (corners[:, :, 2].min(1) < 2)]
                turn = np.array(place)
                solids.append((f"{label}_inside", (near @ turn[:3, :3].T + turn[:3, 3]).astype(np.float32), 23 if name.startswith("after_") else None))
        entrance = next(q for q in openings(kind) if q[0] in ("door", "boarded", "shop"))
        doors[key] = (place @ Vector(((entrance[1] + entrance[2]) / 2, ROOM + .1, 0)))[:2]
        home = dict(key=key, kind=kind, x=round(place.translation.x, 3), z=round(-place.translation.y, 3), turns=spot[2] // 90 % 4)
        if look in LOOKS:
            home["look"] = [[kit.NAMES.index(a), kit.NAMES.index(b)] for a, b in LOOKS[look][1].items()]
        homes.append(home)
    for obj in models:
        bpy.data.objects.remove(obj)
    print("HOUSES", len(shut), "of them open", len(homes), flush=True)
    return homes, unseen, solids, shut, doors


def clean():
    """Keep the street, drop characters, houses, lights and what no longer shows."""
    houses = [o for o in scene().objects if o.type == "EMPTY" and "casa_" in o.name]
    doomed = [o for o in scene().objects if o.name.startswith("zombie") or o.type in ("LIGHT", "CAMERA")] + [o for root in houses for o in (root, *root.children_recursive)]
    doomed += [o for o in scene().objects if o.name.startswith("road_") and o.matrix_world.translation.y > 36]
    for obj in doomed:
        bpy.data.objects.remove(obj)
    bpy.context.view_layer.update()


def extend():
    """The street goes on behind the start, and the square to both sides."""
    # A house almost reaches the entrance of the tower, and garden walls fill what is
    # left on both sides.
    garden_wall(-1, -13.45, WEST - .25)
    garden_wall(1, -13.36, WEST - .25)
    east_alley()
    data = bpy.data.meshes
    lay = lambda mesh, x, y, turn: copy([(bpy.data.objects[mesh], Matrix())], pose(x, y, turn), "x")
    roads, walks = ("road_a", "road_b", "road_c"), ("pavement_a", "pavement_b")
    for i in range(-5, -1):
        lay(roads[i % 3], 0, 2 + 4 * i, 180 * (i % 2))
        for s in (-1, 1):
            lay(walks[(i + (s > 0)) % 2], s * calle.ROAD / 2, 2 + 4 * i, 0 if s > 0 else 180)
    square()


# Where rain stays in the square: x, y, half sizes along both, and turn. The browser draws the
# water (guide: the game's z is -y, and its turns go the same way).
PUDDLES = [empedrado.Puddle(*p) for p in ((-20.4, 29.9, .50, 1.05, 8), (-16.9, 29.4, .55, 1.30, -6), (-9.2, 25.2, .60, 1.15, 20))]
DRAINS = ((-9.5, 28.0), (11.5, 28.5))        # iron covers in the square
TREE = next((e["x"], e["y"]) for e in PLAN["placements"] if e["node"] == "arbol_plaza")
MOUTH = calle.ROAD / 2 + .2                  # the main street comes in here


def square():
    """The floor of the square: setts from facade to facade and a pavement along both rows."""
    for obj in [o for o in scene().objects if o.name.startswith(("road_a", "road_b", "road_c", "road_cross")) and o.matrix_world.translation.y > 20]:
        bpy.data.objects.remove(obj)
    rng, covers = random.Random(41), [(x, y, .50) for x, y in DRAINS] + [(*TREE, empedrado.PIT)]
    kinds = [("a", 3, empedrado.PLAIN), ("b", 8, empedrado.PLAIN), ("c", 5, empedrado.WORN), ("d", 14, empedrado.DARK), ("e", 21, empedrado.PLAIN)]
    first, last, before = {}, {}, None

    def old(x, y):
        """A few stones of the street's colours, fewer with every step into the square."""
        if abs(x) < MOUTH and rng.random() < (21.9 - y) / 2.4:
            return rng.choice(("cobble_a", "cobble_b", "cobble_d", "cobble_c"))

    for i in range(5, 9):
        for k in range(-8, 5):
            x, y, turn = calle.ROAD * k, 2 + 4 * i, 180 * rng.randrange(2)
            # Wheels go along the middle and wear it; weeds and dirt stay at the sides.
            wanted = "abce" if i in (6, 7) else "abde"
            name, seed, mix = rng.choice([q for q in kinds if q[0] in wanted and q[0] not in (before, last.get(k))])
            before = last[k] = name
            reach = lambda px, py, wide, long: abs(px - x) < calle.ROAD / 2 + wide and abs(py - y) < calle.LENGTH / 2 + long
            wet = [p for p in PUDDLES if reach(p.x, p.y, 2 * p.a + .15, 2 * p.b)]
            holes = [c for c in covers if reach(*c[:2], c[2], c[2])]
            rim, mouth = k in (-8, 4), k == 0 and i == 5
            if wet or holes or rim or mouth:             # built for its place
                part = empedrado.setts(100 + 10 * i + k, mix, (x, y, turn), wet, holes, (WEST_X - .1, EAST_X + .1) if rim else None, old if mouth else None)
                part.finish(f"road_plaza_{k}_{i}").matrix_world = pose(x, y, turn)
            elif name in first:
                copy([(first[name], Matrix())], pose(x, y, turn), "x")
            else:
                first[name] = empedrado.setts(seed, mix).finish(f"road_plaza_{name}")
                first[name].matrix_world = pose(x, y, turn)
    empedrado.pit(7).finish("road_plaza_pit").matrix_world = pose(*TREE)
    walks = [empedrado.pavement(seed, broken).finish(f"pavement_plaza_{'abcd'[n]}") for n, (seed, broken) in enumerate(((3, 0), (4, 1), (9, 1), (12, 2)))]
    n = 0
    for i in range(-10, 5):
        for y, turn in ((36, 90), (20, -90)):
            if y == 36 or abs(2 + 4 * i) > FACADE + 2 * DEPTH:
                copy([(walks[n % 4], Matrix())], pose(2 + 4 * i, y, turn), "x")
                n += 1 if rng.random() < .7 else 2
    for obj in walks:
        bpy.data.objects.remove(obj)


def garden_wall(side, a, b, tall=2.55, thick=.28):
    """A whitewashed wall with a cap of clay tiles where a row of houses would stand."""
    part, rng, face = kit.Part(), random.Random(23), side * FACADE
    middle, length = (a + b) / 2, abs(a - b)
    part.box((thick, length, tall), (face + side * thick / 2, middle, tall / 2), "wall_white")
    part.box((.07, length, .78), (face - side * .03, middle, .39), "zocalo_red", .012)
    part.box((thick + .10, length, .09), (face + side * thick / 2, middle, tall + .03), "wall_white_dk", .015)
    count = round(length / .235)
    for i in range(count):
        y = min(a, b) + length * (i + .5) / count
        for s in (-1, 1):
            part.box((.30, .205, .06), (face + side * thick / 2 + s * .135, y, tall + .135 + rng.uniform(-.008, .008)), rng.choice(("tile_a", "tile_a", "tile_b", "tile_c")), .02, turn=Euler((0, math.radians(s * 24), math.radians(rng.uniform(-3, 3)))).to_matrix())
    part.box((.13, length, .08), (face + side * thick / 2, middle, tall + .215), "tile_d", .03)
    for y in (b + .35, middle + .1, a - .3):
        calle.tuft(part, (face - side * .10, y, calle.KERB), .22, rng)
    part.finish(f"garden_wall_{'east' if side > 0 else 'west'}")


def alley_wall(name, x0, y0, x1, y1, tall=2.65, thick=.26):
    """Whitewashed colonial wall with red zocalo, sloped clay tiles and grass tufts,
    matching garden_wall without overlapping corners."""
    part, rng = kit.Part(), random.Random(int((x0 + y0 + x1 + y1) * 10) & 0xFFFF)
    horizontal = abs(x1 - x0) >= abs(y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    length = abs(x1 - x0) if horizontal else abs(y1 - y0)
    size = (length, thick, tall) if horizontal else (thick, length, tall)
    part.box(size, (cx, cy, tall / 2), "wall_white")
    # Slightly inset zocalo length so corner junctions never z-fight.
    zlen = max(.1, length - .02)
    zocalo = (zlen, thick + .06, .78) if horizontal else (thick + .06, zlen, .78)
    part.box(zocalo, (cx, cy, .39), "zocalo_red", .012)
    cap = (length, thick + .10, .09) if horizontal else (thick + .10, length, .09)
    part.box(cap, (cx, cy, tall + .03), "wall_white_dk", .015)
    count = max(2, round(length / .24))
    for i in range(count):
        t = (i + .5) / count - .5
        for s in (-1, 1):
            jitter = rng.uniform(-.006, .006)
            if horizontal:
                pos = (cx + t * length, cy + s * .13, tall + .135 + jitter)
                tile = (.21, .29, .06)
                turn = Euler((math.radians(-s * 24), 0, math.radians(rng.uniform(-3, 3)))).to_matrix()
            else:
                pos = (cx + s * .13, cy + t * length, tall + .135 + jitter)
                tile = (.29, .21, .06)
                turn = Euler((0, math.radians(s * 24), math.radians(rng.uniform(-3, 3)))).to_matrix()
            part.box(tile, pos, rng.choice(("tile_a", "tile_a", "tile_b", "tile_c")), .02, turn=turn)
    ridge = (length, .13, .08) if horizontal else (.13, length, .08)
    part.box(ridge, (cx, cy, tall + .215), "tile_d", .03)
    for t in (-.35, 0.0, .35):
        if length < 1.8 and t != 0.0:
            continue
        side = rng.choice((-1, 1))
        pos = (cx + t * length, cy + side * (thick / 2 + .08), .0) if horizontal else (cx + side * (thick / 2 + .08), cy + t * length, .0)
        calle.tuft(part, pos, .18, rng)
    part.finish(name)


def trim(objects, x0, y0, x1, y1):
    """Cuts what was laid to a rectangle of the street."""
    bpy.context.view_layer.update()
    for obj in objects:
        obj.data = obj.data.copy()
        mesh = bmesh.new()
        mesh.from_mesh(obj.data)
        mesh.transform(obj.matrix_world)
        for point, normal in (((x0, 0, 0), (-1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, -1, 0)), ((0, y1, 0), (0, 1, 0))):
            bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces], dist=1e-4, plane_co=point, plane_no=normal, clear_outer=True)
        mesh.transform(obj.matrix_world.inverted())
        mesh.to_mesh(obj.data)
        mesh.free()


def east_alley():
    """Stealth cobbled alley connecting the main street (y = -6.2..-3.6) behind the
    east houses straight up to the square (x = 15.95..18.70, y = 18.75)."""
    lay = lambda mesh, x, y, turn: copy([(bpy.data.objects[mesh], Matrix())], pose(x, y, turn), "x")
    rng = random.Random(29)
    # Cobbles from wall to wall, cut under the walls: none lie in the yards or twice.
    # North-south leg first, then the one that comes from the street.
    for i, y in enumerate((-4.2, -0.2, 3.8, 7.8, 11.8, 15.8, 19.8)):
        before = set(scene().objects)
        lay("road_cross", 17.35, y, 180 * (i % 2))
        trim(set(scene().objects) - before, 15.90, max(-6.24, y - 2), 18.76, min(SOUTH, y + 2))
    for i, x in enumerate((5.5, 9.5, 13.5, 17.5)):
        before = set(scene().objects)
        lay("road_cross", x, -4.9, 90 + 180 * (i % 2))
        trim(set(scene().objects) - before, max(FACADE, x - 2), -6.24, min(15.90, x + 2), -3.56)
    # Colonial walls mitered at corners and anchored straight into house side walls (x=8.95, y=13.55).
    alley_wall("alley_wall_east_s", EAST_X, -6.33, EAST_X, 2.05)
    # They stand 3 cm off the walls of the yards, which end in the same line.
    alley_wall("alley_wall_east_n", EAST_X, 6.95, EAST_X, SOUTH - .02)
    alley_wall("alley_wall_west_ns", 15.95, -3.76, 15.95, 13.55)
    alley_wall("alley_wall_ew_n", 8.93, -3.63, 15.82, -3.63)
    alley_wall("alley_wall_ew_s", 8.93, -6.17, 18.57, -6.17)
    # Seal the backyard gap between casa-6's restored north wall (x=8.95) and panaderia3 (x=11.65).
    alley_wall("casa6_panaderia3_gap", 8.95, 19.95, 11.57, 19.95)
    alley_wall("casa6_panaderia3_return", 11.70, 18.75, 11.70, 20.08)
    # Bogota alley details tucked along the walls so the corridor stays wide and walkable.
    drain = bpy.data.objects["drain"]
    for x, y in ((17.35, 14.5), (17.35, -1.5)):
        copy([(drain, Matrix())], pose(x, y, 0, -.012), "x")
    alley_props = (
        (calle.crate, "solid_crate_alley", [(16.38, 1.2, 8, .0), (16.40, 1.85, 92, .0), (16.36, 1.28, 22, .30), (13.4, -5.75, 14, .0), (14.05, -5.78, 86, .0)]),
        (calle.bottle_crate, "solid_bottle_alley", [(18.22, 10.6, 84, .0), (18.22, 10.6, 78, .245)]),
        (lambda: calle.rubbish_bag(6), "solid_bag_alley", [(18.25, -2.8, 20, .0), (18.18, -3.45, 110, .0), (16.32, 15.6, 40, .0)]),
        (calle.carton, "solid_carton_alley", [(16.38, 7.6, 18, .0), (18.24, 15.8, 65, .0)]),
    )
    for maker, label, spots in alley_props:
        first = None
        for x, y, turn, z in spots:
            if first is None:
                first = new_piece(maker(), label, x, y, turn, z)
                first["day"] = 23
            else:
                before = set(scene().objects)
                copy([(first, Matrix())], pose(x, y, turn, z), "x")
                for o in set(scene().objects) - before:
                    o["day"] = 23
    for i in range(10):
        px, py = (rng.uniform(16.4, 18.2), rng.uniform(-3.0, 17.5)) if i < 6 else (rng.uniform(6.0, 15.5), rng.uniform(-5.6, -4.1))
        before = set(scene().objects)
        copy([(bpy.data.objects[f"paper_{i % 4}"], Matrix())], pose(px, py, rng.uniform(0, 360), .012), "x")
        for o in set(scene().objects) - before:
            o["day"] = 23


def turn_transformers():
    """The transformers of the poles hung over the pavement and went into the
    eaves. They hang along the street now."""
    mesh = next(o.data for o in scene().objects if o.name.startswith("solid_pole_0"))
    bm = bmesh.new()
    bm.from_mesh(mesh)
    left, moved = set(bm.verts), 0
    swing = Matrix.Rotation(math.radians(118), 4, "Z")
    while left:
        todo, island = [left.pop()], []
        while todo:
            v = todo.pop()
            island.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in left:
                    left.remove(w)
                    todo.append(w)
        if min(v.co.z for v in island) > 3.9 and max(v.co.z for v in island) < 6.2 and max(v.co.x for v in island) > .24:
            moved += 1
            for v in island:
                v.co = swing @ v.co
    bm.to_mesh(mesh)
    bm.free()
    print("TRANSFORMERS", moved, "parts turned", flush=True)


def dress():
    """More of the same street furniture and litter, away from the concept view."""
    rng = random.Random(5)
    kerb = calle.KERB
    before = set(scene().objects)
    # A second bus of the convoy jams the far west end of the square.
    bus = bus_articulado.build(-24)
    bus[0].matrix_world = pose(-34.2, 28.85, 14)
    new_piece(calle.utility_pole(), "pole_2", -2.82, -8.87, 0, .10)
    posts = [(2.74, -4.4, kerb), (-2.74, 1.2, kerb), (-2.74, -14.05, kerb), (-9.6, 36.24, kerb), (12.2, 19.76, kerb), (12.0, 36.24, kerb), (16.3, 12.2, 0.0), (10.8, -3.95, 0.0)]
    for i, (x, y, z) in enumerate(posts):
        copy([(bpy.data.objects["lamp_post_0"], Matrix())], pose(x, y, 0, z), f"x{i}")
    # Nothing stands before a door.
    solids = {
        "crate": [(-3.34, -12.1, 12, kerb), (-3.26, -12.75, 100, kerb), (-3.30, -12.2, 30, kerb + .30), (3.36, -10.2, 80, kerb), (-11.4, 19.2, 8, kerb), (-10.8, 19.3, 96, kerb), (-11.2, 19.24, 20, kerb + .30), (16.75, 30.6, 14, .0), (16.8, 31.3, 85, .0), (16.72, 30.7, 40, .30), (-1.9, -2.6, 24, .0), (-13.5, 36.72, 8, kerb), (-13.45, 36.75, 28, kerb + .30), (-12.95, 36.8, 94, kerb)],
        "carton": [(-3.42, -3.3, 20, kerb), (-3.40, -7.15, 75, kerb), (3.30, -10.7, 10, kerb), (2.2, -11.9, 50, .0), (-11.95, 19.3, 15, kerb), (16.4, 31.9, 60, .0), (9.6, 36.6, 10, kerb), (9.0, 35.2, 35, .0)],
        "rubbish_bag": [(3.34, .1, 20, kerb), (3.30, -.6, 140, kerb), (2.90, -.25, 80, kerb), (-3.36, -14.6, 10, kerb), (-3.30, -15.3, 60, kerb), (-2.9, -15.0, 130, kerb), (16.8, 21.4, 0, .0), (16.9, 22.2, 50, .0), (16.3, 21.8, 100, .0), (15.9, 21.2, 160, .0), (-15.0, 36.75, 30, kerb), (-14.7, 19.35, 70, kerb), (-15.4, 19.3, 10, kerb), (-8.4, 23.4, 10, .0), (-8.3, 24.1, 80, .0)],
        "bottle_crate": [(-3.32, -6.6, 84, kerb), (-3.32, -6.6, 78, kerb + .245), (10.4, 36.7, 5, kerb)],
    }
    makers = {"crate": calle.crate, "carton": calle.carton, "rubbish_bag": lambda: calle.rubbish_bag(6), "bottle_crate": calle.bottle_crate}
    for name, spots in solids.items():
        first = None
        for x, y, turn, z in spots:
            if first is None:
                first = new_piece(makers[name](), f"solid_{name}", x, y, turn, z)
            else:
                copy([(first, Matrix())], pose(x, y, turn, z), "x")
    drain = bpy.data.objects["drain"]
    for x, y in ((.9, -9.6), (-9.5, 28.0), (11.5, 28.5)):
        copy([(drain, Matrix())], pose(x, y, 0, -.012), "x")
    for i in range(26):
        x, y = (rng.uniform(-2.3, 2.3), rng.uniform(-15, 1)) if i < 11 else (rng.uniform(-14, 16), rng.uniform(21, 35))
        copy([(bpy.data.objects[f"paper_{i % 4}"], Matrix())], pose(x, y, rng.uniform(0, 360), .012), "x")
    # Boards torn off a window, lying across the cobbles.
    new_piece(calle.boards(1.2, 1.2, 12, 3), "boards_0", 1.4, -7.2, 24, .03, -88)
    new_piece(calle.boards(1.4, 1.3, 15, 3), "boards_1", 13.2, 31.6, 70, .03, -88)
    for obj in set(scene().objects) - before:
        if obj.name.removeprefix("x_").startswith(("solid_crate", "solid_carton", "solid_rubbish_bag", "paper_", "boards_")):
            obj["day"] = 23


def greens():
    """Grass in the joints of the square and leaves on its stones, and more since Day 23."""
    rng, out = random.Random(63), []
    fronts_y = {SOUTH: 1, NORTH: -1}

    def put_down(node, x, y, z, day=None, turn=None, scale=None):
        if min(p.far(x, y) for p in PUDDLES) < 1.25 or any(math.dist((x, y), d) < .62 for d in DRAINS) or not WEST_X + .4 < x < EAST_X - .4:
            return
        e = dict(file="plaza", node=node, label=f"{node}_{len(out)}", x=round(x, 3), y=round(y, 3), z=z, turn=round(rng.uniform(0, 360) if turn is None else turn), scale=round(scale or rng.uniform(.7, 1.05), 2), solid=False)
        out.append(e if day is None else dict(e, day=day))

    def along(gap, day):
        """Along the kerbs, at the foot of the walls and in the joints of the stones."""
        for wall, s in fronts_y.items():
            kerb = wall + s * calle.WALK
            free = lambda x: wall == NORTH or abs(x) > FACADE + 2 * DEPTH + .3
            x = WEST_X + rng.uniform(0, gap)
            while x < EAST_X:
                if free(x):
                    low = rng.random() < .55
                    for _ in range(2 if low else 1):
                        put_down("mata_pasto_c" if low else rng.choice(("mata_pasto_a", "mata_pasto_a", "mata_pasto_b")), x + rng.uniform(-.14, .14) * low, kerb + s * rng.uniform(.03, .08), -.012, day, rng.choice((0, 180)) + rng.uniform(-9, 9) if low else None, rng.uniform(.85, 1.25))
                x += gap * rng.uniform(.35, 1.65)
            x = WEST_X + rng.uniform(0, 2 * gap)
            while x < EAST_X:
                if free(x) and not any(a - .25 < x < b + .25 for a, b in DOORS[wall]):
                    put_down("mata_pasto_c", x, wall + s * .05, calle.KERB - .008, day, rng.choice((0, 180)), rng.uniform(.7, 1.0))
                x += 2 * gap * rng.uniform(.4, 1.6)
        for _ in range(round(46 / gap)):                 # fewer towards the middle, where one walks
            side = rng.random() ** 2 * 7
            y = 20.4 + side if rng.random() < .5 else 35.6 - side
            put_down(rng.choice(("mata_pasto_a", "mata_pasto_b", "mata_pasto_c")), rng.uniform(WEST_X + 1, EAST_X - .6), y, -.014, day, None, rng.uniform(.7, 1.1))

    def fallen(count, day):
        for _ in range(count):
            if rng.random() < .42:                       # under the tree
                far, way = abs(rng.gauss(0, 2.6)), rng.uniform(0, math.tau)
                x, y = TREE[0] + far * math.cos(way), TREE[1] + far * math.sin(way)
            else:                                        # the wind leaves them along the kerbs
                x, y = rng.uniform(WEST_X + 1, EAST_X - .6), rng.choice((20.1 + abs(rng.gauss(0, .8)), 35.9 - abs(rng.gauss(0, .8))))
            if 20.1 < y < 35.8:
                put_down(rng.choice(("hojas_a", "hojas_b")), x, y, .005, day, None, rng.uniform(.5, .95))

    # The picture has a tuft beside each of the near puddles.
    out.append(dict(file="plaza", node="mata_pasto_a", label="mata_pasto_charco_0", x=-21.16, y=30.62, z=-.014, turn=20, scale=1.25, solid=False))
    out.append(dict(file="plaza", node="mata_pasto_b", label="mata_pasto_charco_1", x=-17.72, y=30.1, z=-.014, turn=120, scale=1.2, solid=False))
    along(1.9, None)
    fallen(34, None)
    along(1.7, 23)
    fallen(70, 23)
    return out


def rise(x, y):
    """The ground outside: it climbs towards the mountains, in the east, and to the south."""
    return min(13.0, .055 * max(0, y - 52)) + min(15.0, .035 * max(0, x - 34))


# Roofs right behind the houses of the level: node, middle, turn and scale. Their fronts look
# at the street wherever somebody sees them. One is 31 by 21 m. Seen from the square they stand
# a little higher than the houses before them, and nothing more.
NEAR = {
    "west": (("techos_b", -28, -1.0, 180, 1), ("techos_a", -29, -25, 180, 1), ("techos_c", -30, -49.5, 180, 1), ("techos_a", 4, -50.5, 180, 1), ("techos_b", 37, -44, 180, 1), ("techos_b", -62, -58, 180, 1),
             ("techos_c", 28, -19.5, 180, 1), ("techos_a", -46, -75, 180, 1), ("techos_b", -13, -75, 180, 1), ("techos_c", 20, -75, 180, 1), ("techos_a", 53, -70, 180, 1), ("techos_b", -30, -99, 180, 1), ("techos_a", 3, -99, 180, 1)),
    "north": (("techos_c", -57.5, -10, 90, 1), ("techos_a", -57.5, 23.5, 90, 1), ("techos_b", -58, 57, 90, 1), ("techos_b", -82, -25, 90, 1), ("techos_a", -82, 8, 90, 1), ("techos_b", -82, 41, 90, 1), ("techos_c", -84, 74, 90, 1),
              ("manzana_ladrillo_a", -107, -9, 90, .8), ("techos_c", -107, 24, 90, 1), ("manzana_ladrillo_b", -108, 58, 90, .85)),
    "south": (("techos_a", 40.0, 7.5, -90, .9), ("techos_b", 40.0, 40, -90, .85), ("techos_c", 64, -12, -90, .9), ("manzana_ladrillo_b", 71, 15, -90, .8), ("techos_c", 64, 57, -90, .95),
              ("techos_b", 92, 4, -90, 1), ("manzana_ladrillo_a", 88, 42, -90, .88), ("techos_a", 88, -26, -90, 1), ("techos_b", 89, 73, -90, 1), ("techos_a", 113, -10, -90, 1), ("techos_b", 113, 23, -90, 1), ("techos_c", 114, 57, -90, .95)),
    "east": (("techos_b", 47, 74, -90, 1), ("techos_a", -33, 90, 0, 1), ("techos_c", 0, 91, 0, 1), ("techos_b", 33, 98, 0, 1), ("techos_c", -50, 114, 0, 1), ("techos_b", -17, 115, 0, 1), ("techos_a", 16, 120, 0, 1), ("techos_c", 60, 112, 0, 1)),
}
# The few high buildings on the side of the old quarter, slim and in the haze.
TALL_SOUTH = (("edificio_c", 566, 78, -90, .95), ("edificio_d", 655, -46, -90, .9), ("edificio_b", 470, 172, -90, .9))
KIT_HILLS = (0, 1120)            # the mountains beside Monserrate share its place


def city():
    """What one sees over the roofs and between them, outside the level. Roofs with the light
    of the street, then blocks that the haze of the game thins out, the towers of the centre in the north and mountains."""
    rng, out, taken = random.Random(29), [], []
    low = lambda x, y, r: min(rise(x + dx * r, y + dy * r) for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    def stand(label, node, x, y, turn, scale=1.0, z=None):
        out.append(dict(file="plaza", node=node, label=f"{label}_{len(out)}", x=x, y=y, z=round(low(x, y, 12) - .12 if z is None else z, 2), turn=turn, scale=scale, solid=False))
    for side, roofs in NEAR.items():
        for node, x, y, turn, scale in roofs:
            stand(f"near_{side}", node, x, y, turn, scale)
            taken.append((x, y, 19))
    for node, x, y, turn, scale in TALL_SOUTH:
        stand("far_city_south", node, x, y, turn, scale)
        taken.append((x, y, 13))
    tall = dict(techos_a=10, techos_b=10, techos_c=14, manzana_ladrillo_a=19, manzana_ladrillo_b=19, edificio_a=31, edificio_b=43, edificio_c=55, edificio_d=72)
    brick, roofs = ("manzana_ladrillo_a", "manzana_ladrillo_b"), ("techos_a", "techos_b", "techos_c")
    # Side, how many, which way (0 is south, 90 east), how far, what and how steep it may look.
    for side, count, ways, reach, nodes, steep in (
            ("south", 30, (-50, 58), (128, 330), (*roofs, *brick, *brick), .13), ("south", 26, (-50, 58), (330, 640), brick, .10),
            ("east", 24, (58, 122), (150, 420), (*roofs, *brick), .10),
            ("north", 26, (122, 228), (128, 350), (*roofs, *brick, *brick), .13), ("north", 16, (122, 215), (350, 640), (*brick, *brick, "edificio_a"), .085),
            ("west", 30, (228, 310), (118, 250), (*roofs, *roofs, *brick), .11), ("west", 40, (228, 310), (250, 900), (*brick, "edificio_a", "edificio_a", "edificio_b"), .15)):
        for _ in range(count):
            for _ in range(80):
                way, far = math.radians(rng.uniform(*ways)), reach[0] + (reach[1] - reach[0]) * rng.random() ** 1.4
                x, y, node = -8 + far * math.cos(way), 12 + far * math.sin(way), rng.choice(nodes)
                scale = rng.uniform(.8, 1.1)
                size = 19 if node.startswith(("techos", "manzana")) else 13
                if (tall[node] * scale + rise(x, y)) / far < steep and all(math.dist((x, y), q[:2]) > size + q[2] - 4 for q in taken):
                    face = math.degrees(way) - 90            # its front towards the level, more or less in line with the streets
                    stand(f"far_city_{side}", node, round(x, 1), round(y, 1), round(face / 90) * 90 + rng.choice((0, 0, 0, 12, -9)), round(scale, 2))
                    taken.append((x, y, size))
                    break
    stand("far_city_north", "torres_centro", -770, -30, 90, z=0)
    for node in ("cerros_sur", "cerros_norte"):
        stand("monserrate", node, *KIT_HILLS, 0, z=0)      # the name keeps them out of the haze of the city
    # The mountains go on to the south, and come into the end of the square from the left.
    stand("monserrate_range", "cerros_sur", 464, 1377, -30, 1.7, z=-6)
    return out


in_bytes_of = lambda value: [int(value[k:k + 2], 16) for k in (0, 2, 4)]


def bare(obj):
    """The second copy of the southern mountains leaves out the shrine: there is one Guadalupe."""
    obj.data = obj.data.copy()
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    top = max((v.co for v in mesh.verts), key=lambda c: c.z)
    gone = [f for f in mesh.faces if math.dist(f.calc_center_median()[:2], top[:2]) < 34 and f.calc_center_median().z > top.z - 62 and shrine(f, mesh)]
    print("SHRINE", len(gone), "faces, highest at", [round(c) for c in top], flush=True)
    bmesh.ops.delete(mesh, geom=gone, context="FACES")
    mesh.to_mesh(obj.data)
    mesh.free()


def shrine(face, mesh):
    """Whether a face has none of the greens and browns of a mountain."""
    u, v = face.loops[0][mesh.loops.layers.uv[0]].uv
    r, g, b = in_bytes_of(list(kit.PALETTE.values())[int(u * kit.GRID) + int((1 - v) * kit.GRID) * kit.GRID])
    return min(r, g, b) > 150 or r > 1.5 * g or max(r, g, b) < 60


def land():
    """The plain under it all, wide enough to end in the haze. It keeps its name: no light is
    baked for it."""
    old, part = bpy.data.objects["earth"], kit.Part()
    xs = (-2200, -900, -300, -100, -50, 0, 34, 60, 100, 160, 260, 463, 900, 2400)
    ys = (-2200, -900, -300, -100, -40, 0, 52, 80, 130, 190, 289, 500, 900, 1700)
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            part.face([(x, y, rise(x, y) - .08) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], "joint")
    new = part.finish("earth_new")
    old.data = new.data
    bpy.data.objects.remove(new)


def placed(e):
    """A place of the plan: pose(), then tilt about its own X, roll about its own Y and scale."""
    return pose(e["x"], e["y"], e.get("turn", 0), e.get("z", 0)) @ Matrix.Rotation(math.radians(e.get("tilt", 0)), 4, "X") @ Matrix.Rotation(math.radians(e.get("roll", 0)), 4, "Y") @ Matrix.Scale(e.get("scale", 1), 4)


def delivered(file):
    """A delivered model taken apart: node -> (mesh or None, matrix, parent), and the
    picture of its palette."""
    data = open(os.path.join(PROJECT, "art", "models", f"{file}.glb"), "rb").read()
    nodes = json.loads(data[20:20 + int.from_bytes(data[12:16], "little")])["nodes"]
    above = {nodes[c]["name"]: n["name"] for n in nodes for c in n.get("children", ())}
    images = set(bpy.data.images)
    found = bring(file)
    parts = {name: (o.data if o.type == "MESH" else None, o.matrix_world.copy(), above.get(name)) for name, o in found.items()}
    for obj in found.values():
        bpy.data.objects.remove(obj)
    return parts, next(i for i in bpy.data.images if i not in images)


def put(e, parts):
    """One placement: its node with all below it. `open` turns children on their hinge,
    with `shut0` on Day 23 only."""
    def chain(name):
        while name:
            yield name
            name = parts[name][2]
    root = e["node"]
    at = {n: parts[n][1].copy() for n in parts if root in chain(n) and not set(chain(n)) & set(e.get("without", ()))}
    shut = dict(at)
    for child, how in e.get("open", {}).items():
        angle, axis = how if isinstance(how, list) else (how, "z")
        swing = at[child] @ Matrix.Rotation(math.radians(angle), 4, axis.upper()) @ at[child].inverted()
        for n in at:
            if child in chain(n):
                at[n] = swing @ at[n]
    here, seen = placed(e) @ parts[root][1].inverted(), [n for n in at if parts[n][0]]
    for n in seen:
        twice = e.get("shut0") and at[n] != shut[n]
        for day, where in ((23, at[n]), (0, shut[n])) if twice else ((e.get("day"), at[n]),):
            name = e["label"] if len(seen) == 1 else f"{e['label']}_{n}"
            obj = bpy.data.objects.new(f"{name}_shut" if twice and day == 0 else name, parts[n][0])
            scene().collection.objects.link(obj)
            obj.matrix_world = here @ where
            if day is not None:
                obj["day"] = day
            if not e["solid"]:
                THROUGH.add(obj.name)


THROUGH = set()                  # one walks through these: notices, paint, cables


DOORS = {}                       # along both rows of the square: from where to where, by the row's facade


def doorways():
    for look, _, (x, y, turn) in rows():
        for front, way in ((SOUTH, 180), (NORTH, 0)):
            if turn == way and abs(y - front) < DEPTH + .1:
                kind = LOOKS.get(look, (look,))[0]
                at = [sorted((pose(x, y, turn) @ Vector((q[k], 0, 0))).x for k in (1, 2)) for q in openings(kind) if q[3] < .3]
                DOORS.setdefault(front, []).extend(at)


def furnish():
    """What the days since the infection left here, as calle_dia23.json says, what stood
    there before, the green of the square and the city around."""
    doorways()
    PLAN["placements"] += greens() + city()
    land()
    for name in PLAN["remove"]:
        bpy.data.objects.remove(bpy.data.objects[name])
    for obj in scene().objects:
        if obj.name.removeprefix("x_").startswith(tuple(PLAN["since23"])):
            obj["day"] = 23
    street = {o.data for o in scene().objects if o.type == "MESH"}
    files = {f: delivered(f) for f in sorted({e["file"] for e in PLAN["placements"]} - {"scene"})}
    wanted = {f: {e["node"] for e in PLAN["placements"] if e["file"] == f} for f in files}
    def below(parts, name, roots):
        while name and name not in roots:
            name = parts[name][2]
        return bool(name)
    # A file keeps the number of a swatch in a byte, so there is room beyond the picture's 144.
    for i in range(len(kit.NAMES), 256):
        kit.PALETTE[f"spare_{i}"] = "000000"
        kit.NAMES.append(f"spare_{i}")
    own_colours([({mesh for n, (mesh, _, _) in parts.items() if mesh and below(parts, n, wanted[f])}, image) for f, (parts, image) in files.items()], street)
    while kit.NAMES[-1].startswith("spare_"):
        kit.PALETTE.pop(kit.NAMES.pop())
    for e in PLAN["placements"]:
        put(e, files[e["file"]][0] if e["file"] in files else {e["node"]: (bpy.data.objects[e["node"]].data, Matrix(), None)})
    bare(next(o for o in scene().objects if o.name.startswith("monserrate_range")))
    assert len(kit.NAMES) <= 256, "a swatch is a byte"
    print("PALETTE", len(kit.NAMES), flush=True)
    bpy.data.objects["bag_a"].location.x -= .10
    turn_transformers()
    bpy.context.view_layer.update()
    print("FURNISHED", len(PLAN["placements"]), "placements", flush=True)


def blocks(day):
    """Boxes that nobody sees and nobody gets into."""
    for b in PLAN["blocks"]:
        if b.get("day", day) != day:
            continue
        w, d, h = b["size"]
        c = [placed(b) @ Vector((x * w / 2, y * d / 2, z * h)) for x, y, z in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
        yield b["label"], np.array([[c[i][:] for i in t] for i, j, k, m in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)) for t in ((i, j, k), (i, k, m))])


def hollow(front):
    """The front was modelled to be seen from the street, and its wall goes on
    behind the entrance. There the lobby is now."""
    mesh = bmesh.new()
    mesh.from_mesh(front.data)
    mesh.transform(front.matrix_world)
    side, top = (torre.LX1 - torre.LX0) / 2 + .07, torre.FIRST + torre.CEIL + .08
    for point, normal in (((0, 0, top), (0, 0, 1)), ((side, 0, 0), (1, 0, 0)), ((-side, 0, 0), (1, 0, 0))):
        near = [f for f in mesh.faces if f.calc_center_median().y < WEST - .3]
        parts = {*near, *(e for f in near for e in f.edges), *(v for f in near for v in f.verts)}
        bmesh.ops.bisect_plane(mesh, geom=list(parts), plane_co=point, plane_no=normal, dist=1e-4)
    middle = lambda f: f.calc_center_median()
    inside = [f for f in mesh.faces if abs(middle(f).x) < side and middle(f).z < top and WEST - (torre.LY1 - torre.FRONT) - 1.2 < middle(f).y < WEST - .3]
    bmesh.ops.delete(mesh, geom=inside, context="FACES")
    mesh.transform(front.matrix_world.inverted())
    mesh.to_mesh(front.data)
    mesh.free()
    print("HOLLOW", len(inside), "faces", flush=True)


def tower():
    """The tower at the west end. Its lobby and its doors come with its inside,
    but the lobby's walls and floor already count for who comes in."""
    place = pose(0, WEST, 180)
    front = bring("torre_fachada", place)
    lobby = bring("torre", place @ Matrix.Translation((-torre.EX, -torre.FRONT, torre.FIRST - torre.GROUND)))
    for name, obj in [*front.items(), *lobby.items()]:
        if name in ("tower_front", "entrance"):
            obj.name = name
        elif name != "lobby" or obj not in lobby.values():
            bpy.data.objects.remove(obj)
    hollow(front["tower_front"])
    pack = arrays(lobby["lobby"].data)
    corners = points_of(pack, lobby["lobby"].matrix_world)[pack["tri"].reshape(-1, 3)]
    bpy.data.objects.remove(lobby["lobby"])
    near = corners[corners[:, :, 1].max(1) > WEST - 2]
    print("TOWER", len(near), "triangles of the lobby count for walking", flush=True)
    return ("lobby", near)


def stands(obj, day):
    """Whether a piece is in the street on Day 23, or on Day 0."""
    return obj.get("day", day) == day


def touched(objects):
    """What looks different on Day 0 because of what comes or goes beside it: the
    taller that is, the further its shade reaches."""
    def box(obj):
        corners = np.array([obj.matrix_world @ Vector(c) for c in obj.bound_box])
        return corners.min(0), corners.max(0)
    boxes = {o: box(o) for o in objects}
    moved = [(*boxes[o], 1 + 1.5 * (boxes[o][1][2] - boxes[o][0][2])) for o in objects if "day" in o and not o.name.startswith(("mata_", "hojas_"))]
    return [o for o, (low, high) in boxes.items() if stands(o, 0) and any(np.linalg.norm(np.maximum(0, np.maximum(a - high, low - b))) < reach for a, b, reach in moved)]


RELIT = 9                        # steps of 255 that a corner may be off before Day 0 needs a light of its own


def bake_joined(objects, layer, absent=()):
    """What bake() does, on one mesh with everything in it, because Blender takes about a
    second for every object whatever its size. As zone.bake_together(): every object gets its
    own corners back, and faces stay as flat or as smooth as they were. What is `absent` lies
    far below. So a corner has the same place in the mesh on both days, and with it the same
    grain: where its light differs, something has changed."""
    def get(items, what, count, kind=np.int32):
        out = np.empty(count, kind)
        items.foreach_get(what, out)
        return out

    materials, points, corners, starts, slots, flat, uvs, orders = {}, [], [], [], [], [], [], []
    base = first = 0
    for obj in objects:
        mesh, world = obj.data, np.array(obj.matrix_world)
        nv, nl, nf = len(mesh.vertices), len(mesh.loops), len(mesh.polygons)
        start, sides, order = get(mesh.polygons, "loop_start", nf), get(mesh.polygons, "loop_total", nf), np.arange(nl)
        if np.linalg.det(world[:3, :3]) < 0:                 # mirrored: its faces go round the other way
            order = 2 * np.repeat(start, sides) + np.repeat(sides, sides) - 1 - order
        table = np.array([materials.setdefault(m, len(materials)) for m in mesh.materials] or [0])
        points.append(get(mesh.vertices, "co", nv * 3, np.float32).reshape(-1, 3) @ world[:3, :3].T + world[:3, 3] - (0, 0, 900 * (obj in absent)))
        corners.append(get(mesh.loops, "vertex_index", nl)[order] + base)
        starts.append(start + first)
        slots.append(table[get(mesh.polygons, "material_index", nf)])
        bent = get(mesh.corner_normals, "vector", nl * 3, np.float32).reshape(-1, 3) - np.repeat(get(mesh.polygon_normals, "vector", nf * 3, np.float32).reshape(-1, 3), sides, 0)
        flat.append(np.maximum.reduceat(np.abs(bent).max(1), start) < .02)
        uvs.append(get(mesh.uv_layers[0].data, "uv", nl * 2, np.float32).reshape(-1, 2)[order])
        orders.append(order + first)
        base, first = base + nv, first + nl
        obj.hide_render = True
    whole = bpy.data.meshes.new("joined")
    whole.vertices.add(base)
    whole.vertices.foreach_set("co", np.concatenate(points).astype(np.float32).ravel())
    whole.loops.add(first)
    whole.loops.foreach_set("vertex_index", np.concatenate(corners).astype(np.int32))
    whole.polygons.add(sum(map(len, starts)))
    whole.polygons.foreach_set("loop_start", np.concatenate(starts).astype(np.int32))
    for material in materials:
        whole.materials.append(material)
    whole.polygons.foreach_set("material_index", np.concatenate(slots).astype(np.int32))
    whole.polygons.foreach_set("use_smooth", ~np.concatenate(flat))
    whole.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(uvs).ravel())
    whole.update(calc_edges=True)
    one = bpy.data.objects.new("joined", whole)
    scene().collection.objects.link(one)
    bake([one], layer)
    light = get(whole.color_attributes[layer].data, "color", first * 4, np.float32).reshape(-1, 4)
    for obj, order in zip(objects, orders):
        mine = np.empty((len(order), 4), np.float32)
        mine[order - order.min()] = light[order.min():order.min() + len(order)]
        obj.data.color_attributes.new(layer, "FLOAT_COLOR", "CORNER").data.foreach_set("color", mine.ravel())
        obj.hide_render = False
    bpy.data.objects.remove(one)
    bpy.data.meshes.remove(whole)


def true_colours():
    """The picture of the palette was made before the models brought their colours: a new one
    in memory, for the light that goes from one surface to another. It has more rows than the
    first, and whatever lies in those is below its lower edge."""
    rows = math.ceil(len(kit.NAMES) / kit.GRID)
    table = np.ones((rows * kit.GRID, 4), np.float32)
    for i, value in enumerate(kit.PALETTE.values()):
        table[i, :3] = kit.hex_rgb(value)
    side = 8
    image = bpy.data.images.new("palette_now", kit.GRID * side, rows * side)
    image.pixels.foreach_set(table.reshape(rows, kit.GRID, 4)[::-1].repeat(side, 0).repeat(side, 1).ravel())
    for material in kit.materials():
        tree, share = material.node_tree, kit.GRID / rows
        picture = next(n for n in tree.nodes if n.type == "TEX_IMAGE")
        picture.image = image
        where, fit = tree.nodes.new("ShaderNodeUVMap"), tree.nodes.new("ShaderNodeMapping")
        fit.inputs["Location"].default_value, fit.inputs["Scale"].default_value = (0, 1 - share, 0), (1, share, 1)
        tree.links.new(where.outputs[0], fit.inputs[0])
        tree.links.new(fit.outputs[0], picture.inputs[0])


def main():
    t = time.time()
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJECT, "art", "models", "concepto.blend"))
    apartamento.colours()                         # before any index of a colour is taken
    empedrado.colours()
    clean()
    extend()
    dress()
    homes, unseen, inside, shut, doors = build_houses()
    lobby = tower()
    bpy.context.view_layer.update()
    neutral_materials()
    furnish()
    unseen = set(unseen)
    objects = [o for o in scene().objects if o.type == "MESH" and o not in unseen]
    distant = lambda o: o.name.startswith(("monserrate", "far_trees", "far_city"))
    outside = lambda o: o.name.startswith("near_")   # lit like the street, but nobody gets there and it shades nothing
    firsts = {}
    for obj in objects:
        firsts.setdefault(obj.data, obj)
    moved = {}
    for mesh, obj in firsts.items():
        if not distant(obj) and obj.name != "earth":
            if outside(obj) or obj.name.startswith(("mata_", "hojas_")):
                continue
            if not obj.name.removeprefix("x_").startswith(("road", "pavement", "paper")):
                n = unstick([obj], .008 if obj.name in ("tower_front", "entrance") else .004)
                if n:
                    moved[obj.name] = n
            split(mesh)
    print("APART", sum(moved.values()), "faces", dict(sorted(moved.items(), key=lambda q: -q[1])[:12]), round(time.time() - t, 1), "s", flush=True)
    print("ASSEMBLED", len(objects), "objects", len(firsts), "meshes", round(time.time() - t, 1), "s", flush=True)
    lit = [o for o in objects if not distant(o) and o.name != "earth"]
    base = {o: o.data for o in objects}

    order = {mesh: i for i, mesh in enumerate(firsts)}
    packs = [arrays(mesh) for mesh in firsts]
    cooked = "nobake" not in sys.argv
    around = [o for o in lit if outside(o)]
    again = touched([o for o in lit if not outside(o)])
    print("DAYS", {day: sum(o.get("day") == day for o in lit) for day in (23, 0)}, "lit twice", len(again), "of", len(lit), flush=True)
    if cooked:
        # Every copy is lit where it stands, so it needs a mesh of its own.
        for obj in lit:
            obj.data = obj.data.copy()
        sky()
        true_colours()
        level = [o for o in lit if not outside(o)]
        for day, layer, those in ((23, "light", around), (23, "light", level), (0, "noon", level)):
            for obj in lit:
                obj.hide_render = not stands(obj, day) or outside(obj) and those is level
            bake_joined(those, layer, {o for o in those if not stands(o, day)})
            print("BAKED", layer, round(time.time() - t, 1), "s", flush=True)
    again = set(again)

    def light_of(obj, pack, layer):
        return baked(obj, pack, layer) if cooked else np.ones(len(pack["tri"]))

    instances, lamps, pieces = [], [], []
    for obj in objects:
        k = order[base[obj]]
        pack = packs[k]
        points = points_of(pack, obj.matrix_world)
        entry = dict(mesh=k, name=obj.name, matrix=rows_of(obj.matrix_world))
        if "day" in obj:
            entry["day"] = obj["day"]
        if outside(obj) or obj.name.startswith("far_city"):
            entry["zone"] = "_".join(obj.name.split("_")[:-1])      # one thing to draw for every side
        if distant(obj):
            entry["far"] = True
        elif obj.name != "earth":
            first = light_of(obj, pack, "light") if stands(obj, 23) else None
            noon = (light_of(obj, pack, "noon") if obj in again else first) if stands(obj, 0) else None
            pieces.append((entry, obj.name, points[pack["tri"].reshape(-1, 3)], {23: first, 0: noon}))
        if obj.name == "tower_front" or outside(obj):
            # The sun of Day 0 stands behind them, and would leave the whole street in the shade.
            entry["shade"] = False
        glow = np.unique(pack["tri"].reshape(-1, 3)[pack["slot"] == 2])
        if "lamp" in obj.name and len(glow):
            x, y, z = points[glow].mean(0)
            entry["lamp"] = len(lamps)
            lamps.append([round(float(v), 3) for v in (x, z, -y)])
        instances.append(entry)

    triangles = {day: [(name, corners) for _, name, corners, light in pieces if light[day] is not None] for day in (23, 0)}
    coded = {day: iter(encode(triangles[day], [[light[day]] for *_, light in pieces if light[day] is not None], largest=.15)) for day in (23, 0)}
    lights, noons = [], []
    for entry, _, _, light in pieces:
        mine = [next(coded[day]) for day in (23, 0) if light[day] is not None]
        if len(mine) == 2:
            [(first, noon)] = both_days(*([one] for one in mine))
            lights.append(first)
            apart = np.abs(first.astype(int) - noon)
            if light[0] is not light[23] and ((apart > RELIT).mean() > .02 or (apart > 3 * RELIT).sum() > 2):
                entry["noon"] = True
                noons.append(noon)
        else:
            lights.append(mine[0])
    print("RELIT", len(noons), "pieces", sum(n.size for n in noons), "bytes", flush=True)

    # Copies are called like the first one, after an "x_".
    plain = lambda name: name.removeprefix("x_")
    step = lambda name: .02 if plain(name).startswith(SOLID) else .42 if name == "lobby" else .34
    ground = lambda name: plain(name).startswith(("road", "pavement", "drain", "entrance", "lobby")) or name.endswith(("_front", "_inside"))
    grids = {}
    for day in (23, 0):
        print("WALK on Day", day, flush=True)
        solid = [(name, corners) for name, corners in triangles[day] if name not in THROUGH] + [*blocks(day), lobby] + [(name, corners) for name, corners, only in inside if only in (None, day)]
        walk = Walk(solid, LOW, HIGH, step, ground, walls=[(-20, LOW.y, 24, WEST - 1.8), *shut])
        grids[day] = walk.close((0.0, -1.0), picture=f"{sys.argv[sys.argv.index('debug') + 1]}{day}.pgm" if "debug" in sys.argv else None)
        closed = [key for key, (x, y) in doors.items() if not walk.reached[int((y - LOW.y) / CELL), int((x - LOW.x) / CELL)]]
        print("DOORS", len(doors), "nobody gets to", closed, flush=True)
        if closed and cooked:
            raise SystemExit("Some houses cannot be entered")
    more = changes(in_bytes(grids[23]), in_bytes(grids[0]))
    gate = torre.GATE[1] - torre.EX + .25
    about = dict(**walk.info, name="street", own=[LOW.x, -HIGH.y, HIGH.x, -WEST + .1], changes=len(more))
    write(("street.json", "street.bin", "walk.bin"), packs, lights + noons, grids[23], dict(instances=instances, lamps=lamps, houses=homes, border=border((-gate, WEST - .1, gate, WEST - .1)), walk=about), more)
    print("DONE", round(time.time() - t, 1), "s")


if __name__ == "__main__":
    main()
