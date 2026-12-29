"""How the father is grabbed, wounded and bandaged: more clips for padre.py, at 60 fps.

He stands on the feet of the idle pose wherever a clip begins or ends there. In forcejeo
somebody holds his shoulders from .75 m ahead with the clip `grab` of infectados.py, whose
hold lasts one second and is hauled at twice: the loop here is as long and gives way with it.
"""
import math

from mathutils import Matrix, Vector

import gestos
import padre
from gestos import ALONG, HANG, IDLE, PALMS, WORST, eased
from padre import SIDES, X, Y, Z, aim, joint, rot, smooth, swell, wave

V = Vector
SKIN = .017                                 # the inside of the palm, out of the middle of the hand
FEET = {"r": (-.03, .02, 0, 0, 0, 10), "l": (.09, .045, 0, 0, 0, 13)}     # of the idle pose: ahead, out, up, heel up, toes, turned out
ARMS = [f"{b}.{s}" for s in SIDES for b in ("clavicle", "upper_arm", "forearm", "hand")]


def basis(a, b):
    a = a.normalized()
    b = (b - a * b.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


class Pose(gestos.Pose):
    def __init__(self, pos=(0, 0, 0)):
        super().__init__(hips=pos)

    def body(self, c):
        """Turns added to those of the idle pose, and the feet."""
        for name in ("hips", "spine", "chest", "neck", "head"):
            lean, twist, tip = c.get(name, (0, 0, 0))
            self.turn[name] = rot(X, lean) @ rot(Z, -twist) @ rot(Y, tip) @ self.rest.turn[name]
        self.turn["pack"] = self.turn["chest"] @ rot(X, -.5)
        for side in SIDES:
            ahead, out, up, heel, toes, yaw = c.get(f"f{side}", FEET[side])
            self.leg(side, ahead, heel, toes, yaw=yaw, out=out, lift=max(0, up))

    def limb(self, side, ankle, pole, foot, toes):
        """A leg that does not stand: where the ankle is, where the knee looks, how foot and toes are turned."""
        thigh, shin, end = (joint(f"{n}.{side}") for n in ("thigh", "shin", "foot"))
        hip = self.place(f"thigh.{side}")
        reach = V(ankle) - hip
        a, b = (shin - thigh).length, (end - shin).length
        d = min(reach.length, (a + b) * .9985)
        self.short = max(self.short, reach.length - d)
        way = reach.normalized()
        pole = V(pole) - way * V(pole).dot(way)
        cos = (a * a + d * d - b * b) / (2 * a * d)
        knee = hip + way * (a * cos) + pole.normalized() * (a * math.sqrt(max(0, 1 - cos * cos)))
        front = V((0, -1, 0))
        self.turn[f"thigh.{side}"] = aim(knee - hip, pole) @ aim(shin - thigh, front).transposed()
        self.turn[f"shin.{side}"] = aim(hip + way * d - knee, pole) @ aim(end - shin, front).transposed()
        self.turn[f"foot.{side}"], self.turn[f"toes.{side}"] = foot, toes
        return knee

    def lay(self, side, spot, pole, palm, fingers=(0, 0, 1), line=0.0, depth=SKIN, shrug=1.6, share=.5):
        """Bends the arm until `spot` is `depth` out of the palm. The hand is in line with the forearm, or as far
        as `line` turned to where the fingers have to look, as a palm that leans on something has to be."""
        s = SIDES[side]
        root, mid, end = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
        self.turn[f"clavicle.{side}"] = self.turn["chest"] @ rot(Y, -shrug * s)
        shoulder = self.place(f"upper_arm.{side}")
        u0, f0 = (mid - root).normalized(), (end - mid).normalized()
        n0 = (PALMS[side] - f0 * PALMS[side].dot(f0)).normalized()
        hinge0 = u0.cross(Y).normalized()
        hinge0 = hinge0 if hinge0.x > 0 else -hinge0
        a, b, spot, palm, pole, fingers = (mid - root).length, (end - mid).length, V(spot), V(palm).normalized(), V(pole), V(fingers).normalized()
        f = h = (spot - shoulder).normalized()
        for _ in range(60):
            n = (palm - h * palm.dot(h)).normalized()
            way = spot - h * ALONG - n * depth - shoulder
            d = min(way.length, (a + b) * .998)
            short = way.length - d
            w = way.normalized()
            e = (pole - w * pole.dot(w)).normalized()
            cos = (a * a + d * d - b * b) / (2 * a * d)
            elbow = shoulder + w * (a * cos) + e * (a * math.sqrt(max(0, 1 - cos * cos)))
            f = (shoulder + w * d - elbow).normalized()
            h = (h + (f * (1 - line) + fingers * line).normalized()).normalized()
        hinge = w.cross(e)
        self.turn[f"upper_arm.{side}"] = aim((elbow - shoulder).normalized(), hinge) @ aim(u0, hinge0).transposed()
        fore = aim(f, hinge) @ aim(f0, hinge0).transposed()
        level = h.rotation_difference(f) @ n
        now = fore @ n0
        twist = math.atan2(now.cross(level).dot(f), now.dot(level))
        self.turn[f"forearm.{side}"] = Matrix.Rotation(twist * share, 3, f) @ fore
        self.turn[f"hand.{side}"] = basis(h, n) @ basis(f0, n0).transposed()
        behind = (self.turn["chest"].transposed() @ (elbow - self.place("chest"))).y
        for key, value in (("short", short), ("twist", abs(math.degrees(twist))), ("elbow", behind), ("bend", math.degrees(h.angle(f)))):
            WORST[key] = max(WORST[key], value)
        return elbow

    def spot(self, side, depth=SKIN):
        """What `lay` would have been told to come to this arm: the place, the elbow, the palm and the fingers."""
        end, mid, root = (self.place(f"{n}.{side}") for n in ("hand", "forearm", "upper_arm"))
        f0 = (joint(f"hand.{side}") - joint(f"forearm.{side}")).normalized()
        n0 = (PALMS[side] - f0 * PALMS[side].dot(f0)).normalized()
        h, n = self.turn[f"hand.{side}"] @ f0, self.turn[f"hand.{side}"] @ n0
        return end + h * ALONG + n * depth, (mid - (root + end) / 2).normalized(), n, h


REST = {side: Pose.spot(IDLE, side) for side in SIDES}


def track(f, keys, loop=None):
    """What every part does at a frame, from {frame: {part: values}}; in a loop the last key is the first again."""
    out = {}
    for name in {n for row in keys.values() for n in row}:
        row = [(k, V(v[name]) if len(v[name]) > 1 else v[name][0]) for k, v in sorted(keys.items()) if name in v]
        if loop:
            row = [(k + turn * loop, v) for turn in (-1, 0, 1) for k, v in row if turn or k < loop]
            row = [r for n, r in enumerate(row) if not n or r[0] > row[n - 1][0]]
        out[name] = eased(f, [(k, tuple(v)) if isinstance(v, Vector) else (k, v) for k, v in row]) if len(row) > 1 else row[0][1]
    return out


def arms(pose, c, depth, sides="rl"):
    for side in sides:
        pose.lay(side, c[f"a{side}"], c[f"e{side}"], c[f"p{side}"], c.get(f"d{side}", (0, 0, 1)), c.get(f"k{side}", 0), depth[side], c.get(f"s{side}", 1.6))


# -- held by the shoulders ------------------------------------------------------------------
HELD = dict(pos=(.004, .070, -.072), hips=(-8, 3, 0), spine=(-11, 2, 0), chest=(-15, 3, 0), neck=(-6, 6, 2), head=(1, 13, 5), fl=(.040, .060, 0, 0, 0, 16), fr=(-.350, .050, 0, 24, 0, 24),
            ar=(-.112, -.350, 1.205), al=(.116, -.350, 1.185), er=(-.70, .05, -.70), el=(.70, .05, -.70), pr=(.12, -1, .05), pl=(-.12, -1, .05), dr=(.10, -.35, 1), dl=(-.10, -.35, 1), kr=(.62,), kl=(.62,), sr=(8,), sl=(8,))
FORCEJEO = {"frames": 60}


def struggle(f):
    """The numbers of the loop: the one who holds him hauls at 0-15 and, less, at 30-45, and sways once."""
    t = f / FORCEJEO["frames"]
    late = t - .035
    pull = max(0, math.sin(math.tau * 2 * late)) ** 1.5 * (1 if (late % 1) < .5 else .6)
    push = max(0, -math.sin(math.tau * 2 * late)) ** 1.5 * (1 if (late % 1) < .5 else .8)
    sway = math.sin(math.tau * t)
    c = {k: V(v) if len(v) > 1 else v[0] for k, v in HELD.items()}
    add = lambda name, *more: c.__setitem__(name, c[name] + (V(more) if len(more) > 1 else more[0]))
    add("pos", -.034 * sway, -.030 * pull + .012 * push, -.010 * pull - .012 * push)
    add("hips", 2 * pull - 1 * push, -4 * sway, -2 * sway)
    add("spine", 3 * pull - 2 * push, -4 * sway, -3 * sway)
    add("chest", 5 * pull - 4 * push, -8 * sway, -5 * sway)
    add("neck", 1 * pull + 3 * push, 3 * sway, 2 * sway)
    add("head", -5 * pull + 5 * push, 6 * sway, 4 * sway)
    for side, m in (("r", 1), ("l", -1)):
        add("a" + side, -.030 * sway, -.050 * pull - .010 * push - .012 * sway * m, .010 * push)
        add("s" + side, 4 * pull)
    return c


def forcejeo(t):
    c = struggle(t * FORCEJEO["frames"])
    pose = Pose(c["pos"])
    pose.body(c)
    arms(pose, c, {"r": SKIN, "l": SKIN})
    return pose


# -- and pushes him off ----------------------------------------------------------------------
EMPUJA = {"frames": 40, "lands": 9, "back": .30, "from": 14, "until": 32}


def backed(f):
    """Metres that he has stepped back: the game moves him, the clip stays in place."""
    return EMPUJA["back"] * smooth(EMPUJA["from"], EMPUJA["until"], f)


def empuja(t):
    """Gathers himself, both arms straight out from the back leg, and one step back with what is left of it."""
    f, end = t * EMPUJA["frames"], EMPUJA["frames"]
    first = {k: tuple(v) if isinstance(v, Vector) else (v,) for k, v in struggle(0).items()}
    out = dict(er=(-.75, .10, -.60), el=(.75, .10, -.60), pr=(.12, -1, .12), pl=(-.12, -1, .12))
    c = track(f, {
        0: first,
        5: dict(pos=(.004, .060, -.098), hips=(-4, 1, 0), spine=(-5, 1, 0), chest=(-7, 1, 0), neck=(4, 2, 0), head=(10, 4, 0), ar=(-.115, -.290, 1.175), al=(.120, -.288, 1.155), sr=(9,), sl=(9,), kr=(.72,), kl=(.72,)),
        EMPUJA["lands"]: dict(pos=(.0, .046, -.082), hips=(-1, 0, 0), spine=(-2, 0, 0), chest=(-3, 0, 0), neck=(2, 2, 0), head=(7, 2, 0), ar=(-.118, -.362, 1.215), al=(.122, -.360, 1.205), sr=(4,), sl=(4,), kr=(.66,), kl=(.66,), **out),
        15: dict(pos=(-.002, -.060, -.058), hips=(10, 0, 0), spine=(12, 0, 0), chest=(15, -1, 0), neck=(4, 0, 0), head=(-3, 0, 0), ar=(-.128, -.650, 1.260), al=(.133, -.646, 1.250), sr=(-3,), sl=(-3,), kr=(.60,), kl=(.60,)),
        19: dict(pos=(-.003, -.048, -.056), chest=(14, -1, 0), ar=(-.135, -.690, 1.245), al=(.140, -.686, 1.235), kr=(.48,), kl=(.48,)),
        26: dict(pos=(-.006, .020, -.040), hips=(3, 2, 0), spine=(5, 2, 0), chest=(7, 1, 0), neck=(4, 0, 0), head=(0, 0, 0), ar=(-.215, -.400, 1.050), al=(.220, -.400, 1.050), er=(-.70, .30, -.65), el=(.70, .30, -.65), pr=(.55, -.75, -.10), pl=(-.55, -.75, -.10), kr=(.10,), kl=(.10,)),
        33: dict(pos=(-.004, .012, -.022), hips=(1, 1, 0), spine=(3, 0, 0), chest=(5, 0, 0), neck=(3, 0, 0), head=(0, 0, 0), ar=(-.250, -.230, .900), al=(.235, -.270, .920), pr=(.90, -.25, -.20), pl=(-.90, -.25, -.20), kr=(0,), kl=(0,)),
        end: dict(pos=(0, 0, 0), hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), sr=(1.6,), sl=(1.6,), kr=(0,), kl=(0,),
                  **{f"{part}{s}": tuple(v) for s in SIDES for part, v in zip("aepd", REST[s])}),
    })
    # Where his feet are on the street: (frame, ahead, out, up, heel up, toes, turned out).
    steps = {"r": [(0, -.350, .050, 0, 24, 0, 24), (14, -.350, .050, 0, 30, 0, 24), (17, -.352, .049, .012, 20, 4, 22), (22, -.340, .032, .030, 4, 0, 16), (27, -.330, .020, 0, 0, 0, 10), (end, -.330, .020, 0, 0, 0, 10)],
             "l": [(0, .040, .060, 0, 0, 0, 16), (22, .040, .060, 0, 4, 0, 16), (26, .010, .055, .030, 14, 6, 13), (33, -.200, .046, .012, -5, -5, 13), (37, -.210, .045, 0, 0, 0, 13), (end, -.210, .045, 0, 0, 0, 13)]}
    for side, rows in steps.items():
        at = eased(f, [(r[0], tuple(r[1:])) for r in rows])
        c[f"f{side}"] = (at[0] + backed(f), *at[1:])
    pose = Pose(c["pos"])
    pose.body(c)
    arms(pose, c, {"r": SKIN, "l": SKIN})
    pose.settle(IDLE, smooth(end - 7, end, f), ARMS + ["hips", "spine", "chest", "neck", "head", "pack"])
    return pose


