"""What the two halves of El Centro are built with: the ground of a plan by centro_plano.py for
the walk grids, a flat over the shops, doors, pieces at many spots, places for what is found,
weak lamps for the bake and room in the palette.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

import centro
import centro_plano as plano
import kit
import zone
from bake import scene
from centro import FIRST, KERB
from zone import Floor, Ground, door
from zone_put import again, at, stand


def ground_at(x, z):
    return plano.high(str(plano.kinds([x], [z])[0]))


class Streets(Ground):
    """What centro_plano.py paints and `lay(near)` lays. `homes` have stairs up from it, and
    `more(xs, zs)` says where a floor is higher."""

    def __init__(self, frame, walk, lay, homes=(), over=2.3, more=None):
        self.make, self.homes, self.over, self.more = lay, homes, over, more
        super().__init__(frame=frame, walk=walk, paint=[])

    def __post_init__(self):
        x0, z0, x1, z1 = self.frame
        xs, zs = np.meshgrid(np.arange(x0 + zone.HALF / 2, x1, zone.HALF), np.arange(z0 + zone.HALF / 2, z1, zone.HALF))
        self.grid, self.rects = plano.kinds(xs, zs), []

    def fine_under(self, objects):
        for obj in objects:
            corners = np.array([obj.matrix_world @ Vector(c) for c in obj.bound_box])
            (x0, y0, low), (x1, y1, _) = corners.min(0), corners.max(0)
            if low < .6 and (x1 - x0) * (y1 - y0) < 160:
                self.rects.append((x0 - .3, -y1 - .3, x1 + .3, -y0 + .3))
        for outline in plano.BUILT:              # and along the fronts, where the light of the sky fades
            for (ax, az), (bx, bz) in zip(outline, outline[1:] + outline[:1]):
                n = max(1, round(math.dist((ax, az), (bx, bz)) / 2))
                for k in range(n + 1):
                    x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
                    self.rects.append((x - 1.2, z - 1.2, x + 1.2, z + 1.2))

    def lay(self):
        x0, z0, x1, z1 = self.walk
        self.make([r for r in self.rects if r[2] > x0 and r[0] < x1 and r[3] > z0 and r[1] < z1])

    def height(self, xs, zs):
        tall = np.vectorize(plano.high)(plano.kinds(xs, zs)).astype(float)
        for _ in range(2):                       # a foot does not feel a kerb as an edge
            tall = (tall + sum(np.roll(tall, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))) / 5
        if self.more:
            tall = np.maximum(tall, self.more(xs, zs))
        for home in self.homes:
            tall = np.where(home.on_stairs(xs, zs), np.minimum(home.climb(xs, zs), self.over + .4), tall)
        return tall

    def under(self, x, z):
        return ground_at(x, z)


class Home:
    """A flat of the tower at the end of some stairs: where the front of its house stands, which
    way it turns and how the model lies in there."""

    def __init__(self, x, z, turn, stairs, inner):
        self.stairs, self.place = stairs, at(x, z, turn)
        self.flat, self.back = self.place @ inner, self.place.inverted()

    def local(self, xs, zs):
        m = self.back
        return m[0][0] * xs + m[0][1] * -zs + m[0][3], m[1][0] * xs + m[1][1] * -zs + m[1][3]

    def on_stairs(self, xs, zs):
        u, v = self.local(xs, zs)
        s = self.stairs
        return (u > s.x0) & (u < s.x1) & (v > s.yb - .14) & (v < s.back)

    def climb(self, xs, zs):
        u, v = self.local(xs, zs)
        s, half = self.stairs, KERB + 1.8
        lower, upper = KERB + 1.8 * np.clip((v - s.yb + .14) / s.GO, 0, 1), FIRST - 1.8 * np.clip((v - s.yb) / s.GO, 0, 1)
        mine = (u > s.low[0] - .05) & (u < s.low[1] + .05)
        return np.where(v > s.yb + s.GO, half, np.where(mine, lower, upper))

    def spot(self, u, v):
        p = self.place @ Vector((u, v, 0))
        return p.x, -p.y

    def rect(self, u0, v0, u1, v1):
        (a, b), (c, d) = self.spot(u0, v0), self.spot(u1, v1)
        return min(a, c), min(b, d), max(a, c), max(b, d)


def hang(name, place, u0, u1, tall, look, deep=.12, mirrored=False):
    """A door leaf in an opening of a wall, that opens into the house."""
    leaf = stand(centro.leaf(u1 - u0 - .01, tall - .02, **look), f"door_{name}")
    leaf.matrix_world = place @ Matrix.Translation((u1 if mirrored else u0, deep, KERB + .008)) @ Matrix.Rotation(math.pi if mirrored else 0, 4, "Z")
    door(leaf, -87 if mirrored else 87)


def spread(name, make, spots, solid=True):
    """One piece at all its spots: (x, z, turn) or (x, z, turn, height over the ground)."""
    first = None
    for n, (x, z, *more) in enumerate(spots):
        turn, up = (*more, 0, 0)[:2] if more else (0, 0)
        y, label = ground_at(x, z) + up, f"{'solid_' if solid else ''}{name}_{n}"
        first = again(first, label, x, z, turn, y) if first else stand(make(), label, x, z, turn, y)
    return first


def laid(part):
    """The same piece lying on its side."""
    for v in part.bm.verts:
        v.co = Vector((v.co.x, -v.co.z + .4, v.co.y))
    return part


def fine(name, own, start, places, names, over):
    """The same ground in smaller cells, where furniture leaves narrow ways."""
    x0, z0, x1, z1 = own
    area = (math.floor(x0) - 3, math.floor(z0) - 3, math.ceil(x1) + 3, math.ceil(z1) + 3)
    a, b, c, d = area
    edge = [(a - 1, b - 1, a + .4, d + 1), (c - .4, b - 1, c + 1, d + 1), (a - 1, b - 1, c + 1, b + .4), (a - 1, d - .4, c + 1, d + 1)]
    return Floor(start=start, name=name, area=area, own=own, tall=(-9, over), base=0.0, cell=.125, walls=edge, places={k: places[k] for k in names})


def find(prefix, finds, spaces, in_flat, spots, told, marks, shift):
    """A free, level hand's breadth for every thing, its line for loot.ts and its mark."""
    graph, rng, taken = bpy.context.evaluated_depsgraph_get(), random.Random(5), []

    def under(p, high):
        hit, q, n, *_ = scene().ray_cast(graph, Vector((p.x, p.y, high)), Vector((0, 0, -1)), distance=2.5)
        return q.z if hit and n.z > .9 else None

    def free(p, high, wide=.085):
        tops = [under(p + Vector((a, b, 0)), high) for a, b in ((0, 0), (wide, 0), (-wide, 0), (0, wide), (0, -wide), (wide * .8, wide * .8), (-wide * .8, -wide * .8))]
        return tops[0] if None not in tops and max(tops) - min(tops) < .004 else None

    def headroom(p, y):
        return not scene().ray_cast(graph, Vector((p.x, p.y, y + .01)), Vector((0, 0, 1)), distance=.24)[0]

    lines = []
    for key, item, room, (x0, z0, x1, z1), (low, high) in finds:
        best = None
        for wide in (.13, .10, .075, .05):
            for _ in range(500):
                p, h = spaces[room] @ Vector((rng.uniform(x0, x1), -rng.uniform(z0, z1), 0)), rng.uniform(low + .1, high + .15) + KERB
                y = free(p, h, wide)
                if y is None or not low <= y - KERB <= high or not headroom(p, y) or any(math.hypot(p.x - a, p.y - b) < .35 for a, b in taken):
                    continue
                best = (p, y)
                break
            if best:
                break
        if best:
            taken.append(best[0].xy)
            lines.append((key, item, *best))
        else:
            print("FINDS no room for", key, flush=True)
    for key, item, spot in in_flat:
        x, y, z = spots.get(spot, (0, 0, 0))
        for _ in range(400):
            p = Vector((x + rng.uniform(-.25, .25), -z + rng.uniform(-.25, .25), 0))
            top = free(p, y + .15, .06)
            if top is not None and abs(top - y) < .06 and headroom(p, top):
                lines.append((key, item, p, top))
                break
        else:
            print("FINDS spot not free", spot, flush=True)
    for key, item, p, y in lines:
        print(f'LOOT   ["{prefix}-{key}", "{item}", {p.x + shift:.2f}, {y:.3f}, {-p.y:.2f}, {rng.uniform(-.25, .25):.2f}],', flush=True)
        if key in told:
            marks[told[key]] = (p.x, round(y, 3), -p.y, 0)


