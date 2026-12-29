"""The mall of Hayuelos and its supermarket as they are in the city, seen from outside.

Outlines from the cadastre of Bogotá at 0.65 in plan, in the metres of build_ayuelos.py: x to
the south-east, z to the south-west (y = -z here). Heights are real, measured on photos
against people and against the camera of the street car, 2.5 m up. What is irregular stays so.
"""
import math
import random

import numpy as np

import bogota
import calle
import kit
from ayuelos import SQUARE, Wall, bar, kit_wide, rail
from kit import GLOW, Matrix, Part
from ayuelos import V

BASE = 12.5                      # top of the plain brick
TOWER = 27.0                     # top of a shaft; its hat is over it
TERRACE = 2.5                    # what lies over Calle 20, above the street
DIP = -1.4                       # how deep Calle 20 dives under it
GREENS = ("clad", "clad_dk", "clad_lt")
# The palette is full: these take the places of colours of skin and clothes that no piece of
# a street uses. The models of people bring their own.
EXTRA = {
    "gum": ("clad", "2F8C3C"), "eye": ("clad_dk", "1D6535"), "knit_dk": ("clad_lt", "62B544"), "skirt_dk": ("louvre", "A4A9AC"), "felt_lt": ("louvre_dk", "7C8287"), "bruise": ("hat", "3F4247"),
    "flesh_dk": ("brick", "AC6A4D"), "hair_lt": ("brick_dk", "834B36"), "skin": ("brick_b", "A05F45"), "skin_dk": ("brick_c", "B77A5C"),
    "skin_lt": ("road", "79756C"), "flesh": ("pave", "A8A399"), "bone": ("pave_b", "9F9A90"), "hair": ("lawn", "628542"), "wool_lt": ("frond", "7F8A3C"),
}


def colours():
    """The greens of the cladding and the greys of the louvres. Before ayuelos.letters()."""
    if "clad" in kit.PALETTE:
        return
    kit.GLYPHS.setdefault("Ñ", (kit.GLYPHS["N"][0], [*kit.GLYPHS["N"][1], [(.5, 7.1), (1.4, 7.7), (2.4, 7.1), (3.3, 7.7)]]))
    kit.GLYPHS.setdefault("%", (4.6, [[(.2, 0), (4.4, 6)], [(.5, 5.1), (1.1, 5.1)], [(3.5, .9), (4.1, .9)]]))
    table = [EXTRA.get(name, (name, value)) for name, value in kit.PALETTE.items()]
    kit.PALETTE.clear()
    kit.PALETTE.update(table)
    kit.NAMES[:] = list(kit.PALETTE)


def face(part, side, x0, z0, x1, z1, base=0.0):
    """One side of a rectangle of the plan as a Wall: n, e, s or w."""
    a, b = {"w": ((x0, z0), (x0, z1)), "s": ((x0, z1), (x1, z1)), "e": ((x1, z1), (x1, z0)), "n": ((x1, z0), (x0, z0))}[side]
    return Wall(part, (a[0], -a[1]), (b[0], -b[1]), base)


ROOFS = None                     # when it is a Part, roofs go there: only birds see them


def lid(part, x0, z0, x1, z1, y, color, down=False):
    part = ROOFS if ROOFS and y > 6 and not down else part
    ring = [(x0, -z1, y), (x1, -z1, y), (x1, -z0, y), (x0, -z0, y)]
    return part.face(ring[::-1] if down else ring, color)


def courses(wall, u0, u1, v0, v1, seed=1, out=0.0, bare=False):
    """Brick as one sees it from the pavement: a plain wall where here and there a group of
    bricks tells the bond, some of them darker or paler out of the kiln. More of it where one looks."""
    rng, W, H = random.Random(seed), .32, .115
    wall.panel(u0, u1, v0, v1, ("brick", "brick", "brick_b")[seed % 3], out)
    low = min(v1, v0 + 4.2)
    for a, b, each in () if bare else ((v0, low, 6.0), (low, v1, 40.0)):
        for _ in range(int((u1 - u0) * (b - a) / each)):
            i0, j0, tone = int(rng.uniform(0, (u1 - u0) / W)), int(rng.uniform(0, (b - a) / H)), rng.choice(("brick_b", "brick_c", "brick_c", "brick_dk"))
            for j in range(rng.randint(2, 5)):
                first = i0 + rng.randint(-1, 1)
                for i in range(first, first + rng.randint(1, 4)):
                    u, v = u0 + (i + .5 * ((j0 + j) % 2)) * W, a + (j0 + j) * H
                    if u > u0 + .02 and u + W < u1 and v + H < b and rng.random() < .8:
                        wall.panel(u, u + W - .022, v, v + H - .020, tone if rng.random() < .8 else "brick_b", out + .006)


def stains(wall, u0, u1, top, seed=1, every=9.0, out=.014):
    """What the rain leaves under a ledge."""
    rng = random.Random(seed * 13 + 5)
    for _ in range(int((u1 - u0) / every)):
        u, w, h = rng.uniform(u0 + .3, u1 - .8), rng.uniform(.10, .30), rng.uniform(.3, .9)
        wall.part.face([wall.at(u + w * .3, top - h, out), wall.at(u + w * .7, top - h, out), wall.at(u + w, top, out), wall.at(u, top, out)], "brick_dk")


def brick(part, x0, z0, x1, z1, top=BASE, sides="wsen", base=0.0, roof="stone_lt", bands=True, foot=0.0, bare=""):
    """A block of brick, with its courses, the lines of its storeys, a coping and stains under it."""
    for n, side in enumerate(sides):
        wall = face(part, side, x0, z0, x1, z1, base)
        seed = int(abs(x0) * 7 + abs(z0) * 3 + n * 17 + top)
        courses(wall, 0, wall.long, -foot, top - base, seed, bare=side in bare)
        if bands:
            for v in range(1, int((top - base) / 4.1) + 1):
                if v * 4.1 < top - base - 1:
                    wall.panel(0, wall.long, v * 4.1, v * 4.1 + .16, "brick_dk", .015)
                    stains(wall, 0, wall.long, v * 4.1, seed + v, 14)
        wall.slab(-.12, wall.long + .12, top - base - .30, top - base + .12, "brick_dk", .10, -.25)
        stains(wall, 0, wall.long, top - base - .30, seed)
        if base < 1:
            wall.panel(0, wall.long, 0, .32, "stone_dk", .02)
    if roof:
        lid(part, x0, z0, x1, z1, top - .05, roof)


def clad(wall, u0, u1, v0, v1, seed, windows=True, out=0.0, size=1.5, sill=.52, step=.5):
    """Strips of three greens in lengths of chance, and one row of small square windows."""
    rng = random.Random(seed)
    rows = max(2, round((v1 - v0) / step))
    last = []
    for i in range(rows):
        a, b, u = v0 + (v1 - v0) * i / rows, v0 + (v1 - v0) * (i + 1) / rows, u0
        row = []
        while u < u1 - .01:
            w = rng.choice((1.4, 2.2, 3.2, 4.6, 6.4))
            over = next((c for p, q, c in last if p <= u < q), None)
            tone = over if over and rng.random() < .42 else rng.choices(GREENS, (.44, .32, .24))[0]
            e = u1 if u + w > u1 - .8 else u + w
            wall.panel(u, e, a, b, tone, out)
            row.append((u, e, tone))
            u = e
        last = row
    if windows:
        count = max(1, round((u1 - u0) / 3.7))
        v = v0 + (v1 - v0) * sill
        for k in range(count):
            u = u0 + (u1 - u0) * (k + .5) / count
            wall.slab(u - size / 2 - .14, u + size / 2 + .14, v - .14, v + size + .14, "bus_grey", out + .10, out - .02)
            half = v + size * .5
            wall.panel(u - size / 2, u + size / 2, v, half - .04, "glass", out + .11)
            wall.panel(u - size / 2, u + size / 2, half + .04, v + size, rng.choice(("glass_lt", "plastic", "glass")), out + .11)


def green_box(part, x0, z0, x1, z1, v0, v1, seed, sides="wsen", windows="wsen", cube=None):
    """One of the boxes that stick out of the brick. `cube`: where its black lattice stands."""
    for n, side in enumerate(sides):
        wall = face(part, side, x0, z0, x1, z1)
        clad(wall, 0, wall.long, v0, v1, seed * 7 + n, side in windows)
        wall.slab(-.06, wall.long + .06, v1 - .08, v1 + .16, "clad_dk", .07, -.2)
    lid(part, x0, z0, x1, z1, v1, "stone")
    lid(part, x0, z0, x1, z1, v0, "bus_grey", True)
    if cube:
        lattice(part, *cube, v1)


def lattice(part, x, z, y, wide=3.6, tall=3.8):
    """A black cube of bars around the machines on a roof."""
    w = wide / 2
    part.box((wide * .7, wide * .7, tall * .55), (x, -z, y + tall * .3), "steel_dk")
    corners = [(x - w, -z - w), (x + w, -z - w), (x + w, -z + w), (x - w, -z + w)]
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
        bar(part, (ax, ay, y), (ax, ay, y + tall), .09, "iron")
        for k in range(1, 6):
            v = y + tall * k / 5
            bar(part, (ax, ay, v), (bx, by, v), .06 if k < 5 else .09, "iron")
        for k in range(1, 5):
            t = k / 5
            bar(part, (ax + (bx - ax) * t, ay + (by - ay) * t, y), (ax + (bx - ax) * t, ay + (by - ay) * t, y + tall), .045, "iron")


HUMMINGBIRD = {                  # in a square of 1: its body, and its wing with the patch at its throat
    "body": [[(.47, .80), (.40, .60), (.38, .34), (.30, .22), (.12, .06), (.20, .02), (.28, .02), (.42, .18), (.56, .36), (.66, .56), (.70, .66), (1.0, .80), (.70, .75), (.66, .82), (.58, .86)]],
    "wing": [[(.50, .66), (.34, .88), (.10, 1.0), (.12, .90), (.02, .88), (.08, .78), (.0, .72), (.10, .66), (.08, .56), (.26, .50), (.44, .46)], [(.68, .66), (.58, .68), (.54, .56), (.62, .50)]],
}


