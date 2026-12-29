"""Bake the west of El Centro for the browser: San Victorino, the Carrera Décima and Carrera 9.
A level and a district of its own; from the Séptima one comes through the red bus that lies
across the Jiménez.

The buildings come from art/src/centro_oeste.py, rooms and things of the street from centro.py
and centro_sitios.py, the ground from oeste_plano.py. Here one only finds where everything
stands, in metres of the same plan as build_centro.py. Day 23 is the only day.

Run: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/build_centro_oeste.py -- [nobake] [debug <path>] | look <folder> [view ...]
"""
import math
import os
import random
import sys

sys.dont_write_bytecode = True
HERE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE_DIR, os.path.join(HERE_DIR, "../../art/src")]

import zone                      # before bake and kit: it sets the size of a cell
from zone import Floor, Zone, door

import bpy
import numpy as np
from mathutils import Matrix, Vector

import ayuelos
import bogota
import calle
import centro
import centro_oeste as oeste
import centro_plano as plano
import centro_real as real
import centro_sitios as sitios
import kit
import oeste_plano
from bake import bring, scene
from centro import FIRST, KERB, OPEN, STATION
from centro_comun import Home, Streets, fewer_colours, fill, find, fine, ground_at, hang, laid, spread
from zone_put import again, at, centred, stand

SHIFT = -1400                    # metres to the east of La Candelaria
OVER = 2.3                       # feet higher than this are in the flat or on the stairs to it
R = math.radians
real.ROOMS.clear()               # the shops beyond the bus are shut from here

SPACES = {"": Matrix(), **{name: oeste.space(name) for name in oeste.PLACE}}
HOME = Home(oeste.NINE, oeste.FLAT_AT, -90, oeste.STAIRS, Matrix.Translation((5.15, 12.12, FIRST)) @ Matrix.Rotation(math.pi, 4, "Z"))
STOP = (0, STATION[0] - 32.0, 2.0 + 2, STATION[2] - 32.0, 34.0 + 2)      # the station: from x, z to x, z
SX0, SZ0, SX1, SZ1 = STOP[1:]
SPOTS = {}


def deck(xs, zs):
    """The floor of the station with its ramps, and the ground around it."""
    on = (xs > SX0) & (xs < SX1) & (zs > SZ0) & (zs < SZ1)
    rise = np.clip(np.minimum((zs - SZ0) / centro.RAMP, (SZ1 - zs) / centro.RAMP), 0, 1)
    return np.where(on, KERB + (centro.DECK - KERB) * rise, -9)


GROUND = Streets(oeste_plano.FRAME, oeste_plano.WALK, oeste_plano.lay, [HOME], over=OVER, more=deck)


# -- buildings, rooms and their doors -------------------------------------------------------------
def buildings():
    for name in ("north_corner", "black_block", "south_block", "nine_east", "courts", "square_north", "square_east", "square_south"):
        centred(stand(getattr(oeste, name)(), f"block_{name}"))
    # Beyond the bus: the same houses as on its other side.
    for name in ("curved_row", "glass_row", "corner_block", "avianca", "el_tiempo", "stone_house"):
        centred(stand(getattr(real, name)(), f"block_far_{name}"))
    rooms = dict(pasaje=centro.passage, corrientazo=centro.eatery, morrales=centro.backpacks, ferreteria=centro.hardware, drogueria=lambda: centro.drugstore(oeste.BACK), taller=oeste.workshop, trastienda=oeste.back_room)
    for name, make in rooms.items():
        part = make()
        if name == "drogueria":
            sitios.looted(part, -16.0, -15.0, -9.0, -7.4, 6, 40)
        piece = stand(part, f"room_{name}")
        piece.matrix_world = SPACES[name]
        centred(piece)
    station = stand(centro.station(), "solid_station")
    station.matrix_world = Matrix.Translation((SX0 - STATION[0], -(SZ0 - STATION[1]), 0))
    centred(station)
    flat()
    doors()


def flat():
    """The flat of the first floor of Carrera 9, and its stairs. What folded is gone."""
    for name, obj in bring("apto_503", HOME.flat).items():
        short = name.replace("_503", "")
        if obj.type != "MESH" or "ropas" in short:
            if "spot" in name:
                p = obj.matrix_world.translation
                SPOTS[short] = (round(p.x, 2), round(p.z, 2), round(-p.y, 2))
            bpy.data.objects.remove(obj)
            continue
        obj.name = f"piso_{short}"
        if short == "shell":                                             # its front as cream as the house
            for f in obj.data.polygons:
                if (obj.matrix_world.to_3x3() @ f.normal).x < -.9 and (obj.matrix_world @ f.center).x < oeste.NINE + .06:
                    for loop in f.loop_indices:
                        obj.data.uv_layers[0].data[loop].uv = kit.swatch_uv("cream")
        if "open" in obj and any(word in short for word in ("alcoba", "bano", "bathroom", "bedroom")) and "door" in short:
            obj.name = f"door_piso_{short.replace('door_', '')}"
            door(obj, obj["open"])
    stand(HOME.stairs.build(), "stairwell").matrix_world = HOME.place
    leaf = stand(centro.leaf(.97, 2.08, "wood", "wood_dk"), "door_piso")
    leaf.matrix_world = HOME.flat @ Matrix.Translation((2.58, 5.24, .012))
    door(leaf, 88)
    print("SPOTS", SPOTS, flush=True)