# -- wounded ------------------------------------------------------------------------------------
HERIDO = {"frames": 150}
ROUND = .066                                # from the middle of a hand on his sleeve to the bone of the upper arm


def clasp(pose, share=.33, palm=(-.30, .92, -.10), pole=(-.50, -.20, -.85)):
    """The right hand round the left upper arm, from the front."""
    a, b = pose.place("upper_arm.l"), pose.place("forearm.l")
    pose.lay("r", a.lerp(b, share), pole, palm, depth=ROUND, shrug=4)


def herido_uno(t):
    """Bent over the arm and short of breath. Its upper half goes over the legs of any other clip."""
    breath, slow = swell(t * 2), wave(t)
    pose = Pose((.004 + .004 * slow, .010, -.012 - .003 * breath))
    pose.body(dict(hips=(2, -2, 1), spine=(5 + .8 * breath, -4, 2), chest=(9 - 2.4 * breath, -7, 4 + .6 * slow), neck=(7 + 1.2 * breath, 3, 2), head=(6 + 1.5 * breath, 2 + 3 * slow, 5)))
    pose.free("l", swing=11 + 1.0 * breath, bend=34 + 2 * breath, away=3, shrug=5 - 1.2 * breath, inward=30)
    clasp(pose)
    return pose


COJEA = {"frames": 56, "speed": 1.2, "metres": 1.12, "second": .38}


