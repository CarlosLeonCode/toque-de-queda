"""Bake El Centro for the browser: the Carrera Séptima, closed to cars, and the Avenida Jiménez
between San Francisco, the bank, the newspaper's house and the curve towards the Décima.

The buildings come from art/src/centro_real.py, made after photos of the real ones; rooms and
things of the street from centro_sitios.py and centro.py; ground and hills from
centro_plano.py. Here one only finds where everything stands, in metres of the plan: x to the
east along the calles, z to the south along the carreras. Day 23 is the only day. This is the
first part: San Victorino, the Décima and Carrera 9 join on at the buses in the west.

Run: /Applications/Blender.app/Contents/MacOS/Blender --background --python tools/build_centro.py -- [nobake] [debug <path>] | look <folder> [view ...]
"""
import math
import os
import random
import sys

sys.dont_write_bytecode = True
HERE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE_DIR, os.path.join(HERE_DIR, "../../art/src")]

import zone                      # before bake and kit: it sets the size of a cell
from zone import Floor, Ground, Zone, door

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
from bake import bring, scene
from centro import FIRST, KERB, Front, Stairs
from centro_real import ROOMS
from zone_put import again, at, centred, stand

SHIFT = -1000                    # metres to the east of La Candelaria
OVER = 2.3                       # feet higher than this are in the flat or on the stairs to it
WALK = (-31, -105, 127, 74)      # where one can walk at most
R = math.radians


def ground_at(x, z):
    return plano.high(str(plano.kinds([x], [z])[0]))


def place_of(name):
    """Where a room of ROOMS lies: x along its front, y into the house."""
    a, b = ROOMS[name]["at"]
    w = Front(kit.Part(), a, b)
    return Matrix.Translation((a[0], -a[1], 0)) @ Matrix((w.u, -w.n, Vector((0, 0, 1)))).transposed().to_4x4()


# The drugstore keeps the axes of its first drawing, with its front to the east.
DRUGS = place_of("drogueria") @ Matrix.Translation((1.3 - 6.8, -8.0, 0)) @ Matrix.Rotation(R(-90), 4, "Z")
SPACES = {"": Matrix(), "drogueria": DRUGS, **{name: place_of(name) for name in ("libreria", "bolsos", "cafe", "compraventa")}}


# -- the ground -----------------------------------------------------------------------------
class Streets(Ground):
    """What centro_plano.py paints and lays, for the walk grids too."""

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
        # And along the fronts, where the light of the sky fades.
        for outline in plano.BUILT:
            for (ax, az), (bx, bz) in zip(outline, outline[1:] + outline[:1]):
                n = max(1, round(math.dist((ax, az), (bx, bz)) / 2))
                for k in range(n + 1):
                    x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
                    self.rects.append((x - 1.2, z - 1.2, x + 1.2, z + 1.2))

    def lay(self):
        x0, z0, x1, z1 = WALK
        near = [r for r in self.rects if r[2] > x0 and r[0] < x1 and r[3] > z0 and r[1] < z1]
        plano.lay(near=near)
        plano.joints()
        plano.bricks()
        plano.stripes()

    def height(self, xs, zs):
        tall = np.vectorize(plano.high)(plano.kinds(xs, zs)).astype(float)
        for _ in range(2):                       # a foot does not feel a kerb as an edge
            tall = (tall + sum(np.roll(tall, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)))) / 5
        return np.where(HOME.on_stairs(xs, zs), np.minimum(HOME.climb(xs, zs), OVER + .4), tall)

    def under(self, x, z):
        return ground_at(x, z)


GROUND = Streets(frame=plano.FRAME, walk=WALK, paint=[])


# -- the flat over the shops ----------------------------------------------------------------
class Home:
    """A flat of the tower at the end of some stairs, in the old house of the Séptima: where
    its front stands (the house to the west of it) and how the model lies in there."""

    def __init__(self, x, z, stairs, inner):
        self.stairs, self.place = stairs, at(x, z, 90)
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


HOME, WIDE = Home(87.8, 70.4, Stairs(6.2, (4.85, 6.0), (6.1, 7.25), (5.19, 6.17), 1), Matrix.Translation((-4.46, 3.02, FIRST))), 7.22
SPOTS = {}


def flat():
    """The flat, with the doors of its rooms on their hinges, and its stairs. What folded is gone."""
    for name, obj in bring("apto_501", HOME.flat).items():
        short = name.replace("_501", "")
        if obj.type != "MESH" or "ropas" in short:
            if "spot" in name:
                p = obj.matrix_world.translation
                SPOTS[short] = (round(p.x, 2), round(p.z, 2), round(-p.y, 2))
            bpy.data.objects.remove(obj)
            continue
        obj.name = f"piso_{short}"
        if "open" in obj and any(word in short for word in ("alcoba", "bano")) and "door" in short:
            obj.name = f"door_piso_{short.replace('door_', '')}"
            door(obj, obj["open"])
    stand(HOME.stairs.build(), "stairwell").matrix_world = HOME.place
    leaf = stand(centro.leaf(.97, 2.08, "wood", "wood_dk"), "door_piso")
    leaf.matrix_world = HOME.flat @ Matrix.Translation((9.65, 3.17, .012))
    door(leaf, -88)
    print("SPOTS", SPOTS, flush=True)


# -- buildings, rooms and their doors -------------------------------------------------------------
def hang(name, place, u0, u1, tall, look, deep=.12, mirrored=False):
    """A door leaf in an opening of a wall, that opens into the house."""
    leaf = stand(centro.leaf(u1 - u0 - .01, tall - .02, **look), f"door_{name}")
    leaf.matrix_world = place @ Matrix.Translation((u1 if mirrored else u0, deep, KERB + .008)) @ Matrix.Rotation(math.pi if mirrored else 0, 4, "Z")
    door(leaf, -87 if mirrored else 87)


def buildings():
    s, z = HOME.stairs, lambda u: 70.4 - u
    holes = [(z(0), z(WIDE), FIRST - .09, FIRST + 2.79), (z(s.entry[0]), z(s.entry[1]), 0, KERB + 2.2)]
    whole = {name: getattr(real, name)() for name in ("palace", "church", "bank", "avianca", "el_tiempo", "corner_block", "glass_tower", "gold_museum", "veracruz", "curved_row", "stone_house", "glass_row", "concrete_block", "beyond")}
    whole["west_side"] = oeste.beyond_bus()
    whole["old_house"] = real.old_house(holes)
    w = Front(whole["old_house"], (87.8, 72.4), (87.8, 61.0))
    u0, u1 = sorted((w.to(z(s.entry[0])), w.to(z(s.entry[1]))))
    for a, b in ((u0 - .28, u0), (u1, u1 + .28)):
        w.slab(a, b, 0, KERB + 2.5, "stone_lt", .14, 0, .02)
    w.slab(u0 - .34, u1 + .34, KERB + 2.2, KERB + 2.62, "stone_lt", .22, 0, .02)
    w.board("7-48", u0, u1, KERB + 2.72, KERB + 3.15, "wall_blue_dk", "plate", .06)
    for name, part in whole.items():
        centred(stand(part, f"block_{name}"))
    for name, make in (("cafe", sitios.cafe), ("compraventa", sitios.pawnshop), ("libreria", sitios.bookshop), ("bolsos", sitios.bags), ("drogueria", centro.drugstore)):
        part = make()
        if name == "drogueria":
            sitios.looted(part, -16.0, -15.0, -9.0, -7.4, 4, 40)
        piece = stand(part, f"room_{name}")
        piece.matrix_world = SPACES[name]
        centred(piece)
    flat()
    for name, r in ROOMS.items():
        for a, b, low, high in r["holes"]:
            if low < .1:
                main, dark = r["door"]
                hang(f"tienda_{name}", place_of(name), a, b, high, dict(color=main, dark=dark, glass=True))
    hang("tienda_piso", HOME.place, *s.entry, 2.2, dict(color="iron_green", dark="green_wood_dk", glass=True))
    wood = dict(color="wood", dark="wood_dk")
    front, side = at(0, -33.0), at(99.0, 0, 90)
    a, b = real.PORTAL
    hang("iglesia_l", front, a, (a + b) / 2, 3.72, wood, 1.02)
    hang("iglesia_r", front, (a + b) / 2, b, 3.72, wood, 1.02, True)
    c, d = -real.SIDE_DOOR[1], -real.SIDE_DOOR[0]
    hang("iglesia_lado_l", side, c, (c + d) / 2, 2.58, wood, .9)
    hang("iglesia_lado_r", side, (c + d) / 2, d, 2.58, wood, .9, True)


