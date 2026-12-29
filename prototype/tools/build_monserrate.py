"""Bake the top of Monserrate for the browser: the station with its cabin, the way with
stairs, the sanctuary with its bell, the lane of stalls and the terrace over the city.

The pieces and the plan come from art/src/monserrate_arriba.py. Here one only finds where
everything stands, in metres of the plan: x to the east, z to the south. Day 23 is the only
day. The zone lies at (-1000, -1000) in the space that all levels share.

Run: Blender --background --factory-startup --python tools/build_monserrate.py -- [look folder [view ...] | back folder [view ...] | nobake] [debug path]
`look` makes quick pictures, `back` the same with the faces seen from behind left out, as in
the game, and `nobake` writes the level without light.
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

baker.CELL = CELL = 1 / 8

from bake import Walk, arrays, baked, encode, in_bytes, neutral_materials, points_of, rows_of, scene, sky, split, write

import calle
import cementerio as cem
import kit
import monserrate_arriba as pieces
import plaza
from ayuelos import rail
from build_street import new_piece, pose
from monserrate_arriba import BAY, CABIN, CHURCH, DOCK, FAR, FLOOR, L1, L2, L3, LIGHTS, PHOTO, STATION, TOWER
from zone import bake_together

NAME, OFFSET = "monserrate", (-1000, -1000)
MOVES = {}                       # name -> (way, how far): degrees or metres


def at(x, z, turn=0, y=0.0):
    return pose(x, -z, turn, y)


def stand(part, name, x, z, turn=0, y=0.0):
    return new_piece(part, name, x, -z, turn, y)


def again(obj, name, x, z, turn=0, y=0.0):
    new = bpy.data.objects.new(name, obj.data)
    scene().collection.objects.link(new)
    new.matrix_world = at(x, z, turn, y)
    return new


def hang(part, name, frame, x, y, z=0.0, turn=0, way="turn-y", by=0.0):
    """Something that moves, in the axes of what it belongs to."""
    obj = part.finish(name)
    obj.matrix_world = frame @ pose(x, y, turn, z)
    MOVES[name] = (way, by)
    return obj


STATION_AT = at(*STATION[:2])
CHURCH_AT = at(*CHURCH, -90, L3)
TOWER_AT = CHURCH_AT @ pose(*TOWER)
PHOTO_AT = at(*PHOTO, -90, L3)


def spot(frame, x, y):
    """A spot in a piece's own axes, on the plan."""
    p = frame @ Vector((x, y, 0))
    return p.x, -p.y


def toward(x, z, tx, tz):
    """The yaw of whoever stands at x, z and looks at the other spot."""
    return math.atan2(-(tx - x), -(tz - z))


# == what stands where =============================================================================
def ground():
    for key, (x0, z0, x1, z1, y) in pieces.REGIONS.items():
        if key == "photo":
            continue
        holes = [BAY] if key == "station" else []
        nx, nz = max(1, round((x1 - x0) / 15)), max(1, round((z1 - z0) / 16))
        look = dict(station=dict(long=.8, deep=.8, colors=("zocalo_grey", "stone_dk", "zocalo_grey"), border=None), lane=dict(long=.9, deep=.5, colors=("brick", "brick_dk", "brick", "brick_lt"))).get(key, {})
        if key.startswith("way"):
            look = dict(long=.9, deep=.55, colors=("slab_a", "slab_b", "slab_a", "stone"))
        for i in range(nx):
            for j in range(nz):
                rect = (x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz, x0 + (x1 - x0) * (i + 1) / nx, z0 + (z1 - z0) * (j + 1) / nz)
                pieces.paving(f"pavement_{key}_{i}_{j}", *rect, y, 3 + i * 7 + j, holes=holes, **look)
    for key in pieces.FLIGHTS:
        pieces.stairs(key).finish(key)
    parts, floor = pieces.terrain()
    for key, part in parts.items():
        part.finish("_".join(map(str, key)))
    return floor


def edge(a, b, y, name, closed=True):
    """A balustrade between two spots of the plan."""
    long = math.dist(a, b)
    n = max(1, round(long / pieces.BALUSTER))
    size = round(long / n, 3)
    key = f"solid_balustrade_{size}"
    turn = math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))
    for k in range(n):
        x, z = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
        first = SHAPES.get(key)
        if first:
            again(first, f"solid_balustrade_{name}_{k}", x, z, turn, y)
        else:
            SHAPES[key] = stand(pieces.balustrade(size), f"solid_balustrade_{name}_{k}", x, z, turn, y)
    if closed:
        stand(pieces.pillar(), f"solid_balustrade_{name}_end", *b, turn, y)


