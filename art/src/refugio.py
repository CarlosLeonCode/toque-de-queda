"""The refuge inside the mall of Hayuelos: rooms of a real mall, and what people made of them.

A service door under the mall, a room where everybody is inspected, a ramp, and then a hall
ten metres wide and sixty long under a skylight, with shops on both sides that are bedrooms,
a store, an infirmary. Everything is in metres of the plan of the zone, x to the south-east
and z to the south-west, as in ayuelos_mall.py; parts are built where they stand.
"""

import math
import random

import ayuelos
import kit
from ayuelos import V, Wall, bar, kit_wide, tiles
from ayuelos_mall import TERRACE, dip, lid
from kit import GLOW, Matrix, Part

DOOR = 124.0                     # the middle of the way in
FRONT = 99.6                     # and the wall of the garage that it is in
LOW, HIGH = dip(DOOR), .15       # the floor of the inspection, and that of the mall
WEST, EAST = 111.0, 137.2        # the outer sides of the shops
A, B = 119.0, 129.0              # the two fronts of the hall
CHECK = (117.0, 89.0, 131.0, 99.4)       # x0, z0, x1, z1 of the inspection
RAMP = (121.0, 78.0, 127.0, 89.0)
END, FOOT = 18.0, 78.0           # the hall, from its barricade to the ramp
COURT = (30.0, 49.0)             # the food court, over the whole width
SHOPS = [(68.0, 78.0), (58.0, 68.0), (49.0, 58.0), (18.0, 30.0)]
CEIL, SLAB, TOP = 3.9, 4.35, 9.2  # of a shop, of the gallery, of the hall
LIGHT = (121.0, 19.0, 127.0, 75.0)       # the skylight
ROOF = 12.45
CELL = (127.6, 89.1, 131.0, 93.4)        # where whoever had a fever waited
HIDE = (134.3, 68.1, 137.2, 72.0)        # the closet behind the store
MOUTH = 5.2                      # how wide a shop is open to the hall


class Side:
    """One wall of a room, seen from inside it, with everything along it told in metres of
    the plan. n: the wall at a z that looks south, and so on."""

    def __init__(self, part, side, at, lo, hi, base):
        ends = {"n": ((lo, -at), (hi, -at)), "s": ((hi, -at), (lo, -at)), "w": ((at, -hi), (at, -lo)), "e": ((at, -lo), (at, -hi))}[side]
        self.wall, self.side, self.lo, self.hi = Wall(part, *ends, base), side, lo, hi
        self.back = side in "sw"

    def u(self, p):
        return self.hi - p if self.back else p - self.lo

    def span(self, a, b):
        return sorted((self.u(a), self.u(b)))

    def panel(self, a, b, v0, v1, color, out=0.0):
        self.wall.panel(*self.span(a, b), v0, v1, color, out)

    def slab(self, a, b, v0, v1, color, out=.06, back=-.02, chamfer=0.0, slot=0):
        self.wall.slab(*self.span(a, b), v0, v1, color, out, back, chamfer, slot)

    def words(self, text, p, v, height, color="ink", out=.03, weight=1.35, wide=None):
        self.wall.words(text, self.u(p), v, min(height, wide / kit_wide(text, 1)) if wide else height, color, out, weight)

    def fill(self, tall, color, gaps=(), dado=None, line=None):
        """The wall itself, around its gaps (from, to, how high)."""
        def strip(a, b, v0, v1):
            if b - a < .01 or v1 - v0 < .01:
                return
            if dado and v0 < 1.1:
                self.panel(a, b, v0, min(v1, 1.1), dado)
                v0 = 1.1
            if v1 > v0:
                self.panel(a, b, v0, v1, color)
        at = self.lo
        for a, b, high in sorted(gaps):
            strip(at, a, 0, tall)
            strip(a, b, high, tall)
            at = b
        strip(at, self.hi, 0, tall)
        if line:
            for a, b in self.free(gaps):
                self.slab(a, b, 1.08, 1.14, line, .02)
                self.slab(a, b, 0, .10, "stone_dk", .015)

    def free(self, gaps):
        at, out = self.lo, []
        for a, b, _ in sorted(gaps):
            out.append((at, a))
            at = b
        return [(a, b) for a, b in (*out, (at, self.hi)) if b - a > .05]


def frame(part, side, at, a, b, base, top, color="bus_grey", deep=.24, wide=.12):
    """The lining of a gap in a wall that runs along x (n, s) or along z (w, e)."""
    along = side in "ns"
    def post(p, w, v0, v1):
        size = (w, deep, v1 - v0) if along else (deep, w, v1 - v0)
        part.box(size, ((p, -at) if along else (at, -p)) + (base + (v0 + v1) / 2,), color)
    post(a - wide / 2 + .02, wide, 0, top)
    post(b + wide / 2 - .02, wide, 0, top)
    post((a + b) / 2, b - a + 2 * wide - .04, top, top + wide)


def room(part, x0, z0, x1, z1, base, tall, color, dado=None, line=None, gaps=None, ceiling="wall_white_dk"):
    """Four walls seen from inside, and a ceiling. Returns its sides by name."""
    gaps, out = gaps or {}, {}
    for side, at, lo, hi in (("n", z0, x0, x1), ("s", z1, x0, x1), ("w", x0, z0, z1), ("e", x1, z0, z1)):
        wall = out[side] = Side(part, side, at, lo, hi, base)
        if gaps.get(side) != "open":
            wall.fill(tall, color, gaps.get(side, ()), dado, line)
    if ceiling:
        lid(part, x0, z0, x1, z1, base + tall, ceiling, True)
    return out


