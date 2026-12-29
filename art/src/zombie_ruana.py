"""The arepa seller turned zombie: ruana, felt hat, moustache and apron.

The same code builds two poses: "rest" (A-pose, meant for rigging) and
"lunge". Only the blood stains, cut in afterwards, differ in topology. The
ruana and the apron are simulated once while the body moves from one pose to
the other, then rebuilt as coarse meshes.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import GLOW, Part

V = Vector

POSES = {
    "rest": dict(
        spine=[(0, .01, .86), (0, .0, .95), (0, -.01, 1.08), (0, -.01, 1.24), (0, .0, 1.38), (0, .01, 1.45)],
        twist=(0, 0, 0, 0, 0, 0), lean=[(0, -1, 0)] * 6,
        head=(0, -.01, 1.535), look=(0, 0, 0),
        arm_r=[(-.185, .0, 1.375), (-.36, .015, 1.145), (-.50, -.03, .925)], pole_r=(0, 1, 0),
        arm_l=[(.185, .0, 1.375), (.36, .015, 1.145), (.50, -.03, .925)], pole_l=(0, 1, 0),
        palm_r=(.75, .1, -.35), palm_l=(-.75, .1, -.35),
        leg_r=[(-.095, .0, .90), (-.115, -.015, .50), (-.125, .02, .105)],
        leg_l=[(.095, .0, .90), (.115, -.015, .50), (.125, .02, .105)],
        foot_r=(8, 0, 0), foot_l=(-8, 0, 0), curl=(.45, .45), spread=.6, leg_poles=((0, -1, 0), (0, -1, 0)),
    ),
    "lunge": dict(
        spine=[(0, .085, .775), (0, .055, .863), (.005, -.025, .980), (.012, -.140, 1.100), (.015, -.260, 1.180), (.015, -.325, 1.215)],
        twist=(6, 6, 8, 12, 16, 12), lean=[(0, -1, -.1), (0, -1, -.4), (0, -1, -.8), (0, -.75, -1), (0, -.6, -1), (0, -.85, -.6)],
        head=(.02, -.400, 1.272), look=(-8, 20, 4),
        arm_r=[(-.175, -.300, 1.170), (-.400, -.480, 1.185), (-.375, -.735, 1.265)], pole_r=(-.5, .3, -.8),
        arm_l=[(.190, -.200, 1.165), (.440, -.300, 1.060), (.475, -.560, 1.030)], pole_l=(.6, .5, -.6),
        palm_r=(.12, -.62, -.78), palm_l=(-.35, -.55, -.75), reach_r=(.10, -.72, .69), reach_l=(-.05, -.92, .40),
        leg_r=[(-.100, .09, .81), (-.270, .130, .440), (-.365, .430, .146)],
        leg_l=[(.100, .055, .81), (.225, -.220, .515), (.245, -.190, .105)],
        foot_r=(-22, 50, 42), foot_l=(14, 0, 0), curl=(1.05, 1.05), spread=1.25,
    ),
}

STRIPES = [(4, "wool"), (1, "wool_lt"), (3, "wool_red"), (1, "wool_lt"), (4, "wool"), (3, "wool_blue"), (1, "wool_lt"), (3, "wool_dk")]
UNIT = .0325
CLOTH = 40                  # simulation cells per side
HOLE = 3
ROWS = [0, 5, 10, 14, 17, 23, 27, 31, 36, 40]
APRON = (12, 14, .034)      # columns, rows and cell size of its simulation


def section(centre, direction, pole, w, d, sides=6, twist=0.0, warp=None):
    """Polygon ring across a limb; `pole` points to the limb's front."""
    direction, pole = V(direction).normalized(), V(pole)
    side = direction.cross(pole).normalized()
    front = side.cross(direction).normalized()
    points = []
    for i in range(sides):
        a = math.tau * (i + .5) / sides + math.radians(twist)
        k = warp[i % len(warp)] if warp else 1
        points.append(V(centre) + side * (math.cos(a) * w * k) + front * (math.sin(a) * d * k))
    return points


def limb(part, joints, pole, stations, color, sides=6, colors=None, caps=(False, False)):
    """Tube through three joints. Stations are (t, w, d) with t in 0..2."""
    a, b, c = (V(p) for p in joints)
    d0, d1 = (b - a).normalized(), (c - b).normalized()
    rings = []
    for station in stations:
        t, w, d = station[:3]
        warp = station[3] if len(station) > 3 else None
        centre = a.lerp(b, t) if t <= 1 else b.lerp(c, t - 1)
        blend = min(1, max(0, (t - .82) / .36))
        direction = d0.lerp(d1, blend)
        # Bending would pinch the elbow, so widen the ring there.
        bend = 1 + .35 * (1 - d0.dot(d1)) * (1 - abs(2 * blend - 1))
        rings.append(section(centre, direction, pole, w, d * bend, sides, warp=warp))
    return part.loft(rings, color, caps=caps, colors=colors)


# -- head ---------------------------------------------------------------------
SKULL = [
    (.074, [(0, -.100), (.030, -.096), (.052, -.074), (.064, -.030), (.062, .020), (.046, .058), (0, .072)]),
    (.104, [(0, -.106), (.033, -.099), (.062, -.073), (.076, -.024), (.074, .030), (.053, .078), (0, .094)]),
    (.130, [(0, -.105), (.031, -.093), (.072, -.076), (.083, -.020), (.081, .035), (.059, .088), (0, .105)]),
    (.158, [(0, -.100), (.024, -.080), (.066, -.064), (.081, -.018), (.083, .038), (.061, .094), (0, .112)]),
    (.180, [(0, -.114), (.030, -.113), (.071, -.088), (.083, -.022), (.084, .038), (.061, .096), (0, .114)]),
    (.210, [(0, -.100), (.030, -.096), (.062, -.075), (.076, -.020), (.078, .036), (.056, .088), (0, .105)]),
    (.250, [(0, -.075), (.024, -.072), (.046, -.056), (.056, -.014), (.057, .026), (.041, .066), (0, .080)]),
]
JAW = [
    (.066, [(0, -.096), (.029, -.092), (.050, -.071), (.062, -.028), (.058, .014)]),
    (.034, [(0, -.102), (.029, -.097), (.048, -.070), (.060, -.024), (.055, .010)]),
    (.000, [(0, -.092), (.023, -.088), (.037, -.064), (.046, -.022), (.042, .002)]),
]