def doors():
    """Leaves in the axes of the rooms of centro.py: the wall they are in, seen from outside
    the room, and how the wall runs."""
    glass, metal = dict(glass=True), dict(color="steel_dk", dark="zocalo_grey")
    todo = [                     # name, room, side of the room, from, to, height, look
        ("corrientazo", "corrientazo", "E", -32.3, -31.1, 2.25, dict(color="zocalo_red", dark="flesh_dk", **glass)),
        ("cocina", "cocina", "E", -35.4, -34.2, 2.2, dict(color="plate", dark="canvas")),
        ("cocina_calle", "cocina", "N", 21.6, 22.8, 2.2, dict(color="zocalo_red", dark="flesh_dk")),
        ("morrales", "morrales", "W", -31.4, -30.2, 2.25, dict(color="iron_lt", dark="iron", **glass)),
        ("taller", "morrales", "E", -33.2, -32.1, 2.2, dict(color="wall_blue", dark="wall_blue_dk")),
        ("taller_calle", "taller", "E", 68.1, 69.3, 2.2, dict(color="iron_lt", dark="iron", **glass)),
        ("ferreteria", "ferreteria", "W", 16.8, 18.2, 2.3, dict(color="blue_wood", dark="blue_wood_dk", **glass)),
        ("bodega", "bodega", "W", 17.6, 18.8, 2.2, metal),
        ("bodega_calle", "bodega", "E", 18.7, 19.8, 2.2, metal),
        ("farmacia", "drogueria", "E", -10.7, -9.5, 2.25, dict(color="plate", dark="zocalo_green", **glass)),
        ("trastienda", "drogueria", "W", -12.15, -11.05, 2.2, dict(color="wall_white", dark="zocalo_green")),
        ("trastienda_calle", "trastienda", "E", 85.6, 86.8, 2.2, metal),
    ]
    for name, room, side, a, b, tall, look in todo:
        x0, z0, x1, z1 = OPEN[room][0]
        # In the axes of a wall: x from its left end, as whoever comes in sees it, y into the room.
        place = {"E": at(x1 + .25, b, 90), "W": at(x0 - .25, a, -90), "N": at(b, z0 - .25, 180), "S": at(a, z1 + .25)}[side]
        hang(name, SPACES[room] @ place, 0, b - a, tall, look)
    hang("piso_calle", HOME.place, *HOME.stairs.entry, 2.2, dict(color="iron_green", dark="green_wood_dk", glass=True))


# -- what stands on it ------------------------------------------------------------------------
BARRIER = [                      # concrete with razor wire on top, where the zone ends: x, z, turn
    (-26.8, 20, 118), (-26.1, 21.9, 114), (-26, 23.7, 118), (-18.5, 40.6, 118), (-17.4, 42.4, 116), (-16.4, 44.2, 122), (-15.75, 45.7, 114),      # the bus of the Jiménez
    *((-60.1 - 2.12 * k, -12.4 + (.3 if k % 2 else 0), (3, -4, 2, 0, 5)[k % 5]) for k in range(14)),                      # the Décima, north
    *((-60.4 - 2.12 * k, 95.6 - (.3 if k % 2 else 0), (-3, 4, 0, 2, -5)[k % 5]) for k in range(14)),                      # and south
    (-37, 95.4, 3), (-34.9, 95.6, -4), (-32.8, 95.4, 2), (-31.0, 95.7, -8),                                                # Carrera 9
]
VEHICLES = [                     # file, x, z, turn, what stands open
    # The seam: the same bus and what stood behind it.
    ("bus_articulado", *oeste.BUS, {}), ("bus_azul", -33.4, 38.4, 38, {}), ("taxi", -40.0, 44.4, 50, {}),
    # The jams that shut the Décima at both ends.
    ("bus_azul", -66.4, -20.4, 96, {}), ("buseta_azul", -82.2, -19.0, 82, {}), ("bus_articulado", -72.0, -27.4, 88, {}), ("taxi", -75.4, -15.6, 40, {}),
    ("bus_articulado", -74.0, 101.4, 91, {}), ("bus_azul", -84.4, 108.0, 84, {}), ("camioneta", -61.8, 99.6, 60, {}),
    # Left where they stood; the inner lanes stay free for the red bus, which is no part
    # of the level: vehicles.ts puts it on the mark centro_bus_rojo, and he can drive it.
    ("taxi", -65.0, 22.4, 4, {"taxi_door_left": -52}), ("camioneta", -64.8, 61.5, -6, {}), ("sedan", -83.2, 28.6, 183, {"sedan_boot": [55, "x"]}), ("compacto", -83.4, 66.2, 172, {}), ("buseta_azul", -65.0, 78.4, 3, {}), ("moto", -83.8, 12.4, 150, {}),
    ("moto_domicilios", -87.4, 57.6, 60, {}), ("bicicleta", -60.0, 55.0, 80, {}), ("bicicleta", -106.4, 73.0, 88, {}), ("carrito_dulces", -99.6, 55.6, 30, {}), ("carrito_arepas", -122.4, 60.4, -60, {}), ("moto_negra", -32.6, 74.6, 14, {}), ("bicicleta", -37.2, 81.4, 90, {}),
]
PIECES = [                       # file, node, x, z, turn
    ("callejero", "telefono_publico", -60.2, 33.0, 90), ("callejero", "telefono_publico", -88.0, 63.4, -90), ("callejero", "caneca", -62.2, 60.4, 90), ("callejero", "caneca", -86.2, 38.0, 90), ("callejero", "caneca", -110.4, 63.0, 0), ("callejero", "caneca", -127.0, 92.0, 0),
    ("callejero", "sombrilla", -119.0, 71.4, 20), ("callejero", "mesa_plastica", -119.0, 71.4, 10), ("callejero", "silla_plastica", -118.0, 71.7, 250), ("callejero", "silla_plastica", -119.9, 70.8, 78), ("callejero", "silla_plastica", -118.8, 72.6, 200),
    ("tienda", "botellon_agua", -131.6, 71.0, 20), ("tienda", "botellon_agua", -132.0, 71.5, 80), ("tienda", "botellon_agua", -90.6, 84.6, 0),
]
NODES = {"moto_domicilios": ("moto_domicilios", "moto"), "moto_negra": ("moto_negra", "moto")}


class West(Zone):
    def deliver(self, vehicles, pieces=(), floor=None):
        """Some vehicles are a node of a file with another name."""
        plain = [v for v in vehicles if v[0] not in NODES]
        more = [(*NODES[f], x, z, turn, ground_at(x, z)) for f, x, z, turn, _ in vehicles if f in NODES]
        super().deliver(plain, [*pieces, *more], ground_at)


