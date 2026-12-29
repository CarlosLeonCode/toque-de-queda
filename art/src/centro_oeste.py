"""The west of El Centro: the square of San Victorino, the Carrera Décima and Carrera 9.

After photos taken on the spot (kept by the author) and the
city's cadastre: the pale grid on the corner of the Jiménez, the black block with its frame of
stone, the tower of the courts over its white box and the painted wall beside it, the row of
towers north of the square, the blind wall of brick and the curved row of shops at its foot,
the cream houses with rounded balconies of Carrera 9. Metres of the plan as in centro_real.py.
What is painted, written or sold is our own.
"""
import math
import random

from mathutils import Matrix, Vector

import centro
import kit
from ayuelos import Z, bar, rail, tiles
from centro import FIRST, HIGH, KERB, OPEN, STYLES, TRADE, Front, Stairs, building, counter, doorway, goods, hanger, layers, pane, rack, room, row, show_window, shut_shop
from centro_real import DARK, ashlar, box, graffiti, grime, mass, panes, papers, roof, shops, skin
from kit import GLASS, GLOW, Part

V = Vector
EAST, WEST = -59.0, -89.0                                                # the fronts of the Décima
STYLES.update(
    slab_ochre=dict(wall="wall_ochre_dk", dark="wood", trim="cream_dk", kind="ribbon"),
    slab_brown=dict(wall="brick_old_dk", dark="wood_dk", trim="cream_dk", kind="ribbon"),
    cream=dict(wall="cream", dark="cream_dk", trim="canvas", kind="bays"),
    frame=dict(wall="cream", dark="cream_dk", trim="cream_dk", kind="grid", fill="zocalo_green"),
    pale=dict(wall="cover", dark="cover_dk", trim="cream", kind="bays"),
    dark=dict(wall="zocalo_grey", dark="ink", trim="cover_dk", kind="ribbon"),
)

# Rooms of its own, and where those of centro.py stand here: dx, dz, and whether they are
# turned round.
OPEN.update(
    taller=((-49.5, 66.65, -38.25, 73.75), 3.0, [("W", 69.35, 70.45, 0, 2.2), ("E", 68.1, 69.3, 0, 2.2), ("E", 70.1, 73.0, .8, 2.4)]),
    trastienda=((-95.95, 79.4, -89.25, 88.2), 3.0, [("W", 83.65, 84.75, 0, 2.2), ("E", 85.6, 86.8, 0, 2.2)]),
)
PLACE = dict(corrientazo=(-74.0, 94.95, 0), cocina=(-74.0, 94.95, 0), morrales=(-55.0, 102.55, 0), ferreteria=(-57.0, 70.6, 0), bodega=(-57.0, 70.6, 0), drogueria=(-113.0, 72.6, 1), taller=(0, 0, 0), trastienda=(0, 0, 0), pasaje=(-30.0, 99.0, 0))
BACK = [("W", -12.15, -11.05, 0, 2.2)]                                    # the chemist's door to the room behind
FLIP = dict(N="S", S="N", E="W", W="E")


def space(name):
    dx, dz, turned = PLACE[name]
    return Matrix.Translation((dx, -dz, 0)) @ Matrix.Rotation(math.pi * turned, 4, "Z")


def outs(name, side):
    """The openings of a room on one side, along the plan's axis: (from, to, low, high)."""
    dx, dz, turned = PLACE[name]
    found = []
    for s, a, b, low, high in OPEN[name][2]:
        d = dx if s in "NS" else dz
        if (FLIP[s] if turned else s) == side:
            found.append((*((d - b, d - a) if turned else (a + d, b + d)), KERB + low, KERB + high))
    return found


def front(w, name, side, words, color, ink, a, b, planks=.45, frame="iron_lt", sign=(2.86, FIRST + .12)):
    """The front of a shop that one can enter: its frames, some boards, its sign."""
    for k, (c, d, low, high) in enumerate(outs(name, side)):
        hole = (*sorted((w.to(c), w.to(d))), low, high)
        if low < KERB + .1:
            doorway(w, hole, frame)
        else:
            show_window(w, hole, k + 3, frame, planks if k % 2 else 0)
    if words:
        w.board(words, *sorted((w.to(a), w.to(b))), *sign, color, ink, .30)


def stretch(w, a, b):
    return sorted((w.to(a), w.to(b)))


# -- the corner of the Jiménez --------------------------------------------------------------------------
NORTH_CORNER = [(-30, 21.5), (-42, 34), (-50, 39.5), (-59, 42), (-59, 10), (-30, 10)]


def north_corner():
    """The pale block of seven floors that turns from the Jiménez into the Décima, and the
    tall slab beside it."""
    p = Part()
    roof(p, NORTH_CORNER, 21.6)
    for k, (a, b) in enumerate(((NORTH_CORNER[1], NORTH_CORNER[0]), (NORTH_CORNER[2], NORTH_CORNER[1]), (NORTH_CORNER[3], NORTH_CORNER[2]), (NORTH_CORNER[4], NORTH_CORNER[3]))):
        w = Front(p, a, b)
        w.panel(0, w.long, FIRST, 21.6, "cover")
        shops(w, 0, w.long, max(2, round(w.long / 4.0)), 301 + k)
        cols = max(3, round(w.long / 2.4))
        for r in range(6):                                              # the grid: ledges and fins of concrete, two panes in each
            v = 4.35 + 2.85 * r
            w.case(0, w.long, v - .18, v + .02, 0, .30, "cream")
            w.panel(.1, w.long - .1, v + .82, v + 2.42, "seat_dk", .012)
            w.panel(.1, w.long - .1, v + .10, v + .80, ("cover_dk", "cream_dk")[r % 2], .012)
        rng = random.Random(310 + k)
        for i in range(cols + 1):
            u = min(max(w.long * i / cols, .12), w.long - .12)
            w.case(u - .10, u + .10, 4.2, 21.3, 0, .34, "cream")
        for _ in range(cols * 2):
            i, r = rng.randrange(cols), rng.randrange(6)
            u, v = w.long * i / cols + .14, 4.35 + 2.85 * r
            w.panel(u, u + w.long / cols * rng.choice((.42, .9)), v + .84, v + 2.40, rng.choice(("glass", "curtain", "bus_grey", "inside")), .020)
        w.slab(-.1, w.long + .1, 21.2, 22.1, "cream", .5, -.2)
        w.slab(0, w.long, FIRST - .10, FIRST + .16, "cream", 1.1, 0, .03)
        grime(w, .5, w.long - .5, 5, 20.6, 320 + k, "cover_dk", 3.0, .36)
    layers(Front(p, NORTH_CORNER[4], NORTH_CORNER[3]), 12, 40, 331, 3.6)
    layers(Front(p, NORTH_CORNER[1], NORTH_CORNER[0]), -41, -31, 332, 3.8)
    tall = mass(p, box(-59, -20, -34, 10), 0, 37, "cream")
    w = tall["W"]
    shops(w, 0, w.long, 7, 333)
    skin(w, .2, w.long - .2, 4.6, 36, 12, 10, "seat_dk", "cover_dk", "cream", .36, .22, .34, "cream_dk", 334, ("glass", "bus_grey", "curtain"), 1, .10)
    panes(tall["S"], .8, tall["S"].long - .8, 22.2, 36.4, 7, 5, 1.4, 1.6, .8, "cover_dk", 335)
    w.slab(0, w.long, FIRST - .05, FIRST + .6, "cream_dk", .9, 0, .03)
    layers(w, -18, 9, 336, 4.4)
    far = building(p, box(-59, -44, -34, -20), 9, "brick", {"W": dict(shops=[(-43.8, -20.2, 6)]), "S": {}, "N": {}, "E": None}, seed=337)
    layers(far["W"], -42, -22, 338, 5.0)
    return p