def head(moustache=True, hair_color="hair", bald=True):
    """Head in local space, chin at the origin, facing -Y, jaw hanging open.

    `bald` leaves the crown bare, because a hat covers it.
    """
    part = Part()
    P = part
    drop = Matrix.Translation((0, .005, .080)) @ Matrix.Rotation(math.radians(27), 4, "X") @ Matrix.Translation((0, -.005, -.080))

    def full(points, z):
        right = [V((x, y, z)) for x, y in points]
        return right + [V((-p.x, p.y, p.z)) for p in right[-2:0:-1]]

    def tone(i, j):
        if i in (2, 3) and j in (1, 10):
            return "bruise"                 # eye sockets
        if i == 0 and j in (4, 5, 6, 7):
            return "skin_dk"
        if i == 4 and j in (0, 11, 1, 10):
            return "skin_lt"
        return None

    rings = [full(points, z) for z, points in SKULL]
    P.loft(rings, "skin", colors=tone, caps=(False, True))

    def jaw_ring(points, z):
        right = [drop @ V((x, y, z)) for x, y in points]
        left = [drop @ V((-x, y, z)) for x, y in points]
        return right, left

    strips = []
    for z, points in JAW:
        right, left = jaw_ring(points, z)
        strips.append(left[:0:-1] + right)
    P.loft(strips, "skin", closed=False, colors=lambda i, j: "skin_dk" if i == 1 or j in (0, 7) else None)
    P.face(strips[-1][::-1], "skin_dk")
    # Mouth cavity: palate, tongue side and the stretched cheeks.
    P.face([p + V((0, .004, .002)) for p in (rings[0][11], rings[0][0], rings[0][1], rings[0][2], rings[0][3], rings[0][4], rings[0][8], rings[0][9], rings[0][10])], "gum")
    top = strips[0]
    P.face([p + V((0, .003, -.006)) for p in top], "gum")
    throat = [rings[0][4] + V((0, -.012, 0)), rings[0][8] + V((0, -.012, 0)), top[0] + V((0, -.010, 0)), top[-1] + V((0, -.010, 0))]
    P.face([throat[0], throat[1], throat[2], throat[3]], "flesh_dk")
    for s, (a, b, c), (d, e, f), color in ((1, (rings[0][2], rings[0][3], rings[0][4]), (top[6], top[7], top[8]), "skin"),
                                           (-1, (rings[0][10], rings[0][9], rings[0][8]), (top[2], top[1], top[0]), "flesh")):
        a2, d2 = a.lerp(b, .35), d.lerp(e, .35)
        for quad in ((a2, b, e, d2), (b, c, f, e)):
            P.face(quad if s > 0 else quad[::-1], color)
            P.face([p + V((-.004 * s, 0, 0)) for p in (quad[::-1] if s > 0 else quad)], "gum")
        # Lip folds round the corner of the mouth.
        P.face([a, a2, d2, d.lerp(d2, .4)] if s > 0 else [a, d.lerp(d2, .4), d2, a2], "skin_dk" if s > 0 else "flesh_dk")

    # Teeth, uneven and partly missing.
    def tooth(x, y, z, up, w, h, m=None, color="bone"):
        yaw = math.atan2(x, .085)
        turn = Matrix.Rotation(yaw, 4, "Z")
        ring = lambda k, zz: [V((-w * k, -.007 * k, zz)), V((w * k, -.007 * k, zz)), V((w * k, .006, zz)), V((-w * k, .006, zz))]
        faces = P.loft([ring(1, 0), ring(.92, h * .7 * up), ring(.55, h * up)], color)
        P.move(faces, (m or Matrix()) @ Matrix.Translation((x, y, z)) @ turn)

    for x, y, w, h in ((-.041, -.078, .0075, .017), (-.026, -.090, .0085, .022), (-.0095, -.096, .0085, .017), (.0085, -.096, .009, .021),
                       (.041, -.078, .0075, .019)):
        tooth(x, y, .077, -1, w, h)
    for x, y, w, h in ((-.034, -.080, .0075, .016), (-.017, -.088, .008, .019), (.017, -.088, .008, .014), (.034, -.080, .0075, .020)):
        tooth(x, y, .060, 1, w, h, drop)
    P.loft([[drop @ V((x * k, y, z)) for x in (-1, 1)] + [drop @ V((x * k, y, z - .010)) for x in (1, -1)]
            for k, y, z in ((.020, -.010, .058), (.024, -.045, .068), (.018, -.078, .066), (.008, -.094, .058))], "flesh")

    # Nose: bridge, hooked tip and nostrils, one side gnawed.
    bridge = [
        [V((-.011, -.104, .172)), V((.011, -.104, .172)), V((.007, -.117, .172)), V((-.007, -.117, .172))],
        [V((-.016, -.098, .142)), V((.016, -.098, .142)), V((.010, -.134, .144)), V((-.010, -.134, .144))],
        [V((-.025, -.096, .114)), V((.025, -.096, .114)), V((.013, -.147, .119)), V((-.013, -.147, .119))],
        [V((-.022, -.099, .103)), V((.022, -.099, .103)), V((.009, -.136, .101)), V((-.009, -.136, .101))],
    ]
    P.loft(bridge, "skin", colors=lambda i, j: "skin_lt" if j == 2 and i < 2 else ("skin_dk" if i == 2 else None))
    # Moustache: two drooping wings with a parting.
    for s in (1, -1) if moustache else ():
        wing = []
        for x, y, z, h, d in ((.002, -.106, .094, .013, .020), (.020, -.106, .092, .017, .021), (.040, -.094, .083, .015, .018), (.060, -.074, .066, .010, .012), (.068, -.064, .050, .003, .004)):
            c = V((x * s, y, z))
            out = V((x * s * .9, -.09, 0)).normalized()
            wing.append([c + V((0, 0, h)), c + out * d + V((0, 0, h * .25)), c + out * d * .7 + V((0, 0, -h * .8)), c + V((0, 0, -h))])
        P.loft(wing, "hair", colors=lambda i, j: "hair_lt" if j == 0 and i in (1, 2) else None)
    # Eyes glow faintly so that they read under the brim.
    for s in (1, -1):
        c = V((.043 * s, -.079, .154))
        out = V((.30 * s, -1, 0)).normalized()
        across = V((out.y, -out.x, 0)) * -1
        up = V((0, 0, 1))
        size = .0165 if s > 0 else .0145
        loop = [c + across * (size * 1.25 * math.cos(math.tau * i / 6)) + up * (size * .86 * math.sin(math.tau * i / 6)) for i in range(6)]
        dome = [c + out * .008 + (p - c) * .55 for p in loop]
        order = 1 if (loop[1] - loop[0]).cross(loop[2] - loop[1]).dot(out) > 0 else -1
        P.loft([loop, dome], "eye", slot=GLOW, caps=(False, True))
        iris = [c + out * .0088 + across * (.0052 * math.cos(math.tau * i / 5)) + up * (.0062 * math.sin(math.tau * i / 5)) for i in range(5)]
        P.face(iris[::order], "red_light", GLOW)
        # Heavy lids and slanted brows make the scowl.
        lid = [[c + across * (k * .030) + up * (.010 + .006 * k * (1 if (across.x * s) > 0 else -1)) + out * o for o in (-.004, .013)] +
               [c + across * (k * .030) + up * (.021 + .006 * k * (1 if (across.x * s) > 0 else -1)) + out * o for o in (.010, -.004)] for k in (-1, 0, 1)]
        P.loft(lid, "skin_dk")
        brow = []
        for x, z, h, d in ((.010, .168, .0085, .017), (.030, .178, .0105, .020), (.054, .189, .009, .017), (.076, .186, .004, .009)):
            q = V((x * s, -.110 + max(0, x - .02) * .52, z))
            brow.append([q + V((0, .012, h)), q + V((0, -d + .006, h * .8)), q + V((0, -d + .008, -h)), q + V((0, .012, -h))])
        P.loft(brow, hair_color)
        # Ears: a folded shell, the right one torn.
        ear = [(-.012, -.030), (.012, -.026), (.024, .004), (.018, .026), (-.004, .028), (-.014, .010)]
        if s < 0:
            ear = [(-.012, -.030), (.012, -.026), (.016, -.006), (.002, .004), (.008, .018), (-.012, .010)]
        base = V((.079 * s, .010, .146))
        inner = [base + V((0, y, z)) for y, z in ear]
        outer = [base + V((.017 * s, y * 1.08 + .010, z * 1.1 + .002)) for y, z in ear]
        P.loft([inner, outer], "skin", colors=(lambda i, j: "flesh" if s < 0 and j in (1, 2, 3, 4) else "skin_dk"))
    # Hair below the hat, with sideburns.
    hair = []
    for z, k in ((.092, .99), (.118, 1.06), (.160, 1.09), (.212, 1.09)):
        pts = next(points for zz, points in SKULL[::-1] if zz <= z + .012)
        right = [V((x * k + .004, y * k + (.002 if y > 0 else .012), z)) for x, y in pts[3:]]
        right[0].y += .004 if z > .1 else .020
        hair.append(right + [V((-p.x, p.y, p.z)) for p in right[-2::-1]])
    hair = [[V((0, .02, 0)) + (p - V((0, .02, 0))) if i else p + V((0, 0, (-.014 if j % 2 else .006))) for j, p in enumerate(r)] for i, r in enumerate(hair)]
    P.loft(hair, hair_color, closed=False, colors=lambda i, j: "hair_lt" if (i + j) % 4 == 0 and hair_color == "hair" else None)
    if not bald:
        cap = []
        for z, source, k, jag in ((.196, SKULL[5], 1.10, .014), (.236, SKULL[5], 1.09, 0), (.268, SKULL[6], 1.12, 0), (.286, SKULL[6], .62, 0)):
            cap.append([V((p.x * k, p.y * k + .004, p.z - (jag if j % 2 else 0))) for j, p in enumerate(full(source[1], z))])
        P.loft(cap, hair_color, caps=(False, True))
    # Skin torn away over one cheekbone and blood down the chin.
    P.bm.normal_update()
    cheek = [f for f in P.bm.faces if f.calc_center_median().x < -.02 and f.normal.y < -.1 and f[P.color] in (kit.NAMES.index("skin"), kit.NAMES.index("skin_lt"))]
    splash(P, cheek, -.062, .118, .26, "flesh")
    chin = [f for f in P.bm.faces if f.normal.y < -.1 and f.calc_center_median().z < .055 and f[P.color] in (kit.NAMES.index("skin"), kit.NAMES.index("skin_dk"))]
    splash(P, chin, .012, -.014, .42)
    return part


