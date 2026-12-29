"""Pieces of Ayuelos: the stepped mall with its square, the footbridge, the big
supermarket, the CAI, the gated brick flats and what stands in the streets around.

Every piece has its own origin on the ground; tools/build_ayuelos.py sets them down.
Metres, Z up. Fronts face -Y, as in the rest of the kit.

Look: Blender -b --factory-startup --python ayuelos.py -- look <folder> [name ...]
"""
import math
import os
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import apartamento
import calle
import kit
from kit import GLASS, GLOW, Part

V = Vector
KERB = calle.KERB
Z = lambda degrees: Matrix.Rotation(math.radians(degrees), 3, "Z")
SQUARE = lambda r: [(-r, -r), (r, -r), (r, r), (-r, r)]


def letters():
    """Colours and letters that the kit does not have by itself."""
    apartamento.colours()
    g = kit.GLYPHS
    g.setdefault("Q", (4, g["O"][1] + [[(2.4, 1.6), (4.3, -.4)]]))
    g.setdefault("Í", (0, g["I"][1] + [[(-.5, 7.3), (.5, 8.3)]]))
    g.setdefault("É", (3.6, g["E"][1] + [[(1.3, 7.3), (2.3, 8.3)]]))


class Wall:
    """A wall as seen from outside, between two points on the ground: u goes along it to
    the right of whoever looks at it, v up, and out towards him."""

    def __init__(self, part, a, b, base=0.0):
        self.part, self.a = part, V((a[0], a[1], base))
        way = V((b[0] - a[0], b[1] - a[1], 0))
        self.long = way.length
        self.u = way.normalized()
        self.n = V((self.u.y, -self.u.x, 0))

    def at(self, u, v, out=0.0):
        return self.a + self.u * u + self.n * out + V((0, 0, v))

    def panel(self, u0, u1, v0, v1, color, out=0.0, slot=0):
        """One face, looking out."""
        return self.part.face([self.at(u0, v0, out), self.at(u1, v0, out), self.at(u1, v1, out), self.at(u0, v1, out)], color, slot)

    def slab(self, u0, u1, v0, v1, color, out=.1, back=0.0, chamfer=0.0, slot=0):
        """A box whose front is `out` before the wall and whose back is at `back`."""
        turn = Matrix((self.u, -self.n, V((0, 0, 1)))).transposed()
        return self.part.box((u1 - u0, out - back, v1 - v0), self.at((u0 + u1) / 2, (v0 + v1) / 2, (out + back) / 2), color, chamfer, turn=turn, slot=slot)

    def frame(self, u=0.0, v=0.0, out=0.0):
        """For letters: centred there."""
        return kit.frame(self.at(u, v, out), self.u, (0, 0, 1))

    def words(self, text, u, v, height, color, out=.02, weight=1.3, gap=1.7, slot=0):
        kit.text(self.part, text, height, self.frame(u, v, out), color, weight=weight, gap=gap, slot=slot)

    def planks(self, u0, u1, v0, v1, seed, out=.05, step=.34):
        """Boards nailed over an opening, each a little off."""
        rng = random.Random(seed)
        turn = Matrix((self.u, -self.n, V((0, 0, 1)))).transposed()
        for i in range(max(2, round((v1 - v0) / step))):
            v = v0 + (i + .5) * (v1 - v0) / max(2, round((v1 - v0) / step))
            self.part.box((u1 - u0 + .24 + rng.uniform(-.1, .1), .035, .21), self.at((u0 + u1) / 2 + rng.uniform(-.05, .05), v, out + .012 * (i % 2)), rng.choice(("plank", "plank_dk", "plank_lt")), .008,
                          turn=turn @ Matrix.Rotation(math.radians(rng.uniform(-6, 6)), 3, "Y"))

    def shutter(self, u0, u1, v0, v1, out=.0, color="steel", dark="steel_dk"):
        """A roller shutter that is down: broad ribs, lighter and darker by turns."""
        rows = max(3, round((v1 - v0) / .30))
        for i in range(rows):
            a, b = v0 + (v1 - v0) * i / rows, v0 + (v1 - v0) * (i + 1) / rows
            self.panel(u0, u1, a, b - .05, color, out + .02)
            self.part.face([self.at(u0, b - .05, out + .02), self.at(u1, b - .05, out + .02), self.at(u1, b, out - .02), self.at(u0, b, out - .02)], dark)
        self.slab(u0 - .08, u0, v0, v1, "iron_lt", out + .06, out - .04)
        self.slab(u1, u1 + .08, v0, v1, "iron_lt", out + .06, out - .04)
        self.slab(u0 - .10, u1 + .10, v1, v1 + .22, "iron_lt", out + .12, out - .04, .02)


def bar(part, a, b, r, color):
    """A square bar from one point to another."""
    a, b = V(a), V(b)
    up = (0, 1, 0) if abs((b - a).normalized().z) > .9 else (0, 0, 1)
    part.sweep(SQUARE(r), [a, b], color, up=up)


def rail(part, path, tall=1.0, color="steel_dk", post=1.5, bars=2, r=.025):
    """A railing along points on the floor."""
    path = [V(p) for p in path]
    for a, b in zip(path, path[1:]):
        for k in range(bars):
            z = V((0, 0, tall * (k + 1) / bars))
            bar(part, a + z, b + z, r, color)
        count = max(1, round((b - a).length / post))
        for i in range(count + 1):
            p = a.lerp(b, i / count)
            bar(part, p, p + V((0, 0, tall)), r, color)


# -- the mall -------------------------------------------------------------------
MALL_TALL, MALL_FLOOR = 15.5, 5.0
# Seen from above, the stepped outline of the real one, 120 by 110 m; the notch in front of
# the entrance is the square. Counter-clockwise, x to the south-east, y to the north-east.
MALL = [(0, -104), (46, -104), (46, -110), (76, -110), (76, -100), (106, -100), (106, -48), (120, -48), (120, 0), (76, 0), (76, -6), (30, -6), (30, -62), (0, -62)]
ENTRANCE = (26.0, 42.0)          # along the wall of the square, from its north end
# Its walls by the side that one sees them from: each is a piece, so that the browser can
# leave out what is behind the player.
MALL_SIDES = {"north": (8, 9, 10), "square": (11, 12), "west": (13, 0, 1), "south": (2, 3, 4), "east": (5, 6, 7)}
# What there is at street level in every bay of a wall, from left to right: a shop window
# with its name, or d a service door, s a shutter, c a loading door, p a poster, g a grating.
BAYS = {
    0: "CAFE p BELLEZA d OPTICA MODA g VIAJES", 1: "g", 2: "DULCES CELULARES d TELAS JOYERIA", 3: "g d", 4: "s d s g d",
    5: "d c c c g d s g s", 6: "g d", 7: "MASCOTAS g DEPORTES p d MUSICA p JUGUETES g", 8: "p p s p p s p p", 9: "g",
    10: "HOGAR DAMAS s ZAPATOS HOMBRES d MUEBLES TELAS", 11: "LOQUITEL RELOJES p HELADOS CAFE LIBRERIA BANCO", 12: "p p p p p", 13: "PAPELERIA p DEPORTES g ZAPATOS d BANCO",
}


def mall(side=None):
    """The outside of the mall, or one side of it. Its entrance is a piece of its own,
    mall_entrance(), and so is the roof."""
    part, count = Part(), len(MALL)
    for i, a in enumerate(MALL):
        if side and i not in MALL_SIDES[side]:
            continue
        b, rng = MALL[(i + 1) % count], random.Random(11 + i)
        wall = Wall(part, a, b)
        long = wall.long
        wing = i in (0, 13, 12)                       # the cinema's
        east = i in (6, 7, 8, 9)
        main, dark = ("wall_blue", "wall_blue_dk") if wing else ("wall_ochre", "wall_ochre_dk") if east else ("wall_terra", "wall_terra_dk")
        spans, at = [], 0.0
        for u0, u1 in [ENTRANCE] if i == 11 else []:
            spans.append((at, u0))
            at = u1
        spans.append((at, long))
        things = iter(BAYS[i].split())
        for u0, u1 in spans:
            wall.panel(u0, u1, .62, 4.55, main)
            wall.slab(u0, u1, 0, .62, "zocalo_grey", .07)
            wall.slab(u0, u1, .62, .72, "stone_dk", .10)
            wall.panel(u0, u1, 4.55, 9.55, dark)
            wall.panel(u0, u1, 9.55, MALL_TALL - .9, main)
            for v in (MALL_FLOOR, 2 * MALL_FLOOR):
                wall.slab(u0, u1, v - .55, v + .05, "wall_white", .16)
            wall.slab(u0, u1, MALL_TALL - 1.0, MALL_TALL, "wall_white", .20)
            # Pillars cut the long walls into bays; upstairs a recessed square in each, and
            # over it the windows of the third storey.
            bays = max(1, round((u1 - u0) / 5.6))
            for k in range(bays + 1):
                u = u0 + (u1 - u0) * k / bays
                lo, hi = max(u - .22, u0), min(u + .22, u1)
                if hi - lo > .1:
                    wall.slab(lo, hi, .0, MALL_TALL - 1.0, "wall_white_dk", .13)
            for k in range(bays):
                c, w = u0 + (u1 - u0) * (k + .5) / bays, (u1 - u0) / bays
                wall.slab(c - w * .33, c + w * .33, 6.0, 8.6, "wall_white", .05)
                wall.panel(c - w * .33 + .14, c + w * .33 - .14, 6.14, 8.46, rng.choice(("wall_blue", "wall_ochre", "zocalo_red", "cart_green")) if (k + i) % 3 == 0 else dark, .055)
                for s in (-1, 1):
                    m, h = c + s * w * .20, w * .16
                    wall.slab(m - h - .07, m + h + .07, 11.03, 12.87, "wall_white", .05)
                    wall.panel(m - h, m + h, 11.1, 12.8, rng.choice(("glass", "seat_dk", "seat_dk", "glass_lt")), .055)
                    wall.slab(m - .03, m + .03, 11.1, 12.8, "wall_white", .075, .05)
                bay(wall, c, next(things, "g"), i * 20 + k)
        wall.slab(-.05, long + .05, MALL_TALL, MALL_TALL + .12, "wall_white_dk", .28, -.35)
        for u, low, high, words, size, color, ink in BOARDS.get(i, ()):
            half = kit_wide(words, size) / 2 + size * .45
            wall.slab(u - half, u + half, low, high, color, .30, 0, .05)
            wall.words(words, u, (low + high) / 2, size, ink, .31, slot=GLOW)
    return part


