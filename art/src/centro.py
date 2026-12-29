"""Pieces of El Centro: the trading blocks and their signs, the covered passage, the old
church, the pale tower, the sculpture of San Victorino, the Jiménez with its water, the
station of the Décima, and what street sellers left behind.

Buildings are drawn where they stand, in metres of the plan (x to the east, z to the
south, 0 near the middle of the zone); what is set down several times has an origin of
its own and its front to -Y. tools/build_centro.py puts everything together.
"""
import math
import os
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import ayuelos
import calle
import kit
from ayuelos import SQUARE, Z, Wall, bar, rail, tiles
from kit import GLASS, GLOW, Part

V = Vector
KERB = calle.KERB
FIRST = KERB + 3.6               # floor of the first storey: twenty steps of 18 cm
HIGH = 2.9                       # from one storey to the next
SHOP = 2.75                      # top of a shutter


REAL = {                         # stone, brick and paving as they are there
    "cream": "B5A78C", "cream_dk": "8F8169", "gold": "AD9262", "maroon": "5A2D2B", "via": "8B4C42", "via_dk": "7F443B",
    "brick_old": "8A4B35", "brick_old_dk": "733C2B", "olive": "6E7C66", "monte": "465C4E", "monte_lt": "52695A", "losa": "9A897C", "losa_dk": "857669", "amarillo": "A98C60",
}
FREE = ("skin", "skin_dk", "skin_lt", "flesh", "bruise", "hair", "hair_lt", "eye", "gum", "felt_band", "gas_dk", "knit_dk", "skirt", "skirt_dk")


def colours():
    """Puts them where the palette keeps colours of the infected, before it is painted."""
    if "cream" not in kit.PALETTE:
        new = dict(zip(FREE, REAL.items()))
        items = [new.get(name, (name, value)) for name, value in kit.PALETTE.items()]
        kit.PALETTE.clear()
        kit.PALETTE.update(items)
        kit.NAMES[:] = kit.PALETTE


def letters():
    """The colours and letters of Ayuelos, and a few more."""
    colours()
    ayuelos.letters()
    g = kit.GLYPHS
    accent = lambda c: (g[c][0], g[c][1] + [[(1.5, 7.3), (2.6, 8.4)]])
    for new, old in (("Á", "A"), ("Ó", "O"), ("Ú", "U")):
        g.setdefault(new, accent(old))
    g.setdefault("Ñ", (4, g["N"][1] + [[(.4, 7.3), (1.5, 7.9), (2.5, 7.3), (3.6, 7.9)]]))
    g.setdefault("9", (4, [[(4, 3.4), (.9, 3.4), (0, 4.3), (0, 5.1), (.9, 6), (3.1, 6), (4, 5.1), (4, .9), (3.1, 0), (.4, 0)]]))
    g.setdefault("+", (3, [[(0, 3), (3, 3)], [(1.5, 1.5), (1.5, 4.5)]]))


def span(words, height, weight=1.3, gap=1.7):
    """Metres that some letters take."""
    return (sum(kit.GLYPHS[c][0] + gap + weight for c in words) - gap) * height / (6 + weight)


class Front(Wall):
    """A wall between two spots of the plan, as whoever looks at it sees it."""

    def __init__(self, part, a, b, base=0.0):
        super().__init__(part, (a[0], -a[1]), (b[0], -b[1]), base)
        self.ends = a, b

    def to(self, q):
        """How far along it lies a spot of the plan, by its x or its z, whichever runs more."""
        (ax, az), (bx, bz) = self.ends
        return abs(q - ax) / abs(bx - ax) * self.long if abs(bx - ax) > abs(bz - az) else abs(q - az) / abs(bz - az) * self.long

    def pierced(self, u0, u1, v0, v1, holes, color, out=0.0, slot=0):
        """The wall around its openings, each (u0, u1, v0, v1)."""
        holes = [h for h in holes if h[0] < u1 - .01 and h[1] > u0 + .01 and h[2] < v1 - .01 and h[3] > v0 + .01]
        vs = sorted({v0, v1, *(min(max(v, v0), v1) for h in holes for v in h[2:])})
        for low, high in zip(vs, vs[1:]):
            if high - low < .002:
                continue
            here, at = sorted((max(h[0], u0), min(h[1], u1)) for h in holes if h[2] < high - .001 and h[3] > low + .001), u0
            for a, b in here:
                if a > at + .002:
                    self.panel(at, a, low, high, color, out, slot)
                at = max(at, b)
            if at < u1 - .002:
                self.panel(at, u1, low, high, color, out, slot)

    def reveal(self, hole, deep, color, sill=True):
        """The sides of an opening, as deep as the wall."""
        u0, u1, v0, v1 = hole
        for a, b, c, d in ((self.at(u0, v0), self.at(u0, v0, -deep), self.at(u0, v1, -deep), self.at(u0, v1)), (self.at(u1, v0, -deep), self.at(u1, v0), self.at(u1, v1), self.at(u1, v1, -deep)),
                           (self.at(u0, v1), self.at(u0, v1, -deep), self.at(u1, v1, -deep), self.at(u1, v1))):
            self.part.face([a, b, c, d], color)
        if sill:
            self.part.face([self.at(u0, v0, -deep), self.at(u0, v0), self.at(u1, v0), self.at(u1, v0, -deep)], color)

    def case(self, u0, u1, v0, v1, out0, out1, color, top=None):
        """A box that stands against something: front, sides and top only."""
        p, at = self.part, self.at
        p.face([at(u0, v0, out1), at(u1, v0, out1), at(u1, v1, out1), at(u0, v1, out1)], color)
        p.face([at(u0, v1, out1), at(u1, v1, out1), at(u1, v1, out0), at(u0, v1, out0)], top or color)
        p.face([at(u0, v0, out0), at(u0, v0, out1), at(u0, v1, out1), at(u0, v1, out0)], color)
        p.face([at(u1, v0, out1), at(u1, v0, out0), at(u1, v1, out0), at(u1, v1, out1)], color)

    def board(self, words, u0, u1, v0, v1, color, ink, out=.24, back=0.0, slot=0, weight=1.45):
        """A sign on the wall with letters as large as they fit."""
        self.slab(u0, u1, v0, v1, color, out, back, .02)
        tall = min((v1 - v0) * .66, (u1 - u0 - .24) / max(span(words, 1, weight), .1))
        self.words(words, (u0 + u1) / 2, (v0 + v1) / 2, tall, ink, out + .012, weight=weight, slot=slot)

    def flag(self, words, u, v, color, ink, long=1.5, tall=.72, off=.18):
        """A sign that sticks out over the street, read from both ways."""
        for s in (-1, 1):
            place = kit.frame(self.at(u + s * .072, v, off + long / 2), self.n * -s, (0, 0, 1))
            size = min(tall * .62, (long - .2) / max(span(words, 1, 1.45), .1))
            kit.text(self.part, words, size, place, ink, weight=1.45)
        turn = Matrix((self.u, -self.n, V((0, 0, 1)))).transposed()
        self.part.box((.13, long, tall), self.at(u, v, off + long / 2), color, .02, turn=turn)
        self.slab(u - .03, u + .03, v + tall / 2 - .02, v + tall / 2 + .05, "iron", off + long * .8)

    def pillar(self, words, u, v, color, ink, size=.62, off=.16):
        """A sign with one letter under the other, on both faces."""
        tall = len(words) * size * 1.22 + .2
        turn = Matrix((self.u, -self.n, V((0, 0, 1)))).transposed()
        self.part.box((.16, size * 1.25, tall), self.at(u, v - tall / 2, off + size * .63), color, .02, turn=turn)
        for s in (-1, 1):
            for k, c in enumerate(words):
                kit.text(self.part, c, size, kit.frame(self.at(u + s * .086, v - .1 - size * (.61 + 1.22 * k), off + size * .63), self.n * -s, (0, 0, 1)), ink, weight=1.5)

    def awning(self, u0, u1, v, out, colors, drop=.55):
        """Striped canvas over a shop, seen from above and below."""
        count = max(2, round((u1 - u0) / .5))
        for k in range(count):
            a, b, color = u0 + (u1 - u0) * k / count, u0 + (u1 - u0) * (k + 1) / count, colors[k % len(colors)]
            quad = [self.at(a, v - drop, out), self.at(b, v - drop, out), self.at(b, v, .03), self.at(a, v, .03)]
            hang = [self.at(a, v - drop - .22, out), self.at(b, v - drop - .22, out), self.at(b, v - drop, out), self.at(a, v - drop, out)]
            for q in (quad, hang):
                self.part.face(q, color)
                self.part.face([p - V((0, 0, .012)) if q is quad else p - self.n * .012 for p in q[::-1]], color)
        for u in (u0 + .04, u1 - .04):
            bar(self.part, self.at(u, v - drop - .02, out - .03), self.at(u, v - drop - .02, .02), .018, "iron_lt")


def raised(part, a, b):
    """The same between two points of a piece with axes of its own."""
    return Front(part, (a[0], -a[1]), (b[0], -b[1]))


# -- fronts of houses ---------------------------------------------------------------------
STYLES = {                       # what a front is made of
    "brick": dict(wall="tile_b", dark="tile_d", trim="wall_white_dk", kind="bays"),
    "brick_lt": dict(wall="tile_a", dark="tile_d", trim="canvas", kind="bays"),
    "concrete": dict(wall="stone_lt", dark="stone_dk", trim="stone", kind="ribbon"),
    "teal": dict(wall="aguamarina", dark="stone_dk", trim="wall_white", kind="ribbon"),
    "ochre": dict(wall="wall_ochre", dark="wall_ochre_dk", trim="wall_white", kind="republican"),
    "rose": dict(wall="rosado", dark="wall_terra_dk", trim="wall_white", kind="republican"),
    "white": dict(wall="wall_white", dark="wall_white_dk", trim="stone_lt", kind="republican"),
    "green": dict(wall="wall_green", dark="wall_green_dk", trim="wall_white", kind="republican"),
    "grid": dict(wall="canvas", dark="wall_white_dk", trim="wall_white", kind="grid", fill="wall_blue"),
    "grid_red": dict(wall="slab_c", dark="stone_dk", trim="canvas", kind="grid", fill="zocalo_red"),
    "stone": dict(wall="wall_white", dark="stone_lt", trim="canvas", kind="fins"),
}
PANES = ("seat_dk", "seat_dk", "glass", "seat_dk", "curtain", "inside")


def pane(wall, u0, u1, v0, v1, trim, rng, sill=True, cross=True):
    """A window: its frame, the dark behind it, a bar in the middle, a sill."""
    wall.panel(u0 - .09, u1 + .09, v0 - .09, v1 + .09, trim, .014)
    wall.panel(u0, u1, v0, v1, rng.choice(PANES), .022)
    if cross:
        m = (u0 + u1) / 2
        wall.panel(m - .03, m + .03, v0, v1, trim, .030)
        wall.panel(u0, u1, v1 - .42, v1 - .36, trim, .032)
    if sill:
        wall.case(u0 - .16, u1 + .16, v0 - .20, v0 - .09, 0, .13, trim)