def hat():
    """Felt hat in head space: dented crown, band and a warped, bitten brim."""
    part = Part()
    n = 14
    seat = .196

    def loop(rx, ry, z, dip=0.0, warp=0.0, oy=.004):
        out = []
        for i in range(n):
            a = math.tau * (i + .5) / n - math.pi / 2
            x, y = math.cos(a), math.sin(a)
            curl = warp * (abs(x) ** 2) - dip * max(0, -y) ** 2 - dip * .5 * max(0, y) ** 2
            out.append(V((x * rx, y * ry + oy, z + curl)))
        return out

    brim_top = [loop(.101, .128, seat + .010), loop(.140, .166, seat + .010, .008, .006), loop(.186, .212, seat + .008, .030, .030)]
    brim_low = [loop(.183, .209, seat - .003, .030, .030), loop(.140, .166, seat - .003, .008, .006), loop(.098, .124, seat - .004)]
    rings = brim_top + brim_low
    # A bite out of the brim over the left temple.
    for ring, pull in ((rings[2], .72), (rings[3], .72)):
        for i, k in ((9, pull), (10, pull + .12)):
            ring[i] = V((ring[i].x * k, ring[i].y * k, ring[i].z - .006))
    part.loft(rings, "felt", caps=(False, False), colors=lambda i, j: "felt_lt" if i == 1 else None)
    crown = [loop(.101, .128, seat + .008), loop(.1005, .127, seat + .038), loop(.096, .121, seat + .042), loop(.090, .112, seat + .100), loop(.073, .090, seat + .128)]
    for i, p in enumerate(crown[-1]):
        # Pinched front and a lengthways dent.
        p.z -= .010 if p.y < -.05 else 0
    top = [V((p.x * .42, p.y * .72, p.z - .026)) for p in crown[-1]]
    part.loft(crown + [top], "felt", caps=(False, True), colors=lambda i, j: "felt_band" if i == 0 else ("felt_lt" if i == 4 else None))
    # Ribbon knot on the side.
    part.box((.012, .030, .030), (.1045, .010, seat + .024), "felt_band", .004)
    return part


