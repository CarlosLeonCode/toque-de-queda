"""The west of El Centro on the plan: San Victorino, the Décima, Carrera 9 and the end of the
Jiménez. The same axes as centro_plano.py, whose tools lay it.
"""
import math
import random

from mathutils import Vector

import numpy as np

import bogota
import centro
import centro_oeste as oeste
import centro_plano as plano
import kit
from centro import KERB, OPEN, PASSAGE
from centro_plano import Lines, flat
from centro_real import box

FRAME = (-164, -44, -12, 112)
WALK = (-150, -14, -14.08, 98)     # with its edges a whole number of cells
# V the brick of the Jiménez, P its promenade, B brick pavements, W slabs, D the concrete of the
# Décima, E the way between its roadways, Q the square, L asphalt.
NORTH_EDGE = [(-10, 2.5), (-15, 8.9), (-23.6, 20), (-27.4, 23.7), (-39.4, 36.5), (-48.5, 42.8), (-59, 45.6), (-64, 45.6)]
SOUTH_EDGE = [(-64, 53.4), (-52, 53.0), (-42.5, 49.2), (-33.9, 41.8), (-21.8, 29), (-17.4, 24.6), (-8.8, 13.3), (-4, 8)]
WATER = [(-8, 21.4), (-13.0, 27.6), (-17.6, 32.8), (-28.4, 44.6), (-34.6, 49.4)]
PAINT = [
    ("W", (FRAME[0], FRAME[1]), (FRAME[2], FRAME[1]), (FRAME[2], FRAME[3]), (FRAME[0], FRAME[3])),
    ("B", (-63, -44), (-58, -44), (-58, 46), (-63, 46)), ("B", (-63, 53), (-58, 53), (-58, 112), (-63, 112)), ("B", (-90, -44), (-85, -44), (-85, 42), (-90, 42)), ("B", (-90, 60), (-85, 60), (-85, 112), (-90, 112)),
    ("P", *SOUTH_EDGE, (-4, 30), (-12, 48), (-30, 56.4), (-58, 56.4), (-60, 53.2)),
    ("V", *NORTH_EDGE, *SOUTH_EDGE),
    ("Q", (-150, 40), (-85, 40), (-85, 60), (-104, 60), (-104, 99), (-150, 99)),
    ("D", (-70, -44), (-63, -44), (-63, 112), (-70, 112)), ("D", (-85, -44), (-78, -44), (-78, 112), (-85, 112)), ("E", (-78, -44), (-70, -44), (-70, 112), (-78, 112)),
    ("D", (-85, 45.6), (-62.9, 45.6), (-62.9, 53.4), (-85, 53.4)),
    ("L", (-36.3, 56.4), (-31.7, 56.4), (-31.7, 118), (-36.3, 118)), ("V", (-36.3, 53.6), (-31.7, 50.0), (-31.7, 56.41), (-36.3, 56.41)),
]
BUILT = [
    [(-29.8, 21), (-41.8, 34), (-49.8, 39.2), (-58.7, 41.7), (-58.7, -44), (-29.8, -44)], box(-88.7 - 40, -44, -89.3, 41.1),
    box(-58.7, 57.3, -38.3, 112), [(-15.3, 46.9), (-29.6, 57.9), (-29.6, 112), (-15.3, 112)],
    [(-104.7, 60.3), (-89.3, 60.3), (-89.3, 112), (-105.8, 112), (-105.8, 97), (-108.2, 97.0), (-105.9, 93.2), (-104.7, 88.8), (-104.7, 78.6), (-104.1, 76)],
    box(-152, 97.5, -105, 112), box(-164, 41, -148.3, 112), box(-164, 26, -128, 41.1),
    [(-30, 21), (-5, -11), (-5, -44), (-30, -44)], [(-15.3, 46.5), (-11.3, 35.5), (-5.8, 26.7), (-3, 24), (-3, 60), (-15.3, 60)],
    [(-76.0, 4.4), (-72.0, 4.4), (-72.0, 33.6), (-76.0, 33.6)],
]
SLABS = [
    (-85, -20, -63, 104, "D", 3.5, 3.6, "cobble_d"), (-78, -20, -70, 104, "E", 1.0, 1.0, "cobble_d"),
    (-60, 20, -8, 58, "PW", .6, .6, "stone_dk"), (-38.2, 56, -29.8, 98, "W", .6, .6, "stone_dk"),
]
plano.use(FRAME=FRAME, NORTH_EDGE=NORTH_EDGE, SOUTH_EDGE=SOUTH_EDGE, WATER=WATER, PAINT=PAINT, BUILT=BUILT, SLABS=SLABS)
plano.SHADES["D"] = (("cobble_a", "cobble_b", "stone_dk"), (6, 2, 1))
plano.SHADES["Q"] = (("losa",), (1,))                                    # the joints; the bricks lie on it
plano.SHADES["E"] = (("cobble_b", "cobble_a"), (3, 1))
kinds, high = plano.kinds, plano.high

