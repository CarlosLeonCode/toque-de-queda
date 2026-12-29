"""Lucía, eight years old: school pinafore, two bunches, a backpack bigger than she
is and a paper pinwheel in her right hand.

The bones have the names of the father's, at a child's proportions, plus five of
her own: bunches, front and back of the skirt, and the rope. Eyes and mouth are meshes
to be swapped. Planted feet travel back at exactly the speed in SPEEDS.

Run: Blender --background --factory-startup --python lucia.py [-- look DIR SHOT... | -- preview]
A SHOT is clip:frame:view, with +smile, +blink, +talk or +rope after the view.
"""
import json
import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit
import padre
import zombie_ruana as base
from kit import Part
from padre import SIDES, X, Y, Z, aim, keyed, rot, smooth, swell, wave

V = Vector
FPS = padre.FPS

# People need more skins and cloths than the shared atlas has, and nobody wears a
# hill or a cobble: those swatches change their colour inside a character's own file.
SPARE = ("hill_a", "hill_b", "hill_c", "hill_d", "hill_e", "rock", "rock_dk", "trunk", "cobble_a", "cobble_b", "cobble_c", "cobble_d", "joint",
         "slab_a", "slab_b", "slab_c", "kerb", "kerb_dk", "gas", "gas_dk", "led", "bellows", "bellows_dk", "cart_green", "cart_green_dk", "skin", "skin_dk", "skin_lt", "bruise", "gum")
TONES = {
    "nina": "D29A6E", "nina_dk": "B97F56", "blush": "DB876B", "lip": "B4564A", "mouth": "6B2226", "white": "F7F3EA", "white_dk": "DDD8CC", "iris": "4A2A1A", "nina_hair": "33241E",
    "nina_hair_lt": "4E372C", "jard": "9C2F3C", "jard_dk": "7A2331", "jard_line": "E8C46A", "pack": "F6B21B", "pack_dk": "D98F12", "pack_lt": "FFCB45", "ribbon": "3D86C6",
    "wheel_a": "E8482F", "wheel_b": "2F9BD0", "wheel_c": "F7C22E", "wheel_d": "48A95C", "tongue": "D9656A",
}


def mix(tones):
    """Put own colours in the place of street colours that no person uses."""
    for old, (name, value) in zip(SPARE, tones.items(), strict=False):
        kit.PALETTE[name] = value
        if old in kit.NAMES:
            kit.NAMES[kit.NAMES.index(old)] = name


def colours():
    """Create the materials without rewriting the shared palette on disk."""
    keep = kit.MODELS
    with tempfile.TemporaryDirectory() as kit.MODELS:
        kit.materials()
    kit.MODELS = keep


# -- proportions ----------------------------------------------------------------
HEAD_AT, HEAD_SCALE = V((0, -.012, .944)), 1.06
JOINTS = {
    "hips": (0, .006, .580), "spine": (0, .003, .645), "chest": (0, .000, .725), "neck": (0, .006, .895), "head": (0, -.002, .935),
    "clavicle": (.026, .003, .872), "upper_arm": (.103, .003, .860), "forearm": (.176, .010, .700), "hand": (.232, -.012, .552),
    "thigh": (.056, .003, .560), "shin": (.060, -.006, .312), "foot": (.063, .012, .070), "toes": (.064, -.045, .016), "pack": (0, .075, .840),
    "bunch": (.114, .006, 1.130), "skirt_f": (0, .003, .585), "skirt_b": (0, .003, .585), "rope": (0, -.055, .640),
}
EXTRA = {"bunch.l": "head", "bunch.r": "head", "skirt_f": "hips", "skirt_b": "hips", "rope": "hips"}
SPEEDS = {"walk": 1.5, "run": 3.4}


def become():
    """Give the father's movement code her bones, her soles and her clips."""
    padre.JOINTS = JOINTS
    padre.PARENTS = {**padre.PARENTS, **{b.split(".")[0]: up for b, up in EXTRA.items()}}
    padre.PAIRED = padre.PAIRED | {"bunch"}

    padre.ANKLE, padre.HEEL, padre.BALL, padre.ROLL = .070, .052, .057, .016
    padre.BONES = [b for b in padre.BONES if b not in EXTRA] + list(EXTRA)
    padre.PARENT = {**padre.PARENT, **EXTRA}
    padre.SPEEDS, padre.CLIPS = SPEEDS, CLIPS


joint = lambda name: padre.joint(name)


# -- head -----------------------------------------------------------------------
HEAD = [
    (.000, [(0, -.068), (.018, -.065), (.032, -.049), (.038, -.018), (.036, .014), (.027, .036), (0, .044)]),
    (.018, [(0, -.088), (.027, -.084), (.052, -.063), (.064, -.020), (.060, .026), (.043, .058), (0, .072)]),
    (.044, [(0, -.099), (.033, -.095), (.072, -.071), (.087, -.018), (.083, .034), (.059, .078), (0, .095)]),
    (.074, [(0, -.102), (.035, -.0985), (.080, -.0745), (.099, -.014), (.095, .042), (.068, .092), (0, .111)]),
    (.108, [(0, -.102), (.035, -.0985), (.082, -.0745), (.104, -.010), (.100, .048), (.072, .100), (0, .121)]),
    (.148, [(0, -.104), (.036, -.1000), (.082, -.0730), (.104, -.010), (.101, .050), (.072, .103), (0, .124)]),
    (.186, [(0, -.099), (.034, -.0950), (.075, -.0680), (.096, -.010), (.093, .047), (.067, .097), (0, .117)]),
    (.220, [(0, -.080), (.028, -.0770), (.061, -.0550), (.078, -.008), (.076, .038), (.055, .078), (0, .094)]),
    (.246, [(0, -.048), (.017, -.0460), (.037, -.0330), (.048, -.002), (.047, .026), (.034, .050), (0, .060)]),
    (.256, [(0, -.016), (.006, -.0150), (.013, -.0100), (.017, .002), (.016, .012), (.012, .020), (0, .024)]),
]


def skull(j, z):
    """Point of the skull at height z on the j-th of twelve meridians; 0 is the front."""
    side = -1 if j > 6 else 1
    j = min(j, 12 - j)
    for (z0, a), (z1, b) in zip(HEAD, HEAD[1:]):
        if z <= z1 or z1 == HEAD[-1][0]:
            t = min(1, max(0, (z - z0) / (z1 - z0)))
            x, y = (a[j][k] + (b[j][k] - a[j][k]) * t for k in (0, 1))
            return V((x * side, y, z))


def onto(tree, x, z, lift):
    """Spot on the face at (x, z), `lift` above the skin, and which way it looks."""
    hit, normal, _, _ = tree.ray_cast(V((x, -1, z)), V((0, 1, 0)))
    normal = normal if normal.y < 0 else -normal
    return hit + normal * lift, normal


def patch(part, tree, outline, lift, color, thick=0.0, slot=0):
    """Flat shape laid on the face: a fan round its centre, so that it follows the cheek."""
    cx, cz = (sum(q[k] for q in outline) / len(outline) for k in (0, 1))
    rim = [onto(tree, x, z, lift)[0] for x, z in outline]
    middle = onto(tree, cx, cz, lift + thick)[0]
    faces = [part.face([rim[i], rim[(i + 1) % len(rim)], middle], color, slot) for i in range(len(rim))]
    part.weld([v for f in faces for v in f.verts], 1e-6)
    return faces


def stroke(part, tree, line, color, lift=.0012, thick=.0030, closed_ends=True):
    """Tapering ridge along (x, z, half height) points on the face."""
    rings = []
    for x, z, h in line:
        low, n = onto(tree, x, z - h, 0)
        high, _ = onto(tree, x, z + h, 0)
        rings.append([low - n * .004, low + n * lift, (low + high) / 2 + n * (lift + thick), high + n * lift, high - n * .004])
    return part.loft(rings, color)


oval = lambda cx, cz, w, h, n=10, turn=0.0: [(cx + w * math.cos(math.tau * i / n + turn), cz + h * math.sin(math.tau * i / n + turn)) for i in range(n)]


EYE = (.0435, .097, .0222, .0248)            # x, z, half width, half height


def eye_frame(tree, s):
    x, z, w, h = EYE
    c, _ = onto(tree, x * s, z, 0)
    out = V((.42 * s, -1, .02)).normalized()
    across = V((-out.y, out.x, 0)).normalized()
    return c, out, across, out.cross(across)


def skin_head():
    """Round face with full cheeks, small nose and ears; chin at the origin, facing -Y."""
    p = Part()
    rings = [[skull(j, z) for j in range(12)] for z, _ in HEAD]
    p.loft(rings, "nina")
    p.bm.normal_update()
    tree = BVHTree.FromBMesh(p.bm)
    # Button nose.
    nose = lambda w, z, y, k=.55: [V((-w, -.094, z)), V((w, -.094, z)), V((w * k, y, z)), V((-w * k, y, z))]
    p.loft([nose(.0050, .086, -.1030), nose(.0092, .0755, -.1085), nose(.0122, .0665, -.1160), nose(.0108, .0590, -.1105)], "nina", colors=lambda i, j: "nina_dk" if i == 2 and j == 2 else None, caps=(False, True))
    for s in (1, -1):
        patch(p, tree, oval(.0590 * s, .0560, .0150, .0100, 7), .0012, "blush", .0004)
        ear = [(-.012, -.026), (.008, -.024), (.020, .002), (.016, .022), (-.003, .025), (-.013, .008)]
        at = V((.099 * s, .012, .094))
        p.loft([[at + V((0, y, z)) for y, z in ear], [at + V((.017 * s, y * 1.05 + .008, z * 1.05)) for y, z in ear]], "nina", colors=lambda i, j: "nina_dk" if j in (2, 3) else None)
        p.box((.007, .007, .007), at + V((.013 * s, -.003, -.027)), "pack", .002)
    return p, tree