# -- limbs --------------------------------------------------------------------
def hand(part, wrist, direction, palm, side_sign, curl, spread=1.0, scale=1.24):
    """Palm and five separate fingers bent into a claw."""
    d = V(direction).normalized()
    side = d.cross(V(palm)).normalized()
    palm = side.cross(d).normalized()
    if side_sign < 0:
        side = -side
    at = lambda along, across, depth: V(wrist) + (d * along + side * across + palm * depth) * scale

    def plate(along, w, t, shift=0.0, tilt=0.0):
        ring = [(-w, -t * .5), (-w * .55, -t), (w * .55, -t), (w, -t * .5), (w * .9, t * .8), (-w * .9, t * .8)]
        return [at(along + u * tilt, u + shift, v) for u, v in ring]

    part.loft([plate(-.012, .026, .021), plate(.018, .032, .020), plate(.060, .045, .019, .002), plate(.096, .047, .015, .002, -.12)], "skin",
              colors=lambda i, j: "skin_dk" if j in (3, 4, 5) and i > 0 else None, caps=(False, True))

    def finger(base, heading, lengths, bends, r):
        """Chain of tapered segments; bends are degrees towards the palm."""
        axis = heading.cross(palm).normalized()
        p, h = V(base), heading.normalized()
        rings = []
        up = -(axis.cross(h)).normalized()
        thick = r
        count = len(lengths)
        for i in range(count + 1):
            turn = Matrix.Rotation(math.radians(bends[i] if i < count else 0), 3, axis)
            nxt = turn @ h
            mid = (h + nxt).normalized()
            rise = axis.cross(mid).normalized()
            k = thick * (1 + (.16 if 0 < i < count else 0))
            tip = .62 if i == count else 1
            rings.append([p + axis * k * tip - rise * k * .8 * tip, p + axis * k * tip + rise * k * .8 * tip,
                          p - axis * k * tip + rise * k * .8 * tip, p - axis * k * tip - rise * k * .8 * tip])
            h = nxt
            if i < count:
                p = p + h * lengths[i] * scale
                thick *= .88
        part.loft(rings, "skin", caps=(False, True), colors=lambda i, j: "skin_dk" if i == count - 1 else None)
        # Long broken nail.
        ax, rise = axis * thick * .62, axis.cross(h).normalized() * thick * .5
        back = p - h * .010 * scale
        lift = -rise * 1.6
        nail = [back + ax + lift, back - ax + lift, back - ax + lift * .5, back + ax + lift * .5]
        end = [p + h * .013 * scale + ax * .35 + lift * .4] * 2 + [p + h * .013 * scale - ax * .35 + lift * .4] * 2
        end = [end[0], end[2], end[3], end[1]]
        part.loft([nail, end], "bone")

    k = curl
    for i, (u, length, splay) in enumerate(((-.036, 1.06, -20), (-.012, 1.26, -6), (.013, 1.20, 8), (.037, .94, 23))):
        angle = math.radians(splay * spread)
        heading = d * math.cos(angle) + side * math.sin(angle)
        bends = (-10 * k + 6, 34 * k + 4, 34 * k + 4)
        finger(at(.092 - abs(u) * .18, u, -.003), heading, (.038 * length, .029 * length, .024 * length), bends, .0118 * scale)
    heading = (d * .72 - side * .78 + palm * .30).normalized()
    finger(at(.022, -.030, .002), heading, (.036, .031, .025), (0, 18 * k, 34 * k), .0135 * scale)


def shoe(part, ankle, yaw, pitch, toe):
    """Worn leather shoe; pitch lifts the heel, toe bends the ball back flat."""
    turn = Matrix.Rotation(math.radians(yaw), 3, "Z") @ Matrix.Rotation(math.radians(pitch), 3, "X")
    ball = -.085
    bend = Matrix.Rotation(math.radians(-toe), 3, "X")

    def place(x, y, z):
        p = V((x, y, z - .105))
        if y < ball:
            pivot = V((0, ball, -.105))
            p = pivot + bend @ (p - pivot)
        return V(ankle) + turn @ p

    def ring(y, w, low, high, top):
        return [place(-w, y, low), place(w, y, low), place(w * 1.02, y, low + (high - low) * .5), place(w * top, y, high),
                place(-w * top, y, high), place(-w * 1.02, y, low + (high - low) * .5)]

    upper = [ring(.088, .030, .024, .078, .7), ring(.066, .043, .024, .112, .72), ring(.0, .046, .024, .120, .74), ring(-.040, .047, .024, .098, .66),
             ring(-.085, .053, .024, .074, .62), ring(-.140, .055, .024, .062, .60), ring(-.180, .042, .024, .048, .6)]
    part.loft(upper, "shoe")
    sole = [[place(-w, y, .024), place(w, y, .024), place(w, y, z), place(-w, y, z)] for y, w, z in
            ((.098, .032, .0), (.070, .049, .0), (.022, .050, .0), (.012, .046, .010), (-.040, .050, .010), (-.085, .060, .0), (-.140, .061, .0), (-.196, .044, .004))]
    part.loft(sole, "shoe_sole")
    # Laces and a scuffed toe cap.
    for y, z in ((-.030, .107), (-.055, .096)):
        a, b = place(-.030, y, z), place(.030, y, z)
        c = place(0, y - .004, z + .008)
        part.loft([[a, a + V((0, -.008, 0)), a + V((0, -.004, .006))], [c, c + V((0, -.008, 0)), c + V((0, -.004, .006))], [b, b + V((0, -.008, 0)), b + V((0, -.004, .006))]], "wool_lt")