# San Victorino is laid with small bricks the colour of sand. The palette is full: two names
# that nothing in this part of the city wears lend their place.
BRICK = {"losa_dk": ("ladrillo", "C29B80"), "felt_lt": ("ladrillo_lt", "CBA88F")}


def letters():
    """Those of the centre, and the colours of this floor."""
    centro.letters()
    if "ladrillo" not in kit.PALETTE:
        items = [BRICK.get(name, (name, value)) for name, value in kit.PALETTE.items()]
        kit.PALETTE.clear()
        kit.PALETTE.update(items)
        kit.NAMES[:] = kit.PALETTE


def stripes():
    """Lanes, zebras, the yellow lines of the square, mended concrete, covers and cracks."""
    lines, rng = Lines("lines"), random.Random(9)

    def quad(p, q, half, y, color):
        p, q = Vector((p[0], -p[1])), Vector((q[0], -q[1]))
        n = Vector((-(q - p).y, (q - p).x)).normalized() * half
        lines.at(p.x, -p.y).face([(*(p - n), y), (*(q - n), y), (*(q + n), y), (*(p + n), y)], color)
    kind = lambda x, z: str(kinds([x], [z])[0])
    for x in (-66.5, -81.5):                                             # between the two lanes of each side
        for k in range(24):
            z = -16 + 4.6 * k
            if not 38 < z < 58 and rng.random() < .85:
                quad((x, z), (x, z + 2.2), .06, .012, "plate" if k % 3 else "bus_grey")
    for x in (-69.7, -78.3):                                             # the edge of the bus lane, worn
        for k in range(38):
            z = -16 + 3 * k
            if not 43 < z < 56 and rng.random() < .8:
                quad((x, z), (x, z + 2.9), .07, .012, "yellow_dk")
    for z0 in (39.2, 56.6):                                              # zebras over both roadways
        for x0 in (-69.6, -84.6):
            for k in range(6):
                x = x0 + 1.15 * k + .3
                quad((x, z0), (x, z0 + 3.0), .24, .012, ("plate", "bus_grey", "plate", "kerb")[k % 4])
                bogota.patch(lines.at(x, z0), x + rng.uniform(-.1, .1), -(z0 + rng.uniform(.6, 2.4)), .0145, rng.uniform(.3, .6), rng.uniform(.06, .16), rng.uniform(-.2, .2), k + round(x0), "cobble_b")
    for k in range(5):                                                   # letters of the lane: SOLO BUS
        for x in (-68.2, -79.8):
            z = 8 + 17 * k
            if not 36 < z < 60:
                quad((x - .9, z), (x + .9, z), .10, .012, "plate")
                quad((x, z - 1.8), (x, z - .1), .10, .012, "plate")
    # San Victorino: yellow lines askew before the shops of its south-east corner, and the red
    # patches where a stall had its place.
    for a, b in (((-112.4, 95.4), (-109.6, 66)), ((-132, 93.4), (-110, 95.2))):
        n = round(math.dist(a, b) / 2.6)
        for k in range(n):
            if rng.random() < .82:
                p, q = (a[0] + (b[0] - a[0]) * (k + .03) / n, a[1] + (b[1] - a[1]) * (k + .03) / n), (a[0] + (b[0] - a[0]) * (k + .92) / n, a[1] + (b[1] - a[1]) * (k + .92) / n)
                if kind(*p) == kind(*q) == "Q":
                    quad(p, q, .09, KERB + .009, "yellow_dk")
    for x, z, a, b in ((-110.6, 90, 1.5, 1.0), (-110.8, 81.6, 1.2, 1.6)):
        bogota.patch(lines.at(x, z), x, -z, KERB + .010, a * 2, b * 2, .1, 3, "bus_red_dk")
    # The strip with ribs, along both pavements and across the square.
    for (ax, az), (bx, bz) in (((-61.0, -10), (-61.0, 40)), ((-61.0, 58), (-61.0, 94)), ((-87, -10), (-87, 40)), ((-87, 62), (-87, 94)), ((-88, 44.4), (-146, 44.4))):
        n = round(math.dist((ax, az), (bx, bz)) / .8)
        for k in range(n):
            a, b = (k + .02) / n, (k + .98) / n
            p, q = (ax + (bx - ax) * a, az + (bz - az) * a), (ax + (bx - ax) * b, az + (bz - az) * b)
            if rng.random() < .92 and kind(*p) not in "XVD" and kind(*q) not in "XVD":
                quad(p, q, .20, KERB + .010, "yellow_dk" if (k * 7) % 5 else "amarillo")
    for n in range(230):                                                 # mended places, cracks, stains
        x, z = rng.uniform(-147, -20), rng.uniform(-13, 97)
        k = kind(x, z)
        if k in "VDLQBE" and (k != "Q" or n % 3) and all(kind(x + a, z + b) == k for a, b in ((1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5))):
            y = high(k)
            if n % 3 == 0 and k != "Q":
                bogota.patch(lines.at(x, z), x, -z, y + .008, rng.uniform(.7, 2.0), rng.uniform(.7, 2.4), rng.uniform(0, 1.5), n, dict(V="via_dk", B="brick_old_dk", D=rng.choice(("cobble_c", "stone_dk")), L="ink", E="cobble_c")[k])
            else:
                bogota.crack(lines.at(x, z), x, -z, y + .010, rng.uniform(1.6, 4.4), n, "brick_old_dk" if k in "VB" else "losa" if k == "Q" else "cobble_d" if k != "L" else "joint")
    for x, z in ((-66, 12), (-81, 30), (-67.5, 71), (-80, 86), (-34, 66), (-34, 84), (-45, 47), (-54, 49), (-74, 49.5), (-100, 48), (-113, 70), (-133, 82), (-121, 57), (-142, 60), (-61.6, 27), (-86.6, 78)):
        y = high(kind(x, z))
        bogota.patch(lines.at(x, z), x, -z, y + .011, 1.05, 1.05, rng.uniform(0, 1.5), 3, "stone_dk")
        bogota.manhole(lines.at(x, z), x, -z, y + .014)
    lines.finish()


