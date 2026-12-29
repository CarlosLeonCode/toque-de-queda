"""Edificio Los Cerros: the brick tower around the father's flat, day 23.

Two files. `torre` is the way down from flat 502 to the street: the hallway of the
fifth storey, the stairs, the lift and the lobby, in the axes of apartamento.py
(metres, Z up, street towards -Y, fifth floor at z = 0, lobby at z = -11.52).
`torre_fachada` is the building seen from the street, with its origin on the ground
at the middle of the entrance, front towards -Y. Its entrance is the lobby's own:
a facade point (x, y, z) is the tower's (x + 7.00, y - 6.60, z - 11.84).

Each storey is modelled at its own z = 0 and set in place by its object, so that
stairs, doors and lamps repeat as linked meshes.

Run: Blender --background --factory-startup --python torre.py [-- look DIR VIEW... | -- preview NAME...]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector

import apartamento as apto
import calle
import kit
from apartamento import (CEIL, LINE, UP, V, Part, at, block, bricks, candle, crack, doorway, drape, face_of, flat, frame, hole, hollow, knob, leaf, mug,
                         number, quad, radio, rod, round_points, sheet, spin, star, tape, text, thermos, trim, wall, window, wooden_chair)
from kit import GLASS, GLOW

# Letters that neither the kit nor the flat have, on the same 4 x 6 cell.
C = .9
G = kit.GLYPHS
ACUTE = lambda x: [(x - .3, 7.3), (x + .7, 8.5)]
DOT = lambda x, y: [(x, y), (x, y + .02)]
GLYPHS = {
    "9": (4, [[(0, 0), (4 - C, 0), (4, C), (4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, 3 + C), (C, 3), (4, 3)]]),
    "K": (4, [[(0, 0), (0, 6)], [(4, 6), (0, 2.4)], [(1.4, 3.6), (4, 0)]]),
    "Q": (4, [[(C, 0), (0, C), (0, 6 - C), (C, 6), (4 - C, 6), (4, 6 - C), (4, C), (4 - C, 0), (C, 0)], [(2.4, 1.6), (4.3, -.4)]]),
    "W": (5, [[(0, 6), (1.2, 0), (2.5, 4), (3.8, 0), (5, 6)]]),
    "Á": (4, G["A"][1] + [ACUTE(2)]), "É": (3.6, G["E"][1] + [ACUTE(1.8)]), "Í": (0, G["I"][1] + [ACUTE(0)]),
    "Ó": (4, G["O"][1] + [ACUTE(2)]), "Ú": (4, G["U"][1] + [ACUTE(2)]), "Ñ": (4, G["N"][1] + [[(.6, 7.5), (1.5, 8.1), (2.5, 7.5), (3.4, 8.1)]]),
    ".": (.2, [DOT(.1, 0)]), ",": (.4, [[(.3, .3), (0, -1)]]), ":": (.2, [DOT(.1, 1), DOT(.1, 4)]), "/": (2.4, [[(0, 0), (2.4, 6)]]),
}

# -- plan -------------------------------------------------------------------
STOREY = 2.88                                               # 16 steps of .18
RISE, RUN = .18, .27
HX0, HX1, HY0, HY1 = -2.10, 11.60, apto.HALL, 5.14           # hallway: 502 and 501 on the street side, 503 across
HYM = (HY0 + HY1) / 2
WALL = .16
SY0 = HY1 + WALL                                            # back of the hallway wall: stairs and shaft begin
SX0, SX1 = 7.18, 9.90                                       # stairwell
EDGE = SY0 + 1.65                                           # edge of the landing
TURN = EDGE + 7 * RUN                                       # edge of the half landing
SY1 = TURN + 1.30
WELL = (8.43, 8.65)                                         # open slot between both flights
CX, CY = 6.125, SY0 + .81                                   # lift: centre of the cabin
SHAFT = (5.25, 7.00, SY0, SY0 + 1.80)
CABIN = .72                                                 # half its side, clear
EX = 7.00                                                   # axis of the entrance
LX0, LX1, LY0, LY1 = 3.55, 10.45, -6.40, HY1                # lobby
COLUMNS = (-2.45, 2.05)                                     # its two rows, along y
FRONT = LY0 - .20                                           # outer face of the entrance storey
GROUND = -4 * STOREY

LIFT = (5.60, 6.65, 2.12)
STAIRS = (7.38, 8.48, 2.15)
MIRROR = 8.90                                               # 501 is 502 at MIRROR - x
D502, D501 = apto.FRONT, (MIRROR - apto.FRONT[1], MIRROR - apto.FRONT[0], 2.15)
D503, CHUTE = (2.575, 3.575, 2.15), (10.35, 11.35, 2.15)    # where 504 was there is a rubbish room
CAMP = (1.00, 11.27)                                        # what is left of the hallway on storey 3
FRAMES = (-.35, 1.95, 4.45, 7.11, 9.15)                     # concrete portals of the hallways
WINDOW = (HY0 + .24, HY0 + 1.64, .88, 2.22)                 # east end of every hallway, along y
NICHE = (HY0 + .33, HY1 - .33, .56, 2.36)                   # seat at the west end: y, y, depth, height
GLASS_BLOCKS = (.62, .62 + int((NICHE[3] - .72) / ((NICHE[1] - NICHE[0]) / 7)) * (NICHE[1] - NICHE[0]) / 7)     # its window, in height
BACK = 12.10                                                # outer face of the back, behind 503
REAR_503 = ((-2.10, -.80, .95, 2.15), (.50, 1.80, .95, 2.15), (2.88, 4.68, .90, 2.15))     # windows of 503: along x on the back wall
SIDE_503 = (5.80, 7.00, .95, 2.15)                          # and along y on the west wall
GLAZED = (EX - 1.70, EX + 1.70, 2.50)                       # iron and glass front of the lobby
GATE = (EX - .95, EX + .95, 2.20)                           # its two leaves

BRICK = ("clay", "clay", "tile_b", "tile_a", "wall_terra_dk", "clay", "tile_d")
# Every storey has a colour of its own: dado, line, number.
TONE = {5: ("wall_ochre", "wall_ochre_dk", "wood"), 4: ("wall_blue_dk", "zocalo_blue", "zocalo_blue"), 3: ("wall_green_dk", "zocalo_green", "zocalo_green"),
        2: ("wall_terra", "zocalo_red", "zocalo_red"), 1: ("zocalo_grey", "ink", "ink")}
COLD = ("glass_lt", "wall_white_dk")                        # stairwell

SOUTH, NORTH = ((HX1, HY0), (HX0, HY0)), ((HX0, HY1), (HX1, HY1))
WEST, EAST = ((HX0, HY0), (HX0, HY1)), ((HX1, HY1), (HX1, HY0))


# -- helpers ------------------------------------------------------------------
def put(p, q, place, u, v, n=0.0, turn=0.0):
    p.add(q, place @ Matrix.Translation((u, v, n)) @ spin(turn))


def level(z):
    return Matrix.Translation((0, 0, z))


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def measure(words, height, weight=1.15, gap=1.7):
    return (sum(kit.GLYPHS[c][0] + gap + weight for c in words) - gap) * height / (6 + weight)


def fit(words, height, room, weight=1.15):
    """Height at which the words still leave a margin on their support."""
    return height * min(1, room * .86 / measure(words, height, weight))


def hand(p, words, height, place, color, rng, weight=1.05):
    """Handwriting: the same letters, none of them quite straight."""
    unit = height / 7
    step = [(kit.GLYPHS[c][0] + 2.7) * unit for c in words]
    u = -sum(step) / 2
    for char, w in zip(words, step):
        if char != " ":
            m = Matrix.Translation((u + w / 2, rng.uniform(-.08, .08) * height, 0)) @ spin(rng.uniform(-7, 7))
            text(p, char, height * rng.uniform(.92, 1.10), place @ m, color, weight)
        u += w


def paper(w, h, color="paper", tack="canvas_red", curl=.012):
    """Sheet on a wall, in (u, v, n), held by a drawing pin or by tape."""
    p = Part()
    p.face([V(q) for q in ((-w / 2, -h / 2, curl), (w / 2, -h / 2, curl * .4), (w / 2, h / 2, .002), (-w / 2, h / 2, .002))], color)
    if tack == "tape":
        for u in (-w / 2 + .02, w / 2 - .02):
            flat(p, Matrix.Translation((u, h / 2 - .005, 0)) @ spin(40 if u < 0 else -40), rect(-.032, .032, -.011, .011), "arepa", .0045)
    elif tack:
        p.box((.016, .016, .010), (0, h / 2 - .018, .006), tack)
    return p


def printed(w, h, head, lines, band="wall_blue", ink="ink", color="paper", tall=.034, tack="canvas_red"):
    """Typed notice with a coloured head."""
    p = paper(w, h, color, tack, .004)
    flat(p, Matrix(), rect(-w / 2 + .012, w / 2 - .012, h / 2 - .036 - tall * 1.9, h / 2 - .036), band, .0050)
    text(p, head, fit(head, tall, w - .02, 1.3), Matrix.Translation((0, h / 2 - .036 - tall * .95, 0)), "plate", 1.3, lift=.0062)
    for i, line in enumerate(lines):
        text(p, line, min(fit(q, tall * .72, w) for q in lines if q), Matrix.Translation((0, h / 2 - .062 - tall * 2.3 - i * tall * 1.25, 0)), ink, 1.05, lift=.0054)
    return p


def written(w, h, lines, rng, ink="wool_blue", color="paper", tall=.040, tack="tape"):
    """Note written by hand after the fall."""
    p = paper(w, h, color, tack, .003)
    unit = lambda q: sum(kit.GLYPHS[c][0] + 2.7 for c in q) / 7
    tall = min(tall, w * .84 / max(map(unit, lines)))
    for i, line in enumerate(lines):
        hand(p, line, tall, Matrix.Translation((0, (len(lines) / 2 - i - .5) * tall * 1.55, .0042)) @ spin(rng.uniform(-1.5, 1.5)), ink, rng)
    return p


def terrazzo(p, x0, x1, y0, y1, rng, side=.376, tones=("stone_lt", "stone_lt", "kerb"), border=None, grit=("tile_d", "zocalo_grey", "plate", "adobe_dk"), chips=11, z=0.0, under=(.06, .06, .06, .06)):
    """Ground terrazzo tiles; the marble chips are real triangles. The bed runs on below
    the neighbouring floors, by `under` on each side, so that no light comes through."""
    a, b, c, d = x0 - under[0], x1 + under[1], y0 - under[2], y1 + under[3]
    quad(p, [(a, c, z - .004), (b, c, z - .004), (b, d, z - .004), (a, d, z - .004)], "zocalo_grey", UP)
    nx, ny, k = max(1, round((x1 - x0) / side)), max(1, round((y1 - y0) / side)), .003
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            edge = border and (i in (0, nx - 1) or j in (0, ny - 1))
            quad(p, [(x0 + i * dx + k, y0 + j * dy + k, z), (x0 + (i + 1) * dx - k, y0 + j * dy + k, z), (x0 + (i + 1) * dx - k, y0 + (j + 1) * dy - k, z), (x0 + i * dx + k, y0 + (j + 1) * dy - k, z)],
                 border if edge else rng.choice(tones), UP)
    for _ in range(int((x1 - x0) * (y1 - y0) * chips)):
        x, y, a, r = rng.uniform(x0 + .02, x1 - .02), rng.uniform(y0 + .02, y1 - .02), rng.uniform(0, 6.28), rng.uniform(.008, .019)
        quad(p, [(x + r * math.cos(a + t), y + r * math.sin(a + t), z + .0016) for t in (0, 2.1, 4.0)], rng.choice(grit), UP)


def masonry(p, place, us, vs, holes, rng, w=.305, h=.094, relief=.13, colors=BRICK, margin=.09, lift=.003):
    """Exposed brick in running bond over a mortar-coloured wall; a few stand proud."""
    (u0, u1), (v0, v1) = us, vs
    rows = round((v1 - v0) / h)
    h = (v1 - v0) / rows
    for r in range(rows):
        lo, hi = v0 + r * h + .0055, v0 + (r + 1) * h - .0055
        a = u0 - (r % 2) * w / 2
        while a < u1 - .01:
            spans = [(max(a + .0055, u0), min(a + w - .0055, u1))]
            for q in holes:
                if q[2] - margin * (q[2] > 0) < hi and q[3] + margin > lo:
                    spans = [s for c, d in spans for s in ((c, min(d, q[0] - margin)), (max(c, q[1] + margin), d))]
            for c, d in spans:
                if d - c < .035:
                    continue
                color = rng.choice(colors)
                if rng.random() < relief:
                    out = rng.uniform(.010, .018)
                    loop = lambda k, n: [place @ V(q) for q in ((c + k, lo + k, n), (d - k, lo + k, n), (d - k, hi - k, n), (c + k, hi - k, n))]
                    p.loft([loop(0, .0005), loop(.006, out)], color, caps=(False, True))
                else:
                    flat(p, place, rect(c, d, lo, hi), color, lift)
            a += w


def pipe(p, path, r, color, collars=(), sides=7):
    rod(p, path, r, color, sides)
    for c, axis in collars:
        p.lathe([(r * 1.45, -.022), (r * 1.45, .022)], sides, c, "iron", axis=axis)


def sign(words, w, h, back="cart_green_dk", ink="plate", slot=0, tall=None):
    """Plate in (u, v, n)."""
    p = Part()
    p.box((w, h, .030), (0, 0, .015), "iron", .005)
    flat(p, Matrix(), rect(-w / 2 + .012, w / 2 - .012, -h / 2 + .012, h / 2 - .012), back, .0312, slot)
    tall = tall or h * .50
    text(p, words, fit(words, tall, w, 1.35), Matrix.Translation((0, 0, .0326)), ink, 1.35, slot=slot)
    return p


def tube_lamp(lit=True, tubes=2):
    """Fluorescent fitting that hangs from z = 0, along x."""
    p = Part()
    p.box((1.24, .15, .045), (0, 0, -.0225), "plate", .008, taper=(1, 1))
    for i in range(tubes):
        y = (i - (tubes - 1) / 2) * .075
        rod(p, [(-.57, y, -.066), (.57, y, -.066)], .015, "canvas" if lit else "shirt_dk", 6)
        if lit:
            p.paint([f for f in p.bm.faces if f[p.color] == kit.NAMES.index("canvas")], "canvas", GLOW)
        for s in (-1, 1):
            p.box((.03, .034, .045), (s * .585, y, -.060), "steel_dk")
    return p


def emergency(lit=True):
    """Battery lamp with two eyes, on a wall, in (u, v, n)."""
    p = Part()
    p.box((.30, .13, .085), (0, 0, .0425), "plate", .010)
    for s in (-1, 1):
        p.lathe([(.030, .0), (.048, .025), (.052, .060), (.044, .062)], 8, (s * .085, .095, .040), "plastic")
        p.lathe([(.044, .062), (0, .066)], 8, (s * .085, .095, .040), "lamp", slot=GLOW if lit else 0, caps=(False, False))
    p.box((.020, .020, .006), (.11, -.03, .087), "canvas_red", slot=GLOW)
    flat(p, Matrix(), rect(-.12, .06, -.045, -.015), "steel_dk", .0862)
    return p


# -- doors ----------------------------------------------------------------------
PANELS = [(.17, .74), (.90, 1.36), (1.50, 2.00)]


def flat_door(name, side, colors, extra=None, plain=False):
    """Door in the hallway's own space, with its hinge: it opens inwards. `side` is 1
    on the north wall and -1 on the south one. The hinge is on the jamb at the lower x, which
    is the side of the laundry in 501 and in 503: an open leaf never blocks a pantry."""
    a, b, _ = {"501": D501, "503": D503, "basuras": CHUTE, "401": D501}[name]
    w, h, t = .984, 2.13, .048
    f = t / 2
    p = leaf(w, h, [(.17, 2.00)] if plain else PANELS, colors, t, .115)
    for s in (1, -1):
        knob(p, w - .062 if side > 0 else .062, 1.06, s * f, "chrome" if s > 0 else "iron")
    if name.isdigit():
        p.lathe([(.022, 0), (.022, .008), (0, .010)], 8, (w / 2, 1.43, f), "chrome", caps=(False, False))
        p.add(number(name), Matrix.Translation((w / 2, 1.72, f + .001)))
    if extra:
        extra(p, w, f)
    q = Part()
    if side > 0:
        q.add(p, frame((a + .008, HY1 + .040 + f, .010), (1, 0, 0), UP))
        return q, (a + .008, HY1 + .040 + t, 0)
    q.add(p, frame((b - .008, HY0 - .040 - f, .010), (-1, 0, 0), UP))
    return q, (a + .008, HY0 - .040 - t, 0)


def note_tunja(p, w, f):
    m = Matrix.Translation((w / 2 - .01, 1.17, f + .010)) @ spin(3)
    flat(p, m, rect(-.17, .17, -.115, .115), "paper", .001)
    for i, words in enumerate(("NOS FUIMOS", "A TUNJA")):
        text(p, words, .036, m @ Matrix.Translation((0, .042 - i * .072, 0)), "wool_blue", 1.3, lift=.002)
    for u in (-.14, .14):
        flat(p, m, [(u - .035, .098), (u + .035, .102), (u + .033, .128), (u - .037, .124)], "arepa", .003)


def forced(p, w, f):
    """Somebody tried this one with a bar: splinters round the lock."""
    m = Matrix.Translation((.085, 1.10, f + .009))
    for i, (u, v, a, l) in enumerate(((-.05, .16, 70, .13), (.02, .19, 84, .10), (-.07, -.13, 105, .15), (.03, -.17, 96, .11), (-.10, .04, 20, .09))):
        flat(p, m @ Matrix.Translation((u, v, 0)) @ spin(a), [(-l, -.006), (l, -.002), (l * .8, .004), (-l * .7, .007)], "plank_lt" if i % 2 else "wood_dk", .001 + .0004 * i)
    p.box((.070, .012, .050), (.030, .985, f + .012), "plank_lt", turn=Matrix.Rotation(-.5, 3, "Z"))


def saint(p, w, f):
    """The family of 503: a cross of palm over the peephole, two locks more than the
    rest and, in the end, a note."""
    m = Matrix.Translation((w / 2, 1.555, f + .0095))
    for a in (90, 0):
        flat(p, m @ spin(a), rect(-.060 if a else -.040, .060 if a else .040, -.007, .007), "plank_lt", .0012 + a * .00001)
    for z in (.62, 1.30):
        p.lathe([(.026, 0), (.024, .010), (0, .011)], 8, (w - .062, z, f + .006), "chrome", caps=(False, False))
    note_tunja(p, w, f)


def blocked(p, w, f):
    """The rubbish room: its name, and why nobody goes in any more."""
    q = Part()
    q.box((.70, .30, .016), (0, 0, .008), "zocalo_grey", .004)
    flat(q, Matrix(), rect(-.335, .335, -.135, .135), "yellow", .0165)
    for i, words in enumerate(("SHUT DE", "BASURAS")):
        text(q, words, .085, Matrix.Translation((0, .062 - i * .124, .0170)), "ink", 1.5, lift=.001)
    p.add(q, Matrix.Translation((w / 2, 1.60, f - .004)))
    p.add(written(.36, .22, ("NO ABRIR", "SE TAPÓ"), random.Random(4), "canvas_red", "plate", .052), Matrix.Translation((w / 2 + .02, 1.24, f + .002)) @ spin(-3))
    p.box((w - .24, .22, .006), (w / 2, .31, f - .004), "steel_dk", .002)


def stair_door():
    """Steel fire door; hinge edge at the origin, leaf along +x, hallway side at -y."""
    w, h, t = 1.084, 2.13, .045
    p = Part()
    m = frame((0, -t / 2, .010), (1, 0, 0), UP)
    q = Part()
    q.box((w, h, t), (w / 2, h / 2, 0), "zocalo_green", .005)
    for s in (1, -1):
        n = s * t / 2
        q.box((.20, .62, .008), (w - .26, 1.52, n), "green_wood_dk", .003)
        flat(q, Matrix.Translation((w - .26, 1.52, n)) @ (Matrix() if s > 0 else spin(180, "Y")), rect(-.075, .075, -.285, .285), "glass", .0052)
        for k in range(5):
            flat(q, Matrix.Translation((w - .26, 1.52, n)) @ (Matrix() if s > 0 else spin(180, "Y")), rect(-.075, .075, -.23 + k * .115 - .002, -.23 + k * .115 + .002), "steel_dk", .0060)
        q.box((w - .06, .20, .006), (w / 2, .13, n + s * .002), "steel_dk", .002)
    rod(q, [(.13, 1.02, t / 2 + .052), (w - .13, 1.02, t / 2 + .052)], .019, "canvas_red", 6)
    for u in (.15, w - .15):
        q.box((.055, .09, .06), (u, 1.02, t / 2 + .028), "iron", .006)
    q.box((.040, .20, .010), (w - .075, 1.04, -t / 2 - .004), "steel", .003)
    rod(q, [(w - .075, .97, -t / 2 - .006), (w - .075, .97, -t / 2 - .045), (w - .075, 1.11, -t / 2 - .045), (w - .075, 1.11, -t / 2 - .006)], .010, "steel", 5)
    for z in (.25, 1.88):
        rod(q, [(.004, z - .06, -t / 2 - .004), (.004, z + .06, -t / 2 - .004)], .012, "iron", 6)
    p.add(q, m)
    return p


def lift_leaf(side):
    """Sliding steel leaf, origin at the middle of its foot; `side` -1 is the left one."""
    w, h, t = .530, 2.14, .036
    p = Part()
    p.box((w, t, h), (0, 0, h / 2 + .004), "steel_dk", .004)
    for s in (-1, 1):
        for i in range(3):
            p.box((w / 3 - .022, .008, h - .10), ((i - 1) * w / 3, s * t / 2, h / 2), "steel", .003)
        m = frame((-side * .110, s * t / 2, 1.52), (-s, 0, 0), UP)
        p.box((.105, .012, .46), (-side * .110, s * (t / 2 + .001), 1.52), "iron", .003)
        flat(p, m, rect(-.032, .032, -.200, .200), "glass", .0085)
    # Scratches at the height of a hand, on the hallway side only.
    m = frame((0, -t / 2 - .004, 1.02), (1, 0, 0), UP)
    for i in range(4):
        flat(p, m, [(-side * .06 + i * .022, .10 + .02 * (i % 2)), (-side * .06 + i * .022 + .006, .10), (side * .02 + i * .022, -.17 - .03 * (i % 3)), (side * .02 + i * .022 - .002, -.16)], "chrome_dk", .001)
    return p


# -- hallways ---------------------------------------------------------------------
def lift_front(p, storey, lit):
    """Steel surround on the hallway side, the call plate and the floor indicator."""
    a, b, top = LIFT
    for xs in ((a - .10, a), (b, b + .10)):
        block(p, xs, (HY1 - .030, HY1 + .050), (0, top + .10), "steel_dk", .006)
    block(p, (a, b), (HY1 - .030, HY1 + .050), (top, top + .10), "steel_dk", .006)
    quad(p, [(a - .10, HY1, .003), (b + .10, HY1, .003), (b + .10, SY0 + .05, .003), (a - .10, SY0 + .05, .003)], "chrome_dk", UP)
    for y in (HY1 + .062, HY1 + .098):
        quad(p, [(a, y - .004, .0042), (b, y - .004, .0042), (b, y + .004, .0042), (a, y + .004, .0042)], "ink", UP)
    # Dark pocket where the leaves run.
    c, d, h, back = 4.98, 7.27, top + .10, SY0 - .056
    for xs in ((c, a), (b, d)):
        quad(p, [(xs[0], back, 0), (xs[1], back, 0), (xs[1], back, h), (xs[0], back, h)], "inside", (0, -1, 0))
        quad(p, [(xs[0], HY1 + .02, 0), (xs[1], HY1 + .02, 0), (xs[1], HY1 + .02, h), (xs[0], HY1 + .02, h)], "inside", (0, 1, 0))
        quad(p, [(xs[0], HY1, .002), (xs[1], HY1, .002), (xs[1], SY0, .002), (xs[0], SY0, .002)], "inside", UP)
    for x, s in ((c, 1), (d, -1)):
        quad(p, [(x, HY1, 0), (x, SY0, 0), (x, SY0, h), (x, HY1, h)], "inside", (s, 0, 0))
    quad(p, [(c, HY1, h), (d, HY1, h), (d, SY0, h), (c, SY0, h)], "inside", -UP)
    quad(p, [(a, back, top), (b, back, top), (b, back, h), (a, back, h)], "inside", (0, -1, 0))
    m = face_of(*NORTH)
    u = lambda x: x - HX0
    q = Part()
    q.box((.34, .17, .030), (0, 0, .015), "iron", .006)
    flat(q, Matrix(), rect(-.145, .145, -.062, .062), "ink", .0312)
    if lit:
        text(q, str(storey), .085, Matrix.Translation((-.050, 0, .0326)), "led", 1.6, slot=GLOW)
        flat(q, Matrix(), [(.030, .028), (.075, -.034), (.120, .028)], "led", .0326, GLOW)
    else:
        text(q, str(storey), .085, Matrix.Translation((-.050, 0, .0326)), "chrome_dk", 1.6)
    put(p, q, m, u((a + b) / 2), top + .21)
    q = Part()
    q.box((.10, .20, .014), (0, 0, .007), "steel", .004)
    for v, on in ((.040, False), (-.040, lit)):
        q.lathe([(.024, 0), (.022, .010), (0, .011)], 8, (0, v, .014), "led" if on else "iron_lt", slot=GLOW if on else 0, caps=(False, False))
    put(p, q, m, u(b + .245), 1.12)


def outside(faces, core):
    """Turn the faces of an open strip away from its core; None leaves an axis out."""
    for f in faces:
        f.normal_update()
        c = f.calc_center_median()
        if sum(n * (a - b) for n, a, b in zip(f.normal, c, core) if b is not None) < 0:
            f.normal_flip()
    return faces


def frames(p, x0, x1):
    """Concrete portals across a hallway: a pier on each side and the beam they carry.
    They break its fourteen metres into bays, each with something of its own."""
    w, out, low, k = .11, .09, CEIL - .16, .014
    for x in FRAMES:
        if not x0 < x < x1:
            continue
        rib = [(-w, 0), (-w, out - k), (-w + k, out), (w - k, out), (w, out - k), (w, 0)]
        for y, s in ((HY0, 1), (HY1, -1)):
            outside(p.loft([[(x + u * s, y + n * s, z) for u, n in rib] for z in (0, low + .02)], "stone_lt", caps=(False, False), closed=False), (x, y, None))
        outside(p.loft([[(x + u, y, CEIL - n) for u, n in ((-w, -.01), (-w, .16 - k), (-w + k, .16), (w - k, .16), (w, .16 - k), (w, -.01))] for y in (HY0, HY1)], "stone_lt", caps=(False, False), closed=False), (x, None, CEIL))


def niche(p, storey, rng):
    """West end: a seat in the depth of the outer wall, under a window of glass blocks."""
    tone, line, _ = TONE[storey]
    y0, y1, deep, top = NICHE
    back = HX0 - deep
    m = wall(p, *WEST, (tone, "wall_white"), [hole(*WEST, (y0, y1, 0, top))], room=(D502, D503, WINDOW, (0, 0, top)))
    trim(p, *WEST, 0, .11, .016, "zocalo_grey", [hole(*WEST, (y0, y1, 0, top))], 0)
    trim(p, *WEST, LINE - .02, LINE + .02, .008, line, [hole(*WEST, (y0, y1, 0, top))], 0)
    for y, s in ((y0, 1), (y1, -1)):
        for z0, z1, c in ((0, LINE, tone), (LINE, top, "wall_white")):
            quad(p, [(HX0, y, z0), (back, y, z0), (back, y, z1), (HX0, y, z1)], c, (0, s, 0))
    quad(p, [(HX0, y0, top), (HX0, y1, top), (back, y1, top), (back, y0, top)], "wall_white_dk", -UP)
    # Seat of terrazzo on a brick front.
    block(p, (back, HX0 + .03), (y0, y1), (.41, .46), "stone_lt", .008)
    front = face_of((HX0 - .02, y0), (HX0 - .02, y1))
    flat(p, front, rect(0, y1 - y0, 0, .41), "stone", 0)
    masonry(p, front, (0, y1 - y0), (0, .41), (), rng, h=.100, relief=.05)
    # Glass blocks in the outer wall.
    end = face_of((back, y0), (back, y1))
    n, a, (z0, z1) = 7, (y1 - y0) / 7, GLASS_BLOCKS
    rows = round((z1 - z0) / a)
    for r in (rect(0, y1 - y0, .46, z0), rect(0, y1 - y0, z1, top)):
        flat(p, end, r, "wall_white", 0)
    flat(p, end, rect(0, y1 - y0, z0, z1), "wall_white_dk", 0)
    for i in range(n):
        for j in range(rows):
            u, v, c = a * (i + .5), z0 + a * (j + .5), rng.choice(("glass_lt", "glass_lt", "canvas", "glass_lt"))
            k = a / 2 - .011
            gone = storey == 4 and (i, j) in ((4, 5), (5, 5), (5, 4))
            flat(p, end, rect(u - k, u + k, v - k, v + k), "ink" if gone else c, .004, 0 if gone else GLOW)
    return m, end


def meters(p, storey, x, digits, cut=None):
    """Board with a meter for every flat of the storey, and their conduits."""
    south = face_of(*SOUTH)
    q = Part()
    q.box((1.07, .62, .022), (0, 0, .011), "plank_dk", .006)
    for i, number_ in enumerate(digits):
        u = (i - 1) * .35
        put(q, meter(number_), Matrix(), u, -.02, .022)
        text(q, f"{storey}0{i + 1}", .040, Matrix.Translation((u, .232, .0235)), "canvas", 1.4)
        if i == cut:                                              # nobody paid, or nobody was there to
            flat(q, Matrix.Translation((u, -.095, .142)) @ spin(-8), rect(-.115, .115, -.034, .034), "paper", 0)
            text(q, "CORTADO", .034, Matrix.Translation((u, -.095, .1425)) @ spin(-8), "canvas_red", 1.4, lift=.001)
    put(p, q, south, HX1 - x, 1.62)
    for i in range(3):
        pipe(p, [(x + (1 - i) * .35, HY0 + .03, 1.92), (x + (1 - i) * .35, HY0 + .03, CEIL - .10)], .014, "iron_lt", sides=5)


def mains(p, x0, x1):
    """The water and the fire main run along the hallway, through its beams."""
    at_ = lambda xs: [x for x in xs if x0 < x < x1]
    pipe(p, [(x0 + .02, HY0 + .07, CEIL - .085), (x1 - .02, HY0 + .07, CEIL - .085)], .035, "stone", [((x, HY0 + .07, CEIL - .085), "X") for x in at_((-1.2, .8, 3.2, 5.3, 8.1, 10.4))])
    pipe(p, [(x0 + .02, HY0 + .165, CEIL - .060), (x1 - .02, HY0 + .165, CEIL - .060)], .018, "bus_red", [((x, HY0 + .165, CEIL - .060), "X") for x in at_((-.8, 2.8, 6.4, 9.8))], 6)


def hose_cabinet():
    """Fire cabinet in (u, v, n), its glass broken and its axe gone."""
    p = Part()
    w, h, d = .62, .80, .15
    for us, vs in (((-w / 2, w / 2), (-h / 2, -h / 2 + .03)), ((-w / 2, w / 2), (h / 2 - .03, h / 2)), ((-w / 2, -w / 2 + .03), (-h / 2 + .03, h / 2 - .03)), ((w / 2 - .03, w / 2), (-h / 2 + .03, h / 2 - .03))):
        block(p, us, vs, (0, d), "canvas_red", .006)
    flat(p, Matrix(), rect(-w / 2 + .03, w / 2 - .03, -h / 2 + .03, h / 2 - .03), "bus_red_dk", .004)
    p.lathe([(.055, .01), (.055, .10), (.170, .10), (.170, .115), (0, .116)], 12, (-.06, .10, 0), "canvas_red", caps=(False, False))
    rod(p, [(.10, .06, .10), (.16, -.05, .10), (.12, -.20, .09), (.02, -.28, .08)], .022, "canvas", 6)
    # Where the axe hung its shape is still clean.
    flat(p, Matrix.Translation((.20, .12, 0)), [(-.014, -.24), (.014, -.24), (.014, .10), (.06, .09), (.07, .17), (-.03, .16), (-.014, .10)], "rosado", .006)
    for q in ([(-1, -1), (-.35, -1), (-.62, -.55), (-1, -.2)], [(1, 1), (.25, 1), (.52, .62), (.72, .70), (1, .25)], [(1, -1), (1, -.55), (.6, -1)]):
        flat(p, Matrix(), [(a * (w / 2 - .03), b * (h / 2 - .03)) for a, b in q], "glass", d - .012)
    put(p, sign("ROMPA EL VIDRIO", .60, .11, "canvas_red"), Matrix(), 0, h / 2 + .075)
    return p


def rota():
    """Who kept watch in the hallway, and when: only one name was never struck out."""
    p = written(.58, .40, ("TURNOS", "501 NOCHE", "503 TARDE", "502 SIEMPRE"), random.Random(15), "ink", "plate", .046, "tape")
    for i, bend in ((1, .006), (2, -.008)):
        v = (2 - i - .5) * .046 * 1.55
        stroke(p, Matrix(), (-.225, v - bend), (.215, v + bend), .010, "canvas_red", .0075)
        stroke(p, Matrix(), (-.200, v + bend + .010), (.230, v - bend + .004), .007, "canvas_red", .0083)
    return p


def wreath():
    """Funeral wreath on its easel, back at y = 0, leaning on the wall."""
    p = Part()
    rng = random.Random(9)
    m = Matrix.Translation((0, -.16, .86)) @ spin(-9, "X")
    q = Part()
    p.sweep([(.075 * math.cos(math.tau * i / 6), .055 * math.sin(math.tau * i / 6)) for i in range(6)], [m @ V((.30 * math.cos(math.tau * i / 12), 0, .30 * math.sin(math.tau * i / 12))) for i in range(12)], "leaf_dk", up=m.to_3x3() @ V((0, 1, 0)), closed=True)
    for i in range(11):
        a = math.tau * i / 11 + rng.uniform(-.1, .1)
        r = .30 + rng.uniform(-.035, .035)
        q.lathe([(0, -.018), (.046, .006), (.034, .032), (0, .024)], 7, (r * math.cos(a), -.050, r * math.sin(a)), ("plate", "canvas", "flower_pink", "plate", "wool_lt")[i % 5], turn=Matrix.Rotation(math.pi / 2, 3, "X"), caps=(False, False))
    p.add(q, m)
    s = m @ frame((0, -.085, 0), (1, 0, 0), UP)
    flat(p, s @ spin(24), rect(-.40, .40, -.052, .052), "lila", .012)
    text(p, "HASTA PRONTO", .058, s @ spin(24), "plate", 1.4, lift=.014)
    for a, b in (((-.30, -.24, 0), (-.04, -.06, 1.20)), ((.30, -.24, 0), (.04, -.06, 1.20)), ((0, -.02, .0), (0, -.05, 1.18))):
        rod(p, [a, b], .012, "plank_dk", 5)
    return p


def hall_shell(p, storey, rng, x0=None, x1=None, brick=None, shut=(), own=()):
    """Floor, walls and ceiling of a stretch of hallway between x0 and x1, with its
    portals. `brick` is the stretch of the street side that lost its plaster; `shut` lists the
    openings that end in a dark board a hand behind the wall, `own` those that their flat lines."""
    x0, x1 = HX0 if x0 is None else x0, HX1 if x1 is None else x1
    tone, line, dark = TONE[storey]
    south, north = (D502, D501), (D503, LIFT, STAIRS, CHUTE)
    inside = lambda o, a, b: min(a, b) < o[0] and o[1] < max(a, b)
    terrazzo(p, x0, x1, HY0, HY1, rng, border="tile_d", chips=8)
    apto.ceiling(p, x0, x1, HY0, HY1)
    b0, b1 = brick or (x0, x0)
    runs = [((x0, HY1), (x1, HY1), north, False)] + [((a, HY0), (b, HY0), south, bare) for a, b, bare in ((x1, b1, False), (b1, b0, True), (b0, x0, False)) if a - b > .01]
    if x1 == HX1:
        runs.append((*EAST, (WINDOW,), False))
    for a, b, openings, bare in runs:
        holes = [hole(a, b, o) for o in openings if o is WINDOW or inside(o, a[0], b[0])]
        m = wall(p, a, b, ("stone", "stone") if bare else (tone, "wall_white"), holes, room=[*south, *north, WINDOW])
        trim(p, a, b, 0, .11, .016, "zocalo_grey", holes)
        if bare:
            masonry(p, m, (0, abs(b[0] - a[0])), (.11, CEIL), (), rng)
        else:
            trim(p, a, b, LINE - .02, LINE + .02, .008, line, holes)
    for x, s in ((x0, 1), (x1, -1)):
        if x not in (HX0, HX1):
            quad(p, [(x, HY0, 0), (x, HY1, 0), (x, HY1, CEIL), (x, HY0, CEIL)], "inside", (s, 0, 0))
    if x0 == HX0:
        niche(p, storey, rng)
    frames(p, x0, x1)
    text(p, f"PISO {storey}", .24, face_of(*SOUTH) @ Matrix.Translation((HX1 - 8.13, 2.02, 0)), dark, 1.6, lift=.004)
    for o in south:
        if not inside(o, x0, x1):
            continue
        if o in own:
            for xs, zs in (((o[0] - .09, o[0]), (0, o[2] + .09)), ((o[1], o[1] + .09), (0, o[2] + .09)), ((o[0], o[1]), (o[2], o[2] + .09))):
                block(p, xs, (HY0 - .004, HY0 + .026), zs, "wood", .007)
            continue
        doorway(p, (None, p), "y", HY0 - WALL, HY0, o, "wood", stop=(HY0 - .036, HY0 - .012))
        if o in shut:
            quad(p, [(o[0], HY0 - WALL, 0), (o[1], HY0 - WALL, 0), (o[1], HY0 - WALL, o[2]), (o[0], HY0 - WALL, o[2])], "inside", (0, 1, 0))
    for o in north:
        if not inside(o, x0, x1):
            continue
        if o in (D503, CHUTE):
            doorway(p, (p, None), "y", HY1, HY1 + WALL, o, "wood" if o == D503 else "iron_lt", stop=(HY1 + .012, HY1 + .036))
            if o in shut:
                quad(p, [(o[0], HY1 + WALL, 0), (o[1], HY1 + WALL, 0), (o[1], HY1 + WALL, o[2]), (o[0], HY1 + WALL, o[2])], "inside", (0, -1, 0))
        elif o is STAIRS:
            doorway(p, (p, p), "y", HY1, SY0, o, "iron_lt")
            quad(p, [(o[0], HY1, .003), (o[1], HY1, .003), (o[1], SY0, .003), (o[0], SY0, .003)], "chrome_dk", UP)


def entry(o, side):
    """Dark box behind a door that opens on something not built yet."""
    p = Part()
    a, b, y0 = o[0] - .06, o[1] + .10, HY1 + WALL if side > 0 else HY0 - WALL
    y1 = y0 + side * .85
    quad(p, [(a, y0, 0), (b, y0, 0), (b, y1, 0), (a, y1, 0)], "wood_dk", UP)
    quad(p, [(a, y0, CEIL), (b, y0, CEIL), (b, y1, CEIL), (a, y1, CEIL)], "inside", -UP)
    quad(p, [(a, y1, 0), (b, y1, 0), (b, y1, CEIL), (a, y1, CEIL)], "inside", (0, -side, 0))
    for x, look in ((a, 1), (b, -1)):
        quad(p, [(x, y0, 0), (x, y1, 0), (x, y1, CEIL), (x, y0, CEIL)], "inside", (look, 0, 0))
    for xs, zs in (((a, o[0]), (0, CEIL)), ((o[1], b), (0, CEIL)), ((o[0], o[1]), (o[2], CEIL))):
        quad(p, [(xs[0], y0, zs[0]), (xs[1], y0, zs[0]), (xs[1], y0, zs[1]), (xs[0], y0, zs[1])], "inside", (0, side, 0))
    return p


def end_window(p, rng, news=1):
    """Aluminium window at the end of a hallway; newspaper covers some of its panes."""
    m = face_of(*EAST)
    opening = hole(*EAST, WINDOW)
    glass = window(p, m, opening, 3, .36)
    u0, u1, v0, v1 = opening
    w = (u1 - u0) / 3
    for i in range(news):
        a, b = u0 + w * i + .05, u0 + w * (i + 1) - .045
        for k in range(2):
            lo, hi = v0 + .06 + k * .42, v0 + .46 + k * .42
            q = glass @ Matrix.Translation(((a + b) / 2, (lo + hi) / 2, .006 + .002 * k)) @ spin(rng.uniform(-4, 4))
            flat(p, q, rect((a - b) / 2, (b - a) / 2, -.20, .20), "paper", .001)
            text(p, ("LA CAPITAL", "EXTRA")[k], (.030, .060)[k], q @ Matrix.Translation((0, .155, 0)), "ink", 1.3, lift=.002)
            for r in range(6):
                flat(p, q, rect((a - b) / 2 + .02, (.015 if k else -.012) if r < 3 else (b - a) / 2 - .02, .100 - r * .045, .118 - r * .045), "shirt_dk", .002)
            if not k:
                flat(p, q, rect(.010, (b - a) / 2 - .02, .010, .118), "cobble_b", .002)
    return m, opening


def meter(digits):
    p = Part()
    p.box((.25, .36, .11), (0, 0, .055), "stone_lt", .012)
    p.lathe([(.080, .108), (.074, .126), (0, .128)], 10, (0, .060, 0), "ink", caps=(False, False))
    flat(p, Matrix(), rect(-.056, .056, .040, .080), "plate", .1292)
    text(p, digits, .026, Matrix.Translation((0, .060, .1300)), "ink", 1.2)
    p.box((.15, .035, .006), (0, -.075, .112), "stone_dk")
    p.box((.030, .045, .012), (.08, -.135, .114), "canvas_red", .003)
    return p


def dying_plant(tall=1.0, leaves=9, seed=3, pot="clay", fallen=5):
    """Rubber plant that nobody waters: more brown than green."""
    p = Part()
    rng = random.Random(seed)
    p.lathe([(.13, 0), (.185, .27), (.205, .27), (.205, .33), (.175, .33), (.168, .29)], 10, (0, 0, 0), pot, colors=[pot, "tile_c", "tile_c", "tile_c", "tile_d"] if pot == "clay" else None)
    p.lathe([(.170, .292), (0, .298)], 10, (0, 0, 0), "wood_dk", caps=(False, False))
    trunk = [V((0, 0, .28)), V((.02, .01, .28 + tall * .4)), V((-.03, .03, .28 + tall * .75)), V((.02, 0, .28 + tall))]
    rod(p, trunk, .013, "trunk", 5)
    for i in range(leaves):
        t = .30 + .70 * i / (leaves - 1)
        k = min(2, int(t * 3))
        foot = trunk[k].lerp(trunk[k + 1], t * 3 - k)
        a = i * 2.4 + rng.uniform(-.3, .3)
        out, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        size, droop = rng.uniform(.20, .28), rng.uniform(.10, .26)
        mid, tip = foot + out * size * .55 + UP * (.03 - droop * .15), foot + out * size + UP * (.02 - droop)
        color = ("leaf_dk", "wool", "adobe_dk", "wool", "leaf")[i % 5]
        for s in (-1, 1):
            q = [foot, mid + side * s * size * .24 - UP * .015, tip]
            r = q + [mid]
            p.face([r[0], r[1], r[2], r[3]] if s > 0 else [r[0], r[3], r[2], r[1]], color)
            under = [c - UP * .002 for c in (r[0], r[1], r[2], r[3])]
            p.face(under[::-1] if s > 0 else [under[0], under[1], under[2], under[3]], color)
    for i in range(fallen):
        a, r = rng.uniform(0, 6.28), rng.uniform(.26, .42)
        m = Matrix.Translation((r * math.cos(a), r * math.sin(a), .006 + .001 * i)) @ spin(rng.uniform(0, 360))
        flat(p, m, [(-.10, 0), (-.02, -.040), (.10, 0), (-.02, .040)], ("wool", "adobe_dk")[i % 2], .001)
    return p


def doormat(words, w=.72, color=("wool", "wool_dk", "canvas")):
    """Origin at its middle; reads from -y."""
    p = Part()
    p.box((w, .42, .016), (0, 0, .008), color[0], .005)
    p.box((w - .08, .34, .004), (0, 0, .018), color[1])
    text(p, words, .10, Matrix(), color[2], 1.3, lift=.0212)
    return p


def shoe(color="shoe", sole="shoe_sole", k=1.0):
    p = Part()
    ring = lambda z, x, y0, y1: [(-x * k, y0 * k, z * k), (x * k, y0 * k, z * k), (x * k, y1 * k, z * k), (-x * k, y1 * k, z * k)]
    p.loft([ring(0, .042, -.140, .110), ring(.022, .043, -.142, .112)], sole)
    p.loft([ring(.022, .040, -.134, .108), ring(.050, .036, -.110, .106), ring(.085, .030, -.010, .104)], color, colors=lambda i, j: color)
    p.box((.040 * k, .070 * k, .004), (0, .052 * k, .086 * k), "ink")
    return p


def hall_5():
    """The hallway that the father sees as he shuts his door."""
    p = Part()
    rng = random.Random(51)
    hall_shell(p, 5, rng, brick=(FRAMES[1], FRAMES[2]), own=(D502,))
    lift_front(p, 5, True)
    end_window(p, rng, 1)
    south, north = face_of(*SOUTH), face_of(*NORTH)
    us, un = lambda x: HX1 - x, lambda x: x - HX0
    mains(p, HX0, HX1)

    # Seat at the west end: the plants of the storey, kept alive by one neighbour only.
    x, y0, y1 = HX0 - .27, *NICHE[:2]
    p.add(apto.plant(), at(x, y0 + .24, .46, 40))
    p.add(clay_sprout(), at(x + .02, y1 - .20, .46))
    p.box((.34, .40, .07), (x + .06, y0 + .74, .495), "canvas_red", .025, turn=Matrix.Rotation(.10, 3, "Z"))
    p.add(apto.bottle("glass_lt", "canvas_red"), at(x - .10, y1 - .40, .46))
    # Across from 502, where they took turns to watch: a chair, a bar and the rota.
    put(p, rota(), north, un(-1.24), 1.60, .003, -1)
    p.add(wooden_chair(1, "canvas_red", "wood_dk"), at(-1.30, HY1 - .27, 0, 8))
    p.add(mug("wall_blue", "plate"), at(-.98, HY1 - .16, 0, 30))
    p.add(candle(.05, .021, True, False), at(-.86, HY1 - .13))
    rod(p, [(-.66, HY1 - .24, .0), (-.70, HY1 - .035, 1.30)], .026, "wood_dk", 6)
    # Damp, and brick under the plaster that came down, not yet swept.
    flat(p, north, [(un(-.12), .12), (un(1.62), .12), (un(1.50), .31), (un(1.12), .27), (un(.80), .52), (un(.42), .40), (un(.18), .60), (un(-.08), .44)], TONE[5][1], .0025)
    bricks(p, north, [(un(.20), CEIL), (un(.26), 2.52), (un(.44), 2.40), (un(.62), 2.16), (un(.90), 2.08), (un(1.06), 2.30), (un(1.30), 2.46), (un(1.38), CEIL)],
           [[(un(.62), 2.16), (un(.54), 1.98), (un(.62), 1.84), (un(.56), 1.70)], [(un(1.06), 2.30), (un(1.18), 2.12), (un(1.14), 1.98)]], rng, CEIL)
    for i in range(9):
        p.box((rng.uniform(.03, .09), rng.uniform(.03, .07), rng.uniform(.012, .03)), (rng.uniform(.25, 1.30), HY1 - rng.uniform(.05, .34), .014), ("wall_white_dk", "clay", "wall_white")[i % 3], turn=Matrix.Rotation(rng.uniform(0, 3), 3, "Z"))
    # Somebody's plant stand, given up.
    p.add(plain_table(.92, .28, .44, "plank", "plank_dk"), at(.82, HY0 + .19))
    p.add(dying_plant(.52, 6, 8, fallen=0), at(.54, HY0 + .19, .44) @ Matrix.Scale(.70, 4))
    p.add(apto.clay_pot(.10, .16), at(.86, HY0 + .20, .44))
    p.add(dying_plant(.40, 5, 2, "wall_white", 0), at(1.14, HY0 + .19, .44) @ Matrix.Scale(.62, 4))
    # 503: boxes that did not fit in the car, and the shoes of a family by the mat.
    p.add(calle.carton(), at(4.00, HY1 - .31, 0, 8))
    p.add(calle.carton(), at(4.03, HY1 - .30, .305, -14) @ Matrix.Scale(.86, 4))
    p.add(suitcase("wall_ochre_dk", "wood_dk", .46, .34, .17), at(3.98, HY1 - .62, 0, 6))
    p.add(doormat("PASE", .66, ("zocalo_red", "bus_red_dk", "canvas")), at(sum(D503[:2]) / 2, HY1 - .27, 0, 4))
    for i, (x, y, a, c) in enumerate(((2.18, .24, 172, "shoe"), (2.32, .22, 186, "shoe"), (2.20, .56, 205, "wall_blue"), (2.33, .52, 178, "wall_blue"))):
        p.add(shoe(c, k=1 if i < 2 else .82), at(x, HY1 - y, 0, a))
    flat(p, north, [(un(3.83), CEIL), (un(4.28), CEIL), (un(4.24), 2.34), (un(4.04), 2.22), (un(3.90), 2.46)], "wall_white_dk", .0025)
    crack(p, north, [[(un(3.68), 2.26), (un(3.80), 2.42), (un(3.78), 2.55), (un(3.90), 2.69)], [(un(3.80), 2.42), (un(3.93), 2.45)]])
    put(p, hose_cabinet(), south, us(3.20), 1.36)
    # Before and after, side by side, next to the meters.
    meters(p, 5, 6.20, ("58203", "20147", "31906"), 2)
    put(p, printed(.26, .34, "CORTE", ("DE AGUA", "MARTES", "8 AM - 4 PM"), "zocalo_red", tall=.036), south, us(5.22), 1.62, .014, -1.5)
    put(p, written(.25, .20, ("TOQUEN", "PASITO"), rng, tall=.042), south, us(4.86), 1.56, .016, 3)
    # The way out, the only lamp of the building that never fails.
    put(p, sign("SALIDA", .46, .17, "cart_green", slot=GLOW), north, un(sum(STAIRS[:2]) / 2), 2.42)
    q = Part()
    q.box((.24, .34, .020), (0, 0, .010), "canvas_red", .005)
    q.box((.20, .30, .004), (0, 0, .021), "plate")
    for i in range(5):
        flat(q, Matrix(), rect(-.075 + i * .030, -.045 + i * .030, .080 - i * .036, .100 - i * .036), "canvas_red", .0236)
    text(q, "PISO 5", .030, Matrix.Translation((0, -.118, 0)), "ink", 1.3, lift=.0236)
    put(p, q, north, un(8.81), 1.62)
    p.add(dying_plant(), at(7.62, HY0 + .27))

    # 502 and 501: a mat that is still swept, and letters nobody picks up.
    p.add(doormat("HOGAR"), at(sum(D502[:2]) / 2, HY0 + .30, 0, 180))
    c = sum(D501[:2]) / 2
    for i, (x, y, a) in enumerate(((-.20, .15, 12), (.07, .23, -28), (.27, .13, 64))):
        flat(p, at(c + x, HY0 + y, .001 + .001 * i, a), rect(-.11, .11, -.055, .055), ("paper", "card", "plate")[i], .001)
        flat(p, at(c + x, HY0 + y, .001 + .001 * i, a), rect(.060, .095, .015, .045), ("canvas_red", "wall_blue", "leaf")[i], .002)
    p.add(calle.rubbish_bag(6), at(9.62, HY1 - .28, 0, 30) @ Matrix.Scale(.72, 4))
    p.add(calle.rubbish_bag(3), at(9.96, HY1 - .24, 0, 200) @ Matrix.Scale(.58, 4))
    # On the sill, flowers from another month.
    q = Part()
    q.lathe([(.036, 0), (.042, .01), (.038, .12), (.030, .13)], 8, (0, 0, 0), "glass_lt")
    for i in range(4):
        a = i * 1.7
        rod(q, [(0, 0, .02), (.05 * math.cos(a), .05 * math.sin(a), .20 + .02 * i), (.11 * math.cos(a), .11 * math.sin(a), .17 + .02 * i)], .004, "trunk", 3)
        q.lathe([(0, -.022), (.020, 0), (0, .016)], 5, (.11 * math.cos(a), .11 * math.sin(a), .165 + .02 * i), ("wool", "zocalo_red")[i % 2])
    p.add(q, at(HX1 - .005, WINDOW[0] + 1.11, WINDOW[2] + .004))
    return p


def clay_sprout():
    """A bean in a jar of cotton: homework that went on growing."""
    p = Part()
    p.lathe([(.046, 0), (.050, .01), (.050, .09), (.042, .10)], 9, (0, 0, 0), "glass_lt")
    p.lathe([(.040, .102), (0, .108)], 9, (0, 0, 0), "plate", caps=(False, False))
    rod(p, [(0, 0, .10), (.015, .01, .19), (-.005, .0, .27), (.012, 0, .33)], .006, "leaf", 5)
    for z, a, s in ((.20, 20, .07), (.27, 190, .08), (.33, 80, .075), (.33, 260, .070)):
        d, k = V((math.cos(math.radians(a)), math.sin(math.radians(a)), .35)), V((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
        b = V((.004, 0, z))
        q = [b, b + d * s * .5 + k * s * .32, b + d * s, b + d * s * .5 - k * s * .32]
        p.face(q, "leaf")
        p.face([c - UP * .001 for c in q[::-1]], "leaf_dk")
    return p


# -- stairwell ----------------------------------------------------------------------
def flight(p, x0, x1, y, way, z, well):
    """Eight risers down from (y, z); `way` is the sign of y, `well` the open side."""
    for i in range(8):
        a, top = y + way * i * RUN, z - i * RISE
        quad(p, [(x0, a, top - RISE), (x1, a, top - RISE), (x1, a, top - .034), (x0, a, top - .034)], "stone", (0, way, 0))
        # Worn nosing of the step above.
        block(p, (x0, x1), tuple(sorted((a - way * .050, a + way * .014))), (top - .036, top + .0015), "zocalo_grey", 0)
        if i < 7:
            b = a + way * RUN
            quad(p, [(x0, a, top - RISE), (x1, a, top - RISE), (x1, b, top - RISE), (x0, b, top - RISE)], "stone_lt" if i % 3 else "kerb", UP)
            under = lambda c: z - RISE - abs(c - y) / RUN * RISE - .12
            quad(p, [(well, a, under(a)), (well, b, under(b)), (well, b, top - RISE), (well, a, top - RISE)], "stone_dk", (1 if well == x1 else -1, 0, 0))
    end = y + way * 7 * RUN
    under = z - 8 * RISE - .12
    mid, low = (y + end) / 2, (z - RISE - .12 + under) / 2
    for a, b, za, zb in ((y, mid, z - RISE - .12, low), (mid, end, low, under)):
        quad(p, [(x0, a, za), (x1, a, za), (x1, b, zb), (x0, b, zb)], "wall_white_dk", (0, 0, -1))


def slab(p, x0, x1, y0, y1, z, edge, rng):
    """Landing: terrazzo on top, plaster below, a raw concrete edge."""
    terrazzo(p, x0, x1, y0, y1, rng, .45, ("stone_lt", "kerb"), chips=6, z=z, under=(0, 0, .06 * (y0 == SY0), 0))
    n = 3
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        quad(p, [(a, y0, z - .18), (b, y0, z - .18), (b, y1, z - .18), (a, y1, z - .18)], "wall_white_dk", -UP)
    y, look = edge
    quad(p, [(x0, y, z - .30), (x1, y, z - .30), (x1, y, z), (x0, y, z)], "stone_dk", (0, look, 0))


def stairs():
    """One storey of stairs, from the landing at z = 0 down to the next one."""
    p = Part()
    rng = random.Random(8)
    slab(p, SX0, SX1, SY0, EDGE, 0, (EDGE, 1), rng)
    slab(p, SX0, SX1, TURN, SY1, -STOREY / 2, (TURN, -1), rng)
    flight(p, WELL[1], SX1, EDGE, 1, 0, WELL[1])
    flight(p, SX0, WELL[0], TURN, -1, -STOREY / 2, WELL[0])

    # Walls: cold white, with an oil-paint dado that climbs with the steps.
    white = COLD[1]
    span = lambda a, b, n: [a + (b - a) * i / n for i in range(n + 1)]
    ys = [SY0, SY0 + .85, EDGE, EDGE + .95, TURN, SY1]
    for x, look in ((SX0, 1), (SX1, -1)):
        for a, b in zip(ys, ys[1:]):
            for c, d in zip(span(-STOREY, 0, 4), span(-STOREY, 0, 4)[1:]):
                quad(p, [(x, a, c), (x, b, c), (x, b, d), (x, a, d)], white, (look, 0, 0))
    m = face_of((SX1, SY0), (SX0, SY0))
    o = hole((SX1, SY0), (SX0, SY0), STAIRS)
    us, zs = [0, .75, o[0], o[1], SX1 - SX0], [-STOREY, LINE - STOREY, STAIRS[2] - STOREY, 0]
    for a, b in zip(us, us[1:]):
        for c, d in zip(zs, zs[1:]):
            if not (o[0] <= a and b <= o[1] and d <= STAIRS[2] - STOREY + 1e-6):
                p.face([m @ V(q) for q in ((a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0))], COLD[0] if d <= LINE - STOREY + 1e-6 else white)
    # North wall, shifted half a storey so that its window is whole.
    half = STOREY / 2
    north = ((SX0, SY1), (SX1, SY1))
    light = (.78, 1.94, -half + 1.62, -half + 2.14)
    m = face_of(*north)
    us, zs = [0, light[0], light[1], SX1 - SX0], [-half, LINE - half, light[2], light[3], half]
    for a, b in zip(us, us[1:]):
        for c, d in zip(zs, zs[1:]):
            if (a, c) != (light[0], light[2]):
                p.face([m @ V(q) for q in ((a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0))], COLD[0] if d <= LINE - half + 1e-6 else white)
    window(p, m, light, 3, 0, False, .22, pane=("canvas", GLOW))
    for i in range(1, 8):
        u = light[0] + (light[1] - light[0]) * i / 8
        rod(p, [m @ V((u, light[2], -.045)), m @ V((u, light[3], -.045))], .011, "iron", 4)

    def dado(x, look, points):
        for (a, za), (b, zb) in zip(points, points[1:]):
            if a == b:
                continue
            quad(p, [(x + look * .002, a, za), (x + look * .002, b, zb), (x + look * .002, b, zb + LINE), (x + look * .002, a, za + LINE)], COLD[0], (look, 0, 0))
        for (a, za), (b, zb) in zip(points, points[1:]):
            lo, hi = (LINE - .02, LINE + .025) if a != b else (0, 0)
            quad(p, [(x + look * .0035, a, za + lo), (x + look * .0035, b, zb + lo), (x + look * .0035, b, zb + hi), (x + look * .0035, a, za + hi)] if a != b else
                 [(x + look * .0035, a - .02, min(za, zb) + LINE), (x + look * .0035, a + .025, min(za, zb) + LINE), (x + look * .0035, a + .025, max(za, zb) + LINE + .02), (x + look * .0035, a - .02, max(za, zb) + LINE + .02)], "zocalo_blue", (look, 0, 0))

    dado(SX0, 1, [(SY0, -STOREY), (EDGE, -STOREY), (EDGE, -STOREY + RISE), (TURN, -half), (SY1, -half)])
    dado(SX1, -1, [(SY0, 0), (EDGE, 0), (TURN, -half + RISE), (TURN, -half), (SY1, -half)])
    for a, b, z in (((SX1, SY0), (SX0, SY0), -STOREY), ((SX0, SY1), (SX1, SY1), -half)):
        gaps = [o] if z == -STOREY else []
        place = face_of(a, b)
        for lo, hi in ([(0, o[0] - .09), (o[1] + .09, SX1 - SX0)] if gaps else [(0, SX1 - SX0)]):
            flat(p, place, rect(lo, hi, z + LINE - .02, z + LINE + .025), "zocalo_blue", .0035)

    # Railing in the slot: posts at every step and a wooden handrail that turns.
    ex, wx = WELL[1] - .050, WELL[0] + .050
    rail = .92
    path = [(ex, EDGE - .06, rail), (ex, EDGE + .02, rail), (ex, TURN - .02, rail - 7 * RISE), (ex, TURN + .10, rail - 7 * RISE - .06), (wx, TURN + .10, rail - 7 * RISE - .08),
            (wx, TURN + .02, rail - half), (wx, EDGE - .02, rail - half - 7 * RISE), (wx, EDGE - .06, rail - half - 7 * RISE)]
    for a, b in ((path[:4], None), (path[4:], None)):
        p.sweep([(-.030, -.016), (.030, -.016), (.034, .008), (.018, .026), (-.018, .026), (-.034, .008)], a, "wood", up=(0, 0, 1))
    block(p, (wx - .034, ex + .034), (TURN + .068, TURN + .132), (rail - 7 * RISE - .092, rail - 7 * RISE - .034), "wood", .008)
    for i in range(8):
        for x, y, z in ((ex, EDGE + .135 + (i - .0) * RUN, -(i + 1) * RISE), (wx, TURN - .135 - i * RUN, -half - (i + 1) * RISE)):
            if i == 7:
                continue
            top = z + rail + RISE / 2 - .012
            block(p, (x - .011, x + .011), (y - .011, y + .011), (z - .10, top), "iron", 0)
    for x, z in ((ex, 0), (wx, -STOREY)):
        block(p, (x - .028, x + .028), (EDGE - .060, EDGE - .004), (z - .14, z + rail + .040), "iron_lt", .006)
    for x in (ex, wx):
        low = -half
        block(p, (x - .024, x + .024), (TURN + .070, TURN + .118), (low, low + 1.02), "iron_lt", .006)
    for a, b in ((path[1], path[2]), (path[5], path[6])):
        rod(p, [V(a) - V((0, 0, .46)), V(b) - V((0, 0, .46))], .012, "iron", 4)
    # Risers of the water and the fire main in the far corner.
    for x, y, r, c in ((SX1 - .10, SY1 - .10, .055, "stone"), (SX1 - .24, SY1 - .07, .030, "bus_red")):
        pipe(p, [(x, y, -half), (x, y, half - .18)], r, c, [((x, y, -half + .5), "Z"), ((x, y, half - .6), "Z")])
    return p


def storey_number(n, tall=.86):
    p = Part()
    text(p, str(n), tall, Matrix(), TONE[n][2], 1.75, lift=.004)
    return p


def stair_ends():
    """What closes the well: the gate to the storeys above, the dark over it and, at
    the foot, the cleaner's cupboard under the last flight."""
    p = Part()
    top, cap = STOREY, STOREY + STOREY / 2
    for a, b, look in (((SX0, SY0), (SX0, SY1), (1, 0, 0)), ((SX1, SY0), (SX1, SY1), (-1, 0, 0)), ((SX0, SY0), (SX1, SY0), (0, 1, 0))):
        quad(p, [(*a, top), (*b, top), (*b, cap), (*a, cap)], "inside", look)
    quad(p, [(SX0, SY0, cap), (SX1, SY0, cap), (SX1, SY1, cap), (SX0, SY1, cap)], "inside", -UP)
    # Gate across the way up, chained; the storeys above are nobody's now.
    x0, x1, y, h = SX0 + .02, WELL[0] + .03, EDGE - .10, 2.24
    k = .036
    for xs in ((x0, x0 + k), (x1 - k, x1)):
        block(p, xs, (y - .018, y + .018), (.02, h), "iron_lt", .005)
    for z in (.10, 1.06, h - k):
        block(p, (x0 + k, x1 - k), (y - .014, y + .014), (z, z + k), "iron_lt", .004)
    for i in range(1, 9):
        x = x0 + (x1 - x0) * i / 9
        block(p, (x - .010, x + .010), (y - .010, y + .010), (.10, h - .02), "iron")
        p.lathe([(.016, h), (.022, h + .03), (0, h + .10)], 4, (x, y, 0), "iron", caps=(True, False))
    q = sign("PASO CERRADO", .72, .16, "yellow", "ink")
    p.add(q, frame(((x0 + x1) / 2, y - .020, 1.42), (1, 0, 0), UP) @ spin(-4))
    chain = [(x1 - .02, y - .035, 1.00), (x1 - .07, y - .050, .93), (x1 - .15, y - .045, .96), (x1 - .22, y - .03, 1.04)]
    rod(p, chain, .013, "chrome", 5)
    p.add(apto.padlock(), Matrix.Translation((x1 - .10, y - .075, .955)) @ spin(80))
    # Foot of the stairs.
    z = GROUND
    rng = random.Random(4)
    terrazzo(p, SX0, SX1, SY0, EDGE, rng, .45, ("stone_lt", "kerb"), chips=6, z=z)
    a, b, y, up = WELL[0], SX1, EDGE, z + STOREY - .30
    m = frame((a, y, z), (1, 0, 0), UP)                     # it looks at whoever comes in from the lobby
    for us in ((0, ASEO[0]), (ASEO[1], b - a)):              # on both sides of the cupboard's door
        for z0, z1, c in ((0, LINE, COLD[0]), (LINE, STOREY - .30, COLD[1])):
            flat(p, m, rect(*us, z0, z1), c, 0)
        flat(p, m, rect(*us, LINE - .02, LINE + .025), "zocalo_blue", .0035)
    flat(p, m, rect(*ASEO, STOREY - .30), COLD[1], 0)
    low = lambda c: z + STOREY - .30 - (c - y) / RUN * RISE
    for c, d in ((y, (y + TURN) / 2), ((y + TURN) / 2, TURN)):
        quad(p, [(a, c, z), (a, d, z), (a, d, low(d)), (a, c, low(c))], COLD[1], (-1, 0, 0))
        quad(p, [(a, c, low(c)), (a, d, low(d)), (WELL[1], d, low(d)), (WELL[1], c, low(c))], "wall_white_dk", UP)
    quad(p, [(a, TURN, z), (a, SY1, z), (a, SY1, low(TURN)), (a, TURN, low(TURN))], "inside", (-1, 0, 0))
    quad(p, [(SX0, TURN, z), (SX1, TURN, z), (SX1, TURN, low(TURN)), (SX0, TURN, low(TURN))], "inside", (0, -1, 0))
    cupboard(p)
    for us in ((.265, .34), (1.08, 1.155)):
        p.add(boxed(us, (0, 2.07), (0, .030), "wood"), m)
    p.add(boxed((.34, 1.08), (1.99, 2.07), (0, .030), "wood"), m)
    # Mop and bucket, as if she would be back in a minute; clear of the leaf when it opens.
    p.add(apto.bucket("yellow", True), at(SX1 - .16, EDGE - .30, z, 20))
    rod(p, [(SX1 - .18, EDGE - .30, z + .10), (SX1 - .05, EDGE - .05, z + 1.42)], .013, "plank_lt", 6)
    p.lathe([(.085, 0), (.070, .07), (.022, .14)], 9, (SX1 - .175, EDGE - .305, z + .13), "canvas", colors=["shirt_dk", "canvas"])
    return p


