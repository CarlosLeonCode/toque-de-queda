"""The father: denim jacket with a wool collar, jeans, worn trainers.

What he carries is apart from him, one skinned mesh each on his own bones, and the
game shows one at a time: carga_canguro from the start, then carga_morral_chico and
carga_morral_grande, which carry the extra `hidden`.

Modelled standing, skinned to a small armature, with five loops whose feet are
solved against the ground: the planted foot travels back at exactly the speed
in SPEEDS, so the game can match playback to movement without sliding. The jump
plays once and stays on the spot, because the game moves the height: the feet
leave the ground at frame TAKE_OFF and are back on it at frame LANDING. `land` is
the jump from there on, for whoever comes down from a jump or from a fall.

Run: Blender --background --factory-startup --python padre.py [-- look DIR SHOT... | -- preview]
A SHOT is clip:frame:view, or clip:frame:view:carga_canguro to see him with a bag; preview pictures the exported GLB.
"""
import json
import math
import os
import random
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Quaternion, Vector

import kit
import zombie_ruana as base
from kit import Part

V = Vector
FPS = 60                    # a run keyed at 30 dips through the ground between keys
SPEEDS = {"walk": 2.0, "run": 4.6, "crouch_walk": 1.1}

# Living skin. The three spare swatches of the shared atlas are used only here.
for swatch, value in (("human", "C48A62"), ("human_dk", "A56F4B"), ("stubble", "8D6650")):
    kit.PALETTE[swatch] = value
    kit.NAMES.append(swatch)

# The waist bag has the colours of the one in tienda_parodias.py, in the place of swatches of the street.
CANGURO = {"teal": "1E9A9A", "violet": "6B4BA6", "violet_dk": "35285F", "neon_y": "F7F02E", "neon_p": "FF5CA8", "neon_o": "FF8420"}
SPARE = ("cobble_a", "cobble_b", "cobble_c", "cobble_d", "joint", "slab_a")

SIDES = {"l": 1, "r": -1}
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
# The sole rolls over its heel edge and over the joint of the toes.
ANKLE, HEEL, BALL, ROLL = .105, .080, .085, .022
JOINTS = {
    "hips": (0, .010, .93), "spine": (0, .005, 1.03), "chest": (0, .000, 1.16), "neck": (0, .010, 1.400), "head": (0, -.005, 1.450),
    "clavicle": (.045, .005, 1.385), "upper_arm": (.180, .005, 1.375), "forearm": (.318, .018, 1.135), "hand": (.418, -.022, .905),
    "thigh": (.092, .005, .90), "shin": (.102, -.010, .50), "foot": (.108, .020, .105), "toes": (.110, -.065, .022), "pack": (0, .115, 1.33),
}
PARENTS = {"spine": "hips", "chest": "spine", "neck": "chest", "head": "neck", "clavicle": "chest", "upper_arm": "clavicle", "forearm": "upper_arm",
           "hand": "forearm", "thigh": "hips", "shin": "thigh", "foot": "shin", "toes": "foot", "pack": "chest"}
TAILS = {"hips": "spine", "spine": "chest", "chest": "neck", "neck": "head", "clavicle": "upper_arm", "upper_arm": "forearm", "forearm": "hand", "thigh": "shin", "shin": "foot", "foot": "toes"}
PAIRED = {"clavicle", "upper_arm", "forearm", "hand", "thigh", "shin", "foot", "toes"}


def joint(name):
    stem, _, side = name.partition(".")
    x, y, z = JOINTS[stem]
    return V((x * SIDES.get(side, 1), y, z))


BONES = [f"{b}.{s}" for b in PAIRED for s in SIDES] + [b for b in JOINTS if b not in PAIRED]
PARENT = {}
for bone in BONES:
    stem, dot, side = bone.partition(".")
    up = PARENTS.get(stem)
    PARENT[bone] = None if not up else f"{up}.{side}" if up in PAIRED else up
BONES.sort(key=lambda b: len([0 for _ in iter(lambda c=[b]: c.__setitem__(0, PARENT[c[0]]) or c[0], None)]))


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# -- model --------------------------------------------------------------------
HEAD = [
    (.000, [(0, -.092), (.022, -.088), (.038, -.066), (.047, -.026), (.045, .012), (.034, .036), (0, .044)]),
    (.026, [(0, -.102), (.027, -.098), (.052, -.074), (.063, -.028), (.060, .018), (.044, .052), (0, .064)]),
    (.052, [(0, -.100), (.029, -.096), (.058, -.075), (.070, -.028), (.068, .022), (.050, .064), (0, .080)]),
    (.078, [(0, -.103), (.031, -.097), (.062, -.075), (.075, -.026), (.073, .026), (.053, .074), (0, .090)]),
    (.108, [(0, -.105), (.032, -.095), (.069, -.074), (.080, -.022), (.078, .032), (.057, .084), (0, .101)]),
    (.146, [(0, -.100), (.025, -.084), (.066, -.068), (.081, -.018), (.083, .038), (.061, .093), (0, .111)]),
    (.176, [(0, -.110), (.030, -.107), (.069, -.084), (.082, -.020), (.084, .038), (.061, .096), (0, .114)]),
    (.214, [(0, -.104), (.030, -.099), (.063, -.077), (.077, -.020), (.079, .036), (.057, .089), (0, .106)]),
    (.250, [(0, -.076), (.024, -.073), (.046, -.056), (.056, -.014), (.057, .026), (.041, .066), (0, .080)]),
]


def full(points, z, k=1.0, dy=0.0):
    right = [V((x * k, y * k + dy, z)) for x, y in points]
    return right + [V((-p.x, p.y, p.z)) for p in right[-2:0:-1]]


