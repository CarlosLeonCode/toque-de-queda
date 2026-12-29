"""Shops and posts of Hayuelos that one can go into, besides the ten houses and the refuge:
the supermarket, the police post, the shop of the petrol station, a hardware shop and the
ground floor of a block of flats. For build_ayuelos.py; the rest of their buildings is in art/src/ayuelos.py and ayuelos_mall.py.

    build()                 the rooms, with their doors and the lights that are baked
    street()                the back of the mall in Calle 22, where people queued
    height(xs, zs, below)   their floors, over the ground of the zone
    WALLS, PLACES, MARKS    as in ayuelos_refugio.py
"""
import math
import random

import numpy as np

import ayuelos
import bogota
import casas_abiertas as home
import kit
import refugio as here
from ayuelos_refugio import Shop, borrowed, box, light, rug, upright
from kit import GLOW, Part
from refugio import Side, board, frame, room, tiles
from zone import again, at, centred, door, stand

K = .15
YUMBO = (41.0, 163.0, 66.0, 193.0)           # x0, z0, x1, z1 inside; its way in is on the west
MOUTH = (173.4, 176.8)
POST = (150.01, 143.01, 155.19, 148.99)      # the CAI, just before the inner side of its walls; its floor at .20
FUEL = (24.5, 202.5, 33.5, 207.5)            # from outside
TOOLS = (173.24, -3.4, 180.3, 3.6)           # the hardware shop
LOBBY = (177.3, 111.2, 183.6, 114.8)         # of the first block of flats
HOME = (177.3, 106.7, 187.9, 111.0)          # its flat 101
WALLS = [
    (46.6, 134, 119, YUMBO[1] - .1), (YUMBO[2] + .1, 134, 119, 999), (40.7, 160, YUMBO[2] + .2, YUMBO[1] - .1), (40.7, YUMBO[3] + .1, 119, 999),
    (24.4, 207.42, 33.7, 999), (173.1, -9.2, 999, TOOLS[1] - .1), (173.1, TOOLS[3] + .1, 999, 13), (TOOLS[2] + .1, -9.2, 999, 13),
    # The yard of the flats: from its gate to the door of the first block, and what is open in it.
    (173.2, 103, 173.7, 117.9), (173.2, 121.9, 999, 999), (173.2, 103, 999, 105.2), (177.0, 103, 999, HOME[1] - .05), (177.0, LOBBY[3] + .05, 999, 122), (HOME[2] + .05, 103, 999, 122), (LOBBY[2] + .05, LOBBY[1] - .1, 999, 122),
]
PLACES = {
    "yumbo tills": (43.4, 175), "yumbo aisle": (57.4, 171.1), "yumbo back": (63.4, 178), "yumbo corner": (62.4, 190.4), "yumbo fruit": (51.3, 187.0), "cai": (153.4, 147.2), "fuel shop": (27.0, 204.6), "hardware": (176.4, .2),
    "yard": (175.2, 115), "lobby": (179.4, 113.2), "living": (180.4, 109.8), "cooking": (183.0, 109.9), "sleeping": (185.8, 109.9),
}
MARKS = dict(cai=(152.4, .20, 145.2, math.pi / 2), yumbo=(43.0, K, 175.1, -math.pi / 2), martha=(63.5, K, 190.7, -math.pi / 2), ferreteria=(175.4, K, .2, -math.pi / 2), bomba=(27.6, K, 204.4, math.pi))


def height(xs, zs, below):
    x0, z0, x1, z1 = POST
    out = np.where((xs > x0 - .2) & (xs < x1 + .75) & (zs > z0 - .7) & (zs < z1 + .7), .20, below)
    for x0, z0, x1, z1 in (YUMBO, FUEL, TOOLS, (LOBBY[0], HOME[1], HOME[2], LOBBY[3])):
        out = np.where((xs > x0 - .4) & (xs < x1) & (zs > z0) & (zs < z1), K, out)
    return out


def build():
    borrowed(everything)


def street():
    """What stands in Calle 22. After the trees and the stalls that it takes more of."""
    borrowed(lambda: service(SHOP))


SHOP = Shop()


def everything():
    s = SHOP
    supermarket(s)
    police(s)
    petrol(s)
    hardware(s)
    flat(s)


def lamp(s, x, z, y, power):
    def make():
        part = Part()
        here.lantern(part, 0, 0, 0)
        return part
    s.lay("lantern_b", make, x, z, 0, y)
    light(x, z, y + .22, power)


# -- the supermarket ----------------------------------------------------------------------------
def gondola(long=5.6, seed=1, full=.35):
    """Shelves of a supermarket, the same from both sides, along x. `full`: how much is left."""
    part, rng = Part(), random.Random(seed)
    part.box((long, .05, 1.65), (0, 0, .90), "plate")
    part.box((long, .96, .16), (0, 0, .08), "bus_grey", .01)
    for x in (-long / 2, long / 2):
        part.box((.05, .92, 1.70), (x, 0, .90), "zocalo_red", .01)
    for s in (-1, 1):
        for k, v in enumerate((.18, .68, 1.16)):
            deep = .44 if k == 0 else .36
            part.box((long - .06, deep, .035), (0, s * (deep / 2 + .02), v), "steel")
            part.box((long - .06, .015, .06), (0, s * (deep + .025), v + .01), "yellow")
            x = -long / 2 + .12
            while x < long / 2 - .5:
                if rng.random() < full:
                    tone, w, h = rng.choice(("card", "canvas_red", "wall_blue", "cart_green", "yellow", "plate", "orange")), rng.choice((.10, .14, .20)), rng.uniform(.14, .30)
                    for i in range(rng.randint(1, 3)):
                        part.box((w, .16, h), (x + i * (w + .015), s * (deep - .10), v + .02 + h / 2), tone)
                    x += .62
                else:
                    x += rng.uniform(.4, .9)
    return part