def logo(wall, u, v, size, words=True, out=.12, body="plate", wing="clad_lt"):
    """Ours: a hummingbird in two flat colours, and the name beside it."""
    for k, (name, color) in enumerate((("body", body), ("wing", wing))):
        for ring in HUMMINGBIRD[name]:
            if sum(a * d - b * c for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1])) < 0:
                ring = ring[::-1]
            far = out + .05 * k
            front = [wall.at(u + a * size, v + b * size, far) for a, b in ring]
            back = [wall.at(u + a * size, v + b * size, 0) for a, b in ring]
            wall.part.face(front, color)
            for n in range(len(ring)):
                m = (n + 1) % len(ring)
                wall.part.face([back[n], back[m], front[m], front[n]], color)
    if words:
        wall.words("HAYUELOS", u + size * 1.25 + size * 1.75, v + size * .36, size * .52, "plate", out + .02, 1.5)


def tower(part, x, z, wide=6.4, top=TOWER, glass=None, stripes=(), slit=False, base=0.0, marks=True):
    """A square shaft of brick under a thin flat hat. `stripes`: the heights of its cream bands;
    `slit`: a cream line in the middle of each side, high up; `glass`: from where it is pale glass."""
    w = wide / 2
    for n, side in enumerate("wsen"):
        wall = face(part, side, x - w, z - w, x + w, z + w, base)
        high = (glass or top) - base
        courses(wall, 0, wide, 0, high, int(x + z) + n)
        wall.panel(0, wide, 0, .32, "stone_dk", .02)
        for v in stripes:
            wall.panel(0, wide, v, v + (.46 if glass else .30), "wall_white_dk", .02)
            stains(wall, 0, wide, v, n + int(v * 10), 7)
        if glass:                                                   # pale glass from there up, in panes
            rows = round((top - glass) / 1.55)
            for i in range(rows):
                a, b = high + (top - glass) * i / rows, high + (top - glass) * (i + 1) / rows
                for k in range(4):
                    wall.panel(wide * k / 4 + .04, wide * (k + 1) / 4 - .04, a + .04, b - .04, ("glass_lt", "bus_grey", "glass_lt", "glass_lt", "bus_grey")[(i * 7 + k * 3 + i * k) % 5], .02)
            wall.panel(0, wide, high, top - base, "chrome")
            if marks:
                logo(wall, wide * .5 - 1.5, top - base - 4.6, 3.0, False, .08, "clad_dk", "orange")
        elif slit:
            wall.panel(wide * .5 - .17, wide * .5 + .17, 15.2 - base, top - base - 1.1, "wall_white_dk", .02)
    out = w + 2.3
    part.box((2 * out, 2 * out, .22), (x, -z, top + .62), "hat")
    part.box((2 * out - .5, 2 * out - .5, .16), (x, -z, top + .43), "iron_lt")
    part.box((wide * .8, wide * .8, .4), (x, -z, top + .2), "iron")
    for k in range(-2, 3):                                          # its ribs, seen from the street
        bar(part, (x + k * out * .42, -z - out + .1, top + .32), (x + k * out * .42, -z + out - .1, top + .32), .07, "iron")


# -- the corner of the avenue ----------------------------------------------------------------
CORNER = (5.0, 69.7, 42.0, 97.0)
BOX = 24.5                       # where the louvred box ends towards the south-east


def corner():
    """Brick; over it the box of louvres that leans outwards, and a roof that sticks out."""
    part = Part()
    x0, z0, x1, z1 = CORNER
    brick(part, x0, z0, x1, z1, BASE, "wsn")
    # A brick storey behind the box joins it to the spine.
    brick(part, BOX - .5, z0 + 2, x1, z1 - 1.5, 19.0, "sn", BASE, bands=False)
    # The openings low down in the brick: shut with orange panels.
    west = face(part, "w", x0, z0, x1, z1)
    for u in (4.2, 9.2, 14.2, 21.0):
        west.slab(u, u + 2.6, .5, 3.0, "iron", .02, -.1)
        west.panel(u + .15, u + 2.45, .6, 2.9, "orange", .04)
    west.slab(6.0, 17.4, 8.0, 9.7, "gas", .20, 0, .04)
    west.words("PAPELERICANA", 11.7, 8.85, .86, "plate", .23, 1.4)
    south = face(part, "s", x0, z0, x1, z1)
    logo(south, 3.2, 6.2, 3.9)
    # The box: four corners below, four above, further out.
    low, high = BASE - 1.6, 21.6
    below = [(x0 - 1.0, z0 - .5), (x0 - 1.0, z1 - 4.6), (BOX, z1 - 4.6), (BOX, z0 - .5)]
    above = [(x0 - 3.4, z0 - 2.4), (x0 - 3.4, z1 - 2.0), (BOX, z1 - 2.0), (BOX, z0 - 2.4)]
    spot = lambda k, t: V((*[below[k][i] + (above[k][i] - below[k][i]) * t for i in (0, 1)], low + (high - low) * t)) * 1
    pt = lambda k, t: (lambda q: V((q.x, -q.y, q.z)))(spot(k, t))
    rows = 26
    for a, b, start in ((3, 0, 0.0), (0, 1, 0.0), (1, 2, 0.16)):    # north, west and south
        way = (pt(b, 0) - pt(a, 0)).normalized()
        n = V((way.y, -way.x, 0))
        for i in range(rows):
            t0, t1 = i / rows, (i + 1) / rows
            if t1 <= start:
                continue
            p, q, r, s = pt(a, t0), pt(b, t0), pt(b, t1), pt(a, t1)
            mid0, mid1 = p.lerp(s, .62), q.lerp(r, .62)
            part.face([p + n * .16, q + n * .16, mid1, mid0], "louvre")
            part.face([mid0, mid1, r + n * .16, s + n * .16], "glass" if i % 2 else "louvre_dk")
        count = round((pt(b, 1) - pt(a, 1)).length / 2.6)
        for k in range(count + 1):
            t = k / count
            bar(part, pt(a, start).lerp(pt(b, start), t) + n * .2, pt(a, 1).lerp(pt(b, 1), t) + n * .2, .06, "chrome_dk")
    ring = [pt(k, 0) for k in range(4)]
    part.face([ring[3], ring[2], ring[1], ring[0]], "bus_grey")
    part.face([pt(2, 0), pt(3, 0), pt(3, 1), pt(2, 1)], "louvre_dk")
    for a, b in ((3, 0), (0, 1)):                                   # the pale band under it
        p, q = pt(a, 0), pt(b, 0)
        way = (q - p).normalized()
        n = V((way.y, -way.x, 0)) * .22
        part.face([p + n - V((0, 0, .25)), q + n - V((0, 0, .25)), q + n + V((0, 0, 1.0)), p + n + V((0, 0, 1.0))], "plate")
        part.face([p + n + V((0, 0, 1.0)), q + n + V((0, 0, 1.0)), q + V((0, 0, 1.0)), p + V((0, 0, 1.0))], "plate")
    # The black sign, leaning with the louvres.
    p, q = pt(0, .40), pt(1, .40)
    way, up = (q - p).normalized(), (pt(0, 1) - pt(0, 0)).normalized()
    n = way.cross(up).normalized()
    n = n if n.x < 0 else -n
    c = p.lerp(q, .56) + n * .42
    sign = [c + way * u + up * v for u, v in ((-6.8, -1.25), (6.8, -1.25), (6.8, 1.25), (-6.8, 1.25))]
    part.loft([[s - n * .16 for s in sign], sign], "ink")
    kit.text(part, "BODITEC", 1.55, kit.frame(c + n * .03, way, up), "plate", weight=1.7)
    # The roof: a thin dark slab, a little higher at the corner, with its ribs below.
    rx0, rz0, rx1, rz1 = x0 - 7.4, z0 - 5.6, 38.0, z1 + 1.9
    tall = lambda x: 23.2 - 1.2 * (x - rx0) / (rx1 - rx0)
    top = [V((x, -z, tall(x))) for x, z in ((rx0, rz1), (rx1, rz1), (rx1, rz0), (rx0, rz0))]
    part.loft([[p - V((0, 0, .34)) for p in top], top], "hat")
    under = lambda x, z, d=.34: V((x, -z, tall(x) - d))
    for k in range(12):
        x = rx0 + .6 + (rx1 - rx0 - 1.2) * k / 11
        bar(part, under(x, rz0 + .3, .52), under(x, rz1 - .3, .52), .13, "iron")
    for z in (rz0 + .25, z0 - 2.4, z1 - 2.0, rz1 - .25):
        bar(part, under(rx0 + .3, z, .46), under(rx1 - .3, z, .46), .10, "iron_lt")
    for d in (0, 1.1):                                              # the double strut at the corner
        bar(part, V((x0 - 3.2 + d, -(z1 - 2.2), 21.4)), under(rx0 + 1.2 + d, rz1 - 1.0, .5), .16, "iron")
        bar(part, V((x0 - 3.2 + d, -(z0 - 2.2), 21.4)), under(rx0 + 1.2 + d, rz0 + 1.0, .5), .16, "iron")
    # The clear storey between the box and the roof.
    for side in "wsn":
        wall = face(part, side, x0 - 1.6, z0 - .8, 36, z1 - 3.2)
        wall.panel(0, wall.long, 21.4, 22.4, "plastic")
    # On the north side a block clad in stone sticks out of the brick.
    rng = random.Random(4)
    for side in "wen":
        wall = face(part, side, 24.5, 65.2, 36.5, 71, 0)
        cols, lines = max(3, round(wall.long / 1.2)), 11
        for i in range(cols):
            for j in range(lines):
                wall.panel(wall.long * i / cols, wall.long * (i + 1) / cols, 8.6 + 11 * j / 11, 8.6 + 11 * (j + 1) / 11, rng.choices(("cover", "slab_a", "stone_lt"), (6, 3, 2))[0])
    lid(part, 24.5, 65.2, 36.5, 71, 19.6, "stone")
    lid(part, 24.5, 65.2, 36.5, 71, 8.6, "cover_dk", True)
    return part


