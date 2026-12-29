"""Pieces of the university: what stands in its rooms and on its lawns. The institute takes
most of its furniture from here too.

Every piece has its origin on the floor, in its middle unless it says otherwise. Metres, Z
up, fronts towards -Y. Slogans and murals are our own, and name nobody.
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
BOOKS = ("zocalo_red", "wall_blue_dk", "zocalo_green", "wool", "wall_ochre_dk", "seat", "knit", "paper", "trouser", "tile_b", "green_wood_lt", "wool_lt")


def legs(part, x, y, tall, r=.02, color="iron", foot=0.0):
    for a in (-1, 1):
        for b in (-1, 1):
            bar(part, (a * x, b * y, foot), (a * x, b * y, tall), r, color)


# -- rooms: to sit and to write ---------------------------------------------------------------
def pupitre(color="plank"):
    """The desk of every classroom: a chair with a board for the right arm."""
    part = Part()
    legs(part, .20, .19, .44, .014)
    part.box((.44, .42, .035), (0, 0, .455), color, .01)
    for x in (-.19, .19):
        bar(part, (x, .20, .44), (x, .25, .84), .014, "iron")
    part.box((.44, .03, .24), (0, .245, .74), color, .01)
    bar(part, (.22, .14, .44), (.24, .0, .70), .014, "iron")
    part.box((.30, .58, .03), (.20, -.18, .715), "plank_lt", .01)
    return part


def table(long=1.6, wide=.8, tall=.75, top="plank_lt", leg="iron"):
    part = Part()
    part.box((long, wide, .045), (0, 0, tall - .022), top, .01)
    legs(part, long / 2 - .08, wide / 2 - .08, tall - .04, .024, leg)
    return part


def chair(color="wall_blue_dk", leg="iron"):
    part = Part()
    legs(part, .19, .19, .44, .014, leg)
    part.box((.44, .43, .045), (0, 0, .455), color, .012)
    part.box((.42, .035, .32), (0, .21, .76), color, .012)
    for x in (-.17, .17):
        bar(part, (x, .20, .46), (x, .215, .66), .014, leg)
    return part


def stool():
    part = Part()
    part.lathe([(.17, .60), (.17, .65)], 8, color="wood")
    for k in range(3):
        a = math.tau * k / 3
        bar(part, (.08 * math.cos(a), .08 * math.sin(a), .6), (.2 * math.cos(a), .2 * math.sin(a), 0), .014, "steel_dk")
    return part


def office(screen=True, seed=0):
    """An office desk with its drawers, a screen that is off, papers."""
    part, rng = Part(), random.Random(seed)
    part.box((1.5, .72, .04), (0, 0, .73), "plank_dk", .01)
    part.box((.42, .62, .66), (.50, .02, .37), "bus_grey", .01)
    for k in range(3):
        part.box((.38, .02, .18), (.50, -.30, .17 + .21 * k), "steel", .006)
        part.box((.14, .03, .02), (.50, -.315, .20 + .21 * k), "iron")
    part.box((.04, .62, .70), (-.70, .02, .36), "bus_grey", .008)
    part.box((1.4, .02, .40), (0, .30, .5), "bus_grey")
    if screen:
        part.box((.46, .04, .30), (-.18, .16, 1.02), "ink", .012)
        part.box((.05, .05, .14), (-.18, .18, .82), "ink")
        part.box((.22, .16, .02), (-.18, .16, .76), "ink", .006)
        part.box((.40, .14, .02), (-.18, -.14, .76), "plastic_lt", .006)
    for k in range(3):
        part.box((.21, .29, .006 + .004 * k), (.25 + rng.uniform(-.1, .25), rng.uniform(-.15, .12), .754 + .002 * k), "paper", turn=ayuelos.Z(rng.uniform(-30, 30)))
    return part


def swivel(color="seat_dk"):
    part = Part()
    for k in range(5):
        a = math.tau * k / 5
        bar(part, (0, 0, .10), (.27 * math.cos(a), .27 * math.sin(a), .04), .022, "iron")
    part.lathe([(.03, .08), (.03, .44)], 6, color="iron")
    part.box((.46, .46, .08), (0, 0, .48), color, .025)
    part.box((.42, .07, .48), (0, .22, .84), color, .025)
    return part


def files(seed=0):
    """A metal filing cabinet, one of its drawers left open."""
    part = Part()
    part.box((.46, .58, 1.32), (0, 0, .66), "steel_dk", .012)
    for k in range(4):
        out = .34 if k == 2 + seed % 2 else 0
        part.box((.42, .03 + out, .28), (0, -.30 - out / 2, .19 + .315 * k), "steel", .008)
        part.box((.14, .03, .025), (0, -.325 - out, .24 + .315 * k), "iron")
        if out:
            part.box((.36, out - .06, .05), (0, -.32 - out / 2, .325 + .315 * k), "paper")
    return part


def bookcase(long=2.0, tall=2.0, seed=0, double=True, bare=.22):
    """Library shelves along X, books on both sides; some places are empty."""
    part, rng = Part(), random.Random(seed)
    deep = .56 if double else .30
    for x in (-long / 2, 0, long / 2):
        part.box((.04, deep, tall), (x, 0, tall / 2), "seat", .008)
    levels = 5
    for k in range(levels + 1):
        part.box((long, deep, .03), (0, 0, .10 + (tall - .14) * k / levels), "seat")
    if not double:
        part.face([(long / 2, deep / 2 - .01, .1), (-long / 2, deep / 2 - .01, .1), (-long / 2, deep / 2 - .01, tall), (long / 2, deep / 2 - .01, tall)], "seat_dk")
    room = (tall - .14) / levels
    for side in (-1, 1) if double else (-1,):
        for k in range(levels):
            for bay in (-1, 0):
                x, end = bay * long / 2 + .04, (bay + 1) * long / 2 - .04
                while x < end - .06:
                    w = min(rng.uniform(.12, .40), end - x)
                    if rng.random() > bare:
                        h = rng.uniform(.62, .86) * room
                        part.box((w - .006, .19, h), (x + w / 2, side * (deep / 2 - .12), .115 + room * k + h / 2), rng.choice(BOOKS))
                    x += w
    return part


def book_heap(seed=0):
    part, rng = Part(), random.Random(seed)
    for k in range(9):
        a, far = rng.uniform(0, math.tau), rng.uniform(0, .5)
        part.box((.17, .24, .04), (far * math.cos(a), far * math.sin(a), .022 + (.04 if k > 5 else 0)), rng.choice(BOOKS), turn=ayuelos.Z(rng.uniform(0, 180)))
    return part


def reading_table(seed=0):
    """Long table of the reading room with its two lamps, which are out."""
    part = Part()
    part.box((2.6, 1.15, .06), (0, 0, .74), "wood_lt", .012)
    for x in (-1.1, 1.1):
        part.box((.08, .95, .70), (x, 0, .36), "wood", .01)
    part.box((2.2, .05, .16), (0, 0, .60), "wood")
    for x in (-.6, .6):
        part.box((.16, .16, .02), (x, 0, .78), "yellow_dk")
        bar(part, (x, 0, .78), (x, 0, 1.08), .012, "yellow_dk")
        part.box((.36, .16, .09), (x, 0, 1.12), "green_wood", .02, taper=(.8, .5))
    rng = random.Random(seed)
    for _ in range(4):
        part.box((.2, .28, .03), (rng.uniform(-1.1, 1.1), rng.choice((-1, 1)) * .36, .785), rng.choice(BOOKS), turn=ayuelos.Z(rng.uniform(-40, 40)))
    return part


def counter(long=4.0, tall=1.05, front="wood_lt", top="stone_lt"):
    """A counter along X; whoever is served stands at -Y."""
    part = Part()
    part.box((long, .55, tall - .05), (0, .03, (tall - .05) / 2), front, .012)
    part.box((long + .08, .70, .05), (0, 0, tall - .025), top, .012)
    for k in range(1, max(2, round(long / .9))):
        x = -long / 2 + long * k / max(2, round(long / .9))
        part.box((.03, .02, tall - .2), (x, -.25, tall / 2), "wood_dk")
    return part


def seats(count=8, seed=0):
    """A row of the auditorium's folding chairs along X, looking towards -Y."""
    part, rng = Part(), random.Random(seed)
    w = .56
    for k in range(count + 1):
        part.box((.05, .46, .60), ((k - count / 2) * w, 0, .32), "iron", .01)
    for k in range(count):
        x = (k + .5 - count / 2) * w
        part.box((w - .08, .08, .52), (x, .22, .68), "zocalo_red", .02)
        down = rng.random() < .25
        part.box((w - .10, .42 if down else .09, .08 if down else .40), (x, -.02 if down else .13, .44 if down else .58), "blood", .02)
    return part