# -- between the Décima and Carrera 9 --------------------------------------------------------------------
BLACK = (-59, 57, -38, 74)


def black_block():
    """Six floors of dark frames and thin posts of stone, a floor of glass under them, shops
    below; at its back the brick workshops of Carrera 9."""
    p = Part()
    x0, z0, x1, z1 = BLACK
    back, low = -45.4, 9.6
    dark = mass(p, box(x0, z0, back, z1), 0, 30, "ink", skip=("E", "W", "N"))
    dark["S"].panel(0, dark["S"].long, 7, 30, "stone_dk", .01)
    e = Front(p, (back, z1), (back, z0))
    e.panel(0, e.long, low, 30, "stone_dk")
    panes(e, 1, e.long - 1, low + .6, 29, 5, 6, 1.5, 1.5, .9, "stone", 341)
    for a, b, side in (((x0, z0), (x0, z1), "W"), ((back, z0), (x0, z0), "N")):
        w = Front(p, a, b)
        holes = [h for n in ("morrales", "cocina") for h in outs(n, side)]
        w.pierced(0, w.long, 0, FIRST, [(*stretch(w, h[0], h[1]), h[2], h[3]) for h in holes], "iron")
        w.panel(0, w.long, FIRST, 30, "ink")
        u0, u1 = (1.1, w.long - .15)
        # A floor of offices with lettered glass, the dark canopy over it.
        w.panel(u0, u1, FIRST + .25, 5.35, "seat_dk", .012)
        for i in range(round((u1 - u0) / 1.9) + 1):
            u = u0 + (u1 - u0) * i / round((u1 - u0) / 1.9)
            w.case(max(u0, u - .05), min(u1, u + .05), FIRST + .25, 5.4, 0, .07, "iron_lt")
        for i, c in ((1, "yellow"), (3, "plate"), (4, "yellow_lt"), (6, "bus_grey")):
            w.panel(u0 + 1.9 * i + .3, u0 + 1.9 * i + 1.3, FIRST + .5, FIRST + 1.35, c, .02)
        w.slab(-.05, w.long, 5.4, 6.0, "ink", 1.15, 0, .03)
        cols, rows, high = round((u1 - u0) / 1.32), 8, (29.4 - 6.0) / 8
        rng = random.Random(342)
        w.panel(u0, u1, 6.0, 29.4, "seat_dk", .010)
        for r in range(rows):
            v = 6.0 + high * r
            for i in range(cols):
                a_, b_ = u0 + (u1 - u0) * i / cols, u0 + (u1 - u0) * (i + 1) / cols
                up = .30 if (i + r) % 2 else 0
                w.panel(a_, b_, v + .1 + up, v + 1.0 + up, "ink", .05)
                if rng.random() < .5:
                    w.panel(a_ + .1, b_ - .1, v + 1.0 + up, v + 1.0 + up + rng.uniform(.6, 1.7), rng.choice(("curtain", "bus_grey", "glass", "cream_dk")), .02)
        for i in range(cols + 1):
            u = min(max(u0 + (u1 - u0) * i / cols, u0 + .08), u1 - .08)
            w.case(u - .08, u + .08, 6.0, 29.4, 0, .34, "cover_dk")
        w.slab(0, w.long, 29.4, 30.3, "ink", .4, -.2)
        # Its end of pale stone.
        w.slab(0, 1.1, 0, 30.3, "cream", .42, 0, .02)
        ashlar(w, 0, 1.1, .4, 30, ("cream_dk", "cover"), 343, .5, .6, .425, (.5, 1.0))
    w = Front(p, (x0, z0), (x0, z1))
    shops(w, *stretch(w, z0 + 1.2, 65.0), 2, 344, True)
    front(w, "morrales", "W", "MORRALES", "orange", "plate", 65.2, 73.9, frame="iron")
    w.flag("REMATE", w.to(65.2), 4.5, "yellow", "ink", 1.5, .7)
    w = Front(p, (back, z0), (x0, z0))
    shops(w, *stretch(w, x0 + 1.2, -52.9), 2, 345, True)
    shops(w, *stretch(w, -50.7, back), 2, 346, True)
    front(w, "cocina", "N", "", "ink", "plate", 0, 0, frame="iron")
    w.board("16-04", *stretch(w, -52.5, -51.1), 2.75, 3.15, "wall_blue_dk", "plate", .10)
    # The workshops: three floors of brick with long windows of small panes.
    shed = [("N", (x1, z0), (back, z0)), ("E", (x1, z1), (x1, z0))]
    roof(p, box(back, z0, x1, z1), low, "zocalo_grey")
    for side, a, b in shed:
        w = Front(p, a, b)
        holes = [h for n in ("corrientazo", "taller") for h in outs(n, side)]
        w.pierced(0, w.long, 0, FIRST, [(*stretch(w, h[0], h[1]), h[2], h[3]) for h in holes], "brick_old")
        w.panel(0, w.long, FIRST, low, "brick_old")
        ashlar(w, 0, w.long, 0.3, low, ("brick_old_dk", "tile_d", "via"), 347, .30, .34, .006, (.4, 1.1))
        for v, tall in ((FIRST + .75, 1.75), (FIRST + 3.55, 1.45)):
            n = max(1, round(w.long / 4.4))
            for i in range(n):
                c, d = w.long * i / n + .3, w.long * (i + 1) / n - .3
                w.panel(c, d, v, v + tall, "seat_dk", .012)
                for k in range(6):
                    if (k * 7 + i + round(v)) % 5 < 2:
                        w.panel(c + (d - c) * k / 6, c + (d - c) * (k + 1) / 6, v + tall / 2 * (k % 2), v + tall / 2 * (1 + k % 2), ("glass", "bus_grey", "cream_dk")[k % 3], .016)
                for k in range(7):
                    u = c + (d - c) * k / 6
                    w.panel(u - .025, u + .025, v, v + tall, "iron", .024)
                for q in (0, .5, 1):
                    w.panel(c, d, v + tall * q - .03, v + tall * q + .03, "iron", .026)
                w.case(c - .1, d + .1, v - .16, v - .03, 0, .12, "stone")
                if i % 2:                                                # a blue leaf hangs open
                    w.slab(d + .02, d + .06, v, v + tall, "blue_wood", .55)
        w.slab(-.1, w.long + .1, low - .1, low + .35, "wall_ochre_dk", .45, -.2, .03)
        grime(w, .4, w.long - .4, FIRST, low - .2, 348, "brick_old_dk", 2.4, .03)
    w = Front(p, (x1, z1), (x1, z0))
    front(w, "corrientazo", "E", "CORRIENTAZO", "yellow_lt", "bus_red", 57.2, 66.4, 0, "wood")
    front(w, "taller", "E", "TALLER", "wall_blue_dk", "yellow_lt", 66.9, 73.6, 0, "iron")
    w.awning(*stretch(w, 58.0, 62.0), 2.82, 1.3, ("bus_red", "canvas"), .4)
    w.flag("ALMUERZOS", w.to(64.6), 4.4, "bus_red", "yellow_lt", 1.7, .7)
    n = Front(p, (x1, z0), (back, z0))
    shops(n, .1, n.long - .1, 2, 349)
    return p


