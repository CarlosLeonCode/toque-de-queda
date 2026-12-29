"""Two background zombies on the ruana zombie's body: a football fan and an
old lady in a skirt. New poses, clothes and silhouettes."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
import zombie_ruana as base
from kit import Part

V = Vector
base.POSES.update(
    shamble=dict(
        spine=[(0, .03, .84), (0, .02, .93), (.02, -.02, 1.06), (.05, -.07, 1.21), (.065, -.12, 1.325), (.075, -.16, 1.385)],
        twist=(0, 2, 8, 14, 18, 16), lean=[(0, -1, 0), (0, -1, -.1), (0, -1, -.3), (0, -1, -.45), (0, -1, -.5), (0, -1, -.4)],
        head=(.115, -.205, 1.455), look=(4, 22, 12),
        arm_r=[(-.115, -.135, 1.31), (-.330, -.230, 1.13), (-.300, -.500, 1.12)], pole_r=(-.2, .5, -.8),
        arm_l=[(.245, -.045, 1.285), (.390, .030, 1.055), (.440, -.060, .810)], pole_l=(.2, 1, 0),
        palm_r=(.2, -.35, -.9), palm_l=(-.8, -.3, -.2),
        leg_r=[(-.095, .03, .87), (-.150, -.140, .500), (-.160, -.150, .105)],
        leg_l=[(.095, .03, .87), (.170, .070, .480), (.260, .330, .150)],
        foot_r=(-6, 0, 0), foot_l=(34, 48, 42), curl=(.80, .60), spread=1.1, leg_poles=((0, -.8, .4), (0, -.8, -.5)),
    ),
    grasp=dict(
        spine=[(0, .07, .82), (0, .05, .91), (0, -.01, 1.03), (-.005, -.10, 1.145), (-.015, -.20, 1.235), (-.02, -.255, 1.275)],
        twist=(0, 0, -3, -6, -6, -4), lean=[(0, -1, -.1), (0, -1, -.3), (0, -1, -.6), (0, -.8, -.8), (0, -.7, -.9), (0, -.9, -.5)],
        head=(-.03, -.325, 1.340), look=(-8, -12, -6),
        arm_r=[(-.180, -.175, 1.215), (-.310, -.410, 1.170), (-.260, -.670, 1.270)], pole_r=(-.4, .2, -.9),
        arm_l=[(.165, -.195, 1.215), (.320, -.380, 1.030), (.300, -.640, 1.060)], pole_l=(.5, .3, -.8),
        palm_r=(.1, -.7, -.7), palm_l=(-.2, -.4, -.9),
        leg_r=[(-.090, .07, .84), (-.120, .030, .470), (-.130, .200, .115)],
        leg_l=[(.090, .07, .84), (.120, -.130, .500), (.125, -.140, .105)],
        foot_r=(-6, 12, 10), foot_l=(6, 0, 0), curl=(.85, .75), spread=1.2, leg_poles=((0, -.8, -.5), (0, -.8, .4)),
    ),
)


def recolor(part, table):
    table = {kit.NAMES.index(a): kit.NAMES.index(b) for a, b in table.items()}
    for f in part.bm.faces:
        f[part.color] = table.get(f[part.color], f[part.color])


def fan():
    """Plain yellow football shirt with blue trim, jeans and trainers."""
    parts = base.body("shamble", hatted=False, short_sleeves=True, moustache=False, bald=False)
    recolor(parts["torso"], {"shirt": "yellow_lt", "shirt_dk": "wool_blue", "trouser": "blue_wood_dk"})
    recolor(parts["arms"], {"shirt": "yellow_lt", "shirt_dk": "wool_blue"})
    recolor(parts["legs"], {"trouser": "blue_wood_dk", "trouser_dk": "wool_blue", "trouser_lt": "blue_wood", "shoe": "paper", "shoe_sole": "canvas_red"})
    # Loose shirt tail over the jeans.
    p = base.POSES["shamble"]
    a, b, c = (V(s) for s in p["spine"][:3])
    up = (b - a).normalized()
    ring = lambda at, w, d: base.section(at, up, (0, -1, 0), w, d, 10)
    tail = [ring(a - up * .055, .190, .142), ring(a, .182, .136), ring(b, .166, .124), ring(c.lerp(b, .3), .150, .112)]
    rng = random.Random(3)
    tail[0] = [q - up * (.05 * rng.random() if i % 2 else 0) for i, q in enumerate(tail[0])]
    parts["torso"].loft(tail, "yellow_lt", caps=(False, False), colors=lambda i, j: "yellow" if i == 0 else None)
    return parts


def lady():
    """Grey bun, knitted cardigan, long skirt and a handbag on her arm."""
    parts = base.body("grasp", hatted=False, moustache=False, bald=False, hair_color="hair_grey")
    recolor(parts["torso"], {"shirt": "knit", "shirt_dk": "knit_dk", "trouser": "skirt"})
    recolor(parts["arms"], {"shirt": "knit", "shirt_dk": "knit_dk"})
    recolor(parts["legs"], {"trouser": "skirt_dk", "trouser_dk": "skirt_dk", "trouser_lt": "skirt_dk", "shoe": "ink"})
    p = base.POSES["grasp"]
    waist, hip = V(p["spine"][1]), V(p["spine"][0])
    hem = (V(p["leg_r"][2]) + V(p["leg_l"][2])) / 2 + V((0, .015, .20))
    rng = random.Random(8)
    n = 14
    skirt = Part()
    rings = []
    for t, w, d, fold in ((0, .162, .120, 0), (.10, .180, .142, .01), (.38, .205, .205, .05), (.72, .235, .265, .10), (1, .262, .305, .13)):
        centre = waist.lerp(hem, t)
        rings.append([centre + V((math.cos(math.tau * i / n) * w * (1 + (fold if i % 2 else -fold)), math.sin(math.tau * i / n) * d * (1 + (fold if i % 2 else -fold)),
                                  rng.uniform(-.03, .03) if t == 1 else 0)) for i in range(n)])
    rings.append([q.lerp(waist.lerp(hem, 1), .06) + V((0, 0, .01)) for q in rings[-1]])
    skirt.loft(rings, "skirt", caps=(False, True), colors=lambda i, j: "skirt_dk" if i in (3, 4) and j % 2 else None)
    skirt.bm.normal_update()
    front = [f for f in skirt.bm.faces if f.normal.y < -.3]
    base.splash(skirt, front, .03, .62, .9)
    parts["skirt"] = skirt
    # Hair bun at the back of the head.
    parts["head"].add(bun(), p["head_matrix"])
    # Bag hanging from the left forearm.
    elbow, wrist = V(p["arm_l"][1]), V(p["arm_l"][2])
    hold = elbow.lerp(wrist, .45)
    bag = Part()
    bag.box((.10, .27, .20), hold + V((.0, .0, -.36)), "zocalo_red", .025, taper=(.8, .86))
    bag.box((.115, .16, .07), hold + V((0, 0, -.29)), "tile_d", .015)
    for s in (-1, 1):
        path = [hold + V((s * .03, -.09, -.27)), hold + V((s * .035, -.06, -.06)), hold + V((s * .02, 0, .055)), hold + V((s * .035, .06, -.06)), hold + V((s * .03, .09, -.27))]
        bag.sweep([(-.008, -.005), (.008, -.005), (.008, .005), (-.008, .005)], path, "tile_d", up=(1, 0, 0))
    parts["bag"] = bag
    return parts


def bun():
    part = Part()
    part.lathe([(.030, -.030), (.058, -.010), (.060, .022), (.036, .050), (0, .056)], 8, (0, .128, .205), "hair_grey", turn=Matrix.Rotation(math.radians(-55), 3, "X"))
    return part


ZOMBIES = {"zombie_hincha": (fan, 1.0), "zombie_senora": (lady, .94)}


def build(name):
    make, scale = ZOMBIES[name]
    root = kit.empty(name)
    objects = [root]
    for label, part in make().items():
        if scale != 1:
            part.move(part.bm.faces[:], Matrix.Diagonal((scale, scale, scale, 1)))
        objects.append(part.finish(f"{name}_{label}", root))
    return objects


VIEWS = {
    "front": ((1.6, -3.4, 1.35), (0, -.1, .86), 50),
    "side": ((3.9, .6, 1.2), (0, -.05, .86), 50),
}

if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    for name in ZOMBIES:
        kit.reset()
        objects = build(name)
        print("STATS", name, kit.stats(objects))
        if wanted and wanted[0] == "look":
            kit.stage()
            for view in wanted[2:]:
                kit.shoot(os.path.join(wanted[1], f"{name}_{view}.png"), *VIEWS[view], samples=24, size=(900, 900))
        else:
            kit.save_blend(name)
            print("EXPORT", kit.export(name, objects))