def kit_wide(words, height, weight=1.3, gap=1.7):
    """How wide kit.text writes them."""
    return (sum(kit.GLYPHS[c][0] + gap + weight for c in words) - gap) * height / (6 + weight)


# The big signs on its walls: along the wall, from, to, words, height of the letters, colours.
BOARDS = {
    0: ((23, 10.5, 14.0, "HAYUELOS", 2.3, "zocalo_red", "plate"),),
    5: ((35, 10.6, 13.6, "HAYUELOS", 1.9, "zocalo_red", "plate"),),
    7: ((24, 10.5, 14.0, "CINÉPOLAS", 2.2, "ink", "yellow"),),
    8: ((22, 5.6, 9.4, "CINÉPOLAS", 2.5, "ink", "yellow"),),
    10: ((23, 5.6, 9.3, "FALTABELLA", 2.4, "knit", "plate"),),
    12: ((15, 5.5, 9.3, "GIMNASIO", 2.4, "ink", "yellow"),),
    13: ((21, 10.4, 14.1, "HAYUELOS", 2.6, "zocalo_red", "plate"),),
}


def mall_roof():
    """Only what the light and a bird need of it: large faces, and the machines."""
    part = Part()
    roof = part.face([(x, y, MALL_TALL - .35) for x, y in MALL], "zocalo_grey")
    roof.normal_update()
    if roof.normal.z < 0:
        roof.normal_flip()
    for k in range(9):                                # a skylight over the hall
        x = 44 + 5 * k
        part.loft([[(x, -58, MALL_TALL - .3), (x + 4.6, -58, MALL_TALL - .3), (x + 4.6, -40, MALL_TALL - .3), (x, -40, MALL_TALL - .3)], [(x + 2, -55, MALL_TALL + 1.8), (x + 2.6, -55, MALL_TALL + 1.8), (x + 2.6, -43, MALL_TALL + 1.8), (x + 2, -43, MALL_TALL + 1.8)]], "glass")
    for x, y in ((38, -86), (82, -84), (100, -16), (90, -28), (16, -92), (60, -98), (50, -16)):
        part.box((3.4, 2.4, 1.9), (x, y, MALL_TALL + .6), "steel", .05)
        part.box((2.4, 1.4, .3), (x, y, MALL_TALL + 1.7), "steel_dk", .03)
    return part


COLORS = ("blue_wood", "orange", "zocalo_red", "cart_green", "knit", "wall_blue_dk", "zocalo_green")


