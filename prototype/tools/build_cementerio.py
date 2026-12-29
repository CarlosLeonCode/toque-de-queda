"""Bake the Cementerio Central for the browser, with the front on Calle 26 and Carrera 19.

The pieces come from art/src/cementerio.py, some from ayuelos.py and from the delivered
models. Here one only finds where everything stands, in metres of the plan: 0, 0 is the
middle of the oval gallery, x runs along Calle 26, z away from it. Day 23 is the only day.

The zone lies a kilometre away from La Candelaria in the same space, so that no spot
belongs to both.

Run: Blender --background --factory-startup --python tools/build_cementerio.py -- [look folder [view ...] | nobake] [debug path]
"""
import math
import os
import random
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import bake as baker

baker.CELL = CELL = 1 / 8        # a coarser grid than indoors: it is forty times as large

from bake import Walk, arrays, bake, baked, encode, neutral_materials, own_colours, points_of, rows_of, scene, sky, split, write

import ayuelos
import build_street as street
import calle
import cementerio as pieces
import kit
from ayuelos import KERB
from build_street import new_piece, pose
from zone import bake_together

OFFSET = (22, 1000)              # x, z of the zone in the space that all levels share
HALF = .5                        # metres of one cell of the painting


# == for any zone ==========================================================================
def at(x, z, turn=0, y=0.0):
    """A spot of the plan."""
    return pose(x, -z, turn, y)


def stand(part, name, x, z, turn=0, y=0.0, tilt=0):
    return new_piece(part, name, x, -z, turn, y, tilt)


def again(obj, name, x, z, turn=0, y=0.0):
    """The same shape at another place."""
    new = bpy.data.objects.new(name, obj.data)
    scene().collection.objects.link(new)
    new.matrix_world = at(x, z, turn, y)
    return new


def centred(obj):
    """Its origin in the middle, so that the browser knows where it is."""
    bpy.context.view_layer.update()
    world = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
    middle = Vector(((world.min(0) + world.max(0)) / 2)[:2].tolist() + [0])
    obj.data.transform(Matrix.Translation(-middle) @ obj.matrix_world)
    obj.matrix_world = Matrix.Translation(middle)
    return obj


DOORS = {}                       # name -> how far it turns, in degrees


def hang(part, name, frame, x, y, z=0.0, turn=0, swing=95):
    """A door in the axes of what it belongs to: its hinge there, and how far it opens.
    Light is baked with it open."""
    obj = part.finish(name)
    obj.matrix_world = frame @ pose(x, y, turn, z)
    DOORS[name] = swing
    return obj


def paint_grid(paint, x0, z0, x1, z1):
    grid = np.full((round((z1 - z0) / HALF), round((x1 - x0) / HALF)), "W")
    for kind, a0, b0, a1, b1 in paint:
        a, b, c, d = (max(0, round((v - o) / HALF)) for v, o in ((a0, x0), (a1, x0), (b0, z0), (b1, z0)))
        grid[c:d, a:b] = kind
    return grid


def lay(grid, near, origin, shades, heights, inner, edges=(), names=None, seed=8, broad=""):
    """The ground in tiles of a metre, finer where something heavy stands on it. `inner`
    is the rectangle where anybody walks; `edges` are pairs of kinds with a low border
    of stone between them. Where nothing stands, the kinds in `broad` have tiles of two
    metres, and everything outside `inner` some of four."""
    rng, (rows, cols), (px, pz) = random.Random(seed), grid.shape, origin
    parts, wide = {}, round(28 / HALF)

    def tile(i, j, n):
        kind = grid[j, i]
        colors, weights = shades[kind]
        x, y, z, s = px + i * HALF, -(pz + j * HALF), heights[kind], n * HALF
        part = parts.setdefault((kind, i // wide, j // wide), kit.Part())
        part.face([(x, y - s, z), (x + s, y - s, z), (x + s, y, z), (x, y, z)], rng.choices(colors, weights)[0])

    done = np.zeros(grid.shape, bool)
    for n in (8, 4) if broad else ():
        for j in range(0, rows - n + 1, n):
            for i in range(0, cols - n + 1, n):
                kind, x, z = grid[j, i], px + i * HALF, pz + j * HALF
                within = inner[0] - 6 <= x <= inner[2] + 2 and inner[1] - 6 <= z <= inner[3] + 2
                if done[j, i] or kind == "X" or within and (n == 8 or kind not in broad or near[j:j + n, i:i + n].any()) or (grid[j:j + n, i:i + n] != kind).any():
                    continue
                tile(i, j, n)
                done[j:j + n, i:i + n] = True

    for j in range(0, rows - 1, 2):
        for i in range(0, cols - 1, 2):
            if done[j, i]:
                continue
            block = grid[j:j + 2, i:i + 2]
            outside = not (inner[0] - 2 <= px + i * HALF <= inner[2] + 2 and inner[1] - 2 <= pz + j * HALF <= inner[3] + 2)
            if (block == block[0, 0]).all() and (outside or not near[j:j + 2, i:i + 2].any()):
                if block[0, 0] != "X":
                    tile(i, j, 2)
            else:
                for b in (j, j + 1):
                    for a in (i, i + 1):
                        if grid[b, a] != "X":
                            tile(a, b, 1)
    low = np.isin(grid, [kind for kind, height in heights.items() if height == 0])

    def runs(edge, axis, side, use):
        lines = edge if axis == 0 else edge.T
        for k in np.nonzero(lines.any(1))[0]:
            on = np.nonzero(lines[k])[0]
            for run in np.split(on, np.nonzero(np.diff(on) > 1)[0] + 1):
                along0, along1, across = run[0] * HALF, (run[-1] + 1) * HALF, (k + 1) * HALF
                if axis == 0:              # an edge along x, at some z
                    p, q = (px + along0, -(pz + across)), (px + along1, -(pz + across))
                    p, q = (q, p) if side == 0 else (p, q)
                else:                      # an edge along z, at some x
                    p, q = (px + across, -(pz + along0)), (px + across, -(pz + along1))
                    p, q = (p, q) if side == 0 else (q, p)
                count = max(1, round((along1 - along0) / 24))
                for n in range(count):
                    u, v = Vector(p).lerp(Vector(q), n / count), Vector(p).lerp(Vector(q), (n + 1) / count)
                    use(parts.setdefault(("K", int((u.x - px) / 28), int((-u.y - pz) / 28)), kit.Part()), u, v)

    for axis in (0, 1):
        a, b = (grid[:-1], grid[1:]) if axis == 0 else (grid[:, :-1], grid[:, 1:])
        c, d = (low[:-1], low[1:]) if axis == 0 else (low[:, :-1], low[:, 1:])
        for side in (0, 1):
            runs(c & ~d if side == 0 else ~c & d, axis, side, lambda part, u, v: ayuelos.kerb(part, u.x, u.y, v.x, v.y))
        for one, other in edges:
            for side, (p, q) in enumerate(((one, other), (other, one))):
                runs(np.isin(a, list(p)) & np.isin(b, list(q)), axis, side, border)
    for (kind, i, j), part in parts.items():
        centred(part.finish(f"{(names or {}).get(kind, 'pavement_kerb')}_{i}_{j}"))


def border(part, u, v):
    """A row of low stones along a path."""
    wall = ayuelos.Wall(part, tuple(u), tuple(v))
    count = max(1, round(wall.long / .9))
    for k in range(count):
        wall.slab(wall.long * k / count + .015, wall.long * (k + 1) / count - .015, KERB - .05, KERB + (.055 if k % 2 else .045), ("stone_lt", "stone", "wall_white_dk")[k % 3], .06, -.08)


def party_walls(found, ends, front, back, turn=0):
    """Party walls where a row of ready houses ends, for the models have none. Each one
    follows the roof beside it, a little higher. `ends` are (x, side) in the row's axes."""
    bpy.context.view_layer.update()
    corners, faces = [], []
    for obj in scene().objects:
        if obj.type == "MESH" and obj.name.startswith(found) and obj.name.endswith(("_roof", "_front")):
            start = len(corners)
            corners += [obj.matrix_world @ v.co for v in obj.data.vertices]
            faces += [[start + i for i in f.vertices] for f in obj.data.polygons]
    tree = BVHTree.FromPolygons(corners, faces)
    for n, (x, side) in enumerate(ends):
        top = []
        for k in range(13):
            y = front + (back - front) * k / 12
            hits = [tree.ray_cast(Vector((x - side * d, y, 20)), Vector((0, 0, -1)))[0] for d in (.12, .3, .5)]
            top.append((y, max((hit.z for hit in hits if hit), default=0) + .14))
        while top and top[-1][1] < 2:
            top.pop()
        part, a, b = ayuelos.Part(), x - side * .04, x + side * .22
        a, b = min(a, b), max(a, b)
        color = ("wall_ochre_dk", "tile_b", "wall_white_dk")[n % 3]
        for (y0, z0), (y1, z1) in zip(top, top[1:]):
            part.face([(b, y0, 0), (b, y1, 0), (b, y1, z1), (b, y0, z0)], color)
            part.face([(a, y1, 0), (a, y0, 0), (a, y0, z0), (a, y1, z1)], color)
            part.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], "stone")
        (y0, z0), (y1, z1) = top[0], top[-1]
        part.face([(a, y0, 0), (b, y0, 0), (b, y0, z0), (a, y0, z0)], color)
        part.face([(b, y1, 0), (a, y1, 0), (a, y1, z1), (b, y1, z1)], color)
        part.finish(f"solid_wall_gable_{n}")


def deliver(vehicles, more, ground=lambda x, z: 0.0):
    """Vehicles and street pieces that other hands have delivered."""
    entries = [dict(file=f, node=f, x=x, y=-z, z=ground(x, z), turn=turn, open=how, label=f"solid_{f}_{n}", solid=True) for n, (f, x, z, turn, how) in enumerate(vehicles)]
    entries += [dict(file=f, node=node, x=x, y=-z, z=y, turn=turn, label=f"solid_{node}_m{n}", solid=True) for n, (f, node, x, z, turn, y) in enumerate(more)]
    files = {f: street.delivered(f) for f in sorted({e["file"] for e in entries})}
    for e in entries:
        street.put(e, files[e["file"]][0])
    bpy.context.view_layer.update()
    return [({mesh for mesh, _, _ in parts.values() if mesh}, image) for parts, image in files.values()]


def horizon(middle, way, roofs=(150, 250)):
    """The hills over the city to the east, and roofs in between, so many metres away.
    Only their outline shows."""
    rng, part, middle = random.Random(2), kit.Part(), Vector((*middle, 0))
    ridge = []
    for k in range(41):
        a = way + math.radians(-62 + 124 * k / 40)
        tall = 62 + 26 * math.sin(k * .55) + 13 * math.sin(k * 1.7 + 1) + rng.uniform(-5, 5)
        ridge.append((middle + Vector((900 * math.cos(a), 900 * math.sin(a), 0)), tall * math.sin(math.pi * (k + 1.5) / 43) ** .5))
    for (p, h), (q, g) in zip(ridge, ridge[1:]):
        part.face([(q.x, q.y, -5), (p.x, p.y, -5), (p.x, p.y, h), (q.x, q.y, g)], "hill_b")
    part.finish("far_hills")
    part = kit.Part()
    placed = []
    for k in range(64):
        wide, tall = rng.uniform(10, 24), rng.choice((9, 12, 15, 18, 24, 33))
        r = 0.5 * math.hypot(wide, wide * .7)
        for attempt in range(8):
            a = math.tau * k / 64 + rng.uniform(-.045, .045) + attempt * 0.03
            far = rng.uniform(*roofs)
            cx, cy = middle.x + far * math.cos(a), middle.y + far * math.sin(a)
            if all(math.hypot(cx - ox, cy - oy) >= r + or_ + 6.0 for ox, oy, or_ in placed):
                placed.append((cx, cy, r))
                turn = Matrix.Rotation(a, 3, "Z")
                part.box((wide, wide * .7, tall), (cx, cy, tall / 2 - 2), "tile_d", turn=turn)
                if tall >= 18:
                    part.box((wide * 0.56, wide * .7 * 0.56, 2.2), (cx, cy, tall + 1.1 - 2), "stone_dk", turn=turn)
                break
    part.finish("far_roofs")
    earth = kit.Part()
    earth.face([(-500, -500, -1.9), (500, -500, -1.9), (500, 500, -1.9), (-500, 500, -1.9)], "asphalt")
    earth.finish("earth")


def near_things(grid, origin, skip):
    """Cells where the ground is cut finer, around whatever leaves a dark edge on it."""
    near, (px, pz) = np.zeros_like(grid, bool), origin
    for obj in scene().objects:
        if obj.type != "MESH" or obj.name.startswith(skip):
            continue
        corners = np.array([obj.matrix_world @ Vector(c) for c in obj.bound_box])
        (x0, y0), (x1, y1) = corners.min(0)[:2] - .4, corners.max(0)[:2] + .4
        if corners[:, 2].min() < .6 and (x1 - x0) * (y1 - y0) < 240:
            i0, i1, j0, j1 = (max(0, int(v / HALF)) for v in (x0 - px, x1 - px + HALF, -y1 - pz, -y0 - pz + HALF))
            near[j0:j1, i0:i1] = True
    return near


def cook(name, unseen, keep, unlit=(), nobake=False, started=0.0, rooms=()):
    """Cuts, bakes and packs everything in the scene. `keep` are the pieces that lose no
    hidden triangle; `unlit` those that let light through and get a flat one themselves.
    `rooms` are boxes of the plan (x0, z0, x1, z1, height): an eye gets used to the dark, so
    what little light comes in there counts for more.
    Gives back what write() wants, and the triangles for the walk grids."""
    unseen = set(unseen)
    objects = [o for o in scene().objects if o.type == "MESH" and o not in unseen]
    distant = lambda o: o.name.startswith(("far_hills", "far_roofs"))
    firsts = {}
    for obj in objects:
        firsts.setdefault(obj.data, obj)
    for mesh, obj in firsts.items():
        if not distant(obj) and obj.name != "earth" and not obj.name.startswith(("road", "pavement", "marks", "block_tower")):
            split(mesh, *((2.5, 3.2, 1.5) if obj.name.startswith("block") else (1.0, 1.5, .3)))
    lit = [o for o in objects if not distant(o) and o.name != "earth" and not o.name.startswith(tuple(unlit) or ("?",))]
    base, order = {o: o.data for o in objects}, {mesh: i for i, mesh in enumerate(firsts)}
    packs = [arrays(mesh) for mesh in firsts]
    if nobake:
        weight = {}
        for o in objects:
            key = o.name.rstrip("0123456789").rstrip("_")[:16]
            weight[key] = weight.get(key, 0) + len(packs[order[base[o]]]["swatch"])
        print("WEIGHT", sorted(weight.items(), key=lambda e: -e[1])[:28], flush=True)
    print("ASSEMBLED", len(objects), "objects", len(firsts), "meshes", sum(len(packs[order[base[o]]]["swatch"]) for o in objects), "triangles", round(time.time() - started, 1), "s", flush=True)
    closed = {}
    for door, swing in DOORS.items():
        obj = bpy.data.objects[door]
        closed[obj] = obj.matrix_world.copy()
        obj.matrix_world = obj.matrix_world @ Matrix.Rotation(math.radians(swing), 4, "Z")
    if not nobake:
        for obj in objects:
            if obj not in lit:
                obj.hide_render = True
        for obj in lit:
            obj.data = obj.data.copy()
        sky()
        bake_together(lit)
        print("BAKED", round(time.time() - started, 1), "s", flush=True)
    bpy.context.view_layer.update()
    away, lit = Matrix.Translation((OFFSET[0], -OFFSET[1], 0)), set(lit)
    instances, lamps, solid = [], [], []
    for obj in objects:
        k = order[base[obj]]
        pack = packs[k]
        points = points_of(pack, obj.matrix_world)
        entry = dict(mesh=k, name=obj.name, matrix=rows_of(away @ closed.get(obj, obj.matrix_world)))
        if obj in closed:
            entry["move"] = ["turn-y", round(math.radians(DOORS[obj.name]), 4)]
        if distant(obj):
            entry["far"] = True
        elif obj.name != "earth":
            light = baked(obj, pack) if not nobake and obj in lit else np.full(len(pack["tri"]), .55 if obj not in lit else 1.0)
            corners = points[pack["tri"].reshape(-1, 3)]
            if rooms and not nobake and obj in lit:
                light, middle = np.array(light).reshape(len(corners), 3).copy(), corners.mean(1)
                for x0, z0, x1, z1, tall in rooms:
                    inside = (middle[:, 0] > x0) & (middle[:, 0] < x1) & (-middle[:, 1] > z0) & (-middle[:, 1] < z1) & (middle[:, 2] < tall)
                    light[inside] = np.where(light[inside] > 0, np.maximum(light[inside], .95 * np.clip(light[inside], 0, 1) ** .55), light[inside])
            solid.append((entry, obj.name, corners, np.array(light).reshape(-1)))
        glow = np.unique(pack["tri"].reshape(-1, 3)[pack["slot"] == 2])
        if "lamp" in obj.name and len(glow):
            x, y, z = points[glow].mean(0)
            entry["lamp"] = len(lamps)
            lamps.append([round(float(v), 3) for v in (x + OFFSET[0], z + (.30 if "candle" in obj.name else 0), -y + OFFSET[1])])
        instances.append(entry)
    triangles = [(label, corners) for _, label, corners, _ in solid]
    lights = encode(triangles, [[light] for *_, light in solid], drop=lambda label: not label.startswith(keep), largest=.15)
    return packs, lights, instances, lamps, [(label, corners) for label, corners in triangles if not label.startswith(("door_", "paper_", "marks_"))]


