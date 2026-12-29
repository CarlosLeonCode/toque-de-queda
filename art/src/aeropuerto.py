"""El Dorado, Terminal 1, as it stands in Bogotá, for the last chapter.

Measured on photos against people, cars and the camera of the street car. All in the metres
of build_aeropuerto.py's plan: x to the south-east, z to the south-west (y = -z here), and 0
is the road of the departures bridge. What the public sees is built after the real place; the
drawing of the letters, the airlines, the shops and the notices are ours.
"""
import math
import random

import calle
import kit
from ayuelos import SQUARE, Wall, bar
from kit import GLASS, GLOW, Matrix, Part, Vector

V = Vector
K = calle.KERB                   # the pavement and every floor of the terminal
APRON = -4.8                     # the ground of the aircraft
UNDER = -6.5                     # the car park below the bridge
SILL = APRON + 3.4               # the door of the aircraft
GLASS_Z, BACK_Z = -18, -106      # the front and the side of the apron
WEST, EAST = -30, 56             # the straight part of the front
ROUND = 54                       # radius of its corner, over the glass
SOUTH = 92                       # where the other arm ends
TALL, EDGE, TOP = 12.0, 13.2, 16.8  # head of the glass, and the edge of the roof
BAY = 15.0

# The palette is full: these take the places of colours of skin, clothes and old houses that
# nothing here uses. The models of people and cars bring their own.
EXTRA = {
    "skin": ("roof", "CFD5D3"), "skin_dk": ("roof_b", "BDC6C6"), "skin_lt": ("roof_dk", "8E9BA3"), "flesh": ("soffit", "3B4653"), "flesh_dk": ("soffit_dk", "2A333F"), "bruise": ("ceil", "414B57"), "bone": ("ceil_lt", "515D6A"),
    "hair": ("column", "8FA1AE"), "hair_lt": ("column_dk", "6C8090"), "gum": ("oak", "C98A45"), "eye": ("oak_dk", "9F6A33"), "wool": ("oak_lt", "DFAB66"), "wool_dk": ("gold", "E6B038"), "wool_lt": ("gold_dk", "B8832A"),
    "wool_red": ("tile_f", "716C64"), "wool_blue": ("tile_g", "6B665F"), "felt": ("band", "BFA877"), "felt_lt": ("band_dk", "49464A"), "felt_band": ("carpet", "555A66"), "shirt": ("carpet_dk", "434853"), "shirt_dk": ("olive", "68743F"),
    "trouser": ("olive_dk", "4A5530"), "trouser_dk": ("olive_lt", "87935A"), "trouser_lt": ("concrete", "B4AC9A"), "shoe": ("concrete_b", "A69D8B"), "shoe_sole": ("concrete_dk", "8A8272"), "apron": ("sea", "3C8C86"), "knit": ("sea_lt", "79B9AE"),
    "knit_dk": ("violet", "5D3192"), "skirt": ("violet_dk", "43226E"), "skirt_dk": ("way_green", "15794A"), "hair_grey": ("way_blue", "1F6FC4"), "arepa": ("crimson", "B81F33"), "arepa_dk": ("crimson_dk", "8C1526"), "adobe": ("white", "F4F3EC"), "adobe_dk": ("white_dk", "DDDDD5"),
    "wall_green": ("tile_w", "7B756B"), "wall_green_dk": ("tile_j", "4C4843"),
    "wall_terra": ("epoxy", "7FA38F"), "wall_terra_dk": ("epoxy_dk", "6C907E"),
}
LIT = 3                          # what shines with the first of the lamps that have power
C = .9
MORE = {                         # letters that the kit does not have
    "K": (4, [[(0, 0), (0, 6)], [(4, 6), (0, 2.6)], [(1.5, 3.8), (4, 0)]]),
    "W": (5, [[(0, 6), (1.1, 0), (2.5, 4.4), (3.9, 0), (5, 6)]]),
    "9": (4, [[(0, 0), (4 - C, 0), (4, C), (4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, 3 + C), (C, 3), (4, 3)]]),
    ".": (0, [[(0, 0), (0, .5)]]), ":": (0, [[(0, 1), (0, 1.5)], [(0, 3.8), (0, 4.3)]]), "/": (2.6, [[(0, -.4), (2.6, 6.4)]]),
    ">": (3, [[(0, 5.4), (3, 3), (0, .6)]]), "<": (3, [[(3, 5.4), (0, 3), (3, .6)]]), "+": (3.4, [[(0, 3), (3.4, 3)], [(1.7, 1.3), (1.7, 4.7)]]),
    "^": (4, [[(0, 3.4), (2, 6), (4, 3.4)], [(2, 5.4), (2, 0)]]), "!": (0, [[(0, 0), (0, .5)], [(0, 1.9), (0, 6)]]),
}


def colours():
    """Before the zone builds its palette, and before anything is modelled."""
    if "soffit" in kit.PALETTE:
        return
    table = [EXTRA.get(name, (name, value)) for name, value in kit.PALETTE.items()]
    kit.PALETTE.clear()
    kit.PALETTE.update(table)
    kit.NAMES[:] = list(kit.PALETTE)
    g = kit.GLYPHS
    for char, glyph in MORE.items():
        g.setdefault(char, glyph)
    for char, plain, x in (("Á", "A", 2), ("Ó", "O", 2), ("Ú", "U", 2)):
        g.setdefault(char, (g[plain][0], g[plain][1] + [[(x - .5, 7.3), (x + .5, 8.3)]]))
    g.setdefault("Ñ", (4, g["N"][1] + [[(.8, 7.5), (3.2, 7.9)]]))


# -- small tools --------------------------------------------------------------------------
def P(x, z, y=0.0):
    return V((x, -z, y))


def flat(part, x0, z0, x1, z1, y, color, down=False, slot=0):
    ring = [P(x0, z1, y), P(x1, z1, y), P(x1, z0, y), P(x0, z0, y)]
    return part.face(ring[::-1] if down else ring, color, slot)


def wall(part, x0, z0, x1, z1, base=0.0):
    """A wall between two spots of the plan, seen from the side on which x0, z0 is at the left."""
    return Wall(part, (x0, -z0), (x1, -z1), base)


def block(part, x, z, y, w, d, h, color, soft=0.0, turn=0.0, taper=(1, 1), slot=0):
    """A box standing on `y`: w along x, d along z."""
    return part.box((w, d, h), (x, -z, y + h / 2), color, soft, turn=Matrix.Rotation(math.radians(turn), 3, "Z") if turn else None, taper=taper, slot=slot)


def pillar(part, x, z, y0, y1, r, color, sides=10, top=None):
    return part.lathe([(r, y0), (top or r, y1)], sides, (x, -z, 0), color)


def rod(part, a, b, r, color):
    """A thin bar between two points of the plan (x, z, y)."""
    bar(part, P(*a), P(*b), r, color)


def two_sided(part, points, color, slot=0):
    part.face(points, color, slot)
    part.face(points[::-1], color, slot)


