"""What every zone of Bogotá outside La Candelaria is built with: the ground from a list
of painted rectangles, pieces and vehicles, the ready houses, the horizon, the walk grids
and the file for the browser. A zone's own script only says what stands where.

Everything is told in metres of the zone's plan, x to the right and z towards the reader
as in the browser, y up. `shift` puts the plan where it lies in the space that all zones
share. Day 23 is the only day.

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import zone                                  # before bake and kit: it sets the size of a cell
    from zone import Floor, Ground, Row, Zone, stand

    here = Zone("plaza", shift=(0, -1000), ground=Ground(
        frame=(-60, -60, 60, 60), walk=(-50, -50, 50, 50),
        paint=[("W", -60, -60, 60, 60), ("R", -5, -60, 5, 60), ("G", 10, 10, 30, 30)]))

    def make():
        here.houses([Row(8, -40, "blanca:pl-casa-1 terracota:pl-tienda verde")])
        stand(plaza.hall(), "hall", 30, -20)                    # its front towards +z
        here.deliver([("taxi", -2, 12, 171, {"taxi_door_left": -52})])

    here.run(make, floors=[Floor(start=(0, 0), walls=[(20, -30, 40, -10)], places={"hall": (30, -8)})],
             marks=dict(start=(0, 0, 45, 0)), views={"arriba": ((0, 150, 1), (0, 0, 0), 40)})

Run: Blender --background --factory-startup --python tools/build_plaza.py -- [look <folder> [view ...] | nobake] [debug <path>]
`look` makes quick pictures without baking, `nobake` writes the level without light, to
check the walk grids, and `debug` draws those grids. A name that starts with `solid_` has
to be walked around; anything else is stepped over up to 34 cm. LEVEL_OUT changes the
folder that the level is written to.
"""
import math
import os
import random
import sys
import time
from dataclasses import dataclass, field

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import bake as baker

baker.CELL = CELL = 1 / 8        # coarser than indoors: a zone is twenty times as large

from bake import Walk, arrays, bake, baked, encode, neutral_materials, own_colours, points_of, rows_of, scene, sky, split, write

import ayuelos
import build_street as street
import casas
import kit
from ayuelos import GRASS, KERB
from build_street import new_piece, pose

UNIT = 1 / 60                    # heights of the floor: road, grass and kerb are whole numbers
HALF = .5                        # metres of one cell of the painting
CHUNK = 28                       # the ground comes in pieces of this size


# -- pieces -----------------------------------------------------------------------------
def at(x, z, turn=0, y=0.0):
    """A spot of the plan. A piece looks towards +z, and `turn` goes against the clock."""
    return pose(x, -z, turn, y)


def stand(part, name, x, z, turn=0, y=0.0, tilt=0):
    """A new piece at its place."""
    return new_piece(part, name, x, -z, turn, y, tilt)


def again(obj, name, x, z, turn=0, y=0.0):
    """The same shape at another place: it costs nothing in the file."""
    new = bpy.data.objects.new(name, obj.data)
    scene().collection.objects.link(new)
    new.matrix_world = at(x, z, turn, y)
    return new


def centred(obj):
    """Its origin in the middle, so that the browser knows where it is."""
    world = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
    middle = Vector(((world.min(0) + world.max(0)) / 2)[:2].tolist() + [0])
    obj.data.transform(Matrix.Translation(-middle) @ obj.matrix_world)
    obj.matrix_world = Matrix.Translation(middle)
    return obj


def door(obj, by, way="turn-y"):
    """Makes a piece move in the browser: `by` degrees about its origin, or metres for the
    ways slide-x and slide-y. Its name goes into `doors` of the level in levels.ts."""
    obj["move"], obj["by"] = way, math.radians(by) if way.startswith("turn") else by
    return obj


# -- ground -----------------------------------------------------------------------------
HEIGHT = dict(R=0.0, W=KERB, A=KERB, X=KERB, P=KERB, G=GRASS, S=GRASS, E=KERB, C=GRASS)
SHADES = {
    "R": (("asphalt", "joint"), (14, 1)), "A": (("asphalt", "joint"), (10, 1)), "W": (("slab_a", "slab_b", "slab_c"), (3, 2, 1)), "P": (("slab_c", "slab_a"), (3, 1)),
    "G": (("hill_a", "hill_b", "leaf_dk"), (8, 3, 1)), "S": (("cover", "cover_dk"), (3, 1)), "E": (("adobe_dk", "wool", "adobe"), (4, 1, 1)),
}
KINDS = {"R": 1, "W": 3, "A": 3, "P": 3, "X": 3, "G": 4, "S": 4, "E": 4}     # for the wheels: 1 road, 2 kerb, 3 hard, 4 soft
NAMES = {"R": "road", "A": "road_park", "W": "pavement", "P": "pavement_path", "G": "pavement_grass", "S": "pavement_sand", "E": "pavement_earth"}


