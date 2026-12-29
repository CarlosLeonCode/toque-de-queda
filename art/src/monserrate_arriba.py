"""What stands on top of Monserrate, for whoever gets up there: the upper station of the
cable car with its red cabin, the way with stairs and crosses, the white sanctuary with its
bell tower, the lane of stalls, the balustrade over the city, the slopes with their trees,
Guadalupe to the south and Bogotá in the dark. `monserrate.py` is the same hill as seen from
below; the colours are its own.

The plan is told in metres, x to the east and z to the south, as in the browser; y is up. A
piece has its origin on the ground and looks towards -Y, as in the rest of the kit; what
lies on the ground of the whole zone is made at its place. tools/build_monserrate.py sets
everything down.
"""
import math
import os
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Matrix, Vector, noise

import cementerio as cem
import kit

_palette = dict(kit.PALETTE)
import plaza                                         # brings the colours of people, which nobody needs here

kit.PALETTE.clear()
kit.PALETTE.update(_palette)
kit.NAMES[:] = list(kit.PALETTE)
from ayuelos import Wall, bar
from kit import GLASS, GLOW, Part

V = Vector
Z = cem.Z
UP = V((0, 0, 1))
WHITE, SHADE = "wall_white", "wall_white_dk"

# -- colours ------------------------------------------------------------------------------------
# The palette is full: these take the places of the stone of the cemetery's chapel.
EXTRA = {"honey": ("purple", "5C3A7C"), "honey_dk": ("purple_dk", "46295F"), "honey_lt": ("purple_lt", "7650A0"), "lichen": ("bronze", "8A6A32"), "brick_joint": ("bronze_dk", "5F4722")}
_CELLS = ("rubber", "plastic", "plastic_lt", "seat", "seat_dk", "wool_dk", "shoe", "shoe_sole", "bellows", "bellows_dk", "gas", "gas_dk", "bone", "hair_grey")      # nothing up here has them


def _air():
    """Colours of the city below, from its roofs to the horizon: how pale, then from cool to
    warm. Given as light, as the game's shader measures them, and not as on the screen."""
    pale = (.50, .578, .612, .642, .668, .692, .715, .740, .765, .80)
    screen = lambda c: round(255 * (1.055 * min(1, c) ** (1 / 2.4) - .055))
    hexed = lambda rgb: "".join(f"{screen(c):02X}" for c in rgb)
    out = {}
    for k, m in enumerate(pale):
        far = k / 9
        out[_CELLS[k]] = (f"air_{k}", hexed((m + .01 + .19 * far, m + .02 + .07 * far, m + .06 * (1 - far))))
    return out | {"gas": ("roof_warm", hexed((.86, .66, .60))), "gas_dk": ("roof_clay", hexed((.70, .59, .565))), "bone": ("tower_dk", "2A2E36")}


EXTRA |= _air()


def letters():
    cem.letters()
    kit.GLYPHS.setdefault(":", (.4, [[(.2, .9), (.2, 1.6)], [(.2, 3.6), (.2, 4.3)]]))


def colours():
    """Before letters() and before any material."""
    cem.colours()
    table = [EXTRA.get(name, (name, value)) for name, value in kit.PALETTE.items()]
    kit.PALETTE.clear()
    kit.PALETTE.update(table)
    kit.NAMES[:] = list(kit.PALETTE)


# == the plan =====================================================================================
L1, L2, L3 = 1.2, 2.4, 3.6                           # the terraces, one flight of eight steps apart
RISE, TREAD = .15, .30
CHURCH, NAVE_W, NAVE_D, FLOOR = (32.0, 1.0), 14.0, 32.0, .30     # its middle; it looks west
TOWER, TOWER_W = (9.76, -13.6), 5.2                  # in the church's own axes: on the right of its front
DOCK = (-44.6, -25.0)                                # the middle of the cabin at the platform
CABIN = (4.2, 2.5, 2.45)                             # long, wide, tall
CABLE = 4.7                                          # height of the cable over the cabin's floor
FALL = math.radians(30)                              # how steeply it goes down
STATION = (-40.0, -20.0, 16.0)                       # its middle and its side
BAY = (-48.0, -27.5, -41.8, -23.66)                  # where the platform has no floor
PHOTO = (45.8, -16.8)                                # the photographer's stall, at the end of the lane

VIEW = (-30.05, 10.25)                               # where one looks from, between two pillars

REGIONS = {                                          # where one walks: x0, z0, x1, z1, height
    "station": (-48, -28, -32, -12, 0), "square": (-32, -27, -20, -9, 0),
    "way_1": (-17.6, -21, -9.4, -15, L1), "way_2": (-7, -21, 1, -15, L2),
    "atrium": (3.4, -23, 16, 22, L3), "terrace": (-31, -6.6, -1.4, 24, L1), "lane": (16, -19, 44, -14.6, L3),
    "photo": (44, -18.8, 47.7, -14.8, L3),
}
FLIGHTS = {                                          # stairs: x0, z0, x1, z1, the way up, from, to
    "stairs_1": (-20, -21, -17.6, -15, "x", 0, L1), "stairs_2": (-9.4, -21, -7, -15, "x", L1, L2), "stairs_3": (1, -21, 3.4, -15, "x", L2, L3),
    "stairs_big": (-1.4, -4, 3.4, 6, "x", L1, L3), "stairs_4": (-31, -9, -26, -6.6, "z", 0, L1),
}
BUILT = {                                            # what stands on the ground beside them
    "church": (16, -6, 48, 8, L3), "tower": (15.6, 8, 21.4, 13.6, L3), "aisle_n": (24, -9.6, 44, -6, L3), "aisle_s": (21.4, 8, 44, 11.6, L3),
    "stalls_n": (16, -22.6, 48, -19, L3), "stalls_s": (16, -14.6, 44, -11, L3), "stall_photo": (44, -19, 48, -14.6, L3),
}


def height(xs, zs):
    """The floor under any spots of the plan, given as arrays; -9 where nobody goes."""
    y = np.full(np.shape(xs), -9.0)
    inside = lambda r: (xs >= r[0]) & (xs <= r[2]) & (zs >= r[1]) & (zs <= r[3])
    for r in REGIONS.values():
        y[inside(r)] = r[4]
    for x0, z0, x1, z1, way, low, high in FLIGHTS.values():
        on = inside((x0, z0, x1, z1))
        k = (xs - x0) / (x1 - x0) if way == "x" else (zs - z0) / (z1 - z0)
        y[on] = (low + (high - low) * k)[on]
    # Into the church there are two low steps; the altar has one more.
    cx, cz = CHURCH
    front = cx - NAVE_D / 2
    on = inside((front - .75, cz - 2.2, front + .05, cz + 2.2))
    y[on] = (L3 + FLOOR * np.clip((xs - front + .75) / .7, 0, 1))[on]
    y[inside((front, cz - NAVE_W / 2, front + NAVE_D, cz + NAVE_W / 2))] = L3 + FLOOR
    y[inside((cx + 9.6, cz - 3.6, cx + 14.6, cz + 3.6))] = L3 + FLOOR + .15
    tx, tz = cx + TOWER[1], cz + TOWER[0]
    y[inside((tx - TOWER_W / 2, tz - TOWER_W / 2, tx + TOWER_W / 2, tz + TOWER_W / 2))] = L3
    y[inside(BAY)] = -9
    half = CABIN[0] / 2
    y[inside((DOCK[0] - half, DOCK[1] - CABIN[1] / 2, DOCK[0] + half, BAY[3] + .01))] = 0      # the parked cabin
    return y


# == shapes in common ==============================================================================
def at(x, z, y=0.0):
    """A spot of the plan as Blender has it."""
    return V((x, -z, y))


def facing(part, points, color, toward, slot=0):
    """A flat face that is seen from the side `toward`."""
    points = [V(p) for p in points]
    n = sum(((b - points[0]).cross(c - points[0]) for b, c in zip(points[1:], points[2:])), V())
    return part.face(points if n.dot(V(toward)) >= 0 else points[::-1], color, slot)


def flat(part, x0, z0, x1, z1, y, color):
    return facing(part, [at(x0, z0, y), at(x1, z0, y), at(x1, z1, y), at(x0, z1, y)], color, UP)


def rounded(wall, u0, u1, spring, top, thick, color, inner=None, steps=5):
    """Turns the upper corners of an opening into an arch, through the whole wall."""
    c, half = (u0 + u1) / 2, (u1 - u0) / 2
    for s in (-1, 1):
        ring = [(c + s * half * math.cos(math.pi / 2 * k / steps), spring + (top - spring) * math.sin(math.pi / 2 * k / steps)) for k in range(steps + 1)]
        corner = (c + s * half, top)
        for (a, b), (p, q) in zip(ring, ring[1:]):
            facing(wall.part, [wall.at(a, b), wall.at(p, q), wall.at(*corner)], color, wall.n)
            facing(wall.part, [wall.at(a, b, -thick), wall.at(p, q, -thick), wall.at(*corner, -thick)], inner or color, -wall.n)
            facing(wall.part, [wall.at(a, b), wall.at(p, q), wall.at(p, q, -thick), wall.at(a, b, -thick)], color, wall.u * -s - UP)


def arch_trim(wall, u0, u1, low, spring, top, wide, color, out=.08, steps=5):
    """A moulding round an opening with an arch."""
    c, half = (u0 + u1) / 2, (u1 - u0) / 2
    for a, b in ((u0 - wide, u0), (u1, u1 + wide)):
        wall.slab(a, b, low, spring, color, out)
    ring = lambda r, h: [(c - (half + r) * math.cos(math.pi * k / steps / 2), spring + (top - spring + h) * math.sin(math.pi * k / steps / 2)) for k in range(steps * 2 + 1)]
    inner, outer = ring(0, 0), ring(wide, wide)
    for a, b, p, q in zip(inner, inner[1:], outer[1:], outer):
        facing(wall.part, [wall.at(*a, out), wall.at(*b, out), wall.at(*p, out), wall.at(*q, out)], color, wall.n)
        mid = V(((p[0] + q[0]) / 2 - c, 0, (p[1] + q[1]) / 2 - spring))
        facing(wall.part, [wall.at(*q, out), wall.at(*p, out), wall.at(*p), wall.at(*q)], color, wall.u * mid.x + UP * mid.z)
        facing(wall.part, [wall.at(*a, out), wall.at(*b, out), wall.at(*b), wall.at(*a)], color, -wall.u * mid.x - UP * mid.z)


def frame_of(wall, u, v, out=0.0):
    return kit.frame(wall.at(u, v, out), wall.u, UP)


# == the ground ====================================================================================
def paving(name, x0, z0, x1, z1, y, seed=1, long=1.15, deep=.62, colors=("slab_a", "slab_c", "slab_a", "stone_lt"), border="stone", holes=()):
    """Slabs in rows over a dark bed that shows between them, a row of stones round them."""
    part, rng, gap = Part(), random.Random(seed), .009
    clear = lambda a, b, c, d: any(a < h[2] - .01 and c > h[0] + .01 and b < h[3] - .01 and d > h[1] + .01 for h in holes)

    def slab(a, b, c, d, color):
        if not clear(a, b, c, d):
            flat(part, a + gap, b + gap, c - gap, d - gap, y, color)
            flat(part, a, b, c, d, y - .014, "joint")
    edge = .34 if border else 0
    if border:
        for a, b, c, d, along in ((x0, z0, x1, z0 + edge, 0), (x0, z1 - edge, x1, z1, 0), (x0, z0 + edge, x0 + edge, z1 - edge, 1), (x1 - edge, z0 + edge, x1, z1 - edge, 1)):
            n = max(1, round(((d - b) if along else (c - a)) / 1.4))
            for k in range(n):
                p, q = k / n, (k + 1) / n
                slab(*((a, b + (d - b) * p, c, b + (d - b) * q) if along else (a + (c - a) * p, b, a + (c - a) * q, d)), border)
    x0, z0, x1, z1 = x0 + edge, z0 + edge, x1 - edge, z1 - edge
    rows, cols = max(1, round((z1 - z0) / deep)), max(1, round((x1 - x0) / long))
    dz, dx = (z1 - z0) / rows, (x1 - x0) / cols
    for r in range(rows):
        shift = .5 if r % 2 else 0
        for c in range(cols + (1 if shift else 0)):
            a, b = max(x0, x0 + dx * (c - shift)), min(x1, x0 + dx * (c + 1 - shift))
            slab(a, z0 + dz * r, b, z0 + dz * (r + 1), rng.choice(colors) if rng.random() < .93 else "stone")
    return part.finish(name)


def stairs(key):
    """A flight of stone steps, with moss in the corners."""
    x0, z0, x1, z1, way, low, high = FLIGHTS[key]
    part, rng = Part(), random.Random(len(key) + int(x0))
    n = round((high - low) / RISE)
    back = V((-1, 0, 0)) if way == "x" else V((0, 1, 0))
    for k in range(n):
        p, q, y = k / n, (k + 1) / n, low + (high - low) * (k + 1) / n
        ring = (x0 + (x1 - x0) * p, z0, x0 + (x1 - x0) * q, z1) if way == "x" else (x0, z0 + (z1 - z0) * p, x1, z0 + (z1 - z0) * q)
        parts = 5 if way == "x" and z1 - z0 < 8 else 8 if way == "x" else 4
        for m in range(parts):
            a, b = m / parts, (m + 1) / parts
            tone = rng.choice(("stone_lt", "slab_c", "stone_lt", "slab_a"))
            if way == "x":
                za, zb = z0 + (z1 - z0) * a, z0 + (z1 - z0) * b
                flat(part, ring[0] - .03, za + .008, ring[2] - .03 if k < n - 1 else ring[2], zb - .008, y, tone)
                flat(part, ring[0], za, ring[2], zb, y - .014, "joint")
                facing(part, [at(ring[0], za, y - RISE - .05), at(ring[0], zb, y - RISE - .05), at(ring[0], zb, y - .03), at(ring[0], za, y - .03)], "stone", back)
                facing(part, [at(ring[0] - .03, za, y - .035), at(ring[0] - .03, zb, y - .035), at(ring[0] - .03, zb, y), at(ring[0] - .03, za, y)], "stone_dk", back)
            else:
                xa, xb = x0 + (x1 - x0) * a, x0 + (x1 - x0) * b
                flat(part, xa + .008, ring[1] - .03, xb - .008, ring[3] - .03 if k < n - 1 else ring[3], y, tone)
                flat(part, xa, ring[1], xb, ring[3], y - .014, "joint")
                facing(part, [at(xa, ring[1], y - RISE - .05), at(xb, ring[1], y - RISE - .05), at(xb, ring[1], y - .03), at(xa, ring[1], y - .03)], "stone", back)
                facing(part, [at(xa, ring[1] - .03, y - .035), at(xb, ring[1] - .03, y - .035), at(xb, ring[1] - .03, y), at(xa, ring[1] - .03, y)], "stone_dk", back)
    return part


