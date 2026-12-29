"""Pieces of the Cementerio Central of Bogotá, after photos of the real one
(design notes: FICHA.md of the zone): the cream gate with its porticoes, the wall with
crosses, the oval gallery of niches, the chapel of honey-coloured stone, mausoleums,
tombs, dark conifers, the florists and marble workers of Carrera 19, the columbariums
across it, and what one sees over Calle 26.

Reliefs, murals, window and monument are our own, and nobody who is named on a grave ever
lived. Every piece has its own origin on the ground; tools/build_cementerio.py sets them
down. Metres, Z up. Fronts face -Y, as in the rest of the kit.
"""
import bisect
import math
import os
import random
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import ayuelos
import calle
import kit
from ayuelos import KERB, Wall, bar
from kit import GLASS, GLOW, Part

V = Vector
Z = ayuelos.Z
UP = V((0, 0, 1))


def letters():
    ayuelos.letters()
    g = kit.GLYPHS
    c = .9
    g.setdefault("9", (4, [[(0, 0), (4 - c, 0), (4, c), (4, 6 - c), (4 - c, 6), (c, 6), (0, 6 - c), (0, 3 + c), (c, 3), (4, 3)]]))
    g.setdefault("Á", (4, g["A"][1] + [[(1.6, 7.3), (2.6, 8.3)]]))
    g.setdefault("Ó", (4, g["O"][1] + [[(1.6, 7.3), (2.6, 8.3)]]))
    g.setdefault("Ú", (4, g["U"][1] + [[(1.6, 7.3), (2.6, 8.3)]]))
    g.setdefault("Ñ", (4, g["N"][1] + [[(.8, 7.4), (3.2, 7.4)]]))
    g.setdefault(".", (.4, [[(.2, 0), (.2, .7)]]))
    g.setdefault(",", (.6, [[(.5, .7), (0, -1.1)]]))


# -- colours of this place ----------------------------------------------------------------------
# The palette is full. These take the places of colours of skin and clothes that no piece of
# the zone uses; the models of people bring their own.
EXTRA = {
    "skin": ("brick", "A65A45"), "skin_dk": ("brick_dk", "8A4838"), "skin_lt": ("brick_lt", "BE8772"),
    "flesh": ("honey", "C6AC80"), "flesh_dk": ("honey_dk", "B3996E"), "bruise": ("honey_lt", "D2BC93"), "gum": ("lichen", "A0967F"),
    "eye": ("stain", "CDBFA2"), "hair_lt": ("soot", "6B6459"),
    "felt": ("clay_a", "A85C40"), "felt_lt": ("clay_b", "8F4C36"), "felt_band": ("clay_c", "BB6F4F"),
    "knit": ("paver", "8A857D"), "knit_dk": ("paver_dk", "77726B"), "skirt": ("concrete", "959188"), "skirt_dk": ("concrete_dk", "827E76"),
    "trouser_dk": ("grass", "6C8048"), "trouser": ("earth", "7F7656"), "shirt": ("road", "77757A"), "trouser_lt": ("brick_joint", "A4705E"),
}


def colours():
    """Before letters() and before any material. The picture of the palette goes to a folder
    of its own: the one in art/models belongs to every level."""
    if "brick" in kit.PALETTE:
        return
    kit.MODELS = tempfile.mkdtemp(prefix="cementerio-palette-")
    table = [EXTRA.get(name, (name, value)) for name, value in kit.PALETTE.items()]
    kit.PALETTE.clear()
    kit.PALETTE.update(table)
    kit.NAMES[:] = list(kit.PALETTE)


# -- wear -----------------------------------------------------------------------------------------
def stains(wall, u0, u1, top, seed, count=5, long=.9, color="stain", out=.012):
    """What rain has drawn under a ledge: narrow tongues of a darker tone."""
    rng = random.Random(seed)
    for _ in range(count):
        w, h = rng.uniform(.03, .085), long * rng.uniform(.3, 1)
        u = rng.uniform(u0 + w, u1 - w)
        shape(wall, [(u - w * .75, top - h * .9), (u + w * .35, top - h), (u + w, top - h * .55), (u + w, top), (u - w, top)], color, out)


def weather(wall, u0, u1, v0, v1, seed, drip="lichen", moss="grass", wet=.8, green=.5, out=.03):
    """Years of rain as flat shapes: a dark edge under the top that runs down in broad
    tongues, and moss that climbs from the foot. `wet` and `green` are how far they get."""
    rng = random.Random(seed * 13 + 5)
    n = max(3, round((u1 - u0) / .27))
    us = [u0 + (u1 - u0) * k / n for k in range(n + 1)]
    for color, reach, top in ((drip, wet, True), (moss, green, False)):
        if not reach:
            continue
        ends, here = [], rng.uniform(.2, .5)
        for k in range(n + 1):
            here = min(1, max(-.35, here + rng.uniform(-.42, .40)))
            ends.append(max(0, here) * reach * (rng.uniform(.7, 1.6) if top and k % 3 == 1 else rng.uniform(.5, 1)))
        for a, b, p, q in zip(us, us[1:], ends, ends[1:]):
            p, q = min(p, v1 - v0), min(q, v1 - v0)
            if p + q < .03:
                continue
            ring = [(a, v1 - p), (b, v1 - q), (b, v1), (a, v1)] if top else [(a, v0), (b, v0), (b, v0 + q), (a, v0 + p)]
            shape(wall, [c for i, c in enumerate(ring) if math.dist(c, ring[i - 1]) > .004], color, out if top else out + .004)


def broken_stone(wall, c, w, lo, hi, color, seed, out=.02):
    """A dark niche with what is left of its stone."""
    rng = random.Random(seed)
    h = hi - lo
    wall.panel(c - w, c + w, lo, hi, "inside", out * .5)
    cuts = [h * rng.uniform(.15, .75) for _ in range(4)]
    for k in range(3):
        a, b = c - w + 2 * w * k / 3, c - w + 2 * w * (k + 1) / 3
        shape(wall, [(a, lo), (b, lo), (b, lo + cuts[k + 1]), (a, lo + cuts[k])], color, out)


def crack(part, x, z, seed, long=3.0, wide=.03, color="joint", y=.008):
    """A crack in a road, or a line of tar over one. x, z of the plan."""
    rng, a = random.Random(seed), random.Random(seed + 7).uniform(0, math.tau)
    p = V((x, -z, y))
    for _ in range(max(2, round(long / .8))):
        a += rng.uniform(-.7, .7)
        q = p + V((math.cos(a), math.sin(a), 0)) * rng.uniform(.5, 1.0)
        n = V((-math.sin(a), math.cos(a), 0)) * wide / 2
        part.face([p - n, q - n, q + n, p + n], color)
        p = q


def patch(part, x, z, seed, wide=2.2, deep=1.4, color="asphalt", y=.006):
    """A mended spot in a road: nearly a rectangle."""
    rng = random.Random(seed)
    j = lambda s: s * rng.uniform(.86, 1.0)
    part.face([(x - j(wide / 2), -z - j(deep / 2), y), (x + j(wide / 2), -z - j(deep / 2), y), (x + j(wide / 2), -z + j(deep / 2), y), (x - j(wide / 2), -z + j(deep / 2), y)], color)


def manhole(part, x, z, y=.01, r=.36):
    ring = lambda k: [(x + k * math.cos(math.tau * i / 12), -z + k * math.sin(math.tau * i / 12), y + (.004 if k < r else 0)) for i in range(12)]
    part.face(ring(r + .09), "stone")
    part.face(ring(r), "iron_lt")
    for k in (-1, 0, 1):
        part.box((r * 1.1, .035, .004), (x, -z + k * .16, y + .007), "steel_dk")


def joints(part, x0, z0, x1, z1, row=.5, long=1.0, color="stone", y=KERB, line=.022, along="x", seed=1, odd=(), bond=True, keep=None):
    """The joints of paving in rows, drawn on a plain floor, and here and there a slab of
    another tone. `keep(x, z)` says where there is paving at all."""
    rng = random.Random(seed)
    turned = along != "x"
    if turned:
        x0, z0, x1, z1 = z0, x0, z1, x1
    spot = lambda u, v, up: (v, -u, y + up) if turned else (u, -v, y + up)

    def quad(a, b, c, d, color, up):
        ring = [spot(a, d, up), spot(c, d, up), spot(c, b, up), spot(a, b, up)]
        part.face(ring[::-1] if turned else ring, color)
    there = (lambda u, v: keep(v, u) if turned else keep(u, v)) if keep else lambda u, v: True
    rows, cols = max(1, round((z1 - z0) / row)), max(1, round((x1 - x0) / long))
    dv, du = (z1 - z0) / rows, (x1 - x0) / cols
    for r in range(rows + 1):
        v = z0 + dv * r
        start = None
        for c in range(cols + 1):
            ok = c < cols and there(x0 + du * (c + .5), v)
            if ok and start is None:
                start = c
            if start is not None and (not ok or c - start >= 4):
                quad(x0 + du * start, v - line / 2, x0 + du * c, v + line / 2, color, .004)
                start = c if ok else None
        if r == rows:
            break
        for c in range(cols + 1):
            u = x0 + du * (c + (.5 if r % 2 and bond else 0))
            if x0 + .05 < u < x1 - .05 and there(u, v + dv / 2):
                quad(u - line / 2, v + line / 2, u + line / 2, v + dv - line / 2, color, .004)
                if odd and rng.random() < .07 and u + du < x1 and there(u + du, v + dv / 2):
                    quad(u + line / 2, v + line / 2, u + du - line / 2, v + dv - line / 2, rng.choice(odd), .003)


def cables(a, b, seed=1, count=5, sag=.7):
    """A bundle between two posts: some tight, some loose, one with a loop of spare wire."""
    part, rng = Part(), random.Random(seed)
    a, b = V(a), V(b)
    for k in range(count):
        p0, p1 = a + V((0, 0, -.16 * k)), b + V((0, 0, -.16 * k + rng.uniform(-.05, .05)))
        low, last = sag * rng.uniform(.5, 1.4), None
        for i in range(7):
            t = i / 6
            p = p0.lerp(p1, t) - V((0, 0, low * 4 * t * (1 - t)))
            if last is not None:
                bar(part, last, p, .014 if k else .02, "ink")
            last = p
    return part


def post(seed=1, tall=8.6):
    """A concrete post of the city: thinner upwards, a crossbar, a grey box, a coil of wire."""
    part, rng = Part(), random.Random(seed)
    part.lathe([(.17, 0), (.10, tall)], 7, (0, 0, 0), "stone_lt")
    part.lathe([(.18, 1.5), (.175, 1.9)], 7, (0, 0, 0), ("paper", "yellow_dk", "wall_blue")[seed % 3], caps=(False, False))
    part.box((1.3, .10, .10), (0, 0, tall - .5), "steel_dk")
    for x in (-.55, -.2, .2, .55):
        part.lathe([(.05, 0), (.06, .10), (.03, .16)], 5, (x, 0, tall - .45), "clay_b")
    if seed % 2:
        part.lathe([(.26, 0), (.26, .85)], 8, (.34, 0, tall - 2.2), "bus_grey")
    else:
        part.box((.34, .26, .5), (.24, 0, tall - 1.9), "steel")
    for k in range(8):
        a, b = math.tau * k / 8, math.tau * (k + 1) / 8
        bar(part, (-.2 + .24 * math.cos(a), -.12, tall - 1.5 + .24 * math.sin(a)), (-.2 + .24 * math.cos(b), -.12, tall - 1.5 + .24 * math.sin(b)), .022, "ink")
    return part


def road_sign(kind=0):
    """0 no parking, 1 a stop of the bus, 2 a green board with a street."""
    part = Part()
    bar(part, (0, 0, 0), (0, 0, 2.7), .03, "steel_dk")
    if kind == 0:
        for r, c, y in ((.30, "bus_red", -.035), (.23, "plate", -.045)):
            part.lathe([(r, 0), (r, .01)], 12, (0, y, 2.45), c, axis="Y")
        wall = Wall(part, (-.3, -.047), (.3, -.047))
        stripe(wall, (.12, 2.63), (.48, 2.27), .05, "bus_red", .012)
        wall.words("P", .3, 2.45, .24, "ink", .010, weight=1.6)
    elif kind == 1:
        part.box((.42, .05, 1.0), (0, -.03, 2.5), "wall_blue", .02)
        part.box((.34, .06, .30), (0, -.03, 2.78), "plate", .02)
    else:
        part.box((1.0, .04, .30), (0, -.03, 2.6), "green_wood", .01)
        kit.text(part, "CARRERA 19", .13, kit.frame((0, -.055, 2.6), (1, 0, 0), (0, 0, 1)), "plate", weight=1.1)
    return part


def bollard(color="yellow_dk"):
    """A short post in black and yellow."""
    part = Part()
    for k in range(4):
        part.lathe([(.075, .19 * k), (.075, .19 * (k + 1))], 7, (0, 0, 0), color if k % 2 else "ink", caps=(False, k == 3))
    return part


# -- walls with openings ------------------------------------------------------------------
def pierced(wall, u0, u1, tall, holes, color, base=None, out=0.0):
    """A wall face with rectangular openings (u0, u1, v0, v1); below `base` it has
    another colour."""
    us = sorted({u0, u1, *(min(max(u, u0), u1) for h in holes for u in h[:2])})
    for a, b in zip(us, us[1:]):
        if b - a < 1e-4:
            continue
        at = 0.0
        for lo, hi in sorted((h[2], h[3]) for h in holes if h[0] <= a + 1e-5 and h[1] >= b - 1e-5) + [(tall, tall)]:
            if lo - at > 1e-4:
                if base and at < base[1] < lo:
                    wall.panel(a, b, at, base[1], base[0], out)
                    wall.panel(a, b, base[1], lo, color, out)
                else:
                    wall.panel(a, b, at, lo, base[0] if base and lo <= base[1] else color, out)
            at = max(at, hi)


def shell(part, w, d, tall, thick=.25, holes=None, color="wall_white", inner="wall_white_dk", base=("zocalo_grey", .5), inner_base=None, foot=0.0, reveal=None):
    """Four walls with an outside and an inside. `holes` gives the openings of the sides:
    0 front, 1 right, 2 back, 3 left, measured from the left of whoever looks from outside."""
    holes, x, y = holes or {}, w / 2, d / 2
    corners = [(-x, -y), (x, -y), (x, y), (-x, y)]
    walls = []
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4], foot)
        cut, long = holes.get(i, []), wall.long
        pierced(wall, 0, long, tall, cut, color, base)
        back = Wall(part, tuple(wall.at(long, 0, -thick)[:2]), tuple(wall.at(0, 0, -thick)[:2]), foot)
        pierced(back, thick, long - thick, tall, [(long - h[1], long - h[0], h[2], h[3]) for h in cut], inner, inner_base)
        for a, b, lo, hi in cut:
            p, shade = wall.at, reveal or color
            part.face([p(a, lo, -thick), p(a, hi, -thick), p(a, hi), p(a, lo)], shade)
            part.face([p(b, lo), p(b, hi), p(b, hi, -thick), p(b, lo, -thick)], shade)
            part.face([p(a, hi), p(a, hi, -thick), p(b, hi, -thick), p(b, hi)], shade)
            if lo > .02:
                part.face([p(a, lo, -thick), p(a, lo), p(b, lo), p(b, lo, -thick)], shade)
        walls.append(wall)
    return walls


def floor(part, x0, y0, x1, y1, z, step=1.0, colors=("slab_a", "slab_c"), seed=0):
    """Square tiles."""
    rng = random.Random(seed)
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            part.face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], colors[(i + j) % 2] if len(colors) == 2 else rng.choice(colors))


def lid(part, w, d, z, color="stone_dk", under="wall_white_dk", over=.0, thick=.16):
    """A flat roof."""
    x, y = w / 2 + over, d / 2 + over
    faces = part.box((x * 2, y * 2, thick), (0, 0, z + thick / 2), color)
    part.face([(-x, y, z - .004), (x, y, z - .004), (x, -y, z - .004), (-x, -y, z - .004)], under)
    return faces


def gable_roof(part, w, d, z, rise, over=.3, thick=.12, colors=("clay_a", "brick", "clay_c"), under="wood", edge="wood_dk", rows=5):
    """Two slopes with the ridge along Y, over walls that end at `z`."""
    y, half = d / 2 + over, w / 2
    drop = rise / half
    rng = random.Random(int(w * 10))
    for s in (-1, 1):
        at = lambda k, lift: (s * (half + over) * (1 - k), z - drop * over + (rise + drop * over) * k + lift)
        for r in range(rows):
            (x0, z0), (x1, z1) = at(r / rows, thick), at((r + 1) / rows, thick)
            n = max(1, round(d / 1.3))
            for c in range(n):
                y0, y1 = -y + 2 * y * c / n, -y + 2 * y * (c + 1) / n
                quad = [(x0, y0, z0), (x0, y1, z0), (x1, y1, z1), (x1, y0, z1)]
                part.face(quad if s > 0 else quad[::-1], rng.choice(colors))
        (x0, z0), (x1, z1) = at(0, 0), at(1, 0)
        low = [(x0, -y, z0), (x0, y, z0), (x1, y, z1), (x1, -y, z1)]
        part.face(low[::-1] if s > 0 else low, under)
        for yy, flip in ((-y, 1), (y, -1)):
            quad = [(x0, yy, z0), (x1, yy, z1), (x1, yy, z1 + thick), (x0, yy, z0 + thick)]
            part.face(quad[::flip * (1 if s < 0 else -1)], edge)
        quad = [(x0, y, z0), (x0, -y, z0), (x0, -y, z0 + thick), (x0, y, z0 + thick)]
        part.face(quad if s < 0 else quad[::-1], edge)
    part.box((.26, d + over * 2 + .04, .12), (0, 0, z + rise + thick + .02), colors[1])


def gables(part, w, d, z, rise, thick, color, inner):
    """The triangles over the front and the back wall, both faces of each."""
    x, y = w / 2, d / 2
    for s in (-1, 1):
        tri = [(-x, s * y, z), (x, s * y, z), (0, s * y, z + rise)]
        part.face(tri if s < 0 else tri[::-1], color)
        yy = s * (y - thick)
        tri = [(-x, yy, z), (x, yy, z), (0, yy, z + rise)]
        part.face(tri[::-1] if s < 0 else tri, inner)


def door_leaf(wide, tall, color="wood", dark="wood_dk", side=1, bars=False, thick=.05, glass=False):
    """A door that turns round its own origin, which is at the hinge, on the floor. It
    lies along +X from there, or along -X with `side` -1."""
    part = Part()
    c = side * wide / 2
    if bars:
        for z in (.05, tall * .33, tall - .05):
            part.box((wide - .02, .05, .09), (c, 0, z), color)
        n = max(3, round(wide / .16))
        for k in range(n + 1):
            part.box((.035, .035, tall), (side * (.03 + (wide - .06) * k / n), 0, tall / 2), color)
        part.box((wide - .06, .025, tall * .30), (c, 0, tall * .17), dark)
    else:
        part.box((wide - .02, thick, tall - .02), (c, 0, tall / 2), color, .008)
        for lo, hi in ((.14, .44), (.52, .92)):
            part.box((wide * .68, thick + .025, tall * (hi - lo)), (c, 0, tall * (lo + hi) / 2), "glass_lt" if glass and lo > .5 else dark, .01)
        part.box((.05, thick + .12, .05), (side * (wide - .10), 0, 1.0), "chrome", .012)
    return part


def flowers(part, at, seed, size=.16, colors=("flower_red", "flower_pink", "canvas", "yellow_lt", "lila"), dry=False, count=6):
    """A bunch: stems, and faceted heads on them."""
    rng, at = random.Random(seed), V(at)
    pick = rng.sample(colors, 2) if not dry else ("adobe_dk", "wool")
    for k in range(count):
        a, r = rng.uniform(0, math.tau), size * rng.uniform(.2, .85)
        top = at + V((r * math.cos(a), r * math.sin(a), size * rng.uniform(1.2, 1.9)))
        bar(part, at + V((r * .2 * math.cos(a), r * .2 * math.sin(a), 0)), top, .008, "leaf_dk" if not dry else "wood_lt")
        s = size * .30
        part.lathe([(s * .5, -s * .5), (s, 0), (s * .45, s * .55)], 5, top, pick[k % 2])


def vase(part, at, seed, dry=False, color="clay", size=.16):
    at = V(at)
    part.lathe([(size * .34, 0), (size * .5, size * .55), (size * .36, size)], 6, at, color)
    flowers(part, at + V((0, 0, size * .9)), seed, size, dry=dry)


def candle(part, at, tall=.12, r=.022, lit=True, color="canvas"):
    at = V(at)
    part.lathe([(r * 1.9, 0), (r * 1.9, .012)], 7, at, "stone_lt")
    part.lathe([(r, .012), (r * .92, tall)], 7, at, color)
    if lit:
        part.lathe([(.002, 0), (r * .55, r * .9), (.002, r * 3.0)], 5, at + V((0, 0, tall + .006)), "lamp", slot=GLOW)


def candles(count=5, seed=1, spread=.18, lit=True):
    """A group of candles, one of the few lights here."""
    part, rng = Part(), random.Random(seed)
    for k in range(count):
        a, r = math.tau * k / count + rng.uniform(-.3, .3), 0 if k == 0 else spread * rng.uniform(.6, 1)
        candle(part, (r * math.cos(a), r * math.sin(a), 0), rng.uniform(.07, .19), rng.uniform(.02, .03), lit and k % 3 != 2)
    return part


def cross(part, at, tall, wide=None, thick=.09, color="stone_lt", turn=None):
    at, wide = V(at), wide or tall * .62
    turn = turn or Z(0)
    part.box((thick, thick, tall), at + V((0, 0, tall / 2)), color, .012, turn=turn)
    part.box((wide, thick, thick), at + V((0, 0, tall * .70)), color, .012, turn=turn)


# -- graves ----------------------------------------------------------------------------------
NAMES = ("ROSALBA MONTELIBRE", "EUSEBIO LUMBRERAS", "INES CORZUELO", "ABEL SOTOLARGO", "MERCEDES ARIZALA", "TULIO PIEDRALTA", "CLARA MIRAFLOR", "GABINO ALTAMAR", "LUZ DEL ROBLE", "SAMUEL VERDEJO",
         "ODILIA PALOBLANCO", "JACINTO RIVALTA", "ELVIRA SANTAFLOR", "MARCOS TRESPALACIOS", "ROSITA AGUACLARA", "NICANOR BUENDIAZ")

def tomb(kind, seed=1):
    """One grave, its head towards +Y. Kinds: 0 slab with a rounded stone, 1 cross,
    2 bed of earth with flowers, 3 raised chest, 4 obelisk."""
    part, rng = Part(), random.Random(seed)
    pale, dark = (("stone_lt", "stone"), ("wall_white", "wall_white_dk"), ("stone", "stone_dk"), ("bone", "stone_lt"))[seed % 4]
    dry = seed % 3 != 0
    if kind == 0:
        part.box((1.0, 2.0, .24), (0, 0, .12), dark, .03)
        part.box((.86, 1.6, .10), (0, -.12, .29), pale, .02)
        outline = [(-.40, 0), (.40, 0), (.40, .72)] + [(.40 * math.cos(math.pi * k / 8), .72 + .34 * math.sin(math.pi * k / 8)) for k in range(1, 8)] + [(-.40, .72)]
        part.prism(outline, .16, kit.frame((0, .94, .20), (1, 0, 0), (0, 0, 1)), pale)
        for k in range(3):
            part.box((.42 - .1 * k, .012, .03), (0, .775, .86 - .13 * k), "stone_dk")
        vase(part, (.28, .52, .34), seed, dry)
    elif kind == 1:
        part.box((.96, 1.9, .18), (0, 0, .09), dark, .03)
        part.box((.60, .46, .36), (0, .66, .34), pale, .03)
        cross(part, (0, .66, .50), 1.05, .66, .13, pale)
        part.box((.36, .012, .16), (0, .424, .34), "stone_dk")
        vase(part, (0, -.1, .18), seed + 3, dry)
    elif kind == 2:
        for x, y, w, d in ((-.47, 0, .10, 2.0), (.47, 0, .10, 2.0), (0, -.95, 1.04, .10), (0, .95, 1.04, .10)):
            part.box((w, d, .22), (x, y, .11), pale, .02)
        part.box((.86, 1.84, .14), (0, 0, .07), "wood_dk")
        for k in range(4):
            flowers(part, (rng.uniform(-.3, .3), rng.uniform(-.7, .4), .13), seed * 7 + k, .15, dry=dry, count=4)
        cross(part, (0, .88, .16), .85, .5, .07, "wood_lt")
    elif kind == 3:
        part.box((1.14, 2.1, .16), (0, 0, .08), dark, .03)
        part.box((.94, 1.86, .56), (0, 0, .44), pale, .03)
        part.box((1.10, 2.04, .12), (0, 0, .78), dark, .03)
        for s in (-1, 1):
            part.box((.02, 1.3, .28), (s * .475, 0, .44), dark)
        part.lathe([(.05, 0), (.26, .02), (.30, .06), (.20, .10)], 9, (0, .3, .84), "leaf_dk")
        flowers(part, (0, .3, .88), seed, .15, dry=dry, count=7)
    else:
        part.box((1.0, 1.0, .30), (0, .3, .15), dark, .03)
        part.box((.72, .72, .60), (0, .3, .60), pale, .03)
        part.box((.84, .84, .10), (0, .3, .95), dark, .02)
        part.box((.50, .50, 1.9), (0, .3, 1.95), pale, .02, taper=(.56, .56))
        part.lathe([(.198, 0), (.002, .24)], 4, (0, .3, 2.9), pale)
        part.box((.9, .9, .14), (0, -.66, .07), dark, .02)
        vase(part, (0, -.6, .14), seed, dry)
    return part


