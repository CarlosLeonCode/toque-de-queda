"""What makes the square of La Candelaria rich: bougainvillea over the roofs, pots, grass
in the joints, a street tree, flag, menu board, the bakery's shelf; and the city that goes
on around the map: roofs, blocks, buildings, the towers of downtown, the mountains.

One file, plaza.glb, with one node per piece. Front to -Y. What stands on the ground has its
origin at its foot; what leans on a wall or hangs has its back on y = 0; each function says where.
`cerros_sur` and `cerros_norte` share the origin of monserrate.py and are set down with it.

The game draws one side of a face, so leaves, petals and cloth are closed: a leaf is a
tetrahedron, whose rib is one edge and whose width is the other. Far pieces never lay one
face on another, because at 300 m the depth of the game no longer tells 10 cm apart.

Run: Blender --background --factory-startup --python plaza.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector, noise

import kit
import lucia
import monserrate
from kit import Part, frame
from objetos import UP, disc, flat, front, rod, turn

V = Vector
# Only these six are new to the level's palette, which has few cells left. The rest are
# colours that the street already has.
TONES = {
    "bugan": "E2348F", "bugan_dk": "B81A68", "bugan_in": "7E1549", "hoja": "C6B62C", "hoja_dk": "8E8F25", "brick": "A65A45",
    "bugan_lt": "FF5CA8", "lime": "B4D64B", "paint": "F8F4EA", "peach": "F9B98A", "bus_blue_dk": "124795",      # of callejero.py
}
# Colours of people, whose cells the tones take here.
SPARE = ("skin", "skin_dk", "skin_lt", "flesh", "flesh_dk", "bruise", "bone", "hair", "hair_lt", "eye", "gum", "wool")


# -- helpers ----------------------------------------------------------------------------------
def solid(p, points, faces, colors):
    """A small closed body; every face is turned away from its middle."""
    points = [V(q) for q in points]
    middle = sum(points, V()) / len(points)
    for i, f in enumerate(faces):
        a, b, c = (points[k] for k in f[:3])
        order = [points[k] for k in f]
        if (b - a).cross(c - a).dot(a - middle) < 0:
            order.reverse()
        p.face(order, colors if isinstance(colors, str) else colors[i % len(colors)])


RIB = ((0, 3, 1), (0, 3, 2), (1, 2, 0), (1, 2, 3))


def leaf(p, root, way, up, long, wide, colors, rib=.16, at=.45, droop=0.0):
    """Pointed leaf from `root` along `way`: root, both sides and tip. The rib stands up
    towards `up`, so that both halves take the light differently."""
    way = V(way).normalized()
    side = way.cross(V(up))
    side = side.normalized() if side.length > 1e-4 else V((1, 0, 0))
    over = side.cross(way)
    mid = V(root) + way * long * at - over * wide * rib
    solid(p, [root, mid - side * wide / 2, mid + side * wide / 2, V(root) + way * long - over * long * droop], RIB, colors)


def basis(way):
    way = V(way).normalized()
    a = way.cross(UP if abs(way.z) < .9 else V((1, 0, 0))).normalized()
    return way, a, way.cross(a)


def flower(p, spot, way, size, color, spin, wide=1.05, eye=None):
    """Bougainvillea: three broad bracts round almost nothing."""
    way, a, b = basis(way)
    for i in range(3):
        t = spin + math.tau * i / 3
        out = a * math.cos(t) + b * math.sin(t)
        leaf(p, V(spot), out * .84 + way * .54, way, size, size * wide, color, .17, .61, .10)
    if eye:
        m = V(spot) + way * size * .05
        solid(p, [m + (a * math.cos(k * 2.0944 + spin) + b * math.sin(k * 2.0944 + spin)) * size * .13 for k in range(3)] + [m + way * size * .42], ((0, 1, 3), (1, 2, 3), (2, 0, 3)), eye)


def lump(p, c, axes, color, rng, sides=5):
    """Irregular low ball; `axes` holds its three half sizes as vectors."""
    rings, start = [], rng.uniform(0, math.tau)
    for v, r, half in ((-.62, .74, 0), (.30, .95, .5)):
        t = start + (half + rng.uniform(-.2, .2)) * math.tau / sides
        rings.append([c + axes[2] * v + (axes[0] * math.cos(t + math.tau * k / sides) + axes[1] * math.sin(t + math.tau * k / sides)) * r * rng.uniform(.88, 1.10) for k in range(sides)])
    low, high = [c - axes[2]] * sides, [c + axes[2]] * sides
    p.loft([low, *rings, high], color, caps=(False, False))


# -- bougainvillea --------------------------------------------------------------------------------
def climb(s, pitch=math.radians(27), bend=.16):
    """The way of the plant, `s` metres from the edge of the roof: up the tiles for less
    than nothing, straight down for more. Gives the spot and what looks away from it."""
    t = max(0, min(1, (s + bend) / (2 * bend)))
    a = pitch * (1 - t) - math.pi / 2 * t                     # slope of the way back up
    if s <= -bend:
        spot = V((0, -s * math.cos(pitch), -s * math.sin(pitch)))
    elif s >= bend:
        spot = V((0, -.04, -s))
    else:
        spot = V((0, bend * math.cos(pitch), bend * math.sin(pitch))).lerp(V((0, -.04, -bend)), t)
    n = V((0, -math.sin(pitch), math.cos(pitch))).lerp(V((0, -1, 0)), t).normalized()
    return spot, n, a


def bougainvillea(seed, lumps, strands, flowers, leaves, size, eyes=4, wall=False):
    """`lumps` are (x, s, radius, height): cushions along the way of `climb`. `strands`
    are (x, s, length, sway): loose ones that hang free."""
    p, rng = Part(), random.Random(seed)
    bodies = []
    for x, s, r, h in lumps:
        spot, n, _ = climb(s) if not wall else (V((0, 0, -s)), V((0, -1, 0)), 0)
        c = spot + V((x, 0, 0)) + n * h
        along = V((1, 0, 0)).cross(n)
        axes = (V((1, 0, 0)) * r * 1.12, along * r, n * r * .72)
        bodies.append((c, axes, n, r))
        lump(p, c, [a * .66 for a in axes], "bugan_in" if rng.random() < .6 else "hill_d", rng)
    ropes = []
    for x, s, long, sway in strands:
        spot, n, _ = climb(s) if not wall else (V((0, 0, -s)), V((0, -1, 0)), 0)
        a = spot + V((x, 0, 0)) + n * .10
        path = [a + V((sway * k * k + .03 * math.sin(k * 7 + x), -.05 - .05 * math.sin(k * 3 + x) if not wall else -.02 - .05 * k, -long * k)) for k in (0, .3, .65, 1)]
        rod(p, path, .011, "wood_dk", 3)
        ropes.append((path, long))

    def on_body():
        """A spot on the outside of the whole, and what looks away there."""
        c, axes, n, r = rng.choices(bodies, [b[3] ** 2 for b in bodies])[0]
        while True:
            q = V((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
            if q.z > -.35:
                break
        spot = c + axes[0] * q.x + axes[1] * q.y + axes[2] * q.z
        for other, more, _, _ in bodies:
            d = spot - other
            if other is not c and sum((d.dot(a) / a.length_squared) ** 2 for a in more) < .80:
                return None
        if wall and spot.y > -.02:
            return None
        way = (axes[0] * q.x / axes[0].length_squared + axes[1] * q.y / axes[1].length_squared + axes[2] * q.z / axes[2].length_squared).normalized()
        return spot, way

    def on_rope():
        path, long = rng.choices(ropes, [r[1] for r in ropes])[0]
        t = rng.random() ** .85
        k = min(2, int(t * 3))
        spot = path[k].lerp(path[k + 1], t * 3 - k)
        a = rng.uniform(0, math.tau)
        way = V((math.cos(a), math.sin(a) - .45, .15)).normalized()
        thick = .13 * (1 - .75 * t)
        spot = spot + way * thick
        if wall and spot.y > -.03:
            spot.y = -.03
        return spot, way

    share = sum(r[1] for r in ropes) * .30 / (sum(r[1] for r in ropes) * .30 + sum(b[3] ** 2 for b in bodies) * 4.2)
    taken, blooms = [], 0
    for tries in range(60000):
        if blooms >= flowers:
            break
        found = on_rope() if rng.random() < share else on_body()
        gap = size * (.98 if tries < 15000 else .80 if tries < 35000 else .64)
        if not found or any((found[0] - q).length < gap for q in taken):
            continue
        spot, way = found
        # Where the noise is low the plant shows its leaves, so that the flowers stand in bunches.
        patch = noise.noise(spot * 2.1 + V((seed, 0, 0)))
        if patch < -.40:
            continue
        way = (way + V((rng.uniform(-.45, .45), rng.uniform(-.45, .25), rng.uniform(-.25, .55)))).normalized()
        bright = .55 * way.z - .25 * way.y + .9 * noise.noise(spot * 1.3 + V((9, seed, 0))) + rng.uniform(-.22, .22)
        color = "bugan_lt" if bright > .34 else "bugan" if bright > -.16 else "bugan_dk"
        if rng.random() < .035:
            color = "flower_pink"
        flower(p, spot, way, size * rng.uniform(.82, 1.16), color, rng.uniform(0, math.tau), rng.uniform(.98, 1.16), "paint" if blooms % eyes == 0 else None)
        taken.append(spot)
        blooms += 1
    greens = 0
    # A few behind what hangs free: one passes below it, and sees its back.
    hanging = [b for b in bodies if b[2].y < -.9]
    for i in range(leaves // 6):
        c, axes, n, _ = hanging[i % len(hanging)]
        t = i * 2.39996
        way = (axes[0].normalized() * math.cos(t) + axes[1].normalized() * math.sin(t)) * .8 - n * .45
        spot = c + (axes[0] * math.cos(t) + axes[1] * math.sin(t)) * .25 - axes[2] * .72
        if not wall:
            leaf(p, spot, way, -n, size * 1.7, size * 1.1, ("hill_b", "bugan_dk", "leaf_dk")[i % 3], .18, .45, .05)
            greens += 1
    while greens < leaves:
        # Of a few spots the emptiest: leaves close the gaps between the bunches.
        found = [q for q in ((on_rope() if rng.random() < share * 1.3 else on_body()) for _ in range(14)) if q]
        if not found:
            continue
        spot, way = max(found, key=lambda q: min((q[0] - t).length for t in taken))
        taken.append(spot)
        t = rng.uniform(0, math.tau)
        _, a, b = basis(way)
        out = (a * math.cos(t) + b * math.sin(t)) * .8 + way * .55 - UP * .15
        long = size * rng.uniform(1.0, 1.45)
        leaf(p, spot - way * .02, out, way, long, long * .64, rng.choice(("hill_b", "hill_a", "leaf_dk", "hill_c", "leaf")), .18, .42, .12)
        greens += 1
    print("BLOOMS", blooms, "leaves", greens, flush=True)
    return p


def buganvilia_grande():
    """Heavy on the left, as in the picture, thinning out along the edge to the right."""
    lumps = [
        (-1.30, -1.55, .36, .20), (-.78, -1.62, .30, .18), (-1.42, -1.02, .38, .24), (-.86, -1.08, .40, .28), (-.30, -1.16, .32, .20),
        (-1.36, -.48, .38, .28), (-.80, -.52, .42, .32), (-.24, -.58, .38, .28), (.26, -.72, .28, .20), (.34, -.30, .32, .22), (.82, -.42, .28, .18), (1.24, -.30, .24, .16), (1.56, -.16, .19, .12),
        (-1.38, .02, .34, .14), (-.92, .04, .38, .20), (-.40, .02, .36, .18), (.10, -.02, .30, .14), (.58, .0, .27, .10), (1.00, -.02, .22, .08),
        (-1.26, .42, .30, .06), (-.80, .46, .30, .08), (-.36, .36, .26, .06), (.14, .30, .20, .04), (-1.16, .78, .24, .02), (-.78, .82, .20, .02), (.62, .28, .16, .02), (-1.18, 1.10, .16, .0),
    ]
    strands = [(-1.22, .84, .84, -.08), (-1.02, .72, .74, .12), (-.74, .80, .40, .06), (-.36, .50, .44, -.06), (.16, .36, .62, .06), (.24, .30, .40, .12), (.62, .24, .40, -.05), (1.00, .10, .34, .04), (-1.50, .10, .50, -.08), (1.52, -.08, .24, .08)]
    return bougainvillea(11, lumps, strands, 268, 215, .125, 5)


def buganvilia_chica():
    lumps = [(-.34, -.02, .24, .16), (.02, -.06, .27, .18), (.36, .00, .21, .13), (-.28, .30, .22, .12), (.10, .32, .20, .11), (-.12, .58, .15, .09)]
    strands = [(-.34, .42, .50, -.08), (-.06, .62, .52, .06), (.18, .42, .34, .10), (.44, .10, .36, .06)]
    return bougainvillea(5, lumps, strands, 92, 88, .112, 5, wall=True)


# -- pots -----------------------------------------------------------------------------------------
def pot(p, r, h, sides=8, color="clay", rim="tile_c", at=(0, 0, 0)):
    """Clay pot with a broad rim, and its earth."""
    p.lathe([(r * .66, 0), (r * .92, h * .74), (r * 1.04, h * .74), (r * 1.08, h), (r * .92, h), (r * .88, h * .88), (0, h * .88)], sides, at, color, colors=[color, "tile_d", rim, rim, "tile_d", "wood_dk"], caps=(False, False))


def frond(p, root, a, rise, long, fall, wide, n, colors, sway=0.0):
    """One arm of a fern: a rib that rises and falls over, with pairs of pointed
    leaflets that hang from it. `rise` and `fall` are angles in degrees."""
    out, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    c, rows = V(root), []
    for k in range(n + 1):
        t = k / n
        e = math.radians(rise - fall * t)
        way = out * math.cos(e) + UP * math.sin(e) + side * sway * t
        rows.append((c.copy(), way.normalized(), t))
        c = c + way * long / n
    for k in range(n):
        (q, way, t), (r, _, _) = rows[k], rows[k + 1]
        over = side.cross(way).normalized()
        over = over if over.z > 0 or abs(over.z) < .2 and over.dot(out) > 0 else -over
        w = wide * min(1, .50 + 2.2 * t) * (1 - t * t) ** .6 * (1.12 if k % 2 else .92)
        for s in (-1, 1):
            if k == n - 1:
                tip = r + way * w * .8
                half = q + side * s * w * .55 + way * w * .35 - over * w * .22
                points = [q, half, tip]
            else:
                # Broader at the rib than the step to the next one: blunt, and no gaps.
                points = [q, q + side * s * w + way * w * .42 - over * w * .40, r + (r - q) * .45]
            color = colors[(k + (s > 0)) % len(colors)]
            if (points[1] - points[0]).cross(points[2] - points[0]).dot(over) < 0:
                points.reverse()
            p.face(points, color)
            p.face([v - over * .0015 for v in reversed(points)], "hill_b")


FERN = ("hill_c", "hill_e", "leaf")


def fern(p, root, r, arms, long, rng, rise=(28, 78), fall=(60, 115), n=7, wide=.095, colors=FERN):
    for i in range(arms):
        k = (i + .5) / arms
        a = i * 2.39996 + rng.uniform(-.25, .25)
        lift = rise[1] + (rise[0] - rise[1]) * k
        spot = V(root) + V((math.cos(a), math.sin(a), 0)) * r * .55 * k
        tint = colors if rng.random() < .72 else colors[::-1]
        frond(p, spot, a, lift, long * rng.uniform(.84, 1.12) * (.74 + .26 * k), rng.uniform(*fall), wide * rng.uniform(.88, 1.10), n, tint, rng.uniform(-.25, .25))


def matera_helecho():
    p, rng = Part(), random.Random(3)
    pot(p, .155, .25)
    fern(p, (0, 0, .235), .155, 28, .485, rng, rise=(40, 86), fall=(95, 150), n=7, wide=.074)
    return p


def matera_geranio():
    """Broad pointed leaves that open like a crown, and red flowers over them."""
    p, rng = Part(), random.Random(8)
    pot(p, .195, .27)
    for i in range(46):
        k = (i + .5) / 46
        a = i * 2.39996 + rng.uniform(-.2, .2)
        rise = math.radians(74 - 66 * k + rng.uniform(-8, 8))
        out = V((math.cos(a), math.sin(a), 0))
        long = rng.uniform(.17, .23) * (1.0 + .28 * k)
        way = out * math.cos(rise) + UP * math.sin(rise)
        leaf(p, V((0, 0, .245 + .05 * (1 - k))) + out * .135 * k, way, UP + out * .2, long, long * .40, ("leaf", "hill_c", "lime", "hill_a", "leaf")[i % 5], .22, .55, .30)
    for i in range(9):
        a, k = i * 2.39996 + .7, .125 * math.sqrt((i + .5) / 9)
        c = V((k * math.cos(a) * 1.25, k * math.sin(a) * 1.25, .48 + .07 * (1 - k / .13) + rng.uniform(-.015, .025)))
        rod(p, [V((k * .5 * math.cos(a), k * .5 * math.sin(a), .27)), c], .006, "leaf_dk", 3)
        color = ("flower_red", "canvas_red", "flower_red", "flower_pink")[i % 4]
        way = (c - V((0, 0, .30))).normalized()
        for j in range(4):
            t = math.tau * j / 4 + i
            _, e, f = basis(way)
            leaf(p, c, (e * math.cos(t) + f * math.sin(t)) * .9 + way * .55, way, .062, .058, color, .2, .5)
    return p


def helecho_colgante():
    """Hung by three cords from a beam; its origin is the hook."""
    p, rng = Part(), random.Random(14)
    top, z = V((0, 0, 0)), -.70
    p.lathe([(.082, z), (.135, z + .115), (.146, z + .115), (.146, z + .150), (.120, z + .150), (0, z + .135)], 7, color="clay", colors=["clay", "tile_d", "tile_c", "tile_d", "wood_dk"], caps=(True, False))
    for i in range(3):
        a = math.tau * i / 3 + .4
        rod(p, [top - UP * .05, V((.138 * math.cos(a), .138 * math.sin(a), z + .15))], .005, "cover_dk", 3)
    rod(p, [top + UP * .01, top - UP * .06], .010, "iron", 4)
    fern(p, (0, 0, z + .14), .13, 27, .535, rng, rise=(26, 78), fall=(100, 155), n=7, wide=.076)
    return p


def jardinera():
    """Window box; the origin is the middle of its back, at its bottom."""
    p, rng = Part(), random.Random(21)
    w, d, h = 1.10, .20, .17
    for x in (-w / 2 + .012, w / 2 - .012):
        p.box((.024, d, h), (x, -d / 2, h / 2), "wood_dk")
    p.box((w - .048, .022, h * .46), (0, -d + .011, h * .23), "wood")
    p.box((w - .048, .022, h * .46), (0, -d + .011, h * .75), "wood_lt")
    p.box((w - .048, .018, h), (0, -.009, h / 2), "wood_dk")
    p.box((w - .060, d - .042, .10), (0, -d / 2, .055), "wood_dk")
    for i in range(7):
        x = -w / 2 + w * (i + .5) / 7
        for j in range(16):
            a, k = j * 2.39996 + i, (j + .5) / 16
            rise = math.radians(78 - 74 * k + rng.uniform(-10, 10))
            out = V((math.cos(a), math.sin(a) * (.8 if math.sin(a) < 0 else .28) - .10, 0))
            long = rng.uniform(.125, .175) * (1.1 if i % 2 else .95)
            leaf(p, V((x + .03 * math.cos(a), -d / 2 + .02 * math.sin(a), h * .80)), out * math.cos(rise) + UP * math.sin(rise), UP, long, long * .52, ("hill_c", "leaf", "hill_a", "lime")[(j + i) % 4], .2, .52, .22)
    for i in range(22):
        x = -w / 2 + .05 + (w - .10) * (i + .5) / 22 + rng.uniform(-.015, .015)
        c = V((x, -d / 2 - rng.uniform(-.03, .085), h + rng.uniform(.070, .165)))
        color = (("flower_red", "canvas_red"), ("bugan_lt", "bugan"), ("yellow_lt", "amber"))[(i // 3) % 3][i % 2]
        way = V((rng.uniform(-.3, .3), -.55, .8)).normalized()
        flower(p, c, way, .056, color, i, 1.15)
    return p


# -- grass and leaves -----------------------------------------------------------------------------
def blade(p, root, a, rise, long, wide, bend, twist, colors):
    """Narrow blade in two pieces: a stiff foot and a tip that bends out by `bend` degrees.
    It turns its broad side outwards, so that a tuft reads the same from everywhere."""
    out = V((math.cos(a), math.sin(a), 0))
    side = V((-math.sin(a + twist), math.cos(a + twist), 0))
    e, g = math.radians(rise), math.radians(rise - bend)
    knee = V(root) + (out * math.cos(e) + UP * math.sin(e)) * long * .56
    tip = knee + (out * math.cos(g) + UP * math.sin(g)) * long * .44
    foot, broad = side * wide * .34, side * wide / 2
    under = (knee - V(root)).cross(side).normalized() * .0015
    for points, color in (((root - foot, root + foot, knee + broad, knee - broad), colors[0]), ((knee - broad, knee + broad, tip), colors[1])):
        p.face(points, color)
        p.face([q + under for q in reversed(points)], color)


def grass(seed, tall, blades, spread, along=1.0):
    """A clump of narrow blades out of one joint: upright in the middle, leaning outside,
    dark at the foot. None lies down, or it reads as one big leaf."""
    p, rng = Part(), random.Random(seed)
    for i in range(blades):
        k = (i + .5) / blades
        a = i * 2.39996 + rng.uniform(-.5, .5)
        root = V((math.cos(a) * spread * k ** .5 * along, math.sin(a) * spread * k ** .5, -.012))
        long = tall * (1.05 - .28 * k) * rng.choice((1, .92, .74, .60) if i else (1,)) * rng.uniform(.94, 1.04)
        bend = rng.uniform(34, 62) if i % 3 == 1 else rng.uniform(4, 20)
        colors = ("hoja_dk", "hoja") if i % 6 == 4 else (("hill_b", "leaf"), ("hill_c", "lime"), ("leaf_dk", "hill_e"))[i % 3]
        blade(p, root, a, 88 - 24 * k + rng.uniform(-4, 4), long, max(.015, tall * .054) * rng.uniform(.85, 1.1), bend, rng.uniform(-.7, .7), colors)
    return p


def mata_pasto_a():
    return grass(1, .37, 14, .060)


def mata_pasto_b():
    return grass(2, .255, 12, .050)


def mata_pasto_c():
    """Low and long, for a kerb."""
    return grass(3, .185, 15, .050, 3.4)


def fallen(seed, count, tones):
    p, rng = Part(), random.Random(seed)
    for i in range(count):
        r, a = .42 * math.sqrt((i + .4) / count), i * 2.39996 + rng.uniform(-.5, .5)
        t = rng.uniform(0, math.tau)
        long = rng.uniform(.085, .135)
        # Open below: they lie on the ground.
        way, side = V((math.cos(t), math.sin(t), 0)), V((-math.sin(t), math.cos(t), 0))
        q = V((r * math.cos(a), r * math.sin(a), .006))
        l, m, tip = q + way * long * .45 + side * long * .28 + UP * rng.uniform(-.003, .002), q + way * long * .45 - side * long * .28 + UP * rng.uniform(-.003, .002), q + way * long + UP * rng.uniform(-.002, .010)
        rib = q + way * long * .5 + UP * .013
        p.face([q, m, rib], tones[i % len(tones)])
        p.face([m, tip, rib], tones[i % len(tones)])
        p.face([tip, l, rib], tones[i % len(tones)])
        p.face([l, q, rib], tones[i % len(tones)])
    return p


def hojas_a():
    return fallen(4, 10, ("hoja", "yellow_dk", "leaf", "adobe", "hoja_dk"))


def hojas_b():
    return fallen(9, 7, ("adobe_dk", "hoja", "leaf_dk", "yellow_dk"))


# -- street tree --------------------------------------------------------------------------------------
def arbol_plaza():
    """Street tree: a trunk that goes on to the top, thin arms that leave it one above the
    other, and big pointed leaves in clusters along the outer half of each."""
    p, rng = Part(), random.Random(17)
    ring = lambda n: [(math.cos(math.tau * k / n), math.sin(math.tau * k / n)) for k in range(n)]
    trunk = [V((0, 0, -.05)), V((.02, 0, .30)), V((.08, .03, 1.1)), V((.02, .06, 2.0)), V((-.05, .02, 2.75)), V((.06, -.06, 3.6)), V((-.04, .05, 4.5)), V((.08, .0, 5.35))]
    p.sweep(ring(7), trunk, "trunk", up=(0, 1, 0), scale=[.25, .160, .128, .112, .098, .070, .044, .014])
    twigs = []

    def height(z):
        for a, b in zip(trunk, trunk[1:]):
            if a.z <= z <= b.z:
                return a.lerp(b, (z - a.z) / (b.z - a.z))
        return trunk[-1]

    def twig(q, d, long, hang=.08):
        end = q + d * long - UP * hang
        mid = q.lerp(end, .5)
        p.sweep(ring(3), [q, end], "trunk", up=d.cross(UP), scale=[.015, .004], caps=(False, False))
        twigs.append((q, mid, end, d))

    # Azimuth, how far out, height of the end, where it leaves the trunk, first twig.
    arms = ((-92, 4.0, 4.25, 2.50), (-18, 3.5, 4.55, 2.78), (56, 3.3, 4.75, 3.02), (128, 3.3, 4.45, 2.62), (198, 3.6, 4.65, 2.90),
            (-54, 2.4, 5.20, 3.45), (22, 2.2, 5.40, 3.75), (94, 2.3, 5.30, 3.55), (163, 2.3, 5.35, 3.85), (236, 2.5, 5.15, 3.35))
    for i, (a, far, high, low) in enumerate(arms):
        a = math.radians(a)
        out, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        root = height(low)
        bend = rng.choice((-1, 1)) * rng.uniform(.18, .34)
        # Out first and up along the way, with a wave in it; the end is nearly level.
        at = lambda t: root + out * far * t + side * bend * math.sin(t * 5.2) + UP * ((high - root.z) * (1 - (1 - t) ** 1.55) + .09 * math.sin(t * 7 + i))
        spots = [at(t) for t in (0, .20, .45, .72, 1)]
        thick = .060 if far > 3 else .042
        p.sweep(ring(4), spots, "trunk", up=(spots[-1] - spots[0]).cross(UP), scale=[thick, thick * .80, thick * .60, thick * .38, .008])
        steps = (.38, .50, .61, .71, .81, .90) if far > 3 else (.36, .54, .70, .85)
        for j, t in enumerate(steps):
            s = -1 if (i + j) % 2 else 1
            twig(at(t), (out * .60 + side * s * rng.uniform(.75, 1.05) + UP * rng.uniform(.05, .45)).normalized(), rng.uniform(.62, .92) * (1.15 - .35 * t) * (1 if far > 3 else .92))
        twig(at(.97), (out + UP * .05).normalized(), .34)
    for j in range(13):                                     # the middle of the crown, up to its top
        a = j * 2.39996 + .5
        twig(height(3.55 + .15 * j), V((math.cos(a), math.sin(a), .25 + .035 * j)).normalized(), 1.02 - .035 * j)
    for i, (q, mid, end, d) in enumerate(twigs):
        each = 16
        _, e, f = basis(d)
        for j in range(each):
            # Two clusters: one halfway, the larger one at the end.
            t = (.46 + rng.uniform(-.12, .12)) if j < 6 else 1 - .34 * rng.random() ** 1.5
            spot = q.lerp(mid, t * 2) if t < .5 else mid.lerp(end, t * 2 - 1)
            a = j * 2.39996 + i
            around = e * math.cos(a) + f * math.sin(a)
            way = (d * (.25 + .60 * t) + V((around.x, around.y, around.z * .55)) * .95 - UP * rng.uniform(.10, .75)).normalized()
            long = rng.uniform(.34, .49)
            lit = (spot.z - 4.4) * .24 + (spot.xy.length - 2) * .10 + rng.uniform(-.32, .32) + .22 * around.z
            leaf(p, spot + around * .03, way, UP + V((rng.uniform(-.8, .8), rng.uniform(-.8, .8), 0)), long, long * .54, "lime" if lit > .36 and j % 2 == 0 else "hoja" if lit > -.10 else "hoja_dk" if lit > -.42 else "leaf_dk", .20, .46, .08)
    return p


# -- flag ----------------------------------------------------------------------------------------------
def flag(tones, torn=False):
    """Tied by its upper edge to a rail; the origin is the middle of that edge."""
    p, rng = Part(), random.Random(6)
    w, h, nx = 1.20, .95, 12
    rows = [0, .25, .5, .75, 1]
    edge = [rng.uniform(.02, .20) if k % 2 else rng.uniform(-.03, .05) for k in range(nx + 1)]

    def at(i, j):
        u, v = i / nx - .5, rows[j]
        # Folds start at the ties and get deeper on their way down.
        fold = math.sin(u * 15.5 + .6 + v * .5) * (.016 + .052 * v) + math.sin(u * 6.3 + 1.2) * .030 * v
        sag = .018 * (1 - v) * math.sin(math.pi * (u + .5) * 4) ** 2
        x, z = u * w * (1 - .05 * v) + .03 * v * math.sin(u * 9), -v * h - sag
        if torn:
            z += edge[i] * h if j == 4 else 0
            if u > .22:                                     # this corner has come loose
                drop = (u - .22) / .28
                z -= .30 * drop ** 1.5 * (1 - .45 * v)
                x -= .16 * drop * (1 - v)
        return V((x, -.055 - fold - .03 * v, z - .015))
    bands = (tones[0], tones[0], tones[1], tones[2])
    holes = {(3, 2), (8, 3), (9, 3)} if torn else ()
    for j in range(4):
        for i in range(nx):
            if (i, j) in holes:
                continue
            a, b, c, d = at(i, j + 1), at(i + 1, j + 1), at(i + 1, j), at(i, j)
            for tri in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                n = (tri[1] - tri[0]).cross(tri[2] - tri[0]).normalized()
                p.face(tri, bands[j])
                p.face([q - n * .003 for q in reversed(tri)], bands[j])
    for k in (0, .25, .5, .75) if torn else (0, .25, .5, .75, 1):
        x = (k - .5) * w * .97
        p.lathe([(.016, -.030), (.016, .055)], 4, (x, -.052, 0), "canvas")
    return p


def bandera():
    return flag(("yellow_lt", "bus_blue_dk", "red_light"))


def bandera_rota():
    return flag(("arepa", "wall_blue_dk", "wall_terra_dk"), True)


# -- menu board ------------------------------------------------------------------------------------------
# Hand lettering on a cell 4 wide: capitals 6 tall, small letters 4.
_O = [(2, 0), (.6, .6), (0, 2), (.6, 3.5), (2, 4), (3.2, 3.4), (3.7, 2), (3.2, .6), (2, 0)]
CHALK = {
    "P": (3.6, [[(0, -.1), (.1, 6)], [(-.4, 5.8), (2.2, 6.1), (3.5, 5), (3.1, 3.5), (.2, 2.8)]]),
    "A": (4.2, [[(0, 0), (2.1, 6.2), (4.1, -.1)], [(.8, 2.1), (3.5, 2.2)]]),
    "T": (4.2, [[(0, 5.9), (4.2, 6.1)], [(2.1, 6), (2, 0)]]),
    "N": (4.0, [[(0, 0), (.1, 6), (3.9, .1), (4, 6.1)]]),
    "a": (3.4, [[(3.1, 3.5), (1.6, 4), (.3, 3), (0, 1.5), (.8, .1), (2.2, .4), (3.1, 1.8)], [(3.2, 4), (3.1, 1), (3.7, 0)]]),
    "e": (3.4, [[(.2, 2.1), (3.2, 2.4), (2.8, 3.7), (1.5, 4), (.2, 2.9), (.1, 1.2), (1.3, 0), (3.3, .6)]]),
    "h": (3.2, [[(0, 0), (.1, 6.2)], [(.1, 2.6), (1.5, 4), (2.9, 3.2), (3.1, 0)]]),
    "i": (.4, [[(.1, 4), (.2, 0)], [(.1, 5.4), (.2, 5.9)]]),
    "n": (3.2, [[(0, 4), (.1, 0)], [(.1, 2.5), (1.5, 4), (2.9, 3.2), (3.1, 0)]]),
    "o": (3.7, [_O]),
    "p": (3.4, [[(0, 4), (.1, -2)], [(.1, 3), (1.6, 4), (3.2, 3.1), (3.2, 1.1), (1.7, 0), (.1, .9)]]),
    "r": (2.4, [[(0, 4), (.1, 0)], [(.1, 2.4), (1.1, 3.7), (2.5, 3.9)]]),
    "s": (2.8, [[(2.6, 3.6), (1.2, 4), (.2, 3.2), (.9, 2.2), (2.4, 1.6), (2.6, .6), (1.4, 0), (0, .5)]]),
    "t": (2.4, [[(1.1, 5.4), (1.1, .8), (1.9, 0), (2.6, .3)], [(0, 3.9), (2.5, 4)]]),
    "y": (3.2, [[(0, 4), (.4, 1.6), (1.6, 1), (3, 2)], [(3.1, 4), (2.9, -.6), (1.6, -2), (.2, -1.4)]]),
    " ": (1.6, []),
}


def chalk(p, words, unit, m, color, weight=.62, lift=.005, gap=1.35):
    """Writes on the plane of `m`, centred; strokes of one letter cross 0.4 mm apart."""
    wide = sum(CHALK[c][0] + gap for c in words) - gap
    x = -wide / 2
    for c in words:
        advance, strokes = CHALK[c]
        for i, stroke in enumerate(strokes):
            for quad in kit._stroke(stroke, weight / 2):
                p.face([m @ V(((q.x + x) * unit, q.y * unit, lift + i * .0004)) for q in quad], color)
        x += advance + gap


def strokes(p, lines, m, wide, color, lift=.005):
    for i, line in enumerate(lines):
        for quad in kit._stroke(line, wide / 2):
            p.face([m @ V((q.x, q.y, lift + i * .0004)) for q in quad], color)


BOARD_W, BOARD_H = .62, 1.02


def leaf_board(p, m, words):
    """One half of the board in (u, v, n) from the middle of its foot; its slate looks to +n."""
    q = Part()
    w, h, t = BOARD_W, BOARD_H, .034
    for s in (-1, 1):
        q.box((.058, h, t), (s * (w / 2 - .029), h / 2, 0), "wood_lt", .006)
    for v, tall in ((h - .032, .064), (.155, .056)):
        q.box((w - .116, tall, t - .004), (0, v, 0), "wood", .005)
    q.box((w - .096, h - .235, .012), (0, .565, 0), "iron")
    if words:
        words(q)
    p.add(q, m)


def menu(q, color="paint"):
    m = lambda u, v: Matrix.Translation((u, v, .006))
    chalk(q, "Pan", .0165, m(-.05, .800), color)
    chalk(q, "Arepas", .0152, m(.0, .635), color)
    chalk(q, "Tinto", .0165, m(-.02, .480), color)
    # A small cup of black coffee, steaming.
    c = m(.045, .245)
    strokes(q, [
        [(-.085, .100), (-.078, .045), (-.045, .015), (.035, .015), (.068, .045), (.075, .100), (-.085, .100)],
        [(.074, .088), (.112, .088), (.118, .060), (.095, .040), (.070, .044)],
        [(-.105, -.004), (.100, -.004)],
        [(-.040, .118), (-.052, .138), (-.034, .156), (-.044, .178)], [(.000, .118), (-.012, .138), (.006, .156), (-.004, .182)], [(.040, .118), (.028, .138), (.046, .156), (.036, .174)],
    ], c, .0095, color)


def tablero_menu():
    """Folding board on the pavement; its feet stand 46 cm apart."""
    p = Part()
    lean = math.radians(13)
    y = BOARD_H * math.sin(lean) + .012
    for s in (1, -1):
        m = Matrix.Translation((0, -s * y, .003)) @ turn(0 if s > 0 else 180) @ frame((0, 0, 0), (1, 0, 0), (0, math.sin(lean), math.cos(lean)))
        leaf_board(p, m, menu if s > 0 else None)
    top = BOARD_H * math.cos(lean)
    for x in (-.20, .20):
        p.box((.070, .050, .016), (x, 0, top + .006), "iron_lt", .003)
    for x in (-.285, .285):
        rod(p, [(x, -.150, .37), (x, 0, .34), (x, .150, .37)], .004, "steel_dk", 3)
    return p


def tablero_caido():
    """Fallen on its back, one half slipped under the other. What it offered is half wiped
    off, and somebody wrote over it."""
    p = Part()

    def words(q):
        menu(q, "zocalo_grey")
        m = Matrix.Translation((0, .55, .007)) @ turn(14)
        chalk(q, "No hay", .0172, m @ Matrix.Translation((0, -.04, 0)), "canvas_red", 1.05, .0085)
        strokes(q, [[(-.215, -.092), (.205, -.080)]], m, .017, "canvas_red", .0085)
    low = Matrix.Translation((.045, -.47, .020)) @ turn(-5) @ frame((0, 0, 0), (-1, 0, 0), (0, 1, 0))
    leaf_board(p, low, None)
    high = Matrix.Translation((0, -.50, .062)) @ turn(4) @ frame((0, 0, 0), (1, 0, 0), (0, 1, .055))
    leaf_board(p, high, words)
    for x in (-.20, .20):
        p.box((.070, .030, .050), (x - .035, .535, .085), "iron_lt", .003)
    return p


# -- bakery shelf -------------------------------------------------------------------------------------------
def bread(p, kind, at, rng, foot=False):
    s, q = rng.uniform(.94, 1.06), Part()
    spin = Matrix.Translation(at) @ turn(rng.uniform(0, 360))
    if kind == "mogolla":                     # round and dark, floured on top
        q.lathe([(.066 * s, 0), (.076 * s, .032), (.044 * s, .068), (0, .076)], 6, color="adobe", colors=["adobe_dk", "adobe", "arepa_dk"], caps=(foot, False))
    elif kind == "almojabana":                # flat cheese bread, brown at its foot
        q.lathe([(.066 * s, 0), (.078 * s, .024), (.048 * s, .050), (0, .055)], 6, color="arepa", colors=["wall_ochre", "arepa", "arepa"], caps=(foot, False))
    elif kind == "pandebono":                 # a ring
        q.loft([[V((r * s * math.cos(math.tau * j / 7), r * s * math.sin(math.tau * j / 7), z)) for j in range(7)] for r, z in ((.077, 0), (.052, .050), (.022, .010))], "yellow_lt", colors=lambda i, j: ("wall_ochre", "yellow_dk")[i], caps=(False, False))
    elif kind == "pan":                       # long loaf
        q.loft([[V((x, y * w, z * h)) for y, z in ((-1, 0), (-.8, .75), (0, 1), (.8, .75), (1, 0))] for x, w, h in ((-.155 * s, 0, 0), (-.080, .050, .072), (.080, .050, .072), (.155 * s, 0, 0))], "yellow_dk", colors=lambda i, j: ("yellow_dk", "wall_ochre", "arepa", "yellow_dk", "arepa_dk")[j], caps=(False, False))
        spin = Matrix.Translation(at) @ turn(90 + rng.uniform(-7, 7))
    else:                                     # calado: toasted slices in a row
        for k in range(3):
            q.box((.026, .110, .082), ((k - 1) * .058, 0, .042), "arepa" if k % 2 else "wall_ochre", turn=turn(18, "Y").to_3x3())
        spin = Matrix.Translation(at) @ turn(rng.uniform(-8, 8))
    p.add(q, spin)


def estante_pan():
    """Its back on y = 0, its foot on the floor."""
    p, rng = Part(), random.Random(31)
    w, d, h, t = 1.50, .35, 1.90, .030
    for s in (-1, 1):
        p.box((t, d, h), (s * (w - t) / 2, -d / 2, h / 2), "wood")
    p.box((w - 2 * t, .012, h - .09), (0, -.007, .10 + (h - .09) / 2 - .01), "wood_lt")
    p.box((w - 2 * t, d - .02, .10), (0, -d / 2, .05), "wood_dk")
    p.box((w + .05, d + .03, .045), (0, -d / 2 - .010, h + .0225), "wood_dk", .006)
    # What lies on every shelf from below up: kind, how many beside each other and behind, step.
    for z, kind, across, deep, step in ((.10, "calado", 5, 1, 0), (.45, "pan", 10, 1, 0), (.80, "mogolla", 7, 2, .150), (1.14, "pandebono", 7, 2, .150), (1.48, "almojabana", 7, 2, .150)):
        if z > .2:
            # Shelves tip a little, so that one sees the bread from the street.
            p.loft([[V((x, y, z + e - (.0 if y > -.2 else .060))) for y, e in ((-.014, 0), (-d + .010, 0), (-d + .010, .024), (-.014, .024))] for x in (-w / 2 + t, w / 2 - t)], "plank")
            p.box((w - 2 * t, .012, .056), (0, -d + .004, z - .030), "wood")
        inner = w - 2 * t - .04
        floor = lambda y: z + .024 - .060 * (-y - .014) / (d - .024) if z > .2 else z
        for i in range(across):
            for j in range(deep):
                if rng.random() < (.07 if deep > 1 else 0):
                    continue
                x, y = -inner / 2 + inner * (i + .5) / across + rng.uniform(-.006, .006), -.180 if deep == 1 else -.105 - step * j
                bread(p, kind, (x, y, floor(y) + .002), rng)
                if kind != "calado" and i < across - 1 and j == 0 and rng.random() < .32:      # a second layer
                    bread(p, kind, (x + inner / across / 2, y - (.0 if deep == 1 else .04), floor(y) + (.062 if kind != "almojabana" else .050)), rng, True)
    return p


# -- the city around the map -------------------------------------------------------------------------------------
def wall(p, a, b, z0, z1, color, rows=(), top=None):
    """Upright wall from a to b seen from the right of that way, cut into strips that never
    overlap. `rows` holds (z low, z high, [(share low, share high)], colour) from below up."""
    a, b = V((*a, 0)), V((*b, 0))

    def piece(u0, u1, v0, v1, tone):
        if u1 - u0 > 1e-4 and v1 - v0 > 1e-4:
            s, e = a.lerp(b, u0), a.lerp(b, u1)
            p.face([(s.x, s.y, v0), (e.x, e.y, v0), (e.x, e.y, v1), (s.x, s.y, v1)], tone)
    at = z0
    for low, high, holes, tone in rows:
        piece(0, 1, at, low, color)
        u = 0
        for k, (u0, u1) in enumerate(holes):
            piece(u, u0, low, high, color)
            piece(u0, u1, low, high, tone if isinstance(tone, str) else tone[k % len(tone)])
            u = u1
        piece(u, 1, low, high, color)
        at = high
    piece(0, 1, at, z1, color)


PANE, OPEN = "chrome_dk", "seat"       # a window far away shows the sky; a few stand open


def storeys(p, a, b, floors, first, high, color, n, sill, share=.42, tall=.42, edge=.05, top=None):
    """Upright wall with `n` small windows per floor over a pale line at their foot, which
    is what still tells the floors at 300 m."""
    rows = []
    for k in range(floors):
        v = first + k * high
        rows += [(v + high * .27, v + high * .36, [(0, 1)], sill), (v + high * .36, v + high * (.36 + tall), even(n, share, edge), [OPEN if (k * 5 + i * 3) % 11 == 0 else PANE for i in range(n)])]
    wall(p, a, b, 0, top, color, rows)


def ribbons(p, a, b, floors, first, high, color, sill, top, tall=.44, every=1):
    """The cheap side of a building: one band of glass per floor over its pale line."""
    rows = []
    for k in range(0, floors, every):
        v = first + k * high
        rows += [(v + high * .22, v + high * .32, [(0, 1)], sill), (v + high * .32, v + high * (.32 + tall), [(0, 1)], PANE)]
    wall(p, a, b, 0, top, color, rows)


def corners(x0, y0, x1, y1):
    """Its four walls: front, right, back, left, each to be seen from outside."""
    return ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))


def even(n, share, edge=.06):
    """Shares of a wall that `n` windows take."""
    step = (1 - 2 * edge) / n
    return [(edge + step * (i + .5 - share / 2), edge + step * (i + .5 + share / 2)) for i in range(n)]


def tiled(p, x0, y0, x1, y1, z, rise, along, folds, rng, eave=.45, color="wall_white"):
    """Two slopes of clay tiles and the gables under them. The slopes are folded towards
    the ridge, so that the rows of tiles show from afar, and even at the eaves, which
    leaves no gaps over what one sees of them from below."""
    tones = [rng.choice(("tile_a", "tile_a", "tile_c", "tile_b")) for _ in range(3)]
    if along == "x":
        long, half = x1 - x0, (y1 - y0) / 2
        place = lambda u, v, h: V((x0 - .06 + (long + .12) * u, (y0 + y1) / 2 + half * v, h))
    else:
        long, half = y1 - y0, (x1 - x0) / 2
        place = lambda u, v, h: V(((x0 + x1) / 2 - half * v, y0 - .06 + (long + .12) * u, h))
    out, low, top = 1 + eave / half, z + .12 - rise * eave / half, z + rise + .12
    for s in (-1, 1):
        for i in range(folds):
            a, b = i / folds, (i + 1) / folds
            ha, hb = (.22 if i % 2 else 0), (0 if i % 2 else .22)
            quad = [place(a, s * out, low), place(b, s * out, low), place(b, 0, top + hb), place(a, 0, top + ha)]
            p.face(quad if s < 0 else quad[::-1], tones[(i // 2 + (s > 0)) % 3] if rng.random() < .8 else "tile_d")
        w = [place(0, s * .98, z), place(1, s * .98, z), place(1, s * out, low), place(0, s * out, low)]
        p.face(w if s < 0 else w[::-1], "wood_dk")
    for u, s in ((.06 / (long + .12), 1), (1 - .06 / (long + .12), -1)):
        end = [place(u, 1, z), place(u, -1, z), place(u, -1, z + .12), place(u, 0, top), place(u, 1, z + .12)]
        p.face(end if s > 0 else end[::-1], color)


WALLS = (("wall_white", "zocalo_red"), ("wall_ochre", "zocalo_green"), ("wall_green", "zocalo_red"), ("wall_terra", "zocalo_grey"), ("wall_blue", "zocalo_blue"), ("wall_white_dk", "zocalo_green"), ("peach", "zocalo_red"))
SASH = ("green_wood", "wood_dk", "blue_wood_dk", "wood")


def tank(p, at, size=1.0, color="ink"):
    """The water tank of every roof."""
    r = .62 * size
    p.lathe([(r * .92, 0), (r, 1.05 * size), (r * .40, 1.36 * size)], 6, at, color, caps=(False, True))


def aerial(p, at, tall, spin=0.0):
    m = Matrix.Translation(at) @ turn(spin)
    rod(p, [m @ V((0, 0, 0)), m @ V((0, 0, tall))], .035, "iron_lt", 3)
    for z, w in ((tall - .2, .75),):
        rod(p, [m @ V((-w, 0, z)), m @ V((w, 0, z))], .030, "iron_lt", 3)


def crown(p, at, size, rng, tones=("hill_d", "hill_b", "hill_a")):
    """Tree crown of broad facets, darker below."""
    n, rings = 6, []
    for v, r in ((-.85, .45), (.05, 1.0), (.80, .50)):
        t = rng.uniform(0, 1)
        rings.append([V(at) + V((size * r * rng.uniform(.84, 1.12) * math.cos(math.tau * (k + t) / n), size * r * rng.uniform(.84, 1.12) * math.sin(math.tau * (k + t) / n), size * .80 * v)) for k in range(n)])
    p.loft([*rings, [V(at) + UP * size * .82] * n], tones[1], colors=lambda i, j: tones[min(i, 2) if i < 2 else 2], caps=(False, False))


def old_house(p, box, z, rise, along, look, rng, folds, windows=(1, 1, 1, 1), ground=0.0):
    """A house of the old quarter: painted walls, windows of the upper floor, roof."""
    x0, y0, x1, y1 = box
    color, base = WALLS[look % len(WALLS)]
    for (a, b), n in zip(corners(*box), windows):
        rows, n = [], min(n, round(math.dist(a, b) / 3.2))
        if n:
            tone = SASH[(look + n) % len(SASH)]
            if z > 4.4:
                rows.append((1.0, 2.3, even(n, .34), tone))
            rows.append((z - 1.75, z - .55, even(n, .30), tone))
        wall(p, a, b, ground, z, color, rows)
    tiled(p, x0, y0, x1, y1, z, rise, along, folds - 4, rng, color=color)


def techos_a():
    """Two rows of houses back to back, one of them higher than the rest."""
    p, rng = Part(), random.Random(41)
    old_house(p, (-15, -10, -7.6, -2.6), 5.4, 1.9, "x", 0, rng, 12, (3, 0, 0, 1))
    old_house(p, (-7.6, -9.6, -.8, -2.4), 4.0, 1.9, "x", 3, rng, 10, (2, 0, 0, 0))
    old_house(p, (-.8, -10, 7.0, -2.2), 6.3, 2.1, "x", 1, rng, 12, (3, 1, 0, 1))
    old_house(p, (7.0, -9.7, 15, -2.8), 4.6, 1.8, "x", 4, rng, 12, (3, 1, 0, 0))
    old_house(p, (-15, 2.6, -9.2, 10), 4.4, 1.6, "y", 2, rng, 10, (1, 0, 2, 1))
    old_house(p, (-7.0, 2.2, 1.6, 10), 6.8, 2.2, "x", 5, rng, 12, (2, 0, 3, 1))
    old_house(p, (3.4, 3.0, 9.0, 10), 5.0, 1.7, "y", 6, rng, 10, (1, 0, 2, 0))
    old_house(p, (9.0, 2.4, 15, 10), 5.9, 1.8, "y", 0, rng, 10, (1, 1, 2, 0))
    p.box((9.5, 2.5, 3.0), (-9.2, -.2, 1.5), "wall_white_dk")
    p.box((9, 3.6, 3.4), (4, .0, 1.7), "wall_ochre_dk")
    tank(p, (2.2, .2, 3.4), 1.1)
    tank(p, (6.2, -.4, 3.4), .95, "wall_blue_dk")
    p.box((.9, .7, 1.6), (4.6, -4.8, 8.6), "adobe")
    aerial(p, (-3.2, 6.1, 8.9), 2.4, 30)
    aerial(p, (11.4, -6.2, 6.3), 2.2, 75)
    crown(p, (-11.6, .6, 5.6), 2.7, rng)
    crown(p, (1.8, 1.6, 5.8), 2.1, rng, ("hill_d", "hill_a", "hill_c"))
    return p


def techos_b():
    """Low houses round a courtyard with a tree, a blind party wall behind them."""
    p, rng = Part(), random.Random(43)
    old_house(p, (-15, -10, -5.2, -3.2), 4.2, 1.8, "x", 1, rng, 14, (3, 0, 0, 1))
    old_house(p, (-5.2, -9.8, 3.8, -3.0), 5.9, 2.0, "x", 5, rng, 14, (3, 1, 0, 1))
    old_house(p, (3.8, -10, 9.2, 1.0), 4.4, 1.7, "y", 3, rng, 12, (1, 0, 0, 0))
    old_house(p, (9.2, -9.7, 15, .6), 5.3, 1.8, "y", 2, rng, 12, (1, 3, 0, 0))
    old_house(p, (-15, -3.2, -9.6, 10), 5.1, 1.7, "y", 4, rng, 14, (0, 1, 1, 3))
    old_house(p, (-9.6, 4.6, .4, 10), 4.5, 1.6, "x", 0, rng, 14, (2, 0, 3, 0))
    # A higher house with a flat roof and a bare party wall.
    for (a, b), n in zip(corners(1.6, 2.6, 8.4, 10), (2, 0, 2, 0)):
        wall(p, a, b, 0, 8.6, "brick" if not n else "wall_white_dk", [(v, v + 1.25, even(n, .36), PANE) for v in (3.8, 6.5)] if n else [])
    p.face([(1.6, 2.6, 8.6), (8.4, 2.6, 8.6), (8.4, 10, 8.6), (1.6, 10, 8.6)], "stone_dk")
    p.box((2.2, 2.4, 2.1), (3.2, 8.3, 9.6), "adobe_dk")
    tank(p, (6.4, 7.6, 8.6), 1.15)
    old_house(p, (8.4, 3.0, 15, 10), 4.7, 1.8, "x", 6, rng, 10, (0, 1, 2, 0))
    tank(p, (-1.4, 2.6, 3.2), 1.0, "wall_blue_dk")
    p.box((5, 3.4, 3.2), (-1.5, 2.6, 1.6), "wall_terra_dk")
    aerial(p, (4.6, 4.4, 8.6), 2.6, 10)
    crown(p, (-5.4, 1.0, 5.0), 3.1, rng)
    crown(p, (11.8, 1.8, 5.2), 1.9, rng, ("hill_d", "hill_a", "hill_c"))
    return p


def techos_c():
    """The old quarter where it climbs: every house a step above the one before it, and
    a white belfry that is nobody's in particular."""
    p, rng = Part(), random.Random(47)
    old_house(p, (-15, -10, -8.2, -2.8), 4.4, 1.8, "x", 6, rng, 10, (2, 0, 0, 1))
    old_house(p, (-8.2, -9.7, -1.0, -2.4), 5.6, 1.9, "x", 2, rng, 12, (3, 0, 0, 0))
    old_house(p, (-1.0, -10, 6.4, -2.6), 4.8, 1.8, "x", 0, rng, 12, (3, 0, 0, 0))
    old_house(p, (6.4, -9.8, 15, -2.6), 6.4, 2.1, "x", 3, rng, 14, (3, 2, 0, 1))
    old_house(p, (-15, -1.0, -6.6, 5.0), 7.0, 1.8, "x", 1, rng, 12, (3, 0, 0, 1))
    old_house(p, (-1.4, -.6, 6.8, 5.2), 7.6, 1.8, "x", 4, rng, 12, (3, 0, 0, 0))
    old_house(p, (6.8, .4, 15, 10), 7.9, 2.0, "x", 5, rng, 12, (2, 2, 0, 0))
    old_house(p, (-15, 5.0, -4.6, 10), 8.8, 1.5, "x", 3, rng, 12, (3, 0, 2, 1))
    # Belfry.
    x, y, s = -3.9, 2.4, 1.45
    for a, b in corners(x - s, y - s, x + s, y + s):
        wall(p, a, b, 0, 12.4, "wall_white", [(9.4, 11.6, [(.30, .70)], "inside")])
    p.box((3.4, 3.4, .35), (x, y, 12.55), "wall_white_dk")
    p.lathe([(2.05, 12.7), (0, 14.7)], 4, (x, y, 0), "tile_a", caps=(False, False))
    tank(p, (1.6, 7.0, 6.4), 1.05)
    p.box((7, 4.2, 6.4), (.6, 7.4, 3.2), "wall_white_dk")
    crown(p, (-7.4, 1.2, 5.4), 2.2, rng)
    crown(p, (4.4, 7.4, 8.0), 2.4, rng, ("hill_d", "hill_a", "hill_c"))
    return p


