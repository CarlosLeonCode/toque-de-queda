"""How the father hits, throws and finishes: more clips for padre.py, at 60 fps, and how he holds each weapon.

All begin and end in idle, and a weapon stays in the fist `mango_r` in one place for all of them.
The left arm is free, so it can go on carrying the torch; the two clips that end in _dos put the
left hand on the same stick, behind the right one.
"""
import math

from mathutils import Matrix, Vector

import gestos
import padre
from gestos import ALONG, IDLE, WORST
from lucha import FEET, Pose, basis, track
from padre import SIDES, Y, aim, joint, rot, smooth

V = Vector
HOLDS = {"r": padre.HANDLE, "l": padre.GRIPS["l"]}
INSIDE = .0162                              # from the middle of the hand to the inside of the closed palm
APART = .205                                # between both hands on a stick


def rest_of(side):
    """Fingers, inside of the palm and towards the thumb, of a hand at rest."""
    s = SIDES[side]
    d = (joint(f"hand.{side}") - joint(f"forearm.{side}")).normalized()
    n = gestos.PALMS[side]
    n = (n - d * n.dot(d)).normalized()
    return d, n, d.cross(n) * -s


def handle(side="r"):
    """Middle and axis of what the closed hand holds, at rest."""
    (d, n, thumb), (radius, slant) = rest_of(side), HOLDS[side]
    a = math.radians(slant)
    return joint(f"hand.{side}") + d * ALONG + n * (INSIDE + radius), d * math.cos(a) + thumb * math.sin(a)


class Fighter(Pose):
    def wield(self, side, spot, axis, pole, shrug=1.6, share=.5, knuckles=None):
        """Bends the arm until the handle is at `spot` and points along `axis`. The hand may still turn about the
        handle: it goes where the wrist bends and the forearm twists least, unless `knuckles` says where they look."""
        s = SIDES[side]
        root, mid, end = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
        self.turn[f"clavicle.{side}"] = self.turn["chest"] @ rot(Y, -shrug * s)
        shoulder = self.place(f"upper_arm.{side}")
        u0, f0 = (mid - root).normalized(), (end - mid).normalized()
        d0, n0, _ = rest_of(side)
        hinge0 = u0.cross(Y).normalized()
        hinge0 = hinge0 if hinge0.x > 0 else -hinge0
        radius, slant = HOLDS[side]
        co, si = math.cos(math.radians(slant)), math.sin(math.radians(slant))
        a, b, spot, axis, pole = (mid - root).length, (end - mid).length, V(spot), V(axis).normalized(), V(pole).normalized()
        one = axis.orthogonal().normalized()
        other = axis.cross(one)

        def turned(way):
            """Everything about the arm when the hand is turned so far about the handle."""
            h = axis * co + (one * math.cos(way) + other * math.sin(way)) * si
            n = ((axis - h * co) / si).cross(h) * (1 if s < 0 else -1)
            reach = spot - h * ALONG - n * (INSIDE + radius) - shoulder
            d = min(reach.length, (a + b) * .998)
            w = reach.normalized()
            e = (pole - w * pole.dot(w)).normalized()
            cos = (a * a + d * d - b * b) / (2 * a * d)
            elbow = shoulder + w * (a * cos) + e * (a * math.sqrt(max(0, 1 - cos * cos)))
            f = (shoulder + w * d - elbow).normalized()
            fore = aim(f, w.cross(e)) @ aim(f0, hinge0).transposed()
            level = h.rotation_difference(f) @ n
            now = fore @ n0
            twist = math.atan2(now.cross(level).dot(f), now.dot(level))
            bend, short = h.angle(f), reach.length - d
            return (bend / .60) ** 2 + (twist / 1.15) ** 2 + (short * 60) ** 2, h, n, w.cross(e), elbow, f, fore, twist, bend, short

        best = min(range(0, 360, 6), key=lambda k: turned(math.radians(k))[0])
        low, high = math.radians(best - 6), math.radians(best + 6)
        for _ in range(26):
            p, q = low + (high - low) * .382, low + (high - low) * .618
            low, high = (low, q) if turned(p)[0] < turned(q)[0] else (p, high)
        if knuckles is not None:
            low = high = math.atan2(V(knuckles).dot(other), V(knuckles).dot(one))
        _, h, n, hinge, elbow, f, fore, twist, bend, short = turned((low + high) / 2)
        self.turn[f"upper_arm.{side}"] = aim((elbow - shoulder).normalized(), hinge) @ aim(u0, hinge0).transposed()
        self.turn[f"forearm.{side}"] = Matrix.Rotation(twist * share, 3, f) @ fore
        self.turn[f"hand.{side}"] = basis(h, n) @ basis(d0, n0).transposed()
        behind = (self.turn["chest"].transposed() @ (elbow - self.place("chest"))).y
        for key, value in (("short", short), ("twist", abs(math.degrees(twist))), ("elbow", behind), ("bend", math.degrees(bend))):
            WORST[key] = max(WORST[key], value)
        return elbow

    def held(self, side="r"):
        """Where the handle is in this pose, where it points and where the elbow looks."""
        (middle, axis), turn = handle(side), self.turn[f"hand.{side}"]
        end, mid, root = (self.place(f"{n}.{side}") for n in ("hand", "forearm", "upper_arm"))
        return end + turn @ (middle - joint(f"hand.{side}")), turn @ axis, (mid - (root + end) / 2).normalized()