def street():
    """What the streets have by themselves: lamps, signals, cables, trees, seats."""
    centred(stand(real.pools(oeste_plano.WATER), "pools"))
    lights = [(-61.9, 6, 0), (-61.9, 34, 0), (-61.9, 64, 0), (-61.9, 88, 0), (-86.1, 10, 180), (-86.1, 37, 180), (-86.1, 68, 180), (-86.1, 92, 180), (-107.4, 56.4, 90), (-124, 44.0, 90), (-146.4, 54, 180), (-146.4, 90, 180), (-108.0, 93.6, 90)]
    spread("pole_light", lambda: ayuelos.street_light(2), lights)
    spread("pole_signal", real.crossing_light, [(-62.4, 44.4, 0), (-85.6, 54.6, 180), (-62.2, 54.8, 90)])
    spread("pole_gantry", oeste.gantry, [(-70.4, 58.6, 0), (-77.6, 38.0, 180)])
    spread("lamp_old", real.old_lamp, [(-44.6, 40.0, 30), (-30.4, 48.8, 40), (-52, 55.0, 0)])
    posts = [(-62.6, z, 0) for z in range(12, 44, 4)] + [(-62.6, z, 0) for z in range(57, 94, 4)] + [(-85.4, z, 0) for z in range(8, 42, 4)] + [(-85.6, 42.6 + 1.9 * k, 0) for k in range(10)] + [(-85.4, z, 0) for z in range(63, 94, 4)]
    spread("pole_bollard", real.bollard, posts)
    spread("bin", real.steel_bin, [(-61.4, 18, 0), (-61.4, 70, 0), (-87.6, 26, 0), (-128.4, 44.0, 0), (-146.4, 70.4, 0), (-44, 53.8, 0), (-31.2, 80, 0)])
    spread("bench", ayuelos.bench, [(-46.4, 51.4, 215), (-38.0, 46.8 + 2.8, 220), (-130.8, 44.0, 180), (-139.4, 44.0, 180), (-146.4, 67.0, -90), (-124.0, 95.6, 0), (-74.0, 56.4, 0)])
    # Trees stand along the edges of the square: from its middle one sees the houses all round.
    trees = (((-49.4, 54.6), (-74, 63.4), (-74, 87.4), (-113.0, 45.4), (-74, 79.4)), ((-41.4, 51.6), (-144.2, 63.6), (-144.2, 84.6), (-134.6, 45.4), (-99.4, 46.4)), ((-27.0, 45.6), (-74, 71.4), (-73.8, -3.6)))
    for kind, tall in enumerate((9.5, 7.6, 11.0)):
        spread(f"tree_{kind}", lambda k=kind, h=tall: real.park_tree(k + 5, h), [(x, z, 67 * (n * 3 + kind)) for n, (x, z) in enumerate(trees[kind])])
    spread("palm_tall", lambda: real.palm(13, 11, 2.6, 3), [(-145.4, 73.6, 0), (-115.0, 94.4, 80), (-109.0, 58.4, 150)])
    spread("tub", centro.planter_box, [(-146.6, 58.0, 90), (-146.6, 79.4, 90), (-132.6, 95.8, 0), (-120.4, 95.8, 0), (-93.4, 57.8, 0), (-61.6, 45.0 - 5.6, 90), (-37.6, 58.2, 90)])
    cables = ([(-61.9, -6, 8.4), (-61.9, -34, 8.4)], [(-61.9, -64, 8.4), (-61.9, -88, 8.4)], [(-86.1, -10, 8.4), (-86.1, -37, 8.4)], [(-86.1, -68, 8.4), (-86.1, -92, 8.4)], [(-37.8, -59, 7.4), (-30.2, -66, 8.2), (-37.8, -74, 7.6), (-30.2, -82, 8.0), (-37.8, -92, 7.4)], [(-105.0, -79, 6.9), (-107.4, -56.4, 8.2)], [(-59.2, -58, 9.0), (-42, -34.2, 9.0)])
    for n, line in enumerate(cables):
        centred(stand(bogota.cables(line, 6, n + 3), f"cables_{n}"))
    for n, (words, color, ink, x, z, turn, y, wide) in enumerate((("REMATE", "yellow", "bus_red", -34, 62.6, 0, 6.6, 5.4), ("TELAS", "wall_blue_dk", "yellow_lt", -34, 78.4, 0, 6.2, 5.0), ("UTILES", "bus_red", "plate", -34, 90.0, 0, 6.8, 5.0))):
        stand(centro.line_sign(words, wide, color, ink), f"cables_cloth_{n}", x, z, turn, y)
        for s in (-1, 1):
            stand(bogota.cables([(x + s * wide / 2, -z, y - .1), (x + s * 4.0, -z, y + .2)], 1, 7 + n), f"cables_cloth_{n}_{'we'[s > 0]}")


STALLS = {                       # what sellers had: umbrellas and carts at the kerbs of the Décima, stalls on the square
    "umbrella_a": (lambda: sitios.snacks(0), [(-61.8, 25.4, 90), (-86.4, 18.6, -90), (-112.6, 66.8, 40), (-61.6, 82.6, 90)]),
    "umbrella_b": (lambda: sitios.snacks(1), [(-86.4, 31.4, -90), (-61.8, 13.8, 90), (-101.6, 58.4, 170), (-141.8, 78.6, 80)]),
    "umbrella_c": (lambda: sitios.snacks(3), [(-86.4, 24.6, -90), (-61.8, 68.6, 90), (-86.8, 71.8, -90), (-131.4, 48.4, 0)]),
    "stall_jeans": (lambda: centro.stall(11, "JEANS", "wall_blue_dk", "yellow_lt", "cloth"), [(-87.2, 21.8, 90), (-87.2, 34.8, 90), (-110.6, 84.4, -90)]),
    "stall_todo": (lambda: centro.stall(12, "TODO A 2", "bus_red", "plate", "toys"), [(-87.2, 28.0, 90), (-60.6, 29.4, -90), (-142.6, 72.4, 90)]),
    "stall_utiles": (lambda: centro.stall(13, "UTILES", "cart_green", "yellow_lt", "boxes"), [(-60.6, 90.4, -90), (-142.6, 68.0, 90), (-87.4, 88.8, 90)]),
    "stall_gorras": (lambda: centro.stall(14, "GORRAS", "orange", "ink", "cloth"), [(-60.6, 9.6, -90), (-111.4, 89.6, -100), (-142.4, 53.6, 80)]),
    "tinto": (sitios.coffee_trolley, [(-104.2, 47.6, 20), (-57.0 - 4.4, 56.6, -40), (-139.6, 75.6, 100)]),
    "newsstand": (sitios.newsstand, [(-60.6, 38.6, -90), (-96.4, 57.8, 180)]),
    "shoeshine": (sitios.shoeshine, [(-49.0, 52.2, 160), (-141.4, 58.6, 80)]),
    "balloons": (lambda: sitios.balloons(5), [(-116.6, 49.6, 0), (-140.4, 65.0, 40)]),
    "bundles": (sitios.news_bundles, [(-61.4, 40.8, 20), (-98.0, 59.0, 60)]),
}
LEGS = [("blue_wood_dk", "flower_pink"), ("wall_blue", "cart_green"), ("ink", "orange"), ("wall_blue_dk", "flower_pink")]