def boxed(us, vs, ns, color, chamfer=.005):
    p = Part()
    block(p, us, vs, ns, color, chamfer)
    return p


# -- furniture of the neighbours ---------------------------------------------------
def drawers(w, d, h, rows, colors=("wood", "wood_lt", "wood_dk"), missing=()):
    """Chest with its back at y = 0 and its front towards -y."""
    p = Part()
    p.box((w, d, h - .06), (0, -d / 2, .06 + (h - .06) / 2), colors[0], .010)
    p.box((w + .03, d + .015, .028), (0, -d / 2 - .004, h), colors[2], .008)
    for x in (-1, 1):
        p.box((.05, d - .04, .06), (x * (w / 2 - .04), -d / 2, .03), colors[2])
    step = (h - .10) / rows
    for i in range(rows):
        z = .075 + step * (i + .5)
        if i in missing:
            p.box((w - .06, .010, step - .03), (0, -d - .001, z), "ink")
            continue
        p.box((w - .05, .020, step - .022), (0, -d - .006, z), colors[1], .006)
        for x in (-1, 1) if w > .5 else (0,):
            p.lathe([(.009, 0), (.018, .018), (0, .026)], 6, (x * w * .27, -d - .015, z), "chrome", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    return p


def wardrobe(w=.98, d=.50, h=1.92, colors=("wood", "wood_lt", "wood_dk"), ajar=0):
    p = Part()
    p.box((w, d, h - .06), (0, -d / 2, .06 + (h - .06) / 2), colors[0], .012)
    p.box((w + .05, d + .03, .05), (0, -d / 2 - .008, h), colors[2], .010)
    p.box((w - .06, d - .05, .06), (0, -d / 2, .03), colors[2])
    for s in (-1, 1):
        q = leaf(w / 2 - .02, h - .16, [(.08, h * .42), (h * .47, h - .25)], (colors[2], colors[0], colors[1]), .026, .060, (1,))
        p.add(q, frame((-w / 2 + .012 if s < 0 else .008, -d - .010, .09), (1, 0, 0), UP))
        p.lathe([(.008, 0), (.017, .018), (0, .026)], 6, (s * .035, -d - .024, h * .46), "chrome", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    return p


def mattress(w=.90, l=1.86, t=.17, color=("canvas", "wall_blue")):
    """Standing on its long edge along x, stripes on both faces."""
    p = Part()
    p.box((l, t, w), (0, 0, w / 2), color[0], .035)
    for s in (-1, 1):
        for i in range(7):
            z = w * (i + .75) / 7.5
            quad(p, [(-l / 2 + .05, s * (t / 2 + .002), z - .012), (l / 2 - .05, s * (t / 2 + .002), z - .012), (l / 2 - .05, s * (t / 2 + .002), z + .012), (-l / 2 + .05, s * (t / 2 + .002), z + .012)], color[1], (0, s, 0))
    return p


def plain_table(w, d, h, top="wood_lt", leg="wood"):
    p = Part()
    p.box((w, d, .035), (0, 0, h - .0175), top, .008)
    p.box((w - .14, d - .14, .07), (0, 0, h - .07), leg)
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((.052, .052, h - .035), (x * (w / 2 - .06), y * (d / 2 - .06), (h - .035) / 2), leg, .006, taper=(1.25, 1.25))
    return p


def suitcase(color="wool", strap="wood_dk", w=.56, h=.38, d=.18):
    p = Part()
    p.box((w, d, h), (0, 0, h / 2), color, .022)
    for x in (-1, 1):
        p.box((.035, d + .010, h + .006), (x * w * .28, 0, h / 2), strap, .004)
    rod(p, [(-.06, 0, h - .004), (-.05, 0, h + .030), (.05, 0, h + .030), (.06, 0, h - .004)], .009, strap, 5)
    return p


GAP = (SY0 + .370, SY0 + 1.260, 1.365)                        # way under the barricade: y, y, height


def rest(p, q, x, y, z, turn):
    """Set a part down on z, however it is turned."""
    m = turn.to_4x4()
    low = min((m @ v.co).z for v in q.bm.verts)
    p.add(q, Matrix.Translation((x, y, z - low)) @ m)


def barricade():
    """The neighbours of the third storey tried to shut themselves in: their own fire
    door lies across two piles of furniture and carries the rest. One gets through
    underneath, on bent knees. In the landing's own space; its door is a linked mesh."""
    p = Part()
    rng = random.Random(33)
    x = 9.20
    # Pile against the wall and pile against the railing.
    p.add(drawers(.86, .35, 1.02, 3, missing=(1,)), at(x, SY0 + .005, 0, 180))
    p.add(suitcase("zocalo_red", "wood_dk", .60, .30, .30), at(x - .02, SY0 + .185, 1.036, 3))
    small = drawers(.36, .29, .52, 2, ("blue_wood", "blue_wood_lt", "blue_wood_dk"))
    p.add(small, at(8.70, EDGE - .060, 0, 0))
    p.add(drawers(.35, .28, .50, 2, ("wall_ochre", "yellow_lt", "wall_ochre_dk")), at(8.715, EDGE - .070, .535, 3))
    p.add(calle.carton(), at(8.70, EDGE - .21, 1.050, 88) @ Matrix.Diagonal((.62, .92, 1.0, 1)))
    # On the fire door: a table with its legs in the air, chairs caught in them, a mattress.
    z = GAP[2] + .055
    p.add(plain_table(1.22, .78, .74), Matrix.Translation((x + .04, SY0 + .87, z + .742)) @ spin(94) @ spin(180, "X"))
    rest(p, wooden_chair(1, "canvas_red", "wood_dk"), 8.98, SY0 + .47, z, spin(155) @ spin(152, "X"))
    rest(p, wooden_chair(.95, "plank", "green_wood"), 9.12, SY0 + 1.47, z, spin(-62) @ spin(76, "Y"))
    p.add(wooden_chair(.72, "canvas_red", "wall_ochre"), Matrix.Translation((8.92, SY0 + 1.00, z + .07)) @ spin(-78))
    p.add(mattress(.88, 1.72, .15), Matrix.Translation((9.66, SY0 + .91, z + .02)) @ spin(91) @ spin(9, "X"))
    p.add(calle.crate(), Matrix.Translation((9.08, SY0 + .25, z + .045)) @ spin(8))
    p.add(apto.television(), Matrix.Translation((9.24, SY0 + 1.75, z + .008)) @ spin(-96))
    # Bedsheets knotted into a rope hold it all to the railing.
    rod(p, [(8.60, EDGE - .03, .80), (8.72, EDGE - .02, 1.18), (8.68, EDGE - .06, z + .02), (8.90, SY0 + 1.31, z + .40), (9.10, SY0 + 1.17, z + .62)], .022, "rosado", 6)
    for q in ((8.72, EDGE - .02, 1.18), (8.90, SY0 + 1.31, z + .40)):
        p.lathe([(0, -.045), (.042, -.012), (.042, .012), (0, .045)], 6, q, "canvas", caps=(False, False))
    # Cans on a string along the pile: whoever touches it is heard.
    rod(p, [(8.60, EDGE - .36, 1.20), (8.62, EDGE - .30, .98), (8.60, EDGE - .16, .92), (8.60, EDGE - .04, 1.00)], .004, "canvas", 3)
    for y, h, c in ((EDGE - .30, .90, "steel"), (EDGE - .18, .84, "canvas_red"), (EDGE - .07, .89, "steel")):
        p.lathe([(.032, 0), (.032, .085)], 8, (8.60, y, h - .04), c)
    # The way through is marked for those who come from either side, and a storm
    # lantern burns behind it, so that the hole is the brightest thing here.
    for m in (frame((8.757, (GAP[0] + GAP[1]) / 2, z + .035), (0, -1, 0), UP), frame((9.42, SY0 + 2.202, z + .035), (-1, 0, 0), UP)):
        q = Part()
        q.box((.66, .25, .014), (0, 0, .007), "card", .003)
        for i, words in enumerate(("PASE", "AGACHADO")):
            hand(q, words, .058, Matrix.Translation((-.080, .052 - i * .096, .0150)), "ink", rng, 1.35)
        flat(q, Matrix.Translation((.255, 0, .0150)), [(-.022, .095), (.022, .095), (.022, -.010), (.060, -.010), (0, -.100), (-.060, -.010), (-.022, -.010)], "canvas_red", .0005)
        p.add(q, m)
    p.add(lantern(), at(9.70, SY0 + .47, 0, 40))
    # Behind the hole a bed sheet catches its light and says where the stairs go on.
    y0, y1 = SY0 + .60, SY0 + 1.58
    m = frame((SX1, (y0 + y1) / 2, .70), (0, -1, 0), UP)
    l = (y1 - y0) / 2
    flat(p, m, [(-l, -.56), (-l * .3, -.60), (l * .4, -.55), (l, -.59), (l * .98, .56), (0, .53), (-l * .98, .56)], "plate", .016)
    hand(p, "SALIDA", .15, m @ Matrix.Translation((.02, .25, .018)), "canvas_red", rng, 1.5)
    flat(p, m, [(.30, -.27), (.30, -.13), (-.10, -.13), (-.10, -.01), (-.38, -.20), (-.10, -.39), (-.10, -.27)], "canvas_red", .018)
    # Tape along the edge of the door overhead.
    edge = frame((8.752, (GAP[0] + GAP[1]) / 2, GAP[2] + .028), (0, -1, 0), UP)
    for i in range(8):
        a = -.45 + i * .1125
        flat(p, edge, [(a, -.026), (a + .1125, -.026), (a + .1125, .026), (a, .026)], ("yellow_lt", "ink")[i % 2], .001)
    # An arrow in road paint on the landing, seen from the flight above.
    y = (GAP[0] + GAP[1]) / 2
    m = Matrix.Translation((7.86, y, 0))
    flat(p, m, rect(0, .20, -.075, .075), "yellow_lt", .0026)
    flat(p, m, rect(.25, .62, -.075, .075), "yellow_lt", .0026)
    flat(p, m, [(.58, -.225), (.96, 0), (.58, .225)], "yellow_lt", .0030)
    # Yellow tape on both piles frames the hole.
    for y0, y1, top in ((SY0 + .02, GAP[0] - .012, 1.02), (GAP[1] + .040, EDGE - .06, 1.03)):
        for k in range(5):
            lo = .10 + k * (top - .14) / 5
            x = 8.768 if y0 < GAP[0] else 8.516 if lo < .48 else 8.532        # each on the face of its own piece
            quad(p, [(x, y0, lo), (x, y0 + .055, lo), (x, y0 + .055, lo + .10), (x, y0, lo + .10)], ("yellow_lt", "ink")[k % 2], (-1, 0, 0))
    return p


def lantern():
    """Storm lantern, lit."""
    p = Part()
    p.lathe([(.078, 0), (.082, .015), (.070, .055), (.040, .070)], 9, (0, 0, 0), "canvas_red")
    p.lathe([(.040, .070), (.058, .110), (.056, .165), (.036, .205)], 9, (0, 0, 0), "lamp", slot=GLOW, caps=(False, False))
    p.lathe([(.046, .200), (.050, .215), (.032, .250), (.034, .262), (0, .272)], 9, (0, 0, 0), "canvas_red")
    for s in (-1, 1):
        rod(p, [(s * .070, 0, .030), (s * .086, 0, .10), (s * .080, 0, .20), (s * .036, 0, .245)], .008, "zocalo_red", 5)
    rod(p, [(-.076, 0, .19), (-.060, .03, .33), (0, .04, .365), (.060, .03, .33), (.076, 0, .19)], .005, "steel", 4)
    return p


# -- storeys that can only be glimpsed ---------------------------------------------
def static_door(p, o, side, colors, words, far=False):
    """A shut door that never opens: one face only; painted panels if nobody gets near."""
    w, h = .984, 2.13
    if far:
        q = Part()
        q.box((w, h, .046), (w / 2, h / 2, 0), colors[1])
        for lo, hi in PANELS if words else [(.17, 2.00)]:
            flat(q, Matrix(), rect(.12, w - .12, lo, hi), colors[2], .0245)
    else:
        q = leaf(w, h, PANELS if words else [(.17, 2.00)], colors, .046, .115, (1,))
    knob(q, w - .062, 1.06, .023, "chrome")
    if words:
        q.add(number(words), Matrix.Translation((w / 2, 1.72, .024)))
    else:
        put(q, sign("BASURAS", .62, .16, "yellow", "ink"), Matrix(), w / 2, 1.62, .012)
    p.add(q, frame((o[0] + .008, HY1 + .063, .010), (1, 0, 0), UP) if side > 0 else frame((o[1] - .008, HY0 - .063, .010), (-1, 0, 0), UP))


STEEL = ("iron", "steel_dk", "zocalo_grey")                     # doors of the rubbish rooms


def lift_shut(p, storey):
    lift_front(p, storey, False)
    for s in (-1, 1):
        q = lift_leaf(s)
        p.add(q, at(CX + s * .265, HY1 + .080))


def bouquet(p, m, colors, rng, n=5, wrap="paper"):
    """Cut flowers in paper, lying down along +x."""
    p.loft([[m @ V((0, .012 * math.cos(a), .030 + .012 * math.sin(a))) for a in [math.tau * i / 6 for i in range(6)]], [m @ V((.20, .070 * math.cos(a), .055 + .050 * math.sin(a))) for a in [math.tau * i / 6 for i in range(6)]]], wrap, caps=(True, False))
    for i in range(n):
        a = math.tau * i / n
        c = V((.235 + rng.uniform(-.02, .03), .045 * math.cos(a), .058 + .036 * math.sin(a)))
        p.lathe([(0, -.030), (.034, .0), (.026, .020), (0, .012)], 6, m @ c, colors[i % len(colors)], turn=m.to_3x3() @ Matrix.Rotation(math.pi / 2, 3, "Y"), caps=(False, False))
    for s in (-1, 1):
        p.face([m @ V(q) for q in ((.16, 0, .058), (.27, s * .10, .050), (.21, s * .075, .040))], "leaf_dk")


def hall_4():
    """Somebody was mourned here: a sealed door, flowers, and candles still burning."""
    p = Part()
    rng = random.Random(41)
    hall_shell(p, 4, rng, shut=(D502, D503, CHUTE))
    lift_shut(p, 4)
    end_window(p, rng, 3)
    static_door(p, D502, -1, ("wood_dk", "wall_terra_dk", "wall_terra"), "402", True)
    static_door(p, D503, 1, ("green_wood_dk", "green_wood", "green_wood_lt"), "403")
    static_door(p, CHUTE, 1, STEEL, "", True)
    south = face_of(*SOUTH)
    us = lambda x: HX1 - x
    c = sum(D501[:2]) / 2
    put(p, printed(.25, .30, "SELLADO", ("SECRETARÍA", "DE SALUD", "DÍA 9"), "canvas_red", tall=.034, tack="tape"), south, us(c + .79), 1.52, .004, -2)
    # On the floor, beside the door so that one can get in: flowers, fresh once, his
    # photograph and six candles.
    x0, y = ALTAR, HY0 + .10
    for i, (x, dy, turn, colors) in enumerate(((-.36, .10, 84, ("canvas", "plate")), (.36, .08, 96, ("flower_pink", "canvas")), (.02, .34, 96, ("yellow_lt", "wall_ochre")))):
        bouquet(p, at(x0 + x, y + dy, .004, turn), colors, rng)
    p.add(first_day(), frame((x0, HY0 + .115, .245), (-1, 0, 0), V((0, -.30, 1))))
    for x, dy, h, lit in ((-.27, .22, .16, True), (.27, .20, .13, True), (-.19, .36, .07, True), (.21, .37, .05, True), (.40, .36, .045, False), (-.33, .37, .035, False)):
        p.add(candle(h, .021, True, lit), at(x0 + x, y + dy, 0, x * 700))
    for i in range(12):                                            # wax and petals
        flat(p, at(c + rng.uniform(-.45, .55), HY0 + rng.uniform(.38, .75), .002, rng.uniform(0, 360)), [(-.016, 0), (0, -.010), (.018, 0), (0, .010)], ("canvas", "flower_pink", "yellow_lt")[i % 3], .001)
    # A walking stick against the wall, whoever it belonged to, and the wreath they sent.
    x = c + 1.30
    rod(p, [(x, HY0 + .16, .0), (x, HY0 + .035, .84), (x, HY0 + .06, .90), (x, HY0 + .13, .88)], .012, "wood_dk", 6)
    p.add(wreath(), at(8.62, HY0 + .01, 0, 180))
    # West wing: boards at the height of a chest and, over them, what they were hiding.
    x, y0, y1 = FRAMES[1], HY0 + .09, HY1 - .09
    for i in range(6):
        a = y0 + (y1 - y0) * i / 6
        block(p, (x - .011, x + .011), (a + .003, a + (y1 - y0) / 6 - .003), (0, (1.20, 1.13, 1.24, 1.16, 1.08, 1.21)[i]), ("plank", "plank_lt", "plank_dk")[(i * 2) % 3], .004)
    for z in (.22, .92):
        block(p, (x + .011, x + .049), (y0, y1), (z, z + .09), "plank_dk", .005)
    m = frame((x + .052, (y0 + y1) / 2, 0), (0, 1, 0), UP)
    put(p, sign("CUARENTENA", .98, .22, "yellow", "ink"), m, 0, .62, 0, 1.5)
    for v, turn in ((1.72, 5), (2.02, -7)):                        # tape from pier to pier over the boards
        q = m @ Matrix.Translation((0, v, -.05)) @ spin(turn)
        for s in (q, q @ spin(180, "Y")):
            flat(p, s, rect(-.86, .86, -.038, .038), "yellow_lt", .002)
        for k in range(6):
            e = -.72 + k * .29
            flat(p, q, [(e - .055, -.038), (e - .005, -.038), (e + .055, .038), (e + .005, .038)], "ink", .0034)
    p.add(cot(), at(.30, HY0 + .42, 0, 0))
    p.add(drip_stand(), at(1.32, HY0 + .34, 0, 30))
    p.add(wooden_chair(1, "plank", "wood"), at(-.95, HY1 - .55, 0, -62))
    # 403 stopped taking in the papers.
    for i in range(3):
        p.add(calle.newspaper(70 + i), at(sum(D503[:2]) / 2 + .10 * (i - 1), HY1 - .32 - .05 * (i % 2), .002 + .010 * i, 20 * i - 14) @ Matrix.Scale(.7, 4))
    meters(p, 4, 6.20, ("40718", "11930", "66052"), 0)
    for x in (.80, 5.78, 10.40):
        p.add(tube_lamp(False), at(x, HYM, CEIL))
    return p


def cot():
    """Folding camp bed along x, stripped, with its blanket on the floor."""
    p = Part()
    for y in (-.33, .33):
        rod(p, [(-.92, y, .40), (.92, y, .40)], .018, "steel", 6)
        for x in (-.70, 0, .70):
            rod(p, [(x - .10, y, 0), (x + .02, y, .40)], .013, "steel_dk", 5)
    p.box((1.80, .64, .05), (0, 0, .425), "canvas", .015)
    p.box((.34, .52, .11), (-.70, 0, .50), "plate", .035)
    p.add(garment("wall_blue", 11, .70), at(.55, .56, 0, 30))
    return p


def drip_stand():
    p = Part()
    for a in (90, 210, 330):
        rod(p, [(0, 0, .10), (.22 * math.cos(math.radians(a)), .22 * math.sin(math.radians(a)), .02)], .012, "steel_dk", 5)
    rod(p, [(0, 0, .08), (0, 0, 1.78)], .012, "steel", 6)
    rod(p, [(-.12, 0, 1.72), (-.10, 0, 1.78), (.10, 0, 1.78), (.12, 0, 1.72)], .008, "steel", 5)
    p.box((.12, .035, .20), (.11, 0, 1.60), "glass_lt", .015)
    rod(p, [(.11, 0, 1.50), (.10, .04, 1.10), (.03, .06, .80), (.05, .10, .52)], .005, "plate", 4)
    return p


def hall_3():
    """Behind the barricade there is another one, on each side."""
    p = Part()
    rng = random.Random(31)
    x0, x1 = CAMP
    hall_shell(p, 3, rng, x0, x1, shut=(D501, D503))
    static_door(p, D501, -1, ("wood_dk", "wall_ochre_dk", "wall_ochre"), "301")
    static_door(p, D503, 1, ("zocalo_blue", "blue_wood", "blue_wood_lt"), "303", True)
    lift_shut(p, 3)
    # East: wardrobes side by side with mattresses on top, in front of the window.
    p.add(wardrobe(.94, .52, 1.94), at(x1 - .02, HY0 + .49, 0, -90))
    p.add(wardrobe(.88, .48, 1.80, ("green_wood", "green_wood_lt", "green_wood_dk")), at(x1 - .02, HY1 - .46, 0, -90))
    p.add(mattress(.70, 1.80, .18, ("canvas", "canvas_red")), Matrix.Translation((x1 - .36, HYM - .01, 1.96)) @ spin(90) @ spin(-6, "X"))
    p.add(apto.armchair(), at(x1 - 1.05, HY1 - .52, 0, -104))
    p.add(calle.carton(), at(x1 - 1.62, HY1 - .32, 0, 20))
    p.add(calle.carton(), at(x1 - 1.60, HY1 - .30, .305, 64))
    # West: a bed on end, a chest of drawers and a door taken off its hinges.
    q = leaf(.90, 2.05, [(.14, .92), (1.06, 1.90)], ("wood_dk", "wood", "wood_lt"), .044, .10)
    p.add(q, Matrix.Translation((x0 + .30, HY1 - .06, .0)) @ spin(-90) @ spin(90, "X") @ spin(4))
    p.add(mattress(1.02, 1.95, .20), Matrix.Translation((x0 + .22, HY0 + .50, 0)) @ spin(90) @ spin(90, "Y") @ Matrix.Translation((-.98, 0, -.51)))
    p.add(drawers(.90, .42, .92, 4), at(x0 + .34, HYM + .07, 0, 90))
    p.add(wooden_chair(1, "plank", "wood_dk"), Matrix.Translation((x0 + .52, HYM - .05, .94)) @ spin(40))
    p.add(calle.crate(), at(x0 + .58, HYM + .47, .94, 12))
    # Their camp by the lift: mattresses on the floor, empty tins, a pot on bricks.
    p.add(mattress(.72, 1.80, .16, ("canvas", "wool_lt")), Matrix.Translation((3.35, HY0 + .05, .08)) @ spin(-90, "X"))
    p.box((.36, .52, .10), (2.70, HY0 + .46, .22), "wall_blue", .035, turn=Matrix.Rotation(.12, 3, "Z"))
    p.add(garment("wool", 21, .80), at(3.75, HY0 + .48, .165, 80))
    for i, (x, y, c) in enumerate(((4.86, .20, "steel"), (4.97, .27, "canvas_red"), (4.84, .34, "steel"), (5.06, .16, "steel"))):
        p.lathe([(.036, 0), (.036, .098)], 9, (x, HY0 + y, 0), c)
    for s in (-1, 1):
        p.box((.22, .10, .08), (5.42, HY0 + .34 + s * .12, .04), "clay", .006, turn=Matrix.Rotation(.1 * s, 3, "Z"))
    p.lathe([(.10, 0), (.155, .04), (.160, .13), (.148, .13), (.140, .05)], 11, (5.42, HY0 + .34, .082), "steel_dk")
    # Three candles still burn: whoever lit them cannot be far.
    for x, y, z, h in ((4.42, HY0 + .22, 0, .13), (4.55, HY0 + .34, 0, .08), (x0 + .48, HYM + .22, .935, .11)):
        p.add(candle(h, .024, True, True), at(x, y, z, x * 90))
    # What one of them could not leave at home, and the chest that it keeps shut.
    p.add(cuckoo(), CUCKOO)
    p.add(written(.54, .22, ("LA LLAVE LA TIENE EL CUCÚ", "SALE A LA HORA", "EN QUE NOS ENCERRARON"), random.Random(17), tall=.030), CUCKOO @ Matrix.Translation((0, -.615, .002)) @ spin(-1.5))
    p.add(chest(), CHEST)
    # Loose sheets, bottles, and tally marks: they counted fourteen days.
    m = face_of(*SOUTH) @ Matrix.Translation((HX1 - 8.45, 1.45, 0))
    for i in range(14):
        k, g = i % 5, i // 5
        u = g * .26 + k * .040
        if k < 4:
            flat(p, m, [(u - .004, -.07), (u + .005, -.07), (u + .007, .07), (u - .002, .07)], "ink", .003)
        else:
            flat(p, m, [(u - .18, -.045), (u - .176, -.056), (u - .005, .046), (u - .010, .056)], "ink", .0036)
    for i in range(4):
        p.add(calle.newspaper(40 + i), at(rng.uniform(6.2, 9.2), HY0 + rng.uniform(.4, 1.5), .002, rng.uniform(0, 360)) @ Matrix.Scale(.8, 4))
    for i, (x, y) in enumerate(((7.45, .23), (7.58, .15), (7.36, .13))):
        p.add(apto.bottle("glass_lt", ("canvas_red", "blue_wood_lt", "plate")[i]), at(x, HY0 + y, 0, 40 * i))
    p.add(tube_lamp(True), at(8.13, HYM, CEIL))
    p.add(tube_lamp(False), at(3.20, HYM, CEIL))
    return p


def golosa(p, m):
    """Hopscotch in chalk, as it is drawn in Bogotá, from TIERRA to CIELO, along +y of `m`."""
    s, w = .36, .022
    line = lambda a, b, c, lift=.0025: stroke(p, m, a, b, w, c, lift)
    cells = [(0, 0), (0, 1), (0, 2), (-.5, 3), (.5, 3), (0, 4), (-.5, 5), (.5, 5)]
    chalk = ("plate", "flower_pink", "plate", "glass_lt", "yellow_lt", "plate", "flower_pink", "plate")
    for i, (cx, r) in enumerate(cells):
        x0, x1, y0, y1 = (cx - .5) * s, (cx + .5) * s, r * s, (r + 1) * s
        for k, (a, b) in enumerate((((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))):
            line(a, b, "plate", .0022 + .0003 * k)
        text(p, str(i + 1), s * .50, m @ Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, 0)), chalk[i], 1.25, lift=.0022)
    # Sky, a half circle at the top.
    r, n, y = s, 9, 6 * s
    arc = [(r * math.cos(math.pi * i / n), y + r * .95 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for a, b in zip(arc, arc[1:]):
        line(a, b, "plate")
    text(p, "CIELO", .105, m @ Matrix.Translation((0, y + .15, 0)), "wall_blue", 1.35, lift=.0025)
    text(p, "TIERRA", .085, m @ Matrix.Translation((0, -.085, 0)), "yellow_lt", 1.35, lift=.0025)
    # A sun and a girl beside it, by the same hand.
    q = m @ Matrix.Translation((.56, 6.35 * s, 0))
    flat(p, q, round_points(0, 0, .062, 9), "yellow_lt", .0022)
    for i in range(8):
        a = math.tau * i / 8
        stroke(p, q, (.085 * math.cos(a), .085 * math.sin(a)), (.135 * math.cos(a), .135 * math.sin(a)), .013, "yellow_lt", .0022)


def stroke(p, m, a, b, w, color, lift=.0025):
    a, b = V((*a, 0)), V((*b, 0))
    d = (b - a).normalized()
    s = V((-d.y, d.x, 0)) * w / 2
    e = d * w * .5
    flat(p, m, [tuple(q.xy) for q in (a - e - s, b + e - s, b + e + s, a - e + s)], color, lift)


def bicycle():
    """Small girl's bicycle with training wheels, along x, standing on z = 0."""
    p = Part()
    r, ax = .205, .355
    tyre = [(r - .034, -.013), (r, -.013), (r, .013), (r - .034, .013), (r - .034, -.013)]
    for x in (-ax, ax):
        p.lathe(tyre, 14, (x, 0, r), "ink", axis="Y", caps=(False, False), colors=["steel", "ink", "steel", "steel"])
        for i in range(4):
            a = math.pi * i / 4 + .2
            d = V((math.cos(a), 0, math.sin(a))) * (r - .03)
            rod(p, [V((x, 0, r)) - d, V((x, 0, r)) + d], .0035, "steel", 3)
        p.lathe([(.020, -.028), (.020, .028)], 6, (x, 0, r), "steel_dk", axis="Y")
    pink = "flower_pink"
    crank, seat, head = V((-.045, 0, .215)), V((-.135, 0, .46)), V((.235, 0, .50))
    for a, b, t in ((crank, head - V((0, 0, .06)), .019), (crank, seat, .016), (seat - V((0, 0, .05)), head, .015)):
        rod(p, [a, b], t, pink, 6)
    for s in (-1, 1):
        rod(p, [(-ax, s * .030, r), (seat.x + .01, s * .012, .43)], .009, pink, 5)
        rod(p, [(-ax, s * .030, r), (crank.x, s * .016, crank.z)], .009, pink, 5)
        rod(p, [(ax, s * .030, r), (head.x + .01, s * .020, .45)], .011, "plate", 5)
        # Training wheels on their brackets.
        rod(p, [(-ax, s * .030, r), (-ax - .01, s * .125, .13), (-ax - .01, s * .135, .055)], .008, "steel", 5)
        p.lathe([(.055, -.013), (.055, .013)], 9, (-ax - .01, s * .152, .055), "plate", axis="Y")
        # Pedals and streamers.
        p.box((.07, .055, .018), (crank.x + s * .075, s * .080, crank.z + s * .045), "ink", .004)
        for k, c in enumerate(("lila", "yellow_lt", "wall_blue")):
            tip = V((.10 - .02 * k, s * (.235 + .02 * k), .45 + .02 * k))
            p.face([V((.185, s * .215, .60)), V((.185, s * .215, .585)), tip], c)
            p.face([tip - V((.001, 0, .001)), V((.184, s * .215, .584)), V((.184, s * .215, .599))], c)
    rod(p, [crank + V((-.075, -.05, -.045)), crank + V((0, -.04, 0)), crank + V((0, .04, 0)), crank + V((.075, .05, .045))], .008, "steel", 5)
    p.lathe([(.050, -.006), (.050, .006)], 9, crank + V((0, -.026, 0)), "steel_dk", axis="Y")
    rod(p, [head - V((0, 0, .07)), head + V((-.012, 0, .10))], .013, "plate", 6)
    rod(p, [(.185, -.21, .60), (.225, -.09, .605), (.225, .09, .605), (.185, .21, .60)], .011, "steel", 6)
    for s in (-1, 1):
        rod(p, [(.170, s * .235, .598), (.197, s * .165, .601)], .017, "lila", 6)
    p.loft([[(-.235, -.060, .485), (-.235, .060, .485), (-.060, .022, .485), (-.060, -.022, .485)], [(-.245, -.068, .520), (-.245, .068, .520), (-.040, .020, .512), (-.040, -.020, .512)]], "plate")
    # Basket with a cloth flower.
    ring = lambda k, z: [(.345 + x * .085 * k, y * .115 * k, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p.loft([ring(.78, .455), ring(1, .585), ring(.93, .585), ring(.74, .470)], "plank_lt", colors=lambda i, j: "plank" if i == 2 else "plank_lt")
    m = frame((.432, 0, .525), (0, 1, 0), UP)
    flat(p, m, star(0, 0, .042, 6, .55), "lila", .004)
    flat(p, m, round_points(0, 0, .014, 6), "yellow_lt", .0055)
    return p


def ball(r=.11):
    p = Part()
    p.lathe([(0, 0), (r * .6, r * .2), (r * .95, r * .68), (r * .95, r * 1.32), (r * .6, r * 1.8), (0, r * 2)], 9, (0, 0, 0), "canvas_red", colors=["canvas_red", "plate", "wall_blue", "plate", "canvas_red"], caps=(False, False))
    return p


def grille(p, x, y0, y1, h=CEIL, color="iron"):
    """Security gate across a hallway, chained in the middle."""
    k = .040
    mid = (y0 + y1) / 2
    for y in (y0 + k / 2, mid - .028, mid + .028, y1 - k / 2):
        block(p, (x - .020, x + .020), (y - k / 2, y + k / 2), (0, h), "iron_lt", .005)
    for z in (.06, 1.02, 2.10, h - k):
        block(p, (x - .015, x + .015), (y0, y1), (z, z + k), "iron_lt", .004)
    n = 12
    for i in range(1, n):
        y = y0 + (y1 - y0) * i / n
        if abs(y - mid) > .05:
            block(p, (x - .009, x + .009), (y - .009, y + .009), (.06, h), color)
    for i in range(n):                                              # a row of rings, as every smith adds
        y = y0 + (y1 - y0) * (i + .5) / n
        p.lathe([(.044, -.008), (.058, -.008), (.058, .008), (.044, .008), (.044, -.008)], 6, (x, y, 1.14 + .058), color, axis="X", caps=(False, False))
    rod(p, [(x + .03, mid - .07, .96), (x + .055, mid - .02, .90), (x + .055, mid + .03, .92), (x + .03, mid + .08, 1.00)], .013, "chrome", 5)
    p.add(apto.padlock(), Matrix.Translation((x + .072, mid, .925)))


def hall_2():
    """Lucía's playground: the hopscotch, her bicycle and a ball that rolled too far."""
    p = Part()
    rng = random.Random(21)
    hall_shell(p, 2, rng, shut=(D502, D501, D503, CHUTE))
    lift_shut(p, 2)
    end_window(p, rng, 0)
    static_door(p, D501, -1, ("zocalo_blue", "blue_wood", "blue_wood_lt"), "201")
    static_door(p, D502, -1, ("zocalo_red", "wall_terra_dk", "wall_terra"), "202", True)
    static_door(p, D503, 1, ("wood_dk", "wood", "wood_lt"), "203", True)
    static_door(p, CHUTE, 1, STEEL, "", True)
    golosa(p, Matrix.Translation((8.72, HYM - .05, 0)) @ spin(-90))
    # The stone on number seven, chalk on the floor.
    p.box((.055, .045, .022), (10.80, HYM + .22, .012), "tile_d", .008)
    for i, (x, y, c) in enumerate(((9.32, .33, "plate"), (9.26, .44, "flower_pink"), (9.40, .47, "yellow_lt"))):
        rod(p, [(x - .03, HY0 + y - .01, .010), (x + .03, HY0 + y + .012, .010)], .009, c, 6)
    p.add(bicycle(), Matrix.Translation((8.10, HY0 + .215, .002)) @ spin(4) @ spin(9, "X"))
    # Security gate at the third portal; nobody ever came back to open it.
    x = FRAMES[2]
    grille(p, x, HY0 + .09, HY1 - .09, CEIL - .16)
    p.add(ball(), at(3.62, HY0 + .52, 0))
    p.add(shoe("canvas_red", "plate", .62), at(2.55, HYM - .10, 0, 40))
    p.add(doormat("HOLA", .62, ("wool_blue", "zocalo_blue", "canvas")), at(sum(D501[:2]) / 2, HY0 + .26, 0, 183))
    p.add(apto.plant(), at(HX0 - .27, NICHE[0] + .28, .46))
    p.box((.36, .90, .08), (HX0 - .22, NICHE[0] + .95, .50), "lila", .03)
    p.add(fuse_box(), FUSES)
    # Her height of a wall: chalk drawings, low down.
    m = face_of(*NORTH) @ Matrix.Translation((9.74 - HX0, .62, 0)) @ Matrix.Scale(.86, 4)
    flat(p, m, apto.heart(-.42, .06, .085), "flower_pink", .003)
    for i, c in enumerate(("canvas_red", "yellow_lt", "cart_green", "wall_blue", "lila")):
        r = .30 - i * .034
        pts = [(r * math.cos(math.pi * k / 8), r * math.sin(math.pi * k / 8) - .12) for k in range(9)]
        for a, b in zip(pts, pts[1:]):
            stroke(p, m, a, b, .026, c, .003 + .0002 * i)
    for u, v in ((.47, .24), (.42, .02)):
        flat(p, m, star(u, v, .055), "yellow_lt", .003)
    for x in (3.20, 5.78, 10.40):
        p.add(tube_lamp(False), at(x, HYM, CEIL))
    return p


# -- lift -----------------------------------------------------------------------------
def shaft():
    """Concrete shaft with its guides; the storeys are painted on its front wall."""
    p = Part()
    x0, x1, y0, y1 = SHAFT
    z0, z1 = GROUND - .55, CEIL + .10
    zs = [z0, *(GROUND + STOREY * i for i in range(5)), z1]
    for a, b in zip(zs, zs[1:]):
        quad(p, [(x0, y0, a), (x0, y1, a), (x0, y1, b), (x0, y0, b)], "stone_dk", (1, 0, 0))
        quad(p, [(x1, y0, a), (x1, y1, a), (x1, y1, b), (x1, y0, b)], "stone_dk", (-1, 0, 0))
        quad(p, [(x0, y1, a), (x1, y1, a), (x1, y1, b), (x0, y1, b)], "stone_dk", (0, -1, 0))
    look = frame((x1, y0, 0), (-1, 0, 0), UP)
    a, b = x1 - LIFT[1], x1 - LIFT[0]
    for i in range(5):
        z = GROUND + STOREY * i
        lo, hi = z0 if i == 0 else z, z1 if i == 4 else z + STOREY
        real = i in (0, 4)
        for r in ((0, a, lo, hi), (b, x1 - x0, lo, hi), (a, b, z + LIFT[2], hi), (a, b, lo, z)):
            if r[3] - r[2] > 1e-6:
                flat(p, look, rect(*r), "stone", 0)
        if real:
            for x, s in ((LIFT[0], 1), (LIFT[1], -1)):
                quad(p, [(x, y0 - .056, z), (x, y0, z), (x, y0, z + LIFT[2]), (x, y0 - .056, z + LIFT[2])], "iron", (s, 0, 0))
            quad(p, [(LIFT[0], y0 - .056, z + LIFT[2]), (LIFT[1], y0 - .056, z + LIFT[2]), (LIFT[1], y0, z + LIFT[2]), (LIFT[0], y0, z + LIFT[2])], "iron", -UP)
        else:
            flat(p, look, rect(a, b, z, z + LIFT[2]), "steel_dk", 0)
            flat(p, look, rect((a + b) / 2 - .008, (a + b) / 2 + .008, z, z + LIFT[2]), "ink", .002)
        text(p, str(i + 1), .34, look @ Matrix.Translation(((a + b) / 2, z + 2.46, 0)), "yellow", 1.6, lift=.003)
    for z, look in ((z0, UP), (z1, -UP)):
        quad(p, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "inside", look)
    for x in (x0 + .03, x1 - .03):
        block(p, (x - .022, x + .022), (CY - .03, CY + .03), (z0, z1), "iron_lt", 0)
        for i in range(10):
            block(p, (min(x, x0), max(x, x0)) if x < CX else (min(x, x1), max(x, x1)), (CY - .10, CY + .10), (GROUND + i * 1.44, GROUND + i * 1.44 + .05), "iron", 0)
    for dx in (-.10, -.04, .04, .10):
        rod(p, [(CX + dx, y1 - .05, z0), (CX + dx, y1 - .05, z1)], .009, "ink", 4)
    return p


def cabin():
    """The lift, origin at the middle of its floor, open towards -y."""
    p = Part()
    c, h, t = CABIN, 2.26, .05
    # Rubber floor with studs, formica walls between steel strips.
    quad(p, [(-c, -c, 0), (c, -c, 0), (c, c, 0), (-c, c, 0)], "zocalo_grey", UP)
    for i in range(6):
        for j in range(6):
            x, y = -c + c * 2 * (i + .5) / 6, -c + c * 2 * (j + .5) / 6
            flat(p, at(x, y), round_points(0, 0, .042, 6), "cobble_b", .002)
    quad(p, [(-c, -c, h), (c, -c, h), (c, c, h), (-c, c, h)], "canvas", -UP)
    for a, b in (((-c, c), (c, c)), ((c, c), (c, -c)), ((-c, -c), (-c, c))):
        m = face_of(a, b)
        for z0, z1, color in ((0, .14, "steel_dk"), (.14, .92, "wood"), (.92, h, "wall_ochre")):
            flat(p, m, rect(0, c * 2, z0, z1), color, 0)
        for u in (0, c * 2 / 3, c * 4 / 3, c * 2):
            u = min(max(u, .012), c * 2 - .012)
            flat(p, m, rect(u - .012, u + .012, .14, h), "steel", .003)
        flat(p, m, rect(0, c * 2, .90, .94), "steel", .0045)
    # Front returns and the lintel over the opening.
    a, b = LIFT[0] - CX, LIFT[1] - CX
    m = face_of((c, -c), (-c, -c))
    for r in ((0, c - b, 0, h), (c - a, c * 2, 0, h), (c - b, c - a, LIFT[2], h)):
        flat(p, m, rect(*r), "steel_dk", 0)
    for x, s in ((a, 1), (b, -1)):
        quad(p, [(x, -c - t, 0), (x, -c, 0), (x, -c, LIFT[2]), (x, -c - t, LIFT[2])], "steel", (s, 0, 0))
    quad(p, [(a, -c - t, LIFT[2]), (b, -c - t, LIFT[2]), (b, -c, LIFT[2]), (a, -c, LIFT[2])], "steel", -UP)
    quad(p, [(a, -c - t, 0), (b, -c - t, 0), (b, -c, 0), (a, -c, 0)], "chrome_dk", UP)
    # Outer skin.
    o = c + t
    for q, look in (([(-o, -o, -.12), (-o, o, -.12), (-o, o, h + .1), (-o, -o, h + .1)], (-1, 0, 0)), ([(o, -o, -.12), (o, o, -.12), (o, o, h + .1), (o, -o, h + .1)], (1, 0, 0)), ([(-o, o, -.12), (o, o, -.12), (o, o, h + .1), (-o, o, h + .1)], (0, 1, 0)),
                    ([(-o, -o, h + .1), (o, -o, h + .1), (o, o, h + .1), (-o, o, h + .1)], UP), ([(-o, -o, -.12), (o, -o, -.12), (o, o, -.12), (-o, o, -.12)], -UP),
                    ([(-o, -o, -.12), (o, -o, -.12), (o, -o, 0), (-o, -o, 0)], (0, -1, 0)), ([(-o, -o, 0), (a, -o, 0), (a, -o, h + .1), (-o, -o, h + .1)], (0, -1, 0)), ([(b, -o, 0), (o, -o, 0), (o, -o, h + .1), (b, -o, h + .1)], (0, -1, 0)), ([(a, -o, LIFT[2]), (b, -o, LIFT[2]), (b, -o, h + .1), (a, -o, h + .1)], (0, -1, 0))):
        quad(p, q, "iron", look)
    # Mirror over a handrail on the far wall; a crack from one corner.
    m = face_of((-c, c), (c, c)) @ Matrix.Translation((c, 0, 0))
    q = Part()
    q.box((1.20, 1.02, .014), (0, 1.50, .008), "steel", .004)
    flat(q, Matrix(), rect(-.575, .575, 1.015, 1.985), "glass_lt", .0160)
    for u, w in ((-.36, .13), (-.17, .04), (.26, .07)):
        flat(q, Matrix(), [(u - .12, 1.015), (u - .12 + w, 1.015), (u + .22 + w, 1.985), (u + .22, 1.985)], "plate", .0172)
    crack(q, Matrix.Translation((0, 0, .016)), [[(.575, 1.72), (.44, 1.66), (.36, 1.52), (.22, 1.46)], [(.44, 1.66), (.40, 1.80), (.30, 1.88)], [(.36, 1.52), (.42, 1.36), (.38, 1.22)]], "ink", .0035)
    p.add(q, m)
    for a_, b_ in (((-c, c), (c, c)), ((-c, -c), (-c, c))):
        m = face_of(a_, b_)
        rod(p, [m @ V((.12, .90, .065)), m @ V((c * 2 - .12, .90, .065))], .018, "chrome", 7)
        for u in (.20, c * 2 - .20):
            rod(p, [m @ V((u, .90, .002)), m @ V((u, .90, .065))], .011, "chrome_dk", 5)
    # Buttons for twelve storeys; the fifth one is worn and lit.
    m = face_of((c, c), (c, -c))
    q = Part()
    q.box((.23, .72, .016), (0, 0, .008), "steel", .005)
    for i in range(12):
        u, v = -.052 + .104 * (i % 2), -.26 + (i // 2) * .088
        on = i == 4
        q.lathe([(.027, 0), (.025, .010), (0, .011)], 8, (u, v, .016), "led" if on else "plate", slot=GLOW if on else 0, caps=(False, False))
        text(q, str(i + 1), .026, Matrix.Translation((u, v, .0275)), "ink", 1.35)
    q.lathe([(.024, 0), (.030, .014), (0, .016)], 8, (0, -.325, .016), "canvas_red", caps=(False, False))
    flat(q, Matrix(), rect(-.075, .075, .275, .335), "ink", .0165)
    text(q, "5", .040, Matrix.Translation((0, .305, .0172)), "led", 1.6, slot=GLOW)
    put(p, q, m, c * 2 - .20, 1.28)
    # Notices, old and new.
    m = face_of((-c, -c), (-c, c))
    q = Part()
    q.box((.34, .20, .010), (0, 0, .005), "zocalo_blue", .003)
    for i, words in enumerate(("CAPACIDAD", "6 PERSONAS", "450 KG")):
        text(q, words, .034, Matrix.Translation((0, .058 - i * .056, .0112)), "plate", 1.3)
    put(p, q, m, .38, 1.76)
    put(p, written(.30, .27, ("SUENA EN", "TODO EL", "EDIFICIO"), random.Random(6), "canvas_red", tall=.044), m, .38, 1.42, .002, -3)
    put(p, decree(), m, .96, 1.52, .004, .6)
    # Light panel, one half dead.
    block(p, (-.46, .46), (-.30, .30), (h - .030, h + .001), "steel_dk", .005)
    for xs, on in (((-.43, -.02), True), ((.02, .43), False)):
        quad(p, [(xs[0], -.27, h - .032), (xs[1], -.27, h - .032), (xs[1], .27, h - .032), (xs[0], .27, h - .032)], "canvas" if on else "shirt_dk", -UP, GLOW if on else 0)
    # A slipper that somebody ran out of.
    q = Part()
    q.box((.085, .235, .018), (0, 0, .009), "canvas", .006)
    q.loft([[(-.044, -.115, .018), (.044, -.115, .018), (.044, -.010, .018), (-.044, -.010, .018)], [(-.034, -.100, .050), (.034, -.100, .050), (.036, -.012, .062), (-.036, -.012, .062)]], "knit")
    p.add(q, at(-.46, .38, .002, 130))
    return p


# -- entrance: shared by the lobby and the facade ---------------------------------------
# Its own space: x across, y = 0 on the outer face of the wall, z = 0 on the lobby floor.
HINGE = GATE[1] - EX, .10


def glazing():
    """Iron and glass front around the two leaves."""
    p = Part()
    a, top, j, y = GLAZED[1] - EX, GLAZED[2], HINGE[0], HINGE[1]
    for s in (-1, 1):
        quad(p, [(s * a, 0, 0), (s * a, .20, 0), (s * a, .20, top), (s * a, 0, top)], "stone_lt", (-s, 0, 0))
        block(p, tuple(sorted((s * a, s * (a - .05)))), (y - .03, y + .03), (0, top), "iron", .005)
        block(p, tuple(sorted((s * j, s * (j + .055)))), (y - .035, y + .035), (0, top), "iron", .005)
        lo, hi = sorted((s * (j + .055), s * (a - .05)))
        for z in (0, .86, GATE[2] + .02):
            block(p, (lo, hi), (y - .022, y + .022), (z, z + .05), "iron", .004)
        block(p, (lo, hi), (y - .012, y + .012), (.05, .30), "iron_lt")
        for z0, z1 in ((.30, .86), (.91, GATE[2] + .02)):
            quad(p, [(lo, y, z0), (hi, y, z0), (hi, y, z1), (lo, y, z1)], "glass_lt", (0, -1, 0), GLASS)
        for k in range(3):
            block(p, (lo, hi), (y - .026, y - .006), (1.20 + k * .26, 1.222 + k * .26), "iron")
    quad(p, [(-a, 0, top), (a, 0, top), (a, .20, top), (-a, .20, top)], "stone_lt", -UP)
    quad(p, [(-a, 0, .001), (a, 0, .001), (a, .20, .001), (-a, .20, .001)], "stone_lt", UP)
    block(p, (-j, j), (y - .03, y + .03), (GATE[2] - .010, GATE[2] + .065), "iron", .005)
    block(p, (-a + .05, a - .05), (y - .03, y + .03), (top - .05, top), "iron", .005)
    quad(p, [(-a + .05, y, GATE[2] + .06), (a - .05, y, GATE[2] + .06), (a - .05, y, top - .05), (-a + .05, y, top - .05)], "glass_lt", (0, -1, 0), GLASS)
    # The left pane was broken and closed from inside with cardboard and tape.
    m = frame((-(a + j) / 2, y + .012, 1.50), (-1, 0, 0), UP)
    w = (a - j - .105) / 2
    flat(p, m, [(-w, -.55), (w, -.55), (w, .16), (.02, .27), (-w, .10)], "card", .004)
    back = m @ spin(180, "Y")
    flat(p, back, [(-w, -.55), (w, -.55), (w, .10), (-.02, .27), (-w, .16)], "card_dk", .006)
    for u, v, turn in ((-w + .05, -.40, 90), (w - .05, -.10, 90), (0, -.50, 0), (-.05, .15, 28)):
        for q in (m, back):
            flat(p, q @ Matrix.Translation((u, v, 0)) @ spin(turn), rect(-.13, .13, -.022, .022), "arepa", .0075)
    crack(p, m @ Matrix.Translation((0, 0, -.006)), [[(.02, .27), (.10, .42), (.06, .60)], [(-w, .10), (-.18, .36), (-.12, .52)], [(.02, .27), (-.10, .40)]], "plate", .005)
    return p


def gate_leaf(side):
    """Leaf of the entrance, hinge at the origin; `side` -1 is the one at the lower x."""
    p = Part()
    s, w, h = -side, .944, GATE[2] - .012
    xs = lambda a, b: tuple(sorted((s * a, s * b)))
    for a, b in ((.003, .058), (w - .055, w)):
        block(p, xs(a, b), (-.022, .022), (.008, h), "iron", .006)
    for z0, z1 in ((.008, .075), (.38, .43), (h - .06, h)):
        block(p, xs(.058, w - .055), (-.020, .020), (z0, z1), "iron", .005)
    block(p, xs(.058, w - .055), (-.010, .010), (.075, .38), "iron_lt")
    quad(p, [(s * .058, 0, .43), (s * (w - .055), 0, .43), (s * (w - .055), 0, h - .06), (s * .058, 0, h - .06)], "glass_lt", (0, -1, 0), GLASS)
    # Bars of the seventies: verticals crossed by offset squares.
    for k in (1, 2, 3):
        x = s * (.058 + (w - .113) * k / 4)
        block(p, (x - .009, x + .009), (-.034, -.016), (.43, h - .06), "iron")
    for i, (u, z) in enumerate(((1, .78), (3, 1.18), (1, 1.58), (3, 1.92))):
        c = V((s * (.058 + (w - .113) * u / 4), -.025, z))
        rod(p, [c + V((dx * .105, 0, dz * .105)) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .011, "iron", 4, closed=True)
    for y in (-1, 1):
        rod(p, [(s * (w - .085), y * .020, .92), (s * (w - .085), y * .070, .95), (s * (w - .085), y * .070, 1.30), (s * (w - .085), y * .020, 1.33)], .014, "chrome", 6)
    for z in (.28, 1.88):
        rod(p, [(0, .0, z - .07), (0, .0, z + .07)], .018, "iron_lt", 6)
    if side < 0:                                                    # strip that covers the slit between both leaves
        block(p, xs(w - .012, w + .016), (-.032, -.022), (.012, h), "iron_lt")
    if side > 0:
        # Chain that hangs from the inner handle, let go in a hurry.
        x = s * (w - .085)
        rod(p, [(x, .078, 1.10), (x - s * .02, .100, 1.02), (x - s * .005, .100, .74), (x + s * .015, .100, .56)], .013, "chrome", 5)
        rod(p, [(x, .078, 1.10), (x + s * .03, .096, 1.00), (x + s * .035, .100, .84)], .013, "chrome", 5)
        m = Matrix.Translation((s * w * .50, -.004, 1.50))
        crack(p, frame((s * w * .5, .0, 1.38), (-1, 0, 0), UP), [[(0, 0), (.10, .14), (.08, .30)], [(0, 0), (-.13, .10), (-.22, .28)], [(0, 0), (.14, -.10), (.26, -.12)], [(0, 0), (-.06, -.18), (-.02, -.34)], [(0, 0), (-.16, -.06)]], "plate", .005)
    return p


# -- lobby ------------------------------------------------------------------------------
def sofa(w=1.70, d=.78):
    """Waiting-room sofa in brown vinyl, slept on lately; back at y = 0."""
    p = Part()
    body, dark = "wool", "wool_dk"
    for x in (-1, 1):
        for y in (-.09, -d + .08):
            p.box((.06, .06, .12), (x * (w / 2 - .09), y, .06), "iron", .006)
        p.box((.13, d - .03, .46), (x * (w / 2 - .065), -d / 2, .35), body, .035)
    p.box((w - .12, d - .08, .20), (0, -d / 2 + .01, .22), dark, .015)
    for i in range(2):
        x = (i - .5) * (w - .26) / 2
        x *= 2 * .5 * 1.0
        c = (i - .5) * (w - .27) / 1
        p.box(((w - .27) / 2 - .008, d - .22, .15), (c / 2, -d / 2 - .06, .385 - .012 * i), body, .032, turn=Matrix.Rotation(.03 * (i - .5), 3, "Y"))
        p.box(((w - .27) / 2 - .008, .17, .46), (c / 2, -.135, .62), body, .038, turn=Matrix.Rotation(math.radians(-9), 3, "X"))
    # Foam coming out of one cushion, tape on the other.
    m = Matrix.Translation((-.34, -d / 2 - .10, .4615))
    flat(p, m, [(-.12, -.05), (-.02, -.09), (.10, -.03), (.13, .05), (.01, .03), (-.08, .06)], "arepa", .002)
    flat(p, Matrix.Translation((.38, -d / 2 - .06, .4515)) @ spin(35), rect(-.13, .13, -.030, .030), "steel_dk", .002)
    return p


def cap():
    """Watchman's cap."""
    p = Part()
    p.lathe([(.095, 0), (.098, .035), (.128, .070), (.118, .095), (0, .100)], 12, (0, 0, 0), "zocalo_blue", colors=["ink", "zocalo_blue", "wool_blue", "zocalo_blue"], caps=(True, False))
    p.loft([[(.090 * math.cos(a), .090 * math.sin(a), .010) for a in [math.radians(205 + 26 * i) for i in range(6)]] + [(0, -.05, .010)] * 0, [(.150 * math.cos(a), .050 + .195 * math.sin(a), -.004) for a in [math.radians(215 + 22 * i) for i in range(6)]]], "ink", closed=False)
    p.loft([[(.150 * math.cos(a), .050 + .195 * math.sin(a), -.006) for a in [math.radians(215 + 22 * i) for i in range(6)]], [(.090 * math.cos(a), .090 * math.sin(a), .008) for a in [math.radians(205 + 26 * i) for i in range(6)]]], "ink", closed=False)
    p.box((.040, .008, .034), (0, -.110, .056), "yellow_lt", .003, turn=Matrix.Rotation(-.35, 3, "X"))
    return p


def switchboard():
    """Intercom of the building: a key for every flat, and the handset off its hook."""
    p = Part()
    p.box((.42, .13, .30), (0, 0, .15), "canvas", .012)
    m = frame((-.045, -.066, .155), (1, 0, 0), UP)
    flat(p, m, rect(-.145, .150, -.125, .125), "steel_dk", .001)
    for r in range(11):
        for c in range(4):
            u, v = -.055 + c * .050, -.108 + r * .0215
            on = (r, c) in ((3, 1), (6, 0))
            flat(p, m, rect(u - .018, u + .018, v - .007, v + .007), "bus_red" if on else "plate", .0025, GLOW if on else 0)
        text(p, str(r + 2), .012, m @ Matrix.Translation((-.115, -.108 + r * .0215, 0)), "ink", 1.3, lift=.002)
    p.box((.075, .030, .20), (.158, -.075, .16), "plastic", .006)
    # Handset on its curly cord, over the edge.
    coil = [(.158 + .022 * math.cos(i * 1.9), -.115 - .022 * math.sin(i * 1.9), .060 - i * .0135) for i in range(3)]
    path = [(.158, -.090, .070), (.170, -.150, .035), (.180, -.215, .012), (.182, -.262, -.02), (.180, -.285, -.12), (.186, -.290, -.26), (.180, -.288, -.36)]
    rod(p, path, .007, "ink", 5)
    h = Part()
    h.box((.040, .040, .17), (0, 0, 0), "plastic", .010)
    for z in (-1, 1):
        h.box((.050, .062, .055), (0, -.022, z * .080), "plastic", .012)
    p.add(h, Matrix.Translation((.180, -.290, -.46)) @ spin(12, "Y") @ spin(25))
    return p


def visitors_book():
    p = Part()
    p.box((.46, .32, .012), (0, 0, .006), "zocalo_red", .003)
    for s in (-1, 1):
        p.box((.215, .30, .018), (s * .110, 0, .020), "paper", .003, turn=Matrix.Rotation(s * .05, 3, "Y"))
        m = Matrix.Translation((s * .110, 0, .0295)) @ Matrix.Rotation(s * .05, 4, "Y")
        for i in range(7 if s < 0 else 4):
            flat(p, m, rect(-.090, .055 + .03 * ((i * 7) % 3 - 1), .080 - i * .030, .086 - i * .030), "wool_blue", .0005)
    text(p, "VISITANTES", .021, Matrix.Translation((-.110, .122, .0295)) @ Matrix.Rotation(-.05, 4, "Y"), "zocalo_red", 1.3, lift=.001)
    # The last line stops half way, and the pen lies where it fell.
    m = Matrix.Translation((.110, -.045, .0300)) @ Matrix.Rotation(.05, 4, "Y")
    flat(p, m, [(-.090, -.003), (-.02, -.004), (.060, -.060), (.058, -.066), (-.02, -.010), (-.090, -.009)], "wool_blue", .0008)
    rod(p, [(.20, -.13, .038), (.30, -.05, .010)], .006, "wall_blue", 5)
    return p


def desk():
    """Guard's post: x along the counter, visitors at -y."""
    p = Part()
    rng = random.Random(12)
    w = 1.10
    block(p, (-w, w), (.03, .08), (0, 1.03), "wood_dk")
    n = 13
    for i in range(n):
        x = -w + 2 * w * (i + .5) / n
        block(p, (x - w / n + .008, x + w / n - .008), (.006, .035), (.10, 1.02), "wood_lt" if i % 4 == 1 else "wood", .006)
    block(p, (-w - .03, w + .03), (-.05, .32), (1.03, 1.08), "wood_dk", .012)
    block(p, (-w - .01, w + .01), (.012, .040), (0, .10), "ink")
    for x in (-w + .025, w - .025):
        block(p, (x - .025, x + .025), (.08, .80), (0, .74 if x > 0 else 1.03), "wood", .008)
    block(p, (-w + .05, w - .05), (.26, .82), (.70, .74), "wood_lt", .008)
    p.add(drawers(.42, .46, .64, 3, missing=(2,)), at(.78, .33, .03, 180))
    # The drawer they emptied lies on the floor.
    q = hollow(.36, .40, .15, .015, "wood_lt", "wood_dk", .004, top=True)
    p.add(q, at(.52, 1.42, 0, 24))
    for i in range(3):
        rod(p, [(.40 + .10 * i, 1.55 + .04 * i, .010), (.46 + .10 * i, 1.58, .010)], .009, ("canvas_red", "steel", "canvas_red")[i], 6)
    put(p, sign("PORTERÍA", .66, .17, "zocalo_blue"), frame((0, .006, .62), (1, 0, 0), UP), 0, 0)
    top = 1.08
    p.add(visitors_book(), at(-.10, .13, top, 3))
    p.add(thermos(), at(.62, .17, top, 35))
    p.add(mug("canvas_red", "plate"), at(.42, .20, top, 120))
    p.add(cap(), at(-.72, .14, top + .006, 28))
    p.add(radio(), at(.30, .60, .74, 180 + 14))
    p.add(switchboard(), at(-.52, .52, .74, 180 - 6))
    p.add(calle.newspaper(9), at(-.02, .56, .742, 20) @ Matrix.Scale(.62, 4))
    # His chair, thrown back.
    q = Part()
    q.box((.46, .44, .07), (0, 0, .46), "seat_dk", .020)
    q.box((.42, .06, .40), (0, .22, .78), "seat_dk", .020)
    for x in (-1, 1):
        rod(q, [(x * .20, -.19, 0), (x * .20, -.19, .44)], .014, "steel", 6)
        rod(q, [(x * .20, .20, 0), (x * .20, .20, .60), (x * .19, .225, .92)], .014, "steel", 6)
    p.add(q, Matrix.Translation((-.25, 1.50, .235)) @ spin(-38) @ spin(-90, "X") @ Matrix.Translation((0, 0, 0)))
    return p


def gun_rack():
    """Empty rack in (u, v, n): the shape of the shotgun is still on the wall."""
    p = Part()
    p.box((1.24, .46, .024), (0, 0, .012), "wood_dk", .008)
    p.box((1.18, .40, .006), (0, 0, .026), "wood")
    m = Matrix.Translation((0, -.02, .0295))
    flat(p, m, [(-.50, -.035), (-.26, -.015), (-.26, .035), (-.50, .025)], "wood_lt", .001)
    flat(p, m, [(-.26, -.012), (-.02, -.002), (-.02, .040), (-.26, .035)], "wood_lt", .001)
    flat(p, m, [(-.02, .010), (.52, .018), (.52, .040), (-.02, .040)], "wood_lt", .001)
    for u in (-.33, .30):
        rod(p, [(u, -.075, .024), (u, -.075, .085), (u, -.035, .110)], .013, "iron", 6)
    rod(p, [(.30, -.080, .10), (.33, -.16, .07), (.31, -.28, .06), (.34, -.36, .06)], .010, "chrome", 5)
    p.add(apto.padlock(), Matrix.Translation((.34, -.36, .065)) @ spin(90, "X") @ spin(90) if False else Matrix((( 0, 1, 0, .34), (0, 0, 1, -.35), (1, 0, 0, .07), (0, 0, 0, 1))))
    text(p, "ARMA DE DOTACIÓN", .044, Matrix.Translation((0, .150, .0295)), "canvas", 1.3, lift=.001)
    return p


def shrine():
    """Lady of Mount Carmel over the guard's shoulder, with plastic flowers."""
    p = Part()
    w, h = .22, .56
    arch = [(-w, 0), (w, 0), (w, h - .16), (w * .72, h - .05), (0, h), (-w * .72, h - .05), (-w, h - .16)]
    flat(p, Matrix(), arch, "wall_blue", .004)
    for a, b in zip(arch, arch[1:] + arch[:1]):
        rod(p, [(*a, .012), (*b, .012)], .018, "wall_ochre", 5)
    p.box((.52, .035, .17), (0, -.015, .085), "wood_lt", .008)
    body = [(.080, 0), (.072, .06), (.052, .17), (.056, .22), (.026, .255)]
    up = Matrix.Rotation(-math.pi / 2, 3, "X")
    p.lathe(body, 9, (0, .003, .085), "wool", colors=["wool_dk", "wool", "wool", "wool"], turn=up)
    p.lathe([(.040, .0), (.034, .16), (.026, .22)], 6, (0, .006, .125), "canvas", turn=up)
    p.lathe([(0, .235), (.028, .25), (.030, .285), (0, .312)], 8, (0, .003, .092), "arepa", turn=up, caps=(False, False))
    p.lathe([(.036, .262), (.034, .296), (0, .322)], 8, (0, .003, .080), "wall_white", turn=up, caps=(False, False))
    flat(p, Matrix.Translation((0, .282, .018)), star(0, 0, .072, 10, .62), "yellow_lt", .001)
    for s in (-1, 1):
        for k in range(3):
            p.lathe([(0, -.018), (.024, 0), (0, .014)], 5, (s * (.120 + .028 * k), .045 + .026 * ((k + 1) % 2), .10 + .018 * k), ("flower_red", "flower_pink", "canvas")[k])
        p.lathe([(.020, 0), (.026, .055), (.022, .055)], 7, (s * .145, .003, .11), "wall_white", turn=up)
    p.lathe([(.011, 0), (.017, .022), (0, .048)], 6, (.0, .003, .152), "led", slot=GLOW, turn=up)
    return p


def mailboxes():
    """Forty-four boxes, storeys two to twelve, in (u, v, n) from its middle."""
    p = whole = Part()
    rng = random.Random(502)
    cols, rows, bw, bh = MAIL
    w, h = cols * bw + .13, rows * bh + .16
    p.box((w, h, .10), (0, 0, .050), "steel_dk", .010)
    # The one of 704 is a real hollow; its leaf is a piece of its own.
    u, v, a, b = box_704()
    p.bm.normal_update()
    moved, _ = p.sink(p.cut([f for f in p.bm.faces if f.normal.z > .9], rect(u - a, u + a, v - b, v + b), "Z"), (0, 0, -.084), "inside")
    p.paint(moved, "inside")
    x0, y0 = -w / 2 + .095, -h / 2 + .035
    text(p, "CORREO", .046, Matrix.Translation((0, h / 2 - .040, .1005)), "plate", 1.5, lift=.001)
    for c in range(cols):
        text(p, str(c + 1), .026, Matrix.Translation((x0 + bw * (c + .5), h / 2 - .096, .1005)), "yellow_lt", 1.4, lift=.001)
    for r in range(rows):
        p = whole
        text(p, str(r + 2), .034, Matrix.Translation((-w / 2 + .046, y0 + bh * (r + .5), .1005)), "yellow_lt", 1.4, lift=.001)
        for c in range(cols):
            p = Part() if (r, c) == BOX_704 else whole
            u, v = x0 + bw * (c + .5), y0 + bh * (r + .5)
            a, b = bw / 2 - .006, bh / 2 - .006
            state = "open" if (r, c) in ((1, 3), (5, 0), (8, 2), (6, 3)) else "ours" if (r, c) == (3, 1) else ""
            if state == "open":
                flat(p, Matrix.Translation((u, v, .1005)), rect(-a, a, -b, b), "inside", .0005)
                q = Part()
                q.box((a * 2, b * 2, .008), (a, 0, 0), "steel", .002)
                p.add(q, Matrix.Translation((u - a, v, .108)) @ Matrix.Rotation(math.radians(-rng.uniform(60, 125)), 4, "Y"))
                if c:
                    p.box((.13, .006, .06), (u, v - b + .012, .125), "paper", turn=Matrix.Rotation(.2, 3, "X"))
                continue
            loop = lambda k, n: [(u + x * (a - k), v + y * (b - k), .1005 + n) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            p.loft([loop(0, 0), loop(.006, .010)], "yellow_lt" if state else "steel" if (r + c) % 5 else "chrome", caps=(False, True))
            m = Matrix.Translation((u, v, .1105))
            flat(p, m, rect(-.062, .062, .018, .028), "ink", .0008)
            flat(p, m, rect(-.045, .020, -.032, -.012), "plate", .0008)
            flat(p, m, round_points(.070, -.022, .008, 6), "ink", .0008)
            if state:
                flat(p, m, apto.heart(.042, -.022, .013), "canvas_red", .0010)
                text(p, "502", .016, m @ Matrix.Translation((-.012, -.022, 0)), "ink", 1.3, lift=.0016)
                p.box((.105, .004, .050), (u, v + .024, .128), "lila", turn=Matrix.Rotation(1.25, 3, "X"))
            elif rng.random() < .30:
                p.box((.10, .005, .060), (u + rng.uniform(-.01, .01), v + .022, .126), rng.choice(("paper", "card", "plate", "glass_lt")), turn=Matrix.Rotation(rng.uniform(1.0, 1.5), 3, "X"))
    return whole


def notice_board():
    """Cork board in (u, v, n): typed life on one side, handwriting all over it."""
    p = Part()
    rng = random.Random(23)
    w, h = 2.10, 1.20
    p.add(apto.picture(w, h, "wood_lt", "card"))
    text(p, "CARTELERA", .070, Matrix.Translation((0, h / 2 + .10, .002)), "ink", 1.5)
    put2 = lambda q, u, v, turn=0, n=.0125: p.add(q, Matrix.Translation((u, v, n)) @ spin(turn))
    put2(printed(.38, .48, "CORTE DE AGUA", ("MARTES", "8 AM A 4 PM", "", "RECOJA CON", "TIEMPO"), "wall_blue", tall=.038), -.80, .28, 1.5)
    put2(printed(.46, .40, "ASAMBLEA", ("DE RESIDENTES", "SÁBADO 4 PM", "SALÓN COMUNAL"), "zocalo_green", tall=.044), -.32, .34, -1)
    put2(printed(.42, .30, "SILENCIO", ("DESPUÉS DE", "LAS 10 PM"), "zocalo_red", tall=.044), .16, .40, 1)
    q = printed(.34, .36, "GUITARRA", ("CLASES EN", "EL 703"), "wall_ochre_dk", tall=.040)
    for i in range(6):                                              # strips to tear off
        if i not in (1, 4):
            flat(q, Matrix(), rect(-.160 + i * .054, -.112 + i * .054, -.25, -.182), "paper" if i % 2 else "canvas", .005)
    put2(q, -.80, -.24, -2)
    # After.
    put2(written(.62, .44, ("EL TIMBRE DEL", "ASCENSOR LOS", "ATRAE. USEN", "LA ESCALERA"), rng, "canvas_red", "plate", .056), -.20, -.18, 2, .020)
    put2(written(.40, .34, ("MAMÁ:", "ESTAMOS", "EN TUNJA", "CLARA"), rng, "wool_blue", tall=.044), .36, -.02, -4, .0165)
    put2(written(.34, .22, ("NO ABRAN", "EL 401"), rng, "ink", "yellow_lt", .046), .26, -.42, 3, .015)
    # A child is missing.
    q = paper(.42, .60, "plate", "tape", .006)
    text(q, "SE BUSCA", fit("SE BUSCA", .058, .40, 1.6), Matrix.Translation((0, .235, 0)), "canvas_red", 1.6, lift=.008)
    m = Matrix.Translation((0, .055, .008))
    flat(q, m, rect(-.115, .115, -.125, .125), "wall_blue", 0)
    flat(q, m, [(-.090, -.125), (.090, -.125), (.070, -.060), (.022, -.038), (-.022, -.038), (-.070, -.060)], "cart_green", .001)
    flat(q, m, round_points(0, .020, .056, 9), "arepa", .002)
    flat(q, m, [(-.060, .024), (-.056, .068), (-.014, .092), (.040, .084), (.060, .050), (.056, .020), (.040, .048), (-.034, .052)], "hair", .003)
    for u in (-.020, .020):
        flat(q, m, round_points(u, .014, .006, 5), "ink", .003)
    flat(q, m, [(-.018, -.012), (.018, -.012), (.010, -.020), (-.010, -.020)], "canvas_red", .003)
    for i, words in enumerate(("TOMÁS", "9 AÑOS")):
        hand(q, words, .050, Matrix.Translation((0, -.125 - i * .078, .008)), "ink", rng)
    put2(q, .80, .20, -1.5, .016)
    put2(written(.40, .26, ("AGUA EN EL", "TANQUE DEL", "SÓTANO"), rng, "wool_blue", "canvas", .044), .82, -.38, 2, .015)
    m = Matrix.Translation((.82, -.38, .032))
    for a, b in (((-.17, -.09), (.17, .10)), ((-.17, .09), (.16, -.10))):   # not any more
        stroke(p, m, a, b, .014, "canvas_red", .001 if a[1] < 0 else .002)
    # An empty place, and pins that hold nothing.
    flat(p, Matrix.Translation((.38, .42, .012)), rect(-.03, .13, -.10, .10), "arepa", .0005)
    for u, v, c in ((.42, .50, "yellow"), (-.52, -.48, "wall_blue"), (.52, .22, "canvas_red"), (-1.0, -.02, "cart_green")):
        p.box((.018, .018, .014), (u, v, .018), c)
    return p


def open_case():
    """Suitcase burst open on the way to the door."""
    p = Part()
    p.add(hollow(.62, .42, .16, .018, "zocalo_blue", "canvas", .012, top=True), at(0, .21))
    p.add(hollow(.62, .42, .12, .018, "zocalo_blue", "canvas", .012, top=True), Matrix.Translation((0, .235, .10)) @ spin(-64, "X") @ Matrix.Translation((0, .42, -.06)))
    for i, (x, y, z, c, a) in enumerate(((-.10, .02, .15, "canvas_red", 8), (.12, -.04, .16, "plate", -14), (-.02, -.06, .19, "wall_ochre", 30), (.16, .08, .19, "lila", -30))):
        p.box((.27, .19, .06), (x, y, z), c, .020, turn=Matrix.Rotation(math.radians(a), 3, "Z") @ Matrix.Rotation(.08 * (i - 1.5), 3, "Y"))
    return p


def bench(w=1.75):
    """Slatted bench of the lobby, back at y = 0."""
    p = Part()
    for x in (-w / 2 + .16, w / 2 - .16):
        rod(p, [(x, -.46, 0), (x, -.44, .43), (x, -.05, .43), (x, -.02, .86)], .020, "iron", 6)
        rod(p, [(x, -.05, .43), (x, -.03, 0)], .020, "iron", 6)
    for i in range(4):
        block(p, (-w / 2, w / 2), (-.46 + i * .105, -.46 + i * .105 + .090), (.447, .475), ("wood", "wood_lt", "wood", "wood_dk")[i], .006)
    for z in (.62, .75):
        p.box((w, .024, .095), (0, -.058 + (z - .62) * .22, z), "wood" if z > .7 else "wood_lt", .006)
    return p


def garden(w, d=.62, h=.42):
    """Brick planter of the lobby, back at y = 0: ferns gone dry round one that holds on."""
    p = Part()
    rng = random.Random(77)
    for xs, ys in (((-w / 2, w / 2), (-d, -d + .11)), ((-w / 2, -w / 2 + .11), (-d + .11, 0)), ((w / 2 - .11, w / 2), (-d + .11, 0))):
        block(p, xs, ys, (0, h), "stone", 0)
    for a, b in (((-w / 2, -d), (w / 2, -d)), ((-w / 2, 0), (-w / 2, -d)), ((w / 2, -d), (w / 2, 0))):
        l = (V(b) - V(a)).length
        masonry(p, frame((*a, 0), (b[0] - a[0], b[1] - a[1], 0), UP), (0, l), (.02, h), (), rng, h=.100, relief=.08)
    for xs, ys in (((-w / 2 - .02, w / 2 + .02), (-d - .02, -d + .13)), ((-w / 2 - .02, -w / 2 + .13), (-d + .13, 0)), ((w / 2 - .13, w / 2 + .02), (-d + .13, 0))):
        block(p, xs, ys, (h, h + .05), "stone_lt", .008)
    quad(p, [(-w / 2 + .1, -d + .1, h - .05), (w / 2 - .1, -d + .1, h - .05), (w / 2 - .1, 0, h - .05), (-w / 2 + .1, 0, h - .05)], "wood_dk", UP)
    for i in range(6):
        x = -w / 2 + .34 + (w - .68) * i / 5
        green = i in (1, 4)
        for k in range(7 if green else 5):                          # arching leaves, folded along the middle
            a, l = math.tau * k / (7 if green else 5) + i, rng.uniform(.50, .66) if green else rng.uniform(.34, .46)
            o, n = V((math.cos(a), math.sin(a) * .62, 0)), V((-math.sin(a), math.cos(a), 0))
            foot = V((x, -d * .48, h - .05))
            mid, tip = foot + o * l * .50 + UP * (l * .95 if green else l * .55), foot + o * l + UP * (l * .72 if green else -.02)
            color = ("leaf_dk", "leaf", "wall_green")[k % 3] if green else ("wool", "adobe_dk", "wool_lt")[k % 3]
            for s in (-1, 1):
                q = [foot, mid + n * s * l * .15 - UP * .02, tip, mid] if s > 0 else [foot, mid, tip, mid - n * l * .15 - UP * .02]
                p.face(q, color)
                p.face([c - UP * .002 for c in q[::-1]], color)
    q = Part()
    q.box((.44, .20, .012), (0, 0, 0), "plate", .003)
    for i, words in enumerate(("CUIDE", "LAS PLANTAS")):
        text(q, words, .045, Matrix.Translation((0, .042 - i * .076, .0062)), "zocalo_green", 1.35, lift=.001)
    rod(q, [(0, -.10, -.004), (0, -.30, -.004)], .009, "iron", 5)
    p.add(q, frame((-w / 2 + .62, -d + .20, h + .24), (1, .15, 0), UP))
    return p


def garment(color, seed=1, w=.50):
    """Something to wear, dropped on the floor."""
    p = Part()
    rng = random.Random(seed)
    z = lambda: rng.uniform(.012, .045)
    pts = [(-.10, .22), (.10, .22), (.30, .10), (.24, -.02), (.14, .02), (.16, -.30), (-.15, -.28), (-.13, .03), (-.26, .02), (-.29, .12)]
    ring = [V((x * w / .5, y * w / .5, .006)) for x, y in pts]
    top = [V((x * w / .5 * .86, y * w / .5 * .88, z())) for x, y in pts]
    p.loft([ring, top], color, caps=(False, False))
    c = p.bm.verts.new((0, .02, .050))
    rows = [p.bm.verts.new(q) for q in top]
    for a, b in zip(rows, rows[1:] + rows[:1]):
        p.paint([p.bm.faces.new((c, a, b))], color)
    return p


def shopping_cart():
    """Two-wheeled market trolley, on its side."""
    p = Part()
    q = Part()
    q.box((.34, .24, .56), (0, 0, .40), "canvas_red", .03, taper=(1.12, 1.15))
    for z in (.25, .42, .59):
        q.box((.372, .278, .030), (0, 0, z), "wool_blue", .004)
    for x in (-1, 1):
        rod(q, [(x * .15, .14, .06), (x * .15, .16, .95), (x * .10, .20, 1.02), (0, .20, 1.02)], .011, "steel", 5)
        q.lathe([(.085, -.014), (.085, .014)], 9, (x * .20, .13, .085), "ink", axis="X")
    p.add(q, Matrix.Translation((0, 0, .20)) @ spin(-90, "Y") @ Matrix.Translation((0, 0, -.35)))
    for i, (x, y, c) in enumerate(((-.62, .10, "tile_c"), (-.74, -.12, "leaf"), (-.88, .06, "tile_c"), (-.70, .30, "arepa"))):
        p.lathe([(0, 0), (.030, .012), (.036, .034), (.022, .060), (0, .066)], 7, (x, y, 0), c, caps=(False, False))
    return p


def dragged(p, path, width, rng, color="gum"):
    """A dry, dark trail on the floor: broken parallel streaks, never a pool."""
    path = [V((*q, 0)) for q in path]
    ends = [path[0] * 2 - path[1], *path, path[-1] * 2 - path[-2]]
    curve = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        for k in range(5):
            t = k / 5
            curve.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    n = len(curve) - 1
    for lane in range(5):
        off, w = (lane - 2) / 2 * width / 2, rng.uniform(.022, .050)
        i = rng.randrange(2)
        while i < n:
            run = rng.randint(2, 5)
            for j in range(i, min(n, i + run)):
                a, b = curve[j], curve[j + 1]
                d = (b - a).normalized()
                s = V((-d.y, d.x, 0))
                ka, kb = (0.15 if j == i else 1), (0.15 if j == min(n, i + run) - 1 else 1)
                fade = 1 - .55 * j / n
                quad(p, [a + s * (off - w * ka * fade), b + s * (off - w * kb * fade), b + s * (off + w * kb * fade), a + s * (off + w * ka * fade)], color, UP)
            i += run + rng.randint(0, 2) + (j > n * .6)
    for f in p.bm.faces:
        if f[p.color] == kit.NAMES.index(color):
            for v in f.verts:
                v.co.z = .0024


def lobby():
    p = Part()
    rng = random.Random(1)
    x0, x1, y0, y1 = LX0, LX1, LY0, LY1
    terrazzo(p, x0, x1, y0, y1, rng, .49, ("stone_lt", "stone_lt", "kerb", "stone_lt"), "tile_d", chips=7)
    apto.ceiling(p, x0, x1, y0, y1)
    dado, line, _ = ("zocalo_green", "wall_ochre", "")
    runs = {"n": ((x0, y1), (x1, y1), (LIFT, STAIRS)), "e": ((x1, y1), (x1, y0), ()), "s": ((x1, y0), (x0, y0), (GLAZED,)), "w": ((x0, y0), (x0, y1), ())}
    m = {}
    for key, (a, b, openings) in runs.items():
        holes = [hole(a, b, o) for o in openings]
        bare = key in "sw"
        m[key] = wall(p, a, b, ("stone", "stone") if bare else (dado, "wall_white"), holes, room=(LIFT, STAIRS, GLAZED))
        trim(p, a, b, 0, .12, .018, "ink" if bare else "wood_dk", holes)
        if bare:
            masonry(p, m[key], (0, (V(b) - V(a)).length), (.12, CEIL), holes, rng, h=.100, relief=.07, margin=.02 if key == "s" else .09)
        else:
            trim(p, a, b, LINE - .025, LINE + .025, .012, line, holes)
        trim(p, a, b, CEIL - .06, CEIL, .030, "plate" if not bare else "stone_lt", holes)
    doorway(p, (p, p), "y", HY1, SY0, STAIRS, "iron_lt")
    quad(p, [(STAIRS[0], HY1, .003), (STAIRS[1], HY1, .003), (STAIRS[1], SY0, .003), (STAIRS[0], SY0, .003)], "chrome_dk", UP)
    lift_front(p, 1, True)
    p.add(glazing(), Matrix.Translation((EX, FRONT, 0)))
    # Two rows of columns, faced in small green tiles, part the lobby in three: the
    # guard, the letters and the wait for the lift. Brass strips tie them on the floor.
    for y in COLUMNS:
        for x in (5.28, 8.72):
            r = .20
            p.lathe([(r + .025, 0), (r + .025, .12), (r, .12)], 10, (x, y, 0), "ink", caps=(False, False))
            for k in range(12):                                 # up to the underside of the beam
                h = (CEIL - .17 - .12) / 12
                z, c = .12 + k * h, ("green_wood_lt", "green_wood", "zocalo_green")[(k * 2) % 3]
                p.lathe([(r, z), (r, z + h - .008), (r - .002, z + h)], 10, (x, y, 0), c, caps=(False, False), colors=[c, "stone"])
        block(p, (x0, x1), (y - .17, y + .17), (CEIL - .17, CEIL + .01), "stone_lt", .012)
        quad(p, [(x0 + .02, y - .018, .0030), (x1 - .02, y - .018, .0030), (x1 - .02, y + .018, .0030), (x0 + .02, y + .018, .0030)], "wall_ochre", UP)
    for x in (5.28, 8.72):
        quad(p, [(x - .018, y0 + .02, .0026), (x + .018, y0 + .02, .0026), (x + .018, y1 - .02, .0026), (x - .018, y1 - .02, .0026)], "wall_ochre", UP)

    un, ue, uw = (lambda x: x - x0), (lambda y: y1 - y), (lambda y: y - y0)
    # North: the name of the house, a clock that stopped, and the rules.
    for i, words in enumerate(("EDIFICIO", "LOS CERROS")):
        for lift, color in ((.004, "wood_dk"), (.022, "wall_ochre")):
            text(p, words, .165, m["n"] @ Matrix.Translation((un(4.48) + (.008 if lift < .01 else 0), 2.24 - i * .25 - (.008 if lift < .01 else 0), 0)), color, 1.45, lift=lift)
    q = Part()
    q.lathe([(.155, 0), (.165, .02), (.150, .04), (.145, .030)], 14, (0, 0, 0), "wood_dk", caps=(True, False))
    q.lathe([(.146, .030), (0, .031)], 14, (0, 0, 0), "plate", caps=(False, False))
    for i in range(12):
        a = math.tau * i / 12
        flat(q, Matrix.Rotation(a, 4, "Z"), rect(-.005, .005, .108, .130), "ink", .0325)
    stroke(q, Matrix(), (0, 0), (.060, .042), .014, "ink", .034)
    stroke(q, Matrix(), (0, 0), (-.030, .105), .010, "ink", .0355)
    put(p, q, m["n"], un(4.48), 1.62)
    q = Part()
    q.box((1.02, .42, .016), (0, 0, .008), "zocalo_green", .005)
    for i, words in enumerate(("TODO VISITANTE", "DEBE ANUNCIARSE")):
        text(q, words, .072, Matrix.Translation((0, .080 - i * .140, .0162)), "plate", 1.4, lift=.001)
    put(p, q, m["n"], un(9.48), 1.90)
    put(p, sign("ESCALERA", .56, .15, "zocalo_blue"), m["n"], un(sum(STAIRS[:2]) / 2), 2.41)
    # Extinguisher: only its bracket and its label are left.
    q = Part()
    q.box((.26, .46, .012), (0, 0, .006), "canvas_red", .004)
    text(q, "EXTINTOR", .034, Matrix.Translation((0, .175, .0122)), "plate", 1.3, lift=.001)
    flat(q, Matrix(), [(-.05, .06), (.05, .06), (0, -.02)], "plate", .0135)
    rod(q, [(-.07, -.12, .012), (-.07, -.12, .09), (.07, -.12, .09), (.07, -.12, .012)], .008, "steel", 5)
    put(p, q, m["n"], un(9.05), 1.30)

    # West: rack, shrine and the way to the car park, shut for good.
    put(p, gun_rack(), m["w"], uw(-3.95), 1.62, .012)
    put(p, sign("VIGILANCIA", .62, .15, "zocalo_blue"), m["w"], uw(-3.95), 2.06, .010)
    put(p, shrine(), m["w"], uw(-1.70), 1.42, .012)
    door = m["w"] @ Matrix.Translation((uw(.35), 0, 0))
    q = Part()
    q.box((1.06, 2.12, .040), (0, 1.06, .030), "zocalo_grey", .006)
    for v in (.55, 1.10, 1.65):
        q.box((1.00, .030, .012), (0, v, .054), "iron_lt", .003)
    for us in ((-.62, -.53), (.53, .62)):
        block(q, us, (0, 2.21), (0, .075), "iron", .006)
    block(q, (-.53, .53), (2.12, 2.21), (0, .075), "iron", .006)
    q.box((.05, .16, .03), (.42, 1.02, .062), "chrome_dk", .005)
    p.add(q, door)
    put(p, sign("PARQUEADERO", .74, .15, "yellow", "ink"), door, 0, 2.36, .012)
    for a, b in (((-.60, .74), (.60, 1.40)), ((-.60, 1.36), (.60, .78))):
        q = Part()
        q.box((1.42, .135, .024), (0, 0, 0), "plank" if a[1] < 1 else "plank_lt", .005)
        p.add(q, door @ Matrix.Translation(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .090 if a[1] < 1 else .116)) @ spin(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))

    # East: letters nobody collects, the board and, under it, what people brought.
    put(p, mailboxes(), m["e"], ue(-2.02 + .55), 1.32)
    put(p, notice_board(), m["e"], ue(.62), 1.56, .002)
    for i, (y, h, lit) in enumerate(((.20, .09, True), (.36, .14, True), (.10, .05, False), (.95, .11, True), (1.12, .06, False))):
        p.add(candle(h, .022, True, lit), at(x1 - .20 - .06 * (i % 2), y, 0, i * 77))
    bouquet(p, at(x1 - .16, .58, .004, 100), ("canvas", "flower_pink"), rng)
    q = ball(.085)
    p.add(q, at(x1 - .22, 1.42, 0))
    for i in range(11):
        x, y = x1 - rng.uniform(.12, .75), -1.47 + rng.uniform(-.65, .65)
        flat(p, at(x, y, .0015 + .0012 * i, rng.uniform(0, 360)), rect(-.105, .105, -.052, .052), ("paper", "plate", "card", "glass_lt")[i % 4], .001)
        flat(p, at(x, y, .0015 + .0012 * i, 0), rect(-.02, .02, -.012, .012), ("canvas_red", "wall_blue")[i % 2], .0021)

    # Back of the lobby: whoever waits for the lift sits under the hill, across from the plants.
    y = (COLUMNS[1] + y1) / 2 + .02
    p.add(bench(), at(x1 - .03, y, 0, -90))
    put(p, apto.monserrate(1.30, .74), m["e"], ue(y), 1.66, .002)
    put(p, sign("LOS CERROS  1974", .74, .11, "wood_dk", "yellow_lt"), m["e"], ue(y), 1.17, .012)
    p.add(dying_plant(1.30, 10, 6, "wall_white"), at(x1 - .36, y + 1.24))
    p.add(dying_plant(.95, 8, 7), at(x1 - .36, y - 1.20))
    p.add(garden(2.50), at(x0 + .02, y, 0, 90))
    p.add(garment("wall_ochre", 5, .52), at(x1 - .30, y + .42, .478, 95))
    p.add(apto.bottle("glass_lt", "canvas_red"), at(x1 - .62, y - .55, 0))

    # Furniture.
    p.add(desk(), at(5.30, -3.95, 0, 90))
    p.add(sofa(), at(x1 - .02, -4.35, 0, -90))
    p.add(garment("wool_blue", 3, .62), at(x1 - .42, -4.02, .475, 100))
    p.box((.30, .42, .11), (x1 - .40, -4.88, .53), "canvas", .035, turn=Matrix.Rotation(.2, 3, "Z"))
    p.add(plain_table(.50, .92, .38, "wood", "wood_dk"), at(9.12, -4.40, 0, 4))
    for i, c in enumerate(("canvas_red", "wall_blue", "yellow")):
        p.box((.20, .27, .012), (9.10 + .02 * i, -4.56 + .015 * i, .388 + i * .013), c, turn=Matrix.Rotation(.3 * i - .2, 3, "Z"))
    p.add(mug("plate", "cart_green"), at(9.18, -4.12, .380, 60))
    p.add(dying_plant(1.45, 11, 5, "wall_white"), at(x1 - .36, -5.86))
    p.add(doormat("BIENVENIDOS", 1.62, ("ink", "rubber", "steel")), at(EX, y0 + .46, 0, 180) @ Matrix.Diagonal((1, 1.35, 1, 1)))
    # What was dropped on the way out.
    p.add(open_case(), at(8.62, -5.42, 0, 152))
    p.add(garment("canvas_red", 1), at(8.06, -4.96, 0, 70))
    p.add(garment("lila", 2, .34), at(7.92, -3.72, 0, -40))
    p.add(shopping_cart(), at(5.55, 1.10, 0, 24))
    p.add(shoe("wall_blue", "plate", .66), at(7.52, -2.05, 0, 205))
    p.add(shoe("ink", "shoe_sole"), at(6.20, -5.30, 0, 60))
    for i, (x, y) in enumerate(((6.55, -4.35), (7.75, -.55), (6.65, 2.75), (8.05, 1.35), (9.10, -3.10))):
        p.add(calle.newspaper(60 + i), at(x, y, .002, rng.uniform(0, 360)) @ Matrix.Scale(.82, 4))
    p.add(calle.carton(), at(4.92, HY1 - .36, 0, 12))
    p.add(calle.carton(), at(4.40, HY1 - .30, 0, -25) @ Matrix.Scale(.85, 4))
    dragged(p, [(4.45, -2.42), (4.75, -1.88), (5.60, -1.72), (6.45, -2.45), (6.95, -3.85), (7.25, -5.20), (7.30, -6.30)], .34, rng)
    return p


# -- what has to be found out ------------------------------------------------------------
# The game moves, hides or shows some of these pieces, so each of those is an object of its own.
MAIL = (4, 11, .215, .112)                                  # mailboxes: columns, rows and size of one
BOX_704 = (5, 3)                                            # row and column, from the lowest left one
MAILS = face_of((LX1, LY1), (LX1, LY0)) @ Matrix.Translation((LY1 + 2.02 - .55, 1.32, 0))
ASEO = (.34, 1.08, 1.99)                                    # the cupboard under the stairs: its opening, from the well
CLOSET = (8.70, 9.58, .62, 2.10)                            # inside: x, x, depth, height
FUSES = face_of(*NORTH) @ Matrix.Translation((5.06 - HX0, 1.40, 0))       # middle of the fuse box
SOCKETS = (-.135, 0, .135)
CUCKOO = face_of(*NORTH) @ Matrix.Translation((4.95 - HX0, 1.55, 0))      # middle of its dial, on the wall
CHEST = at(6.35, HY0 + .012, 0, 180)                        # middle of its back
CHEST_SIZE = (.74, .42, .88)
DRAWER = (.32, .625, .805)                                  # hollow of the locked one: half its width, height from and to
ALTAR = 10.98                                               # along x, just east of the door of 401
LOCK = (HX1 - 10.685, 1.10)                                 # the padlock, on the casing


def plot(p, place, points, color, lift):
    """Flat face that looks at the viewer, whichever way its outline was listed."""
    turns = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    flat(p, place, points if turns > 0 else points[::-1], color, lift)


def box_704():
    """Middle and half size of its front, from the middle of all the boxes."""
    cols, rows, bw, bh = MAIL
    r, c = BOX_704
    return -(cols * bw + .13) / 2 + .095 + bw * (c + .5), -(rows * bh + .16) / 2 + .035 + bh * (r + .5), bw / 2 - .006, bh / 2 - .006


def mail_leaf():
    """Leaf of 704, the same as its neighbours but for the number."""
    p = Part()
    u, v, a, b = box_704()
    p.box((a * 2 - .002, b * 2 - .002, .005), (u, v, .1035), "steel_dk")
    loop = lambda k, n: [(u + x * (a - k), v + y * (b - k), n) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p.loft([loop(.001, .1062), loop(.006, .1105)], "steel", caps=(False, True))
    m = Matrix.Translation((u, v, .1105))
    flat(p, m, rect(-.062, .062, .018, .028), "ink", .0008)
    flat(p, m, rect(-.046, .030, -.036, -.008), "plate", .0008)
    flat(p, m, round_points(.070, -.022, .008, 6), "ink", .0008)
    text(p, "704", .019, m @ Matrix.Translation((-.008, -.022, 0)), "ink", 1.35, lift=.0016)
    return p


def key(color="chrome", k=1.0):
    """Small key lying along +x with the middle of its bow at the origin."""
    p = Part()
    p.lathe([(.011 * k, 0), (.011 * k, .0032 * k)], 8, (0, 0, 0), color)
    for z, s in ((.0036 * k, 1), (-.0004 * k, -1)):
        quad(p, [(*q, z) for q in round_points(0, 0, .0045 * k, 6)], "inside", (0, 0, s))
    p.box((.036 * k, .0052 * k, .003 * k), (.027 * k, 0, .0016 * k), color)
    for x, l in ((.034, .007), (.041, .010)):
        p.box((.0046 * k, l * k, .0028 * k), (x * k, -(l / 2 + .002) * k, .0016 * k), color)
    return p


def cleaner_key():
    """Key of the cleaner's cupboard with its yellow tag, at the bottom of the mailbox."""
    p = Part()
    u, v, a, b = box_704()
    p.add(key("chrome", 1.5), Matrix.Translation((u + .004, v - b + .002, .066)) @ spin(-90, "X") @ spin(-14))
    q = Part()
    q.box((.066, .044, .003), (0, 0, 0), "yellow_lt")
    flat(q, Matrix(), round_points(-.026, 0, .0045, 6), "inside", .0019)
    text(q, "ASEO", .016, Matrix.Translation((.006, 0, 0)), "ink", 1.35, lift=.0021)
    m = Matrix.Translation((u - .036, v - b + .025, .040)) @ spin(-24, "X") @ spin(4)
    p.add(q, m)
    rod(p, [m @ V((-.026, 0, .002)), (u - .052, v - b + .008, .062), (u - .006, v - b + .005, .064)], .0012, "wool_lt", 3)
    return p


def aseo_leaf():
    """The door under the stairs, seen from both sides; its hinge is on the side of the wall."""
    p, m = Part(), frame((WELL[0], EDGE, GROUND), (1, 0, 0), UP)
    q = leaf(ASEO[1] - ASEO[0] - .006, 1.98, [(.12, .90), (1.04, 1.86)], ("plank_dk", "wood_lt", "plank_dk"), .036, .085)
    for s in (1, -1):
        knob(q, .06, 1.0, s * .018, "iron")
    q.box((.030, .050, .004), (.06, .925, .019), "steel_dk")       # its lock
    flat(q, Matrix(), [(.0565, .915), (.0635, .915), (.0615, .935), (.0585, .935)], "ink", .0216)
    p.add(q, m @ Matrix.Translation((ASEO[0] + .003, .006, .004)))
    put(p, sign("ASEO", .26, .11, "zocalo_blue"), m, .71, 1.62, .0225)
    return p, (WELL[0] + ASEO[1] - .003, EDGE - .022, GROUND)


def cupboard(p):
    """What the leaf hides: a shelf, a broom, bottles and a bucket, and no room for anybody."""
    x0, x1, deep, h = CLOSET
    y, z = EDGE, GROUND
    quad(p, [(x0, y, z + .001), (x1, y, z + .001), (x1, y + deep, z + .001), (x0, y + deep, z + .001)], "zocalo_grey", UP)
    quad(p, [(x0, y, z + h), (x1, y, z + h), (x1, y + deep, z + h), (x0, y + deep, z + h)], "wall_white_dk", -UP)
    quad(p, [(x0, y + deep, z), (x1, y + deep, z), (x1, y + deep, z + h), (x0, y + deep, z + h)], "wall_white_dk", (0, -1, 0))
    for x, s in ((x0, 1), (x1, -1)):
        quad(p, [(x, y, z), (x, y + deep, z), (x, y + deep, z + h), (x, y, z + h)], "wall_white_dk", (s, 0, 0))
    block(p, (x0 + .22, x1), (y + .17, y + deep), (z + 1.050, z + 1.080), "plank", .005)
    for x in (x0 + .30, x1 - .08):
        block(p, (x - .015, x + .015), (y + .30, y + deep), (z + .97, z + 1.050), "plank_dk")
    # Broom, with its brush up as they are kept.
    rod(p, [(x0 + .15, y + .12, z + .02), (x0 + .10, y + .50, z + 1.42)], .012, "plank_lt", 6)
    p.box((.26, .055, .060), (x0 + .145, y + .515, z + 1.44), "cart_green", .010, turn=Matrix.Rotation(-.26, 3, "X"))
    p.box((.25, .045, .100), (x0 + .145, y + .535, z + 1.515), "yellow", turn=Matrix.Rotation(-.26, 3, "X"), taper=(1.1, 1.5))
    p.add(apto.bucket("wall_blue", False), at(9.02, y + .19, z, -30))
    p.lathe([(.05, 0), (.075, .05), (.055, .10), (0, .12)], 7, (9.03, y + .20, z + .19), "shirt_dk", caps=(False, False))        # a floor cloth
    for x, dy, c, cap_ in ((9.27, .14, "canvas", "canvas_red"), (9.38, .21, "cart_green", "yellow"), (9.30, .33, "canvas", "wall_blue")):
        p.add(apto.bottle(c, cap_, .046, .29), at(x, y + dy, z, 30 * x))
    for x, dy, c, cap_, r, tall in ((9.42, .30, "lila", "canvas", .040, .25), (9.50, .42, "canvas", "canvas_red", .044, .28), (9.38, .47, "glass_lt", "zocalo_blue", .042, .27)):
        p.add(apto.bottle(c, cap_, r, tall), at(x, y + dy, z + 1.080, 40 * x))


def fuse(amps):
    """Screw-in fuse along +z: contact, porcelain, and a cap in the colour of its strength."""
    p = Part()
    r, color = {10: (.0165, "canvas_red"), 20: (.0235, "yellow"), 30: (.0325, "cart_green")}[amps]
    p.lathe([(r * .62, 0), (r * .62, .010), (r * .90, .012), (r * .90, .040)], 9, (0, 0, 0), "plate", colors=["chrome", "plate", "plate"])
    p.lathe([(r, .040), (r, .054), (r * .86, .058)], 9, (0, 0, 0), color)
    text(p, str(amps), r * .82, Matrix.Translation((0, 0, .0584)), "ink" if amps == 20 else "plate", 1.5, 1.3, lift=.0006)
    return p


def fuse_carton():
    """Cardboard box with the three fuses standing in it, on the cleaner's shelf."""
    p = Part()
    w, d, h = .25, .15, .062
    q = hollow(w, d, h, .006, "card", "card_dk", 0, top=True)
    p.add(q, at(0, d / 2, 0))
    text(p, "FUSIBLES", .024, frame((0, -d / 2 - .0008, .020), (1, 0, 0), UP), "ink", 1.35)
    for amps, x, y, turn in ((30, -.070, .008, -8), (10, .006, -.016, 12), (20, .072, .012, 5)):
        p.add(fuse(amps), Matrix.Translation((x, y, .008)) @ spin(turn) @ spin(180))
    return p


def fuse_box():
    """Steel box of the storey, in (u, v, n) from its middle: three empty sockets, and a lid that
    folds up against the wall with what somebody did not manage to burn."""
    p = Part()
    w, h, d = .46, .50, .11
    p.box((w, h, d), (0, 0, d / 2), "steel_dk", .008)
    p.bm.normal_update()
    moved, _ = p.sink(p.cut([f for f in p.bm.faces if f.normal.z > .9], rect(-w / 2 + .022, w / 2 - .022, -h / 2 + .022, h / 2 - .022), "Z"), (0, 0, -.094), "iron_lt")
    p.paint(moved, "wall_white_dk")
    n = d - .094
    for u, words in zip(SOCKETS, ("PUERTAS", "LUZ", "MOTOR")):
        p.lathe([(.056, 0), (.054, .020), (.042, .024), (.040, .004)], 12, (u, .045, n), "plate", caps=(False, False))
        flat(p, Matrix(), round_points(u, .045, .0405, 12), "ink", n + .003)
        flat(p, Matrix(), round_points(u, .045, .013, 6), "yellow_dk", n + .0042)
        p.box((.126, .040, .005), (u, -.075, n + .0025), "plate", .001)
        text(p, words, fit(words, .024, .126, 1.4), Matrix.Translation((u, -.075, n + .0052)), "ink", 1.4, lift=.0006)
        rod(p, [(u, .098, n + .008), (u * .6, .150, n + .008), (u * .6, .226, n + .008)], .005, "ink", 4)
    plot(p, Matrix(), [(-.016, -.185), (.006, -.150), (.000, -.166), (.016, -.166), (-.006, -.205), (.001, -.184)], "canvas_red", n + .001)      # a bolt: it bites
    # The lid, hinged above.
    m = frame((0, h / 2 + .008, d - .004), (1, 0, 0), (0, 1, -.17))
    rod(p, [m @ V((-w / 2 + .03, 0, 0)), m @ V((w / 2 - .03, 0, 0))], .006, "iron", 5)
    q = Part()
    q.box((w, h, .008), (0, h / 2 + .006, 0), "steel_dk", .002)
    for s in (-1, 1):
        q.box((.010, h, .014), (s * (w / 2 - .005), h / 2 + .006, .009), "steel")
    q.box((w - .02, .010, .014), (0, h + .001, .009), "steel")
    c = Matrix.Translation((0, .225, .0045))
    flat(q, c, [(-.19, -.150), (-.10, -.185), (.03, -.170), (.12, -.198), (.205, -.120), (.200, .045), (.150, -.010), (-.02, -.045), (-.13, -.020), (-.205, .010)], "iron_lt", .0004)       # soot
    flat(q, c, [(-.200, .150), (-.200, -.062), (-.150, -.088), (-.085, -.070), (-.020, -.098), (.045, -.080), (.105, -.092), (.150, -.058), (.200, -.066), (.200, .150)], "wool_dk", .0010)
    flat(q, c, [(-.200, .150), (-.200, -.046), (-.152, -.070), (-.085, -.054), (-.020, -.080), (.045, -.062), (.105, -.074), (.150, -.040), (.200, -.050), (.200, .150)], "paper", .0016)
    for i, words in enumerate(("EL MÁS GRUESO: MOTOR", "EL MÁS DELGADO: LUZ")):
        text(q, words, fit("EL MÁS GRUESO: MOTOR", .040, .42, 1.3), c @ Matrix.Translation((0, .100 - i * .055, 0)), "ink", 1.3, lift=.0022)
    # The third line is charcoal, down to the ends of its letters.
    plot(q, c, [(-.200, .012), (-.150, .020), (-.060, .008), (.020, .018), (.110, .006), (.200, .016), (.200, -.050), (.150, -.040), (.105, -.074), (.045, -.062), (-.020, -.080), (-.085, -.054), (-.152, -.070), (-.200, -.046)], "wool_dk", .0030)
    plot(q, c, [(-.200, .000), (-.146, .010), (-.062, -.004), (.018, .006), (.108, -.006), (.200, .004), (.200, -.050), (.150, -.040), (.105, -.074), (.045, -.062), (-.020, -.080), (-.085, -.054), (-.152, -.070), (-.200, -.046)], "ink", .0036)
    p.add(q, m)
    return p


def decree():
    """What the town hall hung in every lift; it can be read from the cabin's floor."""
    p = paper(.42, .56, "paper", "tape", .003)
    flat(p, Matrix(), rect(-.195, .195, .135, .245), "canvas_red", .0050)
    text(p, "DECRETO 091", fit("DECRETO 091", .060, .40, 1.4), Matrix.Translation((0, .190, 0)), "plate", 1.4, lift=.0062)
    text(p, "TOQUE DE QUEDA", fit("TOQUE DE QUEDA", .060, .42, 1.5), Matrix.Translation((0, .070, 0)), "ink", 1.5, lift=.0054)
    flat(p, Matrix(), rect(-.16, .16, .019, .023), "canvas_red", .0050)
    tall = min(fit(q, .060, .42, 1.2) for q in ("DE 9 DE LA NOCHE", "A 5 DE LA MAÑANA"))
    for i, words in enumerate(("DE 9 DE LA NOCHE", "A 5 DE LA MAÑANA")):
        text(p, words, tall, Matrix.Translation((0, -.040 - i * .075, 0)), "ink", 1.2, lift=.0054)
    for i in range(3):                                             # the small print
        flat(p, Matrix(), rect(-.16, (.16, .13, .05)[i], -.186 - i * .024, -.180 - i * .024), "shirt_dk", .0050)
    return p


def cuckoo():
    """House of the clock in (u, v, n) from the middle of its dial, without what moves."""
    p = Part()
    deep = .125
    faces = p.prism([(-.140, -.150), (.140, -.150), (.140, .125), (0, .275), (-.140, .125)], deep, Matrix(), "wood")
    p.bm.normal_update()
    moved, _ = p.sink(p.cut([f for f in faces if f.is_valid and f.normal.z > .9], rect(-.044, .044, .112, .200), "Z"), (0, 0, -.105), "inside")
    p.paint(moved, "inside")
    slope = math.atan2(.150, .140)
    for s in (-1, 1):                                              # roof, and a leaf carved on each side
        p.box((.250, .018, deep + .045), (s * .082, .196, (deep + .045) / 2), "wood_dk", turn=Matrix.Rotation(-s * slope, 3, "Z"))
        twig = Matrix.Translation((s * .150, -.115, .075)) @ spin(-s * 28)
        p.loft([[twig @ V(q) for q in ((0, -.085, .020), (0, -.085, .026))] + [twig @ V((0, -.080, .026))], [twig @ V(q) for q in ((s * .040, 0, .020), (0, 0, .034), (-s * .034, 0, .020))], [twig @ V(q) for q in ((0, .090, .020), (0, .090, .026), (0, .085, .026))]], "leaf_dk")
    p.box((.310, .024, deep + .020), (0, -.158, (deep + .020) / 2), "wood_dk", .005)
    p.box((.060, .060, .016), (0, .300, deep - .010), "leaf_dk", turn=Matrix.Rotation(math.pi / 4, 3, "Z"))
    p.lathe([(.112, 0), (.108, .012), (.094, .012), (.092, .006)], 16, (0, -.020 + .020, deep), "wood_lt", caps=(False, False))
    flat(p, Matrix(), round_points(0, 0, .0935, 16), "canvas", deep + .0055)
    for i in range(12):
        a, long = math.tau * i / 12, .013 if i % 3 else .0
        if long:
            c, s = math.sin(a), math.cos(a)
            stroke(p, Matrix.Translation((0, 0, deep)), (c * .076, s * .076), (c * .087, s * .087), .005, "ink", .0066)
    for words, u, v in (("12", 0, .077), ("3", .079, 0), ("6", 0, -.077), ("9", -.079, 0)):
        text(p, words, .024, Matrix.Translation((u, v, deep)), "ink", 1.5, 1.4, lift=.0066)
    for u, low in ((-.055, .385), (.050, .425)):                   # weights: two pine cones on their chains
        rod(p, [(u, -.165, .070), (u, -low + .066, .070)], .0028, "yellow_dk", 4)
        p.lathe([(.006, -.066), (.020, -.052), (.026, -.026), (.019, .004), (0, .016)], 7, (u, -low, .070), "wood_lt", axis="Y", colors=["wood_dk", "wood_lt", "wood", "wood_lt"], caps=(True, False))
    return p


def cuckoo_hand(long, wide, n, color="ink"):
    """Hand that points at twelve, turning about the middle of the dial."""
    p = Part()
    p.prism([(-wide / 2, -long * .16), (wide / 2, -long * .16), (wide / 2, long * .62), (wide * 1.5, long * .70), (0, long), (-wide * 1.5, long * .70), (-wide / 2, long * .62)], .002, Matrix.Translation((0, 0, n)), color)
    p.lathe([(.009, 0), (.008, .0034)], 8, (0, 0, n), color)
    return p


def cuckoo_leaf():
    p = Part()
    p.box((.084, .084, .008), (0, .156, .121), "wood_lt")
    for s in (-1, 1):
        q = Matrix.Translation((0, .156, .121)) @ (Matrix() if s > 0 else spin(180, "Y"))
        flat(p, q, apto.heart(0, 0, .024), "canvas_red", .0048)
    p.lathe([(.006, 0), (0, .006)], 6, (-.032, .156, .125), "yellow", caps=(True, False))
    return p


def cuckoo_bird():
    """The bird, its beak towards the room, with the key of the chest hanging from it."""
    p = Part()
    p.lathe([(.004, -.034), (.014, -.022), (.018, -.002), (.013, .014), (.006, .020)], 7, (0, -.004, 0), "wall_blue", turn=Matrix.Rotation(-.18, 3, "X"))
    p.lathe([(.006, .004), (.014, .010), (.0145, .020), (.008, .028), (0, .030)], 7, (0, .012, 0), "wall_blue", caps=(True, False))
    p.lathe([(.006, .027), (0, .042)], 5, (0, .010, 0), "orange", caps=(True, False))
    p.box((.020, .004, .020), (0, -.001, -.034), "zocalo_blue", turn=Matrix.Rotation(.35, 3, "X"))
    for s in (-1, 1):
        p.box((.005, .017, .034), (s * .0165, -.002, -.004), "zocalo_blue", turn=Matrix.Rotation(.2, 3, "X"))
        p.box((.003, .005, .005), (s * .0125, .018, .021), "ink")
    p.box((.018, .016, .004), (0, -.012, .0145), "canvas", turn=Matrix.Rotation(-.5, 3, "X"))
    p.add(key("yellow", .92), Matrix.Translation((0, .002, .036)) @ spin(-90))
    return p


def chest():
    """Chest of drawers with its back at y = 0; the hollow of the uppermost one is real."""
    p = Part()
    w, d, h = CHEST_SIZE
    a, z0, z1 = DRAWER
    p.box((w, d, h - .06), (0, -d / 2, .06 + (h - .06) / 2), "wood", .008)
    p.bm.normal_update()
    moved, _ = p.sink(p.cut([f for f in p.bm.faces if f.normal.y < -.9], [(-a, z0), (a, z0), (a, z1), (-a, z1)], "Y"), (0, d - .03, 0), "inside")
    p.paint(moved, "inside")
    p.box((w + .03, d + .015, .028), (0, -d / 2 - .004, h), "wood_dk", .008)
    for x in (-1, 1):
        p.box((.05, d - .04, .06), (x * (w / 2 - .04), -d / 2, .03), "wood_dk")
    for z in (.210, .470):
        p.box((w - .05, .020, .236), (0, -d - .006, z), "wood_lt", .006)
        for x in (-1, 1):
            p.lathe([(.009, 0), (.018, .018), (0, .026)], 6, (x * .20, -d - .015, z), "chrome", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    return p


def drawer():
    """The locked one, front and box, shut in its place."""
    p = Part()
    w, d, _ = CHEST_SIZE
    a, z0, z1 = DRAWER
    z = (z0 + z1) / 2
    p.box((w - .05, .020, z1 - z0 + .020), (0, -d - .011, z), "wood_lt", .006)
    p.add(hollow(a * 2 - .02, d - .06, .125, .012, "wood", "plank_lt", 0, top=True), at(0, -.062, z0 + .002))
    for x in (-1, 1):
        p.lathe([(.009, 0), (.018, .018), (0, .026)], 6, (x * .20, -d - .020, z), "chrome", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    m = frame((0, -d - .0212, z + .030), (1, 0, 0), UP)
    p.box((.040, .004, .052), (0, -d - .0225, z + .030), "yellow", .001)
    flat(p, m, round_points(0, .006, .0065, 7), "ink", .0040)
    flat(p, m, [(-.0032, .003), (-.0050, -.014), (.0050, -.014), (.0032, .003)], "ink", .0042)
    return p


def letter():
    """Folded letter, half open, lying along x."""
    p = Part()
    for s, z in ((-1, 0), (1, .0)):
        inner = [(0, .001), (s * .068, .001 if s < 0 else .022)]
        for side, lift in ((1, .0012), (-1, 0)):
            quad(p, [(inner[0][0], -.050, inner[0][1] + lift), (inner[1][0], -.050, inner[1][1] + lift), (inner[1][0], .050, inner[1][1] + lift), (inner[0][0], .050, inner[0][1] + lift)], "paper" if side > 0 else "shirt_dk", (0, 0, side))
    for i in range(5):
        y = .034 - i * .015
        quad(p, [(-.060, y - .0016, .0030), (-.010 - .012 * (i % 2), y - .0016, .0030), (-.010 - .012 * (i % 2), y + .0016, .0030), (-.060, y + .0016, .0030)], "wool_blue", UP)
    return p


def first_day():
    """His photograph in (u, v, n): the uniform, the red car and the white church on its hill."""
    p = apto.picture(.38, .46, "wood_lt", "canvas")
    rng = random.Random(27)
    P = lambda pts, c, k: plot(p, Matrix(), pts, c, .0125 + k * .0005)
    a, b = .160, (-.078, .205)
    P(rect(-a, a, *b), "glass_lt", 0)
    P([(-a, b[0]), (a, b[0]), (a, .085), (.125, .105), (.085, .142), (.030, .146), (-.040, .112), (-.100, .062), (-a, .048)], "hill_b", 1)
    P([(-a, b[0]), (a, b[0]), (a, .010), (.060, .030), (-.050, .018), (-a, -.010)], "hill_d", 2)
    P(rect(.034, .072, .142, .162), "plate", 2)                      # the church, very small and very white
    P([(.030, .162), (.076, .162), (.066, .172), (.040, .172)], "tile_a", 2)
    P(rect(.072, .088, .141, .182), "plate", 2)
    P([(.070, .182), (.090, .182), (.080, .198)], "tile_a", 2)
    line = Matrix.Translation((0, 0, .0125))
    stroke(p, line, (-a + .002, .062), (.052, .150), .0032, "ink", .0016)
    stroke(p, line, (.064, .052), (.064, .092), .005, "ink", .0016)
    stroke(p, line, (-.030, .064), (a - .003, .118), .0036, "ink", .0019)
    P([(-.004, -.066), (.134, -.066), (.144, -.050), (.144, .040), (.134, .052), (-.004, .052), (-.014, .040), (-.014, -.050)], "bus_red", 4)
    P(rect(-.014, .144, -.026, -.018), "plate", 5)
    for i in range(3):
        P(rect(-.004 + i * .050, .036 + i * .050, -.010, .036), "canvas", 5)
    # The man, one arm behind the door of his car.
    c = -.082
    P([(c - .066, b[0]), (c - .064, -.030), (c - .040, -.006), (c + .040, -.006), (c + .064, -.030), (c + .066, b[0])], "wool_blue", 6)
    P([(c - .016, -.006), (c + .016, -.006), (c, -.036)], "plate", 7)
    P([(c - .004, -.010), (c + .004, -.010), (c + .005, -.034), (c - .005, -.034)], "canvas_red", 8)
    for v in (-.046, -.060, -.073):
        P(round_points(c, v, .0038, 6), "yellow_lt", 7)
    P(rect(c - .012, c + .012, -.010, .014), "arepa_dk", 7)
    P(round_points(c, .032, .031, 10), "arepa", 8)
    P([(c - .032, .040), (c - .036, .066), (c, .076), (c + .036, .066), (c + .032, .040)], "canvas_red", 9)
    P([(c - .034, .036), (c + .034, .036), (c + .030, .043), (c - .030, .043)], "ink", 10)
    P(round_points(c, .058, .006, 6), "yellow_lt", 10)
    for s in (-1, 1):
        P(round_points(c + s * .011, .029, .0032, 6), "ink", 9)
    P([(c - .016, .020), (c - .009, .0115), (c, .009), (c + .009, .0115), (c + .016, .020)], "plate", 9)       # a smile with all his teeth
    room = .32
    for words, v in (("MI PRIMER DÍA", -.118), ("27 DE SEPTIEMBRE", -.170)):
        wide = sum(kit.GLYPHS[q][0] + 2.7 for q in words) / 7
        hand(p, words, min(.034, room / wide), Matrix.Translation((0, v, .0128)) @ spin(1.2), "wool_blue", rng, 1.15)
    return p


def tapes():
    """Yellow tape over the door of 401, frame to frame, with the seal of the health department."""
    p = Part()
    south = face_of(*SOUTH)
    a, b = HX1 - D501[1], HX1 - D501[0]
    m = south @ Matrix.Translation((0, 0, .030))
    for i, ((u0, v0), (u1, v1)) in enumerate((((a - .16, .52), (b + .16, 1.86)), ((a - .16, 1.90), (b + .16, .46)), ((a - .14, 1.35), (b + .14, 1.41)))):
        d = math.atan2(v1 - v0, u1 - u0)
        l = math.hypot(u1 - u0, v1 - v0)
        q = m @ Matrix.Translation(((u0 + u1) / 2, (v0 + v1) / 2, .004 * i)) @ spin(math.degrees(d))
        flat(p, q, rect(-l / 2, l / 2, -.042, .042), "yellow_lt", .001)
        n = 7
        for k in range(n):
            e = -l / 2 + l * (k + .5) / n
            if i < 2:
                flat(p, q, [(e - .055, -.042), (e - .005, -.042), (e + .055, .042), (e + .005, .042)], "ink", .0022)
        if i == 2:
            text(p, "NO ABRIR  NO ABRIR", .044, q, "ink", 1.4, lift=.0022)
    q = m @ Matrix.Translation(((a + b) / 2 + .02, 1.17, .012)) @ spin(-4)
    flat(p, q, rect(-.13, .13, -.075, .075), "plate", .001)
    flat(p, q, rect(-.13, .13, .058, .075), "canvas_red", .0018)
    flat(p, q, rect(-.13, .13, -.075, -.058), "canvas_red", .0018)
    text(p, "SECRETARÍA", .026, q @ Matrix.Translation((0, .022, 0)), "canvas_red", 1.3, lift=.0018)
    text(p, "DE SALUD", .026, q @ Matrix.Translation((0, -.022, 0)), "canvas_red", 1.3, lift=.0018)
    return p


def padlock():
    """Hasp from the leaf to the casing and, on it, a brass padlock with four wheels of numbers."""
    p = Part()
    u, v = LOCK
    m = face_of(*SOUTH)
    q, high = Part(), v + .100
    edge = HX1 - D501[1]                                           # the free edge of the leaf
    q.box((.075, .058, .006), (edge + .125, high, -.037), "steel_dk", .001)
    q.sweep([(-.0025, -.020), (.0025, -.020), (.0025, .020), (-.0025, .020)], [(edge + .130, high, -.032), (edge + .018, high, -.032), (edge + .010, high, .034), (u - .035, high, .034)], "steel", up=(0, 1, 0))
    for x in (.105, .145):
        q.lathe([(.006, 0), (0, .004)], 6, (edge + x, high + (.018 if x < .12 else -.018), -.034), "chrome", caps=(True, False))
    rod(q, [(u, high - .016, .030), (u, high - .016, .056), (u, high + .012, .056), (u, high + .012, .030)], .0045, "chrome", 5)
    n = .062
    q.box((.080, .078, .032), (u, v, n), "yellow", .006)
    q.box((.084, .012, .036), (u, v - .036, n), "yellow_dk", .002)
    rod(q, [(u - .024, v + .036, n), (u - .024, high - .004, n), (u - .012, high + .008, n), (u + .012, high + .008, n), (u + .024, high - .004, n), (u + .024, v + .036, n)], .0055, "chrome", 6)
    q.box((.070, .034, .003), (u, v + .002, n + .0165), "ink")
    for i in range(4):
        x = u - .0255 + i * .017
        q.box((.0140, .030, .008), (x, v + .002, n + .018), "steel", .002)
        text(q, "0", .015, Matrix.Translation((x, v + .002, n + .0222)), "ink", 1.35, lift=.0006)
    p.add(q, m)
    return p


def puzzles(k):
    """The loose pieces, each at its place and shut."""
    F = FLOOR
    piece = lambda name, part, m, z=0.0, pivot=(0, 0, 0): k.add(name, placed(part, m), z, tuple(m @ V(pivot)))
    # The mailbox of 704 and the cupboard under the stairs.
    u, v, a, b = box_704()
    piece("door_buzon", mail_leaf(), MAILS, F[1], (u - a, v, .1010))
    piece("prop_llave_aseo", cleaner_key(), MAILS, F[1], (u, v, .060))
    k.add("door_aseo", *[(part, 0, pivot) for part, pivot in (aseo_leaf(),)][0])
    piece("prop_fusibles", fuse_carton(), at(9.09, EDGE + .29, GROUND + 1.0805, 6))
    # The fuses in their sockets; the game shows each one when it is there.
    for i, (u, amps) in enumerate(zip(SOCKETS, (20, 10, 30))):
        piece(f"prop_fusible_{i + 1}", fuse(amps), FUSES @ Matrix.Translation((u, .045, .024)), F[2])
    # The cuckoo clock and the chest.
    piece("cucu_hora", cuckoo_hand(.054, .0075, .1335), CUCKOO, F[3], (0, 0, .1335))
    piece("cucu_minuto", cuckoo_hand(.080, .0055, .1375), CUCKOO, F[3], (0, 0, .1375))
    piece("door_cucu", cuckoo_leaf(), CUCKOO, F[3], (.042, .156, .125))
    piece("prop_cucu", cuckoo_bird(), CUCKOO @ Matrix.Translation((0, .162, .072)), F[3])
    piece("prop_cajon", drawer(), CHEST, F[3], (0, -CHEST_SIZE[1] - .021, (DRAWER[1] + DRAWER[2]) / 2))
    piece("prop_carta", letter(), CHEST @ at(.215, -CHEST_SIZE[1] - .155, DRAWER[1] + .0165, 9), F[3])
    # What shuts 401.
    k.add("prop_cinta_401", tapes(), F[4], (sum(D501[:2]) / 2, HY0 + .030, 1.20))
    k.add("prop_candado_401", padlock(), F[4], tuple(face_of(*SOUTH) @ V((*LOCK, .062))))


def placed(part, m):
    q = Part()
    q.add(part, m)
    return q


# -- assembly ----------------------------------------------------------------------------
FLOOR = {5: 0, 4: -STOREY, 3: -2 * STOREY, 2: -3 * STOREY, 1: GROUND}
MID = (SX0 + SX1) / 2
SY_WINDOW = SY1 + .02
# name: (position, direction that its -Y axis takes)
MARKS = {
    "spawn_hall_5": ((-1.05, HY0 + .95, 0), (1, 0)), "exit_street": ((EX, LY0 + 1.05, GROUND), (0, -1)),
    "use_lift_5": ((CX, HY1 - .67, 0), (0, 1)), "use_lift_0": ((CX, HY1 - .67, GROUND), (0, 1)),
    "use_aseo": ((WELL[0] + .71, EDGE - .55, GROUND), (0, 1)), "use_mailboxes": ((LX1 - .80, -1.47, GROUND), (1, 0)), "use_notices": ((LX1 - .85, .62, GROUND), (1, 0)), "use_desk": ((5.82, -3.95, GROUND), (-1, 0)),
    "use_door_501": ((sum(D501[:2]) / 2, HY0 + .55, 0), (0, -1)), "use_door_503": ((sum(D503[:2]) / 2, HY1 - .55, 0), (0, 1)), "use_door_basuras": ((sum(CHUTE[:2]) / 2, HY1 - .55, 0), (0, 1)),
    "light_hall_5": ((3.20, HYM, CEIL - .10), (0, -1)), "light_hall_5_window": ((HX1 - .02, HYM, 1.60), (-1, 0)), "light_hall_5_niche": ((HX0 - NICHE[2] + .06, HYM, 1.45), (1, 0)), "light_exit_sign": ((7.93, HY1 - .06, 2.42), (0, -1)),
    "light_hall_4_window": ((HX1 - .02, HYM, -STOREY + 1.80), (-1, 0)), "light_hall_4_niche": ((HX0 - NICHE[2] + .06, HYM, -STOREY + 1.45), (1, 0)), "light_candles_4": ((ALTAR - .03, HY0 + .32, -STOREY + .24), (0, 1)),
    "light_lantern_3": ((9.70, SY0 + .47, -2 * STOREY + .30), (0, 1)), "light_candles_3": ((4.48, HY0 + .40, -2 * STOREY + .30), (0, 1)), "light_candle_3_west": ((CAMP[0] + .62, HYM + .22, -2 * STOREY + 1.16), (1, 0)), "light_hall_3": ((8.13, HYM, -2 * STOREY + CEIL - .12), (0, -1)), "light_hall_2_window": ((HX1 - .02, HYM, -3 * STOREY + 1.60), (-1, 0)), "light_hall_2_niche": ((HX0 - NICHE[2] + .06, HYM, -3 * STOREY + 1.45), (1, 0)),
    "light_lobby_door": ((EX, LY0 + .04, GROUND + 1.45), (0, 1)), "light_lobby_desk": ((4.75, -3.95, GROUND + CEIL - .12), (0, -1)), "light_lobby_lift": ((7.00, 3.55, GROUND + CEIL - .12), (0, -1)), "light_lobby_shrine": ((LX0 + .22, -1.70, GROUND + 1.72), (1, 0)),
    "light_lobby_candles": ((LX1 - .22, .55, GROUND + .22), (-1, 0)),
    **{f"light_stairs_{n}": ((MID, SY_WINDOW - .05, FLOOR[n] - STOREY / 2 + 1.88), (0, -1)) for n in (5, 4, 3, 2)}, "light_stairs_6": ((MID, SY_WINDOW - .05, STOREY / 2 + 1.88), (0, -1)),
    **{f"light_emergency_{n}": ((7.93, SY0 + .12, FLOOR[n] + 2.48), (0, 1)) for n in (5, 3, 1)},
    # In front of what has to be found out.
    "use_buzon": ((LX1 - .74, -1.72, GROUND), (1, 0)), "use_fusibles": ((FUSES.translation.x, HY1 - .68, FLOOR[2]), (0, 1)), "use_decreto": ((CX - .06, CY + .20, 0), (-1, 0)),
    "use_cucu": ((CUCKOO.translation.x, HY1 - .72, FLOOR[3]), (0, 1)), "use_cajon": ((CHEST.translation.x, CHEST.translation.y + CHEST_SIZE[1] + .64, FLOOR[3]), (0, -1)),
    "use_altar": ((ALTAR - .28, HY0 + 1.14, FLOOR[4]), (0, -1)), "use_door_401": ((sum(D501[:2]) / 2, HY0 + .55, FLOOR[4]), (0, -1)),
    **{f"spot_cajon_{i + 1}": (level(FLOOR[3]) @ CHEST @ V((x, -CHEST_SIZE[1] - .15, DRAWER[1] + .014)), (0, 1)) for i, x in enumerate((.06, -.09, -.23))},
}


class Kit:
    """Collects the objects of one file; a mesh can stand in several places."""

    def __init__(self, name):
        self.root = kit.empty(name)
        self.objects = [self.root]

    def add(self, name, part, z=0.0, pivot=None):
        obj = part.finish(name, self.root, at=pivot)
        obj.location.z += z
        self.objects.append(obj)
        return obj

    def again(self, name, source, matrix):
        obj = bpy.data.objects.new(name, source.data)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = self.root
        obj.matrix_local = matrix
        self.objects.append(obj)
        return obj

    def mark(self, name, place, look, parent=None):
        obj = kit.empty(name)
        obj.parent = parent or self.root
        obj.empty_display_type, obj.empty_display_size = "ARROWS", .25
        obj.location = place
        obj.rotation_euler.z = math.atan2(look[1], look[0]) + math.pi / 2
        self.objects.append(obj)
        return obj


def start():
    apto.colours()
    kit.GLYPHS.update(GLYPHS)


# Degrees about z that open each leaf, exported as the extra `open` of its node. The leaves of
# the lift slide instead: .52 m along x, the left one towards -x.
OPEN = {"door_401": -88, "door_buzon": -105, "door_aseo": 95, "door_cucu": 110, "door_501": -88, "door_503": 88, "door_basuras": 88, "stair_door_5": 95, "stair_door_0": 95, "entrance_door_l": 88, "entrance_door_r": -88}


def build_tower():
    start()
    k = Kit("torre")
    for n, make in ((5, hall_5), (4, hall_4), (3, hall_3), (2, hall_2), (1, lobby)):
        k.add("lobby" if n == 1 else f"hall_{n}", make(), FLOOR[n])
    k.add("shaft", shaft())
    # Stairs: one mesh, five storeys. stairs_n goes down from storey n.
    first = k.add("stairs_5", stairs())
    for n in (6, 4, 3, 2):
        k.again(f"stairs_{n}", first, level((n - 5) * STOREY))
    k.add("stair_ends", stair_ends())
    face = face_of((SX1, SY0), (SX0, SY0))
    for n in range(1, 6):
        obj = k.add(f"number_{n}", storey_number(n))
        obj.matrix_local = level(FLOOR[n]) @ face @ Matrix.Translation((SX1 - 9.18, 1.62, 0))
        if n == 3:                                              # the barricade hides that wall
            obj.matrix_local = (level(FLOOR[n]) @ face_of((SX0, SY0), (SX0, SY1)) @ Matrix.Translation((.82, 1.66, 0)))
    lamp = {}
    for n, lit in ((5, True), (4, False), (3, True), (2, False), (1, True)):
        place = level(FLOOR[n]) @ face @ Matrix.Translation((SX1 - 7.93, 2.42, 0))
        if lit not in lamp:
            lamp[lit] = k.add(f"emergency_{n}", emergency(lit))
            lamp[lit].matrix_local = place
        else:
            k.again(f"emergency_{n}", lamp[lit], place)
    k.add("barricade", barricade(), FLOOR[3])

    # Fire doors: two that move, two that stand open for good, one that was torn off.
    hinge = lambda n, turn=0: Matrix.Translation((STAIRS[0] + .008, SY0 - .005, FLOOR[n])) @ spin(turn)
    fire = k.add("stair_door_5", stair_door())
    fire.matrix_local = hinge(5)
    k.again("stair_door_0", fire, hinge(1))
    k.again("stair_door_4_open", fire, hinge(4, 93))
    k.again("stair_door_2_open", fire, hinge(2, 97))
    k.again("barricade_door", fire, Matrix.Translation((8.775, SY0 + .05, FLOOR[3] + GAP[2] + .006)) @ spin(-90, "X"))

    # Lift.
    for s, side in ((-1, "l"), (1, "r")):
        place = lambda n: Matrix.Translation((CX + s * .2655, HY1 + .080, FLOOR[n]))
        obj = k.add(f"lift_door_5_{side}", lift_leaf(s))
        obj.matrix_local = place(5)
        k.again(f"lift_door_0_{side}", obj, place(1))
    car = k.add("lift_cabin", cabin())
    car.location = (CX, CY, 0)

    # Neighbours' doors, and the two leaves of the entrance.
    for name, side, colors, extra, plain in (("401", -1, ("wood_dk", "wood", "wood_lt"), None, False), ("501", -1, ("zocalo_blue", "blue_wood", "blue_wood_lt"), forced, True), ("503", 1, ("green_wood_dk", "green_wood", "green_wood_lt"), saint, False), ("basuras", 1, STEEL, blocked, True)):
        part, pivot = flat_door(name, side, colors, extra, plain)
        z = FLOOR[4] if name == "401" else 0
        k.add(f"door_{name}", part, z, pivot)
        k.add(f"hull_{name}", entry({"401": D501, "501": D501, "503": D503, "basuras": CHUTE}[name], side), z)     # goes once the place behind it is built
    for s, side in ((-1, "l"), (1, "r")):
        obj = k.add(f"entrance_door_{side}", gate_leaf(s))
        obj.location = (EX + s * HINGE[0], FRONT + HINGE[1], GROUND)

    puzzles(k)

    # Lamps that repeat.
    on = k.add("lamp_hall_5", tube_lamp(True))
    on.location = (3.20, HYM, CEIL)
    k.again("lamp_lobby_desk", on, Matrix.Translation((4.75, -3.95, GROUND + CEIL)) @ spin(90))
    off = k.add("lamp_hall_5_dead", tube_lamp(False))
    off.matrix_local = Matrix.Translation((10.30, HYM, CEIL - .13)) @ spin(12, "Y")
    k.again("lamp_hall_5_dead_2", off, Matrix.Translation((.80, HYM, CEIL)))
    k.again("lamp_hall_5_dead_3", off, Matrix.Translation((5.78, HYM, CEIL)))
    k.again("lamp_lobby_dead", off, Matrix.Translation((8.05, -.40, GROUND + CEIL)))
    k.again("lamp_lobby_lift", on, Matrix.Translation((7.00, 3.55, GROUND + CEIL)))
    k.again("lamp_lobby_dead_2", off, Matrix.Translation((8.60, -4.40, GROUND + CEIL)) @ spin(90))
    for name, degrees in OPEN.items():
        bpy.data.objects[name]["open"] = degrees
    for name, (place, look) in MARKS.items():
        k.mark(name, place, look)
    k.mark("light_lift", (0, 0, 2.18), (0, -1), car)
    return k.objects


# -- the building from the street -------------------------------------------------------------
# Facade space: origin on the ground at the middle of the entrance, front towards -Y.
DX, DY, DZ = EX, -FRONT, -GROUND + .32                      # facade = tower + (-DX, DY, DZ)
FIRST = .32                                                 # lobby floor over the street
Y0, YB = 3.60, BACK + DY                                    # front of the tower and its back
LEFT, RIGHT = -9.92, 4.80
CUTS = (LEFT, -6.965, -3.36, -1.74, RIGHT)                  # bays: 502's living room, its table and Lucia's window, the bow on the party wall, 501
PORCH = (.02, .95)                                          # balconies of 501: where they start and how far they stand out
seen = lambda o: (o[0] - DX, o[1] - DX, *o[2:])             # a flat's window in facade space
across = lambda o: (MIRROR - o[1], MIRROR - o[0], *o[2:])   # the same one in 501
MAIN, TABLE, ROOM = (seen(o) for o in (apto.WINDOW, apto.TABLE_WINDOW, apto.ROOM_WINDOW))
MAIN_1, TABLE_1, ROOM_1 = (seen(across(o)) for o in (apto.WINDOW, apto.TABLE_WINDOW, apto.ROOM_WINDOW))
REAR = [seen(o) for o in REAR_503]
SIDE = (SIDE_503[0] + DY, SIDE_503[1] + DY, *SIDE_503[2:])
SEAT = (NICHE[0] + DY, NICHE[1] + DY, *GLASS_BLOCKS)
WELL_LIGHT = (SX0 + .78 - DX, SX0 + 1.94 - DX, 1.62 - STOREY / 2, 2.14 - STOREY / 2)      # the stairs, seen from behind
TOPS = (9, 10, 11, 12)                                      # last storey of every bay: the building climbs to the east
PARAPET = .92
HALL = (WINDOW[0] + DY, WINDOW[1] + DY, *WINDOW[2:])
FACE = ("clay", "tile_b", "clay", "wall_terra_dk")          # tone of the brick, storey by storey


def floor_of(n):
    return FIRST + STOREY * (n - 1)


def cladding(p, place, width, z0, z1, holes, color, rng, bricks=5.0):
    """Flat stretch of brick with openings: a few darker courses and odd bricks."""
    us = sorted({0, width} | {u for h in holes for u in h[:2]})
    zs = sorted({z0, z1} | {z for h in holes for z in h[2:]})
    for a, b in zip(us, us[1:]):
        for c, d in zip(zs, zs[1:]):
            if not any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes):
                flat(p, place, rect(a, b, c, d), color, 0)
    for h in holes:                                             # soldier course over each window
        n = round((h[1] - h[0] + .16) / .11)
        for i in range(n):
            a = h[0] - .08 + (h[1] - h[0] + .16) * i / n
            flat(p, place, rect(a + .006, a + (h[1] - h[0] + .16) / n - .006, h[3] + .012, h[3] + .235), ("tile_a", "tile_c", "tile_a")[i % 3], .004)
    for _ in range(int(width * (z1 - z0) * bricks)):
        r = rng.randrange(int((z1 - z0) / .098) - 2) + 1
        u, v, w = rng.uniform(.03, width - .35), z0 + r * .098, rng.choice((.29, .29, .14))
        if not any(h[0] - w - .10 < u < h[1] + .10 and h[2] - .12 < v < h[3] + .25 for h in holes):
            flat(p, place, rect(u, u + w, v, v + .084), rng.choice([c for c in ("tile_d", "tile_b", "tile_a", "wall_terra_dk", "clay") if c != color]), .003)


SHOWS = ("curtain", "open", "half", "news", "drawn", "blind", "tape", "broken", "dark")


def pane(p, place, box, show, rng, columns=3, deep=.13, tint=("curtain", "canvas")):
    """Aluminium window seen from the street: opaque glass and what hangs behind it."""
    u0, u1, v0, v1 = box
    w = lambda u, v, n: place @ V((u, v, n))
    way = lambda *q: place.to_3x3() @ V(q)
    for q, look in (([w(u0, v0, 0), w(u0, v0, -deep), w(u0, v1, -deep), w(u0, v1, 0)], way(1, 0, 0)), ([w(u1, v0, 0), w(u1, v0, -deep), w(u1, v1, -deep), w(u1, v1, 0)], way(-1, 0, 0)), ([w(u0, v1, 0), w(u1, v1, 0), w(u1, v1, -deep), w(u0, v1, -deep)], way(0, -1, 0))):
        quad(p, q, "tile_d", look)
    m = place @ Matrix.Translation((0, 0, -deep))
    k, top = .045, v1 - .34 if v1 - v0 > .9 else v1
    lit = show.startswith("lit")
    flat(p, m, rect(u0, u1, v0, v1), "lamp" if lit else "inside" if show == "broken" else "glass", 0, GLOW if lit else 0)
    if not lit and show != "broken":                              # sky on the glass
        for a, b in ((.10, .24), (.30, .35)):
            d = (v1 - v0) * .45
            q = [(u0 + (u1 - u0) * a, v0), (u0 + (u1 - u0) * b, v0), (min(u1, u0 + (u1 - u0) * b + d), v1), (min(u1, u0 + (u1 - u0) * a + d), v1)]
            flat(p, m, q, "glass_lt", .002)
    folds = lambda a, b, lo, hi, colors: [flat(p, m, rect(a + (b - a) * i / n, a + (b - a) * (i + 1) / n, lo, hi - .0), colors[i % len(colors)], .004) for n in [max(2, round((b - a) / .16))] for i in range(n)]
    s = u1 - u0
    if show in ("curtain", "lit_curtain"):
        folds(u0, u0 + s * .30, v0, v1, tint)
        folds(u1 - s * .26, u1, v0, v1, tint)
    elif show == "half":
        folds(u0, u0 + s * rng.uniform(.45, .62), v0, v1, tint)
    elif show == "drawn":
        folds(u0, u1, v0, v1, tint)
    elif show == "blind":
        hi, lo = v1, v0 + (v1 - v0) * rng.choice((.35, .55))
        for i in range(int((hi - lo) / .085)):
            flat(p, m, rect(u0, u1, hi - (i + 1) * .085 + .014, hi - i * .085), "shirt", .004)
    elif show == "news":
        for i in range(columns):
            for j in range(2):
                a, h = u0 + s * i / columns, (top - v0) / 2
                if rng.random() < .85:
                    flat(p, m @ Matrix.Translation((a + s / columns / 2, v0 + h * (j + .5), 0)) @ spin(rng.uniform(-3, 3)), rect(-s / columns * .46, s / columns * .46, -h * .47, h * .47), rng.choice(("paper", "canvas", "shirt_dk")), .004)
    elif show == "broken":
        for q in ([(0, 0), (.32, 0), (.10, .20), (.05, .55), (0, .7)], [(1, 0), (1, .52), (.88, .30), (.72, .12), (.60, 0)], [(.2, 1), (.38, .72), (.47, .92), (.62, .80), (.70, 1)]):
            flat(p, m, [(u0 + s * a, v0 + (v1 - v0) * b) for a, b in q], "glass", .003)
        flat(p, m, rect(u0 + s * .70, u0 + s * .93, v0 - .35, v0 + (v1 - v0) * .8), tint[0], deep + .012)     # curtain blown out over the sill
    if show in ("tape", "lit_tape"):
        for i in range(columns):
            a, b = u0 + s * i / columns + .05, u0 + s * (i + 1) / columns - .05
            for k_, (c, d) in enumerate((((a, v0 + .05), (b, top - .05)), ((a, top - .05), (b, v0 + .05)))):
                stroke(p, m, c, d, .055, "canvas", .006 + .001 * k_)
    for q in (rect(u0, u0 + k, v0, v1), rect(u1 - k, u1, v0, v1), rect(u0 + k, u1 - k, v1 - k, v1), rect(u0 + k, u1 - k, v0, v0 + k)):
        flat(p, m, q, "chrome", .012)
    if top < v1:
        flat(p, m, rect(u0 + k, u1 - k, top - .022, top + .022), "chrome", .013)
    for i in range(1, columns):
        c = u0 + s * i / columns
        flat(p, m, rect(c - .026, c + .026, v0 + k, (top if top < v1 else v1 - k)), "chrome", .013)
    q = Part()
    block(q, (u0 - .07, u1 + .07), (v0 - .10, v0), (-deep, .07), "stone_lt", 0)
    p.add(q, place)
    return m


def shrub(p, place, u, rng, dry=True, k=1.0):
    """Tuft for a window box, in wall space."""
    for i in range(5):
        a, l = math.radians(rng.uniform(35, 145)), rng.uniform(.16, .34) * k
        d = V((math.cos(a), math.sin(a), rng.uniform(-.35, .5)))
        c = V((u + rng.uniform(-.05, .05), 0, 0))
        s = V((-d.y, d.x, 0)).normalized() * .035 * k
        color = rng.choice(("wool", "adobe_dk", "trunk", "leaf_dk") if dry else ("leaf_dk", "leaf", "leaf"))
        p.face([place @ (c - s * .4), place @ (c + d * l * .6 - s), place @ (c + d * l), place @ (c + d * l * .6 + s)], color)


def garments(p, a, b, rng, n=5, drop=.0):
    """Clothes on a line between two points."""
    a, b = V(a), V(b)
    path = [a.lerp(b, i / 6) - UP * (.10 * 4 * (i / 6) * (1 - i / 6)) for i in range(7)]
    rod(p, path, .007, "canvas", 3)
    along = (b - a).normalized()
    out = V((along.y, -along.x, 0))
    for i in range(n):
        t = (i + .5) / n
        c = a.lerp(b, t) - UP * (.10 * 4 * t * (1 - t) + .01)
        m = frame(c + out * .012, along, UP) @ spin(rng.uniform(-4, 4))
        kind = rng.choice(("shirt", "shirt", "trousers", "towel", "small"))
        color = rng.choice(("canvas_red", "plate", "wall_blue", "yellow_lt", "lila", "wool_blue", "rosado", "cart_green", "canvas"))
        shape = {"shirt": [(-.16, 0), (.16, 0), (.27, -.16), (.18, -.22), (.15, -.14), (.15, -.52), (-.15, -.52), (-.15, -.14), (-.18, -.22), (-.27, -.16)],
                 "trousers": [(-.14, 0), (.14, 0), (.17, -.68), (.04, -.68), (0, -.20), (-.04, -.68), (-.17, -.68)], "towel": rect(-.22, .22, -.62, 0),
                 "small": [(-.10, 0), (.10, 0), (.16, -.10), (.09, -.13), (.09, -.30), (-.09, -.30), (-.09, -.13), (-.16, -.10)]}[kind]
        flat(p, m, shape, color, 0)
        if kind == "towel":
            flat(p, m, rect(-.22, .22, -.56, -.47), "plate" if color != "plate" else "wall_blue", .003)


def heater(p, place, u, v):
    """Gas water heater under its tin hood, with the stain it leaves on the brick."""
    q = Part()
    q.box((.34, .52, .20), (0, 0, .10), "plate", .012)
    q.box((.10, .03, .008), (0, .10, .203), "ink")
    rod(q, [(0, .26, .10), (0, .50, .10), (0, .56, .22)], .045, "steel", 6)
    rod(q, [(-.08, -.26, .08), (-.08, -.62, .03)], .012, "wall_ochre", 4)
    p.add(q, place @ Matrix.Translation((u, v, 0)))
    flat(p, place, [(u - .10, v + .42), (u + .10, v + .42), (u + .17, v + .95), (u - .13, v + .88)], "wood_dk", .005)


def antenna(p, x, y, z, turn=0, h=1.7):
    m = at(x, y, z, turn)
    rod(p, [m @ V((0, 0, 0)), m @ V((0, 0, h))], .018, "steel_dk", 5)
    rod(p, [m @ V((-.55, 0, h - .08)), m @ V((.55, 0, h - .08))], .012, "steel", 4)
    for i in range(6):
        l = .20 + .045 * i
        rod(p, [m @ V((-.5 + i * .2, -l, h - .08)), m @ V((-.5 + i * .2, l, h - .08))], .008, "steel", 3)


def rounded(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def curtain_wall(p, path, z0, z1, color):
    """Vertical faces along a plan line whose outside is on the right."""
    for a, b in zip(path, path[1:]):
        quad(p, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], color, (b[1] - a[1], a[0] - b[0], 0))


def band(p, path, z0, z1, out, color):
    """Concrete strip along a plan line."""
    def shifted(k):
        q = [V((*c, 0)) for c in path]
        d = [(b - a).normalized() for a, b in zip(q, q[1:])]
        d = [d[0], *[(a + b).normalized() for a, b in zip(d, d[1:])], d[-1]]
        return [c + V((e.y, -e.x, 0)) * k for c, e in zip(q, d)]
    inner, outer = shifted(0), shifted(out)
    curtain_wall(p, [tuple(q.xy) for q in outer], z0, z1, color)
    for a, b, c, d in zip(inner, inner[1:], outer, outer[1:]):
        for z, look in ((z1, UP), (z0, -UP)):
            quad(p, [a + UP * z, b + UP * z, d + UP * z, c + UP * z], color, look)


def balcony(p, n, rng):
    """Ribbon balcony under the windows of 501; it turns the corner in a curve."""
    z = floor_of(n)
    x0, out = PORCH
    y, r = Y0 - out, .30
    edge = [(x0, Y0), *rounded(x0 + r, y + r, r, 180, 270, 3), *rounded(RIGHT - out, Y0, out, 270, 360, 6)]
    # Slab, floor and brick parapet with its coping.
    centre = (2.40, Y0)
    for face, look, c in ((z, UP, "tile_d"), (z - .18, -UP, "wall_white_dk")):
        for a, b in zip(edge, edge[1:]):
            quad(p, [(*a, face), (*b, face), (*centre, face)], c, look)
    band(p, edge, z - .18, z + .02, .05, "stone_lt")
    if n % 3 != 2:
        curtain_wall(p, edge, z + .02, z + .82, FACE[n % 4])
        curtain_wall(p, edge[::-1], z + .02, z + .82, "tile_d")
        band(p, edge, z + .82, z + .90, .06, "stone_lt")
        for a, b in zip(edge, edge[1:]):                              # a row of headers standing proud
            l = (V(b) - V(a)).length
            s = frame((*a, z), (b[0] - a[0], b[1] - a[1], 0), UP)
            for i in range(int(l / .24)):
                u = l * (i + .5) / int(l / .24)
                flat(p, s, rect(u - .055, u + .055, .55, .64), "tile_d", .003)
    else:
        for h in (.12, .88):
            rod(p, [(*q, z + h) for q in edge], .022, "iron", 5)
        for a, b in zip(edge, edge[1:]):
            k = max(1, round((V(b) - V(a)).length / .17))
            for i in range(k):
                c = V(a).lerp(V(b), i / k)
                rod(p, [(*c, z + .02), (*c, z + .88)], .010, "iron", 3)
    # Life on it.
    if n % 2 == 0:
        a, b = (.35, y + .22, z + 1.96), (3.75, y + .34, z + 1.96)
        garments(p, a, b, rng, 6)
        for q in (a, b):
            rod(p, [(q[0], q[1], z), (q[0], q[1], z + 1.99)], .016, "steel_dk", 4)
    if n in (4, 7, 9):
        s = frame((2.30, y - .07, z + .90), (1, 0, 0), UP)
        flat(p, s, rect(-.55, .55, -.95, .02), ("canvas", "rosado", "wall_blue_dk")[n % 3], .012)
        for u in (-.32, 0, .32):
            flat(p, s, rect(u - .05, u + .05, -.95, .02), ("canvas_red", "plate", "yellow_lt")[n % 3], .015)
    if n in (3, 5, 8, 11):
        for i in range(4):
            q = Part()
            q.lathe([(.075, 0), (.10, .19), (.085, .19)], 7, (0, 0, 0), "tile_c")
            shrub(q, frame((0, 0, .18), (1, 0, 0), UP), 0, rng, i % 3 != 1, 1.2)
            p.add(q, at(.40 + i * .36, y + .20, z))
    if n in (6, 12):
        p.lathe([(.12, 0), (.14, .04), (.14, .42), (.06, .52), (.06, .60)], 8, (2.0, Y0 - .20, z), "gas")


def glass_door(p, w, h, show, rng, tint):
    m = Matrix.Translation((0, 0, 0))
    pane(p, m, (0, w, 0, h), show, rng, 2, .035, tint)


def bow():
    """Plan of the curved bay."""
    a, b, out = CUTS[2], CUTS[3], .62
    w = (b - a) / 2
    r = (w * w + out * out) / (2 * out)
    t = math.degrees(math.asin(w / r))
    return rounded((a + b) / 2, Y0 - out + r, r, -90 - t, -90 + t, 8)


def glass_blocks(p, m, box):
    """The window at the end of a hallway, from outside."""
    u0, u1, v0, v1 = box
    flat(p, m, rect(*box), "glass_lt", .001)
    n, k = 7, round((v1 - v0) / ((u1 - u0) / 7))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        flat(p, m, rect(u - .012, u + .012, v0, v1), "wall_white_dk", .003)
    for i in range(k + 1):
        v = v0 + (v1 - v0) * i / k
        flat(p, m, rect(u0, u1, v - .012, v + .012), "wall_white_dk", .004)


def tower_body():
    p = Part()
    rng = random.Random(1974)
    front = lambda x: frame((x, Y0, 0), (1, 0, 0), UP)
    kinds = ("curtain", "news", "half", "drawn", "broken", "blind", "open", "dark", "tape")
    tints = (("curtain", "canvas"), ("wall_green", "wall_green_dk"), ("wool_lt", "shirt_dk"), ("wall_terra", "wall_ochre"), ("glass_lt", "wall_blue"))
    kind, tint = lambda n, k: kinds[(n * 4 + k * 5 + n // 3) % 9], lambda n, k: tints[(n * 2 + k) % 5]
    span = lambda start, o, z: (min(abs(o[0] - start), abs(o[1] - start)), max(abs(o[0] - start), abs(o[1] - start)), z + o[2], z + o[3])
    for n in range(2, 13):
        z, up, tone = floor_of(n), floor_of(n + 1), FACE[n % 4]
        low = z if n > 2 else 0                                 # first metres, hidden behind the roofs

        def stretch(m, start, width, items, bricks):
            """Wall with its windows; each item is (opening, columns, what shows, tint)."""
            boxes = [span(start, o, z) for o, *_ in items]
            cladding(p, m, width, low, up, boxes, tone, rng, bricks)
            for box, (_, columns, show, cloth) in zip(boxes, items):
                if show == "blocks":
                    glass_blocks(p, m, box)
                elif show:
                    pane(p, m, box, show, rng, columns, tint=cloth)
            return boxes

        # Living rooms of the 02 flats.
        if n <= TOPS[0]:
            m = front(LEFT)
            box = stretch(m, LEFT, CUTS[1] - LEFT, [(MAIN, 3, n != 5 and kind(n, 0), tint(n, 0))] if n > 2 else [], 5)
            if n == 5:
                home(p, m, box[0], rng)
            elif n in (4, 7, 8):
                planter(p, m, box[0], rng, n != 7)
            elif n in (6, 9):
                a, b, v, _ = box[0]
                for u in (a, b):
                    rod(p, [m @ V((u, v + .12, .02)), m @ V((u, v + .12, .55))], .012, "steel", 4)
                garments(p, m @ V((a, v + .12, .52)), m @ V((b, v + .12, .52)), rng, 4)
        # Their tables and the bedrooms that look at the street.
        if n <= TOPS[1]:
            m = front(CUTS[1])
            box = stretch(m, CUTS[1], CUTS[2] - CUTS[1], [(TABLE, 2, "lit_curtain" if n == 5 else kind(n, 1), tints[0] if n == 5 else tint(n, 1)), (ROOM, 2, n != 5 and kind(n, 2), tint(n, 3))] if n > 2 else [], 5)
            if n == 5:
                lucia(p, m, box[1], rng)
            elif n in (3, 6, 10):
                planter(p, m, box[1], rng, n != 6)
            if n in (4, 8):
                heater(p, m, (box[0][1] + box[1][0]) / 2, z + 1.05)
        # Bow of plain brick over the party wall, with a lozenge pattern in relief and the vents of the kitchens.
        if n <= TOPS[2]:
            path = bow() if n > 3 else [(CUTS[2], Y0), (CUTS[3], Y0)]
            curtain_wall(p, path, low, up, tone)
            if n == 4:
                for a, b in zip(path, path[1:]):
                    quad(p, [(*a, z), (*b, z), (b[0], Y0, z), (a[0], Y0, z)], "stone_lt", -UP)
            if n > 3:
                for i, (a, b) in enumerate(zip(path, path[1:])):
                    s, l = frame((*a, z), (b[0] - a[0], b[1] - a[1], 0), UP), (V(b) - V(a)).length
                    w = l / 2 - .028
                    for j in range(8):
                        if i in (3 - min(j, 7 - j), 4 + min(j, 7 - j)):
                            v = .24 + j * .325
                            loop = lambda c, d: [s @ V(q) for q in ((l / 2 - w + c, v + c, d), (l / 2 + w - c, v + c, d), (l / 2 + w - c, v + .16 - c, d), (l / 2 - w + c, v + .16 - c, d))]
                            p.loft([loop(0, 0), loop(.010, .055)], "tile_a", caps=(False, True))
                    if i == 6 and n % 2:
                        flat(p, s, rect(l / 2 - .11, l / 2 + .11, 1.94, 2.18), "steel_dk", .012)
                        for r in range(4):
                            flat(p, s, rect(l / 2 - .095, l / 2 + .095, 1.965 + r * .052, 1.985 + r * .052), "ink", .014)
        # The 01 flats, the same in the mirror, behind their balconies.
        stretch(front(CUTS[3]), CUTS[3], RIGHT - CUTS[3], [(ROOM_1, 2, "drawn" if n == 5 else kind(n, 3), tint(n, 4)), (TABLE_1, 2, "dark" if n == 5 else kind(n, 4), tint(n, 2)),
                                                          (MAIN_1, 3, {5: "half", 10: "lit_curtain"}.get(n) or kind(n, 6), tint(n, 2))], 5)
        if n > 2:
            balcony(p, n, rng)
        # East side with the windows of the hallways, west side with the smallest bedroom of the 03 flats.
        stretch(frame((RIGHT, Y0, 0), (0, 1, 0), UP), Y0, YB - Y0, [(HALL, 3, {4: "news", 5: "news"}.get(n, "open" if n % 2 else "dark"), tints[0])] if n > 2 else [], .9)
        if n <= TOPS[0]:
            stretch(frame((LEFT, YB, 0), (0, -1, 0), UP), YB, YB - Y0, [(SIDE, 2, "drawn" if n == 5 else kind(n, 7), tint(n, 1)), (SEAT, 1, "blocks", None)] if n > 2 else [], .7)
        # Back: 03 flats and the slits of the stairs.
        edge = next(CUTS[i] for i in range(4) if n <= TOPS[i])
        items = [(o, 3, kind(n, 5 + i), tint(n, i)) for i, o in enumerate(REAR) if o[0] > edge + .05]
        stretch(frame((RIGHT, YB, 0), (-1, 0, 0), UP), RIGHT, RIGHT - edge, [*items, (WELL_LIGHT, 3, "dark", tints[0])] if n > 2 else [], .5)
        # Concrete edge of each slab.
        if n > 2:
            for i, path in enumerate(([(LEFT, Y0), (CUTS[1], Y0)], [(CUTS[1], Y0), (CUTS[2], Y0)], bow() if n > 3 else [(CUTS[2], Y0), (CUTS[3], Y0)], [(CUTS[3], Y0), (PORCH[0], Y0)])):
                if n <= TOPS[i]:
                    band(p, path, z - .15, z + .03, .045, "stone_lt")
            band(p, [(RIGHT, Y0), (RIGHT, YB), (edge, YB)], z - .15, z + .03, .045, "stone_lt")
            if n <= TOPS[0]:
                band(p, [(LEFT, YB), (LEFT, Y0)], z - .15, z + .03, .045, "stone_lt")
    # Fins between the bays carry the eye up.
    for i in (1, 2, 3):
        x = CUTS[i]
        block(p, (x - .09, x + .09), (Y0 - .16, Y0 + .10), (0, floor_of(max(TOPS[i - 1], TOPS[i]) + 1) + PARAPET), "tile_d", 0)
    # Terraces: every bay ends a storey above the one to its left.
    for i, (a, b) in enumerate(zip(CUTS, CUTS[1:])):
        z = floor_of(TOPS[i] + 1)
        edge = bow() if i == 2 else [(a, Y0), (b, Y0)] if i < 3 else [(a, Y0), (RIGHT, Y0), (RIGHT, YB)]
        tone = FACE[(TOPS[i] + 1) % 4]
        band(p, edge, z - .15, z + .03, .045, "stone_lt")
        curtain_wall(p, edge, z + .03, z + PARAPET, tone)
        curtain_wall(p, edge[::-1], z + .03, z + PARAPET, "tile_d")
        band(p, edge, z + PARAPET, z + PARAPET + .09, .06, "stone_lt")
        quad(p, [(a, Y0 - .02, z), (b, Y0 - .02, z), (b, YB, z), (a, YB, z)], "zocalo_grey", UP)
        if i == 2:
            for c, d in zip(edge, edge[1:]):
                quad(p, [(*c, z), (*d, z), (d[0], Y0, z), (c[0], Y0, z)], "zocalo_grey", UP)
        # Side wall that shows above the lower terrace, and the back.
        below = floor_of(TOPS[i - 1] + 1) if i else z
        quad(p, [(a, Y0, below), (a, YB, below), (a, YB, z + PARAPET), (a, Y0, z + PARAPET)], tone, (-1, 0, 0))
        block(p, (a - .09, a + .06) if i else (a - .06, a + .09), (Y0, YB), (z + PARAPET, z + PARAPET + .09), "stone_lt", 0)
        for look, y in ((1, YB), (-1, YB - .01)):
            quad(p, [(a, y, z), (b, y, z), (b, y, z + PARAPET), (a, y, z + PARAPET)], "tile_b" if look > 0 else "tile_d", (0, look, 0))
        block(p, (a, b), (YB - .09, YB + .06), (z + PARAPET, z + PARAPET + .09), "stone_lt", 0)
    roofs(p, rng)
    return p


def planter(p, m, box, rng, dry=True):
    """Concrete window box."""
    q = Part()
    a, b, v = box[0] - .06, box[1] + .06, box[2]
    block(q, (a, b), (v - .46, v - .10), (0, .34), "stone_lt", .012)
    p.add(q, m)
    flat(p, m @ Matrix.Translation((0, v - .098, 0)) @ spin(-90, "X"), rect(a + .04, b - .04, -.30, -.04), "wood_dk", .001)
    for i in range(5):
        shrub(p, m @ Matrix.Translation((0, v - .10, .18)), a + (b - a) * (i + .5) / 5, rng, dry or i % 2, 1.0)


def home(p, m, box, rng):
    """502: the striped blanket, the taped glass and the lamp behind them."""
    u0, u1, v0, v1 = box
    g = pane(p, m, box, "lit", rng, 3)
    s = (u1 - u0) / 3
    for i in range(3):
        a, b = u0 + s * i + .05, u0 + s * (i + 1) - .05
        for k, (c, d) in enumerate((((a, v0 + .05), (b, v1 - .40)), ((a, v1 - .40), (b, v0 + .05)))):
            stroke(p, g, c, d, .045, "canvas", .0145 + .001 * k)
    # From here the blanket hangs on the right half and slips at one corner.
    stripes = ("wool", "canvas_red", "canvas", "wool", "wool_blue", "canvas", "wool", "canvas_red", "canvas", "wool")
    lo, mid = v0 + .02, u0 + (u1 - u0) * .47
    for i, c in enumerate(stripes):
        t0, t1 = i / len(stripes), (i + 1) / len(stripes)
        h = lambda t, right: v1 - .03 - (0 if right else .24) - (v1 - .05 - lo - (0 if right else .24)) * t
        flat(p, g, [(mid, h(t1, False)), (u1 - .02, h(t1, True)), (u1 - .02, h(t0, True)), (mid, h(t0, False))], c, .0085)
    for i in range(3):
        a = u0 + .03 + i * .11
        flat(p, g, rect(a, a + .11, v0, v1), ("curtain", "canvas")[i % 2], .0085)
    planter(p, m, box, rng)
    # Lucia's paper windmill, stuck in the dry earth where she can see it turn.
    c = m @ Matrix.Translation((u0 + .42, v0 + .30, .20))
    rod(p, [c @ V((0, -.40, 0)), c @ V((0, 0, 0))], .012, "canvas", 4)
    for i, color in enumerate(("canvas_red", "yellow_lt", "wall_blue", "lila")):
        flat(p, c @ spin(90 * i + 14), [(0, 0), (.20, .02), (.17, .15)], color, .012 + .002 * i)


def lucia(p, m, box, rng):
    """Her window: lilac curtains and paper stars on the glass."""
    g = pane(p, m, box, "curtain", rng, 2, tint=("lila", "rosado"))
    for u, v, c in ((.44, .42, "yellow_lt"), (.60, .75, "canvas_red"), (.66, .30, "yellow_lt"), (.50, .60, "plate")):
        flat(p, g, star(box[0] + (box[1] - box[0]) * u, box[2] + (box[3] - box[2]) * v, .085), c, .015)


def roofs(p, rng):
    """What people keep on their terraces, and the tank over everything."""
    a, b, c, d = (floor_of(t + 1) for t in TOPS)
    garments(p, (-9.6, 5.0, a + 1.9), (-7.3, 5.0, a + 1.9), rng, 5)
    for x in (-9.6, -7.3):
        rod(p, [(x, 5.0, a), (x, 5.0, a + 2.0)], .025, "steel_dk", 5)
    antenna(p, -9.2, 7.5, a, 20)
    antenna(p, -4.2, 6.0, b, -35, 2.0)
    antenna(p, -2.5, 5.2, c, 60, 1.8)
    # Lift house and water tank.
    block(p, (1.9, 4.4), (7.6, 12.6), (d, d + 2.7), "tile_b", 0)
    block(p, (1.75, 4.55), (7.45, 12.75), (d + 2.7, d + 2.9), "stone_lt", .02)
    flat(p, frame((3.15, 7.6, d), (1, 0, 0), UP), rect(-.45, .45, 0, 2.0), "zocalo_green", .01)
    for s in (-1, 1):
        for y in (8.6, 10.2):
            rod(p, [(3.15 + s * .75, y, d + 2.9), (3.15 + s * .75, y, d + 3.5)], .05, "iron", 5)
    p.lathe([(1.05, 0), (1.12, .10), (1.12, 1.55), (.95, 1.75), (.25, 1.95), (.25, 2.05)], 12, (3.15, 9.4, d + 3.45), "steel", colors=["steel_dk", "steel", "steel_dk", "steel", "steel_dk"])
    antenna(p, 1.9, 5.4, d, 15, 2.4)
    # A sheet over the parapet of the 02 flats asks the whole city for help.
    x, y, v = (CUTS[1] + CUTS[2]) / 2, Y0 - .09, b + PARAPET + .10
    s = frame((x, y, v), (1, 0, 0), UP)
    q = [(-1.62, -1.16), (-.62, -1.24), (.62, -1.18), (1.64, -1.26), (1.58, 0), (-1.58, 0)]
    flat(p, s, q, "plate", 0)
    hand(p, "AYUDA", .68, s @ Matrix.Translation((0, -.61, .012)), "canvas_red", random.Random(3), 1.5)
    quad(p, [(x - 1.58, y, v), (x + 1.58, y, v), (x + 1.58, y + .22, v), (x - 1.58, y + .22, v)], "plate", UP)


def entrance():
    """Everything within reach of whoever arrives on foot."""
    p = Part()
    rng = random.Random(502)
    w, top = 3.65, 3.96
    m = frame((-w, 0, 0), (1, 0, 0), UP)
    a, b, h = GLAZED[0] - EX + w, GLAZED[1] - EX + w, FIRST + GLAZED[2]
    opening = (a, b, 0, h)
    us, zs = (0, a, b, w * 2), (0, h, top)
    for i in range(3):
        for j in range(2):
            if (i, j) != (1, 0):
                flat(p, m, rect(us[i], us[i + 1], zs[j], zs[j + 1]), "stone", 0)
    masonry(p, m, (0, w * 2), (.46, top - .12), [opening], rng, h=.098, relief=.06, margin=.055)
    for r in ((0, a), (b, w * 2)):                                  # washed-gravel plinth
        q = Part()
        block(q, r, (0, .46), (0, .055), "zocalo_grey", .012)
        p.add(q, m)
    for x, s in ((-w, -1), (w, 1)):
        cladding(p, frame((x, 3.6 if s < 0 else 0, 0), (0, s, 0), UP), 3.6, 0, top, [], "clay", rng, 5)
    quad(p, [(-w, 0, top - .30), (w, 0, top - .30), (w, 3.6, top - .30), (-w, 3.6, top - .30)], "zocalo_grey", UP)
    curtain_wall(p, [(w, .22), (-w, .22)], top - .30, top, "tile_d")
    for xs, ys in (((-w - .05, w + .05), (-.06, .22)), ((-w - .05, -w + .20), (.22, 3.55)), ((w - .20, w + .05), (.22, 3.55))):
        block(p, xs, ys, (top, top + .10), "stone_lt", .012)
    # Two low steps of worn terrazzo.
    for ys, z, x in (((-1.10, 0), .16, 2.30), ((-.76, 0), .32, 1.96)):
        block(p, (-x, x), ys, (z - .16, z), "stone_lt", .010)
        block(p, (-x, x), (ys[0] - .012, ys[0] + .05), (z - .035, z + .002), "zocalo_grey", 0)
    # Canopy with rounded corners; the name stands on its edge, clear of everything.
    r, x1, y1 = .55, 2.76, -1.35
    plan = [(-x1, 0), *rounded(-x1 + r, y1 + r, r, 180, 270, 4), *rounded(x1 - r, y1 + r, r, 270, 360, 4), (x1, 0)]
    z0, z1 = 2.90, 3.07
    p.loft([[(x, y, z0) for x, y in plan], [(x, y, z1) for x, y in plan]], "stone_lt", colors=lambda i, j: "kerb" if j % 2 else None)
    for i in range(5):                                              # drips
        x = -2.2 + i * 1.05 + rng.uniform(-.2, .2)
        flat(p, frame((x, y1, z1), (1, 0, 0), UP), [(-.05, 0), (.06, 0), (.03, -.13), (-.01, -.10)], "stone_dk", .002)
    for x, lit in ((-.95, True), (.95, False)):
        p.lathe([(.17, 0), (.15, -.05)], 10, (x, -.62, z0), "plate")
        p.lathe([(.14, -.052), (0, -.058)], 10, (x, -.62, z0), "lamp" if lit else "shirt_dk", slot=GLOW if lit else 0, caps=(False, False))
    name, tall = "EDIFICIO LOS CERROS", .335
    s = frame((0, y1 + .13, z1 + .07 + tall / 2), (1, 0, 0), UP)
    text(p, name, tall, s @ Matrix.Translation((0, 0, .045)), "wall_ochre", 1.45)
    text(p, name, tall, s @ Matrix.Translation((.012, -.012, 0)), "wood_dk", 1.55)
    half = measure(name, tall, 1.45) / 2
    for z in (z1 + .055, ):
        block(p, (-half - .05, half + .05), (y1 + .10, y1 + .15), (z - .055, z + .012), "iron", 0)
    # Intercom and the number of the street.
    q = Part()
    q.box((.34, .62, .045), (0, 0, .0225), "steel", .008)
    flat(q, Matrix(), rect(-.12, .12, .17, .27), "ink", .046)
    for i in range(5):
        flat(q, Matrix(), rect(-.10, .10, .184 + i * .016, .190 + i * .016), "steel_dk", .047)
    for r_ in range(11):
        for c in range(4):
            u, v = -.105 + c * .070, -.265 + r_ * .036
            ours = (r_, c) == (3, 1)
            flat(q, Matrix(), rect(u - .026, u + .026, v - .012, v + .012), "yellow_lt" if ours else "plate", .0465, GLOW if ours else 0)
    p.add(q, m @ Matrix.Translation((w + 2.12, 1.62, .012)))
    put(p, sign("26-41", .46, .22, "zocalo_blue"), m, w + 2.72, 2.22, .012)
    # Notice pasted on the brick when nobody was let in any more.
    put(p, written(.52, .44, ("NO HAY", "NADIE.", "NO TIMBRE"), rng, "canvas_red", "plate", .085), m, w + 2.72, 1.52, .016, 2)
    # Dry planter on the left, broken pots, and what the wind has left.
    x0, x1_, yp = -3.55, -2.42, -.72
    for xs, ys in (((x0, x1_), (yp, yp + .12)), ((x0, x0 + .12), (yp + .12, -.0)), ((x1_ - .12, x1_), (yp + .12, .0))):
        block(p, xs, ys, (0, .56), "tile_b", 0)
        block(p, (xs[0] - .02, xs[1] + .02), (ys[0] - .02, ys[1] + .0), (.56, .62), "stone_lt", .008)
    face = frame((x0, yp, 0), (1, 0, 0), UP)
    masonry(p, face, (0, x1_ - x0), (.02, .56), [], rng, h=.090, relief=.1)
    quad(p, [(x0 + .10, yp + .10, .50), (x1_ - .10, yp + .10, .50), (x1_ - .10, 0, .50), (x0 + .10, 0, .50)], "wood_dk", UP)
    for i in range(9):
        shrub(p, frame((x0 + .22 + (i % 5) * .19, yp + .24 + .26 * (i % 2), .50), (math.cos(i * 1.3), math.sin(i * 1.3), 0), UP), 0, rng, i != 4, 1.7)
    p.add(calle.rubbish_bag(6), at(3.12, -.42, 0, 40))
    p.add(calle.rubbish_bag(3), at(2.72, -.62, 0, 160) @ Matrix.Scale(.86, 4))
    p.add(calle.newspaper(12), at(1.05, -.42, .322, 24) @ Matrix.Scale(.8, 4))
    p.add(suitcase("wall_ochre_dk", "wood_dk", .50, .34, .17), Matrix.Translation((-1.62, -.40, .405)) @ spin(24) @ spin(90, "X") @ Matrix.Translation((0, 0, -.17)))
    return p


def stub():
    """Shallow, dim lobby behind the glass, for whoever looks in from the street."""
    p = Part()
    x, y0, y1, z0, z1 = 2.6, .20, 3.40, FIRST, FIRST + CEIL
    terrazzo(p, -x, x, y0, y1, random.Random(2), .52, ("stone_lt", "kerb"), chips=0, z=z0, under=(0, 0, 0, 0))
    for q, look, c in (([(-x, y1, z0), (x, y1, z0), (x, y1, z1), (-x, y1, z1)], (0, -1, 0), "inside"), ([(-x, y0, z0), (-x, y1, z0), (-x, y1, z1), (-x, y0, z1)], (1, 0, 0), "tile_d"),
                       ([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], (-1, 0, 0), "green_wood_dk"), ([(-x, y0, z1), (x, y0, z1), (x, y1, z1), (-x, y1, z1)], (0, 0, -1), "stone_dk"),
                       ([(-x, y0, z0), (GLAZED[0] - EX, y0, z0), (GLAZED[0] - EX, y0, z1), (-x, y0, z1)], (0, 1, 0), "inside"), ([(GLAZED[1] - EX, y0, z0), (x, y0, z0), (x, y0, z1), (GLAZED[1] - EX, y0, z1)], (0, 1, 0), "inside"),
                       ([(GLAZED[0] - EX, y0, z0 + GLAZED[2]), (GLAZED[1] - EX, y0, z0 + GLAZED[2]), (GLAZED[1] - EX, y0, z1), (GLAZED[0] - EX, y0, z1)], (0, 1, 0), "inside")):
        quad(p, q, c, look)
    block(p, (-2.45, -1.55), (1.2, 3.0), (z0, z0 + 1.05), "wood_dk", .01)
    for s in (-1, 1):
        p.lathe([(.20, z0), (.20, z1)], 8, (s * 1.72 + .0, 3.1, 0), "zocalo_green", caps=(False, False))
    flat(p, frame((0, y1, z0), (1, 0, 0), UP), rect(.42, 1.42, 0, 2.1), "zocalo_green", .01)
    flat(p, frame((0, y1, z0), (1, 0, 0), UP), rect(-1.20, -.20, 0, 2.1), "steel_dk", .01)
    return p


def build_front():
    start()
    k = Kit("torre_fachada")
    k.add("tower_front", tower_body())
    k.add("entrance", entrance())
    k.add("lobby_stub", stub())
    k.add("entrance_glazing", glazing(), FIRST)
    for s, side in ((-1, "l"), (1, "r")):
        obj = k.add(f"entrance_door_{side}", gate_leaf(s))
        obj.location = (s * HINGE[0], HINGE[1], FIRST)
    k.mark("mark_exit", (0, -1.75, 0), (0, -1))
    k.mark("light_entrance", (-.95, -.62, 2.80), (0, -1))
    k.mark("light_502", ((MAIN[0] + MAIN[1]) / 2, Y0 - .25, floor_of(5) + 1.55), (0, -1))
    return k.objects


# -- pictures -------------------------------------------------------------------------------
EYE = apto.EYE
F4, F3, F2, F1 = (FLOOR[n] for n in (4, 3, 2, 1))
# Standing eye, or the game's camera behind the father's shoulder ("_3").
VIEWS = {
    "h5_a": ((-1.55, 4.25, EYE), (11.6, 4.20, 1.30)), "h5_b": ((11.1, 4.25, EYE), (-2.5, 4.15, 1.20)), "h5_out": ((-1.10, 2.10, EYE), (-1.30, 5.2, 1.20)), "h5_niche": ((1.4, 4.35, EYE), (-2.5, 4.10, 1.05)), "h5_rota": ((-.95, 3.55, EYE), (-1.10, 5.2, 1.15)),
    "h5_bay": ((-.10, 4.75, EYE), (1.6, 3.2, .85)), "h5_wall": ((-.6, 3.6, EYE), (1.2, 5.2, 1.3)), "h5_503": ((4.35, 3.7, EYE), (2.9, 5.2, 1.0)), "h5_503_open": ((2.6, 3.7, EYE), (3.2, 5.2, 1.0)), "h5_hose": ((4.9, 4.7, EYE), (2.7, 3.2, 1.25)), "h5_lift": ((6.0, 3.50, EYE), (6.4, 5.15, 1.35)), "h5_meters": ((6.1, 4.85, EYE), (6.0, 3.25, 1.45)),
    "h5_501": ((9.3, 4.80, EYE), (10.2, 3.2, 1.0)), "h5_basuras": ((9.7, 3.65, EYE), (10.7, 5.15, 1.0)), "h5_end": ((8.6, 4.15, EYE), (11.6, 4.20, 1.25)), "h5_west": ((8.0, 4.0, EYE), (-2.5, 4.25, 1.20)), "h5_doors": ((9.3, 4.7, EYE), (10.6, 3.0, 1.1)), "h5_3": ((-1.95, 4.75, 1.80), (6.0, 3.95, 1.20)), "h5_stairs": ((7.93, 5.9, EYE), (8.1, 3.2, 1.35)),
    "s5_down": ((8.0, 5.65, EYE), (9.3, 8.75, -.6)), "s5_gate": ((9.4, 5.70, EYE), (7.7, 7.35, 1.2)), "s5_half": ((9.3, 9.65, -1.44 + EYE), (7.6, 6.15, -1.9)), "s5_number": ((8.0, 7.05, -STOREY + EYE + .4), (9.0, 5.35, -STOREY + 1.45)),
    "s4_land": ((9.35, 6.65, F4 + EYE), (7.7, 5.15, F4 + 1.2)), "h4_door": ((8.6, 4.85, F4 + EYE), (10.2, 3.3, F4 + .75)), "h4_w": ((7.6, 4.3, F4 + EYE), (-2.4, 4.1, F4 + 1.05)), "h4_wing": ((3.3, 4.2, F4 + EYE), (-2.4, 4.1, F4 + .95)), "h4_e": ((5.0, 4.20, F4 + EYE), (11.6, 4.20, F4 + 1.2)), "h4_in": ((7.93, 5.9, F4 + EYE), (8.3, 3.2, F4 + 1.2)),
    "s3_above": ((7.6, 9.65, F3 + 1.44 + EYE), (8.7, 5.95, F3 + .9)), "s3_foot": ((7.75, 7.35, F3 + EYE + .2), (9.4, 5.95, F3 + 1.0)), "s3_crouch": ((7.75, 6.11, F3 + 1.02), (9.6, 6.11, F3 + .75)), "s3_up": ((9.25, 8.65, F3 - 1.08 + EYE), (9.3, 6.15, F3 + .55)), "s3_land": ((7.75, 6.65, F3 + EYE), (9.3, 6.05, F3 + .8)), "s3_3": ((7.45, 7.95, F3 + 2.0), (8.9, 5.95, F3 + .7)),
    "h3_w": ((7.4, 4.20, F3 + EYE), (1.0, 4.15, F3 + 1.0)), "h3_e": ((6.4, 4.20, F3 + EYE), (11.3, 4.20, F3 + 1.1)), "h3_door": ((8.6, 3.6, F3 + EYE), (8.9, 6.4, F3 + 1.1)), "h3_camp": ((5.9, 4.7, F3 + EYE), (3.2, 3.4, F3 + .5)), "h3_in": ((7.93, 5.9, F3 + EYE), (8.1, 3.2, F3 + 1.3)),
    "h2_a": ((7.55, 4.35, F2 + EYE), (11.0, 4.10, F2 + .55)), "h2_golosa": ((8.2, 4.80, F2 + EYE), (9.9, 3.95, F2)), "h2_bike": ((8.6, 4.75, F2 + EYE - .2), (7.9, 3.4, F2 + .4)), "h2_w": ((8.4, 4.25, F2 + EYE), (3.0, 4.15, F2 + 1.1)), "h2_gate": ((5.2, 4.3, F2 + EYE), (-2.4, 4.1, F2 + .9)), "h2_b": ((11.2, 4.45, F2 + EYE), (8.0, 4.05, F2 + .7)),
    "s2_land": ((9.35, 6.65, F2 + EYE), (7.7, 5.15, F2 + 1.0)), "s1_foot": ((7.8, 7.95, F1 + EYE + .55), (9.0, 5.45, F1 + .95)), "s1_door": ((9.4, 5.75, F1 + EYE), (7.6, 6.65, F1 + 1.0)),
    "lift_in": ((CX, 4.50, EYE), (CX, 6.35, 1.25)), "lift_out": ((CX - .1, 6.60, EYE), (CX + .15, 4.15, 1.2)), "lift_panel": ((5.75, 5.75, EYE), (6.85, 6.50, 1.25)), "lift_wall": ((6.6, 6.55, EYE), (5.4, 5.95, 1.3)),
    "l_in": ((7.9, 1.9, F1 + EYE), (6.8, -5.5, F1 + 1.0)), "l_door": ((7.0, -1.2, F1 + EYE), (7.0, -6.4, F1 + 1.2)), "l_back": ((7.4, -5.9, F1 + EYE), (6.6, 2.4, F1 + 1.15)), "l_desk": ((7.0, -3.4, F1 + EYE), (4.4, -4.0, F1 + 1.05)),
    "l_desk_in": ((4.1, -2.5, F1 + EYE), (5.2, -4.5, F1 + .75)), "l_rack": ((5.9, -2.9, F1 + EYE), (3.6, -3.6, F1 + 1.5)), "l_board": ((8.6, .9, F1 + EYE), (10.4, .5, F1 + 1.4)), "l_mail": ((9.1, -1.5, F1 + EYE), (10.4, -1.5, F1 + 1.2)),
    "l_sofa": ((7.8, -3.3, F1 + EYE), (10.2, -4.7, F1 + .5)), "l_nw": ((8.3, -2.0, F1 + EYE), (4.2, 1.8, F1 + 1.2)), "l_wait": ((6.2, 2.6, F1 + EYE), (10.4, 4.0, F1 + 1.0)), "l_garden": ((8.3, 3.0, F1 + EYE), (3.6, 4.0, F1 + .8)), "l_lift": ((7.6, .4, F1 + EYE), (6.9, 5.2, F1 + 1.25)), "l_all": ((9.9, 4.9, F1 + 1.9), (5.5, -4.0, F1 + .9)), "l_west": ((8.0, -.9, F1 + EYE), (3.6, -.8, F1 + 1.1)), "l_3": ((8.2, 2.1, F1 + 1.8), (6.6, -4.5, F1 + .9)), "l_exit_3": ((7.5, -2.3, F1 + 1.75), (6.9, -6.4, F1 + 1.05)),
}


def shine(energy=1.0):
    """Stand-ins for the game's lights, on the exported marks."""
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("overcast")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (*kit.linear("B9C6D2"), 1)
    back.inputs[1].default_value = 1.1

    def lamp(kind, place, power, color, look=None, **more):
        data = bpy.data.lights.new("lamp", kind)
        data.energy, data.color = power * energy, kit.linear(color)
        for key, value in more.items():
            setattr(data, key, value)
        obj = bpy.data.objects.new("lamp", data)
        obj.location = place
        if look:
            obj.rotation_euler = V(look).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(obj)
        obj.visible_camera = obj.visible_glossy = False
        return obj

    where = lambda name: bpy.data.objects[name].matrix_world.translation
    day = "C6D6E4"
    for name in [o.name for o in bpy.data.objects if o.name.startswith("light_")]:
        q = where(name)
        if name in ("light_hall_5_window", "light_hall_4_window", "light_hall_2_window"):
            lamp("AREA", q - V((.10, 0, 0)), {"light_hall_5_window": 34, "light_hall_4_window": 24, "light_hall_2_window": 42}[name], day, (-1, 0, -.12), shape="RECTANGLE", size=1.25, size_y=1.2)
        elif name.endswith("_niche"):
            lamp("AREA", q + V((.10, 0, 0)), 16, day, (1, 0, -.10), shape="RECTANGLE", size=1.1, size_y=1.4)
        elif name.startswith("light_stairs"):
            lamp("AREA", q - V((0, .12, 0)), 34, day, (0, -1, -.45), shape="RECTANGLE", size=1.1, size_y=.45)
        elif name.startswith("light_emergency"):
            lamp("POINT", q + V((0, .12, 0)), 9, "FFE0A8", shadow_soft_size=.08)
        elif name == "light_lobby_door":
            lamp("AREA", q + V((0, .06, 0)), 130, day, (0, 1, -.16), shape="RECTANGLE", size=3.1, size_y=2.1)
        elif name == "light_lift":
            lamp("POINT", q - V((0, 0, .10)), 16, "FFF0D0", shadow_soft_size=.12)
        elif name in ("light_hall_5", "light_hall_3", "light_lobby_desk", "light_lobby_lift"):
            lamp("AREA", q - V((0, 0, .04)), {"light_hall_5": 26, "light_hall_3": 12, "light_lobby_desk": 34, "light_lobby_lift": 16}[name], "FFE9C4", (0, 0, -1), shape="RECTANGLE", size=1.0, size_y=.3)
        elif name == "light_exit_sign":
            lamp("POINT", q - V((0, .12, .10)), 3.0, "4FD08A", shadow_soft_size=.08)
        elif name == "light_lantern_3":
            lamp("POINT", q + V((-.02, .02, .06)), 19, "FFB45E", shadow_soft_size=.05)
        elif "candle" in name or "shrine" in name:
            lamp("POINT", q, 5, "FF9E4A", shadow_soft_size=.04)
    return lamp


def bring(name, matrix=Matrix()):
    """A delivered file, set down in the picture."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    for obj in fresh:
        obj.rotation_mode = "XYZ"
        if obj.parent is None:
            obj.matrix_world = matrix @ obj.matrix_world
    bpy.context.view_layer.update()
    return {o.name.split(".")[0]: o for o in fresh}


def pose_for(name, parts):
    """Open what the picture needs open."""
    turn = lambda key, degrees: setattr(parts[key], "rotation_euler", (0, 0, math.radians(degrees)))
    slide = lambda key, dx: setattr(parts[key], "location", parts[key].location + V((dx, 0, 0)))
    if name.startswith("lift") or name == "h5_open":
        slide("lift_door_5_l", -.52)
        slide("lift_door_5_r", .52)
    if name.startswith(("s5", "h5_open")):
        turn("stair_door_5", 95)
    if name.startswith("s1"):
        turn("stair_door_0", 95)
    if name == "h5_out":
        turn("door_front", 88)
    if name in ("h5_doors", "h5_503_open"):
        turn("door_501", -80)
        turn("door_503", 80)
        turn("door_basuras", 80)


def look(folder, wanted):
    parts = bring("torre")
    parts["door_front"] = bring("apartamento")["door_front"]
    shine()
    rest = {k: (o.location.copy(), o.rotation_euler.copy()) for k, o in parts.items()}
    for name in wanted:
        for k, (a, b) in rest.items():
            parts[k].location, parts[k].rotation_euler = a, b
        pose_for(name, parts)
        path = os.path.join(folder, f"torre_{name}.png")
        apto.shoot(path, *VIEWS[name], samples=24)
        bpy.context.scene.camera.data.clip_start = .05
        print("LOOK", path)


WIDE = {"casa_candelaria_b": 3.2, "casa_candelaria": 3.2, "casa_ocre": 2.45, "casa_verde": 2.15, "casa_blanca": 3.0, "casa_terracota": 3.6}


def street(facade=True):
    """The west end of the street as the game sets it, turned so that the tower keeps
    its own axes; without the tower's file it is the view from its steps."""
    pose = lambda x, y, turn, z=0: Matrix.Translation((x, y, z)) @ spin(turn)
    home = pose(0, 0, 180) @ Matrix.Translation((0, 16.6, 0))         # from street space to the tower's
    if facade:
        bring("torre_fachada", Matrix())
    kits = {}

    def lay(name, m):
        if name not in kits:
            kits[name] = [(o, o.matrix_world.copy()) for o in bring(name, Matrix.Translation((0, -900, 0))).values() if o.type == "MESH"]
        for o, w in kits[name]:
            c = bpy.data.objects.new(o.name, o.data)
            bpy.context.scene.collection.objects.link(c)
            c.matrix_world = home @ m @ Matrix.Translation((0, 900, 0)) @ w

    rows = ((-1, 5.05, ["casa_candelaria_b", "casa_terracota", "casa_ocre", "casa_verde"], ["casa_blanca", "casa_ocre", "casa_candelaria", "casa_verde", "casa_terracota"]),
            (1, 2.40, ["casa_blanca", "casa_ocre", "casa_terracota", "casa_verde"], ["casa_verde", "casa_candelaria_b", "casa_ocre", "casa_blanca", "casa_candelaria"]))
    for side, start_, down, up in rows:
        for names, step in ((down, -1), (up, 1)):
            y = start_
            for name in names:
                lay(name, pose(side * 6.35, y + step * WIDE[name], -90 * side))
                y += step * WIDE[name] * 2
    parts = bring("calle", Matrix.Translation((0, -900, 0)))
    piece = lambda key, m: (lambda c: (bpy.context.scene.collection.objects.link(c), setattr(c, "matrix_world", home @ m)))(bpy.data.objects.new(key, parts["calle_" + key].data))
    for i in range(-5, 12):
        piece(("road_a", "road_b")[(i * 2 // 3) % 2], pose(0, 2 + 4 * i, 180 * (i % 2)))
        for s in (-1, 1):
            piece(("pavement_a", "pavement_b")[(i + (s > 0)) % 2], pose(s * calle.ROAD / 2, 2 + 4 * i, 0 if s > 0 else 180))
    for x, y in ((2.74, -13.2), (-2.74, -4.4), (2.74, 4.4), (-2.74, 14.0)):
        piece("lamp_post", pose(x, y, 0, calle.KERB))
    earth = Part()
    earth.face([(-300, -300, -.08), (300, -300, -.08), (300, 300, -.08), (-300, 300, -.08)], "joint")
    earth.finish("earth")
    bpy.context.view_layer.update()


def overcast(energy=1.0):
    """Day 23: a white sky without a sun, a little brighter from the south."""
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("overcast")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (*kit.linear("AEBBC6"), 1)
    back.inputs[1].default_value = 1.1 * energy
    data = bpy.data.lights.new("sun", "SUN")
    data.energy, data.angle, data.color = 2.1 * energy, math.radians(24), kit.linear("FFF0DC")
    sun = bpy.data.objects.new("sun", data)
    sun.rotation_euler = V((.52, .62, -.80)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(sun)


FRONTS = {
    "f_5": ((.6, -5.0, 1.65), (0, 0, 2.15)), "f_20": ((.9, -20, 1.65), (-.6, 3, 7.6)), "f_60": ((.6, -60, 1.75), (-.4, 3, 11.5)), "f_door": ((1.6, -2.7, 1.65), (.7, 0, 1.5)), "f_up": ((-1.8, -9.5, 1.65), (-3.6, 3.6, 13.5)),
    "f_502": ((-6.6, -4.5, 13.2), (-5.4, 3.6, 13.4)), "f_corner": ((4.2, -6.5, 15.5), (2.4, 4.5, 15.6)), "f_top": ((-4, -28, 24), (-2.4, 5, 27)), "f_right": ((16, -12, 20), (1.5, 6, 19)), "f_left": ((-20, -10, 24), (-4, 6, 20)), "f_back": ((-13, 42, 26), (-2.4, 18, 16)), "f_501": ((3.4, -4.5, 13.2), (2.2, 3.6, 13.4)), "f_mid": ((-2.5, -32, 1.75), (-1.6, 3, 11.0)),
}


def look_front(folder, wanted):
    street()
    overcast()
    for name in wanted:
        path = os.path.join(folder, f"torre_{name}.png")
        apto.shoot(path, *FRONTS[name], samples=32)
        print("LOOK", path)


SHOTS = {
    "torre": ((-1.55, 4.38, 1.64), (9.0, 4.12, 1.24), None), "torre_escalera": ((7.50, 7.55, F3 + 2.19), (8.85, 5.85, F3 + .84), None),
    "torre_porteria": ((9.45, 4.80, F1 + 1.66), (6.0, -4.6, F1 + 1.00), None), "torre_fachada": ((1.15, -29, 1.7), (-1.0, 3.6, 13.0), 14.8),
}


def preview(name, size=(1920, 1080), samples=256, folder=None):
    """The delivered files in the mood of day 23."""
    if name == "torre_fachada":
        street()
        overcast(1.05)
    else:
        parts = bring("torre")
        bring("apartamento")
        shine()
        pose_for(name, parts)
    eye, target, lens = SHOTS[name]
    path = os.path.join(folder or kit.PREVIEWS, f"{name}.png")
    apto.shoot(path, eye, target, lens, size, samples)
    print("SHOT", path)


def deliver(name, objects):
    print("STATS", name, kit.stats(objects))
    for obj in objects:
        if obj.type == "MESH":
            print("STATS %-20s %6d" % (obj.name, kit.stats([obj])[0]))
    kit.save_blend(name)
    path = apto.export(name, objects)
    print("EXPORT", path, os.path.getsize(path))


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        inside, outside = [q for q in wanted[2:] if q in VIEWS], [q for q in wanted[2:] if q in FRONTS]
        if inside:
            look(wanted[1], inside)
            kit.reset()
        if outside:
            look_front(wanted[1], outside)
    elif wanted[:1] == ["preview"]:
        draft = "draft" in wanted                              # small ones, into the folder given last
        for shot in [q for q in wanted[1:] if q in SHOTS] or SHOTS:
            kit.reset()
            preview(shot, *(((960, 540), 48, wanted[-1]) if draft else ()))
    else:
        if "torre_fachada" not in wanted:
            deliver("torre", build_tower())
            kit.reset()
        if "torre" not in wanted:
            deliver("torre_fachada", build_front())