def plain_storeys(wall, s, first, last, u0, u1, rng):
    """The upper part of a tall house: its windows as one or two faces each."""
    kind, long, trim = s["kind"], u1 - u0, s["trim"]
    top = FIRST + last * HIGH
    for k in range(first, last):
        v = FIRST + k * HIGH
        if kind == "bays":
            n = max(1, round(long / 2.5))
            for i in range(n):
                m = u0 + long * (i + .5) / n
                wall.panel(m - .71, m + .71, v + .81, v + 2.29, trim, .014)
                wall.panel(m - .62, m + .62, v + .90, v + 2.20, rng.choice(PANES), .022)
        elif kind == "ribbon":
            wall.panel(u0, u1, v + .80, v + 2.40, trim, .012)
            wall.panel(u0 + .25, u1 - .25, v + .95, v + 2.25, "seat_dk", .018)
            for i in range(max(1, round(long / 6))):
                a = u0 + .25 + 1.3 * rng.randrange(max(1, int((long - .5) / 1.3)))
                wall.panel(a, min(a + 1.26, u1 - .25), v + .95, v + 2.25, rng.choice(("glass", "curtain", "inside")), .024)
        elif kind == "grid":
            wall.panel(u0 + .16, u1 - .16, v + .22, v + 1.02, s["fill"] if k % 2 else s["dark"], .012)
            wall.panel(u0 + .16, u1 - .16, v + 1.02, v + 2.62, "seat_dk", .012)
            for i in range(max(1, round(long / 7))):
                n = max(1, round(long / 2.9))
                i = rng.randrange(n)
                wall.panel(u0 + long * i / n + .16, u0 + long * (i + 1) / n - .16, v + 1.02, v + 2.62, rng.choice(("glass", "curtain", "inside")), .018)
        else:
            wall.panel(u0 + .16, u1 - .16, v + .15, v + .55, s["dark"], .012)
            wall.panel(u0 + .16, u1 - .16, v + .55, v + 2.55, rng.choice(PANES), .012)
    if kind in ("grid", "fins"):
        n = max(1, round(long / (2.9 if kind == "grid" else 1.25)))
        for i in range(n + 1):
            u = min(max(u0 + long * i / n, u0 + .16), u1 - .16)
            wall.case(u - .16, u + .16, FIRST + first * HIGH, top, 0, .18, s["wall"])


def far_tower(part, x, z, area, storeys, seed, colors):
    """One of the towers of the real centre: a box of its size and height, with a band of
    windows on every storey on the sides that look at the zone."""
    rng = random.Random(seed)
    color, dark, window = colors
    wide = min(44, math.sqrt(area * rng.choice((1.0, 1.4, 1.8))))
    deep, high = area / wide, 3.3
    if rng.random() < .5:
        wide, deep = deep, wide
    a, b, c, d, top = x - wide / 2, x + wide / 2, z - deep / 2, z + deep / 2, 1.4 + storeys * high
    for p, q in (((a, d), (b, d)), ((b, d), (b, c)), ((b, c), (a, c)), ((a, c), (a, d))):
        w = Front(part, p, q)
        w.panel(0, w.long, -1.9, top, color)
        if w.n.x * (x - 60) - w.n.y * z > 0:                          # it looks away
            continue
        for k in range(1, storeys):
            w.panel(.5, w.long - .5, 1.4 + k * high + .9, 1.4 + k * high + 2.7, window if (k * 5 + seed) % 7 else "glass", .05)
        n = max(2, round(w.long / 4.2))
        for i in range(n + 1):
            u = .3 + (w.long - .6) * i / n
            w.panel(u - .3, u + .3, 1.4, top, dark if seed % 3 == 0 else color, .12)
        w.panel(0, w.long, top - 1.2, top, dark, .14)
    part.face([(a, -d, top), (b, -d, top), (b, -c, top), (a, -c, top)], "zocalo_grey")


def upstairs(wall, style, storeys, holes, rng, u0=0.0, u1=None):
    """Everything over the shops."""
    s, u1 = STYLES[style], wall.long if u1 is None else u1
    kind, trim, dark = s["kind"], s["trim"], s["dark"]
    top = FIRST + (storeys - 1) * HIGH + .5
    free = lambda a, b, c, d: not any(h[0] < b and h[1] > a and h[2] < d and h[3] > c for h in holes)
    long = u1 - u0
    if long < 1.2:
        storeys = 1
    if storeys > 5 and kind != "republican":
        plain_storeys(wall, s, 4, storeys - 1, u0, u1, rng)
    for k in range(storeys - 1 if storeys <= 5 or kind == "republican" else 4):
        v = FIRST + k * HIGH
        if kind == "bays":
            n = max(1, round(long / 2.5))
            for i in range(n):
                m, w = u0 + long * (i + .5) / n, .62
                if free(m - w - .1, m + w + .1, v + .7, v + 2.3):
                    pane(wall, m - w, m + w, v + .90, v + 2.20, trim, rng)
                    if rng.random() < .12:
                        wall.planks(m - w, m + w, v + 1.0, v + 2.1, rng.randrange(99), .07, .5)
        elif kind == "ribbon":
            if free(u0, u1, v + .7, v + 2.4):
                wall.panel(u0 + .25, u1 - .25, v + .95, v + 2.25, "seat_dk", .012)
                n = max(1, round((long - .5) / 1.3))
                for i in range(n):
                    a, b = u0 + .25 + (long - .5) * i / n, u0 + .25 + (long - .5) * (i + 1) / n
                    if rng.random() < .4:
                        wall.panel(a, b, v + .95, v + 2.25, rng.choice(("glass", "curtain", "inside", "glass")), .016)
                    wall.panel(b - .035, b + .035, v + .95, v + 2.25, trim, .024)
                wall.case(u0, u1, v + .80, v + .95, 0, .12, trim)
                wall.case(u0, u1, v + 2.25, v + 2.40, 0, .16, trim)
        elif kind == "grid":
            n = max(1, round(long / 2.9))
            for i in range(n):
                a, b = u0 + long * i / n + .16, u0 + long * (i + 1) / n - .16
                if free(a, b, v, v + 2.7):
                    wall.panel(a, b, v + .22, v + 1.02, s["fill"] if (i + k) % 3 else dark, .012)
                    wall.panel(a, b, v + 1.02, v + 2.62, rng.choice(PANES), .012)
                    wall.panel((a + b) / 2 - .03, (a + b) / 2 + .03, v + 1.02, v + 2.62, trim, .020)
                    wall.panel(a, b, v + .99, v + 1.06, trim, .020)
            for i in range(n + 1):
                u = min(max(u0 + long * i / n, u0 + .16), u1 - .16)
                if free(u - .16, u + .16, v, v + HIGH):
                    wall.case(u - .16, u + .16, v, v + HIGH, 0, .16, s["wall"])
            if free(u0, u1, v, v + .2):
                wall.case(u0, u1, v - .04, v + .20, 0, .20, s["wall"])
        elif kind == "fins":
            n = max(1, round(long / 1.25))
            for i in range(n):
                a, b = u0 + long * i / n + .16, u0 + long * (i + 1) / n - .16
                wall.panel(a, b, v + .55, v + 2.55, rng.choice(PANES), .012)
                wall.panel(a, b, v + .15, v + .55, dark, .012)
                wall.case(a - .32 if i else a - .16, a, v, v + HIGH, 0, .22, s["wall"])
        else:                                                    # republican: tall windows with balconies
            n = max(1, round(long / 2.7))
            for i in range(n):
                m, w = u0 + long * (i + .5) / n, .52
                if not free(m - w - .2, m + w + .2, v, v + 2.8):
                    continue
                wall.case(m - w - .20, m + w + .20, v + .10, v + 2.42, 0, .06, trim)
                wall.panel(m - w, m + w, v + .16, v + 2.26, rng.choice(PANES), .065)
                wall.panel(m - .03, m + .03, v + .16, v + 2.26, trim, .075)
                wall.panel(m - w, m + w, v + 1.60, v + 1.67, trim, .075)
                wall.case(m - w - .30, m + w + .30, v + 2.42, v + 2.56, 0, .22, trim)
                if k == 0 or (i + k) % 2:
                    wall.slab(m - w - .32, m + w + .32, v - .06, v + .06, trim, .46)
                    for a, b in ((.44, .06), (.44, 1.0)):
                        bar(wall.part, wall.at(m - w - .28, v + b, a), wall.at(m + w + .28, v + b, a), .022, "iron")
                    for q in range(6):
                        u = m - w - .28 + (2 * w + .56) * q / 5
                        bar(wall.part, wall.at(u, v + .06, .44), wall.at(u, v + 1.0, .44), .013, "iron")
                else:
                    wall.case(m - w - .26, m + w + .26, v + .02, v + .16, 0, .16, trim)
            for i in range(n + 1):
                u = min(max(u0 + long * i / n, u0 + .17), u1 - .17)
                if free(u - .17, u + .17, v, v + HIGH):
                    wall.case(u - .17, u + .17, v, v + HIGH, 0, .08, trim)
    # What ends it towards the sky.
    if kind == "republican":
        for v, h, out in ((top - .55, .16, .16), (top - .39, .20, .32), (top - .19, .14, .46)):
            wall.slab(u0 - .04, u1 + .04, v, v + h, trim, out, -.02)
        wall.slab(u0, u1, top - .05, top + .75, s["wall"], .06, -.16)
        wall.slab(u0 - .04, u1 + .04, top + .75, top + .88, trim, .14, -.22)
        for i in range(max(2, round(long / 2.7)) + 1):
            u = u0 + long * i / max(2, round(long / 2.7))
            wall.slab(max(u0, u - .22), min(u1, u + .22), top, top + 1.10, trim, .12, -.20)
        if free(u0, u1, FIRST - .3, FIRST):
            wall.slab(u0 - .03, u1 + .03, FIRST - .16, FIRST + .04, trim, .22)
    else:
        wall.slab(u0 - .03, u1 + .03, top - .35, top + .30, dark, .10, -.14)


SHUTTERS = (("steel", "steel_dk"), ("zocalo_green", "green_wood_dk"), ("steel", "steel_dk"), ("blue_wood", "blue_wood_dk"), ("steel_dk", "zocalo_grey"), ("zocalo_red", "flesh_dk"), ("yellow_dk", "adobe_dk"))


def shut_shop(wall, u0, u1, words, color, ink, seed, dark="stone_dk", more=0):
    """A shop whose shutter is down, with its sign over it. `more` hangs others over that."""
    rng = random.Random(seed)
    wall.slab(u0 - .02, u0 + .16, 0, SHOP + .12, dark, .07)
    wall.slab(u1 - .16, u1 + .02, 0, SHOP + .12, dark, .07)
    wall.shutter(u0 + .30, u1 - .30, KERB, SHOP - .22, .02, *SHUTTERS[rng.randrange(len(SHUTTERS))])
    if rng.random() < .16:
        wall.planks(u0 + .5, u1 - .5, .5, 2.1, seed, .10, .45)
    if words:
        wall.board(words, u0 + .06, u1 - .06, SHOP + .06, FIRST - .22, color, ink)