def sellers():
    for name, (make, spots) in STALLS.items():
        spread(name, make, spots)
    line = [(-61.7 + .1 * (k % 2), 65.6 + .52 * k) for k in range(9)] + [(-37.5, 85.4 + .55 * k) for k in range(5)]
    for n, look in enumerate(LEGS):
        spread(f"legs_{n}", lambda c=look: oeste.legs(*c), [(x, z, 90 + 11 * ((k * 7) % 5 - 2) if x < -50 else -90) for k, (x, z) in enumerate(line) if k % 4 == n])
    rugs = (("shoes", -87.0, 15.2, 92), ("toys", -60.8, 21.0, 88), ("cloth", -60.8, 17.4, 96), ("radios", -61.2, 73.0 + 2.8, 84), ("packs", -108.4, 86.8, 86), ("toys", -112.8, 80.0, 94), ("shoes", -112.6, 85.6, 4), ("cloth", -106.6, 54.8, 8), ("radios", -108.6, 63.0, 84), ("packs", -138.0, 50.4, 12), ("toys", -139.2, 61.6, 90), ("cloth", -119.6, 93.4, -8), ("shoes", -139.0, 70.2, 84), ("packs", -36.9, 71.6, 90), ("cloth", -31.0, 77.4, 88), ("toys", -99.6, 50.8, 3), ("radios", -120.6, 47.2, 20), ("cloth", -127.0, 48.0, 14))
    for n, (kind, x, z, t) in enumerate(rugs):
        stand(centro.rug(n + 31, kind), f"paper_rug_{n}", x, z, t, ground_at(x, z))


PLATES = (-115.6, 60.4, 30)     # the sculpture
LORRY = (-114.4, 70.6, 24)       # the one that brought food to the square