# -- what stands on it ------------------------------------------------------------------------
def spread(name, make, spots, solid=True):
    """One piece at all its spots: (x, z, turn) or (x, z, turn, height over the ground)."""
    first = None
    for n, (x, z, *more) in enumerate(spots):
        turn, up = (*more, 0, 0)[:2] if more else (0, 0)
        y, label = ground_at(x, z) + up, f"{'solid_' if solid else ''}{name}_{n}"
        first = again(first, label, x, z, turn, y) if first else stand(make(), label, x, z, turn, y)
    return first


def crowns_and_trunks():
    """Trees and palms. One walks among the leaves of the palms, not through their trunks."""
    spots = [(118, -68), (130, -70), (117.5, -82), (128, -88), (141, -83), (150, -72), (137, -97), (120, -98), (152, -100), (126, -116), (143, -115), (160, -86), (133, -128), (118, -125), (165, -68), (168, -106), (155, -122), (64, 13.6), (44, 13.4), (158, 9.5), (168, 3.0), (110, 52.5), (110, 33), (89.4, 44)]
    makers = [lambda piece, k=k, h=h: real.park_tree(k + 1, h, piece) for k, h in enumerate((15.4, 14.7, 10.6, 8.5))]
    for kind in range(4):
        mine = [s for n, s in enumerate(spots) if (3 if n >= 17 else n % 3) == kind]
        # A crown is a "pole" to the game: the camera looks past it, and it is no roof (obstacles.ts).
        for name, piece in (("tree", "trunk"), ("pole_crown", "crown")):
            spread(f"{name}_{kind}", lambda: makers[kind](piece), [(x, z, 67 * n) for n, (x, z) in enumerate(mine)])
    spread("palm_tall", lambda: real.palm(15, 11, 2.6, 3), [(116.5, -67, 0), (146, -88, 50), (131, -108, 100), (158, -78, 150), (141, -70, 200)])
    low = [along(plano.WATER, t) for t in (.03, .10, .17, .24, .31, .37, .43, .49, .55, .61, .67, .73, .79, .85, .91)]
    spread("paper_palm", lambda: real.palm(1.75, 15, 3.4, 5), [(*p, 70 * n) for n, p in enumerate(low)], False)

    def trunk():
        p = kit.Part()
        p.lathe([(.30, 0), (.22, 1.75)], 7, color="trunk")
        return p
    spread("trunk", trunk, [(*p, 0) for p in low])
    spread("tub", centro.planter_box, [(89.4, 20.5, 90), (89.4, 33.5, 90), (109.6, 24.5, 90), (109.6, 43.5, 90), (109.6, 62, 90), (110.6, -31, 90), (115.6, -51, 90), (28, 11.6, 0), (52, 11.2, 0), (76, 12.6, 4)])


def along(line, t):
    parts = [math.dist(a, b) for a, b in zip(line, line[1:])]
    want = t * sum(parts)
    for (a, b), long in zip(zip(line, line[1:]), parts):
        if want <= long:
            return a[0] + (b[0] - a[0]) * want / long, a[1] + (b[1] - a[1]) * want / long
        want -= long
    return line[-1]


def street():
    """Lamps, posts, cables, the stop, the seats: what the street has by itself."""
    crowns_and_trunks()
    centred(stand(real.pools(plano.WATER), "pools"))
    centred(stand(real.station_east(), "solid_station", 121, -1.0))
    spread("pole_signal", real.crossing_light, [(93.6, -11.4, 180), (103.4, -16.8, 90), (88.0, 11.0, 0), (111.6, 12.4, -90), (76, -9.2, 180), (69, 7.4, 0)])
    spread("lamp_old", real.old_lamp, [(-30.4, 48.8, 40), (98.7, -13.6, 20), (107.4, -40, 40), (107.4, -58, 80), (107.4, -82, 120), (60, -9.5, 0), (30, -9, 0), (116.4, -58.6, 60), (74, -20, 10), (44, -20, 0)])
    lights = [(-9.6, 14.6, 40), (6, 5.6, 0), (22, 5.2, 0), (36, 5.4, 0), (52, 6.4, 0), (-17.4, 25.8, 40), (-1.6, 7.4, 40), (-13.2, 5.0, 220), (-25.0, 19.8, 220), (120.6, -11.4, 180), (89.4, 24, 90), (110.6, 40, -90), (89.4, 52, 90), (110.6, 64, -90)]
    spread("pole_light", lambda: ayuelos.street_light(2), lights)
    posts = []
    for edge, inward in ((plano.SOUTH_EDGE[4:11], 1), (plano.NORTH_EDGE[9:17], -1)):
        long = sum(math.dist(p, q) for p, q in zip(edge, edge[1:]))
        posts += [(x, z + .7 * inward, 0) for x, z in (along(edge, (k + .5) / int(long / 5.2)) for k in range(int(long / 5.2)))]
    posts += [(x, 16.8, 0) for x in (91.6, 93.8, 96.0, 101.4, 103.6, 105.4)]
    spread("pole_bollard", real.bollard, posts)
    spread("bin", real.steel_bin, [(-6.4, 12.9, 0), (22, 5.4, 0), (56, 6.4, 0), (70, -10, 0), (107.6, -36, 0), (108.8, 26, 0), (90, 57, 0), (108.6, -76, 0)])
    spread("bench", ayuelos.bench, [(16, 11.4, 180), (38, 11.8, 180), (58, 12.8, 180), (-9.4, 26.6, -130), (115.4, -40, -90), (115.4, -45, -90), (113.8, -74, 90), (113.8, -90, 90), (66, -12.6, 0), (52, -12.6, 0), (110.4, 58, -90)])
    centred(stand(bogota.cables([(-25.0, -19.8, 8.4), (-13.2, -5.0, 8.4), (-5.2, 6.0, 9.6)], 5, 2), "cables_0"))
    centred(stand(bogota.cables([(89.4, -24, 8.6), (89.4, -52, 8.6), (87.6, -72, 9.4)], 5, 3), "cables_1"))
    centred(stand(bogota.cables([(110.6, -40, 8.6), (110.6, -64, 8.6), (112.4, -88, 9.4)], 5, 4), "cables_2"))
    centred(stand(bogota.cables([(29.6, -30, 8.4), (37.6, -32, 9.0)], 6, 5), "cables_3"))


