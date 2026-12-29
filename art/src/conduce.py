"""How the father rides: more clips for padre.py, at 60 fps, made to the nodes of the motorbikes.

Everything is worked out on the ground, with the motorbike's origin at zero and its front at -Y, and with
the lean that `lean` gives it. The clips that the game hangs from the motorbike itself (`space` is "moto") are
turned back by that lean at the end. moto_giro is not played: its moments are the angles of the handlebar.
"""
import math

from mathutils import Matrix, Vector

import padre
from gestos import IDLE, eased
from golpes import Fighter
from lucha import ARMS, FEET, SKIN, track
from padre import ANKLE, SIDES, Y, Z, joint, rot, smooth, swell, wave

V = Vector
PARKED, STEER = 9.5, 30                     # degrees: on its stand, and how far the handlebar turns to each side
# From motos.py and moto_ns.py: the headstock, the rubber of the left grip from its inner to its outer end, the peg and the seat.
BIKES = {
    "moto": dict(head=(0, -.320, .840), rake=26, grip=((.250, -.165, 1.055), (.365, -.120, 1.045)), peg=(.205, .060, .288), seat=(0, .200, .800),
                 stand=(.500, .235), aside=.245, sit=(0, .222, .902), ankle=(.212, .104, .393), tank=(.060, -.060, .958), clamp=(-.140, -.214, 1.032), trunk=0),
    "moto_ns": dict(head=(0, -.383, .840), rake=25, grip=((.263, -.280, 1.026), (.382, -.228, 1.018)), peg=(.212, .185, .350), seat=(0, .215, .812),
                    stand=(.515, .200), aside=.270, sit=(0, .232, .915), ankle=(.219, .229, .455), tank=(.070, -.110, 1.018), clamp=(-.182, -.318, 1.034), trunk=9),
}
leaning = lambda degrees: rot(Y, degrees)


def grip(bike, side, steer=0.0):
    """Middle of a grip, and where the thumb of the hand on it looks along it."""
    b, s = BIKES[bike], SIDES[side]
    a, z = (V((p[0] * s, *p[1:])) for p in b["grip"])
    turn, head = Matrix.Rotation(math.radians(steer), 3, rot(padre.X, -b["rake"]) @ Z), V(b["head"])
    return head + turn @ ((a + z) / 2 - head), turn @ (a - z).normalized()


class Rider(Fighter):
    """The idle pose, moved to where he sits or stands."""

    def seat(self, hips, c):
        self.hips = V(hips)
        for name in ("hips", "spine", "chest", "neck", "head"):
            lean, twist, tip = c.get(name, (0, 0, 0))
            self.turn[name] = rot(padre.X, lean) @ rot(Z, -twist) @ rot(Y, tip) @ self.rest.turn[name]
        self.turn["pack"] = self.turn["chest"] @ rot(padre.X, -.5)

    def stand(self, side, x, y, up=0.0, heel=0.0, toes=0.0, yaw=8, pole=None, air=0.0, droop=25, rises=True):
        """A foot on the ground with its ankle over (x, y), or `up` above it. The heel rises as far as the leg needs.
        In the `air` the foot hangs from the shin."""
        s = SIDES[side]
        flat = rot(Z, yaw * s * .5)
        limit = (joint(f"shin.{side}") - joint(f"thigh.{side}")).length + (joint(f"foot.{side}") - joint(f"shin.{side}")).length
        hip = self.place(f"thigh.{side}")
        while True:
            shift, height = padre.roll(heel)
            ankle = V((x, y, height + up)) + flat @ V((0, -shift, 0))
            if (ankle - hip).length < limit * .998 or heel > 48 or air > .5 or not rises:
                break
            heel += .25
        pole = rot(Z, yaw * s) @ V((0, -1, 0)) if pole is None else V(pole)
        foot, bent = flat @ rot(padre.X, heel), flat @ rot(padre.X, toes)
        self.limb(side, ankle, pole, foot, bent)
        if air:
            hung = (self.turn[f"shin.{side}"] @ rot(padre.X, droop)).to_quaternion()
            for name, turn in (("foot", foot), ("toes", bent)):
                self.turn[f"{name}.{side}"] = turn.to_quaternion().slerp(hung, air).to_matrix()

    def peg(self, bike, side, lean=0.0, pole=(.34, -1, .25), share=1.0):
        """A foot on its peg; with a share below one, on its way there from wherever it is."""
        s, turn = SIDES[side], leaning(lean)
        bones = [f"{n}.{side}" for n in ("thigh", "shin", "foot", "toes")]
        old = {n: self.turn[n] for n in bones} if share < 1 else None
        ankle = turn @ V((BIKES[bike]["ankle"][0] * s, *BIKES[bike]["ankle"][1:]))
        foot = turn @ rot(Z, 9 * s) @ rot(padre.X, 4)
        if old:
            now = self.place(f"foot.{side}")
            ankle = now.lerp(ankle, share)
            foot = old[f"foot.{side}"].to_quaternion().slerp(foot.to_quaternion(), share).to_matrix()
            pole = (rot(Z, 8 * s) @ V((0, -1, 0))).lerp(turn @ V((pole[0] * s, *pole[1:])), share)
        else:
            pole = turn @ V((pole[0] * s, *pole[1:]))
        self.limb(side, ankle, pole, foot, foot)

    def bar(self, bike, side, lean=0.0, steer=0.0, elbow=(.62, .35, -.70), shrug=2.0):
        """A closed hand on its grip."""
        spot, axis = grip(bike, side, steer)
        turn = leaning(lean)
        self.wield(side, turn @ spot, turn @ axis, V((elbow[0] * SIDES[side], *elbow[1:])), shrug=shrug, share=.55)

    def back(self, lean):
        """The same pose, seen from the motorbike that leans so far."""
        turn = leaning(-lean)
        self.hips = turn @ self.hips
        self.turn = {name: turn @ m for name, m in self.turn.items()}
        return self


def share_of(pose, make, share, side):
    """The arm some way over from where it is to where `make` puts it."""
    if share <= 0:
        return
    bones = [n for n in ARMS if n.endswith(side)]
    old = {n: pose.turn[n].to_quaternion() for n in bones}
    make()
    if share < 1:
        for n in bones:
            pose.turn[n] = old[n].slerp(pose.turn[n].to_quaternion(), share).to_matrix()