SHAPES = {}
WALLS = [                                            # low walls: from, to, height of the floor at both ends
    ((-32, -27), (-20, -27), 0, 0), ((-20, -27), (-20, -21), 0, 0), ((-20, -15), (-20, -9), 0, 0), ((-26, -9), (-20, -9), 0, 0), ((-26, -9), (-26, -6.6), 0, L1), ((-31, -9), (-31, -6.6), 0, L1), ((-32, -12), (-32, -9), 0, 0), ((-32, -9), (-31, -9), 0, 0),
    *(w for z in (-21, -15) for w in (((-20, z), (-17.6, z), 0, L1), ((-17.6, z), (-9.4, z), L1, L1), ((-9.4, z), (-7, z), L1, L2), ((-7, z), (1, z), L2, L2), ((1, z), (3.4, z), L2, L3))),
    ((3.4, -23), (3.4, -21), L3, L3), ((-26, -6.6), (-1.4, -6.6), L1, L1), ((-1.4, -6.6), (-1.4, -4), L1, L1), ((-1.4, 6), (-1.4, 24), L1, L1), ((-1.4, -4), (3.4, -4), L1, L3), ((-1.4, 6), (3.4, 6), L1, L3),
    ((16, -11), (16, -6), L3, L3), ((16, 13.4), (16, 22), L3, L3),
]


def edges():
    for n, (a, b, ya, yb) in enumerate(WALLS):
        pieces.low_wall(a, b, ya, yb, seed=n).finish(f"solid_wall_{n}")
    edge((-31, -6.6), (-31, 24), L1, "west", False)
    edge((-31, 24), (-1.4, 24), L1, "south")
    edge((3.4, -15), (3.4, -4), L3, "atrium")
    edge((3.4, 6), (3.4, 22), L3, "atrium_b", False)
    edge((3.4, 22), (16, 22), L3, "atrium_c")
    edge((3.4, -23), (16, -23), L3, "atrium_d")
    for n, (a, b, y) in enumerate((((-31.2, -6.6), (-31.2, 24.2), L1), ((-31.2, 24.2), (-1.2, 24.2), L1), ((3.2, -15), (3.2, -4), L3), ((3.2, 6), (3.2, 22.2), L3), ((3.2, 22.2), (16, 22.2), L3), ((16, -23.2), (3.2, -23.2), L3))):
        pieces.retaining(a, b, y, seed=n).finish(f"wall_terrace_{n}")


def buildings():
    new_piece(pieces.station(), "station", 0, 0).matrix_world = STATION_AT
    pieces.foundation().finish("station_foot")
    pieces.machine().finish("station_wheel")
    new_piece(pieces.station_things(), "solid_station_things", 0, 0).matrix_world = STATION_AT
    pieces.cables().finish("far_hills_cable")
    hang(cem.door_leaf(1.18, 2.42, "zocalo_red", "bus_red_dk", glass=True), "door_estacion", STATION_AT, STATION[2] / 2 - .15, -4.59, turn=90, by=95)
    dock = at(*DOCK)
    hang(pieces.cabin(), "prop_cabina", dock, 0, 0, way="slide-x", by=0)
    for side, name in ((-1, "l"), (1, "r")):
        hang(pieces.cabin_leaf(side), f"door_cabina_{name}", dock, side * .28, -CABIN[1] / 2 - .075, way="slide-x", by=side * .55)
    stand(pieces.desk(), "solid_desk", *spot(STATION_AT, 5.4, 5.2))
    for k in range(3):
        obj = SHAPES.get("turnstile")
        place = (*spot(STATION_AT, 1.4, -5.35 + 1.45 * k), 90)
        SHAPES["turnstile"] = again(obj, f"solid_turnstile_{k}", *place) if obj else stand(pieces.turnstile(), f"solid_turnstile_{k}", *place)
    part = kit.Part()
    rail(part, [(1.4, -2.25, 0), (1.4, 7.6, 0)], 1.0, "steel_dk", 1.4, 3)
    rail(part, [(1.4, -7.6, 0), (1.4, -5.55, 0)], 1.0, "steel_dk", 1.0, 3)
    part.finish("solid_rail_station").matrix_world = STATION_AT
    # The sanctuary.
    for name, part in (("church", pieces.church()), ("church_steps", pieces.church_steps()), ("panes", pieces.panes()), ("solid_church_left", pieces.left_in_church())):
        part.finish(name).matrix_world = CHURCH_AT
    pieces.altar().finish("solid_altar").matrix_world = CHURCH_AT @ pose(0, 0, 0, FLOOR)
    half, front = 1.35, -pieces.NAVE_D / 2 + .27
    hang(pieces.church_leaf(1), "door_santuario_l", CHURCH_AT, -half + .01, front, FLOOR + .015, by=96)
    hang(pieces.church_leaf(-1), "door_santuario_r", CHURCH_AT, half - .01, front, FLOOR + .015, by=-96)
    rng = random.Random(6)
    for row in range(9):
        for s in (-1, 1):
            if (row, s) in ((2, 1), (6, -1)):        # two went into the fire
                continue
            turn = rng.uniform(-3, 3) if (row, s) != (4, 1) else 24
            place = CHURCH_AT @ pose(s * 2.55, -6.9 + 1.55 * row, 180 + turn, FLOOR)
            obj = SHAPES.get("pew")
            if obj:
                new = again(obj, f"solid_pew_{row}_{s}", 0, 0)
            else:
                new = SHAPES["pew"] = cem.pew().finish(f"solid_pew_{row}_{s}")
            new.matrix_world = place
    pieces.tower().finish("tower").matrix_world = TOWER_AT
    pieces.rope().finish("tower_rope").matrix_world = TOWER_AT
    hang(pieces.bell(), "prop_campana", TOWER_AT, 0, 0, pieces.BELL, way="slide-x", by=0)


