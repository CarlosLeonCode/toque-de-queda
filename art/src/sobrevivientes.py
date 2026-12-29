"""Those who are left after Day 23: in the church of El Centro, in the refuge of Hayuelos and on
a balcony of San Victorino. Nobody here is one of the neighbours of Day 0.

All of them stand on the father's bones, so that every gesture of the neighbours and of
oficios.py serves. Each one has something that tells what they do: a ladle, a notebook, a
needle, headphones, a small child, a bandaged leg. The two who sleep are only what shows
over a blanket, and the blanket itself is laid over them as they lie.

Run: Blender --background --factory-startup --python sobrevivientes.py [-- NAME...]
Pictures: ... -- look DIR SHOT..., with SHOT as name:clip:frame:view, see vecinos.py.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

import kit
import lucia
import madre
import oficios
import padre
import vecinos
import zombie_ruana as base
from kit import Part
from lucia import onto, patch, stroke
from madre import between, parted, pushed, strand, turtleneck
from padre import SIDES, Z, joint, smooth
from vecinos import Face, Person, Trunk, cut, plain, shoes, sleeve, trousers

V = Vector
TONES = {
    "trigo": "DBA23C", "trigo_dk": "B17E27", "pino": "2F7F5D", "pino_dk": "225F46", "ciruela": "86426C", "ciruela_dk": "643051",
    "cielo": "74ACCD", "coral": "E07560", "coral_dk": "B65541", "humo": "68747D", "humo_dk": "4C565E", "lima": "CBDD35",
}
GONE = ("teal", "teal_dk", "violet", "violet_dk", "olive", "olive_dk", "navy", "navy_dk", "navy_lt", "magenta", "magenta_dk", "khaki")


def begin():
    madre.begin(TONES, GONE)


# -- clothes -------------------------------------------------------------------------------------
def top(color, dark, w=1.0, d=1.0, belly=0.0, bust=0.0, hem=.800, ease=.008, colors=None, waist=0.0, lining=None):
    """A jersey, a hoodie or a coat: the trunk, its ribbed hem and whatever is knitted across it."""
    outline = cut(w, d, belly, bust, .780, waist)
    zs = (hem, hem + .012, hem + .044, hem + .062, .930, 1.020, 1.110, 1.165, 1.215, 1.262, 1.310, 1.366, 1.404, 1.432)
    loose = lambda z: ease * smooth(1.40, 1.25, z) - (.010 if z < hem + .045 else 0)
    table = [(z, a + loose(z), b + loose(z), c) for z, (a, b, c) in ((z, between(outline, z)) for z in zs)]
    return Trunk(table, color, lambda i, j: dark if i <= 1 else colors(i, j) if colors else None, lining or dark)


def crew(t, color, size=1.0):
    """The ribbed neck of a jersey."""
    t.part.loft([base.section((0, .000, z), (0, -.12, 1), (0, -1, 0), w * size, d * size, 12) for z, w, d in ((1.420, .096, .088), (1.428, .104, .098), (1.446, .092, .090), (1.446, .078, .074))], color, caps=(False, False))


def scarf(t, color, stripe, tail=(.050, 1.130)):
    """Wound once round the neck, one end down the chest."""
    rows = [base.section((0, -.002, z), (0, -.14, 1), (0, -1, 0), w, d, 11, twist=3 * n) for n, (z, w, d) in enumerate(((1.396, .098, .096), (1.408, .118, .118), (1.432, .122, .124), (1.446, .112, .114), (1.458, .108, .110), (1.478, .094, .094), (1.476, .076, .078)))]
    t.part.loft(rows, color, caps=(False, False), colors=lambda i, j: stripe if i in (1, 4) else None)
    x, low = tail
    spots = [t.front(x * .5, 1.375, .030)[0], t.front(x * .8, 1.330, .020)[0], t.front(x, 1.250, .014)[0], t.front(x + .006, low + .045, .014)[0], t.front(x + .006, low, .016)[0]]
    t.part.loft([[q + V((-k, .004, 0)), q + V((-k * .4, -.010, 0)), q + V((k * .4, -.012, 0)), q + V((k, .004, 0)), q + V((0, .010, 0))] for q, k in zip(spots, (.026, .036, .040, .042, .046))], color,
                colors=lambda i, j: stripe if i == 3 else None)


def hood(t, color, dark):
    """The hood of a jersey, down on the shoulders, and its cord."""
    path = [V(q) for q in ((-.040, -.118, 1.372), (-.074, -.090, 1.404), (-.098, -.020, 1.432), (-.082, .070, 1.432), (0, .112, 1.420), (.082, .070, 1.432), (.098, -.020, 1.432), (.074, -.090, 1.404), (.040, -.118, 1.372))]
    rings = []
    for i, q in enumerate(path):
        k = (.45, .80, 1, 1.25, 1.55, 1.25, 1, .80, .45)[i]
        away = V((q.x, q.y, 0)).normalized()
        rings.append([q + away * a * k + Z * (h * k) for a, h in ((-.022, -.020), (-.020, .016), (-.004, .034), (.022, .022), (.036, -.008), (.022, -.036))])
    t.part.loft(rings, color, colors=lambda i, j: dark if j in (0, 1) else None)
    for s in (1, -1):
        a = t.front(.030 * s, 1.352, .012)[0]
        t.part.sweep([(-.0035, -.0035), (.0035, -.0035), (.0035, .0035), (-.0035, .0035)], [a, t.front(.034 * s, 1.300, .010)[0], t.front(.031 * s, 1.245 + .02 * s, .010)[0]], "white", up=(0, -1, 0))


def pocket(t, color, dark):
    """The one in front of a hoodie, for both hands."""
    t.panel([(-.105, .880), (.105, .880), (.105, .935), (.066, 1.010), (-.066, 1.010), (-.105, .935)], dark, .006)
    t.panel([(-.098, .886), (.098, .886), (.098, .930), (.061, 1.003), (-.061, 1.003), (-.098, .930)], color, .011)


def boots(side, color, sole):
    """Work boots: the father's shoe under a leather shaft."""
    p = shoes(side, {**plain(color, sole, color)})
    joints = [joint(f"{n}.{side}") for n in ("thigh", "shin", "foot")]
    base.limb(p, joints, (0, -1, 0), [(1.60, .058, .062), (1.60, .070, .077), (1.66, .070, .078), (1.80, .064, .072), (1.95, .058, .070)], color, sides=8, caps=(True, True), colors=lambda i, j: sole if i == 1 else None)
    return p


