"""How the father takes things and puts them away: four clips more for padre.py, and his
two backpacks loose, with an opening, a lid and straps that move.

Every gesture is played once at 60 fps and stands on the feet of the idle pose. The first two
end in `held`, the thing before his belly, and that is where the other two begin.
suelto_morral_chico and suelto_morral_grande take the place of the bags of the same name
while guarda_morral plays: the bag goes with the bone `pack`, its lid with `tapa_chico` or `tapa_grande`, and the
corners of its straps with `correa_l1`... and `correa_r1`..., so that no strap gets longer.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

import kit
import padre
from kit import Part
from padre import SIDES, X, Y, Z, aim, joint, rot, smooth

V = Vector
ALONG, AWAY = .0672, .0512                  # the middle of what he holds: from the wrist along the fingers, and out of the palm
PALMS = {side: V((-.92 * s, .18, -.30)) for side, s in SIDES.items()}
OUT = V((0, .1325, 0))                      # the side of the bags that lies on his back
STRAP = [(.100, .150, 1.310), (.124, .100, 1.400), (.136, .030, 1.425), (.139, -.040, 1.413), (.139, -.100, 1.345), (.140, -.121, 1.250), (.146, -.111, 1.140), (.168, -.066, 1.050), (.182, .030, 1.010), (.120, .150, 1.020)]
HINGES = {"tapa_chico": V((0, .258, 1.268)), "tapa_grande": V((0, .300, 1.312))}         # of the two lids
strap = lambda side: [V((x * SIDES[side], y, z)) for x, y, z in STRAP]
lengths = lambda path: [(b - a).length for a, b in zip(path, path[1:])]
WORN = {side: strap(side) for side in SIDES}
LONG = sum(lengths(WORN["l"]))
INNER = range(1, len(STRAP) - 1)
BONES = {**{name: ("pack", at) for name, at in HINGES.items()}, **{f"correa_{side}{i}": ("chest", WORN[side][i]) for side in SIDES for i in INNER}}


def eased(t, keys):
    """Through (moment, value) pairs without ever going beyond them; values are numbers or vectors."""
    if isinstance(keys[0][1], (tuple, Vector)):
        return V([eased(t, [(k, v[n]) for k, v in keys]) for n in range(len(keys[0][1]))])
    rise = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(keys, keys[1:])]
    slope = [0] + [2 * a * b / (a + b) if a * b > 0 else 0 for a, b in zip(rise, rise[1:])] + [0]
    for (t0, v0), (t1, v1), m0, m1 in zip(keys, keys[1:], slope, slope[1:]):
        if t <= t1:
            w = t1 - t0
            u = min(1, max(0, (t - t0) / w))
            return (2 * u ** 3 - 3 * u ** 2 + 1) * v0 + (u ** 3 - 2 * u ** 2 + u) * w * m0 + (3 * u ** 2 - 2 * u ** 3) * v1 + (u ** 3 - u ** 2) * w * m1
    return keys[-1][1]


# -- the figure ---------------------------------------------------------------------------
WORST = {"short": 0.0, "twist": 0.0, "elbow": -1.0, "bend": 0.0}


class Pose(padre.Pose):
    """The idle pose, moved: turns of the trunk are added to it, and hands go where they are sent."""

    def __init__(self, hips=(0, 0, 0), feet=None):
        super().__init__()
        self.rest = padre.idle(0)
        self.hips = self.rest.hips + V(hips)
        self.feet = feet or {}

    def trunk(self, hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0)):
        """Degrees added to each: forwards, turned to his right, tipped to his left."""
        for name, (lean, twist, tip) in (("hips", hips), ("spine", spine), ("chest", chest), ("neck", neck), ("head", head)):
            self.turn[name] = rot(X, lean) @ rot(Z, -twist) @ rot(Y, tip) @ self.rest.turn[name]
        self.turn["pack"] = self.turn["chest"] @ rot(X, -.5)
        for side, at, out, yaw in (("r", -.03, .02, 10), ("l", .09, .045, 13)):
            pitch, more = self.feet.get(side, (0, 0))
            self.leg(side, at, pitch, 0, yaw=yaw + more, out=out)

    def free(self, side, share=1.0, **more):
        """An arm that only hangs: as in the idle pose, plus what is given."""
        swing, bend, away = (2 + 1, 15, 8) if side == "r" else (5 - 1, 21, 8.5)
        self.arm(side, swing + more.get("swing", 0), bend + more.get("bend", 0), away + more.get("away", 0), shrug=1.6 + more.get("shrug", 0), inward=more.get("inward", 12))

    def carry(self, side, thing, pole, palm, shrug=1.6, share=.5):
        """Bends the arm until what is in the hand is at `thing`. The elbow looks along `pole`, the inside of the
        hand towards `palm`, and the hand stays in line with the forearm, which takes a share of its turn."""
        s = SIDES[side]
        root, mid, end = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
        self.turn[f"clavicle.{side}"] = self.turn["chest"] @ rot(Y, -shrug * s)
        shoulder = self.place(f"upper_arm.{side}")
        u0, f0 = (mid - root).normalized(), (end - mid).normalized()
        n0 = (PALMS[side] - f0 * PALMS[side].dot(f0)).normalized()
        hinge0 = u0.cross(Y).normalized()
        hinge0 = hinge0 if hinge0.x > 0 else -hinge0
        a, b, thing, palm, pole = (mid - root).length, (end - mid).length, V(thing), V(palm).normalized(), V(pole)
        f = (thing - shoulder).normalized()
        for _ in range(30):
            n = (palm - f * palm.dot(f)).normalized()
            way = thing - f * ALONG - n * AWAY - shoulder
            d = min(way.length, (a + b) * .998)
            short = way.length - d
            w = way.normalized()
            e = (pole - w * pole.dot(w)).normalized()
            cos = (a * a + d * d - b * b) / (2 * a * d)
            elbow = shoulder + w * (a * cos) + e * (a * math.sqrt(max(0, 1 - cos * cos)))
            f = (shoulder + w * d - elbow).normalized()
        hinge = w.cross(e)
        self.turn[f"upper_arm.{side}"] = aim((elbow - shoulder).normalized(), hinge) @ aim(u0, hinge0).transposed()
        fore = aim(f, hinge) @ aim(f0, hinge0).transposed()
        n = (palm - f * palm.dot(f)).normalized()
        now = fore @ n0
        twist = math.atan2(now.cross(n).dot(f), now.dot(n))
        self.turn[f"forearm.{side}"] = Matrix.Rotation(twist * share, 3, f) @ fore
        self.turn[f"hand.{side}"] = Matrix.Rotation(twist, 3, f) @ fore
        # For the check: arms too short, wrists turned too far, elbows behind the back.
        behind = (self.turn["chest"].transposed() @ (elbow - self.place("chest"))).y
        for key, value in (("short", short), ("twist", abs(math.degrees(twist))), ("elbow", behind)):
            WORST[key] = max(WORST[key], value)
        return self

    def grip(self, side):
        """Where the thing in a hand is, where the elbow looks and where the palm looks, however the arm got there."""
        end, mid, root = (self.place(f"{n}.{side}") for n in ("hand", "forearm", "upper_arm"))
        turn, f0 = self.turn[f"hand.{side}"], (joint(f"hand.{side}") - joint(f"forearm.{side}")).normalized()
        n = turn @ (PALMS[side] - f0 * PALMS[side].dot(f0)).normalized()
        return end + turn @ f0 * ALONG + n * AWAY, (mid - (root + end) / 2).normalized(), n

    def settle(self, other, share, bones=None):
        """Some way over to another pose."""
        if share > 0:
            for name in bones or [b for b in padre.BONES if b != "pack"]:
                self.turn[name] = self.turn[name].to_quaternion().slerp(other.turn[name].to_quaternion(), share).to_matrix()


def still():
    pose = Pose()
    pose.trunk()
    pose.free("r")
    pose.free("l")
    return pose


IDLE = still()
HANG = {side: IDLE.grip(side) for side in SIDES}

# The thing before his belly: where, the elbow, the palm.
BELLY = V((-.045, -.265, 1.105)), V((-.55, .30, -.80)), V((.80, .20, .45))
BENT = {"spine": (1, 0, 0), "chest": (2, -2, 0), "neck": (9, 3, 0), "head": (16, 5, 0)}      # and he looks at it
START = {"swing": 6, "bend": 12}


def trunk(at, **keys):
    """Turns of the trunk from keys (frame, lean, twist, tip), beginning in BENT where a list starts with None."""
    return {name: eased(at, [(k[0], V(k[1:])) for k in rows]) for name, rows in keys.items()}


def three(at, rows):
    """The keys of an arm: (frame, (thing, pole, palm))."""
    return [eased(at, [(k, V(v[n])) for k, v in rows]) for n in range(3)]


SHELF, FLOOR = V((-.150, -.550, 1.045)), V((-.110, -.450, .040))
MEDIO = {"frames": 56, "contact": 22, "closed": 27}
PISO = {"frames": 88, "contact": 36, "closed": 41}
CANGURO = {"frames": 52, "in": 21}
MORRAL = {"frames": 112, "front": 50, "in": 64, "back": 102}


def agarra_medio(t):
    """Weight on the front foot, a turn of the shoulders, the hand arrives open from a little above."""
    f = t * MEDIO["frames"]
    end = MEDIO["frames"]
    pose = Pose(hips=eased(f, [(0, (0, 0, 0)), (6, (.006, .012, -.004)), (22, (-.004, -.050, -.022)), (29, (-.004, -.046, -.020)), (44, (.002, .006, -.004)), (end, (0, 0, 0))]))
    pose.trunk(**trunk(f, hips=[(0, 0, 0, 0), (6, -1, 3, 0), (22, 4, -7, 1), (29, 4, -6, 1), (45, 0, 1, 0), (end, 0, 0, 0)],
                       spine=[(0, 0, 0, 0), (6, -1, 5, 0), (22, 6, -11, 0), (29, 5, -10, 0), (46, 0, 2, 0), (end, *BENT["spine"])],
                       chest=[(0, 0, 0, 0), (7, -1, 7, -1), (22, 11, -19, -2), (29, 10, -17, -2), (47, 1, 1, 0), (end, *BENT["chest"])],
                       neck=[(0, 0, 0, 0), (6, 4, 1, 0), (22, 13, -8, 0), (30, 13, -6, 0), (48, 10, 3, 0), (end, *BENT["neck"])],
                       head=[(0, 0, 0, 0), (5, 9, 2, 0), (22, 12, 2, 0), (32, 14, 1, 0), (46, 19, 5, 0), (end, *BENT["head"])]))
    over = SHELF + V((0, .020, .030))
    pose.carry("r", *three(f, [(0, HANG["r"]), (5, (HANG["r"][0] + V((-.015, .030, .020)), HANG["r"][1], HANG["r"][2])), (13, ((-.225, -.300, .990), (-.60, .55, -.50), (.92, .05, -.10))),
                               (20, (over, (-.36, .30, -.88), (.93, .10, -.25))), (23, (SHELF, (-.36, .30, -.88), (.93, .10, -.25))), (28, (SHELF, (-.36, .30, -.88), (.93, .10, -.25))),
                               (34, (SHELF + V((.010, .070, .060)), (-.40, .30, -.86), (.92, .15, -.05))), (46, (BELLY[0] + V((-.010, -.030, .020)), BELLY[1], BELLY[2])), (end, BELLY)]),
               shrug=eased(f, [(0, 1.6), (22, 5), (29, 5), (46, 1.6), (end, 1.6)]))
    pose.free("l", swing=eased(f, [(0, 0), (22, -16), (30, -14), (50, 6), (end, START["swing"])]), bend=eased(f, [(0, 0), (22, 12), (44, 16), (end, START["bend"])]), away=eased(f, [(0, 0), (22, 5), (46, 0), (end, 0)]))
    pose.settle(IDLE, 1 - smooth(0, 4, f))
    return pose


def agarra_piso(t):
    """Down on both knees' strength, never on a round back; the left forearm takes weight on the thigh."""
    f = t * PISO["frames"]
    end = PISO["frames"]
    down = eased(f, [(0, 0), (5, 0), (33, 1), (43, 1), (72, 0), (end, 0)])
    pose = Pose(hips=eased(f, [(0, (0, 0, 0)), (6, (0, .020, .003)), (20, (-.005, .130, -.250)), (34, (-.012, .165, -.475)), (43, (-.012, .160, -.470)), (56, (-.004, .115, -.260)), (72, (0, .012, -.012)), (end, (0, 0, 0))]),
                feet={"r": (34 * smooth(.35, 1, down), 6 * down), "l": (12 * smooth(.6, 1, down), 8 * down)})
    pose.trunk(**trunk(f, hips=[(0, 0, 0, 0), (6, 2, 0, 0), (34, 42, -6, 0), (43, 41, -6, 0), (58, 28, 0, 0), (74, 1, 0, 0), (end, 0, 0, 0)],
                       spine=[(0, 0, 0, 0), (6, 3, 2, 0), (34, 56, -14, 0), (43, 55, -14, 0), (58, 36, -2, 0), (75, 2, 1, 0), (end, *BENT["spine"])],
                       chest=[(0, 0, 0, 0), (6, 3, 3, 0), (34, 66, -24, -4), (43, 65, -23, -4), (58, 40, -4, 0), (76, 4, 0, 0), (end, *BENT["chest"])],
                       neck=[(0, 0, 0, 0), (6, 8, 0, 0), (34, 52, -14, 0), (43, 52, -12, 0), (58, 36, 0, 0), (77, 11, 3, 0), (end, *BENT["neck"])],
                       head=[(0, 0, 0, 0), (6, 14, 0, 0), (34, 44, -6, 0), (43, 46, -4, 0), (58, 36, 3, 0), (78, 19, 5, 0), (end, *BENT["head"])]))
    pose.carry("r", *three(f, [(0, HANG["r"]), (6, (HANG["r"][0] + V((0, -.02, .015)), HANG["r"][1], HANG["r"][2])), (20, ((-.220, -.330, .480), (-.75, .50, -.10), (.85, .30, -.35))),
                               (33, (FLOOR + V((-.010, .015, .055)), (-.80, .45, .20), (.62, .45, -.60))), (37, (FLOOR, (-.80, .45, .20), (.62, .45, -.60))), (42, (FLOOR, (-.80, .45, .20), (.62, .45, -.60))),
                               (56, ((-.150, -.400, .480), (-.75, .45, -.10), (.75, .35, -.20))), (76, (BELLY[0] + V((-.015, -.030, -.010)), BELLY[1], BELLY[2])), (end, BELLY)]),
               shrug=eased(f, [(0, 1.6), (34, -4), (43, -4), (60, 1.6), (end, 1.6)]))
    # The forearm lies across the left thigh, the hand hangs over the knee.
    knee = pose.place("shin.l")
    on = knee + V((-.030, -.100, .030))
    low = Pose.grip(pose_free(pose, "l", f, down), "l")
    pose.carry("l", low[0].lerp(on, smooth(.35, .95, down)), low[1].lerp(V((.38, .85, -.40)), smooth(.2, .8, down)), low[2].lerp(V((-.25, .20, -.92)), smooth(.2, .9, down)))
    if down < .3:
        kept = {b: pose.turn[f"{b}.l"] for b in ("clavicle", "upper_arm", "forearm", "hand")}
        pose_free(pose, "l", f, down)
        k = smooth(.0, .3, down)
        for b, m in kept.items():
            pose.turn[f"{b}.l"] = pose.turn[f"{b}.l"].to_quaternion().slerp(m.to_quaternion(), k).to_matrix()
    pose.settle(IDLE, 1 - smooth(0, 4, f))
    return pose


