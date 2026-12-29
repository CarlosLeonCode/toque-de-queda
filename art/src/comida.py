"""Food from Bogotá: ajiaco, tamal, empanadas, sweetcorn arepa, and what they need.

Same rules as colombianos.py: one node per item, origin at the centre of its base,
real size with slightly thick shapes, front to -Y. The hen's head is a child of the
hen with its origin at the foot of the neck: turning it about Z or X moves the head.
Chocolate to go with the tamal is `chocolate_caliente` in colombianos.glb.

Run: Blender --background --factory-startup --python comida.py [-- look DIR MODE ITEM... | -- preview]
MODE is close, side, top, far (from 1.5 m) or icon (128 px); the pictures show the exported GLB.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector

import kit
import objetos
from colombianos import at, blob, put, ring, scrawl, sprig
from kit import Part, frame, text
from objetos import UP, disc, flat, front, rect, rod, settle, turn, wrap

V = Vector
kit.GLYPHS["Í"] = (0, [[(0, 0), (0, 5.2)], [(-.2, 6.6), (1.0, 7.8)]])
kit.GLYPHS["K"] = (4, [[(0, 0), (0, 6)], [(4, 6), (0, 2.6)], [(1.5, 3.9), (4, 0)]])


# -- helpers ------------------------------------------------------------------
def marks(p, faces, rng, each, size, color, stretch=1.0, lift=.0007, points=6):
    """Flat blotches lying on faces: toasted corn, potato eyes, earth."""
    p.bm.normal_update()
    for f in list(faces):
        corners = [v.co.copy() for v in f.verts]
        middle, normal, along = f.calc_center_median(), f.normal.copy(), (corners[1] - corners[0]).normalized()
        for _ in range(each):
            spot = middle.lerp(rng.choice(corners), rng.uniform(0, .30))
            q = frame(spot, along, normal.cross(along)) @ turn(rng.uniform(-25, 25))
            flat(p, q, [(x * stretch, y) for x, y in blob(rng, size * rng.uniform(.7, 1.15), points, .25)], color, lift)


def tuber(p, place, size, color, seed, sides=7, eyes=None, count=5):
    """Lumpy potato lying along X, centred on `place`."""
    rng = random.Random(seed)
    a, b, c = size
    rows = []
    for t, k in ((-1, .36), (-.74, .80), (-.10, 1.0), (.62, .88), (1, .38)):
        dy, dz = rng.uniform(-.08, .08) * b, rng.uniform(-.06, .06) * c
        rows.append([V((t * a, dy + b * k * rng.uniform(.93, 1.06) * math.cos(math.tau * (j + .5) / sides), dz + c * k * rng.uniform(.93, 1.06) * math.sin(math.tau * (j + .5) / sides))) for j in range(sides)])
    q = Part()
    faces = [f for f in q.loft(rows, color) if f.is_valid]
    if eyes:
        q.bm.normal_update()
        top = [f for f in faces if len(f.verts) == 4 and (place.to_3x3() @ f.normal).z > -.1]
        marks(q, rng.sample(top, min(count, len(top))), rng, 1, b * .13, eyes, 1.6, points=5)
    p.add(q, place)


def half_potato(p, place, r, skin, flesh, heart, sides=9):
    """Cut potato showing its flesh, seated on its round side."""
    q = Part()
    edge = [(x * 1.18, y) for x, y in blob(random.Random(4), r, sides, .05)]
    q.loft([ring(edge, -r * .80, .42), ring(edge, -r * .36, .90), ring(edge, 0)], skin)
    flat(q, Matrix(), [(x * .91, y * .91) for x, y in edge], flesh, .0006)
    flat(q, Matrix(), [(x * .72 + r * .04, y * .68) for x, y in edge], heart, .0012)
    p.add(q, place)


def cob_slice(p, r, thick, kernels):
    """Round of corn on the cob, cut face up, base on z = 0."""
    n = kernels * 2
    edge = [(r * (1 if i % 2 else .87) * math.cos(math.tau * i / n), r * (1 if i % 2 else .87) * math.sin(math.tau * i / n)) for i in range(n)]
    p.loft([ring(edge, 0, .94), ring(edge, thick * .5), ring(edge, thick, .92)], "yellow", colors=lambda i, j: ("yellow", "yellow_lt")[(j // 2 + i) % 2] if j % 2 else "yellow_dk")
    flat(p, Matrix.Translation((0, 0, thick)), disc(0, 0, r * .56, 10), "arepa_dk", .0005)
    flat(p, Matrix.Translation((0, 0, thick)), disc(0, 0, r * .47, 9), "canvas", .0010)
    flat(p, Matrix.Translation((0, 0, thick)), disc(0, 0, r * .20, 6), "arepa", .0015)


def shreds(p, place, long, seed):
    """Two strands of pulled chicken."""
    rng = random.Random(seed)
    for n in range(2):
        q = Part()
        w = rng.uniform(.0050, .0066)
        bend = rng.uniform(-.006, .006)
        rows = [[(x, y + dy, z + dz) for dy, dz in ((-k, 0), (0, -k * .7), (k, 0), (0, k * .8))] for x, y, z, k in ((-long / 2, 0, 0, w * .45), (0, bend, .003, w), (long / 2, 0, 0, w * .35))]
        q.loft([[V(c) for c in row] for row in rows], "canvas", colors=lambda i, j: "wall_white_dk" if j == (n + i) % 4 else None)
        p.add(q, place @ at((n - .5) * .010, (n - .5) * .009, n * .003, rng.uniform(-24, 24)))


def clay(p, r, h, n, level, fill):
    """Small black clay bowl from La Chamba, filled up to `level`."""
    p.lathe([(r * .52, 0), (r * .90, h * .48), (r, h), (r * .87, h), (r * .78, level), (0, level)], n, (0, 0, 0), "ink", colors=["ink", "iron", "iron_lt", "plastic", fill], caps=(True, False))


def avocado(p, place, long):
    """Half an avocado with its stone, cut face up."""
    q = Part()
    pear = [(x * long, y * long) for x, y in ((-.52, 0), (-.42, -.16), (-.14, -.23), (.14, -.31), (.38, -.25), (.48, 0), (.38, .25), (.14, .31), (-.14, .23), (-.42, .16))]
    q.loft([ring(pear, -long * .24, .45), ring(pear, 0)], "green_wood")
    flat(q, Matrix(), [(x * .95, y * .93) for x, y in pear], "leaf", .0006)
    flat(q, Matrix(), [(x * .84, y * .78) for x, y in pear], "yellow_lt", .0012)
    k = long * .165
    q.lathe([(k, 0), (k * .78, k * .52), (0, k * .72)], 7, (long * .13, 0, .001), "wood", colors=["wood", "wood_lt"], caps=(False, False))
    p.add(q, place)


def leaf_sheet(p, w, d, seed, columns=6, greens=("cart_green", "hill_a", "cart_green_dk")):
    """Cut piece of plantain leaf with its midrib along X, resting on z = 0."""
    rng = random.Random(seed)
    xs = [-w / 2 + w * i / columns for i in range(columns + 1)]
    rows = []
    for i, x in enumerate(xs):
        pull = .82 if i in (0, columns) else 1
        out = [d / 2 * pull * rng.uniform(.93, 1.04) for _ in range(2)]
        lift = [rng.uniform(.0030, .0062) for _ in range(2)]
        rows.append([V((x, -out[0], lift[0])), V((x, 0, .0024)), V((x, out[1], lift[1])), V((x, out[1], lift[1] * .35)), V((x, 0, 0)), V((x, -out[0], lift[0] * .35))])
    p.loft(rows, "cart_green", colors=lambda i, j: greens[(i + (j == 1)) % 2] if j < 2 else greens[2])
    flat(p, Matrix.Translation((0, 0, .0024)), [(-w / 2, -.0022), (w / 2, -.0014), (w / 2, .0014), (-w / 2, .0022)], "hill_e", .0008)


# -- ajiaco -------------------------------------------------------------------
def ajiaco():
    """Three potatoes, chicken, corn and guascas; cream, capers and avocado on the side."""
    p = Part()
    rng = random.Random(12)
    r, h, z = .118, .080, .064
    pot = Part()
    mat = disc(0, 0, .108, 14)
    pot.loft([ring(mat, 0), ring(mat, .006, .98)], "wool_lt", colors=lambda i, j: "arepa_dk" if j % 2 else "cover")
    flat(pot, Matrix.Translation((0, 0, .006)), [(x * .90, y * .90) for x, y in mat], "arepa_dk", .0004)
    flat(pot, Matrix.Translation((0, 0, .006)), [(x * .82, y * .82) for x, y in mat], "cover", .0008)
    q = Part()
    q.lathe([(.070, 0), (.104, .026), (.110, .050), (r, .062), (r, h), (r * .90, h), (r * .87, z), (0, z)], 16, (0, 0, .0065), "ink",
            colors=["ink", "iron", "iron", "iron_lt", "iron_lt", "plastic", "arepa"], caps=(True, False))
    for a in (0, 180):
        m = turn(a) @ Matrix.Translation((r * .96, 0, h * .84))
        rod(q, [m @ V(c) for c in ((-.004, -.034, 0), (.021, -.022, .004), (.021, .022, .004), (-.004, .034, 0))], .0088, "iron", 5)
    pot.add(q)
    soup = z + .0065
    # Potatoes that have half melted into the broth, and little yellow ones still whole.
    for x, y, s, spin, c in ((-.066, .030, .030, 20, "yellow_lt"), (.052, .046, .032, -35, "canvas"), (.070, -.018, .030, 70, "yellow_lt"), (-.012, .074, .026, 10, "canvas"), (.018, -.076, .024, -10, "yellow_lt")):
        pot.box((s, s * .74, .018), (x, y, soup + .003), c, 0, turn=(turn(spin) @ turn(rng.uniform(-14, 14), "X")).to_3x3(), taper=(.70, .62))
    for x, y, s in ((-.080, -.016, .0165), (.046, -.052, .0185), (-.030, .044, .0150)):
        pot.lathe([(s, -.002), (s * .90, s * .52), (s * .42, s * .92)], 7, (x, y, soup), "yellow", colors=["yellow_dk", "yellow"], caps=(False, True), phase=rng.random())
    put(pot, cob_slice, at(-.036, -.052, soup - .004, -8, 30), .0330, .0230, 10)
    for x, y, spin, long, seed in ((.022, .062, 30, .046, 1), (.078, .018, -50, .044, 2), (-.052, .066, -20, .040, 3), (.010, -.050, 65, .036, 4), (-.086, .010, 70, .034, 5), (.074, -.046, 20, .034, 6)):
        shreds(pot, at(x, y, soup + .004, spin), long, seed)
    # Guascas heaped in the middle: narrow leaves, each folded along its rib.
    for i in range(17):
        t, d = i * 2.39996, .027 * math.sqrt((i + .5) / 17)
        m = at(.004 + d * math.cos(t), .008 + d * math.sin(t), soup + .0125 - 9 * d * d, math.degrees(t) + rng.uniform(-50, 50), rng.uniform(-16, 16), rng.uniform(-14, 10))
        a, b = rng.uniform(.017, .023), rng.uniform(.0034, .0048)
        color = ("cart_green", "hill_b", "hill_a", "cart_green_dk")[i % 4]
        for s in (-1, 1):
            pot.face([m @ V(c) for c in ((-a, 0, .001), (0, s * b, -.002), (a, 0, .001), (0, 0, .003))][::s], color)
    # A spoonful of cream already in it, and a few capers.
    flat(pot, at(.040, -.004, soup, 25), [(-.024, -.002), (-.012, -.011), (.004, -.013), (.017, -.007), (.021, .003), (.010, .011), (-.004, .008), (-.013, .006)], "plate", .0010)
    for x, y in ((-.010, -.090), (.092, .036), (-.062, -.070), (.034, .088)):
        pot.lathe([(.0056, 0), (.0050, .0052), (0, .0076)], 5, (x, y, soup - .001), "leaf_dk", colors=["hill_b", "leaf_dk"], caps=(False, False))
    p.add(pot, at(-.075, 0, 0, 8))
    # The three side bowls.
    for x, y, fill in ((.112, .088, "plate"), (.146, -.006, "zocalo_green"), (.106, -.096, "ink")):
        q = Part()
        clay(q, .046, .034, 10, .024, fill)
        if fill == "plate":
            for k, (a, b, c) in enumerate(((.034, .024, 0), (.022, .0285, 25), (.011, .0335, 50))):
                q.loft([ring(disc(0, 0, a, 8), b - .001), ring(disc(.002, 0, a * .72, 8), b + .0048)], "plate", colors=lambda i, j: "wall_white" if j % 2 else None, caps=(False, True))
        elif fill == "zocalo_green":
            for i in range(9):
                t, d = i * 2.39996, .027 * math.sqrt((i + .2) / 9)
                q.lathe([(.0078, 0), (.0084, .0060), (.0040, .0118)], 5, (d * math.cos(t), d * math.sin(t), .0225 + .005 * (i < 3)), "leaf_dk", colors=["zocalo_green", ("leaf_dk", "leaf")[i % 2]], caps=(False, True), phase=i * .3)
        else:
            avocado(q, at(0, 0, .037, 152, 12, 4), .082)
        p.add(q, Matrix.Translation((x, y, 0)))
    return p


# -- tamal --------------------------------------------------------------------
BIJAO = ("leaf_dk", "hill_d", "trunk")


def tamal():
    """Opened in its leaf on a black clay plate, with a white arepa."""
    p = Part()
    rng = random.Random(5)
    n = 14
    oval = [(.142 * math.cos(math.tau * (i + .5) / n), .104 * math.sin(math.tau * (i + .5) / n)) for i in range(n)]
    p.loft([ring(oval, 0, .74), ring(oval, .018, 1), ring(oval, .022, .97), ring(oval, .009, .82)], "ink", colors=lambda i, j: ("ink", "iron_lt", "iron")[i])
    # The leaf folded back all round, its edge torn into broad tongues.
    n = 14
    tongue = [(1.16 if i % 2 else .94) * rng.uniform(.95, 1.05) for i in range(n)]
    rise = [(.012 if i % 2 else .0) + rng.uniform(-.004, .004) for i in range(n)]
    spot = lambda i, k, z: V((.112 * k * math.cos(math.tau * i / n), .078 * k * math.sin(math.tau * i / n), z))
    rows = [[spot(i, .62, .0095) for i in range(n)], [spot(i, .98, .026) for i in range(n)], [spot(i, tongue[i] * 1.02, .046 + rise[i]) for i in range(n)], [spot(i, tongue[i], .049 + rise[i]) for i in range(n)], [spot(i, .82, .030) for i in range(n)], [spot(i, .60, .018) for i in range(n)]]
    p.loft(rows, "leaf_dk", colors=lambda i, j: "wool" if i == 2 else ("hill_d", "leaf_dk")[j // 2 % 2] if i < 2 else ("leaf_dk", "leaf")[j // 2 % 2])
    # Maize dough with what is baked into it.
    edge = [(x * 1.36, y) for x, y in blob(rng, .054, 12, .09)]
    p.loft([ring(edge, .018, .96), ring(edge, .036, 1.0, rng, .003), ring(edge, .050, .76, rng, .003), ring(edge, .057, .36, rng, .002)], "wall_ochre", colors=lambda i, j: ("wall_ochre", "arepa", "wall_ochre", "yellow_dk")[(i * 2 + j * 3) % 4])
    q = Part()
    q.lathe([(.006, -.046), (.0085, -.042), (.0050, -.034), (.0052, -.018), (.0150, -.004), (.0205, .016), (.0150, .032), (.0060, .038)], 7, (0, 0, 0), "arepa_dk", axis="X", colors=["bone", "bone", "bone", "adobe", "arepa_dk", "adobe", "arepa_dk"])
    p.add(q, at(.018, .016, .062, 28, 0, 9))
    q = Part()
    q.box((.036, .026, .016), (0, 0, 0), "tile_b", .003)
    q.box((.036, .0265, .0055), (0, 0, .0085), "arepa", 0)
    p.add(q, at(-.030, .020, .058, -25, -8, -14))
    for x, y, tilt, spin in ((-.018, -.024, 26, 10), (.034, -.028, 34, -18)):
        q = Part()
        q.lathe([(.0150, 0), (.0158, .004), (.0145, .0080)], 8, (0, 0, 0), "orange", colors=["gas_dk", "orange"])
        flat(q, Matrix.Translation((0, 0, .0080)), disc(0, 0, .0062, 6), "amber", .0006)
        p.add(q, at(x, y, .049, spin, tilt))
    q = Part()
    q.lathe([(.0170, 0), (.0170, .0060)], 9, (0, 0, 0), "plate", colors=["plate"])
    flat(q, Matrix.Translation((0, 0, .0060)), disc(0, 0, .0092, 7), "yellow", .0006)
    p.add(q, at(.008, -.012, .056, 0, 22))
    for x, y, z in ((-.044, -.012, .049), (-.002, -.038, .046), (.052, -.006, .048), (-.050, .010, .048), (.020, -.040, .045), (.050, .018, .049)):
        p.lathe([(.0058, 0), (.0052, .0054), (0, .0080)], 5, (x, y, z), "hill_c", colors=["hill_a", "hill_c"], caps=(False, False))
    q = Part()
    q.lathe([(.040, 0), (.045, .004), (.045, .011), (.040, .015)], 11, (0, 0, 0), "canvas", colors=["arepa", "canvas", "arepa"])
    for x, y, s in ((-.014, .012, .0070), (.014, .016, .0056), (.004, -.014, .0078), (-.020, -.012, .0050)):
        flat(q, Matrix.Translation((0, 0, .015)), disc(x, y, s, 6), "arepa_dk", .0006)
    p.add(q, at(-.090, .038, .046, 42, 48))
    return p


def tamal_cerrado():
    """Tolima style: a round parcel gathered at the top and tied with string."""
    p = Part()
    rng = random.Random(8)
    n, r = 14, .064
    square = [(r * k * math.cos(a), r * k * math.sin(a)) for i in range(n) for a in (math.tau * (i + .5) / n,) for k in (1 + .07 * math.cos(4 * a - math.pi),)]
    pleat = [1.10 if i % 2 else .92 for i in range(n)]
    rows = [ring(square, 0, .80), ring(square, .010, 1.0), ring(square, .042, 1.08), ring(square, .070, .92)]
    for z, k, fold in ((.090, .50, .5), (.099, .23, .3), (.107, .23, .3), (.128, .56, 1.2)):
        rows.append([V((x * k * (1 + (pleat[i] - 1) * fold), y * k * (1 + (pleat[i] - 1) * fold), z)) for i, (x, y) in enumerate(square)])
    crown = [(.93 if i % 2 else .66) * rng.uniform(.92, 1.08) for i in range(n)]
    top = [.150 + (.014 if i % 2 else 0) + rng.uniform(-.005, .005) for i in range(n)]
    rows.append([V((x * crown[i], y * crown[i], top[i])) for i, (x, y) in enumerate(square)])
    rows.append([V((x * crown[i] * .93, y * crown[i] * .93, top[i] - .001)) for i, (x, y) in enumerate(square)])
    rows.append(ring(square, .126, .36))
    rows.append(ring(square, .112, .10))
    tone = ("leaf_dk", "hill_d", "leaf_dk", "leaf", "leaf_dk", "hill_d", "leaf")
    p.loft(rows, "leaf_dk", colors=lambda i, j: "wool" if i == 8 else ("leaf", "leaf_dk")[j % 2] if i > 8 else "wool" if i in (0, 7) and j in (3, 8) else tone[j % 7])
    # String: three turns round the neck and two loose ends.
    k = r * .23 * 1.14
    p.lathe([(k * .9, .0975), (k * 1.18, .0990), (k * 1.02, .1010), (k * 1.18, .1030), (k * 1.02, .1050), (k * 1.18, .1068), (k * .9, .1082)], 9, (0, 0, 0), "canvas", colors=["wool_lt", "canvas", "wool_lt", "canvas", "wool_lt", "canvas"], caps=(False, False))
    for s, down in ((-1, .046), (1, .060)):
        rod(p, [(s * .004, -k * 1.1, .103), (s * .016, -k * 1.1 - .016, .097), (s * .024, -.0700, .078), (s * .021, -.0790, .100 - down)], .0020, "canvas", 4)
    p.box((.011, .009, .010), (0, -k * 1.22, .103), "canvas", .0022)
    return p


# -- empanadas -----------------------------------------------------------------
def turnover(p, long, wide, high, steps, start=-1.0, spots=0, seed=1, closed=True):
    """Fried corn half-moon: the fold to +Y, the crimped edge to -Y. Lies on z = 0.
    With start = 0 it is cut across the middle, open towards -X."""
    rng = random.Random(seed)
    rows, spine = [], []
    for i in range(steps + 1):
        t = start + (1 - start) * i / steps
        t = math.copysign(abs(t) ** .82, t)
        k = math.sqrt(max(0, 1 - t * t))
        w, h, x = wide * max(.10, k), high * max(.22, k ** .8), long / 2 * t
        spine.append((x, w, h))
        rows.append([V((x, y * w, z * h)) for y, z in ((.03, .34), (-.03, .82), (-.34, 1), (-.72, .72), (-.97, .30), (-.80, 0), (-.10, 0))])
    faces = p.loft(rows, "yellow", colors=lambda i, j: "yellow" if j in (1, 2, 3) else "yellow_dk")
    # Crimped with a fork: a thin scalloped border.
    border, count = [], (steps if start < 0 else steps + 1) + 2 * closed
    n = count * 2
    for i in range(n + 1):
        t = start * .97 + (.97 - start * .97) * i / n
        k = math.sqrt(max(0, 1 - t * t))
        x, y, out = long / 2 * t, -wide * k, .0095 if i % 2 else .0055
        way = V((t * wide, -k * long / 2, 0)).normalized()
        border.append([V((x, y, .0035)) - way * .007, V((x, y, .0035)) + way * out, V((x, y, .0085)) + way * out, V((x, y, high * .34)) - way * .007])
    if closed:
        p.loft(border, "yellow_lt", colors=lambda i, j: "yellow_lt" if j == 2 else "yellow_dk")
    else:
        # On the board nobody sees it from below.
        p.loft([row[1:] for row in border], "yellow_lt", closed=False, colors=lambda i, j: "yellow_lt" if j == 1 else "yellow_dk")
    if spots:
        p.bm.normal_update()
        top = [f for f in faces if f.is_valid and f.normal.z > .3 and f.calc_area() > 1.5e-4]
        marks(p, rng.sample(top, min(spots, len(top))), rng, 1, .0042, "arepa_dk", 1.5)
    return rows[0]


def empanada():
    """One, to carry in the backpack."""
    p = Part()
    turnover(p, .142, .072, .038, 9, spots=9, seed=3)
    return p


def lime(p, r):
    """Quarter of a lime, flesh up."""
    arc = [(r * math.cos(a), r * math.sin(a)) for a in (math.pi * i / 6 for i in range(7))]
    left, right = ([V((x, s * z * .70, r - z * .72)) for x, z in arc] for s in (-1, 1))
    keel = [V((x, 0, r - z)) for x, z in arc]
    p.loft([left, keel, right], "cart_green", closed=False, colors=lambda i, j: "cart_green" if j % 2 else "hill_a")
    # Two cut faces meet along the top, each with its segments.
    middle = V((0, 0, r))
    for line, way in ((left, -1), (right, 1)):
        p.face(line[::way], "canvas")
        for i, (a, b) in enumerate(zip(line, line[1:])):
            tri = [middle.lerp(c, k) + V((0, way * .0006, .0006)) for c, k in ((middle, 0), (a.lerp(b, .10), .86), (a.lerp(b, .90), .86))]
            p.face(tri[::way], "hill_e" if i % 2 else "leaf")


def empanadas_aji():
    """On a board, one of them bitten open, with green ají and lime."""
    p = Part()
    board = [(-.150, -.094), (.128, -.094), (.150, -.072), (.150, .072), (.128, .094), (-.150, .094), (-.172, .072), (-.172, -.072)]
    p.loft([ring(board, 0, .98), ring(board, .014), ring(board, .018, .98)], "wood_lt", colors=lambda i, j: "wood")
    for y in (-.048, .004, .052):
        flat(p, Matrix.Translation((0, 0, .018)), [(-.166, y - .0008), (.146, y - .0012), (.146, y + .0012), (-.166, y + .0008)], "wood", .0004)
    z = .0185
    for x, y, spin, tilt, seed in ((-.082, .064, 8, -20, 1), (-.076, .022, 3, -22, 2), (-.082, -.028, -6, -4, 4)):
        put(p, turnover, at(x, y, z + (.006 if tilt < -10 else 0), spin, tilt), .132, .064, .036, 6, -1.0, 2, seed, False)
    # The open one shows meat and potato.
    q = Part()
    cut = turnover(q, .132, .068, .042, 3, 0.0, 1, 6, False)
    middle = sum(cut, V()) / len(cut)
    m = frame(middle - V((.0002, 0, 0)), (0, -1, 0), UP)
    inside = [((middle.y - c.y) * .84, (c.z - middle.z) * .84) for c in cut]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(inside, inside[1:] + inside[:1])) < 0:
        inside.reverse()
    flat(q, m, inside, "wood", .0006)
    rng = random.Random(9)
    for i in range(8):
        u, v = -.022 + .0062 * i + rng.uniform(-.002, .002), rng.uniform(-.010, .010) * (1 - abs(i - 3.5) / 7)
        q.box((.006, .0090, .0080), m @ V((u, v, .002)), ("wood_lt", "yellow_lt", "adobe_dk", "wool", "canvas")[i % 5], 0, turn=Matrix.Rotation(rng.uniform(0, 3), 3, "X"), taper=(.7, .7))
    p.add(q, at(.030, -.052, z, 62, 0, -4))
    q = Part()
    clay(q, .050, .040, 11, .031, "hill_e")
    for i in range(7):
        t, d = i * 2.39996, .034 * math.sqrt((i + .5) / 7)
        flat(q, at(d * math.cos(t), d * math.sin(t), .031, i * 47), [(-.0044, 0), (0, -.0026), (.0044, 0), (0, .0026)], ("cart_green_dk", "canvas", "cart_green", "bus_red")[i % 4], .0008)
    p.add(q, Matrix.Translation((.092, .036, z)))
    put(p, lime, at(.112, -.054, z, 24), .025)
    for x, y, s in ((.050, .072, 100),):
        put(p, sprig, at(x, y, z + .001, s), .019, "cart_green")
    return p


# -- sweetcorn arepa -------------------------------------------------------------
def arepa_choclo():
    """Folded over melted cheese, scorched by the griddle, on a piece of leaf."""
    p = Part()
    leaf_sheet(p, .215, .150, 4)
    q = Part()
    R, n = .080, 9
    rows, filling = [], []
    sag = (0, .001, .003, .012, .005, .002, .003, .008, .002, 0)
    for i in range(n + 1):
        t = -1 + 2 * i / n
        t = math.copysign(abs(t) ** .86, t)
        k = max(.16, math.sqrt(max(0, 1 - t * t)))
        x, w, up = R * t, R * k, .012 * k
        rows.append([V((x, y, z)) for y, z in ((-w, .005), (-w * .92, 0), (0, 0), (.015, .010), (.015, .026), (0, .036), (-w * .5, .038 + up * .60), (-w * .92, .037 + up), (-w, .032 + up), (-w * .97, .0205 + up), (-.004, .0200), (-w * .97, .0150))])
        d = sag[i]
        filling.append([V((x * .97, y, z)) for y, z in ((-.006, .0185), (-w * .92, .0140), (-w * 1.00 - d * .7, .0150 - d * .9), (-w * 1.03 - d * .7, .0225 - d * .4), (-w * .95, .0215 + up), (-.006, .0215))])
    skin = q.loft(rows, "yellow", colors=lambda i, j: ("yellow_dk", "yellow_dk", "yellow_dk", "yellow_dk", "yellow", "yellow", "yellow", "yellow_dk", "yellow", "yellow_dk", "yellow_dk", "yellow_dk")[j])
    q.loft(filling, "canvas", colors=lambda i, j: "plate" if j == 2 else "canvas")
    rng = random.Random(4)
    q.bm.normal_update()
    top = [f for f in skin if f.is_valid and f.normal.z > .5 and f.calc_area() > 2e-4]
    marks(q, top, rng, 1, .0030, "yellow_lt", 1.3, .0005, 5)
    marks(q, rng.sample(top, min(9, len(top))), rng, 1, .0076, "arepa_dk", 1.4, .0009, 7)
    marks(q, rng.sample(top, min(8, len(top))), rng, 1, .0052, "wool_dk", 1.7, .0013, 7)
    p.add(q, at(0, .036, .0040, -7))
    return p


# -- for the pot --------------------------------------------------------------------
def papa():
    """Big brown potatoes with the earth still on, one of them cut."""
    p = Part()
    for x, y, z, spin, size, c, seed in ((-.046, .012, .033, 16, (.056, .039, .033), "cover", 1), (.050, .026, .032, -28, (.054, .037, .032), "cover_dk", 2), (.002, .034, .076, 65, (.050, .035, .030), "cover", 3)):
        tuber(p, at(x, y, z, spin), size, c, seed, 7, "wood_lt", 7)
    half_potato(p, at(.020, -.044, .024, 12, 42), .031, "cover_dk", "arepa", "lamp")
    return p


def papa_criolla():
    """Little yellow potatoes, no bigger than an egg."""
    p = Part()
    for i, (x, y, z, spin) in enumerate(((-.042, .012, .020, 10), (-.002, .030, .021, 80), (.038, .010, .020, -30), (-.018, -.020, .019, -25), (.066, -.022, .018, 50), (-.024, .010, .053, 30), (.014, .008, .054, -15))):
        k = 1 - .06 * (i % 3)
        tuber(p, at(x, y, z, spin), (.0245 * k, .0215 * k, .0200 * k), ("yellow", "yellow_lt", "yellow")[i % 3], 20 + i, 6, "wood_lt", 6)
    half_potato(p, at(.024, -.036, .016, -10, 38), .021, "arepa_dk", "yellow_lt", "yellow", 8)
    return p


def mazorca():
    """Ear of corn half out of its husk, lying along X."""
    p = Part()
    z, sides, count = .030, 10, 11
    rows = []
    for i in range(count * 2 + 1):
        t = i / (count * 2)
        r = .0285 * (1 - .10 * t - .62 * max(0, t - .60) ** 2 / .16) * (.89 if i % 2 == 0 else 1.0)
        rows.append([V((-.068 + .165 * t, r * math.cos(math.tau * j / sides), z + r * math.sin(math.tau * j / sides))) for j in range(sides)])
    tones = ("yellow", "yellow_lt", "yellow", "yellow_lt", "yellow_dk")
    p.loft(rows, "yellow", colors=lambda i, j: tones[(i // 2 * 3 + j * 2) % 5])
    # Husk: leaves that start at the stalk, some still round the ear, some peeled away.
    rod(p, [(-.112, 0, z - .004), (-.092, 0, z - .002), (-.066, 0, z)], .0110, "hill_e", 7)
    def husk(around, reach, flare, wide, color, seed):
        rng = random.Random(seed)
        a = math.radians(around)
        way, side = V((0, math.cos(a), math.sin(a))), V((0, -math.sin(a), math.cos(a)))
        line = []
        for t, w, out in ((0, .30, .010), (.22, .86, .029), (.50, 1.0, .031 + flare * .22), (.78, .72, .032 + flare * .62), (1, .08, .033 + flare)):
            c = V((-.092 + reach * t, 0, z)) + way * out
            lap = way * (-.010 * (1 - min(1, flare / .05)) * w)
            half = side * (wide * w)
            line.append([c - half + lap, c + V((0, 0, 0)) + way * .003, c + half + lap, c + half + lap - way * .0024, c - way * .0008, c - half + lap - way * .0024])
        for row in line:
            for v in row:
                v.z = max(.0004, v.z)
        p.loft(line, color, colors=lambda i, j: color if j != 1 else ("hill_e" if color != "hill_e" else "hill_c"))
    husk(-8, .160, .010, .023, "hill_c", 1)
    husk(38, .135, .026, .021, "hill_e", 2)
    husk(88, .070, .036, .017, "hill_a", 3)
    husk(150, .085, .052, .018, "hill_e", 4)
    husk(196, .125, .060, .020, "hill_c", 5)
    # Silk.
    for i in range(5):
        a = i * 1.25
        rod(p, [(.088, .003 * math.cos(a), z + .003 * math.sin(a)), (.108, .008 * math.cos(a), z + .007 * math.sin(a) + .002), (.126 + .004 * (i % 3), .015 * math.cos(a), max(.003, z - .012 + .012 * math.sin(a)))], .0017, ("arepa_dk", "wood_lt")[i % 2], 3)
    return p


def guascas():
    """The herb without which it is only potato soup: a tied bunch with its market tag."""
    p = Part()
    rng = random.Random(11)
    knot = V((-.040, 0, .016))
    tips = []
    for i in range(9):
        a = i * 2.39996
        k = math.sqrt((i + .5) / 9)
        side = V((0, math.cos(a), math.sin(a) * .75))
        start = V((-.118 + rng.uniform(-.010, .012), 0, .015)) + side * k * .018
        end = V((.060 + rng.uniform(0, .055), 0, .026)) + side * k * V((0, 1, 0)).length * .050
        for c in (start, end):
            c.z = max(.003, c.z)
        end.y *= 1.25
        rod(p, [start, knot + side * k * .010, end], .0026, ("hill_e", "hill_c", "leaf")[i % 3], 3)
        tips.append((knot + side * k * .010, end))
    p.lathe([(.0140, -.006), (.0160, -.002), (.0160, .003), (.0140, .007)], 8, knot, "wool_lt", axis="X", colors=["cover", "wool_lt", "cover"])
    # Pairs of pointed leaves all along each stem, and tiny yellow heads at the tips.
    def leaf(place, long, color):
        half = [(0, 0), (.30, .30), (.62, .24), (1, 0)]
        q = Part()
        for s in (-1, 1):
            q.face([V((x * long, s * y * long, -.10 * long * (y > 0) - .12 * long * x * x)) for x, y in half][::-s], color[0 if s > 0 else 1])
        q.face([V((x * long, y * long, -.10 * long * (y != 0) - .12 * long * x * x - .0012)) for x, y in ((0, 0), (.30, .30), (.62, .24), (1, 0), (.62, -.24), (.30, -.30))], "hill_b")
        p.add(q, place)
    pairs = (("hill_c", "hill_a"), ("hill_e", "hill_c"), ("hill_a", "hill_b"), ("hill_c", "hill_e"))
    for i, (a, b) in enumerate(tips):
        for t in (.46, .80, 1.0):
            c = a.lerp(b, t)
            heading = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
            for s in ((-1, 1) if t < 1 else (0,)):
                spot = V((c.x, c.y, max(.010, c.z + .006 + rng.uniform(0, .010))))
                leaf(Matrix.Translation(spot) @ turn(heading + s * rng.uniform(42, 70) + rng.uniform(-8, 8)) @ turn(rng.uniform(-24, 4), "Y"), rng.uniform(.038, .050), pairs[(i + int(t * 10)) % 4])
        if i % 2 == 0:
            p.lathe([(.0060, 0), (.0066, .003), (.0034, .0075)], 6, b + V((-.004, rng.uniform(-.006, .006), .020)), "yellow_lt", colors=["plate", "yellow"], caps=(False, True))
    # Cardboard tag on a string.
    q = Part()
    q.box((.086, .0022, .034), (0, 0, 0), "canvas", 0)
    scrawl(q, "GUASCAS", .076, .0200, front(-.0011, 0), "zocalo_green", 3, 1.5, 1.2)
    m = at(-.050, -.044, .019, -4, -22)
    p.add(q, m)
    rod(p, [m @ V((-.036, 0, .016)), (-.062, -.024, .034), (-.042, -.014, .024)], .0014, "wool_lt", 3)
    return p


def queso():
    """Fresh white cheese marked by its basket, a wedge already cut."""
    p = Part()
    leaf_sheet(p, .190, .200, 9)
    n, r, h = 16, .070, .046
    edge = [V((0, 0, 0))] + [V((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), 0)) for i in range(-2, n - 5)]
    lift = Matrix.Translation((0, .022, .0045))
    q = Part()
    rows = [[V((c.x * k, c.y * k, z)) for c in edge] for z, k in ((0, .95), (.006, 1), (h * .34, 1.0), (h * .67, 1.0), (h - .006, 1), (h, .94))]
    last = len(edge) - 1
    q.loft(rows, "canvas", colors=lambda i, j: "plate" if j in (0, last) else ("wall_white_dk" if (i + j) % 2 and 0 < i < 4 else "canvas"))
    a, b = math.tau * -2 / n, math.tau * (n - 6) / n
    for angle, s in ((a, 1), (b, -1)):
        way = V((math.cos(angle), math.sin(angle), 0))
        m = frame(way * r * .5 + V((0, 0, h * .5)), way * s, UP)
        for u, v, k in ((-.016, .007, .0034), (.008, -.008, .0042), (.020, .009, .0026), (-.006, -.010, .0022)):
            flat(q, m, disc(u, v, k, 6), "wall_white_dk", .0006)
    for u, v, k in ((-.030, .014, .0040), (-.010, .036, .0030), (.026, .034, .0036), (-.040, -.020, .0030)):
        flat(q, Matrix.Translation((0, 0, h)), disc(u, v, k, 6), "wall_white_dk", .0006)
    p.add(q, lift)
    # The wedge has fallen on its side.
    q = Part()
    tri = [(0, 0), (.063, -.023), (.069, 0), (.063, .023)]
    q.loft([[V((x, y, z)) for x, y in tri] for z in (0, .040)], "plate", colors=lambda i, j: "wall_white_dk" if j in (1, 2) else None)
    for u, v, k in ((.030, .012, .0034), (.044, .026, .0028), (.020, .028, .0024)):
        a = V((.063, -.023, 0)).normalized()
        flat(q, frame((0, 0, 0), a, UP), disc(u, v, k, 6), "wall_white_dk", .0006)
    p.add(q, at(.012, -.022, .0050, -74))
    return p


def harina_maiz():
    """Kilo of corn flour in a paper bag folded over at the top."""
    p = Part()
    w, d, h = .118, .072, .182
    layer = lambda z, kx, ky: [(x * w / 2 * kx, y * d / 2 * ky, z) for x, y in ((-1, -.86), (-.92, -1), (.92, -1), (1, -.86), (1, .86), (.92, 1), (-.92, 1), (-1, .86))]
    p.loft([layer(0, .96, .94), layer(.006, 1, 1), layer(h * .90, 1, 1), layer(h, .98, .60)], "yellow", colors=lambda i, j: "yellow_lt" if j in (0, 2, 4, 6) else None)
    p.box((w * .96, .030, .017), (0, 0, h + .006), "yellow_dk", .003)
    m = front(-d / 2, 0)
    flat(p, m, rect(0, .020, w * .92, .024), "cart_green", .0006)
    flat(p, m, rect(0, .128, w * .92, .048), "canvas", .0006)
    text(p, "HARINA", .0192, m @ Matrix.Translation((0, .1355, 0)), "bus_red", 1.8, 1.5, lift=.0014)
    text(p, "DE MAÍZ", .0116, m @ Matrix.Translation((-.0005, .1130, 0)), "zocalo_green", 1.6, 1.6, lift=.0014)
    text(p, "1 KILO", .0110, m @ Matrix.Translation((0, .020, 0)), "canvas", 1.7, 1.5, lift=.0014)
    # A cob between two leaves.
    q = m @ Matrix.Translation((0, .067, 0))
    for s in (-1, 1):
        flat(p, q, [(s * u, v) for u, v in ((0, -.030), (.020, -.018), (.031, .016), (.012, .000))][::s], "cart_green", .0008)
    flat(p, q, [(-.010, -.026), (.010, -.026), (.0145, -.008), (.0115, .018), (.0045, .029), (-.0045, .029), (-.0115, .018), (-.0145, -.008)], "yellow_dk", .0014)
    for i in range(7):
        for j in range(3):
            v, u = -.020 + i * .0068, (j - 1) * (.0078 if i < 5 else .0058)
            if i < 6 or j == 1:
                flat(p, q, rect(u, v, .0060, .0050), "yellow_lt" if (i + j) % 2 else "canvas", .0022)
    flat(p, frame((0, d / 2, .095), (-1, 0, 0), UP), rect(0, 0, w * .80, .110), "canvas", .0006)
    return p


def aceite():
    """Bottle of cooking oil, a third gone."""
    p = Part()
    r, n = .041, 12
    p.lathe([(r * .86, 0), (r, .008), (r, .060), (r * .91, .068), (r, .076), (r, .150), (r * .90, .158), (r * .98, .167), (r * .94, .186), (r * .62, .214), (r * .36, .232), (r * .36, .240)], n, (0, 0, 0), "yellow", caps=(True, False),
            colors=["yellow_dk", "yellow_lt", "yellow_dk", "yellow_lt", "yellow_lt", "yellow_dk", "yellow_lt", "glass_lt", "glass_lt", "glass_lt", "glass_lt"])
    p.lathe([(r * .50, .237), (r * .50, .258), (r * .42, .262)], 8, (0, 0, 0), "bus_red", colors=["bus_red", "bus_red_lt"])
    p.lathe([(r * .54, .232), (r * .54, .236)], 8, (0, 0, 0), "bus_red_dk")
    k = r * math.cos(math.pi / n)
    wrap(p, k, .082, .146, -6, 6, n, "canvas")
    wrap(p, k, .082, .092, -6, 6, n, "cart_green", .0018)
    wrap(p, k, .141, .146, -6, 6, n, "cart_green", .0018)
    # Letters bent round the bottle, each point lying on its facet.
    for v in {v for face in text(p, "ACEITE", .0132, Matrix(), "bus_red", 1.8, 1.2, lift=.0022) for v in face.verts}:
        a = v.co.x / k
        away = (k + v.co.z) / math.cos(a - round(a * n / math.tau) * math.tau / n)
        v.co = V((away * math.sin(a), -away * math.cos(a), .1290 + v.co.y))
    m = front(-k - .0016, .1060)
    flat(p, m, [(0, .0130), (.0074, .0000), (.0062, -.0070), (0, -.0105), (-.0062, -.0070), (-.0074, .0000)], "yellow_dk", .0006)
    flat(p, m, [(-.0034, -.0010), (-.0008, -.0060), (-.0022, -.0070), (-.0050, -.0030)], "yellow_lt", .0012)
    return p


# -- the hen on the roof ---------------------------------------------------------------
NECK = V((0, -.086, .218))           # where the head turns


def gallina():
    """A red hen standing; the head is another node."""
    p = Part()
    n = 8
    def barrel(sections, colors):
        rows = [[V((rx * math.cos(math.tau * (j + .25) / n), y + lean * math.sin(math.tau * (j + .25) / n), z + rz * math.sin(math.tau * (j + .25) / n))) for j in range(n)] for y, z, rx, rz, lean in sections]
        return p.loft(rows, "tile_b", colors=colors)
    barrel(((.128, .246, .016, .020, .010), (.098, .214, .046, .050, .012), (.045, .182, .072, .068, .004), (-.018, .170, .080, .072, 0), (-.068, .184, .068, .066, -.010), (-.098, .212, .044, .044, -.020), (-.106, .230, .020, .020, -.014)),
           lambda i, j: "tile_c" if i >= 3 and 4 <= j <= 7 else "tile_a" if j in (0, 1, 2, 3) and i % 2 else "tile_b")
    # Tail: two fans of stiff feathers.
    for i, (spin, up, long, c) in enumerate(((-24, 50, .092, "wool_dk"), (-11, 58, .108, "hair"), (0, 62, .116, "wool_dk"), (11, 58, .108, "hair"), (24, 50, .092, "wool_dk"), (-15, 34, .076, "tile_d"), (15, 34, .076, "tile_d"))):
        q = Part()
        q.loft([[V((x * k, y, z)) for x, z in ((-1, -.003), (1, -.003), (1, .003), (-1, .003))] for y, k in ((-.020, .010), (long * .80, .016), (long, .006))], c)
        p.add(q, Matrix.Translation((0, .098, .218)) @ turn(-spin) @ turn(up, "X"))
    # Wings: a shoulder and two rows of feathers with ragged tips.
    for s in (-1, 1):
        for depth, line, c in ((.0, ((-.066, .010), (-.040, .046), (.020, .048), (.078, .032), (.112, .012), (.084, .004), (.090, -.012), (.058, -.012), (.056, -.028), (.024, -.024), (-.010, -.036), (-.046, -.024)), "tile_d"),
                               (.008, ((-.062, .012), (-.038, .042), (.012, .043), (.050, .030), (.034, .016), (.034, .000), (.010, .002), (-.004, -.014), (-.028, -.004), (-.050, -.012)), "tile_b")):
            m = frame((s * (.066 + depth), -.004, .186), (0, s, .10 * s), (-s * .20, 0, 1))
            shape = [(u * s, v) for u, v in line]
            p.loft([[m @ V((u, v, -.010)) for u, v in shape], [m @ V((u * .97, v * .94, .010)) for u, v in shape]], c, colors=lambda i, j: "wool_dk" if depth == 0 else "tile_d")
    # Legs: feathered thigh, scaly shank, three toes ahead and one behind.
    for s in (-1, 1):
        hip = V((s * .036, .006, .112))
        p.lathe([(.013, -.030), (.026, -.006), (.034, .026), (.026, .046)], 7, hip, "tile_a", colors=["tile_c", "tile_a", "tile_b"])
        rod(p, [hip + V((0, .002, -.026)), (hip.x, .012, .048), (hip.x, -.002, .010)], .0056, "yellow_dk", 5)
        for spin, long in ((-32, .044), (0, .052), (32, .044), (180, .024)):
            q = Part()
            q.loft([[V((x, -y, z)) for x, z in ((-k, 0), (k, 0), (k * .6, t), (-k * .6, t))] for y, k, t in ((0, .0060, .012), (long, .0022, .004))], "yellow_dk")
            p.add(q, Matrix.Translation((hip.x, -.002, 0)) @ turn(spin))
    return p


def gallina_cabeza():
    """Head and neck, origin at the foot of the neck."""
    p = Part()
    n = 9
    cape = [1.10 if j % 2 else .94 for j in range(n)]
    rows = []
    for i, (y, z, rx, ry, jag) in enumerate(((.022, -.034, .030, .030, 0), (.012, -.030, .050, .044, 1), (.000, .012, .043, .042, 0), (-.010, .050, .029, .031, 0), (-.020, .078, .0245, .029, 0), (-.024, .100, .0235, .0285, 0), (-.022, .116, .014, .018, 0))):
        rows.append([V((rx * (cape[j] if jag else 1) * math.cos(math.tau * (j + .75) / n), y + ry * (cape[j] if jag else 1) * math.sin(math.tau * (j + .75) / n), z - (.012 if jag and j % 2 else 0))) for j in range(n)])
    p.loft(rows, "tile_b", colors=lambda i, j: ("tile_b", ("wall_ochre", "arepa_dk")[j % 2], ("wall_ochre_dk", "wall_ochre")[j % 2], "tile_c", "tile_b", "tile_b")[i])
    p.loft([[V((x, -.050, z)) for x, z in ((-.0095, .083), (.0095, .083), (.0080, .094), (0, .099), (-.0080, .094))], [V((x, -.077, z)) for x, z in ((-.0015, .081), (.0015, .081), (.0014, .083), (0, .084), (-.0014, .083))]], "yellow_dk")
    comb = [(-.046, .102), (-.050, .118), (-.041, .114), (-.036, .131), (-.026, .119), (-.018, .134), (-.009, .118), (.002, .124), (.003, .106), (-.010, .100)]
    p.loft([[V((x, u, v)) for u, v in comb] for x in (-.0042, .0042)], "flower_red")
    for s in (-1, 1):
        p.loft([[V((s * .0055 + x, -.052 + y, z)) for x, y in ((-k, -k * .8), (k, -k * .8), (k, k * .8), (-k, k * .8))] for z, k in ((.082, .0030), (.066, .0066), (.056, .0030))], "flower_red")
        m = frame((s * .0196, -.036, .094), (0, s, 0), UP) @ turn(-24 * s, "Y")
        flat(p, m, disc(0, -.001, .0088, 7), "flower_red", .0010)
        flat(p, m, disc(0, 0, .0058, 7), "yellow", .0020)
        flat(p, m, disc(.0004 * -s, 0, .0036, 6), "ink", .0030)
    return p


# Rows as they stand in the file and in the picture: depth, width of the row, items.
ROWS = (
    (.37, 1.00, ("harina_maiz", "gallina", "aceite")),
    (.03, 1.44, ("papa", "mazorca", "guascas", "papa_criolla")),
    (-.32, 1.22, ("tamal_cerrado", "empanada", "arepa_choclo", "queso")),
    (-.66, 1.36, ("tamal", "ajiaco", "empanadas_aji")),
)


def build():
    objetos.colours()
    objects = []
    for depth, span, names in ROWS:
        row, widths = [], []
        for name in names:
            part = globals()[name]()
            shift = settle(part)
            obj = part.finish(name)
            if name == "gallina":
                head = gallina_cabeza().finish("gallina_cabeza", obj)
                head.location = NECK + shift
                objects.append(head)
            row.append(obj)
            widths.append(obj.dimensions.x)
        gap, x = (span - sum(widths)) / (len(row) - 1), -span / 2
        for obj, width in zip(row, widths):
            obj.location = (x + width / 2, depth, 0)
            x += width + gap
        objects += row
    return objects


# -- pictures -------------------------------------------------------------------
def imported():
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, "comida.glb"))
    bpy.context.view_layer.update()


def look(folder, mode, wanted):
    imported()
    kit.stage(sun_turn=(48, 0, 38))
    bpy.data.objects["sun"].data.energy = 4.4
    items = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "stage_ground"]
    for name in wanted or [n for _, _, names in ROWS for n in names]:
        o = bpy.data.objects[name]
        family = [o, *o.children]
        for other in items:
            other.hide_render = other not in family
        corners = [k.matrix_world @ V(c) for k in family for c in k.bound_box]
        high = max(c.z for c in corners)
        size, middle = max(*o.dimensions, high), o.location + V((0, 0, high / 2))
        path = os.path.join(folder, f"{mode}_{name}.png")
        if mode == "far":
            # Eyes 1.5 m away, the field of view of the game.
            kit.shoot(path, middle + V((-.45, -1.15, .84)).normalized() * 1.5, middle, 28, (640, 400), 24)
        elif mode == "top":
            kit.shoot(path, middle + V((-.1, -.7, 1.2)) * size, middle, 60, (620, 520), 32)
        elif mode == "side":
            kit.shoot(path, middle + V((1.25, -.35, .45)) * size * 1.25, middle, 45, (620, 520), 32)
        else:
            kit.shoot(path, middle + V((-.55, -1.25, .85)) * size * (1.15 if mode == "close" else 1.75), middle, 45 if mode == "close" else 60, (620, 520) if mode == "close" else (128, 128), 32)
        print("LOOK", path)


def preview():
    imported()
    kit.stage(sun_turn=(44, 0, 32))
    bpy.data.objects["sun"].data.energy = 4.2
    for o in bpy.data.objects:
        if o.name == "gallina":
            o.rotation_mode, o.rotation_euler = "XYZ", (0, 0, math.radians(-38))
        if o.name == "gallina_cabeza":
            o.rotation_mode, o.rotation_euler = "XYZ", (0, 0, math.radians(24))
    kit.shoot(os.path.join(kit.PREVIEWS, "comida.png"), (0, -2.46, 1.80), (0, -.150, .065), 53, (1920, 1080), 192)


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2], wanted[3:])
    elif wanted[:1] == ["preview"]:
        preview()
    else:
        objects = build()
        print("STATS", kit.stats(objects))
        for obj in objects:
            tris, size, _ = kit.stats([obj])
            print("STATS %-22s %5d  %s" % (obj.name, tris, size))
        kit.save_blend("comida")
        path = kit.export("comida", objects)
        print("EXPORT", path, os.path.getsize(path))