EDGE = (.206, .196, .164, .122, .090, .046, .040)      # where the hair begins on each meridian


def hair():
    """Combed from a middle parting into two bunches with ribbons."""
    p = Part()
    rng = random.Random(5)
    streak = lambda i, j: "nina_hair_lt" if rng.random() < .20 else None
    rows = []
    for u, puff in ((0, 1.02), (0, 1.075), (.22, 1.095), (.50, 1.095), (.76, 1.10), (.93, 1.14), (1, 1.35)):
        ring = []
        for j in range(12):
            z0 = EDGE[min(j, 12 - j)]
            q = skull(j, z0 + (.250 - z0) * u)
            ring.append(V((q.x * puff, (q.y - .008) * puff + .008, q.z + .013 * u)))
        rows.append(ring)
    p.loft(rows, "nina_hair", caps=(False, True), colors=lambda i, j: streak(i, j) if i else None)
    # The parting runs from the forehead over the crown to the nape.
    line = [V((0, (skull(0, z).y - .008) * k + .008 - .0010, z + .013 * (z - .206) / .044 + .001)) for z, k in ((.207, 1.078), (.222, 1.098), (.240, 1.118))]
    line += [V((0, -.030, .2655)), V((0, .030, .2655))]
    line += [V((0, (skull(6, z).y - .008) * k + .008 + .0012, z + .013 * (z - .04) / .21)) for z, k in ((.236, 1.118), (.200, 1.10), (.150, 1.097), (.090, 1.095), (.044, 1.078))]
    p.sweep([(-.0030, -.002), (.0030, -.002), (.0030, .0016), (-.0030, .0016)], line, "nina_dk", up=(1, 0, 0) if False else (0, -.2, 1))
    for s in (1, -1):
        # A lock swept from the parting over each temple softens the forehead.
        for (x0, z0), (x1, z1), (x2, z2), w in (((.006, .214), (.050, .190), (.088, .142), .017), ((.030, .222), (.078, .186), (.099, .128), .015)):
            rings = []
            for (x, z), k in (((x0, z0), .35), ((x1, z1), 1), ((x2, z2), .30)):
                q = min((skull(j, z).lerp(skull(j + 1, z), t / 6) for j in range(4) for t in range(7)), key=lambda q: abs(q.x - x))
                away = V((q.x, q.y, 0)).normalized()
                q = V((q.x * s, q.y, z)) + V((away.x * s, away.y, 0)) * .006
                away = V((away.x * s, away.y, 0))
                rings.append([q + Z * w * k - away * .010, q + Z * w * k * .8 + away * .004, q + away * .010, q - Z * w * k + away * .003, q - Z * w * k - away * .010])
            p.loft(rings, "nina_hair", colors=lambda i, j: "nina_hair_lt" if j == 1 else None)
    return p


def bunch(s):
    """Hangs from its ribbon; built in place, turning about the bone bunch.l or bunch.r."""
    p = Part()
    a = joint("bunch.l")
    path = [(-.012, .000, -.002), (.012, .004, .006), (.036, .010, .014), (.062, .014, -.004), (.076, .014, -.042), (.078, .010, -.088), (.070, .004, -.128), (.062, .000, -.152)]
    size = (.019, .018, .031, .039, .041, .036, .023, .005)
    rng = random.Random(3)
    rings = []
    points = [a + V(q) for q in path]
    for i, (q, r) in enumerate(zip(points, size)):
        d = (points[min(i + 1, len(path) - 1)] - points[max(i - 1, 0)]).normalized()
        rings.append(base.section(q, d, (0, -1, 0), r, r * 1.05, 7, twist=8 * i))
    p.loft(rings, "nina_hair", colors=lambda i, j: "nina_hair_lt" if rng.random() < .28 else None)
    # Ribbon round the root and a bow facing forwards.
    d = (points[1] - points[0]).normalized()
    p.loft([base.section(points[1] + d * o, d, (0, -1, 0), r, r, 7) for o, r in ((-.008, .020), (-.006, .0245), (.006, .0245), (.008, .020))], "ribbon", caps=(False, False))
    knot = points[1] + V((0, -.026, .004))
    p.box((.014, .012, .014), knot, "ribbon", .003)
    for up, out in ((1, .9), (-1, .6)):
        tip = knot + V((.020 * out, -.004, .030 * up))
        side = V((.014, 0, -.006 * up))
        p.loft([[knot + V((0, -.003, 0)), knot + V((.003, .002, 0)), knot + V((0, .004, 0))], [tip - side + V((0, -.006, 0)), tip + side + V((0, -.004, 0)), tip + V((0, .008, 0))]], "ribbon")
    if s < 0:
        p.move(p.bm.faces[:], Matrix.Diagonal((-1, 1, 1, 1)))
    return p


def eyes_open(tree):
    p = Part()
    x, z, w, h = EYE
    for s in (1, -1):
        c, out, across, up = eye_frame(tree, s)
        ring = lambda rw, rh, o, n=10, dx=0, dz=0: [c + out * o + across * (dx + rw * math.cos(math.tau * i / n)) + up * (dz + rh * math.sin(math.tau * i / n)) for i in range(n)]
        p.loft([ring(w, h, -.012), ring(w, h, .0005), ring(w * .92, h * .92, .0030)], "white", caps=(False, True))
        # Big dark irises looking a little inwards, with a spark each.
        dx = -.0016 * s
        p.face(ring(.0176, .0206, .0040, 12, dx, .0012), "iris")
        p.face(ring(.0106, .0130, .0046, 8, dx, .0012), "ink")
        p.face(ring(.0056, .0066, .0052, 6, dx - .0056, .0088), "white")
        p.face(ring(.0025, .0028, .0052, 5, dx + .0064, -.0080), "white")
        # Upper lashes, thicker towards the temple.
        lash = []
        for k in range(8):
            a = math.radians(6 + 166 * k / 7)
            a = a if s > 0 else math.pi - a
            t = .0046 - .0026 * k / 7
            cover = .80 + .12 * abs(k / 3.5 - 1)         # the lid rests on the iris
            inner = c + across * (w * .97 * math.cos(a)) + up * (h * cover * math.sin(a))
            outer = c + across * ((w + t) * math.cos(a)) + up * ((h + t) * math.sin(a))
            lash.append([inner - out * .006, inner + out * .0052, outer + out * .0046, outer - out * .008])
        p.loft(lash, "ink")
        corner = c + across * (w * .98 * s) + up * (h * .22)
        for lift, reach in ((.0070, .0085), (.0130, .0070)):
            root = corner + up * (lift - .004) - across * (.0012 * s)
            tip = root + across * (reach * s) + up * .0050
            p.loft([[root - up * .0024 - out * .003, root + up * .0024 - out * .003, root + out * .0042], [tip, tip + up * .0004, tip + out * .0004]], "ink")
    return p


def eyes_shut(tree):
    p = Part()
    x, z, w, h = EYE
    for s in (1, -1):
        stroke(p, tree, [((x + k * w * 1.02) * s, z - .0125 + .0115 * k * k, .0027 - .0013 * abs(k)) for k in (-1, -.72, -.36, 0, .36, .72, 1)], "ink", .0010, .0030)
        for k, dx, dz in ((.98, .0085, -.0010), (.70, .0065, -.0065)):
            a, _ = onto(tree, (x + k * w) * s, z - .0125 + .0115 * k * k, .002)
            b, _ = onto(tree, (x + k * w + dx) * s, z - .0125 + .0115 * k * k + dz, .003)
            p.loft([[a + V((0, 0, .002)), a - V((0, 0, .002)), a + V((0, -.003, 0))], [b + V((0, 0, .0004)), b - V((0, 0, .0004)), b + V((0, -.0006, 0))]], "ink")
    return p


def brows(p, tree, raised):
    for s in (1, -1):
        stroke(p, tree, [(s * a, b + raised, h) for a, b, h in ((.022, .1385, .0020), (.034, .1450, .0033), (.048, .1465, .0031), (.062, .1415, .0014))], "nina_hair", .0008, .0032)


def face_neutral(tree):
    p = Part()
    brows(p, tree, 0)
    # Closed lips with the corners just turned up.
    stroke(p, tree, [(k * .0175, .0325 + .0056 * k * k, .0027 - .0014 * abs(k)) for k in (-1, -.6, -.2, .2, .6, 1)], "lip", .0008, .0026)
    return p