def board(wall, p, v, wide, tall, lines, color="card", ink="ink", size=.2, head=None):
    """A sheet with writing on it, its middle at (p, v). `head`: the colour of its first line."""
    wall.slab(p - wide / 2, p + wide / 2, v - tall / 2, v + tall / 2, color, .045, 0, .008)
    step = tall * .88 / len(lines)
    for k, line in enumerate(lines):
        wall.words(line, p, v + tall * .44 - (k + .5) * step, min(size, step * .66), head if head and k == 0 else ink, .05, 1.35, wide * .88)


def lantern(part, x, z, y):
    """A camping lantern on a hook or a table: it runs on a battery."""
    part.lathe([(.075, 0), (.075, .04)], 6, (x, -z, y), "iron")
    part.lathe([(.055, .04), (.055, .17)], 6, (x, -z, y), "lamp", slot=GLOW)
    part.lathe([(.08, .17), (.03, .22)], 6, (x, -z, y), "iron")


# -- the shell ------------------------------------------------------------------------------
def way_in():
    """The room where everybody is inspected, the cell beside it, and the ramp up to the mall."""
    part = Part()
    x0, z0, x1, z1 = CHECK
    tall = 2.35 - LOW
    floor = lambda u, v, i, j: ("slab_c", "slab_a", "slab_c", "slab_b")[(i * 3 + j * 5) % 4]
    tiles(part, x0, -z1 - .2, x1, -z0, LOW, 1.0, floor)
    gate = (DOOR - 1.45, DOOR + 1.45, 2.36)
    way = (RAMP[0], RAMP[2], 2.9)
    walls = room(part, x0, z0, x1, z1, LOW, tall, "wall_white_dk", "blue_wood", "plate", dict(s=[gate], n=[way]))
    for s in (-1, 1):                                          # the thickness of the wall at the door
        x = DOOR + s * 1.45
        side = Side(part, "e" if s > 0 else "w", x, z1, FRONT, LOW)
        side.panel(z1, FRONT, 0, 2.36, "stone_dk")
    lid(part, DOOR - 1.45, z1, DOOR + 1.45, FRONT, LOW + 2.36, "stone_dk", True)
    for x in (119.4, 124, 128.6):                                # beams and pipes of a basement
        part.box((.35, z1 - z0, .30), (x, -(z0 + z1) / 2, 2.20), "stone")
    bar(part, (x0 + .25, -z0, 2.1), (x0 + .25, -z1, 2.1), .07, "bus_red_dk")
    bar(part, (x1 - .25, -z0, 2.0), (x1 - .25, -z1, 2.0), .05, "steel_dk")
    # What is painted on the floor: a line to wait behind, two feet, an arrow.
    y = LOW + .012
    part.face([(121.4, -97.0, y), (126.6, -97.0, y), (126.6, -96.82, y), (121.4, -96.82, y)], "yellow")
    for s in (-1, 1):
        part.face([(DOOR + s * .16 - .05, -97.6, y), (DOOR + s * .16 + .05, -97.6, y), (DOOR + s * .18 + .06, -97.28, y), (DOOR + s * .18 - .06, -97.28, y)], "yellow")
    kit.text(part, "ESPERE AQUI", .34, kit.frame((DOOR, -98.1, y), (1, 0, 0), (0, 1, 0)), "yellow", weight=1.4)
    # Its boards.
    board(walls["w"], 95.6, 1.95, 3.4, 1.75, ("REGLAS DEL REFUGIO", "1 CERO INFECTADOS", "2 TODOS PASAN REVISION", "3 LO QUE ENTRA SE ANOTA", "4 DE NOCHE NADIE SALE"), "plate", "ink", .23, "blood")
    walls["n"].words("REVISION", 118.9, 2.35, .30, "blue_wood", .02, 1.5)
    walls["n"].words("CUARENTENA", 129.3, 2.55, .24, "blood", .02, 1.5, 2.6)
    walls["e"].slab(95.4, 97.6, 1.45, 2.35, "card", .04, 0, .008)
    for k, line in enumerate(("CON FIEBRE", "TRES DIAS", "EN CUARENTENA")):
        walls["e"].words(line, 96.5, 2.16 - k * .26, .16, "ink", .045, 1.35, 1.9)
    # The cell: a wall of mesh with a door in it.
    a0, b0, a1, b1 = CELL
    for x in (a0,):
        for k in range(round((b1 - b0) / .16)):
            z = b0 + .1 + k * .16
            if not 91.1 < z < 92.05:
                bar(part, (x, -z, LOW), (x, -z, LOW + 2.4), .014, "steel_dk")
        for v in (.06, 1.2, 2.4):
            for p, q in ((b0, 91.1), (92.05, b1)):
                bar(part, (x, -p, LOW + v), (x, -q, LOW + v), .03, "steel_dk")
        bar(part, (x, -91.1, LOW + 2.1), (x, -92.05, LOW + 2.1), .03, "steel_dk")
    for k in range(round((a1 - a0) / .16)):
        bar(part, (a0 + k * .16, -b1, LOW), (a0 + k * .16, -b1, LOW + 2.4), .014, "steel_dk")
    for v in (.06, 1.2, 2.4):
        bar(part, (a0, -b1, LOW + v), (a1, -b1, LOW + v), .03, "steel_dk")
    # The ramp: a service corridor of the mall.
    r0, s0, r1, s1 = RAMP
    count = 11
    for k in range(count):
        za, zb = s1 - (s1 - s0) * k / count, s1 - (s1 - s0) * (k + 1) / count
        ya, yb = LOW + (HIGH - LOW) * k / count, LOW + (HIGH - LOW) * (k + 1) / count
        for i in range(6):
            part.face([(r0 + i, -za, ya), (r0 + i + 1, -za, ya), (r0 + i + 1, -zb, yb), (r0 + i, -zb, yb)], ("stone", "stone_lt", "stone")[(i + k) % 3])
        if k % 3 == 1:                                           # an arrow up
            m = [(-.5, 0), (0, .45), (.5, 0), (.5, .22), (0, .67), (-.5, .22)]
            up = lambda dz: ya + (yb - ya) * dz / (za - zb) + .014
            for ring in ([m[0], m[1], m[4], m[5]], [m[1], m[2], m[3], m[4]]):
                part.face([(DOOR + x, -za + d, up(d)) for x, d in ring], "yellow")
    for side, x in (("w", r0), ("e", r1)):
        wall = Side(part, side, x, s0, s1, LOW)
        wall.fill(HIGH + 3.35 - LOW, "wall_white_dk", (), "blue_wood")
        for a, b in ((s1, s0),):
            bar(part, (x + (.09 if side == "w" else -.09), -a, LOW + .95), (x + (.09 if side == "w" else -.09), -b, HIGH + .95), .03, "yellow_dk")
        if side == "w":
            wall.words("CENTRO COMERCIAL HAYUELOS", 83.4, 2.55, .26, "blue_wood", .02, 1.4)
            wall.words("SOLO PERSONAL", 83.4, 2.12, .18, "blue_wood", .02, 1.3)
        else:
            board(wall, 83.5, 2.35, 3.0, 1.0, ("DIAS SIN INFECTADOS", "19"), "plate", "ink", .36, "blue_wood")
    lid(part, r0, s0, r1, s1, HIGH + 3.35, "stone", True)
    return part


