"""The floor of the square: chunky setts in rows along its length, and pavements with
thick kerb stones.

A tile of setts is 5 m along X and 4 m along Y. Its ends are toothed: every row begins and
ends as far off the line as in all the others, so any two tiles interlock, also turned
round. What lies at a place of its own, like the hollow of a puddle or an iron cover, goes
by the places of the scene: such a tile is built for its spot (`at`).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import calle
import kit
from kit import Part

V = Vector
WIDE, LONG, ROWS = 5.0, 4.0, 14
# Close greys, cooler and darker than those of the street; a few warm ones and worn pale ones.
COLORS = {
    "sett_a": "7F7A78", "sett_b": "726E6E", "sett_c": "8B8582", "sett_d": "676466", "sett_e": "79767A",
    "sett_warm": "8D8073", "sett_warm_dk": "7D7167", "sett_pale": "A29B92",
    "sett_wet": "504F55", "sett_wet_dk": "434349", "sett_wet_lt": "5E5C60", "seam": "37353A",
    "flag_a": "A0988F", "flag_b": "928B85", "flag_c": "ACA49A", "moss": "6C7A33",
    "kerb_a": "A39A90", "kerb_b": "948C84", "kerb_c": "B3AA9E", "soil": "4A3A30",
}
MIX = ("sett_a", "sett_b", "sett_c", "sett_d", "sett_e", "sett_warm", "sett_warm_dk", "sett_pale")
PLAIN, WORN, DARK = (24, 22, 16, 13, 15, 4, 4, 2), (20, 12, 24, 6, 12, 9, 6, 9), (18, 26, 8, 24, 18, 2, 4, 1)
TOP = -.004                      # of an average stone: nobody stands higher or lower than before
# How far off the line every row begins. Read from the other end it is the same with the sign
# changed, which is what lets a tile be turned round.
HALF = (.12, -.07, .17, -.13, .05, -.17, .10)
TEETH = (*HALF, *(-t for t in reversed(HALF)))
# The rows are not all as wide, and neither is that lost by turning.
_W = (.281, .296, .272, .290, .279, .298, .284)
WIDTHS = (*_W, *reversed(_W))
assert abs(sum(WIDTHS) - LONG) < 1e-6


def colours():
    """New swatches after those of the palette. Their place in the picture lies beyond its
    edge, but the builders only read their number from it."""
    for name, value in COLORS.items():
        if name not in kit.PALETTE:
            kit.PALETTE[name] = value
            kit.NAMES.append(name)


def slab(part, box, rng, color, top, drop=lambda x, y: 0, soft=.025, down=.021, low=-.074, gap=.010, chop=.032, jitter=.014, tilt=.019):
    """A stone with worn, uneven corners: an eight-sided cap, a wide slope around it and steep sides."""
    x0, x1, y0, y1 = box
    j = lambda: gap + rng.uniform(0, jitter)
    outer = [(x0 + j(), y0 + j()), (x1 - j(), y0 + j()), (x1 - j(), y1 - j()), (x0 + j(), y1 - j())]
    cx, cy, tx, ty = (x0 + x1) / 2, (y0 + y1) / 2, rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt)
    high = lambda x, y: top + (x - cx) * tx + (y - cy) * ty - drop(x, y)
    inner = []
    for i, (x, y) in enumerate(outer):
        s, k = soft * rng.uniform(.75, 1.35), chop * rng.uniform(.5, 1.7)
        inner.append((x + (s if x < cx else -s), y + (s if y < cy else -s), min(k, .3 * (x1 - x0), .3 * (y1 - y0))))
    cap = []
    for i, (x, y, k) in enumerate(inner):
        for other in (inner[i - 1], inner[(i + 1) % 4]):
            way = V((other[0] - x, other[1] - y)).normalized() * k
            cap.append((x + way.x, y + way.y))
    verts = part.bm.verts.new
    cap = [verts((x, y, high(x, y))) for x, y in cap]
    rim = [verts((x, y, high(x, y) - down * rng.uniform(.85, 1.35))) for x, y in outer]
    foot = [verts((x, y, min(low, v.co.z - .004))) for (x, y), v in zip(outer, rim)]
    face, faces = part.bm.faces.new, []
    faces.append(face(cap))
    for i in range(4):
        n = (i + 1) % 4
        faces.append(face((rim[i], cap[2 * i + 1], cap[2 * i])))
        faces.append(face((rim[i], rim[n], cap[2 * n], cap[2 * i + 1])))
        faces.append(face((foot[i], foot[n], rim[n], rim[i])))
    part.paint(faces, color)


def without(box, hole):
    """What a square hole leaves of a stone, as smaller stones."""
    (x0, x1, y0, y1), (hx, hy, half) = box, hole
    a, b, c, d = max(x0, hx - half), min(x1, hx + half), max(y0, hy - half), min(y1, hy + half)
    if a >= b or c >= d:
        return [box]
    rest = [(x0, a, y0, y1), (b, x1, y0, y1), (a, b, y0, c), (a, b, d, y1)]
    return [r for r in rest if r[1] - r[0] > .07 and r[3] - r[2] > .07]


def cuts(rng, start, end, avoid):
    """Where a row is jointed: stones of some 32 cm, now and then one of 38 or more, no joint in line with one of the row before."""
    best, most = None, -1
    for _ in range(60):
        n = rng.choice((15, 15, 16))
        sizes = [rng.uniform(1.16, 1.38) if rng.random() < .16 else rng.uniform(.84, 1.10) for _ in range(n)]
        at, joints = start, []
        for s in sizes[:-1]:
            at += s * (end - start) / sum(sizes)
            joints.append(at)
        near = min((abs(a - b) for a in joints for b in avoid), default=1)
        if near > most:
            best, most = joints, near
        if most > .065:
            break
    return [start, *best, end]


class Puddle:
    """The hollow under a puddle: an ellipse turned about the vertical, with bays and
    tongues, all of them within the water that the browser draws."""
    DEEP = .050

    def __init__(self, x, y, a, b, turn):
        self.x, self.y, self.a, self.b, self.turn = x, y, a, b, math.radians(turn)
        rng = random.Random(round(1000 * (x + y)))
        self.waves = [(n, size * rng.uniform(.8, 1.2), rng.uniform(0, math.tau)) for n, size in ((2, .10), (3, .13), (5, .09))]

    def far(self, x, y):
        """0 in the middle and 1 on its edge."""
        dx, dy = x - self.x, y - self.y
        c, s = math.cos(self.turn), math.sin(self.turn)
        u, v = (dx * c + dy * s) / self.a, (dy * c - dx * s) / self.b
        way = math.atan2(v, u)
        return math.hypot(u, v) * (1.12 + sum(size * math.sin(n * way + at) for n, size, at in self.waves))

    def drop(self, x, y):
        return self.DEEP * math.exp(-self.far(x, y) ** 2.4)


def setts(seed, mix=PLAIN, at=(0, 0, 0), puddles=(), holes=(), inside=None, near=None):
    """A tile. `at` is its place and turn (0 or 180) in the scene, in whose metres `puddles`,
    `holes` (x, y, half a side) and `inside` (x0, x1) are. `near(x, y)` gives another colour
    than the mix, or None."""
    part, rng = Part(), random.Random(seed)
    sign = -1 if at[2] % 360 == 180 else 1
    world = lambda x, y: (at[0] + sign * x, at[1] + sign * y)
    part.face([(-WIDE / 2, -LONG / 2, -.078), (WIDE / 2, -LONG / 2, -.078), (WIDE / 2, LONG / 2, -.078), (-WIDE / 2, LONG / 2, -.078)], "seam")
    holes = [(sign * (x - at[0]), sign * (y - at[1]), half) for x, y, half in holes]

    def drop(x, y):
        x, y = world(x, y)
        return sum(p.drop(x, y) for p in puddles)

    y, before = -LONG / 2, []
    for r in range(ROWS):
        joints = cuts(rng, -WIDE / 2 + TEETH[r], WIDE / 2 + TEETH[r], before)
        for a, b in zip(joints, joints[1:]):
            tone, high = rng.choices(MIX, mix)[0], TOP + rng.uniform(-.0085, .0070)
            boxes = [(a, b, y, y + WIDTHS[r])]
            for hole in holes:
                boxes = [rest for box in boxes for rest in without(box, hole)]
            for box in boxes:
                wx, wy = world((box[0] + box[1]) / 2, (box[2] + box[3]) / 2)
                if inside and not inside[0] < wx < inside[1]:
                    continue
                wet = min((p.far(wx, wy) for p in puddles), default=9)
                if wet < 1.45 or wet < 1.9 and rng.random() < .5:
                    tone = rng.choice(("sett_wet", "sett_wet_dk", "sett_wet_lt") if wet < 1.45 else ("sett_wet_lt", "sett_d"))
                if .55 < wet < 1.5:                      # some stones of the edge stand out of the water and others are lost in it
                    high += rng.choice((-.012, -.006, 0, .006, .011))
                slab(part, box, rng, near and near(wx, wy) or tone, high, drop)
            if r and rng.random() < .10 and not holes:           # moss where three stones meet
                n, size = 5, rng.uniform(.018, .034)
                turn = rng.uniform(0, 6)
                spot = [(a + size * rng.uniform(.7, 1.5) * math.cos(turn + math.tau * k / n), y + size * .7 * rng.uniform(.7, 1.3) * math.sin(turn + math.tau * k / n)) for k in range(n)]
                part.face([(u, v, TOP - .016 - drop(u, v)) for u, v in spot], "moss")
        before = joints[1:-1]
        y += WIDTHS[r]
    return part


# -- pavement ---------------------------------------------------------------------------
KERB_WIDE = .34
SHIFT = .31                      # the outer slabs reach this far into the next piece


def block(part, box, z0, z1, rng, color, soft=.030, broken=None, lean=.004):
    """A kerb stone. At a `broken` corner a piece of its edge has come off."""
    x0, x1, y0, y1 = box
    rings = [[], [], []]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i, (x, y) in enumerate(corners):
        k = rng.uniform(.10, .15) if i == broken else rng.uniform(.012, .026)
        for ox, oy in (corners[i - 1], corners[(i + 1) % 4]):
            way = V((ox - x, oy - y)).normalized()
            out = lambda k, s: (x + way.x * k + (s if x < cx else -s) * (abs(way.x) < .5), y + way.y * k + (s if y < cy else -s) * (abs(way.y) < .5))
            hit = i == broken
            rings[0].append((*out(k * (.35 if hit else 1), 0), z0))
            rings[1].append((*out(k * (.7 if hit else 1), 0), z1 - soft - (.055 if hit else 0)))
            rings[2].append((*out(k + soft, soft), z1 - (.006 if hit else 0)))
    dz = [rng.uniform(-lean, lean) for _ in range(2)]
    rows = [[part.bm.verts.new((x, y, z + (dz[0] if y < cy else dz[1]) * (n > 0))) for x, y, z in ring] for n, ring in enumerate(rings)]
    faces = [part.bm.faces.new(rows[2])]
    for low, high in zip(rows, rows[1:]):
        for k in range(8):
            n = (k + 1) % 8
            faces.append(part.bm.faces.new((low[k], low[n], high[n], high[k])))
    part.paint(faces, color)


def pavement(seed, broken=0):
    """A raised walk, 4 m along Y: kerb stones on -X, two rows of slabs towards +X; origin at
    the kerb line, as wide and as high as the street's. `broken` stones of it are damaged."""
    part, rng, kerb, wide = Part(), random.Random(seed), calle.KERB, calle.WALK
    part.box((wide - .10, LONG, kerb + .06), ((wide + .10) / 2, 0, (kerb - .030 - .08) / 2), "seam")
    sizes = [rng.uniform(.85, 1.15) for _ in range(4)]
    hurt = set(rng.sample(range(4), broken))
    y = -LONG / 2
    for i, s in enumerate(sizes):
        end = y + s * LONG / sum(sizes) if i < 3 else LONG / 2
        out = rng.uniform(0, .010)
        block(part, (out, KERB_WIDE - .008, y + .008, end - .008), -.078, kerb + rng.uniform(-.003, .004), rng, rng.choice(("kerb_a", "kerb_a", "kerb_b", "kerb_c")), broken=rng.choice((0, 3)) if i in hurt else None)
        y = end
    middle = KERB_WIDE + (wide - KERB_WIDE) * .52
    lines = []
    for x0, x1, shift in ((KERB_WIDE, middle, 0), (middle, wide + .004, SHIFT)):
        for _ in range(50):
            sizes = [rng.uniform(.75, 1.25) for _ in range(6)]
            joints, at = [], -LONG / 2 + shift
            for s in sizes[:-1]:
                at += s * LONG / sum(sizes)
                joints.append(at)
            if all(abs(a - b) > .11 for a in joints for b in lines):
                break
        lines = joints
        ends = [-LONG / 2 + shift, *joints, LONG / 2 + shift]
        for a, b in zip(ends, ends[1:]):
            tone, high = rng.choices(("flag_a", "flag_b", "flag_c"), (4, 3, 2))[0], kerb - .002 + rng.uniform(-.004, .004)
            boxes = [(x0, x1, a, b)]
            if broken and rng.random() < .22:                # split in two, and one half a little lower
                cut = a + (b - a) * rng.uniform(.35, .65)
                boxes = [(x0, x1, a, cut), (x0, x1, cut, b)]
            for n, box in enumerate(boxes):
                slab(part, box, rng, tone, high - .005 * n, soft=.012, down=.008, low=kerb - .035, gap=.004, chop=.016, jitter=.003, tilt=.004)
    return part