def waiting(count=4):
    """Plastic seats on one beam, as in every waiting room."""
    part = Part()
    long = .54 * count
    bar(part, (-long / 2, 0, .36), (long / 2, 0, .36), .03, "iron")
    for x in (-long / 2 + .2, long / 2 - .2):
        bar(part, (x, 0, .36), (x, 0, .02), .025, "iron")
        part.box((.05, .5, .03), (x, 0, .015), "iron")
    for k in range(count):
        x = (k + .5) * .54 - long / 2
        part.box((.48, .44, .05), (x, -.02, .43), "aguamarina", .015)
        part.box((.48, .05, .38), (x, .22, .66), "aguamarina", .015)
    return part


# -- laboratories and wards ----------------------------------------------------------------------
def flask(part, x, y, z, k):
    color = ("glass_lt", "amber", "wall_blue", "green_wood_lt", "paper")[k % 5]
    if k % 3 == 0:
        part.lathe([(.055, 0), (.02, .11), (.02, .17)], 7, (x, y, z), color)
    elif k % 3 == 1:
        part.lathe([(.035, 0), (.035, .14), (.014, .17), (.014, .21)], 7, (x, y, z), color)
    else:
        part.lathe([(.045, 0), (.045, .09)], 7, (x, y, z), color)


def bench(long=4.0, wide=.75, seed=0, sink=True, shelf=False):
    """A laboratory bench along X with a dark top, doors below, and what was left on it."""
    part, rng = Part(), random.Random(seed)
    part.box((long, wide - .06, .80), (0, 0, .46), "wall_white", .01)
    part.box((long - .06, wide - .14, .08), (0, 0, .04), "iron")
    part.box((long + .04, wide, .06), (0, 0, .89), "seat_dk", .012)
    sides = (-1, 1) if wide > 1 else (-1,)
    count = max(2, round(long / .7))
    for s in sides:
        for k in range(count):
            x = (k + .5) * long / count - long / 2
            part.box((long / count - .05, .02, .62), (x, s * (wide / 2 - .03), .47), "bus_grey", .006)
            part.box((.03, .03, .14), (x + long / count * .32, s * (wide / 2 - .018), .62), "iron")
    if sink:
        x = long / 2 - .5
        part.box((.46, .40, .012), (x, 0, .922), "chrome_dk")
        part.box((.38, .32, .014), (x, 0, .923), "iron")
        part.sweep(SQUARE(.014), [(x, .24, .92), (x, .24, 1.18), (x, .10, 1.20), (x, .08, 1.12)], "chrome", up=(1, 0, 0))
    if shelf:
        for x in (-long / 2 + .15, long / 2 - 1.05):
            bar(part, (x, 0, .92), (x, 0, 1.55), .02, "steel_dk")
        part.box((long - 1.1, .28, .03), (-.45, 0, 1.30), "plank_lt")
        for k in range(round(long * 1.8)):
            flask(part, rng.uniform(-long / 2 + .2, long / 2 - 1.2), rng.uniform(-.08, .08), 1.315, k)
    for k in range(round(long * 1.6)):
        flask(part, rng.uniform(-long / 2 + .2, long / 2 - .9), rng.uniform(-wide / 2 + .12, wide / 2 - .12) if not shelf else rng.choice((-1, 1)) * rng.uniform(.2, wide / 2 - .1), .92, k + seed)
    return part