# -- on the motorbike -----------------------------------------------------------------------------
QUIETA = {"frames": 240, "lean": 3.5}
MANEJA = {"frames": 120}
GIRO = {"frames": 60}
GROUND = (.352, .180)                       # his left foot beside the motorbike that stands: ankle
SITS = dict(hips=(6, 0, 0), spine=(6, 0, 0), chest=(8, 0, 0), neck=(4, 0, 0), head=(-1, 0, 0))


def sits(bike, more=None):
    """The turns of his trunk in the saddle; the sporty one bends him further."""
    far = BIKES[bike]["trunk"]
    return {name: V(v) + V((far * {"hips": .8, "spine": 1.1, "chest": 1.3, "neck": .9, "head": .2}[name], 0, 0)) + V((more or {}).get(name, (0, 0, 0))) for name, v in SITS.items()}


def quieta(bike, t, lean=None, back=True):
    """The left foot on the ground, the motorbike leaning on that leg."""
    lean = QUIETA["lean"] if lean is None else lean
    breath, slow = swell(t * 2), wave(t)
    pose = Rider()
    pose.seat(leaning(lean) @ (V(BIKES[bike]["sit"]) + V((.004 * slow, .006, 0))),
              sits(bike, dict(hips=(-2, 0, 1), spine=(-3, 0, 0), chest=(-3 + 1.1 * breath, 0, -1), neck=(-3, 3 * slow, 0), head=(-2 + breath, 10 * slow + 2, 0))))
    pose.stand("l", *GROUND, yaw=16, pole=(.30, -1, 0))
    pose.peg(bike, "r", lean)
    for side in SIDES:
        pose.bar(bike, side, lean, shrug=2 + 1.2 * breath)
    return pose.back(lean) if back else pose


def maneja(bike, t):
    """Both feet up, elbows loose: he gives a little with the road."""
    pose = Rider()
    shake, slow = wave(t * 3), wave(t)
    pose.seat(V(BIKES[bike]["sit"]) + V((.003 * slow, .002 * wave(t * 2), .003 * shake)),
              sits(bike, dict(spine=(.4 * shake, 0, .8 * slow), chest=(.8 * wave(t * 3 + .15), .6 * slow, 1.0 * slow), neck=(0, 0, .6 * slow), head=(.6 * wave(t * 3 + .3), 2.0 * wave(t + .1), 0))))
    for side in SIDES:
        pose.peg(bike, side)
        pose.bar(bike, side)
    return pose


def giro(bike, t):
    """From the handlebar fully to the right to fully to the left; the shoulders go with it and he looks into the bend."""
    k = 2 * t - 1
    pose = Rider()
    pose.seat(V(BIKES[bike]["sit"]) + V((.012 * k, 0, -.002 * abs(k))),
              sits(bike, dict(hips=(0, -3 * k, 2 * k), spine=(1.5 * abs(k), -8 * k, 4 * k), chest=(3 * abs(k), -16 * k, 5 * k), neck=(0, -20 * k, 2 * k), head=(0, -27 * k, -2 * k))))
    for side in SIDES:
        pose.peg(bike, side)
        pose.bar(bike, side, 0, STEER * k)
    return pose


# -- on and off -----------------------------------------------------------------------------------
SUBE = {"frames": 156, "lean": [(0, PARKED), (84, PARKED), (104, -1.0), (118, -1.0), (134, QUIETA["lean"])], "kickstand": [(108, 0), (116, 80)],
        "holds": {"l": (12, 31), "r": (68, 88)}, "tank": (15, 36)}


def at(f, rows):
    """Straight lines between, as the game reads them."""
    if f <= rows[0][0]:
        return rows[0][1]
    for (f0, v0), (f1, v1) in zip(rows, rows[1:]):
        if f <= f1:
            return v0 + (v1 - v0) * (f - f0) / (f1 - f0)
    return rows[-1][1]


