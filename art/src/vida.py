"""What moves in the zones: pigeons, black vultures, what the wind carries, washing, a helicopter.

One file, vida.glb. A creature is an empty with one mesh per limb; the origin of a limb is
the joint it turns about, and the game bends it there (src/life/plumage.ts). Front to -Y,
feet on the ground. Open wings are modelled where they belong on the body as it stands, so
both turn together. The game shows both sides of a face: wings and cloth are one sheet.

Run: Blender --background --factory-startup --python vida.py [-- look DIR]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector

import kit
import lucia
from kit import Part

V = Vector
TONES = {
    # pigeon: `pluma` is the colour that the game changes from one to the next
    "pluma": "9AA3B4", "pluma_lt": "B9C0CC", "cuello": "4C5A70", "verdor": "3F8A72", "morado": "7A4F86", "barra": "33363F", "pata": "D2604F", "ojo_naranja": "F0862A", "cera": "EFEBE0",
    # vulture
    "negro": "25262C", "negro_lt": "3A3B43", "negro_ml": "2E2F36", "plata": "A7A9AC", "calva": "6E6A6C", "calva_dk": "514E52", "hueso": "BFB8A8",
    # things: `claro` is dyed by the game
    "claro": "FFFFFF", "oliva": "4E5E3A", "oliva_dk": "37432B", "franja": "E9B53A", "vidrio": "2B3A46", "aspa": "26282B", "faro": "FFF3CF",
    "cera_vela": "F2E8CF", "votivo": "C93A35", "llama": "FFB648", "loza": "D9D2C2", "gabinete": "6F8A86", "gabinete_dk": "4C625F", "rojo": "D2402F", "acero": "A9AFB3", "acero_dk": "7C8388",
    "sopa": "C98A3A", "llama_gas": "4E8FE0", "naranja": "EE7A2B", "blanco": "F1EEE6", "azul": "3E6FB0", "rosa": "D9708E", "verde": "4F9A5B", "amarillo": "EDC04A", "tallo": "4B7A3C", "madera": "8A5A38", "amarillo_dk": "B98A22",
}


# -- helpers --------------------------------------------------------------------------------
def tube(p, stations, color, sides=6, colors=None, caps=(True, True), phase=.5):
    """Rings (y, z, half width, half height) round a line in the plane of symmetry."""
    spots = [V((0, s[0], s[1])) for s in stations]
    rings = []
    for i, (_, _, w, h) in enumerate(stations):
        way = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
        up = V((1, 0, 0)).cross(way).normalized()
        rings.append([spots[i] + V((w * math.cos(math.tau * (k + phase) / sides), 0, 0)) + up * h * math.sin(math.tau * (k + phase) / sides) for k in range(sides)])
    return p.loft(rings, color, caps=caps, colors=colors)


def sheet(p, rows, colors):
    """Quads between rows of points; `colors(i, j)` names each one."""
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(len(a) - 1):
            points = []
            for q in (a[j], b[j], b[j + 1], a[j + 1]):
                if all((V(q) - o).length > 1e-5 for o in points):
                    points.append(V(q))
            if len(points) > 2:
                p.face(points, colors(i, j))


def lean(parts, angle, pivot):
    """Tips body parts up about the hips; a joint moves along with its limb."""
    m = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(angle), 4, "X") @ Matrix.Translation(-V(pivot))
    out = []
    for name, part, joint in parts:
        part.move(part.bm.faces[:], m)
        out.append((name, part, m @ V(joint)))
    return out


def creature(name, limbs):
    root = kit.empty(name)
    for limb, part, joint in limbs:
        part.finish(f"{name}_{limb}", root, joint)
    return root


def leg(x, y, z, thick, color, toe, spread, foot_y, sole=0.0):
    """From under the belly to the floor, with three toes ahead and one behind. The floor is `sole` below zero, or above."""
    p = Part()
    floor = -sole
    knee = V((x, y + .10 * z, floor + (z - floor) * .52))
    foot = V((x, foot_y, floor + thick * .6))
    ring = lambda c, r: [c + V((r * math.cos(math.tau * k / 3), r * math.sin(math.tau * k / 3), 0)) for k in range(3)]
    p.loft([ring(V((x, y, z)), thick * 1.5), ring(knee, thick), ring(foot, thick)], color, caps=(False, False))
    for a in (-spread, 0, spread, 180):
        way = V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)) * (toe if a != 180 else toe * .5)
        side = V((way.y, -way.x, 0)).normalized() * thick * .9
        root = V((x, foot_y, floor))
        p.face([root - side + V((0, 0, thick * 1.2)), root + side + V((0, 0, thick * 1.2)), root + way + V((0, 0, .001))], color)
    return p


# -- pigeon ---------------------------------------------------------------------------------
def paloma():
    """Rock pigeon of the squares, a little larger than life so that it reads from ten metres."""
    hips = V((0, .004, .098))
    body = Part()
    tube(body, [(.112, .108, .016, .012), (.070, .112, .038, .032), (.012, .110, .058, .052), (-.046, .112, .056, .053), (-.088, .124, .036, .038)], "pluma_lt", 6,
         colors=lambda i, j: ("cera", "pluma", "pluma", "cuello")[i] if j in (0, 1, 2) else ("pluma_lt", "pluma_lt", "pluma_lt", "cuello")[i])
    tail = Part()
    sheet(tail, [[(-.018, .088, .116), (0, .088, .120), (.018, .088, .116)], [(-.028, .150, .108), (0, .150, .113), (.028, .150, .108)], [(-.033, .184, .104), (0, .188, .109), (.033, .184, .104)]], lambda i, j: ("pluma", "barra")[i])
    folded = Part()
    for s in (-1, 1):
        # Shoulder, elbow over the back, and the long feathers crossed over the tail.
        top = [(.046, -.058, .142), (.050, -.010, .158), (.046, .040, .150), (.036, .084, .136), (.020, .124, .124), (.006, .166, .120)]
        low = [(.052, -.052, .106), (.063, -.006, .094), (.058, .044, .094), (.044, .084, .102), (.024, .124, .112), (.006, .166, .117)]
        mid = [(.058, -.058, .124), (.070, -.008, .126), (.064, .042, .122), (.048, .084, .118), (.026, .124, .117), (.007, .167, .118)]
        rows = [[(s * x, y, z) for x, y, z in (a, b, c)] for a, b, c in zip(top, mid, low)]
        sheet(folded, rows, lambda i, j: ("pluma", "pluma", "barra", "pluma_lt", "barra")[i])
    limbs = [("cuerpo", body, hips), ("cola", tail, (0, .088, .117)), ("plegadas", folded, hips)]
    for s, side in ((1, "a"), (-1, "b")):
        # Arm with the bars on its rear edge, then the hand that sweeps back to a point.
        inner, outer = Part(), Part()
        sheet(inner, [[(s * .036, -.060, .150), (s * .036, .000, .150), (s * .036, .034, .149), (s * .036, .062, .148)], [(s * .150, -.082, .150), (s * .150, -.010, .150), (s * .150, .026, .149), (s * .150, .050, .148)]], lambda i, j: ("pluma", "pluma_lt", "barra")[j])
        sheet(outer, [[(s * .150, -.082, .150), (s * .150, -.010, .150), (s * .150, .050, .148)], [(s * .250, -.060, .150), (s * .245, .004, .150), (s * .235, .046, .148)], [(s * .345, .008, .150), (s * .338, .024, .150), (s * .325, .038, .148)]], lambda i, j: (("pluma", "pluma_lt"), ("cuello", "cuello"))[i][j])
        limbs += [(f"ala_{side}", inner, (s * .036, .0, .150)), (f"mano_{side}", outer, (s * .150, .0, .150))]
    limbs = lean(limbs, -17, hips)
    neck = Part()
    base = V((0, -.070, .146))
    tube(neck, [(-.058, .128, .036, .040), (-.078, .168, .029, .030), (-.090, .200, .021, .022), (-.099, .222, .022, .022), (-.116, .230, .015, .015)], "cuello", 6, colors=lambda i, j: ("morado", "verdor", "cuello", "cuello")[i], caps=(False, True))
    neck.loft([[V((x, -.112, z)) for x, z in ((-.007, .224), (.007, .224), (.0055, .234), (-.0055, .234))], [V((x, -.126, z)) for x, z in ((-.006, .221), (.006, .221), (.005, .230), (-.005, .230))], [V((0, -.143, .217))] * 4], "barra", caps=(False, False), colors=lambda i, j: ("cera", "barra")[i])
    for s in (-1, 1):
        neck.box((.004, .008, .008), (s * .0178, -.104, .229), "ojo_naranja")
    limbs.append(("cabeza", neck, base))
    for s, side in ((1, "a"), (-1, "b")):
        limbs.append((f"pata_{side}", leg(s * .024, .004, .078, .0050, "pata", .034, 38, -.004), (s * .024, .004, .078)))
    return creature("paloma", limbs)


# -- black vulture --------------------------------------------------------------------------
def gallinazo():
    """Gallinazo: hunched and black, bare grey head, short square tail and pale hands."""
    squat = -.065                                              # the legs are this much shorter than they were drawn
    hips = V((0, .02, .27))
    body = Part()
    tube(body, [(.215, .270, .040, .030), (.150, .275, .078, .066), (.040, .272, .105, .100), (-.075, .276, .100, .098), (-.150, .292, .062, .062)], "negro", 6, colors=lambda i, j: "negro_ml" if j in (0, 2) else "negro_lt" if j == 1 else "negro")
    tail = Part()
    sheet(tail, [[(-.045, .190, .285), (0, .190, .292), (.045, .190, .285)], [(-.075, .350, .272), (0, .355, .280), (.075, .350, .272)]], lambda i, j: ("negro_ml", "negro")[j])
    folded = Part()
    for s in (-1, 1):
        top = [(.070, -.130, .350), (.094, -.030, .368), (.090, .080, .352), (.064, .200, .318), (.030, .330, .292)]
        mid = [(.108, -.128, .312), (.128, -.026, .300), (.118, .086, .292), (.082, .204, .290), (.036, .332, .284)]
        low = [(.092, -.110, .262), (.112, -.010, .226), (.104, .094, .232), (.074, .206, .262), (.032, .330, .276)]
        rows = [[(s * x, y, z) for x, y, z in (a, b, c)] for a, b, c in zip(top, mid, low)]
        sheet(folded, rows, lambda i, j: (("negro_lt", "negro_ml"), ("negro_lt", "negro"), ("negro_ml", "negro"), ("negro_ml", "plata"))[i][j])
    limbs = [("cuerpo", body, hips), ("cola", tail, (0, .190, .288)), ("plegadas", folded, hips)]
    for s, side in ((1, "a"), (-1, "b")):
        inner, outer = Part(), Part()
        sheet(inner, [[(s * .070, -.140, .345), (s * .070, .000, .345), (s * .070, .190, .335)], [(s * .360, -.190, .345), (s * .360, -.030, .345), (s * .360, .170, .338)]], lambda i, j: ("negro_lt", "negro")[j])
        # The hand: the pale patch near its end, and fingers that stand apart.
        sheet(outer, [[(s * .360, -.190, .345), (s * .360, -.030, .345), (s * .360, .170, .338)], [(s * .560, -.170, .345), (s * .560, -.030, .345), (s * .550, .120, .340)]], lambda i, j: ("negro_ml", "plata")[j])
        fingers = [(-.170, -.112, -.130, .765), (-.106, -.054, -.075, .790), (-.048, .004, -.012, .780), (.010, .058, .052, .745), (.064, .118, .110, .690)]
        for k, (a, b, tip, far) in enumerate(fingers):
            outer.face([(s * .560, a, .345), (s * .560, b, .344), (s * far, tip + .016, .352), (s * far, tip - .012, .352)], "plata" if k < 4 else "negro_ml")
        limbs += [(f"ala_{side}", inner, (s * .070, .0, .345)), (f"mano_{side}", outer, (s * .360, .0, .345))]
    limbs = lean(limbs, -30, hips)
    neck = Part()
    base = V((0, -.120, .392))
    # A ruff of feathers with the bare neck drawn in between, a small head, a straight bill with a hook.
    tube(neck, [(-.070, .352, .078, .080), (-.122, .404, .064, .062), (-.146, .432, .040, .040)], "negro_lt", 6, caps=(False, False))
    tube(neck, [(-.138, .425, .034, .034), (-.158, .456, .029, .030), (-.180, .476, .030, .029), (-.208, .478, .023, .022)], "calva", 6, colors=lambda i, j: ("calva_dk", "calva", "calva")[i], caps=(False, True))
    bill = lambda y, w, z0, z1: [V((x, y, z)) for x, z in ((-w, z0), (w, z0), (w * .8, z1), (-w * .8, z1))]
    neck.loft([bill(-.204, .012, .466, .485), bill(-.236, .009, .464, .480), bill(-.250, .006, .454, .476), bill(-.254, .003, .448, .462)], "calva_dk", colors=lambda i, j: ("calva_dk", "hueso", "hueso")[i])
    limbs.append(("cabeza", neck, base))
    for s, side in ((1, "a"), (-1, "b")):
        limbs.append((f"pata_{side}", leg(s * .058, .010, .215, .012, "hueso", .080, 34, -.010, squat), (s * .058, .010, .215)))
    drop = Matrix.Translation((0, 0, squat))
    for _, part, _ in limbs:
        part.move(part.bm.faces[:], drop)
    return creature("gallinazo", [(name, part, V(joint) + V((0, 0, squat))) for name, part, joint in limbs])


# -- what the wind carries ------------------------------------------------------------------
def hoja():
    p = Part()
    a, b, l, r = (0, -.055, 0), (0, .05, .004), (-.030, -.004, .012), (.030, -.004, .012)
    p.face([a, r, b], "claro")
    p.face([a, b, l], "claro")
    return p


def bolsa():
    """A shopping bag full of air, open on one side, with its two handles."""
    p = Part()
    rows = [(.05, .03, .0), (.125, .085, .055), (.14, .10, .15), (.115, .075, .235), (.13, .085, .275)]
    rings = [[V((w * math.cos(math.tau * k / 7) * (1 + .13 * math.sin(k * 2.7 + i)), d * math.sin(math.tau * k / 7) * (1 + .16 * math.sin(k * 1.9 + i * 2.3)), z + .012 * math.sin(k * 3.1 + i * 1.7))) for k in range(7)] for i, (w, d, z) in enumerate(rows)]
    p.loft(rings, "claro", caps=(True, False), fix=False)
    for s in (-1, 1):
        a, b = V((-.055, s * .07, .27)), V((.055, s * .07, .27))
        top = [V((-.04, s * .05, .36)), V((.04, s * .05, .36))]
        for u, v in ((a, top[0]), (top[0], top[1]), (top[1], b)):
            p.face([u, v, v + V((0, 0, -.022)), u + V((.018 if u.x < 0 else -.018, 0, -.004))], "claro")
    return p


# -- washing: the rope is at zero, and everything hangs from it ------------------------------
def hanging(outline, color, trim=None):
    """Rows of (left, right, z) that make a cloth, bent a little so that it catches the light."""
    p = Part()
    n = 4
    rows = [[V((l + (r - l) * k / n, .018 * math.sin(k * 2.1 + i), z)) for k in range(n + 1)] for i, (l, r, z) in enumerate(outline)]
    sheet(p, rows, lambda i, j: trim if trim and i == len(outline) - 2 else color)
    return p


def camisa():
    p = hanging([(-.23, .23, 0), (-.24, .24, -.16), (-.235, .235, -.36), (-.25, .25, -.56), (-.25, .25, -.62)], "azul", "blanco")
    for s in (-1, 1):
        sheet(p, [[(s * .23, 0, 0), (s * .23, .01, -.17)], [(s * .36, .02, -.20), (s * .28, .03, -.27)], [(s * .42, .02, -.40), (s * .32, .03, -.43)]], lambda i, j: "azul")
    return p


def camiseta():
    p = hanging([(-.20, .20, 0), (-.20, .20, -.18), (-.20, .20, -.36), (-.21, .21, -.54)], "amarillo", "rojo")
    for s in (-1, 1):
        sheet(p, [[(s * .20, 0, 0), (s * .20, .01, -.14)], [(s * .31, .02, -.14), (s * .27, .03, -.22)]], lambda i, j: "rojo")
    return p


def pantalon():
    p = hanging([(-.20, .20, 0), (-.21, .21, -.14), (-.215, .215, -.26)], "gabinete_dk")
    for s in (-1, 1):
        sheet(p, [[(s * .215, 0, -.26), (s * .01, .01, -.26)], [(s * .21, .015, -.55), (s * .045, 0, -.55)], [(s * .20, 0, -.88), (s * .065, .015, -.88)]], lambda i, j: "gabinete_dk")
    return p


def sabana():
    return hanging([(-.62, .62, 0), (-.63, .63, -.30), (-.62, .62, -.62), (-.64, .64, -.95), (-.63, .63, -1.12)], "blanco", "rosa")


def toalla():
    return hanging([(-.24, .24, 0), (-.24, .24, -.28), (-.24, .24, -.54), (-.245, .245, -.68)], "verde", "blanco")


def manga():
    """The wind sleeve of an airfield, towards +X from its hinge, in five bands."""
    p = Part()
    rings = [[V((x, r * math.cos(math.tau * k / 8), r * math.sin(math.tau * k / 8))) for k in range(8)] for x, r in ((0, .42), (.6, .39), (1.2, .35), (1.8, .31), (2.4, .27), (3.0, .23))]
    p.loft(rings, "naranja", caps=(False, False), fix=False, colors=lambda i, j: ("naranja", "blanco")[i % 2])
    return p


def mastil():
    p = Part()
    p.lathe([(.075, 0), (.05, 5.2)], 6, color="blanco")
    p.lathe([(.35, 0), (.35, .12)], 8, color="amarillo")
    for z in (1.0, 2.6):
        p.lathe([(.085, z), (.08, z + .55)], 6, color="rojo", caps=(False, False))
    p.lathe([(.44, 5.0), (.44, 5.06)], 8, at=(.0, 0, 0), color="acero_dk", caps=(False, False))
    return p


# -- helicopter ------------------------------------------------------------------------------
def helicoptero():
    """A long utility machine in olive with a yellow band; the hub at x 0, y 0."""
    p = Part()
    ring = lambda y, w, z0, z1: [V((w * x, y, (z0 + z1) / 2 + (z1 - z0) / 2 * z)) for x, z in ((-1, -.55), (-.6, -1), (.6, -1), (1, -.55), (1, .55), (.62, 1), (-.62, 1), (-1, .55))]
    body = [ring(-4.5, .35, .85, 1.25), ring(-3.7, .95, .62, 1.95), ring(-2.5, 1.22, .55, 2.55), ring(-.2, 1.25, .55, 2.70), ring(1.9, 1.15, .62, 2.62), ring(3.1, .55, 1.15, 2.35), ring(8.2, .20, 1.75, 2.15)]
    p.loft(body, "oliva", colors=lambda i, j: "vidrio" if i in (1,) and j in (3, 4, 5, 6, 7) else "franja" if i == 5 and j in (3, 7) else "vidrio" if i == 3 and j in (3, 7) else "oliva_dk" if j in (0, 1, 2) else "oliva")
    p.box((.9, 2.6, .55), (0, .1, 2.95), "oliva_dk", taper=(.7, .7))
    p.box((.22, .22, .55), (0, 0, 3.35), "acero_dk")
    for s in (-1, 1):
        p.box((.08, 3.8, .08), (s * 1.15, -.5, .06), "aspa")
        for y in (-1.5, .7):
            p.box((.07, .07, .62), (s * 1.02, y, .36), "aspa", turn=Matrix.Rotation(-s * .35, 3, "Y"))
    sheet(p, [[(0, 7.4, 2.05), (0, 8.3, 2.05)], [(0, 8.2, 3.7), (0, 8.9, 3.7)]], lambda i, j: "franja")
    sheet(p, [[(-1.25, 7.3, 2.0), (1.25, 7.3, 2.0)], [(-1.25, 7.9, 2.0), (1.25, 7.9, 2.0)]], lambda i, j: "oliva_dk")
    p.box((.35, .35, .3), (0, -3.6, .52), "faro")
    return p


def rotor():
    """Two pairs of blades round the origin."""
    p = Part()
    for k in range(4):
        m = Matrix.Rotation(k * math.pi / 2, 3, "Z")
        p.face([m @ V(q) for q in ((.2, -.16, .02), (6.4, -.20, .10), (6.4, .20, .14), (.2, .16, .06))], "aspa")
    return p


# -- small things ---------------------------------------------------------------------------
def velas():
    """Three candles of different heights on a saucer, a red glass, and drops of old wax."""
    p = Part()
    p.lathe([(.075, 0), (.115, .018)], 8, color="loza")
    for x, y, r, h in ((-.035, .02, .021, .15), (.03, .035, .019, .10), (.005, -.04, .022, .06)):
        p.lathe([(r * 1.25, .012), (r, .03), (r, h), (r * .55, h + .004)], 6, at=(x, y, 0), color="cera_vela")
        p.box((.004, .004, .014), (x, y, h + .008), "aspa")
    p.lathe([(.032, 0), (.038, .085)], 7, at=(.17, -.03, 0), color="votivo")
    return p


def llama():
    p = Part()
    p.lathe([(.004, 0), (.013, .014), (.009, .032), (.0, .055)], 5, color="llama", caps=(False, False))
    return p


def ramo():
    """Carnations in a tin."""
    p = Part()
    p.lathe([(.05, 0), (.052, .13)], 7, color="acero", colors=["acero"])
    for k, (a, tilt, h, color) in enumerate(((0, .28, .33, "rojo"), (1.3, .34, .30, "blanco"), (2.5, .22, .36, "rosa"), (3.7, .36, .29, "rojo"), (4.9, .26, .34, "amarillo"), (.7, .06, .38, "blanco"))):
        foot, head = V((.02 * math.cos(a), .02 * math.sin(a), .10)), V((h * math.sin(tilt) * math.cos(a), h * math.sin(tilt) * math.sin(a), h * math.cos(tilt)))
        side = V((-math.sin(a), math.cos(a), 0)) * .005
        p.face([foot - side, foot + side, head], "tallo")
        p.lathe([(.008, -.012), (.032, .012), (.026, .030), (.008, .034)], 6, at=head, color=color, caps=(False, True))
    return p


def tablero():
    """Switchboard to hang on a wall: its back is at y 0 and it looks to -Y; the middle at z 0."""
    p = Part()
    p.box((.56, .15, .78), (0, -.075, 0), "gabinete", .012)
    p.box((.46, .012, .60), (0, -.156, -.04), "gabinete_dk")
    for k in range(4):
        for s in (-1, 1):
            p.box((.055, .03, .05), (s * .085, -.172, .16 - k * .085), "aspa")
            p.box((.02, .02, .018), (s * .085, -.190, .168 - k * .085), "blanco")
    p.box((.40, .008, .07), (0, -.157, .325), "amarillo")
    p.lathe([(.022, 0), (.022, .7)], 6, at=(-.12, -.06, .38), color="acero_dk", caps=(False, False))
    p.lathe([(.022, 0), (.022, .7)], 6, at=(.12, -.06, .38), color="acero_dk", caps=(False, False))
    p.box((.06, .03, .16), (.19, -.172, -.10), "acero_dk")
    return p


def palanca():
    """Its lever, from the hinge."""
    p = Part()
    p.box((.026, .030, .16), (0, -.02, .08), "acero")
    p.box((.05, .045, .06), (0, -.022, .165), "rojo")
    return p


def consola():
    """Box of the runway lights: on two feet, with a sloping face towards -Y."""
    p = Part()
    p.prism([(-.24, .35), (.20, .35), (.20, .86), (.06, .86), (-.24, .62)], .62, Matrix(((0, 0, 1, -.31), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), "amarillo", .012)
    for s in (-1, 1):
        p.box((.05, .34, .36), (s * .24, 0, .18), "amarillo_dk")
    up = Matrix.Rotation(math.radians(39), 3, "X")
    for k in range(3):
        for j in range(2):
            p.box((.05, .05, .03), V((-.18 + k * .14, -.13 + j * .10, .715 + j * .08)), ("rojo", "verde", "blanco")[k], turn=up)
    p.lathe([(.022, 0), (.022, .05)], 6, at=(.2, .20, .45), color="aspa", axis="Y")
    return p


def olla():
    """The pot of the refuge on a ring of gas."""
    p = Part()
    p.lathe([(.17, 0), (.17, .05)], 8, color="aspa", caps=(False, True))
    p.lathe([(.12, .05), (.12, .075)], 8, color="llama_gas", caps=(False, True))
    p.lathe([(.19, .085), (.215, .11), (.215, .36), (.225, .37), (.205, .37), (.205, .335)], 12, color="acero", colors=["acero_dk", "acero", "acero", "acero", "acero_dk"], caps=(True, False))
    p.loft([[V((.206 * math.cos(math.tau * (k + .5) / 12), .206 * math.sin(math.tau * (k + .5) / 12), .335)) for k in range(12)], [V((0, 0, .335))] * 12], "sopa", caps=(False, False), fix=False)
    for s in (-1, 1):
        p.box((.05, .11, .022), (s * .235, 0, .31), "acero_dk")
    p.box((.018, .018, .34), (.09, .05, .46), "madera", turn=Matrix.Rotation(.45, 3, "Y"))
    return p


def peon():
    p = Part()
    p.lathe([(.019, 0), (.019, .008), (.010, .016), (.008, .036), (.0125, .040), (.0125, .052), (.0, .060)], 7, color="claro", caps=(True, False))
    return p


CREATURES = (paloma, gallinazo)
THINGS = (hoja, bolsa, camisa, camiseta, pantalon, sabana, toalla, manga, mastil, helicoptero, rotor, velas, llama, ramo, tablero, palanca, consola, olla, peon)


# -- files ----------------------------------------------------------------------------------
def begin():
    kit.reset()
    # Nothing here wears the colours of the street: these take their first swatches.
    kit.PALETTE.update(TONES)
    kit.NAMES[:len(TONES)] = list(TONES)
    lucia.colours()


def build():
    return [make() for make in CREATURES], [make().finish(make.__name__) for make in THINGS]


def export(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
        for child in obj.children_recursive:
            child.select_set(True)
    path = os.path.join(kit.MODELS, "vida.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False)
    print("EXPORT", path, os.path.getsize(path), flush=True)


def look(folder, creatures):
    """Every creature as it stands and as it flies."""
    kit.stage(sun_turn=(48, 0, 38), ground="8F8983")
    row = 0
    for root in creatures:
        wide = {"paloma": .8, "gallinazo": 1.8}[root.name]
        wings = [c for c in root.children if "ala_" in c.name or "mano_" in c.name]
        root.location.x = row
        twin = bpy.data.objects.new(root.name + "_vuela", None)
        bpy.context.scene.collection.objects.link(twin)
        for c in root.children:
            copy = c.copy()
            bpy.context.scene.collection.objects.link(copy)
            copy.parent = twin
            copy.hide_render = "plegadas" in c.name or "pata" in c.name
        twin.location = (row, 0, wide * .75)
        twin.rotation_euler.x = math.radians(17 if root.name == "paloma" else 34)
        for c in wings:
            c.hide_render = True
        shots = {"cerca": ((row + wide * 1.1, -wide * 1.9, wide * .75), 62), "lado": ((row + wide * 2.1, 0, wide * .5), 62), "atras": ((row + wide * .9, wide * 1.9, wide * 1.1), 62)}
        for name, (eye, lens) in shots.items():
            kit.shoot(os.path.join(folder, f"{root.name}_{name}.png"), eye, (row, 0, wide * .42), lens, (520, 520), 24)
        for obj in bpy.data.objects:                        # the next one stands alone
            obj.hide_render = obj.hide_render or obj.type == "MESH" and obj.name != "stage_ground" and obj.name.startswith(root.name)
        row += 6


def show(folder, things):
    """The things one beside the other, each as large as the picture."""
    kit.stage(sun_turn=(48, 0, 38), ground="8F8983")
    for obj in bpy.data.objects:
        obj.hide_render = obj.hide_render or obj.type == "MESH" and obj.name.split("_")[0] in ("paloma", "gallinazo")
    for i, obj in enumerate(things):
        low, high = V(map(min, zip(*[v.co for v in obj.data.vertices]))), V(map(max, zip(*[v.co for v in obj.data.vertices])))
        size = (high - low).length
        obj.location = V((40 + i * 30, 0, -low.z + (.02 if "hoja" not in obj.name else 0)))
        middle = obj.location + (low + high) / 2
        kit.shoot(os.path.join(folder, f"cosa_{obj.name}.png"), middle + V((.75, -1.5, .7)) * size, middle, 62, (320, 320), 16)


if __name__ == "__main__":
    begin()
    creatures, things = build()
    for root in creatures:
        print("STATS", root.name, kit.stats(root.children), flush=True)
    for obj in things:
        print("STATS", obj.name, kit.stats([obj]), flush=True)
    export(creatures + things)
    if "look" in kit.args():
        look(kit.args()[1], creatures)
    if "show" in kit.args():
        show(kit.args()[1], things)