def lane():
    n = 0
    for k in range(7):                               # north side, looking south
        stand(pieces.stall(n), f"solid_stall_{n}", 18.4 + 4.02 * k, -19 - pieces.STALL_D / 2 - .02, 0, L3)
        n += 1
    for k in range(7):
        stand(pieces.stall(n), f"solid_stall_{n}", 18.4 + 4.02 * k, -14.6 + pieces.STALL_D / 2 + .02, 180, L3)
        n += 1
    pieces.photo_stall().finish("solid_photo").matrix_world = PHOTO_AT
    pieces.prints().finish("solid_photo_prints").matrix_world = PHOTO_AT
    pieces.photo_floor().finish("floor_photo").matrix_world = PHOTO_AT
    pieces.photo_stand().finish("solid_photo_stand").matrix_world = PHOTO_AT
    x, y, z = pieces.FOTO
    hang(pieces.photograph(), "prop_foto", PHOTO_AT, x, y, z, way="slide-x", by=0)
    for m, (kind, x, z, turn) in enumerate(((0, 20.4, -17.95, 20), (1, 27.6, -15.35, 80), (2, 33.2, -18.1, 4), (3, 39.4, -15.5, 176), (1, 36.6, -18.2, 10), (0, 24.0, -15.4, -30))):
        stand(pieces.stall_clutter(kind), f"solid_clutter_{m}", x, z, turn, L3)
    # Plastic sheets over the lane, and a string of bulbs that no longer shine.
    part, rng = kit.Part(), random.Random(3)
    for x0, x1, color in ((21, 24.6, "wall_blue"), (31, 35.2, "cart_green"), (37.8, 41, "wall_blue")):
        for k in range(4):
            a, b = x0 + (x1 - x0) * k / 4, x0 + (x1 - x0) * (k + 1) / 4
            sag = lambda t: L3 + 3.12 - .5 * math.sin(math.pi * t)
            for m in range(4):
                p, q = m / 4, (m + 1) / 4
                quad = [pieces.at(a, -19 + 4.4 * p, sag(p)), pieces.at(b, -19 + 4.4 * p, sag(p)), pieces.at(b, -19 + 4.4 * q, sag(q)), pieces.at(a, -19 + 4.4 * q, sag(q))]
                pieces.facing(part, quad, color, pieces.UP)
                pieces.facing(part, quad, color, -pieces.UP)
    last = None
    for k in range(15):
        p = pieces.at(16.4 + 1.9 * k, -16.8 + (.9 if k % 2 else -.9), L3 + 2.95 - (.0 if k % 2 else .12))
        if last:
            pieces.bar(part, last, p, .012, "ink")
        part.lathe([(.012, -.14), (.04, -.10), (.015, 0)], 6, p, "curtain")
        last = p
    part.finish("lane_sheets")


TREES = [                        # kind, x, z, how tall: those that one walks by
    ("pine", -23, -12, 8.5), ("pine", -13.5, -10.2, 11), ("pine", -4.2, -9.4, 9), ("tree", -16, -25.2, 10), ("tree", -5, -25.5, 12), ("pine", 0.5, -26.4, 10), ("pine", -26, -29.6, 9),
    ("tree", 24, 18, 13), ("pine", 34, 19, 12), ("tree", 43, 15.5, 11), ("pine", 20.5, 27, 9.5), ("tree", 50.6, -6, 12), ("pine", 50.4, 5, 13), ("pine", 28, -25.6, 11), ("tree", 38, -26, 12), ("pine", 47, -25.5, 10), ("pine", 12, -27.5, 9),
]
CROSSES = [                      # n, x, z, turn: from the station up to the sanctuary
    (0, -18.6, -22.1, 0), (1, -15.6, -13.9, 180), (2, -12.6, -22.1, 0), (3, -10.2, -13.9, 180), (4, -5.6, -22.1, 0), (5, -3.2, -13.9, 180), (6, -.6, -22.1, 0), (7, 2.4, -13.6, 180),
    (8, 5.0, -21.7, 0), (9, 9.4, -21.7, 0), (10, 14.8, -8.6, -90), (11, 14.9, 15.4, -90), (12, 14.9, 19.4, -90), (13, 9.6, 20.9, 180),
]
LAMPS = [(-21.2, -19.4, 0), (-30.6, -10.4, 0), (-8.6, -15.6, L1), (.2, -20.4, L2), (4.6, -5.2, L3), (4.6, 7.2, L3), (14.6, -12.2, L3), (-2.6, -5.2, L1), (-29.8, 22.8, L1), (-15.6, 22.8, L1), (-29.8, 1.2, L1)]