def left_behind():
    """What three weeks did to the biggest crowd of the city: they came for a sack of rice and
    for a seat in a bus."""
    # The landmark, on the side of the square where a great work of metal stands in the city.
    centred(stand(oeste.folded_plates(), "solid_folded_plates", *PLATES, KERB))
    # The lorry with food, the fence that gave way, crosses on the slabs for a line that nobody kept.
    x, z, turn = LORRY
    centred(stand(oeste.lorry(True), "solid_lorry_food", x, z, turn, KERB))
    spread("pallet_sacks", lambda: oeste.pallets(1, "sacks"), [(-119.4, 76.6 - 1.2, 20), (-111.6, 75.6, -14), (-117.8, 67.4, 40)])
    spread("pallet_crates", lambda: oeste.pallets(2, "crates"), [(-116.6, 77.9 - 1.2, -8), (-122.2, 74.2, 70), (-34.6, 91.6, 6)])
    stand(sitios.sign_board(("MERCADO", "UNO POR CASA"), 1.7, .95, "yellow", "ink"), "solid_board_food", -121.4, 69.4, -60, KERB)
    line = [(-122.6 - 1.55 * k, 68.0 - .55 * k + (.14 if k % 2 else 0)) for k in range(9)] + [(-136.4 + .4 * k, 61.6 - 1.5 * k) for k in range(5)]
    centred(stand(sitios.crosses(line, KERB), "marks_queue_food"))
    fence = spread("fence", centro.fence_panel, [(-124.6, 66.0 - .6, 20), (-126.8, 64.6, 24), (-131.4, 63.6, 14), (-129.0, 70.6 - 1.0, 18), (-131.4, 69.0 - .2, 12), (-104.6, 57.2 - .8, 6), (-88.0, 55.6, 88), (-88.0, 58.0, 94), (-63.8, 40.2, 4), (-69.0, 58.4 + 2.2, 90)])
    for n, (x, z, t) in enumerate(((-127.0, 68.2, 40), (-121.0, 64.8, 100), (-109.6, 60.4, 15), (-92.8, 47.6, -30), (-81.6, 57.8, 70), (-66.8, 55.4, 20))):
        obj = again(fence, f"boards_fence_{n}", x, z, t, ground_at(x, z) + .03)
        obj.matrix_world = obj.matrix_world @ Matrix.Rotation(R(-88), 4, "X")
    # Where the buses were to leave from: names of towns, luggage in rows, a bed of cartons.
    spread("signpost", lambda: oeste.signpost(("HONDA", "TUNJA", "NEIVA")), [(-92.6, 49.8, 90)])
    spread("signpost_b", lambda: oeste.signpost(("GIRARDOT", "MELGAR", "PASTO")), [(-108.8, 49.4, 90)])
    spread("luggage_a", lambda: sitios.luggage(1, 3), [(-94.6, 48.2, 0), (-103.0, 53.4, 80), (-107.0, 51.6, 200), (-60.6, 60.8, 90), (-31.0, 69.2, 0), (-83.6, 48.8, 30), (-138.4, 80.0, 60)])
    spread("luggage_b", lambda: sitios.luggage(4, 2), [(-93.6, 51.8, 40), (-110.6, 51.2, 0), (-88.2, 45.8, 120), (-74.4, 41.2, 20), (-46.0, 47.4, 200), (-118.8, 55.2, 10), (-37.0, 61.4, 90)])
    spread("luggage_c", lambda: sitios.luggage(9, 4), [(-111.8, 48.0, 0), (-90.8, 54.2, 60), (-128.0, 50.8, 30)])
    spread("pram", sitios.pram, [(-101.0, 55.6, 40), (-121.8, 63.0, 200), (-67.2, 51.8, 130)])
    spread("shrine", sitios.shrine, [(-105.5, 66.4, -90), (-117.6, 42.3, 0), (-60.2, 57.9, -90)])
    spread("lamp_candles", lambda: centro.candles(3, True), [(-106.1, 67.6, -90), (-136.6, 91.2, 40), (-60.1, 59.0, -90)])
    spread("tent_a", lambda: sitios.tent("wall_blue", 3), [(-144.0, 88.8, 84), (-139.4, 94.4, 6)])
    spread("tent_b", lambda: sitios.tent("orange", 5), [(-144.0, 93.4, 92), (-135.0, 93.6, -10)])
    spread("clothes", lambda: sitios.clothes_line(4.4, 3), [(-141.6, 85.4, 74), (-144.8, 82.0, 88)])
    stand(sitios.camp_kitchen(), "solid_camp_kitchen", -139.0, 90.4, 60, KERB)
    spread("chair", lambda: sitios.chair("wall_blue"), [(-137.0, 88.4, 20), (-141.0, 91.4, 130), (-109.6, 68.8, -60)])
    stand(sitios.name_list(), "solid_name_list", -90.6, 57.0, 170, KERB)
    boards = ((("HOY NO SALE", "NINGUNO"), "yellow", "ink", -101.0, 48.0, 10), (("SE BUSCA", "A MARIELA"), "plate", "wall_blue_dk", -106.6, 62.4, -90), (("TOQUE DE", "QUEDA 6 PM"), "plate", "bus_red", -62.6, 50.6 - 9.0, 80), (("NO PASAR", "ZONA MILITAR"), "yellow", "ink", -74.0, -9.6, 0), (("PASO", "CERRADO"), "yellow", "ink", -74.2, 92.8, 180), (("NO HAY", "MAS ARROZ"), "canvas", "bus_red", -111.0, 78.2, -40), (("CARLOS ESPERA", "EN LA 19"), "card", "ink", -60.4, 63.4 - 7.4, -60))
    for n, (lines, color, ink, x, z, t) in enumerate(boards):
        stand(sitios.sign_board(lines, 1.5, .85, color, ink), f"solid_board_{n}", x, z, t, ground_at(x, z))
    spread("sacks", lambda: sitios.sandbags(4.0, 5, 1), [(-67.4, -9.0, 4), (-80.6, -9.2, -5), (-66.8, 92.6, -4), (-81.6, 92.2, 6), (-88.6, 47.8, 86), (-99.6, 62.4 - 4.8, 170), (-122.6, 57.6, 60)])
    spread("tyres", sitios.tyres, [(-70.8, 44.0, 76), (-113.4, 81.6, 20), (-34.6, 60.6, -30), (-84.0, 40.6, 100)])
    spread("jersey", ayuelos.jersey, [*BARRIER, (-86.6, 43.6, 90), (-86.4, 51.8, 84), (-108.6, 58.8, 30), (-139.8, 82.0, 95), (-54.6, 50.2, 20)])
    # The white lorry that shuts Carrera 9, and planks beside it.
    centred(stand(oeste.lorry(False), "solid_lorry_nine", -34.4, 99.2, 176, 0))
    spread("hoarding", lambda: sitios.hoarding(4, 5, True, "wall_blue"), [(-36.6, 96.6, 0), (-31.4, 96.7, 0)])
    centred(stand(centro.rubble(4, 4.4, 2.2, 1.1), "solid_rubble", -146.0, 77.0, 90, KERB))
    # Rubbish of three weeks.
    bags = [(-60.2, 27.2), (-60.0, 65.4), (-60.1, 66.2), (-88.2, 37.4), (-88.0, 60.8), (-105.7, 69.6), (-105.6, 70.5), (-107.2, 92.6), (-146.8, 50.4), (-146.6, 51.4), (-146.9, 70.0), (-129.6, 96.4), (-128.8, 96.5), (-113.0, 96.2), (-30.9, 74.0), (-30.8, 74.9), (-37.4, 78.6), (-37.3, 83.0), (-31.0, 88.4), (-52.6, 55.8), (-46.8, 56.2), (-94.8, 42.8), (-110.4, 42.6), (-111.3, 42.8), (-126.2, 42.8), (-140.4, 43.0)]
    boxes = [(-60.2, 31.8), (-60.4, 80.0), (-88.2, 13.0), (-88.4, 91.0), (-106.0, 71.8), (-107.0, 90.8), (-120.4, 75.4), (-121.6, 72.6), (-113.6, 77.4), (-119.0, 69.8), (-147.0, 62.0), (-134.0, 96.0), (-31.2, 71.4), (-37.0, 67.4 - 1.6), (-30.8, 85.6), (-36.9, 93.0), (-118.6, 43.0), (-100.6, 43.2), (-56.0, 55.4), (-124.0, 63.6), (-110.0, 88.4)]
    crates = [(-60.6, 86.6), (-88.0, 82.4), (-115.0, 65.2), (-123.6, 77.4), (-109.0, 82.6), (-141.0, 55.6), (-31.6, 90.4), (-36.8, 76.0), (-104.6, 45.6)]
    rng = random.Random(22)
    for name, make, spots in (("rubbish_bag", lambda: calle.rubbish_bag(6), bags), ("carton", calle.carton, boxes), ("crate", calle.crate, crates)):
        spread(name, make, [(x, z, rng.uniform(0, 360)) for x, z in spots])
    sheets = [stand(calle.newspaper(k), f"paper_{k}", -96 - 3 * k, 50 + 2 * k, 40 * k, KERB + .012) for k in range(3)]
    zones = [(-146, 43, -106, 96, 70), (-104, 43, -87, 59, 20), (-85, -10, -63, 92, 34), (-63, -8, -59, 92, 14), (-89, -8, -85, 40, 10), (-60, 40, -28, 56, 16), (-37.6, 58, -30.4, 94, 18)]
    n = 3
    for x0, z0, x1, z1, count in zones:
        for _ in range(count):
            x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
            if str(plano.kinds([x], [z])[0]) != "X":
                again(sheets[n % 3], f"paper_{n}", x, z, rng.uniform(0, 360), ground_at(x, z) + .016)
                n += 1
    for n, (x, z) in enumerate(((-82.0, 62.6), (-66.0, 19.4), (-29.6, 33.8), (-112.0, 73.6))):
        stand(sitios.bus_glass(n), f"paper_glass_{n}", x, z, 0, ground_at(x, z))