HANG = {side: Fighter.held(IDLE, side) for side in SIDES}
NONE = {name: (0, 0, 0) for name in ("pos", "hips", "spine", "chest", "neck", "head")}
LOOSE = (0, 0, 0, 12)


def home(two=False):
    """The keys of a clip where it begins and ends: idle, with what hangs in his right hand."""
    out = dict(NONE, ar=tuple(HANG["r"][0]), xr=tuple(HANG["r"][1]), er=tuple(HANG["r"][2]), sr=(1.6,), swl=LOOSE, shl=(0,), fr=FEET["r"], fl=FEET["l"])
    return dict(out, two=(0,)) if two else out


def strike(f, end, keys, away=5, back=8, two=False):
    """One blow: the right hand and what it holds along the keys, the other arm loose or on the same stick."""
    c = track(f, {0: home(two), **keys, end: home(two)})
    pose = Fighter(c["pos"])
    pose.body(c)
    pose.wield("r", c["ar"], c["xr"], c["er"], c["sr"])
    swing, bend, out, inward = c["swl"]
    pose.free("l", swing=swing, bend=bend, away=out, shrug=c["shl"], inward=inward)
    if two and c["two"] > .001:
        on = Fighter(c["pos"])
        on.turn.update({k: v.copy() for k, v in pose.turn.items()})
        on.wield("l", c["ar"] - c["xr"].normalized() * APART, c["xr"], c["el"], 3)
        pose.settle(on, c["two"], ("clavicle.l", "upper_arm.l", "forearm.l", "hand.l"))
    pose.settle(IDLE, max(1 - smooth(0, away, f), smooth(end - back, end, f)))
    return pose


# -- short: pan, knife, slipper ---------------------------------------------------------------
CORTO = {"frames": 36, "up": 11, "hit": 16, "through": 20}


def golpe_corto(t):
    """Up beside the ear and down across, from his right to his left, at the height of a head."""
    return strike(t * CORTO["frames"], CORTO["frames"], {
        CORTO["up"]: dict(pos=(-.020, .030, -.020), hips=(-3, 9, 0), spine=(-3, 15, -2), chest=(-4, 22, -4), neck=(2, 8, -2), head=(3, 2, 0), ar=(-.330, .030, 1.555), xr=(-.25, .62, .74), er=(-.75, -.30, -.58), sr=(9,), swl=(16, 34, 4, 26), shl=(2,)),
        CORTO["hit"]: dict(pos=(.012, -.045, -.040), hips=(5, -6, 0), spine=(8, -8, 1), chest=(13, -14, 3), neck=(6, -4, 0), head=(3, 0, 0), ar=(-.110, -.500, 1.300), xr=(.12, -.66, .74), er=(-.42, .25, -.87), sr=(6,), swl=(-8, 30, 10, 14), shl=(1,), fr=(-.03, .02, 0, 14, 0, 10)),
        CORTO["through"]: dict(pos=(.016, -.050, -.055), hips=(7, -10, 0), spine=(12, -14, 2), chest=(19, -22, 5), neck=(8, -6, 0), head=(4, 2, 0), ar=(.090, -.410, 1.000), xr=(.66, -.74, .10), er=(-.62, .30, -.72), sr=(2,), swl=(-14, 26, 12, 10), shl=(0,), fr=(-.03, .02, 0, 18, 0, 10)),
        25: dict(pos=(.010, -.030, -.040), ar=(.060, -.360, .950), xr=(.55, -.82, -.02), er=(-.62, .40, -.68), swl=(-8, 20, 8, 12)),
    }, away=7, back=8)


# -- long: machete, broomstick -------------------------------------------------------------------
LARGO = {"frames": 54, "up": 14, "hit": 23, "through": 29}