STALLS = {                       # streets sellers' things by kind: where they stand
    "stall_medias": (lambda: centro.stall(1, "MEDIAS", "wall_blue", "yellow_lt", "cloth"), [(107.4, 21.8, -90), (89.0, 38.8, 90)]),
    "stall_gorras": (lambda: centro.stall(3, "GORRAS", "cart_green", "yellow_lt", "cloth"), [(107.4, 48.6, -90), (106.6, -47.6, -88)]),
    "stall_gafas": (lambda: centro.stall(4, "GAFAS", "orange", "ink", "radios"), [(107.4, 36.4, -90), (89.0, 56.2, 90)]),
    "stall_libros": (lambda: centro.stall(5, "LIBROS", "knit", "plate", "boxes"), [(107.4, 57.6, -90), (106.8, -66, -90)]),
    "cart_red": (lambda: real.fruit_cart("bus_red", 0), [(110.8, -15.4, 8), (114.6, -15.0, -4), (118.4, -14.7, 5)]),
    "cart_orange": (lambda: real.fruit_cart("orange", 2), [(92.4, 18.6, 10), (104.4, 30, 80)]),
    "umbrella_a": (lambda: sitios.snacks(0), [(112.4, 14.4, 160), (74, 12.0, 176)]),
    "umbrella_b": (lambda: sitios.snacks(1), [(92.2, 48.4, 92), (24, 8.6 + 3.4, 180)]),
    "umbrella_c": (lambda: sitios.snacks(3), [(104.6, 44.2, -80), (-11.4, 22.6, -130)]),
    "newsstand": (sitios.newsstand, [(110.2, 16.0, 40), (-3.6, 14.8, -140)]),
    "tinto": (sitios.coffee_trolley, [(97.0, 13.0, 30), (112.6, -34.4, -80), (48.4, 9.0, 160)]),
    "shoeshine": (sitios.shoeshine, [(86.0, 13.4, 180), (70.4, 15.6 - 1.6, 186), (111.0, 30, -90)]),
    "busker": (sitios.busker, [(101.6, 24.6, -70), (61.4, -19.4, 10)]),
    "chess": (sitios.chess_table, [(96.4, 36.2, 8), (97.2, 38.6, -6), (95.9, 41.0, 14), (102.6, -30.4, 80), (103.0, -33.2, 96), (114.6, -92.6, 12), (81.4, 8.6, 30)]),
    "cuyes": (sitios.cuyes, [(99.8, 52.4, 0)]),
    "balloons": (lambda: sitios.balloons(2), [(108.6, 13.4, 0), (95.0, 27.8, 40)]),
    "bundles": (sitios.news_bundles, [(107.8, 6.6, 70), (100.4, 5.6, 20), (108.4, -89.4, 40)]),
}


def sellers():
    for name, (make, spots) in STALLS.items():
        spread(name, make, spots)
    for n, (kind, x, z, t) in enumerate((("shoes", 103.4, -65.6, 4), ("radios", 102.4, -56.5, 95), ("packs", 104.4, -78, -88), ("toys", 101.2, -72, 90), ("cloth", 104.4, -88, -92), ("shoes", 92.8, 27, 88), ("toys", 104.2, 38.4, -86), ("radios", 92.6, 42, 92), ("cloth", 92.8, 34.6, 80), ("packs", 103.8, 51.8, -90), ("toys", 93.0, 62.0, 96), ("shoes", 81, 13.4, 4), ("toys", 34.4, 11.0, -6), ("cloth", 101.6, -39.6, 92))):
        stand(centro.rug(n + 2, kind), f"paper_rug_{n}", x, z, t, ground_at(x, z))
    # Flags over the Séptima, from lamp to lamp; nobody took them down.
    for n, (z, y, seed) in enumerate(((20.5, 7.6, 1), (29.5, 7.2, 2), (38.5, 7.6, 3), (47.5, 7.0, 4), (56.5, 7.5, 5), (65.5, 7.2, 6))):
        stand(sitios.bunting(23.6, seed), f"cables_flags_{n}", 99.9, z, (3, -4)[n % 2], y)
    for n, (words, color, ink, z, y) in enumerate((("SEPTIMAZO", "yellow", "wall_blue_dk", 25, 6.4), ("REMATE", "bus_red", "plate", 52, 6.2))):
        stand(centro.line_sign(words, 6.0, color, ink), f"cables_cloth_{n}", 99.6, z, 0, y)
        stand(bogota.cables([(87.8, -z, y + .1), (96.6, -z, y - .1)], 1, 7), f"cables_cloth_{n}_w")
        stand(bogota.cables([(102.6, -z, y - .1), (112.4, -z, y + .1)], 1, 8), f"cables_cloth_{n}_e")


def queues():
    """People stood in line for money, for medicine, for the last buses."""
    # The bank: crosses of tape on the slabs, posts with tape, what was left in line.
    line = [(113.2 + (.12 if k % 2 else 0), -42.4 + 1.65 * k) for k in range(12)] + [(112.4 - 1.5 * k, -21.6 + 1.0 * k) for k in range(7)] + [(101.6 - 1.6 * k, -13.6 + .35 * k) for k in range(2)]
    crosses = sitios.crosses([p for p in line if plano.high(str(plano.kinds([p[0]], [p[1]])[0])) > .1], KERB)
    centred(stand(crosses, "marks_queue_bank"))
    posts = [(114.6, -43.4), (114.6, -40.6), (114.6, -37.8), (114.6, -35.0), (114.6, -32.2), (114.6, -29.4), (114.6, -26.6), (113.6, -23.8)]
    spread("pole_queue", sitios.queue_post, [(x, z, 0) for x, z in posts])
    centred(stand(sitios.tape(posts, 3), "paper_tape_bank", 0, 0, 0, KERB))
    stand(sitios.sign_board(("HOY NO HAY", "EFECTIVO"), 1.5, .8, "plate", "bus_red"), "solid_board_bank", 116.6, -44.6, 80, KERB)
    # The post of health on the brick, before the church, with chairs in a row.
    centred(stand(sitios.health_post(), "solid_post", 79.4, -17.4, 0, KERB))
    spread("chair", lambda: sitios.chair("wall_blue"), [(76.2 - 1.3 * k, -15.2 + .1 * (k % 2), 180 + 8 * (k % 3)) for k in range(5)] + [(81.6, -14.6, 60), (74.6, -18.8, 20)])
    spread("chair_fallen", lambda: laid(sitios.chair("wall_blue")), [(77.6, -13.0, 40, .20), (83.2, -16.8, 200, .20)])
    line = [(78.6 - 1.7 * k, -13.4 + .16 * k) for k in range(9)]
    centred(stand(sitios.crosses(line), "marks_queue_health"))
    # The drugstore: a short line along the front.
    d = SPACES["libreria"]
    m = place_of("drogueria")
    line = [m @ Vector((3.6 - 1.5 * k, -1.0, 0)) for k in range(3)] + [d @ Vector((13.2 - 1.5 * k, -1.0, 0)) for k in range(6)]
    centred(stand(sitios.crosses([(p.x, -p.y) for p in line]), "marks_queue_drugs"))
    p = m @ Vector((5.75, -.9, 0))
    stand(sitios.sign_board(("NO HAY", "SEDANTES"), 1.1, .75, "yellow_lt", "bus_red"), "solid_board_drugs", p.x, -p.y, 60, KERB)