def pose_free(pose, side, f, down):
    late = smooth(60, 86, f)
    pose.free(side, swing=30 * down + START["swing"] * late, bend=40 * down + START["bend"] * late, away=8 * down)
    return pose


def guarda_canguro(t):
    """The left hand holds the pouch from below, the right one puts the thing in from above and pats it."""
    f = t * CANGURO["frames"]
    end = CANGURO["frames"]
    pose = Pose(hips=eased(f, [(0, (0, 0, 0)), (12, (.002, .020, -.012)), (24, (.002, .016, -.010)), (33, (.0, .012, -.012)), (end, (0, 0, 0))]))
    pose.trunk(**trunk(f, hips=[(0, 0, 0, 0), (12, -3, 0, 0), (33, -2, 0, 0), (end, 0, 0, 0)],
                       spine=[(0, *BENT["spine"]), (12, 5, -1, 0), (24, 4, -1, 0), (end, 0, 0, 0)],
                       chest=[(0, *BENT["chest"]), (12, 11, -4, 0), (24, 9, -3, 0), (32, 9, -2, 0), (end, 0, 0, 0)],
                       neck=[(0, *BENT["neck"]), (12, 20, -1, 0), (30, 18, 0, 0), (end, 0, 0, 0)],
                       head=[(0, *BENT["head"]), (11, 31, -1, 0), (30, 28, 0, 0), (45, 2, 0, 0), (end, 0, 0, 0)]))
    drop, pole = (.62, .45, -.62), (-.75, .35, -.55)
    pose.carry("r", *three(f, [(0, BELLY), (8, ((-.050, -.290, 1.130), pole, (.70, .45, -.30))), (14, ((-.032, -.245, 1.070), pole, drop)), (20, ((-.022, -.212, .992), pole, drop)), (22, ((-.022, -.214, .994), pole, drop)),
                               (27, ((-.060, -.290, 1.085), pole, (.55, .75, -.35))), (31, ((-.058, -.262, 1.010), pole, (.30, .95, -.10))), (34, ((-.052, -.214, .972), pole, (.22, .97, -.05))), (36, ((-.052, -.216, .972), pole, (.22, .97, -.05))),
                               (40, ((-.080, -.285, .985), pole, (.45, .88, -.05))), (47, (HANG["r"][0] + V((-.005, -.040, .025)), HANG["r"][1], HANG["r"][2])), (end, HANG["r"])]))
    left = HANG["l"]
    pose.carry("l", *three(f, [(0, held_left()), (9, ((.130, -.245, .925), (.75, .40, -.45), (-.55, .70, .45))), (13, ((.103, -.205, .938), (.75, .40, -.45), (-.55, .70, .45))), (36, ((.103, -.205, .938), (.75, .40, -.45), (-.55, .70, .45))),
                               (45, (left[0] + V((.005, -.050, .030)), left[1], left[2])), (end, left)]))
    pose.settle(held(), 1 - smooth(0, 7, f), [f"{b}.l" for b in ("clavicle", "upper_arm", "forearm", "hand")])
    pose.settle(IDLE, smooth(end - 5, end, f))
    return pose


