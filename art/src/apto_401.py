"""Flat 401 of the tower: one room, the home of an old man who drove the cable car all his life.

In the axes of torre.py (metres, Z up, street towards -Y) and built with its floor at z = 0; its
root hangs one storey below 501. torre.py owns the front door: its leaf, the lining of the opening
and the casing towards the hallway. Its node `hull_401` has to go when this file is loaded.

Every name carries 401, but for `prop_tarjeta`, the card on the uniform, which the game takes
away. `bano_401` is shut for good. `use_*`, `spot_401_*` and `light_401*` are marks.

Run: Blender --background --factory-startup --python apto_401.py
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
import carrito_arepas
import kit
import torre

# The open houses thin out the parts of these modules for themselves; here they stay whole.
KEEP = [(module, module.Part, getattr(module, "rod", None)) for module in (apto, torre, carrito_arepas)]
import casas_abiertas as houses

for module, part, rod_ in KEEP:
    module.Part = part
    if rod_:
        module.rod = rod_
from apartamento import (CEIL, UP, Part, at, block, boards, ceiling, drape, dress, face_of, flat, hole, hollow, knob, leaf, quad, rod, round_points, spin, wall,
                         window, wooden_chair)
from kit import GLOW, frame, text
from torre import hand, rect

V = Vector

# -- plan -----------------------------------------------------------------------
X0, X1, Y0, Y1 = 8.50, 11.60, apto.Y0, apto.Y1              # clear inside: 3.10 x 5.90
FRONT = torre.D501
WINDOW = (9.68, 11.08, .95, 2.05)
BATH = (.80, 1.56, 2.05)                                    # along y, on the west wall
OPENINGS = (FRONT, WINDOW, BATH)
SAND = ("cover", "wall_white")

BED = at(9.005, Y0 + .02, 0, 180)                           # head against the street
NIGHT = at(X0 + .195, -.58, 0, 90)                          # night table, its front towards the room
JACKET = at(X0 + .062, .13, 1.80, 90)                       # the hanger's hook
TABLE = (11.235, -.74, .72, .70, .74)                       # middle, size and height
STOVE_Y, COUNTER_Y = 1.90, 2.62
SHELF_Y, SHELF_Z = .80, 1.42
LAMP = (11.10, -.74, 1.72)
east = lambda y, z=0.0, turn=0.0: at(X1 - .006, y, z, -90 + turn)
EAST, WEST = face_of((X1, Y1), (X1, Y0)), face_of((X0, Y0), (X0, Y1))
on_east = lambda y, z, n=0.0, turn=0.0: EAST @ Matrix.Translation((Y1 - y, z, n)) @ spin(turn)


# -- the room ----------------------------------------------------------------------
def shell():
    """Floor, walls, ceiling, the window behind its drawn curtain, and the dark hull."""
    p, rng = Part(), random.Random(401)
    boards(p, X0, X1, Y0, Y1, rng, .52, ("plank_dk", "cover_dk", "plank_dk", "wood_lt"))
    ceiling(p, X0, X1, Y0, Y1)
    south = ((X1, Y0), (X0, Y0))
    for run, openings in ((south, [WINDOW]), (((X0, Y0), (X0, Y1)), [BATH]), (((X0, Y1), (X1, Y1)), [FRONT]), (((X1, Y1), (X1, Y0)), [])):
        holes = [hole(*run, o) for o in openings]
        wall(p, *run, SAND, holes, room=OPENINGS)
        dress(p, *run, holes, "wood_dk", "wood")
    a, b, top = FRONT                                       # the casing on this side of the tower's door
    ns = (Y1 - .026, Y1 + .020)
    for xs, zs in (((a - .09, a + .004), (0, top + .09)), ((b - .004, b + .09), (0, top + .09)), ((a + .004, b - .004), (top - .004, top + .09))):
        block(p, xs, ns, zs, "wood", .007)
    # Behind the curtain only daylight is seen, never the street.
    seen, u = face_of(*south), lambda x: X1 - x
    window(p, seen, hole(*south, WINDOW), 2, metal="chrome", pane=("canvas", GLOW))
    x0, x1 = WINDOW[:2]
    rod(p, [seen @ V((u(x1 + .16), 2.255, .085)), seen @ V((u(x0 - .16), 2.255, .085))], .012, "wood", 6)
    for x in (x1 + .12, x0 - .12):
        block(p, (x - .012, x + .012), (Y0, Y0 + .10), (2.235, 2.275), "wood_dk", .004)
    cloth = ("wall_terra_dk", "wall_terra", "wall_terra_dk", "tile_a")
    middle = (x0 + x1) / 2
    drape(p, seen, (u(x1 + .02), u(middle + .022)), (2.245, .80), .085, cloth, 11, .024)
    drape(p, seen, (u(middle - .026), u(x0 - .02)), (2.245, .80), .085, cloth, 11, .024)
    apto.bulb(p, *LAMP, "green_wood_dk")
    p.box((.075, .008, .115), (FRONT[1] + .22, Y1 - .004, 1.22), "plate")
    p.box((.028, .008, .048), (FRONT[1] + .22, Y1 - .010, 1.22), "canvas")
    # Hull: it only stops the light of the storeys around.
    a, b, c, d, e, f = X0 - .072, X1 + .08, Y0 - apto.STREET + .008, (Y1 + apto.HALL) / 2, -.086, CEIL + .086
    quad(p, [(a, c, e), (b, c, e), (b, c, f), (a, c, f)], "inside", (0, -1, 0))
    q = Part()
    quad(q, [(a, d, e), (b, d, e), (b, d, f), (a, d, f)], "inside", (0, 1, 0))
    gone = q.cut(q.bm.faces[:], [(FRONT[0], 0), (FRONT[1], 0), (FRONT[1], FRONT[2]), (FRONT[0], FRONT[2])], "Y")
    kit.bmesh.ops.delete(q.bm, geom=gone, context="FACES_ONLY")
    p.add(q)
    for x, s in ((a, -1), (b, 1)):
        quad(p, [(x, c, e), (x, d, e), (x, d, f), (x, c, f)], "inside", (s, 0, 0))
    for z, look in ((e, -UP), (f, UP)):
        quad(p, [(a, c, z), (b, c, z), (b, d, z), (a, d, z)], "inside", look)
    return p


# -- where he cooked and ate -----------------------------------------------------------
def kitchen():
    """Two burners' worth of kitchen, everything washed and in its place."""
    p = Part()
    p.add(houses.stove(.52, .54, "wall_white"), east(STOVE_Y))
    p.add(houses.counter(.86, .54, .86, .16, "plank_lt", "wall_white", ("wall_green", "canvas")), east(COUNTER_Y))
    houses.splash(p, EAST, Y1 - COUNTER_Y - .43, Y1 - STOVE_Y + .26, .885, 1.40, "plate", "wall_green")
    k = east(STOVE_Y)
    p.add(apto.chocolatera(), k @ at(-.125, -.39, .888, -60))
    k = east(COUNTER_Y)
    for i in range(6):                                       # rack with one cup upside down
        p.box((.20, .005, .050), k @ V((-.27, -.13 - i * .042, .890)), "chrome", turn=k.to_3x3())
    for s in (-1, 1):
        p.box((.005, .25, .008), k @ V((-.27 + s * .10, -.235, .868)), "chrome_dk", turn=k.to_3x3())
    p.add(apto.mug("plate", "zocalo_red"), k @ Matrix.Translation((-.27, -.21, .995)) @ spin(180, "X"))
    p.lathe([(.045, 0), (.045, .13), (.030, .14)], 8, k @ V((-.05, -.13, .86)), "yellow_dk", colors=["yellow_dk", "canvas"])       # the tin of coffee
    return p