def hood():
    """A cupboard with a glass sash that draws the fumes away."""
    part = Part()
    part.box((1.5, .80, .86), (0, 0, .45), "wall_white", .012)
    part.box((1.54, .84, .05), (0, 0, .90), "seat_dk", .01)
    for x in (-.71, .71):
        part.box((.08, .80, 1.35), (x, 0, 1.60), "bus_grey", .01)
    part.box((1.5, .06, 1.35), (0, .37, 1.60), "steel_dk")
    part.box((1.5, .80, .30), (0, 0, 2.42), "bus_grey", .012)
    part.box((.40, .40, .62), (0, .1, 2.86), "steel", .01)
    part.face([(-.67, -.36, 1.35), (.67, -.36, 1.35), (.67, -.36, 2.27), (-.67, -.36, 2.27)], "glass_lt", GLASS)
    part.box((1.34, .05, .06), (0, -.37, 1.33), "iron")
    for k, x in enumerate((-.4, -.1, .3)):
        flask(part, x, .05, .925, k)
    return part


def cabinet(wide=.9, seed=0, full=.7):
    """A white cabinet with glass doors and what is left of the medicines."""
    part, rng = Part(), random.Random(seed)
    part.box((wide, .38, .74), (0, 0, .39), "bus_grey", .01)
    for s in (-1, 1):
        part.box((wide / 2 - .03, .02, .66), (s * wide / 4, -.195, .39), "wall_white", .006)
        part.box((.03, .03, .12), (s * .05, -.21, .5), "iron")
        part.box((.03, .38, 1.16), (s * (wide / 2 - .015), 0, 1.34), "bus_grey")
    part.box((wide, .03, 1.16), (0, .175, 1.34), "bus_grey")
    part.box((wide, .38, .04), (0, 0, 1.92), "bus_grey", .008)
    for z in (.78, 1.15, 1.52):
        part.box((wide - .06, .34, .02), (0, 0, z), "wall_white")
        x = -wide / 2 + .08
        while x < wide / 2 - .1:
            w = rng.uniform(.05, .13)
            if rng.random() < full:
                part.box((w - .01, .12, rng.uniform(.07, .2)), (x + w / 2, .05, z + .09), rng.choice(("paper", "red_light", "wall_blue", "wall_green", "amber", "plate")))
            x += w
    for s in (-1, 1):
        x0, x1 = sorted((s * .01, s * (wide / 2 - .02)))
        part.face([(x0, -.185, .80), (x1, -.185, .80), (x1, -.185, 1.88), (x0, -.185, 1.88)], "glass_lt", GLASS)
    return part


def microscope():
    part = Part()
    part.box((.16, .22, .03), (0, 0, .015), "ink", .008)
    part.box((.05, .06, .26), (0, .08, .15), "plastic", .01)
    part.box((.13, .13, .02), (0, -.01, .12), "ink")
    part.lathe([(.022, .16), (.026, .34)], 7, (0, -.02, 0), "bus_grey")
    part.lathe([(.018, 0), (.018, .12)], 7, (0, .0, .33), "ink", turn=Matrix.Rotation(math.radians(-35), 3, "X"))
    return part


