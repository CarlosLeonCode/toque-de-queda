"""The three infected with a skeleton: the arepa seller, the football fan and the lady.

They are the approved models of zombie_ruana.py and zombies_fondo.py, built by that same
code in a neutral pose and skinned to one rig. The bones have the names of the neighbours'
(vecinos_rig) and a few more for what hangs: the edges of the ruana, the skirt, the brim of
the hat and the handbag. One file per person, without clips, and one file with the clips.

Everything is written in metres and degrees as a person would say it: out, forward, up;
lean forward, tilt to his left, turn to his left. Models face -Y here, +Z in the GLB.

Run: Blender --background --factory-startup --python infectados.py -- STEP
  export [NAME...]        write the GLBs: infectado_ruana, infectado_hincha, infectado_senora, clips
  check [NAME...]         read the files back and compare them with the poses
  again DIR NAME CLIP...  contact sheets of the files as written
  sheet DIR WHO CLIP...   contact sheets of the poses; WHO is ruana, hincha or senora;
                          CLIP or CLIP:FROM-TO, views=front,side count=12 wide=300
  measure WHO, floor WHO  floor, bends, wrists, sliding feet, body showing through the ruana

The ruana has eight bones of its own. After changing how a clip moves the arms or the chest:
  cloth CLIP...           simulate the ruana over those clips (about 20 s each)
  drapes DIR CLIP...      contact sheets of the simulation
  fit                     turn the drapes of all ten clips into weights and bone tracks
Both keep their results in infectados_lana, or in ZP_CACHE. Exporting needs only its
rest.npz and fit.npz; a new fit needs the drapes of all ten clips.
"""
import json
import math
import os
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

import kit
import zombie_ruana as base
import zombies_fondo as distant
from kit import Part

V = Vector
FPS = 60
CACHE = os.environ.get("ZP_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "infectados_lana"))
SIDES = {"l": 1, "r": -1}
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))

# -- bones ------------------------------------------------------------------------------
# Taken from the "rest" pose of zombie_ruana.py, so that the bones run inside the limbs.
JOINTS = {
    "hips": (0, .006, .930), "spine": (0, -.003, 1.030), "chest": (0, -.010, 1.160), "neck": (0, .004, 1.405), "head": (0, -.004, 1.480),
    "clavicle": (.045, .000, 1.385), "upper_arm": (.185, .000, 1.375), "forearm": (.360, .015, 1.145), "hand": (.500, -.030, .925),
    "thigh": (.095, .000, .900), "shin": (.115, -.015, .500), "foot": (.125, .020, .105), "toes": (.113, -.064, .022), "pack": (0, .115, 1.330),
    # The wool has eight bones that go where the simulated ruana goes; skirt, brim and bag hang.
    "drape": (.400, .000, 1.100), "drape_f": (0, -.150, 1.150), "drape_b": (0, .150, 1.150), "flap_f": (.230, -.130, 1.120), "flap_b": (.230, .130, 1.120), "skirt_f": (0, -.040, .940), "skirt_b": (0, .040, .940),
    "hat": (0, .118, 1.692), "bag": (.423, -.005, 1.046),
}
PARENTS = {"spine": "hips", "chest": "spine", "neck": "chest", "head": "neck", "clavicle": "chest", "upper_arm": "clavicle", "forearm": "upper_arm", "hand": "forearm",
           "thigh": "hips", "shin": "thigh", "foot": "shin", "toes": "foot", "pack": "chest",
           "drape": "chest", "drape_f": "chest", "drape_b": "chest", "flap_f": "chest", "flap_b": "chest", "skirt_f": "hips", "skirt_b": "hips", "hat": "head", "bag": "forearm.l"}
TAILS = {"hips": "spine", "spine": "chest", "chest": "neck", "neck": "head", "clavicle": "upper_arm", "upper_arm": "forearm", "forearm": "hand", "thigh": "shin", "shin": "foot", "foot": "toes"}
ENDS = {"head": V((0, 0, .25)), "toes": V((0, -.10, 0)), "pack": V((0, .02, -.30)), "drape": V((0, 0, -.15)), "drape_f": V((0, 0, -.15)), "drape_b": V((0, 0, -.15)), "flap_f": V((0, 0, -.15)), "flap_b": V((0, 0, -.15)),
        "skirt_f": V((0, 0, -.45)), "skirt_b": V((0, 0, -.45)), "hat": V((0, .13, 0)), "bag": V((0, 0, -.35))}
PAIRED = {"clavicle", "upper_arm", "forearm", "hand", "thigh", "shin", "foot", "toes", "drape", "flap_f", "flap_b"}
ORDER = ["hips", "spine", "chest", "neck", "head", "pack", "clavicle", "upper_arm", "forearm", "hand", "thigh", "shin", "foot", "toes", "drape", "flap_f", "flap_b", "drape_f", "drape_b", "skirt_f", "skirt_b", "hat", "bag"]
BONES = [f"{b}.{s}" if s else b for b in ORDER for s in (SIDES if b in PAIRED else ("",))]
INDEX = {b: i for i, b in enumerate(BONES)}
PARENT = {}
for _bone in BONES:
    _stem, _, _side = _bone.partition(".")
    _up = PARENTS.get(_stem)
    PARENT[_bone] = f"{_up}.{_side}" if _up in PAIRED else _up


def joint(name):
    stem, _, side = name.partition(".")
    x, y, z = JOINTS[stem]
    return V((x * SIDES.get(side, 1), y, z))


HEADS = np.array([joint(b) for b in BONES])
# The sole rolls over its heel edge and over the joint of the toes; at rest the toes point 8 degrees inwards.
ANKLE, HEEL, BALL, ROLL, INWARD = .105, .098, .085, .022, 8

rot = lambda axis, degrees: Matrix.Rotation(math.radians(degrees), 3, axis)
wave = lambda t: math.sin(math.tau * t)
swell = lambda t: math.cos(math.tau * t)


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def aim(direction, pole):
    side = direction.cross(pole).normalized()
    direction = direction.normalized()
    return Matrix((side, direction, side.cross(direction))).transposed()


def roll(pitch):
    """How far forward and how high the ankle goes when the sole tips over its heel or toes."""
    t = math.radians(pitch)
    if pitch < 0:
        return HEEL * (math.cos(t) - 1) + ANKLE * math.sin(t), ANKLE * math.cos(t) - HEEL * math.sin(t)
    return BALL * (1 - math.cos(t)) + (ANKLE - ROLL) * math.sin(t), ROLL + BALL * math.sin(t) + (ANKLE - ROLL) * math.cos(t)


# -- a pose --------------------------------------------------------------------------------
# pos    where the hips are: to his left, forward, up
# hips, spine, chest, neck, head    lean forward, tilt to his left, turn to his left; each on top of the one below
# al ar  where the wrist is seen from the shoulder: out, forward, up. Leaning does not change it: arms hang
# el er  where the elbow points: out, forward, up
# pl pr  turn of the forearm: 0 palm inwards, 90 palm down when the arm is forward
# wl wr  bend of the wrist towards the palm
# sl sr  shoulder: up, forward
# gl gr  a place on the ground for the wrist: x, forward, up, how much it counts (0 to 1) and where the
#        fingers point then, palm down: 0 forward, 90 outwards, 180 back
# fl fr  foot: x, forward, lift     hl hr  heel up (or toes up when negative)     yl yr  toes outwards
# tl tr  how much of the heel's pitch the toes share: 0 flat on the ground, 1 in line with the foot
# kl kr  where the knee points: out, forward, up
# brim   how far the back of the hat is folded up
STAND = dict(
    pos=(-.012, .010, .888), hips=(3, 2, -3), spine=(6, 0, 1), chest=(9, -3, 4), neck=(10, 2, -2), head=(12, 8, -7),
    al=(.058, .035, -.533), ar=(.052, .085, -.523), el=(.35, -1, 0), er=(.35, -1, 0), pl=(16,), pr=(12,), wl=(8,), wr=(10,), sl=(-3, 6), sr=(-5, 9),
    gl=(.30, 0, .10, 0, 120), gr=(-.30, 0, .10, 0, 120),
    fl=(.140, .070, 0), fr=(-.128, -.060, 0), hl=(0,), hr=(0,), yl=(12,), yr=(20,), tl=(0,), tr=(0,), kl=(.14, 1, 0), kr=(.20, 1, 0), brim=(0,),
)


class Pose:
    """World rotation of every bone, relative to the neutral pose, and the place of the hips."""

    def __init__(self, c):
        self.c, self.turn, self.short, self.bend, self.spot = c, {}, {}, {}, {}
        self.hips = V((c["pos"][0], -c["pos"][1], c["pos"][2]))
        up, self.yaw = Matrix.Identity(3), 0
        for b in ("hips", "spine", "chest", "neck", "head"):
            lean, tilt, turn = c[b]
            up = up @ rot(Z, turn) @ rot(Y, tilt) @ rot(X, lean)
            self.turn[b] = up
            if b in ("hips", "spine", "chest"):
                self.yaw += turn
        self.turn["pack"] = self.turn["chest"]
        self.turn["hat"] = self.turn["head"] @ rot(X, c["brim"][0])
        for side in SIDES:
            self.leg(side)
            self.arm(side)
        for b in BONES:
            if b not in self.turn:
                self.turn[b] = self.turn[PARENT[b]]

    def place(self, bone):
        if bone in self.spot:
            return self.spot[bone]
        up = PARENT[bone]
        return self.hips if not up else self.place(up) + self.turn[up] @ (joint(bone) - joint(up))

    def reach(self, start, goal, l0, l1, pole, name):
        """Two links from start to goal; returns the middle joint, the end and the clean pole."""
        way = goal - start
        limit = (l0 + l1) * .9975
        self.short[name] = max(0, way.length - limit)
        if way.length > limit:
            way = way.normalized() * limit
        least = abs(l0 - l1) + .06
        if way.length < least:
            way = way.normalized() * least
        d = way.length
        cos = min(1, max(-1, (l0 * l0 + d * d - l1 * l1) / (2 * l0 * d)))
        way.normalize()
        pole = (pole - way * pole.dot(way)).normalized()
        middle = start + way * (l0 * cos) + pole * (l0 * math.sqrt(1 - cos * cos))
        self.bend[name] = 180 - math.degrees(math.acos(min(1, max(-1, (l0 * l0 + l1 * l1 - d * d) / (2 * l0 * l1)))))
        return middle, start + way * d, pole

    def arm(self, side):
        c, s = self.c, SIDES[side]
        up, ahead = c["s" + side]
        self.turn[f"clavicle.{side}"] = self.turn["chest"] @ rot(Z, -ahead * s) @ rot(Y, -up * s)
        a, b, w = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
        frame = rot(Z, self.yaw)
        way = lambda q: frame @ V((q[0] * s, -q[1], q[2]))
        start = self.place(f"upper_arm.{side}")
        out, ahead, high = c["a" + side]
        # A hand that hangs keeps off apron, skirt and thigh, and its thumb turns in, under the wool.
        hangs = smooth(-.40, -.49, high)
        goal = start + way((out + .072 * hangs, ahead, high))
        x, y, z, k, heading = c["g" + side]
        k = min(1, max(0, k))
        goal = goal.lerp(V((x, -y, z)), k)
        elbow, wrist, pole = self.reach(start, goal, (b - a).length, (w - b).length, way(c["e" + side]), "arm." + side)
        self.turn[f"upper_arm.{side}"] = aim(elbow - start, pole) @ aim(b - a, Y).transposed()
        along = (wrist - elbow).normalized()
        fore = aim(along, pole) @ aim(w - b, Y).transposed()
        twist = (c["p" + side][0] + (28 if s > 0 else 36) * hangs) * s
        self.turn[f"forearm.{side}"] = Matrix.Rotation(math.radians(twist * .7), 3, along) @ fore
        hand = Matrix.Rotation(math.radians(twist), 3, along) @ fore
        d0 = (w - b).normalized()
        p0 = V((-.75 * s, .1, -.35))
        palm = hand @ (p0 - d0 * p0.dot(d0)).normalized()
        hand = Matrix.Rotation(math.radians(c["w" + side][0]), 3, along.cross(palm).normalized()) @ hand
        if k:
            t = math.radians(heading)
            ahead = V((math.sin(t) * s, -math.cos(t), 0))
            # A wrist gives 82 degrees: past that the heel of the hand comes up and the fingers stay.
            much = along.angle(ahead) - math.radians(82)
            if much > 0:
                ahead = Matrix.Rotation(-much, 3, along.cross(ahead).normalized()) @ ahead
            flat = aim(ahead, Z.cross(ahead).cross(ahead)) @ aim(d0, p0 - d0 * p0.dot(d0)).transposed()
            hand = hand.to_quaternion().slerp(flat.to_quaternion(), k).to_matrix()
        self.turn[f"hand.{side}"] = hand

    def leg(self, side):
        c, s = self.c, SIDES[side]
        thigh, shin, foot = (joint(f"{n}.{side}") for n in ("thigh", "shin", "foot"))
        hip = self.place(f"thigh.{side}")
        x, ahead, lift = c["f" + side]
        pitch, out = c["h" + side][0], c["y" + side][0]
        flat = rot(Z, out * s)
        shift, height = roll(pitch)
        goal = V((x, foot.y - ahead, height + lift)) + flat @ V((0, -shift, 0))
        q = c["k" + side]
        knee, ankle, pole = self.reach(hip, goal, (shin - thigh).length, (foot - shin).length, V((q[0] * s, -q[1], q[2])), "leg." + side)
        front = V((0, -1, 0))
        self.turn[f"thigh.{side}"] = aim(knee - hip, pole) @ aim(shin - thigh, front).transposed()
        self.turn[f"shin.{side}"] = aim(ankle - knee, pole) @ aim(foot - shin, front).transposed()
        toes = pitch * c["t" + side][0] if pitch > 0 else pitch
        self.turn[f"foot.{side}"] = flat @ rot(X, pitch) @ rot(Z, INWARD * s)
        self.turn[f"toes.{side}"] = flat @ rot(X, toes) @ rot(Z, INWARD * s)


# -- keys -------------------------------------------------------------------------------------
def curve(keys, frames, loop):
    """Smooth curve through (frame, values) pairs that never overshoots a key; a value per frame."""
    keys = sorted(keys)
    if loop:
        keys = [k for k in keys if k[0] < frames]
        n = len(keys)
        keys = [(f - frames, v) for f, v in keys] + keys + [(f + frames, v) for f, v in keys]
        keys = keys[max(0, n - 2):2 * n + 2]
    t = np.array([k[0] for k in keys], float)
    v = np.array([k[1] for k in keys], float)
    if len(keys) == 1:
        return np.repeat(v, frames + 1, 0)
    h = np.diff(t)[:, None]
    d = np.diff(v, axis=0) / h
    m = np.zeros_like(v)
    if len(keys) > 2:
        a, b = d[:-1], d[1:]
        w0, w1 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        with np.errstate(divide="ignore", invalid="ignore"):
            mean = (w0 + w1) / (w0 / a + w1 / b)
        m[1:-1] = np.where(a * b > 0, mean, 0)
    at = np.arange(frames + 1, dtype=float)
    k = np.clip(np.searchsorted(t, at, "right") - 1, 0, len(t) - 2)
    u = np.clip((at - t[k]) / (t[k + 1] - t[k]), 0, 1)[:, None]
    w = (t[k + 1] - t[k])[:, None]
    return (2 * u ** 3 - 3 * u ** 2 + 1) * v[k] + (u ** 3 - 2 * u ** 2 + u) * w * m[k] + (3 * u ** 2 - 2 * u ** 3) * v[k + 1] + (u ** 3 - u ** 2) * w * m[k + 1]


