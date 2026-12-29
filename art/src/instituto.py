"""Pieces of the institute: what the state left standing when it went away in a hurry, the
station of the red buses, and the machines of the building. The rest of its furniture is
in universidad.py.

Every piece has its origin on the floor, in its middle unless it says otherwise. Metres, Z
up, fronts towards -Y.
"""
import math
import os
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import ayuelos
import kit
from ayuelos import GRASS, KERB, SQUARE, Wall, bar
from kit import GLASS, GLOW, Part

V = Vector


# -- what the army left ------------------------------------------------------------------------
def tent(long=8.0, wide=5.0, color="skirt", dark="skirt_dk"):
    """A field tent along Y, open at both ends, its flaps tied back. One walks through it."""
    part, x, eave, top = Part(), wide / 2, 1.95, 2.95
    y = long / 2
    outline = [(-x, 0), (-x * .94, eave), (0, top), (x * .94, eave), (x, 0)]
    for k in range(4):                                    # every bay a little lower in the middle
        y0, y1 = -y + long * k / 4, -y + long * (k + 1) / 4
        mid = (y0 + y1) / 2
        for (xa, za), (xb, zb) in zip(outline, outline[1:]):
            sag = .07 if min(za, zb) > .5 else 0
            for (p, q) in ((y0, mid), (mid, y1)):
                za0, zb0 = (za - (sag if p == mid else 0), zb - (sag if p == mid else 0))
                za1, zb1 = (za - (sag if q == mid else 0), zb - (sag if q == mid else 0))
                quad = [(xa, p, za0), (xa, q, za1), (xb, q, zb1), (xb, p, zb0)]
                part.face(quad[::-1], color if k % 2 else dark)
                part.face([(u * .985, v, w - .02) for u, v, w in quad], dark)
    for s in (-1, 1):
        for side in (-1, 1):                              # flaps of the ends, tied to the sides
            tri = [(side * x, s * y, 0), (side * x * .94, s * y, eave), (0, s * y, top), (side * x * .50, s * y, 1.95), (side * x * .62, s * y, 0)]
            part.face(tri, color)
            part.face([(u, v + .012, w) for u, v, w in tri[::-1]], color)
        bar(part, (0, s * (y - .1), 0), (0, s * (y - .1), top - .04), .035, "wood")
    for side in (-1, 1):
        for k in range(5):
            v = -y + .2 + (long - .4) * k / 4
            bar(part, (side * x * .94, v, eave - .05), (side * (x + .9), v, 0), .010, "wool_lt")
            bar(part, (side * (x + .9), v, 0), (side * (x + .9), v, .16), .02, "iron")
    return part


def cross(part, wall, u, v, size, color="wall_white", out=.02):
    """The sign of a first-aid post, green on white so that it belongs to nobody."""
    s, t = size / 2, size / 6
    wall.panel(u - s * 1.35, u + s * 1.35, v - s * 1.35, v + s * 1.35, color, out)
    wall.panel(u - s, u + s, v - t, v + t, "zocalo_green", out + .004)
    wall.panel(u - t, u + t, v - s, v + s, "zocalo_green", out + .008)


def sandbags(long=2.0, rows=4, seed=0):
    """A stretch of wall of sandbags along X."""
    part, rng = Part(), random.Random(seed)
    count = round(long / .5)
    for r in range(rows):
        for k in range(count + r % 2):
            x = -long / 2 + (k + (.5 if r % 2 == 0 else 0)) * long / count
            w = .48 if 0 < k < count or r % 2 == 0 else .25
            part.box((w, .34 + rng.uniform(-.02, .03), .19), (x + (.12 if r % 2 and k == 0 else -.12 if r % 2 and k == count else 0), rng.uniform(-.02, .02), .095 + .175 * r), rng.choice(("cover", "cover", "cover_dk", "wool_lt")), .055, turn=ayuelos.Z(rng.uniform(-4, 4)))
    return part


