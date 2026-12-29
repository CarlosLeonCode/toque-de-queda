"""How a zone with buildings that one enters is put together: the university and the
institute. A builder paints the ground, raises walls with their openings, hangs doors,
sets stairs and furniture down and says what is there to find; `build()` lights it,
measures where a body fits and writes the files of the level and its entry for the game.

Everything is given in metres of the zone's plan: x to the east, z to the south. A storey
is known by the height of its floor. Outdoors and every ground floor share the first walk
grid; each flight of stairs and each other storey has one of its own.
"""
import json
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

baker.CELL = CELL = 1 / 8        # a coarser grid than in the tower: it is twenty times as large

from bake import Walk, arrays, baked, encode, neutral_materials, own_colours, points_of, rows_of, scene, sky, split, write

import ayuelos
import build_street as street
import kit
from ayuelos import GRASS, KERB, bar
from kit import GLASS, GLOW, Part
from zone import bake_together      # the same for every zone: one mesh with everything in it

V = Vector
UP = V((0, 0, 1))
UNIT, BASE = 1 / 60, -93 / 60    # heights of the ground: road, grass and kerb are whole numbers
HEIGHT = dict(R=0.0, W=KERB, Q=KERB, A=KERB, X=KERB, G=GRASS, P=GRASS)
KINDS = "RWQAXGP"
SHADES = {
    "R": (("asphalt", "joint"), (14, 1)), "A": (("asphalt", "joint", "stone_dk"), (9, 2, 1)), "W": (("slab_a", "slab_b", "slab_c"), (3, 2, 1)), "Q": (("slab_c", "slab_a", "kerb"), (6, 2, 2)),
    "G": (("hill_b", "hill_d", "hill_a", "leaf_dk"), (7, 6, 2, 1)), "P": (("adobe_dk", "wool", "trunk"), (3, 2, 2)),
}


