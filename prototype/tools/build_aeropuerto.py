"""Bake the airport for the browser after the real El Dorado, Terminal 1: the departures
bridge, a part of the hall, the control that the army set up, a waiting room and the apron with
the last aircraft. It is the end of the story, so it is short: one way, with two side ways.

The pieces are in art/src/aeropuerto.py; here one finds where everything stands, in metres of
the plan: x to the south-east, z to the south-west, 0 is the road of the bridge. The front, the
heights and the depth of the building are real; the length of the hall that one can walk and the
way to the tower are shortened. The rest is zone.py's. Nothing under art/ is modified.

The first walk grid is the bridge and the floor of the terminal; the second one is the apron,
with the lower half of the stairs of the gate, the stairs of the aircraft and its cabin.

Run: Blender --background --factory-startup --python tools/build_aeropuerto.py -- [look folder [view ...] | nobake] [debug path]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import zone                      # first: it sets the size of a cell for the others
from zone import Floor, Ground, Zone, again, at, centred, door, stand

import bpy
import numpy as np
from mathutils import Matrix, Vector

import aeropuerto as air
import aeropuerto_ts
import kit
from aeropuerto import APRON, BACK_Z, EAST, FLOOR, GLASS_Z, K, LIT, SILL, UNDER, WEST, P
from kit import Part

air.colours()                    # before the zone builds its palette
SHIFT = (-1000, 1000)
SHUT = -25                       # where the army closes the bridge, towards the curve
RAMP, FOOT = 68, 118             # the ramp begins to fall here, and ends there
FALL = .04
GATE = 34                        # x of the gate that is open
STAIRS = (GATE - 5, BACK_Z - 20 + 4.9)              # the corner of the landing outside its room
NOSE = (-14.0, -150.0)           # of the last aircraft, which looks towards -x with its door to the terminal
DOOR = (NOSE[0] + 5.02, NOSE[1] + 1.98)
HALL = (-32, -62, 46, -18)
CONTROL = (-30, -80, -10, -62)
BELTS = (-10, -80, 28, -62)
STAFF, RADIO, PASSAGE = (28, -71, 38, -62), (28, -80, 38, -71), (38, -80, 42, -62)
WAIT = (-34, -106, 46, -80)
LOWER = 4.2                      # ceiling of the rooms behind the counters
YARD = (-36, -170, 50, -106)     # where one can walk on the apron


def slope(xs):
    """Height of the ramp."""
    return -np.clip(xs - RAMP, 0, None) * FALL


def roof_in(z):
    """The ceiling of the terminal over a line z."""
    return np.interp(z, (-106, -80, -62, -18), (7.3, 8.2, 11.0, 12.0))


def worn(ways, seed=5):
    """Tiles that lost their shine where everybody walked: all along `ways`, fewer to the sides."""
    rng, cells = random.Random(seed), {}
    for way in ways:
        for (ax, az), (bx, bz) in zip(way, way[1:]):
            n = max(1, round(math.hypot(bx - ax, bz - az) / .5))
            for k in range(n + 1):
                x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
                for i in range(-2, 3):
                    for j in range(-2, 3):
                        a, b = math.floor(x) + i, math.floor(z) + j
                        far = math.hypot(a + .5 - x, b + .5 - z)
                        cells[a, b] = min(far, cells.get((a, b), 9))
    return [("Z", a, b, a + 1, b + 1) for (a, b), far in sorted(cells.items()) if HALL[0] <= a < HALL[2] and HALL[1] <= b < HALL[3] and rng.random() < 1.15 - far * .62]


WAYS = [[(18.2, -18), (18.2, -31), (30, -45), (37, -57)], [(18.2, -27), (2, -41), (-14, -47), (-20, -57), (-20, -62)], [(20, -28), (45, -31)], [(33, -46), (45, -44)], [(36, -58), (39, -62)], [(-26, -52), (-26, -62)]]
# -- ground ----------------------------------------------------------------------------------
PAINT = [
    ("X", -200, -200, 200, 200),
    ("R", WEST, -8, 66, 18), ("W", WEST, 4, 52, 9.5), ("W", WEST, -18, 60, -8), ("Y", WEST, -8.5, 60, -8),
    ("H", *HALL), *worn(WAYS), ("D", -32, -34, 46, -32), ("B", -32, -28, 46, -27.5), ("B", -32, -44, 46, -43.5), ("D", -1, -46, 1, -18), ("D", 29, -46, 31, -18),
    ("O", 46, -36, 56, -22), ("T", 46, -50, 56, -38), ("H", 46, -62, 56, -52), ("H", 46, -22, 56, -18), ("H", 46, -38, 56, -36), ("H", 46, -52, 56, -50),
    ("T", *CONTROL), ("V", *BELTS), ("V", *STAFF), ("O", *RADIO), ("V", *PASSAGE),
    ("H", -34, -89, 46, -80), ("K", -34, -106, 46, -89), ("D", -34, -86, 46, -85.5), ("B", -34, -83, 46, -82.5),
]


def relief(xs, zs, height):
    height = np.where((xs > 66) & (zs > -8) & (zs < 18), slope(xs), height)
    # The gallery, the room of the gate and the upper flight outside it.
    return np.where(zs < BACK_Z, flights(xs, zs, K), height)


def flights(xs, zs, rest):
    """The stairs of the gate; `rest` everywhere else."""
    x0, z0 = STAIRS
    half, rise = air.FLIGHT * air.GO, air.FLIGHT * air.RISE
    u, v = xs - x0, z0 - zs                                      # to the left of the room, and along the first flight
    t = np.clip(v / half, 0, 1)
    upper, lower = K - rise * t, APRON + rise * t
    on = (u > -2.9) & (u < 0) & (v > 0) & (v < half + 1.45)
    return np.where(on, np.where(v > half, K - rise, np.where(u > -1.41, upper, lower)), rest)


GROUND = Ground(
    frame=(-40, -130, 124, 24), walk=(-34, -128, 114, 20), paint=[(k, *(float(v) for v in r)) for k, *r in PAINT], relief=relief, around=(4, 4, 6, 4),
    heights={k: K for k in "YHZDBOTVK"},
    shades={"R": (("asphalt",), (1,)), "W": (("slab_a", "slab_c"), (9, 1)), "Y": (("yellow_dk",), (1,)), "H": (("tile_f", "tile_g"), (3, 2)), "Z": (("tile_w", "tile_f"), (4, 1)), "D": (("band_dk",), (1,)), "B": (("band",), (1,)), "O": (("oak",), (1,)),
            "T": (("white_dk", "white"), (5, 1)), "V": (("epoxy",), (1,)), "K": (("carpet",), (1,))},
    names={"Z": "pavement_hall_worn", "Y": "pavement_edge", "H": "pavement_hall", "D": "pavement_dark", "B": "pavement_cream", "O": "pavement_wood", "T": "pavement_tile", "V": "pavement_epoxy", "K": "pavement_carpet"},
)
zone.KINDS.update({k: 3 for k in "YHZDBOTV"}, K=3)

stones = zone.ayuelos.kerb


def kerb(part, x0, y0, x1, y1, *rest, **more):
    """No kerb stones across the road, where the ramp begins."""
    if not (abs(x0 - 66) < .1 and abs(x1 - 66) < .1):
        stones(part, x0, y0, x1, y1, *rest, **more)


zone.ayuelos.kerb = kerb
here = Zone("aeropuerto", shift=SHIFT, ground=GROUND, spare=("front", "back", "gate", "aircraft", "cabin", "inner", "counters", "far"), tall=8)


def ramp():
    """The way up: two lanes that part before the terminal, and what holds them."""
    part, rng = Part(), random.Random(2)
    south = lambda x: float(np.interp(x, (66, 78, 200), (18.2, 6.2, 6.2)))
    north = lambda x: float(np.interp(x, (66, 74, 200), (-8, -6.4, -6.4)))
    xs = [66 + k * 2 for k in range(84)]
    for a, b in zip(xs, xs[1:]):
        ya, yb = float(slope(a)), float(slope(b))
        n = 6
        for k in range(n):
            f = lambda x, t: north(x) + (south(x) - north(x)) * t
            part.face([P(a, f(a, (k + 1) / n), ya), P(b, f(b, (k + 1) / n), yb), P(b, f(b, k / n), yb), P(a, f(a, k / n), ya)], "asphalt")
        for f, flip in ((north, False), (south, True)):          # its walls, down to the car park
            z0, z1 = f(a) + (.5 if flip else -.5), f(b) + (.5 if flip else -.5)
            ring = [P(b, z1, yb), P(a, z0, ya), P(a, z0, UNDER), P(b, z1, UNDER)]
            part.face(ring if not flip else ring[::-1], "concrete" if (a // 2) % 4 else "concrete_b")
            ring = [P(a, z0, ya + .02), P(b, z1, yb + .02), P(b, f(b), yb + .02), P(a, f(a), ya + .02)]
            part.face(ring[::-1] if not flip else ring, "concrete_b")
    stand(part, "pavement_ramp", 0, 0)
    line = lambda f, d: [(x, f(x) + d, float(slope(x))) for x in (66, 70, 74, 78, 90, 104, 120, 140, 160)]
    centred(stand(air.yellow_rail([(60.2, -17.7, 0), (60.2, -13, 0), (60.4, -8.3, 0), *line(north, -.1)], 1), "solid_rail_north", 0, 0))
    centred(stand(air.yellow_rail(line(south, .1)[::-1], 2), "solid_rail_south", 0, 0))
    centred(stand(air.yellow_rail([(x, 18.3, 0) for x in (66, 50, 34, 18, 2, -14, -30)], 3), "solid_rail_bridge", 0, 0))
    curve = [air.front(s, 36.3, 0) for s in air.steps(EAST - WEST, air.LONG, 4, 8)]
    centred(stand(air.yellow_rail([(p.x, -p.y, 0) for p in curve], 4), "solid_rail_curve", 0, 0))


def lines():
    """What is painted on the roads: lanes, arrows, the 30, the blue bays, the zebra."""
    part, rng = Part(), random.Random(6)

    def stripe(x0, z0, x1, z1, color="white", y=.012, worn=.10):
        a, long = x0, x1 - x0
        if z1 - z0 > long:
            air.flat(part, x0, z0, x1, z1, y, color)
            return
        while a < x1 - .01:
            b = min(x1, a + rng.uniform(.6, 1.8))
            if rng.random() > worn:
                h0, h1 = float(slope(np.array(a))), float(slope(np.array(b)))
                part.face([P(a, z1, y + h0), P(b, z1, y + h1), P(b, z0, y + h1), P(a, z0, y + h0)], color)
            a = b
    for x in range(-28, 64, 5):
        stripe(x, -4.36, x + 2.2, -4.24)
        stripe(x, -.06, x + 2.2, .06)
        stripe(x, 13.6, x + 2.2, 13.72)
    stripe(-30, 3.62, 66, 3.74, worn=.2)
    stripe(-30, 17.3, 66, 17.42, worn=.2)
    stripe(66, -5.95, 116, -5.83, worn=.1)
    stripe(78, 5.6, 116, 5.72, worn=.1)
    for x in range(70, 114, 5):
        stripe(x, -.2, x + 2.4, -.08)
    for x, z in ((98, -3.1), (98, 2.7), (80, -3.1)):               # arrows: they point to -x
        h = lambda u: float(slope(np.array(u))) + .013
        part.face([P(x, z + .08, h(x)), P(x + 3, z + .08, h(x + 3)), P(x + 3, z - .08, h(x + 3)), P(x, z - .08, h(x))], "white")
        part.face([P(x, z + .42, h(x)), P(x, z - .42, h(x)), P(x - 1.2, z, h(x - 1.2))], "white")
    ring = lambda cx, cz, a, b, n=28: [P(cx + a * math.cos(math.tau * k / n), cz + b * math.sin(math.tau * k / n), .013) for k in range(n)]
    for cx, cz in ((35.2, -2.0), (35.2, 1.9), (-12, -2.0), (54, -2.0)):
        o, i = ring(cx, cz, 3.3, 1.55), ring(cx, cz, 3.0, 1.36)
        for k in range(28):
            j = (k + 1) % 28
            f = part.face([o[k], o[j], i[j], i[k]], "white")
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
        kit.text(part, "30", 3.2, kit.frame(P(cx, cz, .014), (0, 1, 0), (-1, 0, 0)) @ Matrix.Diagonal((.52, 1, 1, 1)), "white", weight=1.0)
    for x in (28.5, 34.5):                                        # blue bays of the pavement's edge
        air.flat(part, x, -7.9, x + 5.6, -5.4, .010, "way_blue")
        for a, b, c, d in ((x, -7.9, x + 5.6, -7.78), (x, -5.52, x + 5.6, -5.4), (x, -7.9, x + .12, -5.4), (x + 5.48, -7.9, x + 5.6, -5.4)):
            air.flat(part, a, b, c, d, .014, "white")
    for k in range(9):                                             # the zebra to door 5
        air.flat(part, 14.6, -7.6 + k * 1.28, 19.0, -7.0 + k * 1.28, .012, "white")
        if k < 7:
            air.flat(part, 14.6, 9.8 + k * 1.2, 19.0, 10.4 + k * 1.2, .012, "white")
    for x0, x1, z in ((-24, -9, .0),):                             # yellow hatching before the army's line
        for k in range(8):
            a = x0 + k * 1.9
            part.face([P(a, 3.4, .012), P(a + .3, 3.4, .012), P(a + 3.3, -5, .012), P(a + 3.0, -5, .012)], "yellow")
    # Tactile strip and the pale slabs along the edge of the pavement.
    air.flat(part, WEST, -9.6, 60, -9.2, K + .006, "yellow_dk")
    for x in range(-28, 60, 3):
        air.flat(part, x, -9.1, x + 1.5, -8.55, K + .006, "stone_lt")
    centred(part.finish("marks_bridge"))
    # Joints of the pavement; irregular slabs on the island.
    part = Part()
    for x in np.arange(-29, 60, 1.2):
        air.flat(part, x - .012, -17.9, x + .012, -9.7, K + .005, "cobble_a")
    for z in np.arange(-17, -9.8, 1.2):
        for x in range(-30, 60, 10):
            air.flat(part, x, z - .012, x + 10, z + .012, K + .005, "cobble_a")
    rng = random.Random(12)
    points = {}
    nx, nz = 92, 6
    for i in range(nx + 1):
        for j in range(nz + 1):
            points[i, j] = (WEST + 82 * i / nx + (rng.uniform(-.36, .36) if 0 < i < nx else 0), 4.1 + 5.3 * j / nz + (rng.uniform(-.32, .32) if 0 < j < nz else 0))
    for (i, j), (x, z) in points.items():
        for q in ((i + 1, j), (i, j + 1)) if rng.random() < .8 else ((i, j + 1),):
            if q in points and not (j in (0, nz) and q[1] == j):
                a, b = P(x, z, K + .005), P(*points[q], K + .005)
                side = (b - a).normalized().cross(Vector((0, 0, 1))) * .014
                part.face([a + side, b + side, b - side, a - side][::-1], "cobble_a")
    centred(part.finish("marks_slabs"))


def car_park():
    """What lies below the bridge: the cars that nobody came back for, and the arrivals road."""
    part = Part()
    step = 20
    for x in range(-180, 260, step):
        for z in range(-60, 200, step):
            if z + step <= -100 or (x < 120 and z + step < -18):
                continue
            air.flat(part, x, z, x + step, z + step, UNDER, ("asphalt", "asphalt", "cobble_d")[(x // step * 5 + z // step * 3) % 3])
    part.finish("road_under")
    lines_ = Part()
    rng = random.Random(3)
    kinds = [stand(air.small_car(color, n), f"car_{n}", 0, 0) for n, color in enumerate(("white", "crimson", "way_blue", "seat", "yellow", "chrome", "sea"))]
    spots = []
    for row, z in enumerate((30, 36.2, 47, 53.2, 64, 70.2, 81, 87.2)):
        for k in range(40):
            x = -56 + k * 2.65
            if math.hypot(x + 30, z - 36) < 30 and x < -30 and z < 40 and x < -44:
                continue
            air.flat(lines_, x - 1.36, z - 2.5, x - 1.26, z + 2.5, UNDER + .02, "white")
            if rng.random() < .62 and x < 62:
                spots.append((x, z, 180 if row % 2 else 0))
    for z in (-10, -4, 10, 26):                                     # and beside the ramp, under the pier
        for k in range(24):
            x = 74 + k * 2.65
            if z > 8 or z < -8:
                spots.append((x, z - 16 if z < 0 else z, 0))
    lines_.finish("marks_under")
    first = {}
    for n, (x, z, turn) in enumerate(spots):
        k = rng.choices(range(7), (6, 1, 1, 3, 2, 4, 1))[0]
        if k not in first:
            first[k] = kinds[k]
            kinds[k].matrix_world = at(x, z, turn + rng.uniform(-3, 3), UNDER)
        else:
            again(kinds[k], f"car_{k}_{n}", x, z, turn + rng.uniform(-3, 3), UNDER)
    fence = stand(air.fence_bars(24), "fence_park_0", 70, 7.6, 0, UNDER)
    again(fence, "fence_park_1", 94, 7.6, 0, UNDER)
    trees = Part()                                                 # behind the car park, towards the avenue
    for k in range(46):
        x, z = -110 + k * 6 + rng.uniform(-2, 2), rng.uniform(112, 150)
        tall = rng.uniform(8, 15)
        air.pillar(trees, x, z, UNDER, UNDER + tall * .5, .3, "trunk", 6)
        for j in range(3):
            r = rng.uniform(1.8, 3.4)
            trees.lathe([(.2, -r * .8), (r, -r * .2), (r * .8, r * .5), (.2, r)], 7, P(x + rng.uniform(-1.6, 1.6), z + rng.uniform(-1.6, 1.6), UNDER + tall * (.55 + .16 * j)), rng.choice(("hill_b", "hill_d", "leaf_dk", "hill_a")))
    centred(trees.finish("block_trees"))


def terminal():
    """The outside: front, roof, name, the two piers, the bridge's edge and the tower."""
    s0 = 0
    centred(stand(air.facade(0, air.LONG * 6 / 15, (5,)), "front_glass_east", 0, 0))
    centred(stand(air.facade(air.LONG * 6 / 15, air.LONG, ()), "front_glass_west", 0, 0))
    stand(air.roof(), "front_roof", 0, 0)
    q = air.front(air.DOORS[9], 1.6)
    centred(stand(air.dorado(), "front_name", q.x, -q.y, 90, K))
    stand(air.bridge_road(), "pavement_turn", 0, 0)
    stand(air.deck(), "front_deck", 0, 0)
    # The east end of the hall: glass as well, over the works beside it.
    part = Part()
    w = air.wall(part, EAST, GLASS_Z, EAST, -68)
    for k in range(10):
        u0, u1 = w.long * k / 10, w.long * (k + 1) / 10
        for i in range(5):
            v0, v1 = K + 2.37 * i, K + 2.37 * (i + 1)
            w.panel(u0 + .04, u1 - .04, v0 + .05, v1 - .05, air.sheen(k * 5.0, i))
            w.slab(u0, u1, v1 - .06, v1 + .06, "roof_b", .08, -.05)
        w.slab(u0 - .2, u0 + .2, UNDER, 12.4, "column", .35, -.2, .03)
    w.slab(0, w.long, UNDER, K, "concrete_b", .05, -.2)
    w.slab(-.2, w.long + .2, 12, 13.2, "soffit", .2, -.2)
    # And its other end, where the name is.
    e = air.front(air.LONG, 0)
    w = air.wall(part, e.x - 60, -e.y, e.x, -e.y)
    for k in range(12):
        for i in range(5):
            w.panel(5 * k + .04, 5 * k + 4.96, K + 2.37 * i + .05, K + 2.37 * (i + 1) - .05, air.sheen(k * 5.0, i))
        w.slab(5 * k - .1, 5 * k + .1, K, 12, "roof_b", .1, -.05)
    w.slab(0, w.long, UNDER, K, "concrete_b", .05, -.2)
    w.slab(0, w.long, 12, 14, "soffit", .2, -.2)
    centred(part.finish("front_ends"))
    works = stand(air.scaffold(15, 9.6), "front_works", 57, -40, 0, UNDER + 1.5)
    centred(stand(air.pier(56.5, 230), "front_pier_east", 0, 0))
    centred(stand(air.pier(-190, -85, z1=-66, sides="n", ends="w"), "front_pier_west", 0, 0))
    centred(stand(air.back(-84, 66, gates=(GATE,)), "back_wall", 0, 0))
    centred(stand(air.tower_control(), "tower_control", -330, -22, 8, UNDER))
    centred(stand(air.tower_lights(), "tower_beacon", -330, -22, 8, UNDER))