def sube(bike, t, frames=SUBE["frames"]):
    """One hand on the bar and one on the tank, the right leg over the saddle, up, the stand away, and the left foot down."""
    f, b = t * frames, BIKES[bike]
    lean = at(f, SUBE["lean"])
    x0, y0 = b["stand"]
    il, ir = ((joint(f"foot.{s}").x + FEET[s][1] * SIDES[s], joint(f"foot.{s}").y - FEET[s][0]) for s in "lr")
    pose = Rider()
    seated = sits(bike)
    end = sits(bike, dict(hips=(-2, 0, 1), spine=(-3, 0, 0), chest=(-3, 0, -1), neck=(-3, 0, 0), head=(-2, 2, 0)))
    none = (0, 0, 0)
    tip = lambda name, *more: tuple(V(seated[name]) + V(more))
    w = b["aside"]
    c = track(f, {
        0: dict(off=(w, 0, 0), hips=none, spine=none, chest=none, neck=none, head=none, left=(x0 + w + il[0], y0 + il[1], 0, 0, 13), right=(x0 + w + ir[0], y0 + ir[1], 0, 0, 10), rp=(-.17, -.98, 0), air=(0,)),
        4: dict(right=(x0 + w + ir[0], y0 + ir[1], 0, 6, 10)),
        8: dict(off=(w - .030, -.002, -.010), hips=(1, 2, -3), spine=(3, 4, -2), chest=(5, 7, -2), neck=(9, 9, 0), head=(14, 11, 0)),
        10: dict(right=(x0 + w * .45 + ir[0], y0 + ir[1], .040, 10, 10)),
        16: dict(off=(w * .55, .000, -.014), hips=(5, 2, -1), spine=(8, 4, -1), chest=(12, 7, -2), neck=(14, 8, 0), head=(18, 9, 0), left=(x0 + w + il[0], y0 + il[1], 0, 6, 13), right=(x0 + ir[0], y0 + ir[1] + .01, 0, 0, 10)),
        23: dict(left=(x0 + .150, y0 - .060, .040, 14, 10)),
        30: dict(off=(-.002, .000, -.016), hips=(9, 2, 3), spine=(12, 5, 0), chest=(17, 8, -2), neck=(18, 6, 0), head=(20, 4, 0), left=(x0 + .035, y0 - .050, 0, 0, 10), right=(x0 + ir[0], y0 + ir[1] + .01, 0, 14, 10), rp=(-.25, -.97, 0), air=(0,)),
        42: dict(off=(.012, -.020, .000), hips=(20, 4, 12), spine=(22, 5, 7), chest=(26, 6, 3), neck=(18, 4, 0), head=(14, 2, 0), left=(x0 + .035, y0 - .050, 0, 2, 10), right=(x0 - .110, y0 + .360, .330, 40, 0), rp=(-.55, -.80, -.25), air=(.8,)),
        53: dict(off=(-.040, -.030, .020), hips=(28, 6, 27), spine=(28, 6, 17), chest=(30, 5, 8), neck=(19, 3, 2), head=(12, 0, 0), left=(x0 + .035, y0 - .050, 0, 8, 10), right=(x0 - .240, y0 + .545, .835, 60, -20), rp=(-.85, -.50, .10), air=(1,)),
        61: dict(off=(-.130, -.020, .030), hips=(25, 4, 24), spine=(26, 4, 15), chest=(28, 3, 8), neck=(18, 1, 2), head=(11, -1, 0), left=(x0 + .035, y0 - .050, 0, 14, 10), right=(x0 - .590, y0 + .440, .860, 60, -20), rp=(-.80, -.60, .25), air=(1,)),
        71: dict(off=(-.260, -.015, .022), hips=(16, 1, 12), spine=(18, 1, 8), chest=(22, 0, 5), neck=(14, -1, 1), head=(9, -2, 0), left=(x0 + .035, y0 - .050, 0, 16, 10), right=(x0 - .800, y0 + .190, .420, 40, 0), rp=(-.50, -1, .30), air=(.8,)),
        84: dict(hips=tip("hips", 2, 0, 6), spine=tip("spine", 1, 0, 4), chest=tip("chest", 2, 0, 3), neck=tip("neck", 3, 0, 1), head=tip("head", 5, 0, 0), left=(x0 + .030, y0 - .050, 0, 6, 12), right=(-.270, .160, .012, 14, 8), rp=(-.30, -1, 0), air=(0,)),
        92: dict(left=(.440, .150, .035, 12, 14), right=(-.300, .165, 0, 0, 10)),
        101: dict(hips=tip("hips", -1, 0, -1), spine=tip("spine", -2, 0, 0), chest=tip("chest", -1, 0, 0), neck=tip("neck", 6, -4, 0), head=tip("head", 13, -8, 0), left=(.350, .110, 0, 0, 14)),
        107: dict(left=(.262, .035, .060, 14, 4)),
        116: dict(neck=tip("neck", 6, -5, 0), head=tip("head", 12, -9, 0), left=(.262, .300, .130, 34, 4)),
        126: dict(left=(*GROUND, 0, 0, 16), right=(-.300, .165, 0, 0, 10)),
        frames: dict(hips=end["hips"], spine=end["spine"], chest=end["chest"], neck=end["neck"], head=end["head"]),
    })
    # The hips: free on the way over, then in the saddle, wherever that leans.
    free = IDLE.hips + V((x0, y0, 0)) + c["off"]
    into = smooth(64, 84, f)
    saddle = leaning(lean) @ (V(b["sit"]) + V((0, .006, 0)))
    pose.seat(free.lerp(saddle, into) + V((0, 0, .035 * math.sin(math.pi * into) if 0 < into < 1 else 0)), c)
    x, y, up, heel, yaw = c["left"]
    pose.stand("l", x, y, up, heel, yaw=yaw, pole=None if f < 84 else (.2126 + .0874 * smooth(84, 112, f), -1, 0))
    x, y, up, heel, yaw = c["right"]
    pose.stand("r", x, y, up, heel, yaw=yaw, pole=None if f == 0 else c["rp"], air=c["air"])
    on = smooth(130, 150, f)
    if on > 0:
        pose.peg(bike, "r", lean, share=on)
    # The hands.
    pose.free("r", swing=16 * smooth(4, 18, f) * (1 - smooth(32, 52, f)), bend=26 * smooth(4, 18, f) * (1 - smooth(32, 52, f)))
    pose.free("l")
    a, z = SUBE["tank"]
    share_of(pose, lambda: pose.lay("r", leaning(lean) @ V(b["tank"]), (-.70, .45, -.40), leaning(lean) @ V((.10, .10, -1)), (-.15, -1, -.25), .55, SKIN, 2), smooth(a, z, f) if f < 88 else 0, "r")
    for side, (a, z) in SUBE["holds"].items():
        share_of(pose, lambda: pose.bar(bike, side, lean), smooth(a, z, f), side)
    return pose


def baja(bike, t):
    """The same way back, a little quicker to begin with."""
    return sube(bike, 1 - t)


# -- pushing it -----------------------------------------------------------------------------------
EMPUJA = {"frames": 66, "speed": .9, "lean": 4.0, "at": {"moto": (.475, .030), "moto_ns": (.530, -.050)}}


def empuja(bike, t):
    """He walks on its left with both hands on the bar and his weight against it."""
    period, speed, lean = EMPUJA["frames"] / padre.FPS, EMPUJA["speed"], EMPUJA["lean"]
    x0, y0 = EMPUJA["at"][bike]
    pose = Rider()
    beat = math.cos(math.tau * (t - .08))
    sway = math.sin(math.tau * (t - .02))
    pose.seat((x0 + .012 * sway, y0, .888 - .010 * math.cos(2 * math.tau * (t - .10))),
              dict(hips=(12, 4 * beat - 4, 3 - 2 * sway), spine=(17, -8 + 1 * beat, -6 - sway), chest=(22 + 1.2 * math.cos(2 * math.tau * t), -14 - 2 * beat, -13), neck=(12, -5, -7), head=(5, -2, -3)))
    for side, phase in (("r", t), ("l", t + .5)):
        ahead, up, heel, toes = padre.step(phase % 1, speed, period, .62, .330, .045, 9, 40, 0)
        foot = joint(f"foot.{side}")
        s = SIDES[side]
        shift, height = padre.roll(heel)
        flat = rot(Z, 4 * s)
        ankle = V((x0 + foot.x + .004 * s, y0 + .02 + foot.y - ahead, height + up)) + flat @ V((0, -shift, 0))
        self_pole = rot(Z, 8 * s) @ V((0, -1, 0))
        pose.limb(side, ankle, self_pole, flat @ rot(padre.X, heel), flat @ rot(padre.X, toes))
    pose.bar(bike, "l", lean, elbow=(.75, .45, -.50), shrug=3)
    # The right grip is too far from there for a fist: the hand lies over the bar beside the clocks and pushes.
    pose.lay("r", leaning(lean) @ V(BIKES[bike]["clamp"]), (-.45, .45, -.75), (-.10, -.62, -.78), (-.55, -.80, .10), .5, SKIN + .008, 4)
    return pose