def shop_colours(n):
    return [("arepa", "cover", "wood_lt"), ("arepa", "zocalo_green", "plate"), ("wall_ochre", "zocalo_red", "plate"), ("wall_white", "blue_wood_lt", "plate")][n % 4]


def shops():
    """The rooms on both sides of the hall, but for the food court. A storefront each: brick
    piers, a band for the name, and its shutter half way up."""
    part = Part()
    names = {
        (0, "w"): ("CELULARES", "wall_blue"), (0, "e"): ("BODEGA 3", "seat_dk"), (1, "w"): ("ZAPATOS", "zocalo_red"), (1, "e"): ("HOGAR", "green_wood"),
        (2, "w"): ("JUGUETES", "orange"), (2, "e"): ("LAVASECO", "blue_wood"), (3, "w"): ("OPTICA", "blue_wood_lt"), (3, "e"): ("MUSICA", "zocalo_red"),
    }
    floors = (("plank", "plank_lt", "plank_dk"), ("slab_c", "slab_a"), ("wall_white_dk", "canvas"), ("plate", "bus_grey"))
    out = {}
    for n, (z0, z1) in enumerate(SHOPS):
        for side in "we":
            x0, x1 = (WEST, A) if side == "w" else (B, EAST)
            color, dado, line = shop_colours(n + (side == "e"))
            tones = floors[(n + (side == "e") * 2) % 4]
            tiles(part, x0, -z1, x1, -z0, HIGH, 1.0, lambda u, v, i, j: tones[(i + j) % len(tones)])
            mid, inner = (z0 + z1) / 2, "e" if side == "w" else "w"
            half = .55 if (n, side) == (0, "e") else MOUTH / 2           # the store has a door, not a mouth
            high = 2.12 if half < 1 else 2.95
            gap = [(mid - half, mid + half, high)]
            walls = room(part, x0, z0 + .1, x1, z1 - .1, HIGH, CEIL - HIGH, color, dado, line, {inner: gap})
            out[n, side] = walls
            # Its front to the hall.
            front = Side(part, "w" if side == "e" else "e", B if side == "e" else A, z0, z1, HIGH)
            front.fill(SLAB - HIGH, "bus_grey", gap, "brick")
            words, tone = names[n, side]
            front.slab(z0 + .5, z1 - .5, 3.08, 3.86, tone, .16, 0, .02)
            front.words(words, mid, 3.47, .44, "plate", .19, 1.5, z1 - z0 - 2)
            frame(part, side, (A - .1) if side == "w" else (B + .1), mid - half, mid + half, HIGH, high, "iron_lt")
            if half > 1:
                front.slab(mid - half, mid + half, high - .42, high + .06, "steel", -.06, -.16, .01)      # the shutter, nearly up
                front.slab(mid - half, mid + half, high - .47, high - .42, "steel_dk", -.04, -.18)
            for z in (z0, z1):                                    # piers between the shops
                front.slab(z - .28 if z == z1 else z, z if z == z1 else z + .28, 0, SLAB - HIGH, "brick", .12, 0)
                front.slab(z - .30 if z == z1 else z, z if z == z1 else z + .30, 0, .30, "stone_dk", .14, 0)
    return part, out