def held(f=0):
    """Where the first two gestures end and the others begin."""
    pose = Pose()
    pose.trunk(**BENT)
    pose.carry("r", *BELLY)
    pose.free("l", **START)
    return pose


def held_left():
    return held().grip("l")


# -- the backpack comes off, and goes on again -----------------------------------------------
def skinned(pose, q):
    """A corner of the worn straps in a pose."""
    out = V((0, 0, 0))
    for bone, w in padre.skin_torso(q).items():
        out += (pose.place(bone) + pose.turn[bone] @ (q - joint(bone))) * w
    return out


def spread(path, ups, seen=None):
    """Ten corners along a path, as far apart as those of the worn strap. If the path is of another length,
    only what lies beyond `seen` metres takes the difference."""
    steps, total = lengths(path), 0
    whole = sum(steps)
    seen = whole * .0 if seen is None else min(seen, whole * .95, LONG * .95)
    marks, out = [0], []
    for step in lengths(WORN["l"]):
        marks.append(marks[-1] + step)
    for mark in marks:
        x = mark if mark <= seen else seen + (mark - seen) * (whole - seen) / (LONG - seen)
        for n, step in enumerate(steps):
            if x <= step + 1e-9 or n == len(steps) - 1:
                k = min(1, x / max(step, 1e-9))
                out.append((path[n].lerp(path[n + 1], k), ups[n].lerp(ups[n + 1], k)))
                break
            x -= step
    return out