def garden(floor):
    rng = random.Random(2)
    pines = [None] * 2
    for n, (kind, x, z, tall) in enumerate(TREES):
        part = kit.Part()
        (pieces.pine if kind == "pine" else pieces.eucalyptus)(part, (0, 0, 0), tall, rng)
        stand(part, f"solid_tree_{n}", x, z, n * 40, floor(x, z) - .1)
    for n, x, z, turn in CROSSES:
        h = float(pieces.height(np.array([x]), np.array([z]))[0])
        stand(pieces.station_cross(n), f"solid_cross_{n}", x, z, turn, h if h > -1 else floor(x, z) - .05)
    first = None
    for n, (x, z, y) in enumerate(LAMPS):
        first = again(first, f"lamp_farol_{n}", x, z, n * 25, y) if first else stand(calle.lamp_post(3.6), f"lamp_farol_{n}", x, z, 0, y)
    first = None
    for n, (x, z, turn, y) in enumerate(((-28.6, 5.5, 90, L1), (-28.6, 17.6, 90, L1), (-21, 22.6, 180, L1), (-8.4, 22.6, 180, L1), (-3.0, 12.2, -90, L1), (-14, -19.9, 0, L1), (-3, -16.1, 180, L2), (5.0, 12.4, 90, L3), (5.0, -9.4, 90, L3), (-22, -25.8, 0, 0))):
        # A bench looks to its own -Y.
        first = again(first, f"solid_bench_{n}", x, z, turn + 180, y) if first else stand(pieces.bench(), f"solid_bench_{n}", x, z, turn + 180, y)
    for n, (x, z, y) in enumerate(((-22.6, 1.0, L1), (-22.6, 13, L1), (-12, 6.4, L1), (-11, 17.6, L1), (-6.2, -4.9, L1), (-6.2, 8.4, L1), (12.4, -20.6, L3), (5.0, 20.4, L3), (14.2, 5.0, L3), (14.2, -3.2, L3))):
        stand(pieces.planter(n), f"solid_planter_{n}", x, z, 0, y)
    # Beds along the ways, on the banks.
    beds = [(-13.5, -22.6, 7.4, 1.6), (-3, -22.6, 7.4, 1.6), (-13.5, -13.6, 7, 1.6), (-3, -13.6, 7, 1.6), (1.2, 9.5, 3.0, 6), (1.2, 17, 3.0, 8), (1.2, -8.4, 3.0, 6), (-12, -8.0, 22, 1.4), (17.8, 17.6, 2.4, 8), (18.4, -8.8, 3, 3.6), (-23, -7.6, 5, 1.4)]
    for n, (x, z, long, deep) in enumerate(beds):
        own = pieces.flower_bed(long, deep, n)
        frame = Matrix.Translation(pieces.at(x, z))
        for v in own.bm.verts:                       # they follow the bank
            p = frame @ v.co
            v.co.z += slope_at(floor, p.x, -p.y)
        own.finish(f"tufts_{n}").matrix_world = frame
    for n, (x, z, long, turn, y) in enumerate(((17.0, -8.5, 4.6, 90, L3), (17.0, 17.8, 8.2, 90, L3), (-14, -5.6, 9, 0, L1))):
        if n < 2:
            stand(pieces.hedge(long, 1.35, .8, n), f"solid_hedge_{n}", x, z, turn, y)
    for n, (x, z, turn) in enumerate(((-30.2, 7.1, 90), (-30.2, 13.4, 90))):
        stand(pieces.telescope(), f"solid_telescope_{n}", x, z, -90, L1)
    stand(pieces.ribbons(8.8, 2), "solid_ribbons_0", -31, 23.6, 90, L1)
    stand(pieces.ribbons(6.0, 5), "solid_ribbons_1", -31, 6.0, 90, L1)
    stand(pieces.round_bed(), "solid_round_bed", -17, 12, 0, L1)
    stand(pieces.map_board(), "solid_map_board", -20.0, 23.2, 0, L1)


