"""Flat 501 of the tower: the home of a night nurse who went to a shift and never came back.

It is flat 502 mirrored, x -> 8.90 - x, in the axes of apartamento.py (metres, Z up, street
towards -Y, floor at z = 0), with one large bedroom and its dressing area where 502 has
Lucia's room and the father's corner. torre.py owns the front door: its leaf, the lining of
the opening and the casing towards the hallway; this file begins at the inside face of that
wall. Its node `hull_501` has to go when this file is loaded.

Every name carries 501, so that the file can share a scene with the others. Rooms are
separate objects (`shell_501`, `kitchen_501`...); `door_501_*` turn about their own origin by
the `open` degrees of their extras; `spot_501_*` and `light_501_*` are marks.

Run: Blender --background --factory-startup --python apto_501.py [-- look DIR VIEW... | -- preview]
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
import casas_abiertas as casas
import kit
import torre
from apartamento import (CEIL, LINE, UP, V, Part, at, block, ceiling, chequer, corner, doorway, drape, dress, face_of, flat, heart, hole, hollow, knob, leaf, quad,
                         rod, round_points, sheet, spin, star, trim, wall, window)
from casas_abiertas import soft
from kit import GLASS, GLOW, frame, text

# -- plan -------------------------------------------------------------------
M = torre.MIRROR
across = lambda o: (M - o[1], M - o[0], *o[2:])
X0, X1, Y0, Y1 = M - apto.X1, M - apto.X0, apto.Y0, apto.Y1          # 4.53 .. 11.60, -2.80 .. 3.10
BX, LX = M - apto.RX0, M - apto.LX                                   # bedroom | living room and bathroom: 6.96, 7.08
PS, PN, PF = apto.PS, apto.PN, apto.PF                               # free-standing wall; far side of the passage
FREE = (M - apto.FREE[1], M - apto.FREE[0])
BATH0, BATH1, BY0 = LX, M - apto.BX0, apto.BY0                       # bathroom: 7.08 .. 8.36
NX, NOOK = M - apto.NX, apto.NOOK                                    # study nook: 8.48, 1.60
LX0, QX, LY0 = M - apto.LX0, M - apto.QX, apto.LY0                   # laundry: inside of its doors 9.40, hall side 9.52
KX = M - apto.KX                                                     # edge of the kitchen's tiles: 10.38
HULL = (Y1 + apto.HALL) / 2

FRONT = torre.D501
WINDOW, TABLE_WINDOW, ROOM_WINDOW = (across(o) for o in apto.WINDOWS)
ROPAS = apto.ROPAS
BATH = (7.16, 8.00, 2.12)
ALCOBA = (.06, .97, 2.12)                                            # along y, across the end of the passage
OPENINGS = (WINDOW, TABLE_WINDOW, FRONT, ROPAS, ALCOBA)

MIST, LILA = ("glass_lt", "wall_white"), ("lila", "canvas")
SKIRT, BAND = "plate", "aguamarina"

LIVING_W, EAST = face_of((LX, Y0), (LX, PF)), face_of((X1, Y1), (X1, Y0))
SCREEN_S, SCREEN_N = face_of((FREE[0], PS), (FREE[1], PS)), face_of((FREE[1], PN), (FREE[0], PN))
NOOK_N, NOOK_W = face_of((NX, NOOK), (QX, NOOK)), face_of((NX, PF), (NX, NOOK))
BED_W, BED_N, BED_E = face_of((X0, Y0), (X0, Y1)), face_of((X0, Y1), (BX, Y1)), face_of((BX, Y1), (BX, Y0))
on = lambda wall_, u, v, n=0.0, turn=0.0: wall_ @ Matrix.Translation((u, v, n)) @ spin(turn)
on_east = lambda y, z, n=0.0, turn=0.0: on(EAST, Y1 - y, z, n, turn)
east = lambda y, z=0.0: at(X1 - .008, y, z, -90)                     # furniture against the kitchen's wall
rect = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]


# -- helpers ------------------------------------------------------------------
def recolor(p, **tones):
    """Exchange palette colours in a finished part."""
    table = {kit.NAMES.index(a): kit.NAMES.index(b) for a, b in tones.items()}
    for f in p.bm.faces:
        f[p.color] = table.get(f[p.color], f[p.color])
    return p


def planks(p, rects, rng, z=0.0, wide=.150, colors=("plank", "plank_lt", "plank", "cover", "plank_lt")):
    """Laminate of a later owner: long boards along x, laid with random joints."""
    y0, y1 = min(r[2] for r in rects), max(r[3] for r in rects)
    x0, x1 = min(r[0] for r in rects), max(r[1] for r in rects)
    for a, b, c, d in rects:
        quad(p, [(a, c, z - .006), (b, c, z - .006), (b, d, z - .006), (a, d, z - .006)], "plank_dk", UP)
    n, k = round((y1 - y0) / wide), .0025
    for j in range(n):
        lo, hi = y0 + (y1 - y0) * j / n + k, y0 + (y1 - y0) * (j + 1) / n - k
        x = x0 - rng.uniform(0, .8)
        while x < x1:
            end = x + rng.uniform(.75, 1.15)
            tone = rng.choice(colors)
            for a, b, c, d in rects:
                u, v, s, t = max(x + k, a), min(end - k, b), max(lo, c), min(hi, d)
                if v - u > .004 and t - s > .004:
                    quad(p, [(u, s, z), (v, s, z), (v, t, z), (u, t, z)], tone, UP)
            x = end


def twice(p, make):
    """Cloth and leaves have no thickness: draw them from both sides."""
    q, back = Part(), Part()
    make(q)
    back.add(q)
    kit.bmesh.ops.reverse_faces(back.bm, faces=back.bm.faces[:])
    p.add(q)
    p.add(back)


def pole(p, seen, u0, u1, v, n, r):
    """Curtain rod with a bracket at each end and a knob."""
    rod(p, [seen @ V((u0, v, n)), seen @ V((u1, v, n))], r, "plank", 6)
    for u, s in ((u0, 1), (u1, -1)):
        p.box((.016, .016, n), seen @ V((u + s * .035, v, n / 2)), "plank_dk", turn=seen.to_3x3())
        p.box((.034, .034, .034), seen @ V((u, v, n)), "yellow", .010, turn=seen.to_3x3())


def framed(w, h, wood="plate", paper="canvas", rim=.026):
    """Thin frame in (u, v, n); the caller paints on n = .010."""
    p = Part()
    p.box((w, h, .008), (0, 0, .004), paper)
    for s in (-1, 1):
        p.box((rim, h + rim, .022), (s * w / 2, 0, .011), wood)
        p.box((w - rim, rim, .022), (0, s * h / 2, .011), wood)
    return p


def note(w, h, lines, paper="paper", ink="wool_blue", tall=.030, ticks=(), gap=1.62, pin="canvas_red"):
    """Handwritten sheet in (u, v, n), stuck with a round magnet."""
    p = Part()
    flat(p, Matrix(), rect(-w / 2, w / 2, -h / 2, h / 2), paper, .002)
    top = h / 2 - tall * (1.35 if pin else 1.1) - (.012 if pin else 0)
    for i, words in enumerate(lines):
        v = top - i * tall * gap
        text(p, words, tall, Matrix.Translation((.012 if ticks and i else 0, v, 0)), ink, 1.3, lift=.0032)
        if i in ticks:
            u = -w / 2 + .024
            for a, b in (((u - .008, v + .002), (u - .002, v - .008)), ((u - .002, v - .008), (u + .012, v + .014))):
                d = V((a[1] - b[1], b[0] - a[0], 0)).normalized() * .0022
                flat(p, Matrix(), [(a[0] - d.x, a[1] - d.y), (b[0] - d.x, b[1] - d.y), (b[0] + d.x, b[1] + d.y), (a[0] + d.x, a[1] + d.y)], "canvas_red", .0040)
    if pin:
        p.lathe([(.013, .002), (.011, .010), (0, .011)], 7, (0, h / 2 - .016, 0), pin, caps=(False, False))
    return p


def withered(p, place, h, r, rng, stems=6, tones=("wool", "cover_dk", "wool_lt", "adobe_dk", "leaf_dk"), leafy=True):
    """What is left of a plant after weeks without water: stems bent over, curled leaves."""
    for i in range(stems):
        a = math.tau * i / stems + rng.uniform(-.35, .35)
        out, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        top, reach = h * rng.uniform(.7, 1.1), r * rng.uniform(.8, 1.25)
        path = [V((0, 0, 0)) + out * .012, out * reach * .35 + UP * top, out * reach * .85 + UP * top * .82, out * reach * 1.05 + UP * top * .35]
        rod(p, [place @ q for q in path], .0042, "wool", 3)
        if not leafy:
            continue
        for t, k in ((1, .8), (2, 1.0), (3, 1.1)):
            foot = path[t]
            for s in (-1, 1) if t < 3 else (0,):
                tip = foot + (out * .35 + side * s).normalized() * r * .42 * k - UP * r * .40 * k
                mid = foot.lerp(tip, .5) + UP * r * .06
                w = (out if s else side) * r * .13
                blade, tone = [place @ q for q in (foot, mid - w, tip, mid + w)], rng.choice(tones)
                p.face(blade, tone)
                p.face(blade[::-1], tone)


def potted(kind, rng, r=.085, h=.13, pot="plate", dark="wall_white_dk"):
    p = Part()
    p.lathe([(r * .72, 0), (r, h), (r * .88, h), (r * .86, h * .86)], 8, (0, 0, 0), pot, colors=[pot, dark, dark], caps=(True, False))
    p.lathe([(r * .87, h * .87), (0, h * .89)], 8, (0, 0, 0), "wood_dk", caps=(False, False))
    if kind:
        withered(p, Matrix.Translation((0, 0, h * .85)), *kind[:2], rng, kind[2])
    return p


def cactus():
    """The only plant of the house that is still alive, and it knows it."""
    p = Part()
    p.lathe([(.055, 0), (.078, .10), (.084, .10), (.084, .125), (.070, .125), (.068, .112)], 8, (0, 0, 0), "tile_c", colors=["clay", "tile_c", "tile_c", "tile_c", "clay"], caps=(True, False))
    p.lathe([(.069, .113), (0, .115)], 8, (0, 0, 0), "adobe_dk", caps=(False, False))
    p.lathe([(.040, .10), (.055, .16), (.057, .28), (.044, .345), (0, .365)], 8, (0, 0, 0), "hill_a", caps=(False, False))
    for s, z in ((1, .20), (-1, .235)):
        p.lathe([(.021, 0), (.025, .03), (.024, .075), (0, .098)], 6, (s * .088, 0, z), "hill_c", caps=(True, False))
        rod(p, [(s * .045, 0, z - .002), (s * .088, 0, z + .012)], .019, "hill_c", 6)
    for i in range(16):
        a, z = math.tau * i * .3820, .15 + .012 * i
        m = frame((.0565 * math.cos(a), .0565 * math.sin(a), z), (-math.sin(a), math.cos(a), 0), UP)
        flat(p, m, [(-.007, -.002), (.007, -.002), (0, .008)], "canvas", .001)
    # A vueltiao hat the size of a saucer.
    p.lathe([(.098, .352), (.102, .358), (.050, .350), (.044, .395), (.030, .402), (0, .398)], 10, (0, 0, 0), "canvas", colors=["ink", "canvas", "ink", "canvas", "ink"], caps=(True, False))
    rod(p, [(.050, -.045, .10), (.054, -.062, .28)], .004, "plank_lt", 4)
    m = frame((.050, -.070, .262), (1, 0, .05), UP)
    p.box((.150, .060, .004), m @ V((0, 0, 0)), "paper", turn=m.to_3x3())
    text(p, "AQUÍ SIGO", .021, m, "canvas_red", 1.3, 1.5, lift=.0030)
    return p


# -- the house itself --------------------------------------------------------------
def shell():
    """Living room, passage, hall and nook: floors, walls, ceilings and the hull."""
    p, rng = Part(), random.Random(501)
    planks(p, [(LX, X1, Y0, PN), (LX, KX, PN, PF), (QX, KX, PF, Y1), (NX, QX, PF, NOOK)], rng)
    quad(p, [(KX, PN, -.006), (X1, PN, -.006), (X1, Y1, -.006), (KX, Y1, -.006)], "stone", UP)
    chequer(p, KX, X1, PN, Y1, ("plate", "wall_green"), .305)
    quad(p, [(KX - .012, PN, .003), (KX + .012, PN, .003), (KX + .012, Y1, .003), (KX - .012, Y1, .003)], "chrome", UP)
    for a in ((LX, X1, Y0, PS), (LX, X1, PS, PF), (QX, X1, PF, Y1), (NX, QX, PF, NOOK)):
        ceiling(p, *a, color="canvas")
    south, north = ((X1, Y0), (LX, Y0)), ((QX, Y1), (X1, Y1))
    for run, openings in ((south, [WINDOW, TABLE_WINDOW]), (((LX, Y0), (LX, PF)), [ALCOBA]), (((LX, PF), (NX, PF)), [BATH]), (((NX, PF), (NX, NOOK)), []), (((NX, NOOK), (QX, NOOK)), []),
                          (((QX, NOOK), (QX, Y1)), [ROPAS]), (north, [FRONT]), (((X1, Y1), (X1, Y0)), []),
                          (((FREE[0], PS), (FREE[1], PS)), None), (((FREE[1], PN), (FREE[0], PN)), None), (((FREE[0], PN), (FREE[0], PS)), None), (((FREE[1], PS), (FREE[1], PN)), None)):
        holes = [hole(*run, o) for o in openings or []]
        wall(p, *run, MIST, holes, room=OPENINGS)
        if openings is not None:
            dress(p, *run, holes, SKIRT, BAND)
    for z0, z1, out, color in ((0, .14, .022, SKIRT), (LINE - .025, LINE + .025, .010, BAND), (CEIL - .07, CEIL - .001, .040, "plate")):
        block(p, (FREE[0] - out, FREE[1] + out), (PS - out, PN + out), (z0, z1), color, .005)
    for spot in ((NX, PF, 1, -1), (QX, NOOK, 1, -1)):
        corner(p, *spot, SKIRT, BAND)

    # The front door is the tower's: only the casing on this side of its opening.
    a, b, top = FRONT
    ns = (Y1 - .026, Y1 + .020)
    for xs, zs in (((a - .09, a + .004), (0, top + .09)), ((b - .004, b + .09), (0, top + .09)), ((a + .004, b - .004), (top - .004, top + .09))):
        block(p, xs, ns, zs, "wood", .007)
    doorway(p, (None, p), "x", BX, LX, ALCOBA, "plate", stop=(BX + .054, BX + .076), rim=.07)
    doorway(p, (None, p), "x", LX0, QX, ROPAS, "plate")
    doorway(p, (p, None), "y", PF, BY0, BATH, "plate", stop=(BY0 - .078, BY0 - .054), rim=.08)

    # Windows: whole panes, linen curtains; half of the wide one is drawn, as she left it.
    seen, u = face_of(*south), lambda x: X1 - x
    window(p, seen, hole(*south, WINDOW), metal="plate")
    window(p, seen, hole(*south, TABLE_WINDOW), 2, metal="plate")
    x0, x1 = WINDOW[:2]
    linen = ("canvas", "wall_white", "yellow_lt", "canvas", "wall_white")
    pole(p, seen, u(x1 + .10), u(x0 - .10), 2.235, .085, .012)
    twice(p, lambda q: drape(q, seen, (u(x0 + .84), u(x0 - .06)), (2.225, .62), .085, linen, 15, .026, .04))
    twice(p, lambda q: drape(q, seen, (u(x1 + .06), u(x1 - .18)), (2.225, .62), .085, linen, 6, .028, .16))
    a, b = TABLE_WINDOW[:2]
    pole(p, seen, u(b + .10), u(a - .10), 2.235, .070, .010)
    twice(p, lambda q: drape(q, seen, (u(b + .07), u(b - .17)), (2.225, .84), .070, linen, 6, .024, .20))
    twice(p, lambda q: drape(q, seen, (u(a - .07), u(a + .17)), (2.225, .84), .070, linen[::-1], 6, .024, .20))

    # Switches, and the ceiling lamps: a paper globe in the passage and one over the sofa.
    for m in (on(SCREEN_N, .16, 1.22), on(NOOK_N, .98, 1.22), on(LIVING_W, PS - Y0 - .10, 1.22)):
        p.box((.075, .115, .008), m @ V((0, 0, .004)), "plate", turn=m.to_3x3())
        p.box((.030, .050, .008), m @ V((0, 0, .010)), "canvas", turn=m.to_3x3())
    globe(p, *GLOBE, True)
    globe(p, 9.90, -1.30, False)
    skin(p)
    return p


GLOBE = (8.20, .545)


def globe(p, x, y, lit, r=.17, drop=.10):
    """Rice paper lamp."""
    rod(p, [(x, y, CEIL), (x, y, CEIL - drop)], .006, "ink", 4)
    z = CEIL - drop - r * .92
    p.lathe([(r * .34, r * .92), (r * .78, r * .60), (r, 0), (r * .78, -r * .60), (r * .34, -r * .92)], 10, (x, y, z), "lamp" if lit else "canvas", slot=GLOW if lit else 0, colors=None if lit else ["canvas", "plate", "plate", "canvas"])


def skin(p):
    """Dark hull behind the rooms, pierced by the windows and the front door."""
    x0, x1, y0, y1, z0, z1 = X0 - .072, X1 + .08, Y0 - apto.STREET + .008, HULL, -apto.SLAB / 2, CEIL + apto.SLAB / 2
    for y, color, openings in ((y0, "clay", (WINDOW, TABLE_WINDOW, ROOM_WINDOW)), (y1, "inside", [(FRONT[0], FRONT[1], 0, FRONT[2])])):
        q = Part()
        quad(q, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], color, (0, y, 0))
        for a, b, c, d in openings:
            gone = q.cut(q.bm.faces[:], [(a, c), (b, c), (b, d), (a, d)], "Y")
            kit.bmesh.ops.delete(q.bm, geom=gone, context="FACES_ONLY")
        p.add(q)
    for x, look in ((x0, -1), (x1, 1)):
        quad(p, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], "inside", (look, 0, 0))
    for z, look in ((z0, -UP), (z1, UP)):
        quad(p, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "inside", look)


# -- kitchen --------------------------------------------------------------------
# Along the east wall, from the street to the entrance: bar, stove, counter, fridge, bench.
STOVE_Y, COUNTER_Y, FRIDGE_Y, BENCH_Y = .755, (1.035, 1.945), 2.290, 2.830
FRIDGE = (.56, .56, 1.66)
LAMP = (10.98, .235)
CUP, HIGH = (.78, .30, .68), 1.42                                     # wall cabinet over the counter, and its foot
CUP_X = .055                                                         # off the middle of the counter, so that its leaf clears the fridge's door


def bar():
    """Low wall with a thick wooden top; the coffee she did not finish is still on it."""
    p = Part()
    block(p, (KX + .05, X1), (.14, .26), (0, .93), "wall_white", .008)
    block(p, (KX + .045, X1), (.13, .27), (0, .10), "plate", .005)
    block(p, (KX, X1), (0, .47), (.93, .985), "plank_lt", .014)
    look = face_of((KX + .05, .14), (X1, .14))
    n = 9
    side = (X1 - KX - .05) / n
    for i in range(n):
        for j in range(2):
            u, v, k = side * (i + .5), .63 + side * (j + .5), side / 2 - .004
            flat(p, look, rect(u - k, u + k, v - k, v + k), ("plate", "yellow_lt", "plate", "aguamarina")[(i + 2 * j) % 4], .004)
    z = .985
    p.add(mug("yellow", "yellow"), at(10.72, .16, z, 200))
    # The plate with half an almojabana, a folded napkin and the page of a sudoku.
    p.add(casas.dish(.105, "plate"), at(10.94, .20, z))
    p.lathe([(.040, .010), (.050, .024), (.040, .044), (0, .050)], 8, (10.93, .20, z), "arepa", colors=["arepa_dk", "arepa", "arepa"], caps=(False, False))
    p.box((.042, .070, .040), (10.968, .205, z + .031), "canvas", turn=Matrix.Rotation(.25, 3, "Z"))
    for x, y in ((11.02, .15), (10.86, .13), (10.90, .29)):
        p.box((.012, .010, .006), (x, y, z + .018 if x < 10.95 and y > .2 else z + .004), "arepa", turn=Matrix.Rotation(x * 9, 3, "Z"))
    p.add(sudoku(), at(10.55, .28, z, 172))
    # Fruit bowl: two bananas gone black and a lemon like a stone.
    p.lathe([(.060, 0), (.120, .050), (.135, .075), (.125, .075), (.055, .012), (0, .010)], 10, (11.36, .24, z), "aguamarina", colors=["aguamarina", "aguamarina", "plate", "glass_lt", "glass_lt"], caps=(True, False))
    for k in (0, .035):
        path = [(11.36 + .085 * math.cos(a), .225 + k + .05 * math.sin(a) * .4, z + .055 + .030 * abs(math.cos(a))) for a in (2.9, 2.2, 1.57, .9, .25)]
        rod(p, path, .017, "wool_dk", 5)
    p.lathe([(0, -.026), (.022, -.012), (.024, .010), (0, .032)], 6, (11.40, .185, z + .062), "wall_ochre_dk", caps=(False, False))
    return p


def sudoku():
    p = Part()
    p.box((.17, .23, .008), (0, 0, .004), "paper")
    m = Matrix.Translation((0, .025, .0085))
    flat(p, m, rect(-.072, .072, -.072, .072), "ink", .0004)
    for i in range(3):
        for j in range(3):
            flat(p, m, rect(-.069 + i * .0465, -.069 + i * .0465 + .0445, -.069 + j * .0465, -.069 + j * .0465 + .0445), "plate", .0010)
    rng = random.Random(9)
    for i in range(9):
        for j in range(9):
            if rng.random() < .34:
                text(p, str(rng.choice((1, 2, 3, 4, 5, 7, 8))), .0100, m @ Matrix.Translation((-.0615 + i * .01535, -.0615 + j * .01535, 0)), "ink" if rng.random() < .5 else "wool_blue", 1.4, lift=.0016)
    text(p, "SUDOKU", .020, Matrix.Translation((0, -.083, .0085)), "canvas_red", 1.5, lift=.0005)
    p.box((.009, .150, .009), (.055, -.010, .0145), "aguamarina", turn=Matrix.Rotation(-.55, 3, "Z"))
    return p


def mug(color="plate", rim="plate"):
    p = apto.mug(color, rim)
    p.lathe([(.032, .0625), (0, .0627)], 9, (0, 0, 0), "shoe_sole", caps=(False, False))
    return p


def high_stool():
    p = Part()
    for i in range(4):
        a = math.tau * (i + .5) / 4
        c, s = math.cos(a), math.sin(a)
        ring = lambda r, z, k: [(c * r + x * k, s * r + y * k, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        p.loft([ring(.160, 0, .014), ring(.110, .655, .017)], "plank_lt")
    rod(p, [(.146 * math.cos(math.tau * (i + .5) / 4), .146 * math.sin(math.tau * (i + .5) / 4), .22) for i in range(4)], .010, "plank", 4, closed=True)
    p.lathe([(.150, .650), (.165, .668), (.165, .690), (.140, .702)], 10, (0, 0, 0), "yellow")
    return p


def moka():
    """Coffee pot of eight sides, the hardest worker of the house."""
    p = Part()
    p.lathe([(.052, 0), (.046, .070), (.034, .082), (.046, .150), (.043, .158), (0, .178)], 8, (0, 0, 0), "steel", colors=["steel_dk", "ink", "steel", "steel_dk", "steel"], caps=(True, False))
    p.lathe([(.010, .172), (.012, .192), (0, .198)], 6, (0, 0, 0), "ink", caps=(False, False))
    rod(p, [(.040, 0, .148), (.088, 0, .146), (.082, 0, .078)], .009, "ink", 4)
    p.loft([[(-.040, -.016, .150), (-.040, .016, .150), (-.038, 0, .118)], [(-.066, -.003, .156), (-.066, .003, .156), (-.062, 0, .150)]], "steel")
    return p


def kitchen():
    p = Part()
    p.add(bar())
    p.add(high_stool(), at(10.76, -.025, 0, 20))
    p.add(high_stool(), at(11.24, -.035, 0, -8))
    bell(p, *LAMP, 1.93)

    p.add(casas.stove(.54, .56, "wall_white"), east(STOVE_Y))
    p.add(moka(), east(STOVE_Y) @ at(-.13, -.41, .888, 215))
    grill = east(STOVE_Y) @ at(.13, -.17, .888)
    for i in range(6):                                                   # wire grill for arepas
        p.box((.200, .005, .005), grill @ V((0, -.075 + i * .030, .004)), "steel", turn=grill.to_3x3())
    for s in (-1, 1):
        p.box((.006, .170, .006), grill @ V((s * .100, 0, .004)), "steel_dk", turn=grill.to_3x3())
    rod(p, [grill @ V(q) for q in ((0, -.085, .004), (0, -.20, .012))], .006, "steel_dk", 4)

    c0, c1 = COUNTER_Y
    w, mid = c1 - c0, (c0 + c1) / 2
    k = east(mid)                                                        # local x runs towards the street
    p.add(casas.counter(w - .02, .58, .88, .10, "plank_lt", "wall_white", ("aguamarina",), True), k)
    # Glazed tiles from the bar to the fridge, with a yellow lozenge now and then.
    look = on(EAST, Y1, 0)
    a, b = -c1, -.03
    flat(p, look, rect(a, b, .885, HIGH), "stone_lt", .004)
    n, m = 14, 4
    du, dv = (b - a) / n, (HIGH - .885) / m
    for i in range(n):
        for j in range(m):
            u, v = a + du * (i + .5), .885 + dv * (j + .5)
            flat(p, look, rect(u - du / 2 + .003, u + du / 2 - .003, v - dv / 2 + .003, v + dv / 2 - .003), "plate", .006)
            if (i + 2 * j) % 4 == 0:
                flat(p, look, [(u - du * .34, v), (u, v - dv * .34), (u + du * .34, v), (u, v + dv * .34)], "yellow_lt" if (i + j) % 3 else "aguamarina", .0072)
    block(p, (X1 - .014, X1), (.03, c1), (HIGH, HIGH + .022), "aguamarina")

    # Washed and left to dry: one plate, one cup, one fork.
    z = .88
    r = k @ at(-.255, -.30, z)
    p.box((.30, .34, .010), r @ V((0, 0, .005)), "glass_lt", turn=r.to_3x3())
    for i in range(7):
        p.box((.250, .006, .060 if i % 2 else .050), r @ V((0, -.12 + i * .032, .036)), "chrome", turn=r.to_3x3())
    p.lathe([(0, 0), (.060, .003), (.100, .016), (.096, .020), (0, .007)], 10, r @ V((.030, .030, .112)), "plate", axis="Y", caps=(False, False), turn=(r.to_3x3() @ Matrix.Rotation(.16, 3, "X")))
    p.add(mug("rosado", "plate"), r @ Matrix.Translation((-.085, .115, .092)) @ spin(180, "X"))
    p.box((.012, .006, .170), r @ V((.115, -.105, .095)), "steel", turn=(r.to_3x3() @ Matrix.Rotation(.12, 3, "Y")))
    p.box((.024, .006, .045), r @ V((.128, -.105, .190)), "steel", turn=(r.to_3x3() @ Matrix.Rotation(.12, 3, "Y")))
    # Dish cloth folded over the edge, soap in a pump.
    for a, b, c, d in ((-.585, -.585, z - .22, z), (-.585, -.42, z + .002, z + .002)):
        q = [k @ V((x, y, zz)) for x, y, zz in (((.26, a, c), (.40, a, c), (.40, b, d), (.26, b, d)) if a != b else ((.26, a - .006, c), (.40, a - .006, c), (.40, a - .006, d + .002), (.26, a - .006, d + .002)))]
        quad(p, q, "rosado", (0, 0, 1) if a != b else (-1, 0, 0))
    p.lathe([(.026, 0), (.028, .010), (.028, .090), (.010, .108)], 7, k @ V((.385, -.075, z)), "yellow_lt", colors=["yellow_lt", "yellow_lt", "plate"])
    p.box((.010, .040, .010), k @ V((.385, -.090, z + .135)), "plate", turn=k.to_3x3())
    p.box((.008, .008, .030), k @ V((.385, -.075, z + .120)), "plate", turn=k.to_3x3())

    # Wall cabinet; its leaves are separate. Inside, somebody who labels everything.
    cup = Part()
    cup.add(hollow(CUP[0], CUP[1], CUP[2], .022, "wall_white", "canvas", .006))
    block(cup, (-CUP[0] / 2 + .022, CUP[0] / 2 - .022), (-CUP[1] + .02, -.022), (.335, .352), "plate")
    for i, (c, words) in enumerate((("wall_ochre", "CAFÉ"), ("canvas", "ARROZ"), ("tile_d", "LENTEJA"))):
        x = -.290 + i * .150
        cup.lathe([(.064, .353), (.064, .500)], 8, (x, -.125, 0), "glass_lt", colors=["glass_lt"], caps=(False, False))
        cup.lathe([(.060, .354), (.060, .354 + (.030, .085, .060)[i])], 8, (x, -.125, 0), c, caps=(False, True))
        cup.lathe([(.067, .500), (.067, .530)], 8, (x, -.125, 0), "aguamarina")
        cup.box((.100, .020, .040), (x, -.1805, .420), "plate")
        text(cup, words, .017 if len(words) < 6 else .013, frame((x, -.1905, .420), (1, 0, 0), UP), "ink", 1.3, lift=.0022)
    for i in range(3):
        cup.add(casas.dish(.095, "plate"), at(.235, -.15, .353 + .013 * i))
    casas.goods(cup, .06, .34, -.15, .022, random.Random(2), .12, (.10, .19), ("canvas_red", "yellow", "cart_green"), cans=.6)
    p.add(cup, k @ Matrix.Translation((CUP_X, 0, HIGH + .022)))
    # Over the stove: a shelf with spices; over it, the clock that stopped at ten past seven.
    p.add(recolor(casas.shelf(.52, .17), wood_lt="plank_lt", wood="plank"), east(STOVE_Y, 1.72))
    casas.goods(q := Part(), -.23, .22, -.09, 0, random.Random(8), .07, (.07, .13), ("yellow_lt", "tile_c", "leaf", "canvas_red"), gap=.018, cans=.8)
    p.add(q, east(STOVE_Y, 1.72))
    p.add(recolor(casas.clock("yellow", 7.17)), on_east(-.52, 1.96))

    p.add(fridge_body(), FRIDGE_AT)
    p.add(entrance())
    return p


def bell(p, x, y, low):
    """Enamel pendant, lit: she forgot to switch it off."""
    rod(p, [(x, y, CEIL), (x, y, low + .21)], .006, "ink", 4)
    p.lathe([(.042, CEIL - .02 - low), (.042, CEIL - low)], 8, (x, y, low), "plate")
    p.lathe([(.022, .22), (.045, .185), (.105, .120), (.165, 0)], 12, (x, y, low), "yellow", caps=(True, False))
    inner = p.lathe([(.163, 0), (.103, .117), (.040, .178)], 12, (x, y, low), "canvas", caps=(False, False))
    kit.bmesh.ops.reverse_faces(p.bm, faces=[f for f in inner if f.is_valid])
    p.lathe([(0, .012), (.032, .036), (.036, .062), (.020, .110), (.016, .215)], 8, (x, y, low), "lamp", slot=GLOW, caps=(False, False))


FRIDGE_AT = east(FRIDGE_Y)


def fridge_body():
    """Round-shouldered and mint green. Inside, a week cooked in advance."""
    w, d, h = FRIDGE
    p = Part()
    p.add(hollow(w, d - .055, h - .05, .045, "aguamarina", "plate", .030, 2), Matrix.Translation((0, 0, .05)))
    for x in (-1, 1):
        p.box((.05, .40, .05), (x * (w / 2 - .06), -d / 2, .026), "ink")
    for z in (.44, .76, 1.14):
        block(p, (-w / 2 + .046, w / 2 - .046), (-d + .10, -.05), (z, z + .010), "glass_lt")
    for i, (words, c) in enumerate((("JUE", "wall_ochre"), ("VIE", "zocalo_red"), ("SÁB", "leaf"))):
        z = 1.150 + .068 * i
        p.box((.170, .200, .050), (-.105, -.24, z + .025), "glass_lt", taper=(1.04, 1.04))
        p.box((.186, .216, .014), (-.105, -.24, z + .057), c)
        m = frame((-.105, -.3445, z + .025), (1, 0, 0), UP)
        flat(p, m, rect(-.045, .045, -.017, .017), "plate", .001)
        text(p, words, .024, m, "ink", 1.3, lift=.0020)
    p.lathe([(.036, 0), (.036, .13), (.018, .17), (.018, .20)], 8, (.13, -.20, 1.15), "plate", colors=["plate", "plate", "canvas_red"])
    p.lathe([(0, 0), (.024, .010), (.028, .028), (.016, .046), (0, .048)], 7, (.12, -.33, .770), "leaf", caps=(False, False))
    block(p, (-w / 2 + .06, w / 2 - .06), (-d + .13, -.07), (.10, .28), "glass_lt", .008)
    return p


def fridge_door():
    """In the fridge's own space, with the hinge on the side of the counter."""
    w, d, h = FRIDGE
    p = Part()
    y0, y1 = -d, -d + .052
    block(p, (-w / 2, w / 2), (y0, y1), (.075, h), "aguamarina", .024, segments=2)
    rod(p, [(-w / 2 + .055, y0 + .008, .86), (-w / 2 + .055, y0 - .034, .89), (-w / 2 + .055, y0 - .034, 1.17), (-w / 2 + .055, y0 + .008, 1.20)], .012, "chrome", 6)
    block(p, (-w / 2 + .05, w / 2 - .05), (y1 - .002, y1 + .050), (.24, .34), "plate", .006)
    m = frame((0, y0, 0), (1, 0, 0), UP)
    p.add(note(.19, .22, ("COMPRAR", "CAFÉ", "CAFÉ", "CAFÉ"), "yellow_lt", "ink", .022, (1, 2), 1.70), on(m, .090, 1.36, 0, -3))
    p.add(note(.13, .13, ("PAGAR LUZ",), "plate", "canvas_red", .016), on(m, -.115, 1.42, 0, 4))
    for u, v, c in ((-.13, 1.265, "flower_pink"), (.02, 1.18, "yellow")):
        flat(p, on(m, u, v), heart(0, 0, .026) if c == "flower_pink" else star(0, 0, .030), c, .004)
    # A postcard: sea and a palm tree.
    q = on(m, .13, 1.08, 0, 5)
    for a, b, c in ((-.045, -.022, "arepa"), (-.022, .012, "aguamarina"), (.012, .045, "wall_blue")):
        flat(p, q, rect(-.070, .070, a, b), c, .002)
    p.lathe([(.010, .002), (.009, .009), (0, .010)], 6, q @ V((0, .036, 0)), "canvas_red", turn=q.to_3x3(), caps=(False, False))
    return p, (w / 2, y1, 0)