TRADE = [                        # a shop's sign: few letters, and colours of its own
    ("ROPA", "bus_red", "plate"), ("TELAS", "wall_blue", "yellow_lt"), ("JEANS", "blue_wood_dk", "plate"), ("ZAPATOS", "yellow", "ink"), ("BOTONES", "knit", "yellow_lt"), ("LANAS", "aguamarina", "plate"),
    ("GORRAS", "ink", "yellow_lt"), ("MEDIAS", "flower_pink", "plate"), ("BOLSOS", "cart_green", "plate"), ("PAPEL", "canvas", "bus_red"), ("LENTES", "plate", "wall_blue"), ("RELOJES", "zocalo_red", "yellow_lt"),
    ("COBIJAS", "orange", "plate"), ("CABLES", "yellow_lt", "blue_wood_dk"), ("LIBROS", "zocalo_green", "canvas"), ("PLATA", "steel", "ink"), ("CREMAS", "lila", "plate"), ("OLLAS", "bus_red_lt", "yellow_lt"),
    ("HILOS", "wall_blue_dk", "flower_pink"), ("PISOS", "arepa", "zocalo_red"), ("DISFRACES", "knit", "plate"), ("LICORES", "green_wood", "yellow_lt"), ("CINTAS", "flower_red", "plate"), ("BARATO", "yellow", "bus_red"),
    ("TODO A 5", "bus_red", "yellow_lt"), ("REMATE", "orange", "ink"), ("CORTINAS", "wall_ochre", "wood_dk"), ("LAMPARAS", "ink", "led"), ("PELUCAS", "flower_pink", "ink"), ("BALONES", "cart_green", "plate"),
]


def row(wall, a, b, shops, seed):
    """Shut shops one beside the other, between two spots of the plan along a wall."""
    rng = random.Random(seed)
    if isinstance(shops, int):
        shops = rng.sample(TRADE, shops)
    low, high = sorted((wall.to(a), wall.to(b)))
    for k, shop in enumerate(shops):
        u0, u1 = low + (high - low) * k / len(shops), low + (high - low) * (k + 1) / len(shops)
        shut_shop(wall, u0, u1, *shop, seed + k)


def layers(wall, a, b, seed, step=3.1, heights=(4.35, 5.25, 6.2), pillars=True):
    """Signs over signs: some stick out over the street, some climb the wall."""
    rng = random.Random(seed)
    low, high = sorted((wall.to(a), wall.to(b)))
    names, u, k = rng.sample(TRADE, len(TRADE)), low + step * .5, 0
    while u < high - .3:
        words, color, ink = names[k % len(names)]
        if pillars and k % 4 == 2 and len(words) < 8:
            wall.pillar(words, u, FIRST + .7 + len(words) * .76, color, ink)
        else:
            wall.flag(words, u, heights[k % len(heights)] + rng.uniform(-.1, .1), color, ink, rng.uniform(1.3, 1.75), rng.uniform(.62, .82))
        u += step * rng.uniform(.75, 1.25)
        k += 1


def building(part, outline, storeys, style, edges, blind=None, seed=1, base=0.0):
    """A house on any outline of the plan. `edges` says what is on some of its sides, by
    the letter of where they look (S, SE, E...): shops = stretches of shut shops (from, to,
    how many or which), holes = openings (from, to, low, high), both along the plan's axis.
    Sides that are not in it are plain; None leaves one out. Gives back its walls."""
    s, rng = STYLES[style], random.Random(seed)
    points = [V((x, -z)) for x, z in outline]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(points, points[1:] + points[:1])) < 0:
        outline = outline[::-1]
    top = FIRST + (storeys - 1) * HIGH + .5
    fronts = {}
    for a, b in zip(outline, outline[1:] + outline[:1]):
        wall = Front(part, a, b)
        name = ("E", "NE", "N", "NW", "W", "SW", "S", "SE")[round(math.degrees(math.atan2(wall.n.y, wall.n.x)) / 45) % 8]
        spec = edges.get(name, {})
        if spec is None:
            continue
        holes = [(*sorted((wall.to(h[0]), wall.to(h[1]))), h[2], h[3]) for h in spec.get("holes", ())]
        fronts[name] = wall
        plain = not spec
        wall.pierced(0, wall.long, base, FIRST, holes, (blind or s["dark"]) if plain else s["dark"])
        wall.pierced(0, wall.long, FIRST, top, holes, (blind or s["wall"]) if plain else s["wall"])
        if plain or spec.get("bare"):
            wall.slab(-.03, wall.long + .03, top - .3, top + .30, s["dark"], .08, -.14)
            continue
        upstairs(wall, style, storeys, holes, rng)
        for a, b, shops in spec.get("shops", ()):
            row(wall, a, b, shops, seed * 31 + round(a * 3))
    roof = part.face([(x, -z, top - .05) for x, z in outline], "zocalo_grey")
    roof.normal_update()
    if roof.normal.z < 0:
        roof.normal_flip()
    return fronts


# -- rooms -----------------------------------------------------------------------------
def room(part, x0, z0, x1, z1, tall, wall="wall_white", band="wall_blue", floor=("canvas", "wall_white_dk"), ceiling="wall_white_dk", holes=(), deep=.2, base=KERB, step=1.0, seed=1, over=()):
    """The inside of a rectangle of the plan. `holes` are (side, from, to, low, high), the
    side by where it lies and the heights over its floor; `over` leaves holes in the
    ceiling. Gives back its walls as seen from inside."""
    sides = {"N": ((x0, z0), (x1, z0), lambda q: q - x0), "S": ((x1, z1), (x0, z1), lambda q: x1 - q), "W": ((x0, z1), (x0, z0), lambda q: z1 - q), "E": ((x1, z0), (x1, z1), lambda q: q - z0)}
    walls = {}
    for side, (a, b, along) in sides.items():
        w = walls[side] = Front(part, a, b, base)
        mine = [(*sorted((along(h[1]), along(h[2]))), h[3], h[4]) for h in holes if h[0] == side]
        w.pierced(0, w.long, 0, 1.15, mine, band)
        w.pierced(0, w.long, 1.15, tall, mine, wall)
        for h in mine:
            w.reveal(h, deep, "wall_white_dk", h[2] > .05)
    spread = (lambda u, v, i, j: floor[(i + j) % len(floor)]) if len(floor) == 2 else floor
    tiles(part, x0, -z1, x1, -z0, base + .004, step, spread, seed)
    for hole in holes:                                           # the floor goes on under its doors
        side, a, b, low, _ = hole
        if low < .05:
            if side in "NS":
                c, d = (z0 - deep, z0) if side == "N" else (z1, z1 + deep)
                part.face([(a, -d, base + .004), (b, -d, base + .004), (b, -c, base + .004), (a, -c, base + .004)], "stone")
            else:
                c, d = (x0 - deep, x0) if side == "W" else (x1, x1 + deep)
                part.face([(c, -b, base + .004), (d, -b, base + .004), (d, -a, base + .004), (c, -a, base + .004)], "stone")
    if ceiling:
        # A finger over the walls and past them: at the very same height the light of the
        # hollow building over it would get in along their upper edge.
        up, past = base + tall + .012, .15
        xs = sorted({x0 - past, x1 + past, *(v for h in over for v in (h[0], h[2]))})
        for a, b in zip(xs, xs[1:]):
            cuts, at = sorted((h[1], h[3]) for h in over if h[0] < b - .001 and h[2] > a + .001), z0 - past
            for c, d in [*cuts, (z1 + past, z1 + past)]:
                if c > at + .001:
                    part.face([(a, -at, up), (b, -at, up), (b, -c, up), (a, -c, up)], ceiling)
                at = d
    return walls


def leaf(wide, tall, color="green_wood", dark="green_wood_dk", glass=False):
    """A door that hangs on its left side, as seen from -Y: origin at the pin."""
    p = Part()
    p.box((wide, .05, tall), (wide / 2, 0, tall / 2), color, .008)
    for y in (-.027, .027):
        for a, b in ((.16, tall * .44), (tall * .50, tall - .16)):
            if glass and a > 1:
                continue
            p.box((wide - .30, .012, b - a), (wide / 2, y, (a + b) / 2), dark, .004)
        for z in (.90, 1.10):                    # a pull handle; it also tells the game how far the leaf reaches
            p.box((.03, .08, .03), (wide - .09, y * 2.6, z), "chrome", 0)
        p.box((.035, .025, .30), (wide - .09, y * 4, 1.0), "chrome", 0)
    if glass:
        for y in (-.029, .029):
            p.box((wide - .28, .008, tall * .5 - .16), (wide / 2, y, tall * .75 - .08), "glass_lt", 0)
            for k in range(3):
                p.box((.022, .014, tall * .5 - .16), (.14 + (wide - .28) * (k + 1) / 4, y * 1.3, tall * .75 - .08), "iron", 0)
    return p


GOODS = {                        # what lies on the shelves: colours, widths, heights
    "medicine": (("plate", "canvas", "wall_white", "aguamarina", "rosado", "plate", "zocalo_green"), (.10, .26), (.10, .24)),
    "boxes": (("card", "card_dk", "card", "plate", "blue_wood_lt", "zocalo_red"), (.22, .48), (.14, .32)),
    "radios": (("ink", "iron_lt", "chrome", "bus_red", "ink", "plastic_lt"), (.26, .46), (.18, .30)),
    "toys": (("yellow", "flower_pink", "wall_blue", "bus_red", "arepa", "cart_green", "lila", "orange"), (.16, .36), (.16, .32)),
    "cloth": (("wall_blue", "flower_pink", "wool_red", "canvas", "lila", "trouser", "wall_ochre", "aguamarina"), (.30, .42), (.10, .26)),
    "spools": (("flower_red", "yellow", "lila", "cart_green", "wall_blue", "orange", "rosado", "aguamarina", "canvas"), (.07, .12), (.12, .16)),
    "shoes": (("wood", "ink", "plate", "wall_blue", "wool_red", "card"), (.28, .34), (.11, .13)),
    "tools": (("bus_red", "yellow", "steel", "iron", "orange", "steel_dk"), (.16, .40), (.10, .26)),
    "packs": (("wall_blue", "wool_red", "cart_green", "ink", "orange", "knit", "seat_dk"), (.34, .42), (.38, .46)),
    "food": (("bus_red", "yellow", "cart_green", "canvas", "wall_blue", "orange", "steel"), (.09, .16), (.12, .24)),
}


def goods(wall, u0, u1, v, kind, rng, full=.62, out0=.03, out1=.30):
    """A row of things, with the gaps of those who came before."""
    colors, wide, tall = GOODS[kind]
    u = u0 + .04
    while True:
        w, h = rng.uniform(*wide), rng.uniform(*tall)
        if u + w > u1 - .04:
            return
        if rng.random() < full:
            color, front = rng.choice(colors), out1 - rng.uniform(0, .07)
            if kind == "packs":
                pack(wall.part, wall.at(u + w / 2, v, (out0 + front) / 2 + .02), wall.u, color, h)
            else:
                wall.case(u, u + w, v, v + h, out0, front, color)
                if h > .15 and kind in ("medicine", "boxes", "food", "toys"):
                    wall.panel(u + w * .12, u + w * .88, v + h * .35, v + h * .65, rng.choice(colors), front + .003)
        else:
            u += rng.uniform(0, .25)
        u += w + rng.uniform(.01, .04)