def till():
    """A check-out with its belt, screen and chair, the way past it on its -y side."""
    part = Part()
    part.box((2.7, .74, .86), (0, 0, .43), "plate", .02)
    part.box((2.74, .78, .05), (0, 0, .885), "zocalo_red", .01)
    part.box((1.5, .50, .02), (-.5, 0, .915), "iron")
    part.box((.34, .30, .10), (.72, .06, .96), "iron_lt", .01)
    part.box((.05, .34, .28), (.78, .06, 1.20), "iron", .01, turn=kit.Matrix.Rotation(.25, 3, "Y"))
    ayuelos.bar(part, (1.2, -.3, .9), (1.2, -.3, 2.3), .025, "steel_dk")
    part.box((.10, .42, .42), (1.2, -.3, 2.4), "yellow", .02)
    return part


def fridge_wall(long, seed):
    """Open coolers along a wall that have not cooled anything for weeks. Back at y = 0."""
    part, rng = Part(), random.Random(seed)
    part.box((long, .10, 2.1), (0, -.05, 1.05), "bus_grey")
    part.box((long, .84, .42), (0, -.42, .21), "plate", .02)
    part.box((long, .70, .16), (0, -.35, 2.12), "wall_blue", .02)
    for x in (-long / 2 + .03, long / 2 - .03):
        part.box((.06, .84, 2.2), (x, -.42, 1.10), "plate", .01)
    for v in (.80, 1.20, 1.60):
        part.box((long - .1, .42, .03), (0, -.31, v), "steel")
        x = -long / 2 + .3
        while x < long / 2 - .4:
            if rng.random() < .16:
                part.box((.09, .09, .20), (x, -.35, v + .11), rng.choice(("plate", "canvas", "wall_blue")))
            x += .22
    return part


def crates_fruit(seed=1):
    """A stand of slanting boxes; what was in them has dried."""
    part, rng = Part(), random.Random(seed)
    part.box((2.4, 1.1, .55), (0, 0, .275), "green_wood_dk", .01)
    for i in range(3):
        for j in range(2):
            x, y, z = -.78 + i * .78, -.27 + j * .54, .66 + j * .16
            part.box((.72, .50, .03), (x, y, z), "plank_lt", turn=kit.Matrix.Rotation(.28, 3, "X"))
            for d in (-1, 1):
                part.box((.03, .50, .16), (x + d * .35, y, z + .07), "plank", turn=kit.Matrix.Rotation(.28, 3, "X"))
            part.box((.72, .03, .16), (x, y - .24, z), "plank")
            for _ in range(rng.randint(0, 5)):
                r = .045
                part.box((r * 2, r * 2, r * 1.4), (x + rng.uniform(-.26, .26), y + rng.uniform(-.15, .16), z + .07), rng.choice(("arepa_dk", "adobe_dk", "wood_dk", "orange")), .015)
    return part