def cabinet_door(side, w, h, d, z, colors, front="wall_white"):
    """Leaf of a cabinet whose back is at y = 0; `side` -1 is the left one as one faces it."""
    q = Part()
    q.box((w - .006, h - .006, .020), (w / 2, h / 2, 0), colors[0])
    flat(q, Matrix(), rect(.045, w - .045, .045, h - .045), colors[1], .0105)
    q.lathe([(.007, .009), (.016, .018), (.014, .030), (0, .032)], 7, (w - .035, h * .5 if h > 1.2 else .09, 0), "yellow" if h < 1.2 else "chrome", caps=(False, False))
    return q


def alacena(side):
    w, d, h = CUP
    q = cabinet_door(side, w / 2 - .002, h, d, HIGH, ("aguamarina", "wall_white"))
    p = Part()
    m = frame((side * w / 2, -d - .011, 0), (1, 0, 0), UP)
    p.add(q, m if side < 0 else m @ Matrix.Diagonal((-1, 1, 1, 1)))
    return p, (side * w / 2, -d - .001, 0)


# -- entrance
def clog(color="plate", k=1.0):
    """White work clog, closed in front and open behind."""
    p = Part()
    ring = lambda z, x, y0, y1: [(-x * .6 * k, y0 * k, z * k), (x * .6 * k, y0 * k, z * k), (x * k, (y0 + .07) * k, z * k), (x * .82 * k, y1 * k, z * k), (-x * .82 * k, y1 * k, z * k), (-x * k, (y0 + .07) * k, z * k)]
    p.loft([ring(0, .042, -.135, .110), ring(.030, .044, -.138, .112)], "wall_white_dk")
    upper = lambda z, x, y0, y1: [(-x * .6 * k, y0 * k, z * k), (x * .6 * k, y0 * k, z * k), (x * k, (y0 + .07) * k, z * k), (x * k, y1 * k, z * k), (-x * k, y1 * k, z * k), (-x * k, (y0 + .07) * k, z * k)]
    p.loft([upper(.030, .043, -.136, .020), upper(.060, .039, -.120, .022), upper(.088, .026, -.050, .024)], color)
    p.box((.066 * k, .080 * k, .004), (0, .066 * k, .033 * k), "ink")
    for x in (-.012, .012):
        p.box((.007, .007, .003), (x, -.080 * k, .078 * k), "wall_white_dk", turn=Matrix.Rotation(-.55, 3, "X"))
    return p


