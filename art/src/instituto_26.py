"""What one sees of the institute from Calle 26, after the photos in the reference sheet: the
clock of flowers, the flag, the wall with the name, the black fence on its brick wall, the
gate with a roof like a wave, the trees of the avenue, and the neighbours on all sides.

Every piece has its origin on the ground, in its middle unless it says otherwise. Metres, Z
up, fronts towards -Y. What carries `far` in its description is only seen from a distance.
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
from ayuelos import SQUARE, Wall, bar
from kit import Part

V = Vector

# Colours of this place, compared with the photos. The palette is full, so they take the
# names of others that nothing in this level uses.
OWN = {"gum": "985A42", "bruise": "7B4636", "skin_lt": "B1775C", "knit_dk": "6A8E3B", "wool_blue": "5B7D35", "blue_wood_lt": "6B6B6E", "felt_lt": "7D7A76", "flesh": "4D6434", "flesh_dk": "384B2C", "felt": "4E4E53", "flower_pink": "B58D7B", "felt_band": "A67965", "bone": "8FA39A", "hair_lt": "CFDADC", "hair_grey": "A9B6BA"}
BRICK, BRICK_DK, BRICK_LT = "gum", "bruise", "skin_lt"
TURF, TURF_DK, ROAD, ROAD_LT, ROAD_DK, LEAF, LEAF_DK = "knit_dk", "wool_blue", "blue_wood_lt", "felt_lt", "felt", "flesh", "flesh_dk"
CEMENT, CEMENT_DK, PAVE, JOINT = "stone", "stone_dk", "cobble_c", "cobble_d"
PAVER, PAVER_DK, HAZE = "flower_pink", "felt_band", "bone"
PLASTER, PLASTER_DK = "hair_lt", "hair_grey"          # inside: cold, as under tubes


def colours():
    """Call it before the first material is made."""
    kit.PALETTE.update(OWN)


def bricks(front, u0, u1, v0, v1, seed=0, dense=1.0, stains=True, out=0.0, gaps=(), tones=(BRICK_DK, BRICK_DK, BRICK_LT)):
    """What makes a brick wall uneven: runs of courses that are lighter or darker, and the
    dirt that rain leaves under a ledge. The wall itself is there already."""
    rng, wide, high = random.Random(seed), u1 - u0, v1 - v0
    for _ in range(round(wide * high * .55 * dense)):
        long, tall = min(wide, rng.uniform(.5, 2.6)), rng.choice((.08, .08, .16, .24))
        if tall > high - .05:
            continue
        u, v = rng.uniform(u0, u1 - long), v0 + round(rng.uniform(0, high - tall) / .08) * .08
        tone = rng.choice(tones)
        if not any(a < u + long and u < b for a, b in gaps):
            front.panel(u, u + long, v, min(v1, v + tall), tone, out + .012)
    if stains:
        for _ in range(round(wide * .30 * dense)):
            u, w, d = rng.uniform(u0, u1 - .4), rng.uniform(.10, .34), min(high, rng.uniform(.25, .75))
            front.part.face([front.at(u + w * .3, v1 - d, out + .02), front.at(u + w * .7, v1 - d, out + .02), front.at(u + w, v1, out + .02), front.at(u, v1, out + .02)], tones[0])


def turned(part, points, way, color):
    """A face that looks towards `way`, whichever way round its points come."""
    normal = V((0, 0, 0))
    for p, q in zip(points, [*points[1:], points[0]]):
        normal += V(p).cross(V(q))
    return part.face(points if normal.dot(way) > 0 else points[::-1], color)


# -- trees -------------------------------------------------------------------------------------
def clump(part, c, r, high, color, rng, n=8, turn=0.0):
    rings = []
    for t, h in ((.42, -.55), (1.0, -.14), (.84, .36), (.34, .60)):
        rings.append([(c.x + r * t * rng.uniform(.86, 1.12) * math.cos(math.tau * i / n + turn), c.y + r * t * rng.uniform(.86, 1.12) * math.sin(math.tau * i / n + turn), c.z + high * h * rng.uniform(.88, 1.08)) for i in range(n)])
    part.loft(rings, color)


def ball(part, c, r, high, color, rng, n=7, turn=0.0):
    """One round mass of leaf: `r` wide and `high` tall from its middle."""
    rings = []
    for t, h in ((.46, -.84), (.94, -.40), (1.0, .12), (.78, .56), (.34, .86)):
        rings.append([(c.x + r * t * rng.uniform(.88, 1.10) * math.cos(math.tau * i / n + turn), c.y + r * t * rng.uniform(.88, 1.10) * math.sin(math.tau * i / n + turn), c.z + high * h * rng.uniform(.92, 1.06)) for i in range(n)])
    part.loft(rings, color)


def broad(seed=1, tall=11.0, limbs=5):
    """The common tree of the avenue, as in photos 6 and 9: a trunk that forks at two metres
    and a round, full crown that starts just over a man's head and is taller than wide."""
    part, rng = Part(), random.Random(seed)
    fork = V((rng.uniform(-.3, .3), rng.uniform(-.3, .3), tall * rng.uniform(.17, .22)))
    r = .020 * tall
    ring = lambda c, q, n=6: [(c.x + q * math.cos(math.tau * i / n), c.y + q * math.sin(math.tau * i / n), c.z) for i in range(n)]
    part.loft([ring(V((0, 0, 0)), r * 1.6), ring(V((0, 0, .35)), r * 1.1), ring(fork, r * .95)], "trunk", caps=(False, True))
    for k in range(limbs):                                                     # the lower round of the crown, each on its limb
        a = math.tau * k / limbs + rng.uniform(-.3, .3)
        far = tall * rng.uniform(.17, .24)
        end = V((far * math.cos(a), far * math.sin(a), tall * rng.uniform(.42, .53)))
        mid = fork.lerp(end, .5) + V((far * .16 * math.cos(a), far * .16 * math.sin(a), 0))
        part.sweep(SQUARE(1.0), [fork - V((0, 0, .1)), mid, end], "trunk", up=(math.sin(a), -math.cos(a), .01), scale=[r * .62, r * .45, r * .25], caps=(False, True))
        q = tall * rng.uniform(.135, .175)
        ball(part, end + V((0, 0, q * .25)), q, q * rng.uniform(.95, 1.15), (LEAF_DK, LEAF, "hill_d", LEAF_DK, LEAF, LEAF_DK)[(k + seed) % 6], rng, 7, a)
    turn = rng.uniform(0, math.tau)
    for k in range(3):                                                         # the full middle
        a, far, q = turn + math.tau * k / 3, tall * rng.uniform(.10, .15), tall * rng.uniform(.165, .20)
        ball(part, V((far * math.cos(a), far * math.sin(a), tall * rng.uniform(.64, .72))), q, q * 1.05, (LEAF, LEAF_DK, "hill_d")[(k + seed) % 3], rng, 7, a)
    q = tall * rng.uniform(.13, .16)                                           # and the top
    ball(part, V((rng.uniform(-.4, .4), rng.uniform(-.4, .4), tall - q * .95)), q, q, "hill_b" if seed % 2 else LEAF, rng, 7, turn)
    part.box((r * .8, r * .8, tall * .55), (fork.x, fork.y, tall * .45), "trunk")
    return part


