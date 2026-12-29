"""What people left inside the institute: rules on paper about the ninth wave, emptied cold
rooms, the soldiers' belongings, and the rooms where somebody waited to get well.

What hangs on a wall has its back at Y = 0 and its foot at Z = 0 and looks towards -Y. What
stands has its origin on the ground, in its middle. Metres, Z up. No blood, no faces, and no
name of anybody or of any real institution.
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
from ayuelos import Z, bar
from kit import Part

V = Vector


def letters():
    g, c = kit.GLYPHS, .9
    g.setdefault(":", (.3, [[(0, 1.2), (.3, 1.2)], [(0, 4.4), (.3, 4.4)]]))
    g.setdefault("6", (4, [[(4, 6 - c), (4 - c, 6), (c, 6), (0, 6 - c), (0, c), (c, 0), (4 - c, 0), (4, c), (4, 3.4 - c), (4 - c, 3.4), (0, 3.4)]]))
    g.setdefault("H", (4, [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]]))
    g.setdefault("Y", (4, [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]]))


def flat(part, points, color, y=0.0, slot=0):
    """A face on a wall that looks towards -Y, from its points (x, z), counted either way."""
    turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, [*points[1:], points[0]]))
    return part.face([(x, y, z) for x, z in (points if turn > 0 else points[::-1])], color, slot)


def patch(part, x0, z0, x1, z1, color, y=0.0):
    return flat(part, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], color, y)


def round_(part, x, z, r, color, y=0.0, n=10, squash=1.0):
    return flat(part, [(x + r * math.cos(math.tau * k / n), z + r * squash * math.sin(math.tau * k / n)) for k in range(n)], color, y)


def write(part, words, x, z, tall, color="ink", y=0.0, weight=1.0, left=False):
    if left:
        unit = tall / (6 + weight)
        x += (sum(kit.GLYPHS[c][0] + 1.7 + weight for c in words) - 1.7 - weight) * unit / 2
    kit.text(part, words, tall, kit.frame((x, y, z), (1, 0, 0), (0, 0, 1)), color, weight=weight)


# -- on paper --------------------------------------------------------------------------------------
def poster(title, lines=(), wide=.95, tall=1.2, band="zocalo_red", paper="plate", ink="ink", numbers=False):
    """A printed rule: a band with its title, and a few lines below."""
    part = Part()
    part.box((wide, .012, tall), (0, -.008, tall / 2), paper)
    head = tall * (.24 if lines else .5)
    patch(part, -wide / 2, tall - head, wide / 2, tall, band, -.0155)
    size = min(head * .52, wide * .88 / max(1, len(title)) * 1.24)
    write(part, title, 0, tall - head / 2, size, "plate", -.018, 1.3)
    if lines:
        step = (tall - head) / (len(lines) + .5)
        size = min(step * .52, wide * (.76 if numbers else .86) / max(map(len, lines)) * 1.24)
        for k, line in enumerate(lines):
            z = tall - head - step * (k + .75)
            if numbers:
                round_(part, -wide * .41, z, size * .85, band, -.0165, 8)
                write(part, str(k + 1), -wide * .41, z, size * .95, "plate", -.019, 1.4)
            write(part, line, -wide * .34 if numbers else -wide * .43, z, size, ink, -.018, 1.0, left=True)
    for x, z, a in ((-1, 1, 40), (1, 1, -42), (-1, 0, -38), (1, 0, 44)):                       # tape on its corners
        part.box((.12, .004, .035), (x * (wide / 2 - .01), -.017, z * tall + (-.01 if z else .01)), "canvas", turn=Matrix.Rotation(math.radians(a), 3, "Y"))
    return part


def whiteboard(lines, wide=2.4, tall=1.2, inks=("ink", "zocalo_blue", "red_light"), seed=0, size=.12):
    """White, with a ledge for the pens: written by hand, half of it wiped off."""
    part, rng = Part(), random.Random(seed)
    part.box((wide + .06, .03, tall + .06), (0, -.015, tall / 2), "steel", .006)
    part.box((wide, .012, tall), (0, -.034, tall / 2), "plate")
    part.box((wide * .6, .08, .02), (0, -.07, -.02), "steel")
    for k, c in enumerate(inks):
        part.box((.12, .018, .018), (-.3 + .2 * k, -.07, 0), c)
    for _ in range(5):                                                                        # what was wiped off
        w, x, z = rng.uniform(.25, .6), rng.uniform(-wide / 2 + .35, wide / 2 - .35), rng.uniform(.12, tall - .12)
        patch(part, x - w / 2, z - .035, x + w / 2, z + .035, "bus_grey", -.0405)
    step = tall / (len(lines) + .4)
    for k, line in enumerate(lines):
        tall_ = min(size, step * .6, wide * .92 / len(line) * 1.24)
        write(part, line, -wide * .46, tall - step * (k + .7), tall_, inks[k % len(inks)], -.0415, .8, left=True)
    return part


def cases(wide=1.8, tall=1.1):
    """The ill of every week, as bars. The last ones left the paper, so it got another sheet."""
    part = Part()
    part.box((wide, .012, tall), (0, -.008, tall / 2), "plate")
    part.box((wide * .36, .012, tall * .62), (wide * .30, -.006, tall * 1.28), "paper")
    write(part, "CASOS POR SEMANA", -wide * .12, tall * .91, .07, "ink", -.0175, 1.2)
    for z in range(1, 5):
        patch(part, -wide * .45, tall * (.10 + .16 * z) - .002, wide * .45, tall * (.10 + .16 * z) + .002, "steel", -.0155)
    for k, high in enumerate((.02, .03, .03, .05, .08, .12, .19, .30, .46, .72, 1.12, 1.42)):
        x = -wide * .43 + wide * .072 * k
        patch(part, x, tall * .10, x + wide * .05, tall * (.10 + high), "red_light" if k > 7 else "amber" if k > 4 else "zocalo_blue", -.017)
    patch(part, -wide * .45, tall * .095, wide * .47, tall * .105, "ink", -.018)
    return part


def city(wide=2.2, tall=1.5):
    """The city as they followed it: hills, avenues, a river, and pins from quarter to quarter.
    It is a sketch and no map of anybody's."""
    part, rng = Part(), random.Random(9)
    part.box((wide + .08, .02, tall + .08), (0, -.01, tall / 2), "wood")
    patch(part, -wide / 2, 0, wide / 2, tall, "canvas", -.0215)
    ridge = [(wide / 2, tall), (wide / 2, 0), (wide * .40, 0), (wide * .33, tall * .22), (wide * .39, tall * .45), (wide * .31, tall * .68), (wide * .36, tall)]
    flat(part, ridge, "hill_a", -.0225)
    flat(part, [(wide / 2, tall), (wide / 2, 0), (wide * .46, 0), (wide * .42, tall * .3), (wide * .45, tall * .55), (wide * .41, tall)], "hill_b", -.0235)
    line = lambda pts, w, color, y: [flat(part, [(a[0], a[1] - w), (b[0], b[1] - w), (b[0], b[1] + w), (a[0], a[1] + w)] if abs(b[0] - a[0]) > abs(b[1] - a[1]) else [(a[0] - w, a[1]), (a[0] + w, a[1]), (b[0] + w, b[1]), (b[0] - w, b[1])], color, y) for a, b in zip(pts, pts[1:])]
    for k in range(9):
        z = tall * (.08 + .105 * k)
        line([(-wide * .47, z + .05), (wide * .30, z - .02)], .004, "bus_grey", -.0225)
    for k in range(8):
        x = wide * (-.44 + .10 * k)
        line([(x, .02), (x + .06, tall - .02)], .004, "bus_grey", -.0225)
    line([(-wide * .48, tall * .72), (-wide * .1, tall * .52), (wide * .32, tall * .44)], .012, "amber", -.0235)
    line([(wide * .10, .02), (wide * .02, tall * .5), (-wide * .05, tall - .02)], .012, "amber", -.0237)
    line([(-wide * .48, tall * .95), (-wide * .42, tall * .6), (-wide * .46, tall * .3), (-wide * .40, .03)], .016, "wall_blue", -.0239)
    spots = [(wide * .24, tall * .47), (wide * .18, tall * .40)] + [(rng.gauss(.0, .16) * wide, tall * min(.95, max(.05, rng.gauss(.5, .2)))) for _ in range(26)]
    for x, z in spots:
        x = min(wide * .30, x)
        part.box((.026, .03, .026), (x, -.035, z), "red_light")
    round_(part, wide * .22, tall * .44, .10, "red_light", -.0243, 14)
    round_(part, wide * .22, tall * .44, .085, "canvas", -.0247, 14)
    write(part, "AQUÍ EMPEZÓ", wide * .20, tall * .30, .055, "red_light", -.026, 1.3)
    return part