def entrance():
    """Shoes off by the door: a bench, her work clogs side by side, an umbrella that stayed."""
    p = Part()
    m = east(BENCH_Y)
    w, d, h = .50, .34, .44
    b = Part()
    for x in (-1, 1):
        for y in (-.025, -d + .025):
            b.box((.040, .040, h - .03), (x * (w / 2 - .02), y, (h - .03) / 2), "plank")
    for i in range(4):
        b.box((w, d / 4 - .008, .030), (0, -d / 8 - i * d / 4, h - .015), "plank_lt")
    for i in range(3):
        b.box((w - .06, d / 3 - .020, .018), (0, -d / 6 - i * d / 3, .15), "plank")
    for x in (-1, 1):
        b.box((.022, d - .06, .022), (x * (w / 2 - .055), -d / 2, .131), "plank_dk")
    p.add(b, m)
    p.box((.30, .26, .045), m @ V((-.04, -d / 2, h + .022)), "flower_pink", .012, turn=m.to_3x3())
    for s in (-1, 1):
        p.add(torre.shoe("aguamarina", "plate", .90), m @ at(-.11 + s * .047, -.16, .160, 3 * s))
        p.add(clog(), m @ at(.05 + s * .056, -d - .13, 0, 4 * s))
    # Pegs: a tote bag with a leaf, the umbrella and a knitted scarf.
    r = on_east(BENCH_Y, 1.62)
    p.box((.48, .075, .020), r @ V((0, 0, .010)), "plank_lt", turn=r.to_3x3())
    for u in (-.17, 0, .17):
        rod(p, [r @ V(q) for q in ((u, 0, .015), (u, .016, .085))], .010, "yellow", 6)
    bag = r @ Matrix.Translation((-.17, 0, 0))
    p.loft([[bag @ V((x, -.20, n)) for x, n in ((-.10, .030), (.10, .030), (.10, .058), (-.10, .058))], [bag @ V((x, -.50, n)) for x, n in ((-.125, .022), (.125, .022), (.125, .085), (-.125, .085))]], "canvas")
    for n in (.032, .056):
        rod(p, [bag @ V(q) for q in ((-.060, -.20, n), (-.018, -.005, .062), (.018, -.005, .062), (.060, -.20, n))], .006, "canvas", 4)
    f = bag @ frame((0, -.36, .0735), (1, 0, 0), (0, 1, -.090))
    flat(p, f, [(-.045, -.050), (.030, -.040), (.052, .045), (-.030, .025)], "cart_green", .003)
    flat(p, f, [(-.052, -.058), (-.046, -.062), (.040, .036), (.036, .040)], "canvas", .0042)
    u = r @ Matrix.Translation((0, 0, 0))
    rod(p, [u @ V(q) for q in ((0, -.060, .050), (-.024, .012, .066), (.024, .012, .066), (.024, -.130, .055))], .010, "ink", 5)
    p.lathe([(.010, 0), (.034, .050), (.028, .42), (.005, .50)], 7, u @ V((.024, -.120, .052)), "flower_pink", turn=(u.to_3x3() @ Matrix.Rotation(math.pi / 2, 3, "X")), colors=["ink", "flower_pink", "ink"])
    s = r @ Matrix.Translation((.17, 0, 0))
    for a, b, long, n in ((-.050, -.004, -.62, .045), (.004, .050, -.50, .062)):
        for i in range(8):
            t0, t1 = .02 + (long - .02) * i / 8, .02 + (long - .02) * (i + 1) / 8
            q = [s @ V((x, v, nn)) for x, v, nn in ((a, t1, n), (b, t1, n), (b, t0, n), (a, t0, n))]
            p.face(q, ("wall_ochre", "canvas")[i % 2])
            p.face([c - (s.to_3x3() @ V((0, 0, .008))) for c in q][::-1], ("wall_ochre", "canvas")[i % 2])
    # A thin mat, below the sweep of the door.
    m = at(sum(FRONT[:2]) / 2 + .06, 2.72, 0, 180)
    p.box((.74, .44, .006), m @ V((0, 0, .003)), "zocalo_blue", turn=m.to_3x3())
    flat(p, m, rect(-.345, .345, -.195, .195), "wall_blue", .0068)
    for i, words in enumerate(("SIN", "ZAPATOS")):
        text(p, words, .105, m @ Matrix.Translation((0, .082 - i * .160, 0)), "canvas", 1.4, lift=.0076)
    return p


# -- living ---------------------------------------------------------------------
SOFA_AT = at(9.15, -2.00, 0, 90)
TV_Y = -2.10
TABLE = (7.49, -2.13)                                                # flush with the wall, under the small window
LOW = (10.235, -1.84)


def sofa(w=1.50, d=.74):
    """Two seats of mustard cloth on a frame of pale wood; back at y = 0."""
    p = Part()
    for x in (-1, 1):
        rod(p, [(x * (w / 2 - .03), -.06, 0), (x * (w / 2 - .03), -.03, .60)], .024, "plank", 4)
        rod(p, [(x * (w / 2 - .03), -d + .06, 0), (x * (w / 2 - .03), -d + .04, .56)], .024, "plank", 4)
        p.box((.075, d - .02, .030), (x * (w / 2 - .035), -d / 2, .585), "plank_lt", .006)
        p.box((.030, d - .10, .060), (x * (w / 2 - .03), -d / 2, .24), "plank")
    p.box((w - .06, .030, .080), (0, -d + .05, .24), "plank")
    p.box((w - .06, .030, .080), (0, -.05, .24), "plank")
    half = (w - .14) / 2
    lean = Matrix.Rotation(math.radians(-9), 3, "X")
    for s in (-1, 1):
        soft(p, (half - .008, d - .13, .165), (s * half / 2, -d / 2 - .045, .335), "wall_ochre", .032)
        soft(p, (half - .008, .150, .430), (s * half / 2, -.135, .620), "wall_ochre", .045, lean)
        for u in (-.17, .17):
            p.box((.022, .008, .022), (s * half / 2 + u, -.2085, .640), "wall_ochre_dk", turn=lean)
    # Two cushions, and a blanket folded in four over an arm.
    for x, color, turn, mark in ((-.47, "aguamarina", -8, "plate"), (.44, "rosado", 10, "canvas_red")):
        m = Matrix.Translation((x, -.33, .575)) @ spin(-22, "X") @ spin(turn, "Y")
        ring = lambda k, n: [m @ V(q) for q in ((-k, n, -k), (k, n, -k), (k, n, k), (-k, n, k))]
        p.loft([ring(.11, -.075), ring(.180, 0), ring(.11, .060)], color)
        f = m @ frame((0, -.0765, 0), (1, 0, 0), UP)
        flat(p, f, heart(0, 0, .070) if mark == "canvas_red" else star(0, 0, .085, 8, .6), mark, .001)
    stripes = ("lila", "canvas", "lila", "lila", "canvas", "lila")
    for i, c in enumerate(stripes):
        a, b = -.62 + i * .060, -.62 + (i + 1) * .060
        x = w / 2 - .035
        rows = [(x - .043, .42), (x - .043, .604), (x + .043, .604), (x + .043, .33)]
        for (x0, z0), (x1, z1) in zip(rows, rows[1:]):
            quad(p, [(x0, a, z0), (x0, b, z0), (x1, b, z1), (x1, a, z1)], c, (x0 + x1 - 2 * x, 0, .02 if z0 != z1 else 1))
    return p


def low_table():
    """Round coffee table with a magazine, the remote and a coaster."""
    p = Part()
    p.lathe([(.230, .375), (.240, .385), (.240, .405)], 12, (0, 0, 0), "plate", colors=["wall_white_dk", "plate"])
    for i in range(3):
        a = math.tau * i / 3 + .3
        rod(p, [(.185 * math.cos(a), .185 * math.sin(a), 0), (.13 * math.cos(a), .13 * math.sin(a), .378)], .016, "plank", 5)
    m = at(-.085, .035, .4055, 24)
    p.box((.17, .22, .008), m @ V((0, 0, .004)), "flower_pink", turn=m.to_3x3())
    flat(p, m, rect(-.070, .070, -.095, .030), "canvas", .009)
    flat(p, m, [(-.030, -.095), (.040, -.095), (.030, -.030), (0, .015), (-.028, -.030)], "aguamarina", .0098)
    text(p, "VIAJES", .030, m @ Matrix.Translation((0, .068, 0)), "canvas", 1.4, lift=.009)
    m = at(.115, .095, .4055, -35)
    p.box((.042, .150, .016), m @ V((0, 0, .008)), "ink", turn=m.to_3x3())
    for i in range(4):
        for s in (-1, 1):
            p.box((.010, .010, .004), m @ V((s * .009, -.045 + i * .024, .017)), ("canvas_red" if i == 3 and s < 0 else "steel"), turn=m.to_3x3())
    return p


def cabinet_tv():
    """Low cabinet, a flat screen gone dark and a jar where she saves for the beach."""
    p = Part()
    w, d, h = 1.34, .36, .44
    p.add(recolor(casas.console(w, d, h, ("plank_lt", "plate", "plank"), 3)))
    z = h + .019
    # The set, off, with the room's window in it.
    p.box((.24, .14, .014), (.17, -.17, z + .007), "ink")
    p.box((.05, .03, .08), (.17, -.15, z + .050), "ink")
    p.box((.86, .034, .50), (.17, -.155, z + .335), "plastic", .008)
    m = frame((.17, -.1725, z + .335), (1, 0, 0), UP)
    flat(p, m, rect(-.415, .415, -.228, .235), "glass", .001)
    flat(p, m, [(-.30, -.228), (-.18, -.228), (.02, .235), (-.10, .235)], "glass_lt", .002)
    flat(p, m, [(-.12, -.228), (-.08, -.228), (.12, .235), (.08, .235)], "glass_lt", .002)
    # Jar of coins with a label.
    x, y = -.43, -.19
    p.lathe([(.056, 0), (.062, .010), (.062, .150), (.046, .175)], 8, (x, y, z), "glass_lt", caps=(True, False))
    p.lathe([(.058, .004), (.058, .075), (0, .082)], 8, (x, y, z + .001), "yellow", caps=(False, False))
    for i, (a, b, t) in enumerate(((.02, .01, .3), (-.025, .012, -.4), (.0, -.025, .2))):
        p.lathe([(.012, 0), (.012, .003)], 6, (x + a, y + b, z + .082), "yellow_dk", turn=Matrix.Rotation(t, 3, "X"))
    p.lathe([(.050, .172), (.050, .196)], 8, (x, y, z), "canvas_red")
    m = frame((x, y - .0640, z + .095), (1, 0, 0), UP)
    p.box((.088, .042, .004), m @ V((0, 0, .001)), "plate", turn=m.to_3x3())
    text(p, "PLAYA", .019, m, "wall_blue", 1.4, 1.3, lift=.0036)
    return p


def dining():
    """A table for two under the small window. One place is always laid."""
    p = Part()
    w, d, h = .74, 1.06, .74
    for x in (-1, 1):
        for y in (-1, 1):
            rod(p, [(x * (w / 2 - .035), y * (d / 2 - .035), 0), (x * (w / 2 - .065), y * (d / 2 - .065), h - .03)], .024, "plate", 4)
    p.box((w - .12, d - .12, .060), (0, 0, h - .065), "wall_white")
    p.box((w, d, .034), (0, 0, h - .017), "plank_lt", .008)
    # Runner with stripes, a vase with last month's flowers.
    for i, (c, a, b) in enumerate((("rosado", -.150, .150), ("canvas", -.110, -.085), ("canvas", .085, .110))):
        flat(p, Matrix.Translation((0, 0, h)), rect(a, b, -d / 2, d / 2), c, .002 + .0012 * bool(i))
    p.lathe([(.036, 0), (.052, .070), (.024, .150), (.032, .180), (.027, .180)], 8, (-.02, .02, h + .003), "zocalo_blue", colors=["zocalo_blue", "wall_blue", "zocalo_blue", "zocalo_blue"], caps=(True, False))
    for i, (k, c) in enumerate(((.165, "wall_ochre"), (.135, "canvas"), (.105, "wall_ochre"), (.070, "canvas"))):
        flat(p, Matrix.Translation((.185, .03, h)), round_points(0, 0, k, 14), c, .0045 + .0012 * i)
    rng = random.Random(4)
    for i in range(5):
        a = math.tau * i / 5
        tip = V((-.02 + .105 * math.cos(a), .02 + .105 * math.sin(a), h + .245 + .02 * (i % 3)))
        rod(p, [(-.02, .02, h + .16), (-.02 + .05 * math.cos(a), .02 + .05 * math.sin(a), h + .33), tip], .0035, "wool", 3)
        p.lathe([(0, -.030), (.022, -.012), (.016, .008), (0, .012)], 5, tip, ("wool_red", "wall_ochre_dk", "adobe_dk")[i % 3], caps=(False, False))
    for i in range(6):
        flat(p, at(rng.uniform(-.13, .13), rng.uniform(-.16, .20), h + .0040, rng.uniform(0, 360)), [(-.014, 0), (0, -.007), (.016, 0), (0, .008)], ("wool_red", "wall_ochre_dk")[i % 2], .0008 + .0003 * i)
    return p


