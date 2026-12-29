"""Loose pieces for doña Rosa's shop: only what casa_terracota does not have yet.

One node per piece, front to -Y, origin at the centre of the base, real size. Things that
hang (`colgante_*`, `ristra_*`) have it where they hang from, on top; paper and boards for a
wall (`aviso_*`, `precio_*`, `pizarra_*`, `nota_*`) at the foot of their back, on y = 0.
`nevera_tienda` stands where the shop's closed cooler does (.66 x .60 x 1.86 m); its door
and its goods are nodes of their own, so the shop can be emptied. `open` in degrees.

Run: Blender --background --factory-startup --python tienda.py [-- look DIR MODE ITEM... | -- preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit
import lucia
from callejero import TONES, WALL, line, notice, shape
from colombianos import at, blob, round_text, scrawl
from comida import tuber
from kit import GLASS, Part, frame, text
from objetos import UP, disc, flat, front, rect, rod, settle, turn, wrap

V = Vector


# -- helpers ------------------------------------------------------------------
def ball(p, spot, r, color, sides=6, squash=.9, turned=0.0, bands=None):
    """Tomato, bun: closed, four bands."""
    p.lathe([(0, -r * squash), (r * .86, -r * .45 * squash), (r, r * .20 * squash), (r * .55, r * .82 * squash), (0, r * .90 * squash)], sides, spot, color, phase=turned, caps=(False, False), colors=bands)


def bottle(p, spot, r, h, body, cap, label=None, neck=.36):
    """Bottle with its drink in it: straight body, shoulder, thin neck and cap."""
    a = h * (1 - neck)
    p.lathe([(r, 0), (r, a), (r * .38, h * .86), (r * .36, h)], 6, spot, body, colors=[body, body, cap], caps=(False, True))
    if label:
        p.lathe([(r * 1.03, a * .38), (r * 1.03, a * .78)], 6, spot, label, caps=(False, False))


def label(p, spot, r, z, lines, color):
    """Name on a six-sided bottle, lying on the two flat sides that meet in front.
    `lines`: words, height, v."""
    q, inner = Part(), r * 1.03 * math.cos(math.pi / 6)
    for words, height, v in lines:
        for vert in {k for f in text(q, words, height, Matrix(), color, 1.8, 1.4, lift=0) for k in f.verts}:
            a = vert.co.x / r
            out = (inner + .0020) / math.cos(abs(a) - math.pi / 6)
            vert.co = V((out * math.sin(a), -out * math.cos(a), z + v + vert.co.y))
    p.add(q, Matrix.Translation(spot))


def can(p, spot, r, h, color, band):
    p.lathe([(r, 0), (r, h * .30), (r, h * .72), (r * .90, h)], 6, spot, color, colors=[color, band, color], caps=(False, True))


def bagged(p, m, w, d, h, color, band=None):
    """Pillow bag standing up: milk, snacks."""
    ring = lambda z, kx, ky: [V((x * w / 2 * kx, y * d / 2 * ky, z)) for x, y in ((-1, 0), (-.55, -1), (.55, -1), (1, 0), (.55, 1), (-.55, 1))]
    q = Part()
    q.loft([ring(0, .96, .60), ring(h * .22, 1, 1), ring(h * .66, .97, .85), ring(h, .94, .10)], color, colors=lambda i, j: band if band and i == 1 else None)
    p.add(q, m)


# -- the cooler ---------------------------------------------------------------------------
W, D, H = .66, .60, 1.86
LOW, TOP = .26, 1.56                    # opening of the door
SHELVES = (.30, .62, .92, 1.23)
HINGE = V((-W / 2 + .012, -D / 2 - .004, LOW))


def cerro(p, m, k=1.0):
    """Mark of the invented soft drink: two hills and a strip of fog."""
    put = lambda pts: [(u * k, v * k) for u, v in pts]
    shape(p, m, put([(-.095, -.030), (-.020, .050), (.018, .012), (.052, .036), (.105, -.030)]), "bus_blue_dk", .0010)
    line(p, m, put([(-.110, -.012), (.060, -.012)]), .013 * k, "paint", .0022)
    line(p, m, put([(-.050, .010), (.115, .010)]), .010 * k, "paint", .0022)


def nevera_tienda():
    """Upright shop cooler, open at the front, with the sign of a soft drink of our own."""
    p = Part()
    t = .040
    p.box((W, D - .05, LOW), (0, .025, LOW / 2), "steel_dk")
    p.box((W, .05, LOW - .05), (0, -D / 2 + .025, LOW / 2 + .025), "bus_blue", .006)
    for i in range(5):
        p.box((.46, .008, .012), (0, -D / 2 - .003, .085 + .028 * i), "ink", 0)
    p.box((W, t, TOP - LOW), (0, D / 2 - t / 2, (LOW + TOP) / 2), "plate")
    for s in (-1, 1):
        p.box((t, D - t, TOP - LOW), (s * (W / 2 - t / 2), -t / 2, (LOW + TOP) / 2), "bus_blue")
        p.face([V((s * (W / 2 - t - .001), y, z)) for y, z in ((-D / 2 + .01, LOW), (D / 2 - t, LOW), (D / 2 - t, TOP), (-D / 2 + .01, TOP))][::-s], "plate")
        rod(p, [(s * (W / 2 - t - .012), -D / 2 + .045, LOW), (s * (W / 2 - t - .012), -D / 2 + .045, TOP)], .006, "lamp", 4)
    p.box((W + .01, D + .01, H - TOP), (0, 0, (H + TOP) / 2), "bus_blue", .012)
    p.face([V((x, y, LOW + .001)) for x, y in ((-W / 2 + t, -D / 2 + .01), (W / 2 - t, -D / 2 + .01), (W / 2 - t, D / 2 - t), (-W / 2 + t, D / 2 - t))], "steel")
    m = front(-D / 2 - .005, (H + TOP) / 2)
    flat(p, m, rect(0, 0, W - .06, H - TOP - .06), "neon_y", .0015)
    q = m @ Matrix.Translation((-.215, .004, .0015))
    cerro(p, q, .72)
    text(p, "NIEBLA", .070, m @ Matrix.Translation((.075, .020, 0)), "bus_blue_dk", 1.8, 1.4, lift=.0030)
    text(p, "GASEOSAS", .030, m @ Matrix.Translation((.075, -.058, 0)), "bus_red", 1.6, 1.8, lift=.0030)
    for z in SHELVES[1:]:
        p.box((W - 2 * t - .01, D - .11, .010), (0, .012, z - .005), "steel", 0)
        p.box((W - 2 * t - .01, .010, .026), (0, -D / 2 + .066, z), "chrome", 0)
        for i in range(3):
            flat(p, front(-D / 2 + .061, z + .001, -.17 + .17 * i), rect(0, 0, .060, .020), "neon_y", .0008)
    for x in (-1, 1):
        for y in (-1, 1):
            p.lathe([(.022, 0), (.022, .012)], 5, (x * .27, y * .24, 0), "ink")
    return p


def nevera_puerta():
    """Glass door; the origin is on the hinge, at its lower left corner."""
    p = Part()
    w, h, t, b = W - .024, TOP - LOW, .034, .045
    for x in (b / 2, w - b / 2):
        p.box((b, t, h), (x, -t / 2, h / 2), "bus_grey")
    for z in (b / 2, h - b / 2):
        p.box((w - 2 * b, t, b), (w / 2, -t / 2, z), "bus_grey")
    glass = [(b, b), (w - b, b), (w - b, h - b), (b, h - b)]
    p.face([V((x, -t / 2 - .002, z)) for x, z in glass], "glass_lt", GLASS)
    p.face([V((x, -t / 2 + .002, z)) for x, z in reversed(glass)], "glass_lt", GLASS)
    for z in (h * .42, h * .68):
        p.box((.022, .034, .022), (w - b / 2, -t - .016, z), "chrome_dk", 0)
    p.box((.026, .018, h * .34), (w - b / 2, -t - .040, h * .55), "ink", .005)
    m = front(-t / 2 - .003, h * .20, w / 2)
    flat(p, m, rect(0, 0, .31, .080), "neon_o", .001)
    scrawl(p, "CIERRE BIEN", .27, .055, m @ Matrix.Translation((0, 0, .0015)), "ink", 4, 1.7, 1.3)
    return p


def nevera_surtido():
    """What is for sale in the cooler. Hide it when the shop has been emptied."""
    p = Part()
    xs = lambda n, wide=.50: [-wide / 2 + wide * (i + .5) / n for i in range(n)]
    f, b = -.165, .035
    for i, x in enumerate(xs(5)):
        c, l = (("canvas_red", "paint"), ("neon_o", "neon_y"), ("green_wood_lt", "neon_y"), ("canvas_red", "paint"), ("wood_dk", "canvas_red"))[i]
        bottle(p, (x, f, SHELVES[0]), .043, .285, c, "bus_blue" if c != "neon_o" else "paint", l)
        if c == "canvas_red":
            label(p, (x, f, SHELVES[0]), .043, .285 * .64 * .58, (("BOGOTANA", .0102, 0),), "bus_red")
    for i, x in enumerate(xs(6)):
        c, k = (("wood_dk", "chrome"), ("wood_dk", "chrome"), ("neon_y", "bus_red"), ("neon_o", "bus_red"), ("flower_pink", "bus_red"), ("flower_pink", "bus_red"))[i]
        bottle(p, (x, f, SHELVES[1]), .034, .225, c, k, "paint" if c != "wood_dk" else "neon_y", neck=.46)
        if c == "wood_dk":
            label(p, (x, f, SHELVES[1]), .034, .225 * .54 * .58, (("BURRITO", .0092, .0080), ("MALTA", .0112, -.0070)), "wood_dk")
        if i in (0, 2, 3):
            bottle(p, (x, b, SHELVES[1]), .034, .225, c, k, None, neck=.46)
    for i, x in enumerate(xs(7)):
        c, l = (("bus_blue", "paint"), ("bus_blue", "paint"), ("canvas_red", "neon_y"), ("canvas_red", "neon_y"), ("neon_g", "violet_dk"), ("neon_g", "violet_dk"), ("yellow", "canvas_red"))[i]
        can(p, (x, f, SHELVES[2]), .032, .118, c, l)
        if i in (1, 2):
            can(p, (x, f, SHELVES[2] + .118), .032, .118, c, l)
    rng = random.Random(3)
    for i, x in enumerate(xs(5)):
        c, l = (("paint", "bus_blue"), ("paint", "bus_blue"), ("paint", "canvas_red"), ("flower_pink", "paint"), ("flower_pink", "paint"))[i]
        m = at(x, f + .01, SHELVES[3], rng.uniform(-8, 8), rng.uniform(-6, 2))
        bagged(p, m, .092, .060, .195, c, l)
        if l == "bus_blue":
            text(p, "EHCEL", .0150, m @ front(-.0290, .084), "paint", 1.8, 1.4, lift=.0012)
    return p


# -- crates -----------------------------------------------------------------------------------
CW, CD, CH = .52, .36, .27


def basket(p, color="cart_green", dark="cart_green_dk"):
    """Green plastic crate with real openings; they stack every .255 m."""
    w, d, h, t = CW, CD, CH, .014
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.prism([(0, 0), (.052, 0), (.052, t), (t, t), (t, .052), (0, .052)], h, Matrix.Translation((sx * w / 2, sy * d / 2, 0)) @ Matrix.Diagonal((-sx, -sy, 1, 1)), color)
    for z, tall, c in ((.030, .060, dark), (.128, .034, color), (h - .022, .044, color)):
        for s in (-1, 1):
            p.box((w - .10, t, tall), (0, s * (d - t) / 2, z), c, 0)
            p.box((t, d - .10, tall), (s * (w - t) / 2, 0, z), c, 0)
    for s in (-1, 1):
        for x in (-.09, .09):
            quad = [V((x + u, s * (d / 2 - t * .4), z)) for u, z in ((-.010, .06), (.010, .06), (.010, h - .04), (-.010, h - .04))]
            p.face(quad[::-s], dark)
            p.face([c - V((0, s * .008, 0)) for c in quad][::s], dark)
    p.box((w - .03, d - .03, .010), (0, 0, .010), dark, 0)


def heap(p, color):
    """What fills the crate below the pieces that are seen."""
    p.box((CW - .032, CD - .032, .212), (0, 0, .122), color, 0)


def tag(p, words, price, place, seed, color="neon_y", w=.20, h=.135):
    """Price on neon card, stuck in the goods on a stick."""
    q = Part()
    q.box((w, .004, h), (0, 0, h / 2 + .10), color, 0)
    m = front(-.0021, .10 + h / 2)
    scrawl(q, words, w * .84, h * .30, m @ Matrix.Translation((0, h * .25, .0008)), "ink", seed, 1.8, 1.3)
    scrawl(q, price, w * .86, h * .46, m @ Matrix.Translation((0, -h * .16, .0008)), "ink", seed + 3, 1.9, 1.3)
    rod(q, [(0, .005, -.06), (0, .005, .12)], .004, "plank_lt", 3)
    p.add(q, place)


def canasta_vacia():
    p = Part()
    basket(p)
    return p


def canasta_papa():
    """Potatoes, earth and all."""
    p = Part()
    basket(p)
    rng = random.Random(8)
    heap(p, "wood_dk")
    for i in range(15):
        if i in (6, 13):
            continue
        x, y = -.168 + .084 * (i % 5), -.092 + .092 * (i // 5)
        z = .218 + .045 * (1 - (x / .26) ** 2) * (1 - (y / .22) ** 2) + rng.uniform(-.006, .006)
        k = rng.uniform(.88, 1.10)
        tuber(p, at(x + rng.uniform(-.010, .010), y + rng.uniform(-.010, .010), z, rng.uniform(0, 180)), (.066 * k, .049 * k, .042 * k), ("cover", "cover_dk", "cover")[i % 3], i, 5)
    tag(p, "LA LIBRA", "$1.500", at(.10, .06, .28, -6, -8), 3)
    return p


def canasta_tomate():
    p = Part()
    basket(p)
    rng = random.Random(5)
    heap(p, "bus_red_dk")
    for i in range(15):
        x, y = -.184 + .092 * (i % 5) + (.006 if i // 5 == 1 else 0), -.102 + .102 * (i // 5)
        z = .225 + .045 * (1 - (x / .27) ** 2) * (1 - (y / .23) ** 2)
        r = rng.uniform(.046, .052)
        c = "neon_o" if i in (4, 11) else "canvas_red"
        m = at(x, y, z, rng.uniform(0, 360), rng.uniform(-28, 28), rng.uniform(-28, 28))
        q = Part()
        ball(q, (0, 0, 0), r, c, 6, .86)
        if i % 2 == 0:
            flat(q, Matrix.Translation((0, 0, r * .80)), [(r * k * math.cos(math.tau * j / 10), r * k * math.sin(math.tau * j / 10)) for j in range(10) for k in (.60 if j % 2 else .20,)], "green_wood_lt", 0)
        p.add(q, m)
    tag(p, "LA LIBRA", "$2.200", at(-.10, .06, .28, 6, -8), 11, "neon_g")
    return p


def canasta_verduras():
    """Cabbage, carrots, red onion and a sheaf of long onion with its roots."""
    p = Part()
    basket(p)
    rng = random.Random(12)
    heap(p, "green_wood_dk")
    # Cabbage: a ball wrapped in open leaves.
    for x, y, r, spin in ((-.165, .060, .092, 0), (-.150, -.095, .078, 40)):
        q = Part()
        ball(q, (0, 0, 0), r * .86, "hill_lime", 8, .92, bands=["leaf", "lime", "lime", "neon_g"])
        for i in range(5):
            a = turn(72 * i) @ turn(-62, "Y")
            q.loft([[a @ V((r * .80, y0 * r, z0 * r)) for y0, z0 in ((-.16, -.62), (.16, -.62))], [a @ V((r * 1.02, y0 * r, z0 * r)) for y0, z0 in ((-.62, .10), (.62, .10))], [a @ V((r * 1.12, y0 * r, z0 * r)) for y0, z0 in ((-.34, .72), (.34, .72))]], ("leaf", "lime")[i % 2], closed=False)
            q.loft([[a @ V((r * .79, y0 * r, z0 * r)) for y0, z0 in ((.16, -.62), (-.16, -.62))], [a @ V((r * 1.01, y0 * r, z0 * r)) for y0, z0 in ((.62, .10), (-.62, .10))], [a @ V((r * 1.11, y0 * r, z0 * r)) for y0, z0 in ((.34, .72), (-.34, .72))]], "leaf", closed=False)
        p.add(q, at(x, y, .245, spin, 14))
    # Carrots with a stub of green.
    for i in range(5):
        m = at(-.030 + .036 * (i % 3), -.045 + .012 * i, .238 + .030 * (i // 3), 82 + rng.uniform(-10, 10)) @ turn(90, "Y")
        q = Part()
        q.lathe([(.024, -.080), (.017, .035), (.004, .100)], 5, color="neon_o", colors=["neon_o", "orange"])
        q.loft([[(-.007, -.007, -.084), (.007, -.007, -.084), (0, .008, -.084)][::-1], [(-.013, -.004, -.118), (.013, -.006, -.122), (0, .012, -.114)][::-1]], "green_wood_lt")
        p.add(q, m)
    for x, y, r in ((.110, -.110, .040), (.190, -.105, .043), (.150, -.040, .041), (.215, -.030, .036)):
        q = Part()
        q.lathe([(0, -r * .85), (r * .92, -r * .30), (r * .86, r * .40), (r * .16, r * .95), (r * .10, r * 1.30)], 6, color="knit", colors=["knit_dk", "knit", "knit_dk", "cover"], caps=(False, True))
        p.add(q, at(x, y, .230, rng.uniform(0, 360), rng.uniform(-30, 30)))
    # Long onion: white below, green above, tied and laid over the edge.
    for i in range(7):
        x, z = .060 + .027 * i, .238 + .022 * (i % 2)
        far = V((x + rng.uniform(-.02, .02) + .05, .335 + rng.uniform(-.04, .03), .355 + rng.uniform(-.03, .05)))
        path = [V((x, -.020, z)), V((x + .004, .060, z + .010)), V((x + .02, .180, z + .060)), far]
        rows = []
        for k, (c, r) in enumerate(zip(path, (.013, .012, .012, .003))):
            rows.append([c + V((r * math.cos(math.tau * j / 4 + .78), 0, r * math.sin(math.tau * j / 4 + .78))) for j in range(4)][::-1])
        p.loft(rows, "leaf", colors=lambda a, j, i=i: ("paint", "lime", ("green_wood_lt", "leaf")[i % 2])[a])
    p.box((.205, .014, .054), (.146, .062, .262), "plank_lt", .004, turn=turn(8, "X").to_3x3())
    return p


def canasta_volcada():
    """Kicked over in the rush; what was left has gone bad."""
    p = Part()
    rng = random.Random(21)
    q = Part()
    basket(q)
    p.add(q, at(0, .05, CD / 2, 18) @ turn(90, "X"))
    for i in range(8):
        a, d = rng.uniform(math.pi * 1.12, math.pi * 1.85), rng.uniform(.26, .56)
        x, y, r = d * 1.1 * math.cos(a), .02 + d * .85 * math.sin(a), rng.uniform(.038, .045)
        if i % 3 == 2:
            tuber(p, at(x, y, .034, rng.uniform(0, 180)), (.055, .040, .035), "cover_dk", i, 5)
            continue
        flat(p, at(x, y, 0, rng.uniform(0, 90)), blob(rng, r * 1.55, 8, .25), "flesh_dk", .003)
        q = Part()
        ball(q, (0, 0, 0), r, ("bus_red_dk", "flesh", "zocalo_red")[i % 3], 6, .62)
        if i % 2:
            shape(q, Matrix.Translation((0, 0, r * .57)), blob(rng, r * .42, 5), "green_wood_dk", .001)
        p.add(q, at(x, y, r * .55, rng.uniform(0, 360)))
    return p


# -- goods ---------------------------------------------------------------------------------------
SNACKS = (("neon_y", ("PAPAS",), "chip"), ("bus_blue", ("DENADITA",), "mix"), ("neon_g", ("PLÁTANO",), "slice"), ("neon_o", ("CHOCO", "TRAMO"), "cake"), ("violet", ("YUCA",), "stick"), ("canvas_red", ("PIN PON", "PUM"), "lolly"))


def packet(p, m, kind, lettered=True):
    """Bag of snacks with a crimped edge above and below; its picture says what it is."""
    color, words, motif = kind
    w, h = .135, .185
    q = Part()
    ring = lambda z, kx, y: [V((-w / 2 * kx, 0, z)), V((-w * .28, -y, z)), V((w * .28, -y, z)), V((w / 2 * kx, 0, z)), V((w * .28, y, z)), V((-w * .28, y, z))]
    if not lettered:
        q.loft([ring(0, 1, .003), ring(h * .45, .92, .024), ring(h, 1, .003)], color, caps=(False, False))
        p.add(q, m)
        return
    q.loft([ring(0, 1, .003), ring(h * .45, .92, .026), ring(h - .020, .98, .006), ring(h, 1, .003)], color, caps=(False, False), colors=lambda i, j: "paint" if i == 2 else None)
    # The bag is fattest at the crease: letters lie on the half above it, the picture below.
    f = frame((0, -.0262, h * .45), (1, 0, 0), V((0, .020, h * .55 - .020)).normalized())
    c = frame((0, -.0262, h * .45), (1, 0, 0), V((0, -.023, h * .45)).normalized()) @ Matrix.Translation((0, -.022, 0))
    if motif == "chip":
        for u, v in ((-.018, -.004), (.018, .006)):
            shape(q, c, disc(u, v, .020, 8), "arepa", .0010 + (.0010 if u > 0 else 0))
    elif motif == "corn":
        shape(q, c, [(-.012, -.026), (.012, -.026), (.017, .006), (0, .028), (-.017, .006)], "yellow", .0010)
        shape(q, c, [(-.018, -.028), (0, -.030), (-.008, .004), (-.024, .010)], "green_wood_lt", .0020)
    elif motif == "slice":
        for u in (-.026, 0, .026):
            shape(q, c, disc(u, .004 if u else -.008, .014, 7), "yellow_lt", .0010)
    elif motif == "stick":
        for u in (-.020, -.004, .012, .026):
            shape(q, c, rect(u, 0, .010, .044 - abs(u) * .5), "arepa", .0010)
    elif motif == "mix":
        # A little of nothing: one chip, one stick, one ring and one kernel.
        shape(q, c, disc(-.024, .006, .015, 8), "arepa", .0010)
        shape(q, c, rect(-.002, .000, .009, .040), "neon_o", .0010)
        shape(q, c, disc(.021, .008, .014, 8), "arepa_dk", .0010)
        shape(q, c, disc(.021, .008, .006, 6), color, .0020)
        shape(q, c, [(.010, -.020), (.022, -.020), (.016, -.009)], "neon_y", .0010)
    elif motif == "cake":
        c = c @ Matrix.Translation((0, -.010, 0))
        shape(q, c, [(-.030, -.016), (.022, -.016), (.030, -.008), (.030, .014), (-.022, .014), (-.030, .008)], "wood_dk", .0010)
        shape(q, c, rect(-.004, -.003, .040, .018), "yellow_lt", .0020)
    else:
        c = c @ Matrix.Translation((0, -.008, 0))
        shape(q, c, rect(0, -.018, .0045, .030), "paint", .0010)
        shape(q, c, disc(0, .006, .017, 10), "neon_p", .0018)
        shape(q, c, [(-.010, .008), (-.004, .015), (-.001, .013), (-.007, .006)], "paint", .0026)
    ink = "ink" if color.startswith("neon") else "paint"
    if len(words) == 1:
        text(q, words[0], .022 if len(words[0]) < 6 else .0145 if len(words[0]) < 8 else .0128, f @ Matrix.Translation((0, .032, 0)), ink, 1.8, 1.4, lift=.0012)
    else:
        for line_, v in zip(words, (.042, .018)):
            text(q, line_, .0140 if len(line_) > 5 else .0180, f @ Matrix.Translation((0, v, 0)), ink, 1.9, 1.4, lift=.0012)
    p.add(q, m)


def exhibidor_mecato():
    """Wire stand with packets of snacks clipped to it."""
    p = Part()
    w, d, h = .50, .38, 1.36
    for s in (-1, 1):
        rod(p, [(s * w / 2, -d / 2, .012), (s * w / 2, d / 2, .012)], .010, "ink", 4)
        rod(p, [(s * w / 2, .10, .012), (s * w / 2, .10, h)], .009, "ink", 4)
        rod(p, [(s * w / 2, -d / 2 + .02, .012), (s * w / 2, .10, .42)], .007, "ink", 4)
    for y in (-d / 2 + .02, d / 2 - .02):
        rod(p, [(-w / 2, y, .012), (w / 2, y, .012)], .008, "ink", 4)
    rng = random.Random(4)
    for row in range(4):
        z = .400 + .290 * row
        rod(p, [(-w / 2, .10, z), (w / 2, .10, z)], .006, "ink", 4)
        lean = .10 - .034 * (3 - row)
        for i in range(3):
            x = -.165 + .165 * i
            rod(p, [(x, .10, z), (x, lean - .125, z + .010)], .0035, "steel_dk", 3)
            if (row, i) in ((1, 2), (3, 0)):
                continue
            kind = SNACKS[(row * 2 + i * 3 + (i == 2)) % 6]
            for k in range(2 if i == 0 else 1):
                if k and row % 2:
                    continue
                packet(p, at(x + rng.uniform(-.006, .006), lean - .085 + .060 * k, z - .192, rng.uniform(-5, 5), rng.uniform(-5, 0)), kind, k == 0)
    p.box((w + .02, .012, .19), (0, .10, h + .075), "neon_o", 0)
    scrawl(p, "MECATO", .44, .120, front(.094, h + .075) @ Matrix.Translation((0, 0, .001)), "ink", 2, 2.0, 1.3)
    return p


def panal_huevos():
    """Trays of thirty eggs, one on top of the other, the top one begun."""
    p = Part()
    rng = random.Random(6)
    w, d, step = .270, .300, .050
    p.box((w - .034, d - .034, 2 * step), (0, 0, step), "felt", 0)
    for k in range(3):
        z = step * k
        p.loft([[V((x * (w / 2 - q), y * (d / 2 - q), z + h)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for h, q in ((0, .010), (.018, 0), (.022, 0), (.022, .006), (.012, .010))], ("stone_lt", "stone", "stone_lt")[k], caps=(True, True))
        if k < 2:
            for m, long, n in ((frame((0, -d / 2 + .012, z), (1, 0, 0), UP), w, 5), (frame((w / 2 - .012, 0, z), (0, 1, 0), UP), d, 6), (frame((-w / 2 + .012, 0, z), (0, -1, 0), UP), d, 6)):
                for i in range(n):
                    u = -long / 2 + .012 + (long - .024) * (i + .5) / n
                    shape(p, m, [(u + a, .020 + b) for a, b in ((-.020, 0), (.020, 0), (.018, .016), (.008, .029), (-.008, .029), (-.018, .016))], ("nut_lt", "nut", "arepa")[(i + k * 2) % 3], 0)
    for i in range(5):
        for j in range(6):
            x, y, z = (i - 2) * .0505, (j - 2.5) * .0475, 2 * step + .012
            if (i, j) in ((4, 0), (3, 0), (4, 1)):
                flat(p, Matrix.Translation((x, y, z + .0008)), disc(0, 0, .017, 6), "stone_dk", 0)
                continue
            p.lathe([(.0205, .004), (.0205, .017), (.0135, .032), (0, .039)], 5, (x, y, z), ("nut_lt", "nut", "nut_lt", "arepa")[rng.randrange(4)], phase=rng.random(), caps=(False, False))
    return p


def colgante_salchichon():
    """Rail with cured sausage, a string of chorizos and two pear-shaped cheeses."""
    p = Part()
    rod(p, [(-.46, 0, 0), (.46, 0, 0)], .010, "steel_dk", 6)
    for s in (-1, 1):
        rod(p, [(s * .40, 0, 0), (s * .40, 0, .16)], .006, "iron", 4)
    hook = lambda x, long: rod(p, [(x, -.012, .008), (x, .012, .010), (x, .004, -.030), (x, 0, -long)], .0035, "chrome_dk", 3)
    for x, long, c, dark in ((-.30, .40, "flesh", "zocalo_red"), (-.13, .46, "zocalo_red", "flesh")):
        hook(x, .055)
        top = -.055
        rows = [(.006, top), (.033, top - .035), (.036, top - long * .5), (.032, top - long + .035), (.006, top - long)]
        p.lathe([(r, z) for r, z in rows][::-1], 7, (x, 0, 0), c, colors=[dark, c, c, dark])
        for k in range(2):
            z = top - .12 - (long - .24) * k
            p.lathe([(.0385, z - .005), (.0385, z + .005)], 7, (x, 0, 0), "paint", caps=(False, False))
    # Chorizos, tied one after the other and hung by the middle.
    hook(.10, .040)
    n = 7
    path = [V((.10 + (-.052 if i <= n // 2 else .052) * min(1, abs(i - n / 2) / 1.6), 0, -.045 - .40 * abs(i - n / 2) / (n / 2))) for i in range(n + 1)]
    for a, b in zip(path, path[1:]):
        way = b - a
        q = Part()
        long = way.length
        q.lathe([(.004, 0), (.024, long * .25), (.024, long * .75), (.004, long)], 6, color="tile_b", colors=["tile_d", "tile_a", "tile_d"])
        p.add(q, Matrix.Translation(a) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4())
    for x, long in ((.26, .070), (.37, .110)):
        hook(x, long)
        p.lathe([(0, -long - .175), (.045, -long - .165), (.062, -long - .120), (.052, -long - .070), (.020, -long - .035), (.026, -long - .012), (.010, -long)], 7, (x, 0, 0), "arepa", colors=["arepa_dk", "arepa", "canvas", "arepa", "arepa", "arepa_dk"], caps=(False, True))
        p.lathe([(.024, -long - .040), (.024, -long - .028)], 6, (x, 0, 0), "plank_dk", caps=(False, False))
    return p


def ristra_ajo():
    """Plait of garlic heads with a red ribbon, for the pot and for the evil eye."""
    p = Part()
    rng = random.Random(2)
    rod(p, [(0, 0, 0), (0, 0, -.07)], .005, "plank_lt", 3)
    p.sweep([(-.016, -.010), (.016, -.010), (.016, .010), (-.016, .010)], [(0, 0, -.06), (.006, 0, -.20), (-.006, 0, -.36), (0, 0, -.52)], "cover", up=(0, 1, 0))
    for k in range(5):
        for s in (-1, 1, 0):
            r = rng.uniform(.031, .036)
            z = -.120 - .086 * k - (.043 if s == 0 else 0)
            m = at(s * .034, -.024 if s == 0 else .004, z, 0, 28 if s == 0 else 8, s * 38)
            q = Part()
            q.lathe([(0, -r * .80), (r * .95, -r * .35), (r * .80, r * .35), (r * .16, r * 1.0), (r * .12, r * 1.55)], 6, color="canvas", colors=["cover", "paint", "canvas", "cover"], caps=(False, True))
            p.add(q, m)
    for s in (-1, 1):
        p.loft([[(0, -.020, -.066), (0, -.012, -.066), (0, -.016, -.080)], [(s * .055, -.026, -.050), (s * .055, -.018, -.050), (s * .050, -.022, -.090)]][::s], "bus_red")
    return p


def balde_escobas():
    """Brooms, a mop and a dustpan for sale, standing in an oil tin."""
    p = Part()
    p.lathe([(.150, 0), (.155, .015), (.155, .125), (.155, .245), (.155, .355), (.150, .370), (.140, .370), (.136, .120)], 8, color="yellow", colors=["yellow_dk", "yellow", "canvas_red", "yellow", "yellow_dk", "steel", "steel_dk"], caps=(True, True))
    shape(p, front(-.1434, .185), disc(0, 0, .050, 8), "paint", .0015)
    shape(p, front(-.1434, .185), [(0, .030), (.021, -.006), (.013, -.028), (-.013, -.028), (-.021, -.006)], "yellow", .0030)
    # Two brooms, head up.
    for x, y, lean, tilt, c, spin in ((-.070, .02, -6, -3, "neon_g", 12), (.075, .045, 6, -5, "bus_blue", -20)):
        q = Part()
        rod(q, [(0, 0, -.02), (0, 0, 1.12)], .0125, "plank_lt", 6)
        q.box((.265, .050, .045), (0, 0, 1.140), c, .010)
        q.loft([[V((x0, y0, 1.160)) for x0, y0 in ((-.120, -.020), (.120, -.020), (.120, .020), (-.120, .020))], [V((x0, y0, 1.265)) for x0, y0 in ((-.150, -.034), (.150, -.034), (.150, .034), (-.150, .034))]], ("bus_red", "neon_y")[c == "bus_blue"], colors=lambda i, j: None)
        for k in range(3):
            for s in (-1, 1):
                a, b = -.050 + .050 * k, -.0625 + .0625 * k
                q.face([V((u, s * v, z)) for u, v, z in ((a - .004, .0215, 1.165), (a + .004, .0215, 1.165), (b + .005, .0350, 1.262), (b - .005, .0350, 1.262))][::-s], ("bus_red_dk", "yellow_dk")[c == "bus_blue"])
        p.add(q, at(x, y, .13, spin, tilt, lean))
    # Mop: a head of cotton strands.
    q = Part()
    rod(q, [(0, 0, -.02), (0, 0, .98)], .0125, "canvas_red", 6)
    q.lathe([(.020, .97), (.032, .985), (.032, 1.03), (.014, 1.05)], 7, color="steel")
    for i in range(12):
        a = math.tau * i / 12
        way, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)) * .013
        k = .072 + .014 * (i % 2)
        rows = [[c - side, c + side, c - way * .012] for c in (V((0, 0, 1.055)) + way * .020, V((0, 0, 1.075)) + way * k * .8, V((0, 0, .98)) + way * k * 1.05, V((0, 0, .80 - .03 * (i % 3))) + way * k)]
        q.loft(rows, ("canvas", "paint", "wall_white_dk")[i % 3])
    p.add(q, at(.005, -.055, .13, 0, 8, 1))
    # Dustpan hooked on the rim.
    q = Part()
    q.loft([[V((x * k, y, z)) for x, y in ((-.10, 0), (.10, 0), (.10, .012), (-.10, .012))] for z, k in ((0, .90), (.19, 1.08))], "neon_p")
    for s in (-1, 1):
        q.box((.012, .050, .17), (s * .100, -.022, .095), "neon_p", 0)
    q.box((.20, .050, .012), (0, -.022, .008), "neon_p", 0)
    q.box((.030, .016, .15), (0, .004, -.070), "neon_p", .004)
    p.add(q, at(.165, -.090, .26, 58, 6) @ turn(180, "Y") @ Matrix.Translation((0, 0, -.13)))
    return p


def rolls(p, m, band):
    """Four rolls of toilet paper wrapped together."""
    q = Part()
    r, h = .052, .098
    for i in range(2):
        for k in range(2):
            c = V(((i - .5) * 2 * r, 0, r + k * 2 * r))
            q.lathe([(r, -h), (r, h)], 8, c, "paint", axis="Y", caps=(True, True))
            for s in (-1, 1):
                shape(q, frame(c + V((0, s * h, 0)), (-s, 0, 0), UP), disc(0, 0, r * .36, 6), "wood_dk", .0010)
    out = 2 * r + .001
    q.loft([[V((x, y, z)) for x, z in ((-out + .012, -.0005), (out - .012, -.0005), (out, .012), (out, 2 * out - .012), (out - .012, 2 * out), (-out + .012, 2 * out), (-out, 2 * out - .012), (-out, .012))] for y in (-h * .52, h * .52)], band, caps=(False, False), colors=lambda i, j: ("paint" if j in (3, 7) else None))
    p.add(q, m)


def papel_higienico():
    p = Part()
    rolls(p, Matrix(), "flower_pink")
    return p


def caja_veladoras():
    """Tray of candles in coloured glasses."""
    p = Part()
    w, d, h, t = .30, .205, .050, .006
    p.box((w, d, t), (0, 0, t / 2), "card_dk", 0)
    for s in (-1, 1):
        p.box((w, t, h), (0, s * (d - t) / 2, h / 2), "card", 0)
        p.box((t, d - 2 * t, h), (s * (w - t) / 2, 0, h / 2), "card", 0)
    text(p, "VELADORAS", .024, front(-d / 2, h / 2), "bus_red", 1.7, 1.6, lift=.0010)
    colors = ("canvas_red", "bus_blue", "canvas_red", "neon_y", "violet", "canvas_red", "green_wood_lt", "canvas_red")
    for i, c in enumerate(colors):
        if i == 6:
            continue
        x, y = -.105 + .070 * (i % 4), -.046 + .092 * (i // 4)
        p.lathe([(.025, t), (.030, .112), (.026, .112), (.025, .092)], 7, (x, y, 0), c, caps=(False, False))
        flat(p, Matrix.Translation((x, y, .094)), disc(0, 0, .026, 7), "canvas", 0)
        rod(p, [(x, y, .090), (x + .002, y, .108)], .002, "ink", 3)
    return p


def caja_panela():
    """Wooden box of panela, round and square, straight from the mill."""
    p = Part()
    w, d, h, t = .44, .30, .20, .012
    for s in (-1, 1):
        for z, tall in ((.035, .062), (.105, .056), (.172, .056)):
            p.box((w, t, tall), (0, s * (d - t) / 2, z), "plank_lt" if z > .1 else "plank", 0)
            p.box((t, d - 2 * t, tall), (s * (w - t) / 2, 0, z), "plank", 0)
        for y in (-1, 1):
            p.box((.022, .022, h + .010), (s * (w / 2 - t - .011), y * (d / 2 - t - .011), h / 2), "plank_dk", 0)
    p.box((w - .02, d - .02, .010), (0, 0, .010), "plank_dk", 0)
    scrawl(p, "PANELA", .34, .052, front(-d / 2, .172) @ Matrix.Translation((0, 0, .0010)), "bus_red", 5, 1.7, 1.4)
    rng = random.Random(9)
    for k, z in enumerate((.150, .196)):
        for i in range(3 - k):
            for j in range(2):
                x, y = (-.130 + .130 * i) + .065 * k, -.065 + .130 * j
                c = ("arepa_dk", "adobe_dk", "adobe")[(i + j + k) % 3]
                if (i + j) % 2:
                    p.lathe([(.060, 0), (.058, .039), (.047, .046)], 8, (x, y, z), c, phase=rng.random(), caps=(False, True))
                else:
                    p.box((.112, .112, .044), (x, y, z + .022), c, 0, turn=turn(rng.uniform(-6, 6)).to_3x3(), taper=(.86, .86))
    return p


def bulto_papa():
    """Fifty-kilo sack from the high plateau, tied with fique."""
    p = Part()
    rng = random.Random(14)
    rows, n = [], 10
    for z, r, k in ((0, .195, .74), (.05, .240, .80), (.20, .262, .82), (.38, .252, .82), (.56, .235, .80), (.70, .180, .82), (.765, .062, 1), (.80, .052, 1), (.86, .105, .9), (.875, .080, .9)):
        rough = lambda j: rng.uniform(.95, 1.05) if j < n // 2 else 1        # smooth in front, for the print
        rows.append([V((r * rough(j) * math.cos(math.tau * (j + .5) / n), r * k * rough(j) * math.sin(math.tau * (j + .5) / n), z + (rng.uniform(-.012, .012) if .04 < z and (j < n // 2 or z > .85) else 0))) for j in range(n)])
    p.loft(rows, "cover", colors=lambda i, j: "cover_dk" if i in (0, 6) else "green_wood_lt" if i in (4,) else "plank_lt" if i == 7 else None)
    p.lathe([(.064, .772), (.068, .784), (.064, .796)], 8, color="wood_dk", caps=(False, False))
    p.bm.normal_update()
    skin = BVHTree.FromBMesh(p.bm)
    for words, high, z, c in (("PAPA", .096, .442, "green_wood_dk"), ("PASTUSA", .066, .315, "green_wood_dk"), ("50 KILOS", .040, .245, "bus_red_dk")):
        q = Part()
        text(q, words, high, Matrix.Translation((0, z, 0)), c, 1.7, 1.4, lift=0)
        for at_, across in ((V(), V((1, 0, 0))), (V((-.151, 0, 0)), V((1, 0, 0))), (V((.151, 0, 0)), V((1, 0, 0))), (V((0, .38, 0)), V((0, 1, 0)))):
            kit.bmesh.ops.bisect_plane(q.bm, geom=q.bm.verts[:] + q.bm.edges[:] + q.bm.faces[:], plane_co=at_, plane_no=across)
        for v in q.bm.verts:
            v.co = skin.ray_cast(V((v.co.x, -1, v.co.y)), V((0, 1, 0)))[0] - V((0, .0045, 0))
        p.add(q)
    return p


def botellon_agua():
    """Twenty litres of drinking water."""
    p = Part()
    p.lathe([(.118, 0), (.134, .014), (.134, .090), (.127, .105), (.134, .120), (.134, .325), (.100, .385), (.034, .420), (.030, .455)], 12, color="wall_blue",
            colors=["blue_wood_lt", "wall_blue", "blue_wood_lt", "blue_wood_lt", "wall_blue", "glass_lt", "glass_lt", "wall_blue"])
    p.lathe([(.036, .448), (.038, .454), (.038, .482), (.030, .490)], 9, color="paint")
    wrap(p, .134 * math.cos(math.pi / 12), .240, .320, -2, 3, 12, "paint", .0015)
    round_text(p, "AGUA", .046, .1345, .280, "bus_blue", 1.8, 1.5, .0030)
    return p


# -- paper ------------------------------------------------------------------------------------------
def aviso_huevos():
    p = notice(.62, .48, "neon_o", 41, [("HAY", -.13, .375, .30, .115, 2.0), ("HUEVOS", 0, .220, .54, .140, 2.0), ("$500 C.U.", 0, .070, .42, .070, 1.7)])
    for u, v, c in ((.145, .372, "paint"), (.215, .385, "arepa")):
        shape(p, WALL, [(u + .034 * math.cos(a) * (1 - .16 * math.sin(a)), v + .043 * math.sin(a)) for a in (math.tau * i / 10 for i in range(10))], c, .0092 + (.0012 if u > .2 else 0))
    return p


def aviso_recargas():
    p = notice(.78, .36, "neon_g", 47, [("RECARGAS", 0, .245, .70, .150, 1.6), ("Y PAGO DE RECIBOS", 0, .090, .66, .070, 1.6)])
    return p


def aviso_no_hay():
    """The first sign that something was wrong."""
    p = notice(.58, .60, "neon_y", 53, [("NO HAY LECHE", 0, .500, .50, .080, 1.8), ("NO HAY PAN", 0, .385, .44, .080, 1.8), ("NO HAY AGUA", 0, .270, .48, .080, 1.8), ("NO INSISTA", 0, .105, .50, .120, 2.0)])
    line(p, WALL, [(-.24, .190), (.24, .182)], .012, "bus_red", .0092)
    line(p, WALL, [(-.23, .030), (.23, .036)], .012, "bus_red", .0092)
    return p


def aviso_cerrado():
    return notice(.72, .46, "neon_p", 59, [("CERRADO", 0, .315, .64, .165, 2.1), ("HASTA NUEVO", 0, .165, .52, .072, 1.7), ("AVISO", 0, .070, .26, .072, 1.7)], tear="br", bitten=.55)


def burst(color, words, price, seed, r=.150):
    """Star of neon card with a price."""
    p = Part()
    star = [(r * k * math.cos(math.tau * i / 24), r + r * k * math.sin(math.tau * i / 24)) for i in range(24) for k in (1 if i % 2 == 0 else .80,)]
    p.loft([[WALL @ V((u, v, n)) for u, v in star] for n in (.001, .005)], color)
    m = WALL @ Matrix.Translation((0, r, .0055))
    scrawl(p, words, r * 1.25, r * .34, m @ Matrix.Translation((0, r * .36, 0)), "ink", seed, 1.8, 1.3)
    scrawl(p, price, r * 1.42, r * .56, m @ Matrix.Translation((0, -r * .16, 0)), "ink", seed + 1, 2.0, 1.3)
    return p


def precio_libra():
    return burst("neon_y", "LIBRA", "$1.800", 61)


def pizarra_precios():
    """Blackboard with the prices of the day."""
    p = Part()
    w, h, t = .56, .70, .030
    p.box((w - .02, .012, h - .02), (0, -.008, h / 2), "slate", 0)
    for s in (-1, 1):
        p.box((t, .024, h), (s * (w - t) / 2, -.012, h / 2), "plank", 0)
        p.box((w - 2 * t, .024, t), (0, -.012, h / 2 + s * (h - t) / 2), "plank_lt", 0)
    p.box((.30, .040, .012), (0, -.030, .018), "plank_dk", 0)
    p.box((.050, .012, .010), (.07, -.036, .029), "paint", 0)
    m = lambda u, v: WALL @ Matrix.Translation((u, v, .0146))
    scrawl(p, "HOY", .22, .095, m(-.10, h - .110), "neon_y", 3, 1.5, 1.4)
    line(p, WALL, [(-.235, h - .185), (.235, h - .178)], .006, "neon_p", .0152)
    for i, (name, cost) in enumerate((("PAPA", "1.500"), ("ARROZ", "2.800"), ("PANELA", "4.000"), ("HUEVO", "500"))):
        v = h - .250 - .092 * i
        wide = .042 * len(name)
        scrawl(p, name, wide, .046, m(-.232 + wide / 2, v), "paint", 10 + i, 1.3, 1.5)
        wide = .036 * len(cost)
        scrawl(p, cost, wide, .044, m(.232 - wide / 2, v), "neon_y", 20 + i, 1.3, 1.5)
    line(p, WALL, [(.045, h - .105), (.105, h - .145), (.200, h - .055)], .008, "neon_g", .0152)
    return p


def nota_rosa():
    """The note doña Rosa left. The writing is only strokes: the game says what it reads."""
    p = Part()
    rng = random.Random(77)
    w, h = .165, .225
    low, high = [(-w / 2, .004), (w / 2, 0), (w / 2, h), (-w / 2 + .003, h - .002)], .0025
    p.loft([[WALL @ V((u, v, n)) for u, v in low] for n in (.0008, high)], "paper")
    for i in range(9):
        shape(p, WALL, rect(0, .026 + .020 * i, w - .012, .0010), "glass_lt", high + .0004)
    shape(p, WALL, rect(-w / 2 + .024, h / 2, .0012, h - .012), "flower_pink", high + .0008)
    for i in range(7):
        v = h - .034 - .020 * i
        u, end = -w / 2 + .030, w / 2 - (.012 if i not in (0, 6) else .070)
        while u < end - .012:
            wide = min(rng.uniform(.012, .030), end - u)
            steps = max(2, round(wide / .0062))
            line(p, WALL, [(u + wide * k / steps, v + (.0042 if k % 2 else -.0016) * rng.uniform(.5, 1.2)) for k in range(steps + 1)], .0016, "bus_blue_dk", high + .0012)
            u += wide + .006
    scrawl(p, "ROSA", .056, .022, WALL @ Matrix.Translation((.035, .034, high + .0014)), "bus_blue_dk", 5, 1.2, 1.5)
    shape(p, WALL, [(-.030, h - .012), (.026, h - .016), (.028, h + .010), (-.028, h + .014)], "arepa", high + .0018)
    return p


# -- file ---------------------------------------------------------------------------------------------
ROWS = (
    (0, .45, ("nevera_tienda", "exhibidor_mecato", "balde_escobas", "bulto_papa", "botellon_agua", "canasta_vacia", "canasta_papa", "canasta_tomate", "canasta_verduras", "canasta_volcada")),
    (-1.5, .35, ("panal_huevos", "caja_panela", "caja_veladoras", "papel_higienico", "colgante_salchichon", "ristra_ajo")),
    (1.5, .35, ("aviso_huevos", "aviso_recargas", "aviso_no_hay", "aviso_cerrado", "precio_libra", "pizarra_precios", "nota_rosa")),
)
HUNG = ("colgante_salchichon", "ristra_ajo")
OWN = HUNG + tuple(ROWS[2][2]) + ("nevera_tienda", "botellon_agua", "bulto_papa", "panal_huevos")
MOVING = {"nevera_tienda": (("nevera_puerta", HINGE, {"open": -105.0}), ("nevera_surtido", V(), {}))}


def make(name):
    part = globals()[name]()
    if name not in OWN:
        settle(part)
    obj = part.finish(name)
    found = [obj]
    for child, spot, extras in MOVING.get(name, ()):
        sub = globals()[child]().finish(child, obj)
        sub.location = spot
        for key, value in extras.items():
            sub[key] = value
        found.append(sub)
    return found


def build():
    objects = []
    for depth, gap, names in ROWS:
        made = [make(n) for n in names]
        x = -(sum(m[0].dimensions.x for m in made) + gap * (len(made) - 1)) / 2
        for m in made:
            low = min(c[0] for c in m[0].bound_box)
            m[0].location = (x - low, depth, 1.2 if m[0].name in HUNG else 0)
            x += m[0].dimensions.x + gap
            objects += m
    return objects


def save(objects):
    kit.save_blend("tienda")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    path = os.path.join(kit.MODELS, "tienda.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_extras=True)
    print("EXPORT", path, os.path.getsize(path))


# -- pictures --------------------------------------------------------------------------------------------
def imported():
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, "tienda.glb"))
    bpy.context.view_layer.update()


def swing(o):
    for k in o.children:
        k.rotation_mode, k.rotation_euler = "XYZ", (0, 0, math.radians(k.get("open", 0)))


def look(folder, mode, wanted):
    imported()
    kit.stage(sun_turn=(52, 0, 34))
    bpy.data.objects["sun"].data.energy = 4.0
    items = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "stage_ground"]
    for name in wanted:
        o = bpy.data.objects[name]
        family = [o, *o.children]
        for other in items:
            other.hide_render = other not in family
        corners = [k.matrix_world @ V(c) for k in family for c in k.bound_box]
        low, high = V(map(min, zip(*corners))), V(map(max, zip(*corners)))
        size, middle = max(high - low), (low + high) / 2
        if mode == "open":
            swing(o)
        path = os.path.join(folder, f"{mode}_{name}.png")
        if mode == "icon":
            kit.shoot(path, middle + V((-.60, -1.25, .55)).normalized() * size * 2.1, middle, 50, (128, 128), 32)
        elif mode == "far":
            kit.shoot(path, (middle.x - .4, middle.y - 1.5, 1.65), middle, 28, (620, 520), 32)
        else:
            way = {"close": V((-.60, -1.25, .55)), "open": V((.35, -1.25, .30)), "front": V((0, -1, .12)), "side": V((1.2, -.45, .4)), "back": V((.6, 1.2, .5)), "top": V((-.2, -.75, 1.1))}[mode]
            kit.shoot(path, middle + way.normalized() * size * 1.75, middle, 45, (620, 520), 32)
        print("LOOK", path)


def preview():
    """A corner of a shop made only for the picture."""
    imported()
    kit.stage(sun_turn=(44, 0, 28), ground="CF8B5E")
    bpy.data.objects["sun"].data.energy = 3.6
    room = Part()
    room.box((12, .10, 1.10), (0, .05, .55), "green_wood_lt")
    room.box((12, .10, 3.40), (0, .05, 2.80), "wall_white")
    room.box((12, .13, .05), (0, .04, 1.11), "green_wood_dk")
    room.box((2.10, .50, .90), (.75, -.30, .45), "green_wood")
    room.box((2.20, .56, .04), (.75, -.30, .92), "plank_lt")
    room.finish("stage_room")
    here = {
        "nevera_tienda": (-2.95, -.36, 0, 0), "exhibidor_mecato": (-1.95, -.50, 0, 8), "bulto_papa": (-1.18, -.42, 0, -8), "balde_escobas": (2.38, -.48, 0, -10), "botellon_agua": (2.90, -.36, 0, 0),
        "canasta_vacia": (-.72, -1.45, 0, 4), "canasta_papa": (-.05, -1.30, 0, 0), "canasta_tomate": (.68, -1.30, 0, -2), "canasta_verduras": (1.42, -1.30, 0, 3), "canasta_volcada": (2.55, -1.55, 0, -8),
        "panal_huevos": (0, -.30, .94, 6), "caja_panela": (.48, -.32, .94, -4), "caja_veladoras": (1.00, -.34, .94, 3), "papel_higienico": (1.50, -.32, .94, -12),
        "colgante_salchichon": (.62, -.30, 2.34, 0), "ristra_ajo": (1.52, -.10, 2.30, 0),
        "aviso_huevos": (-1.95, 0, 2.02, 0), "aviso_recargas": (-1.02, 0, 1.52, 0), "aviso_no_hay": (2.02, 0, 1.55, 0), "aviso_cerrado": (-1.04, 0, 2.12, 0), "precio_libra": (.62, 0, 1.28, 0),
        "pizarra_precios": (2.88, 0, 1.46, 0), "nota_rosa": (.20, 0, 1.38, 0),
    }
    for name, (x, y, z, spin) in here.items():
        o = bpy.data.objects[name]
        o.location, o.rotation_mode, o.rotation_euler = (x, y, z), "XYZ", (0, 0, math.radians(spin))
    door = bpy.data.objects["nevera_puerta"]
    door.rotation_mode, door.rotation_euler = "XYZ", (0, 0, math.radians(-78))
    kit.shoot(os.path.join(kit.PREVIEWS, "tienda.png"), (-.20, -7.7, 2.05), (-.05, 0, 1.30), 34, (1920, 1080), 192)


if __name__ == "__main__":
    kit.reset()
    lucia.mix({**TONES, "slate": "2B3A36", "nut": "C98F5A", "nut_lt": "DDAE7C", "hill_lime": "9CC24A"})
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2], wanted[3:])
    elif wanted[:1] == ["preview"]:
        lucia.colours()
        preview()
    else:
        lucia.colours()
        objects = build()
        print("STATS tienda", kit.stats(objects))
        for obj in objects:
            tris, size, low = kit.stats([obj])
            print("STATS %-22s %5d  %s  %s %s" % (obj.name, tris, size, low, dict((k, obj[k]) for k in ("open",) if k in obj)))
        save(objects)