def bay(wall, u, what, seed):
    """What one bay of the mall has at street level."""
    if what == "g":                                   # a grating of the machines
        wall.slab(u - 1.1, u + 1.1, 2.9, 4.0, "iron_lt", .08)
        for k in range(6):
            wall.slab(u - 1.0, u + 1.0, 3.0 + k * .16, 3.06 + k * .16, "iron", .11, .08)
    elif what == "d":                                 # a service door, locked, with its lamp
        wall.slab(u - .72, u + .72, 0, 2.32, "iron_lt", .10)
        wall.panel(u - .60, u + .60, .14, 2.2, "seat", .105)
        wall.slab(u - .02, u + .02, .14, 2.2, "ink", .11)
        wall.slab(u - .60, u + .60, .95, 1.09, "steel", .14, .10)
        wall.slab(u - .16, u + .16, 2.55, 2.75, "lens", .26, 0, .02)
        wall.slab(u - .9, u + .9, 0, .13, "stone", .75)
    elif what in "sc":                                # a shutter that is down; c for lorries
        half, high = (1.5, 2.9) if what == "s" else (1.9, 3.5)
        wall.shutter(u - half, u + half, .02, high, .10)
        if what == "c":
            for s in (-1, 1):
                wall.slab(u + s * (half + .32) - .14, u + s * (half + .32) + .14, 0, 1.1, "yellow", .34, 0, .03)
            wall.slab(u - 1.2, u + 1.2, 3.82, 4.36, "yellow", .12, 0, .02)
            wall.words("CARGA", u, 4.09, .38, "ink", .13)
        else:
            wall.planks(u - 1.2, u + 1.2, .5, 1.7, seed, .22, .5)
    elif what == "p":                                 # a poster of the cinema in its frame
        wall.slab(u - .95, u + .95, 1.0, 3.7, "iron", .10, 0, .02)
        wall.panel(u - .82, u + .82, 1.13, 3.57, ("wall_blue_dk", "blood", "zocalo_green", "seat_dk")[seed % 4], .105)
        wall.panel(u - .82, u + .82, 1.13, 1.7, "ink", .107)
        wall.part.lathe([(.42, 0), (.42, .004)], 10, wall.at(u, 2.6, .108), ("yellow", "canvas", "orange", "red_light")[seed // 2 % 4], turn=Matrix((wall.u, V((0, 0, 1)), wall.n)).transposed())
    else:
        color = COLORS[(seed * 3 + len(what)) % len(COLORS)]
        vitrine(wall, u, what, seed, seed % 3 == 1, color, "ink" if color == "orange" else "plate")


def vitrine(wall, u, name, seed, broken=False, color="wall_blue", ink="plate"):
    """A shop window that gives onto the street, 3.4 m wide: boarded up, or broken with
    planks behind the hole."""
    wall.slab(u - 1.85, u + 1.85, .45, .62, "stone", .22, -.02, .02)
    for a, b, c, d in ((u - 1.85, u - 1.70, .62, 3.10), (u + 1.70, u + 1.85, .62, 3.10), (u - 1.85, u + 1.85, 2.98, 3.12), (u - .04, u + .04, .62, 3.0)):
        wall.slab(a, b, c, d, "iron", .14)
    wall.panel(u - 1.70, u + 1.70, .62, 2.98, "inside", .03)
    if broken:
        wall.part.face([wall.at(u - 1.70, .62, .09), wall.at(u - .04, .62, .09), wall.at(u - .5, 1.3, .09), wall.at(u - 1.1, 1.0, .09), wall.at(u - 1.70, 1.7, .09)], "glass_lt")
        wall.planks(u + .1, u + 1.66, .85, 2.75, seed, .13, .45)
    else:
        wall.planks(u - 1.6, u + 1.6, .75, 2.9, seed, .17)
    wall.slab(u - 2.0, u + 2.0, 3.28, 4.18, color, .24, 0, .03)
    wall.words(name, u, 3.73, .44, ink, .25, weight=1.4)


def mall_entrance():
    """The way into the mall, shut: a white portal sixteen metres wide with glass over the
    doors, and the shutters down. The doors are as high as any. Origin in the middle of the
    wall, on the ground."""
    part = Part()
    half, top = 8.0, 11.4
    wall = Wall(part, (-half, 0), (half, 0))
    for a, b in ((-.8, .75), (2 * half - .75, 2 * half + .8)):
        wall.slab(a, b, 0, top, "wall_white", 1.5, -.2, .06)
    wall.slab(-.8, 2 * half + .8, top, top + 3.2, "zocalo_red", 1.7, -.2, .08)
    wall.words("HAYUELOS", half, top + 1.6, 2.0, "plate", 1.72, weight=1.35, slot=GLOW)
    # Glass over the doors.
    wall.panel(.75, 2 * half - .75, 3.3, top, "seat_dk", .02)
    wide, high = (2 * half - 1.5) / 8, (top - 3.4) / 4
    for k in range(8):
        for j in range(4):
            u0, v0 = .75 + k * wide, 3.4 + j * high
            wall.panel(u0 + .05, u0 + wide - .05, v0 + .05, v0 + high - .05, "glass" if (k * 3 + j) % 4 else "glass_lt", .05)
    for k in range(9):
        wall.slab(.75 + k * wide - .05, .75 + k * wide + .05, 3.3, top, "steel", .14)
    for j in range(4):
        wall.slab(.75, 2 * half - .75, 3.4 + j * high - .06, 3.4 + j * high + .06, "steel", .14)
    # A canopy, and the shutters under it.
    wall.slab(.3, 2 * half - .3, 3.0, 3.3, "wall_white", 3.2, 0, .05)
    step = (2 * half - 1.5) / 7
    for k in range(7):
        wall.shutter(.75 + k * step + .05, .75 + (k + 1) * step - .05, .0, 2.76, .0)
    for k in range(8):
        wall.slab(.75 + k * step - .05, .75 + k * step + .05, 0, 3.0, "iron_lt", .12)
    wall.planks(.95 + 2 * step, .55 + 3 * step, .5, 1.9, 7, .10, .48)
    wall.planks(.95 + 5 * step, .55 + 6 * step, .4, 2.2, 8, .10, .48)
    return part


def totem(tall=12.0):
    """The tall sign by the avenue: the name of the mall, and those of its big stores."""
    part = Part()
    part.box((3.2, 1.3, .6), (0, 0, .3), "stone", .04)
    for s in (-1, 1):
        part.box((.28, .5, tall), (s * 1.3, 0, tall / 2), "wall_white", .03)
    for turn in (0, 180):
        for low, high, words, color, ink in ((tall - 2.1, tall, "HAYUELOS", "zocalo_red", "plate"), (tall - 3.6, tall - 2.3, "CINÉPOLAS", "ink", "yellow"), (tall - 5.1, tall - 3.8, "FALTABELLA", "knit", "plate"), (tall - 6.6, tall - 5.3, "YUMBO", "blue_wood_dk", "yellow"), (tall - 8.1, tall - 6.8, "ÍZI", "cart_green_dk", "plate")):
            m = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation((0, 0, (low + high) / 2))
            board = Part()
            board.box((3.4, .62, high - low), (0, 0, 0), color, .03)
            size = min((high - low) * .5, 3.0 / kit_wide(words, 1))
            kit.text(board, words, size, kit.frame((0, -.32, 0), (1, 0, 0), (0, 0, 1)), ink, weight=1.3, slot=GLOW)
            part.add(board, m)
    return part


def tent(color="orange", dark="yellow_dk", seed=1):
    """A ridge tent for two, its door towards -Y open: whoever slept in it is gone."""
    part, rng = Part(), random.Random(seed)
    x, y, top = 1.05, 1.15, 1.25
    ridge = [V((0, -y, top)), V((rng.uniform(-.1, .1), y, top - .12))]
    for s in (-1, 1):
        low = [V((s * x, -y, .02)), V((s * x, y, .02))]
        for face, tone in (([low[0], low[1], ridge[1], ridge[0]], color), ([low[1], low[0], ridge[0], ridge[1]], dark)):
            part.face(face if s > 0 else [face[1], face[0], face[3], face[2]], tone)
        part.face([low[0], ridge[0], V((s * .55, -y - .02, .02))][::s], dark)          # the door, folded back
        part.face([low[0], ridge[0], V((s * .55, -y - .02, .02))][::-s], color)
        bar(part, (0, s * y, 0), (0, s * y, top + .06), .018, "steel")
        for q in low:
            bar(part, q, q + V((s * .35, 0, 0)), .008, "plate")
    back = [V((x, y, .02)), V((-x, y, .02)), ridge[1]]
    part.face(back, color)
    part.face(back[::-1], dark)
    part.box((1.9, 2.1, .05), (0, 0, .035), "seat_dk")
    part.box((.62, 1.7, .10), (-.35, .1, .10), "wall_blue_dk", .03)
    part.box((.45, .28, .10), (-.35, .85, .19), "plate", .03)
    return part


def suitcase(color="seat_dk", lying=False):
    """A suitcase, on its wheels or on its side."""
    part = Part()
    part.box((.46, .26, .66), (0, 0, .41), color, .04)
    for z in (.24, .58):
        part.box((.47, .27, .035), (0, 0, z), "iron")
    for s in (-1, 1):
        bar(part, (s * .13, .09, .72), (s * .13, .09, 1.02), .012, "steel")
        part.box((.05, .09, .08), (s * .17, 0, .04), "rubber")
    bar(part, (-.14, .09, 1.02), (.14, .09, 1.02), .018, "ink")
    if lying:
        for v in part.bm.verts:
            v.co = V((v.co.x, .41 - v.co.z, v.co.y + .135))
    return part


def drum():
    """An oil drum in which somebody kept a fire going."""
    part = Part()
    part.lathe([(.29, 0), (.29, .30), (.305, .31), (.29, .32), (.29, .60), (.305, .61), (.29, .62), (.29, .88), (.26, .88), (.26, .70)], 12, color="wood_dk", caps=(True, False))
    part.lathe([(.26, .70), (0, .74)], 12, color="ink", caps=(False, False))
    rng = random.Random(2)
    for k in range(5):
        a = rng.uniform(0, math.tau)
        bar(part, (.1 * math.cos(a), .1 * math.sin(a), .7), (.24 * math.cos(a + 2), .24 * math.sin(a + 2), 1.0 + .1 * (k % 2)), .025, "ink" if k % 2 else "plank_dk")
    return part


def bedsheet(words, wide=5.6, tall=2.0, size=1.0, ink="blood"):
    """A bed sheet with words painted by hand, hung by its corners: it looks to -Y, the
    origin in the middle of its upper edge."""
    part, rng = Part(), random.Random(len(words))
    n = 8
    line = lambda k, low: V((-wide / 2 + wide * k / n, -.04 - .05 * (k % 2), (-tall + rng.uniform(-.06, .1)) if low else -.16 * math.sin(math.pi * k / n)))
    up, down = [line(k, False) for k in range(n + 1)], [line(k, True) for k in range(n + 1)]
    for k in range(n):
        part.face([down[k], down[k + 1], up[k + 1], up[k]], "plate" if k % 3 else "arepa")
    step = wide * .82 / len(words)
    for k, letter in enumerate(words):                # no two letters at the same height
        if letter != " ":
            at = V((-wide * .41 + step * (k + .5), -.12, -tall * .52 + rng.uniform(-.09, .09)))
            a = math.radians(rng.uniform(-7, 7))
            kit.text(part, letter, size * rng.uniform(.9, 1.08), kit.frame(at, (math.cos(a), 0, math.sin(a)), (-math.sin(a), 0, math.cos(a))), ink, weight=1.25)
    for s in (0, n):
        bar(part, up[s], up[s] + V((0, .05, .7)), .012, "canvas")
    return part


def far_tower(wide=18.0, deep=16.0, storeys=12, seed=1, color="tile_b", dark="tile_d"):
    """A tower a few streets away: a box with its windows, front to -Y and no back."""
    part, rng = Part(), random.Random(seed)
    x, y, tall = wide / 2, deep / 2, storeys * STOREY + .8
    corners = [(-x, -y), (x, -y), (x, y), (-x, y)]
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        wall.panel(0, wall.long, 0, tall, color)
        wall.slab(-.1, wall.long + .1, tall, tall + .8, dark, .1, -.3)
        if i == 2:
            continue
        count = round(wall.long / 3)
        for s in range(storeys):
            wall.panel(0, wall.long, s * STOREY + 3.0, s * STOREY + 3.18, "wall_white_dk", .02)
            for k in range(count):
                u, v = wall.long * (k + .5) / count, s * STOREY + 1.2
                wall.panel(u - .9, u + .9, v, v + 1.4, rng.choice(("seat_dk", "seat_dk", "glass", "curtain")), .03)
    part.face([(-x, -y, tall), (x, -y, tall), (x, y, tall), (-x, y, tall)], "zocalo_grey")
    part.box((4, 4, 2.6), (x * .2, 0, tall + 1.3), dark)
    return part


# -- the footbridge ----------------------------------------------------------------
DECK = 5.0


def bridge(long, wide=4.0):
    """The footbridge from the mall to the supermarket: a yellow truss with a curved
    roof. Runs along Y, the origin under the middle of its near end; the last metres of
    the right side are open for the stairs."""
    part = Part()
    half = wide / 2
    part.box((wide, long, .28), (0, long / 2, DECK - .14), "slab_a", .02)
    for s in (-1, 1):
        part.box((.16, long, .42), (s * (half - .08), long / 2, DECK - .21), "yellow_dk", .02)
    bays = max(2, round(long / 2.4))
    gap = (long - 2.1, long) if long > 5 else (long, long)
    for s in (-1, 1):
        x = s * (half - .08)
        bar(part, (x, 0, DECK + 2.55), (x, long, DECK + 2.55), .07, "yellow")
        for k in range(bays + 1):
            y = long * k / bays
            bar(part, (x, y, DECK), (x, y, DECK + 2.55), .06, "yellow")
        for k in range(bays):
            y0, y1 = long * k / bays, long * (k + 1) / bays
            if s > 0 and y1 > gap[0] + .3:
                continue
            bar(part, (x, y0, DECK + 1.15), (x, y1, DECK + 2.5), .035, "yellow_dk")
        end = gap[0] if s > 0 else long
        rail(part, [(x, .05, DECK), (x, end, DECK)], 1.1, "yellow", 1.2, 3, .022)
    # The roof: green sheets over three arcs, some of them gone.
    arc = [(half + .15, 2.55), (half * .7, 3.05), (0, 3.3), (-half * .7, 3.05), (-half - .15, 2.55)]
    for k in range(bays + 1):
        y = long * k / bays
        for (x0, z0), (x1, z1) in zip(arc, arc[1:]):
            bar(part, (x0, y, DECK + z0), (x1, y, DECK + z1), .045, "yellow_dk")
    for k in range(bays):
        y0, y1 = long * k / bays, long * (k + 1) / bays
        for j, ((x0, z0), (x1, z1)) in enumerate(zip(arc, arc[1:])):
            if (k * 4 + j) % 7 == 3:
                continue
            quad = [(x0, y0 + .04, DECK + z0 + .05), (x0, y1 - .04, DECK + z0 + .05), (x1, y1 - .04, DECK + z1 + .05), (x1, y0 + .04, DECK + z1 + .05)]
            part.face(quad, "green_wood_lt")
            part.face([(x, y, z - .02) for x, y, z in quad[::-1]], "green_wood")
    return part


RISE, TREAD = .18, .30


def flight(top=DECK, foot=KERB, wide=1.7, landing=1.3):
    """Straight stairs up to the bridge, with a landing half way. They climb towards +X
    from the origin; gives back the part and where every tread is: x0, x1, height."""
    part = Part()
    count = round((top - foot) / RISE)
    rise = (top - foot) / count
    treads, x = [], 0.0
    for i in range(count):
        deep = landing if i == count // 2 - 1 else TREAD
        treads.append((x, x + deep, foot + rise * (i + 1)))
        x += deep
    treads[-1] = (treads[-1][0], treads[-1][1], top)
    half = wide / 2
    for x0, x1, z in treads:
        part.box((x1 - x0 + .03, wide - .12, .07), ((x0 + x1) / 2 - .015, 0, z - .035), "stone_lt", .008)
        part.face([(x0, half - .06, z - rise), (x0, -half + .06, z - rise), (x0, -half + .06, z), (x0, half - .06, z)], "stone_dk")
    # Closed sides, so that nobody ends up below it.
    for s in (-1, 1):
        y = s * half
        outline = [(0, 0)] + [p for x0, x1, z in treads for p in ((x0, z), (x1, z))] + [(treads[-1][1], 0)]
        for x0, x1, z in treads:
            quad = [(x0, y, 0), (x1, y, 0), (x1, y, z + .02), (x0, y, z + .02)]
            part.face(quad if s < 0 else quad[::-1], "wall_white_dk")
            inner = [(x0, y - s * .06, z - .05), (x1, y - s * .06, z - .05), (x1, y - s * .06, z + .02), (x0, y - s * .06, z + .02)]
            part.face(inner[::-1] if s < 0 else inner, "wall_white_dk")
            part.face([(x0, y, z + .02), (x1, y, z + .02), (x1, y - s * .06, z + .02), (x0, y - s * .06, z + .02)][::1 if s < 0 else -1], "yellow_dk")
        middle = treads[count // 2 - 1]
        low, high = (0, foot + rise), (middle[0], middle[2])
        for (xa, za), (xb, zb) in ((low, high), (high, (middle[1], middle[2])), ((middle[1], middle[2] + rise), (treads[-1][1], top))):
            for h in (.55, 1.0):
                bar(part, (xa, y - s * .03, za + h), (xb, y - s * .03, zb + h), .025, "yellow")
            for k in range(3):
                t = k / 2
                p = V((xa + (xb - xa) * t, y - s * .03, za + (zb - za) * t))
                bar(part, p, p + V((0, 0, 1.0)), .025, "yellow")
    return part, treads


# -- the two big stores ------------------------------------------------------------------
# One building of 100 by 120 m on columns, in the axes of the mall's outline: below, the dark
# car park, of which one walks the first 32 m; at the height of the bridge a terrace round two
# sides, and behind it both stores, one high storey.
STORES = (21, -118, 121, -238)   # x0, y1 (Calle 20), x1, y0
UPSTAIRS = (26, -124.5)          # corner of the walls behind the terrace
CEILING, STORE_TALL = 3.3, 12.6
FAR_RAIL = -141                  # from here on the railing of the terrace is only seen from afar
HALL_END = -149.8                # where the car park is walled off
SPLIT = 80                       # Yumbo to the west of it, Ízi to the east
DOORS = {"yumbo": (54.7, 67.3), "izi": (93.0, 105.6)}
CAR_DOORS = [(-133, -127), (-146, -140)]                         # in the west side
FRONT_DOORS = [(36, 43), (70, 77), (98, 105), (113, 115.5)]      # towards Calle 20
STORE_BAYS = {"yumbo": ((31, "PAN"), (39, "FRUTAS"), (47, "CARNES"), (75, "OFERTAS")), "izi": ((86, "PINTURAS"), (111, "MADERAS"), (117, "JARDIN"))}


def stores():
    part = Part()
    x0, y1, x1, y0 = STORES
    u0, v1 = UPSTAIRS
    # The slab: ceiling of the car park, floor of the terrace, and the band around it.
    part.face([(x0, HALL_END, CEILING), (x0, y1, CEILING), (x1, y1, CEILING), (x1, HALL_END, CEILING)], "stone_dk")
    part.face([(x0, y0, DECK), (u0, y0, DECK), (u0, v1, DECK), (x0, v1, DECK)], "slab_b")
    part.face([(x0, v1, DECK), (x1, v1, DECK), (x1, y1, DECK), (x0, y1, DECK)], "slab_b")
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    walls = [Wall(part, corners[i], corners[(i + 1) % 4]) for i in range(4)]         # south, east, north, west
    for wall in walls[1:]:                               # nobody sees it from the south
        wall.panel(0, wall.long, CEILING, DECK, "wall_white")
        wall.slab(0, wall.long, DECK - .30, DECK + .02, "blue_wood", .10)
        wall.slab(0, wall.long, CEILING, CEILING + .22, "blue_wood_dk", .06)
    for a in range(1, 4):                                # beams
        y = y1 + (HALL_END - y1) * a / 4
        part.box((x1 - x0 - .4, .35, .32), ((x0 + x1) / 2, y, CEILING - .16), "stone")
    for i in range(13):
        for j in range(4):
            x, y = x0 + .5 + (x1 - x0 - 1) * i / 12, y1 - .5 + (HALL_END - y1 + .5) * j / 4
            part.box((.55, .55, CEILING), (x, y, CEILING / 2), "stone_lt", .04)
            part.box((.58, .58, .9), (x, y, .75), "yellow", .04)
    # Closed to the south and east; low walls elsewhere, with ways in for cars and people.
    walls[1].panel(0, walls[1].long, 0, CEILING, "wall_white_dk")
    walls[1].slab(0, walls[1].long, 0, .9, "zocalo_grey", .05)
    for k in range(1, 20):
        walls[1].slab(k * 6 - .2, k * 6 + .2, 0, CEILING, "wall_white", .08)
    inside = [Wall(part, (x1 - .22, y1), (x1 - .22, HALL_END)), Wall(part, (x1, HALL_END), (x0, HALL_END))]
    for wall in inside:
        wall.panel(0, wall.long, 0, CEILING, "wall_white_dk")
        wall.panel(0, wall.long, 0, 1.0, "zocalo_red", .01)
    for k, words in enumerate(("BODEGA", "", "BASURAS", "", "BODEGA", "", "CUARTO DE BOMBAS")):      # the wall at the end
        u = 9 + 13.5 * k
        if words:
            inside[1].shutter(u - 1.5, u + 1.5, KERB, 2.35, .04)
            inside[1].words(words, u, 2.82, .30, "ink", .05)
        else:
            inside[1].panel(u - 1.6, u + 1.6, 1.3, 2.6, "zocalo_green", .02)
            inside[1].words("SALIDA", u, 1.95, .5, "plate", .03)
    north, west = walls[2], walls[3]
    end = y1 - HALL_END                                  # beyond it nobody looks in
    west.panel(end, west.long, 0, CEILING, "wall_white_dk")
    west.slab(end, west.long, 0, .9, "zocalo_grey", .05)
    for wall, ways, long in ((north, [(x1 - b, x1 - a) for a, b in FRONT_DOORS], north.long), (west, [(y1 - b, y1 - a) for a, b in CAR_DOORS], end)):
        at = 0.0
        for a, b in sorted(ways) + [(long, long)]:
            if a - at > .2:
                wall.slab(at, a, 0, .95, "zocalo_grey", 0, -.22)
                wall.slab(at, a, .95, 1.05, "yellow", .03, -.25)
            at = b
    for a, b in CAR_DOORS:
        west.slab(y1 - b - .2, y1 - a + .2, 2.55, CEILING, "yellow", .12, 0, .02)
        west.words("PARQUEADERO", y1 - (a + b) / 2, 2.93, .44, "ink", .13)
    for a, b in FRONT_DOORS[1:3]:
        north.slab(x1 - b - .2, x1 - a + .2, 2.55, CEILING, "yellow", .12, 0, .02)
        north.words("PARQUEADERO", x1 - (a + b) / 2, 2.93, .44, "ink", .13)
    # Upstairs: the walls of the stores, with a hole for each entrance.
    front, side = Wall(part, (x1, v1), (u0, v1), DECK), Wall(part, (u0, v1), (u0, y0), DECK)
    right, back = Wall(part, (x1, y0), (x1, v1), DECK), Wall(part, (u0, y0), (x1, y0), DECK)
    tall = STORE_TALL - DECK
    at = 0.0
    for name, (a, b) in (("izi", DOORS["izi"]), ("yumbo", DOORS["yumbo"]), ("", (u0, u0))):
        a, b = x1 - b, x1 - a
        for c, d in ((at, min(a, x1 - SPLIT)), (max(at, x1 - SPLIT), a)) if at < x1 - SPLIT < a else ((at, a),):
            if d - c > .05:
                front.panel(c, d, 0, tall, "wall_white")
                front.slab(c, d, 0, .8, "blue_wood" if c >= x1 - SPLIT - .01 else "cart_green", .06)
        if name:
            front.panel(a, b, 3.3, tall, "wall_white")
        at = b
    for a, b, color in ((0, x1 - SPLIT, "cart_green"), (x1 - SPLIT, front.long, "blue_wood")):
        front.slab(a, b, tall - .9, tall, color, .14)
        front.slab(a, b, tall, tall + .12, "wall_white_dk", .20, -.3)
    front.slab(x1 - SPLIT - .3, x1 - SPLIT + .3, 0, tall, "wall_white_dk", .16)
    for name, bays in STORE_BAYS.items():                # what is on offer, behind boards
        dark = "blue_wood_dk" if name == "yumbo" else "cart_green_dk"
        for k, (x, words) in enumerate(bays):
            u = x1 - x
            front.slab(u - 2.2, u + 2.2, .8, 3.2, "iron", .10, 0, .02)
            front.panel(u - 2.05, u + 2.05, .95, 3.05, "inside", .105)
            front.planks(u - 1.9, u + 1.9, 1.0, 2.9, 40 + k + len(name), .15, .46)
            front.slab(u - 2.2, u + 2.2, 3.4, 4.3, dark, .20, 0, .03)
            front.words(words, u, 3.85, .5, "yellow" if name == "yumbo" else "plate", .21)
    back.panel(0, back.long, 0, tall, "wall_white")
    for wall, color in ((side, "blue_wood"), (right, "cart_green")):
        wall.panel(0, wall.long, 0, tall, "wall_white")
        wall.slab(0, wall.long, 0, .8, color, .06)
        wall.slab(0, wall.long, tall - .9, tall, color, .14)
        wall.slab(0, wall.long, tall, tall + .12, "wall_white_dk", .20, -.3)
        for k in range(1, round(wall.long / 6)):
            wall.slab(k * 6 - .2, k * 6 + .2, .8, tall - .9, "wall_white_dk", .08)
    for u, words, color, ink, wall in ((13, "YUMBO", "blue_wood_dk", "yellow", side), (70, "YUMBO", "blue_wood_dk", "yellow", side), (right.long - 16, "ÍZI", "cart_green_dk", "plate", right)):
        half = kit_wide(words, 3.4, 1.7) / 2 + 1.2
        wall.slab(u - half, u + half, 1.5, 6.3, color, .42, 0, .08)
        wall.words(words, u, 3.9, 3.4, ink, .43, weight=1.7, slot=GLOW)
    for name, words, color, ink in (("yumbo", "YUMBO", "blue_wood_dk", "yellow"), ("izi", "ÍZI", "cart_green_dk", "plate")):
        middle, half = x1 - sum(DOORS[name]) / 2, kit_wide(words, 2.1, 1.7) / 2 + .8
        front.slab(middle - half, middle + half, 3.5, 6.5, color, .42, 0, .06)
        front.words(words, middle, 4.85 if name == "izi" else 5.0, 2.1, ink, .43, weight=1.7, slot=GLOW)
    # The railing of the terrace, open where the bridge arrives.
    rail(part, [(x1 - .1, v1, DECK), (x1 - .1, y1 - .1, DECK), (BRIDGE[1], y1 - .1, DECK)], 1.1, "blue_wood", 1.6, 3)
    rail(part, [(BRIDGE[0], y1 - .1, DECK), (x0 + .1, y1 - .1, DECK), (x0 + .1, FAR_RAIL, DECK)], 1.1, "blue_wood", 1.6, 3)
    rail(part, [(x0 + .1, FAR_RAIL, DECK), (x0 + .1, y0 + .1, DECK)], 1.1, "blue_wood", 4, 2)
    return part


def stores_roof():
    """Large faces for the light, and the machines."""
    part = Part()
    (x0, y1, x1, y0), (u0, v1), roof = STORES, UPSTAIRS, STORE_TALL - .3
    part.face([(u0, y0, roof), (x1, y0, roof), (x1, v1, roof), (u0, v1, roof)], "zocalo_grey")
    for x in range(36, 120, 20):
        for y in (-140, -170, -200):
            part.box((3.2, 2.2, 1.7), (x + y % 7, y, STORE_TALL + .55), "steel", .05)
    return part


BRIDGE = (59.0, 63.0)            # from x to x, over Calle 20


def store_entrance(wide, seed=3):
    """What shuts the way into a store: glass doors behind shutters, one of them crushed
    in with planks across. Origin on the floor under the middle of the hole."""
    part = Part()
    wall = Wall(part, (-wide / 2, 0), (wide / 2, 0))
    count = round(wide / 2.1)
    for k in range(count):
        a, b = wide * k / count + .06, wide * (k + 1) / count - .06
        wall.shutter(a, b, 0, 3.08, -.10)
    wall.planks(wide / count + .1, 2 * wide / count - .1, .4, 2.3, seed, .02, .42)
    return part


# -- the police post --------------------------------------------------------------------
def cai(wide=6.4, deep=5.6, tall=3.1):
    """The police post of the park: a white hut with a green band under a wide flat roof.
    The walls are thick and the doorway goes through them; it is boarded until there is a
    room behind it, which is in ayuelos_locales.py. Origin in the middle, front to -Y."""
    part = Part()
    x, y, thick = wide / 2, deep / 2, .18
    part.box((wide + 1.2, deep + 1.6, KERB + .1), (0, -.2, (KERB + .1) / 2 - .05), "slab_c", .02)
    walls = [Wall(part, (-x, -y), (x, -y)), Wall(part, (x, -y), (x, y)), Wall(part, (x, y), (-x, y)), Wall(part, (-x, y), (-x, -y))]
    for i, wall in enumerate(walls):
        long = wall.long
        holes = [(.9, 1.95, KERB, 2.25), (2.9, 5.5, 1.05, 2.15)] if i == 0 else [(1.6, 4.0, 1.05, 2.15)] if i in (1, 3) else []
        at = 0.0
        for u0, u1, v0, v1 in holes:
            wall.slab(at, u0, 0, tall, "wall_white", 0, -thick)
            wall.slab(u0, u1, v1, tall, "wall_white", 0, -thick)
            if v0 > KERB:
                wall.slab(u0, u1, 0, v0, "wall_white", 0, -thick)
                wall.panel(u0, u1, v0, v1, "seat_dk", -.10)
                wall.panel(u0 + .05, u1 - .05, v0 + .05, v1 - .05, "glass", -.08)
                for k in range(round((u1 - u0) / .18) + 1):
                    u = u0 + (u1 - u0) * k / round((u1 - u0) / .18)
                    bar(part, wall.at(u, v0, .03), wall.at(u, v1, .03), .010, "iron")
                for v in (v0 + .04, (v0 + v1) / 2, v1 - .04):
                    bar(part, wall.at(u0, v, .035), wall.at(u1, v, .035), .012, "iron")
            at = u1
        wall.slab(at, long, 0, tall, "wall_white", 0, -thick)
        # Green up to the sill, and a narrow light band over it.
        at = 0.0
        for u0, u1, v0, _ in [*holes, (long, long, KERB, 0)]:
            if u0 > at:
                wall.panel(at, u0, KERB, .98, "zocalo_green", .012)
                wall.panel(at, u0, .98, 1.10, "arepa", .012)
            if v0 > KERB:
                wall.panel(u0, u1, KERB, .98, "zocalo_green", .012)
            at = u1
    front = walls[0]
    part.box((wide + 1.1, deep + 1.5, .22), (0, -.2, tall + .11), "zocalo_green", .04)
    part.box((wide + .9, deep + 1.3, .05), (0, -.2, tall + .245), "zocalo_grey")
    front.slab(1.7, 4.7, tall + .20, tall + 1.15, "wall_white", .55, .40, .03)
    front.words("CAI", 3.2, tall + .68, .72, "green_wood_dk", .56, weight=1.6, slot=GLOW)
    front.words("HAYUELOS", 4.2, 2.52, .26, "green_wood_dk", .02, weight=1.3)
    for s in (0, 1):                                    # posts under the edge of the roof
        bar(part, (-x + .1 + s * (wide - .2), -y - .8, KERB), (-x + .1 + s * (wide - .2), -y - .8, tall), .045, "zocalo_green")
    bar(part, (x - .6, y - .6, tall + .2), (x - .6, y - .6, tall + 4.2), .03, "steel_dk")
    for z in (2.4, 3.2, 3.9):
        bar(part, (x - 1.0, y - .6, tall + z), (x - .2, y - .6, tall + z), .015, "steel")
    return part


def cai_boards():
    part = Part()
    Wall(part, (-3.2, -2.8), (3.2, -2.8)).planks(.86, 1.99, .3, 2.2, 5, .04, .33)
    return part


# -- the gated flats --------------------------------------------------------------------
STOREY = 2.6


def flats(wide=13.0, deep=11.0, storeys=6, seed=1, brick="tile_b", dark="tile_d", way=False):
    """A block of brick flats. The door is in the middle of the front, at -Y; with `way` there
    is a hall behind it, which is in ayuelos_locales.py."""
    part, rng = Part(), random.Random(seed)
    x, y, tall = wide / 2, deep / 2, storeys * STOREY + .5
    corners = [(-x, -y), (x, -y), (x, y), (-x, y)]
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        long = wall.long
        for a, b in ((0, long / 2 - .95), (long / 2 + .95, long)) if way and i == 0 else ((0, long),):
            wall.panel(a, b, 0, 2.9, brick)
            wall.slab(a - .05, b + (.05 if b == long else 0), 0, .5, "zocalo_grey", .06)
        wall.panel(0, long, 2.9, tall, brick)
        for s in range(1, storeys + 1):
            wall.slab(-.02, long + .02, .5 + s * STOREY - .16, .5 + s * STOREY, "wall_white_dk", .07)
        wall.slab(-.05, long + .05, tall, tall + .7, dark, .05, -.22)
        count = 4 if i % 2 == 0 else 3
        for s in range(storeys):
            for k in range(count):
                u, v = long * (k + .5) / count, .5 + s * STOREY + .85
                door = i == 0 and s == 0 and k in (1, 2)
                if door:
                    continue
                w = .62 if (k + i) % 3 else .85
                balcony = i == 0 and k in (0, count - 1) and s > 0
                low = v - .80 if balcony else v
                wall.slab(u - w - .08, u + w + .08, low - .08, v + 1.28, "wall_white", .05)
                lit = rng.random()
                wall.panel(u - w, u + w, low, v + 1.2, "curtain" if lit < .16 else "glass" if lit < .55 else "seat_dk", .055)
                wall.slab(u - .025, u + .025, low, v + 1.2, "wall_white", .075, .05)
                if s == 0 and i % 2 == 0:
                    for j in range(7):
                        bar(part, wall.at(u - w + 2 * w * j / 6, v, .10), wall.at(u - w + 2 * w * j / 6, v + 1.2, .10), .010, "iron")
                if balcony:
                    wall.slab(u - 1.15, u + 1.15, low - .26, low - .10, "wall_white_dk", .95)
                    for a, b, o0, o1 in ((u - 1.1, u + 1.1, .92, .92), (u - 1.1, u - 1.1, .05, .92), (u + 1.1, u + 1.1, .05, .92)):
                        for h in (.45, .9):
                            bar(part, wall.at(a, low - .1 + h, o0), wall.at(b, low - .1 + h, o1), .02, "iron")
                    for j in range(8):
                        t = j / 7
                        bar(part, wall.at(u - 1.1 + 2.2 * t, low - .1, .92), wall.at(u - 1.1 + 2.2 * t, low + .8, .92), .012, "iron")
        if i == 0:
            mid = long / 2
            wall.slab(mid - 1.5, mid - .95, 0, 2.9, "wall_white", .9, 0, .03)
            wall.slab(mid + .95, mid + 1.5, 0, 2.9, "wall_white", .9, 0, .03)
            wall.slab(mid - 1.7, mid + 1.7, 2.9, 3.2, "wall_white", 1.2, 0, .04)
            if not way:
                wall.panel(mid - .95, mid + .95, KERB, 2.9, "inside", .02)
            wall.words(f"TORRE {seed}", mid, 3.05, .20, "zocalo_red", 1.21)
    part.face([(-x, -y, tall + .1), (x, -y, tall + .1), (x, y, tall + .1), (-x, y, tall + .1)], "zocalo_grey")
    part.lathe([(1.1, 0), (1.15, .1), (1.15, 1.6), (.9, 1.9), (.2, 2.0)], 10, (x * .3, y * .3, tall + .1), "ink")
    part.box((2.6, 2.2, 2.0), (-x * .4, y * .2, tall + 1.0), dark, .04)
    return part


def flats_boards(seed=1):
    """What shuts the door of a block that nobody can go into: planks and a bed frame."""
    part = Part()
    wall = Wall(part, (-1.0, 0), (1.0, 0))
    wall.planks(.05, 1.95, .3, 2.7, 20 + seed, .10, .36)
    return part


def fence(long, gate=None):
    """Bars on a low brick wall, along +X from the origin, 2.3 m high. `gate` leaves an
    opening from one x to another."""
    part = Part()
    spans = [(0, long)] if not gate else [(0, gate[0]), (gate[1], long)]
    for a, b in spans:
        if b - a < .2:
            continue
        part.box((b - a, .24, .55), ((a + b) / 2, 0, .275), "tile_b", .015)
        part.box((b - a + .04, .32, .07), ((a + b) / 2, 0, .585), "wall_white_dk", .01)
        for z in (.85, 2.15):
            bar(part, (a, 0, z), (b, 0, z), .022, "iron")
        count = round((b - a) / .17)
        for k in range(count):
            u = a + (b - a) * (k + .5) / count
            part.loft([[(u - .012, -.012, .6), (u + .012, -.012, .6), (u + .012, .012, .6), (u - .012, .012, .6)], [(u, 0, 2.38)] * 4], "iron")
        posts = max(1, round((b - a) / 3.2))
        for k in range(posts + 1):
            part.box((.30, .30, 2.35), (a + (b - a) * k / posts, 0, 1.175), "tile_b", .015)
            part.box((.38, .38, .08), (a + (b - a) * k / posts, 0, 2.39), "wall_white_dk", .015)
    return part


def porteria(wide=4.2, deep=3.4, tall=2.9):
    """The doorman's lodge at the gate of the flats, with the entry phone by its window.
    Origin in the middle, front to -Y."""
    part = Part()
    x, y = wide / 2, deep / 2
    corners = [(-x, -y), (x, -y), (x, y), (-x, y)]
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        wall.panel(0, wall.long, 0, tall, "tile_b")
        wall.slab(0, wall.long, 0, .4, "zocalo_grey", .05)
        if i in (0, 3):
            u = wall.long / 2
            wall.slab(u - 1.05, u + 1.05, 1.0, 2.2, "wall_white", .06)
            wall.panel(u - .95, u + .95, 1.08, 2.12, "seat_dk", .065)
            wall.panel(u - .95, u + .1, 1.08, 2.12, "glass", .068)
        if i == 0:
            wall.slab(wall.long - .55, wall.long - .22, 1.15, 1.65, "steel", .09, 0, .015)          # the entry phone
            for r in range(4):
                for c in range(3):
                    wall.slab(wall.long - .50 + c * .085, wall.long - .44 + c * .085, 1.20 + r * .075, 1.25 + r * .075, "iron", .10, .08)
            wall.slab(.2, wall.long - .2, 2.34, 2.74, "wall_white", .10, 0, .02)
            wall.words("PORTERIA", wall.long / 2, 2.54, .22, "zocalo_red", .105)
    part.box((wide + .7, deep + .7, .18), (0, 0, tall + .09), "wall_white_dk", .03)
    return part


# -- what stands in the streets ----------------------------------------------------------
def tiles(part, x0, y0, x1, y1, z, step, colors, seed=0, weights=None):
    """A flat floor in squares."""
    rng = random.Random(seed)
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            part.face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], colors((i + .5) / nx, (j + .5) / ny, i, j) if callable(colors) else rng.choices(colors, weights)[0])


def kerb(part, x0, y0, x1, y1, z=KERB, wide=.22):
    """Stones along the edge of a pavement; the street is to the right of the way."""
    wall = Wall(part, (x0, y0), (x1, y1))
    count = max(1, round(wall.long / 1.6))
    for k in range(count):
        wall.slab(wall.long * k / count + .01, wall.long * (k + 1) / count - .01, -.05, z + .012, "kerb" if k % 2 else "kerb_dk", .0, -wide, .02)


def pavement(part, x0, y0, x1, y1, sides="", seed=0, colors=("slab_a", "slab_a", "slab_b", "slab_c"), step=1.0):
    """A raised floor with kerbs on the sides named: n, s, e, w."""
    tiles(part, x0, y0, x1, y1, KERB, step, colors, seed)
    for side, ends in (("s", (x0, y0, x1, y0)), ("e", (x1, y0, x1, y1)), ("n", (x1, y1, x0, y1)), ("w", (x0, y1, x0, y0))):
        if side in sides:
            kerb(part, *ends)


GRASS = .10


def grass(part, x0, y0, x1, y1, seed=0, z=GRASS):
    rng = random.Random(seed)
    nx, ny = max(1, round((x1 - x0) / 1.6)), max(1, round((y1 - y0) / 1.6))
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            color = rng.choices(("hill_a", "hill_b", "leaf_dk"), (8, 3, 1))[0]
            part.face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], color)