def block(p, box, floors, color, n, seen, sill, high=2.75, ground=3.1, roof="stone_dk"):
    """A plain building: rows of small windows on the side `seen`, blind walls to its
    neighbours, flat roof."""
    top = ground + floors * high + .7
    for i, (a, b) in enumerate(corners(*box)):
        if i == seen:
            storeys(p, a, b, floors, ground, high, color, n, sill, top=top)
        else:
            wall(p, a, b, 0, top, color)
    x0, y0, x1, y1 = box
    p.face([(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)], roof)
    return top


def manzana(seed, plan):
    """Popular blocks: every house another height, blind walls of brick to its neighbour,
    stairs, tanks and iron bars on the roof."""
    p, rng = Part(), random.Random(seed)
    for x0, y0, x1, y1, floors, color, n, extra in plan:
        front = y0 < 0
        roof = block(p, (x0, y0, x1, y1), floors, color, n, 0 if front else 2, "slab_b" if color in ("wall_white_dk", "curtain", "peach") else "curtain", roof=rng.choice(("stone_dk", "stone", "steel_dk")))
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        if "t" in extra:
            tank(p, (x1 - 1.3, y + 1.0, roof), 1.1, rng.choice(("ink", "wall_blue_dk")))
        if "s" in extra:
            p.box((2.4, 2.6, 2.3), (x0 + 1.5, y, roof + 1.15), color)
        if "z" in extra:                                    # half a storey more under a sheet of zinc
            p.box((x1 - x0 - .3, 3.4, 2.4), (x, y + 1.6, roof + 1.2), rng.choice(("adobe", "brick")))
            p.box((x1 - x0 + .5, 4.0, .16), (x, y + 1.6, roof + 2.5), "steel", turn=turn(5, "X").to_3x3())
        if "b" in extra:
            for k in range(2):
                rod(p, [(x0 + .5 + (x1 - x0 - 1) * k, y0 + .4, roof), (x0 + .5 + (x1 - x0 - 1) * k, y0 + .4, roof + 1.7)], .06, "iron", 3)
    return p