def supermarket(s):
    x0, z0, x1, z1 = YUMBO
    part, tall = Part(), 5.2
    tiles(part, x0 - .35, -z1, x1, -z0, K + .002, 2.0, lambda u, v, i, j: ("wall_white_dk", "plate", "stone_lt")[(i * 2 + j) % 3])
    walls = room(part, x0, z0, x1, z1, K, tall, "wall_white", "clad", "plate", dict(w=[(*MOUTH, 2.75)]))
    for x in range(44, 66, 4):                                   # what carries the roof, seen from below
        part.box((.14, z1 - z0, .30), (x, -(z0 + z1) / 2, K + tall - .2), "steel_dk")
    for z in range(167, 193, 6):
        part.box((x1 - x0, .10, .16), ((x0 + x1) / 2, -z, K + tall - .42), "steel_dk")
    for x in (50.5, 60.5):
        for z in (168.4, 178, 187.6):
            part.box((.5, .5, tall), (x, -z, K + tall / 2), "stone_lt", .03)
            part.box((.54, .54, 1.2), (x, -z, K + .6), "clad", .02)
    frame(part, "w", x0 - .15, *MOUTH, K, 2.75, "iron", .34)
    board(walls["n"], 53.5, 3.3, 12, 1.5, ("SOLO DOS BOLSAS POR FAMILIA",), "yellow", "ink", .72)
    board(walls["e"], 184.8, 3.4, 9.0, 1.2, ("BODEGA   SOLO PERSONAL",), "seat_dk", "plate", .46)
    walls["s"].words("TODO LO QUE QUEDABA", 53.4, 3.55, .52, "blood", .02, 1.7)
    walls["s"].words("SE FUE PARA EL REFUGIO", 53.4, 2.75, .52, "blood", .02, 1.7)
    walls["w"].words("GRACIAS POR SU VISITA", 184.6, 3.5, .52, "clad", .02, 1.5)
    for x, words in ((52.2, "GRANOS"), (55.4, "ASEO"), (58.6, "ENLATADOS")):
        part.box((2.6, .06, .62), (x, -174.95, 3.3), "clad", .01)
        for d in (-1, 1):
            kit.text(part, words, .32, kit.frame((x, -174.95 + d * .035, 3.3), (-d, 0, 0), (0, 0, 1)), "plate", weight=1.5)
            ayuelos.bar(part, (x + d * 1.1, -174.95, 3.6), (x + d * 1.1, -174.95, K + tall), .01, "iron")
    centred(stand(part, "mall_yumbo_hall", 0, 0))
    for n, z in enumerate((166.6, 169.6, 172.6, 177.6, 180.6, 183.6)):
        for m, x in enumerate((52.6, 58.6)):
            if (n, m) == (4, 1):
                continue
            kind = (n + m) % 3
            s.put(f"gondola_{kind}", lambda: gondola(5.6, kind + 1, (.10, .22, .05)[kind]), x, z, 180 * (n % 2), K)
    down = s.put("gondola_1", None, 58.9, 180.0, 0, K)            # one lies on its side
    from mathutils import Matrix
    down.matrix_world = at(58.8, 180.3, 8, K + .46) @ Matrix.Rotation(math.radians(84), 4, "X")
    for n, z in enumerate((166.4, 169.6, 172.4, 178.6, 181.8)):
        s.put("till", till, 45.6, z, 0, K)
        s.put("stool_till", lambda: home.stool("iron", "steel_dk"), 46.2, z - .75, 0, K)
    for z in (167.4, 172.0, 178.4, 183.0):
        s.put("fridge_wall", lambda: fridge_wall(4.4, 2), x1 - .02, z, -90, K)
    for x, z, t in ((49.6, 189.6, 0), (53.0, 189.8, 0), (56.4, 189.4, 8)):
        s.put("fruit", crates_fruit, x, z, t, K)
    for x, z, t in ((43.0, 164.6, 88), (43.0, 165.2, 92), (43.1, 165.9, 86), (48.6, 174.6, 30), (62.6, 175.6, 140), (54.8, 186.2, 200), (43.4, 186, 10)):
        s.put("trolley_b", ayuelos.trolley, x, z, t, K)
    for x, z in ((49.6, 175.8), (55.3, 171.0), (57.2, 182.1), (61.4, 171.2), (47.2, 185.6), (60.0, 188.0), (44.0, 188.8)):
        s.put("carton_b", lambda: open_box(), x, z, 53 * z, K)
    # Who minded a till has stayed, behind the last coolers.
    s.put("mattress_y", lambda: here.sleeping("wool_red", "zocalo_red"), 65.0, 191.6, -90, K)
    s.put("curtain_y", lambda: here.curtain(2.2, 1.9, "canvas", "cover", 4), 64.7, 188.6, 0, K)
    s.put("crate_y", lambda: home.empty_crate("canvas_red"), 63.4, 192.2, 0, K)
    s.lay("candle_y", home.candle, 63.3, 192.2, 0, K + .30)
    s.lay("note_y", lambda: here.sheet_note(("SIGO AQUI", "MARTHA", "CAJA 4"), .52, .42, "canvas", "blue_wood"), x1 - .02, 190.6, -90, K + 1.45)
    for n, (x, z) in enumerate(((48.8, 171.4), (56.6, 175.2), (62.9, 181.8), (44.2, 179.9), (51.6, 184.6), (64.0, 169.2))):
        s.lay("papers_y", lambda: home.papers(random.Random(4), 7, .8), x, z, 57 * n, K + .012)
    lamp(s, 45.6, 172.4, K + .92, 40)
    lamp(s, 63.6, 191.9, K + .30, 26)
    lamp(s, 57.0, 190.2, K + .02, 24)
    light(43.4, 175.1, 2.6, 60)                                   # what comes in at the door
    for x in (50.5, 60.5):                                        # emergency lights that still have some battery
        tag = Part()
        tag.box((.44, .10, .20), (0, -.05, 0), "plate", .01)
        tag.box((.36, .03, .10), (0, -.105, 0), "clad_lt", slot=GLOW)
        s.lay("exit_light", lambda: tag, x, 178.27, 0, 3.0)
        light(x, 179.0, 2.9, 40)


def open_box():
    part = Part()
    for x, y, w, d in ((-.24, 0, .02, .36), (.24, 0, .02, .36), (0, -.17, .48, .02), (0, .17, .48, .02)):
        part.box((w, d, .30), (x, y, .15), "card")
    part.box((.48, .36, .02), (0, 0, .01), "card_dk")
    for s_ in (-1, 1):
        part.box((.20, .36, .015), (s_ * .33, 0, .27), "card", turn=kit.Matrix.Rotation(s_ * .5, 3, "Y"))
    return part