def indoors():
    """Furniture, and the lamps that still have a battery."""
    def put(space, name, spots, make, up=0.0, solid=True):
        first = None
        for n, (x, z, turn) in enumerate(spots):
            label = f"{'solid_' if solid else ''}{name}_{n}"
            if first:
                obj = bpy.data.objects.new(label, first.data)
                scene().collection.objects.link(obj)
            else:
                obj = first = stand(make(), label)
            obj.matrix_world = SPACES[space] @ at(x, z, turn, KERB + up)
    # The corrientazo: its tables, one upside down; a table laid for whoever came late.
    tables = [(28.6, -36.2, 0), (31.4, -36.2, 0), (34.2, -35.9, 90), (30.0, -33.4, 0), (33.0, -33.2, 12), (28.8, -30.4, 0), (32.0, -30.2, 0)]
    put("corrientazo", "eat_table", tables, lambda: centro.table("zocalo_red"))
    put("corrientazo", "eat_chair", [(28.6, -35.4, 180), (31.4, -35.4, 176), (31.4, -36.98, 4), (30.0, -32.6, 180), (30.0, -34.2, 0), (33.9, -32.5, 150), (28.8, -29.6, 180), (28.8, -31.2, -6), (32.0, -29.4, 170), (32.9, -31.0, 40)], lambda: sitios.chair("wood"))
    put("corrientazo", "eat_chair_down", [(34.4, -31.6, 40)], lambda: laid(sitios.chair("wood")), .2)
    # The back room of the chemist's: a mattress, a lamp, a jug of water.
    put("trastienda", "mattress", [(-90.6, 80.9, 0)], lambda: sitios.mattress("wall_blue", 3))
    put("trastienda", "shop_chair", [(-92.6, 81.6, 60)], lambda: sitios.chair("wall_blue"))
    put("pasaje", "hall_mannequin", [(-26.9, -19.4, 30), (-15.4, -21.6, 200), (-10.6, -19.3, -30)], lambda: centro.mannequin("wall_blue", 2))
    put("pasaje", "hall_bag", [(-24.2, -21.8, 0), (-13.0, -19.2, 60)], lambda: calle.rubbish_bag(6))
    put("pasaje", "hall_box", [(-19.8, -19.1, 20), (-19.2, -19.5, 70), (-11.6, -21.7, 10)], calle.carton)
    put("pasaje", "hall_luggage", [(-17.6, -21.5, 0)], lambda: sitios.luggage(2, 3))
    put("morrales", "shop_dummy", [(-2.4, -36.6, 70), (-2.4, -34.4, 110)], lambda: centro.mannequin("orange", 4))
    put("ferreteria", "work_box", [(6.6, 14.0, 10), (6.9, 20.9, 40)], calle.crate)
    lamp = stand(sitios.hanging_lamp(1.2), "lamp_room_0")
    lamp.matrix_world = SPACES["corrientazo"] @ at(31.4, -34.4, 0, KERB + 3.3)
    for n, (name, x, z, y) in enumerate((("cocina", 23.2, -33.6, 3.0), ("morrales", .8, -33.0, 3.3), ("taller", -45.8, 70.2, 3.0), ("ferreteria", 2.1, 17.6, 3.3), ("bodega", 13.6, 18.2, 3.0), ("drogueria", -11.0, -9.6, 3.3), ("trastienda", -92.4, 83.8, 3.0), ("pasaje", -23.6, -20.5, 5.0), ("pasaje", -13.4, -20.5, 5.0)), 1):
        obj = bpy.data.objects.new(f"lamp_room_{n}", lamp.data)
        scene().collection.objects.link(obj)
        obj.matrix_world = SPACES[name] @ at(x, z, 0, KERB + y)


def make():
    buildings()
    street()
    sellers()
    left_behind()
    indoors()
    stand(oeste.bus_doors(), "solid_bus_doors", *oeste.BUS)
    stand(sitios.sign_board(("LA SEPTIMA", "POR EL BUS"), 1.5, .85, "yellow", "ink"), "solid_board_bus", -27.9, 29.3, -60, ground_at(-27.9, 29.3))
    HERE.deliver(VEHICLES, [(f, node, x, z, turn, ground_at(x, z)) for f, node, x, z, turn in PIECES] + [("callejero", "concertina", x, z, turn, ground_at(x, z) + .84) for x, z, turn in BARRIER])