def capelet(color, stripes, clasp=None, low=1.105, wide=1.0):
    """A blanket or a shawl round the shoulders, open in front. Returns the part and its skin."""
    p, n = Part(), 17
    rows = ((1.456, .080, .078), (1.452, .118, .108), (1.440, .184, .128), (1.408, .246, .146), (1.350, .280, .160), (1.270, .302, .172), (1.200, .318, .180), (1.140, .330, .186), (low, .336, .190))
    gap = (30, 30, 24, 17, 13, 12, 13, 15, 17)                              # degrees that stay open on each side of the middle
    rings = []
    for (z, w, d), g in zip(rows, gap):
        ring = []
        for k in range(n):
            a = math.radians(-90 + g + (360 - 2 * g) * k / (n - 1))
            fold = 1 + (.026 if k % 2 else -.026) * smooth(1.40, 1.20, z)
            # Lower behind and over the arms than in front.
            ring.append(V((math.cos(a) * w * wide * fold, .006 + math.sin(a) * d * wide * fold, z - .055 * smooth(1.40, 1.10, z) * max(0, math.sin(a)))))
        rings.append(ring)
    skin = lambda i, j: stripes.get(i)
    p.loft(rings, color, closed=False, caps=(False, False), colors=skin)
    p.loft([[q - V((q.x, q.y, 0)).normalized() * .008 for q in ring] for ring in rings], color, closed=False, caps=(False, False), colors=skin)
    for side in (0, -1):                                                    # its edges in front
        p.loft([[r[side], r[side] - V((r[side].x, r[side].y, 0)).normalized() * .008] for r in rings], color, closed=False, caps=(False, False), colors=skin)
    if clasp:
        for z in (1.395, 1.375):
            p.box((.120 if z > 1.38 else .020, .014, .012 if z > 1.38 else .026), (0, -.140 if z > 1.38 else -.146, z), clasp, .004)

    def weigh(q):
        arm = smooth(.115, .215, abs(q.x)) * smooth(1.43, 1.35, q.z) * .82
        out = {k: v * (1 - arm) for k, v in padre.skin_torso(V((q.x * .5, q.y, max(q.z, 1.21)))).items()}
        out["upper_arm.l" if q.x > 0 else "upper_arm.r"] = out.get("upper_arm.l" if q.x > 0 else "upper_arm.r", 0) + arm
        return out
    return p, weigh


# -- heads -----------------------------------------------------------------------------------------
def beanie(f, color, rim, light=None, low=0.0):
    """A knitted cap with its edge turned up."""
    edge = [z - low for z in (.206, .200, .180, .150, .122, .104, .098)]
    f.dome(edge, 1.13, color, light, .036, rim, (0, .22, .30, .62, 1), .55, colors=lambda i, j: rim if i <= 2 else light if light and (i + j) % 3 == 0 else None)


def shut(f, size=1.0):
    """Eyes that sleep: a full lid, and lashes that hang."""
    for s in (1, -1):
        c = V((.0415 * s * f.k[0], -.0822, .147 * f.k[4]))
        out = V((.28 * s, -1, 0)).normalized()
        across = V((-out.y, out.x, 0))
        w, h = .0178 * size, .0115 * size
        ring = lambda rw, rh, o: [c + out * o + across * (rw * math.cos(math.tau * (i + .5) / 8)) + Z * (rh * math.sin(math.tau * (i + .5) / 8)) for i in range(8)]
        f.part.loft([ring(w * 1.16, h * 1.16, -.006), ring(w * 1.02, h, .0030), ring(w * .62, h * .55, .0066)], f.skin, colors=lambda i, j: f.dark if j in (1, 2) and i == 0 else None)
        rings = []
        for t in (-1.08, -.6, 0, .6, 1.08):
            q = c + across * (w * t) + Z * (-h * (.30 + .52 * (1 - t * t))) + out * (.0058 - .0050 * abs(t) ** 2)
            rings.append([q + Z * .0013 - out * .006, q + Z * .0013 + out * .0016, q - Z * .0016 + out * .0020, q - Z * .0016 - out * .006])
        f.part.loft(rings, "ink")