def thin(seed=1, tall=16.0):
    """The tall ones behind the fence: a bare trunk, branches that go up close together, and
    small round masses of leaf along them through which one sees the sky."""
    part, rng = Part(), random.Random(seed)
    ring = lambda c, q, n=5: [(c.x + q * math.cos(math.tau * i / n), c.y + q * math.sin(math.tau * i / n), c.z) for i in range(n)]
    fork = V((rng.uniform(-.4, .4), rng.uniform(-.4, .4), tall * rng.uniform(.24, .32)))
    part.loft([ring(V((0, 0, 0)), .30), ring(V((0, 0, .5)), .20), ring(fork, .14)], CEMENT_DK, caps=(False, True))
    for k in range(5):
        a = math.tau * k / 5 + rng.uniform(-.4, .4)
        far = tall * rng.uniform(.07, .15)
        end = fork + V((far * math.cos(a), far * math.sin(a), tall * rng.uniform(.34, .58)))
        mid = fork.lerp(end, .5) + V((far * .22 * math.cos(a), far * .22 * math.sin(a), 0))
        part.sweep(SQUARE(1.0), [fork - V((0, 0, .1)), mid, end], CEMENT_DK, up=(math.sin(a), -math.cos(a), .01), scale=[.10, .06, .025], caps=(False, True))
        for j, t in enumerate((.50, .76, 1.0)):
            c = fork.lerp(end, t) + V((rng.uniform(-.7, .7), rng.uniform(-.7, .7), rng.uniform(-.3, .5)))
            q = tall * rng.uniform(.040, .068)
            ball(part, c, q, q * rng.uniform(1.15, 1.6), (LEAF, "hill_d", LEAF_DK, LEAF)[(k + j + seed) % 4], rng, 6, a)
    return part


def palm(seed=1, tall=2.2, long=2.6, count=15):
    """Feathered leaves that hang over: beside the clock, and low ones on the strip of lawn."""
    part, rng = Part(), random.Random(seed)
    if tall > .5:
        part.lathe([(.20, 0), (.13, .4), (.12, tall)], 7, color=CEMENT_DK, caps=(False, True))
    for k in range(count):
        a, lift = math.tau * k * .381 + rng.uniform(-.1, .1), .25 + 1.05 * (k / count)
        way, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        q = long * rng.uniform(.85, 1.1)
        path = [V((0, 0, tall)) + way * (q * t) + V((0, 0, q * (lift * t - (.55 + .5 * lift) * t * t))) for t in (0, .34, .68, 1.0)]
        wide = [.05, .30, .26, .03]
        for i in range(3):
            for s in (-1, 1):
                quad = [path[i], path[i + 1], path[i + 1] + side * (s * wide[i + 1]) - V((0, 0, .12)), path[i] + side * (s * wide[i]) - V((0, 0, .05))]
                turned(part, quad, V((0, 0, 1)), (LEAF, "hill_b", LEAF)[k % 3])
                turned(part, [p - V((0, 0, .01)) for p in quad], V((0, 0, -1)), LEAF_DK)
    return part