def golpe_largo(t, two=False):
    """The whole trunk winds up to the right; the blow comes down across him and is let run out by his left hip."""
    e = lambda *q: dict(el=q, two=(1,)) if two else {}
    return strike(t * LARGO["frames"], LARGO["frames"], {
        LARGO["up"]: dict(pos=(-.045, .055, -.045), hips=(-4, 16, 0), spine=(-5, 25, -3), chest=(-7, 36, -6), neck=(0, 12, -3), head=(3, 2, 0), ar=(-.250, .040, 1.560), xr=(-.30, .72, .62), er=(-.75, -.35, -.56), sr=(10,), swl=(26, 40, 2, 30), shl=(3,), fl=(.13, .045, 0, 10, 0, 13), **e(.60, -.55, -.60)),
        LARGO["hit"]: dict(pos=(.022, -.070, -.075), hips=(7, -8, 0), spine=(11, -10, 1), chest=(17, -16, 4), neck=(8, -4, 0), head=(3, 0, 0), ar=(-.090, -.500, 1.140), xr=(.12, -.82, .56), er=(-.45, .25, -.86), sr=(6,), swl=(-10, 34, 14, 12), shl=(2,), fl=(.15, .045, 0, 0, 0, 13), fr=(-.03, .02, 0, 20, 0, 14), **e(.75, .10, -.60)),
        LARGO["through"]: dict(pos=(.032, -.075, -.095), hips=(10, -16, 0), spine=(17, -22, 3), chest=(26, -34, 7), neck=(12, -10, 2), head=(6, 0, 0), ar=(.190, -.350, .880), xr=(.90, -.42, .02), er=(-.62, .20, -.75), sr=(2,), swl=(-22, 30, 18, 8), shl=(1,), fr=(-.03, .02, 0, 26, 0, 14), **e(.85, .20, -.30)),
        36: dict(pos=(.026, -.055, -.075), hips=(8, -13, 0), spine=(14, -17, 3), chest=(21, -26, 6), ar=(.165, -.340, .865), xr=(.86, -.50, -.04), swl=(-16, 26, 14, 8), fl=(.12, .045, 0, 0, 0, 13), **e(.85, .20, -.30)),
        44: dict(swl=(-4, 8, 4, 12), **(dict(two=(0,)) if two else {})),
    }, away=6, back=10, two=two)


# -- thrown ------------------------------------------------------------------------------------------
LANZA = {"frames": 42, "back": 14, "let go": 21, "through": 26}


def lanza(t):
    """The slipper, as only a mother throws it: back behind the ear, over the shoulder, and gone."""
    return strike(t * LANZA["frames"], LANZA["frames"], {
        LANZA["back"]: dict(pos=(-.040, .070, -.035), hips=(-5, 14, 0), spine=(-8, 22, -4), chest=(-12, 32, -8), neck=(2, 10, 0), head=(4, 2, 3), ar=(-.360, .200, 1.560), xr=(-.10, .75, .65), er=(-.82, -.25, -.40), sr=(12,), swl=(52, 26, 0, 6), shl=(5,), fl=(.13, .045, 0, 10, 0, 13)),
        LANZA["let go"]: dict(pos=(.014, -.070, -.030), hips=(6, -8, 0), spine=(10, -11, 3), chest=(15, -18, 7), neck=(4, -6, 0), head=(0, 0, 0), ar=(-.150, -.440, 1.580), xr=(.06, .12, .99), er=(-.60, -.10, -.75), sr=(11,), swl=(4, 44, 12, 14), shl=(1,), fl=(.15, .045, 0, 0, 0, 13), fr=(-.03, .02, 0, 24, 0, 10)),
        LANZA["through"]: dict(pos=(.020, -.080, -.065), hips=(10, -14, 0), spine=(18, -20, 3), chest=(27, -30, 7), neck=(6, -8, 0), head=(-4, 0, 0), ar=(.030, -.470, .980), xr=(.40, -.90, .05), er=(-.60, .35, -.70), sr=(3,), swl=(-18, 40, 18, 8), shl=(0,), fr=(-.03, .02, 0, 28, 0, 10)),
        33: dict(pos=(.010, -.035, -.035), ar=(-.030, -.370, .900), xr=(.25, -.96, -.10), er=(-.60, .45, -.65), swl=(-6, 20, 8, 12), fl=(.10, .045, 0, 0, 0, 13)),
    }, away=8, back=8)


# -- finished ------------------------------------------------------------------------------------------
REMATA = {"frames": 72, "up": 20, "hit": 32, "rest": 44}