def manzana_ladrillo_a():
    return manzana(51, [
        (-15, -10, -9.4, -1, 3, "brick", 3, "b"), (-9.4, -9.6, -3.2, -1, 4, "wall_white_dk", 3, "s"), (-3.2, -10, 3.0, -1, 3, "adobe", 3, "z"), (3.0, -9.7, 8.4, -1, 5, "brick", 3, "t"), (8.4, -10, 15, -1, 3, "peach", 4, "sb"),
        (-15, -1, -8, 10, 4, "adobe_dk", 3, ""), (-8, -1, -1, 9.6, 3, "wall_green", 3, "z"), (-1, -1, 6.6, 10, 4, "brick", 3, "s"), (6.6, -1, 15, 9.7, 5, "wall_white_dk", 3, "t"),
    ])


def manzana_ladrillo_b():
    return manzana(53, [
        (-15, -10, -8.2, -.5, 5, "adobe", 3, "s"), (-8.2, -9.7, -2.6, -.5, 3, "brick", 3, "z"), (-2.6, -10, 4.2, -.5, 4, "brick", 3, "b"), (4.2, -9.6, 9.4, -.5, 2, "wall_ochre", 3, "t"), (9.4, -10, 15, -.5, 4, "curtain", 3, "s"),
        (-15, -.5, -7, 10, 3, "brick", 4, "t"), (-7, -.5, -.6, 9.6, 5, "wall_white_dk", 3, ""), (-.6, -.5, 7.4, 10, 3, "adobe_dk", 4, "z"), (7.4, -.5, 15, 9.7, 5, "brick", 3, "s"),
    ])