def head():
    """Tired face with a few days of beard; chin at the origin, facing -Y."""
    p = Part()

    def tone(i, j):
        j = min(j, 11 - j)                  # 0 is the front, 5 the nape
        if i <= 2 and j <= 3 or i == 3 and j == 3:
            return "stubble"
        if i == 5 and j == 1:
            return "human_dk"               # eye sockets
        return None

    p.loft([full(points, z) for z, points in HEAD], "human", colors=tone)
    # Nose, straight and a little broad.
    p.loft([
        [V((-.011, -.100, .170)), V((.011, -.100, .170)), V((.007, -.114, .170)), V((-.007, -.114, .170))],
        [V((-.015, -.092, .140)), V((.015, -.092, .140)), V((.009, -.127, .138)), V((-.009, -.127, .138))],
        [V((-.023, -.094, .108)), V((.023, -.094, .108)), V((.013, -.139, .110)), V((-.013, -.139, .110))],
        [V((-.020, -.097, .097)), V((.020, -.097, .097)), V((.009, -.126, .096)), V((-.009, -.126, .096))],
    ], "human", colors=lambda i, j: "human_dk" if i == 2 else None)
    # Closed mouth, corners turned down.
    lips = [(-.030, -.0925, .057, .0025), (-.012, -.1055, .061, .0050), (0, -.1075, .0605, .0050), (.012, -.1055, .061, .0050), (.030, -.0925, .057, .0025)]
    p.loft([[V((x, y + .012, z + h)), V((x, y - .003, z + h)), V((x, y - .004, z - h)), V((x, y + .012, z - h))] for x, y, z, h in lips], "clay",
           colors=lambda i, j: "wood" if j == 1 else None)
    # Moustache shadow above the lip.
    p.loft([[V((x, y + .012, z + h)), V((x, y - .002, z + h)), V((x, y - .003, z - h)), V((x, y + .012, z - h))]
            for x, y, z, h in ((-.034, -.0925, .070, .003), (-.015, -.1040, .0755, .006), (0, -.1060, .077, .005), (.015, -.1040, .0755, .006), (.034, -.0925, .070, .003))], "wool")
    for s in (1, -1):
        c = V((.0415 * s, -.0815, .150))
        out = V((.28 * s, -1, 0)).normalized()
        across = V((-out.y, out.x, 0))
        up = V((0, 0, 1))
        ring = lambda w, h, o, n=6: [c + out * o + across * (w * math.cos(math.tau * i / n)) + up * (h * math.sin(math.tau * i / n)) for i in range(n)]
        p.loft([ring(.0170, .0095, -.004), ring(.0150, .0080, .004)], "paper", caps=(False, True))
        iris = ring(.0062, .0070, .0052)
        if (iris[1] - iris[0]).cross(iris[2] - iris[1]).dot(out) < 0:
            iris.reverse()
        p.face(iris, "wood_dk")
        # Tired bags, a heavy upper lid, and brows that drop outwards.
        p.loft([[c + across * (k * .017) + up * (-.0095 + .003 * abs(k)) + out * -.006, c + across * (k * .015) + up * (-.0095 + .003 * abs(k)) + out * .0042,
                 c + across * (k * .014) + up * (-.0165 + .005 * abs(k)) + out * .0030, c + across * (k * .014) + up * (-.0165 + .005 * abs(k)) + out * -.010] for k in (-1, 0, 1)], "human_dk")
        p.loft([[c + across * (k * .021) + up * (.0045 - .002 * k * s) + out * -.004, c + across * (k * .021) + up * (.0040 - .002 * k * s) + out * .0085,
                 c + across * (k * .021) + up * (.0130 - .002 * k * s) + out * .0070, c + across * (k * .021) + up * (.0130 - .002 * k * s) + out * -.004] for k in (-1, 0, 1)], "human_dk")
        brow = []
        for x, z, h, d in ((.012, .1755, .0065, .012), (.032, .1795, .0080, .014), (.050, .1775, .0070, .013), (.066, .1720, .0035, .009)):
            q = V((x * s, -.106 + max(0, x - .02) * .55, z))
            brow.append([q + V((0, .012, h)), q + V((0, -d + .004, h * .8)), q + V((0, -d + .006, -h)), q + V((0, .012, -h))])
        p.loft(brow, "hair")
        ear = [(-.012, -.030), (.010, -.026), (.022, .004), (.017, .026), (-.004, .028), (-.014, .010)]
        at = V((.079 * s, .012, .138))
        p.loft([[at + V((0, y, z)) for y, z in ear], [at + V((.024 * s, y * 1.08 + .010, z * 1.08)) for y, z in ear]], "human", colors=lambda i, j: "human_dk" if j in (2, 3) else None)
    # Short hair cut round the ears, longer on top and pushed to one side.
    rng = random.Random(4)
    streak = lambda i, j: "hair_lt" if rng.random() < .22 else None
    back = []
    for z, source, k in ((.070, 3, 1.03), (.104, 4, 1.07), (.146, 5, 1.10), (.174, 6, 1.09), (.196, 6, 1.10), (.222, 7, 1.12)):
        arc = full(HEAD[source][1], z, k, .003)[3:10]       # ear, round the nape, to the other ear
        for end, near in ((0, 1), (-1, -2)):
            arc[end] = V((arc[end].x * 1.01, arc[end].y - .024, z)) if z > .15 else arc[near].lerp(arc[end], .12)
        back.append([q + V((0, 0, (-.014 if j % 2 else .004) if z < .08 else 0)) for j, q in enumerate(arc)])
    p.loft(back, "hair", closed=False, colors=streak)
    top = []
    for z, source, k, jag in ((.196, 6, 1.09, .010), (.232, 7, 1.15, 0), (.266, 8, 1.26, 0), (.288, 8, .78, 0)):
        ring = full(HEAD[source][1], z, k, .004)
        top.append([V((q.x + (z - .19) * .10, q.y - (.012 if q.y < -.04 else 0), q.z + rng.uniform(-.005, .005) - (jag if j % 2 else 0) + (.012 if q.y < -.03 and jag else 0))) for j, q in enumerate(ring)])
    p.loft(top, "hair", caps=(False, True), colors=streak)
    # Chunky locks break up the outline: swept back from the fringe, fanning out at the crown.
    for x, y, z, dx, dy, dz, w in ((.036, -.050, .262, .020, -.052, .006, .030), (-.014, -.056, .264, .014, -.056, .002, .034), (.022, .004, .280, .030, .046, .016, .034),
                                   (-.028, .010, .278, -.012, .048, .016, .036), (.040, .060, .258, .026, .044, -.006, .032), (-.014, .070, .258, -.004, .050, -.008, .036), (-.052, .044, .250, -.030, .036, -.006, .030)):
        a, d = V((x, y, z)), V((dx, dy, dz))
        side = d.cross(Z).normalized() * w
        rise = side.cross(d).normalized() * w * .62
        p.loft([[a - d * .8 - side * .5, a - d * .8 + side * .5, a - d * .8 + side * .2 + rise * .2, a - d * .8 - side * .2 + rise * .2],
                [a - side - rise * .3, a + side - rise * .3, a + side * .5 + rise, a - side * .5 + rise],
                [a + d - side * .42 - rise * .3, a + d + side * .42 - rise * .3, a + d + side * .24 + rise * .4, a + d - side * .24 + rise * .4]], "hair", colors=lambda i, j: "hair_lt" if i == 1 and j == 2 and x > 0 else None)
    for s in (1, -1):
        # Sideburns going grey in front of the ear.
        burn = []
        for z, y0, y1 in ((.106, -.018, -.006), (.128, -.028, -.004), (.156, -.038, -.002), (.180, -.044, .004)):
            x = .0835 if z > .12 else .0815
            burn.append([V((s * (x - .012), y0, z)), V((s * (x + .001 - (.004 if z > .12 else .002)), y0, z)), V((s * (x + .004), y1, z)), V((s * (x - .012), y1, z))])
        p.loft(burn, "stone_dk", colors=lambda i, j: "hair" if i == 2 else None)
    return p


def snug(start, heading, axis, steps, most, thick, tube):
    """Degrees that each joint of a finger bends until it lies on a tube, given as middle, direction and radius."""
    middle, along, radius = tube
    p, h, bends = V(start), V(heading).normalized(), []
    gap = lambda q: (q - middle - along * (q - middle).dot(along)).length - radius - thick
    for step, limit in zip(steps, most):
        for bend in range(limit, -31, -1):
            way = Matrix.Rotation(math.radians(bend), 3, axis) @ h
            if min(gap(p + way * step * s) for s in (.3, .5, .7, .85, 1)) >= 0:
                break
        h, p = way, p + way * step
        bends.append(bend)
    return bends


# What each hand closes on: radius, and degrees between the fingers and its axis, towards the thumb.
GRIPS = {"l": (.018, 48), "r": (.035, 90)}
HANDLE = .015, 62                          # and the right one on the handle of a weapon, which looks a little ahead
# The palm from inside the cuff to the knuckles: along, half width, how far its back and its inside are from the wrist's axis, how flat its back is.
PALM = [(-.060, .0290, .0250, .0230, .60), (-.016, .0280, .0225, .0200, .60), (.010, .0345, .0225, .0190, .66), (.040, .0430, .0215, .0165, .74), (.068, .0445, .0185, .0155, .84), (.086, .0440, .0125, .0140, .88)]
# Thumb side first: across, half width, length to the bend and from there to the tip, degrees at the knuckle and at the bend.
FINGERS = [(-.0330, .0117, .041, .036, 20, 34), (-.0104, .0121, .046, .038, 23, 38), (.0128, .0118, .043, .036, 27, 42), (.0345, .0107, .035, .030, 31, 46)]


def bar(part, path, pads, widths, depths, color="human", shade=None):
    """A finger or a thumb: a solid bar through its joints, flat below and bevelled on its back. `pads` point out of its inside."""
    rings = []
    for i, p in enumerate(path):
        before = (p - path[i - 1]).normalized() if i else (path[1] - p).normalized()
        after = (path[i + 1] - p).normalized() if i < len(path) - 1 else before
        h = (before + after).normalized()
        across = h.cross(pads[i]).normalized()
        back = h.cross(across).normalized()
        if back.dot(pads[i]) > 0:
            back = -back
        w, t = widths[i], depths[i] / max(.8, math.sqrt((1 + before.dot(after)) / 2))
        rings.append([p + across * (u * w) + back * (v * t) for u, v in ((-1, -.75), (-1, .40), (-.58, 1), (.58, 1), (1, .40), (1, -.75), (.70, -1), (-.70, -1))])
    # The tip closes along a line and not with one flat face, so that its corners are the same in every pose.
    h = (path[-1] - path[-2]).normalized() * depths[-1] * .3
    rings.append([(rings[-1][m] + rings[-1][n]) / 2 + h for m, n in ((0, 1), (0, 1), (2, 7), (3, 6), (4, 5), (4, 5), (3, 6), (2, 7))])
    part.loft(rings, color, caps=(False, False), colors=(lambda i, j: shade if j in (0, 4) and i < len(path) - 1 else None) if shade else None)