# -- the long spine beside Calle 20 ------------------------------------------------------------
SPINE = (42.0, 76.2, 137.6, 99.0)
GREEN_BOXES = [                  # x0, x1, z1, from, to, where the lattice stands: no two alike
    (44.5, 56.5, 102.6, 9.6, 19.0, 53.4), (61.0, 73.0, 103.2, 8.4, 18.2, 63.6), (77.5, 90.5, 102.4, 9.6, 19.0, 87.0),
    (107.5, 119.5, 103.0, 8.8, 18.4, 110.2), (123.0, 134.5, 102.2, 9.8, 19.2, None),
]


def spine():
    """The brick along Calle 20, the green boxes that stick out of it and the end on Carrera 82."""
    part = Part()
    x0, z0, x1, z1 = SPINE
    brick(part, x0, z0, 122.55, z1, BASE, "s", roof=None)
    brick(part, 125.45, z0, x1, z1, BASE, "s", roof=None)
    brick(part, 122.55, z0, 125.45, z1, BASE, "s", 2.0, None, False)      # over the way into the refuge
    lid(part, x0, z0, x1, z1, BASE - .05, "stone_lt")
    brick(part, x0, z0 + 4, x1 - 6, z1 - 3.0, 15.2, "sn", BASE, bands=False)
    # Beside the corner box the green is flush with the wall, under the same roof.
    wall = face(part, "s", BOX + .2, 80, 34.2, 97.5)
    clad(wall, 0, wall.long, BASE - 1.0, 21.2, 3, True, sill=.30)
    for side in "we":
        end = face(part, side, BOX + .2, 80, 34.2, 97.5)
        clad(end, 0, end.long, BASE - 1.0, 21.2, 4, False)
    for n, (a, b, front, low, high, cube) in enumerate(GREEN_BOXES):
        green_box(part, a, z1 - 6, b, front, low, high, 11 + n, "wsen", "s", cube and (cube, front - 4.6))
    # Its end: brick, the green band over it, and the white portal two storeys high.
    end = face(part, "e", x0, z0 - 3.2, x1, z1)
    courses(end, 0, end.long, 0, BASE, 9)
    for v in (4.1, 8.2):
        end.panel(0, end.long, v, v + .16, "brick_dk", .015)
    stains(end, 0, 4, BASE - 1, 3)
    stains(end, 18, end.long, BASE - 1, 4)
    green_box(part, x1 - 9, z0 - 1.6, x1 + .5, z1 + .3, BASE - .9, 19.6, 31, "wsen", "e")
    portal(end, 4.6, 17.4)
    logo(end, end.long - 7.6, 6.0, 3.6, False)
    end.words("HAYUELOS", end.long - 5.6, 4.7, 1.05, "plate", .06, 1.5)
    # Ribs of white metal over the rest of the roof.
    ridged(part, x0, z0, x1 - 9, z1 - 3, 15.3, 1.0, 9)
    return part


def portal(wall, u0, u1, top=10.4):
    """White, two storeys high, all glass inside, with the doors shut below."""
    wall.slab(u0, u1, 0, top, "plate", .55, -.05, .04)
    a, b = u0 + 1.5, u1 - 1.5
    wall.panel(a, b, .1, top - 1.9, "plastic", .57)
    cols = 6
    for i in range(cols):
        for j in range(3):
            v0, v1 = 3.7 + j * 1.6, 3.7 + (j + 1) * 1.6
            wall.panel(a + (b - a) * i / cols + .06, a + (b - a) * (i + 1) / cols - .06, v0 + .05, v1 - .05, ("glass", "glass_lt", "glass")[(i + 2 * j) % 3], .60)
    wall.slab(u0 - .6, u1 + .6, 3.25, 3.6, "plate", 2.6, .4, .03)
    wall.shutter(a, b, .15, 3.1, .62)
    # Barred since the first week: planks, a chain of trolley bars and a notice.
    for k in range(3):
        wall.planks(a + .5 + k * 3.3, a + 3.2 + k * 3.3, .4, 2.4, 5 + k, .72)
    for v in (1.0, 1.9):
        bar(wall.part, wall.at(a, v, .84), wall.at(b, v, .84), .035, "iron")
    wall.slab(a + 3.6, a + 6.4, 2.45, 3.05, "plate", .86, .80)
    wall.words("CERRADO", a + 5.0, 2.75, .36, "blood", .875, 1.6)


def ridged(part, x0, z0, x1, z1, y, tall, count):
    """A white metal roof with ridges along x."""
    step = (z1 - z0) / count
    for k in range(count):
        a, b = z0 + step * k, z0 + step * (k + 1)
        m = (a + b) / 2
        part.face([(x0, -m, y + tall), (x0, -b, y), (x1, -b, y), (x1, -m, y + tall)], "plate")
        part.face([(x1, -m, y + tall), (x1, -a, y), (x0, -a, y), (x0, -m, y + tall)], "bus_grey")
        for x, ring in ((x0, [(-a), (-b)]), (x1, [(-b), (-a)])):
            part.face([(x, ring[0], y), (x, ring[1], y), (x, -m, y + tall)], "bus_grey")


# -- the wide body and the hall of glass -------------------------------------------------------
HALL = (47.2, 1.5, 69.3, 73.0)


SKYLIGHT = (121.0, 19.0, 127.0, 75.0)     # over the hall where the refuge is


def body():
    """The brick towards Calle 22 and Carrera 82, and the metal roofs that only birds see."""
    part = Part()
    brick(part, 69.3, -33, 144.7, 26.8, BASE, "ne", roof=None)
    brick(part, 69.3, 26.8, 137.6, 76.2, BASE, "e", roof=None)
    x0, z0, x1, z1 = SKYLIGHT                       # the roof leaves the skylight of the refuge open
    for ring in ((69.3, -33, 144.7, z0), (69.3, z0, x0, 76.2), (x1, z0, 137.6, 76.2), (137.6, z0, 144.7, 26.8), (x0, z1, x1, 76.2)):
        lid(part, *ring, BASE - .05, "stone_lt")
    for side in "nsew":                             # its rim, seen from above
        rim = face(part, side, x0 - .3, z0 - .3, x1 + .3, z1 + .3, BASE)
        rim.panel(0, rim.long, -.05, .5, "plate")
    brick(part, 112, -33, 144.7, 0, BASE, "w", roof=None)
    brick(part, 51, -22.6, 112, 1.5, BASE - .4, "nw")
    brick(part, 69.3, -33, 112, -22.6, BASE, "w", roof=None)               # the step in Calle 22
    brick(part, 47.2, -18, 61.5, 1.5, 16.4, "wsen")
    ledge = face(part, "s", 137.6, 20, 144.7, 26.8)
    courses(ledge, 0, ledge.long, 0, BASE, 5)
    # Towards Carrera 82: the name, and green beside the last tower.
    east = face(part, "e", 69.3, -33, 144.7, 26.8)
    logo(east, 17.0, 6.2, 3.3)
    clad(east, east.long - 13, east.long - .3, 0, 6.6, 9, False, .06)
    east.slab(east.long - 9.2, east.long - 7.9, .05, 2.3, "bus_grey", .16, .04)
    clad(face(part, "e", 90, 20, 127.0, 62), 0, 42, 13.6, 17.6, 8, False)       # a green storey further back
    ridged(part, 72, -30, 141, 18, BASE, 1.5, 8)
    ridged(part, 72, 18, 120, 74, BASE, 1.5, 9)
    ridged(part, 128, 26, 134, 74, BASE, 1.5, 8)
    part.loft([[(115, -56, 13), (129, -56, 13), (129, -42, 13), (115, -42, 13)], [(122, -49, 18.5)] * 4], "glass")
    # Dark green awnings like small pyramids, along the car park.
    for z in (3, 8.5, 14):
        x, w = 148.6, 2.5
        part.loft([[(x - w, -z - w, 2.6), (x + w, -z - w, 2.6), (x + w, -z + w, 2.6), (x - w, -z + w, 2.6)], [(x, -z, 4.7)] * 4], "green_wood_dk")
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            bar(part, (x + i * (w - .2), -z + j * (w - .2), 0), (x + i * (w - .2), -z + j * (w - .2), 2.7), .05, "iron")
    return part