def plate(used):
    p = Part()
    p.lathe([(.070, 0), (.118, .018), (.112, .021), (.075, .008), (0, .008)], 11, (0, 0, 0), "plate", colors=["plate", "zocalo_red", "plate", "plate"], caps=(True, False))
    if used:                                                 # rice, beans, and the fork across
        for x, y, c in ((.030, .020, "wool_dk"), (-.020, .040, "canvas"), (.045, -.022, "canvas"), (.010, -.035, "wool_dk"), (-.045, -.005, "arepa")):
            p.box((.016, .012, .006), (x, y, .011), c, turn=Matrix.Rotation(x * 40, 3, "Z"))
        flat(p, Matrix(), [(-.050, -.030), (.010, -.052), (.040, -.010), (.010, .030), (-.030, .020)], "wool", .0086)
    return p


def cutlery(p, m, x, long=.17):
    p.box((.010, long, .004), m @ V((x, 0, .002)), "steel", turn=m.to_3x3())
    p.box((.022, .045, .005), m @ V((x, long * .42, .0025)), "steel", turn=m.to_3x3())


def table():
    """Laid for two; only he ate. The letter lies between both plates."""
    p = Part()
    x, y, w, d, h = TABLE
    p.add(houses.table(w, d, h, "wood", "wood_dk"), at(x, y))
    for side, used in ((1, True), (-1, False)):
        m = at(x + .02, y + side * .215, h, 0 if side < 0 else 180)
        q = [m @ V(c) for c in ((-.21, -.115, .0015), (.21, -.115, .0015), (.21, .115, .0015), (-.21, .115, .0015))]
        quad(p, q, "wall_green", UP)
        p.add(plate(used), m @ Matrix.Translation((0, 0, .002)))
        if used:
            cutlery(p, m @ Matrix.Translation((.055, .02, .020)) @ spin(38), 0)
            cutlery(p, m, .165)
        else:
            for u in (-.150, .150, .172):
                cutlery(p, m, u)
            p.box((.060, .110, .006), m @ V((-.182, 0, .005)), "wall_white", turn=m.to_3x3())
        cup = m @ at(-.155 if used else .155, .140, 0, 40)
        p.add(apto.mug("plate", "zocalo_red"), cup)
        flat(p, cup, round_points(0, 0, .033, 9), "wool_dk" if used else "wall_white_dk", .0635 if used else .0632)
    p.add(wooden_chair(1, "plank", "wood_dk"), at(x + .02, y + .56, 0, 14))         # his, pushed back
    p.add(wooden_chair(1, "plank", "wood_dk"), at(x, y - .45, 0, 180))              # the other one, in its place
    m = at(x - .235, y - .005, h, 82)                                                # what he wrote
    p.box((.150, .200, .0024), m @ V((0, 0, .0016)), "paper", turn=m.to_3x3())
    rng = random.Random(9)
    for i in range(8):
        a, b = -.060, .060 - (0 if i % 4 else .035) - rng.uniform(0, .012)
        flat(p, m, rect(a, b, .068 - i * .0185, .0715 - i * .0185), "wool_blue", .0036)
    rod(p, [m @ V((.095, -.06, .006)), m @ V((.080, .075, .006))], .0045, "zocalo_blue", 5)
    return p