def hand(part, wrist, direction, palm, sign, closed=False, forearm=None, grip=None, curl=1.0):
    """A solid palm that begins inside the cuff, four full fingers side by side and a short thumb, a little
    curled. Closed, it has the same corners in other places, round a torch on the left and round something
    7 cm wide on the right. Returns the middle, axis and radius of that. `forearm` is where the arm heads, if the wrist is bent."""
    d = V(direction).normalized()
    side = d.cross(V(palm)).normalized()
    palm = side.cross(d).normalized()
    side *= sign
    at = lambda along, across, depth: V(wrist) + d * along + side * across + palm * depth
    turn = d.rotation_difference(V(forearm).normalized()) if forearm else Quaternion()

    rings = []
    for along, w, b, f, flat in PALM:
        ring = [at(along, u * w, v) for u, v in ((-1, -.35 * b), (-flat, -b), (flat, -b), (1, -.35 * b), (1, .40 * f), (.72, f), (-.72, f), (-1, .40 * f))]
        rings.append([V(wrist) + Quaternion().slerp(turn, smooth(.012, -.030, along) if along > -.030 else 1) @ (q - V(wrist)) for q in ring])
    part.loft(rings, "human", caps=(False, True))

    radius, slant = grip or GRIPS["l" if sign > 0 else "r"]
    tube = at(.0672, 0, .0162) + palm * radius, d * math.cos(math.radians(slant)) - side * math.sin(math.radians(slant)), radius
    hinge, last = d.cross(palm).normalized(), None
    for across, w, near, far, knuckle, bend in FINGERS:
        t, start = w * .92, at(.082 - abs(across) * .14, across, -.0062)
        knuckle, bend = knuckle * curl, bend * curl
        if closed:
            # Neighbours stay side by side, though a slanted torch would let each bend much more than the one before.
            knuckle, bend = snug(start, d, hinge, (near, far), (78 if last is None else min(78, last + 13), 100), t, tube)
            last = knuckle
        first = Matrix.Rotation(math.radians(knuckle), 3, hinge) @ d
        second = Matrix.Rotation(math.radians(bend), 3, hinge) @ first
        middle, tip = start + first * near, start + first * near + second * far
        path = [start - d * .014, start, middle, tip - second * .007, tip]
        pads = [hinge.cross(d), hinge.cross((d + first).normalized()), hinge.cross((first + second).normalized()), hinge.cross(second), hinge.cross(second)]
        bar(part, path, pads, (w * .98, w, w, w * .94, w * .66), (t, t, t, t * .94, t * .62), shade="human_dk")

    # The thumb stands beside the palm, or goes round the other side: along the top of the torch, or against the fingers.
    middle, along, _ = tube
    base, k = at(.022, -.022, .002), .0132
    off = lambda q: (q - middle) - along * (q - middle).dot(along)
    still = [base, at(.050, -.047, .016), at(.079, -.053, .032)]
    pad = (side * .55 + palm * .6 + d * .1).normalized()
    if not closed:
        joints, pads = still, [pad] * 3
    else:
        down, over = -palm, along.cross(palm).normalized()
        over = over if over.dot(d) < 0 else -over
        joints = [base]
        for (ahead, angle), length in zip(((.000, 84), (.034, 140)) if slant < 75 else ((.036, 78), (.030, 132)), (.040, .033)):
            a = math.radians(angle)
            q = middle + along * ahead + (down * math.cos(a) + over * math.sin(a)) * (radius + k * .92)
            for _ in range(20):
                q = joints[-1] + (q - joints[-1]).normalized() * length
                gap = radius + k * .92 - off(q).length
                q += off(q).normalized() * max(0, gap)
            joints.append(q)
        # It turns no more about its own length than it has to, or it would look thin half way.
        pads = [pad] + [(b - a).rotation_difference(q - p) @ pad for a, b, p, q in zip(still, still[1:], joints, joints[1:])]
        pads[1] = (pads[1] + pads[2]).normalized()
    end = (joints[2] - joints[1]).normalized()
    path = [joints[0], joints[1], joints[2] - end * .008, joints[2]]
    bar(part, path, [pads[0], pads[1], pads[2], pads[2]], (k * 1.25, k * 1.06, k, k * .68), (k * 1.15, k * .96, k * .90, k * .58))
    return tube


JACKET = [(.780, .204, .162), (.824, .206, .164), (.842, .197, .155), (.930, .186, .142), (1.020, .172, .126), (1.120, .172, .123), (1.220, .185, .128),
          (1.310, .194, .124), (1.366, .187, .111), (1.404, .152, .098), (1.432, .096, .084)]      # height, half width, half depth


def torso():
    """Jacket with placket, pockets, cuffs and a sheepskin collar."""
    p, CUT = Part(), JACKET
    front = lambda z: -.004 - next(d0 + (d1 - d0) * (z - z0) / (z1 - z0) for (z0, _, d0), (z1, _, d1) in zip(CUT, CUT[1:]) if z0 <= z <= z1)
    shell = p.loft([base.section((0, .004, z), (0, 0, 1), (0, -1, 0), w, d, 12) for z, w, d in CUT], "blue_wood_lt", caps=(False, True),
                   colors=lambda i, j: "blue_wood" if i in (0, 7) else None)
    p.bm.normal_update()
    p.paint([f for f in shell if f.is_valid and f.calc_center_median().z > 1.41], "wall_white")

    def panel(x, z):
        """Point on the facet beside the placket, and its heading in degrees."""
        w, d = next((w0 + (w1 - w0) * k, d0 + (d1 - d0) * k) for (z0, w0, d0), (z1, w1, d1) in zip(CUT, CUT[1:]) if z0 <= z <= z1 for k in ((z - z0) / (z1 - z0),))
        (xa, ya), (xb, yb) = (((math.cos(a) * w), .004 - math.sin(a) * d) for a in (math.radians(75), math.radians(45)))
        return V((x, ya + (yb - ya) * (x - xa) / (xb - xa), z)), math.degrees(math.atan2(yb - ya, xb - xa))
    # The hem turns in, so nothing shows through from below.
    p.loft([base.section((0, .004, .780), (0, 0, 1), (0, -1, 0), .204, .162, 12), base.section((0, .004, .800), (0, 0, 1), (0, -1, 0), .186, .146, 12), base.section((0, .004, .900), (0, 0, 1), (0, -1, 0), .160, .118, 12)],
           "blue_wood_dk", caps=(False, True))
    # T-shirt in the open neck and the placket with its buttons.
    p.loft([[V((-w, front(z) - .002, z)), V((0, front(z) - .008, z)), V((w, front(z) - .002, z)), V((w, front(z) + .02, z)), V((-w, front(z) + .02, z))]
            for z, w in ((1.265, .004), (1.330, .030), (1.390, .056), (1.431, .070))], "wall_white")
    p.loft([[V((-.017, front(z) + .010, z)), V((-.017, front(z) - .006, z)), V((.017, front(z) - .006, z)), V((.017, front(z) + .010, z))]
            for z in (.782, .824, .842, .930, 1.020, 1.120, 1.220, 1.268)], "blue_wood")
    for z in (.803, .895, .985, 1.075, 1.165, 1.250):
        p.box((.012, .008, .012), (.0, front(z) - .008, z), "chrome", .002)
    for s in (1, -1):
        def sew(size, x, z, color, chamfer, slant=0):
            at, heading = panel(x, z)
            p.box(size, (at.x * s, at.y, z), color, chamfer, turn=Matrix.Rotation(math.radians(heading * s), 3, "Z") @ Matrix.Rotation(math.radians(slant * s), 3, "Y"))

        sew((.072, .016, .084), .084, 1.200, "blue_wood_lt", .005)
        sew((.080, .024, .030), .084, 1.240, "blue_wood", .004)
        sew((.012, .012, .012), .084, 1.236, "chrome", .002)
        sew((.020, .014, .110), .100, .925, "blue_wood", .003, -16)
    # Collar: thick wool, lying open over the shoulders.
    path = [V((x, y, z)) for x, y, z in ((-.030, -.130, 1.300), (-.060, -.116, 1.362), (-.084, -.064, 1.414), (-.082, .012, 1.438), (-.050, .064, 1.450), (0, .080, 1.454),
                                         (.050, .064, 1.450), (.082, .012, 1.438), (.084, -.064, 1.414), (.060, -.116, 1.362), (.030, -.130, 1.300))]
    rings = []
    for i, q in enumerate(path):
        away = V((q.x, q.y - .0, 0)).normalized()
        k = .55 if i in (0, 10) else 1
        rings.append([q + away * a * k + V((0, 0, h * k)) for a, h in ((-.020, -.018), (-.018, .022), (.004, .034), (.034, .012), (.040, -.018), (.012, -.028))])
    p.loft(rings, "wool_lt", colors=lambda i, j: "canvas" if j in (1, 2) else None)
    return p


def neck():
    p = Part()
    rings = [((0, .010, 1.385), .060, .062), ((0, .004, 1.425), .057, .059), ((0, -.004, 1.465), .056, .061), ((0, -.008, 1.510), .057, .065)]
    p.loft([base.section(c, (0, -.12, 1), (0, -1, 0), w, d, 8) for c, w, d in rings], "human", colors=lambda i, j: "human_dk" if j % 3 == 0 else None)
    return p


def arm(side, closed=False, grip=None):
    p = Part()
    s = SIDES[side]
    a, b, c = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
    rng = random.Random(9 + s)
    fold = lambda k: [1 + rng.uniform(-k, k) for _ in range(8)]
    sleeve = [(-.10, .022, .034), (-.045, .047, .060), (.06, .068, .075), (.17, .074, .078), (.195, .071, .075), (.36, .069, .072, fold(.03)), (.62, .063, .066, fold(.04)), (.84, .060, .064, fold(.03)), (.95, .060, .066),
              (1.05, .060, .066), (1.16, .058, .062, fold(.03)), (1.42, .056, .059, fold(.04)), (1.70, .052, .055, fold(.04)), (1.72, .059, .061), (1.88, .057, .059), (1.88, .044, .046)]
    base.limb(p, (a, b, c), (0, 1, 0), sleeve, "blue_wood_lt", sides=8, caps=(True, True), colors=lambda i, j: "blue_wood" if i >= 12 else ("blue_wood_dk" if i == 3 else None))
    hand(p, c, c - b, (-.92 * s, .18, -.30), s, closed, grip=grip)
    return p


def pelvis():
    p = Part()
    rings = [(.770, .060, .074), (.800, .118, .098), (.860, .134, .104), (.930, .122, .100), (.985, .110, .092)]
    p.loft([base.section((0, .006, z), (0, 0, 1), (0, -1, 0), w, d, 12) for z, w, d in rings], "wool_blue")
    return p