def tufts(part, x0, y0, x1, y1, count, seed, z=GRASS):
    rng = random.Random(seed)
    for _ in range(count):
        calle.tuft(part, (rng.uniform(x0, x1), rng.uniform(y0, y1), z), rng.uniform(.14, .30), rng, 4)


def tree(seed=1, tall=6.0):
    """An urapán: a bent trunk and three or four faceted clumps of leaves."""
    part, rng = Part(), random.Random(seed)
    lean = V((rng.uniform(-.4, .4), rng.uniform(-.4, .4), 0))
    rings = []
    for k, (r, h) in enumerate(((.24, 0), (.17, .5), (.13, tall * .45), (.09, tall * .72))):
        c = lean * (h / tall)
        rings.append([(c.x + r * math.cos(math.tau * i / 6), c.y + r * math.sin(math.tau * i / 6), h) for i in range(6)])
    part.loft(rings, "trunk", caps=(False, True))
    for k in range(4):
        a = math.tau * k / 3 + rng.uniform(-.4, .4)
        far = 0 if k == 3 else tall * .19
        c = lean + V((far * math.cos(a), far * math.sin(a), tall * (.92 if k == 3 else rng.uniform(.60, .74))))
        r = tall * rng.uniform(.20, .26)
        rings = []
        for t, h in ((.35, -.82), (.95, -.25), (.90, .35), (.40, .86)):
            rings.append([(c.x + r * t * rng.uniform(.88, 1.1) * math.cos(math.tau * i / 7 + k), c.y + r * t * rng.uniform(.88, 1.1) * math.sin(math.tau * i / 7 + k), c.z + r * h * rng.uniform(.9, 1.06)) for i in range(7)])
        part.loft(rings, ("hill_b", "hill_d", "hill_a", "hill_c")[k])
    return part