def laid(part):
    """The same piece lying on its side."""
    for v in part.bm.verts:
        v.co = Vector((v.co.x, -v.co.z + .4, v.co.y))
    return part


def left_behind():
    """What fell, was carried this far, or was put in the way."""
    fence = spread("fence", centro.fence_panel, [
        (84.4, -12.4, 14), (86.5, -11.9, 20), (100.6, -20.4, -30), (102.3, -19.4, -34), (108.6, 4.6, 80), (108.9, 2.4, 84), (90.0, 5.0, 100), (62.2, -10.8, 6), (64.5, -10.6, 2), (45.0, 3.8 + .9, 4), (47.2, 4.9, -3), (18.4, -9.6, -4), (13.2, -10.0, 9), (96.9, 71.4, 3), (99.4, 71.3, -4)])
    for n, (x, z, t) in enumerate(((92.6, -16.4, 25), (106.2, -10.4, 70), (71.8, -11.6, -20), (34.8, .4, 50), (-2.6, 1.4, 130), (98.2, 9.6, 15), (110.0, -56.8, 100))):
        obj = again(fence, f"boards_fence_{n}", x, z, t, ground_at(x, z) + .03)
        obj.matrix_world = obj.matrix_world @ Matrix.Rotation(R(-88), 4, "X")
    # A cart on its side, and its fruit.
    cart = stand(real.fruit_cart("cart_green", 1), "solid_cart_fallen", 88.6, -19.8, 30, KERB + .46)
    cart.matrix_world = cart.matrix_world @ Matrix.Rotation(R(-96), 4, "X")
    stall = stand(centro.stall(2, "TODO A 2", "bus_red", "plate", "toys"), "solid_stall_fallen", 97.4, -25.6, -24, KERB + .68)
    stall.matrix_world = stall.matrix_world @ Matrix.Rotation(R(93), 4, "X")
    fruit, rng = kit.Part(), random.Random(3)
    for _ in range(26):
        a, d = rng.uniform(0, math.tau), rng.uniform(.6, 3.4)
        fruit.lathe([(0, 0), (.05, .02), (.06, .06), (.04, .10), (0, .11)], 6, (88 + d * math.cos(a), 18.4 + d * .8 * math.sin(a), KERB), rng.choice(("orange", "yellow", "cart_green", "bus_red_lt")))
    centred(fruit.finish("paper_fruit"))
    spread("luggage_a", lambda: sitios.luggage(1, 3), [(108.2, -27.0, 0), (72.4, -14.8, 80), (-20.4, 26.6, 30), (91.8, 66.4, 10), (117.4, 4.6, 0), (96.0, -4.2, 200), (99.2, 50.4, 60), (67.8, -23.2, 140)])
    spread("luggage_b", lambda: sitios.luggage(4, 2), [(113.8, -20.8, 0), (30.8, -7.4, 60), (96.0, 57.6, 120), (55.2, 3.0, 20), (102.6, -98.6, 0), (106.4, -90.8, 40), (50.6, -20.8, 200)])
    spread("pram", sitios.pram, [(84.8, -23.6, 40), (113.4, -36.2, 200), (101.2, 3.4, 130)])
    spread("shrine", sitios.shrine, [(97.4, -31.8, 180), (57.0, -12.4, 0), (110.8, 47.6, -90)])
    spread("mattress_out", lambda: sitios.mattress("zocalo_red", 2), [(-7.4, -14.6, 86), (1.6, -21.4, 4)])
    for n, (lines, color, ink, x, z, t) in enumerate(((("PASO", "CERRADO"), "yellow", "ink", 98.2, 70.5, 0), (("TOQUE DE", "QUEDA 6 PM"), "plate", "bus_red", 104.4, -2.6, 60), (("AGUA AQUI", "UNA POR CASA"), "canvas", "wall_blue_dk", 83.4, -30.6, 8), (("SIN BUSES", "HASTA AVISO"), "yellow", "ink", 117.6, -5.2, 90), (("CUARENTENA", "NO PASAR"), "yellow", "ink", -18.6, 30.4, 120))):
        stand(sitios.sign_board(lines, 1.5, .85, color, ink), f"solid_board_{n}", x, z, t, ground_at(x, z))
    # Cover as high as the waist.
    spread("sacks", lambda: sitios.sandbags(4.0, 5, 1), [(104.6, 68.0, 4), (91.4, 68.2, -6), (-19.4, 27.0, -58), (105.8, -25.2, 84), (118.0, 8.8, 88), (117.6, -9.0, 92), (107.6, -99.6, 2)])
    spread("tyres", sitios.tyres, [(66.2, .4, 76), (12.4, -13.6, 20), (105.4, -9.6, -30), (33.2, -3.8, 100)])
    centred(stand(sitios.statue(), "solid_statue", 117.4, -75.0, -90, KERB))
    # People slept before the palace, close together, waiting for buses out of the city.
    camp = [(22.0, -21.6, 6, "wall_blue"), (26.4, -22.6, -8, "cart_green"), (30.9, -22.2, 10, "wall_blue"), (35.4, -20.8, -24, "orange"), (21.0, -16.8, 82, "cart_green"), (37.0, -16.2, 72, "wall_blue"), (18.0, -20.4, 60, "orange")]
    for color in ("wall_blue", "cart_green", "orange"):
        spread(f"tent_{color}", lambda c=color: sitios.tent(c, len(c)), [(x, z, turn) for x, z, turn, c in camp if c == color])
    stand(sitios.camp_kitchen(), "solid_camp_kitchen", 28.2, -17.0, 12, KERB)
    spread("clothes_a", lambda: sitios.clothes_line(4.6, 1), [(24.4, -18.9, 24), (13.6, -17.8, 80)])
    spread("clothes_b", lambda: sitios.clothes_line(4.0, 6), [(33.6, -18.4, 62)])
    stand(sitios.name_list(), "solid_name_list", 32.6, -14.2, -14, KERB)
    stand(sitios.sign_board(("BUS A TUNJA", "SALIO EL 9"), 1.4, .85, "canvas", "ink"), "solid_board_camp", 23.8, -14.0, 10, KERB)
    spread("camp_chair", lambda: sitios.chair("wall_blue"), [(26.6, -15.6, 200), (31.2, -18.6, 60)])
    spread("camp_seat", lambda: calle.crate(), [(29.2, -15.0, 20), (27.0, -18.6, 70)])
    spread("luggage_c", lambda: sitios.luggage(9, 4), [(24.6, -16.9, 0), (59.8, -23.4, 120), (43.6, -14.8, 60), (33.2, -20.6, 80)])
    spread("jersey", ayuelos.jersey, [*BARRIER, (74.0, 1.6, 40), (76.6, 2.8, 12), (18.6, -2.2, 60), (20.2, -.8, 20)])
    spread("hoarding", lambda: sitios.hoarding(12, 1, True), [(99.2, -103.2, 0), (111.0, -103.0, -1)])
    spread("hoarding_plain", lambda: sitios.hoarding(12, 3, False), [(125.0, -103.4, 90 + 180), (125.0, -91.4, 90 + 180), (125.0, -79.4, 90 + 180), (125.0, -67.4, 90 + 180), (3.6, -30.6, 180)])
    spread("hoarding_corner", lambda: sitios.hoarding(4, 5, False), [(121.8, -103.3, 0), (99.3, -99.4, 90)])
    spread("hoarding_lane", lambda: sitios.hoarding(8, 6, True, "wall_blue"), [(-4.9, -19.8, 90)])
    # Rubbish of three weeks, more of it where people sold and stood in line.
    bags = [(-24.0, 16.8), (-23.2, 16.2), (-15.4, 5.4), (-9.0, -3.6), (2.8, -16), (2.6, -16.9), (1.9, -16.2), (31, 29), (31.6, 29.8), (36.4, 24), (88.4, 36), (88.3, 36.9), (111.4, 38.4), (111.3, 60), (88.5, 47.6), (100.0, -62), (100.1, -84), (117.2, -29), (6.2, 15.6), (-2.0, 20.4), (59, 17.4), (43, 17.6), (111.4, 25.8), (56.2, -10.6)]
    boxes = [(-20.8, 12.8), (-6.8, -8.2), (3.0, -24.4), (30.6, 22.6), (88.4, 28.8), (111.4, 33.4), (111.2, 54.2), (100.2, -52.6), (117.0, -49), (92.2, 52.8), (48.0, 17.4), (12.6, 14.6), (-8.4, 27.4), (77.2, -19.4), (1.2, -23.8), (118.8, -87.6), (13.4, -22.8), (80.8, -20.2), (103.6, 60.4)]
    crates = [(-3.8, -13.2), (36.2, 20.4), (107.2, 33.0), (90.0, 59.6), (113.2, -17.6), (94.8, -23.8), (86.8, -18.2), (110.6, 20.4), (27.0, 13.2)]
    rng = random.Random(12)
    for name, make, spots in (("rubbish_bag", lambda: calle.rubbish_bag(6), bags), ("carton", calle.carton, boxes), ("crate", calle.crate, crates)):
        spread(name, make, [(x, z, rng.uniform(0, 360)) for x, z in spots])
    sheets = [stand(calle.newspaper(k), f"paper_{k}", 88 + 3 * k, -14 - 3 * k, 40 * k, KERB + .012) for k in range(3)]
    zones = [(62, -27, 98, -10, 26), (98, -34, 117, -13, 14), (92, 0, 106, 70, 26), (100, -100, 112, -38, 20), (-24, -6, 6, 26, 18), (10, -4, 88, 4, 22), (8, 9.5, 86, 16.5, 16), (107, -4, 120, 15, 8), (112, -100, 124, -60, 8)]
    n = 3
    for x0, z0, x1, z1, count in zones:
        for _ in range(count):
            x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
            if str(plano.kinds([x], [z])[0]) != "X":
                again(sheets[n % 3], f"paper_{n}", x, z, rng.uniform(0, 360), ground_at(x, z) + .016)
                n += 1
    for n, (x, z) in enumerate(((43.6, 1.4), (118.6, -8.4), (-20.6, 24.4))):
        stand(sitios.bus_glass(n), f"paper_glass_{n}", x, z, 0, ground_at(x, z))