def face_smile(tree):
    """Wide open smile with one milk tooth missing."""
    p = Part()
    brows(p, tree, .0065)
    top = lambda x: .0400 + 7.0 * x * x
    n = 8
    xs = [-.0270 + .0540 * i / n for i in range(n + 1)]
    low = lambda x: .0400 - .0225 * max(0, 1 - (x / .0270) ** 2) ** .75 + 7.0 * x * x * .9
    line = [(x, top(x)) for x in xs]
    under = [(x, low(x)) for x in xs[1:-1]]
    patch(p, tree, line + under[::-1], .0014, "mouth", .0002)
    # Upper teeth follow the lip; the gap shows the dark mouth.
    for a, b in ((-.0195, -.0125), (-.0120, -.0052), (-.0045, .0045), (.0128, .0195)):
        q = [(a, top(a) - .0010), (b, top(b) - .0010), (b * .99, top(b) - .0070), (a * .99, top(a) - .0070)]
        p.face([onto(tree, x, z, .0026)[0] for x, z in (q[0], q[3], q[2], q[1])], "white")
    tongue = [(-.0110, .0240), (0, .0275), (.0110, .0240), (.0085, .0208), (0, .0193), (-.0085, .0208)]
    patch(p, tree, tongue, .0022, "tongue", .0003)
    stroke(p, tree, [(x, top(x) + .0006, .0012) for x in xs], "lip", .0010, .0018)
    for s in (1, -1):       # dimples
        stroke(p, tree, [(s * a, b, .0011) for a, b in ((.0295, .0510), (.0325, .0465), (.0322, .0410))], "nina_dk", .0004, .0014)
    return p


def face_talk(tree):
    p = Part()
    brows(p, tree, .0035)
    patch(p, tree, oval(0, .0315, .0125, .0100, 10), .0014, "mouth", .0002)
    q = [(-.0075, .0392), (-.0072, .0350), (.0072, .0350), (.0075, .0392)]
    p.face([onto(tree, x, z, .0024)[0] for x, z in q], "white")
    patch(p, tree, [(-.0070, .0268), (0, .0290), (.0070, .0268), (.0040, .0238), (-.0040, .0238)], .0022, "tongue", .0002)
    rim = oval(0, .0315, .0138, .0113, 10)
    for i in range(10):
        a, b = rim[i], rim[(i + 1) % 10]
        inner = [((x) * .86, .0315 + (z - .0315) * .86) for x, z in (a, b)]
        p.face([onto(tree, x, z, l)[0] for (x, z), l in ((a, .0008), (b, .0008), (inner[1], .0030), (inner[0], .0030))], "lip")
    return p


# -- body -------------------------------------------------------------------------
ring = lambda z, w, d, n=12, y=.003: base.section((0, y, z), (0, 0, 1), (0, -1, 0), w, d, n)
DRESS = [(.640, .098, .078), (.662, .097, .077), (.720, .101, .079), (.780, .107, .081), (.826, .109, .078), (.858, .100, .069), (.880, .074, .057), (.896, .050, .046)]


def torso():
    """Pinafore over a white shirt with a round collar and a ribbon."""
    p = Part()
    shell = p.loft([ring(*r) for r in DRESS], "jard", caps=(True, True), colors=lambda i, j: "white" if i >= 5 or i == 4 and j in (2, 3) else "jard_dk" if i == 0 else None)
    p.paint([f for f in shell if f.calc_center_median().z > .89], "white")
    # The neckline of the pinafore dips in front, over the shirt.
    p.bm.normal_update()
    tree = BVHTree.FromBMesh(p.bm)
    dip = [(-.040, .8570), (-.024, .812), (.024, .812), (.040, .8570)]
    q = []
    for x, z in dip:
        hit, n, _, _ = tree.ray_cast(V((x, -1, z)), V((0, 1, 0)))
        q.append(hit + V((0, -.0025, 0)))
    p.face(q, "white")
    # Collar: two rounded leaves lying on the chest and one band round the nape.
    for s in (1, -1):
        leaf = [(.004, .878), (.004, .858), (.018, .838), (.040, .834), (.060, .846), (.066, .866), (.052, .884), (.026, .890)]
        rim = []
        for x, z in leaf:
            hit, n, _, _ = tree.ray_cast(V((x * s, -1, z)), V((0, 1, 0)))
            rim.append(hit + V((.1 * s * x, -1, .5)).normalized() * .007)
        order = rim if s < 0 else rim[::-1]
        p.loft([[r + V((0, .012, -.004)) for r in order], order], "white", caps=(False, True), colors=lambda i, j: "white_dk")
    band = []
    for k in range(9):
        a = math.radians(-20 + 220 * k / 8)
        c, d = math.cos(a), math.sin(a)
        band.append([V((c * r, .004 + d * r * .92, z)) for r, z in ((.050, .900), (.060, .902), (.078, .872), (.066, .866))])
    p.loft(band, "white", colors=lambda i, j: "white_dk" if j == 2 else None)
    bow = V((0, -.0815, .848))
    p.box((.014, .012, .014), bow, "ribbon", .003)
    for s in (1, -1):
        tip = bow + V((.027 * s, .002, .002))
        p.loft([[bow + V((0, o, h)) for o, h in ((-.003, .004), (-.003, -.004), (.004, 0))], [tip + V((0, o, h)) for o, h in ((-.003, .012), (-.003, -.011), (.006, 0))]], "ribbon")
        tail = bow + V((.012 * s, -.002, -.030))
        p.loft([[bow + V((o, -.003, -.003)) for o in (-.004, .004)] + [bow + V((0, .004, -.003))], [tail + V((o, -.002, 0)) for o in (-.006, .006)] + [tail + V((0, .004, 0))]], "ribbon")
        hit, _, _, _ = tree.ray_cast(V((.030 * s, -1, .765)), V((0, 1, 0)))
        p.box((.012, .008, .012), hit, "jard_line", .003)
    # Skirt: twelve box pleats, checked with a pale line near the hem.
    pleats = 24
    levels = [(.668, .100, .080, 0), (.640, .108, .089, .020), (.560, .136, .117, .045), (.470, .164, .148, .062), (.448, .1705, .1555, .064), (.438, .1735, .1585, .065), (.392, .186, .173, .070), (.372, .191, .178, .070)]
    rows = []
    for z, w, d, fold in levels:
        rows.append([V((math.cos(math.tau * (i + .5) / pleats) * w * (1 + (fold if i % 4 in (0, 1) else -fold)), .003 + math.sin(math.tau * (i + .5) / pleats) * d * (1 + (fold if i % 4 in (0, 1) else -fold)), z)) for i in range(pleats)])
    p.loft(rows, "jard", caps=(False, False), colors=lambda i, j: "jard_dk" if i == 0 else "jard_line" if i == 4 else "jard_dk" if j % 4 in (1, 3) or i == 6 else None)
    inner = [[V((q.x * k, .003 + (q.y - .003) * k, q.z + lift)) for q in rows[r]] for r, k, lift in ((7, 1, 0), (7, .94, .006), (2, .86, .0))]
    p.loft(inner, "jard_dk", caps=(False, True), fix=True)
    return p


def pelvis():
    p = Part()
    p.loft([ring(z, w, d, 10) for z, w, d in ((.478, .040, .046), (.500, .078, .064), (.545, .092, .074), (.600, .086, .070), (.640, .080, .064))], "jard_dk")
    return p


def neck():
    p = Part()
    p.loft([base.section(c, (0, -.10, 1), (0, -1, 0), w, d, 8) for c, w, d in (((0, .006, .880), .036, .037), ((0, .002, .912), .034, .036), ((0, -.003, .945), .034, .038), ((0, -.005, .975), .036, .042))], "nina",
           colors=lambda i, j: "nina_dk" if j in (1, 2) else None)
    return p


def hand(part, wrist, direction, palm, sign, scale, bends, thumb, color="nina", shade="nina_dk"):
    """Palm, four fingers and a thumb, as open or closed as `bends` says."""
    d = V(direction).normalized()
    side = d.cross(V(palm)).normalized()
    palm = side.cross(d).normalized()
    side *= sign
    at = lambda along, across, depth: V(wrist) + (d * along + side * across + palm * depth) * scale

    def plate(along, w, t, tilt=0.0):
        outline = [(-w, -t * .5), (-w * .55, -t), (w * .55, -t), (w, -t * .5), (w * .9, t * .8), (-w * .9, t * .8)]
        return [at(along + u * tilt, u, v) for u, v in outline]

    part.loft([plate(-.014, .025, .021), plate(.018, .031, .020), plate(.056, .040, .018), plate(.086, .041, .015, -.10)], color, colors=lambda i, j: shade if j in (3, 4, 5) and i > 0 else None, caps=(False, True))

    def finger(start, heading, lengths, bends, r):
        axis = heading.cross(palm).normalized()
        p, h, rings = V(start), heading.normalized(), []
        for i in range(len(lengths) + 1):
            turned = Matrix.Rotation(math.radians(bends[i] if i < len(lengths) else 0), 3, axis) @ h
            rise = axis.cross((h + turned).normalized()).normalized()
            k = r * (.90 ** i) * (.72 if i == len(lengths) else 1)
            rings.append([p + axis * k - rise * k * .8, p + axis * k + rise * k * .8, p - axis * k + rise * k * .8, p - axis * k - rise * k * .8])
            h = turned
            if i < len(lengths):
                p = p + h * lengths[i] * scale
        part.loft(rings, color, caps=(False, True), colors=lambda i, j: shade if i == len(lengths) - 1 else None)

    for u, length, splay in ((-.032, .98, -4), (-.011, 1.08, -1), (.011, 1.04, 2), (.031, .86, 5)):
        angle = math.radians(splay)
        finger(at(.082 - abs(u) * .15, u, -.002), d * math.cos(angle) + side * math.sin(angle), (.033 * length, .025 * length, .020 * length), bends, .0126 * scale)
    finger(at(.020, -.027, .003), (d * .88 - side * .42 + palm * .34).normalized(), (.032, .027, .020), thumb, .0140 * scale)


