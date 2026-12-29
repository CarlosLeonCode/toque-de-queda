"""What hangs and stands in any street of Bogotá: signs on posts, bollards, stalls with
umbrellas, cables, notices made by hand, manholes, and the wear of its roads.

Every piece has its own origin on the ground, front to -Y, Z up, in metres.
"""
import math
import random

import calle
import kit
from ayuelos import V, Wall, bar, kit_wide
from kit import Matrix, Part


def disc(part, at, r, color, thick=.03, sides=14):
    """A round plate that looks to -Y."""
    part.lathe([(r, 0), (r, thick)], sides, at=at, color=color, axis="Y", caps=(True, True))


def road_sign(kind="no_parking", tall=2.35):
    """no_parking, limit, parking, bend, arrow, bus, name."""
    part = Part()
    part.box((.065, .05, tall), (0, .03, tall / 2), "steel", .008)
    face = lambda y=-.02: kit.frame((0, y, tall - .28), (1, 0, 0), (0, 0, 1))
    if kind in ("no_parking", "limit"):
        for r, color, y in ((.34, "bus_red", 0), (.265, "plate", -.02)):
            part.lathe([(0, 0), (r, 0), (r, .025), (0, .025)], 14, at=(0, y - .025, tall - .28), color=color, axis="Y")
        kit.text(part, "P" if kind == "no_parking" else "2.1", .30 if kind == "no_parking" else .20, face(-.055), "ink", weight=1.3)
        if kind == "no_parking":
            bar(part, (-.20, -.06, tall - .08), (.20, -.06, tall - .48), .022, "bus_red")
    elif kind == "bend":
        s, z = .40, tall - .28
        part.loft([[(-s, 0, z), (0, 0, z - s), (s, 0, z), (0, 0, z + s)], [(-s, -.03, z), (0, -.03, z - s), (s, -.03, z), (0, -.03, z + s)]], "yellow")
        bar(part, (0, -.045, z - .2), (0, -.045, z + .05), .03, "ink")
        bar(part, (0, -.045, z + .05), (.13, -.045, z + .16), .03, "ink")
    elif kind == "bus":
        part.box((.62, .04, .95), (0, 0, tall - .1), "blue_wood", .01)
        part.box((.62, .045, .30), (0, 0, tall + .22), "yellow", .01)
        kit.text(part, "BUS", .17, kit.frame((0, -.03, tall + .22), (1, 0, 0), (0, 0, 1)), "ink", weight=1.2)
        for k in range(3):
            part.box((.46, .05, .05), (0, 0, tall - .14 - .14 * k), "plate")
    else:
        part.box((.58, .04, .72), (0, 0, tall - .2), "blue_wood", .01)
        part.box((.50, .05, .64), (0, 0, tall - .2), "blue_wood_lt", .01)
        if kind == "parking":
            kit.text(part, "P", .42, kit.frame((0, -.03, tall - .2), (1, 0, 0), (0, 0, 1)), "plate", weight=1.6)
        else:
            bar(part, (0, -.035, tall - .44), (0, -.035, tall + .04), .035, "plate")
            for s in (-1, 1):
                bar(part, (0, -.035, tall + .06), (s * .13, -.035, tall - .10), .03, "plate")
    return part


def bollard():
    """Yellow, with black bands."""
    part = Part()
    for k in range(5):
        part.lathe([(.075, k * .18), (.075, k * .18 + .18)], 8, color="yellow" if k % 2 == 0 else "ink", caps=(False, k == 4))
    return part


def meter():
    """A slender white post with its grey box, as on the lawns."""
    part = Part()
    part.box((.10, .10, 1.45), (0, 0, .72), "plate", .01)
    part.box((.20, .16, .34), (0, 0, 1.58), "bus_grey", .02)
    part.box((.21, .17, .05), (0, 0, 1.77), "steel_dk")
    return part