def hall():
    """A long front of glass and white steel, under a light curved roof on struts."""
    part = Part()
    x0, z0, x1, z1 = HALL
    front = face(part, "w", x0, z0, x1, z1)
    cols, lines, rng = 22, 9, random.Random(8)
    top = 15.5
    for i in range(cols):
        for j in range(lines):
            u0, u1 = front.long * i / cols, front.long * (i + 1) / cols
            v0, v1 = 3.4 + (top - 3.4) * j / lines, 3.4 + (top - 3.4) * (j + 1) / lines
            front.panel(u0, u1, v0, v1, rng.choices(("glass", "glass_lt", "plastic"), (6, 3, 2))[0])
    for j in range(lines + 1):
        v = 3.4 + (top - 3.4) * j / lines
        front.slab(0, front.long, v - .07, v + .07, "plate", .12, -.02)
    for i in range(cols + 1):
        u = front.long * i / cols
        front.slab(u - .08, u + .08, 0, top, "plate", .18 if i % 2 else .42, -.02)
    # Dark terraces and shops at the foot.
    for i in range(11):
        u0, u1 = front.long * i / 11 + .3, front.long * (i + 1) / 11 - .3
        front.panel(u0, u1, 0, 3.3, "plastic")
        if i % 3 == 1:
            front.shutter(u0 + .4, u1 - .4, .1, 2.7)
        else:
            front.planks(u0 + .5, u1 - .5, .5, 2.4, i)
        front.slab(u0, u1, 2.75, 3.4, ("iron", "ink", "green_wood_dk", "zocalo_red")[i % 4], .9, 0, .03)
    # The roof: a shallow curve that comes out over the square, its edge light and thin.
    curve = [(x0 - 6.5, 14.3), (x0 - 3.0, 15.2), (x0 + 1.5, 15.9), (x0 + 8, 16.5), (x1, 16.2)]
    for (xa, ya), (xb, yb) in zip(curve, curve[1:]):
        part.face([(xa, -z1, ya), (xb, -z1, yb), (xb, -z0, yb), (xa, -z0, ya)], "bus_grey")
        part.face([(xa, -z0, ya - .22), (xb, -z0, yb - .22), (xb, -z1, yb - .22), (xa, -z1, ya - .22)], "plate")
    part.face([(x0 - 6.5, -z0, 14.05), (x0 - 6.5, -z1, 14.05), (x0 - 6.5, -z1, 14.35), (x0 - 6.5, -z0, 14.35)], "plate")
    for i in range(12):
        z = z0 + .5 + (z1 - z0 - 1.0) * i / 11
        bar(part, (x0 - .2, -z, 12.4), (x0 - 6.2, -z, 14.0), .09, "plate")       # struts to the edge
        bar(part, (x0 - .2, -z, 9.4), (x0 - 4.4, -z, 14.3), .07, "plate")
        for (xa, ya), (xb, yb) in zip(curve, curve[1:3]):
            bar(part, (xa, -z, ya - .32), (xb, -z, yb - .32), .09, "bus_grey")
    for x, y in ((x0 - 6.3, 14.0), (x0 - 3.0, 14.9)):
        bar(part, (x, -z0, y), (x, -z1, y), .08, "plate")
    # White steel before the glass: posts that open into four arms, and a lattice all along.
    count = 15
    for i in range(count):
        z = z0 + 2.2 + (z1 - z0 - 4.4) * i / (count - 1)
        p = V((x0 - 2.7, -z, 0))
        bar(part, p, p + V((0, 0, 11.2)), .11, "plate")
        for dx, dy, top_y in ((-3.3, -1.1, 14.1), (-3.3, 1.1, 14.1), (2.4, -1.1, 15.4), (2.4, 1.1, 15.4)):
            bar(part, p + V((0, 0, 9.0 if dx < 0 else 10.2)), V((p.x + dx, p.y + dy, top_y)), .06, "plate")
        bar(part, p + V((0, 0, 7.2)), (x0, -z, 7.2), .06, "plate")
        if i < count - 1:
            step = (z1 - z0 - 4.4) / (count - 1)
            for k in range(3):
                a, b, c = (V((x0 - 2.7, -(z + step * t), 0)) for t in (k / 3, (k + .5) / 3, (k + 1) / 3))
                bar(part, a + V((0, 0, 11.2)), b + V((0, 0, 12.3)), .045, "plate")
                bar(part, b + V((0, 0, 12.3)), c + V((0, 0, 11.2)), .045, "plate")
    for v in (11.2, 12.3):
        bar(part, (x0 - 2.7, -z0, v), (x0 - 2.7, -z1, v), .075, "plate")
    # The glass over the front, up to the roof, and the gable towards the north.
    face(part, "e", x0, z0, x1, z1).panel(0, z1 - z0, 12.4, 16.2, "plate")
    north = face(part, "n", x0, z0, x1, z1)
    north.panel(0, north.long, 12, 16.3, "glass")
    return part


# -- over and under Calle 20 -------------------------------------------------------------------
SLAB = (66.0, 107.5, 116.0, 134.0)      # x0, z0, x1, z1
PODIUM = (62.0, 99.0, 137.0, 107.5)
GARAGE = 99.6                    # where the garage under the mall ends


def dip(x):
    """Height of Calle 20: it goes down before the slab and up again after it."""
    points = ((38, 0.0), (46, -.35), (60, DIP + .25), (66, DIP), (114, DIP), (121, DIP + .25), (136, -.35), (144, 0.0))
    if x <= points[0][0] or x >= points[-1][0]:
        return 0.0
    return next(a + (b - a) * (x - p) / (q - p) for (p, a), (q, b) in zip(points, points[1:]) if p <= x <= q)


def underpass():
    """The slab, the beams, the pillars in their colours, the mall's garage and the long grey wall."""
    part = Part()
    x0, z0, x1, z1 = SLAB
    under = TERRACE - .6                       # 3.3 m over the street: a bus goes through
    lid(part, x0, z0, x1, z1, TERRACE, "slab_a")
    lid(part, x0, z0, x1, z1, under + .35, "stone_dk", True)
    px0, pz0, px1, pz1 = PODIUM
    lid(part, px0, pz0, px1, pz1, TERRACE, "slab_b")
    lid(part, px0, pz0, px1, pz1, under + .35, "stone_dk", True)
    for x, side in ((x0, "w"), (x1, "e")):
        beam = face(part, side, x0, z0, x1, z1)
        beam.slab(0, beam.long, under, TERRACE + .75, "stone_lt", .12, -.5, .03)
        beam.slab(0, beam.long, TERRACE - .10, TERRACE + .02, "stone", .16, .1)
    edge = face(part, "s", *PODIUM)
    edge.slab(0, x0 - px0, under, TERRACE + .75, "stone_lt", .10, -.45, .03)
    edge.slab(x1 - px0, edge.long, under, TERRACE + .75, "stone_lt", .10, -.45, .03)
    for v in (.35, .72):
        edge.panel(x1 - px0, edge.long, under + v * 1.35, under + v * 1.35 + .05, "stone", .115)
    end = face(part, "e", *PODIUM)
    end.slab(0, end.long, under, TERRACE + .75, "stone_lt", .05, -.45, .03)
    for x in range(int(x0) + 3, int(x1), 8):                          # beams across, seen from below
        part.box((.5, z1 - z0, .55), (x, -(z0 + z1) / 2, under + .25), "stone")
    # Pillars: green beside the garage, yellow between the lanes, grey on the other side.
    def pillar(x, z, color, wide=.62):
        low = dip(x)
        part.box((wide, wide, under + .4 - low), (x, -z, (under + .4 + low) / 2), color, .03)
        part.box((wide + .03, wide + .03, .9), (x, -z, low + .45), "yellow" if color != "yellow" else "iron")
    for x in range(64, 137, 8):
        pillar(x, 107.0, "blue_wood" if x < 72 else "green_wood")
    for x in range(69, 117, 8):
        pillar(x, 119.3, "yellow", .5)
        pillar(x, 127.4, "stone")
        pillar(x, 133.0, "stone")
    # The garage goes in under the mall: its back wall, its floor and its dark.
    back = face(part, "s", px0, 90, px1, 99.6, DIP)
    door = 124.0 - px0                             # the way into the refuge
    back.panel(0, door - 1.45, 0, under - DIP + .4, "seat_dk")
    back.panel(door + 1.45, back.long, 0, under - DIP + .4, "seat_dk")
    back.panel(door - 1.45, door + 1.45, dip(124.0) + 2.36 - DIP, under - DIP + .4, "seat_dk")
    for k in range(6):
        back.panel(3 + k * 12.4, min(9 + k * 12.4, door - 2.6) if k < 5 else 9 + k * 12.4, .9, 1.5, "yellow", .02)
    for side in "we":
        wall = face(part, side, px0, 99, px1, 107.2, DIP)
        wall.panel(0, wall.long, 0, under - DIP + .4, "stone_dk", -.05)
    # Beams with words.
    beam = face(part, "e", *SLAB)
    beam.slab(6.0, 17.0, under + .30, under + 1.15, "yellow", .20, .1, .02)
    beam.words("ENTRADA SOTANO", 11.5, under + .72, .46, "ink", .23, 1.4)
    edge.slab(px1 - px0 - 17.5, px1 - px0 - 9.0, under - .55, under + .05, "blue_wood", .25, .1, .02)
    edge.words("PARQUEO", px1 - px0 - 13.3, under - .25, .38, "plate", .28, 1.4)
    edge.slab(px1 - px0 - 7.8, px1 - px0 - .6, under - .42, under + .05, "blue_wood", .25, .1, .02)
    edge.words("PARQUEO", px1 - px0 - 4.2, under - .18, .36, "plate", .28, 1.4)
    edge.slab(px1 - px0 - 6.8, px1 - px0 - 1.6, under - .74, under - .46, "yellow", .22, .1, .02)
    edge.words("BIENVENIDOS", px1 - px0 - 4.2, under - .60, .18, "ink", .24, 1.3)
    # The grey wall from the corner to the first pillar, with the lines of its casting.
    wall = Wall(part, (43.0, -107.5), (px0, -107.5), DIP)
    wall.panel(0, wall.long, -.1, TERRACE - DIP + .5, "stone")
    wall.slab(-.1, wall.long, TERRACE - DIP + .4, TERRACE - DIP + .72, "stone_dk", .10, -.4)
    for v in range(1, 8):
        wall.panel(0, wall.long, v * .74, v * .74 + .035, "stone_dk", .01)
    for u in range(1, 5):
        wall.panel(u * 4, u * 4 + .035, 0, TERRACE - DIP + .4, "stone_dk", .01)
    west = Wall(part, (43.0, -99.0), (43.0, -107.5), 0)
    west.panel(0, west.long, -.3, TERRACE + .5, "stone")
    lid(part, 43, 99, px0, 107.5, TERRACE, "hill_a")
    # The far side: a wall beside the street as it goes down and up again.
    far = Wall(part, (144.0, -134.0), (38.0, -134.0), 0)
    far.panel(0, far.long, DIP - .1, .55, "stone")
    far.slab(0, far.long, .50, .72, "stone_dk", .06, -.24)
    side = Wall(part, (137.0, -107.5), (144.0, -107.5), 0)
    side.panel(0, side.long, -.6, .16, "stone")
    return part