def indoors():
    """Furniture of the café and of the church, where people have lived."""
    cafe = SPACES["cafe"]

    def put(space, name, first, spots, make):
        for n, (x, z, turn) in enumerate(spots):
            label = f"solid_{name}_{n}"
            if first:
                obj = bpy.data.objects.new(label, first.data)
                scene().collection.objects.link(obj)
            else:
                obj = first = stand(make(), label)
            obj.matrix_world = SPACES[space] @ at(x, z, turn, KERB)
        return first
    tables = [(1.55, -1.45, 0), (4.0, -2.55, 20), (6.6, -1.45, 0), (6.4, -4.2, 0), (1.5, -4.2, 0)]
    put("cafe", "cafe_table", None, tables, sitios.cafe_table)
    chairs = [(1.55, -.82, 180), (1.5, -2.1, 10), (3.4, -2.3, -80), (4.55, -2.95, 100), (6.6, -.82, 180), (7.25, -1.5, 90), (6.4, -4.85, 0), (5.75, -4.1, -86), (1.5, -3.55, 180), (.85, -4.3, -90), (9.0, -1.2, 40), (8.2, -1.35, -30)]
    put("cafe", "cafe_chair", None, chairs, sitios.chair)
    fallen = stand(laid(sitios.chair()), "solid_cafe_chair_fallen")
    fallen.matrix_world = cafe @ at(5.2, -6.2, 35, KERB + .2)
    lamp = stand(sitios.hanging_lamp(1.35), "lamp_cafe_0")
    lamp.matrix_world = cafe @ at(2.35, -6.85, 0, KERB + 3.7)
    for n, (name, x, z, y) in enumerate((("cafe", 6.4, -2.9, 3.7), ("libreria", 6.8, -3.0, 3.25), ("compraventa", 25.2, -2.0, 3.2), ("bolsos", 6.0, -2.6, 3.1)), 1):
        obj = bpy.data.objects.new(f"lamp_room_{n}", lamp.data)
        scene().collection.objects.link(obj)
        obj.matrix_world = SPACES[name] @ at(x, z, 0, KERB + y)
    # San Francisco took people in: pews pushed aside, sheets on ropes, a place for each family.
    centred(stand(sitios.nave_walls(), "room_nave_walls"))
    pews = [(84.75, -38.6 - 1.5 * k, 180) for k in (1, 2, 3, 4)] + [(89.7, -38.6 - 1.5 * k, 180) for k in (2, 3, 4)] + [(84.0, -62.4, 100), (90.7, -60.6, 84), (90.8, -64.0, 92), (95.4, -64.9, 0)]
    spread("pew", lambda: centro.pew(2.7), pews)
    for n, (x, z, turn, color) in enumerate(((83.4, -50.4, 90, "wall_blue"), (83.4, -53.0, 90, "zocalo_red"), (83.5, -56.4, 80, "olive"), (91.0, -50.6, -90, "wall_ochre"), (91.0, -54.0, -96, "wall_blue_dk"), (94.4, -57.2, 0, "knit"), (96.6, -57.4, 6, "cart_green"), (94.2, -61.6, 90, "wall_blue"), (83.6, -36.2, 90, "orange"))):
        stand(sitios.mattress(color, n + 1), f"solid_mattress_{n}", x, z, turn, KERB)
    for n, (x, z, turn, long, color) in enumerate(((84.7, -51.7, 0, 3.4, "canvas"), (84.7, -54.8, 0, 3.4, "wall_blue"), (90.1, -52.3, 0, 3.0, "plate"), (95.4, -59.2, 0, 3.6, "canvas"), (84.5, -37.7, 0, 3.2, "wall_ochre"), (90.2, -46.7, 0, 2.6, "canvas"), (84.4, -46.4, 0, 3.0, "plate"))):
        stand(sitios.sheet_line(long, color, n), f"solid_sheet_{n}", x, z, turn, KERB)
    spread("lamp_candles", lambda: centro.candles(3, True), [(83.6, -69.4, 90), (90.8, -69.4, -90), (95.4, -43.2, 180), (83.4, -45.1, 90), (91.2, -36.0, -90)])
    stand(sitios.soup_table(), "solid_soup_table", 90.0, -39.2, 4, KERB)
    spread("church_chair", sitios.chair, [(88.9, -40.3, 160), (91.3, -40.2, 200), (86.0, -56.0, 60), (94.0, -47.6, -80)])
    stand(centro.confessional(), "solid_confessional", 97.3, -52.4, -90, KERB)
    stand(sitios.luggage(6, 4), "solid_luggage_church", 85.6, -58.8, 0, KERB)
    stand(sitios.pram(), "solid_pram_church", 89.6, -57.6, 30, KERB)
    board = sitios.sign_board(("HAY SOPA", "A LAS 12"), 1.2, .8, "canvas", "ink")
    stand(board, "solid_board_church", 89.4, -37.4, -40, KERB)
    stand(sitios.sign_board(("SOMOS 43", "CABEN 40"), 1.0, .7, "card", "ink"), "solid_board_beds", 91.2, -48.3, -80, KERB)


