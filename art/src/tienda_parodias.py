"""Things from doña Rosa's shop whose names remind one of others, the mother's flip-flop
and the waist bag one starts the game with.

Same rules as objetos.py: one object per item, origin at the centre of its base, real size
with slightly thick shapes, labels turned to -Y. `chancla` lies like the knife, toes
towards -X, but its origin is where the hand holds it, at the heel, on the floor.
All names, letters and drawings are our own.

Run: Blender --background --factory-startup --python tienda_parodias.py [-- look DIR MODE ITEM... | -- preview]
"""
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
import lucia
from callejero import TONES, line, shape
from kit import GLASS, Part, frame, text
from objetos import UP, disc, flat, front, rect, rod, round_text, settle, turn, wrap

V = Vector


# -- drinks -------------------------------------------------------------------
def ball_mark(p, m, r, lift=.0010):
    """The brand's lottery ball: it says 13, so one knows how it will go."""
    flat(p, m, disc(0, 0, r, 12), "neon_y", lift)
    flat(p, m, disc(0, 0, r * .66, 10), "paint", lift + .0006)
    text(p, "13", r * .86, m, "ink", 1.7, 1.3, lift=lift + .0012)


def cerveza_lotter():
    """Brown beer bottle, full and capped."""
    p = Part()
    n, r = 12, .032
    p.lathe([(.027, 0), (r, .006), (r, .122), (.028, .142), (.0140, .176), (.0125, .214), (.0150, .216), (.0150, .222)], n, (0, 0, 0), "wood",
            colors=["wood_dk", "wood", "wood", "wood_lt", "wood", "wood", "wood_dk"], caps=(True, True))
    p.lathe([(.0165, .220), (.0170, .228), (.0140, .232)], 9, (0, 0, 0), "neon_y", colors=["amber", "neon_y"])
    k = r * math.cos(math.pi / n)
    wrap(p, k, .030, .104, -6, 6, n, "bus_red")
    for z in (.030, .100):
        wrap(p, k, z, z + .004, -6, 6, n, "neon_y", .0020)
    wrap(p, k, .038, .064, -6, 6, n, "paint", .0018)
    round_text(p, "LOTTER", .0142, r, .0510, "bus_red_dk", 2.0, 1.4, .0030)
    ball_mark(p, front(-k - .0012, .0835), .0135)
    wrap(p, .0146 * math.cos(math.pi / n), .180, .196, -6, 6, n, "paint", .0006)
    return p


def cerveza_seis():
    """Six of them in their cardboard carrier."""
    p = Part()
    w, d, h, step, t = .212, .144, .118, .068, .004
    for i in range(3):
        for j in (-1, 1):
            # Only what shows above the cardboard.
            p.lathe([(.030, .100), (.030, .122), (.026, .142), (.0140, .176), (.0125, .216)], 8, ((i - 1) * step, j * .034, 0), "wood", colors=["wood", "wood_lt", "wood", "wood"], caps=(False, False))
            p.lathe([(.0165, .214), (.0165, .226), (.0130, .230)], 7, ((i - 1) * step, j * .034, 0), "neon_y", colors=["amber", "neon_y"])
    a, b = w / 2, d / 2
    # Tray with a dark inside, lower at the ends.
    p.box((w, d, h * .88), (0, 0, h * .44), "bus_red", .003)
    flat(p, Matrix.Translation((0, 0, h * .88)), rect(0, 0, w - .010, d - .010), "ink", .0006)
    for s in (-1, 1):
        p.box((w, t, h), (0, s * (b - t / 2 + .0006), h / 2), "bus_red", 0)
    # Handle in the middle, with its hole.
    top = .268
    outline = [(-a + .004, h * .8), (a - .004, h * .8), (a - .004, .150), (.058, .214), (.052, top), (-.052, top), (-.058, .214), (-a + .004, .150)]
    hole = [(-.034, .236), (.034, .236), (.034, .252), (-.034, .252)]
    for s in (-1, 1):
        m = front(s * .0025) if s < 0 else frame((0, .0025, 0), (-1, 0, 0), UP)
        flat(p, m, outline, "bus_red", 0)
        flat(p, m, hole, "ink", .0006)
    p.box((.104, .005, .003), (0, 0, top), "bus_red_dk", 0)
    m = front(-b - .0006, 0)
    flat(p, m, rect(0, .010, w, .010), "neon_y", .0006)
    flat(p, m, rect(0, h - .005, w, .010), "neon_y", .0006)
    flat(p, m, rect(.022, .060, .150, .052), "paint", .0008)
    text(p, "LOTTER", .0262, m @ Matrix.Translation((.024, .060, 0)), "bus_red_dk", 2.0, 1.3, lift=.0016)
    ball_mark(p, m @ Matrix.Translation((-.077, .060, 0)), .026, .0022)
    q = frame((0, b + .0006, 0), (-1, 0, 0), UP)
    flat(p, q, rect(0, .060, .150, .052), "paint", .0006)
    text(p, "LOTTER", .0270, q @ Matrix.Translation((0, .060, 0)), "bus_red_dk", 2.0, 1.3, lift=.0012)
    for s in (-1, 1):
        q = frame((s * a, 0, 0), (0, s, 0), UP)
        text(p, "X6", .046, q @ Matrix.Translation((0, .056, 0)), "neon_y", 2.0, 1.6, lift=.0010)
    return p