def rounded(path, ups, times=2):
    """The same path with its corners cut."""
    for _ in range(times):
        p, u = [path[0]], [ups[0]]
        for n in range(len(path) - 1):
            for k in (.25, .75):
                if (n, k) not in ((0, .25), (len(path) - 2, .75)):
                    p.append(path[n].lerp(path[n + 1], k))
                    u.append(ups[n].lerp(ups[n + 1], k))
        path, ups = p + [path[-1]], u + [ups[-1]]
    return path, ups


def slack(make):
    """A path whose hanging part is as deep as the strap is long."""
    low, high = 0.0, .7
    for _ in range(18):
        mid = (low + high) / 2
        low, high = (mid, high) if sum(lengths(make(mid)[0])) < LONG else (low, mid)
    return spread(*make(low))


def mix(a, b, k):
    return [(p.lerp(q, k), u.lerp(v, k)) for (p, u), (q, v) in zip(a, b)]


def clear(pose, share):
    """Keeps a point out of his trunk, which is as good as oval."""
    middle, turn = pose.place("chest"), pose.turn["chest"]
    low = pose.place("hips")

    def out(p):
        q = turn.transposed() @ (p - middle) + joint("chest")
        k = share * smooth(.78, .86, q.z) * (1 - smooth(1.32, 1.42, q.z))
        way = p.z - low.z
        axis = low.lerp(middle, min(1, max(0, way / (middle.z - low.z))))
        flat = turn.transposed() @ (p - axis)
        far = math.hypot(flat.x / .222, flat.y / .180)
        if k <= 0 or far >= 1 or far < 1e-6:
            return p
        return p + turn @ V((flat.x, flat.y, 0)) * (1 / far - 1) * k
    return out