FIST, OPEN = ((52, 74, 60), (26, 40, 30)), ((24, 34, 26), (6, 16, 18))
HAND = .80
rest_hand = lambda side: ((joint(f"hand.{side}") - joint(f"forearm.{side}")).normalized(), V((-.92 * SIDES[side], .18, -.30)))


def arm(side):
    p = Part()
    s = SIDES[side]
    a, b, c = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
    sleeve = [(-.10, .014, .022), (-.04, .030, .038), (.08, .041, .046), (.24, .042, .045), (.55, .036, .039), (.86, .033, .036), (1.0, .033, .037), (1.14, .032, .035), (1.50, .031, .033), (1.70, .030, .032), (1.71, .034, .036), (1.90, .033, .035), (1.90, .024, .026)]
    base.limb(p, (a, b, c), (0, 1, 0), sleeve, "white", sides=8, caps=(True, True), colors=lambda i, j: "white_dk" if i in (9, 11) or i == 4 and j % 3 == 0 else None)
    base.limb(p, (a, b, c), (0, 1, 0), [(1.82, .021, .021), (2.02, .021, .018)], "nina")
    d, palm = rest_hand(side)
    hand(p, c, d, palm, s, HAND, *(OPEN if s > 0 else FIST))
    return p


def leg(side):
    """Dark cycling shorts under the skirt, bare knees and a turned-down white sock."""
    p = Part()
    joints = [joint(f"{n}.{side}") for n in ("thigh", "shin", "foot")]
    stations = [(-.10, .024, .030), (.05, .044, .052), (.30, .052, .058), (.52, .049, .055), (.52, .043, .049), (.80, .037, .042), (.93, .036, .043), (1.05, .035, .042), (1.20, .032, .036),
                (1.20, .037, .042), (1.30, .038, .043), (1.31, .034, .039), (1.50, .034, .041), (1.75, .028, .032), (1.97, .025, .028)]
    base.limb(p, joints, (0, -1, 0), stations, "nina", sides=8, caps=(True, True),
              colors=lambda i, j: "jard_dk" if i < 4 else "white" if i >= 8 and i != 10 else "white_dk" if i == 10 else "nina_dk" if i in (6, 7) and j in (1, 2) else None)
    return p


def shoe(side):
    """Black school shoe with a strap."""
    p = Part()
    turn = Matrix.Rotation(math.radians(5 * SIDES[side]), 3, "Z")
    place = lambda x, y, z: joint(f"foot.{side}") + turn @ V((x, y, z - padre.ANKLE))

    def cut(y, w, high, top):
        return [place(-w, y, .017), place(w, y, .017), place(w * 1.03, y, .017 + (high - .017) * .5), place(w * top, y, high), place(-w * top, y, high), place(-w * 1.03, y, .017 + (high - .017) * .5)]

    p.loft([cut(.056, .022, .054, .74), cut(.040, .031, .060, .80), cut(.012, .032, .050, .84), cut(-.022, .034, .040, .78), cut(-.055, .039, .041, .64), cut(-.088, .039, .037, .6), cut(-.112, .031, .031, .6), cut(-.124, .020, .026, .6)], "iron",
           colors=lambda i, j: "white" if j == 3 and i in (1, 2) else "iron_lt" if i in (5, 6) and j == 3 else None)
    p.loft([[place(-w, y, .021), place(w, y, .021), place(w, y, z), place(-w, y, z)] for y, w, z in
            ((.062, .024, .005), (padre.HEEL, .034, 0), (.014, .035, 0), (.004, .033, .005), (-.026, .036, .005), (-padre.BALL + .006, .042, 0), (-.094, .042, 0), (-.118, .033, .003), (-.131, .022, .008))], "ink")
    strap = [place(x, -.016, z) for x, z in ((-.036, .026), (-.034, .046), (-.018, .062), (.018, .062), (.034, .046), (.036, .026))]
    p.sweep([(-.008, -.002), (.008, -.002), (.008, .004), (-.008, .004)], strap, "iron", up=(0, 0, 1))
    p.box((.006, .012, .012), place(.0365 * SIDES[side], -.016, .044), "chrome", .002)
    return p


def backpack():
    """Bigger than her back in every direction, with a star, a pocket and a key ring."""
    p = Part()
    p.box((.310, .165, .400), (0, .172, .720), "pack", .036, taper=(.90, .84))
    p.box((.316, .182, .100), (0, .170, .885), "pack_lt", .034, taper=(.84, .74))
    p.box((.230, .070, .170), (0, .268, .640), "pack_dk", .020, taper=(.94, .80))
    p.box((.238, .078, .030), (0, .266, .720), "ribbon", .008)
    p.box((.014, .012, .028), (.050, .306, .708), "chrome", .003)
    for s in (1, -1):
        p.box((.050, .100, .130), (.160 * s, .176, .610), "pack_dk", .014)
    # Handle, and a paper star sewn on the back.
    p.sweep([(-.012, -.004), (.012, -.004), (.012, .004), (-.012, .004)], [V((x, .165, z)) for x, z in ((-.045, .925), (-.035, .960), (.035, .960), (.045, .925))], "ribbon", up=(0, 1, 0))
    star = [((.036 if i % 2 == 0 else .016) * math.sin(math.tau * i / 10), (.036 if i % 2 == 0 else .016) * math.cos(math.tau * i / 10)) for i in range(10)]
    lean = Matrix.Rotation(math.radians(4), 4, "X")
    centre = kit.frame((0, .2465, .800), (-1, 0, 0), (0, -.10, 1))
    rim = [centre @ V((x, y, .004)) for x, y in star]
    middle = centre @ V((0, 0, .012))
    back = [centre @ V((x, y, -.012)) for x, y in star]
    for i in range(10):
        k = (i + 1) % 10
        p.face([rim[k], rim[i], middle], "white")
        p.face([rim[i], rim[k], back[k], back[i]], "white_dk")
    # A felt ladybird hangs from the zip.
    p.lathe([(0, -.018), (.012, -.013), (.017, 0), (.012, .013), (0, .018)], 7, (-.082, .318, .655), "wheel_a", axis="Y")
    p.box((.012, .012, .010), (-.082, .322, .674), "ink", .003)
    p.box((.004, .004, .040), (-.082, .312, .698), "chrome", 0)
    for s in (1, -1):
        strap = [(.070, .105, .872), (.075, .070, .896), (.078, .010, .900), (.079, -.045, .884), (.080, -.078, .840), (.081, -.090, .775), (.086, -.086, .705), (.106, -.050, .640), (.116, .020, .612), (.100, .105, .606)]
        p.sweep([(-.014, -.004), (.014, -.004), (.014, .005), (-.014, .005)], [V((x * s, y, z)) for x, y, z in strap], "pack_dk", up=(s, -.3, .8))
    return p


def pinwheel():
    """Paper pinwheel: the stick with its pin, and the sails that turn on it.

    Both stand with the stick along +Z and the pin along -Y; the grip is the origin.
    """
    stick, sails = Part(), Part()
    stick.lathe([(.0036, -.060), (.0042, -.058), (.0042, .205), (.0036, .207)], 6, (0, 0, 0), "plank_lt")
    stick.lathe([(.0022, .0), (.0022, .026), (.0055, .026), (.0055, .031), (0, .033)], 6, (0, 0, .194), "pack", axis="Y")
    r, n = .078, 4
    for i, (front, back) in enumerate((("wheel_a", "wheel_c"), ("wheel_b", "white"), ("wheel_c", "wheel_a"), ("wheel_d", "white"))):
        turn = Matrix.Rotation(math.tau * i / n, 3, "Y")
        at = lambda x, z, y: turn @ V((x, y, z))
        # Each sail folds one corner of the paper back to the pin.
        hub, tip, flat, mid = at(0, 0, 0), at(r * .72, r * .72, .002), at(-.004, r * .98, .003), at(.003, .006, -.013)
        curl = at(r * .40, r * .70, -.020)
        for a, b, c, color in ((hub, tip, flat, back), (tip, curl, flat, front), (curl, mid, flat, front)):
            shift = V((0, .0008, 0))
            sails.face([a - shift, b - shift, c - shift], color)
            sails.face([c + shift, b + shift, a + shift], back if color == front else front)
    return stick, sails


def rope():
    """Skipping rope: hangs in a loop from two handles; bone `rope` turns it."""
    p = Part()
    c = joint("rope")
    r, half = .738, .250
    path = []
    for k in range(17):
        a = math.pi * k / 16
        x = -math.cos(a)
        path.append(c + V((math.copysign(abs(x) ** .75, x) * (half + .075), 0, -r * math.sin(a) ** .62)))
    p.sweep([(-.006, 0), (0, -.006), (.006, 0), (0, .006)], path, "white", up=(0, 1, 0))
    for s in (1, -1):
        p.lathe([(.009, -.060), (.011, -.052), (.0085, .0), (.010, .070), (.007, .078)], 6, c + V((s * half, 0, 0)), "wheel_a", axis="X", colors=["wheel_c", "wheel_a", "wheel_a", "wheel_c"])
    return p


