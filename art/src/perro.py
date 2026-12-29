"""The dog of the block: a brown and white mongrel, one skinned mesh on its own bones.

Looks at -Y, stands on the origin, about half a metre at the shoulder. Clips at 60
frames a second: idle, walk, sit, wag.

Run: Blender --background --factory-startup --python perro.py [-- look DIR SHOT... | -- preview]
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
import padre
from kit import Part
from padre import X, Y, Z, aim, keyed, rot, smooth, swell, wave

V = Vector
FPS = padre.FPS
TONES = {"fur": "9C6237", "fur_dk": "7C4A28", "fur_lt": "BC8250", "coat": "F4EEE1", "coat_dk": "DCD2C0", "tongue": "E2838A", "ear_in": "D6A08A", "eye": "3A2214"}

SIDES = {"l": 1, "r": -1}
MIDDLE = {"hips": (0, .170, .430), "spine": (0, .030, .440), "chest": (0, -.110, .440), "neck": (0, -.225, .470), "head": (0, -.330, .612), "jaw": (0, -.405, .590),
          "tail_1": (0, .258, .455), "tail_2": (0, .330, .535), "tail_3": (0, .318, .625)}
PAIRED = {"ear": (.046, -.342, .698), "arm": (.066, -.200, .370), "forearm": (.070, -.148, .245), "hand": (.070, -.195, .072),
          "thigh": (.062, .180, .400), "shin": (.074, .108, .268), "hock": (.068, .236, .148), "paw": (.068, .216, .042)}
JOINTS = {**{n: V(q) for n, q in MIDDLE.items()}, **{f"{n}.{s}": V((q[0] * k, q[1], q[2])) for n, q in PAIRED.items() for s, k in SIDES.items()}}
UP = {"spine": "hips", "chest": "spine", "neck": "chest", "head": "neck", "jaw": "head", "tail_1": "hips", "tail_2": "tail_1", "tail_3": "tail_2",
      "ear": "head", "arm": "chest", "forearm": "arm", "hand": "forearm", "thigh": "hips", "shin": "thigh", "hock": "shin", "paw": "hock"}
PARENT = {n: None if n == "hips" else (lambda up: f"{up}.{n[-1]}" if up in PAIRED else up)(UP[n.partition(".")[0]]) for n in JOINTS}
BONES = list(JOINTS)
TAILS = {"hips": (0, -.14, .01), "spine": (0, -.14, 0), "chest": (0, -.115, .03), "neck": (0, -.105, .14), "head": (0, -.12, .02), "jaw": (0, -.10, -.01), "tail_3": (0, -.06, .08),
         "ear": (0, 0, .07), "hand": (0, -.05, -.05), "paw": (0, -.06, -.02)}


def armature():
    data = bpy.data.armatures.new("perro")
    rig = bpy.data.objects.new("perro", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, at in JOINTS.items():
        bone, stem = data.edit_bones.new(name), name.partition(".")[0]
        bone.head = at
        child = next((c for c in BONES if PARENT[c] == name), None)
        bone.tail = at + V(TAILS[stem]) if stem in TAILS else JOINTS[child]
        if PARENT[name]:
            bone.parent = data.edit_bones[PARENT[name]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    return rig


# -- shape ----------------------------------------------------------------------------
def cute(q):
    """The head as it is drawn, made larger and with a shorter muzzle."""
    q = V((q.x, q.y if q.y > -.430 else -.430 + (q.y + .430) * .80, q.z))
    return SKULL + (q - SKULL) * 1.13 + SINK


SKULL, SINK = V(MIDDLE["head"]), V((0, .012, -.026))        # a short neck


def grown(part):
    for v in part.bm.verts:
        v.co = cute(v.co)
    return part


for name in ("jaw", "ear.l", "ear.r", "head"):
    JOINTS[name] = cute(JOINTS[name])


def ring(centre, along, w, h, sides=10, flat=1.0, angles=None):
    """Oval across a direction that lies in the plane of the body; the first point looks up, or ahead on a leg."""
    along = V(along).normalized()
    up = along.cross(X).normalized()
    out = []
    for i in range(sides):
        a = math.radians(angles[i]) if angles else math.tau * i / sides
        k = math.cos(a)
        out.append(V(centre) + X * (math.sin(a) * w) + up * (k * h * (flat if k < 0 else 1)))
    return out


def chain(names, blend):
    """Weights along a limb: each joint hands over to the next bone within `blend` metres."""
    points = [JOINTS[n] for n in names]
    turns = []
    for k in range(1, len(points)):
        a = (points[k] - points[k - 1]).normalized()
        b = (points[k + 1] - points[k]).normalized() if k + 1 < len(points) else a
        turns.append((points[k], (a + b).normalized()))

    def weights(q):
        left, out = 1.0, {}
        for name, (at, way) in zip(names, turns):
            past = smooth(-blend, blend, (q - at).dot(way))
            out[name] = left * (1 - past)
            left *= past
        out[names[-1]] = left
        return out
    return weights


def skin_trunk(q):
    a, b = 1 - smooth(.04, .16, q.y), 1 - smooth(-.13, -.01, q.y)
    out = {"hips": 1 - a, "spine": a * (1 - b), "chest": b}
    up = smooth(-.215, -.285, q.y) * smooth(.40, .47, q.z)
    return {**{n: w * (1 - .6 * up) for n, w in out.items()}, "neck": .6 * up}


def trunk():
    p = Part()
    rows = [(.292, .432, .030, .034), (.262, .424, .070, .070), (.200, .414, .090, .088), (.120, .416, .086, .080), (.030, .420, .078, .076), (-.060, .408, .090, .096), (-.160, .398, .098, .114), (-.232, .404, .086, .106), (-.286, .424, .048, .064)]

    def tone(i, j):
        top = j in (0, 9, 1, 8) or j in (2, 7) and i not in (0, 5)
        if i in (0, 1, 2, 3, 4, 5) and top:
            return "fur_dk" if j in (0, 9) else "fur"
        return "coat_dk" if j in (4, 5) else None
    p.loft([ring((0, y, z), (0, -1, 0), w, h) for y, z, w, h in rows], "coat", colors=tone)
    return p


def neck():
    p = Part()
    way = V((0, -.62, .78))
    p.loft([ring((0, y, z), way, w, h, 8) for y, z, w, h in ((-.170, .425, .074, .086), (-.232, .484, .070, .080), (-.284, .545, .064, .070), (-.322, .592, .056, .060))], "coat", colors=lambda i, j: "fur" if j in (0, 7) and i else None)
    # Red collar with a tag.
    p.loft([ring((0, y, z), way, w, h, 8) for y, z, w, h in ((-.262, .522, .062, .070), (-.262, .522, .070, .078), (-.280, .545, .068, .075), (-.280, .545, .058, .066))], "zocalo_red", caps=(False, False))
    p.lathe([(0, -.003), (.013, -.003), (.013, .003), (0, .003)], 6, (0, -.332, .486), "yellow", axis="Y")
    return p


def skin_neck(q):
    t = smooth(-.215, -.255, q.y) if q.z < .5 else 1
    return {"chest": 1 - t, "neck": t} if q.z < .555 else {"neck": 1 - smooth(.555, .615, q.z), "head": smooth(.555, .615, q.z)}


def head():
    p = Part()
    rows = [(-.300, .628, .034, .032), (-.325, .640, .056, .054), (-.370, .646, .066, .064), (-.408, .643, .063, .060), (-.434, .632, .050, .046), (-.452, .620, .037, .031), (-.500, .612, .032, .026), (-.526, .610, .024, .021)]

    def tone(i, j):
        if i >= 4:
            return None
        if j in (0, 9) and i >= 1:
            return None                      # the white blaze
        return "coat" if j in (4, 5) else "fur_dk" if i == 0 else "fur"
    p.loft([ring((0, y, z), (0, -1, 0), w, h, angles=(0, 13 + 3 * i, 58, 102, 142, 180, 218, 258, 302, 347 - 3 * i)) for i, (y, z, w, h) in enumerate(rows)], "coat", colors=tone)
    p.box((.032, .024, .021), (0, -.529, .625), "ink", .006)
    for s in (1, -1):
        # Round eyes with a glint, the lid and a light brow that gives him his look.
        c, out = V((.0425 * s, -.4250, .6620)), V((.60 * s, -.78, .16)).normalized()
        across = Z.cross(out).normalized()
        up = out.cross(across)
        disc = lambda r, o, n=8, dx=0.0, dz=0.0, k=1.0: [c + out * o + across * (dx + r * math.cos(math.tau * (i + .5) / n)) + up * (dz + r * k * math.sin(math.tau * (i + .5) / n)) for i in range(n)]
        p.loft([disc(.0145, -.006), disc(.0135, .0030)], "ink", caps=(False, True))
        p.face(disc(.0098, .0036), "eye")
        p.face(disc(.0034, .0042, 5, -.0030 * s, .0042), "white_eye" if "white_eye" in kit.NAMES else "coat")
        p.loft([[c + across * (t * .0165) + up * (.0070 + .0085 * (1 - t * t) + dz) + out * o for dz, o in ((0, -.006), (0, .0050), (.0060, .0030), (.0065, -.006))] for t in (-1, -.4, .4, 1)], "fur_dk")
        p.box((.019, .010, .010), (.0330 * s, -.4170, .6880), "fur_lt", .003, turn=Matrix.Rotation(math.radians(-16 * s), 3, "Y"))
        # Line of the mouth, turned up at the end.
        path = [V((.012 * s, -.526, .5965)), V((.0315 * s, -.500, .5935)), V((.0400 * s, -.455, .5975)), V((.0470 * s, -.436, .6080))]
        p.sweep([(-.0022, 0), (0, -.0022), (.0022, 0), (0, .0022)], path, "ink")
    return p


def jaw():
    p = Part()
    p.loft([ring((0, y, z), (0, -1, 0), w, h, 6) for y, z, w, h in ((-.400, .588, .036, .014), (-.450, .584, .030, .013), (-.495, .583, .024, .011), (-.512, .585, .015, .007))], "coat", colors=lambda i, j: "ink" if j in (0, 5) else "coat_dk")
    # The tongue lies in the mouth and shows when the jaw drops.
    p.loft([[V((x, y, z)) for x, z in ((-w, h), (w, h), (w, h + .005), (-w, h + .005))] for y, w, h in ((-.420, .016, .5930), (-.470, .018, .5925), (-.505, .017, .5900), (-.522, .010, .5830))], "tongue")
    return p


def ear(side):
    """Half pricked, with the tip folded forwards."""
    p, s = Part(), SIDES[side]
    rows = [((.020, -.326, .690), (.064, -.360, .676), .010), ((.033, -.334, .720), (.076, -.356, .708), .011), ((.050, -.346, .738), (.084, -.360, .730), .009), ((.066, -.374, .730), (.094, -.382, .718), .007), ((.082, -.396, .696), (.088, -.398, .694), .003)]
    rings = []
    for (ax, ay, az), (bx, by, bz), t in rows:
        a, b = V((ax * s, ay, az)), V((bx * s, by, bz))
        n = (b - a).cross(Z).normalized() * t * s
        rings.append([a, (a + b) / 2 - n, b, (a + b) / 2 + n])
    p.loft(rings, "fur_dk", colors=lambda i, j: "ear_in" if i < 1 and j in (2, 3) else "fur" if i >= 2 else None)
    return p


def tail():
    p = Part()
    path = [V(q) for q in ((0, .240, .440), (0, .285, .480), (0, .326, .535), (0, .336, .585), (0, .318, .630), (0, .280, .660), (0, .245, .664))]
    size = (.024, .026, .030, .032, .031, .022, .004)
    p.loft([ring(q, path[min(i + 1, 6)] - path[max(i - 1, 0)], r, r, 6) for i, (q, r) in enumerate(zip(path, size))], "coat", colors=lambda i, j: None if i >= 3 else "fur_dk" if j in (0, 5) else "fur")
    return p


def foreleg(side):
    p, s = Part(), SIDES[side]
    a, b, c = (JOINTS[f"{n}.{side}"] for n in ("arm", "forearm", "hand"))
    rows = [(a + V((-.012 * s, -.006, .060)), .030, .046), (a + V((0, -.004, .010)), .042, .062), (a.lerp(b, .62), .038, .048), (b + V((0, .004, -.012)), .029, .034), (b.lerp(c, .5), .023, .026), (c + V((0, .002, .012)), .022, .025), (c + V((0, -.004, -.016)), .021, .023)]
    p.loft([ring(q, (0, 0, -1), w, h, 6) for q, w, h in rows], "coat", colors=lambda i, j: "fur" if i <= 1 and (j in (1, 2) if s > 0 else j in (3, 4)) else "coat_dk" if j in (0, 5) and i > 2 else None)
    foot(p, c + V((0, -.014, -c.z)), .026)
    return p


def foot(p, at, w):
    p.loft([[at + V((x, y, z)) for x, y, z in ((-w * k, .026, h), (w * k, .026, h), (w * k * 1.1, -.010, h), (w * k, -.044 * j, h), (w * k * .4, -.056 * j, h), (-w * k * .4, -.056 * j, h), (-w * k, -.044 * j, h), (-w * k * 1.1, -.010, h))] for k, h, j in ((.92, 0, .96), (1.04, .010, 1.04), (1.0, .030, .98), (.70, .046, .55))], "coat")
    for x in (-.010, .010):
        p.box((.0024, .012, .024), at + V((x, -.0545, .018)), "coat_dk")


def hindleg(side):
    p, s = Part(), SIDES[side]
    a, b, c, d = (JOINTS[f"{n}.{side}"] for n in ("thigh", "shin", "hock", "paw"))
    way = lambda u, v: (v - u).normalized()
    p.loft([ring(a + V((.002 * s, .010, .044)), (0, -.2, -1), .038, .058, 6), ring(a + V((.012 * s, .000, -.030)), (0, -.3, -1), .052, .086, 6), ring(b + V((.004 * s, .020, .026)), (0, -.1, -1), .043, .060, 6), ring(b.lerp(c, .34) + V((0, .002, -.004)), way(b, c), .034, .040, 6),
            ring(b.lerp(c, .74), way(b, c), .026, .029, 6), ring(c + V((0, .002, -.004)), (0, .3, -1), .025, .030, 6), ring(c.lerp(d, .55), way(c, d), .022, .024, 6), ring(d + V((0, 0, .006)), way(c, d), .023, .024, 6)], "coat",
           colors=lambda i, j: "fur" if i <= 1 and (j in (0, 1, 2) if s > 0 else j in (3, 4, 5)) else "coat_dk" if i >= 3 and j in (2, 3) else None)
    foot(p, d + V((0, -.012, -d.z)), .025)
    return p


def build():
    lucia.mix(TONES)
    lucia.colours()
    rig = armature()
    parts = [(trunk(), skin_trunk), (neck(), skin_neck), (grown(head()), lambda q: {"head": 1}), (grown(jaw()), lambda q: {"jaw": 1}), (tail(), chain(("tail_1", "tail_2", "tail_3"), .035))]
    for side in SIDES:
        parts += [(grown(ear(side)), (lambda n: lambda q: {n: smooth(.695, .735, q.z), "head": 1 - smooth(.695, .735, q.z)})(f"ear.{side}")),
                  (foreleg(side), chain([f"{n}.{side}" for n in ("arm", "forearm", "hand")], .030)), (hindleg(side), chain([f"{n}.{side}" for n in ("thigh", "shin", "hock", "paw")], .028))]
    body = lucia.merge([lucia.bind(part.finish(f"part_{n}"), weigh, rig) for n, (part, weigh) in enumerate(parts)], "perro_mesh")
    rig["walk_speed"] = SPEEDS["walk"]
    return rig, body


# -- movement -------------------------------------------------------------------------------
SPEEDS = {"walk": .75}


class Pose:
    """World rotations of every bone relative to the standing dog."""

    def __init__(self):
        self.turn = {b: Matrix.Identity(3) for b in BONES}
        self.hips = JOINTS["hips"].copy()
        self.short = 0.0

    def place(self, bone):
        up = PARENT[bone]
        return self.place(up) + self.turn[up] @ (JOINTS[bone] - JOINTS[up]) if up else self.hips

    def back(self, hips, spine, chest, neck, head, jaw=0.0, ears=0.0, perk=0.0):
        self.turn.update(hips=hips, spine=spine, chest=chest, neck=neck, head=head, jaw=head @ rot(X, jaw))
        for side, s in SIDES.items():
            self.turn[f"ear.{side}"] = head @ rot(X, ears) @ rot(Y, perk * s)

    def tail(self, lift, side, curl=0.0):
        """Degrees; positive `lift` raises it, `side` swings it, more towards the tip."""
        for n, k in (("tail_1", 1), ("tail_2", 1.7), ("tail_3", 2.3)):
            self.turn[n] = self.turn["hips"] @ rot(X, lift + curl * (k - 1)) @ rot(Z, side * k)

    def two(self, top, mid, end, target, front):
        """Bend two bones so that the last joint reaches the target."""
        start = self.place(top)
        a, b, c = JOINTS[top], JOINTS[mid], JOINTS[end]
        la, lb, reach = (b - a).length, (c - b).length, target - start
        limit = (la + lb) * .9985
        if reach.length > limit:
            self.short = max(self.short, reach.length - limit)
            reach = reach.normalized() * limit
        d, way = reach.length, reach.normalized()
        cos = max(-1, min(1, (la * la + d * d - lb * lb) / (2 * la * d)))
        pole = (V(front) - way * V(front).dot(way)).normalized()
        knee = start + way * (la * cos) + pole * (la * math.sqrt(max(0, 1 - cos * cos)))
        rest = (c - a).normalized()
        plain = (b - a - rest * (b - a).dot(rest)).normalized()
        self.turn[top] = aim(knee - start, pole) @ aim(b - a, plain).transposed()
        self.turn[mid] = aim(start + reach - knee, pole) @ aim(c - b, plain).transposed()

    def fore(self, side, y, lift=0.0, pitch=0.0, x=0.0):
        """Front paw at `y`; `pitch` tips it over its toes."""
        name, s = f"hand.{side}", SIDES[side]
        rest = JOINTS[name]
        toe = V((0, -.052, -rest.z + .004))
        turn = rot(X, pitch)
        wrist = V((rest.x + x * s, y, rest.z + lift)) + toe - turn @ toe
        self.two(f"arm.{side}", f"forearm.{side}", name, wrist, (0, 1, .1))
        self.turn[name] = turn

    def hind(self, side, y, lift=0.0, lean=0.0, pitch=0.0, x=0.0, knee=(.25, .15)):
        """Hind paw at `y`; `lean` tilts the bone above it forwards."""
        s, paw, hock = SIDES[side], JOINTS[f"paw.{side}"], JOINTS[f"hock.{side}"]
        toe, turn = V((0, -.056, -paw.z + .004)), rot(X, pitch)
        at = V((paw.x + x * s, y, paw.z + lift)) + toe - turn @ toe
        self.turn[f"hock.{side}"], self.turn[f"paw.{side}"] = rot(X, lean), turn
        self.two(f"thigh.{side}", f"shin.{side}", f"hock.{side}", at + rot(X, lean) @ (hock - paw), (knee[0] * s, -1, knee[1]))


FORE, HIND = JOINTS["hand.l"].y, JOINTS["paw.l"].y


def standing(t, breath=1.0):
    pose, b = Pose(), swell(t * 3) * breath
    pose.hips += V((.004 * wave(t), 0, -.008 + .0012 * b))
    pose.back(rot(X, 0), rot(X, .6 * b), rot(X, 1 + .6 * b), rot(X, 2), rot(X, 0))
    return pose


def feet(pose):
    pose.fore("r", FORE - .010)
    pose.fore("l", FORE + .030)
    pose.hind("r", HIND + .030, lean=4)
    pose.hind("l", HIND - .016)


def idle(t):
    """Stands and looks about; the ears turn now and then."""
    pose = standing(t)
    look = keyed(t * 4, ((0, 0), (.5, 0), (.8, 22), (1.7, 24), (2.1, -16), (3.0, -18), (3.4, 0), (4, 0)))
    tilt = keyed(t * 4, ((0, 0), (.9, 0), (1.1, 9), (1.6, 9), (1.9, 0), (4, 0)))
    flick = keyed(t * 4, ((0, 0), (2.3, 0), (2.38, 24), (2.46, 0), (2.54, 18), (2.64, 0), (4, 0)))
    b = swell(t * 3)
    pose.back(rot(X, 0), rot(X, .6 * b), rot(Z, look * .10) @ rot(X, 1 + .6 * b), rot(Z, look * .5) @ rot(X, 2 + 1.0 * b), rot(Z, look) @ rot(Y, tilt) @ rot(X, 1 - 1.5 * b), 0, 0, 0)
    pose.turn["ear.l"] = pose.turn["head"] @ rot(Y, flick)
    feet(pose)
    pose.tail(-4, 9 * wave(t * 2), 0)
    return pose


STANCE = 22 / 36


def walk(t):
    """Left hind, left fore, right hind, right fore."""
    pose = Pose()
    speed, period = SPEEDS["walk"], CLIPS["walk"][0] / FPS
    travel = speed * period
    nod = wave(t * 2 + .12)
    pose.hips += V((.007 * wave(t + .10), 0, -.026 + .004 * wave(t * 2 + .30)))
    twist = wave(t + .05)
    pose.back(rot(Z, 3.0 * twist) @ rot(Y, 2.2 * wave(t - .02)), rot(X, .5 * nod), rot(Z, -2.6 * twist) @ rot(X, 1.4 + 1.0 * nod) @ rot(Y, -1.6 * wave(t - .02)), rot(Z, -1.0 * twist) @ rot(X, 7 + 2.6 * nod), rot(X, 3 + 1.2 * nod), 3 + 1.5 * nod, 3 * nod, 2 * nod)
    for name, side, shift in (("hind", "l", 0), ("fore", "l", .75), ("hind", "r", .5), ("fore", "r", .25)):
        phase = (t + shift) % 1
        ahead = travel * STANCE * (.50 if name == "hind" else .52)
        if phase < STANCE:
            u, lift = phase / STANCE, 0
            y = -ahead + travel * phase
            lean, pitch = -10 + 34 * u, 0
        else:
            u = (phase - STANCE) / (1 - STANCE)
            y0, y1, away = -ahead + travel * STANCE, -ahead, travel * (1 - STANCE)
            y = (2 * u ** 3 - 3 * u ** 2 + 1) * y0 + (u ** 3 - 2 * u ** 2 + u) * away * .7 + (3 * u ** 2 - 2 * u ** 3) * y1 + (u ** 3 - u ** 2) * away * .5
            lift = .048 * math.sin(math.pi * u ** .9) ** 1.2
            pitch = 46 * math.sin(math.pi * min(1, u * 1.30)) ** 1.1
            lean = 24 + 26 * math.sin(math.pi * u) - 34 * smooth(.15, 1, u)
        if name == "fore":
            pose.fore(side, FORE + y + .008, lift, pitch * 1.25, -.012)
        else:
            pose.hind(side, HIND + y - .006, lift, lean, pitch * .8, -.012)
    pose.tail(-2 + 3 * nod, 13 * wave(t + .1), 0)
    return pose


def sit(t):
    """On its haunches, tail on the floor, looking up at whoever comes."""
    pose, b = Pose(), swell(t * 4)
    pose.hips = V((0, .118, .158))
    look = 10 * wave(t)
    tilt = keyed(t * 4, ((0, 0), (1.2, 0), (1.45, 13), (2.4, 13), (2.7, 0), (4, 0)))
    pose.back(rot(X, -52), rot(X, -49 + .8 * b), rot(X, -39 + 1.0 * b), rot(Z, look * .4) @ rot(X, -14 + .8 * b), rot(Z, look) @ rot(Y, tilt) @ rot(X, -9), 12 + 3 * b, 0, 4)
    for side in SIDES:
        pose.fore(side, -.130 if side == "l" else -.148, x=-.010)
        pose.hind(side, -.022 if side == "l" else -.012, lean=-62, x=.044, knee=(.40, .9))
    pose.tail(-18, 16 * wave(t * 2), -16)
    return pose


def wag(t):
    """Somebody he likes: the whole rump goes with the tail."""
    pose, beat, b = standing(t, 0), wave(t * 4), swell(t * 8)
    pose.hips += V((.010 * beat, .004, -.010))
    pose.back(rot(Z, 7 * beat) @ rot(X, 1), rot(Z, 2.5 * beat) @ rot(X, 0), rot(Z, -2.5 * beat) @ rot(X, -1), rot(Z, 4 * wave(t)) @ rot(X, -9 + 1.2 * b), rot(Z, 7 * wave(t) - 2 * beat) @ rot(Y, 3 * wave(t * 2)) @ rot(X, -9), 17 + 5 * b, 12, 5)
    feet(pose)
    pose.tail(2, 22 * wave(t * 4 - .10), 2)
    return pose


CLIPS = {"idle": (240, idle), "walk": (36, walk), "sit": (240, sit), "wag": (120, wag)}
STEP = {"idle": 3, "sit": 4, "wag": 2}


def animate(rig):
    padre.BONES, padre.PARENT = BONES, PARENT
    lucia.animate(rig, CLIPS, step=STEP, lag=False)


# -- pictures ----------------------------------------------------------------------------------
VIEWS = {"front": ((.65, -1.9, .80), (0, -.05, .36), 58), "straight": ((0, -2.0, .55), (0, 0, .38), 58), "side": ((2.1, -.05, .55), (0, -.05, .36), 58), "back": ((-1.0, 1.7, .95), (0, 0, .36), 58), "face": ((.35, -1.35, .72), (0, -.40, .62), 85),
         "met": ((.5, -1.9, 1.62), (0, -.05, .34), 50), "low": ((.9, -1.0, .30), (0, 0, .16), 50), "haunch": ((1.2, .35, .35), (0, .08, .18), 60)}


def look(folder, shots):
    rig, body = build()
    animate(rig)
    print("STATS", kit.stats([body]))
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    for shot in shots:
        clip, frame, view = shot.split(":")
        padre.show(rig, clip, int(frame))
        kit.shoot(os.path.join(folder, f"perro_{clip}_{frame}_{view}.png"), *VIEWS[view], samples=24, size=(480, 420))


def preview(samples=96):
    """The delivered file four times, with Lucía for scale."""
    bpy.context.scene.render.fps = FPS
    for clip, frame, x, y, turn in (("walk", 8, -1.22, .10, 62), ("sit", 90, -.42, -.18, -14), ("wag", 6, .92, -.12, 16), ("idle", 0, 1.74, .10, -62)):
        dog = lucia.bring("perro")
        lucia.freeze(dog["perro"], lucia.clip_of(dog["perro"], clip), frame)
        lucia.stand(dog["perro"], x, y, turn)
    girl = lucia.bring("lucia")
    lucia.wear(girl, ("smile",))
    lucia.freeze(girl["lucia"], lucia.clip_of(girl["lucia"], "crouch_idle"), 40)
    lucia.wear(girl, ("smile", "bare"))
    lucia.stand(girl["lucia"], .26, .02, 6)
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    kit.shoot(os.path.join(kit.PREVIEWS, "perro.png"), (.24, -4.9, 1.05), (.24, 0, .40), 46, (1920, 1080), samples)


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2:])
    elif wanted[:1] == ["preview"]:
        preview(*map(int, wanted[1:2]))
    else:
        rig, body = build()
        animate(rig)
        print("STATS", kit.stats([body]))
        kit.save_blend("perro")
        path = lucia.export("perro", rig, [body])
        print("EXPORT", path, os.path.getsize(path))