def hall():
    """The floor of the hall, the food court, the gallery over the shops and the skylight."""
    part = Part()
    z0, z1 = COURT
    def paving(u, v, i, j):                                       # pale squares, a dark line along both sides, worn in the middle
        if i in (1, 8):
            return "brick_b"
        if (i + j) % 7 == 0:
            return "stone_lt"
        return ("wall_white_dk", "canvas", "wall_white_dk")[(i * 2 + j) % 3]
    tiles(part, A, -FOOT, B, -END, HIGH, 1.0, paving)
    for x0, x1 in ((WEST, A), (B, EAST)):
        tiles(part, x0, -z1, x1, -z0, HIGH, 1.0, lambda u, v, i, j: ("brick_b", "wall_white_dk", "stone_lt")[(i + j * 2) % 3])
    # The food court goes to the outer walls, under the gallery.
    for side, x0, x1 in (("w", WEST, A), ("e", B, EAST)):
        back = Side(part, side, x0 if side == "w" else x1, z0, z1, HIGH)
        back.fill(CEIL - HIGH, "arepa", (), "zocalo_red" if side == "w" else "zocalo_green", "plate")
        for end, z in (("n", z0 + .1), ("s", z1 - .1)):
            Side(part, end, z, x0, x1, HIGH).fill(CEIL - HIGH, "arepa", (), "cover")
        lid(part, x0, z0, x1, z1, CEIL, "wall_white_dk", True)
        for z in (z0 + 6.3, z0 + 12.7):                          # its pillars
            x = A if side == "w" else B
            part.box((.5, .5, SLAB - HIGH), (x, -z, (SLAB + HIGH) / 2), "stone_lt", .04)
            part.box((.54, .54, 1.0), (x, -z, HIGH + .5), "brick", .03)
        edge = Side(part, "w" if side == "e" else "e", B if side == "e" else A, z0, z1, HIGH)
        edge.panel(z0, z1, CEIL - HIGH, SLAB - HIGH, "stone_lt")
        edge.wall.panel(0, 0.01, 0, .01, "stone_lt")
    # The gallery: two metres of floor, a rail of glass, and shops that are shut.
    for side, rim, back in (("w", A, A - 2.2), ("e", B, B + 2.2)):
        x0, x1 = min(rim, back), max(rim, back)
        lid(part, x0, END, x1, FOOT, SLAB, "stone")
        face_ = Side(part, "w" if side == "e" else "e", rim, END, FOOT, HIGH)
        face_.slab(END, FOOT, SLAB - HIGH - .10, SLAB - HIGH + .16, "bus_grey", .06, -.10)
        far = Side(part, side, back, END, FOOT, SLAB)
        far.fill(TOP - SLAB, "wall_white_dk", (), None)
        tones = ("steel", "bus_grey", "steel_dk")
        for k in range(10):
            a, b = END + 6 * k + .6, END + 6 * (k + 1) - .6
            far.slab(a, b, 0, 2.9, tones[k % 3], .05)
            for v in (.7, 1.4, 2.1):
                far.panel(a, b, v, v + .05, "iron_lt", .06)
            far.slab(a, b, 3.0, 3.6, ("wall_blue_dk", "zocalo_red", "green_wood_dk", "seat_dk", "wood_dk")[(k * 3 + (side == "e")) % 5], .10)
        for k in range(21):
            z = END + (FOOT - END) * k / 20
            bar(part, (rim, -z, SLAB), (rim, -z, SLAB + 1.05), .025, "chrome_dk")
        bar(part, (rim, -END, SLAB + 1.07), (rim, -FOOT, SLAB + 1.07), .04, "chrome")
        for k in range(20):
            z = END + (FOOT - END) * k / 20
            if (k * 7 + (side == "e") * 3) % 9:                  # a pane is missing here and there
                w = Side(part, "w" if side == "e" else "e", rim, z + .08, z + 2.92, SLAB)
                w.wall.slab(0, w.wall.long, .12, .95, "glass_lt", .01, -.01, slot=1)
        lid(part, x0, END, x1, FOOT, TOP, "wall_white", True)
        for end, z in (("n", END), ("s", FOOT)):                  # where the gallery ends: a wall with a door that is shut
            stop = Side(part, end, z, x0, x1, SLAB)
            stop.fill(TOP - SLAB, "wall_white_dk", (), "brick")
            stop.slab(x0 + .55, x1 - .55, 0, 2.2, "bus_grey", .05)
            stop.slab(x0 + .55, x1 - .55, 1.0, 1.08, "steel_dk", .09)
    # The ceiling beside the skylight, its well, and the steel that carries the panes.
    a0, b0, a1, b1 = LIGHT
    for x0, x1, p, q in ((A, a0, END, FOOT), (a1, B, END, FOOT), (a0, a1, END, b0), (a0, a1, b1, FOOT)):
        lid(part, x0, p, x1, q, TOP, "wall_white", True)
    for side, at, lo, hi in (("n", b0, a0, a1), ("s", b1, a0, a1), ("w", a0, b0, b1), ("e", a1, b0, b1)):
        Side(part, side, at, lo, hi, TOP).fill(ROOF - TOP + .1, "plate")
    for k in range(20):
        z = b0 + (b1 - b0) * k / 19
        bar(part, (a0, -z, ROOF - .15), (a1, -z, ROOF - .15), .06 if k % 3 else .11, "plate")
    for x in (a0 + 2, a0 + 4):
        bar(part, (x, -b0, ROOF - .08), (x, -b1, ROOF - .08), .05, "plate")
    # Its panes: they keep the wind and the rain out. One sees them from below; two are gone.
    for i in range(3):
        p, q, gone = a0 + 2 * i, a0 + 2 * i + 2, {1: b0 + (b1 - b0) * 7 / 19, 2: b0 + (b1 - b0) * 14 / 19}.get(i)
        for lo, hi in ([(b0, b1)] if gone is None else [(b0, gone), (gone + (b1 - b0) / 19, b1)]):
            part.face([(p, -lo, ROOF - .12), (q, -lo, ROOF - .12), (q, -hi, ROOF - .12), (p, -hi, ROOF - .12)], "glass_lt", 1)
    # Both ends: the arch of the ramp, and what has been piled up where nobody has gone yet.
    south = Side(part, "s", FOOT, A, B, HIGH)
    south.fill(TOP - HIGH, "wall_white", [(RAMP[0], RAMP[2], 3.0)], "brick")
    south.slab(120.2, 127.8, 3.35, 4.25, "blue_wood", .12, 0, .02)
    south.words("SALIDA", DOOR, 3.80, .52, "plate", .15, 1.5)
    board(south, DOOR, 6.4, 7.4, 1.5, ("AQUI SEGUIMOS TODOS",), "canvas", "blue_wood_dk", .62)
    north = Side(part, "n", END, A, B, HIGH)
    north.fill(TOP - HIGH, "wall_white", (), "brick")
    north.wall.shutter(1.0, 9.0, 0, 3.4)
    north.wall.planks(1.2, 8.8, .5, 3.0, 7, .10)
    north.slab(121.0, 127.0, 3.75, 4.75, "yellow", .10, 0, .02)
    north.words("SECTOR SIN ASEGURAR", DOOR, 4.45, .34, "ink", .13, 1.5)
    north.words("NO PASAR", DOOR, 4.02, .30, "blood", .13, 1.5)
    # Four banners of the mall, from before.
    for k, (z, tone) in enumerate(((70, "clad"), (54, "orange"), (38, "wall_blue"), (24, "clad_lt"))):
        part.box((2.0, .04, 1.5), (DOOR, -z, 7.9), tone, .01)
        for s in (-1, 1):
            kit.text(part, ("TEMPORADA", "VUELVE", "JUGUETES", "GRACIAS")[k], .28, kit.frame((DOOR, -z - s * .026, 7.9), (s, 0, 0), (0, 0, 1)), "plate", weight=1.4)
            bar(part, (DOOR + s * .9, -z, 8.65), (DOOR + s * .9, -z, ROOF - .15), .012, "iron_lt")
    return part