def dining_chair(seat="yellow"):
    """Pale bentwood chair; looks towards -y."""
    p = Part()
    w, d, h = .41, .40, .45
    for x in (-1, 1):
        rod(p, [(x * (w / 2 - .015), -d / 2 + .015, 0), (x * (w / 2 - .045), -d / 2 + .045, h - .02)], .018, "plank", 4)
        rod(p, [(x * (w / 2 - .015), d / 2 - .010, 0), (x * (w / 2 - .035), d / 2 - .040, h), (x * (w / 2 - .035), d / 2 + .020, .84)], .018, "plank", 4)
    p.box((w - .02, d - .02, .030), (0, 0, h), "plank_lt", .008)
    p.box((w - .08, d - .08, .026), (0, -.008, h + .028), seat, .010)
    p.box((w - .05, .022, .135), (0, d / 2 + .004, .765), "plank_lt", .006, turn=Matrix.Rotation(-.15, 3, "X"))
    return p


def huesito():
    """Don Huesito, the skeleton she studied with, dressed for the cold of Bogota."""
    p = Part()
    bone, dark = "bone", "wool_lt"
    # Stand with five feet.
    for i in range(5):
        a = math.tau * i / 5 + math.pi / 2
        rod(p, [(0, .02, .060), (.200 * math.cos(a), .02 + .200 * math.sin(a), .040)], .014, "iron_lt", 4)
        p.lathe([(.020, -.012), (.020, .012)], 6, (.200 * math.cos(a), .02 + .200 * math.sin(a), .021), "ink", axis="Y")
    rod(p, [(0, .075, .05), (0, .075, 1.50), (0, .02, 1.53)], .011, "steel_dk", 5)
    # Legs and feet that hang a hand above the ground.
    for s in (-1, 1):
        rod(p, [(s * .080, .010, .800), (s * .085, -.006, .470)], .019, bone, 5)
        rod(p, [(s * .085, -.004, .440), (s * .085, .012, .120)], .015, bone, 5)
        rod(p, [(s * .100, .010, .425), (s * .100, .016, .130)], .007, dark, 4)
        p.lathe([(0, -.030), (.028, -.012), (.028, .012), (0, .030)], 6, (s * .085, -.004, .455), bone, caps=(False, False))
        p.loft([[(s * .085 + x, y, z) for x, y, z in ((-.026, .045, .092), (.026, .045, .092), (.026, .045, .128), (-.026, .045, .128))], [(s * .090 + x, y, z) for x, y, z in ((-.036, -.130, .080), (.036, -.130, .080), (.036, -.130, .096), (-.036, -.130, .096))]], bone)
    # Pelvis: two wings and a gap.
    for s in (-1, 1):
        p.loft([[(s * .012, .040, .820), (s * .040, -.020, .800), (s * .085, -.005, .790), (s * .060, .050, .820)], [(s * .012, .050, .930), (s * .050, -.030, .930), (s * .145, .000, .955), (s * .070, .060, .945)]], bone)
    # Spine, ribs, breastbone and shoulder girdle.
    rod(p, [(0, .040 + .022 * math.sin(k / 6 * math.pi * 2), .88 + .515 * k / 6) for k in range(7)], .012, dark, 4)
    for i in range(12):
        t = i / 11
        p.box((.040, .036, .030), (0, .040 + .022 * math.sin(t * math.pi * 2), .890 + .485 * t), bone if i % 2 else dark)
    for i, (r, z) in enumerate(((.098, 1.345), (.128, 1.295), (.142, 1.240), (.140, 1.185), (.126, 1.130))):
        ring = [(r * math.sin(a), .050 - r * .60 * (1 + math.cos(a)), z - .020 * math.cos(a)) for a in [math.radians(6 + 348 * k / 11) for k in range(12)]]
        p.sweep([(-.0065, -.009), (.0065, -.009), (.0065, .009), (-.0065, .009)], ring, bone)
    rod(p, [(0, -.066, 1.372), (0, -.104, 1.280), (0, -.120, 1.200), (0, -.106, 1.115)], .017, dark, 4)
    for s in (-1, 1):
        rod(p, [(s * .015, -.075, 1.375), (s * .095, -.050, 1.395), (s * .170, .010, 1.385)], .010, bone, 4)
        rod(p, [(s * .178, .012, 1.380), (s * .200, .015, 1.095)], .015, bone, 5)
        rod(p, [(s * .200, .012, 1.075), (s * .205, -.030, .835)], .011, bone, 5)
        rod(p, [(s * .213, .018, 1.075), (s * .217, -.022, .840)], .007, dark, 4)
        p.box((.036, .020, .060), (s * .210, -.032, .795), bone)
        for k in range(3):
            p.box((.009, .012, .060), (s * .210 + (k - 1) * .013, -.036, .735), bone if k % 2 else dark)
    # Skull: big enough to smile across the room.
    c = V((0, -.005, 1.565))
    p.lathe([(.030, -.078), (.070, -.045), (.082, .005), (.074, .055), (.045, .088), (0, .100)], 10, c, bone, caps=(True, False))
    p.box((.094, .080, .070), c + V((0, -.052, -.060)), bone, .014, taper=(1.10, 1))
    p.box((.078, .062, .030), c + V((0, -.056, -.112)), dark, .010)
    m = frame(c + V((0, -.0925, -.030)), (1, 0, 0), UP)
    face = frame(c + V((0, -.0800, .006)), (1, 0, 0), (0, .10, 1))
    for s in (-1, 1):
        flat(p, face, round_points(s * .032, -.002, .022, 8), "ink", .008)
    flat(p, m, [(-.010, -.012), (.010, -.012), (0, .010)], "ink", .0012)
    flat(p, m, rect(-.036, .036, -.058, -.042), "canvas", .0012)
    for k in range(6):
        flat(p, m, rect(-.0315 + k * .012, -.0290 + k * .012, -.058, -.042), "ink", .0020)
    # Knitted hat with a pompom, scarf and visiting card.
    p.lathe([(.092, .030), (.096, .035), (.096, .062), (.086, .066), (.080, .095), (.050, .128), (0, .138)], 10, c, "canvas_red", colors=["canvas", "canvas", "canvas", "canvas_red", "canvas", "canvas_red"], caps=(True, False))
    p.lathe([(0, -.034), (.030, -.012), (.030, .012), (0, .034)], 7, c + V((0, 0, .165)), "yellow_lt", caps=(False, False))
    n = 10
    collar = [(.088 * math.cos(math.tau * i / n), .012 + .080 * math.sin(math.tau * i / n), 1.440 + .008 * math.sin(math.tau * i / n * 2)) for i in range(n)]
    p.sweep([(-.018, -.026), (.018, -.026), (.022, .026), (-.014, .026)], collar, "canvas_red", closed=True)
    for x0, x1, top, low, y, k in ((.012, .072, 1.440, 1.080, -.148, 0), (-.040, .018, 1.430, 1.180, -.138, 1)):
        for i in range(6):
            (a, ya), (b, yb) = [(top + (low - top) * j / 6, y + max(0, .050 - .025 * j)) for j in (i, i + 1)]
            ring = lambda z, yy: [(x0, yy - .010, z), (x1, yy - .010, z), (x1, yy, z), (x0, yy, z)]
            p.loft([ring(b, yb), ring(a, ya)], ("canvas_red", "canvas")[(i + k) % 2])
    q = frame((-.030, -.150, 1.035), (1, 0, 0), UP) @ spin(-3)
    p.box((.270, .115, .005), q @ V((0, 0, 0)), "card", turn=q.to_3x3())
    for i, words in enumerate(("DON", "HUESITO")):
        text(p, words, .036, q @ Matrix.Translation((0, .026 - i * .050, 0)), "ink", 1.4, 1.5, lift=.0038)
    for s in (-1, 1):
        rod(p, [q @ V((s * .115, .054, 0)), V((s * .070, -.085, 1.420))], .0028, "canvas", 3)
    return p


def poster():
    """The sea of seven colours, where she had never been, in (u, v, n)."""
    p = framed(.56, .78, "plank_lt", "plate")
    m = Matrix.Translation((0, 0, .0085))
    a, b = .245, .355
    bands = ((.355, .150, "glass_lt"), (.150, .095, "zocalo_blue"), (.095, .040, "blue_wood_lt"), (.040, -.020, "wall_blue"), (-.020, -.085, "aguamarina"), (-.085, -.130, "glass_lt"), (-.130, -.235, "arepa"))
    for top, low, c in bands:
        flat(p, m, rect(-a, a, low, top), c, .001)
    flat(p, m, round_points(-.120, .265, .046, 10), "yellow_lt", .002)
    flat(p, m, [(-.200, .062), (-.080, .062), (-.100, .040), (-.180, .040)], "canvas_red", .002)
    flat(p, m, [(-.140, .068), (-.075, .068), (-.140, .175)], "plate", .002)
    flat(p, m, [(-.147, .068), (-.195, .068), (-.147, .150)], "canvas", .002)
    trunk = [(.135, -.195), (.125, -.060), (.100, .070), (.060, .180)]
    for (x0, y0), (x1, y1) in zip(trunk, trunk[1:]):
        flat(p, m, [(x0 - .012, y0), (x0 + .012, y0), (x1 + .010, y1), (x1 - .010, y1)], "wood_lt", .003)
    for i, t in enumerate((200, 160, 118, 60, 20, -22)):
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        f = lambda r, k: (.060 + c * r - s * k, .180 + s * r + c * k - r * r * 1.5)
        flat(p, m, [f(0, 0), f(.075, -.022), f(.160, 0), f(.075, .022)], ("hill_a", "hill_b")[i % 2], .004 + .0004 * i)
    text(p, "SAN ANDRÉS", .050, m @ Matrix.Translation((0, -.298, 0)), "canvas_red", 1.6, 1.7, lift=.001)
    return p


def stitched():
    """Cross-stitch with a night worker's idea of a motto, in (u, v, n)."""
    p = framed(.46, .40, "wall_ochre", "canvas", .030)
    m = Matrix.Translation((0, 0, .0085))
    for i, (words, c) in enumerate((("HOGAR", "canvas_red"), ("DULCE", "zocalo_green"), ("SIESTA", "canvas_red"))):
        text(p, words, .062, m @ Matrix.Translation((0, .098 - i * .090, 0)), c, 1.4, lift=.001)
    for s in (-1, 1):
        flat(p, m, heart(s * .165, .008, .024), "flower_pink", .001)
        for k in range(5):
            flat(p, m, [(s * (.040 + .032 * k) - .008, -.152), (s * (.040 + .032 * k), -.160), (s * (.040 + .032 * k) + .008, -.152), (s * (.040 + .032 * k), -.144)], ("leaf", "flower_pink")[k % 2], .001)
    return p


def living():
    p, rng = Part(), random.Random(31)
    p.add(sofa(), SOFA_AT)
    p.add(low_table(), at(*LOW, 0, 90))
    p.add(cabinet_tv(), east(TV_Y))
    # Round rug of plaited rags.
    for i, (r, c) in enumerate(((.92, "rosado"), (.78, "canvas"), (.64, "aguamarina"), (.50, "canvas"), (.34, "yellow_lt"))):
        flat(p, Matrix.Translation((10.36, -1.74, 0)), round_points(0, 0, r, 20), c, .0055 + .0012 * i)
    # Bench of plants under the big window. All dry but one.
    x0, x1, y = 10.02, 11.12, Y0 + .17
    block(p, (x0, x1), (y - .14, y + .14), (.36, .39), "plank_lt", .006)
    for x in (x0 + .06, x1 - .06):
        block(p, (x - .018, x + .018), (y - .12, y + .12), (0, .36), "plank")
    for x, kind, pot, r in ((10.15, (.25, .15, 7), "plate", .080), (10.42, (.16, .17, 6), "rosado", .070), (10.98, (.30, .16, 7), "wall_blue", .085)):
        p.add(potted(kind, rng, r, .13, pot, pot if pot != "plate" else "wall_white_dk"), at(x, y, .39, rng.uniform(0, 90)))
    p.add(cactus(), at(10.70, y - .01, .39, 172) @ Matrix.Scale(.92, 4))
    for i in range(13):
        flat(p, at(rng.uniform(x0, x1), y + rng.uniform(.16, .42), .001, rng.uniform(0, 360)), [(-.028, 0), (0, -.013), (.030, 0), (0, .015)], ("wool", "cover_dk", "adobe_dk")[i % 3], .001 + .0003 * i)
    # Watering can, empty, on the floor beside it.
    p.lathe([(.070, 0), (.074, .14), (.058, .16)], 9, (10.32, y + .02, 0), "yellow", caps=(True, True))
    rod(p, [(10.255, y + .02, .040), (10.165, y + .02, .165)], .012, "yellow", 5)
    p.lathe([(.012, 0), (.030, .020)], 7, (10.165, y + .02, .160), "yellow_dk", turn=Matrix.Rotation(-.9, 3, "Y"))
    rod(p, [(10.385, y + .02, .040), (10.450, y + .02, .080), (10.430, y + .02, .165), (10.340, y + .02, .175)], .009, "yellow_dk", 5)
    # A tall palm in a basket, no better off.
    b = at(X1 - .30, -.86)
    p.lathe([(.120, 0), (.165, .12), (.160, .26), (.145, .26), (.140, .22)], 10, b @ V((0, 0, 0)), "plank_lt", colors=["plank_lt", "plank", "plank_dk", "wood_dk"], caps=(True, False))
    p.lathe([(.142, .225), (0, .230)], 10, b @ V((0, 0, 0)), "wood_dk", caps=(False, False))
    trunk = [V((0, 0, .22)), V((.02, .02, .70)), V((-.01, .03, 1.18))]
    rod(p, [b @ q for q in trunk], .020, "trunk", 5)
    for i in range(7):
        a = math.tau * i / 7 + .4
        out, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        reach = .24 if (b.to_3x3() @ out).x > .2 else .34
        path = [trunk[-1], trunk[-1] + out * reach * .5 + UP * .20, trunk[-1] + out * reach * .95 + UP * .02, trunk[-1] + out * reach * 1.05 - UP * (.30 + .05 * (i % 3))]
        tone = ("cover_dk", "wool", "leaf_dk", "wool_lt")[i % 4]
        for (q0, w0), (q1, w1) in zip(zip(path, (.006, .030, .034, .003)), zip(path[1:], (.030, .034, .003))):
            blade = [b @ q for q in (q0 - side * w0, q1 - side * w1, q1 + side * w1, q0 + side * w0)]
            p.face(blade, tone)
            p.face(blade[::-1], tone)
    # Table, two chairs, and who keeps her company.
    p.add(dining(), at(*TABLE))
    p.add(dining_chair("yellow"), at(TABLE[0] + .45, TABLE[1] + .03, 0, -88))
    p.add(dining_chair("aguamarina"), at(TABLE[0] + .02, TABLE[1] + .63, 0, 4))
    p.add(huesito(), at(8.52, PS - .275, 0, 14))
    # On the walls.
    p.add(poster(), on(LIVING_W, TABLE[1] - Y0, 1.66))
    p.add(stitched(), on(SCREEN_S, 9.06 - FREE[0], 1.64))
    for y, z, w, h, c in ((-1.72, 1.62, .30, .38, 0), (-2.10, 1.70, .34, .26, 1), (-2.46, 1.60, .26, .34, 2)):
        q = framed(w, h, "plate", ("rosado", "canvas", "yellow_lt")[c])
        m = Matrix.Translation((0, 0, .0085))
        if c == 0:                                                       # a leaf
            flat(q, m, [(-.02, -.13), (.05, -.04), (.055, .06), (0, .14), (-.055, .05), (-.05, -.05)], "zocalo_green", .001)
            flat(q, m, [(-.024, -.150), (-.016, -.150), (.004, .11), (-.002, .11)], "canvas", .002)
        elif c == 1:                                                     # the hills behind the city
            flat(q, m, rect(-.150, .150, -.110, .110), "glass_lt", .001)
            flat(q, m, [(-.150, -.110), (.150, -.110), (.150, .010), (.070, .055), (.010, .020), (-.060, .070), (-.150, .000)], "hill_b", .002)
            flat(q, m, [(-.066, .066), (-.052, .066), (-.052, .080), (-.059, .092), (-.066, .080)], "plate", .003)
        else:                                                            # a hummingbird
            flat(q, m, [(-.02, -.06), (.035, .010), (.030, .055), (-.005, .050), (-.030, .0)], "cart_green", .001)
            flat(q, m, round_points(.022, .062, .022, 7), "aguamarina", .002)
            flat(q, m, [(.040, .064), (.100, .078), (.040, .056)], "ink", .001)
            flat(q, m, [(-.005, .030), (-.085, .110), (-.045, .010)], "wall_blue", .003)
            flat(q, m, [(-.022, -.040), (-.050, -.130), (-.005, -.070)], "zocalo_green", .002)
        p.add(q, on_east(y, z))
    return p


# -- nook -------------------------------------------------------------------------
DESK = (NX + .02, QX - .045, NOOK - .46)