def flood(tall=5.2):
    """A tower of floodlights on its trailer. There is no power to light them."""
    part = Part()
    part.box((1.5, 2.2, .75), (0, 0, .72), "yellow", .04)
    part.box((1.3, .06, .4), (0, -1.12, .74), "ink")
    for x in (-.8, .8):
        part.lathe([(.32, -.10), (.32, .10)], 10, (x, .1, .32), "ink", "X")
        for y in (-1.0, 1.0):
            bar(part, (x * .9, y, .5), (x * 1.35, y * 1.25, .03), .03, "iron")
    bar(part, (0, -1.1, .5), (0, -2.0, .42), .04, "iron")
    part.lathe([(.09, 1.0), (.07, tall * .6), (.045, tall)], 6, color="steel")
    bar(part, (-.75, 0, tall), (.75, 0, tall), .035, "steel")
    for x in (-.6, .6):
        for z in (tall - .22, tall + .30):
            part.box((.52, .14, .38), (x, -.06, z), "iron", .02, turn=Matrix.Rotation(math.radians(-18), 3, "X"))
            part.box((.44, .02, .30), (x, -.145, z - .02), "lens", turn=Matrix.Rotation(math.radians(-18), 3, "X"))
    bar(part, (0, 0, tall - .22), (0, 0, tall + .4), .03, "steel")
    return part


def tunnel(long=15.0, wide=3.2, tall=2.5, torn=(3,)):
    """The quarantine tunnel along X: hoops with plastic between them, torn in places. Its
    floor is a strip of white mats."""
    part, x, y = Part(), long / 2, wide / 2
    arc = [(-y, 0), (-y, tall * .68), (-y * .62, tall), (y * .62, tall), (y, tall * .68), (y, 0)]
    bays = round(long / 1.5)
    for k in range(bays + 1):
        u = -x + long * k / bays
        for (a, za), (b, zb) in zip(arc, arc[1:]):
            bar(part, (u, a, za), (u, b, zb), .028, "steel")
    for (a, za) in arc[1:-1]:
        bar(part, (-x, a, za), (x, a, za), .018, "steel")
    for k in range(bays):
        u0, u1 = -x + long * k / bays + .03, -x + long * (k + 1) / bays - .03
        for j, ((a, za), (b, zb)) in enumerate(zip(arc, arc[1:])):
            if k in torn and j in (0, 1):
                quad = [(u0, a, za), (u0 + .5, a, za), (u0 + .25, (a + b) / 2, (za + zb) / 2), (u0, b, zb)]
            else:
                quad = [(u0, a, za), (u1, a, za), (u1, b, zb), (u0, b, zb)]
            part.face(quad, "glass_lt", GLASS)
            part.face([(p, q * .995, r - .004) for p, q, r in quad[::-1]], "glass_lt", GLASS)
        part.box((long / bays - .04, 1.5, .014), ((u0 + u1) / 2, 0, .008), "wall_white" if k % 2 else "bus_grey")
    return part


def strips(wide=1.9, tall=2.5, seed=0):
    """Strips of plastic that hang in a doorway, along X. One walks through them."""
    part, rng = Part(), random.Random(seed)
    for k in range(7):
        if rng.random() < .25:
            continue
        v, low = -wide / 2 + wide * k / 6, rng.uniform(.3, 1.2)
        quad = [(v - .14, 0, low), (v + .14, 0, low + rng.uniform(-.15, .15)), (v + .14, 0, tall), (v - .14, 0, tall)]
        part.face(quad, "glass_lt", GLASS)
        part.face([(a, .004, c) for a, _, c in quad[::-1]], "glass_lt", GLASS)
    return part


def fallen(long=5.4, tall=2.1):
    """A stretch of the fence that somebody pushed over, from its foot towards +Y."""
    part, rng = Part(), random.Random(3)
    for y in (.15, tall):
        bar(part, (0, y, .10), (long, y, .16), .025, "iron")
    for k in range(round(long / .16)):
        x = .08 + .16 * k
        bar(part, (x, .02, .07), (x + rng.uniform(-.06, .06), tall + .1, rng.uniform(.10, .20)), .012, "iron")
    for k in range(9):
        part.box((rng.uniform(.14, .34), rng.uniform(.10, .2), .10), (rng.uniform(0, long), rng.uniform(-.5, .1), .05), rng.choice(("tile_a", "tile_b", "tile_d")), .015, turn=ayuelos.Z(rng.uniform(0, 90)))
    return part