def closet():
    """The partition of the closet at the back of the store. One finds its door behind a shelf."""
    part = Part()
    x0, z0, x1, z1 = HIDE
    tall = CEIL - HIGH
    gap = [(69.5, 70.4, 2.05)]
    Side(part, "e", x0 - .08, z0 - .1, z1 + .08, HIGH).fill(tall, "wall_white", gap)
    Side(part, "n", z1 + .08, x0 - .08, x1, HIGH).fill(tall, "wall_white")       # seen from the store, it looks south
    Side(part, "w", x0, z0, z1, HIGH).fill(tall, "wall_white_dk", gap)
    Side(part, "s", z1, x0, x1, HIGH).fill(tall, "wall_white_dk")
    for z in (69.5, 70.4):
        part.box((.12, .05, 2.05), (x0 - .04, -z, HIGH + 1.02), "wood_dk")
    part.box((.12, .95, .06), (x0 - .04, -69.95, HIGH + 2.06), "wood_dk")
    return part


# -- doors ------------------------------------------------------------------------------------
def steel_leaf(side):
    """Half of the way in: it turns round its hinge, with a slot to look through."""
    part, w = Part(), 1.26
    c = side * w / 2
    if side > 0:                                  # its bolts go over the other one: no crack to look through, and one aims at it
        for v in (.62, 1.84):
            part.box((.66, .03, .13), (w + .16, -.062, v), "steel_dk", .006)
            part.box((.16, .05, .20), (w + .30, -.070, v), "iron", .01)
    part.box((w - .02, .06, 2.30), (c, 0, 1.17), "green_wood", .01)
    for face_ in (-1, 1):
        part.box((w - .32, .02, .80), (c, face_ * .035, .66), "green_wood_dk", .006)
        part.box((w - .60, .02, .28), (c, face_ * .036, 1.58), "iron", .006)
        bar(part, (side * (w - .12), face_ * .09, .95), (side * (w - .12), face_ * .09, 1.35), .02, "chrome")
        for v in (.95, 1.35):
            bar(part, (side * (w - .12), 0, v), (side * (w - .12), face_ * .09, v), .014, "chrome")
        part.box((w - .04, .02, .07), (c, face_ * .036, 2.05), "steel_dk")
    return part


def plain_leaf(wide=.88, tall=2.02, color="wood_lt", dark="wood", words=None):
    part = Part()
    part.box((wide - .02, .045, tall), (wide / 2, 0, tall / 2 + .01), color, .008)
    for s in (-1, 1):
        part.box((wide * .66, .012, tall * .36), (wide / 2, s * .026, tall * .28), dark, .004)
        part.box((wide * .66, .012, tall * .30), (wide / 2, s * .026, tall * .72), dark, .004)
        part.box((.12, .05, .03), (wide - .11, s * .05, 1.0), "chrome", .008)
        if words:
            kit.text(part, words, min(.12, wide * .60 / kit_wide(words, 1)), kit.frame((wide / 2, s * .034, tall * .72), (-s, 0, 0), (0, 0, 1)), "plate", weight=1.4)
    return part