def shifts():
    """Her calendar: nights in blue, days in yellow, and three days off she did not get to."""
    p = Part()
    p.box((.66, .52, .012), (0, 0, .006), "plate")
    m = Matrix.Translation((0, 0, .0125))
    flat(p, m, rect(-.33, .33, .165, .26), "aguamarina", .0005)
    text(p, "MIS TURNOS", .056, m @ Matrix.Translation((0, .2125, 0)), "plate", 1.5, lift=.0014)
    du, dv, top = .088, .062, .108
    for c, letter in enumerate("LMMJVSD"):
        text(p, letter, .017, m @ Matrix.Translation((-.264 + c * du, .1500, 0)), "canvas_red" if c > 4 else "ink", 1.3, lift=.0010)
    plan = "NNLDDNN" "LLLDDNN" "LNNLDDL" "NNLDDNN" "LL"
    day = 0
    for i, kind in enumerate(plan):
        c, r = i % 7, i // 7
        day += 1
        u, v = -.264 + c * du, top - r * dv
        flat(p, m, rect(u - .040, u + .040, v - .027, v + .027), {"N": "zocalo_blue", "D": "yellow_lt", "L": "canvas"}[kind], .0008)
        text(p, str(day), .020, m @ Matrix.Translation((u - .020 if day < 10 else u - .014, v + .010, 0)), "plate" if kind == "N" else "ink", 1.3, lift=.0018)
        if day < 7:
            for s in (-1, 1):
                a, b = (-.034, -s * .022), (.034, s * .022)
                d = V((a[1] - b[1], b[0] - a[0], 0)).normalized() * .0034
                flat(p, m, [(u + a[0] - d.x, v + a[1] - d.y), (u + b[0] - d.x, v + b[1] - d.y), (u + b[0] + d.x, v + b[1] + d.y), (u + a[0] + d.x, v + a[1] + d.y)], "canvas_red", .0030 + .0005 * s)
        if day == 7:                                                     # the last one, ringed and never crossed
            n = 14
            out, inn = [[(u + k * .049 * math.cos(math.tau * j / n), v + k * .036 * math.sin(math.tau * j / n)) for j in range(n)] for k in (1.0, .86)]
            for j in range(n):
                flat(p, m, [out[j], out[(j + 1) % n], inn[(j + 1) % n], inn[j]], "canvas_red", .0030)
    # Days 8 to 10: the trip she packed for.
    v = top - dv
    flat(p, m, rect(-.264 - .034, -.264 + 2 * du + .034, v - .024, v - .002), "flower_pink", .0026)
    text(p, "DONDE MAMÁ", .0165, m @ Matrix.Translation((-.264 + du - .012, v - .0145, 0)), "plate", 1.4, 1.5, lift=.0034)
    flat(p, m, heart(-.264 + 2 * du + .024, v - .013, .009), "plate", .0034)
    for i, (c, words) in enumerate((("zocalo_blue", "NOCHE"), ("yellow_lt", "DÍA"), ("canvas", "LIBRE"))):
        u = -.245 + i * .190
        flat(p, m, rect(u - .040, u - .018, -.232, -.210), c if c != "canvas" else "wool_lt", .0010)
        text(p, words, .021, m @ Matrix.Translation((u + .038, -.221, 0)), "ink", 1.3, lift=.0010)
    p.box((.66, .016, .020), (0, .262, .010), "plank_lt")
    # A pencil on a string.
    rod(p, [(.300, .255, .016), (.345, .030, .020), (.345, -.120, .016)], .0022, "canvas", 3)
    p.box((.010, .010, .120), (.345, -.170, .016), "yellow", turn=Matrix.Rotation(math.pi / 2, 3, "X"))
    return p


def stethoscope(p, m):
    """Hung round a peg, in (u, v, n)."""
    p.lathe([(.022, 0), (.018, .010), (.010, .012), (.010, .050), (.018, .056), (0, .058)], 7, m @ V((0, 0, 0)), "plank_lt", turn=m.to_3x3(), caps=(False, False))
    for s in (-1, 1):
        rod(p, [m @ V(q) for q in ((s * .008, .018, .034), (s * .040, -.030, .032), (s * .050, -.210, .026), (s * .030, -.300, .026), (0, -.340, .026))], .0075, "zocalo_red", 5)
        rod(p, [m @ V(q) for q in ((s * .008, .018, .044), (s * .048, .0, .046), (s * .062, -.090, .050), (s * .034, -.130, .056))], .0045, "chrome", 4)
        p.lathe([(0, -.010), (.010, 0), (0, .010)], 5, m @ V((s * .032, -.134, .056)), "ink", caps=(False, False))
    rod(p, [m @ V(q) for q in ((0, -.335, .026), (.006, -.420, .024), (.050, -.480, .022))], .0075, "zocalo_red", 5)
    p.lathe([(.026, 0), (.030, .008), (.024, .018), (0, .019)], 9, m @ V((.066, -.500, .012)), "chrome", turn=m.to_3x3(), caps=(True, False))


def nook():
    """Where she did her sums with hours: desk, books, the calendar of her shifts."""
    p = Part()
    a, b, y = DESK
    block(p, (a, b), (y, NOOK - .004), (.715, .745), "plank_lt", .007)
    block(p, (a + .30, b - .03), (y + .03, y + .05), (.62, .715), "plank")
    # A white pedestal with three drawers on the left, two legs on the right.
    block(p, (a + .01, a + .29), (y + .03, NOOK - .006), (.03, .715), "plate", .006)
    for i in range(3):
        block(p, (a + .025, a + .275), (y + .018, y + .032), (.050 + i * .220, .255 + i * .220), "wall_white", .004)
        block(p, (a + .115, a + .185), (y + .006, y + .020), (.160 + i * .220, .176 + i * .220), "yellow")
    for k in (y + .035, NOOK - .035):
        block(p, (b - .055, b - .020), (k - .018, k + .018), (0, .715), "plank")
    p.add(recolor(casas.stool("rosado", "flower_pink")), at(b - .315, y + .175, 0, 4) @ Matrix.Diagonal((.92, .92, 1, 1)))
    z = .745
    # Fat books between two bookends, one of them with a bone on its back.
    x = a + .035
    for i, (t, h, c, mark) in enumerate(((.050, .235, "zocalo_red", "plate"), (.044, .250, "zocalo_blue", "yellow_lt"), (.034, .215, "zocalo_green", "canvas"), (.052, .240, "knit", "canvas"), (.030, .200, "wall_ochre", "ink"))):
        block(p, (x, x + t), (NOOK - .21, NOOK - .03), (z, z + h), c, .004)
        flat(p, frame((x + t / 2, NOOK - .21, z + h * .66), (1, 0, 0), UP), rect(-t * .32, t * .32, -.030, .030), mark, .001)
        x += t + .002
    # Lamp, pens in a mug, a pad with sums.
    p.lathe([(.060, 0), (.056, .016), (0, .022)], 9, (b - .10, NOOK - .10, z), "yellow", caps=(True, False))
    rod(p, [(b - .10, NOOK - .10, z + .015), (b - .085, NOOK - .07, z + .20), (b - .17, NOOK - .17, z + .33)], .008, "chrome", 5)
    p.lathe([(.018, .045), (.030, .030), (.064, -.030), (.052, -.030), (0, .020)], 8, (b - .185, NOOK - .185, z + .315), "yellow", caps=(True, False))
    p.lathe([(.034, 0), (.036, .085), (.030, .085)], 8, (b - .27, NOOK - .09, z), "aguamarina", caps=(True, True))
    for i, c in enumerate(("canvas_red", "wall_blue", "ink", "cart_green")):
        q = V((b - .27 + .016 * math.cos(i * 1.6), NOOK - .09 + .016 * math.sin(i * 1.6), z))
        rod(p, [q + UP * .05, q + V((.018 * math.cos(i * 1.6), .018 * math.sin(i * 1.6), .150))], .0045, c, 4)
    p.add(shifts(), on(NOOK_N, .515, 1.560))
    stethoscope(p, on(NOOK_W, .33, 1.60))
    # Across the passage: the diploma, and two pictures of the same dog.
    q = framed(.44, .32, "wood", "paper", .030)
    m = Matrix.Translation((0, 0, .0085))
    text(q, "DIPLOMA", .036, m @ Matrix.Translation((0, .088, 0)), "ink", 1.5, 2.0, lift=.001)
    text(q, "ENFERMERA", .030, m @ Matrix.Translation((0, .026, 0)), "wool_blue", 1.4, 1.8, lift=.001)
    for i in range(2):
        flat(q, m, rect(-.120, .120, -.026 - i * .026, -.020 - i * .026), "steel", .001)
    flat(q, m, star(.135, -.095, .030, 10, .78), "canvas_red", .001)
    for s in (-1, 1):
        flat(q, m, [(.135 + s * .004, -.105), (.135 + s * .022, -.105), (.135 + s * .026, -.142), (.135 + s * .010, -.136)], "canvas_red", .0006)
    p.add(q, on(SCREEN_N, .48, 1.62))
    for u, v, pose in ((.89, 1.70, 0), (1.12, 1.50, 1)):
        q = framed(.19, .19, "plate", ("glass_lt", "yellow_lt")[pose])
        dog(q, m, pose)
        p.add(q, on(SCREEN_N, u, v))
    return p


def dog(p, m, pose):
    """Yellow mongrel, flat: sitting for the photographer, and too near the lens."""
    if pose == 0:
        flat(p, m, [(.030, -.060), (.066, -.030), (.060, -.012), (.022, -.036)], "arepa_dk", .001)
        flat(p, m, [(-.040, -.078), (.040, -.078), (.030, .000), (-.022, .010)], "arepa", .002)
        for u in (-.026, .010):
            flat(p, m, rect(u, u + .018, -.080, -.040), "arepa_dk", .003)
        k, v = .56, .034
    else:
        k, v = 1.25, -.008
    flat(p, m, round_points(.002, v, .056 * k, 9), "arepa", .004)
    for s in (-1, 1):
        flat(p, m, [(.002 + s * x * k, v + y * k) for x, y in ((.034, .046), (.060, .036), (.070, -.022), (.050, -.012))], "arepa_dk", .005)
        flat(p, m, round_points(.002 + s * .022 * k, v + .012 * k, .0085 * k, 6), "ink", .006)
    flat(p, m, round_points(.002, v - .022 * k, .026 * k, 8, .8), "canvas", .005)
    flat(p, m, round_points(.002, v - .012 * k, .011 * k, 6, .75), "ink", .006)
    flat(p, m, [(.002 + x * k, v + y * k) for x, y in ((-.009, -.030), (.011, -.030), (.010, -.058), (-.006, -.058))], "flower_pink", .006)


# -- laundry and bathroom ---------------------------------------------------------------
def tiled(p, runs, lower, upper, base, band, rows=(.35, .60, .85)):
    """apartamento.tiled with a skirting of one's own colour."""
    q = Part()
    apto.tiled(q, runs, rows, (lower, upper), band)
    p.add(recolor(q, wall_blue=base) if "wall_blue" not in band else q)


def tunic(color, dark, trim_="plate"):
    """Short-sleeved uniform on a hanger, hung as apartamento.shirt is; wide at the hem."""
    p = Part()
    rod(p, [(0, 0, -.045), (0, 0, -.010), (0, .016, .006), (0, .030, -.010)], .0035, "steel", 4)
    ring = lambda x, t, z: [(-x, -t, z), (x, -t, z), (x, t, z), (-x, t, z)]
    p.loft([ring(.075, .020, -.055), ring(.205, .032, -.120), ring(.185, .042, -.34), ring(.215, .036, -.74)], color)
    for s in (-1, 1):
        p.loft([[(s * .165, -.028, -.110), (s * .215, -.028, -.130), (s * .215, .028, -.130), (s * .165, .028, -.110)],
                [(s * .195, -.030, -.310), (s * .275, -.030, -.285), (s * .275, .030, -.285), (s * .195, .030, -.310)]], dark)
    f = frame((0, -.0430, -.34), (1, 0, 0), (0, -.012 * 0, 1))
    front = lambda pts, c, lift: [p.face([V((x, y - lift, z)) for x, y, z in pts], c)]
    front([(-.060, -.030, -.060), (0, -.0395, -.230), (.0, -.0400, -.205), (-.040, -.030, -.060)], trim_, .004)
    front([(.060, -.030, -.060), (.040, -.030, -.060), (0, -.0400, -.205), (0, -.0395, -.230)], trim_, .004)
    front([(.055, -.0385, -.300), (.135, -.0385, -.300), (.135, -.0360, -.215), (.055, -.0360, -.215)], dark, .006)
    front([(.055, -.0370, -.232), (.135, -.0370, -.232), (.135, -.0360, -.215), (.055, -.0360, -.215)], trim_, .007)
    for s in (-1, 1):
        front([(s * .06 - .055, -.0400, -.640), (s * .06 + .055, -.0400, -.640), (s * .06 + .055, -.0410, -.500), (s * .06 - .055, -.0410, -.500)], dark, .003)
    return p


def front_loader():
    """White machine with a round window; the load has been wet since that night."""
    p = Part()
    w, d, h = .56, .54, .86
    block(p, (-w / 2, w / 2), (-d, -.02), (.02, h), "plate", .018)
    block(p, (-w / 2 + .02, w / 2 - .02), (-d + .03, -.04), (0, .03), "ink")
    m = frame((0, -d, .43), (1, 0, 0), UP)
    p.lathe([(.195, 0), (.195, .016), (.160, .026), (.145, .012)], 14, m @ V((0, 0, 0)), "chrome", turn=m.to_3x3(), caps=(False, False))
    flat(p, m, round_points(0, 0, .150, 14), "glass", .010)
    for u, v, r, c in ((-.045, -.055, .062, "wall_white"), (.050, -.065, .055, "lila"), (.0, -.020, .050, "rosado")):
        flat(p, m, round_points(u, v, r, 7), c, .0110 + .0004 * (r < .06) + .0004 * (r < .052))
    flat(p, m, [(-.075, .060), (-.035, .095), (.060, .100), (.010, .070)], "glass_lt", .0128)
    m = frame((0, -d, h - .075), (1, 0, 0), UP)
    flat(p, m, rect(-.255, .255, -.045, .045), "glass_lt", .001)
    flat(p, m, rect(-.235, -.075, -.032, .032), "plate", .002)
    p.lathe([(.030, 0), (.026, .024), (0, .025)], 9, m @ V((.020, 0, .001)), "chrome", turn=m.to_3x3(), caps=(False, False))
    flat(p, m, rect(.085, .175, -.020, .020), "ink", .002)
    p.box((.022, .022, .006), m @ V((.215, 0, .004)), "canvas_red", turn=m.to_3x3())
    return p


def laundry():
    p = Part()
    x0, x1, y0, y1 = NX, LX0, LY0, Y1
    chequer(p, x0, x1, y0, y1, ("canvas", "yellow_lt"), .23)
    tiled(p, (((x1, y0), (x0, y0), []), ((x0, y0), (x0, y1), []), ((x0, y1), (x1, y1), []), ((x1, y1), (x1, y0), [ROPAS])), "plate", "wall_white", "wall_ochre", ("wall_ochre", "aguamarina"))
    ceiling(p, x0, x1, y0, y1, "canvas")
    west = lambda y, z=0.0: at(x0 + .012, y, z, 90)
    p.add(apto.lavadero(), west(2.06))
    p.add(front_loader(), west(2.70))
    # Shelf: detergent, bleach, a row of pegs in a jar.
    s = recolor(casas.shelf(1.22, .20), wood_lt="plank_lt", wood="plank")
    s.box((.17, .10, .22), (-.42, -.10, .11), "wall_blue", .006)
    s.box((.174, .006, .080), (-.42, -.150, .12), "yellow_lt")
    s.lathe([(.050, 0), (.050, .14), (.020, .19), (.022, .215)], 8, (-.22, -.10, 0), "plate", colors=["plate", "plate", "canvas_red"])
    s.lathe([(.048, 0), (.052, .11), (.046, .11)], 8, (.02, -.10, 0), "glass_lt", caps=(True, True))
    for i in range(5):
        s.box((.010, .010, .080), (.02 + .024 * math.cos(i * 1.3), -.10 + .024 * math.sin(i * 1.3), .110), ("plank_lt", "canvas_red", "yellow", "plank_lt", "wall_blue")[i], turn=Matrix.Rotation(.25 * math.cos(i * 1.3), 3, "Y"))
    for i, c in enumerate(("plate", "rosado", "aguamarina")):                          # face cloths
        s.box((.24, .16, .034), (.36, -.10, .017 + .034 * i), c, .010)
    p.add(s, west(2.40, 1.36))
    # The other uniforms, washed, on a broomstick between the walls.
    line = x1 - .33
    rod(p, [(line, y0, 2.10), (line, y1, 2.10)], .013, "plank_lt", 6)
    for y, c, d in ((2.02, "wall_white", "plate"), (2.32, "aguamarina", "wall_blue"), (2.64, "rosado", "flower_pink")):
        p.add(tunic(c, d) if c != "wall_white" else tunic(c, d, "aguamarina"), at(line, y, 2.113, 0))
    basket = apto.basket()
    p.add(recolor(basket, aguamarina="yellow", wall_blue="lila"), west(2.70, .861) @ at(.06, -.32, 0, 30) @ Matrix.Diagonal((.72, .72, .70, 1)))
    return p