# -- the police post --------------------------------------------------------------------------------
def police(s):
    x0, z0, x1, z1 = POST
    y, part, tall = .20, Part(), 2.88
    way = (147.25, 148.30, 2.05)
    tiles(part, x0, -z1, x1, -z0, y + .003, 1.0, lambda u, v, i, j: ("slab_c", "slab_a")[(i + j) % 2])
    walls = room(part, x0, z0, x1, z1, y, tall, "wall_white", "zocalo_green", "arepa", dict(e=[way]))
    for side, a, b in (("e", 143.7, 146.3), ("n", 151.4, 153.8), ("s", 151.4, 153.8)):      # the windows, with their bars
        walls[side].slab(a, b, .85, 1.95, "glass_lt", .03, 0)
        for k in range(9):
            p = a + (b - a) * k / 8
            walls[side].slab(p - .012, p + .012, .85, 1.95, "iron", .05, .02)
        walls[side].slab(a - .06, b + .06, .78, .85, "stone", .08)
    side = Side(part, "n", way[0], x1, 155.4, y)
    side.panel(x1, 155.4, 0, way[2], "wall_white_dk")
    Side(part, "s", way[1], x1, 155.4, y).panel(x1, 155.4, 0, way[2], "wall_white_dk")
    board(walls["w"], 144.9, 1.70, 2.0, 1.2, ("NOVEDADES", "4 PATRULLAS SALIERON", "1 VOLVIO"), "plank_lt", "ink", .18, "blood")
    walls["n"].words("DIOS Y PATRIA", 152.6, 2.42, .20, "green_wood_dk", .02, 1.4)
    centred(stand(part, "mall_cai_room", 0, 0))
    leaf = here.plain_leaf(1.0, 2.02, "green_wood", "green_wood_dk")
    door(stand(leaf, "door_cai", 155.36, 147.27, -90, y + .01), 88)
    s.put("table_cai", lambda: here.long_table(1.7, .75, "wood_lt"), 151.6, 145.0, 90, y)
    s.put("chair_cai", lambda: home.chair("wood", "plank"), 150.7, 145.0, 90, y)
    s.put("chair_cai", None, 152.7, 144.6, -80, y)
    s.lay("radio_cai", home.radio, 151.6, 144.5, 90, y + .755)
    s.lay("papers_cai", lambda: home.papers(random.Random(8)), 151.6, 145.3, 80, y + .756)
    s.put("locker", lambda: home.wardrobe(colors=("green_wood_dk", "green_wood", "steel"), glass=False), 150.0, 147.2, 90, y)
    s.put("pallet_cai", home.pallet_bed, 151.6, z1 - .02, 180, y)
    s.put("bench_cai", lambda: ayuelos.bench(), 154.6, 143.5, 180, y)
    s.lay("cup_cai", home.cup, 151.3, 145.6, 20, y + .755)
    s.lay("note_cai", lambda: here.sheet_note(("SALIMOS A LAS 5", "ESPERE AQUI"), .56, .34, "paper", "blue_wood"), x0 + .02, 146.4, 90, y + 1.6)
    lamp(s, 151.8, 144.2, y + .755, 26)


# -- the petrol station -------------------------------------------------------------------------------
def petrol(s):
    x0, z0, x1, z1 = FUEL
    part, thick, tall = Part(), .18, 3.4
    way, glass = (25.6, 26.72, 2.15), (27.7, 32.7)
    for side, at, lo, hi in (("s", z0, x0, x1), ("n", z1, x0, x1), ("e", x0, z0, z1), ("w", x1, z0, z1)):      # seen from outside
        wall = Side(part, side, at, lo, hi, K)
        wall.fill(tall, "wall_white", [way] if at == z0 else ())
        wall.slab(lo - .05, hi + .05, 2.72, tall + .1, "bus_red", .06, 0, .02)
        if at == z0:
            wall.slab(glass[0] - .08, glass[1] + .08, .72, 2.38, "iron", .03)
            for k in range(3):
                wall.panel(glass[0] + k * 1.68, glass[0] + 1.62 + k * 1.68, .80, 2.30, ("glass", "glass_lt", "glass")[k], .045)
            wall.wall.planks(*wall.span(27.8, 30.6), .9, 2.1, 5, .07)
            wall.words("TIENDA   ACEITES", 29, 3.08, .30, "plate", .08, 1.5)
        else:
            wall.slab(lo, hi, 0, .5, "zocalo_grey", .02)
    here.lid(part, x0, z0, x1, z1, K + tall + .05, "zocalo_grey")
    frame(part, "n", z0 + .09, way[0], way[1], K, way[2], "iron", .22)
    a, b, c, d = x0 + thick, z0 + thick, x1 - thick, z1 - thick
    tiles(part, a, -d, c, -b + thick, K + .022, 1.0, lambda u, v, i, j: ("wall_white_dk", "zocalo_red")[(i + j) % 2])
    walls = room(part, a, b, c, d, K, 2.75, "wall_white", "wall_white_dk", "zocalo_red", dict(n=[way]))
    walls["n"].slab(*glass, .80, 2.30, "glass_lt", .02)
    walls["e"].words("NO HAY GASOLINA", 205, 2.1, .26, "blood", .02, 1.5)
    walls["w"].words("BATERIAS", 205.6, 2.3, .22, "blue_wood", .02, 1.4)
    centred(stand(part, "mall_fuel_shop", 0, 0))
    door(stand(here.plain_leaf(1.06, 2.08, "glass_lt", "bus_grey"), "door_bomba", 25.62, z0 + .14, 0, K + .01), 88)
    s.put("shop_counter", lambda: home.shop_counter(1.9, colors=("bus_red", "canvas_red", "bus_red_dk", "plate")), 31.6, 205.5, 180 + 90, K)
    s.put("cooler", lambda: home.drinks_fridge(rng=random.Random(2)), 28.6, d, 180, K)
    s.put("cooler", None, 29.5, d, 180, K)
    s.put("rations_s", lambda: here.rationing(21), 26.2, d, 180, K)
    s.put("shelf_oil", lambda: here.rationing(33), a, 204.6, 90, K)
    s.put("gondola_s", lambda: gondola(2.2, 6, .3), 28.6, 204.7, 0, K)
    s.put("pallet_fuel", home.pallet_bed, 32.3, 203.2, 0, K)
    s.put("tyre", tyres, 25.1, 206.9, 0, K)
    s.put("carton_b", None, 33.2, 206.95, 40, K)
    s.lay("note_fuel", lambda: here.sheet_note(("PAPA", "ME FUI EN LA MOTO", "TE ESPERO EN HAYUELOS"), .72, .44, "canvas", "blue_wood"), c - .02, 203.4, -90, K + 1.5)
    lamp(s, 31.35, 205.4, K + .95, 32)