@dataclass
class Ground:
    """Rectangles (kind, x0, z0, x1, z1) painted one over the other. R road, W pavement,
    A asphalt as high as the pavement, G grass, P path, S sand, E earth, X nothing of it is
    seen, C a hole for a piece of its own, like a canal. More kinds come with `heights`,
    `shades` and `names`."""
    frame: tuple                 # what is painted: x0, z0, x1, z1
    walk: tuple                  # where one can walk at most
    paint: list
    heights: dict = field(default_factory=dict)
    shades: dict = field(default_factory=dict)
    names: dict = field(default_factory=dict)
    relief: object = None        # relief(xs, zs, height): the height where a hole has a floor
    around: tuple = (6, 14, 4, 6)  # metres beyond `walk` that still get fine ground

    def __post_init__(self):
        self.heights, self.shades, self.names = {**HEIGHT, **self.heights}, {**SHADES, **self.shades}, {**NAMES, **self.names}
        x0, z0, x1, z1 = self.frame
        self.grid = np.full((round((z1 - z0) / HALF), round((x1 - x0) / HALF)), "W")
        for kind, a0, b0, a1, b1 in self.paint:
            a, b, c, d = (max(0, round((v - o) / HALF)) for v, o in ((a0, x0), (a1, x0), (b0, z0), (b1, z0)))
            self.grid[c:d, a:b] = kind
        self.near = np.zeros_like(self.grid, bool)

    def fine_under(self, objects):
        """Smaller tiles around whatever leaves a dark edge on them."""
        x, z = self.frame[:2]
        for obj in objects:
            corners = np.array([obj.matrix_world @ Vector(c) for c in obj.bound_box])
            (x0, y0), (x1, y1) = corners.min(0)[:2] - .4, corners.max(0)[:2] + .4
            if corners[:, 2].min() < .6 and (x1 - x0) * (y1 - y0) < 240:
                i0, i1, j0, j1 = (max(0, int(v / HALF)) for v in (x0 - x, x1 - x + HALF, -y1 - z, -y0 - z + HALF))
                self.near[j0:j1, i0:i1] = True

    def lay(self):
        """The ground in tiles of a metre, with kerb stones along every road."""
        grid, near, (PX0, PZ0, _, _), (X0, Z0, X1, Z1) = self.grid, self.near, self.frame, self.walk
        rng, rows, cols = random.Random(8), *grid.shape
        parts, wide = {}, round(CHUNK / HALF)
        left, above, right, below = self.around

        def tile(i, j, n):
            kind = grid[j, i]
            colors, weights = self.shades[kind]
            x, y, z = PX0 + i * HALF, -(PZ0 + j * HALF), self.heights[kind]
            part = parts.setdefault((kind, i // wide, j // wide), kit.Part())
            s = n * HALF
            part.face([(x, y - s, z), (x + s, y - s, z), (x + s, y, z), (x, y, z)], rng.choices(colors, weights)[0])

        for j in range(0, rows, 2):
            for i in range(0, cols, 2):
                block = grid[j:j + 2, i:i + 2]
                outside = not (X0 - left <= PX0 + i * HALF <= X1 + right and Z0 - above <= PZ0 + j * HALF <= Z1 + below)
                if (block == block[0, 0]).all() and (outside or not near[j:j + 2, i:i + 2].any()):
                    if block[0, 0] not in "XC":
                        tile(i, j, 2)
                else:
                    for b in (j, j + 1):
                        for a in (i, i + 1):
                            if grid[b, a] not in "XC":
                                tile(a, b, 1)
        piece = lambda p: parts.setdefault(("K", int((p.x - PX0) / CHUNK), int((-p.y - PZ0) / CHUNK)), kit.Part())
        # Kerb stones wherever a road meets something higher, a stone every metre and a half.
        low = grid == "R"
        for axis in (0, 1):
            for side in (0, 1):
                a, b = (low[:-1], low[1:]) if axis == 0 else (low[:, :-1], low[:, 1:])
                edge = a & ~b if side == 0 else ~a & b
                lines = edge if axis == 0 else edge.T
                for k in np.nonzero(lines.any(1))[0]:
                    on = np.nonzero(lines[k])[0]
                    for run in np.split(on, np.nonzero(np.diff(on) > 1)[0] + 1):
                        start, stop = run[0], run[-1] + 1
                        along0, along1 = start * HALF, stop * HALF
                        across = (k + 1) * HALF
                        if axis == 0:              # an edge along x, at some z
                            p, q = (PX0 + along0, -(PZ0 + across)), (PX0 + along1, -(PZ0 + across))
                            p, q = (q, p) if side == 0 else (p, q)
                        else:                      # an edge along z, at some x
                            p, q = (PX0 + across, -(PZ0 + along0)), (PX0 + across, -(PZ0 + along1))
                            p, q = (p, q) if side == 0 else (q, p)
                        pieces = max(1, round((stop - start) * HALF / 24))
                        for n in range(pieces):
                            u, v = Vector(p).lerp(Vector(q), n / pieces), Vector(p).lerp(Vector(q), (n + 1) / pieces)
                            ayuelos.kerb(piece(u), u.x, u.y, v.x, v.y)
        # And a low edge between grass and paving.
        tall = np.vectorize(self.heights.get)(grid)
        for axis in (0, 1):
            a, b = (tall[:-1], tall[1:]) if axis == 0 else (tall[:, :-1], tall[:, 1:])
            c, d = (low[:-1], low[1:]) if axis == 0 else (low[:, :-1], low[:, 1:])
            for j, i in zip(*np.nonzero((np.abs(a - b) > .01) & ~c & ~d)):
                up, down = max(a[j, i], b[j, i]), min(a[j, i], b[j, i])
                if axis == 0:
                    p, q = Vector((PX0 + i * HALF, -(PZ0 + (j + 1) * HALF), 0)), Vector((PX0 + (i + 1) * HALF, -(PZ0 + (j + 1) * HALF), 0))
                else:
                    p, q = Vector((PX0 + (i + 1) * HALF, -(PZ0 + (j + 1) * HALF), 0)), Vector((PX0 + (i + 1) * HALF, -(PZ0 + j * HALF), 0))
                p, q = (p, q) if a[j, i] > b[j, i] else (q, p)
                piece(p).face([p + Vector((0, 0, down - .02)), q + Vector((0, 0, down - .02)), q + Vector((0, 0, up)), p + Vector((0, 0, up))], "slab_b")
        for (kind, i, j), part in parts.items():
            centred(part.finish(f"{self.names.get(kind, 'pavement_kerb')}_{i}_{j}"))

    def height(self, xs, zs):
        """Height of the ground at any spots, given as arrays."""
        table, (x, z, _, _) = np.vectorize(self.heights.get)(self.grid).astype(float), self.frame
        i, j = np.clip(((xs - x) / HALF).astype(int), 0, self.grid.shape[1] - 1), np.clip(((zs - z) / HALF).astype(int), 0, self.grid.shape[0] - 1)
        tall = table[j, i]
        for _ in range(2):                       # a foot does not feel a kerb as an edge
            tall = (tall + sum(np.roll(tall, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))) / 5
        return self.relief(xs, zs, tall) if self.relief else tall

    def kinds(self, xs, zs):
        """What it is made of, a number of KINDS for every spot, and 2 along a kerb."""
        (x, z, _, _), table = self.frame, np.vectorize(lambda k: KINDS.get(k, 0))(self.grid)
        i, j = np.clip(((xs - x) / HALF).astype(int), 0, self.grid.shape[1] - 1), np.clip(((zs - z) / HALF).astype(int), 0, self.grid.shape[0] - 1)
        return kerbed(table[j, i])

    def under(self, x, z):
        """The same for one spot."""
        return float(self.height(np.array([[x]]), np.array([[z]]))[0, 0])


def kerbed(kinds):
    """Marks as a kerb whatever lies beside the road, a cell wide."""
    road = kinds == 1
    beside = np.logical_or.reduce([np.roll(road, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))])
    return np.where(beside & ~road & (kinds > 0), 2, kinds).astype(np.uint8)


# -- where one can go -----------------------------------------------------------------------
@dataclass
class Floor:
    """A walk grid. The first one of a zone is its ground and needs no size nor height; the
    others lie over it, like a bridge or an upper floor, or inside a building. A long zone
    has its ground in several: give each its `area`, at least 3 m beyond what it `own`s.
    Rectangles are (x0, z0, x1, z1)."""
    start: tuple                 # a spot, or a list, from which all the rest is reached
    walls: list = ()             # what nobody passes, besides the pieces
    places: dict = field(default_factory=dict)  # name: (x, z), to check that one gets there
    name: str = ""
    area: tuple = None           # its size
    height: object = None        # height(xs, zs) of its floor
    own: tuple = None            # where it answers; for its whole size if it does not say
    tall: tuple = None           # for feet between these two heights
    base: float = -93 / 60       # the lowest that its floor can be
    loose: object = None         # loose(xs, zs): where one steps over 30 cm, as on stairs
    shut: object = None          # shut(xs, zs): where nobody goes, if rectangles do not do
    cell: float = CELL           # edge of its cells
    kinds: bool = False          # whether it says what the ground is made of (Ground.kinds)


# -- houses -----------------------------------------------------------------------------
@dataclass
class Row:
    """Houses side by side. x, z is where it begins, at the front and on the left of whoever
    looks at it; `turn` as in at(). `names` are looks of build_street.py, or of `shops`,
    and with `look:key` one can go in; the others are boarded. A model has no side walls:
    `ends` says at which ends of the row, left and right, one is to be built."""
    x: float
    z: float
    names: str
    turn: int = 0
    ends: tuple = (True, True)

    def places(self):
        x = 0
        for name in self.names.split():
            look, _, key = name.partition(":")
            half = street.sizes(street.LOOKS.get(look, (look,))[0])[0]
            spot = (at(self.x, self.z, self.turn) @ Vector((x + half, street.DEPTH, 0)))
            yield look, key, (spot.x, spot.y, self.turn)
            x += half * 2
        self.long = x


def bake_together(objects):
    """What bake() does, on one mesh with everything in it: Blender takes about a second
    for every object, whatever its size, and a zone has a thousand. Every object gets its
    own corners back. Faces stay as flat or as smooth as they were, and what is mirrored
    does not turn inside out."""
    def get(items, what, count, kind=np.int32):
        out = np.empty(count, kind)
        items.foreach_get(what, out)
        return out

    materials, points, corners, starts, slots, flat, uvs, orders = {}, [], [], [], [], [], [], []
    base = first = 0
    for obj in objects:
        mesh, world = obj.data, np.array(obj.matrix_world)
        nv, nl, nf = len(mesh.vertices), len(mesh.loops), len(mesh.polygons)
        start, order = get(mesh.polygons, "loop_start", nf), np.arange(nl)
        if np.linalg.det(world[:3, :3]) < 0:                 # its faces go round the other way
            sides = get(mesh.polygons, "loop_total", nf)
            order = 2 * np.repeat(start, sides) + np.repeat(sides, sides) - 1 - order
        table = np.array([materials.setdefault(m, len(materials)) for m in mesh.materials] or [0])
        points.append(get(mesh.vertices, "co", nv * 3, np.float32).reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
        corners.append(get(mesh.loops, "vertex_index", nl)[order] + base)
        starts.append(start + first)
        slots.append(table[get(mesh.polygons, "material_index", nf)])
        # An imported model says that its faces are smooth, and has flat normals of its own.
        bent = get(mesh.corner_normals, "vector", nl * 3, np.float32).reshape(-1, 3) - np.repeat(get(mesh.polygon_normals, "vector", nf * 3, np.float32).reshape(-1, 3), get(mesh.polygons, "loop_total", nf), 0)
        flat.append(np.maximum.reduceat(np.abs(bent).max(1), start) < .02)
        uvs.append(get(mesh.uv_layers[0].data, "uv", nl * 2, np.float32).reshape(-1, 2)[order])
        orders.append(order + first)
        base, first = base + nv, first + nl
        obj.hide_render = True
    whole = bpy.data.meshes.new("together")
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
    one = bpy.data.objects.new("together", whole)
    scene().collection.objects.link(one)
    bake([one])
    light = get(whole.color_attributes["light"].data, "color", first * 4, np.float32).reshape(-1, 4)
    for obj, order in zip(objects, orders):
        mine = np.empty((len(order), 4), np.float32)
        mine[order - order.min()] = light[order.min():order.min() + len(order)]
        obj.data.color_attributes.new("light", "FLOAT_COLOR", "CORNER").data.foreach_set("color", mine.ravel())
    bpy.data.objects.remove(one)
    bpy.data.meshes.remove(whole)


def split_tall(mesh, above, step=4.0):
    """Like split(), in metres below a height and in steps of several metres over it."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for each, keep in ((step, lambda f: True), (1.0, lambda f: max(v.co.z for v in f.verts) < above + .01)):
        big = lambda f: keep(f) and f.calc_area() > .3 * each and max(e.calc_length() for e in f.edges) > 1.5 * each ** .8
        for axis in range(3):
            faces = [f for f in bm.faces if big(f)]
            if not faces:
                continue
            spans = [v.co[axis] for f in faces for v in f.verts]
            normal = Vector([float(k == axis) for k in range(3)])
            for k in range(math.floor(min(spans) / each) + 1, math.ceil(max(spans) / each)):
                at = k * each
                crossed = [f for f in bm.faces if big(f) and min(v.co[axis] for v in f.verts) < at - .02 and max(v.co[axis] for v in f.verts) > at + .02]
                if crossed:
                    geom = list({x for f in crossed for x in (*f.verts, *f.edges, f)})
                    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=normal * at, plane_no=normal)
    bm.to_mesh(mesh)
    bm.free()


class Zone:
    def __init__(self, name, shift, ground, spare=(), tall=None):
        """`tall`: from how many metres up walls are cut coarsely for the light, which
        hardly changes there; a zone with towers saves most of their triangles with 8.
        `spare`: how the names of walls begin that have windows or signs of their own
        close before them. Without it holes appear beside those (see bake.encode)."""
        self.name, self.shift, self.ground, self.spare, self.tall = name, shift, ground, ("block", "ayuelos", *spare), tall
        self.homes, self.unseen, self.inside, self.shut, self.doors, self.fresh = [], [], [], [], {}, []

    # What a zone's make() calls, besides stand() and again().
    def houses(self, rows, shops=None, walls=("wall_ochre_dk", "tile_b", "wall_white_dk")):
        """Rows of the houses of La Candelaria, whose rooms are baked already. Call it once.
        `shops`: look: (its sign, the colours that differ from the tienda's)."""
        paints = casas.LAYOUTS["casa_terracota"]["colors"]
        for look, (words, colors) in (shops or {}).items():
            street.LOOKS[look] = ("terracota", street.painted(paints, dict(paints, **colors)))
            street.SIGNS[look] = (words, .10, 3.02)
        before = set(scene().objects)
        street.rows = lambda: (place for row in rows for place in row.places())
        self.homes, self.unseen, self.inside, self.shut, self.doors = street.build_houses()
        placed = [o for o in scene().objects if o not in before and o.type == "MESH" and o.name.endswith(("_roof", "_front"))]
        for obj in scene().objects:                  # there is no other day here
            if "day" in obj:
                del obj["day"]
        self.gables(rows, placed, walls)

    def gables(self, rows, placed, walls):
        """Party walls where a row of houses ends: the models have none, for in La Candelaria
        there is always a neighbour. Each one follows the roof beside it, a little higher."""
        bpy.context.view_layer.update()
        corners, faces = [], []
        for obj in placed:
            start = len(corners)
            corners += [obj.matrix_world @ v.co for v in obj.data.vertices]
            faces += [[start + i for i in f.vertices] for f in obj.data.polygons]
        tree = BVHTree.FromPolygons(corners, faces)
        ends = [(row, x, side) for row in rows for x, side, wanted in ((0, -1, row.ends[0]), (row.long, 1, row.ends[1])) if wanted]
        for n, (row, x, side) in enumerate(ends):
            place, back, top = at(row.x, row.z, row.turn), 2 * street.DEPTH, []
            for k in range(13):
                y = back * k / 12
                hits = [tree.ray_cast(place @ Vector((x - side * d, y, 20)), Vector((0, 0, -1)))[0] for d in (.12, .3, .5)]
                top.append((y, max((hit.z for hit in hits if hit), default=0) + .14))
            while top[-1][1] < 2:
                top.pop()
            part, color = kit.Part(), walls[n % len(walls)]
            a, b = sorted((x - side * .04, x + side * .22))
            for (y0, z0), (y1, z1) in zip(top, top[1:]):
                part.face([(b, y0, 0), (b, y1, 0), (b, y1, z1), (b, y0, z0)], color)
                part.face([(a, y1, 0), (a, y0, 0), (a, y0, z0), (a, y1, z1)], color)
                part.face([(a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1)], "stone")
            (y0, z0), (y1, z1) = top[0], top[-1]
            part.face([(a, y0, 0), (b, y0, 0), (b, y0, z0), (a, y0, z0)], color)
            part.face([(b, y1, 0), (a, y1, 0), (a, y1, z1), (b, y1, z1)], color)
            part.box((.05, y1 - y0, .75), (x + side * .235, (y0 + y1) / 2, .375), "zocalo_grey")
            part.finish(f"solid_wall_gable_{n}").matrix_world = place

    def deliver(self, vehicles, pieces=(), floor=None):
        """Models of art/models. A vehicle is (file, x, z, turn, what stands open), a piece
        (file, node, x, z, turn, y). `floor(x, z)` is what a vehicle stands on; the ground,
        if it is not given. Call it once, after all that is stood by hand."""
        floor = floor or self.ground.under
        entries = [dict(file=f, node=f, x=x, y=-z, z=floor(x, z), turn=turn, open=how, label=f"solid_{f}_{n}", solid=True) for n, (f, x, z, turn, how) in enumerate(vehicles)]
        entries += [dict(file=f, node=node, x=x, y=-z, z=y, turn=turn, label=f"solid_{'pole_' if f == 'paradero' else ''}{node}_{n}", solid=True) for n, (f, node, x, z, turn, y) in enumerate(pieces)]
        neutral_materials()
        files = {f: street.delivered(f) for f in sorted({e["file"] for e in entries})}
        for e in entries:
            street.put(e, files[e["file"]][0])
        bpy.context.view_layer.update()
        self.fresh = [({mesh for mesh, _, _ in parts.values() if mesh}, image) for parts, image in files.values()]

    def horizon(self, east=45, seed=2):
        """The hills over the city to the east, and roofs in between. Only their outline
        shows. `east` is where the hills are, in degrees from +x of the plan towards -z."""
        x0, z0, x1, z1 = self.ground.walk
        rng, part = random.Random(seed), kit.Part()
        middle = Vector(((x0 + x1) / 2, -(z0 + z1) / 2, 0))
        way, ridge = math.radians(east), []
        for k in range(41):
            a = way + math.radians(-62 + 124 * k / 40)
            tall = 62 + 26 * math.sin(k * .55) + 13 * math.sin(k * 1.7 + 1) + rng.uniform(-5, 5)
            ridge.append((middle + Vector((900 * math.cos(a), 900 * math.sin(a), 0)), tall * math.sin(math.pi * (k + 1.5) / 43) ** .5))
        for (p, h), (q, g) in zip(ridge, ridge[1:]):
            part.face([(q.x, q.y, -5), (p.x, p.y, -5), (p.x, p.y, h), (q.x, q.y, g)], "hill_b")
        part.finish("far_hills")
        part, reach = kit.Part(), max(x1 - x0, z1 - z0) / 2 + 95
        for k in range(64):
            a, far = math.tau * k / 64 + rng.uniform(-.03, .03), rng.uniform(reach, reach + 90)
            wide, tall = rng.uniform(10, 24), rng.choice((9, 12, 15, 18, 24, 33))
            part.box((wide, wide * .7, tall), (middle.x + far * math.cos(a), middle.y + far * math.sin(a), tall / 2 - 2), "tile_d", turn=Matrix.Rotation(a, 3, "Z"))
        part.finish("far_roofs")
        earth, far = kit.Part(), 550
        earth.face([middle + Vector((x * far, y * far, -1.9)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "asphalt")
        earth.finish("earth")

    # From the scene to the files.
    def walks(self, triangles, moving, floors, debug):
        """The layers of the walk grids and what the browser has to know about them."""
        step = lambda name: .02 if name.removeprefix("x_").startswith("solid_") else .34
        solid = [(name, corners) for name, corners in triangles if name not in moving and not name.startswith(("paper_", "marks_"))]
        rooms = [(name, corners) for name, corners, day in self.inside if day in (None, 23)]
        layers, about, made = [], [], []
        for n, floor in enumerate(floors):
            baker.CELL = cell = floor.cell
            walls = [(a0, -b1, a1, -b0) for a0, b0, a1, b1 in floor.walls]
            height, pieces = floor.height or self.ground.height, solid
            if floor.area is None:
                a0, b0, a1, b1 = self.ground.walk
                low, high = Vector((a0 - 3, -b1 - 4)), Vector((a1 + 3, -b0 + 4))
                walls += [(-9999, -9999, a0 + .1, 9999), (a1 + .1, -9999, 9999, 9999), (-9999, -b0 + .6, 9999, 9999), (-9999, -9999, 9999, -b1 - .1), *self.shut]
                pieces = solid + rooms
            else:
                a0, b0, a1, b1 = floor.area
                low, high = Vector((a0, -b1)), Vector((a1, -b0))
                # Only what is near, and not what lies below an upper floor.
                pieces = [(name, corners) for name, corners in solid if corners[:, :, 2].max() > floor.base - .3 and corners[:, :, 0].max() > low.x and corners[:, :, 0].min() < high.x and corners[:, :, 1].max() > low.y and corners[:, :, 1].min() < high.y]
            xs, ys = np.meshgrid(np.arange(low.x + cell / 2, high.x, cell), np.arange(low.y + cell / 2, high.y, cell))
            loose = np.where(floor.loose(xs, -ys), .30, 0) if floor.loose else None
            walk = Walk(pieces, low, high, step, floor=lambda xs, ys: height(xs, -ys), walls=walls, base=floor.base, unit=UNIT, loose=loose)
            if floor.shut:
                walk.shut(floor.shut(xs, -ys)[:walk.stand.shape[0], :walk.stand.shape[1]])
            name, starts = floor.name or "ground", floor.start if isinstance(floor.start, list) else [floor.start]
            layers += walk.close(*((x, -z) for x, z in starts), picture=debug and f"{debug}_{name}.pgm")
            got = lambda x, y: walk.reached[int((y - low.y) / cell), int((x - low.x) / cell)]
            if n == 0 and self.doors:
                print("DOORS", len(self.doors), "nobody gets to", [key for key, (x, y) in self.doors.items() if not got(x, y)], flush=True)
            print("PLACES", name, len(floor.places), "not reached", [key for key, (x, z) in floor.places.items() if not got(x, -z)], flush=True)
            own = floor.own or (low.x, -high.y, high.x, -low.y)
            info = dict(**walk.info, name=self.name + (f"_{floor.name}" if floor.name else ""), own=[round(v + self.shift[k % 2], 3) for k, v in enumerate(own)])
            info["x"], info["z"] = info["x"] + self.shift[0], info["z"] + self.shift[1]
            if floor.tall:
                info["tall"] = list(floor.tall)
            elif floor.kinds:
                made.append((info, self.ground.kinds(xs, -ys)[:walk.stand.shape[0], :walk.stand.shape[1]]))
            about.append(info)
        baker.CELL = CELL
        # What the ground is made of goes after all the grids, a byte for every cell.
        at, more = len(baker.in_bytes(layers)), b""
        for info, kinds in made:
            info["kinds"] = at + len(more)
            more += kinds.tobytes()
        return layers, about, more

    def look(self, folder, views, wanted):
        """Quick pictures in plain daylight, before anything is baked."""
        kit.stage()
        bpy.data.objects.remove(bpy.data.objects["stage_ground"])
        # The palette has changed since its picture was made: the models brought colours.
        # Only in memory, because the picture on disk belongs to all the models.
        picture, cells = bpy.data.images["zompol_palette"], kit.GRID
        side = picture.size[0] // cells
        table = np.ones((cells * cells, 4), np.float32)
        for i, value in enumerate(kit.PALETTE.values()):
            table[i, :3] = kit.hex_rgb(value)
        rows = table.reshape(cells, cells, 4)[::-1]
        picture.pixels.foreach_set(rows.repeat(side, 0).repeat(side, 1).ravel())
        picture.update()
        for name in wanted or views:
            (x, z, y), (tx, tz, ty), lens = views[name]
            kit.shoot(os.path.join(folder, f"{name}.png"), (x, -z, y), (tx, -tz, ty), lens, size=(1000, 562), samples=12)

    def run(self, make, floors, marks, views=None, plain=(), horizon=None, more=None):
        """Builds the zone, and does what the command line says. `marks`: (x, y, z, yaw).
        `views`: (x, z, y) of the eye, the same of what it looks at, and the lens. `plain`:
        how the names begin of pieces that need no finer ground under them. `horizon`: what
        draws the horizon instead of horizon(); its names begin with far_. `more`: what else
        goes into the description of the level."""
        t, args, shift = time.time(), kit.args(), self.shift
        kit.reset()
        ayuelos.letters()
        kit.materials()
        make()
        neutral_materials()
        bpy.context.view_layer.update()
        print("SET", round(time.time() - t, 1), "s", flush=True)
        unseen = set(self.unseen)
        self.ground.fine_under([o for o in scene().objects if o.type == "MESH" and o not in unseen and not o.name.startswith(
            ("tufts", "marks", "solid_pole", "solid_wall", "solid_sheets", "solid_fence", "solid_tree", "block", "paper", *plain))])
        self.ground.lay()
        (horizon or self.horizon)()
        # Last of all, because it gives away the colours that nothing has used.
        theirs = {mesh for meshes, _ in self.fresh for mesh in meshes}
        own_colours(self.fresh, {o.data for o in scene().objects if o.type == "MESH"} - theirs)
        bpy.context.view_layer.update()
        if args and args[0] == "look":
            return self.look(args[1], views, args[2:])

        objects = [o for o in scene().objects if o.type == "MESH" and o not in unseen]
        distant = lambda o: o.name.startswith(("far_hills", "far_roofs", "far_city"))
        firsts = {}
        for obj in objects:
            firsts.setdefault(obj.data, obj)
        for mesh, obj in firsts.items():
            if not distant(obj) and obj.name != "earth" and not obj.name.startswith(("road", "pavement", "marks")):
                if self.tall and max((v.co.z for v in mesh.vertices), default=0) > self.tall + 4:
                    split_tall(mesh, self.tall)
                else:
                    split(mesh, 1.0, 1.5, .3)
        lit = [o for o in objects if not distant(o) and o.name != "earth"]
        base, order = {o: o.data for o in objects}, {mesh: i for i, mesh in enumerate(firsts)}
        packs = [arrays(mesh) for mesh in firsts]
        print("ASSEMBLED", len(objects), "objects", len(firsts), "meshes", sum(len(packs[order[base[o]]]["swatch"]) for o in objects), "triangles", round(time.time() - t, 1), "s", flush=True)
        cooked = "nobake" not in args
        if cooked:
            for obj in lit:
                obj.data = obj.data.copy()
            sky()
            bake_together(lit)
            print("BAKED", round(time.time() - t, 1), "s", flush=True)
        far_away = Matrix.Translation((shift[0], -shift[1], 0))
        instances, lamps, pieces, moving = [], [], [], set()
        for obj in objects:
            k = order[base[obj]]
            pack = packs[k]
            points = points_of(pack, obj.matrix_world)
            entry = dict(mesh=k, name=obj.name, matrix=rows_of(far_away @ obj.matrix_world))
            if "move" in obj:
                entry["move"] = [obj["move"], round(obj["by"], 4)]
                moving.add(obj.name)
            if distant(obj):
                entry["far"] = True
            elif obj.name != "earth":
                pieces.append((entry, obj.name, points[pack["tri"].reshape(-1, 3)], baked(obj, pack) if cooked else np.ones(len(pack["tri"]))))
            glow = np.unique(pack["tri"].reshape(-1, 3)[pack["slot"] == 2])
            if "lamp" in obj.name and len(glow):
                x, y, z = points[glow].mean(0)
                entry["lamp"] = len(lamps)
                lamps.append([round(float(v), 3) for v in (x + shift[0], z, shift[1] - y)])
            instances.append(entry)
        triangles = [(name, corners) for _, name, corners, _ in pieces]
        lights = encode(triangles, [[light] for *_, light in pieces], drop=lambda name: not name.startswith(self.spare), largest=.15)
        layers, about, kinds = self.walks(triangles, moving, floors, args[args.index("debug") + 1] if "debug" in args else None)
        for home in self.homes:
            home["x"], home["z"] = round(home["x"] + shift[0], 3), round(home["z"] + shift[1], 3)
        spots = {name: [round(x + shift[0], 3), y, round(z + shift[1], 3), round(yaw, 4)] for name, (x, y, z, yaw) in marks.items()}
        info = dict(instances=instances, lamps=lamps, marks=spots, walk=about, **({"houses": self.homes} if self.homes else {}), **(more or {}))
        write(tuple(f"{self.name}.{end}" for end in ("json", "bin", "walk.bin")), packs, lights, layers, info, kinds)
        print("DONE", round(time.time() - t, 1), "s")