def hedge(long=6.0, tall=.9, wide=.9, seed=0, color=LEAF_DK):
    """Along +X from the origin."""
    part, rng, n = Part(), random.Random(seed), max(1, round(long / 1.1))
    for k in range(n):
        h, w = tall * rng.uniform(.86, 1.10), wide * rng.uniform(.88, 1.10)
        part.box((long / n + .10, w, h), (long * (k + .5) / n, rng.uniform(-.05, .05), h / 2), color if k % 3 else LEAF, .10)
    return part


# -- what stands before the building ------------------------------------------------------------
def clock(r=3.25, lean=21):
    """A heap of earth that leans towards the avenue, planted as the face of a clock."""
    part, rng, n = Part(), random.Random(12), 28
    a = math.radians(lean)
    up, out, c = V((0, math.cos(a), math.sin(a))), V((0, -math.sin(a), math.cos(a))), V((0, 0, r * math.sin(a) + .32))
    on = lambda q, t, o=0.0: c + V((1, 0, 0)) * (q * math.sin(t)) + up * (q * math.cos(t)) + out * o      # t goes like a clock's hand
    ts = [math.tau * k / n for k in range(n)]
    rim = [on(r * 1.10, t) for t in ts]
    foot = [V((1.62 * r * math.sin(t), (r * 1.55 if math.cos(t) > 0 else r * 1.16) * math.cos(t), 0)) for t in ts]
    for i in range(n):
        j = (i + 1) % n
        turned(part, [foot[j], foot[i], rim[i], rim[j]], (foot[i] + foot[j]) + V((0, 0, r)), TURF if i % 5 else TURF_DK)
    disc = lambda q0, q1, o, color: [turned(part, [on(q1, ts[i], o), on(q1, ts[(i + 1) % n], o), on(q0, ts[(i + 1) % n], o), on(q0, ts[i], o)] if q0 else [on(q1, ts[i], o), on(q1, ts[(i + 1) % n], o), c + out * o], out, color[i % len(color)]) for i in range(n)]
    disc(0, r * 1.10, 0, (TURF,))
    disc(0, r * .60, .03, ("leaf_dk", LEAF, "leaf_dk", "hill_b"))
    disc(r * .60, r * .70, .06, ("bus_grey", "plate"))
    disc(r * .70, r * .94, .04, ("leaf_dk", "hill_c", "leaf_dk", LEAF))
    for k in range(120):                                                       # flowers and pebbles
        q, t = r * math.sqrt(rng.uniform(.02, .86)), rng.uniform(0, math.tau)
        if abs(q / r - .65) > .07:
            p = on(q, t, .05)
            part.box((.16, .16, .10), p, rng.choice(("leaf", "hill_c", "leaf_dk", LEAF, "adobe", LEAF_DK, "zocalo_red")), turn=Matrix.Rotation(a, 3, "X"))
    for k in range(30):
        t = math.tau * (k + .5) / 30
        if min(t, math.tau - t) > .22:
            part.box((.62, .55, .50), on(r * 1.0, t, .16), (LEAF_DK, "hill_d", LEAF_DK)[k % 3], .14, turn=Matrix.Rotation(a, 3, "X") @ Matrix.Rotation(rng.uniform(0, 1), 3, "Z"))
    frame = lambda q, t, o: kit.frame(on(q, t, o), (1, 0, 0), up)
    kit.text(part, "XII", .78, frame(r * 1.02, 0, .16), "yellow", weight=1.7, gap=1.3)
    for k in range(1, 12):
        t = math.tau * k / 12
        part.box((.20, .52, .34), on(r * .98, t, .26), "yellow", .03, turn=Matrix.Rotation(a, 3, "X") @ Matrix.Rotation(-t, 3, "Z"))
    for t, long, wide in ((-.30, r * .80, .20), (-1.02, r * .60, .24)):         # it stopped at ten minutes to midnight, more or less
        tip, side = on(long, t, .22), (on(1, t + math.pi / 2, 0) - c)
        back = on(-r * .14, t, .22)
        turned(part, [back - side * wide, back + side * wide, on(long * .8, t, .22) + side * wide * .8, tip, on(long * .8, t, .22) - side * wide * .8], out, "orange")
        turned(part, [p - out * .06 for p in (back - side * (wide + .06), back + side * (wide + .06), on(long * .8, t, .22) + side * (wide * .8 + .06), tip, on(long * .8, t, .22) - side * (wide * .8 + .06))], out, "plank")
    return part