def tyres():
    part = Part()
    for k in range(3):
        part.lathe([(.18, .02), (.30, 0), (.31, .16), (.18, .17), (.18, .02)], 10, (.02 * k, .01 * k, .175 * k), "ink")
    return part


# -- the hardware shop ---------------------------------------------------------------------------------
def pegboard():
    """The tools on their wall: of most of them only the outline is left."""
    part, rng = Part(), random.Random(5)
    part.box((3.6, .03, 1.5), (0, -.015, 1.75), "plank_lt", .004)
    flat = lambda ring, tone, y: part.face([(x, y, z) for x, z in ring], tone)
    for i in range(9):
        x, there = -1.6 + i * .4, rng.random() < .4
        tone, y = (("steel_dk", "wood")[i % 2] if there else "plank_dk"), -.034 if not there else -.05
        z = 1.3 + .5 * (i % 2)
        flat([(x - .025, z), (x + .025, z), (x + .025, z + .42), (x - .025, z + .42)], tone, y)
        flat([(x - .10, z + .40), (x + .10, z + .40), (x + .10, z + .50), (x - .10, z + .50)], "iron_lt" if there else "plank_dk", y - .002)
    return part


def hardware(s):
    x0, z0, x1, z1 = TOOLS
    part, tall = Part(), 2.62
    way = (-1.02, 1.38, 2.45)
    tiles(part, x0 - .28, -z1, x1, -z0, K + .003, 1.0, lambda u, v, i, j: ("stone", "stone_dk", "slab_b")[(i * 2 + j) % 3])
    walls = room(part, x0, z0, x1, z1, K, tall, "wall_ochre", "zocalo_grey", "wood", dict(w=[way]))
    frame(part, "w", x0 - .12, way[0], way[1], K, way[2], "iron", .28)
    edge = Side(part, "e", 173.0, z0, z1, K)                       # its shutter, stopped half way up
    edge.wall.shutter(*edge.span(way[0], way[1]), 2.02, 2.60, .03)
    walls["e"].words("SE FIA MANANA".replace("NANA", "ÑANA"), 1.9, 2.3, .24, "blue_wood", .02, 1.4)
    board(walls["n"], 178.4, 1.9, 1.9, .9, ("SE COMPRA", "ALAMBRE   PUNTILLAS"), "card", "ink", .17)
    centred(stand(part, "mall_tools_room", 0, 0))
    s.put("counter_tools", lambda: home.shop_counter(2.6), 177.9, -.3, -90, K)
    s.put("pegboard", pegboard, x1 - .01, -1.2, -90, K, False)
    for n, x in enumerate((174.8, 177.0)):
        s.put("rations_t", lambda: here.rationing(45), x, z1, 180, K)
    s.put("rations_s", None, 175.0, z0, 0, K)
    for x, z in ((179.7, 2.7), (179.7, 2.2), (179.2, 2.9), (179.75, 2.45)):
        s.put("cement", lambda: home.sack("bus_grey", "stone_dk"), x, z, 31 * z, K if z != 2.45 else K + .42)
    s.put("ladder", ladder, 173.9, 3.3, 90, K, False)
    s.put("pipes", pipes, 179.9, 3.3, 180, K)
    s.put("bucket_t", lambda: home.bucket("wall_blue"), 174.0, -2.5, 0, K)
    s.put("bucket_t", None, 174.25, -2.9, 60, K)
    s.put("carton_b", None, 176.2, 1.4, 70, K)
    s.lay("note_tools", lambda: here.sheet_note(("DON EFRAIN", "ME LLEVE UN MARTILLO", "SE LO DEBO"), .66, .42, "paper", "blue_wood"), x1 - .02, .9, -90, K + 1.5)
    lamp(s, 177.65, -1.0, K + .95, 32)


def ladder():
    part = Part()
    for y in (-.22, .22):
        ayuelos.bar(part, (0, y, 0), (.34, y, 2.4), .025, "yellow")
    for k in range(8):
        t = (k + .6) / 8.4
        ayuelos.bar(part, (.34 * t, -.22, 2.4 * t), (.34 * t, .22, 2.4 * t), .018, "yellow_dk")
    return part


def pipes():
    part, rng = Part(), random.Random(3)
    for k in range(7):
        ayuelos.bar(part, (-.24 + k * .08, -.10 - .05 * (k % 2), 0), (-.20 + k * .07, -.02, 2.0 + rng.uniform(-.3, .4)), .028, ("steel", "adobe_dk", "plate")[k % 3])
    return part