def south_block():
    """Past the passage: a brown slab of nine storeys towards the Décima, a cream one of ten
    towards Carrera 9, and the ironmonger's that runs through both."""
    p = Part()
    walls = building(p, box(-59, 83, -48, 96), 9, "slab_ochre", {"W": dict(holes=outs("ferreteria", "W"), shops=[(92.9, 95.9, 1)]), "N": {}, "S": {}, "E": None}, seed=351)
    w = walls["W"]
    front(w, "ferreteria", "W", "FERRETERIA", "blue_wood", "yellow_lt", 83.1, 92.8)
    w.flag("RADIOS", w.to(84.0), 4.5, "yellow", "ink", 1.7, .8)
    w.flag("CABLES", w.to(92.4), 5.5, "bus_red", "plate", 1.7, .8)
    grime(w, .5, w.long - .5, 5, 26, 352, "wood", 2.4, .2)
    walls = building(p, box(-48, 83, -38, 96), 10, "cream", {"E": dict(holes=outs("bodega", "E"), shops=[(83.1, 88.6, 2), (90.9, 95.9, 2)]), "N": {}, "S": {}, "W": None}, seed=353)
    e = walls["E"]
    front(e, "bodega", "E", "", "ink", "plate", 0, 0)
    e.board("CARGUE", *stretch(e, 88.8, 90.8), 2.6, 3.1, "yellow", "ink", .14)
    layers(e, 84, 95.5, 354, 3.0)
    grime(e, .5, e.long - .5, 4, 28, 355, "cream_dk", 2.2, .03)
    building(p, box(-59, 96, -38, 118), 11, "slab_brown", {"W": dict(shops=[(96.1, 117.9, 6)]), "E": dict(shops=[(96.1, 117.9, 6)]), "N": {}, "S": None}, seed=356)
    # The walls that show over the roof of the passage.
    s = Front(p, (-59, 83), (-38, 83))
    for a, b in ((-58, -53), (-47, -40)):
        graffiti(s, *stretch(s, a, b), 7.6, 9.6, 357, ("ZAPE", "NEA"), .05)
    return p


# -- Carrera 9, its east side ---------------------------------------------------------------------------
NINE = -30.0                                                              # that front
HOUSE = (NINE, 57.5, -15.5, 71.5)                                         # the house with a flat
STAIRS = Stairs(6.9, (1.5, 2.65), (.25, 1.4), (1.58, 2.57), 2)
FLAT_AT, FLAT_WIDE = 59.2, 8.05


def rounded(p, w, u, v, wide=2.6, out=.9, color="cream"):
    """A balcony with round ends, as they were built in the forties."""
    ring = [(u - wide / 2, 0)] + [(u - wide / 2 + out * .7 * (1 - math.cos(a)), out * math.sin(a)) for a in (math.pi * k / 8 for k in range(1, 5))] + [(u + wide / 2 - out * .7 * (1 - math.cos(a)), out * math.sin(a)) for a in (math.pi * k / 8 for k in range(4, 0, -1))] + [(u + wide / 2, 0)]
    for (a, c), (b, d) in zip(ring, ring[1:]):
        p.face([w.at(a, v - .15, c), w.at(b, v - .15, d), w.at(b, v + .75, d), w.at(a, v + .75, c)], color)
        p.face([w.at(b, v + .75, d * .9), w.at(a, v + .75, c * .9), w.at(a, v, c * .9), w.at(b, v, d * .9)][::-1], "cream_dk")
    p.face([w.at(a, v - .15, c) for a, c in ring[::-1]], "cream_dk")
    p.face([w.at(a, v + .02, c * .9) for a, c in ring], "stone")
    for (a, c), (b, d) in zip(ring, ring[1:]):
        bar(p, w.at(a, v + 1.0, c), w.at(b, v + 1.0, d), .025, "iron")
    for a, c in ring[1:-1:2]:
        bar(p, w.at(a, v + .75, c), w.at(a, v + 1.0, c), .02, "iron")


def nine_corner(p):
    """Its first house, where the Jiménez comes down to the corner: the long windows of it turn
    with the avenue."""
    north = Front(p, (-15.5, 46.5), (-30, 57.5))                         # where the Jiménez comes down to the corner
    mass(p, [(-15.5, 46.5), (-30, 57.5), (-15.5, 57.5)], 0, 14.6, "cream", skip=("N", "W"))
    north.panel(0, north.long, 0, 14.6, "cream")
    shops(north, 0, north.long, 5, 364)
    for k in range(3):
        v = FIRST + HIGH * k
        north.panel(.4, north.long - .4, v + .9, v + 2.3, "seat_dk", .012)
        for i in range(13):
            u = .4 + (north.long - .8) * i / 12
            north.panel(u - .03, u + .03, v + .9, v + 2.3, "iron", .02)
        north.case(0, north.long, v + 2.35, v + 2.5, 0, .5, "cream_dk")
    for k in range(2):
        rounded(p, north, north.long - 3.0, FIRST + HIGH * (k + 1) + .1, 3.4, 1.0)
    north.slab(-.1, north.long + .1, 14.2, 15.0, "cream_dk", .3, -.2)
    grime(north, .5, north.long - .5, 4, 14, 365, "cream_dk", 1.8, .03)
    layers(north, -29, -17, 366, 3.6)


def nine_east():
    """Cream houses of four floors with rounded balconies and iron windows, one after the
    other as far as one sees."""
    p = Part()
    x0, z0, x1, z1 = HOUSE
    s, hole = STAIRS, (FLAT_AT, FLAT_AT + FLAT_WIDE, FIRST - .09, FIRST + 2.79)
    door = (FLAT_AT + s.entry[0], FLAT_AT + s.entry[1], 0, KERB + 2.2)
    walls = building(p, box(*HOUSE), 4, "cream", {"W": dict(holes=[hole, door], shops=[(z0 + .1, FLAT_AT + s.entry[0] - .4, 1), (FLAT_AT + s.entry[1] + .4, z1 - .1, 3)]), "N": dict(shops=[(-29.8, -15.6, 4)]), "S": {}, "E": None}, seed=361)
    w = walls["W"]
    a, b = stretch(w, door[0], door[1])
    for c, d in ((a - .28, a), (b, b + .28)):
        w.slab(c, d, 0, KERB + 2.5, "stone_lt", .14, 0, .02)
    w.slab(a - .34, b + .34, KERB + 2.2, KERB + 2.62, "stone_lt", .22, 0, .02)
    w.board("15-28", a, b, KERB + 2.72, KERB + 3.15, "wall_blue_dk", "plate", .06)
    for k in (1, 2):
        for u in (2.4, 11.6) if k == 1 else (2.4, 7.0, 11.6):
            rounded(p, w, u, FIRST + HIGH * k + .15)
    w.slab(0, w.long, FIRST - .16, FIRST + .05, "cream_dk", .7, 0, .03)
    grime(w, .4, w.long - .4, FIRST + 3, 12.4, 362, "cream_dk", 1.6, .04)
    layers(walls["N"], -29, -16.5, 363, 3.4, pillars=False)
    nine_corner(p)
    for n, (a, b, storeys, style) in enumerate(((71.5, 84, 5, "cream"), (84, 96, 7, "concrete"), (96, 118, 4, "rose"))):
        walls = building(p, box(NINE, a, -15.5, b), storeys, style, {"W": dict(shops=[(a + .1, b - .1, 4)]), "N": {}, "S": {}, "E": None}, seed=367 + n)
        w = walls["W"]
        if style == "cream":
            for k in (1, 2, 3):
                for u in (3.2, 9.2):
                    rounded(p, w, u, FIRST + HIGH * k + .15)
        layers(w, a + .8, b - .8, 370 + n, 3.0, pillars=n != 2)
        grime(w, .4, w.long - .4, 4, 12, 374 + n, "cream_dk" if style == "cream" else "stone_dk", 1.8, .04)
        papers(w, 1, w.long - 1, .7, 1.8, 6, 377 + n, .09)
    return p