def firm(nodes, out=None):
    """Gives every piece of a strap its own length again, outside of him."""
    points, steps = [p.copy() for p, _ in nodes], lengths(WORN["l"])
    for turn in range(60):
        if out and turn < 50:
            points[1:-1] = [out(p) for p in points[1:-1]]
        for n, step in enumerate(steps):
            gap = points[n + 1] - points[n]
            move = gap * (1 - step / max(gap.length, 1e-6))
            first, second = n > 0, n + 1 < len(points) - 1
            if first:
                points[n] += move * (.5 if second else 1)
            if second:
                points[n + 1] -= move * (.5 if first else 1)
    return [(p, u) for p, (_, u) in zip(points, nodes)]


def frames_of(nodes):
    """An upright matrix for every corner: along the strap, and up from what it lies on."""
    points = [p for p, _ in nodes]
    out = []
    for n, (p, up) in enumerate(nodes):
        along = (points[min(n + 1, len(points) - 1)] - points[max(n - 1, 0)]).normalized()
        out.append(Matrix.Translation(p) @ aim(along, up.normalized()).to_4x4())
    return out


RESTING = {side: frames_of([(p, V((s, -.3, .8))) for p in WORN[side]]) for side, s in SIDES.items()}


def bag(pose, q, sway, tilt):
    """Where the bag is: q goes from 0, on his back, round his left side to 1, before his belly."""
    chest = pose.turn["chest"]
    back = Matrix.Translation(pose.place("chest")) @ chest.to_4x4() @ Matrix.Translation(-joint("chest"))
    if q <= 0:
        return back
    centre = V((0, .1325, 1.165))
    yaw = math.degrees(math.atan2((chest @ V((1, 0, 0))).y, (chest @ V((1, 0, 0))).x))
    round_ = -180 * q + sway
    way = rot(Z, yaw + round_) @ V((0, 1, 0))
    local = rot(Z, round_) @ V((0, 1, 0))
    reach = math.hypot(.212 * local.x, .168 * local.y) + .012 + .050 * math.sin(math.pi * q)
    middle = pose.place("spine").lerp(pose.place("chest"), .5)
    at = V((middle.x, middle.y, 0)) + way * reach + rot(Z, yaw) @ V((.035 * smooth(.5, 1, q), 0, 0))
    at.z = pose.place("chest").z - joint("chest").z + centre.z - eased(q, [(0, 0), (.5, .235), (1, .185)])
    turn = rot(Z, yaw + round_) @ rot(X, tilt)
    hang = Matrix.Translation(at) @ turn.to_4x4() @ Matrix.Translation(-centre)
    k = smooth(0, .22, q)
    spot = (back @ centre).lerp(hang @ centre, k)
    return Matrix.Translation(spot) @ back.to_quaternion().slerp(hang.to_quaternion(), k).to_matrix().to_4x4() @ Matrix.Translation(-centre)


def left_strap(pose, put, q):
    """Over the left shoulder all the time. What turns with the bag passes unseen under his arm."""
    worn = [skinned(pose, p) for p in WORN["l"]]
    worn[0], worn[-1] = put @ WORN["l"][0], put @ WORN["l"][-1]
    up = pose.turn["chest"]
    one = spread(worn, [up @ V((1, -.3, .8))] * 10)
    if q <= 0:
        return one
    on = lambda x, y, z: pose.place("clavicle.l") + pose.turn["clavicle.l"] @ (V((x, y, z)) - joint("clavicle.l"))
    a, b = worn[0], worn[-1]
    top = on(.142, -.030, 1.432)
    path = [a, a.lerp(top, .5) + up @ V((0, -.012, .0)), top, on(.146, .030, 1.434), on(.152, .080, 1.385), on(.165, .060, 1.290), b.lerp(on(.150, .0, 1.15), .5), b]
    ups = [up @ V((.1, -.9, .5)), up @ V((.2, -.8, .6)), up @ V((.3, -.2, .9)), up @ V((.3, .2, .9)), up @ V((.3, .8, .5)), up @ V((.6, .6, 0)), up @ V((.5, -.5, 0)), up @ V((0, -1, 0))]
    path, ups = rounded(path, ups, 1)
    two = spread(path, ups, (top - a).length + .13)
    nodes = mix(one, two, smooth(.18, .62, q))
    # What is seen of it, from the bag to the shoulder, keeps its length.
    for n, step in enumerate(lengths(WORN["l"])[:4]):
        p = nodes[n][0]
        nodes[n + 1] = p + (nodes[n + 1][0] - p).normalized() * step, nodes[n + 1][1]
    return nodes