# -- where he slept --------------------------------------------------------------------
def bedroom():
    p = Part()
    p.add(houses.bed(.90, 1.90, ("wood", "wood_dk"), ("wool_blue", "wool_blue", "canvas", "wool_blue"), 1, "wall_white"), BED)
    q = Part()                                               # night table with its drawer pulled out
    for x in (-1, 1):
        for y in (-1, 1):
            q.box((.036, .036, .36), (x * .19, y * .155, .18), "wood_dk")
    q.box((.42, .35, .20), (0, 0, .46), "wood")
    q.box((.46, .39, .024), (0, 0, .572), "wood_dk")
    q.box((.37, .31, .016), (0, 0, .15), "wood")
    q.add(hollow(.34, .20, .095, .010, "wood_lt", "plank_lt", 0, top=True), at(0, -.176, .400))
    q.box((.37, .016, .135), (0, -.383, .455), "wood_lt")
    q.box((.03, .02, .02), (0, -.400, .455), "chrome")
    p.add(q, NIGHT)
    p.add(houses.cup("glass_lt", .032, .09), NIGHT @ at(-.10, .05, .584, 30))
    # The hill from the other side of the city, over the table.
    p.add(apto.monserrate(.66, .46), on_east(TABLE[1], 1.50, .002, -.8))
    return p