# -- the west side of the Décima ------------------------------------------------------------------------
def mural(w, u0, u1, v0, v1, seed, ground=("wall_blue_dk", "blue_wood"), colors=("cart_green", "aguamarina", "yellow", "flower_pink", "orange", "lila", "hill_a")):
    """A wall painted by many hands: hills, houses on them, big leaves, a river and birds.
    Nobody's face."""
    rng, p = random.Random(seed), w.part
    long, tall = u1 - u0, v1 - v0
    w.panel(u0, u1, v0, v1, ground[0], .012)
    w.panel(u0, u1, v0 + tall * .62, v1, ground[1], .016)
    clip = lambda u, v: (min(max(u, u0), u1), min(max(v, v0), v1))
    face = lambda pts, c, out: p.face([w.at(*clip(u, v), out) for u, v in pts], c)
    c, r = u0 + long * .74, tall * .20                                    # a sun
    face([(c + r * math.cos(math.tau * k / 14), v0 + tall * .74 + r * math.sin(math.tau * k / 14)) for k in range(14)], "yellow", .020)
    face([(c + r * .6 * math.cos(math.tau * k / 14), v0 + tall * .74 + r * .6 * math.sin(math.tau * k / 14)) for k in range(14)], "orange", .024)
    for k, (h, col) in enumerate(((.66, "hill_d"), (.52, "monte_lt"), (.40, "cart_green"))):     # hills
        n = 6 + k
        top = [(u0 + long * i / n, v0 + tall * (h + rng.uniform(-.10, .10))) for i in range(n + 1)]
        for a, b in zip(top, top[1:]):
            face([(a[0], v0), (b[0], v0), b, a], col, .028 + .004 * k)
    for k in range(max(5, round(long / 1.6))):                           # houses that climb
        u, v, s = rng.uniform(u0 + .4, u1 - 1.4), v0 + tall * rng.uniform(.06, .34), tall * rng.uniform(.08, .14)
        c = rng.choice(colors)
        o = .044 + .0007 * k
        w.panel(u, u + s * 1.1, v, v + s, c, o)
        face([(u - s * .1, v + s), (u + s * 1.2, v + s), (u + s * .55, v + s * 1.5)], "zocalo_red", o)
        w.panel(u + s * .4, u + s * .68, v, v + s * .6, "ink", o + .0004)
    for k in range(max(4, round(long / 2.4))):                           # big leaves in front
        u, lean = u0 + long * (k + rng.uniform(.2, .8)) / max(4, round(long / 2.4)), rng.uniform(-.5, .5)
        h = tall * rng.uniform(.30, .58)
        tip = (u + lean * h, v0 + h)
        mid = (u + lean * h * .5, v0 + h * .55)
        o = .070 + .002 * k
        for s, col in ((-1, rng.choice(colors)), (1, rng.choice(("green_wood_dk", "aguamarina", "lila")))):
            face([(u, v0), (mid[0] + s * h * .22, mid[1]), tip] if s > 0 else [(u, v0), tip, (mid[0] + s * h * .22, mid[1])], col, o)
    for k in range(5):                                                   # birds
        u, v, s = u0 + long * rng.uniform(.06, .6), v0 + tall * rng.uniform(.74, .94), tall * rng.uniform(.05, .09)
        face([(u - s, v + s * .5), (u, v), (u, v + s * .28)], "plate", .10)
        face([(u, v), (u + s, v + s * .5), (u, v + s * .28)], "plate", .10)


def courts():
    """North of the square: a wall painted from end to end with stalls at its foot, a white
    box of two floors, and the tower of the courts over its low hall."""
    p = Part()
    low = mass(p, box(-108, 14, WEST, 41.4), 0, 9.4, "wall_white_dk", skip=("E",))
    e = Front(p, (WEST, 41.4), (WEST, 14))
    e.panel(0, e.long, 0, 9.4, "zocalo_grey")
    mural(e, .2, e.long - .2, 1.0, 9.2, 381)
    e.slab(0, e.long, 0, 1.0, "stone_dk", .08)
    e.slab(-.05, e.long + .05, 9.3, 9.8, "stone_dk", .16, -.2)
    graffiti(e, 2, 12, .25, .95, 382, ("SOMA", "NEA"), .10)
    papers(e, 1, e.long - 1, 1.2, 2.2, 14, 383, .12)
    s = low["S"]
    s.panel(0, s.long, 0, 9.4, "plate", .004)                             # its white end on the square
    shops(s, s.long - 9.4, s.long - .1, 3, 378)
    for k in range(3):
        u = s.long - 9.0 + 3.05 * k
        s.panel(u, u + 2.5, 5.0, 7.6, "seat_dk", .012)
        for q in range(4):
            s.panel(u + .83 * q - .03, u + .83 * q + .03, 5.0, 7.6, "bus_grey", .018)
    s.slab(s.long - 9.5, s.long + .05, 9.2, 9.9, "stone_lt", .3, -.2)
    grime(s, s.long - 9.2, s.long - .3, 4, 9, 379, "stone_lt", 1.6, .03)
    b = mass(p, box(-104, 2, WEST, 14), 0, 10.4, "plate")
    w = b["E"]
    shops(w, 0, w.long, 3, 384)
    for v in (4.6, 7.4):
        for u in (.9, 5.0, 9.1):
            w.panel(u, u + 2.2, v, v + 1.7, "seat_dk", .014)
            for k in range(4):
                w.panel(u + .73 * k - .02, u + .73 * k + .02, v, v + 1.7, "bus_grey", .02)
    grime(w, .4, w.long - .4, 4, 10, 385, "stone_lt", 2.0, .03)
    hall = mass(p, box(-128, -44, WEST, 2), 0, 14.2, "stone_lt")
    w = hall["E"]
    shops(w, 0, w.long, 9, 386)
    skin(w, .3, w.long - .3, 4.8, 13.6, 24, 3, "seat_dk", "plate", "plate", .40, .16, .30, "plate", 387, ("glass", "bus_grey"), 1, .14)
    w.slab(-.05, w.long + .05, 13.5, 14.6, "plate", .4, -.2)
    layers(w, -40, -1, 388, 4.6)
    t = mass(p, box(-124, -50, -100, -8), 14.2, 79, "zocalo_grey")
    for name in "ES":
        w = t[name]
        skin(w, .4, w.long - .4, 16, 77.5, round(w.long / 1.6), 21, "seat_dk", "steel_dk", "steel", .36, .16, .30, "iron_lt", 389, ("glass", "bus_grey"), 1, .10)
        w.slab(0, w.long, 77.5, 79.4, "steel_dk", .4, -.2)
    return p


# -- the square of San Victorino ------------------------------------------------------------------------
def square_north():
    """The row that closes the square to the north, every house another height."""
    p = Part()
    edge = 41.4
    houses = [(-152, -139, 5, "dark"), (-139, -129, 12, None), (-129, -119.5, 8, "pale"), (-119.5, -103.5, 8, "concrete"), (-103.5, -98.5, 4, "grid_red")]
    for n, (a, b, storeys, style) in enumerate(houses):
        if style:
            walls = building(p, box(a, 26, b, edge), storeys, style, {"S": dict(shops=[(a + .1, b - .1, max(1, round((b - a) / 3.6)))]), "W": {}, "E": {}, "N": None}, seed=391 + n)
            s = walls["S"]
            layers(s, a + .6, b - .6, 398 + n, 3.4, pillars=storeys > 4)
            grime(s, .4, s.long - .4, 4, 14, 404 + n, "stone_dk" if style != "frame" else "cream_dk", 2.0, .2)
            papers(s, 1, s.long - 1, .6, 1.8, 5, 410 + n, .09)
        else:                                                            # the tower whose whole side is painted
            t = mass(p, box(a, 26, b, edge), 0, 38, "wall_blue_dk")
            shops(t["S"], 0, b - a, 3, 416)
            mural(t["S"], .3, b - a - .3, 5.2, 37.4, 417, ("wall_blue", "blue_wood_dk"), ("zocalo_red", "yellow", "aguamarina", "flower_pink", "orange", "plate"))
            panes(t["E"], .6, 14.8, 24.6, 37.6, 5, 4, 1.4, 1.5, .8, "steel", 418)
            t["S"].slab(-.1, b - a + .1, 37.5, 38.6, "ink", .2, -.2)
    # The tower stands two storeys back over the white house of the corner.
    return p