def rack(long=1.6, tall=1.9, seed=0, cold=True):
    """Wire shelves with boxes of samples."""
    part, rng = Part(), random.Random(seed)
    legs(part, long / 2 - .02, .20, tall, .018, "chrome_dk")
    for k in range(5):
        z = .16 + k * (tall - .22) / 4
        part.box((long, .44, .025), (0, 0, z), "chrome")
        x = -long / 2 + .08
        while x < long / 2 - .25:
            w = rng.uniform(.16, .34)
            if rng.random() < .55 and k < 4:
                part.box((w, .30, rng.uniform(.10, .24)), (x + w / 2, rng.uniform(-.03, .03), z + .10), rng.choice(("glass_lt", "paper", "wall_blue", "bus_grey") if cold else ("card", "card_dk", "paper", "bus_grey")), .006)
            x += w + .04
    return part


def bed(sheet="paper", back=30):
    """A hospital bed on wheels, its head towards +Y."""
    part = Part()
    for x in (-.38, .38):
        for y in (-.85, .85):
            bar(part, (x, y, .08), (x, y, .46), .02, "chrome_dk")
            part.lathe([(.06, -.02), (.06, .02)], 8, (x, y, .06), "ink", "X")
    part.box((.88, 2.0, .06), (0, 0, .48), "chrome_dk", .01)
    part.box((.84, 1.30, .13), (0, -.33, .575), "aguamarina", .03)
    tilt = Matrix.Rotation(math.radians(back), 3, "X")
    part.box((.84, .74, .13), V((0, .30, .575)) + tilt @ V((0, .37, 0)), "aguamarina", .03, turn=tilt)
    part.box((.60, .30, .11), V((0, .30, .69)) + tilt @ V((0, .50, 0)), "paper", .04, turn=tilt)
    part.box((.90, .86, .05), (.03, -.48, .655), sheet, .02)
    part.box((.05, .84, .36), (.45, -.46, .50), sheet, .02)
    for y, h in ((-1.0, .82), (1.0, 1.02)):
        part.box((.86, .04, .34), (0, y, h - .17), "bus_grey", .015)
    return part


def stretcher():
    part = Part()
    legs(part, .26, .80, .72, .018, "chrome_dk", .08)
    part.box((.62, 1.9, .10), (0, 0, .77), "wall_blue_dk", .03)
    part.box((.50, .28, .07), (0, .76, .85), "paper", .03)
    part.box((.64, .7, .03), (0, -.4, .83), "paper", .01)
    return part


def drip():
    part = Part()
    for k in range(4):
        a = math.tau * k / 4 + .4
        bar(part, (0, 0, .06), (.25 * math.cos(a), .25 * math.sin(a), .03), .014, "chrome_dk")
    bar(part, (0, 0, .05), (0, 0, 1.85), .012, "chrome")
    bar(part, (-.14, 0, 1.84), (.14, 0, 1.84), .010, "chrome")
    part.box((.10, .03, .18), (.13, 0, 1.70), "glass_lt", .01)
    return part


