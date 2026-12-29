"""What people who have lasted do all day: keep watch, warm their hands, stir a pot, mend, sleep, cough.

The clips are for the father's bones, like those of the neighbours, whose idle, walk, talk,
sit, wave and buy go with them. Every loop is slow: nobody here has strength to spare.

Run: Blender --background --factory-startup --python oficios.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

import kit
import lucia
import padre
import vecinos
from lucia import Pose
from padre import SIDES, X, Y, Z, joint, keyed, rot, smooth, swell, wave
from vecinos import standing, toward

V = Vector


def stance(right=-.02, left=.06, out=(.012, .030), yaw=(9, 12)):
    return lambda pose: (pose.leg("r", right, out=out[0], yaw=yaw[0]), pose.leg("l", left, out=out[1], yaw=yaw[1]))


def watch(t):
    """At a window: one arm across the belly, the other hand at the collar. Looks to one end of the street, then to the other."""
    pose = Pose()
    breath, far = swell(t * 3), keyed(t, ((0, -.4), (.10, -.5), (.24, 1), (.46, .9), (.62, -1), (.86, -.9), (1, -.4)))
    pose.hips = V((-.022 + .006 * wave(t), .010, .917 + .002 * breath))
    pose.spine(rot(Y, 2) @ rot(Z, 2), rot(Y, .8) @ rot(X, 1), rot(Z, 4 * far - 1) @ rot(X, 2 + 1.0 * breath), rot(Z, 9 * far) @ rot(X, 4), rot(Z, 22 * far) @ rot(X, 4 + 2 * abs(far)))
    stance()(pose)
    pose.grab("l", (-.046, -.196, 1.098), (.85, .25, -.55), (-1, -.16, .10), (-.05, .72, .60), shrug=1 + breath)
    pose.grab("r", (.060, -.176, 1.318 + .002 * breath), (.55, -.10, -.85), (-.52, .10, .84), (-.30, .90, -.25), shrug=2 + breath)
    return pose


def guard(t):
    """Arms crossed, the weight on one leg; the head goes round slowly."""
    pose = Pose()
    breath, far = swell(t * 3), keyed(t, ((0, 0), (.16, .9), (.34, 1), (.52, 0), (.68, -.9), (.86, -1), (1, 0)))
    pose.hips = V((-.024 + .008 * wave(t), .014, .915 + .002 * breath))
    pose.spine(rot(Y, 2.2) @ rot(Z, 3), rot(Y, .6) @ rot(X, 0), rot(Z, -2 + 4 * far) @ rot(X, -1 + 1.0 * breath), rot(Z, 8 * far) @ rot(X, 2), rot(Z, 20 * far) @ rot(X, 3))
    stance(-.03, .08, (.030, .050), (11, 15))(pose)
    pose.grab("r", (-.062, -.196, 1.190 + .003 * breath), (.90, .15, -.45), (-.95, .22, .24), (.10, .98, -.10), shrug=2 + breath)
    pose.grab("l", (-.030, -.238, 1.150 + .003 * breath), (.90, .10, -.45), (-.96, .16, .18), (.10, .98, .05), shrug=2 + breath)
    return pose


def cold(t):
    """Waits with the arms round the body and rocks from one foot to the other."""
    pose = Pose()
    breath, side = swell(t * 4), wave(t * 2)
    pose.hips = V((.020 * side, .012, .912 + .003 * swell(t * 4)))
    pose.spine(rot(Y, -1.6 * side), rot(Y, .8 * side) @ rot(X, 4), rot(X, 7 + breath), rot(X, 6), rot(Z, 10 * wave(t)) @ rot(X, 5))
    stance(-.01, .03, (.004, .010), (7, 8))(pose)
    pose.grab("r", (-.080, -.178, 1.236), (.85, -.10, -.60), (-.85, .42, .34), (-.05, .95, -.05), shrug=5 + breath)
    pose.grab("l", (-.052, -.216, 1.168), (.85, -.10, -.60), (-.88, .38, .28), (-.05, .95, .05), shrug=5 + breath)
    return pose


def counter(t):
    """At a counter 90 cm high: the left hand rests on it, the right one wipes the same spot again and again."""
    pose = Pose()
    breath, round_ = swell(t * 2), t * 3
    pause = smooth(.62, .70, t) * (1 - smooth(.92, 1, t))
    a, b = swell(round_) * (1 - pause), wave(round_) * (1 - pause)
    pose.hips = V((.006 * a, .040, .912))
    pose.spine(rot(X, 6) @ rot(Z, 2 * a), rot(X, 5), rot(X, 9 + breath - 4 * pause) @ rot(Z, -3 * a), rot(X, 10 - 8 * pause), rot(X, 16 - 16 * pause) @ rot(Z, 18 * pause))
    stance(-.03, .05, (.016, .026), (8, 10))(pose)
    pose.grab("l", (.205, -.300, 1.010), (.75, .55, -.25), (-.30, -.95, -.10), (0, .10, -1), frame="hips", shrug=3)
    pose.grab("r", (.120 + .060 * a, -.350 - .040 * b, 1.012), (.75, .55, -.25), (-.22, -.96, -.10), (0, .08, -1), frame="hips", shrug=2)
    return pose


def stir(t):
    """Stirs a pot on a table, its rim at 1.12 m and its middle .62 m ahead: the ladle
    goes over the rim and leans into it. Now and then he looks up."""
    pose = Pose()
    breath, k = swell(t * 2), t * 4
    a, b = swell(k), wave(k)
    up = smooth(.70, .78, t) * (1 - smooth(.92, .99, t))
    pose.hips = V((-.010 + .005 * a, .024, .915))
    pose.spine(rot(Y, 1.5) @ rot(X, 4), rot(X, 4) @ rot(Z, 1.5 * a), rot(X, 8 + breath - 4 * up) @ rot(Z, 4 + 2 * b), rot(X, 9 - 7 * up), rot(X, 15 - 16 * up) @ rot(Z, -4 + 14 * up))
    stance(-.03, .06)(pose)
    pose.grab("r", (.045 + .050 * a, -.400 - .040 * b, 1.235), (.88, .15, -.42), (-.42, -.79, .45), (-.85, .36, -.20), shrug=5)
    pose.grab("l", (.226, -.030, 1.020), (.95, .35, -.10), (-.62, -.55, -.50), (-.72, .62, -.10), shrug=1)
    return pose


def seated(height, lean=(-4, 1, 5), turn=0.0, breath=0.0):
    """Hips on a seat, feet on the floor. The hips stay over the origin."""
    pose = Pose()
    pose.hips = V((0, .060, height + .118))
    a, b, c = lean
    pose.spine(rot(X, a), rot(X, b), rot(X, c + breath), rot(X, 4), rot(Z, turn))
    return pose


def feet(pose, right=.360, left=.390, out=(.020, .026), yaw=(8, 10)):
    pose.leg("r", right, yaw=yaw[0], out=out[0])
    pose.leg("l", left, yaw=yaw[1], out=out[1])


def rest(t, height=.46):
    """Sits bent forward, the forearms on the thighs and the hands together; now and then looks up."""
    breath = swell(t * 2)
    up = smooth(.30, .40, t) * (1 - smooth(.62, .74, t))
    pose = seated(height, (8, 14, 16 - 5 * up), breath=breath)
    pose.turn["neck"], pose.turn["head"] = rot(X, 16 - 10 * up), rot(X, 24 - 26 * up) @ rot(Z, 16 * up * wave((t - .3) * 1.4))
    feet(pose, .36, .40, (.040, .046), (12, 13))
    pose.grab("r", (.024, -.372, .820), (.92, .10, -.40), (-.58, -.62, -.52), (-.62, .66, -.42), frame="hips", shrug=1)
    pose.grab("l", (.030, -.398, .842), (.92, .10, -.40), (-.62, -.52, -.56), (-.62, .55, -.55), frame="hips", shrug=1)
    return pose


def sofa(t):
    """Sits back, one hand on the lap and the other on the seat."""
    breath = swell(t * 2)
    pose = seated(.36, (-12, -3, 3), breath=breath)
    pose.turn["neck"], pose.turn["head"] = rot(X, 5), rot(X, 9 + 2 * wave(t)) @ rot(Z, 7 * wave(t + .1))
    feet(pose, .43, .47, (.012, .018), (7, 9))
    pose.grab("r", (.070, -.215, .985), (.90, .30, -.40), (-.80, -.52, -.18), (.10, .20, -.95), frame="hips")
    pose.grab("l", (.052, -.232, 1.010), (.90, .30, -.40), (-.85, -.45, -.18), (.10, .20, -.95), frame="hips")
    return pose


def warm(t, height=.49):
    """Sits before a fire with the palms to it, and rubs the hands."""
    breath = swell(t * 2)
    rub = smooth(.46, .52, t) * (1 - smooth(.74, .80, t))
    beat = wave(t * 14) * rub
    pose = seated(height, (4, 9, 12), breath=breath)
    pose.turn["neck"], pose.turn["head"] = rot(X, 10), rot(X, 12) @ rot(Z, 8 * wave(t + .15))
    feet(pose, .37, .41, (.030, .036), (11, 12))
    for side, s in SIDES.items():
        out = pose
        lean = V((.115, -.430, .985)).lerp(V((.026, -.330, .970 + .018 * beat * s)), rub)
        out.grab(side, lean, (.90, .25, -.45), V((-.12, -.92, .36)).lerp(V((-.30, -.90, .30)), rub), V((-.10, -.36, -.93)).lerp(V((-1, .10, 0)), rub), frame="hips", shrug=2 + breath)
    return pose


def mend(t, height=.475):
    """Sews on the lap: the needle goes in, and the right hand pulls the thread out."""
    breath, k = swell(t * 2), (t * 3) % 1
    pull = smooth(.18, .50, k) * (1 - smooth(.66, .96, k))
    pose = seated(height, (4, 9, 14), breath=breath)
    pose.turn["neck"], pose.turn["head"] = rot(X, 16), rot(X, 24 - 4 * pull) @ rot(Z, -5 - 7 * pull)
    feet(pose, .35, .38, (.012, .018), (7, 9))
    pose.grab("l", (.050, -.300, .955), (.92, .25, -.35), (-.75, -.62, -.10), (-.15, .55, -.80), frame="hips", shrug=1)
    pose.grab("r", (.036 + .150 * pull, -.325 - .040 * pull, .985 + .150 * pull), (.92, .25, -.35), (-.70, -.66, -.05), (-.30, .45, -.80), frame="hips", shrug=1 + 3 * pull)
    return pose


def sleep(t):
    """On the left side, knees drawn up, a hand under the cheek. The head lies towards +X; the floor is the mattress."""
    pose, down = Pose(), rot(Y, 90)
    breath = swell(t * 2)
    pose.hips = V((-.20, .06, .150))
    trunk = rot(Z, -4)
    turns = [rot(X, 10), rot(X, 17), rot(X, 23 + 2.8 * breath), rot(X, 26 + .8 * breath), rot(X, 32)]
    pose.spine(*[down @ trunk @ q for q in turns])
    # The head sinks into the pillow, which is lower than the shoulder.
    pose.turn["neck"] = pose.turn["neck"] @ rot(Y, 7)
    pose.turn["head"] = pose.turn["head"] @ rot(Y, 9)
    for side, hip, knee, wide in (("l", 58, 92, 0), ("r", 72, 100, -5)):
        s = SIDES[side]
        thigh = pose.turn["hips"] @ rot(Y, wide * s) @ rot(X, -hip)
        shin = thigh @ rot(X, knee)
        pose.turn[f"thigh.{side}"], pose.turn[f"shin.{side}"] = thigh, shin
        pose.turn[f"foot.{side}"] = pose.turn[f"toes.{side}"] = shin @ rot(X, 24)
    pose.grab("l", (.030, -.250, 1.420), (.55, -.75, -.35), (-.20, .55, .80), (-.92, .15, .10), shrug=8)
    pose.grab("r", (.060, -.330, 1.180 + .004 * breath), (.65, -.45, -.60), (-.60, -.55, .35), (-.55, .10, -.60), shrug=2)
    return pose


def cough(t):
    """Turns aside and coughs three times into the fist."""
    f = t * CLIPS["cough"][0]
    into = keyed(f, ((0, 0), (22, 1), (96, 1), (124, 0), (132, 0)))
    jerk = sum(max(0, 1 - abs(f - at) / 6) ** 2 * k for at, k in ((32, 1), (49, .75), (68, 1.1)))
    pose, still = standing(0), standing(0)
    pose.spine(rot(X, 5 * into + 3 * jerk), rot(X, 1 + 7 * into + 4 * jerk) @ rot(Z, 5 * into), rot(Z, -2 + 10 * into) @ rot(X, 3 + 10 * into + 7 * jerk), rot(X, 3 + 9 * into + 6 * jerk), rot(X, 2 + 11 * into + 7 * jerk) @ rot(Z, 9 * into))
    pose.turn.update({n: padre.mixed(still, pose, smooth(0, .2, into))[n] for n in ("hips", "spine", "chest", "neck", "head", "pack")})
    stance()(pose)
    pose.arm("r", 4, 16, 9, shrug=1.4)
    pose.arm("l", 2, 13, 10, shrug=1.4)
    toward(pose, "r", into, lambda: pose.grab("r", (.040, -.236, 1.452), (.85, -.10, -.55), (-.88, .30, .30), (.25, .95, .10), shrug=5 + 4 * jerk))
    toward(pose, "l", into * .9, lambda: pose.grab("l", (.030, -.196, 1.120), (.85, .30, -.45), (-.95, -.05, -.05), (.05, 1, 0), shrug=2))
    return pose


def give(t):
    """Takes something out at the left hip, holds it out in the right hand, and lets it be taken."""
    f = t * CLIPS["give"][0]
    low = keyed(f, ((0, 0), (26, 1), (42, 1), (64, 0), (172, 0)))
    out = keyed(f, ((0, 0), (42, 0), (72, 1), (118, 1), (152, 0), (172, 0)))
    any_ = min(1, low + out)
    pose, still = standing(0), standing(0)
    pose.spine(rot(Y, 1.6) @ rot(Z, 2 + 3 * out), rot(Y, .6) @ rot(X, 1 + 4 * any_), rot(Z, -2 + 16 * low + 8 * out) @ rot(X, 3 + 8 * low + 7 * out), rot(X, 3 + 8 * low + 3 * out), rot(X, 2 + 16 * low + 4 * out) @ rot(Z, 14 * low))
    pose.turn.update({n: padre.mixed(still, pose, smooth(0, .2, any_))[n] for n in ("hips", "spine", "chest", "neck", "head", "pack")})
    stance()(pose)
    pose.arm("r", 4, 16, 9, shrug=1.4)
    pose.arm("l", 2, 13, 10, shrug=1.4)
    place = V((-.120, -.170, 1.000)).lerp(V((.120, -.440, 1.130)), smooth(0, 1, out / max(.001, low + out)))
    fingers = V((-.60, .10, -.75)).lerp(V((-.10, -1, .10)), out / max(.001, low + out))
    palm = V((-.10, 1, .10)).lerp(V((-.12, .10, 1)), out / max(.001, low + out))
    toward(pose, "r", any_, lambda: pose.grab("r", place, (.60, .35, -.75), fingers, palm, shrug=2))
    toward(pose, "l", low, lambda: pose.grab("l", (.170, -.080, .990), (.80, .60, -.10), (-.40, -.60, -.60), (-.80, .20, -.30), shrug=2))
    return pose


def tally(t):
    """Stands with an open notebook on the left hand and writes in it; now and then counts what there is before them."""
    pose = Pose()
    breath, k = swell(t * 3), t * 18
    up = smooth(.52, .58, t) * (1 - smooth(.80, .86, t))
    pose.hips = V((.020 + .006 * wave(t), .012, .915 + .002 * breath))
    pose.spine(rot(Y, -2) @ rot(X, 1), rot(Y, -.6) @ rot(X, 2), rot(X, 5 + breath - 3 * up), rot(X, 9 - 6 * up) @ rot(Z, 4 * up), rot(X, 20 - 20 * up) @ rot(Z, 3 + 15 * up * wave((t - .52) * 3)))
    stance(.03, -.04, (.030, .012), (12, 9))(pose)
    pose.grab("l", (.010, -.262, 1.140 - .010 * up), (.80, .35, -.50), (-.86, -.46, .10), (.06, .34, .94), shrug=2)
    write = 1 - up
    pose.grab("r", (.052 + .012 * wave(t * 3) * write + .030 * up, -.292 + .006 * swell(k) * write, 1.222 + .012 * up), (.75, .30, -.60), (-.70, -.45, -.42), (-.55, .35, -.75), shrug=2)
    return pose


def listen(t, height=.475):
    """Sits before a radio, bent forward, and presses one side of the headphones to the ear."""
    breath, far = swell(t * 2), smooth(.44, .54, t) * (1 - smooth(.80, .92, t))
    pose = seated(height, (7, 12, 13), breath=breath)
    pose.turn["neck"], pose.turn["head"] = rot(X, 13), rot(X, 17 - 7 * far) @ rot(Z, -9 + 6 * wave(t) - 7 * far) @ rot(Y, 5)
    feet(pose, .30, .40, (.030, .036), (12, 12))
    pose.grab("r", (.158, -.050, 1.528), (.80, -.42, -.55), (-.22, .30, 1), (-1, .06, -.14), frame="head", shrug=5)
    pose.grab("l", (.050, -.345, .930), (.95, .10, -.30), (-.70, -.62, -.30), (-.20, .30, -.92), frame="hips", shrug=1)
    return pose


def cradle(t, height=.46):
    """Sits with a small child in the arms and rocks it."""
    breath, rock = swell(t * 2), wave(t * 4)
    pose = seated(height, (0, 4, 6), breath=breath)
    pose.turn["hips"] = pose.turn["hips"] @ rot(Y, .8 * rock)
    pose.turn["spine"], pose.turn["chest"] = pose.turn["spine"] @ rot(Y, 1.4 * rock), pose.turn["chest"] @ rot(Y, 2.2 * rock)
    pose.turn["pack"] = pose.turn["chest"]
    away = smooth(.58, .66, t) * (1 - smooth(.84, .92, t))
    pose.turn["neck"], pose.turn["head"] = rot(X, 13 - 6 * away), rot(X, 24 - 20 * away) @ rot(Z, 13 - 26 * away) @ rot(Y, -4 * (1 - away))
    feet(pose, .34, .37, (.004, .008), (5, 6))
    pose.grab("l", (-.050, -.262, 1.090), (.90, .35, -.35), (-.94, -.20, .16), (-.02, .55, .82), shrug=3)
    pose.grab("r", (.075, -.300, 1.128), (.88, .25, -.42), (-.92, -.06, .28), (-.10, .92, .12), shrug=2)
    return pose


def wounded(t, height=.605):
    """On the edge of a bed, one leg stretched out: a hand on that thigh, the other one on the mattress."""
    breath, ache = swell(t * 2), smooth(.55, .60, t) * (1 - smooth(.66, .78, t))
    pose = seated(height, (-5, 3, 9 + 3 * ache), breath=breath)
    pose.turn["neck"], pose.turn["head"] = rot(X, 9 + 4 * ache), rot(X, 10 + 9 * ache) @ rot(Z, 6 * wave(t + .1)) @ rot(Y, 2)
    pose.leg("r", .33, yaw=10, out=.036)
    pose.leg("l", .505, yaw=14, out=.050)
    pose.grab("l", (.116, -.180, 1.045), (.92, .35, -.20), (-.22, -.95, -.22), (0, .22, -.97), frame="hips", shrug=1 + 3 * ache)
    pose.grab("r", (.262, -.030, .905), (.70, .70, -.10), (.34, -.93, -.08), (0, .06, -1), frame="hips", shrug=5)
    return pose


def lean(t):
    """Over the rail of a balcony, the forearms on it; looks up and down the street."""
    pose = Pose()
    breath, far = swell(t * 3), keyed(t, ((0, .2), (.12, 1), (.36, .9), (.50, -.2), (.62, -1), (.86, -.8), (1, .2)))
    pose.hips = V((.012 * wave(t), .070, .905))
    pose.spine(rot(X, 13), rot(X, 11) @ rot(Z, 2 * far), rot(X, 11 + breath) @ rot(Z, 5 * far), rot(X, 6) @ rot(Z, 9 * far), rot(X, 8) @ rot(Z, 20 * far))
    stance(-.02, .09, (.014, .026), (8, 11))(pose)
    pose.grab("r", (.030, -.395, 1.128), (.92, .10, -.35), (-.96, -.14, -.12), (-.10, .35, -.92), frame="hips", shrug=4 + breath)
    pose.grab("l", (.052, -.420, 1.160), (.92, .10, -.35), (-.96, -.10, -.10), (-.10, .35, -.92), frame="hips", shrug=4 + breath)
    return pose


CLIPS = {
    "watch": (600, watch), "guard": (660, guard), "cold": (480, cold), "counter": (420, counter), "stir": (420, stir), "rest": (540, rest), "sofa": (480, sofa), "warm": (480, warm),
    "mend": (420, mend), "sleep": (510, sleep), "cough": (132, cough), "give": (172, give),
    "tally": (600, tally), "listen": (540, listen), "cradle": (480, cradle), "wounded": (540, wounded), "lean": (660, lean),
}
STEP = {"watch": 12, "guard": 12, "cold": 12, "counter": 6, "stir": 5, "rest": 12, "sofa": 12, "warm": 4, "mend": 5, "sleep": 15, "cough": 2, "give": 2, "tally": 4, "listen": 9, "cradle": 6, "wounded": 9, "lean": 12}


def family(path):
    """She between the father and Lucia, as they stand in the game."""
    acts = lucia.bring("vecinos_clips")["vecinos_rig"]
    people = [("padre", -.62, 4), ("madre", .05, 0), ("lucia", .66, -6)]
    for name, x, turn in people:
        kin = lucia.bring(name)
        for obj in kin.values():
            if obj.get("hidden") or obj.name.startswith("carga_") or obj.name.startswith("suelto_"):
                obj.hide_render = True
        rig = kin[name]
        size = rig.scale.copy()
        lucia.freeze(rig, lucia.clip_of(rig if name != "madre" else acts, "idle"), 0)
        lucia.stand(rig, x, 0, turn)
        rig.scale = size
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    kit.shoot(path, (.15, -5.4, 1.45), (.02, 0, .90), 62, (1100, 900), 48)
    kit.shoot(path.replace(".png", "_caras.png"), (.10, -3.6, 1.55), (.02, 0, 1.38), 82, (1300, 700), 48)


if __name__ == "__main__":
    kit.reset()
    vecinos.CLIPS = {**vecinos.CLIPS, **CLIPS}
    vecinos.begin()
    rig = lucia.armature("gente_rig")
    lucia.animate(rig, CLIPS, step=STEP, lag=False)
    for track in rig.animation_data.nla_tracks:
        track.mute = False
    path = os.path.join(kit.MODELS, "gente_clips.glb")
    # Slow movements: every fourth frame says enough, and the file is a quarter of the size.
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=False, export_yup=True, export_animations=True, export_animation_mode="NLA_TRACKS",
                              export_force_sampling=True, export_frame_step=4, export_optimize_animation_size=True, export_skins=True, export_def_bones=False)
    print("EXPORT", path, os.path.getsize(path))
