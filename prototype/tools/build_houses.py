"""Bake the rooms of every kind of house for the browser.

Opens art/models/casa_*_abierta.glb. Rooms, yard and doors are lit and measured
once per kind, in the house's own axes, and the browser sets them down wherever
build_street.py put a front of that kind. Bakes three lights apart (the sky as it
gets in while the street door is shut, what comes in when it opens, and the
lamps) and writes public/level/houses.*. Nothing under art/ is modified.

Run: Blender --background --factory-startup --python tools/build_houses.py
"""
import math
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
from mathutils import Matrix, Vector

from bake import CELL, Walk, arrays, bake, baked, changes, encode, in_bytes, measure, neutral_materials, points_of, rows_of, scene, sky, split, write

import apartamento
import casa_candelaria
import casas
import kit
from planes import apart as unstick
from homes import FRONT, GROUND, KINDS, ROOM, Storeys, house, moves, openings, sizes

APART = 60                       # metres between two kinds while they are lit
SHELL = .30                      # a face this large may keep the sun out
STEP, STAIR = .10, .25           # a solid may be this high and still be stepped over
OUTSIDE = 1.1                    # how far the grid goes on into the street


def role(name):
    """What the browser does with a piece: keep it always, draw it from close by, or move it."""
    if name.startswith(("door_", "shutter_")):
        return "leaf"
    return "after" if name.startswith("after_") else "room"


def to_street(name):
    return name.startswith(("door_street", "shutter_"))