def remata(t, two=False):
    """Up over his head, down with the weight of his back and bent knees; he stays a moment, and straightens up slowly."""
    e = lambda *q: dict(el=q, two=(1,)) if two else {}
    down = dict(pos=(.005, .095, -.205), hips=(27, -3, 0), spine=(40, -4, 0), chest=(53, -6, 2), neck=(44, -2, 0), head=(38, 0, 0), ar=(-.050, -.480, .560), xr=(.02, -.86, -.50), er=(-.45, .85, .10), sr=(2,), swl=(26, 26, 14, 14), shl=(0,), fl=(.17, .055, 0, 0, 0, 15), fr=(-.03, .035, 0, 10, 0, 14), **e(.88, .10, -.40))
    return strike(t * REMATA["frames"], REMATA["frames"], {
        REMATA["up"]: dict(pos=(-.010, .020, -.010), hips=(-4, 4, 0), spine=(-7, 6, 0), chest=(-11, 9, -2), neck=(8, 4, 0), head=(20, 0, 0), ar=(-.120, -.110, 1.790), xr=(-.06, .72, .69), er=(-.72, -.66, -.10), sr=(17,), swl=(22, 36, 8, 24), shl=(4,), fl=(.17, .055, 0, 0, 0, 15), fr=(-.03, .035, 0, 0, 0, 14), **e(.80, -.50, .10)),
        26: dict(ar=(-.080, -.430, 1.420), xr=(-.02, -.10, .99), er=(-.70, .10, -.60)),
        REMATA["hit"]: down,
        37: dict(down, ar=(-.050, -.470, .595), xr=(.02, -.88, -.47)),
        REMATA["rest"]: dict(down, pos=(.004, .085, -.185), chest=(49, -6, 2), ar=(-.055, -.465, .590), xr=(.02, -.87, -.48)),
        58: dict(pos=(.002, .030, -.065), hips=(9, -1, 0), spine=(15, -1, 0), chest=(20, -2, 0), neck=(24, 0, 0), head=(26, 0, 0), swl=(8, 8, 4, 12), **(dict(two=(0,)) if two else {})),
    }, away=6, back=10, two=two)


CLIPS = {"golpe_corto": (CORTO["frames"], golpe_corto), "golpe_largo": (LARGO["frames"], golpe_largo), "golpe_largo_dos": (LARGO["frames"], lambda t: golpe_largo(t, True)),
         "lanza": (LANZA["frames"], lanza), "remata": (REMATA["frames"], remata), "remata_dos": (REMATA["frames"], lambda t: remata(t, True))}

HITS = {"golpe_corto": CORTO["hit"], "golpe_largo": LARGO["hit"], "golpe_largo_dos": LARGO["hit"], "lanza": LANZA["let go"], "remata": REMATA["hit"], "remata_dos": REMATA["hit"]}
GO = {"lanza": LANZA["let go"]}


# -- the weapons in his fist ---------------------------------------------------------------------------
# In the space of each model, Z up: where the fist closes, where the far end is and which side has to land.
WEAPONS = {
    "sarten": ("colombianos.glb", (.1628, 0, .0575), (-1, 0, -.045), (0, 0, -1)),
    "cuchillo": ("objetos.glb", (.105, .002, .0085), (-1, 0, 0), (0, -1, 0)),
    "machete": ("objetos.glb", (.225, .0045, .012), (-1, 0, 0), (0, -1, 0)),
    "palo_escoba": ("colombianos.glb", (.300, 0, .0145), (-1, 0, 0), (0, -1, 0)),
    "chancla": ("tienda_parodias.glb", (-.004, 0, .009), (-1, 0, 0), (0, 0, -1)),
}
REACH = {"sarten": .29, "cuchillo": .20, "machete": .42, "palo_escoba": .75, "chancla": .15}     # from the fist to what lands


def socket(side="r"):
    """What a hand holds, as a place on the resting figure: +X towards the end that strikes, +Z away from what
    has to land, which is up when it points ahead. The empties <name>_grip_r of armas.glb are built alike."""
    d, n, _ = rest_of(side)
    middle, axis = handle(side)
    up = -(d - axis * d.dot(axis)).normalized()
    return Matrix.Translation(middle) @ Matrix((axis, up.cross(axis), up)).transposed().to_4x4()


def grip(name):
    """The same place in the space of a weapon."""
    _, at, ahead, lands = WEAPONS[name]
    ahead = V(ahead).normalized()
    up = -V(lands)
    up = (up - ahead * up.dot(ahead)).normalized()
    return Matrix.Translation(V(at)) @ Matrix((ahead, up.cross(ahead), up)).transposed().to_4x4()


def in_hand(name):
    """From the space of a weapon to that of the resting figure, in the right hand."""
    return socket() @ grip(name).inverted()


def notes():
    """What the game reads in clip.userData, in seconds."""
    t = lambda frame: round(frame / padre.FPS, 4)
    return {name: {"seconds": t(frames), "loop": False, ("release" if name in GO else "contact"): t(HITS[name])} for name, (frames, _) in CLIPS.items()}