def on_thigh(pose, share=.46):
    """The right hand presses the thigh that hurts, from the front and a little from outside."""
    hip, knee = pose.place("thigh.r"), pose.place("shin.r")
    axis = (knee - hip).normalized()
    front = V((-.55, -.83, 0))
    front = (front - axis * front.dot(axis)).normalized()
    pose.lay("r", hip.lerp(knee, share) + front * .092, (-.70, .60, -.10), -front, axis + V((.15, 0, 0)), .35, SKIN, shrug=-7)


def cojea(t):
    """The right leg hurts: it comes down flat and stiff, gives way and is left at once; the good one makes the way."""
    period, speed = COJEA["frames"] / padre.FPS, COJEA["speed"]
    # At 0 the bad foot touches the ground; at `second` the good one takes over.
    on = smooth(.0, .13, t) * (1 - smooth(.33, .47, t))
    tall = smooth(.48, .70, t) * (1 - smooth(.80, 1.0, t))
    pose = Pose((.022 - .058 * on + .014 * tall, .022, -.030 - .040 * on + .016 * tall))
    bad = padre.step(t % 1, speed, period, .42, .175, .030, 0, 16, 0)
    good = padre.step((t - COJEA["second"]) % 1, speed, period, .72, .350, .055, 13, 46, 0)
    swung = math.sin(math.pi * min(1, max(0, (t - .42) / .58)))
    pose.body(dict(hips=(4 + 2 * on, 6 * math.cos(math.tau * (t - .02)), 6 * on - 7 * tall), spine=(5 + 5 * on, -1, -5 * on + 4 * tall), chest=(9 + 7 * on, -4 * math.cos(math.tau * (t - .06)) + 3, -11 * on + 1 * tall - 2),
                   neck=(5 + 6 * on, 0, -4 * on), head=(3 + 8 * smooth(.04, .18, t) * (1 - smooth(.34, .58, t)), 0, 3 * on),
                   fr=(bad[0], .030 + .055 * swung, bad[1], bad[2], bad[3], 24), fl=(good[0], -.005, good[1], good[2], good[3], 9)))
    swing = math.cos(math.tau * (t - .05))
    on_thigh(pose)
    pose.free("l", swing=4 + 14 * swing, bend=16 + 16 * on, away=8 + 14 * on, shrug=2 + 3 * on, inward=4)
    return pose