def cot(seed=0):
    """A camp bed with its blanket."""
    part, rng = Part(), random.Random(seed)
    part.box((.74, 1.9, .05), (0, 0, .42), "skirt", .015)
    for y in (-.8, 0, .8):
        bar(part, (-.36, y, .02), (.36, y, .40), .018, "wood")
        bar(part, (.36, y, .02), (-.36, y, .40), .018, "wood")
    part.box((.76, .9, .06), (.02, -.35, .465), ("wool", "trouser", "seat")[seed % 3], .02, turn=ayuelos.Z(rng.uniform(-8, 8)))
    part.box((.5, .3, .12), (0, .72, .49), "wool_lt", .04)
    return part


def chest(wide=1.0, color="skirt", mark=True):
    """A crate of the army's, shut."""
    part = Part()
    part.box((wide, .56, .46), (0, 0, .24), color, .015)
    part.box((wide + .03, .59, .06), (0, 0, .47), "skirt_dk", .01)
    for x in (-wide / 2 + .15, wide / 2 - .15):
        part.box((.05, .60, .48), (x, 0, .245), "iron")
    if mark:
        kit.text(part, "SANIDAD", .10, kit.frame((0, -.283, .25), (1, 0, 0), (0, 0, 1)), "plate", weight=1.4)
    return part


def bin_(color="yellow"):
    """A bin for what nobody should touch."""
    part = Part()
    part.box((.56, .56, .86), (0, 0, .47), color, .03, taper=(1.12, 1.12))
    part.box((.68, .68, .07), (0, 0, .94), "zocalo_red", .02)
    for x in (-.22, .22):
        part.lathe([(.07, -.03), (.07, .03)], 8, (x, .27, .07), "ink", "X")
    for k in range(3):
        a = math.tau * k / 3 + math.pi / 2
        part.lathe([(.055, 0), (.055, .006)], 9, (.075 * math.cos(a), -.303, .52 + .075 * math.sin(a)), "ink", "Y")
    return part


def suit(seed=0):
    """A white suit that somebody took off and let fall."""
    part, rng = Part(), random.Random(seed)
    for x, y, w, d, a in ((0, 0, .5, .6, 10), (-.36, .1, .5, .16, 40), (.36, .16, .5, .16, -30), (-.14, -.6, .18, .7, 6), (.18, -.58, .18, .7, -12)):
        part.box((w, d, .07), (x, y, .04), rng.choice(("paper", "wall_white")), .025, turn=ayuelos.Z(a))
    part.box((.28, .26, .12), (.02, .44, .07), "wall_white", .05)
    part.box((.18, .03, .07), (.02, .30, .10), "glass_lt", .01)
    return part


def notice(words, wide=1.6, tall=1.1, color="yellow", ink="ink"):
    """A board on two legs, as those in front of a check."""
    part = Part()
    for x in (-wide / 2 + .1, wide / 2 - .1):
        bar(part, (x, .04, 0), (x, .04, 1.0 + tall), .025, "iron")
    ayuelos.sign(part, words, wide, tall, (0, 0, .9 + tall / 2), 0, color, ink, min(.22, wide / max(map(len, words)) * 1.15))
    return part


# -- the lobby -----------------------------------------------------------------------------------
def arch():
    """The arch that everybody had to walk through; it has been dead for weeks."""
    part = Part()
    for x in (-.55, .55):
        part.box((.16, .60, 2.15), (x, 0, 1.075), "bus_grey", .02)
        for k in range(5):
            part.box((.02, .10, .10), (x * .86, -.12, .4 + .34 * k), "ink")
    part.box((1.26, .60, .26), (0, 0, 2.24), "seat", .02)
    part.box((.5, .02, .12), (0, -.31, 2.24), "ink")
    return part


def scanner():
    """The machine for bags, along X: a belt through a box, its cover torn off."""
    part = Part()
    part.box((3.0, .74, .10), (0, 0, .62), "ink", .01)
    part.box((3.0, .82, .08), (0, 0, .54), "steel", .01)
    for x in (-1.35, -.45, .45, 1.35):
        for y in (-.34, .34):
            bar(part, (x, y, 0), (x, y, .52), .03, "iron")
    for y in (-.46, .46):
        part.box((1.2, .10, .90), (0, y, 1.0), "bus_grey", .02)
    part.box((1.2, 1.02, .12), (0, 0, 1.48), "seat", .02)
    for k in range(5):
        for x in (-.6, .6):
            part.box((.02, .13, .46), (x, -.30 + .15 * k, .92), "ink")
    part.box((.52, .40, .05), (-.3, -.72, .70), "bus_grey", .01, turn=Matrix.Rotation(math.radians(70), 3, "X"))
    for k, c in enumerate(("red_light", "amber", "wall_blue")):
        bar(part, (.1 + .08 * k, -.5, 1.1), (.0 + .15 * k, -.72, .7 - .1 * k), .009, c)
    part.box((.5, .06, .36), (.2, .1, 1.76), "ink", .01)
    return part