def right_strap(pose, put, q, slide, let, sag):
    """`slide` goes from 0, on the shoulder, along the arm to 1, over the hand; `let` from there to hanging free."""
    s = -1
    up = pose.turn["chest"]
    a, b = put @ WORN["r"][0], put @ WORN["r"][-1]
    turn = put.to_3x3()
    out = []
    if slide < .34:
        worn = [skinned(pose, p) for p in WORN["r"]]
        worn[0], worn[-1] = a, b
        out.append((1 - smooth(0, .34, slide), spread(worn, [up @ V((s, -.3, .8))] * 10)))
    if let < 1 and slide > 0:
        chain = [pose.place(f"{n}.r") for n in ("upper_arm", "forearm", "hand")]
        chain.append(chain[-1] + (chain[-1] - chain[-2]).normalized() * .20)
        reach = max(.10, .06 + .94 * smooth(.20, 1.0, slide)) * sum(lengths(chain))
        for p, r in zip(chain, chain[1:]):
            step = (r - p).length
            if reach <= step or r is chain[-1]:
                c, axis = p.lerp(r, min(1, reach / step)), (r - p).normalized()
                break
            reach -= step
        thick = .082 - .018 * smooth(.3, .9, slide)
        side = (up @ V((-1, .15, .35)) - axis * (up @ V((-1, .15, .35))).dot(axis)).normalized()
        front = side.cross(axis).normalized()
        front = front if front.y < 0 else -front

        def loop(d):
            path = [a, a.lerp(c + side * thick, .55) + V((0, 0, .015)), c + side * thick, c + (side + front).normalized() * thick, c + front * thick, c - side * thick * .9 + front * thick * .3, c.lerp(b, .5) - V((0, 0, .04 + d)), b]
            ups = [up @ V((s, .5, .6)), side, side, side + front, front, -side, V((0, 0, -1)), turn @ V((0, -1, 0))]
            return rounded(path, ups, 1)
        out.append((smooth(0, .34, slide) * (1 - let), slack(loop)))
    if let > 0:
        # Loose, it hangs behind the bag's own edge and lags a little.
        flat = turn @ V((s, 0, 0))
        flat = V((flat.x, flat.y, 0)).normalized()
        face = turn @ V((0, -1, 0))

        # One of its corners is the lowest point, or the strap would end in a flat bar.
        TURN, steps = 6, lengths(WORN["r"])
        low, high = .05, .6
        for _ in range(18):
            d = (low + high) / 2
            end = b + V((0, 0, -d)) + sag
            fall = rounded([a, a + face * .020 + flat * .018 + V((0, 0, -.05)), a.lerp(b, .6) + face * .022 + flat * .030 + sag * .3, b.lerp(end, .5) + face * .012 + flat * .020, end], [face] * 5, 1)[0]
            low, high = (d, high) if sum(lengths(fall)) < sum(steps[:TURN]) else (low, d)
        nodes = []
        for part, own in ((fall, steps[:TURN]), (rounded([end, end + V((0, 0, .06)) - flat * .020, b.lerp(end, .45) - flat * .085, b], [face] * 4, 1)[0], steps[TURN:])):
            pieces = lengths(part)
            for n in range(len(own) + (part is not fall)):
                x = sum(own[:n]) / sum(own) * sum(pieces)
                for k, piece in enumerate(pieces):
                    if x <= piece or k == len(pieces) - 1:
                        nodes.append((part[k].lerp(part[k + 1], min(1, x / piece)), face))
                        break
                    x -= piece
        out.append((let * (smooth(0, .34, slide) if slide < .34 else 1), nodes))
    whole, nodes = 0, None
    for w, more in out:
        if w > 0:
            whole += w
            nodes = more if nodes is None else mix(nodes, more, w / whole)
    return nodes