def donkey(p, m, k=1.0):
    """Head of a small donkey who has had his malt and is pleased with himself."""
    at = lambda pts, s=1: [(s * u * k, v * k) for u, v in pts]
    for s in (-1, 1):
        shape(p, m, at([(.0020, .0070), (.0075, .0055), (.0115, .0190), (.0080, .0215), (.0030, .0150)], s), "wood_lt", .0008)
        shape(p, m, at([(.0042, .0085), (.0068, .0080), (.0094, .0180), (.0078, .0192), (.0048, .0145)], s), "flower_pink", .0014)
    shape(p, m, at([(-.0080, .0060), (-.0050, .0105), (.0050, .0105), (.0080, .0060), (.0062, -.0070), (-.0062, -.0070)]), "wood_lt", .0018)
    shape(p, m, at([(-.0030, .0095), (.0034, .0095), (.0016, .0170), (-.0006, .0125), (-.0030, .0155)]), "wood_dk", .0024)
    shape(p, m, at([(-.0074, -.0050), (-.0050, -.0015), (.0050, -.0015), (.0074, -.0050), (.0066, -.0125), (.0030, -.0150), (-.0030, -.0150), (-.0066, -.0125)]), "paint", .0024)
    for s in (-1, 1):
        shape(p, m, at([(.0018, .0030), (.0058, .0030), (.0058, .0058), (.0038, .0070), (.0018, .0058)], s), "paint", .0024)
        shape(p, m, at([(.0026, .0030), (.0046, .0030), (.0046, .0054), (.0026, .0054)], s), "ink", .0030)
        shape(p, m, at([(.0022, -.0060), (.0040, -.0055), (.0036, -.0032), (.0022, -.0036)], s), "wood_dk", .0030)
    line(p, m, at([(-.0036, -.0096), (-.0012, -.0114), (.0016, -.0112), (.0042, -.0086)]), .0010 * k, "wood_dk", .0030)


def malta():
    """Small stubby bottle of malt drink."""
    p = Part()
    n, r = 12, .031
    p.lathe([(.027, 0), (r, .005), (r, .104), (.026, .122), (.0145, .140), (.0130, .160), (.0155, .162), (.0155, .167)], n, (0, 0, 0), "wood_dk",
            colors=["wool_dk", "wood_dk", "wood_dk", "wood", "wood_dk", "wood_dk", "wool_dk"])
    p.lathe([(.0170, .165), (.0175, .173), (.0145, .177)], 9, (0, 0, 0), "bus_red", colors=["bus_red_dk", "bus_red"])
    k = r * math.cos(math.pi / n)
    wrap(p, k, .012, .100, -6, 6, n, "yellow")
    wrap(p, k, .012, .046, -6, 6, n, "bus_red", .0018)
    round_text(p, "BURRITO", .0108, r, .0372, "paint", 1.9, 1.3, .0030)
    round_text(p, "MALTA", .0128, r, .0215, "neon_y", 1.9, 1.5, .0030)
    donkey(p, front(-k - .0012, .0695), 1.25)
    return p