def low_wall(a, b, ya, yb, tall=.5, thick=.36, seed=1, cap="stone_lt", drop=1.6):
    """A garden wall of rough stone from one spot of the plan to another, also down a flight:
    `ya`, `yb` are the heights of the floor at its ends."""
    part, rng = Part(), random.Random(seed)
    p, q = at(*a), at(*b)
    way = (q - p).normalized()
    side, long = V((way.y, -way.x, 0)) * thick / 2, (q - p).length
    n = max(1, round(long / 1.3))
    for k in range(n):
        s, e = p.lerp(q, k / n), p.lerp(q, (k + 1) / n)
        ys, ye = ya + (yb - ya) * k / n, ya + (yb - ya) * (k + 1) / n
        for m in (-1, 1):
            rows = [(-drop, -.1), (-.1, tall * .5), (tall * .5, tall)]
            for r, (lo, hi) in enumerate(rows):
                mid = s.lerp(e, rng.uniform(.3, .7) if r % 2 else .5)
                ym = ys + (ye - ys) * ((mid - s).length / max(1e-6, (e - s).length))
                for (u, yu), (w, yw) in (((s, ys), (mid, ym)), ((mid, ym), (e, ye))):
                    facing(part, [u + side * m + UP * (yu + lo), w + side * m + UP * (yw + lo), w + side * m + UP * (yw + hi), u + side * m + UP * (yu + hi)],
                           rng.choice(("stone", "stone_dk", "cobble_c", "stone")), side * m)
        o = side * 1.18
        top = [(s, ys + tall), (e, ye + tall)]
        for lo, hi, m in ((0, .07, 1), (0, .07, -1)):
            facing(part, [top[0][0] + o * m + UP * (top[0][1] + lo), top[1][0] + o * m + UP * (top[1][1] + lo), top[1][0] + o * m + UP * (top[1][1] + hi), top[0][0] + o * m + UP * (top[0][1] + hi)], cap, side * m)
        facing(part, [s + o + UP * (ys + tall + .07), e + o + UP * (ye + tall + .07), e - o + UP * (ye + tall + .07), s - o + UP * (ys + tall + .07)], cap, UP)
        facing(part, [s + o + UP * (ys + tall), e + o + UP * (ye + tall), e - o + UP * (ye + tall), s - o + UP * (ys + tall)], cap, -UP)
    for end, y, m in ((p, ya, -1), (q, yb, 1)):
        for lo, hi, w, color in ((-drop, tall, 1, "stone"), (tall, tall + .07, 1.18, cap)):
            facing(part, [end + side * w + UP * (y + lo), end - side * w + UP * (y + lo), end - side * w + UP * (y + hi), end + side * w + UP * (y + hi)], color, way * m)
    return part


BALUSTER = 3.0                                       # metres of one stretch


def balustrade(long=BALUSTER):
    """One stretch along +X, seen from both sides, with the pillar at its beginning."""
    part = Part()
    part.box((.42, .42, 1.06), (0, 0, .53), WHITE, .02)
    part.box((.54, .54, .09), (0, 0, 1.10), SHADE, .02)
    part.box((long, .34, .16), (long / 2, 0, .08), WHITE)
    part.box((long, .32, .13), (long / 2, 0, .97), WHITE, .02)
    n = round((long - .42) / .30)
    for k in range(n):
        x = .21 + (long - .42) * (k + .5) / n
        part.lathe([(.055, .16), (.095, .36), (.05, .66), (.075, .905)], 6, (x, 0, 0), WHITE, caps=(False, False))
    return part


def pillar():
    """What closes a balustrade."""
    part = Part()
    part.box((.42, .42, 1.06), (0, 0, .53), WHITE, .02)
    part.box((.54, .54, .09), (0, 0, 1.10), SHADE, .02)
    return part


def retaining(a, b, y, deep=3.2, seed=1):
    """The wall of stone that holds a terrace up, seen from below and from the cabin."""
    part, rng = Part(), random.Random(seed)
    wall = Wall(part, tuple(at(*a)[:2]), tuple(at(*b)[:2]), y - deep)
    n = max(1, round(wall.long / 1.6))
    for r in range(4):
        for k in range(n):
            u0, u1 = wall.long * k / n, wall.long * (k + 1) / n
            wall.panel(u0, u1, deep * r / 4, deep * (r + 1) / 4, rng.choice(("stone", "stone_dk", "cobble_c", "stone")), .02)
    wall.slab(0, wall.long, deep - .16, deep - .02, SHADE, .14)
    return part


# == the hill ======================================================================================
FAR = -150.0                                         # how far below the city lies: a quarter of the real


def brink(z):
    """Where the hill begins to fall in the west: at the station, and nearer at the terrace."""
    return -50 + 17 * min(1, max(0, (z + 11) / 5))


def slope(x, z):
    """The mountain outside of what was built on it."""
    west, east, side = max(brink(z) - x, 0), max(x - 52, 0), max(-32 - z, z - 32, 0)
    edge = 3.0 * min(1, max(0, (x + 50) / 60)) - 1.2
    d = math.sqrt(west * west + side * side)
    y = edge - .92 * west - .60 * side ** .96 - .16 * min(east, 90) - .05 * max(0, east - 90)
    if d > 3:
        k = min(1, d / 60)
        y += k * (17 * noise.noise(V((x * .021 + 4, z * .021, 1.3))) + 6 * noise.noise(V((x * .06, z * .06 + 9, 4))))
    # A clearing under the cable, for the cabin hangs low where the hill is steep.
    down, t = DOCK[0] - x, min(1, max(0, (15 - abs(z - DOCK[1])) / 7))
    if down > 0 and t:
        y += t * (min(y, -down * math.tan(FALL) - 6 - .30 * down) - y)
    return max(FAR - 4, y)


def axis(low, high, reach):
    """A metre apart where one walks, and wider and wider beyond."""
    def out(start, sign):
        got, step, p = [], 2.0, start
        while abs(p - start) < reach:
            p += sign * step
            got.append(p)
            step *= 1.24
        return got
    return np.array(out(low, -1)[::-1] + list(range(low, high + 1)) + out(high, 1), float)


GRASS = ("hill_b", "hill_a", "hill_b", "hill_d", "grass")