def refuge():
    """The way in from the garage: the frame of two steel doors, which are in refugio.py, and
    what the people behind them wrote. Its front is -Y and its origin on the ground."""
    part = Part()
    wall = Wall(part, (-2.6, 0), (2.6, 0), 0)
    for a, b, v0, v1 in ((1.02, 1.16, -.3, 2.50), (4.04, 4.18, -.3, 2.50), (1.02, 4.18, 2.36, 2.50)):
        wall.slab(a, b, v0, v1, "iron", .10)
    wall.words("REFUGIO", 2.6, 2.72, .40, "plate", .02, 1.6)
    wall.slab(4.42, 5.10, 1.05, 1.95, "plate", .03)
    for k, line in enumerate(("NO", "INFECTADOS", "TOQUE Y", "ESPERE")):
        wall.words(line, 4.76, 1.80 - k * .20, min(.13, .60 / kit_wide(line, 1)), "blood" if k < 2 else "ink", .035, 1.3)
    wall.slab(.12, .88, 1.25, 1.75, "yellow", .03)
    wall.words("DESCARGUE", .5, 1.60, .10, "ink", .035, 1.3)
    wall.words("AQUI", .5, 1.42, .12, "ink", .035, 1.3)
    return part


def refuge_lamp():
    """The lamp over its doors: somebody in there still has light."""
    part = Part()
    part.box((.50, .24, .10), (0, -.13, 3.13), "iron", .02)
    part.box((.42, .18, .08), (0, -.14, 3.05), "lamp", .02, slot=GLOW)
    return part