def flag(tall=22.0):
    """A black mast with the flag of Colombia, that hangs towards +X."""
    part = Part()
    part.lathe([(.55, 0), (.55, .35)], 8, color=CEMENT, caps=(False, True))
    part.lathe([(.16, .35), (.15, tall * .5), (.09, tall)], 7, color="iron")
    long, high, n = 4.4, 3.2, 6
    fold = lambda t: V((.10 + long * t * .66, .34 * math.sin(t * 8.2), -1.75 * t * t - .55 * t))
    for k in range(n):
        p, q = fold(k / n), fold((k + 1) / n)
        for v0, v1, color in ((0, .5, "yellow"), (.5, .75, "blue_wood_dk"), (.75, 1, "red_light")):
            z = tall - .5
            quad = [p + V((0, 0, z - high * v1)), q + V((0, 0, z - high * v1)), q + V((0, 0, z - high * v0)), p + V((0, 0, z - high * v0))]
            part.face(quad, color)
            part.face([w + V((0, .012, 0)) for w in quad[::-1]], color)
    return part


def name_wall(lines=("INSTITUTO DE", "SALUD PÚBLICA"), small="AL SERVICIO DE LA VIDA", wide=5.8, tall=3.0):
    """The cream wall behind the fence. Name and words are our own."""
    part = Part()
    part.box((wide, .45, tall), (0, 0, tall / 2), "wall_white_dk", .02)
    part.box((wide + .3, .75, .22), (0, 0, .11), CEMENT_DK, .02)
    front = Wall(part, (-wide / 2, -.225), (wide / 2, -.225))
    for k in range(4):
        front.slab(.1, wide - .1, .42 + .16 * k, .50 + .16 * k, CEMENT, .03)
    for k, line in enumerate(lines):
        front.words(line, wide / 2, tall - .62 - .62 * k, .40, "iron", .05, weight=1.3)
    front.words(small, wide / 2, tall - 1.72, .17, "iron_lt", .05, weight=1.2)
    return part


def fence(long, seed=0):
    """A low brick wall with a cap of brick, and black bars on it: along +X from the origin."""
    part, wall_, top = Part(), .52, 2.52                                       # measured in photo 4: 0.60 with its cap
    part.box((long, .26, wall_), (long / 2, 0, wall_ / 2), PAVER)
    part.box((long + .02, .36, .08), (long / 2, 0, wall_ + .04), BRICK_LT, .015)
    for a, b in (((0, -.13), (long, -.13)), ((long, .13), (0, .13))):
        bricks(Wall(part, a, b), 0, long, .06, wall_, seed + (a[0] > 0), .6, tones=(BRICK_LT, BRICK_LT, PAVER_DK))
    for z in (.88, 2.22):
        bar(part, (0, 0, z), (long, 0, z), .034, "iron")
    count = round(long / .20)
    for k in range(count):
        u = long * (k + .5) / count
        part.loft([[(u - .012, -.012, wall_), (u + .012, -.012, wall_), (u + .012, .012, wall_), (u - .012, .012, wall_)], [(u - .012, -.012, top), (u + .012, -.012, top), (u + .012, .012, top), (u - .012, .012, top)]], "iron", caps=(False, False))
    posts = max(1, round(long / 3.0))
    for k in range(posts + 1):
        part.box((.09, .09, top - wall_ + .10), (long * k / posts, 0, (top + wall_ + .10) / 2), "iron")
    return part


# -- the gate -------------------------------------------------------------------------------------
WAVE = [(-12.4, 3.62), (-9.6, 3.66), (-6.8, 3.86), (-4.6, 4.35), (-2.6, 5.15), (-.6, 6.05), (1.4, 6.75), (3.6, 7.18), (5.8, 7.24), (7.8, 6.95), (9.6, 6.42), (11.0, 5.90)]


def wave(deep=7.6, posts=(-12.0, -7.4, -3.2, 2.2, 10.4)):
    """The roof over the gate, of black steel with a blue sheet on top: along X it falls from
    the crest over the cars to the glass room beside them."""
    part, d = Part(), deep / 2
    tall = lambda x: next(h + (g - h) * (x - a) / (b - a) for (a, h), (b, g) in zip(WAVE, WAVE[1:]) if a <= x <= b + 1e-6)
    path = []
    for (a, h), (b, g) in zip(WAVE, WAVE[1:]):
        path += [(a + (b - a) * k / 2, h + (g - h) * k / 2) for k in range(2)]
    path.append(WAVE[-1])
    for (a, h), (b, g) in zip(path, path[1:]):
        part.face([(a, -d, h + .16), (b, -d, g + .16), (b, d, g + .16), (a, d, h + .16)], "wall_blue_dk")
        part.face([(a, d, h + .02), (b, d, g + .02), (b, -d, g + .02), (a, -d, h + .02)], "iron_lt")
        for y in (-d, -d / 3, d / 3, d):                                       # beams that follow the wave
            part.box((math.hypot(b - a, g - h) + .03, .12, .22), ((a + b) / 2, y, (h + g) / 2 + .02), "iron", turn=Matrix.Rotation(-math.atan2(g - h, b - a), 3, "Y"))
        part.box((.07, deep, .09), (a, 0, h - .05), "iron")
    for x in posts:
        for y in (-d + .5, d - .5):
            part.box((.18, .18, tall(x) - .05), (x, y, (tall(x) - .05) / 2), "iron")
    return part