def trousers(part, joints, pole, seed, torn, bulk=1.0):
    rng = random.Random(seed)
    fold = lambda k: [1 + rng.uniform(-k, k) for _ in range(8)]
    stations = [(-.10, .060, .072), (.02, .090, .104), (.22, .095, .104, fold(.03)), (.55, .082, .090, fold(.05)), (.88, .070, .078, fold(.05)), (1.02, .072, .082, fold(.05)),
                (1.14, .064, .070, fold(.05)), (1.45, .066, .072, fold(.05)), (1.70, .062, .068, fold(.05)), (1.80, .070, .076, fold(.07)), (1.90, .066, .072, fold(.06))]

    # The simulation body has fuller thighs, which leaves room for the apron.
    stations = [(s[0], s[1] * bulk, s[2] * bulk, *s[3:]) if s[0] < .9 else s for s in stations]

    def tone(i, j):
        if i in (4, 5) and torn and j in (1, 2):
            return "skin"
        if i == 9:
            return "trouser_dk"
        return "trouser_lt" if i in (4, 5, 6) and j in (1, 2) else None

    faces = limb(part, joints, pole, stations, "trouser", sides=8, colors=tone)
    # Shin showing between the hem and the shoe.
    limb(part, joints, pole, [(1.70, .040, .044), (2.0, .036, .042)], "skin", sides=6)
    return faces


def body(pose, stained=True, hatted=True, short_sleeves=False, **face):
    """Everything under the ruana, returned as named parts."""
    p = POSES[pose]
    knees = p.get("leg_poles", ((0, -.75, -.65), (0, -.8, .5)))
    parts = {}
    torso = Part()
    sizes = [(.150, .112), (.152, .112), (.145, .108), (.172, .122), (.165, .104), (.066, .066)]
    rings = []
    spine = [V(s) for s in p["spine"]]
    for i, (centre, (w, d)) in enumerate(zip(spine, sizes)):
        before, after = spine[max(0, i - 1)], spine[min(len(spine) - 1, i + 1)]
        direction = (after - before).normalized()
        pole = Matrix.Rotation(math.radians(p["twist"][i]), 3, "Z") @ V(p["lean"][i])
        rings.append(section(centre, direction, pole, w, d, 10))
    down = (spine[0] - spine[1]).normalized()
    pole = Matrix.Rotation(math.radians(p["twist"][0]), 3, "Z") @ V(p["lean"][0])
    torso.loft([section(spine[0] + down * .085, -down, pole, .070, .080, 10), section(spine[0] + down * .035, -down, pole, .150, .118, 10),
                section(spine[0] - down * .030, -down, pole, .168, .126, 10), section(spine[1], -down, pole, .160, .118, 10)], "trouser",
               )
    torso.loft(rings, "shirt", colors=lambda i, j: "trouser" if i == 0 else None)
    # Neck, leaning into the skull base.
    neck, base = spine[-1], V(p["head"])
    direction = (base - spine[-2]).normalized()
    torso.loft([section(spine[-1].lerp(spine[-2], .35), direction, (0, -1, -.2), .060, .062, 8), section(neck.lerp(base, .5), direction, (0, -1, -.2), .052, .056, 8),
                section(base + direction * .035, direction, (0, -1, -.2), .054, .060, 8)], "skin", colors=lambda i, j: "skin_dk" if j % 3 == 0 else None)
    # Shirt collar.
    collar = [section(neck.lerp(spine[-2], .30), direction, (0, -1, -.3), .078, .076, 8), section(neck.lerp(base, .30), direction, (0, -1, -.3), .070, .074, 8),
              section(neck.lerp(base, .28), direction, (0, -1, -.3), .062, .066, 8)]
    torso.loft(collar, "shirt", caps=(False, False))
    parts["torso"] = torso
    torso.bm.normal_update()
    chest = [f for f in torso.bm.faces if f.normal.y < -.35 and f[torso.color] == kit.NAMES.index("shirt")]
    middle = spine[3].lerp(spine[4], .35)
    if stained:
        splash(torso, chest, middle.x + .01, middle.z, .95)

    legs = Part()
    trousers(legs, p["leg_r"], knees[0], 3, True, 1 if stained else 1.3)
    trousers(legs, p["leg_l"], knees[1], 8, False, 1 if stained else 1.3)
    shoe(legs, p["leg_r"][2], *p["foot_r"])
    shoe(legs, p["leg_l"][2], *p["foot_l"])
    parts["legs"] = legs

    arms = Part()
    rng = random.Random(5)
    for key, pole_key, palm_key, sign in (("arm_r", "pole_r", "palm_r", -1), ("arm_l", "pole_l", "palm_l", 1)):
        joints, pole = p[key], V(p[pole_key])
        fold = lambda k: [1 + rng.uniform(-k, k) for _ in range(6)]
        sleeve = [(-.10, .066, .068), (.15, .072, .074, fold(.04)), (.60, .061, .063, fold(.05)), (.92, .056, .058, fold(.05)), (1.10, .056, .058, fold(.05)),
                                  (1.36, .054, .056, fold(.05)), (1.52, .061, .062, fold(.12))]
        if short_sleeves:
            sleeve = sleeve[:2] + [(.50, .070, .072, fold(.04)), (.66, .074, .076, fold(.06)), (.70, .072, .074)]
        limb(arms, joints, pole, sleeve, "shirt", colors=lambda i, j: "shirt_dk" if i == len(sleeve) - 2 else None)
        upper = [(.55, .046, .048), (.92, .042, .044), (1.08, .043, .044)] if short_sleeves else []
        limb(arms, joints, pole, upper + [(1.25, .040, .042), (1.62, .046, .045), (1.80, .039, .038), (1.99, .033, .027)], "skin",
             colors=lambda i, j: "skin_dk" if j in (0, 5) else None)
        elbow, wrist = V(joints[1]), V(joints[2])
        if stained:
            arms.bm.normal_update()
            spot = elbow.lerp(wrist, .72)
            near = [f for f in arms.bm.faces if f.normal.x * sign > .15 and (f.calc_center_median() - spot).length < .11
                    and f[arms.color] in (kit.NAMES.index("skin"), kit.NAMES.index("skin_dk"))]
            splash(arms, near, spot.y, spot.z, .42, "flesh", "X")
        hand(arms, wrist, V(p.get("reach_r" if sign < 0 else "reach_l", wrist - elbow)), p[palm_key], sign, p["curl"][0 if sign < 0 else 1], p["spread"])
    parts["arms"] = arms

    skull = head(**face)
    yaw, roll, pitch = p["look"][2], p["look"][1], p["look"][0]
    m = Matrix.Translation(p["head"]) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, "Y") @ \
        Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Diagonal((1.18, 1.18, 1.18, 1)) @ Matrix.Translation((0, -.022, -.055))
    whole = Part()
    whole.add(skull, m)
    if hatted:
        whole.add(hat(), m @ Matrix.Translation((0, -.002, .200)) @ Matrix.Rotation(math.radians(-7), 4, "X") @ Matrix.Rotation(math.radians(-6), 4, "Y") @ Matrix.Translation((0, 0, -.204)))
    parts["head"] = whole
    p["head_matrix"] = m
    return parts