# -- cake ---------------------------------------------------------------------
def ponque():
    """Chocolate-covered cake in its wrapper, crimped at both ends."""
    p = Part()
    a, b, h = .066, .034, .046
    # Cross-section with a front that leans back, so that one reads it from above.
    ring = lambda x, k, c=0.0: [(x, y * k, h * .5 + (z - h * .5) * k) for y, z in ((-b, .004), (-b + .004, 0), (b - .004, 0), (b, .004), (b * .74, h - .004), (b * .62, h), (-b * .42, h), (-b * .56, h - .005))]
    flatted = lambda x, z=.5: [(x, y * .98, h * .40 + (q - h * .5) * .10) for y, q in ((-b, .004), (-b + .004, 0), (b - .004, 0), (b, .004), (b * .74, h - .004), (b * .62, h), (-b * .42, h), (-b * .56, h - .005))]
    tones = ["wood_dk", "neon_o", "neon_o", "neon_o", "wood_dk"]
    p.loft([flatted(-a - .020), flatted(-a - .008), ring(-a + .004, .94), ring(a - .004, .94), flatted(a + .008), flatted(a + .020)], "neon_o", colors=lambda i, j: tones[i])
    # Teeth of the crimped edge.
    for s in (-1, 1):
        for i in range(5):
            y = -b * .78 + b * .39 * i
            flat(p, frame((s * (a + .020), y, h * .40), (s, 0, 0), (0, s, 0)), [(0, -.0058), (.0045, 0), (0, .0058)], "wood_dk", .0010)
    k = .94
    y0, z0, y1, z1 = -b * k, h * .5 + (.004 - h * .5) * k, -b * .56 * k, h * .5 + (h * .5 - .005) * k
    slope = V((0, y1 - y0, z1 - z0))
    m = frame((0, (y0 + y1) / 2, (z0 + z1) / 2), (1, 0, 0), slope.normalized())
    flat(p, m, [(-.061, -.0125), (.058, -.0125), (.061, .0125), (-.058, .0125)], "wood_dk", .0008)
    text(p, "CHOCOTRAMO", .0137, m, "paint", 1.9, 1.2, lift=.0016)
    # On top, the slice one is promised.
    m = frame((0, b * .10 * k, h * .5 + h * .5 * k), (1, 0, 0), (0, 1, 0))
    flat(p, m, rect(0, 0, .072, .026), "paint", .0008)
    shape(p, m, [(-.030, -.0095), (.024, -.0095), (.030, -.0040), (.030, .0095), (-.024, .0095), (-.030, .0040)], "wood_dk", .0014)
    shape(p, m, rect(-.0030, -.0020, .044, .0105), "yellow_lt", .0020)
    for u, v in ((-.016, -.001), (-.004, -.004), (.009, .000)):
        shape(p, m, disc(u, v, .0016, 5), "arepa_dk", .0026)
    return p


# -- the mother's weapon --------------------------------------------------------
GRIP = .092                              # from the middle of the sole to the hand