BRICK = (-105.0, 60.0, WEST, 76.0)
CURVE = [(-104.4, 76.0), (-105.0, 78.6), (-105.0, 89.0), (-106.2, 93.4), (-108.6, 97.2)]


def square_east():
    """The blind wall of brick, eleven storeys with a strip of red iron and a dark screen;
    at its foot the curved row of shops, cream panels over yellow posts and an eave of tiles."""
    p = Part()
    x0, z0, x1, z1 = BRICK
    tall = 35.2
    walls = mass(p, box(*BRICK), 0, tall, "brick_old_dk")
    w = walls["W"]
    ashlar(w, 0, w.long, .6, tall - .4, ("brick_old", "via_dk", "via"), 421, .16, .62, .008, (.7, 2.2))
    w.slab(6.0, 6.7, 9.0, tall - 1, "maroon", .14)
    w.slab(3.6, 9.4, 21, 26.4, "steel_dk", .5, 0, .04)
    w.panel(3.85, 9.15, 21.25, 26.15, "ink", .505)
    w.panel(4.3, 6.4, 22.0, 25.6, "seat_dk", .507)
    graffiti(w, .3, w.long - .3, .35, 2.5, 422, ("SOMA", "ZAPE", "CRUDO"), .05)
    grime(w, .6, w.long - .6, 4, tall - .6, 423, "via_dk", 1.7, .02)
    papers(w, 1, w.long - 1, 1.0, 2.2, 12, 424, .07)
    s = walls["S"]
    panes(s, 1.2, s.long - .8, 8.4, tall - 1, 7, 9, 1.35, 1.5, .8, "cream", 425, .12, 0, "stone_dk")
    grime(s, .6, s.long - .6, 9, tall - .6, 426, "via_dk", 2.4, .03)
    n = walls["N"]                                                       # shops on the mouth of the square, windows over them
    shops(n, 0, n.long, 4, 427)
    panes(n, .8, n.long - .8, 4.4, tall - 1, 7, 10, 1.35, 1.6, .8, "cream", 428, .12, 0, "stone_dk")
    layers(n, -104, -90, 429, 3.2)
    e = walls["E"]
    shops(e, 0, e.long, 4, 430)
    panes(e, .8, e.long - .8, 4.4, tall - 1, 7, 10, 1.35, 1.6, .8, "cream", 431, .12, 0, "stone_dk")
    layers(e, 61, 75, 432, 3.4)
    for q in walls.values():
        q.slab(-.05, q.long + .05, tall - .1, tall + .5, "cream_dk", .12, -.2)
    # The curved row, two storeys.
    top = 7.4
    outline = [*CURVE, (WEST, 97.2), (WEST, 76.0)]
    roof(p, outline, top)
    for k, (a, b) in enumerate(zip(CURVE, CURVE[1:])):
        w = Front(p, a, b)
        mine = k == 1
        holes = [(*stretch(w, h[0], h[1]), h[2], h[3]) for h in outs("drogueria", "W")] if mine else []
        w.pierced(0, w.long, 0, FIRST, holes, "zocalo_grey")
        w.panel(0, w.long, FIRST, top, "cream")
        n = max(1, round(w.long / 2.7))
        for i in range(n):                                               # panels with long low windows
            c, d = w.long * i / n + .08, w.long * (i + 1) / n - .08
            w.panel(c, d, FIRST + 1.15, 6.5, "wall_white_dk", .02)
            if (i + k) % 3 != 1:
                w.panel(c + .3, d - .3, 5.55, 6.15, "seat_dk", .03)
                w.case(c + .25, d - .25, 6.15, 6.25, 0, .35, "bus_grey")
        w.slab(-.05, w.long + .05, 6.6, top + .5, "wall_ochre_dk", .30, -.2, .03)
        for i in range(round(w.long / .32)):                             # the eave of tiles
            u = w.long * i / round(w.long / .32)
            p.face([w.at(u, FIRST - .05, 1.25), w.at(u + .30, FIRST - .05, 1.25), w.at(u + .30, FIRST + .62, .02), w.at(u, FIRST + .62, .02)], ("clay", "wall_terra_dk")[i % 2])
        p.face([w.at(w.long, FIRST - .09, 1.25), w.at(0, FIRST - .09, 1.25), w.at(0, FIRST + .5, .02), w.at(w.long, FIRST + .5, .02)], "wood_dk")
        spots = [i for i in range(n + 1)]
        for i in spots:
            u = min(max(w.long * i / n, .12), w.long - .12)
            if not any(h[0] - .15 < u < h[1] + .15 for h in holes):
                w.slab(u - .11, u + .11, 0, FIRST, "yellow_dk", .16)
        if mine:
            front(w, "drogueria", "W", "FARMACIA", "zocalo_green", "plate", 79.3, 88.3, sign=(2.72, 3.42))
        else:
            shops(w, .1, w.long - .1, max(1, round(w.long / 3)), 433 + k, True, 3.4)
        grime(w, .3, w.long - .3, FIRST + 1, 6.6, 437 + k, "cream_dk", 1.2, .04)
    w = Front(p, CURVE[1], CURVE[2])
    w.slab(.6, 4.6, 5.2, 6.7, "aguamarina", .10)
    w.words("FERIA DE LIBROS", 2.6, 6.15, .36, "plate", .115, weight=1.45)
    w.words("TODO USADO", 2.6, 5.6, .28, "yellow_lt", .115, weight=1.4)
    e = Front(p, (WEST, 97.2), (WEST, 76.0))                             # its back on the Décima
    holes = [(*stretch(e, h[0], h[1]), h[2], h[3]) for h in outs("trastienda", "E")]
    e.pierced(0, e.long, 0, FIRST, holes, "cream_dk")
    e.panel(0, e.long, FIRST, top, "cream")
    e.slab(-.05, e.long + .05, 6.6, top + .5, "wall_ochre_dk", .30, -.2, .03)
    shops(e, *stretch(e, 76.1, 85.2), 3, 441)
    shops(e, *stretch(e, 87.2, 97.1), 3, 442)
    front(e, "trastienda", "E", "", "ink", "plate", 0, 0)
    e.board("BODEGA", *stretch(e, 85.3, 87.1), 2.6, 3.05, "plate", "zocalo_green", .12)
    panes(e, .4, e.long - .4, 4.2, 6.6, 7, 1, 1.7, 1.3, .6, "iron_lt", 443)
    layers(e, 77, 96, 444, 3.4, (4.4, 5.3), False)
    return p


