"""Bake Hayuelos for the browser after the real place: the mall between Calle 20, Calle 22,
the Avenida Ciudad de Cali and Carrera 82, its supermarket and the houses across Carrera 82.

Outlines come from the cadastre at 0.65; heights, doors, cars and trees are as they are. The
mall and its pieces are in art/src/ayuelos_mall.py, what stands in any street in
art/src/bogota.py. Here one finds where everything stands, in metres of the plan: x to the
south-east, z to the south-west. The rest is zone.py's. Nothing under art/ is modified.

The first walk grid is the ground, with Calle 20 where it dives under its slab and the feet
of the ramps; the second one is the footbridge.

Run: Blender --background --factory-startup --python tools/build_ayuelos.py -- [look folder [view ...] | nobake] [debug path]
A view whose name ends in -b is seen under the cloudy sky of Day 23.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import zone                      # first: it sets the size of a cell for the others
from zone import Floor, Ground, Row, Zone, again, at, centred, stand

import bpy
import numpy as np
from mathutils import Matrix, Vector

import ayuelos
import ayuelos_locales as shops
import ayuelos_mall as mall
import ayuelos_refugio as refuge
import bogota
import calle
import casas
import kit
from ayuelos import GRASS, KERB
from ayuelos_mall import DECK, GARAGE, dip, lift
from ayuelos_mall import WIDE as HALF_ROAD

mall.colours()                   # before the zone builds its palette
OVER = 2.3                       # feet higher than this are on the footbridge
COARSE = 2 / 11                  # cells of the walk grids: at 1 / 6 the file is over 10 MB
SQUARE = (-5, -38.5, 51.5, 71)   # what the piece square() covers
DIVE = (38, 107.5, 144, 134)     # and dive(), besides the garage

# What the ground is, painted one over the other. See zone.Ground.
PAINT = [
    ("W", -44, -90, 200, 214),
    ("R", -26, -90, -17, 214), ("R", -14, -90, -5, 214), ("G", -17, -90, -14, -47), ("G", -17, -20, -14, 105), ("G", -17, 137, -14, 214), ("R", -17, -47, -14, -20), ("R", -17, 105, -14, 137),      # the median, open where buses turn
    ("E", -4.5, -90, 200, -46), ("R", -5, -46, 200, -38.5),
    ("X", *SQUARE), ("W", -5, -38.5, -1.5, 0), ("W", -5, 6.5, -1.5, 56),
    ("X", 5.5, 70.5, 137, 98.5), ("X", 62, 98.5, 137, 99.5), ("X", 70, -32.5, 144, 76), ("X", 51.5, -22, 112, 1.5), ("X", 47.5, 2, 70, 73),
    ("G", 137.5, 27.5, 144.5, 60), ("W", 137.5, 60, 144.5, 64.5), ("W", 137.5, 70.5, 144.5, 76), ("G", 44, 99.5, 62, 107),
    ("R", -5, 112.5, 38, 118.5), ("R", -5, 120, 38, 126), ("W", 2, 118.5, 38, 120), ("R", -5, 118.5, 2, 120),
    ("C", *DIVE), ("C", 62, 99.5, 137, 107.5),
    ("R", 144, 112.5, 160, 118.5), ("R", 144, 120, 160, 126),
    ("R", 160, -38.5, 167, 214), ("G", 167, -38.5, 170.5, 102), ("G", 167, 108, 170.5, 214),
    ("G", 2.5, 129, 11.5, 214), ("A", 12, 141, 47, 214), ("X", 41, 160.5, 47, 211.5), ("X", 47, 134.5, 118.5, 214), ("X", 18.5, 129.5, 38.5, 139),
    ("E", 119, 134, 137, 214), ("G", 139, 139, 157.5, 214), ("P", 139, 151.5, 157.5, 153.5), ("P", 147.5, 153.5, 149, 214),
    ("G", 173.5, 104, 200, 214), ("W", 173.5, 118, 178, 122),
]
PAINT = [(k, *(float(v) for v in r)) for k, *r in PAINT]
# Where a road goes on in a piece of its own, and there is no kerb across it.
MOUTHS = [(-5.6, 57, -4.4, 64), (-5.6, .1, -4.4, 6.6), (37.4, 112.5, 38.6, 118.5), (37.4, 120, 38.6, 126), (143.4, 112.5, 144.6, 118.5), (143.4, 120, 144.6, 126), (33.6, -39.1, 40.4, -37.9)]
WAY, SLIP = (np.array([(x, z) for x, z, _ in mall.along(points, 1.0)]) for points in (mall.RAMP, mall.LANE))


def relief(xs, zs, height):
    """Heights where the ground is a piece: the square with its ways, and Calle 20."""
    height = np.array(height, float)
    x0, z0, x1, z1 = SQUARE
    inside = (xs > x0) & (xs < x1) & (zs > z0) & (zs < z1)
    if inside.any():
        spots = np.stack([xs[inside], zs[inside]], 1)
        def near(line):
            far, which = np.full(len(spots), 1e9), np.zeros(len(spots), int)
            for k, p in enumerate(line):
                d = np.hypot(*(spots - p).T)
                which, far = np.where(d < far, k, which), np.minimum(d, far)
            return far, which
        far, k = near(WAY)
        ahead = WAY[np.minimum(k + 1, len(WAY) - 1)] - WAY[np.maximum(k - 1, 0)]
        off = spots - WAY[k]
        lawn = ahead[:, 0] * off[:, 1] - ahead[:, 1] * off[:, 0] < 0
        h = np.where(far < HALF_ROAD, 0, np.where(lawn, GRASS, KERB))
        h = np.where((near(SLIP)[0] < 3.3) & lawn & (far > HALF_ROAD), .165, h)
        h = np.where((spots[:, 0] < -1.5) & (spots[:, 1] < 56) & (h == GRASS), KERB, h)
        height[inside] = h
    deep = np.interp(xs, *zip(*[(x, dip(x)) for x in np.arange(36, 146, .5)]))
    x0, z0, x1, z1 = DIVE
    street = (xs > x0) & (xs < x1) & (zs >= z0) & (zs < z1)
    road = ((zs > 112.5) & (zs < 118.5)) | ((zs > 120) & (zs < 126))
    mouth = (xs > 122) & (xs < 134) & (zs < 112.5)
    height = np.where(street, deep + np.where(road, 0, np.where(mouth, .015, KERB)), height)
    return np.where((xs > 62) & (xs < 137) & (zs > GARAGE) & (zs < z0), deep, height)


def stones(part, x0, y0, x1, y1):
    """Kerb stones with four faces each: ayuelos.kerb() rounds every edge, and this zone has
    more than two kilometres of kerb."""
    wall = ayuelos.Wall(part, (x0, y0), (x1, y1))
    count, top = max(1, round(wall.long / 1.6)), KERB + .012
    for k in range(count):
        a, b, tone = wall.long * k / count, wall.long * (k + 1) / count, "kerb" if k % 2 else "kerb_dk"
        for (v, d), (w, e) in (((-.05, 0), (top - .03, 0)), ((top - .03, 0), (top, -.03)), ((top, -.03), (top, -.22)), ((top, -.22), (GRASS - .02, -.22))):
            part.face([wall.at(a, v, d), wall.at(b, v, d), wall.at(b, w, e), wall.at(a, w, e)], tone)


class Streets(Ground):
    """Ground whose kerbs leave the mouths of the ways open. Its tiles are large where nothing
    stands on them, and larger still where nobody goes: this zone is 200 metres long."""

    def lay(self):
        grid, near, (PX0, PZ0, _, _), (X0, Z0, X1, Z1), HALF = self.grid, self.near, self.frame, self.walk, zone.HALF
        rng, (rows, cols), parts, wide = random.Random(8), grid.shape, {}, round(zone.CHUNK / HALF)
        left, above, right, below = self.around

        def tile(i, j, n):
            kind = grid[j, i]
            colors, weights = self.shades[kind]
            x, y, z, s = PX0 + i * HALF, -(PZ0 + j * HALF), self.heights[kind], n * HALF
            parts.setdefault((kind, i // wide, j // wide), kit.Part()).face([(x, y - s, z), (x + s, y - s, z), (x + s, y, z), (x, y, z)], rng.choices(colors, weights)[0])

        def split(i, j, n):
            block = grid[j:j + n, i:i + n]
            x, z = PX0 + i * HALF, PZ0 + j * HALF
            outside = not (X0 - left - n * HALF < x < X1 + right and Z0 - above - n * HALF < z < Z1 + below)
            same = block.size and (block == block[0, 0]).all() and block.shape == (n, n)
            if same and (n == 1 or outside or (n <= 4 and not near[j:j + n, i:i + n].any())):
                if block[0, 0] not in "XC":
                    tile(i, j, n)
            elif n > 1 and block.size:
                for b in (j, j + n // 2):
                    for a in (i, i + n // 2):
                        split(a, b, n // 2)

        for j in range(0, rows, 8):
            for i in range(0, cols, 8):
                split(i, j, 8)
        piece = lambda p: parts.setdefault(("K", int((p.x - PX0) / zone.CHUNK), int((-p.y - PZ0) / zone.CHUNK)), kit.Part())

        def kerb(p, q):                              # the street is to the right of the way
            a, b = Vector(p), Vector(q)
            count = max(1, round((b - a).length / .5))
            open_ = [any(u0 < m.x < u1 and v0 < -m.y < v1 for u0, v0, u1, v1 in MOUTHS) for m in (a.lerp(b, (k + .5) / count) for k in range(count))]
            k = 0
            while k < count:
                n = k
                while n < count and open_[n] == open_[k] and n - k < 48:
                    n += 1
                if not open_[k]:
                    u, v = a.lerp(b, k / count), a.lerp(b, n / count)
                    stones(piece(u), u.x, u.y, v.x, v.y)
                k = n

        def edges(here, there, axis):
            """Every run of cells along which `here` meets `there`, as (line, first, last + 1)."""
            lines = here & there if axis == 0 else (here & there).T
            for k in np.nonzero(lines.any(1))[0]:
                on = np.nonzero(lines[k])[0]
                for run in np.split(on, np.nonzero(np.diff(on) > 1)[0] + 1):
                    yield k, run[0], run[-1] + 1

        def spot(axis, across, along):
            return (PX0 + along * HALF, -(PZ0 + across * HALF)) if axis == 0 else (PX0 + across * HALF, -(PZ0 + along * HALF))

        low, tall = grid == "R", np.vectorize(self.heights.get)(grid)
        for axis in (0, 1):
            first, second = (lambda t: t[:-1], lambda t: t[1:]) if axis == 0 else (lambda t: t[:, :-1], lambda t: t[:, 1:])
            for side, (here, there) in enumerate(((first(low), ~second(low)), (~first(low), second(low)))):
                for k, a, b in edges(here, there, axis):
                    p, q = spot(axis, k + 1, a), spot(axis, k + 1, b)
                    kerb(*((q, p) if (axis == 0) == (side == 0) else (p, q)))
            # And a low edge between grass and paving.
            up, down = first(tall), second(tall)
            own = np.isin(grid, ("X", "C"))                       # these have a piece of their own
            dry = ~first(low) & ~second(low) & ~first(own) & ~second(own)
            for higher in (True, False):
                step = (up - down > .01) if higher else (down - up > .01)
                for k, a, b in edges(step, dry, axis):
                    for c in range(a, b, 8):
                        d = min(b, c + 8)
                        p, q = spot(axis, k + 1, c), spot(axis, k + 1, d)
                        if axis == 1:
                            p, q = q, p
                        p, q = (p, q) if higher else (q, p)
                        hi, lo = max(up[k, c], down[k, c]) if axis == 0 else max(up[c, k], down[c, k]), min(up[k, c], down[k, c]) if axis == 0 else min(up[c, k], down[c, k])
                        piece(Vector(p)).face([(*p, lo - .02), (*q, lo - .02), (*q, hi), (*p, hi)], "slab_b")
        for (kind, i, j), part in parts.items():
            centred(part.finish(f"{self.names.get(kind, 'pavement_kerb')}_{i}_{j}"))

    def kind(self, x, z):
        i, j = int((x - self.frame[0]) / zone.HALF), int((z - self.frame[1]) / zone.HALF)
        return self.grid[j, i] if 0 <= j < self.grid.shape[0] and 0 <= i < self.grid.shape[1] else "X"


GROUND = Streets(
    frame=(-44, -90, 200, 214), walk=(-31, -50, 189, 210), paint=PAINT, relief=relief, around=(4, 8, 4, 6),
    shades={"R": (("road",), (1,)), "A": (("road", "cobble_b"), (12, 1)), "W": (("pave", "pave_b"), (3, 2)), "P": (("pave_b", "slab_b"), (3, 1)), "G": (("lawn",), (1,)), "E": (("adobe_dk", "cover_dk"), (30, 1))},
)


# -- what lies on the ground ----------------------------------------------------------------
# x0, z0, x1, z1 and the edge of its slabs; None: as wide as the lines of a car park.
SLABS = [
    (-33, -50, -26, 184, .9), (-5, -38.5, -1.5, 57, .6), (-1.5, -38.5, 47.5, 71, .9), (-5, 71, 5.5, 112.5, .6), (5.5, 98.5, 44, 112.5, .6), (-5, 126, 2.5, 184, .6), (2.5, 126, 47, 141, .7),
    (51.5, -38.5, 160, -22, .9), (137, 60, 160, 112.5, .48), (144.5, -33, 160, 60, .48), (137, 126, 160, 139, .7), (157.5, 139, 160, 184, .7), (170.5, -38.5, 173.5, 184, .7), (167, 102, 170.5, 108, .7), (2, 118.5, 38, 120, .75), (144, 118.5, 160, 120, .75),
]


def flat(part, x0, z0, x1, z1, y, color):
    part.face([(x0, -z1, y), (x1, -z1, y), (x1, -z0, y), (x0, -z0, y)], color)


def joints():
    """The slabs of the pavements, told by the lines between them."""
    part, step = {}, 2.4
    piece = lambda x, z: part.setdefault((int(x // 40), int(z // 40)), kit.Part())
    x0, z0, x1, z1 = SQUARE
    xs, zs = np.meshgrid(np.arange(x0 + .1, x1, .2), np.arange(z0 + .1, z1, .2))
    stone = np.abs(relief(xs, zs, np.zeros(xs.shape)) - KERB) < .004                      # where the square is not road nor lawn
    inside = lambda x, z: x0 < x < x1 and z0 < z < z1 and stone[min(int((z - z0) / .2), stone.shape[0] - 1), min(int((x - x0) / .2), stone.shape[1] - 1)]
    paved = lambda x, z: GROUND.kind(x, z) == "W" or (GROUND.kind(x, z) == "X" and inside(x, z))
    for u0, v0, u1, v1, size in SLABS:
        w = .022 if size < .8 else .03
        for along in (0, 1):
            a0, a1, b0, b1 = (u0, u1, v0, v1) if along else (v0, v1, u0, u1)
            for k in range(1, round((b1 - b0) / size)):
                b, a = b0 + (b1 - b0) * k / round((b1 - b0) / size), a0
                while a < a1 - .01:
                    e = min(a1, a + step)
                    x, z = ((a + e) / 2, b) if along else (b, (a + e) / 2)
                    ends = [(a + .3, b), (e - .3, b)] if along else [(b, a + .3), (b, e - .3)]
                    if paved(x, z) and all(paved(*p) for p in ends):
                        flat(piece(x, z), *((a, b - w / 2, e, b + w / 2) if along else (b - w / 2, a, b + w / 2, e)), KERB + .005, "cobble_a")
                    a = e
    for (i, j), p in part.items():
        centred(p.finish(f"marks_joints_{i}_{j}"))


def wear():
    """Mended asphalt, cracks, manholes, grates along the kerbs and the edges of the grass."""
    rng, part = random.Random(23), {}
    piece = lambda x, z: part.setdefault((int(x // 45), int(z // 45)), kit.Part())
    roads = [(-26, -50, -17, 184), (-14, -50, -5, 184), (-5, -46, 181, -38.5), (160, -38, 167, 184), (-4, 112.5, 38, 118.5), (-4, 120, 38, 126), (144.5, 112.5, 160, 118.5), (13, 142, 40, 208)]
    for x0, z0, x1, z1 in roads:
        area, high = (x1 - x0) * (z1 - z0), KERB if x0 == 13 else 0
        for n in range(round(area / 60)):
            x, z = rng.uniform(x0 + 1.4, x1 - 1.4), rng.uniform(z0 + 1.4, z1 - 1.4)
            long = rng.uniform(.6, 2.2)
            size = (rng.uniform(.4, .9), long) if z1 - z0 > x1 - x0 else (long, rng.uniform(.4, .9))
            bogota.patch(piece(x, z), x, -z, high + .004 + .001 * (n % 3), *size, rng.uniform(-.08, .08), n, rng.choice(("cobble_d", "cobble_b")))
        for n in range(round(area / 90)):
            x, z = rng.uniform(x0 + 1.2, x1 - 1.2), rng.uniform(z0 + 1.2, z1 - 1.2)
            bogota.oil(piece(x, z), x, -z, high + .0085, rng.uniform(.14, .5), n)
        for n in range(round(area / 40)):
            x, z = rng.uniform(x0 + 1, x1 - 1), rng.uniform(z0 + 1, z1 - 1)
            bogota.crack(piece(x, z), x, -z, high + .009, rng.uniform(2, 6), n + round(x0))
        for n in range(max(1, round(area / 420))):
            x, z = rng.uniform(x0 + 1.5, x1 - 1.5), rng.uniform(z0 + 1.5, z1 - 1.5)
            bogota.manhole(piece(x, z), x, -z, high + .010)
        if high == 0 and z1 - z0 > 20:                                       # grates of the drains
            for z in np.arange(z0 + 9, z1 - 4, 24):
                for x in (x0 + .32, x1 - .32):
                    flat(piece(x, z), x - .2, z - .45, x + .2, z + .45, .010, "joint")
                    for k in range(6):
                        flat(piece(x, z), x - .17, z - .40 + k * .14, x + .17, z - .34 + k * .14, .013, "steel_dk")
    for x, z in ((0, 134), (1.2, 158), (-3, 80), (150, 66), (155.6, 30), (147.5, 8), (152, 108), (171.8, 30), (30, 105)):   # covers in the pavement
        flat(piece(x, z), x - .55, z - .55, x + .55, z + .55, KERB + .007, "cobble_d")
        flat(piece(x, z), x - .47, z - .47, x + .47, z + .47, KERB + .009, "pave_b")
    # Pale lines across the pavement of the avenue, and the bands of brick on Carrera 82.
    for z in range(131, 184, 7):
        flat(piece(0, z), -4.7, z, 2.4, z + .16, KERB + .008, "stone_lt")
    for z in np.arange(-30, 112, 9.4):
        for d in (0, .62):
            flat(piece(150, z), 145.2, z + d, 159.7, z + d + .36, KERB + .008, "brick_b")
    for x0, z0, x1, z1 in ((144.8, -32.9, 159.7, -24.5),):                  # the red paving beside the last tower
        for k in range(12):
            flat(piece(150, -28), x0, z0 + (z1 - z0) * k / 12 + .02, x1, z0 + (z1 - z0) * (k + 1) / 12 - .02, KERB + .010, ("brick_b", "brick_c")[k % 2])
    for n, (x, z) in enumerate([(x, z) for _, x, z, *_ in VEHICLES if -50 < z < 178 and not 62 < x < 137]):       # under what has stood there for weeks
        bogota.oil(piece(x, z), x + .3 * (n % 3 - 1), -z - .8 * (n % 2), (KERB if 12 < x < 47 and z > 140 else 0) + .0085, .32 + .06 * (n % 4), n + 50)
    lawns(piece)
    # Bare earth and dry grass where people cut the corner.
    grass = GROUND.grid == "G"
    edge = grass & ~(np.roll(grass, 1, 0) & np.roll(grass, -1, 0) & np.roll(grass, 1, 1) & np.roll(grass, -1, 1))
    spots = [(GROUND.frame[0] + (i + .5) * zone.HALF, GROUND.frame[1] + (j + .5) * zone.HALF) for j, i in zip(*np.nonzero(edge))]
    for x, z in rng.sample([p for p in spots if -20 < p[0] < 174 and -48 < p[1] < 184], 420):
        bogota.patch(piece(x, z), x, -z, GRASS + .006, rng.uniform(.3, .9), rng.uniform(.3, .9), rng.uniform(0, 3), rng.randrange(999), rng.choice(("cover_dk", "adobe_dk", "hill_c", "hill_a")))
    for (i, j), p in part.items():
        centred(p.finish(f"marks_wear_{i}_{j}"))


PATHS = [                        # where people cross the grass instead of going round it
    [(-1.5, -33), (6, -28.5), (13, -20), (21, -14), (30, -9), (40, -4)], [(35, -38), (27, -27), (19, -15.5), (12, -2), (3, 5)], [(-1.5, 12), (5, 21), (9, 32), (17, 41)], [(-1.5, 40), (6, 38.5), (15, 41)],
    [(-15.4, -20), (-15.7, -4), (-15.2, 14), (-15.8, 32), (-15.4, 50), (-15.6, 70), (-15.3, 92), (-15.6, 108)], [(-15.6, 134), (-15.2, 150), (-15.7, 172)], [(-17, 30), (-14, 33)], [(-17, 58), (-14, 56)],
    [(3, 136), (8, 146), (6, 158), (9, 170), (4, 178)], [(140, 142), (147, 149), (156, 152)], [(142, 165), (147, 168), (154, 162), (157, 170)], [(168.8, -30), (168.4, -10), (169, 14)], [(168.8, 40), (168.5, 62), (169, 84)], [(140, 29), (141.5, 42), (140.4, 58)],
]


def lawns(piece):
    """Grass that nobody has watered or mown: paths, dry patches and what was thrown away."""
    rng, step = random.Random(77), .5
    xs, zs = np.meshgrid(np.arange(-19, 174, step), np.arange(-50, 184, step))
    kinds = np.vectorize(GROUND.kind)(xs, zs)
    x0, z0, x1, z1 = SQUARE
    square = (xs > x0) & (xs < x1) & (zs > z0) & (zs < z1)
    level = relief(xs, zs, np.where(kinds == "G", GRASS, 9.0))
    grass = np.where(square, np.abs(level - GRASS) < .004, kinds == "G")
    on = lambda x, z: 0 <= (j := int((z + 50) / step)) < grass.shape[0] and 0 <= (i := int((x + 19) / step)) < grass.shape[1] and grass[j, i]
    around = lambda x, z, r: all(on(x + r * a, z + r * b) for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1), (0, 0)))
    for line in PATHS:                                                       # trodden earth, its edges uneven
        p = [Vector((x, z)) for x, z in line]
        spots = [a.lerp(b, k / 8) for a, b in zip(p, p[1:]) for k in range(8)] + p[-1:]
        side = [(b - a).normalized().orthogonal() for a, b in zip(spots, spots[1:])]
        wide = [rng.uniform(.26, .58) for _ in spots]
        for k, (a, b) in enumerate(zip(spots, spots[1:])):
            n, m = side[k], side[min(k + 1, len(side) - 1)]
            for grow, up, tone in ((1.6, .005, "frond"), (1.0, .008, "cover_dk")):
                ring = [a - n * wide[k] * grow, b - m * wide[k + 1] * grow, b + m * wide[k + 1] * grow, a + n * wide[k] * grow]
                if all(on(*v) for v in ring):
                    f = piece(a.x, a.y).face([(v.x, -v.y, GRASS + up) for v in ring], tone)
                    f.normal_update()
                    if f.normal.z < 0:
                        f.normal_flip()
    free = [(xs[j, i], zs[j, i]) for j, i in zip(*np.nonzero(grass))]
    for n, (x, z) in enumerate(rng.sample(free, min(len(free), round(len(free) * step * step / 11)))):
        r = rng.uniform(.4, 1.5)
        while r > .3 and not around(x, z, r):
            r *= .7
        if r > .3:
            turn, long, count = rng.uniform(0, 3), rng.uniform(.55, 1), rng.randint(8, 11)
            for grow, tone in ((1, rng.choice(("frond", "hill_c", "hill_a"))), (.5, "cover_dk" if n % 4 == 0 else None)):
                spots = [(grow * r * rng.uniform(.62, 1.0) * math.cos(math.tau * k / count), grow * r * long * rng.uniform(.62, 1.0) * math.sin(math.tau * k / count)) for k in range(count)]
                if tone:
                    piece(x, z).face([(x + u * math.cos(turn) - v * math.sin(turn), -z + u * math.sin(turn) + v * math.cos(turn), GRASS + .002 + .001 * (n % 3) + (grow < 1) * .002) for u, v in spots], tone)
    # Cans, bottles, cups and wrappers: small, but there are many.
    for n, (x, z) in enumerate(rng.sample(free, 150)):
        part, turn = piece(x, z), Matrix.Rotation(rng.uniform(0, 3), 3, "Z")
        size, tone = rng.choice((((.07, .13, .06), "steel"), ((.08, .24, .07), "cart_green"), ((.10, .10, .09), "plate"), ((.22, .16, .012), "card"), ((.17, .12, .012), "zocalo_red"), ((.26, .20, .03), "plate")))
        part.box(size, (x, -z, GRASS + size[2] / 2), tone, turn=turn)


def fallen():
    """What stood on the grass beside the place where one arrives, and no longer stands."""
    sign_ = bpy.data.objects["solid_pole_sign_bus"]
    again(sign_, "solid_pole_sign_down", -15.4, -13.4, 0).matrix_world = at(-15.4, -13.4, 205, GRASS + .10) @ Matrix.Rotation(math.radians(-86), 4, "X")
    part = kit.Part()                                # the hoarding of the mall, its two posts bent at the foot
    wall = ayuelos.Wall(part, (-2.6, 0), (2.6, 0), 0)
    wall.slab(0, 5.2, 0, 2.5, "plate", .05, -.05)
    wall.slab(.12, 5.08, .12, 2.38, "clad", .07, 0)
    for words, v, size in (("HAYUELOS", 1.72, .62), ("TODO DICIEMBRE", 1.02, .34), ("ABIERTO HASTA LAS 10", .52, .26)):
        wall.words(words, 2.6, v, size, "plate", .078, 1.5)
    for u in (.9, 4.3):
        ayuelos.bar(part, wall.at(u, 0, -.12), wall.at(u, -1.5, -.12), .06, "steel_dk")
        ayuelos.bar(part, wall.at(u, 0, -.12), wall.at(u, 2.4, -.12), .05, "steel_dk")
        ayuelos.bar(part, wall.at(u, -1.5, -.12), wall.at(u + .1, -1.72, -.55), .06, "steel_dk")
    stand(part, "solid_hoarding", 5.6, -31.6, 0, GRASS).matrix_world = at(5.6, -31.6, -24, GRASS + .62) @ Matrix.Rotation(math.radians(-74), 4, "X")


def marks():
    """Lines on the asphalt, faded and broken."""
    parts, rng = {}, random.Random(4)

    def stripe(x0, z0, x1, z1, color="bus_grey", y=.012, worn=.14):
        part = parts.setdefault((int(x0 // 45), int(z0 // 45)), kit.Part())
        along = z1 - z0 > x1 - x0
        long, a = (z1 - z0 if along else x1 - x0), 0.0
        while a < long - .01:
            e = min(long, a + rng.uniform(.5, 1.6))
            if rng.random() > worn:
                flat(part, *((x0, z0 + a, x1, z0 + e) if along else (x0 + a, z0, x0 + e, z1)), y, color if rng.random() < .8 else "cobble_c")
            a = e + rng.choice((0, 0, .05))

    for x in (-21.5, -9.5):
        for z in range(-70, 200, 5):
            stripe(x - .06, z, x + .06, z + 2.4)
    for x in (-25.6, -17.5, -13.6, -5.5):
        for z in range(-50, 184, 12):
            if not (x == -5.5 and (-2 < z + 6 < 10 or 52 < z + 6 < 70 or 106 < z + 6 < 132)) and not (-18 < x < -13 and (z < -20 or 98 < z < 133)):
                stripe(x - .05, z, x + .05, z + 11.6, worn=.3)
    for z in range(-70, 200, 5):
        if not 104 < z < 130:
            stripe(163.44, z, 163.56, z + 2.4, "yellow")
    for x in range(-2, 178, 5):
        stripe(x, -42.3, x + 2.4, -42.18)
    for x in (*range(-2, 36, 6), 146, 152):
        for z in (115.5, 123):
            stripe(x, z - .07, x + 2.4, z + .07)
    # Where one turns round: two arcs with their arrow, and the word before them.
    for z, way in ((121, 1), (-34, -1)):
        part = parts.setdefault((-1, int(z // 45)), kit.Part())
        for r, tone in ((4.6, "bus_grey"), (9.6, "bus_grey")):
            for k in range(18):
                if rng.random() < .82:
                    q = lambda t, d: (-15.5 - (r + d) * math.cos(t) * way, -(z + (r + d) * math.sin(t) * way), .013)
                    a, b = math.pi * k / 18, math.pi * (k + .72) / 18
                    f = part.face([q(a, -.06), q(b, -.06), q(b, .06), q(a, .06)], tone)
                    f.normal_update()
                    if f.normal.z < 0:
                        f.normal_flip()
        x = -21.5 if way > 0 else -9.5
        kit.text(part, "RETORNO", .9, kit.frame((x, -(z - 15 * way), .014), (-way, 0, 0), (0, -way, 0)), "bus_grey", weight=1.5)
    # The hatching where Calle 20 leaves the avenue, and its zebra.
    stripe(-9.05, 129, -8.9, 152, "plate")
    for k in range(7):
        stripe(-8.7, 130 + k * 3.3, -5.7, 130.75 + k * 3.3, "plate", worn=.05)
    for z in (*np.arange(112.9, 118.2, 1.0), *np.arange(120.3, 125.7, 1.0)):
        stripe(28, z, 31.4, z + .5, "plate", worn=.05)
        stripe(152, z, 155.4, z + .5, "plate", worn=.05)
    for x in np.arange(160.5, 166.8, 1.0):
        stripe(x, 103.2, x + .5, 106.6, "plate", worn=.05)
        stripe(x, 20, x + .5, 23.2, "plate", worn=.05)
    for x in (*np.arange(-25.6, -17.2, 1.0), *np.arange(-13.6, -5.2, 1.0)):
        stripe(x, 52.5, x + .5, 55.8, "plate", worn=.05)
    for z in np.arange(143.6, 188, 2.9):                                    # places to park
        for x in (13.2, 33.4):
            stripe(x, z, x + 4.8, z + .10, "yellow_dk", KERB + .012)
    ring = 30                                                                # the yellow oval before the glass tower
    oval = parts.setdefault((3, -1), kit.Part())
    for k in range(ring):
        if rng.random() < .9:
            q = lambda t, r: (152.4 + 4.2 * r * math.cos(t), 6 - 8.4 * r * math.sin(t), KERB + .013)
            a, b = math.tau * k / ring, math.tau * (k + 1) / ring
            f = oval.face([q(b, 1), q(a, 1), q(a, .87), q(b, .87)], "yellow_dk")
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
    for (i, j), part in parts.items():
        centred(part.finish(f"marks_{i}_{j}"))


# -- what stands on it ------------------------------------------------------------------------
SHOPS = {                        # look: what it says, and its colours
    "asadero": ("ASADERO", dict(wall="wall_ochre", wall_dk="wall_ochre_dk", base="zocalo_red", **casas.WOOD)),
    "drogueria": ("DROGUERIA", dict(wall="wall_white", wall_dk="wall_white_dk", base="zocalo_green", **casas.GREEN)),
    "lavaseco": ("LAVASECO", dict(wall="wall_blue", wall_dk="wall_blue_dk", base="zocalo_grey", **casas.WOOD)),
    "miscelanea": ("TIENDA", dict(wall="wall_green", wall_dk="wall_green_dk", base="zocalo_red", **casas.GREEN)),
}
FRONTS = 173                     # where the houses across Carrera 82 begin
ROWS = [                         # all of them face the mall
    Row(FRONTS, 38, "asadero:ay-asadero drogueria:ay-drogueria lavaseco:ay-lavaseco verde:ay-panaderia blanca:ay-casa-1 candelaria:ay-casa-2 ocre:ay-casa-3 candelaria_b:ay-casa-4 crema:ay-casa-5 miscelanea:ay-tienda", -90),
    Row(FRONTS, -36, "candelaria blanca terracota terra_ocre", -90),
    Row(FRONTS, 13, "crema verde candelaria_b terra_ocre", -90),
]
POLES = [(171.2, z) for z in (-34, -9, 14, 37.4, 63, 88, 102, 128, 154, 178)]


def buildings():
    """The mall, the supermarket and what closes the view behind them."""
    roofs = mall.ROOFS = kit.Part()
    for name in ("corner", "spine", "body", "hall", "underpass", "supermarket", "restaurant"):
        centred(stand(getattr(mall, name)(), f"mall_{name}", 0, 0))
    mall.ROOFS = None
    stand(roofs, "marks_roofs", 0, 0)                 # only birds see them: they keep their large faces
    for n, (x, z, *_) in enumerate(mall.TOWERS):
        centred(stand(mall.tower_at(n), f"mall_tower_{n}", 0, 0))
    for piece in ("deck", "east", "west"):
        centred(stand(mall.footbridge(piece), f"bridge_{piece}", 0, 0))
    stand(mall.dive(), "pavement_dive", 0, 0)
    stand(mall.square(), "pavement_square", 0, 0)
    stand(mall.lane(), "pavement_lane", 0, 0)
    centred(stand(mall.sails(), "solid_sails", 0, 0))
    stand(mall.refuge(), "mall_refuge", 124, GARAGE, 0, dip(124) + .02)
    refuge.build()                                    # and all that is behind its doors
    shops.build()
    stand(mall.refuge_lamp(), "lamp_refuge", 124, GARAGE, 0, dip(124) + .02)
    curb = kit.Part()                                 # the yellow kerb along the square of Carrera 82
    for k in range(38):
        if k not in (12, 13, 25, 26, 33):
            curb.box((.42, 3.92, .15), (154.4, 38 - k * 4, KERB + .075), "yellow" if k % 5 else "yellow_dk", .02)
    centred(curb.finish("mall_curb"))
    # Its other side: rows of houses, flats of six storeys behind a fence and behind the houses.
    stand(ayuelos.block(20.6, 8, 3, "brick", "brick_dk", 8, "blue_wood", "FERRETERIA", bare=(2,), open_=(2,)), "block_82", 177, 1.9, -90)
    stand(ayuelos.flats(seed=1, storeys=6, brick="brick", dark="brick_dk", way=True), "flats_open", 182.6, 113, -90)      # one can go into this one
    flat_ = stand(ayuelos.flats(seed=2, storeys=6, brick="brick", dark="brick_dk"), "flats_0", 182.6, 130, -90)
    front = lambda x, z, turn: at(x, z, turn) @ Vector((0, -5.5, 0))
    spot = front(182.6, 130, -90)
    boards = stand(ayuelos.flats_boards(2), "boards_flats_0", spot.x, -spot.y, -90)
    for n, z in enumerate((147, 164, 181), 1):
        again(flat_, f"flats_{n}", 182.6, z, -90)
        spot = front(182.6, z, -90)
        again(boards, f"boards_flats_{n}", spot.x, -spot.y, -90)
    for n, z in enumerate((-30, -8, 14, 36, 58, 80), 5):
        again(flat_, f"flats_{n}", 193.5, z, -90)
    centred(stand(ayuelos.fence(77, (14.6, 18.4)), "solid_fence_flats", 173.4, 103.4, -90))
    stand(ayuelos.porteria(), "porteria", 175.8, 124.4, -90)
    # Behind the supermarket: a wall of grey blocks, the tank and the mast of the telephones.
    for name, long, x, z, turn in (("a", 46, 137, 180.2, 90), ("b", 18.3, 137, 134.3, 180)):
        centred(stand(mall.grey_wall(long), f"solid_wall_grey_{name}", x, z, turn))
    centred(stand(mall.tank(), "mall_tank", 124.6, 158))
    centred(stand(mall.fuel(), "mall_fuel", 30, 196, 180, KERB))
    for name, long, x, z, turn in (("park", 23, 137, 180.4, 0), ("cars", 34.8, 12, 209.6, 0), ("gap", 1.2, 173.2, 36.8, -90)):
        centred(stand(ayuelos.brick_wall(long), f"solid_wall_{name}", x, z, turn))
    # Behind the pavement on the other side of the avenue.
    rng, z, made = random.Random(6), -86.0, []
    names = iter(("REPUESTOS", "LLANTAS", "PARQUEADERO", "PINTURAS", "", "CERRAJERIA", "CARPINTERIA", "", "REPUESTOS", "LAVADERO", "", "BODEGA"))
    paints = (("brick_b", "brick_dk"), ("wall_white", "wall_white_dk"), ("brick", "brick_dk"), ("wall_ochre", "wall_ochre_dk"), ("wall_blue", "wall_blue_dk"), ("wall_terra", "wall_terra_dk"))
    for n in range(12):
        wide = rng.choice((14.0, 16.0, 17.0))
        made.append((stand(ayuelos.block(wide, 7, rng.choice((2, 3, 3, 4)), *paints[n % 6], n, rng.choice(("zocalo_red", "blue_wood", "cart_green")), next(names), bare=(1, 3)), f"block_west_{n}", -36.6, z + wide / 2, 90), wide))
        z += wide
    for n, k in enumerate((3, 1, 6, 2, 9, 5, 7)):
        first, wide = made[k]
        again(first, f"block_west_{n + 12}", -36.6, z + wide / 2, 90)
        z += wide
    brick = (("brick_c", "brick_dk"), ("brick_b", "brick_dk"))
    for n, (wide, deep, storeys, x, z, turn) in enumerate((
        (22, 8, 4, -15.5, -82, 0), (24, 8, 5, 162, -74, 0), (30, 8, 5, -15.5, 204, 180), (26, 8, 4, 163, 204, 180),       # ends of the streets
        (15, 10, 6, 14, -76, 0), (17, 10, 8, 38, -80, 0), (15, 10, 7, 62, -76, 0), (16, 10, 6, 88, -79, 0), (15, 10, 8, 112, -77, 0), (15, 10, 7, 134, -78, 0),
        (18, 9, 6, 143, 206, 180), (24, 8, 4, 202, -44, -90),
    )):
        color = brick[n % 2] if n > 3 else paints[(n * 5 + 2) % 6]
        stand(ayuelos.block(wide, deep, storeys, *color, n + 20, bare=() if n < 2 else (1, 3)), f"block_{n}", x, z, turn)
    # Over the roofs to the west and the south: flats of seven, eight and twelve storeys.
    low, mid, high = (stand(ayuelos.far_tower(*size, n + 1, ("brick_c", "brick", "brick_b")[n], "brick_dk"), f"marks_tower_{n}", x, z, 90) for n, (size, x, z) in enumerate((((20, 13, 7), -66, 40), ((17, 15, 8), -70, 78), ((21, 17, 12), -103, 232))))
    for n, (first, x, z, turn) in enumerate((
        (mid, -68, -30, 90), (low, -74, 4, 90), (low, -66, 104, 90), (mid, -88, 118, 90), (low, -70, 140, 90), (low, -92, 160, 100), (mid, -66, 180, 100), (low, -80, 214, 110), (mid, -30, 236, 150), (low, 44, 262, 180), (mid, 100, 258, 180), (low, 150, 240, 180), (mid, 190, 236, 200),
        (low, 214, 20, 270), (mid, 216, 92, 270), (low, 214, 150, 270), (high, -62, 262, 150), (high, -120, 262, 130),
    ), 3):
        again(first, f"marks_tower_{n}", x, z, turn)
    # The works of the train behind their sheets, along Calle 22.
    first = centred(stand(ayuelos.sheets(40, 3), "solid_sheets_a", 36, -46.4, 180))
    for n, x in enumerate((76, 116, 156, 196)):
        again(first, f"solid_sheets_{'bcde'[n]}", first.matrix_world.translation.x + x - 36, -first.matrix_world.translation.y)
    site = centred(stand(ayuelos.works(), "works", 40, -54))
    again(site, "works_2", 118, -54, 180)


VEHICLES = [                     # file, x, z, turn, what stands open
    # On the avenue and the other streets everything stands to one side: a bus of 18 metres
    # goes down it, turns where the median is open, and round the mall.
    ("taxi", -12.4, -4.5, 176, {"taxi_door_right": 50}), ("sedan", -12.4, 5.5, 183, {}), ("compacto", -12.3, 45, 177, {}), ("camioneta", -12.4, 52.5, 180, {}) , ("buseta_azul", -12.3, 76, 180.6, {}), ("taxi", -12.4, 86, 183, {}), ("camioneta", -12.3, 97, 178, {}),
    ("bus_azul", -12.2, 144, 180.4, {}), ("sedan", -12.4, 158, 178, {}), ("taxi", -12.4, 165, 183, {}),
    ("taxi", -23.8, 14, -7, {"taxi_door_right": 52}), ("buseta_azul", -24.2, 26, 0, {}), ("sedan", -24.1, 39, 3, {"sedan_boot": [55, "x"]}), ("compacto", -24.2, 50, -3, {}), ("bus_azul", -24.0, 74, 1.4, {}),
    ("compacto", -24.1, 139, 4, {}), ("camioneta", -24.1, 152, 1, {}), ("taxi", -24.0, 162, -4, {}),
    # The jam that shuts the way to the 26.
    ("bus_azul", -7.4, -57.5, 178, {}), ("taxi", -12.3, -54.4, 186, {}), ("buseta_azul", -23.6, -56, 3, {}), ("camioneta", -19.4, -54.8, -7, {}),
    # What closes the other streets.
    ("bus_articulado", -14.2, 183.0, 96, {}), ("bus_azul", 178.0, -42.4, 5, {}), ("buseta_azul", 163.4, 177.4, 84, {}),
    # Calle 22, Carrera 82 and Calle 20.
    ("sedan", 58, -44.9, -89, {}), ("compacto", 96, -44.9, 91, {}), ("camioneta", 128, -44.8, -90, {}),
    ("taxi", 166.0, -8, 178, {}), ("compacto", 166.0, 34, 2, {}), ("sedan", 166.0, 62, 182, {"sedan_door_left": -48}), ("camioneta", 166.0, 94, 1, {}), ("taxi", 166.0, 141, 176, {}), ("compacto", 166.0, 158, 3, {}),
    ("sedan", 12, 124.8, 90, {}), ("compacto", 23, 124.9, -91, {}), ("taxi", 149.6, 124.9, 92, {}),
    # Under the slab, and in the garage of the mall.
    ("compacto", 84, 124.8, 90, {}), ("camioneta", 104.5, 124.8, -90, {}), ("taxi", 73, 124.8, -91, {}),
    ("sedan", 67.8, 103.0, 0, {}), ("compacto", 76.2, 103.0, 180, {}), ("taxi", 84.4, 103.1, 0, {"taxi_door_left": -50}), ("camioneta", 100, 103.2, 180, {}), ("sedan", 108.4, 103, 0, {}), ("compacto", 111.4, 103, 180, {}),
    # The open car park, and the one that did not get its petrol.
    ("sedan", 15.6, 148, 91, {}), ("taxi", 15.6, 153.8, 90, {}), ("camioneta", 15.6, 162.5, 88, {}), ("compacto", 15.6, 174.1, 89, {}), ("compacto", 35.8, 148, -90, {}), ("sedan", 35.8, 156.6, -91, {}), ("taxi", 35.8, 165.4, -92, {}), ("compacto", 35.8, 174.1, 90, {}),
    ("camioneta", 27.6, 191.8, 92, {"camioneta_door_left": -48}),
]
# Kept free for what one can drive: the buseta beside the pavement, its door to the right with
# room to get in, and the motorbike beside the place where one arrives.
BUSETA = (-7.6, 24.0)
# What one can drive, with the key in: x, y, z and the way it looks.
DRIVEN = dict(
    ayuelos_bus_rojo=(-19.4, 0, -29, math.pi), ayuelos_bus_azul=(-23.9, 0, -8, math.pi), ayuelos_camioneta=(-7.4, 0, -13, 0), ayuelos_moto=(-3.9, KERB, -37.4, math.radians(188)), buseta=(*BUSETA[:1], 0, BUSETA[1], 0),
    gasolina=(26.2, KERB, 200.6, math.pi),                                  # the can, beside the shop of the petrol station
    # The way into the refuge, from the garage: before its doors, looking at them; and where a
    # car stands to be unloaded, under cover, its nose to the wall.
    refugio=(124, dip(124), 101.0, 0), descarga=(125.9, dip(125.9), 104.0, 0),
    valla_1=(-21.0, 0, 62.0, .06), valla_2=(-18.5, 0, 62.3, -.07), valla_3=(161.6, 0, 99.0, .05), valla_4=(164.0, 0, 98.7, -.08),
    valla_5=(122.3, dip(122.3) + .015, 111.4, 0), valla_6=(131.8, dip(131.8) + .015, 110.8, .3),
)
FREE = [(-9.8, 16, -4.0, 32), (-6, -40, -2, -35), (-26, -48, -17, 0), (-9.5, -18, -5, -8), (25, 199, 27.5, 202), (122, 99, 135, 113)]

PIECES = [                       # file, node, x, z, turn, height
    ("paradero", "paradero", 132.6, -36.5, 180, KERB), ("callejero", "caneca", 73.4, -36.9, 180, KERB), ("callejero", "silla_plastica", 104.6, -34.6, 160, KERB), ("callejero", "silla_plastica", 105.6, -34.3, 200, KERB), ("callejero", "silla_plastica", 126.2, -34.6, 120, KERB),
    ("paradero", "paradero", -3.4, 46, -90, KERB), ("paradero", "paradero", -3.2, 148, -90, KERB), ("callejero", "caneca", 40.6, 38, 90, KERB), ("callejero", "caneca", 3.8, 100.4, 0, KERB), ("callejero", "caneca", 158.6, 71, 0, KERB), ("callejero", "caneca", 172, 105, 0, KERB), ("callejero", "telefono_publico", 146, 112, 0, KERB),
    ("callejero", "mesa_plastica", 171.6, 41.2, 14, KERB), ("callejero", "silla_plastica", 171.4, 40.2, 178, KERB), ("callejero", "silla_plastica", 171.8, 42.3, 350, KERB), ("bicicleta", "bicicleta", 172.4, 72.5, 2, KERB), ("moto_ns", "moto_ns", 165.9, 84, 12, 0), ("moto_negra", "moto", 171.8, 116.8, 60, KERB),
    ("callejero", "mesa_plastica", 34.6, 53.6, 30, KERB), ("callejero", "silla_plastica", 33.6, 53.4, 100, KERB), ("callejero", "silla_plastica", 35.6, 54.2, 280, KERB), ("callejero", "silla_plastica", 38.2, 55.6, 200, KERB),
]


def rounds(first, name, spots, start=1):
    """The same piece at (x, z, turn, height)."""
    for n, (x, z, turn, y) in enumerate(spots, start):
        again(first, f"{name}_{n}", x, z, turn, y)


LAMPS = [(29.6, 64.4), (42.6, 45), (152, 71), (172.2, 55), (3.6, 127.6), (147, 151)]     # the first four still give light, and four in the refuge: see levels.ts


def furnish():
    """Everything that is not a building."""
    G, K = GRASS, KERB
    lamps = LAMPS + [(42.6, 19), (13, 66), (152, 22), (152, -21), (172.2, -21), (172.2, 98), (43, -4), (144, 128), (149.8, 172), (0, 104)]
    first = stand(ayuelos.square_lamp(), "solid_lamp_0", *lamps[0], 0, K)
    rounds(first, "solid_lamp", [(x, z, 0, G if z == 172 else K) for x, z in lamps[1:]])
    tall = stand(ayuelos.street_light(2, 9.5), "solid_pole_light_0", -15.5, -16, 0, G)
    rounds(tall, "solid_pole_light", [(-15.5, z, 0, G) for z in (10, 38, 64, 90, 136, 160)])
    single = stand(ayuelos.street_light(1, 9.5), "solid_pole_arm_0", -3.9, 152, 180, K)
    rounds(single, "solid_pole_arm", [(-3.9, z, 180, K) for z in (128, 78, 14, -20)] + [(158.9, z, 0, K) for z in (98, 44, 10, -14, 134, 166)] + [(x, -37.4, 90, K) for x in (60, 92, 124)] + [(12, 111.5, -90, K), (28, 127.2, 90, K), (24.5, 32, 210, G), (9.5, 16, 120, G)])
    signal = stand(ayuelos.traffic_light(), "solid_pole_signal_0", -3.6, 109.6, 180, K)
    rounds(signal, "solid_pole_signal", [(-26.7, 110, 90, K), (159.2, 111.4, 180, K), (167.8, 127, -90, G)])
    centred(stand(ayuelos.gantry(29.4), "solid_pole_gantry", -14.6, -36))

    # Signs and posts, each with its front to those who come.
    for kind, spots in {
        "no_parking": [(-3.9, 143, 0, K), (159.2, 82, 90, K), (-3.9, 97, 0, K), (159.2, 50, 90, K), (171.0, 30, -90, K)],
        "bend": [(-3.4, 128.6, 0, K), (22, 26.4, 200, G)], "bus": [(-3.8, 90, 0, K), (-3.8, 50.6, 0, K)], "parking": [(39.4, 142, 0, K), (118.4, 111.9, 90, dip(118.4) + K)],
        "limit": [(117.4, 112.1, 90, dip(117.4) + K), (60.4, 126.6, -90, dip(60.4) + K)], "arrow": [(120.9, 111.9, 90, dip(120.9) + K), (37, 119.2, -90, K)],
    }.items():
        post = stand(bogota.road_sign(kind), f"solid_pole_sign_{kind}", spots[0][0], spots[0][1], spots[0][2], spots[0][3])
        rounds(post, f"solid_pole_sign_{kind}", spots[1:])
    low = [(121.4, 108.7), (121.4, 110.5), (134.7, 108.7), (134.7, 110.5), (121.3, 107.2), (122.9, 107.2)]
    post = stand(bogota.bollard(), "solid_bollard_0", 5.8, 111.8, 0, K)
    rounds(post, "solid_bollard", [(x, 111.8, 0, K) for x in (8.4, 11, 13.6, 16.2, 18.8)] + [(x, z, 0, dip(x) + (0 if z == 107.2 else K)) for x, z in low] + [(159.2, z, 0, K) for z in (101, 103, 107.6, 109.4)] + [(146.4, 113.9 - 3, 0, K)])
    post = stand(bogota.meter(), "solid_pole_meter_0", 8, 26, 30, G)
    rounds(post, "solid_pole_meter", [(17, 33, 60, G), (2.4, 36, 0, G), (26, 10, 80, G), (30.5, 2, 90, G)])
    post = stand(bogota.barrel(), "solid_barrel_0", -15.8, 102.0, 0, G)
    rounds(post, "solid_barrel", [(-15.0, 101.6, 0, G), (-16.1, 100.4, 0, G), (-15.4, 138.4, 0, G), (-16.2, 139.6, 0, G), (-14.9, 140.4, 0, G)])
    centred(stand(bogota.colour_wall(16), "solid_wall_colour", -15.5, 84, -90, G))

    pole = stand(calle.utility_pole(), "solid_pole_cable_0", *POLES[0], 90, K)
    rounds(pole, "solid_pole_cable", [(x, z, 90, K) for x, z in POLES[1:]] + [(-31.6, z, 90, K) for z in range(-60, 200, 28)] + [(158.9, 86.6, 90, K), (158.9, 118.9, 90, K)])
    for n in range(0, len(POLES) - 1, 3):
        centred(stand(bogota.cables([(x, -z, KERB + 6.75) for x, z in POLES[n:n + 4]], 5, n), f"marks_cables_{n}", 0, 0))
    centred(stand(bogota.cables([(-31.6, -z, KERB + 6.75) for z in range(-60, 200, 28)], 4, 9), "marks_cables_w", 0, 0))
    centred(stand(bogota.cables([(171.2, -88, KERB + 6.6), (158.9, -86.6, KERB + 6.7), (158.9, -118.9, KERB + 6.7), (171.2, -128, KERB + 6.6)], 3, 4), "marks_cables_x", 0, 0))

    # Trees: broad ones by the car park and on Carrera 82, urapanes along the avenue, palms.
    broad = [stand(mall.acacia(k + 1, h), f"solid_tree_{k}", x, z, k * 60, G) for k, (h, x, z) in enumerate(((7.6, 7.2, 153.5), (6.4, 6.4, 134.5), (8.6, 7.6, 165.5)))]
    full = [stand(ayuelos.tree(k + 5, 6.6 + .7 * k), f"solid_tree_full_{k}", x, z, k * 50, G) for k, (x, z) in enumerate(((168.8, -31), (168.8, 113), (141.6, 158)))]
    spots = [(7.4, 179.4, 2), (9.6, 143.6, 1)] + [(168.8, z, (k * 2) % 3) for k, z in enumerate((12, 27, 42, 57, 71, 85, 127, 141, 155, 169))] + [(155.4, 172, 0), (141.4, 175, 2), (154.8, 156.4, 1), (141, 34, 1), (141, 46, 0), (141, 56, 1)]
    for n, (x, z, k) in enumerate(spots, 3):
        again((broad if x < 12 else full)[k], f"solid_tree_{n}", x, z, n * 47, G)
    slim = [stand(ayuelos.tree(k + 1, 5.2 + .7 * k), f"solid_tree_slim_{k}", -15.5, z, k * 50, G) for k, z in enumerate((-8, 2, 18, 27))]
    more = [(-15.5, z) for z in (50, 72, 76, 146, 152, 172)] + [(26.4, 151), (26.4, 162.6), (26.4, 174), (4, -30), (12, -22), (22, -32), (28, -14), (10, -8), (4, 44), (16, 1), (24, -3), (3.4, 18)]
    for n, (x, z) in enumerate(more):
        again(slim[n % 4], f"solid_tree_slim_{n + 4}", x, z, n * 63, G if x != 26.4 else K)
    fans = [stand(mall.palm(k + 1, h), f"solid_palm_{k}", x, z, 0, K) for k, (h, x, z) in enumerate(((5.2, 41.6, 4), (6.0, 41.6, 10), (5.6, 41.6, 16)))]
    rows = [(41.6, z, K) for z in (22.4, 28, 33.6)] + [(27, 64.2, K), (33, 63.8, K), (20, 65, K)] + [(72, 104.5 - 1.2, None), (84, 105, None), (111, 104.6, None), (98, 105.4, None)]
    slender = None
    for n, (x, z, y) in enumerate(rows, 3):
        if y:
            again(fans[n % 3], f"solid_palm_{n}", x, z, n * 70, y)
        elif slender:
            again(slender, f"marks_palm_{n}", x, z, n * 70, mall.TERRACE)
        else:
            slender = stand(mall.palm(9, 9.2), f"marks_palm_{n}", x, z, 0, mall.TERRACE)
    bed = stand(mall.planter(), "solid_planter_0", 147, 81.6, 90, K)
    beds = [(147, 81.6 + k * 4.1) for k in range(5)] + [(150.8, 83.4 + k * 4.4) for k in range(4)]
    rounds(bed, "solid_planter", [(x, z, 90, K) for x, z in beds[1:]])
    for n, (x, z) in enumerate(beds):
        again(fans[n % 3], f"solid_palm_bed_{n}", x, z, n * 70, K + .55)
    big = stand(mall.palm(5, 2.1, "date"), "marks_date_0", 155.4, -9.4, 0, K)
    trunk = kit.Part()
    trunk.lathe([(.72, 0), (.72, 1.6)], 8, color="wool_dk")
    trunk = stand(trunk, "solid_pole_date_0", 155.4, -9.4, 0, K)
    dates = [(153.2, 65.0, K), (90, 131, mall.TERRACE), (105, 131.5, mall.TERRACE), (76, 130, mall.TERRACE), (153.6, 34, K)]
    for n, (x, z, y) in enumerate(dates, 1):
        again(big, f"marks_date_{n}", x, z, n * 40, y)
        if y == K:
            again(trunk, f"solid_pole_date_{n}", x, z, 0, y)
    green = stand(mall.hedge(12), "solid_hedge_0", 40.4, -2, -90, K)
    rounds(green, "solid_hedge", [(40.4, 11.6, -90, K), (14, 66.8, 4, K), (145.6, 29, -90, K), (145.6, 43, -90, K)])
    pots = kit.Part()
    for k in range(17):                                                      # the pots along the edges of the slab
        for x in (115.2, 66.8):
            pots.lathe([(.42, 0), (.62, .8), (.5, .8)], 8, at=(x, -(109 + k * 1.5), mall.TERRACE), color=("stone_lt", "stone")[k % 2])
            pots.lathe([(.3, .8), (.62, 1.1), (.2, 1.5)], 7, at=(x, -(109 + k * 1.5), mall.TERRACE), color=("hill_a", "hill_d")[k % 2])
    centred(pots.finish("marks_pots"))
    for n, (x0, z0, x1, z1, count) in enumerate(((-16.8, -20, -14.2, 108, 50), (-16.8, 134, -14.2, 178, 24), (3, 130, 11, 179, 40), (167.2, -37, 170.2, 178, 60), (139.5, 140, 148.6, 178, 34), (149, 150.4, 157, 178, 24), (0, -36, 32, 40, 60), (138, 28, 144, 59, 24))):
        part = kit.Part()
        ayuelos.tufts(part, x0, -z1, x1, -z0, count, n)
        centred(part.finish(f"tufts_{n}"))

    bench = stand(ayuelos.bench(), "solid_bench_0", 39.4, 30.8, -90, K)
    rounds(bench, "solid_bench", [(39.4, 25, -90, K), (22.6, 63.6, 180, K), (5, 141, 90, G), (5, 171, 90, G), (145.2, 90, 90, K), (145.2, 102, 90, K), (152.8, 40, 90, K), (152.8, 2, 90, K), (143.4, 147, 90, G), (145.6, 160, 90, G), (152.4, 165.6, -90, G), (171.8, 26, -90, K), (-3.4, 71.6, 90, K)])
    for n, (part, x, z, turn) in enumerate(((mall.kiosk(1), 38.4, 63.6, 180), (mall.kiosk(2), 41.4, 51.6, -90), (mall.kiosk(3), 16.4, 68, 180))):
        stand(part, f"solid_kiosk_{n}", x, z, turn, K)
    bars = centred(stand(mall.fence(27), "solid_fence_cars_0", 12.2, 141, -90, K))
    twin = again(bars, "solid_fence_cars_1", 0, 0)
    twin.matrix_world = Matrix.Translation((0, -39.4 + 27 - .0, 0)) @ bars.matrix_world
    third = again(bars, "solid_fence_cars_2", 0, 0)
    third.matrix_world = Matrix.Translation((0, -41.4, 0)) @ bars.matrix_world
    centred(stand(mall.fence(5.6), "solid_fence_cars_n", 12.2, 141, 0, K))
    centred(stand(mall.fence(6.0), "solid_fence_cars_m", 23.6, 141, 0, K))
    high = mall.pennants([(40.4, -147, 8.8), (12.6, -148, 3.4)], 1.0, 1)
    for k in range(9):
        high.add(mall.pennants([(40.4, -(150 + k * 3.6), 8.8), (12.6, -(151 + k * 3.4), 3.2)], 1.0, k + 2), Matrix())
    centred(high.finish("marks_pennants"))

    # What people sold, and what they wrote.
    for n, (x, z, turn) in enumerate(((172.0, 34.4, -90), (9.4, 104.4, 10), (171.6, 109.4, -90), (13.4, 105.2, -14))):
        stand(bogota.stall(n), f"solid_stall_{n}", x, z, turn, K)
    for n, (words, x, z, turn, y, color) in enumerate(((("NO HAY", "AGUA"), 170.9, 60.6, -90, K, "card"), (("SE CAMBIA", "COMIDA"), 24.6, 58.6, 30, K, "card_dk"), (("NO", "PARQUEAR"), 171.0, 92.6, -90, K, "yellow"), (("NO ENTRE", "INFECTADOS"), 63.4, 112.0, -90, dip(63.4) + K, "plate"), (("CERRADO", "POR ORDEN"), 145.6, 94, 90, K, "plate"))):
        stand(bogota.notice(words, 1.35, .75, color, "blood" if n == 3 else "ink", .19), f"solid_pole_notice_{n}", x, z, turn, y)
    papers = kit.Part()
    walls = [(ayuelos.Wall(papers, (5.0, -72), (5.0, -96)), 0, 24), (ayuelos.Wall(papers, (6, -99.0), (34, -99.0)), 0, 28), (ayuelos.Wall(papers, (144.7, -20), (144.7, 30)), 4, 40), (ayuelos.Wall(papers, (144.7, 33.0), (69.3, 33.0)), 1, 41)]
    for n in range(60):
        wall, a, b = walls[n % 3 if n < 46 else 3]
        bogota.poster(papers, wall, random.Random(n).uniform(a + .5, b - .5), random.Random(n + 99).uniform(1.0, 1.7), n)
    stand(papers, "mall_papers", 0, 0)

    trolley = stand(ayuelos.trolley(), "solid_trolley_0", 38.6, 158.8, 25, K)
    rounds(trolley, "solid_trolley", [(37.6, 143.4, 95, K), (22.4, 149.4, 170, K), (20.6, 170.6, 40, K), (39.4, 176.4, 200, K), (33.6, 141.8, 80, K), (90.6, 105.8, 130, mall.DIP), (69.8, 130, 60, mall.DIP + K), (152.6, 100.4, 10, K), (10, 100.6, 300, K), (29, 109, 210, K)])
    over = again(trolley, "solid_trolley_over", 18.6, 157.4, 60, K + .30)
    over.matrix_world = at(18.6, 157.4, 60, K + .30) @ Matrix.Rotation(math.radians(90), 4, "Y")

    barrier = stand(ayuelos.jersey(), "solid_jersey_0", -28, -50.4, 0, K)
    line = [(-26 + 2.02 * k + 1, -50.4 + .12 * (k % 3), (k * 37) % 9 - 4, 0 if not 4.4 < k < 5.4 else G) for k in range(10)] + [(-4 + 2 * k, -48.4, 0, K if k == 0 else K) for k in range(1)] + [(-30, -50.3, 3, K)]
    line += [(-30, 177, 0, K), (-28, 177.4, 4, K), (-26.2, 177.6, 4, 0), (-3.9, 177.4, -3, K), (-1.9, 177.4, 0, K), (.1, 177.4, 0, K), (2.1, 177.5, 2, K), (4.1, 177.5, 0, G), (6.1, 177.6, 0, G), (8.1, 177.5, 3, G), (10.1, 177.6, 0, G)]
    line += [(177.8, -36.0, 90, K), (177.8, -34.6, 90, K), (159, 178.2, 0, K), (168.4, 178.2, 0, G), (170.4, 178.4, 0, K), (172.2, 178.2, 0, K)]
    rounds(barrier, "solid_jersey", line)

    # A corner to play and the police post, on the lawn beside Carrera 82.
    stand(ayuelos.cai(), "cai", 152.6, 146, 90)
    for name, part, x, z, turn in (("solid_slide", ayuelos.slide(), 142.4, 167, 0), ("solid_swings", ayuelos.swings(), 144.4, 172.4, 12), ("solid_climber", ayuelos.climber(), 153.8, 160.6, 0)):
        centred(stand(part, name, x, z, turn, G))
    board = kit.Part()
    spot = Vector((158.2, -153, K))
    for s in (-1, 1):
        ayuelos.bar(board, spot + Vector((0, s * 1.5, 0)), spot + Vector((0, s * 1.5, 2.1)), .05, "wood")
    ayuelos.sign(board, ["PARQUE", "HAYUELOS"], 3.4, 1.1, spot + Vector((0, 0, 1.6)), 90, size=.32)
    centred(board.finish("solid_pole_boards"))
    rubbish()


def rubbish():
    """Rubbish of three weeks, more of it where people queued."""
    rng, K, D = random.Random(12), KERB, mall.DIP
    makers = {"solid_rubbish_bag": lambda: calle.rubbish_bag(6), "solid_carton": calle.carton, "solid_crate": calle.crate}
    spots = {
        "solid_rubbish_bag": [(3.6, 98.4), (3.2, 99.2), (4.1, 99.5), (39.8, 39.4), (40.3, 40.2), (172.45, 45.5), (172.4, 46.4), (172.2, 66.4), (172.4, 101.8), (171.6, 101.2), (145.6, 76.2), (145.9, 77.1), (158.8, 72.4), (158.6, 73.3), (39.2, 170), (39.4, 170.9), (63.6, 131.6), (64.4, 132.2), (118.6, 100.9), (118.2, 101.8),
                              (142.4, 129.6), (143.2, 129.2), (13.6, 178.6), (14.5, 178.8), (171.8, 121.2), (46.6, 62.4)],
        "solid_carton": [(40.2, 41.6), (39.8, 42.7), (28.6, 63), (38.8, 157), (38.6, 146), (171.7, 46.1), (172, 77.6), (64.8, 101.2), (94.4, 100.6), (95.2, 101.0), (20.4, 160.4), (145.4, 79.6), (146, 110.8), (121, 100.6), (12.6, 100.2)],
        "solid_crate": [(41, 38.2), (40.9, 37.4), (172.3, 47.2), (91.8, 100.8), (92.6, 100.6), (121.8, 101.2), (38.6, 144.6), (149.8, 156.6), (12.2, 103.2), (171.9, 34.0 + 2)],
    }
    for name, places in spots.items():
        first = None
        for n, (x, z) in enumerate(places):
            y = D if 66 < x < 114 and 99 < z < 107.5 else dip(x) if 114 <= x < 137 and z < 107.5 and z > 99 else dip(x) + K if 38 < x < 144 and 107.5 < z < 134 else GRASS if 139 < x < 157.5 and 139 < z else K
            if first is None:
                first = stand(makers[name](), f"{name}_0", x, z, rng.uniform(0, 360), y)
            else:
                again(first, f"{name}_{n}", x, z, rng.uniform(0, 360), y)
    sheets = [stand(calle.newspaper(k), f"paper_{k}", 30 + 3 * k, 58 + k, 40 * k, K + .01) for k in range(3)]
    n = 3
    for x0, x1, z0, z1, count in ((22, 44, 42, 66, 26), (-25, 0, -44, 170, 34), (0, 160, -45, -34, 24), (62, 116, 100, 132, 22), (13, 40, 142, 178, 18), (146, 172, -30, 176, 40), (6, 40, 100, 126, 14)):
        for _ in range(count):
            x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
            if any(a < x < c and b < z < d for a, b, c, d in FREE):
                continue
            again(sheets[n % 3], f"paper_{n}", x, z, rng.uniform(0, 360), GROUND.under(x, z) + .014)
            n += 1
    for n, (x, z, turn) in enumerate(((44, 58, 30), (-1.6, 122 + 6, 80), (47, -39.6, 60), (146.4, 98.6, 70))):
        stand(calle.boards(1.3, 1.2, n + 4, 3), f"boards_loose_{n}", x, z, turn, GROUND.under(x, z) + .03, -88)


def camp():
    """Under the sails, of those who waited for a bus that did not come."""
    K = KERB
    trolley, crate, carton = (bpy.data.objects[name] for name in ("solid_trolley_0", "solid_crate_0", "solid_carton_0"))
    for n, (x, z, turn, tilt) in enumerate(((45.6, 38.2, 80, 90), (45.3, 39.7, 95, 0), (45.5, 40.8, 100, 0), (45.2, 44.9, 70, 90), (45.4, 46.5, 262, 0), (27.6, 47.4, 200, 0), (33.8, 58.2, 30, 90))):
        again(trolley, f"solid_trolley_camp_{n}", x, z, turn).matrix_world = at(x, z, turn, K + (.30 if tilt else 0)) @ Matrix.Rotation(math.radians(tilt), 4, "Y")
    tall = crate.dimensions.z
    for n, (x, z, y) in enumerate(((46.1, 36.8, 0), (46.5, 37.4, 0), (46.3, 37.1, 1), (46.3, 48.8, 0), (31.2, 44.4, 0), (30.8, 60.2, 0))):
        again(crate, f"solid_crate_camp_{n}", x, z, n * 47, K + y * tall)
    for n, (x, z) in enumerate(((45.0, 48.4), (32.4, 45.2), (30.2, 59.4), (36.2, 45.4))):
        again(carton, f"solid_carton_camp_{n}", x, z, n * 61, K)
    stand(ayuelos.bedsheet("AYUDA", 7.6, 2.7, 1.5), "mall_sheet", 44.25, 42, -90, 8.3)
    stand(ayuelos.bedsheet("NO HAY COMIDA", 6.4, 1.5, .52, "ink"), "mall_sheet_2", 138.35, 88, 90, 6.1)
    first = stand(ayuelos.tent(), "solid_tent_0", 36.8, 49.6, 70, K)
    stand(ayuelos.tent("wall_blue", "wall_blue_dk", 2), "solid_tent_1", 32.2, 49.2, 20, K)
    rounds(first, "solid_tent", [(28.4, 56.8, 160, K), (38.2, 42, 100, K)], 2)
    again(bpy.data.objects["solid_tent_1"], "solid_tent_4", 24.4, 61.2, 200, K)
    fire = stand(ayuelos.drum(), "solid_drum_0", 34.4, 46.6, 0, K)
    again(fire, "solid_drum_1", 26.6, 59.4, 50, K)
    for n, (x, z, turn, color, lying) in enumerate(((35.4, 47.8, 30, "blood", False), (30.6, 50.6, 120, "blue_wood", True), (30, 55.4, 10, "zocalo_green", False), (44, 43.4, 75, "seat_dk", True), (25.8, 51.2, 200, "orange", True))):
        stand(ayuelos.suitcase(color, lying), f"solid_suitcase_{n}", x, z, turn, K)
    bag = bpy.data.objects["solid_rubbish_bag_0"]
    for n, (x, z) in enumerate(((39.8, 47.6), (40.4, 47.0), (31.4, 61.4), (22.6, 60.4))):
        again(bag, f"solid_rubbish_bag_camp_{n}", x, z, n * 80, K)


# -- where one can go -----------------------------------------------------------------------
def floors():
    """The ground and the footbridge. What is solid is shut by rectangles as well: from
    inside it a wall is only a sheet."""
    foot = lambda z0, a, z1, b, y: z0 + (z1 - z0) * (y - a) / (b - a)                        # where a ramp has a height
    east, west = foot(76, mall.LANDING, mall.FOOT_E, KERB, OVER + .4), foot(107.8, DECK, mall.FOOT_W, KERB, OVER + .4)
    walls = [
        *refuge.WALLS, *shops.WALLS, (51, -22.6, 112, 2), (47.2, -18, 69.5, 73), (144, -38.1, 151.2, -30.9),
        (43, 98.5, 62, 107.5), (-4.6, -999, 999, -46.2), (-999, -999, 999, -49.7), (18, 129, 39, 139.5), (118, 133.6, 137.4, 999),
        (FRONTS + .1, 36.6, 999, 38),  (-999, 179.6, 12, 999), (66.2, 179.6, 160, 999), (160, 179.6, 999, 999), (-999, 209.3, 999, 999),
        (-2.5, 76, .5, east), (-2.5, 73.2, 3.2, 76), (-29.6, 107.6, -26.8, west),
    ]
    places = {
        **refuge.PLACES, **shops.PLACES,
        "square": (30, 53), "hall": (45.9, 42), "corner": (2, 90), "calle 20": (20, 109), "slab": (90, 115), "far lane": (90, 123), "garage": (95, 104), "garage east": (124, 101.2), "north pavement": (90, 110), "south pavement": (90, 129), "entrance": (140, 88), "tower": (156, -26),
        "calle 22": (90, -36), "carrera": (163.5, 45), "houses": (171.8, 70), "flats": (171.8, 121), "park": (148, 157), "post": (146, 146), "cars": (25, 146), "store": (39.6, 164.6), "fuel": (26.2, 200.6), "way out": (-9.5, -48.8), "avenue south": (-9, 170), "west": (-30.3, 60), "lawn": (12, 24), "lane": (12, 10.5), "foot east": (-1, 105), "foot west": (-28.2, 159),
    }
    def ground(xs, zs):
        ramp, base = lift(xs, zs), GROUND.height(xs, zs)
        # Only the two that come down to the street, as far as the ground answers for them.
        mine = (((zs > 76) & (xs < .35)) | (zs > 107.8)) & (ramp < OVER + .4)
        return shops.height(xs, zs, refuge.height(xs, zs, np.where(mine, np.nan_to_num(ramp), base)))

    beside = lambda xs, zs: np.isnan(lift(xs, zs))
    loose = lambda xs, zs: ~np.isnan(lift(xs, zs))
    return [
        Floor(start=(-9.5, -45.0), walls=walls, places=places, height=ground, cell=COARSE, kinds=True),
        Floor(name="puente", start=(-10, 106.5), places={"east": (-1, 82), "west": (-28.2, 122), "landing": (.4, 74.6)}, area=(-33, 70, 6, 142), height=lambda xs, zs: np.maximum(np.nan_to_num(lift(xs, zs), nan=1.8), 1.8), shut=beside, loose=loose,
              own=(-30.5, 73, 3.5, 139), tall=(OVER, 99), base=1.8, cell=COARSE),
    ]


# -- pictures ---------------------------------------------------------------------------------
class Real(Zone):
    """A zone whose quick pictures can stand beside a photo, and under the sky of the game."""

    def look(self, folder, views, wanted):
        super().look(folder, {}, [])
        names = wanted or list(views)
        for cloudy in (False, True):
            mine = [n for n in names if n.endswith("-b") == cloudy]
            if mine and cloudy:
                day23()
            for name in mine:
                (x, z, y), (tx, tz, ty), lens, *size = views[name.removesuffix("-b")]
                kit.shoot(os.path.join(folder, f"{name}.png"), (x, -z, y), (tx, -tz, ty), lens, size=size[0] if size else (1000, 562), samples=16)
                print("SHOT", name, flush=True)


def day23():
    """The light of Day 23 as src/mood.ts has it: its sky, painted from the same clouds, its
    weak sun and its haze."""
    linear = lambda hex_, power=1.0: tuple(c * power for c in kit.linear(hex_.upper()))
    wide, high = 1024, 512
    u, v = np.meshgrid((np.arange(wide) + .5) / wide, (np.arange(high) + .5) / high)
    lon, lat = (u - .5) * math.tau, (v - .5) * math.pi
    d = np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], -1)
    step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    mix = lambda a, b, t: a * (1 - t) + b * t
    def noise(p):
        i, f = np.floor(p), p - np.floor(p)
        f = f * f * f * (f * (f * 6 - 15) + 10)
        def hash_(a, b):
            w = np.sin((i[..., 0] + a) * 127.1 + (i[..., 1] + b) * 311.7) * 43758.5453
            return w - np.floor(w)
        return mix(mix(hash_(0, 0), hash_(1, 0), f[..., 0]), mix(hash_(0, 1), hash_(1, 1), f[..., 0]), f[..., 1])
    def fbm(p, octaves):
        total, size = 0, .5
        for _ in range(octaves):
            total, size = total + size * noise(p), size * .5
            p = np.stack([1.6 * p[..., 0] - 1.2 * p[..., 1], 1.2 * p[..., 0] + 1.6 * p[..., 1]], -1) + 7.3
        return total
    up = np.maximum(d[..., 1], 0)
    zenith, horizon = np.array(kit.hex_rgb("191F2A")), np.array(kit.hex_rgb("8A6A4A"))
    p = d[..., ::2] / (up[..., None] + .16) * 1.05
    body = fbm(p + fbm(p * .8, 2)[..., None] * 1.2 * 1.7, 4) * 1.04
    belly = step(.30, .72, body)[..., None]
    deck = mix(mix(zenith * 1.95, horizon, .22), zenith, belly * .85)
    deck = mix(deck, zenith * .86, step(.35, 1.0, up)[..., None] * .55)
    deck = mix(deck, horizon * (.90 + .16 * (1 - belly)), np.exp(-up * 5.2)[..., None] * .88)
    picture = bpy.data.images.new("clouds", wide, high)
    picture.pixels.foreach_set(np.concatenate([deck, np.ones((high, wide, 1))], -1).astype(np.float32).ravel())
    world = bpy.data.worlds.new("day23")
    bpy.context.scene.world, world.use_nodes = world, True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    out, seen = next(n for n in nodes if n.type == "OUTPUT_WORLD"), next(n for n in nodes if n.type == "BACKGROUND")
    paint = nodes.new("ShaderNodeTexEnvironment")
    paint.image = picture
    links.new(paint.outputs[0], seen.inputs[0])
    lit, where, part, tones = nodes.new("ShaderNodeBackground"), nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeMix")
    tones.data_type = "RGBA"
    tones.inputs[6].default_value, tones.inputs[7].default_value = (*linear("A2856A", .32), 1), (*linear("8FA6C8", .52), 1)
    scale = nodes.new("ShaderNodeMath")
    scale.operation, scale.inputs[1].default_value, scale.inputs[2].default_value = "MULTIPLY_ADD", 1.0, .5
    links.new(where.outputs["Generated"], part.inputs[0])
    links.new(part.outputs[2], scale.inputs[0])
    links.new(scale.outputs[0], tones.inputs[0])
    links.new(tones.outputs[2], lit.inputs[0])
    both, ray = nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeLightPath")
    links.new(ray.outputs["Is Camera Ray"], both.inputs[0])
    links.new(lit.outputs[0], both.inputs[1])
    links.new(seen.outputs[0], both.inputs[2])
    links.new(both.outputs[0], out.inputs["Surface"])
    sun = bpy.data.objects["sun"]
    sun.data.energy, sun.data.color, sun.data.angle = .42, linear("E6D6C0"), math.radians(26)
    way = Vector((-math.sin(math.radians(38)) * math.cos(math.radians(52)), -math.cos(math.radians(38)) * math.cos(math.radians(52)), math.sin(math.radians(52))))
    sun.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
    for material in bpy.data.materials:                                     # haze: 420 metres
        if not material.use_nodes:
            continue
        nodes, links = material.node_tree.nodes, material.node_tree.links
        out = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs["Surface"].links:
            continue
        before = out.inputs["Surface"].links[0].from_socket
        far, power, less, only, path = nodes.new("ShaderNodeCameraData"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeLightPath")
        power.operation, power.inputs[0].default_value = "POWER", math.exp(-1 / 420)
        less.operation, less.inputs[0].default_value = "SUBTRACT", 1.0
        only.operation = "MULTIPLY"
        links.new(far.outputs["View Distance"], power.inputs[1])
        links.new(power.outputs[0], less.inputs[1])
        links.new(less.outputs[0], only.inputs[0])
        links.new(path.outputs["Is Camera Ray"], only.inputs[1])
        haze, blend = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeMixShader")
        haze.inputs[0].default_value = (*linear("454A50"), 1)
        links.new(only.outputs[0], blend.inputs[0])
        links.new(before, blend.inputs[1])
        links.new(haze.outputs[0], blend.inputs[2])
        links.new(blend.outputs[0], out.inputs["Surface"])


# Eye (x, z, y), what it looks at, and the lens. The numbers are the photos of the real place
# in design/02-mapa.md: from the same spots, and in their size.
VIEWS = {
    "1": ((-10.6, 176.0, 2.5), (23.6, 156.0, 5.2), 11.4, (1600, 712)), "3": ((-16.5, 106.9, 7.7), (4.2, 86.0, 13.4), 16.8, (710, 988)), "4": ((1.0, 4.6, 2.6), (28.0, 35.6, 9.6), 18.2, (710, 988)),
    "5": ((161.0, 76.0, 2.6), (138.0, 76.4, 6.6), 11.6, (710, 988)), "7": ((171.0, -3.0, 2.6), (143.2, -14.2, 6.4), 15.0, (1000, 613)), "8": ((131.0, 116.4, 1.75), (101.0, 109.4, 3.9), 16.0, (1000, 613)),
    "llegada": ((-9.5, -45, 1.7), (2, 40, 7), 20), "plazoleta": ((14, 58, 1.65), (44, 40, 7), 16), "campamento": ((25, 50, 1.65), (42, 48, 3), 18), "calle22": ((40, -36, 1.65), (140, -36, 6), 18), "torre": ((157, -36, 1.65), (146, -20, 10), 16),
    "casas": ((160.5, 30, 1.65), (173, 62, 4), 18), "carrera": ((169, 104, 1.65), (150, 60, 7), 18), "portal": ((157, 92, 1.65), (138, 86, 5), 18), "losa": ((58, 116, .6), (100, 114, .2), 16), "garaje": ((66, 109, .3), (100, 103, -.2), 16), "carros": ((14, 143.5, 1.65), (42, 168, 4), 18),
    "refugio": ((127, 110.6, .6), (129, 100, .4), 16), "parque": ((158.6, 138, 1.65), (146, 160, 2), 18), "calle20": ((2, 110, 1.65), (60, 108, 6), 18), "gasolinera": ((14, 178, 1.65), (30, 197, 3), 18), "avenida": ((-9, 60, 1.65), (-14, 140, 4), 18), "conjunto": ((160.6, 112, 1.65), (178, 140, 5), 18), "sur": ((-3, 100, 1.65), (30, 140, 5), 18), "puente": ((-28.2, 112, 7.2), (10, 100, 9), 18),
    "r_revision": ((124, 98.9, .7), (123.2, 90, .2), 15), "r_celda": ((123.4, 91.6, .7), (130.6, 91.2, -.2), 16), "r_salon": ((124, 77.2, 1.8), (124, 40, 3.4), 15), "r_alto": ((124, 45, 5.8), (124, 20, 3.5), 15), "r_guardia": ((118.6, 73, 1.8), (112, 71, 1.0), 14),
    "r_bodega": ((129.6, 73.8, 1.8), (136, 70, 1.0), 13), "r_closet": ((134.5, 70.0, 1.8), (136.9, 69.6, .6), 12), "r_camas": ((118.4, 65.5, 1.8), (111.5, 60.5, .6), 14), "r_camas2": ((129.6, 60, 1.8), (137, 65, .8), 14), "r_escuela": ((118, 56.5, 1.8), (112.5, 50, 1.2), 14),
    "r_agua": ((129.8, 57, 1.8), (137, 51, 1.0), 14), "r_comida": ((126.6, 48.4, 1.8), (113, 36, 1.4), 14), "r_cocina": ((123.6, 45.4, 1.8), (137, 38, 1.4), 15), "r_enfermeria": ((118.6, 27.4, 1.8), (111.5, 21.5, .9), 13), "r_doctor": ((117.2, 25.0, 1.8), (113, 30, 1.2), 15), "r_radio": ((129.6, 26.5, 1.8), (137, 21.6, 1.2), 14),
    "r_barrera": ((124, 27, 1.8), (124, 18, 2.2), 15), "r_planta": ((124, 58.8, 11.5), (124, 58.7, 0), 9, (700, 1100)),
    "t_torre": ((171.2, 121.6, 1.65), (178, 112, 2.6), 17), "t_hall": ((177.6, 113, 1.7), (182, 113, 1.3), 12), "t_sala": ((181.3, 110.4, 1.7), (177.6, 107.2, 1.0), 13), "t_cocina": ((182.3, 110.2, 1.7), (184.6, 107, 1.0), 13), "t_alcoba": ((184.95, 110.4, 1.7), (187.8, 107, .7), 13),
    "t_yumbo": ((39.6, 175.1, 1.8), (60, 176, 2.2), 15), "t_pasillo": ((49.4, 171.2, 1.7), (64, 170.6, 1.4), 15), "t_cajas": ((51, 185.8, 1.8), (43, 172, 1.4), 14), "t_martha": ((59.8, 187.6, 1.7), (65.4, 191.6, .6), 15), "t_cai": ((154.9, 147.8, 1.7), (150, 144.6, 1.2), 12), "t_cai_f": ((160.6, 149.6, 1.65), (153, 146, 1.6), 20),
    "t_bomba": ((24.6, 197.5, 1.7), (29.4, 204, 1.6), 16), "t_bomba_i": ((26.0, 203.0, 1.7), (32.4, 206.4, 1.0), 12), "t_ferreteria": ((167, -3.6, 1.65), (174, .6, 1.8), 18), "t_ferreteria_i": ((173.6, .3, 1.7), (180, -.6, 1.3), 12),
    "calle22b": ((62, -37.4, 1.65), (76, -26, 5), 18), "calle22c": ((108, -44, 1.65), (90, -33, 5), 18), "calle22d": ((152, -30, 1.65), (100, -36, 4), 18), "carrera2": ((158.8, 120, 1.65), (140, 70, 7), 18), "carrera3": ((158.8, 14, 1.65), (143, 40, 6), 18), "sur2": ((4, 126, 1.65), (30, 142, 5), 18), "sur3": ((10, 200, 1.65), (30, 165, 4), 18), "norte": ((2, 0, 1.65), (30, -10, 6), 18),
    "cesped": ((-3.4, -36.5, 1.65), (9, -27, .1), 20), "ladrillo": ((3.0, 92, 1.65), (5.2, 84, 1.9), 22), "ladrillo82": ((148.6, 22, 1.65), (144.7, 12, 2.2), 22),
    "arriba": ((75, 65.1, 330), (75, 65, 0), 40, (1100, 1100)), "vuelo": ((-70, 240, 130), (70, 60, 0), 26, (1200, 800)), "vuelo2": ((210, -90, 110), (80, 50, 0), 26, (1200, 800)),
}
HERE = Real("ayuelos", shift=(1000, 0), ground=GROUND, spare=("flats", "mall", "cai", "porteria", "marks_"), tall=8)


def fewer_colours(fresh, street):
    """own_colours(), for a level that uses nearly the whole palette: of the colours that the
    cars bring, those closest to one that is already there become that one until all fit."""
    cells, tables = kit.GRID, []
    corner = lambda uv: int(uv[0] * cells) + int((1 - uv[1]) * cells) * cells
    swatches = lambda meshes: {corner(mesh.uv_layers[0].data[f.loop_start].uv) for mesh in meshes for f in mesh.polygons}
    used, names = swatches(street), [v.upper() for v in kit.PALETTE.values()]
    place = lambda i, wide, high: (int((cells - .5 - i // cells) * high / cells), int((i % cells + .5) * wide / cells))
    for meshes, image in fresh:
        wide, high = image.size
        pixels = np.array(image.pixels).reshape(high, wide, 4)
        tables.append((image, pixels, {i: "".join("%02X" % round(c * 255) for c in pixels[place(i, wide, high)][:3]) for i in swatches(meshes)}))
    needed = {v for _, _, table in tables for v in table.values()}
    rgb = lambda v: np.array([int(v[k:k + 2], 16) for k in (0, 2, 4)], float)
    there, turned = [names[i] for i in used], {}
    room = sum(i not in used and v not in needed for i, v in enumerate(names)) - 2
    fresh_ones = [v for v in needed if v not in names]
    while len(fresh_ones) > room:
        far, v, to = min((float(np.abs(rgb(v) - rgb(w)).max()), v, w) for v in fresh_ones for w in there + fresh_ones if v != w)
        fresh_ones.remove(v)
        turned[v] = to
        print("NEAR", v, to, far)
    end = lambda v: end(turned[v]) if v in turned else v
    for image, pixels, table in tables:
        high, wide = pixels.shape[:2]
        for i, v in table.items():
            if v in turned:
                pixels[place(i, wide, high)][:3] = rgb(end(v)) / 255
        image.pixels.foreach_set(pixels.astype(np.float32).ravel())
    own(fresh, street)


own, zone.own_colours = zone.own_colours, fewer_colours


def make():
    HERE.houses(ROWS, SHOPS)
    buildings()
    joints()
    wear()
    marks()
    furnish()
    shops.street()
    camp()
    fallen()
    HERE.deliver(VEHICLES, PIECES)


def horizon():
    """Keep the eastern hills and ground, and replace the sparse default boxes with a
    dense multi-colour Bogotá ring staying safely under the 16 MB budget."""
    HERE.horizon()
    old = bpy.data.objects.get("far_roofs")
    if old:
        bpy.data.objects.remove(old)
    x0, z0, x1, z1 = HERE.ground.walk
    middle = Vector(((x0 + x1) / 2, -(z0 + z1) / 2, 0))
    rng, part = random.Random(17), kit.Part()
    walls = ("brick", "brick_dk", "brick_b", "brick_c", "stone", "stone_lt", "wall_white_dk", "tile_d")
    reach = max(x1 - x0, z1 - z0) / 2 + 52
    placed = []
    for k in range(125):
        w, d = rng.uniform(14, 28), rng.uniform(11, 22)
        h = rng.choice((11, 14, 18, 24, 30, 38, 48))
        rad = 0.5 * math.hypot(w, d)
        for attempt in range(8):
            a = math.tau * k / 125 + rng.uniform(-.03, .03) + attempt * 0.025
            far = rng.uniform(reach, reach + 150) if k % 2 == 0 else rng.uniform(reach + 150, reach + 275)
            cx, cy = middle.x + far * math.cos(a), middle.y + far * math.sin(a)
            if all(math.hypot(cx - ox, cy - oy) >= rad + or_ + 6.0 for ox, oy, or_ in placed):
                placed.append((cx, cy, rad))
                turn = Matrix.Rotation(a + rng.choice((0, math.pi / 2)), 3, "Z")
                part.box((w, d, h), (cx, cy, h / 2 - 2), rng.choice(walls), turn=turn)
                if h >= 28 and k % 2 == 0:
                    part.box((w * 0.56, d * 0.56, 2.4), (cx, cy, h + 1.2 - 2), "stone_dk", turn=turn)
                break
    part.finish("far_roofs")


if __name__ == "__main__":
    start = (-9.5, 0, -45.8, math.pi)
    HERE.run(make, floors(), marks=dict(start=start, to_centro=(-9.5, 0, -48.2, 0), **DRIVEN, **refuge.MARKS, **shops.MARKS), views=VIEWS, plain=("flats", "mall", "bridge", "pavement", "works"), horizon=horizon)