# -- light ------------------------------------------------------------------------------
def around(place, kind):
    """What stands around a house in the street, so that no more sky gets in than there."""
    wide = sizes(kind)[0]
    boxes = [(-30, 30, -30, 20, -.2, -.02), (-30, 30, FRONT, FRONT + 3, -.2, .09), (-30, 30, -14.6, -9.4, 0, 5.8), (wide + .05, wide + 6, FRONT, -FRONT, 0, 5.8), (-wide - 6, -wide - .05, FRONT, -FRONT, 0, 5.8)]
    for x0, x1, y0, y1, z0, z1 in boxes:
        mesh = bpy.data.meshes.new("around")
        mesh.from_pydata([place @ Vector((x, y, z)) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        scene().collection.objects.link(bpy.data.objects.new("around", mesh))


def lamp(kind, matrix, energy, **more):
    data = bpy.data.lights.new("lamp", kind)
    data.energy = energy
    for key, value in more.items():
        setattr(data, key, value)
    obj = bpy.data.objects.new("lamp", data)
    scene().collection.objects.link(obj)
    obj.matrix_world = matrix
    return obj


def pane(place, box, bright, y):
    """An opening of the front as a lamp that shines into the room, as bright as
    that share of an open sky."""
    x0, x1, z0, z1 = box
    turn = Matrix.Translation(((x0 + x1) / 2, y, (z0 + z1) / 2)) @ Matrix.Rotation(math.radians(90), 4, "X")
    return lamp("AREA", place @ turn, math.pi * (x1 - x0) * (z1 - z0) * bright, shape="RECTANGLE", size=x1 - x0, size_y=z1 - z0)


# Curtains and shutters let part of the day in; boards, only what gets between them.
THROUGH = {"grille": 1.5, "shutters": 1.3, "french": 1.3, "blind": .7, "shop": 1.6}


def day(houses):
    sky(1.0)
    found = []
    for kind, (place, parts) in houses.items():
        for sort, x0, x1, z0, z1 in openings(kind):
            if sort in THROUGH:
                top = z1 - .66 if sort == "shop" else z1
                found.append(pane(place, (x0, x1, z0, top), THROUGH[sort], ROOM + .06 if z0 < 2.5 else FRONT + .24))
    return found


def door(houses):
    """What the street door, or the rest of the shutter, lets in when it opens."""
    sky(0)
    found = []
    for kind, (place, parts) in houses.items():
        for sort, x0, x1, z0, z1 in openings(kind):
            if sort in ("door", "boarded"):
                found.append(pane(place, (x0, x1, z0, z1), 1.8, ROOM + .06))
            elif sort == "shop":
                found.append(pane(place, (x0, x1, z1 - .66, z1), 1.8, ROOM + .06))
    return found


def lamps(houses):
    """Bulbs under the ceiling, and small ones on a table or before a saint."""
    sky(0)
    found = []
    for kind, (place, parts) in houses.items():
        upper = sizes(kind)[2]
        for name, obj in parts.items():
            if name.startswith("light_"):
                at = obj.matrix_world.translation
                above = at.z - (upper if upper and at.z > upper else GROUND)
                small = above < 1.4
                found.append(lamp("POINT", Matrix.Translation(at - Vector((0, 0, 0 if small else .03))), 4 if small else 9 if "patio" in name else 15, shadow_soft_size=.05))
    return found


SHUT = {}                        # where every leaf stands when it is shut


def pose(houses, street, rest):
    """Opens or shuts the doors to the street, and all the others."""
    for place, parts in houses.values():
        for name, obj in parts.items():
            move = moves(obj) if role(name) == "leaf" else None
            if move:
                share = street if to_street(name) else rest if "balcony" not in name else 0
                turn = Matrix.Rotation(move[1] * share, 4, "Z") if move[0] == "turn-y" else Matrix.Translation((0, 0, move[1] * share))
                obj.matrix_world = SHUT[obj] @ turn if move[0] == "turn-y" else turn @ SHUT[obj]
    bpy.context.view_layer.update()


# -- where a body fits --------------------------------------------------------------------
def walks(kind, parts, back, picture=None):
    """A grid per storey in the house's own axes, and what is different in it on Day 0,
    without the mess. Doors are left to the game."""
    wide, _, floor = sizes(kind)
    solid = []
    for name, (obj, pack) in parts.items():
        solid.append((name, points_of(pack, back @ obj.matrix_world)[pack["tri"].reshape(-1, 3)]))
    end = max(c[:, :, 1].max() for name, c in solid if name in ("patio", "floor_0"))
    low = Vector([math.floor(v / CELL) * CELL for v in (-wide - .5, FRONT - OUTSIDE - .3)])
    high = Vector([math.ceil(v / CELL) * CELL for v in (wide + .5, end + .4)])
    x0, x1, y0, y1, z = -wide - 1, wide + 1, FRONT - 2, FRONT, .10
    solid.append(("pavement", np.array([[(x0, y0, z), (x1, y0, z), (x1, y1, z)], [(x0, y0, z), (x1, y1, z), (x0, y1, z)]], np.float32)))
    entrance = next(q for q in openings(kind) if q[0] in ("door", "boarded", "shop"))
    start = ((entrance[1] + entrance[2]) / 2, FRONT - .55)
    tidy = [(name, corners) for name, corners in solid if role(name) != "after"]
    days = [(some, Storeys(some, low, high, floor, start)) for some in (solid, tidy)]
    found = days[0][1]
    print("  STEPS of", round(found.rise, 4), "m", flush=True)
    layers, about, more = [], [], b""
    for upper in (False, True) if floor else (None,):
        storeys = [one.storey(upper) for _, one in days]
        base = round(min(float(height.min()) for height, *_ in storeys), 3)
        unit = math.ceil((max(height.max() for height, *_ in storeys) - base) / 254 * 1e5) / 1e5
        name = f"{kind} {'one storey' if upper is None else 'upstairs' if upper else 'downstairs'}"
        grids = []
        for day, (some, one), (height, stairs, nothing) in zip((23, 0), days, storeys):
            # Leaves are the game's, and nobody goes on along the front from here.
            walk = Walk(some, low, high, lambda name: STEP, floor=lambda xs, ys: height, base=base, unit=unit, loose=np.where(stairs, STAIR, 0),
                        walls=[(-99, -99, 99, FRONT - OUTSIDE), (-99, end + .2, 99, 99), (-99, -99, -wide - .3, 99), (wide + .3, -99, 99, 99)])
            walk.shut(nothing)
            print("GRID", name, "on Day", day, flush=True)
            grids.append(walk.close(one.landing(measure(walk.crouch)) if upper else start, picture=picture and f"{picture}_{name.replace(' ', '_')}_{day}.pgm"))
        layers += grids[0]
        other = changes(*map(in_bytes, grids))
        more += other
        own = (-wide + .1, -(end - .05), wide - .1, -ROOM + (1.4 if upper else 0))
        tall = [-9, 99] if upper is None else [found.middle, 99] if upper else [-9, found.middle]
        about.append(dict(**walk.info, changes=len(other), name=str(int(bool(upper))), own=[round(float(v), 3) for v in own], tall=[round(float(v), 3) for v in tall]))
    return layers, about, more


# ------------------------------------------------------------------------------------------
def main():
    t = time.time()
    chosen = sys.argv[sys.argv.index("only") + 1].split(",") if "only" in sys.argv else KINDS
    kit.reset()
    apartamento.colours()                         # the models use them, and the street's palette has them too
    kit.materials()
    houses = {}
    for i, kind in enumerate(chosen):
        place = Matrix.Translation((APART * i, 0, 0))
        parts = house(kind, place)
        houses[kind] = (place, parts)
        around(place, kind)
        for name, obj in parts.items():
            if role(name) == "leaf":
                SHUT[obj] = obj.matrix_world.copy()
    neutral_materials()
    shader = next(n for n in bpy.data.materials["zp_glass"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Alpha"].default_value = 0              # daylight comes through
    # Fronts, roofs and boards are drawn and lit by the street.
    mine = lambda name: name not in ("front", "roof", "sign") and not name.startswith("after_boards")
    rooms = [(kind, name, obj) for kind, (_, parts) in houses.items() for name, obj in parts.items() if obj.type == "MESH" and mine(name)]
    for kind in houses:
        # Thresholds, rugs and tiles lie in the same plane as the floor they were put on.
        print("APART", kind, unstick([obj for one, name, obj in rooms if one == kind and role(name) != "leaf"]), "faces", round(time.time() - t, 1), "s", flush=True)
    for _, name, obj in rooms:
        if role(name) == "room":
            split(obj.data, .375, .55, .05)
    packs = [arrays(obj.data) for *_, obj in rooms]
    print("ASSEMBLED", len(rooms), "pieces", sum(len(p["swatch"]) for p in packs), "triangles", round(time.time() - t, 1), "s", flush=True)

    cooked = "nobake" not in sys.argv
    objects = [obj for *_, obj in rooms]
    leaves = [obj for _, name, obj in rooms if role(name) == "leaf"]
    if cooked:
        for layer, light, street, rest, lit in (("day", day, 0, 1, objects), ("day_shut", day, 0, 0, leaves), ("door", door, 1, 1, objects), ("lamps", lamps, 0, 1, objects), ("lamps_shut", lamps, 0, 0, leaves)):
            pose(houses, street, rest)
            shining = light(houses)
            bake(lit, layer)
            for obj in shining:
                bpy.data.objects.remove(obj)
            print("BAKED", layer, round(time.time() - t, 1), "s", flush=True)
        pose(houses, 0, 0)

    def light_of(obj, pack, layer):
        first = baked(obj, pack, layer)
        return np.maximum(first, baked(obj, pack, f"{layer}_shut")) if f"{layer}_shut" in obj.data.color_attributes else first

    instances, triangles, lights = [], [], []
    for k, ((kind, name, obj), pack) in enumerate(zip(rooms, packs)):
        place = houses[kind][0]
        entry = dict(mesh=k, name=name, kind=chosen.index(kind), role=role(name), matrix=rows_of(place.inverted() @ obj.matrix_world))
        if moves(obj):
            entry["move"] = moves(obj)
        instances.append(entry)
        triangles.append((name, points_of(pack, obj.matrix_world)[pack["tri"].reshape(-1, 3)]))
        # The street's own light last: it is the one that everything has.
        lights.append([light_of(obj, pack, layer) if cooked else np.full(len(pack["tri"]), .3) for layer in ("door", "lamps", "day")])
    glow = np.concatenate([rows[1] for rows in lights])
    scales = [1.0, float(np.percentile(glow[glow > .004], 99.6)), 1.0]
    print("SCALES", [round(s, 3) for s in scales], "medians", [round(float(np.median(np.concatenate([rows[i] for rows in lights]))), 4) for i in range(3)])

    layers, kinds, more = [], [], b""
    for kind, (place, parts) in houses.items():
        still = {name: (obj, arrays(obj.data)) for name, obj in parts.items() if obj.type == "MESH" and role(name) != "leaf" and not name.startswith("after_boards")}
        mine, about, other = walks(kind, still, place.inverted(), sys.argv[sys.argv.index("debug") + 1] if "debug" in sys.argv else None)
        layers += mine
        more += other
        marks = {}
        for name, obj in parts.items():
            if name.startswith(("spot_", "light_")):
                at = place.inverted() @ obj.matrix_world.translation
                marks[name] = [round(v, 3) for v in (at.x, at.z, -at.y)]
        kinds.append(dict(name=kind, marks=marks, walk=about))
    write(("houses.json", "houses.bin", "houses.walk.bin"), packs, encode(triangles, lights, scales, unknown=.03, drop=lambda name: role(name) == "room", largest=.15), layers,
          dict(kinds=kinds, instances=instances, lights=[round(s, 4) for s in scales]), more)
    print("DONE", round(time.time() - t, 1), "s")


if __name__ == "__main__":
    main()