def inner_shell():
    """Walls, ceilings and columns of what one walks through."""
    # The ceiling of the hall and of the waiting room.
    part = Part()
    strips = [50 - 15.12 * k + .9 for k in range(6)]
    h = air.ceiling(part, HALL[0], -18, 56, -62, 12.0, 11.0, strips)
    air.rounds(part, [(x + 4 + 6 * (n % 2), z) for x in range(-30, 46, 12) for n, z in enumerate((-23, -30, -38, -47, -55))], h)
    centred(part.finish("inner_ceiling_hall"))
    part = Part()
    h = air.ceiling(part, WAIT[0], WAIT[3], WAIT[2], WAIT[1], 8.2, 7.3, strips[1:], lights=False)
    air.rounds(part, [(x + 3.5 * (n % 2), z) for x in range(-31, 45, 7) for n, z in enumerate((-83, -88, -94, -100))], h)
    centred(part.finish("inner_ceiling_wait"))
    part = Part()
    for x0, z0, x1, z1 in (CONTROL, BELTS, STAFF, RADIO, PASSAGE):
        air.flat(part, x0, z0, x1, z1, LOWER, "white_dk" if (x0, z0) != BELTS[:2] else "soffit", True)
    for k in range(5):                                             # ducts over the belts
        air.block(part, -6 + k * 7.6, -71, LOWER - .55, 1.0, 17, .45, "roof_b", .04)
    centred(part.finish("inner_ceiling_low"))

    # Between the hall and what lies behind it: the wall of the counters.
    part = Part()
    tall = 11.0
    n = air.partition(part, HALL[0], -62, 56, -62, tall, ("white", "white_dk"), [(4, 20, 3.9), (70, 72.4, 2.25)])
    n.slab(3.7, 20.3, 3.9, 5.5, "way_green", .30, .1, .03)
    n.words("SALAS DE ESPERA   >   GATES 20-40", 12, 4.95, .52, "sea_lt", .315, 1.3, slot=LIT)
    n.words("CONTROL DE SÍNTOMAS: TODOS PASAN", 12, 4.25, .38, "yellow_lt", .315, 1.3)
    for u0, u1 in ((21, 36), (57, 88)):                            # glazed galleries over the counters
        for k in range(round((u1 - u0) / 2.5)):
            a, b = u0 + 2.5 * k, u0 + 2.5 * (k + 1)
            n.panel(a + .04, b - .04, 5.8, 9.2, air.sheen(u0 + k * 2.5, 1), .16)
            n.slab(a - .04, a + .04, 5.7, 9.3, "steel", .22, .1)
        n.slab(u0, u1, 5.5, 5.8, "column", .5, .1)
        n.slab(u0, u1, 9.2, 9.4, "column", .3, .1)
    # The west end of the hall, closed by its shutters since the evening before.
    w = air.partition(part, HALL[0], GLASS_Z, HALL[0], -62, 12, ("roof_dk", "white_dk"))
    for k in range(5):
        w.shutter(1.4 + k * 8.5, 8.6 + k * 8.5, K, 4.4, .14, "roof_b", "roof_dk")
    w.slab(.6, 43.4, 4.9, 6.3, "ink", .30, .1)
    w.words("PUERTAS 6 A 9 CERRADAS", 22, 5.6, .72, "gold", .315, 1.3)
    # The side of the shops.
    e = air.partition(part, 46, -62, 46, GLASS_Z, 11.8, ("white", "white_dk"), [(2, 10, 3.3), (12, 24, 3.3), (26, 40, 3.5)])
    for u0, u1, words, ground, ink in ((2, 10, "CAMBIO / EXCHANGE", "way_blue", "white"), (12, 24, "DROGUERÍA EL ALIVIO", "way_green", "white"), (26, 40, "CAFÉ EL TINTERO", "oak_dk", "white")):
        e.slab(u0 - .2, u1 + .2, 3.55, 4.75, ground, .45, .1, .04)
        e.words(words, (u0 + u1) / 2, 4.15, .62, ink, .465, 1.45)
    e.shutter(2.1, 9.9, K, 3.3, .0, "steel", "steel_dk")
    for k in range(14):                                            # a gallery of glass over them
        e.panel(1 + 3 * k + .05, 1 + 3 * (k + 1) - .05, 5.9, 9.4, air.sheen(k * 3, 2), .16)
        e.slab(1 + 3 * k - .04, 1 + 3 * k + .04, 5.8, 9.5, "steel", .22, .1)
    e.slab(0, 44, 5.5, 5.85, "column", .6, .1)
    # Between the shops, and their backs.
    for z in (-51, -37, -22):
        air.partition(part, 46, z, 55.4, z, 3.9, ("white", "white_dk"))
    air.partition(part, 55.4, -62, 55.4, -18, 4.6, ("white", "column"))
    air.flat(part, 46, -62, 55.4, -18, 3.9, "white_dk", True)
    centred(part.finish("inner_walls_hall"))

    # The rooms behind the counters.
    part = Part()
    a, b = ("white", "white"), ("white", "epoxy")
    air.partition(part, -30, -62, -30, -80, LOWER, a)
    air.partition(part, -10, -80, -10, -62, LOWER, ("epoxy", "white"), [(6.6, 8.0, 2.3)])
    air.partition(part, 28, -80, 28, -62, LOWER, ("white", "epoxy"), [(12.4, 13.5, 2.2)])
    air.partition(part, 28, -71, 38, -71, LOWER, ("white", "white"))
    air.partition(part, 38, -80, 38, -62, LOWER, ("white", "white"), [(3.4, 4.5, 2.2), (13.4, 14.5, 2.2)])
    air.partition(part, 42, -62, 42, -80, LOWER, ("white", "white"))
    s = air.partition(part, 46.1, -80, -34, -80, 8.2, ("white", "white_dk"), [(4.7, 7.1, 2.25), (10, 15.4, 2.3), (59, 75, 3.6)])
    for k, (u0, u1) in enumerate(((10, 15.4),)):                    # the window of whoever watched the apron
        s.panel(u0, u1, K, 1.05, "white", .0)
        s.panel(u0 + .05, u1 - .05, 1.1, 2.25, "glass", .0, kit.GLASS)
        for u in (u0, (u0 + u1) / 2, u1):
            s.slab(u - .04, u + .04, 1.05, 2.3, "column", .08, -.08)
        s.slab(u0, u1, K, 1.08, "white_dk", .10, -.10)
    for u0, u1, words, ground, ink in ((18.5, 32.5, "LIBRE DE IMPUESTOS", "white", "crimson"), (35, 45, "RECUERDOS", "white", "way_blue"), (47, 56, "TINTERO EXPRÉS".replace("É", "E"), "white", "oak_dk")):
        s.slab(u0 - .2, u1 + .2, 3.0, 4.1, ground, .55, .1, .05)
        s.words(words, (u0 + u1) / 2, 3.55, .58, ink, .565, 1.5)
        s.shutter(u0, u1, K, 3.0, .10, "steel", "steel_dk")
    s.slab(58.6, 75.4, 3.6, 4.6, "way_green", .30, .1, .03)
    # Its two ends.
    for x0, z0, x1, z1, words in ((WAIT[0], -80, WAIT[0], -106, "PUERTAS 20 A 31"), (46, -106, 46, -80, "PUERTAS 36 A 40")):
        w = air.partition(part, x0, z0, x1, z1, 8.2, ("roof_dk", "column"))
        w.shutter(2, 13, K, 3.8, .14, "roof_b", "roof_dk")
        w.shutter(14, 25, K, 3.8, .14, "roof_b", "roof_dk")
        w.slab(2, 25, 4.2, 5.3, "ink", .3, .1)
        w.words(words, 13.5, 4.75, .6, "gold", .315, 1.3)
    centred(part.finish("inner_walls_back"))

    big = [stand(air.column(11.9), "inner_column_0", 49.3 - 15.12, -24.5, 0, K)]
    for n, (x, z) in enumerate([(49.3 - 15.12 * k, z) for z in (-24.5, -52.5) for k in range(1, 6)][1:], 1):
        big.append(again(big[0], f"inner_column_{n}", x, z, 0, K))
    x = 49.3 - 15.12
    band = Part()                                                   # the black band that one of them has in the photo
    band.lathe([(.56, 1.25), (.56, 2.75)], 16, (0, 0, 0), "ink")
    for turn in (20, 140, 260):
        m = Matrix.Rotation(math.radians(turn), 4, "Z")
        for words, v, color in (("ENCUENTRA", 2.35, "gold"), ("TU PUERTA", 2.08, "white"), ("Y NO TE", 1.81, "white"), ("SEPARES", 1.54, "gold")):
            kit.text(band, words, .145, m @ kit.frame(Vector((0, -.575, v)), (1, 0, 0), (0, 0, 1)), color, weight=1.3)
    stand(band, "paper_band", x, -24.5, 0, K)
    low = stand(air.column(8.2 - K), "inner_column_low_0", 34.2, -91, 0, K)
    for n, (x, z) in enumerate([(34.2 - 15.12 * k, z) for z in (-91, -104.6) for k in range(5) if (k, z) != (0, -104.6)][1:], 1):
        again(low, f"inner_column_low_{n}", x, z, 0, K)