BASIN_Y, WC_Y, KERB = 1.50, 2.08, 2.31
BOX = (.36, .115, .50, 1.36)                                          # mirror cabinet: width, depth, height, foot


def duck():
    p = Part()
    p.lathe([(.020, 0), (.040, .012), (.044, .030), (.026, .048), (0, .050)], 8, (0, 0, 0), "yellow_lt", caps=(True, False))
    p.lathe([(0, 0), (.022, .012), (.023, .028), (0, .044)], 7, (0, -.022, .044), "yellow_lt", caps=(False, False))
    p.box((.018, .022, .007), (0, -.050, .062), "orange")
    p.loft([[(-.016, .030, .030), (.016, .030, .030), (.016, .030, .044), (-.016, .030, .044)], [(-.004, .062, .058), (.004, .062, .058), (.004, .060, .064), (-.004, .060, .064)]], "yellow_lt")
    for s in (-1, 1):
        p.box((.004, .006, .006), (s * .0185, -.034, .070), "ink")
    return p


def bathroom():
    """All pink, like every bathroom of its year; basin and toilet on the laundry's wall."""
    p = Part()
    x0, x1, y0, y1 = BATH0, BATH1, BY0, Y1
    chequer(p, x0, x1, y0, y1, ("rosado", "plate"), .195)
    tiled(p, (((x1, y0), (x0, y0), [BATH]), ((x0, y0), (x0, y1), []), ((x0, y1), (x1, y1), []), ((x1, y1), (x1, y0), [])), "plate", "wall_white", "flower_pink", ("flower_pink", "rosado"))
    ceiling(p, x0, x1, y0, y1, "canvas")
    doorway(Part(), (None, p), "y", PF, BY0, BATH, "plate", rim=.08)
    side = lambda y, z=0.0: at(x1 - .002, y, z, -90)

    q = Part()                                                           # toilet
    q.box((.38, .17, .32), (0, -.10, .60), "rosado", .020)
    q.box((.41, .20, .032), (0, -.105, .775), "rosado", .010)
    q.box((.05, .02, .02), (-.12, -.195, .70), "chrome", .004)
    egg = lambda k, z, shift=0: [(.180 * k * math.sin(a), -.39 + shift - .225 * k * math.cos(a) * (1 if math.cos(a) > 0 else .72), z) for a in [math.tau * i / 10 for i in range(10)]]
    q.loft([egg(.62, 0, .06), egg(.60, .12, .06), egg(.98, .36), egg(1.0, .40)], "rosado")
    q.loft([egg(1.03, .402), egg(1.03, .422), egg(.98, .430)], "plate")
    q.box((.24, .16, .42), (0, -.15, .21), "rosado", .015)
    p.add(q, side(WC_Y) @ Matrix.Diagonal((.88, .76, .98, 1)))
    p.lathe([(.045, 0), (.045, .090)], 9, side(WC_Y) @ V((.115, -.10, .775)), "plate")          # spare roll under a crocheted skirt
    p.lathe([(.075, 0), (.052, .070), (.050, .100), (0, .112)], 9, side(WC_Y) @ V((-.06, -.085, .776)), "flower_pink", colors=["flower_pink", "canvas", "flower_pink"], caps=(False, False))

    q = Part()                                                           # basin
    q.loft([[(x * a, -.17 + y * b, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in ((.11, .09, 0), (.075, .07, .10), (.085, .08, .70))], "rosado")
    top = Part()
    top.box((.46, .38, .13), (0, -.19, .775), "rosado", .025)
    top.bm.normal_update()
    bowl = top.cut([f for f in top.bm.faces if f.normal.z > .9], [(-.16, -.30), (-.10, -.34), (.10, -.34), (.16, -.30), (.16, -.14), (.10, -.10), (-.10, -.10), (-.16, -.14)], "Z")
    bowl, _ = top.sink(bowl, (0, 0, -.09), "flower_pink")
    top.paint(bowl, "rosado")
    q.add(top)
    rod(q, [(0, -.055, .83), (0, -.055, .93), (0, -.13, .95), (0, -.15, .925)], .011, "chrome", 6)
    p.add(q, side(BASIN_Y) @ Matrix.Diagonal((.92, .76, 1, 1)))
    s = side(BASIN_Y)
    p.lathe([(.024, 0), (.028, .080), (.024, .080), (.022, .03)], 8, s @ V((.150, -.085, .840)), "aguamarina", caps=(True, False))
    for turn, c in ((.16, "canvas_red"),):                              # one toothbrush
        p.box((.009, .009, .150), s @ V((.158, -.085, .930)), c, turn=(s.to_3x3() @ Matrix.Rotation(turn, 3, "Y")))
        p.box((.014, .014, .026), s @ V((.171, -.088, .998)), "plate", turn=s.to_3x3())
    # The mirror cabinet: what a nurse keeps at home. Its leaf is separate.
    w, d, h, z = BOX
    c = Part()
    c.add(hollow(w, d, h, .016, "plate", "wall_white", 0))
    for v in (.165, .330):
        block(c, (-w / 2 + .016, w / 2 - .016), (-d + .012, -.016), (v, v + .010), "glass_lt")
    for x, r, tall, a, b in ((-.12, .022, .085, "tile_c", "plate"), (-.065, .020, .070, "glass_lt", "wall_blue"), (.115, .024, .100, "plate", "cart_green")):
        c.lathe([(r, .340), (r, .340 + tall * .75)], 7, (x, -.060, 0), a)
        c.lathe([(r * .75, .340 + tall * .75), (r * .75, .340 + tall)], 7, (x, -.060, 0), b)
    c.box((.090, .045, .055), (-.105, -.055, .203), "cart_green")
    flat(c, frame((-.105, -.078, .203), (1, 0, 0), UP), rect(-.006, .006, -.018, .018), "plate", .001)
    flat(c, frame((-.105, -.078, .203), (1, 0, 0), UP), rect(-.018, .018, -.006, .006), "plate", .0014)
    c.lathe([(.026, 0), (.026, .040)], 8, (.11, -.060, .176), "plate")                      # roll of gauze
    p.add(c, side(BASIN_Y, z))

    # Shower: kerb, a curtain pushed aside, and the duck.
    block(p, (x0, x1), (KERB, KERB + .07), (0, .095), "rosado", .010)
    quad(p, [(x0, KERB + .07, .012), (x1, KERB + .07, .012), (x1, y1, .012), (x0, y1, .012)], "glass_lt", UP)
    p.lathe([(.035, 0), (.035, .004), (0, .005)], 8, (7.72, 2.74, .012), "steel_dk", caps=(False, False))
    rod(p, [(x0, KERB + .035, 2.05), (x1, KERB + .035, 2.05)], .010, "chrome", 6)
    n = 8
    rows = [[(x1 - .03 - .40 * j / n, KERB + .035 + (.026 if j % 2 else -.022) * (1 + .3 * i), (2.04, 1.2, .16)[i]) for j in range(n + 1)] for i in range(3)]
    twice(p, lambda q: sheet(q, rows, lambda i, j: "plate" if j % 2 else "flower_pink"))
    y = 2.76
    rod(p, [(x0, y, 1.98), (x0 + .14, y, 2.03), (x0 + .22, y, 1.96)], .012, "chrome", 6)
    p.lathe([(.022, .05), (.070, .015), (.070, 0), (0, 0)], 9, (x0 + .23, y, 1.91), "chrome", caps=(True, False))
    for v in (y - .08, y + .08):
        p.lathe([(.028, 0), (.020, .03), (0, .032)], 7, (x0, v, 1.10), "chrome", axis="X", caps=(False, False))
    p.add(duck(), at(7.135, KERB + .035, .095, 14))
    corner_ = at(x1 - .10, Y1 - .10, 1.02)
    p.box((.18, .18, .014), corner_ @ V((0, 0, -.007)), "glass_lt")
    for x, c1, c2, t in ((-.045, "lila", "plate", .17), (.030, "yellow_lt", "canvas_red", .14)):
        p.lathe([(.026, 0), (.026, t), (.012, t + .015), (.012, t + .035)], 7, corner_ @ V((x, .01 - x, 0)), c1, colors=[c1, c1, c2])
    # Towels, one of each, and the mat.
    m = face_of((x1, y1), (x1, y0))
    a = Y1 - WC_Y
    rod(p, [m @ V((a - .25, 1.42, .05)), m @ V((a + .25, 1.42, .05))], .009, "chrome", 5)
    for u in (a - .23, a + .23):
        rod(p, [m @ V((u, 1.42, 0)), m @ V((u, 1.42, .05))], .009, "chrome", 5)
    for lo, hi, foot, c in ((a - .20, a + .04, .98, "aguamarina"), (a + .06, a + .21, 1.14, "yellow_lt")):
        sheet(p, [[m @ V((lo + (hi - lo) * j / 3, v, .064 + (.006 if j % 2 else 0))) for j in range(4)] for v in (foot, foot + .05, foot + .10, 1.43)], lambda i, j, c=c: "plate" if i == 1 else c)
    p.lathe([(.050, -.045), (.050, .045)], 9, m @ V((a + .235, .62, .062)), "plate", axis="Y")
    p.lathe([(.018, -.047), (.018, .047)], 6, m @ V((a + .235, .62, .062)), "cover", axis="Y")
    flat(p, at(7.62, 2.04), rect(-.25, .22, -.17, .17), "flower_pink", .005)
    flat(p, at(7.62, 2.04), rect(-.21, .18, -.13, .13), "canvas", .0062)
    # Rechargeable lamp for the power cuts, on the wall over the door: still on.
    m = face_of((x1, y0), (x0, y0))
    u = x1 - 7.56
    q = Part()
    q.box((.30, .080, .040), (0, 0, .020), "plate", .010)
    q.box((.24, .046, .010), (0, 0, .042), "lamp", slot=GLOW)
    p.add(q, on(m, u, 2.36))
    return p


# -- bedroom ----------------------------------------------------------------------
BED_Y = -1.525
BED = (1.50, 1.88)
NIGHT = (X0 + .26, -.47)
CASE_AT = at(5.86, -1.22, .553, 188)
CLOSET = (1.92, .58, 2.18)
CLOSET_AT = at(X0 + .012, 1.62, 0, 90)                               # y .66 .. 2.58
DRESSER = (X0 + .02, 6.44, 2.625)


def slipper():
    """Rabbit slippers. She was a serious person at work."""
    p = Part()
    p.lathe([(.040, 0), (.050, .012), (.048, .030)], 9, (0, 0, 0), "flower_pink")
    p.move(p.bm.faces[:], Matrix.Diagonal((.95, 2.25, 1, 1)))
    q = Part()
    q.lathe([(.046, 0), (.050, .022), (.036, .046), (0, .056)], 9, (0, -.050, .022), "plate", caps=(True, False))
    for s in (-1, 1):
        q.loft([[(s * .020 + x, .000 + y, .066) for x, y in ((-.011, -.006), (.011, -.006), (.011, .006), (-.011, .006))], [(s * .030 + x, .030 + y, .112) for x, y in ((-.013, -.006), (.013, -.006), (.013, .006), (-.013, .006))], [(s * .034 + x, .050 + y, .140) for x, y in ((-.004, -.003), (.004, -.003), (.004, .003), (-.004, .003))]], "plate")
        q.box((.008, .006, .010), (s * .016, -.093, .050), "ink")
    q.box((.012, .008, .008), (0, -.100, .040), "canvas_red")
    p.add(q)
    return p


def suitcase():
    """Open on the bed and half full; the lid leans back. Back at y = 0."""
    p = Part()
    w, d, h = .58, .40, .13
    p.add(hollow(w, d, h, .018, "zocalo_red", "wool_lt", .012, top=True))
    # Folded in thirds, by somebody who has packed often.
    for x, y, z, a, b, t, c in ((-.150, -.115, .045, .22, .17, .050, "wall_ochre"), (-.150, -.115, .090, .21, .16, .040, "plate"), (-.145, -.290, .045, .22, .15, .050, "aguamarina"), (-.140, -.290, .087, .20, .14, .034, "lila")):
        p.box((a, b, t), (x, y, z), c, .012)
    p.lathe([(.028, -.055), (.032, 0), (.028, .055)], 7, (.20, -.09, .050), "canvas_red", axis="X")
    p.lathe([(.028, -.055), (.032, 0), (.028, .055)], 7, (.08, -.08, .050), "zocalo_blue", axis="X")
    lid = Part()
    lid.add(hollow(w, d, .070, .018, "zocalo_red", "wool_lt", .012, top=True))
    flat(lid, Matrix.Translation((0, 0, .020)), [(-.24, -.36), (.24, -.36), (.24, -.17), (-.24, -.17)], "cover", .012)
    p.add(lid, Matrix.Translation((0, .060, h - .022)) @ spin(72, "X") @ Matrix.Translation((0, d, 0)))
    rod(p, [(-.06, -d, h * .55), (-.05, -d - .026, h * .55), (.05, -d - .026, h * .55), (.06, -d, h * .55)], .008, "ink", 5)
    for x in (-.20, .20):
        p.box((.045, .010, .030), (x, -d - .003, h - .020), "chrome")
    return p


def closet_body():
    """Two bays: dresses on a rail, and shelves of linen."""
    w, d, h = CLOSET
    p = Part()
    p.add(hollow(w, d, h, .030, "plank_lt", "plank", .008))
    block(p, (-.050, .050), (-d, -.030), (.030, h - .030), "plank_lt")
    block(p, (-w / 2 - .010, w / 2 + .010), (-d - .012, 0), (h - .002, h + .026), "plank")
    rod(p, [(-w / 2 + .03, -.30, 1.86), (-.05, -.30, 1.86)], .012, "chrome", 5)
    clothes = (("canvas_red", 1.02, 1.35), ("wall_blue", .72, 1.0), ("yellow", .95, 1.3), ("zocalo_green", .70, 1.0), ("rosado", .98, 1.35), ("ink", .74, 1.0))
    for i, (c, long, flare) in enumerate(clothes):
        x = -w / 2 + .115 + i * .125
        rod(p, [(x, -.30, 1.86), (x, -.30, 1.812)], .004, "steel", 3)
        p.loft([[(x + a, -.30 + b, z) for a, b in ((-.030 * k, -.085 * k * f), (.030 * k, -.085 * k * f), (.030 * k, .085 * k * f), (-.030 * k, .085 * k * f))] for k, f, z in ((.8, .8, 1.812), (1, 2.35, 1.760), (1.05, 1.9, 1.760 - long * .42), (1.1, 1.9 * flare, 1.812 - long))], c)
    for x, c in ((-.80, "canvas"), (-.62, "wool_red")):                               # shoe boxes
        p.box((.16, .30, .11), (x, -.24, .085), c)
        p.box((.17, .31, .03), (x, -.24, .150), "plate")
    for z in (.52, 1.02, 1.48):
        block(p, (.050, w / 2 - .030), (-d + .035, -.030), (z, z + .022), "plank_lt")
    for x, z, n, colors in ((.28, 1.503, 4, ("plate", "aguamarina", "lila", "plate")), (.68, 1.503, 3, ("yellow_lt", "canvas", "rosado")), (.68, 1.043, 4, ("canvas", "wall_blue", "plate", "flower_pink"))):
        for i in range(n):
            p.box((.33, .36, .062), (x, -.28, z + .031 + .062 * i), colors[i], .016)
    for x, c in ((.26, "wall_ochre"), (.66, "aguamarina")):
        p.box((.34, .40, .26), (x, -.28, .672), c, .010)
        flat(p, frame((x, -.481, .672), (1, 0, 0), UP), rect(-.060, .060, -.030, .030), "plate", .001)
        text(p, ("LANA", "FOTOS")[c == "aguamarina"], .026, frame((x, -.481, .672), (1, 0, 0), UP), "ink", 1.3, lift=.002)
    p.add(casas.basket("lila", "plank_lt"), at(.28, -.28, .030))
    return p


def closet_door(i):
    """Leaves 1 to 4 from the left as one faces them; the third one is a mirror."""
    w, d, h = CLOSET
    x0, x1 = ((-w / 2 + .004, -.505), (-.500, -.014), (.014, .500), (.505, w / 2 - .004))[i - 1]
    side, wide, foot, tall = (-1 if i % 2 else 1), x1 - x0, .030, h - .060
    q = Part()
    q.box((wide - .004, tall, .022), (wide / 2, tall / 2, 0), "plank_lt", .004)
    f = Matrix.Translation((0, 0, .011))
    if i == 3:
        flat(q, f, rect(.035, wide - .035, .10, tall - .06), "glass_lt", .001)
        flat(q, f, [(.050, .50), (.110, .42), (wide - .045, 1.25), (wide - .105, 1.33)], "plate", .002)
        flat(q, f, [(.140, .40), (.165, .37), (wide - .045, .85), (wide - .070, .88)], "plate", .002)
    else:
        for a, b in ((.060, .98), (1.03, tall - .060)):
            flat(q, f, rect(.055, wide - .055, a, b), "wall_white", .001)
            for k in range(1, 5):                                        # slats
                v = a + (b - a) * k / 5
                flat(q, f, rect(.055, wide - .055, v - .005, v + .005), "plank", .002)
    q.box((.018, .180, .022), (wide - .022, .98, .020), "chrome", .003)
    p = Part()
    m = frame((x0 if side < 0 else x1, -d - .012, foot), (1, 0, 0), UP)
    p.add(q, m if side < 0 else m @ Matrix.Diagonal((-1, 1, 1, 1)))
    return p, (x0 if side < 0 else x1, -d - .001, 0)


def dresser():
    """Long chest of drawers with a round mirror; back at y = 0, centred on x."""
    p = Part()
    w, d, h = DRESSER[1] - DRESSER[0], Y1 - DRESSER[2] - .012, .78
    p.box((w, d, h - .08), (0, -d / 2, .08 + (h - .08) / 2), "plank_lt")
    p.box((w - .06, d - .06, .08), (0, -d / 2 + .02, .04), "plank_dk")
    p.box((w + .010, d + .016, .026), (0, -d / 2 - .008, h + .005), "plank", .005)
    n = 3
    for i in range(n):
        for j in range(3):
            a, z, half = -w / 2 + w * (i + .5) / n, .090 + .228 * j, w / n / 2 - .012
            out = .075 if (i, j) == (2, 2) else 0                       # one was left open in a hurry
            block(p, (a - half, a + half), (-d - .018 - out, -d + .002), (z, z + .212), "wall_white" if (i + j) % 2 else "plate", .004)
            block(p, (a - .055, a + .055), (-d - .034 - out, -d - .016 - out), (z + .110, z + .126), "yellow")
    z = h + .018
    m = frame((.30, -.004, 1.42), (1, 0, 0), UP)
    p.lathe([(.335, 0), (.335, .024), (.300, .028)], 18, m @ V((0, 0, 0)), "plank", turn=m.to_3x3(), caps=(False, False))
    flat(p, m, round_points(0, 0, .305, 18), "glass_lt", .024)
    flat(p, m, [(-.20, -.10), (-.13, -.20), (.20, .12), (.12, .20)], "plate", .025)
    for i in range(9):                                                   # bulbs, like an actress; six of them still work
        a = math.tau * (i / 9 + .25)
        p.lathe([(.016, 0), (.016, .012), (.026, .030), (.020, .050), (0, .056)], 6, m @ V((.318 * math.cos(a), .318 * math.sin(a), .024)), "lamp" if i % 9 not in (2, 4, 7) else "wool_lt",
                turn=m.to_3x3(), slot=GLOW if i not in (2, 4, 7) else 0, caps=(False, False))
    # Perfume, a brush, a box for earrings, and somebody's picture with its back to the room.
    p.lathe([(.034, 0), (.040, .020), (.030, .065), (.012, .075), (.012, .090)], 6, (-.02, -.20, z), "flower_pink", colors=["flower_pink", "flower_pink", "flower_pink", "yellow"])
    p.lathe([(0, .088), (.016, .100), (0, .116)], 6, (-.02, -.20, z), "yellow", caps=(False, False))
    p.lathe([(.022, 0), (.022, .070), (.010, .080), (.010, .100)], 7, (.055, -.15, z), "glass_lt", colors=["glass_lt", "glass_lt", "canvas"])
    b = at(.10, -.33, z, 62)
    p.box((.060, .110, .022), b @ V((0, 0, .013)), "aguamarina", .008, turn=b.to_3x3())
    p.box((.020, .115, .014), b @ V((0, -.110, .013)), "aguamarina", .004, turn=b.to_3x3())
    p.add(recolor(casas.casket("plank", "lila")), at(-.22, -.20, z, 8))
    # Boxes in the dead corner behind the wardrobe, and a hat on top.
    p.box((.36, .30, .20), (-w / 2 + .24, -.20, z + .100), "lila", .010)
    p.box((.38, .32, .045), (-w / 2 + .24, -.20, z + .215), "canvas", .006)
    p.lathe([(.175, 0), (.170, .012), (.092, .016), (.086, .070), (.070, .095), (0, .098)], 12, (-w / 2 + .24, -.20, z + .238), "plank_lt", colors=["plank", "plank_lt", "flower_red", "plank_lt", "plank_lt"], caps=(True, False))
    return p


def window_seat():
    """Low chest under the window, where the morning found her awake. In world space."""
    p = Part()
    a, b, y0, y1, h = X0 + .012, BX - .012, Y0 + .012, -2.295, .42
    block(p, (a, b), (y0, y1), (.06, h), "plate", .006)
    block(p, (a + .02, b - .02), (y0, y1 - .04), (0, .06), "wood_dk")
    for i in range(4):
        x = a + (b - a) * (i + .5) / 4
        k = (b - a) / 8 - .010
        block(p, (x - k, x + k), (y1 - .002, y1 + .012), (.085, h - .020), "wall_white", .004)
    for i, c in enumerate(("lila", "lila", "lila")):
        x0, x1 = a + (b - a) * i / 3 + .006, a + (b - a) * (i + 1) / 3 - .006
        block(p, (x0, x1), (y0 + .02, y1 - .005), (h, h + .055), c, .020)
    x0, x1, y = X0 + BED[1] + .062, BX - .014, -1.03                    # the arm at the foot of the bed ends in a bookcase
    block(p, (x0, x1), (y1 + .004, y - .20), (.06, h), "plate", .006)
    block(p, (x0, x1), (y1 + .004, y - .04), (0, .06), "wood_dk")
    p.add(hollow(x1 - x0, .20, h - .06, .018, "plate", "wall_white", .004), at((x0 + x1) / 2, y - .20, .06, 180))
    block(p, (x0 + .018, x1 - .018), (y - .195, y - .010), (.235, .250), "plate")
    block(p, (x0 + .004, x1 - .004), (y1 - .001, y - .006), (h, h + .055), "lila", .020)
    rng = random.Random(12)
    for foot, tall in ((.078, .145), (.250, .140)):
        x = x0 + .026
        while x < x1 - .075:
            t, k = rng.uniform(.020, .040), tall * rng.uniform(.78, 1)
            block(p, (x, x + t), (y - .165, y - .030 - rng.uniform(0, .025)), (foot, foot + k), rng.choice(("zocalo_red", "wall_ochre", "aguamarina", "zocalo_blue", "rosado", "canvas", "knit", "leaf")))
            x += t + .002
    soft(p, (.36, .13, .34), (a + .24, y0 + .14, h + .225), "yellow_lt", .045, (spin(8, "X") @ spin(-6, "Y")).to_3x3())
    # Books in a pile, the last one face down, and a cup of tea turned to dust.
    for i, (w, d, c, t) in enumerate(((.21, .15, "zocalo_green", 6), (.20, .14, "wool_red", -8), (.18, .13, "wall_ochre", 12))):
        p.box((w, d, .030), (6.52, y0 + .22, h + .070 + .030 * i), c, turn=Matrix.Rotation(math.radians(t), 3, "Z"))
    m = at(6.52, y0 + .22, h + .145, 25)
    for s in (-1, 1):
        quad(p, [m @ V(q) for q in ((0, -.085, .040), (0, .085, .040), (s * .105, .085, .004), (s * .105, -.085, .004))], "flower_pink", (0, 0, 1))
    return p


def uniform():
    """What she did not wear that night: scrubs on a hanger, ironed, in (u, v, n)."""
    p = Part()
    p.box((.52, .080, .020), (0, 0, .010), "plank_lt", .005)
    for u in (-.19, 0, .19):
        rod(p, [(u, 0, .015), (u, .016, .090)], .011, "yellow", 6)
    q = Part()
    # Trousers behind the tunic, folded over the bar of the hanger.
    for s in (-1, 1):
        q.loft([[(s * .068 + x, y, -.50) for x, y in ((-.062, -.018), (.062, -.018), (.062, .018), (-.062, .018))], [(s * .078 + x, y, -1.12) for x, y in ((-.058, -.022), (.058, -.022), (.058, .022), (-.058, .022))]], "wall_green")
    q.add(tunic("aguamarina", "wall_green"), Matrix.Translation((0, -.024, 0)))
    # Badge without a name, watch pinned upside down as nurses wear it.
    q.box((.050, .006, .070), (-.085, -.076, -.255), "plate")
    q.box((.050, .008, .016), (-.085, -.077, -.228), "canvas_red")
    q.box((.012, .006, .034), (-.085, -.074, -.205), "steel")
    rod(q, [(-.030, -.074, -.235), (-.030, -.078, -.275)], .004, "chrome", 4)
    q.lathe([(.018, -.004), (.018, .004)], 9, (-.030, -.080, -.292), "chrome", axis="Y")
    q.lathe([(.014, .0045), (0, .005)], 9, (-.030, -.080, -.292), "plate", axis="Y", turn=Matrix(), caps=(False, False))
    p.add(q, frame((0, .010, .088), (1, 0, 0), (0, 0, 1)) @ Matrix() if False else Matrix(((1, 0, 0, 0), (0, 0, 1, .018), (0, -1, 0, .062), (0, 0, 0, 1))))
    # Her cap of the first year, on the next peg, and a lanyard.
    c = Matrix.Translation((.19, -.010, .045))
    p.loft([[c @ V((x, v, n)) for x, v, n in ((-.075, -.06, .010), (.075, -.06, .010), (.075, -.06, .070), (-.075, -.06, .070))], [c @ V((x, v, n)) for x, v, n in ((-.095, .040, .000), (.095, .040, .000), (.095, .040, .085), (-.095, .040, .085))]], "plate")
    p.loft([[c @ V((x, v, n)) for x, v, n in ((-.080, -.040, .072), (.080, -.040, .072), (.080, -.040, .077), (-.080, -.040, .077))], [c @ V((x, v, n)) for x, v, n in ((-.084, -.022, .076), (.084, -.022, .076), (.084, -.022, .081), (-.084, -.022, .081))]], "zocalo_blue")
    rod(p, [(-.200, -.300, .030), (-.215, .010, .070), (-.165, .010, .070), (-.180, -.300, .030)], .006, "canvas_red", 4)
    return p


def bedroom():
    p, rng = Part(), random.Random(77)
    planks(p, [(X0, BX, Y0, Y1)], rng)
    ceiling(p, X0, BX, Y0, Y1, "canvas")
    south = ((BX, Y0), (X0, Y0))
    for run, openings in ((south, [ROOM_WINDOW]), (((X0, Y0), (X0, Y1)), []), (((X0, Y1), (BX, Y1)), []), (((BX, Y1), (BX, Y0)), [ALCOBA])):
        holes = [hole(*run, o) for o in openings]
        wall(p, *run, LILA, holes, room=(ROOM_WINDOW, ALCOBA))
        dress(p, *run, holes, SKIRT, "knit")
    doorway(Part(), (p, None), "x", BX, LX, ALCOBA, "plate", rim=.07)
    # Curtains of somebody who sleeps by day: thick, dark, and drawn but for a hand's width.
    seen, u = face_of(*south), lambda x: BX - x
    window(p, seen, hole(*south, ROOM_WINDOW), 2, metal="plate")
    a, b = ROOM_WINDOW[:2]
    pole(p, seen, u(b + .08), u(a - .10), 2.255, .085, .014)
    dark = ("zocalo_blue", "wool_blue")
    twice(p, lambda q: drape(q, seen, (u(b + .06), u(b - .56)), (2.245, .56), .085, dark, 12, .026, .02))
    twice(p, lambda q: drape(q, seen, (u(a - .08), u(a + .50)), (2.245, .56), .085, dark, 12, .026, .02))

    p.add(window_seat())
    m = at(X0 + .014, BED_Y, 0, 90)
    p.add(casas.bed(*BED, ("plank", "plank_dk"), ("yellow_lt", "canvas", "yellow_lt", "rosado", "canvas", "rosado"), 2, "plate"), m)
    soft(p, (.36, .13, .32), m @ V((0, -.46, .690)), "aguamarina", .045, (m @ spin(-24, "X")).to_3x3())
    p.add(suitcase(), CASE_AT)
    # Beside it: the list, and the jumper that did not get in.
    q = at(5.42, -1.00, .5465, 170)
    p.add(note(.19, .22, ("MALETA", "SACO", "FOTOS", "RADIO"), "paper", "wool_blue", .024, (1, 2), 1.75, None), q)
    for i, c in enumerate(("canvas", "zocalo_green")):
        q = at(5.40, -1.86, .546 + .058 * i, 10 + 6 * i)
        p.box((.30, .24, .056), q @ V((0, 0, .028)), c, .018, turn=q.to_3x3())
    # Night table, a lamp left on, the alarm clock, and a mask to sleep in the sun.
    x, y = NIGHT
    p.add(recolor(casas.night_table(("plank_lt", "plate", "plank")), chrome="yellow"), at(x, y, 0, 90))
    p.add(casas.small_lamp("yellow_lt", "aguamarina"), at(x - .06, y - .09, .584))
    p.add(recolor(apto.alarm_clock(), cart_green="flower_pink"), at(x + .06, y - .11, .584, 80))
    q = at(x + .075, y + .10, .584, 74)
    for s in (-1, 1):
        flat(p, q, round_points(s * .040, 0, .038, 8, .72), "lila", .004)
        flat(p, q, [(s * .040 - .022, .002), (s * .040 + .022, .002), (s * .040 + .014, -.010), (s * .040 - .014, -.010)], "ink", .0052)
    flat(p, q, rect(-.030, .030, -.012, .012), "lila", .0036)
    # Pictures in a garland over the bed: hills, sea, a dog, a cake.
    line = [(BED_Y - Y0 + (i / 8 - .5) * 1.50, 1.92 - .13 * math.sin(math.pi * ((i / 4) % 1)) if i % 4 else 1.92) for i in range(9)]
    rod(p, [BED_W @ V((a, b, .012)) for a, b in line], .004, "wood_dk", 3)
    for i, (a, b) in enumerate(line):
        if i % 4 == 0:
            p.box((.014, .014, .022), BED_W @ V((a, b, .010)), "chrome", turn=BED_W.to_3x3())
            continue
        q = on(BED_W, a, b - .085, .010, rng.uniform(-6, 6))
        p.box((.120, .145, .003), q @ V((0, 0, .001)), "plate", turn=q.to_3x3())
        flat(p, q, rect(-.050, .050, -.040, .062), ("glass_lt", "yellow_lt", "rosado")[i % 3], .0032)
        if i % 3 == 0:
            flat(p, q, [(-.050, -.040), (.050, -.040), (.050, .000), (.015, .035), (-.020, .005), (-.050, .015)], "hill_b", .0044)
        elif i % 3 == 1:
            flat(p, q, rect(-.050, .050, -.040, .010), "wall_blue", .0044)
            flat(p, q, round_points(.020, .030, .014, 7), "canvas_red", .0044)
        else:
            flat(p, q, rect(-.030, .030, -.030, .000), "canvas", .0044)
            flat(p, q, rect(-.030, .030, .000, .012), "canvas_red", .0044)
            flat(p, q, rect(-.003, .003, .012, .036), "yellow", .0044)
        p.box((.014, .030, .010), q @ V((0, .076, .004)), "plank_lt", turn=q.to_3x3())
    # Slippers on a small rug, facing the way she got up.
    for i, (r, c) in enumerate(((.40, "canvas"), (.33, "flower_pink"), (.24, "canvas"))):
        flat(p, Matrix.Translation((5.42, -.36, 0)), round_points(0, 0, r, 16, .78), c, .0055 + .0012 * i)
    for s in (-1, 1):
        p.add(slipper(), at(5.42 + s * .062, -.40, .009, 180 + 6 * s))
    p.add(uniform(), on(BED_W, .16 - Y0, 1.72))

    p.add(closet_body(), CLOSET_AT)
    a, b, _ = DRESSER
    p.add(dresser(), at((a + b) / 2, Y1 - .006))
    # Tall mirror and a hamper on the wall towards the bathroom.
    q = casas.mirror(.52, 1.40, "plank_lt")
    p.add(q, on(BED_E, Y1 - 1.76, 1.06))
    p.lathe([(.170, 0), (.205, .44), (.215, .44), (.215, .47), (.190, .47)], 10, (6.715, 2.850, 0), "plank_lt", colors=["plank_lt", "plank", "plank", "plank_dk"], caps=(True, False))
    p.lathe([(.192, .440), (.120, .500), (0, .510)], 10, (6.715, 2.850, 0), "wall_white", caps=(False, False))
    bed_lamp(p)
    return p


def bed_lamp(p):
    globe(p, 5.75, -.05, False)


# -- doors ---------------------------------------------------------------------------
PAINTED = ("wall_white_dk", "plate", "wall_white")


def door_alcoba():
    """Painted white, with a sign for whoever knocks at noon. It folds back flat to the wall."""
    w, h, t = ALCOBA[1] - ALCOBA[0] - .016, 2.10, .044
    p = leaf(w, h, [(.16, .92), (1.06, 1.96)], PAINTED, t, .110)
    for s in (1, -1):
        knob(p, w - .058, 1.0, s * t / 2, deep=.55)
    q = Part()
    q.box((.40, .26, .008), (0, 0, .004), "zocalo_blue", .003)
    flat(q, Matrix(), rect(-.190, .190, -.120, .120), "wool_blue", .0085)
    text(q, "SHHH", .070, Matrix.Translation((-.040, .062, 0)), "yellow_lt", 1.5, 1.9, lift=.0095)
    for i, words in enumerate(("DUERMO", "DE DÍA")):
        text(q, words, .040, Matrix.Translation((-.040, -.018 - i * .062, 0)), "plate", 1.4, 1.7, lift=.0095)
    # Crescent moon: a disc and the night that eats it.
    flat(q, Matrix(), round_points(.140, .052, .034, 10), "yellow_lt", .0095)
    flat(q, Matrix(), round_points(.155, .060, .028, 10), "wool_blue", .0105)
    for u, v in ((.120, -.040), (.160, -.075)):
        flat(q, Matrix(), star(u, v, .012, 4, .4), "plate", .0095)
    rod(q, [(-.15, .125, .004), (0, .215, .004), (.15, .125, .004)], .003, "canvas", 4)
    p.add(q, Matrix.Translation((w / 2, 1.52, t / 2 + .001)) @ spin(-2))
    x = BX + .006 + t / 2
    out = Part()
    out.add(p, frame((x, ALCOBA[0] + .008, .010), (0, 1, 0), UP))
    return out, (BX - .034, ALCOBA[0] + .008, 0)


def door_bano():
    w, h, t = BATH[1] - BATH[0] - .016, 2.10, .044
    p = leaf(w, h, [(.16, .92), (1.06, 1.96)], PAINTED, t, .110)
    for s in (1, -1):
        knob(p, w - .058, 1.0, s * t / 2, deep=.5)
    q = Part()
    # Seen from the bathroom the hinge is on the right: at the wall of the bedroom.
    q.add(p, frame((BATH[0] + .008, BY0 - .005 - t / 2, .010), (1, 0, 0), UP))
    return q, (BATH[0] + .008, BY0 - .005, 0)


def doors_ropas():
    """502's folding doors, mirrored. The left half, as one faces them, is towards the street."""
    turned = Matrix.Translation((M, 0, 0)) @ Matrix.Diagonal((-1, 1, 1, 1))
    found = {}
    for side, name in ((1, "l"), (-1, "r")):
        for piece, (part, pivot) in zip(("", "_fold"), apto.door_ropas(side)):
            p = Part()
            p.add(recolor(part, wall_white="canvas"), turned)
            found[f"ropas_{name}{piece}"] = (p, tuple(turned @ V(pivot)))
    return found


def mirror_door():
    w, d, h, z = BOX
    p = Part()
    q = Part()
    q.box((w - .004, h - .004, .016), (w / 2, h / 2, 0), "plate", .003)
    f = Matrix.Translation((0, 0, .008))
    flat(q, f, rect(.018, w - .018, .018, h - .018), "glass_lt", .001)
    flat(q, f, [(.030, .150), (.090, .060), (w - .030, .330), (w - .090, .420)], "plate", .002)
    q.box((.012, .050, .012), (w - .012, .060, .012), "chrome")
    p.add(q, frame((-w / 2, -d - .009, 0), (1, 0, 0), UP))
    return p, (-w / 2, -d - .001, 0)


# -- assembly -------------------------------------------------------------------
ROOMS = (("shell", shell), ("kitchen", kitchen), ("living", living), ("nook", nook), ("laundry", laundry), ("bathroom", bathroom), ("bedroom", bedroom))
OPEN = {"alcoba": 174, "bano": 92, "ropas_l": -88, "ropas_l_fold": 176, "ropas_r": 88, "ropas_r_fold": -176, "nevera": 98, "alacena_l": -90, "alacena_r": 90,
        "botiquin": -150, "armario_1": -86, "armario_2": 86, "armario_3": -86, "armario_4": 86}

K = east(sum(COUNTER_Y) / 2)
# name: (position, direction that its -Y axis takes)
SPOTS = {
    "barra": ((11.17, .30, .985), (0, 1)), "alacena": (tuple(K @ V((-.12, -.17, HIGH + .044))), (-1, 0)), "nevera": (tuple(FRIDGE_AT @ V((-.06, -.28, .770))), (-1, 0)),
    "mesa": ((7.64, -1.80, .744), (1, 0)), "sala": ((10.32, -1.96, .405), (-1, 0)), "escritorio": ((9.02, 1.27, .745), (0, -1)), "lavadora": ((8.92, 2.55, .862), (1, 0)),
    "botiquin": (tuple(at(BATH1 - .002, BASIN_Y, 0, -90) @ V((.005, -.062, BOX[3] + .176))), (-1, 0)), "mesa_noche": ((4.93 - .04, -.36, .586), (1, 0)), "maleta": (tuple(CASE_AT @ V((.14, -.27, .024))), (0, 1)),
    "armario": (tuple(CLOSET_AT @ V((.27, -.34, 1.043))), (1, 0)), "tocador": ((5.98, 2.82, .799), (0, -1)),
}
LIGHTS = {
    "window": ((sum(WINDOW[:2]) / 2 + .38, Y0 - .02, 1.70), (0, 1)), "window_table": ((sum(TABLE_WINDOW[:2]) / 2, Y0 - .02, 1.65), (0, 1)), "window_alcoba": ((sum(ROOM_WINDOW[:2]) / 2 + .02, Y0 - .02, 1.70), (0, 1)),
    "bar": ((*LAMP, 1.93), (0, -1)), "passage": ((*GLOBE, CEIL - .45), (0, -1)), "bathroom": ((7.56, BY0 + .10, 2.34), (0, 1)), "tocador": (((DRESSER[0] + DRESSER[1]) / 2 + .30, Y1 - .38, 1.55), (0, -1)), "alcoba": ((NIGHT[0] - .06, NIGHT[1] - .09, .584 + .36), (1, 0)),
}


def placed(piece, matrix):
    p = Part()
    p.add(piece[0], matrix)
    return p, tuple(matrix @ V(piece[1]))


def build():
    torre.start()
    root = kit.empty("apto_501")
    objects = [root]
    for name, make in ROOMS:
        objects.append(make().finish(f"{name}_501", root))
    up = Matrix.Translation((CUP_X, 0, HIGH + .022))
    pieces = {"alcoba": door_alcoba(), "bano": door_bano(), **doors_ropas(), "nevera": placed(fridge_door(), FRIDGE_AT), "alacena_l": placed(alacena(-1), K @ up), "alacena_r": placed(alacena(1), K @ up),
              "botiquin": placed(mirror_door(), at(BATH1 - .002, BASIN_Y, BOX[3], -90)), **{f"armario_{i}": placed(closet_door(i), CLOSET_AT) for i in (1, 2, 3, 4)}}
    for name, degrees in OPEN.items():
        part, pivot = pieces[name]
        obj = part.finish(f"door_501_{name}", root, at=(pivot[0], pivot[1], 0))
        obj["open"] = degrees
        objects.append(obj)
    for kind, marks in (("spot", SPOTS), ("light", LIGHTS)):
        for name, (place, look) in marks.items():
            mark = kit.empty(f"{kind}_501_{name}")
            mark.parent = root
            mark.empty_display_type, mark.empty_display_size = "ARROWS", .15
            mark.location = place
            mark.rotation_euler.z = math.atan2(look[1], look[0]) + math.pi / 2
            objects.append(mark)
    for side in "lr":
        child, parent = bpy.data.objects[f"door_501_ropas_{side}_fold"], bpy.data.objects[f"door_501_ropas_{side}"]
        child.parent = parent
        child.location = child.location - parent.location
    return objects


# -- pictures -------------------------------------------------------------------
EYE = 1.65
VIEWS = {
    "entrance": ((10.30, 3.02, EYE), (10.10, -.6, 1.00)), "front_out": ((10.10, .75, EYE), (10.35, 3.1, 1.15)), "kitchen": ((9.80, .75, EYE), (11.6, 1.75, 1.05)), "kitchen_n": ((10.30, .65, EYE), (11.3, 2.75, .95)),
    "bar": ((10.35, -1.15, EYE), (11.05, .60, 1.10)), "living": ((7.95, -.75, EYE), (11.2, -2.0, .80)), "living_e": ((10.95, -.55, EYE), (7.6, -2.2, .90)), "living_n": ((10.70, -2.05, EYE), (8.6, 0, 1.10)),
    "table": ((8.75, -.95, EYE), (7.35, -2.3, .95)), "sofa": ((10.95, -1.15, EYE), (9.30, -2.05, .60)), "plants": ((9.98, -1.05, EYE), (10.75, -2.7, .60)), "huesito": ((9.10, -1.55, 1.50), (8.45, -.20, 1.10)),
    "passage": ((9.95, .55, EYE), (6.4, .50, 1.10)), "passage_e": ((7.45, .55, EYE), (11.4, .80, 1.05)), "nook": ((9.10, .22, EYE), (9.0, 1.6, 1.15)), "screen": ((8.75, 1.02, EYE), (8.75, .05, 1.45)), "laundry": ((10.35, 2.30, EYE), (8.5, 2.40, .95)),
    "bathroom": ((7.50, 1.24, EYE), (7.95, 3.0, .80)), "bath_back": ((7.45, 2.75, EYE), (8.05, 1.2, .95)), "bedroom": ((6.88, .52, EYE), (4.9, -1.0, .75)), "bed": ((6.45, -.35, EYE), (5.2, -2.2, .60)),
    "vestier": ((6.55, -.35, EYE), (4.95, 2.4, .95)), "tocador": ((6.45, 1.05, EYE), (5.6, 3.0, .85)), "bed_back": ((5.55, .30, EYE), (6.96, .0, 1.0)), "closet": ((6.45, 1.45, EYE), (4.6, 1.75, 1.05)), "ropas": ((10.75, 2.15, EYE), (8.6, 2.38, .95)), "fridge": ((9.95, 2.15, EYE), (11.6, 1.95, 1.15)), "duck": ((7.75, 1.55, 1.5), (7.45, 2.6, .5)), "calendar": ((9.0, .75, 1.55), (9.0, 1.6, 1.50)), "botiquin": ((7.55, 1.62, 1.6), (8.36, 1.46, 1.55)), "uniform": ((6.05, .16, EYE), (4.53, .14, 1.15)), "case": ((5.95, -.45, 1.55), (5.88, -1.6, .55)),
}


def imported(folder=None):
    """The delivered file, not the working scene."""
    bpy.ops.import_scene.gltf(filepath=os.path.join(folder or kit.MODELS, "apto_501.glb"))
    for obj in bpy.context.selected_objects:
        obj.rotation_mode = "XYZ"
    bpy.context.view_layer.update()


def opened(share=1.0):
    for obj in bpy.data.objects:
        if "open" in obj:
            obj.rotation_euler.z += math.radians(obj["open"]) * share
    bpy.context.view_layer.update()


def lit(day=1.0):
    """Stand-ins for the game's lights, on the exported marks: a low sun through the
    curtains, cold sky behind the glass and the lamps she left on."""
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("street")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (*kit.linear("C4D3DE"), 1)
    back.inputs[1].default_value = 1.4 * day

    def lamp(kind, place, energy, color, aim=None, **more):
        data = bpy.data.lights.new("lamp", kind)
        data.energy, data.color = energy, kit.linear(color)
        for key, value in more.items():
            setattr(data, key, value)
        obj = bpy.data.objects.new("lamp", data)
        obj.location = place
        if aim:
            obj.rotation_euler = V(aim).to_track_quat("-Z", "Z" if kind == "AREA" else "Y").to_euler()
        obj.visible_camera = obj.visible_glossy = False
        scene.collection.objects.link(obj)

    mark = lambda name: bpy.data.objects["light_501_" + name].matrix_world.translation
    lamp("SUN", (0, 0, 5), 9 * day, "FFE2B0", (.20, .74, -.62), angle=math.radians(.8))
    for name, power, wide in (("window", 18, 1.1), ("window_table", 10, .7), ("window_alcoba", 9, .30)):
        q = mark(name)
        lamp("AREA", (q.x, Y0 + (.20 if name == "window_alcoba" else .10), 1.75), power * day, "A9C4E0", (0, 1, -.45), shape="RECTANGLE", size=wide, size_y=.9)
    lamp("AREA", (9.3, -1.4, 2.35), 8, "7F9CC4", (0, 0, -1), shape="DISK", size=2.4)
    lamp("AREA", (10.1, 2.0, 2.45), 3, "7F9CC4", (0, 0, -1), shape="DISK", size=1.2)
    lamp("AREA", (5.9, .9, 2.45), 5, "8D8FC4", (0, 0, -1), shape="DISK", size=1.8)
    for name, power, color in (("bar", 15, "FFC98A"), ("passage", 14, "FFD9A0"), ("bathroom", 9, "FFF1D8"), ("tocador", 9, "FFDFB0"), ("alcoba", 12, "FFB870")):
        lamp("POINT", mark(name) - V((0, 0, .03)), power, color, shadow_soft_size=.08)


def plan(path, samples=48):
    """From above without the ceilings, turned like the plan: street on top."""
    middle = V(((X0 + X1) / 2, (Y0 + Y1) / 2, 12))
    kit.shoot(path, middle, middle - V((0, .0001, 12)), 50, (16, 9), 1)
    scene, cam = bpy.context.scene, bpy.context.scene.camera
    cam.data.type, cam.data.ortho_scale, cam.data.clip_start = "ORTHO", X1 - X0 + .55, 12 - 2.40
    cam.rotation_euler = (0, 0, math.pi)
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1180
    scene.cycles.samples = samples
    noon = bpy.data.objects.new("noon", bpy.data.lights.new("noon", "SUN"))
    noon.data.energy, noon.rotation_euler = 2.4, (math.radians(12), math.radians(-14), 0)
    scene.collection.objects.link(noon)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.split("_501")[0] in dict(ROOMS)]:
        bm = kit.bmesh.new()
        bm.from_mesh(o.data)
        kit.bmesh.ops.delete(bm, geom=[f for f in bm.faces if all((o.matrix_world @ v.co).z > CEIL - .001 for v in f.verts)], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(noon)
    cam.data.type, cam.data.clip_start = "PERSP", .05


def look(folder, wanted):
    imported()
    if "open" in wanted:
        opened()
    lit()
    for name in sorted((n for n in wanted if n != "open"), key=lambda n: n == "top"):
        path = os.path.join(folder, f"a501_{name}{'_open' if 'open' in wanted else ''}.png")
        if name == "top":
            plan(path, 24)
        else:
            kit.shoot(path, *VIEWS[name], apto.LENS, (960, 540), 24)
            bpy.context.scene.camera.data.clip_start = .05
        print("LOOK", path)


SHEET = ("entrance", "kitchen", "bar", "living", "living_e", "huesito", "nook", "passage", "ropas", "bathroom", "bedroom", "vestier")


def preview():
    """Twelve looks into the rooms on one sheet, three to a row, and the flat from above."""
    import tempfile
    import numpy as np
    imported()
    lit()
    w, h, rows = 800, 450, []
    with tempfile.TemporaryDirectory() as folder:
        for name in SHEET:
            path = os.path.join(folder, name + ".png")
            leaves = [o for o in bpy.data.objects if name == "ropas" and o.name.startswith("door_501_ropas")]
            for o in leaves:
                o.rotation_euler.z += math.radians(o["open"])
            kit.shoot(path, *VIEWS[name], apto.LENS, (w, h), 64)
            for o in leaves:
                o.rotation_euler.z -= math.radians(o["open"])
            image = bpy.data.images.load(path)
            pixels = np.empty(w * h * 4, np.float32)
            image.pixels.foreach_get(pixels)
            rows.append(pixels.reshape(h, w, 4))
    sheet_ = np.concatenate([np.concatenate(rows[i:i + 3], 1) for i in range(0, 12, 3)][::-1], 0)
    out = bpy.data.images.new("sheet", w * 3, h * 4)
    out.pixels.foreach_set(sheet_.ravel())
    out.filepath_raw, out.file_format = os.path.join(kit.PREVIEWS, "apto_501.png"), "PNG"
    out.save()
    plan(os.path.join(kit.PREVIEWS, "apto_501_planta.png"), 96)


def deliver():
    objects = build()
    print("STATS", kit.stats(objects))
    for obj in objects:
        if obj.type == "MESH":
            print("STATS %-26s %6d%s" % (obj.name, kit.stats([obj])[0], "  open %g" % obj["open"] if "open" in obj else ""))
    kit.save_blend("apto_501")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    path = os.path.join(kit.MODELS, "apto_501.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_extras=True)
    print("EXPORT", path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2:])
    elif wanted[:1] == ["preview"]:
        preview()
    else:
        deliver()