def bench():
    part = Part()
    for x in (-.65, .65):
        part.box((.12, .45, .42), (x, 0, .21), "stone", .02)
        bar(part, (x, .18, .42), (x, .30, .85), .03, "iron")
    for y in (-.15, .0, .15):
        part.box((1.7, .12, .05), (0, y, .445), "plank", .01)
    for z in (.62, .80):
        part.box((1.7, .04, .12), (0, .26 + (z - .62) * .25, z), "plank_dk", .01)
    return part


def street_light(arms=1, tall=8.5):
    """One of the tall lamps of the avenue. It has been dead since the power went."""
    part = Part()
    part.lathe([(.14, 0), (.14, .5), (.09, .6), (.055, tall)], 8, color="steel_dk")
    part.box((.42, .42, .12), (0, 0, .06), "stone")
    for s in (-1, 1)[:arms]:
        part.sweep(SQUARE(.045), [(0, 0, tall - .3), (s * .7, 0, tall + .25), (s * 1.9, 0, tall + .35)], "steel_dk", up=(0, 1, 0))
        part.box((.80, .28, .14), (s * 2.1, 0, tall + .35), "steel", .03)
        part.box((.62, .20, .03), (s * 2.1, 0, tall + .27), "lens")
    return part


def square_lamp(tall=3.6):
    """The lamp of squares and parks: a short pole with a square lantern."""
    part = Part()
    part.lathe([(.12, 0), (.12, .4), (.055, .5), (.05, tall)], 8, color="iron_green")
    part.lathe([(.05, tall), (.20, tall + .10), (.20, tall + .14)], 8, color="iron_green")
    part.lathe([(.17, tall + .14), (.21, tall + .50)], 8, color="lamp", slot=GLOW)
    part.lathe([(.26, tall + .50), (.24, tall + .58), (0, tall + .66)], 8, color="iron_green")
    return part