# -- skin ---------------------------------------------------------------------------
def skin_torso(q):
    a, b = smooth(.590, .660, q.z), smooth(.670, .760, q.z)
    # The skirt has a bone in front and one behind; its sides lean on the thighs.
    low = 1 - smooth(.420, .650, q.z)
    fore, aft = low * smooth(.030, -.085, q.y), low * smooth(.0, .085, q.y) * .9
    out = {"hips": (1 - a) * (1 - fore - aft), "spine": a * (1 - b), "chest": b, "skirt_f": fore, "skirt_b": aft}
    for side, s in SIDES.items():
        x = q.x * s
        thigh = max(0, low - fore - aft) * .5 * smooth(-.075, .075, x)
        lift = smooth(.045, .105, x) * smooth(.770, .850, q.z)
        for bone, w in ((f"thigh.{side}", thigh), (f"clavicle.{side}", lift * .6), (f"upper_arm.{side}", lift * .2)):
            out = {k: v * (1 - w) for k, v in out.items()}
            out[bone] = w
    return out


def skin_neck(q):
    a, b = smooth(.880, .910, q.z), smooth(.915, .955, q.z)
    return {"chest": 1 - a, "neck": a * (1 - b), "head": b}


def skin_arm(side):
    root = joint(f"upper_arm.{side}")
    axis = (joint(f"forearm.{side}") - root).normalized()

    def weights(q):
        out = padre.along(side, q, ("upper_arm", "forearm", "hand"), (.034, .014))
        hold = 1 - smooth(-.03, .045, (q - root).dot(axis))
        out = {k: v * (1 - hold * .55) for k, v in out.items()}
        out[f"clavicle.{side}"] = hold * .55
        return out
    return weights


def skin_shoe(side):
    ball = joint(f"toes.{side}").y

    def weights(q):
        t = smooth(-.014, .014, ball - q.y)
        return {f"foot.{side}": 1 - t, f"toes.{side}": t}
    return weights


def skin_pack(q):
    if q.y > .080:
        return {"pack": 1}
    t = smooth(.0, .080, q.y)
    return {**{k: v * (1 - t) for k, v in skin_torso(q).items() if not k.startswith("thigh")}, "pack": t}


def bind(obj, weigh, rig):
    """Vertex groups from a weight function, four bones at most, and the armature."""
    groups = {}
    for v in obj.data.vertices:
        found = sorted(((w, b) for b, w in weigh(v.co).items() if w > .004), reverse=True)[:4]
        total = sum(w for w, _ in found)
        for w, bone in found:
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([v.index], w / total, "REPLACE")
    obj.parent = rig
    obj.modifiers.new("rig", "ARMATURE").object = rig
    return obj


def merge(objects, name):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    objects[0].name = objects[0].data.name = name
    return objects[0]


def armature(name):
    rig = padre.armature()
    rig.name = rig.data.name = name
    return rig


GRIP = V((0, 0, 0))
SWAPS = ("ojos_abiertos", "ojos_cerrados", "cara_neutral", "cara_sonrisa", "cara_habla", "cuerda")


def build():
    mix(TONES)
    colours()
    rig = armature("lucia")
    placed = Matrix.Translation(HEAD_AT) @ Matrix.Diagonal((HEAD_SCALE, HEAD_SCALE, HEAD_SCALE, 1))
    head, tree = skin_head()
    whole = Part()
    whole.add(head, placed)
    whole.add(hair(), placed)
    on_head = lambda q: {"head": 1}
    parts = [(torso(), skin_torso), (neck(), skin_neck), (whole, on_head), (pelvis(), lambda q: {"hips": 1}), (backpack(), skin_pack)]
    for side, s in SIDES.items():
        limb = (lambda k: lambda q: padre.along(k, q, ("thigh", "shin"), (.045,)))(side)
        parts += [(arm(side), skin_arm(side)), (leg(side), limb), (shoe(side), skin_shoe(side)), (bunch(s), (lambda k: lambda q: {f"bunch.{k}": 1})(side))]
    body = merge([bind(part.finish(f"part_{n}"), weigh, rig) for n, (part, weigh) in enumerate(parts)], "lucia_mesh")
    out = {"lucia_mesh": body}
    for name, make in (("ojos_abiertos", eyes_open), ("ojos_cerrados", eyes_shut), ("cara_neutral", face_neutral), ("cara_sonrisa", face_smile), ("cara_habla", face_talk)):
        part = Part()
        part.add(make(tree), placed)
        out[name] = bind(part.finish(name), on_head, rig)
    out["cuerda"] = bind(rope().finish("cuerda"), lambda q: {"rope": 1}, rig)
    for name in ("ojos_cerrados", "cara_sonrisa", "cara_habla", "cuerda"):
        out[name]["hidden"] = True
    # The pinwheel hangs from the bone of the right hand, through the closed fist.
    stick, sails = pinwheel()
    toy, wheel = stick.finish("ringlete"), sails.finish("ringlete_aspas")
    wheel.parent, wheel.location = toy, (0, -.030, .194)
    d, palm = rest_hand("r")
    across = d.cross(palm).normalized()
    palm = across.cross(d).normalized()
    thumb = across                       # for the right hand, `side` times -1 points at the little finger
    middle = joint("hand.r") + (d * .070 + palm * .026) * HAND
    face_way = (d * .55 - palm * .85).normalized()
    side = thumb.cross(face_way).normalized() * -1
    frame_ = Matrix((side, -face_way, thumb)).transposed()
    if frame_.determinant() < 0:
        frame_ = Matrix((-side, -face_way, thumb)).transposed()
    toy.parent, toy.parent_type, toy.parent_bone = rig, "BONE", "hand.r"
    bpy.context.view_layer.update()
    toy.matrix_world = Matrix.Translation(middle) @ frame_.to_4x4()
    out["ringlete"], out["ringlete_aspas"] = toy, wheel
    return rig, out


# -- movement -------------------------------------------------------------------------
class Pose(padre.Pose):
    """The father's pose with hands that can be sent to a place."""

    def spine(self, *turns):
        super().spine(*turns)
        self.turn.update({"bunch.l": turns[-1], "bunch.r": turns[-1], "rope": turns[0], "skirt_f": turns[0], "skirt_b": turns[0]})

    def drape(self):
        """Lay the skirt over whatever the thighs do."""
        hips, lean = self.turn["hips"], []
        for side in SIDES:
            d = hips.transposed() @ self.turn[f"thigh.{side}"] @ (joint(f"shin.{side}") - joint(f"thigh.{side}"))
            lean.append(math.degrees(math.atan2(-d.y, -d.z)))
        front, back = max(lean), -min(lean)
        self.turn["skirt_f"] = hips @ rot(X, -max(.30 * front, front - 19, 0))
        self.turn["skirt_b"] = hips @ rot(X, max(.35 * back, back - 26, -10 if front > 70 else 0))

    def at(self, bone, point):
        """Where a point fixed to `bone` in the standing pose is now."""
        return self.place(bone) + self.turn[bone] @ (V(point) - joint(bone))

    def grab(self, side, wrist, pole, fingers, palm, frame="chest", shrug=0.0):
        """Send a wrist to a standing-pose point of `frame`; pole, fingers and palm turn with it.

        `pole` is where the elbow points. Vectors are for her left side and are mirrored.
        """
        s = SIDES[side]
        m = lambda v: V((v[0] * s, v[1], v[2]))
        turn = self.turn[frame]
        self.turn[f"clavicle.{side}"] = self.turn["chest"] @ rot(Y, -shrug * s)
        a, b, c = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
        start, goal = self.place(f"upper_arm.{side}"), self.at(frame, m(wrist))
        l0, l1 = (b - a).length, (c - b).length
        reach = goal - start
        limit = (l0 + l1) * .995
        if reach.length > limit:
            reach = reach.normalized() * limit
        d = reach.length
        cos = min(1, max(-1, (l0 * l0 + d * d - l1 * l1) / (2 * l0 * d)))
        way = reach.normalized()
        out = turn @ m(pole)
        out = (out - way * out.dot(way)).normalized()
        elbow = start + way * (l0 * cos) + out * (l0 * math.sqrt(max(0, 1 - cos * cos)))
        self.turn[f"upper_arm.{side}"] = aim(elbow - start, out) @ aim(b - a, Y).transposed()
        self.turn[f"forearm.{side}"] = aim(start + reach - elbow, out) @ aim(c - b, Y).transposed()
        d0, p0 = rest_hand(side)
        f, p = turn @ m(fingers).normalized(), turn @ m(palm).normalized()
        self.turn[f"hand.{side}"] = aim(f, p) @ aim(d0, p0).transposed()


padre_pose = padre.Pose


def gait(*args, **more):
    padre.Pose = Pose
    try:
        return padre.gait(*args, **more)
    finally:
        padre.Pose = padre_pose


STRAP = dict(wrist=(.146, -.126, .738), pole=(.80, .35, -.50), fingers=(-.62, .02, .78), palm=(-.15, 1, .05))


def hold_strap(pose, side, sway=0.0):
    x, y, z = STRAP["wrist"]
    pose.grab(side, (x, y - .004 * sway, z + .006 * sway), STRAP["pole"], STRAP["fingers"], STRAP["palm"])