# -- the flats -----------------------------------------------------------------------------------------
def flat(s):
    """The hall of the first block and the flat of those who took their grandmother away."""
    x0, z0, x1, z1 = LOBBY
    part, tall = Part(), 2.55
    way, own = (112.07, 113.93, 2.62), (179.2, 180.12, 2.08)
    tiles(part, 177.1, -z1, x1, -z0, K + .003, 1.0, lambda u, v, i, j: ("wall_white_dk", "slab_c")[(i + j) % 2])
    walls = room(part, x0, z0, x1, z1, K, tall + .15, "wall_white", "zocalo_red", "plate", dict(w=[way], n=[own]))
    for side, z in (("n", way[0]), ("s", way[1])):                    # the thickness of the front
        Side(part, side, z, 177.1, x0, K).panel(177.1, x0, 0, way[2], "wall_white_dk")
    for i in range(4):                                                # letter boxes
        for j in range(3):
            walls["s"].slab(177.9 + i * .34, 178.2 + i * .34, 1.0 + j * .26, 1.22 + j * .26, "steel", .10, 0, .008)
            walls["s"].slab(177.95 + i * .34, 178.15 + i * .34, 1.13 + j * .26, 1.15 + j * .26, "iron", .11, .09)
    board(walls["s"], 180.6, 1.72, 1.5, .95, ("ASAMBLEA", "LA REJA SE CIERRA", "NADIE ENTRA"), "plank_lt", "ink", .15, "blood")
    walls["n"].words("101", 179.66, 2.40, .20, "blue_wood", .02, 1.5)
    for k in range(7):                                                # the stairs, and what has been thrown down them
        part.box((.30, 1.5, .18), (181.7 + k * .29, -114.0, K + .09 + k * .18), "stone")
        part.box((.30, 1.5, .02), (181.7 + k * .29, -114.0, K + .19 + k * .18), "slab_c")
    part.box((2.1, .10, 2.6), (182.6, -113.2, K + 1.3), "wall_white")
    walls["n"].words("EL ASCENSOR NO SIRVE", 182.0, 1.75, .13, "blood", .02, 1.4)
    # The flat: living room, kitchen and one bedroom, one after the other along the street side.
    a, b, c, d = HOME
    k0, k1 = 181.9, 184.7
    tiles(part, a, -LOBBY[1], k0, -b, K + .003, 1.0, lambda u, v, i, j: ("plank", "plank_lt")[(i + j) % 2])
    tiles(part, k0, -d, k1, -b, K + .003, .7, lambda u, v, i, j: ("wall_white_dk", "slab_b")[(i + j) % 2])
    tiles(part, k1, -d, c, -b, K + .003, 1.0, lambda u, v, i, j: ("plank_dk", "plank")[(i + j) % 2])
    arch, leaf = (108.9, 110.5, 2.3), (109.5, 110.42, 2.06)
    living = room(part, a, b, k0 - .06, d, K, tall, "wall_ochre", None, "wood", dict(s=[own], e=[arch]))
    cooking = room(part, k0 + .06, b, k1 - .06, d, K, tall, "wall_white", "wall_green", "plate", dict(w=[arch], e=[leaf]))
    sleeping = room(part, k1 + .06, b, c, d, K, tall, "wall_white", "rosado", "plate", dict(w=[leaf]))
    frame(part, "e", k0, arch[0], arch[1], K, arch[2], "wood", .16)
    frame(part, "e", k1, leaf[0], leaf[1], K, leaf[2], "wood", .16)
    frame(part, "n", 111.1, own[0], own[1], K, own[2], "wood", .24)
    living["w"].slab(107.4, 108.9, .95, 2.15, "glass_lt", .02)        # the window to the yard
    for p in (107.35, 108.15, 108.95):
        living["w"].slab(p - .03, p + .03, .92, 2.18, "wall_white", .04)
    tiles(part, 174.3, -121.4, 177.1, -111.6, K + .012, 1.1, lambda u, v, i, j: ("slab_c", "slab_a", "slab_b")[(i + 2 * j) % 3])      # the path from the gate
    centred(stand(part, "mall_flat_101", 0, 0))
    door(stand(entrance(1), "door_torre_l", 177.2, 112.09, -90, K + .01), -88)
    door(stand(entrance(-1), "door_torre_r", 177.2, 113.91, -90, K + .01), 88)
    door(stand(here.plain_leaf(.88, 2.02, "wood", "wood_dk"), "door_101", 179.22, 111.18, 0, K + .01), 88)
    door(stand(here.plain_leaf(.88, 2.0), "door_101_alcoba", k1 - .06, 109.52, -90, K + .01), -88)
    s.put("wardrobe_down", lambda: home.fallen(home.wardrobe(), "Y", 90), 182.6, 114.4, 0, K + .75, False)
    s.put("carton_b", None, 181.2, 113.7, 20, K)
    s.put("plant_pot", lambda: ayuelos.planter(1, .5), 177.9, 111.7, 0, K)
    # Living room: the table is still laid for four.
    s.put("sofa", sofa, 178.6, b + .02, 0, K)
    s.lay("rug_101", lambda: rug(2.4, 1.6, "zocalo_red", "canvas"), 178.8, 108.3, 0, K + .008)
    s.put("table_101", lambda: home.table(1.2, .8, .74, "wood_lt", "wood"), 180.7, 107.5, 0, K)
    for x, z, t in ((180.7, 106.98, 180), (180.4, 108.15, 0), (181.0, 108.2, 12)):
        s.put("chair_101", lambda: home.chair("wood", "plank"), x, z, t, K)
    for x, z in ((180.4, 107.25), (181.0, 107.3), (180.45, 107.75), (181.0, 107.72)):
        s.lay("dish_101", home.dish, x, z, 0, K + .74)
    s.put("tv_101", home.television, 177.75, 110.6, 125, K)
    s.lay("note_101", lambda: here.sheet_note(("SE LLEVARON", "A LA ABUELA", "SOLO TENIA TOS"), .52, .44, "canvas", "blue_wood"), k0 - .08, 107.7, -90, K + 1.55)
    # Kitchen.
    s.put("stove_101", home.stove, 183.2, b + .02, 0, K)
    s.put("fridge_101", home.fridge, 184.25, b + .02, 0, K)
    s.put("counter_101", lambda: home.counter(1.1), 182.55, b + .02, 0, K)
    s.lay("pot_101", lambda: home.pot(), 183.2, b + .32, 0, K + .89)
    s.put("gas_101", home.gas_cylinder, 182.2, 108.2, 0, K)
    s.put("shelf_101", lambda: here.rationing(61), 183.4, d, 180, K)
    # Bedroom of the grandmother: her bed made, her stick, the medicines she did not take along.
    s.put("bed_101", lambda: home.bed(), 186.9, b + .02, 0, K)
    s.put("night_101", home.night_table, 185.6, b + .02, 0, K)
    s.put("wardrobe_101", home.wardrobe, 186.6, d - .02, 180, K)
    s.lay("crutch_101", lambda: stick(), 187.8, 108.6, -90, K)
    s.lay("mirror_101", home.mirror, c - .01, 109.6, -90, K + 1.6).matrix_world = upright(c - .02, 109.6, -90, K + 1.55)
    s.lay("drawing_101", lambda: home.drawing(1), 185.2, 108.0, 90, K + 1.5).matrix_world = upright(184.78, 108.0, 90, K + 1.5)
    lamp(s, 180.75, 107.5, K + .74, 26)
    lamp(s, 185.6, b + .22, K + .62, 20)
    lamp(s, 182.5, b + .25, K + .90, 13)
    light(178.4, 113, 2.0, 24)