def traffic_light():
    part = Part()
    part.lathe([(.09, 0), (.07, 5.4)], 8, color="iron_lt")
    part.sweep(SQUARE(.05), [(0, 0, 5.2), (0, -.4, 5.5), (0, -4.2, 5.5)], "iron_lt", up=(1, 0, 0))
    for y, z in ((-4.0, 5.1), (-.0, 2.7)):
        part.box((.26, .30, .92), (-.16 if y > -1 else 0, y, z), "ink", .03)
        for k, color in enumerate(("red_light", "amber", "green_wood_lt")):
            part.lathe([(.09, 0), (.09, .03)], 8, ((-.29 if y > -1 else -.13), y, z + .28 - .28 * k), color, "X")
    return part


def sign(part, words, wide, tall, at, turn=0, color="green_wood", ink="plate", size=.4):
    """A road sign: a board with lines of words on its front, towards -Y before turning."""
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    board = Part()
    board.box((wide, .08, tall), (0, 0, 0), ink, .02)
    board.box((wide - .12, .10, tall - .12), (0, 0, 0), color, .01)
    for k, line in enumerate(words):
        kit.text(board, line, size, kit.frame((0, -.055, tall * (.5 - (k + .5) / len(words))), (1, 0, 0), (0, 0, 1)), ink, weight=1.2)
    part.add(board, m)


def gantry(wide=30.0):
    """The big signs over the avenue, for those who come from the 26 and for those who go."""
    part = Part()
    for x in (-wide / 2, wide / 2):
        part.box((.36, .36, 6.6), (x, 0, 3.3), "steel_dk", .03)
        part.box((.8, .8, .5), (x, 0, .25), "stone", .03)
    for z in (5.9, 6.6):
        bar(part, (-wide / 2, 0, z), (wide / 2, 0, z), .08, "steel_dk")
    for k in range(12):
        a, b = -wide / 2 + wide * k / 12, -wide / 2 + wide * (k + 1) / 12
        bar(part, (a, 0, 5.9 if k % 2 else 6.6), (b, 0, 6.6 if k % 2 else 5.9), .04, "steel_dk")
    sign(part, ("AV CIUDAD DE CALI", "HAYUELOS"), 8.6, 2.0, (6.0, .22, 6.3), 180, size=.54)
    sign(part, ("CALLE 26", "AEROPUERTO"), 6.0, 2.0, (6.5, -.22, 6.3), 0, size=.62)
    sign(part, ("MODELIA",), 4.4, 1.2, (-6.0, .22, 6.3), 180, size=.62)
    return part


def planter(seed=1, wide=2.2):
    """A round concrete bed with a small tree or flowers gone dry."""
    part, rng = Part(), random.Random(seed)
    part.lathe([(wide / 2, 0), (wide / 2, .48), (wide / 2 - .16, .48), (wide / 2 - .16, .36)], 12, color="stone_lt", caps=(False, False))
    part.lathe([(wide / 2 - .16, .37), (0, .40)], 12, color="wood_dk", caps=(False, False))
    for _ in range(7):
        a, d = rng.uniform(0, math.tau), rng.uniform(.1, wide / 2 - .35)
        calle.tuft(part, (d * math.cos(a), d * math.sin(a), .38), rng.uniform(.22, .38), rng, 5)
    return part