def square_floor():
    """San Victorino is one wide floor of small bricks. Each of them lies on the bed, a little
    proud of the joints, so that the light of the bake is its own. Where a hundred thousand feet
    a day cross it, more of them are pale."""
    lines, rng = Lines("bricks_square"), random.Random(12)
    ways = (((-104, 50), (-146, 88), 3.4), ((-146, 50), (-108, 88), 2.8), ((-126, 44), (-124, 95), 2.6), ((-86, 52), (-106, 53), 2.6))

    def trodden(x, z):
        for (ax, az), (bx, bz), half in ways:
            long = math.dist((ax, az), (bx, bz))
            t = max(0, min(1, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / long ** 2))
            if math.dist((x, z), (ax + (bx - ax) * t, az + (bz - az) * t)) < half:
                return True
        return False
    wide, deep = .60, .25                                                # two bricks side by side
    xs, zs = np.meshgrid(np.arange(-149, -85, wide), np.arange(41 + deep, 98, deep))
    xs = xs + (np.arange(xs.shape[0]) % 2)[:, None] * wide / 2
    on = np.ones(xs.shape, bool)
    for dx, dz in ((.02, .02), (wide - .02, .02), (.02, deep - .02), (wide - .02, deep - .02)):
        on &= (plano.kinds((xs + dx).ravel(), (zs + dz).ravel()) == "Q").reshape(xs.shape)
    for x, z in zip(xs[on], zs[on]):
        color = rng.choices(("ladrillo", "ladrillo_lt", "losa"), (70, 24, 6) if trodden(x, z) else (84, 7, 9))[0]
        flat(lines.at(x, z), x + .010, z + .010, x + wide - .010, z + deep - .010, KERB + .005, color)
    lines.finish()