def chancla():
    """One worn flip-flop: a daisy, a strap mended with a safety pin, and years of practice."""
    p = Part()
    half = ((-.128, .012), (-.120, .030), (-.098, .044), (-.066, .049), (-.030, .045), (.010, .036), (.050, .033), (.090, .034), (.114, .027), (.126, .012))
    outline = [(x, -y) for x, y in half] + [(x, y) for x, y in reversed(half)]
    # Toes curl up; the heel has been walked flat.
    bend = lambda x: max(0.0, -x - .055) ** 2 * 3.4
    thick = lambda x: 1.0 - .30 * max(0.0, min(1.0, (x - .02) / .08))
    ring = lambda k, z: [(x * k, y * k, bend(x) + z * thick(x)) for x, y in outline]
    p.loft([ring(.965, 0), ring(1, .004), ring(1, .010), ring(1, .0135), ring(1, .0185), ring(.975, .0210)], "bus_blue", caps=(True, False), colors=lambda i, j: ("bus_blue_dk", "bus_blue", "paint", "bus_blue", "bus_blue")[i])
    # Footbed in strips, because it bends.
    top = lambda x, y, lift=0.0: V((x, y, bend(x / .975) + .0210 * thick(x / .975) + lift))
    pairs = [(x * .975, y * .975) for x, y in half]
    for (x0, a), (x1, b) in zip(pairs, pairs[1:]):
        p.face([top(x0, -a), top(x1, -b), top(x1, b), top(x0, a)], "paint")

    def stain(points, color, lift):
        p.face([top(x, y, lift) for x, y in points], color)

    # Where the foot has been: five toes, the ball and the heel.
    for x, y, r in ((-.103, -.020, .0095), (-.1085, -.002, .0070), (-.1050, .0120, .0062), (-.0980, .0235, .0056), (-.0880, .0325, .0050)):
        stain(disc(x, y, r, 7), "steel", .0010)
    stain([(-.082, -.028), (-.060, -.036), (-.040, -.030), (-.036, .010), (-.046, .032), (-.066, .036), (-.080, .022)], "bus_grey", .0010)
    stain([(x * .024 + .088, y * .021) for x, y in disc(0, 0, 1, 10)], "steel", .0010)
    stain([(x * .014 + .092, y * .012) for x, y in disc(0, 0, 1, 8)], "steel_dk", .0016)
    # The strap: from between the toes up and over to both sides.
    post = V((-.080, -.008, 0))
    post.z = top(post.x, post.y).z
    knot = post + V((.006, 0, .026))
    rod(p, [post - V((0, 0, .002)), knot], .0042, "bus_blue", 6)
    profile = [(-.0085, -.0022), (.0085, -.0022), (.0070, .0026), (-.0070, .0026)]
    for s in (-1, 1):
        foot = top(.030, s * .0370)
        path = [knot + V((-.004, 0, .001)), V((-.052, s * .016, .052)), V((-.018, s * .032, .050)), V((.012, s * .0385, .036)), foot - V((0, 0, .004))]
        p.sweep(profile, path, "bus_blue", up=(0, 0, 1), scale=[.60, .90, 1.05, 1.0, .85])
    # The mend: silver tape round one side and the pin that really holds it.
    p.sweep([(-.0105, -.0040), (.0105, -.0040), (.0092, .0044), (-.0092, .0044)], [(-.030, -.0275, .0514), (-.011, -.0340, .0474)], "steel", up=(0, 0, 1))
    pin = [(-.0290, -.0420, .0440), (-.0060, -.0455, .0390), (-.0040, -.0440, .0440), (-.0060, -.0435, .0480), (-.0270, -.0395, .0535)]
    rod(p, pin, .0012, "chrome", 4)
    p.box((.0070, .0040, .0110), (-.0290, -.0405, .0490), "yellow", .0010, turn=Matrix.Rotation(.18, 3, "Y"))
    # Daisy on the knot.
    m = Matrix.Translation(knot + V((-.002, 0, .0055))) @ turn(-24, "Y")
    daisy = Part()
    for i in range(6):
        q = turn(60 * i)
        petal = [(.004, -.0030), (.014, -.0058), (.0185, 0), (.014, .0058), (.004, .0030)]
        daisy.face([q @ V((u, v, .0010 + u * .16)) for u, v in petal], "neon_p")
        daisy.face([q @ V((u, v, .0004 + u * .16)) for u, v in reversed(petal)], "neon_p")
    daisy.lathe([(.0062, 0), (.0040, .0045)], 7, (0, 0, 0), "neon_y", caps=(False, True))
    p.add(daisy, m)
    return p