def trolley(color="steel"):
    """A shopping trolley."""
    part = Part()
    low, high = [(-.20, -.38), (.20, -.38), (.17, .30), (-.17, .30)], [(-.28, -.46), (.28, -.46), (.22, .40), (-.22, .40)]
    for (z, ring) in ((.52, low), (.75, [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(low, high)]), (.98, high)):
        for a, b in zip(ring, ring[1:] + ring[:1]):
            bar(part, (*a, z), (*b, z), .012, color)
    for a, b in zip(low, high):
        bar(part, (*a, .52), (*b, .98), .012, color)
    for k in range(1, 5):
        t = k / 5
        for (a, b), (c, d) in (((low[0], low[1]), (high[0], high[1])), ((low[1], low[2]), (high[1], high[2])), ((low[2], low[3]), (high[2], high[3])), ((low[3], low[0]), (high[3], high[0]))):
            p, q = V((*a, .52)).lerp(V((*b, .52)), t), V((*c, .98)).lerp(V((*d, .98)), t)
            bar(part, p, q, .007, color)
    part.face([(*p, .525) for p in low], color)
    part.face([(*p, .515) for p in low[::-1]], color)
    bar(part, (-.28, -.56, 1.04), (.28, -.56, 1.04), .022, "red_light")
    for s in (-1, 1):
        bar(part, (s * .27, -.46, .98), (s * .27, -.56, 1.04), .012, color)
        bar(part, (s * .18, -.36, .52), (s * .20, -.40, .12), .014, color)
        bar(part, (s * .20, -.40, .14), (s * .16, .40, .14), .014, color)
        for y in (-.40, .38):
            part.lathe([(.06, -.02), (.06, .02)], 8, (s * .19, y, .06), "rubber", "X")
    return part


def jersey(seed=0):
    """A concrete barrier, two metres long along X."""
    part = Part()
    outline = [(-.30, 0), (.30, 0), (.28, .12), (.12, .38), (.09, .85), (-.09, .85), (-.12, .38), (-.28, .12)]
    part.prism(outline, 2.0, kit.frame((-1.0, 0, 0), (0, 1, 0), (0, 0, 1)), "stone_lt", .012)
    for k in range(3):
        if (k + seed) % 2 == 0:
            for s in (-1, 1):
                x0 = -.8 + k * .6
                part.face([(x0, s * .125, .42), (x0 + .4, s * .125, .42), (x0 + .4, s * .102, .72), (x0, s * .102, .72)][::1 if s < 0 else -1], "yellow")
    return part


def sheets(long, seed=0, tall=2.5):
    """The fence of the railway works: metal sheets, white with a blue band, on posts.
    Along +X from the origin."""
    part, rng = Part(), random.Random(seed)
    count = round(long / 1.05)
    w = long / count
    for k in range(count):
        a, h, lean = k * w, tall + rng.uniform(-.05, .05), rng.uniform(-.02, .02)
        for s in (-1, 1):
            y = s * .02 + lean
            for v0, v1, color in ((.04, .75, "blue_wood"), (.75, h, "wall_white" if (k + seed) % 9 else "bus_grey")):
                quad = [(a + .015, y, v0), (a + w - .015, y, v0), (a + w - .015, y, v1), (a + .015, y, v1)]
                part.face(quad if s < 0 else quad[::-1], color)
    for k in range(count // 3 + 1):
        x = min(long - .04, max(.04, 3 * k * w))
        bar(part, (x, .10, 0), (x, .10, tall + .15), .04, "iron_lt")
    return part


def works():
    """What shows over that fence: columns of the station with their iron, a digger's
    arm and a heap of earth. Sixty metres along +X, centred."""
    part, rng = Part(), random.Random(4)
    for k in range(6):
        x = -26 + 9 * k
        tall = (5.6, 5.6, 4.4, 5.6, 3.6, 2.8)[k]
        part.box((1.0, 1.0, tall), (x, 0, tall / 2), "stone_lt", .04)
        if tall > 5:
            part.box((2.0, 4.6, .7), (x, 0, tall + .35), "stone_lt", .06)
        for a, b in ((-.35, -.35), (.35, -.35), (.35, .35), (-.35, .35), (0, .38), (0, -.38)):
            bar(part, (x + a, b, tall), (x + a * 1.2, b * 1.2, tall + (1.7 if tall > 5 else 1.2) + rng.uniform(-.3, .3)), .022, "wood")
    part.lathe([(3.4, 0), (2.4, 1.2), (.9, 2.3), (.2, 2.6)], 9, (21, -.2, 0), "adobe_dk", caps=(False, True))
    x = 12.0                                             # the digger
    for s in (-1, 1):
        part.box((3.2, .55, .7), (x, s * 1.0, .35), "ink", .14)
    part.box((2.6, 2.1, 1.1), (x - .2, 0, 1.45), "yellow", .10)
    part.box((1.3, 1.0, 1.3), (x + .3, .5, 2.6), "yellow_dk", .06)
    part.box((1.32, .9, .8), (x + .32, .5, 2.75), "seat_dk")
    part.sweep(SQUARE(.20), [(x + .9, -.45, 1.7), (x + 2.6, -.45, 4.8), (x + 5.0, -.45, 4.2), (x + 5.6, -.45, 2.4)], "yellow", up=(0, 1, 0))
    part.box((.9, 1.0, .9), (x + 5.5, -.45, 1.9), "iron", .10)
    return part


def court(long=26.0, wide=14.0):
    """The court of the park, with its lines. Long side along X."""
    part = Part()
    x, y = long / 2, wide / 2
    tiles(part, -x, -y, x, y, KERB, 2.0, ("tile_c", "wall_terra"), 2, (5, 1))
    z = KERB + .012
    def line(x0, y0, x1, y1):
        part.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "plate")
    for s in (-1, 1):
        line(-x + .4, s * (y - .5) - .04, x - .4, s * (y - .5) + .04)
        line(s * (x - .5) - .04, -y + .5, s * (x - .5) + .04, y - .5)
        line(s * (x - 6) - .04, -2.4, s * (x - 6) + .04, 2.4)
        line(min(s * (x - 6), s * (x - .5)), -2.44, max(s * (x - 6), s * (x - .5)), -2.36)
        line(min(s * (x - 6), s * (x - .5)), 2.36, max(s * (x - 6), s * (x - .5)), 2.44)
    line(-.04, -y + .5, .04, y - .5)
    for i in range(16):
        a, b = math.tau * i / 16, math.tau * (i + 1) / 16
        part.face([(1.76 * math.cos(a), 1.76 * math.sin(a), z), (1.84 * math.cos(a), 1.84 * math.sin(a), z), (1.84 * math.cos(b), 1.84 * math.sin(b), z), (1.76 * math.cos(b), 1.76 * math.sin(b), z)], "plate")
    return part


def goal():
    """A goal with a basket over it, as every park has. It opens towards +X."""
    part = Part()
    for s in (-1, 1):
        bar(part, (0, s * 1.5, 0), (0, s * 1.5, 2.1), .04, "plate")
        bar(part, (0, s * 1.5, 2.1), (-.9, s * 1.5, 1.9), .03, "plate")
        bar(part, (-.9, s * 1.5, 1.9), (-1.1, s * 1.5, 0), .03, "plate")
        bar(part, (-1.0, s * .5, 0), (-1.0, s * .5, 2.9), .05, "wall_blue")
        bar(part, (-1.0, s * .5, 2.9), (.15, s * .4, 3.2), .04, "wall_blue")
    bar(part, (0, -1.54, 2.1), (0, 1.54, 2.1), .04, "plate")
    part.box((.05, 1.8, 1.1), (.18, 0, 3.4), "plate", .01)
    part.box((.055, .6, .45), (.185, 0, 3.25), "red_light")
    part.box((.06, .5, .35), (.187, 0, 3.25), "plate")
    ring = [(.50 + .23 * math.cos(math.tau * i / 10), .23 * math.sin(math.tau * i / 10), 3.05) for i in range(10)]
    part.sweep(SQUARE(.012), ring, "orange", closed=True)
    return part


def slide():
    part = Part()
    for s in (-1, 1):
        bar(part, (-1.0, s * .42, 0), (-1.0, s * .42, 2.5), .035, "red_light")
        bar(part, (-.2, s * .42, 0), (-.2, s * .42, 2.5), .035, "red_light")
        part.loft([[(-.2, s * .30, 1.55), (-.2, s * .34, 1.55), (-.2, s * .34, 1.75), (-.2, s * .30, 1.75)], [(1.9, s * .30, .30), (1.9, s * .34, .30), (1.9, s * .34, .50), (1.9, s * .30, .50)]], "wall_blue")
    part.box((.86, .84, .06), (-.6, 0, 1.53), "yellow")
    part.loft([[(-.2, -.30, 1.50), (-.2, .30, 1.50), (-.2, .30, 1.56), (-.2, -.30, 1.56)], [(1.6, -.30, .32), (1.6, .30, .32), (1.6, .30, .38), (1.6, -.30, .38)], [(2.1, -.30, .26), (2.1, .30, .26), (2.1, .30, .32), (2.1, -.30, .32)]], "yellow")
    for k in range(5):
        bar(part, (-1.35 + .07 * k, -.35, .3 + .3 * k), (-1.35 + .07 * k, .35, .3 + .3 * k), .02, "red_light")
    for s in (-1, 1):
        bar(part, (-1.45, s * .38, 0), (-1.0, s * .38, 1.9), .025, "red_light")
    part.loft([[(-1.15, -.55, 2.45), (-.05, -.55, 2.45), (-.05, .55, 2.45), (-1.15, .55, 2.45)], [(-.62, -.02, 3.0), (-.58, -.02, 3.0), (-.58, .02, 3.0), (-.62, .02, 3.0)]], "cart_green")
    return part


def swings():
    part = Part()
    for x in (-1.6, 1.6):
        for s in (-1, 1):
            bar(part, (x, s * .75, 0), (x, 0, 2.3), .035, "yellow")
    bar(part, (-1.7, 0, 2.3), (1.7, 0, 2.3), .04, "yellow")
    for x, lean in ((-.75, 0), (.75, .5)):
        for s in (-1, 1):
            bar(part, (x + s * .2, 0, 2.28), (x + s * .2 * (1 if not lean else .4), lean, .55 + abs(lean) * .3), .010, "iron")
        part.box((.46, .18, .03), (x, lean, .54 + abs(lean) * .3), "wood", .005)
    return part


def climber():
    """A dome of bars."""
    part = Part()
    ring = lambda r, z, n=8: [V((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z)) for i in range(n)]
    rows = [ring(1.4, 0), ring(1.25, .7), ring(.8, 1.3)]
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        for i in range(8):
            bar(part, a[i], b[i], .022, ("wall_blue", "red_light")[k])
            bar(part, b[i], b[(i + 1) % 8], .022, ("yellow", "cart_green")[k])
    for i in range(4):
        bar(part, rows[2][i], rows[2][i + 4], .022, "red_light")
    return part