BARRIER = [                      # concrete with razor wire on top, where the zone ends: x, z, turn
    (88.8, 70.9, 4), (90.9, 71.1, -3), (93, 70.9, 2), (95.1, 71.1, 0), (101.3, 71, 3), (103.4, 71.2, -2), (105.5, 71, 2), (107.6, 71.1, -3), (109.7, 71, 4), (111.3, 71.4, 40),      # the Séptima
    (122.6, -17.4, 92), (122.4, -15.3, 86), (122.6, -13.2, 90), (122.4, -11.1, 94), (122.6, -9, 88), (122.5, -6.9, 90), (122.6, -4.8, 92), (122.6, 3.4, 90),
    (122.4, 1.4, 91), (122.6, -2.7, 89), (122.4, 5.5, 88), (122.6, 7.6, 93), (122.5, 9.7, 90), (122.6, 11.8, 87), (122.4, 13.9, 90), (122.6, 16, 92), (122.5, 17.6, 85),      # the Jiménez, east
    (30.8, 34.6, 2), (32.9, 34.8, -3), (35, 34.6, 4), (36.6, 34.9, -6),      # Carrera 8
    (-26.8, 20, 118), (-26.1, 21.9, 114), (-26, 23.7, 118), (-18.5, 40.6, 118), (-17.4, 42.4, 116), (-16.4, 44.2, 122), (-15.75, 45.7, 114),      # the seam
]
VEHICLES = [                     # file, x, z, turn, what stands open
    # The end in the west: a red bus across the avenue, and through it one goes on.
    ("bus_articulado", *oeste.BUS, {}), ("bus_azul", -33.4, 38.4, 38, {}), ("taxi", -40.0, 44.4, 50, {}),
    # The last red bus that came up, open, before the palace.
    ("bus_articulado", 47.5, -.6, 88, {}),
    ("taxi", 85.2, -3.0, 64, {}), ("camioneta", 110.6, -5.6, 104, {}), ("bicicleta", 97.4, 62.4, 70, {}), ("bicicleta", 63.4, 8.8, 20, {}),
    # The other ends.
    ("bus_azul", 99.4, 78.6, 96, {}), ("camioneta", 106.0, 76.0, 60, {}), ("buseta_azul", 33.4, 38.6, 84, {}), ("bus_azul", 131.5, -7.2, 92, {}), ("buseta_azul", 130.6, 8.0, 80, {}),
    ("moto_domicilios", 80.6, 3.8, 70, {}), ("bicicleta", 88.6, 31.2, 88, {}), ("carrito_dulces", 57.8, 14.8, 176, {}), ("carrito_arepas", 104.0, 14.2, -60, {}), ("moto_ns", 0.6, -12.4, 20, {}), ("compacto", 32.6, 27.6, 176, {}),
]
PIECES = [                       # file, node, x, z, turn
    ("callejero", "silla_plastica", 28.8, -14.4, 170), ("callejero", "silla_plastica", 30.6, -16.0, 240), ("callejero", "silla_plastica", 25.6, -17.2, 100), ("tienda", "botellon_agua", 30.4, -17.4, 30),
    ("callejero", "telefono_publico", 111.2, -29.0, -90), ("callejero", "telefono_publico", -8.0, 9.8, 130), ("callejero", "sombrilla", 93.6, 13.6, 20), ("callejero", "mesa_plastica", 93.6, 13.6, 10), ("callejero", "silla_plastica", 94.6, 13.9, 250), ("callejero", "silla_plastica", 92.7, 13.0, 78),
    ("callejero", "sombrilla", 20.4, 13.4, 50), ("callejero", "mesa_plastica", 20.4, 13.4, 30), ("callejero", "silla_plastica", 19.4, 13.7, 78), ("callejero", "caneca", 104.8, 63.0, 90), ("callejero", "caneca", -12.0, 9.6, 90), ("tienda", "botellon_agua", 82.4, -31.0, 20), ("tienda", "botellon_agua", 82.0, -30.6, 80),
]
NODES = {"moto_domicilios": ("moto_domicilios", "moto")}


class Centre(Zone):
    def deliver(self, vehicles, pieces=(), floor=None):
        """Some vehicles are a node of a file with another name."""
        plain = [v for v in vehicles if v[0] not in NODES]
        more = [(*NODES[f], x, z, turn, ground_at(x, z)) for f, x, z, turn, _ in vehicles if f in NODES]
        super().deliver(plain, [*pieces, *more], ground_at)


def make():
    buildings()
    street()
    sellers()
    queues()
    left_behind()
    indoors()
    stand(oeste.bus_doors(), "solid_bus_doors", *oeste.BUS)
    stand(sitios.sign_board(("SAN VICTORINO", "POR EL BUS"), 1.5, .85, "yellow", "ink"), "solid_board_bus", -21.1, 30.5, 120, ground_at(-21.1, 30.5))
    for n, (x, z) in enumerate(((-49.4, 54.6), (-41.4, 51.6), (-27.0, 45.6))):          # trees of the other side
        stand(real.park_tree(n + 5, (9.5, 7.6, 11.0)[n]), f"solid_tree_west_{n}", x, z, 67 * n, ground_at(x, z))
    HERE.deliver(VEHICLES, [(f, node, x, z, turn, ground_at(x, z)) for f, node, x, z, turn in PIECES] + [("callejero", "concertina", x, z, turn, ground_at(x, z) + .84) for x, z, turn in BARRIER])


