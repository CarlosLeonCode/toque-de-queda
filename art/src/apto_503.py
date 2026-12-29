"""Flat 503, at the back of the fifth floor: the big one, three bedrooms, a family that left.

They packed in one night and drove to Tunja. What did not fit in the car is still here: more
food than in the other flats, bare mattresses, empty hangers, the fridge open, two boys' toys,
a grandmother's altar. No room shows itself whole from its door: there is a corner beside it,
a leaf that hides a strip or a piece of furniture in between.

It shares the axes of apartamento.py and torre.py and joins the tower at y = S, the inner face
of the hallway's back wall. The leaf door_503, its lining and its outer casing belong to
torre.py; hull_503 of that file has to go when this one is loaded.

Run: Blender --background --factory-startup --python apto_503.py [-- look DIR VIEW... | -- preview]
"""
import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
import numpy
from mathutils import Matrix, Vector

import apartamento as apto
import calle
import carrito_arepas
import kit
import torre

# The open houses thin out the parts of these modules for themselves; here they stay whole.
KEEP = [(module, module.Part, getattr(module, "rod", None)) for module in (apto, torre, carrito_arepas)]
import casas_abiertas as houses

for module, part, rod_ in KEEP:
    module.Part = part
    if rod_:
        module.rod = rod_
from apartamento import (CEIL, LINE, UP, Part, at, block, ceiling, chequer, corner, doorway, drape, dress, face_of, flat, hole, hollow, knob, leaf, quad, rod,
                         round_points, sheet, spin, star, tape, tiled, wall, window)
from kit import frame, text
from torre import garment, hand, paper, printed, rect, shoe, written

V = Vector

# -- plan -----------------------------------------------------------------------
W, E, S, N = -2.70, 5.09, 5.30, 11.90                       # clear inside
T = .12                                                     # partitions
PW, PA, PB = -1.30, 7.46, 8.56                              # passage: its west end, south and north face
LX = 2.47                                                   # living room and hall: west face
AX = PW - T                                                 # alcove of the third bedroom: east face
B3, B0, B1 = -.27, -.15, 1.16                               # bedroom 3 | bathroom | laundry
RX, NOOK = 1.28, 6.80                                       # laundry and nook: west face; nook: south face
C1, C2 = -.15, -.03                                         # bedroom 1 | bedroom 2
TILES, BAR = 3.72, 4.00                                     # edge of the kitchen's floor, end of the bar

FRONT = torre.D503
ROPAS = (5.48, 6.54, 2.12)
BATH, ALC1, ALC2, ALC3 = (.15, 1.07, 2.12), (-1.17, -.27, 2.12), (.90, 1.85, 2.12), (-1.19, -.33, 2.12)
WINDOW_1, WINDOW_2, WINDOW = torre.REAR_503                 # on the back wall, along x
WINDOW_3 = torre.SIDE_503                                   # on the west wall, along y
OPENINGS = (FRONT, ROPAS, BATH, ALC1, ALC2, ALC3, WINDOW)

SAND = ("wall_terra", "canvas")
ROSE = ("rosado", "wall_white")
SKY = ("wall_blue", "wall_white")
WATER = ("aguamarina", "wall_white")
WHITE = ("wall_white_dk", "canvas", "wall_white")           # leaves of the inner doors

PANTRY, FRIDGE, COUNTER = 5.775, 6.51, 7.335                # middles along the east wall
SHELVES = (.46, .84, 1.22)


# -- helpers ---------------------------------------------------------------------
def dyed(p, **colors):
    """Another colour for a piece that exists: dyed(part, wall_blue="leaf")."""
    table = {kit.NAMES.index(a): kit.NAMES.index(b) for a, b in colors.items()}
    for f in p.bm.faces:
        f[p.color] = table.get(f[p.color], f[p.color])
    return p


def ghost(p, m, u, v, w, h, nail=True, clean="canvas"):
    """What a picture leaves on a wall: smoke and dust around the patch that it covered."""
    here = m @ Matrix.Translation((u, v, 0))
    a, b, k = w / 2, h / 2, .045
    flat(p, here, [(-a - k * .4, -b), (-a, -b - k * .3), (a, -b - k * .3), (a + k * .4, -b), (a + k, b), (a + k * .3, b + k * 1.6), (-a - k * .2, b + k * 1.9), (-a - k, b)], "wall_white_dk", .0020)
    flat(p, here, rect(-a, a, -b, b), clean, .0030)
    if nail:
        p.box((.010, .010, .026), here @ V((0, h / 2 - .03, .012)), "iron", turn=here.to_3x3())


def planks(p, rng, within, wide=.15, colors=("plank", "plank_dk", "plank", "cover_dk")):
    """Long boards that run along x; `within` are the rectangles (x, x, y, y) they fill."""
    for a, b, c, d in within:
        quad(p, [(a, c, -.007), (b, c, -.007), (b, d, -.007), (a, d, -.007)], "wood_dk", UP)
    x0, x1, y0, y1 = min(q[0] for q in within), max(q[1] for q in within), min(q[2] for q in within), max(q[3] for q in within)
    rows, k = round((y1 - y0) / wide), .003
    for j in range(rows):
        lo, hi, x = y0 + (y1 - y0) * j / rows + k, y0 + (y1 - y0) * (j + 1) / rows - k, x0 - rng.uniform(0, 1.2)
        while x < x1:
            long, color = rng.uniform(1.1, 2.0), rng.choice(colors)
            for a, b, c, d in within:
                u0, u1, v0, v1 = max(x + k, a), min(x + long - k, b), max(lo, c), min(hi, d)
                if u1 - u0 > .01 and v1 - v0 > .01:
                    quad(p, [(u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0)], color, UP)
            x += long


def carton(words, rng, w=.46, d=.36, h=.30, ink="ink"):
    """Shut box, taped and labelled by hand; its front looks to -y, centred on its base."""
    p = Part()
    p.box((w, d, h), (0, 0, h / 2), "card", .006)
    for s in (-1, 1):
        flat(p, frame((0, s * d / 2, h / 2), (-s, 0, 0), UP), rect(-.030, .030, h * .18, h / 2), "arepa", .0015)
    quad(p, [(-.030, -d / 2, h + .0015), (.030, -d / 2, h + .0015), (.030, d / 2, h + .0015), (-.030, d / 2, h + .0015)], "arepa", UP)
    unit = sum(kit.GLYPHS[c][0] + 2.7 for c in words) / 7
    hand(p, words, min(.075, w * .80 / unit), frame((0, -d / 2 - .002, h * .40), (1, 0, 0), UP), ink, rng, 1.25)
    return p


def hanger(p, m):
    """Empty wire hanger in (u, v) below its rail."""
    rod(p, [m @ V(q) for q in ((0, .012, 0), (0, -.045, 0), (-.19, -.125, 0), (.19, -.125, 0), (0, -.045, 0))], .0045, "steel", 4)


def bedstead(w, l, wood=("wood", "wood_dk", "plank"), mattress=True, head=.90, foot=.50):
    """Bed without its blankets: head at y = 0, reaching towards -y. The mattress ends at .46."""
    p = Part()
    for x in (-1, 1):
        for y, tall in ((-.035, head), (-l + .035, foot)):
            p.box((.07, .07, tall), (x * (w / 2 - .035), y, tall / 2), wood[1], .008)
        block(p, sorted((x * (w / 2 - .015), x * (w / 2 - .050))), (-l + .07, -.07), (.22, .345), wood[0], .006)
    for y, tall in ((-.035, head), (-l + .035, foot)):
        block(p, (-w / 2 + .07, w / 2 - .07), (y - .016, y + .016), (.26, tall - .05), wood[0], .008)
    for i in range(9):
        y = -.14 - (l - .28) * i / 8
        block(p, (-w / 2 + .05, w / 2 - .05), (y - .045, y + .045), (.285, .305), wood[2], 0)
    if mattress:
        p.box((w - .11, l - .15, .155), (0, -l / 2, .383), "canvas", .035)
        n = round(w / .16)
        for i in range(n):
            x = (w - .24) * ((i + .5) / n - .5)
            quad(p, [(x - .012, -l + .13, .4615), (x + .012, -l + .13, .4615), (x + .012, -.13, .4615), (x - .012, -.13, .4615)], "wall_blue", UP)
    return p


def open_case():
    """Suitcase that would not shut: the lid leans back on its hinge, clothes over the rim."""
    p = Part()
    body = hollow(.62, .36, .16, .018, "zocalo_blue", "canvas", .012, top=True)
    p.add(body, at(0, .18))
    lid = hollow(.62, .36, .10, .018, "zocalo_blue", "canvas", .012, top=True)
    # Upside down over the body, then turned back about the rear edge.
    p.add(lid, Matrix.Translation((0, .185, .165)) @ spin(-94, "X") @ Matrix.Translation((0, -.36, .10)) @ spin(180, "X"))
    for i, (x, y, z, c, a) in enumerate(((-.10, .02, .13, "canvas_red", 8), (.12, -.04, .14, "plate", -14), (-.02, -.06, .18, "wall_ochre", 30), (.16, .06, .18, "lila", -30))):
        p.box((.25, .17, .06), (x, y, z), c, .020, turn=Matrix.Rotation(math.radians(a), 3, "Z") @ Matrix.Rotation(.08 * (i - 1.5), 3, "Y"))
    return p


def pillow(color="wall_white"):
    p = Part()
    p.box((.50, .32, .11), (0, 0, .055), color, .038)
    return p