def waist(pose, u, out=.010):
    """Point on the front of the waistband; u runs from -1 to 1."""
    p = POSES[pose]
    a, b = V(p["spine"][0]), V(p["spine"][1])
    up = (b - a).normalized()
    front = Matrix.Rotation(math.radians(p["twist"][1]), 3, "Z") @ V(p["lean"][1])
    side = up.cross(front).normalized()
    side = side if side.x > 0 else -side
    front = (front - up * front.dot(up)).normalized()
    angle = u * math.radians(74)
    return b - up * .012 + side * math.sin(angle) * (.160 + out) + front * math.cos(angle) * (.118 + out)


# -- ruana --------------------------------------------------------------------
def simulate():
    """Drop a slit square of cloth on the rest pose and carry it into the lunge.

    Returns {pose: {(i, j, flank): position}} for every simulated vertex.
    """
    scene = bpy.context.scene
    bodies = {}
    for pose in ("rest", "lunge"):
        merged = Part()
        for name, part in body(pose, stained=False).items():
            if name != "head":
                merged.add(part)
        bodies[pose] = [v.co.copy() for v in merged.bm.verts]
        if pose == "rest":
            mesh = bpy.data.meshes.new("dummy")
            bmesh.ops.triangulate(merged.bm, faces=merged.bm.faces[:])
            merged.bm.to_mesh(mesh)
    dummy = bpy.data.objects.new("dummy", mesh)
    scene.collection.objects.link(dummy)
    dummy.shape_key_add(name="Basis")
    key = dummy.shape_key_add(name="lunge")
    for i, co in enumerate(bodies["lunge"]):
        key.data[i].co = co
    settle, move, end = 45, 95, 140
    for frame, value in ((settle, 0), (move, 1)):
        key.value = value
        key.keyframe_insert("value", frame=frame)
    dummy.modifiers.new("hit", "COLLISION")
    dummy.collision.thickness_outer = .022
    dummy.collision.thickness_inner = .10
    dummy.collision.cloth_friction = 12

    half = CLOTH // 2
    index, verts, faces = {}, [], []
    for i in range(CLOTH + 1):
        for j in range(CLOTH + 1):
            x, y = (i - half) * UNIT, (j - half) * UNIT
            if abs(i - half) < HOLE and abs(j - half) < HOLE:
                continue
            # The front (y < 0) is open, so the centre line has two edges.
            for flank in ((-1, 1) if i == half and j < half else (0,)):
                index[i, j, flank] = len(verts)
                verts.append((x + flank * .004, y + .01, 1.475 - .10 * max(0, (abs(x) - .16)) - .02 * abs(y)))

    def at(i, j, right):
        return index.get((i, j, 0), index.get((i, j, 1 if right else -1)))

    for i in range(CLOTH):
        for j in range(CLOTH):
            quad = [at(i, j, i >= half), at(i + 1, j, i >= half), at(i + 1, j + 1, i >= half), at(i, j + 1, i >= half)]
            if None not in quad:
                faces.append(quad)
    mesh = bpy.data.meshes.new("cloth")
    mesh.from_pydata(verts, [], faces)
    cloth = bpy.data.objects.new("cloth", mesh)
    scene.collection.objects.link(cloth)
    # The neck opening rides on the collar; everything else is free.
    rim = {k: n for k, n in index.items() if max(abs(k[0] - half), abs(k[1] - half)) == HOLE}
    pins = cloth.vertex_groups.new(name="pin")
    pins.add(list(rim.values()), 1.0, "REPLACE")
    cloth.shape_key_add(name="Basis")
    carried = cloth.shape_key_add(name="lunge")

    def on_collar(pose, i, j):
        spine, twist = [V(s) for s in POSES[pose]["spine"]], POSES[pose]["twist"][4]
        up = (spine[5] - spine[3]).normalized()
        side = (up.cross(Matrix.Rotation(math.radians(twist), 3, "Z") @ V((0, 1, 0)))).normalized() * -1
        side = side if side.x > 0 else -side
        back = up.cross(side).normalized()
        a = math.atan2(j - half, i - half)
        return spine[4].lerp(spine[5], .92) + side * (.104 * math.cos(a)) + back * (.098 * math.sin(a)) + up * (.004 + .022 * math.sin(a))

    basis = cloth.data.shape_keys.key_blocks["Basis"]
    for (i, j, flank), n in rim.items():
        offset = V((flank * .004, 0, 0))
        basis.data[n].co = on_collar("rest", i, j) + offset
        carried.data[n].co = on_collar("lunge", i, j) + offset
    for frame, value in ((settle, 0), (move, 1)):
        carried.value = value
        carried.keyframe_insert("value", frame=frame)
    mod = cloth.modifiers.new("cloth", "CLOTH")
    s = mod.settings
    s.quality = 8
    s.vertex_group_mass = "pin"
    s.mass = .45
    s.tension_stiffness = s.compression_stiffness = 30
    s.shear_stiffness = 12
    s.bending_stiffness = 9
    s.air_damping = 1.5
    mod.collision_settings.collision_quality = 4
    mod.collision_settings.distance_min = .030
    mod.collision_settings.use_self_collision = True
    mod.collision_settings.self_distance_min = .010
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, end
    scene.frame_start, scene.frame_end = 1, end
    # The apron hangs from the waistband and is only ever pushed by the legs.
    across, down, cell = APRON
    sheet = [waist("rest", (i / across * 2 - 1)) for i in range(across + 1)]
    verts = [p + V((0, -.004 * j, -cell * j)) for j in range(down + 1) for p in sheet]
    faces = [(j * (across + 1) + i, j * (across + 1) + i + 1, (j + 1) * (across + 1) + i + 1, (j + 1) * (across + 1) + i) for j in range(down) for i in range(across)]
    mesh = bpy.data.meshes.new("apron")
    mesh.from_pydata(verts, [], faces)
    bib = bpy.data.objects.new("apron", mesh)
    scene.collection.objects.link(bib)
    bib.vertex_groups.new(name="pin").add(list(range(across + 1)), 1.0, "REPLACE")
    bib.shape_key_add(name="Basis")
    moved = bib.shape_key_add(name="lunge")
    for i in range(across + 1):
        moved.data[i].co = waist("lunge", i / across * 2 - 1)
    for frame, value in ((settle, 0), (move, 1)):
        moved.value = value
        moved.keyframe_insert("value", frame=frame)
    fall = bib.modifiers.new("cloth", "CLOTH")
    fall.settings.quality = 8
    fall.settings.vertex_group_mass = "pin"
    fall.settings.mass = .3
    fall.settings.bending_stiffness = 6
    fall.settings.air_damping = 2
    fall.collision_settings.distance_min = .004
    fall.point_cache.frame_start, fall.point_cache.frame_end = 1, end
    result = {}
    for frame in range(1, end + 1):
        scene.frame_set(frame)
        if frame % 15 == 0 and "ZP_DEBUG" in os.environ:
            shape = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            zs = sorted(v.co.z for v in shape.vertices)
            print("NOTE", frame, [round(zs[int((len(zs) - 1) * k)], 2) for k in (0, .1, .5, .9, 1)])
        pose = {settle: "rest", end: "lunge"}.get(frame)
        if pose:
            shape = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            result[pose] = {k: shape.vertices[n].co.copy() for k, n in index.items()}
            shape = bib.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            result[pose]["apron"] = [[shape.vertices[j * (across + 1) + i].co.copy() for i in range(across + 1)] for j in range(down + 1)]
    scene.frame_set(1)
    for obj in (dummy, cloth, bib):
        bpy.data.objects.remove(obj, do_unlink=True)
    return result