def tower(p, box, floors, color, n, sill, sides="wr-r", high=3.0, base=4.0, crownwork=2.4, share=.44):
    """Building of many floors. `sides` names what front, right, back and left show:
    w windows, r ribbons of glass, - nothing."""
    top = base + floors * high
    for (a, b), kind in zip(corners(*box), sides):
        if kind == "w":
            storeys(p, a, b, floors, base, high, color, n, sill, share, top=top + 1.1)
        elif kind == "r":
            ribbons(p, a, b, floors, base, high, color, sill, top + 1.1)
        else:
            wall(p, a, b, 0, top + 1.1, color)
    x0, y0, x1, y1 = box
    p.face([(x0, y0, top + 1.1), (x1, y0, top + 1.1), (x1, y1, top + 1.1), (x0, y1, top + 1.1)], "stone_dk")
    if crownwork:
        w, d = (x1 - x0) * .42, (y1 - y0) * .46
        p.box((w, d, crownwork), ((x0 + x1) / 2, (y0 + y1) / 2, top + 1.1 + crownwork / 2), color)
    return top


def edificio_a():
    """Eight floors of brick with rows of windows."""
    p = Part()
    tower(p, (-9, -6.5, 9, 6.5), 8, "brick", 8, "curtain", "wrrr")
    return p