def slope_at(floor, x, z):
    """Between the corners of the terrain's cells."""
    i, j = math.floor(x), math.floor(z)
    u, v = x - i, z - j
    return (floor(i, j) * (1 - u) + floor(i + 1, j) * u) * (1 - v) + (floor(i, j + 1) * (1 - u) + floor(i + 1, j + 1) * u) * v


CANDLES = [                      # lamps with a flame: frame, x, y, height, seed, how many
    ("altar", CHURCH_AT, .55, 9.0, FLOOR, 1, 8), ("nave", CHURCH_AT, -4.4, -8.4, FLOOR, 2, 5), ("tower", TOWER_AT, -1.55, .9, .02, 3, 4), ("desk", STATION_AT, 4.35, 5.25, .79, 4, 3),
]


def lights():
    for name, frame, x, y, z, seed, count in CANDLES:
        cem.candles(count, seed).finish(f"lamp_candle_{name}").matrix_world = frame @ pose(x, y, 0, z)
    # The photographer's lantern still burns: somebody was here not long ago.
    part = kit.Part()
    part.lathe([(.09, 0), (.09, .04), (.06, .06)], 8, color="iron")
    part.lathe([(.05, .06), (.075, .12), (.05, .22)], 8, color="lamp", slot=kit.GLOW)
    part.lathe([(.07, .22), (.03, .30)], 8, color="iron")
    for s in (-1, 1):
        pieces.bar(part, (s * .085, 0, .05), (s * .06, 0, .30), .006, "iron")
    part.finish("lamp_candle_photo").matrix_world = PHOTO_AT @ pose(-.94, -1.30, 0, .825)
    for name, (x, z) in LIGHTS.items():
        stand(pieces.last_light(name), f"lamp_lejos_{name}", x, z, math.degrees(math.atan2(-(12 - z), -29 - x)), FAR - 1)


# == marks ==========================================================================================
MIRADOR = pieces.VIEW
low = 70 * math.sin(pieces.FALL)
MARKS = {                        # x, height, z, yaw
    "start": (-43.6, 0, -21.6, toward(-43.6, -21.6, -32, -16)),
    "cabina_dentro": (DOCK[0] - .5, 0, DOCK[1] - .15, math.pi / 2),
    "cabina_lejos": (DOCK[0] - 70 * math.cos(pieces.FALL), -low, DOCK[1], math.pi / 2),
    "use_cabina": (DOCK[0] - 1.05, 0, DOCK[1] + .10, toward(DOCK[0] - 1.05, DOCK[1] + .10, DOCK[0] - CABIN[0] / 2 + .3, DOCK[1] + CABIN[1] / 2 - .36)),
    "use_mirador": (*MIRADOR[:1], L1, MIRADOR[1], toward(*MIRADOR, *LIGHTS["instituto"])),
    **{f"luz_{name}": (x, FAR + 6, z, 0) for name, (x, z) in LIGHTS.items()},
    "use_foto": (*spot(PHOTO_AT, pieces.FOTO[0], pieces.FOTO[1] - .85)[:1], L3, spot(PHOTO_AT, pieces.FOTO[0], pieces.FOTO[1] - .85)[1], -math.pi / 2),
    "use_campana": (spot(TOWER_AT, pieces.ROPE[0] - .72, 0)[0], L3, spot(TOWER_AT, pieces.ROPE[0] - .72, 0)[1], math.pi),
    "use_libro": (spot(STATION_AT, 5.15, 4.35)[0], 0, spot(STATION_AT, 5.15, 4.35)[1], 0),
}
# Where things to take may lie: frame, x, y, from which height one looks down for what is under it.
THINGS = [
    (STATION_AT, 6.25, 5.3, 1.6), (STATION_AT, -6.85, -6.6, 1.2), (STATION_AT, 6.0, -5.7, .9), (CHURCH_AT, -4.75, -10.9, FLOOR + .8), (CHURCH_AT, 5.2, -7.2, FLOOR + .8), (CHURCH_AT, .95, 11.75, FLOOR + 1.6), (CHURCH_AT, -2.4, -3.8 + .02, FLOOR + .8),
    (PHOTO_AT, -1.32, -1.32, 1.4), (at(20.4, -17.95, 20, L3), 0, 0, 1.2), (at(27.6, -15.35, 80, L3), .52, 0, .8), (at(-28.6, 17.6, 0, L1), 0, 0, .9), (TOWER_AT, 1.6, -1.2, .9),
]
ROAM = [(-25.5, -18.5), (-3.2, -18), (-17.5, 6), (9.6, 13), (9.4, -9), (30, -16.8)]