# -- in the car -----------------------------------------------------------------------------------
# Of the taxi, on the ground in its middle. In the other cars the game moves his node until the steering wheel is where it is here.
WHEEL, COLUMN, RING = V((.345, -.505, .965)), V((0, .883, .469)), .170
SEATED = V((.345, -.128, .635))             # deep in the seat: the roof is low
HINGE, OPENS = V((.775, -.742, 0)), 55      # of the driver's door, and how far it goes
TURNS = 100                                 # degrees of the steering wheel to each side
CABIN = .425                                # height of its floor
LOW = dict(hips=(-36, 0, 0), spine=(-30, 0, 0), chest=(-14, 0, 0), neck=(6, 0, 0), head=(3, 0, 0))
PEDALS = {"r": (.262, -.715, CABIN + .015, -14, 0, 6), "l": (.452, -.690, CABIN, 0, 0, 10)}


def ring(side, turned=0.0):
    """A place on the steering wheel, and where the thumb looks along it. Beyond half a quarter turn the hands let it slide."""
    away = 47 * math.tanh(turned / 47)
    a = math.radians((22 if side == "l" else 158) - away)
    left, up = V((1, 0, 0)), COLUMN.cross(V((1, 0, 0)))
    up = up if up.z > 0 else -up
    along = (up * math.cos(a) - left * math.sin(a)) * SIDES[side]
    return WHEEL + (left * math.cos(a) + up * math.sin(a)) * RING, along


class Driver(Rider):
    def wheel(self, side, turned=0.0, elbow=(.62, .20, -.75), shrug=2.0):
        spot, along = ring(side, turned)
        self.wield(side, spot, along, V((elbow[0] * SIDES[side], *elbow[1:])), shrug=shrug, share=.55)

    def foot(self, side, row, pole=(.10, -.75, 1), air=0.0):
        x, y, up, heel, toes, yaw = row
        self.stand(side, x, y, up, heel, toes, yaw, V((pole[0] * SIDES[side], *pole[1:])), air, 15)


def low(more=None):
    return {name: V(v) + V((more or {}).get(name, (0, 0, 0))) for name, v in LOW.items()}


def carro_maneja(t):
    shake, slow = wave(t * 3), wave(t)
    pose = Driver()
    pose.seat(SEATED + V((.002 * slow, 0, .002 * shake)), low(dict(chest=(.5 * wave(t * 3 + .15), .4 * slow, .6 * slow), head=(.5 * wave(t * 3 + .3), 2.5 * wave(t + .1), .3 * slow))))
    for side in SIDES:
        pose.foot(side, PEDALS[side])
        pose.wheel(side)
    return pose


def carro_giro(t):
    k = 2 * t - 1
    pose = Driver()
    pose.seat(SEATED + V((.006 * k, 0, 0)), low(dict(spine=(0, -2 * k, 1.5 * k), chest=(1.5 * abs(k), -6 * k, 3 * k), neck=(0, -13 * k, 1 * k), head=(0, -24 * k, -1 * k))))
    for side in SIDES:
        pose.foot(side, PEDALS[side])
        pose.wheel(side, TURNS * k)
    return pose


ENTRA = {"frames": 172, "stand": (1.130, .250), "door": [(0, 0), (16, 0), (38, 1), (86, 1), (108, .62), (118, .62), (138, 0)],
         "handle": (1, 15, 27, 42), "pull": (98, 116, 138, 158), "wheel": (68, 90)}


def on_door(share, along, out, z):
    """A place on the driver's door: from its hinge backwards, out of its skin, and up; and the way to the hinge."""
    turn = rot(Z, -OPENS * share)
    return HINGE + turn @ V((out, along, z)), turn @ V((0, -1, 0)), turn @ V((1, 0, 0))