def edificio_b():
    """Twelve floors of pale concrete, two bodies of different height."""
    p = Part()
    top = tower(p, (-8, -7, 4, 7), 12, "curtain", 5, "slab_b", "w--r")
    tower(p, (4, -5.5, 11, 5.5), 9, "stone_lt", 3, "wall_white_dk", "rr--", crownwork=0)
    tank(p, (-5.6, 3.6, top + 1.1), 1.8)
    return p


def edificio_c():
    """Sixteen floors: brick, with a core of concrete that rises over it."""
    p = Part()
    tower(p, (-7.5, -7.5, 7.5, 7.5), 16, "adobe_dk", 5, "curtain", "wr--")
    p.box((4.4, 3.2, 55), (0, 8.6, 27.5), "slab_b")
    return p


def edificio_d():
    """Twenty floors, narrow and pale."""
    p = Part()
    x, y, high = 6.5, 8.5, 2.85
    top = 62
    for (a, b), kind in zip(corners(-x, -y, x, y), "wr-r"):
        if kind == "w":
            storeys(p, a, b, 20, 4.2, high, "slab_c", 3, "stone", .56, top=top)
        elif kind == "r":
            ribbons(p, a, b, 20, 4.2, high, "slab_c", "stone", top, every=2)
        else:
            wall(p, a, b, 0, top, "slab_c")
    p.face([(-x, -y, top), (x, -y, top), (x, y, top), (-x, y, top)], "stone_dk")
    p.box((6, 7, 4.5), (0, 1, top + 1.6), "slab_b")
    aerial(p, (1.5, 2, top + 3.8), 6, 20)
    return p