def entrance(side):
    """A leaf of glass in iron. Its hinge is at the origin and it reaches to +x or -x."""
    part = Part()
    at_ = lambda x: x * side
    for x, w in ((.03, .06), (.87, .06)):
        part.box((w, .05, 2.55), (at_(x), 0, 1.275), "iron")
    for v in (.04, .95, 2.51):
        part.box((.90, .05, .08), (at_(.45), 0, v), "iron")
    part.box((.80, .015, .86), (at_(.45), 0, .50), "zocalo_red")
    part.box((.80, .012, 1.48), (at_(.45), 0, 1.73), "glass_lt")
    part.box((.03, .10, .30), (at_(.80), 0, 1.15), "chrome")
    return part


def sofa():
    part = Part()
    part.box((1.9, .80, .30), (0, -.42, .25), "zocalo_green", .03)
    part.box((1.9, .20, .80), (0, -.10, .50), "zocalo_green", .04)
    for d in (-1, 1):
        part.box((.18, .80, .58), (d * .90, -.42, .36), "wall_green_dk", .04)
        part.box((.76, .56, .14), (d * .40, -.46, .46), "wall_green", .04)
    return part


def stick():
    part = Part()
    ayuelos.bar(part, (0, -.22, 0), (0, -.03, .88), .014, "wood_dk")
    ayuelos.bar(part, (-.06, -.03, .89), (.06, -.03, .89), .018, "wood")
    return part


# -- Calle 22: the back of the mall, and those who queued there --------------------------------------------
BACK = -33.0                                 # the wall along it, from x 69.3 to 144.7