def hold_wheel(pose, up=0.0, out=0.0, turn=0.0):
    """Right hand in front of the shoulder, the pinwheel upright beside her."""
    pose.grab("r", (.150 + out, -.165, .735 + up), (.60, .35, -.70), (-.55, -.80, .15 + turn), (-.72, .62, .10))


def idle(t):
    pose = Pose()
    breath, rock = swell(t * 2), wave(t)
    pose.hips = V((.014 * rock, .008, .5745 + .0015 * breath))
    pose.spine(rot(Y, 2.2 * rock) @ rot(Z, 3 * rock), rot(Y, .6 * rock) @ rot(X, 1), rot(Z, -2 * rock) @ rot(X, 2 + breath), rot(X, 3), rot(Z, 9 * wave(t + .12)) @ rot(Y, 5 * wave(t + .2)) @ rot(X, -1 + 2 * swell(t)))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, -.6 * breath)
    pose.leg("r", .0, yaw=9, out=.006)
    pose.leg("l", .035, yaw=12, out=.012)
    hold_strap(pose, "l", breath)
    hold_wheel(pose, .010 * wave(t + .15), .006 * swell(t))
    return pose


def walk(t):
    pose = gait(t, "walk", 20 / 36, .240, .040, 14, 46, .551, .013, .03, .012, 3, 8, (26, 2, 16, 20, 12), out=-.010)
    # A child's walk: the head nods from side to side with every step.
    pose.turn["head"] = pose.turn["head"] @ rot(Y, 4 * wave(t + .06)) @ rot(X, -4)
    pose.turn["bunch.l"] = pose.turn["bunch.r"] = pose.turn["head"]
    hold_strap(pose, "l", swell(2 * t))
    hold_wheel(pose, .010 * swell(2 * t + .2), .010 * wave(t))
    return pose


def run(t):
    pose = gait(t, "run", 8 / 30, .185, .115, 5, 52, .532, .021, .14, .008, 12, 10, (42, -2, 62, 18, 19), kick=34, out=-.016)
    # The pinwheel leans outwards, clear of her face.
    pose.turn["hand.r"] = pose.turn["forearm.r"] @ Matrix.Rotation(math.radians(38), 3, rest_hand("r")[0])
    pose.turn["head"] = pose.turn["head"] @ rot(X, -7)
    pose.turn["bunch.l"] = pose.turn["bunch.r"] = pose.turn["head"]
    return pose


def crouch_idle(t):
    """Hiding: a small ball on her heels, both hands over a giggle."""
    pose = Pose()
    breath = swell(t * 3)
    look = 16 * (smooth(.10, .22, t) - smooth(.42, .54, t)) - 16 * (smooth(.54, .66, t) - smooth(.86, .98, t))
    giggle = math.sin(math.tau * t * 24) * (smooth(.30, .33, t) - smooth(.42, .47, t))
    pose.hips = V((0, .098, .205 + .0025 * breath + .002 * giggle))
    pose.spine(rot(X, 16), rot(X, 24), rot(X, 29 + breath + .8 * giggle), rot(X, 18), rot(Z, look) @ rot(Y, look * .25) @ rot(X, 5 + 1.2 * giggle))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, -6 - .6 * breath)
    pose.leg("l", .050, 0, yaw=5, out=-.004)
    pose.leg("r", .012, 0, yaw=5, out=-.004)
    x, y, z = HEAD_AT + V((0, -.096, .034)) * HEAD_SCALE
    pose.grab("l", (.062, y - .050, z - .036), (.55, -.15, -.90), (-.86, .02, .52), (-.10, 1, .10), frame="head")
    pose.grab("r", (.068, y - .068, z - .052), (.55, -.15, -.90), (-.84, .06, .56), (-.10, 1, .10), frame="head")
    return pose


def wave_hand(t):
    """Big hello with the left arm, up on her toes at every other swing."""
    pose = Pose()
    beat = wave(t * 4)
    hop = max(0, swell(t * 2)) ** 1.5
    pose.hips = V((-.010, .006, .5745 + .020 * hop))
    pose.spine(rot(Y, -3), rot(Y, -4), rot(Y, -5) @ rot(X, -1) @ rot(Z, -4), rot(Y, 1), rot(Y, 7 + 2 * wave(t * 2)) @ rot(X, -5) @ rot(Z, -3))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, -2 * hop)
    pose.leg("r", .0, 24 * hop, 0, yaw=9, out=.006)
    pose.leg("l", .025, 24 * hop, 0, yaw=12, out=.012)
    pose.grab("l", (.268 + .040 * beat, -.050, 1.045 - .008 * beat * beat), (.80, .30, -.75), (.18 + .50 * beat, -.10, 1), (0, -1, -.05), shrug=16)
    hold_wheel(pose, .008 * beat)
    return pose


def talk(t):
    """Tells a story: the free hand draws it in the air."""
    pose = Pose()
    a, b = wave(t), wave(t * 3 + .1)
    pose.hips = V((.010 * a, .008, .5745 + .002 * swell(t * 2)))
    pose.spine(rot(Y, 2 * a) @ rot(Z, 3 * a), rot(Y, .6 * a), rot(Z, 4 * wave(t + .1)) @ rot(X, 2 + 1.2 * b), rot(X, 2), rot(Z, 6 * wave(t * 2)) @ rot(Y, 5 * wave(t + .3)) @ rot(X, -3 + 4 * b))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, -.8 * b)
    pose.leg("r", .0, yaw=9, out=.006)
    pose.leg("l", .035, yaw=12, out=.012)
    show = smooth(.05, .20, t) - smooth(.55, .72, t)
    lift = .5 + .5 * wave(t * 3)
    pose.grab("l", (.150 + .085 * show, -.185 - .010 * lift, .720 + .055 * show * lift), (.70, .30, -.65), (-.15 + .55 * show, -.85, .35), (-.55 + .45 * show, .10, .85 * show - .2), shrug=2 + 3 * show)
    hold_wheel(pose, .012 * b, 0, .1 * a)
    return pose


HOP, FLIGHT = .115, 8           # how high she skips, and frames from the top to the ground


def spline(t, keys):
    """Curve through (moment, value, slope) triples."""
    for (t0, v0, m0), (t1, v1, m1) in zip(keys, keys[1:]):
        if t <= t1:
            w = t1 - t0
            u = (t - t0) / w
            return (2 * u ** 3 - 3 * u ** 2 + 1) * v0 + (u ** 3 - 2 * u ** 2 + u) * w * m0 + (3 * u ** 2 - 2 * u ** 3) * v1 + (u ** 3 - u ** 2) * w * m1
    return keys[-1][1]


def jump_rope(t):
    """One turn of the rope: it passes under her feet at t = 0, when she is highest.

    Both feet leave at frame 28 and touch at frame 8; in between she gives in the
    knees, comes up, and gathers once more for the next jump."""
    pose, turn = Pose(), CLIPS["jump_rope"][0]
    f = t * turn
    down, off = FLIGHT, turn - FLIGHT
    away = min(f, turn - f)
    up = max(0, HOP * (1 - (away / FLIGHT) ** 2))
    fast = 2 * HOP / FLIGHT          # metres per frame at which she leaves and lands
    flying = not down <= f <= off
    height = .584 + up if flying else spline(f, ((down, .584, -fast), (13, .524, 0), (19.5, .560, 0), (23.5, .534, 0), (off, .584, fast)))
    sink = max(0, .572 - height) / .048
    pose.hips = V((0, .012 + .012 * sink, height))
    # The head nods a moment after the knees have given way.
    late = .5 - .5 * math.cos(math.tau * min(1, max(0, (f - 9) / 13)))
    pose.spine(rot(X, 3 + 4 * sink), rot(X, 4 + 3 * sink), rot(X, 5 + 3 * sink), rot(X, 3 + 2 * late), rot(X, 1 + 6 * late - (4 * up / HOP)))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, 5 * wave(t + .04))
    pitch = 24 + 4 * f / FLIGHT if f < down else 32 - 8 * (f - off) / FLIGHT if f > off else spline(f, ((down, 28, -7), (13, 5, 0), (22, 5, 0), (off, 32, 6)))
    toes = .55 * pitch * (1 - (away / FLIGHT) ** 2) if flying else 0
    for side in SIDES:
        pose.leg(side, .012, pitch, toes, yaw=6, out=-.006, lift=up * 1.12)
    # The wrists draw small circles and the rope follows half a turn behind.
    a = math.tau * t
    for side in SIDES:
        pose.grab(side, (.232, -.060 + .014 * math.sin(a), .632 + .014 * math.cos(a)), (.55, .75, .10), (.35, -.80, -.25), (-.30, .25, -.90), frame="hips")
    pose.turn["rope"] = pose.turn["hips"] @ rot(X, 360 * t)
    return pose


BEATS = 8                       # one basic salsa step