# -- downtown ----------------------------------------------------------------------------------------------------
def ribbed(p, box, z0, z1, color, tone, n, share, belts=(), sides=(1, 1, 1, 1)):
    """Tower of upright ribs: strips of glass between them, broken only by its belts."""
    stops = [z0, *(v for belt in belts for v in belt), z1]
    for (a, b), seen in zip(corners(*box), sides):
        k = max(2, round(n * math.dist(a, b) / (box[2] - box[0])))
        rows = [(low + .01, high - .01, even(k, share, .015), tone) for low, high in zip(stops[::2], stops[1::2])] if seen else []
        wall(p, a, b, 0, z1 + 2, color, rows)
    x0, y0, x1, y1 = box
    p.face([(x0, y0, z1 + 2), (x1, y0, z1 + 2), (x1, y1, z1 + 2), (x0, y1, z1 + 2)], "stone_dk")


def torres_centro():
    """The towers of downtown as one sees them from La Candelaria, looking north: Avianca to
    the left and nearest, Bacatá with its two bodies, Colpatria behind, the brick fans of
    the Torres del Parque to the right. Real heights; 340 m from side to side."""
    p, rng = Part(), random.Random(61)
    # Avianca, 161 m: dark, fine pale lines, two belts of machines.
    x, y = -118, -40
    ribbed(p, (x - 19, y - 9.6, x + 19, y + 9.6), 9, 153, "stone", "seat_dk", 9, .74, ((52, 58), (100, 106)))
    p.box((39.4, 21, 4), (x, y, 157), "slab_c")
    for z in (55, 103):
        p.box((38.8, 20, 5.4), (x, y, z), "iron_lt")
    rod(p, [(x, y, 158), (x, y, 182)], .9, "steel_dk", 3)
    # Bacatá: two slabs that lean on each other, 216 and 167 m, a white net over blue glass.
    x, y = -14, 10
    for x0, x1, y0, y1, high in ((-17, 4, -12, 12, 216), (4, 24, -9, 15, 167)):
        box = (x + x0, y + y0, x + x1, y + y1)
        for a, b in corners(*box):
            wall(p, a, b, 0, high, "bus_grey", [(6 + (high - 12) * k / 6, 6 + (high - 12) * (k + .90) / 6, even(2, .84, .02), "wall_blue_dk" if k % 3 else "blue_wood_dk") for k in range(6)] if b[1] <= a[1] or a[0] == b[0] else [])
        p.face([(box[0], box[1], high), (box[2], box[1], high), (box[2], box[3], high), (box[0], box[3], high)], "stone_dk")
    p.box((13, 14, 9), (x - 6.5, y, 219), "bus_grey")
    # Colpatria, 196 m: white ribs from the street to the top, its crown set back in steps.
    x, y = 66, 70
    ribbed(p, (x - 15, y - 15, x + 15, y + 15), 10, 178, "wall_white_dk", "seat_dk", 8, .52)
    p.box((25, 25, 8), (x, y, 183), "wall_white_dk")
    p.box((17, 17, 9), (x, y, 191), "bus_grey")
    rod(p, [(x + 3, y, 195), (x + 3, y, 222)], .9, "steel_dk", 3)
    # Torres del Parque: brick, curved, stepping down like a stair.
    for cx, cy, spin, high in ((128, 96, 20, 104), (152, 84, -8, 86), (174, 100, -34, 66)):
        m = Matrix.Translation((cx, cy, 0)) @ turn(spin)
        steps = 5
        for k in range(steps):
            a0, a1 = math.radians(200 + 130 * k / steps), math.radians(200 + 130 * (k + 1) / steps)
            tall = high * (1 - .15 * k)
            outer = [m @ V((20 * math.cos(a), 20 * math.sin(a) + 12, 0)) for a in (a0, a1)]
            inner = [m @ V((9 * math.cos(a), 9 * math.sin(a) + 12, 0)) for a in (a0, a1)]
            ring = [outer[0], outer[1], inner[1], inner[0]]
            for i in (0, 1, 3):
                a, b = ring[i], ring[(i + 1) % 4]
                wall(p, a.xy, b.xy, 0, tall, "brick" if (k + i) % 2 else "tile_d" if i else "brick", [(tall * j / 3 + 4, tall * (j + 1) / 3 - 3, [(.24, .76)], "seat_dk") for j in range(3)] if i == 0 else [])
            p.face([(q.x, q.y, tall) for q in ring], "adobe_dk")
    # Those without a name between them.
    for x, y, w, d, floors, color in ((-160, 20, 24, 16, 14, "curtain"), (-74, 26, 26, 18, 22, "slab_c"), (-56, -38, 22, 16, 13, "brick"), (28, -30, 24, 16, 18, "adobe"), (24, 84, 26, 18, 26, "stone_lt"), (104, 10, 26, 18, 17, "wall_white_dk"), (-100, 70, 28, 18, 24, "stone_lt")):
        # Two floors as one, which at 700 m is all that can be told apart.
        rows = math.ceil(floors / 2)
        tower(p, (x - w / 2, y - d / 2, x + w / 2, y + d / 2), rows, color, 0, "curtain" if color in ("brick", "adobe") else "stone", "r---", high=floors * 3 / rows, crownwork=3)
    return p


