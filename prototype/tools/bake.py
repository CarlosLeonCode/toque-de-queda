"""What every level needs on its way from Blender to the browser.

Cuts large faces, bakes soft light per corner, measures where a body fits and
writes the files that src/level.ts reads. The scenes themselves are put
together by build_street.py and build_tower.py.
"""
import json
import math
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
# Another folder can be given to compare a rebuild with what is there.
OUT = os.environ.get("LEVEL_OUT") or os.path.join(os.path.dirname(HERE), "public", "level")
sys.path.insert(0, os.path.join(PROJECT, "art", "src"))

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit

CELL = 1 / 16                    # walk grid
RADIUS = .28
TALL = 1.74                      # a body on its feet
LOW = .022                       # heights of low things are whole numbers of these
LEAP = 31                        # and up to this many he jumps onto them: 0.68 m
LIFTS = (.2, .3, .45, .6, .7, .9, 1.4)       # how far feet get up before the head touches something
TURN = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))   # Z up to Y up


def scene():
    return bpy.context.scene


def neutral_materials():
    """Plain palette diffuse: haze, glow and gloss are done in the browser."""
    for material in kit.materials():
        tree = material.node_tree
        shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
        tree.links.new(shader.outputs[0], out.inputs["Surface"])
        shader.inputs["Emission Strength"].default_value = 0
        shader.inputs["Alpha"].default_value = 1
        shader.inputs["Specular IOR Level"].default_value = 0


def bring(name, matrix=Matrix()):
    """A delivered model, set down in the scene with its faces on the shared
    palette's materials. Returns its objects by name."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PROJECT, "art", "models", f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    placed = {o: matrix @ o.matrix_world for o in fresh}
    order = [m.name for m in kit.materials()]
    for mesh in {o.data for o in fresh if o.type == "MESH"}:
        slots = [m.name.split(".")[0] for m in mesh.materials]
        found = [order.index(slots[face.material_index]) for face in mesh.polygons]
        mesh.materials.clear()                       # which also forgets every index
        for each in order:
            mesh.materials.append(bpy.data.materials[each])
        mesh.polygons.foreach_set("material_index", found)
    for obj, place in placed.items():
        obj.rotation_mode, obj.parent = "XYZ", None
        obj.matrix_world = place
    bpy.context.view_layer.update()
    return {o.name.split(".")[0]: o for o in fresh}


def own_colours(fresh, street):
    """A delivered file has a palette of its own, where the same swatch may hold another
    colour than in the level's. So every face looks its colour up by value, and a colour
    that the level lacks takes a swatch that nothing in it uses.

    `fresh` holds (meshes, picture of their palette) of every delivered file, `street` the
    meshes that were there before. Call it once, before write() stores the palette."""
    cells = kit.GRID
    corner = lambda uv: int(uv[0] * cells) + int((1 - uv[1]) * cells) * cells
    swatches = lambda meshes: {corner(mesh.uv_layers[0].data[f.loop_start].uv) for mesh in meshes for f in mesh.polygons}
    tables = []
    for meshes, image in fresh:
        wide, high = image.size
        pixels = np.array(image.pixels).reshape(high, wide, 4)
        value = lambda i: "".join("%02X" % round(c * 255) for c in pixels[int((cells - .5 - i // cells) * high / cells), int((i % cells + .5) * wide / cells), :3])
        tables.append({i: value(i) for i in swatches(meshes)})
    needed = sorted({value for table in tables for value in table.values()})
    names = [(name, value.upper()) for name, value in kit.PALETTE.items()]
    known, used = {value for _, value in names}, swatches(street)
    spare = (i for i, (_, value) in enumerate(names) if i not in used and value not in needed)
    added = [value for value in needed if value not in known]
    for value in added:
        names[next(spare)] = (f"own_{value.lower()}", value)
    kit.PALETTE.clear()
    kit.PALETTE.update(names)
    kit.NAMES[:] = kit.PALETTE
    values = [value for _, value in names]
    for (meshes, _), table in zip(fresh, tables):
        for mesh in meshes:
            uv = mesh.uv_layers[0].data
            for f in mesh.polygons:
                old = corner(uv[f.loop_start].uv)
                new = values.index(table[old])
                if new != old:
                    for loop in f.loop_indices:
                        uv[loop].uv = kit.swatch_uv(kit.NAMES[new])
    print("COLOURS", len(added), "new in the palette", flush=True)


def split(mesh, step=.5, longest=.7, least=.08):
    """Cut large faces along a regular grid so that baked light has detail."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    big = lambda f: f.calc_area() > least and max(e.calc_length() for e in f.edges) > longest
    for axis in range(3):
        faces = [f for f in bm.faces if big(f)]
        if not faces:
            break
        spans = [[v.co[axis] for v in f.verts] for f in faces]
        normal = Vector([float(k == axis) for k in range(3)])
        for k in range(math.floor(min(map(min, spans)) / step) + 1, math.ceil(max(map(max, spans)) / step)):
            at = k * step
            crossed = [f for f in bm.faces if big(f) and min(v.co[axis] for v in f.verts) < at - .02 and max(v.co[axis] for v in f.verts) > at + .02]
            if crossed:
                geom = list({x for f in crossed for x in (*f.verts, *f.edges, f)})
                bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=normal * at, plane_no=normal)
    bm.to_mesh(mesh)
    bm.free()