def mesh_leaf(wide=.92, tall=2.06):
    part = Part()
    for v in (.05, 1.1, tall - .04):
        part.box((wide - .02, .035, .05), (wide / 2, 0, v), "steel_dk")
    for k in range(7):
        part.box((.026, .026, tall), (.02 + (wide - .04) * k / 6, 0, tall / 2), "steel_dk")
    part.box((.10, .07, .12), (wide - .10, 0, 1.1), "iron", .01)
    return part


# -- what people made of it ----------------------------------------------------------------------
def curtain(wide, tall, color, dark, seed=1):
    """A blanket hung in folds from a line, for some privacy; along x, its middle at 0."""
    part, rng = Part(), random.Random(seed)
    n = max(4, round(wide / .28))
    ring = lambda y: [(-wide / 2 + wide * k / n, (.05 if k % 2 else -.05) + rng.uniform(-.01, .01), y) for k in range(n + 1)]
    top, low = ring(tall), ring(.18)
    for k in range(n):
        q = [low[k], low[k + 1], top[k + 1], top[k]]
        tone = dark if k % 2 else color
        part.face(q, tone)
        part.face(q[::-1], tone)
    bar(part, (-wide / 2 - .1, 0, tall), (wide / 2 + .1, 0, tall), .012, "canvas")
    return part


def sleeping(color="wall_blue", dark="wall_blue_dk", pillow="plate"):
    """A mattress on the floor with a blanket pushed aside. Head at y = 0, towards -y."""
    part = Part()
    part.box((.88, 1.86, .15), (0, -.95, .085), "canvas", .03)
    part.box((.92, 1.18, .07), (.03, -1.26, .185), color, .025, turn=Matrix.Rotation(.05, 3, "Z"))
    part.box((.94, .22, .09), (.02, -.66, .20), dark, .03, turn=Matrix.Rotation(.05, 3, "Z"))
    part.box((.50, .30, .10), (-.04, -.24, .20), pillow, .035, turn=Matrix.Rotation(-.12, 3, "Z"))
    return part


def long_table(long=2.4, deep=.80, top="plank_lt", cloth=None):
    """A folding table, as for a fair."""
    part = Part()
    part.box((long, deep, .035), (0, 0, .735), top, .008)
    if cloth:
        part.box((long + .02, deep + .02, .012), (0, 0, .758), cloth)
    for s in (-1, 1):
        for t in (-1, 1):
            bar(part, (s * (long / 2 - .18), t * (deep / 2 - .08), 0), (s * (long / 2 - .28), t * (deep / 2 - .08), .72), .018, "steel_dk")
        bar(part, (s * (long / 2 - .23), -deep / 2 + .08, .36), (s * (long / 2 - .23), deep / 2 - .08, .36), .014, "steel_dk")
    return part


def court_table(color="orange"):
    """The table of every food court: four seats that hang on its foot."""
    part = Part()
    part.box((1.10, .72, .04), (0, 0, .74), "plate", .012)
    part.box((1.12, .74, .02), (0, 0, .725), color, .008)
    part.box((.10, .10, .72), (0, 0, .36), "iron")
    part.box((.62, .46, .03), (0, 0, .015), "iron", .008)
    for s in (-1, 1):
        for t in (-1, 1):
            bar(part, (s * .05, t * .05, .30), (s * .38, t * .66, .30), .022, "iron")
            bar(part, (s * .38, t * .66, .30), (s * .38, t * .66, .43), .022, "iron")
            part.box((.36, .34, .035), (s * .38, t * .66, .445), color, .012)
            part.box((.36, .03, .30), (s * .38, t * .83, .62), color, .012)
    return part


def cage(long, tall=2.2, seed=1):
    """Mesh along x, from 0."""
    part = Part()
    for v in (.05, tall / 2, tall):
        bar(part, (0, 0, v), (long, 0, v), .022, "steel_dk")
    for k in range(round(long / .2) + 1):
        bar(part, (k * long / round(long / .2), 0, 0), (k * long / round(long / .2), 0, tall), .010, "steel")
    return part


def rationing(seed=1):
    """Steel shelves with what is left to eat, counted: gaps, sacks and drums below."""
    part, rng = Part(), random.Random(seed)
    w, d, tall = 2.0, .5, 2.0
    for s in (-1, 1):
        for y in (-.02, -d + .02):
            part.box((.04, .04, tall), (s * (w / 2 - .02), y, tall / 2), "steel_dk")
    for k, v in enumerate((.30, .85, 1.40, 1.95)):
        part.box((w, d, .03), (0, -d / 2, v), "steel", .004)
        if k == 3:
            continue
        x = -w / 2 + .10
        while x < w / 2 - .25:
            kind = rng.random()
            if kind < .32:                                        # nothing left
                x += rng.uniform(.25, .5)
            elif kind < .60:                                      # tins, two high
                tone = rng.choice(("canvas_red", "yellow", "wall_blue", "cart_green"))
                for i in range(rng.randint(2, 3)):
                    for j in range(rng.randint(1, 2)):
                        part.lathe([(.05, 0), (.05, .12)], 6, (x + .06 + i * .115, -.30, v + .015 + j * .122), tone, colors=None)
                x += .42
            else:                                                 # packets
                tone = rng.choice(("card", "canvas", "orange", "plate", "flower_red"))
                for i in range(rng.randint(2, 4)):
                    part.box((.10, .20, rng.uniform(.18, .26)), (x + .06 + i * .108, -.28, v + .13), tone, .006)
                x += .50
    return part