def settle(things, ground=0.0):
    """Puts everything to find on whatever is under it, and prints the lines for loot.ts.
    `things` are key, item, x, z, the height to look down from, yaw."""
    graph, start = bpy.context.evaluated_depsgraph_get(), len(bpy.data.objects)
    for key, item, x, z, top, yaw in things:
        hit, spot, *_, obj, _ = scene().ray_cast(graph, Vector((x, -z, top)), Vector((0, 0, -1)))
        print(f'LOOT   ["{key}", "{item}", {x + OFFSET[0]:.2f}, {max(spot.z, ground) if hit else 0:.3f}, {z + OFFSET[1]:.2f}, {yaw:.2f}],', "//", obj.name if hit else "NOTHING", flush=True)


def moved(spots):
    """Marks of the plan in the space that all levels share."""
    return {name: [round(x + OFFSET[0], 3), y, round(z + OFFSET[1], 3), round(yaw, 4)] for name, (x, y, z, yaw) in spots.items()}


def place(info, name, own, **more):
    info = dict(**info, name=name, own=[own[0] + OFFSET[0], own[1] + OFFSET[1], own[2] + OFFSET[0], own[3] + OFFSET[1]], **more)
    info["x"] += OFFSET[0]
    info["z"] += OFFSET[1]
    return info


# == the cemetery ===========================================================================
# After photos (notes kept by the author). 0, 0 is the middle of the oval gallery; x runs
# along Calle 26 towards the centre (azimuth 145), z away from it (azimuth 235). The oval and
# the distances round it have 0.70 of their real size; buildings and heights are real.
X0, X1, Z0, Z1 = -112, 72, -93, 82                   # where one can walk at most
LOW, HIGH = Vector((X0 - 3, -Z1 - 3)), Vector((X1 + 3, -Z0 + 3))
P0, P1 = (-200, -152), (140, 116)                    # corners of the painting
WEST, EAST, NORTH, SOUTH = -79, 71, -70.2, 82        # the walls round it
GATE, CHAPEL = (0, -57.5), (0, 47.5)                 # the gate's middle at the edge of the oval; the chapel's own
FENCE = -63.6                                        # the railing before the gate; walls lead to it from the street
LODGE = (-5.9, -54.9)
HUT, TANK = (-66.0, 74.0), (61.0, 76.0)
PATH = 3.7                                           # the brick path round the oval
AISLE = 4.6                                          # half of the avenue inside it
# Two places of the story. A quiet corner on the grass, far from the avenue, where the family
# will bury its dog: nothing stands on it. And the tools, over the bench of the shed.
CORNER = (-55.6, 78.4)
MARKS = {"tumba_perro": (*CORNER, 0.0, 180), "herramientas": (HUT[0] + 1.32, HUT[1] - 1.7, 1.66, 180)}      # x, z, height, turn
WORKSHOPS = [(-108, -20, 12, 8, ("EL RECUERDO", "MARMOLERIA"), ("wall_white", "wall_white_dk", "zocalo_grey"), 1), (-108, 18, 11, 8, ("LA PALOMA", "LAPIDAS Y FLORES"), ("wall_white", "stain", "zocalo_grey"), 2)]
OPEN = {(0, 8): 0, (2, 12): 1, (3, 9): 3, (5, 12): 0}      # row and number of the mausoleums one can enter, and their kind

# Graves dug in a hurry: kind, what the board says, x, z, turn. The row between the brick way
# and the chapel ends in two that are open and empty.
FRESH = [(0, None, -21.4, 78.8, 183), (1, "ABUELA", -19.3, 78.7, 178), (2, None, -17.1, 78.9, 180), (1, "SIN NOMBRE", -14.9, 78.6, 184), (3, None, -12.9, 79.1, 176), (0, None, -10.9, 78.7, 181), (1, "SIN NOMBRE", -8.8, 78.8, 177), (0, None, -6.7, 78.9, 182),
         (1, "MI VIEJO", 8.6, 66.0, 2), (0, None, 10.7, 65.7, -3), (3, None, 15.0, 66.2, 4), (2, None, 19.0, 65.8, 0), (1, "VECINA 302", -29.8, 65.6, 182), (0, None, 45.4, -45.2, 4), (1, "DOS HERMANOS", 43.1, -45.0, 0), (0, None, -43.0, 45.2, 181), (3, None, -40.9, 45.6, 178)]
PITS = [(-4.0, 78.75), (-1.5, 78.75)]                 # their middles, on the half metres of the painting
SHOPS = (12, 19, 27)                                  # places in the row of florists of the three one can enter
FLOWERS = lambda n: (-81.45, -63.5 + pieces.UNIT * n)

# Rows of mausoleums: which way they run, where, which way they look, and their places.
SLOTS_Z = [-56.5, -52.5, -48.5, -44.5, -40.5, -36.5, -19.5, -15.5, -11.5, -7.5, 7.5, 11.5, 15.5, 19.5, 23.5, 35.5, 39.5, 43.5, 47.5, 51.5, 55.5]
SLOTS_X = [-48, -44, -40, -36, -32, 2, 6, 10, 14, 18, 28, 32, 36, 40, 44, 48]
ROWS = [("z", -54.0, 90), ("z", -58.0, -90), ("z", -67.2, 90), ("z", 54.0, -90), ("z", 58.0, 90), ("x", 64.6, 180), ("x", 68.6, 0), ("x", 77.6, 180)]
EMPTY = {(5, 4), (6, 4), (7, 0), (7, 1), (0, 5), (1, 13), (2, 3), (2, 18), (3, 4), (4, 11), (6, 5), (7, 9), (7, 2)}      # places where nobody ever built


def house(row, i):
    """Where a mausoleum stands, and its turn."""
    way, at_, turn = ROWS[row]
    return (at_, SLOTS_Z[i], turn) if way == "z" else (SLOTS_X[i], at_, turn)


def round_oval(x, z):
    """How far a spot lies outside the edge of the oval, about; inside it is negative."""
    a, b = pieces.RING
    k = math.hypot(x / a, z / b)
    return (k - 1) * math.hypot(x, z) / max(k, 1e-6) if k > 1e-6 else -min(a, b)


def on_oval(k, inward=0.0):
    """x, z of a spot of the oval; bays count clockwise from the gate, seen from above."""
    p = pieces.joint(k, inward)
    return p.x, -p.y


# R road, C road of concrete, W slabs, B bricks, D dark pavers, A worn asphalt between graves,
# U dusty slabs of Carrera 19, G grass, E earth, X out of sight.
PAINT = [
    ("G", -200, -152, 140, 116),
    ("C", -200, -93, 140, -81), ("C", -200, -122, 140, -106), ("W", -200, -128, 140, -122), ("X", -200, -152, 140, -138),
    ("W", -200, -81, 140, NORTH), ("B", -76, -79.0, 140, -77.5), ("B", -76, -76.5, 140, -74.5), ("B", -76, -72.0, -21, NORTH), ("B", 21, -72.0, 140, NORTH), ("B", -200, -72.4, -112, -70.8),
    ("W", -200, NORTH, -112, -52), ("B", -200, -77.0, -112, -75.0),
    ("V", -112, -81, -99, 116), ("U", -90, -81, WEST, 116), ("B", -89.5, -72, -88.0, 90), ("R", -99, -84, -90, 116),
    ("G", WEST, NORTH, EAST, SOUTH), ("S", -69.2, -60, -51, 60), ("S", 51, -60, 60, 60),
    ("A", -73.7, NORTH, -69.2, SOUTH), ("A", -65.2, -58, -60, 60), ("A", -56, -27.5, -69.2, -22.5), ("A", -73.7, -27.5, -52, -22.5), ("A", -73.7, 27, -52, 32), ("A", 52, -27.5, 65.2, -22.5), ("A", 52, 27, 65.2, 32), ("A", 60, -60, 65.2, 62),
    ("A", -73.7, 70.6, 65.2, 75.6), ("A", -73.7, 58, -60, 62), ("B", -27.8, 60, -23.8, SOUTH), ("A", 21, 60, 25.5, 72), ("A", -52, 60, 52, 62.6),
    ("D", -73.7, -3.5, -46, 3.5), ("D", 46, -3.5, 65.2, 3.5),
    ("W", -200, 86, 140, 91), ("R", -200, 91, 140, 100), ("R", -99, 86, -90, 116),
]
HEIGHT = dict(R=0.0, C=0.0, W=KERB, B=KERB, D=KERB, A=KERB, U=KERB, V=KERB, S=KERB, G=KERB, E=KERB, X=KERB)
SHADES = {
    "R": (("road",), (1,)), "C": (("concrete",), (1,)), "W": (("slab_a",), (1,)), "B": (("brick_lt",), (1,)), "D": (("paver",), (1,)), "A": (("concrete_dk",), (1,)),
    "U": (("slab_c",), (1,)), "V": (("kerb",), (1,)), "S": (("stone",), (1,)), "G": (("grass",), (1,)), "E": (("earth",), (1,)),
}
NAMES = dict(R="road", C="road_c", W="pavement", B="pavement_brick", D="pavement_path", A="pavement_lane", U="pavement_dust", V="pavement_marble", S="pavement_apron", G="pavement_grass", E="pavement_earth")


def painting(trees=()):
    grid = paint_grid(PAINT, *P0, *P1)
    x, z = np.meshgrid(P0[0] + (np.arange(grid.shape[1]) + .5) * HALF, P0[1] + (np.arange(grid.shape[0]) + .5) * HALF)
    k = np.hypot(x / pieces.RING[0], z / pieces.RING[1])
    out = (k - 1) * np.hypot(x, z) / np.maximum(k, 1e-6)
    within = (z > NORTH) & (z < SOUTH) & (x > WEST) & (x < EAST)
    grid[(out < PATH) & within] = "B"
    grid[out < -.5] = "D"                            # under the gallery, and a walk along its inner side
    grid[out < -pieces.DEEP - 2.6] = "G"
    grid[(np.abs(x) < 8.2) & (z > -47) & (z < 36) & (out < -pieces.DEEP)] = "S"
    grid[(np.abs(z) < 7.2) & (out < -pieces.DEEP - 2)] = "S"
    grid[(np.abs(x) < np.where(z < -45.5, 6.1, AISLE - .1)) & (z > -62) & (z < 40) & (out < 1)] = "D"
    grid[(np.abs(z) < 3.5) & (out < 1)] = "D"
    grid[(np.hypot(x, z) < 9.5)] = "D"
    grid[(np.abs(x) < 13) & (z > 35.6) & (z < 50) & (out < -1)] = "D"
    grid[(np.abs(x) < 21 + (FENCE - z).clip(-7, 0)) & (z > -74.0) & (z < -57)] = "D"      # the forecourt
    grid[(np.abs(x) < 6.4) & (z > 58) & (z < 70.6)] = "D"
    for x, z in PITS:                                # no ground over an open grave
        i, j = round((x - pieces.PIT[0] / 2 - P0[0]) / HALF), round((z - pieces.PIT[1] / 2 - P0[1]) / HALF)
        grid[j:j + round(pieces.PIT[1] / HALF), i:i + round(pieces.PIT[0] / HALF)] = "X"
    # Grass wears off along the ways and under the trees.
    rng, soft = np.random.default_rng(4), grid == "G"
    near = np.zeros_like(soft)
    hard = np.isin(grid, ["A", "D", "B", "S"])
    for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        near |= np.roll(hard, shift, axis)
    grid[soft & near & within & (rng.random(grid.shape) < .55)] = "E"
    rng = random.Random(4)
    for tx, tz, r in trees:
        for j in range(int((tz - r - P0[1]) / HALF), int((tz + r - P0[1]) / HALF) + 1):
            for i in range(int((tx - r - P0[0]) / HALF), int((tx + r - P0[0]) / HALF) + 1):
                if grid[j, i] == "G" and math.hypot(P0[0] + (i + .5) * HALF - tx, P0[1] + (j + .5) * HALF - tz) < r * rng.uniform(.6, 1.0):
                    grid[j, i] = "E"
    return grid


def kind_at(grid):
    return lambda x, z: grid[min(max(int((z - P0[1]) / HALF), 0), grid.shape[0] - 1), min(max(int((x - P0[0]) / HALF), 0), grid.shape[1] - 1)]


def cull():
    """Takes away the faces that look away from every spot where an eye can be: backs of far
    houses, high roofs, the outer side of the walls. A shared mesh keeps what any copy shows."""
    import bmesh
    corners = np.array([(x, y, z) for x in (X0, 71.2) for y in (-83.4, 92.7) for z in (0, 9)])
    users = {}
    for obj in scene().objects:
        if obj.type == "MESH" and not obj.name.startswith("far_") and obj.name != "earth":
            users.setdefault(obj.data, []).append(obj)
    gone = 0
    for mesh, objects in users.items():
        n = len(mesh.polygons)
        middle, normal = np.empty(n * 3), np.empty(n * 3)
        mesh.polygons.foreach_get("center", middle)
        mesh.polygons.foreach_get("normal", normal)
        middle, normal, seen = middle.reshape(-1, 3), normal.reshape(-1, 3), np.zeros(n, bool)
        for obj in objects:
            m = np.array(obj.matrix_world)
            p, d = middle @ m[:3, :3].T + m[:3, 3], normal @ np.linalg.inv(m[:3, :3])
            seen |= ((corners[None] - p[:, None]) * d[:, None]).sum(2).max(1) > 1e-4
        if not seen.all():
            gone += (~seen).sum() * len(objects)
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if not seen[f.index]], context="FACES")
            bm.to_mesh(mesh)
            bm.free()
    print("LOOK AWAY", gone, "faces", flush=True)


