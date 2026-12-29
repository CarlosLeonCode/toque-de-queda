"""El Centro on the plan: what the ground is, how it is paved and worn, and where every
building stands. Metres, x to the east along the calles and z to the south along the
carreras. The shell and the build both take it from here.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

import bogota
import centro_real as real
import kit
from centro import KERB
from zone_put import again, centred, stand

# -- the ground -------------------------------------------------------------------------------
# Painted one over the other. V the red brick roadway of the Jiménez, B its brick on the
# pavements, W slabs, P the promenade beside the water, N and S the Séptima north and south of
# the crossing, K the hard park, D concrete of the Décima, E its median, L asphalt of the narrow
# streets, Q the square of San Victorino, X nothing of it is seen.
NORTH_EDGE = [(145, -10), (111.5, -10), (109.5, -14), (109.5, -27), (106.3, -27), (106, -21.9), (103.5, -14.6), (97.5, -10.7), (92, -9.7), (82.7, -8.2), (60, -6.8), (30, -5.5), (8, -5), (0, -4.4), (-5.5, -2.2), (-15, 8.9), (-23.6, 20), (-27.4, 23.7), (-39.4, 36.5), (-48.5, 42.8), (-59, 45.6), (-64, 45.6)]
SOUTH_EDGE = [(-64, 53.4), (-52, 53.0), (-42.5, 49.2), (-33.9, 41.8), (-21.8, 29), (-17.4, 24.6), (-8.8, 13.3), (0, 4.3), (12, 3.2), (30, 3.4), (60, 5), (80, 6.8), (86.5, 8.0), (89.6, 10.6), (90.8, 15), (90.8, 16), (106, 16), (106, 15.4), (108.6, 12.4), (113, 10.8), (145, 9.5)]
WATER = [(57, 8.8), (30, 7.8), (11, 8.0), (4.0, 9.2), (-5.2, 17.4), (-13.0, 27.6), (-17.6, 32.8), (-29.0, 45.4)]
FRAME = (-126, -150, 200, 100)
PAINT = [
    ("W", tuple(FRAME[:2]), (FRAME[2], FRAME[1]), FRAME[2:], (FRAME[0], FRAME[3])),
    ("B", (3.5, -30), (106, -34), (110, -34), (110, 0), (3.5, 0)),
    ("N", (99, -150), (112, -150), (112, -27), (99, -27)),
    ("K", (112, -150), (190, -150), (190, -62), (112, -62)),
    ("S", (90.8, 15), (106, 15), (106, 100), (90.8, 100)),
    ("P", *SOUTH_EDGE[:11], (62, 18), (30, 18), (8, 18), (0, 22), (-7, 28), (-12.5, 37), (-16.5, 48), (-30, 57), (-58, 57), (-60, 53.2)),
    ("V", *NORTH_EDGE, *SOUTH_EDGE),
    ("D", (-70, -150), (-63, -150), (-63, 100), (-70, 100)), ("D", (-85, -150), (-78, -150), (-78, 100), (-85, 100)), ("E", (-78, -150), (-70, -150), (-70, 45), (-78, 45)), ("D", (-85, 45.6), (-62.9, 45.6), (-62.9, 53.4), (-85, 53.4)),
    ("Q", (-126, 40), (-85, 40), (-85, 60), (-104, 60), (-104, 100), (-126, 100)),
    ("L", (-36.3, 56), (-31.7, 56), (-31.7, 100), (-36.3, 100)),
]
HEIGHT = dict(V=0.0, D=0.0, L=0.0, S=0.0)
STEP = dict(X=4.0)
SHADES = {
    "V": (("via",), (1,)), "B": (("via",), (1,)), "W": (("stone", "slab_b"), (6, 1)), "P": (("losa",), (1,)), "K": (("slab_b", "slab_a"), (4, 1)),
    "D": (("cobble_a", "cobble_b"), (5, 1)), "E": (("cobble_a",), (1,)), "L": (("cobble_b", "asphalt"), (4, 1)), "Q": (("losa_dk",), (1,)),
}
NAMES = dict(V="road_v", S="road_s", D="road_d", L="road_l")


def use(**what):
    """Another part of the city is laid with the same tools: its own PAINT, BUILT, SLABS..."""
    globals().update(what)


def high(kind):
    return HEIGHT.get(kind, KERB)


def inside(outline, xs, zs):
    found = np.zeros_like(xs, bool)
    for (ax, az), (bx, bz) in zip(outline, outline[1:] + outline[:1]):
        cross = (az > zs) != (bz > zs)
        with np.errstate(divide="ignore", invalid="ignore"):
            found ^= cross & (xs < (bx - ax) * (zs - az) / (bz - az) + ax)
    return found


def kinds(xs, zs):
    """What the ground is at some spots."""
    xs, zs = np.asarray(xs, float), np.asarray(zs, float)
    out = np.full(xs.shape, "X")
    for kind, *outline in PAINT:
        out[inside([tuple(p) for p in outline], xs, zs)] = kind
    for outline in BUILT:
        out[inside(outline, xs, zs)] = "X"
    return out


box = real.box
BUILT = [                        # nothing of the ground is seen under these; a little inside their walls
    box(3.8, -91.5, 80.6, -30.4), box(81.6, -99, 98.5, -34), box(118.6, -55, 178, -19), box(112.6, 18.6, 140.4, 71), box(37.8, 18.8, 87.4, 34), box(60.4, 34.2, 87.5, 60.8), box(75.3, 60.8, 87.5, 72.3), box(72, 72.3, 87.5, 104), box(112.3, 71, 128, 106), box(-23.6, -64.6, -5.4, -27.4), box(115, -178, 152, -146), box(198, -125, 235, -77),
    [(-29.6, 21.2), (-26.2, 17.5), (-17.7, 6.6), (-10.7, -2.4), (-5.4, -10.8), (-5.4, -19.6), (-29.6, -19.6)], [(-29.8, 21), (-41.8, 34), (-49.8, 39.2), (-58.7, 41.7), (-58.7, -19.6), (-29.8, -19.6)], box(-58.7, 57.3, -38.3, 100), [(-15.3, 46.9), (-29.6, 57.9), (-29.6, 100), (-15.3, 100)], [(8.4, 35.6), (8.4, 16.9), (26.4, 14.4), (28, 15), (29.2, 16), (29.6, 17.6), (29.6, 35.6)],
]


def flat(part, x0, z0, x1, z1, y, color):
    part.face([(x0, -z1, y), (x1, -z1, y), (x1, -z0, y), (x0, -z0, y)], color)


def shade(kind, x, z, rng):
    if kind == "N":
        return "slab_a"
    if kind == "S":                                              # yellowish brick, a grey band of stone along its middle
        return "slab_b" if 97.4 < x < 99.4 else "amarillo"
    return rng.choices(*SHADES[kind])[0]


def lay(frame=None, step=2.0, near=()):
    """The ground in squares, cut exactly where one paving ends and another begins. Those
    that touch one of the rectangles `near` are half as large, for the shadows on them."""
    x0, z0, x1, z1 = frame or FRAME
    nx, nz = round((x1 - x0) / step), round((z1 - z0) / step)
    verts, spots, faces, fine = [], {}, [], np.zeros((nz, nx), bool)
    for a, b, c, d in near:
        if c > x0 and a < x1 and d > z0 and b < z1:
            fine[max(0, int((b - z0) // step)):max(0, int((d - z0) // step) + 1), max(0, int((a - x0) // step)):max(0, int((c - x0) // step) + 1)] = True

    def vert(i, j):                                              # counted in halves of a square
        if (i, j) not in spots:
            spots[i, j] = len(verts)
            verts.append(Vector((x0 + i * step / 2, -(z0 + j * step / 2))))
        return spots[i, j]
    for j in range(nz):
        for i in range(nx):
            for a, b, s in ([(2 * i, 2 * j, 2)] if not fine[j, i] else [(2 * i + p, 2 * j + q, 1) for q in (0, 1) for p in (0, 1)]):
                faces.append([vert(a, b), vert(a, b + s), vert(a + s, b + s), vert(a + s, b)])
    edges = []
    for outline in [p[1:] for p in PAINT[1:]] + BUILT:
        first = len(verts)
        pts = [Vector((min(max(x, x0), x1), -min(max(z, z0), z1))) for x, z in outline]
        verts += pts
        edges += [(first + k, first + (k + 1) % len(pts)) for k in range(len(pts))]
    vs, es, fs, *_ = delaunay_2d_cdt(verts, edges, faces, 4, 1e-4)
    mid = np.array([sum((vs[i] for i in f), Vector((0, 0))) / len(f) for f in fs])
    kind = kinds(mid[:, 0], -mid[:, 1])
    rng, parts, sides = random.Random(8), {}, {}
    for f, k, (x, y) in zip(fs, kind, mid):
        if k == "X":
            continue
        z = high(k)
        part = parts.setdefault((k, int(x // 32), int(-y // 32)), kit.Part())
        part.face([(vs[i].x, vs[i].y, z) for i in f], shade(k, x, -y, rng))
        for a, b in zip(f, f[1:] + f[:1]):
            sides[a, b] = k
    kerbs = {}
    for (a, b), k in sides.items():                              # a kerb where a road meets something higher
        other = sides.get((b, a))
        if other is None or high(k) <= high(other) + .01:
            continue
        p, q = vs[a], vs[b]
        d = (q - p).normalized()
        n = Vector((d.y, -d.x))
        part = kerbs.setdefault((int(p.x // 32), int(-p.y // 32)), kit.Part())
        top, low = high(k) + .006, high(other) - .03
        part.face([(*p, low), (*q, low), (*q, top), (*p, top)], "stone")
        part.face([(*p, top), (*q, top), (*(q - n * .22), top), (*(p - n * .22), top)], "stone")
    for (k, i, j), part in parts.items():
        centred(part.finish(f"{NAMES.get(k, 'pavement_' + k.lower())}_{i}_{j}"))
    for (i, j), part in kerbs.items():
        centred(part.finish(f"pavement_kerb_{i}_{j}"))


class Lines:
    """Thin things that lie on the ground, in pieces of forty metres."""

    def __init__(self, name):
        self.name, self.parts = name, {}

    def at(self, x, z):
        return self.parts.setdefault((int(x // 40), int(z // 40)), kit.Part())

    def finish(self):
        for (i, j), p in self.parts.items():
            centred(p.finish(f"marks_{self.name}_{i}_{j}"))


# x0, z0, x1, z1, its kinds of ground, size of a slab along x and along z, colour of the lines
SLABS = [
    (99, -110, 112, -27, "N", 1.0, .5, "cobble_c"), (90.8, 16, 106, 76, "S", .5, .5, "cover_dk"), (87.8, 16, 90.8, 76, "W", .6, .6, "stone_dk"), (106, 16, 112, 76, "W", .6, .6, "stone_dk"), (112, -108, 128, -62, "K", 1.2, 1.2, "stone_dk"), (110, -62, 126, -8, "W", .6, .6, "stone_dk"),
    (-32, -30, 3.5, 40, "W", .6, .6, "stone_dk"), (3.5, 5, 90, 19, "PW", .6, .6, "stone_dk"), (110, 7, 126, 19, "W", .6, .6, "stone_dk"), (30, 18, 38, 38, "W", .6, .6, "stone_dk"),
]


def joints():
    lines = Lines("joints")
    for x0, z0, x1, z1, which, wide, deep, color in SLABS:
        for along in (0, 1):
            a0, a1, b0, b1, size = (x0, x1, z0, z1, deep) if along else (z0, z1, x0, x1, wide)
            bs, cuts = np.arange(b0 + size, b1 - .01, size), np.append(np.arange(a0, a1, .8), a1)
            for b in bs:
                mid = (cuts[:-1] + cuts[1:]) / 2
                on = np.ones(len(mid), bool)
                for probe in (cuts[:-1] + .02, mid, cuts[1:] - .02):
                    k = kinds(*((probe, np.full_like(probe, b)) if along else (np.full_like(probe, b), probe)))
                    on &= np.isin(k, list(which))
                for run in np.split(np.arange(len(mid)), np.nonzero(np.diff(on))[0] + 1):
                    if on[run[0]]:
                        for s in range(run[0], run[-1] + 1, 10):         # not longer than eight metres
                            a, e = cuts[s], cuts[min(s + 10, run[-1] + 1)]
                            r = (a, b - .011, e, b + .011) if along else (b - .011, a, b + .011, e)
                            flat(lines.at((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), *r, high(which[0]) + .006, color)
    if not any(slab[4] == "N" for slab in SLABS):
        return lines.finish()
    rng = random.Random(77)                                      # north of the church: big slabs, blue-grey and ochre mixed
    for i in range(13):
        for j in range(166):
            x, z = 99 + i, -110 + j * .5
            if rng.random() < .62 and (kinds([x + .05, x + .95, x + .05, x + .95], [z + .05, z + .05, z + .45, z + .45]) == "N").all():
                flat(lines.at(x, z), x, z, x + 1, z + .5, KERB + .003, rng.choices(("bus_grey", "steel", "cover", "stone_lt", "stone"), (2, 3, 4, 3, 2))[0])
    lines.finish()


def bricks(places=((-34, -34, 126, 46),), share=.20, wide=.22):
    """Brick laid in a herringbone: some of the bricks a shade darker or lighter."""
    lines, rng = Lines("bricks"), random.Random(31)
    c = s = math.cos(math.pi / 4)
    for x0, z0, x1, z1 in places:
        reach = int((x1 - x0 + z1 - z0) / wide / 2.8) + 4
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
        i, j = (a.ravel() for a in np.meshgrid(np.arange(-reach, reach), np.arange(-reach, reach)))
        k = (i - j) % 4
        keep = (k % 2 == 0) & (np.random.default_rng(4).random(len(i)) < share)
        i, j, lying = i[keep], j[keep], k[keep] == 0                 # a lying brick begins at its cell, a standing one a cell before
        a, b = np.where(lying, wide, wide / 2), np.where(lying, wide / 2, wide)
        u, v = i * wide + a, np.where(lying, j, j - 1) * wide + b
        x, z = mx + u * c - v * s, mz + u * s + v * c
        near = (x > x0) & (x < x1) & (z > z0) & (z < z1)
        x, z, a, b = x[near], z[near], a[near] - .008, b[near] - .008
        first = kinds(x, z)
        good = np.isin(first, ["V", "B"])
        for du, dv in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            good &= kinds(x + (du * a * c - dv * b * s) * 1.3, z + (du * a * s + dv * b * c) * 1.3) == first
        for x, z, a, b, kind in zip(x[good], z[good], a[good], b[good], first[good]):
            y = high(kind) + .005
            q = [(x + du * a * c - dv * b * s, -(z + du * a * s + dv * b * c), y) for du, dv in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
            lines.at(x, z).face(q, rng.choices(("via_dk", "brick_old"), (12, 1))[0])
    lines.finish()


def stripes():
    """Zebras, the rails of the old tram, covers, mended spots and cracks."""
    lines, rng = Lines("lines"), random.Random(5)

    def quad(p, q, half, y, color):
        p, q = Vector((p[0], -p[1])), Vector((q[0], -q[1]))
        n = Vector((-(q - p).y, (q - p).x)).normalized() * half
        lines.at(p.x, -p.y).face([(*(p - n), y), (*(q - n), y), (*(q + n), y), (*(p + n), y)], color)
    # The zebra in front of the church: whole bars, thin where the wheels passed, and a ramp of
    # pale slabs where it meets the kerb.
    def zebra(p, q, half=.23, seed=0):
        """A white bar from p to q. What is worn off lies in the two tracks of the buses."""
        color = ("plate", "bus_grey", "plate", "kerb")[seed % 4]
        quad(p, q, half, .012, color)
        a, b = Vector(p), Vector(q)
        for t in (.30, .72):
            c = a.lerp(b, t + rng.uniform(-.04, .04))
            for n in range(rng.randrange(1, 4)):
                s = c + (b - a).normalized() * rng.uniform(-.28, .28)
                bogota.patch(lines.at(s.x, s.y), s.x, -s.y + rng.uniform(-half, half) * .7, .0145 + .0005 * n, rng.uniform(.14, .42), rng.uniform(.05, .15), rng.uniform(-.2, .2), seed * 7 + n, "via" if n else "via_dk")
    for k in range(12):
        t = k / 11
        z = 1.0 - 10.4 * t
        zebra((91.0 - 2.4 * t, z), (93.4 - .3 * t, z), .25, k)
    for k in range(6):
        for n in range(3):
            quad((89.3 + .62 * k, -10.35 - .62 * n), (89.86 + .62 * k, -10.35 - .62 * n), .28, KERB + .010, "stone" if (k + n) % 2 else "slab_a")
    for k in range(9):
        zebra((112 + 1.1 * k, -9.6), (112 + 1.1 * k, -6.4), .25, 20 + k)
        zebra((63, -5.6 + 1.15 * k), (66, -5.6 + 1.15 * k), .25, 40 + k)
    # The yellow strip with ribs that guides who does not see.
    for (ax, az), (bx, bz) in (((107.0, 17.5), (107.0, 70.5)), ((113.4, -56), (113.4, -29)), ((-16.6, 7.0), (-8.6, -3.4)), ((-23.4, 15.8), (-17.2, 7.8)), ((38.5, 9.6), (86.5, 12.0))):
        long = math.dist((ax, az), (bx, bz))
        n = round(long / .8)
        for k in range(n):
            a, b = (k + .02) / n, (k + .98) / n
            p, q = (ax + (bx - ax) * a, az + (bz - az) * a), (ax + (bx - ax) * b, az + (bz - az) * b)
            if rng.random() < .93 and all(str(kinds([c[0]], [c[1]])[0]) not in "XVS" for c in (p, q)):
                quad(p, q, .20, high(str(kinds([p[0]], [p[1]])[0])) + .010, "yellow_dk" if (k * 7) % 5 else "amarillo")
    # The rails of the old tram, two tracks along the Séptima.
    for way in ([(100.3, 95), (100.3, 9), (100.9, 4.2), (102.6, -.8), (103.3, -7), (103.5, -13), (104.4, -26.8)], [(95.6, 95), (95.6, 5), (96.4, 1), (98.6, -4.4), (99.6, -8.6), (100.2, -11.6)]):
        for off in (-.5, .5):
            line = [(x + off, z) for x, z in way]
            for p, q in zip(line, line[1:]):
                n = max(1, round(math.dist(p, q) / 5))
                for i in range(n):
                    a = [p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n]
                    b = [p[0] + (q[0] - p[0]) * (i + 1) / n, p[1] + (q[1] - p[1]) * (i + 1) / n]
                    y = max(high(str(kinds([c[0]], [c[1]])[0])) for c in (a, b)) + .012
                    quad(a, b, .10, y, "brick_old_dk")
                    quad(a, b, .03, y + .003, "steel_dk")
    middle = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(NORTH_EDGE[8:19][::-1], (SOUTH_EDGE[3], SOUTH_EDGE[4], SOUTH_EDGE[5], SOUTH_EDGE[6], SOUTH_EDGE[7], SOUTH_EDGE[8], SOUTH_EDGE[8], SOUTH_EDGE[9], SOUTH_EDGE[10], SOUTH_EDGE[10], SOUTH_EDGE[11]))]
    left = 4.0
    for p, q in zip(middle, middle[1:]):
        long = math.dist(p, q)
        d = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
        while left < long:
            c = (p[0] + d[0] * left, p[1] + d[1] * left)
            reach = np.arange(-24, 24.01, .5)
            on = np.isin(kinds(c[0] - d[1] * reach, c[1] + d[0] * reach), ["V", "B"])
            for a, b, x, y in zip(reach, reach[1:], on, on[1:]):
                if x and y:
                    spots = [(c[0] - d[1] * r, c[1] + d[0] * r) for r in (a, b)]
                    h = [high(str(kinds([s[0]], [s[1]])[0])) for s in spots]
                    if h[0] == h[1]:
                        quad(spots[0], (spots[1][0] + (spots[0][0] - spots[1][0]) * .03, spots[1][1] + (spots[0][1] - spots[1][1]) * .03), .17, h[0] + .008, "stone_dk" if rng.random() < .7 else "stone")
            left += 7.5
        left -= long
    for n in range(210):                                         # mended places and dirt on the brick
        x, z = rng.uniform(-44, 124), rng.uniform(-26, 46)
        k = str(kinds([x], [z])[0])
        if k in "VB" and all(str(kinds([x + a], [z + b])[0]) == k for a, b in ((1.4, 0), (-1.4, 0), (0, 1.4), (0, -1.4))):
            y = high(k)
            if n % 3 == 0:
                bogota.patch(lines.at(x, z), x, -z, y + .007, rng.uniform(.6, 1.6), rng.uniform(.6, 2.0), rng.uniform(0, 1.5), n, rng.choice(("via_dk", "brick_old_dk", "cobble_d")))
            elif n % 3 == 1:
                bogota.crack(lines.at(x, z), x, -z, y + .009, rng.uniform(1.4, 4), n, "brick_old_dk")
    for x, z in ((74, -2), (99.5, -5), (86, -20), (71, -17), (112, 2), (102, -38), (106, -62), (40, -1), (12, -1.5), (-6.4, 4), (-17, 16.5), (-10.4, 7.4), (-30, 34), (50, -21), (28, -13)):
        y = high(str(kinds([x], [z])[0]))
        turn = rng.uniform(0, 1.5)
        bogota.patch(lines.at(x, z), x, -z, y + .010, 1.05, 1.05, turn, 3, "stone_dk")
        bogota.manhole(lines.at(x, z), x, -z, y + .013)
    lines.finish()


# -- the hills and the far towers -----------------------------------------------------------------
def hills(ox=90, oz=0):
    """Monserrate with its white church, Guadalupe further to the right, and the ridge in
    between, in the direction in which one sees them from the crossing."""
    rng, part = random.Random(2), kit.Part()
    far = 820
    bump = lambda a, at, wide, tall: tall * math.exp(-((a - at) / wide) ** 2)
    ridge = []
    for k in range(91):
        a = -72 + 184 * k / 90                                   # degrees from the east, to the north
        tall = 120 + 12 * math.sin(a * .11) + 8 * math.sin(a * .31 + 1) + rng.uniform(-4, 4) + bump(a, 5, 9, 88) + bump(a, 45, 9, 104) + bump(a, 26, 9, 52) + bump(a, -14, 15, 96) + bump(a, 74, 14, 22)
        tall *= min(1, (a + 74) / 14, (114 - a) / 20)
        t = math.radians(a)
        ridge.append((Vector((ox + far * math.cos(t), -oz + far * math.sin(t), 0)), max(tall, 4), t))
    levels = (0, .26, .5, .74, .9, 1)
    net = []
    for k, (p, h, a) in enumerate(ridge):                        # a net of spots that every slope shares
        side = Vector((-math.sin(a), math.cos(a), 0))
        net.append([])
        for n, u in enumerate(levels):
            f = u if n in (0, 5) else u + rng.uniform(-.05, .05)
            c = p + Vector((math.cos(a), math.sin(a), 0)) * 260 * f + side * (rng.uniform(-8, 8) if 0 < n < 5 else 0)
            net[-1].append((c.x, c.y, h * u * (far + 260 * f) / far - 4 * (n == 0)))
    for k, (s, t) in enumerate(zip(net, net[1:])):
        for n in range(len(levels) - 1):
            for tri in ((t[n], s[n], s[n + 1]), (t[n], s[n + 1], t[n + 1])):
                part.face(tri, rng.choices(("monte", "monte_lt"), (4, 1))[0])
    part.finish("far_hills")
    top = kit.Part()
    a = math.radians(45)
    c, up = Vector((ox + (far + 262) * math.cos(a), (far + 262) * math.sin(a), 0)), 262
    turn = Matrix.Rotation(a, 3, "Z")
    top.box((9, 22, 9), c + Vector((0, 0, up + 4)), "plate", turn=turn)
    top.box((7, 6, 20), c + Vector((0, 0, up + 9)) + turn @ Vector((0, 8, 0)), "plate", turn=turn)
    top.finish("far_hills_church")


def far_city():
    """Plain towers at their real height, further than one can walk."""
    import centro
    part, rng = kit.Part(), random.Random(3)
    placed = []
    for n, (x, z, wide, deep, storeys) in enumerate((
        (158, -30 - 175, 24, 18, 17), (196, -196, 22, 22, 21), (232, -160, 26, 18, 13), (92, -190, 18, 18, 14), (70, -168, 20, 16, 11), (212, -20, 26, 22, 6), (214, 24, 22, 18, 4), (182, 36, 20, 26, 5), (172, 76, 24, 20, 4), (240, 60, 26, 18, 5),
        (196, 62, 18, 14, 9), (160, 52, 14, 18, 5), (98.5, 128, 20, 20, 12), (126, 110, 24, 18, 16), (72, 112, 24, 16, 13), (150, 118, 22, 18, 8))):
        centro.far_tower(part, x, z, wide * deep, storeys, n, (("cover", "cream", "stone_lt", "slab_c", "kerb")[n % 5], ("cover_dk", "cream_dk", "stone", "stone_dk", "slab_a")[n % 5], "seat_dk"))
        placed.append((x, z, 0.5 * math.hypot(wide, deep)))
    part.finish("far_towers")
    # Dense 360-degree Bogotá skyline ring in `far_roofs` (unbaked, excluded from walk.bin).
    sky = kit.Part()
    walls = ("cover", "cream", "stone_lt", "slab_c", "kerb", "cover_dk", "stone")
    caps = ("stone_dk", "cover_dk", "cream_dk")
    def clear_c(cx, cz, w, d):
        pad = max(w, d) * 0.65
        return not (-55 - pad < cx < 165 + pad and -125 - pad < cz < 110 + pad)
    def fits_c(cx, cz, w, d, gap=5.0):
        rad = 0.5 * math.hypot(w, d)
        return all(math.hypot(cx - ox, cz - oz) >= rad + or_ + gap for ox, oz, or_ in placed)
    for k in range(105):
        w, d = rng.uniform(14, 26), rng.uniform(11, 20)
        h = rng.choice((14, 18, 24, 30, 38, 48, 60))
        for attempt in range(8):
            a = math.tau * k / 105 + rng.uniform(-.035, .035) + attempt * 0.025
            r = rng.uniform(165, 290)
            cx, cz = 55 + r * math.cos(a), -5 + r * math.sin(a)
            if clear_c(cx, cz, w, d) and fits_c(cx, cz, w, d, 5.0):
                placed.append((cx, cz, 0.5 * math.hypot(w, d)))
                turn = Matrix.Rotation(a + rng.choice((0, math.pi / 2)), 3, "Z")
                sky.box((w, d, h), (cx, cz, h / 2 - 1.9), rng.choice(walls), turn=turn)
                if h >= 24:
                    sky.box((w * 0.56, d * 0.56, 2.6), (cx, cz, h + 1.3 - 1.9), rng.choice(caps), turn=turn)
                break
    for k in range(95):
        w, d = rng.uniform(18, 32), rng.uniform(14, 24)
        h = rng.choice((16, 22, 30, 42, 56, 72))
        for attempt in range(8):
            a = math.tau * k / 95 + rng.uniform(-.035, .035) + attempt * 0.025
            r = rng.uniform(295, 480)
            cx, cz = 55 + r * math.cos(a), -5 + r * math.sin(a)
            if fits_c(cx, cz, w, d, 6.0):
                placed.append((cx, cz, 0.5 * math.hypot(w, d)))
                turn = Matrix.Rotation(a + rng.uniform(-.08, .08), 3, "Z")
                sky.box((w, d, h), (cx, cz, h / 2 - 1.9), rng.choice(walls), turn=turn)
                if h >= 28:
                    sky.box((w * 0.56, d * 0.56, 2.6), (cx, cz, h + 1.3 - 1.9), rng.choice(caps), turn=turn)
                break
    sky.finish("far_roofs")