def drum_water():
    """A blue barrel with its lid and a tap."""
    part = Part()
    part.lathe([(.27, 0), (.29, .06), (.29, .30), (.305, .33), (.29, .36), (.29, .62), (.305, .65), (.29, .68), (.27, .92), (.22, .94)], 10, color="wall_blue_dk")
    part.box((.05, .10, .05), (0, -.33, .16), "chrome", .01)
    return part


def cot(curtained=True):
    """A bed of the infirmary: a steel frame, clean sheets, a drip on a hook. Head at y = 0."""
    part = Part()
    for s in (-1, 1):
        for y in (-.05, -1.95):
            bar(part, (s * .42, y, 0), (s * .42, y, .95 if y > -1 else .75), .02, "plate")
        bar(part, (s * .42, -.05, .42), (s * .42, -1.95, .42), .02, "plate")
    for y, v in ((-.05, .95), (-1.95, .75), (-.05, .70)):
        bar(part, (-.42, y, v), (.42, y, v), .018, "plate")
    part.box((.82, 1.84, .14), (0, -1.0, .52), "canvas", .03)
    part.box((.86, 1.20, .05), (0, -1.30, .60), "wall_green", .02)
    part.box((.52, .32, .10), (0, -.28, .64), "plate", .035)
    bar(part, (.62, -.10, 0), (.62, -.10, 1.75), .014, "chrome_dk")
    part.box((.12, .04, .20), (.62, -.16, 1.60), "glass_lt", .015)
    return part


def desk_doctor():
    """His desk: a microscope, papers under a lamp, bottles that are nearly empty."""
    part = Part()
    part.box((1.70, .72, .05), (0, -.36, .74), "wood_lt", .01)
    part.box((.46, .62, .70), (-.58, -.36, .36), "wood", .01)
    for v in (.20, .42, .62):
        part.box((.40, .02, .03), (-.58, -.68, v), "chrome_dk")
    for y in (-.06, -.66):
        part.box((.05, .05, .72), (.80, y, .36), "wood")
    part.box((.15, .19, .03), (.42, -.30, .78), "iron", .008)                    # the microscope
    bar(part, (.42, -.22, .79), (.42, -.22, 1.02), .025, "plate")
    bar(part, (.42, -.22, 1.02), (.42, -.34, 1.10), .032, "plate")
    bar(part, (.42, -.34, 1.08), (.42, -.34, .90), .018, "iron")
    part.box((.10, .10, .01), (.42, -.34, .86), "iron")
    rng = random.Random(4)
    for k in range(7):
        part.box((.21, .29, .004), (-.45 + rng.uniform(-.25, .5), -.42 + rng.uniform(-.14, .14), .768 + k * .003), ("paper", "plate", "canvas")[k % 3], turn=Matrix.Rotation(rng.uniform(-.7, .7), 3, "Z"))
    for k, tone in enumerate(("adobe_dk", "glass_lt", "adobe_dk", "wall_blue")):
        part.lathe([(.028, 0), (.028, .09), (.012, .11), (.012, .13)], 6, (.62 + .05 * (k % 2), -.14 - k * .06, .765), tone)
    return part


def cabinet_medicine():
    """White, with two glass doors, and more gaps than boxes behind them."""
    part, rng = Part(), random.Random(9)
    part.box((1.00, .34, 1.80), (0, -.17, .90), "plate", .01)
    for v0, v1 in ((.95, 1.72),):
        part.box((.90, .02, v1 - v0), (0, -.345, (v0 + v1) / 2), "glass_lt")
        for v in (.97, 1.35):
            x = -.40
            while x < .34:
                if rng.random() < .55:
                    h = rng.uniform(.09, .20)
                    part.box((.08, .03, h), (x + .05, -.365, v + h / 2), rng.choice(("plate", "wall_blue", "flower_red", "yellow", "adobe_dk")))
                x += .11
        part.box((.92, .035, .02), (0, -.36, 1.34), "chrome")
    part.box((.44, .02, .72), (-.235, -.35, .50), "bus_grey", .006)
    part.box((.44, .02, .72), (.235, -.35, .50), "bus_grey", .006)
    for u, v, w, h in ((0, 1.82, .22, .07), (0, 1.82, .07, .22)):
        part.box((w, .02, h), (0, -.345, 1.86), "flower_red")
    return part


def transmitter():
    """The radio of the refuge on its table: a set with dials, a microphone, headphones, a car
    battery under it and the wire of its aerial."""
    part = Part()
    part.box((.62, .34, .30), (-.30, -.30, .93), "seat_dk", .015)
    part.box((.40, .02, .12), (-.38, -.475, .99), "lens", .004)
    part.box((.010, .012, .11), (-.30, -.488, .99), "red_light")
    for k in range(4):
        part.lathe([(.028, 0), (.024, .03)], 8, (-.52 + k * .13, -.47, .85), "chrome", axis="Y", turn=Matrix.Rotation(math.pi, 3, "Z"))
    for v in (.88, .93, .98, 1.03):
        part.box((.12, .015, .014), (-.08, -.475, v), "iron")
    part.box((.10, .08, .03), (.22, -.44, .79), "iron", .008)
    bar(part, (.22, -.42, .80), (.22, -.46, 1.02), .010, "chrome")
    part.lathe([(.03, 0), (.035, .04), (.02, .08)], 8, (.22, -.47, 1.01), "iron_lt")
    part.sweep([(-.02, -.012), (.02, -.012), (.02, .012), (-.02, .012)], [(.50, -.30, .79), (.50, -.30, .96), (.58, -.30, 1.02), (.66, -.30, .96), (.66, -.30, .79)], "iron")
    for x in (.49, .67):
        part.box((.04, .09, .10), (x, -.30, .82), "bag", .012)
    part.box((.34, .20, .22), (.30, -.34, .12), "iron", .01)
    for x, tone in ((.20, "red_light"), (.40, "wall_blue")):
        part.box((.03, .03, .04), (x, -.34, .25), tone)
        bar(part, (x, -.34, .26), (-.2 + x * .3, -.14, .80), .010, tone)
    return part