def hall():
    """The counters, and the queue that never boarded."""
    rng = random.Random(41)
    names = [("PÁRAMO", "gold_dk"), ("PÁRAMO", "gold_dk"), ("NACIONALES", "way_green"), ("INTERNACIONAL", "seat")]
    centred(stand(air.counters(18, names), "counters_long", -4, -61.86, 0, K))
    centred(stand(air.gold_wall(21, 5), "counters_gold", 4, -61.8, 0, 4.15))
    # Ropes: the lane from the counters to the control, and the pens before the counters.
    lane = [(31.5, -50.6), (24, -50.6), (17, -50.6), (10, -50.6), (3, -50.6), (-4, -50.6), (-11, -50.6), (-15.5, -53), (-17.6, -57)]
    inner = [(31.5, -48.4), (24, -48.4), (17, -48.4), (10, -48.4), (3, -48.4), (-4, -48.4), (-12, -48.4), (-18, -51), (-20.4, -55), (-20.6, -58.5)]
    fine = lambda path: [p for a, b in zip(path, path[1:]) for p in ((a, tuple((np.array(a) + b) / 2)) if math.dist(a, b) > 5 else (a,))] + [path[-1]]
    centred(stand(air.rope(fine(lane), fallen=(5, 6)), "ropes_a", 0, 0))
    centred(stand(air.rope(fine(inner), fallen=(9,)), "ropes_b", 0, 0))
    pens = [[(x, -52.6), (x, -56.2)] for x in (28, 20, 12, 4)]
    for n, path in enumerate(pens):
        centred(stand(air.rope(path), f"ropes_pen_{n}", 0, 0))
    # The queue itself: a case where every person stood, all looking to the control.
    path = [Vector(p) for p in ((30.5, -49.5), (-12, -49.5), (-16.8, -52.2), (-19.0, -56), (-19.1, -60.2))]
    walked, spots = 0.0, []
    for a, b in zip(path, path[1:]):
        long = (b - a).length
        while walked < long:
            p = a.lerp(b, walked / long)
            spots.append((p.x, p.y, math.degrees(math.atan2((b - a).x, (b - a).y))))
            walked += rng.uniform(.95, 1.5)
        walked -= long
    for n, (x, z, way) in enumerate(spots):
        x, z = x + rng.uniform(-.28, .28), z + rng.uniform(-.28, .28)
        if n % 11 == 6:
            stand(air.open_case(n), f"case_open_{n}", x, z, rng.uniform(0, 180), K)
        elif n % 9 == 4:
            stand(air.trolley(n, rng.choice((2, 3))), f"case_trolley_{n}", x, z, way + rng.uniform(-14, 14), K)
        else:
            stand(air.luggage(n, rng.choice((1, 1, 2, 3)), rng.choice((0, 0, 1))), f"case_queue_{n}", x, z, way + rng.uniform(-24, 24), K)
    marks_of_hall()
    left_by_the_queue()
    # White casings, signs and machines down the middle of the hall.
    first = stand(air.capsule(), "capsule_0", 40, -38, 0, K)
    for n, x in enumerate((25, 10, -5, -20), 1):
        again(first, f"capsule_{n}", x, -38, 0, K)
    k0 = stand(air.kiosk(), "kiosk_0", 27, -41.5, 0, K)
    for n, (x, turn) in enumerate(((25.6, 0), (24.2, 0), (22.8, 180), (6.2, 0), (4.8, 0), (3.4, 170)), 1):
        again(k0, f"kiosk_{n}", x, -41.5, turn, K)
    stand(air.totem("SALIDAS|DEPARTURES|PUERTAS 20-40|<   SALAS"), "totem_0", 12.5, -26.5, 0, K)
    stand(air.totem("DROGUERÍA|CAFÉ|CAMBIO|TIENDAS   >"), "totem_1", 36, -30, 0, K)
    stand(air.totem("CONTROL DE|SÍNTOMAS|TODOS PASAN|POR AQUÍ   ^", ground="way_green", ink="yellow_lt"), "totem_2", -9.5, -56.2, 25, K)
    # Hanging signs of steel and yellow.
    for n, (x, z, words) in enumerate(((18, -34, "MOSTRADORES 31-48   ^"), (-8, -45, "<   SALAS DE ESPERA   20-40"))):
        part = Part()
        air.board(part, 0, 0, 0, 7.4, .95, 0, words, "ink", "gold", .42, .16, "column_dk")
        air.board(part, 0, -.1, 0, 7.4, .95, 180, "VUELOS CANCELADOS", "ink", "white", .42, .16)
        for u in (-3, 3):
            air.rod(part, (u, 0, .95), (u, 0, 11.3 - 4.6), .05, "steel")
        stand(part, f"paper_sign_{n}", x, z, 0, 4.6)
    # The board of flights: all of them say the same.
    part = Part()
    part.box((7.2, .3, 3.0), (0, 0, 1.5), "ink", .04)
    kit.text(part, "SALIDAS", .30, kit.frame(Vector((-2.55, -.16, 2.72)), (1, 0, 0), (0, 0, 1)), "gold", weight=1.3, slot=LIT)
    kit.text(part, "DEPARTURES", .22, kit.frame(Vector((2.35, -.16, 2.72)), (1, 0, 0), (0, 0, 1)), "white", weight=1.3, slot=LIT)
    for n, (hour, place, gate, state) in enumerate((("05:40", "CALI", "31", "CANCELADO"), ("06:15", "MEDELLIN", "22", "CANCELADO"), ("07:00", "CARTAGENA", "28", "CANCELADO"), ("07:30", "LETICIA", "36", "CANCELADO"), ("08:10", "PASTO", "25", "CANCELADO"), ("--:--", "ÚLTIMO VUELO", "34", "EMBARCANDO"))):
        z = 2.26 - n * .37
        color = "yellow_lt" if n == 5 else "white"
        part.box((6.9, .01, .32), (0, -.152, z), "seat_dk" if n % 2 else "ink")
        for words, u in ((hour, -2.85), (place, -1.05), (gate, .85), (state, 2.25)):
            kit.text(part, words, .18, kit.frame(Vector((u, -.165, z)), (1, 0, 0), (0, 0, 1)), color if words != "CANCELADO" else "bus_red_lt", weight=1.25, slot=LIT)
    part.box((6.9, .10, .05), (0, -.10, -.03), "lens", slot=LIT)              # its own tube, under it
    for u in (-3, 3):
        air.bar(part, (u, 0, 3), (u, 0, 7.2), .06, "steel")
    stand(part, "paper_flights", 5, -36, 0, 4.5)
    part = Part()
    part.box((9.0, .06, 2.6), (0, 0, 1.3), "crimson", .01)
    for side in (-1, 1):
        f = kit.frame(Vector((0, side * .034, 0)), (-side, 0, 0), (0, 0, 1))
        q = lambda u, v: f @ Vector((u, v, .003))
        for ring, color in (([(-4.4, .1), (-1.7, .1), (-3.2, 1.7)], "crimson_dk"), ([(-3.4, .1), (-.4, .1), (-2.0, 2.2)], "violet"), ([(-2.35, 1.74), (-1.72, 1.74), (-2.0, 2.2)], "white"), ([(-3.0, 1.9), (-1.2, 2.32), (-1.0, 2.42), (-2.0, 2.35)], "gold")):
            part.face([q(u, v) for u, v in ring], color)
        kit.text(part, "NOS VEMOS", .62, f @ Matrix.Translation((1.9, 1.72, .004)), "white", weight=1.5)
        kit.text(part, "AL VOLVER", .62, f @ Matrix.Translation((1.9, .86, .004)), "gold", weight=1.5)
    for u in (-4, 4):
        air.bar(part, (u, 0, 2.6), (u, 0, 5.8), .04, "steel_dk")
    stand(part, "paper_banner_red", 19, -21.4, 0, 6.0)
    # The green boxes over the ways out still have their batteries.
    for n, (x, z, turn, y, arrow) in enumerate(((39.2, -61.80, 0, 2.62, ""), (18.2, -18.42, 180, 3.35, ""), (40.2, -80.20, 180, 2.62, ""), (40.2, -79.76, 0, 2.62, ""), (GATE, -117.92, 0, 2.42, "<"), (-20.8, -79.70, 0, 3.75, ""), (-10.22, -72.7, -90, 2.5, ""))):
        stand(air.exit_sign(arrow=arrow), f"paper_exit_{n}", x, z, turn, y)
    # What people dropped, and what the staff left.
    for n, (x, z, load) in enumerate(((41, -22, 3), (33, -21.4, 0), (31.6, -20.8, 2), (-27, -21, 3), (-26.4, -23, 0), (24.6, -29.4, 3))):
        stand(air.trolley(60 + n, load), f"case_cart_{n}", x, z, rng.uniform(0, 360), K)
    for n, (x, z, c) in enumerate(((42.6, -20.4, 4), (-30.6, -38.6, 5), (38, -44, 2), (12, -21, 2))):
        stand(air.luggage(80 + n, c, 1), f"case_heap_{n}", x, z, rng.uniform(0, 360), K)
    for n, (x, z, turn) in enumerate(((2, -23, 0), (-15, -20.6, 0), (-14, -40.6, 90), (43.4, -56, 90))):
        stand(air.bench(4 if n < 2 else 3), f"bench_hall_{n}", x, z, turn + (0 if n else 6), K)
    stand(air.bin_(), "bin_0", 30, -26, 0, K)
    stand(air.wet_floor(), "wet_0", 24, -33, 20, K)
    railing = Part()                                                # around the hole of the stairs to arrivals, shut
    air.railing(railing, [(-24, -19.6), (-24, -30), (-19, -30), (-19, -19.6)], 0, 1.05, 3)
    air.block(railing, -21.5, -24.8, 0, 4.8, 10.2, .10, "yellow_dk")
    for k in range(9):
        air.block(railing, -23.6 + k * .53, -24.8, .10, .5, 10.0, .05, ("plank", "plank_lt", "plank_dk")[k % 3], .01)
    stand(railing, "solid_stairs_shut", 0, 0, 0, K)


def marks_of_hall():
    """The joints of the big tiles, and where to stand while one waits, two metres apart."""
    part = Part()
    x0, z0, x1, z1 = HALL
    y, w = K + .004, .013
    for x in range(x0 + 1, x1):
        for a in np.arange(z0, z1, 4.0):
            air.flat(part, x - w, a, x + w, min(z1, a + 4), y, "tile_j")
    for z in range(z0 + 1, z1):
        for a in np.arange(x0, x1, 4.0):
            air.flat(part, a, z - w, min(x1, a + 4), z + w, y, "tile_j")
    centred(part.finish("marks_hall_joints"))
    part = Part()
    for x in range(WAIT[0] + 2, WAIT[2], 2):                       # the carpet: seams of its strips
        for a in np.arange(WAIT[1], -89, 4.0):
            air.flat(part, x - .012, a, x + .012, min(-89, a + 4), y, "carpet_dk")
    centred(part.finish("marks_carpet"))
    part, rng = Part(), random.Random(9)
    for x0, z0, x1, z1 in ((46, -36, 55.4, -22), RADIO):            # planks
        for k in range(round((z1 - z0) / .5)):
            z = z0 + k * .5
            air.flat(part, x0, z - .008, x1, z + .008, y, "oak_dk")
            for x in np.arange(x0 + rng.uniform(.2, 2.4), x1, 2.6):
                air.flat(part, x - .008, z, x + .008, z + .5, y, "oak_dk")
    for x0, z0, x1, z1 in ((46, -50, 55.4, -38), CONTROL):          # small tiles
        for x in np.arange(x0 + .5, x1, .5):
            air.flat(part, x - .006, z0, x + .006, z1, y, "roof_b")
        for z in np.arange(z0 + .5, z1, .5):
            air.flat(part, x0, z - .006, x1, z + .006, y, "roof_b")
    centred(part.finish("marks_floors"))
    part = Part()
    path = [Vector(p) for p in ((18.2, -21), (18.2, -31), (32.4, -45), (33, -49.4))]
    for a, b in zip(path, path[1:]):
        long, way = (b - a).length, (b - a).normalized()
        k = 0.0
        while k < long - .6:
            c = a + way * k
            ring = [P(c.x + .24 * math.cos(math.tau * i / 14), c.y - .24 * math.sin(math.tau * i / 14), y + .003) for i in range(14)]
            part.face(ring, "yellow")
            side = Vector((-way.y, way.x))
            for s in (-1, 1):                                       # two soles
                q = c + side * .075 * s
                part.face(sorted_up([P(*(q + way * u + side * v), y + .006) for u, v in ((-.13, -.035), (-.13, .035), (.13, .045), (.13, -.045))]), "ink")
            k += 2.0
    # Tape that says where to: arrows to the control, along the inner side of the queue.
    for x in (26, 18, 10, 2, -6):
        air.flat(part, x, -47.65, x + 2.4, -47.5, y + .003, "yellow")
        part.face(sorted_up([P(x - .5, -47.575, y + .003), P(x, -47.3, y + .003), P(x, -47.85, y + .003)]), "yellow")
    centred(part.finish("marks_queue"))


def sorted_up(ring):
    """The same ring, seen from above."""
    n = (ring[1] - ring[0]).cross(ring[2] - ring[0])
    return ring if n.z > 0 else ring[::-1]


def left_by_the_queue():
    """Two nights of waiting: where families slept, what had to stay, blankets by number."""
    for n, (x, z, turn, beds, toy) in enumerate(((9.6, -19.8, 0, 3, "bear"), (-4.4, -19.7, 0, 2, None), (-9.4, -19.9, 0, 3, "plane"), (-30.4, -34.6, 90, 3, None), (-30.5, -42.6, 90, 2, "ball"), (-11.2, -27.0, 180, 2, None), (38.4, -19.9, 0, 2, None))):
        stand(air.slept(n + 1, beds, toy), f"paper_slept_{n}", x, z, turn, K)
    for n, (x, z, turn) in enumerate(((11.3, -19.0, 10), (7.8, -18.9, -14), (-5.6, -18.9, 24), (-11.2, -18.9, 0), (-31.2, -33.0, 90), (-31.3, -41.4, 70), (-10.2, -25.6, 200), (39.6, -19.0, -20))):
        stand(air.pack_(40 + n), f"case_pack_{n}", x, z, turn, K)
    stand(air.left_behind(3), "solid_left_behind", -9.2, -59.7, 0, K)
    stand(air.pram(), "case_pram", -6.0, -57.9, 130, K)
    part = Part()
    air.board(part, 0, 0, .95, 2.9, 1.25, 0, "SOLO LO QUE LLEVE PUESTO|LO DEMÁS SE QUEDA AQUÍ", "white", "ink", .19, .06, "column_dk")
    for u in (-1.2, 1.2):
        air.rod(part, (u, 0, 0), (u, 0, .95), .05, "iron")
    stand(part, "solid_board_leave", -12.9, -57.0, 24, K)
    stand(air.blankets(5), "solid_blankets", -30.6, -50.4, 90, K)
    part = Part()
    air.board(part, 0, 0, 0, 2.6, .8, 0, "COBIJAS|UNA POR FAMILIA", "way_green", "white", .20, .05)
    stand(part, "paper_board_blankets", -31.7, -50.4, 90, 2.0)