def car():
    """The cable car that he carved himself, hanging from its cable on a stand; along x."""
    p = Part()
    p.box((.36, .10, .022), (0, 0, .011), "wood_dk", .004)
    for s in (-1, 1):
        p.box((.016, .024, .270), (s * .160, 0, .150), "wood")
    rod(p, [(-.160, 0, .278), (.160, 0, .278)], .0035, "wool_lt", 4)
    p.box((.170, .078, .100), (0, 0, .110), "plank", .008)
    p.box((.180, .086, .014), (0, 0, .166), "plank_dk", .003)
    p.box((.174, .082, .014), (0, 0, .082), "plank_dk")
    for s in (-1, 1):
        m = frame((0, s * .0395, .126), (-s, 0, 0), UP)
        for i in range(3):
            flat(p, m, rect(-.072 + i * .050, -.028 + i * .050, -.020, .022), "wood_dk", .001)
    for s in (-1, 1):
        m = frame((s * .0855, 0, .126), (0, s, 0), UP)
        flat(p, m, rect(-.026, .026, -.020, .022), "wood_dk", .001)
    p.box((.014, .014, .090), (0, 0, .216), "wood_dk")
    for s in (-1, 1):
        p.lathe([(.016, -.006), (.016, .006)], 8, (s * .028, 0, .284), "plank_dk", axis="Y")
    p.box((.080, .012, .012), (0, 0, .264), "wood_dk")
    return p


def bell():
    """Small brass bell with a wooden handle."""
    p = Part()
    p.lathe([(.048, 0), (.044, .010), (.030, .038), (.024, .060), (.010, .070)], 9, (0, 0, 0), "yellow", colors=["yellow_dk", "yellow", "yellow", "yellow_dk"], caps=(True, True))
    p.lathe([(.007, .068), (.012, .090), (.010, .120), (0, .130)], 7, (0, 0, 0), "wood", caps=(False, False))
    return p


def old_radio():
    """Wooden set of valves: cloth, a glass scale and two knobs; back at y = 0."""
    p = Part()
    p.box((.44, .20, .27), (0, -.10, .147), "wood", .022)
    for s in (-1, 1):
        p.box((.05, .16, .014), (s * .15, -.10, .007), "wood_dk")
    m = frame((0, -.2002, .147), (1, 0, 0), UP)
    flat(p, m, rect(-.195, .195, -.012, .110), "wood_dk", .0010)
    flat(p, m, rect(-.185, .185, -.004, .102), "cover", .0020)
    for i in range(7):
        flat(p, m, rect(-.166 + i * .054, -.158 + i * .054, -.004, .102), "wood_lt", .0030)
    flat(p, m, rect(-.110, .110, -.080, -.030), "canvas", .0020)
    for i in range(9):
        flat(p, m, rect(-.092 + i * .0225, -.0895 + i * .0225, -.062, -.044 if i % 2 else -.050), "ink", .0030)
    flat(p, m, rect(.028, .032, -.076, -.034), "canvas_red", .0036)
    for s in (-1, 1):
        p.lathe([(.024, 0), (.020, .020), (0, .022)], 8, (s * .158, -.200, .092), "canvas", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(True, False))
    return p


def keepsakes():
    """The shelf with the car and the bell and, below, the radio on its cabinet."""
    p = Part()
    s = east(SHELF_Y, SHELF_Z)
    p.add(houses.shelf(.92, .24), s)
    p.add(car(), s @ at(-.16, -.125, 0, 0))
    p.add(bell(), s @ at(.16, -.130, 0, 0))
    k = east(SHELF_Y)
    p.add(houses.console(.90, .36, .70), k)
    p.add(old_radio(), k @ at(-.14, -.075, .7185, -5))
    return p