def cojea_quieto(t):
    """On the left leg, the hand on the right one, which only touches the ground with its toes."""
    breath, slow = swell(t * 2), wave(t)
    pose = Pose((.066 + .005 * slow, .014, -.012 + .002 * breath))
    pose.body(dict(hips=(3, -5, -7), spine=(6, -1, -2), chest=(11 + 1.2 * breath, 4, -5), neck=(5, 1, -1), head=(4 + breath, 6 * slow - 3, 1),
                   fr=(.080, .055, 0, 24, 2, 22), fl=(.010, .040, 0, 0, 0, 12)))
    on_thigh(pose)
    pose.free("l", swing=2 - breath, bend=12, away=9, shrug=1 + breath)
    return pose


# -- falls ---------------------------------------------------------------------------------------
CAE = {"frames": 96, "knees": 30, "side": 62, "still": 88}


def cae(t):
    """The knees give way, he sits on nothing for a moment, and goes over onto his right side."""
    f, end = t * CAE["frames"], CAE["frames"]
    c = track(f, {
        0: dict(pos=(0, 0, 0), hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), swr=(0, 0, 0, 12), swl=(0, 0, 0, 12), shr=(0,), shl=(0,)),
        9: dict(pos=(-.006, .010, -.070), hips=(6, 0, 2), spine=(9, 2, 0), chest=(13, 3, -2), neck=(14, 0, -2), head=(16, 0, -4), swr=(4, 10, 3, 14), swl=(6, 12, 3, 14)),
        CAE["knees"]: dict(pos=(-.014, -.215, -.410), hips=(-2, 0, -2), spine=(8, 3, -2), chest=(20, 5, -4), neck=(26, 0, -4), head=(30, 0, -6), swr=(12, 26, 10, 10), swl=(10, 22, 12, 10), shr=(-4,), shl=(-4,)),
        37: dict(pos=(-.020, -.200, -.445), hips=(4, 0, -5), spine=(14, 4, -5), chest=(24, 6, -8), neck=(27, 2, -8), head=(28, 2, -10), swr=(18, 30, 6, 10), swl=(14, 26, 8, 10)),
        46: dict(pos=(-.075, -.200, -.452), hips=(8, 0, -24), spine=(16, 4, -30), chest=(24, 6, -36), neck=(24, 2, -36), head=(22, 2, -34), swr=(48, 26, 20, 0), swl=(22, 34, 6, 20)),
        55: dict(pos=(-.190, -.190, -.600), hips=(12, 0, -58), spine=(18, 4, -64), chest=(24, 8, -68), neck=(24, 2, -66), head=(22, 2, -60), swr=(84, 24, 12, 0), swl=(34, 46, 0, 30)),
        CAE["side"]: dict(pos=(-.250, -.180, -.716), hips=(14, 0, -84), spine=(18, 4, -87), chest=(22, 8, -88), neck=(22, 2, -96), head=(20, 2, -103), swr=(92, 30, 4, 0), swl=(48, 58, -8, 40)),
        67: dict(pos=(-.255, -.180, -.706), hips=(16, 0, -83), spine=(20, 4, -85), chest=(25, 8, -86), neck=(23, 2, -93), head=(20, 2, -98), swl=(54, 62, -12, 40)),
        CAE["still"]: dict(pos=(-.255, -.180, -.716), hips=(18, 0, -84), spine=(23, 4, -87), chest=(28, 8, -88), neck=(26, 2, -96), head=(22, 2, -103), swr=(94, 34, 4, 0), swl=(58, 64, -16, 40)),
        end: dict(pos=(-.255, -.180, -.716)),
    })
    pose = Pose(c["pos"])
    pose.body({k: c[k] for k in ("hips", "spine", "chest", "neck", "head")})
    # Ankles, knees, and how far the feet are tipped over their toes.
    legs = track(f, {
        0: dict(ar=(-.128, .050, .105), al=(.153, -.070, .105), pr=(-.17, -1, 0), pl=(.22, -1, 0), tr=(0,), tl=(0,)),
        6: dict(ar=(-.128, .050, .105), al=(.153, -.070, .105), tr=(0,), tl=(0,)),
        18: dict(ar=(-.130, .000, .160), al=(.152, -.090, .150), tr=(46,), tl=(38,)),
        CAE["knees"]: dict(ar=(-.132, .040, .118), al=(.150, -.010, .118), pr=(-.10, -1, -.40), pl=(.14, -1, -.40), tr=(80,), tl=(78,)),
        46: dict(ar=(-.120, .060, .135), al=(.170, .010, .135), pr=(-.10, -1, -.34), pl=(.14, -1, -.30), tr=(100,), tl=(86,)),
        51: dict(ar=(-.040, .050, .132), pr=(.05, -1, -.02)),
        CAE["side"]: dict(ar=(.120, -.020, .082), al=(.230, -.075, .185), pr=(.25, -1, -.05), pl=(.30, -1, .15), tr=(112,), tl=(100,)),
        CAE["still"]: dict(ar=(.135, -.020, .080), al=(.265, -.090, .150), pr=(.28, -1, -.05), pl=(.32, -1, .05), tr=(112,), tl=(104,)),
        end: dict(tr=(112,)),
    })
    over = smooth(40, CAE["side"], f)
    for side, yaw in (("r", 10), ("l", 13)):
        flat = rot(Z, yaw * SIDES[side] * .5)
        tip = legs[f"t{side}"]
        foot = rot(Y, -78 * over * (1 if side == "r" else .8)) @ flat @ rot(X, tip)
        toes = rot(Y, -78 * over * (1 if side == "r" else .8)) @ flat @ rot(X, tip * (.15 + .75 * over) if tip > 0 else 0)
        pose.limb(side, legs[f"a{side}"], legs[f"p{side}"], foot, toes)
    for side in SIDES:
        swing, bend, away, inward = c[f"sw{side}"]
        pose.free(side, swing=swing, bend=bend, away=away, shrug=c[f"sh{side}"], inward=inward)
    # The right hand looks for the ground, catches a little of the weight and stays where it came down.
    loose = Pose(c["pos"])
    loose.turn.update({k: v.copy() for k, v in pose.turn.items()})
    down = track(f, {48: dict(e=(.45, .55, .55), up=(0,)), 55: dict(e=(.60, .10, .50), up=(1,)), CAE["side"]: dict(e=(1, -.40, .12)), CAE["still"]: dict(e=(1, -.40, .10))})
    if f > 44:
        pose.lay("r", (-.900, -.500, .026), down["e"], (.10, .05, -1), (-.55, -1, 0), .8 * down["up"], SKIN, shrug=-6)
        pose.settle(loose, 1 - smooth(44, 55, f), ("clavicle.r", "upper_arm.r", "forearm.r", "hand.r"))
    pose.settle(IDLE, 1 - smooth(0, 5, f))
    return pose