def marks():
    graph = bpy.context.evaluated_depsgraph_get()
    found = dict(MARKS)
    for n, (frame, x, y, up) in enumerate(THINGS, 1):
        start = frame @ Vector((x, y, up))
        hit, p, *_, obj, _ = scene().ray_cast(graph, start, Vector((0, 0, -1)))
        print("SPOT", n, [round(v, 2) for v in (start.x, p.z, -start.y)], obj.name if hit else "NOTHING", flush=True)
        found[f"spot_{n}"] = (start.x, round(p.z, 3), -start.y, .4 * n)
    for n, (x, z) in enumerate(ROAM, 1):
        found[f"errante_{n}"] = (x, round(float(pieces.height(np.array([x]), np.array([z]))[0]), 3), z, 0)
    return {name: [round(x + OFFSET[0], 3), round(y, 3), round(z + OFFSET[1], 3), round(yaw, 4)] for name, (x, y, z, yaw) in found.items()}


# == light, files ====================================================================================
# Pieces that keep the triangles nobody sees from the spots where one walks.
KEEP = ("station", "church", "tower", "solid", "door_", "prop_", "wall_", "lane", "lamp", "stairs", "panes")
ROOMS = [                        # an eye gets used to the dark: x0, z0, x1, z1, height
    (CHURCH[0] - 15.6, CHURCH[1] - 6.6, CHURCH[0] + 15.6, CHURCH[1] + 6.6, L3 + FLOOR + 12.4), (15.9, 8.1, 20.9, 13.1, L3 + 11), (-47.8, -27.8, -32.2, -12.2, 5.4), (43.7, -19.0, 47.8, -14.6, L3 + 3.1),
]
DISTANT = ("far_hills", "far_roofs")


def cook(nobake, started):
    """Cuts, bakes and packs everything in the scene: what the cemetery does, with parts that
    slide and lamps far away."""
    objects = [o for o in scene().objects if o.type == "MESH"]
    distant = lambda o: o.name.startswith(DISTANT)
    remote = lambda o: o.name.startswith("lamp_lejos")
    firsts = {}
    for obj in objects:
        firsts.setdefault(obj.data, obj)
    for mesh, obj in firsts.items():
        if not distant(obj) and not remote(obj) and not obj.name.startswith("pavement"):
            split(mesh, *((2.0, 2.6, 1.0) if obj.name.startswith(("station_foot", "wall_terrace")) else (1.0, 1.5, .3)))
    lit = [o for o in objects if not distant(o) and not remote(o) and not o.name.startswith("panes")]
    base, order = {o: o.data for o in objects}, {mesh: i for i, mesh in enumerate(firsts)}
    packs = [arrays(mesh) for mesh in firsts]
    size = lambda o: len(packs[order[base[o]]]["swatch"])
    weight = {}
    for o in objects:
        key = o.name.rstrip("0123456789._-")[:22]
        weight[key] = weight.get(key, 0) + size(o)
    print("WEIGHT", sorted(weight.items(), key=lambda e: -e[1])[:26], flush=True)
    print("ASSEMBLED", len(objects), "objects", len(firsts), "meshes", sum(map(size, objects)), "triangles", round(time.time() - started, 1), "s", flush=True)
    closed = {bpy.data.objects[name]: bpy.data.objects[name].matrix_world.copy() for name in MOVES}
    for obj in closed:                               # light is baked with the doors open
        way, by = MOVES[obj.name]
        obj.matrix_world = obj.matrix_world @ (Matrix.Rotation(math.radians(by), 4, "Z") if way == "turn-y" else Matrix.Translation((by, 0, 0)))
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
        pack = packs[order[base[obj]]]
        points = points_of(pack, obj.matrix_world)
        entry = dict(mesh=order[base[obj]], name=obj.name, matrix=rows_of(away @ closed.get(obj, obj.matrix_world)))
        if obj in closed:
            way, by = MOVES[obj.name]
            entry["move"] = [way, round(math.radians(by) if way == "turn-y" else by, 4)]
        if distant(obj):
            entry["far"] = True
        else:
            light = baked(obj, pack) if not nobake and obj in lit else np.full(len(pack["tri"]), .55 if obj not in lit else 1.0)
            corners = points[pack["tri"].reshape(-1, 3)]
            if not nobake and obj in lit:
                light, middle = np.array(light).reshape(len(corners), 3).copy(), corners.mean(1)
                for x0, z0, x1, z1, tall in ROOMS:
                    inside = (middle[:, 0] > x0) & (middle[:, 0] < x1) & (-middle[:, 1] > z0) & (-middle[:, 1] < z1) & (middle[:, 2] < tall)
                    light[inside] = np.where(light[inside] > 0, np.maximum(light[inside], .95 * np.clip(light[inside], 0, 1) ** .55), light[inside])
            solid.append((entry, obj.name, corners, np.array(light).reshape(-1)))
        glow = np.unique(pack["tri"].reshape(-1, 3)[pack["slot"] == 2])
        if "lamp" in obj.name and len(glow):
            x, y, z = points[glow].mean(0)
            entry["lamp"] = len(lamps)
            lamps.append([round(float(v), 3) for v in (x + OFFSET[0], z + (.30 if "candle" in obj.name else 0), -y + OFFSET[1])])
            print("LAMP", obj.name, lamps[-1], flush=True)
        instances.append(entry)
    triangles = [(name, corners) for _, name, corners, _ in solid]
    lights = encode(triangles, [[light] for *_, light in solid], drop=lambda name: not name.startswith(KEEP), largest=.15)
    return packs, lights, instances, lamps, [(name, corners) for name, corners in triangles if name not in MOVES and not name.startswith(("lamp_lejos", "tufts"))]