def carro_sube(t):
    """He turns to the door and opens it with the left hand, the right leg in, down and under the roof, the left leg after it, and the door shut."""
    f, end = t * ENTRA["frames"], ENTRA["frames"]
    x0, y0 = ENTRA["stand"]
    door = at(f, ENTRA["door"])
    il, ir = ((x0 + joint(f"foot.{s}").x + FEET[s][1] * SIDES[s], y0 + joint(f"foot.{s}").y - FEET[s][0]) for s in "lr")
    none, l = (0, 0, 0), low()
    tip = lambda name, *more: tuple(l[name] + V(more or none))
    stand = IDLE.hips + V((x0, y0, 0))
    c = track(f, {
        0: dict(pos=tuple(stand), hips=none, spine=none, chest=none, neck=none, head=none, left=(*il, 0, 0, 0, 13), right=(*ir, 0, 0, 0, 10), lp=(.10, -1, .0), rp=(.10, -1, .0), la=(0,), ra=(0,)),
        15: dict(pos=(x0 - .050, y0 - .020, .885), hips=(5, 24, -4), spine=(10, 36, -4), chest=(17, 48, -5), neck=(17, 46, -2), head=(19, 42, 0), left=(*il, 0, 7, 0, 13)),
        27: dict(pos=(x0 - .030, y0 - .010, .900), hips=(3, 11, -1), spine=(6, 16, 0), chest=(10, 22, 0), neck=(12, 20, 0), head=(14, 18, 0), left=(*il, 0, 3, 0, 13), right=(*ir, 0, 0, 0, 10)),
        36: dict(left=(x0 + .030, y0 - .150, .060, 16, 0, 10), right=(*ir, 0, 6, 0, 10)),
        44: dict(pos=(x0 - .100, y0 - .130, .905), hips=(4, 2, 0), spine=(8, 3, -4), chest=(14, 3, -7), neck=(18, 4, -5), head=(18, 4, -4), left=(x0 - .070, y0 - .300, 0, 0, 0, 8), right=(ir[0], ir[1] - .030, .015, 24, 0, 6), la=(0,), ra=(.2,)),
        56: dict(pos=(x0 - .225, y0 - .265, .865), hips=(9, 2, 1), spine=(23, 3, 3), chest=(37, 3, 5), neck=(38, 2, 5), head=(34, 2, 3), right=(x0 - .240, -.300, .470, 22, 0, 4), rp=(.25, -1, .5), ra=(.7,)),
        66: dict(pos=(.690, -.100, .705), hips=(5, 1, 5), spine=(26, 2, 9), chest=(47, 2, 12), neck=(53, 1, 11), head=(49, 0, 8), left=(x0 - .070, y0 - .300, 0, 10, 0, 8), right=(.345, -.640, CABIN + .040, 0, 0, 4), rp=(.15, -.75, 1), ra=(.1,)),
        76: dict(pos=(.470, -.125, .625), hips=tip("hips", 26, 0, 1), spine=tip("spine", 48, 0, 0), chest=tip("chest", 63, 0, -1), neck=tip("neck", 50, 0, -1), head=tip("head", 44, 0, -1)),
        84: dict(pos=tuple(SEATED + V((.030, -.010, -.004))), hips=tip("hips", 17, 0, -2), spine=tip("spine", 28, 0, -5), chest=tip("chest", 37, -2, -6), neck=tip("neck", 28, -4, -5), head=tip("head", 24, -5, -3), left=(x0 - .080, y0 - .310, 0, 22, 0, 8), right=(.280, -.690, CABIN + .012, 0, 0, 5), ra=(0,), lp=(.30, -1, .4)),
        96: dict(left=(.900, -.330, .470, 24, 0, 6), lp=(.35, -.80, .8), la=(.6,)),
        108: dict(pos=tuple(SEATED + V((.018, -.004, -.016))), hips=tip("hips", 6, 0, 2), spine=tip("spine", 14, -4, 6), chest=tip("chest", 23, -12, 13), neck=tip("neck", 20, -18, 9), head=tip("head", 16, -24, 5), left=(.560, -.620, CABIN + .110, 6, 0, 8), lp=(.12, -.75, 1), la=(.2,)),
        118: dict(chest=tip("chest", 25, -14, 17), spine=tip("spine", 15, -5, 8), neck=tip("neck", 20, -18, 10), head=tip("head", 16, -24, 5), left=PEDALS["l"], la=(0,)),
        138: dict(pos=tuple(SEATED), hips=tip("hips", 1, 0, 0), spine=tip("spine", 3, -1, 1), chest=tip("chest", 4, -3, 2), neck=tip("neck", 3, -8, 2), head=tip("head", 4, -10, 1), right=PEDALS["r"]),
        end: dict(pos=tuple(SEATED), hips=tip("hips"), spine=tip("spine"), chest=tip("chest"), neck=tip("neck"), head=tip("head"), left=PEDALS["l"], right=PEDALS["r"], lp=(.10, -.75, 1), rp=(.10, -.75, 1), la=(0,), ra=(0,)),
    })
    pose = Driver()
    pose.seat(c["pos"], c)
    if f == 0:
        pose.stand("l", *il, yaw=13)
        pose.stand("r", *ir, yaw=10)
    else:
        pose.foot("l", c["left"], c["lp"], c["la"])
        pose.foot("r", c["right"], c["rp"], c["ra"])
    pose.free("r", swing=14 * smooth(27, 44, f), bend=22 * smooth(27, 44, f))
    pose.free("l", swing=16 * smooth(34, 60, f), bend=30 * smooth(34, 60, f), away=10 * smooth(34, 60, f))
    a, z, y, n = ENTRA["handle"]
    if f < n:
        spot, ahead, out = on_door(min(door, .60), .665, .030, .862)
        share_of(pose, lambda: pose.lay("l", spot, (.60, .35, -.70), -out + V((0, 0, .15)), ahead * .8 - out * .5, .35, SKIN, 3), smooth(a, z, f) * (1 - smooth(y, n, f)), "l")
    share_of(pose, lambda: pose.wheel("r"), smooth(*ENTRA["wheel"], f), "r")
    a, z, y, n = ENTRA["pull"]
    if f > y:
        share_of(pose, lambda: pose.wheel("l"), 1, "l")
    if a < f < n:
        spot, ahead, out = on_door(door, .520, -.075, .800)
        share_of(pose, lambda: pose.wield("l", spot, ahead, (.55, .55, -.65), 4), smooth(a, z, f) * (1 - smooth(y, n, f)), "l")
    return pose


def carro_baja(t):
    return carro_sube(1 - t)


CARS = {"carro_sube": (ENTRA["frames"], carro_sube), "carro_maneja": (120, carro_maneja), "carro_giro": (60, carro_giro), "carro_baja": (ENTRA["frames"], carro_baja)}


# -- in the bus ------------------------------------------------------------------------------------
# Measured on bus_azul. The game lines up the door before the cut and the steering wheel after it.
BUS_WHEEL, BUS_COLUMN, BUS_RING = V((.690, -3.940, 1.360)), rot(padre.X, -34) @ Z, .210
BUS_DOOR = V((-1.250, -3.690, 0))           # on the street, below the middle of the front door
BUS_SEATED = V((.690, -3.510, 1.425))
SILL, MIDDLE, DECK = .30, .57, .84          # the two steps and the floor; they are .32 and .30 deep
POST = .550, .640                           # the yellow post beside the door: to his right as he goes in, and how deep
UPRIGHT = dict(hips=(5, 0, 0), spine=(13, 0, 0), chest=(20, 0, 0), neck=(6, 0, 0), head=(3, 0, 0))
BUS_PEDALS = {"r": (.470, -3.930, DECK, 0, 0, 14), "l": (.910, -3.915, DECK, 0, 0, 16)}


def bus_ring(side, turned=0.0):
    """As in the car, but the wheel lies almost flat."""
    away = 36 * math.tanh(turned / 36)
    a = math.radians((28 if side == "l" else 152) - away)
    left = V((1, 0, 0))
    far = BUS_COLUMN.cross(left)
    far = far if far.y < 0 else -far
    along = (far * math.cos(a) - left * math.sin(a)) * SIDES[side]
    return BUS_WHEEL + (left * math.cos(a) + far * math.sin(a)) * BUS_RING, along


# In first person only hands and forearms are seen. A lower body brings the elbows down, so that the sleeves end out of sight.
BUS_NEAR = dict(elbow=(.70, .50, -.50), sunk=(0, 0, -.250))


