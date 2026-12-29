"""The buildings of El Centro as they stand today, after photos taken on the spot
(kept by the author): the palace, San Francisco, the bank, the tall tower, the
newspaper's house, the curved rows of the Jiménez, the black block and the courts on the
Décima, the brick wall of San Victorino.

Positions and sizes come from the city's cadastre, in the axes of the plan (x along the
calles to the east, z along the carreras to the south); heights from its storeys, checked
on the photos. What we shorten lies between these buildings. Signs, letters on roofs and
reliefs are our own.
"""
import math
import random

from mathutils import Matrix, Vector

import kit
from ayuelos import bar, rail, tiles
from centro import FIRST, HIGH, KERB, TRADE, Front, altarpiece, building, doorway, room, row, show_window, shut_shop
from kit import GLASS, GLOW, Part

V = Vector
DARK = ("seat_dk", "seat_dk", "seat_dk", "glass", "inside", "iron_lt", "seat_dk")


# -- what fronts are made of ---------------------------------------------------------------
def roof(p, outline, tall, color="zocalo_grey"):
    points = [(x, -z, tall) for x, z in outline]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) < 0:
        points.reverse()
    p.face(points, color)


def around(outline):
    """The sides of a house on the plan, each as (from, to) for whoever looks at it."""
    turn = sum(ax * bz - bx * az for (ax, az), (bx, bz) in zip(outline, outline[1:] + outline[:1]))
    points = outline if turn < 0 else outline[::-1]
    return list(zip(points, points[1:] + points[:1]))


def mass(p, outline, low, high, color, top="zocalo_grey", skip=()):
    """Plain walls and a roof. Gives back its walls by where they look, N, E, S, W."""
    walls = {}
    for a, b in around(outline):
        w = Front(p, a, b)
        name = "ENWS"[round(math.degrees(math.atan2(w.n.y, w.n.x)) / 90) % 4]
        if name in skip:
            continue
        w.panel(0, w.long, low, high, color)
        walls.setdefault(name, w)
    if top:
        roof(p, outline, high, top)
    return walls