def shops():
    """The chemist's and the café."""
    # Chemist's: x 46..55, z -51..-37; the counter across, shelves on every wall.
    for n, (x, z, turn, long) in enumerate(((54.9, -44, -90, 9), (50.8, -50.7, 0, 7.6), (50.8, -37.4, 180, 7.6))):
        stand(air.shelves(long, 2.4, .42, 20 + n, full=.30), f"solid_shelf_chemist_{n}", x, z, turn, K)
    for n, (x, z) in enumerate(((48.4, -40.4), (48.4, -47.4))):
        stand(air.shelves(2.2, 1.4, .36, 30 + n, full=.35), f"solid_shelf_isle_{n}", x, z, 90, K)
        stand(air.shelves(2.2, 1.4, .36, 34 + n, full=.25), f"solid_shelf_isle_b{n}", x + .02, z, -90, K)
    part = Part()
    part.box((5.2, .62, 1.02), (0, 0, .51), "white", .02)
    part.box((5.3, .70, .05), (0, 0, 1.04), "way_green", .01)
    part.box((.40, .34, .30), (1.4, .02, 1.21), "ink", .02)
    for k in range(5):
        part.box((.12, .08, .16), (-2.1 + k * .2, -.1, 1.15), ("crimson", "white", "way_blue", "white", "yellow")[k], .01)
    stand(part, "solid_counter_chemist", 52.4, -44.4, -90, K)
    part = Part()                                                   # goods on the floor, and the sign of the queue
    rng = random.Random(77)
    for k in range(34):
        x, z = rng.uniform(46.6, 51.6), rng.uniform(-50, -38)
        part.box((rng.uniform(.08, .16), rng.uniform(.05, .1), .05), P(x, z, K + .026), rng.choice(("white", "crimson", "way_blue", "sea_lt", "yellow", "white")), .008, turn=Matrix.Rotation(rng.uniform(0, 3), 3, "Z"))
    centred(part.finish("litter_chemist"))
    # Café: x 46..55, z -36..-22, open towards the hall.
    stand(air.cafe_bar(7.4), "solid_cafe_bar", 52.2, -30, -90, K)
    stand(air.shelves(6, 1.0, .35, 50, goods=("white", "oak_dk", "crimson", "ink"), color="oak_dk"), "solid_shelf_cafe", 54.9, -30, -90, K)
    part = Part()
    air.board(part, 0, 0, 0, 6.6, 1.1, 0, "TINTO   PERICO   AROMÁTICA|CHOCOLATE   ALMOJÁBANA   PONQUÉ", "ink", "oak_lt", .26, .06)
    stand(part, "paper_menu", 54.8, -30, -90, 2.3)
    for n, (x, z, turn) in enumerate(((47.6, -24.4, 20), (47.8, -28.4, 75), (47.5, -33.6, -10), (43.6, -26, 40), (43.8, -31.4, 0))):
        stand(air.bistro(n), f"bistro_{n}", x, z, turn, K)
    stand(air.shelves(2.0, 2.0, .6, 9, goods=("way_blue", "crimson", "yellow", "sea_lt"), full=.4), "solid_fridge_cafe", 49, -22.4, 180, K)
    for n, (x, z) in enumerate(((44.6, -36.8), (44.6, -51.2))):
        stand(air.plant(1.7, n), f"plant_{n}", x, z, 0, K)


def control():
    """The control of symptoms: two lanes, a green one and a red one, and where the others waited."""
    # At the opening of the hall: bags of sand, blocks and the boards of the rule.
    part = Part()
    air.board(part, 0, 0, 1.0, 3.6, 1.5, 0, "NADIE ABORDA|CON SÍNTOMAS", "white", "crimson", .46, .06, "column_dk")
    for u in (-1.5, 1.5):
        air.rod(part, (u, 0, 0), (u, 0, 1.0), .06, "iron")
    stand(part, "solid_board_rule", -14.2, -60.6, -14, K)
    stand(air.sandbags(2.6, 5, 1), "solid_bags_0", -26.4, -60.2, 0, K)
    stand(air.sandbags(2.2, 4, 2), "solid_bags_1", -12.6, -58.8, 70, K)
    # Three frames: two for the green lane, one for the red one.
    a = stand(air.arch(), "solid_arch_0", -19.6, -64.4, 0, K)
    again(a, "solid_arch_1", -22.2, -64.4, 0, K)
    stand(air.arch("crimson"), "solid_arch_2", -26.4, -64.4, 0, K)
    line = Part()                                                   # lines on the floor
    for x0, x1, color in ((-22.9, -18.8, "way_green"), (-27.1, -25.6, "crimson")):
        for x in (x0, x1):
            air.flat(line, x - .05, -79, x + .05, -62.6, K + .008, color)
    for z in np.arange(-78, -65, 1.6):
        air.flat(line, -20.3, z, -19.1, z + .1, K + .009, "yellow")
    centred(line.finish("marks_control"))
    for n, (x, z, turn) in enumerate(((-15.6, -65.6, 90), (-15.6, -69.4, 90), (-24.3, -68, -90))):
        stand(air.clinic(n), f"solid_table_control_{n}", x, z, turn, K)
        stand(air.chair("olive_dk"), f"chair_control_{n}", x + (1.0 if turn > 0 else 1.1), z + .3, turn + 180 + 20 * n, K)
    centred(stand(air.rope([(-24.3, -65.4), (-24.3, -66.8)], color="crimson"), "ropes_control_0", 0, 0))
    centred(stand(air.rope([(-24.3, -69.4), (-24.3, -72.2), (-24.3, -75.2), (-24.3, -78.4)], color="crimson"), "ropes_control_1", 0, 0))
    # The green lane has a ward behind curtains; the red one ends in a pen with chairs.
    for n, z in enumerate((-72.6, -75.4, -78.2)):
        stand(air.curtain(3.6, 2.1, ("sea_lt", "white", "sea_lt")[n]), f"solid_curtain_{n}", -14.2, z + 1.35, 0, K)
        if n < 2:
            stand(air.cot("olive", ("crimson", "way_blue")[n]), f"solid_cot_{n}", -12.2, z - .1, 90, K)
    stand(air.cabinet(1.0, 1.9, .45, "white"), "solid_cabinet_control", -11.0, -64.4, -90, K)
    fence = air.mesh_fence(3.0, 2.2, False)
    f0 = stand(fence, "solid_pen_0", -29.8, -77.6, 0, K)
    for n, (x, z, turn, k) in enumerate(((-29.8, -72.0, 0, 0),), 1):
        again(f0, f"solid_pen_{n}", x, z, turn, K)
    for n, (x, z, turn) in enumerate(((-29.2, -73.6, 90), (-29.2, -74.8, 84), (-29.2, -76.0, 96), (-27.4, -76.9, 180), (-28.2, -72.9, 10))):
        stand(air.chair("crimson" if n % 2 else "seat"), f"chair_pen_{n}", x, z, turn, K)
    part = Part()                                                   # what was left there: a blanket, a bear, drawings on the wall
    part.box((.9, .7, .06), P(-28.0, -75.3, K + .03), "flower_pink", .02)
    part.box((.14, .10, .16), P(-28.2, -75.2, K + .14), "oak_dk", .04)
    part.box((.12, .10, .11), P(-28.2, -75.2, K + .27), "oak_dk", .035)
    for s in (-1, 1):
        part.box((.045, .04, .045), P(-28.2 + s * .055, -75.2, K + .33), "oak_dk", .012)
    centred(part.finish("paper_blanket"))
    part = Part()
    rng = random.Random(4)
    for k in range(7):
        z, y = -73.2 - k * .52, K + 1.1 + .22 * (k % 3)
        q = [P(-29.86, z, y), P(-29.86, z - .30, y), P(-29.86, z - .30, y + .22), P(-29.86, z, y + .22)]
        part.face(q, "paper")
        c = P(-29.853, z - .15, y + .11)
        for j in range(4):
            u, v = rng.uniform(-.11, .11), rng.uniform(-.08, .08)
            part.box((.004, .05, .05), c + Vector((0, u, v)), rng.choice(("crimson", "way_blue", "way_green", "yellow", "flower_pink")))
    centred(part.finish("paper_drawings"))
    # The list: names crossed out are only strokes here.
    part = Part()
    air.board(part, 0, 0, 0, 2.6, 1.5, 0, "LISTA DE ABORDAJE| | | | ", "white", "ink", .16, .05, "column_dk")
    for r in range(8):
        for c in range(3):
            part.box((rng.uniform(.45, .72), .004, .035), (-.85 + c * .85, -.03, 1.02 - r * .115), "seat", 0)
            if rng.random() < .5:
                part.box((.76, .005, .018), (-.85 + c * .85, -.034, 1.025 - r * .115), "crimson")
    stand(part, "paper_list", -10.14, -67.6, -90, K + 1.0)
    # The banner over the way out, and lamps in frames.
    part = Part()
    air.board(part, 0, 0, 0, 5.4, .8, 0, "SIN SÍNTOMAS   ^", "way_green", "white", .42, .06)
    stand(part, "paper_banner_ok", -19.6, -71, 0, 2.9)
    part = Part()
    air.board(part, 0, 0, 0, 5.0, .8, 0, "CON SÍNTOMAS: ESPERE", "crimson", "white", .36, .06)
    stand(part, "paper_banner_no", -26.9, -71, 0, 2.9)
    for n, (x, z) in enumerate(((-13.4, -66.6), (-13.0, -70.2))):
        part = Part()
        for k in range(3):
            air.block(part, 0, 0, k * .42, .8, .55, .40, ("olive", "olive_lt", "olive_dk")[k], .02)
        stand(part, f"solid_crates_{n}", x, z, 12 * n, K)
    stand(air.luggage(140, 5, 2), "case_control_0", -28.4, -66.6, 0, K)
    stand(air.luggage(141, 4, 2), "case_control_1", -25.0, -78.0, 40, K)


TABLE = (32.4, -67)


def aside(u, v):
    """A spot of the table of the staff, which stands a little turned: along it, and across."""
    a = math.radians(10)
    return TABLE[0] + u * math.cos(a) - v * math.sin(a), TABLE[1] - u * math.sin(a) - v * math.cos(a)


def belts():
    """The luggage of the last day, still on its belts, and the rooms of the staff."""
    stand(air.carousel(13, 4.2, 5, 11), "solid_belt_round", 2, -71.6, 0, K)
    stand(air.belt(16, 1.1, .62, 6, 8), "solid_belt_long", 16.5, -64.4, 0, K)
    stand(air.belt(7, 1.1, .62, 7, 3), "solid_belt_short", 13.4, -76.4, 90, K)
    for n, (x, z, turn) in enumerate(((22.6, -77.6, 90), (22.2, -74.6, 96), (19.6, -68.4, 90), (-6.2, -78.2, 80))):
        stand(air.dolly(n, 8), f"solid_dolly_{n}", x, z, turn, K)
    stand(air.tug(), "solid_tug_in", 25.6, -69.6, 160, K)
    for n, (x, z, c, low) in enumerate(((9.2, -68.0, 5, 3), (10.0, -78.6, 6, 3), (-8.6, -64.2, 6, 3), (26.8, -78.8, 4, 2), (-8.4, -74.6, 3, 2), (4.4, -78.8, 5, 4))):
        stand(air.luggage(170 + n, c, low), f"case_belts_{n}", x, z, 40 * n, K)
    part = Part()
    for x in np.arange(-9, 26.8, 1.6):                                 # yellow and black along the floor
        air.flat(part, x, -66.2, x + .8, -66.05, K + .008, "yellow")
        air.flat(part, x + .8, -66.2, x + 1.6, -66.05, K + .008, "ink")
    centred(part.finish("marks_belts"))
    # The strips of the door to the control.
    part = Part()
    for k in range(7):
        air.block(part, -10, -72.2 - k * .19 + .42 - .55, K + .35, .012, .17, 1.9, "sea_lt", 0, 0)
    centred(part.finish("paper_strips"))
    # Staff: lockers, a kitchen, a table with what they put aside, and the rota with its names crossed out.
    for n in range(3):
        stand(air.cabinet(.9, 1.9, .5, ("way_blue", "column", "way_blue")[n]), f"solid_locker_{n}", 30 + n * .94, -62.2, 180, K)
    stand(air.table(1.8, .8, .74, "oak_lt"), "solid_table_staff", *TABLE, 10, K)
    for n, (x, z, turn) in enumerate(((31.6, -65.9, 170), (33.2, -68.2, -10), (34.1, -66.6, 80))):
        stand(air.chair("gas"), f"chair_staff_{n}", x, z, turn, K)
    stand(air.tomorrow(), "paper_tomorrow", *aside(-.55, 0), 10, K + .74)
    stand(air.lantern(), "paper_lantern", *aside(.02, .20), 0, K + .74)
    part = Part()
    part.box((2.0, .85, .42), (0, 0, .25), "violet", .06)
    part.box((2.0, .22, .50), (0, .34, .62), "violet", .06)
    for s in (-1, 1):
        part.box((.20, .85, .60), (s * .98, 0, .34), "violet_dk", .05)
    part.box((.80, .62, .10), (-.45, -.06, .51), "olive_lt", .03, turn=Matrix.Rotation(.12, 3, "Z"))      # somebody's blanket
    stand(part, "solid_sofa_staff", 32.6, -70.35, 0, K)
    stand(air.cork(), "paper_cork", 32.6, -70.86, 0, K + 1.15)
    stand(air.hooks(), "paper_hooks", 36.2, -70.86, 0, K)
    stand(air.shelves(2.2, 2.0, .4, 61, goods=("white", "way_blue", "oak_dk", "yellow"), full=.4), "solid_shelf_staff", 28.14, -69.55, 90, K)
    stand(air.kitchenette(), "solid_kitchen_staff", 28.14, -64.75, 90, K)
    stand(air.cabinet(.68, 1.55, .62, "white", 1), "solid_fridge_staff", 28.14, -62.78, 90, K)
    stand(air.water_stand(), "solid_water_staff", 37.3, -62.4, 180, K)
    stand(air.rota(), "paper_shifts", 34.9, -62.13, 180, K + .72)
    stand(air.pack_(71), "case_pack_staff", 36.9, -70.5, 20, K)
    # Radio: the desk under the window, the log of the flights, the map, and where whoever stayed slept.
    stand(air.radio_desk(), "solid_desk_radio", 33, -78.9, 0, K)
    stand(air.log_book(), "paper_log", 33.12, -78.68, 4, K + .765)
    stand(air.car_battery(), "solid_battery_radio", 33.3, -79.05, 0, K)
    stand(air.chair("ink"), "chair_radio", 33.1, -77.7, 172, K)
    stand(air.flight_log(), "paper_flight_log", 28.14, -77.2, 90, K + .85)
    stand(air.cabinet(1.0, 1.9, .45, "column"), "solid_cabinet_radio", 28.14, -74.6, 90, K)
    stand(air.table(1.6, .7, .74, "oak_lt"), "solid_table_radio", 36.6, -74, 90, K)
    stand(air.chart_table(), "solid_table_chart", 32.7, -75.0, 0, K)
    stand(air.made_bed(), "solid_bed_radio", 29.35, -71.75, 90, K)
    stand(air.radio_rack(), "solid_rack_radio", 37.86, -78.7, -90, K)
    part = Part()
    air.board(part, 0, 0, 0, 2.4, 1.3, 0, " | | ", "zocalo_blue", "white", .2, .04, "column_dk")       # the plan of the stands
    for k in range(6):
        part.box((.03, .004, .5), (-.95 + k * .38, -.026, .42), "white")
        part.box((.16, .004, .10), (-.95 + k * .38, -.028, .74), "yellow" if k == 3 else "sea_lt")
    part.box((2.1, .004, .03), (0, -.026, .92), "white")
    stand(part, "paper_stands", 34.2, -71.15, 180, K + 1.2)
    stand(air.cabinet(.9, 1.9, .5, "column_dk"), "solid_cabinet_passage", 41.6, -66, -90, K)
    stand(air.luggage(190, 3, 1), "case_passage", 41.4, -72.4, 0, K)