def leg(side):
    p = Part()
    a, b, c = (joint(f"{n}.{side}") for n in ("thigh", "shin", "foot"))
    rng = random.Random(20 + SIDES[side])
    fold = lambda k: [1 + rng.uniform(-k, k) for _ in range(8)]
    stations = [(-.10, .034, .040), (-.03, .054, .062), (.12, .062, .076), (.34, .081, .097), (.58, .078, .088, fold(.03)), (.84, .067, .076, fold(.02)), (.94, .066, .077),
                (1.05, .065, .075), (1.17, .062, .070, fold(.02)), (1.45, .062, .069, fold(.03)), (1.72, .060, .066, fold(.03)), (1.80, .068, .074, fold(.04)), (1.93, .064, .070, fold(.04)), (1.93, .044, .048)]
    base.limb(p, (a, b, c), (0, -1, 0), stations, "wool_blue", sides=8, caps=(True, True),
              colors=lambda i, j: "trouser_dk" if i in (11, 12) else ("trouser_lt" if i in (5, 6) and j in (1, 2) else None))
    return p


def shoe(side):
    """Worn trainer: dusty upper, toe cap, red heel and a thick pale sole."""
    p = Part()
    turn = Matrix.Rotation(math.radians(5 * SIDES[side]), 3, "Z")
    place = lambda x, y, z: joint(f"foot.{side}") + turn @ V((x, y, z - ANKLE))

    def ring(y, w, high, top):
        return [place(-w, y, .026), place(w, y, .026), place(w * 1.03, y, .026 + (high - .026) * .5), place(w * top, y, high), place(-w * top, y, high), place(-w * 1.03, y, .026 + (high - .026) * .5)]

    upper = [ring(.086, .034, .092, .74), ring(.062, .045, .122, .76), ring(.030, .047, .126, .76), ring(-.005, .048, .122, .74), ring(-.045, .050, .104, .66),
             ring(-.085, .055, .080, .62), ring(-.128, .056, .067, .62), ring(-.166, .049, .056, .6), ring(-.186, .034, .044, .6)]
    p.loft(upper, "stone", colors=lambda i, j: "zocalo_red" if i < 2 and j != 3 else "paper" if i >= 6 or i == 4 and j in (1, 2, 4, 5) else "stone_dk" if i == 5 else None)
    sole = [[place(-w, y, .032), place(w, y, .032), place(w, y, z), place(-w, y, z)] for y, w, z in
            ((.096, .036, .007), (HEEL, .050, .0), (.022, .053, .0), (.008, .050, .008), (-.038, .053, .008), (-BALL + .008, .062, .0), (-.140, .063, .0), (-.176, .053, .004), (-.200, .037, .013))]
    p.loft(sole, "canvas", colors=lambda i, j: "stone_lt" if j == 2 else None)
    for y, z in ((-.022, .1155), (-.042, .1075), (-.062, .096)):
        a, b, c = place(-.030, y, z - .004), place(.030, y, z - .004), place(0, y, z + .005)
        p.loft([[q, q + V((0, -.010, -.002)), q + V((0, -.005, .006))] for q in (a, c, b)], "paper")
    return p


def backpack(apart=False):
    """The big one, with a blanket on top. Apart, it is the open bag, the lid with the blanket, and the two straps."""
    p = Part()
    lid, straps = (Part(), {"l": Part(), "r": Part()}) if apart else (p, {"l": p, "r": p})
    p.box((.300, .165, .400), (0, .215, 1.145), "tile_c", .030, taper=(.92, .86))
    if apart:
        import gestos
        gestos.opened(p, 1.312)
    lid.box((.312, .185, .075), (0, .214, 1.345), "tile_b", .024, taper=(.90, .84))
    p.box((.225, .070, .190), (0, .318, 1.045), "tile_b", .018, taper=(.94, .80))
    p.box((.232, .078, .040), (0, .314, 1.138), "tile_d", .010)
    for s in (1, -1):
        p.box((.026, .014, .190), (.070 * s, .303, 1.260), "wool_lt", .003, turn=Matrix.Rotation(math.radians(6), 3, "X"))
        p.box((.036, .018, .026), (.070 * s, .312, 1.222), "chrome_dk", .004)
        strap = [(.112, .150, 1.340), (.128, .100, 1.402), (.137, .030, 1.426), (.139, -.040, 1.414), (.139, -.100, 1.345), (.140, -.122, 1.250), (.146, -.112, 1.140), (.168, -.066, 1.050), (.182, .030, 1.005), (.140, .150, 1.000)]
        straps["l" if s > 0 else "r"].sweep([(-.021, -.006), (.021, -.006), (.021, .007), (-.021, .007)], [V((x * s, y, z)) for x, y, z in strap], "tile_d", up=(s, -.3, .8))
    # Water bottle in the side pocket and a rolled blanket under the flap straps.
    p.lathe([(.030, .0), (.034, .010), (.034, .125), (.016, .150), (.016, .165), (.020, .166), (.020, .186), (.0, .187)], 8, (.182, .215, .990), "blue_wood_lt", colors=["glass_lt"] * 5 + ["paper"] * 2)
    p.box((.055, .110, .110), (.172, .215, 1.010), "tile_b", .010)
    bands = [("wool_lt", .030), ("wool_red", .026), ("wool_lt", .022), ("wool_blue", .030), ("wool_lt", .150), ("wool_blue", .030), ("wool_lt", .022), ("wool_red", .026), ("wool_lt", .030)]
    x, profile, colors = -sum(w for _, w in bands) / 2, [], []
    profile.append((.040, x - .004))
    colors.append("wool")
    for color, width in bands:
        profile.append((.062, x))
        colors.append(color)
        x += width
    profile += [(.062, x), (.040, x + .004)]
    colors.append("wool")
    lid.lathe(profile, 9, (0, .222, 1.436), "wool_lt", axis="X", colors=colors)
    for s in (1, -1):
        lid.lathe([(.066, -.012), (.066, .012)], 9, (.090 * s, .222, 1.436), "tile_d", axis="X")
    return (p, lid, straps) if apart else p


def knapsack(straps=True, shell=True):
    """School-size bag of blue canvas, as morral_chico in objetos.py. Without its shell it lacks the handle too."""
    p, bag = Part(), Part()
    w, d, h = .270, .130, .350
    if shell:
        bag.box((w, d, h), (0, 0, h / 2), "wall_blue", .032, taper=(.88, .84))
    bag.box((w * .74, .060, h * .42), (0, -d / 2 - .012, h * .26), "blue_wood_dk", .016, taper=(.96, .80))
    bag.box((w * .76, .066, .026), (0, -d / 2 - .010, h * .475), "blue_wood", .007)
    bag.box((w * .80, .012, .010), (0, -d / 2 + .004, h * .78), "yellow_lt")
    bag.box((.012, .012, .030), (w * .34, -d / 2, h * .75), "canvas_red", .003)
    bag.box((.030, .010, .030), (0, -d / 2 - .043, h * .455), "chrome", .003)
    if shell:
        bag.sweep([(.0085 * math.cos(math.tau * k / 5), .0085 * math.sin(math.tau * k / 5)) for k in range(5)], [(-.034, .020, h - .008), (-.028, .020, h + .030), (.028, .020, h + .030), (.034, .020, h - .008)], "blue_wood_dk", up=(0, 1, 0))
    for r, n, color in ((.034, .0438, "yellow_lt"), (.017, .0444, "canvas_red")):
        bag.face([V((x, -d / 2 - n, h * .24 + z)) for x, z in ((0, r), (-r * .88, 0), (0, -r), (r * .88, 0))], color)
    for x in (-1, 1):
        bag.box((.020, d * .92, .020), (x * w * .485, 0, h * .30), "blue_wood_dk", .004)
    p.add(bag, Matrix.Translation((0, .1325 + d / 2, .990)) @ Matrix.Rotation(math.pi, 4, "Z"))
    for s in (1, -1) if straps else ():
        strap = [(.100, .150, 1.310), (.124, .100, 1.400), (.136, .030, 1.425), (.139, -.040, 1.413), (.139, -.100, 1.345), (.140, -.121, 1.250), (.146, -.111, 1.140), (.168, -.066, 1.050), (.182, .030, 1.010), (.120, .150, 1.020)]
        p.sweep([(-.018, -.006), (.018, -.006), (.018, .006), (-.018, .006)], [V((x * s, y, z)) for x, y, z in strap], "blue_wood_dk", up=(s, -.3, .8))
    return p


WAIST = .958                # height of the middle of the waist bag
LAP = sum(math.hypot(.190 * math.cos(k * .01), .147 * math.sin(k * .01)) * .01 for k in range(314))      # half way round


def around(u, z, n):
    """A point on the jacket: u metres round the waist from the middle of the front, at a height, n metres off the cloth."""
    turn, step, (w, d) = 0, .02, (.190, .147)
    while abs(turn * step) < math.pi:
        a = (turn + .5) * step
        length = math.hypot(w * math.cos(a), d * math.sin(a)) * step
        if abs(u) <= length:
            break
        u, turn = u - math.copysign(length, u), turn + 1
    a = math.copysign(turn * step + step * min(1, abs(u) / length), u)
    w, d = next((w0 + (w1 - w0) * k, d0 + (d1 - d0) * k) for (z0, w0, d0), (z1, w1, d1) in zip(JACKET, JACKET[1:]) if z <= z1 for k in ((z - z0) / (z1 - z0),))
    return V((math.sin(a) * w, .004 - math.cos(a) * d, z)) + V((math.sin(a) / w, -math.cos(a) / d, 0)).normalized() * n