def leaf(long=6.8, tall=2.4):
    """The black bar gate, along +X, that ran on a rail."""
    part = Part()
    for z in (.18, .95, 1.35, tall - .06):
        bar(part, (0, 0, z), (long, 0, z), .035, "iron")
    for k in range(round(long / .22) + 1):
        u = long * k / round(long / .22)
        bar(part, (u, 0, .16), (u, 0, tall - .06), .014 if k % 8 else .04, "iron")
    for u in (.8, long - .8):
        part.lathe([(.12, -.03), (.12, .03)], 8, (u, 0, .12), "steel_dk", "Y")
    return part


def glass_room(wide=9.4, deep=4.2, tall=2.95):
    """Where visitors showed their papers: dark frames, much glass, shut."""
    part, x, y = Part(), wide / 2, deep / 2
    part.box((wide, deep, .16), (0, 0, .08), CEMENT_DK)
    part.box((wide + .3, deep + .3, .18), (0, 0, tall), "iron")
    for a, b in (((-x, -y), (x, -y)), ((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y))):
        front = Wall(part, a, b)
        n = round(front.long / 1.2)
        for k in range(n):
            u0, u1 = front.long * k / n, front.long * (k + 1) / n
            front.panel(u0, u1, .16, .85, BRICK)
            front.panel(u0, u1, .85, 2.35, ("seat_dk", "glass", "seat_dk", "ink")[(k * 3 + int(a[0])) % 4])
            front.panel(u0, u1, 2.35, tall - .08, "wall_white_dk")
            front.slab(u0 - .03 if k else 0, u0 + .03, .16, tall - .08, "iron", .04)
        front.slab(0, front.long, .82, .90, "iron", .05)
        front.slab(0, front.long, 2.32, 2.40, "iron", .05)
    front = Wall(part, (-x, -y), (x, -y))
    front.slab(wide * .32, wide * .32 + 1.1, .16, 2.35, "iron_lt", .05)
    front.words("VISITANTES", wide * .66, 2.60, .26, "iron", .03, weight=1.4)
    return part


def flower_bed(long=12.0, wide=1.6, seed=3):
    """Along +X from the origin: a low hedge with yellow flowers before it."""
    part, rng = Part(), random.Random(seed)
    part.box((long, wide, .14), (long / 2, 0, .07), "adobe_dk", .03)
    for k in range(round(long / .8)):
        part.box((.86, .55, .46), (long * (k + .5) / round(long / .8), wide * .24, .30), LEAF_DK if k % 3 else LEAF, .08)
    for k in range(round(long * 7)):
        part.box((.17, .17, .13), (rng.uniform(.1, long - .1), rng.uniform(-wide * .45, -.02), .22), rng.choice(("yellow", "yellow", "yellow_lt", "orange", "hill_c")))
    return part


# -- in the street -------------------------------------------------------------------------------------
def round_sign(words="50", cross=False, tall=2.7):
    part = Part()
    part.lathe([(.035, 0), (.035, tall)], 6, color="chrome")
    n, z = 18, tall - .36
    for r, y, color in ((.36, -.045, "red_light"), (.27, -.050, "plate")):
        part.face([(r * math.cos(math.tau * k / n), y, z + r * math.sin(math.tau * k / n)) for k in range(n)], color)
    part.face([(.36 * math.cos(-math.tau * k / n), -.04, z + .36 * math.sin(-math.tau * k / n)) for k in range(n)], "steel_dk")
    if words:
        kit.text(part, words, .24, kit.frame((0, -.052, z), (1, 0, 0), (0, 0, 1)), "ink", weight=1.5)
    if cross:
        part.box((.60, .012, .06), (0, -.058, z), "red_light", turn=Matrix.Rotation(math.radians(45), 3, "Y"))
    return part


def mast(tall=8.6):
    """The grey masts of the avenue, thick at the foot and full of torn notices."""
    part = Part()
    part.lathe([(.17, 0), (.15, 1.2), (.09, tall)], 8, color=CEMENT)
    for k, (z, color) in enumerate(((1.05, "paper"), (1.45, "bus_grey"), (1.75, "paper"), (2.1, "wall_blue"))):
        part.box((.20, .02, .26), (.02 * (-1) ** k, -.155 + .008 * k, z), color, turn=Matrix.Rotation(math.radians(6 * (-1) ** k), 3, "Y"))
    part.sweep(SQUARE(.05), [(0, 0, tall - .25), (0, -.6, tall + .15), (0, -1.5, tall + .22)], CEMENT, up=(1, 0, 0))
    part.box((.30, .85, .13), (0, -1.75, tall + .20), "steel_dk", .03)
    part.box((.22, .66, .03), (0, -1.75, tall + .12), "lens")
    return part