def curtain(long=2.2, tall=2.0, seed=0, color="aguamarina", drawn=1.0):
    """A ward's curtain on its rail, along X from the middle; part of it may be drawn."""
    part, rng = Part(), random.Random(seed)
    bar(part, (-long / 2, 0, tall + .06), (long / 2, 0, tall + .06), .014, "chrome")
    for x in (-long / 2, long / 2):
        bar(part, (x, 0, 0), (x, 0, tall + .06), .014, "chrome")
    count = max(4, round(long * drawn / .14))
    pts = [(-long / 2 + long * drawn * k / count, (.045 if k % 2 else -.045) + rng.uniform(-.012, .012)) for k in range(count + 1)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        quad = [(x0, y0, .22), (x1, y1, .22), (x1, y1, tall + .04), (x0, y0, tall + .04)]
        part.face(quad, color)
        part.face([(x, y + .004, z) for x, y, z in quad[::-1]], color)
    return part


def mat(seed=0):
    """Where somebody slept: a mat, a blanket, a bundle for a pillow."""
    part, rng = Part(), random.Random(seed)
    part.box((.72, 1.8, .06), (0, 0, .035), ("wall_blue_dk", "zocalo_green", "seat")[seed % 3], .015)
    part.box((.80, 1.0, .06), (.05, -.3, .09), ("wool_red", "wool_lt", "knit", "wall_ochre_dk")[seed % 4], .025, turn=ayuelos.Z(rng.uniform(-14, 14)))
    part.box((.44, .28, .14), (0, .70, .12), ("trouser", "shirt", "wool")[seed % 3], .05)
    return part


# -- walls that say something ----------------------------------------------------------------------
def board(words=(), wide=3.0, tall=1.2, color="green_wood_dk", ink="paper"):
    """A blackboard before a wall, its back at Y = 0 and its foot at Z = 0."""
    part = Part()
    part.box((wide + .10, .04, tall + .10), (0, -.02, tall / 2), "wood", .008)
    part.box((wide, .03, tall), (0, -.035, tall / 2), color)
    part.box((wide * .8, .10, .03), (0, -.08, -.04), "wood")
    for k, line in enumerate(words):
        size = min(.24, tall / (len(words) + .6) * .62)
        kit.text(part, line, size, kit.frame((0, -.054, tall * (1 - (k + .6) / (len(words) + .2))), (1, 0, 0), (0, 0, 1)), ink, weight=.7)
    return part


def notices(wide=2.0, seed=0):
    """A cork board full of papers."""
    part, rng = Part(), random.Random(seed)
    part.box((wide, .04, 1.0), (0, -.02, .5), "wood_lt", .008)
    part.box((wide - .1, .02, .9), (0, -.036, .5), "card")
    for k in range(round(wide * 7)):
        w, h = rng.choice(((.16, .22), (.22, .16), (.12, .16)))
        x, z = rng.uniform(-wide / 2 + .15, wide / 2 - .15), rng.uniform(.2, .82)
        turn = Matrix.Rotation(math.radians(rng.uniform(-9, 9)), 3, "Y")
        y = -.048 - .0012 * k
        part.face([V((x, y, z)) + turn @ V((a * w / 2, 0, b * h / 2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], rng.choice(("paper", "paper", "plate", "yellow_lt", "rosado", "wall_green")))
    return part


def disc(part, wall, u, v, r, color, out=.012, sides=18, squash=1.0):
    ring = [wall.at(u + r * math.cos(math.tau * k / sides), v + r * squash * math.sin(math.tau * k / sides), out) for k in range(sides)]
    part.face(ring, color)


def shape(part, wall, points, color, out):
    part.face([wall.at(u, v, out) for u, v in points], color)


def mural(part, wall, u0, u1, v0, v1):
    """The big one of the auditorium: the hills, a river that comes out of an open book, and
    a hummingbird over it. Ours, and nobody's portrait."""
    long, tall = u1 - u0, v1 - v0
    P = lambda a, b: (u0 + long * a, v0 + tall * b)
    shape(part, wall, [P(0, 0), P(1, 0), P(1, 1), P(0, 1)], "wall_ochre", .010)
    disc(part, wall, *P(.76, .70), tall * .20, "orange", .014)
    disc(part, wall, *P(.76, .70), tall * .15, "yellow", .017)
    ridge = lambda base, color, out, tops: [shape(part, wall, [P(a, base), P(c, base), P(b, h)], color, out + .0006 * k) for k, (a, b, c, h) in enumerate(tops)]
    ridge(.30, "hill_d", .020, ((0, .12, .34, .70), (.18, .36, .62, .80), (.46, .66, .88, .62), (.72, .90, 1, .74)))
    ridge(.24, "green_wood", .024, ((0, .06, .24, .48), (.14, .30, .50, .52), (.40, .58, .80, .46), (.66, .84, 1, .50)))
    shape(part, wall, [P(0, 0), P(1, 0), P(1, .30), P(0, .30)], "hill_a", .028)
    # The river, from the horizon to the book.
    shape(part, wall, [P(.44, .10), P(.56, .10), P(.60, .20), P(.52, .30), P(.50, .30), P(.52, .20)], "wall_blue", .031)
    for s in (-1, 1):
        shape(part, wall, [P(.5, .02), P(.5 + s * .20, .06), P(.5 + s * .20, .15), P(.5, .11)][::s], "plate", .034)
        for k in range(3):
            y = .075 + .022 * k
            shape(part, wall, [P(.5 + s * .03, y - .012), P(.5 + s * .17, y + .010), P(.5 + s * .17, y + .016), P(.5 + s * .03, y - .006)][::s], "seat", .036)
    # Maize to both sides.
    for x in (.06, .13, .87, .94):
        shape(part, wall, [P(x - .004, .02), P(x + .004, .02), P(x + .004, .40), P(x - .004, .40)], "leaf_dk", .034)
        for s, y in ((-1, .16), (1, .22), (-1, .28), (1, .33)):
            shape(part, wall, [P(x, y), P(x + s * .045, y + .07), P(x + s * .012, y + .06)][::s], "leaf", .036)
        disc(part, wall, *P(x + .008, .27), tall * .030, "yellow", .038, 8, 1.8)
    # The bird: body, tail, two wings and a long bill.
    b = lambda a, c: P(.33 + a * .5, .66 + c * .9)
    shape(part, wall, [b(-.10, -.02), b(-.02, -.09), b(.10, .02), b(.12, .08), b(.04, .09)], "aguamarina", .040)
    shape(part, wall, [b(-.10, -.02), b(-.24, -.16), b(-.17, -.17), b(-.02, -.09)], "teal" if "teal" in kit.PALETTE else "green_wood_lt", .041)
    disc(part, wall, *b(.13, .09), tall * .045, "aguamarina", .042, 12)
    shape(part, wall, [b(.15, .10), b(.15, .075), b(.34, .13)], "ink", .043)
    disc(part, wall, *b(.145, .10), tall * .008, "ink", .046, 8)
    shape(part, wall, [b(.02, .05), b(-.16, .30), b(-.05, .30), b(.08, .07)], "wall_blue", .044)
    shape(part, wall, [b(.05, .06), b(-.01, .33), b(.09, .28), b(.10, .07)], "lila", .045)
    shape(part, wall, [b(.02, -.06), b(.10, .02), b(.12, .07), b(.05, .0)], "red_light", .046)


def hand(part, wall, u, v, size, color, out=.014):
    """An open hand, for a wall of hands."""
    s = size
    shape(part, wall, [(u - .30 * s, v - .5 * s), (u + .28 * s, v - .5 * s), (u + .34 * s, v + .06 * s), (u - .34 * s, v + .06 * s)], color, out)
    for k, (x, h) in enumerate(((-.26, .42), (-.09, .56), (.09, .52), (.26, .38))):
        shape(part, wall, [(u + (x - .07) * s, v + .04 * s), (u + (x + .07) * s, v + .04 * s), (u + (x + .06) * s, v + h * s), (u + (x - .06) * s, v + h * s)], color, out)
    shape(part, wall, [(u + .28 * s, v - .34 * s), (u + .56 * s, v - .02 * s), (u + .46 * s, v + .06 * s), (u + .30 * s, v - .10 * s)], color, out)


def banner(words, long=5.0, color="canvas", ink="zocalo_red"):
    """A sheet with a slogan between two trees, hanging a little."""
    part, rows = Part(), 8
    for k in range(rows):
        a, b = k / rows, (k + 1) / rows
        z = lambda t: 2.75 - .28 * math.sin(math.pi * t)
        quad = [(long * (a - .5), 0, z(a) - .85), (long * (b - .5), 0, z(b) - .85), (long * (b - .5), 0, z(b)), (long * (a - .5), 0, z(a))]
        part.face(quad, color)
        part.face([(x, .006, z_) for x, _, z_ in quad[::-1]], color)
    kit.text(part, words, min(.40, long / len(words) * 1.05), kit.frame((0, -.012, 2.10), (1, 0, 0), (0, 0, 1)), ink, weight=1.3)
    for s in (-1, 1):
        bar(part, (s * long / 2, 0, 2.72), (s * (long / 2 + .8), 0, 2.95), .012, "wool")
    return part


# -- out of doors ------------------------------------------------------------------------------------
def pine(seed=1, tall=9.0):
    """A dark conifer of the avenues: skirts of branches, one over the other."""
    part, rng = Part(), random.Random(seed)
    part.lathe([(.22, 0), (.15, tall * .3), (.06, tall * .8)], 6, color="trunk", caps=(False, True))
    for k in range(5):
        t = k / 5
        z, r = tall * (.26 + .66 * t), tall * .20 * (1 - t * .78)
        ring = lambda rad, h, s: [(rad * rng.uniform(.86, 1.12) * math.cos(math.tau * (i + s) / 8), rad * rng.uniform(.86, 1.12) * math.sin(math.tau * (i + s) / 8), h) for i in range(8)]
        part.loft([ring(r * .9, z - tall * .02, k * .5), ring(r, z, k * .5), ring(r * .22, z + tall * .19, k * .5)], ("hill_d", "green_wood_dk", "hill_d", "hill_b", "green_wood_dk")[k])
    return part


def litter(seed=0, count=26, wide=1.5):
    """Fallen leaves, flat on the ground."""
    part, rng = Part(), random.Random(seed)
    for k in range(count):
        a, far = rng.uniform(0, math.tau), wide * rng.random() ** .6
        x, y, s, t = far * math.cos(a), far * math.sin(a), rng.uniform(.06, .13), rng.uniform(0, math.pi)
        c, d = s * math.cos(t), s * math.sin(t)
        z = .006 + .0008 * k
        part.face([(x - c, y - d, z), (x + d * .5, y - c * .5, z), (x + c, y + d, z), (x - d * .5, y + c * .5, z + .012)], rng.choice(("adobe_dk", "wool", "tile_d", "wall_ochre_dk", "leaf_dk", "trunk")))
    return part


def branch(seed=0):
    """A bough that the wind brought down."""
    part, rng = Part(), random.Random(seed)
    part.sweep(SQUARE(.05), [(-1.3, 0, .06), (-.3, .12, .10), (.6, -.05, .12), (1.4, .1, .22)], "trunk", scale=[1.3, 1, .8, .4])
    for x, y, r in ((.7, .35, .42), (1.2, -.25, .5), (1.6, .25, .36)):
        rings = [[(x + r * t * rng.uniform(.8, 1.15) * math.cos(math.tau * i / 6), y + r * t * rng.uniform(.8, 1.15) * math.sin(math.tau * i / 6), h * r + .02) for i in range(6)] for t, h in ((.6, 0), (1, .4), (.5, .95))]
        part.loft(rings, rng.choice(("hill_b", "hill_d", "leaf_dk")))
    return part


def rings():
    """The sculpture of the square: three concrete rings, one inside the other. Our own."""
    part = Part()
    part.box((3.4, 3.4, .45), (0, 0, .225), "stone_dk", .04)
    for k, (r, turn, color) in enumerate(((2.1, 0, "stone_lt"), (1.5, 55, "orange"), (.95, 110, "wall_blue_dk"))):
        m = Matrix.Rotation(math.radians(turn), 4, "Z")
        path = [m @ V((r * math.cos(math.tau * i / 20), 0, .45 + 2.1 + r * math.sin(math.tau * i / 20))) for i in range(20)]
        part.sweep(SQUARE(.17 - .03 * k), path, color, up=m @ V((0, 1, 0)), closed=True)
    return part


def tribune(long=20.0, rows=6):
    """The stand of the court: concrete steps along Y that go up towards +X, under a roof."""
    part = Part()
    deep, step = .95, .44
    for k in range(rows):
        part.box((deep + .02, long, step * (k + 1)), (deep * (k + .5) - rows * deep / 2, 0, step * (k + 1) / 2), "stone_lt" if k % 2 else "stone", .02)
        part.box((.42, long - .4, .05), (deep * (k + .66) - rows * deep / 2, 0, step * (k + 1) + .02), ("wall_blue", "wall_ochre", "zocalo_red")[k // 2])
    back = rows * deep / 2
    part.box((.25, long, step * rows + 1.1), (back + .12, 0, (step * rows + 1.1) / 2), "wall_white", .02)
    for k in range(5):
        y = -long / 2 + .5 + (long - 1) * k / 4
        part.sweep(SQUARE(.13), [(back + .3, y, 0), (back + .3, y, 5.2), (-back + .2, y, 6.1)], "stone_dk", up=(0, 1, 0))
    part.loft([[(back + .7, -long / 2 - .3, 5.32), (back + .7, long / 2 + .3, 5.32), (back + .7, long / 2 + .3, 5.44), (back + .7, -long / 2 - .3, 5.44)], [(-back, -long / 2 - .3, 6.26), (-back, long / 2 + .3, 6.26), (-back, long / 2 + .3, 6.38), (-back, -long / 2 - .3, 6.38)]], "wall_white_dk")
    return part


def turnstile():
    """A post of the entrance; its arm has dropped, as they do without power."""
    part = Part()
    part.box((.28, 1.1, .95), (0, 0, .475), "steel", .03)
    part.box((.30, 1.12, .05), (0, 0, .97), "iron", .012)
    part.box((.05, .16, .16), (.15, -.3, .82), "zocalo_red", .01)
    bar(part, (.16, 0, .80), (.22, 0, .30), .022, "chrome")
    return part


def barrier(long=6.4, up=62):
    """The arm that lets cars in, along +X from its post, `up` degrees raised."""
    part = Part()
    part.box((.42, .42, 1.05), (0, 0, .525), "yellow", .03)
    part.box((.34, .46, .14), (0, 0, .92), "iron", .01)
    a = math.radians(up)
    d, n = V((math.cos(a), 0, math.sin(a))), 9
    for k in range(n):
        bar(part, V((0, -.27, .92)) + d * long * k / n, V((0, -.27, .92)) + d * long * (k + 1) / n, .05, "plate" if k % 2 else "red_light")
    part.box((.5, .10, .3), V((0, -.27, .92)) - d * .35, "iron", .02)
    return part


def rack_for_bikes(long=2.6):
    part = Part()
    for k in range(5):
        x = -long / 2 + long * k / 4
        part.sweep(SQUARE(.022), [(x, -.32, 0), (x, -.32, .72), (x, .32, .72), (x, .32, 0)], "steel_dk", up=(1, 0, 0))
    bar(part, (-long / 2, -.32, .06), (long / 2, -.32, .06), .02, "steel_dk")
    bar(part, (-long / 2, .32, .06), (long / 2, .32, .06), .02, "steel_dk")
    return part


def piano():
    """The auditorium's grand piano, keys towards -Y."""
    part = Part()
    outline = [(-.72, -.55), (.72, -.55), (.72, .35), (.50, .95), (.10, 1.20), (-.45, 1.25), (-.72, 1.05)]
    part.prism(outline, .30, kit.frame((0, 0, .66), (1, 0, 0), (0, 1, 0)), "ink", .02)
    for x, y in ((-.6, -.3), (.6, -.3), (-.2, .95)):
        part.lathe([(.05, 0), (.07, .66)], 6, (x, y, 0), "ink")
    part.box((1.36, .22, .05), (0, -.66, .74), "ink", .01)
    part.box((1.28, .15, .02), (0, -.66, .775), "plate")
    for k in range(16):
        if k % 7 not in (2, 6):
            part.box((.035, .09, .02), (-.6 + .08 * k, -.63, .792), "ink")
    lid = Matrix.Rotation(math.radians(-38), 4, "Y")
    part.prism([(u + .72, v) for u, v in outline], .025, Matrix.Translation((-.72, 0, .965)) @ lid, "ink")
    bar(part, (.45, .2, .96), (.25, .2, 1.55), .012, "wood")
    part.box((.8, .32, .06), (0, -1.15, .46), "seat_dk", .02)
    legs_ = [(-.34, -1.26), (.34, -1.26), (-.34, -1.04), (.34, -1.04)]
    for x, y in legs_:
        bar(part, (x, y, 0), (x, y, .44), .02, "ink")
    return part


def work_lamp(tall=1.9):
    """A lamp on a tripod with a battery: somebody left it on."""
    part = Part()
    for k in range(3):
        a = math.tau * k / 3
        bar(part, (0, 0, tall * .5), (.42 * math.cos(a), .42 * math.sin(a), 0), .016, "iron")
    bar(part, (0, 0, tall * .45), (0, 0, tall), .016, "iron")
    part.box((.44, .10, .26), (0, 0, tall + .08), "yellow", .015)
    part.box((.38, .02, .20), (0, -.06, tall + .08), "lamp", slot=GLOW)
    part.box((.30, .18, .20), (.3, .25, .10), "ink", .015)
    return part


def lantern():
    """A small battery lamp, for a table or a shelf."""
    part = Part()
    part.lathe([(.07, 0), (.07, .04), (.05, .05)], 8, color="ink")
    part.lathe([(.05, .05), (.055, .17)], 8, color="lamp", slot=GLOW)
    part.lathe([(.06, .17), (.03, .21)], 8, color="ink")
    return part


def machine(words="MECATO"):
    """A vending machine, broken into."""
    part = Part()
    part.box((.95, .78, 1.85), (0, 0, .925), "zocalo_red", .03)
    part.box((.60, .04, 1.25), (-.12, -.38, 1.05), "ink")
    for k in range(4):
        part.box((.56, .05, .02), (-.12, -.40, .62 + .28 * k), "steel_dk")
        if k % 2:
            part.box((.10, .05, .13), (-.28 + .16 * k * .6, -.40, .70 + .28 * k), "yellow")
    part.box((.17, .03, .5), (.34, -.40, 1.2), "steel", .008)
    part.box((.60, .04, .16), (-.12, -.39, .24), "iron")
    kit.text(part, words, .11, kit.frame((-.0, -.405, 1.76), (1, 0, 0), (0, 0, 1)), "plate", weight=1.3)
    return part


def stove():
    """The kitchen's cooker with its pots."""
    part = Part()
    part.box((1.4, .75, .86), (0, 0, .43), "steel", .012)
    part.box((1.42, .77, .04), (0, 0, .88), "iron", .008)
    for x in (-.42, .02, .46):
        part.lathe([(.14, .90), (.14, .92)], 8, (x, .02, 0), "ink")
    part.lathe([(.19, .92), (.20, 1.18), (.21, 1.19)], 10, (-.42, .02, 0), "chrome_dk")
    part.lathe([(.12, .92), (.13, 1.02)], 8, (.46, .02, 0), "iron")
    for k in range(4):
        part.lathe([(.025, 0), (.025, .03)], 6, (-.45 + .3 * k, -.39, .78), "ink", "Y")
    return part


def fridge(color="wall_white"):
    part = Part()
    part.box((.75, .70, 1.80), (0, 0, .92), color, .03)
    part.box((.71, .03, 1.10), (0, -.36, 1.22), color, .012)
    part.box((.71, .03, .50), (0, -.36, .36), color, .012)
    for z in (1.0, .52):
        part.box((.03, .05, .26), (.28, -.39, z), "chrome", .008)
    return part


def keys():
    """The porter's board of keys, its back at Y = 0."""
    part = Part()
    part.box((.70, .03, .50), (0, -.015, .25), "wood_lt", .008)
    for k in range(15):
        x, z = -.27 + .135 * (k % 5), .12 + .14 * (k // 5)
        part.box((.012, .03, .012), (x, -.04, z + .05), "iron")
        if k not in (3, 7, 11, 12):
            part.box((.022, .008, .06), (x, -.045, z + .015), "yellow_dk")
            part.box((.035, .008, .035), (x, -.046, z - .025), ("red_light", "wall_blue", "paper")[k % 3])
    return part


def stage_lamp():
    return work_lamp(2.2)


def lectern():
    part = Part()
    part.box((.50, .36, 1.05), (0, 0, .525), "wood", .015)
    part.box((.62, .46, .05), (0, -.02, 1.10), "wood_lt", .01, turn=Matrix.Rotation(math.radians(14), 3, "X"))
    bar(part, (.1, -.05, 1.1), (.1, -.14, 1.38), .008, "iron")
    return part


def tray(seed=0):
    """What was left on a table of the cafeteria."""
    part, rng = Part(), random.Random(seed)
    part.box((.40, .28, .02), (0, 0, .01), "orange", .008)
    part.lathe([(.05, 0), (.09, .025)], 9, (-.08, 0, .02), "plate")
    part.lathe([(.03, 0), (.035, .09)], 7, (.11, .05, .02), rng.choice(("plate", "glass_lt")))
    return part