def waist_bag():
    """The canguro of tienda_parodias.py, buckled round the jacket with its pouch in front."""
    p = Part()
    face = [(-.112, .064), (.112, .064), (.128, .046), (.124, .006), (.092, -.044), (.044, -.064), (-.044, -.064), (-.092, -.044), (-.124, .006), (-.128, .046)]
    ring = lambda k, n: [(u * k, v * k, n) for u, v in face]
    p.loft([ring(.94, .001), ring(1, .012), ring(1, .030), ring(.90, .056), ring(.74, .066)], "teal", colors=lambda i, j: "violet_dk" if i < 2 else None)
    # Zip along the top edge, and the front pocket.
    p.box((.200, .010, .009), (0, .0572, .0470), "neon_y", turn=Matrix.Rotation(.72, 3, "X"))
    p.box((.010, .026, .004), (.084, .0480, .0560), "neon_p", turn=Matrix.Rotation(.45, 3, "X"))
    pocket = [(-.076, .022), (.076, .022), (.080, .008), (.062, -.030), (.034, -.044), (-.034, -.044), (-.062, -.030), (-.080, .008)]
    low = lambda k, n: [(u * k, v * k - .002, n) for u, v in pocket]
    p.loft([low(1.02, .056), low(1, .076), low(.88, .084)], "violet", caps=(False, True))
    p.box((.140, .008, .005), (0, .0160, .0835), "neon_y", turn=Matrix.Rotation(.35, 3, "X"))
    p.box((.008, .020, .004), (-.056, .0070, .0880), "neon_o")
    zigzag = [V((u, v, .0856)) for u, v in ((-.052, -.020), (-.036, -.006), (-.022, -.022), (-.008, -.006), (.006, -.022))]
    for a, b in zip(zigzag, zigzag[1:]):
        side = Z.cross(b - a).normalized() * .0032
        p.face([a - side, b - side, b + side, a + side], "neon_p")
    p.face([(.018, -.024, .0856), (.046, -.018, .0856), (.026, -.002, .0856)], "neon_y")
    p.face([(.050 + .007 * math.cos(math.tau * k / 6), -.002 + .007 * math.sin(math.tau * k / 6), .0856) for k in range(6)], "neon_o")
    for s in (-1, 1):
        wing = lambda u, v, t: [(s * u, .046 - v, .001), (s * u, .046, .001), (s * u, .046, .001 + t), (s * u, .046 - v, .001 + t)]
        p.loft([wing(.112, .066, .014), wing(.146, .048, .009), wing(.172, .032, .006)], "violet_dk")
        # The belt goes round to the buckle behind, with a slider on the way.
        belt = lambda u, w=.014, n=.0055: [(s * u, .030 - w, .002), (s * u, .030 + w, .002), (s * u, .030 + w, n), (s * u, .030 - w, n)]
        p.loft([belt(.168 + (LAP - .168) * k / 8) for k in range(9)], "ink")
        p.loft([belt(.300, .018, .008), belt(.312, .018, .008)], "neon_p")
        p.loft([belt(LAP - .030, .018, .010), belt(LAP, .018, .010)], "neon_p")
    p.loft([[(LAP - .004, .016, .003), (LAP - .004, .044, .003), (LAP - .004, .044, .0112), (LAP - .004, .016, .0112)], [(LAP + .004, .016, .003), (LAP + .004, .044, .003), (LAP + .004, .044, .0112), (LAP + .004, .016, .0112)]], "ink")
    for v in p.bm.verts:
        v.co = around(v.co.x, WAIST + v.co.y, v.co.z)
    return p


def skin_waist(q):
    """The belt goes with the cloth under it; the pouch hangs from the hips and gives way to both legs alike."""
    cloth = skin_torso(q)
    k = 1 - smooth(-.10, -.02, q.y)
    out = {b: w * (1 - k) for b, w in cloth.items()}
    for bone, w in (("hips", .80), ("thigh.l", .10), ("thigh.r", .10)):
        out[bone] = out.get(bone, 0) + w * k
    return out


# -- skin ---------------------------------------------------------------------
def along(side, q, names, blends):
    """Weights down a limb; blends are half widths of the bend at each joint."""
    points = [joint(f"{n}.{side}") for n in names]
    out = {}
    share = 1.0
    for i, name in enumerate(names[:-1]):
        axis = ((points[i + 1] - points[i]).normalized() + ((points[i + 2] - points[i + 1]).normalized() if i + 2 < len(points) else (points[i + 1] - points[i]).normalized())).normalized()
        t = smooth(-blends[i], blends[i], (q - points[i + 1]).dot(axis))
        out[f"{name}.{side}"] = share * (1 - t)
        share *= t
    out[f"{names[-1]}.{side}"] = share
    return out


def skin_torso(q):
    a, b = smooth(.94, 1.06, q.z), smooth(1.07, 1.21, q.z)
    out = {"hips": 1 - a, "spine": a * (1 - b), "chest": b}
    for side, s in SIDES.items():
        x = q.x * s
        # The front of the hem rides on the thighs, the shoulder seam follows the arm.
        thigh = (1 - smooth(.79, 1.05, q.z)) * (.92 - .76 * smooth(-.11, .09, q.y)) * smooth(-.05, .07, x)
        lift = smooth(.08, .18, x) * smooth(1.24, 1.36, q.z)
        for bone, w in ((f"thigh.{side}", thigh), (f"clavicle.{side}", lift * .6), (f"upper_arm.{side}", lift * .2)):
            out = {k: v * (1 - w) for k, v in out.items()}
            out[bone] = w
    return out


def skin_neck(q):
    a, b = smooth(1.385, 1.430, q.z), smooth(1.435, 1.495, q.z)
    return {"chest": 1 - a, "neck": a * (1 - b), "head": b}


def skin_arm(side):
    root = joint(f"upper_arm.{side}")
    axis = (joint(f"forearm.{side}") - root).normalized()

    def weights(q):
        out = along(side, q, ("upper_arm", "forearm", "hand"), (.055, .022))
        hold = 1 - smooth(-.05, .07, (q - root).dot(axis))
        out = {k: v * (1 - hold * .55) for k, v in out.items()}
        out[f"clavicle.{side}"] = hold * .55
        return out
    return weights


def skin_shoe(side):
    ball = joint(f"toes.{side}").y

    def weights(q):
        t = smooth(-.022, .022, ball - q.y)
        return {f"foot.{side}": 1 - t, f"toes.{side}": t}
    return weights


