"""Lucia's mother, about forty, as she is at home on Day 23: on the father's bones, like the neighbours.

Lucia has her face: the middle parting, the round cheeks, the small nose and the big dark
eyes; the skin of the girl lies between hers and the father's. A hand-knitted jersey with an
Andean band, sweatpants with a mended knee, wool socks and slippers, the hair twisted up in
a claw clip and a dishcloth on the shoulder: three weeks without leaving the flat.

Run: Blender --background --factory-startup --python madre.py [-- look DIR SHOT... | -- family PATH]
A SHOT is madre:clip:frame:view, see vecinos.py. Without words it writes madre.glb.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit
import lucia
import oficios
import padre
import vecinos
import zombie_ruana as base
from kit import Part
from lucia import hand, oval, patch, stroke
from padre import SIDES, Z, joint, smooth
from vecinos import Face, Person, Trunk, cut, shoes, trousers

V = Vector
TONES = {
    "madre": "DDA878", "madre_dk": "C28D61", "madre_ring": "B98468", "madre_lip": "B5604F", "madre_hair": "33241E", "madre_hair_lt": "4E372C", "madre_grey": "7A6C64",
    "frambuesa": "C5394F", "frambuesa_dk": "9C2A3E", "cruda": "F0E4C8", "turquesa": "2BA39B", "turquesa_dk": "1F7D77", "mostaza": "E3A32B", "petroleo": "2F6078", "petroleo_dk": "24495C",
}


BEGIN = vecinos.begin
# Colours of the neighbours that she does not wear give their place to hers.
GONE = ("cocoa", "cocoa_dk", "copper", "copper_dk", "chestnut", "chestnut_lt", "ash", "ash_lt", "olive", "olive_dk", "navy", "navy_dk", "navy_lt", "magenta", "magenta_dk", "teal", "teal_dk", "violet")


def begin(tones=None, gone=GONE):
    own = iter((tones or TONES).items())
    vecinos.TONES = dict((next(own, pair) if pair[0] in gone else pair) for pair in vecinos.TONES.items())
    BEGIN()


# -- things that others wear too -------------------------------------------------------------
def between(table, z):
    """Half width, half depth and belly of an outline at any height."""
    for a, b in zip(table, table[1:]):
        if z <= b[0]:
            k = max(0, (z - a[0]) / (b[0] - a[0]))
            return tuple(a[n] + (b[n] - a[n]) * k for n in range(1, 4))
    return tuple(table[-1][1:])


def turtleneck(t, color, dark, size=1.0):
    rows = [base.section((0, .000, z), (0, -.10, 1), (0, -1, 0), w * size, d * size, 10) for z, w, d in ((1.398, .092, .090), (1.414, .096, .094), (1.452, .088, .088), (1.466, .078, .079), (1.464, .066, .068), (1.440, .064, .066))]
    t.part.loft(rows, color, caps=(False, False), colors=lambda i, j: dark if i >= 3 or i == 0 else None)


def pushed(side, color, dark, skin, k=1.0, band=None, scale=1.0):
    """A knitted sleeve pushed up to the elbow, and the bare arm that comes out of it."""
    p, s = Part(), SIDES[side]
    a, b, c = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
    rng = random.Random(31 + s)
    fold = lambda f: [1 + rng.uniform(-f, f) for _ in range(8)]
    rows = [(-.10, .022, .034), (-.045, .047, .060), (.06, .066, .072), (.20, .069, .073), (.30, .067, .071), (.34, .067, .071), (.42, .066, .070), (.46, .066, .070), (.66, .062, .066, fold(.03)), (.88, .062, .068, fold(.03)),
            (1.00, .068, .074, fold(.04)), (1.10, .061, .068, fold(.03)), (1.18, .068, .073, fold(.04)), (1.27, .060, .065), (1.36, .063, .066), (1.38, .060, .063), (1.38, .044, .046)]
    base.limb(p, (a, b, c), (0, 1, 0), [(r[0], r[1] * k, r[2] * k, *r[3:]) for r in rows], color, sides=8, caps=(True, True),
              colors=lambda i, j: dark if i in (10, 13, 14, 15) else band[(i + j) % 2 if i == 5 else 0] if band and i in (4, 5, 6) else None)
    shade = vecinos.shade(skin)
    base.limb(p, (a, b, c), (0, 1, 0), [(t, w * k, d * k) for t, w, d in ((1.24, .043, .046), (1.50, .038, .041), (1.76, .032, .033), (2.02, .031, .027))], skin, sides=8, colors=lambda i, j: shade if j in (4, 7) and i == 0 else None)
    d, palm = lucia.rest_hand(side)
    hand(p, c, d, palm, s, scale, (24, 38, 30), (6, 16, 20), skin, shade)
    return p


def sock(side, color, stripe, k=1.0):
    """A thick wool sock pulled over the hem of the trousers."""
    p = Part()
    joints = [joint(f"{n}.{side}") for n in ("thigh", "shin", "foot")]
    rows = [(1.56, .058, .064), (1.56, .068, .076), (1.62, .069, .077), (1.66, .064, .072), (1.70, .064, .071), (1.76, .062, .069), (1.82, .058, .065), (1.90, .050, .057), (2.02, .044, .052)]
    base.limb(p, joints, (0, -1, 0), [(t, w * k, d * k) for t, w, d in rows], color, sides=8, caps=(True, True), colors=lambda i, j: stripe if i in (3, 5) else None)
    return p


def slipper(side, color, dark, sole, sock_):
    """Felt slipper, open behind, over a wool sock."""
    p = Part()
    turn = Matrix.Rotation(math.radians(5 * SIDES[side]), 3, "Z")
    place = lambda x, y, z: joint(f"foot.{side}") + turn @ V((x, y, z - padre.ANKLE))
    ring = lambda y, w, high, top, low=.022: [place(-w, y, low), place(w, y, low), place(w * 1.03, y, low + (high - low) * .5), place(w * top, y, high), place(-w * top, y, high), place(-w * 1.03, y, low + (high - low) * .5)]
    p.loft([ring(.088, .026, .062, .8), ring(.070, .038, .098, .8), ring(.030, .042, .118, .8), ring(-.020, .042, .104, .76), ring(-.070, .044, .078, .7), ring(-.110, .040, .060, .66)], sock_)
    p.loft([ring(-.006, .054, .100, .72), ring(-.012, .057, .108, .74), ring(-.050, .058, .098, .70), ring(-.100, .058, .080, .66), ring(-.150, .052, .066, .62), ring(-.184, .036, .050, .6)], color, colors=lambda i, j: dark if i == 0 else None)
    p.loft([[place(-w, y, .026), place(w, y, .026), place(w, y, z), place(-w, y, z)] for y, w, z in
            ((.100, .036, .004), (padre.HEEL, .050, 0), (.020, .053, 0), (-.040, .055, 0), (-padre.BALL + .008, .061, 0), (-.140, .060, 0), (-.176, .048, .004), (-.198, .030, .012))], sole)
    return p


def parted(f, hair, light, skin, edge=(.219, .210, .180, .138, .108, .076, .068), puff=1.065, top=1.09, lift=.016, seed=5, grey=None):
    """Hair combed from a middle parting, as on Lucia. Returns a tree of it, to lay things on."""
    f.crop(hair, light, edge, puff, top, lift, jag=.0, seed=seed, share=.20)
    f.part.bm.normal_update()
    tree = BVHTree.FromBMesh(f.part.bm)
    line = []
    middle = V((0, .004, .150))
    for a in range(20, 121, 8):
        way = V((0, -math.cos(math.radians(a)), math.sin(math.radians(a))))
        near = [tree.ray_cast(middle + V((x, 0, 0)) + way * .4, -way)[0] for x in (-.004, 0, .004)]
        line.append(V((0, 0, 0)) + max((q for q in near if q), key=lambda q: (q - middle).length))
        line[-1].x = 0
    f.part.sweep([(-.0030, -.004), (.0030, -.004), (.0030, .0022), (-.0030, .0022)], line, skin, up=(0, -.6, 1))
    for s in (1, -1):
        # Two broad locks from the parting over each temple, tucked behind the ear.
        for path, w in ((((.007, 66), (.034, 56), (.064, 40), (.086, 14), (.090, -10)), .016), (((.010, 84), (.050, 72), (.078, 50), (.092, 22)), .014)):
            rings = []
            for (x, a), k in zip(path, (.55, 1, 1, .8, .35)):
                way = V((x * s, -math.cos(math.radians(a)) * .085, math.sin(math.radians(a)) * .110)).normalized()
                q = tree.ray_cast(middle + way * .4, -way)[0] or middle + way * .1
                rings.append((q, way, k))
            out = []
            for n, (q, way, k) in enumerate(rings):
                d = (rings[min(n + 1, len(rings) - 1)][0] - rings[max(n - 1, 0)][0]).normalized()
                side = d.cross(way).normalized()
                out.append([q + side * w * k - way * .006, q + side * w * k * .7 + way * .003, q + way * .0062, q - side * w * k * .7 + way * .003, q - side * w * k - way * .006])
            f.part.loft(out, hair, colors=lambda i, j, s=s: grey if grey and s > 0 and j == 2 and w < .015 else light if j == 1 else None)
    return tree


def strand(f, points, sizes, color, light=None):
    """A loose lock of hair along a path: flat, and thin at its end."""
    pts = [V(q) for q in points]
    rings = []
    for i, (q, r) in enumerate(zip(pts, sizes)):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        rings.append(base.section(q, d, (q.x, q.y, 0), r, r * .55, 5))
    f.part.loft(rings, color, colors=lambda i, j: light if light and j == 1 else None)


def clawed(f, hair, light, clip, clip_dk):
    """The hair twisted up behind the head and held by a claw clip, its ends falling over it."""
    path = [(.004, .092, .070), (0, .118, .098), (-.004, .132, .140), (0, .130, .186), (.002, .108, .226), (.002, .084, .246)]
    size = ((.018, .014), (.034, .022), (.044, .030), (.042, .030), (.034, .024), (.018, .012))
    pts = [V(q) for q in path]
    rings = []
    for i, (q, (w, d)) in enumerate(zip(pts, size)):
        way = (pts[min(i + 1, 5)] - pts[max(i - 1, 0)]).normalized()
        rings.append(base.section(q, way, (0, 1, .2), w, d, 8, twist=16 * i))
    f.part.loft(rings, hair, colors=lambda i, j: light if (i + j) % 4 == 0 else None)
    for spots, w in ((((.006, .080, .262), (.016, .112, .274), (.030, .146, .258), (.040, .164, .222), (.044, .170, .190)), .023), (((-.008, .082, .260), (-.020, .114, .268), (-.034, .142, .250), (-.046, .158, .216)), .021),
                     (((.000, .086, .264), (-.002, .122, .272), (-.006, .156, .252), (-.010, .176, .218)), .018)):
        n = len(spots)
        strand(f, spots, [w * k for k in ((.7, 1, 1, .8, .16) if n == 5 else (.7, 1, .9, .16))], hair, light)
    # Two combs that bite the twist from both sides, and the spring on top of them.
    for s in (1, -1):
        rows = []
        for t in (-1, -.6, -.2, .2, .6, 1):
            y = .158 + .012 * (1 - t * t)
            z = .164 + .034 * t
            rows.append([V((.004 * s, y + .010, z)), V((.026 * s, y + .006, z)), V((.044 * s, y - .020, z * 1.0)), V((.040 * s, y - .024, z)), V((.022 * s, y, z)), V((.004 * s, y + .003, z))])
        f.part.loft(rows, clip, colors=lambda i, j: clip_dk if i % 2 and j == 1 else None)
        for t in (-.8, -.3, .3, .8):
            z = .164 + .034 * t
            f.part.box((.016, .020, .005), (.045 * s, .130, z), clip_dk, .0015, turn=Matrix.Rotation(math.radians(-28 * s), 3, "Z"))
    f.part.box((.014, .012, .050), (0, .178, .164), clip_dk, .003)


def madre():
    who = Person("madre", .935)
    f = Face("madre", width=1.0, jaw=.905, cheek=.075, tall=.955)
    f.nose(.74, .62, -.003, .66)
    f.eyes(1.42, lid=.22, smile=.26, lash=.9, iris="iris")
    f.brows("madre_hair", .56, .0050, .75, .20)
    # Closed and level: she is tired, not sad. Barely a tilt at the corners.
    f.smile(.0034, "madre_lip", .0265, 1.30, .0570)
    for s in (1, -1):
        # What three weeks of bad nights leave under the eyes.
        stroke(f.part, f.tree, [(s * x, z, h) for x, z, h in ((.026, .1235, .0009), (.036, .1185, .0019), (.047, .1185, .0019), (.058, .1235, .0008))], "madre_ring", .0004, .0007)
        stroke(f.part, f.tree, [(s * a, b, .0010 * h) for a, b, h in ((.0265, .0920, .5), (.0315, .0830, 1.1), (.0350, .0720, .5))], "madre_dk", .0002, .0006)
    f.ears("yellow")
    parted(f, "madre_hair", "madre_hair_lt", "madre_dk", grey="madre_grey")
    clawed(f, "madre_hair", "madre_hair_lt", "turquesa", "turquesa_dk")
    # What has come loose from the clip: one lock at each side, and never the same.
    strand(f, ((.074, -.074, .172), (.092, -.074, .138), (.095, -.070, .100), (.086, -.074, .062), (.080, -.078, .040)), (.009, .0095, .0080, .0062, .0012), "madre_hair", "madre_hair_lt")
    strand(f, ((-.076, -.070, .168), (-.094, -.066, .132), (-.094, -.062, .096), (-.089, -.064, .074)), (.008, .0085, .0060, .0010), "madre_hair", "madre_hair_lt")
    strand(f, ((.028, .092, .070), (.034, .094, .044), (.026, .090, .020)), (.008, .007, .0012), "madre_hair")
    strand(f, ((-.036, .088, .072), (-.044, .086, .046), (-.040, .080, .026)), (.007, .006, .0012), "madre_hair")
    who.head(f)

    # A jersey from Boyaca, a size too large: raw wool figures across the chest.
    outline = cut(.965, 1.00, bust=.030, hem=.780, waist=.015)
    zs = (.800, .812, .846, .866, .930, 1.020, 1.110, 1.150, 1.164, 1.186, 1.208, 1.222, 1.262, 1.310, 1.366, 1.404, 1.432)
    ease = lambda z: .010 * smooth(1.40, 1.25, z) + .006 * math.exp(-((z - .87) / .03) ** 2)
    table = []
    for z in zs:
        w, d, front = between(outline, z)
        pull = -.012 if z < .84 else 0
        table.append((z, w + ease(z) + pull, d + ease(z) + pull, front))

    def knit(i, j):
        if i <= 1:
            return "frambuesa_dk"
        if i in (7, 10):
            return "cruda"
        if i == 8:
            return "cruda" if j % 2 else "turquesa"
        if i == 9:
            return "turquesa" if j % 2 else "cruda"
        return None
    t = Trunk(table, "frambuesa", knit, "frambuesa_dk")
    turtleneck(t, "frambuesa", "frambuesa_dk", .92)
    who.wear(t.part, padre.skin_torso)
    # The dishcloth, over her left shoulder.
    p = Part()
    spots = [t.front(.108, z, .012)[0] for z in (1.115, 1.180, 1.250, 1.320)] + [t.over(.110, y, .014) for y in (-.066, -.020, .030, .074)] + [t.back(.106, z, .013)[0] for z in (1.320, 1.240, 1.170)]
    rows = []
    for n, q in enumerate(spots):
        k = .040 + .010 * abs(n - 5) / 5 + .004 * (n % 2)
        out = V((0, -.007, 0)) if n < 4 else V((0, 0, .007)) if n < 8 else V((0, .007, 0))
        rows.append([q + V((-k, 0, 0)) - out * .6, q + V((-k * .35, 0, 0)) + out * (1.5 if n % 2 else .9), q + V((k * .35, 0, 0)) + out * (.9 if n % 2 else 1.5), q + V((k, 0, 0)) - out * .6, q - out])
    p.loft(rows, "white", colors=lambda i, j: "zocalo_red" if i in (0, 9) or i in (2, 7) and j < 3 else "white_dk" if j == 1 else None)
    who.wear(p, padre.skin_torso)
    for side in SIDES:
        who.wear(pushed(side, "frambuesa", "frambuesa_dk", "madre", .93, ("cruda", "turquesa"), 1.0), padre.skin_arm(side))
    # Her watch, and a hair tie that is always there.
    for side, color, at, wide in (("l", "ink", 1.800, .0125), ("r", "mostaza", 1.835, .0055)):
        p = Part()
        joints = [joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand")]
        span = wide / (joints[2] - joints[1]).length
        base.limb(p, joints, (0, 1, 0), [(at - span, .029, .030), (at - span, .0335, .0350), (at + span, .0330, .0340), (at + span, .028, .029)], color, sides=8)
        if side == "l":
            d, palm = lucia.rest_hand(side)
            q = joints[1].lerp(joints[2], at - 1)
            back = -(palm - d * palm.dot(d)).normalized()
            p.prism([(.013 * math.cos(math.tau * (k + .5) / 8), .013 * math.sin(math.tau * (k + .5) / 8)) for k in range(8)], .008, kit.frame(q + back * .032, d.cross(back), d), "yellow")
            p.prism([(.010 * math.cos(math.tau * (k + .5) / 8), .010 * math.sin(math.tau * (k + .5) / 8)) for k in range(8)], .009, kit.frame(q + back * .032, d.cross(back), d), "white")
        who.wear(p, padre.skin_arm(side))
    # Sweatpants with a knee that she has mended herself, tucked into wool socks.
    who.legs(trousers, "petroleo", "petroleo_dk", None, .94)
    knee, shin, thigh = (joint(f"{n}.r") for n in ("shin", "foot", "thigh"))
    # Over the kneecap and up the thigh, so that it bends with one bone when she sits.
    cloth = trousers("r", "petroleo", "petroleo_dk", None, .94)
    cloth.bm.normal_update()
    leg = BVHTree.FromBMesh(cloth.bm)
    on = lambda x, z, lift: leg.ray_cast(V((x, -1, z)), V((0, 1, 0)))[0] + V((0, -lift, 0))
    p = Part()
    rows = []
    for u, k in ((.006, .86), (.014, 1), (.040, 1), (.066, 1), (.092, 1), (.100, .86)):
        line = [(knee.x + .004 + x * .040 * k, knee.z + u) for x in (-1, -.5, 0, .5, 1)]
        rows.append([on(x, z, .0030) for x, z in line] + [on(x, z, -.006) for x, z in (line[-1], line[0])])
    p.loft(rows, "mostaza")
    for x in (-.026, 0, .026):
        for u in (.012, .094):
            p.box((.004, .004, .013), on(knee.x + .004 + x, knee.z + u, .0042), "cruda")
    who.wear(p, lambda q: padre.along("r", q, ("thigh", "shin"), (.075,)))
    who.legs(sock, "cruda", "turquesa", .94)
    who.shoes(slipper, "mostaza", "petroleo", "iron_lt", "cruda")
    who.pelvis("petroleo")
    return who


def deliver(name, make):
    begin()
    rig, out = make().build()
    print("STATS", name, {n: kit.stats([o])[0] for n, o in out.items()}, kit.stats(list(out.values()))[1:])
    path = lucia.export(name, rig, list(out.values()), animations=False)
    print("EXPORT", path, os.path.getsize(path))


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    vecinos.PEOPLE = {**vecinos.PEOPLE, "madre": madre}
    vecinos.CLIPS, vecinos.STEP = {**vecinos.CLIPS, **oficios.CLIPS}, {**vecinos.STEP, **oficios.STEP}
    if wanted[:1] == ["look"]:
        vecinos.begin = begin
        vecinos.look(wanted[1], wanted[2:])
    elif wanted[:1] == ["family"]:
        oficios.family(wanted[1])
    else:
        deliver("madre", madre)