def guarda_morral(t):
    """One shoulder out of its strap, the bag round his left side to the front, the thing in, and all of it back."""
    f = t * MORRAL["frames"]
    end = MORRAL["frames"]
    q = eased(f, [(0, 0), (11, 0), (20, .10), (31, .52), (45, .975), (50, 1), (69, 1), (75, .95), (86, .45), (95, .06), (100, 0), (end, 0)])
    pose = Pose(hips=eased(f, [(0, (0, 0, 0)), (9, (-.022, .006, -.010)), (22, (-.030, .020, -.022)), (36, (.014, .030, -.030)), (46, (.012, .024, -.034)), (54, (.004, .022, -.016)), (66, (.002, .024, -.018)),
                                     (74, (.018, .022, -.030)), (86, (-.012, .010, -.026)), (97, (-.022, .0, -.014)), (104, (-.004, 0, -.006)), (end, (0, 0, 0))]))
    pose.trunk(**trunk(f, hips=[(0, 0, 0, 0), (12, 1, -4, 0), (32, 0, 9, 0), (46, -3, 4, 0), (70, -3, 2, 0), (78, -1, 6, 0), (90, 1, -7, 0), (101, 0, -2, 0), (end, 0, 0, 0)],
                       spine=[(0, *BENT["spine"]), (11, 5, -8, -4), (32, 7, 13, 1), (46, 4, 4, 0), (66, 5, 2, 0), (77, 6, 12, 1), (90, 6, -11, -3), (101, 2, -3, -1), (end, 0, 0, 0)],
                       chest=[(0, *BENT["chest"]), (10, 8, -13, -9), (20, 9, -4, -7), (32, 12, 20, 2), (46, 9, 6, 1), (58, 10, 3, 0), (66, 11, 3, 0), (77, 10, 18, 2), (90, 9, -15, -5), (97, 5, -9, -7), (104, 1, -2, -1), (end, 0, 0, 0)],
                       neck=[(0, *BENT["neck"]), (10, 11, -10, -3), (32, 15, 5, 2), (46, 20, -3, 0), (66, 21, -3, 0), (78, 15, 4, 0), (92, 9, -9, -2), (end, 0, 0, 0)],
                       head=[(0, *BENT["head"]), (9, 14, -14, -4), (24, 18, -12, 0), (40, 27, -10, 0), (50, 31, -6, 0), (66, 32, -6, 0), (78, 20, -8, 0), (92, 8, -10, -2), (104, 4, -2, 0), (end, 0, 0, 0)]))
    sway = eased(f, [(0, 0), (38, 0), (48, -7), (55, 3), (61, 0), (69, 0), (72, -4), (80, 0), (end, 0)])
    tilt = eased(f, [(0, 0), (14, -2), (31, -13), (44, 4), (52, -10), (58, -7), (69, -7), (74, -2), (86, -14), (96, 0), (end, 0)])
    put = bag(pose, q, sway, tilt)
    pose.spots["pack"] = put

    # The right arm: down and out of the strap, up over the opening, in, out, and back through the strap.
    down, wait, over = (-.80, .50, -.10), (-.60, .25, -.75), (-.78, .10, -.60)
    into = MOUTH
    pose.carry("r", *three(f, [(0, BELLY), (7, ((-.215, -.215, .950), (-.55, .55, -.60), (.90, .25, .15))), (13, ((-.330, -.085, .825), down, (.95, .15, 0))), (20, ((-.345, -.085, .815), down, (.95, .10, 0))),
                               (30, ((-.320, -.250, .930), (-.60, .50, -.55), (.92, .10, -.05))), (40, ((-.335, -.310, 1.075), wait, (.80, .25, -.35))), (46, ((-.330, -.300, 1.165), wait, (.72, .25, -.50))), (50, ((-.285, -.320, 1.205), wait, (.65, .25, -.60))),
                               (57, (into + V((-.035, -.010, .150)), over, (.45, .25, -.85))), (64, (into, over, (.45, .25, -.85))), (68, (into + V((-.010, 0, .015)), over, (.45, .25, -.85))),
                               (71, (into + V((-.090, -.040, .140)), over, (.55, .25, -.75))), (74, ((-.300, -.300, 1.200), wait, (.70, .25, -.55))), (82, ((-.300, -.220, 1.000), (-.60, .50, -.55), (.90, .15, -.10))), (89, ((-.340, -.070, .825), down, (.95, .15, 0))),
                               (95, ((-.350, -.050, .840), down, (.95, .10, 0))), (101, ((-.335, -.085, .880), (-.75, .55, -.20), (.93, .15, .05))), (end, HANG["r"])]),
               shrug=eased(f, [(0, 1.6), (9, -9), (18, -6), (30, 1), (57, 3), (70, 2), (88, -6), (96, 2), (100, 9), (106, 3), (end, 1.6)]))
    # The left arm keeps clear of the bag, then holds it from its side.
    left = HANG["l"]
    side = MOUTH + V((.165, -.030, -.135))
    pose.carry("l", *three(f, [(0, held_left()), (12, ((.355, -.180, .890), (.75, .50, -.35), (-.90, .10, .05))), (22, ((.440, -.290, 1.100), (.80, .45, -.20), (-.75, .15, -.55))), (31, ((.440, -.420, 1.180), (.85, .20, -.35), (-.75, .25, -.55))),
                               (41, ((.330, -.430, 1.040), (.85, .25, -.40), (-.90, .20, -.15))), (50, (side, (.80, .35, -.45), (-.97, .10, .10))), (68, (side, (.80, .35, -.45), (-.97, .10, .10))),
                               (76, ((.330, -.410, 1.100), (.85, .20, -.35), (-.85, .30, -.30))), (85, ((.440, -.330, 1.150), (.80, .45, -.20), (-.75, .15, -.55))), (96, ((.385, -.170, .930), (.75, .50, -.35), (-.90, .10, -.10))), (end, left)]),
               shrug=eased(f, [(0, 1.6), (14, 5), (30, 9), (48, 4), (68, 4), (84, 8), (100, 2), (end, 1.6)]))
    pose.settle(held(), 1 - smooth(0, 7, f), [f"{b}.l" for b in ("clavicle", "upper_arm", "forearm", "hand")])
    pose.settle(IDLE, smooth(end - 6, end, f))

    lid = eased(f, [(0, 0), (40, 0), (50, 1), (67, 1), (76, 0), (end, 0)])
    for name, at in HINGES.items():
        pose.spots[name] = put @ Matrix.Translation(at) @ rot(X, -128 * lid).to_4x4() @ Matrix.Translation(-at)
    slide = eased(f, [(0, 0), (3, 0), (10, .40), (19, 1), (90, 1), (98, .36), (104, 0), (end, 0)])
    let = eased(f, [(0, 0), (17, 0), (25, 1), (83, 1), (91, 0), (end, 0)])
    sag = V(eased(f, [(0, (0, 0, 0)), (24, (-.06, .05, 0)), (34, (.02, .10, 0)), (44, (.05, .02, 0)), (52, (-.03, -.01, 0)), (58, (.01, 0, 0)), (64, (0, 0, 0)), (76, (-.03, -.02, 0)), (86, (.0, -.07, 0)), (92, (0, 0, 0)), (end, (0, 0, 0))]))
    for name, nodes in (("l", left_strap(pose, put, q)), ("r", right_strap(pose, put, q, slide, let, sag))):
        if name == "r" and (0 < slide):
            nodes = firm(nodes, clear(pose, smooth(.35, .9, slide)))
        steps = [a / b for a, b in zip(lengths([p for p, _ in nodes]), lengths(WORN["l"]))]
        STRETCH.setdefault(name, []).append((round(f), [round(k, 2) for k in steps]))
        for i in INNER:
            pose.spots[f"correa_{name}{i}"] = frames_of(nodes)[i] @ RESTING[name][i].inverted()
    return pose