def terrain():
    """The gardens between the terraces, lit with the rest, and the slopes around."""
    xs, zs = axis(-52, 52, 330), axis(-32, 32, 330)
    ground = np.array([[slope(x, z) for x in xs] for z in zs])
    fixed = np.zeros(ground.shape, bool)
    X, Y = np.meshgrid(xs, zs)
    paved = []
    for r in (*REGIONS.values(), *BUILT.values()):
        on = (X >= r[0]) & (X <= r[2]) & (Y >= r[1]) & (Y <= r[3])
        ground[on], fixed[on] = r[4] - .10, True
        paved.append(r[:4])
    for r in FLIGHTS.values():
        on = (X >= r[0]) & (X <= r[2]) & (Y >= r[1]) & (Y <= r[3])
        k = (X - r[0]) / (r[2] - r[0]) if r[4] == "x" else (Y - r[1]) / (r[3] - r[1])
        ground[on], fixed[on] = (r[5] + (r[6] - r[5]) * k - .25)[on], True
        paved.append(r[:4])
    # Under the bay of the cabin and before it the hill lies well below.
    bay = (X < BAY[2] + .3) & (X >= -52) & (Y > BAY[1] - 1) & (Y < BAY[3] + 1)
    ground[bay], fixed[bay] = np.minimum(ground[bay], -8.7), True
    edge = np.array([[brink(z) for x in xs] for z in zs])
    inner = (X > edge) & (X < 52) & (Y > -32) & (Y < 32) & ~fixed
    for _ in range(500):
        mean = (np.roll(ground, 1, 0) + np.roll(ground, -1, 0) + np.roll(ground, 1, 1) + np.roll(ground, -1, 1)) / 4
        ground[inner] = mean[inner]
    rough = np.array([[.16 * noise.noise(V((x * .35, z * .35, 2))) for x in xs] for z in zs])
    ground[inner] += rough[inner]
    # Outside the net is four times as wide; at the border both agree.
    i0, i1, j0, j1 = (int(np.abs(line - v).argmin()) for line, v in ((xs, -52), (xs, 52), (zs, -32), (zs, 32)))
    for j in (j0, j1):
        ground[j, i0:i1 + 1] = np.interp(xs[i0:i1 + 1], xs[i0:i1 + 1:4], ground[j, i0:i1 + 1:4])
    for i in (i0, i1):
        ground[j0:j1 + 1, i] = np.interp(zs[j0:j1 + 1], zs[j0:j1 + 1:4], ground[j0:j1 + 1:4, i])
    wide = lambda a, b, n: [*range(a), *range(a, b, 4), *range(b, n)]
    cells = [(i, i + 1, j, j + 1) for j in range(j0, j1) for i in range(i0, i1)]
    ci, cj = wide(i0, i1, len(xs)), wide(j0, j1, len(zs))
    cells += [(i, k, j, m) for j, m in zip(cj, cj[1:]) for i, k in zip(ci, ci[1:]) if not (i >= i0 and k <= i1 and j >= j0 and m <= j1)]
    rng, parts = random.Random(4), {}
    covered = lambda a, b, c, d: any(a >= r[0] and c <= r[2] and b >= r[1] and d <= r[3] for r in paved)
    for turn, (i, k, j, m) in enumerate(cells):
        a, b, c, d = xs[i], zs[j], xs[k], zs[m]
        near = k - i == 1 and i0 <= i < i1 and j0 <= j < j1
        if near and covered(a, b, c, d) or near and c <= BAY[2] and b >= BAY[1] and d <= BAY[3]:
            continue
        key = ("pavement_grass", int((a + 52) // 26), int((b + 32) // 22)) if near else ("far_hills", int(a > 0), int(b > 0))
        part = parts.setdefault(key, Part())
        p = [at(a, b, ground[j, i]), at(c, b, ground[j, k]), at(c, d, ground[m, k]), at(a, d, ground[m, i])]
        for tri in ((p[0], p[1], p[2]), (p[0], p[2], p[3])) if (turn + j) % 2 else ((p[0], p[1], p[3]), (p[1], p[2], p[3])):
            n = (tri[1] - tri[0]).cross(tri[2] - tri[0]).normalized()
            patch = noise.noise(V((tri[0].x * .06, tri[0].y * .06, 1.7)))
            color = rng.choice(("rock", "rock_dk")) if abs(n.z) < .66 and patch > .12 and not near else "hill_c" if patch > .30 else rng.choice(GRASS)
            facing(part, tri, color, UP)
    return parts, lambda x, z: float(ground[int(np.abs(zs - z).argmin()), int(np.abs(xs - x).argmin())])


def bush(part, spot, size, rng, tones=("hill_d", "hill_b", "hill_a")):
    plaza.crown(part, spot, size, rng, tones)


def pine(part, spot, tall, rng):
    """A pine of the slopes: four skirts, darker below."""
    spot, turn = V(spot), rng.random()
    part.lathe([(.05 * tall, -.6), (.02 * tall, tall * .5)], 5, spot, "trunk", caps=(False, False))
    for k in range(4):
        r = tall * (.25 - .05 * k) * rng.uniform(.9, 1.1)
        z = tall * (.16 + .20 * k)
        part.lathe([(r * .55, z - .02 * tall), (r, z), (0, z + tall * .30)], 7, spot, "hill_d", phase=turn + k * .4, colors=["iron_green", ("green_wood_dk", "hill_d", "hill_d", "hill_b")[k]], caps=(True, False))


def eucalyptus(part, spot, tall, rng):
    """Tall and bare, its leaves in a few clouds near the top."""
    spot = V(spot)
    lean = V((rng.uniform(-.06, .06), rng.uniform(-.06, .06), 1))
    bar(part, spot - UP * .5, spot + lean * tall * .92, .035 * tall ** .6, "wool_lt")
    for k in range(4):
        a, t = k * 2.2 + rng.random(), .52 + .15 * k
        r = tall * (.13 - .012 * k)
        c = spot + lean * tall * t + V((r * .8 * math.cos(a), r * .8 * math.sin(a), 0))
        bush(part, c, r * 1.15, rng, ("green_wood_dk", "hill_d", "hill_b"))


def woods(ground):
    """Trees of the slopes: cheap, never walked to. None hides the city from the terraces."""
    rng, near, far = random.Random(12), Part(), Part()
    count = 0
    while count < 430:
        x, z = rng.uniform(-190, 150), rng.uniform(-170, 170)
        out = max(brink(z) - 5 - x, x - 54, abs(z) - 33)
        if out < 0:
            continue
        if -120 < x < -50 and abs(z + 25) < 9:                  # below the cable
            continue
        y, size = ground(x, z), rng.uniform(5.5, 9.5)
        eye = 3.4 - .24 * math.hypot(max(0, -31 - x), max(0, z - 24))
        if x < 0 and z > -30 and y + size > eye:
            continue
        dx, dz = VIEW[0] - x, VIEW[1] - z
        if dx > 0 and -.15 < dz / dx < 1.15 and y + size * 1.2 > L1 + 1.0 - .52 * math.hypot(dx, dz):      # nor the three lights
            continue
        if z > 30 and x < 60 and y + size > 2.6:                # Guadalupe stays in sight
            continue
        part = near if out < 40 else far
        if out < 40:
            (pine if rng.random() < .55 else eucalyptus)(part, at(x, z, y - .3), size * 1.15, rng)
        else:
            plaza.crown(part, at(x, z, y + size * .4), size * .75, rng)
        count += 1
    near.finish("far_hills_woods_near")
    far.finish("far_hills_woods")


def guadalupe():
    """The hill to the south, with its white chapel and the figure over it."""
    part, rng = Part(), random.Random(5)
    c, top = at(95, 505), 58.0
    rows, n = 9, 26
    ring = lambda k: [c + V((math.cos(math.tau * i / n) * r * 1.55, math.sin(math.tau * i / n) * r, 0)) + UP * h for i, (r, h) in
                      enumerate(((22 + 270 * (k / rows) ** 1.1 * (1 + .16 * math.sin(i * 1.9) * (k > 0)), top - (top - FAR) * (k / rows) ** 1.25 + (9 * noise.noise(V((i * .9, k * .8, 3))) if k else 0)) for i in range(n)))]
    rings = [ring(k) for k in range(rows + 1)]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            for tri in ((a[i], a[j], b[i]), (a[j], b[j], b[i])):
                facing(part, tri, rng.choice(("hill_a", "hill_b", "hill_b", "hill_d", "hill_c")), (tri[0] - c) * V((1, 1, 0)).length + UP * 90)
    facing(part, rings[0], "hill_a", UP)
    small = Part()
    plaza.shrine(small, (0, 0, 0))
    part.add(small, Matrix.Translation(c + UP * (top + 2)) @ Matrix.Rotation(math.radians(200), 4, "Z") @ Matrix.Scale(.62, 4))
    part.finish("far_hills_guadalupe")


def ridge():
    """The mountains behind, to the east and north."""
    part, rng = Part(), random.Random(9)
    for far, high, tone in ((330, 34, ("hill_b", "hill_d")), (620, 86, ("hill_d", "green_wood_dk"))):
        last = None
        for k in range(45):
            a = math.radians(-78 + 190 * k / 44)
            tall = high * math.sin(math.pi * k / 44) ** .5 * (.62 + .30 * math.sin(k * .7) + .16 * math.sin(k * 1.9 + 1) + rng.uniform(-.05, .05))
            foot = V((far * math.cos(a), far * math.sin(a), FAR * .5))
            here = (foot, V((foot.x * 1.12, foot.y * 1.12, tall - 60 * (1 - math.sin(math.pi * k / 44) ** .5))))
            if last:
                facing(part, [last[0], here[0], here[1]], rng.choice(tone), -foot + UP * 60)
                facing(part, [last[0], here[1], last[1]], rng.choice(tone), -foot + UP * 60)
            last = here
    part.finish("far_hills_ridge")


# == the city below ================================================================================
LIGHTS = {                                           # x, z on the plan: the last three lights
    "hayuelos": (-492, -78), "instituto": (-352, -148), "aeropuerto": (-434, -318),
}


# On Day 23 the game paints whatever is far with one dark colour, all but what is pale: the
# paler a face, the more it keeps of its own light and of the mist. So AIR goes from a roof in
# the dark to the haze of the horizon, and nothing of it shines.
EYES = [(-30.05, 2.85, 10.25), (-30, 2.85, 18), (-30, 2.85, 1), (4, 5.25, 12), (-45, 1.7, -25), (-75, -15.5, -25), (-105, -33, -25)]     # x, y, z
TURN = math.radians(7)                               # the streets do not run quite to the west
FOOT = (-196.0, 0.0)                                 # where they begin
ACROSS = [(34, 7), (118, 10), (226, 8), (352, 11), (520, 9), (700, 12), (930, 10), (1180, 12)]          # avenues along the hills: how far out, how wide
OUTWARD = [(-560, 9), (-405, 8), (-268, 10), (-150, 7), (-52, 9), (44, 8), (152, 10), (262, 7), (388, 9), (548, 9)]       # and those away from them
CITY_END = 1230.0


def on_grid(u, v):
    """From the streets' own axes, u away from the hills and v to the north, to the plan."""
    c, s = math.cos(TURN), math.sin(TURN)
    return FOOT[0] - u * c + v * s, FOOT[1] - u * s - v * c


def out_there(x, z):
    return math.hypot(x + 30, z - 10)


def tone(rng, level, loose=.5):
    """One of the ten of AIR; what falls between two of them is scattered over both."""
    return f"air_{int(min(9, max(0, math.floor(level + rng.uniform(-loose, loose) + .5))))}"


def street_tone(d):
    return float(np.interp(d, (0, 260, 520, 800, 1100, 1400, 1800, 2200, 2560), (1.9, 2.2, 2.7, 3.5, 4.6, 5.7, 6.9, 7.8, 8.3)))


def roof_tone(d):
    return float(np.interp(d, (0, 260, 520, 800, 1000, CITY_END), (.7, .9, 1.4, 2.4, 3.7, 5.3)))


def allowed(x, z, half):
    """How high something may stand there before it comes between an eye and one of the lights."""
    most = 999.0
    for ex, ey, ez in EYES:
        for lx, lz in LIGHTS.values():
            dx, dz = lx - ex, lz - ez
            far = math.hypot(dx, dz)
            t = ((x - ex) * dx + (z - ez) * dz) / far
            if 0 < t < far - 4 and abs((x - ex) * dz - (z - ez) * dx) / far < half + 17:
                most = min(most, ey + (FAR + 1.0 - ey) * min(1, (t + half) / far) - (FAR - 1))
    return most


def house(part, u, v, w, d, tall, top, wall, rng, gable=False, y=FAR - 1):
    """A box on the grid without its floor and without the sides that nobody gets to see."""
    corner = [on_grid(u + a * w / 2, v + b * d / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    cx, cz = on_grid(u, v)
    away = max(1, out_there(cx, cz))
    low, high = [at(*c, y - (2.5 if y > FAR else 0)) for c in corner], [at(*c, y + tall) for c in corner]
    centre = at(cx, cz, y)
    for i in range(4):
        j = (i + 1) % 4
        mid = (low[i] + low[j]) / 2
        n = V((mid.x - centre.x, mid.y - centre.y, 0)).normalized()
        if n.dot((V((-30, -10, 0)) - V((cx, -cz, 0))) / away) > -min(.5, 60 / away):
            facing(part, [low[i], low[j], high[j], high[i]], wall, n)
    if gable:
        ridge = [(high[0] + high[3]) / 2, (high[1] + high[2]) / 2] if w > d else [(high[0] + high[1]) / 2, (high[3] + high[2]) / 2]
        ridge = [p + UP * min(w, d) * .24 for p in ridge]
        a, b, c, e = high if w > d else (high[1], high[2], high[3], high[0])
        r, q = ridge
        facing(part, [a, b, q, r], top, UP)
        facing(part, [e, c, q, r], top, UP)
        facing(part, [a, e, r], wall, (a + e) / 2 - centre)
        facing(part, [b, c, q], wall, (b + c) / 2 - centre)
    else:
        facing(part, high, top, UP)


def road(part, spots, wide, rise, rng, more):
    """An avenue through some spots of the plan, a little over the streets and paler."""
    for (x0, z0), (x1, z1) in zip(spots, spots[1:]):
        long = math.hypot(x1 - x0, z1 - z0)
        nx, nz = -(z1 - z0) / long * wide / 2, (x1 - x0) / long * wide / 2
        n = max(1, round(long / 42))
        for k in range(n):
            a, b = (x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n), (x0 + (x1 - x0) * (k + 1) / n, z0 + (z1 - z0) * (k + 1) / n)
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if slope(*c) > FAR - 2 or any(math.dist(c, light) < 17 for light in LIGHTS.values()):
                continue
            y = FAR - 1 + rise * (1 + out_there(*c) / 400)          # far away a hand's breadth would flicker
            facing(part, [at(a[0] + nx, a[1] + nz, y), at(b[0] + nx, b[1] + nz, y), at(b[0] - nx, b[1] - nz, y), at(a[0] - nx, a[1] - nz, y)], tone(rng, street_tone(out_there(*c)) + more, .25), UP)


def city():
    """Bogotá in the dark: low roofs between straight streets, avenues that lead away, the
    towers of the centre to the south-west, and further and further out only the mist. The
    three lights stand clear of everything."""
    rng, ground, near, wide, towers = random.Random(6), Part(), Part(), Part(), Part()
    # The floor of it all, in rings: streets where there is a city, then fields and haze.
    rings = [150.0]
    while rings[-1] < 2560:
        rings.append(rings[-1] * 1.085)
    turn = [math.radians(-118 + 4 * k) for k in range(60)]
    for r0, r1 in zip(rings, rings[1:]):
        for a, b in zip(turn, turn[1:]):
            p = [(-math.cos(t) * r, math.sin(t) * r) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))]
            for tri in ((p[0], p[1], p[2]), (p[0], p[2], p[3])):
                x, z = sum(q[0] for q in tri) / 3, sum(q[1] for q in tri) / 3
                d = out_there(x, z)
                field = 1.3 * noise.noise(V((x * .0045, z * .0045, 5))) * min(1, max(0, (d - 900) / 400))
                if slope(x + 12, z) > FAR - 2.5:     # the foot of the hill, where nobody built
                    facing(ground, [at(*q, FAR - 1) for q in tri], rng.choice(("hill_d", "green_wood_dk")), UP)
                    continue
                facing(ground, [at(*q, FAR - 1) for q in tri], tone(rng, street_tone(d) + field, .30 if d < CITY_END else .5), UP)
    reach = lambda u: 340 + .95 * u
    for u, w in ACROSS:
        side = min(1150, reach(u) + 200)
        road(ground, [on_grid(u, -side), on_grid(u, side)], w, .30, rng, 1.2)
    for v, w in OUTWARD:
        road(ground, [on_grid(-20, v), on_grid(1900, v)], w, .50, rng, 1.4)
    airport = LIGHTS["aeropuerto"]
    boulevard = [on_grid(130, -60), (airport[0] + 14, airport[1] + 16)]                 # out to the airport
    road(ground, boulevard, 10, .70, rng, 1.6)
    river = [on_grid(-10, -96), on_grid(60, -110), on_grid(118, -92), on_grid(240, -120)]      # an avenue that bends, as over an old river
    road(ground, river, 8, .70, rng, 1.4)

    def off(x, z, half):
        for a, b, w in [(boulevard[0], boulevard[1], 10)] + [(p, q, 8) for p, q in zip(river, river[1:])]:
            dx, dz = b[0] - a[0], b[1] - a[1]
            t = min(1, max(0, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)))
            if math.hypot(x - a[0] - dx * t, z - a[1] - dz * t) < w / 2 + half:
                return False
        return all(math.hypot(x - lx, z - lz) > 19 + half for lx, lz in LIGHTS.values())
    tall_ones = centre_towers()
    lines = lambda table, low, high: [(low, 0)] + [e for e in table if low < e[0] < high] + [(high, 0)]
    count = 0
    us, vs = lines(ACROSS, 0, 1400), lines(OUTWARD, -1180, 1180)
    for (ua, wa), (ub, wb) in zip(us, us[1:]):
        nu = max(1, round((ub - wb / 2 - ua - wa / 2) / 25))
        for (va, xa), (vb, xb) in zip(vs, vs[1:]):
            nv = max(1, round((vb - xb / 2 - va - xa / 2) / 27))
            for i in range(nu):
                for j in range(nv):
                    u0, u1 = (ua + wa / 2 + (ub - wb / 2 - ua - wa / 2) * (i + k) / nu for k in (0, 1))
                    v0, v1 = (va + xa / 2 + (vb - xb / 2 - va - xa / 2) * (j + k) / nv for k in (0, 1))
                    u0, u1, v0, v1 = u0 + 1.6, u1 - 1.6, v0 + 1.6, v1 - 1.6
                    x, z = on_grid((u0 + u1) / 2, (v0 + v1) / 2)
                    d = out_there(x, z)
                    if d > CITY_END or slope(x + 10, z) > FAR - 2 or abs(math.degrees(math.atan2(z - 10, -x - 30))) > 84:
                        continue
                    if rng.random() < .045:          # a park: nothing but the dark of its trees
                        flat_on(ground, u0, v0, u1, v1, FAR - .75, "hill_d")
                        continue
                    if d > 900 and rng.random() < (d - 900) / 900:
                        continue                     # further out the city thins into the fields
                    if d < 430:
                        cut = (rng.choice((2, 2, 3)), rng.choice((2, 3)))
                    elif d < 760:
                        cut = rng.choice(((1, 2), (2, 1), (1, 1)))
                    else:
                        cut = (1, 1)
                    for m in range(cut[0]):
                        for n in range(cut[1]):
                            w, deep = (u1 - u0) / cut[0], (v1 - v0) / cut[1]
                            u, v = u0 + w * (m + .5), v0 + deep * (n + .5)
                            if any(abs(u - t[0]) < (w + t[2]) / 2 + 1 and abs(v - t[1]) < (deep + t[3]) / 2 + 1 for t in tall_ones):
                                continue
                            sx, sz = on_grid(u, v)
                            if not off(sx, sz, max(w, deep) * .55):
                                continue
                            core = math.exp(-((v + 150) / 120) ** 2 - ((u - 130) / 150) ** 2)
                            tall = rng.uniform(1.3, 3.0) if d < 760 else rng.uniform(1.0, 2.2)
                            if rng.random() < .07 + .40 * core:
                                tall = rng.uniform(4, 8) + 10 * core * rng.random()
                            tall = min(tall, allowed(sx, sz, max(w, deep) / 2))
                            if tall < .5:
                                continue
                            level = roof_tone(d) + rng.uniform(-1.0, 1.0)
                            top = rng.choice(("roof_warm", "roof_clay")) if d < 700 and rng.random() < .42 else tone(rng, level, .3)
                            house(near if d < 560 else wide, u, v, w * rng.uniform(.84, .97), deep * rng.uniform(.84, .97), tall, top, tone(rng, max(0, roof_tone(d) - 1.3), .3), rng, d < 430 and tall < 3.2 and rng.random() < .6)
                            count += 1
    # The first streets climb a little up the hill.
    climb = 0
    for _ in range(2600):
        u, v = rng.uniform(-46, 24), rng.uniform(-300, 300)
        x, z = on_grid(u, v)
        y = slope(x, z)
        if not FAR - 1 < y < FAR + 26 or abs(z + 25) < 15 or rng.random() < (y - FAR) / 34 or allowed(x, z, 4) < y - FAR + 4:
            continue
        house(near, u, v, rng.uniform(4, 7), rng.uniform(4, 8), rng.uniform(1.4, 2.6), rng.choice(("roof_warm", "roof_clay", "air_1", "air_2")), "air_0", rng, rng.random() < .7, y)
        climb += 1
    for u, v, w, d, tall in tall_ones:
        x, z = on_grid(u, v)
        assert tall < allowed(x, z, max(w, d) / 2), ("before a light", u, v)
        block = tall * rng.uniform(.10, .22)
        house(towers, u, v, w * 1.7, d * 1.6, block * .5, "air_2", "air_0", rng)
        house(towers, u, v, w, d, tall, "air_2", rng.choice(("tower_dk", "tower_dk", "air_0")), rng)
        if tall > 34:                                # what stands on the roof, and a mast
            house(towers, u, v, w * .5, d * .5, 3.2, "air_1", "tower_dk", rng, y=FAR - 1 + tall)
        if tall > 48:
            p = at(x, z, FAR - 1 + tall)
            bar(towers, p, p + UP * 13, .28, "tower_dk")
    print("CITY", count, "houses", climb, "on the slope", len(tall_ones), "towers", flush=True)
    for part, name in ((ground, "ground"), (near, "near"), (wide, "wide"), (towers, "towers")):
        part.finish(f"far_roofs_{name}")
    west()


def flat_on(part, u0, v0, u1, v1, y, color):
    facing(part, [at(*on_grid(u, v), y) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], color, UP)


def centre_towers():
    """Those of the centre, south of the way that one looks to the lights: along the grid, how
    wide, deep and tall. A quarter of the real ones, like everything down there."""
    rng = random.Random(21)
    known = [(92, -118, 8.5, 8.5, 62), (150, -176, 9, 7, 52), (74, -166, 7.5, 8, 40), (128, -84, 7, 9, 38), (186, -124, 8, 8, 45), (60, -214, 8, 7, 30), (168, -232, 7, 7, 34), (212, -186, 9, 6.5, 29), (104, -250, 6.5, 8, 26), (138, -140, 6, 6, 31), (54, -86, 9, 6, 24), (244, -96, 7, 7, 27)]
    return known + [(rng.uniform(40, 290), rng.uniform(-300, -70), rng.uniform(5, 8), rng.uniform(5, 8), rng.uniform(13, 24)) for _ in range(16)]


def west():
    """Low hills beyond the plain, one behind the other, each nearer to the colour of the sky."""
    part, rng = Part(), random.Random(14)
    for r, top, level in ((1850, -92, 6.8), (2120, -52, 7.9), (2390, -6, 9.0)):
        last = None
        for k in range(74):
            t = math.radians(-118 + 236 * k / 73)
            crest = top + 40 * noise.noise(V((k * .21, r * .01, 2))) + 16 * noise.noise(V((k * .8, r * .01, 7)))
            here = (at(-math.cos(t) * r, math.sin(t) * r, FAR - 6), at(-math.cos(t) * (r + 60), math.sin(t) * (r + 60), crest))
            if last:
                for tri in ((last[0], here[0], here[1]), (last[0], here[1], last[1])):
                    facing(part, tri, tone(rng, level, .2), -V((here[0].x, here[0].y, 0)).normalized() + UP)
            last = here
    part.finish("far_hills_west")


def last_light(kind):
    """One of the three places that still have light: its building with the windows lit, and
    the ground before it. Its origin in its middle, on the ground of the city; it looks east."""
    part = Part()
    glow = lambda x, y, z, w, h, color="lamp": part.face([(x + .1, y - w / 2, z), (x + .1, y + w / 2, z), (x + .1, y + w / 2, z + h), (x + .1, y - w / 2, z + h)], color, GLOW)
    facing(part, [(-7, -11, 1.5), (15, -13, 1.5), (17, 12, 1.5), (-6, 11, 1.5)], "amber", UP, GLOW)      # over the avenues beside it
    if kind == "hayuelos":                           # wide and low: the mall
        part.box((14, 24, 7), (-4, 0, 3.5), SHADE)
        for k in range(4):
            glow(3, -8.4 + 5.6 * k, 1.2, 4.2, 2.6)
        glow(3, 0, 5.0, 8, 1.2, "yellow_lt")
        facing(part, [(-9, -9, 7.2), (1, -9, 7.2), (1, 9, 7.2), (-9, 9, 7.2)], "lamp", UP, GLOW)
    elif kind == "instituto":                        # a slab of four storeys
        part.box((8, 18, 13), (-3, 0, 6.5), SHADE)
        for k in range(3):
            glow(1, -1.5 + 1.5 * (k % 2), 2.2 + 3.6 * k, 12 - 3 * k, 1.8)
        facing(part, [(-6, -7, 13.2), (0, -7, 13.2), (0, 7, 13.2), (-6, 7, 13.2)], "lamp", UP, GLOW)
    else:                                            # the airport: a long hall, its tower and a row of lights
        part.box((9, 30, 6), (-5, 0, 3), SHADE)
        glow(-.5, 0, 1.2, 26, 2.8)
        part.box((3.2, 3.2, 17), (-6, 11, 8.5), SHADE)
        part.box((5.2, 5.2, 3.2), (-6, 11, 18.4), "lamp", slot=GLOW)
        for k in range(7):
            part.box((1.5, 1.5, 1.5), (12, -27 + 9 * k, 1.2), "lamp", slot=GLOW)
    return part


# == the station ===================================================================================
def station():
    """The upper station: white walls on a foot of stone, a red roof, open to the west where the
    cabin comes in. In its own axes, the floor at 0; x to the east."""
    part, side = Part(), STATION[2]
    tall, thick = 5.6, .30
    west = [(.45, 4.40, 0, 5.1), (5.6, 15.2, 1.02, 3.9)]
    east = [(3.4, 4.6, 0, 2.45), (6.0, 8.6, 1.0, 2.7), (10.0, 14.6, 1.0, 2.7)]
    south = [(1.6, 5.2, 1.0, 2.9), (6.6, 10.2, 1.0, 2.9), (11.4, 14.4, 1.0, 2.9)]
    walls = cem.shell(part, side, side, tall, thick, {0: south, 1: east, 3: west}, WHITE, SHADE, ("stone", .8), ("zocalo_red", 1.0))
    for wall, holes in ((walls[0], south), (walls[1], east[1:]), (walls[3], west[1:])):
        for a, b, lo, hi in holes:
            wall.slab(a - .12, b + .12, lo - .12, lo + .015, "stone_lt", .12, -.34)
            wall.slab(a - .10, b + .10, hi, hi + .22, "bus_red_dk", .08)
            n = max(2, round((b - a) / 1.2))
            for k in range(n + 1):
                u = a + .04 + (b - a - .08) * k / n
                wall.slab(u - .04, u + .04, lo, hi, "bus_red", -.10, -.20)
            wall.slab(a, b, lo + (hi - lo) * .70, lo + (hi - lo) * .70 + .07, "bus_red", -.11, -.19)
    # Pillars and a red beam where the cabin comes in.
    walls[3].slab(.15, 4.7, 5.1, 5.5, "bus_red_dk", .16, -.36)
    for u in (.25, 4.6):
        walls[3].slab(u - .2, u + .2, 0, 5.1, WHITE, .12, -.36)
    roof = Part()
    cem.gable_roof(roof, side, side, tall, 2.3, .95, .16, ("bus_red_dk", "zocalo_red", "tile_b"), under="wood_dk", edge="wood_dk", rows=6)
    cem.gables(roof, side, side, tall, 2.3, thick, WHITE, SHADE)
    part.add(roof, Matrix.Rotation(math.pi / 2, 4, "Z"))
    for k in range(5):                               # steel under the roof
        x = -6.4 + 3.2 * k
        part.box((.16, side - .6, .24), (x, 0, tall - .02), "bus_red_dk")
        part.box((.12, .12, 2.1), (x, 0, tall + 1.1), "bus_red_dk")
    # Over the door, and on the gable that looks down to the city.
    walls[1].slab(2.2, 7.4, 3.05, 3.75, "zocalo_red", .10, 0, .02)
    walls[1].words("MONSERRATE", 4.8, 3.40, .40, WHITE, .11)
    walls[1].slab(9.2, 15.0, 3.05, 3.65, "wall_blue_dk", .08, 0, .02)
    walls[1].words("ESTACIÓN SUPERIOR", 12.1, 3.35, .28, WHITE, .09)
    walls[3].slab(6.0, 14.8, 4.35, 5.15, "zocalo_red", .10, 0, .02)
    walls[3].words("3152 METROS", 10.4, 4.75, .46, WHITE, .11)
    for i, wall in enumerate(walls):
        cem.stains(wall, .6, wall.long - .6, tall - .1, 30 + i, 9, 1.3)
    return part


def foundation():
    """What the platform stands on, and the shaft that the cabin comes into."""
    part, half = Part(), STATION[2] / 2
    ox, oz = STATION[:2]
    x0, x1, z0, z1 = ox - half, ox + half, oz - half, oz + half
    top, deep = -.02, -11.0
    outline = [((x0, BAY[3]), (x0, z1)), ((x0, z1), (x1, z1)), ((BAY[2], z0), (BAY[2], BAY[3])), ((BAY[2], BAY[3]), (x0, BAY[3])), ((x1, z0), (x0, z0))]
    seen = [(-1, 0), (0, 1), (-1, 0), (0, -1), (0, -1)]
    rng = random.Random(8)
    for (a, b), (nx, nz) in zip(outline, seen):
        n = max(1, round(math.dist(a, b) / 2))
        for k in range(n):
            p, q = at(*a).lerp(at(*b), k / n), at(*a).lerp(at(*b), (k + 1) / n)
            for r in range(4):
                lo, hi = deep + (top - deep) * r / 4, deep + (top - deep) * (r + 1) / 4
                facing(part, [p + UP * lo, q + UP * lo, q + UP * hi, p + UP * hi], rng.choice(("stone", "stone_dk", "cobble_c")), (nx, -nz, 0))
    # The inside of the north wall goes on down beside the cabin.
    facing(part, [at(x0, BAY[1], deep), at(BAY[2], BAY[1], deep), at(BAY[2], BAY[1], .02), at(x0, BAY[1], .02)], "stone", (0, -1, 0))
    flat(part, x0, z0, BAY[2], BAY[1], .012, "stone_dk")
    flat(part, x0, BAY[1], BAY[2], BAY[3], -8.4, "stone_dk")
    facing(part, [at(x0, BAY[1], deep), at(x0, BAY[3], deep), at(x0, BAY[3], -8.4), at(x0, BAY[1], -8.4)], "stone_dk", (-1, 0, 0))
    facing(part, [at(x0, z0, deep), at(x0, BAY[1], deep), at(x0, BAY[1], .012), at(x0, z0, .012)], "stone", (-1, 0, 0))
    # Yellow edge of the platform.
    flat(part, x0 + .3, BAY[3], BAY[2], BAY[3] + .34, .012, "yellow_dk")
    flat(part, BAY[2], BAY[1], BAY[2] + .34, BAY[3] + .34, .012, "yellow_dk")
    return part


def machine():
    """The big wheel over the bay with its frame, and the shoe that the cable lies on."""
    part = Part()
    x, y = BAY[2] + 1.75, -DOCK[1]
    rim = [(1.32, -.16), (1.55, -.16), (1.55, -.06), (1.44, 0), (1.55, .06), (1.55, .16), (1.32, .16)]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        for k in range(20):
            p, q = math.tau * k / 20, math.tau * (k + 1) / 20
            c = lambda r, t, h: V((x + r * math.cos(t), y + r * math.sin(t), CABLE + .1 + h))
            mid = (p + q) / 2
            n = V(((b[1] - a[1]) * math.cos(mid), (b[1] - a[1]) * math.sin(mid), a[0] - b[0]))
            facing(part, [c(a[0], p, a[1]), c(a[0], q, a[1]), c(b[0], q, b[1]), c(b[0], p, b[1])], "bus_red", n)
    for k in range(6):
        a = math.tau * k / 6
        bar(part, (x, y, CABLE + .1), (x + 1.36 * math.cos(a), y + 1.36 * math.sin(a), CABLE + .1), .06, "bus_red_dk")
    part.lathe([(.26, -.3), (.26, .3)], 10, (x, y, CABLE + .1), "iron")
    part.lathe([(.12, .3), (.12, .8)], 8, (x, y, CABLE + .1), "steel_dk")
    for s in (-1, 1):
        part.box((4.2, .16, .20), (x - .2, y + s * .5, CABLE + .92), "steel_dk")
    for dx in (-.35, 2.0):
        part.box((.22, 4.4, .24), (x + dx, y + .1, CABLE + .74), "steel_dk")
    # Where the hanging cable turns level.
    for s in (-1, 1):
        part.box((1.8, .10, .22), (-46.9, y + s * .3, CABLE - .16), "steel_dk")
    return part


def cables():
    """Two that carry and two that pull, down to the city."""
    part = Part()
    y, end = -DOCK[1], 312.0
    down = lambda s, z: V((DOCK[0] - s * math.cos(FALL), y + z, CABLE - s * math.sin(FALL)))
    for z, r in ((-.3, .035), (.3, .035), (-1.5, .022), (1.5, .022)):
        path = [V((BAY[2] + 1.75, y + z, CABLE)), *(down(s, z) - UP * (3.2 * 4 * (s / end) * (1 - s / end) if s > 75 else 3.2 * 4 * (s / end) * (1 - 75 / end) * 0) for s in (0, 75, 150, 230, end))]
        for a, b in zip(path, path[1:]):
            bar(part, a, b, r, "ink")
    # The one pylon, half way down.
    p = down(150, 0) - UP * 6
    part.box((3, 3, 46), p - UP * 23, "steel_dk", taper=(.4, .4))
    part.box((1.2, 5.4, .8), p, "steel_dk")
    return part


def cabin():
    """The red cabin with the arm it hangs from. Its origin in the middle of its floor; the
    opening towards the platform, -Y. Its long side goes with the cable, +X uphill."""
    part = Part()
    long, wide, tall = CABIN
    x, y, t = long / 2, wide / 2, .07
    part.box((long + .06, wide + .06, .14), (0, 0, -.075), "bus_red_dk", .02)
    part.face([(-x + .05, -y + .05, .001), (x - .05, -y + .05, .001), (x - .05, y - .05, .001), (-x + .05, y - .05, .001)], "steel_dk")
    for k in range(7):                               # ribs of the floor
        a = -x + .3 + (long - .6) * k / 6
        part.box((.05, wide - .3, .012), (a, 0, .006), "steel")
    belt, head = .98, 2.06

    def panel(p, q, gap=None):
        """A side: red below, windows, a white band above. `gap` is left open."""
        for a, b in ((p, q),) if gap is None else ((p, gap[0]), (gap[1], q)):
            mid, size = [(a[k] + b[k]) / 2 for k in (0, 1)], (abs(b[0] - a[0]) + t, abs(b[1] - a[1]) + t)
            part.box((*size, belt), (*mid, belt / 2), "bus_red")
            part.box((size[0] + .02, size[1] + .02, .10), (*mid, belt - .16), WHITE)
            part.box((*size, tall - head), (*mid, (tall + head) / 2), "bus_red")
            n = max(1, round(max(size) / 1.1))
            for k in range(n + 1):
                c = [a[m] + (b[m] - a[m]) * k / n for m in (0, 1)]
                part.box((t + .03, t + .03, head - belt), (*c, (belt + head) / 2), "bus_red_dk")
            nx, ny = (b[1] - a[1]), -(b[0] - a[0])
            glass = [(*a, belt), (*b, belt), (*b, head), (*a, head)]
            facing(part, glass, "glass_lt", (nx, ny, 0), GLASS)
            facing(part, glass, "glass_lt", (-nx, -ny, 0), GLASS)
        if gap:
            part.box((gap[1][0] - gap[0][0], t, tall - head), (0, p[1], (tall + head) / 2), "bus_red")
    panel((-x, y), (x, y))
    panel((x, y), (x, -y))
    panel((-x, -y), (-x, y))
    panel((-x, -y), (x, -y), ((-.55, -y), (.55, -y)))
    part.box((long + .16, wide + .16, .12), (0, 0, tall + .05), "bus_red_dk", .04)
    part.box((long - .5, wide - .5, .14), (0, 0, tall + .17), SHADE, .05)
    part.face([(-x, y, tall - .012), (x, y, tall - .012), (x, -y, tall - .012), (-x, -y, tall - .012)], SHADE)
    # Rails to hold on to, a bench at the back, the lever at the lower end.
    for s in (-.55, .55):
        bar(part, (-x + .2, s, tall - .30), (x - .2, s, tall - .30), .018, "chrome")
    part.box((long - 1.0, .34, .06), (0, y - .24, .46), "wood_lt", .01)
    for k in (-1, 0, 1):
        part.box((.06, .28, .44), (k * 1.3, y - .22, .22), "iron_lt")
    part.box((.34, .30, 1.02), (-x + .26, -y + .36, .51), "steel_dk", .02)
    part.box((.38, .34, .05), (-x + .26, -y + .36, 1.04), "steel", .01)
    bar(part, (-x + .26, -y + .36, 1.05), (-x + .38, -y + .36, 1.34), .018, "chrome")
    part.lathe([(0, -.045), (.045, 0), (0, .045)], 7, (-x + .39, -y + .36, 1.36), "bus_red")
    for k, color in enumerate(("cart_green", "bus_red_lt", "yellow")):
        part.lathe([(.022, 0), (.018, .018)], 7, (-x + .17 + .08 * k, -y + .26, 1.064), color)
    # The arm, bent so that it clears the roof, and the carriage with its wheels.
    for s in (-1, 1):
        bar(part, (s * .9, 0, tall + .2), (s * .28, 0, CABLE - .35), .07, "steel_dk")
    part.box((.9, .16, .16), (0, 0, CABLE - .32), "steel_dk", .02)
    part.box((2.4, .12, .24), (0, 0, CABLE - .10), "iron_lt", .03)
    for k in range(4):
        for s in (-1, 1):
            part.lathe([(.15, -.04), (.15, .04)], 9, (-.95 + .63 * k, s * .3, CABLE + .12), "iron", axis="Y")
            part.box((.05, .30, .05), (-.95 + .63 * k, s * .16, CABLE + .10), "iron_lt")
    return part


def cabin_leaf(side):
    """One of its two doors, which slides outside of the wall. Origin at its middle, below."""
    part, wide, tall = Part(), .56, 2.05
    part.box((wide, .035, .96), (0, 0, .49), "bus_red_dk")
    part.box((wide, .040, .10), (0, 0, .82), WHITE)
    for x in (-wide / 2 + .035, wide / 2 - .035):
        part.box((.07, .035, tall - .97), (x, 0, .97 + (tall - .97) / 2), "bus_red_dk")
    part.box((wide, .035, .09), (0, 0, tall - .045), "bus_red_dk")
    glass = [(-wide / 2, 0, .97), (wide / 2, 0, .97), (wide / 2, 0, tall - .09), (-wide / 2, 0, tall - .09)]
    part.face(glass, "glass_lt", GLASS)
    part.face(glass[::-1], "glass_lt", GLASS)
    part.box((.03, .09, .34), (-side * (wide / 2 - .05), 0, 1.15), "chrome", .01)
    return part


def sheet(part, lines, frame, wide=.6, size=.05, color="paper", tilt=0.0):
    """A sheet by hand on a wall: `frame` is a wall's frame of the kit, x along it and y up."""
    slip = cem.sheet(Part(), lines, (0, -.004, 0), wide, size, color, tilt=tilt)
    part.add(slip, frame @ Matrix.Rotation(math.radians(-90), 4, "X"))


def bench(long=1.8):
    part = Part()
    for k in range(3):
        part.box((long, .11, .045), (0, -.14 + .14 * k, .45), "wood_lt", .01)
    for k in range(2):
        part.box((long, .035, .11), (0, .22 + .02 * k, .62 + .16 * k), "wood_lt", .01)
    for x in (-long / 2 + .2, long / 2 - .2):
        part.box((.06, .40, .43), (x, 0, .215), "iron_green")
        part.box((.06, .06, .50), (x, .20, .60), "iron_green")
    return part


def desk():
    """Where trips were written down: the desk, a chair, a till, the book on it."""
    part = Part()
    part.box((1.9, .74, .05), (0, 0, .765), "wood", .01)
    part.box((1.84, .04, .66), (0, -.30, .41), "wood_dk")
    for s in (-1, 1):
        part.box((.05, .66, .74), (s * .90, 0, .37), "wood_dk")
    part.box((.40, .56, .52), (.62, .02, .48), "wood", .01)
    for k in range(3):
        part.box((.34, .02, .13), (.62, .31, .30 + .17 * k), "wood_lt", .01)
        part.box((.10, .03, .02), (.62, .33, .30 + .17 * k), "chrome")
    cem.ledger(part, (-.25, -.05, .79), 0)
    part.box((.05, .05, .40), (-.25, .95, .22), "iron")                # stool
    part.lathe([(.20, .43), (.21, .48), (.19, .50)], 9, (-.25, .95, 0), "zocalo_red")
    part.box((.34, .34, .03), (-.25, .95, .015), "iron")
    part.lathe([(.045, 0), (.045, .10)], 8, (.52, -.12, .79), "wall_blue")
    for k in range(3):
        bar(part, (.52, -.12, .82), (.50 + .03 * k, -.14 + .02 * k, .97), .006, ("yellow_dk", "ink", "bus_red")[k])
    return part


def turnstile():
    part = Part()
    part.box((.30, 1.1, .96), (0, 0, .48), "steel_dk", .03)
    part.box((.34, 1.14, .05), (0, 0, .985), "steel", .01)
    part.lathe([(.09, 0), (.09, .10)], 8, (.15, 0, .80), "iron", axis="X")
    for k in range(3):
        a = math.tau * k / 3 + .35
        bar(part, (.24, 0, .80), (.24 + .16 * abs(math.cos(a)), .20 * math.sin(a), .80 - .20 * abs(math.sin(a + 1))), .018, "chrome")
    return part


def station_things():
    """Signs, a board with the timetable, what the last ones left behind. In the station's axes."""
    part, half = Part(), STATION[2] / 2 - .30
    # North wall, seen from the platform.
    wall = Wall(part, (0, half), (half, half))
    wall.slab(.2, 3.4, 1.15, 2.75, "wood_dk", .04)
    wall.panel(.28, 3.32, 1.23, 2.67, "zocalo_green", .045)
    wall.words("HORARIO", 1.8, 2.44, .22, "canvas", .05)
    for k, line in enumerate(("LUNES A SÁBADO  6 - 24", "DOMINGO  5 - 18", "ÚLTIMO VIAJE")):
        wall.words(line, 1.8, 2.13 - .24 * k, .11, "canvas", .05, 1.1)
    wall.words("NO HAY", 1.8, 1.36, .17, "bus_red_lt", .052, 1.5)
    wall.slab(4.3, 7.0, 1.0, 2.8, "wood", .05)       # a map of the hill, painted
    wall.panel(4.38, 6.92, 1.08, 2.72, "wall_blue", .055)
    cem.shape(wall, [(4.38, 1.08), (6.92, 1.08), (6.92, 1.7), (6.2, 2.15), (5.65, 2.5), (5.1, 2.0), (4.38, 1.5)], "hill_a", .06)
    cem.stripe(wall, (4.6, 1.2), (5.6, 2.45), .03, "bus_red", .066)
    wall.slab(5.55, 5.80, 2.46, 2.62, WHITE, .07)
    # A clock that stopped, and the names of those who went down on foot.
    wall = Wall(part, (half, half), (half, -half))
    part.lathe([(.34, 0), (.34, .05)], 18, wall.at(12.9, 3.2), "iron", axis="X", turn=Z(180))
    centre = wall.at(12.9, 3.2, .055)
    ring = [centre + UP * .29 * math.sin(math.tau * k / 16) + wall.u * .29 * math.cos(math.tau * k / 16) for k in range(16)]
    facing(part, ring, "paper", wall.n)
    for a, r in ((2.0, .17), (4.3, .24)):
        cem.stripe(wall, (12.9, 3.2), (12.9 + r * math.cos(a), 3.2 + r * math.sin(a)), .025, "ink", .062)
    sheet(part, ("NO HAY MÁS VIAJES.", "BAJEN A PIE, DE DÍA"), frame_of(wall, 9.9, 1.75), 1.0, .07, "card", -2)
    sheet(part, ("MARTA: LA ESPERAMOS", "EN LA IGLESIA"), frame_of(wall, 9.7, 1.32), .8, .055, "paper", 3)
    # Luggage in a heap, a wheelchair of nobody, crates of the kitchens.
    rng = random.Random(3)
    for k, (x, y, w, d, h, color) in enumerate(((5.9, -6.6, .70, .30, .50, "zocalo_blue"), (6.5, -6.1, .32, .62, .46, "wool_red"), (6.0, -5.7, .56, .26, .38, "wood"), (6.7, -6.8, .40, .52, .66, "bag"))):
        part.box((w, d, h), (x, y, h / 2), color, .04, turn=Z(rng.uniform(-14, 14)))
        part.box((.16, .04, .05), (x, y, h + .03), "iron")
    for x, y, z in ((-6.9, -6.9, 0), (-6.9, -6.2, 0), (-6.85, -6.6, .34)):
        part.box((.60, .44, .32), (x, y, z + .17), "plank", .01, turn=Z(rng.uniform(-8, 8)))
        for s in (-1, 1):
            part.box((.61, .02, .05), (x, y + s * .22, z + .25), "plank_dk", turn=Z(0))
    return part


# == the sanctuary =================================================================================
WALL, CREST = 9.0, 4.2                               # to the eaves, and from there to the ridge
DOOR = (NAVE_W / 2 - 1.35, NAVE_W / 2 + 1.35, 0, 3.0)
THICK = .5
SIDE_WINDOWS = [(3.6 + 5.0 * k, 4.9 + 5.0 * k, 5.4, 7.9) for k in range(6)]


def church():
    """White, with a red roof: a tall front with its steps of a gable, a round window over
    the door, low chapels along its sides. In its own axes the front looks to -Y; the floor
    lies FLOOR over the atrium."""
    part = Part()
    w, d = NAVE_W, NAVE_D
    rose = (w / 2 - .95, w / 2 + .95, 6.0, 7.9)
    choir = [(w / 2 - 4.6, w / 2 - 3.7, 5.6, 7.6), (w / 2 + 3.7, w / 2 + 4.6, 5.6, 7.6)]
    other = [(d - b, d - a, lo, hi) for a, b, lo, hi in SIDE_WINDOWS]
    walls = cem.shell(part, w, d, WALL, THICK, {0: [DOOR, rose, *choir], 1: SIDE_WINDOWS, 3: other}, WHITE, SHADE, ("stone", .7), ("wood_dk", 1.2), FLOOR)
    # The foot of the walls, down to the atrium.
    for wall in walls:
        wall.slab(-.10, wall.long + .10, -FLOOR - .15, .02, "stone_dk", .10, -.2)
    cem.floor(part, -w / 2 + THICK, -d / 2, w / 2 - THICK, d / 2 - THICK, FLOOR, 1.0, ("stone_lt", "slab_b"))
    front = walls[0]
    for a, b, lo, hi in (rose,):                     # the round window
        c, m, r = (a + b) / 2, (lo + hi) / 2, (b - a) / 2
        for s, color, n, out in ((1, WHITE, front.n, 0), (1, SHADE, -front.n, -THICK)):
            for k in range(24):
                p, q = math.tau * k / 24, math.tau * (k + 1) / 24
                edge = lambda t: (max(-1, min(1, math.cos(t) * 1.4143)) * r, max(-1, min(1, math.sin(t) * 1.4143)) * r)
                (ax, ay), (bx, by) = edge(p), edge(q)
                facing(part, [front.at(c + ax, m + ay, out), front.at(c + bx, m + by, out), front.at(c + r * .96 * math.cos(q), m + r * .96 * math.sin(q), out), front.at(c + r * .96 * math.cos(p), m + r * .96 * math.sin(p), out)], color, n)
        for k in range(24):
            p, q = math.tau * k / 24, math.tau * (k + 1) / 24
            far = lambda t, r, out: front.at(c + r * math.cos(t), m + r * math.sin(t), out)
            facing(part, [far(p, r * .96, .10), far(q, r * .96, .10), far(q, r * 1.22, .10), far(p, r * 1.22, .10)], "stone_lt", front.n)
            facing(part, [far(p, r * 1.22, .10), far(q, r * 1.22, .10), far(q, r * 1.22, 0), far(p, r * 1.22, 0)], "stone_lt", far((p + q) / 2, 1, 0) - far(0, 0, 0))
            facing(part, [far(p, r * .96, .10), far(q, r * .96, .10), far(q, r * .96, -THICK), far(p, r * .96, -THICK)], SHADE, far(0, 0, 0) - far((p + q) / 2, 1, 0))
        for k in range(4):
            t = math.pi * k / 4
            bar(part, far(t, r * .97, -.25), far(t + math.pi, r * .97, -.25), .035, "stone_lt")
    for a, b, lo, hi in choir:
        rounded(front, a, b, hi - .45, hi, THICK, WHITE, SHADE)
        arch_trim(front, a, b, lo, hi - .45, hi, .16, "stone_lt")
        front.slab(a - .24, b + .24, lo - .16, lo, "stone_lt", .14)
    for i, holes in ((1, SIDE_WINDOWS), (3, other)):
        for a, b, lo, hi in holes:
            rounded(walls[i], a, b, hi - .65, hi, THICK, WHITE, SHADE)
            walls[i].slab(a - .14, b + .14, lo - .14, lo, "stone_lt", .10)
    # The door: a fixed arch of wood over the two leaves, pillars and a cornice round it.
    a, b, _, top = DOOR
    c = (a + b) / 2
    for k in range(10):
        p, q = math.pi * k / 10, math.pi * (k + 1) / 10
        r = (b - a) / 2
        facing(part, [front.at(c, top, .05), front.at(c + r * math.cos(p), top + r * math.sin(p), .05), front.at(c + r * math.cos(q), top + r * math.sin(q), .05)], "wood" if k % 2 else "wood_dk", front.n)
    arch_trim(front, a, b, 0, top, top + 1.35, .34, "stone_lt", .20, 6)
    for s in (-1, 1):
        u = c + s * 2.15
        front.slab(u - .24, u + .24, 0, 4.95, WHITE, .26)
        front.slab(u - .32, u + .32, 0, .8, "stone_lt", .34)
        front.slab(u - .32, u + .32, 4.75, 4.98, "stone_lt", .34)
    front.slab(c - 2.75, c + 2.75, 4.98, 5.24, "stone_lt", .44, 0, .04)
    front.slab(c - .16, c + .16, 4.30, 4.74, "stone_lt", .30, 0, .03)
    # Pillars at its corners and a cornice under the gable.
    for u in (.36, w - .36):
        front.slab(u - .42, u + .42, 0, WALL + .2, WHITE, .22)
        front.slab(u - .50, u + .50, 0, .9, "stone_lt", .30)
    front.slab(-.12, w + .12, WALL - .22, WALL + .10, "stone_lt", .34, 0, .05)
    outline = [(-7.0, 8.85), (7.0, 8.85), (7.0, 10.4), (5.5, 10.7), (4.9, 12.0), (3.3, 12.5), (2.5, 14.0), (1.1, 14.5), (0, 15.3), (-1.1, 14.5), (-2.5, 14.0), (-3.3, 12.5), (-4.9, 12.0), (-5.5, 10.7), (-7.0, 10.4)]
    y0 = -d / 2
    ring = [V((x, 0, z + FLOOR)) for x, z in outline]
    facing(part, [p + V((0, y0, 0)) for p in ring], WHITE, (0, -1, 0))
    facing(part, [p + V((0, y0 + .55, 0)) for p in ring], SHADE, (0, 1, 0))
    for p, q in zip(ring[2:], ring[3:]):             # its edge, under a band of stone
        n = V((q.z - p.z, 0, p.x - q.x))
        for lo, hi, y1, y2, color in ((0, .20, y0 - .14, y0 + .68, "stone_lt"),):
            o = n.normalized() * hi
            facing(part, [p + V((0, y1, 0)) + o, q + V((0, y1, 0)) + o, q + V((0, y2, 0)) + o, p + V((0, y2, 0)) + o], color, n)
            facing(part, [p + V((0, y1, 0)), q + V((0, y1, 0)), q + V((0, y1, 0)) + o, p + V((0, y1, 0)) + o], color, (0, -1, 0))
            facing(part, [p + V((0, y2, 0)), q + V((0, y2, 0)), q + V((0, y2, 0)) + o, p + V((0, y2, 0)) + o], color, (0, 1, 0))
            facing(part, [p + V((0, y1, 0)), q + V((0, y1, 0)), q + V((0, y0, 0)), p + V((0, y0, 0))], color, -n)
    for x in (-7.0, 7.0):
        facing(part, [(x, y0, 8.85 + FLOOR), (x, y0 + .55, 8.85 + FLOOR), (x, y0 + .55, 10.4 + FLOOR), (x, y0, 10.4 + FLOOR)], WHITE, (x, 0, 0))
        part.box((.9, .9, .22), (x * .95, y0 + .26, 10.72 + FLOOR), "stone_lt", .03)
        part.lathe([(.30, 0), (.36, .45), (.12, 1.2), (.05, 1.6)], 8, (x * .95, y0 + .26, 10.82 + FLOOR), WHITE)
    cem.cross(part, (0, y0 + .26, 15.45 + FLOOR), 1.9, 1.15, .16, "iron")
    front.slab(c - .8, c + .8, 10.4, 12.2, SHADE, .06, 0, .02)       # a plain shield
    front.slab(c - .07, c + .07, 10.65, 11.95, "stone_lt", .11)
    front.slab(c - .42, c + .42, 11.40, 11.54, "stone_lt", .11)
    # The roof and what holds it.
    back = Part()
    cem.gable_roof(back, w, d - .55, WALL + FLOOR, CREST, .55, .16, ("tile_a", "tile_b", "tile_c"), rows=6)
    part.add(back, Matrix.Translation((0, .28 + .5, 0)))
    x, y, z = w / 2, d / 2, WALL + FLOOR
    facing(part, [(-x, y, z), (x, y, z), (0, y, z + CREST)], WHITE, (0, 1, 0))
    facing(part, [(-x, y - THICK, z - .06), (x, y - THICK, z - .06), (0, y - THICK, z + CREST + .04)], SHADE, (0, -1, 0))
    for k in range(7):
        yy = -d / 2 + 2.6 + 4.4 * k
        part.box((w - THICK * 2, .22, .28), (0, yy, z - .05), "wood_dk")
        part.box((.20, .20, CREST - .2), (0, yy, z + CREST / 2), "wood_dk")
        for s in (-1, 1):
            bar(part, (s * 3.3, yy, z + .05), (0, yy, z + 1.9), .08, "wood_dk")
    # Low chapels along the sides, with a roof that leans on the nave.
    for s, y0, y1 in ((-1, -8.0, 12.0), (1, -10.4, 12.0)):
        x0, x1 = s * w / 2, s * (w / 2 + 3.5)
        low, high = 4.0, 5.1
        for p, q, n in (((x1, y0), (x1, y1), (s, 0)), ((x0, y0), (x1, y0), (0, -1)), ((x0, y1), (x1, y1), (0, 1))):
            ends = [high if a == x0 else low for a in (p[0], q[0])]
            facing(part, [(*p, 0), (*q, 0), (*q, ends[1]), (*p, ends[0])], WHITE, (*n, 0))
            side = Wall(part, p, q) if V((q[1] - p[1], p[0] - q[0], 0)).dot(V((*n, 0))) > 0 else Wall(part, q, p)
            side.panel(0, side.long, 0, .75, "stone", .02)
            for k in range(max(1, round(side.long / 3.4))) if n[0] else ():
                u = side.long * (k + .5) / round(side.long / 3.4)
                side.panel(u - .42, u + .42, 1.5, 2.9, "inside", .012)
                arch_trim(side, u - .42, u + .42, 1.5, 2.75, 3.15, .14, "stone_lt", .07, 4)
                cem.shape(side, [(u - .42, 2.9), (u + .42, 2.9), (u + .28, 3.08), (u, 3.15), (u - .28, 3.08)], "inside", .012)
                side.slab(u - .02, u + .02, 1.5, 3.1, "iron", .04)
        rows = 3
        for r in range(rows):
            for k in range(10):
                p = lambda i, j: V((x0 + (x1 + s * .4 - x0) * i / rows, y0 - .3 + (y1 - y0 + .6) * j / 10, high + .14 - (high - low + .12) * i / rows))
                facing(part, [p(r, k), p(r + 1, k), p(r + 1, k + 1), p(r, k + 1)], ("tile_a", "tile_b", "tile_a", "tile_c")[(r * 3 + k) % 4], UP)
        edge = x1 + s * .4
        facing(part, [(edge, y0 - .3, low - .12), (edge, y1 + .3, low - .12), (edge, y1 + .3, low + .02), (edge, y0 - .3, low + .02)], "wood_dk", (s, 0, 0))
        facing(part, [(edge, y0 - .3, low - .12), (edge, y1 + .3, low - .12), (x1, y1 + .3, low), (x1, y0 - .3, low)], "wood_dk", -UP)
    for i in (0, 1, 3):
        cem.stains(walls[i], .8, walls[i].long - .8, WALL - .25, 40 + i, 14, 1.8)
    return part


def church_steps():
    """Two low steps before the door: one walks on them."""
    part = Part()
    part.box((5.0, 1.2, FLOOR / 2), (0, -NAVE_D / 2 - .30, FLOOR / 4), "stone_lt", .02)
    part.box((4.2, .52, FLOOR / 2), (0, -NAVE_D / 2 - .265, FLOOR * .75), "slab_c", .02)
    part.box((NAVE_W / 2, 5.0, .15), (0, 12.1, FLOOR + .075), "stone_lt", .02)
    return part


def panes():
    """Glass of the nave: old, yellowish, and in the round window some of every colour."""
    part, w, d, rng = Part(), NAVE_W, NAVE_D, random.Random(2)
    for a, b, holes in (((w / 2, -d / 2), (w / 2, d / 2), SIDE_WINDOWS), ((-w / 2, d / 2), (-w / 2, -d / 2), [(d - b, d - a, lo, hi) for a, b, lo, hi in SIDE_WINDOWS])):
        wall = Wall(part, a, b, FLOOR)
        for u0, u1, lo, hi in holes:
            for i in range(2):
                for j in range(3):
                    if rng.random() < .12:
                        continue
                    p, q, r, s = u0 + (u1 - u0) * i / 2, u0 + (u1 - u0) * (i + 1) / 2, lo + (hi - lo) * j / 3, lo + (hi - lo) * (j + 1) / 3
                    for n in (wall.n, -wall.n):
                        facing(part, [wall.at(p, r, -.25), wall.at(q, r, -.25), wall.at(q, s, -.25), wall.at(p, s, -.25)], rng.choice(("yellow_lt", "glass_lt", "canvas", "amber", "wall_blue")), n, GLASS)
    wall = Wall(part, (-w / 2, -d / 2), (w / 2, -d / 2), FLOOR)
    c, m, r = w / 2, 6.95, .91
    for k in range(8):
        a, b = math.tau * k / 8, math.tau * (k + 1) / 8
        for n in (wall.n, -wall.n):
            facing(part, [wall.at(c, m, -.27), wall.at(c + r * math.cos(a), m + r * math.sin(a), -.27), wall.at(c + r * math.cos(b), m + r * math.sin(b), -.27)], ("wall_blue", "yellow", "bus_red", "cart_green")[k % 4], n, GLASS)
    return part


def church_leaf(side):
    """A leaf of the great door, its hinge at the origin, lying along +X or, with -1, -X."""
    part, wide, tall = Part(), 1.33, 2.96
    c = side * wide / 2
    part.box((wide - .02, .08, tall - .02), (c, 0, tall / 2), "wood", .01)
    for i in range(2):
        for j in range(4):
            part.box((.48, .12, .56), (side * (.36 + .60 * i), 0, .48 + .68 * j), "wood_dk", .03)
    for z in (.16, 1.52, 2.80):
        part.box((wide - .04, .11, .06), (c, 0, z), "iron")
    part.lathe([(.07, -.09), (.07, .09)], 9, (side * (wide - .13), 0, 1.15), "bronze", axis="Y")
    return part


def tower():
    """The bell tower beside the front: hollow from the ground to the bell. In its own axes,
    its open arch towards -Y."""
    part, w, tall = Part(), TOWER_W, 17.2
    way, slit = (w / 2 - .95, w / 2 + .95, 0, 3.1), (w / 2 - .30, w / 2 + .30, 6.2, 8.4)
    bell = (w / 2 - 1.15, w / 2 + 1.15, 12.0, 15.6)
    holes = {0: [way, slit, bell], 1: [slit, bell], 2: [bell], 3: [bell]}
    walls = cem.shell(part, w, w, tall, .45, holes, WHITE, SHADE, ("stone", .7), ("stone", 1.0))
    for i, wall in enumerate(walls):
        for hole in holes[i]:
            a, b, lo, hi = hole
            spring = hi - (b - a) / 2 * (1.0 if hole != bell else 1.1)
            rounded(wall, a, b, spring, hi, .45, WHITE, SHADE)
            arch_trim(wall, a, b, lo, spring, hi, .20, "stone_lt", .09)
            if lo > 1:
                wall.slab(a - .28, b + .28, lo - .20, lo, "stone_lt", .18)
        for u in (.30, w - .30):
            wall.slab(u - .34, u + .34, 0, tall, WHITE, .14)
            wall.slab(u - .40, u + .40, 0, .9, "stone_lt", .20)
        for v, out in ((4.9, .22), (10.6, .30), (tall - .30, .42)):
            wall.slab(-out, w + out, v, v + .30, "stone_lt", out, 0, .04)
        cem.stains(wall, .5, w - .5, 10.5, 60 + i, 6, 2.2)
        cem.stains(wall, .5, w - .5, tall - .35, 70 + i, 4, .9)
    cem.lid(part, w, w, tall, "stone_lt", SHADE, .30, .22)
    top = tall + .22
    part.box((3.9, 3.9, 1.5), (0, 0, top + .75), WHITE)
    part.box((4.3, 4.3, .22), (0, 0, top + 1.6), "stone_lt", .04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            part.box((.5, .5, .9), (sx * 2.35, sy * 2.35, top + .45), WHITE)
            part.lathe([(.32, 0), (.10, .8), (.03, 1.2)], 6, (sx * 2.35, sy * 2.35, top + .9), "stone_lt")
    part.lathe([(2.45, 0), (1.55, 1.9), (.62, 4.4), (.08, 6.4)], 8, (0, 0, top + 1.7), "tile_a", colors=["tile_a", "tile_b", "tile_a"])
    part.lathe([(.20, -.2), (.22, .1), (.05, .35)], 8, (0, 0, top + 8.1), "bronze")
    cem.cross(part, (0, 0, top + 8.3), 1.7, 1.0, .13, "iron")
    cem.floor(part, -w / 2 + .45, -w / 2, w / 2 - .45, w / 2 - .45, .012, .72, ("stone_lt", "slab_b"))
    # The beams that carry the bell, and a wooden bench of the ringer.
    for s in (-1, 1):
        part.box((w - .5, .24, .28), (0, s * 1.05, BELL - .30), "wood_dk")
    return part


BELL = 13.55                                         # its axle over the floor of the tower
ROPE = (.62, 0)                                      # where the rope hangs, in the tower's axes


def bell():
    """The bell with its yoke. The origin is on the axle, which goes along Y."""
    part = Part()
    part.lathe([(.80, -1.62), (.78, -1.50), (.60, -1.20), (.47, -.80), (.42, -.45), (.30, -.24), (.10, -.18)], 14, (0, 0, 0), "bronze", colors=["bronze_dk", "bronze", "bronze", "bronze", "bronze", "bronze_dk"], caps=(False, True))
    inner = [(.74, -1.615), (.54, -1.20), (.41, -.80), (.34, -.42), (.02, -.30)]
    n = 14
    for (r, a), (q, b) in zip(inner, inner[1:]):     # what one sees from the rope
        for k in range(n):
            s, t = math.tau * (k + .5) / n, math.tau * (k + 1.5) / n
            facing(part, [(r * math.cos(s), r * math.sin(s), a), (r * math.cos(t), r * math.sin(t), a), (q * math.cos(t), q * math.sin(t), b), (q * math.cos(s), q * math.sin(s), b)], "bronze_dk", (-math.cos((s + t) / 2), -math.sin((s + t) / 2), -.4))
    for k in range(n):
        s, t = math.tau * (k + .5) / n, math.tau * (k + 1.5) / n
        facing(part, [(.74 * math.cos(s), .74 * math.sin(s), -1.615), (.80 * math.cos(s), .80 * math.sin(s), -1.62), (.80 * math.cos(t), .80 * math.sin(t), -1.62), (.74 * math.cos(t), .74 * math.sin(t), -1.615)], "bronze", -UP)
    bar(part, (0, 0, -.35), (0, 0, -1.45), .035, "iron")
    part.lathe([(.02, -.13), (.12, -.05), (.12, .05), (.02, .12)], 8, (0, 0, -1.52), "iron")
    part.box((.34, 1.5, .34), (0, 0, .02), "wood_dk", .04)
    bar(part, (0, -1.15, 0), (0, 1.15, 0), .05, "iron")
    bar(part, (0, .5, .05), (ROPE[0], .5, .10), .035, "iron")
    return part


def rope():
    """From the bell to where a hand gets hold of it. In the tower's axes."""
    part = Part()
    x, y = ROPE
    path = [(x, y + .5, BELL + .06), (x, y + .30, BELL - 5), (x, y + .08, 5.0), (x, y, 1.15)]
    for a, b in zip(path, path[1:]):
        bar(part, a, b, .018, "cover")
    part.lathe([(.02, 1.02), (.06, 1.08), (.05, 1.16), (.02, 1.24)], 7, (x, y, 0), "cover_dk")
    for k in range(4):
        part.lathe([(.034, 0), (.034, .05)], 6, (x, y, 1.32 + .24 * k), "bus_red", caps=(False, False))
    return part


def altar():
    """The altar, the wooden wall behind it with its niche, and in it what everybody came to
    see, under a purple cloth. In the church's axes over its floor."""
    part, rng = Part(), random.Random(4)
    y, up = 15.0, .15
    part.box((7.6, .5, 6.6), (0, y + .05, 3.3), "wood", .04)
    for s in (-1, 1):
        for x in (1.75, 3.35):
            cem.column(part, s * x, y - .42, 4.6, .20, "yellow_dk", 8, up)
        part.box((1.15, .12, 2.5), (s * 2.55, y - .25, 2.6), "zocalo_red", .03)
    part.box((8.0, .95, .34), (0, y - .20, 4.95), "yellow_dk", .05)
    part.prism([(-3.0, 0), (3.0, 0), (2.1, .9), (.8, 1.35), (0, 1.9), (-.8, 1.35), (-2.1, .9)], .30, kit.frame((0, y - .1, 5.12), (1, 0, 0), UP), "wood_lt")
    cem.cross(part, (0, y - .50, 5.3), 1.1, .65, .10, "yellow_dk")
    part.box((2.7, .10, 3.0), (0, y - .24, 2.9), "wood_dk", .02)
    # A shelf, and the figure lying on it: only folds of cloth show.
    part.box((2.9, .95, 1.42), (0, y - .55, up + .71), "stone_lt", .03)
    part.box((3.1, 1.10, .10), (0, y - .55, up + 1.46), WHITE, .02)
    rows = []
    for k in range(9):
        t = k / 8
        x = -1.18 + 2.36 * t
        tall = .16 + .66 * math.exp(-((t - .74) / .13) ** 2) + .40 * math.exp(-((t - .42) / .22) ** 2)
        deep = .42 + .06 * math.sin(k * 2.1)
        rows.append([V((x, y - .58 + a * deep, up + 1.51 + h * tall)) for a, h in ((-1.02, 0), (-.92, .30), (-.55, .82), (0, 1.0), (.6, .8), (.95, 0))])
    tones = ("purple_dk", "purple", "purple_lt", "purple", "purple_dk")
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(5):
            facing(part, [a[j], b[j], b[j + 1], a[j + 1]], tones[(j + i % 2) % 5], (a[j] + b[j + 1]) / 2 - V((a[2].x, y - .58, up + 1.2)))
    for end, m in ((rows[0], -1), (rows[-1], 1)):
        facing(part, end, "purple_dk", (m, 0, 0))
    for k in range(9):                               # the cloth hangs over the edge
        x0, x1 = -1.2 + 2.4 * k / 9, -1.2 + 2.4 * (k + 1) / 9
        facing(part, [(x0, y - 1.115 - .03 * (k % 2), up + 1.10 + .10 * (k % 3)), (x1, y - 1.115 - .03 * ((k + 1) % 2), up + 1.10 + .10 * ((k + 1) % 3)), (x1, y - 1.105, up + 1.53), (x0, y - 1.105, up + 1.53)], tones[k % 5], (0, -1, 0))
        facing(part, [(x0, y - 1.105, up + 1.53), (x1, y - 1.105, up + 1.53), (x1, y - .98, up + 1.53), (x0, y - .98, up + 1.53)], tones[k % 5], UP)
    # The table before it.
    part.box((2.4, .85, .86), (0, 11.6, up + .43), WHITE, .03)
    part.box((2.7, 1.05, .09), (0, 11.6, up + .905), "stone_lt", .02)
    part.box((1.2, 1.07, .02), (0, 11.6, up + .96), "canvas")
    part.box((1.2, .02, .55), (0, 11.06, up + .70), "purple")
    for s in (-1, 1):
        for k in range(3):
            cem.candle(part, (s * (.72 + .18 * k), 11.55 + .10 * k, up + .95), .05 + .05 * k, .03, False)
        cem.vase(part, (s * 2.55, 11.9, up), 7 + s, True, "clay", .34)
        part.box((.7, .5, 1.0), (s * 4.9, 14.6, .5), "wood", .02)
        cem.vase(part, (s * 4.9, 14.6, 1.0), 12 + s, s > 0, "steel", .30)
    return part


def left_in_church():
    """Those who waited here: blankets by families, bottles, a stove, a line of clothes, stubs
    of candles, small shoes in a row. In the church's axes over its floor."""
    part, rng = Part(), random.Random(11)
    beds = [(-5.3, -11.2, "wall_blue_dk", 4), (-5.2, -9.0, "wool_red", -6), (5.3, -10.6, "zocalo_green", 3), (5.2, -8.4, "wool_blue", -4), (-5.4, -4.8, "purple_lt", 5), (5.4, -2.0, "wool_red", 2), (-5.3, 1.6, "adobe", -3), (5.3, 4.2, "wall_ochre_dk", 4), (-5.2, 6.0, "wall_blue", 6)]
    for k, (x, y, color, turn) in enumerate(beds):
        cem.blanket(part, (x, y, FLOOR), (.86, 1.8, .09), color, 20 + k, turn)
        cem.blanket(part, (x + .02, y + .62, FLOOR + .09), (.52, .32, .12), rng.choice(("canvas", "paper", "curtain")), 40 + k, turn)
        if k % 2:
            cem.blanket(part, (x, y - .35, FLOOR + .09), (.84, .8, .07), rng.choice(("wool_lt", "cover", "wool")), 60 + k, turn + 5)
        s = 1 if x > 0 else -1
        for m in range(rng.randint(1, 3)):
            cem.bottle(part, (x - s * (.62 + .1 * m), y + .5 - .28 * m, FLOOR), rng.choice(("glass_lt", "clay", "cart_green")), .26)
        if k % 3 == 0:                               # a rucksack
            part.box((.36, .26, .46), (x - s * .1, y - 1.15, FLOOR + .23), rng.choice(("zocalo_blue", "zocalo_red", "iron_green")), .07, turn=Z(rng.uniform(-30, 30)))
    for k in range(5):                               # shoes: a big pair, a small one
        s = 1 if k < 2 else .68
        part.box((.09 * s, .25 * s, .08 * s), (4.55 + .13 * k, -9.55, FLOOR + .04 * s), "wood_dk" if k < 2 else "bus_red", .02)
    part.lathe([(.16, 0), (.16, .10), (.10, .12)], 9, (-4.35, -10.2, FLOOR), "steel_dk")       # a stove and its pot
    part.lathe([(.15, .12), (.17, .30), (.18, .31)], 10, (-4.35, -10.2, FLOOR), "steel", caps=(True, True))
    # Clothes on a line between two pillars of the side.
    bar(part, (6.44, -6.6, 2.25), (6.30, -3.2, 2.20), .010, "ink")
    for k, color in enumerate(("canvas", "wall_blue", "wool_red", "wool_lt")):
        y = -6.1 + .74 * k
        for s in (-1, 1):
            facing(part, [(6.36, y, 2.20), (6.36, y + .5, 2.20), (6.36 + .03, y + .47, 1.45), (6.36 - .02, y + .03, 1.45)], color, (s, 0, 0))
    # Along the altar's step, what is left of hundreds of candles.
    for k in range(26):
        x = -3.3 + .264 * k
        part.lathe([(rng.uniform(.05, .09), 0), (.04, .012), (.03, rng.uniform(.02, .07))], 6, (x, 9.25 + rng.uniform(-.14, .14), FLOOR), rng.choice(("canvas", "canvas", "bus_red", "yellow_lt")))
    # A board where people left word.
    wall = Wall(part, (NAVE_W / 2 - THICK, -NAVE_D / 2 + THICK), (1.6, -NAVE_D / 2 + THICK), FLOOR)
    wall.slab(.7, 3.9, 1.0, 2.2, "wood", .035)
    wall.panel(.78, 3.82, 1.08, 2.12, "card_dk", .04)
    for k, (lines, u, v, color) in enumerate(((("BAJAMOS EL JUEVES", "CON LOS NIÑOS"), 1.35, 1.88, "paper"), (("SI VE LUZ, NO BAJE", "DE NOCHE"), 2.35, 1.84, "yellow_lt"), (("SOMOS 41"), 3.25, 1.90, "canvas"), (("SOMOS 17"), 3.3, 1.50, "paper"), (("GRACIAS POR EL PAN",), 1.4, 1.40, "canvas"), (("QUEDAMOS TRES",), 2.4, 1.36, "paper"))):
        sheet(part, (lines,) if isinstance(lines, str) else lines, frame_of(wall, u, v, .045), .5, .045, color, (-3, 2, 4, -2, 1, -4)[k])
    return part


# == along the way =================================================================================
NUMERALS = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV")


def station_cross(n):
    """One of the fourteen: a plinth of rough stone with its number and a plain cross."""
    part, rng = Part(), random.Random(n)
    part.box((1.05, .80, .30), (0, 0, .10), "stone_dk", .04)
    part.box((.74, .56, .95), (0, 0, .70), rng.choice(("stone", "stone_lt")), .05, taper=(.90, .90))
    part.box((.80, .62, .10), (0, 0, 1.20), "stone_lt", .03)
    cem.cross(part, (0, 0, 1.24), 1.75, 1.05, .15, "wood_dk")
    front = Wall(part, (-.4, -.285), (.4, -.285))
    front.slab(.18, .62, .55, .92, WHITE, .02)
    front.words(NUMERALS[n], .4, .735, .20, "ink", .026)
    if n % 3 == 0:
        cem.vase(part, (.32, -.52, .0), n, n % 2 == 0, "clay", .22)
    return part


def flower_bed(long, deep, seed=1, tones=("flower_pink", "lila", WHITE, "yellow_lt")):
    """Agapanthus and geraniums behind a row of stones."""
    part, rng = Part(), random.Random(seed)
    count = round(long * deep * 2.6)
    for _ in range(count):
        x, y = rng.uniform(-long / 2, long / 2), rng.uniform(-deep / 2, deep / 2)
        s = rng.uniform(.22, .36)
        part.lathe([(s, -.05), (s * .9, s * .5), (0, s * 1.1)], 5, (x, y, 0), rng.choice(("leaf_dk", "hill_b", "hill_d")), phase=rng.random(), caps=(False, False))
        if rng.random() < .62:
            top = V((x + rng.uniform(-.1, .1), y + rng.uniform(-.1, .1), s * 1.1 + rng.uniform(.08, .24)))
            part.lathe([(.02, -.10), (.085, 0), (.02, .075)], 5, top, rng.choice(tones), caps=(False, False))
    return part


def hedge(long, tall=1.0, deep=.7, seed=1):
    part, rng = Part(), random.Random(seed)
    n = max(1, round(long / .9))
    ring = lambda x: [V((x, y * deep / 2 * rng.uniform(.88, 1.08), z * tall * rng.uniform(.95, 1.05))) for y, z in ((-1, -.3), (-1.06, .5), (-.8, .98), (.8, .98), (1.06, .5), (1, -.3))]
    rings = [ring(-long / 2 + long * k / n) for k in range(n + 1)]
    for a, b in zip(rings, rings[1:]):
        for j in range(5):
            m = (a[j] + b[j + 1]) / 2
            facing(part, [a[j], b[j], b[j + 1], a[j + 1]], rng.choice(("hill_d", "green_wood_dk", "hill_b")), V((0, m.y, m.z - tall * .4)))
    for r, s in ((rings[0], -1), (rings[-1], 1)):
        facing(part, r, "hill_d", (s, 0, 0))
    return part


def telescope():
    """The kind that asks for a coin."""
    part = Part()
    part.lathe([(.24, 0), (.24, .06), (.09, .12), (.07, 1.12)], 9, color="iron_green")
    part.box((.20, .26, .20), (0, 0, 1.20), "iron_green", .03)
    part.lathe([(.075, -.26), (.10, .12), (.13, .34)], 10, (0, 0, 1.38), "steel", axis="Y", turn=Matrix.Rotation(math.radians(188), 3, "X"))
    part.box((.10, .05, .08), (0, -.14, 1.20), "yellow_dk")
    return part


def planter(seed=1, size=1.3):
    """A square box of stone with a bush."""
    part, rng = Part(), random.Random(seed)
    part.box((size, size, .56), (0, 0, .28), "stone", .04)
    part.box((size + .12, size + .12, .09), (0, 0, .60), "stone_lt", .02)
    plaza.crown(part, (0, 0, 1.05), size * .52, rng)
    for k in range(9):
        a = math.tau * k / 9
        part.lathe([(.02, -.06), (.09, 0), (.02, .08)], 5, (size * .46 * math.cos(a), size * .46 * math.sin(a), .80 + .1 * (k % 2)), ("flower_pink", "flower_red", "lila")[(k + seed) % 3], caps=(False, False))
    return part


def ribbons(long=9.0, seed=1):
    """What people tied to the balustrade before they went down: strips of cloth and word for
    whoever came after. Along +X, on the side of -Y, its height that of the rail."""
    part, rng = Part(), random.Random(seed)
    for k in range(round(long * 3.4)):
        x, deep = rng.uniform(0, long), rng.uniform(.22, .55)
        color, wide, lean = rng.choice(("bus_red", "canvas", "yellow", "wall_blue", "flower_pink", "cart_green", "purple_lt", "canvas")), rng.uniform(.03, .05), rng.uniform(-.08, .08)
        y = -.18 - rng.uniform(0, .02)
        for s in (-1, 1):
            facing(part, [(x, y, 1.0), (x + wide, y, 1.0), (x + wide + lean, y - .03, 1.0 - deep), (x + lean, y - .03, 1.0 - deep)], color, (0, s, 0))
        part.box((wide + .015, .38, .15), (x + wide / 2, 0, .97), color)
    wall = Wall(part, (0, -.17), (long, -.17))
    for k, (lines, u) in enumerate(((("BUSCAMOS A TOMÁS", "4 AÑOS, SACO VERDE"), .13), (("SEGUIMOS AL", "OCCIDENTE"), .42), (("MAMÁ: ESTAMOS BIEN",), .66), (("HAY LUZ EN HAYUELOS",), .90))):
        sheet(part, lines, frame_of(wall, long * u, .78, .035 + .006 * k), .46, .036, ("paper", "yellow_lt", "canvas", "card")[k], (-4, 3, -2, 5)[k])
    return part


def round_bed(seed=3):
    """A ring of stone in the middle of the terrace, its tree and its flowers."""
    part, rng, r, n = Part(), random.Random(seed), 2.3, 16
    p = lambda k, r, z: V((r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z))
    for k in range(n):
        out = p(k + .5, 1, 0)
        facing(part, [p(k, r, 0), p(k + 1, r, 0), p(k + 1, r, .46), p(k, r, .46)], rng.choice(("stone", "stone_dk", "cobble_c")), out)
        for a, b, u, w, color, way in ((r + .06, .46, r + .06, .54, "stone_lt", out), (r + .06, .54, r - .36, .54, "stone_lt", UP), (r - .36, .54, r - .36, .30, "stone_lt", -out), (r + .06, .46, r, .46, "stone_lt", -UP), (r - .36, .36, 0, .44, "earth", UP)):
            facing(part, [p(k, a, b), p(k + 1, a, b), p(k + 1, u, w), p(k, u, w)] if u else [p(k, a, b), p(k + 1, a, b), V((0, 0, w))], color, way)
    own = flower_bed(2.7, 2.7, seed)
    part.add(own, Matrix.Translation((0, 0, .38)))
    part.add(tree_of(seed), Matrix.Translation((0, 0, .3)))
    return part


def tree_of(seed):
    part = Part()
    eucalyptus(part, (0, 0, 0), 9.5, random.Random(seed))
    return part


def map_board():
    """A board of the city as one sees it from here, for whoever still wants names."""
    part = Part()
    for x in (-.85, .85):
        part.box((.09, .09, .95), (x, 0, .47), "iron_green")
    tilt = Matrix.Translation((0, -.05, 1.0)) @ Matrix.Rotation(math.radians(-62), 4, "X")
    own = Part()
    own.box((2.0, .05, .72), (0, 0, 0), "iron_green", .01)
    wall = Wall(own, (-1, -.026), (1, -.026), -.36)
    wall.panel(.06, 1.94, .06, .66, "canvas", .002)
    rng, x = random.Random(5), .10
    while x < 1.86:
        w, h = rng.uniform(.04, .12), rng.uniform(.05, .26)
        wall.panel(x, min(1.9, x + w), .10, .10 + h, rng.choice(("wall_blue_dk", "steel_dk", "zocalo_blue")), .006)
        x += w + .015
    wall.words("BOGOTÁ", 1.0, .55, .13, "zocalo_blue", .006)
    for u, words in ((.40, "HAYUELOS"), (1.02, "INSTITUTO"), (1.60, "AEROPUERTO")):
        wall.words(words, u, .425, .05, "ink", .006, 1.0)
    part.add(own, tilt)
    return part


# == the lane of stalls ============================================================================
STALL_W, STALL_D = 4.0, 3.5
SHOPS = [                                            # sign, colour of the wood, of the board, of its letters, the awning
    ("OBLEAS Y BREVAS", "cart_green", "canvas", "zocalo_red", ("canvas_red", "canvas")),
    ("TAMALES", "blue_wood", "yellow", "zocalo_blue", ("wall_blue", "canvas")),
    ("CHOCOLATE CON QUESO", "wall_terra", "wood_dk", "canvas", ("tile_a", "canvas")),
    ("VELAS Y VELONES", "wall_ochre_dk", "zocalo_red", "canvas", ("yellow_dk", "canvas")),
    ("AREPAS DE CHOCLO", "zocalo_red", "yellow_lt", "zocalo_red", ("yellow", "canvas")),
    ("RECUERDOS", "wall_green_dk", "canvas", "zocalo_green", ("cart_green", "canvas")),
    ("AGUA DE PANELA", "wood", "canvas", "wood_dk", ("canvas_red", "canvas")),
    ("FRITANGA DOÑA INÉS", "wall_blue_dk", "yellow", "zocalo_red", ("wall_blue", "canvas")),
    ("RUANAS Y SOMBREROS", "adobe_dk", "canvas", "wool_blue", ("tile_a", "canvas")),
    ("CALDO Y CHANGUA", "cart_green_dk", "wall_ochre", "wood_dk", ("canvas_red", "canvas")),
    ("CAMÁNDULAS", "blue_wood_dk", WHITE, "zocalo_blue", ("wall_blue", "canvas")),
    ("MAZORCA ASADA", "wall_terra_dk", "yellow", "wood_dk", ("yellow", "canvas")),
    ("DULCES DE FERIA", "zocalo_green", "flower_pink", WHITE, ("canvas_red", "canvas")),
    ("ARTESANÍAS", "wood_lt", "wall_blue_dk", "canvas", ("cart_green", "canvas")),
]


def stall(n):
    """Shut: a counter of boards, a wooden shutter over it with its bars, a board with what it
    sold, an awning and a roof of zinc."""
    words, wood, board, ink, cloth = SHOPS[n]
    part, rng, w, d = Part(), random.Random(n + 3), STALL_W, STALL_D
    y, x = -d / 2, w / 2
    front = Wall(part, (-x, y), (x, y))
    dark = {"cart_green": "cart_green_dk", "blue_wood": "blue_wood_dk", "wall_terra": "wall_terra_dk", "wall_ochre_dk": "adobe", "zocalo_red": "tile_d"}.get(wood, "wood_dk")
    front.panel(0, w, 0, 1.02, wood)
    for k in range(8):
        front.slab(.06 + (w - .12) * k / 8, .06 + (w - .12) * (k + 1) / 8 - .025, .10, .96, wood if k % 2 else dark, .03)
    front.slab(0, w, 1.02, 1.10, "wood_lt", .30, -.05, .01)
    for k in range(4):
        a, b = .10 + (w - .2) * k / 4, .10 + (w - .2) * (k + 1) / 4
        front.slab(a + .02, b - .02, 1.12, 2.28, wood if (k + n) % 2 else dark, .025)
        for v in (1.30, 2.08):
            front.slab(a + .06, b - .06, v, v + .07, "wood_lt", .05)
    front.slab(0, w, 1.66, 1.73, "iron", .075, .03)
    front.slab(w / 2 - .06, w / 2 + .06, 1.58, 1.80, "yellow_dk", .11, .07)
    front.panel(0, w, 1.02, 3.1, dark, -.002)
    front.slab(.10, w - .10, 2.42, 2.98, board, .10, 0, .02)
    size = min(.30, .30 * (w - .55) / cem.ayuelos.kit_wide(words, .30, 1.35))
    front.words(words, w / 2, 2.70, size, ink, .108, 1.35)
    for s in (-1, 1):                                # its sides, and posts
        side = Wall(part, (s * x, y if s > 0 else -y), (s * x, -y if s > 0 else y))
        side.panel(0, d, 0, 3.1, wood)
        part.box((.10, .10, 3.2), (s * (x - .05), y - .03, 1.6), "wood_dk")
    Wall(part, (x, -y), (-x, -y)).panel(0, w, 0, 2.7, dark)
    cem.corrugated(part, -x - .02, x + .02, y - .45, 3.28, -y + .12, 2.72, seed=n)
    facing(part, [(-x, y - .43, 3.23), (x, y - .43, 3.23), (x, -y + .10, 2.67), (-x, -y + .10, 2.67)], "steel_dk", -UP)
    # The awning, down over half of the counter; one or two hang torn.
    reach, low = 1.0, 2.28 if n % 4 else 1.95
    for k in range(8):
        a, b = -x + w * k / 8, -x + w * (k + 1) / 8
        drop = low - (.22 if (n * 5 + k) % 11 == 0 else 0)
        quad = [(a, y - .10, 3.02), (b, y - .10, 3.02), (b, y - reach, drop), (a, y - reach, drop)]
        facing(part, quad, cloth[k % 2], (0, -1, 1))
        facing(part, quad, cloth[k % 2], (0, 1, -1))
        edge = [(a, y - reach, drop), (b, y - reach, drop), (b, y - reach, drop - .16), (a, y - reach, drop - .16)]
        for t in (-1, 1):
            facing(part, edge, cloth[k % 2], (0, t, 0))
    return part


def stall_clutter(kind):
    """What stands before the shut stalls. Its middle on the ground."""
    part, rng = Part(), random.Random(kind + 50)
    if kind == 0:                                    # stools one in the other, and a table
        part.box((.72, .72, .04), (0, 0, .72), "bus_red", .015)
        for sx in (-1, 1):
            for sy in (-1, 1):
                part.box((.05, .05, .70), (sx * .30, sy * .30, .35), "bus_red_dk")
        for k in range(4):
            part.lathe([(.17, 0), (.13, .05)], 8, (.72, .1, .42 + .06 * k), "wall_blue")
        part.lathe([(.18, 0), (.14, .42)], 8, (.72, .1, 0), "wall_blue_dk")
    elif kind == 1:                                  # crates of bottles
        for x, z, turn in ((0, 0, 5), (.03, .30, -4), (.52, 0, 12)):
            part.box((.46, .32, .28), (x, 0, z + .14), "yellow_dk" if z else "bus_red", .015, turn=Z(turn))
            for k in range(6):
                part.lathe([(.032, 0), (.012, .06)], 6, (x - .14 + .14 * (k % 3), -.07 + .14 * (k // 3), z + .28), "glass")
    elif kind == 2:                                  # a grill gone cold, with corn cobs
        part.box((.95, .55, .16), (0, 0, .78), "iron", .02)
        for sx in (-1, 1):
            for sy in (-1, 1):
                bar(part, (sx * .42, sy * .22, 0), (sx * .40, sy * .20, .72), .02, "iron_lt")
        for k in range(7):
            part.box((.03, .5, .015), (-.36 + .12 * k, 0, .868), "steel_dk")
        for k in range(4):
            part.lathe([(.028, -.09), (.035, 0), (.015, .10)], 6, (-.25 + .16 * k, .02, .90), "arepa_dk", axis="Y")
    else:                                            # a rack of hats and ruanas that nobody took in
        for x in (-.6, .6):
            bar(part, (x, .25, 0), (x, 0, 1.7), .022, "wood")
            bar(part, (x, -.25, 0), (x, 0, 1.7), .022, "wood")
        bar(part, (-.75, 0, 1.68), (.75, 0, 1.68), .022, "wood_lt")
        for k, color in enumerate(("wool", "wool_lt", "zocalo_red", "wool_blue")):
            x = -.48 + .32 * k
            part.box((.28, .06, .85 + .06 * (k % 2)), (x, 0, 1.24), color, .02)
            part.box((.285, .07, .05), (x, 0, .98), "canvas")
    return part


def photo_stall():
    """The only one that is open: the photographer's. His painted sky at the back, a camera on
    its legs, prints on lines, a table. Front to -Y; origin in its middle, on the ground."""
    part, w, d = Part(), 4.4, 4.0
    x, y = w / 2, d / 2
    for a, b in (((x, -y), (x, y)), ((x, y), (-x, y)), ((-x, y), (-x, -y))):
        Wall(part, a, b).panel(0, math.dist(a, b), 0, 3.1, "wood")
        inner = Wall(part, b, a)
        for k in range(12):
            u0, u1 = inner.long * k / 12, inner.long * (k + 1) / 12
            inner.panel(u0, u1, 0, 3.05, ("wood_lt", "plank_dk", "wood_lt")[k % 3], .06)
    cem.corrugated(part, -x - .05, x + .05, -y - .55, 3.32, y + .15, 2.95, seed=9)
    facing(part, [(-x - .04, -y - .53, 3.27), (x + .04, -y - .53, 3.27), (x + .04, y + .13, 2.90), (-x - .04, y + .13, 2.90)], "steel_dk", -UP)
    for s in (-1, 1):
        part.box((.14, .14, 3.2), (s * (x - .07), -y, 1.6), "wood_dk")
    front = Wall(part, (-x, -y - .02), (x, -y - .02))
    front.slab(0, w, 2.55, 3.15, "zocalo_blue", .06, -.04, .02)
    front.words("FOTOS AL INSTANTE", w / 2, 2.85, .27, "canvas", .066)
    # The backdrop: a blue sky, a green hill, a white church. Ours, and badly painted.
    back = Wall(part, (-x + .06, y - .14), (x - .06, y - .14))
    long = back.long
    back.panel(.25, long - .25, .25, 2.65, "wall_blue", .02)
    back.slab(.10, long - .10, 2.60, 2.72, "wood_dk", .08)
    cem.shape(back, [(.25, .25), (long - .25, .25), (long - .25, .95), (long * .72, 1.25), (long * .5, 1.42), (long * .28, 1.15), (.25, .85)], "hill_c", .03)
    c = long * .5
    cem.shape(back, [(c - .30, 1.36), (c + .22, 1.36), (c + .22, 1.78), (c - .04, 1.98), (c - .30, 1.78)], WHITE, .04)
    back.panel(c + .22, c + .42, 1.36, 2.12, WHITE, .04)
    cem.shape(back, [(c + .18, 2.12), (c + .46, 2.12), (c + .32, 2.36)], "tile_a", .045)
    back.panel(c - .10, c + .02, 1.36, 1.60, "wood", .05)
    for u, v, s in ((.9, 2.2, .3), (long - .9, 2.3, .26)):
        cem.shape(back, [(u - s, v), (u + s, v), (u + s * .6, v + .13), (u, v + .19), (u - s * .6, v + .12)], WHITE, .03)
    # A table with an album, and the box where he kept the money.
    part.box((1.25, .62, .05), (-1.35, -1.15, .80), "wood", .01)
    for sx in (-1, 1):
        for sy in (-1, 1):
            part.box((.05, .05, .78), (-1.35 + sx * .55, -1.15 + sy * .25, .39), "wood_dk")
    part.box((.36, .27, .05), (-1.62, -1.12, .85), "zocalo_red", .01)
    part.box((.20, .14, .10), (-1.02, -1.02, .875), "steel_dk", .01)
    # The camera: a box with bellows on three legs, its cloth behind.
    c = V((.85, -.45, 1.36))
    for a in (90, 210, 330):
        t = math.radians(a)
        bar(part, c - UP * .12, (c.x + .42 * math.cos(t), c.y + .42 * math.sin(t), 0), .018, "wood_lt")
    part.box((.30, .22, .30), c, "wood", .02)
    for k in range(4):
        part.box((.24 - .02 * k, .04, .24 - .02 * k), c + V((0, .14 + .05 * k, 0)), "ink")
    part.lathe([(.07, 0), (.07, .10), (.05, .11)], 10, c + V((0, .34, 0)), "bronze", axis="Y", turn=Z(180))
    part.box((.34, .16, .34), c + V((0, -.16, .02)), "ink", .04)
    # A plywood horse for children.
    part.prism([(0, .25), (.9, .25), (.95, .75), (1.15, 1.05), (1.0, 1.22), (.75, .95), (.15, .92), (-.05, .55)], .05, kit.frame((.25, 1.35, 0), (1, 0, 0), UP), "adobe_dk")
    for u in (.35, 1.05):
        part.box((.09, .30, .30), (u, 1.33, .13), "adobe_dk")
    return part


def photo_floor():
    part, rng = Part(), random.Random(2)
    for k in range(10):
        x0, x1 = -2.2 + .44 * k, -2.2 + .44 * (k + 1)
        part.face([(x0 + .008, -2, .012), (x1 - .008, -2, .012), (x1 - .008, 2, .012), (x0 + .008, 2, .012)], rng.choice(("plank", "plank_dk", "wood_lt")))
    part.face([(-2.2, -1.79, 0), (2.2, -1.79, 0), (2.2, 2, 0), (-2.2, 2, 0)], "wood_dk")
    return part


def prints():
    """Lines with prints held by pegs, in the stall's axes: families of others, too small for
    faces, before the church. One place is left free."""
    part, rng = Part(), random.Random(8)
    for row, (z, y) in enumerate(((2.12, -1.35), (1.78, -1.32))):
        bar(part, (-2.1, y, z + .02), (2.1, y, z), .006, "ink")
        for k in range(11):
            x = -1.9 + .38 * k + rng.uniform(-.03, .03)
            if rng.random() < .22 or abs(x - FOTO[0]) < .42:
                continue
            tone = rng.choice(("wall_blue", "glass_lt", "wall_blue_dk", "curtain"))
            for s, color in ((-1, "paper"), (1, "curtain")):
                facing(part, [(x - .10, y, z - .23), (x + .10, y, z - .23), (x + .10, y, z), (x - .10, y, z)], color, (0, s, 0))
            wall = Wall(part, (x - .10, y), (x + .10, y), z - .23)
            wall.panel(.015, .185, .035, .215, tone, .004)
            wall.panel(.015, .185, .035, .09, "hill_c", .006)
            for m in range(rng.randint(1, 4)):
                u = .04 + .035 * m
                wall.panel(u, u + .022, .05, rng.uniform(.10, .15), rng.choice(("zocalo_red", "canvas", "wool", "zocalo_blue", "yellow")), .008)
            part.box((.012, .02, .04), (x, y, z + .005), "plank_lt")
    return part


FOTO = (.02, -1.62, 1.62)                            # the one apart, in the stall's axes: alone on a stand at the front


def photo_stand():
    """The small stand on which the family's photograph waits to be called for."""
    part = Part()
    x, y, z = FOTO
    part.box((.40, .34, .05), (x, y + .10, .03), "wood_dk", .01)
    bar(part, (x, y + .10, .03), (x, y + .10, z - .16), .02, "wood_dk")
    part.box((.44, .10, .03), (x, y + .03, z - .165), "wood", .005)
    part.box((.42, .02, .34), (x, y + .055, z), "wood", .005)
    slip = Part()
    cem.sheet(slip, ("PAGADA. SIN RECOGER",), (0, 0, 0), .40, .028, "card", tape=False)
    part.add(slip, Matrix.Translation((x, y - .03, z - .235)))
    return part


def photograph():
    """A man, a woman, a girl and a dog before the white church, last year. Small and simple:
    seen from -Y, its middle at the origin."""
    part, w, h = Part(), .34, .25
    part.box((w, .008, h), (0, .004, 0), "paper")
    wall = Wall(part, (-w / 2, 0), (w / 2, 0), -h / 2)
    u0, u1, v0, v1 = .016, w - .016, .020, h - .014
    wall.panel(u0, u1, v0, v1, "glass_lt", .001)
    shape = lambda points, color, out: cem.shape(wall, points, color, out)
    shape([(u0, v0), (u1, v0), (u1, .085), (.22, .098), (.10, .094), (u0, .080)], "hill_c", .0016)
    shape([(.105, .085), (.215, .085), (.215, .160), (.160, .196), (.105, .160)], WHITE, .0022)       # the church
    wall.panel(.215, .250, .085, .192, WHITE, .0022)
    shape([(.211, .192), (.254, .192), (.2325, .222)], "tile_a", .0024)
    shape([(.100, .160), (.160, .203), (.220, .160), (.214, .156), (.160, .194), (.106, .156)], "tile_a", .0026)
    wall.panel(.150, .170, .085, .122, "wood", .0026)

    def person(u, tall, shirt, legs, hair, skirt=False, long_hair=False):
        s = tall / 10
        foot = .030
        if skirt:
            shape([(u - .9 * s, foot + 2 * s), (u + .9 * s, foot + 2 * s), (u + .55 * s, foot + 5 * s), (u - .55 * s, foot + 5 * s)], legs, .0034)
        for m in (-1, 1):
            a, b = sorted((u + m * .12 * s, u + m * .65 * s))
            wall.panel(a, b, foot, foot + (2.2 if skirt else 4.8) * s, "arepa_dk" if skirt else legs, .0032)
            a, b = sorted((u + m * .78 * s, u + m * 1.18 * s))
            wall.panel(a, b, foot + 4.3 * s, foot + 7.6 * s, shirt, .0036)
        wall.panel(u - .8 * s, u + .8 * s, foot + 4.7 * s, foot + 8.0 * s, shirt, .0038)
        if long_hair:
            wall.panel(u - .72 * s, u + .72 * s, foot + 7.3 * s, foot + 9.9 * s, hair, .0040)
        wall.panel(u - .50 * s, u + .50 * s, foot + 8.1 * s, foot + 9.6 * s, "arepa", .0044)
        wall.panel(u - .60 * s, u + .60 * s, foot + 9.35 * s, foot + 10.1 * s, hair, .0048)
    person(.098, .128, "zocalo_blue", "wool", "ink")
    person(.238, .116, "zocalo_red", "canvas", "wood_dk", True, True)
    person(.168, .078, "yellow", "wall_blue_dk", "wood_dk", True, True)
    for a, b, c, d in ((.262, .300, .046, .062), (.294, .312, .056, .074), (.264, .270, .030, .047), (.290, .296, .030, .047)):       # the dog
        wall.panel(a, b, c, d, "adobe_dk", .0052)
    shape([(.262, .060), (.256, .076), (.260, .077), (.267, .062)], "adobe_dk", .0052)
    return part