def barrel():
    """An orange barrel of the works, with white bands."""
    part = Part()
    part.lathe([(.30, 0), (.29, .30)], 10, color="orange", caps=(False, False))
    part.lathe([(.29, .30), (.285, .45)], 10, color="plate", caps=(False, False))
    part.lathe([(.285, .45), (.28, .68)], 10, color="orange", caps=(False, False))
    part.lathe([(.28, .68), (.275, .82)], 10, color="plate", caps=(False, False))
    part.lathe([(.275, .82), (.25, 1.0)], 10, color="orange")
    return part


def umbrella(part, x, y, r, h, tones, seed=1):
    sides, rng = 8, random.Random(seed)
    lean = V((rng.uniform(-.18, .18), rng.uniform(-.18, .18), 0))
    bar(part, (x, y, 0), V((x, y, h + .1)) + lean, .025, "steel_dk")
    tip = V((x, y, h + .12)) + lean
    ring = [V((x + r * math.cos(math.tau * k / sides), y + r * math.sin(math.tau * k / sides), h - .42)) + lean for k in range(sides)]
    for k in range(sides):
        a, b, c = ring[k], ring[(k + 1) % sides], tones[k % len(tones)]
        part.face([a, b, tip], c)
        part.face([b, a, tip - V((0, 0, .04))], tones[-1])
        part.face([a - V((0, 0, .16)), b - V((0, 0, .16)), b, a], c)
        part.face([b - V((0, 0, .16)), a - V((0, 0, .16)), a, b], c)


def stall(seed=1):
    """A street stall under its umbrella: sweets, calls by the minute, left in a hurry."""
    part, rng = Part(), random.Random(seed)
    tones = (("bus_red", "bus_red_dk"), ("blue_wood_lt", "blue_wood"), ("lila", "lila", "wool_blue"), ("yellow", "orange"))[seed % 4]
    umbrella(part, .1, .25, 1.35, 2.35, tones, seed)
    part.box((1.30, .62, .06), (0, 0, .86), "plank_dk", .01)
    part.box((1.26, .58, .50), (0, 0, .58), ("yellow", "plate", "clad", "orange")[seed % 4], .02)
    for x in (-.58, .58):
        for y in (-.24, .24):
            bar(part, (x, y, 0), (x, y, .86), .025, "iron")
    kit.text(part, ("MINUTOS", "TINTO", "DULCES", "JUGOS")[seed % 4], .20, kit.frame((0, -.305, .60), (1, 0, 0), (0, 0, 1)), "ink", weight=1.3)
    for k in range(9):
        h = rng.uniform(.10, .26)
        part.box((.12, .12, h), (-.52 + k * .13, rng.uniform(-.14, .16), .89 + h / 2), rng.choice(("bus_red", "yellow", "clad_lt", "blue_wood_lt", "orange", "plate")), .01)
    part.lathe([(.17, 0), (.15, .42)], 8, at=(.95, .35, 0), color=("bus_red", "blue_wood_lt")[seed % 2])
    return part


def notice(words, wide=1.1, tall=.7, color="card", ink="ink", size=.17):
    """A board written by hand on two sticks."""
    part = Part()
    for s in (-1, 1):
        bar(part, (s * wide * .32, .02, 0), (s * wide * .32, .02, 1.0 + tall), .022, "plank_dk")
    turn = Matrix.Rotation(.05, 3, "Y")
    part.box((wide, .03, tall), (0, 0, 1.0 + tall / 2), color, .008, turn=turn)
    for k, line in enumerate(words):
        kit.text(part, line, min(size, wide * .86 / kit_wide(line, 1)), kit.frame((0, -.022, 1.0 + tall * (1 - (k + .5) / len(words))), turn @ V((1, 0, 0)), turn @ V((0, 0, 1))), ink, weight=1.4)
    return part


def poster(part, wall, u, v, seed=1):
    """A sheet of paper pasted on a wall."""
    rng = random.Random(seed)
    w, h = rng.choice(((.42, .60), (.60, .42), (.50, .70)))
    wall.panel(u - w / 2, u + w / 2, v, v + h, rng.choice(("paper", "plate", "yellow", "canvas")), .02)
    for k in range(3):
        wall.panel(u - w * .36, u + w * rng.uniform(.1, .36), v + h * (.72 - .22 * k), v + h * (.80 - .22 * k), rng.choice(("ink", "bus_red", "blue_wood")), .028)