def way_out_plan(wide=1.25, tall=.95):
    """The drawing with the way out that hangs in every public building here, of the storey one
    is on: the long bar with its rooms, the hall in front, and the arrow to the last door."""
    part = Part()
    part.box((wide, .02, tall), (0, -.01, tall / 2), "plate")
    patch(part, -wide / 2, tall - .17, wide / 2, tall, "zocalo_green", -.0215)
    write(part, "PLANO DE EVACUACIÓN", 0, tall - .085, .060, "plate", -.024, 1.3)
    # Whoever reads it looks south: the garden is above, the hills in the east at the left.
    u = lambda x: (77 - x) * wide * .0148
    w = lambda z: .47 + (z - 103.5) * wide * .0148
    room = lambda x0, z0, x1, z1, c="stone_lt": (patch(part, u(x0), w(z0), u(x1), w(z1), "ink", -.0215), patch(part, u(x0) + .004, w(z0) + .004, u(x1) - .004, w(z1) - .004, c, -.0225))
    for a, b in ((47, 59), (59, 71), (83, 95), (95, 107)):
        room(a, 95, b, 102.2)
    for a, b, c in ((47, 63, "stone_lt"), (63, 75, "stone_lt"), (79, 91, "stone_lt"), (91, 107, "wall_green")):
        room(a, 105, b, 111.7, c)
    room(69, 84, 85, 95)
    patch(part, u(47), w(102.4), u(107), w(104.8), "yellow_lt", -.0225)
    patch(part, u(74), w(94.0), u(80), w(104.8), "yellow_lt", -.0235)
    arrow = lambda pts: flat(part, pts, "zocalo_green", -.0245)
    patch(part, u(79), w(103.2), u(98.6), w(104.0), "zocalo_green", -.0245)
    patch(part, u(98.6), w(103.2), u(99.4), w(108.6), "zocalo_green", -.0245)
    patch(part, u(99.4), w(107.8), u(103.4), w(108.6), "zocalo_green", -.0245)
    arrow([(u(102.6), w(108.2)), (u(104.8), w(108.2)), (u(103.7), w(113.6))])
    round_(part, u(77), w(103.6), .022, "red_light", -.0255)
    write(part, "USTED ESTÁ AQUÍ", u(60), w(88), .034, "red_light", -.024, 1.1)
    write(part, "SALIDA", u(103.7), w(117.0), .045, "zocalo_green", -.024, 1.3)
    write(part, "NO CORRA. AYUDE A QUIEN NO PUEDA SOLO.", 0, .055, .034, "ink", -.024, 1.0)
    return part


def family_wall(wide=2.4, tall=1.25, seed=0, words="BUSCAMOS A"):
    """Sheets of those who look for somebody: a figure without a face and a few lines each."""
    part, rng = Part(), random.Random(seed)
    part.box((wide, .04, tall), (0, -.02, tall / 2), "wood_lt", .008)
    patch(part, -wide / 2 + .05, .05, wide / 2 - .05, tall - .05, "card", -.0415)
    patch(part, -.62, tall - .23, .62, tall - .07, "plate", -.0425)
    write(part, words, 0, tall - .15, .095, "zocalo_red", -.045, 1.3)
    columns, rows = int((wide - .16) / .30), 2
    for r in range(rows):
        for c in range(columns):
            if rng.random() < .10:
                continue
            x, z = -wide / 2 + .23 + .30 * c + rng.uniform(-.02, .02), .27 + .42 * r + rng.uniform(-.02, .02)
            y, tone = -.044 - .001 * rng.randint(0, 4), rng.choice(("plate", "plate", "paper", "yellow_lt", "rosado"))
            patch(part, x - .12, z - .18, x + .12, z + .18, tone, y)
            patch(part, x - .075, z - .03, x + .075, z + .145, "wall_white_dk", y - .0010)
            hair, coat = rng.choice(("wood_dk", "ink", "seat", "wood")), rng.choice(("zocalo_blue", "zocalo_red", "zocalo_green", "wall_ochre", "seat"))
            round_(part, x, z + .075, .034, hair, y - .0020, 9, 1.15)
            flat(part, [(x - .060, z - .03), (x + .060, z - .03), (x + .042, z + .022), (x - .042, z + .022)], coat, y - .0020)
            for k in range(3):
                patch(part, x - .08, z - .075 - .035 * k, x + rng.uniform(.01, .08), z - .066 - .035 * k, "seat", y - .0012)
    return part


def drawing(seed=0, wide=.34):
    """What a child drew: a house, the sun, and everybody by the hand."""
    part, rng, high = Part(), random.Random(seed), wide * .72
    patch(part, -wide / 2, 0, wide / 2, high, "plate", -.004)
    patch(part, -wide / 2, 0, wide / 2, high * .16, "hill_c", -.0055)
    round_(part, wide * .36, high * .82, wide * .07, "yellow", -.0055, 8)
    if seed % 3 != 2:
        x = -wide * .24
        patch(part, x - wide * .13, high * .14, x + wide * .13, high * .50, ("wall_ochre", "wall_blue", "rosado")[seed % 3], -.0060)
        flat(part, [(x - wide * .17, high * .50), (x + wide * .17, high * .50), (x, high * .76)], "tile_a", -.0060)
        patch(part, x - wide * .035, high * .14, x + wide * .035, high * .33, "wood", -.0070)
    people = ((.02, .42, "zocalo_blue"), (.15, .38, "zocalo_red"), (.27, .27, "amber"), (.38, .20, "zocalo_green"))[:2 + (seed * 7) % 3]
    for u, tall, color in people:
        u, tall = (u if seed % 3 != 2 else u - .30) * wide, tall * high
        flat(part, [(u - .016, high * .12), (u + .016, high * .12), (u + .010, high * .12 + tall * .72), (u - .010, high * .12 + tall * .72)], color, -.0065)
        round_(part, u, high * .12 + tall * .88, .0125, "wood_lt", -.0070, 7)
    for (a, h, _), (b, _, _) in zip(people, people[1:]):
        o = 0 if seed % 3 != 2 else -.30
        patch(part, (a + o) * wide, high * .27, (b + o) * wide, high * .27 + .004, "ink", -.0068)
    return part