def reception(long=4.6):
    part = Part()
    part.box((long, .70, 1.02), (0, 0, .51), "wood", .02)
    part.box((long + .1, .86, .06), (0, -.02, 1.05), "stone_lt", .015)
    part.box((long - .3, .02, .34), (0, -.36, .55), "wall_blue_dk")
    kit.text(part, "INFORMACIÓN", .20, kit.frame((0, -.375, .55), (1, 0, 0), (0, 0, 1)), "plate", weight=1.3)
    for x in (-1.3, .9):
        part.box((.46, .04, .30), (x, .10, 1.30), "ink", .012)
        part.box((.05, .05, .12), (x, .12, 1.12), "ink")
    return part


def wheelchair():
    part = Part()
    part.box((.44, .42, .05), (0, 0, .48), "wall_blue_dk", .012)
    part.box((.44, .04, .42), (0, .22, .74), "wall_blue_dk", .012)
    for x in (-.27, .27):
        ring = [(x, .08 + .29 * math.cos(math.tau * k / 12), .30 + .29 * math.sin(math.tau * k / 12)) for k in range(12)]
        part.sweep(SQUARE(.014), ring, "ink", up=(1, 0, 0), closed=True)
        for k in range(3):
            a = math.pi * k / 3
            bar(part, (x, .08 - .28 * math.cos(a), .30 - .28 * math.sin(a)), (x, .08 + .28 * math.cos(a), .30 + .28 * math.sin(a)), .006, "chrome")
        part.lathe([(.075, -.015), (.075, .015)], 8, (x * .9, -.30, .08), "ink", "X")
        bar(part, (x * .85, .22, .10), (x * .85, .24, .98), .013, "chrome")
        bar(part, (x * .85, -.20, .68), (x * .85, .22, .68), .016, "ink")
        bar(part, (x * .7, -.22, .46), (x * .7, -.42, .12), .013, "chrome")
        part.box((.15, .16, .02), (x * .6, -.46, .12), "ink")
    return part


# -- offices and laboratories ----------------------------------------------------------------------
def servers(seed=0):
    part, rng = Part(), random.Random(seed)
    part.box((.62, .86, 2.0), (0, 0, 1.0), "ink", .015)
    for k in range(11):
        part.box((.54, .02, .11), (0, -.435, .18 + .165 * k), "iron_lt" if k % 3 else "steel_dk")
        if rng.random() < .5:
            part.box((.03, .02, .02), (.2, -.447, .20 + .165 * k), "green_wood_lt")
    return part


def meeting(long=5.0):
    part = Part()
    part.box((long, 1.35, .06), (0, 0, .74), "wood", .02)
    for x in (-long / 2 + .8, long / 2 - .8):
        part.box((.5, .7, .70), (x, 0, .36), "wood_dk", .02)
    return part


def centrifuge():
    part = Part()
    part.box((.52, .56, .34), (0, 0, .17), "bus_grey", .03)
    part.lathe([(.22, .34), (.21, .42), (.05, .44)], 10, color="glass_lt")
    part.box((.30, .02, .08), (0, -.285, .20), "ink")
    return part


def safety():
    """A cabinet with a glass front and holes for the arms: where the virus was handled."""
    part = Part()
    part.box((1.7, .85, .80), (0, 0, .42), "bus_grey", .015)
    part.box((1.7, .85, .55), (0, 0, 2.02), "bus_grey", .015)
    for x in (-.81, .81):
        part.box((.08, .85, .96), (x, 0, 1.28), "bus_grey")
    part.box((1.6, .05, .96), (0, .38, 1.28), "steel")
    part.face([(-.77, -.40, .84), (.77, -.40, .84), (.77, -.32, 1.75), (-.77, -.32, 1.75)], "glass_lt", GLASS)
    for x in (-.38, .38):
        part.lathe([(.15, 0), (.15, .03)], 10, (x, -.39, 1.10), "ink", "Y")
        part.lathe([(.11, 0), (.08, .30)], 8, (x, -.08, 1.06), "yellow", "Y")
    part.box((.5, .02, .12), (.4, -.43, 2.0), "ink")
    return part