# -- things to find -----------------------------------------------------------------------------
FINDS = [                        # key, item, room, a box of it (x0, z0, x1, z1) and between which heights
    ("farmacia-1", "sedante", "drogueria", (-15.0, -13.9, -11.8, -13.4), (.9, 1.2)), ("farmacia-2", "alcohol", "drogueria", (-14.8, -13.2, -14.4, -9.4), (.9, 1.2)), ("farmacia-3", "vendas", "trastienda", (-93.2, 82.7, -91.4, 83.3), (.8, 1.0)), ("farmacia-4", "sedante", "trastienda", (-93.2, 82.7, -91.4, 83.3), (.8, 1.0)), ("farmacia-5", "agua", "trastienda", (-95.6, 79.5, -89.6, 79.9), (.8, 1.6)),
    ("morrales-1", "morral_grande", "morrales", (-.2, -32.4, 2.2, -31.9), (.9, 1.1)), ("morrales-2", "linterna", "morrales", (-.2, -32.4, 2.2, -31.9), (.9, 1.1)), ("taller-1", "ruana_doblada", "taller", (-40.9, 70.8, -39.4, 71.4), (.85, 1.0)), ("taller-2", "cinta", "taller", (-40.9, 70.8, -39.4, 71.4), (.85, 1.0)),
    ("ferreteria-1", "pata_de_cabra", "ferreteria", (5.2, 14.2, 5.8, 16.8), (.9, 1.1)), ("ferreteria-2", "pilas", "ferreteria", (5.2, 19.5, 5.8, 20.8), (.9, 1.1)), ("ferreteria-3", "cinta", "ferreteria", (5.2, 14.2, 5.8, 16.8), (.9, 1.1)), ("bodega-1", "gasolina", "bodega", (9.6, 19.6, 12.6, 20.6), (.3, 1.0)),
    ("cocina-1", "arroz", "cocina", (23.0, -31.1, 26.0, -30.5), (.8, 1.0)), ("cocina-2", "panela", "cocina", (23.0, -31.1, 26.0, -30.5), (.8, 1.0)), ("cocina-3", "sarten", "cocina", (23.2, -34.8, 24.2, -33.2), (.8, .95)), ("corrientazo-1", "llave_moto", "corrientazo", (28.2, -30.7, 29.4, -30.1), (.7, .8)), ("corrientazo-2", "arepas", "corrientazo", (29.5, -33.7, 30.5, -33.1), (.7, .8)),
    ("pasaje-1", "pilas", "pasaje", (-20.6, -25.0, -8.2, -16.0), (.9, 1.05)), ("pasaje-2", "radio_portatil", "pasaje", (-29, -25.0, -16.0, -16.0), (.9, 1.05)), ("pasaje-3", "morral_chico", "pasaje", (-29, -25.0, -8.2, -16.0), (.9, 1.05)),
    ("plaza-1", "arroz", "", (-112.2, 75.0, -111.0, 76.2), (.28, .85)), ("plaza-2", "agua", "", (-143.1, 71.4, -142.1, 73.4), (.75, .95)), ("decima-1", "fosforos", "", (-61.1, 28.4, -60.1, 30.4), (.75, .95)), ("decima-2", "chocolate", "", (-87.7, 27.0, -86.7, 29.0), (.75, .95)),
]
IN_FLAT = [("piso-1", "sedante", "spot_drawers"), ("piso-2", "velas", "spot_altar"), ("piso-3", "panela", "spot_bar")]
TOLD = {"farmacia-4": "sedante_3", "morrales-1": "morral_grande", "ferreteria-1": "herramientas", "corrientazo-1": "llave_moto"}