# -- the waist bag ----------------------------------------------------------------
def canguro():
    """Waist bag of the nineties, dropped on the floor with its belt undone."""
    p = Part()
    body = Part()
    face = [(-.112, .064), (.112, .064), (.128, .046), (.124, .006), (.092, -.044), (.044, -.064), (-.044, -.064), (-.092, -.044), (-.124, .006), (-.128, .046)]
    # In its own space: u to the right, v up the bag, n out of the belly.
    m = Matrix()
    ring = lambda k, n, s=0.0: [(u * k, v * k + s, n) for u, v in face]
    body.loft([ring(.94, 0), ring(1, .012), ring(1, .030), ring(.90, .056), ring(.74, .066)], "teal", colors=lambda i, j: ("violet_dk", "violet_dk", "teal", "teal")[i])
    # Zip along the top edge.
    body.box((.206, .012, .006), (0, .0570, .0465), "ink", 0, turn=Matrix.Rotation(.72, 3, "X"))
    body.box((.200, .005, .008), (0, .0575, .0470), "neon_y", 0, turn=Matrix.Rotation(.72, 3, "X"))
    body.box((.010, .026, .004), (.084, .0480, .0560), "neon_p", .001, turn=Matrix.Rotation(.45, 3, "X"))
    # Front pocket.
    pocket = [(-.076, .022), (.076, .022), (.080, .008), (.062, -.030), (.034, -.044), (-.034, -.044), (-.062, -.030), (-.080, .008)]
    low = lambda k, n: [(u * k, v * k - .002, n) for u, v in pocket]
    body.loft([low(1.02, .056), low(1, .076), low(.88, .084)], "violet", colors=lambda i, j: "violet", caps=(False, True))
    body.box((.140, .008, .005), (0, .0160, .0835), "neon_y", 0, turn=Matrix.Rotation(.35, 3, "X"))
    body.box((.008, .020, .004), (-.056, .0070, .0880), "neon_o", .001)
    # What the decade was like: a zigzag, a triangle, a ring and some confetti.
    line(body, m, [(-.052, -.020), (-.036, -.006), (-.022, -.022), (-.008, -.006), (.006, -.022)], .0060, "neon_p", .0848)
    shape(body, m, [(.018, -.024), (.046, -.018), (.026, -.002)], "neon_y", .0848)
    shape(body, m, disc(.050, -.002, .0070, 9), "neon_o", .0848)
    shape(body, m, disc(.050, -.002, .0036, 7), "violet", .0854)
    skin = BVHTree.FromBMesh(body.bm)
    for u, v, a, c in ((-.098, .030, 20, "neon_p"), (-.084, .040, -40, "neon_y"), (.094, .034, 60, "neon_p"), (.104, .014, 10, "neon_y"), (-.100, .008, 70, "neon_o")):
        spot, normal, _, _ = skin.ray_cast(V((u, v, .2)), V((0, 0, -1)))
        across = V((0, 1, 0)).cross(normal).normalized()
        flat(body, frame(spot, across, normal.cross(across)) @ turn(a), rect(0, 0, .014, .0050), c, .0010)
    # Wings that carry the belt.
    for s in (-1, 1):
        ringw = lambda u, v, t: [(s * u, .046 - v, .004), (s * u, .046, .004), (s * u, .046, .004 + t), (s * u, .046 - v, .004 + t)]
        body.loft([ringw(.112, .066, .014), ringw(.150, .048, .009), ringw(.176, .032, .006)], "violet_dk")
    # It lies on its back, a little propped up on its own padding.
    lean = Matrix.Translation((0, 0, .032)) @ turn(24, "X")
    p.add(body, lean)
    back = [lean @ V((u * .90, v * .90, .002)) for u, v in face]
    p.loft([back, [V((q.x * .98, q.y * .98 + (.006 if q.y > 0 else 0), 0)) for q in back]], "violet_dk", caps=(False, True))
    # The belt: both ends come round to the front, one with each half of the buckle.
    band = [(-.014, -.0014), (.014, -.0014), (.014, .0014), (-.014, .0014)]
    ends = {}
    for s, path in ((1, [(.172, .026, .042), (.212, .028, .026), (.252, .010, .006), (.262, -.040, .0030), (.230, -.088, .0030), (.170, -.112, .0030), (.112, -.112, .0030)]),
                    (-1, [(-.172, .026, .042), (-.214, .030, .024), (-.254, .008, .006), (-.258, -.046, .0030), (-.218, -.086, .0030), (-.158, -.098, .0030), (-.096, -.122, .0030)])):
        p.sweep(band, path, "ink", up=(0, 0, 1))
        a, b = V(path[-2]), V(path[-1])
        ends[s] = frame(b, (b - a).normalized(), V((0, 0, 1)).cross((b - a).normalized()))
        # Slider half way.
        c, d = V(path[4]), V(path[5])
        p.add(slider(), frame((c + d) / 2, (d - c).normalized(), V((0, 0, 1)).cross((d - c).normalized())))
    # Socket and prongs.
    q = Part()
    q.box((.034, .036, .010), (.013, 0, .004), "neon_p", .003)
    q.box((.004, .024, .006), (.0300, 0, .004), "ink", 0)
    p.add(q, ends[1])
    q = Part()
    q.box((.014, .036, .009), (.005, 0, .0035), "neon_p", .002)
    for y in (-.012, 0, .012):
        q.box((.024, .006 if y else .008, .005), (.022, y, .0035), "neon_p", 0)
    p.add(q, ends[-1])
    return p


def slider():
    q = Part()
    q.box((.010, .036, .006), (0, 0, .0020), "neon_p", 0)
    return q


# -- file -----------------------------------------------------------------------
NAMES = ("cerveza_lotter", "cerveza_seis", "malta", "ponque", "chancla", "canguro")


def build():
    objects, x = [], 0.0
    for name in NAMES:
        part = globals()[name]()
        shift = settle(part)
        if name == "chancla":
            kit.bmesh.ops.translate(part.bm, vec=V((-GRIP, 0, 0)) - V((shift.x, shift.y, 0)), verts=part.bm.verts[:])
        obj = part.finish(name)
        low, high = min(c[0] for c in obj.bound_box), max(c[0] for c in obj.bound_box)
        obj.location = (x - low, 0, 0)
        x += high - low + .10
        objects.append(obj)
    for obj in objects:
        obj.location.x -= (x - .10) / 2
    return objects