# -- what he left ready --------------------------------------------------------------------
def uniform():
    """Dark blue jacket, pressed, on its hanger with the trousers below and the cap over it, in the
    space of its hook: front towards -y."""
    p = Part()
    p.box((.075, .016, .115), (0, .050, .035), "wood", .004)
    rod(p, [(0, .044, .030), (0, .004, .022), (0, -.006, .004), (0, .004, -.012), (0, 0, -.045)], .0045, "chrome", 5)
    ring = lambda x, t, z: [(-x, -t, z), (x, -t, z), (x, t, z), (-x, t, z)]
    p.loft([ring(.070, .024, -.050), ring(.205, .036, -.105), ring(.185, .046, -.32), ring(.172, .044, -.46), ring(.205, .046, -.72)], "wool_blue")
    for s in (-1, 1):                                        # long sleeves with a brass stripe
        sleeve = [((s * .155, s * .222), .030, -.098), ((s * .190, s * .272), .034, -.34), ((s * .196, s * .268), .030, -.62), ((s * .197, s * .268), .030, -.68)]
        p.loft([[(a, -t, z), (b, -t, z), (b, t, z), (a, t, z)] for (a, b), t, z in sleeve], "wool_blue", colors=lambda i, j: "zocalo_blue" if i == 2 else "wool_blue")
        p.box((.080, .068, .010), (s * .232, 0, -.625), "yellow")
    # Trousers, folded over the bar and hanging behind the jacket.
    for s in (-1, 1):
        p.loft([[(s * .012, -.026, -.60), (s * .165, -.026, -.60), (s * .165, .034, -.60), (s * .012, .034, -.60)], [(s * .022, -.020, -1.20), (s * .140, -.020, -1.20), (s * .140, .030, -1.20), (s * .022, .030, -1.20)]], "zocalo_blue")
    front = lambda z: -.0375 - .0085 * min(1, max(0, (-.105 - z) / .215)) - .0030
    f = lambda pts, c, k=0: quad(p, [(x, front(z) - k, z) for x, z in pts], c, (0, -1, 0))
    f([(-.042, -.075), (.042, -.075), (.004, -.255), (-.004, -.255)], "plate", .002)        # shirt and tie
    f([(-.013, -.088), (.013, -.088), (.012, -.235), (0, -.250), (-.012, -.235)], "canvas_red", .0035)
    for s in (-1, 1):
        f([(s * .044, -.068), (s * .086, -.100), (s * .062, -.150), (s * .070, -.165), (s * .004, -.262)], "zocalo_blue", .005)
        for z in (-.300, -.385, -.470, -.555):
            p.lathe([(.0105, 0), (.0095, .005), (0, .007)], 7, (s * .046, front(z) - .001, z), "yellow", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(True, False))
        f([(s * .070, -.500), (s * .165, -.500), (s * .165, -.540), (s * .070, -.535)], "zocalo_blue", .003)
        p.box((.105, .052, .010), (s * .150, 0, -.0885), "yellow_dk", turn=Matrix.Rotation(s * .385, 3, "Y"))
    f([(-.0015, -.262), (.0015, -.262), (.0015, -.700), (-.0015, -.700)], "ink", .002)
    # The cap on a peg of its own.
    p.box((.030, .100, .030), (0, .012, .225), "wood")
    k = Matrix.Translation((0, -.035, .235)) @ Matrix.Rotation(.42, 4, "X")
    p.lathe([(.096, -.030), (.098, .022), (.122, .052), (.116, .066), (0, .074)], 10, k @ V((0, 0, 0)), "canvas_red", turn=k.to_3x3(), colors=["ink", "canvas_red", "canvas_red", "zocalo_red"], caps=(True, False))
    p.loft([[k @ V(q) for q in ((-.074, -.066, -.022), (0, -.098, -.022), (.074, -.066, -.022))], [k @ V(q) for q in ((-.060, -.108, -.040), (0, -.158, -.046), (.060, -.108, -.040))]], "ink", closed=False)
    p.loft([[k @ V(q) for q in ((-.060, -.108, -.0405), (0, -.158, -.0465), (.060, -.108, -.0405))], [k @ V(q) for q in ((-.074, -.066, -.0225), (0, -.098, -.0225), (.074, -.066, -.0225))]], "ink", closed=False)
    m = k @ frame((0, -.1015, .010), (1, 0, 0), UP)
    flat(p, m, round_points(0, .004, .016, 8), "yellow", .003)
    return p


def card():
    """Card of the cable car, white and red, hanging on his chest from a ribbon."""
    p = Part()
    z, y = -.335, -.0560
    for s in (-1, 1):
        for look, k in ((-1, 0), (1, .0012)):
            quad(p, [(s * .050, -.0500 + k, -.070), (s * .061, -.0500 + k, -.074), (s * .008, y - .001 + k, z + .040), (s * -.002, y - .001 + k, z + .040)], "yellow_lt", (0, look, 0))
    p.box((.110, .003, .072), (0, y - .004, z), "plate")
    m = frame((0, y - .0056, z), (1, 0, 0), UP)
    flat(p, m, rect(-.055, .055, .012, .036), "canvas_red", .0006)
    text(p, "TELEFÉRICO", torre.fit("TELEFÉRICO", .016, .108, 1.35), m @ Matrix.Translation((0, .0235, 0)), "plate", 1.35, lift=.0012)
    flat(p, m, rect(-.044, -.014, -.024, -.004), "canvas_red", .0006)           # its car
    flat(p, m, rect(-.040, -.018, -.013, -.007), "plate", .0012)
    flat(p, m, rect(-.0305, -.0275, -.004, .004), "canvas_red", .0006)
    for v, b in ((-.008, .046), (-.019, .034)):
        flat(p, m, rect(-.004, b, v - .0022, v + .0022), "ink", .0006)
    return p