def dive():
    """Calle 20 where it goes down: two carriageways, what lies between them, both pavements
    and the garage of the mall. Yellow kerbs, and yellow and black where cars turn in."""
    part, rng = Part(), random.Random(3)
    K = calle.KERB
    strips = [(GARAGE, 107.5, "garage", 0.0), (107.5, 112.5, "paving", K), (112.5, 118.5, "road", 0.0), (118.5, 120.0, "middle", K), (120.0, 126.0, "road", 0.0), (126.0, 134.0, "paving", K)]
    tones = {"road": (("road",), (1,)), "paving": (("pave", "pave_b"), (3, 2)), "garage": (("brick_b", "brick", "brick_dk"), (4, 3, 1)), "middle": (("brick_dk", "brick_b"), (3, 2))}
    mouth = lambda x: 122 <= x < 134                                 # the pavement is down there
    for z0, z1, what, high in strips:
        colors, weights = tones[what]
        first, last = (62, 137) if what == "garage" else (38, 144)
        lines = max(1, round((z1 - z0) / 2))
        for x in range(first, last, 2):
            a, b = min(x, last), min(x + 2, last)
            up = .015 if what == "paving" and z0 < 110 and mouth(x) else high
            for k in range(lines):
                p, q = z0 + (z1 - z0) * k / lines, z0 + (z1 - z0) * (k + 1) / lines
                part.face([(a, -q, dip(a) + up), (b, -q, dip(b) + up), (b, -p, dip(b) + up), (a, -p, dip(a) + up)], rng.choices(colors, weights)[0])
            if what in ("paving", "middle") and up > .1:
                for z, way in ((z0, 1), (z1, -1)):
                    if z in (107.5, 134.0):
                        continue
                    m = [(a, -z, dip(a) - .02), (b, -z, dip(b) - .02), (b, -z, dip(b) + up + .01), (a, -z, dip(a) + up + .01)]
                    near = what == "paving" and z0 < 110 and 114 <= x < 142       # beside the mouth it is yellow and black
                    tone = ("ink" if (x // 2) % 2 else "yellow") if near else "yellow"
                    part.face(m if way < 0 else m[::-1], tone)
                    e = z + way * .24
                    part.face([(a, -max(z, e), dip(a) + up + .012), (b, -max(z, e), dip(b) + up + .012), (b, -min(z, e), dip(b) + up + .012), (a, -min(z, e), dip(a) + up + .012)], tone)
    at = lambda x, z, y=.02: V((x, -z, dip(x) + y))
    for side in (122, 134):                                          # the ends of the pavement at the mouth
        ring = [at(side, 107.5, 0), at(side, 112.5, 0), at(side, 112.5, K), at(side, 107.5, K)]
        part.face(ring[::-1] if side == 122 else ring, "yellow")
        part.face(ring if side == 122 else ring[::-1], "yellow")
    for k in range(6):                                               # yellow and black over the mouth
        for tone, shift, y in (("yellow", 0, .022), ("ink", .95, .023)):
            x0, x1 = 122.2 + k * 1.95 + shift, 122.2 + k * 1.95 + shift + .9
            for z0, z1, lean in ((109.1, 110.7, .9), (110.7, 112.3, -.9)):
                a, b = (0, lean) if lean > 0 else (-lean, 0)
                q = [(min(134, x0 + b), z1), (min(134, x1 + b), z1), (min(134, x1 + a), z0), (min(134, x0 + a), z0)]
                if q[0][0] < q[1][0]:
                    part.face([at(x, z, y) for x, z in q], tone)
    part.face([at(121.6, 113.05), at(134.4, 113.05), at(134.4, 112.55), at(121.6, 112.55)], "joint")    # the grate
    for k in range(42):
        x = 121.7 + k * .3
        part.face([at(x, 113.03, .026), at(x + .17, 113.03, .026), at(x + .17, 112.57, .026), at(x, 112.57, .026)], "steel_dk")
    for z in (114.9 + .55, 122.9 + .1):                              # lines, worn
        for x in range(40, 142, 6):
            for u, w in ((0, 1.1), (1.3, .8), (2.3, .5)):
                if rng.random() < .8:
                    part.face([at(x + u, z + .07), at(x + u + w, z + .07), at(x + u + w, z - .07), at(x + u, z - .07)], "bus_grey")
    for z in (112.9, 118.2, 120.3, 125.7):                           # a yellow line beside every kerb
        for x in range(38, 144, 3):
            if rng.random() < .88 and not (z < 113 and 119 < x < 135):
                part.face([at(x, z + .06, .016), at(x + 3, z + .06, .016), at(x + 3, z - .06, .016), at(x, z - .06, .016)], "yellow_dk")
    for k in range(16):                                              # what cars and rain have left
        x, z = rng.uniform(40, 142), rng.choice((115.5, 123.0)) + rng.uniform(-2.2, 2.2)
        if dip(x - 2) == dip(x + 2):
            bogota.patch(part, x, -z, dip(x) + .008, rng.uniform(.6, 1.5), rng.uniform(.4, .9), 0, k, ("cobble_d", "cobble_b")[k % 2])
            bogota.oil(part, x + 2.1, -z + .6, dip(x + 2.1) + .009, rng.uniform(.2, .5), k)
    for x, z in ((74, 115.5), (104, 123), (92, 116.4)):
        bogota.manhole(part, x, -z, dip(x) + .012)
    return part


def street_20():
    """What stands beside Calle 20 before the slab: round signs, the blue ones, bollards."""
    out = []
    y = lambda x: dip(x) + calle.KERB
    for kind, x, z in (("limit", 117.6, 112.0), ("arrow", 121.0, 111.6), ("no_parking", 140.5, 111.8), ("no_parking", 60.5, 126.8)):
        out.append(("sign", kind, x, z, 90 if x > 90 else -90, y(x)))
    for x, z in [(121.4, 108.6), (121.4, 110.4), (134.7, 108.6), (134.7, 110.4), (124.2, 107.1), (127.0, 107.1), (129.8, 107.1), (132.6, 107.1)]:
        out.append(("bollard", None, x, z, 0, dip(x) + (0 if z < 107.5 else calle.KERB)))
    return out


# -- the supermarket and what stands before it ---------------------------------------------------
STORE = (46.6, 134.0, 118.7, 214.0)
FRONT = (40.7, 160.0, 46.6, 212.0)


def supermarket():
    """A plain box of brick; its front, towards the car park, dark grey with large sheets."""
    part = Part()
    brick(part, *STORE, 9.6, "sen", roof="bus_grey", foot=1.6, bare="es")
    for z0, z1 in ((STORE[1], FRONT[1]), (FRONT[3], STORE[3])):       # between them it is open behind its front
        brick(part, STORE[0], z0, STORE[2], z1, 9.6, "w", roof=None, foot=1.6)
    x0, z0, x1, z1 = FRONT
    for side in "wsn":
        wall = face(part, side, x0, z0, x1, z1)
        for a, b, v in ((0, 13.4, 0), (13.4, 16.8, 2.9), (16.8, wall.long, 0)) if side == "w" else ((0, wall.long, 0),):
            wall.panel(a, b, v, 4.2, "stone_lt")
        wall.panel(0, wall.long, 4.2, 11.0, "seat_dk")
        wall.slab(-.1, wall.long + .1, 10.8, 11.2, "iron", .12, -.3)
        for v in (5.9, 7.6, 9.3):
            wall.panel(0, wall.long, v, v + .06, "iron", .01)
    lid(part, *FRONT, 11.0, "stone")
    west = face(part, "w", x0, z0, x1, z1)
    west.slab(1.0, 9.6, 5.0, 10.2, "plastic", .14, 0, .02)
    west.words("15%", 5.3, 8.8, 1.7, "plate", .16, 1.5)
    west.words("20%", 5.3, 6.4, 1.9, "clad_lt", .16, 1.5)
    west.slab(10.6, 19.6, 3.4, 4.6, "clad", .9, 0, .04)               # over the entrance
    for a, b in ((11.4, 13.4), (16.8, 18.8)):                          # panes on both sides of the way in
        west.slab(a, b, .15, 3.2, "iron", .05)
        west.panel(a + .08, b - .08, .25, 2.75, "glass", .06)
        west.planks(a + .1, b - .1, .6, 2.4, int(a), .08)
    west.slab(13.3, 16.9, 2.72, 3.22, "steel", .16, -.05)
    for k in range(6):
        u = 21.0 + k * 5.1
        west.slab(u, u + 4.3, .8, 3.8, "plate", .10, 0, .02)
        for i in range(3):
            west.panel(u + .15 + i * 1.36, u + 1.4 + i * 1.36, .95, 3.65, ("glass", "glass_lt", "glass")[(i + k) % 3], .11)
    disc = west.at(33, 7.6, .25)                                      # the green disc of its sign
    part.lathe([(0, 0), (2.9, 0), (2.9, .3), (0, .3)], 20, at=disc, color="clad_lt", axis="X", caps=(True, True))
    west.words("YUMBO", 33, 7.6, 1.0, "plate", .62, 1.7)
    return part


def restaurant():
    """The hamburger place that stands alone: grey slats, a red and blue pylon, a cream half."""
    part = Part()
    x0, z0, x1, z1 = 18.0, 129.0, 39.0, 139.5
    for side in "wsen":
        wall = face(part, side, x0, z0, x1, z1)
        half = wall.long * .46
        wall.panel(0, wall.long, 0, 3.2, "stone_lt")
        wall.panel(0, half, 3.2, 7.2, "louvre_dk")
        for k in range(10):
            wall.slab(0, half, 3.3 + k * .39, 3.5 + k * .39, "louvre", .10, 0)
        wall.panel(half, wall.long, 3.2, 6.6, "wall_white")
        wall.slab(-.1, wall.long + .1, 3.05, 3.35, "yellow", .5, 0, .02)
        for k in range(int(wall.long / 3.4)):
            u = .8 + k * 3.4
            wall.panel(u, u + 2.5, .7, 2.8, ("glass", "plastic")[k % 2], .02)
            if k % 2:
                wall.planks(u, u + 2.5, .9, 2.6, k, .04)
    lid(part, x0, z0, x1, z1, 6.6, "stone")
    south = face(part, "s", x0, z0, x1, z1)
    south.words("HAMBURGUESAS", 16.0, 5.4, .62, "zocalo_red", .05, 1.4)
    west = face(part, "w", x0, z0, x1, z1)
    west.words("PATACON", 7.8, 5.2, .72, "zocalo_red", .05, 1.4)
    part.box((2.6, 1.0, 10.4), (27.2, -140.0, 5.2), "bus_red", .05)
    part.box((.7, 1.1, 10.8), (28.9, -140.0, 5.4), "blue_wood", .04)
    pylon = Wall(part, (25.9, -140.5), (28.5, -140.5), 0)
    pylon.words("P", 1.3, 8.7, 1.8, "yellow", .04, 1.5)
    # The tall blue mast with floodlights.
    part.lathe([(.28, 0), (.16, 24)], 8, at=(41.0, -132.5, 0), color="blue_wood", caps=(False, True))
    for v in (17.0, 24.0):
        part.lathe([(.2, 0), (1.0, .1), (1.0, .5), (.2, .6)], 8, at=(41.0, -132.5, v), color="iron", caps=(True, True))
    return part


def pennants(points, sag=1.2, seed=1):
    """Strings of little flags from one point to the others."""
    part, rng = Part(), random.Random(seed)
    a = V(points[0])
    for b in map(V, points[1:]):
        count = max(6, round((b - a).length / .75))
        spot = lambda t: a.lerp(b, t) - V((0, 0, sag * 4 * t * (1 - t)))
        way = (b - a).normalized() * .22
        for k in range(count):
            p, q = spot(k / count), spot((k + 1) / count)
            part.sweep(SQUARE(.012), [p, q], "canvas")
            m, color = p.lerp(q, .5), rng.choice(("yellow", "blue_wood_lt", "clad", "canvas_red", "plate"))
            tri = [m - way, m + way, m - V((0, 0, .52))]
            part.face(tri, color)
            part.face(tri[::-1], color)
    return part


# -- the footbridge ------------------------------------------------------------------------------
DECK = 5.7
# x0, z0, x1, z1 of the floor of every stretch, and its height at both ends: along x or along z.
LANDING, FOOT_E, FOOT_W = DECK * .5, 104.0, 158.0
STRETCHES = [
    (-29.5, 105.2, 3.0, 107.8, DECK, DECK), (.4, 76.0, 3.0, 105.2, LANDING, DECK), (-2.3, 73.4, 3.0, 76.0, LANDING, LANDING),
    (-2.3, 76.0, .3, FOOT_E, LANDING, calle.KERB), (-29.5, 107.8, -26.9, FOOT_W, DECK, calle.KERB),
]


def lift(xs, zs):
    """Height of the floor of the footbridge at some spots, given as arrays; nan beside it."""
    out = np.full(np.shape(xs), np.nan)
    for x0, z0, x1, z1, a, b in STRETCHES:
        inside = (xs >= x0) & (xs <= x1) & (zs >= z0) & (zs <= z1)
        out = np.where(inside, a + (b - a) * (zs - z0) / (z1 - z0), out)
    return out


def lattice_side(part, a, b, tall=1.25):
    """The side of a footbridge between two points of its floor: grey steel in triangles."""
    a, b = V(a), V(b)
    count = max(1, round((b - a).length / 1.5))
    for h, r in ((-.55, .075), (.08, .05), (tall, .075)):
        bar(part, a + V((0, 0, h)), b + V((0, 0, h)), r, "steel_dk")
    for k in range(count + 1):
        p = a.lerp(b, k / count)
        bar(part, p - V((0, 0, .55)), p + V((0, 0, tall)), .045, "steel_dk")
        if k < count:
            q = a.lerp(b, (k + 1) / count)
            low, high = (p, q) if k % 2 else (q, p)
            bar(part, low - V((0, 0, .5)), high + V((0, 0, .08)), .035, "chrome_dk")
            bar(part, low + V((0, 0, .08)), high + V((0, 0, tall)), .035, "chrome_dk")


def footbridge(piece):
    """Over the avenue at the mouth of Calle 20, with two long ramps: on this side they fold
    before the brick. In pieces, so that the browser can leave out what it does not see."""
    part = Part()
    floors = {"deck": (0,), "east": (1, 2, 3), "west": (4,)}[piece]
    for k in floors:
        x0, z0, x1, z1, a, b = STRETCHES[k]
        ring = [V((x0, -z0, a)), V((x1, -z0, a)), V((x1, -z1, b)), V((x0, -z1, b))]
        part.face(ring[::-1], "chrome_dk")
        part.face([p - V((0, 0, .16)) for p in ring], "iron_lt")
    if piece == "deck":
        sides = [((-29.5, 105.2, DECK), (.4, 105.2, DECK)), ((-26.9, 107.8, DECK), (3.0, 107.8, DECK)), ((3.0, 107.8, DECK), (3.0, 105.2, DECK)), ((-29.5, 105.2, DECK), (-29.5, 107.8, DECK))]
        piers = [(-28.0, 106.5, DECK), (-15.5, 106.5, DECK), (-3.4, 106.5, DECK)]
    elif piece == "east":
        L = LANDING
        sides = [((3.0, 105.2, DECK), (3.0, 76.0, L)), ((3.0, 76.0, L), (3.0, 73.4, L)), ((.4, 105.2, DECK), (.4, 76.0, L)), ((3.0, 73.4, L), (-2.3, 73.4, L)), ((-2.3, 73.4, L), (-2.3, 76.0, L)),
                 ((-2.3, 76.0, L), (-2.3, FOOT_E, calle.KERB)), ((.3, 76.0, L), (.3, FOOT_E, calle.KERB))]
        piers = [(1.7, 97, 4.85), (1.7, 86, 3.8), (.35, 74.6, L)]
    else:
        sides = [((-26.9, 107.8, DECK), (-26.9, FOOT_W, calle.KERB)), ((-29.5, 107.8, DECK), (-29.5, FOOT_W, calle.KERB))]
        piers = [(-28.2, 118, 4.6), (-28.2, 129, 3.4)]
    for (xa, za, ya), (xb, zb, yb) in sides:
        lattice_side(part, (xa, -za, ya), (xb, -zb, yb))
    for x, z, h in piers:
        part.box((.5, .5, h - .6), (x, -z, (h - .6) / 2), "stone_lt", .03)
        for s in (-1, 1):
            along_z = piece != "deck"
            o = V((s * 1.25, 0, 0)) if along_z else V((0, s * 1.25, 0))
            bar(part, V((x, -z, h - 2.0)), V((x, -z, h - .5)) + o, .09, "chrome_dk")
    return part


# -- the square in the north -----------------------------------------------------------------------
RAMP = [(-5, 60.5), (1.5, 59.3), (8, 55.5), (14.5, 49.5), (21, 43), (27.5, 36), (33, 27.5), (36.4, 16), (37.4, 2), (37.0, -14), (37.0, -26), (37.0, -38.5)]
LANE = [(-5, 3.0), (3, 5.0), (12, 10.5), (22, 15.4), (33.8, 17.4)]     # leaves the avenue and joins it
WIDE = 3.2                       # half of its carriageway


def along(points, step=2.0):
    """The curve through some points, in equal steps: [(x, z, to the right of the way)]."""
    def curve(p0, p1, p2, p3, t):
        return [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)]
    ends = [points[0], *points, points[-1]]
    fine = [curve(*ends[i:i + 4], k / 24) for i in range(len(ends) - 3) for k in range(24)] + [list(points[-1])]
    total = [0.0]
    for a, b in zip(fine, fine[1:]):
        total.append(total[-1] + math.dist(a, b))
    count, out, k = round(total[-1] / step), [], 0
    for i in range(count + 1):
        want = total[-1] * i / count
        while k < len(total) - 2 and total[k + 1] < want:
            k += 1
        t = (want - total[k]) / max(1e-6, total[k + 1] - total[k])
        out.append([fine[k][j] + (fine[k + 1][j] - fine[k][j]) * t for j in (0, 1)])
    result = []
    for i, (x, z) in enumerate(out):
        (ax, az), (bx, bz) = out[max(0, i - 1)], out[min(len(out) - 1, i + 1)]
        d = math.hypot(bx - ax, bz - az)
        result.append((x, z, (-(bz - az) / d, (bx - ax) / d)))
    return result


def walk_along(points, count):
    """`count` points at equal distances on a line with corners."""
    total = [0.0]
    for a, b in zip(points, points[1:]):
        total.append(total[-1] + math.dist(a, b))
    out = []
    for i in range(count):
        want = total[-1] * i / (count - 1)
        k = next((k for k in range(len(points) - 1) if total[k + 1] >= want - 1e-9), len(points) - 2)
        t = (want - total[k]) / (total[k + 1] - total[k])
        out.append(tuple(points[k][j] + (points[k + 1][j] - points[k][j]) * t for j in (0, 1)))
    return out


def square():
    """The way round the square, the lawn that it goes round, and the wavy paving up to the glass."""
    part, rng = Part(), random.Random(5)
    way = along(RAMP)
    up, green = calle.KERB, .10
    edge = lambda k, out: (way[k][0] + way[k][2][0] * out, way[k][1] + way[k][2][1] * out)
    inner = 1 if edge(len(way) // 2, 1)[0] > way[len(way) // 2][0] else -1       # which side the mall is on
    at = lambda p, y: (p[0], -p[1], y)
    def quad(a, b, c, d, y, color):
        f = part.face([at(a, y), at(b, y), at(c, y), at(d, y)], color)
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    n = len(way)
    mall = walk_along([(-5, 71), (47.6, 71), (47.6, 1.5), (47.6, -18), (51.5, -22), (51.5, -38.5)], n)
    lawn = walk_along([(-5, 57), (-1.5, 56), (-1.5, -38.5), (33.6, -38.5)], n)
    for k in range(n - 1):
        for a, b in ((-WIDE, 0), (0, WIDE)):
            quad(edge(k, a), edge(k + 1, a), edge(k + 1, b), edge(k, b), .004, "road")
        for s in (-1, 1):                                                # kerbs
            p, q, r, t = edge(k, s * WIDE), edge(k + 1, s * WIDE), edge(k + 1, s * (WIDE + .24)), edge(k, s * (WIDE + .24))
            quad(p, q, r, t, up + .01, "kerb")
            f = part.face([at(p, -.02), at(q, -.02), at(q, up + .01), at(p, up + .01)], "kerb_dk")
            f.normal_update()
            if f.normal.x * way[k][2][0] * -s - f.normal.y * way[k][2][1] * -s < 0:
                f.normal_flip()
        if k % 3 == 0 and k % 7:
            quad(edge(k, -.07), edge(k + 1, -.07), edge(k + 1, .07), edge(k, .07), .014, "bus_grey")
        for target, side, y in ((mall, inner, up), (lawn, -inner, green)):
            a0, a1, b0, b1 = edge(k, side * (WIDE + .24)), edge(k + 1, side * (WIDE + .24)), target[k], target[k + 1]
            far = max(math.dist(a0, b0), math.dist(a1, b1))
            lines = max(1, min(26, round(far / 1.6)))
            for j in range(lines):
                mix = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                s0, s1 = j / lines, (j + 1) / lines
                if side == inner:
                    d = far * (s0 + s1) / 2                                 # metres from the kerb: first a plain pavement
                    wave = math.sin((d + 1.5 * math.sin(k * .62)) * 1.05)
                    color = rng.choice(("pave", "pave_b")) if d < 3.2 else "arepa" if wave > .25 else "wall_white" if wave > -.45 else "wall_white_dk"
                else:
                    color = "lawn" if j or rng.random() < .55 else rng.choice(("lawn", "cover_dk"))      # worn beside the kerb
                quad(mix(a0, b0, s0), mix(a1, b1, s0), mix(a1, b1, s1), mix(a0, b0, s1), y, color)
    return part


def lane():
    """The way that leaves the avenue over the lawn, with its white hatching and two arrows."""
    part, way, wide = Part(), along(LANE), 6.4
    n = len(way)
    high = lambda k: .165 * min(1, k / 2)
    def strip(k, a, b, color, up, back=0.0, ahead=1.0):
        (x0, z0, n0), (x1, z1, n1) = way[k], way[k + 1]
        spot = lambda t, o: (x0 + (x1 - x0) * t + (n0[0] + (n1[0] - n0[0]) * t) * o, -(z0 + (z1 - z0) * t + (n0[1] + (n1[1] - n0[1]) * t) * o), high(k) + (high(k + 1) - high(k)) * t + up)
        f = part.face([spot(back, a), spot(ahead, a), spot(ahead, b), spot(back, b)], color)
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    for k in range(n - 1):
        strip(k, -wide / 2, wide / 2, "road", 0)
        if k:
            strip(k, -wide / 2 - .28, -wide / 2, "kerb", .05)
            strip(k, wide / 2, wide / 2 + .28, "kerb", .05)
        if k < 15:
            strip(k, .95, 1.10, "plate", .012)
        if k % 2 and k < 14:
            strip(k, 1.3, wide / 2 - .15, "plate", .012, .1, .55)
        if k % 2 == 0:
            strip(k, -1.1, -.98, "bus_grey", .012, 0, .6)
    for k, o in ((15, -1.9), (15, .3)):
        for j in range(4):
            strip(k, o - .42 + .10 * j, o + .42 - .10 * j, "plate", .013 + .0005 * j, .15 + .12 * j, .27 + .12 * j)
        strip(k, o - .07, o + .07, "plate", .013, .6, 1)
    for k, color in ((4, "cobble_d"), (9, "cobble_b")):
        strip(k, -2.6, -1.3, color, .006, .1, .9)
    return part


def sails():
    """White triangles of cloth stretched over the terraces."""
    part = Part()
    for x, z, turn, big in ((30, 58, 20, 1.0), (37, 52, 200, 1.1), (38.5, 42, 90, .95), (33, 48.5, 310, .9), (24, 61.5, 160, .9)):
        a = [math.radians(turn + k * 120) for k in range(3)]
        tips = [V((x + 5.2 * big * math.cos(t), -z + 5.2 * big * math.sin(t), h)) for t, h in zip(a, (5.4, 3.1, 3.6))]
        mid = V((x, -z, 3.75))
        for p, q in zip(tips, tips[1:] + tips[:1]):
            m = p.lerp(q, .5).lerp(mid, .28)
            for tri, tone in (([p, m, mid], "plate"), ([m, q, mid], "canvas")):
                part.face(tri, tone)
                part.face(tri[::-1], "bus_grey")
        for p in tips:
            bar(part, (p.x, p.y, 0), p + V((0, 0, .15)), .06, "plate")
    return part


# -- trees ---------------------------------------------------------------------------------------
def acacia(seed=1, tall=7.0):
    """A wide flat crown in layers on a forked trunk."""
    part, rng = Part(), random.Random(seed)
    fork = V((rng.uniform(-.2, .2), rng.uniform(-.2, .2), tall * .30))
    def limb(a, b, r0, r1):
        part.sweep([(math.cos(math.tau * i / 6), math.sin(math.tau * i / 6)) for i in range(6)], [a, a.lerp(b, .5) + V((0, 0, .12)), b], "trunk", up=(.3, 1, 0), scale=[r0, (r0 + r1) / 2, r1])
    limb(V((0, 0, -.05)), fork, tall * .036, tall * .028)
    clumps = [(k * 2.4 + rng.uniform(-.3, .3), tall * far * rng.uniform(.85, 1.15), high + rng.uniform(-.04, .04), wide)
              for far, high, wide, count in ((.52, .66, .15, 7), (.36, .78, .17, 6), (.16, .88, .18, 3)) for k in range(count)]
    for n, (a, far, high, wide) in enumerate(clumps):
        c = V((far * math.cos(a), far * math.sin(a), tall * high))
        if n < 6:
            limb(fork, c, tall * .017, tall * .007)
        r, rings = tall * wide * rng.uniform(.9, 1.2), []
        for t, h in ((.50, -.42), (1.0, -.10), (.90, .26), (.42, .56)):
            rings.append([(c.x + r * t * rng.uniform(.80, 1.18) * math.cos(math.tau * i / 7 + n), c.y + r * t * rng.uniform(.80, 1.18) * math.sin(math.tau * i / 7 + n), c.z + r * h * rng.uniform(.75, 1.2)) for i in range(7)])
        part.loft(rings, ("hill_b", "hill_d", "hill_d", "hill_b", "hill_a")[n % 5])
    return part


def frond(part, root, a, long, rise, drop, wide, color, dark, segments=5):
    """A leaf of a palm, bent over, with a fold along its middle."""
    way, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    spine = []
    for k in range(segments + 1):
        t = k / segments
        spine.append(V(root) + way * long * t + V((0, 0, rise * math.sin(t * 1.9) - drop * t * t)))
    for k in range(segments):
        w0, w1 = (wide * math.sin(math.pi * min(1, .12 + .86 * t / segments)) for t in (k, k + 1))
        for s in (-1, 1):
            quad = [spine[k], spine[k + 1], spine[k + 1] + side * s * w1 - V((0, 0, w1 * .55)), spine[k] + side * s * w0 - V((0, 0, w0 * .55))]
            part.face(quad if s < 0 else quad[::-1], color)
            part.face(quad[::-1] if s < 0 else quad, dark)


def feather(part, root, a, long, rise, drop, wide, color, dark, segments=6):
    """A leaf of a date palm: long, folded along its middle, its edge cut into leaflets."""
    way, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    spine = [V(root) + way * long * t + V((0, 0, rise * math.sin(t * 1.9) - drop * t * t)) for t in (k / segments for k in range(segments + 1))]
    for k in range(segments):
        t = (k + .5) / segments
        w = wide * min(1, .35 + 2.6 * t) * (1 - .55 * max(0, t - .5) * 2)
        step = spine[k + 1] - spine[k]
        for s in (-1, 1):
            low = lambda q, out: spine[k] + step * q + side * s * out - V((0, 0, out * .62))
            ring = [spine[k], spine[k + 1], low(1.55 if k < segments - 1 else 1.2, w), low(.55, w * .62)]
            part.face(ring if s < 0 else ring[::-1], color)
            part.face(ring[::-1] if s < 0 else ring, dark)


def palm(seed=1, tall=6.0, kind="fan"):
    """`fan`: slender, with a skirt of dry leaves, as before the entrance; `date`: low and huge."""
    part, rng = Part(), random.Random(seed)
    if kind == "date":
        rows = 7
        for k in range(rows):                                        # the stumps of old leaves
            a, b = tall * k / rows, tall * (k + 1) / rows
            part.lathe([(.60, a), (.70, a + (b - a) * .7), (.58, b)], 9, color=("wool_dk", "wood")[k % 2], phase=.5 * (k % 2), caps=(False, k == rows - 1))
        for ring, (count, long, rise, drop) in enumerate(((17, 5.0, .4, 1.5), (17, 5.3, 1.9, 3.1), (16, 5.2, 3.5, 3.5), (14, 4.7, 4.9, 2.9), (10, 3.7, 5.6, 1.7))):
            for k in range(count):
                feather(part, (0, 0, tall + .12 * ring), math.tau * (k + ring * .5) / count + rng.uniform(-.1, .1), long * rng.uniform(.88, 1.1), rise * rng.uniform(.85, 1.15), drop, .62, ("frond", "lawn", "hill_a", "frond")[(k * 3 + ring) % 4], "hill_d")
        return part
    lean = rng.uniform(-.25, .25)
    part.loft([[(lean * h + r * math.cos(math.tau * i / 7), r * math.sin(math.tau * i / 7), tall * h) for i in range(7)] for h, r in ((0, .27), (.2, .20), (1, .17))], "trunk", caps=(False, True))
    c = (lean, 0, tall)
    part.loft([[(lean + r * math.cos(math.tau * i / 8), r * math.sin(math.tau * i / 8), tall + h) for i in range(8)] for h, r in ((-1.7, .34), (-1.0, .62), (-.1, .30))], "plank_dk")
    for ring, (count, long, rise, drop) in enumerate(((9, 1.55, .25, 1.2), (9, 1.6, .9, .9), (6, 1.35, 1.35, .3))):
        for k in range(count):
            frond(part, c, math.tau * (k + ring * .5) / count + rng.uniform(-.12, .12), long * rng.uniform(.9, 1.1), rise, drop, .42, ("hill_a", "leaf_dk", "hill_b")[(k + ring) % 3], "hill_d", 3)
    return part


def fence(long, tall=1.7):
    """The black fence round the car park, along +X."""
    part = Part()
    for v in (.25, tall - .3):
        bar(part, (0, 0, v), (long, 0, v), .025, "iron")
    for k in range(int(long / .22) + 1):
        bar(part, (k * .22, 0, .1), (k * .22, 0, tall), .012, "iron")
    for k in range(int(long / 2.6) + 1):
        bar(part, (k * 2.6, 0, 0), (k * 2.6, 0, tall + .15), .045, "iron")
    return part


def planter(long=3.0):
    """The dark stepped planters with a palm in each."""
    part = Part()
    part.box((long, 2.6, .5), (0, 0, .25), "wool_dk", .03)
    part.box((long + .5, .5, .42), (0, -1.5, .21), "stone_dk", .03)
    part.box((long - .4, 2.2, .3), (0, 0, .62), "hill_d", .05)
    return part


def grey_wall(long, tall=3.2):
    """The wall of grey blocks behind the supermarket, with its posts and its wire."""
    part = Part()
    wall = Wall(part, (0, 0), (long, 0))
    rng = random.Random(2)
    for i in range(round(long / 1.6)):
        for j in range(4):
            wall.panel(i * 1.6, min(long, (i + 1) * 1.6), tall * j / 4, tall * (j + 1) / 4, rng.choices(("stone_dk", "cobble_a", "cobble_b"), (4, 2, 1))[0])
    for k in range(int(long / 4) + 1):
        part.box((.34, .34, tall + 1.3), (k * 4, 0, (tall + 1.3) / 2), "stone_lt", .02)
    for v in (tall + .55, tall + 1.1):
        bar(part, (0, 0, v), (long, 0, v), .02, "chrome_dk")
    return part


def tank():
    """The white water tank and the blue and white mast of the telephones."""
    part = Part()
    part.lathe([(4.6, 0), (4.6, 7.4), (4.3, 7.7), (0, 8.4)], 20, color="bus_grey", caps=(False, False))
    for v in (2.4, 4.9, 7.3):
        part.lathe([(4.66, v), (4.66, v + .12)], 20, color="stone_lt", caps=(False, False))
    for k in range(20):
        a = math.tau * k / 20
        bar(part, (4.5 * math.cos(a), 4.5 * math.sin(a), 7.5), (4.5 * math.cos(a), 4.5 * math.sin(a), 8.6), .03, "tile_d")
    for k in range(9):
        w0, w1 = .95 - k * .06, .95 - (k + 1) * .06
        color = "blue_wood" if k % 2 == 0 else "plate"
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            bar(part, (12 + i * w0, 3 + j * w0, k * 3.6), (12 + i * w1, 3 + j * w1, (k + 1) * 3.6), .08, color)
            i2, j2 = (-j, i)
            bar(part, (12 + i * w0, 3 + j * w0, k * 3.6), (12 + i2 * w1, 3 + j2 * w1, (k + 1) * 3.6), .045, color)
    return part


# x, z, width, top of the shaft, from where it is pale glass, its bands, and whether it has the
# line high up. Two on Calle 20, the one beside the entrance on Carrera 82 and the one of
# glass at the corner of Calle 22: each as its photo has it.
TOWERS = [
    (39.4, 98.6, 6.2, 24.5, None, (2.6, 4.2, 5.8, 7.4, 9.0, 12.6), False), (99.0, 100.4, 6.4, 25.5, None, (5.8, 7.4, 9.0, 12.6), False),
    (141.4, 67.6, 7.2, 26.5, None, (2.3, 3.9, 5.4, 6.9, 8.4, 10.2), True), (147.6, -34.5, 7.0, 25.5, 11.0, (2.4, 4.4, 6.3, 8.2, 10.1), False),
]


def tower_at(n):
    part = Part()
    x, z, wide, top, glass, stripes, slit = TOWERS[n]
    tower(part, x, z, wide, top, glass, stripes, slit)
    if n == 2:                                                      # iron landings between it and the wall
        for v in (7.6, 12.0, 16.2):
            part.box((3.0, 2.2, .16), (x - 2.2, -(z + wide / 2 + 1.0), v), "iron")
            rail(part, [(x - .75, -(z + wide / 2), v), (x - .75, -(z + wide / 2 + 2.0), v)], 1.1, "iron", .4, 2, .03)
        part.box((2.2, 2.0, 7.4), (x - 2.6, -(z + wide / 2 + 1.0), 15.8), "brick_dk")
    return part


def hedge(long, seed=1):
    """Low shrubs in a row, along +X."""
    part, rng = Part(), random.Random(seed)
    u = 0.0
    while u < long:
        r = rng.uniform(.5, .85)
        part.loft([[(u + r * t * math.cos(math.tau * i / 7 + u), r * t * .8 * math.sin(math.tau * i / 7 + u), r * h) for i in range(7)] for t, h in ((.8, 0), (1.05, .5), (.8, 1.1), (.3, 1.45))], rng.choice(("hill_a", "hill_b", "hill_d")))
        u += r * 1.5
    return part


def kiosk(seed=1):
    """A dark box with an awning, shut: the cafés of the square."""
    part = Part()
    wall = [Wall(part, a, b) for a, b in (((-2.4, -1.5), (2.4, -1.5)), ((2.4, -1.5), (2.4, 1.5)), ((2.4, 1.5), (-2.4, 1.5)), ((-2.4, 1.5), (-2.4, -1.5)))]
    for w in wall:
        w.panel(0, w.long, 0, 2.9, "seat_dk")
        w.slab(-.1, w.long + .1, 2.7, 3.05, "iron", .15, -.2)
    wall[0].shutter(.5, 4.3, .9, 2.4)
    wall[0].slab(.3, 4.5, 2.45, 2.6, ("zocalo_red", "orange", "clad")[seed % 3], 1.3, 0, .02)
    lid(part, -2.4, -1.5, 2.4, 1.5, 2.9, "iron")
    return part


def fuel():
    """The petrol station at the south corner. Its shop is in ayuelos_locales.py."""
    part = Part()
    part.box((15, 9, .9), (0, 0, 5.6), "bus_red", .05)
    part.box((15.2, 9.2, .22), (0, 0, 5.2), "plate", .02)
    for x in (-5, 5):
        for y in (-2.4, 2.4):
            part.box((.5, .5, 5.2), (x, y, 2.6), "stone_lt", .03)
        part.box((1.0, .7, 1.7), (x, 0, .95), "plate", .05)
        part.box((.8, .74, .5), (x, 0, 1.35), "yellow", .02)
    kit.text(part, "GASOLINA", .62, kit.frame((0, -4.53, 5.6), (1, 0, 0), (0, 0, 1)), "plate", weight=1.6)
    part.box((1.4, .5, 7.5), (-9, -4, 3.75), "bus_red", .04)
    part.box((1.2, .54, 2.2), (-9, -4, 6.2), "yellow", .03)
    return part