# -- things to find -----------------------------------------------------------------------------
FINDS = [                        # key, item, room, a box of it (x0, z0, x1, z1) and between which heights
    ("drogueria-1", "sedante", "drogueria", (-16.6, -15, -16.2, -11.5), (.6, 1.8)), ("drogueria-2", "vendas", "drogueria", (-14.0, -13.9, -11.9, -13.4), (.9, 1.2)), ("drogueria-3", "alcohol", "drogueria", (-14.8, -13.2, -14.4, -9.4), (.9, 1.2)), ("drogueria-4", "sedante", "drogueria", (-14.0, -13.9, -11.9, -13.4), (.9, 1.2)),
    ("cafe-1", "cafe", "cafe", (8.7, -5.6, 9.2, -3.2), (1.0, 1.2)), ("cafe-2", "ponque", "cafe", (8.7, -7.2, 9.2, -5.8), (1.0, 1.2)), ("cafe-3", "agua", "cafe", (10.3, -7.0, 10.5, -2.8), (.9, 1.6)), ("cafe-4", "cerveza_lotter", "cafe", (10.3, -7.0, 10.5, -2.8), (.9, 1.6)),
    ("libreria-1", "cinta", "libreria", (8.4, -1.5, 9.5, -1.1), (.7, .95)), ("libreria-2", "chocolate", "libreria", (5.7, -4.2, 7.6, -3.2), (.7, 1.0)), ("libreria-3", "velas", "libreria", (5.7, -4.2, 7.6, -3.2), (.7, 1.0)),
    ("compraventa-1", "linterna", "compraventa", (22.0, -3.9, 26.6, -3.5), (.9, 1.1)), ("compraventa-2", "radio_portatil", "compraventa", (28.0, -6.2, 28.5, -.8), (.3, 1.6)), ("compraventa-3", "pilas", "compraventa", (24.0, -3.9, 25.3, -3.5), (.9, 1.1)), ("compraventa-4", "casete_salsa", "compraventa", (22.0, -3.9, 26.6, -3.5), (.9, 1.1)),
    ("bolsos-1", "morral_chico", "bolsos", (4.7, -3.9, 6.5, -3.4), (.9, 1.1)), ("bolsos-2", "chaqueta", "bolsos", (4.7, -3.9, 6.5, -3.4), (.9, 1.1)),
    ("iglesia-1", "velas", "", (83.0, -46.6, 85.6, -38.2), (.4, .6)), ("iglesia-2", "agua", "", (88.6, -45, 91.2, -38.2), (.4, .6)), ("iglesia-3", "panela", "", (86.0, -71.6, 88.4, -70.2), (.9, 1.3)),
    ("puesto-1", "vendas", "", (78.6, -17.9, 80.3, -17.2), (.7, .85)), ("puesto-2", "alcohol", "", (78.6, -17.9, 80.3, -17.2), (.7, .85)),
    ("septima-1", "pilas", "", (106.9, 35.8, 107.9, 37.0), (.75, .95)), ("septima-2", "botella", "", (103.2, 67.7, 106.0, 68.3), (.7, 1.0)),
]
IN_FLAT = [("piso-1", "sedante", "spot_mesa"), ("piso-2", "fosforos", "spot_escritorio"), ("piso-3", "arroz", "spot_barra")]
TOLD = {"drogueria-1": "sedante_1", "piso-1": "sedante_2"}     # marks that the story asks for


def finds():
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
    for key, item, room, (x0, z0, x1, z1), (low, high) in FINDS:
        best = None
        for wide in (.13, .10, .075, .05):
            for _ in range(500):
                p, h = SPACES[room] @ Vector((rng.uniform(x0, x1), -rng.uniform(z0, z1), 0)), rng.uniform(low + .1, high + .15) + KERB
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
    for key, item, spot in IN_FLAT:
        x, y, z = SPOTS.get(spot, (0, 0, 0))
        for _ in range(400):
            p = Vector((x + rng.uniform(-.25, .25), -z + rng.uniform(-.25, .25), 0))
            top = free(p, y + .15, .06)
            if top is not None and abs(top - y) < .06 and headroom(p, top):
                lines.append((key, item, p, top))
                break
        else:
            print("FINDS spot not free", spot, flush=True)
    for key, item, p, y in lines:
        print(f'LOOT   ["centro-{key}", "{item}", {p.x + SHIFT:.2f}, {y:.3f}, {-p.y:.2f}, {rng.uniform(-.25, .25):.2f}],', flush=True)
        if key in TOLD:
            MARKS[TOLD[key]] = (p.x, round(y, 3), -p.y, 0)


# -- light and what is far away -------------------------------------------------------------------
def fills():
    """What the walls give back to one another: weak lamps under the ceilings and in the narrow
    streets."""
    def fill(p, watts, size=2.0):
        data = bpy.data.lights.new("fill", "AREA")
        data.energy, data.shape, data.size = watts, "DISK", size
        obj = bpy.data.objects.new("fill", data)
        scene().collection.objects.link(obj)
        obj.matrix_world = Matrix.Translation(p)
    for name in ("cafe", "libreria", "compraventa", "bolsos"):
        (x0, z0, x1, z1), tall = ROOMS[name]["room"], ROOMS[name]["tall"]
        for k in range(2):
            fill(SPACES[name] @ Vector((x0 + (x1 - x0) * (k + .5) / 2, -(z0 + z1) / 2, KERB + tall - .25)), 9)
    for z in (-13.4, -9.2):
        fill(SPACES["drogueria"] @ Vector((-12.4, -z, KERB + 3.0)), 9)
    for k in range(5):
        fill(Vector((87.2, 38.5 + 7 * k, 8.2)), 34, 3)
    for z in (-45, -54, -62):
        fill(Vector((95.4, -z, 4.4)), 7)
    s = HOME.stairs
    for u, v, y, watts in ((sum(s.low) / 2, s.yb * .35, 3.3, 5), (sum(s.low) / 2, s.yb * .8, 3.3, 5), (WIDE * .3, 3.0, FIRST + 2.35, 7), (WIDE * .72, 3.0, FIRST + 2.35, 7)):
        p = HOME.place @ Vector((u, v, 0))
        fill(Vector((p.x, p.y, y)), watts, 1.4)