def armature():
    data = bpy.data.armatures.new("padre_rig")
    rig = bpy.data.objects.new("padre", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name in BONES:
        stem, _, side = name.partition(".")
        bone = data.edit_bones.new(name)
        bone.head = joint(name)
        tail = TAILS.get(stem)
        bone.tail = joint(f"{tail}.{side}" if tail in PAIRED else tail) if tail else bone.head + {"head": V((0, 0, .25)), "toes": V((0, -.10, 0)), "pack": V((0, .02, -.30))}.get(stem, V((.04 * SIDES.get(side, 0), -.03, -.10)))
        if PARENT[name]:
            bone.parent = data.edit_bones[PARENT[name]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    return rig


def build():
    for old, (name, value) in zip(SPARE, CANGURO.items(), strict=True):
        if old in kit.NAMES:
            kit.PALETTE[name] = value
            kit.NAMES[kit.NAMES.index(old)] = name
    # The first use of the palette saves it to disk; the shared file stays as it is.
    keep = kit.MODELS
    with tempfile.TemporaryDirectory() as kit.MODELS:
        kit.materials()
    kit.MODELS = keep
    skull = Part()
    skull.add(head(), Matrix.Translation(V((0, -.022, 1.446))) @ Matrix.Diagonal((1.12, 1.12, 1.12, 1)))
    parts = [("torso", torso(), skin_torso), ("neck", neck(), skin_neck), ("head", skull, lambda q: {"head": 1}), ("pelvis", pelvis(), lambda q: {"hips": 1})]
    for side in SIDES:
        limb = (lambda s: lambda q: along(s, q, ("thigh", "shin"), (.075,)))(side)
        parts += [(f"arm_{side}", arm(side), skin_arm(side)), (f"leg_{side}", leg(side), limb), (f"shoe_{side}", shoe(side), skin_shoe(side))]
    rig = armature()
    objects = [weighed(part, f"padre_{label}", weigh) for label, part, weigh in parts]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    skin = objects[0]
    skin.name = skin.data.name = "padre_mesh"
    fists(skin)
    return rig, hang(skin, rig)


def fists(skin):
    """Shapes that close a hand and move nothing else: puno_l, puno_r, and mango_r round a handle."""
    rest = [v.co.copy() for v in skin.data.vertices]
    skin.shape_key_add(name="Basis", from_mix=False)
    for name, side, grip in (*((f"puno_{side}", side, None) for side in SIDES), ("mango_r", "r", HANDLE)):
        still, shut = (arm(side, closed, grip).finish(f"fist_{side}_{closed}") for closed in (False, True))
        assert [set(f.vertices) for f in still.data.polygons] == [set(f.vertices) for f in shut.data.polygons]
        mine, other = [v.co.copy() for v in still.data.vertices], [v.co.copy() for v in shut.data.vertices]
        start = next(n for n in range(len(rest)) if rest[n:n + len(mine)] == mine)
        key = skin.shape_key_add(name=name, from_mix=False)
        for n, q in enumerate(other):
            if (q - mine[n]).length > 1e-6:
                key.data[start + n].co = q
        key.value = 0
        for obj in (still, shut):
            bpy.data.objects.remove(obj, do_unlink=True)


def weighed(part, name, weigh):
    """Mesh of a part with a group for every bone that moves it, four per corner at most."""
    obj, groups = part.finish(name), {}
    for v in obj.data.vertices:
        found = sorted(((w, b) for b, w in weigh(v.co).items() if w > .004), reverse=True)[:4]
        total = sum(w for w, _ in found)
        for w, bone in found:
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([v.index], w / total, "REPLACE")
    return obj


def hang(obj, rig):
    obj.parent = rig
    obj.modifiers.new("rig", "ARMATURE").object = rig
    return obj


def skin_pack(q):
    """Straps lie on the jacket; the bag itself hangs from its own bone."""
    if q.y > .115:
        return {"pack": 1}
    t = smooth(.0, .115, q.y)
    return {**{k: v * (1 - t) for k, v in skin_torso(q).items()}, "pack": t}


BAGS = {"carga_canguro": (waist_bag, skin_waist), "carga_morral_chico": (knapsack, skin_pack), "carga_morral_grande": (backpack, skin_pack)}


def bags(rig):
    """What he may carry. All but the first are marked `hidden`: one is worn at a time."""
    out = {name: hang(weighed(make(), name, weigh), rig) for name, (make, weigh) in BAGS.items()}
    for name in list(out)[1:]:
        out[name]["hidden"] = True
    return out


# -- movement -----------------------------------------------------------------
rot = lambda axis, degrees: Matrix.Rotation(math.radians(degrees), 3, axis)
wave = lambda t: math.sin(math.tau * t)
swell = lambda t: math.cos(math.tau * t)


def aim(direction, pole):
    side = direction.cross(pole).normalized()
    direction = direction.normalized()
    return Matrix((side, direction, side.cross(direction))).transposed()


class Pose:
    """World rotations of every bone relative to the standing pose."""

    def __init__(self):
        self.turn = {b: None for b in BONES}
        self.hips = joint("hips")
        self.feet = {}
        self.short = 0.0
        self.spots = {}         # bones that do not hang from another: how far each has gone from where it rests

    def place(self, bone):
        """Head of a bone once its parents are posed."""
        up = PARENT[bone]
        if not up:
            return self.hips
        return self.place(up) + self.turn[up] @ (joint(bone) - joint(up))

    def spine(self, hips, spine, chest, neck, head):
        self.turn.update(hips=hips, spine=spine, chest=chest, neck=neck, head=head, pack=chest)

    def arm(self, side, swing, bend, away=9, shrug=0.0, inward=12, wrist=0.0):
        """Degrees: swing forwards, elbow bend, distance from the body."""
        s = SIDES[side]
        chest = self.turn["chest"]
        self.turn[f"clavicle.{side}"] = chest @ rot(Y, -shrug * s)
        rest = joint(f"forearm.{side}") - joint(f"upper_arm.{side}")
        hang = math.degrees(math.atan2(abs(rest.x), -rest.z))
        upper = chest @ rot(X, -swing) @ rot(Y, (hang - away) * s)
        self.turn[f"upper_arm.{side}"] = upper
        # The hinge of the elbow lies across the arm as it was modelled.
        hinge = rest.cross(Y).normalized() * (1 if rest.cross(Y).x > 0 else -1)
        fore = upper @ rot(Z, inward * s * -1 * min(1, bend / 40)) @ Matrix.Rotation(math.radians(-bend), 3, hinge)
        self.turn[f"forearm.{side}"] = fore
        self.turn[f"hand.{side}"] = fore @ Matrix.Rotation(math.radians(-wrist), 3, hinge)

    def leg(self, side, forward, pitch=0.0, toes=0.0, yaw=6, out=0.0, lift=0.0):
        """Put a foot on (or `lift` above) the ground and let the knee find its place."""
        s = SIDES[side]
        thigh, shin, foot = (joint(f"{n}.{side}") for n in ("thigh", "shin", "foot"))
        hip = self.place(f"thigh.{side}")
        flat = rot(Z, yaw * s * .5)
        shift, height = roll(pitch)
        target = V((foot.x + out * s, foot.y - forward, height + lift)) + flat @ V((0, -shift, 0))
        reach = target - hip
        a, b = (shin - thigh).length, (foot - shin).length
        limit = (a + b) * .9985
        if reach.length > limit:
            self.short = max(self.short, reach.length - limit)
            reach = reach.normalized() * limit
        d = reach.length
        cos = (a * a + d * d - b * b) / (2 * a * d)
        pole = rot(Z, yaw * s) @ V((0, -1, 0))
        pole = (pole - reach.normalized() * pole.dot(reach.normalized())).normalized()
        knee = hip + reach.normalized() * (a * cos) + pole * (a * math.sqrt(max(0, 1 - cos * cos)))
        front = V((0, -1, 0))
        self.turn[f"thigh.{side}"] = aim(knee - hip, pole) @ aim(shin - thigh, front).transposed()
        self.turn[f"shin.{side}"] = aim(hip + reach - knee, pole) @ aim(foot - shin, front).transposed()
        self.turn[f"foot.{side}"] = flat @ rot(X, pitch)
        self.turn[f"toes.{side}"] = flat @ rot(X, toes)


def roll(pitch):
    """How far forward and how high the ankle goes when the sole tips over its heel or toes."""
    t = math.radians(pitch)
    if pitch < 0:
        return HEEL * (math.cos(t) - 1) + ANKLE * math.sin(t), ANKLE * math.cos(t) - HEEL * math.sin(t)
    return BALL * (1 - math.cos(t)) + (ANKLE - ROLL) * math.sin(t), ROLL + BALL * math.sin(t) + (ANKLE - ROLL) * math.cos(t)


def step(phase, speed, period, stance, ahead, lift, strike, push, kick=0.0):
    """Foot position, height, pitch and toe pitch; the sole never slips while planted.

    It comes down already travelling back with the ground, so it does not skid as it lands."""
    travel = speed * period
    pitched = lambda u: -strike * (1 - smooth(0, .22, u)) + push * smooth(.45, 1.0, u) ** 1.25
    if phase < stance:
        u = phase / stance
        pitch = pitched(u)
        return ahead - travel * stance * u, 0.0, pitch, min(0, pitch)
    u = (phase - stance) / (1 - stance)
    x0, x1, p0, p1 = ahead - travel * stance, ahead, push, -strike
    away = -travel * (1 - stance)
    x = (2 * u ** 3 - 3 * u ** 2 + 1) * x0 + (u ** 3 - 2 * u ** 2 + u) * away * .85 + (3 * u ** 2 - 2 * u ** 3) * x1 + (u ** 3 - u ** 2) * away * .98
    pitch = p0 * (1 - smooth(0, .66, u)) + kick * math.sin(math.pi * min(1, u * 1.25)) + p1 * smooth(.50, 1, u)
    toes = pitch * smooth(0, .45, u) if pitch > 0 else pitch
    return x, lift * math.sin(math.pi * u ** .85) ** 1.3, pitch, toes


def gait(t, name, stance, ahead, lift, strike, push, height, bob, low, sway, lean, yaw, arms, kick=0.0, back=0.0, curl=0.0, out=0.0):
    """One stride. `stance` is the planted share, best a whole number of frames; `low` is the moment after each heel strike when the hips are lowest."""
    speed, period = SPEEDS[name], CLIPS[name][0] / FPS
    pose = Pose()
    # t = 0 is the right heel touching the ground.
    dip = swell(2 * (t - low))
    pose.hips = V((-sway * wave(t - .03), joint("hips").y + back, height - bob * dip))
    # The hip of the leg behind drops and stays back; the shoulders answer, the head only a little.
    turn, tip = yaw * swell(t), 3.4 * wave(t)
    pose.spine(rot(Z, turn) @ rot(Y, tip) @ rot(X, lean * .45), rot(Z, turn * .1) @ rot(Y, tip * .2) @ rot(X, lean * .8 + curl * .5), rot(Z, -turn * 1.15) @ rot(Y, -tip * .55) @ rot(X, lean + curl + 1.4 * dip),
               rot(Z, -turn * .55) @ rot(Y, -tip * .2) @ rot(X, lean * .68 + curl * .4), rot(Z, -turn * .14) @ rot(Y, .9 * wave(t - .08)) @ rot(X, 3 + lean * .20 + 1.3 * swell(2 * (t - low) + .2)))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, 1.8 * swell(2 * (t - low) - .12)) @ rot(Y, 1.2 * wave(t - .1))
    for side, shift in (("r", 0), ("l", .5)):
        phase = (t + shift) % 1
        x, up, pitch, toes = step(phase, speed, period, stance, ahead, lift, strike, push, kick)
        pose.leg(side, x, pitch, toes, out=out, lift=up)
        swing, mid, bend, more, away = arms
        s = -swell(phase - .04)
        # Behind the body the forearm turns outwards, clear of the jacket and the bag.
        pose.arm(side, mid + swing * s, bend + more * (s * .5 + .5), away=away, inward=1 + 13 * s, shrug=1.5 * dip)
    return pose


def idle(t):
    pose = Pose()
    breath = swell(t * 2)
    pose.hips = V((-.018 + .006 * wave(t), .012, .915 + .002 * breath))
    pose.spine(rot(Y, 1.8) @ rot(Z, 3), rot(Y, .6) @ rot(X, 1.5), rot(Z, -2) @ rot(X, 3.5 + 1.1 * breath), rot(X, 5), rot(Z, 7 * wave(t) - 2) @ rot(X, 4 + 1.0 * wave(t * 2 + .2)))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, -.5 * breath)
    pose.leg("r", -.03, out=.02, yaw=10)
    pose.leg("l", .09, out=.045, yaw=13)
    pose.arm("r", 2 + breath, 15, 8, shrug=1.6 * breath)
    pose.arm("l", 5 - breath, 21, 8.5, shrug=1.6 * breath)
    return pose