def act(frames, loop, keys, start=None, end=None, late=None, layer=None):
    """Channels per frame. `keys` is {frame: {channel: values}}; what a clip never keys stays as in STAND.

    `start` and `end` are whole poses for the first and last frame. `late` delays channels by some
    frames, so that a head or a hand arrives after what carries it. `layer(f, c)` adds small life.
    """
    keys = {f: dict(c) for f, c in keys.items()}
    if start is not None:
        keys[0] = {**start, **keys.get(0, {})}
    if end is not None:
        keys[frames] = {**end, **keys.get(frames, {})}
    late, rows = late or {}, {}
    for name, home in STAND.items():
        mine = [(f, c[name]) for f, c in keys.items() if name in c]
        lag = late.get(name, 0)
        if lag:
            mine = [(f if not loop and f in (0, frames) else f + lag, v) for f, v in mine]
            mine = [(f % frames if loop else min(f, frames), v) for f, v in mine]
            mine = list({f: (f, v) for f, v in mine}.values())
        rows[name] = curve(mine or [(0, home)], frames, loop)
    out = [{name: tuple(row[f]) for name, row in rows.items()} for f in range(frames + 1)]
    if layer:
        out = [layer(f, c) or c for f, c in enumerate(out)]
    return out


def plus(c, name, *more):
    c[name] = tuple(a + b for a, b in zip(c[name], more + (0,) * len(c[name])))


# -- what hangs ---------------------------------------------------------------------------------
def pendulum(goals, loop, stiff, damp):
    """Points that follow their goals late and swing past them a little."""
    n, rate = len(goals), 1 / FPS
    goals = np.asarray(goals, float)
    x, v, kept = goals[0].copy(), np.zeros(3), []
    for k in range(n * (4 if loop else 1)):
        for _ in range(4):
            v += ((goals[k % n] - x) * stiff - v * damp) * rate / 4
            x = x + v * rate / 4
        kept.append(x.copy())
    return np.array(kept[-n:])


def hang(poses, loop, still=()):
    """Turn the bones of skirt and bag: down by their weight, on the body where it holds them.

    On the `still` frames, where another clip takes over, they have stopped swinging.
    """
    count = len(poses) - 1 if loop else len(poses)
    wanted = {b: [] for b in ("skirt_f", "skirt_b", "bag")}
    for p in poses[:count]:
        hips, yaw = p.turn["hips"], rot(Z, p.yaw)
        fore, rear = [], []
        for s in SIDES:
            calf = hips.transposed() @ (p.place(f"shin.{s}").lerp(p.place(f"foot.{s}"), .55) - p.place(f"thigh.{s}"))
            rear.append(math.degrees(math.atan2(calf.y, -calf.z)))
            d = hips.transposed() @ p.turn[f"thigh.{s}"] @ (joint(f"shin.{s}") - joint(f"thigh.{s}"))
            fore.append(math.degrees(math.atan2(-d.y, -d.z)))
        front, back = max(fore), min(fore)
        # Sitting, the front sags between the knees.
        wanted["skirt_f"].append(hips @ rot(X, -max(front - 6 - 12 * smooth(45, 85, front), 0)))
        # Sitting or lying, the back of the skirt goes forward under the thighs.
        # Standing, it hangs straight down and only the rear calf holds it out.
        up = hips @ Z
        lean = math.degrees(math.atan2(-(yaw.transposed() @ up).y, up.z)) if up.z > .2 else 0
        falls = max(-max(lean, 0) - 5, max(rear) - 13)
        sits = smooth(14, 40, back)
        wanted["skirt_b"].append(hips @ rot(X, falls * (1 - sits) + min(14 - back, falls) * sits))
        wanted["bag"].append(yaw)
    yaws = [rot(Z, p.yaw) for p in poses]
    for p in poses[:count]:
        # The strap slides down to the hand when the forearm hangs.
        elbow, wrist = p.place("forearm.l"), p.place("hand.l")
        down = smooth(-.55, -.85, (wrist - elbow).normalized().z)
        grip = wrist + p.turn["hand.l"] @ ((joint("hand.l") - joint("forearm.l")).normalized() * .085)
        p.spot["bag"] = p.place("bag").lerp(grip, down)
    for b, turns in wanted.items():
        tip = ENDS[b.split(".")[0]]
        reach = [np.array(p.place(b) + t @ tip) for p, t in zip(poses, turns)]
        stiff, damp = (62, 3.2) if b == "bag" else (420, 34)
        if still and not loop:
            late, stops = [], sorted({0, *still, len(reach) - 1})
            for first, last in zip(stops, stops[1:]):
                swing = pendulum(reach[first:last + 1], False, stiff, damp)
                near = [smooth(last - 16, last, first + n) if last in still else 0 for n in range(len(swing))]
                late = late[:-1] + [q * (1 - k) + g * k for q, g, k in zip(swing, reach[first:last + 1], near)]
        else:
            late = pendulum(reach, loop, stiff, damp)
        for n, p in enumerate(poses[:count]):
            root = p.place(b)
            now, then = V(reach[n]) - root, V(late[n]) - root
            if b == "bag":
                # It hangs, or lies beside him when the hand is near the ground.
                size = tip.length
                then = V((then.x, then.y, min(then.z, -.05))).normalized() * size
                low = min(.10 - root.z, size * .2)
                if then.z < low:
                    # Near the ground it stops swinging and lies beside him.
                    k = smooth(.60, .34, root.z)
                    flat = V((then.x, then.y, 0)) * (1 - k) + yaws[n] @ V((.33, -.06, 0)) * (k + .1)
                    then = flat.normalized() * math.sqrt(size * size - low * low) + Z * low
            p.turn[b] = now.rotation_difference(then).to_matrix() @ turns[n]
    if loop:
        poses[-1] = poses[0]
    return poses


def moment(pose):
    """Rotation and shift of every bone, away from the neutral pose."""
    turns = np.array([np.array(pose.turn[b]) for b in BONES])
    places = np.array([np.array(pose.place(b)) for b in BONES])
    return turns, places - np.einsum("bij,bj->bi", turns, HEADS)


def carry(points, weights, now):
    turns, shifts = now
    each = np.einsum("bij,nj->nbi", turns, points) + shifts
    return np.einsum("nb,nbi->ni", weights, each)


# -- skin ---------------------------------------------------------------------------------------
def along(side, q, names, blends):
    """Weights down a limb; blends are half widths of the bend at each joint."""
    points = [joint(f"{n}.{side}") for n in names]
    out, share = {}, 1.0
    for i, name in enumerate(names[:-1]):
        d0 = (points[i + 1] - points[i]).normalized()
        d1 = (points[i + 2] - points[i + 1]).normalized() if i + 2 < len(points) else d0
        t = smooth(-blends[i], blends[i], (q - points[i + 1]).dot((d0 + d1).normalized()))
        out[f"{name}.{side}"] = share * (1 - t)
        share *= t
    out[f"{names[-1]}.{side}"] = share
    return out


def blended(out, name, w):
    out = {k: v * (1 - w) for k, v in out.items()}
    out[name] = out.get(name, 0) + w
    return out


def skin_trunk(q, tones):
    a, b = smooth(.96, 1.10, q.z), smooth(1.10, 1.24, q.z)
    out = {"hips": 1 - a, "spine": a * (1 - b), "chest": b}
    if tones & {"trouser", "trouser_dk", "blue_wood_dk", "skirt"} and q.z < .96:
        return {"hips": 1}
    if q.z > 1.36 and math.hypot(q.x, q.y) < .100:
        neck, head = smooth(1.385, 1.450, q.z), smooth(1.470, 1.530, q.z)
        return {"chest": 1 - neck, "neck": neck * (1 - head), "head": head}
    for side, s in SIDES.items():
        x = q.x * s
        # The tail of the football shirt rides on the thighs, the shoulder seam follows the arm.
        thigh = (1 - smooth(.80, .99, q.z)) * (.85 - .80 * smooth(-.10, .05, q.y)) * smooth(-.05, .07, x)
        lift = smooth(.08, .18, x) * smooth(1.24, 1.36, q.z)
        for bone, w in ((f"thigh.{side}", thigh), (f"clavicle.{side}", lift * .6), (f"upper_arm.{side}", lift * .2)):
            out = blended(out, bone, w)
    return out


def skin_arms(q, tones):
    side = "l" if q.x > 0 else "r"
    root = joint(f"upper_arm.{side}")
    out = along(side, q, ("upper_arm", "forearm", "hand"), (.055, .022))
    hold = 1 - smooth(-.03, .10, (q - root).dot((joint(f"forearm.{side}") - root).normalized()))
    return blended(out, f"clavicle.{side}", hold * .85)


SHOE = {"shoe", "shoe_sole", "wool_lt", "paper", "canvas_red", "ink"}


def skin_legs(q, tones):
    side = "l" if q.x > 0 else "r"
    if tones & SHOE and q.z < .24:
        # Across the joint of the toes, which point 8 degrees inwards.
        ball = joint(f"toes.{side}")
        t = smooth(-.022, .022, (ball - q).dot(rot(Z, -INWARD * SIDES[side]) @ Y))
        return {f"foot.{side}": 1 - t, f"toes.{side}": t}
    return along(side, q, ("thigh", "shin", "foot"), (.075, .020))


def skin_head(q, tones):
    if tones & {"felt", "felt_lt"} and q.z > 1.60:
        t = smooth(.112, .160, q.y)
        return {"head": 1 - t, "hat": t}
    return {"head": 1}


def skin_skirt(q, tones):
    """Below the hips each half goes with its own leg; the middle of front and back stays with the skirt."""
    low = 1 - smooth(.80, .95, q.z)
    middle = "skirt_f" if q.y < 0 else "skirt_b"
    edge = smooth(.02, .16, abs(q.x))
    share = smooth(-.10, .10, q.x)
    out = {"hips": 1 - low, middle: low * .45 * (1 - .6 * edge)}
    rest = low - out[middle]
    for side, k in (("l", share), ("r", 1 - share)):
        for bone, w in along(side, q, ("thigh", "shin"), (.110,)).items():
            out[bone] = out.get(bone, 0) + w * k * rest
    # A bent shin would lift the back of the hem like a tail: there it mostly hangs.
    for side in SIDES:
        spare = out.get(f"shin.{side}", 0) * .75 * smooth(.02, .16, q.y)
        out[f"shin.{side}"] = out.get(f"shin.{side}", 0) - spare
        out["skirt_b"] = out.get("skirt_b", 0) + spare
    return out


def skin_apron(q, tones):
    if q.y > .09:
        tail = 1 - smooth(.88, .94, q.z)
        return {"hips": 1 - tail, "skirt_b": tail}
    low = 1 - smooth(.78, .94, q.z)
    share = smooth(-.12, .12, q.x)
    return {"hips": 1 - low, "skirt_f": low * .40, "thigh.l": low * .60 * share, "thigh.r": low * .60 * (1 - share)}


SKIN = {"torso": skin_trunk, "arms": skin_arms, "legs": skin_legs, "head": skin_head, "skirt": skin_skirt, "apron": skin_apron, "bag": lambda q, tones: {"bag": 1}}


# -- people -------------------------------------------------------------------------------------
def neutral(model):
    """The neutral pose with the hands that this model already had."""
    mine = base.POSES[model]
    return dict(base.POSES["rest"], curl=mine["curl"], spread=mine["spread"])


def drapes():
    """The ruana and the apron as zombie_ruana.py lays them on the neutral pose."""
    path = os.path.join(CACHE, "rest.npz")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        cloth = base.simulate()["rest"]
        keys = [k for k in cloth if k != "apron"]
        np.savez(path, keys=np.array(keys), points=np.array([cloth[k] for k in keys]), apron=np.array([[tuple(q) for q in row] for row in cloth["apron"]]))
    kept = np.load(path)
    out = {tuple(int(i) for i in k): V(q) for k, q in zip(kept["keys"], kept["points"])}
    out["apron"] = [[V(q) for q in row] for row in kept["apron"]]
    return out


def seller():
    base.POSES["lying_still"] = neutral("lunge")
    parts = base.body("lying_still")
    cloth = drapes()
    parts["apron"] = base.apron("lying_still", cloth["apron"])
    parts["ruana"] = base.ruana(cloth)
    return parts


def other(make, model):
    """Dress a background infected in the neutral pose: its code looks its own pose up by name."""
    def build():
        kept = base.POSES[model]
        base.POSES[model] = neutral(model)
        try:
            return make()
        finally:
            base.POSES[model] = kept
    return build


PEOPLE = {"infectado_ruana": (seller, 1.0), "infectado_hincha": (other(distant.fan, "shamble"), 1.0), "infectado_senora": (other(distant.lady, "grasp"), .94)}


def colours():
    """Create the materials without rewriting the shared palette on disk."""
    keep = kit.MODELS
    with tempfile.TemporaryDirectory() as kit.MODELS:
        kit.materials()
    kit.MODELS = keep