# -- light ----------------------------------------------------------------------
def sky(strength=1.0):
    """An even overcast sky."""
    world = bpy.data.worlds.new("overcast")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (1, 1, 1, 1)
    back.inputs[1].default_value = strength
    scene().world = world


def bake(objects, layer="light"):
    """Light from the sky and the lamps, bounces included, per face corner."""
    sc = scene()
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "METAL"
    sc.cycles.device = "GPU"
    sc.cycles.samples = 128
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = False
    sc.render.bake.target = "VERTEX_COLORS"
    sc.render.bake.use_pass_direct = sc.render.bake.use_pass_indirect = True
    sc.render.bake.use_pass_color = False
    for obj in objects:
        obj.data.color_attributes.active_color = obj.data.color_attributes.new(layer, "FLOAT_COLOR", "CORNER")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.bake(type="DIFFUSE")


def baked(obj, pack, layer="light"):
    raw = np.empty(len(obj.data.loops) * 4, np.float32)
    obj.data.color_attributes[layer].data.foreach_get("color", raw)
    return raw.reshape(-1, 4)[pack["loops"], :3].mean(1)


BURIED = .004


def settle(light, corners):
    """Corners inside other geometry bake black: take their value from the
    visible part of the same surface, and even out the sampling noise."""
    flat = corners.reshape(-1, 3)
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-12
    key = np.hstack([np.round(flat * 500), np.round(np.repeat(normal, 3, 0) * 8)]).astype(np.int32)
    _, spot = np.unique(key, axis=0, return_inverse=True)
    spot = spot.reshape(-1)
    n = spot.max() + 1
    known = light > BURIED
    weight = np.bincount(spot, known, n)
    value = np.bincount(spot, light * known, n) / np.maximum(weight, 1)
    seen = weight > 0
    tri = spot.reshape(-1, 3)

    def around():
        total, count = np.zeros(n), np.zeros(n)
        for a, b in ((0, 1), (1, 2), (2, 0), (1, 0), (2, 1), (0, 2)):
            total += np.bincount(tri[:, a], value[tri[:, b]] * seen[tri[:, b]], n)
            count += np.bincount(tri[:, a], seen[tri[:, b]].astype(float), n)
        return total / np.maximum(count, 1), count > 0

    mean, some = around()
    value = np.where(seen & some, value * .6 + mean * .4, value)
    for _ in range(6):
        mean, some = around()
        fresh = ~seen & some
        value[fresh] = mean[fresh]
        seen |= fresh
    return np.where(seen[spot], value[spot], -1)