def city_map():
    """Bogotá on a wall, in (x, z): the hills, two avenues, and red rings where nobody goes. The
    airport is marked."""
    part = Part()
    part.box((1.9, .03, 1.3), (0, -.015, 0), "canvas", .006)
    q = lambda pts, tone, lift=.002: part.face([(x, -.03 - lift, z) for x, z in pts], tone)
    q([(.62, -.62), (.92, -.62), (.92, .62), (.74, .62), (.66, .2), (.76, -.2)], "hill_a")
    for a, b, w in (((-.9, .22), (.7, -.10), .03), ((-.55, -.6), (-.35, .6), .025), ((.30, -.6), (.42, .6), .025), ((-.9, -.3), (.6, -.44), .02)):
        dx, dz = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dz)
        ox, oz = -dz / n * w / 2, dx / n * w / 2
        q([(a[0] - ox, a[1] - oz), (b[0] - ox, b[1] - oz), (b[0] + ox, b[1] + oz), (a[0] + ox, a[1] + oz)], "stone_dk", .004)
    for x, z, r, tone in ((-.72, .26, .11, "blue_wood"), (.45, -.16, .12, "blood"), (.10, .02, .09, "blood"), (-.38, -.05, .07, "zocalo_green")):
        for k in range(12):
            a, b = math.tau * k / 12, math.tau * (k + 1) / 12
            q([(x + r * math.cos(a), z + r * math.sin(a)), (x + (r - .022) * math.cos(a), z + (r - .022) * math.sin(a)), (x + (r - .022) * math.cos(b), z + (r - .022) * math.sin(b)), (x + r * math.cos(b), z + r * math.sin(b))], tone, .006)
    kit.text(part, "AEROPUERTO", .07, kit.frame((-.66, -.038, .46), (1, 0, 0), (0, 0, 1)), "blue_wood", weight=1.3)
    kit.text(part, "AQUI", .07, kit.frame((-.38, -.038, -.18), (1, 0, 0), (0, 0, 1)), "zocalo_green", weight=1.3)
    return part


def chalkboard(lines, wide=2.2, tall=1.2, small=.16):
    """Green, in a wooden frame, on a wall: its middle at 0, looking towards -y."""
    part = Part()
    part.box((wide, .03, tall), (0, -.015, 0), "green_wood_dk", .004)
    for s in (-1, 1):
        part.box((wide + .08, .045, .05), (0, -.022, s * tall / 2), "wood_lt")
        part.box((.05, .045, tall), (s * wide / 2, -.022, 0), "wood_lt")
    step = tall * .86 / len(lines)
    for k, line in enumerate(lines):
        kit.text(part, line, min(small, step * .62, wide * .88 / kit_wide(line, 1)), kit.frame((0, -.034, tall * .43 - (k + .5) * step), (1, 0, 0), (0, 0, 1)), "plate" if k else "yellow_lt", weight=1.25)
    return part


def sheet_note(lines, wide=.42, tall=.30, color="paper", ink="ink"):
    """A handwritten note on a wall, looking towards -y."""
    part = Part()
    part.box((wide, .008, tall), (0, -.005, 0), color, turn=Matrix.Rotation(.04, 3, "Y"))
    step = tall * .84 / len(lines)
    for k, line in enumerate(lines):
        kit.text(part, line, min(step * .60, wide * .86 / kit_wide(line, 1)), kit.frame((0, -.011, tall * .42 - (k + .5) * step), (1, 0, 0), (0, 0, 1)), ink, weight=1.25)
    return part


def heap(seed=1):
    """What was at hand against the shutter: cabinets, tables on end, a counter, tyres."""
    part, rng = Part(), random.Random(seed)
    lean = lambda a, axis="Y": Matrix.Rotation(math.radians(a), 3, axis)
    for x, size, z, tone, turn in (
        (-3.3, (1.3, .6, 1.9), .95, "wood", lean(0)), (-1.9, (1.5, .7, .9), .45, "bus_grey", lean(3, "Z")), (-1.7, (1.2, .6, .8), 1.32, "wood_lt", lean(8)),
        (-.2, (.9, .7, 2.0), 1.0, "seat_dk", lean(-4)), (1.1, (1.6, .8, .85), .43, "cover", lean(-5, "Z")), (1.3, (.9, .6, .9), 1.32, "plastic", lean(-12)), (2.7, (1.1, .6, 1.8), .9, "green_wood", lean(5)), (3.7, (.8, .7, 1.1), .55, "card", lean(0))):
        part.box(size, (x, rng.uniform(-.05, .15), z), tone, .02, turn=turn)
        part.box((size[0] * .8, .02, size[2] * .4), (x, -size[1] / 2 - .02 + .05, z), "ink" if tone != "card" else "card_dk", .004, turn=turn)
    for k in range(3):
        part.lathe([(.18, -.09), (.32, -.09), (.34, 0), (.32, .09), (.18, .09)], 10, (-2.7 + k * .1, -.62, .12 + k * .19), "rubber")
    return part