# Around the parked cabin and at its sides: what nobody passes (x0, z0, x1, z1).
x, z, a, b = *DOCK, CABIN[0] / 2, CABIN[1] / 2
CABIN_WALLS = [(x - a - .1, z - b - .1, x - a + .08, z + b + .1), (x + a - .08, z - b - .1, x + a + .1, z + b + .1), (x - a, z - b - .1, x + a, z - b + .08), (x - a - .1, z + b - .06, x - .55, z + b + .08), (x + .55, z + b - .06, x + a + .1, z + b + .08),
               (x - a, z + b - .52, x - a + .46, z + b), (x - a + .4, z - b, x + a - .4, z - b + .44)]      # and its lever and its bench
LOW, HIGH = Vector((-52, -26)), Vector((52, 32))
PLACES = {"platform": (-42, -18), "station out": (-33.5, -16), "square": (-26, -18), "way 1": (-13, -18), "way 2": (-3, -18), "atrium": (9, -10), "atrium south": (9, 16), "nave": (24, 1), "side of the nave": (30, -4.4), "altar": (41.6, 4.4), "tower": (17.4, 10.6), "lane": (30, -16.8), "terrace": (-17.5, 6), "terrace south": (-26, 20), "steps": (-28.5, -7.8)}


def walks(triangles, debug):
    step = lambda name: .02 if name.startswith("solid_") else .34
    floor = lambda xs, ys: pieces.height(xs, -ys)
    smooth = lambda xs, ys: np.maximum(floor(xs, ys), 0)
    walk = Walk(triangles, LOW, HIGH, step, floor=smooth, walls=[(x0, -z1, x1, -z0) for x0, z0, x1, z1 in CABIN_WALLS], base=0.0, unit=1 / 60)
    xs, ys = np.meshgrid(LOW.x + (np.arange(walk.stand.shape[1]) + .5) * CELL, LOW.y + (np.arange(walk.stand.shape[0]) + .5) * CELL)
    walk.shut(floor(xs, ys) < -1)
    start = MARKS["start"]
    layers = walk.close((start[0], -start[2]), picture=debug and f"{debug}_ground.pgm")
    got = lambda x, z: bool(walk.reached[int((-z - LOW.y) / CELL), int((x - LOW.x) / CELL)])
    spots = {**PLACES, **{name: (m[0], m[2]) for name, m in MARKS.items() if name.startswith(("use_", "start", "cabina_dentro"))}, **{f"errante {n}": p for n, p in enumerate(ROAM, 1)}}
    print("PLACES", len(spots), "not reached", [name for name, p in spots.items() if not got(*p)], flush=True)
    # A thing is taken from up to 1.2 m away.
    near = lambda x, z: any(got(x + 1.1 * r * math.cos(t), z + 1.1 * r * math.sin(t)) for r in (0, .5, 1) for t in np.linspace(0, math.tau, 13))
    print("THINGS", len(THINGS), "too far", [n for n, (frame, x, y, _) in enumerate(THINGS, 1) if not near(*spot(frame, x, y))], flush=True)
    info = dict(**walk.info, name=NAME, own=[LOW.x + OFFSET[0], -HIGH.y + OFFSET[1], HIGH.x + OFFSET[0], -LOW.y + OFFSET[1]])
    info["x"] += OFFSET[0]
    info["z"] += OFFSET[1]
    return layers, [info]


FLOORS = [["inside", "stone", 16, -6, 48, 8], ["inside", "stone", 15.8, 8, 21, 13.2], ["inside", "stone", -48, -28, -32, -12]]