def bollard():
    part = Part()
    part.lathe([(.10, 0), (.10, .82), (.05, .92)], 8, color=CEMENT_DK, caps=(False, True))
    part.lathe([(.105, .62), (.105, .72)], 8, color="iron_lt", caps=(False, False))
    return part


def umbrella(color="wall_blue", other="plate", tall=2.3):
    """A stall of the street, left as it was: a box with sweets under its umbrella."""
    part, n = Part(), 8
    part.lathe([(.025, 0), (.025, tall)], 6, color="steel_dk")
    for k in range(n):
        a, b = math.tau * k / n, math.tau * (k + 1) / n
        part.face([(1.25 * math.cos(a), 1.25 * math.sin(a), tall - .42), (1.25 * math.cos(b), 1.25 * math.sin(b), tall - .42), (0, 0, tall)], (color, other)[k % 2])
        part.face([(1.25 * math.cos(b), 1.25 * math.sin(b), tall - .43), (1.25 * math.cos(a), 1.25 * math.sin(a), tall - .43), (0, 0, tall - .03)], "seat_dk")
    part.box((1.0, .55, .75), (.1, -.45, .40), "card", .02)
    for k in range(6):
        part.box((.13, .16, .12), (-.28 + .15 * k, -.45, .83), ("red_light", "yellow", "wall_blue", "orange", "leaf", "plate")[k])
    return part


def hoops():
    """Two black hoops to lock a bicycle to, along X."""
    part = Part()
    for x in (-.55, .55):
        path = [(x - .36, 0, 0), (x - .36, 0, .52)] + [(x - .36 * math.cos(math.pi * k / 6), 0, .52 + .30 * math.sin(math.pi * k / 6)) for k in range(1, 6)] + [(x + .36, 0, .52), (x + .36, 0, 0)]
        part.sweep(SQUARE(.045), path, "iron", up=(0, 1, 0))
    return part


def stall(cloth="stone_lt", seed=0):
    """Far: a stall of the street under a cloth on four poles, with boxes on its table."""
    part, rng = Part(), random.Random(seed)
    for x in (-1.45, 1.45):
        for y, h in ((-1.05, 2.05), (1.05, 2.45)):
            bar(part, (x, y, 0), (x, y, h), .03, "steel_dk")
    ridge = lambda x: .22 * (1 - abs(x) / 1.7)
    xs = (-1.7, -.6, .6, 1.7)
    for a, b in zip(xs, xs[1:]):
        quad = [(a, -1.35, 2.0 + ridge(a)), (b, -1.35, 2.0 + ridge(b)), (b, 1.3, 2.5 + ridge(b)), (a, 1.3, 2.5 + ridge(a))]
        part.face(quad, cloth)
        part.face([(x, y, z - .02) for x, y, z in quad[::-1]], "stone_dk")
        part.face([(a, -1.35, 1.82 + ridge(a)), (b, -1.35, 1.82 + ridge(b)), (b, -1.35, 2.0 + ridge(b)), (a, -1.35, 2.0 + ridge(a))], cloth)
    part.box((2.7, .85, .80), (0, -.55, .42), rng.choice(("wall_blue_dk", "zocalo_red", "zocalo_green")))
    for k in range(11):
        part.box((.20, .24, rng.uniform(.10, .26)), (-1.2 + .24 * k, -.60 + .16 * (k % 2), .92), rng.choice(("red_light", "yellow", "orange", "leaf", "wall_blue", "plate", "card")))
    return part


# -- far: seen from the avenue --------------------------------------------------------------------------
def car(color="bus_grey"):
    part = Part()
    part.box((1.72, 4.1, .58), (0, 0, .60), color, .08)
    part.box((1.50, 2.1, .52), (0, .15, 1.12), "seat_dk", .05, taper=(.84, .76))
    part.box((1.22, 1.45, .04), (0, .15, 1.39), color)
    for x in (-.80, .80):
        for y in (-1.25, 1.25):
            part.lathe([(.31, -.10), (.31, .10)], 8, (x, y, .31), "rubber", "X")
    return part