# -- mountains -----------------------------------------------------------------------------------------------------
class Range:
    """A stretch of the mountains that takes over from Monserrate at one of its ends.
    `side` is 1 towards +X. Its first metres run inside Monserrate, which hides the seam."""

    def __init__(self, side, line, seed):
        self.side, self.line, self.seed = side, line, seed

    def crest(self, u):
        for (a, h), (b, k) in zip(self.line, self.line[1:]):
            if a <= u <= b:
                return h + (k - h) * (u - a) / (b - a)
        return self.line[-1][1]

    def height(self, u, t):
        """At `u` metres from the middle of Monserrate, with t from the foot to the ridge."""
        q = V((u * .0125 + self.seed, t * .60, 0))
        spur = 1 - 2.3 * abs(noise.noise(q)) - .8 * abs(noise.noise(V((u * .031 + self.seed, t * 1.2, 2))))
        rough = noise.noise(V((u * .040, t * 7, 5 + self.seed)))
        swell = math.sin(math.pi * min(1, t * 1.02)) ** 1.15 if t < 1 else 0
        own = max(0, self.crest(u) * t ** .94 + 32 * spur * swell + 7 * rough * swell)
        if u < 470:
            other = monserrate.height(self.side * min(u, 450), t)
            k = max(0, min(1, (u - 392) / 50))
            own = max(own, other + 2.5) * k + (other - 7) * (1 - k)
        return max(0, own)

    def spot(self, u, t):
        """The mountains bend a little towards the city as they go."""
        bend = max(0, u - 450)
        return self.side * u, -monserrate.DEEP * (1 - t) - bend * bend * .000105