def bathroom_door():
    """Shut for good: a chair under the knob and, at its foot, a rolled towel."""
    p = Part()
    a, b, h = BATH
    m = frame((X0 - .026, a, 0), (0, 1, 0), UP)
    q = leaf(b - a, h, [(.14, .86), (1.02, 1.90)], ("wood_dk", "plank_lt", "canvas"), .040, .095, (1,))
    knob(q, b - a - .065, .975, .020, "yellow_dk")
    p.add(q, m)
    for ys, zs in (((a - .08, a + .004), (0, h + .08)), ((b - .004, b + .08), (0, h + .08)), ((a + .004, b - .004), (h - .004, h + .08))):
        block(p, (X0 - .060, X0 + .024), ys, zs, "wood", .006)
    # The chair stands on its hind legs, its back under the knob.
    y, foot = b - .19, .285
    pin = Matrix.Translation((0, .172, 0))
    chair = at(X0 + foot + .172, y, 0, 90) @ pin @ Matrix.Rotation(-math.radians(15.5), 4, "X") @ pin.inverted()
    p.add(wooden_chair(1, "wall_green", "wood"), chair)
    # The towel, pressed into the gap.
    path = [(X0 + .062, a + .015, .042), (X0 + .056, a + .22, .044), (X0 + .066, a + .44, .042), (X0 + .058, b - .02, .044)]
    rod(p, path, .042, "wall_blue", 7)
    for i in (0, -1):
        s = -1 if i == 0 else 1
        for r, c, k in ((.040, "wall_white", .002), (.026, "wall_blue", .0035), (.012, "wall_white", .005)):
            e = V(path[i]) + V((0, s * k, 0))
            quad(p, [(e.x + u, e.y, e.z + v) for u, v in round_points(0, 0, r, 7)], c, (0, s, 0))
    for y_ in (a + .10, b - .12):
        ring = [(X0 + .060 + .0440 * math.cos(t), y_, .043 + .0440 * math.sin(t)) for t in [math.tau * i / 7 for i in range(7)]]
        p.loft([ring, [(x, y_ + .03, z) for x, _, z in ring]], "wall_white", caps=(False, False))
    return p


ROOMS = (("shell_401", shell), ("kitchen_401", kitchen), ("table_401", table), ("bed_401", bedroom), ("keepsakes_401", keepsakes))
TX, TY, TW, TD, TH = TABLE
MARKS = {
    "use_uniforme": ((X0 + .74, .13, 0), (-1, 0)), "use_carta_401": ((TX - .84, TY, 0), (1, 0)), "use_bano_401": ((X0 + 1.02, 1.20, 0), (-1, 0)),
    "light_401": ((LAMP[0], LAMP[1], LAMP[2] - .03), (-1, 0)), "light_401_window": ((sum(WINDOW[:2]) / 2, Y0 - .10, 1.50), (0, 1)),
    "spot_401_mesa": ((TX + .24, TY, TH), (-1, 0)), "spot_401_cocina": ((X1 - .28, COUNTER_Y + .02, .861), (-1, 0)), "spot_401_estante": ((X1 - .13, SHELF_Y - .33, SHELF_Z + .001), (-1, 0)),
    "spot_401_consola": ((X1 - .19, SHELF_Y - .30, .719), (-1, 0)), "spot_401_noche": (tuple(NIGHT @ V((0, -.285, .412))), (1, 0)), "spot_401_cama": ((9.36, -1.25, .001), (1, 0)),
}


def build():
    torre.start()
    k = torre.Kit("apto_401")
    for name, make in ROOMS:
        k.add(name, make())
    k.add("bano_401", bathroom_door(), 0, (X0, sum(BATH[:2]) / 2, 0))
    k.add("uniforme_401", torre.placed(uniform(), JACKET))
    k.add("prop_tarjeta", torre.placed(card(), JACKET), 0, tuple(JACKET @ V((0, -.060, -.335))))
    for name, (place, look) in MARKS.items():
        k.mark(name, place, look)
    k.root.location.z = -torre.STOREY
    return k.objects


if __name__ == "__main__":
    kit.reset()
    torre.deliver("apto_401", build())