def vault():
    """The deep-freeze chest of the cold room, where the dose will be. Its lid is up."""
    part = Part()
    part.box((1.5, .86, .92), (0, 0, .48), "steel", .03)
    part.box((1.36, .72, .02), (0, 0, .945), "glass_lt")
    part.box((1.5, .10, .86), (0, .48, 1.36), "steel", .03, turn=Matrix.Rotation(math.radians(-8), 3, "X"))
    for x in (-.45, 0, .45):
        for y in (-.16, .16):
            part.box((.30, .22, .10), (x, y, .985), "wall_blue" if x else "paper", .01)
    part.box((.44, .03, .18), (.4, -.44, .66), "ink", .006)
    part.box((.05, .02, .05), (.52, -.458, .68), "wall_blue", slot=GLOW)
    kit.text(part, "-70", .12, kit.frame((-.2, -.434, .66), (1, 0, 0), (0, 0, 1)), "wall_blue_dk", weight=1.4)
    return part


def machine_room(seed=0):
    """A boiler with its pipes."""
    part = Part()
    part.box((1.5, 1.1, .12), (0, 0, .06), "stone")
    part.lathe([(.52, .12), (.52, 1.7), (.30, 1.95)], 10, color="zocalo_red" if seed % 2 else "steel_dk")
    for a, z in ((0, .6), (0, 1.3)):
        part.lathe([(.55, z), (.55, z + .06)], 10, color="iron")
    part.sweep(SQUARE(.06), [(.45, 0, 1.5), (.9, 0, 1.5), (.9, 0, 2.7)], "wall_blue_dk", up=(0, 1, 0))
    part.sweep(SQUARE(.06), [(-.45, 0, .5), (-.9, 0, .5), (-.9, 0, 2.7)], "steel", up=(0, 1, 0))
    part.box((.30, .10, .40), (0, -.55, 1.0), "bus_grey", .01)
    return part


def generator():
    """The generator that ran dry."""
    part = Part()
    part.box((2.6, 1.2, 1.35), (0, 0, .78), "wall_blue_dk", .04)
    part.box((2.7, 1.3, .12), (0, 0, .06), "iron", .02)
    for k in range(6):
        part.box((.9, .02, .07), (-.6, -.61, .5 + .14 * k), "ink")
    part.box((.5, .03, .45), (.75, -.61, 1.0), "steel", .01)
    bar(part, (1.0, .3, 1.4), (1.0, .3, 1.95), .06, "iron")
    return part