def waiting():
    """The waiting room: rows of black seats, the gate, and those who slept there."""
    row = stand(air.bench(5), "bench_0", -6, -92, 0, K)
    spots = [(-6, -94.4, 180), (2.4, -92, 0), (2.4, -94.4, 180), (-6, -98, 0), (-6, -100.4, 180), (2.4, -98, 0), (2.4, -100.4, 180), (-22, -93, 90), (-24.4, -93, -90), (-22, -99, 90), (-24.4, -99, -90), (14, -96, 90), (16.4, -96, -90), (14, -101.2, 90), (24, -93.4, 0), (24, -95.8, 180)]
    rng = random.Random(8)
    for n, (x, z, turn) in enumerate(spots, 1):
        again(row, f"bench_{n}", x + rng.uniform(-.1, .1), z, turn + rng.uniform(-2, 2), K)
    cap = stand(air.capsule(), "capsule_wait_0", 11, -89.4, 0, K)
    again(cap, "capsule_wait_1", -14, -89.4, 0, K)
    # The gates: a black header with its number; only 34 is open.
    part = Part()
    for number, x in ((32, -26), (33, 4), (34, GATE)):
        w = air.wall(part, x - 3.4, BACK_Z + .3, x + 3.4, BACK_Z + .3)
        w.slab(0, 6.8, 2.62, 3.5, "ink", .30, -.1, .02)
        w.words(f"PUERTA {number}", 2.2, 3.06, .42, "gold", .315, 1.35, slot=LIT if number == 34 else 0)
        w.words("GATE", 5.6, 3.06, .30, "white", .315, 1.3)
        for u in (0, 1.5, 5.1, 6.6):
            w.slab(u, u + .2, K, 2.62, "column", .2, -.1)
        for u0, u1 in ((.2, 1.5), (5.3, 6.6)):
            w.panel(u0, u1, K, 2.6, "glass", 0, kit.GLASS)
        if number != 34:
            for k in range(2):
                w.panel(1.7 + k * 1.7 + .04, 1.7 + (k + 1) * 1.7 - .04, K, 2.6, "roof_b", .02)
                w.slab(1.7 + k * 1.7 + .7, 1.7 + k * 1.7 + 1.0, 1.0, 1.08, "column_dk", .06, 0)
            w.slab(1.5, 5.3, 1.25, 1.65, "crimson", .05, 0, 0)
            w.words("CERRADA", 3.4, 1.45, .24, "white", .056, 1.3)
    centred(part.finish("gate_headers"))
    part = Part()                                                    # the desk of the gate, and a screen
    part.box((2.4, .8, 1.08), (0, 0, .54), "oak", .03)
    part.box((2.5, .9, .05), (0, 0, 1.10), "white", .01)
    part.box((2.3, .02, .5), (0, -.41, .62), "way_green", .01)
    part.box((.46, .05, .34), (.5, .1, 1.34), "ink", .01)
    stand(part, "solid_desk_gate", 29.0, -102.6, 0, K)
    s = air.screen(1.7, .95, "PUERTA 34|ÚLTIMO VUELO", "way_blue", "white", True)
    stand(s, "paper_screen_gate", 29.0, -103.2, 0, 3.2)
    centred(stand(air.rope([(31.4, -101.2), (31.4, -98.8), (31.4, -96.4), (31.4, -94)], fallen=(1,)), "ropes_gate_0", 0, 0))
    centred(stand(air.rope([(36.6, -103.6), (36.6, -101.2), (36.6, -98.8), (36.6, -96.4)]), "ropes_gate_1", 0, 0))
    for n, (x, z, c, low) in enumerate(((33.2, -100.6, 2, 0), (34.6, -97.8, 3, 1), (33.4, -95.2, 2, 1), (35.0, -93.6, 1, 0), (-3, -96.2, 4, 2), (-18, -96, 5, 3), (19.8, -99.4, 4, 2), (-29.8, -90.6, 6, 3), (43.6, -91.4, 5, 2), (8.6, -103.6, 3, 2), (-11.4, -103.4, 4, 3))):
        stand(air.luggage(210 + n, c, low), f"case_wait_{n}", x, z, 33 * n, K)
    stand(air.open_case(233), "case_open_wait", 9.2, -96.6, 30, K)
    stand(air.trolley(241, 3), "case_cart_wait_0", 26.6, -87.6, 70, K)
    stand(air.trolley(242, 1), "case_cart_wait_1", -8.4, -86.2, 200, K)
    part = Part()                                                    # beds made on the floor
    for x, z, a, b in ((-28.6, -97.4, "way_blue", "white"), (-28.4, -100.2, "crimson", "band"), (19.4, -103.6, "way_green", "white"), (21.6, -103.2, "flower_pink", "white")):
        part.box((.85, 1.9, .07), P(x, z, K + .035), a, .02)
        part.box((.46, .30, .11), P(x, z - .75, K + .11), b, .04)
    centred(part.finish("paper_beds"))
    part = Part()
    air.board(part, 0, 0, 0, 6.4, .9, 0, "<  20-31      36-40  >", "ink", "gold", .42, .16, "column_dk")
    air.board(part, 0, -.1, 0, 6.4, .9, 180, "PUERTA 34   ^", "ink", "gold", .42, .16)
    for u in (-2.6, 2.6):
        air.rod(part, (u, 0, .9), (u, 0, 7.9 - 3.5), .05, "steel")
    stand(part, "paper_sign_wait", 8, -85.4, 180, 3.5)
    for n, (x, z) in enumerate(((44.8, -81.2), (-32.8, -104.6), (17.2, -81.2))):
        stand(air.plant(1.8, 5 + n), f"plant_wait_{n}", x, z, 0, K)
    stand(air.bin_(), "bin_wait", 10, -81.0, 0, K)


def gate():
    """The fixed gallery, the stairs outside and the arms that reach for nobody."""
    centred(stand(air.node(GATE), "gate_open", 0, 0))
    centred(stand(air.gate_stairs(), "gate_stairs", *STAIRS))
    arm = stand(air.jet_bridge(17), "gate_arm_0", GATE, BACK_Z - 20, 180 + 26, 0)
    far = stand(air.node(-60), "gate_shut_0", 0, 0)
    for n, x in enumerate((-128, 110), 1):
        again(far, f"gate_shut_{n}", x + 60, 0)
    for n, (x, turn) in enumerate(((-60, 180 - 30), (-128, 180 + 20), (110, 180 - 24)), 1):
        again(arm, f"gate_arm_{n}", x, BACK_Z - 20, turn)
    # Leaves of the gate and of the room: pushed aside, or to be pushed.
    door(stand(air.leaf(1.68, 2.5), "door_gate_l", GATE - 1.7, BACK_Z + .05, 0, K), -1.45, "slide-x")
    door(stand(air.leaf(1.68, 2.5), "door_gate_r", GATE + .02, BACK_Z + .05, 0, K), 1.45, "slide-x")
    door(stand(air.inner_leaf(1.34, 2.15, "yellow", True), "door_stairs", STAIRS[0] + .02, BACK_Z - 20 + 6.27, 90, K), -92)
    for n, (x, z, c, low) in enumerate(((35.8, -108.4, 2, 1), (32.0, -114.6, 1, 0), (37.4, -119.4, 3, 1))):
        stand(air.luggage(260 + n, c, low), f"case_gate_{n}", x, z, 50 * n, K)


def doors():
    """The leaves of the ways in and of the rooms."""
    s = air.DOORS[5]
    x = air.front(s).x                                             # middle of door 5
    door(stand(air.leaf(1.55, 2.82), "door_sal_l", x - 1.56, GLASS_Z + .05, 0, K), -1.40, "slide-x")
    door(stand(air.leaf(1.55, 2.82), "door_sal_r", x + .01, GLASS_Z + .05, 0, K), 1.40, "slide-x")
    part = Part()                                                   # beside them, fixed panes
    w = air.wall(part, x - 3.25, GLASS_Z, x + 3.25, GLASS_Z)
    for a, b in ((.0, 1.69), (4.81, 6.5)):
        w.panel(a + .04, b - .04, K + .1, 2.96, "glass", 0, kit.GLASS)
        w.slab(a, b, K, K + .10, "column_dk", .04, -.04)
        w.slab(a if a else b - .06, a + .06 if a else b, K, 3.0, "column_dk", .05, -.05)
    centred(part.finish("front_door_panes"))
    for name, x, z, turn, by, color in (("passage_l", 38.05, -62, 0, 92, "way_blue"), ("passage_r", 40.35, -62, 180, -92, "way_blue"), ("staff", 38, -65.54, 90, 95, "white"), ("radio", 38, -75.45, 90, 95, "white"), ("belts", 28, -66.54, 90, 95, "yellow"), ("wait_l", 41.35, -80, 180, 92, "way_blue"), ("wait_r", 39.05, -80, 0, -92, "way_blue")):
        pair = name[-2:] in ("_l", "_r")
        door(stand(air.inner_leaf(1.14 if pair else 1.02, 2.08, color, pair), f"door_{name}", x, z, turn, K), by)


def over(x, z, turn, back):
    """The spot of the plan under a lamp on the roof of a vehicle, `back` metres from its middle."""
    q = at(x, z, turn) @ Vector((0, back, 0))
    return q.x, -q.y


SIRENS = {"sirena_roja_1": over(-2.4, -5.0, -82, -.62), "sirena_ambar_1": over(-27.6, -2.6, 8, -1.7)}


def lights():
    """What still shines: lamps of the works on batteries, a few cold tubes, and the emergency
    lights of the columns. The game has eight with power; tools/aeropuerto_ts.py says which.
    What is LIT shines with the first of them and costs nothing."""
    frame = stand(air.work_light(), "solid_lamp_stand_0", 11, -46.8, 40, K)
    shine = stand(air.work_light_lamps(), "lamp_work_0", 11, -46.8, 40, K)
    for n, (x, z, turn, y) in enumerate(((28.6, -98.4, -50, K), (24.4, -9.8, 60, K), (22.4, -31.6, 215, K)), 1):
        again(frame, f"solid_lamp_stand_{n}", x, z, turn, y)
        again(shine, f"lamp_work_{n}", x, z, turn, y)
    again(frame, "solid_lamp_stand_4", -23.4, -61.0, 10, K)
    stand(air.work_light_lamps(slot=LIT), "paper_work_lit", -23.4, -61.0, 10, K)
    for n, (x, z, turn, top) in enumerate(((-19.6, -68, 0, LOWER), (50.5, -44, 90, 3.9), (9, -70, 0, LOWER), (33, -76, 0, LOWER), (40, -71, 90, LOWER))):
        box, shining = air.tube_light(slot=LIT if n == 2 else 2)
        stand(box, f"paper_tube_{n}", x, z, turn, top - .5)
        centred(stand(shining, f"paper_tube_lit_{n}" if n == 2 else f"lamp_tube_{n}", x, z, turn, top - .5))
    first = None
    for n, (x, z, turn) in enumerate(EMERGENCY):
        if first is None:
            first = stand(air.battery_light(), "paper_battery_0", x, z, turn, 3.0)
        else:
            again(first, f"paper_battery_{n}", x, z, turn, 3.0)


# On the columns, looking into the hall: x, z, turn.
EMERGENCY = [(49.3 - 15.12 * k, z, turn) for k, z, turn in ((2, -25.04, 180), (3, -25.04, 180), (4, -25.04, 180), (1, -51.96, 0), (2, -51.96, 0), (3, -51.96, 0), (4, -51.96, 0))]
# Baked light around what is LIT, in watts: three islands on his way, the board, the queue and
# the control, and between door 5 and the queue enough to see the floor. x, z, height, watts.
POOLS = [(18.4, -20.6, 4.5, 260), (18.6, -27.6, 4.2, 420), (23.6, -36.6, 4.5, 420), (30.6, -44.2, 4.5, 420), (5, -32.4, 4.2, 560), (11, -46.4, 3.8, 560), (20.5, -48.6, 4.0, 280), (-20.6, -58.4, 3.8, 600),
         (3.9, -50.4, 3.0, 140), (-11.2, -50.4, 3.0, 140), (34.2, -50.4, 3.0, 180), (3.9, -26.4, 3.0, 120), (9, -70, 3.4, 170), (32.2, -67.2, 1.75, 60), (33.2, -78.3, 1.7, 60), (31.0, -74.0, 3.6, 90)]


# Rooms: x0, z0, x1, z1, floor, ceiling; how much light their ceiling gives, and what is
# added to the daylight that comes in, because the eye gets used to them.
ROOMS = [(*HALL, K, 11.0, .43), (46, -36, 55.4, -22, K, 3.8, .22), (46, -50, 55.4, -38, K, 3.8, .22), (46, -62, 55.4, -52, K, 3.8, .05), (*CONTROL, K, 4.1, .26), (*BELTS, K, 3.5, .20), (*STAFF, K, 4.1, .30), (*RADIO, K, 4.1, .30), (*PASSAGE, K, 4.1, .20),
         (*WAIT, K, 7.2, .42), (GATE - 3, -118, GATE + 3, -106, K, 2.9, .18), (GATE - 5, -126, GATE + 5, -118, K, 2.9, .18)]


def lamp(kind, x, z, y, watts, size=1.0, wide=None):
    data = bpy.data.lights.new("room", kind)
    data.energy = watts
    if kind == "AREA":
        data.shape, data.size, data.size_y = "RECTANGLE", *wide
    else:
        data.shadow_soft_size = size
    obj = bpy.data.objects.new("room", data)
    obj.location = P(x, z, y)
    bpy.context.collection.objects.link(obj)
    obj.visible_camera = False