def dance(t):
    """Salsa on the spot. Beats: left forward, right in place, left back home, pause; right back, left in place, right home, pause."""
    pose = Pose()
    b = t * BEATS
    move = .44                  # beats that a step takes, arriving on the beat
    go = lambda beat, a, c: a + (c - a) * smooth(beat - move, beat, b if b > beat - 4 else b + BEATS)
    path = {"l": ((0, 0, .105), (2, .105, 0), (3, 0, 0), (5, 0, 0)), "r": ((1, 0, 0), (4, 0, -.105), (6, -.105, 0), (7, 0, 0))}
    lifts = {"l": {0: .034, 2: .030, 5: .026}, "r": {1: .026, 4: .034, 6: .030}}
    spots, ups = {}, {}
    for side, steps in path.items():
        x, up = 0.0, 0.0
        for beat, a, c in steps:
            q = (b - beat + move) % BEATS
            if q < move:
                u = q / move
                x = a + (c - a) * smooth(0, 1, u)
                up = lifts[side].get(beat, 0) * math.sin(math.pi * u)
                break
        else:
            last = max(steps, key=lambda st: (-((b - st[0]) % BEATS)))
            x = last[2]
        spots[side], ups[side] = x, up
    # The weight goes to the foot that has just landed; the hip follows with a roll.
    side_of = [1, -1, 1, 1, -1, 1, -1, -1]
    around = lambda values: sum(values[k % BEATS] * max(0, 1 - abs(((b - k + BEATS / 2) % BEATS) - BEATS / 2)) for k in range(BEATS))
    ease = lambda values: around(values)
    lean = ease(side_of)
    fore = ease([.052, .020, .0, .0, -.052, -.020, 0, 0])
    bounce = abs(math.sin(math.pi * b))
    pose.hips = V((.021 * lean, .010 - fore, .553 + .008 * bounce))
    pose.spine(rot(Y, -8 * lean) @ rot(Z, 9 * lean), rot(Y, -2 * lean) @ rot(Z, 3 * lean) @ rot(X, 2), rot(Y, 4.5 * lean) @ rot(Z, -8 * lean) @ rot(X, 4), rot(Y, 2 * lean) @ rot(X, 2),
               rot(Y, -5 * lean) @ rot(Z, -3 * lean) @ rot(X, 1 + 3 * bounce))
    pose.turn["pack"] = pose.turn["chest"] @ rot(Y, -3 * ease(side_of[-1:] + side_of[:-1])) @ rot(X, 2 * bounce)
    for side, s in SIDES.items():
        heel = 26 * max(0, -s * lean) * (1 if ups[side] == 0 else .8)
        pose.leg(side, spots[side], heel, 0 if ups[side] < .004 else heel * .4, yaw=8, out=.004, lift=ups[side])
        k = lean * s
        pose.grab(side, (.178 + .012 * k, -.140 - .050 * k, .728 + .022 * bounce - .008 * k), (.80, .35, -.55), (-.35, -.90, .25), (-.88, .30, -.30))
    return pose


TAKE_OFF, LANDING, STRAIGHT = 10, 33, 58


def jump(t):
    """Child's jump: down, arms thrown up, knees drawn up, and a soft landing. As with the father, the game moves the height."""
    f, pose, rest, end = t * STRAIGHT, Pose(), idle(0), STRAIGHT
    at = lambda *keys: keyed(f, keys)
    lean = at((0, 2), (6, 27), (TAKE_OFF, 2), (15, 5), (22, 12), (28, 8), (LANDING, 11), (39, 27), (50, 5), (end, 2))
    look = at((0, -1), (6, 3), (TAKE_OFF, -11), (21, 1), (LANDING, 6), (40, 9), (51, -3), (end, -1))
    pose.spine(rot(X, lean * .7), rot(X, lean * .9), rot(X, lean * 1.1), rot(X, lean * .5), rot(X, look))
    pose.turn.update(padre.mixed(rest, pose, smooth(0, 5, f) * (1 - smooth(46, end, f))))
    pose.turn.update({"bunch.l": pose.turn["head"], "bunch.r": pose.turn["head"], "rope": pose.turn["hips"], "skirt_f": pose.turn["hips"], "skirt_b": pose.turn["hips"]})
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, at((0, 0), (6, 4), (TAKE_OFF + 1, -6), (17, 4), (29, 8), (34, 3), (40, -8), (47, 3), (53, -1), (end, 0)))
    pose.hips = V((at((0, rest.hips.x), (6, 0), (42, 0), (end, rest.hips.x)), at((0, .008), (6, .064), (TAKE_OFF, -.006), (21, .022), (LANDING, .024), (39, .064), (50, .012), (end, .008)),
                   at((0, rest.hips.z), (6, .440), (TAKE_OFF, .594), (15, .586), (22, .566), (LANDING, .556), (39, .420), (49, .566), (54, .579), (end, rest.hips.z))))
    air = 0 if not TAKE_OFF < f < LANDING else (.5 - .5 * math.cos(math.tau * ((f - TAKE_OFF) / (LANDING - TAKE_OFF)) ** .88)) ** .9
    pitch = at((0, 0), (6, 0), (TAKE_OFF, 48), (15, 42), (22, 22), (28, 13), (LANDING, 12), (36, 0), (end, 0))
    toes = at((0, 0), (7, 0), (TAKE_OFF, 4), (15, 32), (23, 15), (LANDING, 0), (end, 0))
    for side, home, out, yaw, tuck in (("r", 0, .006, 9, .165), ("l", .035, .012, 12, .190)):
        pose.leg(side, home + .035 * air, pitch, toes, yaw=yaw, out=out, lift=tuck * air)
    # From the strap and the pinwheel down beside the skirt, up in the air, open for the landing, and home.
    low = at((0, 0), (6, 1), (TAKE_OFF, .25), (14, 0), (LANDING, 0), (40, .75), (48, .3), (end, 0))
    high = at((0, 0), (6, 0), (TAKE_OFF, .62), (16, 1), (25, .88), (LANDING, .55), (40, .05), (47, 0), (end, 0))
    blend = lambda home_, down, raised: V(home_) + (V(down) - V(home_)) * low + (V(raised) - V(home_)) * high
    pose.grab("l", blend(STRAP["wrist"], (.222, -.066, .640), (.312, -.118, .972)), blend(STRAP["pole"], (.70, .60, -.30), (.75, .30, -.60)),
              blend(STRAP["fingers"], (-.30, -.80, .10), (.50, -.25, .82)), blend(STRAP["palm"], (-.60, .30, -.55), (-.45, -.70, .20)), shrug=6 * high)
    pose.grab("r", blend((.150, -.165, .735), (.226, -.112, .640), (.262, -.152, .974)), blend((.60, .35, -.70), (.70, .55, -.35), (.65, .30, -.65)),
              blend((-.55, -.80, .15), (-.35, -.90, .10), (.20, -.85, .55)), (-.72, .62, .10), shrug=6 * high)
    return pose


CLIPS = {
    "idle": (240, idle), "walk": (36, walk), "run": (30, run), "crouch_idle": (300, crouch_idle), "wave": (120, wave_hand), "talk": (180, talk),
    "jump_rope": (36, jump_rope), "dance": (160, dance), "jump": (STRAIGHT, jump),
}
ONCE = ("jump",)
STEP = {"idle": 6, "crouch_idle": 3, "wave": 2, "talk": 4}


def lifted(name, frame):
    """Metres that the game holds her above the pose: in a jump, what gravity makes of its flight."""
    if name != "jump" or not TAKE_OFF < frame < LANDING:
        return 0
    return 7 * (frame - TAKE_OFF) * (LANDING - frame) / FPS ** 2


def billow(heights, loop):
    """Degrees that the skirt opens: it floats when she drops and falls shut after she has landed."""
    count, x, v, kept = len(heights), 0.0, 0.0, []
    at = lambda k: heights[k % count] if loop else heights[min(count - 1, max(0, k))]
    for n in range(count * (4 if loop else 1)):
        k = n % count
        speed, push = (at(k + 1) - at(k - 1)) * FPS / 2, (at(k + 1) - 2 * at(k) + at(k - 1)) * FPS ** 2
        goal = 9 * min(1, max(-1, -push / 9.8)) + 6 * min(1.5, max(0, -speed))
        for _ in range(4):
            v += ((goal - x) * 210 - v * 17) / (FPS * 4)
            x += v / (FPS * 4)
        kept.append(min(15, max(-1, x)))
    return kept[-count:]


def swing(places, turns, count, loop, wind):
    """Let the bunches lag behind the head: a damped spring on each tip, played until it repeats."""
    rate, out = 1 / FPS, {}
    for side, s in SIDES.items():
        name = f"bunch.{side}"
        rest = V((.070 * s, .006, -.130))
        tips = [places[name][n] + turns[n] @ rest for n in range(count)]
        x, v, kept = V((0, 0, 0)), V((0, 0, 0)), []
        for n in range(count * (4 if loop else 1)):
            k = n % count
            before, after = (tips[(k - 1) % count], tips[(k + 1) % count]) if loop else (tips[max(0, k - 1)], tips[min(count - 1, k + 1)])
            pull = (after - tips[k] * 2 + before) / (rate * rate)
            pull = pull if pull.length < 60 else pull.normalized() * 60
            for _ in range(4):
                v += (-x * 190 - v * 8.5 - pull * .85 + V((0, wind, 0))) * (rate / 4)
                x += v * (rate / 4)
            x = x if x.length < .095 else x.normalized() * .095
            kept.append(x.copy())
        out[name] = [(rest.rotation_difference(turns[k].transposed() @ (turns[k] @ rest + kept[len(kept) - count + k]))).to_matrix() for k in range(count)]
    return out