def lay(near):
    plano.lay(near=near)
    plano.joints()
    square_floor()
    plano.bricks(((-63, -16, -58, 96), (-90, -16, -85, 96), (-62, 18, -14, 54)), .20)
    stripes()


# What stands far away: storeys at their real height in plain masses, where one sees them.
FAR = (
    (-70, -92, 24, 20, 16), (-96, -84, 20, 18, 9), (-44, -78, 20, 22, 21), (-118, -96, 22, 20, 13), (-150, -40, 22, 26, 8), (-176, 8, 20, 24, 14), (-190, 60, 22, 24, 9), (-184, 104, 26, 20, 17), (-140, 142, 24, 20, 12), (-112, 150, 18, 20, 7), (-74, 146, 34, 16, 10), (-40, 140, 22, 18, 13), (-10, 118, 20, 22, 8),
    (16, 96, 22, 18, 11), (24, 66, 20, 18, 6),
)


def far_city():
    import centro
    import kit
    import math, random
    from mathutils import Matrix
    part = kit.Part()
    placed = []
    for n, (x, z, wide, deep, storeys) in enumerate(FAR):
        centro.far_tower(part, x, z, wide * deep, storeys, n + 40, (("cover", "cream", "stone_lt", "slab_c", "kerb")[n % 5], ("cover_dk", "cream_dk", "stone", "stone_dk", "slab_a")[n % 5], "seat_dk"))
        placed.append((x, z, 0.5 * math.hypot(wide, deep)))
    part.finish("far_towers")
    # Dense 360-degree Bogotá skyline ring in `far_roofs` (unbaked, excluded from walk.bin).
    rng, sky = random.Random(11), kit.Part()
    walls = ("cover", "cream", "stone_lt", "slab_c", "kerb", "cover_dk", "stone")
    caps = ("stone_dk", "cover_dk", "cream_dk")
    def clear_o(cx, cz, w, d):
        pad = max(w, d) * 0.65
        return not (-180 - pad < cx < 20 + pad and -85 - pad < cz < 130 + pad)
    def fits_o(cx, cz, w, d, gap=5.0):
        rad = 0.5 * math.hypot(w, d)
        return all(math.hypot(cx - ox, cz - oz) >= rad + or_ + gap for ox, oz, or_ in placed)
    for k in range(110):
        w, d = rng.uniform(14, 26), rng.uniform(11, 20)
        h = rng.choice((12, 16, 22, 28, 36, 46, 58))
        for attempt in range(8):
            a = math.tau * k / 110 + rng.uniform(-.035, .035) + attempt * 0.025
            r = rng.uniform(150, 270)
            cx, cz = -80 + r * math.cos(a), 20 + r * math.sin(a)
            if clear_o(cx, cz, w, d) and fits_o(cx, cz, w, d, 5.0):
                placed.append((cx, cz, 0.5 * math.hypot(w, d)))
                turn = Matrix.Rotation(a + rng.choice((0, math.pi / 2)), 3, "Z")
                sky.box((w, d, h), (cx, cz, h / 2 - 1.9), rng.choice(walls), turn=turn)
                if h >= 22:
                    sky.box((w * 0.56, d * 0.56, 2.5), (cx, cz, h + 1.25 - 1.9), rng.choice(caps), turn=turn)
                break
    for k in range(100):
        w, d = rng.uniform(18, 32), rng.uniform(14, 24)
        h = rng.choice((15, 22, 30, 42, 54, 68))
        for attempt in range(8):
            a = math.tau * k / 100 + rng.uniform(-.035, .035) + attempt * 0.025
            r = rng.uniform(275, 460)
            cx, cz = -80 + r * math.cos(a), 20 + r * math.sin(a)
            if fits_o(cx, cz, w, d, 6.0):
                placed.append((cx, cz, 0.5 * math.hypot(w, d)))
                turn = Matrix.Rotation(a + rng.uniform(-.08, .08), 3, "Z")
                sky.box((w, d, h), (cx, cz, h / 2 - 1.9), rng.choice(walls), turn=turn)
                if h >= 28:
                    sky.box((w * 0.56, d * 0.56, 2.5), (cx, cz, h + 1.25 - 1.9), rng.choice(caps), turn=turn)
                break
    sky.finish("far_roofs")