STRETCH = {}
MOUTH = V((.020, -.262, 1.115))             # the thing inside the open bag, when it is before him

GESTURES = {"agarra_medio": (MEDIO["frames"], agarra_medio), "agarra_piso": (PISO["frames"], agarra_piso), "guarda_canguro": (CANGURO["frames"], guarda_canguro), "guarda_morral": (MORRAL["frames"], guarda_morral)}


# -- the loose bags -----------------------------------------------------------------------
def opened(part, cut, dark="ink", rim=.012, deep=.16):
    """Cuts the top off and leaves a rim with a dark inside. Returns the lid, closed below, as another part."""
    lid = Part()
    lid.bm.free()
    lid.bm = part.bm.copy()
    lid.color, lid.mark = lid.bm.faces.layers.int["swatch"], lid.bm.faces.layers.int["cut"]
    for p, low in ((part, True), (lid, False)):
        bm = p.bm
        found = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut), plane_no=(0, 0, 1), clear_outer=low, clear_inner=not low)
        edges = [e for e in found["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        face = bmesh.ops.contextual_create(bm, geom=edges)["faces"][0]
        bm.normal_update()
        if (face.normal.z > 0) != low:
            face.normal_flip()
        if low:
            p.paint([face], "blue_wood_dk")
            bmesh.ops.inset_region(bm, faces=[face], thickness=rim, depth=0)
            p.paint([face], dark)
            sides = bmesh.ops.inset_region(bm, faces=[face], thickness=.004, depth=-deep)["faces"]
            p.paint(sides, dark)
        else:
            p.paint([face], "blue_wood_dk")
    return lid


def strip(points, half, thick, color, s):
    p = Part()
    p.sweep([(-half, -thick), (half, -thick), (half, thick), (-half, thick)], points, color, up=(s, -.3, .8))
    return p


def small():
    """padre.knapsack() with its zip open."""
    w, d, h = .270, .130, .350
    shell, rest = Part(), Part()
    shell.box((w, d, h), (0, 0, h / 2), "wall_blue", .032, taper=(.88, .84))
    lid = opened(shell, h * .795)
    whole = padre.knapsack(straps=False, shell=False)
    place = Matrix.Translation((0, .1325 + d / 2, .990)) @ Matrix.Rotation(math.pi, 4, "Z")
    rest.add(shell, place)
    rest.add(whole, Matrix())
    top = Part()
    top.add(lid, place)
    handle = Part()
    handle.sweep([(.0085 * math.cos(math.tau * k / 5), .0085 * math.sin(math.tau * k / 5)) for k in range(5)], [(-.034, .020, h - .008), (-.028, .020, h + .030), (.028, .020, h + .030), (.034, .020, h - .008)], "blue_wood_dk", up=(0, 1, 0))
    top.add(handle, place)
    return rest, top, {side: strip(WORN[side], .018, .006, "blue_wood_dk", s) for side, s in SIDES.items()}


def big():
    """padre.backpack() with its lid, and the blanket on it, thrown back."""
    body, lid, straps = padre.backpack(apart=True)
    return body, lid, straps


LOOSE = {"suelto_morral_chico": small, "suelto_morral_grande": big}


def loosen(rig):
    """More bones for the rig, and the two bags on them."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (up, at) in BONES.items():
        bone = rig.data.edit_bones.new(name)
        bone.head, bone.tail = at, at + V((0, 0, .04))
        bone.parent = rig.data.edit_bones[up]
    bpy.ops.object.mode_set(mode="OBJECT")
    for name in BONES:
        rig.pose.bones[name].rotation_mode = "QUATERNION"
    out = {}
    for name, make in LOOSE.items():
        body, lid, straps = make()
        parts = [padre.weighed(body, name, lambda q: {"pack": 1}), padre.weighed(lid, "lid", lambda q: {f"tapa_{name.split('_')[-1]}": 1})]
        for side, part in straps.items():
            def nearest(q, side=side):
                i = min(range(10), key=lambda n: (WORN[side][n] - q).length)
                return {f"correa_{side}{i}" if i in INNER else "pack": 1}
            parts.append(padre.weighed(part, f"strap_{side}", nearest))
        bpy.ops.object.select_all(action="DESELECT")
        for obj in parts:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        parts[0].data.name = name
        parts[0]["hidden"] = True
        out[name] = padre.hang(parts[0], rig)
    return out