def left_behind(kind, seed=1):
    """What years leave on and beside a grave, so that no two of the same model look alike.
    Its middle on the ground. Kinds: 0 fresh flowers, 1 dry ones that fell over, 2 weeds,
    3 a corner that broke off, 4 stubs of candles, 5 a wreath that dried up."""
    part, rng = Part(), random.Random(seed * 31 + kind)
    if kind == 0:
        for x in (-.16, .15):
            vase(part, (x, rng.uniform(-.05, .05), 0), seed + round(x * 10), False)
    elif kind == 1:
        part.lathe([(.06, 0), (.09, .08), (.05, .20)], 6, (0, 0, .07), "clay", axis="Y", turn=Z(rng.uniform(0, 360)))
        for k in range(5):
            a = rng.uniform(-.6, .6)
            part.box((.02, .34, .02), (.12 * k - .22, .24 + .05 * math.sin(a), .015), "wood", turn=Z(math.degrees(a)))
            part.box((.07, .07, .05), (.12 * k - .22 - .16 * math.sin(a), .40, .03), rng.choice(("adobe", "wood_lt", "wall_ochre_dk")), turn=Z(40 * k))
    elif kind == 2:
        for _ in range(9):
            calle.tuft(part, (rng.uniform(-.65, .65), rng.uniform(-.5, .5), 0), rng.uniform(.22, .46), rng, 4)
    elif kind == 3:
        for k in range(5):
            s = rng.uniform(.10, .30)
            part.box((s, s * .8, s * .55), (rng.uniform(-.35, .35), rng.uniform(-.3, .3), s * .22), rng.choice(("stone_lt", "stone", "wall_white_dk")), .015, turn=Z(rng.uniform(0, 90)))
    elif kind == 4:
        for k in range(4):
            candle(part, (rng.uniform(-.2, .2), rng.uniform(-.12, .12), 0), rng.uniform(.03, .09), .025, False)
    else:
        for k in range(10):
            a = math.tau * k / 10
            part.box((.17, .11, .07), (.28 * math.cos(a), .28 * math.sin(a), .035), ("leaf_dk", "adobe", "wood_lt")[k % 3], turn=Z(math.degrees(a) + 90))
    return part


def leaves(seed, count=60, r=1.7):
    """Dry leaves on the ground."""
    part, rng = Part(), random.Random(seed)
    for _ in range(count):
        a, far = rng.uniform(0, math.tau), r * rng.random() ** .6
        c, s, t = V((far * math.cos(a), far * math.sin(a), rng.uniform(.004, .03))), rng.uniform(.05, .11), rng.uniform(0, math.tau)
        u, v = V((math.cos(t), math.sin(t), rng.uniform(-.2, .2))) * s, V((-math.sin(t), math.cos(t), rng.uniform(-.2, .2))) * s * .6
        part.face([c - u, c - v, c + u, c + v], rng.choice(("adobe", "wall_ochre_dk", "wood_lt", "clay_a", "cover_dk", "yellow_dk")))
    return part


def niches(wall, u0, u1, v0, rows, wide, tall, seed, named=.05, empty=.04, frame="wall_white", slab=("stone_lt", "wall_white_dk", "bone", "stone")):
    """Rows of closed niches on a wall: a stone each, with two lines or a name on it."""
    rng = random.Random(seed)
    count = max(1, round((u1 - u0) / wide))
    step = (u1 - u0) / count
    for k in range(count):
        for r in range(rows):
            a, b, lo, hi = u0 + step * k + .05, u0 + step * (k + 1) - .05, v0 + tall * r + .05, v0 + tall * (r + 1) - .05
            c, roll = (a + b) / 2, rng.random()
            if roll < empty:
                wall.panel(a, b, lo, hi, "inside", .012)
                continue
            wall.slab(a, b, lo, hi, rng.choice(slab), .035)
            if roll < empty + named:
                first, last = rng.choice(NAMES).split(" ", 1)
                size = min(.075, (b - a) / max(len(first), len(last)) * 1.15)
                wall.words(first, c, hi - .16, size, "ink", .037, weight=1.0)
                wall.words(last, c, hi - .27, size, "ink", .037, weight=1.0)
            else:
                wall.panel(c - step * .28, c + step * .28, hi - .16, hi - .13, "stone_dk", .037)
                wall.panel(c - step * .18, c + step * .18, hi - .24, hi - .215, "stone_dk", .037)
            if rng.random() < .24:
                flowers(wall.part, wall.at(b - .14, lo + .03, .08), rng.randrange(999), .085, dry=rng.random() < .7, count=3)


# -- stone ------------------------------------------------------------------------------------
HONEY = ("curtain", "wool_lt", "cover", "curtain", "plank_lt", "stone_lt", "wool_lt")
CREAM = ("curtain", "wall_white_dk", "stone_lt", "wall_white_dk", "bone")
GREY = ("stone_lt", "slab_c", "stone_lt", "slab_a")


def shape(wall, points, color, out=.03, slot=0):
    """A flat figure on a wall; its outline runs against the clock."""
    return wall.part.face([wall.at(u, v, out) for u, v in points], color, slot)


def round_top(u0, u1, v0, v1, rise=None, steps=5):
    """Outline of a stone, a door or a niche with a round top."""
    c, r = (u0 + u1) / 2, (u1 - u0) / 2
    rise = min(r, (v1 - v0) * .45) if rise is None else rise
    return [(u0, v0), (u1, v0)] + [(c + r * math.cos(math.pi * k / steps), v1 - rise + rise * math.sin(math.pi * k / steps)) for k in range(steps + 1)]


def stripe(wall, a, b, wide, color, out=.04):
    """A thin straight line between two spots of a wall."""
    (u0, v0), (u1, v1) = a, b
    far = math.hypot(u1 - u0, v1 - v0)
    x, y = -(v1 - v0) / far * wide / 2, (u1 - u0) / far * wide / 2
    shape(wall, [(u0 - x, v0 - y), (u1 - x, v1 - y), (u1 + x, v1 + y), (u0 + x, v0 + y)], color, out)


def ashlar(wall, u0, u1, v0, v1, colors=HONEY, seed=1, course=.52, long=1.0, holes=(), out=0.0, slope=None):
    """Courses of cut stone, every stone of one colour, round openings (u0, u1, v0, v1).
    `slope(v)` gives how much narrower the wall is on each side at that height."""
    rng = random.Random(seed)
    rows = max(1, round((v1 - v0) / course))
    lines = sorted({v0 + (v1 - v0) * k / rows for k in range(rows + 1)} | {min(max(v, v0), v1) for h in holes for v in h[2:]})
    lines = [v for k, v in enumerate(lines) if k == 0 or v - lines[k - 1] > 1e-4]
    slope = slope or (lambda v: 0)
    for lo, hi in zip(lines, lines[1:]):
        spans, at = [], u0
        for a, b in sorted((h[0], h[1]) for h in holes if h[2] < hi - 1e-4 and h[3] > lo + 1e-4):
            if a > at:
                spans.append((at, a))
            at = max(at, b)
        if at < u1:
            spans.append((at, u1))
        for a, b in spans:
            count = max(1, round((b - a) / (long * rng.uniform(.8, 1.2))))
            cuts = [a] + sorted(a + (b - a) * (k + rng.uniform(-.25, .25)) / count for k in range(1, count)) + [b]
            for p, q in zip(cuts, cuts[1:]):
                ring = [(p, lo), (q, lo), (q, hi), (p, hi)]
                for side in (lambda u, v: u - u0 - slope(v), lambda u, v: u1 - slope(v) - u):       # cut along the two slopes
                    kept = []
                    for (u, v), (s, t) in zip(ring, ring[1:] + ring[:1]):
                        f, g = side(u, v), side(s, t)
                        if f >= -1e-6:
                            kept.append((u, v))
                        if (f > 1e-6 and g < -1e-6) or (f < -1e-6 and g > 1e-6):
                            kept.append((u + (s - u) * f / (f - g), v + (t - v) * f / (f - g)))
                    ring = kept
                if len(ring) > 2 and max(u for u, _ in ring) - min(u for u, _ in ring) > .01:
                    shape(wall, ring, rng.choice(colors), out)


def arch_band(wall, u, spring, r0, r1, colors, out=.10, steps=10, back=0.0):
    """Stones in a half circle that stand a little out of the wall."""
    p = lambda r, k: (u + r * math.cos(math.pi * k / steps), spring + r * math.sin(math.pi * k / steps))
    for k in range(steps):
        color = colors[k % len(colors)]
        shape(wall, [p(r0, k), p(r1, k), p(r1, k + 1), p(r0, k + 1)], color, out)
        for r, flip in ((r1, 1), (r0, -1)):
            (a, b), (c, d) = p(r, k), p(r, k + 1)
            quad = [wall.at(a, b, out), wall.at(a, b, back), wall.at(c, d, back), wall.at(c, d, out)]
            wall.part.face(quad[::flip], color)