def far_kerbs():
    """Kerbs that nobody comes near are plain strips, not stone by stone."""
    far = lambda x, y: -y < -100 or -y > 97 or x < -114 or x > 90
    for obj in [o for o in scene().objects if o.name.startswith("pavement_kerb")]:
        if all(far(p.x, p.y) for p in (obj.matrix_world @ v.co for v in obj.data.vertices)):
            bpy.data.objects.remove(obj)
    part = kit.Part()
    for x0, x1, z in ((-200, 140, -106), (-200, 140, -122), (-200, -114, -93), (-200, -114, -81), (90, 140, -93), (90, 140, -81), (-114, 90, 100), (-200, -114, 91), (90, 140, 91)):
        part.box((x1 - x0, .24, KERB + .06), ((x0 + x1) / 2, -z, KERB / 2 - .02), "kerb_dk")
    part.finish("block_kerbs")


def ground_detail(grid):
    """Joints of the paving, bands, lines, patches, cracks, manholes: all of it drawn on the
    plain ground, so that no spot of it is one flat colour and none is a random patch."""
    kind, rng = kind_at(grid), random.Random(12)
    only = lambda *kinds: (lambda x, z: kind(x, z) in kinds)
    sheets = {}

    def sheet(x, z):
        return sheets.setdefault((int((x - P0[0]) // 34), int((z - P0[1]) // 34)), kit.Part())
    ready = {}

    def paved(x0, z0, x1, z1, row, long, color, kinds, seed=0, **more):
        """Joints of a stretch. One that is paved like another stretch gets the same mesh."""
        i, j = round((x0 - P0[0]) / HALF), round((z0 - P0[1]) / HALF)
        some = np.isin(grid[j:j + round((z1 - z0) / HALF), i:i + round((x1 - x0) / HALF)], list(kinds))
        if not some.any():
            return
        key = (some.shape, some.tobytes(), row, long, color, seed % 2, more.get("along"))
        name = f"marks_joints_{len(ready)}_{sum(o.name.startswith('marks_joints') for o in scene().objects)}"
        if key in ready:
            again(ready[key], name, x0, z0)
        else:
            part = kit.Part()
            pieces.joints(part, 0, 0, x1 - x0, z1 - z0, row, long, color, keep=lambda x, z: kind(x + x0, z + z0) in kinds, seed=seed, **more)
            if part.bm.faces:
                ready[key] = stand(part, name, x0, z0)
    # Slabs of the pavements, each stretch in the direction in which it runs.
    for x0 in range(-112, 73, 23):
        paved(x0, -81, x0 + 23, -70, .5, 1.0, "slab_b", kinds="W", seed=x0 + 200, odd=("slab_b", "slab_c"))
        paved(x0, -79, x0 + 23, -70, .25, 1.0, "brick_joint", kinds="B", seed=x0 + 300, odd=("brick_joint",), line=.018)
    for x0 in range(-200, -112, 22):                 # the pavement before the columbariums, seen from afar
        paved(x0, -81, x0 + 22, -56, 1.0, 2.0, "slab_b", kinds="W", seed=x0 + 500, odd=("slab_b", "slab_c"), line=.04)
        paved(x0, -78, x0 + 22, -70, .5, 2.0, "brick_joint", kinds="B", seed=x0 + 600, line=.03)
    for x0, x1 in ((-69.2, -51), (51, 60)):          # rough concrete round the mausoleums
        for z0 in range(-60, 60, 24):
            paved(x0, z0, x1, z0 + 24, 1.5, 1.5, "stone_dk", kinds="S", seed=z0 + 700, odd=("slab_a", "stone_dk"), line=.03, bond=False)
    paved(-10, -47, 10, 36, 1.2, 1.2, "stone_dk", kinds="S", seed=71, odd=("slab_a",), line=.03)
    for z in np.arange(61.5, 82, 2.7):               # the brick way to the oval: pale bands and white kerbs
        part = sheet(-25.8, z)
        part.face([(-27.7, -z - .14, KERB + .006), (-23.9, -z - .14, KERB + .006), (-23.9, -z + .14, KERB + .006), (-27.7, -z + .14, KERB + .006)], "slab_c")
        for x in (-27.9, -23.7):
            if not 70.4 < z < 75.4:
                part.box((.24, 2.6, .12), (x, -z - 1.3, KERB + .06), "stone_lt", .02)
    paved(-27.8, 62.0, -23.8, 82, .25, 1.0, "brick_joint", kinds="B", seed=72, line=.018, odd=("brick_joint", "brick_lt"))
    for x in range(-108, 72, 8):                     # pale bands across the brick of the avenue's pavement
        for z0, z1 in ((-79.0, -77.5), (-76.5, -74.5)):
            if kind(x, (z0 + z1) / 2) == "B":
                sheet(x, z0).face([(x - .2, -z1, KERB + .007), (x + .2, -z1, KERB + .007), (x + .2, -z0, KERB + .007), (x - .2, -z0, KERB + .007)], "slab_c")
    for z0 in range(-81, 82, 27):
        for x0, x1 in ((-90, WEST), (-104, -99)):
            paved(x0, z0, x1, z0 + 27, 1.0, 1.5, "slab_b", along="z", kinds="UV", seed=z0 + 400, odd=("slab_a", "wall_white_dk"))
        paved(-89.5, z0, -88, z0 + 27, .25, 1.0, "brick_joint", along="z", kinds="B", seed=z0, line=.018, odd=("brick_joint",))
    for x0, z0, x1, z1 in ((-6, -57, 6, -45), *((-4.5, -45 + 9 * k, 4.5, -36 + 9 * k) for k in range(9)), (-9.5, -9.5, -4.5, 9.5), (4.5, -9.5, 9.5, 9.5)):
        paved(x0, z0, x1, z1, .30, .60, "paver_dk", kinds="D", seed=int(z0), odd=("paver_dk", "stone_dk"), line=.022)
    for x0, z0, x1, z1 in ((-21, -74, 21, -57), (-13, 36, 13, 50)):
        paved(x0, z0, x1, z1, .42, .84, "paver_dk", kinds="D", seed=int(z0), odd=("paver_dk", "stone_dk"), line=.024)
    for x0, x1 in ((-73.5, -61.5), (-61.5, -49.5), (-37.5, -23.5), (-23.5, -9.5), (9.5, 23.5), (23.5, 37.5), (49.5, 65)):
        paved(x0, -3.5, x1, 3.5, .42, .84, "paver_dk", kinds="D", seed=int(x0), odd=("paver_dk",), line=.026)
    for x in (-AISLE, AISLE):                        # pale kerbs along the avenue, and across it
        for z in range(-46, 36, 2):
            if abs(z + 1) > 4.5:
                part = sheet(x, z)
                part.box((.26, 1.96, .10), (x, -z - 1, KERB + .05), "stone_lt" if z % 6 else "lichen", .02)
    for z in (-41, -34, -14, 14, 24):
        for x in (-4.4, -2.2, 0, 2.2):
            sheet(x, z).face([(x + .02, -z - .09, KERB + .006), (x + 2.18, -z - .09, KERB + .006), (x + 2.18, -z + .09, KERB + .006), (x + .02, -z + .09, KERB + .006)], "stone_lt")
    # The brick path round the oval: pale bands, rows that follow the curve, a white kerb.
    def curve(k, a, b, p, q, color, up):
        x, z = on_oval(k, -p)
        part = sheet(x, z)
        part.face([pieces.joint(k + a, -q, KERB + up), pieces.joint(k + b, -q, KERB + up), pieces.joint(k + b, -p, KERB + up), pieces.joint(k + a, -p, KERB + up)][::-1], color)
    for k in range(pieces.BAYS):
        far = (k + 40) % 80 - 40
        if abs(far) < 3:
            continue
        curve(k, -.045, .045, .02, PATH - .1, "slab_c", .006)
        for r in range(1, 9):
            for m in range(2):
                curve(k, .05 + .45 * m, .05 + .45 * (m + 1), PATH * r / 9 - .012, PATH * r / 9 + .012, "brick_joint", .004)
        if far not in (39, -39, -40, 20, -20, 37, -37):
            x, z = on_oval(k, -PATH)
            a, b = pieces.joint(k - .48, -PATH), pieces.joint(k + .48, -PATH)
            wall = ayuelos.Wall(sheet(x, z), tuple(b[:2]), tuple(a[:2]))
            wall.slab(0, wall.long, KERB - .02, KERB + .12, "stone_lt" if k % 3 else "wall_white_dk", .12, -.10, .02)
    # Worn asphalt between the graves, and the two roads.
    n = 0
    for x0, z0, x1, z1 in [(a, b, c, d) for k, a, b, c, d in PAINT if k == "A"]:
        x0, x1 = min(x0, x1), max(x0, x1)
        for _ in range(max(1, round((x1 - x0) * (z1 - z0) / 26))):
            x, z, n = rng.uniform(x0 + 1, x1 - 1), rng.uniform(z0 + 1, z1 - 1), n + 1
            if kind(x, z) == "A" and kind(x + 1.2, z) == "A" and kind(x - 1.2, z) == "A":
                (pieces.crack if n % 3 else pieces.patch)(sheet(x, z), x, z, n, *((rng.uniform(1.5, 4), .035, "joint", KERB + .008) if n % 3 else (rng.uniform(1.2, 2.4), rng.uniform(.8, 1.6), rng.choice(("concrete", "asphalt", "stone_dk")), KERB + .005)))
    for x0, z0, x1, z1, colors, each in ((-112, -92.5, 72, -81.5, ("concrete_dk", "stone_dk", "slab_b"), 34), (-98.5, -80, -90.5, 84, ("joint", "concrete_dk", "stone_dk"), 22)):
        for _ in range(round((x1 - x0) * (z1 - z0) / each)):
            x, z, n = rng.uniform(x0 + 1.5, x1 - 1.5), rng.uniform(z0 + 1, z1 - 1), n + 1
            if n % 4 == 0:
                pieces.patch(sheet(x, z), x, z, n, rng.uniform(1.4, 4.5), rng.uniform(.9, 2.2), rng.choice(colors), .005)
            else:
                pieces.crack(sheet(x, z), x, z, n, rng.uniform(1.5, 5.5), rng.choice((.03, .04, .07)), "joint" if n % 5 else "ink", .009)
    for x, z in ((-93.2, -30), (-96, 12), (-92.8, 48), (-40, -83.5), (24, -86), (-3.4, -78.4), (58, -89), (2.6, -43), (-2, 29)):
        pieces.manhole(sheet(x, z), x, z, (KERB if kind(x, z) not in "RC" else 0) + .01)
    line = lambda x0, z0, x1, z1, color: sheet((x0 + x1) / 2, (z0 + z1) / 2).face([(x0, -z1, .012), (x1, -z1, .012), (x1, -z0, .012), (x0, -z0, .012)], color)
    for x in range(-112, 72, 4):                     # slabs of concrete with tarred joints
        line(x - .02, -93, x + .02, -81, "joint")
        for z in (-89, -85):
            line(x, z - .02, x + 4, z + .02, "joint")
    for x in range(-112, 70, 8):                     # lines that the traffic has eaten
        for z in (-89.2, -85.2):
            for k in range(3):
                if rng.random() < .72:
                    line(x + 1.2 * k, z - .06, x + 1.2 * k + rng.uniform(.7, 1.15), z + .06, "plate" if rng.random() < .7 else "stone_lt")
    for z in range(-78, 82, 6):
        for k in range(2):
            if rng.random() < .75:
                line(-94.56, z + 1.3 * k, -94.44, z + 1.3 * k + rng.uniform(.6, 1.25), "yellow_lt" if rng.random() < .7 else "stone_lt")
    for k in range(7):                               # a crossing for people, at the corner
        line(-98.2 + 1.1 * k, -80.6, -97.65 + 1.1 * k, -77.6, "plate" if k % 3 else "stone_lt")
    for z in np.arange(-70, 80, 1.3):                # white dust and chips before the marble workers
        x = rng.uniform(-103.4, -99.6)
        pieces.patch(sheet(x, z), x, z, int(z * 7) + 900, rng.uniform(.2, .9), rng.uniform(.2, .7), "bone" if rng.random() < .6 else "paper", KERB + .006)
    for (i, j), part in sheets.items():
        if part.bm.faces:
            centred(part.finish(f"marks_ground_{i}_{j}"))


# -- what stands there -----------------------------------------------------------------------
def buildings():
    stand(pieces.gate(), "gate", *GATE, 180, KERB)
    stand(pieces.gate_glass(), "panes_gate", *GATE, 180, KERB)
    stand(pieces.lodge(), "porteria", *LODGE, 180, KERB)
    frame = at(*GATE, 180, KERB)
    for side, name in ((1, "l"), (-1, "r")):
        hang(pieces.gate_leaf(side), f"door_reja_{name}", frame, -side * (pieces.ARCH - .01), pieces.FRONT + .75, swing=side * 94)
    # The railing of the forecourt, open in the middle, and the wall with its crosses.
    rail = None
    for n, (x, long) in enumerate(((-1.7, 11.3), (13.0, 11.3))):
        rail = centred(stand(pieces.railing(long), f"solid_rails_{n}", x, FENCE, 180, KERB))
    stand(pieces.railing(1.7), "solid_rails_leaf", 1.7, FENCE, -68, KERB)
    post = stand(pieces.pillar(3.3, 1.0, .2), "solid_pillar_0", 13.7, FENCE, 0, KERB)
    again(post, "solid_pillar_1", -13.7, FENCE, 0, KERB)
    slant = math.atan2(NORTH - FENCE, 6.4)           # from the pillars to the line of the wall
    way = lambda s, far: (s * (14.1 + far * math.cos(slant)), FENCE + far * math.sin(slant))
    for s, color, dark in ((1, "arepa", "cover"), (-1, "wall_white", "wall_white_dk")):
        turn = 180 - s * math.degrees(slant)
        low, cross = way(s, 3.0 if s > 0 else 0), way(s, 9.0 if s > 0 else 3.0)
        centred(stand(pieces.plain_wall(3.0, 2.2, color, dark, "wall_white_dk"), f"solid_wall_low_{s}", *low, turn, KERB))
        centred(stand(pieces.cross_wall(1, color=color), f"solid_crosses_{s}", *cross, turn, KERB))
    crosses, out = None, way(1, 9.0)[0]
    for n, x in enumerate((-out, -out - 18, -out - 36, out + 18, out + 36)):
        if crosses is None:
            crosses = centred(stand(pieces.cross_wall(3), "solid_crosses_a0", x, NORTH, 180, KERB))
        else:
            again(crosses, f"solid_crosses_a{n}", x - 9, NORTH, 0, KERB)
    centred(stand(pieces.cross_wall(2), "solid_crosses_6", out + 48, NORTH, 180, KERB))
    lengths, n = [stand(pieces.plain_wall(10, seed=k + 1), f"solid_wall_{k}", 0, 0) for k in range(2)], 0
    for x, z, turn, long in ((-out - 54, NORTH, 180, 79.2 - out - 54), (EAST + .2, NORTH, 180, 71.2 - out - 48), (WEST + .2, NORTH, -90, 8.6), (WEST + .2, 61.6, -90, 20.4), (WEST, SOUTH, 0, 150), (EAST, SOUTH, 90, 20.4), (EAST, -61.6, 90, 8.6)):
        count = max(1, round(long / 10))
        for k in range(count):
            obj = lengths[n % 2] if n < 2 else again(lengths[n % 2], f"solid_wall_{n}", 0, 0)
            obj.matrix_world = at(x, z, turn, KERB) @ Matrix.Translation((long * k / count, 0, 0)) @ Matrix.Diagonal((long / count / 10, 1, 1, 1))
            n += 1
    # The oval, in stretches of four bays; most of them serve twice, turned half round.
    for n in range(20):
        other = pieces.twin(n)
        if other is not None and other < n:
            obj = bpy.data.objects[f"gallery_{other}"]
            again(obj, f"gallery_{n}", 0, 0).matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ obj.matrix_world
        else:
            centred(stand(pieces.gallery(n), f"gallery_{n}", 0, 0, 0, KERB))
    steps = None
    for n, k in enumerate((6, 13, 27, 33, 47, 53, 67, 74)):
        x, z = on_oval(k)
        a, b = pieces.joint(k - .1), pieces.joint(k + .1)
        turn = math.degrees(math.atan2(b.y - a.y, b.x - a.x)) + 180
        steps = steps or stand(pieces.little_stairs(), "steps_0", x, z, turn, KERB)
        if n:
            again(steps, f"steps_{n}", x, z, turn, KERB)
    # The long galleries along two of the walls.
    halls = [stand(pieces.long_gallery(5, k + 1), f"gallery_long_{k}", -76.3, -51.25 + 20.5 * k, 90, KERB) for k in range(2)]
    for k in range(2, 6):
        again(halls[k % 2], f"gallery_long_{k}", -76.3, -51.25 + 20.5 * k, 90, KERB)
    for k in range(6):
        again(halls[(k + 1) % 2], f"gallery_long_{k + 6}", 68.3, -51.25 + 20.5 * k, -90, KERB)
    # The chapel.
    stand(pieces.chapel(), "chapel", *CHAPEL, 180, KERB)
    stand(pieces.panes(), "panes_chapel", *CHAPEL, 180, KERB)
    frame = at(*CHAPEL, 180, KERB + pieces.FLOOR)
    for side, name in ((1, "l"), (-1, "r")):
        hang(pieces.chapel_leaf(side), f"door_capilla_{name}", frame, -side * 1.1, -pieces.CD / 2 + pieces.NOOK + .16, swing=side * 97)
    first = None
    for n, (x, y) in enumerate((s * 2.62, -5.2 + 1.9 * k) for k in range(6) for s in (-1, 1)):
        spot = frame @ pose(x, y, 180 if n != 5 else 171)
        if first is None:
            first = pieces.pew().finish("solid_pew_0")
            first.matrix_world = spot
        else:
            again(first, f"solid_pew_{n}", 0, 0).matrix_world = spot
    for part, name, x, y in ((pieces.chapel_altar(), "solid_altar", 0, 8.6), (pieces.chapel_step(), "altar_step", 0, 8.6), (pieces.altar(5), "solid_candle_table", -3.4, -8.0)):
        part.finish(name).matrix_world = frame @ pose(x, y, 0 if y > 0 else 180)
    # Mausoleums: eight rows. Each model comes back in other rows.
    names, models = iter(pieces.FAMILIES * 2), {}
    for r, (way, _, _) in enumerate(ROWS):
        for i in range(len(SLOTS_Z if way == "z" else SLOTS_X)):
            x, z, turn = house(r, i)
            if (r, i) in EMPTY or round_oval(x, z) < PATH + 2.6 or (way == "z" and r < 3 and i in (5, 6)):
                continue
            if (r, i) in OPEN:
                stand(pieces.mausoleum(OPEN[r, i], r * 5 + i, next(names), True), f"mausoleum_{r}_{i}", x, z, turn, KERB)
                frame, n = at(x, z, turn, KERB), list(OPEN).index((r, i))
                for side, name in ((1, "l"), (-1, "r")):
                    hang(pieces.door_leaf(.64, 2.16, "iron", "iron_lt", side, bars=True), f"door_mausoleo_{n}_{name}", frame, -side * .65, -pieces.MD / 2 + .12, .03, swing=side * 98)
                pieces.altar(r + i).finish(f"solid_altar_{n}").matrix_world = frame @ pose(0, pieces.MD / 2 - .60)
                continue
            key = (r * 5 + i * 3 + i // 4) % 16
            if key not in models:
                models[key] = stand(pieces.mausoleum(key % 4, key, next(names)), f"mausoleum_{r}_{i}", x, z, turn, KERB)
            else:
                again(models[key], f"mausoleum_{r}_{i}", x, z, turn, KERB)
    for n, (key, x, z) in enumerate(((2, -54, -29.6), (5, -58, -29.6), (10, -67.2, -29.6), (9, -54, -20.4), (0, -58, -20.4), (6, -67.2, -20.4))):       # the short lane of photo 13, shut in on both sides
        again(models[key], f"mausoleum_lane_{n}", x, z, 0 if z < -25 else 180, KERB)
    big = stand(pieces.columned_vault(1), "mausoleum_columns_0", -32.4, 69.5, 90, KERB)
    again(big, "mausoleum_columns_1", 47.0, -56.0, 0, KERB)
    stand(pieces.hut(), "caseta", *HUT, 0, KERB)
    stand(pieces.hut_things(), "solid_caseta_things", *HUT, 0, KERB)
    hang(pieces.door_leaf(.98, 2.08, "wood_lt", "wood"), "door_caseta", at(*HUT, 0, KERB), -pieces.HUT[0] / 2 + 1.01, -pieces.HUT[1] / 2 + .12, .02)
    stand(pieces.office_things(), "solid_porteria_things", *LODGE, 180, KERB)
    hang(pieces.door_leaf(.93, 2.2, "bus_grey", "steel_dk", glass=True), "door_porteria", at(*GATE, 180, KERB), pieces.PORCH - 1.72, -1.05, .02, turn=90, swing=95)
    avenue()
    carrera()
    beyond()


def avenue():
    """Both sides of the avenue inside the oval: what stands there, close together."""
    block, tall_block, low = pieces.niche_block(1), pieces.niche_block(2, 5.2, 2.6, 4), pieces.niche_block(3, 4.4, 2.4, 2, False)
    makers = {"b": lambda: block, "t": lambda: tall_block, "l": lambda: low, "2": lambda: pieces.twin_vault(1), "p": lambda: pieces.plot(1, 3.3, 3.0), "q": lambda: pieces.plot(2, 3.3, 3.0), "o": lambda: pieces.plot(3, 3.3, 3.0), "c": lambda: pieces.columned_vault(3),
              **{key: lambda k=k: pieces.monument(k, k + 1) for k, key in enumerate("wxyz")}}
    wide = dict(b=4.7, t=5.3, l=4.6, p=3.35, q=3.35, o=3.35, c=6.0, m=4.0, w=1.85, x=1.85, y=1.85, z=1.85, **{"2": 6.9})
    deep = dict(b=2.4, t=2.7, l=2.5, p=3.0, q=3.0, o=3.0, c=5.4, m=4.0, w=2.6, x=2.6, y=2.6, z=2.6, **{"2": 4.7})
    ready, n = {}, 0
    models = [o for o in scene().objects if o.name.startswith("mausoleum_") and o.name[10].isdigit()]

    def put(key, x, z, turn):
        nonlocal n
        name = f"mausoleum_a{n}" if key in "2cm" else f"solid_avenue_{n}"
        if key == "m":
            again(models[(n * 7 + 3) % len(models)], name, x, z, turn, KERB)
        elif key in ready:
            again(ready[key], name, x, z, turn, KERB)
        else:
            ready[key] = stand(makers[key](), name, x, z, turn, KERB)
        n += 1

    for side, first, second in ((1, "lqxbywp2zomxl", "mxowtypzbwq"), (-1, "bpwoyxqtzmxbw", "cxpzmyowlqx")):
        for start, limit, order in ((-45.2, -4.2, first), (5.2, 34.6, second)):
            z = start
            for key in order:
                if z + wide[key] > limit:
                    continue
                put(key, side * (AISLE + .3 + deep[key] / 2), z + wide[key] / 2, -90 * side)
                z += wide[key] + .12
    # Along the way across, and behind the first line: more of the same, looking at the paths.
    spots = [(x, s * 5.2, 180 if s > 0 else 0, "lbqtpomwxyz"[(i * 3 + (s > 0) * 5) % 11]) for s in (-1, 1) for i, x in enumerate((-34.0, -29.4, -25.0, -20.4, -15.8, 15.8, 20.4, 25.0, 29.4, 34.0))]
    spots += [(x + 2.9 * (1 if x > 0 else -1) * 0, z, turn, key) for x, z, turn, key in ((-32.2, 62.9, 90, "2"),)]
    line = "lxbqwpytoz"
    for side in (-1, 1):
        for z0, limit in ((-42.6, -8.6), (11.6, 33.4)):
            z, i = z0, 3 * (side > 0)
            while z < limit:
                key = line[i % 10]
                spots.append((side * 11.5, z + wide[key] / 2, 90 * side, key))
                z, i = z + wide[key] + (.3 if i % 3 else 1.6), i + 1
    for x, z, turn, key in spots:
        if not -pieces.DEEP - 4.4 < round_oval(x, z) < 4:
            put(key, x, z, turn)
    stand(pieces.stele(), "solid_stele", -1.4, -22, 180, KERB)


def carrera():
    """Carrera 19: florists against the wall, marble workers across, posts and cables."""
    kinds, count = [0, 1, 0, 2, 3, 1, 0, 1, 2, 0], 32
    models = [stand(pieces.florist(kind, n + 1, [("FLORISTERIA", "wall_ochre_dk"), ("AMAPOLA", "bus_red")] if n == 2 else None), f"solid_florist_{n}", -81.45, -63.5 + pieces.UNIT * n, -90, KERB) for n, kind in enumerate(kinds)]
    models[2].matrix_world, models[6].matrix_world = at(-81.45, -63.5 + pieces.UNIT * 14, -90, KERB), at(-81.45, -63.5 + pieces.UNIT * 2, -90, KERB)       # the one with a name, opposite the workshops
    again(models[6], "solid_florist_6b", -81.45, -63.5 + pieces.UNIT * 6, -90, KERB)
    for n in range(len(kinds), count):
        if n == 14 or n in SHOPS:
            continue
        again(models[(n * 3 + n // 10) % 10 if (n * 3 + n // 10) % 10 != 2 else 6], f"solid_florist_{n}", -81.45, -63.5 + pieces.UNIT * n, -90, KERB)
    for k, n in enumerate(SHOPS):
        if k:
            again(bpy.data.objects["florist_shop_0"], f"florist_shop_{k}", *FLOWERS(n), -90, KERB)
        else:
            stand(pieces.flower_shop(1), "florist_shop_0", *FLOWERS(n), -90, KERB)
        if k < 2:
            stand(pieces.flower_shop_things(k + 3), f"solid_florist_things_{k}", *FLOWERS(n), -90, KERB)
        else:
            again(bpy.data.objects["solid_florist_things_0"], "solid_florist_things_2", *FLOWERS(n), -90, KERB)
    sheds = [pieces.stone_shop(kind, n + 1) for n, kind in enumerate((1, 0, 1, 2, 0, 1))]
    ready, n = {}, 0
    for k in range(34):
        z = -64.5 + pieces.UNIT * k
        if any(abs(z - spot[1]) < spot[2] / 2 + pieces.UNIT / 2 - .2 for spot in WORKSHOPS):
            continue
        m = n % 6
        if m in ready:
            again(ready[m], f"solid_shed_{n}", -107.2, z, 90, KERB)
        else:
            ready[m] = stand(sheds[m], f"solid_shed_{n}", -107.2, z, 90, KERB)
        n += 1
    for n, (x, z, w, d, words, colors, seed) in enumerate(WORKSHOPS):
        stand(pieces.workshop(w, d, words, *colors, seed), f"workshop_{n}", x, z, 90, KERB)
        stand(pieces.workshop_things(w, d, seed), f"solid_workshop_things_{n}", x, z, 90, KERB)
        awning = kit.Part()                          # low sheets over the pavement, as before the sheds
        pieces.corrugated(awning, -w / 2 - .1, w / 2 + .1, -d / 2 - 2.0, 2.55, -d / 2 - .1, 3.02, ("steel_dk", "stone", "steel"), seed, .5)
        for u in (-w / 2 + .1, w * .5 - 3.0 + .2, w / 2 - .1):
            pieces.bar(awning, (u, -d / 2 - 1.95, 0), (u, -d / 2 - 1.95, 2.55), .035, "wood_dk")
        awning.finish(f"solid_awning_{n}").matrix_world = at(x, z, 90, KERB)
        hang(pieces.door_leaf(.98, 2.12, "wood_lt", "wood"), f"door_marmol_{n}", at(x, z, 90, KERB), -w / 2 + 1.11, -d / 2 + .13, .02)
    tables = [stand(pieces.trestle(k + 1), f"solid_trestle_{k}", -101.9, -52 + 9 * k, 90 + 8 * k, KERB) for k in range(3)]
    for n, (x, z, turn) in enumerate(((-101.6, -36, 84), (-102.0, -9, 97), (-101.4, 2, 80), (-101.8, 29, 92), (-101.6, 38.5, 101), (-102, 50, 88), (-101.5, 61, 95), (-86.4, -24, 4), (-86.2, 20, -7), (-86.6, 52, 9), (-86.3, -5.6, 86), (-86.5, -3.2, 97), (-101.9, 13.2, 84), (-101.7, 16.4, 95), (-102.1, 20.2, 88)), 3):
        again(tables[n % 3], f"solid_trestle_{n}", x, z, turn, KERB)
    posts = [stand(pieces.post(k + 1), f"solid_pole_{k}", -87.6 if k == 0 else -100.2, -62, 0 if k else 90, KERB) for k in range(2)]
    for k in range(1, 7):
        again(posts[0], f"solid_pole_{2 * k}", -87.6, -62 + 22 * k, 90, KERB)
        again(posts[1], f"solid_pole_{2 * k + 1}", -100.2, -62 + 22 * k, 90, KERB)
    for n, x in enumerate((-87.6, -100.2)):
        wires = None
        for k in range(6):
            z = -51 + 22 * k
            part = pieces.cables((0, 11, 8.2), (0, -11, 8.2), n + 3) if wires is None else None
            wires = stand(part, f"paper_cables_{n}_0", x, z, 0, KERB) if wires is None else wires
            if k:
                again(wires, f"paper_cables_{n}_{k}", x, z, 0, KERB)
    for k in (1, 3, 5):                              # some cross the road
        stand(pieces.cables((-6.3, 0, 8.0), (6.3, 0, 8.0), k + 9, 3, .5), f"paper_cables_over_{k}", -93.9, -62 + 22 * k, 0, KERB)


def beyond():
    """What one sees from there and never reaches."""
    # The four columbariums across Carrera 19: shut, seen from outside.
    plain = stand(pieces.columbarium(46, False), "block_columbarium_0", -146, -30, 180, KERB)
    roofed = stand(pieces.columbarium(46, True), "block_columbarium_1", -131, -30, 180, KERB)
    again(roofed, "block_columbarium_2", -161, -30, 180, KERB)
    again(plain, "block_columbarium_3", -176, -30, 180, KERB)
    fence = centred(stand(pieces.railing(12, 2.0, .30), "block_fence_0", -114, -57, 180, KERB))
    for k in range(1, 6):
        again(fence, f"block_fence_{k}", -120 - 12 * k, -57, 180, KERB)
    # The painted corner at the end of the marble workers' row.
    part = kit.Part()
    for i, (a, b) in enumerate((((-2.6, -3.2), (2.6, -3.2)), ((2.6, -3.2), (2.6, 3.2)), ((2.6, 3.2), (-2.6, 3.2)), ((-2.6, 3.2), (-2.6, -3.2)))):
        wall = ayuelos.Wall(part, a, b)
        wall.panel(0, wall.long, 0, 4.2, "wall_white")
        pieces.mural(wall, .25, wall.long - .25, .3, 3.3, (4, 2, 0, 1)[i])
        pieces.stains(wall, 0, wall.long, 4.2, i, 6, 1.0)
    part.face([(-2.6, -3.2, 4.2), (2.6, -3.2, 4.2), (2.6, 3.2, 4.2), (-2.6, 3.2, 4.2)], "zocalo_grey")
    for x in (-2.2, 0, 2.2):                         # an empty frame for posters on its roof
        part.box((.12, .12, 3.0), (x, -2.4, 5.7), "steel_dk")
    for z in (5.9, 7.1):
        part.box((5.2, .10, .12), (0, -2.45, z), "steel")
    for k in range(5):
        part.box((.98, .05, 1.1), (-2.1 + 1.05 * k, -2.5, 6.5), "paper" if k % 2 else "bus_grey")
    part.finish("solid_corner_house").matrix_world = at(-107.0, -72.4, 180, KERB)
    # Over Calle 26: a low painted wall, grass with trees, houses with murals.
    low = kit.Part()
    wall = ayuelos.Wall(low, (0, 0), (24, 0))
    low.box((24, .3, .75), (12, .15, .37), "zocalo_blue")
    for k in range(8):
        pieces.scribble(wall, 1.6 + 3 * k, .40, 2.2, k + 1, ("paper", "yellow_lt", "wall_green", "flower_pink")[k % 4], .02)
    low.box((24, .4, .1), (12, .15, .78), "stone")
    line = stand(low, "solid_median_0", -115, -93.6, 180, 0)
    line.matrix_world = at(-91, -93.6, 180)
    for k in range(1, 8):
        again(line, f"solid_median_{k}", -91 + 24 * k, -93.6, 180)
    rows = [stand(pieces.painted_houses(56, k + 1), f"block_murals_{k}", -98 + 57 * k, -132, 0, KERB) for k in range(2)]
    for k in range(2, 5):
        again(rows[k % 2], f"block_murals_{k}", -98 + 57 * k, -132, 0, KERB)
    # Houses along Calle 24, a school and trees to the south-east.
    rows = [stand(pieces.low_houses(50, k + 3), f"block_low_{k}", -62 + 52 * k, 104.5, 180) for k in range(2)]
    again(rows[0], "block_low_2", 42, 104.5, 180)
    again(rows[1], "block_low_3", -128, 40, 90)
    stand(ayuelos.block(30, 10, 3, "brick", "brick_dk", 41), "block_school", 104, 30, -90)
    stand(ayuelos.block(22, 9, 2, "wall_white", "wall_white_dk", 42), "block_school_1", 98, -8, -90)
    # Towers, at their real height; the three to the north at half the distance and size.
    stand(pieces.glass_tower(), "block_tower_glass", 212, -335, -36)
    for n, (storeys, area, x, z, color, dark, half, turn) in enumerate((
        (27, 767, -300, -42, "brick", "brick_dk", .51, 70), (21, 471, -286, -72, "stone_lt", "stone", .51, 80), (15, 210, -242, -151, "clay_a", "brick_dk", .5, 20),
        (20, 420, 158, -122, "brick", "brick_dk", 1, 12), (22, 380, 186, -104, "bus_grey", "stone", 1, -8), (14, 340, 168, -84, "clay_a", "clay_b", 1, 5), (27, 210, 384, -29, "steel_dk", "stone_dk", 1, 0), (29, 190, 388, -13, "steel_dk", "stone_dk", 1, 0),
        (12, 300, 140, -150, "wall_white", "stain", 1, 0), (34, 700, 140, -322, "brick_dk", "stone_dk", 1, 25),
    )):
        obj = stand(pieces.far_tower(area, storeys, n + 1, color, dark), f"block_tower_{n}", x, z, turn)
        obj.matrix_world = obj.matrix_world @ Matrix.Scale(half, 4)


def hills():
    """The eastern hills, from the north-north-east to the south: Monserrate with its white
    church, Guadalupe further right, each in its direction and as high as it looks from here."""
    part, near = kit.Part(), kit.Part()
    peaks = ((26, 9, 195), (5.3, 8, 168), (48, 12, 150), (72, 13, 120), (96, 14, 92), (-14, 10, 140), (-34, 11, 96))
    tall = lambda a: 34 + max(h * math.exp(-((a - at_) / w) ** 2) for at_, w, h in peaks) * (1 + .05 * math.sin(a * .9) + .04 * math.sin(a * 2.3))
    spot = lambda a, far, h: (far * math.cos(math.radians(a)), far * math.sin(math.radians(a)), h)
    rng = random.Random(3)
    for k in range(-20, 41):
        a, b = 3 * k - 1.5, 3 * k + 1.5
        ha, hb = tall(a), tall(b)
        for lo, hi, shades in ((0, .5, ("hill_b", "hill_d", "hill_b")), (.5, 1, ("hill_d", "green_wood_dk", "hill_d"))):
            p, q, r, s = spot(b, 900 - 60 * (1 - lo), hb * lo - 4), spot(a, 900 - 60 * (1 - lo), ha * lo - 4), spot(a, 900 - 60 * (1 - hi), ha * hi - 4), spot(b, 900 - 60 * (1 - hi), hb * hi - 4)
            part.face([p, q, r], rng.choice(shades))
            part.face([p, r, s], rng.choice(shades))
    c = Vector(spot(26, 899, tall(26) - 4))
    part.box((16, 16, 14), c, "plate", turn=Matrix.Rotation(math.radians(26), 3, "Z"))
    part.box((5, 5, 22), c + Vector((0, 6, 4)), "plate", turn=Matrix.Rotation(math.radians(26), 3, "Z"))
    part.finish("far_hills")
    # Dense Bogotá city rings surrounding the cemetery: inner collar close to the walls,
    # mid-distance blocks filling the flat void, and taller Centro Internacional / Calle 26 towers.
    # All stay inside `far_roofs` (unbaked, excluded from walk.bin) to keep cementerio.bin < 16 MB.
    rng = random.Random(2)
    wall_tones = ("brick", "brick_dk", "clay_a", "stone_lt", "stone", "wall_white_dk", "steel_dk")
    cap_tones = ("stone_dk", "brick_dk", "steel_dk", "clay_b")

    placed_far = []

    def add_bldg(cx, cz, w, d, h, ang, color, cap=True):
        placed_far.append((cx, cz, 0.5 * math.hypot(w, d)))
        turn = Matrix.Rotation(ang, 3, "Z")
        near.box((w, d, h), (cx, cz, h / 2 - 1.9), color, turn=turn)
        if cap and h >= 14:
            cw, cd, ch = w * 0.56, d * 0.56, rng.uniform(1.8, 3.2)
            near.box((cw, cd, ch), (cx, cz, h + ch / 2 - 1.9), rng.choice(cap_tones), turn=turn)

    def fits_far(cx, cz, w, d, gap=6.0):
        rad = 0.5 * math.hypot(w, d)
        return all(math.hypot(cx - ox, cz - oz) >= rad + or_ + gap for ox, oz, or_ in placed_far)

    def clear_of_play(cx, cz, w, d):
        pad = max(w, d) * 0.65
        return not (-138 - pad < cx < 118 + pad and -148 - pad < cz < 120 + pad)

    # 3. Prominent skyline clusters first (Centro Internacional east + apartment towers behind the gate).
    for cx, cz, w, d, h, ang, col in (
        (165, 95, 20, 16, 48, 0.12, "brick"),
        (192, 68, 22, 18, 62, -0.05, "steel_dk"),
        (175, 140, 18, 15, 44, 0.18, "stone_lt"),
        (120, 175, 22, 16, 52, 0.04, "brick_dk"),
        (78, 188, 19, 16, 46, -0.08, "clay_a"),
        (35, 196, 20, 16, 58, 0.02, "brick"),
        (-15, 192, 18, 16, 42, -0.03, "stone"),
        (-62, 185, 22, 17, 50, 0.06, "brick_dk"),
        (-168, 82, 20, 16, 40, 0.08, "clay_a"),
        (-182, -12, 18, 16, 46, -0.04, "brick"),
        (248, -110, 24, 18, 68, 0.15, "steel_dk"),
        (272, 12, 22, 19, 76, 0.08, "stone_lt"),
    ):
        add_bldg(cx, cz, w, d, h, ang, col, cap=True)

    # 1. Inner collar (135..235 m): tight neighborhood apartments visible over the cemetery walls.
    for k in range(110):
        w, d = rng.uniform(13, 24), rng.uniform(10, 18)
        for attempt in range(8):
            a = math.tau * k / 110 + rng.uniform(-.035, .035) + attempt * 0.025
            far = rng.uniform(140, 232)
            cx, cz = far * math.cos(a), far * math.sin(a)
            if clear_of_play(cx, cz, w, d) and fits_far(cx, cz, w, d, 6.0):
                deg = math.degrees(a)
                # Taller behind the gate (+Z south) and toward Centro Internacional (+X east).
                tall = rng.choice((12, 16, 20, 24, 30, 38)) if (-35 < deg < 135) else rng.choice((9, 12, 16, 22, 28))
                add_bldg(cx, cz, w, d, tall, a + rng.choice((0, math.pi / 2)), rng.choice(wall_tones))
                break

    # 2. Outer city ring (235..430 m): dense skyline bridging to the eastern hills and horizon.
    for k in range(120):
        w, d = rng.uniform(16, 30), rng.uniform(12, 22)
        for attempt in range(8):
            a = math.tau * k / 120 + rng.uniform(-.035, .035) + attempt * 0.025
            far = rng.uniform(238, 428)
            cx, cz = far * math.cos(a), far * math.sin(a)
            if fits_far(cx, cz, w, d, 6.0):
                deg = math.degrees(a)
                tall = rng.choice((14, 18, 24, 32, 42, 54)) if (-40 < deg < 125) else rng.choice((11, 15, 20, 28, 36))
                add_bldg(cx, cz, w, d, tall, a + rng.uniform(-.08, .08), rng.choice(wall_tones), cap=tall >= 24)
                break

    near.finish("far_roofs")
    earth = kit.Part()
    earth.face([(-500, -500, -1.9), (500, -500, -1.9), (500, 500, -1.9), (-500, 500, -1.9)], "asphalt")
    earth.finish("earth")


# -- graves, trees, the street ---------------------------------------------------------------------
CONIFERS = [  # x, z, kind (0 in tiers, 1 wide and dark), how tall
    (9.0, -25.4, 1, 22), (17.5, -36.5, 1, 15), (-9.0, -29.0, 1, 24), (-9.1, -20.5, 1, 20), (-20.0, -34.5, 1, 18), (-15.4, -10.5, 0, 17), (20, -12, 0, 19), (24.5, -16.5, 0, 15), (9.0, -9.4, 1, 19), (-26, 12, 1, 14), (24, 15, 1, 16), (8.9, 22.6, 1, 22), (-9.0, 28.6, 1, 21),
    (11.8, 43.0, 1, 19), (-13.4, 38.6, 1, 22), (-20, 27, 0, 16), (13.8, 34.8, 0, 21),
    (-47, -47, 1, 15), (-70.6, -64.4, 0, 16), (-42.5, -60.5, 0, 14), (45, -61.5, 1, 15), (56, -64, 0, 17), (47.0, 44.5, 1, 16), (-46, 48, 0, 18), (-70.8, 78.6, 1, 13), (12.8, 67, 0, 20), (17.2, 70.0, 0, 17), (-36.5, 80.2, 1, 12), (-50.8, 80.0, 1, 13),
]
YOUNG = [(-3.4, -32), (3.4, -13), (3.4, 12), (-3.4, 21.5)]          # small trees in squares of the avenue
STREET_TREES = [(-36, -73.2), (-28, -73.2), (34, -73.2), (48, -73.2), (62, -73.2)]
FLAT = {0: .34, 1: .18, 3: .84}                      # graves with a flat top, and how high it is


def tomb_spots(grid):
    """(x, z, turn, kinds) of every grave: rows on the grass, in the same direction for each
    part of the ground, with some places never used."""
    rng, kept, kind = random.Random(21), [], kind_at(grid)
    fields = [(-52, -69, -14, -40, 0), (14, -69, 64, -40, 0), (-52, 34, -8, 60, 180), (8, 34, 52, 60, 180), (-73, 62, -50, 81, 0), (51, 60, 71, 81, 0), (-17.5, 62.8, -7.5, 81, 0), (-44, 72, 52, 81, 180),
              (-37.8, -46, -14.7, -5, 90), (14.7, -46, 37.8, -5, -90), (-37.8, 7, -14.7, 44, 90), (14.7, 7, 37.8, 44, -90)]
    solid = [(o.matrix_world.translation.x, -o.matrix_world.translation.y, 3.1 if o.name.startswith("mausoleum") else 2.9) for o in scene().objects if o.name.startswith(("mausoleum", "solid_avenue"))]
    solid += [(x, z, 1.9) for _, _, x, z, _ in FRESH] + [(x, z, 2.4) for x, z in PITS]
    solid += [(x, z, 1.7) for x, z, *_ in CONIFERS] + [(*HUT, 5.4), (*TANK, 3.0), (*CORNER, 6.0)]
    for x0, z0, x1, z1, turn in fields:
        long, wide = (3.3, 2.0) if turn % 180 == 0 else (2.0, 3.3)
        for j in range(int((z1 - z0) / long)):
            kinds = rng.choice(((0, 0, 1, 3), (0, 1, 3, 4), (3, 3, 0, 1), (0, 1, 2, 3)))
            for i in range(int((x1 - x0) / wide)):
                x, z = x0 + (i + .5) * wide + rng.uniform(-.1, .1), z0 + (j + .5) * long + rng.uniform(-.15, .15)
                half = (.7, 1.25) if turn % 180 == 0 else (1.25, .7)
                if rng.random() < (.12 if abs(turn) == 90 else .22) or any(kind(x + a * half[0], z + b * half[1]) not in "GE" for a in (-1, 0, 1) for b in (-1, 0, 1)):
                    continue
                if all(math.hypot(x - a, z - b) > r for a, b, r in solid):
                    kept.append((x, z, turn, kinds))
    return kept


def furnish(grid):
    rng = random.Random(5)
    tiers, wide = [stand(pieces.araucaria(k + 1), f"solid_tree_tiers_{k}", 0, 0) for k in range(2)], [stand(pieces.dark_tree(k + 1), f"solid_tree_dark_{k}", 0, 0) for k in range(3)]
    used = set()
    for n, (x, z, kind, tall) in enumerate(CONIFERS):
        first = (tiers, wide)[kind][n % (2, 3)[kind]]
        obj = first if first.name not in used else again(first, f"solid_tree_big_{n}", 0, 0)
        used.add(first.name)
        big = tall / (17.0, 14.0)[kind]             # a taller one is not as much wider
        obj.matrix_world = at(x, z, n * 67, KERB) @ Matrix.Diagonal((big ** .55, big ** .55, big, 1))
    for n, (x, z, kind, tall) in enumerate(((92, -40, 1, 14), (86, 12, 1, 12), (96, 58, 0, 17), (84, -22, 1, 15), (88, 44, 1, 13), (-120, 12, 1, 12), (-128, 74, 1, 14), (112, -62, 1, 13))):
        again((tiers, wide)[kind][n % 2], f"block_tree_{n}", 0, 0).matrix_world = at(x, z, n * 41, 0) @ Matrix.Scale(tall / (17.0, 14.0)[kind], 4)
    young = [stand(ayuelos.tree(k + 11, 2.7 + .4 * k), f"solid_tree_young_{k}", *YOUNG[k], k * 50, KERB) for k in range(2)]
    square = stand(pieces.tree_square(), "paper_square_0", *YOUNG[0], 0, KERB)
    for n, (x, z) in enumerate(YOUNG[1:] + STREET_TREES, 1):
        again(square, f"paper_square_{n}", x, z, 0, KERB)
        if n > 1:
            again(young[n % 2], f"solid_tree_young_{n}", x, z, n * 77, KERB)
    leafy = [stand(ayuelos.tree(k + 21, 6.4 + k), f"block_tree_leafy_{k}", -80 + 14 * k, -99 - k, k * 30, KERB) for k in range(2)]
    for n in range(2, 28):
        again(leafy[n % 2], f"block_tree_leafy_{n}", -100 + 8.4 * n + rng.uniform(-2, 2), rng.uniform(-104, -97), n * 71, KERB).matrix_world @= Matrix.Scale(rng.uniform(.62, .85), 4)
    for n, (x, z, big) in enumerate(((-115.0, 12.5, 1.75), (-122, -66.5, 1.0), (-119.6, -64.0, .9), (-138, -69, .62), (-151, -66, .62), (-166, -69, .7), (-112.8, -38, 1.2))):       # behind the sheds, and before the columbariums
        again(leafy[n % 2], f"block_tree_far_{n}", x, z, n * 50, KERB).matrix_world @= Matrix.Scale(big, 4)
    # Graves, sunk a little, and what the years have left on them.
    shapes, left = {}, {}
    for n, (x, z, turn, kinds) in enumerate(tomb_spots(grid)):
        kind = rng.choice(kinds)
        key = (kind, rng.randrange(4))
        if key not in shapes:
            shapes[key] = stand(pieces.tomb(kind, key[1] + 4 * kind), f"solid_tomb_{n}", x, z, turn, KERB)
        else:
            sunk = Matrix.Rotation(math.radians(rng.uniform(1.2, 3.4)), 4, Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()) if rng.random() < .25 else Matrix()
            again(shapes[key], f"solid_tomb_{n}", x, z).matrix_world = at(x, z, turn + rng.uniform(-3, 3), KERB) @ sunk @ Matrix.Scale(rng.uniform(.93, 1.07), 4)
        for m in range(rng.choice((0, 0, 1, 1))):
            what = rng.choice((0, 1, 2, 2, 3, 5))
            on = what in (0, 1, 5) and kind in FLAT
            u, v, up = (rng.uniform(-.12, .12), rng.uniform(-.55, -.25), FLAT.get(kind, 0)) if on else (rng.choice((-1, 1)) * rng.uniform(.66, .8), rng.uniform(-.8, .5), 0)
            spot, form = at(x, z, turn, KERB) @ pose(u, v, rng.uniform(-40, 40), up), (what, rng.randrange(2))
            if form in left:
                again(left[form], f"paper_left_{n}_{m}", 0, 0).matrix_world = spot
            else:
                left[form] = pieces.left_behind(*form).finish(f"paper_left_{n}_{m}")
                left[form].matrix_world = spot
    patches, kind, n = [], kind_at(grid), 0
    for k in range(3):
        part = kit.Part()
        ayuelos.tufts(part, -2.6, -2.6, 2.6, 2.6, 11, k + 30, 0)
        patches.append(part)
    for _ in range(420):
        x, z = rng.uniform(WEST + 3, EAST - 3), rng.uniform(NORTH + 3, SOUTH - 3)
        if math.hypot(x - CORNER[0], z - CORNER[1]) > 4.4 and all(kind(x + a, z + b) in "GE" for a in (-2, 0, 2) for b in (-2, 0, 2)) and n < 70:
            patches[n % 3] = stand(patches[n], f"tufts_{n}", x, z, 0, KERB) if n < 3 else again(patches[n % 3], f"tufts_{n}", x, z, n * 83, KERB) and patches[n % 3]
            n += 1
    flat = kit.Part()                                # old slabs flush with the ground, beside the brick way
    for i in range(2):
        for j in range(6):
            flat.box((1.12, 2.12, .07), (1.2 * i, -2.2 * j, .02), rng.choice(("stone", "stone_lt", "slab_a", "stone")), .015, turn=Matrix.Rotation(math.radians(rng.uniform(-1.2, 1.2)), 3, "Z"))
            for k in range(rng.choice((0, 2, 4))):
                flat.lathe([(.05, 0), (.05, .012)], 6, (1.2 * i - .12 + .24 * (k % 2), -2.2 * j + .3 + .24 * (k // 2), .055), "stone_dk")
    flat.finish("paper_flat_slabs").matrix_world = at(-21.9, 63.4, 0, KERB)
    centred(stand(pieces.railing(9.6, .85, .45), "solid_rails_low", -23.2, 71.6, 90, KERB))
    # Posts, signs, bins, lights.
    stand(pieces.tank(), "solid_tank", *TANK, 180, KERB)
    stand(pieces.barrow(), "solid_barrow", HUT[0] + 6, HUT[1] - 1, 60, KERB)
    yellow = stand(pieces.bollard(), "solid_bollard_0", -52.4, -23.2, 0, KERB)
    for n, (x, z) in enumerate(((-52.4, -26.8), (-51, 27.4), (-51, 31.4), (51, -22.8), (51, -27.0), (51, 27.4), (51, 31.4), (-73.0, -22.4), (-89.7, -79.6), (-99.3, -79.6)), 1):
        again(yellow, f"solid_bollard_{n}", x, z, 0, KERB)
    lamp = stand(ayuelos.street_light(), "solid_pole_light_0", -72, -80.3, -90, KERB)
    for n, x in enumerate((-44, -18, 10, 38, 64), 1):
        again(lamp, f"solid_pole_light_{n}", x, -80.3, -90, KERB)
    for n, (kind, x, z, turn) in enumerate(((1, -34, -80.2, 180), (0, 20, -80.2, 180), (2, -88.6, -79.4, 180), (0, -89.4, -44, -90), (0, -99.5, 34, 90))):
        stand(pieces.road_sign(kind), f"solid_pole_sign_{n}", x, z, turn, KERB)
    square_lamp = stand(ayuelos.square_lamp(), "solid_lamp_0", -11.5, -61.4, 0, KERB)
    for n, (x, z) in enumerate(((11.5, -61.4), (10.6, -4.1), (-10.6, 4.1), (-51.4, 3.2), (51.4, -3.2), (-7.4, 36.6), (7.4, 36.6), (-29.4, 76.4)), 1):
        again(square_lamp, f"solid_lamp_{n}", x, z, 0, KERB)
    bench = stand(ayuelos.bench(), "solid_bench_0", -7.4, -3.9, 0, KERB)
    for n, (x, z, turn) in enumerate(((7.4, 4.0, 180), (-60.6, 79.4, 90), (-46.6, 47.6, 45), (52.6, 37.5, -90)), 1):
        again(bench, f"solid_bench_{n}", x, z, turn, KERB)
    kerb = kit.Part()                                # the yellow kerbs of both streets
    for k in range(6):
        kerb.box((3.9, .26, .05), (4 * k + 2, 0, .025), "yellow_dk" if k % 3 else "yellow", .01)
    first = stand(kerb, "marks_kerb_0", -78, -80.87, 0, KERB)
    for n in range(1, 6):
        again(first, f"marks_kerb_{n}", -78 + 24 * n, -80.87, 0, KERB)
    for n in range(6):
        again(first, f"marks_kerb_{n + 6}", -90.0 + .13, 66 - 24 * n, 90, KERB)
    for name, long, x, z, turn in (("sw", 12, -94.5, 84.5, 0), ("se", 12, 72.6, -75.5, 90), ("nw", 12, -112.6, -75.5, 90)):
        centred(stand(ayuelos.sheets(long, ord(name[0])), f"solid_sheets_{name}", x, z, turn))
    makers = {"solid_rubbish_bag": lambda: calle.rubbish_bag(6), "solid_carton": calle.carton, "solid_crate": calle.crate}
    places = {"solid_rubbish_bag": [(-89.0, -6), (-88.6, -5.2), (-100.4, 44), (13, -72.6), (-30, -72.4), (-88.8, 40)], "solid_carton": [(-85.2, -33), (-85.4, 9), (-100.8, -31), (-86, 61)], "solid_crate": [(-85, -45), (-85.3, 32), (-85.6, 33), (-101, 11.5)]}
    for name, spots in places.items():
        first = None
        for n, (x, z) in enumerate(spots):
            first = stand(makers[name](), f"{name}_0", x, z, rng.uniform(0, 360), KERB) if first is None else again(first, f"{name}_{n}", x, z, rng.uniform(0, 360), KERB) and first
    heaps = [stand(pieces.leaves(k + 1), f"paper_leaves_{k}", *YOUNG[k], 0, KERB + .012) for k in range(3)]
    for n, (x, z) in enumerate([(x + rng.uniform(-3, 3), z + rng.uniform(-3, 3)) for x, z, *_ in CONIFERS for _ in range(2)] + STREET_TREES + [on_oval(k, -2.4) for k in range(5, 76, 5)], 3):
        again(heaps[n % 3], f"paper_leaves_{n}", x, z, n * 71, KERB + .012)
    sheets = [stand(calle.newspaper(k), f"paper_{k}", -6 + 5 * k, -75 + k, 40 * k, KERB + .014) for k in range(3)]
    for n in range(3, 18):
        x, z = (rng.uniform(-70, 60), rng.uniform(-80, -71)) if n % 2 else (rng.uniform(-90, -84), rng.uniform(-60, 70))
        again(sheets[n % 3], f"paper_{n}", x, z, rng.uniform(0, 360), KERB + .014)


VEHICLES = [                     # file, x, z, turn, what stands open
    ("bus_azul", -17, -88.4, 1, {}), ("taxi", 9, -89.6, 178, {"taxi_door_right": 52}), ("sedan", 30, -83.4, 3, {}), ("camioneta", 46, -88.0, -8, {}), ("buseta_azul", -64, -84.2, -3, {}),
    ("bus_azul", 69.6, -87.4, 88, {}), ("bus_azul", -105.0, -87.2, 91, {}),
    ("camioneta", -91.6, -36, 91, {}), ("compacto", -97.4, 26, -88, {}), ("sedan", -91.7, 44, 92, {}), ("buseta_azul", -94.6, 79.6, 4, {}),
]
MORE = [("callejero", "caneca", 10.6, -61.6, 0, KERB), ("callejero", "caneca", -50.6, -21.0, 0, KERB), ("callejero", "sombrilla", -86.4, 30, 0, KERB), ("callejero", "mesa_plastica", -86.4, 30, 10, KERB), ("callejero", "silla_plastica", -86.9, 31.2, 20, KERB), ("moto_ns", "moto_ns", -89.4, -14, 100, KERB)]


def within(middle, turn, u, v):
    """x, z of a spot in the axes of a building."""
    p = at(*middle, turn) @ Vector((u, v, 0))
    return p.x, -p.y


def vault(n, u, v):
    x, z, turn = house(*list(OPEN)[n])
    return within((x, z), turn, u, v)


def aim(x, z, height, azimuth, pitch):
    """An eye that stands and looks as the camera of a photo did."""
    a, p = math.radians(azimuth - 145), math.radians(pitch)
    way = Vector((math.cos(a) * math.cos(p), -math.sin(a) * math.cos(p), math.sin(p)))
    eye = Vector((x, -z, height))
    return tuple(eye), tuple(eye + way * 10)


def oval_eye(k, out, height, azimuth, pitch):
    return aim(*on_oval(k, -out), height, azimuth, pitch)


eyes = lambda e, a, t, b: ((e[0], -e[1], KERB + a), (t[0], -t[1], KERB + b))
WIDE, TALL = 36 * 376 / 896, 36 * 554 / 811          # lenses of the photos, 896 by 550 and 582 by 811
VIEWS = {  # as the photo of that number was taken: from as far, in the same direction
    "7": (*aim(2, -82.2, 2.05, 234, 10), WIDE, (896, 550)), "8": (*aim(-1, 25.2, 1.75, 246, 10), WIDE, (896, 550)), "9": (*aim(.4, -42.5, 2.3, 233, 7), WIDE, (896, 550)),
    "10": (*aim(-.7, -41.6, 1.9, 54, 9), TALL, (582, 811)), "11": (*aim(-3, -2, 2.1, 145, 12), TALL, (582, 811)), "12": (*oval_eye(29.8, 2.9, 2.2, 30, 6), WIDE, (896, 550)),
    "13": (*aim(-48.6, -25.6, 2.2, 325, 6), WIDE, (896, 550)), "14": (*aim(-62, -84.0, 2.4, 190, 4), WIDE, (896, 550)), "15": (*aim(-119, -86.5, 2.4, 247, 4), WIDE, (896, 550)), "16": (*aim(2, -82.2, 2.4, 54, 6), WIDE, (896, 550)),
    "5": (*aim(-96.6, 1.0, 2.4, 145, 6), 36 * 344 / 819, (819, 502)), "6": (*aim(-96.6, 8, 2.4, 304, 8), 36 * 321 / 764, (764, 468)), "3": (*aim(3.2, -30.5, 2.2, 236, 5), 36 * 344 / 819, (819, 502)), "4": (*aim(-25.4, 76.6, 2.2, 61, 5), 36 * 344 / 819, (819, 502)),
    "rincon": (*aim(-49.6, 74.4, 1.7, 297, 1), WIDE, (896, 550)), "herramientas": (*aim(-66.4, 75.6, 1.65, 40, -6), 20, (896, 550)),
    "fosas": (*aim(-24.4, 74.6, 1.7, 122, -4), WIDE, (896, 550)), "fosas2": (*aim(-6.6, 74.4, 1.7, 185, -12), WIDE, (896, 550)), "reja": (*aim(3.0, -67.6, 1.7, 226, -2), WIDE, (896, 550)), "paradero": (*aim(-20.5, -83.5, 1.7, 275, -2), WIDE, (896, 550)),
    "nave": (*aim(0, 38.8, 2.15, 236, -1), 18, (896, 550)), "nave2": (*aim(.6, 53.0, 2.15, 60, -3), 18, (896, 550)), "libro": (*eyes(within(LODGE, 180, 1.02, -.62), 1.75, within(LODGE, 180, 1.02, -1.25), .82), 22, (896, 550)), "oficina": (*eyes(within(LODGE, 180, -1.7, -1.3), 1.7, within(LODGE, 180, 1.2, .6), 1.1), 16, (896, 550)), "archivo": (*eyes(within(LODGE, 180, -1.6, 1.0), 1.7, within(LODGE, 180, 1.6, -.6), 1.0), 16, (896, 550)), "flores": (*aim(-85.6, 14.6, 1.8, 146, -8), 20, (896, 550)), "taller": (*eyes(within(HUT, 0, -2.6, -1.6), 1.7, within(HUT, 0, 1.4, .6), 1.0), 16, (896, 550)), "taller2": (*eyes(within(HUT, 0, 2.4, 1.2), 1.7, within(HUT, 0, -1.2, -1.6), 1.1), 16, (896, 550)),
    **{f"boveda{n}": (*eyes(vault(n, .2, -2.3), 1.62, vault(n, 0, 1.0), .75), 18, (896, 550)) for n in range(4)},
    "arriba": ((-20, -8, 300), (-20, -7.99, 0), 40, (1100, 1000)), "vuelo": ((-110, 190, 95), (-10, 10, 0), 32, (1100, 700)),
}


INSIDE = {"nave", "nave2", "libro", "oficina", "taller", "taller2", "flores", "boveda0", "boveda1", "boveda2", "boveda3", "archivo"}


def look(folder, views, table=None):
    """Quick pictures under a cloudy sky like the game's, before anything is baked."""
    kit.stage((42, 0, -58), sky="B4C0C9")
    bpy.data.objects.remove(bpy.data.objects["stage_ground"])
    sun = bpy.data.objects["sun"].data
    sun.energy, sun.angle, sun.color = 2.7, math.radians(9), (1.0, .95, .86)
    for name, swing in DOORS.items():
        obj = bpy.data.objects[name]
        obj.matrix_world = obj.matrix_world @ Matrix.Rotation(math.radians(swing), 4, "Z")
    for name in views or (table or VIEWS):
        eye, target, lens, size = (table or VIEWS)[name]
        lamp = None
        if name in INSIDE:                           # something like his torch
            lamp = bpy.data.objects.new("torch", bpy.data.lights.new("torch", "POINT"))
            lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = 90, (1, .93, .82), .3
            lamp.location = eye
            scene().collection.objects.link(lamp)
        kit.shoot(os.path.join(folder, f"{name}.png"), eye, target, lens, size=size, samples=12)
        if lamp:
            bpy.data.objects.remove(lamp)


# -- walking ---------------------------------------------------------------------------------------
STAIRS = (6, 13, 27, 33, 47, 53, 67, 74)             # joints of the oval where little stairs go up


def oval_floors():
    """x, y and height over the ground of a dense net of spots: both passages of the oval
    gallery and the little stairs outside."""
    steps = 9000
    t = math.tau * np.arange(steps) / steps
    a, b = pieces.RING
    p = np.stack([a * np.sin(t), b * np.cos(t)], 1)
    n = np.stack([np.sin(t) / a, np.cos(t) / b], 1)
    n /= np.linalg.norm(n, axis=1)[:, None]
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([p, p[:1]]), axis=0).T))])
    k = far[:-1] / far[-1] * pieces.BAYS
    kinds = np.array([pieces.bay(i) for i in range(pieces.BAYS)])[np.round(k).astype(int) % pieces.BAYS]
    for inward in np.arange(-1.55, pieces.DEEP + .001, .05):
        spots = p - n * inward
        high = np.full(steps, np.nan)
        if inward < 0:
            for j in STAIRS:
                on = np.abs(k - j) * far[-1] / pieces.BAYS < .78
                high[on] = pieces.BASE * max(0, 1 + inward / 1.5)
        elif inward < pieces.WALL_OUT + .1:
            high[kinds == "plain"] = pieces.BASE
        elif inward > pieces.WALL_IN - .1:
            high[(kinds == "plain") | (kinds == "half")] = pieces.STEP
        on = ~np.isnan(high)
        yield spots[on], high[on]


def terrain(grid):
    """Height of the ground at any spot, with what one steps up on: the galleries, their
    stairs, the floor of the chapel and the step of its altar."""
    table = np.vectorize(HEIGHT.get)(grid).astype(float)

    def height(xs, ys):
        i, j = np.clip(((xs - P0[0]) / HALF).astype(int), 0, grid.shape[1] - 1), np.clip(((-ys - P0[1]) / HALF).astype(int), 0, grid.shape[0] - 1)
        z, u, v = table[j, i], np.abs(xs - CHAPEL[0]), -ys - CHAPEL[1]
        up, half = KERB + pieces.FLOOR, pieces.CD / 2
        z = np.where((u < 3.7) & (v <= -half) & (v > -half - 1.0), KERB + pieces.FLOOR / 2, z)
        z = np.where((u < pieces.CW / 2) & (np.abs(v) < half + .02), up, z)
        z = np.where((u < 2.7) & (v > 7.35) & (v < 9.65), up + .16, z)
        for x, s in ((-76.3, 1), (68.3, -1)):    # the long galleries
            z = np.where((s * (xs - x) > -.1) & (s * (xs - x) < 2.6) & (np.abs(ys) < 61.5), KERB + pieces.STEP, z)
        cell = xs[0, 1] - xs[0, 0]
        for spots, high in oval_floors():
            a, b = np.floor((spots[:, 0] - xs[0, 0]) / cell + .5).astype(int), np.floor((spots[:, 1] - ys[0, 0]) / cell + .5).astype(int)
            z[b, a] = KERB + high
        for _ in range(2):                       # a foot does not feel a kerb as an edge
            z = (z + sum(np.roll(z, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))) / 5
        return z
    return height


# Tight spots he can land on with a jump and could not leave, found by the test huecos.mjs: x0, z0, x1, z1 and the
# height up to which the walk grid is filled there. Nothing of this is seen.
POCKETS = (
    (-102.8, -34.1, -102.6, -33.9, 1.65), (-102.8, -9.2, -102.6, -9.0, 1.65), (-83.9, 11.7, -83.6, 11.9, 2.15),
    (-83.9, -59.4, -83.6, -59.2, 2.17), (-83.9, -58.8, -83.6, -58.6, 2.3), (-83.9, -42.8, -83.4, -42.0, 2.3),
    (-83.9, -21.9, -83.6, -21.7, 2.3), (-83.8, -34.7, -83.6, -34.5, 2.15), (-83.8, -22.5, -83.6, -22.3, 2.17),
    (-83.7, 11.1, -83.5, 11.3, 2.3), (-83.5, -15.9, -83.3, -15.7, 2.17), (-83.5, 45.6, -83.3, 45.8, 2.17),
    (-47.1, 12.1, -46.9, 12.3, 3.07), (-46.4, -15.9, -46.2, -15.7, 3.07), (-46.4, 15.7, -46.2, 15.9, 3.07),
    (-46.0, -17.4, -45.8, -17.2, 3.07), (-46.0, 17.2, -45.8, 17.4, 3.07), (-36.5, -37.7, -36.3, -37.5, 3.18),
    (-36.4, 37.6, -36.2, 37.8, 3.07), (-29.4, 13.4, -29.2, 13.6, 2.08), (-29.1, 12.1, -28.6, 12.5, 1.92),
    (-28.9, 46.0, -28.7, 46.2, 3.18), (26.4, 14.3, 26.6, 14.5, 2.17), (28.7, -46.2, 28.9, -46.0, 3.18),
    (36.2, -37.8, 36.4, -37.6, 3.07), (36.3, 37.5, 36.5, 37.7, 3.18), (45.8, -17.4, 46.0, -17.2, 3.07),
    (45.8, 17.2, 46.0, 17.4, 3.07), (46.2, -15.9, 46.4, -15.7, 3.07), (46.2, 15.7, 46.4, 15.9, 3.07),
    (46.9, -12.3, 47.1, -12.1, 3.07), (-83.83, 23.97, -83.63, 24.17, 2.15), (-46.23, -16.45, -46.03, -16.25, 3.07),
    (-46.23, 16.25, -46.03, 16.45, 3.07), (-46.15, -16.95, -45.95, -16.75, 3.07), (-46.15, 16.75, -45.95, 16.95, 3.07),
    (-10.23, -29.48, -10.03, -29.28, 1.99), (-9.9, 56.27, -9.7, 56.47, 3.07), (-9.4, 56.44, -9.2, 56.64, 3.07),
    (-7.07, 56.94, -6.87, 57.14, 3.07), (-4.42, 21.65, -4.22, 21.85, 1.65), (9.19, 56.44, 9.39, 56.64, 3.07),
    (13.09, 34.43, 13.29, 34.63, 1.99), (25.79, 14.34, 25.99, 14.54, 2.08), (45.05, -20.01, 45.25, -19.81, 3.07),
    (46.05, -16.45, 46.25, -16.25, 3.07), (46.05, 16.25, 46.25, 16.45, 3.07), (-47.3, -2.05, -47.1, -1.85, 2.95),
    (-47.3, 1.85, -47.1, 2.05, 2.95), (-46.15, -16.95, -45.9, -16.7, 3.07), (-46.15, 16.7, -45.9, 16.95, 3.07),
    (-45.25, 19.85, -45.05, 20.05, 3.07), (-6.05, -56.3, -5.85, -56.1, 2.99), (-6.05, 56.1, -5.85, 56.3, 2.99),
    (5.85, 56.1, 6.05, 56.3, 2.99), (43.35, -60.9, 43.55, -60.7, 1.99), (45.05, -20.05, 45.25, -19.85, 3.07),
    (45.05, 19.85, 45.25, 20.05, 3.07), (45.9, -16.95, 46.15, -16.7, 3.07), (45.9, 16.7, 46.15, 16.95, 3.07),
    (47.1, -2.05, 47.3, -1.85, 2.95), (47.1, 1.85, 47.3, 2.05, 2.95), (-83.53, 12.82, -83.33, 13.07, 2.17),
    (-45.12, -20.42, -44.92, -20.22, 3.07), (-45.12, 20.22, -44.92, 20.42, 3.07), (-23.27, 70.57, -23.07, 70.77, 2.28),
    (-21.32, -51.73, -21.12, -51.53, 3.07), (-9.62, -53.68, -9.42, -53.48, 3.05), (9.42, -53.68, 9.62, -53.48, 3.05),
    (9.42, 53.48, 9.62, 53.68, 3.05), (16.48, -38.43, 16.68, -38.23, 1.92), (21.12, -51.73, 21.32, -51.53, 3.07),
    (21.12, 51.53, 21.32, 51.73, 3.07), (24.57, 14.57, 24.77, 14.82, 2.17), (44.92, 20.22, 45.12, 20.42, 3.07),
)


def walks(triangles, grid, debug=None):
    step = lambda name: .02 if name.removeprefix("x_").startswith("solid_") else .34
    shut = [(-999, -999, -111.8, 999), (71.2, -999, 999, 999), (-999, 92.7, 999, 999), (-999, -999, 999, -83.4), (WEST, -999, 999, -SOUTH + .3), (-999, 80.6, -106.4, 999)]
    # Nobody lands on the sloping cheeks of the little stairs: he would not get off them.
    triangles = list(triangles)
    for n in range(len(STAIRS)):
        frame = bpy.data.objects[f"steps_{n}"].matrix_world
        for s in (-1, 1):
            low, high = [[frame @ Vector((s * u, v, z)) for u, v in ((.78, .02), (1.02, .02), (1.02, -1.64), (.78, -1.64))] for z in (0, pieces.BASE + 1.4)]
            faces = [f for i in range(4) for f in ((low[i], low[(i + 1) % 4], high[(i + 1) % 4]), (low[i], high[(i + 1) % 4], high[i]))] + [(high[0], high[1], high[2]), (high[0], high[2], high[3])]
            triangles.append((f"steps_cheek_{n}_{s}", np.array([[tuple(p) for p in f] for f in faces])))
    for n, (x0, z0, x1, z1, top) in enumerate(POCKETS):
        ring = [(x0, -z0), (x1, -z0), (x1, -z1), (x0, -z1)]
        faces = [f for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]) for f in (((a, b, 0), (c, d, 0), (c, d, top)), ((a, b, 0), (c, d, top), (a, b, top)))]
        faces += [tuple((*p, top) for p in ring[:3]), tuple((*ring[k], top) for k in (0, 2, 3))]
        triangles.append((f"pocket_{n}", np.array(faces)))
    a, b = pieces.PIT[0] / 2, pieces.PIT[1] / 2
    shut += [(x - a, -z - b, x + a, -z + b) for x, z in PITS]
    walk = Walk(triangles, LOW, HIGH, step, floor=terrain(grid), walls=shut, unit=1 / 60)
    layers = walk.close((0.0, 77.0), picture=debug and f"{debug}_ground.pgm")
    reached = lambda x, z: bool(walk.reached[int((-z - LOW.y) / CELL), int((x - LOW.x) / CELL)])
    spots = {**PLACES, **{name: (x, z) for name, (x, _, z, _) in SPOTS.items() if name != "crowbar"}, **{key: (x, z) for key, (x, z, _, _) in MARKS.items() if key != "herramientas"}}
    print("PLACES", len(spots), "not reached", [name for name, (x, z) in spots.items() if not reached(x, z)], flush=True)
    return layers, [place(walk.info, "cementerio", (LOW.x, -HIGH.y, HIGH.x, -LOW.y))]


# -- what one finds ----------------------------------------------------------------------------------
def shop(n, u, v):
    """From the back right corner of a workshop, inside."""
    x, z, w, d, *_ = WORKSHOPS[n]
    return within((x, z), 90, w / 2 - .25 + u, d / 2 - .25 + v)


def bench(n, u, v):
    """From the middle of the block that somebody was working on."""
    x, z, w, d, *_ = WORKSHOPS[n]
    return within((x, z), 90, -w / 2 + 1.75 + u, .1 + v)


THINGS = [                       # key, item, x, z, from which height one looks for what is under it, yaw
    ("ce-capilla-1", "velas", *within(CHAPEL, 180, .62, 8.55), 2.2, .3), ("ce-capilla-2", "fosforos", *within(CHAPEL, 180, -3.15, -8.05), 1.9, .5), ("ce-capilla-3", "agua", *within(CHAPEL, 180, -2.3, -1.45), 1.2, 1.2), ("ce-capilla-4", "sombrero_suelto", *within(CHAPEL, 180, 2.5, -3.35), 1.2, .4),
    ("ce-caseta-1", "cinta", *within(HUT, 0, .75, 2.25), 1.4, .7), ("ce-caseta-2", "fosforos", *within(HUT, 0, 2.15, 2.2), 1.4, 1.9), ("ce-caseta-3", "pilas", *within(HUT, 0, 3.40, -.80), 1.35, 1.6), ("ce-caseta-4", "ruana_doblada", *within(HUT, 0, -3.1, -.9), .9, 1.57), ("ce-caseta-5", "pata_de_cabra", *within(HUT, 0, 1.42, 2.32), 1.4, 1.5),
    ("ce-porteria-1", "linterna", *within(LODGE, 180, 1.56, -1.30), 1.0, .8), ("ce-porteria-2", "cafe", *within(LODGE, 180, .46, -1.29), 1.3, .3), ("ce-porteria-3", "agua", *within(LODGE, 180, -1.95, 1.62), .8, .2),
    ("ce-mausoleo-1", "velas", *vault(0, .28, 1.22), 1.6, 1.4), ("ce-mausoleo-2", "botella", *vault(1, -.22, 1.22), 1.6, .4), ("ce-mausoleo-3", "sedante", *vault(2, .28, 1.22), 1.6, .2), ("ce-mausoleo-4", "atun", *vault(3, -1.1, .5), .6, 1.1), ("ce-mausoleo-5", "agua", *vault(3, .28, 1.22), 1.6, .5),
    ("ce-marmol-1", "agua", *bench(0, -.78, -.3), 1.3, .6), ("ce-marmol-2", "cinta", *shop(0, -.22, -1.43), 1.5, 1.5), ("ce-marmol-3", "velas", *bench(1, -.78, -.3), 1.3, 2.0), ("ce-marmol-4", "panela", *shop(1, -.22, -1.43), 1.5, 1.6),
    ("ce-flores-1", "cuchillo", *within(FLOWERS(SHOPS[0]), -90, -.10, 1.10), 1.4, .4), ("ce-flores-2", "cinta", *within(FLOWERS(SHOPS[1]), -90, .22, 1.12), 1.4, 1.3), ("ce-flores-3", "botella", *within(FLOWERS(SHOPS[2]), -90, .10, 1.15), 1.4, .1),
    ("ce-galeria-1", "velas", *on_oval(30, 6.5), .9, .9), ("ce-galeria-2", "fosforos", *on_oval(65, 2.5), 1.9, .5), ("ce-banca-1", "chocolate", 7.0, 4.0, 1.0, 1.5),
]
box = lambda x, z, w, d, tall, wall=.2: (x - w / 2 + wall - .02, z - d / 2 + wall - .02, x + w / 2 - wall + .02, z + d / 2 - wall + .02, KERB + tall)
ROOMS = [box(*CHAPEL, pieces.CW, pieces.CD, 7.6, pieces.THICK), box(*HUT, *pieces.HUT, 3.2), box(*LODGE, *pieces.LODGE, 2.72, .22), *(box(x, z, d, w, 3.62, .25) for x, z, w, d, *_ in WORKSHOPS), *(box(*FLOWERS(n), 4.6, pieces.UNIT, pieces.LOW, .1) for n in SHOPS),
         *(box(*house(r, i)[:2], *((pieces.MD, pieces.MW) if ROWS[r][0] == "z" else (pieces.MW, pieces.MD)), pieces.MT + .02, .28) for r, i in OPEN)]
PLACES = {"forecourt": (4, -66), "gate": (0, -57), "avenue": (2.5, -30), "cross": (0, 1), "chapel door": (0, 35), "chapel": (0, 48), "altar": (0, 54.6), "lodge": within(LODGE, 180, 0, 0), "shed": within(HUT, 0, -.7, .2), "corner": CORNER,
          "gallery in north": on_oval(12, 7.5), "gallery in south": on_oval(50, 7.5), "gallery out": on_oval(10, 1.6), "gallery out west": on_oval(70, 1.6), "gallery out south": on_oval(30, 1.6), "pass east": on_oval(20, 4.5), "pass west": on_oval(60, 4.5), "pass south": on_oval(43, 4.5),
          "path east": on_oval(20, -1.8), "path south": on_oval(37, -1.8), "lane west": (-62.6, -40), "lane far west": (-71.4, 20), "lane east": (62.6, -40), "lane south": (0, 73), "brick way": (-25.8, 76), "long gallery west": (-75, 0), "long gallery east": (67, 0), "short lane": (-62, -25),
          **{f"vault {n}": vault(n, 0, -.3) for n in range(4)}, **{f"workshop {n}": within(WORKSHOPS[n][:2], 90, 1.2, -1.2) for n in range(2)}, **{f"flower shop {k}": within(FLOWERS(n), -90, 0, -.4) for k, n in enumerate(SHOPS)}, "new graves": (-14, 76.3), "Carrera 19": (-94.5, 0), "florists": (-87.4, 34), "marble": (-100.6, 43), "end of Carrera 19": (-97, 72), "Calle 26": (-40, -86.5), "Calle 26 east": (60, -78)}
# Where infected could wander: open spots, a few metres of room round each.
ROAM = [(-34, -86.4), (30, -78.5), (56, -76), (8.5, -67), (2.4, -35), (-2.4, 15), (7, 38.4), on_oval(12, -1.8), on_oval(50, -1.8), on_oval(66, -1.8), (-62.6, -44), (62.6, 12), (4, 73), (-42, 73), (-94.5, -52), (-93.6, 10), (-95.6, 62)]
SPOTS = {
    "start": (0, 0, -77.0, math.pi), "to_26": (0, 0, -79.4, 0), "from_26": (0, 0, -77.0, math.pi), "crowbar": (*(within(HUT, 0, 1.32, 2.72)[:1]), KERB + 1.70, within(HUT, 0, 1.32, 2.72)[1], 0),
    **{name: (x, up, z, math.radians(turn)) for name, (x, z, up, turn) in MARKS.items()},
    **{f"ronda_{n}": (x, 0, z, 0) for n, (x, z) in enumerate(ROAM, 1)},
}
# Candles: some still burn. x, height, z, seed, how many.
ALTAR = KERB + pieces.FLOOR + 1.10
CANDLES = [(*within(CHAPEL, 180, 0, 8.55), ALTAR, 1, 7), (*within(CHAPEL, 180, -3.62, -8.0), KERB + pieces.FLOOR + .90, 2, 6), (*vault(1, .24, 1.34), KERB + .90, 3, 4), (*on_oval(30, 6.42), KERB + pieces.STEP + .01, 4, 5), (*on_oval(10, 6.42), KERB + pieces.STEP + .01, 5, 5), (3.0, -20.6, KERB + .01, 6, 8)]
SPENT = [(*vault(0, -.24, 1.34), KERB + .90), (*vault(2, -.24, 1.34), KERB + .90), (*vault(3, -.24, 1.34), KERB + .90), *((*on_oval(k, 6.42), KERB + pieces.STEP + .01) for k in (14, 26, 46, 52, 57, 69)), *((*on_oval(k, 2.62), KERB + pieces.BASE + .01) for k in (8, 24, 31, 49, 64, 72)), (2.6, -57.6, KERB + .01), (-2.7, -26.4, KERB + .01), (5.4, 37.4, KERB + .01)]
# Floors for the ear: the nearest kind that has a recording, the one it should have, and where.
FLOORS = [["street", "gravel", -112, -81, -99, 86], ["street", "gravel", -69.2, -60, -51, 60], ["street", "gravel", 51, -60, 60, 60]] + [["street", "leaves", x - 3, z - 3, x + 3, z + 3] for x, z, *_ in CONIFERS] + [
    ["inside", "stone", CHAPEL[0] - 4.4, CHAPEL[1] - 11, CHAPEL[0] + 4.4, CHAPEL[1] + 10.7], *(["inside", "stone", x - d / 2, z - w / 2, x + d / 2, z + w / 2] for x, z, w, d, *_ in WORKSHOPS), *(["inside", "stone", FLOWERS(n)[0] - 2.3, FLOWERS(n)[1] - 2, FLOWERS(n)[0] + 2.3, FLOWERS(n)[1] + 2] for n in SHOPS), ["inside", "stone", HUT[0] - 3.6, HUT[1] - 2.8, HUT[0] + 3.6, HUT[1] + 2.8], ["inside", "stone", LODGE[0] - 2.7, LODGE[1] - 2.1, LODGE[0] + 2.7, LODGE[1] + 2.1],
    *(["inside", "stone", house(r, i)[0] - 1.7, house(r, i)[1] - 1.7, house(r, i)[0] + 1.7, house(r, i)[1] + 1.7] for r, i in OPEN)]


def burning():
    for n, (x, z, y, seed, count) in enumerate(CANDLES):
        stand(pieces.candles(count, seed), f"lamp_candle_{n}", x, z, 0, y)
    out = [stand(pieces.candles(3 + k, 9 + k, lit=False), f"candle_out_{k}", *SPENT[k][:2], 0, SPENT[k][2]) for k in range(2)]
    for n, (x, z, y) in enumerate(SPENT[2:], 2):
        again(out[n % 2], f"candle_out_{n}", x, z, n * 47, y)


def grief():
    """What the last weeks have left: graves dug in a hurry, sheets by hand, wreaths, and what
    people had with them where they stayed."""
    shapes = {}
    for n, (kind, words, x, z, turn) in enumerate(FRESH):
        key = (kind, words, n % 2 if kind == 0 else 0)
        if key in shapes:
            again(shapes[key], f"solid_fresh_{n}", x, z, turn, KERB)
        else:
            shapes[key] = stand(pieces.fresh_grave(kind, n + 1, words), f"solid_fresh_{n}", x, z, turn, KERB)
    for n, (x, z) in enumerate(PITS):
        stand(pieces.open_grave(n + 1, n == 0), f"solid_pit_{n}", x, z, 180, KERB)
    stand(pieces.stake("pit"), "solid_stake_pit", -1.5, 80.5, 180, KERB)
    for n, (kind, x, z, turn) in enumerate((("shovel", -2.75, 77.2, 200), ("shovel", -5.3, 80.2, 160), ("pick", -5.4, 77.0, 120))):
        stand(pieces.standing_spade(kind, n), f"solid_spade_{n}", x, z, turn, KERB + .05)
    stand(pieces.timber(1), "solid_timber", -23.0, 80.6, 90, KERB)
    again(bpy.data.objects["solid_barrow"], "solid_barrow_1", 0, 0).matrix_world = at(-3.6, 76.2, 75, KERB)
    # Insides.
    stand(pieces.chapel_things(), "solid_chapel_things", *CHAPEL, 180, KERB + pieces.FLOOR)
    stand(pieces.shed_more(), "solid_caseta_more", *HUT, 0, KERB)
    for n, (r, i) in enumerate(OPEN):
        stand(pieces.vault_things(n), f"solid_vault_things_{n}", *house(r, i), KERB)
    # Sheets by hand: what it says, the frame it hangs in, and where in its axes.
    shed, vaults = at(*HUT, 0, KERB), [at(*house(*spot), KERB) for spot in OPEN]
    x, y = pieces.MW / 2 - .28, pieces.MD / 2 - .28
    for n, (what, frame, u, v, up, turn) in enumerate((
        ("gate", at(0, FENCE, 180, KERB), -4.4, -.05, 1.38, 0), ("gate2", at(0, FENCE, 180, KERB), 4.6, -.05, 1.46, 0), ("chapel", at(*CHAPEL, 180, KERB), 4.2, -pieces.CD / 2 - .02, 1.75, 0),
        ("shed2", shed, -.9, -pieces.HUT[1] / 2 - .03, 1.62, 0), ("shed", shed, -.15, pieces.HUT[1] / 2 - .22, 1.72, 0), ("vault", vaults[0], -x + .06, -.75, 1.62, 90), ("vault2", vaults[3], x - .06, -.70, 1.60, -90),
        ("flowers", at(*FLOWERS(SHOPS[0]), -90, KERB), -.45, .91, .60, 0), ("flowers2", at(*FLOWERS(SHOPS[1]), -90, KERB), -.45, .91, .62, 0), ("marble", at(*WORKSHOPS[0][:2], 90, KERB), -2.2, -WORKSHOPS[0][3] / 2 - .02, 1.62, 0), ("lodge", at(*LODGE, 180, KERB), -1.0, pieces.LODGE[1] / 2 - .22 - .51, 1.30, 0),
    )):
        pieces.lettered(what, n).finish(f"paper_sheet_{n}").matrix_world = frame @ pose(u, v, turn, up)
    pieces.tally_board().finish("paper_tally").matrix_world = shed @ pose(-.85, -pieces.HUT[1] / 2 + .235, 180, 1.58)
    # Along the ways: wreaths on their legs, taps, a shelter for a bus that does not come.
    stands = [stand(pieces.wreath_stand(k + 1), f"solid_wreath_{k}", *spot, KERB) for k, spot in enumerate(((-7.6, -62.3, 170), (7.9, -61.9, 188)))]
    for n, (x, z, turn) in enumerate(((3.9, 35.4, 176), (-5.6, 35.2, 190), (-15.9, 76.8, 175), (-68.4, -31.6, 90), (-52.6, 33.3, 185), (50.6, -21.2, -80), (66.2 - .4, 33.4, -95), (22.4, 63.2, 0), (-60.3, 62.8, 10), (9.4, -9.9, 170), (-9.9, 10.2, 8)), 2):
        again(stands[n % 2], f"solid_wreath_{n}", x, z, turn, KERB)
    tap = stand(pieces.water_tap(), "solid_tap_0", -50.7, -21.0, 90, KERB)
    for n, (x, z, turn) in enumerate(((50.5, 26.0, -90), (-22.6, 71.0, 180), (34.0, 70.9 - .4, 0)), 1):
        again(tap, f"solid_tap_{n}", x, z, turn, KERB)
    stand(pieces.bus_stop(), "solid_bus_stop", -26.5, -79.6, 180, KERB)
    pieces.lettered("bus", 1).finish("paper_sheet_bus").matrix_world = at(-26.5, -79.6, 180, KERB) @ pose(-.5, 1.12, 0, 1.62)
    # Candles without a lamp of their own: they only show their flames.
    rows = [stand(pieces.candles(4 + k, 20 + k), f"candle_lit_{k}", *spot, 0, KERB + .01) for k, spot in enumerate(((-17.9, 77.0), (-6.2, -61.9)))]
    for n, (x, z, up) in enumerate(((-9.7, 77.2, 0), (9.6, 67.4, 0), (6.9, -62.6, 0), (-24.0, -70.9, 0), (-33.5, -70.8, 0), (26.0, -70.9, 0), (4.6, 34.9, 0), (*vault(3, 1.05, -.62), 0), (*vault(0, .55, .55), 0), *((*on_oval(k, 6.42), pieces.STEP) for k in (18, 35, 55, 66)), *((*on_oval(k, 2.62), pieces.BASE) for k in (11, 28, 51, 70))), 2):
        again(rows[n % 2], f"candle_lit_{n}", x, z, n * 53, KERB + up + .01)


# Pieces that keep the triangles nobody sees from the spots where one walks: one gets inside them.
KEEP = ("florist_shop", "solid_vault", "solid_chapel", "solid_pit", "chapel", "mausoleum", "workshop", "caseta", "porteria", "door_", "solid_altar", "solid_caseta", "solid_porteria", "solid_workshop", "panes", "gate", "gallery", "block", "solid_avenue", "solid_florist", "solid_crosses")


SKIP = ("tufts", "marks", "solid_pole", "solid_wall", "solid_sheets", "solid_tree", "block", "paper", "gallery", "chapel", "gate", "panes", "door_", "solid_rails", "solid_crosses")


def main():
    t = time.time()
    args = kit.args()
    kit.reset()
    pieces.colours()
    pieces.letters()
    kit.materials()
    buildings()
    grid = painting([(x, z, 2.2) for x, z, *_ in CONIFERS])
    furnish(grid)
    burning()
    grief()
    neutral_materials()
    fresh = deliver(VEHICLES, MORE)
    bpy.context.view_layer.update()
    print("SET", round(time.time() - t, 1), "s", flush=True)
    lay(grid, near_things(grid, P0, SKIP), P0, SHADES, HEIGHT, (X0, Z0, X1, Z1), names=NAMES, broad="GRCWUVSDAB")
    far_kerbs()
    ground_detail(grid)
    hills()
    theirs = {mesh for meshes, _ in fresh for mesh in meshes}
    own_colours(fresh, {o.data for o in scene().objects if o.type == "MESH"} - theirs)
    bpy.context.view_layer.update()
    weight, seen = {}, set()
    for o in scene().objects:
        if o.type == "MESH":
            tris = sum(len(f.vertices) - 2 for f in o.data.polygons)
            row = weight.setdefault(o.name.rstrip("0123456789").rstrip("_")[:18], [0, 0, 0])
            row[0] += 1
            row[1] += tris
            row[2] += 0 if o.data in seen else tris
            seen.add(o.data)
    print("WEIGHT", *sorted(((k, *v) for k, v in weight.items()), key=lambda e: -e[2])[:26], sep="\n  ", flush=True)
    print("TOTAL", sum(v[0] for v in weight.values()), "objects", sum(v[1] for v in weight.values()), "placed", sum(v[2] for v in weight.values()), "unique", round(time.time() - t, 1), "s", flush=True)
    if "arriba" not in args:                         # the picture from above shows the roofs
        cull()
    if args and args[0] == "look":
        return look(args[1], args[2:])
    settle(THINGS, KERB)
    if "loot" in args:
        return
    packs, lights, instances, lamps, triangles = cook("cementerio", [], KEEP, ("panes",), "nobake" in args, t, ROOMS)
    layers, about = walks(triangles, grid, args[args.index("debug") + 1] if "debug" in args else None)
    if "nobake" in args:
        return
    floors = [[kind, wants, x0 + OFFSET[0], z0 + OFFSET[1], x1 + OFFSET[0], z1 + OFFSET[1]] for kind, wants, x0, z0, x1, z1 in FLOORS]
    write(("cementerio.json", "cementerio.bin", "cementerio.walk.bin"), packs, lights, layers, dict(instances=instances, lamps=lamps, houses=[], marks=moved(SPOTS), walk=about, floors=floors))
    print("DONE", round(time.time() - t, 1), "s")


if __name__ == "__main__":
    main()