def box(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def skin(w, u0, u1, v0, v1, cols, rows, pane, sill, post, part=.42, wide=.12, out=.22, beam=None, seed=1, odd=(), every=1, thick=.10):
    """A front of glass: on every storey a band of panels under one of glass, and posts
    from bottom to top."""
    rng, high = random.Random(seed), (v1 - v0) / rows
    w.panel(u0, u1, v0, v1, pane, .010)
    for r in range(rows):
        v = v0 + r * high
        w.panel(u0, u1, v, v + high * part, sill if isinstance(sill, str) else sill[r % len(sill)], .022)
        if beam:
            w.case(u0, u1, v - thick / 2, v + thick, 0, .10, beam)
    step = (u1 - u0) / cols
    if odd:
        for _ in range(cols * rows // 8):
            i, v = rng.randrange(cols), v0 + rng.randrange(rows) * high
            w.panel(u0 + step * i, u0 + step * (i + 1), v + high * part, v + high * .97, rng.choice(odd), .026)
    for i in range(0, cols + 1, every):
        u = min(max(u0 + step * i, u0 + wide / 2), u1 - wide / 2)
        w.case(u - wide / 2, u + wide / 2, v0, v1, 0, out, post)


def panes(w, u0, u1, v0, v1, cols, rows, wide, tall, up, frame, seed=1, border=.10, pairs=0.0, sill=None, odd=DARK):
    """Windows one by one: a frame and the dark in it; `pairs` puts two side by side."""
    rng, step, high = random.Random(seed), (u1 - u0) / cols, (v1 - v0) / rows
    for r in range(rows):
        v = v0 + r * high + up
        for i in range(cols):
            m = u0 + step * (i + .5)
            for c in ((m - pairs, m + pairs) if pairs else (m,)):
                if frame:
                    w.panel(c - wide / 2 - border, c + wide / 2 + border, v - border, v + tall + border, frame, .012)
                w.panel(c - wide / 2, c + wide / 2, v, v + tall, rng.choice(odd), .024)
            if sill:
                w.case(m - pairs - wide / 2 - .15, m + pairs + wide / 2 + .15, v - .2, v - .06, 0, .14, sill)


def round_head(w, u, v0, v1, half, color, out=.03, flat=.6):
    """An opening with a round head, as one face."""
    spring = v1 - half * flat
    points = [(u - half, v0), (u + half, v0), (u + half, spring)]
    points += [(u + half * math.cos(a), spring + half * flat * math.sin(a)) for a in (math.pi * k / 6 for k in range(1, 6))]
    points.append((u - half, spring))
    w.part.face([w.at(a, b, out) for a, b in points], color)


def ashlar(w, u0, u1, v0, v1, colors, seed, share=.32, tall=.42, out=.008, sizes=(.5, 1.3)):
    """Some blocks of a stone wall in another shade, in courses."""
    rng, rows = random.Random(seed), max(1, round((v1 - v0) / tall))
    for r in range(rows):
        v, u = v0 + (v1 - v0) * r / rows, u0 - rng.uniform(0, .6)
        while u < u1:
            long = rng.uniform(*sizes)
            if rng.random() < share and min(u + long, u1) - max(u, u0) > .15:
                w.panel(max(u, u0), min(u + long, u1), v + .02, v + (v1 - v0) / rows - .02, rng.choice(colors), out)
            u += long


def graffiti(w, u0, u1, v0, v1, seed, words=("SOMA", "CRUDO", "NEA", "ZAPE"), out=.035):
    """Fat letters sprayed on a wall: a dark edge and pale metal inside. The words are ours."""
    rng, u, k = random.Random(seed), u0 + .3, rng_start(seed, len(words))
    while True:
        word, (fill, edge) = words[k % len(words)], (("steel", "ink"), ("plate", "ink"), ("aguamarina", "ink"), ("steel", "blue_wood_dk"))[(k + seed) % 4]
        size = (v1 - v0) * rng.uniform(.62, .80)
        if u + len(word) * size * .86 > u1:
            return
        for c in word:
            lean = rng.uniform(-.16, .16)
            up, right = V((0, 0, 1)) * math.cos(lean) + w.u * math.sin(lean), w.u * math.cos(lean) - V((0, 0, 1)) * math.sin(lean)
            spot = w.at(u + size * .43, (v0 + v1) / 2 + rng.uniform(-.12, .12), 0)
            kit.text(w.part, c, size, kit.frame(spot + w.n * out, right, up), edge, weight=3.1)
            kit.text(w.part, c, size, kit.frame(spot + w.n * (out + .01), right, up), fill, weight=1.7)
            u += size * .86
        u += rng.uniform(.8, 3.2)
        k += 1


def rng_start(seed, count):
    return random.Random(seed * 7).randrange(count)


def grime(w, u0, u1, v0, v1, seed, color="cream_dk", every=2.2, out=.013):
    """What the rain has drawn on a wall: narrow dark streaks that hang from its ledges."""
    rng, u = random.Random(seed), u0 + rng_start(seed, 10) * .12
    while u < u1 - .3:
        top, wide = v1 - rng.choice((0, 0, .5, 1, 1.5)) * (v1 - v0) * .35, rng.uniform(.10, .34)
        low = max(v0, top - rng.uniform(.8, 4.2))
        w.part.face([w.at(u + wide * .3, low, out), w.at(u + wide * .7, low, out), w.at(u + wide, top, out), w.at(u, top, out)], color)
        u += every * rng.uniform(.3, 1.8)


DOWN = (("zocalo_grey", "iron_lt"), ("steel_dk", "zocalo_grey"), ("zocalo_grey", "iron_lt"), ("blue_wood_dk", "ink"), ("steel_dk", "iron_lt"), ("flesh_dk", "ink"), ("green_wood_dk", "ink"))


def shops(w, u0, u1, count, seed, black=False, top=FIRST):
    """Shut shops under a front, by their place along it: dark, dirty, painted over."""
    rng = random.Random(seed)
    w.panel(u0, u1, 0, top, "ink" if black else "zocalo_grey", .004)
    w.slab(u0, u1, 0, .32, "iron_lt" if black else "stone_dk", .05)
    for k, (words, color, ink) in enumerate(rng.sample(TRADE, count)):
        a, b = u0 + (u1 - u0) * k / count, u0 + (u1 - u0) * (k + 1) / count
        for c in (a, b - .16):
            w.slab(c, c + .16, 0, 2.9, "iron" if black else "stone_dk", .07)
        main, line = DOWN[rng.randrange(len(DOWN))]
        w.shutter(a + .28, b - .28, KERB, 2.55, .02, main, line)
        w.panel(a + .16, b - .16, 2.55, 2.75, "iron", .03)
        grime(w, a + .2, b - .2, .3, 2.5, seed * 5 + k, "wool_dk" if main != "zocalo_grey" else "joint", .8, .075)
        if rng.random() < .34 and b - a > 2.6:
            graffiti(w, a + .3, b - .3, .55, 1.7, seed + k, ("NEA", "ZAPE", "SOMA"), .07)
        if k % 5 == 4:                                                   # its sign is gone, only the board is left
            w.slab(a + .2, b - .2, 2.82, 3.35, "zocalo_grey", .14)
            continue
        low, high = 2.80, 2.80 + rng.choice((.5, .58, .66))
        c, d = a + .10 + rng.choice((0, .0, .35)), b - .10 - rng.choice((0, .0, .35))
        w.board(words, c, d, low, high, color, ink, .20)


# -- shops that are open ---------------------------------------------------------------------------
# Rooms behind the fronts: the ends of the wall they are on, the stretch of it that is theirs, the
# openings of that stretch (from, to, low, high over the floor), the room itself (x along the
# wall, z to the back) and its height, and what its sign says.
ROW = [(-30.0, 21.5), (-26.5, 18.0), (-18.0, 7.0), (-11.0, -2.0), (-5.0, -11.0)]    # the curve of the Jiménez, from the Décima up
GLASS_ROW = [(8.0, 16.5), (.5, 20.0), (-6.0, 26.5), (-11.5, 35.5), (-15.5, 46.5)]
CORNER = (37.3, 18.4, 87.8, 34.3)
ROOMS = {
    "libreria": dict(at=(ROW[1], ROW[2]), u=(3.5, 10.45), holes=[(4.1, 5.3, 0, 2.25), (5.6, 7.7, .55, 2.45), (7.95, 10.0, .55, 2.45)], room=(3.75, -6.6, 10.2, -.25), tall=3.25, sign=("LIBRERIA", "zocalo_green", "canvas"), door=("wood", "wood_dk")),
    "drogueria": dict(at=(ROW[2], ROW[3]), u=(1.05, 10.35), holes=[(4.0, 5.2, 0, 2.25), (6.0, 9.4, .6, 2.45)], room=(1.3, -8.7, 10.1, -.25), tall=3.3, sign=("DROGUERIA", "zocalo_green", "plate"), door=("plate", "zocalo_green")),
    "bolsos": dict(at=(GLASS_ROW[1], GLASS_ROW[2]), u=(3.1, 9.1), holes=[(3.75, 4.95, 0, 2.25), (6.55, 8.75, .55, 2.45)], room=(3.4, -5.6, 8.95, -.25), tall=3.1, sign=("BOLSOS", "orange", "plate"), door=("iron_lt", "iron")),
    "cafe": dict(at=((CORNER[2], CORNER[1]), (CORNER[0], CORNER[1])), u=(0, 10.82), holes=[(.8, 3.4, .55, 2.6), (4.35, 5.55, 0, 2.3), (5.8, 7.05, .55, 2.6), (7.95, 10.4, .55, 2.6)], room=(.25, -8.6, 10.6, -.25), tall=3.7, sign=("CAFE EL PARAGUAS", "wood_dk", "yellow_lt"), door=("wood", "wood_dk")),
    "cafe_lado": dict(at=((CORNER[2], CORNER[3]), (CORNER[2], CORNER[1])), u=(7.95, 15.9), holes=[(9.3, 10.5, 0, 2.3)], sign=("CAFE", "wood_dk", "yellow_lt"), door=("wood", "wood_dk")),
    "compraventa": dict(at=((CORNER[2], CORNER[1]), (CORNER[0], CORNER[1])), u=(21.64, 28.86), holes=[(22.4, 23.6, 0, 2.25), (23.85, 25.0, .7, 2.5), (26.0, 28.4, .7, 2.5)], room=(21.9, -6.6, 28.6, -.25), tall=3.2, sign=("COMPRAVENTA", "yellow", "ink"), door=("iron_lt", "iron")),
}


def theirs(ends):
    """The open shops of a wall, by its ends."""
    return sorted((r for r in ROOMS.values() if r["at"] == ends), key=lambda r: r["u"][0])


def openings(ends):
    return [(a, b, KERB + low, KERB + high) for r in theirs(ends) for a, b, low, high in r["holes"]]


def open_front(w, r, seed, frame="iron_lt", sign=(2.80, 3.48)):
    """The front of a shop that one can enter: door, windows with some boards, its sign."""
    for k, (a, b, low, high) in enumerate(r["holes"]):
        hole = (a, b, KERB + low, KERB + high)
        doorway(w, hole, frame) if low < .1 else show_window(w, hole, seed + k, frame, .4 if (k + seed) % 2 else 0)
    u0, u1 = r["u"]
    words, color, ink = r["sign"]
    w.board(words, u0 + .15, u1 - .15, *sign, color, ink, .22)


def ground_floor(w, ends, top, color, count, seed, black=False):
    """Everything below the first storey: open shops where there are rooms, shut ones between."""
    w.pierced(0, w.long, 0, top, openings(ends), color)
    at, each = 0, w.long / count
    for k, r in enumerate([*theirs(ends), None]):
        to = r["u"][0] if r else w.long
        if to - at > 1.7:
            shops(w, at, to, max(1, round((to - at) / each)), seed + 7 * k, black)
        if r:
            open_front(w, r, seed + k, "iron" if black else "iron_lt")
            at = r["u"][1]


def papers(w, u0, u1, v0, v1, count, seed, out=.075):
    """Bills pasted one over the other on shutters and walls, corners hanging."""
    rng = random.Random(seed)
    for k in range(count):
        u, v = rng.uniform(u0, u1), rng.uniform(v0, v1)
        a, h, d = *rng.choice(((.40, .56), (.56, .40), (.48, .68), (.30, .42))), out + .004 * k
        color, ink = rng.choice((("paper", "ink"), ("plate", "bus_red"), ("yellow", "ink"), ("canvas", "wall_blue_dk"), ("flower_pink", "ink"), ("plate", "wall_blue")))
        torn = rng.random() < .3
        q = [(u - a / 2, v), (u + a / 2, v + (h * .3 if torn else 0)), (u + a / 2, v + h), (u - a / 2, v + h)]
        w.part.face([w.at(x, y, d) for x, y in q], color)
        for n in range(3):
            y = v + h * (.78 - .17 * n)
            w.panel(u - a * .38, u + a * rng.uniform(.0, .38), y, y + h * (.09 if n else .13), ink, d + .002)


# -- the Palacio de San Francisco --------------------------------------------------------------
PALACE = (3.5, -92.0, 81.0, -30.0)
P_BASE, P_TOP = 4.3, 14.1


def palace_wall(p, a, b, bays, kind="wing", seed=1, crest=False):
    """Some bays of the palace: arched windows below, two storeys of tall ones between
    pilasters, a heavy cornice, and a balustrade or a curved crest."""
    w, rng = Front(p, a, b), random.Random(seed)
    long, step = w.long, w.long / bays
    w.panel(0, long, 0, P_BASE, "cream")
    w.slab(-.05, long + .05, 0, .85, "wall_white_dk", .12)
    for v in (1.35, 1.9, 2.45, 3.0, 3.55, 4.05):
        w.panel(0, long, v, v + .05, "cream_dk", .006)
    w.panel(0, long, P_BASE, P_TOP, "cream")
    w.slab(-.08, long + .08, 4.2, 4.65, "wall_white_dk", .26, 0, .02)
    w.panel(0, long, 13.95, P_TOP, "cream_dk", .23)
    w.slab(-.02, long + .02, 13.2, 13.95, "cream", .22)
    w.slab(-.25, long + .25, 14.1, 14.65, "cream_dk", .85, -.3, .03)
    w.slab(-.3, long + .3, 14.65, 14.9, "wall_white_dk", 1.0, -.3, .02)
    deep = kind == "centre"
    for v0, v1 in ((.9, 4.2), (4.7, 8.9), (9.6, 13.2)):
        grime(w, .2, long - .2, v0, v1, seed * 13 + round(v0), "cream_dk", 1.6)
    ashlar(w, 0, long, 4.7, 13.1, ("cover", "cover_dk"), seed + 40, .07, .6, .005)
    for i in range(bays):
        u = step * (i + .5)
        round_head(w, u, .95, 3.55, 1.0, "wall_white_dk", .016)
        round_head(w, u, .95, 3.4, .84, "seat_dk", .03)
        for d in (-.28, .28):
            w.panel(u + d - .03, u + d + .03, .95, 3.2, "cream_dk", .036)
        for v in (1.7, 2.4):
            w.panel(u - .84, u + .84, v, v + .05, "cream_dk", .036)
        w.slab(u - .92, u + .92, 4.95, 8.95, "wall_white_dk", .07)
        w.panel(u - .56, u + .56, 5.3, 8.55, rng.choice(("seat_dk", "seat_dk", "maroon", "curtain")), .08)
        w.panel(u - .04, u + .04, 5.3, 8.55, "plate", .09)
        w.panel(u - .56, u + .56, 7.6, 7.68, "plate", .09)
        w.slab(u - 1.2, u + 1.2, 9.0, 9.5, "cream_dk", .42, 0, .02)
        w.slab(u - 1.28, u + 1.28, 9.5, 9.62, "wall_white_dk", .55)
        w.slab(u - .80, u + .80, 9.62, 12.75, "wall_white_dk", .06)
        w.panel(u - .52, u + .52, 9.75, 12.4, rng.choice(("seat_dk", "seat_dk", "curtain", "glass")), .07)
        w.panel(u - .04, u + .04, 9.75, 12.4, "plate", .08)
        w.panel(u - .52, u + .52, 11.6, 11.67, "plate", .08)
        for q in range(8):                                               # an iron balcony
            x = u - .74 + 1.48 * q / 7
            w.panel(x - .022, x + .022, 9.62, 10.42, "iron", .42)
        w.slab(u - .78, u + .78, 10.40, 10.46, "iron", .45, .40)
    if not deep:
        for i in range(bays + 1):
            u = min(max(step * i, .36), long - .36)
            w.slab(u - .36, u + .36, 4.65, 12.75, "cream", .20)
            w.slab(u - .50, u + .50, 12.55, 13.2, "cream_dk", .34, 0, .03)
            w.slab(u - .44, u + .44, 4.65, 5.05, "cream_dk", .28)
    if kind == "pavilion":                                               # its corners are of courses of stone
        for u0, u1 in ((0, 1.35), (long - 1.35, long)):
            w.slab(u0, u1, 4.65, 13.2, "cream", .24)
            for k in range(15):
                w.panel(u0, u1, 5.0 + k * .54, 5.06 + k * .54, "cream_dk", .246)
    if deep:                                                             # columns as high as both storeys
        for i in range(bays + 1):
            u = min(max(step * i, .7), long - .7)
            for d in ((-.55, .55) if 0 < i < bays else (0,)):
                foot = w.at(u + d, 4.65, 1.15)
                p.lathe([(.62, 0), (.62, .3), (.48, .45), (.45, 3.0), (.40, 7.7), (.60, 8.1), (.60, 8.55)], 9, foot, "cream", colors=["wall_white_dk", "cream_dk", "cream", "cream", "cream_dk", "cream_dk"])
        w.slab(-.2, long + .2, 13.2, 13.95, "cream", 1.75, 0, .03)
        w.slab(-.4, long + .4, 14.1, 14.9, "wall_white_dk", 2.3, -.3, .04)
        w.slab(-.1, long + .1, 4.2, 4.65, "wall_white_dk", 1.8)
        w.slab(-.1, long + .1, 0, 4.2, "cream", 1.6)
        for i in range(bays):
            u = step * (i + .5)
            round_head(w, u, .2 if i == bays // 2 else .95, 3.7, 1.05, "wall_white_dk", 1.612)
            round_head(w, u, .2 if i == bays // 2 else .95, 3.55, .88, "wood_dk" if i == bays // 2 else "seat_dk", 1.62)
            if i == bays // 2:
                w.planks(u - .8, u + .8, .5, 3.0, 4, 1.66, .5)
    # What stands against the sky.
    if crest or deep:
        half = min(long / 2 - .8, 3.6)
        m, out = long / 2, 1.1 if deep else .25
        w.slab(0, long, 14.9, 15.75, "cream", out, out - .5)
        w.slab(-.08, long + .08, 15.75, 15.95, "wall_white_dk", out + .1, out - .6)
        shape = [(-half, 15.95), (half, 15.95), (half, 16.35), (half * .72, 16.45), (half * .58, 17.0), (half * .34, 17.15), (half * .24, 17.65), (0, 17.9)]
        shape += [(-x, v) for x, v in shape[-2:1:-1]]
        front, back = [w.at(m + x, v, out + .05) for x, v in shape], [w.at(m + x, v, out - .5) for x, v in shape]
        p.face(front, "cream")
        p.face(back[::-1], "cream_dk")
        for k in range(1, len(shape)):
            c, d = k, (k + 1) % len(shape)
            p.face([front[d], front[c], back[c], back[d]][::-1], "cream_dk")
        p.lathe([(.55, 0), (.45, .12), (0, .14)], 9, w.at(m, 16.75, out + .05), "cream_dk", turn=Matrix((w.u, V((0, 0, 1)), w.n)).transposed())
    else:
        w.slab(0, long, 14.9, 15.1, "cream", .1, -.4)
        w.slab(0, long, 15.72, 15.92, "wall_white_dk", .16, -.46)
        for i in range(bays + 1):
            u = min(max(step * i, .45), long - .45)
            w.slab(u - .45, u + .45, 15.1, 15.72, "cream", .08, -.38)
        for i in range(bays):
            for q in range(6):
                u = step * i + .45 + (step - .9) * (q + .5) / 6
                w.slab(u - .09, u + .09, 15.1, 15.72, "wall_white_dk", -.05, -.25)
    return w


def palace():
    p = Part()
    x0, z0, x1, z1 = PALACE
    cuts = [x0, x0 + 9.4, x0 + 29.2, x1 - 29.2, x1 - 9.4, x1]
    planes = [z1 + .7, z1, z1 + 1.0, z1, z1 + .7]
    for k, (a, b, z) in enumerate(zip(cuts, cuts[1:], planes)):
        kind = ("pavilion", "wing", "centre", "wing", "pavilion")[k]
        palace_wall(p, (a, z), (b, z), (2, 5, 5, 5, 2)[k] if kind != "pavilion" else 1, kind, 3 + k, kind == "pavilion")
        for x, s in ((a, -1), (b, 1)):                                    # the sides of what stands forward
            if z > z1:
                q = Front(p, (x, z1), (x, z)) if s < 0 else Front(p, (x, z), (x, z1))
                q.panel(0, q.long, 0, P_TOP, "cream")
                q.slab(0, q.long, 14.1, 14.9, "cream_dk", .8)
    palace_wall(p, (x0, z1 - 21.6), (x0, z1 + .7), 5, "wing", 11)
    w = Front(p, (x0, z0), (x0, z1 - 21.6))
    w.panel(0, w.long, 0, 14.9, "cream")
    panes(w, 1, w.long - 1, 4.8, 13.4, 9, 2, 1.1, 2.7, .6, "wall_white_dk", 5)
    w = Front(p, (x1, z1 + .7), (x1, z0))
    w.panel(0, w.long, 0, 14.9, "cream_dk")
    w.slab(-.3, 9, 14.1, 14.9, "cream_dk", .8, -.2)
    roof(p, box(x0, z0, x1, z1 + .7), 14.9)
    # Its courtyard cannot be seen; the tiled ridge over the middle can.
    p.face([(x0 + 24, 36, 15.0), (x1 - 24, 36, 15.0), (x1 - 28, 42, 18.4), (x0 + 28, 42, 18.4)], "brick_old")
    p.face([(x1 - 24, 48, 15.0), (x0 + 24, 48, 15.0), (x0 + 28, 42, 18.4), (x1 - 28, 42, 18.4)], "brick_old_dk")
    return p


# -- San Francisco ----------------------------------------------------------------------------
NAVE, AISLE = (82.4, -73.0, 92.0, -34.2), (93.0, -66.0, 97.9, -42.0)      # clear inside
ARCHES = ((-64.6, -60.4), (-58.2, -54.0), (-51.8, -47.6))
PORTAL, SIDE_DOOR = (85.9, 88.3), (-46.4, -44.8)                          # along x on the Jiménez; along z on the Séptima
NAVE_TALL, AISLE_TALL = 9.2, 4.9
NAVE_TOP = 9.85                  # the board in the middle of its ceiling, over the ground
STONES = ("cover_dk", "cover_dk", "cream", "cover", "gold")


def pinnacle(p, foot, tall, color="cover_dk"):
    p.lathe([(.26, 0), (.26, .18), (.13, .28), (.20, .5), (.05, tall)], 6, foot, color)


def church_front(p):
    """The front towards the Jiménez: golden stone, an arched door between columns, a
    window over it and a curved gable with its pinnacles."""
    w = Front(p, (81.0, -33.0), (92.9, -33.0))
    long, c = w.long, 6.1
    hole, light = (c - 1.2, c + 1.2, 0, 3.9), (c - 1.0, c + 1.0, 7.2, 9.6)
    w.pierced(0, long, 0, 10.4, [hole, light], "gold")
    w.reveal(hole, .9, "cover_dk", False)
    w.reveal(light, .5, "cover_dk")
    for a, b, v0, v1, s in ((0, c - 2.7, .7, 10.2, 1), (c + 2.7, long, .7, 10.2, 2), (c - 2.6, c - 1.2, 6.5, 10.2, 3), (c + 1.2, c + 2.6, 6.5, 10.2, 4)):
        ashlar(w, a, b, v0, v1, STONES, s)
    w.slab(0, c - 1.4, 0, .7, "cover_dk", .16)
    w.slab(c + 1.4, long, 0, .7, "cover_dk", .16)
    # Round head of the door, and its green leaf over the opening.
    for s in (-1, 1):
        for (d0, e0), (d1, e1) in (((0, .85), (.22, .42)), ((.22, .42), (.6, .12)), ((.6, .12), (1.2, 0))):
            q = [w.at(c + s * (1.2 - d0), 3.9 - e0, .01), w.at(c + s * (1.2 - d0), 3.9, .01), w.at(c + s * (1.2 - d1), 3.9, .01), w.at(c + s * (1.2 - d1), 3.9 - e1, .01)]
            p.face(q if s < 0 else q[::-1], "cream")
    for a, b in ((c - 1.55, c - 1.2), (c + 1.2, c + 1.55)):
        w.slab(a, b, 0, 4.0, "cream", .14, 0, .02)
    w.slab(c - 1.55, c + 1.55, 4.0, 4.5, "cream", .16, 0, .02)
    for s in (-1, 1):                                                    # two columns a side on their pedestals
        w.slab(*sorted((c + s * 1.65, c + s * 2.95)), 0, 1.15, "cream", .62, 0, .02)
        for d in (1.98, 2.62):
            p.lathe([(.23, 0), (.23, .12), (.18, .2), (.17, 1.6), (.15, 3.1), (.25, 3.3), (.25, 3.45)], 8, w.at(c + s * d, 1.15, .36), "cream", colors=["cover_dk", "cover_dk", "cream", "cream", "cover_dk", "cover_dk"])
        pinnacle(p, w.at(c + s * 2.95, 5.5, .3), 1.5)
        w.slab(*sorted((c + s * 1.75, c + s * 2.65)), 5.55, 7.4, "cover_dk", .22, 0, .03)       # a small niche
        w.panel(*sorted((c + s * 1.98, c + s * 2.42)), 5.8, 6.9, "wood_dk", .23)
        pinnacle(p, w.at(c + s * 2.2, 7.4, .12), 1.0)
    w.slab(c - 3.1, c + 3.1, 4.6, 5.1, "cream", .60, 0, .03)
    w.slab(c - 3.2, c + 3.2, 5.1, 5.5, "cover_dk", .78, 0, .04)
    p.face([w.at(light[0], light[2], -.45), w.at(light[1], light[2], -.45), w.at(light[1], light[3], -.45), w.at(light[0], light[3], -.45)], "wood_dk")
    for u in (c - .5, c, c + .5):
        w.panel(u - .03, u + .03, light[2], light[3], "ink", -.44)
    for a, b, v0, v1 in ((light[0] - .22, light[0], 7.0, 9.8), (light[1], light[1] + .22, 7.0, 9.8), (light[0] - .22, light[1] + .22, 9.6, 9.95), (light[0] - .3, light[1] + .3, 6.95, 7.2)):
        w.slab(a, b, v0, v1, "cream", .14)
    w.slab(-.05, long + .05, 10.2, 10.5, "cover_dk", .34, 0, .03)
    w.slab(-.05, long + .05, 10.5, 10.68, "cream", .46, 0, .02)
    gable = [(.4, 10.68), (11.5, 10.68), (11.5, 11.1), (11.1, 11.7), (10.2, 12.2), (9.1, 12.35), (8.7, 13.2), (7.9, 13.95), (6.9, 14.35), (6.0, 14.45)]
    gable += [(11.9 - u, v) for u, v in gable[-2:1:-1]]
    front, back = [w.at(u, v, 0) for u, v in gable], [w.at(u, v, -.7) for u, v in gable]
    p.face(front, "gold")
    p.face(back[::-1], "gold")
    for k in range(1, len(gable)):
        a, b = k, (k + 1) % len(gable)
        out = [w.at(*gable[a], .16), w.at(*gable[b], .16), w.at(*gable[b], -.75), w.at(*gable[a], -.75)]
        p.face([q + V((0, 0, .14)) for q in out[::-1]], "cover_dk")
        q = [w.at(*gable[a], .16), w.at(*gable[b], .16)]
        p.face([q[1], q[0], q[0] + V((0, 0, .14)), q[1] + V((0, 0, .14))][::-1], "cover_dk")
    ashlar(w, 3.4, 8.5, 10.8, 12.3, STONES, 9)
    w.slab(c - .45, c + .45, 11.5, 13.0, "cream", .12, 0, .03)
    w.panel(c - .26, c + .26, 11.65, 12.75, "wood_dk", .13)
    for u, v in ((1.0, 11.75), (2.9, 12.45), (9.0, 12.45), (10.9, 11.75)):
        pinnacle(p, w.at(u, v, -.2), 1.6)
    pinnacle(p, w.at(6.0, 14.5, -.2), 2.1)


def bell_tower(p, x0, z0, x1, z1):
    """Its lower part is of the same stone; over it two white storeys with their bells, a
    clock on every side and a grey spire."""
    m = V(((x0 + x1) / 2, -(z0 + z1) / 2, 0))
    for k, (a, b) in enumerate(around(box(x0, z0, x1, z1))):
        w = Front(p, a, b)
        long, c = w.long, w.long / 2
        w.panel(0, long, 0, 10.2, "gold")
        ashlar(w, 0, long, .7, 10.0, STONES, 20 + k)
        w.slab(0, long, 0, .7, "cover_dk", .16)
        w.slab(c - .72, c + .72, 6.3, 8.0, "cream", .10)
        w.panel(c - .5, c + .5, 6.5, 7.8, "maroon", .11)
        w.slab(-.2, long + .2, 10.0, 10.3, "cover_dk", .30, -.3, .03)
        rail(p, [w.at(-.1, 10.3, .18), w.at(long + .1, 10.3, .18)], .85, "iron", .5, 1, .016)
        for low, high in ((10.3, 15.6), (16.0, 20.9)):
            half, top = .78, high - 1.35
            w.pierced(0, long, low, high, [(c - half, c + half, low + .9, top)], "wall_white", -.12)
            for s in (-1, 1):
                q = [w.at(c + s * half, top - .55, -.115), w.at(c + s * half, top, -.115), w.at(c + s * .15, top, -.115), w.at(c + s * .45, top - .12, -.115)]
                p.face(q if s < 0 else q[::-1], "wall_white")
                w.slab(*sorted((c + s * half, c + s * (half + .16))), low + .8, top + .2, "wall_white_dk", -.04, -.12)
            for u in (.42, long - .42):
                w.slab(u - .42, u + .42, low, high, "wall_white", .0, -.12)
            w.slab(c - half - .16, c + half + .16, top, top + .22, "wall_white_dk", -.04, -.12)
            for q in ((c - half, 1), (c + half, -1)):
                p.face([w.at(q[0], low + .9, -.12), w.at(q[0], top, -.12), w.at(q[0], top, -1.0), w.at(q[0], low + .9, -1.0)][::q[1]], "wall_white_dk")
            w.slab(-.12, long + .12, high - .25, high, "wall_white_dk", .10, -.3)
            w.slab(-.2, long + .2, high, high + .4 if low < 12 else high + .3, "stone_lt" if low < 12 else "wall_white", .24, -.4, .03)
        turn = Matrix((w.u, V((0, 0, 1)), w.n)).transposed()                                    # the clock
        w.slab(c - 1.25, c + 1.25, 21.2, 22.5, "steel_dk", -.05, -1.3)
        p.lathe([(1.16, 0), (1.16, .10), (.98, .12), (0, .121)], 14, w.at(c, 22.35, -.02), "plate", colors=["steel_dk", "steel_dk", "plate"], turn=turn)
        for n in range(12):
            t = math.tau * n / 12
            q = w.at(c + .82 * math.sin(t), 22.35 + .82 * math.cos(t), .11)
            p.box((.07, .07, .16 if n % 3 else .24), q, "ink", 0, turn=(turn @ Matrix.Rotation(-t, 3, "Z") @ Matrix.Rotation(math.pi / 2, 3, "X")))
        for t, far in ((math.radians(144), .44), (math.radians(-12), .68)):
            bar(p, w.at(c, 22.35, .12), w.at(c + far * math.sin(t), 22.35 + far * math.cos(t), .12), .04, "ink")
        pinnacle(p, w.at(.3, 21.2, -.3), 1.7, "wall_white_dk")
    for v in (13.0, 18.4):                                               # the bells
        p.lathe([(.12, v + .55), (.28, v + .45), (.34, v), (.52, v - .4), (.48, v - .42)], 9, m, "arepa_dk")
        for turn in (0, math.pi / 2):
            d = V((math.cos(turn), math.sin(turn), 0)) * ((x1 - x0) / 2 - .9)
            bar(p, m - d + V((0, 0, v + .6)), m + d + V((0, 0, v + .6)), .07, "wood_dk")
        p.box((x1 - x0 - 2.2, z1 - z0 - 2.2, .1), m + V((0, 0, v - 2.0)), "inside")
        p.box((x1 - x0 - .6, z1 - z0 - .6, .1), m + V((0, 0, v + 2.3)), "inside")
    r = (x1 - x0) / 2
    ring = lambda r, v: [m + V((s * r, t * r, v)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p.loft([ring(r - .25, 21.2), ring(r - .75, 22.6), ring(r * .42, 25.4), ring(.12, 28.4)], "steel_dk")
    bar(p, m + V((0, 0, 28.2)), m + V((0, 0, 30.4)), .05, "iron")
    bar(p, m + V((-.45, 0, 29.7)), m + V((.45, 0, 29.7)), .05, "iron")
    p.box((.02, .7, .3), m + V((0, .2, 28.9)), "iron")


def church():
    """San Francisco: its front to the Jiménez, the white tower at the corner, and along
    the Séptima the long wall of rough stone and brick under its tiles."""
    p = Part()
    church_front(p)
    bell_tower(p, 92.9, -39.5, 99.2, -33.4)
    far = -100.0
    e = Front(p, (99.0, -39.5), (99.0, far))
    long, tall = e.long, 6.35
    door = (*sorted((e.to(SIDE_DOOR[0]), e.to(SIDE_DOOR[1]))), 0, 2.75)
    e.pierced(0, long, 0, tall, [door], "cover_dk")
    e.reveal(door, .9, "cover_dk", False)
    rough = ("cover", "cream_dk", "gold", "stone_dk", "wool", "cream", "cover")
    for a, b, v0, s in ((0, door[0] - .4, .1, 31), (door[1] + .4, long, .1, 32), (door[0] - .4, door[1] + .4, 3.2, 33)):
        ashlar(e, a, b, max(v0, 2.7), tall - .15, rough, s, .60, .27, .008, (.25, .75))
        if v0 < 1:                                                       # darker and dirtier where people pass
            e.panel(a, b, 0, 2.55, "trunk", .006)
            ashlar(e, a, b, .1, 2.5, ("wool_dk", "wool_dk", "wool", "cobble_d", "cream_dk"), s + 9, .5, .25, .012, (.25, .7))
    for a, b in ((door[0] - .32, door[0]), (door[1], door[1] + .32)):
        e.slab(a, b, 0, 3.0, "cream", .10)
    e.slab(door[0] - .42, door[1] + .42, 2.75, 3.2, "cream", .16)

    def brickwork(u0, u1, v0, v1, seed, out=.03):
        e.panel(u0, u1, v0, v1, "wool", out)
        ashlar(e, u0, u1, v0, v1, ("brick_old", "trunk", "brick_old", "cover_dk"), seed, .45, .15, out + .006, (.22, .5))
    for a, b in ((0, door[0] - .45), (door[1] + .45, long)):
        brickwork(a, b, 2.5, 2.95, 50 + round(a), .05)
    eye = lambda m, v: e.part.lathe([(.62, 0), (.62, .05), (.42, .06), (0, .061)], 12, e.at(m, v, .02), "brick_old", colors=["wool", "wool_dk", "inside"], turn=Matrix((e.u, V((0, 0, 1)), e.n)).transposed())
    for k in range(5):
        m = 9.2 + 10.3 * k
        eye(m, 5.05)
        brickwork(m + .85, m + 1.75, 2.95, tall - .12, 60 + k, .09)
        for q, c in enumerate((m + 2.75, m + 8.35)):
            brickwork(c - 1.05, c + 1.05, 2.95, 6.05, 70 + 2 * k + q)
            round_head(e, c, 3.45, 5.80, .80, "wool_dk", .05, .3)
            round_head(e, c, 3.55, 5.6, .64, "inside", .06, .3)
            e.slab(c - .8, c + .8, 3.38, 3.52, "cover_dk", .12)
            for d in (-.42, -.21, 0, .21, .42):
                e.panel(c + d - .014, c + d + .014, 3.55, 5.5, "iron_lt", .07)
    graffiti(e, 8.4, 58, .35, 2.3, 5)
    e.panel(0, 5, 0, .35, "wool_dk", .03)
    # Tiles over the aisle, the wall of the nave over them, and its own roof.
    lean = [(99.65, 39.5, tall), (99.65, -far, tall), (93.2, -far, 8.5), (93.2, 39.5, 8.5)]
    p.face(lean, "brick_old_dk")
    for k in range(118):                                                 # rows of tiles, whose ends are seen from the street
        y = 39.6 + k * .512
        p.face([(99.72, y, tall + .03), (99.72, y + .30, tall + .03), (93.2, y + .30, 8.55), (93.2, y, 8.55)], ("brick_old", "brick_old", "wool", "clay")[k * 5 % 4])
        p.face([(99.72, y, tall - .06), (99.72, y + .30, tall - .06), (99.72, y + .30, tall + .03), (99.72, y, tall + .03)], ("wool_dk", "brick_old_dk")[k % 2])
    e.slab(0, long, tall - .22, tall - .04, "wood_dk", .60)
    for a, b, look in (((93.2, -33.9), (93.2, far), 1), ((81.6, far), (81.6, -33.9), -1)):
        w = Front(p, a, b)
        w.panel(0, w.long, 8.4 if look > 0 else 0, 10.3, "cover_dk")
        if look > 0:
            ashlar(w, 6, w.long, 8.5, 10.1, ("adobe_dk", "cover", "gold", "brick_old_dk"), 90, .5, .3)
        w.slab(0, w.long, 10.1, 10.3, "wood_dk", .4)
    for x0, x1, s in ((93.75, 87.3, 1), (81.0, 87.3, -1)):
        q = [(x0, 33.8, 10.28), (x0, -far, 10.28), (x1, -far, 12.7), (x1, 33.8, 12.7)]
        p.face(q if s > 0 else q[::-1], "brick_old")
        for k in range(44 if s > 0 else 0):
            y = 40.2 + k * 1.36
            p.face([(x0 + .02, y, 10.33), (x0 + .02, y + .7, 10.33), (x1, y + .7, 12.75), (x1, y, 12.75)], ("brick_old_dk", "wool", "clay")[k % 3])
    w = Front(p, (99.0, far), (81.6, far))
    w.panel(0, w.long, 0, 6.35, "cover_dk")
    p.face([w.at(5.8, 6.35), w.at(17.4, 6.35), w.at(17.4, 10.3), w.at(11.7, 12.7), w.at(5.8, 10.3)], "cover_dk")
    church_inside(p)
    return p


def church_inside(p):
    """A dark nave with its beams, a lower aisle behind three arches, the gold at its end."""
    arches = lambda side: [(side, a, b, 0, 3.9) for a, b in ARCHES]
    nave = room(p, *NAVE, NAVE_TALL, "wall_white_dk", "wood", ("tile_d", "wood_lt"), None, [("S", *PORTAL, 0, 3.9 - KERB), ("S", 86.1, 88.1, 7.2 - KERB, 9.6 - KERB), *arches("E")], .25, step=.8)
    aisle = room(p, *AISLE, AISLE_TALL, "wall_white_dk", "wood", ("tile_d", "wood_lt"), "wood_dk", [*arches("W"), ("E", *SIDE_DOOR, 0, 2.75 - KERB)], .25, step=.8)
    for wall in (nave["E"], aisle["W"]):
        for a, b in ARCHES:
            u0, u1 = sorted((wall.to(a), wall.to(b)))
            for m, s in ((u0, 1), (u1, -1)):                             # the corners make them round
                for (d0, e0), (d1, e1) in (((0, 1.15), (.28, .55)), ((.28, .55), (.70, .18)), ((.70, .18), (1.5, 0))):
                    tri = [wall.at(m + s * d0, 3.9 - e0, .001), wall.at(m + s * d1, 3.9 - e1, .001), wall.at(m + s * d1, 3.9, .001), wall.at(m + s * d0, 3.9, .001)]
                    p.face(tri if s > 0 else tri[::-1], "stone")
            for c, d in ((u0 - .3, u0), (u1, u1 + .3)):
                wall.case(c, d, 0, 3.0, 0, .08, "stone")
                wall.case(c - .06, d + .06, 3.0, 3.18, 0, .14, "stone_lt")
    x0, z0, x1, z1 = NAVE
    # The ceiling as the old carpenters made it: two slopes and a flat board between them. The
    # board stays under ten metres: `roof` in levels.ts looks for it, below the cornices outside.
    mid, eaves, top = (x0 + x1) / 2, KERB + NAVE_TALL, NAVE_TOP
    a, b = x0 + 1.7, x1 - 1.7
    p.face([(x0, -z1, eaves), (x0, -z0, eaves), (a, -z0, top), (a, -z1, top)], "wood_dk")
    p.face([(a, -z1, top), (a, -z0, top), (b, -z0, top), (b, -z1, top)], "wood_dk")
    p.face([(b, -z1, top), (b, -z0, top), (x1, -z0, eaves), (x1, -z1, eaves)], "wood_dk")
    for y, flip in ((-z0, 1), (-z1, -1)):
        p.face([(x0, y, eaves), (x1, y, eaves), (b, y, top), (a, y, top)][::flip], "wall_white_dk")
    for x in (a, (a + mid) / 2, mid, (b + mid) / 2, b):
        p.box((.14, z1 - z0, .08), (x, -(z0 + z1) / 2, top - .04), "wood", 0)
    for k in range(12):
        y = -z1 + 1.6 + k * (z1 - z0 - 3.2) / 11
        p.box((x1 - x0, .22, .26), (mid, y, eaves - .1), "wood", .02)
        p.box((.16, .16, top - eaves), (mid, y, (top + eaves) / 2), "wood", 0)
    n = nave["N"]
    n.panel(0, n.long, 0, 7.8, "wood", .01)
    for u in (.5, n.long - .5):                                          # the gold goes on to both walls
        n.slab(u - .42, u + .42, 0, 7.4, "wall_ochre_dk", .16, 0, .03)
        for k in range(6):
            n.slab(u - .30, u + .30, .5 + 1.15 * k, 1.4 + 1.15 * k, "wall_ochre", .24, 0, .04)
    altarpiece(p, Front(p, (mid - 3.9, z0), (mid + 3.9, z0), KERB))
    p.box((1.3, 24, .012), (mid, -(z1 - 13.5), KERB + .012), "zocalo_red")      # what is left of a carpet


# -- round the crossing of the Séptima ------------------------------------------------------------
def relief(w, u0, u1, v0, v1, seed):
    """Blocks that stand out of a blind wall: our own drawing in the place of theirs."""
    rng, cols, rows = random.Random(seed), max(2, round((u1 - u0) / .52)), max(2, round((v1 - v0) / .62))
    for r in range(rows):
        for i in range(cols):
            if rng.random() < .82:
                a, v = u0 + (u1 - u0) * (i + rng.uniform(.02, .2)) / cols, v0 + (v1 - v0) * (r + rng.uniform(.02, .2)) / rows
                w.slab(a, a + rng.uniform(.26, .5), v, v + rng.uniform(.28, .56), rng.choice(("stone_dk", "cover_dk", "stone_dk", "cobble_d")), rng.uniform(.05, .20))


def bank():
    """Travertine without windows at its ends, a skin of narrow glass between them, and on
    the Séptima dark red portals under a low wing."""
    p = Part()
    x0, x1, z0, z1, a, b = 118.0, 178.6, -55.3, -18.3, -47.4, -23.4
    pale, line = "kerb", "slab_a"
    west = Front(p, (x0, z0), (x0, z1))                                   # all of it, seen from the Séptima
    n, s = west.to(a), west.to(b)
    west.panel(0, west.long, 0, 9.9, pale)
    west.slab(0, west.long, 0, .75, "maroon", .08)
    portal = (n + 1.4, s - 3.0)
    west.panel(*portal, .3, 9.0, "ink", .02)
    west.slab(portal[0] - .5, portal[1] + .5, 8.6, 9.9, "maroon", .30, 0, .03)
    west.words("BANCO CENTRAL", sum(portal) / 2, 9.2, .62, "cover_dk", .31)
    for k in range(6):
        u = portal[0] + (portal[1] - portal[0]) * k / 5
        west.slab(u - .34, u + .34, 0, 8.7, "maroon", .34, 0, .03)
        if k < 5:
            for v in (2.4, 4.6, 6.8):
                west.panel(u + .34, u + 3.3, v, v + .09, "iron_lt", .03)
            west.shutter(u + .55, u + 3.1, .3, 3.0, .03, "iron_lt", "iron")
    relief(west, s - 1.6, west.long - .7, 3.2, 8.2, 3)
    relief(west, 1.4, n - .6, 2.6, 7.4, 4)
    for v in (2.5, 5.0, 7.5):
        west.panel(portal[1] + .5, west.long, v, v + .03, line, .006)
    for u0, u1, top in ((0, n, 14.5), (s, west.long, 15.9)):              # both low wings
        west.panel(u0, u1, 9.9, top, pale)
        west.panel(u0 + .5, u1 - .3, 10.3, 11.8, "seat_dk", .02)
        for k in range(5):
            u = u0 + .5 + (u1 - u0 - .8) * k / 4
            west.slab(u - .05, u + .05, 10.3, 11.8, "steel", .05)
        west.slab(u0 - .02, u1 + .02, top - .2, top + .15, "slab_c", .08, -.3)
    skin(west, n + .9, s - .5, 10.5, 51.0, 24, 11, "seat_dk", "steel", "steel_dk", .56, .07, .10, "steel_dk", 5, ("steel_dk", "ink", "glass"), 1, .05)
    for k in range(7):
        u = n + .9 + (s - n - 1.4) * k / 6
        west.case(u - .08, u + .08, 10.5, 51.0, 0, .26, "iron_lt")
    for u0, u1 in ((n, n + .9), (s - .5, s)):
        west.slab(u0, u1, 9.9, 52, pale, .55, 0)
    west.slab(n, s, 51.0, 52, pale, .55, 0)
    west.slab(n, s, 9.9, 10.5, pale, .55, 0)
    south = Front(p, (x0 - .55, b), (x1, b))
    south.panel(0, 10.4, 15.9, 52, pale)
    for k in range(9):
        south.panel(0, 10.4, 19 + 3.7 * k, 19.04 + 3.7 * k, line, .006)
    for k in range(1, 4):
        south.panel(2.6 * k, 2.6 * k + .04, 15.9, 52, line, .006)
    skin(south, 11.0, south.long, 16.6, 47.0, 48, 9, "seat_dk", "steel", "steel_dk", .52, .09, .20, "steel_dk", 6, ("steel_dk", "ink", "glass"), 1, .05)
    south.slab(10.4, 11.0, 15.9, 47.6, pale, .5, 0)
    south.slab(10.4, south.long, 47.0, 47.8, pale, .5, 0)
    south.panel(10.4, south.long, 47.8, 51.2, "iron", -.0)
    for k in range(11):
        south.slab(10.8 + 4.95 * k, 11.1 + 4.95 * k, 47.8, 51.2, pale, .5, 0)
    south.slab(0, south.long, 51.2, 52, pale, .55, 0)
    low = Front(p, (x0, z1), (x1, z1))
    low.panel(0, low.long, 0, 15.9, pale)
    low.slab(0, low.long, 0, 1.2, "maroon", .06)
    for v in (10.3, 13.0):
        low.panel(.6 if v > 11 else 0, low.long, v, v + 1.5, "seat_dk", .02)
        for k in range(33):
            u = .7 + (low.long - 1.4) * k / 32
            low.slab(u - .06, u + .06, v, v + 1.5, "steel", .06)
    low.slab(0, low.long, 15.7, 16.05, "slab_c", .08, -.3)
    for k in range(6):
        u = 11.5 + 8.6 * k
        low.slab(u - 2.9, u + 2.9, 2.0, 7.8, "maroon", .10)
        low.panel(u - 2.7, u + 2.7, 2.2, 7.6, "ink", .11)
        low.panel(u - .06, u + .06, 2.2, 7.6, "iron_lt", .12)
    for v in (4.4, 8.9):
        low.panel(0, 8, v, v + .03, line, .006)
    graffiti(low, 1, 8, 1.3, 2.8, 8)
    north = Front(p, (x1, z0), (x0, z0))
    north.panel(0, north.long, 0, 14.5, pale)
    for k in range(9):
        u = 3.4 + 6.7 * k
        north.panel(u - 2.4, u + 2.4, 2.0, 6.6, "ink", .02)
        north.panel(u - 2.4, u + 2.4, 10.3, 11.8, "seat_dk", .02)
        north.slab(u - .06, u + .06, 2.0, 6.6, "iron_lt", .05)
    north.slab(0, north.long, 0, .9, "maroon", .06)
    back = Front(p, (x1, a), (x0 - .55, a))
    back.panel(0, back.long, 14.5, 52, pale)
    skin(back, .5, back.long - 10, 15.2, 50.5, 48, 10, "seat_dk", "steel", "steel_dk", .52, .09, .14, "steel_dk", 7, ("steel_dk", "ink", "glass"), 2, .05)
    e = Front(p, (x1, z1), (x1, z0))
    e.panel(0, e.long, 0, 15, pale)
    e.panel(e.to(b), e.to(a), 15, 52, pale)
    roof(p, box(x0, z0, x1, a), 14.5)
    roof(p, box(x0, b, x1, z1), 15.9)
    roof(p, box(x0 - .55, a, x1, b), 52)
    p.box((26, 9, 4), (148, 35.4, 54), "slab_c", .05)
    return p


def avianca():
    """One dark tower with fine pale lines from the street to the sky, two dark belts where
    its machines are, alone behind the trees of the park."""
    p = Part()
    x0, z0, x1, z1, foot, top, storeys = 114.6, -173.8, 152.6, -154.6, 9.0, 131.0, 37
    high = (top - foot) / storeys
    for a, b in around(box(x0, z0, x1, z1)):
        w = Front(p, a, b)
        if w.n.y > .5:                                                   # nobody sees its back
            continue
        w.panel(0, w.long, 0, top, "seat_dk")
        for k in range(storeys):
            if k not in (12, 13, 25, 26):
                w.panel(0, w.long, foot + k * high + .25, foot + k * high + 1.3, "cobble_d" if k % 3 else "zocalo_grey", .03)
        n = round(w.long / 1.26)
        for i in range(n + 1):
            u = min(max(w.long * i / n, .11), w.long - .11)
            w.case(u - .08, u + .08, foot, top, 0, .34, "stone")
        for v in (foot + 12 * high, foot + 25 * high):
            w.panel(0, w.long, v + .3, v + 2 * high - .3, "iron_lt", .12)
        w.slab(-.35, w.long + .35, top - .3, top + 3.6, "slab_c", .42, -.2)
        if abs(w.n.y) > .5:
            for u0, u1 in ((0, 1.5), (w.long - 1.5, w.long)):             # blind ends of stone
                w.slab(u0, u1, foot, top, "slab_c", .42)
    roof(p, box(x0, z0, x1, z1), top + 3.2)
    bar(p, (133, 164, top + 3), (133, 164, top + 28), .25, "steel_dk")
    low = mass(p, box(111, -178, 156, -144.5), 0, 8.2, "slab_c", skip=("N",))
    for name, w in low.items():
        w.panel(0, w.long, 0, 5.2, "ink", .01)
        w.slab(-.6, w.long + .6, 5.2, 6.2, "kerb", 1.5, 0, .04)
        for k in range(round(w.long / 5) + 1):
            u = min(w.long * k / round(w.long / 5), w.long - .3)
            w.slab(max(0, u - .3), u + .3, 0, 5.2, "kerb", .9)
    return p


def el_tiempo():
    """The house of the newspaper: six storeys of beige frames over a canopy as wide as the
    pavement, a terrace on it, letters that stand on the roof; behind it a higher slab."""
    p = Part()
    x0, z0, x1, z1 = 112.0, 18.0, 141.0, 45.4
    foot, high, top = 6.1, 3.3, 6.1 + 6 * 3.3
    sides = [w for w in (Front(p, a, b) for a, b in around(box(x0, z0, x1, z1)))]
    for w in sides:
        w.panel(0, w.long, 0, top + .9, "cream")
        if w.n.y < -.5:
            continue
        w.panel(0, w.long, 0, 5.0, "ink", .01)
        n = round(w.long / 4.6)
        for i in range(n):
            a, b = w.long * i / n + .3, w.long * (i + 1) / n - .3
            w.panel(a, b, 3.75, 4.75, "seat_dk", .02)
            w.shutter(a + .1, b - .1, KERB, 3.0, .02, *(("zocalo_grey", "iron_lt"), ("steel_dk", "zocalo_grey"), ("green_wood_dk", "ink"))[i % 3])
            w.panel(a + .1, b - .1, 3.2, 3.75, "ink", .03)
            grime(w, a + .3, b - .3, .3, 2.9, 320 + i, "joint", .9, .075)
            papers(w, a + .5, b - .5, .55, 1.75, (6, 2, 4)[i % 3], 330 + i, .08)
            if i % 2 == 0:
                w.board(*TRADE[(i * 7 + 14 + round(w.long)) % len(TRADE)][:1], a + .2, b - .2, 3.12, 3.72, *TRADE[(i * 7 + 14 + round(w.long)) % len(TRADE)][1:], .26)
            else:
                w.awning(a + .1, b - .1, 3.25, 1.5, (("bus_red", "canvas"), ("wall_blue", "plate"), ("cart_green", "canvas"))[i // 2 % 3], .5)
        for i in range(n + 1):
            u = min(max(w.long * i / n, .35), w.long - .35)
            w.slab(u - .22, u + .22, 0, 5.0, "stone_dk", .30)
            if 0 < i < n:                                                # what grows on the terrace
                blob(p, w.at(u, 5.95, 2.9), .55, ("hill_d", "monte")[i % 2], i, .7)
        w.slab(-3.2, w.long + 3.2, 4.95, 5.25, "cover_dk", 3.2, 0, .03)       # the canopy and its terrace
        w.slab(-3.2, w.long + 3.2, 5.25, 5.95, "cover", 3.2, 3.0, .02)
        cols = round(w.long / 1.95)
        w.panel(0, w.long, foot, top, "seat_dk", .02)
        rng = random.Random(round(w.long))
        for k in range(6):
            v = foot + k * high
            w.case(0, w.long, v - .16, v + .22, 0, .34, "cream")
            w.panel(0, w.long, v + .22, v + .95, "cream_dk", .04)
            for i in range(cols):
                if rng.random() < .35:
                    u = w.long * i / cols
                    w.panel(u, u + w.long / cols, v + .95, v + high - .2, rng.choice(("curtain", "glass", "inside", "bus_grey")), .04)
        for i in range(cols + 1):
            u = min(max(w.long * i / cols, .17), w.long - .17)
            w.case(u - .17, u + .17, foot - .1, top, 0, .46, "cream")
            if i % 3 == 0:
                w.case(u - .26, u + .26, foot - .1, top + .5, 0, .56, "cover")
        w.slab(-.1, w.long + .1, top, top + .95, "cream", .56, -.2, .03)
    roof(p, box(x0, z0, x1, z1), top + .7)
    attic = mass(p, box(x0 + 2.6, z0 + 2.6, x1 - 2, z1), top + .7, top + 4.0, "cream_dk")
    for name in "NW":
        w = attic[name]
        w.panel(.4, w.long - .4, top + 1.5, top + 3.4, "seat_dk", .02)
        for k in range(round(w.long / 2) + 1):
            u = .4 + (w.long - .8) * k / round(w.long / 2)
            w.slab(u - .08, u + .08, top + 1.5, top + 3.4, "cream", .08)
    # Letters on an iron frame, read from the crossing.
    for a, b, words, size in (((x0 + 16.4, z0 - .35), (x0 + .2, z0 - .35), "EL TIEMBLO", 2.1),):
        w = Front(p, a, b)
        w.words(words, w.long / 2, top + 3.0, size, "ink", 0, weight=1.5, gap=2.6)
        for k in range(24):                                              # the iron under them
            u = .3 + (w.long - .6) * k / 23
            w.panel(u - .03, u + .03, top + .9, top + 1.8, "iron", -.1)
        for v in (top + 1.75, top + 4.2):
            bar(p, w.at(0, v, -.12), w.at(w.long, v, -.12), .05, "iron")
        for k in range(6):
            u = .3 + (w.long - .6) * k / 5
            bar(p, w.at(u, top + .7, -.12), w.at(u, top + 4.3, -.12), .05, "iron")
            bar(p, w.at(u, top + .7, -1.6), w.at(u, top + 3.4, -.12), .04, "iron")
    # The slab behind it, on the Séptima.
    tall = 43.0
    walls = mass(p, box(111.5, 45.4, 123, 71.5), 0, tall, "slab_c", skip=("E",))
    w = walls["W"]
    skin(w, .6, w.long - .6, 6.0, tall - 1.2, 18, 12, "seat_dk", "stone_dk", "kerb", .34, .16, .34, "slab_c", 21, ("curtain", "glass", "inside"), 1, .08)
    w.slab(0, w.long, 4.2, 5.8, "slab_c", 1.5, 0, .04)
    shops(w, 0, w.long, 6, 61)
    papers(w, 1, w.long - 1, .6, 1.8, 14, 350, .09)
    n = walls["N"]
    n.panel(0, n.long, 25, tall, "slab_b", .01)
    return p


def corner_block():
    """Opposite, a tall block of pale stone: windows in pairs, balconies one over the other
    in two columns, its upper storeys set back a little."""
    p = Part()
    x0, z0, x1, z1 = CORNER
    foot, high, storeys, step = 4.6, 3.05, 9, 4.6 + 9 * 3.05
    walls = mass(p, box(x0, z0, x1, z1), 0, step, "cover", skip=("N", "E"))
    walls |= dict(N=Front(p, (x1, z0), (x0, z0)), E=Front(p, (x1, z1), (x1, z0)))
    for name, cols in (("N", 14), ("E", 4), ("S", 14), ("W", 4)):
        w = walls[name]
        if name in "SW":
            panes(w, .8, w.long - .8, foot + 9, step, cols, 6, 1.1, 1.5, .9, None, 71 + cols)
            if name == "W":                                              # its side on Carrera 8: old doors, and paint of many nights
                shops(w, 0, 8.4, 2, 78)
                panes(w, .8, w.long - .8, foot, foot + 9, cols, 3, 1.1, 1.5, .9, "cover_dk", 79)
                w.slab(0, w.long, foot - .3, foot, "cream_dk", .3, 0, .03)
                w.panel(8.4, w.long, 0, 3.1, "zocalo_green", .01)
                graffiti(w, 8.6, w.long - .2, .5, 2.7, 80, ("SOMA", "ZAPE"), .02)
                grime(w, 1, w.long - 1, foot, step, 81, "cover_dk", 1.6)
                papers(w, 8.8, w.long - .6, .7, 1.9, 5, 82, .05)
            continue
        ends = ((x1, z0), (x0, z0)) if name == "N" else ((x1, z1), (x1, z0))
        w.pierced(0, w.long, 0, foot, openings(ends), "iron_lt")
        w.panel(0, w.long, foot, step, "cover")
        for k, r in enumerate(theirs(ends)):
            open_front(w, r, 70 + k, "wood_dk" if "CAFE" in r["sign"][0] else "iron", (2.82, 3.55))
        for i in range(cols):                                            # dark fronts between posts of stone, few letters
            a, b = w.long * i / cols + .5, w.long * (i + 1) / cols - .5
            if any(r["u"][0] < (a + b) / 2 < r["u"][1] for r in theirs(ends)):
                w.slab(a - .5, a, 0, foot, "cover_dk", .16)
                continue
            w.panel(a, b, 2.9, 3.9, "seat_dk", .02)
            w.shutter(a + .05, b - .05, KERB, 2.7, .02, *(("zocalo_grey", "iron_lt"), ("steel_dk", "zocalo_grey"), ("zocalo_grey", "iron_lt"))[i % 3])
            w.slab(a - .5, a, 0, foot, "cover_dk", .16)
            papers(w, a + .4, b - .4, .7, 1.7, (4, 0, 2)[i % 3], 300 + i)
            if i % 3 == 1:
                words, color, ink = TRADE[(i * 5 + cols) % len(TRADE)]
                w.board(words, a + .1, b - .1, 2.75, 3.4, color, ink, .16)
        w.slab(0, w.long, foot - .35, foot, "cream_dk", .5, 0, .03)
        ashlar(w, 0, w.long, foot, step, ("cover_dk", "cream", "gold"), 73, .13, .62)
        col = w.long / cols
        for k in range(storeys):
            v = foot + k * high
            w.panel(0, w.long, v - .02, v + .10, "cover_dk", .012)
            for i in range(cols):
                m = col * (i + .5)
                if name == "E" and i:                                    # balconies in steps over the Séptima
                    out = 1.5 - .28 * i
                    w.panel(m - 1.6, m + 1.6, v + .1, v + 2.6, "inside", .02)
                    w.panel(m - 1.2, m + 1.3, v + .1, v + 2.3, "seat_dk", .03)
                    w.slab(m - 1.95, m + 1.95, v - .05, v + 1.0, "cream", out, out - .15)
                    w.slab(m - 1.95, m + 1.95, v - .1, v + .1, "cover_dk", out)
                    for c in (m - 1.95, m + 1.8):
                        w.slab(c, c + .15, v - .05, v + 1.0, "cream", out)
                else:
                    w.panel(m - 1.30, m + 1.30, v + .75, v + 2.50, "cream", .015)
                    w.slab(m - 1.36, m + 1.36, v + .62, v + .76, "cover_dk", .14)
                    w.panel(m - 1.18, m + 1.18, v + .85, v + 2.40, DARK[(k * 5 + i * 3) % 7], .03)
                    for c in (m - .4, m + .4):
                        w.panel(c - .03, c + .03, v + .85, v + 2.40, "steel", .04)
                    w.panel(m - 1.18, m + 1.18, v + 1.9, v + 1.95, "steel", .04)
        for i in range(cols + 1):
            u = min(max(col * i, .22), w.long - .22)
            w.case(u - .22, u + .22, foot, step, 0, .26, "cream")
        w.slab(-.1, w.long + .1, step, step + .9, "cream", .30, -.2, .03)
    up = mass(p, box(x0 + 4, z0 + 2.2, x1 - 2.2, z1), step, step + 2 * high + .4, "cover_dk")
    for name in "NE":
        w = up[name]
        panes(w, .5, w.long - .5, step, step + 2 * high, round(w.long / 3), 2, 2.0, 1.7, .8, "cream", 75)
        w.slab(-.1, w.long + .1, step + 2 * high + .2, step + 2 * high + .7, "cream", .4, -.2)
    p.box((7, 6, 4), (64, -28, step + 8.6), "cover_dk", .04)
    return p


def glass_tower():
    """The new one on the Séptima: dark blue glass in bands."""
    p = Part()
    x0, z0, x1, z1, top = 60.0, 38.0, 85.4, 61.0, 5.6 + 15 * 3.5
    walls = mass(p, box(x0, z0, x1, z1), 0, top, "blue_wood_dk")
    for name in "NES":
        w = walls[name]
        skin(w, 0, w.long, 5.6, top, round(w.long / 1.5), 15, "blue_wood_dk", "blue_wood", "steel_dk", .3, .07, .10, "iron_lt", 77, ("blue_wood_lt", "wall_blue_dk", "seat_dk"), 2, .06)
        w.panel(0, w.long, 0, 5.0, "ink", .01)
        w.slab(-.5, w.long + .5, 4.9, 5.7, "slab_c", 1.2, 0, .04)
        for k in range(round(w.long / 5) + 1):
            u = min(max(w.long * k / round(w.long / 5), .4), w.long - .4)
            w.slab(u - .4, u + .4, 0, 4.9, "stone", .7, 0, .04)
            if k:
                w.planks(u - 4.4, u - .7, .4, 3.0, k, .04, .55)
    return p


def gold_museum():
    """A blind box of pale stone that floats over dark glass, three steps before it."""
    p = Part()
    walls = mass(p, box(197, -126, 235, -76), 5.0, 14.5, "kerb")
    w = walls["W"]
    p.face([(197, 126, 5), (197, 76, 5), (208, 76, 5), (208, 126, 5)][::-1], "stone_dk")
    for k in range(1, 9):
        w.panel(w.long * k / 9, w.long * k / 9 + .05, 5, 14.5, "slab_a", .01)
    q = Front(p, (204, -126), (204, -76))
    q.panel(0, q.long, 0, 5, "seat_dk")
    for k in range(17):
        q.slab(q.long * k / 16 - .05, q.long * k / 16 + .05, 0, 5, "iron_lt", .08)
    for k in range(3):
        p.box((8 - k, 52, .17), (200 + k * .5, 101, KERB + .17 * k + .08), "slab_c", .01)
    w.words("MUSEO", 8, 6.6, 1.2, "cover_dk", .03)
    return p


def veracruz():
    """The white church beyond San Francisco: its gable, its portal of stone, its tiles."""
    p = Part()
    walls = mass(p, box(70, -137, 88.2, -118), 0, 8.4, "wall_white", None)
    for s, z0, z1 in ((1, -118, -127.5), (-1, -137, -127.5)):
        q = [(69.4, -z0 - s * .7, 8.2), (89, -z0 - s * .7, 8.2), (89, -z1, 13.2), (69.4, -z1, 13.2)]
        p.face(q if s > 0 else q[::-1], "brick_old")
    e = walls["E"]
    p.face([e.at(0, 8.4), e.at(e.long, 8.4), e.at(e.long / 2, 13.0)], "wall_white")
    for a, b in ((0, 9.5), (9.5, 19)):
        for k in range(12):
            u = a + (b - a) * (k + .5) / 12
            v = 8.1 + 5.0 * (1 - abs(u - 9.5) / 9.5)
            e.slab(u - .2, u + .2, v - .2, v + .1, "wood_dk", .55)
    e.slab(6.6, 12.4, 0, 5.6, "cream", .35, 0, .03)
    round_head(e, 9.5, .1, 4.6, 1.3, "wood_dk", .37)
    e.slab(6.2, 12.8, 5.6, 6.1, "cream", .6, 0, .03)
    e.slab(8.3, 10.7, 6.1, 8.3, "cream", .3, 0, .03)
    e.panel(0, e.long, 0, 1.4, "cream", .02)
    s = walls["S"]
    for u in (4, 9, 14):
        s.slab(u - .6, u + .6, 4.2, 5.8, "cream", .05)
        s.panel(u - .42, u + .42, 4.4, 5.6, "inside", .06)
    return p


def concrete_block():
    """Thirteen storeys of rough concrete behind the west end of the palace: deep bands,
    machines and an aerial on top."""
    p = Part()
    x0, z0, x1, z1, top = -24.0, -65.0, -5.0, -27.0, 45.0
    walls = mass(p, box(x0, z0, x1, z1), 0, top, "stone")
    for name in "ESW":
        w = walls[name]
        for k in range(12):
            v = 6.0 + 3.05 * k
            w.panel(.6, w.long - .6, v + .9, v + 2.6, "seat_dk", .02)
            w.slab(0, w.long, v - .5, v + .9, "stone" if k % 4 else "stone_dk", .5, 0, .03)
        for i in range(round(w.long / 3.4) + 1):
            u = min(max(w.long * i / round(w.long / 3.4), .3), w.long - .3)
            w.slab(u - .3, u + .3, 5.4, top, "stone_dk", .34)
        w.slab(-.1, w.long + .1, top - 1.6, top + .9, "stone_dk", .7, -.3, .04)
        shops(w, 0, w.long, round(w.long / 4.2), 130 + ord(name))
        w.slab(0, w.long, FIRST, 5.4, "stone_dk", .5, 0, .03)
    p.box((12, 20, 4), (-14, 46, top + 2), "stone_dk", .05)
    for x, y, h in ((-12, 40, 16), (-17, 50, 9)):
        bar(p, (x, y, top + 4), (x, y, top + 4 + h), .12, "steel_dk")
    return p


# -- along the Jiménez -----------------------------------------------------------------------------
def curved_row():
    """Eight storeys of dirty beige stone that follow the bend: small windows in pairs over
    black shop fronts two storeys high, and at the end a corner of glass with a green box."""
    p = Part()
    low, high, storeys = 7.3, 3.0, 6
    top = low + storeys * high
    for k, (a, b) in enumerate(zip(ROW, ROW[1:])):
        w = Front(p, a, b)
        long = w.long
        w.panel(0, long, low, top, "cream")
        w.panel(0, long, FIRST, low, "ink")
        n = max(1, round(long / 3.7))
        ground_floor(w, (a, b), FIRST, "ink", n, 80 + k, True)
        for i in range(n):                                               # shop windows of the upper floor
            u0, u1 = long * i / n + .25, long * (i + 1) / n - .25
            w.panel(u0, u1, FIRST + .4, low - .5, "seat_dk", .02)
            w.panel((u0 + u1) / 2 - .03, (u0 + u1) / 2 + .03, FIRST + .4, low - .5, "steel_dk", .03)
            if (i + k) % 3 == 1:
                w.panel(u0 + .3, u1 - .3, FIRST + .6, FIRST + 1.6, ("plate", "yellow", "bus_red")[(i + k) % 2], .034)
        w.slab(0, long, low - .35, low + .05, "cream_dk", .5, 0, .03)
        grime(w, 0, long, FIRST, low - .4, 180 + k, "iron_lt", 2.6, .04)
        if k == 3:                                                       # the corner of glass
            skin(w, long - 5.5, long, low, top + 1.2, 4, 6, "seat_dk", "zocalo_green", "steel_dk", .3, .08, .12, "steel", 83, ("glass", "glass_lt"))
            n, long = max(1, round((long - 5.5) / 3.3)), long - 5.5
        else:
            n = max(1, round(long / 3.3))
        for r in range(storeys):
            grime(w, .1, long - .1, low + r * high, low + (r + 1) * high - .1, 140 + 7 * k + r, "cream_dk", 1.5)
        panes(w, 0, long, low, top, n, storeys, .86, 1.45, .95, "cover_dk", 85 + k, .07, .55, "cream_dk")
        for i in range(n + 1):
            u = min(max(long * i / n, .2), long - .2)
            if i % 2 == 0:
                w.case(u - .24, u + .24, low, top, 0, .24, "cover")
        for r in range(1, storeys):
            w.panel(0, long, low + r * high - .06, low + r * high + .08, "cream_dk", .013)
        w.slab(-.05, long + .05, top, top + .5, "cream_dk", .55, -.2, .03)
        w.slab(-.05, long + .05, top + .5, top + 1.3, "cream", .10, -.25)
    e = Front(p, (-5.0, -11.0), (-5.0, -20.0))
    e.panel(0, e.long, 0, top, "cream_dk")
    shops(e, .2, e.long, 2, 89, True)
    skin(e, 0, 5, low, top + 1.2, 4, 6, "seat_dk", "zocalo_green", "steel_dk", .3, .08, .12, "steel", 84, ("glass", "glass_lt"))
    panes(e, 5, e.long, low, top, 1, storeys, .86, 1.45, .95, "cover_dk", 90, .07, .55)
    n = Front(p, (-5.0, -20.0), (-30.0, -20.0))
    n.panel(0, n.long, 0, top, "cover_dk")
    row(n, -5.4, -29.6, 7, 91)
    panes(n, 0, n.long, FIRST, top, 9, 7, 1.0, 1.4, .8, "cream", 92)
    outline = ROW + [(-5.0, -20.0), (-30.0, -20.0)]
    roof(p, outline, top)
    p.box((6.0, 6.0, 4.2), (-10.5, 9.5, top + 2.0), "green_wood_lt", .05, turn=Matrix.Rotation(math.radians(50), 3, "Z"))
    p.box((6.4, 6.4, .3), (-10.5, 9.5, top + 4.2), "steel_dk", 0, turn=Matrix.Rotation(math.radians(50), 3, "Z"))
    p.box((9, 6, 3), (-21, -3, top + 1.4), "cream_dk", .04, turn=Matrix.Rotation(math.radians(48), 3, "Z"))
    return p


def stone_house():
    """Pale stone blocks, a round corner, arches two storeys high below."""
    p = Part()
    arc = [(26.6, 13.9), (28.3, 14.5), (29.5, 15.7), (30.0, 17.4)]
    line = [(30.0, 36.0), *arc[::-1], (8.0, 16.5)]
    low, high, storeys = 7.6, 3.05, 7
    top = low + storeys * high
    for k, (a, b) in enumerate(zip(line, line[1:])):
        w = Front(p, a, b)
        long = w.long
        round_part = long < 3
        w.panel(0, long, 0, top, "cream")
        n = 1 if round_part else round(long / 2.9)
        for r in range(6):                                               # deep joints below
            w.panel(0, long, .9 + 1.1 * r, .96 + 1.1 * r, "cream_dk", .006)
        for i in range(n):
            m, half = long * (i + .5) / n, .62 if round_part else 1.02
            if i % 2 == 0 or round_part:
                round_head(w, m, .15, 6.3, half + .14, "wall_white_dk", .012, 1.0)
                round_head(w, m, .15, 6.1, half, "ink", .03, 1.0)
                w.panel(m - half, m + half, 3.3, 3.6, "cream_dk", .04)
                if not round_part:
                    w.shutter(m - half + .1, m + half - .1, KERB, 2.7, .03, "steel_dk", "zocalo_grey")
            else:
                w.panel(m - .5, m + .5, 1.3, 2.9, "seat_dk", .02)
                w.panel(m - .5, m + .5, 4.2, 5.9, "seat_dk", .02)
        ashlar(w, 0, long, low, top - .2, ("cover", "cream_dk", "wall_white_dk"), 160 + k, .12, .6, .005)
        grime(w, .1, long - .1, low, top, 170 + k, "cream_dk", 1.4)
        panes(w, 0, long, low, top, n, storeys, .92, 1.75, .75, "wall_white_dk", 95 + k, .12, 0, "cream_dk")
        for r in range(1, 4):
            for i in range(n):
                if (i + r) % 2 and not round_part:                       # small balconies of iron
                    m = long * (i + .5) / n
                    w.slab(m - .7, m + .7, low + 2 * r * high + .5, low + 2 * r * high + .6, "cream_dk", .42)
                    w.panel(m - .68, m + .68, low + 2 * r * high + .6, low + 2 * r * high + 1.3, "iron", .4)
        for v, out in ((low - .3, .12), (top - high - .15, .26), (top, .62)):
            w.slab(-.06, long + .06, v, v + .36, "wall_white_dk", out, -.1, .03)
        w.slab(0, long, top + .36, top + 1.3, "cream", .05, -.3)
    outline = line + [(8.0, 36.0)]
    s = Front(p, (8.0, 36.0), (30.0, 36.0))
    s.panel(0, s.long, 12, top, "cream_dk")
    panes(s, 1, 21, 12, top, 6, 5, 1.0, 1.4, .8, None, 99)
    roof(p, outline, top + .4)
    return p


def glass_row():
    """The long front of glass in the bend: nine floors of olive and grey panels, white
    blinds behind them, over a white ground floor."""
    p = Part()
    low, high, storeys = 5.0, 3.1, 9
    top = low + storeys * high
    for k, (b, a) in enumerate(zip(GLASS_ROW, GLASS_ROW[1:])):            # who looks at it has the Séptima at his left
        w = Front(p, b, a)
        long = w.long
        w.panel(0, long, FIRST, low, "bus_grey")
        cols = round(long / 1.5)
        rng = random.Random(100 + k)
        w.panel(0, long, low, top, "seat_dk", .01)
        for r in range(storeys):
            v = low + r * high
            for i in range(cols):
                u0, u1 = long * i / cols, long * (i + 1) / cols
                w.panel(u0, u1, v, v + 1.0, "olive" if (r * 5 + i // 4) % 7 else "monte", .03)
                if rng.random() < .72:
                    drop = rng.choice((.5, .9, 1.4, 1.8))
                    w.panel(u0 + .05, u1 - .05, v + 2.95 - drop, v + 2.95, "plate" if rng.random() < .7 else "bus_grey", .02)
            w.case(0, long, v - .05, v + .05, 0, .10, "stone")
        for i in range(cols + 1):
            u = min(max(long * i / cols, .05), long - .05)
            w.case(u - .035, u + .035, low, top, 0, .26 if i % 2 == 0 else .10, "steel_dk")
        w.slab(-.05, long + .05, top, top + 1.0, "bus_grey", .45, -.2, .03)
        w.slab(-.05, long + .05, low - .75, low, "stone_lt", 1.1, 0, .03)
        n = max(2, round(long / 3.6))
        ground_floor(w, (b, a), FIRST, "bus_grey", n, 110 + k)
        for i in range(n + 1):
            u = min(max(long * i / n, .3), long - .3)
            w.slab(u - .3, u + .3, 0, low, "stone_lt", .5, 0, .03)
    return p


# -- the Séptima to the south, and what is seen beyond the ends -----------------------------------------
HOUSE = (75.0, 61.0, 87.8, 72.4)                                         # the old house with a flat over its shops


def old_house(holes):
    """Three storeys of the republic: ochre, with cornices; shops below, flats above."""
    p = Part()
    walls = building(p, box(*HOUSE), 3, "ochre", {"E": dict(holes=holes, shops=[(61.1, 63.0, 1), (65.9, 72.3, 2)]), "N": {}, "S": {}, "W": {}}, seed=140)
    w = walls["E"]
    papers(w, w.to(71.5), w.to(66.5), .7, 1.8, 7, 141, .09)
    w.flag("ALQUILER", w.to(66.0), 4.6, "wall_blue", "plate", 1.5, .62)
    return p


def beyond():
    """The Séptima goes on past the barrier, and houses close the gaps between the blocks."""
    p = Part()
    building(p, box(72, 72.4, 87.8, 84), 6, "stone", {"E": dict(shops=[(72.6, 83.8, 3)]), "N": {}, "S": {}, "W": None}, seed=142)
    building(p, box(70, 84, 87.8, 104), 9, "brick", {"E": dict(shops=[(84.2, 103.8, 5)]), "N": {}, "S": {}, "W": None}, seed=143)
    building(p, box(112, 71.5, 128, 88), 8, "grid", {"W": dict(shops=[(71.7, 87.8, 4)]), "N": {}, "S": {}, "E": None}, seed=144)
    building(p, box(112, 88, 128, 106), 5, "rose", {"W": dict(shops=[(88.2, 105.8, 4)]), "N": {}, "S": {}, "E": None}, seed=145)
    building(p, box(24, 50, 46, 64), 6, "brick", {"N": dict(shops=[(24.2, 45.8, 5)]), "E": {}, "S": None, "W": {}}, seed=147)      # Carrera 8 goes on
    # Behind the corner block and beside the glass tower: a gate of planks between both.
    w = Front(p, (87.4, 38.2), (87.4, 34.2))
    w.panel(0, w.long, 0, 3.2, "wood_dk")
    w.planks(.1, w.long - .1, .1, 3.1, 146, .05, .30)
    back = Front(p, (85.2, 38.2), (85.2, 34.2))
    back.panel(0, back.long, 0, 9, "stone_dk")
    q = Front(p, (85.4, 61.0), (87.8, 61.0))
    q.panel(0, q.long, 0, 3, "stone_dk")
    return p


def blob(p, at, size, color, seed, flat=.62):
    """A lump of leaves with a few broad facets."""
    rng = random.Random(seed)
    rings = []
    for v, r in ((-.9, .42), (-.35, .92), (.3, .95), (.85, .48)):
        turn, n = rng.uniform(0, 1), 7
        rings.append([V(at) + V((size * r * rng.uniform(.88, 1.1) * math.cos(math.tau * (k + turn) / n), size * r * rng.uniform(.88, 1.1) * math.sin(math.tau * (k + turn) / n), size * flat * v)) for k in range(n)])
    p.loft(rings, color)


def park_tree(seed=1, tall=11.0, piece=None):
    """An old tree of the park: branched low, its crown round and full, of many lumps, dark
    below and lighter where the sky reaches it. `piece`: only its "trunk" or only its "crown",
    where leaves must not count as a roof."""
    p, rng = Part(), random.Random(seed)
    crown = Part() if piece else p
    fork = V((rng.uniform(-.2, .2), rng.uniform(-.2, .2), tall * .26))
    p.sweep([(math.cos(math.tau * k / 6) * .34, math.sin(math.tau * k / 6) * .34) for k in range(6)], [V((0, 0, -.1)), V((.04, .02, tall * .13)), fork], "trunk", up=(0, 1, 0), scale=[1.3, 1.0, .85])
    wide = tall * .30
    for ring, (count, far, high, size, color) in enumerate(((6, .92, .50, .155, "green_wood_dk"), (7, .98, .63, .165, "hill_d"), (5, .66, .78, .16, "monte"), (1, .05, .88, .17, "monte_lt"))):
        for k in range(count):
            a = math.tau * (k + .5 * (ring % 2)) / count + rng.uniform(-.25, .25)
            r = wide * far * rng.uniform(.84, 1.08)
            end = V((r * math.cos(a), r * math.sin(a), tall * high * rng.uniform(.95, 1.05)))
            if ring < 2 and k % 2 == 0:
                knee = fork.lerp(end, .5) + V((0, 0, -tall * .02))
                crown.sweep([(math.cos(math.tau * q / 5) * .16, math.sin(math.tau * q / 5) * .16) for q in range(5)], [fork, knee, end], "trunk", up=(0, 1, 0), scale=[1.0, .7, .35])
            blob(crown, end, tall * size * rng.uniform(.92, 1.14), color if (k + ring) % 3 else "monte", seed * 9 + ring * 10 + k, .86)
    blob(crown, (0, 0, tall * .62), wide * .80, "hill_d", seed * 9 + 77, .95)
    return crown if piece == "crown" else p


def palm(tall=2.2, fronds=13, long=3.0, seed=1, color=("hill_d", "monte", "green_wood_dk"), leaflets=12):
    """A palm: ringed trunk and arching ribs with narrow leaves on both sides, seen from
    above and from below."""
    p, rng = Part(), random.Random(seed)
    thick = .24 if tall < 4 else .17
    p.lathe([(thick * 1.25, -.1), (thick, tall * .25), (thick * .85, tall * .7), (thick * 1.0, tall)], 7, color="stone_dk" if tall > 4 else "wool", colors=["stone_dk", "stone", "stone_dk"] if tall > 4 else ["wool_dk", "trunk", "wool_dk"])
    top = V((0, 0, tall))
    for k in range(fronds):
        a, up = math.tau * k * .382, 1.55 - 1.15 * k / fronds                 # the inner ones stand, the outer ones hang
        d, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        far, c = long * rng.uniform(.82, 1.08), color[k % len(color)]
        spot = lambda t: top + d * far * (t * (1 - .12 * up)) + V((0, 0, far * (1.25 * up * t - (.55 + .62 * up) * t * t)))
        for i in range(4):
            u, v = spot(i / 4), spot((i + 1) / 4)
            r = side * .035 * (1 - i / 5)
            p.face([u - r, v - r * .7, v + r * .7, u + r], "leaf_dk")
            p.face([u + r, v + r * .7, v - r * .7, u - r], "leaf_dk")
        for i in range(leaflets):
            t = .16 + .84 * (i + .5) / leaflets
            q, r = spot(t - .028), spot(min(1, t + .028))
            size = far * .34 * math.sin(math.pi * (.18 + .74 * t)) * rng.uniform(.85, 1.1)
            for s in (-1, 1):
                tip = spot(t) + side * s * size * .82 + d * size * .5 - V((0, 0, size * .34))
                p.face([q, r, tip], c)
                p.face([r, q, tip], c)
    return p


def fruit_cart(color="bus_red", seed=1):
    """A seller's cart on bicycle wheels under a wide umbrella."""
    p, rng = Part(), random.Random(seed)
    p.box((1.9, .95, .10), (0, 0, .78), "wood_lt", .01)
    p.box((1.8, .88, .34), (0, 0, .60), ("cart_green", "wall_blue", "zocalo_red")[seed % 3], .02)
    for x in (-.62, .62):
        for y in (-.5, .5):
            p.lathe([(.36, -.02), (.36, .02), (.28, .02), (.28, -.02)], 10, (x, y, .36), "ink", axis="Y", caps=(False, False))
            p.box((.60, .02, .03), (x, y, .36), "steel_dk", 0)
            p.box((.03, .02, .60), (x, y, .36), "steel_dk", 0)
    for i in range(6):
        for j in range(2):
            c = rng.choice(("orange", "yellow", "cart_green", "bus_red_lt", "arepa", "flower_red"))
            if rng.random() < .85:
                p.box((.27, .38, .10), (-.75 + .3 * i, -.22 + .44 * j, .88), "wood", .01)
                p.box((.23, .34, rng.uniform(.06, .16)), (-.75 + .3 * i, -.22 + .44 * j, .95), c, .03)
    bar(p, (.1, 0, .8), (.1, 0, 2.55), .025, "steel_dk")
    n, rim, tip = 8, [], V((.1, 0, 2.62))
    for k in range(n):
        a = math.tau * k / n
        rim.append(V((.1 + 1.45 * math.cos(a), 1.45 * math.sin(a), 2.18)))
    for k in range(n):
        a, b = rim[k], rim[(k + 1) % n]
        c = color if k % 2 else ("flower_red" if color == "bus_red" else "plate")
        p.face([a, b, tip], c)
        p.face([b - V((0, 0, .02)), a - V((0, 0, .02)), tip - V((0, 0, .02))], c)
        p.face([a - V((0, 0, .18)), b - V((0, 0, .18)), b, a], c)
        p.face([b - V((0, 0, .18)), a - V((0, 0, .18)), a - V((0, 0, .001)), b - V((0, 0, .001))], c)
    return p


def crossing_light():
    """A traffic light of the centre: its post in yellow and black."""
    p = Part()
    for k in range(6):
        p.box((.16, .16, .45), (0, 0, .225 + .45 * k), "yellow" if k % 2 == 0 else "ink", .0)
    p.box((.12, .12, .6), (0, 0, 3.0), "ink")
    p.box((.36, .30, 1.05), (0, -.06, 3.55), "ink", .04)
    for k, c in enumerate(("red_light", "amber", "cart_green_dk")):
        p.lathe([(.11, 0), (.11, .03), (0, .031)], 8, (0, -.21, 3.88 - .32 * k), c, axis="Y", turn=Matrix.Rotation(math.pi, 3, "Z"))
    return p


def old_lamp(tall=7.4):
    """A black post with its two lanterns."""
    p = Part()
    p.lathe([(.26, 0), (.26, .5), (.15, .75), (.12, 1.4), (.085, 1.6), (.065, tall - .6)], 8, color="iron")
    p.box((1.5, .07, .09), (0, 0, tall - .5), "iron", .01)
    for x in (-.72, .72):
        p.lathe([(.05, tall - .5), (.17, tall - .28), (.24, tall + .22), (.28, tall + .24), (.05, tall + .46)], 6, (x, 0, 0), "iron", colors=["iron", "lamp", "iron", "iron"])
    return p


def bollard():
    p = Part()
    p.lathe([(.09, 0), (.09, .72), (.11, .74), (.11, .80), (.06, .88)], 7, color="iron")
    return p


def manhole():
    p = Part()
    p.lathe([(.40, 0), (.40, .012), (.33, .014), (0, .0141)], 10, color="iron_lt", colors=["stone_dk", "stone_dk", "iron_lt"])
    p.box((.42, .05, .004), (0, 0, .017), "iron", 0)
    p.box((.05, .42, .004), (0, 0, .017), "iron", 0)
    return p


def pillar_box(words, color="maroon", ink="plate", wide=1.5, tall=3.2):
    """One of the panels that stand before the palace, with letters of our own."""
    p = Part()
    p.box((wide, .16, tall), (0, 0, tall / 2 + .12), color, .02)
    p.box((wide * 1.05, .4, .14), (0, 0, .07), "stone_dk", .01)
    for s in (-1, 1):
        place = kit.frame((0, s * .085, tall * .82), (-s, 0, 0), (0, 0, 1))
        kit.text(p, words, min(.24, (wide - .3) / (len(words) * .85)), place, ink, weight=1.3)
        p.face([(x * -s, s * .083, z) for x, z in ((-wide * .36, tall * .22), (wide * .36, tall * .22), (wide * .36, tall * .66), (-wide * .36, tall * .66))], ink)
        for k in range(3):
            p.face([(x * -s, s * .086, z) for x, z in ((-wide * .3 + wide * .2 * k, tall * .26), (-wide * .14 + wide * .2 * k, tall * .26), (-wide * .14 + wide * .2 * k, tall * (.36 + .08 * k)), (-wide * .3 + wide * .2 * k, tall * (.36 + .08 * k)))], color)
    return p


def pools(points, half=1.25, edge=.55, seed=4):
    """The water of the Jiménez: long basins that come down in steps between rough stones,
    crossed every so often by broad slabs. The palms stand in some of them."""
    p, rng, k = Part(), random.Random(seed), 0
    for a, b in zip(points, points[1:]):
        w = Front(p, a, b)
        count = max(1, round(w.long / 4.2))
        for i in range(count):
            u0, u1 = w.long * i / count, w.long * (i + 1) / count
            if k % 5 == 4:
                for j in range(3):
                    w.slab(u0 + (u1 - u0) * j / 3 + .02, u0 + (u1 - u0) * (j + 1) / 3 - .02, -.02, KERB + .03, "slab_a" if j % 2 else "stone_lt", half + edge, -half - edge, .015)
            else:
                level = KERB - .02 - .022 * (k % 5)
                p.face([w.at(u0, level, half), w.at(u1, level, half), w.at(u1, level, -half), w.at(u0, level, -half)], "glass" if k % 2 else "glass_lt")
                w.slab(u1 - .22, u1, -.02, level + .03, "stone_dk", half, -half, .02)
                for s in (-1, 1):
                    u = u0
                    while u < u1 - .2:
                        long = min(rng.uniform(.5, 1.0), u1 - u)
                        lo, hi = sorted((s * (half - rng.uniform(0, .12)), s * (half + edge)))
                        w.slab(u + .015, u + long - .015, -.02, KERB + rng.uniform(.10, .20), rng.choice(("stone", "stone_lt", "stone_dk", "cover", "slab_b")), hi, lo, .03)
                        u += long
            k += 1
    return p


def station_east():
    """The stop before the bank: a low roof on posts between glass, on a platform."""
    p = Part()
    p.box((46, 3.6, .55), (23, 0, .42), "slab_a", .02)
    p.box((44, 4.4, .22), (23, 0, 3.6), "steel", .04)
    for s in (-1, 1):
        w = Front(p, (1.0, -s * 1.7), (45, -s * 1.7)) if s < 0 else Front(p, (45, -s * 1.7), (1.0, -s * 1.7))
        for k in range(12):
            u = w.long * k / 11
            w.slab(max(0, u - .06), min(w.long, u + .06), .7, 3.5, "bus_red" if k % 5 == 0 else "steel_dk", .05, -.07)
        p.face([w.at(0, .95), w.at(w.long, .95), w.at(w.long, 2.9), w.at(0, 2.9)], "glass_lt", GLASS)
        w.slab(0, w.long, .7, 1.0, "bus_grey", .03, -.05)
        w.slab(0, w.long, 2.95, 3.5, "bus_red", .14, 0, .02)
        w.words("MUSEO DEL ORO", w.long / 2, 3.22, .36, "plate", .15, weight=1.3)
    for k in range(4):
        p.box((2.2, .4, .08), (7 + 9 * k, 1.1, 1.12), "steel_dk", .01)
    return p


def steel_bin():
    p = Part()
    p.lathe([(.21, .22), (.23, .95), (.20, .95), (.18, .3)], 9, color="steel_dk", caps=(True, True))
    for s in (-1, 1):
        bar(p, (s * .27, 0, 0), (s * .27, 0, 1.0), .025, "iron_lt")
    return p


def town_ball(r=1.62):
    """A great ball made of little house fronts, which stands beside the tower: ours, in the
    place and of the size of the one they put there."""
    p, rng = Part(), random.Random(6)
    c = V((0, 0, r + .1))
    colors = ("cream", "wall_white_dk", "cover", "stone_lt", "zocalo_red", "wall_ochre_dk", "stone")
    rings = 7
    for i in range(rings):
        a0, a1 = -math.pi / 2 + math.pi * i / rings, -math.pi / 2 + math.pi * (i + 1) / rings
        n = max(4, round(13 * math.cos((a0 + a1) / 2)))
        for k in range(n):
            t0, t1 = math.tau * (k + i % 2 * .5) / n, math.tau * (k + 1 + i % 2 * .5) / n
            q = lambda t, a, s=r: c + V((math.cos(t) * math.cos(a), math.sin(t) * math.cos(a), math.sin(a))) * s
            p.face([q(t0, a0), q(t1, a0), q(t1, a1), q(t0, a1)] if 0 < i < rings - 1 else ([q(t0, a0), q(t1, a1), q(t0, a1)] if i == 0 else [q(t0, a0), q(t1, a0), q(t0, a1)]), rng.choice(colors))
            for u in (.3, .7):
                for v in (.32, .68):
                    m0, m1, b0, b1 = t0 + (t1 - t0) * (u - .11), t0 + (t1 - t0) * (u + .11), a0 + (a1 - a0) * (v - .12), a0 + (a1 - a0) * (v + .12)
                    if 0 < i < rings - 1:
                        p.face([q(m0, b0, r * 1.01), q(m1, b0, r * 1.01), q(m1, b1, r * 1.01), q(m0, b1, r * 1.01)], "seat_dk")
    p.box((2.0, 1.4, .22), (0, 0, .11), "stone_dk", .02)
    return p