def drawings(count=7, seed=0, words=None, wide=2.0):
    """Several of them, stuck on a wall by whoever had tape."""
    part, rng = Part(), random.Random(seed)
    if words:
        write(part, words, 0, 1.0, .16, "zocalo_blue", -.006, 1.2)
    for k in range(count):
        one = drawing(seed * 5 + k)
        rows = 2 if count > 4 else 1
        x = -wide / 2 + wide * ((k // rows) + .5) / math.ceil(count / rows) + rng.uniform(-.04, .04)
        turn = Matrix.Translation((x, 0, .52 - .40 * (k % rows) + rng.uniform(-.03, .03))) @ Matrix.Rotation(math.radians(rng.uniform(-6, 6)), 4, "Y")
        part.add(one, turn)
    return part


def tally(days=17, color="ink"):
    """Days counted on a wall, by fives."""
    part, rng = Part(), random.Random(days)
    for k in range(days):
        group, one = divmod(k, 5)
        x, z = .26 * (group % 4), -.20 * (group // 4)
        if one < 4:
            a, b = (x + .04 * one, z + rng.uniform(0, .01)), (x + .04 * one + rng.uniform(-.008, .008), z + .12)
            flat(part, [(a[0] - .004, a[1]), (a[0] + .004, a[1]), (b[0] + .004, b[1]), (b[0] - .004, b[1])], color, -.004)
        else:
            flat(part, [(x - .025, z + .025), (x - .025, z + .035), (x + .145, z + .10), (x + .145, z + .09)], color, -.005)
    return part


def by_hand(lines, tall=.10, color="zocalo_blue"):
    """Written straight on the wall with a thick pen."""
    part = Part()
    for k, line in enumerate(lines):
        write(part, line, 0, (len(lines) - 1 - k) * tall * 1.6, tall, color, -.004, .75)
    return part


def label(words, wide=.30, tall=.14, color="plate", ink="ink"):
    part = Part()
    part.box((wide, .008, tall), (0, -.006, tall / 2), color)
    write(part, words, 0, tall / 2, min(tall * .55, wide * .86 / len(words) * 1.24), ink, -.0115, 1.2)
    return part


def logbook(seed=0):
    """An open book of records, on a table."""
    part, rng = Part(), random.Random(seed)
    part.box((.44, .31, .012), (0, 0, .006), ("zocalo_red", "zocalo_green", "zocalo_blue")[seed % 3])
    for s in (-1, 1):
        part.box((.20, .28, .016), (.103 * s, 0, .018), "plate")
        for k in range(8 if s < 0 else rng.randint(3, 6)):
            w = rng.uniform(.10, .165)
            x, y = .103 * s - .083, .105 - .030 * k
            part.face([(x, y, .0275), (x + w, y, .0275), (x + w, y + .006, .0275), (x, y + .006, .0275)], "seat")
    part.box((.13, .008, .008), (.05, -.10, .032), "zocalo_blue", turn=Z(28))
    return part


# -- laboratories and cold rooms -----------------------------------------------------------------------
def vials(full=0, seed=0):
    """A rack for a dozen tubes, most or all of them gone."""
    part, rng = Part(), random.Random(seed)
    part.box((.34, .12, .012), (0, 0, .012), "steel")
    part.box((.34, .12, .012), (0, 0, .075), "steel")
    for x in (-.165, .165):
        part.box((.012, .12, .09), (x, 0, .045), "steel")
    for k in range(12):
        x, y = -.135 + .054 * (k % 6), -.028 + .056 * (k // 6)
        part.lathe([(.013, .083), (.013, .0835)], 6, (x, y, 0), "ink")
        if k in (full if isinstance(full, tuple) else range(full)):
            part.lathe([(.010, .02), (.010, .13)], 6, (x, y, 0), "glass_lt")
            part.lathe([(.012, .13), (.012, .15)], 6, (x, y, 0), rng.choice(("zocalo_red", "wall_blue")))
    return part


def cooler(open_=True, seed=0, words="MUESTRAS"):
    """A white box for what must stay cold; whoever emptied it left the lid beside it."""
    part, rng, w, d, h, t = Part(), random.Random(seed), .62, .42, .40, .05
    for a, b, c, e in ((-w / 2, w / 2, -d / 2, -d / 2 + t), (-w / 2, w / 2, d / 2 - t, d / 2), (-w / 2, -w / 2 + t, -d / 2, d / 2), (w / 2 - t, w / 2, -d / 2, d / 2)):
        part.box((b - a, e - c, h), ((a + b) / 2, (c + e) / 2, h / 2), "plate")
    part.box((w - .04, d - .04, .04), (0, 0, .03), "bus_grey")
    write(part, words, 0, h * .55, .075, "zocalo_red", -d / 2 - .003, 1.3)
    if open_:
        part.box((w + .02, d + .02, .06), (w * .72, -d * .35, .23), "plate", .012, turn=Z(rng.uniform(-20, 20)) @ Matrix.Rotation(math.radians(64), 3, "Y"))
        for k in range(rng.randint(1, 3)):
            part.box((.17, .11, .03), (-.12 + .13 * k, .02 * k, .07 + .012 * k), "wall_blue", .008, turn=Z(rng.uniform(-40, 40)))
    else:
        part.box((w + .02, d + .02, .06), (0, 0, h + .03), "plate", .012)
        part.box((.05, d + .024, .004), (0, 0, h + .063), "amber")
    return part


def freezer(seed=0, tall=1.95):
    """A tall freezer with its door wide open and nothing on its shelves. Its front is at -Y."""
    part, rng, w, d, t = Part(), random.Random(seed), .78, .72, .06
    for a, b, c, e, f, g in ((-w / 2, w / 2, d / 2 - t, d / 2, .08, tall), (-w / 2, -w / 2 + t, -d / 2, d / 2, .08, tall), (w / 2 - t, w / 2, -d / 2, d / 2, .08, tall), (-w / 2, w / 2, -d / 2, d / 2, .08, .20), (-w / 2, w / 2, -d / 2, d / 2, tall - .16, tall)):
        part.box((b - a, e - c, g - f), ((a + b) / 2, (c + e) / 2, (f + g) / 2), "wall_white")
    patch(part, -w / 2 + t, .20, w / 2 - t, tall - .16, "wall_blue", d / 2 - t - .002)
    for k in range(4):
        z = .52 + .36 * k
        for y in (-.24, -.12, 0, .12, .24):
            bar(part, (-w / 2 + t, y, z), (w / 2 - t, y, z), .006, "steel")
    part.box((.22, .16, .09), (-.12, .05, .57), "wall_blue_dk", .01, turn=Z(rng.uniform(-30, 30)))
    turn = Z(-112)
    hinge = V((-w / 2, -d / 2, 0))
    put = lambda size, at, color, c=0.0: part.box(size, hinge + turn @ V(at), color, c, turn=turn)
    put((w, .07, tall - .12), (w / 2, -.035, (tall + .06) / 2), "bus_grey", .01)
    put((.03, .05, .5), (w - .07, -.095, 1.1), "chrome")
    put((.24, .006, .12), (w / 2, -.073, 1.6), "ink")
    for z in (.5, .9, 1.3):
        put((w - .16, .09, .06), (w / 2, .045, z), "plate")
    part.box((w - .04, d - .06, .08), (0, .02, .04), "ink")
    return part


def trolley(seed=0):
    """Two shelves on wheels, with what a nurse takes from bed to bed."""
    part, rng = Part(), random.Random(seed)
    for x in (-.36, .36):
        for y in (-.20, .20):
            bar(part, (x, y, .10), (x, y, .92), .014, "chrome")
            part.lathe([(.045, -.014), (.045, .014)], 8, (x, y, .05), "ink", "X")
    for z in (.32, .84):
        part.box((.76, .44, .025), (0, 0, z), "steel", .006)
        for y in (-.21, .21):
            part.box((.76, .012, .05), (0, y, z + .03), "steel")
    bar(part, (.42, -.20, .92), (.42, .20, .92), .014, "chrome")
    part.box((.24, .13, .09), (-.2, .08, .90), "wall_blue", .008)
    part.box((.10, .04, .02), (-.2, .08, .95), "plate")
    for k in range(3):
        part.lathe([(.028, 0), (.028, .11), (.012, .13), (.012, .15)], 7, (.02 + .09 * k, .10 - .05 * (k % 2), .852), ("orange", "wall_white", "glass_lt")[k])
    part.box((.26, .18, .02), (.12, -.09, .865), "chrome", .005, turn=Z(rng.uniform(-14, 14)))
    for k in range(3):
        part.lathe([(.045, -.05), (.045, .05)], 8, (-.22 + .15 * k, .02, .385), "plate", "X")
    return part


def shower():
    """The emergency shower of a laboratory: a yellow pipe, its handle and a drain."""
    part = Part()
    bar(part, (0, .32, 0), (0, .32, 2.25), .025, "yellow")
    bar(part, (0, .32, 2.25), (0, -.05, 2.25), .025, "yellow")
    part.lathe([(.03, 2.24), (.13, 2.14), (.13, 2.11)], 10, (0, -.05, 0), "yellow")
    bar(part, (.10, .12, 2.24), (.10, .12, 1.72), .008, "iron")
    flat(part, [(.02, 1.72), (.18, 1.72), (.10, 1.58)], "red_light", .118)
    part.face([(.02, .122, 1.72), (.10, .122, 1.58), (.18, .122, 1.72)], "red_light")
    part.box((.34, .26, .05), (0, .16, .96), "steel", .012)
    for x in (-.07, .07):
        part.lathe([(.02, .99), (.03, 1.04)], 7, (x, .16, 0), "yellow")
    part.box((.26, .02, .20), (0, .30, 1.42), "zocalo_green")
    write(part, "LAVAOJOS", 0, 1.42, .036, "plate", .288, 1.2)
    part.box((.90, .90, .02), (0, -.05, .011), "bus_grey")
    for k in range(5):
        part.box((.36, .02, .006), (0, -.13 + .04 * k, .024), "ink")
    return part


def coats(count=3, seed=0, long=1.4, kind="coat"):
    """Hooks with what was left on them, on a wall. `kind`: coat, suit or army."""
    part, rng = Part(), random.Random(seed)
    part.box((long, .025, .10), (0, -.0125, 1.72), "wood")
    for k in range(5):
        bar(part, (-long / 2 + long * (k + .5) / 5, -.02, 1.70), (-long / 2 + long * (k + .5) / 5, -.09, 1.73), .010, "chrome")
    for k in sorted(rng.sample(range(5), count)):
        x = -long / 2 + long * (k + .5) / 5
        if kind == "army":
            part.box((.27, .24, .15), (x, -.16, 1.72), "skirt", .06)
            part.box((.29, .27, .03), (x, -.17, 1.655), "skirt_dk", .01)
            bar(part, (x - .10, -.13, 1.65), (x + .02, -.10, 1.48), .008, "ink")
            continue
        body, dark = ("plate", "bus_grey") if kind == "coat" else ("wall_white", "bus_grey")
        low = .74 if kind == "coat" else .34
        part.box((.36, .11, 1.62 - low), (x, -.09, (1.62 + low) / 2), body, .03, taper=(.62, .8))
        for s in (-1, 1):
            part.box((.10, .10, .58), (x + s * .20, -.09, 1.26), dark, .03, turn=Matrix.Rotation(math.radians(s * 7), 3, "Y"))
        if kind == "coat":
            part.box((.012, .004, .72), (x, -.150, 1.10), dark)
            part.box((.08, .006, .05), (x + .09, -.152, 1.34), "wall_blue")
        else:
            part.box((.20, .14, .20), (x, -.10, 1.66), body, .05)
            part.box((.15, .02, .08), (x, -.175, 1.66), "glass_lt", .01)
    return part


# -- the people who waited here ----------------------------------------------------------------------
def bedside(seed=0):
    """A small cupboard by a bed. What stands on it was somebody's."""
    part, rng = Part(), random.Random(seed)
    part.box((.44, .40, .66), (0, 0, .39), "wall_white", .015)
    part.box((.46, .42, .03), (0, 0, .735), "wood_lt", .006)
    for z in (.26, .55):
        part.box((.38, .012, .24), (0, -.204, z), "bus_grey")
        part.box((.12, .02, .02), (0, -.215, z + .06), "chrome")
    top = .75
    part.lathe([(.030, 0), (.036, .10)], 8, (-.14, -.08, top), "glass_lt")
    if seed % 4 == 0:                                                                         # a frame turned to the bed, flowers that dried
        part.box((.17, .015, .22), (.08, .06, top + .11), "wood", .006, turn=Matrix.Rotation(math.radians(-10), 3, "X"))
        part.box((.13, .004, .17), (.08, .048, top + .11), "wall_white_dk", turn=Matrix.Rotation(math.radians(-10), 3, "X"))
        for k, c in enumerate(("zocalo_blue", "zocalo_red", "amber")):
            part.box((.028, .004, .07 - .015 * k), (.045 + .036 * k, .040, top + .085), c, turn=Matrix.Rotation(math.radians(-10), 3, "X"))
        part.lathe([(.035, 0), (.045, .06), (.025, .14)], 7, (-.12, .11, top), "wall_blue")
        for k in range(4):
            a = math.tau * k / 4 + .3
            bar(part, (-.12, .11, top + .13), (-.12 + .07 * math.cos(a), .11 + .05 * math.sin(a), top + .28), .005, "wood_lt")
            part.box((.03, .03, .03), (-.12 + .07 * math.cos(a), .11 + .05 * math.sin(a), top + .28), "wool_lt", .008)
    elif seed % 4 == 1:                                                                       # a radio and glasses
        part.box((.24, .08, .14), (.06, .06, top + .07), "zocalo_red", .015)
        part.box((.09, .01, .09), (.0, .016, top + .07), "ink")
        bar(part, (.16, .08, top + .14), (.22, .10, top + .40), .004, "chrome")
        for x in (.05, .12):
            part.lathe([(.024, 0), (.024, .004)], 8, (x, -.11, top + .004), "glass")
    elif seed % 4 == 2:                                                                       # a book left open, and a rosary of wooden beads
        part.box((.26, .17, .02), (.05, .02, top + .012), "plate", turn=Z(12))
        part.box((.004, .17, .004), (.05, .02, top + .024), "ink", turn=Z(12))
        for k in range(14):
            a = math.tau * k / 14
            part.box((.012, .012, .010), (-.10 + .055 * math.cos(a), .10 + .035 * math.sin(a), top + .006), "wood")
    else:                                                                                     # a cup, and a letter somebody began
        part.lathe([(.036, 0), (.040, .09)], 8, (.12, .08, top), "wall_ochre")
        part.box((.15, .21, .004), (.02, -.02, top + .003), "plate", turn=Z(-14))
        for k in range(4):
            part.box((.10 - .02 * (k == 3), .006, .002), (.015 + .006 * k, .05 - .03 * k, top + .007), "zocalo_blue", turn=Z(-14))
        part.box((.12, .008, .008), (.09, -.10, top + .008), "ink", turn=Z(40))
    return part


def slippers(seed=0):
    part, rng = Part(), random.Random(seed)
    color, inner = (("wall_blue", "wall_blue_dk"), ("wool_red", "zocalo_red"), ("wood_lt", "wood"))[seed % 3]
    for s in (-1, 1):
        turn = Z(rng.uniform(-14, 14))
        at = V((.075 * s, rng.uniform(-.03, .03), 0))
        part.box((.095, .25, .025), at + V((0, 0, .013)), inner, .010, turn=turn)
        part.box((.10, .11, .06), at + turn @ V((0, -.06, .045)), color, .020, turn=turn)
    return part


def bundle(words="CAMA 1", seed=0):
    """The clothes somebody came in, folded and tied, with the number of the bed."""
    part, rng = Part(), random.Random(seed)
    tones = rng.sample(("zocalo_blue", "wool_lt", "wall_ochre_dk", "zocalo_green", "trouser", "zocalo_red", "seat"), 4)
    for k, c in enumerate(tones):
        part.box((.36 - .02 * k, .27 - .015 * k, .055), (rng.uniform(-.01, .01), 0, .03 + .055 * k), c, .015, turn=Z(rng.uniform(-5, 5)))
    top = .25
    for s in (-1, 1):
        part.box((.09, .24, .07), (.06 * s, .01, top + .01), "wood_dk", .025)
    part.box((.014, .30, .29), (0, 0, .145), "wool_lt")
    part.box((.18, .006, .10), (.02, -.152, .13), "plate")
    write(part, words, .02, .13, .040, "ink", -.157, 1.2)
    return part


def toy():
    """A cloth rabbit that somebody mended more than once."""
    part = Part()
    part.box((.13, .10, .16), (0, 0, .09), "wool_lt", .035)
    part.box((.11, .10, .10), (0, -.005, .21), "wool_lt", .035)
    for s in (-1, 1):
        part.box((.03, .02, .13), (.032 * s, .01, .31), "wool_lt", .010, turn=Matrix.Rotation(math.radians(s * (8 if s < 0 else 34)), 3, "Y"))
        part.box((.04, .11, .045), (.045 * s, -.08, .025), "wool_lt", .015)
        part.box((.035, .035, .11), (.080 * s, -.01, .11), "wool_lt", .012, turn=Matrix.Rotation(math.radians(s * -24), 3, "Y"))
        part.box((.010, .006, .012), (.022 * s, -.057, .222), "ink")
    part.box((.05, .004, .05), (.02, -.052, .10), "wall_ochre")
    part.box((.10, .11, .018), (0, 0, .165), "zocalo_red", .006)
    return part


def goodbye(seed=0):
    """Jars with candles that burnt down and flowers that dried, before the wall of the lost."""
    part, rng = Part(), random.Random(seed)
    for k in range(7):
        x, y = -.75 + .25 * k + rng.uniform(-.05, .05), -.16 + rng.uniform(-.08, .08)
        if k % 3 == 1:
            part.lathe([(.05, 0), (.06, .10), (.04, .17)], 7, (x, y, 0), rng.choice(("glass_lt", "wall_ochre", "wall_blue")))
            for j in range(4):
                a = math.tau * j / 4 + k
                tip = V((x + .09 * math.cos(a), y + .06 * math.sin(a), .34 + rng.uniform(-.04, .04)))
                bar(part, (x, y, .15), tip, .005, "wood_lt")
                part.box((.045, .045, .035), tip, rng.choice(("wool_lt", "rosado", "wall_ochre_dk")), .012)
        else:
            part.lathe([(.040, 0), (.040, .11)], 8, (x, y, 0), rng.choice(("glass_lt", "zocalo_red", "glass_lt")))
            part.lathe([(.030, .111), (.030, .112)], 8, (x, y, 0), "canvas")
    return part


# -- the soldiers ------------------------------------------------------------------------------------
def radio_set():
    """The field radio, on a table: a green box, its handset, a long aerial."""
    part = Part()
    part.box((.46, .30, .26), (0, .02, .13), "skirt", .015)
    part.box((.42, .012, .22), (0, -.135, .13), "skirt_dk")
    part.lathe([(.055, -.012), (.055, 0)], 10, (-.12, -.140, .15), "ink", "Y")
    for k in range(4):
        part.lathe([(.018, -.02), (.018, 0)], 7, (.02 + .05 * k, -.140, .08), "chrome_dk", "Y")
    part.box((.15, .006, .05), (.09, -.144, .18), "amber")
    bar(part, (.19, .12, .26), (.24, .14, 1.25), .005, "ink")
    part.box((.05, .20, .045), (.36, -.06, .025), "ink", .012, turn=Z(24))
    for a, b in (((.22, -.10, .08), (.27, -.20, .012)), ((.27, -.20, .012), (.35, -.15, .012))):
        bar(part, a, b, .006, "ink")
    return part


def boots(count=4, seed=0):
    """Pairs in a row along X, their toes to -Y. One of them has fallen."""
    part, rng = Part(), random.Random(seed)
    for k in range(count):
        for s in (-1, 1):
            x = -.17 * count + .34 * k + .17 + .065 * s
            turn = Z(rng.uniform(-8, 8))
            part.box((.10, .28, .09), (x, 0, .045), "ink", .02, turn=turn)
            part.box((.10, .13, .22), (x, .07, .18), "ink", .02, turn=turn)
    return part


def rations(seed=0):
    """What was left of a meal for four: tins, spoons, a flask."""
    part, rng = Part(), random.Random(seed)
    for k in range(5):
        x, y = rng.uniform(-.28, .28), rng.uniform(-.16, .16)
        if k < 4:
            part.lathe([(.042, 0), (.042, .075)], 8, (x, y, 0), ("steel", "zocalo_green", "steel", "zocalo_red")[k])
            part.lathe([(.034, .076), (.034, .0765)], 8, (x, y, 0), "ink")
    part.box((.16, .12, .05), (.22, .12, .025), "card", .006, turn=Z(20))
    part.lathe([(.045, 0), (.045, .19), (.025, .21), (.025, .24)], 8, (-.32, .12, 0), "skirt")
    return part


def dominoes(seed=0):
    """A game that nobody finished, on whatever serves as a table."""
    part, rng = Part(), random.Random(seed)
    x, y, a = -.24, 0.0, 0
    for k in range(9):
        across_ = k in (2, 6)
        part.box((.026 if across_ else .05, .05 if across_ else .026, .010), (x, y, .005), "plate")
        part.box((.004 if not across_ else .026, .026 if not across_ else .004, .002), (x, y, .011), "ink")
        x += .054 if k not in (1, 2, 5, 6) else .042
    for px, py, t in ((-.22, -.22, 0), (.20, .22, 180), (.32, -.02, 90)):
        for k in range(3):
            d = Z(t) @ V((-.035 + .035 * k, 0, 0))
            part.box((.026, .010, .05), (px + d.x, py + d.y, .025), "plate", turn=Z(t))
    return part


# -- the building ------------------------------------------------------------------------------------
def directory(left=(), right=(), wide=1.9):
    """A sign that hangs from the ceiling over a corridor; its top is at Z = 0. Both sides."""
    part, tall = Part(), .16 * max(len(left), len(right)) + .10
    part.box((wide, .05, tall), (0, 0, -.40 - tall / 2), "zocalo_blue", .008)
    for x in (-wide * .4, wide * .4):
        bar(part, (x, 0, 0), (x, 0, -.40), .010, "chrome")
    for side in (0, 1):
        one = Part()
        l, r = (left, right) if side == 0 else (right, left)
        for words, s in ((l, -1), (r, 1)):
            for k, line in enumerate(words):
                z = -.40 - .13 - .16 * k
                x = s * wide * .46
                flat(one, [(x, z), (x - s * .07, z + .045), (x - s * .07, z - .045)], "plate", -.027)
                size = min(.075, (wide * .36) / len(line) * 1.24)
                if s < 0:
                    write(one, line, x + .10, z, size, "plate", -.028, 1.2, left=True)
                else:
                    unit = size / 7.2
                    long = (sum(kit.GLYPHS[c][0] + 2.9 for c in line) - 2.9) * unit
                    write(one, line, x - .10 - long / 2, z, size, "plate", -.028, 1.2)
        part.add(one, Matrix.Rotation(math.pi * side, 4, "Z"))
    return part


def extinguisher():
    part = Part()
    part.box((.34, .012, .46), (0, -.006, .70), "red_light")
    write(part, "EXTINTOR", 0, .88, .042, "plate", -.0145, 1.3)
    part.lathe([(.06, .10), (.075, .13), (.075, .50), (.035, .56), (.02, .60)], 9, (0, -.10, 0), "red_light")
    part.box((.10, .03, .03), (0, -.10, .62), "ink")
    bar(part, (.03, -.10, .60), (.09, -.12, .34), .009, "ink")
    part.box((.05, .10, .02), (0, -.05, .42), "iron")
    return part


def clock(hours=4, minutes=12):
    part = Part()
    part.lathe([(.17, -.035), (.17, 0)], 16, (0, 0, .17), "ink", "Y")
    round_(part, 0, .17, .15, "plate", -.0365, 16)
    for k in range(12):
        a = math.tau * k / 12
        x, z = .125 * math.sin(a), .17 + .125 * math.cos(a)
        patch(part, x - .006, z - .006, x + .006, z + .006, "ink", -.0375)
    for angle, long, w in ((math.tau * (hours + minutes / 60) / 12, .075, .008), (math.tau * minutes / 60, .115, .005)):
        s, c = math.sin(angle), math.cos(angle)
        flat(part, [(-c * w, .17 + s * w), (c * w, .17 - s * w), (c * w * .5 + s * long, .17 - s * w * .5 + c * long), (-c * w * .5 + s * long, .17 + s * w * .5 + c * long)], "ink", -.0385)
    return part


def water_cooler():
    part = Part()
    part.box((.32, .32, .98), (0, 0, .49), "wall_white", .02)
    part.box((.24, .02, .16), (0, -.162, .72), "seat")
    for x, c in ((-.05, "wall_blue"), (.05, "red_light")):
        part.box((.03, .05, .04), (x, -.18, .76), c)
    part.lathe([(.05, .98), (.13, 1.05), (.13, 1.36), (.12, 1.38)], 10, color="glass_lt")
    return part


def dead_plant(seed=0):
    part, rng = Part(), random.Random(seed)
    part.lathe([(.13, 0), (.18, .32), (.16, .32)], 9, color=("clay", "wall_white", "seat")[seed % 3])
    part.lathe([(.155, .29), (.155, .291)], 9, color="wood_dk")
    for k in range(8):
        a = math.tau * k / 8 + rng.uniform(-.3, .3)
        r, h = rng.uniform(.16, .30), rng.uniform(.62, .95)
        bend = V((r * math.cos(a), r * math.sin(a), h))
        tip = V((r * 1.7 * math.cos(a), r * 1.7 * math.sin(a), h - rng.uniform(.18, .34)))
        bar(part, (0, 0, .28), bend, .007, "wood_lt")
        side = V((-math.sin(a), math.cos(a), 0)) * .035
        for order in (1, -1):
            part.face([bend - side * .4, bend + side, tip, bend - side][::order], rng.choice(("wood_lt", "wall_ochre_dk", "adobe_dk")))
    return part


def posts(long=3.0, count=3, fallen=()):
    """The posts and the belt that kept a queue in order, along X."""
    part = Part()
    xs = [-long / 2 + long * k / (count - 1) for k in range(count)]
    for k, x in enumerate(xs):
        part.lathe([(.16, 0), (.16, .03), (.05, .05)], 10, (x, 0, 0), "iron")
        bar(part, (x, 0, .04), (x, 0, .96), .022, "iron")
        part.lathe([(.035, .96), (.035, 1.0)], 8, (x, 0, 0), "chrome")
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        if k in fallen:
            continue
        for s in (1, -1):
            quad = [(a, 0, .86), ((a + b) / 2, 0, .80), (b, 0, .86), (b, 0, .92), ((a + b) / 2, 0, .86), (a, 0, .92)]
            part.face([(x, .002 * -s, z) for x, _, z in quad][::s], "zocalo_red")
    return part


def tape(long=1.0, seed=0, drop=1.2):
    """Yellow and black ribbon that was torn: a strip that hangs from its end, both sides."""
    part, rng = Part(), random.Random(seed)
    x, z, n = 0.0, 0.0, 9
    path = [(long * .30 * math.sin(k * .5 + seed) * k / n, -.03 - .02 * (k % 2), -drop * k / n) for k in range(n + 1)]
    for k, (a, b) in enumerate(zip(path, path[1:])):
        quad = [(a[0] - .035, a[1], a[2]), (a[0] + .035, a[1], a[2]), (b[0] + .035, b[1], b[2]), (b[0] - .035, b[1], b[2])]
        color = "yellow" if k % 2 else "ink"
        part.face(quad, color)
        part.face([(x, y + .002, z) for x, y, z in quad[::-1]], color)
    return part


def meeting_point(tall=2.3):
    """The green sign of where to gather, on its post."""
    part = Part()
    bar(part, (0, .03, 0), (0, .03, tall), .03, "steel")
    part.box((.95, .03, .95), (0, 0, tall - .45), "zocalo_green", .01)
    y, z = -.018, tall - .36
    for x, s in ((-.12, 1), (.0, 1.15), (.12, 1)):
        round_(part, x, z + .10 * s, .035, "plate", y, 8)
        flat(part, [(x - .035, z - .10), (x + .035, z - .10), (x + .045, z + .05 * s), (x - .045, z + .05 * s)], "plate", y)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        tip, base = V((c * .20, z + s * .20)), V((c * .33, z + s * .33))
        side = V((-s, c)) * .055
        flat(part, [tuple(tip), tuple(base + side), tuple(base - side)], "plate", y)
    write(part, "PUNTO DE", 0, tall - .74, .070, "plate", y - .002, 1.3)
    write(part, "ENCUENTRO", 0, tall - .85, .070, "plate", y - .002, 1.3)
    return part


def tools_board():
    """Tools on their hooks, and the shape of those that somebody took."""
    part = Part()
    part.box((1.4, .02, .85), (0, -.01, .425), "plank_lt", .005)
    for x, kind in ((-.52, "key"), (-.26, "gone"), (.0, "saw"), (.30, "gone"), (.54, "key")):
        color, y = ("steel", -.035) if kind != "gone" else ("wood_dk", -.022)
        if kind == "saw":
            flat(part, [(x - .09, .30), (x + .09, .22), (x + .09, .62), (x - .02, .62)], "steel", y)
            part.box((.13, .03, .10), (x + .03, -.03, .68), "zocalo_red", .01)
        else:
            patch(part, x - .018, .26, x + .018, .62, color, y)
            round_(part, x, .66, .05, color, y - .001, 8)
            round_(part, x, .24, .035, color, y - .001, 8)
    return part


# -- the corridor ------------------------------------------------------------------------------------
def drop(color="steel", box="bus_grey", tall=1.85):
    """A conduit that comes down a wall from the pipes to a switch; its foot is that switch."""
    part = Part()
    bar(part, (0, -.02, .10), (0, -.02, tall), .014, color)
    part.box((.13, .045, .20), (0, -.0225, 0), box, .006)
    patch(part, -.03, -.04, .03, .04, "steel_dk", -.0465)
    for z in (tall * .4, tall * .8):
        part.box((.07, .03, .02), (0, -.015, z), "steel_dk")
    return part


def painted(words, tall=.26, arrow=0, color="zocalo_green"):
    """Words painted straight on the plaster, and an arrow to one side: -1 left, 1 right."""
    part, unit = Part(), tall / 7.3
    long = (sum(kit.GLYPHS[c][0] + 3.0 for c in words) - 3.0) * unit
    write(part, words, 0, 0, tall, color, -.004, 1.3)
    if arrow:
        x = arrow * (long / 2 + .16)
        patch(part, x, -tall * .13, x + arrow * .34, tall * .13, color, -.004)
        flat(part, [(x + arrow * .34, -tall * .46), (x + arrow * .34, tall * .46), (x + arrow * .62, 0)], color, -.004)
    return part


def shifts():
    """Who had to come, by day and by turn: fewer crosses every day."""
    part, wide, tall = Part(), 1.35, 1.0
    part.box((wide, .02, tall), (0, -.01, tall / 2), "plate")
    patch(part, -wide / 2, tall - .17, wide / 2, tall, "zocalo_blue", -.0215)
    write(part, "TURNOS", 0, tall - .085, .085, "plate", -.024, 1.3)
    left, low, step, row = -wide / 2 + .34, .05, .135, .125
    for k in range(8):
        patch(part, left + step * k - .003, low, left + step * k + .003, tall - .19, "steel_dk", -.0215)
    for r in range(7):
        patch(part, -wide / 2 + .04, low + row * r - .003, wide / 2 - .05, low + row * r + .003, "steel_dk", -.0215)
    for k, day in enumerate("LMMJVSD"):
        write(part, day, left + step * (k + .5), low + 5.5 * row, .055, "ink", -.024, 1.2)
    for r, words in enumerate(("NOCHE", "TARDE", "MAÑANA", "NOCHE", "TARDE")):
        write(part, words, -wide / 2 + .06, low + row * (r + .5), .040, "ink", -.024, 1.0, left=True)
        for k in range(7):
            x, z = left + step * (k + .5), low + row * (r + .5)
            if k < (3, 4, 5, 4, 6)[r] and (k + r) % 4 < 3:
                for a in (45, -45):
                    part.box((.075, .003, .010), (x, -.0235, z), "zocalo_blue", turn=Matrix.Rotation(math.radians(a), 3, "Y"))
            elif k < 6 and (k * 3 + r) % 4 == 0:
                patch(part, x - .035, z - .007, x + .035, z + .007, "red_light", -.0235)
    return part


def washing():
    """How to wash one's hands, in four drawings, over an empty dispenser."""
    part, wide, tall = Part(), 1.3, .62
    part.box((wide, .012, tall), (0, -.006, .55 + tall / 2), "plate")
    patch(part, -wide / 2, .55 + tall - .15, wide / 2, .55 + tall, "aguamarina", -.0135)
    write(part, "LÁVESE LAS MANOS", 0, .55 + tall - .075, .075, "plate", -.016, 1.3)
    for k in range(4):
        x, z = -wide / 2 + wide * (k + .5) / 4, .55 + .24
        round_(part, x, z, .135, "glass_lt", -.0135, 14)
        write(part, str(k + 1), x - .11, z + .15, .05, "zocalo_blue", -.016, 1.3)
        for s in (-1, 1):                                                                     # two hands, closer every time
            u = x + s * (.075 - .016 * k)
            flat(part, [(u - .032, z - .06), (u + .032, z - .06), (u + .036, z + .03), (u - .036, z + .03)], "wool_lt", -.0150 - .0005 * s)
            for f in range(4):
                patch(part, u - .034 + .018 * f, z + .028, u - .020 + .018 * f, z + .070 + .008 * (f in (1, 2)), "wool_lt", -.0150 - .0005 * s)
        if k in (1, 2):
            for a, b in ((-.05, .10), (.02, -.09), (.08, .08)):
                round_(part, x + a, z + b, .016, "plate", -.0162, 7)
    part.box((.16, .11, .26), (0, -.055, .28), "wall_white", .015)
    part.box((.09, .04, .05), (0, -.10, .13), "steel_dk")
    patch(part, -.045, .20, .045, .34, "seat_dk", -.112)
    write(part, "NO HAY", .36, .28, .065, "red_light", -.004, 1.2)
    return part


def lockers(count=4, seed=0):
    """Narrow cupboards of those who worked here, some left open: nobody came back for lunch."""
    part, rng, w, deep, tall = Part(), random.Random(seed), .34, .38, 1.85
    x0 = -count * w / 2
    part.box((count * w, .02, tall), (0, -.01, tall / 2 + .05), "steel_dk")
    for k in range(count + 1):
        part.box((.02, deep, tall), (x0 + k * w, -deep / 2, tall / 2 + .05), "wall_green_dk")
    for z in (.05, .05 + tall):
        part.box((count * w + .02, deep, .03), (0, -deep / 2, z), "wall_green_dk")
    for k in range(count):
        a, b, open_ = x0 + k * w + .012, x0 + (k + 1) * w - .012, (k + seed) % 3 == 1
        leaf = Part()
        leaf.box((b - a, .02, tall - .05), ((b - a) / 2, -.01, tall / 2 + .05), "wall_green")
        for j in range(3):
            leaf.box((.17, .006, .018), ((b - a) / 2, -.023, tall - .16 - .06 * j), "wall_green_dk")
        leaf.box((.14, .006, .06), ((b - a) / 2, -.023, 1.32), "plate")
        leaf.box((.02, .03, .10), (b - a - .04, -.03, 1.02), "chrome")
        part.add(leaf, Matrix.Translation((a, -deep, 0)) @ Matrix.Rotation(math.radians(-rng.uniform(70, 105) if open_ else 0), 4, "Z"))
        if open_:
            part.box((w - .04, deep - .05, .02), ((a + b) / 2, -deep / 2, 1.45), "wall_green_dk")
            part.box((.20, .13, .11), ((a + b) / 2, -deep / 2, 1.515), "aguamarina", .02)      # a lunch box, a coat, shoes
            part.box((.24, .10, .70), ((a + b) / 2, -.08, 1.04), "plate", .02, taper=(.5, .7))
            for s in (-1, 1):
                part.box((.085, .24, .07), ((a + b) / 2 + .055 * s, -.17, .10), "wood_dk", .02)
    return part


def chair_pile(seed=0, table=True):
    """Chairs and a table thrown together against a door, so that nobody comes through it."""
    import universidad as u
    part, rng = Part(), random.Random(seed)
    one = u.chair()
    if table:
        part.add(u.table(1.5, .75), Matrix.Translation((0, .10, .70)) @ Matrix.Rotation(math.radians(78), 4, "X") @ Matrix.Translation((0, 0, -.40)))
    for x, y, z, a, b, c in ((-.62, -.20, 0, 0, 0, 190), (.05, -.34, 0, 0, 0, 168), (.70, -.18, .02, 0, 0, 205), (-.30, -.30, .86, 180, 6, 30), (.42, -.26, .84, 176, -8, -40), (.02, -.72, .24, 96, 0, 74)):
        e = lambda v, s=7: math.radians(v + rng.uniform(-s, s))
        part.add(one, Matrix.Translation((x, y, z)) @ Matrix.Rotation(e(c), 4, "Z") @ Matrix.Rotation(e(b, 3), 4, "Y") @ Matrix.Rotation(e(a, 3), 4, "X"))
    return part


def chair_down(seed=0):
    """One that fell over."""
    import universidad as u
    part = Part()
    part.add(u.chair(("wall_blue_dk", "zocalo_red")[seed % 2]), Matrix.Translation((0, .2, .22)) @ Matrix.Rotation(math.radians(92), 4, "X"))
    return part


def drip_down():
    """A stand for drips, on the floor with its bag."""
    part = Part()
    bar(part, (-.95, 0, .03), (.90, 0, .22), .012, "chrome")
    for k in range(4):
        a = math.tau * k / 4 + .4
        bar(part, (.90, 0, .22), (.93, .24 * math.cos(a), .24 + .22 * math.sin(a)), .013, "chrome_dk")
    bar(part, (-.94, -.14, .03), (-.94, .14, .03), .010, "chrome")
    part.box((.18, .11, .03), (-1.02, .20, .018), "glass_lt", .01, turn=Z(24))
    for (a, b), (c, e) in zip(((-.94, .20), (-.70, .34), (-.42, .22), (-.16, .36)), ((-.70, .34), (-.42, .22), (-.16, .36), (.10, .30))):
        bar(part, (a, b, .008), (c, e, .008), .005, "glass_lt")
    return part


def dead_tube(long=1.3):
    """A lamp that hangs from one end only. Origin at the ceiling."""
    part, one = Part(), Part()
    one.box((long, .22, .07), (long / 2, 0, -.035), "bus_grey", .01)
    one.box((long - .10, .12, .035), (long / 2, 0, -.085), "steel_dk")
    part.add(one, Matrix.Translation((0, 0, -.07)) @ Matrix.Rotation(math.radians(47), 4, "Y"))
    part.box((.03, .03, .08), (0, 0, -.04), "iron")
    for x in (.70, .76):
        bar(part, (x, .02, 0), (x - .08, .02, -.42), .006, "ink")
    return part


# -- marks on a floor: flat, seen from above, at Z = 0 ---------------------------------------------------
def on_floor(part, points, color, z=0.0):
    turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, [*points[1:], points[0]]))
    part.face([(x, y, z) for x, y in (points if turn > 0 else points[::-1])], color)


def strip(part, a, b, wide, color, z=0.0):
    a, b = V(a), V(b)
    side = V((-(b - a).y, (b - a).x)).normalized() * wide / 2
    on_floor(part, [tuple(a - side), tuple(b - side), tuple(b + side), tuple(a + side)], color, z)


def wait_here():
    """A round sticker where one had to stand, two metres from the next."""
    part = Part()
    for r, c, z in ((.27, "zocalo_red", 0), (.235, "plate", .0012)):
        on_floor(part, [(r * math.cos(math.tau * k / 16), r * math.sin(math.tau * k / 16)) for k in range(16)], c, z)
    for s in (-1, 1):                                                                         # two soles
        on_floor(part, [(s * .055 + .034 * math.cos(math.tau * k / 9), .03 + .072 * math.sin(math.tau * k / 9)) for k in range(9)], "zocalo_red", .0022)
        on_floor(part, [(s * .055 + .026 * math.cos(math.tau * k / 8), -.075 + .026 * math.sin(math.tau * k / 8)) for k in range(8)], "zocalo_red", .0022)
    for words, y in (("ESPERE", .155), ("AQUÍ", -.160)):
        kit.text(part, words, .052, kit.frame((0, y, .0024), (1, 0, 0), (0, 1, 0)), "zocalo_red", weight=1.2)
    return part


def tape_cross(color="yellow"):
    part = Part()
    strip(part, (-.16, -.16), (.16, .16), .05, color)
    strip(part, (-.16, .15), (.155, -.17), .05, color, .0011)
    return part


def tape_box(wide=1.5, deep=1.0, words=("SOLO", "CON TRAJE")):
    """Striped tape round a spot before a door, and words inside; the door is at +Y."""
    part, w, h = Part(), wide / 2, deep
    corners = [(-w, h), (-w, 0), (w, 0), (w, h)]
    for a, b in zip(corners, corners[1:]):
        long = math.dist(a, b)
        n = round(long / .13)
        for k in range(n):
            p, q = V(a).lerp(V(b), k / n), V(a).lerp(V(b), (k + 1) / n)
            strip(part, p, q, .065, ("yellow", "ink")[k % 2])
    for k, line in enumerate(words):
        kit.text(part, line, .13, kit.frame((0, h * .66 - .24 * k, .0012), (1, 0, 0), (0, 1, 0)), "yellow", weight=1.3)
    return part


def tape_arrow(color="yellow"):
    part = Part()
    strip(part, (0, -.42), (0, .18), .055, color)
    strip(part, (-.17, .06), (.02, .27), .055, color, .0011)
    strip(part, (.17, .06), (-.02, .27), .055, color, .0022)
    return part


# -- the queue that was given up -------------------------------------------------------------------------
def turns(number="47"):
    """The post that gave out numbers, and the last one that was called."""
    part = Part()
    part.box((.40, .34, .05), (0, 0, .025), "iron", .01)
    part.box((.10, .08, 1.95), (0, .04, .975), "steel_dk")
    part.box((.30, .22, .34), (0, -.03, 1.05), "zocalo_red", .03)                             # the snail with the paper roll
    round_(part, 0, 1.05, .09, "wool_lt", -.1415, 12)
    patch(part, -.035, .80, .035, .93, "plate", -.10)
    write(part, "TOME SU", 0, 1.35, .048, "ink", -.006, 1.2)
    part.box((.74, .10, .46), (0, .0, 1.92), "ink", .015)
    write(part, "TURNO", 0, 2.07, .070, "plate", -.0515, 1.3)
    patch(part, -.31, 1.73, .31, 2.00, "seat_dk", -.0512)
    write(part, number, 0, 1.865, .20, "steel", -.053, 1.2)
    part.box((.36, .012, .10), (0, -.043, 1.35), "yellow")
    write(part, "SU NÚMERO", 0, 1.35, .045, "ink", -.051, 1.2)
    return part


def tickets(seed=0, count=16, wide=.55):
    """Numbers that nobody called, on the floor."""
    part, rng = Part(), random.Random(seed)
    for k in range(count):
        a, x, y = rng.uniform(0, math.tau), rng.gauss(0, wide), rng.gauss(0, wide * .7)
        c, s = math.cos(a), math.sin(a)
        on_floor(part, [(x + c * p - s * q, y + s * p + c * q) for p, q in ((-.035, -.055), (.035, -.055), (.035, .055), (-.035, .055))], rng.choice(("yellow_lt", "yellow_lt", "plate", "rosado")), .0008 * k)
    return part


def market_bag(seed=0):
    """A bag of woven plastic in stripes, full, as one takes it to the market."""
    part, rng = Part(), random.Random(seed)
    colors = (("zocalo_red", "plate", "zocalo_blue"), ("zocalo_green", "yellow", "plate"), ("wall_blue", "plate", "orange"))[seed % 3]
    w, deep, tall = .44, .24, .40
    for k in range(6):
        a, b = -w / 2 + w * k / 6, -w / 2 + w * (k + 1) / 6
        part.box((b - a, deep, tall), ((a + b) / 2, 0, tall / 2), colors[k % 3], taper=(1.0, .72))
    for x, c, r in ((-.12, "wool_lt", .07), (.02, "zocalo_blue", .08), (.14, "aguamarina", .06)):
        part.box((r * 2, .15, .13), (x, rng.uniform(-.02, .02), tall + .02), c, .03, turn=Z(rng.uniform(-20, 20)))
    for s in (-1, 1):
        pts = [(-.11, s * .09, tall - .02), (-.07, s * .11, tall + .20), (.07, s * .11, tall + .20), (.11, s * .09, tall - .02)]
        for p, q in zip(pts, pts[1:]):
            bar(part, p, q, .010, colors[0])
    return part


def rucksack(seed=0):
    """A school bag, leaning."""
    part = Part()
    tone, dark = (("wall_blue", "zocalo_blue"), ("knit", "zocalo_red"))[seed % 2]
    one = Part()
    one.box((.31, .17, .42), (0, 0, .21), tone, .05)
    one.box((.24, .08, .20), (0, -.115, .14), dark, .03)
    one.box((.32, .18, .04), (0, 0, .30), dark, .01)
    for x in (-.09, .09):
        bar(one, (x, .09, .36), (x * 1.15, .15, .20), .016, dark)
        bar(one, (x * 1.15, .15, .20), (x, .09, .05), .016, dark)
    bar(one, (-.04, .03, .42), (.04, .03, .46), .010, dark)
    part.add(one, Matrix.Rotation(math.radians(-9), 4, "X"))
    return part


def blanket(seed=0):
    """Somebody slept in the queue: a blanket, a pillow made of a jacket, a flask."""
    part, rng = Part(), random.Random(seed)
    part.box((.74, 1.55, .035), (0, 0, .018), "wool_lt", .012, turn=Z(3))
    for k in range(5):
        part.box((.70, .07, .010), (0, -.62 + .31 * k, .040), ("zocalo_red", "wall_ochre", "zocalo_green")[k % 3], turn=Z(3))
    part.box((.44, .30, .11), (.02, .60, .085), "trouser", .04, turn=Z(-7))
    part.lathe([(.045, 0), (.045, .22), (.030, .25), (.034, .30)], 9, (.50, .42, 0), "zocalo_green")
    part.lathe([(.034, 0), (.040, .06)], 8, (.52, .22, 0), "steel")
    return part


def forms(seed=0):
    """A clipboard with a form half filled in, its pen on a string."""
    part = Part()
    part.box((.23, .32, .010), (0, 0, .005), "card_dk", .003)
    part.box((.205, .285, .004), (0, -.008, .012), "plate")
    part.box((.10, .028, .018), (0, .142, .016), "chrome")
    for k in range(6):
        y = .085 - .038 * k
        part.box((.055, .012, .001), (-.066, y, .0147), "steel_dk")
        if k < (3, 5, 1)[seed % 3]:
            part.box((.085 - .015 * (k % 3), .009, .001), (.02, y, .0147), "zocalo_blue")
        else:
            part.box((.10, .002, .001), (.03, y - .006, .0147), "steel_dk")
    bar(part, (.14, -.10, .008), (.17, .04, .008), .006, "zocalo_blue")
    return part


# -- the guards' redoubt behind the emergency door ----------------------------------------------------------
def ramp(run=2.2, rise=.90, flat_=1.45, wide=2.24, foot=.0):
    """Planks that go up along -X from the origin, and a floor of planks at their end, over a
    frame of beams. From outside one sees a wall of planks."""
    part = Part()
    height = lambda x: rise * min(1, max(0, -x) / run)
    count = round((run + flat_) / .20)
    y = wide / 2
    for k in range(count):
        a, b = -(run + flat_) * k / count, -(run + flat_) * (k + 1) / count
        za, zb = height(a) + .012, height(b) + .012
        part.face([(b + .008, -y, zb), (a - .008, -y, za), (a - .008, y, za), (b + .008, y, zb)], ("plank", "plank", "plank_dk", "plank_lt")[(k * 5) % 7 % 4])
    part.face([(-run, -y, rise), (0, -y, .004), (0, y, .004), (-run, y, rise)], "wood_dk")
    part.face([(-run - flat_, -y, rise), (-run, -y, rise), (-run, y, rise), (-run - flat_, y, rise)], "wood_dk")
    for k in range(5):                                                                        # laths across it, for boots
        x = -.30 - .42 * k
        part.box((.05, wide - .3, .018), (x, 0, height(x) + .018), "wood_dk", turn=Matrix.Rotation(math.atan2(rise, run), 3, "Y"))
    end = -run - flat_
    for k in range(5):                                                                        # its outer face, in five boards
        a, b = -foot + (rise + foot) * k / 5, -foot + (rise + foot) * (k + 1) / 5 - .012
        part.box((.045, wide + .02, b - a), (end - .010, 0, (a + b) / 2), ("plank_dk", "plank", "wood_lt")[k % 3])
    for q in (-y + .08, 0, y - .08):
        part.box((.07, .10, rise + foot + .02), (end - .055, q, (rise - foot) / 2), "wood_dk")
    return part


def tin(long=2.1, seed=0, tall=2.2):
    """Corrugated sheets on posts, along X and centred, the same from both sides."""
    part, rng = Part(), random.Random(seed)
    count = max(1, round(long / .70))
    w = long / count
    for k in range(count):
        a, h = -long / 2 + k * w, tall + rng.uniform(-.07, .05)
        tone, dark = (("steel", "steel_dk"), ("steel", "steel_dk"), ("steel_dk", "zocalo_grey"))[(k + seed) % 3]
        waves = 5
        for j in range(waves):
            p, q = a + w * j / waves, a + w * (j + 1) / waves
            m, d = (p + q) / 2, .025
            for x0, y0, x1, y1, c in ((p, 0, m, -d, tone), (m, -d, q, 0, dark)):
                quad = [(x0, y0, .03), (x1, y1, .03), (x1, y1, h), (x0, y0, h)]
                part.face(quad, c)
                part.face([(x, y + .004, z) for x, y, z in quad[::-1]], c)
        if (k + seed) % 2:                                                                    # rust along its foot
            for s in (1, -1):
                quad = [(a + .02, -.029 if s > 0 else .009, .03), (a + w - .02, -.029 if s > 0 else .009, .03), (a + w - .06, -.029 if s > 0 else .009, .20 + rng.uniform(0, .15)), (a + .10, -.029 if s > 0 else .009, .12)]
                part.face(quad if s > 0 else quad[::-1], "wood_lt")
    for x in (-long / 2 + .04, long / 2 - .04):
        bar(part, (x, .05, 0), (x, .05, tall + .10), .035, "wood_dk")
    for z in (.45, tall - .35):
        bar(part, (-long / 2, .05, z), (long / 2, .05, z), .028, "wood")
    return part


def clothesline(long=4.4, seed=0):
    """Sheets that somebody washed and hung between two posts, still there."""
    part, rng = Part(), random.Random(seed)
    for x in (-long / 2, long / 2):
        bar(part, (x, 0, -.02), (x, 0, 2.05), .04, "wood")
        bar(part, (x, -.35, 1.98), (x, .35, 1.98), .025, "wood_dk")
    for y in (-.28, .28):
        for k in range(6):
            a, b = (-long / 2 + long * (k + s) / 6 for s in (0, 1))
            sag = lambda x: 2.0 - .10 * (1 - (2 * x / long) ** 2)
            bar(part, (a, y, sag(a)), (b, y, sag(b)), .006, "ink")
    for y, x, w, h, color in ((-.28, -1.25, 1.35, 1.30, "plate"), (-.28, .55, 1.25, 1.15, "aguamarina"), (.28, -.35, 1.5, 1.35, "wool_lt"), (.28, 1.45, .80, .62, "plate")):
        top, n = 1.915, 5
        for k in range(n):
            a, b = x - w / 2 + w * k / n, x - w / 2 + w * (k + 1) / n
            ya, yb = y + .05 * math.sin(k * 1.9), y + .05 * math.sin((k + 1) * 1.9)
            low = top - h + rng.uniform(-.03, .03)
            quad = [(a, ya, low), (b, yb, low), (b, y, top), (a, y, top)]
            part.face(quad, color)
            part.face([(p, q + .004, r) for p, q, r in quad[::-1]], color)
    return part