def footbridge(span=80.0, tall=5.6):
    """Far: the grey steel bridge over the avenue, along Y from 0 to -span, with its ramp and
    its stairs on this side, towards +X."""
    part, w = Part(), 1.6
    def walk(a, b, yellow=False):
        a, b = V(a), V(b)
        way = (b - a)
        flat = V((way.x, way.y, 0)).normalized()
        side = V((-flat.y, flat.x, 0))
        for s in (-1, 1):
            p, q = a + side * (s * w), b + side * (s * w)
            part.face([p, q, q - V((0, 0, .75)), p - V((0, 0, .75))] if s < 0 else [q, p, p - V((0, 0, .75)), q - V((0, 0, .75))], "iron_lt")
            for h, color in ((.40, "steel_dk"), (.75, "steel_dk"), (1.10, "yellow_dk" if yellow else "steel")):
                bar(part, p + V((0, 0, h)), q + V((0, 0, h)), .045, color)
            n = max(1, round(way.length / 2.4))
            for k in range(n + 1):
                c = p.lerp(q, k / n)
                bar(part, c, c + V((0, 0, 1.1)), .04, "steel_dk")
        l, r = side * w, side * -w
        part.face([a + r, b + r, b + l, a + l], CEMENT)
        part.face([a + l - V((0, 0, .75)), b + l - V((0, 0, .75)), b + r - V((0, 0, .75)), a + r - V((0, 0, .75))], "iron")
    walk((0, 3, tall), (0, -span, tall))
    for y in (1.6, -21, -42, -62, -span + 1):
        part.box((.9, .9, tall - .7), (0, y, (tall - .7) / 2), "iron_lt")
        part.box((3.0, 1.0, .5), (0, y, tall - .95), "iron_lt")
    s_ = -1                                                                   # up the avenue: the photos show the square without it
    walk((s_ * 1.6, 1.4, tall), (s_ * 25, 1.4, tall * .52), True)                        # the ramp turns and comes back
    walk((s_ * 25, 4.8, tall * .52), (s_ * 3, 4.8, .2), True)
    walk((s_ * 23.4, 3.1, tall * .52), (s_ * 26.6, 3.1, tall * .52), True)
    for x in (9, 17, 25):
        part.box((.5, .5, tall * .60), (s_ * x, 1.4, tall * .30), CEMENT_DK)
    n = 15
    for k in range(n):                                                         # and the stairs go the other way
        z = tall * (n - k) / n
        part.box((.36, 2.2, .20), (1.9 + .36 * k, 1.4, z - .10), CEMENT)
    for y in (.3, 2.5):
        bar(part, (1.8, y, tall + .95), (1.8 + .36 * n, y, .95), .045, "yellow_dk")
        part.box((math.hypot(.36 * n, tall), .10, .34), (1.8 + .18 * n, y, tall / 2 - .15), "iron_lt", turn=Matrix.Rotation(math.atan2(tall, .36 * n), 3, "Y"))
    return part


def viaduct(long=120.0, wide=9.0, tall=6.4, ends=30.0):
    """Far: one of the two halves of Carrera 50 over the avenue, along Y, in its middle."""
    part, y = Part(), long / 2
    top = lambda v: tall * min(1, max(0, (y - abs(v)) / ends))
    n = 20
    for k in range(n):
        a, b = -y + long * k / n, -y + long * (k + 1) / n
        p, q = top(a), top(b)
        up = min(p, q) > tall - .1
        part.face([(-wide / 2, a, p), (wide / 2, a, p), (wide / 2, b, q), (-wide / 2, b, q)], ROAD)
        for s in (-1, 1):
            x = s * wide / 2
            under = lambda h: h - 1.3 if up else 0
            quad = [(x, a, under(p)), (x, b, under(q)), (x, b, q + .55), (x, a, p + .55)]
            part.face(quad if s > 0 else quad[::-1], CEMENT if up else TURF_DK)
            part.face([(x - s * .2, *v[1:]) for v in (quad[::-1] if s > 0 else quad)][:], CEMENT_DK)
            for h in (.85, 1.15):
                bar(part, (x, a, p + h), (x, b, q + h), .04, "bus_grey")
            part.box((.08, .08, .7), (x, a, p + .85), "bus_grey")
        if up:
            part.face([(-wide / 2, b, q - 1.3), (wide / 2, b, q - 1.3), (wide / 2, a, p - 1.3), (-wide / 2, a, p - 1.3)], CEMENT_DK)
            if k % 2:
                part.box((wide * .55, 1.1, tall - 1.2), (0, a, (tall - 1.2) / 2), CEMENT)
    return part