def ruana(points):
    """Coarse double-sided blanket whose edges follow the woven stripes."""
    part = Part()
    half = CLOTH // 2
    cols, colors = [half], []
    for width, color in STRIPES:
        cols.append(cols[-1] + width)
        colors.append(color)
    cols, colors = [c for c in cols if c <= CLOTH], colors[:sum(1 for c in cols if c <= CLOTH) - 1]
    if cols[-1] != CLOTH:
        cols.append(CLOTH)
    grid = {}

    def corner(i, j, right):
        for flank in (0, 1 if right else -1):
            if (i, j, flank) in points:
                key = (i, j, flank)
                if key not in grid:
                    grid[key] = part.bm.verts.new(points[key])
                return grid[key]
        return None

    for right in (True, False):
        lines = cols if right else [CLOTH - c for c in cols]
        for n in range(len(lines) - 1):
            a, b = lines[n], lines[n + 1]
            # The hole is narrower than a stripe grid line, so clamp to its rim.
            for r in range(len(ROWS) - 1):
                j0, j1 = ROWS[r], ROWS[r + 1]
                quad = [corner(a, j0, right), corner(b, j0, right), corner(b, j1, right), corner(a, j1, right)]
                if None in quad:
                    continue
                if not right:
                    quad.reverse()
                face = part.bm.faces.new(quad)
                part.paint([face], colors[n])
    part.bm.normal_update()
    up = sum((f.normal.z * f.calc_area() for f in part.bm.faces))
    if up < 0:
        bmesh.ops.reverse_faces(part.bm, faces=part.bm.faces[:])
    part.bm.normal_update()
    # Thickness: an inner copy joined by a rim. Split into triangles first, or
    # the two layers would fold along opposite diagonals and cross.
    bmesh.ops.triangulate(part.bm, faces=part.bm.faces[:], quad_method="SHORT_EDGE")
    part.bm.normal_update()
    faces = part.bm.faces[:]
    rim = [e for e in part.bm.edges if len(e.link_faces) == 1]
    inner = {v: part.bm.verts.new(v.co - v.normal * .012) for v in part.bm.verts[:]}
    for f in faces:
        part.paint([part.bm.faces.new([inner[v] for v in reversed(f.verts)])], "wool_dk")
    for e in rim:
        f = e.link_faces[0]
        loop = next(l for l in f.loops if l.edge == e)
        a, b = loop.vert, loop.link_loop_next.vert
        part.paint([part.bm.faces.new([b, a, inner[a], inner[b]])], "wool_dk")
    # Fringe on the front and back hems.
    rng = random.Random(4)
    for right in (True, False):
        lines = cols if right else [CLOTH - c for c in cols]
        for j, step in ((0, 5), (CLOTH, CLOTH - 4)):
            for n in range(len(lines) - 1):
                a, b = corner(lines[n], j, right), corner(lines[n + 1], j, right)
                u, w = corner(lines[n], step, right), corner(lines[n + 1], step, right)
                if None in (a, b, u, w):
                    continue
                count = max(1, round(abs(lines[n + 1] - lines[n]) * .75))
                for k in range(count):
                    p, q = a.co.lerp(b.co, (k + .2) / count), a.co.lerp(b.co, (k + .8) / count)
                    fall = ((a.co - u.co).normalized() + (b.co - w.co).normalized() + V((0, 0, -1.2))).normalized()
                    tip = (p + q) / 2 + fall * rng.uniform(.045, .065)
                    n0 = a.normal * .006
                    side = (q - p) * .24
                    part.loft([[p, q, (p + q) / 2 - n0 * 2], [tip - side, tip + side, tip - n0]], "wool_lt")
    return part