def far_away():
    """The last to be made: hills, towers, what is found, the lamps for the bake."""
    plano.hills(-20, 30)
    oeste_plano.far_city()
    earth = kit.Part()
    earth.face([(-900, -600, -1.9), (700, -600, -1.9), (700, 600, -1.9), (-900, 600, -1.9)], "asphalt")
    earth.finish("earth")
    next(n for n in bpy.data.materials["zp_glass"].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0     # daylight comes through
    bpy.context.view_layer.update()
    find("oeste", FINDS, SPACES, IN_FLAT, SPOTS, TOLD, MARKS, SHIFT)
    lights()
    fewer_colours(HERE)


def lights():
    """What the walls give back to one another: weak lamps under the ceilings."""
    for name, spots, y, watts in (
        ("corrientazo", ((29, -33), (33.4, -33)), 3.0, 9), ("cocina", ((23.4, -34),), 2.7, 9), ("morrales", ((-1.4, -33), (2.8, -33)), 3.0, 9), ("taller", ((-47, 70.2), (-41, 70.2)), 2.7, 9),
        ("ferreteria", ((.6, 17.5), (6, 17.5)), 3.0, 9), ("bodega", ((11, 18.2), (16.4, 18.2)), 2.7, 9), ("drogueria", ((-10.4, -11), (-14, -11)), 3.0, 9), ("trastienda", ((-92.6, 83.8),), 2.7, 9),
        ("pasaje", ((-26, -20.5), (-18.5, -20.5), (-11, -20.5)), 4.6, 14)):
        for x, z in spots:
            fill(SPACES[name] @ Vector((x, -z, KERB + y)), watts)
    for k in range(5):
        x = -56.9 + 4.2 * k                                            # and in every tiny shop of the passage
        for z in (75.4, 81.7):
            fill(Vector((x, -z, KERB + 2.4)), 4, 1.2)
    s = HOME.stairs
    for u, v, y, watts in ((sum(s.low) / 2, s.yb * .35, 3.3, 5), (sum(s.low) / 2, s.yb * .8, 3.3, 5), (oeste.FLAT_WIDE * .3, 3.0, FIRST + 2.35, 7), (oeste.FLAT_WIDE * .72, 3.0, FIRST + 2.35, 7), (oeste.FLAT_WIDE * .5, 9.0, FIRST + 2.35, 6)):
        p = HOME.place @ Vector((u, v, 0))
        fill(Vector((p.x, p.y, y)), watts, 1.4)


# -- where one can go ------------------------------------------------------------------------------
def spot_in(name, x, z):
    p = SPACES[name] @ Vector((x, -z, 0))
    return p.x, -p.y


PLACES = {
    "by the bus": (-28.8, 34.6), "north end": (-74, -8), "crossing": (-74, 49), "station": (-74, 19), "decima south": (-66, 88), "carrera 9": (-34, 90), "nine mouth": (-34, 56), "square": (-122, 72), "square west": (-140, 71), "square south": (-116, 93), "square north": (-120, 45), "west pavement": (-87, 82), "mural": (-87.6, 24.6), "promenade": (-44, 52),
    "corrientazo": spot_in("corrientazo", 31.4, -32.0), "cocina": spot_in("cocina", 21.6, -35.6), "morrales": spot_in("morrales", .8, -30.4), "taller": spot_in("taller", -45, 70.2), "ferreteria": spot_in("ferreteria", .4, 17.5), "bodega": spot_in("bodega", 14, 18.2), "farmacia": spot_in("drogueria", -10, -9), "tras el mostrador": spot_in("drogueria", -15.6, -11), "trastienda": spot_in("trastienda", -92.8, 85.4),
    "pasaje": spot_in("pasaje", -18.5, -20.5), "local norte": spot_in("pasaje", -26.9, -23.4), "local sur": spot_in("pasaje", -18.5, -17.6),
}


def floors():
    s = HOME.stairs
    loose = lambda xs, zs: HOME.on_stairs(xs, zs)
    ground = Floor(start=(-74, 49), places=PLACES, cell=.16, base=0.0, loose=loose, walls=[HOME.rect(s.up[0] - .05, s.yb - .1, s.up[1] + .05, s.yb + s.GO * (1 - (OVER + .4 - KERB - 1.8) / 1.8))])
    rooms = [fine("negro", (-59.4, 57, -37.8, 74), [PLACES["corrientazo"], PLACES["morrales"]], PLACES, ("corrientazo", "cocina", "morrales", "taller"), OVER), fine("pasaje", (-59.4, 74, -37.8, 83), PLACES["pasaje"], PLACES, ("pasaje", "local norte", "local sur"), OVER), fine("hierro", (-59.4, 83, -37.8, 93), PLACES["ferreteria"], PLACES, ("ferreteria", "bodega"), OVER), fine("farmacia", (-105.4, 79, -88.6, 88.6), PLACES["farmacia"], PLACES, ("farmacia", "tras el mostrador", "trastienda"), OVER)]
    x0, z0, x1, z1 = HOME.rect(-.1, 0, 8.2, s.back)
    area = (math.floor(x0) - 1, math.floor(z0) - 1, math.ceil(x1) + 1, math.ceil(z1) + 1)
    upstairs = lambda xs, zs: np.where(HOME.on_stairs(xs, zs), np.maximum(HOME.climb(xs, zs), 1.8), FIRST)
    flat_ = Floor(start=HOME.spot(sum(s.up) / 2, s.yb - .5), name="piso", area=area, own=(x0, z0, x1, z1), tall=(OVER, 99), height=upstairs, base=1.8, cell=.125, loose=loose, walls=[HOME.rect(s.low[0] - .06, s.yb - .02, s.low[1] + .06, s.yb + s.GO)])
    return [ground, *rooms, flat_]


ROUNDS = [(-66, 4), (-81, 20), (-66, 70), (-81, 84), (-74, 47), (-95, 51), (-108, 48), (-124, 52), (-137, 60), (-130, 73), (-120, 86), (-136, 84), (-34, 68), (-34, 88), (-48.4, 78.5)]
spot = lambda out, back=0: (lambda x, z, turn: (round(x, 2), 0, round(z, 2), round((turn + back) % math.tau, 3)))(*oeste.bus_side(True, out))
MARKS = dict(start=spot(2.5), al_este=spot(2.5, math.pi), del_este=spot(2.5), to_26=(-61.0, 0, -9.0, 0), centro_bus_rojo=(-80.0, 0, 74.0, 0), camion=(-34.4, 0, 94.0, 0), **{f"ronda_{n}": (x, ground_at(x, z), z, round(n * 1.9 % math.tau, 2)) for n, (x, z) in enumerate(ROUNDS, 1)})
VIEWS = {                        # eye (x, z, y), what it looks at, lens
    "arrival": ((-29, 36, 1.75), (-70, 50, 4), 20), "bus_back": ((-42, 47, 1.75), (-20, 28, 6), 20), "crossing_n": ((-74, 54, 1.75), (-80, 0, 12), 18), "crossing_s": ((-72, 44, 1.75), (-66, 90, 8), 18), "black": ((-70, 62, 1.75), (-59, 68, 6), 18), "mural": ((-79, 40, 1.75), (-90, 20, 4), 20),
    "square": ((-90, 50, 1.75), (-130, 74, 4), 18), "square_n": ((-122, 90, 1.75), (-118, 42, 10), 18), "square_e": ((-136, 72, 1.75), (-104, 74, 9), 18), "curve": ((-116, 74, 1.75), (-104, 88, 3), 20), "square_s": ((-120, 60, 1.75), (-116, 98, 5), 18), "square_w": ((-108, 76, 1.75), (-148, 68, 6), 18), "food": ((-124, 80, 1.75), (-114, 71, 1.6), 22),
    "nine_s": ((-34, 58, 1.75), (-34, 92, 4), 20), "nine_n": ((-34, 92, 1.75), (-33, 58, 5), 20), "station": ((-66.5, 40, 1.75), (-74, 18, 2.4), 20), "decima_s": ((-83, 58, 1.75), (-60, 80, 5), 20), "north": ((-74, 2, 1.75), (-74, -16, 3), 20), "towers": ((-112, 92, 1.75), (-96, 50, 26), 15), "nine_mouth": ((-46, 50, 1.75), (-31, 64, 6), 18),
    "plates": ((-129, 76, 1.75), (-114, 58, 4.5), 20), "middle": ((-128, 71, 1.75), (-146, 60, 6), 16),
    "above": ((-60, 150, 100), (-90, 48, 0), 26),
}
INSIDE = {                       # the same in the axes of a room
    "in_corrientazo": ("corrientazo", (35.0, -29.4, 1.7), (28, -35.5, 1.0), 17), "in_cocina": ("cocina", (25.7, -37.0, 1.7), (21.8, -31, 1.0), 17), "in_morrales": ("morrales", (-3.0, -29.4, 1.7), (3.4, -36, 1.2), 17), "in_taller": ("taller", (-38.9, 67.3, 1.7), (-46, 72, .9), 17), "in_ferreteria": ("ferreteria", (-1.1, 13.9, 1.7), (6, 20, 1.1), 17), "in_bodega": ("bodega", (18.2, 20.3, 1.7), (10, 17, 1.0), 17),
    "in_farmacia": ("drogueria", (-8.9, -7.4, 1.7), (-15, -13, 1.1), 17), "in_trastienda": ("trastienda", (-95.4, 87.6, 1.7), (-90, 81, .9), 17), "in_pasaje": ("pasaje", (-28.4, -20.5, 1.7), (-10, -20.5, 2.2), 18), "in_local": ("pasaje", (-25.6, -21.4, 1.7), (-27.4, -24.6, 1.2), 17),
}


def views():
    out = dict(VIEWS)
    for name, (space, eye, target, lens) in INSIDE.items():
        p, q = (SPACES[space] @ Vector((x, -z, y)) for x, z, y in (eye, target))
        out[name] = ((p.x, -p.y, p.z), (q.x, -q.y, q.z), lens)
    return out


HERE = West("centro_oeste", shift=(SHIFT, 0), ground=GROUND, spare=("block_", "room_", "stairwell", "piso", "door", "marks_", "lamp", "solid_station"), tall=9)

if __name__ == "__main__":
    oeste_plano.letters()                            # before the palette is painted
    HERE.run(make, floors(), MARKS, views(), plain=("block_", "room_", "cables", "piso", "stairwell", "lamp", "paper", "door"), horizon=far_away)