class BusDriver(Driver):
    def wheel(self, side, turned=0.0, elbow=(.70, .30, -.65), shrug=2.0):
        spot, along = bus_ring(side, turned)
        self.wield(side, spot, along, V((elbow[0] * SIDES[side], *elbow[1:])), shrug=shrug, share=.55)

    def foot(self, side, row, pole=(.10, -.75, 1), air=0.0):
        """On stairs only the foot that stays behind on its step raises its heel; one that is lifted keeps its own angle."""
        x, y, up, heel, toes, yaw = row
        limit = (joint(f"shin.{side}") - joint(f"thigh.{side}")).length + (joint(f"foot.{side}") - joint(f"shin.{side}")).length
        hip, flat = self.place(f"thigh.{side}"), rot(Z, yaw * SIDES[side] * .5)
        lifted = min(abs(up - level) for level in (0, SILL, MIDDLE, DECK))
        far = lambda h: (V((x, y, padre.roll(h)[1] + up)) + flat @ V((0, -padre.roll(h)[0], 0)) - hip).length > limit * .998
        more = 0.0
        while y > hip.y + .02 and far(heel + more) and heel + more < 48:
            more += .25
        heel += more * (1 - smooth(0, .06, lifted))
        self.stand(side, x, y, up, heel, toes, yaw, V((pole[0] * SIDES[side], *pole[1:])), air, 15, False)

    def pedals(self):
        """The knees go to both sides of the wheel."""
        for side in SIDES:
            self.foot(side, BUS_PEDALS[side], (.55, -.50, .67))

    def carried(self, turn, to):
        """The same pose, made facing -Y at the origin, turned and put elsewhere."""
        r = rot(Z, turn)
        self.hips = r @ self.hips + V(to)
        self.turn = {name: r @ m for name, m in self.turn.items()}
        return self


def upright(more=None):
    return {name: V(v) + V((more or {}).get(name, (0, 0, 0))) for name, v in UPRIGHT.items()}


def bus_maneja(t):
    shake, slow = wave(t * 3), wave(t)
    pose = BusDriver()
    pose.seat(BUS_SEATED + V((.002 * slow, 0, .003 * shake)), upright(dict(chest=(.6 * wave(t * 3 + .15), .4 * slow, .6 * slow), head=(.5 * wave(t * 3 + .3), 2.5 * wave(t + .1), .3 * slow))))
    pose.pedals()
    for side in SIDES:
        pose.wheel(side)
    return pose


def bus_giro(t, elbow=(.70, .30, -.65), sunk=(0, 0, 0)):
    k = 2 * t - 1
    pose = BusDriver()
    pose.seat(BUS_SEATED + V((.008 * k, 0, 0)) + V(sunk), upright(dict(hips=(1 * abs(k), 0, 0), spine=(3 * abs(k), 5 * k, 2 * k), chest=(5 * abs(k), 9 * k, 3 * k), neck=(0, -8 * k, 1 * k), head=(-3 * abs(k), -22 * k, -1 * k))))
    pose.pedals()
    for side in SIDES:
        pose.wheel(side, TURNS * k, elbow)
    return pose


def bus_sits(u):
    """From just above the seat, 0, into it with both hands on the wheel, 1."""
    f = u * 60
    c = track(f, {
        0: dict(off=(-.060, .010, .120), hips=(16, 0, -3), spine=(24, 0, -3), chest=(30, 0, -2), neck=(20, 0, 0), head=(16, 0, 0)),
        22: dict(off=(-.012, .004, .008), hips=(12, 0, -1), spine=(20, 0, -1), chest=(27, 0, 0), neck=(19, 0, 0), head=(17, 0, 0)),
        30: dict(off=(.000, .000, -.012), hips=(8, 0, 0), spine=(15, 0, 0), chest=(22, 0, 0), neck=(16, 0, 0), head=(14, 0, 0)),
        60: dict(off=(0, 0, 0), **UPRIGHT),
    })
    pose = BusDriver()
    pose.seat(BUS_SEATED + c["off"], c)
    pose.pedals()
    pose.free("r", swing=26, bend=40, away=4)
    pose.free("l", swing=30, bend=44, away=6)
    share_of(pose, lambda: pose.wheel("l"), .35 + .65 * smooth(0, 22, f), "l")
    share_of(pose, lambda: pose.wheel("r"), .15 + .85 * smooth(10, 42, f), "r")
    return pose


BUS_SUBE = {"frames": 146, "cut": 86, "start": .50, "post": (24, 40, 47, 59)}
BUS_BAJA = {"frames": 148, "cut": 60, "ends": .46, "post": (0, 6, 40, 58)}


def of_idle(side):
    """Where a foot of the idle pose stands: to the left, and behind."""
    j = joint(f"foot.{side}")
    return j.x + FEET[side][1] * SIDES[side], j.y - FEET[side][0]


def bus_climbs(f):
    """Up the steps, facing the bus; the side of the bus is at y = 0 and its floor goes on along -Y."""
    s = BUS_SUBE["start"]
    (lx, ly), (rx, ry) = of_idle("l"), of_idle("r")
    n = (0, 0, 0)
    c = track(f, {
        0: dict(off=(0, s, 0), hips=n, spine=n, chest=n, neck=n, head=n, left=(lx, s + ly, 0, 0, 0, 13), right=(rx, s + ry, 0, 0, 0, 10)),
        5: dict(right=(rx, s + ry - .010, .010, 14, 0, 9)),
        10: dict(off=(.030, s - .070, -.010), hips=(6, 0, 2), spine=(8, 1, 0), chest=(12, 2, 0), neck=(12, 0, 0), head=(14, 0, 0)),
        14: dict(right=(-.105, .180, .400, 18, 0, 7), left=(lx, s + ly, 0, 8, 0, 12)),
        18: dict(left=(lx, s + ly, 0, 30, 0, 11)),
        21: dict(right=(-.100, -.135, SILL, 0, 0, 6), left=(lx, s + ly, 0, 42, 0, 11)),
        24: dict(left=(.128, s + ly - .070, .050, 42, 0, 10)),
        27: dict(off=(-.010, .010, .125), hips=(11, -3, -3), spine=(15, -2, -1), chest=(20, 0, 0), neck=(14, 0, 0), head=(12, 0, 0)),
        30: dict(left=(.120, .290, .330, 36, 0, 8)),
        37: dict(off=(-.012, -.120, .285), left=(.115, -.040, .620, 26, 0, 7)),
        44: dict(off=(.010, -.230, .350), hips=(12, 3, 3), spine=(16, 2, 1), chest=(21, 0, 0), left=(.110, -.425, MIDDLE, 0, 0, 6), right=(-.100, -.135, SILL, 32, 0, 6)),
        47: dict(right=(-.100, -.165, SILL + .040, 36, 0, 6)),
        50: dict(off=(.018, -.330, .450)),
        52: dict(right=(-.102, -.270, SILL + .260, 36, 0, 6)),
        40: dict(right=(-.100, -.135, SILL, 12, 0, 6)),
        58: dict(right=(-.105, -.420, .880, 28, 0, 6), left=(.110, -.425, MIDDLE, 12, 0, 6)),
        62: dict(left=(.110, -.425, MIDDLE, 30, 0, 6)),
        65: dict(off=(.000, -.560, .640), hips=(10, -3, -3), spine=(13, -2, -1), chest=(16, 0, 0), neck=(9, 0, 0), head=(7, 0, 0), right=(-.100, -.760, DECK, 0, 0, 6), left=(.110, -.430, MIDDLE + .010, 34, 0, 6)),
        71: dict(left=(.110, -.540, MIDDLE + .170, 34, 0, 6)),
        79: dict(off=(-.010, -.830, .820), hips=(5, 2, -1), spine=(7, 1, 0), chest=(9, 0, 0), neck=(5, 0, 0), head=(4, 0, 0), left=(.110, -.800, DECK + .080, 20, 0, 6)),
        86: dict(off=(.004, -1.010, .825), left=(.110, -1.120, DECK, -4, 0, 6), right=(-.100, -.770, DECK, 16, 0, 6)),
    })
    pose = BusDriver()
    pose.seat(IDLE.hips + c["off"], c)
    for side, name in (("l", "left"), ("r", "right")):
        pose.foot(side, c[name], (.14, -1, .10) if f else ((.225, -.974, 0) if side == "l" else (.174, -.985, 0)))
    swing = math.sin(math.tau * (f - 6) / 74)
    grow = smooth(0, 16, f)
    pose.free("l", swing=grow * (8 + 14 * swing), bend=grow * 16)
    pose.free("r", swing=grow * (8 - 14 * swing), bend=grow * 16)
    a, z, y, w = BUS_SUBE["post"]
    share_of(pose, lambda: pose.wield("r", (-POST[0], -POST[1], 1.46), Z, (-.70, .45, -.55), 3), smooth(a, z, f) * (1 - smooth(y, w, f)), "r")
    return pose