def hidden(tree, corners):
    """Triangles that no open space can see, tested with a fan of rays."""
    rng = np.random.default_rng(3)
    fan = rng.normal(size=(22, 3))
    fan /= np.linalg.norm(fan, axis=1, keepdims=True)
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-12
    centre = corners.mean(1) + normal * .003
    out = np.ones(len(corners), bool)
    for i, (c, m) in enumerate(zip(centre, normal)):
        start = Vector(c)
        for ray in fan * np.sign(fan @ m)[:, None]:
            if tree.ray_cast(start, Vector(ray), .8)[0] is None:
                out[i] = False
                break
    return out


def encode(triangles, lights, scales=(1,), unknown=.06, drop=lambda name: True, largest=np.inf):
    """Bytes per corner and light. Square roots keep the dark end smooth; a
    triangle whose bytes are all zero is never seen, and is not drawn.

    `lights` holds one row of corners per light for every entry of `triangles`.
    `drop` tells by name which pieces may lose the triangles that nothing sees:
    from close by, a groove needs the big faces under it. A triangle longer than
    `largest` stays: its middle may be behind a picture, and the rest of it in view."""
    everything = np.concatenate([c for _, c in triangles]).reshape(-1, 3)
    tree = BVHTree.FromPolygons(everything.tolist(), np.arange(len(everything)).reshape(-1, 3).tolist(), all_triangles=True)
    out, dropped = [], 0
    for (name, corners), rows in zip(triangles, lights):
        dark = (np.stack(rows).reshape(len(rows), -1, 3) <= BURIED).all((0, 2))
        gone = np.zeros(len(corners), bool)
        if drop(name):
            gone[dark] = hidden(tree, corners[dark])
            gone &= np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1) < largest
        channels = []
        for light, scale in zip(rows, scales):
            light = settle(light, corners)
            channels.append(np.maximum(1, np.round(np.sqrt(np.clip(np.where(light < 0, unknown, light / scale), 0, 1)) * 255)).astype(np.uint8))
        packed = np.stack(channels, 1).reshape(len(corners), 3, -1)
        packed[gone] = 0
        dropped += gone.sum()
        out.append(packed)
    print("HIDDEN", dropped, "of", len(everything) // 3, flush=True)
    return out


# -- meshes ---------------------------------------------------------------------
def arrays(mesh):
    """Its triangles with their colours, on as few points as they need: a
    delivered model has one per face and corner."""
    mesh.calc_loop_triangles()
    n = len(mesh.loop_triangles)
    pos = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", pos)
    tri, loops, face = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32), np.empty(n, np.int32)
    mesh.loop_triangles.foreach_get("vertices", tri)
    mesh.loop_triangles.foreach_get("loops", loops)
    mesh.loop_triangles.foreach_get("polygon_index", face)
    slot = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", slot)
    uv = np.empty(len(mesh.loops) * 2, np.float32)
    mesh.uv_layers[0].data.foreach_get("uv", uv)
    first = uv.reshape(-1, 2)[loops[::3]]
    swatch = np.floor(first[:, 0] * kit.GRID).astype(int) + np.floor((1 - first[:, 1]) * kit.GRID).astype(int) * kit.GRID
    _, keep, where = np.unique(np.round(pos.reshape(-1, 3) * 1e5), axis=0, return_index=True, return_inverse=True)
    pos, tri = pos.reshape(-1, 3)[keep].reshape(-1), where.reshape(-1)[tri].astype(np.int32)
    return dict(pos=pos, tri=tri, loops=loops, swatch=swatch.astype(np.uint8), slot=slot[face].astype(np.uint8))


def points_of(pack, matrix):
    """The mesh's vertices in the world."""
    world = np.array(matrix)
    return pack["pos"].reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]


def rows_of(matrix):
    """Three rows of a matrix, turned to Y up."""
    return [round(v, 5) for row in (TURN @ matrix)[:3] for v in row]