def fewer_colours():
    """The palette holds 144, and the delivered models bring some that it lacks (see
    bake.own_colours). To make room, the colours least used here give way to their nearest."""
    cells, theirs, counts = kit.GRID, {mesh for meshes, _ in HERE.fresh for mesh in meshes}, {}
    corner = lambda uv: int(uv[0] * cells) + int((1 - uv[1]) * cells) * cells
    names, values = list(kit.NAMES), [value.upper() for value in kit.PALETTE.values()]
    needed = set()
    for meshes, image in HERE.fresh:
        wide, high = image.size
        pixels = np.array(image.pixels).reshape(high, wide, 4)
        for i in {corner(mesh.uv_layers[0].data[f.loop_start].uv) for mesh in meshes for f in mesh.polygons}:
            needed.add("".join("%02X" % round(c * 255) for c in pixels[int((cells - .5 - i // cells) * high / cells), int((i % cells + .5) * wide / cells), :3]))
    faces = {}
    for mesh in {o.data for o in scene().objects if o.type == "MESH"} - theirs:
        for f in mesh.polygons:
            i = corner(mesh.uv_layers[0].data[f.loop_start].uv)
            counts[i] = counts.get(i, 0) + 1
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


def far_away():
    """The last to be made: hills, towers, what is found, the lamps for the bake."""
    plano.hills()
    plano.far_city()
    earth = kit.Part()
    earth.face([(-600, -600, -1.9), (700, -600, -1.9), (700, 600, -1.9), (-600, 600, -1.9)], "asphalt")
    earth.finish("earth")
    next(n for n in bpy.data.materials["zp_glass"].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"].default_value = 0     # daylight comes through
    bpy.context.view_layer.update()
    finds()
    fills()
    fewer_colours()


# -- where one can go ------------------------------------------------------------------------------
def spot_in(name, x, z):
    p = SPACES[name] @ Vector((x, -z, 0))
    return p.x, -p.y


PLACES = {
    "crossing": (98, 4), "church front": (87, -28), "bank": (115.8, -30), "park": (112.6, -78), "north end": (106, -98), "septima south": (99, 66), "palace": (40, -15), "bend": (-14, 14), "west end": (-20, 24), "bus to the west": oeste.bus_side(False, 2.5)[:2], "promenade": (24, 10.2), "lane north": (0, -24), "carrera 8": (34, 30), "bus": (47, 6.0),
    "cafe": spot_in("cafe", 5, -3.4), "behind the bar": spot_in("cafe", 9.9, -5), "billiards": spot_in("cafe", 4.3, -7), "compraventa": spot_in("compraventa", 25, -2), "behind the grille": spot_in("compraventa", 25, -5), "libreria": spot_in("libreria", 5, -3), "bolsos": spot_in("bolsos", 6.5, -2.4), "drogueria": spot_in("drogueria", -10, -9), "behind the counter": spot_in("drogueria", -15.6, -11),
    "nave": (87.3, -48), "altar": (87.3, -68), "aisle": (95.6, -48), "aisle end": (95.8, -63), "post": (79.4, -20.4),
}


def floors():
    s = HOME.stairs
    loose = lambda xs, zs: HOME.on_stairs(xs, zs)
    ground = Floor(start=(98, 4), places=PLACES, cell=.16, base=0.0, loose=loose, walls=[HOME.rect(s.up[0] - .05, s.yb - .1, s.up[1] + .05, s.yb + s.GO * (1 - (OVER + .4 - KERB - 1.8) / 1.8))])
    found = [ground]

    def fine(name, own, start, places=()):
        """The same ground in smaller cells, where furniture leaves narrow ways."""
        x0, z0, x1, z1 = own
        area = (math.floor(x0) - 3, math.floor(z0) - 3, math.ceil(x1) + 3, math.ceil(z1) + 3)
        a, b, c, d = area
        edge = [(a - 1, b - 1, a + .4, d + 1), (c - .4, b - 1, c + 1, d + 1), (a - 1, b - 1, c + 1, b + .4), (a - 1, d - .4, c + 1, d + 1)]
        found.append(Floor(start=start, name=name, area=area, own=own, tall=(-9, OVER), base=0.0, cell=.125, walls=edge, places={k: PLACES[k] for k in places}))
    fine("fila", (-28.5, -9, -8.5, 16), [(-14, 14), PLACES["drogueria"]], ("libreria", "drogueria", "behind the counter"))
    fine("vidrio", (-8, 21.6, 3.4, 31.4), PLACES["bolsos"], ("bolsos",))
    fine("esquina", (58, 17.4, 89, 28), [PLACES["cafe"], PLACES["compraventa"]], ("cafe", "behind the bar", "billiards", "compraventa", "behind the grille"))
    fine("iglesia", (81.6, -74, 100.4, -32), PLACES["nave"], ("nave", "altar", "aisle", "aisle end"))
    x0, z0, x1, z1 = HOME.rect(-.1, 0, 7.4, s.back)
    area = (math.floor(x0) - 1, math.floor(z0) - 1, math.ceil(x1) + 1, math.ceil(z1) + 1)
    upstairs = lambda xs, zs: np.where(HOME.on_stairs(xs, zs), np.maximum(HOME.climb(xs, zs), 1.8), FIRST)
    found.append(Floor(start=HOME.spot(sum(s.up) / 2, s.yb - .5), name="piso", area=area, own=(x0, z0, x1, z1), tall=(OVER, 99), height=upstairs, base=1.8, cell=.125, loose=loose, walls=[HOME.rect(s.low[0] - .06, s.yb - .02, s.low[1] + .06, s.yb + s.GO)]))
    return found


ROUNDS = [(97, 34), (103, 14), (74, -21), (108, -46), (104, -86), (118, -86), (40, -2.6), (20, 1.4), (62, 13), (-8, 2), (-13, 24), (34, 24), (2, -20), (118, 6), (87, -44)]
spot = lambda out, back=0: (lambda x, z, turn: (round(x, 2), 0, round(z, 2), round((turn + back) % math.tau, 3)))(*oeste.bus_side(False, out))
MARKS = dict(start=(98.4, 0, 65.6, 0), al_oeste=spot(2.5, math.pi), del_oeste=spot(2.5), to_26=(98.4, 0, 69.0, math.pi), **{f"ronda_{n}": (x, ground_at(x, z), z, round(n * 1.9 % math.tau, 2)) for n, (x, z) in enumerate(ROUNDS, 1)})
VIEWS = {                        # eye (x, z, y), what it looks at, lens
    "arrival": ((98.4, 65.6, 1.75), (98.0, 20, 5), 20), "septima": ((103.5, 47, 1.75), (95, 14, 4), 20), "corner": ((98, 15, 1.75), (86, -28, 8), 20), "bank": ((106, -10, 1.75), (116, -40, 4), 22),
    "health": ((88, -9, 1.75), (76, -20, 1.6), 22), "palace": ((66, 4, 1.75), (36, -10, 5), 20), "jimenez": ((60, 10, 1.75), (10, 6, 4), 20), "bend": ((8, 6, 1.75), (-22, 22, 4), 20), "row": ((-4, 14, 1.75), (-14, 2, 2.5), 20), "seam": ((-12, 20, 1.75), (-26, 32, 4), 20),
    "park": ((106, -66, 1.75), (118, -96, 4), 20), "north": ((104, -88, 1.75), (106, -103, 2), 20), "towers": ((84, 6, 1.75), (112, -60, 40), 16), "carrera8": ((34, 18, 1.75), (33, 36, 2), 20), "lane": ((2, -13, 1.75), (-3, -28, 3), 20), "east": ((104, -4, 1.75), (126, 0, 3), 20), "shops_n": ((74, 13.8, 1.75), (64, 19, 2.4), 20),
    "camp": ((33.4, -11.2, 1.75), (26.6, -20, .9), 20), "camp_in": ((22.0, -14.6, 1.75), (31, -19.6, .9), 20), "chess": ((99.6, 42, 1.75), (96, 37, .6), 24), "cuyes": ((99.8, 56.4, 2), (99.8, 51, .2), 24), "statue": ((109.6, -70.6, 1.75), (117.4, -75, 2.8), 22), "tyres": ((71, 4.4, 1.75), (62, -2, 1), 20), "taxi": ((90, 2, 1.75), (84, -5, 1.2), 20),
    "above": ((120, 80, 95), (55, -15, 0), 30),
}
INSIDE = {                       # the same in the axes of a room
    "in_cafe": ("cafe", (1.0, -.9, 1.7), (8.4, -6.6, 1.2), 18), "in_libreria": ("libreria", (9.4, -.8, 1.7), (4.4, -4.4, 1.2), 18), "in_compraventa": ("compraventa", (28, -.9, 1.7), (23, -5, 1.4), 18), "in_bolsos": ("bolsos", (8.2, -.7, 1.7), (4.6, -4.6, 1.3), 18), "in_drogueria": ("drogueria", (-8.8, -7.4, 1.7), (-15, -13, 1.2), 18),
    "in_nave_back": ("", (87.2, -70, 1.8), (87.2, -36, 2.4), 20), "in_nave_side": ("", (90.6, -52, 1.8), (82.4, -44, 2.6), 20), "in_door": ("", (87.2, -34.6, 1.8), (86.6, -46, 2.0), 20), "in_nave": ("", (87.2, -36, 1.8), (87.2, -70, 2.6), 20), "in_aisle": ("", (95.2, -43.6, 1.8), (95.4, -64, 1.2), 20),
}


def views():
    out = dict(VIEWS)
    for name, (space, eye, target, lens) in INSIDE.items():
        p, q = (SPACES[space] @ Vector((x, -z, y)) for x, z, y in (eye, target))
        out[name] = ((p.x, -p.y, p.z), (q.x, -q.y, q.z), lens)
    return out


HERE = Centre("centro", shift=(SHIFT, 0), ground=GROUND, spare=("block_", "room_", "stairwell", "piso", "door", "marks_", "lamp", "solid_station"), tall=9)

if __name__ == "__main__":
    centro.letters()                                 # before the palette is painted
    HERE.run(make, floors(), MARKS, views(), plain=("block_", "room_", "cables", "piso", "stairwell", "lamp", "paper", "door"), horizon=far_away)