# -- bandages the arm --------------------------------------------------------------------------
VENDA = {"frames": 180, "first": 26, "last": 122, "tight": 138}


def venda(t):
    """The left forearm across the belly; the right hand winds the roll round the upper arm, pulls it tight and presses."""
    f, end = t * VENDA["frames"], VENDA["frames"]
    c = track(f, {
        0: dict(pos=(0, 0, 0), hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), up=(0,)),
        20: dict(pos=(-.004, .010, -.010), hips=(1, -2, 0), spine=(4, -4, 1), chest=(8, -8, 3), neck=(9, -12, 3), head=(14, -20, 8), up=(1,)),
        120: dict(pos=(-.002, .010, -.012), hips=(1, -2, 0), spine=(4, -4, 1), chest=(8, -8, 3), neck=(9, -12, 3), head=(15, -20, 8)),
        VENDA["tight"]: dict(pos=(-.010, .014, -.008), hips=(1, 1, 0), spine=(4, 1, 0), chest=(6, 2, 3), neck=(9, -14, 4), head=(12, -20, 14)),
        152: dict(pos=(-.002, .010, -.010), hips=(1, -1, 0), spine=(4, -3, 1), chest=(8, -6, 3), neck=(8, -10, 2), head=(12, -16, 6), up=(1,)),
        end: dict(pos=(0, 0, 0), hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), up=(0,)),
    })
    pose = Pose(c["pos"])
    pose.body(c)
    up = c["up"]
    rest = REST["l"]
    across = V((.045, -.262, 1.080)), V((.95, .05, -.30)), V((-.15, .95, -.25))
    pose.lay("l", *(rest[n].lerp(across[n], up) for n in range(3)), shrug=1.6 + 3 * up)
    a, b = pose.place("upper_arm.l"), pose.place("forearm.l")
    axis = (b - a).normalized()
    out = (X - axis * X.dot(axis)).normalized()
    front = out.cross(axis).normalized()
    front = front if front.y < 0 else -front
    # Round the arm: over the front to the outside, and back close to it, a little lower with every turn.
    turns = 2.5 * eased(f, [(VENDA["first"], 0), (VENDA["last"], 1)]) if f > VENDA["first"] else 0
    w = math.tau * (turns - .18)
    middle = a.lerp(b, .40 + .12 * smooth(VENDA["first"], VENDA["last"], f))
    about = middle + out * (.012 + .062 * math.sin(w)) + front * (.090 + .036 * math.cos(w))
    looks = (middle - about).normalized() * .6 + V((.15, .85, -.10))
    pull = eased(f, [(VENDA["last"], 0), (VENDA["tight"], 1), (VENDA["tight"] + 5, 1), (152, 0), (end, 0)]) if f > VENDA["last"] else 0
    press = smooth(VENDA["tight"] + 4, 152, f)
    about = about.lerp(middle + V((-.150, -.215, -.060)), pull).lerp(middle + front * .052, press * (1 - pull))
    come = smooth(0, VENDA["first"], f) * (1 - smooth(158, end, f))
    home = REST["r"]
    spot = home[0].lerp(about, come) + V((0, -.050, 0)) * math.sin(math.pi * come) * .8
    pose.lay("r", spot, home[1].lerp(V((-.60, -.05, -.80)), come), home[2].lerp(looks, come), depth=SKIN + (.0512 - SKIN) * come * (1 - .6 * press), shrug=1.6 + 2 * come)
    pose.settle(IDLE, max(1 - smooth(0, 5, f), smooth(end - 6, end, f)))
    return pose