PIT = .62                        # half the side of what a tree takes from the cobbles


def pit(seed):
    """Earth around the foot of a tree, between four border stones that hardly stand out."""
    part, rng = Part(), random.Random(seed)
    half = PIT - .012
    part.face([(-half, -half, -.018), (half, -half, -.018), (half, half, .004), (-half, half, -.010)], "soil")
    for turn in range(4):
        m = Matrix.Rotation(math.pi / 2 * turn, 4, "Z")
        stone = Part()
        block(stone, (-half, half - .17, -half, -half + .16), -.078, .045 + rng.uniform(-.004, .006), rng, rng.choice(("kerb_a", "kerb_b")), soft=.022, broken=3 if turn == 2 else None)
        part.add(stone, m)
    for _ in range(9):
        calle.tuft(part, (rng.uniform(-.38, .38), rng.uniform(-.38, .38), -.02), rng.uniform(.08, .17), rng, rng.choice((4, 5)))
    return part


def weeds(seed, count, along=LONG, across=(-.05, .02), size=(.07, .17), z=-.02):
    """Tufts of grass along a joint, a line on Y."""
    part, rng = Part(), random.Random(seed)
    for _ in range(count):
        calle.tuft(part, (rng.uniform(*across), rng.uniform(-along / 2, along / 2), z), rng.uniform(*size), rng, rng.choice((4, 5, 6)))
    return part