# -- where a body fits ------------------------------------------------------------
def samples(corners, step):
    """Points on world triangles, spaced at most `step`."""
    edges = np.linalg.norm(corners - np.roll(corners, 1, 1), axis=2).max(1)
    steps = np.maximum(1, np.ceil(edges / step)).astype(int)
    for n in np.unique(steps):
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        keep = i + j <= n
        a, b = i[keep] / n, j[keep] / n
        some = corners[steps == n]
        for part in np.array_split(some, max(1, len(some) * len(a) // 4_000_000)):
            yield (part[:, None, 0] * (1 - a - b)[None, :, None] + part[:, None, 1] * a[None, :, None] + part[:, None, 2] * b[None, :, None]).reshape(-1, 3)


class Walk:
    """One storey's or one flight's grid between two corners: what blocks two body
    heights, the floor, and what a jump makes of every cell.

    `step` gives the height a piece may have and still be walked over, by its
    name. The floor is either measured on the pieces that `ground` names, or given
    by `floor` for every cell; then heights count from it. `loose` is a height
    that may be stepped over in a cell whatever the piece, as on stairs. `walls`
    are rectangles that nobody passes. The file keeps the floor from `base` up, in
    `unit`s."""

    def __init__(self, triangles, low, high, step, ground=lambda name: False, floor=None, walls=(), base=0.0, unit=.002, loose=None):
        self.low, self.high, self.base, self.unit = low, high, base, unit
        nx, ny = (round((high[k] - low[k]) / CELL) for k in (0, 1))
        self.stand, self.crouch = np.zeros((ny, nx), bool), np.zeros((ny, nx), bool)
        xs, ys = np.meshgrid(low[0] + (np.arange(nx) + .5) * CELL, low[1] + (np.arange(ny) + .5) * CELL)
        under = floor(xs, ys) if floor else np.zeros((ny, nx))

        def cells(p):
            ix, iy = np.floor((p[:, 0] - low[0]) / CELL).astype(int), np.floor((p[:, 1] - low[1]) / CELL).astype(int)
            ok = (ix >= 0) & (iy >= 0) & (ix < nx) & (iy < ny)
            return ix[ok], iy[ok], p[ok, 2]

        self.floor = under if floor else self.measured(triangles, ground, cells)
        levels = math.ceil((LEAP * LOW + LIFTS[-1] + TALL) / LOW)
        self.filled = np.zeros((levels, ny, nx), bool)
        for name, corners in triangles:
            least = step(name)
            z0, z1 = corners[:, :, 2].min(1), corners[:, :, 2].max(1)
            for p in samples(corners[(z1 > under.min() + least) & (z0 < self.floor.max() + levels * LOW)], CELL * .5):
                ix, iy, z = cells(p)
                level = np.floor((z - self.floor[iy, ix]) / LOW).astype(int)
                z = z - under[iy, ix]
                over = least if loose is None else np.maximum(least, loose[iy, ix])
                hit = (z > over) & (z < TALL)
                self.stand[iy[hit], ix[hit]] = True
                hit &= z < 1.16
                self.crouch[iy[hit], ix[hit]] = True
                hit = (z > over) & (level < levels)
                self.filled[np.maximum(level[hit], 0), iy[hit], ix[hit]] = True
        for x0, y0, x1, y1 in walls:
            self.shut((xs > x0) & (xs < x1) & (ys > y0) & (ys < y1))

    def shut(self, inside):
        """Nobody passes these cells, at any height."""
        self.stand |= inside
        self.crouch |= inside
        self.filled[:, inside] = True

    def measured(self, triangles, ground, cells):
        found = np.full(self.stand.shape, -.08)
        for name, corners in triangles:
            if ground(name):
                for p in samples(corners[corners[:, :, 2].max(1) < .34], CELL * .5):
                    ix, iy, z = cells(p)
                    np.maximum.at(found, (iy, ix), z)
        under = np.maximum(found, 0)
        for _ in range(3):
            under = (under + sum(np.roll(under, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))) / 5
        return under

    def jumps(self):
        """What lies low in every cell, and how far feet get up there, both over
        the floor: the first gap from below that has room for a body, if a jump
        gets into it. Where there is none, not even who flies may pass."""
        need = math.ceil(TALL / LOW)
        top, roof = np.zeros(self.stand.shape, int), np.full(self.stand.shape, len(self.filled))
        found = np.zeros(self.stand.shape, bool)
        for k, full in enumerate(self.filled):
            over = full & ~found & (k - top >= need)
            roof[over] = k
            found |= over
            top[full & ~found] = k + 1
        lift = np.searchsorted(LIFTS, roof * LOW - TALL, side="right")
        lift[(top > LEAP) | (roof - top < need)] = 0
        return self.under(bridged(np.where(lift, top, 0), lift > 0), lift), lift

    def under(self, top, lift):
        """Low things, no higher than the head has room for."""
        return np.minimum(top, np.floor(np.array((0, *LIFTS))[lift] / LOW).astype(int))

    def filled_up(self, top, lift, good):
        """A hole among low things that is too tight to stand in would hold him for
        good, so its floor is as high as what is around it."""
        hole = (lift > 0) & (measure(good) > RADIUS + .06)
        around, reach = top.copy(), round(RADIUS / CELL)
        for y in range(-reach, reach + 1):
            for x in range(-reach, reach + 1):
                if math.hypot(x, y) * CELL <= RADIUS:
                    around = np.maximum(around, np.roll(top, (y, x), (0, 1)))
        return np.where(hole, self.under(around, lift), top)

    def close(self, *starts, picture=None):
        """Checks that nobody can leave, and closes every room out of reach."""
        tall, (top, lift) = measure(self.stand), self.jumps()
        both = self.reachable(measure(self.crouch) > RADIUS, starts)
        up = self.reachable(tall > RADIUS, starts)
        flown = measure(lift == 0) > RADIUS
        # Whatever is low enough can be crossed; the rest stops him at any height.
        low = measure(self.crouch) > RADIUS
        far = self.reached = self.reachable(low | flown, starts)
        top = self.filled_up(top, lift, low & far)
        if picture:
            shade = np.where(up, 255, np.where(both, 170, np.where(far, 215, np.where(tall < .03, 0, 70)))).astype(np.uint8)[::-1]
            with open(picture, "wb") as f:
                f.write(f"P5 {shade.shape[1]} {shade.shape[0]} 255\n".encode() + shade.tobytes())
        for label, area in (("standing", up), ("crouched", both), ("jumping", far)):
            ys, xs = np.nonzero(area)
            print("REACH", label, round(area.sum() * CELL ** 2, 1), "m2 x", xs.min() * CELL + self.low[0], xs.max() * CELL + self.low[0], "y", ys.min() * CELL + self.low[1], ys.max() * CELL + self.low[1])
            if area[0].any() or area[-1].any() or area[:, 0].any() or area[:, -1].any():
                raise SystemExit("The level leaks: the player can reach the edge of the grid")
        upright = self.reachable((tall > RADIUS) | flown, starts)
        print("ONLY CROUCHED", round((both & (measure(upright) > RADIUS)).sum() * CELL ** 2, 1), "m2")
        # Rooms and gaps out of reach count as solid, so nothing is ever put there.
        beyond = measure(far) > RADIUS + .12
        lift[beyond] = top[beyond] = 0
        return [(measure(self.stand | beyond), .01), (measure(self.crouch | beyond), .01), (self.floor - self.base, self.unit), (lift * (LEAP + 1) + top, 1)]

    def reachable(self, free, starts):
        """Flood fill of the cells where the body fits."""
        seen = np.zeros_like(free)
        for x, y in starts:
            seen[int((y - self.low[1]) / CELL), int((x - self.low[0]) / CELL)] = True
        count = 0
        while seen.sum() != count:
            count = seen.sum()
            for _ in range(24):
                grown = seen.copy()
                grown[1:] |= seen[:-1]
                grown[:-1] |= seen[1:]
                grown[:, 1:] |= seen[:, :-1]
                grown[:, :-1] |= seen[:, 1:]
                seen = grown & free
        return seen

    @property
    def info(self):
        ny, nx = self.stand.shape
        return dict(cell=CELL, x=self.low[0], z=-self.low[1], width=nx, height=ny, radius=RADIUS, base=round(self.base, 5), unit=self.unit)


def bridged(top, free, reach=2):
    """Evens out holes and gaps that a sole does not get into: the neck of a sack,
    the slit between two crates. Walls take no part in it."""
    def around(values, pick):
        for axis in (0, 1):
            values = pick.reduce([np.roll(values, s, axis) for s in range(-reach, reach + 1)])
        return values
    return np.where(free, around(np.where(free, around(top, np.maximum), 99), np.minimum), 0)


def measure(blocked, reach=40):
    """Metres to the nearest blocked cell."""
    far = 1e6
    g = np.where(blocked, 0, far)
    for s in range(1, reach):
        for a in (-1, 1):
            moved = np.roll(blocked, a * s, 0)
            g = np.where(moved, np.minimum(g, s * s), g)
    d = g.copy()
    for s in range(1, reach):
        for a in (-1, 1):
            d = np.minimum(d, np.roll(g, a * s, 1) + s * s)
    return np.sqrt(d) * CELL


# -- files ------------------------------------------------------------------------
def border(rect):
    """Where another level goes on: a line on the floor, for the browser."""
    x0, y0, x1, y1 = rect
    return [round(v, 3) for v in (x0, -y0, x1, -y1)]


def in_bytes(grids):
    """The layers of the walk grids as the file keeps them."""
    return b"".join(np.clip(np.round(grid / unit), 0, 255).astype(np.uint8).tobytes() for grid, unit in grids)


def changes(old, new, bridge=8):
    """What another day has in other cells: runs of a start, a length and the bytes."""
    old, new = (np.frombuffer(raw, np.uint8) for raw in (old, new))
    at = np.nonzero(old != new)[0]
    if not len(at):
        return b""
    ends = np.nonzero(np.diff(at) > bridge)[0]
    return b"".join(np.array((a, b + 1 - a), "<u4").tobytes() + new[a:b + 1].tobytes() for a, b in zip(at[np.r_[0, ends + 1]], at[np.r_[ends, -1]]))


def both_days(first, second):
    """Encoded lights of the same pieces on two days. What is never seen on one of
    them is dark there; only what no day shows is left out."""
    out = []
    for a, b in zip(first, second):
        gone = [(day == 0).all((1, 2)) for day in (a, b)]
        kept = [np.where((mine & ~other)[:, None, None], 1, day).astype(np.uint8) for day, mine, other in ((a, *gone), (b, *gone[::-1]))]
        out.append(kept)
    return out


def write(files, packs, lights, grids, info, more=b""):
    """`files` names the description, the meshes and the walk grids. Written
    aside and swapped at the end: a running page never sees half a level.
    `more` follows the grids."""
    fresh = tempfile.mkdtemp()
    about, meshes, walks = (os.path.join(fresh, name) for name in files)
    with open(meshes, "wb") as f:
        for key, kind in (("pos", np.float32), ("tri", np.uint16), ("swatch", np.uint8), ("slot", np.uint8)):
            for pack in packs:
                f.write(pack[key].astype(kind).tobytes())
        for light in lights:
            f.write(light.tobytes())
    with open(walks, "wb") as f:
        f.write(in_bytes(grids) + more)
    with open(about, "w") as f:
        json.dump(dict(palette=list(kit.PALETTE.values()), meshes=[[len(p["pos"]) // 3, len(p["swatch"])] for p in packs], **info), f, separators=(",", ":"))
    os.makedirs(OUT, exist_ok=True)
    for name in files:
        shutil.move(os.path.join(fresh, name), os.path.join(OUT, name))
    print("TRIANGLES unique", sum(len(p["swatch"]) for p in packs), "placed", sum(len(packs[i["mesh"]]["swatch"]) for i in info["instances"]), "max verts", max(len(p["pos"]) // 3 for p in packs))
    print("WROTE", {name: os.path.getsize(os.path.join(OUT, name)) for name in files})