def armature(name):
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name in BONES:
        stem, _, side = name.partition(".")
        bone = data.edit_bones.new(name)
        bone.head = joint(name)
        tail = TAILS.get(stem)
        bone.tail = joint(f"{tail}.{side}" if tail in PAIRED else tail) if tail else bone.head + ENDS.get(stem, V((.04 * SIDES.get(side, 0), -.03, -.10)))
        if PARENT[name]:
            bone.parent = data.edit_bones[PARENT[name]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    return rig


def corners(mesh):
    """Colour names that meet at every vertex, read back from the palette."""
    names = {tuple(round(c, 4) for c in kit.swatch_uv(n)): n for n in kit.NAMES}
    out = [set() for _ in mesh.vertices]
    uv = mesh.uv_layers[0].data
    for f in mesh.polygons:
        tone = names[tuple(round(c, 4) for c in uv[f.loop_start].uv)]
        for v in f.vertices:
            out[v].add(tone)
    return out


def bind(obj, rows, rig):
    """Vertex groups from {bone: weight} per vertex, four bones at most."""
    groups = {}
    for n, row in enumerate(rows):
        found = sorted(((w, b) for b, w in row.items() if w > .004), reverse=True)[:4]
        total = sum(w for w, _ in found)
        for w, bone in found:
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([n], w / total, "REPLACE")
    obj.parent = rig
    obj.modifiers.new("rig", "ARMATURE").object = rig
    return obj


def build(name, merged=True):
    make, scale = PEOPLE[name]
    colours()
    rig, made = armature(name), {}
    for label, part in make().items():
        if label == "ruana":
            obj = part.finish(f"{name}_{label}")
            fitted(obj, rig)
        else:
            obj = part.finish(f"{name}_{label}")
            tones = corners(obj.data)
            bind(obj, [SKIN[label](v.co, tones[n]) for n, v in enumerate(obj.data.vertices)], rig)
        made[label] = obj
    if merged:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in made.values():
            obj.select_set(True)
        bpy.context.view_layer.objects.active = next(iter(made.values()))
        bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = obj.data.name = f"{name}_mesh"
        made = {obj.name: obj}
    rig.scale = (scale,) * 3
    return rig, made


# -- movement --------------------------------------------------------------------------------------
# Metres that the ground goes by in one loop. A planted foot travels back with it, so nothing slides.
LOOPS = {"walk": (96, .80), "chase": (40, 1.86)}


def step(phase, travel, stance, ahead, lift, strike, push, kick=0.0, drag=False):
    """One foot of a gait: how far forward, lift, pitch of the heel and share of it that the toes take."""
    if phase < stance:
        u = phase / stance
        pitch = -strike * (1 - smooth(0, .20, u)) + push * smooth(.50, 1.0, u) ** 1.2
        return ahead - travel * stance * u, 0.0, pitch, 0.0
    u = (phase - stance) / (1 - stance)
    x0, away = ahead - travel * stance, -travel * (1 - stance)
    x = (2 * u ** 3 - 3 * u ** 2 + 1) * x0 + (u ** 3 - 2 * u ** 2 + u) * away * .85 + (3 * u ** 2 - 2 * u ** 3) * ahead + (u ** 3 - u ** 2) * away * .98
    if drag:
        # The toes scrape over the ground and the heel comes down only at the end.
        return x, 0.0, push * (1 - smooth(.62, 1, u)), 0.0
    pitch = push * (1 - smooth(0, .66, u)) + kick * math.sin(math.pi * min(1, u * 1.25)) - strike * smooth(.50, 1, u)
    return x, lift * math.sin(math.pi * u ** .85) ** 1.3, pitch, smooth(0, .45, u)


def idle():
    """He sways, the head hangs; once he nearly lets himself fall and catches it."""
    def life(f, c):
        breath = swell(f / 80)
        plus(c, "chest", 1.3 * breath)
        plus(c, "head", -.8 * swell(f / 80 - .1))
        for s in "lr":
            plus(c, "s" + s, 1.6 * breath, 0)
    return act(240, True, {
        0: {**STAND},
        62: dict(pos=(.022, .004, .884), hips=(5, -2, 0), spine=(8, -1, 0), chest=(14, 3, 1), neck=(13, -3, 1), head=(17, -8, 3), al=(.065, .025, -.533), ar=(.030, .075, -.527)),
        122: dict(pos=(.004, .012, .884), hips=(6, 0, -1), spine=(9, 0, 0), chest=(15, 0, 3), neck=(15, 0, 1), head=(19, -2, 6), al=(.055, .040, -.533), ar=(.040, .090, -.524)),
        146: dict(pos=(-.008, .050, .866), hips=(10, 2, -3), spine=(11, 1, -1), chest=(18, -1, 5), neck=(17, 3, 0), head=(24, 4, 1), al=(.070, .070, -.525), ar=(.060, .125, -.512)),
        166: dict(pos=(-.026, -.006, .890), hips=(3, 4, -4), spine=(7, 1, 1), chest=(12, -4, 5), neck=(10, 4, -3), head=(12, 11, -8), al=(.045, .010, -.536), ar=(.050, .055, -.530)),
        200: dict(pos=(-.018, .012, .887), hips=(5, 3, -3), chest=(13, -3, 5), neck=(13, 3, -3), head=(16, 10, -9)),
    }, late=dict(neck=3, head=7, al=5, ar=6), layer=life)


def search():
    """The head comes up, listens to one side, sniffs, looks slowly to the other and sinks again."""
    def life(f, c):
        breath = swell(f / 100)
        plus(c, "chest", 1.0 * breath)
        # Three short breaths through the nose.
        sniff = sum(math.exp(-((f - at) / 4.2) ** 2) for at in (118, 131, 144))
        plus(c, "head", -4.5 * sniff)
        plus(c, "chest", -1.6 * sniff)
        for s in "lr":
            plus(c, "s" + s, 1.2 * breath + 2.5 * sniff, 0)
    return act(320, True, {
        0: {**STAND},
        14: dict(head=(18, 9, -8)),
        44: dict(pos=(.006, .014, .892), hips=(4, 0, 4), spine=(6, 0, 5), chest=(9, -2, 9), neck=(4, 3, 12), head=(-6, -12, 26), al=(.070, .010, -.533), ar=(.035, .110, -.520)),
        96: dict(pos=(.012, .018, .890), hips=(4, -1, 5), spine=(6, 0, 6), chest=(10, -2, 10), neck=(5, 3, 13), head=(-4, -16, 29), al=(.070, .010, -.533), ar=(.035, .110, -.520)),
        114: dict(head=(-12, -4, 14), neck=(4, 1, 8), chest=(9, 0, 7)),
        150: dict(pos=(.004, .016, .894), hips=(4, 0, 2), spine=(6, 0, 2), chest=(8, 0, 3), neck=(3, 0, 3), head=(-12, 2, 3), al=(.055, .030, -.534), ar=(.045, .090, -.524)),
        206: dict(pos=(-.022, .020, .888), hips=(6, 3, -8), spine=(8, 1, -8), chest=(12, 2, -12), neck=(8, 0, -14), head=(4, 6, -27), al=(.030, .110, -.520), ar=(.075, .005, -.533)),
        252: dict(pos=(-.026, .022, .886), hips=(6, 3, -9), spine=(8, 1, -9), chest=(13, 2, -13), neck=(10, -1, -15), head=(8, 12, -30), al=(.030, .110, -.520), ar=(.075, .005, -.533)),
        288: dict(pos=(-.016, .012, .887), hips=(5, 2, -4), spine=(8, 0, -1), chest=(13, -2, 1), neck=(14, 2, -4), head=(20, 9, -10), al=(.045, .050, -.533), ar=(.050, .070, -.527)),
    }, late=dict(chest=4, al=8, ar=9), layer=life)


def walk():
    """The left leg does the walking; the right one is brought along on its toes."""
    frames, travel = LOOPS["walk"]

    def feet(f, c):
        t = f / frames
        x, up, pitch, share = step(t % 1, travel, .66, .275, .050, 9, 24)
        c["fl"], c["hl"], c["tl"] = (.118, x, up), (pitch,), (share,)
        x, up, pitch, share = step((t - .60) % 1, travel, .42, .075, 0, 0, 36, drag=True)
        u = max(0, ((t - .60) % 1 - .42) / .58)
        c["fr"], c["hr"], c["tr"] = (-.128 - .030 * math.sin(math.pi * u), x, up), (pitch,), (share,)
        c["yr"] = (24 + 16 * math.sin(math.pi * u),)
        breath = swell(t * 2)
        plus(c, "chest", .8 * breath)
    return act(frames, True, {
        # The left heel lands and he falls onto it.
        0: dict(pos=(.016, .020, .866), hips=(8, 1, -8), spine=(9, -1, -1), chest=(12, -1, 9), neck=(12, 1, 2), head=(13, 5, -6), al=(.092, -.055, -.503), ar=(.092, .150, -.490)),
        10: dict(pos=(.040, .032, .858), hips=(11, 3, -5), spine=(11, 0, 0), chest=(15, -5, 6), neck=(16, -1, 1), head=(19, 0, -4), al=(.090, -.020, -.506), ar=(.085, .165, -.486)),
        # He hangs on that leg and hauls the other hip after him.
        34: dict(pos=(.052, .010, .884), hips=(7, 5, 5), spine=(8, 1, 1), chest=(11, -8, -3), neck=(10, -3, 0), head=(11, -7, 3), al=(.082, .080, -.508), ar=(.100, .060, -.506)),
        56: dict(pos=(.024, .026, .876), hips=(9, 2, 7), spine=(9, 1, 1), chest=(13, -4, -6), neck=(13, -1, -1), head=(14, 2, 2), al=(.072, .125, -.500), ar=(.115, .015, -.506)),
        # A short, hurried rest on the bad one.
        68: dict(pos=(-.020, .034, .864), hips=(10, -3, 3), spine=(10, -1, 0), chest=(15, 3, -2), neck=(15, 3, -1), head=(18, 9, -2), al=(.078, .110, -.505), ar=(.115, .030, -.506)),
        82: dict(pos=(-.030, .018, .874), hips=(8, -4, -5), spine=(9, -1, -1), chest=(12, 4, 5), neck=(12, 3, 1), head=(12, 11, -5), al=(.088, .015, -.508), ar=(.105, .095, -.500)),
    }, late=dict(neck=2, head=5, al=3, ar=4), layer=feet)


def chase():
    """Falling forward faster than he can put his feet down, arms out for whoever is ahead."""
    frames, travel = LOOPS["chase"]

    def feet(f, c):
        t = f / frames
        x, up, pitch, share = step(t % 1, travel, .42, .31, .130, 7, 52, 26)
        c["fl"], c["hl"], c["tl"] = (.095, x, up), (pitch,), (share,)
        x, up, pitch, share = step((t - .52) % 1, travel, .36, .25, .075, 0, 46, 12)
        c["fr"], c["hr"], c["tr"], c["yr"] = (-.105, x, up), (pitch,), (share,), (24,)
    return act(frames, True, {
        0: dict(pos=(-.004, .000, .842), hips=(15, 1, -9), spine=(10, 0, -1), chest=(10, -1, 10), neck=(-4, 0, 2), head=(-14, 5, -4), al=(.270, .340, -.130), ar=(.190, .440, .040)),
        7: dict(pos=(.024, .008, .818), hips=(18, 4, -4), spine=(12, 0, 0), chest=(13, -5, 5), neck=(-3, -1, 1), head=(-13, 1, -2), al=(.285, .335, -.155), ar=(.200, .435, .005)),
        16: dict(pos=(.022, .004, .850), hips=(14, 2, 8), spine=(9, 0, 1), chest=(9, -3, -8), neck=(-6, 0, -1), head=(-16, -3, 2), al=(.255, .375, -.075), ar=(.210, .420, .070)),
        21: dict(pos=(-.004, .000, .838), hips=(16, -1, 9), spine=(10, 0, 1), chest=(11, 2, -9), neck=(-5, 1, -1), head=(-15, 0, 2), al=(.250, .385, -.080), ar=(.215, .415, .040)),
        27: dict(pos=(-.026, .010, .810), hips=(20, -5, 5), spine=(13, 0, 0), chest=(14, 6, -4), neck=(-2, 3, 0), head=(-11, 9, 0), al=(.265, .375, -.125), ar=(.225, .420, -.015)),
        35: dict(pos=(-.022, .004, .846), hips=(15, -3, -6), spine=(9, 0, -1), chest=(9, 4, 7), neck=(-6, 2, 1), head=(-16, 9, -3), al=(.270, .355, -.085), ar=(.195, .430, .075)),
    }, start=None, late=dict(neck=1, head=2, al=2, ar=1), layer=lambda f, c: feet(f, reaching(c, 1)))


def reaching(c, k):
    """Arms forward: elbows low and out, palms down, the shoulder blades drawn after the hands."""
    for s, turn, up in (("l", 72, 4), ("r", 78, 6)):
        c["e" + s] = tuple(a + (b - a) * k for a, b in zip(c["e" + s], (.95, -.12, -.42)))
        c["p" + s] = (c["p" + s][0] + (turn - c["p" + s][0]) * k,)
        c["w" + s] = (c["w" + s][0] + (4 - c["w" + s][0]) * k,)
        c["s" + s] = tuple(a + (b - a) * k for a, b in zip(c["s" + s], (up, 16)))
    return c


ALERT = {**STAND, **dict(pos=(-.004, .022, .896), hips=(4, 1, 2), spine=(5, 0, 1), chest=(6, 0, 3), neck=(0, 0, 3), head=(-6, -4, 4), al=(.075, .060, -.525), ar=(.070, .120, -.508), sl=(3, 8), sr=(3, 10), wl=(2,), wr=(2,))}


NOTICED = (8, 38)                         # he is stock still; the head is up


def notice():
    """Everything stops at once. Then only the head comes up, and stays."""
    def life(f, c):
        # Held breath, then one that comes back in pieces.
        shake = smooth(26, 40, f) * .35
        plus(c, "head", shake * wave(f / 7), shake * wave(f / 11))
        plus(c, "chest", -1.5 * smooth(44, 56, f) + .8 * smooth(58, 72, f))
    return act(72, False, {
        0: {**STAND},
        6: dict(pos=(-.010, .014, .882), hips=(6, 2, -3), spine=(9, 0, 1), chest=(15, -3, 4), neck=(14, 2, -2), head=(19, 8, -6), sl=(2, 5), sr=(2, 8)),
        11: dict(pos=(-.010, .010, .888), hips=(5, 2, -3), spine=(8, 0, 1), chest=(13, -2, 4), neck=(13, 2, -2), head=(16, 7, -6), sl=(4, 6), sr=(4, 8), al=(.050, .035, -.535), ar=(.045, .085, -.525)),
        20: dict(head=(15, 5, -5), neck=(12, 2, -2), chest=(12, -2, 4), pos=(-.010, .010, .888), hips=(5, 2, -3), spine=(8, 0, 1)),
        38: dict(pos=(-.006, .020, .895), hips=(4, 1, 1), spine=(5, 0, 1), chest=(6, -1, 3), neck=(0, 1, 2), head=(-8, -5, 5), al=(.070, .055, -.527), ar=(.065, .115, -.510)),
    }, end=ALERT)


HOLD = dict(pos=(.010, .115, .846), hips=(12, 1, 4), spine=(10, 0, 0), chest=(10, -1, -4), neck=(-3, 0, 0), head=(-12, -8, 5), al=(.030, .385, -.030), ar=(.030, .400, .020),
            el=(.95, -.05, -.42), er=(.95, -.05, -.36), pl=(58,), pr=(62,), wl=(14,), wr=(14,), sl=(6, 18), sr=(8, 20),
            fl=(.140, -.130, 0), fr=(-.120, .300, 0), hl=(24,), hr=(0,), yl=(24,), yr=(10,), tl=(0,), tr=(0,))
GRAB = dict(contact=20, hold=(30, 90), release=96, length=126)


def grab():
    """Lunges off the left leg, closes the hands on the shoulders of whoever is there and hangs on them."""
    def life(f, c):
        a, b = GRAB["hold"]
        k = smooth(a, a + 8, f) * (1 - smooth(b - 8, b, f))
        t = (f - a) / (b - a)
        # Two pulls per loop, not alike; between them he only hangs there.
        pull = k * (max(0, math.sin(math.tau * 2 * t)) ** 1.5 * (1 if t < .5 else .6))
        sway = k * math.sin(math.tau * t)
        plus(c, "pos", .018 * sway, -.045 * pull, -.020 * pull)
        plus(c, "hips", -4 * pull, 2 * sway, 3 * sway)
        plus(c, "chest", 5 * pull, -3 * sway, 7 * sway)
        plus(c, "neck", 8 * pull, 0, -2 * sway)
        plus(c, "head", -6 * pull, 6 * sway, -5 * sway)
        for s, m in (("l", 1), ("r", -1)):
            plus(c, "a" + s, .012 * sway * m, -.040 * pull - .024 * sway * m, -.012 * pull)
            plus(c, "s" + s, 4 * pull, -5 * pull)
    return act(GRAB["length"], False, {
        0: {**ALERT},
        8: dict(pos=(-.010, -.045, .850), hips=(9, 1, -4), spine=(9, 0, -1), chest=(12, -1, -2), neck=(2, 1, 0), head=(-10, 0, 3), al=(.240, .215, -.340), ar=(.250, .240, -.310), el=(.70, -.50, -.50), er=(.75, -.50, -.45),
                pl=(50,), pr=(50,), sl=(4, 6), sr=(4, 6), fr=(-.128, -.040, .015), hr=(14,), tr=(0,), fl=(.140, .040, 0), hl=(0,)),
        14: dict(pos=(-.002, .070, .858), hips=(15, 1, 3), spine=(10, 0, 0), chest=(9, 0, -3), neck=(-5, 0, 0), head=(-15, -3, 3), al=(.150, .400, -.080), ar=(.150, .415, -.030), el=(.90, -.10, -.50), er=(.90, -.10, -.45),
                 pl=(66,), pr=(70,), wl=(-10,), wr=(-10,), sl=(6, 20), sr=(8, 22), fr=(-.122, .210, .060), hr=(-4,), tr=(1,), yr=(12,), fl=(.140, -.040, 0), hl=(10,), yl=(18,)),
        GRAB["contact"]: dict(pos=(.008, .150, .832), hips=(17, 1, 4), spine=(11, 0, 0), chest=(11, -1, -4), neck=(-5, 0, 0), head=(-14, -7, 4), al=(.040, .420, -.030), ar=(.040, .430, .015), wl=(16,), wr=(16,),
                              fr=(-.120, .300, 0), hr=(0,), fl=(.140, -.130, 0), hl=(26,), yl=(24,)),
        GRAB["hold"][0]: HOLD, GRAB["hold"][1]: HOLD,
        GRAB["release"]: {**HOLD, **dict(al=(.070, .395, -.090), ar=(.070, .410, -.050), wl=(-6,), wr=(-6,))},
        110: dict(pos=(-.004, .060, .872), hips=(9, 1, 0), spine=(9, 0, 1), chest=(13, -2, 4), neck=(8, 1, 0), head=(6, 2, 0), al=(.120, .195, -.445), ar=(.130, .185, -.445), el=(.50, -.70, -.30), er=(.50, -.70, -.30),
                  fr=(-.126, .080, .025), hr=(16,), fl=(.140, .010, 0), hl=(8,), yl=(16,), yr=(16,), pl=(40,), pr=(40,)),
        120: dict(fr=(-.128, -.060, 0), hr=(0,), fl=(.140, .070, 0), hl=(0,)),
    }, end=STAND, late=dict(head=1), layer=life)


SHOVE = dict(back=.90, until=54, length=84)


def shoved(f):
    """Metres that the shove has carried him back: the game moves him, the clip stays in place."""
    u = min(1, max(0, (f - 2) / (SHOVE["until"] - 2)))
    return SHOVE["back"] * (1 - (1 - u) ** 2.2)


def pushed():
    """Shoved off: the chest goes first, the arms are left behind and three late steps catch him."""
    # Where the feet are on the street, not under him: (frame, x, metres back, lift, heel).
    left = ((0, .140, .130, 0, 24), (4, .140, .130, 0, 28), (13, .165, .36, .075, 16), (20, .175, .60, 0, 10), (24, .175, .60, 0, 0), (40, .175, .60, 0, 0), (48, .160, .72, .045, 14), (56, .145, .83, 0, 0), (84, .140, .83, 0, 0))
    right = ((0, -.120, -.300, 0, 0), (3, -.120, -.28, 0, -8), (8, -.122, -.10, .020, -18), (14, -.125, .12, .012, -20), (20, -.130, .36, .008, -14), (28, -.150, .66, .050, 4), (37, -.160, .90, 0, 12), (42, -.160, .90, 0, 0), (62, -.160, .90, 0, 0), (71, -.140, .925, .025, 12), (79, -.128, .96, 0, 0), (84, -.128, .96, 0, 0))
    tracks = {s: curve([(q[0], q[1:]) for q in keys], SHOVE["length"], False) for s, keys in (("l", left), ("r", right))}

    def feet(f, c):
        for s, row in tracks.items():
            x, back, lift, heel = row[f]
            c["f" + s], c["h" + s], c["t" + s] = (x, shoved(f) - back, max(0, lift)), (heel,), (smooth(0, .03, lift),)
    return act(SHOVE["length"], False, {
        0: HOLD,
        5: dict(pos=(.004, .010, .858), hips=(0, 1, 5), spine=(-6, 0, 2), chest=(-12, 0, 2), neck=(12, 0, 0), head=(16, -5, 3), al=(.080, .430, .060), ar=(.090, .440, .090), wl=(26,), wr=(26,), sl=(8, 16), sr=(8, 16)),
        13: dict(pos=(.010, -.075, .846), hips=(-9, 2, 2), spine=(-9, 1, 0), chest=(-12, 2, -4), neck=(-2, 1, 0), head=(-6, 0, 0), al=(.330, .270, .110), ar=(.300, .330, .130), el=(.40, -.70, -.60), er=(.40, -.70, -.60), pl=(50,), pr=(50,), wl=(10,), wr=(10,)),
        24: dict(pos=(.040, -.045, .822), hips=(2, 6, -6), spine=(2, 2, -2), chest=(3, 4, -10), neck=(5, 2, -2), head=(6, 6, -4), al=(.420, -.010, -.180), ar=(.330, .230, -.230), el=(.10, -1, -.20), er=(.20, -.90, -.30), pl=(36,), pr=(40,), sl=(6, -4), sr=(4, 4)),
        36: dict(pos=(-.030, -.055, .826), hips=(9, -5, 5), spine=(8, -2, 3), chest=(11, -4, 11), neck=(9, -2, 3), head=(12, -8, 6), al=(.250, .220, -.380), ar=(.330, -.060, -.330), el=(.30, -.90, -.10), er=(.10, -1, -.10), pl=(32,), pr=(34,), sl=(2, 6), sr=(4, -4)),
        50: dict(pos=(.024, .006, .842), hips=(13, 3, -4), spine=(11, 1, -1), chest=(18, 0, -2), neck=(15, 1, -2), head=(20, 4, -4), al=(.110, .010, -.520), ar=(.090, .200, -.480), el=(.35, -1, 0), er=(.35, -1, 0), pl=(16,), pr=(12,), sl=(-2, 6), sr=(-2, 9)),
        64: dict(pos=(-.014, .012, .876), hips=(7, 4, -4), spine=(9, 1, 0), chest=(15, -4, 5), neck=(14, 3, -3), head=(19, 11, -9), al=(.045, .060, -.531), ar=(.045, .060, -.530)),
    }, end=STAND, late=dict(neck=1, head=2), layer=feet)


# On his back, the feet where he stood and the head away from whoever knocked him down.
LYING = dict(
    pos=(.010, -.330, .128), hips=(-89, 2, 3), spine=(1, 0, 1), chest=(2, 0, 2), neck=(8, 0, -3), head=(4, 6, -24),
    al=(.385, -.150, .085), ar=(.330, .330, -.030), el=(.30, -.40, -.35), er=(1, -.20, .10), pl=(-60,), pr=(80,), wl=(6,), wr=(-6,), sl=(8, -6), sr=(0, -4),
    gl=(.330, -.540, .075, 0, 100), gr=(-.300, 0, .100, 0, 120),
    fl=(.235, .405, 0), fr=(-.170, .478, 0), hl=(-58,), hr=(-74,), yl=(42,), yr=(34,), tl=(1,), tr=(1,), kl=(.80, 0, 1), kr=(.40, 0, 1), brim=(78,),
)
FALL = dict(seat=26, back=34, still=66, length=84)


def fall():
    """The blow takes the chest, the knees go, he sits down hard, and the back and the head follow."""
    def life(f, c):
        # What hits the ground bounces a little.
        for at, name, size in ((FALL["seat"], "pos", .022), (FALL["back"], "chest", 5), (FALL["back"] + 4, "head", 9)):
            u = f - at
            if u > 0:
                k = size * math.exp(-u / 5) * abs(math.sin(u / 4))
                plus(c, name, *((0, 0, k) if name == "pos" else (k, 0, 0)))
    return act(FALL["length"], False, {
        0: {**STAND},
        4: dict(pos=(-.004, -.030, .880), hips=(-6, 1, -5), spine=(-6, 0, -3), chest=(-9, 0, -6), neck=(10, 1, 0), head=(18, 4, 2), al=(.080, .180, -.480), ar=(.090, .230, -.450), sl=(4, 10), sr=(4, 12)),
        12: dict(pos=(.010, -.140, .760), hips=(-14, 3, -6), spine=(-6, 1, -2), chest=(-6, 2, -5), neck=(6, 1, 0), head=(12, 3, 0), al=(.260, .380, .020), ar=(.240, .400, .060), el=(.50, -.50, -.60), er=(.50, -.50, -.60), pl=(50,), pr=(50,), wl=(8,), wr=(8,),
                 fl=(.155, .200, .040), hl=(-14,), fr=(-.128, -.030, 0), hr=(10,), yl=(16,), kl=(.20, 1, .1), kr=(.24, 1, .1)),
        20: dict(pos=(.012, -.265, .400), hips=(-18, 3, -4), spine=(2, 1, -1), chest=(4, 1, -3), neck=(8, 1, 0), head=(14, 2, 0), al=(.350, .300, -.080), ar=(.330, .360, -.060), fl=(.185, .360, .050), hl=(-26,), fr=(-.140, .160, .012), hr=(-4,), kl=(.30, .8, .6), kr=(.30, .8, .6)),
        FALL["seat"]: dict(pos=(.012, -.320, .172), hips=(-34, 3, 0), spine=(6, 0, 0), chest=(8, 0, 0), neck=(12, 0, 0), head=(16, 2, -2), al=(.380, .200, .060), ar=(.360, .300, .090), sl=(8, 6), sr=(8, 6), fl=(.200, .430, .040), hl=(-40,), fr=(-.148, .360, .020), hr=(-24,), kl=(.40, .4, 1), kr=(.30, .4, 1), brim=(0,)),
        30: dict(pos=(.011, -.330, .186)),
        FALL["back"]: dict(pos=(.010, -.335, .130), hips=(-84, 2, 2), spine=(3, 0, 1), chest=(3, 0, 2), neck=(16, 0, -1), head=(18, 2, -4), al=(.420, .000, .210), ar=(.390, .160, .250), el=(.35, -.30, -.80), er=(.60, -.20, -.80), pl=(10,), pr=(60,), sl=(8, 0), sr=(6, 0), fl=(.215, .440, .150), hl=(-58,), fr=(-.150, .440, .110), hr=(-52,), brim=(6,)),
        FALL["back"] + 5: dict(hips=(-89, 2, 3), neck=(8, 0, -2), head=(4, 3, -8), brim=(74,), chest=(2, 0, 2), spine=(1, 0, 1)),
        46: dict(al=(.385, -.150, .085), ar=(.350, .290, -.020), sl=(8, -6), sr=(0, -4), fl=(.220, .420, 0), fr=(-.160, .465, 0), hl=(-64,), hr=(-74,), yl=(36,), yr=(28,), kl=(.50, 0, 1), kr=(.30, 0, 1), pos=(.010, -.330, .128), el=(.30, -.40, -.35), er=(1, -.20, .10), pl=(-60,), pr=(80,)),
        52: dict(head=(4, 4, -10)),
        FALL["still"]: LYING,
    }, end=LYING, layer=life)


def get_up():
    """As a sick man would: sits up on one hand, gathers his feet, tips forward over them and unrolls."""
    def life(f, c):
        # The arms shake while they carry him.
        k = smooth(50, 60, f) * (1 - smooth(120, 132, f))
        plus(c, "chest", .5 * k * wave(f / 6.5), .7 * k * wave(f / 8))
    return act(228, False, {
        0: LYING,
        16: dict(chest=(4, 0, 2), head=(6, 5, -16), neck=(12, 0, -2), brim=(66,), ar=(.330, .330, -.020), fl=(.235, .405, 0), hl=(-58,)),
        # The left hand looks for the ground beside him.
        34: dict(pos=(.006, -.330, .142), hips=(-80, 0, 2), spine=(8, 0, 1), chest=(12, 0, 0), neck=(22, 0, 0), head=(16, 3, -6), brim=(10,), al=(.260, -.060, -.140), ar=(.260, .360, .030), el=(.50, -1, .30), er=(.70, -.30, -.60), pl=(20,), pr=(60,), wl=(-10,), wr=(10,), sl=(6, -10), sr=(4, 4),
                 gl=(.330, -.520, .100, .6, 100), fl=(.205, .400, 0), hl=(-40,), fr=(-.150, .420, 0), hr=(-52,), kl=(.35, .1, 1), kr=(.25, .1, 1)),
        44: dict(ar=(.170, .420, .070), er=(.80, -.30, -.40), wr=(4,)),
        54: dict(pos=(.012, -.325, .166), hips=(-46, 4, 4), spine=(14, 1, 3), chest=(16, 1, 4), neck=(20, 0, 0), head=(20, 0, 0), brim=(0,), al=(.200, -.160, -.440), ar=(.095, .480, .012), el=(.40, -1, .20), er=(.90, -.20, -.20), pl=(60,), pr=(40,), wl=(-34,), wr=(24,), sl=(8, -10), sr=(6, 14),
                 gl=(.310, -.470, .084, 1, 100), fl=(.180, .300, 0), hl=(-14,), fr=(-.150, .360, 0), hr=(-34,)),
        64: dict(ar=(.110, .480, -.034), wr=(24,)),
        74: dict(pos=(.016, -.315, .172), hips=(-22, 5, 3), spine=(18, 1, 3), chest=(20, 1, 4), neck=(16, 0, 0), head=(20, 3, -4), al=(.150, -.220, -.440), ar=(.180, .450, -.125), er=(1, -.20, 0), wl=(-40,), wr=(16,), sl=(10, -8), sr=(4, 14),
                 gl=(.310, -.470, .084, 1, 100), fl=(.165, .180, .010), hl=(4,), fr=(-.145, .270, .012), hr=(-10,), yl=(22,), yr=(22,), kl=(.40, .3, 1), kr=(.30, .3, 1)),
        84: dict(gl=(.310, -.430, .150, .5, 100)),
        94: dict(pos=(.014, -.290, .166), hips=(-4, 4, 2), spine=(22, 1, 1), chest=(24, 0, 2), neck=(14, 0, 0), head=(16, 4, -4), al=(.205, .050, -.335), ar=(.190, .390, -.240), er=(1, -.40, -.10), wr=(8,), wl=(-10,), gl=(.310, -.380, .150, 0, 100),
                 fl=(.155, .100, 0), hl=(0,), fr=(-.140, .140, 0), hr=(0,), kl=(.36, .5, 1), kr=(.30, .5, 1)),
        # Over the feet: the hand behind lets go, the other one leans on the knee.
        114: dict(pos=(.006, -.170, .265), hips=(28, 2, 1), spine=(24, 0, 0), chest=(22, 0, 0), neck=(6, 0, 0), head=(6, 2, -2), al=(.185, .275, -.270), ar=(.110, .330, -.250), wl=(4,), sl=(4, 6), sr=(4, 12), gl=(.310, -.380, .150, 0, 100),
                  el=(.55, -.80, 0), er=(.60, -.70, -.20), pl=(40,), pr=(44,), fl=(.150, .085, 0), hl=(8,), fr=(-.136, .060, 0), hr=(10,), kl=(.36, 1, .4), kr=(.34, 1, .4)),
        136: dict(pos=(-.004, -.045, .520), hips=(44, 1, 0), spine=(22, 0, 0), chest=(20, 0, 0), neck=(6, 0, 0), head=(10, 2, -2), al=(.130, .250, -.370), ar=(.110, .270, -.360), sl=(0, 10), sr=(0, 12), pl=(30,), pr=(30,), wl=(4,), wr=(4,), fl=(.142, .072, 0), hl=(0,), fr=(-.130, -.030, 0), hr=(0,), kl=(.24, 1, 0), kr=(.28, 1, 0),
                  gl=(.300, 0, .100, 0, 120)),
        160: dict(pos=(-.012, -.040, .735), hips=(38, 2, -2), spine=(20, 0, 0), chest=(20, -1, 2), neck=(14, 1, 0), head=(20, 4, -3), al=(.080, .080, -.525), ar=(.070, .110, -.515), el=(.35, -1, 0), er=(.35, -1, 0), pl=(16,), pr=(12,), sl=(-3, 9), sr=(-5, 12), fl=(.140, .070, 0), fr=(-.128, -.060, 0), yl=(12,), yr=(20,), kl=(.14, 1, 0), kr=(.20, 1, 0)),
        186: dict(pos=(-.022, .000, .862), hips=(16, 3, -4), spine=(15, 1, 0), chest=(19, -4, 5), neck=(18, 3, -2), head=(24, 8, -6), al=(.050, .060, -.530), ar=(.050, .100, -.520)),
        206: dict(pos=(.012, .004, .884), hips=(4, -1, -2), spine=(8, 0, 1), chest=(14, 1, 3), neck=(15, 0, -1), head=(20, 1, -4), al=(.060, .020, -.535), ar=(.035, .070, -.528)),
    }, end=STAND, late=dict(head=2), layer=life)


CRY = ((84, 112, 1.0), (128, 172, .85))     # when he seems to call out, and how loud


def pregon():
    """He stops, lifts a hand to his mouth and calls as on any morning. Nobody comes."""
    def life(f, c):
        call = sum(k * smooth(a, a + 7, f) * (1 - smooth(b - 12, b, f)) for a, b, k in CRY)
        # The air goes in before each call and is pushed out during it.
        fill = sum(k * smooth(a - 20, a - 4, f) * (1 - smooth(a, b, f)) for a, b, k in CRY)
        plus(c, "chest", -5 * fill + 3 * call)
        plus(c, "spine", -2 * fill + 1.5 * call)
        plus(c, "head", -5 * call - 1.2 * call * wave(f / 9), 2 * call * wave(f / 30))
        for s in "lr":
            plus(c, "s" + s, 4 * fill, 0)
    HAND = dict(ar=(.036, .232, -.026), er=(.30, -.10, -.95), pr=(-20,), wr=(8,), sr=(3, 12))
    return act(264, False, {
        0: {**STAND},
        22: dict(pos=(-.006, .014, .890), hips=(4, 1, -1), spine=(7, 0, 1), chest=(10, -1, 3), neck=(8, 1, -1), head=(6, 3, -3), al=(.055, .040, -.534), ar=(.050, .100, -.522), er=(.35, -1, 0), pr=(24,), wr=(10,), sr=(-3, 9)),
        44: dict(ar=(.050, .300, -.250), er=(.45, -.40, -.80), pr=(6,), wr=(6,), sr=(2, 12), head=(2, 0, 0), chest=(8, 0, 2)),
        62: dict(pos=(.004, .012, .896), hips=(2, 0, 2), spine=(3, 0, 1), chest=(3, 1, 4), neck=(0, 0, 4), head=(-5, -3, 8), al=(.060, .030, -.535), **HAND),
        120: dict(pos=(.010, .014, .895), hips=(2, -1, 4), spine=(3, 0, 2), chest=(3, 1, 7), neck=(0, 0, 7), head=(-5, -4, 12), al=(.060, .030, -.535), **HAND),
        # He waits, the hand still there; then it forgets what it went up for.
        178: dict(pos=(-.004, .016, .893), hips=(3, 0, -2), spine=(4, 0, -1), chest=(5, 0, -2), neck=(2, 1, -4), head=(-1, 2, -10), **HAND),
        204: dict(pos=(-.008, .016, .891), hips=(4, 1, -3), spine=(5, 0, 0), chest=(8, -1, 0), neck=(6, 1, -3), head=(6, 5, -10), ar=(.015, .300, -.030), er=(.55, -.10, -.80), pr=(-10,), wr=(14,), sr=(1, 12)),
        232: dict(pos=(-.014, .014, .886), hips=(5, 2, -3), spine=(8, 0, 1), chest=(14, -3, 4), neck=(14, 2, -3), head=(20, 8, -9), ar=(.060, .210, -.440), er=(.42, -.80, -.30), pr=(16,), wr=(14,), sr=(-4, 9), al=(.050, .035, -.535)),
        250: dict(ar=(.042, .070, -.530), er=(.35, -1, 0), pr=(24,), wr=(10,), sr=(-6, 9)),
    }, end=STAND, late=dict(head=3), layer=life)


CLIPS = {f.__name__: f for f in (idle, search, walk, chase, notice, grab, pushed, fall, get_up, pregon)}
LOOPED = {"idle", "search", "walk", "chase"}
_poses = {}
# Moments that two clips share: there the wool lies the same in both, and the hold closes on itself.
MEET = {"idle": {0: "stand"}, "notice": {0: "stand", 72: "alert"}, "grab": {0: "alert", GRAB["hold"][0]: "hold", GRAB["hold"][1]: "hold", GRAB["length"]: "stand"}, "pushed": {0: "hold", SHOVE["length"]: "stand"},
        "fall": {0: "stand", FALL["still"]: "lying", FALL["length"]: "lying"}, "get_up": {0: "lying", 228: "stand"}, "pregon": {0: "stand", 264: "stand"}}
WOOL = [b for b in BONES if b.split(".")[0] in ("drape", "flap_f", "flap_b", "drape_f", "drape_b")]


def woollen(name, poses):
    """Move the eight bones of the ruana as the fit found them, seen from the chest."""
    path = os.path.join(CACHE, "fit.npz")
    if not os.path.exists(path):
        return poses
    kept = np.load(path)
    frames, turns, shifts = (kept[f"{name}_{k}"] for k in ("frames", "turns", "spots"))      # turns are quaternions: frame, bone, 4
    count = len(poses) - 1
    row = np.concatenate([turns.reshape(len(frames), -1), shifts.reshape(len(frames), -1)], 1)
    tracks = curve([(int(f), q) for f, q in zip(frames, row)], count, name in LOOPED)
    k = len(WOOL) * 4
    for pose, q in zip(poses, tracks):
        chest, root = pose.turn["chest"], pose.place("chest") - pose.turn["chest"] @ joint("chest")
        for n, b in enumerate(WOOL):
            pose.turn[b] = chest @ Quaternion(q[n * 4:n * 4 + 4]).normalized().to_matrix()
            pose.spot[b] = root + chest @ V(q[k + n * 3:k + n * 3 + 3])
    return poses


def poses_of(name):
    """Every frame of a clip as a pose, with what hangs already hanging."""
    if name not in _poses:
        rows = CLIPS[name]()
        _poses[name] = woollen(name, hang([Pose(c) for c in rows], name in LOOPED, MEET.get(name, ())))
    return _poses[name]


# -- the ruana on the bones ---------------------------------------------------------------------------
def fitted(obj, rig):
    """Weights of the ruana; those of the corners that the fit knows, given to the rest by nearness."""
    path = os.path.join(CACHE, "fit.npz")
    if os.path.exists(path):
        return dress(obj, np.load(path), rig)
    bind(obj, [{"chest": 1}] * len(obj.data.vertices), rig)


# -- the clips on the bones ------------------------------------------------------------------------------
def local(rig, pose, rest={}):
    """Rotation of every bone on top of its parent, as Blender keys it, and the shift of the hips."""
    if not rest:
        rest.update({b.name: b.matrix_local.copy() for b in rig.data.bones})
    world = {b: Matrix.Translation(pose.place(b)) @ pose.turn[b].to_4x4() @ rest[b].to_3x3().to_4x4() for b in BONES}
    out = {}
    for b in BONES:
        up = PARENT[b]
        m = rest[b].inverted() @ world[b] if not up else (rest[up].inverted() @ rest[b]).inverted() @ world[up].inverted() @ world[b]
        out[b] = m.to_quaternion(), m.translation.copy()
    return out


def strike(rig, pose):
    for b, (turn, shift) in local(rig, pose).items():
        rig.pose.bones[b].rotation_quaternion = turn
        if b == "hips" or b in WOOL:
            rig.pose.bones[b].location = shift


# -- pictures ----------------------------------------------------------------------------------------------
VIEWS = {"front": (V((-1.85, -3.05, 1.35)), V((0, -.10, .84)), 62), "side": (V((-3.6, -.12, 1.05)), V((0, -.12, .84)), 62), "left": (V((1.85, -3.05, 1.35)), V((0, -.10, .84)), 62), "back": (V((1.4, 3.3, 1.6)), V((0, 0, .84)), 62),
         "straight": (V((0, -3.7, 1.35)), V((0, -.1, .84)), 62), "lie": (V((-2.6, -2.7, 2.0)), V((0, .20, .42)), 54), "lieside": (V((-3.9, .20, .85)), V((0, .20, .60)), 54), "top": (V((-.6, -.4, 4.2)), V((0, .2, .4)), 50),
         "bust": (V((-.95, -1.55, 1.55)), V((0, -.14, 1.25)), 50), "hands": (V((.05, -1.9, 1.5)), V((0, -.2, 1.15)), 50), "bustside": (V((-1.9, -.35, 1.45)), V((0, -.17, 1.22)), 50), "bustleft": (V((.95, -1.55, 1.55)), V((0, -.14, 1.25)), 50),
         "feet": (V((-1.7, -1.1, .55)), V((0, -.05, .22)), 50)}


def studio(size):
    """Workbench: flat palette colours, one light and cast shadows, a few milliseconds a picture."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    shade = scene.display.shading
    shade.light, shade.color_type, shade.show_shadows, shade.show_cavity = "STUDIO", "TEXTURE", True, False
    shade.shadow_intensity = .35
    scene.display.light_direction = (-.35, .45, .80)
    scene.display.render_aa = "5"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 1.1
    scene.render.image_settings.file_format = "PNG"
    if not scene.world:
        scene.world = bpy.data.worlds.new("sheet")
    scene.world.color = (.30, .42, .55)
    if not bpy.data.objects.get("floor"):
        mesh = bpy.data.meshes.new("floor")
        n, k = 24, .25
        verts = [((i - n / 2) * k, (j - n / 2) * k, 0) for j in range(n + 1) for i in range(n + 1)]
        faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
        mesh.from_pydata(verts, [], faces)
        uv = mesh.uv_layers.new(name="UVMap")
        for f in mesh.polygons:
            spot = kit.swatch_uv("sidewalk" if (f.index % n + f.index // n) % 2 else "slab_a")
            for l in f.loop_indices:
                uv.data[l].uv = spot
        mesh.materials.append(kit.materials()[0])
        scene.collection.objects.link(bpy.data.objects.new("floor", mesh))


def snap(view, folder, name, shift=0.0):
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        cam = scene.camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(cam)
    eye, target, cam.data.lens = VIEWS[view]
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(folder, name + ".png")
    bpy.ops.render.render(write_still=True)
    return scene.render.filepath


def pixels(path):
    image = bpy.data.images.load(path)
    w, h = image.size
    data = np.empty(w * h * 4, dtype="f4")
    image.pixels.foreach_get(data)
    bpy.data.images.remove(image)
    return data.reshape(h, w, 4)[::-1]


def sheet(path, frames, views, put, columns, size=(300, 360)):
    """A row of moments per view; `put(frame)` sets the scene."""
    studio(size)
    w, h = size
    lines = math.ceil(len(frames) / columns)
    out = np.ones((h * lines * len(views), w * columns, 4), dtype="f4")
    with tempfile.TemporaryDirectory() as folder:
        for n, f in enumerate(frames):
            put(f)
            for k, view in enumerate(views):
                y, x = (k * lines + n // columns) * h, n % columns * w
                out[y:y + h, x:x + w] = pixels(snap(view, folder, f"{n}_{k}"))
                out[y:y + 2, x:x + w] = out[y:y + h, x:x + 2] = (1, 1, 1, 1)
                # Frame number, as a bar of tens and units: long ticks are ten frames.
                for t in range(f // 10):
                    out[y + 6:y + 18, x + 8 + t * 6:x + 11 + t * 6] = (.1, .1, .1, 1)
                for t in range(f % 10):
                    out[y + 22:y + 28, x + 8 + t * 6:x + 11 + t * 6] = (.1, .1, .1, 1)
    image = bpy.data.images.new("sheet", w * columns, h * lines * len(views), alpha=False)
    image.pixels.foreach_set(out[::-1].ravel())
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()
    bpy.data.images.remove(image)
    print("SHEET", path, frames)


def sheets(folder, who, clips, count=12, views=None, columns=6, size=(300, 360)):
    rig, _ = build(who)
    for clip in clips:
        name, _, span = clip.partition(":")
        poses = poses_of(name)
        last = len(poses) - 1
        a, b = (int(q) for q in span.split("-")) if span else (0, last)
        frames = [round(a + (b - a) * n / (count if name in LOOPED and not span else count - 1)) for n in range(count)]
        low = name in ("fall", "get_up")
        looks = views or (("lie", "lieside") if low else ("front", "side"))
        sheet(os.path.join(folder, f"{who}_{clip.replace(':', '_')}_{'_'.join(looks)}.png"), frames, looks, lambda f: strike(rig, poses[f]), columns, size)


# -- the ruana, simulated -------------------------------------------------------------------------------
# Frames of every clip that the weights have to follow.
TAKES = {"idle": 40, "search": 32, "walk": 8, "chase": 4, "notice": 12, "grab": 7, "pushed": 7, "fall": 6, "get_up": 12, "pregon": 12}


class Skin:
    """Points, facets and weights of a finished mesh, to move it without Blender."""

    def __init__(self, objects, keep=None):
        points, weights, faces, base_ = [], [], [], 0
        for obj in objects:
            names = {g.index: INDEX[g.name] for g in obj.vertex_groups}
            table = np.zeros((len(obj.data.vertices), len(BONES)))
            for v in obj.data.vertices:
                for g in v.groups:
                    table[v.index, names[g.group]] = g.weight
            table /= table.sum(1, keepdims=True)
            points.append(np.array([v.co for v in obj.data.vertices]))
            weights.append(table)
            faces += [[n + base_ for n in f.vertices] for f in obj.data.polygons]
            base_ += len(table)
        self.points, self.weights, self.faces = np.vstack(points), np.vstack(weights), faces
        if keep:
            self.faces = [f for f in faces if keep(self.weights[f].mean(0))]

    def at(self, now):
        return carry(self.points, self.weights, now)


def share(row, *stems):
    return sum(row[INDEX[b]] for b in BONES if b.split(".")[0] in stems)


def dressed():
    """What the ruana lies on: him without his hands, hat and apron."""
    path = os.path.join(CACHE, "fit.npz")
    aside = path + ".aside"
    if os.path.exists(path):
        os.replace(path, aside)             # building him must not depend on an older fit
    try:
        rig, made = build("infectado_ruana", merged=False)
    finally:
        if os.path.exists(aside):
            os.replace(aside, path)
    skin = Skin([made[n] for n in ("torso", "arms", "legs")], lambda row: share(row, "hand", "foot", "toes") < .5)
    for obj in [*made.values(), rig]:
        bpy.data.objects.remove(obj, do_unlink=True)
    return skin


def film(obj, takes, folder):
    """Play a list of point sets on a mesh, one per frame, ahead of its other modifiers."""
    path = os.path.join(folder, obj.name + ".pc2")
    data = np.asarray(takes, dtype="<f4")
    with open(path, "wb") as f:
        f.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, data.shape[1], 1.0, 1.0, data.shape[0]))
        f.write(data.tobytes())
    mod = obj.modifiers.new("film", "MESH_CACHE")
    mod.cache_format, mod.filepath, mod.frame_start = "PC2", path, 1
    mod.forward_axis, mod.up_axis = "POS_Y", "POS_Z"


def neutral_pose():
    pose = Pose({k: tuple(v) for k, v in STAND.items()})
    pose.turn = {b: Matrix.Identity(3) for b in BONES}
    pose.hips = joint("hips")
    return pose


def between(a, b, t):
    pose = neutral_pose()
    pose.turn = {n: a.turn[n].to_quaternion().slerp(b.turn[n].to_quaternion(), t).to_matrix() for n in BONES}
    pose.hips = a.hips.lerp(b.hips, t)
    return pose


SETTLE, PASSAGE, HOLD_ON = 70, 60, .5
SLOW = {"chase", "grab", "pushed", "fall", "get_up"}


def spread(pose):
    c = dict(pose.c, al=(.44, .16, -.12), ar=(.44, .16, -.12), el=(.3, -.4, -.8), er=(.3, -.4, -.8), sl=(4, 4), sr=(4, 4))
    return Pose(c)


def simulate(name):
    """Drop the approved square of wool on him, bring him into a clip and play it; keeps the drapes."""
    skin, poses = dressed(), poses_of(name)
    loop = name in LOOPED
    count = len(poses) - 1 if loop else len(poses)
    played = [poses[n % count] for n in range(count * (2 if loop and count < 110 else 1))]
    still = neutral_pose()
    # He gets up in the same wool that he fell in.
    before = []
    if name == "get_up":
        down = poses_of("fall")
        before = [down[f] for f in sorted({*range(0, len(down), TAKES["fall"]), *MEET["fall"], len(down) - 1})]
    first = (before or played)[0]
    # On the way to a pose with the arms ahead they open first, as when one lifts a blanket from below.
    ways = [still, spread(first), first] if first.c["ar"][1] > .3 else [still, first]
    take = [still] * SETTLE
    for a, b in zip(ways, ways[1:]):
        take += [between(a, b, smooth(0, 1, (k + 1) / (PASSAGE // (len(ways) - 1) + 1))) for k in range(PASSAGE // (len(ways) - 1))]
    take += [first] * 24
    wanted, notes = sorted({*range(0, count, TAKES[name]), *MEET.get(name, {}), *(() if loop else (count - 1,))}), {}
    for pose in before:
        take += [between(take[-1], pose, smooth(0, 1, (k + 1) / 16)) for k in range(16)] + [pose] * 10
    if name in SLOW:
        # Laid pose by pose, as the approved lunge was: what flies in a fast take no bone can follow.
        for f in wanted * (2 if loop else 1):
            if name in ("grab", "pushed") and f == wanted[1]:
                take += [between(take[-1], spread(poses[f]), smooth(0, 1, (k + 1) / 30)) for k in range(30)] + [spread(poses[f])] * 10
            take += [between(take[-1], poses[f], smooth(0, 1, (k + 1) / 16)) for k in range(16)] + [poses[f]] * 10
            notes[len(take)] = f
    else:
        take += played
        notes = {len(take) - count + f + 1: f for f in wanted}
    notes[SETTLE] = "rest"
    moments = [moment(p) for p in take]
    scene = bpy.context.scene
    mesh = bpy.data.meshes.new("dummy")
    mesh.from_pydata([V(q) for q in skin.points], [], skin.faces)
    dummy = bpy.data.objects.new("dummy", mesh)
    scene.collection.objects.link(dummy)
    shelf = tempfile.TemporaryDirectory()
    film(dummy, [skin.at(now) for now in moments], shelf.name)
    dummy.modifiers.new("hit", "COLLISION")
    dummy.collision.thickness_outer, dummy.collision.thickness_inner, dummy.collision.cloth_friction = .020, .08, 30
    # Under him there has to be room for the cloth.
    low = -.035 if name in ("fall", "get_up") else 0
    mesh = bpy.data.meshes.new("street")
    mesh.from_pydata([(-3, -3, low), (3, -3, low), (3, 3, low), (-3, 3, low)], [], [(0, 1, 2, 3)])
    street = bpy.data.objects.new("street", mesh)
    scene.collection.objects.link(street)
    street.modifiers.new("hit", "COLLISION")
    street.collision.thickness_outer, street.collision.cloth_friction = .008, 12

    # The same blanket as in zombie_ruana.py.
    half, unit, hole = base.CLOTH // 2, base.UNIT, base.HOLE
    index, verts, faces = {}, [], []
    spine = [V(q) for q in base.POSES["rest"]["spine"]]
    for i in range(base.CLOTH + 1):
        for j in range(base.CLOTH + 1):
            x, y = (i - half) * unit, (j - half) * unit
            if abs(i - half) < hole and abs(j - half) < hole:
                continue
            # The front is sewn while it is simulated: he wears it closed, and so it stays over his arms.
            for flank in (0,):
                index[i, j, flank] = len(verts)
                if max(abs(i - half), abs(j - half)) == hole:
                    a = math.atan2(j - half, i - half)
                    verts.append(spine[4].lerp(spine[5], .92) + V((.104 * math.cos(a) + flank * .004, .098 * math.sin(a), .004 + .022 * math.sin(a))))
                else:
                    verts.append(V((x + flank * .004, y + .01, 1.475 - .10 * max(0, (abs(x) - .16)) - .02 * abs(y))))
    corner = lambda i, j, right: index.get((i, j, 0), index.get((i, j, 1 if right else -1)))
    for i in range(base.CLOTH):
        for j in range(base.CLOTH):
            quad = [corner(a, b, i >= half) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if None not in quad:
                faces.append(quad)
    mesh = bpy.data.meshes.new("cloth")
    mesh.from_pydata(verts, [], faces)
    cloth = bpy.data.objects.new("cloth", mesh)
    scene.collection.objects.link(cloth)
    pins = [n for (i, j, _), n in index.items() if max(abs(i - half), abs(j - half)) == hole]
    cloth.vertex_groups.new(name="pin").add(pins, 1.0, "REPLACE")
    # Wool does not slide on a sleeve: its line over the arms is held softly where it lies at rest.
    seat = np.array(verts)
    hold = np.zeros((len(verts), len(BONES)))
    hold[:, INDEX["chest"]] = 1
    laid, arms = drapes(), KDTree(len(skin.points))
    for n, (q, row) in enumerate(zip(skin.points, skin.weights)):
        if share(row, "upper_arm", "forearm") > .5:
            arms.insert(q, n)
    arms.balance()
    line = [n for (i, j, _), n in index.items() if abs(j - half) <= 2 and 6 <= abs(i - half) <= 11]
    for (i, j, k), n in index.items():
        if abs(j - half) <= 2 and 6 <= abs(i - half) <= 11:
            seat[n] = laid[i, j, k]
            hold[n] = np.mean([skin.weights[m] for _, m, _ in arms.find_n(seat[n], 4)], 0)
    cloth.vertex_groups["pin"].add(line, HOLD_ON, "REPLACE")
    film(cloth, [carry(seat, hold, now) for now in moments], shelf.name)
    mod = cloth.modifiers.new("cloth", "CLOTH")
    s = mod.settings
    s.quality = 7
    s.time_scale = 25 / FPS * 1.5
    s.vertex_group_mass = "pin"
    s.mass = .6
    s.tension_stiffness = s.compression_stiffness = 35
    s.shear_stiffness, s.bending_stiffness, s.air_damping = 6, 6, 3
    s.tension_damping = s.compression_damping = s.shear_damping = 12
    hit = mod.collision_settings
    hit.collision_quality, hit.distance_min, hit.use_self_collision = 3, .012, False
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, len(take)
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, len(take)
    kept = {}
    for n in range(1, len(take) + 1):
        scene.frame_set(n)
        if n in notes:
            shape = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            kept[notes[n]] = np.array([v.co for v in shape.vertices])
    np.savez(os.path.join(CACHE, f"cloth_{name}.npz"), keys=np.array(list(index)), rest=kept["rest"], frames=np.array(wanted), drapes=np.array([kept[f] for f in wanted]), faces=np.array(faces))
    print("CLOTH", name, len(take), "frames")


def stripe(i):
    """Colour of the wool at a column of the fine grid."""
    edge = 0
    for width, color in base.STRIPES:
        edge += width
        if abs(i + .5 - base.CLOTH // 2) < edge:
            return color
    return "wool_dk"


def drape_sheets(folder, clips, views):
    """Pictures of the simulation itself, before it is turned into weights."""
    rig, made = build("infectado_ruana", merged=False)
    made["ruana"].hide_render = True
    for name in clips:
        kept = np.load(os.path.join(CACHE, f"cloth_{name}.npz"))
        mesh = bpy.data.meshes.new("wool")
        mesh.from_pydata([V(q) for q in kept["rest"]], [], [tuple(int(n) for n in f) for f in kept["faces"]])
        uv = mesh.uv_layers.new(name="UVMap")
        for f in mesh.polygons:
            spot = kit.swatch_uv(stripe(min(kept["keys"][n][0] for n in f.vertices)))
            for l in f.loop_indices:
                uv.data[l].uv = spot
        mesh.materials.append(kit.materials()[0])
        wool = bpy.data.objects.new("wool", mesh)
        bpy.context.scene.collection.objects.link(wool)
        poses, frames = poses_of(name), [int(f) for f in kept["frames"]]

        def put(f):
            strike(rig, poses[f])
            mesh.vertices.foreach_set("co", kept["drapes"][frames.index(f)].ravel().astype("f4"))
            mesh.update()
        some = frames if len(frames) <= 12 else [frames[round(k * (len(frames) - 1) / 11)] for k in range(12)]
        sheet(os.path.join(folder, f"wool_{name}.png"), some, views or ("front", "side"), put, 6)
        bpy.data.objects.remove(wool, do_unlink=True)


# -- from drapes to weights ----------------------------------------------------------------------------
MOVERS = [b for b in BONES if b.split(".")[0] in ("chest", "clavicle", "upper_arm", "forearm")] + WOOL
MOVING = [INDEX[b] for b in MOVERS]
LAYER = .012                       # the ruana is this thick
ROOM = .010                        # and stays this far off him


def simplex(w, free):
    """Nearest weights that are positive, add up to one and use only the free bones; a row per corner."""
    w = np.where(free, w, -1e9)
    s = -np.sort(-w, 1)
    c = np.cumsum(s, 1) - 1
    k = np.arange(1, w.shape[1] + 1)
    n = np.maximum((s - c / k > 0).sum(1), 1)
    t = c[np.arange(len(w)), n - 1] / n
    return np.maximum(w - t[:, None], 0)


def solve(grams, near, free, start, soft, turns=700):
    """Weights that leave the least error, each corner drawn a little towards its neighbours."""
    top = np.linalg.eigvalsh(grams)[:, -1][:, None] + soft
    w, y, t = start.copy(), start.copy(), 1.0
    for _ in range(turns):
        slope = np.einsum("nab,nb->na", grams, y) + soft * (y - near @ y)
        new = simplex(y - slope / top, free)
        s = (1 + math.sqrt(1 + 4 * t * t)) / 2
        y = new + (t - 1) / s * (new - w)
        w, t = new, s
    return w


class Blanket:
    """The outer layer of the approved mesh: its corners by grid key, triangles and hems."""

    def __init__(self):
        rest = drapes()
        spots = [k for k in rest if k != "apron"]
        tree = KDTree(len(spots))
        for n, k in enumerate(spots):
            tree.insert(rest[k], n)
        tree.balance()
        colours()
        obj = base.ruana(rest).finish("blanket")
        self.keys, self.of, points = [], {}, []
        for v in obj.data.vertices:
            _, n, far = tree.find(v.co)
            if far < 1e-5:
                self.of[v.index] = len(self.keys)
                self.keys.append(spots[n])
                points.append(v.co.copy())
        self.points = np.array(points)
        self.faces = []
        for f in obj.data.polygons:
            if all(n in self.of for n in f.vertices):
                loop = [self.of[n] for n in f.vertices]
                self.faces += [(loop[0], loop[i], loop[i + 1]) for i in range(1, len(loop) - 1)]
        self.faces = np.array(self.faces)
        edges = {}
        for f in self.faces:
            for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                edges[tuple(sorted((a, b)))] = edges.get(tuple(sorted((a, b))), 0) + 1
        self.hems = [e for e, n in edges.items() if n == 1]
        self.edges = list(edges)
        bpy.data.objects.remove(obj, do_unlink=True)

    def near(self):
        n = len(self.keys)
        out = np.zeros((n, n))
        for a, b in self.edges:
            out[a, b] = out[b, a] = 1
        # The two flanks of the front move as one.
        for a, (i, j, k) in enumerate(self.keys):
            for b, (u, v, w) in enumerate(self.keys):
                if (i, j) == (u, v) and k != w:
                    out[a, b] = 6
        return out / out.sum(1, keepdims=True)


def pokes(cloth, blanket, body, room):
    """Body points that are not `room` under the cloth: how far each corner has to move out. Hems do not count."""
    tree = BVHTree.FromPolygons([tuple(q) for q in cloth], [tuple(int(n) for n in f) for f in blanket.faces])
    hem = set(blanket.hems)
    push, most, count = np.zeros_like(cloth), 0.0, 0
    rooms = np.broadcast_to(room, len(body))
    for p, room in zip(body, rooms):
        spot, normal, f, far = tree.find_nearest(V(p), .09)
        if spot is None:
            continue
        depth = (V(p) - spot).dot(normal)
        if depth < -room:
            continue
        tri = blanket.faces[f]
        a, b, c = (V(cloth[n]) for n in tri)
        area = (b - a).cross(c - a).length + 1e-12
        share = [(b - spot).cross(c - spot).length / area, (c - spot).cross(a - spot).length / area, (a - spot).cross(b - spot).length / area]
        rim = any(share[(k + 2) % 3] < .03 and tuple(sorted((int(tri[k]), int(tri[(k + 1) % 3])))) in hem for k in range(3))
        if rim:
            continue
        if depth > .001:
            count += 1
            most = max(most, depth)
        need = depth + room
        k2 = sum(s * s for s in share)
        for n, s in zip(tri, share):
            step = np.array(normal) * (need * s / k2)
            if np.dot(step, step) > np.dot(push[n], push[n]):
                push[n] = step
    return push, count, most


def fly(points, goals, w, turns, shifts, force, sweeps, beside=None):
    """Best rigid motion of every wool bone in every frame, the others standing still meanwhile."""
    first = len(MOVERS) - len(WOOL)
    for _ in range(sweeps):
        for b in range(first, len(MOVERS)):
            k = w[:, b]
            if (k > .01).sum() < 4:
                continue
            each = np.einsum("fbij,nj->fnbi", turns, points) + shifts[:, None]
            rest = goals - np.einsum("nb,fnbi->fni", w, each) + k[None, :, None] * each[:, :, b]     # what this bone has to carry
            kk = force * k[None]                                                                       # f n
            total = (kk * k[None]).sum(1)[:, None]
            x0 = np.einsum("fn,ni->fi", kk * k[None], points) / total
            y0 = np.einsum("fn,fni->fi", kk, rest) / total
            m = np.einsum("fn,fni,fnj->fij", kk, rest - k[None, :, None] * y0[:, None], points[None] - x0[:, None])
            # A little loyalty to where it was, so that a bone with little cloth does not spin.
            m += turns[:, b] * 1e-3
            if beside is not None:
                # and turns about like in the frames before and after.
                m += np.einsum("fg,gij->fij", beside, turns[:, b]) * np.linalg.norm(m, axis=(1, 2))[:, None, None] * .25
            u, _, v = np.linalg.svd(m)
            flip = np.sign(np.linalg.det(u @ v))
            u[:, :, 2] *= flip[:, None]
            turns[:, b] = u @ v
            shifts[:, b] = y0 - np.einsum("fij,fj->fi", turns[:, b], x0)
    return turns, shifts


def region(i, j):
    """Which wool bone starts with a corner of the grid."""
    x, y = i - base.CLOTH // 2, j - base.CLOTH // 2
    side, face = "l" if x > 0 else "r", "f" if y < 0 else "b"
    if abs(x) <= 5:
        return f"drape_{face}"
    return f"drape.{side}" if abs(y) <= 7 and abs(x) > 8 else f"flap_{face}.{side}"


def fit(rounds=14):
    blanket, skin = Blanket(), dressed()
    names = list(CLIPS)
    kept = {name: np.load(os.path.join(CACHE, f"cloth_{name}.npz")) for name in names}
    chest = INDEX["chest"]
    frames, goals, weight, blocks = [], [], [], {}
    for name in names:
        rows = {tuple(int(q) for q in k): n for n, k in enumerate(kept[name]["keys"])}
        pick = [rows[i, j, 0] for i, j, _ in blanket.keys]
        poses = poses_of(name)
        blocks[name] = range(len(frames), len(frames) + len(kept[name]["frames"]))
        for f, drape in zip(kept[name]["frames"], kept[name]["drapes"]):
            turns, shifts = moment(poses[int(f)])
            frames.append((name, int(f), (turns, shifts)))
            goals.append((drape[pick] - shifts[chest]) @ turns[chest])          # seen from the chest
            weight.append(1 / len(kept[name]["frames"]))
    goals, weight = np.array(goals), np.array(weight)
    where = {(name, f): n for n, (name, f, _) in enumerate(frames)}
    first = {}
    for name, f in (("idle", 0), ("notice", 72), ("grab", GRAB["hold"][0]), ("fall", FALL["still"])):
        first[MEET[name][f]] = goals[where[name, f]].copy()
    old = goals.copy()
    for name, meet in MEET.items():
        for f0, spot in meet.items():
            move = first[spot] - old[where[name, f0]]
            for n in blocks[name]:
                gap = abs(frames[n][1] - f0)
                goals[n] += move * (1 - smooth(0, 16, gap))
    # Everything that moves the wool, seen from the chest.
    n_f, n_v, n_b = len(frames), len(blanket.keys), len(MOVERS)
    turns, shifts = np.zeros((n_f, n_b, 3, 3)), np.zeros((n_f, n_b, 3))
    for n, (_, _, (a, b)) in enumerate(frames):
        for k, bone in enumerate(MOVERS):
            turns[n, k] = a[chest].T @ a[INDEX[bone]]
            shifts[n, k] = a[chest].T @ (b[INDEX[bone]] - b[chest])
    one = np.zeros((n_v, n_b))
    for n, (i, j, _) in enumerate(blanket.keys):
        one[n, MOVERS.index(region(i, j))] = 1
    force = np.repeat(weight[:, None], n_v, 1)
    turns, shifts = fly(blanket.points, goals, one, turns, shifts, force, 1)
    use = [n for n, row in enumerate(skin.weights) if share(row, "shin") < .5]
    # Hands are thin and their fingers stand off: they get more room.
    space = np.array([LAYER + ROOM + .006 * share(skin.weights[n], "hand") for n in use])
    bodies = []
    for _, _, now in frames:
        body = carry(skin.points[use], skin.weights[use], now)
        bodies.append((body - now[1][chest]) @ now[0][chest])
    print("the approved ruana at rest leaves out", pokes(blanket.points, blanket, skin.points[use], LAYER + ROOM)[1:])
    floor = [pokes(goals[k], blanket, bodies[k], LAYER + ROOM)[1] for k in range(n_f)]
    print("the drapes themselves leave out", sum(floor), "points in", n_f, "poses; most", max(zip(floor, [q[:2] for q in frames])))
    beside = np.zeros((n_f, n_f))
    for name in names:
        span = list(blocks[name])
        for a, b in zip(span, span[1:] + (span[:1] if name in LOOPED else [])):
            if a != b:
                beside[a, b] = beside[b, a] = 1
    beside /= beside.sum(1, keepdims=True)
    near = blanket.near()
    w, free = one * .8 + .2 / n_b, np.ones((n_v, n_b), bool)
    aims, force = goals.copy(), np.repeat(weight[:, None], n_v, 1)
    best = None
    for turn in range(rounds + 1):
        each = np.einsum("fbij,nj->fnbi", turns, blanket.points) + shifts[:, None]
        gap = each - aims[:, :, None]
        grams = np.einsum("fn,fnai,fnbi->nab", force, gap, gap)
        if turn == 5:
            free = np.zeros_like(free)
            np.put_along_axis(free, np.argsort(-w, 1)[:, :4], True, 1)
            w = simplex(w, free)
        w = solve(grams, near, free, w, .004)
        turns, shifts = fly(blanket.points, aims, w, turns, shifts, force, 2, beside)
        now = np.einsum("nb,fnbi->fni", w, np.einsum("fbij,nj->fnbi", turns, blanket.points) + shifts[:, None])
        error = np.sqrt((weight[:, None] * ((now - goals) ** 2).sum(2)).sum(0) / weight.sum()).mean()
        count, most, worst, deep = 0, 0, {}, 0
        aims, force = goals.copy(), np.repeat(weight[:, None], n_v, 1)
        for k, (name, f, _) in enumerate(frames):
            push, c, m = pokes(now[k], blanket, bodies[k], space)
            count, most = count + c, max(most, m)
            worst[name] = max(worst.get(name, (0, 0)), (c, f))
            # Nor under the street.
            turn_, shift_ = frames[k][2][0][chest], frames[k][2][1][chest]
            under = np.maximum(.016 - (now[k] @ turn_.T + shift_)[:, 2], 0)
            deep = max(deep, float(under.max()))
            push = push + under[:, None] * turn_[2][None]
            if turn >= 3:
                if turn == 3:
                    extra = np.zeros((n_f, n_v, 3)) if k == 0 else extra
                extra[k] = extra[k] * .85 + push * .8
                size = np.linalg.norm(extra[k], axis=1)[:, None]
                extra[k] *= np.minimum(1, .07 / np.maximum(size, 1e-9))
                aims[k] += extra[k]
                force[k] *= 1 + 9 * (np.abs(extra[k]).sum(1) > 1e-4)
        print("ROUND", turn, "error", round(float(error), 4), "pokes", count, "deepest", round(most, 3), "under the street", round(deep, 3), worst)
        if turn >= 5 and (best is None or count < best[0]):
            best = count, w.copy(), turns.copy(), shifts.copy()
    count, w, turns, shifts = best
    # Where two clips meet the wool is one and the same.
    home = {}
    for name, f in (("idle", 0), ("notice", 72), ("grab", GRAB["hold"][0]), ("fall", FALL["still"])):
        home[MEET[name][f]] = where[name, f]
    for name, meet in MEET.items():
        for f, spot in meet.items():
            n = where[name, f]
            turns[n], shifts[n] = turns[home[spot]], shifts[home[spot]]
    full = np.zeros((n_v, len(BONES)))
    full[:, MOVING] = w
    out = {}
    for name in names:
        span = list(blocks[name])
        quats = []
        for b in WOOL:
            line = [Matrix(turns[n, MOVERS.index(b)]).to_quaternion() for n in span]
            for a, c in zip(line, line[1:]):
                if a.dot(c) < 0:
                    c.negate()
            quats.append([tuple(q) for q in line])
        out[f"{name}_frames"] = np.array([frames[n][1] for n in span])
        out[f"{name}_turns"] = np.array(quats).transpose(1, 0, 2)
        out[f"{name}_spots"] = np.array([[turns[n, MOVERS.index(b)] @ np.array(joint(b)) + shifts[n, MOVERS.index(b)] for b in WOOL] for n in span])
    np.savez(os.path.join(CACHE, "fit.npz"), points=blanket.points, weights=full, hems=np.array(blanket.hems), **out)
    print("FIT", n_v, "corners,", count, "body points left out in", n_f, "poses")


def dress(obj, kept, rig):
    """Inner layer as the outer one; every tassel hangs from its place on the hem."""
    points, weights = kept["points"], kept["weights"]
    tree = KDTree(len(points))
    for n, q in enumerate(points):
        tree.insert(q, n)
    tree.balance()
    links = {v.index: set() for v in obj.data.vertices}
    for e in obj.data.edges:
        a, b = e.vertices
        links[a].add(b)
        links[b].add(a)
    rows, todo = {}, set(links)
    while todo:
        group, line = set(), [todo.pop()]
        while line:
            n = line.pop()
            group.add(n)
            fresh = links[n] - group
            todo -= fresh
            line += fresh
        if len(group) > 40:
            for n in group:
                rows[n] = weights[tree.find(obj.data.vertices[n].co)[1]]
            continue
        top = sorted((obj.data.vertices[n].co for n in group), key=lambda q: -q.z)
        spot, best = (top[0] + top[1]) / 2, None
        for a, b in kept["hems"]:
            p, q = V(points[a]), V(points[b])
            t = min(1, max(0, (spot - p).dot(q - p) / max((q - p).length_squared, 1e-9)))
            far = (p.lerp(q, t) - spot).length
            if best is None or far < best[0]:
                best = far, weights[a] * (1 - t) + weights[b] * t
        for n in group:
            rows[n] = best[1]
    bind(obj, [{b: rows[n][i] for i, b in enumerate(BONES) if rows[n][i] > 0} for n in sorted(rows)], rig)


# -- numbers ------------------------------------------------------------------------------------------------
def measure(who):
    """Floor, sliding feet, bends of the joints, hands in the body and what shows through the ruana."""
    rig, made = build(who, merged=False)
    skins = {n: Skin([o]) for n, o in made.items()}
    whole = Skin([o for n, o in made.items() if n not in ("ruana", "arms", "bag")])
    arms = skins["arms"]
    hands = {s: [n for n, row in enumerate(arms.weights) if row[INDEX[f"hand.{s}"]] > .6] for s in SIDES}
    soles = {s: [n for n, q in enumerate(skins["legs"].points) if q[2] < .004 and q[0] * SIDES[s] > 0] for s in SIDES}
    wrap = Blanket() if "ruana" in made else None
    fitted_ = np.load(os.path.join(CACHE, "fit.npz")) if wrap else None
    under = Skin([made[n] for n in ("torso", "arms", "legs")]) if wrap else None
    if wrap:
        use = [n for n, row in enumerate(under.weights) if share(row, "shin", "foot", "toes", "hand") < .5]
    for name in CLIPS:
        poses, out = poses_of(name), {}
        low, late, inside, shows, slide = {}, {}, (0, 0), (0, 0), 0
        bend = {k: [180, 0] for k in ("arm", "leg")}
        flex = 0
        soil = None
        for f, pose in enumerate(poses):
            now = moment(pose)
            for part, skin in skins.items():
                z = float(skin.at(now)[:, 2].min())
                if z < low.get(part, (9, 0))[0]:
                    low[part] = z, f
            for k, v in pose.bend.items():
                kind = k.split(".")[0]
                bend[kind] = [min(bend[kind][0], v), max(bend[kind][1], v)]
            for k, v in pose.short.items():
                if v > late.get(k, (.004, 0))[0]:
                    late[k] = v, f
            for s in SIDES:
                a = pose.turn[f"forearm.{s}"] @ (joint(f"hand.{s}") - joint(f"forearm.{s}"))
                b = pose.turn[f"hand.{s}"] @ (joint(f"hand.{s}") - joint(f"forearm.{s}"))
                flex = max(flex, math.degrees(a.angle(b)))
            if name in LOOPS or name == "pushed":
                feet = skins["legs"].at(now)
                going = LOOPS[name][1] * f / LOOPS[name][0] if name in LOOPS else -shoved(f)
                spot = {s: feet[soles[s]] + (0, -going, 0) for s in SIDES}
                if soil:
                    for s in "l" if name == "walk" else SIDES:
                        down = (spot[s][:, 2] < .004) & (soil[s][:, 2] < .004)
                        if down.any():
                            slide = max(slide, float(np.linalg.norm((spot[s] - soil[s])[down][:, :2], axis=1).min()))
                soil = spot
            if f % 4 == 0:
                body = whole.at(now)
                tree = BVHTree.FromPolygons([tuple(q) for q in body], whole.faces)
                grip = arms.at(now)
                for s in SIDES:
                    faces = [q for q in arms.faces if all(arms.weights[n][INDEX[f"hand.{s}"]] > .6 for n in q)]
                    hit = len(tree.overlap(BVHTree.FromPolygons([tuple(q) for q in grip], faces)))
                    inside = max(inside, (hit, f))
                if wrap:
                    cloth = carry(wrap.points, fitted_["weights"], now)
                    _, c, m = pokes(cloth, wrap, carry(under.points[use], under.weights[use], now), LAYER)
                    shows = max(shows, (c, f))
        ends = max((poses[0].place(b) - poses[-1].place(b)).length for b in BONES)
        line = {k: (round(v, 3), f) for k, (v, f) in low.items() if v < -.004}
        print(f"{name:8} {len(poses) - 1:4} frames  below floor {line}  legs {bend['leg'][0]:.0f}-{bend['leg'][1]:.0f}  arms {bend['arm'][0]:.0f}-{bend['arm'][1]:.0f}  wrist {flex:.0f}  hand in body {inside}  slide {slide * 1000:.1f} mm/frame  shows {shows}  loop gap {ends:.4f}  short { {k: (round(v, 3), f) for k, (v, f) in late.items()} }")
    pose = poses_of("grab")[GRAB["hold"][0]]
    print("hands in the hold", {s: tuple(round(q, 2) for q in pose.place(f"hand.{s}")) for s in SIDES}, "lying: head", tuple(round(q, 2) for q in poses_of("fall")[-1].place("head")))


def floorline(who):
    """How low each part gets on the ground, every few frames."""
    rig, made = build(who, merged=False)
    skins = {n: Skin([o]) for n, o in made.items()}
    print(who, {n: s.points.shape[0] for n, s in skins.items()})
    for name in ("fall", "get_up"):
        poses = poses_of(name)
        for f in range(0, len(poses), 6 if name == "fall" else 10):
            now, row = moment(poses[f]), []
            for part, skin in skins.items():
                q = skin.at(now)
                if part == "arms":
                    for s in SIDES:
                        mine = q[[n for n, w in enumerate(skin.weights) if w[INDEX[f"hand.{s}"]] + w[INDEX[f"forearm.{s}"]] > .5]]
                        row.append(f"hand.{s} {mine[:, 2].min():+.3f}")
                elif part == "legs":
                    for s in SIDES:
                        mine = q[[n for n, p in enumerate(skin.points) if p[0] * SIDES[s] > 0]]
                        row.append(f"leg.{s} {mine[:, 2].min():+.3f}")
                else:
                    row.append(f"{part} {q[:, 2].min():+.3f}")
            print(f"{name} {f:3}", "  ".join(row))
    apron = skins.get("apron")
    if apron:
        back = apron.points[apron.points[:, 1] > .10]
        print("apron behind", len(back), back.min(0).round(3), back.max(0).round(3))
    for name in ("idle", "walk", "notice", "pregon"):
        now = moment(poses_of(name)[40])
        for s in SIDES:
            arm = skins["arms"]
            faces = [q for q in arm.faces if all(arm.weights[n][INDEX[f"hand.{s}"]] > .6 for n in q)]
            grip = BVHTree.FromPolygons([tuple(q) for q in arm.at(now)], faces)
            print(name, 40, "hand", s, {n: len(BVHTree.FromPolygons([tuple(q) for q in k.at(now)], k.faces).overlap(grip)) for n, k in skins.items() if n != "arms"})


# -- the files ----------------------------------------------------------------------------------------------
KINDS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
YUP = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
SHIFTED = ["hips", "bag", *WOOL]           # these bones also travel; all the others only turn


def model(name):
    return os.path.join(kit.MODELS, f"{name}.glb")


def read_glb(path):
    raw = open(path, "rb").read()
    size = struct.unpack_from("<I", raw, 12)[0]
    return json.loads(raw[20:20 + size]), raw[28 + size:]


def pull(doc, blob, n):
    """An accessor as an array, normalised integers already turned into numbers."""
    a = doc["accessors"][n]
    view, kind, width = doc["bufferViews"][a["bufferView"]], np.dtype(KINDS[a["componentType"]]), WIDTH[a["type"]]
    start, step = view.get("byteOffset", 0) + a.get("byteOffset", 0), view.get("byteStride", kind.itemsize * width)
    rows = np.lib.stride_tricks.as_strided(np.frombuffer(blob, kind, offset=start, count=((a["count"] - 1) * step) // kind.itemsize + width), (a["count"], width), (step, kind.itemsize))
    return np.maximum(rows / np.iinfo(kind).max, -1) if a.get("normalized") else rows.copy()


class Pack:
    """Collects accessors for a new GLB; equal arrays are kept once."""
    def __init__(self):
        self.blob, self.views, self.accessors, self.known = bytearray(), [], [], {}

    def raw(self, data, target=None):
        self.blob += b"\0" * (-len(self.blob) % 4)
        self.views.append({"buffer": 0, "byteOffset": len(self.blob), "byteLength": len(data), **({"target": target} if target else {})})
        self.blob += data
        return len(self.views) - 1

    def add(self, rows, kind, code, normalized=False, target=None, bounds=False):
        rows = np.ascontiguousarray(rows, dtype=kind)
        key = rows.tobytes(), code, rows.shape
        if key not in self.known:
            width = 1 if rows.ndim == 1 else rows.shape[1]
            a = {"bufferView": self.raw(rows.tobytes(), target), "componentType": code, "count": len(rows), "type": next(k for k, w in WIDTH.items() if w == width)}
            if normalized:
                a["normalized"] = True
            if bounds:
                flat = rows.reshape(len(rows), width)
                a["min"], a["max"] = [float(q) for q in flat.min(0)], [float(q) for q in flat.max(0)]
            self.accessors.append(a)
            self.known[key] = len(self.accessors) - 1
        return self.known[key]

    def write(self, doc, path):
        doc = {**doc, "accessors": self.accessors, "bufferViews": self.views, "buffers": [{"byteLength": len(self.blob)}]}
        text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
        text += b" " * (-len(text) % 4)
        self.blob += b"\0" * (-len(self.blob) % 4)
        with open(path, "wb") as out:
            out.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(self.blob)) + struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(self.blob), b"BIN\0") + self.blob)
        return os.path.getsize(path)


def bytes_of(weights):
    """Weights as bytes that still add up to one."""
    whole = weights / weights.sum(1, keepdims=True) * 255
    out = np.floor(whole).astype(int)
    order = np.argsort(out - whole, axis=1)
    for n, left in enumerate(255 - out.sum(1)):
        out[n, order[n, :left]] += 1
    return out


def export_person(name):
    """The skinned model, without clips. Weights and colours go as small integers."""
    rig, made = build(name)
    scale = PEOPLE[name][1]
    for key, (frames, metres) in LOOPS.items():
        rig[f"{key}_speed"] = round(metres / frames * FPS * scale, 3)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (rig, *made.values()):
        obj.select_set(True)
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "person.glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_yup=True, export_animations=False, export_skins=True, export_def_bones=False, export_extras=True)
        doc, blob = read_glb(path)
    pack = Pack()
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            a = {k: pull(doc, blob, n) for k, n in prim["attributes"].items()}
            prim["indices"] = pack.add(pull(doc, blob, prim["indices"])[:, 0], "<u2", 5123, target=34963)
            prim["attributes"] = {
                "POSITION": pack.add(a["POSITION"], "<f4", 5126, target=34962, bounds=True), "NORMAL": pack.add(a["NORMAL"], "<f4", 5126, target=34962),
                "TEXCOORD_0": pack.add(np.round(a["TEXCOORD_0"] * 65535), "<u2", 5123, True, 34962),
                "JOINTS_0": pack.add(a["JOINTS_0"], "u1", 5121, target=34962), "WEIGHTS_0": pack.add(bytes_of(a["WEIGHTS_0"]), "u1", 5121, True, 34962)}
    for skin in doc["skins"]:
        skin["inverseBindMatrices"] = pack.add(pull(doc, blob, skin["inverseBindMatrices"]), "<f4", 5126)
    for image in doc["images"]:
        view = doc["bufferViews"][image["bufferView"]]
        image["bufferView"] = pack.raw(blob[view["byteOffset"]:view["byteOffset"] + view["byteLength"]])
    print("FILE", model(name), pack.write(doc, model(name)) // 1024, "KB")


def thinned(rows, slack, turning):
    """Frames that must stay so that what lies between them is not off by more than `slack`."""
    keep, todo = {0, len(rows) - 1}, [(0, len(rows) - 1)]
    if np.abs(rows - rows[0]).max() < 1e-5:
        return [0]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        t = np.arange(1, b - a)[:, None] / (b - a)
        if turning:
            half = math.acos(min(1, float(rows[a] @ rows[b])))
            guess = rows[a] * (1 - t) + rows[b] * t if half < 1e-4 else (np.sin((1 - t) * half) * rows[a] + np.sin(t * half) * rows[b]) / math.sin(half)
            off = 2 * np.arccos(np.clip(np.abs((guess * rows[a + 1:b]).sum(1)), 0, 1))
        else:
            off = np.linalg.norm(rows[a] * (1 - t) + rows[b] * t - rows[a + 1:b], axis=1)
        if off.max() > slack:
            c = a + 1 + int(off.argmax())
            keep.add(c)
            todo += [(a, c), (c, b)]
    return sorted(keep)


def moments():
    """What the game has to know of each clip: seconds, metres and the instants that matter."""
    s = lambda f: round(f / FPS, 4)
    out = {name: {"seconds": s(len(poses_of(name)) - 1), "loop": name in LOOPED} for name in CLIPS}
    for name, (frames, metres) in LOOPS.items():
        out[name].update(metres=metres, speed=round(metres / frames * FPS, 3))
    out["notice"].update(freezes=s(NOTICED[0]), head_up=s(NOTICED[1]))
    out["grab"].update(contact=s(GRAB["contact"]), hold=[s(q) for q in GRAB["hold"]], release=s(GRAB["release"]))
    out["pushed"].update(back=SHOVE["back"], start=s(2), until=s(SHOVE["until"]))
    out["fall"].update(seat=s(FALL["seat"]), back=s(FALL["back"]), still=s(FALL["still"]))
    out["pregon"].update(calls=[[s(a), s(b)] for a, b, _ in CRY])
    return out


def export_clips():
    """All the clips on the bare rig. Keys lie on 1/60 s; those that say nothing are left out."""
    rig = armature("infectados_rig")
    rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    base_ = {b: (YUP @ rest[b]) if not PARENT[b] else rest[PARENT[b]].inverted() @ rest[b] for b in BONES}
    told = moments()
    nodes = []
    for b in BONES:
        at, turn, _ = base_[b].decompose()
        kids = [INDEX[k] for k in BONES if PARENT[k] == b]
        nodes.append({"name": b, "translation": [round(q, 7) for q in at], "rotation": [turn.x, turn.y, turn.z, turn.w], **({"children": kids} if kids else {})})
    nodes.append({"name": "infectados_rig", "children": [INDEX["hips"]], "extras": {"walk_speed": told["walk"]["speed"], "chase_speed": told["chase"]["speed"], "clips": told}})
    pack, clips = Pack(), []
    for name in CLIPS:
        turns, spots = np.empty((len(BONES), len(poses_of(name)), 4)), np.empty((len(BONES), len(poses_of(name)), 3))
        for f, pose in enumerate(poses_of(name)):
            for n, (b, (turn, shift)) in enumerate(local(rig, pose).items()):
                at, q, _ = (base_[b] @ Matrix.Translation(shift) @ turn.to_matrix().to_4x4()).decompose()
                q = np.array((q.x, q.y, q.z, q.w))
                turns[n, f] = -q if f and q @ turns[n, f - 1] < 0 else q
                spots[n, f] = at
        samplers, channels = [], []

        def track(n, path, rows, slack):
            keys = thinned(rows, slack, path == "rotation")
            time = pack.add(np.array(keys) / FPS, "<f4", 5126, bounds=True)
            data = pack.add(np.round(rows[keys] * 32767), "<i2", 5122, True) if path == "rotation" else pack.add(rows[keys], "<f4", 5126)
            samplers.append({"input": time, "output": data, "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": n, "path": path}})
        for n, b in enumerate(BONES):
            fine = b.split(".")[0] in ("hips", "thigh", "shin", "foot", "toes")
            if b != "pack":
                track(n, "rotation", turns[n], math.radians(.03 if fine else .08))
            if b in SHIFTED:
                track(n, "translation", spots[n], .0002 if fine else .0008)
        clips.append({"name": name, "samplers": samplers, "channels": channels, "extras": told[name]})
        print("CLIP", name, len(poses_of(name)) - 1, "frames", sum(pack.accessors[s["input"]]["count"] for s in samplers), "keys")
    doc = {"asset": {"version": "2.0", "generator": "infectados.py"}, "scene": 0, "scenes": [{"nodes": [len(BONES)]}], "nodes": nodes, "animations": clips}
    print("FILE", model("infectados_clips"), pack.write(doc, model("infectados_clips")) // 1024, "KB")


# -- reading them back ----------------------------------------------------------------------------------------
def quat(q):
    return Quaternion((q[3], q[0], q[1], q[2])).to_matrix().to_4x4()


class Loaded:
    """A person and the shared clips as any other program would find them, straight from the files."""
    def __init__(self, name):
        self.doc, blob = read_glb(model(name))
        self.nodes, skin = self.doc["nodes"], self.doc["skins"][0]
        self.joints, self.binds = skin["joints"], pull(self.doc, blob, skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        prims = [p for m in self.doc["meshes"] for p in m["primitives"]]
        cat = lambda key: np.concatenate([pull(self.doc, blob, p["attributes"][key]) for p in prims])
        self.points, self.normals, self.names, self.weights = cat("POSITION"), cat("NORMAL"), cat("JOINTS_0").astype(int), cat("WEIGHTS_0")
        self.triangles = sum(self.doc["accessors"][p["indices"]]["count"] for p in prims) // 3
        self.up = {k: n for n, node in enumerate(self.nodes) for k in node.get("children", ())}
        clips, data = read_glb(model("infectados_clips"))
        at = {node["name"]: n for n, node in enumerate(self.nodes)}
        self.lost = [n["name"] for n in clips["nodes"] if n["name"] not in at and n["name"] != "infectados_rig"]
        self.off = max(float(np.abs(np.array(n[k]) - np.array(self.nodes[at[n["name"]]].get(k, (0, 0, 0)))).max()) for n in clips["nodes"] if n["name"] in at for k in ("translation",))
        self.clips = {c["name"]: [(at[clips["nodes"][q["target"]["node"]]["name"]], q["target"]["path"], pull(clips, data, c["samplers"][q["sampler"]]["input"])[:, 0], pull(clips, data, c["samplers"][q["sampler"]]["output"])) for q in c["channels"]] for c in clips["animations"]}

    def pose(self, clip=None, time=0.0):
        """Every vertex at one instant, in metres, Y up."""
        parts = {n: [V(node.get("translation", (0, 0, 0))), quat(node.get("rotation", (0, 0, 0, 1))), node.get("scale", (1, 1, 1))] for n, node in enumerate(self.nodes)}
        for n, path, times, rows in self.clips[clip] if clip else ():
            k = min(max(int(np.searchsorted(times, time + 1e-6)) - 1, 0), max(len(times) - 2, 0))
            t = min(max((time - times[k]) / (times[k + 1] - times[k]), 0), 1) if len(times) > 1 else 0
            a, b = rows[k], rows[min(k + 1, len(rows) - 1)]
            if path == "rotation":
                qa, qb = Quaternion((a[3], *a[:3])).normalized(), Quaternion((b[3], *b[:3])).normalized()
                parts[n][1] = qa.slerp(qb, t).to_matrix().to_4x4()
            else:
                parts[n][0] = V(a).lerp(V(b), t)
        world = {}

        def place(n):
            if n not in world:
                at, turn, size = parts[n]
                own = Matrix.Translation(at) @ turn @ Matrix.Diagonal((*size, 1))
                world[n] = place(self.up[n]) @ own if n in self.up else own
            return world[n]
        bones = np.array([place(j) for j in self.joints]) @ self.binds
        points = np.concatenate([self.points, np.ones((len(self.points), 1))], 1)
        return np.einsum("vk,vkij,vj->vi", self.weights, bones[self.names], points)[:, :3], {self.nodes[n]["name"]: place(n) for n in self.joints}


def check(name):
    """Sizes, bones, bounds and floor of a delivered file, and how far it is from the poses that made it."""
    got, scale = Loaded(name), PEOPLE[name][1]
    was, _ = read_glb(model(name.replace("infectado", "zombie")))
    old = sum(was["accessors"][p["indices"]]["count"] for m in was["meshes"] for p in m["primitives"]) // 3
    points, _ = got.pose()
    feet = points[points[:, 1] < .05 * scale]
    print(f"\n{name}: {os.path.getsize(model(name)) / 1024:.0f} KB, {got.triangles} triangles (statue {old}), {len(got.points)} vertices, {len(got.joints)} bones, clips inside {len(got.doc.get('animations', []))}, "
          f"materials {[m['name'] for m in got.doc['materials']]}, extras {next(n['extras'] for n in got.nodes if 'extras' in n)}")
    print("  neutral: from", points.min(0).round(3), "to", points.max(0).round(3), " toes at z", round(float(feet[:, 2].max()), 3), "heels", round(float(feet[:, 2].min()), 3), " bones missing", got.lost, " rest off", round(got.off, 6), " weights", got.weights.sum(1).min().round(4), got.weights.sum(1).max().round(4))
    for clip in got.clips:
        poses, far, low, box = poses_of(clip), 0, (9, 0), [np.full(3, 9.0), np.full(3, -9.0)]
        for f in range(0, len(poses), 3):
            points, bones = got.pose(clip, f / FPS)
            low = min(low, (float(points[:, 1].min()), f))
            box = [np.minimum(box[0], points.min(0)), np.maximum(box[1], points.max(0))]
            for b in ("head", "hand.l", "hand.r", "foot.l", "foot.r", "drape_f", "bag"):
                q = poses[f].place(b) * scale
                far = max(far, (bones[b].translation - V((q.x, q.z, -q.y))).length)
        ends = max(float(t[-1]) for _, _, t, _ in got.clips[clip])
        gap = float(np.linalg.norm(got.pose(clip, 0)[0] - got.pose(clip, ends)[0], axis=1).max())
        print(f"  {clip:8} {ends:.3f} s  {len(got.clips[clip])} tracks  lowest {low[0]:+.3f} at f{low[1]}  box {box[0].round(2)} {box[1].round(2)}  off the source {far * 1000:.1f} mm  ends differ {gap * 1000:.1f} mm")


def again(folder, who, clips, count=12, views=None, size=(300, 360)):
    """Contact sheets of the delivered files: every vertex as their bytes put it, nothing from the poses here."""
    got = Loaded(who)
    doc, blob = read_glb(model(who))
    colours()
    prims = [p for m in doc["meshes"] for p in m["primitives"]]
    faces, spots, start = [], [], 0
    for p in prims:
        faces.append(pull(doc, blob, p["indices"])[:, 0].astype(int).reshape(-1, 3) + start)
        spots.append(pull(doc, blob, p["attributes"]["TEXCOORD_0"]))
        start += len(spots[-1])
    faces, spots = np.concatenate(faces), np.concatenate(spots)
    mesh = bpy.data.meshes.new("read")
    mesh.from_pydata([tuple(q) for q in got.points], [], [tuple(int(n) for n in f) for f in faces])
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        u, v = spots[loop.vertex_index]
        uv.data[loop.index].uv = u, 1 - v
    mesh.materials.append(bpy.data.materials["zp_palette"])
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("read", mesh))
    for clip in clips:
        ends = max(float(t[-1]) for _, _, t, _ in got.clips[clip])
        frames = [round(ends * FPS * n / (count if clip in LOOPED else count - 1)) for n in range(count)]

        def put(f):
            points, _ = got.pose(clip, f / FPS)
            mesh.vertices.foreach_set("co", np.stack([points[:, 0], -points[:, 2], points[:, 1]], 1).astype("f4").ravel())
            mesh.update()
        looks = views or (("lie", "lieside") if clip in ("fall", "get_up") else ("front", "side"))
        sheet(os.path.join(folder, f"glb_{who}_{clip}.png"), frames, looks, put, 6, size)


if __name__ == "__main__":
    kit.reset()
    os.makedirs(CACHE, exist_ok=True)
    job, *rest = kit.args()
    if job == "sheet":
        folder, who, *more = rest
        views = next((q[6:].split(",") for q in more if q.startswith("views=")), None)
        count = next((int(q[6:]) for q in more if q.startswith("count=")), 12)
        wide = next((int(q[5:]) for q in more if q.startswith("wide=")), 300)
        sheets(folder, "infectado_" + who, [q for q in more if "=" not in q] or list(CLIPS), count, views, size=(wide, round(wide * 1.2)))
    elif job == "cloth":
        for name in rest:
            simulate(name)
            bpy.ops.wm.read_factory_settings(use_empty=True)
    elif job == "drapes":
        drape_sheets(rest[0], [q for q in rest[1:] if "=" not in q], next((q[6:].split(",") for q in rest if q.startswith("views=")), None))
    elif job == "fit":
        fit()
    elif job == "measure":
        measure("infectado_" + rest[0])
    elif job == "export":
        for name in rest or [*PEOPLE, "clips"]:
            kit.reset()
            export_clips() if name == "clips" else export_person(name)
    elif job == "check":
        for name in rest or PEOPLE:
            check(name)
    elif job == "again":
        again(rest[0], rest[1], rest[2:] or list(CLIPS), size=(260, 312))
    elif job == "floor":
        floorline("infectado_" + rest[0])