def pack(part, at, along, color, tall=.44):
    """A backpack on a shelf or a hook, its pocket towards the street."""
    n = V((along.y, -along.x, 0))
    turn = Matrix((along, -n, V((0, 0, 1)))).transposed()
    part.box((.32, .17, tall), at + V((0, 0, tall / 2)), color, .035, turn=turn, taper=(.82, .8))
    part.box((.24, .06, tall * .42), at + n * .10 + V((0, 0, tall * .28)), "ink" if color != "ink" else "iron_lt", .015, turn=turn)
    part.box((.10, .03, .05), at + V((0, 0, tall + .015)), "ink", 0, turn=turn)


def rack(wall, u0, u1, kind, seed, rows=(.30, .74, 1.18, 1.62), full=.62, deep=.34, color="wood_lt", back="wood"):
    """Shelves on a wall with what is left on them."""
    rng = random.Random(seed)
    wall.panel(u0, u1, .08, rows[-1] + .5, back, .012)
    for u in (u0, u1):
        wall.slab(u - .025, u + .025, 0, rows[-1] + .5, color, deep, 0)
    for v in (*rows, rows[-1] + .5):
        wall.slab(u0, u1, v - .035, v, color, deep, 0)
    for v in rows:
        goods(wall, u0 + .03, u1 - .03, v, kind, rng, full, .02, deep - .03)
    goods(wall, u0 + .05, u1 - .05, .0, "boxes", rng, full * .5, .02, deep - .02)


def counter(part, x0, z0, x1, z1, color="wood", top="stone_lt", tall=.98):
    """A shop's counter on a rectangle of the plan."""
    part.box((x1 - x0 - .06, z1 - z0 - .06, tall - .05), ((x0 + x1) / 2, -(z0 + z1) / 2, KERB + (tall - .05) / 2), color, .01)
    part.box((x1 - x0, z1 - z0, .05), ((x0 + x1) / 2, -(z0 + z1) / 2, KERB + tall - .025), top, .012)