def crouch_idle(t):
    pose = Pose()
    breath = swell(t * 2)
    pose.hips = V((.0, .130, .575 + .004 * breath))
    pose.spine(rot(X, 20) @ rot(Z, 5), rot(X, 33), rot(X, 41 + 1.3 * breath), rot(X, 27), rot(Z, 9 * wave(t)) @ rot(X, 11))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, -.6 * breath)
    pose.leg("l", .185, out=.045, yaw=10)
    pose.leg("r", -.215, 38, out=.04, yaw=10)
    pose.arm("r", 38 + 1.5 * breath, 62, 14, inward=20)
    pose.arm("l", 46 - 1.5 * breath, 48, 16, inward=20)
    return pose


def keyed(t, keys):
    """Smooth curve through (moment, value) pairs; it is level at both ends."""
    slope = [0] + [(c[1] - a[1]) / (c[0] - a[0]) for a, c in zip(keys, keys[2:])] + [0]
    for (t0, v0), (t1, v1), m0, m1 in zip(keys, keys[1:], slope, slope[1:]):
        if t <= t1:
            u, w = min(1, max(0, (t - t0) / (t1 - t0))), t1 - t0
            return (2 * u ** 3 - 3 * u ** 2 + 1) * v0 + (u ** 3 - 2 * u ** 2 + u) * w * m0 + (3 * u ** 2 - 2 * u ** 3) * v1 + (u ** 3 - u ** 2) * w * m1
    return keys[-1][1]


def mixed(a, b, t):
    """Turns of the trunk between two poses."""
    return {n: a.turn[n].to_quaternion().slerp(b.turn[n].to_quaternion(), t).to_matrix() for n in ("hips", "spine", "chest", "neck", "head", "pack")}


# Frames of the jump: the feet are on the ground up to the first and from the second on.
TAKE_OFF, LANDING, STRAIGHT = 12, 34, 64


def leap(f):
    """Starts and ends standing. In the air only the limbs move: the game lifts the whole figure."""
    pose, rest = Pose(), idle(0)
    at = lambda *keys: keyed(f, keys)
    end = STRAIGHT
    lean = at((0, 3), (7, 30), (TAKE_OFF, 5), (17, 9), (23, 17), (30, 11), (LANDING, 13), (41, 31), (53, 6), (end, 3))
    look = at((0, 3), (7, 6), (TAKE_OFF, -5), (23, 7), (LANDING, 15), (41, 13), (54, 2), (end, 3))
    pose.spine(rot(X, lean * .7), rot(X, lean * .9), rot(X, lean * 1.1), rot(X, lean * .6 + 1), rot(X, look))
    pose.turn.update(mixed(rest, pose, smooth(0, 5, f) * (1 - smooth(50, end, f))))
    # What hangs from his back arrives a little after him.
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, at((0, 0), (8, 3), (13, -4), (19, 3), (30, 6), (36, 3), (42, -7), (49, 3), (56, -1), (end, 0)))
    pose.hips = V((at((0, rest.hips.x), (7, 0), (42, 0), (end, rest.hips.x)), at((0, rest.hips.y), (7, .125), (TAKE_OFF, -.012), (23, .030), (LANDING, .045), (40, .118), (53, .022), (end, rest.hips.y)),
                   at((0, rest.hips.z), (7, .690), (TAKE_OFF, .970), (17, .950), (23, .925), (LANDING, .900), (40, .695), (51, .895), (57, .921), (end, rest.hips.z))))
    for side, home, out, yaw, tuck, ahead in (("r", -.03, .02, 10, .235, .075), ("l", .09, .045, 13, .290, .170)):
        # Heels leave first, the ball of the foot last; the toes touch down before the heel.
        pitch = at((0, 0), (7, 0), (TAKE_OFF, 52), (17, 44), (24, 24), (30, 14), (LANDING, 13), (37, 0), (end, 0))
        toes = at((0, 0), (8, 0), (TAKE_OFF, 5), (17, 36), (25, 18), (LANDING, 0), (end, 0))
        air = 0 if not TAKE_OFF < f < LANDING else (.5 - .5 * math.cos(math.tau * ((f - TAKE_OFF) / (LANDING - TAKE_OFF)) ** .88)) ** .9
        pose.leg(side, home + (ahead - home) * air, pitch, toes, yaw=yaw, out=out, lift=tuck * air)
    # The arms are thrown back, drive him up, open to keep the balance and swing through as he sinks.
    for side, swing0, bend0, away0, part in (("r", 3, 15, 8, 1), ("l", 4, 21, 8.5, .9)):
        swing = at((0, swing0), (7, -48), (TAKE_OFF, 54), (17, 70 * part), (25, 48), (LANDING, 32 * part), (41, -6), (47, -13), (56, 7), (end, swing0))
        bend = at((0, bend0), (7, 20), (TAKE_OFF, 46), (17, 64), (25, 50), (LANDING, 40), (41, 28), (48, 32), (end, bend0))
        away = at((0, away0), (7, 17), (TAKE_OFF, 12), (18, 18), (28, 29), (LANDING, 28), (41, 19), (51, 11), (end, away0))
        pose.arm(side, swing, bend, away, shrug=at((0, 1.6), (7, -2), (TAKE_OFF, 8), (22, 6), (LANDING, 7), (41, -4), (52, 0), (end, 1.6)), inward=at((0, 12), (12, 4), (40, 4), (end, 12)))
    return pose


def jump(t):
    return leap(t * STRAIGHT)


def land(t):
    """The weight comes down on bent knees, sinks and is carried up again."""
    return leap(LANDING + t * (STRAIGHT - LANDING))


def fall(t):
    """Nothing underfoot: from the end of the jump he paddles with arms and legs until the ground comes."""
    pose = Pose()
    s, c = wave(t), swell(t)
    pose.hips = V((.008 * s, .045, .905))
    pose.spine(rot(X, 9 + 2 * c) @ rot(Y, 2 * s) @ rot(Z, 4 * s), rot(X, 12 + c) @ rot(Z, 1 * s), rot(X, 15 - 2 * c) @ rot(Y, -2 * s) @ rot(Z, -5 * s), rot(X, 13) @ rot(Z, -2 * s), rot(X, 16 + c))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, 6 + 2 * swell(t * 2)) @ rot(Y, 2 * c)
    pose.leg("r", .03 + .070 * s, 20 - 7 * c, 9, yaw=10, out=.025, lift=.050 - .032 * c)
    pose.leg("l", .10 - .070 * s, 20 + 7 * c, 9, yaw=13, out=.045, lift=.050 + .032 * c)
    for side, k, bend in (("r", 1, 40), ("l", -1, 44)):
        pose.arm(side, 32 - 15 * k * s, bend - 8 * k * c, 35 + 8 * k * c, inward=3, shrug=7)
    return pose


CLIPS = {
    "idle": (240, idle),
    "walk": (44, lambda t: gait(t, "walk", 12 / 22, .37, .054, 14, 50, .881, .019, .03, .018, 5, 8.5, (23, 1, 14, 18, 10), out=-.012)),
    "run": (36, lambda t: gait(t, "run", 5 / 18, .30, .20, 5, 54, .855, .032, .14, .012, 15, 10.5, (40, 3, 78, 20, 15), kick=38, out=-.030)),
    "crouch_idle": (240, crouch_idle),
    "crouch_walk": (60, lambda t: gait(t, "crouch_walk", .60, .33, .075, 4, 40, .630, .010, .05, .020, 38, 7, (13, 30, 66, 14, 13), back=.115, curl=3, out=.03)),
    "jump": (STRAIGHT, jump),
    "fall": (72, fall),
    "land": (STRAIGHT - LANDING, land),
}
ONCE = ("jump", "land")     # not loops: they end in another pose than they begin