def grille(wall, u0, u1, v0, v1, color="iron_lt", back="inside", out=.02, arched=False, cross_on=None, diamonds=False):
    """A shut iron door: flat bars before something dark."""
    shape(wall, round_top(u0, u1, v0, v1) if arched else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], back, out)
    w, r = u1 - u0, (u1 - u0) / 2
    top = lambda u: v1 - r + math.sqrt(max(0, r * r - (u - u0 - r) ** 2)) if arched else v1
    n = max(4, round(w / .24))
    for k in range(n + 1):
        u = u0 + .03 + (w - .06) * k / n
        wall.panel(u - .016, u + .016, v0, max(v0 + .2, top(u) - .02), color, out + .02)
    for v in (v0 + .06, v0 + (v1 - v0) * .30, v1 - (r if arched else .08)):
        wall.panel(u0, u1, v - .03, v + .03, color, out + .025)
    if diamonds:
        for k in range(n // 2):
            a, b = u0 + w * k / (n // 2), u0 + w * (k + 1) / (n // 2)
            for lo, hi in ((.32, .55), (.55, .78)):
                lo, hi = v0 + (v1 - v0) * lo, v0 + (v1 - v0) * hi
                stripe(wall, (a, lo), (b, hi), .03, color, out + .022)
                stripe(wall, (b, lo), (a, hi), .03, color, out + .022)
    if cross_on:
        c = (u0 + u1) / 2
        wall.panel(c - .05, c + .05, v0 + (v1 - v0) * .42, v0 + (v1 - v0) * .86, cross_on, out + .03)
        wall.panel(c - .24, c + .24, v0 + (v1 - v0) * .69, v0 + (v1 - v0) * .69 + .10, cross_on, out + .03)


def plaques(wall, u0, u1, v0, rows, wide, tall, seed, named=.02, empty=.09, curved=.35, dry=.75, broken=.07):
    """Rows of niches in a white wall: a stone of grey, cream or white on each, some with
    a round top, some open and dark, a few with a shelf and flowers."""
    rng = random.Random(seed)
    count = max(1, round((u1 - u0) / wide))
    step = (u1 - u0) / count
    for k in range(count):
        for r in range(rows):
            c, w = u0 + step * (k + .5) + rng.uniform(-.03, .03), step * rng.uniform(.37, .44)
            lo = v0 + tall * r + rng.uniform(.05, .09)
            hi, roll = lo + tall * rng.uniform(.72, .84), rng.random()
            outline = round_top(c - w, c + w, lo, hi, (hi - lo) * .34) if rng.random() < curved else [(c - w, lo), (c + w, lo), (c + w, hi), (c - w, hi)]
            if roll < empty:
                shape(wall, outline, "inside", .006)
                continue
            if roll > 1 - broken:
                broken_stone(wall, c, w, lo, hi, rng.choice(("stone_lt", "bone", "slab_c", "stone")), seed * 7 + k * 5 + r)
                continue
            shape(wall, outline, rng.choice(("stone_lt", "stone", "bone", "slab_c", "wall_white_dk", "bus_grey", "stone_dk", "curtain", "slab_a")), .02)
            if roll < empty + named:
                first, last = rng.choice(NAMES).split(" ", 1)
                size = min(.07, w * 2 / max(len(first), len(last)) * 1.1)
                wall.words(first, c, hi - .20, size, "ink", .024, weight=1.0)
                wall.words(last, c, hi - .31, size, "ink", .024, weight=1.0)
            elif roll > .30:
                for m in range(2):
                    v, half = hi - .20 - .09 * m - rng.uniform(0, .04), w * rng.uniform(.4, .7)
                    wall.panel(c - half, c + half, v - .014, v + .014, "stone_dk", .024)
            if rng.random() < .10:
                wall.slab(c - w, c + w, lo - .05, lo + .02, "stone_lt", .13)
                if rng.random() < .5:
                    flowers(wall.part, wall.at(c + w * .5, lo + .02, .07), rng.randrange(999), .08, dry=rng.random() < dry, count=3)


def pillar(tall=3.3, side=.8, ball=.17, color="wall_white"):
    """A square pillar with a moulded top and a ball on it."""
    part = Part()
    part.box((side + .12, side + .12, .45), (0, 0, .22), color, .02)
    part.box((side, side, tall - .4), (0, 0, .4 + (tall - .4) / 2), color)
    part.box((side + .16, side + .16, .10), (0, 0, tall - .22), "wall_white_dk", .02)
    part.box((side + .34, side + .34, .16), (0, 0, tall + .06), color, .04)
    part.lathe([(side * .42, 0), (side * .22, .16), (.07, .30)], 8, (0, 0, tall + .14), color)
    part.lathe([(ball * .5, -ball * .85), (ball, -ball * .2), (ball * .85, ball * .5), (.02, ball)], 8, (0, 0, tall + .42 + ball * .8), color)
    return part


# -- the gate on Calle 26 -----------------------------------------------------------------------
ARCH, SPRING, TOP = 1.3, 3.7, 5.5                    # half its width, where the curve begins, under the cornice
BLOCK, FRONT, BACK = 2.4, -1.7, 10.1                 # half the width of the arch block, and its two faces
WING, PORCH = 9.5, 5.9                               # how far the white walls go, and the middle of the porticoes


def arched(part, y, x0, x1, tall, color, face=-1, half=ARCH, spring=SPRING, steps=12):
    """A wall in the plane `y` from x0 to x1, with an arch through the middle."""
    ring = [(half * math.cos(math.pi * k / steps), spring + half * math.sin(math.pi * k / steps)) for k in range(steps + 1)]
    quads = [[(x0, 0), (-half, 0), (-half, spring), (x0, spring)], [(half, 0), (x1, 0), (x1, spring), (half, spring)],
             [(x0, spring), (-half, spring), (-half, tall), (x0, tall)], [(half, spring), (x1, spring), (x1, tall), (half, tall)]]
    quads += [[(bx, bz), (ax, az), (ax, tall), (bx, tall)] for (ax, az), (bx, bz) in zip(ring, ring[1:])]
    for quad in quads:
        points = [(x, y, z) for x, z in quad]
        part.face(points if face < 0 else points[::-1], color)
    return ring


def column(part, x, y, tall, r=.36, color="wall_white", sides=10, foot=0.0):
    part.box((r * 2.7, r * 2.7, .14), (x, y, foot + .07), color)
    part.lathe([(r * 1.2, .14), (r * 1.2, .22), (r, .28), (r * .84, tall - .30), (r * 1.05, tall - .24), (r * 1.2, tall - .14)], sides, (x, y, foot), color, caps=(False, False))
    part.box((r * 2.7, r * 2.7, .14), (x, y, foot + tall - .07), color)


def balustrade(wall, u0, u1, v0, tall=.72, color="wall_white", out=.12, back=-.12, step=.34):
    wall.slab(u0, u1, v0, v0 + .10, color, out, back)
    wall.slab(u0, u1, v0 + tall - .12, v0 + tall, color, out + .03, back - .03)
    n = max(2, round((u1 - u0) / step))
    for k in range(n):
        u = u0 + (u1 - u0) * (k + .5) / n
        wall.part.lathe([(.05, 0), (.085, (tall - .22) * .30), (.045, (tall - .22) * .70), (.07, tall - .22)], 5, wall.at(u, v0 + .10, (out + back) / 2), color, caps=(False, False))


def gate():
    """The way in from Calle 26, built into the oval: a narrow arch block with a curved
    pediment, a pinnacle on each side and a cross; white grooved walls beside it, each
    with a portico of four grey columns. The one to the right is glazed: the porter's."""
    part = Part()
    for y, face in ((FRONT, -1), (BACK, 1)):
        arched(part, y, -BLOCK, BLOCK, TOP, "wall_white", face)
        wall = Wall(part, (-BLOCK * -face * -1, y), (BLOCK * -face * -1, y)) if face > 0 else Wall(part, (-BLOCK, y), (BLOCK, y))
        arch_band(wall, BLOCK, SPRING, ARCH, ARCH + .24, ("wall_white_dk", "wall_white"), .07, 12)
        for s in (0, 1):
            edge = lambda u: u if s == 0 else BLOCK * 2 - u
            a, b = sorted((edge(BLOCK - ARCH - .30), edge(BLOCK - ARCH)))
            wall.slab(a, b, SPRING - .16, SPRING + .04, "wall_white", .14, 0, .02)
            for u in (.34, .92):                      # flat double pilasters
                a, b = sorted((edge(u - .22), edge(u + .22)))
                wall.slab(a, b, .55, TOP - .35, "wall_white", .12)
                wall.slab(a - .05, b + .05, 0, .55, "wall_white_dk", .20, 0, .02)
                wall.slab(a - .05, b + .05, TOP - .45, TOP - .30, "wall_white", .18, 0, .02)
        wall.slab(BLOCK - .16, BLOCK + .16, SPRING + ARCH - .05, SPRING + ARCH + .42, "wall_white", .16, 0, .03)
    for k in range(12):                               # the inside of the arch
        a, b = math.pi * k / 12, math.pi * (k + 1) / 12
        p, q = (ARCH * math.cos(a), SPRING + ARCH * math.sin(a)), (ARCH * math.cos(b), SPRING + ARCH * math.sin(b))
        part.face([(p[0], FRONT, p[1]), (q[0], FRONT, q[1]), (q[0], BACK, q[1]), (p[0], BACK, p[1])], "wall_white_dk")
    for s in (-1, 1):
        inner = Wall(part, (s * ARCH, BACK if s > 0 else FRONT), (s * ARCH, FRONT if s > 0 else BACK))
        inner.panel(0, inner.long, .35, SPRING, "wall_white")
        inner.panel(0, inner.long, 0, .35, "wall_white_dk", .01)
        for u in (3.2, 7.6):                          # blind niches with plaques
            shape(inner, round_top(u - .8, u + .8, .3, 2.7, .6), "wall_white_dk", .012)
            plaques(inner, u - .65, u + .65, .45, 2, 1.2, .85, int(u * 9) + s, 0, 0, 0)
        side = Wall(part, (s * BLOCK, FRONT if s > 0 else BACK), (s * BLOCK, BACK if s > 0 else FRONT))
        side.panel(0, side.long, 0, TOP + .3, "wall_white")
    part.box((BLOCK * 2 + .16, BACK - FRONT + .16, .30), (0, (BACK + FRONT) / 2, TOP + .02), "wall_white_dk")
    part.box((BLOCK * 2 + .62, BACK - FRONT + .62, .20), (0, (BACK + FRONT) / 2, TOP + .28), "wall_white", .05)
    # The pediment: a curve on each side, a round top, and our own hourglass in the middle.
    base = TOP + .38
    curve = [(1.95, 0), (1.92, .22), (1.50, .30), (1.18, .52), (.98, .86), (.90, 1.25)]
    outline = [(x, z) for x, z in curve] + [(-x, z) for x, z in reversed(curve)]
    for y in (FRONT + .55, BACK - .05):
        part.prism(outline, .5, kit.frame((0, y, base), (1, 0, 0), (0, 0, 1)), "wall_white")
        part.box((2.16, .74, .14), (0, y - .25, base + 1.30), "wall_white_dk", .03)
        cap = [(1.02 * math.cos(math.pi * k / 8), .46 * math.sin(math.pi * k / 8)) for k in range(9)]
        part.prism(cap, .62, kit.frame((0, y + .06, base + 1.37), (1, 0, 0), (0, 0, 1)), "wall_white")
    y = FRONT + .05
    glass = Wall(part, (-1, y), (1, y), base)
    for pts in ([(.70, .98), (1.30, .98), (1.0, .60)], [(1.0, .60), (1.30, .22), (.70, .22)]):
        shape(glass, pts[::-1] if pts[0][1] > .9 else pts[::-1], "stone", .02)
    for v in (.16, .98):
        glass.panel(.62, 1.38, v, v + .07, "stone_dk", .03)
    for s in (-1, 1):                                 # wings of the hourglass
        for k in range(3):
            a, b = 1 + s * .36, 1 + s * (.98 - .14 * k)
            pts = [(a, .74 - .13 * k), (b, .86 - .15 * k), (a, .84 - .13 * k)]
            shape(glass, pts if s > 0 else pts[::-1], "stone", .02)
        for yy in (FRONT + .30, BACK - .30):          # pinnacles
            part.box((.56, .56, .62), (s * 2.10, yy, base + .31), "wall_white", .02)
            part.box((.70, .70, .12), (s * 2.10, yy, base + .68), "wall_white_dk", .02)
            part.lathe([(.30, 0), (.26, .14), (.02, 1.0)], 4, (s * 2.10, yy, base + .74), "wall_white")
    top = base + 1.80
    part.box((.34, .34, .20), (0, FRONT + .3, top + .08), "wall_white", .03)
    part.box((.13, .13, 1.15), (0, FRONT + .3, top + .72), "stone_lt")
    part.box((.74, .13, .13), (0, FRONT + .3, top + .90), "stone_lt")
    for x, z in ((-.40, .90), (.40, .90), (0, 1.32)):                         # clover ends
        part.lathe([(.12, -.07), (.15, 0), (.12, .07)], 6, (x, FRONT + .3, top + z), "stone_lt", axis="Y")
    # The fan of scrolls over the iron gate.
    y = FRONT + .75
    part.box((ARCH * 2, .07, .12), (0, y, SPRING - .02), "iron")
    for k in range(1, 8):
        a = math.pi * k / 8
        bar(part, (.42 * math.cos(a), y, SPRING + .42 * math.sin(a)), (ARCH * math.cos(a), y, SPRING + ARCH * math.sin(a)), .016, "iron")
    for r in (.42, .86, ARCH - .03):
        for k in range(10):
            a, b = math.pi * k / 10, math.pi * (k + 1) / 10
            bar(part, (r * math.cos(a), y, SPRING + r * math.sin(a)), (r * math.cos(b), y, SPRING + r * math.sin(b)), .018, "iron")
    # The grooved walls and what stands before them.
    for s in (-1, 1):
        glazed = s > 0
        wall = Wall(part, (BLOCK, 0), (WING, 0)) if glazed else Wall(part, (-WING, 0), (-BLOCK, 0))
        middle = PORCH - BLOCK if glazed else WING - PORCH
        hole = [(middle - 1.55, middle + 1.55, 0, 2.7)] if glazed else []
        pierced(wall, 0, wall.long, 4.5, hole, "wall_white", ("wall_white_dk", .5))
        for k in range(9):
            v = .92 + .42 * k
            for a, b in ((0, middle - 1.55), (middle + 1.55, wall.long)) if glazed and v < 2.7 else ((0, wall.long),):
                wall.panel(a, b, v - .022, v + .022, "stone_lt", .008)
        wall.slab(0, wall.long, 4.18, 4.32, "wall_white_dk", .10)
        wall.slab(0, wall.long, 4.36, 4.56, "wall_white", .30, -.3, .03)
        # A lamp of iron on the wall.
        u = .75 if glazed else wall.long - .75
        wall.slab(u - .03, u + .03, 3.0, 3.5, "iron", .10)
        for k in (-1, 0, 1):
            part.box((.17, .17, .24), wall.at(u + .28 * k, 3.36 - .12 * abs(k), .34), "iron", .03)
        bar(part, wall.at(u, 3.12, .1), wall.at(u, 3.2, .34), .02, "iron")
        # Portico.
        x0, x1, deep, tall = s * PORCH - 1.9, s * PORCH + 1.9, 2.3, 3.2
        for k in range(4):
            column(part, x0 + .2 + 3.4 * k / 3, -deep + .2, tall, .17, "stone", 8)
        for x in (x0 + .2, x1 - .2):
            part.box((.30, .16, tall), (x, -.08, tall / 2), "stone")
        fronts = [Wall(part, (x0 + .05, -deep + .05), (x1 - .05, -deep + .05)), Wall(part, (x1 - .05, -deep + .05), (x1 - .05, 0)), Wall(part, (x0 + .05, 0), (x0 + .05, -deep + .05))]
        part.box((3.9, deep + .1, .42), (s * PORCH, -deep / 2, tall + .21), "wall_white_dk")
        part.box((4.36, deep + .33, .16), (s * PORCH, -deep / 2 - .11, tall + .50), "wall_white", .03)
        part.box((4.0, deep + .15, .34), (s * PORCH, -deep / 2 - .02, tall + .75), "wall_white")
        for k in range(18):                           # teeth of the frieze
            fronts[0].panel(.12 + .2 * k, .22 + .2 * k, tall + .14, tall + .34, "wall_white", .10)
        for k in range(3):
            a = .32 + 3.4 * k / 3
            balustrade(fronts[0], a, a + .92, .0, .82, "stone_lt", -.05, -.25, .19)
        if glazed:                                    # glass behind the columns, curtains half down
            for front in fronts[:2] if glazed else ():
                front.slab(0, front.long, .0, .14, "stone_dk", -.36, -.44)
                for u in [front.long * k / 3 for k in range(4)] if front is fronts[0] else [0, front.long * .5, front.long - .06]:
                    front.slab(u, u + .06, 0, tall, "bus_grey", -.36, -.44)
        else:                                         # a shut door and a board with papers
            wall.slab(middle - .55, middle + .55, 0, 2.2, "green_wood_dk", .05, 0, .01)
            wall.slab(middle - .42, middle + .42, .3, 1.9, "green_wood", .08, 0, .01)
            wall.slab(middle + .85, middle + 1.65, 1.1, 2.0, "wood", .05)
            for k in range(3):
                wall.panel(middle + .92 + .23 * k, middle + 1.10 + .23 * k, 1.5 - .1 * (k % 2), 1.85 - .1 * (k % 2), "paper", .055)
        # The side wall of the forecourt: it slopes down to a pillar.
        x = s * WING
        rake = [(-.2, 0), (4.3, 0), (4.3, 2.9), (3.5, 2.9), (0, 4.4), (-.2, 4.4)]
        part.prism(rake, .40, kit.frame((x + .2, 0, 0), (0, -1, 0), (0, 0, 1)), "wall_white")
        part.sweep([(-.30, -.07), (.30, -.07), (.30, .07), (-.30, .07)], [(x, -4.3, 2.95), (x, -3.5, 2.95), (x, 0, 4.46)], "wall_white_dk", up=(0, 0, 1))
        part.box((.46, 4.2, .5), (x, -2.1, .25), "wall_white_dk", .02)
        part.add(pillar(3.2, .8), Matrix.Translation((x, -4.7, 0)))
    return part


def gate_glass():
    """Panes of the porter's portico."""
    part = Part()
    x0, x1, y = PORCH - 1.85, PORCH + 1.85, -2.25 + .40
    for a, b in (((x0 + .02, y), (x1 - .40, y)), ((x1 - .40, y), (x1 - .40, 0))):
        wall = Wall(part, a, b)
        for flip in (1, -1):
            quad = [wall.at(0, .14, .01 * flip), wall.at(wall.long, .14, .01 * flip), wall.at(wall.long, 3.2, .01 * flip), wall.at(0, 3.2, .01 * flip)]
            part.face(quad[::flip], "glass_lt", GLASS)
        for k in range(3):                            # blinds, some half down
            if k != 1 or wall.long > 3:
                u = wall.long * k / 3
                low = (1.7, 1.0, 2.3)[k]
                for flip in (1, -1):
                    quad = [wall.at(u + .1, low, -.08 + .01 * flip), wall.at(u + wall.long / 3 - .1, low, -.08 + .01 * flip), wall.at(u + wall.long / 3 - .1, 3.1, -.08 + .01 * flip), wall.at(u + .1, 3.1, -.08 + .01 * flip)]
                    part.face(quad[::flip], "curtain")
    return part


def lodge():
    """The porter's room behind the glazed portico: only its inside, for the gate has the rest."""
    part = Part()
    x, y, tall = LODGE[0] / 2, LODGE[1] / 2, 2.9
    floor(part, -x, -y - 2.0, x, y, .02, .6, ("brick", "brick_dk"))
    corners = [(-x, -y), (-x, y), (x, y), (x, -y)]    # seen from inside
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        holes = [(x - 1.55, x + 1.55, 0, 2.7)] if i == 3 else []
        pierced(wall, 0, wall.long, tall, holes, "wall_white_dk", ("green_wood_dk", 1.0))
        for a, b, lo, hi in holes:
            for u, flip in ((a, 1), (b, -1)):
                quad = [wall.at(u, 0, -.26), wall.at(u, 0, 0), wall.at(u, hi, 0), wall.at(u, hi, -.26)]
                part.face(quad[::-flip], "wall_white")
            part.face([wall.at(a, hi, 0), wall.at(b, hi, 0), wall.at(b, hi, -.26), wall.at(a, hi, -.26)][::-1], "wall_white")
    part.face([(-x, y, tall), (x, y, tall), (x, -y, tall), (-x, -y, tall)], "wall_white_dk")
    return part


def gate_leaf(side):
    """Half of the iron gate, turning round its hinge: solid below, bars, scrolls on top."""
    part, wide, tall = Part(), ARCH - .03, SPRING - .10
    for z in (.10, .62, 1.9, tall - .55, tall - .05):
        part.box((wide, .06, .08), (side * wide / 2, 0, z), "iron")
    part.box((wide, .03, .52), (side * wide / 2, 0, .36), "iron")
    n = 8
    for k in range(n + 1):
        x = side * (.03 + (wide - .06) * k / n)
        part.box((.035, .035, tall - .06), (x, 0, tall / 2 + .03), "iron" if k % 2 else "iron_lt")
    for k in range(3):
        c = side * wide * (k + .5) / 3
        for m in range(6):
            a, b = math.tau * m / 6, math.tau * (m + 1) / 6
            bar(part, (c + .17 * math.cos(a), 0, tall - .30 + .17 * math.sin(a)), (c + .17 * math.cos(b), 0, tall - .30 + .17 * math.sin(b)), .014, "iron")
    part.box((.12, .09, .20), (side * (wide - .08), 0, 1.15), "iron_lt", .02)
    return part


def railing(long, tall=2.2, step=.20):
    """The black railing before the forecourt: bars close together, no ornament."""
    part = Part()
    for z in (.12, tall - .25):
        part.box((long, .05, .06), (long / 2, 0, z), "iron")
    n = round(long / step)
    for k in range(n):
        part.box((.055, .055, tall), (long * (k + .5) / n, 0, tall / 2), "iron")
    return part


# -- the wall with crosses ------------------------------------------------------------------------
def cross_wall(count, unit=6.0, tall=2.7, both=True, color="wall_white"):
    """Panels of the wall on Calle 26: cream, in each a field of brick with stepped corners
    and a white disc with a cross whose arms grow wider. Brick pilasters between them."""
    part, long = Part(), count * unit
    for face in (0, 1) if both else (0,):
        wall = Wall(part, (0, -.17), (long, -.17)) if face == 0 else Wall(part, (long, .17), (0, .17))
        wall.panel(0, long, .38, tall, color)
        wall.slab(0, long, 0, .38, "wall_white_dk", .06)
        if face:
            continue
        for k in range(count):
            c, v = unit * (k + .5), 1.50
            for half, high, out in ((2.25, .46, .012), (1.75, .78, .014)):
                rows = 4 if high > .5 else 2
                for r in range(rows):
                    a, b = v - high + 2 * high * r / rows, v - high + 2 * high * (r + 1) / rows
                    wall.panel(c - half, c + half, a, b, "brick", out)
                    for m in range(4 if high > .5 else 0):      # a few bricks of another tone
                        u = c - half + 2 * half * ((r * 5 + k * 3 + m * 7) % 17 + .5) / 18
                        wall.panel(u, u + .24, a + (b - a) * .35, a + (b - a) * .65, ("brick_lt", "brick_joint")[m % 2], out + .003)
            stains(wall, unit * k + .6, unit * (k + 1) - .6, tall - .02, k + long, 4, .8)
            shape(wall, [(c + .60 * math.cos(math.tau * i / 14), v + .60 * math.sin(math.tau * i / 14)) for i in range(14)], "plate", .022)
            for q in range(4):
                a = math.pi / 2 * q
                u, w = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
                spot = lambda far, off: (c + u[0] * far + w[0] * off, v + u[1] * far + w[1] * off)
                shape(wall, [spot(.02, -.07), spot(.30, -.12), spot(.49, -.23), spot(.52, 0), spot(.49, .23), spot(.30, .12), spot(.02, .07)], "brick", .03)
        for k in range(count + 1):
            u = min(max(unit * k, .26), long - .26)
            wall.slab(u - .26, u + .26, 0, tall - .05, "brick", .12)
            wall.slab(u - .32, u + .32, tall - .12, tall + .02, "wall_white", .17)
    part.box((long, .60, .14), (long / 2, 0, tall + .06), "wall_white_dk", .03)
    part.box((long, .46, .10), (long / 2, 0, tall + .17), "brick_lt")
    return part


def plain_wall(long, tall=2.9, color="wall_white", dark="wall_white_dk", cap="brick", seed=0):
    """A whitewashed wall along +X with a coping, the same from both sides."""
    part = Part()
    part.box((long, .30, tall), (long / 2, 0, tall / 2), color)
    part.box((long, .36, .5), (long / 2, 0, .25), dark)
    count = max(1, round(long / 5))
    for k in range(count + 1):
        part.box((.4, .42, tall), (min(max(long * k / count, .2), long - .2), 0, tall / 2), dark)
    part.box((long, .56, .13), (long / 2, 0, tall + .06), cap, .02)
    for s in (-1, 1) if seed else ():                    # what the rain has done to both faces, and where plaster fell
        wall = Wall(part, (0, -.15), (long, -.15)) if s < 0 else Wall(part, (long, .15), (0, .15))
        for k in range(count):
            u0, u1 = long * k / count + .25, long * (k + 1) / count - .25
            weather(wall, u0, u1, .5, tall, seed * 7 + k + s, "stain" if k % 2 else "stone_lt", None, .7, 0, .008)
            weather(wall, u0, u1, 0, .5, seed * 9 + k + s, "lichen", "grass", 0, .42, .036)
        u, rng = long * (.22 + .2 * seed + .1 * s), random.Random(seed * 5 + s)
        ring = [(u + rng.uniform(.35, .7) * math.cos(math.tau * i / 8), 1.35 + rng.uniform(.25, .5) * math.sin(math.tau * i / 8)) for i in range(8)]
        shape(wall, ring, "lichen", .009)
        shape(wall, [(a * .8 + u * .2, b * .8 + 1.35 * .2) for a, b in ring], "brick", .012)
    return part


# -- the oval gallery ------------------------------------------------------------------------------
RING, DEEP, BAYS = (48.0, 57.5), 9.0, 80             # half its size outside, x and z; how thick it is; stretches between columns
COLUMN, WALL_OUT, WALL_IN = .32, 3.0, 6.0            # of its depth, from outside: the columns, and the core with the niches
BASE, STEP = 1.3, .3                                 # floor of the outer passage and of the inner one
BEAM_OUT, BEAM_IN = 4.42, 3.30                       # under the beams
RIDGE, LOW_IN = 6.1, BEAM_IN + .60                    # the roof: its top, and its inner edge
PASS = (20, 60, 37, 43)                              # bays where one walks through; 0 is the gate, 40 the chapel


def _arcs(steps=8000):
    spots = [(RING[0] * math.sin(math.tau * i / steps), RING[1] * math.cos(math.tau * i / steps)) for i in range(steps + 1)]
    far = [0.0]
    for (a, b), (c, d) in zip(spots, spots[1:]):
        far.append(far[-1] + math.hypot(c - a, d - b))
    return far


_ARC = _arcs()


def joint(k, inward=0.0, z=0.0):
    """A spot of the oval: `k` counts bays clockwise from the gate, `inward` goes from its
    outer edge to its middle. Its axes: x along Calle 26, y towards it."""
    want, steps = (k % BAYS) / BAYS * _ARC[-1], len(_ARC) - 1
    i = min(bisect.bisect_left(_ARC, want), steps)
    a = math.tau * i / steps
    n = V((math.sin(a) / RING[0], math.cos(a) / RING[1], 0)).normalized()
    return V((RING[0] * math.sin(a), RING[1] * math.cos(a), z)) - n * inward


def bay(k):
    """What a bay is: plain, a passage, half (behind the walls of the gate) or none."""
    k = (k + 40) % BAYS - 40
    return "none" if k in (0, 39, -39, -40) else "half" if abs(k) < 3 else "pass" if k % BAYS in PASS else "plain"


def terrace(k):
    """Near the gate and the chapel the inner half has a flat roof with a white balustrade."""
    k = (k + 40) % BAYS - 40
    return abs(k) < 6 or abs(k) > 33


def twin(n):
    """The stretch across the oval, if it is the same turned half round."""
    same = all((bay(4 * n + i), terrace(4 * n + i)) == (bay(4 * n + 40 + i), terrace(4 * n + 40 + i)) for i in range(-1, 5))
    return (n + 10) % 20 if same else None


def gallery(n):
    """Four bays of the oval. Outside a white base with a row of niches, and on it columns
    before four rows more; inside the same one step up. Clay tiles over both."""
    part, rng = Part(), random.Random(n + 3)
    tiles = ("clay_a", "clay_a", "clay_a", "clay_a", "clay_a", "clay_a", "clay_c", "clay_b")
    for k in range(4 * n, 4 * n + 4):
        kind = bay(k)
        if kind == "none":
            continue
        a, b, flat = k - .5, k + .5, terrace(k)

        def up(i0, z0, i1, z1, color, flip=False, a=a, b=b):
            quad = [joint(a, i1, z1), joint(b, i1, z1), joint(b, i0, z0), joint(a, i0, z0)]
            part.face(quad[::-1] if flip else quad, color)

        def standing(i, z0, z1, color, inside=False, a=a, b=b):
            quad = [joint(b, i, z0), joint(a, i, z0), joint(a, i, z1), joint(b, i, z1)]
            part.face(quad[::-1] if inside else quad, color)
        # Roof: rows of tiles, eaves of dark wood.
        middle = (a + b) / 2
        if kind != "half":
            for r in range(3):
                i0, i1 = -.60 + 5.10 * r / 3, -.60 + 5.10 * (r + 1) / 3
                z0, z1 = 4.92 + (RIDGE - 4.92) * r / 3, 4.92 + (RIDGE - 4.92) * (r + 1) / 3
                up(i0, z0, i1, z1, rng.choice(tiles), a=a, b=middle)
                up(i0, z0, i1, z1, rng.choice(tiles), a=middle, b=b)
            up(-.60, 4.78, WALL_OUT, 5.45, "wood_dk", True)
            standing(-.60, 4.78, 4.93, "wood_dk")
        if flat:
            up(4.5 if kind != "half" else .1, BEAM_IN + .66, 9.1, BEAM_IN + .66, "zocalo_grey")
            if kind != "half":
                standing(4.5, BEAM_IN + .66, RIDGE, "wall_white_dk", True)
        else:
            for r in range(3):
                i1, i0 = 9.55 - 5.05 * r / 3, 9.55 - 5.05 * (r + 1) / 3
                z1, z0 = LOW_IN + (RIDGE - LOW_IN) * r / 3, LOW_IN + (RIDGE - LOW_IN) * (r + 1) / 3
                up(i0, z0, i1, z1, rng.choice(tiles), a=a, b=middle)
                up(i0, z0, i1, z1, rng.choice(tiles), a=middle, b=b)
            up(WALL_IN, 5.2, 9.55, LOW_IN - .13, "wood_dk", True)
            standing(9.55, LOW_IN - .13, LOW_IN + .01, "wood_dk", True)
        # Beams on the columns, and ceilings.
        spot = lambda j, i: tuple(joint(j, i)[:2])
        outer, inner = Wall(part, spot(b, COLUMN), spot(a, COLUMN)), Wall(part, spot(a, DEEP - COLUMN), spot(b, DEEP - COLUMN))
        if kind != "half":
            outer.slab(-.02, outer.long + .02, BEAM_OUT, BEAM_OUT + .40, "wall_white", .20, -.20)
            up(COLUMN + .2, BEAM_OUT + .02, WALL_OUT, BEAM_OUT + .02, "wall_white_dk", True)
        inner.slab(-.02, inner.long + .02, BEAM_IN, BEAM_IN + .46, "wall_white", .20, -.20)
        if flat:
            inner.slab(-.02, inner.long + .02, BEAM_IN + .50, BEAM_IN + .68, "wall_white_dk", .42, -.3, .03)
            balustrade(inner, 0, inner.long, BEAM_IN + .68, .74, "wall_white", .14, -.10, .38)
            part.box((.34, .34, .86), joint(b, DEEP - COLUMN, BEAM_IN + 1.1), "wall_white", .02)
        up(WALL_IN, BEAM_IN + .02, DEEP - COLUMN - .2, BEAM_IN + .02, "wall_white_dk", True)
        # Columns stand on the joints; each bay has the one at its end, and its first if nobody else has it.
        for j in (b, a) if bay(k - 1) == "none" or (kind != "half" and bay(k - 1) == "half") else (b,):
            if kind != "half":
                p = joint(j, COLUMN)
                low = kind == "pass" and bay(k + 1 if j == b else k - 1) == "pass"
                column(part, p.x, p.y, BEAM_OUT - (0 if low else BASE), .19, "wall_white", 8, 0 if low else BASE)
            if j == b or bay(k - 1) == "none":
                p = joint(j, DEEP - COLUMN)
                column(part, p.x, p.y, BEAM_IN - STEP, .19, "wall_white", 8, STEP)
        if kind != "half" and k % 2:                  # a brown pipe
            p, q = joint(b, -.32, .1), joint(b, -.06, 3.9)
            bar(part, p, q, .05, "wood_dk")
            bar(part, q, joint(b, -.5, 4.8), .05, "wood_dk")
        if kind == "pass":
            continue
        # Floors, the base with its niches, and the core with four rows on both sides.
        for i0, i1, z in ((0, WALL_OUT, BASE), (WALL_IN, DEEP, STEP)) if kind == "plain" else ((WALL_IN, DEEP, STEP),):
            for c in (0, 1):
                m0, m1 = a + .5 * c, a + .5 * (c + 1)
                up(i0, z, (i0 + i1) / 2, z, "slab_b" if (c + k) % 2 else "stone_lt", a=m0, b=m1)
                up((i0 + i1) / 2, z, i1, z, "stone_lt" if (c + k) % 2 else "slab_b", a=m0, b=m1)
        standing(DEEP, 0, STEP, "stone_lt", True)
        back = Wall(part, spot(a, WALL_IN), spot(b, WALL_IN))
        back.panel(0, back.long, 0, 4.4, "wall_white")
        plaques(back, .10, back.long - .10, STEP + .10, 4, .86, .71, 500 + k, .012, .09, .30)
        weather(back, .05, back.long - .05, STEP, BEAM_IN, k + 40, "stain", "lichen", .36, .22)
        stains(back, .2, back.long - .2, BEAM_IN, k + 900, 3, .7)
        if kind == "half":
            continue
        front = Wall(part, spot(b, WALL_OUT), spot(a, WALL_OUT))
        front.panel(0, front.long, BASE, 4.6, "wall_white")
        plaques(front, .10, front.long - .10, BASE + .12, 4, .86, .74, 100 + k, .012, .10, .35)
        weather(front, .05, front.long - .05, BASE, 4.42, k + 70, "stain", "lichen", .42, .16)
        base = Wall(part, spot(b, 0), spot(a, 0))
        base.panel(0, base.long, 0, BASE, "wall_white")
        base.slab(0, base.long, 0, .16, "wall_white_dk", .10)
        base.slab(0, base.long, BASE - .12, BASE + .01, "wall_white", .07)
        plaques(base, .35, base.long - .35, .22, 1, 1.10, .96, 300 + k, .02, .08, .75)
        base.slab(-.32, .32, 0, BASE + .01, "wall_white", .12, 0, .02)
        for m0, m1 in ((.34, base.long / 2), (base.long / 2, base.long - .34)):
            weather(base, m0, m1, .16, BASE - .12, k * 2 + (m0 > 1), "stain", "grass" if k % 4 else "earth", .24, .26)
        # Where the next bay has no walls, this one ends in one of its own.
        for j, s, other in ((b, 1, bay(k + 1)), (a, -1, bay(k - 1))):
            if other == "plain" or other == kind:
                continue
            for i0, i1, z in ((0, WALL_OUT, BASE), (WALL_OUT, WALL_IN, 5.3), (WALL_IN, DEEP, STEP)):
                if other == "half" and i0 >= WALL_IN:
                    continue
                quad = [joint(j, i1, 0), joint(j, i0, 0), joint(j, i0, z), joint(j, i1, z)]
                part.face(quad if s > 0 else quad[::-1], "wall_white")
            if other in ("none", "half"):              # the end of the roof
                ring = [joint(j, 9.5 if not flat else 4.5, LOW_IN - .1), joint(j, -.55, 4.8), joint(j, 4.5, RIDGE - .02)]
                part.face(ring if s > 0 else ring[::-1], "wall_white_dk")
    return part


def little_stairs(wide=1.6):
    """Five steps up to the outer passage, between white cheeks. The top is at y 0."""
    part = Part()
    for k in range(5):
        z = BASE * (k + 1) / 5
        part.box((wide, .30, z), (0, -.30 * (5 - k) + .15, z / 2), "stone_lt" if k % 2 else "slab_c")
    for s in (-1, 1):
        outline = [(0, 0), (1.62, 0), (1.62, .35), (.15, BASE + .42), (0, BASE + .42)]
        part.prism(outline, .20, kit.frame((s * (wide / 2 + .1) + .1, 0, 0), (0, -1, 0), (0, 0, 1)), "wall_white")
    return part


# -- straight galleries along the walls ------------------------------------------------------------------
def long_gallery(count, seed=1, unit=4.1, deep=5.2, back="wall_white_dk"):
    """The same niches along a wall: `count` bays, its front to -Y, its back plain."""
    part, rng, long = Part(), random.Random(seed), count * unit
    x, y = long / 2, deep / 2
    front, core, tall = Wall(part, (-x, -y), (x, -y)), Wall(part, (-x, 0), (x, 0)), 3.95
    core.panel(0, long, STEP, tall + .2, "wall_white")
    for r in range(2):
        for k in range(count * 2):
            u, v = -x + unit * k / 2, -x + unit * (k + 1) / 2
            y0, y1, z0, z1 = -y - .5 + (y + .5) * r / 2, -y - .5 + (y + .5) * (r + 1) / 2, 4.3 + .6 * r, 4.3 + .6 * (r + 1)
            part.face([(u, y0, z0), (v, y0, z0), (v, y1, z1), (u, y1, z1)], rng.choice(("clay_a", "clay_b", "clay_c", "clay_a")))
            y0, y1 = (y + .3) * (1 - r / 2), (y + .3) * (1 - (r + 1) / 2)
            part.face([(v, y0, z0), (u, y0, z0), (u, y1, z1), (v, y1, z1)], rng.choice(("clay_a", "clay_b", "clay_c")))
    part.face([(-x, 0, 4.9), (x, 0, 4.9), (x, -y - .5, 4.18), (-x, -y - .5, 4.18)], "wood_dk")
    part.face([(-x, -y - .5, 4.18), (x, -y - .5, 4.18), (x, -y - .5, 4.31), (-x, -y - .5, 4.31)], "wood_dk")
    front.slab(0, long, tall, tall + .36, "wall_white", -.12, -.5)
    part.face([(-x, 0, tall + .01), (x, 0, tall + .01), (x, -y + .5, tall + .01), (-x, -y + .5, tall + .01)], "wall_white_dk")
    for k in range(count + 1):
        column(part, min(max(-x + unit * k, -x + .25), x - .25), -y + .31, tall - STEP, .19, "wall_white", 8, STEP)
    for k in range(count):
        part.face([(-x + unit * k, -y, STEP), (-x + unit * (k + 1), -y, STEP), (-x + unit * (k + 1), 0, STEP), (-x + unit * k, 0, STEP)], "slab_b" if k % 2 else "stone_lt")
        plaques(core, unit * k + .1, unit * (k + 1) - .1, STEP + .12, 4, .86, .82, seed * 90 + k, .012, .09, .3)
        weather(core, unit * k + .05, unit * (k + 1) - .05, STEP, tall, seed * 5 + k, "stain", "lichen", .45, .24)
        stains(core, unit * k, unit * (k + 1), tall, seed * 7 + k, 2, .8)
    front.panel(0, long, 0, STEP, "stone_lt")
    for s in (-1, 1):
        end = Wall(part, (x, -y), (x, y)) if s > 0 else Wall(part, (-x, y), (-x, -y))
        half = [(0, 0), (y, 0), (y, 4.9), (0, 4.3)] if s < 0 else [(y, 0), (deep, 0), (deep, 4.3), (y, 4.9)]
        shape(end, half, "wall_white", 0)
    rear = Wall(part, (x, y), (-x, y))
    rear.panel(0, long, 0, 4.3, back)
    return part


# -- the chapel -------------------------------------------------------------------------------------
CW, CD, CT, RISE, THICK = 9.4, 22.0, 7.4, 2.7, .38   # its body: width, depth, height of the walls and of the roof
FW, FT, FP, NOOK = 10.4, 9.5, 12.0, 1.5              # its front: width, eaves, tip, and how deep the portico is
CHAPEL_DOOR = (CW / 2 - 1.1, CW / 2 + 1.1, 0, 2.7)
FLOOR = .30                                          # over the paving around it


def chapel():
    """Honey-coloured in front and white behind: a wall of ashlar with a relief arch, a
    narrow window, a low portico with two short columns and red doors with iron lattice."""
    part = Part()
    y0 = -CD / 2
    lights = [(u - .4, u + .4, 4.5, 6.3) for u in (5.2, 8.6, 12.0)]
    other = [(CD - NOOK - b, CD - NOOK - a, lo, hi) for a, b, lo, hi in lights]
    body = Part()
    walls = shell(body, CW, CD - NOOK, CT, THICK, {0: [CHAPEL_DOOR], 1: lights, 3: other}, "wall_white", "wall_white_dk", ("wall_white_dk", .7), ("wood_dk", 1.1), FLOOR)
    floor(body, -CW / 2 + THICK, -(CD - NOOK) / 2, CW / 2 - THICK, (CD - NOOK) / 2 - THICK, FLOOR, 1.0, ("stone_lt", "slab_b"))
    for i in (1, 3):
        for a, b, lo, hi in lights if i == 1 else other:
            walls[i].slab(a - .12, b + .12, lo - .14, lo, "stone_lt", .10)
            for v in (lo + .6, lo + 1.2):
                walls[i].slab(a, b, v - .02, v + .02, "iron", -.16, -.21)
        stains(walls[i], .5, walls[i].long - .5, CT - .1, i, 12, 2.2)
    gables(body, CW, CD - NOOK, FLOOR + CT, RISE, THICK, "wall_white", "wall_white_dk")
    gable_roof(body, CW, CD - NOOK, FLOOR + CT, RISE, .75, .16, ("clay_a", "clay_b", "clay_c"), rows=6)
    for k in range(6):                                # trusses
        y = -(CD - NOOK) / 2 + 2 + 3.3 * k
        body.box((CW - THICK * 2, .18, .22), (0, y, FLOOR + CT - .1), "wood_dk")
        body.box((.16, .16, RISE - .1), (0, y, FLOOR + CT + RISE / 2), "wood_dk")
    part.add(body, Matrix.Translation((0, NOOK / 2, 0)))
    # The front. Portico first: a dark nook behind two columns, its doors red.
    front = Wall(part, (-FW / 2, y0), (FW / 2, y0))
    a, b, top = FW / 2 - 3.0, FW / 2 + 3.0, 3.0
    window = (FW / 2 - .52, FW / 2 + .52, 5.0, 7.4)
    gable = lambda v: max(0, (v - FT) * (FW / 2) / (FP - FT))
    stones = ("honey", "honey", "honey_lt", "honey", "honey_dk", "honey", "honey_lt", "honey")
    ashlar(front, 0, FW, 0, FT, stones, 5, .56, 1.0, [(a, b, 0, top), window])
    ashlar(front, 0, FW, FT, FP, stones, 6, .50, 1.0, slope=gable)
    back = Wall(part, (FW / 2, y0 + .55), (-FW / 2, y0 + .55))
    for hole in ((0, a, 0, FT), (b, FW, 0, FT), (a, b, top, FT)):
        back.panel(*hole, "honey_dk")
    shape(back, [(0, FT), (FW, FT), (FW / 2, FP)], "honey_dk", 0)
    for s in (-1, 1):
        side = Wall(part, (s * FW / 2, y0 if s > 0 else y0 + .55), (s * FW / 2, y0 + .55 if s > 0 else y0))
        ashlar(side, 0, .55, 0, FT, stones, 8 + s, .56, .6)
        rim = Wall(part, (s * CW / 2, y0 + .5 if s > 0 else y0 + NOOK), (s * CW / 2, y0 + NOOK if s > 0 else y0 + .5))
        rim.panel(0, rim.long, 0, 8.4, "wall_white")
        p, q = V((s * (FW / 2 + .10), y0 + .26, FT + .02)), V((0, y0 + .26, FP + .10))
        part.sweep([(-.36, -.06), (.36, -.06), (.36, .06), (-.36, .06)], [p, q], "soot", up=(0, 0, 1))
        part.face([(s * CW / 2, y0 + NOOK + .4, 8.3), (0, y0 + NOOK + .4, 10.6), (0, y0 + .5, 10.6), (s * CW / 2, y0 + .5, 8.3)][::-s], "clay_a")
    deep = Wall(part, (-3.0, y0 + NOOK), (3.0, y0 + NOOK))
    for u in ((0, 1.9), (4.1, 6.0)):                  # red frames beside the doors, dark behind
        deep.panel(*u, FLOOR, 2.9, "inside", .01)
        w = (u[1] - u[0]) / 2
        for k in range(2):
            p, q = u[0] + w * k, u[0] + w * (k + 1)
            red_door(deep, p + .02, q - .02, FLOOR, 2.86, k)
    deep.panel(1.9, 4.1, FLOOR + 2.7, 3.0, "red_light", .03)
    for u, flip in ((a, 1), (b, -1)):
        quad = [front.at(u, 0, 0), front.at(u, 0, -NOOK), front.at(u, top, -NOOK), front.at(u, top, 0)]
        part.face(quad if flip < 0 else quad[::-1], "honey_dk")
    part.face([front.at(a, top, 0), front.at(a, top, -NOOK), front.at(b, top, -NOOK), front.at(b, top, 0)], "honey_dk")
    part.box((6.0, NOOK, FLOOR), (0, y0 + NOOK / 2, FLOOR / 2), "stone_lt")
    part.box((7.4, 1.0, FLOOR / 2), (0, y0 - .5, FLOOR / 4), "stone", .02)
    for x in (-1.12, 1.12):                           # short columns with a wide capital
        part.box((.5, .5, .18), (x, y0 + .30, FLOOR + .09), "honey_dk", .03)
        part.lathe([(.23, .18), (.17, .30), (.16, 1.9), (.20, 2.0), (.30, 2.35)], 8, (x, y0 + .30, FLOOR), "honey_lt")
        part.box((.60, .52, .36), (x, y0 + .30, top - .17), "honey_dk", .04)
    front.slab(a - .30, b + .30, top, top + .40, "honey_lt", .16, 0, .02)
    front.slab(a - .45, b + .45, top + .40, top + .54, "soot", .34, 0, .03)
    front.slab(a - .28, a, 0, top, "honey_lt", .10)
    front.slab(b, b + .28, 0, top, "honey_lt", .10)
    # The relief arch and what stands on the front: birds, a plaque, a window with a flame.
    arch_band(front, FW / 2, 4.45, 3.30, 3.78, ("honey_dk", "honey", "honey_lt", "honey"), .12, 14)
    for u in (FW / 2 - 3.54, FW / 2 + 3.54):
        front.slab(u - .36, u + .36, 4.02, 4.45, "honey_dk", .30, 0, .03)
    for u0, u1, v0, v1 in ((window[0] - .13, window[0], 4.9, 7.5), (window[1], window[1] + .13, 4.9, 7.5), (window[0] - .13, window[1] + .13, 7.4, 7.54), (window[0] - .2, window[1] + .2, 4.84, 5.0)):
        front.slab(u0, u1, v0, v1, "honey_dk", .08)
    pane = Wall(part, (-.52, y0 + .22), (.52, y0 + .22))
    for r in range(4):
        for c in range(2):
            pane.panel(.52 * c + .02, .52 * (c + 1) - .02, 5.0 + .6 * r + .02, 5.6 + .6 * r - .02, ("bus_red_dk", "zocalo_green", "zocalo_blue", "bus_red_dk", "wall_ochre_dk", "zocalo_red")[(r * 3 + c * 2) % 6])
    for size, color, out in ((1.0, "amber", .012), (.6, "yellow_lt", .02)):
        shape(pane, [(.52, 5.5), (.52 + .26 * size, 5.95), (.52 + .12 * size, 6.2 + .2 * size), (.52, 6.3 + .55 * size), (.52 - .14 * size, 6.2 + .1 * size), (.52 - .26 * size, 5.95)], color, out)
    for u, v, s in ((2.0, 9.0, 1.0), (2.75, 9.35, .8), (2.55, 8.6, .7)):
        for m in (-1, 1):
            wing = [(u, v), (u + m * .62 * s, v + .34 * s), (u + m * .30 * s, v + .02 * s), (u + m * .06 * s, v - .14 * s)]
            shape(front, wing if m < 0 else wing[::-1], "honey_lt", .06)
            shape(front, [(p[0] + .04, p[1] - .05) for p in (wing if m < 0 else wing[::-1])], "soot", .02)
    front.slab(FW / 2 + 1.3, FW / 2 + 2.9, 8.55, 9.45, "honey_lt", .10, 0, .03)
    front.panel(FW / 2 + 1.45, FW / 2 + 2.75, 8.7, 9.3, "honey_dk", .105)
    for k in range(3):
        stripe(front, (FW / 2 + 1.65 + .2 * k, 8.82), (FW / 2 + 1.95 + .2 * k, 9.18), .05, "honey_lt", .11)
    for u0, u1, v, n in ((.2, 3.2, 9.4, 7), (7.2, 10.2, 9.4, 7), (1.4, 9.0, 3.0, 5), (.1, 1.4, 4.0, 3), (9.0, 10.3, 4.0, 3)):
        stains(front, u0, u1, v, int(u0 * 10 + v), n, 1.4, "honey_dk" if n < 7 else "lichen", .014)
    # A small white belfry behind the tip.
    y = y0 + 1.3
    for s in (-1, 1):
        part.box((.42, .5, 2.2), (s * .74, y, 12.1), "wall_white", .02)
    part.box((2.1, .7, .2), (0, y, 11.1), "wall_white_dk", .03)
    part.box((2.1, .7, .18), (0, y, 13.2), "wall_white_dk", .03)
    part.prism([(-1.0, 0), (1.0, 0), (.5, .5), (0, .66), (-.5, .5)], .5, kit.frame((0, y + .25, 13.28), (1, 0, 0), (0, 0, 1)), "wall_white")
    part.lathe([(.34, 0), (.28, .12), (.22, .40), (.14, .55), (.04, .60)], 8, (0, y, 12.2), "yellow_dk")
    part.box((1.1, .07, .07), (0, y, 12.84), "wood_dk")
    cross(part, (0, y, 13.9), .8, .5, .08, "iron")
    return part


def red_door(wall, u0, u1, v0, v1, seed=0):
    """A red leaf with an iron lattice and little pale leaves on it."""
    for a, b, lo, hi in ((u0, u0 + .09, v0, v1), (u1 - .09, u1, v0, v1), (u0, u1, v0, v0 + .3), (u0, u1, v1 - .1, v1), (u0, u1, v0 + 1.3, v0 + 1.38)):
        wall.panel(a, b, lo, hi, "bus_red_dk", .035)
    for k in range(3):
        for (lo, hi) in ((v0 + .3, v0 + 1.3), (v0 + 1.38, v1 - .1)):
            a, b = u0 + .09 + (u1 - u0 - .18) * k / 3, u0 + .09 + (u1 - u0 - .18) * (k + 1) / 3
            stripe(wall, (a, lo), (b, hi), .025, "iron_lt", .03)
            stripe(wall, (b, lo), (a, hi), .025, "iron_lt", .03)
            c, m = (a + b) / 2, (lo + hi) / 2 + (.12 if (k + seed) % 2 else -.12)
            shape(wall, [(c - .04, m - .10), (c + .05, m - .03), (c + .04, m + .11), (c - .05, m + .04)], "bus_grey", .036)


def chapel_leaf(side):
    """One of the two doors that open."""
    part, wide, tall = Part(), 1.09, 2.66
    c = side * wide / 2
    for x, w in ((side * .05, .10), (side * (wide - .05), .10)):
        part.box((w, .06, tall), (x, 0, tall / 2), "bus_red_dk")
    for z, h in ((.16, .32), (1.36, .09), (tall - .05, .10)):
        part.box((wide, .06, h), (c, 0, z), "bus_red_dk")
    for k in range(3):
        a, b = side * (.10 + .30 * k), side * (.40 + .30 * k)
        for lo, hi in ((.32, 1.32), (1.40, tall - .1)):
            bar(part, (a, 0, lo), (b, 0, hi), .014, "iron_lt")
            bar(part, (b, 0, lo), (a, 0, hi), .014, "iron_lt")
    part.box((.05, .16, .22), (side * (wide - .06), 0, 1.1), "iron")
    return part


def panes(seed=1):
    """Coloured glass of the chapel's windows; nothing shines through it when light is baked."""
    part, rng = Part(), random.Random(seed)
    y0, y1 = -CD / 2 + NOOK, CD / 2
    for s, a, b in ((1, (CW / 2, y0), (CW / 2, y1)), (-1, (-CW / 2, y1), (-CW / 2, y0))):
        wall = Wall(part, a, b, FLOOR)
        for u in (5.2, 8.6, 12.0):
            u = u if s > 0 else wall.long - u
            for i in range(2):
                for j in range(3):
                    if rng.random() < .15:
                        continue
                    p, q = u - .4 + .4 * i, 4.5 + .6 * j
                    color = rng.choice(("wall_blue", "wall_blue_dk", "yellow", "cart_green", "glass_lt"))
                    for out, flip in ((-.18, 1), (-.19, -1)):
                        quad = [wall.at(p, q, out), wall.at(p + .4, q, out), wall.at(p + .4, q + .6, out), wall.at(p, q + .6, out)]
                        part.face(quad[::flip], color, GLASS)
    return part


def pew():
    part = Part()
    part.box((2.9, .40, .06), (0, 0, .45), "wood", .01)
    part.box((2.9, .06, .50), (0, .21, .74), "wood_lt", .01, turn=Matrix.Rotation(math.radians(-8), 3, "X"))
    for x in (-1.40, 0, 1.40):
        part.box((.07, .46, .46), (x, .02, .23), "wood_dk")
        part.box((.07, .07, .60), (x, .22, .66), "wood_dk")
    part.box((2.9, .18, .05), (0, .48, .16), "wood_dk")
    return part


def chapel_step():
    """The step under the altar: one walks on it."""
    part = Part()
    part.box((5.4, 2.3, .16), (0, .1, .08), "stone_lt", .03)
    return part


def chapel_altar():
    part = Part()
    part.box((2.3, .80, .84), (0, .1, .58), "wall_white", .03)
    part.box((2.6, 1.0, .09), (0, .1, 1.045), "stone_lt", .02)
    part.box((1.1, 1.02, .02), (0, .1, 1.10), "canvas")
    part.box((1.1, .02, .5), (0, -.42, .85), "canvas")
    cross(part, (0, 1.05, .16), 3.4, 1.9, .20, "wood_dk")
    for s in (-1, 1):
        part.box((.5, .5, .95), (s * 2.1, .3, .63), "wood", .02)
        vase(part, (s * 2.1, .3, 1.10), 3 + s, s > 0, "steel", .34)
    return part


def altar(seed=1):
    """What stands at the back of a mausoleum: a shelf of marble with a cross and flowers."""
    part = Part()
    part.box((1.3, .42, .82), (0, 0, .41), "stone_lt", .03)
    part.box((1.5, .54, .08), (0, 0, .86), "wall_white", .02)
    cross(part, (0, .12, .90), .55, .34, .06, "wood")
    vase(part, (-.5, 0, .90), seed, True, size=.17)
    vase(part, (.52, .04, .90), seed + 1, seed % 2 == 0, size=.17)
    return part


# -- mausoleums ---------------------------------------------------------------------------------
FAMILIES = ("ROSALVA", "TINOCAL", "MONTELIBRE", "CASTROVIEJO", "VILLARRUBIA", "DEL ROBLE", "PIEDRALTA", "SANTAFLOR", "ARIZALA", "LUMBRERAS",
            "CORZUELO", "BELARMINO", "ALTAMAR", "MIRAFLOR", "SOTOLARGO", "PALOBLANCO", "RIVALTA", "AGUACLARA", "VERDEJO", "TRESPALACIOS")
MW, MD, MT = 3.8, 3.9, 3.2                            # outside size of a mausoleum, and height of its walls
WAY = (1.25, 2.55, 0.0, 2.20)                         # its doorway in the front wall


def mausoleum(kind, seed, family, opened=False):
    """A family's block of stone. Kinds: 0 flat with a wide pale lattice, 1 a curved top with
    a black cross and an arched door, 2 a narrow frame of grey marble with a round gable,
    3 honey-coloured ashlar with a stepped top. With `opened` it has a room and a doorway."""
    part = Part()
    stones, plain, ledge = ((CREAM, "curtain", "soot"), (("curtain", "bone", "curtain"), "curtain", "lichen"), (GREY, "bus_grey", "stone_lt"), (("honey", "honey_dk", "honey_lt", "honey", "honey"), "honey", "soot"))[kind]
    door = WAY if opened else ((.90, 2.90, 0, 2.35), (1.35, 2.45, 0, 2.45), (1.10, 2.70, 0, 2.45), (1.30, 2.50, 0, 2.30))[kind]
    corners = [(-MW / 2, -MD / 2), (MW / 2, -MD / 2), (MW / 2, MD / 2), (-MW / 2, MD / 2)]
    if opened:
        inner = Part()
        walls = shell(inner, MW, MD, MT, .28, {0: [WAY], 2: [(1.5, 2.3, 1.75, 2.45)]}, plain, "wall_white_dk", ("lichen", .3), ("stone_dk", .3))
        part.add(inner, Matrix())
        walls = [Wall(part, corners[i], corners[(i + 1) % 4]) for i in range(4)]
        floor(part, -MW / 2 + .28, -MD / 2, MW / 2 - .28, MD / 2 - .28, .02, .55, ("slab_c", "stone_dk"))
        lid(part, MW, MD, MT, ledge, "wall_white_dk", 0, .1)
        for s, a, b in ((1, (MW / 2 - .28, 1.2), (MW / 2 - .28, -1.5)), (-1, (-MW / 2 + .28, -1.5), (-MW / 2 + .28, 1.2))):
            side = Wall(part, a, b)
            niches(side, .05, side.long - .05, .5, 3, .9, .70, seed * 9 + s, .5, .1)
        for x in (1.57, 1.9, 2.23):
            walls[2].slab(x - .015, x + .015, 1.75, 2.45, "iron", -.12, -.16)
    else:
        walls = [Wall(part, corners[i], corners[(i + 1) % 4]) for i in range(4)]
    for i, wall in enumerate(walls):                  # every face of cut stone, a little out of the plain wall
        holes = [door] if i == 0 else [(1.5, 2.3, 1.75, 2.45)] if i == 2 and opened else []
        if i == 0 and not opened:
            holes = []
        ashlar(wall, 0, wall.long, .0, MT, stones, seed * 5 + i, (.62, .8, .8, .46)[kind], (.8, 1.3, .7, .9)[kind], holes, .015 if opened else 0)
        weather(wall, .06, wall.long - .06, 0, MT - .02, seed * 4 + i, ("stain", "lichen", "stone", "honey_dk")[kind], "grass" if (seed + i) % 3 else "earth", .75 if i else .30, .55 if i else .22, .032)
        stains(wall, .1, wall.long - .1, MT - .02, seed + i, 5 if i else 3, 1.2, ("stain", "stain", "stone", "honey_dk")[kind] if (seed + i) % 4 else "lichen", .03)
    front = walls[0]
    if not opened:
        grille(front, *door, "bus_grey" if kind in (0, 2) and seed % 2 == 0 else "iron_lt", "inside", .02, kind == 1, "bus_grey" if kind != 0 else None, kind != 1)
        if seed % 3 == 0:                             # a chain round the bars
            c = (door[0] + door[1]) / 2
            front.slab(c - .2, c + .2, 1.05, 1.12, "steel_dk", .12, .06)
            front.slab(c - .07, c + .07, .86, 1.04, "yellow_dk", .13, .06, .02)
    c = MW / 2
    if kind == 0:                                     # lines beside the name, thin black ledge, a step
        front.panel(c - .75, c + .75, 2.48, 3.02, plain, .035)
        for k in range(4):
            for a, b in ((.12, c - .82), (c + .82, MW - .12)):
                front.panel(a, b, 2.50 + .13 * k, 2.53 + .13 * k, "lichen", .035)
        front.words("FAMILIA", c, 2.88, .15, "ink", .045, weight=1.1)
        front.words(family, c, 2.64, .19 if len(family) < 9 else .13, "ink", .045, weight=1.1)
        part.box((MW + .16, MD + .16, .10), (0, 0, MT + .05), ledge, .02)
        part.box((1.9, .5, .14), (0, -MD / 2 - .25, .07), "stone_lt", .02)
    elif kind == 1:
        for s in (-1, 1):
            for k in range(3):                        # plaques with a small cross
                if (seed + k + s) % 4:
                    u = c + s * 1.05
                    v = .75 + .72 * k
                    front.panel(u - .24, u + .24, v, v + .5, ("honey", "bone", "bus_grey")[(seed + k) % 3], .03)
                    front.panel(u - .015, u + .015, v + .2, v + .44, "ink", .036)
                    front.panel(u - .07, u + .07, v + .34, v + .37, "ink", .036)
        front.words(family, c, 2.80, .20 if len(family) < 10 else .15, "ink", .04, weight=1.1)
        part.box((MW + .20, MD + .20, .12), (0, 0, MT + .06), ledge, .02)
        for s in (-1, 1):
            part.box((.7, .42, .40), (s * (c - .38), -MD / 2 + .22, MT + .32), plain, .02)
        arc = [(.95 * math.cos(math.pi * k / 8), .62 * math.sin(math.pi * k / 8)) for k in range(9)]
        part.prism(arc, .42, kit.frame((0, -MD / 2 + .43, MT + .12), (1, 0, 0), (0, 0, 1)), plain)
        part.box((2.2, .5, .06), (0, -MD / 2 + .22, MT + .13), ledge)
        cross(part, (0, -MD / 2 + .22, MT + .70), .72, .46, .10, "ink")
    elif kind == 2:
        for a, b in ((.55, .85), (MW - .85, MW - .55)):
            front.slab(a, b, 0, MT + .15, "bus_grey", .16, 0, .02)
        front.slab(.55, MW - .55, 2.62, 3.12, "bus_grey", .10, 0, .02)
        front.panel(c - .7, c + .7, 2.70, 3.04, "paper", .105)
        front.words(family, c, 2.87, .16 if len(family) < 10 else .12, "ink", .11, weight=1.1)
        part.box((MW + .06, MD + .06, .12), (0, 0, MT + .06), "stone")
        arc = [(1.38 * math.cos(math.pi * k / 8), .70 * math.sin(math.pi * k / 8)) for k in range(9)]
        part.prism(arc, .34, kit.frame((0, -MD / 2 + .20, MT + .15), (1, 0, 0), (0, 0, 1)), "stone_lt")
        cross(part, (0, -MD / 2 + .03, MT + .80), .75, .46, .11, "stone_lt")
        part.box((2.4, .55, .12), (0, -MD / 2 - .28, .06), "bus_grey", .02)
    else:
        front.slab(.0, MW, 2.52, 2.96, "honey_lt", .10, 0, .02)
        front.words(family, c, 2.74, .22 if len(family) < 10 else .16, "soot", .105, weight=1.1)
        for a, b in ((door[0] - .2, door[0]), (door[1], door[1] + .2)):
            front.slab(a, b, 0, 2.40, "honey_lt", .10, 0, .02)
        front.slab(door[0] - .2, door[1] + .2, 2.30, 2.50, "honey_lt", .13, 0, .02)
        part.box((MW + .22, MD + .22, .16), (0, 0, MT + .08), ledge, .03)
        part.box((2.3, .5, .42), (0, -MD / 2 + .25, MT + .37), "honey", .03)
        part.box((1.2, .5, .34), (0, -MD / 2 + .25, MT + .75), "honey_lt", .03)
        part.lathe([(.16, 0), (.16, .08)], 9, (0, -MD / 2 + .0, MT + .75), "honey_dk", axis="Y", turn=Z(180))
    if not opened and seed % 4 == 1:
        vase(part, (-.95, -MD / 2 - .24, 0), seed, seed % 8 != 1, size=.26)
    return part


def twin_vault(seed=1):
    """The large kind at the avenue: honey-coloured, two arched doors, a curved top with a wreath."""
    part, w, d, tall = Part(), 6.6, 4.6, 3.4
    corners = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    stones = ("honey", "honey_lt", "honey_dk", "honey", "honey", "honey")
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        ashlar(wall, 0, wall.long, .3, tall, stones, seed + i, .48, 1.0)
        wall.slab(-.08, wall.long + .08, 0, .36, "honey_dk", .12, 0, .03)
        weather(wall, .06, wall.long - .06, .36, tall, seed + i, "soot" if i % 2 else "honey_dk", "grass", .5, .35, .022)
        stains(wall, .2, wall.long - .2, tall, seed + i, 7, 1.5, "honey_dk", .02)
        if i == 0:
            for u in (2.0, 4.6):
                grille(wall, u - .62, u + .62, .36, 2.62, "iron_lt", "inside", .02, True, "steel", True)
                arch_band(wall, u, 2.0, .62, .82, ("honey_dk", "honey_lt"), .08, 8)
            wall.panel(2.2, 4.4, 2.86, 3.12, "honey_lt", .02)
    part.box((w + .3, d + .3, .18), (0, 0, tall + .09), "soot", .04)
    arc = [(1.75, 0), (1.75, .40), (1.35, .40)] + [(1.35 * math.cos(math.pi * k / 8), .40 + .85 * math.sin(math.pi * k / 8)) for k in range(1, 8)] + [(-1.35, .40), (-1.75, .40), (-1.75, 0)]
    part.prism(arc, .55, kit.frame((0, -d / 2 + .55, tall + .18), (1, 0, 0), (0, 0, 1)), "honey")
    face = Wall(part, (-1, -d / 2), (1, -d / 2), tall + .18)
    for k in range(9):
        a, b = math.tau * k / 9, math.tau * (k + 1) / 9
        stripe(face, (1 + .36 * math.cos(a), .72 + .36 * math.sin(a)), (1 + .36 * math.cos(b), .72 + .36 * math.sin(b)), .10, "honey_lt", .03)
    stripe(face, (1, .5), (1, .94), .07, "honey_dk", .03)
    stripe(face, (.85, .78), (1.15, .78), .07, "honey_dk", .03)
    return part


def columned_vault(seed=1):
    """A plain block with four half columns and a heavy beam, as beside the brick path."""
    part, w, d, tall = Part(), 5.6, 5.0, 3.5
    corners = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    stones = ("honey", "honey_lt", "honey_dk", "honey", "honey")
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        ashlar(wall, 0, wall.long, .4, tall, stones, seed + i + 20, .55, 1.1)
        wall.slab(-.1, wall.long + .1, 0, .42, "honey_lt", .18, 0, .04)
        weather(wall, .06, wall.long - .06, .42, tall, seed + i + 9, "honey_dk", "earth", .7, .4, .022)
        stains(wall, .2, wall.long - .2, tall, seed + i + 4, 8, 1.5, "honey_dk", .02)
        if i == 0:
            grille(wall, 2.15, 3.45, .42, 2.6, "iron_lt", "inside", .02, False, "steel", True)
            for u in (.45, 1.65, w - 1.65, w - .45):
                part.lathe([(.27, .42), (.27, .55), (.22, .62), (.19, tall - .3), (.25, tall - .2), (.25, tall)], 8, wall.at(u, 0, .16), "honey_lt")
    part.box((w + .5, d + .5, .5), (0, 0, tall + .25), "honey", .03)
    part.box((w + .9, d + .9, .16), (0, 0, tall + .56), "soot", .04)
    part.prism([(-w / 2 - .3, 0), (w / 2 + .3, 0), (0, .85)], d + .4, kit.frame((0, d / 2 + .2, tall + .62), (1, 0, 0), (0, 0, 1)), "honey_dk")
    return part


def niche_block(seed=1, long=4.6, deep=2.3, rows=3, shrine=True):
    """A block of niches as high as a man; on some stands a little open temple."""
    part = Part()
    tall = .35 + .62 * rows
    corners = [(-long / 2, -deep / 2), (long / 2, -deep / 2), (long / 2, deep / 2), (-long / 2, deep / 2)]
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        wall.panel(0, wall.long, 0, tall, "stain" if seed % 2 else "honey_lt")
        wall.slab(-.05, wall.long + .05, 0, .22, "lichen", .10)
        n = max(1, round(wall.long / 1.1))
        for k in range(n):
            for r in range(rows):
                a, b, v = wall.long * k / n + .06, wall.long * (k + 1) / n - .06, .30 + .62 * r
                fate = (k * 7 + r * 5 + seed * 3 + i * 2) % 11
                if fate == 0:
                    wall.panel(a, b, v + .03, v + .56, "inside", .012)
                    continue
                if fate == 4:
                    broken_stone(wall, (a + b) / 2, (b - a) / 2, v + .03, v + .56, "bone", k + r * 9 + seed, .016)
                    continue
                wall.panel(a, b, v + .03, v + .56, ("bone", "stone_lt", "bone", "paper", "slab_c")[(k * 3 + r * 2 + seed + i) % 5], .015)
                wall.panel((a + b) / 2 - .2, (a + b) / 2 + .2, v + .34, v + .37, "stone_dk", .02)
        weather(wall, .04, wall.long - .04, .22, tall, seed * 3 + i, "lichen", "grass", .5, .34, .026)
        stains(wall, .1, wall.long - .1, tall, seed + i, 4, .8, "lichen", .025)
    part.box((long + .24, deep + .24, .14), (0, 0, tall + .07), "soot", .03)
    if shrine:
        z = tall + .14
        part.box((1.5, 1.3, .28), (0, 0, z + .14), "stone_lt", .03)
        for x in (-.5, .5):
            for y in (-.4, .4):
                part.lathe([(.11, 0), (.08, .1), (.07, 1.0), (.11, 1.1)], 6, (x, y, z + .28), "bus_grey")
        part.box((.34, .30, .8), (0, 0, z + .68), "stone", .05, taper=(.5, .5))
        part.box((1.5, 1.3, .14), (0, 0, z + 1.45), "stone_lt", .02)
        gable_roof(part, 1.4, 1.2, z + 1.5, .55, .08, .06, ("stone_lt", "bus_grey"), "stone", "stone", 2)
        gables(part, 1.4, 1.2, z + 1.5, .55, .05, "stone_lt", "stone")
    return part


def plot(seed=1, w=4.4, d=3.4):
    """A family's ground: a stone edge, a low railing, and white marble in it."""
    part = Part()
    part.box((w, d, .34), (0, 0, .17), "lichen", .03)
    part.box((w - .5, d - .5, .06), (0, 0, .36), "grass" if seed % 2 else "stone")
    x, y = w / 2 - .12, d / 2 - .12
    for a, b in (((-x, -y), (x, -y)), ((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y))):
        wall = Wall(part, a, b, .34)
        n = round(wall.long / .24)
        for k in range(n + 1):
            u = wall.long * k / n
            wall.slab(u - .014, u + .014, 0, .82 + (.10 if k % 2 == 0 else 0), "iron", .014, -.014)
        for v in (.12, .70):
            wall.slab(0, wall.long, v, v + .035, "iron", .018, -.018)
    white, grey = ("paper", "bus_grey") if seed % 3 else ("bone", "stone_lt")
    if seed % 3 == 0:                                 # an obelisk on a cube
        part.box((1.3, 1.3, .8), (0, 0, .75), white, .04)
        part.box((1.5, 1.5, .12), (0, 0, 1.2), grey, .03)
        part.box((.62, .62, 2.2), (0, 0, 2.35), white, .02, taper=(.62, .62))
        part.lathe([(.272, 0), (.01, .3)], 4, (0, 0, 3.45), white)
    elif seed % 3 == 1:                               # a chest with a sloping lid on lion feet, all plain
        part.box((2.4, 1.3, .30), (0, .1, .53), grey, .04)
        part.box((2.0, 1.0, .75), (0, .1, 1.05), white, .05, taper=(1.1, 1.1))
        part.box((2.5, 1.35, .12), (0, .1, 1.48), grey, .03)
        part.prism([(-1.15, 0), (1.15, 0), (.7, .42), (-.7, .42)], 1.1, kit.frame((0, .65, 1.54), (1, 0, 0), (0, 0, 1)), white, .03)
        part.lathe([(.12, 0), (.26, .22), (.20, .42), (.27, .52)], 8, (0, .1, 1.96), grey)
    else:                                             # a cross on three steps
        for k in range(3):
            part.box((1.7 - .4 * k, 1.5 - .35 * k, .26), (0, .1, .49 + .26 * k), white if k % 2 else grey, .03)
        cross(part, (0, .1, 1.14), 1.9, 1.1, .20, white)
    vase(part, (w / 2 - .7, -d / 2 + .6, .38), seed, seed % 2 == 0, size=.22)
    return part


def monument(kind, seed=1):
    """A narrow grave of the avenue, 1.8 m wide and 2.6 deep, inside a low iron fence. Kinds:
    0 an urn on a tall block, 1 a cross on rough stone, 2 a little temple, 3 a broken obelisk."""
    part, rng = Part(), random.Random(seed)
    w, d = 1.8, 2.6
    pale, dark = (("bone", "stone_lt"), ("stone_lt", "stone"), ("paper", "slab_c"), ("slab_c", "stone_dk"))[(kind + seed) % 4]
    part.box((w, d, .26), (0, 0, .13), "lichen", .03)
    part.box((w - .3, d - .3, .05), (0, 0, .27), "earth" if seed % 2 else "grass")
    part.box((.86, 1.5, .16), (0, -.35, .34), dark, .03)                # the slab in front
    part.box((.70, 1.3, .05), (0, -.35, .44), pale, .02)
    y = .70
    part.box((1.1, .9, .30), (0, y, .41), dark, .04)
    if kind == 0:
        part.box((.78, .66, 1.25), (0, y, 1.18), pale, .03, taper=(.92, .92))
        part.box((.96, .84, .12), (0, y, 1.86), dark, .03)
        part.lathe([(.12, 0), (.07, .10), (.20, .34), (.22, .46), (.10, .58), (.13, .64), (.03, .78)], 8, (0, y, 1.92), pale)
    elif kind == 1:
        for k, (s, h) in enumerate(((.92, .34), (.72, .32), (.50, .30))):
            part.box((s, s * .8, h), (rng.uniform(-.05, .05), y, .72 + .31 * k), ("stone", "stone_dk", "stone_lt")[k], .08, turn=Z(rng.uniform(-14, 14)))
        cross(part, (0, y, 1.46), 1.5, .86, .17, pale)
    elif kind == 2:
        part.box((.9, .76, .60), (0, y, .86), pale, .03)
        for a in (-.32, .32):
            for b in (-.26, .26):
                part.lathe([(.09, 0), (.065, .08), (.06, .86), (.09, .94)], 6, (a, y + b, 1.16), pale)
        part.box((.22, .22, .62), (0, y, 1.47), dark, .04, taper=(.5, .5))
        part.box((.98, .84, .10), (0, y, 2.15), dark, .02)
        gable_roof(part, .92, .80, 2.2, .40, .05, .05, (pale, dark), dark, dark, 2)
        for g in (-1, 1):
            tri = [(-.46, y + g * .40, 2.2), (.46, y + g * .40, 2.2), (0, y + g * .40, 2.6)]
            part.face(tri if g < 0 else tri[::-1], pale)
    else:
        part.box((.74, .62, .62), (0, y, .87), pale, .03)
        part.box((.40, .40, 1.3), (0, y, 1.83), pale, .02, taper=(.78, .78))
        part.box((.30, .30, .16), (.03, y, 2.50), dark, .03, turn=Matrix.Rotation(.35, 3, "Y"))
        part.box((.30, .30, .85), (.42, -.25, .60), pale, .02, turn=Matrix.Rotation(1.45, 3, "Y"))      # what fell from it
    x0, y0 = w / 2 - .08, d / 2 - .08
    for a, b in (((-x0, -y0), (x0, -y0)), ((x0, -y0), (x0, y0)), ((x0, y0), (-x0, y0)), ((-x0, y0), (-x0, -y0))):
        wall = Wall(part, a, b, .26)
        n = round(wall.long / .27)
        for k in range(n + 1):
            if (k * 3 + seed) % 13 != 5:                 # a bar is missing here and there
                u = wall.long * k / n
                wall.slab(u - .012, u + .012, 0, .60 + (.10 if k % 2 == 0 else 0), "iron", .012, -.012)
        for v in (.08, .52):
            wall.slab(0, wall.long, v, v + .03, "iron", .014, -.014)
    vase(part, (.32, -.98, .29), seed + 3, seed % 3 != 0, size=.2)
    return part


def stele():
    """What stands in the middle of the avenue. Our own, and nobody's grave: a broken column
    on round steps, low hedges gone wild, and flowers that have dried."""
    part, rng = Part(), random.Random(8)
    part.box((3.4, 6.4, .34), (0, 0, .17), "stone", .04)
    part.box((3.0, 6.0, .08), (0, 0, .37), "earth")
    for r, z, color in ((1.35, .34, "stone_lt"), (1.05, .60, "slab_c"), (.75, .86, "stone_lt")):
        part.lathe([(r, 0), (r, .26)], 12, (0, 0, z), color)
    part.box((.95, .95, .70), (0, 0, 1.45), "slab_c", .03)
    part.box((1.12, 1.12, .12), (0, 0, 1.84), "stone_lt", .03)
    part.lathe([(.40, 0), (.40, .10), (.33, .18), (.29, 1.9)], 10, (0, 0, 1.90), "stone_lt", caps=(False, False))
    broken = [(.29 * math.cos(math.tau * k / 10 + .314), .29 * math.sin(math.tau * k / 10 + .314), 3.80 + (.0, .12, .30, .34, .22, .05, -.0, .10, .04, .0)[k]) for k in range(10)]
    ring = [(x, y, 3.80) for x, y, _ in broken]
    for k in range(10):
        m = (k + 1) % 10
        part.face([ring[k], ring[m], broken[m], broken[k]], "stone_lt")
        part.face([broken[k], broken[m], (0, 0, 3.74)], "slab_c")
    for s in (-1, 1):
        for k in range(4):
            part.box((.5, .5, rng.uniform(.45, .7)), (s * rng.uniform(.9, 1.1), s * (1.75 + .28 * k), .62), "hill_d" if k % 2 else "green_wood_dk", .12)
    for k in range(6):
        flowers(part, (-.7 + .28 * k, -1.55 + .2 * (-1) ** k, .40), 40 + k, .16, dry=k != 2, count=4)
    for x, y in ((-1.9, -3.4), (1.9, -3.4), (-1.9, 3.4), (1.9, 3.4)):
        part.box((.09, .09, .9), (x, y, .45), "iron")
    for a, b in (((-1.9, -3.4), (1.9, -3.4)), ((1.9, -3.4), (1.9, 3.4)), ((1.9, 3.4), (-1.9, 3.4)), ((-1.9, 3.4), (-1.9, -3.4))):
        wall = Wall(part, a, b)
        for v in (.45, .85):
            wall.slab(0, wall.long, v, v + .035, "iron", .015, -.015)
        for k in range(1, round(wall.long / .5)):
            u = wall.long * k / round(wall.long / .5)
            wall.slab(u - .012, u + .012, 0, .85, "iron", .012, -.012)
    return part


# -- dark conifers ------------------------------------------------------------------------------------
def araucaria(seed=1, tall=17.0):
    """Flat tiers of branches round a straight trunk, with air between them."""
    part, rng = Part(), random.Random(seed)
    part.lathe([(.36, 0), (.28, tall * .3), (.06, tall * .97)], 6, color="trunk", caps=(False, True))
    greens, rows = ("green_wood_dk", "hill_d", "iron_green"), 9
    for k in range(rows):
        t = k / (rows - 1)
        z, r = tall * (.20 + .74 * t), tall * .21 * (1 - t) ** .75 + .35
        n = 9
        ring, under = [], []
        for i in range(n * 2):
            a = math.tau * i / n / 2 + k * .5
            far = r * (rng.uniform(.88, 1.1) if i % 2 == 0 else .52)
            ring.append((far * math.cos(a), far * math.sin(a), z + (.10 * r if i % 2 == 0 else -.03 * r)))
        top, low = V((0, 0, z + r * .42 + .25)), V((0, 0, z - r * .10))
        for i in range(n * 2):
            p, q = ring[i], ring[(i + 1) % (n * 2)]
            part.face([p, q, top], greens[(i // 2 + k) % 3])
            part.face([q, p, low], "iron_green")
    return part


def dark_tree(seed=1, tall=14.0):
    """A wide old cypress: ragged masses one over the other, nearly black below."""
    part, rng = Part(), random.Random(seed)
    part.lathe([(.55, 0), (.36, 1.2), (.24, tall * .6)], 7, color="trunk", caps=(False, True))
    greens = ("hill_d", "green_wood_dk", "iron_green", "hill_d")
    for k in range(13):
        t = k / 12
        a, far = k * 2.4 + rng.uniform(-.5, .5), tall * .15 * (1 - t) ** .8 + .1
        c = V((far * math.cos(a), far * math.sin(a), tall * (.24 + .66 * t)))
        r = tall * (.17 - .09 * t) * rng.uniform(.85, 1.2)
        rows = []
        for s, h in ((.45, -.50), (1.0, -.16), (.86, .26), (.30, .66)):
            rows.append([(c.x + r * s * rng.uniform(.78, 1.18) * math.cos(math.tau * i / 8 + k), c.y + r * s * rng.uniform(.78, 1.18) * math.sin(math.tau * i / 8 + k), c.z + r * h * rng.uniform(.85, 1.15)) for i in range(8)])
        part.loft(rows, greens[(k + seed) % 4])
    return part


def tree_square():
    """A hole in the paving with a stone edge, for a young tree."""
    part = Part()
    for x, y, w, d in ((0, -.6, 1.4, .14), (0, .6, 1.4, .14), (-.63, 0, .14, 1.06), (.63, 0, .14, 1.06)):
        part.box((w, d, .10), (x, y, .03), "stone_lt", .02)
    part.face([(-.56, -.53, .03), (.56, -.53, .03), (.56, .53, .03), (-.56, .53, .03)], "wood_dk")
    return part


# -- Carrera 19 -----------------------------------------------------------------------------------------
UNIT, LOW = 4.1, 2.9                                  # a florist's width, and the height of the row


def scribble(wall, u, v, size, seed, color="ink", out=.05):
    """What somebody wrote on a shutter with a spray can: a line with loops, no letters."""
    rng, p = random.Random(seed), (u - size / 2, v)
    for k in range(7):
        q = (u - size / 2 + size * (k + 1) / 7, v + size * rng.uniform(-.24, .24))
        stripe(wall, p, q, .035, color, out)
        p = q


def corrugated(part, u0, u1, y0, z0, y1, z1, colors=("steel", "bus_grey", "steel_dk"), seed=1, step=.42):
    """Metal sheets that slope down to the front, some of them rusty; seen from both sides."""
    rng, n = random.Random(seed), max(1, round((u1 - u0) / step))
    for k in range(n):
        a, b = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
        lift = .035 if k % 2 else 0
        color = "adobe_dk" if rng.random() < .09 else colors[k % 2 if rng.random() < .8 else 2]
        quad = [(a, y0, z0 + lift), (b, y0, z0 + lift), (b, y1, z1 + lift), (a, y1, z1 + lift)]
        part.face(quad, color)
        part.face([(x, y, z - .03) for x, y, z in quad[::-1]], "steel_dk")


def stone_rack(part, x, y, wide, seed, rows=3):
    """Gravestones for sale, leaning on steps: grey, white, some blue; blank ones."""
    rng = random.Random(seed)
    for r in range(rows):
        z, back = .12 + .52 * r, y + .24 * r
        part.box((wide, .10, .08), (x, back, z - .04), "wood_lt")
        n = max(2, round(wide / .46))
        for k in range(n):
            if rng.random() < .10:
                continue
            c, w, h = x - wide / 2 + wide * (k + .5) / n, .17 * rng.uniform(.85, 1.1), rng.uniform(.36, .46)
            wall = Wall(part, (c - w, back - .03), (c + w, back - .03), z)
            color = rng.choice(("stone_lt", "bus_grey", "steel_dk", "paper", "stone", "blue_wood_lt", "bone"))
            top = round_top(0, 2 * w, 0, h) if rng.random() < .3 else [(0, 0), (2 * w, 0), (2 * w, h), (0, h)]
            part.face([wall.at(u, v, .04 - v * .22) for u, v in top], color)
            stripe(wall, (w * .6, h * .62), (w * 1.4, h * .62), .02, "stone_dk", -.02)
    for s in (-1, 1):
        bar(part, (x + s * wide / 2, y - .05, 0), (x + s * wide / 2, y + .24 * rows, .12 + .52 * rows), .025, "wood_dk")


def florist(kind=0, seed=1, name=None):
    """One of the shops outside the wall; its front to -Y. Kinds: 0 two green shutters down,
    1 gravestones on racks, 2 buckets of flowers, 3 open and dark, looted."""
    part, rng, d = Part(), random.Random(seed), 4.6
    x, y = UNIT / 2, d / 2
    wall = Wall(part, (-x, -y), (x, -y))
    nook = 1.1 if kind in (1, 2, 3) else 0
    wall.panel(0, UNIT, 2.45, LOW, "wall_white")
    for a, b in ((0, .30), (UNIT - .30, UNIT)):
        wall.slab(a, b, 0, 2.45, "wall_white" if kind else "wall_white_dk", 0, -1.1)
        wall.panel(a, b, 0, .5, "stain", .01)
    stains(wall, .0, UNIT, 2.45, seed, 4, .9)
    if kind == 0:
        for a, b in ((.36, 1.92), (2.18, UNIT - .36)):
            wall.shutter(a, b, .06, 2.4, 0, "zocalo_green", "green_wood_dk")
            scribble(wall, (a + b) / 2, 1.0 + rng.uniform(-.2, .3), 1.1, seed + int(a), ("paper", "ink", "stone_lt")[seed % 3])
        wall.slab(1.92, 2.18, 0, 2.45, "wall_white", .02, -.1)
    else:
        for (u, flip) in ((.30, 1), (UNIT - .30, -1)):
            quad = [wall.at(u, 0, 0), wall.at(u, 0, -nook), wall.at(u, 2.45, -nook), wall.at(u, 2.45, 0)]
            part.face(quad[::-flip], "wall_white_dk")
        wall.panel(.30, UNIT - .30, 0, 2.45, "inside" if kind == 3 else "wall_white_dk" if kind == 1 else "zocalo_green", -nook)
        part.face([wall.at(.3, 2.45, 0), wall.at(.3, 2.45, -nook), wall.at(UNIT - .3, 2.45, -nook), wall.at(UNIT - .3, 2.45, 0)], "stone_dk")
        if kind == 1:
            stone_rack(part, -.95, -y - .30, 1.5, seed)
            stone_rack(part, .85, -y + .10, 1.6, seed + 1, 4)
        elif kind == 2:
            for r in range(3):
                part.box((UNIT - .9, .42, .28 + .26 * r), (0, -y - .2 + .42 * r, .14 + .13 * r), "plank_dk" if r % 2 else "plank")
                for k in range(7):
                    if rng.random() < .82:
                        c = V((-x + .72 + .44 * k, -y - .2 + .42 * r, .28 + .26 * r))
                        part.lathe([(.10, 0), (.14, .24)], 6, c, rng.choice(("ink", "wall_blue", "bus_red", "cart_green", "steel")))
                        if k % 2 or r == 2:
                            flowers(part, c + V((0, 0, .2)), rng.randrange(999), .20, dry=rng.random() < .55, count=5)
                        else:
                            part.lathe([(.04, .18), (.17, .34), (.12, .50)], 6, c, rng.choice(("flower_red", "yellow_lt", "flower_pink", "canvas", "leaf_dk")))
        else:
            for k in range(3):
                part.box((UNIT - 1.0, .30, .05), (0, -y + .85, .5 + .55 * k), "plank_dk")
            part.box((.8, .5, .4), (.7, -y + .35, .2), "card", .02, turn=Z(18))
    # The roofs: one long awning, on it a low wall, and tiles behind.
    corrugated(part, -x, x, -y - 2.3, 2.42, -y + .1, LOW + .02, seed=seed)
    for s in (-1, 1):
        if s > 0 or seed % 2:
            bar(part, (s * (x - .06), -y - 2.2, 0), (s * (x - .06), -y - 2.2, 2.42), .03, "steel_dk")
    part.box((UNIT, .16, .34), (0, -y + .2, LOW + .17), "wall_white_dk")
    corrugated(part, -x, x, -y + .3, LOW + .30, y, LOW + .10, ("stone", "steel_dk", "stone_dk"), seed + 5, .7)
    if name:
        part.box((2.0, .10, .72), (0, -y - .2, LOW + .62), "canvas", .02)
        for k, (word, color) in enumerate(name):
            kit.text(part, word, .19, kit.frame((0, -y - .26, LOW + .78 - .32 * k), (1, 0, 0), (0, 0, 1)), color, weight=1.5)
    return part


def stone_shop(kind=0, seed=1):
    """One of the marble workers' sheds across the road: blocks whitewashed long ago, sheets
    of all ages. Kinds: 0 shutter, 1 open shed with slabs, 2 blind wall with scribbles."""
    part, rng, d = Part(), random.Random(seed), 6.0
    x, y, tall = UNIT / 2, d / 2, 2.7 + .12 * (seed % 3)
    wall = Wall(part, (-x, -y), (x, -y))
    for r in range(6):                                # courses of block, some bare
        for k in range(5):
            wall.panel(UNIT * k / 5, UNIT * (k + 1) / 5, tall * r / 6, tall * (r + 1) / 6, rng.choice(("wall_white", "wall_white", "stain", "paper", "stone_lt")), 0)
    if kind == 0:
        wall.shutter(.7, UNIT - .7, .05, 2.3, .02, "zocalo_green", "green_wood_dk")
        scribble(wall, UNIT / 2, 1.2, 1.8, seed, "stone_lt")
        slab_stone(part, (x - .5, -y - .28, 0), seed, 1.0, 8, 14)
    elif kind == 1:
        wall.panel(.45, UNIT - .45, 0, 2.3, "inside", .012)
        wall.slab(.35, .45, 0, 2.35, "wood_dk", .06)
        wall.slab(UNIT - .45, UNIT - .35, 0, 2.35, "wood_dk", .06)
        for k in range(5):
            slab_stone(part, (-x + .85 + .58 * k, -y - .22 - .06 * (k % 2), 0), seed * 3 + k, rng.uniform(.9, 1.5), rng.uniform(-8, 8), 10)
        for k in range(3):
            wall.panel(.6 + .9 * k, 1.35 + .9 * k, 1.6, 2.1, ("stone_lt", "bus_grey", "honey")[k], .02)
    else:
        scribble(wall, UNIT / 2, 1.3, 2.6, seed, "ink")
        scribble(wall, UNIT / 2 + .3, 1.0, 1.4, seed + 3, "wall_blue_dk")
    stains(wall, 0, UNIT, tall, seed, 6, 1.1)
    for i, (a, b) in enumerate((((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y)))):
        Wall(part, a, b).panel(0, UNIT if i == 1 else d, 0, tall, "stone_lt")
    corrugated(part, -x - .02, x + .02, -y - (1.3 if kind != 2 else .4), tall - .05, y, tall + .35, ("steel_dk", "stone", "adobe_dk") if seed % 2 else ("steel", "steel_dk", "stone"), seed, .5)
    if kind != 2:
        for s in (-1, 1):
            bar(part, (s * (x - .1), -y - 1.25, 0), (s * (x - .1), -y - 1.25, tall - .05), .03, "wood_dk")
    return part


def trestle(seed=1):
    """A cutter's table on the pavement, white with dust, a slab on it."""
    part, rng = Part(), random.Random(seed)
    for s in (-1, 1):
        for t in (-1, 1):
            bar(part, (s * .62, t * .34, 0), (s * .55, t * .10, .74), .03, "plank")
        part.box((.09, .8, .08), (s * .55, 0, .76), "plank_dk")
    part.box((1.6, .75, .06), (0, 0, .83), "plank" if seed % 2 else "paper", .01)
    if seed % 3:
        part.box((.9, .5, .07), (rng.uniform(-.2, .2), 0, .895), rng.choice(("paper", "bus_grey", "stone_lt")), .015, turn=Z(rng.uniform(-12, 12)))
    part.box((.16, .12, .10), (.62, .2, .91), "bus_red", .02)
    return part


# -- the columbariums across the road: shut, seen from outside, without a word --------------------------------
def columbarium(long=46.0, vault=False):
    """One of the four long white halls. Its front, to -Y: six columns and a gable with a
    small round hole; behind it rows of empty frames. Over some goes a great roof of metal."""
    part, w, tall = Part(), 12.0, 4.0
    x, y = w / 2, long / 2
    front = Wall(part, (-x, -y), (x, -y))
    for k in range(6):
        column(part, -x + .4 + (w - .8) * k / 5, -y + .3, 3.4, .22, "wall_white", 7)
    part.box((w + .2, .8, .6), (0, -y + .35, 3.7), "wall_white", .03)
    tri = [(-x - .1, 4.0), (x + .1, 4.0), (0, 6.5)]
    face = Wall(part, (-x, -y), (x, -y))
    shape(face, [(u + x, v) for u, v in tri], "wall_white", 0)
    part.lathe([(.55, 0), (.55, .06)], 12, (0, -y - .0, 4.95), "wall_white_dk", axis="Y")
    part.lathe([(.40, 0), (.40, .08)], 12, (0, -y - .0, 4.95), "inside", axis="Y")
    Wall(part, (-x + 1, -y + 2.2), (x - 1, -y + 2.2)).panel(0, w - 2, 0, 4.0, "wall_white_dk")
    for s in (-1, 1):
        side = Wall(part, (s * x, -y) if s > 0 else (s * x, y), (s * x, y) if s > 0 else (s * x, -y))
        n = round(long / 4)
        side.panel(0, long, 0, .5, "wall_white_dk", -.1)
        side.panel(0, long, .5, tall, "wall_white_dk", -1.2)
        for k in range(n + 1):
            side.slab(min(max(long * k / n - .2, 0), long - .4), min(max(long * k / n + .2, .4), long), 0, tall, "wall_white", .05, -.35)
        side.slab(0, long, tall - .45, tall, "wall_white", .03, -.35)
        for k in range(n):
            for r in range(4):
                for c in range(4):
                    u, v = long * k / n + .35 + .84 * c, .62 + .72 * r
                    side.panel(u, u + .7, v, v + .58, "stone_lt" if (k * 7 + r * 5 + c * 3) % 4 else "stone_dk", -1.18)
    gable_roof(part, w, long, 4.0, 2.5, .35, .14, ("clay_b", "clay_b", "clay_a"), rows=4)
    Wall(part, (x, y), (-x, y)).panel(0, w, 0, 4, "wall_white_dk")
    if vault:                                         # the modern roof that shelters it
        ring = [(9.4 * math.cos(math.pi * (k + .6) / 9.2), 3.2 + 6.4 * math.sin(math.pi * (k + .6) / 9.2)) for k in range(9)]
        n = 8
        for (a, b), (c, d) in zip(ring, ring[1:]):
            for k in range(n):
                v0, v1 = -y - 1.5 + (long + 3) * k / n, -y - 1.5 + (long + 3) * (k + 1) / n
                color = "stone" if k % 2 else "steel_dk"
                part.face([(a, v0, b), (a, v1, b), (c, v1, d), (c, v0, d)], color)
                part.face([(c, v0, d - .12), (c, v1, d - .12), (a, v1, b - .12), (a, v0, b - .12)], "stone_dk")
            part.face([(a, -y - 1.5, b - .12), (a, -y - 1.5, b), (c, -y - 1.5, d), (c, -y - 1.5, d - .12)], "steel_dk")
        for s in (-1, 1):
            for k in range(5):
                part.box((.22, .22, 5.0), (s * 9.0, -y + long * k / 4, 2.5), "steel_dk")
    return part


# -- the other side of Calle 26 -----------------------------------------------------------------------------
def mural(wall, u0, u1, v0, v1, seed, out=.03):
    """Our own paintings, dark blue as the real ones: hills and a moon, big leaves, a bird."""
    rng, w, h = random.Random(seed), u1 - u0, v1 - v0
    wall.panel(u0, u1, v0, v1, ("blue_wood_dk", "seat_dk", "zocalo_blue")[seed % 3], out)
    p = lambda a, b: (u0 + w * a, v0 + h * b)
    if seed % 3 == 0:
        shape(wall, [(u0 + w * .72 + min(w, h) * .16 * math.cos(math.tau * k / 10), v0 + h * .72 + min(w, h) * .16 * math.sin(math.tau * k / 10)) for k in range(10)], "curtain", out + .01)
        shape(wall, [p(0, 0), p(1, 0), p(1, .28), p(.78, .46), p(.6, .30), p(.36, .58), p(.16, .34), p(0, .44)], "blue_wood_lt", out + .012)
        shape(wall, [p(0, 0), p(1, 0), p(1, .14), p(.66, .26), p(.42, .12), p(.2, .22), p(0, .12)], "wall_green_dk", out + .015)
    elif seed % 3 == 1:
        for k in range(5):
            a, c = .1 + .2 * k, rng.uniform(-.08, .08)
            shape(wall, [p(a, 0), p(a + .10, .30 + c), p(a + .05, .78 + c), p(a - .04, .40 + c)], ("cart_green_dk", "wall_green", "lila")[k % 3], out + .01 + .002 * k)
    else:
        shape(wall, [p(.12, .42), p(.46, .34), p(.90, .80), p(.52, .56), p(.34, .92), p(.36, .52)], "paper", out + .012)
        shape(wall, [p(.46, .34), p(.66, .22), p(.56, .42)], "wall_ochre", out + .014)
        for k in range(6):
            a, b = rng.uniform(.05, .95), rng.uniform(.05, .95)
            shape(wall, [p(a, b), p(a + .02, b + .03), p(a, b + .06), p(a - .02, b + .03)], "lila", out + .01)


def painted_houses(long, seed=1, deep=9.0):
    """The row over there: two to four storeys, white, brick or blue, half of it murals."""
    part, rng, x, n, last = Part(), random.Random(seed), -long / 2, 0, 0
    paints = (("wall_white", "wall_white_dk"), ("brick", "brick_dk"), ("stone_lt", "stone"), ("wall_white_dk", "stain"), ("wall_white", "stain"))
    while x < long / 2 - 3:
        wide = min(rng.choice((6.0, 7.2, 8.4)), long / 2 - x)
        storeys = rng.choice([s for s in (2, 2, 3, 3, 4) if s != last])
        last, tall, (color, dark) = storeys, 2.9 * storeys + rng.uniform(.3, .9), paints[(n * 2 + seed) % 5]
        d = deep - rng.uniform(0, 1.5)
        corners = [(x, -deep / 2), (x + wide, -deep / 2), (x + wide, d - deep / 2), (x, d - deep / 2)]
        for i in range(4):
            wall = Wall(part, corners[i], corners[(i + 1) % 4])
            wall.panel(0, wall.long, 0, tall, color if i in (0, 2) else ("brick_dk", "stone", "brick")[(n + i) % 3])
            if i % 2:
                mural(wall, .5, wall.long - .5, 2.9 * max(1, storeys - 2), tall - .4, seed + n + i) if storeys > 2 else None
            if i:
                continue
            wall.slab(0, wide, tall - .2, tall + .12, dark, .12)
            painted = (n + seed) % 2 == 0
            if painted:
                mural(wall, .3, wide - .3, 3.0, tall - .35, seed * 3 + n)
            wall.panel(0, wide, 0, 2.7, ("seat_dk", "wall_white_dk", "blue_wood_dk")[n % 3], .012)
            for k, u in enumerate((wide * .27, wide * .73)):
                if (n + k) % 3 == 0:
                    grille(wall, u - .8, u + .8, .1, 2.4, "steel_dk", "inside", .03, True)
                else:
                    wall.shutter(u - 1.1, u + 1.1, .1, 2.35, .03, *(("steel", "steel_dk") if (n + k) % 2 else ("zocalo_green", "green_wood_dk")))
            for s in range(1, storeys):
                for u in (wide * .2, wide * .5, wide * .8) if not painted else (wide * .5,):
                    wall.panel(u - .55, u + .55, s * 2.9 + .8, s * 2.9 + 2.1, "wall_white_dk" if color != "wall_white" else "stone", .045)
                    wall.panel(u - .47, u + .47, s * 2.9 + .88, s * 2.9 + 2.02, rng.choice(("seat_dk", "glass", "curtain")), .055)
        part.face([(a, b, tall) for a, b in corners], "clay_b" if n % 3 else "zocalo_grey")
        if n % 3 == 0:
            part.lathe([(.6, 0), (.66, 1.0), (.5, 1.15)], 9, (x + wide / 2, 1.0, tall), "ink")
        x += wide
        n += 1
    return part


def glass_tower(wide=42.0, deep=30.0, tall=200.0, seed=1):
    """The tower of dark blue glass over the avenue: folded faces, a slanting top."""
    part, rng = Part(), random.Random(seed)
    x, y, c = wide / 2, deep / 2, deep * .28
    ring = [(-x + c, -y), (x * .1, -y - 3), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]
    top = lambda p: tall * (.86 + .14 * (p[0] + x) / wide)
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / 7))
        for k in range(n):
            p, q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (k / n, (k + 1) / n)]
            for s in range(14):
                shade = "blue_wood_lt" if n > 2 and k == n // 2 else ("zocalo_blue", "wall_blue_dk")[(i + k) % 2] if s % 4 else "blue_wood_dk"
                z = lambda r, t: top(r) * t / 14
                part.face([(*p, z(p, s)), (*q, z(q, s)), (*q, z(q, s + 1)), (*p, z(p, s + 1))], shade)
    part.face([(a, b, top((a, b))) for a, b in ring], "steel_dk")
    return part


# -- the gravedigger's hut, water -----------------------------------------------------------
HUT, LODGE = (7.6, 6.0), (5.8, 4.6)

def hut():
    """Brick, a tin roof, one room: here the gravedigger kept his tools."""
    part = Part()
    w, d = HUT
    walls = shell(part, w, d, 2.75, .20, {0: [(1.0, 2.0, 0, 2.1), (3.9, 6.1, 1.0, 2.0)], 3: [(2.2, 3.8, 1.2, 2.0)]}, "brick", "adobe", ("zocalo_grey", .35), None, 0)
    floor(part, -w / 2 + .2, -d / 2, w / 2 - .2, d / 2 - .2, .02, 1.0, ("stone", "stone_dk"))
    z0, z1, over = 2.62, 3.35, .35
    x, y = w / 2 + over, d / 2 + over
    n = 14
    for k in range(n):                                # corrugated sheets, higher at the front
        a, b = -x + 2 * x * k / n, -x + 2 * x * (k + 1) / n
        color = ("steel", "steel_dk", "adobe_dk")[(k * 5) % 7 % 3]
        part.face([(a, -y, z1 + .08), (b, -y, z1 + .08), (b, y, z0 + .14), (a, y, z0 + .14)], color)
    part.face([(-x, y, z0 + .10), (x, y, z0 + .10), (x, -y, z1 + .04), (-x, -y, z1 + .04)], "wood_dk")
    walls[0].panel(0, w, 2.75, 3.32, "brick")
    Wall(part, (w / 2 - .2, -d / 2 + .2), (-w / 2 + .2, -d / 2 + .2)).panel(0, w - .4, 2.75, 3.28, "adobe")
    for s in (-1, 1):
        for xx, flip in ((w / 2, s), (w / 2 - .2, -s)):
            tri = [(s * xx, -d / 2, 2.75), (s * xx, d / 2, 2.75), (s * xx, -d / 2, 3.3)]
            part.face(tri if flip > 0 else tri[::-1], "brick" if flip == s else "adobe")
    for a, b in ((3.9, 6.1),):
        for k in range(1, 6):
            u = a + (b - a) * k / 6
            walls[0].slab(u - .015, u + .015, 1.0, 2.0, "iron", -.08, -.11)
        walls[0].slab(a - .1, b + .1, .90, 1.0, "wall_white_dk", .08)
    walls[0].slab(.9, 2.1, 2.1, 2.26, "wood", .05)
    return part


def tool(part, kind, foot, lean=(0, .22, 1.35)):
    """A long tool that leans on a wall."""
    foot = V(foot)
    top = foot + V(lean)
    way = (top - foot).normalized()
    bar(part, foot + way * .25, top, .018, "plank")
    turn = way.to_track_quat("Z", "Y").to_matrix()
    if kind == "shovel":
        part.box((.23, .035, .30), foot + way * .15, "steel_dk", .01, turn=turn)
    elif kind == "rake":
        part.box((.42, .03, .04), foot + way * .22, "iron", turn=turn)
        for k in range(7):
            part.box((.015, .02, .12), foot + way * .15 + turn @ V((-.18 + .06 * k, 0, 0)), "iron", turn=turn)
    elif kind == "pick":
        part.box((.62, .04, .05), top - way * .06, "iron", .01, turn=turn)
    elif kind == "broom":
        part.box((.30, .07, .24), foot + way * .13, "leaf", .02, turn=turn)


def hut_things():
    """Bench with a vice, tools on the wall, a camp bed, a shelf and a board for keys.
    Between the two nails over the bench there is room for the crowbar."""
    part = Part()
    w, d = HUT
    x, y = w / 2 - .2, d / 2 - .2
    part.box((3.0, .70, .07), (1.7, y - .38, .86), "plank", .01)
    for a in (.35, 3.05):
        for b in (.1, .66):
            part.box((.09, .09, .84), (a, y - b, .43), "plank_dk")
    part.box((2.7, .55, .04), (1.7, y - .38, .25), "plank_dk")
    part.box((.22, .16, .18), (2.8, y - .55, .98), "iron", .02)
    part.box((2.6, .04, .8), (1.7, y - .02, 1.62), "plank_dk")
    for k in range(2):
        part.box((.03, .07, .03), (1.05 + .55 * k, y - .07, 1.66), "steel")
    for k, z in enumerate((1.9, 1.72)):
        part.box((.34, .03, .06), (2.4, y - .05, z), "steel", .01)
        part.box((.12, .04, .05), (2.63, y - .05, z), "wood")
    for k, kind in enumerate(("shovel", "rake", "pick", "broom")):
        tool(part, kind, (-x + .28 + .42 * k, y - .30, .02))
    # Camp bed along the left wall.
    part.box((.86, 1.96, .14), (-x + .50, -.55, .44), "cover", .04)
    part.box((.90, 2.0, .10), (-x + .50, -.55, .33), "wood", .01)
    part.box((.60, .34, .10), (-x + .50, .22, .56), "canvas", .03)
    for a in (.1, .9):
        for b in (-1.5, .4):
            part.box((.07, .07, .30), (-x + a, b, .15), "wood_dk")
    # Shelf and a stool on the right.
    for z in (.45, 1.0, 1.55):
        part.box((.34, 1.5, .04), (x - .18, -1.3, z), "plank")
    for b in (-2.03, -.57):
        part.box((.32, .05, 1.75), (x - .18, b, .875), "plank_dk")
    for k, (b, z, c) in enumerate(((-1.8, .47, "bus_red"), (-1.45, .47, "cart_green"), (-1.75, 1.02, "steel"), (-1.3, 1.02, "yellow_dk"), (-.9, .47, "clay"))):
        part.lathe([(.10, 0), (.115, .22)], 8, (x - .18, b, z), c)
    part.lathe([(.17, .42), (.17, .46)], 8, (.4, .7, 0), "wood_lt")
    for k in range(3):
        a = math.tau * k / 3
        bar(part, (.4 + .15 * math.cos(a), .7 + .15 * math.sin(a), 0), (.4 + .08 * math.cos(a), .7 + .08 * math.sin(a), .42), .02, "wood_dk")
    return part


def lodge_things():
    part = Part()
    w, d = LODGE
    x, y = w / 2 - .22, d / 2 - .22
    part.box((1.5, .70, .06), (.95, -y + .55, .76), "wood", .01)            # a table under the window
    for a in (.27, 1.63):
        for b in (.25, .85):
            part.box((.07, .07, .74), (a, -y + b, .37), "wood_dk")
    part.box((.44, .30, .03), (1.1, -y + .5, .805), "paper")
    part.box((.28, .20, .22), (.5, -y + .5, .90), "clay", .03)              # a dead radio
    part.box((.10, .01, .08), (.46, -y + .39, .92), "steel")
    part.box((.44, .42, .05), (.9, -y + 1.35, .45), "wood_lt", .01)
    part.box((.44, .05, .50), (.9, -y + 1.56, .72), "wood_lt", .01)
    for a in (.72, 1.08):
        for b in (1.18, 1.54):
            part.box((.045, .045, .44), (a, -y + b, .22), "wood_dk")
    part.box((1.9, .85, .42), (1.6, y - .45, .21), "wood_dk", .02)          # his bed
    part.box((1.86, .82, .16), (1.6, y - .45, .50), "wool_red", .04)
    part.box((.40, .60, .12), (2.3, y - .45, .62), "canvas", .03)
    part.box((.95, .45, 1.7), (-1.0, y - .24, .85), "green_wood", .02)      # cupboard
    for s in (-1, 1):
        part.box((.42, .03, 1.5), (-1.0 + s * .22, y - .475, .90), "green_wood_lt", .01)
    part.box((1.1, .04, .62), (-x + .02, -.1, 1.55), "wood_lt", turn=Z(90))     # the board with the keys
    for k in range(12):
        part.box((.02, .03, .10), (-x + .06, -.52 + .17 * (k % 6), 1.68 - .26 * (k // 6)), "yellow_dk" if k % 3 else "steel")
    return part


def tank(long=4.0, wide=2.0):
    """The trough where people filled their vases."""
    part = Part()
    for x, y, w, d in ((0, -wide / 2 + .1, long, .2), (0, wide / 2 - .1, long, .2), (-long / 2 + .1, 0, .2, wide - .4), (long / 2 - .1, 0, .2, wide - .4)):
        part.box((w, d, .85), (x, y, .425), "wall_blue_dk", .02)
        part.box((w + .06, d + .06, .07), (x, y, .87), "stone_lt", .015)
    part.face([(-long / 2 + .2, -wide / 2 + .2, .66), (long / 2 - .2, -wide / 2 + .2, .66), (long / 2 - .2, wide / 2 - .2, .66), (-long / 2 + .2, wide / 2 - .2, .66)], "glass")
    bar(part, (0, wide / 2 + .06, 0), (0, wide / 2 + .06, 1.35), .025, "steel_dk")
    bar(part, (0, wide / 2 + .06, 1.33), (0, wide / 2 - .32, 1.33), .022, "steel_dk")
    part.lathe([(.13, 0), (.16, .24)], 8, (long / 2 - .5, -wide / 2 - .25, 0), "bus_red")
    return part


def barrow():
    part = Part()
    part.loft([[(-.24, -.30, .30), (.24, -.30, .30), (.24, .30, .30), (-.24, .30, .30)], [(-.36, -.50, .62), (.36, -.50, .62), (.36, .46, .58), (-.36, .46, .58)]], "cart_green")
    part.face([(-.33, -.46, .56), (.33, -.46, .56), (.33, .42, .53), (-.33, .42, .53)], "wood_dk")
    part.lathe([(.19, -.04), (.19, .04)], 9, (0, -.62, .19), "rubber", axis="X")
    for s in (-1, 1):
        bar(part, (s * .10, -.62, .19), (s * .28, 1.0, .58), .02, "steel_dk")
        bar(part, (s * .26, .42, .54), (s * .28, .50, .0), .02, "steel_dk")
    return part


# -- workshops, what lies about, far houses ------------------------------------------------------
SHOP = 4.7                                           # height of the front of a workshop

def workshop(w, d, words, color, dark, base, seed=1, side=False):
    """A marble workshop of one large room: a wide way in, its shutter rolled up, and a
    door beside it. There is a hole for light in its roof."""
    part = Part()
    way = (w * .5 - .1, w * .5 + 3.1, 0, 2.75)
    holes = [(1.1, 2.1, 0, 2.15), way]
    walls = shell(part, w, d, 3.6, .25, {0: holes}, color, "wall_white_dk", (base, .9), ("stone_dk", 1.0))
    front = walls[0]
    front.panel(0, w, 3.6, SHOP, color)
    front.slab(-.02, w + .02, SHOP - .3, SHOP + .1, dark, .16, 0, .03)
    front.slab(way[0] - .1, way[1] + .1, 2.75, 3.10, "iron_lt", .16, -.2, .05)            # the rolled shutter
    for u in (way[0], way[1]):
        front.slab(u - .06, u + .06, 0, 2.75, "iron_lt", .06, -.1)
    front.slab(1.0, 2.2, 2.15, 2.30, dark, .06)
    front.slab(.7, w - .7, 3.40, 4.50, "ink" if seed % 2 else "canvas", .22, 0, .04)
    front.words(words[0], w / 2, 4.14, .36, "canvas" if seed % 2 else "ink", .23, weight=1.3)
    front.words(words[1], w / 2, 3.66, .24, "yellow" if seed % 2 else "bus_red", .23, weight=1.3)
    for i in (1, 2, 3):                               # party walls, higher than the roofs beside them
        walls[i].panel(0, walls[i].long, 3.6, SHOP + .1, "brick" if i != 2 else dark)
        back = Wall(part, tuple(walls[i].at(walls[i].long, 0, -.2)[:2]), tuple(walls[i].at(0, 0, -.2)[:2]))
        back.panel(0, back.long, 3.6, SHOP + .1, "brick_dk")
        walls[i].slab(0, walls[i].long, SHOP + .1, SHOP + .2, "stone_dk", .04, -.24)
    floor(part, -w / 2 + .25, -d / 2, w / 2 - .25, d / 2 - .25, .02, 1.0, ("stone", "slab_b"), seed)
    # A flat roof round a skylight.
    x, y, a, b, z = w / 2, d / 2, 1.5, 1.0, 3.6
    for x0, y0, x1, y1 in ((-x, -y, x, -b), (-x, b, x, y), (-x, -b, -a, b), (a, -b, x, b)):
        part.face([(x0, y0, z + .2), (x1, y0, z + .2), (x1, y1, z + .2), (x0, y1, z + .2)], "zocalo_grey")
        part.face([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], "wall_white_dk")
    for p, q in (((-a, -b), (-a, b)), ((-a, b), (a, b)), ((a, b), (a, -b)), ((a, -b), (-a, -b))):
        Wall(part, p, q).slab(-.05, Wall(part, p, q).long + .05, z - .03, z + .5, "steel_dk", .0, -.08)
    for k in (-.5, .5):
        part.box((.05, b * 2, .05), (k, 0, z + .44), "steel_dk")
    return part


def workshop_things(w, d, seed=1):
    """What a workshop holds. The middle stays free."""
    part, rng = Part(), random.Random(seed)
    x, y = w / 2 - .25, d / 2 - .25
    # Stones along the back wall, one with a name half done.
    n = int((w - 4.4) / .85)
    for k in range(n):
        slab_stone(part, (-x + .6 + .85 * k, y - .32, .02), seed * 10 + k, rng.uniform(.85, 1.25), 0, 12, (("LUZ", "MARINA"), ("SIEMPRE",), None, ("PAZ",))[k % 4])
    # A bench of blocks with the stone that somebody was working on.
    bx, by = -x + 1.5, .1
    for s in (-1, 1):
        part.box((.35, .8, .62), (bx + s * .6, by, .31), "stone", .02)
    part.box((1.9, 1.0, .10), (bx, by, .67), "plank", .01)
    part.box((1.0, .66, .10), (bx - .1, by, .77), "wall_white", .02)
    kit.text(part, "TE ESPER", .13, kit.frame((bx - .1, by + .1, .823), (1, 0, 0), (0, 1, 0)), "ink", weight=1.1)
    part.box((.05, .22, .05), (bx + .6, by - .1, .75), "wood_lt")
    part.box((.10, .06, .06), (bx + .6, by + .03, .76), "iron")
    for k in range(3):
        part.box((.02, .18, .02), (bx + .42 + .05 * k, by - .3, .73), "steel", turn=Z(20 * k))
    # Shelves on the right with little figures and vases.
    for z in (.5, 1.05, 1.6):
        part.box((.42, 2.4, .05), (x - .22, y - 1.9, z), "plank_dk")
    for b in (.72, 3.08):
        part.box((.42, .06, 1.95), (x - .22, y - b, .975), "plank")
    for k in range(9):
        spot = (x - .22, y - 1.05 - .75 * (k % 3), .525 + .55 * (k // 3))
        if k % 3 == 0:
            cross(part, spot, .38, .24, .06, rng.choice(("stone_lt", "wall_white")), Z(90))
        elif k % 3 == 1:
            part.lathe([(.07, 0), (.12, .13), (.07, .25), (.09, .29)], 7, spot, rng.choice(("clay", "wall_white", "stone")))
        else:
            part.box((.10, .36, .26), (spot[0], spot[1], spot[2] + .13), "stone_lt", .02)
    # Rough blocks, and dust round them.
    part.box((1.2, .9, .75), (x - .85, -y + 1.05, .39), "stone_lt", .06)
    part.box((.8, .7, .5), (x - .75, -y + 1.0, 1.0), "wall_white_dk", .06)
    return part


def slab_stone(part, at, seed, tall=1.05, turn=0, lean=12, words=None):
    """A finished stone that leans on something."""
    rng = random.Random(seed)
    m = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(-lean), 4, "X")
    stone = Part()
    color = rng.choice(("wall_white", "stone_lt", "bone", "stone"))
    w = rng.uniform(.55, .75)
    outline = ([(-w / 2, 0), (w / 2, 0), (w / 2, tall)] + ([(0, tall + .2)] if seed % 3 == 0 else [] if seed % 3 == 1 else [(w / 4, tall + .14), (-w / 4, tall + .14)]) + [(-w / 2, tall)])
    stone.prism(outline, .07, kit.frame((0, .035, 0), (1, 0, 0), (0, 0, 1)), color)
    if words:
        for k, word in enumerate(words):
            kit.text(stone, word, min(.09, w / max(5, len(word)) * 1.05), kit.frame((0, -.037, tall - .22 - .15 * k), (1, 0, 0), (0, 0, 1)), "ink", weight=1.0)
    elif seed % 2:
        cross(stone, (0, -.03, tall * .45), .42, .26, .05, "stone_dk")
    part.add(stone, m)


def marble_hoist():
    """Three legs and a chain with a block that never came down."""
    part = Part()
    for k in range(3):
        a = math.tau * k / 3 + .5
        bar(part, (.95 * math.cos(a), .95 * math.sin(a), 0), (0, 0, 2.55), .045, "plank_dk")
    bar(part, (0, 0, 2.5), (0, 0, 1.25), .02, "iron")
    part.box((.7, .5, .55), (0, 0, .95), "wall_white", .05, turn=Z(20))
    part.box((.74, .06, .59), (0, 0, .95), "iron", turn=Z(20))
    return part


def rubble(seed, r=2.0):
    """What fell from a wall."""
    part, rng = Part(), random.Random(seed)
    for k in range(26):
        a, far = rng.uniform(0, math.tau), r * rng.random() ** .7
        s = rng.uniform(.14, .5) * (1.25 - far / r * .6)
        turn = Matrix.Rotation(rng.uniform(0, 6), 3, "Z") @ Matrix.Rotation(rng.uniform(-.5, .5), 3, "X")
        part.box((s, s * rng.uniform(.6, 1), s * rng.uniform(.4, .8)), (far * math.cos(a), far * math.sin(a), max(.05, (1 - far / r) * .7 * rng.random() + s * .2)), rng.choice(("brick", "wall_white_dk", "stone", "brick_dk", "stone_dk")), .02, turn=turn)
    return part


def low_houses(long, seed=1, deep=9.0):
    """Houses and workshops of one to three storeys, party wall to party wall, many with
    blue sheet roofs. They only close the view; the front, to -Y, has shutters."""
    part, rng, x = Part(), random.Random(seed), -long / 2
    paints = (("wall_white", "wall_white_dk"), ("brick", "brick_dk"), ("wall_ochre", "wall_ochre_dk"), ("wall_green", "wall_green_dk"), ("wall_terra", "wall_terra_dk"), ("stone_lt", "stone"), ("wall_blue", "wall_blue_dk"))
    last = 0
    while x < long / 2 - 2:
        wide = min(rng.choice((4.6, 5.6, 6.4, 7.2)), long / 2 - x)
        storeys = rng.choice([n for n in (1, 1, 2, 2, 3) if n != last])
        last, tall, (color, dark) = storeys, 2.8 * storeys + rng.uniform(.3, .8), rng.choice(paints)
        d = deep - rng.uniform(0, 1.5)
        corners = [(x, -deep / 2), (x + wide, -deep / 2), (x + wide, d - deep / 2), (x, d - deep / 2)]
        for i in range(4):
            wall = Wall(part, corners[i], corners[(i + 1) % 4])
            wall.panel(0, wall.long, 0, tall, color if i == 0 else ("brick", "stone", "brick_dk")[(seed + storeys + i) % 3])
            if i:
                continue
            wall.slab(0, wide, tall - .25, tall + .1, dark, .10)
            wall.shutter(.5, wide - .5, .15, 2.5, .02, *(("steel", "steel_dk") if rng.random() < .6 else ("zocalo_green", "green_wood_dk")))
            for s in range(1, storeys):
                for u in (wide * .3, wide * .7):
                    wall.panel(u - .62, u + .62, s * 2.8 + .9, s * 2.8 + 2.15, "wall_white_dk", .015)
                    wall.panel(u - .54, u + .54, s * 2.8 + .98, s * 2.8 + 2.07, rng.choice(("seat_dk", "glass", "curtain")), .03)
        a, b, y0, y1, roll = x - .05, x + wide + .05, -deep / 2 - .3, d - deep / 2 + .3, rng.random()
        n = max(2, round(wide / 1.2))
        sheet = ("wall_blue", "blue_wood_lt") if roll < .5 else ("steel", "steel_dk") if roll < .7 else ("clay_a", "brick")
        for k in range(n):                            # sheets that slope to the back
            u, v = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            part.face([(u, y0, tall + .9), (v, y0, tall + .9), (v, y1, tall + .1), (u, y1, tall + .1)], sheet[k % 2])
        for u, flip in ((x, 1), (x + wide, -1)):
            side = [(u, -deep / 2, tall), (u, d - deep / 2, tall), (u, d - deep / 2, tall + .1), (u, -deep / 2, tall + .86)]
            part.face(side[::-1] if flip > 0 else side, "brick_dk")
        front = Wall(part, corners[0], corners[1])
        front.panel(0, wide, tall, tall + .86, color)
        if roll > .75:                                # a tank of water
            part.lathe([(.5, 0), (.56, .9), (.42, 1.05)], 9, (x + wide / 2, 1.0, tall + .5), "blue_wood" if roll > .88 else "ink")
        x += wide
    return part


def far_tower(area, storeys, seed=1, color="brick", dark="brick_dk", storey=2.8):
    """A block of flats of the real size, seen from far away: a box with a window for every
    room on each storey, a face each, and its staircase and tank on the roof."""
    part, rng = Part(), random.Random(seed)
    wide = math.sqrt(area * 1.35)
    deep, tall = area / wide, storeys * storey + 1.2
    corners = [(-wide / 2, -deep / 2), (wide / 2, -deep / 2), (wide / 2, deep / 2), (-wide / 2, deep / 2)]
    for i in range(4):
        wall = Wall(part, corners[i], corners[(i + 1) % 4])
        wall.panel(0, wall.long, -1.9, tall, color)
        count = max(3, round(wall.long / 3.4))
        for k in range(count):
            u = wall.long * (k + .5) / count
            if k % 3 == 1:                            # balconies, one over the other
                wall.panel(u - 1.35, u + 1.35, 3.4, tall - .8, dark, .06)
            for s in range(1, storeys):
                v, w = s * storey + 1.5, 1.05 if k % 3 == 1 else .8
                wall.panel(u - w, u + w, v, v + 1.45, rng.choice(("seat_dk", "seat_dk", "seat_dk", "glass", "curtain")), .10)
        wall.panel(-.1, wall.long + .1, tall - .7, tall + .5, dark, .12)
    part.face([(x, y, tall) for x, y in corners], "zocalo_grey")
    part.box((wide * .3, deep * .4, 4.2), (wide * .1, 0, tall + 2.1), dark)
    return part


# -- what the last weeks have left ------------------------------------------------------------------
SOIL = ("wood", "wood_dk", "wood", "wood_dk", "wool")


def sheet(part, lines, at=(0, 0, 0), wide=.44, size=.042, color="paper", ink="ink", tilt=0.0, turn=None, tape=True, seed=1):
    """A sheet written by hand, its middle at `at`, to be read from -Y. Two lines at most."""
    lines = [line for line in lines if line]
    wide = max([wide] + [ayuelos.kit_wide(line, size, .95) + .10 for line in lines])
    tall = size * (1.75 * len(lines) + 1.6)
    frame = Matrix.Translation(V(at)) @ (turn or Matrix.Identity(4)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(tilt), 4, "Z")
    spot = lambda u, v, up: frame @ V((u, v, up))
    x, y = wide / 2, tall / 2
    for up, ring in ((.006, ((-x, -y), (x, -y), (x, y), (-x, y))), (-.002, ((-x, y), (x, y), (x, -y), (-x, -y)))):
        part.face([spot(u, v, up) for u, v in ring], color)
    for k, line in enumerate(lines):
        kit.text(part, line, size, frame @ Matrix.Translation((0, size * 1.75 * ((len(lines) - 1) / 2 - k), .009)), ink, weight=.95)
    if tape:
        for u in (-x + .03, x - .03):
            part.face([spot(u - .035, y - .03, .010), spot(u + .035, y - .03, .010), spot(u + .035, y + .02, .010), spot(u - .035, y + .02, .010)], "cover")
    return part


def lettered(kind, seed=1):
    """Sheets as pieces of their own: their back at y 0, to hang on a wall."""
    lines, wide, size, color = NOTICES[kind]
    return sheet(Part(), lines, (0, -.004, 0), wide, size, color, tilt=(-2.5, 1.8, 0, 3)[seed % 4])


NOTICES = {                      # what people wrote, a line or two
    "gate": (("YA NO HAY SEPULTURERO.", "CADA UNO ENTIERRA A LOS SUYOS"), 1.10, .052, "card"),
    "gate2": (("SI CAVA, DEVUELVA LA PALA",), .74, .045, "paper"),
    "chapel": (("LA CAPILLA QUEDA ABIERTA",), .74, .046, "paper"),
    "pray_0": (("POR MI HIJA",), .30, .032, "paper"), "pray_1": (("QUE VUELVA", "MI HERMANO"), .30, .032, "yellow_lt"), "pray_2": (("PERDÓN POR", "NO LLEGAR"), .30, .032, "paper"),
    "pray_3": (("ABUELA, YA NO", "HAY FLORES"), .32, .030, "canvas"), "pray_4": (("GRACIAS POR", "EL AGUA"), .28, .030, "paper"),
    "shed": (("FALTAN TABLAS",), .46, .045, "card"), "shed2": (("LAS HERRAMIENTAS", "SON DE TODOS"), .52, .040, "paper"),
    "vault": (("VOLVEMOS EL DOMINGO.", "NO CIERREN"), .52, .036, "paper"), "vault2": (("PAPÁ, AQUÍ", "ESTUVIMOS BIEN"), .42, .036, "canvas"),
    "flowers": (("LLEVE LAS QUE NECESITE",), .84, .056, "card"), "flowers2": (("NO HAY MÁS ROSAS",), .62, .050, "paper"),
    "marble": (("NO TOMO MAS NOMBRES",), .74, .050, "paper"), "lodge": (("EL LIBRO ESTÁ ABIERTO.", "ESCRIBA USTED"), .66, .042, "paper"),
    "bus": (("SI VA AL NORTE, VAYA A PIE",), .9, .05, "card"),
    "pit": (("ESTA ES PARA MÍ",), .44, .042, "card"),
}
def mound(part, long=2.0, wide=.92, tall=.34, seed=1):
    """Earth that somebody has just shovelled: a rough heap with clods round it."""
    rng, n, m = random.Random(seed), 7, 4
    grid = []
    for i in range(n + 1):
        row = []
        for j in range(m + 1):
            u, v = 2 * i / n - 1, 2 * j / m - 1
            edge = max(0, 1 - abs(u) ** 5) * max(0, 1 - abs(v) ** 2.6)
            rim = i in (0, n) or j in (0, m)
            row.append(V((v * wide / 2 * (1 + rng.uniform(-.08, .12)), u * long / 2 * (1 + rng.uniform(-.03, .06)), -.01 if rim else tall * edge * rng.uniform(.72, 1.12))))
        grid.append(row)
    for i in range(n):
        for j in range(m):
            a, b, c, d = grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]
            part.face([a, b, c], rng.choice(SOIL))
            part.face([a, c, d], rng.choice(SOIL))
    for _ in range(12):
        s, a = rng.uniform(.05, .13), rng.uniform(0, math.tau)
        part.box((s, s * .9, s * .7), (math.cos(a) * wide * rng.uniform(.52, .74), math.sin(a) * long * rng.uniform(.48, .60), s * .25), rng.choice(SOIL), s * .2, turn=Z(rng.uniform(0, 90)))


def rough_cross(part, at, tall, seed, words=None):
    """Two boards and some rope, a little crooked."""
    rng, at = random.Random(seed), V(at)
    lean = Matrix.Rotation(math.radians(rng.uniform(-6, 6)), 3, "Y") @ Matrix.Rotation(math.radians(rng.uniform(-4, 5)), 3, "X")
    spot = lambda x, y, z: at + lean @ V((x, y, z))
    wide = tall * .62
    part.box((.085, .028, tall), spot(0, 0, tall / 2 - .08), "plank" if seed % 2 else "plank_lt", .004, turn=lean)
    part.box((wide, .026, .095), spot(0, -.028, tall * .66), "plank_dk" if seed % 3 else "plank", .004, turn=lean)
    for s in (-1, 1):
        part.box((.02, .07, .15), spot(0, -.014, tall * .66), "cover", turn=lean @ Matrix.Rotation(s * .8, 3, "Y"))
    if words:
        size = min(.052, wide * .92 / max(1, len(words)) * 1.25)
        kit.text(part, words, size, Matrix.Translation(spot(0, -.046, tall * .66)) @ lean.to_4x4() @ Matrix.Rotation(math.radians(90), 4, "X"), "ink", weight=1.0)


def bottle_vase(part, at, seed, dry=False):
    """A bottle cut in half, with flowers."""
    at = V(at)
    part.lathe([(.05, 0), (.052, .13)], 7, at, "glass_lt")
    flowers(part, at + V((0, 0, .08)), seed, .15, dry=dry, count=4)


def fresh_grave(kind, seed=1, words=None):
    """A grave dug in a hurry, its head towards +Y. Kinds: 0 a cross of boards, 1 a board with
    a word on it, 2 stones all round and a cross, 3 a short one with a paper windmill."""
    part, rng = Part(), random.Random(seed * 17 + kind)
    long = 1.25 if kind == 3 else 2.05
    mound(part, long, .72 if kind == 3 else .95, .26 if kind == 3 else .36, seed * 5 + kind)
    head = long / 2 + .06
    if kind in (0, 2):
        rough_cross(part, (rng.uniform(-.05, .05), head, 0), rng.uniform(.95, 1.2), seed, words)
    elif kind == 1:
        part.box((.06, .04, .95), (0, head, .42), "plank_dk")
        part.box((.64, .03, .26), (0, head - .03, .78), "plank_lt" if seed % 2 else "card", .004, turn=Matrix.Rotation(math.radians(rng.uniform(-5, 5)), 3, "Y"))
        size = min(.075, .56 / max(1, len(words or "X")) * 1.2)
        kit.text(part, words or "SIN NOMBRE", size, Matrix.Translation((0, head - .052, .78)) @ Matrix.Rotation(math.radians(90), 4, "X"), "ink", weight=1.0)
    else:
        rough_cross(part, (-.14, head, 0), .7, seed, words)
        bar(part, (.22, head, 0), (.24, head, .72), .010, "plank_lt")
        for k in range(4):                            # its four sails
            a = math.tau * k / 4 + .3
            c, u, v = V((.24, head - .03, .74)), V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
            for ring in ((c, c + u * .15, c + u * .13 + v * .10),):
                part.face(list(ring), ("bus_red", "yellow", "wall_blue", "flower_pink")[k])
                part.face(list(ring)[::-1], ("bus_red", "yellow", "wall_blue", "flower_pink")[k])
    if kind == 2:
        for k in range(16):
            a, s = math.tau * k / 16, rng.uniform(.10, .17)
            part.box((s, s * .8, s * .7), (.60 * math.cos(a), 1.12 * math.sin(a), s * .25), rng.choice(("stone", "stone_lt", "stone_dk")), s * .2, turn=Z(rng.uniform(0, 90)))
    bottle_vase(part, (rng.choice((-1, 1)) * .24, head - .30, .06), seed, seed % 3 == 0)
    if seed % 2:
        flowers(part, (rng.uniform(-.15, .15), .0, .30 if kind != 3 else .2), seed + 5, .16, dry=False, count=5)
    if seed % 3 != 1:
        for k in range(2):
            candle(part, (-.30 + .13 * k, head - .22 + .06 * k, .04), rng.uniform(.05, .10), .024, False)
    return part


PIT = (1.0, 2.5, 1.45)                                # as wide as the hole in the ground, how long, how deep


def open_grave(seed=1, planks=True):
    """A grave that is dug and empty: a hole, earth on both sides, boards across it. It fills a
    gap of the ground; its edge is at z 0."""
    part, rng = Part(), random.Random(seed)
    w, d, deep = PIT
    x, y = w / 2, d / 2
    a, b = x - .06, y - .14                           # the hole is a little smaller than the gap
    ring = [(-a, -b), (a, -b), (a, b), (-a, b)]
    levels = [(0, 1.0), (.30, .97), (.75, .94), (deep, .88)]
    for (h0, s0), (h1, s1), color in zip(levels, levels[1:], ("wood", "adobe_dk", "wood_dk")):
        for (p, q), (r, s) in zip(ring, ring[1:] + ring[:1]):
            part.face([(p * s0, q * s0, -h0), (r * s0, s * s0, -h0), (r * s1, s * s1, -h1), (p * s1, q * s1, -h1)], color)
    part.face([(p * .88, q * .88, -deep) for p, q in ring], "inside")
    outer = [(-x - .02, -y - .02), (x + .02, -y - .02), (x + .02, y + .02), (-x - .02, y + .02)]
    for i in range(4):                                # the rim, trodden
        j = (i + 1) % 4
        part.face([(*outer[i], .004), (*outer[j], .004), (*ring[j], .012), (*ring[i], .012)], "plank_dk" if i % 2 else "wood")
    for s in (-1, 1):
        heap = Part()
        mound(heap, 2.3, .62, .42 if s > 0 else .30, seed * 3 + s)
        part.add(heap, Matrix.Translation((s * (x + .30), 0, 0)))
    if planks:
        for k, v in enumerate((-.75, .55)):
            part.box((1.75, .22, .045), (.05, v, .13 + .02 * k), "plank" if k else "plank_dk", .006, turn=Z(rng.uniform(-6, 6)))
    return part


def standing_spade(kind="shovel", seed=1):
    """A tool stuck in the earth and left there."""
    part = Part()
    tool(part, kind, (0, 0, -.10), (.10 * (1 if seed % 2 else -1), .16, 1.30))
    return part


def timber(seed=1):
    """Boards for the next crosses, and three that are ready."""
    part, rng = Part(), random.Random(seed)
    for k in range(9):
        part.box((1.9 + rng.uniform(-.3, .2), .13, .03), (rng.uniform(-.08, .08), -.32 + .15 * (k % 4), .05 + .034 * (k // 4)), ("plank", "plank_dk", "plank_lt")[k % 3], turn=Z(rng.uniform(-3, 3)))
    for k in range(3):
        lean = Matrix.Rotation(math.radians(90), 3, "X") @ Matrix.Rotation(math.radians(8 * k - 6), 3, "Z")
        c = V((-.35 + .40 * k, .05, .17 + .035 * k))
        part.box((.08, .03, 1.05), c, "plank_lt", turn=lean)
        part.box((.60, .03, .08), c + lean @ V((0, 0, .18)) + V((0, 0, .03)), "plank", turn=lean)
    return part


def strokes(wall, u, v, count, seed, size=.11, color="wall_white"):
    """Tallies in groups of five, as one counts with chalk."""
    rng = random.Random(seed)
    for k in range(count):
        g, r = k // 5, k % 5
        x = u + g * size * 1.7
        if r < 4:
            c = x + r * size * .28
            stripe(wall, (c + rng.uniform(-.006, .006), v), (c + rng.uniform(-.01, .01), v + size), .012, color, .012)
        else:
            stripe(wall, (x - size * .16, v + size * .15), (x + size * 1.02, v + size * .85), .012, color, .013)


def tally_board():
    """A blackboard of the shed: how many he buried each day, until he stopped counting."""
    part = Part()
    part.box((1.66, .03, 1.10), (0, .015, 0), "wood_lt", .006)
    wall = Wall(part, (-.78, -.001), (.78, -.001), -.50)
    wall.panel(0, 1.56, 0, 1.0, "iron_green", .003)
    for k, (day, count) in enumerate((("LUN", 2), ("MAR", 5), ("MIÉ", 9), ("JUE", 17), ("VIE", 24), ("SÁB", 0))):
        v = .84 - .155 * k
        kit.text(part, day, .075, wall.frame(.17, v + .045, .012), "wall_white", weight=1.0)
        strokes(wall, .38, v, count, k)
    stripe(wall, (.40, .11), (.62, .13), .012, "wall_white", .012)      # one stroke of chalk that led nowhere
    return part


# -- insides --------------------------------------------------------------------------------------
def blanket(part, at, size, color, seed=1, turn=0):
    """Folded or thrown on the ground: a soft flat heap."""
    rng, (w, d, h) = random.Random(seed), size
    rows = [[(s * w / 2 * k * rng.uniform(.94, 1.04), t * d / 2 * k * rng.uniform(.94, 1.04), z) for s, t in ((-1, -1), (0, -1.03), (1, -1), (1.03, 0), (1, 1), (0, 1.03), (-1, 1), (-1.03, 0))] for k, z in ((1, 0), (1, h * .6), (.86, h))]
    turned = Matrix.Translation(V(at)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    part.loft([[tuple(turned @ V(p)) for p in row] for row in rows], color)


def bottle(part, at, color="glass_lt", tall=.27, r=.04, turn=None):
    part.lathe([(r, 0), (r, tall * .62), (r * .42, tall * .84), (r * .42, tall)], 7, at, color, turn=turn)


def coffin(part, at, turn=0, long=2.0):
    """A plain closed one of light boards, on two trestles."""
    base = Matrix.Translation(V(at)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    body = Part()
    for y in (-long * .32, long * .32):
        for s in (-1, 1):
            bar(body, (s * .34, y - .16, 0), (s * .22, y, .58), .022, "wood")
            bar(body, (s * .34, y + .16, 0), (s * .22, y, .58), .022, "wood")
        body.box((.70, .08, .06), (0, y, .60), "wood")
    outline = [(-.20, -long / 2), (.20, -long / 2), (.33, long * .22), (.24, long / 2), (-.24, long / 2), (-.33, long * .22)]
    body.loft([[(x, y, .64) for x, y in outline], [(x * 1.06, y, .98) for x, y in outline]], "plank")
    body.loft([[(x * 1.14, y * 1.02, .98) for x, y in outline], [(x * 1.10, y * 1.01, 1.04) for x, y in outline]], "plank_lt")
    for k in range(6):
        body.box((.03, .03, .015), ((-1) ** k * .22, -long * .4 + long * .16 * k, 1.045), "iron")
    part.add(body, base)
    return base


def chapel_things():
    """The chapel as the last ones left it. In its own axes, floor at z 0, the door towards -Y."""
    part, rng = Part(), random.Random(4)
    x = CW / 2 - THICK
    # Before the altar: one that nobody came back for, and two trestles that stayed empty.
    base = coffin(part, (2.45, 6.35, 0), 90)
    for k in range(3):
        flowers(part, base @ V((-.10 + .10 * k, -.35 + .34 * k, 1.05)), 60 + k, .19, dry=k == 1, count=6)
    for y in (-.62, .62):
        for s in (-1, 1):
            bar(part, (-2.45 + y - .16, 6.35 + s * .34, 0), (-2.45 + y, 6.35 + s * .22, .58), .022, "wood")
            bar(part, (-2.45 + y + .16, 6.35 + s * .34, 0), (-2.45 + y, 6.35 + s * .22, .58), .022, "wood")
        part.box((.08, .70, .06), (-2.45 + y, 6.35, .60), "wood")
    blanket(part, (-2.35, 6.35, .63), (.62, .40, .10), "paper", 3, 12)
    # A confessional beside the door, its curtain half open.
    c = V((3.42, -6.75, 0))
    for y, wide in ((-.92, .06), (0, .06), (.92, .06)):
        part.box((1.0, wide, 2.15), c + V((.12, y, 1.08)), "wood", .01)
    part.box((.05, 1.9, 2.15), c + V((.60, 0, 1.08)), "wood_dk")
    part.box((1.14, 2.02, .12), c + V((.10, 0, 2.20)), "wood_dk", .02)
    part.prism([(-1.0, 0), (1.0, 0), (0, .42)], .10, kit.frame(tuple(c + V((-.42, 0, 2.26))), (0, -1, 0), (0, 0, 1)), "wood")
    part.box((.44, .82, .06), c + V((.35, .46, .46)), "wood_lt")
    part.box((.04, .80, .95), c + V((-.36, .46, .48)), "wood", .01)
    for k in range(5):
        part.box((.04, .075, 1.20 if k < 3 else .9), c + V((-.36 + .02 * (k % 2), .12 + .075 * k, 1.52 if k < 3 else 1.67)), "zocalo_red" if k % 2 else "bus_red_dk")
    for k in range(4):
        part.box((.05, .50, .02), c + V((-.02, -.46, 1.30 + .08 * k)), "wood_lt")
    # Our Lady of nobody in particular, in a blue cloak, with what people left at her feet.
    c = V((-3.55, 7.9, 0))
    part.box((.80, .70, .95), c + V((0, 0, .475)), "stone_lt", .04)
    part.box((.92, .82, .08), c + V((0, 0, .98)), "wall_white", .02)
    part.lathe([(.25, 0), (.27, .10), (.19, .55), (.20, .85), (.09, 1.00)], 9, c + V((0, 0, 1.02)), "canvas")
    part.lathe([(.30, .05), (.25, .55), (.25, .86), (.15, 1.02), (.15, 1.22), (.05, 1.32)], 7, c + V((.05, .07, 1.02)), "wall_blue", phase=.2)
    part.lathe([(.05, 0), (.10, .07), (.10, .15), (.05, .22)], 8, c + V((-.02, -.04, 2.0)), "arepa")
    for k in range(5):
        vase(part, c + V((-.62 + .28 * k, -.62 - .10 * (k % 2), 0)), 80 + k, k % 2 == 0, ("clay", "steel", "glass_lt")[k % 3], .24)
    # Slips of paper on a cork board beside the door, and on its other side small plates of thanks.
    wall = Wall(part, (3.35, -CD / 2 + NOOK + THICK), (1.15, -CD / 2 + NOOK + THICK))
    wall.slab(.30, 2.10, .92, 1.98, "wood", .035)
    wall.panel(.36, 2.04, .98, 1.92, "card_dk", .038)
    for k, (name, u, v) in enumerate((("pray_0", .62, 1.72), ("pray_1", 1.06, 1.68), ("pray_2", 1.56, 1.74), ("pray_3", .74, 1.26), ("pray_4", 1.34, 1.20))):
        slip = Part()
        lines, wide, size, color = NOTICES[name]
        sheet(slip, lines, (0, 0, 0), wide, size, color, tilt=(-4, 3, -2, 5, -3)[k], tape=False)
        part.add(slip, Matrix.Translation(wall.at(u, v, .046)) @ Matrix.Rotation(math.pi, 4, "Z"))
        wall.slab(u - .012, u + .012, v + .055, v + .079, "bus_red", .062)
    wall = Wall(part, (-1.3, -CD / 2 + NOOK + THICK), (-3.5, -CD / 2 + NOOK + THICK))
    for k in range(11):
        u, v = .35 + .34 * (k % 4), 1.20 + .24 * (k // 4)
        wall.slab(u - .12, u + .12, v - .08, v + .08, ("stone_lt", "bone", "yellow_dk")[k % 3], .02)
        wall.panel(u - .07, u + .07, v - .008, v + .008, "stone_dk", .024)
    # Somebody slept here, near the candles.
    blanket(part, (-3.78, -6.55, 0), (.78, 1.62, .10), "wall_blue_dk", 6)
    blanket(part, (-3.78, -6.30, .10), (.76, .95, .07), "wool_red", 7, 4)
    blanket(part, (-3.78, -7.15, .10), (.50, .30, .12), "canvas", 8)
    for k, (a, b) in enumerate(((-3.20, -7.0), (-3.24, -6.84), (-3.16, -6.2))):
        bottle(part, (a, b, 0), "glass_lt" if k else "clay", .26)
    for k in range(4):                                # wax on the floor where candles stood in a row
        part.lathe([(.07, 0), (.05, .012), (.02, .02)], 7, (-.9 + .22 * k, 7.0, 0), "canvas")
    return part


def ledger(part, at, turn=0, seed=1):
    """The book of burials, open where the last ones were written down."""
    base = Matrix.Translation(V(at)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    book = Part()
    book.box((.66, .44, .022), (0, 0, .011), "wool_red", .006)
    for s in (-1, 1):
        lift = lambda u: .03 + .026 * math.sin(math.pi * min(1, u * 1.25)) if u < .8 else .034
        us = [0, .25, .55, 1]
        for a, b in zip(us, us[1:]):
            ring = [(s * .31 * a, -.20, lift(a) if a else .026), (s * .31 * b, -.20, lift(b)), (s * .31 * b, .20, lift(b)), (s * .31 * a, .20, lift(a) if a else .026)]
            book.face(ring if s > 0 else ring[::-1], "paper")
    flat = lambda u, v: Matrix.Translation((u, v, .062))
    for k in range(6):
        v = .145 - .055 * k
        kit.text(book, ("JUE", "JUE", "VIE", "VIE", "VIE", "SÁB")[k], .021, flat(-.262, v), "wall_blue_dk", weight=.9)
        book.face([(-.17, v - .004, .062), (-.17 + (.12, .10, .13, .08, .11, .05)[k], v - .004, .062), (-.17 + (.12, .10, .13, .08, .11, .05)[k], v + .004, .062), (-.17, v + .004, .062)], "ink")
    for k in range(4):
        kit.text(book, "SIN NOMBRE", .021, flat(.155, .145 - .055 * k), "ink", weight=.9)
    for k in range(7):
        v = .118 - .055 * k
        if v > -.19:
            for s in (-1, 1):
                a, b = sorted((s * .04, s * .29))
                book.face([(a, v, .0615), (b, v, .0615), (b, v + .0016, .0615), (a, v + .0016, .0615)], "steel_dk")
    book.box((.16, .010, .010), (.20, -.13, .070), "yellow_dk", turn=Z(24))
    part.add(book, base)


def office_things():
    """The porter's lodge, where burials were written down: the desk with the book, ledgers, a
    plan of the ground, keys, a telephone with nobody at the other end."""
    part, rng = Part(), random.Random(7)
    w, d = LODGE
    x, y = w / 2 - .22, d / 2 - .22
    part.box((1.7, .74, .06), (.95, -y + .55, .76), "wood", .01)
    for a in (.17, 1.73):
        part.box((.05, .62, .72), (a, -y + .55, .37), "wood_dk")
    part.box((.44, .60, .58), (.42, -y + .55, .44), "wood_dk", .01)
    for k in range(3):
        part.box((.40, .02, .17), (.42, -y + .86, .24 + .20 * k), "wood_lt")
        part.box((.09, .03, .02), (.42, -y + .88, .24 + .20 * k), "steel")
    ledger(part, (1.02, -y + .60, .79), 180)
    part.box((.28, .20, .22), (.26, -y + .42, .90), "clay", .03)            # a dead radio
    part.box((.10, .01, .08), (.22, -y + .53, .92), "steel")
    bar(part, (.36, -y + .40, 1.0), (.50, -y + .36, 1.36), .006, "steel")
    part.lathe([(.07, 0), (.07, .015), (.012, .03), (.012, .30)], 8, (1.66, -y + .40, .79), "iron_green")
    part.lathe([(.13, 0), (.05, .11)], 9, (1.60, -y + .46, 1.02), "iron_green")
    part.box((.44, .42, .05), (1.02, -y + 1.42, .45), "wood_lt", .01)
    part.box((.44, .05, .50), (1.02, -y + 1.63, .72), "wood_lt", .01)
    for a in (.84, 1.20):
        for b in (1.25, 1.61):
            part.box((.045, .045, .44), (a, -y + b, .22), "wood_dk")
    # Sixty years of the dead in cloth covers.
    part.box((.34, 1.9, .05), (x - .17, .15, .10), "wood_dk")
    for z in (.10, .56, 1.02, 1.48, 1.94):
        part.box((.34, 1.9, .04), (x - .17, .15, z), "wood")
    for b in (-.80, 1.10):
        part.box((.34, .05, 2.0), (x - .17, b, 1.0), "wood_dk")
    for r in range(4):
        b = -.74
        while b < 1.0:
            t = rng.uniform(.05, .10)
            if rng.random() < .86:
                h = rng.uniform(.30, .38)
                part.box((.24, t * .92, h), (x - .16, b + t / 2, .12 + .46 * r + h / 2), rng.choice(("wool_red", "zocalo_green", "wood", "ink", "zocalo_blue", "cover_dk", "wool_red")))
                part.box((.006, t * .6, .06), (x - .284, b + t / 2, .12 + .46 * r + h * .72), "paper")
            b += t
    # A camp bed, a cupboard, and the board with the keys, as before.
    part.box((1.9, .80, .20), (.75, y - .42, .30), "wood_dk", .02)
    part.box((1.86, .78, .14), (.75, y - .42, .46), "wool_red", .04)
    part.box((.40, .58, .12), (1.45, y - .42, .58), "canvas", .03)
    part.box((.95, .45, 1.7), (-1.0, y - .24, .85), "green_wood", .02)
    for s in (-1, 1):
        part.box((.42, .03, 1.5), (-1.0 + s * .22, y - .475, .90), "green_wood_lt", .01)
    part.box((1.1, .04, .62), (-x + .02, -.1, 1.55), "wood_lt", turn=Z(90))
    for k in range(12):
        if k not in (4, 7, 9):
            part.box((.02, .03, .10), (-x + .06, -.52 + .17 * (k % 6), 1.68 - .26 * (k // 6)), "yellow_dk" if k % 3 else "steel")
    # The plan of the ground over the bed.
    back = Wall(part, (.0, y), (1.7, y))
    back.slab(0, 1.6, 1.15, 2.15, "wood", .03)
    back.panel(.05, 1.55, 1.20, 2.10, "canvas", .034)
    for r, color in ((1.0, "clay_a"), (.72, "grass")):
        shape(back, [(.80 + .36 * r * math.cos(math.tau * k / 14), 1.65 + .40 * r * math.sin(math.tau * k / 14)) for k in range(14)], color, .037 + .003 * (r < 1))
    back.panel(.775, .825, 1.33, 2.02, "canvas", .044)
    back.panel(.76, .84, 1.24, 1.36, "honey", .046)
    for k in range(6):
        for u in (.20, 1.32):
            back.panel(u, u + .09, 1.30 + .125 * k, 1.38 + .125 * k, "stone", .038)
    for u, v in ((.34, 1.27), (.40, 1.27), (.46, 1.27), (.52, 1.27), (.58, 1.27), (.64, 1.27), (.70, 1.27)):
        stripe(back, (u - .016, v - .018), (u + .016, v + .018), .008, "bus_red", .048)
    # The telephone, off its hook.
    side = Wall(part, (-x, 1.2), (-x, .5))
    side.slab(.18, .42, 1.30, 1.62, "ink", .08, 0, .02)
    side.panel(.22, .38, 1.36, 1.48, "steel", .084)
    bar(part, side.at(.30, 1.32, .09), side.at(.34, .74, .10), .006, "ink")
    part.box((.05, .05, .20), side.at(.35, .66, .10), "ink", .015, turn=Matrix.Rotation(.3, 3, "X"))
    return part


def shed_more():
    """What came to the gardener's shed in the last weeks. In the axes of the shed."""
    part = Part()
    w, d = HUT
    x, y = w / 2 - .2, d / 2 - .2
    # Trestles with a cross half made, saw and nails.
    for a in (.35, 1.65):
        for s in (-1, 1):
            bar(part, (a - .16, -1.15 + s * .26, 0), (a, -1.15 + s * .10, .66), .022, "plank_dk")
            bar(part, (a + .16, -1.15 + s * .26, 0), (a, -1.15 + s * .10, .66), .022, "plank_dk")
        part.box((.08, .56, .07), (a, -1.15, .68), "plank_dk")
    part.box((1.75, .10, .035), (1.0, -1.18, .735), "plank_lt")
    part.box((.10, .62, .035), (1.45, -1.12, .77), "plank")
    part.box((.44, .012, .11), (.62, -1.02, .80), "steel", turn=Matrix.Rotation(1.5, 3, "X"))
    part.box((.12, .05, .10), (.36, -1.02, .80), "wood_lt", .01)
    for k in range(7):
        part.box((.008, .05, .008), (1.02 + .035 * k, -.98 + .012 * (k % 3), .722), "steel_dk", turn=Z(37 * k))
    for k in range(26):                               # sawdust
        a, r = k * 2.4, .10 + .024 * k
        part.box((.05, .04, .008), (1.0 + r * math.cos(a), -1.15 + r * .7 * math.sin(a), .004), "plank_lt", turn=Z(k * 40))
    # Boards against the wall, a rope, boots, a raincoat and a hat that will not be put on again.
    for k in range(7):
        part.box((.15, .03, 2.1), (-x + 2.1 + .13 * k, y - .10 - .02 * (k % 2), 1.04), ("plank", "plank_dk", "plank_lt")[k % 3], turn=Matrix.Rotation(-.07, 3, "X"))
    for k in range(3):
        part.lathe([(.17, .0), (.19, .02), (.17, .045), (.14, .02), (.17, 0)], 10, (3.0, -2.35, .02 + .045 * k), "cover", caps=(False, False))
    for s in (-1, 1):
        part.box((.11, .27, .09), (-2.2 + s * .08, -.10, .045), "iron_green", .02)
        part.lathe([(.055, .08), (.065, .30)], 7, (-2.2 + s * .08, -.02, 0), "iron_green")
    c = V((x - .09, .55, 0))
    part.loft([[(c.x + t * .07, c.y + s * a, z) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::-1] for a, z in ((.30, .75), (.27, 1.2), (.24, 1.62), (.09, 1.74))], "yellow_dk")
    part.lathe([(.20, 1.78), (.20, 1.80), (.10, 1.81), (.10, 1.90), (.02, 1.93)], 9, c + V((-.12, 0, 0)), "plank_lt")
    # Lunch for one.
    part.box((.24, .17, .10), (.55, y - .38, .945), "steel", .02)
    bottle(part, (.36, y - .50, .895), "zocalo_green", .28)
    return part


def vault_things(kind):
    """What stands in a family's vault. In its axes, the door towards -Y; 3.2 by 3.3 m."""
    part = Part()
    x, y = MW / 2 - .28, MD / 2 - .28
    if kind == 0:                                     # a family lived here for some days
        blanket(part, (-x + .48, .10, .02), (.84, 1.80, .10), "wall_blue_dk", 2)
        blanket(part, (-x + .50, .55, .12), (.80, .90, .07), "wall_terra", 3, 3)
        blanket(part, (-x + .48, -.72, .12), (.46, .30, .11), "canvas", 4)
        blanket(part, (x - .52, -.35, .02), (.72, 1.25, .09), "flower_pink", 5, -4)
        blanket(part, (x - .52, -.80, .11), (.40, .26, .10), "canvas", 6)
        part.lathe([(.06, 0), (.07, .09), (.045, .14)], 8, (x - .30, .52, .02), "wool_lt")          # a toy bear, sitting
        part.lathe([(.02, .13), (.055, .17), (.05, .23), (.01, .26)], 8, (x - .30, .52, .02), "wool_lt")
        for s in (-1, 1):
            part.lathe([(.022, .23), (.022, .27)], 6, (x - .30 + s * .04, .52, .02), "wool_lt")
            part.box((.05, .10, .045), (x - .30 + s * .05, .44, .05), "wool_lt", .015)
        for k in range(3):
            bottle(part, (.35 + .12 * k, 1.0 + .05 * (k % 2), .02), "glass_lt", .30, .045)
        part.lathe([(.12, 0), (.14, .10)], 9, (-.42, .72, .02), "steel_dk")
        side = Wall(part, (x, -1.0), (x, 1.2))
        # A drawing of a house with a sun, held by two drops of wax.
        side.panel(.86, 1.24, 1.20, 1.48, "paper", .045)
        shape(side, [(.95, 1.24), (1.10, 1.24), (1.10, 1.34), (1.025, 1.40), (.95, 1.34)], "bus_red", .049)
        shape(side, [(1.18 + .025 * math.cos(math.tau * k / 7), 1.43 + .025 * math.sin(math.tau * k / 7)) for k in range(7)], "yellow", .049)
        side.panel(.88, 1.22, 1.215, 1.235, "leaf", .049)
    elif kind == 1:                                   # somebody comes here every day
        for k in range(4):
            vase(part, (-.62 + .42 * k, y - .62, .02), 130 + k, k == 2, ("clay", "steel")[k % 2], .26)
        part.box((.34, .34, .05), (.85, .35, .45), "wood_lt", .01)
        for a in (-.13, .13):
            for b in (-.13, .13):
                part.box((.04, .04, .43), (.85 + a, .35 + b, .23), "wood")
        blanket(part, (.85, .35, .475), (.30, .24, .05), "wool", 9, 14)
        tool(part, "broom", (-x + .16, .2, .02), (-.05, .12, 1.25))
    elif kind == 2:                                   # a stone was taken out, and nobody put it back
        part.box((.80, .07, .62), (x - .20, -.25, .34), "bone", .01, turn=Matrix.Rotation(-.24, 3, "Y") @ Z(90))
        for k in range(7):
            s = .06 + .02 * (k % 4)
            part.box((s, s, s * .7), (x - .62 - .11 * (k % 3), -.5 + .17 * k, .02 + s * .3), ("stone", "stone_lt", "bone")[k % 3], s * .15, turn=Z(31 * k))
        for k in range(3):
            part.lathe([(.15, 0), (.17, .02), (.15, .045), (.12, .02), (.15, 0)], 9, (-x + .36, -.62, .02 + .045 * k), "cover", caps=(False, False))
        tool(part, "pick", (-x + .22, .62, .02), (-.08, .10, .86))
    else:                                             # a stove, tins and a satchel
        blanket(part, (-x + .48, -.1, .02), (.80, 1.75, .10), "zocalo_green", 11)
        blanket(part, (-x + .48, -.78, .12), (.44, .28, .10), "canvas", 12)
        part.lathe([(.11, 0), (.11, .16), (.05, .18)], 9, (x - .45, -.10, .02), "wall_blue")
        for k in range(3):
            a = math.tau * k / 3
            bar(part, (x - .45 + .10 * math.cos(a), -.10 + .10 * math.sin(a), .18), (x - .45 + .13 * math.cos(a), -.10 + .13 * math.sin(a), .25), .008, "steel_dk")
        part.lathe([(.12, .25), (.135, .37)], 10, (x - .45, -.10, .02), "steel")
        for k in range(6):
            part.lathe([(.04, 0), (.04, .09)], 8, (x - .22 - .10 * (k % 3), .42 + .11 * (k // 3), .02), ("bus_red", "yellow", "steel")[k % 3])
        part.box((.36, .16, .40), (x - .36, .95, .22), "wall_blue", .05)
        part.box((.28, .06, .20), (x - .36, .86, .16), "yellow", .03)
    return part


def flower_shop(seed=1):
    """One of the florists that is still open: its shutter up, one room behind it. Its front to
    -Y and as wide as the others; the awning over the pavement is the same."""
    part, d = Part(), 4.6
    x, y = UNIT / 2, d / 2
    wall = Wall(part, (-x, -y), (x, -y))
    wall.panel(0, UNIT, 2.45, LOW, "wall_white")
    a, b = .30, UNIT - .30
    for u, v in ((0, a), (b, UNIT)):
        wall.slab(u, v, 0, 2.45, "wall_white", 0, -.30)
        wall.panel(u, v, 0, .5, "stain", .01)
    wall.slab(a - .05, b + .05, 2.28, 2.62, "green_wood_dk", .12, -.12, .05)        # the shutter, rolled up
    stains(wall, .0, UNIT, LOW, seed, 4, .3)
    inner = [((-x + .12, y - .15), (-x + .12, -y + .30)), ((x - .12, -y + .30), (x - .12, y - .15)), ((x - .12, y - .15), (-x + .12, y - .15))]
    for k, (p, q) in enumerate(inner):
        side = Wall(part, p, q)
        side = Wall(part, q, p) if side.n.dot(V((-(p[0] + q[0]) / 2, -(p[1] + q[1]) / 2, 0))) < 0 else side
        side.panel(0, side.long, 0, 1.15, "zocalo_green")
        side.panel(0, side.long, 1.15, LOW, "wall_white_dk")
        side.panel(0, side.long, 1.13, 1.17, "wall_white", .006)
    for s in (-1, 1):                                 # what one sees of the walls from outside
        part.face([(s * (x - .30), -y + .30, 0), (s * (x - .12), -y + .30, 0), (s * (x - .12), -y + .30, 2.45), (s * (x - .30), -y + .30, 2.45)][::-s], "wall_white_dk")
    floor(part, -x + .12, -y, x - .12, y - .15, .012, .5, ("brick_lt", "clay_c"), seed)
    part.face([(-x, y, LOW - .02), (x, y, LOW - .02), (x, -y, LOW - .02), (-x, -y, LOW - .02)], "wood_dk")
    corrugated(part, -x, x, -y - 2.3, 2.42, -y + .1, LOW + .02, seed=seed)
    for s in (-1, 1):
        bar(part, (s * (x - .06), -y - 2.2, 0), (s * (x - .06), -y - 2.2, 2.42), .03, "steel_dk")
    part.box((UNIT, .16, .34), (0, -y + .2, LOW + .17), "wall_white_dk")
    corrugated(part, -x, x, -y + .3, LOW + .30, y, LOW + .10, ("stone", "steel_dk", "stone_dk"), seed + 5, .7)
    return part


def flower_shop_things(seed=1):
    """Its counter, buckets, ribbons and wreaths; the middle stays free."""
    part, rng = Part(), random.Random(seed)
    x, y = UNIT / 2 - .12, 4.6 / 2 - .15
    part.box((1.9, .56, .06), (-.45, y - .95, .92), "plank", .01)           # the counter, across the back
    part.box((1.84, .50, .88), (-.45, y - .95, .45), "wall_green_dk")
    for k in range(3):                                # ribbon, scissors, string
        part.lathe([(.05, 0), (.05, .07)], 9, (-1.15 + .15 * k, y - .85, .95), ("bus_red", "canvas", "flower_pink")[k])
    part.box((.70, .05, .004), (-.75, y - 1.05, .953), "canvas", turn=Z(12))
    back = Wall(part, (x, y), (-x, y)) if False else Wall(part, (-x, y), (x, y))
    for k, (u, v) in enumerate(((.55, 1.95), (1.35, 2.0), (2.2, 1.9), (3.1, 1.98))):        # wreaths, one still without flowers
        c = back.at(u, v, .06)
        for i in range(12):
            t = math.tau * i / 12
            color = "plank_dk" if k == 2 else ("leaf_dk", "green_wood", "leaf_dk")[i % 3]
            part.box((.13, .06, .09), c + V((.24 * math.cos(t), 0, .24 * math.sin(t))), color, .015, turn=Matrix.Rotation(-t, 3, "Y"))
            if k != 2 and i % 2 == 0:
                part.lathe([(.02, 0), (.05, .03), (.02, .06)], 6, c + V((.24 * math.cos(t), -.04, .24 * math.sin(t))), ("canvas", "flower_red", "yellow_lt", "flower_pink")[(k + i) % 4], axis="Y", turn=Z(180))
        if k == 1:
            part.box((.62, .008, .11), c + V((0, -.08, -.02)), "canvas", turn=Matrix.Rotation(-.22, 3, "Y"))
            kit.text(part, "SIEMPRE", .06, Matrix.Translation(c + V((0, -.088, -.02))) @ Matrix.Rotation(-.22, 4, "Y") @ Matrix.Rotation(math.radians(90), 4, "X"), "wall_blue_dk", weight=1.0)
    for s in (-1, 1):                                 # stepped benches with buckets along both sides
        for r in range(2):
            part.box((.40, 2.5, .24 + .28 * r), (s * (x - .60 + .40 * r), -.55, .12 + .14 * r), "plank_dk" if r else "plank")
            for k in range(6):
                if rng.random() < .80:
                    c = V((s * (x - .60 + .40 * r), -1.58 + .41 * k, .24 + .28 * r))
                    part.lathe([(.09, 0), (.125, .22)], 7, c, rng.choice(("ink", "wall_blue", "bus_red", "cart_green", "steel")))
                    if rng.random() < .75:
                        flowers(part, c + V((0, 0, .18)), rng.randrange(999), .20, dry=rng.random() < .6, count=5)
    for k in range(16):                               # petals and stalks on the floor
        a, r = rng.uniform(0, math.tau), rng.uniform(.1, 1.0)
        part.box((.05, .035, .006), (r * math.cos(a) * .7, -.6 + r * math.sin(a) * 1.4, .016), rng.choice(("flower_red", "canvas", "leaf_dk", "flower_pink")), turn=Z(rng.uniform(0, 180)))
    return part


def stake(kind, seed=1):
    """A sheet on a stick in the ground."""
    part = Part()
    lines, wide, size, color = NOTICES[kind]
    bar(part, (0, .03, -.1), (.02, .03, .84), .014, "plank_dk")
    return sheet(part, lines, (.02, 0, .82), wide, size, color, tilt=(-3, 4)[seed % 2])


def bus_stop():
    """A shelter on Calle 26, blue-grey, its glass gone, a bench, and a list on its side."""
    part = Part()
    for u in (-1.9, 1.9):
        for v in (-.05, 1.15):
            part.box((.09, .09, 2.45), (u, v, 1.22), "steel_dk")
    part.box((4.3, 1.75, .12), (0, .45, 2.5), "wall_blue_dk", .03)
    part.box((4.3, .06, .26), (0, -.42, 2.44), "wall_blue")
    kit.text(part, "PARADERO", .13, Matrix.Translation((-.9, -.455, 2.44)) @ Matrix.Rotation(math.radians(90), 4, "X"), "plate", weight=1.2)
    part.box((2.4, .38, .06), (-.5, .92, .46), "steel", .01)
    for u in (-1.5, .5):
        part.box((.06, .30, .44), (u, .92, .22), "steel_dk")
    part.box((3.7, .04, .08), (0, 1.15, .95), "steel_dk")
    part.box((.06, 1.10, 1.6), (1.9, .55, 1.25), "plate", .01)
    for side in (Wall(part, (1.87, 1.10), (1.87, 0)), Wall(part, (1.93, 0), (1.93, 1.10))):       # its timetable, and what somebody wrote over it
        side.panel(.08, 1.02, 1.72, 1.96, "wall_blue_dk", .004)
        for k in range(7):
            side.panel(.10, .10 + (.78, .62, .84, .55, .80, .70, .48)[k], 1.00 + .09 * k, 1.03 + .09 * k, "steel_dk", .004)
        side.words("YA NO PASA", .55, 1.32, .125, "bus_red", .009)
    for k in range(9):                                # crumbs of glass
        part.box((.07, .05, .006), (-1.2 + .31 * k, 1.05 + .1 * math.sin(k * 2.1), .004), "glass_lt", turn=Z(40 * k))
    return part


def water_tap():
    """A tap on a stub of wall, with the watering cans that hang there."""
    part = Part()
    part.box((.80, .24, 1.15), (0, .12, .575), "wall_white", .02)
    part.box((.90, .34, .08), (0, .12, 1.18), "tile_b", .01)
    part.box((.72, .55, .16), (0, -.26, .08), "stone", .02)
    part.box((.54, .38, .02), (0, -.26, .165), "stone_dk")
    bar(part, (0, 0, .82), (0, -.16, .82), .018, "yellow_dk")
    bar(part, (0, -.15, .82), (0, -.16, .74), .016, "yellow_dk")
    for k, (u, color) in enumerate(((-.30, "cart_green"), (.30, "bus_red"))):
        part.lathe([(.10, 0), (.12, .20)], 8, (u, -.62 - .12 * k, 0), color)
        bar(part, (u + .10, -.62 - .12 * k, .10), (u + .30, -.66 - .12 * k, .24), .014, color)
    return part


def wreath_stand(seed=1):
    """A wreath on three legs, left where the ceremony was."""
    part = Part()
    for a, b in ((-.30, -.10), (.30, -.10), (0, .42)):
        bar(part, (a, b, 0), (a * .2, 0, 1.45), .016, "plank_dk")
    for i in range(14):
        t = math.tau * i / 14
        c = V((.34 * math.cos(t), -.09, 1.02 + .34 * math.sin(t)))
        part.box((.17, .08, .12), c, ("leaf_dk", "adobe", "green_wood")[(i + seed) % 3], .02, turn=Matrix.Rotation(-t, 3, "Y"))
        if (i + seed) % 3:
            part.lathe([(.02, 0), (.055, .035), (.02, .065)], 6, c + V((0, -.04, 0)), ("canvas", "wool", "flower_pink")[(i + seed) % 3], axis="Y", turn=Z(180))
    for s in (-1, 1):
        part.box((.07, .008, .55), (s * .08, -.14, .55), "canvas", turn=Matrix.Rotation(s * .12, 3, "Y"))
    return part