def pallet(seed=0, boxes=5):
    """A pallet with cartons, for the loading bay."""
    part, rng = Part(), random.Random(seed)
    for k in range(5):
        part.box((.18, 1.0, .025), (-.42 + .21 * k, 0, .13), "plank")
    for y in (-.4, 0, .4):
        part.box((1.02, .10, .10), (0, y, .06), "plank_dk")
    for k in range(boxes):
        part.box((.46, .44, .36), (-.24 + .48 * (k % 2), -.23 + .46 * (k // 2 % 2), .325 + .365 * (k // 4)), rng.choice(("card", "card_dk")), .01, turn=ayuelos.Z(rng.uniform(-4, 4)))
    return part


def bunk():
    """A pair of lockers."""
    part = Part()
    for k in range(3):
        x = -.36 + .36 * k
        part.box((.35, .48, 1.8), (x, 0, .92), "wall_green", .01)
        part.box((.30, .02, 1.68), (x, -.245, .92), "wall_green_dk", .006)
        for z in (1.5, 1.56, 1.62):
            part.box((.18, .01, .02), (x, -.258, z), "ink")
        part.box((.02, .03, .10), (x + .11, -.26, .95), "chrome")
    return part


def card():
    """A badge that opens doors which have no power now."""
    part = Part()
    part.box((.09, .055, .004), (0, 0, .004), "plate", .001)
    part.box((.09, .014, .005), (0, .018, .0045), "zocalo_red")
    part.box((.022, .026, .0055), (-.028, -.006, .0045), "wall_blue_dk")
    return part


# -- Calle 26 ----------------------------------------------------------------------------------------
def station(long=40.0, wide=4.0):
    """The red buses' station along X: a red roof over glass, open at both ends, with the
    turnstiles at the west one and doors that stopped half way."""
    part, x, y, tall = Part(), long / 2, wide / 2, 3.1
    part.box((long + 2.4, wide + 1.3, .20), (0, 0, tall + .10), "bus_red", .05)
    part.box((long + 1.4, wide * .5, .34), (0, 0, tall + .36), "bus_red_dk", .05)
    part.box((long, wide - .1, .03), (0, 0, tall - .02), "wall_white")
    bays = round(long / 4)
    for s in (-1, 1):
        front = Wall(part, (-x if s < 0 else x, s * y), (x if s < 0 else -x, s * y))
        for k in range(bays + 1):
            u = long * k / bays
            front.slab(max(0, u - .08), min(long, u + .08), 0, tall, "steel_dk", .06, -.10)
        for k in range(bays):
            u0, u1 = long * k / bays + .08, long * (k + 1) / bays - .08
            door = k % 3 == 1
            front.slab(u0, u1, 2.45, tall, "wall_white", .02, -.05)
            front.slab(u0, u1, 0, .10 if door else .45, "steel", .03, -.06)
            low = .10 if door else .45
            spans = [(u0, u0 + 1.25), (u1 - 1.25, u1)] if door else [(u0, u1)]
            for a, b in spans:
                gone = (k * 5 + s) % 7 == 2 and not door
                points = [(a, low), (b, low), (b, low + .4), ((a + b) / 2, low + .9), (a, low + .5)] if gone else [(a, low), (b, low), (b, 2.45), (a, 2.45)]
                part.face([front.at(u, v, -.02) for u, v in points], "glass_lt", GLASS)
                part.face([front.at(u, v, -.026) for u, v in points[::-1]], "glass_lt", GLASS)
                if door:
                    front.slab(b - .04 if a == u0 else a, b if a == u0 else a + .04, low, 2.45, "bus_red", .0, -.05)
            if door:                                       # boards across the gap, so that nobody falls onto the road
                front.slab(u0 + 1.2, u1 - 1.2, .95, 1.03, "yellow", .02, -.05)
                front.slab(u0 + 1.2, u1 - 1.2, .45, .53, "yellow", .02, -.05)
        for k in (1, 6):
            front.slab(4.0 * k + .3, 4.0 * k + 3.7, 2.55, 3.0, "ink", .06, 0, .01)
            front.words("INSTITUTO", 4.0 * k + 2, 2.77, .28, "led", .065, slot=0)
    for k in range(4):                                     # the turnstiles, at the west end
        part.box((.9, .16, .95), (-x + 2.2, -y + .55 + (wide - 1.1) * k / 3, .48), "bus_grey", .02)
        part.box((.92, .18, .05), (-x + 2.2, -y + .55 + (wide - 1.1) * k / 3, .97), "bus_red", .01)
    for k in range(4):
        part.box((2.0, .38, .06), (-x + 9 + 8 * k, y - .55, .46), "steel", .01)
        for a in (-.8, .8):
            bar(part, (-x + 9 + 8 * k + a, y - .55, 0), (-x + 9 + 8 * k + a, y - .55, .44), .03, "iron")
    return part


def helipad(r=9.0):
    """The circle and its letter, painted flat."""
    part, n, z = Part(), 40, 0.0
    ring = lambda rad, k: (rad * math.cos(math.tau * k / n), rad * math.sin(math.tau * k / n), z)
    for k in range(n):
        part.face([ring(r - .55, k), ring(r, k), ring(r, k + 1), ring(r - .55, k + 1)], "yellow")
        if k % 2 == 0:
            part.face([ring(r - 1.5, k), ring(r - 1.25, k), ring(r - 1.25, k + 1), ring(r - 1.5, k + 1)], "plate")
    for x0, x1, y0, y1 in ((-2.3, -1.3, -3, 3), (1.3, 2.3, -3, 3), (-1.3, 1.3, -.5, .5)):
        part.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "plate")
    return part


def windsock():
    part = Part()
    part.lathe([(.07, 0), (.045, 4.6)], 6, color="steel")
    path = [(0, 0, 4.45), (.6, 0, 4.30), (1.2, 0, 3.95), (1.7, 0, 3.45)]
    for k, (a, b) in enumerate(zip(path, path[1:])):
        r0, r1 = .24 - .05 * k, .19 - .05 * k
        part.sweep(SQUARE(1.0), [a, b], "orange" if k % 2 == 0 else "plate", up=(0, 1, 0), scale=[r0, r1])
    return part


def flagpole(tall=8.0, color="yellow"):
    part = Part()
    part.box((.8, .8, .3), (0, 0, .15), "stone", .03)
    part.lathe([(.07, .3), (.04, tall)], 6, color="steel")
    return part


# -- the grounds -------------------------------------------------------------------------------------
def eucalyptus(seed=1, tall=15.0):
    """A tall one with a pale bare trunk and its leaves in few thin clouds, high up."""
    part, rng = Part(), random.Random(seed)
    lean = V((rng.uniform(-.8, .8), rng.uniform(-.8, .8), 0))
    ring = lambda c, r, h, n=6: [(c.x + r * math.cos(math.tau * i / n), c.y + r * math.sin(math.tau * i / n), h) for i in range(n)]
    trunk = [ring(lean * (t ** 1.4), r, tall * t) for t, r in ((0, .30), (.04, .22), (.35, .17), (.65, .11), (.92, .04))]
    part.loft(trunk, "stone_lt", caps=(False, True))
    for k in range(5):                                    # bark that comes off in strips
        a, h = rng.uniform(0, math.tau), rng.uniform(.4, tall * .4)
        c = lean * ((h / tall) ** 1.4)
        part.box((.12, .05, rng.uniform(.6, 1.4)), (c.x + .2 * math.cos(a), c.y + .2 * math.sin(a), h + .3), rng.choice(("adobe_dk", "wool", "stone_dk")), turn=ayuelos.Z(math.degrees(a) + 90))
    for k in range(7):
        t = .46 + .54 * k / 6
        a, far = 2.4 * k + rng.uniform(-.3, .3), (1.5 - 1.1 * abs(t - .62)) * tall / 15 * (0 if k == 6 else 1)
        c = lean * (t ** 1.4) + V((far * math.cos(a), far * math.sin(a), 0))
        r, h, z = rng.uniform(1.0, 1.5) * tall / 15 * (1 if k < 6 else .75), rng.uniform(1.5, 2.3) * tall / 15, tall * t
        if k < 6:
            bar(part, (*(lean * ((t - .1) ** 1.4))[:2], z - tall * .09), (c.x, c.y, z), .035, "stone_lt")
        jag = lambda rad, up: [(c.x + rad * rng.uniform(.8, 1.2) * math.cos(math.tau * i / 7), c.y + rad * rng.uniform(.8, 1.2) * math.sin(math.tau * i / 7), z + up) for i in range(7)]
        part.loft([jag(r * .35, -h * .55), jag(r, -h * .1), jag(r * .8, h * .3), jag(r * .2, h * .6)], ("wall_green_dk", "hill_b", "zocalo_green", "leaf_dk")[(k + seed) % 4])
    return part


def truck(cover=True):
    """An army lorry, seven metres long, front to -Y: cab, bed with its canvas, six wheels."""
    part, body, dark = Part(), "skirt", "skirt_dk"
    part.box((1.0, 6.6, .22), (0, .2, .82), "iron", .02)
    part.box((2.2, 1.5, .62), (0, -2.55, 1.28), body, .06)                      # bonnet
    part.box((2.3, 1.45, 1.35), (0, -1.45, 1.72), body, .06)                    # cab
    part.box((2.0, .04, .60), (0, -2.19, 2.04), "glass")
    for x in (-1.16, 1.16):
        part.box((.03, .95, .52), (x, -1.45, 2.06), "glass")
        part.box((.04, .06, .30), (x * 1.13, -2.15, 1.95), "iron")
        part.box((.42, 1.3, .10), (x * .82, -2.75, 1.12), dark, .03)
        part.box((.26, .05, .26), (x * .72, -3.32, 1.28), "lens", .04)
    for k in range(6):
        part.box((1.15, .03, .05), (0, -3.315, 1.08 + .09 * k), "iron")
    part.box((2.3, .22, .28), (0, -3.42, .80), dark, .03)
    part.box((2.4, 3.9, .16), (0, 1.35, 1.08), dark, .02)                       # bed
    for x in (-1.17, 1.17):
        part.box((.06, 3.9, .62), (x, 1.35, 1.45), body, .01)
        for k in range(5):
            part.box((.05, .10, .66), (x * 1.03, -.45 + .9 * k, 1.44), dark)
    part.box((2.4, .06, .62), (0, -.57, 1.45), body)
    if cover:
        arc = [(-1.18, 1.7), (-1.18, 2.55), (-.72, 2.95), (.72, 2.95), (1.18, 2.55), (1.18, 1.7)]
        for k in range(4):
            y0, y1 = -.58 + .97 * k, -.58 + .97 * (k + 1)
            for (a, u), (b, v) in zip(arc, arc[1:]):
                quad = [(a, y0, u), (b, y0, v), (b, y1, v), (a, y1, u)]
                part.face(quad, "hill_d" if k % 2 else body)
                part.face([(p * .985, q, r - .015) for p, q, r in quad[::-1]], dark)
        part.face([(a, -.585, u) for a, u in arc], body)
    for y in (-2.6, .9, 2.2):
        for x in (-.98, .98):
            part.lathe([(.50, -.15), (.50, .15)], 12, (x, y, .50), "rubber", "X")
            part.lathe([(.24, -.165), (.24, .165)], 8, (x, y, .50), "iron_lt", "X")
    return part


def shield(part, wall, u, v, r=1.0):
    """The institute's own: a drop over three hills, in a ring. It copies nobody's."""
    ring = lambda q, n=20: [(u + q * math.cos(math.tau * k / n), v + q * math.sin(math.tau * k / n)) for k in range(n)]
    put = lambda points, color, out: part.face([wall.at(a, b, out) for a, b in points], color)
    put(ring(r), "wall_blue_dk", .030)
    put(ring(r * .88), "wall_white", .036)
    put(ring(r * .80), "wall_blue", .042)
    for a, b, h, color in ((-.66, .10, -.02, "hill_d"), (-.10, .66, .04, "hill_d"), (-.42, .42, .16, "zocalo_green")):
        put([(u + r * a, v - r * .42), (u + r * b, v - r * .42), (u + r * (a + b) / 2, v + r * h)], color, .046 if color == "hill_d" else .050)
    drop = [(u, v + r * .66)] + [(u + r * .20 * math.cos(t), v + r * .24 + r * .20 * math.sin(t)) for t in (math.radians(20 - 220 * k / 8) for k in range(9))]
    put(drop[::-1], "wall_white", .056)


def monument(words=("INSTITUTO DE", "SALUD PÚBLICA")):
    """The name of the place on a low wall of concrete by the avenue, front to -Y."""
    part = Part()
    part.box((9.0, .5, 1.9), (0, 0, .95), "stone_lt", .03)
    part.box((9.3, .8, .25), (0, 0, .12), "stone_dk", .02)
    part.box((2.6, .62, 2.7), (-3.4, 0, 1.35), "tile_b", .03)
    front = Wall(part, (-4.7, -.31), (-2.1, -.31))
    shield(part, front, 1.3, 1.6, .85)
    for k, line in enumerate(words):
        kit.text(part, line, .52, kit.frame((1.2, -.262, 1.30 - .78 * k), (1, 0, 0), (0, 0, 1)), "wall_blue_dk", weight=1.5)
    return part


def tube(long=1.3):
    """A lamp of the ceiling, hanging a little: its light looks down. Origin at the ceiling."""
    part = Part()
    part.box((long, .22, .07), (0, 0, -.10), "bus_grey", .01)
    for x in (-long * .35, long * .35):
        part.box((.02, .02, .07), (x, 0, -.035), "iron")
    part.box((long - .10, .12, .035), (0, 0, -.15), "plate", slot=GLOW)
    return part


def emergency():
    """The green light over a way out, on a battery: on a wall that looks to -Y."""
    part = Part()
    part.box((.46, .08, .22), (0, -.04, 0), "bus_grey", .01)
    part.box((.40, .02, .16), (0, -.085, 0), "cart_green", slot=GLOW)
    return part


def condenser(seed=0):
    """What cools the cold room, outside on its base."""
    part = Part()
    part.box((1.5, 1.0, .14), (0, 0, .07), "stone")
    part.box((1.3, .80, 1.1), (0, 0, .70), "bus_grey", .02)
    for x in (-.32, .32):
        part.lathe([(.26, 0), (.26, .02)], 10, (x, -.41, .74), "iron", "Y")
    bar(part, (.5, .4, .9), (.5, .75, .9), .04, "steel")
    bar(part, (.3, .4, .7), (.3, .75, .7), .03, "wall_blue_dk")
    return part