def block(wide, deep, storeys, color="tile_a", dark="tile_d", seed=1, ground=None, words=None, ink="plate", bare=(), open_=()):
    """A building that only closes the view, front to -Y: windows on it, and at street
    level shutters that are down. `bare` names walls without windows: 1 right, 2 back, 3 left;
    `open_` shutters of the front behind which there is a room."""
    part, rng = Part(), random.Random(seed)
    x, y, tall = wide / 2, deep / 2, storeys * 2.9 + .6
    corners = [(-x, -y), (x, -y), (x, y), (-x, y)]
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        long = wall.long
        start, bays = 0.0, max(1, round(long / 3.2))
        for k in open_ if i == 0 else ():
            u = long * (k + .5) / bays
            wall.panel(start, u - 1.2, 0, 2.6, color)
            start = u + 1.2
        wall.panel(start, long, 0, 2.6, color)
        wall.panel(0, long, 2.6, tall, color)
        wall.slab(-.04, long + .04, tall - .45, tall + .25, dark, .10)
        if i in (*bare, 2):
            continue
        count = max(1, round(long / 3.2))
        for s in range(storeys):
            for k in range(count):
                u, v = long * (k + .5) / count, s * 2.9 + 1.3
                if s == 0 and i == 0 and k in open_:
                    continue
                if s == 0 and i == 0:
                    wall.shutter(u - 1.2, u + 1.2, KERB, 2.6, .02, *(("steel", "steel_dk") if (k + seed) % 3 else ("zocalo_green", "green_wood_dk")))
                    if (k + seed) % 4 == 1:
                        wall.planks(u - 1.0, u + 1.0, .5, 2.0, seed + k, .10, .45)
                    continue
                w = .75 if (k + s + seed) % 3 else .55
                wall.panel(u - w - .08, u + w + .08, v - .08, v + 1.33, "wall_white_dk", .015)
                wall.panel(u - w, u + w, v, v + 1.25, rng.choice(("seat_dk", "seat_dk", "glass", "curtain")), .03)
        if i == 0 and words:
            half = min(long / 2 - .2, len(words) * .27 + .5)
            wall.slab(long / 2 - half, long / 2 + half, 2.95, 3.75, ground or "zocalo_red", .22, 0, .03)
            wall.words(words, long / 2, 3.35, .48, ink, .23)
    part.face([(-x, -y, tall), (x, -y, tall), (x, y, tall), (-x, y, tall)], "zocalo_grey")
    return part


def brick_wall(long, tall=2.6, color="tile_b", seed=0):
    """A plain wall along +X, the same from both sides."""
    part = Part()
    part.box((long, .22, tall), (long / 2, 0, tall / 2), color)
    part.box((long, .28, .5), (long / 2, 0, .25), "zocalo_grey")
    part.box((long + .04, .34, .10), (long / 2, 0, tall + .05), "wall_white_dk", .015)
    for k in range(1, round(long / 4)):
        part.box((.30, .30, tall), (4 * k, 0, tall / 2), color)
    return part


# Across the canal from its western edge: how far, and how high. Grass, concrete, the
# path by the water, the water, and up again.
CANAL = [(0, GRASS), (1.1, -.55), (2.0, -1.35), (3.2, -1.38), (3.28, -1.52), (4.72, -1.52), (4.8, -1.38), (6.0, -1.35), (6.9, -.55), (8.0, GRASS)]
CANAL_COLORS = ["hill_a", "stone", "slab_b", "stone_dk", "wall_blue_dk", "stone_dk", "slab_b", "stone", "hill_b"]


def canal(long):
    """The canal, along +Y from the origin at its western edge."""
    part, rng = Part(), random.Random(9)
    count = round(long / 1.6)
    for j in range(count):
        a, b = long * j / count, long * (j + 1) / count
        for i, ((x0, z0), (x1, z1)) in enumerate(zip(CANAL, CANAL[1:])):
            color = CANAL_COLORS[i]
            if color == "stone" and j % 4 == 0:
                color = "stone_dk"
            if i in (0, 8) and rng.random() < .25:
                color = "hill_b" if i == 0 else "hill_a"
            part.face([(x0, a, z0), (x1, a, z1), (x1, b, z1), (x0, b, z0)], color)
    for _ in range(round(long * .7)):
        side = rng.choice((0, 1))
        t = rng.uniform(.1, .95)
        x = 1.05 * t if side == 0 else 8 - 1.05 * t
        calle.tuft(part, (x, rng.uniform(.5, long - .5), GRASS - .62 * t), rng.uniform(.16, .34), rng, 4)
    return part


def culvert():
    """Where the canal goes under a street: a wall with a mouth and its bars. Looks
    towards -Y, the origin at the western edge."""
    part = Part()
    wall = Wall(part, (-.4, 0), (8.4, 0))
    top = KERB + .02
    for a, b, low in ((0, 2.6, -1.6), (6.2, 8.8, -1.6)):
        wall.slab(a, b, low, top, "stone_lt", .12, -.2)
    wall.slab(2.6, 6.2, -.25, top, "stone_lt", .12, -.2)
    wall.panel(2.6, 6.2, -1.6, -.25, "ink", -.15)
    for k in range(13):
        u = 2.7 + 3.4 * k / 12
        bar(part, wall.at(u, -1.6, .02), wall.at(u, -.2, .02), .02, "iron")
    rail(part, [wall.at(0, top, -.05), wall.at(8.8, top, -.05)], 1.1, "yellow", 1.5, 3)
    return part


PIECES = {
    "mall": mall, "mall_roof": mall_roof, "mall_entrance": mall_entrance, "totem": totem, "tent": tent, "suitcase": suitcase, "drum": drum, "bedsheet": lambda: bedsheet("AYUDA"), "far_tower": far_tower, "bridge": lambda: bridge(8), "flight": lambda: flight()[0], "stores": stores, "stores_roof": stores_roof, "store_entrance": lambda: store_entrance(8.4),
    "cai": cai, "cai_boards": cai_boards, "flats": flats, "flats_boards": flats_boards, "fence": lambda: fence(20, (8, 11)), "porteria": porteria,
    "tree": tree, "bench": bench, "street_light": lambda: street_light(2), "traffic_light": traffic_light, "gantry": gantry, "planter": planter, "trolley": trolley, "jersey": jersey, "sheets": lambda: sheets(12), "works": works,
    "court": court, "goal": goal, "slide": slide, "swings": swings, "climber": climber, "block": lambda: block(16, 9, 3, words="REPUESTOS"), "brick_wall": lambda: brick_wall(12), "canal": lambda: canal(16), "culvert": culvert,
}
# name: eye, target, lens
VIEWS = {
    "mall": ((-60, 40, 40), (50, -50, 3), 28), "square": ((-4, -40, 1.75), (30, -40, 6), 20), "stores": ((6, -100, 9), (60, -130, 4), 24), "terrace": ((56, -112, 6.7), (90, -126, 7), 20), "calle20": ((4, -114, 1.7), (60, -114, 4), 24), "parked": ((25, -122, 1.7), (90, -140, 1.6), 20),
    "cai": ((-6, -9, 1.75), (0, 0, 1.8), 34), "flats": ((-14, -22, 1.75), (0, 0, 7), 28), "fence": ((-5, -8, 1.75), (6, 0, 1.2), 30), "porteria": ((-4, -7, 1.7), (0, 0, 1.4), 34),
    "street": ((-2, -13, 3.0), (4, 0, 2.0), 24), "park": ((-3, -12, 3.0), (3, 0, 1.2), 26), "canal": ((-3, -7, 2.4), (4, 4, -.8), 26), "gantry": ((6, 20, 1.7), (2, 0, 5), 30), "works": ((-20, -16, 1.7), (8, 0, 3), 24),
}
HERE = (0, 0, 0)
BIG = [("mall", HERE, 0), ("mall_entrance", (30, -40, 0), -90), ("stores", HERE, 0), ("bridge", (61, -110, 0), 180), ("flight", (49.9, -117.2, 0), 0), ("store_entrance", (61, -124.5, DECK), 180), ("store_entrance", (99.3, -124.5, DECK), 180)]
WITH = {
    "mall": BIG, "square": BIG, "stores": BIG, "terrace": BIG, "calle20": BIG, "parked": BIG,
    "cai": [("cai", HERE, 0), ("cai_boards", HERE, 0)], "flats": [("flats", HERE, 0), ("flats_boards", (0, -5.5, 0), 0)], "fence": [("fence", HERE, 0)], "porteria": [("porteria", HERE, 0)],
    "street": [("block", (4, 6, 0), 0), ("street_light", (-4, 0, 0), 0), ("tree", (0, 1, 0), 0), ("bench", (0, -4, 0), 0), ("planter", (3, -3, 0), 0), ("trolley", (1, -8, 0), 30), ("trolley", (2, -8, 0), 200), ("jersey", (5, -6, 0), 10), ("traffic_light", (9, -1, 0), 90)],
    "park": [("court", (0, 12, 0), 0), ("goal", (-12, 12, 0), 0), ("goal", (12, 12, 0), 180), ("slide", (-2, 0, 0), 0), ("swings", (2, 0, 0), 20), ("climber", (6, 0, 0), 0), ("tree", (9, 3, 0), 0)],
    "canal": [("canal", HERE, 0), ("culvert", (0, 16, 0), 0)], "gantry": [("gantry", HERE, 0)], "works": [("works", (8, 0, 0), 0), ("sheets", (-20, -3.4, 0), 0), ("sheets", (-8, -3.4, 0), 0), ("sheets", (4, -3.4, 0), 0)],
}

if __name__ == "__main__":
    kit.reset()
    letters()
    wanted = kit.args()
    if wanted[0] == "look":
        kit.stage()
        for view in wanted[2:] or VIEWS:
            made = []
            for name, at, turn in WITH[view]:
                obj = PIECES[name]().finish(name)
                obj.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
                made.append(obj)
            print("STATS", view, kit.stats(made))
            kit.shoot(os.path.join(wanted[1], f"{view}.png"), *VIEWS[view], size=(800, 500), samples=16)
            for obj in made:
                kit.bpy.data.objects.remove(obj)