def till(part, x, z, turn=0):
    m = Matrix.Translation((x, -z, KERB + .98)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    q = Part()
    q.box((.36, .34, .14), (0, 0, .07), "plastic", .015)
    q.box((.32, .05, .18), (0, .10, .23), "plastic_lt", .012, turn=Matrix.Rotation(.35, 3, "X"))
    q.box((.24, .12, .02), (0, -.09, .15), "steel", 0)
    part.add(q, m)


def hanger(part, a, b, seed, kind="shirts", full=.75):
    """Clothes on a pipe between two points of space."""
    a, b, rng = V(a), V(b), random.Random(seed)
    bar(part, a, b, .016, "steel_dk")
    way, count = (b - a).normalized(), max(2, int((b - a).length / .17))
    side = V((-way.y, way.x, 0))
    for k in range(count):
        if rng.random() > full:
            continue
        c, color = a + (b - a) * ((k + .5) / count), rng.choice(GOODS["cloth"][0])
        half, long = rng.uniform(.20, .25), rng.uniform(.52, .74)
        shape = [(-half * .35, -.04), (-half * 1.25, -.16), (-half * 1.15, -.34), (-half * .8, -.28), (-half * .85, -long), (half * .85, -long), (half * .8, -.28), (half * 1.15, -.34), (half * 1.25, -.16), (half * .35, -.04)]
        if kind == "trousers":
            shape = [(-half * .7, -.04), (-half * .8, -long * 1.3), (-half * .1, -long * 1.3), (0, -.32), (half * .1, -long * 1.3), (half * .8, -long * 1.3), (half * .7, -.04)]
        tilt = way * rng.uniform(-.05, .05)
        quad = [c + side * u + tilt * (-v) + V((0, 0, v)) for u, v in shape]
        part.face(quad, color)
        part.face([p + way * .012 for p in quad[::-1]], color)


def rug(seed, kind="toys", wide=2.0, deep=1.4):
    """The blanket of a street seller, with what he could not carry."""
    p, rng = Part(), random.Random(seed)
    color, edge = rng.choice((("wall_blue", "wall_blue_dk"), ("zocalo_red", "flesh_dk"), ("knit", "flesh_dk"), ("cart_green", "cart_green_dk"), ("yellow_dk", "adobe_dk")))
    x, y = wide / 2, deep / 2
    p.face([(-x, -y * .96, .012), (x * .97, -y, .012), (x, y, .012), (-x * .98, y * .97, .012)], edge)
    p.face([(-x + .1, -y + .1, .016), (x - .12, -y + .09, .016), (x - .1, y - .1, .016), (-x + .1, y - .1, .016)], color)
    wall = Front(p, (-x, y), (x, y))
    for row in range(3):
        colors = GOODS[kind][0]
        for k in range(int(wide / .36)):
            if rng.random() < .55:
                w, d, h = rng.uniform(.14, .26), rng.uniform(.14, .26), rng.uniform(.05, .16)
                c = V((-x + .25 + k * .36 + rng.uniform(-.05, .05), -y + .28 + row * .42 + rng.uniform(-.05, .05), .014 + h / 2))
                if kind == "packs":
                    pack(p, c - V((0, 0, h / 2)), V((1, 0, 0)), rng.choice(colors), .36)
                else:
                    p.box((w, d, h), c, rng.choice(colors), .012, turn=Z(rng.uniform(-30, 30)))
    return p


def stall(seed, words="", color="wall_blue", ink="plate", kind="cloth", wide=2.0):
    """A street seller's stall: a table, four poles and a tarpaulin."""
    p, rng = Part(), random.Random(seed)
    x, y, tall = wide / 2, .70, 2.35
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar(p, (sx * x, sy * y, 0), (sx * x, sy * y, tall + (.0 if sy < 0 else .35)), .022, "steel_dk")
    second = rng.choice(("plate", "canvas", "yellow"))
    count = 5
    for k in range(count):
        a, b = -x - .2 + (wide + .4) * k / count, -x - .2 + (wide + .4) * (k + 1) / count
        c = color if k % 2 == 0 else second
        quad = [(a, -y - .35, tall - .05), (b, -y - .35, tall - .05), (b, y + .15, tall + .38), (a, y + .15, tall + .38)]
        p.face(quad, c)
        p.face([(u, v, w - .015) for u, v, w in quad[::-1]], c)
        p.face([(a, -y - .35, tall - .30), (b, -y - .35, tall - .30), (b, -y - .35, tall - .05), (a, -y - .35, tall - .05)], c)
        p.face([(b, -y - .335, tall - .30), (a, -y - .335, tall - .30), (a, -y - .335, tall - .05), (b, -y - .335, tall - .05)], c)
    p.box((wide, y * 1.7, .05), (0, 0, .80), "plank", .01)
    p.box((wide - .05, y * 1.6, .74), (0, 0, .40), color, .01)
    if words:
        kit.text(p, words, min(.42, (wide - .3) / span(words, 1, 1.45)), kit.frame((0, -y * .81, .42), (1, 0, 0), (0, 0, 1)), ink, weight=1.45)
    wall = Front(p, (-x, y * .7), (x, y * .7))
    wall.a = V((-x + .05, y * .55, .825))
    wall.long = wide - .1
    goods(wall, 0, wide - .1, 0, kind, rng, .55, .0, .32)
    wall.a = V((-x + .05, .0, .825))
    goods(wall, 0, wide - .1, 0, kind, rng, .45, .0, .30)
    if kind == "cloth":
        hanger(p, (-x, -y * .95, tall - .32), (x, -y * .95, tall - .32), seed, full=.5)
    return p


def line_sign(words, wide, color, ink, tall=.95):
    """A cloth hung over a narrow street on two cables, read from both ways: along X."""
    p = Part()
    half, n = wide / 2, 6
    sag = lambda x: -.18 * (1 - (x / half) ** 2)
    for s in (0, 1):
        for k in range(n):
            a, b = -half + wide * k / n, -half + wide * (k + 1) / n
            quad = [(a, 0, sag(a) - tall), (b, 0, sag(b) - tall), (b, 0, sag(b)), (a, 0, sag(a))]
            p.face(quad if s == 0 else [(x, .012, z) for x, _, z in quad[::-1]], color)
        size = min(tall * .62, (wide - .5) / span(words, 1, 1.45))
        kit.text(p, words, size, kit.frame((0, -.014 if s == 0 else .026, -tall / 2 - .15), (1 if s == 0 else -1, 0, 0), (0, 0, 1)), ink, weight=1.45)
    return p


# -- the old church -----------------------------------------------------------------------

def altarpiece(p, wall):
    """Carved and gilded wood from wall to wall, saints in its niches: our own drawing."""
    long, gold, dark = wall.long, "wall_ochre", "wall_ochre_dk"
    wall.panel(.2, long - .2, 0, 7.6, "wood", .02)
    wall.slab(.2, long - .2, 0, 1.25, dark, .34)
    wall.slab(.1, long - .1, 1.25, 1.42, gold, .46, 0, .02)
    fives = [(.35, 1.75), (1.85, 3.15), (3.25, 4.55), (4.65, 5.95), (6.05, 7.45)]
    robes = iter(("wall_blue", "wool", "wall_white", "zocalo_red", "green_wood", "lila", "wall_blue_dk", "wall_white", "wool_red", "wool"))
    for v in (1.42, 4.0):
        for n, (a, b) in enumerate(fives):
            middle = n == 2
            high = v + (2.35 if v < 2 else 1.9) + (.35 if middle else 0)
            wall.slab(a + .12, b - .12, v + .12, high, "blood" if middle else "zocalo_red", .10)
            wall.slab(a + .12, b - .12, high, high + .16, gold, .30, 0, .02)
            for s, u in ((-1, a), (1, b)):
                foot = wall.at(u, v, .28)
                p.lathe([(.10, 0), (.13, .12), (.085, .3), (.115, .75), (.08, 1.2), (.11, 1.65), (.13, 2.1)], 6, foot, gold, colors=[dark, gold, dark, gold, dark, gold])
            saint(p, wall.at((a + b) / 2, v + .14, .26), next(robes), wall.n, 1.5 if v < 2 else 1.2)
        wall.slab(.15, long - .15, v + 2.42, v + 2.58, gold, .44, 0, .02)
    for k in range(9):                                                   # a sun over all of it
        a = math.pi * (k + .5) / 9
        c = wall.at(long / 2, 6.62, .2)
        bar(p, c, c + wall.u * (1.35 * math.cos(a)) + V((0, 0, 1.0 * math.sin(a))), .05, "yellow_lt")
    p.lathe([(.5, 0), (.5, .1)], 12, wall.at(long / 2, 6.62, .2), "led", turn=Matrix((wall.u, V((0, 0, 1)), wall.n)).transposed())
    # The altar itself.
    table = wall.at(long / 2, 0, 2.3)
    p.box((.9, 2.4, .95), table + V((0, 0, .475)), "stone_lt", .03)
    p.box((1.0, 2.6, .06), table + V((0, 0, .98)), "plate", .01)


def saint(p, foot, robe, look, tall=1.4):
    """Someone in a long robe, too plain to be anybody."""
    k = tall / 1.5
    p.lathe([(.24 * k, 0), (.20 * k, .5 * k), (.17 * k, .95 * k), (.20 * k, 1.12 * k), (.07 * k, 1.24 * k)], 7, foot, robe)
    p.lathe([(.05 * k, 1.22 * k), (.10 * k, 1.30 * k), (.10 * k, 1.42 * k), (.04 * k, 1.5 * k)], 7, foot, "wool")
    side = V((-look.y, look.x, 0))
    p.box((.10 * k, .10 * k, .34 * k), foot + look * .16 * k + V((0, 0, .98 * k)), robe, 0, turn=Z(math.degrees(math.atan2(side.y, side.x))))


def pew(wide=2.9):
    """A bench of the church, its back to +Y."""
    p = Part()
    for x in (-wide / 2 + .04, wide / 2 - .04):
        p.box((.08, .46, .46), (x, 0, .23), "wood", .01)
        p.box((.08, .07, .98), (x, .22, .49), "wood", .01)
    p.box((wide, .38, .05), (0, 0, .47), "wood_lt", .01)
    p.box((wide, .05, .34), (0, .22, .78), "wood", .01)
    p.box((wide, .16, .04), (0, .30, .97), "wood_lt", .01)
    return p


def candles(seed=1, lit=True):
    """An iron stand with the candles of three weeks, some still burning."""
    p, rng = Part(), random.Random(seed)
    for x in (-.5, .5):
        bar(p, (x, 0, 0), (x, 0, .8), .03, "iron")
    for j in range(3):
        p.box((1.3, .16, .03), (0, -.14 + .18 * j, .70 + .13 * j), "iron", .0)
        for k in range(8):
            if rng.random() < .8:
                x, h = -.55 + .157 * k, rng.uniform(.04, .17)
                y, z = -.14 + .18 * j, .715 + .13 * j
                p.box((.045, .045, h), (x, y, z + h / 2), rng.choice(("canvas", "plate", "wool_red")), 0)
                if lit and rng.random() < .55:
                    p.lathe([(0, 0), (.014, .02), (0, .055)], 4, (x, y, z + h), "lamp", slot=GLOW, caps=(False, False))
    return p


def confessional():
    p = Part()
    p.box((2.2, .9, 2.3), (0, 0, 1.15), "wood", .02)
    p.box((2.4, 1.1, .14), (0, 0, 2.36), "wood_dk", .03)
    p.box((.72, .03, 1.7), (0, -.46, 1.0), "zocalo_red", 0)
    for x in (-.74, .74):
        p.box((.55, .03, .6), (x, -.46, 1.45), "wood_dk", 0)
        for k in range(4):
            p.box((.03, .04, .6), (x - .2 + .13 * k, -.48, 1.45), "wood_lt", 0)
    return p



# -- the square of San Victorino ------------------------------------------------------------------
def sculpture():
    """Folded sheets of steel that climb round a mast like a flock turning: ours, and nobody
    else's. Seven metres and a half."""
    p = Part()
    p.lathe([(2.3, 0), (2.3, .34), (2.1, .44), (0, .44)], 8, color="stone", colors=["stone", "stone_lt", "slab_b"])
    p.lathe([(.30, .4), (.26, 1.4), (.17, 4.6), (.08, 7.2)], 8, color="iron_lt")
    shades = ("blue_wood_dk", "blue_wood", "wall_blue", "blue_wood_lt", "aguamarina", "aguamarina", "glass_lt", "wall_white")
    for k in range(13):
        t = k / 12
        turn = Matrix.Rotation(math.radians(47 * k), 3, "Z") @ Matrix.Rotation(math.radians(-24 + 40 * t), 3, "X")
        z, size = 1.25 + 5.6 * t, 2.75 * math.sin(math.pi * (.24 + .66 * t)) + .15
        root, fold, tip, low, high = V((0, .12, 0)), V((0, size * .55, .34)), V((0, size, .92)), V((-size * .52, size * .50, -.12)), V((size * .52, size * .50, -.12))
        lift = V((0, 0, z))
        color, inner = shades[min(7, int(t * 8))], "yellow" if k % 2 else "orange"
        for tri in ((root, fold, low), (low, fold, tip), (root, high, fold), (high, tip, fold)):
            pts = [turn @ q + lift for q in tri]
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
            if n.z < 0:
                pts, n = pts[::-1], -n
            p.face([q + n * .03 for q in pts], color)
            p.face([q - n * .03 for q in pts[::-1]], inner)
        edge = [turn @ q + lift for q in (root, low, tip, high)]
        for a, b in zip(edge, edge[1:] + edge[:1]):
            bar(p, a, b, .035, "iron_lt")
    return p



# -- the station of the Décima ------------------------------------------------------------------------
STATION = (-44.2, -32.0, -39.8, 2.0)                                     # on the plan, ramps and all
DECK, RAMP = .85, 5.0


def station_floor(z):
    """Height of its floor along the avenue."""
    x0, z0, x1, z1 = STATION
    return KERB + (DECK - KERB) * max(0.0, min(1.0, (z - z0) / RAMP, (z1 - z) / RAMP))


def station():
    """A long glass box on a platform between the two roadways, open at both ends."""
    p = Part()
    x0, z0, x1, z1 = STATION
    a, b, tall = z0 + RAMP, z1 - RAMP, DECK + 2.75
    tiles(p, x0, -b, x1, -a, DECK, 1.1, ("slab_c", "slab_a"), 3)
    for c, d in ((z0, a), (z1, b)):                                      # ramps
        quad = [(x0, -c, KERB + .006), (x1, -c, KERB + .006), (x1, -d, DECK), (x0, -d, DECK)]
        p.face(quad if c < d and False else (quad if -c < -d else quad[::-1]), "stone_lt")
        for x, s in ((x0, -1), (x1, 1)):
            tri = [(x, -c, 0), (x, -d, 0), (x, -d, DECK), (x, -c, KERB)]
            p.face(tri if (s > 0) == (-d > -c) else tri[::-1], "stone_dk")
            rail(p, [(x - s * .06, -c, KERB), (x - s * .06, -d, DECK)], 1.0, "steel", 1.6, 3, .024)
    for x, s in ((x0, -1), (x1, 1)):
        w = Front(p, (x, a), (x, b)) if s < 0 else Front(p, (x, b), (x, a))
        long = w.long
        w.panel(0, long, 0, DECK, "stone_dk")
        w.slab(0, long, DECK, DECK + .42, "bus_grey", .03, -.08)
        n = 10
        for i in range(n):
            u0, u1 = long * i / n, long * (i + 1) / n
            w.slab(u0 - .05, u0 + .05, DECK, tall, "bus_red" if i % 5 == 0 else "steel", .05, -.09)
            if i in (3, 7):
                w.planks(u0 + .15, u1 - .15, DECK + .6, DECK + 2.0, i, -.02, .45)
            for v0, v1 in ((DECK + .42, DECK + 2.1),):
                p.face([w.at(u0 + .05, v0, -.02), w.at(u1 - .05, v0, -.02), w.at(u1 - .05, v1, -.02), w.at(u0 + .05, v1, -.02)], "glass_lt", GLASS)
            w.slab(u0, u1, DECK + 2.1, DECK + 2.2, "steel", .05, -.09)
        w.slab(long - .05, long + .05, DECK, tall, "bus_red", .05, -.09)
        w.slab(-.6, long + .6, tall - .1, tall + .62, "bus_red", .42, .0, .03)
        w.words("SAN VICTORINO", long / 2, tall + .26, .46, "plate", .43, weight=1.35)
    p.box((x1 - x0 + .5, b - a + 1.2, .14), ((x0 + x1) / 2, -(a + b) / 2, tall + .62), "steel", .03)
    p.face([(x0, -b, tall), (x0, -a, tall), (x1, -a, tall), (x1, -b, tall)], "bus_grey")
    for z, s in ((a, 1), (b, -1)):                                       # turnstiles; somebody took one away
        for k, x in enumerate((x0 + .55, x0 + 1.70, x1 - .55)):
            p.box((.24, .95, .95), (x, -(z + s * 1.2), DECK + .475), "steel", .03)
            p.box((.26, .30, .12), (x, -(z + s * .9), DECK + 1.0), "bus_red", .02)
            if k == 0:
                bar(p, (x + .12, -(z + s * 1.2), DECK + .8), (x + .95, -(z + s * 1.2), DECK + .8), .02, "chrome")
    for k in range(3):
        z = a + 6 + k * 5.6
        p.box((.42, 2.0, .06), (x0 + .45, -z, DECK + .46), "steel", .01)
        for s in (-1, 1):
            p.box((.36, .08, .44), (x0 + .45, -z + s * .8, DECK + .22), "steel_dk", 0)
    w = Front(p, (x1 - .12, a + 4.0), (x1 - .12, b - 13.5))
    w.a.z = DECK
    w.slab(0, w.long, .8, 2.0, "plate", .05)                              # the map with its lines
    for k, c in enumerate(("bus_red", "yellow", "wall_blue", "cart_green", "lila")):
        w.panel(.2, w.long - .2, .95 + .2 * k, 1.01 + .2 * k, c, .055)
        w.panel(.4 + .3 * k, .46 + .3 * k, .9, 1.9, c, .056)
    return p


# -- stairs and a flat over the shops --------------------------------------------------------------------
class Stairs:
    """An entrance from the street, stairs in two flights, and the landing before a flat
    that lies over the shops beside them. In axes of its own: the front on z = 0, the house
    towards -z, x to the right of whoever comes in. `deep` is the flat's; `low` and `up`
    where each flight lies along x, `door` the flat's."""
    GO, LAND = 2.8, 1.2

    def __init__(self, deep, low, up, door, seed=1):
        self.deep, self.low, self.up, self.door, self.seed = deep, low, up, door, seed
        self.x0, self.x1 = min(low[0], up[0]), max(low[1], up[1])
        self.ya = deep + .14                                    # the landing's side of the flat's wall
        self.yb = self.ya + 1.35                                # where both flights begin
        self.back = self.yb + self.GO + self.LAND
        m = sum(low) / 2
        self.entry = (m - .55, m + .55)

    def height(self, x, y):
        """Height of the slope the steps are for; y goes into the house."""
        half = KERB + 1.8
        if y >= self.yb + self.GO:
            return half
        t = min(max((y - self.yb) / self.GO, 0), 1)
        if self.low[0] <= x <= self.low[1]:
            return KERB + 1.8 * min(1, max(0, t + .05))
        return FIRST - 1.8 * max(0, t - .05)

    def build(self):
        p, x0, x1 = Part(), self.x0, self.x1
        green, cream = "zocalo_green" if self.seed == 1 else "zocalo_red", "wall_white"
        room(p, x0, -self.yb, x1, -.25, FIRST - KERB - .16, cream, green, ("canvas", "tile_d"), holes=[("S", *self.entry, 0, 2.2), ("N", *self.low, 0, FIRST - KERB - .16)], deep=.25, step=.45, seed=self.seed)
        top = FIRST + 2.6
        land = room(p, x0, -self.yb, x1, -self.ya, 2.6, cream, green, ("canvas", "tile_d"), holes=[("S", *self.door, 0, 2.12), ("N", x0, x1, 0, 2.6)], deep=.14, base=FIRST, step=.45, seed=self.seed)
        z0, z1 = -self.back, -self.yb
        for side, (a, b) in dict(W=((x0, z1), (x0, z0)), N=((x0, z0), (x1, z0)), E=((x1, z0), (x1, z1))).items():
            w = Front(p, a, b)
            w.panel(0, w.long, 0, 1.2, green)
            w.panel(0, w.long, 1.2, top, cream)
        p.face([(x0, -z1, top), (x0, -z0, top), (x1, -z0, top), (x1, -z1, top)], "glass_lt", GLASS)        # a skylight
        for k in range(1, 5):
            y = -z1 + (z1 - z0) * k / 5
            bar(p, (x0, y, top - .03), (x1, y, top - .03), .03, "iron")
        w = Front(p, (x1, z1), (x0, z1))                                                                    # the edge of the landing
        for flight, start, way in ((self.low, KERB, 1), (self.up, KERB + 1.8, -1)):
            a, b = flight
            for k in range(10):
                y0 = self.yb + (k if way > 0 else 9 - k) * self.GO / 10
                y1, z = y0 + self.GO / 10, start + .18 * (k + 1)
                p.face([(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)], "stone_lt" if k % 2 else "stone")
                y = y0 if way > 0 else y1
                quad = [(a, y, z - .18), (b, y, z - .18), (b, y, z), (a, y, z)]
                p.face(quad if way > 0 else quad[::-1], "stone_dk")
        mid = (self.low[1] + self.up[0]) / 2 if self.low[0] < self.up[0] else (self.up[1] + self.low[0]) / 2
        half, y0, y1 = KERB + 1.8, self.yb, self.yb + self.GO                                                 # the parapet between both flights
        p.face([(x0, y1, half), (x1, y1, half), (x1, self.back, half), (x0, self.back, half)], "canvas")
        thick = .05
        for s in (-1, 1):
            quad = [(mid + s * thick, y0, 0), (mid + s * thick, y1 + .05, 0), (mid + s * thick, y1 + .05, half + .95), (mid + s * thick, y0, FIRST + .95)]
            p.face(quad if s > 0 else quad[::-1], cream)
        p.face([(mid - thick, y0, 0), (mid + thick, y0, 0), (mid + thick, y0, FIRST + .95), (mid - thick, y0, FIRST + .95)], cream)
        p.face([(mid + thick, y1 + .05, 0), (mid - thick, y1 + .05, 0), (mid - thick, y1 + .05, half + .95), (mid + thick, y1 + .05, half + .95)], cream)
        p.face([(mid - thick, y0, FIRST + .95), (mid + thick, y0, FIRST + .95), (mid + thick, y1 + .05, half + .95), (mid - thick, y1 + .05, half + .95)], "wood")
        # From here on up: what somebody piled on the next flight.
        a, b = self.low
        for k in range(4):
            y = self.yb + .02 + k * .28
            p.box((b - a, .30, .18), ((a + b) / 2, y + .15, FIRST + .18 * k + .09), "stone_lt")
        rng = random.Random(self.seed + 5)
        m = (a + b) / 2
        p.box((b - a - .06, .34, .9), (m, self.yb - .15, FIRST + .45), "wood", .02)
        p.box((b - a - .10, .10, 1.5), (m, self.yb + .10, FIRST + 1.35), "wall_blue", .04, turn=Matrix.Rotation(-.12, 3, "X"))
        p.box((.44, .32, .42), (m - .2, self.yb - .15, FIRST + 1.11), "card", .02, turn=Z(4))
        w = Front(p, (b, -self.yb + .02 - .0), (a, -self.yb + .02))
        w.a.z = FIRST
        w.planks(.1, b - a - .1, .9, 2.4, self.seed, .30, .4)
        # Letter boxes, a bicycle's place and the name of the house.
        w = Front(p, (self.up[0], -self.yb), (self.up[1], -self.yb))
        w.a.z = KERB
        for i in range(3):
            for j in range(3):
                w.case(.12 + .3 * i, .38 + .3 * i, 1.2 + .24 * j, 1.40 + .24 * j, 0, .12, "steel" if (i + j) % 3 else "steel_dk")
        return p


# -- shops that are open -----------------------------------------------------------------------------------
def show_window(wall, hole, seed=1, color="iron_lt", planks=.45):
    """A shop window: its frame, the glass that is left, some boards."""
    u0, u1, v0, v1 = hole
    for a, b, c, d in ((u0, u0 + .07, v0, v1), (u1 - .07, u1, v0, v1), (u0, u1, v0, v0 + .07), (u0, u1, v1 - .07, v1), ((u0 + u1) / 2 - .035, (u0 + u1) / 2 + .035, v0, v1)):
        wall.slab(a, b, c, d, color, .03, -.10)
    m = (u0 + u1) / 2
    wall.part.face([wall.at(u0 + .06, v0 + .06, -.04), wall.at(m, v0 + .06, -.04), wall.at(m, v1 - .06, -.04), wall.at(u0 + .06, v1 - .06, -.04)], "glass_lt", GLASS)
    wall.part.face([wall.at(m, v0 + .06, -.04), wall.at(u1 - .06, v0 + .06, -.04), wall.at(u1 - .06, v0 + .9, -.04), wall.at(m + .7, v0 + .5, -.04), wall.at(m, v1 - .6, -.04)], "glass_lt", GLASS)
    if planks:
        wall.planks(u0 + (u1 - u0) * (1 - planks), u1 - .05, v0 + .15, v1 - .2, seed, .07, .5)


def doorway(wall, hole, color="iron_lt"):
    u0, u1, v0, v1 = hole
    for a, b, c, d in ((u0 - .08, u0, v0, v1 + .08), (u1, u1 + .08, v0, v1 + .08), (u0 - .08, u1 + .08, v1, v1 + .08)):
        wall.slab(a, b, c, d, color, .05, -.12)


PASSAGE, HALL = (-29.0, -25.0, -8.0, -16.0), (-22.3, -18.7)
STALLS = {                       # its shops from west to east: words, colours, what they sell; None is shut
    "N": (("MORRALES", "cart_green", "yellow_lt", "packs"), ("JUGUETES", "flower_pink", "plate", "toys"), ("PILAS", "yellow", "ink", "radios"), ("DISCOS", "zocalo_red", "canvas", None), ("ROPA", "wall_blue", "plate", "cloth")),
    "S": (("BOTONES", "knit", "yellow_lt", "spools"), ("ZAPATOS", "orange", "plate", "shoes"), ("GORRAS", "ink", "led", "cloth"), ("RADIOS", "blue_wood", "yellow_lt", "radios"), ("RELOJES", "aguamarina", "plate", None)),
}


def passage():
    """A covered passage from the Décima to Carrera 9: a hall under a roof of glass, and
    five tiny shops on either side."""
    p, (x0, z0, x1, z1), (h0, h1) = Part(), PASSAGE, HALL
    top, roof = 7.2, 5.3
    for a, b, more in (((x0, z0), (x0, z1), (TRADE[5], TRADE[13])), ((x1, z1), (x1, z0), (TRADE[21], TRADE[27]))):
        w = Front(p, a, b)
        mouth = (*sorted((w.to(h0), w.to(h1))), 0, 3.3)
        w.pierced(0, w.long, 0, FIRST, [mouth], "zocalo_red")
        w.pierced(0, w.long, FIRST, top, [], "yellow_dk")
        w.reveal(mouth, .35, "canvas", False)
        shut_shop(w, 0, mouth[0] - .1, *more[0], 3)
        shut_shop(w, mouth[1] + .1, w.long, *more[1], 4)
        for u in (mouth[0], mouth[1]):
            w.slab(u - .12, u + .12, 0, FIRST, "canvas", .30, 0, .02)
        w.slab(.3, w.long - .3, FIRST + .30, FIRST + 1.95, "bus_red", .34, 0, .05)
        w.words("LA ESTRELLA", w.long / 2 + .55, FIRST + 1.12, .98, "yellow_lt", .352, weight=1.55, slot=GLOW)
        w.slab(mouth[0] - .1, mouth[1] + .1, 3.12, FIRST - .06, "yellow", .36, 0, .03)
        w.words("PASAJE", w.long / 2, 3.40, .40, "ink", .372, weight=1.45)
        star = [((.78 if k % 2 == 0 else .34) * math.sin(math.tau * k / 10), (.78 if k % 2 == 0 else .34) * math.cos(math.tau * k / 10)) for k in range(10)]
        centre = (1.05, FIRST + 1.15)
        for k in range(10):
            (a0, b0), (a1, b1) = star[k], star[(k + 1) % 10]
            p.face([w.at(centre[0], centre[1], .50), w.at(centre[0] + a1, centre[1] + b1, .36), w.at(centre[0] + a0, centre[1] + b0, .36)], "yellow_lt" if k % 2 else "led")
        w.slab(-.02, w.long + .02, top - .35, top + .25, "zocalo_red", .12, -.2)
        for u in (2.2, 4.5, 6.8):
            pane(w, u - .7, u + .7, FIRST + 2.2, FIRST + 2.95, "canvas", random.Random(u), cross=False)
        inner = Front(p, (a[0] + (.35 if a[0] == x0 else -.35), b[1]), (a[0] + (.35 if a[0] == x0 else -.35), a[1]))
        inner.panel(*sorted((inner.to(h0), inner.to(h1))), 3.3, roof, "canvas")
        for u, k in ((mouth[0] + .30, 1), (mouth[1] - .30, -1)):                       # its folding gate, pushed aside
            for q in range(5):
                bar(p, w.at(u - k * .25 + k * .10 * q, KERB, -.18 - .05 * (q % 2)), w.at(u - k * .25 + k * .10 * q, 3.1, -.18 - .05 * (q % 2)), .014, "iron")
    tiles(p, x0, -h1, x1, -h0, KERB + .004, .6, lambda u, v, i, j: ("canvas", "zocalo_red", "canvas", "wall_ochre")[(i + 2 * (j % 2)) % 4 if (i + j) % 2 else 0], 2)
    bay = (x1 - x0) / 5
    for side in "NS":
        z = h0 if side == "N" else h1
        w = Front(p, (x0, z), (x1, z)) if side == "N" else Front(p, (x1, z), (x0, z))
        cells = [(x0 + bay * k, x0 + bay * (k + 1)) for k in range(5)]
        holes = [(*sorted((w.to(a + .34), w.to(b - .34))), 0, KERB + 2.45) for (a, b), stall_ in zip(cells, STALLS[side]) if stall_[3]]
        w.pierced(0, w.long, 0, roof, holes, "canvas")
        for k, ((a, b), (words, color, ink, kind)) in enumerate(zip(cells, STALLS[side])):
            u0, u1 = sorted((w.to(a), w.to(b)))
            for u in (u0, u1):
                w.slab(max(0, u - .17), min(w.long, u + .17), 0, 3.6, ("wall_blue", "zocalo_red", "cart_green")[k % 3], .07)
            w.board(words, u0 + .2, u1 - .2, 2.72, 3.52, color, ink, .20)
            w.flag(TRADE[(k * 7 + (3 if side == "S" else 0)) % 30][0], u0 + (.6 if k % 2 else 3.3), 4.25, *TRADE[(k * 7 + (3 if side == "S" else 0)) % 30][1:], 1.25, .55)
            if not kind:
                w.shutter(u0 + .4, u1 - .4, KERB, 2.45, .02, "steel", "steel_dk")
                continue
            zs = (z0 + .2, h0 - .2) if side == "N" else (h1 + .2, z1 - .2)
            tone = dict(packs=("canvas", "cart_green"), toys=("lila", "flower_pink"), radios=("wall_white", "blue_wood"), cloth=("wall_white", "wall_blue"), spools=("rosado", "knit"), shoes=("canvas", "orange"))[kind]
            inside = room(p, a + .12, zs[0], b - .12, zs[1], 2.72, *tone, ("wall_white_dk", "stone_lt"), "wall_white_dk", [("S" if side == "N" else "N", a + .34, b - .34, 0, 2.45)], .2, step=.65)
            tiny_shop(p, inside, a + .12, zs, b - .12, side, kind, k * 5 + (side == "S"))
            for u in (u0 + .34, u1 - .34):
                w.slab(u - .04, u + .04, KERB, KERB + 2.45, "steel_dk", .04, -.1)
            w.slab(u0 + .3, u1 - .3, 2.42, 2.66, "steel_dk", .14, -.05)
    # The roof: flat over the shops, a ridge of glass over the hall.
    for a, b in ((z0, h0 + .35), (h1 - .35, z1)):
        p.face([(x0, -b, roof), (x1, -b, roof), (x1, -a, roof), (x0, -a, roof)], "zocalo_grey")
        p.face([(x0, -a, roof - .05), (x1, -a, roof - .05), (x1, -b, roof - .05), (x0, -b, roof - .05)], "canvas")
    mid, a, b = -(h0 + h1) / 2, -(h0 + .35), -(h1 - .35)
    p.face([(x0, b, roof), (x1, b, roof), (x1, mid, roof + .8), (x0, mid, roof + .8)], "glass_lt", GLASS)
    p.face([(x1, a, roof), (x0, a, roof), (x0, mid, roof + .8), (x1, mid, roof + .8)], "glass_lt", GLASS)
    for k in range(15):
        x = x0 + (x1 - x0) * k / 14
        for y in (a, b):
            bar(p, (x, y, roof), (x, mid, roof + .8), .035, "iron_green")
    bar(p, (x0, mid, roof + .8), (x1, mid, roof + .8), .05, "iron_green")
    return p


def tiny_shop(p, inside, a, zs, b, side, kind, seed):
    """What two people sold in four metres by two and a half."""
    back = inside["N" if side == "N" else "S"]
    ends = (inside["W"], inside["E"])
    rack(back, .10, back.long - .10, kind if kind != "cloth" else "cloth", seed)
    w = ends[seed % 2]
    if kind == "cloth":
        hanger(p, w.at(.4, 1.75, .30), w.at(w.long - .2, 1.75, .30), seed)
    else:
        rack(w, .42, w.long - .30, kind, seed + 3)
    z = zs[1] - .55 if side == "N" else zs[0] + .55
    x = (b - .55 if seed % 2 == 0 else a + .55)
    counter(p, x - .42, z - .42, x + .42, z + .42, "wood_lt", "glass_lt")
    if kind == "packs":
        rng = random.Random(seed)
        for k in range(5):
            u = .5 + k * .62
            pack(p, back.at(u, 2.12, .16), back.u, rng.choice(GOODS["packs"][0]), .42)


# Rooms along the streets: their rectangle on the plan, and the openings of their fronts
# as (side, from, to, low, high) with the heights over the pavement.
OPEN = {
    "drogueria": ((-16.7, -15.6, -8.25, -6.8), 3.3, [("E", -10.7, -9.5, 0, 2.25), ("E", -14.9, -11.5, .6, 2.45)]),
    "morrales": ((-3.75, -37.7, 5.2, -28.8), 3.3, [("W", -31.4, -30.2, 0, 2.25), ("W", -36.4, -32.2, .5, 2.45), ("E", -33.2, -32.1, 0, 2.2)]),
    "ferreteria": ((-1.75, 13.2, 8.3, 21.8), 3.3, [("W", 16.8, 18.2, 0, 2.3), ("W", 13.7, 16.2, .5, 2.45), ("W", 18.8, 21.4, .5, 2.45), ("E", 17.6, 18.8, 0, 2.2)]),
    "bodega": ((8.5, 15.6, 18.75, 20.9), 3.0, [("W", 17.6, 18.8, 0, 2.2), ("E", 18.7, 19.8, 0, 2.2)]),
    "corrientazo": ((26.6, -37.7, 35.75, -28.6), 3.3, [("E", -32.3, -31.1, 0, 2.25), ("E", -36.9, -33.0, .7, 2.45), ("W", -35.4, -34.2, 0, 2.2), ("W", -33.4, -31.2, 1.0, 1.9)]),
    "cocina": ((20.4, -37.7, 26.4, -30.4), 3.0, [("E", -35.4, -34.2, 0, 2.2), ("E", -33.4, -31.2, 1.0, 1.9), ("N", 21.6, 22.8, 0, 2.2)]),
}
STREETWARDS = {                  # how much wall there is between a room and what is beyond it
    "drogueria": .25, "morrales": .25, "ferreteria": .25, "bodega": .25, "corrientazo": .25, "cocina": .3,
}


def drugstore(back=()):
    """`back`: a door in its west wall, behind the counter, to a room of its own."""
    p, (box, tall, holes) = Part(), OPEN["drogueria"]
    holes = [*holes, *back]
    w = room(p, *box, tall, "plate", "zocalo_green", ("canvas", "aguamarina"), "wall_white", holes, .25, step=.6)
    x0, z0, x1, z1 = box
    rack(w["W"], .3, 4.2, "medicine", 1, (.30, .70, 1.10, 1.50, 1.90))
    rack(w["W"], 5.7 if back else 4.5, w["W"].long - .3, "medicine", 2, (.30, .70, 1.10, 1.50, 1.90), .5)
    rack(w["N"], .5, w["N"].long - 3.6, "medicine", 3, (.30, .70, 1.10, 1.50, 1.90))
    rack(w["S"], .6, 4.0, "boxes", 4, (.40, .90, 1.40, 1.90), .55)
    rack(w["S"], 4.4, w["S"].long - .5, "medicine", 5, (.30, .70, 1.10, 1.50, 1.90), .5)
    counter(p, x0 + 1.75, z0 + 1.6, x0 + 2.45, z1 - 2.0, "plate", "aguamarina")
    counter(p, x0 + 2.45, z0 + 1.6, x0 + 5.0, z0 + 2.3, "plate", "aguamarina")
    till(p, x0 + 2.1, z0 + 3.3, 90)
    # An island of shelves, a scale, chairs for those who waited.
    for s in (1, -1):
        f = Front(p, (x0 + 4.2, z0 + 5.6 + .02 * s), (x0 + 6.8, z0 + 5.6 + .02 * s)) if s > 0 else Front(p, (x0 + 6.8, z0 + 5.6 - .02), (x0 + 4.2, z0 + 5.6 - .02))
        f.a.z = KERB
        rack(f, 0, 2.6, "medicine", 6 + s, (.25, .62, .99), .45, .28, "plate", "aguamarina")
    p.box((.4, .5, 1.5), (x1 - .5, -(z1 - .5), KERB + .75), "bus_grey", .03)
    p.box((.36, .06, .3), (x1 - .5, -(z1 - .72), KERB + 1.6), "zocalo_green", .02)
    w["N"].board("SALUD", w["N"].long - 3.3, w["N"].long - .3, 2.15, 2.85, "zocalo_green", "plate", .06)
    return p


def backpacks():
    p, (box, tall, holes) = Part(), OPEN["morrales"]
    w = room(p, *box, tall, "canvas", "orange", ("stone_lt", "slab_b"), "wall_white_dk", holes, .25, step=.9)
    x0, z0, x1, z1 = box
    rack(w["E"], .4, 4.2, "packs", 11, (.25, .95, 1.65), .55, .42)
    rack(w["E"], 5.8, w["E"].long - .4, "packs", 12, (.25, .95, 1.65), .5, .42)
    rack(w["S"], .5, 4.4, "packs", 13, (.25, .95, 1.65), .55, .42)
    rng = random.Random(4)
    for wall, a, b in ((w["S"], 4.9, 8.6), (w["N"], .4, 6.0)):                  # those that hang on hooks
        for v in (1.25, 1.95):
            for k in range(int((b - a) / .62)):
                if rng.random() < .62:
                    pack(p, wall.at(a + .3 + k * .62, v, .15), wall.u, rng.choice(GOODS["packs"][0]), .44)
                else:
                    wall.slab(a + .28 + k * .62, a + .32 + k * .62, v + .44, v + .48, "iron", .12)
    counter(p, x0 + 3.4, z0 + 5.2, x0 + 6.0, z0 + 5.9, "wood_lt", "stone_lt")
    till(p, x0 + 5.5, z0 + 5.55, 0)
    for k, (dx, dz) in enumerate(((4.2, 2.6), (6.0, 2.8), (5.1, 3.2))):           # a heap on a low table
        pack(p, V((x0 + dx, -(z0 + dz), KERB + .42)), V((math.cos(k), math.sin(k), 0)), ("wall_blue", "knit", "ink")[k], .42)
    p.box((3.0, 1.2, .42), (x0 + 5.1, -(z0 + 2.9), KERB + .21), "plank", .02)
    w["E"].board("PARA EL COLEGIO", 1.2, w["E"].long - 1.2, 2.48, 3.1, "wall_blue", "yellow_lt", .06)
    return p


def hardware():
    p, (box, tall, holes) = Part(), OPEN["ferreteria"]
    w = room(p, *box, tall, "wall_white", "zocalo_grey", ("slab_b", "slab_a"), "wall_white_dk", holes, .2, step=.9)
    x0, z0, x1, z1 = box
    rack(w["N"], .4, 4.6, "tools", 21, full=.55)
    rack(w["N"], 5.0, w["N"].long - .4, "radios", 22, full=.55)
    rack(w["S"], .4, 4.6, "radios", 23, (.35, .95, 1.55), .5, .42)
    rack(w["S"], 5.0, w["S"].long - .4, "tools", 24, full=.55)
    counter(p, x0 + 6.9, z0 + .9, x0 + 7.6, z0 + 3.7, "zocalo_grey", "stone_lt")
    counter(p, x0 + 6.9, z0 + 6.2, x0 + 7.6, z0 + 7.7, "zocalo_grey", "stone_lt")
    till(p, x0 + 7.25, z0 + 1.4, 90)
    # Shelves back to back in the middle, a board with tools, coils of cable, buckets.
    for x in (x0 + 2.9, x0 + 4.9):
        for s in (1, -1):
            f = Front(p, (x + .02 * s, z0 + 2.6), (x + .02 * s, z0 + 5.6)) if s < 0 else Front(p, (x + .02, z0 + 5.6), (x + .02, z0 + 2.6))
            f.a.z = KERB
            rack(f, 0, 3.0, "tools" if s > 0 else "radios", int(x * 3) + s, (.25, .66, 1.07), .5, .30, "steel_dk", "zocalo_grey")
    east = w["E"]
    east.slab(.3, 3.9, 1.25, 2.75, "plank", .04)
    rng = random.Random(8)
    for k in range(9):
        for v in (1.45, 2.1):
            if rng.random() < .6:
                u, c = .55 + k * .37, rng.choice(("bus_red", "yellow", "orange", "wood"))
                east.slab(u - .025, u + .025, v, v + .34, c, .09, .045)
                east.slab(u - .08, u + .08, v + .32, v + .42, "steel", .10, .045)
    east.board("CABLES", 5.9, 8.3, 2.35, 3.0, "yellow", "ink", .06)
    for k in range(3):
        p.lathe([(.26, 0), (.26, .06), (.13, .06), (.13, .30), (.26, .30), (.26, .36), (0, .36)], 9, (x0 + 5.6 + .62 * k, -(z1 - .85), KERB), ("bus_red", "wall_blue", "yellow")[k])
    # The storeroom.
    box, tall, holes = OPEN["bodega"]
    w = room(p, *box, tall, "wall_white_dk", "stone", ("stone", "stone_dk"), "wall_white_dk", [h if h[0] != "W" else (*h,) for h in holes], .25, step=1.0)
    x0, z0, x1, z1 = box
    rack(w["N"], .3, w["N"].long - .3, "boxes", 31, (.45, 1.05, 1.65), .7, .5, "steel_dk", "stone")
    rack(w["S"], 1.8, w["S"].long - .3, "boxes", 32, (.45, 1.05, 1.65), .7, .5, "steel_dk", "stone")
    for k, (x, z, s) in enumerate(((x0 + 2.3, z1 - 1.1, .6), (x0 + 3.0, z1 - .9, .5), (x0 + 2.6, z1 - 1.0, .45))):
        p.box((s, s, s * .8), (x, -z, KERB + s * .4 + (.48 if k == 2 else 0)), "card", .02, turn=Z(k * 17))
    return p


def eatery():
    """The corrientazo: a dining room, a hatch, and the kitchen with a door to Calle 16."""
    p, (box, tall, holes) = Part(), OPEN["corrientazo"]
    w = room(p, *box, tall, "wall_white", "zocalo_red", ("canvas", "tile_a"), "wall_white", holes, .1, step=.6)
    x0, z0, x1, z1 = box
    east = w["E"]
    n = w["N"]
    n.slab(1.2, 6.6, 1.35, 2.75, "ink", .05, 0, .01)                      # the menu
    n.slab(1.1, 6.7, 1.25, 1.35, "wood", .07)
    n.slab(1.1, 6.7, 2.75, 2.85, "wood", .07)
    n.words("CORRIENTE 12", 3.9, 2.42, .42, "yellow_lt", .056)
    n.words("SOPA Y SECO", 3.9, 1.72, .36, "plate", .056)
    s = w["S"]
    for k, (u, c, d) in enumerate(((2.0, "hill_a", "wall_blue"), (4.6, "yellow", "cart_green"), (7.2, "wall_blue_dk", "arepa"))):   # landscapes
        s.slab(u - .7, u + .7, 1.4, 2.4, "wood", .05, 0, .01)
        s.panel(u - .62, u + .62, 1.48, 2.32, d, .052)
        s.panel(u - .62, u + .62, 1.48, 1.85, c, .054)
    west = w["W"]
    west.slab(*sorted((west.to(-33.4 - .15), west.to(-31.2 + .15))), .86, 1.0, "stone_lt", .28, -.1, .01)                       # the hatch
    # The kitchen.
    box, tall, holes = OPEN["cocina"]
    w = room(p, *box, tall, "plate", "wall_blue", ("canvas", "stone_lt"), "wall_white_dk", holes, .1, step=.5)
    x0, z0, x1, z1 = box
    counter(p, x0 + 2.4, z1 - .75, x1 - .3, z1 - .05, "steel_dk", "steel", .92)
    p.box((1.5, .7, .9), (x0 + 1.4, -(z1 - .42), KERB + .45), "steel", .02)
    for x in (x0 + 1.05, x0 + 1.75):
        p.lathe([(.20, .92), (.20, .95), (.10, .95)], 8, (x, -(z1 - .42), KERB), "ink")
    p.lathe([(.26, .95), (.28, 1.35), (.24, 1.35), (.22, 1.10), (0, 1.10)], 10, (x0 + 1.05, -(z1 - .42), KERB), "steel")
    rack(w["W"], 1.2, 5.2, "food", 41, (.35, .80, 1.25, 1.70), .5, .36, "steel_dk", "wall_blue")
    p.box((.85, .8, 1.75), (x0 + 3.9, -(z0 + .5), KERB + .875), "plate", .04)
    p.box((.80, .02, 1.65), (x0 + 3.9, -(z0 + .915), KERB + .875), "bus_grey", .01)
    p.box((1.1, 1.6, .06), (x0 + 3.3, -(z0 + 3.7), KERB + .85), "steel", .01)
    for dx in (-.48, .48):
        for dz in (-.7, .7):
            p.box((.05, .05, .82), (x0 + 3.3 + dx, -(z0 + 3.7 + dz), KERB + .41), "steel_dk")
    return p


def table(cloth="zocalo_red"):
    p = Part()
    p.box((1.1, .75, .04), (0, 0, .73), cloth, .008)
    p.box((1.0, .65, .03), (0, 0, .695), "wood", 0)
    for x in (-.47, .47):
        for y in (-.29, .29):
            p.box((.045, .045, .69), (x, y, .345), "iron_lt")
    p.lathe([(.05, .75), (.045, .90), (.02, .94)], 7, (.32, .18, 0), "bus_red")
    p.lathe([(.05, .75), (.045, .90), (.02, .94)], 7, (.44, .14, 0), "yellow")
    return p


def mannequin(shirt="wall_blue", seed=1):
    p = Part()
    p.lathe([(.20, 0), (.20, .03), (.02, .05), (.02, .8)], 8, color="iron")
    p.loft([[(x * k, y * k * .62, z) for x, y in ((-.17, -.17), (.17, -.17), (.17, .17), (-.17, .17))] for k, z in ((.85, .8), (.72, 1.02), (1.0, 1.3), (1.05, 1.42), (.35, 1.5))], shirt)
    p.lathe([(.05, 1.48), (.10, 1.58), (.10, 1.70), (.04, 1.78)], 7, color="canvas")
    for s in (-1, 1):
        bar(p, (s * .18, 0, 1.40), (s * .24, .02, 1.02), .045, shirt)
    return p


# -- things of the street -----------------------------------------------------------------------------
def planter_box():
    p = Part()
    p.box((2.2, .8, .5), (0, 0, .25), "stone_lt", .04)
    p.box((1.95, .55, .02), (0, 0, .505), "wood_dk")
    rng = random.Random(3)
    for k in range(9):
        calle.tuft(p, (-.85 + .21 * k, rng.uniform(-.15, .15), .5), rng.uniform(.25, .42), rng, 5)
    return p


def pedestal():
    """Somebody stood here. Only his boots are left."""
    p = Part()
    p.box((2.6, 2.6, .30), (0, 0, .15), "stone", .03)
    p.box((1.5, 1.5, 1.7), (0, 0, 1.15), "stone_lt", .04, taper=(.92, .92))
    p.box((1.7, 1.7, .16), (0, 0, 2.05), "stone", .03)
    for x in (-.2, .2):
        p.box((.20, .42, .12), (x, -.05, 2.19), "green_wood_lt", .03)
        p.box((.18, .20, .42), (x, .06, 2.42), "green_wood_lt", .03, taper=(.9, .9))
    return p


def fence_panel(long=2.2):
    """One of the crowd fences of the police, on its two feet."""
    p = Part()
    for z in (.22, 1.08):
        bar(p, (-long / 2, 0, z), (long / 2, 0, z), .022, "steel")
    for x in (-long / 2, long / 2):
        bar(p, (x, 0, .0), (x, 0, 1.1), .022, "steel")
        bar(p, (x * .8, -.3, .02), (x * .8, .3, .02), .022, "steel_dk")
    for k in range(1, 12):
        x = -long / 2 + long * k / 12
        bar(p, (x, 0, .22), (x, 0, 1.08), .011, "steel")
    p.box((1.1, .02, .34), (0, -.03, .78), "yellow", .0)
    kit.text(p, "PARE", .22, kit.frame((0, -.045, .78), (1, 0, 0), (0, 0, 1)), "ink", weight=1.4)
    return p


def rubble(seed=1, wide=4.0, deep=2.4, tall=1.5):
    """Bricks and slabs of a front that came down."""
    p, rng = Part(), random.Random(seed)
    p.lathe([(1.0, 0), (.72, .45), (.35, .85), (.12, 1.0)], 9, color="stone_dk", colors=["cobble_d", "stone", "cobble_b"])
    for v in p.bm.verts:
        v.co = V((v.co.x * wide / 2 * rng.uniform(.85, 1.1), v.co.y * deep / 2 * rng.uniform(.85, 1.1), v.co.z * tall * rng.uniform(.8, 1.0)))
    for k in range(26):
        a, d = rng.uniform(0, math.tau), rng.uniform(.2, 1.08)
        x, y = wide / 2 * d * math.cos(a), deep / 2 * d * math.sin(a)
        size = (rng.uniform(.2, .7), rng.uniform(.15, .4), rng.uniform(.08, .22))
        p.box(size, (x, y, max(.06, tall * (1 - d) * .95 + .05)), rng.choice(("tile_b", "tile_a", "stone_lt", "stone", "wall_white_dk", "tile_d")), .01,
              turn=Matrix.Rotation(rng.uniform(-.5, .5), 3, "X") @ Matrix.Rotation(rng.uniform(0, 3), 3, "Z"))
    for k in range(3):
        bar(p, (rng.uniform(-1, 1), rng.uniform(-.5, .5), tall * .5), (rng.uniform(-1.6, 1.6), rng.uniform(-.8, .8), tall * rng.uniform(1.0, 1.5)), .02, "adobe_dk")
    return p


PIECES = {
    "passage": passage, "drugstore": drugstore, "backpacks": backpacks, "hardware": hardware, "eatery": eatery, "table": table, "mannequin": mannequin,
    "sculpture": sculpture, "pew": pew, "candles": candles, "confessional": confessional, "pedestal": pedestal, "fence": fence_panel, "rubble": rubble, "planter": planter_box,
    "rug_toys": lambda: rug(1, "toys"), "rug_shoes": lambda: rug(2, "shoes"), "rug_packs": lambda: rug(3, "packs"),
    "stall_cloth": lambda: stall(1, "MEDIAS", "wall_blue", "yellow_lt", "cloth"), "stall_toys": lambda: stall(2, "TODO A 2", "bus_red", "plate", "toys"),
    "line_sign": lambda: line_sign("JEANS", 4.0, "wall_blue_dk", "yellow_lt"), "station": station,
    "stairs_1": lambda: Stairs(6.18, (4.85, 6.0), (6.1, 7.25), (5.19, 6.19)).build(),
}


def look(folder, names):
    kit.stage()
    import bpy
    for name in names or PIECES:
        obj = PIECES[name]().finish(name)
        points = [obj.matrix_world @ V(c) for c in obj.bound_box]
        low, high = V([min(p[k] for p in points) for k in range(3)]), V([max(p[k] for p in points) for k in range(3)])
        middle, size = (low + high) / 2, (high - low).length
        kit.shoot(os.path.join(folder, f"{name}.png"), middle + V((.55, -1, .38)) * size * 1.25, middle, 50, size=(800, 500), samples=12)
        kit.stats([obj])
        bpy.data.objects.remove(obj)


if __name__ == "__main__":
    kit.reset()
    letters()
    kit.materials()
    words = kit.args()
    if words and words[0] == "look":
        look(words[1], words[2:])