def animate(rig):
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    more = [b.name for b in rig.data.bones if b.name not in PARENT]
    above = {**PARENT, **{name: rig.data.bones[name].parent.name for name in more}}
    rig.animation_data_create()
    bpy.context.scene.render.fps = FPS
    for name, (frames, make) in CLIPS.items():
        action = bpy.data.actions.new(name)
        rig.animation_data.action = action
        last, worst = {}, 0
        for frame in range(0, frames + 1, 1 if name in SPEEDS or name in ONCE else 2 if name == "fall" else 8):
            pose = make((frame if name in ONCE else frame % frames) / frames)
            worst = max(worst, pose.short)
            world = {}
            for bone in BONES + more:
                if bone in pose.spots:
                    world[bone] = pose.spots[bone] @ rest[bone]
                elif bone in more:
                    world[bone] = world[above[bone]] @ rest[above[bone]].inverted() @ rest[bone]
                else:
                    world[bone] = Matrix.Translation(pose.place(bone)) @ pose.turn[bone].to_4x4() @ rest[bone].to_3x3().to_4x4()
            for bone in BONES + more:
                up = above[bone]
                local = rest[bone].inverted() @ world[bone] if not up else (rest[up].inverted() @ rest[bone]).inverted() @ world[up].inverted() @ world[bone]
                turn = local.to_quaternion()
                if bone in last and last[bone].dot(turn) < 0:
                    turn.negate()
                last[bone] = turn
                target = rig.pose.bones[bone]
                target.rotation_quaternion = turn
                target.keyframe_insert("rotation_quaternion", frame=frame)
                if not up or more and bone in ("pack", *more):
                    target.location = local.translation
                    target.keyframe_insert("location", frame=frame)
        track = rig.animation_data.nla_tracks.new()
        track.name = name
        track.strips.new(name, 0, action)
        track.mute = True
        print("CLIP", name, frames, "frames, leg short by", round(worst * 1000, 1), "mm")
    rig.animation_data.action = None


def show(rig, name, frame):
    for track in rig.animation_data.nla_tracks:
        track.mute = track.name != name
    bpy.context.scene.frame_set(frame)


def export(rig, skin, loads):
    for track in rig.animation_data.nla_tracks:
        track.mute = False
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for obj in (skin, *loads.values()):
        obj.select_set(True)
    path = os.path.join(kit.MODELS, "padre.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_yup=True, export_animations=True,
                              export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=True, export_skins=True, export_def_bones=False, export_extras=True)
    lead(path, "padre_mesh")
    return path


def lead(path, name):
    """Puts a mesh before its sisters in the file: the game takes the first one it meets for his body.
    The bones of the loose bags go behind all others, so that the clothes in ropa.glb, which know only those, still fit."""
    with open(path, "rb") as f:
        data = f.read()
    size = int.from_bytes(data[12:16], "little")
    doc = json.loads(data[20:20 + size])
    for node in doc["nodes"]:
        kids = node.get("children", [])
        kids.sort(key=lambda n: (doc["nodes"][n]["name"] != name, "mesh" not in doc["nodes"][n]))
    start = 28 + size
    body = bytearray(data)

    def place(accessor):
        a = doc["accessors"][accessor]
        view = doc["bufferViews"][a["bufferView"]]
        return start + view.get("byteOffset", 0) + a.get("byteOffset", 0), a["count"], a["componentType"]
    for skin in doc.get("skins", []):
        order = sorted(range(len(skin["joints"])), key=lambda n: doc["nodes"][skin["joints"][n]]["name"].startswith(("correa_", "tapa_")))
        if order != sorted(order):
            at, count, _ = place(skin["inverseBindMatrices"])
            old = [body[at + 64 * n:at + 64 * n + 64] for n in range(count)]
            for n, m in enumerate(order):
                body[at + 64 * n:at + 64 * n + 64] = old[m]
            skin["joints"] = [skin["joints"][m] for m in order]
            now = {m: n for n, m in enumerate(order)}
            for at, count, kind in {place(p["attributes"]["JOINTS_0"]) for mesh in doc["meshes"] for p in mesh["primitives"]}:
                assert kind == 5121
                body[at:at + 4 * count] = bytes(now[n] for n in body[at:at + 4 * count])
    import armado
    import conduce
    import golpes
    import lucha
    notes = {**lucha.notes(), **golpes.notes(), **armado.notes(), **conduce.notes()}
    for clip in doc.get("animations", []):
        if clip["name"] in notes:
            clip["extras"] = notes[clip["name"]]
    # Where the hands hold things: agarre_r and agarre_l, and dedos_l for what the left fingers bring to a gun. They move with them. Weapons without a grip of their own have it in the notes of agarre_r.
    turned = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))

    def put(m):
        at, turn, _ = (turned @ m @ turned.inverted()).decompose()
        return {"translation": [round(v, 5) for v in at], "rotation": [round(turn[n], 6) for n in (1, 2, 3, 0)]}
    joints = doc["skins"][0]["joints"]
    for name, side, socket in (("agarre_l", "l", golpes.socket("l")), ("agarre_r", "r", golpes.socket("r")), ("dedos_l", "l", armado.fingers_socket())):
        bone = next(n for n in joints if doc["nodes"][n]["name"] == f"hand.{side}")
        at = place(doc["skins"][0]["inverseBindMatrices"])[0] + 64 * joints.index(bone)
        rest = Matrix([struct.unpack_from("<4f", body, at + 16 * n) for n in range(4)]).transposed()
        at, turn, _ = (rest @ turned @ socket @ turned.inverted()).decompose()
        node = {"name": name, "translation": [round(v, 5) for v in at], "rotation": [round(turn[n], 6) for n in (1, 2, 3, 0)]}
        if name == "agarre_r":
            node["extras"] = {"grips": {weapon: put(golpes.grip(weapon)) for weapon in golpes.WEAPONS}}
        elif name == "dedos_l":
            node["extras"] = {"grips": {thing: put(m) for thing, m in armado.in_fingers().items()}}
        doc["nodes"][bone].setdefault("children", []).append(len(doc["nodes"]))
        doc["nodes"].append(node)
    data = bytes(body)
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    rest = data[20 + size:]
    with open(path, "wb") as f:
        f.write(data[:8] + (20 + len(text) + len(rest)).to_bytes(4, "little") + len(text).to_bytes(4, "little") + data[16:20] + text + rest)


VIEWS = {
    "front": ((1.35, -3.1, 1.45), (0, 0, .90), 50), "back": ((-1.3, 3.2, 1.75), (0, 0, .92), 50), "side": ((3.4, 0, 1.0), (0, 0, .88), 50), "face": ((.42, -1.15, 1.70), (0, 0, 1.60), 70),
    "legs": ((2.0, -1.3, .75), (0, 0, .55), 60), "shoulders": ((1.3, -1.5, 1.55), (0, 0, 1.22), 60), "rear34": ((1.9, 2.1, 1.5), (0, 0, .85), 50),
}


def preview():
    """Four copies of the delivered file, each with another load: waist bag, small bag, big bag, and the jump."""
    bpy.context.scene.render.fps = FPS
    for clip, frame, x, y, z, turn, worn in (("idle", 0, -1.6, 0, 0, 14, "carga_canguro"), ("walk", 10, -.66, .1, 0, 205, "carga_morral_chico"), ("run", 10, .38, 0, 0, 128, "carga_morral_grande"), ("jump", 20, 1.42, -.1, .45, 32, "carga_canguro")):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, "padre.glb"))
        rig = next(o for o in bpy.data.objects if o not in before and o.type == "ARMATURE")
        for obj in rig.children:
            obj.hide_render = obj.name.startswith("carga_") and obj.name.split(".")[0] != worn
        rig.location, rig.rotation_mode, rig.rotation_euler = (x, y, z), "XYZ", (0, 0, math.radians(turn))
        action = next(t.strips[0].action for t in rig.animation_data.nla_tracks if t.name == clip)
        for track in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(track)
        # Freeze the pose, so that every copy can show its own moment.
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        bpy.context.scene.frame_set(int(action.frame_range[0]) + frame)
        frozen = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        rig.animation_data_clear()
        for bone in rig.pose.bones:
            bone.matrix_basis = frozen[bone.name]
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    kit.shoot(os.path.join(kit.PREVIEWS, "padre.png"), (.25, -6.3, 1.75), (.0, 0, 1.02), 50, (1600, 1000), 128)


def furnish(rig):
    """The gestures and what they need: more clips, and the loose bags on bones of their own."""
    global ONCE
    import gestos
    import armado
    import conduce
    import golpes
    import lucha
    more = {**gestos.GESTURES, **lucha.CLIPS, **golpes.CLIPS, **armado.CLIPS, **conduce.CLIPS}
    CLIPS.update(more)
    ONCE = (*ONCE, *more)
    return gestos.loosen(rig)


if __name__ == "__main__":
    sys.modules["padre"] = sys.modules["__main__"]
    kit.reset()
    if kit.args()[:1] == ["preview"]:
        preview()
        sys.exit()
    rig, skin = build()
    loads = {**bags(rig), **furnish(rig)}
    animate(rig)
    print("STATS", kit.stats([skin]), "bones", len(rig.data.bones), {name: kit.stats([obj])[0] for name, obj in loads.items()})
    wanted = kit.args()
    if wanted and wanted[0] == "look":
        kit.stage()
        for shot in wanted[2:]:
            clip, frame, view, *worn = shot.split(":")
            for name, obj in loads.items():
                obj.hide_render = name not in worn
            show(rig, clip, int(frame))
            kit.shoot(os.path.join(wanted[1], f"padre_{clip}_{frame}_{view}.png"), *VIEWS[view], samples=24, size=(700, 800))
    else:
        show(rig, "idle", 0)
        kit.save_blend("padre")
        print("EXPORT", export(rig, skin, loads))