def service(s):
    part = Part()
    wall = Side(part, "s", BACK, 69.3, 144.7, K)
    for n, x in enumerate((81.0, 86.4, 91.8)):                        # where lorries were unloaded
        wall.slab(x - 1.85, x + 1.85, 0, 3.75, "stone_lt", .10)
        wall.wall.shutter(*wall.span(x - 1.6, x + 1.6), .9, 3.5, .10)
        wall.slab(x - 1.6, x + 1.6, 0, .9, "stone_dk", .30)
        for d in (-1.25, 1.25):
            for k in range(4):
                wall.slab(x + d - .16, x + d + .16, .10 + k * .19, .29 + k * .19, ("yellow", "ink")[k % 2], .42, .28)
        wall.slab(x - .42, x + .42, 3.95, 4.65, "yellow", .06)
        wall.words(str(n + 1), x, 4.3, .46, "ink", .07, 1.6)
    wall.slab(78.6, 94.2, 4.95, 5.12, "bus_grey", 1.9)                # the roof over them
    wall.slab(78.6, 94.2, 4.80, 5.16, "zocalo_red", 1.94, 1.88)
    wall.words("CARGA Y DESCARGA", 86.4, 5.75, .62, "plate", .04, 1.5)
    wall.wall.planks(*wall.span(85.0, 87.8), 1.0, 3.2, 14, .14)
    wall.slab(74.9, 76.3, 0, 2.35, "stone_lt", .08)                   # the way in of those who worked here, welded
    wall.slab(75.05, 76.15, .03, 2.22, "steel_dk", .10)
    for v in (.55, 1.15, 1.75):
        wall.slab(74.8, 76.4, v, v + .10, "iron", .14)
    wall.words("PERSONAL", 75.6, 2.62, .24, "plate", .04, 1.4)
    for x in (72.0, 97.6, 100.4):                                     # louvres and a cabinet of the electricity
        wall.slab(x - .9, x + .9, 2.6, 3.7, "steel_dk", .05)
        for k in range(6):
            wall.slab(x - .84, x + .84, 2.67 + k * .17, 2.77 + k * .17, "steel", .10, .02)
    wall.slab(70.4, 71.6, 0, 1.7, "bus_grey", .45)
    wall.slab(70.46, 71.54, .12, 1.62, "steel", .47, .44)
    wall.words("PELIGRO", 71.0, 1.35, .15, "blood", .48, 1.4)
    wall.words("NO NOS DEJEN AFUERA", 125.2, 2.1, .50, "plate", .03, 1.6)
    wall.words("LLEVAMOS 3 DIAS", 117.8, 1.25, .26, "yellow", .03, 1.5)
    for k in range(3):                                                # days of the queue, counted
        wall.slab(121.2 + k * .16, 121.25 + k * .16, 1.05, 1.42, "yellow", .03)
    centred(stand(part, "mall_service", 0, 0))
    from bpy import data
    old = data.objects
    for n, (x, z) in enumerate(((54.6, -30.4), (62.4, -31.0), (105.8, -36.6), (121.0, -36.4), (139.6, -36.4))):
        again(old[f"solid_tree_slim_{n % 4}"], f"solid_tree_slim_c{n}", x, z, n * 77, K)
    again(old["solid_wall_colour"], "solid_wall_colour_c", 0, 0).matrix_world = at(60.2, -22.95, 180, K) @ at(-15.5, 84, -90, K - .03).inverted() @ old["solid_wall_colour"].matrix_world
    for n, (x, z, turn) in enumerate(((58.4, -26.6, 180), (113.8, -34.0, 180))):
        again(old["solid_bench_0"], f"solid_bench_c{n}", x, z, turn, K)
    again(old["solid_stall_0"], "solid_stall_c", 65.6, -34.4, 180, K)
    for n, (x, z, turn) in enumerate(((102.8, -35.4, 0), (110.4, -35.6, 14), (112.5, -35.2, -8), (128.0, -34.6, 82))):
        again(old["solid_jersey_0"], f"solid_jersey_c{n}", x, z, turn, K)
    for x, z, t in ((96.0, -34.2, 180), (98.6, -34.1, 176)):
        s.put("dumpster", dumpster, x, z, t, K)
    for n, (x, z) in enumerate(((94.6, -33.8), (100.4, -34.0), (101.0, -34.7), (99.9, -35.0), (70.2, -34.0), (133.6, -33.8), (134.3, -34.2))):
        s.put("bag_c", lambda: home.bag(3), x, z, n * 60, K)
    for n, (x, z, y) in enumerate(((78.2, -34.2, 0), (78.25, -34.15, .15), (78.15, -34.2, .30), (83.7, -34.6, 0))):
        s.put("pallet_c", pallet, x, z, n * 5, K + y)
    s.put("suitcase_c", lambda: ayuelos.suitcase("canvas_red"), 116.6, -33.9, 200, K)
    s.put("suitcase_d", lambda: ayuelos.suitcase("wall_blue", True), 118.2, -34.6, 30, K)
    s.put("suitcase_c", None, 130.4, -34.0, 170, K)
    s.put("drum_c", ayuelos.drum, 123.6, -34.4, 0, K)
    for x, z in ((122.6, -34.0), (124.5, -33.9), (77.2, -35.0), (90.0, -34.9), (131.6, -34.6)):
        s.put("carton_b", None, x, z, 41 * x, K)
    sheet = ayuelos.bedsheet("HAY NIÑOS", 5.0, 1.7, .8)
    stand(sheet, "paper_sheet_c", 107.4, BACK - .02, 180, 4.0)
    stand(bogota.notice(("REFUGIO", "POR LA CALLE 20"), 2.0, .95, "card", "ink", .20), "solid_pole_notice_c", 137.2, -36.6, 180, K)
    stand(bogota.notice(("LA FILA", "EMPIEZA AQUI"), 1.5, .8, "card_dk", "ink", .18), "solid_pole_notice_d", 71.4, -36.9, 180, K)


def dumpster():
    part = Part()
    part.loft([[(-.85, -.5, .16), (.85, -.5, .16), (.85, .5, .16), (-.85, .5, .16)], [(-1.0, -.62, 1.22), (1.0, -.62, 1.22), (1.0, .62, 1.22), (-1.0, .62, 1.22)]], "zocalo_green")
    part.box((2.08, 1.32, .06), (0, 0, 1.25), "wall_green_dk", .01)
    part.box((.98, .74, .05), (-.5, -.34, 1.42), "iron", .01, turn=kit.Matrix.Rotation(-.35, 3, "X"))
    part.box((.98, 1.30, .05), (.52, 0, 1.31), "iron", .01)
    for x in (-.7, .7):
        for y in (-.4, .4):
            part.box((.08, .16, .16), (x, y, .08), "ink", .02)
    return part


def pallet():
    part = Part()
    for x in (-.52, 0, .52):
        part.box((.09, .98, .09), (x, 0, .045), "plank_dk")
    for k in range(6):
        part.box((1.18, .12, .022), (0, -.43 + k * .172, .10), ("plank_lt", "plank")[k % 2])
    return part