def crown(f, color, light, z=.196, size=.0195):
    """A plait laid round the head."""
    loop = [f.at(j, z + (.030 if j in (0, 1, 11) else .012 if j in (2, 10) else -.012 if j in (5, 6, 7) else 0)) for j in range(12)]
    pts = []
    for a, b in zip(loop, loop[1:] + loop[:1]):
        pts += [a, (a + b) / 2]
    middle = V((0, .004, z + .01))
    rings = []
    for i, q in enumerate(pts):
        d = (pts[(i + 1) % 24] - pts[i - 1]).normalized()
        away = (q - middle).normalized()
        r = size * (1.10 if i % 2 else .86)
        rings.append(base.section(q + away * .008, d, away, r * 1.1, r * .80, 6, twist=0))
    f.part.loft(rings + rings[:1], color, caps=(False, False), colors=lambda i, j: light if (i // 2 + j) % 3 == 0 else None)


def curls(f, dark, light, seed, spots, size=1.0):
    """Hair of loose balls, as on dona Rosa but anybody's."""
    rng = random.Random(seed)
    for j, z, r in spots:
        q = f.at(j, z)
        c = V((q.x * 1.12, (q.y - .006) * 1.12 + .006, q.z + (.012 if z > .2 else 0)))
        r *= size
        f.part.lathe([(r * .80, -r * .5), (r, r * .05), (r * .60, r * .62), (0, r * .78)], 6, c, dark, phase=rng.random(), colors=[dark, dark, light if rng.random() < .5 else dark],
                     turn=(c - V((0, .01, .12))).to_track_quat("Z", "Y").to_matrix())


def grown(f, color, light=None, long=1.0):
    """A beard of three weeks: over the jaw, from ear to ear, and on the lip."""
    rows = []
    for z, k in ((.104, 1.015), (.088, 1.07), (.050, 1.10), (.012, 1.12), (-.016 * long, .96)):
        row = []
        for j in (3, 2, 1, 0, 11, 10, 9):
            free = z > .08 and j in (1, 0, 11)                              # the mouth stays free
            q = f.at(j, max(.0, (.046 if free and z < .10 else .040 if free else z)))
            row.append(V((q.x * k, (q.y - .006) * k + .006, (.050 if free and z < .10 else .046 if free else z) * f.k[4])))
        rows.append(row)
    f.part.loft(rows, color, closed=False, caps=(False, False), colors=lambda i, j: light if light and (i * 3 + j) % 4 == 0 else None)
    f.moustache(color, light, .66, .75)


def headphones(f, color, pad):
    """From ear to ear over the crown."""
    p, k = f.part, f.k[0]
    arc = [V((math.sin(math.radians(a)) * .101 * k, .006, .142 + math.cos(math.radians(a)) * .140)) for a in range(-90, 91, 20)]
    p.sweep([(-.012, -.003), (.012, -.003), (.012, .004), (-.012, .004)], arc, color, up=(0, 0, 1))
    for s in (1, -1):
        at = V((.090 * s * k, .008, .136))
        turn = Matrix.Rotation(math.radians(90 * s), 3, "Y")
        p.lathe([(.030, -.010), (.036, -.004), (.036, .012), (.028, .020), (0, .021)], 9, at, color, turn=turn, colors=[pad, pad, color, color])


# -- things in a hand ----------------------------------------------------------------------------------
def held(side):
    """The palm as a place: X along the fingers, Z out of the palm."""
    d, palm = (V(q) for q in lucia.rest_hand(side))
    d.normalize()
    out = (palm - d * palm.dot(d)).normalized()
    across = out.cross(d)
    m = Matrix((d, across, out)).transposed().to_4x4()
    m.translation = joint(f"hand.{side}") + d * .066 + out * .020
    return m


def hold(who, side, name, make):
    m = held(side)
    raw = Part()
    make(raw)
    p = Part()
    p.add(raw, m)
    who.hang(p, name, f"hand.{side}", m.translation)


def notebook(p):
    turn = Matrix.Rotation(math.radians(8), 3, "Z")
    p.box((.150, .200, .010), (.012, 0, .014), "zocalo_red", .002, turn=turn)
    p.box((.142, .096, .008), (.012, -.049, .022), "white", .001, turn=turn)
    p.box((.142, .096, .008), (.012, .049, .022), "paper", .001, turn=turn)
    for s in (-1, 1):
        for k in range(5):
            p.box((.003, .070 if k < 4 else .040, .001), turn @ V((-.040 + .022 * k + .012, .049 * s, .0268)), "humo", 0, turn=turn)


def pencil(p):
    way = V((.62, .20, .60)).normalized()
    p.lathe([(0, -.052), (.0040, -.040), (.0042, .076), (.0042, .088)], 6, (.030, .012, .012), "yellow", colors=["ink", "yellow", "coral"], turn=(-way).to_track_quat("Z", "Y").to_matrix())


# -- El Centro: the church ---------------------------------------------------------------------------------
def senora_velas():
    """She keeps the table of the church: the plait round her head, a mustard shawl, a long green skirt."""
    who = Person("senora_velas", .91)
    f = Face("copper", width=1.02, jaw=1.03, cheek=.060, tall=.975)
    f.nose(1.10, .90, .002)
    f.eyes(1.06, lid=.32, smile=.55)
    f.brows("hair_grey", .80, .002, 1.0, .08)
    f.smile(.0050, "clay", .030, .95, .0560)
    f.lines(1.0, .037)
    f.ears("yellow")
    parted(f, "hair_grey", "stone_lt", "copper_dk", seed=9)
    crown(f, "hair_grey", "stone_lt")
    who.head(f)
    t = top("wall_white", "wall_white_dk", .94, 1.02, belly=.030, bust=.034, hem=.880, ease=.004)
    turtleneck(t, "wall_white", "wall_white_dk", .92)
    for z in (1.12, 1.18, 1.24, 1.30):
        t.sew((.014, .010, .014), 0, z, "coral", .003, .004)
    who.wear(t.part, padre.skin_torso)
    who.wear(vecinos.skirt([(1.045, .178, .158), (1.015, .182, .164), (.92, .196, .176), (.78, .208, .184), (.60, .220, .206), (.36, .232, .230), (.30, .234, .232)], "pino", "pino_dk", "coral_dk", 16, .040, "pino_dk", belly=.022), vecinos.skin_skirt)
    who.wear(*capelet("trigo", {1: "trigo_dk", 6: "coral_dk", 7: "wool_lt"}, "wood"))
    who.arms("wall_white", "wall_white_dk", "copper", .92, scale=1.0, seed=3)
    who.legs(vecinos.stockings, "wool_dk", "wood_dk", 1.12)
    who.shoes(shoes, plain("wood_dk", "ink", "wood"))
    return who


def abuelo_banca():
    """An old man at the candles: knitted cap, white stubble, a scarf, a coat that was good once."""
    who = Person("abuelo_banca", .95)
    f = Face("honey", width=.97, jaw=.97, cheek=-.025, chin=.005, tall=1.03, beard="ash_lt", socket=True)
    f.nose(1.16, 1.12, .006)
    f.eyes(.98, lid=.46, smile=.4)
    f.brows("white_dk", 1.25, .000, .8, .12)
    f.smile(-.0010, "clay", .029, .80, .0540)
    f.lines(1.0, .034)
    f.ears()
    f.fringe_of_hair("white_dk", "hair_grey", 1.04, .150)
    beanie(f, "coral", "coral_dk", None, .004)
    who.head(f)
    t = top("humo", "humo_dk", 1.02, 1.02, hem=.785, ease=.014)
    for s in (1, -1):                                                       # lapels
        t.panel([(.012 * s, 1.170), (.070 * s, 1.300), (.090 * s, 1.345), (.050 * s, 1.392), (.024 * s, 1.360)][::s], "humo_dk", .012)
        t.sew((.100, .016, .020), .106 * s, .985, "humo_dk", .003, .002)
    t.placket("humo_dk", 0, .012, high=1.180, buttons="ink", spots=(.880, .980, 1.080), lift=.007)
    scarf(t, "cielo", "white", (.036, 1.200))
    who.wear(t.part, padre.skin_torso)
    who.arms("humo", "humo_dk", "honey", 1.02, seed=12)
    who.legs(trousers, "wood_lt", "wood", None, .92)
    who.shoes(shoes, plain("shoe", "ink", "shoe"))
    who.pelvis("wood_lt")
    return who


# -- those who sleep ----------------------------------------------------------------------------------------
def tucked(who, stripes, edge=.265, hump=1.0, seed=1):
    """Lay a blanket over somebody as they lie, and leave out what nobody sees.

    A second body is built and put to sleep; the blanket falls on it from above, no steeper
    than wool falls, and every corner of it is then carried back to where the bones of a
    standing body want it."""
    body = who()
    for side in SIDES:
        body.wear(trousers(side, "humo", "humo", None, .9), (lambda s: lambda q: padre.along(s, q, ("thigh", "shin"), (.075,)))(side))
        body.wear(shoes(side, plain("ink", "ink")), padre.skin_shoe(side))
    body.pelvis("humo")
    rig, out = body.build()
    lucia.animate(rig, {"sleep": oficios.CLIPS["sleep"]}, step=oficios.STEP, lag=False)
    bpy.context.scene.frame_set(120)
    graph = bpy.context.evaluated_depsgraph_get()
    points, head = [], []
    for obj in out.values():
        made = obj.evaluated_get(graph)
        mesh = made.to_mesh()
        there = rig.matrix_world.inverted() @ made.matrix_world
        group = {g.index: g.name for g in obj.vertex_groups}
        for v in mesh.vertices:
            q = there @ v.co
            names = {group[g.group]: g.weight for g in v.groups} if v.groups else {}
            (head if names.get("head", 0) > .5 else points).append(q)
        made.to_mesh_clear()
    turned = {b.name: b.matrix @ b.bone.matrix_local.inverted() for b in rig.pose.bones}
    print("LIES head", *(round(f(q[i] for q in head) * rig.scale[0], 3) for i in range(3) for f in (min, max)), "body", *(round(f(q[i] for q in points) * rig.scale[0], 3) for i in range(3) for f in (min, max)))
    for obj in [*out.values(), rig]:
        bpy.data.objects.remove(obj, do_unlink=True)
    for action in list(bpy.data.actions):
        bpy.data.actions.remove(action)

    k = 1 / body.scale
    rng = random.Random(seed)
    step, foot = .078, -1.02                                                # metres before the scale of the body
    xs = [edge * k - step * i for i in range(int((edge * k - foot * k) / step) + 1)]
    wide = .53 * k
    ys = [-wide + 2 * wide * i / 15 for i in range(16)]
    middle = -.02
    lying = [q for q in points if q.x < edge * k + .05]

    def high(x, y):
        over = max(abs(y) - .445 * k, foot * k + .10 - x, 0)
        floor = (.102 - min(.17, over * 2.2)) * k if over else .102 * k
        return max(floor, max((q.z * hump + .032 - 1.25 * max(0, math.hypot(q.x - x, q.y - y - middle) - .035) for q in lying), default=0))
    grid = [[V((x + rng.uniform(-.008, .008), y + middle, high(x, y + middle) + rng.uniform(0, .006))) for y in ys] for x in xs]
    # Soften it once: wool does not follow every finger.
    soft = [[(V((q.x, q.y, (q.z * 2 + sum(grid[a][b].z for a, b in near) / len(near)) / 3)) if (near := [(a, b) for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < len(xs) and 0 <= b < len(ys)]) else q) for j, q in enumerate(row)] for i, row in enumerate(grid)]
    blend = lambda x: smooth(-.10, .16, x)
    known, rest = [], []

    def home(q):
        c = blend(q.x)
        m = turned["hips"] * (1 - c) + turned["chest"] * c
        r = m.inverted() @ q
        known.append(c)
        rest.append(r)
        return r
    part = Part()
    rows = [[home(q) for q in row] for row in soft]
    colour = lambda i, j: stripes(i, j)
    part.loft(rows, "wool", closed=False, caps=(False, False), colors=colour)
    # Its near edge is turned over, so that it is thick where one looks at it.
    # From there it falls inside, against the shoulders: nobody looks into a tent.
    lip = [[home(q + V((dx, 0, dz))) for q in soft[0]] for dx, dz in ((0, 0), (.022, .012), (.026, -.012), (.004, -.030))]
    lip.append([home(V((q.x - .050, q.y, max(.020, min(q.z - .05, q.z * .45))))) for q in soft[0]])
    lip.append([home(V((q.x - .075, q.y, .004))) for q in soft[0]])
    part.loft(lip, "wool", closed=False, caps=(False, False), colors=lambda i, j: stripes(-1 if i < 3 else 1, j))
    tree = KDTree(len(rest))
    for n, q in enumerate(rest):
        tree.insert(q, n)
    tree.balance()

    def weigh(q):
        c = known[tree.find(q)[1]]
        return {"hips": 1 - c, "chest": c}
    person = who()
    person.wear(part, weigh)
    return person


def durmiente():
    """Asleep in the church under a striped blanket: a man of thirty with a beard, in all his clothes."""
    def who():
        who = Person("durmiente", .98)
        f = Face("honey", width=1.0, jaw=1.0, cheek=.010)
        f.nose(1.04, .96)
        shut(f)
        f.brows("hair", 1.0, .001, .9, .03)
        f.smile(-.0010, "lips", .028, .9)
        grown(f, "hair", "hair_lt")
        f.ears()
        f.crop("hair", "hair_lt", (.210, .206, .186, .140, .120, .078, .066), 1.07, 1.13, .026, seed=14, share=.12)
        f.locks("hair", "hair_lt", ((.030, -.066, .262, .020, -.036, -.006, .026), (-.010, -.070, .266, -.010, -.040, .000, .028), (-.044, -.040, .262, -.034, -.022, .000, .026)))
        who.head(f)
        t = top("pino", "pino_dk", .98, .96)
        hood(t, "pino", "pino_dk")
        who.wear(t.part, padre.skin_torso)
        who.arms("pino", "pino_dk", "honey", .98, scale=1.06)
        return who
    red = {-1: "wool_lt", 0: "wool_red", 1: "wool_red", 2: "wool_lt", 6: "wool", 7: "wool_dk", 8: "wool"}
    return tucked(who, lambda i, j: red.get(i if i < 3 else 6 + (i - 3) % 3 if (i - 3) % 6 < 3 else 1, "wool_red"), seed=3)


def durmiente_b():
    """Asleep in the refuge after a night of guard: a young woman, a plait and a blue blanket."""
    def who():
        who = Person("durmiente_b", .93)
        f = Face("ivory", width=.95, jaw=.90, cheek=.040, tall=.97)
        f.nose(.84, .76)
        shut(f, 1.12)
        f.brows("chestnut", .66, .003, 1.1, .08)
        f.smile(.0010, "lips", .024, 1.15)
        f.ears("yellow")
        parted(f, "chestnut", "chestnut_lt", "ivory_dk", seed=11)
        strand(f, ((-.066, .070, .110), (-.092, .062, .050), (-.104, .030, -.010), (-.108, -.010, -.050), (-.110, -.040, -.080)), (.026, .024, .022, .018, .004), "chestnut", "chestnut_lt")
        who.head(f)
        t = top("trigo", "trigo_dk", .92, .94, bust=.022)
        crew(t, "trigo_dk")
        who.wear(t.part, padre.skin_torso)
        who.arms("trigo", "trigo_dk", "ivory", .90, scale=.98)
        return who
    blue = ("blue_wood", "blue_wood", "blue_wood_dk", "cielo")
    return tucked(who, lambda i, j: "cielo" if i < 0 else blue[(i // 2 + j // 2) % 2] if i % 4 else "cielo", seed=5)


# -- Hayuelos: the refuge --------------------------------------------------------------------------------------
def centinela():
    """She guards the inspection: a vest that is seen from afar, a truncheon, the hair tied back."""
    who = Person("centinela", .97)
    f = Face("cocoa", width=.98, jaw=.94, cheek=.030)
    f.nose(1.18, .84)
    f.eyes(1.20, lid=.28, smile=.15, lash=1.1)
    f.brows("ink", .70, .001, .9, -.03)
    f.smile(-.0015, "lips_dk", .028, 1.25)
    f.ears("yellow")
    f.crop("ink", "hair", (.214, .204, .172, .146, .116, .076, .066), 1.035, 1.06, .012, seed=6, share=.16)
    # All of it gathered high behind, in one round puff.
    lean = Matrix.Rotation(math.radians(-34), 3, "X")
    f.part.lathe([(.034, -.034), (.056, -.018), (.062, .008), (.050, .034), (.026, .050), (0, .053)], 9, (0, .082, .290), "ink", colors=["ink", "hair", "ink", "hair", "ink"], turn=lean)
    f.part.lathe([(.034, -.009), (.040, 0), (.034, .009)], 9, (0, .060, .254), "coral", turn=lean)
    who.head(f)
    t = top("ciruela", "ciruela_dk", .96, .94, bust=.026, hem=.790)
    hood(t, "ciruela", "ciruela_dk")
    who.wear(t.part, padre.skin_torso)
    # The vest over it, with its two bands, open at the neck.
    outline = cut(.99, 1.00, bust=.028)
    rows = [(z, *(lambda q: (q[0] + g, q[1] + g, q[2]))(between(outline, z))) for z, g in ((.850, .004), (.852, .014), (.950, .016), (.985, .018), (1.045, .018), (1.095, .018), (1.130, .018), (1.190, .018), (1.215, .016), (1.300, .012), (1.366, .012), (1.400, .012))]
    v = Trunk(rows, "lima", lambda i, j: "chrome" if i in (3, 6) else None, "lima")
    v.placket("humo_dk", 0, .006, high=1.330, lift=.004)
    for s in (1, -1):
        v.panel([(.004 * s, 1.300), (.052 * s, 1.392), (.010 * s, 1.396)][::s], "ciruela", .003)
        v.sew((.030, .010, .150), .096 * s, 1.300, "chrome", .002)
    who.wear(v.part, padre.skin_torso)
    # A belt with the truncheon and a radio.
    b = Part()
    waist = lambda z, k: t.ring(z, .196 * k, .152 * k, .004)
    b.loft([waist(.862, .99), waist(.863, 1.05), waist(.902, 1.04), waist(.903, .98)], "ink", caps=(False, False))
    b.lathe([(.015, -.40), (.018, -.38), (.018, -.06), (.014, -.05), (.014, .085), (.018, .095), (0, .100)], 7, (-.222, .020, .905), "wood_dk", colors=["wood", "wood_dk", "wood_dk", "ink", "ink", "ink"], turn=Matrix.Rotation(math.radians(-6), 3, "Y"))
    b.box((.036, .048, .105), (.212, -.020, .900), "iron", .007)
    b.lathe([(.006, 0), (.005, .09), (0, .092)], 6, (.212, -.004, .950), "ink")
    who.wear(b, lambda q: {"hips": 1})
    for side in SIDES:
        who.wear(sleeve(side, "ciruela", "ciruela_dk", "cocoa", .95, scale=1.04), padre.skin_arm(side))
    who.legs(trousers, "iron_lt", "iron", None, .95)
    who.shoes(boots, "ink", "iron")
    who.pelvis("iron_lt")
    return who


def libreta():
    """He writes down what everybody brings: bald, glasses, a sleeveless jersey over the shirt of an office."""
    who = Person("libreta", .97)
    f = Face("ivory", width=1.03, jaw=1.02, cheek=.040, tall=1.0)
    f.nose(1.12, 1.02, .003)
    f.eyes(1.02, lid=.30, smile=.45)
    f.brows("chestnut", .85, .004, 1.0, .12)
    f.smile(.0010, "clay", .031, .95, .0560)
    f.lines(.8, .038)
    f.ears()
    f.fringe_of_hair("chestnut", "ash", 1.05, .168)
    f.glasses("humo_dk", .0262, .0190, True)
    who.head(f)

    def bands(i, j):
        return "ciruela" if i == 5 else "white" if i in (4, 6) else None
    t = top("trigo", "trigo_dk", 1.02, 1.10, belly=.052, hem=.830, colors=bands)
    t.neckline("white", [(-.058, 1.415), (0, 1.262), (.058, 1.415)], .004)
    t.collar("white", None, 1.15, .022, 1.352)
    knot = [[t.front(x, z, l)[0] for x, l in ((-w, .006), (0, .013), (w, .006))] for z, w in ((1.392, .013), (1.372, .009), (1.330, .015), (1.285, .017))]
    t.part.loft(knot, "ciruela", closed=False)
    who.wear(t.part, padre.skin_torso)
    who.arms("white", "white_dk", "ivory", .96, seed=8)
    who.legs(trousers, "wood", "wood_dk", None, 1.0)
    who.shoes(shoes, plain("shoe", "ink", "shoe"))
    who.pelvis("wood")
    hold(who, "l", "cuaderno", notebook)
    hold(who, "r", "lapiz", pencil)
    return who


def cocinero():
    """He feeds forty-three: broad, a red kerchief on the head, rolled sleeves, a stained apron, the ladle."""
    who = Person("cocinero", 1.0)
    f = Face("copper", width=1.08, jaw=1.10, cheek=.075, tall=.985)
    f.nose(1.30, .92, .002)
    f.eyes(1.02, lid=.28, smile=.8)
    f.brows("hair", 1.25, .002, 1.0, .02)
    f.smile(.0050, "clay", .032, 1.05, .0560)
    grown(f, "hair", "hair_lt", 1.3)
    f.ears()
    f.fringe_of_hair("hair", "hair_lt", 1.04, .160)
    # The kerchief, knotted behind.
    f.dome((.214, .206, .184, .160, .148, .140, .136), 1.10, "wool_red", None, .022, "canvas_red", (0, .30, .62, 1), .60, colors=lambda i, j: "white" if i in (2, 3) and (i + j) % 3 == 0 else "canvas_red" if i == 0 else None)
    for s in (1, -1):
        f.part.loft([[V((0, .122, .150)), V((.006 * s, .128, .140)), V((0, .124, .130))], [V((.030 * s, .150, .128)), V((.040 * s, .150, .098)), V((.018 * s, .154, .100))]], "canvas_red")
    who.head(f)
    t = top("cielo", "wall_blue", 1.10, 1.22, belly=.088, hem=.800, ease=.004)
    crew(t, "wall_blue", 1.05)
    who.wear(t.part, padre.skin_torso)
    # The apron: a bib, its strap round the neck and the strings behind.
    rows = []
    for z, w, d, span in ((1.300, .150, .160, 30), (1.220, .196, .182, 36), (1.110, .214, .236, 50), (1.000, .220, .258, 58), (.900, .226, .246, 62), (.780, .232, .226, 62), (.640, .230, .222, 60), (.590, .230, .222, 56)):
        rows.append([V((math.sin(math.radians(span * k)) * w, .004 - math.cos(math.radians(span * k)) * d, z)) for k in (-1, -.6, -.2, .2, .6, 1)])
    p = Part()
    p.loft([row + [q + V((0, .010, 0)) for q in row[::-1]] for row in rows], "apron", colors=lambda i, j: "shirt_dk" if j >= 5 else "trigo_dk" if (i, j) in ((3, 1), (4, 2)) else "adobe" if (i, j) == (2, 3) else None)
    p.box((.170, .014, .100), (0, -.232, .800), "wall_white_dk", .004, turn=Matrix.Rotation(math.radians(-6), 3, "X"))
    for s in (1, -1):
        strap = [rows[0][0 if s < 0 else -1] + V((-.012 * s, -.004, -.006)), t.front(.076 * s, 1.350, .012)[0], V((.088 * s, -.050, 1.428)), V((.080 * s, .040, 1.446)), V((.0, .086, 1.440))]
        p.sweep([(-.010, -.004), (.010, -.004), (.010, .004), (-.010, .004)], strap, "apron", up=(s, 0, .5))
    p.loft([t.ring(z, .197 * k, .176 * k, .070) for z, k in ((.985, 1.02), (.986, 1.07), (1.012, 1.07), (1.013, 1.02))], "wall_white_dk", caps=(False, False))
    who.wear(p, lambda q: vecinos.skin_skirt(q) if q.z < 1.0 else padre.skin_torso(q))
    for side in SIDES:
        who.wear(pushed(side, "cielo", "wall_blue", "copper", 1.06, None, 1.14), padre.skin_arm(side))
    who.legs(trousers, "iron_lt", "iron", None, 1.04)
    who.shoes(shoes, plain("white", "white_dk", "white"))
    who.pelvis("iron_lt")

    def ladle(p):
        base.limb(p, (V((.012, -.150, .016)), V((.010, .120, .016)), V((.006, .400, .010))), (0, 0, 1), [(0, .007, .005), (1, .007, .005), (2, .006, .005)], "steel_dk", sides=6, caps=(True, True))
        p.lathe([(0, -.022), (.030, -.016), (.044, .006), (.040, .008), (.026, -.010), (0, -.014)], 9, (.006, .420, .018), "steel", colors=["steel_dk", "steel", "steel", "steel_dk", "steel_dk"], turn=Matrix.Rotation(math.radians(-70), 3, "X"))
    hold(who, "r", "cucharon", ladle)
    return who


def costurera():
    """She mends for everybody: a cloud of hair with a band, a coral jersey, somebody else's shirt on the lap."""
    who = Person("costurera", .94)
    f = Face("cocoa", width=.96, jaw=.90, cheek=.040, tall=.97)
    f.nose(1.10, .78)
    f.eyes(1.20, lid=.22, smile=.4, lash=1.0)
    f.brows("ink", .70, .003, 1.1, .06)
    f.smile(.0040, "lips_dk", .027, 1.35)
    f.ears("trigo")
    f.crop("ink", "hair", (.208, .200, .174, .150, .110, .080, .074), 1.09, 1.14, .030, seed=2, share=.2)
    curls(f, "ink", "hair", 7, ((0, .238, .034), (1, .232, .036), (11, .232, .036), (2, .208, .040), (10, .208, .040), (3, .176, .042), (9, .176, .042), (4, .206, .046), (8, .206, .046), (4, .136, .044), (8, .136, .044), (5, .176, .050), (7, .176, .050), (5, .112, .042), (7, .112, .042), (6, .150, .050), (6, .214, .046)), 1.06)
    for x, y in ((-.040, .010), (0, -.030), (.040, .010), (0, .045)):
        f.part.lathe([(0, -.026), (.030, -.014), (.036, .006), (.018, .026), (0, .029)], 6, (x, y, .282), "ink" if y else "hair")
    f.dome((.226, .220, .200, .186, .190, .196, .196), 1.155, "trigo", None, 0, "trigo_dk", (0, .16), .96, colors=lambda i, j: "trigo_dk" if i == 0 else None)
    who.head(f)
    t = top("coral", "coral_dk", .93, .94, bust=.026, hem=.800, waist=.02, colors=lambda i, j: "white" if i == 7 and j % 2 else "white" if i == 8 and not j % 2 else None)
    crew(t, "coral_dk")
    who.wear(t.part, padre.skin_torso)
    who.arms("coral", "coral_dk", "cocoa", .90, scale=.98)
    who.legs(trousers, "blue_wood", "blue_wood_dk", "blue_wood_lt", .93)
    who.shoes(shoes, plain("white", "white_dk", "coral"))
    who.pelvis("blue_wood")

    def shirt(p):
        # A shirt that hangs from the left hand over the knees, with a patch on it.
        rng = random.Random(4)
        rows = []
        for x, w, z in ((.075, .060, .006), (.050, .105, .020), (.000, .135, .026), (-.050, .150, .018), (-.110, .155, -.004), (-.165, .140, -.030)):
            rows.append([V((x + rng.uniform(-.008, .008), w * k, z + (.010 if n % 2 else -.004) - .030 * k * k)) for n, k in enumerate((-1, -.66, -.33, 0, .33, .66, 1))])
        p.loft([row + [q + V((0, 0, -.007)) for q in row[::-1]] for row in rows], "wool_lt", colors=lambda i, j: "pino" if i in (1, 2) and j in (2, 3) else "curtain" if j > 6 or (i + j) % 5 == 0 else None)
    hold(who, "l", "camisa", shirt)

    def needle(p):
        p.box((.044, .0030, .0030), (.092, .010, .020), "chrome")
    hold(who, "r", "aguja", needle)
    return who


def aguatero():
    """Next in the line for water: seventeen, a green hoodie too big for him, tracksuit trousers."""
    who = Person("aguatero", .97)
    f = Face("honey", width=.96, jaw=.92, cheek=.010, tall=.985)
    f.nose(1.0, .92, .001)
    f.eyes(1.14, lid=.28, smile=.35)
    f.brows("hair", 1.10, .001, .9, .04)
    f.smile(.0010, "lips", .029, 1.05)
    f.ears()
    # Short at the sides, long and combed over on top.
    f.crop("hair", "hair_lt", (.212, .206, .190, .150, .132, .100, .090), 1.02, 1.05, .010, seed=4, share=.10)
    f.locks("hair", "hair_lt", ((.040, -.044, .246, .030, -.044, -.020, .034), (.004, -.052, .250, .022, -.050, -.014, .036), (-.034, -.042, .246, .012, -.048, -.012, .034), (.026, .004, .258, .038, -.034, -.012, .040), (-.022, .010, .258, .030, -.036, -.006, .040), (.004, .052, .250, .030, -.030, .004, .038)))
    who.head(f)
    t = top("pino", "pino_dk", 1.02, 1.00, hem=.765, ease=.018)
    hood(t, "pino", "pino_dk")
    pocket(t, "pino", "pino_dk")
    who.wear(t.part, padre.skin_torso)
    who.arms("pino", "pino_dk", "honey", 1.04, scale=1.08, seed=21)
    for side, s in SIDES.items():
        p = trousers(side, "humo", "humo_dk", None, .94)
        joints = [joint(f"{n}.{side}") for n in ("thigh", "shin", "foot")]
        for t0, t1 in ((.20, .90), (1.12, 1.76)):                           # a white stripe down each leg
            a, b = (joints[0].lerp(joints[1], t0), joints[0].lerp(joints[1], t1)) if t1 < 1 else (joints[1].lerp(joints[2], t0 - 1), joints[1].lerp(joints[2], t1 - 1))
            w0, w1 = (.0785, .0640) if t1 < 1 else (.0600, .0575)
            p.loft([[q + V((s * w, y, 0)) for w, y in ((r - .010, -.011), (r, -.010), (r, .010), (r - .010, .011))] for q, r in ((a, w0), (a.lerp(b, .5), (w0 + w1) / 2), (b, w1))], "white")
        who.wear(p, (lambda sd: lambda q: padre.along(sd, q, ("thigh", "shin"), (.075,)))(side))
    who.shoes(shoes, {"stone": "coral", "zocalo_red": "white", "paper": "white", "stone_dk": "coral_dk", "canvas": "white", "stone_lt": "white_dk"})
    who.pelvis("humo")
    return who


def mama_bebe():
    """On a bench with a child of four months in a sky-blue blanket: long loose hair, a plum cardigan."""
    who = Person("mama_bebe", .94)
    f = Face("honey", width=.95, jaw=.88, cheek=.036, tall=.965)
    f.nose(.88, .80)
    f.eyes(1.24, lid=.32, smile=.35, lash=.9)
    f.brows("chestnut", .68, .004, 1.0, .20)
    f.smile(.0020, "lips", .025, 1.25)
    f.ears()
    for s in (1, -1):
        stroke(f.part, f.tree, [(s * x, z, h) for x, z, h in ((.026, .1235, .0009), (.040, .1180, .0018), (.056, .1230, .0008))], "honey_dk", .0004, .0007)
    parted(f, "chestnut", "chestnut_lt", "honey_dk", seed=17)
    # Behind the shoulders, and a lock at each side.
    rows = []
    for z, w, y, d in ((.130, .092, .040, .080), (.070, .090, .044, .076), (.010, .088, .052, .064), (-.050, .086, .062, .050), (-.105, .072, .070, .036), (-.140, .040, .074, .018)):
        rows.append(base.section((0, y, z), (0, 0, 1), (0, -1, 0), w, d, 10, warp=(1, .94)))
    f.part.loft(rows, "chestnut", colors=lambda i, j: "chestnut_lt" if (i + j) % 4 == 0 else None)
    strand(f, ((.076, -.040, .160), (.090, -.040, .100), (.088, -.040, .040), (.080, -.046, -.010), (.076, -.050, -.040)), (.015, .017, .015, .011, .002), "chestnut", "chestnut_lt")
    who.head(f)
    t = top("ciruela", "ciruela_dk", .92, .94, bust=.030, hem=.800)
    t.neckline("wall_white", [(-.048, 1.415), (0, 1.285), (.048, 1.415)], .004)
    t.collar("ciruela_dk", None, .95, .016, 1.335)
    t.placket("ciruela_dk", 0, .010, high=1.300, buttons="wool_lt", spots=(.880, .980, 1.080, 1.180))
    who.wear(t.part, padre.skin_torso)
    # The child, on the chest bone, so that both rock together.
    p = Part()
    at, along = V((.020, -.232, 1.180)), V((1, .10, .22)).normalized()
    sizes = ((-.215, .020, .018), (-.195, .050, .044), (-.120, .068, .062), (-.030, .076, .070), (.050, .076, .070), (.090, .070, .064), (.110, .064, .060))
    p.loft([base.section(at + along * x, along, (0, -.3, 1), w, d, 9, twist=6 * n) for n, (x, w, d) in enumerate(sizes)], "cielo", colors=lambda i, j: "white" if (j == 2 and i > 1) else "wall_blue" if (i + j) % 5 == 0 else None)
    c = at + along * .150 + V((0, -.008, .016))
    p.lathe([(0, -.054), (.036, -.044), (.053, -.012), (.052, .018), (.034, .044), (0, .053)], 9, c, "honey", turn=along.to_track_quat("Z", "Y").to_matrix(), colors=["honey", "honey", "honey", "chestnut", "chestnut"])
    p.loft([base.section(at + along * x, along, (0, -.3, 1), w, d, 9) for x, w, d in ((.085, .066, .062), (.120, .074, .072), (.160, .070, .068), (.205, .044, .046), (.216, .012, .012))][:4], "wall_blue", caps=(False, True),
           colors=lambda i, j: "honey" if j in (0, 1, 2) and i in (0, 1) else "cielo" if j in (0, 1, 2) else None)
    # Its face looks up at hers: two shut eyes.
    up = (V((0, -.30, 1)) - along * V((0, -.30, 1)).dot(along)).normalized()
    side = along.cross(up)
    for s in (1, -1):
        q = c + up * .0555 + side * .019 * s + along * .004
        p.box((.004, .013, .002), q, "chestnut", 0, turn=Matrix((along, side, up)).transposed())
    who.wear(p, lambda q: {"chest": 1})
    who.arms("ciruela", "ciruela_dk", "honey", .90, scale=.98)
    who.legs(trousers, "blue_wood_dk", "wool_blue", None, .92)
    who.shoes(shoes, plain("wood_lt", "wool_lt", "wood"))
    who.pelvis("blue_wood_dk")
    return who


def radista():
    """He listens twice a day: headphones, thin, hair that has not been cut, a blue jacket with a zip."""
    who = Person("radista", 1.01)
    f = Face("honey", width=.95, jaw=.94, cheek=-.012, chin=.004, tall=1.03)
    f.nose(1.02, 1.08, .003)
    f.eyes(1.04, lid=.38, smile=.2)
    f.brows("chestnut", 1.05, .000, .8, .05)
    f.smile(-.0005, "lips", .028, .95)
    grown(f, "chestnut", "chestnut_lt", .8)
    f.ears()
    f.crop("chestnut", "chestnut_lt", (.212, .200, .168, .110, .100, .050, .034), 1.08, 1.11, .024, seed=23, share=.16)
    f.locks("chestnut", "chestnut_lt", ((.044, -.070, .240, .022, -.018, -.038, .024), (-.020, -.080, .252, -.024, -.024, -.026, .026), (.010, -.078, .256, .014, -.030, -.020, .026)))
    headphones(f, "iron", "ink")
    who.head(f)
    t = top("wall_blue", "wall_blue_dk", .96, .92, hem=.800, ease=.012, colors=lambda i, j: "trigo" if i == 8 else None)
    t.placket("wall_blue_dk", 0, .010, high=1.372, lift=.006)
    t.placket("chrome", 0, .0035, high=1.372, lift=.009)
    turtleneck(t, "wall_blue", "wall_blue_dk", 1.05)
    who.wear(t.part, padre.skin_torso)
    who.arms("wall_blue", "wall_blue_dk", "honey", .96, seed=31)
    who.legs(trousers, "wool_blue", "trouser_dk", None, .94)
    who.shoes(shoes, plain("humo", "white", "white"))
    who.pelvis("wool_blue")
    return who


def doctor_rincon():
    """Wounded, on the edge of a bed of his own infirmary: grey beard, square glasses, the white coat open, a bandaged thigh."""
    who = Person("doctor_rincon", 1.0)
    f = Face("ivory", width=.99, jaw=.98, cheek=-.010, chin=.004, tall=1.03)
    f.nose(1.10, 1.12, .004)
    f.eyes(1.02, lid=.40, smile=.25)
    f.brows("hair_grey", 1.20, .000, .9, .10)
    f.smile(-.0015, "clay", .029, .85, .0560)
    f.lines(.9, .036)
    grown(f, "hair_grey", "ash", 1.1)
    f.ears()
    f.crop("ash", "hair_grey", (.232, .218, .176, .128, .112, .062, .054), 1.05, 1.07, .012, seed=19, share=.35)
    f.glasses("ink", .0262, .0190, True)
    who.head(f)
    # The coat over a sky-blue shirt; what shows of the shirt is a tongue down to the belly.
    t = top("white", "white_dk", 1.04, 1.02, belly=.012, hem=.785, ease=.012)
    t.neckline("cielo")
    t.placket("cielo", 0, .040, high=1.402, lift=.003)
    t.collar("white", None, 1.20, .034, 1.330)
    for z in (.94, 1.03, 1.12, 1.21, 1.30):
        t.sew((.010, .008, .010), 0, z, "white", .002, .006)
    for s in (1, -1):
        t.panel([(.042 * s, 1.180), (.076 * s, 1.290), (.094 * s, 1.340), (.062 * s, 1.385), (.046 * s, 1.300)][::s], "white_dk", .010)
        t.sew((.090, .014, .100), .112 * s, .930, "white_dk", .004, .002)
    t.sew((.070, .012, .070), .100, 1.215, "white_dk", .004)
    for x, color in ((.086, "ink"), (.100, "canvas_red")):
        t.sew((.007, .012, .050), x, 1.246, color, .002, .008)
    t.panel([(-.110, 1.010), (-.082, 1.030), (-.066, 1.000), (-.084, .972), (-.108, .980)], "adobe", .003)
    # What he hears with, round the neck.
    path = [V((x, y, z)) for x, y, z in ((-.060, -.150, 1.215), (-.076, -.142, 1.300), (-.090, -.090, 1.400), (-.074, .040, 1.462), (0, .082, 1.468), (.074, .040, 1.462), (.090, -.090, 1.400), (.076, -.142, 1.300), (.050, -.152, 1.230))]
    t.part.sweep([(-.006, 0), (0, -.005), (.006, 0), (0, .005)], path, "ink", up=(0, -.3, 1))
    t.part.lathe([(.016, -.006), (.018, 0), (.014, .008), (0, .009)], 8, (-.060, -.156, 1.205), "chrome", turn=Matrix.Rotation(math.radians(90), 3, "X"))
    who.wear(t.part, padre.skin_torso)
    who.arms("white", "white_dk", "ivory", 1.00, seed=17)
    who.legs(trousers, "humo", "humo_dk", None, .98)
    # The bandage, round the left thigh, and a little of what is under it.
    p = Part()
    joints = [joint(f"{n}.l") for n in ("thigh", "shin", "foot")]
    rng = random.Random(3)
    wraps = []
    for n in range(6):
        u = .36 + .062 * n
        g = .006 if n % 2 else .001
        wraps.append((u, .086 - .010 * n / 5 + g, .098 - .010 * n / 5 + g, [1 + rng.uniform(-.015, .015) for _ in range(8)]))
    base.limb(p, joints, (0, -1, 0), [(wraps[0][0], .060, .070)] + wraps + [(wraps[-1][0], .050, .060)], "white", sides=8, caps=(True, True), colors=lambda i, j: "wool_red" if (i, j) in ((3, 1), (3, 2), (4, 2)) else "coral" if (i, j) in ((2, 2), (4, 1)) else "white_dk" if (i + j) % 3 == 0 else None)
    who.wear(p, lambda q: padre.along("l", q, ("thigh", "shin"), (.075,)))
    who.shoes(shoes, plain("wood_dk", "ink", "wood_dk"))
    who.pelvis("humo")
    return who


# -- San Victorino ------------------------------------------------------------------------------------------------
def vecino_balcon():
    """On his balcony in a yellow raincoat: whoever crosses the square sees him from below."""
    who = Person("vecino_balcon", .98)
    f = Face("copper", width=1.0, jaw=1.0, cheek=.020)
    f.nose(1.18, .96, .002)
    f.eyes(1.06, lid=.26, smile=.3)
    f.brows("hair", 1.10, .002, 1.0, .10)
    f.smile(.0005, "clay", .031, 1.0)
    grown(f, "hair", "hair_lt", .8)
    f.fringe_of_hair("hair", "hair_lt", 1.03, .180)
    # The hood, up: low over the brow and closed under the chin.
    f.dome((.226, .216, .176, .085, .020, -.012, -.020), 1.26, "yellow_lt", None, .030, "yellow_dk", (0, .10, .40, .72, 1), .62, colors=lambda i, j: "yellow_dk" if i <= 1 else "yellow" if (i + j) % 4 == 0 else None)
    who.head(f)
    t = top("yellow_lt", "yellow_dk", 1.04, 1.06, hem=.780, ease=.020, colors=lambda i, j: "yellow" if (i * 2 + j) % 7 == 0 else None)
    t.placket("yellow", 0, .020, high=1.372, buttons="ink", spots=(.880, .990, 1.100, 1.210, 1.320), lift=.008)
    rows = [base.section((0, .006, z), (0, -.10, 1), (0, -1, 0), a, b, 12) for z, a, b in ((1.392, .118, .116), (1.412, .132, .130), (1.452, .122, .122), (1.476, .102, .102), (1.470, .086, .086))]
    t.part.loft(rows, "yellow_lt", caps=(False, False), colors=lambda i, j: "yellow_dk" if i >= 2 else None)
    for s in (1, -1):
        t.sew((.100, .018, .024), .106 * s, .960, "yellow_dk", .003, .002)
    who.wear(t.part, padre.skin_torso)
    who.arms("yellow_lt", "yellow_dk", "copper", 1.06, seed=41)
    who.legs(trousers, "wool_blue", "trouser_dk", None, 1.0)
    who.shoes(shoes, plain("ink", "iron", "ink"))
    who.pelvis("wool_blue")
    return who


VIEWS = {"seat": ((.95, -1.55, 1.30), (0, -.12, .98), 62), "bed": ((.55, -1.60, 1.25), (.05, 0, .12), 45), "pillow": ((.95, -.80, .75), (.42, -.05, .15), 60), "foot": ((-1.7, -.9, 1.1), (0, 0, .1), 45)}
PEOPLE = {f.__name__: f for f in (senora_velas, abuelo_banca, durmiente, centinela, libreta, cocinero, costurera, aguatero, mama_bebe, radista, doctor_rincon, durmiente_b, vecino_balcon)}


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    vecinos.PEOPLE = {**vecinos.PEOPLE, **PEOPLE}
    vecinos.CLIPS, vecinos.STEP = {**vecinos.CLIPS, **oficios.CLIPS}, {**vecinos.STEP, **oficios.STEP}
    vecinos.VIEWS.update(VIEWS)
    if wanted[:1] == ["look"]:
        vecinos.begin = begin
        # On their own the seats of a picture are missing: enough to judge the body.
        vecinos.look(wanted[1], wanted[2:])
    else:
        begin()
        for name in wanted or PEOPLE:
            rig, out = PEOPLE[name]().build()
            print("STATS %-14s" % name, sum(kit.stats([o])[0] for o in out.values()))
            path = lucia.export(name, rig, list(out.values()), animations=False)
            print("EXPORT", path, os.path.getsize(path))
            for obj in [*out.values(), rig]:
                bpy.data.objects.remove(obj, do_unlink=True)