def lit(for_pictures):
    """Light inside. Without it the hall is as dark as a cellar: its glass is all on one side."""
    shader = next(n for n in bpy.data.materials["zp_glass"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Alpha"].default_value = .45 if for_pictures else 0
    for x0, z0, x1, z1, low, high, share in ROOMS:
        if for_pictures:                                             # like by day, to see what there is
            nx, nz, y = max(1, round((x1 - x0) / 15)), max(1, round((z1 - z0) / 15)), low + (high - low) * .72
            for i in range(nx):
                for j in range(nz):
                    lamp("POINT", x0 + (x1 - x0) * (i + .5) / nx, z0 + (z1 - z0) * (j + .5) / nz, y, 24 * max(2.4, y) ** 2, .8)
        else:
            lamp("AREA", (x0 + x1) / 2, (z0 + z1) / 2, high - .06, math.pi * share * (x1 - x0) * (z1 - z0), wide=(x1 - x0 - .3, z1 - z0 - .3))
    if not for_pictures:
        for obj in [o for o in bpy.data.objects if o.name.startswith(("lamp_work", "lamp_tube"))]:
            corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
            c = sum(corners, Vector()) / 8
            lamp("POINT", c.x, -c.y, c.z - .12, 22, .12)
        for x, z, y, watts in POOLS:
            lamp("POINT", x, z, y, watts, .5)
    p = at(*NOSE, -90, APRON) @ Vector((0, 8.6, FLOOR + 1.7))
    lamp("POINT", p.x, -p.y, p.z, 90 if for_pictures else 18, .3)


overcast = zone.sky


def night(*rest):
    """Before the bake. What is read of the meshes is read by now: here LIT is a glow like others."""
    for mesh in bpy.data.meshes:
        slots = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("material_index", slots)
        if (slots == LIT).any():
            mesh.polygons.foreach_set("material_index", np.where(slots == LIT, 2, slots))
    overcast(*rest)
    lit(False)


zone.sky = night
raw = zone.baked


def lifted(obj, pack, *rest):
    """Rooms get more of what little light comes in."""
    light = raw(obj, pack, *rest)
    flat = zone.points_of(pack, obj.matrix_world)[pack["tri"].reshape(-1)]
    inside = np.zeros(len(flat), bool)
    for x0, z0, x1, z1, low, high, _ in ROOMS:
        inside |= (flat[:, 0] > x0 - .02) & (flat[:, 0] < x1 + .02) & (-flat[:, 1] > z0 - .02) & (-flat[:, 1] < z1 + .02) & (flat[:, 2] > low - .3) & (flat[:, 2] < high + 1.1)
    return np.where(inside, np.maximum(.20, 1 - (1 - np.clip(light, 0, 1)) ** 2.0), light)


zone.baked = lifted
fine, fine_tall, coarse = zone.split, zone.split_tall, set()


def afar():
    """Meshes that nobody comes near: they need no detail in their light."""
    if not coarse:
        coarse.add(None)
        near = {}
        for obj in bpy.data.objects:
            if obj.type == "MESH":
                corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
                x0, x1, y0, y1 = (f(c[k] for c in corners) for k in (0, 1) for f in (min, max))
                close = x1 > -42 and x0 < 122 and y1 > -26 and y0 < 178
                near[obj.data] = near.get(obj.data, False) or (close and not obj.name.startswith(("front_glass_west", "solid_rail_curve", "front_pier", "tower", "block_trees", "gate_shut")))
        coarse.update(mesh for mesh, close in near.items() if not close)
    return coarse


zone.split = lambda mesh, *sizes: fine(mesh, 4.0, 5.0, 2.0) if mesh in afar() else fine(mesh, *sizes)
zone.split_tall = lambda mesh, *sizes: fine(mesh, 4.0, 5.0, 2.0) if mesh in afar() else fine_tall(mesh, *sizes)


def bridge():
    """What stands on the bridge: posts, signs, cars left as they were, the army's line."""
    post = stand(air.lamp_twin(), "solid_pole_0", 44, 6.7, 90, K)
    for n, x in enumerate((20, -4, -26), 1):
        again(post, f"solid_pole_{n}", x, 6.7, 90, K)
    for n, s in enumerate((100, 124, 148, 172, 196), 4):
        p = air.front(s, 24.7)
        q = air.front(s, 25.7)
        again(post, f"solid_pole_{n}", p.x, -p.y, math.degrees(math.atan2((q - p).y, (q - p).x)), K)
    stand(air.gantry(), "solid_pole_gantry", 82, 6.9, 90, float(slope(np.array(82.0))) - .1)
    for n, (kind, x, z, turn) in enumerate((("30", 50.5, 5.0, 90), ("bay", 41, -9, 90), ("bay", 27.5, -9, 90), ("zebra", 20.4, -9, 90), ("30", 50.5, 8.6, 90))):
        stand(air.road_sign(kind), f"solid_pole_sign_{n}", x, z, turn, K)
    # Steel rails along the glass, open before the doors.
    part = Part()
    x5 = air.front(air.DOORS[5]).x
    for a, b in ((x5 + 4.6, 55.6), (-7.6, x5 - 4.6)):
        air.railing(part, [(a, -14.6), (b, -14.6)], K)
    centred(part.finish("solid_rail_steel"))
    # The bus that shuts the ramp, taxis at the kerb, cars with their doors open.
    # The army: trucks across both roads, blocks, a fence with wire, bags of sand.
    truck = stand(air.army_truck(), "solid_truck_0", -27.6, -2.6, 8, 0)
    again(truck, "solid_truck_1", -28.0, 13.4, 176, 0)
    j = [stand(air.jersey(k), f"solid_jersey_{k}", 0, 0) for k in (0, 1)]
    spots = [(SHUT, z, 90) for z in (-6.9, -4.8, -2.7, -.6, 1.5, 3.2)] + [(SHUT, z, 90) for z in (10.6, 12.7, 14.8, 16.9)] + [(SHUT, 5.4, 90), (SHUT, 7.5, 90)]
    spots += [(8.6, -5.6, 14), (6.4, -5.2, 6), (4.1, -5.1, -4)]
    spots += [(104.8, 4.9, 80), (105.2, -5.2, 96)]
    first = {}
    for n, (x, z, turn) in enumerate(spots):
        k = n % 2
        y = float(slope(np.array(float(x)))) if x > RAMP else (K if 4 < z < 9.5 else 0)
        if k not in first:
            first[k] = j[k]
            j[k].matrix_world = at(x, z, turn, y)
        else:
            again(j[k], f"solid_jersey_{k}_{n}", x, z, turn, y)
    jam()
    f0 = stand(air.mesh_fence(3.0), "solid_fence_bridge_0", SHUT - .6, -8.6, -90, 0)
    for n in range(1, 9):
        z = -8.6 + 3 * n
        again(f0, f"solid_fence_bridge_{n}", SHUT - .6, z, -90, K if 4 < z < 9.5 else 0)
    for n in range(3):                                              # and on the pavement, up to the glass
        again(f0, f"solid_fence_pave_{n}", SHUT - .6, -17.7 + 3 * n, -90, K)
    for n, (x, z, turn, long) in enumerate(((-21.4, -3.0, 90, 2.6), (-21.6, 2.4, 84, 2.2), (-20.4, -12, 80, 2.6))):
        stand(air.sandbags(long, 5, 10 + n), f"solid_bags_bridge_{n}", x, z, turn, K if z < -8 else 0)
    # The ambulance, its rear towards whoever comes; its lamps still turn.
    x, z, turn = -2.4, -5.0, -90 + 8
    stand(air.ambulance(), "solid_ambulance", x, z, turn, 0)
    stand(air.beacon(1.2), "solid_beacon_red", *SIRENS["sirena_roja_1"][:2], turn, 2.65)
    stand(air.beacon(.9, ("amber", "amber")), "solid_beacon_amber", *SIRENS["sirena_ambar_1"][:2], 8, 2.78)
    stand(air.cot("gas", "white"), "solid_stretcher", 2.6, -3.0, 70, 0)
    # The queue began outside.
    centred(stand(air.rope([(14.2, -11), (14.2, -13.4), (14.2, -16)], fallen=(0,)), "ropes_out_0", 0, 0))
    centred(stand(air.rope([(22.4, -11), (22.4, -13.4), (22.4, -16)]), "ropes_out_1", 0, 0))
    rng = random.Random(90)
    for n, (x, z, c, low) in enumerate(((20.6, -12.0, 2, 0), (20.8, -10.2, 3, 1), (24.6, -10.4, 2, 1), (28.4, -11.2, 4, 2), (33.0, -10.6, 2, 0), (38.2, -12.4, 5, 3), (12.0, -11.8, 3, 1), (46.0, -11, 2, 1), (3.6, -11.4, 3, 2), (42.6, 7.2, 3, 1), (24.2, 6.6, 4, 2), (78.6, 2.0, 2, 1), (88.4, -2.6, 3, 2), (62.6, -5.6, 3, 1), (52, -3.9, 1, 0), (43.2, -.2, 2, 1), (34.8, -3.8, 1, 1), (29.4, .1, 3, 2), (-14.6, -10.8, 6, 3))):
        y = float(slope(np.array(float(x)))) if x > 66 else (0 if -8 < z < 4 or x > 52 else K)
        stand(air.luggage(300 + n, c, low), f"case_out_{n}", x, z, 47 * n, y)
    for n, (x, z, load) in enumerate(((30.6, -9.8, 3), (52.6, -12.6, 0), (53.4, -13.4, 0), (54.2, -12.4, 1), (9.4, -9.9, 2), (39.2, -.1, 3), (73.4, -2.4, 2))):
        y = float(slope(np.array(float(x)))) if x > 66 else (K if z < -8 else 0)
        stand(air.trolley(330 + n, load), f"case_cart_out_{n}", x, z, rng.uniform(0, 360), y)
    stand(air.open_case(341), "case_open_out", 18.2, -3.6, 40, 0)
    part = Part()
    air.board(part, 0, 0, .9, 2.8, 1.5, 0, "UNA MALETA|POR FAMILIA", "white", "ink", .34, .06, "column_dk")
    for u in (-1.2, 1.2):
        air.rod(part, (u, 0, 0), (u, 0, .9), .06, "iron")
    stand(part, "solid_board_case", 24.8, -13.0, 40, K)
    part = Part()
    air.board(part, 0, 0, .9, 3.0, 1.5, 0, "ENTRADA ÚNICA|PUERTA 5   >", "way_green", "white", .34, .06, "column_dk")
    for u in (-1.3, 1.3):
        air.rod(part, (u, 0, 0), (u, 0, .9), .06, "iron")
    stand(part, "solid_board_door", 21.6, -4.6, 90, 0)
    c0 = stand(air.cone(), "cone_0", 63, -4.3, 0, 0)
    for n, (x, z) in enumerate(((54, -4.35), (45, -4.3), (36, -4.4), (24, -4.3), (10.8, -4.4), (12.4, -3.0), (13.2, -1.2), (58, .3), (49, .35), (40, .3), (30, .4), (22, .3)), 1):
        again(c0, f"cone_{n}", x, z, 20 * n, 0)


# The cars of the jam that one looks into: file, x, z, turn, what stands open. The lane beside the
# pavement and the one beside the island are full; between them the army kept one free.
JAM = [
    ("taxi", 57.6, -6.3, -91, {}), ("camioneta", 52.6, -6.4, -90, {"camioneta_door_left": -50}), ("taxi", 47.6, -6.2, -88, {}), ("sedan", 42.7, -6.4, -92, {"sedan_door_left": -58}), ("taxi", 37.6, -6.3, -90, {"taxi_door_right": 50}), ("compacto", 32.8, -6.2, -87, {}), ("taxi", 27.9, -6.4, -91, {"taxi_door_left": -56, "taxi_door_right": 44}), ("sedan", 23.0, -6.2, -96, {}),
    ("taxi", 61.4, 2.0, -89, {"taxi_door_left": -54}), ("sedan", 56.4, 1.9, -91, {}), ("taxi", 51.5, 2.1, -90, {}), ("compacto", 46.6, 2.0, -93, {"compacto_door_left": -60}), ("camioneta", 41.6, 1.9, -89, {}), ("taxi", 36.6, 2.1, -91, {}), ("sedan", 31.6, 2.0, -86, {"sedan_door_left": -52}), ("taxi", 26.8, 1.9, -92, {}), ("taxi", 11.4, 2.0, -88, {"taxi_door_right": 52}), ("sedan", 6.4, 2.1, -92, {}),
    ("compacto", 96.2, -4.6, -90, {"compacto_door_left": -58}), ("sedan", 91.0, -4.5, -88, {"sedan_boot": [66, "x"]}), ("taxi", 86.4, 4.0, -90, {}),
    ("taxi", 96.4, 3.9, -91, {"taxi_door_left": -50}), ("sedan", 91.3, 4.0, -88, {}), ("camioneta", 86.0, -4.6, -90, {"camioneta_door_left": -56}), ("taxi", 81.0, -4.5, -92, {}), ("compacto", 76.2, 4.1, -93, {}),
]
# And those one passes farther away: kind, x, z, turn, its boot up.
FAR_JAM = [("red", 81.3, 3.9, -91, 1), ("jeep", 76.0, -4.6, -89, 0), ("taxi", 71.0, -4.8, -91, 0), ("blue", 70.8, 4.6, -96, 0), ("dark", 65.9, 3.0, -100, 1), ("taxi", 1.4, 2.0, -90, 0), ("jeep", -3.8, 1.9, -91, 1), ("white", -9.2, 2.0, -88, 0)]
FAR_JAM += [(("taxi", "white", "taxi", "silver", "jeep", "taxi", "blue", "red", "taxi", "dark", "taxi", "white")[k % 12], 61 - k * 5.05 + .25 * math.sin(k * 2.1), 15.7 + .12 * math.sin(k * 1.7), -90 + 2.5 * math.sin(k * 1.3), k % 5 == 2) for k in range(16) if k not in (8, 9)]
FAR_JAM += [("taxi", 48.6, 11.5, -90, 0), ("silver", 43.4, 11.6, -88, 1), ("white", 26.4, 11.5, -91, 0), ("taxi", 7.8, 11.4, -90, 1), ("red", 2.6, 11.6, -92, 0), ("jeep", -11.4, 11.5, -89, 0)]


def jam():
    """Whoever could came here. Nobody went back."""
    first = {}
    for n, (kind, x, z, turn, boot) in enumerate(FAR_JAM):
        y = float(slope(np.array(float(x)))) if x > 66 else 0.0
        tilt = Matrix.Rotation(math.atan(FALL) if x > RAMP else 0, 4, "Y")
        if (kind, boot) not in first:
            first[kind, boot] = stand(air.queue_car(kind, n, bool(boot)), f"solid_jam_{n}", x, z, turn, y)
        else:
            again(first[kind, boot], f"solid_jam_{n}", x, z, turn, y)
        obj = bpy.data.objects[f"solid_jam_{n}"]
        obj.matrix_world = Matrix.Translation(P(x, z, y)) @ tilt @ Matrix.Rotation(math.radians(turn), 4, "Z")
    # And all along the curve and the other arm, beyond the army's line, as far as one can see.
    kinds, n = ("taxi", "white", "taxi", "silver", "jeep", "taxi", "blue", "taxi", "red", "white", "taxi", "dark"), 0
    for d, phase in ((12.2, 0), (20.0, 2.4), (29.9, 1.1), (34.0, 3.0)):
        for k in range(46):
            q = 92 + phase + k * 5.15 * (1 if d < 25 else .80) + .3 * math.sin(k * 2.3 + d)
            n += 1
            if q > air.LONG + 18 or n % 13 == 7:
                continue
            a, b = air.front(q, d + .12 * math.sin(k * 1.9)), air.front(q + 1, d)
            kind, boot = kinds[(n * 5) % 12], int(n % 6 == 0)
            if (kind, boot) not in first:
                boot = 1 - boot
            again(first[kind, boot], f"solid_jam_curve_{n}", a.x, -a.y, math.degrees(math.atan2((b - a).y, (b - a).x)) + 90 + 2.5 * math.sin(k * 1.3), 0)
    # The lane that the army keeps free: cones on its edges, a board.
    part = Part()
    air.board(part, 0, 0, .9, 2.4, 1.2, 0, "CARRIL LIBRE|SOLO EJÉRCITO", "crimson", "white", .22, .06, "column_dk")
    for u in (-1.0, 1.0):
        air.rod(part, (u, 0, 0), (u, 0, .9), .05, "iron")
    stand(part, "solid_board_lane", 66.6, -1.0, 90, 0)


def apron():
    """The apron: slabs, lines, the last aircraft with its stairs, and what serves it."""
    part, rng = Part(), random.Random(15)
    x0, z0, x1, z1 = -200, -240, 240, BACK_Z
    for x in range(x0, x1, 5):
        for z in range(z0, z1 + 1, 5):
            near = YARD[0] - 6 < x < YARD[2] + 4 and z > YARD[1] - 8
            if not near and (x % 20 or (z - z0) % 20):
                continue
            size, n = (5, 2) if near else (20, 1)
            top = min(z + size, z1 + 1)
            color = rng.choices(("concrete", "concrete_b", "stone_lt", "stone"), (6, 4, 2, 1))[0]
            for i in range(n):
                for j in range(n):
                    air.flat(part, x + size * i / n, z + (top - z) * j / n, x + size * (i + 1) / n, z + (top - z) * (j + 1) / n, APRON, color)
    part.finish("pavement_apron")
    part = Part()
    y = APRON + .012
    air.flat(part, x0, BACK_Z - 11.5, x1, BACK_Z - 1, APRON + .006, "asphalt")      # the service road
    for x in range(-196, 236, 6):
        air.flat(part, x, BACK_Z - 6.4, x + 2.6, BACK_Z - 6.25, y, "white")
    for z in (BACK_Z - 11.6, BACK_Z - 1.2):
        air.flat(part, x0, z, x1, z + .14, y, "white")
    for x in np.arange(-40, 55, 5.0):                                   # joints with their black seams
        air.flat(part, x - .02, -178, x + .02, BACK_Z - 11.8, APRON + .007, "cobble_d")
    for z in np.arange(-175, -118, 5.0):
        for k in range(10):
            air.flat(part, -40 + k * 10, z - .02, -30 + k * 10, z + .02, APRON + .007, "cobble_d")
    for cx in (-60, 34, 128, -128):                                     # the line that leads to a stand, its number
        air.flat(part, cx - 1.6 - .12, -200, cx - 1.6 + .12, -132, y, "yellow")
        for k in range(3):
            air.flat(part, cx - 3.0, -134 - k * 3, cx - .2, -133.8 - k * 3, y, "yellow")
    kit.text(part, "34", 2.4, kit.frame(P(29.6, -131.4, y + .002), (1, 0, 0), (0, 1, 0)), "yellow", weight=1.4)
    for a, b, c, d in ((-40, -172, 56, -171.7), (-34, -171.7, -33.7, -120), (50, -171.7, 50.3, -120)):   # red: not beyond here
        air.flat(part, a, b, c, d, y, "crimson")
    for k in range(9):                                                  # the hatching beside the stand
        part.face([P(40 + k * 1.1, -128, y), P(40.35 + k * 1.1, -128, y), P(42.35 + k * 1.1, -122, y), P(42 + k * 1.1, -122, y)], "white")
    for k in range(15):                                                 # stains and tyre marks
        x, z, r = rng.uniform(-30, 46), rng.uniform(-166, -122), rng.uniform(.4, 1.3)
        part.face([P(x + r * rng.uniform(.7, 1.1) * math.cos(math.tau * i / 9), z - r * rng.uniform(.6, 1.0) * math.sin(math.tau * i / 9), APRON + .009) for i in range(9)], rng.choice(("stone_dk", "concrete_dk")))
    centred(part.finish("marks_apron"))
    # Grass, the taxiway with blue lamps, the runway far away.
    part = Part()
    for x in range(-260, 300, 40):
        air.flat(part, x, -300, x + 40, -262, APRON - .05, ("hill_a", "hill_c", "hill_b")[(x // 40) % 3])
        air.flat(part, x, -262, x + 40, -240, APRON - .02, "cobble_d")
        air.flat(part, x, -360, x + 40, -300, APRON - .04, "asphalt")
        air.flat(part, x, -520, x + 40, -360, APRON - .06, ("hill_b", "hill_a")[(x // 40) % 2])
    part.finish("road_far")
    jet = stand(air.aircraft("estado"), "aircraft_last", *NOSE, -90, APRON)
    stand(air.cabin(), "cabin_last", *NOSE, -90, APRON)
    centred(stand(air.cabin_light(), "lamp_cabin", *NOSE, -90, APRON))
    s0 = stand(air.seats(3), "cabin_seat_0", *NOSE, -90, APRON)
    n = 0
    for row in range(8):
        for side in (1, -1):
            p = at(*NOSE, -90, APRON) @ Vector((side * 1.10, 7.0 + row * .80, FLOOR))
            if n == 0:
                s0.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(-90), 4, "Z")
            else:
                again(s0, f"cabin_seat_{n}", p.x, -p.y, -90, p.z)
            n += 1
    centred(stand(air.air_stairs(), "aircraft_stairs", DOOR[0], DOOR[1], 0, APRON))
    stand(air.aircraft("paramo", False, 2), "aircraft_far_0", -72, -140, 180 - 12, APRON)
    again(bpy.data.objects["aircraft_far_0"], "aircraft_far_1", 122, -142, 180 + 10, APRON)
    # What closes the yard: containers and carts to the west, tankers to the east, the army to the north.
    ring = [(-1.6, 0), (1.05, 0), (1.6, .55), (1.6, 1.62), (-1.6, 1.62)]
    cans, seen = [], set()
    for n, (body, top, stripe) in enumerate((("chrome", "roof", None), ("roof_b", "roof", "gold_dk"), ("chrome", "roof_b", "way_green"), ("steel", "roof", "zocalo_blue"))):
        box = Part()
        box.loft([[Vector((x, -.77, z + .2)) for x, z in ring], [Vector((x, .77, z + .2)) for x, z in ring]], body, colors=lambda i, j: ("column_dk", body, body, top, body)[j])
        for x in (-1.0, 0.0, .9):
            box.box((.05, .02, 1.5), (x, -.785, 1.0), "column_dk")
        if stripe:
            box.box((3.16, .02, .34), (0, -.79, 1.42), stripe)
        box.box((3.1, 1.6, .18), (0, 0, .10), "gold_dk", .02)
        cans.append(stand(box, f"solid_uld_{n}", 0, 0, 0, APRON))

    def can(x, z, turn, y):
        n = (0, 1, 0, 2, 0, 3, 1)[len(can.spots) * 3 % 7]
        can.spots.append(n)
        if n in seen:
            again(cans[n], f"solid_uld_{n}_{len(can.spots)}", x, z, turn, y)
        else:
            seen.add(n)
            cans[n].matrix_world = at(x, z, turn, y)
    can.spots = []
    k = 1
    for z in np.arange(-121.5, -170, -1.9):
        for x, up in ((-35 + .3 * math.sin(z), 0), (-35.2, 1.86)):
            if up == 0 or k % 5 in (0, 1, 3) and z < -127:
                can(x, float(z), 90 + 3 * math.sin(k * 2.0), APRON + up)
            k += 1
    for z in (-108, -111.4, -114.8, -118.2):
        can(-35, z, 90, APRON)
    stand(air.fuel_truck(), "solid_fuel_0", 47.4, -128, 4, APRON)
    fence = stand(air.mesh_fence(3.0), "solid_fence_apron_0", -38, -170.4, 0, APRON)
    for n in range(1, 30):
        again(fence, f"solid_fence_apron_{n}", -38 + 3 * n, -170.4, 0, APRON)
    for n in range(21):
        again(fence, f"solid_fence_east_{n}", 50.4, -170 + 3 * n + 3, 90, APRON)
    j = stand(air.jersey(1), "solid_jersey_a", -36, -169.2, 0, APRON)
    for n in range(1, 20):
        again(j, f"solid_jersey_a{n}", -36 + n * 4.4, -169.2, 4 * math.sin(n), APRON)
    truck = stand(air.army_truck(False), "solid_truck_2", 38, -163.6, 70, APRON)
    stand(air.army_truck(), "solid_truck_3", -27.4, -160.6, -60, APRON)
    d = [stand(air.dolly(20 + n, 9), f"solid_dolly_a{n}", x, z, turn, APRON) for n, (x, z, turn) in enumerate(((7.6, -139.6, 90), (11.2, -139.4, 86), (14.8, -138.8, 78)))]
    stand(air.tug(), "solid_tug_a", 4.2, -139.9, -88, APRON)
    lamps = ((-20.5, -134.5, 150), (30, -140.5, -140))
    for n, (x, z, turn) in enumerate(lamps):
        turn = math.degrees(math.atan2(DOOR[0] - x, DOOR[1] - z))
        m = stand(air.light_tower(), f"solid_light_{n}", x, z, turn, APRON) if n == 0 else again(m, f"solid_light_{n}", x, z, turn, APRON)
        l = stand(air.light_tower_lamps(), f"lamp_tower_{n}", x, z, turn, APRON) if n == 0 else again(l, f"lamp_tower_{n}", x, z, turn, APRON)
    # The last lane: cones and tape from the stairs of the gate to those of the aircraft.
    path = [(24.6, -121.6), (20, -124.4), (14.6, -127.4), (9.2, -130.2), (3.6, -132.8), (-2, -135.6), (-6.4, -138.6)]
    c = stand(air.cone(), "cone_a0", *path[0], 0, APRON)
    for n, (x, z) in enumerate([*path[1:], *[(x - 1.6, z + 3.0) for x, z in path]], 1):
        again(c, f"cone_a{n}", x, z, 30 * n, APRON)
    for n, (x, z, c_, low) in enumerate(((16.8, -124.6, 2, 0), (11.4, -127.6, 3, 1), (6.2, -130.6, 1, 0), (.6, -132.6, 2, 1), (-4.2, -135.4, 3, 1), (-7.6, -139.6, 2, 0), (-10.8, -140.6, 4, 2), (24.6, -118.2, 3, 2), (30, -133, 5, 3))):
        stand(air.luggage(400 + n, c_, low), f"case_apron_{n}", x, z, 61 * n, APRON)
    stand(air.open_case(431), "case_open_apron", 2.6, -129.4, 25, APRON)
    stand(air.table(1.8, .7, .76, "olive_lt"), "solid_table_apron", -12.8, -138.6, 80, APRON)
    part = Part()
    air.board(part, 0, 0, .9, 2.8, 1.3, 0, "ÚLTIMO VUELO|FILA ÚNICA", "yellow", "ink", .34, .06, "column_dk")
    for u in (-1.2, 1.2):
        air.rod(part, (u, 0, 0), (u, 0, .9), .06, "iron")
    stand(part, "solid_board_flight", -13.4, -141.6, 30, APRON)
    stand(air.sandbags(3.0, 5, 40), "solid_bags_a0", -14.6, -134.4, 30, APRON)
    stand(air.sandbags(2.6, 4, 41), "solid_bags_a1", 22.4, -134.8, 160, APRON)
    # Under the gallery and the room of the gate nobody passes: the army fenced it off.
    x0, z0 = STAIRS
    spots = [(GATE - 3, BACK_Z - .9), (GATE - 3, BACK_Z - 12), (GATE - 5, BACK_Z - 12), (GATE - 5, z0 + 1.46), (x0 - 1.46, z0 + 1.46), (x0 - 1.46, z0 + .04)]
    more = [(GATE - 5, z0 - 4.2), (GATE - 5, BACK_Z - 20), (GATE + 5, BACK_Z - 20), (GATE + 5, BACK_Z - 12), (GATE + 3, BACK_Z - 12), (GATE + 3, BACK_Z - .9)]
    panels, n = {}, 0
    for path in (spots, more):
        for (ax, az), (bx, bz) in zip(path, path[1:]):
            long, turn = math.dist((ax, az), (bx, bz)), math.degrees(math.atan2(az - bz, bx - ax))
            count = max(1, math.ceil(long / 3 - .02))
            wide = 3.0 if count > 1 else round(long, 2)
            for k in range(count):
                t = (long - wide) * k / max(1, count - 1) / long
                x, z = ax + (bx - ax) * t, az + (bz - az) * t
                if wide in panels:
                    again(panels[wide], f"solid_fence_gate_{n}", x, z, turn, APRON)
                else:
                    panels[wide] = stand(air.mesh_fence(wide, 2.2, False), f"solid_fence_gate_{n}", x, z, turn, APRON)
                n += 1
    # A bus of the apron, a cart of steps and heaps of cases near the wall.
    for n, (x, z, c_, low) in enumerate(((14, -109.6, 8, 5), (-8, -110.4, 9, 5), (44, -112.4, 7, 4))):
        stand(air.luggage(440 + n, c_, low), f"case_wall_{n}", x, z, 20, APRON)
    for n, (x, z, turn) in enumerate(((2.2, -110.2, 88), (-1.6, -110.4, 92), (-16, -110.8, 85), (-22.4, -112.6, 60))):
        again(d[n % 3], f"solid_dolly_b{n}", x, z, turn, APRON)


def far():
    """The hills to the east, the roofs of the city and the floor of the world."""
    rng, part = random.Random(2), Part()
    way, ridge = math.radians(36), []
    middle = Vector((0, 60, 0))
    for k in range(49):
        a = way + math.radians(-70 + 140 * k / 48)
        tall = 70 + 30 * math.sin(k * .5 + .6) + 15 * math.sin(k * 1.6 + 1) + rng.uniform(-6, 6)
        ridge.append((middle + Vector((1100 * math.cos(a), 1100 * math.sin(a), 0)), max(6, tall * math.sin(math.pi * (k + 1.0) / 50) ** .5)))
    for (p, h), (q, g) in zip(ridge, ridge[1:]):
        part.face([(q.x, q.y, -20), (p.x, p.y, -20), (p.x, p.y, h), (q.x, q.y, g)], "hill_b")
    part.finish("far_hills")
    part = Part()
    # Multi-colour Bogotá skyline surrounding the airport (keeping runways 55..150 deg clear).
    wall_cols = ("tile_d", "tile_b", "stone_lt", "stone", "wall_white_dk", "slab_c", "steel_dk")
    cap_cols = ("stone_dk", "tile_d")
    placed = []
    def fits_a(cx, cy, w, d, gap=8.0):
        rad = 0.5 * math.hypot(w, d)
        return all(math.hypot(cx - ox, cy - oy) >= rad + or_ + gap for ox, oy, or_ in placed)
    for k in range(110):
        w, d = rng.uniform(16, 30), rng.uniform(12, 22)
        tall = rng.choice((10, 14, 18, 24, 30, 38))
        for attempt in range(8):
            a, r = math.tau * k / 110 + rng.uniform(-.035, .035) + attempt * 0.025, rng.uniform(220, 410)
            deg = math.degrees(a) % 360
            if 50 < deg < 155:
                break
            cx, cy = middle.x + r * math.cos(a), middle.y + r * math.sin(a)
            if fits_a(cx, cy, w, d, 8.0):
                placed.append((cx, cy, 0.5 * math.hypot(w, d)))
                turn = Matrix.Rotation(a + rng.choice((0, math.pi / 2)), 3, "Z")
                part.box((w, d, tall), (cx, cy, UNDER + tall / 2 - 1), rng.choice(wall_cols), turn=turn)
                if tall >= 22:
                    part.box((w * 0.56, d * 0.56, 2.4), (cx, cy, UNDER + tall + 1.2 - 1), rng.choice(cap_cols), turn=turn)
                break
    for k in range(110):
        wide, tall = rng.uniform(18, 42), rng.choice((9, 12, 16, 20, 28, 38, 52))
        deep = wide * .65
        for attempt in range(8):
            a, r = math.tau * k / 110 + rng.uniform(-.035, .035) + attempt * 0.025, rng.uniform(420, 640)
            deg = math.degrees(a) % 360
            if 55 < deg < 150:                               # the runways: nothing stands there
                r += 330
            cx, cy = middle.x + r * math.cos(a), middle.y + r * math.sin(a)
            if fits_a(cx, cy, wide, deep, 10.0):
                placed.append((cx, cy, 0.5 * math.hypot(wide, deep)))
                turn = Matrix.Rotation(a, 3, "Z")
                part.box((wide, deep, tall), (cx, cy, UNDER + tall / 2 - 1), rng.choice(wall_cols), turn=turn)
                if tall >= 28:
                    part.box((wide * 0.56, deep * 0.56, 2.6), (cx, cy, UNDER + tall + 1.3 - 1), rng.choice(cap_cols), turn=turn)
                break
    part.finish("far_roofs")
    part = Part()
    r = 700
    part.face([Vector((x * r, y * r, UNDER - .15)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "asphalt")
    part.finish("earth")


def weights():
    """Triangles of the meshes that are stored, by the first words of their names."""
    seen, sums = set(), {}
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.data.name not in seen:
            seen.add(obj.data.name)
            key = "_".join(w for w in obj.name.split(".")[0].split("_") if not w.isdigit())
            sums[key] = sums.get(key, 0) + sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print("LARGEST", sorted(((v, k) for k, v in sums.items()), reverse=True)[:44], flush=True)


def make():
    ramp()
    lines()
    car_park()
    terminal()
    inner_shell()
    hall()
    shops()
    control()
    belts()
    waiting()
    gate()
    doors()
    bridge()
    lights()
    apron()
    y = lambda x: float(slope(np.array(float(x))))
    here.deliver([
        ("bus_azul", 112.6, -.4, 8, {}), *JAM,
    ], floor=lambda x, z: y(x) if x > 66 else 0.0)
    weights()


# -- where one can go, and the names of the places -----------------------------------------------
def yard(xs, zs):
    """Heights of the apron: the lower half of the stairs of the gate, those of the aircraft, its cabin."""
    height = flights(xs, zs, APRON)
    u, v = xs - DOOR[0], zs - DOOR[1]
    foot = air.AIR_TOP + (air.AIR_STEPS - 1) * air.AIR_GO
    rise = FLOOR / air.AIR_STEPS
    steps = SILL - (v - air.AIR_TOP) / air.AIR_GO * rise
    height = np.where((np.abs(u) < .80) & (v > -.35) & (v < foot + .05), np.clip(steps, APRON, SILL), height)
    y, x = xs - NOSE[0], zs - NOSE[1]                                # in the frame of the aircraft
    return np.where((np.abs(x) < 1.83) & (y > air.CABIN[0]) & (y < air.CABIN[1]), SILL, height)


def on_stairs(xs, zs):
    x0, z0 = STAIRS
    gate_ = (xs > x0 - 2.95) & (xs < x0 + .1) & (zs < z0 + .1) & (zs > z0 - 5.7)
    return gate_ | ((np.abs(xs - DOOR[0]) < .84) & (zs > DOOR[1] - .4) & (zs < DOOR[1] + 6.6))


def hull(xs, zs):
    """Below the aircraft, around the cabin: nobody goes there."""
    y, x = xs - NOSE[0], np.abs(zs - NOSE[1])
    inside = (y > .5) & (y < 34) & (x < 1.95)
    cabin = (y > air.CABIN[0] + .05) & (y < air.CABIN[1] - .1) & (x < 1.80)
    way = (np.abs(xs - DOOR[0]) < .42) & (zs > NOSE[1]) & (zs < DOOR[1] + .5)
    return inside & ~cabin & ~way


def everywhere(xs, zs):
    """The bridge, the terminal, the room of the gate and its landing; and beyond them the apron."""
    x0, z0 = STAIRS
    out, room = zs < BACK_Z, np.where(zs > BACK_Z - 12, np.abs(xs - GATE) < 3, (np.abs(xs - GATE) < 5) & (zs > BACK_Z - 20))
    landing = (xs > x0 - 1.41) & (xs < x0 + .1) & (zs > z0) & (zs < z0 + 1.6)      # a hand beyond its rail: a door asks for the floor at its hinge
    return np.where(out & ~room & ~landing, yard(xs, zs), np.where(out, K, GROUND.height(xs, zs)))


# One grid for all of it, because the infected of a zone only know its first one: so they can
# follow him down the stairs of the gate and up into the aircraft. A height is one byte: with
# these units, 5.46 m of them, and the kerb and the apron are whole numbers.
zone.UNIT = .15 / 7
FLOORS = [
    Floor(start=(100, -1), area=(-41, -174, 117, 24), own=(-38, -172, 117, 24), base=APRON - 5 * zone.UNIT, height=everywhere, loose=on_stairs, shut=hull,
          walls=[(-99, BACK_Z, -33.9, 99), (114.1, -999, 999, 999), (-999, 20.1, 999, 999), (52, -999, 999, BACK_Z), (-999, -999, 999, -171.9), (-99, BACK_Z - .9, GATE - 3.1, BACK_Z + .05), (GATE + 3.1, BACK_Z - .9, 99, BACK_Z + .05)],
          places={"ramp": (80, -1), "road": (34, -2), "far road": (28, 13.4), "ambulance": (2.2, -6.6), "door 5": (18.2, -16), "hall": (18, -30), "west hall": (-26, -40), "counters": (10, -58.8), "chemist": (47.4, -44), "chemist inside": (53.6, -47.6), "café": (48.6, -30), "café inside": (53.8, -34.5), "control": (-19, -70), "red lane": (-26.4, -70), "pen": (-28, -76.0),
                  "ward": (-14.6, -74), "belts": (8, -67.2), "belts west": (-7, -67), "staff": (35.8, -65), "radio": (33, -76.4), "passage": (40, -70), "slept": (-28, -40), "lane": (50, -2), "waiting": (-15, -84), "waiting west": (-30, -95), "waiting east": (42, -99), "gate": (34, -104), "gallery": (34, -112), "gate room": (34, -122), "landing": (28.3, -120.4),
                  "stairs": (26.8, -120), "door of the aircraft": (DOOR[0], DOOR[1] + .6), "cabin": (NOSE[0] + 9, NOSE[1]), "north": (10, -166), "east": (44, -140), "west": (-30, -140), "wing": (4, -136), "wall": (10, -114)}),
]
to = lambda a, b: math.atan2(b[0] - a[0], b[1] - a[1])               # a mark's yaw: 0 looks towards +z


def mark(x, z, y, yaw):
    return (x, y, z, math.radians(yaw))


MARKS = {
    "start": mark(101, -1.0, float(slope(np.array(101.0))), -90),
    "to_26": mark(103.6, 1.6, float(slope(np.array(103.6))), 90),
    "control_sintomas": mark(-19.2, -66.4, K, 180),
    "avion": mark(NOSE[0] + 8.6, NOSE[1], SILL, 90),
    "escalera_avion": mark(DOOR[0], DOOR[1] + 7.6, APRON, 180),
    "radio": mark(33, -77.9, K, 180),
    "medicina_1": mark(53.4, -45.8, K, 90),
    "medicina_2": mark(-14.9, -65.6, K, 180),
    "medicina_3": mark(1.6, -5.4, 0, -90),
    "escondite": mark(26.4, -72.6, K, -90),
    "puerta_34": mark(34, -103, K, 180),
    "cola": mark(6, -47.4, K, 180),
    # Where a crowd could come in, each looking into the room: the shutters of the hall, the boarded
    # stairs from arrivals, door 5, the shutters of the waiting room and its duty-free.
    "oleada_1": mark(-30.6, -29, K, 90), "oleada_2": mark(-17.6, -25, K, 90), "oleada_3": mark(18.2, -19.4, K, 180), "oleada_4": mark(-32.4, -93, K, 90), "oleada_5": mark(20.6, -81.4, K, 180),
    **{name: mark(x, z, 0, 0) for name, (x, z) in SIRENS.items()},
    **{name: mark(x, z, y, 0) for name, (x, z, y, *_) in aeropuerto_ts.REMARKS.items()},
    **{f"ronda_{n}": mark(x, z, y, 0) for n, (x, z, y) in enumerate((
        (30, -30, K), (-20, -34, K), (12, -43, K), (-5, -27, K), (38, 13.6, 0), (-15, -2, 0), (-19.5, -76, K), (8, -67.2, K), (-20, -86, K), (9, -91, K), (40, -89, K),
        (2, -124, APRON), (30, -146, APRON), (-26, -146, APRON), (20, -163, APRON)), 1)},
}
VIEWS = {                        # eye (x, z, y), what it looks at, lens
    "atasco": ((60, -2, 1.75), (20, -4, 1.4), 20), "atasco2": ((24, 6.6, 1.9), (60, 4, .8), 20), "durmieron": ((-22, -38, 1.75), (-32, -42, .4), 20), "monton": ((-13, -52.4, 1.75), (-8, -60, .7), 22), "familias": ((4, -26, 1.75), (9, -19, .3), 22), "ventana": ((-9, -99, 1.75), (-4, -150, -1.0), 24),
    "arriba": ((40, 150, 170), (10, -60, 0), 28), "arriba-n": ((60, -300, 150), (10, -90, 0), 30), "plano": ((10, -64, 330), (10, -64.1, 0), 40),
    # From the spots of the photos: a field of 90 degrees from top to bottom.
    "1": ((108.8, -1.5, .9), (56, -8, 5.4), 11.04), "2": ((92, -1.5, 1.5), (38, -9.5, 9.1), 11.04), "3": ((40, -.6, 2.5), (-14, -6.3, 10), 11.04), "4": ((22, 5.6, 2.5), (18.2, -48, 10), 11.04), "6": ((-6, 7, 2.5), (-44, -31, 13.5), 11.04),
    "11": ((-48, 82, 2.3), (-98, 61, 11.6), 11.04), "5": ((-50, 91, 2.3), (-55.8, 35.6, 7.2), 11.04), "12": ((110, 2, .85), (57, -2, 5.2), 11.04),
    "9": ((-14, -41, 2.2), (38, -44, 6.6), 11.04), "13": ((10, -42, 2.2), (6, -90, 5.4), 11.04), "14": ((-2, -28, 2.2), (46, -22, 6.4), 11.04), "10": ((-2, -88.2, 2.2), (-48, -108.6, 6.6), 11.04), "15": ((6, -92.6, 2.2), (26.4, -138.4, 6.6), 11.04), "7": ((41, -31, 2.0), (-7, -17, 6.4), 11.04),
    "8": ((-20, -190, 0), (-330, -22, 40), 60),
    # And what he sees.
    "llegada": ((103, -1, .6), (40, -4, 5), 22), "puerta": ((30, 0, 1.7), (17, -18, 4), 22), "letrero": ((10, 14, 1.75), (-84, 77, 7), 50), "ambulancia": ((9, -1, 1.7), (-4, -5, 1.6), 24), "cola": ((33, -46.6, 1.9), (0, -51, 1.6), 24), "control": ((-17, -54, 1.8), (-21, -72, 1.7), 22),
    "control2": ((-19, -67, 1.8), (-27, -77, 1.3), 20), "bandas": ((24, -66.6, 1.8), (0, -72, 1.2), 22), "radio": ((36.7, -72.7, 1.85), (31.2, -79.4, 1.0), 20), "registro": ((32.4, -76.2, 1.75), (28, -77.2, 1.7), 24), "cama": ((32.7, -73.3, 1.75), (29, -71.8, .2), 24), "personal": ((36.8, -63.2, 1.85), (30.4, -69.2, .9), 20), "turnos": ((33.8, -65.6, 1.75), (34.9, -62, 1.6), 24), "comida": ((32.0, -65.6, 1.75), (32.2, -67.2, .8), 24), "hojas": ((41.4, -71.6, 1.7), (38, -66, 1.2), 20), "hojas2": ((31.6, -65.4, 1.7), (28, -67.6, 1.1), 20), "sala": ((-18, -84, 1.9), (20, -100, 2.4), 22), "puerta34": ((27, -96, 1.9), (35, -108, 2.2), 24), "drogueria": ((44.6, -43, 1.8), (54, -45, 1.4), 20), "cafe": ((43, -33.6, 1.8), (54, -29, 1.6), 20),
    "bajada": ((27.0, -118, -2.9), (-8, -146, -1), 22), "avion": ((12, -124, -3.0), (-8, -148, -.6), 24), "plataforma": ((40, -120, -3.0), (-40, -150, 2.5), 22), "escalera": ((-9, -136, -3.0), (-9, -148, -.9), 24), "cabina": ((-8.4, -150, .3), (2, -150, -.2), 16), "torre": ((-2, -160, -3.0), (-330, -22, 34), 35),
}

if __name__ == "__main__":
    if kit.args()[:1] == ["look"]:                                    # in the shape of the photos
        shoot = kit.shoot
        bright = []

        def picture(path, eye, target, lens=50, size=None, samples=12):
            if not bright:
                bright.append(lit(True))
            shoot(path, eye, target, lens, (1024, 629), samples)
        kit.shoot = picture
    aeropuerto_ts.write()
    here.run(make, FLOORS, MARKS, VIEWS, horizon=far, plain=("front", "back", "gate", "aircraft", "inner", "far", "ropes", "road", "tower"))