def splash(part, faces, x, z, size, color="blood", axis="Y"):
    """Paint an irregular stain made of convex shards, projected along an axis."""
    shards = [[(-.05, .06), (.03, .085), (.062, .02), (.02, -.05), (-.045, -.03)], [(-.02, .0), (.05, .02), (.035, -.13), (.012, -.15)],
              [(-.075, .035), (-.03, .05), (-.035, -.08), (-.055, -.09)], [(.045, .06), (.10, .085), (.085, .045)],
              [(-.10, -.02), (-.085, .0), (-.08, -.035)], [(.075, -.04), (.095, -.03), (.09, -.075)]]
    for shard in shards:
        live = [f for f in part.bm.faces if f.is_valid and f[part.color] != kit.NAMES.index(color) and f in set(faces)] or faces
        part.cut([f for f in live if f.is_valid], [(x + a * size, z + b * size) for a, b in shard], axis)
        hit = [f for f in part.bm.faces if f[part.mark] == 1]
        faces = [f for f in part.bm.faces if f[part.mark]]
        part.paint(hit, color)


def apron(pose, sheet):
    """Waist apron: tied band, patch pocket and a stained, shaped skirt."""
    part = Part()
    cols, rows = [0, 2, 4, 6, 8, 10, 12], [0, 3, 6, 9, 12, 14]
    # Taper the top and round the lower corners.
    grid = [[sheet[j][i].copy() for i in cols] for j in rows]
    for side, inner in ((0, 1), (-1, -2)):
        grid[-1][side] = grid[-1][side].lerp(grid[-2][inner], .55)
    faces = part.loft(grid, "apron", closed=False)
    part.bm.normal_update()
    if sum(f.normal.y for f in faces) > 0:
        bmesh.ops.reverse_faces(part.bm, faces=faces)
    part.bm.normal_update()
    centre = grid[2][3]
    splash(part, faces, centre.x - .02, centre.z + .01, .95)
    front = [f for f in part.bm.faces]
    bmesh.ops.triangulate(part.bm, faces=front, quad_method="SHORT_EDGE")
    part.bm.normal_update()
    lining = {v: part.bm.verts.new(v.co - v.normal * .007) for v in part.bm.verts[:]}
    for f in part.bm.faces[:]:
        part.paint([part.bm.faces.new([lining[v] for v in reversed(f.verts)])], "shirt_dk")
    for e in [e for e in part.bm.edges if len(e.link_faces) == 1 and e.verts[0] in lining and e.verts[1] in lining]:
        loop = e.link_faces[0].loops[0]
        loop = next(l for l in e.link_faces[0].loops if l.edge == e)
        a, b = loop.vert, loop.link_loop_next.vert
        part.paint([part.bm.faces.new([b, a, lining[a], lining[b]])], "shirt_dk")
    # Band right round the waist, knotted at the back.
    p = POSES[pose]
    low, high = V(p["spine"][0]), V(p["spine"][1])
    up = (high - low).normalized()
    pole = Matrix.Rotation(math.radians(p["twist"][1]), 3, "Z") @ V(p["lean"][1])
    band = [section(high + up * z, up, pole, .160 + o, .118 + o, 10) for z, o in ((-.026, .008), (-.022, .020), (.016, .020), (.020, .006))]
    part.loft(band, "wool_lt", caps=(False, False))
    front = (pole - up * pole.dot(up)).normalized()
    knot = high - front * .142
    part.box((.05, .035, .04), knot, "wool_lt", .010)
    for s in (-1, 1):
        a = knot + V((s * .012, .008, -.01))
        tip = a + V((s * .060, .030, -.17))
        part.loft([[a + V((-.010, 0, 0)), a + V((.010, 0, 0)), a + V((0, .010, 0))], [tip + V((-.016, 0, 0)), tip + V((.016, 0, 0)), tip + V((0, .008, 0))]], "wool_lt")
    return part


def build(pose, cloth, name="zombie_ruana"):
    root = kit.empty(name)
    objects = [root]
    parts = body(pose)
    parts["apron"] = apron(pose, cloth[pose]["apron"])
    parts["ruana"] = ruana(cloth[pose])
    for label, part in parts.items():
        objects.append(part.finish(f"{name}_{label}", root))
    return objects


VIEWS = {
    "front": ((1.35, -3.3, 1.15), (.0, -.12, .84), 58),
    "scene": ((.33, -4.53, 1.5), (0, -.3, .86), 60),
    "left": ((-2.6, -2.9, 1.35), (.0, -.12, .85), 50),
    "side": ((4.2, -.3, 1.1), (0, -.12, .85), 55),
    "back": ((-1.9, 3.4, 1.7), (0, .0, .85), 50),
    "face": ((.35, -1.55, 1.42), (.03, -.40, 1.38), 60),
    "face2": ((-.95, -1.25, 1.36), (.0, -.40, 1.38), 60),
    "hands": ((.9, -1.9, 1.5), (.05, -.70, 1.20), 60),
}
REST = {
    "front": ((1.2, -3.9, 1.35), (0, 0, .92), 50),
    "face": ((.3, -1.3, 1.62), (0, -.05, 1.63), 60),
    "side": ((4.2, -.3, 1.1), (0, 0, .92), 50),
    "back": ((-1.9, 3.4, 1.7), (0, .0, .9), 50),
}

if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    cloth = simulate()
    if wanted and wanted[0] == "look":
        views, pose, table = wanted[2:], "lunge", VIEWS
        if views[0] == "rest":
            views, pose, table = views[1:], "rest", REST
        objects = build(pose, cloth)
        print("STATS", kit.stats(objects))
        for obj in objects[1:]:
            print("STATS", obj.name, kit.stats([obj])[0])
        kit.stage()
        for view in views:
            kit.shoot(os.path.join(wanted[1], f"zombie_{view}.png"), *table[view], samples=24, size=(900, 900))
    else:
        for pose, name in (("rest", "zombie_ruana_rest"), ("lunge", "zombie_ruana")):
            kit.reset()
            objects = build(pose, cloth, name)
            print("STATS", kit.stats(objects))
            kit.save_blend(name)
            print("EXPORT", kit.export(name, objects))