def animate(rig, clips=None, once=(), step=None, lag=True):
    """One NLA track per clip, keyed often enough that no foot slips between keys."""
    clips, step = clips or CLIPS, step or STEP
    bones, parent = padre.BONES, padre.PARENT
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    rig.animation_data_create()
    bpy.context.scene.render.fps = FPS
    for name, (frames, make) in clips.items():
        action = bpy.data.actions.new(name)
        rig.animation_data.action = action
        loop = name not in once
        poses = [make((n % frames) / frames) for n in range(frames)]
        extra = {}
        if lag:
            up = [V((0, 0, lifted(name, n))) for n in range(frames)]
            for q, open_ in zip(poses, billow([(q.hips + h).z for q, h in zip(poses, up)], loop)):
                q.drape()
                q.turn["skirt_f"] = q.turn["skirt_f"] @ rot(X, -open_)
                q.turn["skirt_b"] = q.turn["skirt_b"] @ rot(X, open_)
            places = {b: [q.place(b) + h for q, h in zip(poses, up)] for b in ("bunch.l", "bunch.r")}
            extra = swing(places, [q.turn["head"] for q in poses], frames, loop, .9 * SPEEDS.get(name, 0) ** 2)
        last, worst = {}, max(q.short for q in poses)
        gap = step.get(name, 1)
        for frame in range(0, frames + 1, gap):
            pose = poses[frame % frames]
            turn = {b: pose.turn[b] @ extra[b][frame % frames] if b in extra else pose.turn[b] for b in bones}
            world = {b: Matrix.Translation(pose.place(b)) @ turn[b].to_4x4() @ rest[b].to_3x3().to_4x4() for b in bones}
            for bone in bones:
                up = parent[bone]
                local = rest[bone].inverted() @ world[bone] if not up else (rest[up].inverted() @ rest[bone]).inverted() @ world[up].inverted() @ world[bone]
                q = local.to_quaternion()
                if bone in last and last[bone].dot(q) < 0:
                    q.negate()
                last[bone] = q
                target = rig.pose.bones[bone]
                target.rotation_quaternion = q
                target.keyframe_insert("rotation_quaternion", frame=frame)
                if not up:
                    target.location = local.translation
                    target.keyframe_insert("location", frame=frame)
        track = rig.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, action)
        track.mute = True
        print("CLIP", name, frames, "frames, leg short by", round(worst * 1000, 1), "mm")
    rig.animation_data.action = None


def export(name, rig, objects, animations=True):
    if animations:
        for track in rig.animation_data.nla_tracks:
            track.mute = False
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [rig, *objects]:
        obj.hide_viewport = obj.hide_render = False
        obj.select_set(True)
    path = os.path.join(kit.MODELS, f"{name}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_yup=True, export_animations=animations, export_animation_mode="NLA_TRACKS",
                              export_force_sampling=True, export_optimize_animation_size=True, export_skins=True, export_def_bones=False, export_extras=True)
    return path


# -- pictures ---------------------------------------------------------------------------
VIEWS = {
    "front": ((.75, -2.45, 1.05), (0, 0, .62), 50), "back": ((-.9, 2.4, 1.25), (0, 0, .62), 50), "side": ((2.6, 0, .80), (0, 0, .62), 50), "other": ((-2.6, 0, .80), (0, 0, .62), 50),
    "face": ((.16, -.95, 1.12), (0, 0, 1.07), 62), "half": ((.62, -.78, 1.14), (0, 0, 1.06), 62), "profile": ((1.0, 0, 1.10), (0, 0, 1.06), 62), "nape": ((-.35, .95, 1.25), (0, 0, 1.04), 62),
    "met": ((.35, -2.0, 1.62), (0, 0, .92), 50), "low": ((.30, -1.05, .62), (0, -.02, .42), 45), "legs": ((1.1, -.9, .55), (0, 0, .32), 50),
    "straight": ((0, -2.5, .85), (0, 0, .62), 50),
}
LOOKS = {"smile": ("cara_neutral", "cara_sonrisa"), "talk": ("cara_neutral", "cara_habla"), "blink": ("ojos_abiertos", "ojos_cerrados"), "rope": ("ringlete", "cuerda"), "bare": ("ringlete", None)}


def wear(objects, options):
    """Show the default face and hands, changed by the options."""
    off = {"ojos_cerrados", "cara_sonrisa", "cara_habla", "cuerda"}
    for option in options:
        gone, shown = LOOKS[option]
        off.add(gone)
        off.discard(shown)
    if "ringlete" in off:
        off.add("ringlete_aspas")
    for name, obj in objects.items():
        obj.hide_render = name in off


def look(folder, shots):
    rig, objects = build()
    animate(rig, once=ONCE)
    print("STATS", {n: kit.stats([o])[0] for n, o in objects.items()}, kit.stats(list(objects.values())))
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    for shot in shots:
        clip, frame, rest = shot.split(":")
        view, *options = rest.split("+")
        wear(objects, options)
        padre.show(rig, clip, int(frame))
        kit.shoot(os.path.join(folder, f"lucia_{clip}_{frame}_{rest}.png"), *VIEWS[view], samples=24, size=(480, 560))


# -- the delivered file -----------------------------------------------------------------------
def bring(name):
    """Import a delivered file; returns its objects by the names they have in it."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, f"{name}.glb"))
    return {o.name.split(".0")[0]: o for o in bpy.data.objects if o not in before}


def freeze(rig, action, frame):
    """Hold one moment of a clip, so that every copy can show its own."""
    for track in list(rig.animation_data.nla_tracks) if rig.animation_data else ():
        rig.animation_data.nla_tracks.remove(track)
    if not rig.animation_data:
        rig.animation_data_create()
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(int(action.frame_range[0]) + frame)
    kept = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis = kept[bone.name]


def clip_of(rig, name):
    return next(t.strips[0].action for t in rig.animation_data.nla_tracks if t.name == name)


def stand(rig, x, y, turn):
    rig.location, rig.rotation_mode, rig.rotation_euler = (x, y, 0), "XYZ", (0, 0, math.radians(turn))


def tile(path, size, pieces):
    """Lay pictures side by side on one sheet: (file, left, top)."""
    import numpy as np
    sheet = np.ones((size[1], size[0], 4), dtype="f4")
    for file, left, top in pieces:
        image = bpy.data.images.load(file)
        w, h = image.size
        data = np.empty(w * h * 4, dtype="f4")
        image.pixels.foreach_get(data)
        sheet[size[1] - top - h:size[1] - top, left:left + w] = data.reshape(h, w, 4)
        bpy.data.images.remove(image)
    out = bpy.data.images.new("sheet", *size, alpha=False)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw, out.file_format = path, "PNG"
    out.save()


def preview(samples=96, path=None):
    """Seven moments of the delivered file and, below, her four faces."""
    bpy.context.scene.render.fps = FPS
    for clip, frame, x, y, turn, options in (("walk", 6, -2.10, .0, 150, ()), ("wave", 8, -1.42, -.10, 8, ("smile",)), ("crouch_idle", 0, -.70, -.15, 6, ("bare",)), ("idle", 30, .0, -.15, 0, ("smile",)),
                                             ("jump_rope", 0, .78, .0, -8, ("smile", "rope")), ("dance", 12, 1.48, -.05, -14, ("smile", "bare")), ("run", 15, 2.16, .05, -62, ("smile",))):
        kin = bring("lucia")
        wear(kin, options)
        freeze(kin["lucia"], clip_of(kin["lucia"], clip), frame)
        stand(kin["lucia"], x, y, turn)
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    with tempfile.TemporaryDirectory() as folder:
        file = lambda name: os.path.join(folder, name + ".png")
        kit.shoot(file("all"), (0, -7.7, 1.55), (.02, 0, .66), 51, (1920, 680), samples)
        for obj in list(bpy.data.objects):
            if obj.type in ("MESH", "ARMATURE") and obj.name != "stage_ground":
                bpy.data.objects.remove(obj, do_unlink=True)
        kin = bring("lucia")
        freeze(kin["lucia"], clip_of(kin["lucia"], "idle"), 0)
        pieces = [(file("all"), 0, 0)]
        for n, (options, eye) in enumerate(((("bare",), (.10, -1.0, 1.10)), (("smile", "bare"), (.42, -.92, 1.12)), (("talk", "bare"), (-.42, -.92, 1.12)), (("smile", "blink", "bare"), (.02, -1.0, 1.08)))):
            wear(kin, options)
            kit.shoot(file(str(n)), eye, (0, 0, 1.075), 72, (480, 400), samples)
            pieces.append((file(str(n)), 480 * n, 680))
        tile(path or os.path.join(kit.PREVIEWS, "lucia.png"), (1920, 1080), pieces)


if __name__ == "__main__":
    kit.reset()
    become()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2:])
    elif wanted[:1] == ["preview"]:
        preview(*map(int, wanted[1:2]), *wanted[2:3])
    else:
        rig, objects = build()
        animate(rig, once=ONCE)
        print("STATS", {n: kit.stats([o])[0] for n, o in objects.items()}, kit.stats(list(objects.values())))
        padre.show(rig, "idle", 0)
        wear(objects, ())
        kit.save_blend("lucia")
        path = export("lucia", rig, list(objects.values()))
        print("EXPORT", path, os.path.getsize(path))