def fill(p, watts, size=2.0):
    """What walls give back to one another: a weak lamp under a ceiling."""
    data = bpy.data.lights.new("fill", "AREA")
    data.energy, data.shape, data.size = watts, "DISK", size
    obj = bpy.data.objects.new("fill", data)
    scene().collection.objects.link(obj)
    obj.matrix_world = Matrix.Translation(p)


def fewer_colours(here):
    """The palette holds 144, and the delivered models bring some that it lacks (see
    bake.own_colours). To make room, the colours that cover least here give way to their nearest."""
    cells, theirs, counts = kit.GRID, {mesh for meshes, _ in here.fresh for mesh in meshes}, {}
    corner = lambda uv: int(uv[0] * cells) + int((1 - uv[1]) * cells) * cells
    names, values = list(kit.NAMES), [value.upper() for value in kit.PALETTE.values()]
    needed = set()
    for meshes, image in here.fresh:
        wide, high = image.size
        pixels = np.array(image.pixels).reshape(high, wide, 4)
        for i in {corner(mesh.uv_layers[0].data[f.loop_start].uv) for mesh in meshes for f in mesh.polygons}:
            needed.add("".join("%02X" % round(c * 255) for c in pixels[int((cells - .5 - i // cells) * high / cells), int((i % cells + .5) * wide / cells), :3]))
    faces = {}
    for mesh in {o.data for o in scene().objects if o.type == "MESH"} - theirs:
        for f in mesh.polygons:
            i = corner(mesh.uv_layers[0].data[f.loop_start].uv)
            counts[i] = counts.get(i, 0) + f.area
            faces.setdefault(i, []).append((mesh, f.index))
    rgb = [np.array([int(v[k:k + 2], 16) for k in (0, 2, 4)], float) for v in values]
    missing = len(needed - set(values))
    room = lambda: sum(1 for i in range(len(values)) if i not in counts and values[i] not in needed)
    gone = []
    while room() < missing:
        score, i, j = min((np.linalg.norm(rgb[i] - rgb[j]) * math.sqrt(counts[i]), i, j) for i in counts if values[i] not in needed for j in counts if j != i)
        for mesh, k in faces[i]:
            for loop in mesh.polygons[k].loop_indices:
                mesh.uv_layers[0].data[loop].uv = kit.swatch_uv(names[j])
        counts[j] += counts.pop(i)
        faces[j] += faces.pop(i)
        gone.append(f"{names[i]}>{names[j]}")
    print("COLOURS missing", missing, "room", room(), "given up", gone, flush=True)