def bus_descends(f):
    """Down again, facing the street: the side of the bus is at y = 0 and the street goes on along -Y."""
    e = BUS_BAJA["ends"]
    (lx, ly), (rx, ry) = of_idle("l"), of_idle("r")
    n = (0, 0, 0)
    c = track(f, {
        0: dict(off=(.004, 1.000, .822), hips=(4, 0, 0), spine=(6, 0, 0), chest=(9, 0, 0), neck=(12, 0, 0), head=(18, 0, 0), left=(.110, 1.090, DECK, 14, 0, 6), right=(-.100, .770, DECK, 0, 0, 6)),
        8: dict(left=(.110, .800, DECK + .060, 10, 0, 6)),
        16: dict(off=(-.012, .665, .735), hips=(3, 3, -3), spine=(7, 2, -1), chest=(12, 0, 0), neck=(16, 0, 0), head=(21, 0, 0), left=(.110, .520, MIDDLE + .140, 22, 0, 6), right=(-.100, .770, DECK, 8, 0, 6)),
        22: dict(off=(.002, .560, .620), left=(.110, .480, MIDDLE, 26, 0, 6), right=(-.100, .755, DECK, 24, 0, 6)),
        29: dict(off=(.010, .455, .530), left=(.110, .480, MIDDLE, 0, 0, 6), right=(-.100, .700, DECK + .025, 32, 0, 6)),
        33: dict(right=(-.104, .470, MIDDLE + .235, 24, 0, 6)),
        37: dict(right=(-.103, .280, MIDDLE + .040, 20, 0, 6)),
        40: dict(off=(.010, .315, .425), hips=(3, -3, 3), spine=(7, -2, 1), right=(-.101, .195, SILL + .150, 22, 0, 6), left=(.110, .480, MIDDLE, 16, 0, 6)),
        46: dict(off=(-.004, .230, .335), right=(-.100, .155, SILL, 24, 0, 6), left=(.110, .465, MIDDLE, 32, 0, 7)),
        50: dict(left=(.114, .375, MIDDLE + .060, 34, 0, 7)),
        53: dict(off=(-.012, .115, .235), right=(-.100, .155, SILL, 0, 0, 7)),
        54: dict(left=(.118, .180, .490, 26, 0, 8)),
        58: dict(off=(-.012, -.010, .145), left=(.124, -.030, .345, 20, 0, 9)),
        62: dict(off=(-.008, -.115, .075), hips=(3, 3, -3), spine=(6, 2, -1), chest=(10, 0, 0), neck=(12, 0, 0), head=(14, 0, 0), left=(.132, -.220, .185, 20, 0, 11), right=(-.100, .155, SILL, 18, 0, 8)),
        66: dict(off=(.000, -.220, .025), left=(.138, -e + ly + .050, .060, 22, 0, 12), right=(-.100, .150, SILL, 32, 0, 8)),
        70: dict(off=(.006, -.300, -.010), left=(lx, -e + ly, 0, 14, 0, 13), right=(-.102, .110, SILL + .030, 36, 0, 8)),
        75: dict(off=(.012, -.375, -.022), hips=(2, -1, 1), spine=(3, 0, 0), chest=(5, 0, 0), neck=(4, 0, 0), head=(4, 0, 0), left=(lx, -e + ly, 0, 0, 0, 13), right=(-.105, -.090, .260, 28, 0, 9)),
        82: dict(right=(-.110, -.390, .070, 14, 0, 9)),
        88: dict(off=(0, -e, 0), hips=n, spine=n, chest=n, neck=n, head=n, left=(lx, -e + ly, 0, 0, 0, 13), right=(rx, -e + ry, 0, 0, 0, 10)),
    })
    pose = BusDriver()
    pose.seat(IDLE.hips + c["off"], c)
    last = f >= 88
    for side, name in (("l", "left"), ("r", "right")):
        pose.foot(side, c[name], (.14, -1, .10) if not last else ((.225, -.974, 0) if side == "l" else (.174, -.985, 0)))
    left = 1 - smooth(68, 88, f)
    swing = math.sin(math.tau * (f - 4) / 74)
    pose.free("l", swing=left * (6 + 12 * swing), bend=left * 14)
    pose.free("r", swing=left * (6 - 12 * swing), bend=left * 14)
    return pose


def bus_sube(t):
    f = t * BUS_SUBE["frames"]
    if f < BUS_SUBE["cut"]:
        return bus_climbs(f).carried(90, BUS_DOOR)
    return bus_sits((f - BUS_SUBE["cut"]) / 60)