def mountains(side, line, seed, nx, ny, trees, clear=()):
    p, rng = Part(), random.Random(seed)
    r = Range(side, line, seed)
    u0, u1 = line[0][0], line[-1][0]
    grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            k = i / nx
            u = u0 + (u1 - u0) * k ** 1.12                    # smaller facets beside Monserrate
            wobble = 0 if j in (0, ny) or i in (0, nx) else 1
            u += rng.uniform(-4.5, 4.5) * wobble
            t = min(1, max(0, j / ny + rng.uniform(-.018, .018) * wobble))
            x, y = r.spot(u, t)
            row.append(p.bm.verts.new((x, y, r.height(u, t) - (4 if j == 0 else 0))))
        grid.append(row)
    back = [p.bm.verts.new((v.co.x, v.co.y + 90, -4)) for v in grid[-1]]

    def tri(points, color=None):
        f = p.bm.faces.new(points if side > 0 else points[::-1])
        f.normal_update()
        at, slope = f.calc_center_median(), f.normal.z
        if not color:                                            # as monserrate.hill paints it
            patch = noise.noise(V((at.x * .022, at.y * .03, 1.7)))
            if slope < .70 and patch > -.02 and at.z > 60:
                color = "rock" if rng.random() < .55 else "rock_dk"
            elif patch > .26:
                color = "hill_e" if rng.random() < .5 else "hill_c"
            elif patch < -.22:
                color = "hill_d"
            else:
                color = rng.choice(["hill_a", "hill_a", "hill_b", "hill_c"])
        p.paint([f], color)
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            for q in (((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d))):
                tri(q)
    for i in range(nx):
        tri((grid[-1][i], grid[-1][i + 1], back[i + 1]), "hill_d")
        tri((grid[-1][i], back[i + 1], back[i]), "hill_d")
    count = 0
    while count < trees:
        u, t = rng.uniform(455, u1 - 30), rng.uniform(.10, .93) ** .9
        if any(abs(u - c) < 45 and t > .82 for c in clear):
            continue
        x, y = r.spot(u, t)
        size, tone = rng.uniform(9, 16), rng.choice(("hill_b", "hill_d", "hill_a"))
        p.lathe([(size * .42, 0), (size * .46, size * .42), (0, size * .98)], 5, (x, y, r.height(u, t) - 2.5), tone, phase=rng.random(), colors=["hill_d", tone], caps=(False, False))
        count += 1
    return p, r


GUADALUPE = 790                  # metres from the middle of Monserrate


def shrine(p, at):
    """Guadalupe: a small white chapel with the Virgin over it, her arms open. Wider than it
    is, so that one still tells it from the city."""
    white, m = "plate", Matrix.Translation(at)
    q = Part()
    q.box((40, 20, 12), (0, 0, -3), "wall_white_dk", taper=(.95, .90))
    q.box((26, 12, 9), (-3, 0, 7.5), white)
    for s in (-1, 1):
        roof = [V((-17, s * 7, 11.6)), V((11, s * 7, 11.6)), V((11, 0, 16)), V((-17, 0, 16))]
        q.face(roof if s < 0 else roof[::-1], "tile_a")
    for x, s in ((-16, 1), (10, -1)):
        gable = [V((x, 6, 12)), V((x, -6, 12)), V((x, 0, 16))]
        q.face(gable if s > 0 else gable[::-1], white)
    for x in (-11, -3, 5):
        q.box((2.4, .8, 4.4), (x, -6.2, 6.6), "inside")
    # Pedestal, robe, arms and head.
    q.box((9, 9, 15), (13, 0, 10.5), white, taper=(.8, .8))
    q.lathe([(3.4, 18), (2.9, 25), (1.7, 31), (2.5, 35), (1.1, 37.4)], 6, (13, 0, 0), white, caps=(False, True))
    q.lathe([(0, 37), (1.6, 38.4), (1.5, 40.2), (0, 41.6)], 6, (13, 0, 0), white, caps=(False, False))
    for s in (-1, 1):
        q.loft([[V((13 + s * a, b, c)) for b, c in ((-w, z - w), (w, z - w), (w, z + w), (-w, z + w))] for a, z, w in ((1.2, 33.6, 1.3), (5.0, 32.2, 1.2), (9.2, 33.0, .7))], white)
    p.add(q, m)


def cerros_sur():
    line = [(380, 96), (450, 101), (540, 126), (620, 152), (700, 184), (755, 203), (825, 204), (880, 188), (960, 156), (1060, 142), (1150, 150), (1250, 122), (1380, 104), (1520, 88), (1680, 58), (1800, 30)]
    p, r = mountains(1, line, 21, 66, 14, 54, clear=(GUADALUPE,))
    x, y = r.spot(GUADALUPE, 1)
    shrine(p, (x, y - 9, r.height(GUADALUPE, 1) + 3))
    return p


def cerros_norte():
    line = [(380, 108), (450, 107), (530, 136), (620, 158), (720, 150), (820, 172), (930, 160), (1040, 128), (1150, 138), (1270, 116), (1400, 92), (1540, 96), (1680, 62), (1800, 34)]
    return mountains(-1, line, 33, 66, 14, 66)[0]


# -- files --------------------------------------------------------------------------------------------------------
# Rows of plaza.glb: depth, gap, names.
ROWS = (
    (0, .5, ("buganvilia_grande", "buganvilia_chica", "helecho_colgante", "jardinera", "bandera", "bandera_rota")),
    (-3, .5, ("matera_geranio", "matera_helecho", "mata_pasto_a", "mata_pasto_b", "mata_pasto_c", "hojas_a", "hojas_b", "tablero_menu", "tablero_caido", "estante_pan")),
    (6, 0, ("arbol_plaza",)),
    (40, 6, ("techos_a", "techos_b", "techos_c", "manzana_ladrillo_a", "manzana_ladrillo_b")),
    (90, 8, ("edificio_a", "edificio_b", "edificio_c", "edificio_d")),
    (320, 0, ("torres_centro",)),
)
RANGES = ("cerros_sur", "cerros_norte")
BUDGET = dict(buganvilia_grande=5000, buganvilia_chica=1800, matera_geranio=700, matera_helecho=900, helecho_colgante=900, jardinera=900, mata_pasto_a=90, mata_pasto_b=90, mata_pasto_c=90, hojas_a=40, hojas_b=40,
              arbol_plaza=6000, bandera=260, bandera_rota=260, tablero_menu=1200, tablero_caido=1200, estante_pan=2200, techos_a=900, techos_b=900, techos_c=900, manzana_ladrillo_a=900, manzana_ladrillo_b=900,
              edificio_a=600, edificio_b=600, edificio_c=600, edificio_d=600, torres_centro=2500, cerros_sur=3000, cerros_norte=3000)
NAMES = tuple(n for _, _, names in ROWS for n in names) + RANGES


def build(wanted=NAMES):
    made = {}
    for depth, gap, names in ROWS:
        row = [globals()[n]().finish(n) for n in names if n in wanted]
        x = -(sum(o.dimensions.x for o in row) + gap * (len(row) - 1)) / 2
        for o in row:
            o.location = (x - min(c[0] for c in o.bound_box), depth, 0)
            x += o.dimensions.x + gap
            made[o.name] = o
    for n in RANGES:
        if n in wanted:
            made[n] = globals()[n]().finish(n)
            made[n].location = (0, 1120, 0)
    return made


def report(made):
    over = []
    for name, obj in made.items():
        where, obj.location = obj.location.copy(), (0, 0, 0)
        tris, size, low = kit.stats([obj])
        obj.location = where
        print("STATS %-20s %5d of %5d  %s  low %s" % (name, tris, BUDGET[name], size, low), flush=True)
        if tris > BUDGET[name]:
            over.append(name)
    print("OVER", over, flush=True)


def save(made):
    kit.save_blend("plaza")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in made.values():
        obj.select_set(True)
    path = os.path.join(kit.MODELS, "plaza.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False)
    print("EXPORT", path, os.path.getsize(path), flush=True)


def begin():
    kit.reset()
    for old, (name, value) in zip(SPARE, TONES.items()):
        kit.PALETTE[name] = value
        if old in kit.NAMES:
            kit.NAMES[kit.NAMES.index(old)] = name
    lucia.colours()                         # the materials, without rewriting the shared palette


if __name__ == "__main__":
    begin()
    made = build()
    report(made)
    save(made)