# -- setting things down ------------------------------------------------------------------
def at(x, z, turn=0, y=0.0):
    """A spot of the plan. Fronts look to the south; `turn` goes against the clock."""
    return Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def stand(part, name, x, z, turn=0, y=0.0, tilt=0, roll=0):
    obj = part.finish(name)
    obj.matrix_world = at(x, z, turn, y) @ Matrix.Rotation(math.radians(tilt), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
    return obj


def again(obj, name, x, z, turn=0, y=0.0, tilt=0, roll=0):
    """The same shape at another place."""
    new = bpy.data.objects.new(name, obj.data)
    scene().collection.objects.link(new)
    new.matrix_world = at(x, z, turn, y) @ Matrix.Rotation(math.radians(tilt), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
    return new


class Stock:
    """Shapes that are made once and set down as often as they are needed."""

    def __init__(self):
        self.first, self.count = {}, {}

    def put(self, name, make, x, z, turn=0, y=0.0, tilt=0, roll=0):
        n = self.count[name] = self.count.get(name, -1) + 1
        if name in self.first:
            return again(self.first[name], f"{name}_{n}", x, z, turn, y, tilt, roll)
        self.first[name] = stand(make(), f"{name}_{n}", x, z, turn, y, tilt, roll)
        return self.first[name]


def centred(obj):
    """Its origin in the middle, so that the browser knows where it is."""
    world = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
    middle = V(((world.min(0) + world.max(0)) / 2)[:2].tolist() + [0])
    obj.data.transform(Matrix.Translation(-middle) @ obj.matrix_world)
    obj.matrix_world = Matrix.Translation(middle)
    return obj


# -- ground -----------------------------------------------------------------------------
class Ground:
    """What a plan paints, one thing over the other, as outlines."""

    def __init__(self, paint, extent):
        self.extent, self.shapes, self.edges = extent, [], []
        for kind, form, *rest in paint:
            if form == "rect":
                x0, z0, x1, z1 = rest
                self.add(kind, [[(x0, z0), (x1, z0), (x1, z1), (x0, z1)]])
            elif form == "circle":
                x, z, r = rest
                self.add(kind, [[(x + r * math.cos(math.tau * k / 28), z + r * math.sin(math.tau * k / 28)) for k in range(28)]])
            else:
                self.add(kind, *self.band(*rest))

    def add(self, kind, quads, edges=None):
        self.shapes.append((KINDS.index(kind), [np.array(q, float) for q in quads]))
        self.edges += edges or [(a, b) for q in quads for a, b in zip(q, q[1:] + q[:1])]

    def band(self, points, wide):
        """A strip along a line, with its joints mitred."""
        pts = [V((*p, 0)) for p in points]
        left, right = [], []
        for i, p in enumerate(pts):
            d0 = (p - pts[i - 1]).normalized() if i else (pts[1] - p).normalized()
            d1 = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else d0
            n0, n1 = V((-d0.y, d0.x, 0)), V((-d1.y, d1.x, 0))
            m = (n0 + n1).normalized()
            off = m * (wide / 2 / max(.5, m.dot(n0)))
            left.append(tuple((p + off)[:2]))
            right.append(tuple((p - off)[:2]))
        quads = [[left[i], left[i + 1], right[i + 1], right[i]] for i in range(len(pts) - 1)]
        return quads, [*zip(left, left[1:]), *zip(right, right[1:]), (left[0], right[0]), (left[-1], right[-1])]

    def kind(self, xs, zs):
        """What is at those spots, as numbers of KINDS."""
        xs, zs = np.asarray(xs, float), np.asarray(zs, float)
        found = np.full(xs.shape, KINDS.index("G"))
        for kind, quads in self.shapes:
            for q in quads:
                near = np.nonzero((xs >= q[:, 0].min()) & (xs <= q[:, 0].max()) & (zs >= q[:, 1].min()) & (zs <= q[:, 1].max()))
                if not len(near[0]):
                    continue
                x, z = xs[near], zs[near]
                sides = [(b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(q, np.roll(q, -1, 0))]
                inside = np.all([s >= 0 for s in sides], 0) | np.all([s <= 0 for s in sides], 0)
                found[tuple(axis[inside] for axis in near)] = kind
        return found

    def height(self, xs, ys):
        """For the walk grid: a foot does not feel a kerb as an edge."""
        table = np.array([HEIGHT[k] for k in KINDS])
        z = table[self.kind(xs, -ys)]
        for _ in range(2):
            z = (z + sum(np.roll(z, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))) / 5
        return z

    def lay(self, near, play, seed=8):
        """Tiles of two metres, of one where one walks, and of half where something heavy
        stands: `near(x0, z0, x1, z1)` tells. A tile that an edge crosses is cut along it."""
        rng = random.Random(seed)
        x0, z0, x1, z1 = self.extent
        crossed = {}
        for a, b in self.edges:
            steps = max(1, math.ceil(math.dist(a, b) / .2))
            for k in range(steps + 1):
                x, z = a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps
                for dx, dz in ((-.001, -.001), (.001, .001)):
                    crossed.setdefault((math.floor(x + dx), math.floor(z + dz)), {})[(a, b)] = True
        polygons, spots = [], []

        def tile(x, z, s):
            polygons.append([(x, z), (x + s, z), (x + s, z + s), (x, z + s)])

        def cut(x, z, s, lines):
            pieces = [[(x, z), (x + s, z), (x + s, z + s), (x, z + s)]]
            for a, b in lines:
                side = lambda p: ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / math.dist(a, b)
                split_up = []
                for piece in pieces:
                    far = [side(p) for p in piece]
                    if min(far) > -.004 or max(far) < .004:
                        split_up.append(piece)
                        continue
                    halves = ([], [])
                    for p, q, u, v in zip(piece, piece[1:] + piece[:1], far, far[1:] + far[:1]):
                        if u >= 0:
                            halves[0].append(p)
                        if u <= 0:
                            halves[1].append(p)
                        if u * v < 0:
                            t = u / (u - v)
                            c = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                            halves[0].append(c)
                            halves[1].append(c)
                    split_up += [h for h in halves if len(h) > 2]
                pieces = split_up
            polygons.extend(pieces)

        plain = lambda x, z, s: not (play[0] - 3 < x + s - 2 and x < play[2] + 2 and play[1] - 3 < z + s - 2 and z < play[3] + 2) and not any((a, b) in crossed for a in range(x, x + s) for b in range(z, z + s))
        coarse = {(x, z) for z in range(z0, z1, 4) for x in range(x0, x1, 4) if x + 4 <= x1 and z + 4 <= z1 and plain(x, z, 4)}
        for x, z in coarse:
            tile(x, z, 4)
        for z in range(z0, z1, 2):
            for x in range(x0, x1, 2):
                if (x - (x - x0) % 4, z - (z - z0) % 4) in coarse:
                    continue
                cells = [(x + i, z + j) for j in (0, 1) for i in (0, 1)]
                lines = [crossed.get(c) for c in cells]
                walked = play[0] - 3 < x < play[2] + 2 and play[1] - 3 < z < play[3] + 2
                if not any(lines) and not walked:
                    tile(x, z, 2)
                    continue
                for (a, b), mine in zip(cells, lines):
                    if mine:
                        cut(a, b, 1, mine)
                    elif walked and near(a, b, a + 1, b + 1):
                        for i, j in ((0, 0), (.5, 0), (0, .5), (.5, .5)):
                            tile(a + i, b + j, .5)
                    else:
                        tile(a, b, 1)
        centre = np.array([(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)) for poly in polygons])
        kinds = self.kind(centre[:, 0], centre[:, 1])
        parts = {}
        for poly, (cx, cz), k in zip(polygons, centre, kinds):
            kind = KINDS[k]
            if kind == "X":
                continue
            part = parts.setdefault((kind, int((cx - x0) // 28), int((cz - z0) // 28)), Part())
            colors, weights = SHADES[kind]
            up = HEIGHT[kind]
            points = [(x, -z, up) for x, z in poly[::-1]]
            if kind == "G" and len(points) == 4:                    # each half of its own green
                flip = rng.random() < .5
                for half in (points[:3], [points[0], *points[2:]]) if flip else (points[1:], [points[0], points[1], points[3]]):
                    part.face(half, rng.choices(colors, weights)[0])
            else:
                part.face(points, rng.choices(colors, weights)[0])
        self.kerbs(parts)
        names = dict(R="road", A="road_yard", W="pavement", Q="pavement_square", G="pavement_grass", P="pavement_earth", K="pavement_kerb")
        for (kind, i, j), part in parts.items():
            centred(part.finish(f"{names[kind]}_{i}_{j}"))

    def kerbs(self, parts):
        """Stones wherever a road meets something higher, and a low edge between the rest."""
        table, seen = np.array([HEIGHT[k] for k in KINDS]), set()
        road = KINDS.index("R")
        x0, z0, x1, z1 = self.extent
        for a, b in self.edges:
            p, q = V((a[0], -a[1], 0)), V((b[0], -b[1], 0))
            long = (q - p).length
            if long < .02:
                continue
            d, count = (q - p) / long, max(1, round(long / .25))
            right = V((d.y, -d.x, 0))
            mids = [p + d * (long * (k + .5) / count) for k in range(count)]
            r = self.kind([m.x + right.x * .05 for m in mids], [-(m.y + right.y * .05) for m in mids])
            l = self.kind([m.x - right.x * .05 for m in mids], [-(m.y - right.y * .05) for m in mids])
            state = []
            for m, u, v in zip(mids, l, r):
                key = (round(m.x * 5), round(m.y * 5))
                inside = x0 < m.x < x1 and z0 < -m.y < z1
                fresh, _ = key not in seen, seen.add(key)
                if not inside or not fresh or "X" in (KINDS[u], KINDS[v]) and "R" not in (KINDS[u], KINDS[v]):
                    state.append(0)
                elif v == road and u != road:
                    state.append(1)
                elif u == road and v != road:
                    state.append(-1)
                else:
                    high = table[u] - table[v]
                    state.append(2 if high > .01 else -2 if high < -.01 else 0)
            start = 0
            for k in range(1, count + 1):
                if k < count and state[k] == state[start]:
                    continue
                if state[start]:
                    u, v = p + d * (long * start / count), p + d * (long * k / count)
                    if state[start] < 0:
                        u, v = v, u
                    mid = (u + v) / 2
                    part = parts.setdefault(("K", int((mid.x - x0) // 28), int((-mid.y - z0) // 28)), Part())
                    if abs(state[start]) == 1:
                        ayuelos.kerb(part, u.x, u.y, v.x, v.y)
                    else:
                        part.face([u + UP * (GRASS - .02), v + UP * (GRASS - .02), v + UP * KERB, u + UP * KERB], "slab_b")
                start = k


# -- buildings ----------------------------------------------------------------------------
def face_of(part, a, b, y=0.0):
    """The wall between two spots of the plan, as whoever stands before it sees it: `a` is
    on his left. See ayuelos.Wall for what can be put on it."""
    return ayuelos.Wall(part, (a[0], -a[1]), (b[0], -b[1]), y)


def runs(solid):
    """Where a row of true values starts and ends."""
    start = None
    for i, v in enumerate([*solid, False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            yield start, i
            start = None


def wall(part, a, b, y, top, holes=(), thick=.2, out="wall_white", back="wall_white", edge="wall_white_dk", dado=None, dado_back=None, line=1.0, ends=False, roof=False):
    """A wall `top` high over `y`, from `a` to `b`. Its face `out` lies on that line, and
    `back` a wall's thickness behind it; `dado` colours the lower part. Holes are given as
    from, to, bottom, top. Gives back its two faces, for whatever is put on them."""
    front = face_of(part, a, b, y)
    long, n = front.long, front.n
    other = ayuelos.Wall(part, tuple((front.a + front.u * long - n * thick)[:2]), tuple((front.a - n * thick)[:2]), y)
    us = sorted({0.0, long, *(min(max(u, 0), long) for h in holes for u in h[:2])})
    vs = sorted({0.0, top, *([line] if dado or dado_back else []), *(min(v, top) for h in holes for v in h[2:])})
    empty = lambda u, v: any(h[0] < u < h[1] and h[2] < v < h[3] for h in holes)
    for v0, v1 in zip(vs, vs[1:]):
        v = (v0 + v1) / 2
        solid = [not empty((u0 + u1) / 2, v) for u0, u1 in zip(us, us[1:])]
        low = v < line
        for i, j in runs(solid):
            if out:
                front.panel(us[i], us[j], v0, v1, dado if dado and low else out)
            if back:
                other.panel(long - us[j], long - us[i], v0, v1, dado_back if dado_back and low else back)
    p = lambda u, v, deep: front.at(u, v, -deep)
    for u0, u1, v0, v1 in holes:
        v1, u0, u1 = min(v1, top), max(u0, 0), min(u1, long)
        part.face([p(u0, v0, 0), p(u0, v0, thick), p(u0, v1, thick), p(u0, v1, 0)], edge)
        part.face([p(u1, v0, thick), p(u1, v0, 0), p(u1, v1, 0), p(u1, v1, thick)], edge)
        if v1 < top - .01:
            part.face([p(u0, v1, 0), p(u0, v1, thick), p(u1, v1, thick), p(u1, v1, 0)], edge)
        if v0 > .01:
            part.face([p(u0, v0, thick), p(u0, v0, 0), p(u1, v0, 0), p(u1, v0, thick)], edge)
    if ends:
        part.face([p(0, 0, thick), p(0, 0, 0), p(0, top, 0), p(0, top, thick)], edge)
        part.face([p(long, 0, 0), p(long, 0, thick), p(long, top, thick), p(long, top, 0)], edge)
    if roof:
        part.face([p(0, top, 0), p(long, top, 0), p(long, top, thick), p(0, top, thick)], edge)
    return front, other


def panes(front, u0, u1, v0, v1, cols=1, rows=1, deep=.1, color="iron", glass="glass", bar_=.05, broken=(), planks=()):
    """The frame and the glass of a window or of a glass wall, `deep` behind its face.
    `broken` numbers panes that are gone, `planks` those with boards over them."""
    for k in range(cols + 1):
        u = u0 + (u1 - u0) * k / cols
        front.slab(max(u0, u - bar_ / 2), min(u1, u + bar_ / 2), v0, v1, color, -deep + .03, -deep - .03)
    for k in range(rows + 1):
        v = v0 + (v1 - v0) * k / rows
        front.slab(u0, u1, max(v0, v - bar_ / 2), min(v1, v + bar_ / 2), color, -deep + .025, -deep - .025)
    for k in range(cols * rows):
        i, j = k % cols, k // cols
        a, b, c, d = u0 + (u1 - u0) * i / cols, u0 + (u1 - u0) * (i + 1) / cols, v0 + (v1 - v0) * j / rows, v0 + (v1 - v0) * (j + 1) / rows
        if k in broken:
            m = a + (b - a) * .55
            shard = [(a, c), (m, c), (a + (b - a) * .3, c + (d - c) * .35), (a, c + (d - c) * .7)]
        else:
            shard = [(a, c), (b, c), (b, d), (a, d)]
        front.part.face([front.at(u, v, -deep) for u, v in shard], glass, GLASS)
        front.part.face([front.at(u, v, -deep - .004) for u, v in shard[::-1]], glass, GLASS)
        if k in planks:
            front.planks(a, b, c + (d - c) * .1, d - (d - c) * .1, k + 3, .05, .42)


class Shell:
    """The four outer walls of a storey. Holes are given by side in metres of the plan:
    dict(S=[(from, to, bottom, top)]). `on` gives a side's face, and where a spot of the
    plan lies along it."""

    def __init__(self, part, box, y, top, holes=None, thick=.3, out="wall_white", back="wall_white", **more):
        x0, z0, x1, z1 = self.box = box
        self.ways = dict(S=((x0, z1), (x1, z1), lambda v: v - x0), N=((x1, z0), (x0, z0), lambda v: x1 - v), E=((x1, z1), (x1, z0), lambda v: z1 - v), W=((x0, z0), (x0, z1), lambda v: v - z0))
        self.fronts = {}
        for side, (a, b, along) in self.ways.items():
            mine = [(*sorted((along(p), along(q))), c, d) for p, q, c, d in (holes or {}).get(side, ())]
            colours = {k: v[side] if isinstance(v, dict) else v for k, v in dict(out=out, back=back, **more).items()}
            self.fronts[side], _ = wall(part, a, b, y, top, mine, thick, **colours)

    def on(self, side, *spots):
        """The face of a side, and those spots along it from left to right."""
        return (self.fronts[side], *sorted(self.ways[side][2](v) for v in spots))


def along(part, z, x0, x1, y, top, holes=(), **more):
    """An inner wall that runs east: its `out` face looks south at `z`, and `back` north."""
    return wall(part, (x0, z), (x1, z), y, top, [(a - x0, b - x0, c, d) for a, b, c, d in holes], **more)


def across(part, x, z0, z1, y, top, holes=(), **more):
    """An inner wall that runs south: `out` looks west at `x`, and `back` east."""
    return wall(part, (x, z0), (x, z1), y, top, [(a - z0, b - z0, c, d) for a, b, c, d in holes], **more)


def cells(rect, holes, most):
    """A rectangle without its holes, in pieces no longer than `most`."""
    x0, z0, x1, z1 = rect
    xs, zs = sorted({x0, x1, *(v for h in holes for v in (h[0], h[2]) if x0 < v < x1)}), sorted({z0, z1, *(v for h in holes for v in (h[1], h[3]) if z0 < v < z1)})
    fine = lambda vs: [p + (q - p) * k / max(1, round((q - p) / most)) for p, q in zip(vs, vs[1:]) for k in range(max(1, round((q - p) / most)))] + [vs[-1]]
    xs, zs = fine(xs), fine(zs)
    for j, (c, d) in enumerate(zip(zs, zs[1:])):
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            if not any(h[0] < (a + b) / 2 < h[2] and h[1] < (c + d) / 2 < h[3] for h in holes):
                yield a, c, b, d, i, j


def floor(part, rect, y, colors=("slab_a", "slab_b"), holes=(), step=1.2, weights=None, seed=0):
    """Tiles. Two colours without weights make a chequerboard."""
    rng = random.Random(seed)
    for a, c, b, d, i, j in cells(rect, holes, step):
        color = colors[(i + j) % 2] if weights is None and len(colors) == 2 else rng.choices(colors, weights)[0]
        part.face([(a, -d, y), (b, -d, y), (b, -c, y), (a, -c, y)], color)


def ceiling(part, rect, y, color="wall_white", holes=(), step=1.6):
    for a, c, b, d, *_ in cells(rect, holes, step):
        part.face([(a, -c, y), (b, -c, y), (b, -d, y), (a, -d, y)], color)


def rim(part, rect, y0, y1, color="wall_white_dk"):
    """The sides of a hole in a storey, seen from inside it."""
    x0, z0, x1, z1 = rect
    for a, b in (((x0, z1), (x0, z0)), ((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1))):
        face_of(part, a, b, y0).panel(0, math.dist(a, b), 0, y1 - y0, color)


def cube(part, x0, z0, x1, z1, y0, y1, color, chamfer=0.0, slot=0):
    """A box between two corners of the plan."""
    return part.box((x1 - x0, z1 - z0, y1 - y0), ((x0 + x1) / 2, -(z0 + z1) / 2, (y0 + y1) / 2), color, chamfer, slot=slot)


def rails(part, points, y, tall=1.0, color="iron", **more):
    ayuelos.rail(part, [(x, -z, y) for x, z in points], tall, color, **more)


# -- doors ------------------------------------------------------------------------------
class Doors:
    """Leaves with their pins. What the game knows of them is in `plans` and `moves`."""

    def __init__(self):
        self.plans, self.moves, self.spots = [], {}, {}

    def leaf(self, name, make, pin, y, turn, swing, left=0.0):
        """`make` builds it along +X from its pin; `swing` in degrees, against the clock."""
        obj = make.finish(f"door_{name}")
        obj.matrix_world = at(*pin, turn, y)
        self.moves[obj.name] = dict(move=["turn-y", round(math.radians(swing), 4)], **({"left": left} if left else {}))
        return obj.name

    def hang(self, name, x, z, y, wide, tall, along="x", swing=1, style="wood", what="la puerta", pin=0, left=0.0):
        """One leaf in a hole of a wall, centred there. `along` is the way the wall runs;
        `pin` 0 hangs it on its west or north end, 1 on the other; `swing` 1 opens towards
        the south or the east, -1 the other way."""
        half = wide / 2 - .02
        here = (x - half if not pin else x + half, z) if along == "x" else (x, z - half if not pin else z + half)
        turn = (0 if not pin else 180) if along == "x" else (-90 if not pin else 90)
        # Against the clock from above; a leaf that runs east opens to the south clockwise.
        way = (-1 if not pin else 1) * swing if along == "x" else (1 if not pin else -1) * swing
        part = leaf_of(2 * half, tall - .03, style)
        self.plans.append(([self.leaf(name, part, here, y, turn, 96 * way, left)], what))
        self.spots[name] = (x, z, y)

    def pair(self, name, x, z, y, wide, tall, along="x", swing=1, style="glass", what="la puerta", left=(0.0, 0.0)):
        half, parts = wide / 2 - .02, []
        for pin, share in zip((0, 1), left):
            s = -1 if not pin else 1
            here = (x + s * half, z) if along == "x" else (x, z + s * half)
            turn = (0 if not pin else 180) if along == "x" else (-90 if not pin else 90)
            way = (-1 if not pin else 1) * swing if along == "x" else (1 if not pin else -1) * swing
            parts.append(self.leaf(f"{name}_{'ab'[pin]}", leaf_of(half - .01, tall - .03, style), here, y, turn, 94 * way, share))
        self.plans.append((parts, what))
        self.spots[name] = (x, z, y)


def leaf_of(wide, tall, style):
    """A leaf along +X from its pin, on the floor."""
    part, mid = Part(), wide / 2
    main, dark = dict(wood=("wood", "wood_dk"), green=("green_wood", "green_wood_dk"), blue=("blue_wood", "blue_wood_dk"), white=("bus_grey", "steel_dk"), steel=("steel", "steel_dk"), red=("zocalo_red", "tile_d"), glass=("iron", "iron_lt"), cold=("steel", "chrome"), grate=("iron", "iron_lt"))[style]
    if style == "glass":
        for a, b, c, d in ((0, .09, 0, tall), (wide - .09, wide, 0, tall), (0, wide, 0, .18), (0, wide, tall - .10, tall), (0, wide, .98, 1.06)):
            part.box((b - a, .05, d - c), ((a + b) / 2, 0, (c + d) / 2), main)
        for y in (-.004, .004):
            quad = [(.09, y, .18), (wide - .09, y, .18), (wide - .09, y, tall - .1), (.09, y, tall - .1)]
            part.face(quad if y < 0 else quad[::-1], "glass_lt", GLASS)
    else:
        thick = .11 if style == "cold" else .05
        part.box((wide, thick, tall), (mid, 0, tall / 2 + .005), main, .01)
        for s in (-1, 1):
            y = s * (thick / 2 + .004)
            if style in ("wood", "green", "blue", "red"):
                for c, d in ((.14, .92), (1.06, tall - .16)):
                    part.box((wide - .28, .012, d - c), (mid, y, (c + d) / 2), dark, .004)
            elif style == "white":
                part.box((wide - .02, .012, .22), (mid, y, .13), dark)
                part.box((.26, .014, .62), (wide - .30, y, 1.52), "iron")
            elif style == "steel":
                for c in (.5, 1.0, 1.5):
                    part.box((wide - .12, .012, .04), (mid, y, c), dark)
            elif style == "cold":
                part.box((wide - .16, .02, tall - .16), (mid, y, tall / 2), "bus_grey", .01)
    hold = wide - .09
    for s in (-1, 1):
        if style == "cold":
            part.box((.05, .07, .55), (hold, s * .10, 1.05), "chrome_dk", .01)
        else:
            part.box((.13, .05, .035), (hold - .03, s * .05, 1.0), "chrome", .008)
    return part


# -- stairs --------------------------------------------------------------------------------
class Flight:
    """Two arms with a landing between storeys: one goes in along the right hand, turns,
    and comes back out on the other side of the same front, a storey higher.

    `front` is the middle of that front, `way` where one goes in: N, S, E or W. `open_`
    names the sides that look into a room and get a parapet: R and L of whoever goes in,
    and B at the back. The lowest one closes the space under it, the top one its hole."""
    LEAD, LAND, MIDDLE = .3, 1.35, .16

    def __init__(self, name, front, way, wide, deep, y, rise, open_="", foot=True, last=True, color="stone_lt", side="wall_white_dk"):
        self.name, self.front, self.wide, self.deep, self.y, self.rise = name, front, wide, deep, y, rise
        self.open, self.foot, self.last, self.color, self.side = open_, foot, last, color, side
        ix, iz = dict(N=(0, -1), S=(0, 1), E=(1, 0), W=(-1, 0))[way]
        self.into, self.right = (ix, iz), (-iz, ix)
        self.count = max(4, round(rise / 2 / .185))
        self.run = (deep - self.LEAD - self.LAND) / self.count
        self.matrix = Matrix(((self.right[0], ix, 0, front[0]), (-self.right[1], -iz, 0, -front[1]), (0, 0, 1, y), (0, 0, 0, 1)))

    @property
    def rect(self):
        p, q = self.spot(-self.wide / 2, 0), self.spot(self.wide / 2, self.deep)
        return (min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1]))

    def spot(self, w, s):
        """From to the right and into, to the plan."""
        return (self.front[0] + self.right[0] * w + self.into[0] * s, self.front[1] + self.right[1] * w + self.into[1] * s)

    def box(self, w0, s0, w1, s1):
        (a, b), (c, d) = self.spot(w0, s0), self.spot(w1, s1)
        return (min(a, c), min(b, d), max(a, c), max(b, d))

    def local(self, xs, zs):
        dx, dz = xs - self.front[0], zs - self.front[1]
        return dx * self.right[0] + dz * self.right[1], dx * self.into[0] + dz * self.into[1]

    def height(self, xs, ys):
        w, s = self.local(xs, -ys)
        climb = np.clip(((s - self.LEAD) / self.run + .5) * self.rise / 2 / self.count, 0, self.rise / 2)
        climb = np.where(s < self.LEAD, 0, climb)
        return self.y + np.where(w > 0, climb, self.rise - climb)

    def build(self):
        part, m, half = Part(), self.MIDDLE / 2, self.wide / 2
        step, end = self.rise / 2 / self.count, self.deep - self.LAND
        for i in range(self.count):
            s0, s1 = self.LEAD + self.run * i, self.LEAD + self.run * (i + 1)
            for w0, w1, top in ((m, half, step * (i + 1)), (-half, -m, self.rise - step * i)):
                deep = step + .12
                if top < self.rise / 2 + .01 and self.foot:
                    deep = min(deep, top + .02)
                part.box((w1 - w0, s1 - s0 + .02, deep), ((w0 + w1) / 2, (s0 + s1) / 2, top - deep / 2), self.color)
                part.box((w1 - w0 - .02, .05, .02), ((w0 + w1) / 2, s0 + .04 if w0 > 0 else s1 - .04, top + .004), "stone_dk")
        part.box((self.wide, self.LAND + .02, .2), (0, end + self.LAND / 2, self.rise / 2 - .1), self.color)
        part.box((half - m, self.LEAD + .02, .2), (-(half + m) / 2, self.LEAD / 2, self.rise - .1), self.color)
        if not self.foot:
            part.box((half - m, self.LEAD + .02, .2), ((half + m) / 2, self.LEAD / 2, -.1), self.color)
        plane = lambda w: kit.frame((w, 0, 0), (0, 1, 0), (0, 0, 1))      # its depth goes to the right
        def side(w0, thick, points, color):
            part.prism(points, thick, plane(w0), color)
            top = points[2:] if len(points) > 4 else points[-2:]
            for a, b in zip(top, top[1:]):
                bar(part, (w0 + thick / 2, a[0], a[1] + .03), (w0 + thick / 2, b[0], b[1] + .03), .05, "wood")
        low = 0 if self.foot else -.2
        middle = self.rise / 2
        side(-m, self.MIDDLE, [(0, low), (end + .06, low if self.foot else middle - .25), (end + .06, middle + .92), (0, self.rise + .92)], self.side)
        if "R" in self.open:
            side(half - .10, .10, [(0, low), (self.deep, low if self.foot else middle - .3), (self.deep, middle + .95), (end, middle + .95), (0, .95)], self.side)
        if "L" in self.open:
            side(-half, .10, [(0, low if self.foot else self.rise - .3), (self.deep, low if self.foot else middle - .3), (self.deep, middle + .95), (end, middle + .95), (0, self.rise + .95)], self.side)
        if "B" in self.open:
            part.box((self.wide, .10, middle + .95 - (0 if self.foot else middle - .2)), (0, self.deep - .05, (middle + .95 + (0 if self.foot else middle - .2)) / 2), self.side)
        if self.foot:
            part.box((half - m, .10, self.rise - .15), (-(half + m) / 2, .10, (self.rise - .15) / 2), self.side)
        if self.last:
            for z in (.35, .68, 1.0):
                bar(part, (m, .04, self.rise + z), (half, .04, self.rise + z), .025, "iron")
            for w in (m + .03, (m + half) / 2, half - .03):
                bar(part, (w, .04, self.rise - .1), (w, .04, self.rise + 1.0), .025, "iron")
        obj = part.finish(f"flight_{self.name}")
        obj.matrix_world = self.matrix
        centred(obj)
        return self


# -- the whole ------------------------------------------------------------------------------
class Zone:
    """What a builder fills in. `shift` takes the plan to where the level lies in the game."""

    def __init__(self, key, shift, plan):
        self.key, self.shift, self.plan = key, shift, plan
        self.base, self.unit = BASE, UNIT        # what the first walk grid can tell of heights
        self.ground, self.doors, self.stock = Ground(plan.GROUND, plan.EXTENT), Doors(), Stock()
        self.flights, self.storeys, self.inside, self.shut, self.loot, self.marks, self.remarks, self.checks = [], [], [], [], [], {}, [], {}
        self.glows = []          # small lights of their own, baked: x, z, height, strength, and the room they light
        self.spots = []          # marks that lie on something: name, x, z, and a height over it
        self.raised = []         # floors over the ground's, a stage or a ramp: rectangle, height by x and z

    def flight(self, *args, **more):
        self.flights.append(Flight(*args, **more).build())
        return self.flights[-1]

    def storey(self, name, rect, y, start, walls=()):
        """Another floor than the ground's: `walls` are rectangles where there is none."""
        self.storeys.append((name, rect, y, start, list(walls)))

    def thing(self, key, item, x, z, y, yaw=0.0):
        """Something to take: it comes to rest on whatever is below `y`."""
        self.loot.append((key, item, x, z, y, yaw))

    def look_at(self, name, x, z, up, words, line, radius=.45):
        """Something that the father only has words for."""
        self.marks[name] = (x, 0.0, z, 0.0)
        self.remarks.append((name, up, radius, words, line))


def rect_walls(rect, by=1.0):
    """Everything in a grid but this rectangle of the plan, as walls of the walk grid."""
    x0, z0, x1, z1 = rect
    return [(-9e3, -9e3, x0, 9e3), (x1, -9e3, 9e3, 9e3), (-9e3, -z0, 9e3, 9e3), (-9e3, -9e3, 9e3, -z1)]


def to_wall(rect):
    x0, z0, x1, z1 = rect
    return (x0, -z1, x1, -z0)


def snapped(rect, by):
    """The corners of a grid around a rectangle, on whole cells: low and high."""
    x0, z0, x1, z1 = rect
    down, up = lambda v: math.floor(v / CELL) * CELL, lambda v: math.ceil(v / CELL) * CELL
    return V((down(x0 - by), down(-z1 - by))), V((up(x1 + by), up(-z0 + by)))


def walks(zone, solid, debug=None):
    plan = zone.plan
    step = lambda name: .02 if name.startswith("solid_") else .34
    still = [(n, c) for n, c in solid if not n.startswith("flight_")]
    x0, z0, x1, z1 = plan.SIZE
    low, high = snapped(plan.SIZE, 3)
    layers, about, missed = [], [], []
    mesh_of = lambda lo, hi: np.meshgrid(np.arange(lo.x + CELL / 2, hi.x, CELL), np.arange(lo.y + CELL / 2, hi.y, CELL))

    def hole(walk, lo, hi, flights, y, base):
        """Inside a flight's own rectangle the storey keeps out of its way."""
        xs, ys = mesh_of(lo, hi)
        for f in flights:
            w, s = f.local(xs, -ys)
            walk.floor[(np.abs(w) < f.wide / 2) & (s > .15) & (s < f.deep)] = base

    def barred(flights, y):
        """What of a flight's rectangle nobody walks on from this storey."""
        for f in {f.front: f for f in flights}.values():
            half, m = f.wide / 2, f.MIDDLE / 2
            up, down = (any(g.front == f.front and abs(end(g) - y) < .1 for g in flights) for end in (lambda g: g.y, lambda g: g.y + g.rise))
            yield f.box(-half, .75, half, f.deep)
            yield f.box(-m, 0, m, f.deep)
            if not up:
                yield f.box(m, 0, half, f.deep)
            if not down:
                yield f.box(-half, 0, -m, f.deep)

    here = [f for f in zone.flights if abs(f.y - KERB) < .1 or abs(f.y + f.rise - KERB) < .1]
    xs, ys = mesh_of(low, high)
    on = [(r, up, (xs > r[0]) & (xs < r[2]) & (-ys > r[1]) & (-ys < r[3])) for r, up in zone.raised]

    def level(xs, ys):
        z = zone.ground.height(xs, ys)
        for _, up, mine in on:
            z = np.where(mine, up(xs, -ys), z)
        return z

    loose = np.where(np.any([mine for *_, mine in on], 0), .30, 0) if on else None
    walk = Walk(still, low, high, step, floor=level, base=zone.base, unit=zone.unit, loose=loose,
                walls=[*rect_walls((x0 + .1, z0 + .1, x1 - .1, z1 - .1)), *map(to_wall, zone.shut), *map(to_wall, barred(here, KERB))])
    hole(walk, low, high, here, KERB, zone.base)
    layers += walk.close((plan.START[0], -plan.START[1]), picture=debug and f"{debug}_ground.pgm")
    about.append(dict(**walk.info, name=zone.key, own=[low.x, -high.y, high.x, -low.y]))
    grids = [("ground", KERB, walk)]
    for f in zone.flights:
        lo, hi = snapped(f.rect, 1.2)
        xs, ys = mesh_of(lo, hi)
        w, s = f.local(xs, -ys)
        half = f.wide / 2
        around = [f.box(-half - 9, .0, -half + .02, f.deep + 9), f.box(half - .02, 0, half + 9, f.deep + 9), f.box(-half - 9, f.deep - .02, half + 9, f.deep + 9), f.box(-half - 9, -9, half + 9, -.85), f.box(-half - 9, -9, -half, 0), f.box(half, -9, half + 9, 0), f.box(-f.MIDDLE / 2, 0, f.MIDDLE / 2, f.deep - f.LAND)]
        there = [(n, c) for n, c in solid if n.startswith("flight_") or n.startswith("solid_")]
        unit = UNIT if f.rise < 4 else 1 / 40                                               # a height is one byte: 4.25 m of the fine ones, 6.4 of these
        base = round((f.y - .15) / unit) * unit
        assert base + 255 * unit >= f.y + f.rise, f"the walk grid of {f.name} cannot tell how high it goes"
        walk = Walk(there, lo, hi, step, floor=f.height, base=base, unit=unit, loose=np.full(xs.shape, .34), walls=map(to_wall, around))
        x, z = f.spot(half / 2, .4)
        print("FLIGHT", f.name, flush=True)
        layers += walk.close((x, -z), picture=debug and f"{debug}_{f.name}.pgm")
        top = f.spot(-half / 2, .3)
        if not walk.reached[int((-top[1] - lo.y) / CELL), int((top[0] - lo.x) / CELL)]:
            missed.append(f"top of {f.name}")
        about.append(dict(**walk.info, name=f"{zone.key}_{f.name}", stairs=True, own=[*f.rect]))
    for name, rect, y, start, bars in zone.storeys:
        lo, hi = snapped(rect, .5)
        here = [f for f in zone.flights if abs(f.y - y) < .1 or abs(f.y + f.rise - y) < .1]
        base = round((y - 1.55) * 60) / 60
        walk = Walk(still, lo, hi, step, floor=lambda xs, ys: np.full(xs.shape, y), base=base, unit=UNIT, walls=[*rect_walls(rect), *map(to_wall, bars), *map(to_wall, barred(here, y))])
        hole(walk, lo, hi, here, y, base)
        print("STOREY", name, flush=True)
        layers += walk.close((start[0], -start[1]), picture=debug and f"{debug}_{name}.pgm")
        about.append(dict(**walk.info, name=f"{zone.key}_{name}", own=[*rect]))
        grids.append((name, y, walk))

    def reached(x, z, y, room=0.0):
        """Whether he gets there, or within an arm's length of it."""
        for _, level, walk in grids:
            if abs(level - y) < .6:
                reach = max(0, math.ceil(room / CELL))
                j, i = int((-z - walk.low.y) / CELL), int((x - walk.low.x) / CELL)
                ny, nx = walk.reached.shape
                if 0 <= j < ny and 0 <= i < nx and walk.reached[max(0, j - reach):j + reach + 1, max(0, i - reach):i + reach + 1].any():
                    return True
        return False

    missed += [name for name, (x, z, y) in zone.checks.items() if not reached(x, z, y, .1)]
    missed += [f"door {name}" for name, (x, z, y) in zone.doors.spots.items() if not reached(x, z, y, .1)]
    missed += [f"thing {key}" for key, _, x, z, y, _ in zone.settled if not any(reached(x, z, level, .7) for _, level, _ in grids if -.2 < y - level < 2)]
    missed += [f"spot to wander {k}" for k, (x, z) in enumerate(plan.WANDER) if not reached(x, z, KERB, .1)]
    print("NOT REACHED", missed, flush=True)
    dx, dz = zone.shift
    for info in about:
        info["x"], info["z"] = round(info["x"] + dx, 4), round(info["z"] + dz, 4)
        info["own"] = [round(v + (dx, dz)[k % 2], 3) for k, v in enumerate(info["own"])]
    return layers, about


def horizon(middle, hills=(math.radians(28), 124), seed=2, roofs=72, near=130, under=-1.9):
    """The hills over the city and roofs in between, of which only the outline shows."""
    rng, part = random.Random(seed), Part()
    middle = V((middle[0], -middle[1], 0))
    ridge = []
    for k in range(41):
        a = hills[0] + math.radians(-hills[1] / 2 + hills[1] * k / 40)
        tall = 62 + 26 * math.sin(k * .55) + 13 * math.sin(k * 1.7 + 1) + rng.uniform(-5, 5)
        ridge.append((middle + V((900 * math.cos(a), 900 * math.sin(a), 0)), tall * math.sin(math.pi * (k + 1.5) / 43) ** .5))
    for (p, h), (q, g) in zip(ridge, ridge[1:]):
        part.face([(q.x, q.y, -5), (p.x, p.y, -5), (p.x, p.y, h), (q.x, q.y, g)], "hill_b")
    part.finish("far_hills")
    part = Part()
    for k in range(roofs):
        a, far = math.tau * k / roofs + rng.uniform(-.03, .03), rng.uniform(near, near + 90)
        wide, tall = rng.uniform(10, 24), rng.choice((9, 12, 15, 18, 24, 33))
        part.box((wide, wide * .7, tall), (middle.x + far * math.cos(a), middle.y + far * math.sin(a), tall / 2 - 2), "tile_d", turn=Matrix.Rotation(a, 3, "Z"))
    if roofs:
        part.finish("far_roofs")
    earth = Part()
    earth.face([(-600, -600, under), (700, -600, under), (700, 600, under), (-600, 600, under)], "hill_d")
    earth.finish("earth")


def deliver(entries):
    """Models that other hands have delivered: file, node, x, z, turn, y, what stands open.
    Gives back what own_colours() wants to know."""
    files = {f: street.delivered(f) for f in sorted({e[0] for e in entries})}
    for n, (f, node, x, z, turn, y, how) in enumerate(entries):
        tall = "pole_" if f == "paradero" else ""
        street.put(dict(file=f, node=node, x=x, y=-z, z=y, turn=turn, open=how, label=f"solid_{tall}{node}_{n}", solid=True), files[f][0])
    bpy.context.view_layer.update()
    return [({mesh for mesh, _, _ in parts.values() if mesh}, image) for parts, image in files.values()]


SMALL_SPLIT = ("solid_block", "far_", "earth", "road", "pavement", "marks", "solid_tree", "paper_")


def near_heavy():
    """Where the ground wants finer tiles: around whatever leaves a dark edge on it."""
    boxes = []
    for obj in scene().objects:
        if obj.type != "MESH" or obj.name.startswith(("tufts", "marks", "solid_pole", "solid_tree", "solid_block", "paper", "in_", "out_", "flight", "door", "far_")):
            continue
        c = np.array([obj.matrix_world @ V(p) for p in obj.bound_box])
        (x0, y0, z0), (x1, y1, _) = c.min(0), c.max(0)
        if z0 < .6 and (x1 - x0) * (y1 - y0) < 60:
            boxes.append((x0 - .3, -y1 - .3, x1 + .3, -y0 + .3))
    boxes = np.array(boxes or [(0, 0, 0, 0)])
    return lambda x0, z0, x1, z1: bool(((boxes[:, 0] < x1) & (boxes[:, 2] > x0) & (boxes[:, 1] < z1) & (boxes[:, 3] > z0)).any())


def one_sided():
    """Faces that look away disappear, as they do in the game."""
    for material in bpy.data.materials:
        if not material.use_nodes or not (out := next((n for n in material.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)) or not out.inputs["Surface"].links:
            continue
        tree, old = material.node_tree, out.inputs["Surface"].links[0].from_socket
        mix, clear, side = (tree.nodes.new(f"ShaderNode{kind}") for kind in ("MixShader", "BsdfTransparent", "NewGeometry"))
        tree.links.new(side.outputs["Backfacing"], mix.inputs[0])
        tree.links.new(old, mix.inputs[1])
        tree.links.new(clear.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], out.inputs["Surface"])


def see(folder, views, chosen, samples=14, rooms=()):
    """Quick pictures before anything is baked, under a cloudy sky as in the game. A view may
    bring the size of its picture."""
    one_sided()
    kit.stage(sky="B9C4CF")
    bpy.data.objects.remove(bpy.data.objects["stage_ground"])
    sun = bpy.data.objects["sun"].data
    sun.energy, sun.angle, sun.color = 2.5, math.radians(9), (1.0, .96, .90)
    lamp = bpy.data.objects.new("preview", bpy.data.lights.new("preview", "POINT"))         # rooms are dark: whoever looks brings a lamp
    lamp.data.shadow_soft_size = .5
    scene().collection.objects.link(lamp)
    for name in chosen or views:
        eye, target, lens, *size = views[name]
        lamp.data.energy = 170 if any(x0 < eye[0] < x1 and z0 < eye[1] < z1 and y0 < eye[2] < y1 for x0, z0, x1, z1, y0, y1 in rooms) else 0
        lamp.location = (eye[0], -eye[1], eye[2] + .5)
        kit.shoot(os.path.join(folder, f"{name}.png"), (eye[0], -eye[1], eye[2]), (target[0], -target[1], target[2]), lens, size=size[0] if size else (1000, 562), samples=samples)


def lifted(light, corners, rooms):
    """Rooms get more of what little light comes in: the eye gets used to them. Outer
    walls have one face on either side, so every corner tells by itself."""
    flat = corners.reshape(-1, 3)
    inside = np.zeros(len(flat), bool)
    for x0, z0, x1, z1, y0, y1 in rooms:
        inside |= (flat[:, 0] > x0 - .02) & (flat[:, 0] < x1 + .02) & (-flat[:, 1] > z0 - .02) & (-flat[:, 1] < z1 + .02) & (flat[:, 2] > y0 - .3) & (flat[:, 2] < y1 + .02)
    return np.where(inside, 1 - (1 - np.clip(light, 0, 1)) ** 2.3, light)


def glowing(zone, light, corners):
    """What the small lights add, each in its own room only and without shadows."""
    if not zone.glows:
        return light
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normal = np.repeat(normal / (np.linalg.norm(normal, axis=1, keepdims=True) + 1e-12), 3, 0)
    flat, light = corners.reshape(-1, 3), light.copy()
    for x, z, y, strength, (x0, z0, x1, z1, y0, y1) in zone.glows:
        mine = (flat[:, 0] > x0 - .03) & (flat[:, 0] < x1 + .03) & (-flat[:, 1] > z0 - .03) & (-flat[:, 1] < z1 + .03) & (flat[:, 2] > y0 - .05) & (flat[:, 2] < y1 + .05)
        if not mine.any():
            continue
        way = np.array([x, -z, y]) - flat[mine]
        far = np.linalg.norm(way, axis=1) + 1e-6
        light.reshape(-1)[mine] += strength * np.clip((way * normal[mine]).sum(1) / far, 0.06, 1) / (1 + .55 * far ** 2)
    return light


def build(zone, compose, views, entry):
    """`compose(zone)` sets everything down and gives back what deliver() did. Arguments:
    look folder [view ...] | nobake | debug path."""
    t, args = time.time(), kit.args()
    kit.reset()
    ayuelos.letters()
    more_letters()
    kit.materials()
    fresh = compose(zone)
    neutral_materials()
    bpy.context.view_layer.update()
    print("SET", round(time.time() - t, 1), "s", flush=True)
    zone.ground.lay(near_heavy(), zone.plan.SIZE)
    theirs = {mesh for meshes, _ in fresh for mesh in meshes}
    own_colours(fresh, {o.data for o in scene().objects if o.type == "MESH"} - theirs)
    shader = next(n for n in bpy.data.materials["zp_glass"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bpy.context.view_layer.update()
    if args and args[0] == "look":
        shader.inputs["Alpha"].default_value = .4
        return see(args[1], views, args[2:], rooms=zone.inside)
    shader.inputs["Alpha"].default_value = 0                # daylight comes through
    objects = [o for o in scene().objects if o.type == "MESH"]
    distant = lambda o: o.name.startswith(("far_", "earth"))
    firsts = {}
    for obj in objects:
        firsts.setdefault(obj.data, obj)
    for mesh, obj in firsts.items():
        if not obj.name.startswith(SMALL_SPLIT):
            split(mesh, *((.8, 1.2, .2) if obj.name.startswith(("in_", "out_", "flight_")) else (1.0, 1.5, .3)))
    lit = [o for o in objects if not distant(o)]
    base, order = {o: o.data for o in objects}, {mesh: i for i, mesh in enumerate(firsts)}
    packs = [arrays(mesh) for mesh in firsts]
    print("ASSEMBLED", len(objects), "objects", len(firsts), "meshes", sum(len(p["swatch"]) for p in packs), "unique", sum(len(packs[order[base[o]]]["swatch"]) for o in objects), "triangles", round(time.time() - t, 1), "s", flush=True)
    cooked = "nobake" not in args
    if cooked:
        for obj in lit:
            obj.data = obj.data.copy()
        sky()
        bake_together(lit)
        print("BAKED", round(time.time() - t, 1), "s", flush=True)
    dx, dz = zone.shift
    far_away = Matrix.Translation((dx, -dz, 0))
    instances, lamps, pieces = [], [], []
    for obj in objects:
        k = order[base[obj]]
        pack = packs[k]
        points = points_of(pack, obj.matrix_world)
        one = dict(mesh=k, name=obj.name, matrix=rows_of(far_away @ obj.matrix_world), **zone.doors.moves.get(obj.name, {}))
        if obj.name.startswith("far_"):
            one["far"] = True
        elif obj.name != "earth":
            corners = points[pack["tri"].reshape(-1, 3)]
            pieces.append((obj.name, corners, glowing(zone, lifted(baked(obj, pack), corners, zone.inside), corners) if cooked else np.full(len(pack["tri"]), .5)))
        glow = np.unique(pack["tri"].reshape(-1, 3)[pack["slot"] == GLOW])
        if "lamp" in obj.name and len(glow):
            x, y, z = points[glow].mean(0)
            one["lamp"] = len(lamps)
            lamps.append([round(float(v), 3) for v in (x + dx, z, dz - y)])
        instances.append(one)
    triangles = [(name, corners) for name, corners, _ in pieces]
    # Only furniture may lose what nothing sees: signs, frames and boards lie close before
    # the walls, and a piece of wall with its middle behind one of them would leave a hole.
    lights = encode(triangles, [[light] for *_, light in pieces], unknown=.03, drop=lambda name: name.startswith("solid_") and not name.startswith("solid_block"), largest=.8)
    settle_down(zone, triangles)
    solid = [(name, corners) for name, corners in triangles if not name.startswith(("paper_", "marks_", "tufts", "door_"))]
    layers, about = walks(zone, solid, args[args.index("debug") + 1] if "debug" in args else None)
    marks = {name: [round(x + dx, 3), y, round(z + dz, 3), yaw] for name, (x, y, z, yaw) in zone.marks.items()}
    marks |= {f"ronda_{k}": [round(x + dx, 3), 0, round(z + dz, 3), 0] for k, (x, z) in enumerate(zone.plan.WANDER, 1)}
    write(tuple(f"{zone.key}.{end}" for end in ("json", "bin", "walk.bin")), packs, lights, layers, dict(instances=instances, lamps=lamps, marks=marks, walk=about))
    for_the_game(zone, entry, lamps)
    print("DONE", round(time.time() - t, 1), "s")


def settle_down(zone, triangles):
    """Every thing to take comes to rest on what is below it, and every spot to look at
    gets the height of its floor."""
    corners = np.concatenate([c for name, c in triangles if not name.startswith(("tufts", "paper_", "door_"))]).reshape(-1, 3)
    tree = BVHTree.FromPolygons(corners.tolist(), np.arange(len(corners)).reshape(-1, 3).tolist(), all_triangles=True)
    zone.settled = []
    for key, item, x, z, y, yaw in zone.loot:
        hit = tree.ray_cast(V((x, -z, y)), V((0, 0, -1)), 4)
        if hit[0] is None:
            raise SystemExit(f"Nothing under {key}")
        if y - hit[0].z > 1.6:
            print("LOW", key, round(hit[0].z, 3), flush=True)
        zone.settled.append((key, item, x, z, hit[0].z, yaw))
    for name, x, z, y in zone.spots:
        hit = tree.ray_cast(V((x, -z, y)), V((0, 0, -1)), 4)
        if hit[0] is None or y - hit[0].z > .7:
            print("LOW", name, hit[0] and round(hit[0].z, 3), flush=True)
        zone.marks[name] = (x, round(hit[0].z, 3), z, 0.0)


def for_the_game(zone, entry, lamps):
    """src/<zone>.ts: the zone's entry in LEVELS and what one finds in it."""
    dx, dz = zone.shift
    num = lambda v: f"{round(v, 3):g}"
    powered = [min(lamps, key=lambda l: math.dist((l[0], l[2]), (x + dx, z + dz))) for x, z in entry["powered"]]
    assert len({tuple(p) for p in powered}) == len(powered), "every lamp with power is one of its own"
    cold = "".join(f", {what}: {json.dumps(entry[what])}" for what in ("candles", "cold") if entry.get(what))      # steady ones and cold tubes, by their place in the list
    doors = [f'    {{ parts: {json.dumps(parts)}, open: "Abrir {what}", close: "Cerrar {what}"{", high: true" if high else ""} }},' for parts, what, *high in zone.doors.plans]
    remarks = [f'    {{ spot: {{ mark: "{name}", ahead: 0, up: {num(up)}, radius: {num(radius)} }}, words: {json.dumps(words, ensure_ascii=False)}, line: {json.dumps(line, ensure_ascii=False)} }},' for name, up, radius, words, line in zone.remarks]
    loot = [f'  ["{key}", "{item}", {num(x + dx)}, {num(y)}, {num(z + dz)}, {num(yaw)}],' for key, item, x, z, y, yaw in zone.settled]
    (cx, cz), half = entry["centre"], entry["half"]
    folder = os.environ.get("SOURCE_OUT") or os.path.join(os.path.dirname(baker.HERE), "src")
    text = f'''// Written by tools/build_{zone.key}.py: change it there.
import type {{ ItemId }} from "./items";
import type {{ LevelPlan }} from "./levels";

/** {entry["about"]} */
export const {zone.key.upper()}: LevelPlan = {{
  district: "{zone.key}",
  files: ["{zone.key}.json", "{zone.key}.bin", "{zone.key}.walk.bin"],
  light: "sky",
  height: [{num(entry["height"][0])}, {num(entry["height"][1])}],
  sky: {{ centre: [{num(cx + dx)}, {num(cz + dz)}], half: {num(half)}, chunk: 30, powered: [{", ".join(f"[{num(l[0])}, {num(l[2])}]" for l in powered)}]{cold} }},
  late: true,
  start: "start",
  marks: {{}},
  ways: [{{ spot: {{ mark: "to_26", ahead: 1.2, up: 1, radius: 0.8 }}, words: "Ir a otra zona", level: "street" }}],
  doors: [
{chr(10).join(doors)}
  ],
  stores: [],
  remarks: [
{chr(10).join(remarks)}
  ],
}};

/** What one finds there: key, thing, metres, and how it is turned. */
export const {zone.key.upper()}_LOOT: [key: string, id: ItemId, x: number, y: number, z: number, yaw: number][] = [
{chr(10).join(loot)}
];
'''
    with open(os.path.join(folder, f"{zone.key}.ts"), "w") as f:
        f.write(text)
    print("THINGS", len(loot), "DOORS", len(doors), "REMARKS", len(remarks), flush=True)


def more_letters():
    """Accents and figures that signs need."""
    g, c, tick = kit.GLYPHS, .9, lambda x: [(x - .5, 7.3), (x + .5, 8.3)]
    g.setdefault("9", (4, [[(0, c), (c, 0), (4 - c, 0), (4, c), (4, 6 - c), (4 - c, 6), (c, 6), (0, 6 - c), (0, 2.6 + c), (c, 2.6), (4, 2.6)]]))
    for letter, base, x in (("Á", "A", 2), ("Ó", "O", 2), ("Ú", "U", 2), ("É", "E", 1.8), ("Í", "I", 0)):
        g.setdefault(letter, (g[base][0], g[base][1] + [tick(x)]))
    g.setdefault("Ñ", (4, g["N"][1] + [[(.6, 7.4), (1.5, 8.1), (2.5, 7.4), (3.4, 8.1)]]))
    g.setdefault(".", (.3, [[(0, 0), (.3, 0)]]))
    g.setdefault(",", (.3, [[(.3, .3), (0, -.9)]]))
    g.setdefault("?", (4, [[(0, 5), (c, 6), (4 - c, 6), (4, 6 - c), (4, 3.9), (2, 2.6), (2, 1.7)], [(2, .3), (2, 0)]]))
    g.setdefault("+", (3.6, [[(0, 3), (3.6, 3)], [(1.8, 1.2), (1.8, 4.8)]]))
    g.setdefault("W", (5, [[(0, 6), (1.2, 0), (2.5, 4), (3.8, 0), (5, 6)]]))
    g.setdefault("K", (4, [[(0, 0), (0, 6)], [(4, 6), (0, 2.6)], [(1.4, 3.8), (4, 0)]]))