def square_south():
    """Where the square ends: a frame of cream concrete with green shutters, a dark green
    house, plain ones after them, and the party wall over the Décima."""
    p = Part()
    walls = building(p, box(-124, 97.2, -106, 112), 5, "frame", {"N": dict(shops=[(-123.8, -106.2, 5)]), "W": {}, "E": {}, "S": None}, seed=451)
    w = walls["N"]
    w.board("MODA PARA TODAS", 4, 14, 4.0, 5.3, "canvas", "zocalo_green", .30)
    for k, (a, b) in enumerate(((-117.8, -112.6), (-112.4, -107.0))):
        u0, u1 = stretch(w, a, b)
        w.shutter(u0, u1, KERB, 3.2, .12, "zocalo_green", "green_wood_dk")
    graffiti(w, 1.2, 9.6, .5, 1.6, 452, ("NEA", "CRUDO"), .16)
    walls = building(p, box(-140, 97.2, -124, 112), 7, "green", {"N": dict(shops=[(-139.8, -124.2, 4)]), "W": {}, "E": {}, "S": None}, seed=453)
    layers(walls["N"], -139, -125, 454, 3.3)
    walls = building(p, box(-152, 97.2, -140, 112), 5, "slab_brown", {"N": dict(shops=[(-151.8, -140.2, 3)]), "W": {}, "E": {}, "S": None}, seed=455)
    # To the west three houses, the middle one dark.
    for n, (a, b, storeys, style) in enumerate(((41.4, 59, 6, "slab_brown"), (59, 79, 5, "dark"), (79, 97.2, 8, "concrete"))):
        walls = building(p, box(-162, a, -148, b), storeys, style, {"E": dict(shops=[(a + .1, b - .1, max(3, round((b - a) / 3.8)))]), "N": {}, "S": {}, "W": None}, seed=456 + n)
        layers(walls["E"], a + 1, b - 1, 460 + n, 3.4)
        papers(walls["E"], 1, b - a - 1, .6, 1.8, 9, 464 + n, .09)
        grime(walls["E"], .5, b - a - .5, 4, 14, 468 + n, "stone_dk", 1.8, .2)
    walls = building(p, box(-106, 97.2, WEST, 118), 11, "concrete", {"E": dict(shops=[(97.3, 117.8, 6)]), "N": dict(bare=True), "W": {}, "S": None}, seed=472)
    n = walls["N"]
    n.panel(0, n.long, 7.8, 33, "steel_dk", .02)
    n.panel(.3, n.long - .3, 8.0, 32.6, "bus_grey", .03)
    grime(n, .6, n.long - .6, 9, 32, 473, "steel_dk", 1.3, .04)
    return p