CLIPS = {"forcejeo": (FORCEJEO["frames"], forcejeo), "empuja": (EMPUJA["frames"], empuja), "herido_uno": (HERIDO["frames"], herido_uno), "cojea": (COJEA["frames"], cojea), "cojea_quieto": (180, cojea_quieto),
         "cae": (CAE["frames"], cae), "venda": (VENDA["frames"], venda)}
LOOPS = ("forcejeo", "herido_uno", "cojea", "cojea_quieto")


def notes():
    """What the game reads in clip.userData, in seconds and metres."""
    t = lambda frame: round(frame / padre.FPS, 4)
    more = {
        "forcejeo": {"apart": .75},
        "empuja": {"lands": t(EMPUJA["lands"]), "back": EMPUJA["back"], "from": t(EMPUJA["from"]), "until": t(EMPUJA["until"])},
        "herido_uno": {"layer": "upper", "puno_r": .55},
        "cojea": {"speed": COJEA["speed"], "metres": COJEA["metres"]},
        "cae": {"knees": t(CAE["knees"]), "side": t(CAE["side"]), "still": t(CAE["still"])},
        "venda": {"first": t(VENDA["first"]), "last": t(VENDA["last"]), "tight": t(VENDA["tight"])},
    }
    return {name: {"seconds": t(frames), "loop": name in LOOPS, **more.get(name, {})} for name, (frames, _) in CLIPS.items()}