# -- the open part ----------------------------------------------------------------
def shell():
    """Hall, kitchen, living room, nook and passage: floor, walls and ceilings, and the hull."""
    p, rng = Part(), random.Random(503)
    planks(p, rng, [(LX, TILES, S, 8.27), (LX, E, 8.27, N), (PW, LX, PA, PB), (RX, LX, NOOK, PA)])
    chequer(p, TILES, E, S, 8.27, ("canvas", "cart_green"), .297)
    quad(p, [(TILES - .014, S, .003), (TILES + .014, S, .003), (TILES + .014, 8.27, .003), (TILES - .014, 8.27, .003)], "chrome_dk", UP)
    quad(p, [(TILES, 8.256, .003), (E, 8.256, .003), (E, 8.284, .003), (TILES, 8.284, .003)], "chrome_dk", UP)
    for a in ((LX, E, S, N), (PW, LX, PA, PB), (RX, LX, NOOK, PA)):
        ceiling(p, *a)
    back, right, front = ((LX, N), (E, N)), ((E, N), (E, S)), ((E, S), (LX, S))
    folding, desk, side = ((LX, S), (LX, NOOK)), ((LX, NOOK), (RX, NOOK)), ((RX, NOOK), (RX, PA))
    south, end, north, west = ((RX, PA), (PW, PA)), ((PW, PA), (PW, PB)), ((PW, PB), (LX, PB)), ((LX, PB), (LX, N))
    for run, openings in ((back, [WINDOW]), (right, []), (front, [FRONT]), (folding, [ROPAS]), (desk, []), (side, []), (south, [BATH, ALC3]), (end, []), (north, [ALC1, ALC2]), (west, [])):
        holes = [hole(*run, o) for o in openings]
        wall(p, *run, SAND, holes, room=OPENINGS)
        dress(p, *run, holes, band="zocalo_red")
    for spot in ((LX, NOOK, 1, 1), (RX, PA, 1, 1), (LX, PB, 1, -1)):
        corner(p, *spot, band="zocalo_red")

    # The tower brings the front door's lining; here is the casing on this side.
    lo, hi, top = FRONT
    for xs, zs in (((lo - .09, lo + .004), (0, top + .09)), ((hi - .004, hi + .09), (0, top + .09)), ((lo + .004, hi - .004), (top - .004, top + .09))):
        block(p, xs, (S - .020, S + .026), zs, "wood", .007)
    doorway(p, (None, p), "x", LX - T, LX, ROPAS, "plate")
    doorway(p, (None, p), "y", PA - T, PA, BATH, stop=(PA - T + .054, PA - T + .078))
    doorway(p, (None, p), "y", PA - T, PA, ALC3, stop=(PA - T + .054, PA - T + .078), rim=.06)
    for o in (ALC1, ALC2):
        doorway(p, (p, None), "y", PB, PB + T, o, stop=(PB + T - .078, PB + T - .054))

    # The wide window at the back; one curtain stayed, half off its rail.
    m = face_of(*back)
    a, b, c, d = hole(*back, WINDOW)
    window(p, m, (a, b, c, d))
    rod(p, [m @ V((a - .10, 2.235, .085)), m @ V((b + .10, 2.235, .085))], .012, "chrome_dk", 6)
    for u in (a - .08, b + .08):
        block(p, (LX + u - .012, LX + u + .012), (N - .10, N), (2.215, 2.255), "chrome_dk", .004)
    drape(p, m, (b + .08, b - .34), (2.225, .92), .085, ("wall_ochre", "canvas", "wall_ochre", "wall_ochre_dk"), 10, .028, .42)
    for u in (a + .10, a + .42, a + .80):
        p.box((.012, .024, .034), m @ V((u, 2.222, .085)), "chrome")

    # Where the family used to look at itself: clean patches on dusty walls.
    m = face_of(*north)
    for u, v, w, h in ((1.36, 1.62, .34, .44), (1.86, 1.70, .26, .34), (3.42, 1.60, .36, .28)):
        ghost(p, m, u, v, w, h)
    ghost(p, face_of(*end), .55, 1.62, .46, .60)
    m = face_of(*south)
    flat(p, m, [(1.42, CEIL - .07), (1.60, 2.48), (1.92, 2.42), (2.20, 2.56), (2.32, CEIL - .07)], "wall_white_dk")
    # Switches.
    for run, u in ((folding, .10), (north, PW * -1 + LX - .16), (south, .12)):
        q = face_of(*run) @ Matrix.Translation((u, 1.30, 0))
        p.box((.080, .120, .014), q @ V((0, 0, .007)), "canvas", .004, turn=q.to_3x3())
        p.box((.030, .050, .010), q @ V((0, 0, .017)), "plate", .003, turn=q.to_3x3())
    apto.rose(p, 3.45, 7.10)
    apto.rose(p, 3.70, 10.10)
    apto.rose(p, .60, (PA + PB) / 2)

    # What fell on the way out, thin enough to walk over.
    for x, y, turn, c, seed in ((1.62, 8.20, 40, "wool_red", 3), (-.62, 7.92, 200, "wall_blue", 8), (3.86, 9.02, 115, "yellow", 5)):
        p.add(garment(c, seed, .40), at(x, y, 0, turn))
    p.add(shoe("canvas_red", "canvas", .62), at(2.30, 8.02, 0, 70))
    p.add(apto.picture(.24, .30, "wood", "glass_lt"), at(.46, 8.40, .003, 24))
    p.add(houses.shards(random.Random(4), 6, .30), at(.52, 8.24))
    hull(p)
    return p


def hull(p):
    """Dark skin behind the rooms, open only at the windows and at the front door."""
    x0, x1, y0, y1, z0, z1 = W - .20, E + .06, S - .08, N + .20, -.09, CEIL + .09
    for y, color, openings in ((y1, "clay", (WINDOW_1, WINDOW_2, WINDOW)), (y0, "inside", ((FRONT[0], FRONT[1], 0, FRONT[2]),))):
        skin = Part()
        quad(skin, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], color, (0, y - N + 1, 0))
        for a, b, c, d in openings:
            gone = skin.cut(skin.bm.faces[:], [(a, c), (b, c), (b, d), (a, d)], "Y")
            kit.bmesh.ops.delete(skin.bm, geom=gone, context="FACES_ONLY")
        p.add(skin)
    skin = Part()
    quad(skin, [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], "clay", (-1, 0, 0))
    a, b, c, d = WINDOW_3
    kit.bmesh.ops.delete(skin.bm, geom=skin.cut(skin.bm.faces[:], [(a, c), (b, c), (b, d), (a, d)], "X"), context="FACES_ONLY")
    p.add(skin)
    quad(p, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], "inside", (1, 0, 0))
    for z, look in ((z0, -UP), (z1, UP)):
        quad(p, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "inside", look)


# -- kitchen ----------------------------------------------------------------------
def pantry_body():
    """The pantry that made this flat worth its risks; the doors are separate objects."""
    w, d, h = apto.CUPBOARD
    p, rng = Part(), random.Random(12)
    p.add(hollow(w, d, h - .10, .035, "green_wood", "wood_lt", .010), Matrix.Translation((0, 0, .07)))
    for x in (-1, 1):
        for y in (-.045, -d + .045):
            p.box((.06, .06, .08), (x * (w / 2 - .04), y, .04), "green_wood_dk")
    for z in SHELVES:
        block(p, (-w / 2 + .036, w / 2 - .036), (-d + .035, -.036), (z, z + .022), "wood")
    block(p, (-w / 2 - .03, w / 2 + .03), (-d - .055, 0), (h - .035, h + .012), "green_wood_dk", .012)
    block(p, (-w / 2 - .012, w / 2 + .012), (-d - .035, 0), (.055, .10), "green_wood_dk", .008)
    # Two boards are full; the others keep a gap where the game lays what can be taken.
    for i, (x0, x1) in enumerate(((-.38, .38), (-.38, .38), (-.38, .10), (-.12, .38))):
        z = .106 if i == 0 else SHELVES[i - 1] + .0225
        houses.goods(p, x0, x1, -.13, z, rng, .15, (.16, .27) if i else (.18, .28), gap=.012)
        if i < 2:
            houses.goods(p, x0 + .04, x1 - .10 * i, -.285, z, rng, .12, (.09, .16), gap=.014, cans=.7)
    # Glass jars of beans, lentils and maize in front of the middle row.
    for x, c in ((-.30, "wool_red"), (-.18, "wood_lt"), (-.06, "yellow")):
        p.lathe([(.042, 0), (.045, .010), (.045, .115), (.034, .130)], 8, (x, -.30, SHELVES[1] + .0225), "glass_lt", colors=[c, c, "glass_lt"], caps=(True, False))
        p.lathe([(.037, .130), (.037, .152)], 8, (x, -.30, SHELVES[1] + .0225), "canvas_red")
    # On top, a big pot and an empty basket.
    p.add(houses.pot(.16, .17, "steel", "steel_dk"), at(-.18, -.21, h + .012, 25))
    p.add(houses.basket("wool_lt"), at(.22, -.21, h + .012, 0) @ Matrix.Diagonal((.9, .9, .9, 1)))
    return p