def board(part, x, z, y, wide, high, turn, words, ground, ink, size=None, deep=.08, edge=None, slot=0):
    """A sign that looks towards +z when turn is 0; `y` is its lower edge. `words`: one line, or
    several with "|" between them."""
    m = Matrix.Translation(P(x, z, y)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    w = Wall(part, (0, 0), (1, 0))
    r = m.to_3x3()
    w.a, w.u, w.n = m @ V((-wide / 2, 0, 0)), r @ V((1, 0, 0)), r @ V((0, -1, 0))
    if edge:
        w.slab(-.05, wide + .05, -.05, high + .05, edge, deep / 2 - .01, -deep / 2)
    w.slab(0, wide, 0, high, ground, deep / 2, -deep / 2 + .005, slot=slot)
    lines = words.split("|")
    for n, line in enumerate(lines):
        if line.strip():
            each = min(size or 9, high / len(lines) * .56, (wide - .12) / max(1, length(line)))
            w.words(line, wide / 2, high * (1 - (n + .5) / len(lines)), each, ink, deep / 2 + .006, 1.25, slot=slot)
    return w


def length(words, weight=1.25, gap=1.7):
    """How wide some words are, in heights of a letter."""
    return (sum(kit.GLYPHS[c][0] + gap + weight for c in words) - gap - weight) / (6 + weight)


# -- the line of the front ----------------------------------------------------------------
ARC = ROUND * math.pi / 2
LONG = (EAST - WEST) + ARC + (SOUTH - (GLASS_Z + ROUND))


def front(s, d=0.0, y=0.0):
    """A spot `s` metres along the glass, from its east end, and `d` before it, on the road's side."""
    if s <= EAST - WEST:
        return P(EAST - s, GLASS_Z + d, y)
    s -= EAST - WEST
    if s <= ARC:
        a = s / ROUND
        r = ROUND - d
        return P(WEST - r * math.sin(a), GLASS_Z + ROUND - r * math.cos(a), y)
    return P(WEST - ROUND + d, GLASS_Z + ROUND + s - ARC, y)


def steps(a, b, fine=4.0, straight=None):
    """Values of s between two, finer around the corner."""
    marks, s = [a], a
    while s < b - 1e-6:
        inside = EAST - WEST - 1e-6 <= s < EAST - WEST + ARC - 1e-6
        step = fine if inside or straight is None else straight
        stop = b if inside else (EAST - WEST if s < EAST - WEST - 1e-6 else b)
        if inside:
            stop = min(b, EAST - WEST + ARC)
        s = min(s + step, stop)
        if stop - s < step * .25:
            s = stop
        marks.append(s)
    return marks


def ribbon(part, marks, d0, y0, d1, y1, color, slot=0, flip=False, colors=None):
    """Faces between two lines that follow the front."""
    for n, (s, t) in enumerate(zip(marks, marks[1:])):
        ring = [front(s, d0, y0), front(t, d0, y0), front(t, d1, y1), front(s, d1, y1)]
        part.face(ring[::-1] if flip else ring, colors[n % len(colors)] if colors else color, slot)


# -- outside --------------------------------------------------------------------------------
BAYS = 15
DOORS = {n: LONG * (k + .5) / BAYS for n, k in ((5, 2), (6, 4), (7, 7), (8, 9), (9, 13))}      # number: its place along the front
DOOR = LONG / BAYS / 2                                          # width of its portal: two panes


def sheen(u, i, rows=5):
    """What a pane reflects: the eave above, and clouds that pass slantwise."""
    if i >= rows - 1:
        return "glass"
    v = math.sin(u * .17 + i * .55) + .6 * math.sin(u * .071 - i * .8 + 1.3)
    return "sea_lt" if v > 1.05 else "sea" if v > -.25 else "glass"


def facade(s0=0.0, s1=LONG, openings=(5,)):
    """The glass between its columns, with the doors. `openings`: whose leaves are pieces."""
    part = Part()
    bays = round((s1 - s0) / (LONG / BAYS))
    rows = 5
    for k in range(bays + 1):                                   # the columns, a little before the glass
        s = s0 + (s1 - s0) * k / bays
        way, n = (front(s + .1) - front(s - .1)).normalized(), front(s, 1) - front(s, 0)
        turn = Matrix((way, n, V((0, 0, 1)))).transposed()
        at = front(s, .15)
        part.box((.75, .95, EDGE - .6), (at.x, at.y, (EDGE - .6) / 2), "column", .05, turn=turn)
        part.box((.95, 1.15, .5), (at.x, at.y, K + .25), "column_dk", .04, turn=turn)
    for k in range(bays):
        a, b = s0 + (s1 - s0) * k / bays, s0 + (s1 - s0) * (k + 1) / bays
        for j in range(4):
            s, t = a + (b - a) * j / 4, a + (b - a) * (j + 1) / 4
            w = Wall(part, front(t)[:2], front(s)[:2], 0)       # seen from the road, left is the far end
            door = next((d for d, at in DOORS.items() if s < at + DOOR / 2 - .1 and t > at - DOOR / 2 + .1), None)
            for i in range(rows):
                v0, v1 = K + (TALL - K) * i / rows, K + (TALL - K) * (i + 1) / rows
                if door and i < 1:
                    continue
                if door and i == 1:
                    v0 = 3.62
                w.panel(.03, w.long - .03, v0 + .05, v1 - .05, sheen((s + t) / 2, i), .0, GLASS)
                w.slab(0, w.long, v1 - .06, v1 + .06, "roof_b", .10, -.10)
            w.slab(-.04, .04, K if not door else 3.6, TALL, "roof_b", .07, -.07)
            if not door:
                w.slab(0, w.long, K, K + .12, "roof_b", .08, -.08)
    for number, s in DOORS.items():
        if s0 <= s <= s1:
            portal(part, s, number, number in openings)
    return part


def portal(part, s, number, open_):
    """A pale frame with a golden strip that says where it leads."""
    a, b = front(s + DOOR / 2), front(s - DOOR / 2)
    w = Wall(part, a[:2], b[:2], 0)
    long = w.long
    for u0, u1 in ((0, .55), (long - .55, long)):
        w.slab(u0, u1, 0, 3.62, "white", 1.1, -.5, .02)
    w.slab(0, long, 3.0, 3.62, "white", 1.1, -.5, .02)
    w.panel(.10, long - .10, 3.10, 3.50, "gold_dk", 1.108)
    w.words("SALIDAS / DEPARTURES", long * .44, 3.30, .20, "white", 1.114)
    w.slab(long - .70, long - .24, 3.08, 3.52, "ink", 1.13, 1.0)
    w.words(str(number), long - .47, 3.30, .28, "gold", 1.14, 1.5)
    if not open_:                                               # its leaves are shut, and dark behind
        for k in range(4):
            u = .55 + (long - 1.1) * k / 4
            w.panel(u + .05, u + (long - 1.1) / 4 - .05, K + .08, 2.96, "glass", .0, GLASS)
            w.slab(u, u + .05, K, 3.0, "column_dk", .04, -.04)
            w.slab(u, u + (long - 1.1) / 4, K, K + .08, "column_dk", .04, -.04)


def leaf(wide=1.30, tall=2.82, broken=False):
    """One sliding leaf of glass, from its left foot."""
    part = Part()
    w = Wall(part, (0, 0), (wide, 0), 0)
    for u0, u1, v0, v1 in ((0, .06, 0, tall), (wide - .06, wide, 0, tall), (0, wide, 0, .10), (0, wide, tall - .08, tall), (0, wide, 1.02, 1.08)):
        w.slab(u0, u1, v0, v1, "column_dk", .025, -.025)
    if broken:
        two_sided(part, [w.at(.06, .1), w.at(.7, .1), w.at(.42, .5), w.at(.06, .8)], "glass", GLASS)
        two_sided(part, [w.at(wide - .06, 1.08), w.at(wide - .06, 2.7), w.at(.5, 2.7), w.at(.8, 1.9)], "glass", GLASS)
    else:
        w.panel(.06, wide - .06, .1, tall - .08, "glass", 0, GLASS)
        w.panel(.30, wide - .30, 1.40, 1.46, "white", .012)
        part.face([w.at(wide - .06, .1), w.at(.06, .1), w.at(.06, tall - .08), w.at(wide - .06, tall - .08)], "glass", GLASS)
    return part


def roof(seed=4):
    """The great roof: a thick edge of pale panels that sweeps round the corner, dark and smooth
    below, and a sharp end towards each side."""
    part, rng = Part(), random.Random(seed)
    marks = steps(0, LONG, 3.0, 5.0)
    # Below: from the head of the glass out to the edge.
    ribbon(part, marks, -.2, TALL + .02, 5.2, 12.6, "soffit", colors=("soffit",))
    ribbon(part, marks, 5.2, 12.6, 10.35, EDGE, "soffit", colors=("soffit",))
    # Its top, down to the apron.
    ribbon(part, marks, 9.9, TOP, -12, TOP + .3, "roof_b", colors=("roof_b", "roof"))
    ribbon(part, marks, -12, TOP + .3, -46, 13.4, "roof_dk", colors=("roof_dk", "roof_b"))
    ribbon(part, marks, -46, 13.4, -88.6, 9.2, "roof_dk", colors=("roof_dk", "roof_b", "roof_b"))
    # Its edge, in three rows of panels with dark joints.
    ends = {}
    rows = ((EDGE, 10.35, 14.75, 10.50), (14.75, 10.50, 15.80, 10.30), (15.80, 10.30, TOP, 9.9))
    count = round(LONG / 2.1)
    for k in range(count):
        s, t = LONG * k / count, LONG * (k + 1) / count
        part.face([front(t, 10.30, EDGE), front(s, 10.30, EDGE), front(s, 10.45, 14.75), front(t, 10.45, 14.75)], "soffit_dk")
        for n, (y0, d0, y1, d1) in enumerate(rows):
            g = .022
            part.face([front(t - g, d0 + .02, y0 + g), front(s + g, d0 + .02, y0 + g), front(s + g, d1 + .02, y1 - g), front(t - g, d1 + .02, y1 - g)], rng.choices(("roof", "roof_b"), (5, 1))[0])
    ribbon(part, marks, 10.48, 14.75, 9.85, TOP - .02, "soffit_dk", flip=True)
    # The points in which it ends: over the last bay the edge goes on, the back does not.
    for s, sign, reach in ((0, -1, 11.0), (LONG, 1, 15.0)):
        way = (front(LONG, 0) - front(LONG - 1, 0)).normalized() * reach if sign > 0 else V((reach, 0, 0))
        low, high = front(s, 10.35, EDGE), front(s, 9.9, TOP)
        tip0, tip1 = low + way, high + way * 1.04 + V((0, 0, .5))
        back0, back1 = front(s, -14, TALL + .02), front(s, -14, TOP + .3)
        mid = front(s, -.2, TALL + .02)
        faces = [([low, tip0, mid], "soffit"), ([mid, tip0, back0], "soffit_dk"), ([high, tip1, back1], "roof"), ([back0, tip0, tip1, back1], "roof_b")]
        for ring, color in faces:
            f = part.face(ring, color)
            f.normal_update()
            up = f.normal.z
            if (color.startswith("soffit") and up > 0) or (color == "roof" and up < 0) or (color == "roof_b" and f.normal.dot(way) < 0):
                f.normal_flip()
        long = (tip0 - low).length
        for k in range(round(long / 2.1)):
            a, b = k / round(long / 2.1), (k + 1) / round(long / 2.1)
            for u0, u1, color in ((0, .42, "roof"), (.44, .71, "roof_b"), (.73, 1, "roof")):
                q = lambda t, u: (low.lerp(tip0, t)).lerp(high.lerp(tip1, t), u)
                ring = [q(a + .008, u0), q(b - .008, u0), q(b - .008, u1), q(a + .008, u1)]
                f = part.face(ring, color)
                f.normal_update()
                out = front(s, 1) - front(s, 0)
                if f.normal.dot(out) < 0:
                    f.normal_flip()
    # Lights in the soffit that nobody switches on, and the grilles beside every column.
    for k in range(round(LONG / BAY) + 1):
        s = min(LONG - 1.2, max(1.2, LONG * k / round(LONG / BAY)))
        for d in (2.4, 7.4):
            c = front(s, d, 12.0 + d * .115)
            part.lathe([(.16, -.04), (.13, .02)], 8, (c.x, c.y, c.z + .02), "lens")
        if s + 4 < LONG:
            a, b, c, d = front(s + 2.2, 2.0, 12.17), front(s + 4.6, 2.0, 12.17), front(s + 4.6, 3.1, 12.31), front(s + 2.2, 3.1, 12.31)
            part.face([a, b, c, d], "roof_dk")
    return part


def railing(part, path, y=K, tall=1.0, bars=4, post=1.9, color="steel"):
    """Steel rails before the glass and around holes: points of the plan (x, z)."""
    points = [P(x, z, y) for x, z in path]
    for a, b in zip(points, points[1:]):
        for k in range(bars):
            h = V((0, 0, tall * (1 - k * .24)))
            bar(part, a + h, b + h, .035 if k == 0 else .022, color)
        count = max(1, round((b - a).length / post))
        for i in range(count + 1):
            p = a.lerp(b, i / count)
            bar(part, p, p + V((0, 0, tall)), .03, "steel_dk")


def yellow_rail(points, seed=1, bars=2, broken=()):
    """The barrier of the bridge: yellow tubes on square posts over a kerb of concrete.
    `points`: (x, z, y), the floor under it; the road lies at the left of whoever walks along it."""
    part, rng = Part(), random.Random(seed)
    path = [P(*p) for p in points]
    for a, b in zip(path, path[1:]):
        flat_way = (b - a).normalized()
        side = V((-flat_way.y, flat_way.x, 0)).normalized()
        turn = Matrix((flat_way, side, flat_way.cross(side))).transposed()
        part.box(((b - a).length + .02, .42, .34), (a + b) / 2 + V((0, 0, .17)), "concrete", .04, turn=turn)
        for k in range(bars):
            h = V((0, 0, .72 + .34 * k))
            part.sweep([(.062 * math.cos(t), .062 * math.sin(t)) for t in (0, 1.05, 2.09, 3.14, 4.19, 5.24)], [a + h + side * .10, b + h + side * .10], rng.choice(("yellow", "yellow", "yellow_dk")), caps=(False, False))
    total, spots = 0, []
    for a, b in zip(path, path[1:]):
        n = max(1, round((b - a).length / 2.0))
        spots += [(a.lerp(b, i / n), (b - a).normalized()) for i in range(n)]
    spots.append((path[-1], (path[-1] - path[-2]).normalized()))
    for p, way in spots:
        turn = Matrix.Rotation(math.atan2(way.y, way.x), 3, "Z")
        part.box((.20, .17, .92), p + V((0, 0, .34 + .46)), "yellow", .02, turn=turn)
        part.box((.32, .30, .04), p + V((0, 0, .36)), "yellow_dk", turn=turn)
    return part


def lamp_twin(tall=10.5):
    """The posts of the bridge: a stem and two curved arms, one higher than the other."""
    part = Part()
    part.box((.5, .5, .16), (0, 0, .08), "concrete", .03)
    part.lathe([(.13, .1), (.10, tall * .62), (.085, tall * .74)], 8, (0, 0, 0), "steel")
    for side, high, reach in ((1, tall, 2.1), (-1, tall - .9, 1.7)):
        low = tall * .70
        path = [V((0, 0, low)), V((side * reach * .10, 0, low + (high - low) * .45)), V((side * reach * .36, 0, low + (high - low) * .80)), V((side * reach * .72, 0, high - .06)), V((side * reach, 0, high + .02))]
        part.sweep([(.05, .05), (-.05, .05), (-.05, -.05), (.05, -.05)], path, "steel", up=(0, 1, 0))
        head = V((side * (reach + .38), 0, high + .02))
        part.box((.95, .26, .10), head, "steel_dk", .03)
        part.box((.60, .18, .03), head - V((0, 0, .06)), "lens")
    return part


def dorado():
    """The name over its portal, in broad plain letters of our own: nothing of the real mark is
    in them. Looks towards +z at turn 0; 19 m wide."""
    part = Part()
    w = Wall(part, (-9.5, 0), (9.5, 0), 0)
    w.slab(0, 1.3, 0, 5.1, "white", .8, -.5, .03)               # the portal
    w.slab(0, 19, 5.1, 6.35, "white", .8, -.5, .03)
    w.words("SALIDAS     DEPARTURES", 9.6, 5.72, .62, "ink", .815, 1.3)
    for u in (16.6, 17.3):                                      # leaning struts at its other end
        bar(part, w.at(u - .5, 0, .3), w.at(u + .15, 5.1, .1), .16, "roof")
    # Letters as wide as they are tall, cut out of a sheet a hand thick.
    x, y, h, t = 1.6, 6.55, 1.55, .36

    def plate_(rings):
        for ring in rings:
            f0, f1 = [w.at(u, v, .30) for u, v in ring], [w.at(u, v, .02) for u, v in ring]
            part.face(f0, "gold")
            for a, b, c, d in zip(f0, f0[1:] + f0[:1], f1[1:] + f1[:1], f1):
                part.face([d, c, b, a], "gold_dk")
    R = lambda a, b, c, d: [(a, b), (c, b), (c, d), (a, d)]
    e = 1.75
    plate_([R(x, y, x + t, y + h), R(x + t, y, x + e, y + .30), R(x + t, y + .62, x + e * .92, y + .92), R(x + t, y + h - .30, x + e, y + h)])
    x += e + .28
    plate_([R(x, y, x + t, y + h), R(x + t, y, x + 1.45, y + .30)])
    x += 1.45 + .30
    x += .75                                                    # between the two words
    for char, wd in (("D", 1.80), ("O", 1.85), ("R", 1.75), ("A", 1.80), ("D", 1.80), ("O", 1.85)):
        q = .30                                                # corners cut off
        side = t
        if char in "OD":
            c0 = 0 if char == "D" else q
            plate_([[(x, y + c0), (x + c0, y), (x + side, y + .3 if c0 else y), (x + side, y + h - .3 if c0 else y + h), (x + c0, y + h), (x, y + h - c0)] if c0 else R(x, y, x + side, y + h),
                    [(x + (c0 or side), y), (x + wd - q, y), (x + wd - side, y + .30), (x + side, y + .30)],
                    [(x + side, y + h - .30), (x + wd - side, y + h - .30), (x + wd - q, y + h), (x + (c0 or side), y + h)],
                    [(x + wd - side, y + .30), (x + wd - q, y), (x + wd, y + q), (x + wd, y + h - q), (x + wd - q, y + h), (x + wd - side, y + h - .30)]])
        elif char == "R":
            plate_([R(x, y, x + side, y + h), R(x + side, y + h - .30, x + wd - q, y + h), R(x + side, y + .50, x + wd - q, y + .78),
                    [(x + wd - q, y + .50), (x + wd, y + .72), (x + wd, y + h - q), (x + wd - q, y + h)], [(x + .85, y + .50), (x + 1.25, y), (x + 1.72, y), (x + 1.30, y + .50)]])
        else:
            plate_([[(x, y), (x + side, y), (x + side, y + h - .30), (x + q, y + h), (x, y + h - q)], [(x + wd - side, y), (x + wd, y), (x + wd, y + h - q), (x + wd - q, y + h), (x + wd - side, y + h - .30)],
                    [(x + side, y + h - .30), (x + wd - side, y + h - .30), (x + wd - q, y + h), (x + q, y + h)], R(x + side, y + .42, x + wd - side, y + .70)])
        x += wd + .24
    for u in (2.4, 5.2, 8.3, 11.6, 14.8):                       # what holds them
        w.slab(u, u + .07, 6.35, 6.62, "column_dk", .2, .1)
    return part


def bridge_road():
    """Pavement, road, island and the far carriageway where they turn: the straight part is
    ground of the zone."""
    part = Part()
    a, b = EAST - WEST, LONG + 26
    marks = steps(a, LONG, 3.0, 6.0)
    ribbon(part, marks, 0, K, 10, K, "slab_a", flip=True, colors=("slab_a", "slab_c", "slab_a", "slab_b"))
    ribbon(part, marks, 10, K, 10, 0, "kerb", flip=True)
    ribbon(part, marks, 10, 0, 22, 0, "asphalt", flip=True)
    ribbon(part, marks, 22, 0, 22, K, "kerb", flip=True)
    ribbon(part, marks, 22, K, 27.5, K, "slab_c", flip=True, colors=("slab_c", "slab_a", "kerb"))
    ribbon(part, marks, 27.5, K, 27.5, 0, "kerb", flip=True)
    ribbon(part, marks, 27.5, 0, 36, 0, "asphalt", flip=True)
    for n, (s, t) in enumerate(zip(marks, marks[1:])):          # its lines
        for d in (14.0, 18.0, 31.7):
            m = s + (t - s) * .45
            part.face([front(s, d + .06, .012), front(m, d + .06, .012), front(m, d - .06, .012), front(s, d - .06, .012)], "white")
    ribbon(part, marks, 36.0, 0, 36.6, -1.3, "concrete_b", flip=True)
    ribbon(part, marks, 36.6, -1.3, 36.0, -1.3, "concrete_dk", flip=True)
    return part


def deck():
    """The edge of the bridge over the car park, its beams and its piers: the straight part and the turn."""
    part = Part()
    w = wall(part, WEST, 18.6, 66, 18.6)
    w.slab(0, w.long, -1.5, 0, "concrete", .12, -.6, .03)
    for x in range(-22, 66, 14):
        block(part, x, 13.5, UNDER, 1.1, 1.6, 5.1, "concrete_b", .08)
        block(part, x, 6, -2.3, 1.2, 25, .9, "concrete_dk", .06)
    flat(part, WEST, -18, 66, 18.6, -1.45, "concrete_dk", True)
    return part


# -- signs of the road ----------------------------------------------------------------------
def gantry():
    """Two green signs over the road, on one post: where arrivals and departures part."""
    part = Part()
    part.lathe([(.20, 0), (.18, 7.9)], 10, (0, 0, 0), "steel")
    part.box((.9, .9, .5), (0, 0, .25), "concrete", .05)
    for z in (6.75, 7.75):
        bar(part, (-7.6, 0, z), (6.2, 0, z), .10, "steel")
    for x in range(-7, 7, 2):
        bar(part, (x, 0, 6.75), (x, 0, 7.75), .06, "steel_dk")
    for x, words, arrows in ((-3.6, "LLEGADAS / ARRIVALS", 1), (3.4, "SALIDAS / DEPARTURES", 2)):
        w = Wall(part, (x - 2.55, -.18), (x + 2.55, -.18), 6.45)
        w.slab(0, 5.1, 0, 1.75, "white", .06, 0, .02)
        w.slab(.05, 5.05, .05, 1.70, "way_green", .075, 0)
        w.words(words, 2.55, 1.20, min(.40, 4.6 / length(words)), "white", .085, 1.1)
        for k in range(arrows):
            u = 2.55 + (k - (arrows - 1) / 2) * 2.4
            part.face([w.at(u, .16, .085), w.at(u + .30, .46, .085), w.at(u - .30, .46, .085)], "white")
            w.panel(u - .07, u + .07, .44, .78, "white", .085)
    # The board of arrows where the road parts.
    w = Wall(part, (-.45, -.62), (.45, -.62), .75)
    w.slab(0, .9, 0, 1.5, "yellow", .03)
    for k in range(3):
        v = .12 + k * .48
        for m in (0, 1):
            ring = [(0, v), (.45, v + .30), (.45, v + .50), (0, v + .20)] if not m else [(.45, v + .30), (.9, v), (.9, v + .20), (.45, v + .50)]
            part.face([w.at(a, b, .036) for a, b in ring], "ink")
    return part


def road_sign(kind="30", tall=2.6):
    """A post with a yellow diamond over a round 30, a blue disabled bay, or a zebra."""
    part = Part()
    part.lathe([(.035, 0), (.035, tall + .3)], 6, (0, 0, 0), "steel")
    w = Wall(part, (-.5, -.05), (.5, -.05), 0)

    def disc(r, v, color, out, sides=16, slot=0):
        part.face([w.at(.5 + r * math.cos(math.tau * k / sides), v + r * math.sin(math.tau * k / sides), out) for k in range(sides)], color, slot)
    if kind == "bay":
        w.slab(.12, .88, tall - .9, tall + .1, "way_blue", .02)
        disc(.09, tall - .10, "white", .03, 10)
        for a, b in (((.50, -.22), (.50, -.52)), ((.50, -.52), (.72, -.52)), ((.72, -.52), (.78, -.74)), ((.42, -.40), (.32, -.58)), ((.32, -.58), (.44, -.78)), ((.44, -.78), (.62, -.76))):
            p, q = w.at(a[0], tall + a[1], .03), w.at(b[0], tall + b[1], .03)
            bar(part, p, q, .05, "white")
        return part
    v = tall - .1
    part.face([w.at(.5 + a, v + b, .02) for a, b in ((0, -.52), (.52, 0), (0, .52), (-.52, 0))], "ink")
    part.face([w.at(.5 + a, v + b, .026) for a, b in ((0, -.47), (.47, 0), (0, .47), (-.47, 0))], "yellow")
    if kind == "zebra":
        disc(.07, v + .22, "ink", .034, 8)
        for a, b in (((0, .14), (0, -.05)), ((0, -.05), (.14, -.28)), ((0, -.05), (-.12, -.28)), ((0, .10), (.16, 0)), ((0, .10), (-.15, .02))):
            bar(part, w.at(.5 + a[0], v + a[1], .034), w.at(.5 + b[0], v + b[1], .034), .05, "ink")
        return part
    part.face([w.at(.5 + a, v + b, .034) for a, b in ((-.27, -.10), (.27, -.10), (.16, .04), (-.16, .04))], "ink")
    disc(.40, v - .92, "crimson", .02)
    disc(.32, v - .92, "white", .028)
    w.words("30", .5, v - .92, .30, "ink", .036, 1.3)
    return part


def fence_bars(long, tall=1.9):
    """The grey fence of flat bars around the car park, from its left end."""
    part = Part()
    for z in (.35, tall - .3):
        bar(part, (0, 0, z), (long, 0, z), .05, "column_dk")
    for k in range(int(long / .16)):
        part.box((.09, .03, tall), (k * .16 + .05, -.03, tall / 2 + .08), "column" if k % 7 else "roof_b")
    for k in range(int(long / 3) + 1):
        part.box((.08, .08, tall + .1), (min(long, k * 3), .03, tall / 2 + .05), "column_dk")
    return part


# -- the piers, and the side of the apron -----------------------------------------------------
def pier(x0, x1, z0=-104, z1=-68, base=UNDER, sides="ns", ends="", high=11.4):
    """A long gallery of greenish glass on pillars under a thin roof that rises to one side."""
    part, rows = Part(), 6
    flat(part, x0, z0, x1, z1, K - .9, "concrete_dk", True)
    for side in sides:
        z = z1 if side == "s" else z0
        w = wall(part, x0, z, x1, z) if side == "s" else wall(part, x1, z, x0, z)
        top = high + (.9 if side == "s" else 0)
        w.slab(0, w.long, K - .9, K + .15, "roof_dk", .30, -.3, .03)
        n = max(1, round(w.long / 5.0))
        for k in range(n):
            u0, u1 = w.long * k / n, w.long * (k + 1) / n
            for i in range(rows):
                v0, v1 = K + .2 + (top - K - .4) * i / rows, K + .2 + (top - K - .4) * (i + 1) / rows
                w.panel(u0 + .05, u1 - .05, v0 + .05, v1 - .05, sheen(k * 5.0 + 9, i, 9))
            w.slab(u0 - .05, u0 + .05, K, top, "roof_b", .08, -.05)
        for i in range(1, rows):
            v, thick = K + .2 + (top - K - .4) * i / rows, .22 if i == 3 else .04
            w.slab(0, w.long, v - thick, v + thick, "white_dk" if i == 3 else "roof_b", .07, -.02)
    for side in ends:
        x = x0 if side == "w" else x1
        w = wall(part, x, z0, x, z1) if side == "w" else wall(part, x, z1, x, z0)
        for k in range(6):
            for i in range(rows):
                w.panel(w.long * k / 6 + .05, w.long * (k + 1) / 6 - .05, K + .25 + 1.85 * i, K + 2.0 + 1.85 * i, sheen(k * 5.0 + 3, i, 9))
        w.slab(0, w.long, K - .9, K + .2, "roof_dk", .3, -.3)
        w.slab(0, w.long, K + 11.2, high + .9, "roof_b", .05, -.3)
    ring = [P(x0 - 1.5, z1 + 3.5, high + 1.2), P(x1 + 1.5, z1 + 3.5, high + 1.2), P(x1 + 1.5, z0 - 3, high + .1), P(x0 - 1.5, z0 - 3, high + .1)]
    part.loft([[p for p in ring], [p + V((0, 0, .45)) for p in ring]], "roof", colors=lambda i, j: "roof")
    part.face([p - V((0, 0, .02)) for p in ring[::-1]], "soffit")
    for x in range(math.ceil((x0 + 4) / 12) * 12, int(x1), 12):
        for z in (z0 + 4, z1 - 4):
            pillar(part, x, z, base, K - .85, .55, "concrete", 10)
    return part


def back(x0, x1, gates=(), low=APRON):
    """The side of the apron: a storey of workshops below, the waiting room's glass above."""
    part = Part()
    w = wall(part, x1, BACK_Z, x0, BACK_Z)
    U = lambda x: x1 - x
    n = round(w.long / 5)
    holes = [(U(g) - 1.7, U(g) + 1.7) for g in gates]
    for k in range(n):
        u0, u1 = w.long * k / n, w.long * (k + 1) / n
        w.panel(u0, u1, low, K - .9, ("roof_dk", "column", "roof_dk", "column_dk")[k % 4], -.6)
        if k % 3 == 1:                                          # shutters of the workshops
            w.shutter(u0 + .5, u1 - .5, low, low + 3.1, -.55, ("way_blue", "roof", "gold_dk")[k // 3 % 3], "column_dk")
        elif k % 3 == 2:
            w.slab(u0 + 1.8, u0 + 2.9, low, low + 2.1, "crimson" if k % 2 else "column_dk", -.52, -.6)
        for i in range(4):
            v0, v1 = K + .2 + (7.1 - K) * i / 4, K + .2 + (7.1 - K) * (i + 1) / 4
            if any(a < u1 and b > u0 for a, b in holes) and i < 2:
                continue
            w.panel(u0 + .04, u1 - .04, v0 + .04, v1 - .04, sheen(k * 4.0, i, 9), 0, GLASS)
        w.slab(u0 - .05, u0 + .05, K, 7.3, "roof_b", .06, -.06)
    for i in range(1, 5):
        v = K + .2 + (7.1 - K) * i / 4
        spans, at = [], 0
        for a, b in sorted(holes) if i < 2 else ():
            spans.append((at, a))
            at = b
        for a, b in (*spans, (at, w.long)):
            w.slab(a, b, v - .06, v + .06, "roof_b", .10, -.10)
    w.slab(0, w.long, K - .9, K + .2, "roof_dk", .35, -.35, .03)
    for x in range(math.ceil((x0 + 3) / 15) * 15, int(x1), 15):
        pillar(part, x, BACK_Z - 1.6, low, K - .9, .5, "concrete", 10)
    # The edge of the roof over it.
    w.slab(-1, w.long + 1, 7.35, 7.95, "roof", 3.2, -.4, .04)
    return part


def node(x, z0=BACK_Z, long=20.0):
    """The fixed part of a gate: a closed gallery over the service road, and the room at its end
    from which the jet bridge hangs. The stairs are a piece of their own."""
    part = Part()
    # The gallery: x-3.0..x+3.0, z0..z0-12; the room: x-5..x+5, z0-12..z0-long.
    m = z0 - 12
    e = z0 - long
    flat(part, x - 3, m, x + 3, z0, K, "tile_f")
    flat(part, x - 5, e, x + 5, m, K, "tile_g")
    flat(part, x - 3, m, x + 3, z0, K - .5, "concrete_dk", True)
    flat(part, x - 5, e, x + 5, m, K - .5, "concrete_dk", True)
    for x0, za, x1, zb, holes in ((x + 3, z0, x + 3, m, ()), (x - 3, m, x - 3, z0, ()), (x + 5, m, x + 5, e, ()), (x + 5, e, x - 5, e, ((3.6, 6.4),)), (x - 5, e, x - 5, m, ((4.9, 6.3),)), (x + 3, m, x + 5, m, ()), (x - 5, m, x - 3, m, ())):
        w = wall(part, x0, za, x1, zb)                          # seen from outside
        w.slab(0, w.long, K - .55, K + .06, "roof_dk", .06, -.02)
        w.slab(0, w.long, 2.95, 3.35, "roof", .08, -.02)
        cuts, at = [], 0.0
        for a, b in (*holes, (w.long, w.long)):
            if a - at > .05:
                cuts.append((at, a))
            at = b
            if a < w.long:
                w.slab(a, b, 2.35, 2.95, "roof_b", .05, -.05)
        for a, b in cuts:
            n = max(1, round((b - a) / 2.2))
            for k in range(n):
                p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
                solid = w.long < 2.5 or (k % 3 == 2 and w.long > 7)
                w.panel(p, q, K, 1.05, "roof_b", .05)
                part.face([w.at(q, K, -.05), w.at(p, K, -.05), w.at(p, 1.05, -.05), w.at(q, 1.05, -.05)], "white_dk")
                if solid:
                    w.panel(p, q, 1.05, 2.95, "roof", .05)
                    part.face([w.at(q, 1.05, -.05), w.at(p, 1.05, -.05), w.at(p, 2.95, -.05), w.at(q, 2.95, -.05)], "white")
                else:
                    w.panel(p + .04, q - .04, 1.09, 2.91, "sea", 0, GLASS)
                w.slab(p - .035, p + .035, K, 2.95, "column", .07, -.07)
            w.slab(a, b, 1.02, 1.09, "column", .07, -.07)
    for (x0, za, x1, zb) in ((x - 3, m, x + 3, z0), (x - 5, e, x + 5, m)):
        flat(part, x0, za, x1, zb, 2.95, "white_dk", True)
        block(part, (x0 + x1) / 2, (za + zb) / 2, 3.35, x1 - x0 + .3, abs(za - zb) + .2, .16, "roof_dk", .03)
    for dx, z in ((-3.8, m - 1), (3.8, m - 1), (-3.8, e + 1), (3.8, e + 1)):
        pillar(part, x + dx, z, APRON, K - .5, .38, "concrete", 10)
    return part


def jet_bridge(long=17.0, drop=.45):
    """The arm that reaches for an aircraft: from the room of the gate towards -Y... three boxes, one
    inside the other, on a pair of wheels, and the cabin at its end."""
    part = Part()
    parts = ((0, long * .40, 1.55, 2.75), (long * .36, long * .72, 1.40, 2.55), (long * .68, long, 1.25, 2.35))
    y = lambda u: K - drop * u / long
    for n, (a, b, half, tall) in enumerate(parts):
        ring = lambda u: [V((-half, -u, y(u))), V((half, -u, y(u))), V((half, -u, y(u) + tall)), V((-half, -u, y(u) + tall))]
        part.loft([ring(a), ring(b)], ("roof", "white", "roof")[n], caps=(True, True))
        for side in (-1, 1):
            for k in range(3):
                p, q = a + (b - a) * (k + .15) / 3, a + (b - a) * (k + .85) / 3
                s = side * (half + .012)
                ring_ = [V((s, -p, y(p) + 1.0)), V((s, -q, y(q) + 1.0)), V((s, -q, y(q) + 2.0)), V((s, -p, y(p) + 2.0))]
                part.face(ring_ if side < 0 else ring_[::-1], "glass")
            bar(part, (side * (half + .03), -a, y(a) + .1), (side * (half + .03), -b, y(b) + .1), .07, "column_dk")
    end = -long - 1.5
    part.box((3.3, 3.2, 2.9), (.25, end, y(long) + 1.35), "roof", .12)
    part.box((3.0, .06, 2.2), (.25, end - 1.61, y(long) + 1.35), "ink")
    for k in range(4):
        part.box((3.4, .10, 2.7), (.25, end - 1.7 - k * .16, y(long) + 1.4), ("rubber", "plastic")[k % 2])
    u = long * .74                                                # what carries it
    for side in (-1, 1):
        bar(part, (side * 1.7, -u, APRON + 1.0), (side * 1.7, -u, y(u) + 2.6), .28, "gold")
        part.lathe([(.55, -.22), (.62, -.12), (.62, .12), (.55, .22)], 12, (side * 1.35, -u, APRON + .62), "rubber", "X")
    bar(part, (-1.8, -u, APRON + 1.0), (1.8, -u, APRON + 1.0), .34, "gold_dk")
    bar(part, (-1.7, -u, y(u) - .12), (1.7, -u, y(u) - .12), .24, "gold_dk")
    return part


FLIGHT = 14                      # steps of each half of the stairs of a gate
RISE = (K - APRON) / (2 * FLIGHT)
GO = .29


def gate_stairs():
    """Steel stairs beside the room of a gate, down to the apron. Its origin is the corner of the
    upper landing: the room is at +x, and the flights run towards -z and back."""
    part = Part()
    half = FLIGHT * GO
    lane = 1.35
    upper = (-lane, 0)           # x of the first flight, beside the room
    lower = (-2 * lane - .12, -lane - .12)
    top, mid = K, K - FLIGHT * RISE
    edge = -lane - .06

    def landing(x0, x1, z0, z1, y):
        block(part, (x0 + x1) / 2, (z0 + z1) / 2, y - .10, x1 - x0, abs(z1 - z0), .10, "column", .01)
        for k in range(int(abs(z1 - z0) / .3)):
            flat(part, x0 + .05, min(z0, z1) + .1 + k * .3, x1 - .05, min(z0, z1) + .16 + k * .3, y + .004, "column_dk")
    landing(edge, 0, 0, 1.4, top)                               # only before the first flight: the last step of the other one is free
    landing(lower[0], 0, -half - 1.4, -half, mid)
    for (x0, x1), y, way in ((upper, top, -1), (lower, mid, 1)):
        for n in range(FLIGHT):
            z = (-GO * n if way < 0 else -half + GO * n)
            h = y - RISE * (n + 1)
            block(part, (x0 + x1) / 2, z + way * GO / 2, h - .045, x1 - x0 - .08, GO + .03, .045, "column_dk" if n % 2 else "column")
            block(part, (x0 + x1) / 2, z + way * .03, h + .001, x1 - x0 - .08, .04, .004, "yellow")
        for x in (x0, x1):                                      # strings and rails
            z0, z1 = (0, -half) if way < 0 else (-half, 0)
            rod(part, (x, z0, y - .10), (x, z1, y - FLIGHT * RISE - .10), .13, "gold_dk")
            for h in (.55, 1.0):
                rod(part, (x, z0, y + h), (x, z1, y - FLIGHT * RISE + h), .045, "yellow")
            for k in range(5):
                t = k / 4
                rod(part, (x, z0 + (z1 - z0) * t, y - FLIGHT * RISE * t), (x, z0 + (z1 - z0) * t, y - FLIGHT * RISE * t + 1.0), .045, "yellow")
    for (a, b), y in ((((edge, 0), (edge, 1.4)), top), (((edge, 1.4), (0, 1.4)), top), (((lower[0], -half), (lower[0], -half - 1.4)), mid), (((lower[0], -half - 1.4), (0, -half - 1.4)), mid), (((0, -half - 1.4), (0, -half)), mid)):
        for h in (.55, 1.0):
            rod(part, (*a, y + h), (*b, y + h), .045, "yellow")
        for p in (a, b):
            rod(part, (*p, y), (*p, y + 1.0), .05, "yellow")
    for x, z, y in ((edge, 1.4, top), (edge, 0, top), (-.02, -half - 1.4, mid), (lower[0], -half - 1.4, mid), (lower[0], -half, mid), (-.02, -half, mid)):
        rod(part, (x, z, APRON), (x, z, y), .12, "gold_dk")
    return part


# -- the control tower ----------------------------------------------------------------------
def tower_control(tall=89.0):
    """A dark core in a net of steel diamonds that opens upwards, a drum of windows and the cab
    that leans outwards. Its origin is its foot."""
    part = Part()
    net = tall * .72                                            # where the net meets the drum
    r0, r1 = 7.4, 10.6
    radius = lambda y: r0 + (r1 - r0) * (y / net) ** 1.15
    sides, storeys = 12, 9
    part.lathe([(4.2, 0), (4.2, net)], 12, (0, 0, 0), "soffit", colors=None)
    for k in range(12):                                         # windows of its stairs
        for i in range(storeys):
            if (k + i) % 3 == 0:
                a = math.tau * (k + .5) / 12
                part.box((.14, 1.0, 2.0), (4.1 * math.cos(a), 4.1 * math.sin(a), net * (i + .5) / storeys), "glass_lt", turn=Matrix.Rotation(a, 3, "Z"))
    for i in range(storeys + 1):                                # rings that tie the net to the core
        y = net * i / storeys
        r = radius(y)
        part.lathe([(r - .25, y - .30), (r + .02, y - .30), (r + .02, y + .10), (r - .25, y + .10), (r - .25, y - .30)], 24, (0, 0, 0), "column_dk", caps=(False, False))
        for k in range(6):
            a = math.tau * k / 6
            bar(part, (4 * math.cos(a), 4 * math.sin(a), y - .1), (r * math.cos(a), r * math.sin(a), y - .1), .30, "soffit")
    at = lambda k, y: V((radius(y) * math.cos(math.tau * k / sides), radius(y) * math.sin(math.tau * k / sides), y))
    fine = storeys * 2
    for k in range(sides):                                      # the net: tubes that wind both ways
        for way in (1, -1):
            for i in range(fine):
                y0, y1 = net * i / fine, net * (i + 1) / fine
                a, b = at(k + way * i * .5, y0), at(k + way * (i + 1) * .5, y1)
                bar(part, a, b, .44, "roof_b" if way > 0 else "column")
    # The drum: glass under the same diamonds.
    y0, y1 = net, tall * .845
    part.lathe([(r1 - .2, y0 - .4), (r1 + .3, y0), (r1 + .7, y1 - .4), (r1 + .5, y1), (r1 - 2.4, y1 + 1.5)], 24, (0, 0, 0), "soffit", colors=("soffit_dk", "glass", "column_dk", "roof_dk"))
    R = r1 + .75
    for k in range(sides):
        for way in (1, -1):
            for i in range(2):
                p = lambda s, y: V((R * math.cos(math.tau * s / sides), R * math.sin(math.tau * s / sides), y))
                bar(part, p(k + way * i * .5, y0 + (y1 - y0) * i / 2), p(k + way * (i + 1) * .5, y0 + (y1 - y0) * (i + 1) / 2), .42, "roof_b")
    for y in (y0, (y0 + y1) / 2, y1):
        part.lathe([(R - .2, y - .2), (R + .12, y - .2), (R + .12, y + .2), (R - .2, y + .2), (R - .2, y - .2)], 24, (0, 0, 0), "roof_b", caps=(False, False))
    # The cab.
    y2, y3 = y1 + 1.5, tall - 3.4
    part.lathe([(6.3, y1 + .6), (6.5, y2), (6.7, y2 + 1.6), (8.4, y3 - .9), (8.6, y3 - .8), (8.6, y3), (7.6, y3 + .3)], 16, (0, 0, 0), "soffit", colors=("column_dk", "soffit", "glass", "soffit_dk", "roof_b", "roof_dk"))
    for k in range(16):
        a = math.tau * (k + .5) / 16
        bar(part, (6.72 * math.cos(a), 6.72 * math.sin(a), y2 + 1.6), (8.44 * math.cos(a), 8.44 * math.sin(a), y3 - .9), .16, "roof_dk")
    part.lathe([(1.3, y3), (1.0, y3 + 1.6)], 10, (0, 0, 0), "column_dk")
    part.box((7.2, .6, 1.0), (0, 0, y3 + 2.3), "roof", .1, turn=Matrix.Rotation(.5, 3, "Z"))
    for x, y in ((5, 3), (-4, 4), (-5, -3), (3, -5)):
        bar(part, (x, y, y3), (x, y, y3 + 4), .10, "iron")
    return stout(part)


def stout(part, share=1.13):
    """As thick as in the photo: a third of its height at the drum."""
    for v in part.bm.verts:
        v.co.x, v.co.y = v.co.x * share, v.co.y * share
    return part


def tower_lights(tall=89.0):
    """What still shines up there: the cab, and two red lamps."""
    part = Part()
    y1 = tall * .845
    y2, y3 = y1 + 1.5, tall - 3.4
    for k in (0, 1, 2, 6, 9):                              # some of its panes
        a, b = math.tau * (k + .56) / 16, math.tau * (k + 1.44) / 16
        p = lambda t, r, y: V((r * math.cos(t), r * math.sin(t), y))
        part.face([p(a, 7.02, y2 + 2.1), p(b, 7.02, y2 + 2.1), p(b, 8.36, y3 - 1.4), p(a, 8.36, y3 - 1.4)], "gold_dk", LIT)
    for x, y, z in ((0, 0, tall + .2), (8.8, 0, y3 - .2), (-8.8, 0, y3 - .2), (0, 8.8, y3 - .2), (0, -8.8, y3 - .2)):
        part.lathe([(.35, -.35), (.45, 0), (.3, .4)], 8, (x, y, z), "red_light", slot=LIT)
    return stout(part)


# -- aircraft -------------------------------------------------------------------------------
FLOOR = SILL - APRON             # its door over the ground
MID = FLOOR + .32                # the middle of its body
STATIONS = [                     # metres from the nose, half width, half height, how much higher its middle is
    (.0, .10, .10, -.55), (.35, .62, .58, -.48), (1.1, 1.12, 1.12, -.32), (1.75, 1.42, 1.50, -.20), (2.65, 1.70, 1.84, -.09), (3.9, 1.90, 2.02, -.02), (4.6, 1.96, 2.06, 0), (5.45, 1.975, 2.07, 0), (9, 1.975, 2.07, 0), (13.2, 1.975, 2.07, 0),
    (17, 1.975, 2.07, 0), (21, 1.975, 2.07, 0), (24.5, 1.95, 2.05, .02), (27.2, 1.78, 1.88, .16), (30, 1.46, 1.56, .42), (33, 1.02, 1.10, .82), (35.6, .58, .66, 1.16), (37.4, .20, .26, 1.40),
]
TURNS = [-9, 10, 29, 48, 68, 90, 112, 132, 151, 170, 189, 205, 222, 240, 255, 270, 285, 300, 318, 335]
# Tail, line, name, back, belly. One airline, invented: ochre and dark green, with a frailejón of
# the moor. The last aircraft is of the State: plain grey, no name, a small flag.
LIVERIES = {"paramo": ("gold_dk", "way_green", "PÁRAMO", "white", "roof_b"), "estado": ("column_dk", "column", "", "roof_b", "column")}


def body_ring(station, scale=1.0):
    l, a, b, up = station
    return [V((a * scale * math.cos(math.radians(t)), l, MID + up + b * scale * math.sin(math.radians(t)))) for t in TURNS]


def aircraft(livery="estado", open_=True, seed=1):
    """A single-aisle jet of 37.6 m, nose towards -Y and its first door on the left, +X. Its
    origin is on the ground under the nose; the body goes on towards +Y."""
    part, (tail, line, words, back_, belly) = Part(), LIVERIES[livery]

    def tint(i, j):
        turn, l = TURNS[j], STATIONS[i][0]
        if 1.05 <= l < 2.6 and turn in (29, 48, 112, 132) or (1.05 <= l < 1.8 and turn in (68, 90)):
            return "ink"
        if l >= 27:
            return tail
        if l >= 24 and turn in (-9, 10, 29, 48, 68, 90, 112, 132, 151, 170):
            return line
        return belly if turn >= 205 else (back_ if turn not in (189, 335) else line if belly == "column" else "white_dk")
    rings = [body_ring(s) for s in STATIONS]
    count = len(TURNS)
    for i in range(len(rings) - 1):
        for j in range(count):
            k = (j + 1) % count
            if open_ and STATIONS[i][0] == 4.6 and TURNS[j] in (-9, 10, 29):
                continue
            part.face([rings[i][j], rings[i + 1][j], rings[i + 1][k], rings[i][k]], tint(i, j))
    part.face(rings[0], back_)
    part.face(rings[-1][::-1], "column_dk")
    for side in (1, -1):                                        # windows, outlines of doors, the name
        for n in range(44):
            l = 6.5 + n * .533
            if 14.8 < l < 15.6 or l > 28.5:
                continue
            a = 1.975 if l < 24.5 else 1.975 - (l - 24.5) * .06
            up = 0 if l < 24.5 else (l - 24.5) * .055
            x = side * (a * math.cos(.21) + .012)
            ring = [V((x, l - .12, MID + up + .28)), V((x, l + .12, MID + up + .28)), V((x - side * .055, l + .12, MID + up + .62)), V((x - side * .055, l - .12, MID + up + .62))]
            part.face(ring if side > 0 else ring[::-1], "ink")
        for l in (4.6, 26.0):
            if side > 0 and l == 4.6 and open_:
                continue
            up = 0 if l < 24 else .1
            for a, b in ((-.02, .02), (.83, .87)):
                ring = [V((side * 1.985, l + a, MID - .32 + up)), V((side * 1.985, l + b, MID - .32 + up)), V((side * 1.36, l + b, MID + 1.53 + up)), V((side * 1.36, l + a, MID + 1.53 + up))]
                part.face(ring if side > 0 else ring[::-1], "column_dk")
        t = math.radians(38)
        at = V((side * (1.975 * math.cos(t) + .035), 11.0 if side > 0 else 11.0, MID + 2.07 * math.sin(t) + .02))
        if words:
            kit.text(part, words, 1.0, kit.frame(at, (0, side, 0), (-side * math.sin(t), 0, math.cos(t))), tail, weight=1.7)
    # Wings: root, bend, tip; a ring of six points each.
    foil = [(0, 0), (.12, .55), (.42, .62), (1, .05), (.45, -.38), (.12, -.42)]
    for side in (1, -1):
        sections = [(1.2, 13.4, 7.0, .95, MID - 1.35), (6.6, 16.2, 4.0, .60, MID - .88), (16.6, 21.3, 1.55, .22, MID + .02)]
        rings_ = [[V((side * x, l + c * u, z + t * v)) for u, v in foil] for x, l, c, t, z in sections]
        part.loft(rings_, "roof_b", colors=lambda i, j: ("roof", "roof", "roof_b", "roof_b", "roof_b", "roof_dk")[j])
        part.loft([[V((side * x, l + c * u, z + .16 * v)) for u, v in ((0, -.5), (0, .5), (1, .5), (1, -.5))] for x, l, c, z in ((16.6, 21.35, 1.5, MID + .05), (17.0, 22.2, .7, MID + 1.75))], tail)
        y0, z0 = 12.6, 1.62                                     # the engine (flipped 180 deg so intake faces -Y nose)
        flip_y = Matrix.Rotation(math.pi, 3, "Z")
        part.lathe([(.90, .0), (1.10, .25), (1.18, 1.1), (1.08, 2.7), (.78, 3.6)], 14, (side * 5.75, y0, z0), "white", "Y", turn=flip_y, caps=(False, False), colors=("chrome", tail, back_, back_))
        part.lathe([(1.04, .30), (.98, .32), (.0, .33)], 14, (side * 5.75, y0, z0), "ink", "Y", turn=flip_y, caps=(False, False))
        part.lathe([(.02, -.1), (.30, .30)], 10, (side * 5.75, y0 + .05, z0), "chrome", "Y", turn=flip_y)
        part.lathe([(.62, 3.4), (.42, 4.3), (.05, 4.7)], 12, (side * 5.75, y0, z0), "column_dk", "Y", turn=flip_y)
        part.box((.30, 3.4, .9), (side * 5.75, y0 + 3.0, z0 + 1.15), "roof_b", .05)
        part.loft([[V((side * x, l + c * u, z + (.26 if x < 3 else .12) * v)) for u, v in foil] for l, c, x, z in ((31.2, 3.3, .9, MID + .9), (33.9, 1.4, 6.2, MID + 1.35))], "roof", colors=lambda i, j: tail if j < 3 else "roof_b")
        for k in (0, 1):                                        # the main wheels
            part.lathe([(.46, -.18), (.56, -.12), (.56, .12), (.46, .18)], 12, (side * (3.55 + .55 * k), 18.1, .56), "rubber", "X")
        bar(part, (side * 3.82, 18.1, .56), (side * 3.5, 18.1, 2.4), .24, "steel")
    fin = [(29.6, 6.3, .30, MID + 1.55), (33.2, 3.2, .20, MID + 5.2), (35.0, 2.05, .13, MID + 8.05)]
    part.loft([[V((t * v, l + c * u, z)) for u, v in ((0, 0), (.25, 1), (1, .1), (1, -.1), (.25, -1))] for l, c, t, z in fin], tail)
    for side in (1, -1):                                        # a frailejón seen from above, or a small flag
        c, x = V((0, 34.6, MID + 4.7)), side * .235
        if livery == "paramo":
            for k in range(9):
                a = math.radians(-18 + 27 * k)
                u, v = V((0, math.cos(a), math.sin(a))), V((0, -math.sin(a), math.cos(a)))
                ring = [c + u * .22 - v * .10, c + u * .85 - v * .20, c + u * 1.35, c + u * .85 + v * .20, c + u * .22 + v * .10]
                ring = [p + V((x, 0, 0)) for p in ring]
                part.face(ring if side > 0 else ring[::-1], "way_green" if k % 2 else "white")
        else:
            for z0, z1, color in ((.45, .9, "yellow"), (.22, .45, "zocalo_blue"), (0, .22, "crimson")):
                ring = [V((x, 34.2, MID + 4.3 + z0)), V((x, 35.6, MID + 4.3 + z0)), V((x, 35.6, MID + 4.3 + z1)), V((x, 34.2, MID + 4.3 + z1))]
                part.face(ring if side > 0 else ring[::-1], color)
    part.box((2.7, 8.6, 1.0), (0, 17.4, MID - 1.78), "roof_b", .35)
    for side in (1, -1):
        part.lathe([(.30, -.11), (.38, -.07), (.38, .07), (.30, .11)], 12, (side * .24, 5.6, .38), "rubber", "X")
    bar(part, (0, 5.6, .38), (0, 5.4, 2.0), .18, "steel")
    part.box((.7, 1.6, .9), (0, 5.2, 1.75), "roof_dk", .05)
    return part


CABIN = (4.25, 13.2)             # what of it is open, from the cockpit's wall to the curtain


def across(part, x0, y0, y1, color, side, low=0.0, share=.945):
    """Something that fills the section of the body from x0 to its wall, like a partition."""
    ring = [(x0, FLOOR + low), (1.80 if low < .5 else 1.88, FLOOR + low)]
    ring += [(1.975 * share * math.cos(math.radians(t)), MID + 2.07 * share * math.sin(math.radians(t))) for t in range(-6, 90, 8)]
    ring = [(x, z) for x, z in ring if x >= x0 - .001 and z >= FLOOR + low - .001]
    ring.append((x0, ring[-1][1]))
    a, b = [V((side * x, y0, z)) for x, z in ring], [V((side * x, y1, z)) for x, z in ring]
    part.loft([b, a] if side > 0 else [a, b], color)


def cabin():
    """The front of its inside: galley, eight rows and a drawn curtain. In the frame of aircraft()."""
    part = Part()
    y0, y1 = CABIN
    f = FLOOR
    half = 1.80
    part.face([V((-half, y0, f)), V((half, y0, f)), V((half, y1, f)), V((-half, y1, f))], "carpet")
    part.face([V((-.38, 6.2, f + .006)), V((.38, 6.2, f + .006)), V((.38, y1, f + .006)), V((-.38, y1, f + .006))], "carpet_dk")
    prof = [(-9, .955), (10, .955), (29, .955), (48, .94), (68, .90), (90, .885), (112, .90), (132, .94), (151, .955), (170, .955), (189, .955)]
    spot = lambda t, s, l: V((1.975 * s * math.cos(math.radians(t)), l, MID + 2.07 * s * math.sin(math.radians(t))))
    cuts = [y0, 4.6, 5.45, 7.2, 9.2, 11.2, y1]
    for a, b in zip(cuts, cuts[1:]):
        for (t0, s0), (t1, s1) in zip(prof, prof[1:]):
            if a == 4.6 and t0 in (-9, 10, 29):
                continue
            part.face([spot(t0, s0, a), spot(t1, s1, a), spot(t1, s1, b), spot(t0, s0, b)], "white" if 10 <= t0 < 160 else "white_dk")
    for l, face in ((y0, 1), (y1, -1)):                           # what closes it at both ends
        ring = [spot(t, s, l) for t, s in prof]
        part.face(ring if face < 0 else ring[::-1], "white_dk")
    for l in (4.6, 5.45):                                         # the frame of the door
        for (t0, s0), (t1, s1) in zip(prof[:3], prof[1:4]):
            a, b, c, d = spot(t0, .955, l), spot(t1, .955, l), spot(t1, 1.0, l), spot(t0, 1.0, l)
            two_sided(part, [a, b, c, d], "yellow_dk")
    part.face([V((half * .9, 4.6, f)), V((1.97, 4.6, f)), V((1.97, 5.45, f)), V((half * .9, 5.45, f))], "steel_dk")
    part.box((.82, .06, 1.95), (0, y0 + .04, f + .98), "roof_b", .01)             # the cockpit, shut
    part.box((.06, .05, .14), (.30, y0 + .09, f + 1.0), "ink")
    across(part, .62, 4.40, 5.12, "roof_b", -1)                                    # the galley
    for k in range(3):
        part.box((.32, .03, .8), (-1.52 + k * .36, 5.13, f + .5), "steel", .01)
        part.box((.32, .03, .4), (-1.46 + k * .34, 5.13, f + 1.2), "way_blue" if k == 1 else "steel_dk", .01)
    for side in (1, -1):
        across(part, .53, 6.12, 6.17, "olive", side)                             # partitions
        part.box((.46, y1 - 6.3, .32), (side * 1.14, (y1 + 6.2) / 2, f + 1.55), "white", .08)     # bins
        for n in range(13):
            l = 6.72 + n * .533
            if l < y1 - .2:
                x = side * 1.868
                ring = [V((x, l - .13, MID + .24)), V((x, l + .13, MID + .24)), V((x - side * .04, l + .13, MID + .66)), V((x - side * .04, l - .13, MID + .66))]
                part.face(ring[::-1] if side > 0 else ring, "glass_lt")
    for k in range(9):                                            # the curtain
        x = -.40 + k * .1
        part.box((.11, .06 + .03 * (k % 2), 1.92), (x, y1 - .12, f + .98), ("olive", "olive_dk")[k % 2], .01)
    return part


def cabin_light():
    part = Part()
    for side in (1, -1):
        part.box((.07, CABIN[1] - 6.6, .03), (side * .90, (CABIN[1] + 6.4) / 2, MID + 1.56), "lens", slot=GLOW)
    part.box((.5, .5, .03), (0, 5.1, MID + 1.80), "lens", slot=GLOW)
    for side in (1, -1):                                          # and its windows, seen from the waiting room
        for n in range(12):
            l, x = 6.5 + n * .533, side * (1.975 * math.cos(.21) + .028)
            ring = [V((x, l - .12, MID + .28)), V((x, l + .12, MID + .28)), V((x - side * .055, l + .12, MID + .62)), V((x - side * .055, l - .12, MID + .62))]
            part.face(ring if side > 0 else ring[::-1], "lens", GLOW)
    return part


def seats(count=3, color="zocalo_blue", back="olive_lt", tray=True):
    """A row of an aircraft, looking towards -Y."""
    part = Part()
    for k in range(count):
        x = (k - (count - 1) / 2) * .46
        part.box((.42, .44, .13), (x, 0, .42), color, .03)
        part.box((.42, .11, .68), (x, .26, .78), color, .03, turn=Matrix.Rotation(-.16, 3, "X"))
        part.box((.30, .10, .15), (x, .33, 1.14), back, .03, turn=Matrix.Rotation(-.16, 3, "X"))
        if tray:
            part.box((.36, .02, .24), (x, .36, .76), "white_dk", .01, turn=Matrix.Rotation(-.16, 3, "X"))
    for k in range(count + 1):
        x = (k - count / 2) * .46
        part.box((.045, .36, .05), (x, .06, .62), "plastic", .01)
    for x in (-.45, .45):
        part.box((.05, .36, .36), (x * count / 3, .04, .18), "steel_dk")
    return part


AIR_STEPS, AIR_GO, AIR_TOP = 19, .27, 1.5


def air_stairs():
    """Stairs on wheels for an aircraft: its origin is on the ground under the edge of the top
    platform, which touches the door; the steps come down towards -Y."""
    part = Part()
    rise, half = FLOOR / AIR_STEPS, .78
    part.box((2 * half + .3, AIR_TOP, .10), (0, -AIR_TOP / 2, FLOOR - .05), "column", .01)
    foot = -AIR_TOP - (AIR_STEPS - 1) * AIR_GO
    for n in range(AIR_STEPS - 1):
        y, z = -AIR_TOP - AIR_GO * (n + .5), FLOOR - rise * (n + 1)
        part.box((2 * half, AIR_GO + .02, .05), (0, y, z - .025), "column_dk" if n % 2 else "column")
        part.box((2 * half, .04, .006), (0, y - AIR_GO / 2 + .03, z + .003), "yellow")
        part.box((2 * half, .02, rise), (0, y + AIR_GO / 2, z + rise / 2 - .03), "roof_dk")
    for side in (-1, 1):
        x = side * (half + .10)
        ring = [V((x, 0, FLOOR - .30)), V((x, -AIR_TOP, FLOOR - .30)), V((x, foot, .12)), V((x, foot, .42)), V((x, -AIR_TOP, FLOOR + .10)), V((x, 0, FLOOR + .10))]
        part.loft([[p - V((side * .05, 0, 0)) for p in ring], [p + V((side * .05, 0, 0)) for p in ring]], "white")
        ring = [V((x + side * .056, -AIR_TOP - .2, FLOOR - .55 + .28)), V((x + side * .056, foot + .3, .36)), V((x + side * .056, foot + .3, .52)), V((x + side * .056, -AIR_TOP - .2, FLOOR - .11))]
        part.face(ring if side < 0 else ring[::-1], "crimson")
        for h in (.55, 1.05):
            bar(part, (x, 0, FLOOR + h), (x, -AIR_TOP, FLOOR + h), .05, "yellow")
            bar(part, (x, -AIR_TOP, FLOOR + h), (x, foot, rise + h), .05, "yellow")
        for k in range(7):
            t = k / 6
            z = FLOOR + (rise - FLOOR) * t
            y = -AIR_TOP + (foot + AIR_TOP) * t
            bar(part, (x, y, z), (x, y, z + 1.05), .045, "yellow")
        bar(part, (x, -.03, FLOOR), (x, -.03, FLOOR + 1.05), .045, "yellow")
        for y, tall in ((-.5, FLOOR - .3), (-1.4, FLOOR - .3), (-3.6, 1.6)):
            bar(part, (side * .72, y, .5), (side * .72, y, tall), .11, "gold")
        bar(part, (side * .72, -.4, .52), (side * .72, foot + .6, .30), .14, "gold_dk")
        for y in (-.9, -4.4):
            part.lathe([(.24, -.10), (.30, -.06), (.30, .06), (.24, .10)], 12, (side * .92, y, .30), "rubber", "X")
    for y in (-.5, -1.4):
        bar(part, (-.72, y, 1.7), (.72, y, 1.7), .08, "gold_dk")
    return part


# -- vehicles of the airport and of the army -------------------------------------------------
def tyre(part, x, y, r=.38, wide=.24, hub="column_dk"):
    part.lathe([(r * .86, -wide / 2), (r, -wide * .3), (r, wide * .3), (r * .86, wide / 2)], 14, (x, y, r), "rubber", "X")
    s = 1 if x > 0 else -1
    part.lathe([(r * .55, wide / 2 - .01), (r * .5, wide / 2 + .02)], 10, (x, y, r), hub, "X", turn=Matrix.Rotation(math.pi, 3, "Z") if s < 0 else None)


def ambulance():
    """A van with its rear doors open. Looks towards -Y; its lamps are a piece of their own."""
    part = Part()
    w, y0, y1, low, top = 1.02, -.95, 2.75, .48, 2.55              # the box behind the cab
    prof = [(-w, low), (w, low), (w, 1.75), (w * .93, top), (-w * .93, top), (-w, 1.75)]
    ring = lambda y, k=1.0, z=0.0: [V((x * k, y, v + z)) for x, v in prof]
    a, b = ring(y0), ring(y1)
    for j in range(6):
        k = (j + 1) % 6
        part.face([a[j], a[k], b[k], b[j]][::-1], ("column_dk", "white", "white", "white", "white", "white")[j])
        ia, ib = ring(y0 + .05, .94), ring(y1, .94)
        part.face([ia[j], ia[k], ib[k], ib[j]], ("roof_b", "white_dk", "white_dk", "white", "white_dk", "white_dk")[j])
        part.face([ib[j], ib[k], b[k], b[j]], "roof_dk")
    part.face([V((x * .94, y0 + .06, v)) for x, v in prof][::-1], "white_dk")
    # The cab: windscreen, bonnet and nose.
    cab = [(y0, .30, 2.50, .95), (-1.35, .30, 2.36, .93), (-2.05, .30, 1.42, .97), (-2.72, .34, 1.12, .93), (-2.90, .40, .92, .86)]
    rings = [[V((-k, y, lo)), V((k, y, lo)), V((k * 1.02, y, (lo + hi) / 2 + .05)), V((k * .90, y, hi)), V((-k * .90, y, hi)), V((-k * 1.02, y, (lo + hi) / 2 + .05))] for y, lo, hi, k in cab]
    part.loft(rings, "white", colors=lambda i, j: "ink" if i == 1 and j == 3 else "white")
    for s in (-1, 1):
        for ring_ in ([V((s * 1.0, -1.05, 1.50)), V((s * 1.0, -1.80, 1.50)), V((s * .95, -1.36, 2.12)), V((s * .95, -1.05, 2.18))],):
            part.face(ring_ if s < 0 else ring_[::-1], "glass")
        x = s * (w + .008)
        for v0, v1, color in ((.98, 1.18, "crimson"), (1.22, 1.30, "yellow")):
            ring_ = [V((x, y0 - .1, v0)), V((x, y1, v0)), V((x, y1, v1)), V((x, y0 - .1, v1))]
            part.face(ring_ if s > 0 else ring_[::-1], color)
        kit.text(part, "AMBULANCIA", .28, kit.frame(V((s * (w + .01), .95, 1.55)), (0, s, 0), (0, 0, 1)), "crimson", weight=1.6)
        for bx, by, bw, bh in ((0, 0, .56, .18), (0, 0, .18, .56)):  # a cross
            c = V((s * (w * .965 + .03), .95, 2.10))
            q = [c + V((0, u * bw / 2, v * bh / 2)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            part.face(q if s > 0 else q[::-1], "way_green")
        for y in (-2.05, 1.75):
            tyre(part, s * .88, y, .36, .24, "roof_b")
        part.box((.26, .06, .16), (s * .66, -2.90, .80), "lens", .02)
        part.box((.12, .05, .30), (s * .93, y1 + .02, 1.2), "red_light", .01)
        # The leaves of the rear, folded against the sides.
        turn = Matrix.Rotation(s * math.radians(-12), 3, "Z")
        part.box((.05, .92, 1.95), (s * 1.14, y1 + .44, 1.52), "white", .02, turn=turn)
        part.box((.02, .60, .60), (s * 1.17, y1 + .44, 1.98), "glass", turn=turn)
        part.box((.03, .80, .18), (s * 1.165, y1 + .44, 1.08), "crimson", turn=turn)
    part.box((1.5, .16, .24), (0, -2.90, .50), "plastic", .03)
    part.box((1.4, .30, .10), (0, y1 + .16, .44), "plastic", .02)
    part.box((1.3, .34, .10), (0, -.62, 2.60), "plastic", .03)      # foot of the lamps
    # Inside: a bench, cupboards and the stretcher.
    part.box((.42, 2.4, .46), (-.70, 1.35, .74), "way_blue", .03)
    part.box((.34, 3.0, .42), (.74, 1.15, 2.05), "roof_b", .02)
    part.box((.34, 1.1, .9), (.74, -.2, .96), "roof_b", .02)
    part.box((.56, 1.9, .10), (.18, 1.45, .96), "gas", .03)
    part.box((.50, .38, .10), (.18, .70, 1.05), "white", .03)
    for x in (-.04, .40):
        for y in (.75, 2.2):
            bar(part, (x, y, .50), (x, y, .92), .04, "steel")
    return part


def beacon(long=1.2, colors=("red_light", "red_light"), high=.16):
    """A bar of lamps for a roof; `sirena` in its name makes it turn."""
    part = Part()
    for s, color in zip((-1, 1), colors):
        part.box((long * .42, .24, high), (s * long * .27, 0, high / 2), color, .03, slot=GLOW)
    part.box((long * .12, .22, high * .8), (0, 0, high * .4), "roof_b", .02)
    return part


def army_truck(cover=True):
    """Six wheels, a cab and a bed under canvas. Looks towards -Y."""
    part = Part()
    part.box((1.0, 7.0, .26), (0, .1, .86), "iron", .03)
    cab = [(-3.45, .75, 1.55, 1.05), (-3.35, .70, 1.72, 1.10), (-2.45, .66, 1.86, 1.14), (-2.30, .66, 2.72, 1.05), (-1.20, .66, 2.78, 1.05), (-1.15, .66, 2.70, 1.14)]
    rings = [[V((-k, y, lo)), V((k, y, lo)), V((k * (1.06 if hi > 2 else 1), y, 1.80 if hi > 2 else hi * .95)), V((k * .88, y, hi)), V((-k * .88, y, hi)), V((-k * (1.06 if hi > 2 else 1), y, 1.80 if hi > 2 else hi * .95))] for y, lo, hi, k in cab]
    part.loft(rings, "olive", colors=lambda i, j: "glass" if i == 2 and j == 3 else ("olive_dk" if i == 0 else "olive"))
    part.box((1.3, .06, .60), (0, -3.47, 1.25), "olive_dk", .02)
    for k in range(6):
        part.box((.06, .05, .52), (-.5 + k * .2, -3.51, 1.25), "iron")
    part.box((2.3, .20, .26), (0, -3.62, .78), "olive_dk", .04)
    for s in (-1, 1):
        part.lathe([(.14, 0), (.13, .05)], 10, (s * .84, -3.50, 1.30), "lens", "Y", turn=Matrix.Rotation(math.pi, 3, "Z"))
        ring = [V((s * 1.125, -2.12, 1.86)), V((s * 1.125, -1.34, 1.86)), V((s * 1.02, -1.38, 2.50)), V((s * 1.02, -2.12, 2.50))]
        part.face(ring if s > 0 else ring[::-1], "glass")
        for y in (-2.65, 1.55, 2.75):
            tyre(part, s * .96, y, .52, .34, "olive_dk")
        part.box((.46, 1.3, .08), (s * .98, -2.65, 1.22), "olive_dk", .03)
        part.box((.05, 4.5, .62), (s * 1.18, 1.22, 1.42), "olive", .01)
        for k in range(4):
            part.box((.03, .10, .62), (s * 1.215, -.6 + k * 1.22, 1.42), "olive_dk")
    part.box((2.4, 4.5, .12), (0, 1.22, 1.10), "olive_dk", .01)
    part.box((2.4, .05, .62), (0, 3.45, 1.42), "olive", .01)
    if cover:
        arch = [(-1.18, 1.72), (-1.18, 2.62), (-.98, 2.96), (-.5, 3.12), (.5, 3.12), (.98, 2.96), (1.18, 2.62), (1.18, 1.72)]
        cuts = [-1.0, .1, 1.2, 2.3, 3.44]
        for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
            for (x0, z0), (x1, z1) in zip(arch, arch[1:]):
                sag = -.05
                m = (a + b) / 2
                for p, q, u, v in ((a, m, 0, sag), (m, b, sag, 0)):
                    part.face([V((x0, p, z0 + u)), V((x0, q, z0 + v)), V((x1, q, z1 + v)), V((x1, p, z1 + u))][::-1], ("olive_lt", "olive")[(n + (x0 > 0)) % 2])
                    part.face([V((x0, p, z0 + u)), V((x0, q, z0 + v)), V((x1, q, z1 + v)), V((x1, p, z1 + u))], "olive_dk")
        part.face([V((x, cuts[0], z)) for x, z in arch], "olive_lt")
    else:
        for y in (-1.0, .5, 2.0, 3.4):
            for s in (-1, 1):
                bar(part, (s * 1.15, y, 1.7), (s * 1.10, y, 2.7), .05, "iron")
            bar(part, (-1.10, y, 2.7), (1.10, y, 2.7), .05, "iron")
    return part


def fuel_truck():
    part = Part()
    part.box((.9, 8.4, .24), (0, .3, .84), "iron", .03)
    part.loft([[V((-k, y, lo)), V((k, y, lo)), V((k * .95, y, hi)), V((-k * .95, y, hi))] for y, lo, hi, k in ((-3.95, .55, 1.65, 1.08), (-3.85, .5, 1.75, 1.15), (-3.45, .5, 2.72, 1.12), (-2.15, .5, 2.78, 1.12))], "yellow", colors=lambda i, j: "ink" if i == 1 and j == 2 else "yellow")
    part.lathe([(.55, -1.9), (1.08, -1.7), (1.14, -.5), (1.14, 3.0), (1.08, 4.2), (.55, 4.4)], 16, (0, 0, 2.02), "white", "Y", colors=("roof_b", "white", "white", "white", "roof_b"))
    for s in (-1, 1):
        for y in (-3.1, 2.2, 3.3):
            tyre(part, s * .94, y, .50, .32, "roof_b")
        kit.text(part, "COMBUSTIBLE", .42, kit.frame(V((s * 1.155, 1.2, 2.10)), (0, s, 0), (0, 0, 1)), "crimson", weight=1.6)
        part.box((.05, 6.0, .26), (s * 1.10, 1.2, 1.18), "yellow", .01)
        ring = [V((s * 1.135, -3.30, 1.72)), V((s * 1.135, -2.35, 1.72)), V((s * 1.125, -2.35, 2.45)), V((s * 1.125, -3.30, 2.45))]
        part.face(ring if s > 0 else ring[::-1], "glass")
    part.box((2.2, .24, .30), (0, -4.0, .62), "plastic", .04)
    return part


def tug():
    """The little tractor of the luggage."""
    part = Part()
    part.box((1.3, 2.7, .62), (0, 0, .68), "yellow", .06)
    part.box((1.2, 1.0, .28), (0, -.75, 1.10), "yellow_dk", .05)
    part.box((.50, .42, .14), (-.28, .45, 1.08), "plastic", .03)
    part.box((.50, .12, .5), (-.28, .72, 1.34), "plastic", .03)
    bar(part, (-.28, -.16, 1.2), (-.28, .08, 1.52), .05, "ink")
    for s in (-1, 1):
        for y in (-.85, .85):
            tyre(part, s * .58, y, .34, .24, "roof_b")
        bar(part, (s * .58, -.3, 1.0), (s * .58, -.3, 1.95), .05, "ink")
        bar(part, (s * .58, 1.0, 1.0), (s * .58, 1.0, 1.95), .05, "ink")
    part.box((1.3, 1.5, .05), (0, .35, 1.97), "roof", .02)
    return part


def dolly(seed=0, load=9):
    """A cart of the luggage train with its curtains, full of cases."""
    part, rng = Part(), random.Random(seed)
    part.box((1.5, 2.9, .12), (0, 0, .52), "column_dk", .02)
    part.box((1.55, 2.95, .07), (0, 0, 2.02), "roof", .02)
    for x in (-.72, .72):
        for y in (-1.42, 1.42):
            bar(part, (x, y, .5), (x, y, 2.0), .06, "yellow")
            tyre(part, x * .86, y * .72, .22, .14, "yellow_dk")
    part.box((1.5, .04, 1.4), (0, 1.45, 1.28), "column", .01)
    part.box((1.5, .04, 1.4), (0, -1.45, 1.28), "column", .01)
    bar(part, (0, -1.5, .5), (0, -2.2, .42), .06, "iron")
    if rng.random() < .6:
        part.box((.03, 1.4, 1.35), (-.75, .74, 1.30), rng.choice(("way_blue", "crimson", "gas")), .01)
    for n in range(load):
        case(part, rng, rng.uniform(-.38, .38), -1.1 + (n % 5) * .55, .58 + (.42 if n >= 5 else 0), rng.uniform(-14, 14), lying=True)
    return part


BAGS = ("crimson", "way_blue", "violet", "gas", "sea", "ink", "yellow", "way_green", "seat", "flower_pink", "oak_dk", "zocalo_blue", "bus_red", "wall_ochre")


def case(part, rng, x, y, z, turn=0.0, lying=False, kind=None, color=None, tall=None):
    """One piece of luggage, standing or lying, in Blender's x, y."""
    kind = kind or rng.choices(("hard", "soft", "bag", "box"), (5, 4, 3, 1))[0]
    color = color or rng.choice(BAGS)
    h, w, d = tall or rng.uniform(.54, .76), rng.uniform(.38, .48), rng.uniform(.22, .29)
    base = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    if lying:
        base = base @ Matrix.Translation((0, h / 2, d / 2)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    p = Part()
    if kind == "bag":
        p.box((w * 1.2, d * 1.15, h * .52), (0, 0, h * .27), color, .06, taper=(.86, .80))
        bar(p, (-.12, 0, h * .52), (-.08, 0, h * .66), .03, "ink")
        bar(p, (.12, 0, h * .52), (.08, 0, h * .66), .03, "ink")
        bar(p, (-.09, 0, h * .66), (.09, 0, h * .66), .03, "ink")
    elif kind == "box":
        p.box((w, d * 1.3, h * .6), (0, 0, h * .3), "card", .01)
        p.box((.07, d * 1.3 + .01, h * .6 + .01), (0, 0, h * .3), "card_dk")
    else:
        p.box((w, d, h - .06), (0, 0, h / 2 + .03), color, .035)
        for k in (-1, 1):
            p.box((.05, .05, .06), (k * w * .36, 0, .03), "rubber")
            if kind == "hard":
                p.box((.03, d + .012, h * .78), (k * w * .22, 0, h / 2 + .03), "plastic")
        if kind == "soft":
            p.box((w * .74, .05, h * .42), (0, -d / 2 - .015, h * .36), color, .02)
        if not lying and rng.random() < .75:
            for k in (-1, 1):
                bar(p, (k * .10, d * .3, h - .05), (k * .10, d * .3, h + .34), .02, "steel")
            bar(p, (-.11, d * .3, h + .34), (.11, d * .3, h + .34), .035, "ink")
        if rng.random() < .5:
            p.box((.05, .004, .12), (w * .3, -d / 2 - .045, h * .78), "white")
    part.add(p, base)
    p.bm.free()


def luggage(seed=0, count=1, lying=0):
    """Cases left in a heap, or one alone."""
    part, rng = Part(), random.Random(seed)
    for k in range(count):
        a = rng.uniform(0, math.tau)
        r = 0 if count == 1 else .34 + .10 * k
        case(part, rng, r * math.cos(a + k * 2.4), r * math.sin(a + k * 2.4), 0, rng.uniform(-30, 30) + 90 * (k % 3 == 2), lying=k < lying)
    return part


def open_case(seed=0):
    """A case that somebody opened in a hurry: clothes over its edge, a toy."""
    part, rng = Part(), random.Random(seed)
    color = rng.choice(BAGS)
    for s in (-1, 1):
        part.box((.62, .42, .12), (0, s * .22, .06), color, .03)
        part.box((.56, .36, .02), (0, s * .22, .122), "ink")
    for k in range(9):
        part.box((rng.uniform(.18, .34), rng.uniform(.14, .26), .05), (rng.uniform(-.4, .4), rng.uniform(-.55, .45), .13 + .01 * k if k < 6 else .03), rng.choice(("white", "crimson", "way_blue", "yellow", "flower_pink", "sea_lt", "band")), .015, turn=Matrix.Rotation(rng.uniform(0, 3), 3, "Z"))
    return part


def trolley(seed=0, load=3):
    """A cart for luggage, with what somebody left on it."""
    part, rng = Part(), random.Random(seed)
    for s in (-1, 1):
        bar(part, (s * .27, -.45, .16), (s * .27, .42, .20), .04, "steel")
        bar(part, (s * .27, .42, .20), (s * .25, .50, 1.02), .04, "steel")
        part.lathe([(.08, -.03), (.08, .03)], 8, (s * .27, .38, .08), "rubber", "X")
    part.lathe([(.08, -.03), (.08, .03)], 8, (0, -.42, .08), "rubber", "X")
    part.box((.62, .06, .06), (0, .51, 1.03), "crimson", .02)
    part.box((.52, .85, .03), (0, -.02, .19), "steel_dk", .01)
    part.box((.50, .03, .22), (0, .46, .84), "yellow", .01)
    for k in range(load):
        case(part, rng, rng.uniform(-.04, .04), -.36, .21 + k * .27, rng.uniform(-6, 6), lying=True, kind="hard" if k == 0 else None)
    return part


def bear(part, x, y, z, turn=0.0, color="oak_dk"):
    """A toy: sitting, thirty centimetres tall."""
    p = Part()
    p.box((.15, .12, .16), (0, 0, .08), color, .045)
    p.box((.13, .11, .12), (0, 0, .22), color, .04)
    p.box((.05, .03, .04), (0, -.06, .205), "oak_lt", .01)
    for s in (-1, 1):
        p.box((.045, .04, .045), (s * .055, 0, .29), color, .012)
        p.box((.05, .13, .05), (s * .055, -.09, .03), color, .018)
        p.box((.045, .05, .11), (s * .095, -.02, .11), color, .015)
        p.box((.012, .01, .012), (s * .03, -.056, .24), "ink")
    part.add(p, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))
    p.bm.free()


def toy_plane(part, x, y, z, turn=0.0, color="yellow"):
    p = Part()
    p.box((.05, .30, .05), (0, 0, .05), color, .015)
    p.box((.34, .07, .012), (0, -.02, .055), "crimson", .004)
    p.box((.13, .05, .010), (0, .13, .06), "crimson", .004)
    p.box((.012, .06, .08), (0, .13, .10), color, .004)
    part.add(p, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))
    p.bm.free()


CLOTH = ("way_blue", "crimson", "sea", "flower_pink", "wall_ochre", "violet", "way_green", "gas")


def slept(seed=0, beds=3, toy=None):
    """Where a family spent the night: flat boxes on the floor, blankets thrown back, bags as
    pillows, what they ate from. About 3 m by 2; the heads are at +Y."""
    part, rng = Part(), random.Random(seed)
    for k in range(beds):
        x = (k - (beds - 1) / 2) * .92 + rng.uniform(-.05, .05)
        turn = Matrix.Rotation(rng.uniform(-.08, .08), 3, "Z")
        short = 1.0 if k < beds - 1 or beds < 3 else .74            # one of them was small
        part.box((.86, 1.9 * short, .02), (x, .95 * (1 - short), .012), rng.choice(("card", "card_dk", "card")), .004, turn=turn)
        color = CLOTH[(seed * 3 + k * 2) % len(CLOTH)]
        # The blanket: a lying sheet of folds, thrown to one side.
        n, long, wide = 6, 1.25 * short, .80
        lean = rng.uniform(-.22, .22)
        spot = lambda i, j: V((x + (i / 4 - .5) * wide + lean * (j / n) ** 2, .35 - long * j / n + rng.uniform(-.02, .02), .035 + .045 * (1 + math.sin(i * 1.9 + j * 1.3 + seed + k)) * (.5 + j / n)))
        grid = [[spot(i, j) for i in range(5)] for j in range(n + 1)]
        for j in range(n):
            for i in range(4):
                part.face([grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1], grid[j][i]], color if (i + j) % 3 else ("white_dk" if k == 1 else color))
        for i in range(4):
            part.face([V((grid[n][i].x, grid[n][i].y, .02)), V((grid[n][i + 1].x, grid[n][i + 1].y, .02)), grid[n][i + 1], grid[n][i]], color)
        for j in range(n):
            for i, flip in ((0, False), (4, True)):
                ring = [V((grid[j][i].x, grid[j][i].y, .02)), V((grid[j + 1][i].x, grid[j + 1][i].y, .02)), grid[j + 1][i], grid[j][i]]
                part.face(ring[::-1] if flip else ring, color)
        part.box((.46, .30, .12), (x + rng.uniform(-.08, .08), .76, .085), ("white", "band", "sea_lt")[(seed + k) % 3], .04, turn=Matrix.Rotation(rng.uniform(-.3, .3), 3, "Z"))
    edge = beds * .46 + .12
    part.lathe([(.045, 0), (.045, .20), (.02, .24), (.02, .27)], 8, (edge, .55, 0), "sea_lt", colors=("sea_lt", "sea_lt", "way_blue", "way_blue"))
    part.lathe([(.075, 0), (.085, .20), (.05, .24), (.05, .28)], 10, (edge + .18, .30, 0), ("crimson", "way_green")[seed % 2])
    for k in range(3):
        part.lathe([(.035, 0), (.045, .09)], 8, (edge + rng.uniform(-.1, .3), rng.uniform(-.7, .1), 0), "white")
    if toy == "bear":
        bear(part, -edge + .30, .10, .10, 30)
    elif toy == "plane":
        toy_plane(part, edge + .05, -.35, 0, 50)
    elif toy == "ball":
        part.lathe([(.02, 0), (.10, .035), (.13, .12), (.10, .205), (.02, .24)], 10, (edge + .1, -.6, 0), "yellow", colors=("crimson", "yellow", "way_blue", "crimson"))
    return part


def pack_(seed=0, color=None):
    """A rucksack, sitting."""
    part, rng = Part(), random.Random(seed)
    color = color or rng.choice(BAGS)
    part.box((.34, .22, .46), (0, 0, .23), color, .07, taper=(.82, .80))
    part.box((.26, .08, .22), (0, -.13, .14), color, .03)
    part.box((.20, .01, .02), (0, -.175, .22), "ink")
    for s in (-1, 1):
        bar(part, (s * .10, .12, .40), (s * .13, .15, .06), .03, "ink")
    return part


def left_behind(seed=0, long=4.2, deep=2.0):
    """The heap of what was not allowed to board: cases in three layers, a pram, a guitar."""
    part, rng = Part(), random.Random(seed)
    for level, (share, high) in enumerate(((1.0, 0), (.66, .30), (.34, .60))):
        nx, ny = max(1, round(long * share / .74)), max(1, round(deep * share / .66))
        for i in range(nx):
            for j in range(ny):
                x, y = ((i + .5) / nx - .5) * long * share, ((j + .5) / ny - .5) * deep * share
                case(part, rng, x + rng.uniform(-.08, .08), y - .28 + rng.uniform(-.06, .06), high + rng.uniform(0, .03), rng.uniform(-24, 24) + 90 * (rng.random() < .3), lying=True)
    for k in range(5):                                              # some still stand before it
        case(part, rng, -long / 2 + .4 + k * long / 4.6, -deep / 2 - .32 + rng.uniform(-.1, .1), 0, rng.uniform(-30, 30))
    # The guitar in its bag, leaning on the heap.
    p = Part()
    p.box((.38, .11, .46), (0, 0, .25), "ink", .08)
    p.box((.27, .11, .30), (0, 0, .60), "ink", .07)
    p.box((.10, .08, .48), (0, 0, .92), "ink", .03)
    part.add(p, Matrix.Translation((long * .30, -deep / 2 + .16, .0)) @ Matrix.Rotation(-.34, 4, "X") @ Matrix.Rotation(.12, 4, "Y"))
    p.bm.free()
    return part


def pram():
    part = Part()
    for s in (-1, 1):
        for y, r in ((-.32, .09), (.32, .12)):
            part.lathe([(r, -.02), (r, .02)], 10, (s * .24, y, r), "rubber", "X")
        bar(part, (s * .22, -.32, .10), (s * .20, .24, .58), .025, "steel")
        bar(part, (s * .22, .32, .12), (s * .20, -.16, .52), .025, "steel")
        bar(part, (s * .20, .24, .58), (s * .20, .50, 1.0), .025, "steel")
    bar(part, (-.21, .50, 1.0), (.21, .50, 1.0), .035, "ink")
    part.box((.40, .60, .16), (0, 0, .46), "sea", .05)
    part.box((.38, .10, .42), (0, .24, .68), "sea", .04, turn=Matrix.Rotation(-.25, 3, "X"))
    part.lathe([(.30, 0), (.27, .12), (.16, .22), (.02, .26)], 10, (0, .14, .82), "sea_lt")
    return part


def blankets(columns=5, seed=2):
    """A folding table with folded blankets, each with its number: one a family."""
    part, rng, number = Part(), random.Random(seed), 12
    long = columns * .56 + .2
    part.box((long, .70, .04), (0, 0, .72), "roof", .01)
    for s in (-1, 1):
        for y in (-.28, .28):
            bar(part, (s * (long / 2 - .1), y, 0), (s * (long / 2 - .1), y, .70), .04, "steel_dk")
    for c in range(columns):
        x, high = (c - (columns - 1) / 2) * .56, .74
        for k in range((5, 3, 6, 1, 4)[c % 5]):
            color = ("olive", "olive_lt", "carpet", "olive_dk")[(c + k) % 4]
            part.box((.48, .52, .085), (x + rng.uniform(-.02, .02), rng.uniform(-.02, .02), high + .043), color, .025)
            part.box((.15, .012, .058), (x, -.275, high + .044), "white")
            kit.text(part, str(number), .042, kit.frame(V((x, -.284, high + .044)), (1, 0, 0), (0, 0, 1)), "crimson", weight=1.3)
            number += 1
            high += .088
    return part


CARS = {"taxi": ("yellow", 4.1, 1.50), "white": ("white", 4.4, 1.46), "red": ("crimson", 4.0, 1.50), "blue": ("way_blue", 4.4, 1.46), "silver": ("chrome", 4.5, 1.46), "jeep": ("sea", 4.4, 1.74), "dark": ("seat", 4.4, 1.46)}


def queue_car(kind="taxi", seed=0, boot=False):
    """A car of the jam that one does not get into: nose towards -Y, as wide and as tall as the
    real ones, but with a tenth of the faces of the models one can drive."""
    part = Part()
    color, long, tall = CARS[kind]
    h, w = long / 2, .85
    belt, low, up = .90, .26, tall
    side = [(-h, .40), (-h + .06, .66), (-h + .95, .84), (h - .85, .92), (h - .04, .86), (h, .42)]
    ring = lambda y, z, s: [V((-s, y, low)), V((s, y, low)), V((s + .02, y, (low + z) / 2)), V((s - .02, y, z)), V((s - .16, y, z + .035)), V((-s + .16, y, z + .035)), V((-s + .02, y, z)), V((-s - .02, y, (low + z) / 2))]
    rings = [ring(y, z, w - (.07 if n in (0, 5) else 0)) for n, (y, z) in enumerate(side)]
    part.loft(rings, color, colors=lambda i, j: "plastic" if j == 0 else color)
    a, b, c, d = -h + 1.05, -h + 1.75, h - 1.25, h - .55         # the glazed top
    if kind == "jeep":
        c, d = h - .55, h - .15
    base = [V((s * (w - .08), y, belt)) for s, y in ((-1, a), (1, a), (1, d), (-1, d))]
    roof = [V((s * (w - .20), y, up)) for s, y in ((-1, b), (1, b), (1, c), (-1, c))]
    for i in range(4):
        j = (i + 1) % 4
        p, q, r, t = base[i], base[j], roof[j], roof[i]
        part.face([p, q, r, t], color)
        inner = [m + (n - m).normalized() * .09 for m, n in ((p, r), (q, t), (r, p), (t, q))]
        out = (q - p).cross(t - p).normalized() * .012
        part.face([v + out for v in inner], "ink")
        if i % 2:                                                # the post between its doors
            m0, m1 = (p + q) / 2, (t + r) / 2
            g = (q - p).normalized() * .05
            part.face([v + out * 1.8 for v in (m0 - g, m0 + g, m1 + g, m1 - g)], color)
    part.box(((w - .20) * 2, c - b, .05), (0, (b + c) / 2, up + .012), color, .02)
    for s in (-1, 1):
        for y in (-h + .80, h - .80):
            part.lathe([(.33, -.02), (.33, .10), (.20, .11)] if s > 0 else [(.20, -.11), (.33, -.10), (.33, .02)], 12, (s * (w - .08), y, .33), "rubber", "X")
            part.lathe([(.19, -.012), (.17, .012)], 8, (s * (w + .035), y, .33), "steel", "X")
        part.box((.30, .05, .13), (s * .60, -h + .05, .62), "white", .02)
        part.box((.26, .05, .15), (s * .62, h - .01, .72), "crimson", .02)
        part.box((.14, .10, .10), (s * (w + .06), a + .22, belt + .06), color, .02)
        part.box((.02, .18, .03), (s * (w + .012), .30, .80), "plastic")
    part.box((1.5, .10, .16), (0, -h + .0, .40), "plastic", .03)
    part.box((1.5, .10, .16), (0, h - .0, .42), "plastic", .03)
    for y in (-h - .055, h + .055):
        part.box((.33, .012, .11), (0, y, .43), "yellow_lt")
    if kind == "taxi":
        part.box((.46, .16, .13), (0, (b + c) / 2 - .3, up + .10), "white", .02)
        for s in (-1, 1):
            for k in range(7):
                part.box((.01, .10, .07), (s * (w + .022), -.75 + k * .25, .70 + .07 * (k % 2)), "ink")
    if boot:                                                     # its lid up, empty
        part.box((1.35, .06, .62), (0, h - .42, 1.22), color, .02, turn=Matrix.Rotation(-.35, 3, "X"))
        part.box((1.30, .50, .02), (0, h - .36, .945), "ink")
    return part


def light_tower(tall=7.5):
    """A mast with four floodlights on a trailer; the lamps are lit in a piece of their own."""
    part = Part()
    part.box((1.3, 2.2, .9), (0, 0, .85), "gold", .06)
    part.box((1.2, .05, .5), (0, -1.11, .9), "ink")
    part.lathe([(.09, 1.2), (.06, tall)], 8, (0, .2, 0), "steel")
    for s in (-1, 1):
        tyre(part, s * .72, 0, .34, .2, "roof_b")
        for y in (-1, 1):
            bar(part, (s * .5, y * .9, .5), (s * 1.3, y * 1.5, .06), .07, "iron")
    bar(part, (-.95, .2, tall - .1), (.95, .2, tall - .1), .07, "steel_dk")
    for k in range(4):
        part.box((.40, .16, .32), (-.75 + k * .5, .08, tall - .1), "plastic", .03, turn=Matrix.Rotation(-.5, 3, "X"))
    return part


def light_tower_lamps(tall=7.5):
    part = Part()
    for k in range(4):
        part.box((.33, .02, .25), (-.75 + k * .5, -.01, tall - .145), "lens", turn=Matrix.Rotation(-.5, 3, "X"), slot=GLOW)
    return part


def work_light(tall=2.3):
    """A lamp of the works on three legs; what shines is a piece of its own."""
    part = Part()
    for k in range(3):
        a = math.tau * (k + .25) / 3
        bar(part, (.42 * math.cos(a), .42 * math.sin(a), .02), (0, 0, .95), .035, "yellow")
    bar(part, (0, 0, .9), (0, 0, tall - .2), .04, "steel")
    bar(part, (-.38, 0, tall - .2), (.38, 0, tall - .2), .04, "steel")
    for x in (-.24, .24):
        part.box((.34, .12, .26), (x, .02, tall - .02), "yellow", .02, turn=Matrix.Rotation(-.35, 3, "X"))
    return part


def work_light_lamps(tall=2.3, slot=GLOW):
    part = Part()
    for x in (-.24, .24):
        part.box((.28, .02, .20), (x, -.055, tall - .045), "lens", turn=Matrix.Rotation(-.35, 3, "X"), slot=slot)
    return part


def tube_light(long=1.5, hang=.5, slot=GLOW):
    """A cold tube that hangs from the ceiling: its box, and what shines."""
    part, lit = Part(), Part()
    part.box((long + .1, .20, .07), (0, 0, .05), "white", .01)
    for x in (-long * .4, long * .4):
        bar(part, (x, 0, .08), (x, 0, hang), .015, "steel")
    lit.box((long, .10, .05), (0, 0, 0), "lens", slot=slot)
    return part, lit


def cone():
    part = Part()
    part.box((.36, .36, .04), (0, 0, .02), "plastic", .01)
    part.lathe([(.14, .04), (.105, .22), (.07, .42), (.03, .66)], 10, (0, 0, 0), "gas", colors=("gas", "white", "gas"))
    return part


def jersey(seed=0, words=None):
    """A block of the army's: two metres of concrete, painted by turns."""
    part = Part()
    prof = [(-.30, 0), (.30, 0), (.30, .10), (.12, .36), (.09, .86), (-.09, .86), (-.12, .36), (-.30, .10)]
    cuts = [-1, -.34, .34, 1]
    for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
        part.loft([[V((a, y, z)) for y, z in prof], [V((b, y, z)) for y, z in prof]], ("gas", "white", "gas")[n] if seed % 2 else "concrete", caps=(n == 0, n == 2))
    return part


def sandbags(long=2.4, rows=4, seed=0):
    part, rng = Part(), random.Random(seed)
    for r in range(rows):
        n = int(long / .52)
        for k in range(n):
            x = -long / 2 + .26 + k * .52 + (.26 if r % 2 else 0)
            if x < long / 2:
                part.box((.54, .32, .18), (x, rng.uniform(-.03, .03), .09 + r * .165), rng.choice(("cover", "cover_dk", "plank")), .055, turn=Matrix.Rotation(rng.uniform(-.08, .08), 3, "Z"))
    return part


def mesh_fence(long=3.0, tall=2.4, wire=True):
    """A panel of the army's fence: a frame, a net of wide squares and a roll of wire on top."""
    part = Part()
    for x in (0, long):
        bar(part, (x, 0, 0), (x, 0, tall), .06, "steel")
    for z in (.12, tall / 2, tall):
        bar(part, (0, 0, z), (long, 0, z), .045, "steel")
    for k in range(1, int(long / .30)):
        bar(part, (k * .30, 0, .12), (k * .30, 0, tall), .012, "steel_dk")
    for k in range(1, int(tall / .30)):
        bar(part, (0, 0, .12 + k * .30), (long, 0, .12 + k * .30), .012, "steel_dk")
    if wire:
        path = [V((long * k / 60, .20 * math.cos(k * 1.05), tall + .20 + .20 * math.sin(k * 1.05))) for k in range(61)]
        part.sweep([(.012, 0), (-.006, .010), (-.006, -.010)], path, "steel")
    for x in (.3, long - .3):
        part.box((.5, .5, .14), (x, 0, .07), "concrete", .02)
    return part


# -- the hall --------------------------------------------------------------------------------
def partition(part, x0, z0, x1, z1, tall, colors=("white", "white_dk"), holes=(), thick=.24, base=K, foot="column_dk", foot_high=.14):
    """An inner wall between two spots, seen from its first side, with openings (from, to, height)."""
    w = wall(part, x0, z0, x1, z1, 0)
    spans, at = [], 0.0
    for a, b, h in sorted(holes):
        if a > at:
            spans.append((at, a, base))
        spans.append((a, b, h))
        at = b
    if at < w.long:
        spans.append((at, w.long, base))
    for a, b, low in spans:
        if low >= tall - .01:
            continue
        w.slab(a, b, low, tall, colors[0], thick / 2, 0)
        w.slab(a, b, low, tall, colors[1], 0, -thick / 2)
        if low == base and foot:
            w.slab(a, b, base, base + foot_high, foot, thick / 2 + .015, -thick / 2 - .015)
    for a, b, h in holes:                                       # the lining of an opening
        for u in (a, b):
            w.slab(u - .05, u + .05, base, h, "column", thick / 2 + .03, -thick / 2 - .03)
        w.slab(a - .05, b + .05, h - .02, h + .08, "column", thick / 2 + .03, -thick / 2 - .03)
    return w


def inner_leaf(wide=1.0, tall=2.1, color="way_blue", pane=False):
    """A door of the staff, from its hinge at x = 0."""
    part = Part()
    part.box((wide, .05, tall), (wide / 2, 0, tall / 2 + .01), color, .01)
    for s in (-1, 1):
        part.box((wide - .04, .012, .24), (wide / 2, s * .03, .14), "steel")
        part.box((.12, .05, .03), (wide - .12, s * .05, 1.02), "steel", .008)
        if pane:
            part.box((.18, .012, .7), (wide * .68, s * .03, 1.5), "glass_lt")
    return part


def ceiling(part, x0, z0, x1, z1, y0, y1, strips=(), dark="ceil", line="ceil_lt", step=2.4, lights=True):
    """A dark ceiling of squares from y0 at z0 to y1 at z1, crossed by strips of wood with
    white lights in a row. `strips`: the x of each."""
    h = lambda z: y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    n = max(1, round(abs(z1 - z0) / 6))
    cuts = sorted({x0, x1, *[x for x in strips if x0 < x < x1]})
    for a, b in zip(cuts, cuts[1:]):
        for k in range(n):
            za, zb = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
            part.face([P(a, zb, h(zb)), P(b, zb, h(zb)), P(b, za, h(za)), P(a, za, h(za))][::-1 if zb > za else 1], dark if (k + round(a)) % 3 else "soffit")
    g = .025
    for k in range(1, round((x1 - x0) / step)):
        x = x0 + k * step
        if all(abs(x - s) > .8 for s in strips):
            part.face([P(x - g, z1, h(z1) - .012), P(x + g, z1, h(z1) - .012), P(x + g, z0, h(z0) - .012), P(x - g, z0, h(z0) - .012)][::-1 if z1 > z0 else 1], line)
    for k in range(1, round(abs(z1 - z0) / step)):
        z = z0 + (z1 - z0) * k / round(abs(z1 - z0) / step)
        part.face([P(x0, z + g, h(z) - .010), P(x1, z + g, h(z) - .010), P(x1, z - g, h(z) - .010), P(x0, z - g, h(z) - .010)][::-1], line)
    for x in strips:
        for k in range(n):
            za, zb = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
            for a, b, color in ((x - .62, x - .22, "oak"), (x - .22, x + .22, "oak_dk"), (x + .22, x + .62, "oak_lt")):
                part.face([P(a, zb, h(zb) - .05), P(b, zb, h(zb) - .05), P(b, za, h(za) - .05), P(a, za, h(za) - .05)][::-1 if zb > za else 1], color)
        m = round(abs(z1 - z0) / 3.2)
        for k in range(m if lights else 0):
            z = z0 + (z1 - z0) * (k + .5) / m
            part.box((.30, 1.5, .05), P(x, z, h(z) - .07), "lens")
    return h


def rounds(part, spots, h, r=.17):
    """Round lamps let into a ceiling, unlit."""
    for x, z in spots:
        part.lathe([(r + .05, -.02), (r, -.05)], 10, P(x, z, h(z)), "lens", colors=("white",))


def column(tall, r=.52, notice=None):
    part = Part()
    part.lathe([(r + .05, 0), (r + .05, .12), (r, .14), (r, tall)], 16, (0, 0, 0), "column", colors=("steel", "steel", "column"))
    if notice:
        part.lathe([(r + .03, 1.2), (r + .03, 2.7)], 16, (0, 0, 0), "ink")
        kit.text(part, notice, .16, kit.frame(V((0, -r - .04, 1.95)), (1, 0, 0), (0, 0, 1)), "gold", weight=1.3)
    return part


def capsule():
    """The white oval casings of the hall, with their steel ring."""
    part = Part()
    oval = lambda k, z: [V((1.02 * k * math.cos(math.tau * i / 18), .46 * k * math.sin(math.tau * i / 18), z)) for i in range(18)]
    part.loft([oval(.97, 0), oval(1, .10), oval(1, 2.42), oval(.96, 2.5)], "white", colors=lambda i, j: ("column_dk", "white" if j % 2 else "white_dk", "white")[i])
    ring = [V((1.24 * math.cos(math.tau * i / 18), .68 * math.sin(math.tau * i / 18), .36)) for i in range(18)]
    part.sweep([(.03, 0), (0, .03), (-.03, 0), (0, -.03)], ring, "steel", closed=True)
    for i in (1, 4, 8, 10, 13, 17):
        a = math.tau * i / 18
        bar(part, (1.24 * math.cos(a), .68 * math.sin(a), 0), (1.24 * math.cos(a), .68 * math.sin(a), .36), .05, "steel_dk")
    return part


def rope(path, posts=True, color="ink", fallen=()):
    """Steel posts with a tape between them. `path`: points of the plan. `fallen`: which lie."""
    part = Part()
    points = [P(x, z, K) for x, z in path]
    for n, p in enumerate(points):
        if n in fallen:
            part.lathe([(.18, 0), (.17, .04)], 10, (p.x, p.y, p.z + .17), "steel", "X")
            bar(part, p + V((.05, 0, .17)), p + V((.95, .1, .04)), .05, "steel")
            continue
        part.lathe([(.18, 0), (.17, .025), (.04, .05), (.03, .07), (.03, .93), (.042, .94), (.042, 1.0)], 10, p, "steel", colors=("steel_dk", "steel", "steel", "steel", "ink", "ink"))
    for n, (a, b) in enumerate(zip(points, points[1:])):
        if n in fallen or n + 1 in fallen:
            continue
        way = (b - a).normalized()
        a, b = a + way * .04 + V((0, 0, .90)), b - way * .04 + V((0, 0, .90))
        side = V((-way.y, way.x, 0)) * .004
        for s in (1, -1):
            ring = [a + side * s, b + side * s, b + side * s + V((0, 0, .055)), a + side * s + V((0, 0, .055))]
            part.face(ring if s < 0 else ring[::-1], color)
    return part


def exit_sign(wide=1.3, arrow=""):
    """The green box over a way out, which still has its battery. It looks towards -Y."""
    part = Part()
    part.box((wide, .10, .36), (0, 0, .18), "way_green", .02)
    f = kit.frame(V((0, -.056, .18)), (1, 0, 0), (0, 0, 1))
    kit.text(part, ("SALIDA " + arrow).strip(), .19, f, "sea_lt", weight=1.3, slot=LIT)
    return part


def screen(wide=1.0, tall=.60, words="CANCELADO", ground="way_blue", ink="white", lit=False):
    """A screen that hangs from two rods; it looks towards -Y, its origin is its lower edge."""
    part = Part()
    part.box((wide + .08, .09, tall + .08), (0, .05, tall / 2), "ink", .01)
    w = Wall(part, (-wide / 2, 0), (wide / 2, 0), 0)
    w.panel(0, wide, 0, tall, ground, .002, GLOW if lit else 0)
    if words:
        lines = words.split("|")
        for n, line in enumerate(lines):
            size = min(tall / len(lines) * .5, (wide - .1) / length(line))
            w.words(line, wide / 2, tall * (1 - (n + .5) / len(lines)), size, ink, .008, 1.3, slot=GLOW if lit else 0)
    for x in (-wide * .3, wide * .3):
        bar(part, (x, .05, tall), (x, .05, tall + .5), .025, "column_dk")
    return part


STAND = 2.05                     # width of one place of the counters


def counters(count, words, seed=3):
    """The long wall of check-in: desks of wood and white, scales, belts through the wall, a deep
    canopy of wood over them. From its left end at x = 0; it looks towards -Y, the wall is at y = 0."""
    part, rng, long = Part(), random.Random(seed), count * STAND
    w = Wall(part, (0, 0), (long, 0), 0)
    for k in range(count):
        u = k * STAND
        w.panel(u, u + STAND, 1.0, 3.35, "oak_dk", 0)
        w.panel(u, u + .62, 0, 1.0, "oak_dk", 0)
        w.panel(u + 1.42, u + STAND, 0, 1.0, "oak_dk", 0)
        w.panel(u + .62, u + 1.42, 0, 1.0, "ink", -.5)              # the hole of the belt, with its strips
        for j in range(7):
            w.slab(u + .63 + j * .113, u + .73 + j * .113, .42, 1.0, "plastic", -.04, -.06)
        w.slab(u + .60, u + 1.44, .0, .40, "steel_dk", .55, -.4, .02)
        part.box((.76, .95, .02), (u + 1.02, -.08, .41), "rubber")
        # The desk, a white screen before it.
        part.box((.86, .62, 1.06), (u + .36, -1.75, .53), "white", .03)
        part.box((.96, .78, .05), (u + .36, -1.76, 1.09), "oak", .015)
        part.box((.70, .02, .62), (u + .36, -2.07, .55), "white_dk", .01)
        part.box((.46, .05, .34), (u + .36, -1.62, 1.36), "ink", .015)
        part.box((.10, .10, .12), (u + .36, -1.60, 1.14), "ink")
        part.box((.74, 1.0, .30), (u + 1.36, -1.75, .15), "steel", .02)   # the scale
        part.box((.66, .90, .02), (u + 1.36, -1.75, .31), "rubber")
        if rng.random() < .7:                                          # a chair behind
            part.box((.44, .44, .08), (u + .4 + rng.uniform(-.1, .1), -1.05, .48), "carpet", .02)
            part.box((.42, .06, .46), (u + .4, -.84, .80), "carpet", .02)
            bar(part, (u + .4, -1.05, 0), (u + .4, -1.05, .45), .06, "iron")
    # The canopy, with a lip that leans.
    prof = [(0, 3.35), (-3.6, 3.30), (-3.9, 3.62), (-3.7, 3.80), (0, 3.95)]
    n = max(1, round(long / 2.4))
    for k in range(n):
        a, b = long * k / n, long * (k + 1) / n
        for (y0, z0), (y1, z1), color in zip(prof, prof[1:], ("oak", "oak_lt", "oak", "oak_dk")):
            part.face([V((a, y1, z1)), V((b, y1, z1)), V((b, y0, z0)), V((a, y0, z0))], color if k % 2 or color != "oak" else "oak_lt")
    for x in (0, long):
        ring = [V((x, y, z)) for y, z in prof]
        part.face(ring if x else ring[::-1], "oak_dk")
    for k in range(count):
        if k % 2 == 0:
            part.box((.9, .16, .03), (k * STAND + STAND, -1.9, 3.30), "lens")
    # Its screens.
    for k in range(count):
        name, ground = words[k * len(words) // count]
        s = screen(.92, .52, name + "|CANCELADO", ground, "white")
        part.add(s, Matrix.Translation((k * STAND + .7, -2.9, 2.62)))
        s.bm.free()
        part.box((.30, .03, .16), (k * STAND + 1.45, -2.9, 2.78), "ink")
        kit.text(part, str(31 + k), .11, kit.frame(V((k * STAND + 1.45, -2.92, 2.78)), (1, 0, 0), (0, 0, 1)), "gold", weight=1.3)
    return part


def gold_wall(wide=21.0, tall=5.0, step=.5, seed=9):
    """The shimmering wall over the counters: small plates in three golds that catch light in waves."""
    part, rng = Part(), random.Random(seed)
    part.face([V((0, 0, 0)), V((wide, 0, 0)), V((wide, 0, tall)), V((0, 0, tall))], "gold_dk")
    nx, nz = round(wide / step), round(tall / step)
    for i in range(nx):
        for j in range(nz):
            x, z = (i + .5) * step, (j + .5) * step
            wave = math.sin(x * .55 + z * .9) + .7 * math.sin(x * .23 - z * 1.3 + 1) + rng.uniform(-.7, .7)
            color = "yellow_lt" if wave > 1.25 else "gold" if wave > .1 else ("oak" if wave > -.6 else "gold_dk")
            if color != "gold_dk":
                t = rng.uniform(-.03, .03)
                h = step * .46
                part.face([V((x - h, -.03 - t, z - h)), V((x + h, -.03 + t, z - h)), V((x + h, -.03 + t, z + h)), V((x - h, -.03 - t, z + h))], color)
    kit.text(part, "CHECK-IN", .95, kit.frame(V((wide * .42, -.08, .80)), (1, 0, 0), (0, 0, 1)), "white", weight=1.2)
    return part


def kiosk():
    part = Part()
    part.box((.52, .40, .10), (0, 0, .05), "column_dk", .02)
    part.box((.44, .26, 1.0), (0, .04, .60), "white", .04)
    part.box((.50, .20, .62), (0, .02, 1.36), "way_blue", .04, turn=Matrix.Rotation(-.18, 3, "X"))
    part.box((.38, .02, .40), (0, -.095, 1.40), "ink", turn=Matrix.Rotation(-.18, 3, "X"))
    part.box((.24, .03, .05), (0, -.10, .92), "ink")
    return part


def totem(words, arrow=None, ground="ink", ink="gold", tall=2.5, wide=.9):
    """A black standing sign with lines of yellow."""
    part = Part()
    part.box((wide + .1, .34, .06), (0, 0, .03), "steel_dk", .01)
    part.box((wide, .16, tall), (0, 0, tall / 2 + .04), ground, .02)
    for side in (-1, 1):
        place = Matrix.Rotation(0 if side < 0 else math.pi, 4, "Z")
        w = Wall(part, (0, 0), (1, 0), 0)
        w.a, w.u, w.n = place @ V((-wide / 2, -.08, 0)), place.to_3x3() @ V((1, 0, 0)), place.to_3x3() @ V((0, -1, 0))
        lines = words.split("|")
        for n, line in enumerate(lines):
            if line.strip():
                w.words(line, wide / 2, tall - .22 - n * .27, min(.13, (wide - .12) / length(line)), ink if n % 2 == 0 else "white", .008, 1.25)
        w.panel(0, wide, tall - .02, tall + .04, "gold", .004)
    return part


def bench(count=4, color="ink", seed=0, fallen=False):
    """The black seats of the waiting rooms on their steel frame, looking towards -Y."""
    part = Part()
    for k in range(count):
        x = (k - (count - 1) / 2) * .60
        part.box((.50, .48, .05), (x, -.02, .43), color, .02, turn=Matrix.Rotation(.08, 3, "X"))
        part.box((.50, .05, .52), (x, .26, .72), color, .02, turn=Matrix.Rotation(-.22, 3, "X"))
    for k in range(count + 1):
        x = (k - count / 2) * .60
        part.box((.04, .44, .04), (x, 0, .64), "steel", .01)
        bar(part, (x, .18, .42), (x, .20, .64), .035, "steel")
    bar(part, (-count * .30, .10, .38), (count * .30, .10, .38), .07, "steel_dk")
    for s in (-1, 1):
        x = s * (count * .30 - .35)
        bar(part, (x, .10, .38), (x, -.26, .03), .04, "steel")
        bar(part, (x, .10, .38), (x, .40, .03), .04, "steel")
    return part


def arch(lit="way_green"):
    """The door frame that measures who goes through."""
    part = Part()
    for s in (-1, 1):
        part.box((.12, .62, 2.12), (s * .50, 0, 1.06), "roof_b", .03)
        part.box((.02, .10, 1.6), (s * .432, -.2, 1.1), lit if s > 0 else "column_dk")
        part.box((.30, .74, .03), (s * .50, 0, .015), "column_dk")
    part.box((1.12, .62, .26), (0, 0, 2.24), "roof_b", .03)
    part.box((.50, .02, .14), (0, -.32, 2.24), "ink")
    return part


def table(long=1.8, wide=.7, tall=.76, top="white", legs="iron"):
    part = Part()
    part.box((long, wide, .04), (0, 0, tall - .02), top, .01)
    for s in (-1, 1):
        for t in (-1, 1):
            bar(part, (s * (long / 2 - .12), t * (wide / 2 - .06), 0), (s * (long / 2 - .2), t * (wide / 2 - .06), tall - .04), .035, legs)
    return part


def clinic(seed=0):
    """What the army left on its table: gloves, thermometers, forms, a box of masks."""
    part, rng = table(1.9, .75, .76, "olive_lt"), random.Random(seed)
    for x, y, w, d, h, c in ((-.7, .12, .26, .16, .12, "sea_lt"), (-.38, .15, .24, .14, .10, "way_blue"), (.62, .12, .30, .24, .20, "olive"), (.15, .16, .22, .30, .03, "white")):
        part.box((w, d, h), (x, y, .76 + h / 2), c, .01)
    for k in range(6):
        part.box((.21, .29, .004), (rng.uniform(-.6, .7), rng.uniform(-.25, -.05), .764 + k * .003), "paper", turn=Matrix.Rotation(rng.uniform(-.6, .6), 3, "Z"))
    part.box((.05, .16, .05), (.36, -.12, .80), "white", .01)
    part.box((.05, .05, .11), (.36, -.17, .74 + .08), "gas", .01)
    return part


def cot(color="olive", blanket=None):
    """A folding bed of the army's."""
    part = Part()
    part.box((.70, 1.95, .05), (0, 0, .42), color, .02)
    for s in (-1, 1):
        bar(part, (s * .35, -.98, .43), (s * .35, .98, .43), .045, "steel")
        for y in (-.7, 0, .7):
            bar(part, (s * .35, y, .42), (-s * .28, y, .02), .035, "steel")
    part.box((.42, .28, .09), (0, .78, .49), "white", .04)
    if blanket:
        part.box((.74, 1.1, .06), (.03, -.30, .47), blanket, .02, turn=Matrix.Rotation(.06, 3, "Z"))
    return part


def curtain(wide=2.4, tall=2.0, color="sea_lt", seed=0):
    """A screen of cloth on a frame, as in a ward."""
    part, n = Part(), round(wide / .16)
    for x in (0, wide):
        bar(part, (x, 0, 0), (x, 0, tall), .035, "steel")
        bar(part, (x, -.25, .03), (x, .25, .03), .035, "steel")
    bar(part, (0, 0, tall), (wide, 0, tall), .03, "steel")
    for k in range(n):
        a, b = wide * k / n, wide * (k + 1) / n
        y0, y1 = (.03, -.03) if k % 2 else (-.03, .03)
        two_sided(part, [V((a, y0, .22)), V((b, y1, .22)), V((b, y1, tall - .04)), V((a, y0, tall - .04))], color)
    return part


def shelves(long=2.0, tall=2.0, deep=.40, seed=0, goods=("white", "crimson", "way_blue", "sea_lt", "yellow"), full=.45, color="white"):
    """A shelf against a wall (y = 0), mostly emptied. It looks towards -Y."""
    part, rng = Part(), random.Random(seed)
    part.box((long, .03, tall), (0, -.02, tall / 2), color)
    for s in (-1, 1):
        part.box((.04, deep, tall), (s * (long / 2 - .02), -deep / 2, tall / 2), color, .008)
    n = max(2, round(tall / .45))
    for k in range(n + 1):
        z = .10 + (tall - .14) * k / n
        part.box((long, deep, .03), (0, -deep / 2, z), color)
        if k == n:
            break
        x = -long / 2 + .10
        while x < long / 2 - .2:
            w = rng.uniform(.07, .18)
            if rng.random() < full:
                h = rng.uniform(.10, .26)
                part.box((w, rng.uniform(.08, .2), h), (x + w / 2, -deep * rng.uniform(.35, .7), z + .015 + h / 2), rng.choice(goods), .01)
            x += w + rng.uniform(.01, .10)
    return part


def cabinet(wide=.9, tall=1.9, deep=.5, color="column", doors=2):
    """Lockers of steel, looking towards -Y."""
    part = Part()
    part.box((wide, deep, tall), (0, -deep / 2, tall / 2 + .04), color, .015)
    for k in range(doors):
        w = wide / doors
        x = -wide / 2 + (k + .5) * w
        part.box((w - .03, .02, tall - .10), (x, -deep - .008, tall / 2 + .04), color, .01)
        for j in range(4):
            part.box((w * .5, .01, .018), (x, -deep - .021, tall - .16 - j * .05), "iron")
        part.box((.02, .02, .12), (x + w * .34, -deep - .025, tall * .52), "steel")
    return part


def belt(long=9.0, wide=1.0, tall=.62, seed=0, load=4):
    """A straight belt for luggage along x, from its middle."""
    part, rng = Part(), random.Random(seed)
    part.box((long, wide, .12), (0, 0, tall - .06), "steel_dk", .02)
    part.box((long - .1, wide - .24, .02), (0, 0, tall + .005), "rubber")
    for s in (-1, 1):
        part.box((long, .10, .14), (0, s * (wide / 2 - .05), tall + .05), "steel", .02)
        for k in range(max(2, round(long / 2.2)) + 1):
            x = -long / 2 + .15 + (long - .3) * k / max(2, round(long / 2.2))
            bar(part, (x, s * (wide / 2 - .10), 0), (x, s * (wide / 2 - .10), tall - .1), .08, "gold")
    for k in range(int(long / .5)):
        part.box((.03, wide - .24, .006), (-long / 2 + .25 + k * .5, 0, tall + .017), "plastic")
    for k in range(load):
        case(part, rng, -long / 2 + long * (k + .5) / load + rng.uniform(-.3, .3), -.32, tall + .02, rng.uniform(-20, 20), lying=True)
    return part


def carousel(long=9.0, wide=3.6, seed=0, load=7):
    """An oval belt of black scales around a low body of steel."""
    part, rng = Part(), random.Random(seed)
    r = wide / 2
    n = 14

    def ring(k, z):
        pts = []
        for i in range(n + 1):
            a = -math.pi / 2 + math.pi * i / n
            pts.append(V((long / 2 - r + r * k * math.cos(a), r * k * math.sin(a), z)))
        for i in range(n + 1):
            a = math.pi / 2 + math.pi * i / n
            pts.append(V((-(long / 2 - r) + r * k * math.cos(a), r * k * math.sin(a), z)))
        return pts
    outer, foot, inner, body, lid_ = ring(1, .46), ring(1, .0), ring(.52, .60), ring(.50, .95), ring(.36, 1.05)
    m = len(outer)
    for i in range(m):
        j = (i + 1) % m
        part.face([foot[i], foot[j], outer[j], outer[i]], "steel")
        part.face([outer[i], outer[j], inner[j], inner[i]], "rubber" if i % 2 else "plastic")
        part.face([inner[i], inner[j], body[j], body[i]], "steel_dk")
        part.face([body[i], body[j], lid_[j], lid_[i]], "steel")
    part.face(lid_, "steel")
    for k in range(load):
        t = rng.uniform(-1, 1) * (long / 2 - r)
        s = rng.choice((-1, 1))
        case(part, rng, t, s * r * .76, .54, rng.uniform(0, 180), lying=False if k % 3 else True, tall=.5)
    return part


def radio_desk():
    """The desk of whoever talked with the pilots: a radio, a microphone, a lamp, papers."""
    part = table(2.2, .85, .76, "oak_lt")
    part.box((.62, .36, .30), (-.45, .14, .91), "olive_dk", .02)
    part.box((.24, .01, .12), (-.60, -.045, .96), "led", slot=LIT)
    for k in range(4):
        part.lathe([(.025, 0), (.022, .025)], 8, (-.38 + k * .08, -.04, .86), "ink", "Y", turn=Matrix.Rotation(math.pi, 3, "Z"))
    for x in (-.70, -.22):
        part.box((.03, .05, .30), (x, -.03, .91), "steel")
    bar(part, (-.20, .28, 1.05), (-.10, .30, 1.62), .02, "ink")
    part.lathe([(.06, 0), (.05, .02), (.012, .03), (.012, .20), (.03, .21), (.03, .28)], 8, (.02, -.12, .76), "ink")
    part.box((.52, .30, .34), (.62, .16, .95), "roof_b", .02)
    part.box((.44, .01, .26), (.62, .005, .96), "ink")
    for k, (x, y) in enumerate(((.30, -.20), (.44, -.24), (.80, -.22), (-.80, -.24))):
        part.box((.21, .29, .004), (x, y, .765 + k * .003), "paper", turn=Matrix.Rotation(.3 * k - .4, 3, "Z"))
    part.box((.09, .09, .10), (.95, -.1, .81), "crimson", .02)
    for s in (-1, 1):                                               # headphones, put down
        part.lathe([(.045, 0), (.05, .03), (.035, .045)], 10, (-.86 + s * .07, .02, .762), "ink")
    arc = [V((-.86 + .085 * math.cos(math.pi * k / 6), .02 + .11 * math.sin(math.pi * k / 6), .80)) for k in range(7)]
    for a, b in zip(arc, arc[1:]):
        bar(part, a, b, .016, "ink")
    part.lathe([(.075, 0), (.07, .02)], 12, (.24, .24, .76), "way_green")      # a lamp of the desk, on
    bar(part, (.24, .24, .77), (.20, .30, 1.12), .016, "way_green")
    bar(part, (.20, .30, 1.12), (.16, .06, 1.26), .016, "way_green")
    part.lathe([(.03, .07), (.085, 0)], 12, (.16, .04, 1.19), "way_green")
    part.lathe([(.07, 0), (.07, .004)], 12, (.16, .04, 1.186), "lens", slot=LIT)
    return part


def chair(color="carpet"):
    part = Part()
    part.box((.46, .46, .08), (0, 0, .46), color, .025)
    part.box((.44, .07, .50), (0, .24, .80), color, .025, turn=Matrix.Rotation(-.12, 3, "X"))
    bar(part, (0, 0, .08), (0, 0, .43), .06, "iron")
    for k in range(5):
        a = math.tau * k / 5
        bar(part, (0, 0, .09), (.27 * math.cos(a), .27 * math.sin(a), .04), .04, "iron")
    return part


def bistro(seed=0):
    """A high table and two stools."""
    part = Part()
    part.lathe([(.24, 0), (.23, .03), (.035, .05), (.035, 1.02), (.33, 1.03), (.33, 1.07)], 14, (0, 0, 0), "ink", colors=("iron", "iron", "iron", "oak", "oak"))
    for s in (-1, 1):
        part.lathe([(.17, .66), (.18, .72)], 10, (s * .62, .1 * s, 0), "oak_dk")
        for k in range(4):
            a = math.tau * (k + .5) / 4
            bar(part, (s * .62 + .10 * math.cos(a), .1 * s + .10 * math.sin(a), .68), (s * .62 + .19 * math.cos(a), .1 * s + .19 * math.sin(a), 0), .03, "iron")
    return part


def cafe_bar(long=6.0):
    """The bar of the café: a glass case of cakes, the machine, boards over it. Along x, looking towards -Y."""
    part = Part()
    part.box((long, .75, 1.0), (0, 0, .50), "oak_dk", .02)
    for k in range(round(long / .4)):
        part.box((.36, .03, .86), (-long / 2 + .2 + k * long / round(long / .4), -.385, .50), "oak" if k % 2 else "oak_lt", .008)
    part.box((long + .1, .85, .05), (0, 0, 1.03), "ink", .015)
    part.box((1.7, .60, .42), (-long / 2 + 1.1, -.02, 1.27), "sea_lt", slot=GLASS)
    for k in range(4):
        part.box((.26, .20, .09), (-long / 2 + .5 + k * .4, -.02, 1.10), ("oak_lt", "crimson", "band", "oak")[k], .03)
    part.box((.85, .50, .46), (long / 2 - 1.2, .06, 1.29), "steel", .04)
    part.box((.80, .10, .10), (long / 2 - 1.2, -.22, 1.38), "crimson", .02)
    for k in range(3):
        part.lathe([(.04, 0), (.05, .08)], 8, (long / 2 - 1.4 + k * .2, -.24, 1.06), "white")
    part.box((.36, .30, .30), (.3, 0, 1.21), "ink", .02)
    return part


def bin_():
    part = Part()
    part.lathe([(.22, 0), (.24, .70), (.20, .72)], 12, (0, 0, 0), "ink", colors=("ink", "steel"))
    return part


def wet_floor():
    part = Part()
    for s in (-1, 1):
        part.box((.30, .02, .62), (0, s * .11, .30), "yellow", .01, turn=Matrix.Rotation(s * .28, 3, "X"))
    return part


def plant(tall=1.6, seed=0):
    part, rng = Part(), random.Random(seed)
    part.box((.5, .5, .5), (0, 0, .25), "white", .05, taper=(1.12, 1.12))
    for k in range(11):
        a, r, h = rng.uniform(0, math.tau), rng.uniform(.25, .55), rng.uniform(.6, 1) * tall
        tip = V((r * math.cos(a), r * math.sin(a), .5 + h * .8))
        side = V((-math.sin(a), math.cos(a), 0)) * .09
        mid = V((r * .45 * math.cos(a), r * .45 * math.sin(a), .5 + h * .62))
        two_sided(part, [V((0, 0, .5)), mid - side, tip, mid + side], rng.choice(("leaf", "leaf_dk", "hill_c", "way_green")))
    return part


def scaffold(long=16.0, tall=9.0, levels=4, seed=5):
    """Works beside the front, behind white sheets, as they were in 2025."""
    part, rng = Part(), random.Random(seed)
    n = round(long / 2.6)
    for y in (0, 1.3):
        for k in range(n + 1):
            bar(part, (long * k / n, y, 0), (long * k / n, y, tall), .06, "steel")
        for i in range(1, levels + 1):
            bar(part, (0, y, tall * i / levels), (long, y, tall * i / levels), .05, "steel_dk")
    for i in range(1, levels):
        part.box((long, 1.3, .05), (long / 2, .65, tall * i / levels), "plank", .01)
    for k in range(n):
        for i in range(levels):
            if rng.random() < .62:
                a, b = long * k / n, long * (k + 1) / n
                z0, z1 = tall * i / levels + .1, tall * (i + 1) / levels - .02
                mid = V(((a + b) / 2, -.05 - rng.uniform(.02, .10), (z0 + z1) / 2))
                color = rng.choice(("white", "white_dk", "sea_lt"))
                q = [V((a, -.05, z0)), V((b, -.05, z0)), V((b, -.05, z1)), V((a, -.05, z1))]
                for p, r in zip(q, q[1:] + q[:1]):
                    part.face([p, r, mid], color)
            else:
                bar(part, (long * k / n, 0, tall * i / levels), (long * (k + 1) / n, 0, tall * (i + 1) / levels), .04, "steel_dk")
    return part


# -- the rooms of those who stayed: staff and radio ------------------------------------------
def stroke(part, x, z, long, color="crimson", tilt=0.0, y=-.045, thick=.022):
    """A line drawn over a board on a wall."""
    part.box((long, .004, thick), (x, y, z), color, turn=Matrix.Rotation(math.radians(tilt), 3, "Y"))


def written(part, words, x, z, high, color, y=-.036, left=False):
    """Letters on a board that looks towards -Y; `left`: x is where they begin."""
    if left:
        x += length(words) * high / 2
    kit.text(part, words, high, kit.frame(V((x, y, z)), (1, 0, 0), (0, 0, 1)), color, weight=1.25)


ROTA = ("ADRIANA", "BEATRIZ", "CAMILO", "DORIS", "EDWIN", "GLORIA", "MARIO", "LUZ", "NUBIA", "RUTH")
STAY = ("MARIO", "NUBIA")        # whose names nobody crossed out


def rota(wide=3.3, tall=1.85, seed=7):
    """The board of shifts: ten names, and a line through eight of them."""
    part, rng = Part(), random.Random(seed)
    part.box((wide + .08, .04, tall + .08), (0, -.02, tall / 2), "column_dk", .01)
    part.box((wide, .02, tall), (0, -.045, tall / 2), "white", .004)
    y = -.058
    part.box((wide, .004, .26), (0, y, tall - .13), "way_blue")
    written(part, "TURNOS", 0, tall - .13, .13, "white", y - .004)
    x0, row = -wide / 2, (tall - .26 - .22) / len(ROTA)
    cols = [x0 + 1.02 + k * .76 for k in range(3)]
    for x, words in zip(cols, ("MAÑANA", "TARDE", "NOCHE")):
        written(part, words, x + .38, tall - .37, .075, "ink", y - .002)
        part.box((.008, .003, tall - .28), (x, y, (tall - .28) / 2), "roof_dk")
    for n, name in enumerate(ROTA):
        z = tall - .48 - row * (n + .5)
        part.box((wide - .04, .003, .006), (0, y, z - row / 2), "roof_dk")
        written(part, name, x0 + .10, z, .080, "ink", y - .002, left=True)
        stays = name in STAY
        for k, x in enumerate(cols):
            if stays or rng.random() < .42:
                part.box((.50, .003, row * .56), (x + .38, y, z), "yellow" if stays else ("sea_lt", "band")[(n + k) % 2])
        if not stays:
            stroke(part, x0 + .52, z, .92, tilt=rng.uniform(-3, 3), y=y - .006)
            if n % 3 == 1:                                          # somebody pressed harder
                stroke(part, x0 + .50, z + .012, .84, tilt=rng.uniform(-6, 6), y=y - .008)
    for x, z, turn in ((wide / 2 - .28, .42, 5), (wide / 2 - .30, .95, -7)):    # and two photos
        part.box((.26, .004, .20), (x, y - .006, z), "white_dk", turn=Matrix.Rotation(math.radians(turn), 3, "Y"))
        part.box((.22, .004, .15), (x, y - .009, z + .012), "sea", turn=Matrix.Rotation(math.radians(turn), 3, "Y"))
        for k in range(3):
            part.box((.045, .003, .07), (x - .06 + k * .06, y - .012, z), ("crimson", "yellow", "white")[k])
    return part


LOG = (("ESTADO 1", "06:20", "LLEGÓ"), ("ESTADO 2", "08:05", "LLEGÓ"), ("ESTADO 3", "09:40", "NO CONTESTA"), ("ESTADO 4", "11:15", "LLEGÓ"), ("ESTADO 5", "13:30", "LLEGÓ"), ("ESTADO 6", "15:00", "NO CONTESTA"), ("ESTADO 7", "PUERTA 34", "ESPERA"))


def flight_log(wide=3.0, tall=1.8):
    """The log of the flights that went out, written by hand on a green board."""
    part = Part()
    part.box((wide + .12, .05, tall + .12), (0, -.025, tall / 2), "oak_dk", .015)
    part.box((wide, .02, tall), (0, -.045, tall / 2), "way_green", .004)
    y = -.058
    written(part, "REGISTRO DE VUELOS", 0, tall - .17, .13, "white", y)
    part.box((wide - .2, .003, .010), (0, y, tall - .30), "white")
    row = (tall - .42) / len(LOG)
    for n, (name, hour, state) in enumerate(LOG):
        z = tall - .36 - row * (n + .5)
        ink = {"LLEGÓ": "white", "NO CONTESTA": "gas", "ESPERA": "yellow_lt"}[state]
        for words, x in ((name, -1.40), (hour, -.46), (state, .34)):
            written(part, words, x, z, .088, ink, y, left=True)
        if state == "NO CONTESTA":                                  # asked again, and again
            for k in range(4):
                stroke(part, 1.31 + k * .035, z, .09, "gas", 80, y - .002, .010)
    part.box((.9, .07, .03), (-.6, -.075, -.02), "oak_dk", .005)
    for k, color in enumerate(("white", "yellow_lt", "gas")):
        part.box((.09, .02, .02), (-.85 + k * .16, -.08, .005), color, .004)
    return part


def log_book():
    """The same, in a book on the desk: open, ruled, with its pen. It lies on y = 0."""
    part = Part()
    part.box((.46, .32, .012), (0, 0, .006), "crimson_dk", .003)
    for s in (-1, 1):
        part.box((.21, .29, .012), (s * .108, 0, .018), "paper", .003)
        for k in range(9):
            z = .11 - k * .027
            part.box((.17, .003, .001), (s * .108, z, .0252), "way_blue")
            if s < 0 or k < 5:
                part.box((.05 + .02 * (k * 7 % 4), .007, .001), (s * .108 - .04, z + .008, .0256), "ink")
    bar(part, (.08, -.06, .032), (.19, .02, .032), .009, "way_blue")
    return part


def radio_rack(long=1.8):
    """Portable radios on their chargers, a few places empty, and helmets over them. Against a wall."""
    part = Part()
    for z in (.55, 1.05, 1.55):
        part.box((long, .34, .03), (0, -.17, z), "column", .006)
    for s in (-1, 1):
        for y in (-.03, -.31):
            bar(part, (s * (long / 2 - .03), y, 0), (s * (long / 2 - .03), y, 1.9), .035, "column_dk")
    for k in range(8):
        x = -long / 2 + .18 + k * .205
        part.box((.12, .14, .05), (x, -.18, 1.09), "ink", .01)
        part.box((.012, .003, .012), (x, -.252, 1.095), "red_light" if k in (2, 5) else "led", slot=LIT)
        if k not in (1, 3, 4, 6):                                   # who took them did not come back
            part.box((.065, .045, .15), (x, -.18, 1.185), "seat", .01)
            bar(part, (x + .02, -.18, 1.25), (x + .02, -.18, 1.38), .012, "ink")
    for k, color in enumerate(("yellow", "white", "yellow")):
        part.lathe([(.145, 0), (.14, .05), (.11, .12), (.02, .155)], 10, (-.55 + k * .5, -.18, 1.565), color)
        part.box((.20, .12, .012), (-.55 + k * .5, -.31, 1.575), color, .004)
    for k in range(5):
        part.box((.075, .26, .30), (-.62 + k * .085, -.17, .715), ("way_blue", "crimson", "way_blue", "olive", "way_green")[k], .006)
    part.box((.42, .28, .22), (.45, -.17, .675), "card", .008)
    return part


def car_battery():
    """What the radio still runs on: two batteries of cars, and their cables up to the desk."""
    part = Part()
    for x in (0, .36):
        part.box((.28, .19, .20), (x, 0, .10), "ink", .01)
        part.box((.29, .20, .03), (x, 0, .205), "crimson" if x else "way_blue", .006)
        for s, color in ((-1, "crimson"), (1, "ink")):
            part.lathe([(.018, 0), (.018, .03)], 8, (x + s * .09, .05, .22), "chrome")
            bar(part, (x + s * .09, .05, .25), (x + s * .05, .16, .42), .016, color)
            bar(part, (x + s * .05, .16, .42), (x * .4 + s * .04, .24, .78), .016, color)
    return part


COAST = ((-77.4, 8.6), (-76.8, 8.0), (-75.6, 9.6), (-75.5, 10.6), (-74.8, 11.1), (-73.2, 11.3), (-71.7, 12.4), (-71.1, 12.1), (-72.2, 11.1), (-73.0, 9.3), (-72.4, 8.4), (-72.5, 7.4), (-70.1, 7.0), (-67.5, 6.2), (-67.8, 2.8), (-66.9, 1.2), (-69.8, 1.1), (-69.4, -1.1), (-69.9, -4.2), (-72.9, -2.4), (-75.3, -.1), (-77.5, .6), (-78.8, 1.4), (-78.3, 2.6), (-77.0, 3.9), (-77.4, 5.5), (-77.9, 7.2))
CITIES = ((-75.6, 6.2, 1), (-76.5, 3.4, 1), (-75.5, 10.2, 0), (-74.6, 10.8, 1), (-77.2, 1.4, 0), (-69.9, -3.9, 1))      # and whether the flight arrived


def chart_table():
    """A big table with the map of the country, our own drawing: threads from Bogotá to where
    the flights went, two of them cut."""
    part = Part()
    part.box((2.3, 1.7, .05), (0, 0, .80), "oak_lt", .01)
    part.box((2.0, 1.4, .10), (0, 0, .72), "oak_dk", .01)
    for s in (-1, 1):
        for t in (-1, 1):
            bar(part, (s * 1.02, t * .72, 0), (s * 1.02, t * .72, .78), .07, "oak_dk")
    top = .826
    part.box((1.96, 1.44, .004), (0, 0, top), "sea_lt")
    place = lambda lon, lat, up=0.0: V(((lon + 72.9) * .080 - .28, (lat - 4.1) * .080, top + .004 + up))
    ring = [place(*c) for c in COAST]
    from mathutils.geometry import tessellate_polygon
    for tri in tessellate_polygon([ring]):
        p = [ring[i] for i in tri]
        n = (p[1] - p[0]).cross(p[2] - p[0])
        part.face(p if n.z > 0 else p[::-1], "band")
    home = place(-74.1, 4.7, .03)
    part.lathe([(.022, 0), (.004, .05)], 8, place(-74.1, 4.7), "yellow")
    for lon, lat, came in CITIES:
        q, color = place(lon, lat, .03), "way_green" if came else "crimson"
        part.lathe([(.015, 0), (.004, .045)], 8, place(lon, lat), color)
        bar(part, home, q if came else home.lerp(q, .55), .006, color)
    for k, (x, y, turn) in enumerate(((.70, .38, .2), (.76, .02, -.3), (.62, -.40, .1))):
        part.box((.30, .42, .004), (x, y, top + .004 + k * .003), "paper", turn=Matrix.Rotation(turn, 3, "Z"))
        for j in range(5):
            part.box((.20 - .03 * (j % 3), .008, .001), (x, y + .12 - j * .055, top + .008 + k * .003), "ink", turn=Matrix.Rotation(turn, 3, "Z"))
    part.box((.46, .035, .006), (.30, -.60, top + .006), "yellow", .002, turn=Matrix.Rotation(.12, 3, "Z"))
    for x, y in ((-.84, -.58), (.48, .56)):
        part.lathe([(.036, 0), (.044, .09), (.036, .09), (.032, .02)], 10, (x, y, top + .002), "white")
    return part


def made_bed():
    """A mattress on the floor with its bed made; shoes side by side, a book, a photo. The head is at +Y."""
    part = Part()
    part.box((1.02, 2.02, .02), (0, 0, .01), "card", .004)
    part.box((.92, 1.92, .15), (0, 0, .095), "white_dk", .04)
    part.box((.95, 1.34, .035), (0, -.28, .178), "olive", .014)         # the blanket, tight
    part.box((.96, 1.30, .10), (0, -.30, .125), "olive", .02)
    part.box((.95, .26, .040), (0, .33, .184), "white", .014)          # the sheet turned down over it
    part.box((.60, .36, .12), (0, .72, .22), "white", .05)
    part.box((.44, .30, .06), (.02, -.76, .22), "olive_dk", .02)       # one more, folded
    x = .72
    for s in (0, .13):
        part.box((.095, .27, .035), (x + s, -.62, .018), "ink", .01)
        part.box((.085, .15, .055), (x + s, -.56, .055), "oak_dk", .02)
    part.box((.34, .34, .30), (x + .06, .66, .15), "card", .006)        # a box as a table
    part.box((.16, .22, .03), (x + .12, .60, .317), "crimson", .004, turn=Matrix.Rotation(.3, 3, "Z"))
    f = Matrix.Rotation(-.22, 3, "X")
    part.box((.17, .012, .13), (x - .02, .74, .37), "oak", .003, turn=f)
    part.box((.14, .004, .10), (x - .02, .733, .37), "sea_lt", turn=f)
    for k in range(3):
        part.box((.026, .004, .05), (x - .055 + k * .035, .729, .36), ("crimson", "white", "yellow")[k], turn=f)
    return part


def kitchenette(long=2.6):
    """A counter against a wall (y = 0): a sink, a gas ring, cups, a shelf with little on it."""
    part = Part()
    part.box((long, .56, .84), (0, -.29, .46), "white_dk", .01)
    part.box((long - .04, .50, .08), (0, -.27, .04), "column_dk")
    part.box((long + .04, .62, .04), (0, -.31, .90), "oak_lt", .008)
    n = round(long / .52)
    for k in range(n):
        x = -long / 2 + long * (k + .5) / n
        part.box((long / n - .03, .016, .62), (x, -.576, .52), "sea_lt" if k != 2 else "sea", .006)
        part.box((.12, .02, .02), (x, -.592, .76), "steel")
    part.box((.52, .40, .03), (-.75, -.31, .915), "steel", .01)
    part.box((.42, .30, .02), (-.75, -.31, .925), "steel_dk")
    bar(part, (-.75, -.08, .92), (-.75, -.08, 1.14), .025, "chrome")
    bar(part, (-.75, -.08, 1.14), (-.75, -.26, 1.12), .022, "chrome")
    for k in range(6):                                              # washed, upside down
        part.lathe([(.042, 0), (.034, .085)], 10, (-.30 + (k % 3) * .11, -.18 - (k // 3) * .12, .92), ("white", "yellow", "white", "crimson", "white", "sea")[k])
    part.box((.34, .30, .07), (.55, -.30, .955), "way_blue", .01)      # the ring, and the kettle on it
    part.lathe([(.10, 0), (.115, .012)], 12, (.55, -.30, .99), "iron")
    part.lathe([(.09, 0), (.11, .05), (.085, .13), (.02, .16), (.02, .18)], 12, (.55, -.30, 1.002), "steel")
    bar(part, (.55, -.41, 1.06), (.55, -.50, 1.12), .025, "steel")
    part.lathe([(.12, 0), (.12, .26), (.04, .30)], 12, (1.02, -.28, .92), "gas")
    part.box((long, .24, .03), (0, -.12, 1.52), "oak_lt", .006)
    for k, (x, color, h) in enumerate(((-1.0, "crimson", .18), (-.86, "yellow", .14), (.10, "white", .20), (.95, "way_green", .16))):
        part.box((.11, .11, h), (x, -.12, 1.535 + h / 2), color, .01)
    return part


def tomorrow():
    """What they put aside: food for two, for one day more, under a paper that says so."""
    part = Part()
    part.box((.62, .44, .012), (0, 0, .006), "sea", .004)
    part.lathe([(.105, 0), (.115, .01), (.115, .13), (.118, .135), (.06, .165), (.015, .17), (.015, .19)], 14, (-.15, .06, .012), "crimson", colors=("crimson", "crimson", "crimson", "steel", "steel", "ink", "ink"))
    for s in (-1, 1):
        bar(part, (-.15 + s * .115, .06, .11), (-.15 + s * .155, .06, .11), .02, "ink")
    for k in range(2):                                              # two plates, face down
        part.lathe([(.105, 0), (.10, .012), (.055, .026), (.05, .024)], 14, (.14, .07, .012 + k * .014), "white", colors=("white", "way_blue", "white"))
        bar(part, (.02 + k * .05, -.13, .018), (.04 + k * .05, -.02, .018), .010, "steel")
    part.box((.22, .15, .09), (.16, -.12, .057), "band", .03)            # bread in its bag
    f = Matrix.Rotation(-.30, 3, "X")
    part.box((.34, .006, .13), (-.14, -.165, .075), "paper", turn=f)
    place = Matrix.Translation((-.14, -.171, .076)) @ f.to_4x4() @ kit.frame(V((0, 0, 0)), (1, 0, 0), (0, 0, 1))
    kit.text(part, "PARA MAÑANA", .027, place, "crimson", weight=1.3)
    return part


def lantern():
    """A lamp on batteries, still on."""
    part = Part()
    part.lathe([(.07, 0), (.07, .05), (.05, .06)], 12, (0, 0, 0), "way_green")
    part.lathe([(.048, .06), (.048, .19)], 12, (0, 0, 0), "lens", slot=LIT)
    part.lathe([(.055, .19), (.06, .21), (.02, .24)], 12, (0, 0, 0), "way_green")
    bar(part, (-.05, 0, .21), (0, 0, .30), .008, "steel")
    bar(part, (.05, 0, .21), (0, 0, .30), .008, "steel")
    return part


def hooks(long=1.9):
    """The vests of those who worked outside: seven hooks, three vests left."""
    part = Part()
    part.box((long, .03, .12), (0, -.015, 1.75), "oak_dk", .006)
    for k in range(7):
        x = -long / 2 + .16 + k * (long - .32) / 6
        bar(part, (x, -.03, 1.74), (x, -.09, 1.77), .018, "steel")
        if k in (0, 3, 4):
            color = "gas" if k else "yellow"
            part.box((.30, .07, .56), (x, -.075, 1.42), color, .03, taper=(.74, .8))
            for z in (1.28, 1.46):
                part.box((.27, .078, .045), (x, -.075, z), "white", .004)
    return part


def water_stand():
    part = Part()
    part.box((.32, .32, .92), (0, 0, .46), "white", .02)
    part.box((.20, .02, .16), (0, -.165, .72), "column_dk", .006)
    for x, color in ((-.05, "way_blue"), (.05, "crimson")):
        part.box((.03, .05, .03), (x, -.18, .76), color)
    part.lathe([(.06, 0), (.13, .05), (.135, .34), (.12, .38)], 14, (0, 0, .92), "sea_lt")
    return part


def cork(wide=1.7, tall=.95, seed=4):
    """A board of cork: photos of families, drawings, a calendar without its last pages."""
    part, rng = Part(), random.Random(seed)
    part.box((wide + .06, .03, tall + .06), (0, -.015, tall / 2), "oak_dk", .006)
    part.box((wide, .02, tall), (0, -.028, tall / 2), "oak", .003)
    for k in range(9):
        x, z = -wide / 2 + .18 + (k % 5) * .33 + rng.uniform(-.03, .03), (.70, .28)[k // 5] + rng.uniform(-.05, .05)
        turn = Matrix.Rotation(rng.uniform(-.16, .16), 3, "Y")
        part.box((.23, .003, .17), (x, -.041, z), "white", turn=turn)
        part.box((.19, .003, .125), (x, -.044, z + .008), ("sea_lt", "band", "sea", "yellow_lt")[k % 4], turn=turn)
        for j in range(2 + k % 2):
            part.box((.03, .003, .06), (x - .04 + j * .04, -.047, z), ("crimson", "way_blue", "white", "ink")[(k + j) % 4], turn=turn)
        part.box((.016, .012, .016), (x, -.045, z + .078), "crimson" if k % 2 else "yellow")
    return part


def battery_light(slot=LIT):
    """The emergency light on a column: a box with its battery, and two round heads that still shine."""
    part = Part()
    part.box((.40, .13, .22), (0, -.065, 0), "white_dk", .015)
    part.box((.10, .012, .05), (0, -.135, -.05), "way_green")
    for s in (-1, 1):
        part.lathe([(.05, 0), (.085, .05), (.085, .09)], 12, (s * .13, -.05, .17), "white", "Y")
        part.lathe([(.070, 0), (.070, .006)], 12, (s * .13, -.140, .17), "lens", "Y", slot=slot)
    return part


def small_car(color="white", seed=0):
    """A car of the car park, seen from the bridge: a body, a glazed top and four wheels."""
    part = Part()
    prof = [(-2.05, .30), (-2.10, .62), (-1.15, .86), (-.55, 1.42), (.95, 1.46), (1.65, .98), (2.08, .92), (2.10, .32)]
    a, b = [V((-.86, y, z)) for y, z in prof], [V((.86, y, z)) for y, z in prof]
    top = lambda p: V((p.x * (.80 if p.z > 1.2 else 1), p.y, p.z))
    a, b = [top(p) for p in a], [top(p) for p in b]
    part.loft([a, b], color, colors=lambda i, j: "ink" if j in (2, 4) else color)
    for s in (-1, 1):
        ring = [V((s * .862, -1.0, .92)), V((s * .862, 1.45, .98)), V((s * .70, .92, 1.38)), V((s * .70, -.52, 1.36))]
        part.face(ring if s > 0 else ring[::-1], "ink")
        for y in (-1.3, 1.3):
            part.lathe([(.31, -.1), (.31, .1)], 8, (s * .80, y, .31), "rubber", "X")
    return part