# -- pictures ---------------------------------------------------------------------
def imported(name="tienda_parodias"):
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, name + ".glb"))
    bpy.context.view_layer.update()


def look(folder, mode, wanted):
    imported()
    kit.stage(sun_turn=(48, 0, 38))
    bpy.data.objects["sun"].data.energy = 4.4
    items = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "stage_ground"]
    for name in wanted or NAMES:
        o = bpy.data.objects[name]
        for other in items:
            other.hide_render = other is not o
        corners = [o.matrix_world @ V(c) for c in o.bound_box]
        middle, size = sum(corners, V()) / 8, max(o.dimensions)
        way = {"close": V((-.55, -1.25, .85)), "back": V((.7, 1.2, .8)), "top": V((-.1, -.5, 1.4))}[mode]
        path = os.path.join(folder, f"{mode}_{name}.png")
        kit.shoot(path, middle + way.normalized() * size * 2.0, middle, 45, (620, 520), 32)
        print("LOOK", path)


SHEET = {  # x, y, turn
    "arroz": (-.54, .20, 4), "cafe": (-.33, .20, 3), "leche_polvo": (-.13, .19, 0), "agua": (.06, .19, 0), "cerveza_seis": (.29, .20, -4), "cerveza_lotter": (.49, .18, 0), "malta": (.61, .17, 0),
    "chocolate": (-.50, -.08, 5), "frijoles": (-.27, -.08, 0), "atun": (-.10, -.09, 0), "ponque": (.13, -.09, 4), "chancla": (-.24, -.33, 12), "canguro": (.34, -.29, -5),
}


def preview():
    """Two pictures on one sheet: what one picks up, and what hangs and stands in the shop."""
    with tempfile.TemporaryDirectory() as folder:
        for name in ("objetos", "colombianos", "tienda_parodias"):
            imported(name)
        for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name not in SHEET]:
            bpy.data.objects.remove(o)
        for name, (x, y, spin) in SHEET.items():
            o = bpy.data.objects[name]
            o.parent, o.rotation_mode = None, "XYZ"
            o.location, o.rotation_euler = (x, y, 0), (0, 0, math.radians(spin))
        kit.stage(sun_turn=(44, 0, 32))
        bpy.data.objects["sun"].data.energy = 4.2
        kit.shoot(os.path.join(folder, "a.png"), (0, -1.80, 1.20), (0, -.075, .040), 47, (1920, 1060), 128)
        kit.reset()
        imported("tienda")
        for o in [o for o in bpy.data.objects if o.name not in ("nevera_tienda", "nevera_surtido", "exhibidor_mecato")]:
            bpy.data.objects.remove(o)
        bpy.data.objects["nevera_tienda"].location = (-1.6, 0, 0)
        bpy.data.objects["exhibidor_mecato"].location = (1.6, .02, 0)
        kit.stage(sun_turn=(58, 0, 16))
        bpy.data.objects["sun"].data.energy = 4.4
        kit.shoot(os.path.join(folder, "b.png"), (-1.6, -2.9, 1.00), (-1.6, 0, .78), 70, (960, 1160), 96)
        kit.shoot(os.path.join(folder, "c.png"), (1.6, -2.9, 1.00), (1.6, 0, .78), 70, (960, 1160), 96)
        import numpy as np
        rows = []
        for name in "abc":
            image = bpy.data.images.load(os.path.join(folder, name + ".png"))
            pixels = np.empty(len(image.pixels), dtype=np.float32)
            image.pixels.foreach_get(pixels)
            rows.append(pixels.reshape(image.size[1], image.size[0], 4).copy())
        sheet = np.concatenate([np.concatenate(rows[1:], axis=1), rows[0]], axis=0)
        out = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
        out.pixels.foreach_set(sheet.ravel())
        out.filepath_raw, out.file_format = os.path.join(kit.PREVIEWS, "tienda_parodias.png"), "PNG"
        out.save()
        print("PREVIEW", out.filepath_raw)


if __name__ == "__main__":
    kit.reset()
    lucia.mix(TONES)
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2], wanted[3:])
    elif wanted[:1] == ["preview"]:
        preview()
    else:
        lucia.colours()
        objects = build()
        print("STATS", kit.stats(objects))
        for obj in objects:
            tris, size, low = kit.stats([obj])
            print("STATS %-16s %5d  %s  %s" % (obj.name, tris, size, low))
        kit.save_blend("tienda_parodias")
        path = kit.export("tienda_parodias", objects)
        print("EXPORT", path, os.path.getsize(path))