def bus_baja(t):
    f = t * BUS_BAJA["frames"]
    if f < BUS_BAJA["cut"]:
        return bus_sits(1 - f / 60)
    return bus_descends(f - BUS_BAJA["cut"]).carried(-90, BUS_DOOR)


BUSES = {"bus_sube": (BUS_SUBE["frames"], bus_sube), "bus_maneja": (120, bus_maneja), "bus_giro": (60, bus_giro), "bus_baja": (BUS_BAJA["frames"], bus_baja)}


def of(make, bike):
    return lambda t: make(bike, t)


CLIPS = {}
for _bike in BIKES:
    CLIPS.update({
        f"{_bike}_sube": (SUBE["frames"], of(sube, _bike)), f"{_bike}_quieta": (QUIETA["frames"], of(quieta, _bike)), f"{_bike}_maneja": (MANEJA["frames"], of(maneja, _bike)),
        f"{_bike}_giro": (GIRO["frames"], of(giro, _bike)), f"{_bike}_empuja": (EMPUJA["frames"], of(empuja, _bike)), f"{_bike}_baja": (SUBE["frames"], of(baja, _bike)),
    })
CLIPS.update(CARS)
CLIPS.update(BUSES)
LOOPS = ("quieta", "maneja", "empuja")


def notes():
    """What the game reads in clip.userData: metres and radians in the space of the GLB, degrees to the motorbike's left, seconds."""
    second = lambda frame: round(frame / padre.FPS, 4)
    pairs = lambda rows: [[second(f), v] for f, v in rows]
    turned = lambda rows: pairs([(SUBE["frames"] - f, v) for f, v in reversed(rows)])
    out = {}
    for name, (frames, _) in CLIPS.items():
        bike, kind = name.rsplit("_", 1)
        if bike == "bus":
            out[name] = bus_notes(kind, frames, second)
            continue
        if bike == "carro":
            out[name] = car_notes(kind, frames, second)
            continue
        n = out[name] = {"seconds": second(frames), "loop": kind in LOOPS, "space": "moto" if kind in ("quieta", "maneja", "giro") else "suelo"}
        closed = {"puno_l": [[0, 1]], "mango_r": [[0, 1]]}
        if kind in ("sube", "baja"):
            way = pairs if kind == "sube" else turned
            x, y = BIKES[bike]["stand"]
            n.update(stand=[round(x + BIKES[bike]["aside"], 4), -y, 0], lean=way(SUBE["lean"]), kickstand=way(SUBE["kickstand"]), steer=[[0, 0]])
            closed = {morph: way([(a + (z - a) * .6, 0), (z, 1)]) for morph, (a, z) in (("puno_l", SUBE["holds"]["l"]), ("mango_r", SUBE["holds"]["r"]))}
        elif kind == "quieta":
            n.update(lean=[[0, QUIETA["lean"]]], kickstand=[[0, 80]], steer=[[0, 0]])
        elif kind == "empuja":
            n.update(lean=[[0, EMPUJA["lean"]]], kickstand=[[0, 80]], steer=[[0, 0]], speed=EMPUJA["speed"], metres=round(EMPUJA["speed"] * EMPUJA["frames"] / padre.FPS, 4))
            closed["mango_r"] = [[0, .45]]
        elif kind == "giro":
            n.update(right=STEER, left=STEER, kickstand=[[0, 80]])
        else:
            n.update(kickstand=[[0, 80]])
        n["morphs"] = closed
    return out


def car_notes(kind, frames, second):
    """`door`: how far the driver's door is open, 1 being `opens` degrees. `shift`: how much of the step from the taxi's
    seat to that of another car his node has made, so that he begins on the ground."""
    n = {"seconds": second(frames), "loop": kind == "maneja", "space": "carro"}
    closed = {"puno_l": [[0, 1]], "mango_r": [[0, 1]]}
    if kind in ("sube", "baja"):
        pairs = lambda rows: [[second(f), v] for f, v in (rows if kind == "sube" else [(frames - f, v) for f, v in reversed(rows)])]
        x, y = ENTRA["stand"]
        (a, z), (b, c, *_) = ENTRA["wheel"], ENTRA["pull"]
        n.update(stand=[x, -y, 0], door=pairs(ENTRA["door"]), opens=OPENS, shift=pairs([(56, 0), (98, 1)]))
        closed = {"mango_r": pairs([(a + 8, 0), (z, 1)]), "puno_l": pairs([(b + 8, 0), (c, 1)])}
    elif kind == "giro":
        n.update(right=TURNS, left=TURNS)
    n["morphs"] = closed
    return n


def bus_notes(kind, frames, second):
    """`cut`: when he goes from the door to the seat, or back, in no time; `fade`: what a fade has to cover. Before and after
    it his node follows `door_at` and `wheel_at` of the bus he is in."""
    n = {"seconds": second(frames), "loop": kind == "maneja", "space": "bus", "wheel_at": [.69, 1.36, 3.94]}
    closed = {"puno_l": [[0, 1]], "mango_r": [[0, 1]]}
    if kind in ("sube", "baja"):
        up = kind == "sube"
        c = BUS_SUBE if up else BUS_BAJA
        cut = c["cut"]
        n.update(door_at=[-1.25, 0, 3.69], stand=[round(-1.25 - (c["start"] if up else c["ends"]), 4), 3.69, round(math.radians(90 if up else -90), 5)], cut=second(cut),
                 fade=[second(cut - 9), second(cut + 9)], opens=88, door=[[second(f), v] for f, v in (((0, 1), (cut + 12, 1), (cut + 52, 0)) if up else ((4, 0), (44, 1)))])
        a, z, y, w = BUS_SUBE["post"]
        if up:
            closed = {"mango_r": [[second(f), v] for f, v in ((a + 8, 0), (z, 1), (y, 1), (w - 6, 0), (cut + 24, 0), (cut + 40, 1))], "puno_l": [[second(f), v] for f, v in ((cut - 1, 0), (cut, .5), (cut + 20, 1))]}
        else:
            closed = {"mango_r": [[second(f), v] for f, v in ((60 - 40, 1), (60 - 24, 0))], "puno_l": [[second(f), v] for f, v in ((60 - 20, 1), (cut - 1, .5), (cut, 0))]}
    elif kind == "giro":
        n.update(right=TURNS, left=TURNS)
    n["morphs"] = closed
    return n