# -- rooms ------------------------------------------------------------------------------------------------
def workshop():
    """Where the backpacks were sewn: two rows of machines, cloth in rolls, a table to cut on.
    Somebody went on working until late: the last pile is of sheets and masks."""
    p, (b, tall, holes) = Part(), OPEN["taller"]
    w = room(p, *b, tall, "wall_white", "wall_blue", ("stone", "slab_b"), "wall_white_dk", holes, .25, step=.8, seed=4)
    x0, z0, x1, z1 = b
    n, s = w["N"], w["S"]
    rng = random.Random(7)
    for k in range(4):                                                   # rolls of cloth on racks
        for v in (.35, .85, 1.35, 1.85):
            if rng.random() < .8:
                c = rng.choice(("wall_blue", "orange", "ink", "cart_green", "zocalo_red", "canvas"))
                a = n.at(.5 + 1.5 * k, v, .28)
                p.lathe([(.11, 0), (.11, 1.3), (0, 1.301)], 7, a, c, turn=Matrix((V((0, 0, 1)), n.n, n.u)).transposed())
        n.slab(.45 + 1.5 * k, .50 + 1.5 * k, 0, 2.2, "wood", .5)
    n.slab(6.40, 6.45, 0, 2.2, "wood", .5)
    n.slab(7.2, 10.6, .92, 2.4, "plank", .04)                             # patterns on nails, a list of orders
    for k in range(4):
        u, c = 7.5 + .78 * k, ("card", "canvas", "card", "yellow_lt")[k]
        p.face([n.at(u, 1.3, .06), n.at(u + .5, 1.25, .06), n.at(u + .56, 1.9, .06), n.at(u + .25, 2.1, .06), n.at(u - .04, 1.85, .06)], c)
    s.board("50 TAPABOCAS POR DIA", 2.0, 7.6, 2.15, 2.7, "canvas", "bus_red", .05)
    rack(s, 7.9, s.long - .3, "cloth", 9, (.3, .8, 1.3, 1.8), .6, .4)
    box_ = lambda size, x, z, y, c, r=.01, turn=None: p.box(size, (x, -z, KERB + y), c, r, **({"turn": turn} if turn else {}))
    for r, z in enumerate((z0 + 2.35, z0 + 5.6)):                          # machines on their tables
        for k in range(3):
            x = x0 + 2.4 + 1.75 * k
            box_((1.25, .6, .04), x, z, .74, "wood_lt")
            for a in (-.56, .56):
                box_((.05, .5, .72), x + a, z, .36, "iron_green")
            box_((.44, .18, .06), x - .1, z, .79, "ink")
            box_((.10, .16, .24), x + .10, z, .92, "ink")
            box_((.44, .14, .10), x - .08, z, 1.05, "ink", .03)
            box_((.05, .05, .16), x - .27, z, .93, "chrome", 0)
            p.lathe([(.09, 0), (.09, .03), (0, .031)], 8, (x + .15, -z, KERB + 1.0), "chrome", turn=Matrix.Rotation(math.pi / 2, 3, "Y"))
            c = ("orange", "plate", "wall_blue", "plate", "plate", "canvas")[k + 3 * r]
            box_((.42, .40, .05), x - .42, z - .02, .785, c, .015, Z(12 * k - 8))
            box_((.36, .36, .04), x, z + (.62 if r == 0 else -.62), .45, "wood")
            for a, d in ((-.14, -.14), (.14, -.14), (-.14, .14), (.14, .14)):
                box_((.03, .03, .44), x + a, z + (.62 if r == 0 else -.62) + d, .22, "iron", 0)
    x, z = x1 - 1.9, z1 - 1.9                                              # the table where they cut
    box_((1.5, 2.2, .06), x, z, .88, "plank_lt")
    for a in (-.65, .65):
        for d in (-1.0, 1.0):
            box_((.08, .08, .85), x + a, z + d, .425, "wood")
    box_((1.2, 1.1, .16), x, z + .3, .99, "plate", .02, Z(3))
    for k in range(9):
        box_((.18, .10, .012), x - .45 + .11 * (k % 5), z - .55 - .14 * (k // 5), .917 + .002 * k, ("aguamarina", "plate")[k % 2], 0, Z(17 * k))
    return p


def back_room():
    """Behind the chemist's: shelves that others emptied before, and the bed of the one who
    stayed to give out what was left."""
    p, (b, tall, holes) = Part(), OPEN["trastienda"]
    w = room(p, *b, tall, "wall_white", "zocalo_green", ("canvas", "stone_lt"), "wall_white_dk", holes, .25, step=.7, seed=5)
    x0, z0, x1, z1 = b
    rack(w["N"], .3, 3.2, "medicine", 11, (.35, .85, 1.35, 1.85), .25, .42, "steel_dk", "stone")
    rack(w["N"], 3.5, w["N"].long - .3, "boxes", 12, (.35, .85, 1.35, 1.85), .35, .42, "steel_dk", "stone")
    rack(w["S"], 3.9, w["S"].long - .3, "boxes", 13, (.45, 1.05, 1.65), .5, .5, "steel_dk", "stone")
    rack(w["W"], .3, 3.0, "medicine", 14, (.35, .85, 1.35, 1.85), .2, .4, "steel_dk", "stone")
    e = w["E"]
    e.slab(1.0, 2.6, 1.35, 2.2, "wood", .04)
    e.panel(1.06, 2.54, 1.41, 2.14, "plate", .045)
    for k, words in enumerate(("PRIMERO NIÑOS", "UNA CAJA", "SIN PAGAR")):
        e.words(words, 1.8, 2.0 - .22 * k, .13, ("bus_red", "wall_blue_dk", "wall_blue_dk")[k], .05, weight=1.2)
    counter(p, x0 + 2.6, z0 + 3.2, x0 + 4.6, z0 + 4.0, "steel_dk", "plate", .9)
    return p


# -- things of these streets ---------------------------------------------------------------------------
def folded_plates():
    """The landmark of the square, our own: one long plate of steel, folded like a paper screen,
    that climbs in a turn from a bench to ten metres and a half. One colour and nothing else."""
    p = Part()
    p.lathe([(3.7, 0), (3.7, .36), (3.45, .46), (0, .46)], 12, color="stone", colors=["stone", "stone_lt", "slab_b"])
    folds, ring = 13, []
    for k in range(folds):
        t, far = k / (folds - 1), k % 2
        a = math.radians(-60 + 300 * t)
        r0, r1 = (2.9, 3.7) if far else (1.35, .9)
        high = 1.5 + 9.2 * t ** 1.25 - (0 if far else .9 + .6 * t)
        ring.append((V((math.cos(a) * r0, math.sin(a) * r0, .40)), V((math.cos(a + .10) * r1, math.sin(a + .10) * r1, high))))
    for (a, b), (c, d) in zip(ring, ring[1:]):
        n = (c - a).cross(b - a).normalized() * .05
        for s in (-1, 1):
            q = [a, c, d, b] if s > 0 else [a, b, d, c]
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):           # a leaning plate is not quite flat
                p.face([v + n * s for v in tri], "yellow")
        p.face([b + n, d + n, d - n, b - n], "yellow")
    for (a, b), s in ((ring[0], 1), (ring[-1], -1)):
        q = V((-a.y, a.x, 0)).normalized() * .05
        p.face([a + q, b + q, b - q, a - q], "yellow")
        p.face([a - q, b - q, b + q, a + q], "yellow")
    return p


def legs(color="blue_wood_dk", hip="flower_pink", seed=1):
    """Half a dummy in jeans: they stood in line before the shops of the Décima."""
    p, rng = Part(), random.Random(seed)
    p.lathe([(.17, 0), (.15, .05), (.03, .06)], 8, color=hip)
    for s in (-1, 1):
        p.loft([[(s * x0 + (.075 * k) * a, y0 + (.085 * k) * b, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x0, y0, k, z in ((.07, 0, .75, .08), (.09, -.01, 1.0, .42), (.095, 0, 1.25, .80), (.085, 0, 1.3, .92))], color)
    p.loft([[(.19 * k * a, .125 * k * b, z) for a, b in ((-1, -.7), (-.5, -1), (.5, -1), (1, -.7), (1, .7), (.5, 1), (-.5, 1), (-1, .7))] for k, z in ((.98, .86), (1.02, .98), (.86, 1.10))], color)
    p.lathe([(.155, 1.10), (.15, 1.16), (0, 1.161)], 8, color=hip)
    return p


def gantry(words=("SOLO", "BUSES"), wide=3.6):
    """The green sign of the bus lanes on its arm of steel, read from both ways."""
    p = Part()
    p.lathe([(.17, 0), (.13, 6.4)], 8, color="steel")
    p.box((.6, .6, .1), (0, 0, .05), "stone")
    for z in (5.0, 6.2):
        bar(p, (0, 0, z), (wide + 1.2, 0, z), .06, "steel")
    p.box((wide, .08, 1.9), (wide / 2 + 1.0, 0, 5.6), "cart_green_dk", .02)
    for s in (-1, 1):
        for k, line in enumerate(words):
            kit.text(p, line, .56, kit.frame((wide / 2 + 1.0, s * .052, 6.08 - .82 * k), (-s, 0, 0), (0, 0, 1)), "plate", weight=1.35)
    return p


def lorry(open_back=False):
    """A white box lorry with a plain cab, no name on it. It looks to -Y."""
    p = Part()
    p.box((2.1, 6.9, .22), (0, .35, .62), "iron", .02)
    for y in (-2.25, 1.9, 2.75):
        for s in (-1, 1):
            p.lathe([(.12, -.13), (.42, -.13), (.42, .13), (.12, .13)], 10, (s * .92, y, .42), "ink", turn=Matrix.Rotation(math.pi / 2, 3, "Y"))
            p.lathe([(0, 0), (.22, 0), (.22, .02)], 8, (s * 1.055, y, .42), "steel", turn=Matrix.Rotation(s * math.pi / 2, 3, "Y"))
    # The cab.
    side = [(-3.35, .55), (-3.35, 1.35), (-3.05, 2.25), (-1.75, 2.32), (-1.75, .55)]
    for s in (-1, 1):
        quad = [(s * 1.0, y, z) for y, z in side]
        p.face(quad if s < 0 else quad[::-1], "plate")
        glass = [(s * 1.006, y, z) for y, z in ((-3.12, 1.42), (-2.92, 2.08), (-2.05, 2.12), (-2.05, 1.42))]
        p.face(glass if s < 0 else glass[::-1], "seat_dk")
        bar(p, (s * 1.02, -3.1, 1.75), (s * 1.24, -3.2, 1.75), .02, "ink")
        p.box((.10, .06, .42), (s * 1.26, -3.2, 1.72), "ink", .02)
    for (y0, a), (y1, b), c in ((side[0], side[1], "plate"), (side[1], side[2], "seat_dk"), (side[2], side[3], "plate"), (side[3], side[4], "stone_lt")):
        p.face([(-1.0, y0, a), (1.0, y0, a), (1.0, y1, b), (-1.0, y1, b)] if y0 <= y1 and c != "stone_lt" else [(1.0, y0, a), (-1.0, y0, a), (-1.0, y1, b), (1.0, y1, b)], c)
    p.box((2.04, .10, .30), (0, -3.40, .62), "iron_lt", .03)
    p.box((1.2, .04, .28), (0, -3.37, 1.05), "ink", .01)
    for s in (-1, 1):
        p.box((.34, .05, .18), (s * .78, -3.37, .98), "bus_grey", .01)
    # The box: walls with thickness, so that one looks in when it stands open.
    x, y0, y1, z0, z1 = 1.12, -1.55, 3.85, .82, 3.05
    for s in (-1, 1):
        p.box((.05, y1 - y0, z1 - z0), (s * x, (y0 + y1) / 2, (z0 + z1) / 2), "plate", .01)
        for k in range(4):
            p.box((.03, .05, z1 - z0), (s * (x + .03), y0 + (y1 - y0) * k / 3, (z0 + z1) / 2), "bus_grey", 0)
        p.box((.04, y1 - y0 - .2, .22), (s * (x + .035), (y0 + y1) / 2, 1.05), "wall_blue", 0)
    p.box((2 * x, .05, z1 - z0), (0, y0, (z0 + z1) / 2), "plate", .01)
    p.box((2 * x + .05, y1 - y0, .06), (0, (y0 + y1) / 2, z1), "bus_grey", .01)
    p.box((2 * x, y1 - y0, .06), (0, (y0 + y1) / 2, z0), "plank_dk", .01)
    for s in (-1, 1):
        if open_back:
            p.box((.05, 1.1, z1 - z0), (s * (x + .06), y1 + .56, (z0 + z1) / 2), "plate", .01, turn=Z(s * 8))
        else:
            p.box((x - .02, .05, z1 - z0), (s * x / 2, y1, (z0 + z1) / 2), "plate", .01)
            bar(p, (s * .12, y1 + .05, z0 + .1), (s * .12, y1 + .05, z1 - .1), .018, "steel")
    p.box((2.1, .12, .14), (0, y1 + .12, .52), "yellow", .01)
    if open_back:                                                        # what nobody unloaded any more
        rng = random.Random(5)
        for k in range(9):
            p.box((.5, .42, .34), (-.78 + .53 * (k % 4), 1.0 + .5 * (k // 4), z0 + .20 + .35 * (k == 8)), ("card", "wood_lt", "card", "bus_red")[k % 4], .02, turn=Z(rng.uniform(-9, 9)))
    return p


def pallets(seed=1, goods_="sacks"):
    """Pallets with food sacks and crates as they came off the lorry, half of them gone."""
    p, rng = Part(), random.Random(seed)
    for k in range(5):
        p.box((1.2, .12, .03), (0, -.44 + .22 * k, .135), "plank", 0)
    for x in (-.5, 0, .5):
        p.box((.10, 1.0, .11), (x, 0, .06), "plank_dk", 0)
    for r in range(3):
        for k in range(4 - r):
            if r and rng.random() < .25:
                continue
            if goods_ == "sacks":
                p.box((.56, .40, .17), (-.29 + .58 * (k % 2), -.24 + .46 * (k // 2), .24 + .17 * r), rng.choice(("canvas", "wool", "canvas")), .05, turn=Z(rng.uniform(-8, 8)))
            else:
                p.box((.50, .36, .28), (-.28 + .56 * (k % 2), -.22 + .44 * (k // 2), .29 + .285 * r), rng.choice(("bus_red", "cart_green", "wall_blue")), .02, turn=Z(rng.uniform(-6, 6)))
    return p


def beyond_bus():
    """This part as one sees it over the bus from the Séptima's side: the two corner houses as
    they are, and what rises behind them as plain blocks in the same places."""
    p = north_corner()
    nine_corner(p)
    black = mass(p, box(-59, 57.5, -45.4, 74), 0, 30, "ink")
    n = black["N"]
    shops(n, 0, n.long, 3, 481)
    skin(n, .2, n.long - 1.2, 6.0, 29.4, 9, 8, "seat_dk", "ink", "cover_dk", .22, .16, .34, "cover_dk", 482, ("glass", "bus_grey", "curtain"), 1, .12)
    n.slab(0, 1.1, 0, 30.3, "cream", .42, 0, .02)
    e = black["E"]
    e.panel(0, e.long, 9.6, 30, "stone_dk", .01)
    panes(e, 1, e.long - 1, 10.2, 29, 5, 6, 1.5, 1.5, .9, "stone", 483, .1, .012)
    w = mass(p, box(-45.4, 57.5, -38, 74), 0, 9.6, "brick_old")["N"]
    shops(w, 0, w.long, 2, 484)
    panes(w, .4, w.long - .4, 4.2, 9.2, 2, 2, 2.4, 1.5, .7, "iron", 485)
    tower = mass(p, box(-124, -50, -100, -8), 0, 79, "zocalo_grey")
    for name in "ES":
        w = tower[name]
        skin(w, .4, w.long - .4, 16, 77.5, round(w.long / 1.6), 21, "seat_dk", "steel_dk", "steel", .36, .16, .30, "iron_lt", 389, ("glass", "bus_grey"), 1, .10)
        w.slab(0, w.long, 77.5, 79.4, "steel_dk", .4, -.2)
    brick = mass(p, box(*BRICK), 0, 35.2, "brick_old_dk")
    for name in "NE":
        shops(brick[name], 0, brick[name].long, 4, 486)
        panes(brick[name], .8, brick[name].long - .8, 4.4, 34.2, 7, 10, 1.35, 1.6, .8, "cream", 487, .12, 0, "stone_dk")
    for k, (x0, z0, x1, z1, high, color, frame) in enumerate(((-139, 26, -129, 41.4, 38, "wall_blue", "steel"), (-129, 26, -103.5, 41.4, 26, "cover", "cream"), (-103.5, 14, WEST, 41.4, 9.4, "plate", "bus_grey"), (-162, 41.4, -148, 97, 18, "brick_old_dk", "cream_dk"), (-59, 83, -38, 118, 29, "wall_ochre_dk", "cream_dk"))):
        m = mass(p, box(x0, z0, x1, z1), 0, high, color)
        for name in "SEN":
            panes(m[name], .5, m[name].long - .5, 4.5, high - .4, max(3, round(m[name].long / 3)), max(1, round((high - 4.5) / 3)), 1.7, 1.6, .8, frame, 490 + k)
    return p


DOOR = 3.98                                                               # the middle of the bus's second door, from its joint
BUS = (-22.6, 33.4, 210)                                                  # the one that lies across the Jiménez, on both sides of it


def bus_side(west, out):
    """A spot beside that door, `out` metres from the middle of the bus: x, z and the turn
    (in degrees, as in the marks) of whoever has just come out of it."""
    x, z, turn = BUS
    s = 1 if west else -1
    a = math.radians(turn)
    dx, dy = s * out, -DOOR
    way = (s * math.cos(a), -s * math.sin(a))                             # outwards, on the plan
    return x + dx * math.cos(a) - dy * math.sin(a), z - (dx * math.sin(a) + dy * math.cos(a)), math.atan2(-way[0], -way[1])


def bus_doors():
    """The second doors of an articulated bus, forced open on both sides: one sees through it.
    In its axes; it looks to -Y."""
    p = Part()
    a, b = -DOOR - .62, -DOOR + .62
    for s in (-1, 1):
        x = s * 1.268
        quad = lambda y0, y1, z0, z1, c, o=0.0: p.face([(x + s * o, y0, z0), (x + s * o, y1, z0), (x + s * o, y1, z1), (x + s * o, y0, z1)] if s > 0 else [(x + s * o, y1, z0), (x + s * o, y0, z0), (x + s * o, y0, z1), (x + s * o, y1, z1)], c)
        quad(a, b, .50, 2.44, "ink")
        quad(a, b, .92, 1.02, "plastic", .004)                             # its floor, seats on the other side, light through a window
        quad(a, b, .50, .90, "iron", .004)
        quad(a + .1, a + .5, 1.02, 1.75, "seat_dk", .005)
        quad(b - .46, b - .08, 1.02, 1.62, "seat", .005)
        quad(a + .04, b - .04, 1.80, 2.36, "seat_dk", .003)
        quad(a + .5, b - .3, 1.84, 2.32, "glass", .006)
        bar(p, (x + s * .012, -DOOR + .1, 1.0), (x + s * .012, -DOOR + .1, 2.44), .018, "yellow")
        for y, t in ((a, -1), (b, 1)):                                     # leaves that somebody bent outwards
            for k in range(2):
                m = Z(t * s * (14 + 16 * k))
                p.box((.30, .035, 1.88), (s * (1.42 + .26 * k), y + t * (.02 + .07 * k), 1.47), "bus_red_dk", .008, turn=m)
                p.box((.18, .042, 1.2), (s * (1.42 + .26 * k), y + t * (.02 + .07 * k), 1.62), "glass", 0, turn=m)
        p.box((.42, 1.0, .20), (s * 1.62, -DOOR, .10), "wood_lt", .02)     # a crate as a step
        p.box((.30, .9, .02), (s * 1.62, -DOOR, .21), "plank", 0)
    return p


def signpost(names, color="wall_blue_dk"):
    """Boards on one pole, each with the name of a town: where the buses were to go."""
    p = Part()
    bar(p, (0, 0, 0), (0, 0, 2.9), .045, "steel")
    p.lathe([(.26, 0), (.24, .10), (0, .11)], 8, color="stone")
    for k, words in enumerate(names):
        z, turn = 2.62 - .42 * k, (-10, 14, -4, 9)[k % 4]
        m = Matrix.Rotation(math.radians(turn), 3, "Z")
        p.box((1.5, .035, .34), (0, -.06, z), (color, "yellow", "cart_green_dk", "canvas")[k % 4], .01, turn=m)
        for s in (-1, 1):
            spot = m @ V((0, s * .020, 0)) + V((0, -.06, z))
            size = min(.20, 1.32 / centro.span(words, 1, 1.35))
            kit.text(p, words, size, kit.frame(spot, m @ V((-s, 0, 0)), (0, 0, 1)), ("plate", "ink", "plate", "bus_red")[k % 4], weight=1.35)
    return p