def kitchen():
    p, rng = Part(), random.Random(31)
    m = face_of((E, N), (E, S))
    u = lambda y: N - y
    houses.splash(p, m, u(8.26), u(6.80), .86, 1.42, "plate", "cart_green", .185)
    p.add(pantry_body(), at(E - .005, PANTRY, 0, -90))
    p.add(dyed(houses.counter(.92, .58, .86, .22, "stone_lt", "wall_white", ("green_wood_lt", "green_wood"), doors=True), tile_b="green_wood_dk"), at(E, COUNTER, 0, -90))
    k = at(E, COUNTER, 0, -90)
    # Two burners sunk into the counter, a pot with what was dinner.
    block(p, (E - .50, E - .08), (COUNTER + .035, COUNTER + .455), (.858, .872), "steel", .004)
    for x in (-.19, -.40):
        flat(p, k @ Matrix.Translation((-.245, x, .872)), round_points(0, 0, .062, 8), "iron", .001)
        for turn in (45, -45):
            flat(p, k @ Matrix.Translation((-.245, x, .880)) @ spin(turn), rect(-.095, .095, -.008, .008), "ink", 0)
    p.add(apto.caldero(), k @ at(-.245, -.20, .881, 30))
    for y in (.30, .20):
        p.lathe([(.016, 0), (.014, .018), (0, .020)], 7, k @ V((-y, -.585, .80)), "ink", axis="Y", turn=(k @ spin(180)).to_3x3() @ Matrix.Rotation(math.pi, 3, "Z") @ Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    # Plates in the sink, never washed.
    for i in range(3):
        p.add(houses.dish(.105, ("plate", "wall_blue", "plate")[i], "arepa_dk" if i == 2 else None), k @ at(.22 + .012 * i, -.29, .755 + .020 * i))
    # A shelf over the counter with what every kitchen keeps, and pans under it.
    q = houses.shelf(1.10, .21, ("wood_lt", "wood"))
    houses.goods(q, -.53, -.22, -.11, 0, rng, .13, (.10, .20))
    q.add(apto.chocolatera(), at(.12, -.11, 0, 200))
    q.add(apto.clay_pot(.07, .12), at(.36, -.11, 0))
    p.add(q, at(E, 7.42, 1.62, -90))
    for y, r in ((7.18, .11), (7.86, .09)):
        p.add(houses.pan(r), m @ Matrix.Translation((u(y), 1.40, .012)))

    # The fridge they emptied in a hurry and never shut: what was left has gone off.
    here = at(E - .05, FRIDGE, 0, -90)
    p.add(dyed(apto.fridge_body(), plank="plank"), here)
    for x, y, z, r, tall, c in ((-.12, -.30, .43, .070, .10, "steel"),):
        p.add(houses.pot(r, tall, c), here @ at(x, y, z, 20))
    p.box((.075, .075, .20), here @ V((-.10, -.24, 1.19)), "plate", .006)
    for x, y, c in ((-.02, -.24, "leaf_dk"), (.07, -.28, "felt"), (.13, -.20, "leaf_dk")):
        p.lathe([(0, 0), (.040, .014), (.034, .040), (0, .050)], 6, here @ V((x, y, 1.09)), c, caps=(False, False))
    for i, (r, c) in enumerate(((.34, "glass"), (.22, "glass_lt"))):
        flat(p, at(4.28, 6.42, .0015 + .001 * i, 20), [(x * f, y * f) for f, (x, y) in zip((1, .8, 1.1, .85, 1, .75, 1.05, .9), round_points(0, 0, r, 8, .72))], c, 0)

    # The bar, and on it the box of groceries that did not fit in the car.
    p.add(dyed(apto.bar(), wall_blue="cart_green"), at(E, 8.27, 0, 90) @ Matrix.Diagonal((1, (E - BAR) / (apto.KX - apto.X0), 1, 1)))
    place = at(4.70, 8.03, .986, 176)
    p.add(calle.carton(), place @ Matrix.Diagonal((.92, .84, .80, 1)))
    hand(p, "MERCADO", .072, place @ frame((0, -.154, .11), (1, 0, 0), UP), "ink", rng, 1.25)
    houses.goods(q := Part(), -.19, .19, .05, .02, rng, .13, (.22, .33))
    houses.goods(q, -.19, .19, -.08, .02, rng, .11, (.20, .28), cans=.8)
    p.add(q, place)
    p.add(apto.stool("wood_lt", "canvas_red"), at(4.30, 8.49, 0, 12))
    # A sack of rice and a crate of potatoes that have begun to sprout.
    p.add(houses.sack("canvas", "wool_lt", "wall_white", .48), at(4.86, 8.50, 0, 70))
    p.add(houses.crate(.50, .36, .24, "wall_blue", ("arepa_dk", "adobe", "adobe_dk"), rng, 10, .052), at(4.895, 8.935, 0, 90))
    for x, y in ((4.86, 8.80), (4.93, 9.02), (4.82, 8.98)):
        rod(p, [(x, y, .25), (x + .012, y + .01, .31), (x - .004, y + .02, .35)], .005, "leaf", 3)
    return p


# -- living room --------------------------------------------------------------------
def route():
    """The way to Tunja, copied by hand from a road map, in (u, v, n)."""
    p, rng = paper(.74, .54, "paper", "tape", .010), random.Random(7)
    flat(p, Matrix(), [(-.34, -.24), (-.12, -.24), (-.20, -.10), (-.30, -.06), (-.34, -.12)], "hill_e", .0105)
    flat(p, Matrix(), [(.06, .02), (.20, .13), (.33, .06), (.34, -.12), (.16, -.10)], "hill_c", .0105)
    stops = ((-.24, -.17), (-.08, -.06), (.08, .05), (.24, .17))
    way = [(-.24, -.17), (-.20, -.08), (-.08, -.06), (-.02, .03), (.08, .05), (.15, .14), (.24, .17)]
    for (a, b), (c, d) in zip(way, way[1:]):
        n = V((b - d, c - a, 0)).normalized() * .006
        flat(p, Matrix(), [(a - n.x, b - n.y), (c - n.x, d - n.y), (c + n.x, d + n.y), (a + n.x, b + n.y)], "canvas_red", .0115)
    for (x, y), name, dx, dy in zip(stops, ("BOGOTÁ", "CHOCONTÁ", "VENTAQUEMADA", "TUNJA"), (.13, .15, .13, -.10), (-.045, -.035, -.045, .040)):
        flat(p, Matrix(), round_points(x, y, .015, 8), "ink", .0122)
        hand(p, name, .032, Matrix.Translation((x + dx, y + dy, .0118)), "ink", rng)
    hand(p, "3 HORAS", .044, Matrix.Translation((-.20, .185, .0118)) @ spin(4), "wool_blue", rng, 1.2)
    return p


def packing_list():
    """What to take: the crossed lines went down in the car."""
    p, rng = paper(.34, .50, "yellow_lt", "tape", .006), random.Random(9)
    hand(p, "LLEVAR", .050, Matrix.Translation((0, .19, .0065)), "canvas_red", rng, 1.3)
    for i, (word, gone) in enumerate((("COBIJAS", 1), ("AGUA", 1), ("REMEDIOS", 1), ("FOTOS", 1), ("OLLAS", 0), ("MERCADO", 0), ("JUGUETES", 0))):
        v = .115 - i * .049
        hand(p, word, .032, Matrix.Translation((.010, v, .0065)), "ink", rng)
        if gone:
            flat(p, Matrix.Translation((.010, v, 0)) @ spin(rng.uniform(-4, 4)), rect(-.120, .120, -.004, .004), "canvas_red", .0080)
    return p


def living():
    p, rng = Part(), random.Random(77)
    # Dresser across the way in: it hides the table from the hall. The good plates stayed.
    p.add(houses.hutch(.70, 1.80, ("wood", "wood_lt", "wood_dk"), ("plate", "wall_terra", "plate", "aguamarina")), houses.south(LX + .385, 8.62))
    behind = frame((LX + .385, 8.62, 0), (1, 0, 0), UP)
    p.add(houses.pegs(False, "felt", True), behind @ Matrix.Translation((-.0, 1.62, .001)) @ Matrix.Diagonal((.82, 1, 1, 1)))
    p.add(packing_list(), behind @ Matrix.Translation((-.10, 1.20, .001)) @ spin(-2))
    # Table for four, one chair pulled out and one on the floor.
    here = at(LX + .47, 10.01)
    p.add(houses.table(.90, .88, .74), here)
    p.add(houses.oilcloth(.90, .88, .74, "canvas", "wall_blue", 6), here)
    p.add(apto.wooden_chair(1, "plank", "wood_dk"), at(LX + .44, 9.365, 0, 180))
    p.add(apto.wooden_chair(1, "plank", "wood_dk"), at(LX + 1.06, 9.93, 0, -72))
    for x, y, c in ((-.20, .24, None), (.18, -.22, "arepa_dk"), (-.16, -.20, None)):
        p.add(houses.dish(.115, "plate", c), here @ at(x, y, .7445))
    p.add(apto.mug("wall_terra", "canvas"), here @ at(.02, .27, .7445, 60))
    apto.parques(p, here @ at(-.02, .02, .7445, 14), .28)
    # The way, over the table.
    west = face_of((LX, PB), (LX, N))
    p.add(route(), west @ Matrix.Translation((1.46, 1.56, .002)) @ spin(-1.2))
    ghost(p, west, 2.62, 1.66, .56, .42)

    # Sofa under the window, cushions gone; the boxes that stayed fill the corner.
    p.add(houses.sofa(1.62, .76, "cart_green_dk", "green_wood_dk", ("wall_ochre",)), houses.north(LX + .84, N - .03))
    y = N - .205
    for x, z, words, turn in ((4.355, 0, "OLLAS", 0), (4.835, 0, "LIBROS", 0), (4.84, .3015, "FRÁGIL", -5)):
        p.add(carton(words, rng, ink="canvas_red" if words == "FRÁGIL" else "ink"), at(x, y, z, turn))
    # Television unit without its television: dust, cables and the aerial.
    unit = houses.east(E, 9.80)
    p.add(houses.console(1.16, .40, .52, ("wood", "wood_lt", "wood_dk"), 3), unit)
    top = unit @ Matrix.Translation((0, 0, .5325))
    flat(p, top, rect(-.40, .40, -.34, -.06), "adobe", .0010)
    flat(p, top, rect(-.33, .33, -.30, -.10), "wood_dk", .0020)
    rod(p, [top @ V(q) for q in ((-.10, -.02, .30), (-.08, -.05, .06), (-.02, -.12, .010), (.14, -.16, .010), (.24, -.11, .010))], .006, "ink", 4)
    p.box((.050, .150, .020), top @ V((.44, -.22, .011)), "ink", .004, turn=(top @ spin(25)).to_3x3())
    right = face_of((E, N), (E, S))
    ghost(p, right, N - 9.80, 1.46, .92, .58, False)
    p.box((.090, .070, .030), right @ V((N - 9.98, .84, .015)), "canvas", .004, turn=right.to_3x3())
    p.add(apto.monserrate(), right @ Matrix.Translation((N - 11.02, 1.62, 0)) @ spin(-3))
    # On the sofa, off the floor so that nobody gets caught behind it, the suitcase that would not shut.
    p.add(houses.rug(1.25, .95, "wool_red", ("canvas", "wool_dk"), 2), at(4.02, 10.28, 0, 88))
    p.add(open_case(), houses.north(LX + .84, N - .03) @ at(.335, -.545, .457, -2))
    return p


# -- nook --------------------------------------------------------------------------
def study():
    """Desk of the house: an old computer whose tower they took for its photographs."""
    p, rng = Part(), random.Random(15)
    a, b, y = RX + .02, LX - .10, NOOK + .012
    block(p, (a, b), (y, y + .47), (.715, .745), "wood_lt", .007)
    for x in (a + .035, b - .035):
        for k in (y + .035, y + .435):
            p.box((.045, .045, .715), (x, k, .3575), "wood", .006)
    block(p, (b - .36, b - .06), (y + .02, y + .44), (.45, .715), "wood", .006)
    for z in (.515, .645):
        block(p, (b - .345, b - .075), (y + .438, y + .452), (z - .055, z + .055), "wood_lt", .004)
        p.box((.05, .018, .018), (b - .21, y + .458, z), "chrome_dk", .003)
    m = at(a + .34, y + .20, .745, 172)
    q = Part()
    q.box((.24, .20, .022), (0, .02, .011), "bus_grey", .006)
    q.box((.38, .10, .33), (0, -.03, .200), "bus_grey", .016)
    q.box((.29, .22, .25), (0, .12, .200), "chrome", .020, taper=(.86, .86))
    face = frame((0, -.081, .205), (1, 0, 0), UP)
    flat(q, face, rect(-.160, .160, -.125, .125), "ink", .001)
    flat(q, face, rect(-.150, .150, -.115, .115), "glass", .002)
    flat(q, face, [(-.12, -.115), (-.07, -.115), (.05, .115), (.00, .115)], "glass_lt", .003)
    p.add(q, m)
    q = Part()
    q.box((.38, .13, .020), (0, 0, .010), "bus_grey", .004)
    for i in range(4):
        flat(q, Matrix.Translation((0, .042 - i * .027, .020)), rect(-.170, .170 if i < 3 else .06, -.010, .010), "plate", .0012)
    p.add(q, at(a + .33, y + .385, .745, 178))
    rod(p, [(a + .30, y + .05, .78), (a + .20, y + .020, .60), (a + .24, y + .03, .30), (a + .32, y + .10, .012), (a + .44, y + .22, .010)], .006, "ink", 4)
    for i, (c, t) in enumerate((("zocalo_red", 3), ("wool_blue", -6), ("wall_ochre", 8))):
        p.box((.20, .27, .024), (b - .20, y + .17, .758 + i * .0245), c, .004, turn=Matrix.Rotation(math.radians(t), 3, "Z"))
    p.add(houses.chair("wall_terra", "wood"), at(a + .40, y + .60, 0, 6))
    w = face_of((LX, NOOK), (RX, NOOK))
    p.add(printed(.42, .32, "DIPLOMA", ("AL MEJOR", "LECTOR", "DEL CURSO"), "zocalo_blue", tall=.040), w @ Matrix.Translation((.38, 1.58, 0)))
    ghost(p, w, .86, 1.60, .30, .38)
    p.add(houses.papers(rng, 4, .34), at(RX + .62, 7.20))
    return p


# -- laundry and bathroom ----------------------------------------------------------
def laundry():
    """Clothes that were still wet when they left."""
    p = Part()
    x0, x1, y0, y1 = RX, LX - T, S, NOOK - T
    chequer(p, x0, x1, y0, y1, ("canvas", "stone_lt"), .23)
    tiled(p, (((x0, y1), (x1, y1), []), ((x1, y1), (x1, y0), [ROPAS]), ((x1, y0), (x0, y0), []), ((x0, y0), (x0, y1), [])), (.35, .60, .85), ("plate", "wall_white"), ("cart_green", "wall_ochre"))
    ceiling(p, x0, x1, y0, y1, "canvas")
    p.add(apto.lavadero(), houses.west(x0, 5.635))
    p.add(apto.washing_machine(), houses.west(x0, 6.355) @ Matrix.Diagonal((1, .955, 1, 1)))
    stick = x0 + .335
    rod(p, [(stick, y0, 2.10), (stick, y1, 2.10)], .013, "plank_lt", 6)
    for y, c, dk, k in ((5.56, "canvas_red", "bus_red_dk", .66), (5.84, "plate", "wall_white_dk", 1), (6.16, "wall_blue", "wall_blue_dk", .66), (6.44, "cart_green", "cart_green_dk", .74)):
        p.add(apto.shirt(c, dk, k), at(stick, y, 2.113))
    m = face_of((x0, y0), (x0, y1))
    q = Part()
    block(q, (.12, 1.26), (1.294, 1.320), (0, .18), "wood_lt", .006)
    for u in (.22, 1.16):
        block(q, (u - .013, u + .013), (1.20, 1.295), (0, .13), "wood", 0)
    for u, w, h, c in ((.20, .16, .22, "wall_blue"), (.40, .09, .19, "plate"), (.86, .13, .16, "flower_pink")):
        block(q, (u, u + w), (1.32, 1.32 + h), (.04, .13), c, .010)
    p.add(q, m)
    apto.rose(p, 1.98, 6.0)
    return p


def toilet():
    """The one of 502, back at y = 0."""
    q = Part()
    q.box((.40, .17, .34), (0, -.10, .60), "plate", .020)
    q.box((.43, .20, .035), (0, -.105, .785), "plate", .010)
    q.box((.05, .02, .02), (-.12, -.195, .70), "chrome", .004)
    egg = lambda k, z, shift=0: [(.185 * k * math.sin(a), -.40 + shift - .235 * k * math.cos(a) * (1 if math.cos(a) > 0 else .72), z) for a in [math.tau * i / 10 for i in range(10)]]
    q.loft([egg(.62, 0, .06), egg(.60, .12, .06), egg(.98, .36), egg(1.0, .40)], "plate")
    q.loft([egg(1.03, .402), egg(1.03, .422), egg(.98, .430)], "wood_lt")
    q.box((.24, .16, .42), (0, -.15, .21), "plate", .015)
    return q


def basin():
    """Washbasin on its pedestal, back at y = 0."""
    q = Part()
    ring = lambda a, b, y, z: [(x * a, y + s * b, z) for x, s in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    q.loft([ring(.11, .09, -.17, 0), ring(.075, .07, -.16, .10), ring(.085, .08, -.16, .70)], "plate")
    top = Part()
    top.box((.46, .38, .13), (0, -.19, .775), "plate", .025)
    top.bm.normal_update()
    bowl = top.cut([f for f in top.bm.faces if f.normal.z > .9], [(-.16, -.30), (-.10, -.34), (.10, -.34), (.16, -.30), (.16, -.14), (.10, -.10), (-.10, -.10), (-.16, -.14)], "Z")
    bowl, _ = top.sink(bowl, (0, 0, -.09), "glass_lt")
    top.paint(bowl, "canvas")
    q.add(top)
    rod(q, [(0, -.055, .83), (0, -.055, .93), (0, -.13, .95), (0, -.15, .925)], .011, "chrome", 6)
    return q


def bathroom():
    """Basin and toilet on the bedroom's side, the shower across the end. The medicine chest
    hangs open: that they did pack."""
    p = Part()
    x0, x1, y0, y1 = B0, B1, S, PA - T
    chequer(p, x0, x1, y0, y1, ("zocalo_red", "plate"), .195)
    tiled(p, (((x0, y1), (x1, y1), [BATH]), ((x1, y1), (x1, y0), []), ((x1, y0), (x0, y0), []), ((x0, y0), (x0, y1), [])), colors=("arepa", "plate"), band=("zocalo_red", "wall_ochre"))
    dyed(p, wall_blue="zocalo_red")
    ceiling(p, x0, x1, y0, y1, "canvas")
    doorway(Part(), (p, None), "y", y1, PA, BATH, rim=.08)            # the shell keeps the lining
    p.add(toilet(), houses.west(x0, 6.24) @ Matrix.Diagonal((.90, .69, .98, 1)))
    p.add(basin(), houses.west(x0, 6.96) @ Matrix.Diagonal((.92, .72, 1, 1)))
    here = houses.west(x0, 6.96, 1.30)
    p.add(hollow(.38, .12, .48, .016, "plate", "canvas", .006), here)
    block(q := Part(), (-.172, .172), (-.108, -.014), (.235, .245), "plate", 0)
    q.lathe([(.020, 0), (.020, .055), (.012, .065)], 7, (-.09, -.06, .246), "wall_ochre")
    q.lathe([(.018, -.035), (.018, .035)], 7, (.05, -.06, .036), "aguamarina", axis="X")
    q.add(dyed(apto.picture(.36, .46, "plate", "glass_lt"), wood_lt="plate"), Matrix.Translation((-.19, -.122, .24)) @ spin(-150) @ Matrix.Translation((.19, 0, 0)) @ frame((0, 0, 0), (1, 0, 0), UP))
    p.add(q, here)
    # Shower: low kerb, half a curtain, one bottle nobody missed.
    k = 5.96
    block(p, (x0, x1), (k, k + .07), (0, .095), "zocalo_red", .010)
    quad(p, [(x0, y0, .012), (x1, y0, .012), (x1, k, .012), (x0, k, .012)], "canvas", UP)
    p.lathe([(.035, 0), (.035, .004), (0, .005)], 8, (.62, 5.56, .012), "steel_dk", caps=(False, False))
    rod(p, [(x0, k + .035, 2.05), (x1, k + .035, 2.05)], .010, "chrome", 6)
    rows = [[(x0 + .03 + .42 * j / 8, k + .035 + (.026 if j % 2 else -.022) * (1 + .3 * i), (2.04, 1.2, .16)[i]) for j in range(9)] for i in range(3)]
    sheet(p, rows[::-1], lambda i, j: "plate" if j % 3 else "wall_ochre")
    y = 5.58
    rod(p, [(x1, y, 1.98), (x1 - .14, y, 2.03), (x1 - .22, y, 1.96)], .012, "chrome", 6)
    p.lathe([(.022, .05), (.070, .015), (.070, 0), (0, 0)], 9, (x1 - .23, y, 1.91), "plate", caps=(True, False))
    for c in (y - .08, y + .08):
        p.lathe([(.028, 0), (.020, .03), (0, .032)], 7, (x1, c, 1.10), "chrome", axis="X", turn=Matrix.Rotation(math.pi, 3, "Z"), caps=(False, False))
    r, h = .125, .25                                                   # a bucket, dry to the bottom
    p.lathe([(r * .74, 0), (r * .98, h - .03), (r * 1.08, h - .03), (r * 1.08, h), (r * .97, h), (r * .70, .020)], 11, (.03, 5.47, .012), "yellow", colors=["yellow", "yellow", "yellow", "yellow", "yellow_dk"])
    p.add(apto.bottle("flower_pink", "plate", .030, .20), at(1.08, 5.38, .012))
    # Rail with one towel fewer than people, an empty roll.
    m = face_of((x1, y1), (x1, y0))
    rod(p, [m @ V((1.46, 1.44, .05)), m @ V((1.98, 1.44, .05))], .009, "chrome", 5)
    for u in (1.48, 1.96):
        rod(p, [m @ V((u, 1.44, 0)), m @ V((u, 1.44, .05))], .009, "chrome", 5)
    m = face_of((x0, y0), (x0, y1))
    p.lathe([(.018, -.047), (.018, .047)], 6, m @ V((1.20, .62, .062)), "card", axis="Y")
    rod(p, [m @ V(q) for q in ((1.135, .62, 0), (1.135, .62, .062), (1.265, .62, .062), (1.265, .62, 0))], .006, "chrome", 5)
    apto.rose(p, .55, 6.75)
    return p


# -- bedrooms ------------------------------------------------------------------------
def room(p, rng, floor, walls, colors, band, skirt="wood_dk", openings=()):
    """Floor, ceiling and dressed walls of a bedroom; `walls` lists (from, to, openings)."""
    planks(p, rng, floor)
    for a in floor:
        ceiling(p, *a)
    for a, b, own in walls:
        holes = [hole(a, b, o) for o in own]
        wall(p, a, b, colors, holes, room=openings)
        dress(p, a, b, holes, skirt, band)


def armoire_body():
    """The parents' wardrobe: a rail of empty hangers and the one dress she left."""
    w, d, h = ARMOIRE
    p = Part()
    p.add(hollow(w, d, h - .10, .030, "wood", "wood_lt", .010), Matrix.Translation((0, 0, .08)))
    block(p, (-w / 2 + .03, w / 2 - .03), (-d + .03, -.03), (0, .08), "wood_dk", 0)
    block(p, (-w / 2 - .03, w / 2 + .03), (-d - .050, 0), (h - .030, h + .015), "wood_dk", .012)
    block(p, (-w / 2 + .031, w / 2 - .031), (-d + .035, -.031), (.36, .382), "wood")
    rod(p, [(-w / 2 + .03, -d / 2, 1.60), (w / 2 - .03, -d / 2, 1.60)], .012, "chrome", 6)
    for x, turn in ((-.36, 78), (-.27, 96), (-.20, 84), (-.03, 104), (.06, 80), (.13, 92)):
        hanger(p, frame((x, -d / 2, 1.60), (math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0), UP))
    p.add(apto.shirt("flower_red", "flower_red", .82), at(.31, -d / 2, 1.613, 82))
    for x, c in ((-.22, "wool_lt"), (.20, "wool_blue")):
        p.add(shoe(c, "shoe_sole", .9), at(x, -.24, .112, 12))
    return p


ARMOIRE = (.94, .44, 1.84)


def armoire_door(side):
    """`side` is -1 for the left door as one faces it; hinge on the outer edge."""
    w, d, h = ARMOIRE
    q = leaf(w / 2 - .006, h - .16, [(.10, .60), (.72, 1.56)], ("wood_dk", "wood_lt", "wood"), .034, .070, (1,))
    q.lathe([(.008, 0), (.008, .014), (.018, .020), (.016, .034), (0, .036)], 7, (w / 2 - .042, .84, .017), "chrome", caps=(False, False))
    p = Part()
    m = frame((side * w / 2, -d - .018, .11), (1, 0, 0), UP)
    p.add(q, m if side < 0 else m @ Matrix.Diagonal((-1, 1, 1, 1)))
    return p, (side * w / 2, -d - .035, 0)


def bedroom_1():
    """The parents' room: a mattress without blankets, drawers turned out."""
    p, rng = Part(), random.Random(41)
    y0 = PB + T
    walls = (((W, N), (C1, N), [WINDOW_1]), ((C1, N), (C1, y0), []), ((C1, y0), (W, y0), [ALC1]), ((W, y0), (W, N), []))
    room(p, rng, [(W, C1, y0, N)], walls, ROSE, "zocalo_red", openings=(ALC1, WINDOW_1))
    doorway(Part(), (None, p), "y", PB, y0, ALC1)
    m = face_of(*walls[0][:2])
    a, b, c, d = hole(*walls[0][:2], WINDOW_1)
    window(p, m, (a, b, c, d))
    rod(p, [m @ V((a - .12, 2.235, .080)), m @ V((b + .12, 2.235, .080))], .012, "wood", 6)
    for u in (a - .10, b + .10):
        block(p, (W + u - .012, W + u + .012), (N - .095, N), (2.215, 2.255), "wood_dk", .004)
    drape(p, m, (a - .08, a + .30), (2.225, .96), .080, ("wool_red", "zocalo_red"), 8, .026, .20)
    # The bed, stripped; one pillow lost its case.
    p.add(bedstead(1.34, 1.92, ("wood", "wood_dk", "plank"), True, .90), at(W + .685, N - .02))
    p.add(pillow("canvas"), at(W + .38, N - .27, .461, 8))
    p.add(pillow("wool_lt"), at(W + 1.02, N - .30, .461, -14))
    drawer = hollow(.62, .34, .16, .014, "wood_lt", "wood", .004, top=True)
    for x, y, c, t in ((-.14, -.17, "canvas", 8), (.12, -.15, "lila", -16)):
        drawer.box((.24, .20, .05), (x, y, .055), c, .016, turn=Matrix.Rotation(math.radians(t), 3, "Z"))
    p.add(drawer, at(W + .82, 10.92, .4615, 24))
    p.add(garment("wall_ochre", 12, .42), at(W + .42, 10.62, .4615, 60))
    # Beside the door, out of sight from the passage: the wardrobe.
    p.add(armoire_body(), ARMOIRE_AT)
    # Drawers on the other wall, one of them on the bed.
    p.add(torre.drawers(.84, .36, .82, 4, ("wood", "wood_lt", "wood_dk"), (2,)), DRAWERS_AT)
    top = DRAWERS_AT @ Matrix.Translation((0, 0, .8345))
    p.add(houses.lace(.52, .30, .0, "wall_white", 4), top @ Matrix.Translation((0, -.03, 0)))
    p.box((.15, .10, .055), top @ V((-.22, -.19, .031)), "wood_dk", .006, turn=(top @ spin(12)).to_3x3())
    q = face_of(*walls[1][:2])
    p.add(apto.sacred_heart(), q @ Matrix.Translation((N - 10.72, 1.66, 0)))
    ghost(p, q, N - 9.92, 1.62, .24, .32, clean="wall_white")
    # The wedding photograph went with them; its nail and its shape stayed.
    q = face_of(*walls[3][:2])
    ghost(p, q, 10.92 - y0, 1.62, .62, .48, clean="wall_white")
    for x, y, turn, c, seed in ((-.80, 9.98, 30, "wall_blue", 21), (-1.42, 9.62, 160, "canvas", 22)):
        p.add(garment(c, seed, .42), at(x, y, 0, turn))
    for x, y, turn in ((-1.62, 9.34, 20), (-1.06, 9.74, 75)):
        hanger(p, at(x, y, .006, turn))
    p.add(shoe("wood_dk"), at(-.96, 10.62, 0, 130))
    apto.rose(p, (W + C1) / 2, 10.2)
    return p


ARMOIRE_AT = at(W + .60, PB + T + .005, 0, 180)
DRAWERS_AT = at(C1 - .005, 10.72, 0, -90)


def bunk():
    """Bunk bed: head at y = 0, reaching towards -y, open and with its ladder towards +x.
    The lower mattress went on the roof of the car."""
    p = Part()
    w, l, wood, dark = .90, 1.88, "blue_wood_lt", "blue_wood"
    for x in (-1, 1):
        for y in (-.035, -l + .035):
            p.box((.066, .066, 1.76), (x * (w / 2 - .035), y, .88), dark, .008)
        for z in ((.24, .36), (1.24, 1.36)):
            block(p, sorted((x * (w / 2 - .018), x * (w / 2 - .050))), (-l + .07, -.07), z, wood, .006)
    for y in (-.035, -l + .035):
        for z in ((.24, .36), (.62, .70), (1.24, 1.36), (1.60, 1.69)):
            block(p, (-w / 2 + .068, w / 2 - .068), (y - .014, y + .014), z, wood, .005)
    for i in range(8):
        y = -.16 - (l - .32) * i / 7
        block(p, (-w / 2 + .05, w / 2 - .05), (y - .045, y + .045), (.300, .320), "plank", 0)
    quad(p, [(-w / 2 + .05, -l + .08, 1.262), (w / 2 - .05, -l + .08, 1.262), (w / 2 - .05, -.08, 1.262), (-w / 2 + .05, -.08, 1.262)], "plank_dk", -UP)
    p.box((w - .12, l - .16, .15), (0, -l / 2, 1.345), "canvas", .030)
    for i in range(5):
        x = (w - .26) * ((i + .5) / 5 - .5)
        quad(p, [(x - .012, -l + .14, 1.4215), (x + .012, -l + .14, 1.4215), (x + .012, -.14, 1.4215), (x - .012, -.14, 1.4215)], "wall_blue", UP)
    # Guard rail as far as the ladder.
    for z in ((1.50, 1.56), (1.64, 1.70)):
        block(p, (w / 2 - .046, w / 2 - .022), (-l + .52, -.07), z, wood, .005)
    for y in (-l + .10, -l + .50):
        block(p, (w / 2 - .014, w / 2 + .022), (y - .018, y + .018), (0, 1.70), dark, .005)
    for i in range(5):
        block(p, (w / 2 - .008, w / 2 + .016), (-l + .118, -l + .482), (.24 + i * .24, .275 + i * .24), wood, .004)
    return p


def cyclist():
    """Poster of a climber of the eighties, without a face, in (u, v, n)."""
    p = paper(.46, .64, "wall_ochre", "canvas_red", .005)
    m = Matrix()
    flat(p, m, [(-.22, -.30), (.22, -.30), (.22, .06), (.10, .17), (.02, .09), (-.08, .20), (-.22, .02)], "hill_b", .0060)
    flat(p, m, [(-.22, -.30), (.22, -.30), (.22, -.13), (-.22, -.24)], "asphalt", .0070)
    tilt = Matrix.Translation((0, -.115, 0)) @ spin(14)
    for x in (-.105, .105):
        flat(p, tilt, round_points(x, 0, .072, 10), "ink", .0080)
        flat(p, tilt, round_points(x, 0, .058, 10), "bus_grey", .0088)
    for pts, c in (([(-.105, -.006), (-.105, .006), (.0, -.012), (.0, -.024)], "canvas_red"), ([(.0, -.024), (.012, -.018), (.080, .094), (.068, .100)], "canvas_red"), ([(-.045, .100), (-.032, .100), (.008, -.018), (-.004, -.018)], "canvas_red"),
                   ([(-.030, .115), (.010, .110), (.030, .020), (.014, -.020), (-.004, .020)], "adobe"), ([(-.060, .105), (-.010, .100), (.075, .175), (.040, .215)], "yellow"), ([(.050, .185), (.066, .175), (.098, .105), (.084, .100)], "adobe")):
        flat(p, tilt, pts, c, .0100)
    flat(p, tilt, round_points(.082, .222, .030, 8), "adobe", .0110)
    flat(p, tilt, [(.050, .222), (.060, .252), (.092, .258), (.114, .236), (.128, .226)], "plate", .0118)
    text(p, "SUBIDA", .062, Matrix.Translation((0, .262, 0)), "plate", 1.5, lift=.0075)
    return p


def bedroom_2():
    """Two boys: football, cycling and comics."""
    p, rng = Part(), random.Random(52)
    y0 = PB + T
    x0, x1 = C2, LX - T
    walls = (((x0, N), (x1, N), [WINDOW_2]), ((x1, N), (x1, y0), []), ((x1, y0), (x0, y0), [ALC2]), ((x0, y0), (x0, N), []))
    room(p, rng, [(x0, x1, y0, N)], walls, SKY, "yellow_lt", "plate", (ALC2, WINDOW_2))
    doorway(Part(), (None, p), "y", PB, y0, ALC2)
    m = face_of(*walls[0][:2])
    a, b, c, d = hole(*walls[0][:2], WINDOW_2)
    window(p, m, (a, b, c, d))
    rod(p, [m @ V((a - .02, 2.235, .080)), m @ V((b + .14, 2.235, .080))], .012, "plate", 6)
    block(p, (x0 + b + .108, x0 + b + .132), (N - .095, N), (2.215, 2.255), "plate", .004)
    drape(p, m, (b + .11, b - .22), (2.225, .84), .080, ("yellow_lt", "canvas", "cart_green"), 8, .026, .16)
    p.add(bunk(), BUNK_AT)
    p.add(dyed(houses.rag_doll(), flower_red="cart_green", hair="wood_dk"), BUNK_AT @ at(-.16, -.42, .3215, 60))
    # Desk along the wall, by the window.
    q = Part()
    block(q, (-.50, .50), (-.46, 0), (.66, .69), "wood_lt", .007)
    for x in (-1, 1):
        block(q, sorted((x * .50, x * .47)), (-.44, -.02), (0, .66), "wall_blue_dk", .005)
    block(q, (-.47, .47), (-.040, -.020), (.38, .66), "wall_blue_dk", 0)
    q.lathe([(.034, 0), (.038, .09), (.032, .09), (.031, .03)], 8, (-.36, -.12, .69), "canvas_red")
    for i, c in enumerate(("yellow", "cart_green", "ink")):
        rod(q, [(-.36 + .010 * i, -.12, .71), (-.375 + .022 * i, -.115 - .01 * i, .83)], .005, c, 4)
    q.add(dyed(houses.notebook("canvas_red"), zocalo_blue="glass_lt"), at(.02, -.24, .690, 8))
    for i, (c, t) in enumerate((("yellow_lt", 5), ("wall_terra", -8), ("aguamarina", 12))):
        q.box((.17, .24, .008), (.34, -.21, .695 + .0085 * i), c, 0, turn=Matrix.Rotation(math.radians(t), 3, "Z"))
        flat(q, at(.34, -.21, .695 + .0085 * i + .004, t), star(0, .02, .05, 8, .6), ("canvas_red", "yellow_lt", "wall_blue")[i], .0004)
    p.add(q, at(x1, N - .53, 0, -90))
    p.add(apto.wooden_chair(.86, "canvas_red", "wood"), at(x1 - .515, N - .56, 0, 90))
    # Beside the door: shelf of toys, with what mattered most already taken.
    q = hollow(.78, .30, .62, .024, "plate", "wall_blue", .008)
    block(q, (-.366, .366), (-.288, -.026), (.30, .322), "plate")
    for i, (c, tall) in enumerate((("canvas_red", .21), ("wall_ochre", .19), ("zocalo_green", .22), ("knit", .20))):
        block(q, (-.35 + i * .040, -.314 + i * .040), (-.25, -.08), (.323, .323 + tall), c, .003)
    for i, (x, z, c) in enumerate(((.08, .024, "yellow_lt"), (.19, .024, "cart_green"), (.13, .114, "canvas_red"), (.31, .024, "wall_blue"))):
        q.box((.088, .088, .088), (x, -.15, z + .045), c, .008, turn=Matrix.Rotation(.25 * i, 3, "Z"))
    q.add(apto.chiva(), at(.17, -.15, .322, 0) @ Matrix.Scale(.74, 4))
    p.add(q, houses.south(x0 + .41, y0 + .004))
    w = face_of(*walls[3][:2])
    p.add(dyed(apto.kite(), canvas_red="flower_pink"), w @ Matrix.Translation((.72, 1.86, .010)) @ spin(-18))
    # Behind the leaf: the kit bag that keeps it from opening all the way, and the ball.
    q = Part()
    q.lathe([(.115, -.27), (.140, -.24), (.140, .24), (.115, .27)], 8, (0, 0, .131), "zocalo_blue", axis="X")
    for x in (-.13, .13):
        q.lathe([(.143, x - .016), (.143, x + .016)], 8, (0, 0, .131), "canvas", axis="X", caps=(False, False))
    rod(q, [(-.13, -.03, .27), (-.10, -.05, .33), (.10, -.05, .33), (.13, -.03, .27)], .010, "canvas", 5)
    p.add(q, at(x1 - .262, y0 + .165) @ Matrix.Scale(.90, 4))
    p.add(torre.ball(.11), at(x1 - .125, y0 + .43))
    # The national shirt on a nail, the climber over the desk.
    e = face_of(*walls[1][:2])
    q = apto.shirt("yellow", "yellow_dk", .84)
    text(q, "10", .15, frame((0, -.044, -.30), (1, 0, 0), UP), "zocalo_blue", 1.5)
    p.add(q, at(x1 - .050, 10.05, 1.92, -90))
    p.box((.05, .014, .014), (x1 - .025, 10.05, 1.918), "iron")
    p.add(cyclist(), e @ Matrix.Translation((N - 11.30, 1.62, 0)) @ spin(1.5))
    ghost(p, e, N - 10.66, 1.60, .30, .40, False, "wall_white")
    p.add(garment("cart_green", 31, .36), at(1.36, 9.98, 0, 200))
    p.add(shoe("plate", "wall_blue", .62), at(1.12, 10.52, 0, 200))
    apto.rose(p, (x0 + x1) / 2, 10.2)
    return p


BUNK_AT = at(C2 + .46, N - .02)


def bedroom_3():
    """The grandmother's room, with an alcove round the corner for her altar. Neither the
    rocking chair nor the sewing machine fitted in any car."""
    p, rng = Part(), random.Random(63)
    y1 = PA - T
    walls = (((W, S), (W, PB), [WINDOW_3]), ((W, PB), (AX, PB), []), ((AX, PB), (AX, y1), []), ((AX, y1), (B3, y1), [ALC3]), ((B3, y1), (B3, S), []), ((B3, S), (W, S), []))
    room(p, rng, [(W, B3, S, y1), (W, AX, y1, PB)], walls, WATER, "plate", openings=(ALC3, WINDOW_3))
    corner(p, AX, y1, -1, -1, band="plate")
    doorway(Part(), (p, None), "y", y1, PA, ALC3, rim=.06)
    m = face_of(*walls[0][:2])
    a, b, c, d = hole(*walls[0][:2], WINDOW_3)
    window(p, m, (a, b, c, d), 2)
    rod(p, [m @ V((a - .12, 2.235, .080)), m @ V((b + .12, 2.235, .080))], .012, "wood", 6)
    for u in (a - .10, b + .10):
        block(p, (W, W + .095), (S + u - .012, S + u + .012), (2.215, 2.255), "wood_dk", .004)
    for us in ((a - .08, a + .22), (b + .08, b - .22)):
        drape(p, m, us, (2.225, .98), .080, ("rosado", "canvas"), 7, .024, .22)
    # Her bed: the mattress rolled up and tied, ready for a second trip.
    p.add(bedstead(.90, 1.86, ("wood_lt", "wood", "plank_lt"), False, .90), houses.west(W + .02, S + .475))
    roll = Part()
    roll.lathe([(.165, -.39), (.185, -.36), (.185, .36), (.165, .39)], 10, (0, 0, .185), "canvas", axis="Y")
    for s in (-1, 1):
        for r, c in ((.12, "wall_blue"), (.085, "canvas"), (.05, "wall_blue")):
            roll.lathe([(r, 0), (0, .001)], 10, (0, s * .3905, .185), c, axis="Y", turn=Matrix() .to_3x3() if s > 0 else Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
            r += .001
    for y in (-.17, .17):
        roll.lathe([(.189, y - .012), (.189, y + .012)], 10, (0, 0, .185), "plank_dk", axis="Y", caps=(False, False))
    p.add(roll, at(W + .36, S + .475, .306))
    p.add(pillow("rosado"), at(W + 1.10, S + .46, .306, 82))
    p.add(houses.sewing_machine(), SEWING_AT)
    rod(p, [SEWING_AT @ V((x, -.25, .10)) for x in (-.40, .40)], .009, "iron", 5)      # axle of the treadle
    # Rocking chair turned to the altar, a cushion of hers.
    p.add(houses.rocking_chair("wood_dk", "plank", "knit"), at(W + .345, 6.655, 0, 180) @ Matrix.Diagonal((.82, .78, .80, 1)))
    # The altar of the patron of those who drive.
    p.add(houses.console(.72, .32, .80, ("wood", "wood_lt", "wood_dk")), ALTAR_AT)
    p.add(houses.lace(.78, .35, .16, teeth=7), ALTAR_AT @ Matrix.Translation((0, 0, .8195)))
    n = face_of(*walls[1][:2])
    x = (W + AX) / 2
    q = torre.shrine()
    for f in q.bm.faces:                                               # its little lamp went out long ago
        if f.material_index == kit.GLOW:
            f.material_index, f[q.color] = 0, kit.NAMES.index("wall_white_dk")
    p.add(q, n @ Matrix.Translation((x - W, 1.10, 0)))
    for dx, dy, tall in ((-.25, -.12, .045), (-.17, -.22, .030), (.26, -.13, .060)):
        p.add(apto.candle(tall, .020, True, False), ALTAR_AT @ at(dx, dy, .823, 40 * dx))
    p.add(written(.32, .22, ("CUÍDANOS", "EN EL", "CAMINO"), random.Random(3), "wool_blue", tall=.046), n @ Matrix.Translation((x - W + .43, 1.52, 0)) @ spin(-3))
    e = face_of(*walls[2][:2])
    ghost(p, e, .62, 1.62, .30, .38, clean="wall_white")
    q = face_of(*walls[4][:2])
    p.add(houses.clock("wood", 3.4), q @ Matrix.Translation((y1 - 5.82, 1.78, 0)))
    p.add(houses.rug(.92, .60, "knit", ("canvas", "rosado"), 2), at(-1.63, 6.65, 0, 4))
    p.add(shoe("rosado", "canvas", .84), at(-1.78, 6.42, 0, 200))
    p.add(shoe("rosado", "canvas", .84), at(-1.66, 6.44, 0, 170))
    apto.rose(p, -1.5, 6.7)
    return p


SEWING_AT = at(B3 - .005, 5.835, 0, -90)
ALTAR_AT = at((W + AX) / 2, PB - .005)


# -- doors ------------------------------------------------------------------------------
def inner_door(opening, face, way, hinge, degrees=88, colors=WHITE, extra=None):
    """Leaf of a bedroom or bathroom: it lies in the wall's `face` and opens towards `way` of y.
    Returns the part, its hinge and the angle that opens it."""
    lo, hi, _ = opening
    w, h, t = hi - lo - .016, 2.10, .044
    p = leaf(w, h, [(.16, .92), (1.06, 1.96)], colors, t, .105)
    for s in (1, -1):
        knob(p, w - .058, 1.0, s * t / 2, "chrome", .7)
    if extra:
        extra(p, w, t / 2)
    x, s = (hi - .008, -1) if hinge == "hi" else (lo + .008, 1)
    q = Part()
    q.add(p, frame((x, face - way * (.005 + t / 2), .010), (s, 0, 0), UP))
    return q, (x, face - way * .005, 0), s * way * degrees


def keep_out(p, w, f):
    """The boys' notice, on the side of the passage."""
    m = Matrix.Translation((w / 2, 1.50, -f - .002)) @ spin(180, "Y")
    p.add(written(.34, .30, ("TOCAR", "ANTES DE", "ENTRAR"), random.Random(6), "canvas_red", "plate", .052), m @ spin(3))
    flat(p, m, star(.20, -.24, .045, 5, .5), "yellow_lt", .0085)
    flat(p, m, star(-.21, -.20, .035, 5, .5), "wall_blue", .0085)


def folding(side):
    """Leaves of the laundry: those of 502 seen in a mirror, so its left pair serves on the right."""
    mirror = Matrix.Translation((1.85, 3.68, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))
    return [apto.moved(part, mirror, pivot) for part, pivot in apto.door_ropas(-side)]


# -- the file ------------------------------------------------------------------------------
ROOMS = (("shell_503", shell), ("kitchen_503", kitchen), ("living_503", living), ("study_503", study), ("laundry_503", laundry), ("bathroom_503", bathroom),
         ("bedroom_1_503", bedroom_1), ("bedroom_2_503", bedroom_2), ("bedroom_3_503", bedroom_3))

# Marks: name -> (place, where it looks). Spots lie on the surface that carries what is found.
PANTRY_AT, FRIDGE_AT = at(E - .005, PANTRY, 0, -90), at(E - .05, FRIDGE, 0, -90)
MARKS = {
    "use_alacena_503": ((E - 1.05, PANTRY, 0), (1, 0)), "use_fridge_503": ((E - 1.25, FRIDGE - .05, 0), (1, 0)), "use_armario_503": ((W + .60, PB + T + 1.02, 0), (0, -1)),
    "light_living_503": ((3.78, N - .12, 1.60), (0, -1)), "light_bedroom_1_503": ((-1.45, N - .12, 1.60), (0, -1)),
    "light_bedroom_2_503": ((1.15, N - .12, 1.60), (0, -1)), "light_bedroom_3_503": ((W + .12, 6.40, 1.60), (1, 0)),
    "spot_pantry_503": (PANTRY_AT @ V((-.25, -.20, SHELVES[2] + .022)), (-1, 0)), "spot_pantry_low_503": (PANTRY_AT @ V((.24, -.20, SHELVES[1] + .022)), (-1, 0)),
    "spot_fridge_503": (FRIDGE_AT @ V((.10, -.28, .73)), (-1, 0)), "spot_shelf_503": ((E - .11, 7.53, 1.62), (-1, 0)), "spot_bar_503": ((4.24, 8.03, .986), (0, 1)),
    "spot_table_503": ((3.18, 10.30, .7435), (1, 0)), "spot_tv_503": ((4.87, 10.21, .5325), (-1, 0)), "spot_desk_503": ((RX + .665, 7.13, .7455), (0, 1)),
    "spot_laundry_503": ((RX + .34, 6.355, .9105), (1, 0)), "spot_shower_503": ((.62, 5.44, .012), (0, 1)), "spot_drawers_503": (DRAWERS_AT @ V((.22, -.19, .8380)), (-1, 0)),
    "spot_bed_1_503": ((W + 1.10, 10.30, .4615), (1, 0)), "spot_toys_503": ((C2 + .62, PB + T + .15, .621), (0, 1)), "spot_bunk_503": ((C2 + .46, 10.90, 1.4215), (1, 0)),
    "spot_altar_503": (ALTAR_AT @ V((.10, -.21, .8230)), (0, -1)), "spot_bed_3_503": ((W + 1.52, S + .47, .306), (0, 1)),
}
FOLDS = ("door_ropas_l_503", "door_ropas_r_503")


def movable():
    """Every leaf: (part, hinge, degrees about z that open it)."""
    door, pin, _ = apto.fridge_door()
    pieces = {
        "door_bathroom_503": inner_door(BATH, PA - T, -1, "hi", 92), "door_bedroom_1_503": inner_door(ALC1, PB + T, 1, "hi", 88),
        "door_bedroom_2_503": inner_door(ALC2, PB + T, 1, "hi", 72, extra=keep_out), "door_bedroom_3_503": inner_door(ALC3, PA - T, -1, "hi", 88),
        "fridge_door_503": (*apto.moved(door, FRIDGE_AT, pin), -100),
    }
    for side, key, angle in ((-1, "l", -88), (1, "r", 88)):
        part, pivot = apto.cupboard_door(side)
        pieces[f"alacena_door_{key}_503"] = (*apto.moved(dyed(part, blue_wood="green_wood", blue_wood_dk="green_wood_dk", blue_wood_lt="green_wood_lt"), PANTRY_AT, pivot), angle)
        part, pivot = armoire_door(side)
        # The one next to the door goes well past square: at 88 degrees both would shut a body in against the bed.
        pieces[f"armario_door_{key}_503"] = (*apto.moved(part, ARMOIRE_AT, pivot), angle if side > 0 else -170)
        for (part, pivot), more, degrees in zip(folding(side), ("", "_fold"), (-angle, 2 * angle)):
            pieces[f"door_ropas_{key}_503{more}"] = (part, pivot, degrees)
    return pieces


# Where the family left some leaves, in degrees like `open`: the extra `start`. A reader that does
# not know it finds every leaf shut.
START = {"fridge_door_503": -100, "armario_door_l_503": -88, "alacena_door_r_503": 35, "door_bedroom_1_503": -40, "door_bedroom_3_503": 30}


def build():
    torre.start()
    root = kit.empty("apto_503")
    objects = [root] + [make().finish(name, root) for name, make in ROOMS]
    for name, (part, pivot, degrees) in movable().items():
        obj = part.finish(name, root, at=pivot)
        obj["open"] = degrees
        if name in START:
            obj["start"] = START[name]
        objects.append(obj)
    for name, (place, look) in MARKS.items():
        mark = kit.empty(name)
        mark.parent = root
        mark.empty_display_type, mark.empty_display_size = "ARROWS", .25
        mark.location = place
        mark.rotation_euler.z = math.atan2(look[1], look[0]) + math.pi / 2
        objects.append(mark)
    for name in FOLDS:
        child, parent = bpy.data.objects[name + "_fold"], bpy.data.objects[name]
        child.parent = parent
        child.location = child.location - parent.location
    return objects


# -- pictures ---------------------------------------------------------------------------------
EYE = 1.65
VIEWS = {
    "entrance": ((3.07, 5.55, EYE), (3.35, 11.0, 1.05)), "hall": ((3.10, 4.55, EYE), (3.30, 9.0, 1.10)), "kitchen": ((3.05, 6.85, EYE), (4.9, 6.75, .95)), "kitchen_n": ((3.20, 5.75, EYE), (4.75, 8.1, .95)),
    "bar": ((3.45, 9.35, EYE), (4.75, 8.0, .90)), "living": ((3.75, 8.75, EYE), (3.30, 11.6, .75)), "table": ((4.30, 9.15, EYE), (2.6, 10.3, .95)), "living_s": ((3.72, 10.95, EYE), (3.05, 7.8, 1.0)), "tv": ((3.50, 9.50, EYE), (5.0, 10.6, .75)),
    "passage": ((2.95, 8.05, EYE), (-1.3, 7.95, 1.05)), "passage_e": ((-1.00, 8.01, EYE), (3.6, 7.75, 1.05)), "nook": ((2.35, 8.25, EYE), (1.75, 6.85, .90)), "laundry": ((2.50, 6.01, EYE), (1.40, 6.00, .95)),
    "bathroom": ((.72, 7.62, EYE), (.35, 5.4, .75)), "bath_back": ((.75, 5.72, EYE), (.05, 7.3, .95)),
    "bed1_door": ((-.72, 8.05, EYE), (-1.35, 11.6, .85)), "bed1": ((-.62, 9.35, EYE), (-2.4, 11.5, .60)), "bed1_back": ((-.80, 11.45, EYE), (-2.0, 8.9, .95)), "wardrobe": ((-1.75, 9.75, EYE), (-2.12, 8.8, 1.0)), "sofa": ((3.95, 9.95, EYE), (3.6, 11.8, .70)), "corner": ((3.30, 10.75, EYE), (4.8, 9.3, .55)), "bed1_e": ((-2.15, 9.55, EYE), (-.1, 10.8, .85)),
    "bed2_door": ((1.42, 8.05, EYE), (.95, 11.4, 1.0)), "bed2": ((1.45, 9.10, EYE), (.70, 11.6, .95)), "bed2_back": ((1.40, 11.35, EYE), (1.05, 8.8, .75)), "bed2_e": ((.40, 9.50, EYE), (2.3, 11.1, 1.0)),
    "bed3_door": ((-.76, 7.95, EYE), (-1.1, 5.6, .75)), "bed3": ((-.85, 7.05, EYE), (-2.5, 5.7, .65)), "alcove": ((-1.55, 6.55, EYE), (-2.1, 8.5, .95)), "bed3_back": ((-2.35, 7.75, EYE), (-.8, 5.6, .70)),
}


def staged(doors=True):
    """The delivered files as the game shows them: this flat, its door and the hallway."""
    parts = torre.bring("apto_503")
    tower = torre.bring("torre")
    for name, obj in tower.items():
        if obj.type == "MESH" and name not in ("hall_5", "door_503", "number_5", "lamp_hall_5"):
            obj.hide_render = True
    if doors:
        for obj in (*parts.values(), tower["door_503"]):
            if "open" in obj and not obj.name.startswith("armario_door_r"):
                obj.rotation_euler = (0, 0, math.radians(obj["open"]))
    bpy.context.view_layer.update()
    return parts


def daylight():
    """No lamp has burnt here for weeks: grey day from four windows and what the walls return."""
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("back yard")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value, back.inputs[1].default_value = (*kit.linear("C4D3DE"), 1), 1.5

    def lamp(place, look, power, color, wide, tall):
        data = bpy.data.lights.new("lamp", "AREA")
        data.energy, data.color, data.shape, data.size, data.size_y = power, kit.linear(color), "RECTANGLE", wide, tall
        obj = bpy.data.objects.new("lamp", data)
        obj.location, obj.rotation_euler = place, V(look).to_track_quat("-Z", "Z").to_euler()
        obj.visible_camera = obj.visible_glossy = False
        scene.collection.objects.link(obj)

    mark = lambda name: bpy.data.objects[name].matrix_world.translation
    for name, look, power, wide in (("light_living_503", (0, -1, -.40), 44, 1.7), ("light_bedroom_1_503", (0, -1, -.45), 26, 1.2), ("light_bedroom_2_503", (0, -1, -.45), 26, 1.2), ("light_bedroom_3_503", (1, 0, -.45), 26, 1.1)):
        lamp(mark(name), look, power, "DCE6EE" if "3" not in name[:16] else "F2E2C4", wide, 1.1)
    for x, y, power, size in ((3.7, 6.6, 15, 1.6), (3.7, 9.6, 7, 1.8), (.6, 8.0, 5, 1.0), (1.95, 6.1, 5, .5), (.5, 6.4, 6, .8), (-1.4, 10.0, 4, 1.4), (1.2, 10.0, 4, 1.2), (-1.5, 6.6, 3.5, 1.2), (-2.0, 7.9, 1.6, .7)):
        lamp((x, y, 2.40), (0, .001, -1), power, "9DB4D0", size, size)


def shoot(path, view, size=(960, 540), samples=24):
    apto.shoot(path, *VIEWS[view], size=size, samples=samples)
    bpy.context.scene.camera.data.clip_start = .05


def plan(path, samples=64):
    """From above without the ceilings, turned like the plan it follows: street on top."""
    keep = apto.X0, apto.X1, apto.Y0, apto.Y1, apto.ROOMS
    apto.X0, apto.X1, apto.Y0, apto.Y1, apto.ROOMS = W, E, S, N, ROOMS
    apto.plan(path, samples)
    apto.X0, apto.X1, apto.Y0, apto.Y1, apto.ROOMS = keep


def look(folder, wanted):
    staged()
    daylight()
    for name in sorted(wanted, key=lambda n: n == "top"):
        path = os.path.join(folder, f"503_{name}.png")
        plan(path, 32) if name == "top" else shoot(path, name)
        print("LOOK", path)


def preview():
    """Nine rooms on one sheet, and the plan."""
    staged()
    daylight()
    names, wide, tall = ("entrance", "kitchen", "living", "passage_e", "bathroom", "bed1", "bed2_door", "bed2_e", "bed3"), 800, 450
    with tempfile.TemporaryDirectory() as folder:
        sheet_ = numpy.zeros((3 * tall, 3 * wide, 4), numpy.float32)
        for i, name in enumerate(names):
            path = os.path.join(folder, name + ".png")
            shoot(path, name, (wide, tall), 96)
            image = bpy.data.images.load(path)
            row, column = 2 - i // 3, i % 3
            sheet_[row * tall:(row + 1) * tall, column * wide:(column + 1) * wide] = numpy.array(image.pixels[:], numpy.float32).reshape(tall, wide, 4)
        done = bpy.data.images.new("rooms", 3 * wide, 3 * tall)
        done.pixels[:] = sheet_.ravel()
        done.filepath_raw, done.file_format = os.path.join(kit.PREVIEWS, "apto_503.png"), "PNG"
        done.save()
    plan(os.path.join(kit.PREVIEWS, "apto_503_planta.png"), 96)


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2:])
    elif wanted[:1] == ["preview"]:
        preview()
    else:
        made = build()
        print("STATS", kit.stats(made))
        for o in made:
            if o.type == "MESH":
                print("STATS %-22s %6d" % (o.name, kit.stats([o])[0]))
        print("EXPORT", apto.export("apto_503", made))