# == pictures ========================================================================================
VIEWS = {                        # eye x, z, height; what it looks at; field of view in degrees across
    "arriba": ((-20, 95, 95), (0, -2, 0), 60), "frente": ((-9.5, 1, L1 + 1.6), (18, 2.5, 10.5), 78), "frente_cerca": ((4.4, -5, L3 + 1.6), (17, 3, 9.6), 85), "subida": ((-21.5, -18, 1.6), (6, -17, 4.4), 75), "estacion": ((-21.5, -23.5, 1.6), (-34, -17.5, 3), 85),
    "anden": ((-37.6, -14.2, 1.7), (-45.5, -26, 1.9), 85), "baranda": ((-23.5, 18.5, L1 + 1.7), (-40, 6, 1.2), 85), "mirador": ((-30.05, 10.25, L1 + 1.65), (-352, -148, -120), 70), "pasaje": ((17.5, -16.6, L3 + 1.65), (45, -16.9, L3 + 1.5), 75), "puesto": ((42.2, -16.4, L3 + 1.6), (46, -16.9, L3 + 1.45), 75),
    "foto": ((*[spot(PHOTO_AT, .02, -2.1)[k] for k in (0, 1)], L3 + 1.64), (*spot(PHOTO_AT, .02, 0), L3 + 1.60), 60), "nave": ((18.5, 1, L3 + FLOOR + 1.6), (46, 1, L3 + 3), 80), "nave_atras": ((42, -3, L3 + FLOOR + 1.6), (17, 2, L3 + 3), 85), "campana": ((17.7, 10.3, L3 + 1.6), (18.6, 10.9, L3 + 12), 80), "sur": ((8, 18, L3 + 1.6), (60, 300, 20), 70),
    "cabina": ((-44.9, -24.9, 1.6), (-60, -25.2, -3.5), 85), "ciudad": ((-30.05, 10.25, L1 + 1.65), (-352, -10, -80), 90), "bajando": ((-140, -10, -38), (-48, -22, 0), 45), "esquina": ((-27, 21.5, L1 + 1.6), (20, 0, 9), 80), "santuario_lejos": ((-28, -1, L1 + 1.6), (20, 3, 10), 62),
}
INSIDE = {"nave", "nave_atras", "campana", "puesto", "foto", "anden", "cabina"}


def look(folder, wanted, back):
    kit.stage((42, 0, -58), sky="B4C0C9")
    bpy.data.objects.remove(bpy.data.objects["stage_ground"])
    if back:                                         # what the game does not draw: a hole there is a hole here
        for material in kit.materials():
            tree = material.node_tree
            out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
            seen = out.inputs["Surface"].links[0].from_socket
            mix, sheer, side = (tree.nodes.new(f"ShaderNode{kind}") for kind in ("MixShader", "BsdfTransparent", "NewGeometry"))
            tree.links.new(side.outputs["Backfacing"], mix.inputs[0])
            tree.links.new(seen, mix.inputs[1])
            tree.links.new(sheer.outputs[0], mix.inputs[2])
            tree.links.new(mix.outputs[0], out.inputs["Surface"])
    for name in ("door_santuario_l", "door_santuario_r", "door_estacion"):
        obj = bpy.data.objects[name]
        obj.matrix_world = obj.matrix_world @ Matrix.Rotation(math.radians(MOVES[name][1]), 4, "Z")
    for name in wanted or VIEWS:
        (x, z, y), (tx, tz, ty), wide = VIEWS[name]
        lamp = None
        if name in INSIDE:
            lamp = bpy.data.objects.new("torch", bpy.data.lights.new("torch", "POINT"))
            lamp.data.energy, lamp.data.shadow_soft_size, lamp.location = 120, .3, (x, -z, y + .2)
            scene().collection.objects.link(lamp)
        kit.shoot(os.path.join(folder, f"{name}.png"), (x, -z, y), (tx, -tz, ty), 18 / math.tan(math.radians(wide) / 2), size=(960, 540), samples=10)
        if lamp:
            bpy.data.objects.remove(lamp)


def main():
    t, args = time.time(), kit.args()
    kit.reset()
    pieces.colours()
    pieces.letters()
    kit.materials()
    floor = ground()
    edges()
    buildings()
    lane()
    garden(floor)
    lights()
    pieces.woods(floor)
    pieces.guadalupe()
    pieces.ridge()
    pieces.city()
    bpy.context.view_layer.update()
    print("SET", round(time.time() - t, 1), "s", flush=True)
    if args and args[0] in ("look", "back"):
        return look(args[1], args[2:], args[0] == "back")
    neutral_materials()
    spots = marks()
    packs, lit, instances, lamps, triangles = cook("nobake" in args, t)
    layers, about = walks(triangles, args[args.index("debug") + 1] if "debug" in args else None)
    floors = [[kind, wants, x0 + OFFSET[0], z0 + OFFSET[1], x1 + OFFSET[0], z1 + OFFSET[1]] for kind, wants, x0, z0, x1, z1 in FLOORS]
    write(tuple(f"{NAME}.{end}" for end in ("json", "bin", "walk.bin")), packs, lit, layers, dict(instances=instances, lamps=lamps, houses=[], marks=spots, walk=about, floors=floors))
    print("DONE", round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main()