def pyramid(wide=34.0, deep=34.0, storeys=3):
    """Far: the building of the Gobernación across the avenue: brick with square windows, and
    over it a dark roof like a pyramid."""
    part, x, y, h = Part(), wide / 2, deep / 2, storeys * 3.6 + .8
    for a, b in (((-x, -y), (x, -y)), ((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y))):
        front = Wall(part, a, b)
        front.panel(0, front.long, 0, h, "tile_b")
        bricks(front, 0, front.long, 0, h, 5, .35, False)
        front.slab(0, front.long, h - .35, h, "tile_d", .12)
        n = round(front.long / 3.4)
        for s in range(storeys):
            for k in range(n):
                u = front.long * (k + .5) / n
                front.panel(u - .78, u + .78, 3.6 * s + 1.0, 3.6 * s + 2.75, "bus_grey", .03)
                front.panel(u - .66, u + .66, 3.6 * s + 1.1, 3.6 * s + 2.65, "seat_dk", .05)
    part.face([(-x, -y, h), (x, -y, h), (x, y, h), (-x, y, h)], "zocalo_grey")
    q, top = x * .74, h + 13.5
    ring = [(-q, -q), (q, -q), (q, q), (-q, q)]
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
        part.face([(a, b, h), (c, d, h), (0, 0, top)], "iron_lt")
        for t in (.2, .4, .6, .8):
            p, r = V((a, b, h)).lerp(V((0, 0, top)), t), V((c, d, h)).lerp(V((0, 0, top)), t)
            bar(part, p, r, .10, "seat")
        bar(part, (a, b, h), (0, 0, top), .16, "seat")
    part.box((2.4, 2.4, 1.4), (0, 0, top - 1.2), "glass_lt")
    return part


def offices(wide, deep, storeys, seed=1, color="tile_b", dark="tile_d", crown=True):
    """Far: the neighbour in orange brick: bands of brown windows between bands of brick, and
    a white storey on top."""
    part, x, y, rise = Part(), wide / 2, deep / 2, 3.3
    h = rise * storeys + .6
    rng = random.Random(seed)
    for a, b in (((-x, -y), (x, -y)), ((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y))):
        front = Wall(part, a, b)
        front.panel(0, front.long, 0, h, color)
        for s in range(storeys):
            last = crown and s == storeys - 1
            if last:
                front.slab(0, front.long, rise * s + .5, h, "wall_white", .10)
                for k in range(round(front.long / 2.2)):
                    u = front.long * (k + .5) / round(front.long / 2.2)
                    front.panel(u - .5, u + .5, rise * s + 1.5, rise * s + 2.6, "wood_dk", .12)
                continue
            front.panel(.8, front.long - .8, rise * s + 1.0, rise * s + 2.4, "wood_dk", .02)
            front.slab(0, front.long, rise * s + 2.75, rise * s + 3.0, "wall_white_dk", .10)
            for k in range(1, round(front.long / 2.6)):
                front.slab(2.6 * k - .10, 2.6 * k + .10, rise * s + .9, rise * s + 2.5, color, .06)
        for u in (0, front.long - 1.0):
            front.slab(u, u + 1.0, 0, h, dark if rng.random() < .5 else color, .14)
    part.face([(-x, -y, h), (x, -y, h), (x, y, h), (-x, y, h)], "bus_grey")
    part.box((wide * .2, deep * .4, 2.4), (wide * .1, 0, h + 1.2), color)
    return part


def curved(r=22.0, deep=10.0, storeys=3):
    """Far: the white building of the family institute, a quarter of a ring, hollow to -Y."""
    part, h, n = Part(), storeys * 3.4 + .8, 10
    at = lambda q, k: (q * math.cos(math.pi * (.12 + .76 * k / n)), q * math.sin(math.pi * (.12 + .76 * k / n)))
    for k in range(n):
        for q, flip in ((r, True), (r + deep, False)):
            a, b = at(q, k), at(q, k + 1)
            front = Wall(part, *((b, a) if flip else (a, b))) if False else Wall(part, *((a, b) if flip else (b, a)))
            front.panel(0, front.long, 0, h, "wall_white")
            for s in range(storeys):
                front.panel(.2, front.long - .2, 3.4 * s + 1.0, 3.4 * s + 2.5, "seat_dk", .04)
        part.face([(*at(r, k + 1), h), (*at(r, k), h), (*at(r + deep, k), h), (*at(r + deep, k + 1), h)], "bus_grey")
    return part


def pylon(words="REGISTRO", tall=7.5):
    """Far: the tall sign on the square at the left of photo 5: white, a red square at the
    top, its word from top to bottom, and colours at the foot."""
    part, wide = Part(), 1.15
    part.box((wide, .34, tall), (0, 0, tall / 2), "plate", .02)
    for s in (-1, 1):
        front = Wall(part, (-s * -wide / 2, s * .17), (s * -wide / 2, s * .17)) if s > 0 else Wall(part, (-wide / 2, -.17), (wide / 2, -.17))
        front.slab(.06, wide - .06, tall - .95, tall - .08, "zocalo_red", .03)
        front.slab(.38, wide - .38, tall - .76, tall - .28, "plate", .04)
        for k, (v0, v1, color) in enumerate(((.02, .55, "wall_blue"), (.55, 1.05, "yellow"), (1.05, 1.5, "leaf"), (1.5, 2.0, "orange"), (2.0, 2.5, "wall_green"))):
            front.slab(.02 + .10 * (k % 2), wide - .02 - .12 * ((k + 1) % 2), v0, v1, color, .03)
    kit.text(part, words, .52, kit.frame((0, -.19, tall * .60), (0, 0, 1), (-1, 0, 0)), "zocalo_red", weight=1.5)
    return part