def cables(points, count=5, seed=1):
    """Bundles of cables from pole to pole: each hangs as it likes."""
    part, rng = Part(), random.Random(seed)
    for a, b in zip(points, points[1:]):
        a, b = V(a), V(b)
        side = (b - a).cross(V((0, 0, 1))).normalized()
        for k in range(count):
            o = side * ((k - count / 2) * .22) + V((0, 0, -.10 * (k % 3)))
            calle.cable(part, a + o, b + o, rng.uniform(.35, 1.1), .016, 6)
    return part


def colour_wall(long=16.0):
    """Low concrete boxes in many colours, with plants, that close a lane."""
    part, tones = Part(), ("aguamarina", "blue_wood_lt", "orange", "clad", "lila", "clad_lt", "bus_red", "yellow")
    for k in range(int(long / 2)):
        part.box((1.9, .55, .85), (k * 2 + 1, 0, .425), tones[k % 8], .03)
        part.box((1.5, .40, .22), (k * 2 + 1, 0, .93), ("hill_b", "hill_d")[k % 2], .06)
    return part


def manhole(part, x, y, z, r=.36):
    ring = lambda q, h: [(x + q * math.cos(math.tau * k / 10), y + q * math.sin(math.tau * k / 10), z + h) for k in range(10)]
    part.face(ring(r, .002), "cobble_a")
    part.face(ring(r * .82, .004), "cobble_d")
    for s in (-.35, 0, .35):
        part.face([(x - r * .5, y + r * s - .02, z + .006), (x + r * .5, y + r * s - .02, z + .006), (x + r * .5, y + r * s + .02, z + .006), (x - r * .5, y + r * s + .02, z + .006)], "joint")


def crack(part, x, y, z, long, seed, color="joint"):
    """A crack that wanders: thin, broken in two or three."""
    rng = random.Random(seed)
    a, p = rng.uniform(0, math.tau), V((x, y, 0))
    for k in range(max(3, round(long / .8))):
        a += rng.uniform(-.7, .7)
        q = p + V((math.cos(a), math.sin(a), 0)) * rng.uniform(.5, 1.0)
        n = V((-(q - p).y, (q - p).x, 0)).normalized() * rng.uniform(.012, .030)
        if rng.random() < .86:
            part.face([(*(p - n).xy, z), (*(q - n).xy, z), (*(q + n).xy, z), (*(p + n).xy, z)], color)
        p = q


def oil(part, x, y, z, r, seed):
    """What dripped from an engine: a dark spot with a darker middle, and a few drops."""
    rng = random.Random(seed)
    for q, h, n, tone in ((r, 0, 9, "cobble_d"), (r * .5, .002, 7, "joint")):
        part.face([(x + q * rng.uniform(.75, 1.1) * math.cos(math.tau * k / n), y + q * rng.uniform(.75, 1.1) * math.sin(math.tau * k / n), z + h) for k in range(n)], tone)
    for _ in range(2):
        a, d = rng.uniform(0, math.tau), r * rng.uniform(1.3, 2.2)
        part.face([(x + d * math.cos(a) + .05 * math.cos(math.tau * k / 5), y + d * math.sin(a) + .05 * math.sin(math.tau * k / 5), z) for k in range(5)], "joint")


def patch(part, x, y, z, wide, long, turn, seed, color):
    """Where the asphalt was mended: a polygon that is nearly square."""
    rng, m = random.Random(seed), Matrix.Rotation(turn, 2)
    ring = []
    for u, v in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)):
        q = m @ V((u * wide / 2 * rng.uniform(.86, 1.06), v * long / 2 * rng.uniform(.86, 1.06), 0)).xy
        ring.append((x + q.x, y + q.y, z))
    part.face(ring, color)
