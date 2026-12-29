"""The people of the street on Day 0, all of them on the father's bones.

One file per person, without clips, and one file with the clips they share. Three
of them wear exactly what their infected selves will wear: don Hernando, the young
man in the yellow shirt and the lady with the handbag.

Run: Blender --background --factory-startup --python vecinos.py [-- NAME... | -- clips | -- look DIR SHOT... | -- preview]
A SHOT is name:clip:frame:view.
"""
import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit
import lucia
import padre
import zombie_ruana as base
import zombies_fondo as distant
from kit import Part
from lucia import Pose, bind, hand, merge, onto, oval, patch, stroke
from padre import SIDES, X, Y, Z, joint, keyed, rot, smooth, swell, wave

V = Vector
FPS = padre.FPS
TONES = {
    "ivory": "E3B892", "ivory_dk": "C8956F", "honey": "CF9C70", "honey_dk": "B27F55", "copper": "A9714B", "copper_dk": "8A5939", "cocoa": "704832", "cocoa_dk": "573625",
    "lips": "B8604F", "lips_dk": "6E3329", "blush": "D9A07C", "white": "F7F3EA", "white_dk": "DDD8CC", "iris": "3E2417",
    "chestnut": "4B3226", "chestnut_lt": "664A3B", "ash": "837B75", "ash_lt": "9C958E", "teal": "2F8F88", "teal_dk": "236E69", "violet": "6A4BA3", "violet_dk": "4F3880",
    "olive": "7C8A4C", "olive_dk": "616D3A", "navy": "2A3D68", "navy_dk": "1D2B4B", "navy_lt": "3B5286", "magenta": "C8407E", "magenta_dk": "9E2F62", "khaki": "B59C70",
}
SHADE = {"human": "human_dk"}
shade = lambda skin: SHADE.get(skin, skin + "_dk")
recolor = distant.recolor


def begin():
    lucia.mix(TONES)
    lucia.colours()
    padre.SPEEDS, padre.CLIPS = SPEEDS, CLIPS


# -- heads --------------------------------------------------------------------------
class Face:
    """A head in the father's own measures: chin at the origin, looking at -Y."""

    def __init__(self, skin, width=1.0, jaw=1.0, cheek=0.0, chin=0.0, tall=1.0, beard=None, socket=False):
        self.skin, self.dark = skin, shade(skin)
        self.k = width, jaw, cheek, chin, tall
        self.part = Part()

        def tone(i, j):
            j = min(j, 11 - j)
            if beard and (i <= 2 and j <= 3 or i == 3 and j == 3):
                return beard
            return self.dark if socket and i == 5 and j == 1 else None

        self.part.loft([[self.warp(q) for q in padre.full(points, z)] for z, points in padre.HEAD], skin, colors=tone)
        self.part.bm.normal_update()
        self.tree = BVHTree.FromBMesh(self.part.bm)

    def warp(self, q):
        width, jaw, cheek, chin, tall = self.k
        w = width * (jaw + (1 - jaw) * smooth(.02, .13, q.z)) * (1 + cheek * math.exp(-((q.z - .080) / .034) ** 2))
        ahead = (chin * max(0, 1 - q.z / .05) + .010 * cheek * 10 * math.exp(-((q.z - .080) / .03) ** 2) * abs(q.x) / .07) if q.y < 0 else 0
        return V((q.x * w, q.y - ahead, q.z * tall))

    def at(self, j, z):
        """The skull at height z (before `tall`) on the j-th of twelve meridians."""
        side = -1 if j > 6 else 1
        j = min(j, 12 - j)
        for (z0, a), (z1, b) in zip(padre.HEAD, padre.HEAD[1:]):
            if z <= z1 or z1 == padre.HEAD[-1][0]:
                t = min(1, max(0, (z - z0) / (z1 - z0)))
                x, y = (a[j][k] + (b[j][k] - a[j][k]) * t for k in (0, 1))
                return self.warp(V((x * side, y, z)))

    # -- features
    def nose(self, wide=1.0, long=1.0, drop=0.0, bridge=1.0):
        rings = []
        for z, w, y0, w1, y1 in ((.170, .011, -.100, .007 * bridge, -.114), (.140, .015, -.092, .009 * bridge, -.127), (.108, .023, -.094, .013, -.139), (.097, .020, -.097, .009, -.126)):
            tip = y0 + (y1 - y0) * long
            low = drop if z < .11 else 0
            z *= self.k[4]
            rings.append([V((-w * wide, y0, z)), V((w * wide, y0, z)), V((w1 * wide, tip, z - low)), V((-w1 * wide, tip, z - low))])
        self.part.loft(rings, self.skin, colors=lambda i, j: self.dark if i == 2 else None)

    def eyes(self, size=1.0, lid=.35, smile=.5, lash=0.0, iris="iris"):
        p, tall = self.part, self.k[4]
        for s in (1, -1):
            c = V((.0415 * s * self.k[0], -.0822, .149 * tall))
            out = V((.28 * s, -1, 0)).normalized()
            across, up = V((-out.y, out.x, 0)), Z
            w, h = .0178 * size, .0118 * size
            ring = lambda rw, rh, o, n=8, dx=0, dz=0: [c + out * o + across * (dx + rw * math.cos(math.tau * (i + .5) / n)) + up * (dz + rh * math.sin(math.tau * (i + .5) / n)) for i in range(n)]
            p.loft([ring(w * 1.04, h * 1.04, -.006), ring(w * .94, h * .94, .0040)], "white", caps=(False, True))
            p.face(ring(.0084 * size, .0098 * size, .0050, 8, -.0010 * s, .0006), iris)
            p.face(ring(.0026 * size, .0030 * size, .0058, 4, -.0010 * s - .0028, .0040), "white")
            # Lids: strips that bow with the eye; cheeks lifted by a smile push the lower one up.
            def strip(low, high, bow, o, color, t0=-1.18, t1=1.18):
                rings = []
                for t in (t0, t0 * .5, 0, t1 * .5, t1):
                    a, b = (h * (e + bow * (1 - t * t)) for e in (low, high))
                    if high < 0 and abs(t) > 1:          # the lower lid dies away in the skin
                        a, b = b - .001, b
                    sunk = o - .0045 * max(0, abs(t) - .6) / .58
                    foot = sunk - .0085 if high < 0 else sunk       # it grows out of the cheek
                    rings.append([c + across * (w * t) + up * a + out * -.008, c + across * (w * t) + up * a + out * foot, c + across * (w * t * 1.04) + up * b + out * (sunk - .0025), c + across * (w * t * 1.04) + up * b + out * -.008])
                p.loft(rings, color)
            strip(.52 - .75 * lid, 1.35, .42 - .10 * lid, .0078, self.dark)
            strip(.40 - .75 * lid, .56 - .75 * lid + .10 * lash, .42 - .10 * lid, .0086, "ink", -1.12, 1.12)
            strip(-1.75, -.62 + .30 * smile, -.42 + .30 * smile, .0066, self.skin)
            if lash:
                root = c + across * (w * 1.05 * s) + up * (h * (.42 - .75 * lid)) + out * .006
                p.loft([[root - up * .0022, root + up * .0026, root + out * .003], [root + across * (.0085 * s) + up * .0062, root + across * (.0088 * s) + up * .0068, root + across * (.0085 * s) + up * .0062 + out * .0008]], "ink")

    def brows(self, color, thick=1.0, lift=0.0, arch=1.0, tilt=0.0):
        for s in (1, -1):
            rings = []
            for x, z, h, d in ((.014, .1775, .0052, .011), (.031, .1770 + .0045 * arch, .0066, .013), (.049, .1745 + .0050 * arch, .0058, .012), (.066, .1695, .0028, .008)):
                h *= thick
                q = V((x * s * self.k[0], -.106 + max(0, x - .02) * .55, (z + lift - tilt * (x - .035)) * self.k[4]))
                rings.append([q + V((0, .012, h)), q + V((0, -d + .004, h * .8)), q + V((0, -d + .006, -h)), q + V((0, .012, -h))])
            self.part.loft(rings, color)

    def smile(self, up=.0070, color="lips", wide=.033, full=1.0, z=.0590):
        """Closed mouth whose corners go up."""
        line = lambda k: z + up * k * k
        ks = (-1, -.7, -.35, 0, .35, .7, 1)
        stroke(self.part, self.tree, [(k * wide * .80, line(k * .8) + .0034 * full, .0030 * full * (1 - .62 * k * k)) for k in ks], color, .0008, .0030)
        stroke(self.part, self.tree, [(k * wide * .62, line(k * .62) - .0048 * full, .0042 * full * (1 - .60 * k * k)) for k in ks], color, .0008, .0038)
        stroke(self.part, self.tree, [(k * wide, line(k), .0015 - .0004 * abs(k)) for k in ks], "lips_dk", .0022, .0022)

    def grin(self, color="lips", wide=.031, deep=.0165, z=.0640, up=6.0):
        """Open smile with the upper teeth."""
        p, tree, n = self.part, self.tree, 8
        xs = [-wide + 2 * wide * i / n for i in range(n + 1)]
        top = lambda x: z + up * x * x
        low = lambda x: z - deep * max(0, 1 - (x / wide) ** 2) ** .7 + up * x * x * .92
        patch(p, tree, [(x, top(x)) for x in xs] + [(x, low(x)) for x in xs[-2:0:-1]], .0014, "lips_dk", .0002)
        for i in range(1, n - 1):
            a, b = xs[i], xs[i + 1]
            q = [(a, top(a) - .0008), (a, max(low(a) + .002, top(a) - .0085)), (b, max(low(b) + .002, top(b) - .0085)), (b, top(b) - .0008)]
            p.face([onto(tree, x, h, .0028)[0] for x, h in q], "white")
        stroke(p, tree, [(x, top(x) + .0010, .0018) for x in xs], color, .0010, .0024)
        stroke(p, tree, [(x, low(x) - .0010, .0026 * (1 - .6 * (x / wide) ** 2)) for x in xs[1:-1]], color, .0010, .0030)

    def lines(self, age=.5, corners=.036):
        """Folds beside the mouth and, late in life, lines on the brow."""
        p, tree = self.part, self.tree
        for s in (1, -1):
            stroke(p, tree, [(s * a, b, .0012 * h) for a, b, h in ((.0265, .0990, .5), (corners, .0860, 1.2), (corners + .0070, .0720, 1.1), (corners + .0065, .0600, .5))], self.dark, .0004, .0010 + .0012 * age)

        if age > .7:
            for z, w in ((.2000, .034), (.2100, .026)):
                stroke(p, tree, [(k * w, z + .0012 * math.cos(k * 3), .0011 - .0005 * abs(k)) for k in (-1, -.5, 0, .5, 1)], self.dark, .0004, .0012)

    def cheeks(self, color="blush"):
        for s in (1, -1):
            patch(self.part, self.tree, oval(.049 * s * self.k[0], .0950, .0145, .0095, 8), .0010, color, .0004)

    def ears(self, earring=None):
        ear = [(-.012, -.030), (.010, -.026), (.022, .004), (.017, .026), (-.004, .028), (-.014, .010)]
        for s in (1, -1):
            at = V((.079 * s * self.k[0], .012, .138 * self.k[4]))
            self.part.loft([[at + V((0, y, z)) for y, z in ear], [at + V((.022 * s, y * 1.08 + .010, z * 1.08)) for y, z in ear]], self.skin, colors=lambda i, j: self.dark if j in (2, 3) else None)
            if earring:
                self.part.box((.008, .008, .012), at + V((.016 * s, .000, -.034)), earring, .002)

    def moustache(self, color, light=None, size=1.0, droop=1.0):
        for s in (1, -1):
            wing = []
            for x, y, z, h, d in ((.002, -.104, .090, .010, .016), (.020, -.104, .089, .013, .018), (.038, -.093, .083, .012, .016), (.055, -.076, .083 - .013 * droop, .008, .011), (.062, -.066, .083 - .026 * droop, .003, .004)):
                c = V((x * s * self.k[0], y, z * self.k[4]))
                out = V((x * s * .9, -.09, 0)).normalized()
                h, d = h * size, d * (.6 + .4 * size)
                wing.append([c + V((0, 0, h)), c + out * d + V((0, 0, h * .25)), c + out * d * .7 + V((0, 0, -h * .8)), c + V((0, .004, -h))])
            self.part.loft(wing, color, colors=lambda i, j: light if light and j == 0 and i in (1, 2) else None)

    def glasses(self, color="ink", w=.0265, h=.0200, square=False):
        p, tall = self.part, self.k[4]
        for s in (1, -1):
            c = V((.0420 * s * self.k[0], -.1080, .1480 * tall))
            out = V((.16 * s, -1, 0)).normalized()
            across = V((-out.y, out.x, 0))
            n = 8
            turn = .5 if square else 0
            loop = [c + across * (w * math.cos(math.tau * (i + turn) / n)) + Z * (h * math.sin(math.tau * (i + turn) / n)) for i in range(n)]
            p.sweep([(-.0020, -.0020), (.0020, -.0020), (.0020, .0020), (-.0020, .0020)], loop, color, up=out, closed=True)
            a, b = c + across * (w * s), V((.0870 * s * self.k[0], .010, .1560 * tall))
            p.sweep([(-.0018, -.0020), (.0018, -.0020), (.0018, .0020), (-.0018, .0020)], [a, V((a.x + .004 * s, a.y + .030, a.z + .002)), b], color)
        x = (.0420 * self.k[0] - w) * 1.05
        p.sweep([(-.0018, -.0018), (.0018, -.0018), (.0018, .0018), (-.0018, .0018)], [V((-x, -.1080, .1500 * tall)), V((0, -.1130, .1540 * tall)), V((x, -.1080, .1500 * tall))], color)

    # -- hair and hats
    def crop(self, color, light=None, edge=(.212, .202, .178, .124, .112, .066, .056), puff=1.08, top=1.13, lift=.030, part_=0.0, jag=.006, seed=4, share=.2):
        """Hair as a cap that starts at `edge` on each meridian, front to nape."""
        rng = random.Random(seed)
        rows = []
        for u, k in ((0, 1.01), (0, puff), (.30, puff + .012), (.62, (puff + top) / 2 + .01), (1, top)):
            row = []
            for j in range(12):
                z0 = edge[min(j, 12 - j)] - (jag if j % 2 and u == 0 else 0)
                q = self.at(j, z0 + (.250 - z0) * u)
                row.append(V((q.x * k + part_ * u * u, (q.y - .006) * k + .006, q.z + lift * .45 * u * u + (rng.uniform(-.003, .003) if .3 < u else 0))))
            rows.append(row)
        rows.append([V((q.x * .70 + part_ * .3, (q.y - .006) * .70 + .006, q.z + lift * .55)) for q in rows[-1]])
        self.part.loft(rows, color, caps=(False, True), colors=lambda i, j: light if light and i and rng.random() < share else None)

    def locks(self, color, light, spots):
        """Chunky strands: where they start, where they point and how wide they are."""
        for x, y, z, dx, dy, dz, w in spots:
            a, d = V((x * self.k[0], y, z * self.k[4])), V((dx, dy, dz))
            side = d.cross(Z).normalized() * w
            rise = side.cross(d).normalized() * w * .62
            self.part.loft([[a - d * .8 - side * .5, a - d * .8 + side * .5, a - d * .8 + side * .2 + rise * .2, a - d * .8 - side * .2 + rise * .2],
                            [a - side - rise * .3, a + side - rise * .3, a + side * .5 + rise, a - side * .5 + rise],
                            [a + d - side * .42 - rise * .3, a + d + side * .42 - rise * .3, a + d + side * .24 + rise * .4, a + d - side * .24 + rise * .4]], color, colors=lambda i, j: light if i == 1 and j == 2 else None)

    def fringe_of_hair(self, color, light, puff=1.05, top=.186, low=(.070, .060, .052)):
        """Hair left round the back and sides of a bald or covered head."""
        rows = []
        for z in (None, .110, .150, top):
            row = []
            for j in range(3, 10):
                i = min(j, 12 - j)
                h = low[min(i - 4, 2)] if z is None and i > 3 else .118 if z is None or i == 3 and z < .118 else z
                q = self.at(j, h)
                away = V((q.x, q.y - .01, 0)).normalized()
                row.append(q * 1 + away * (.004 + .078 * (puff - 1)) + (V((0, .010, 0)) if i == 3 else V((0, 0, 0))))
            rows.append(row)
        rows.append([self.at(j, top + .004) + V((0, 0, .0)) for j in range(3, 10)])
        self.part.loft(rows, color, closed=False, colors=lambda i, j: light if (i + j) % 3 == 0 else None)

    def dome(self, edge, k, color, light=None, lift=.030, rim=None, steps=(0, .35, .70, 1), top=.62, colors=None):
        """Shell of a hat or helmet, `k` times as wide as the skull."""
        rows = [[(lambda q: V((q.x * (k - .06), (q.y - .006) * (k - .06) + .006, q.z)))(self.at(j, edge[min(j, 12 - j)])) for j in range(12)]]
        for u in steps:
            row = []
            for j in range(12):
                z0 = edge[min(j, 12 - j)]
                q = self.at(j, z0 + (.236 - z0) * u)
                row.append(V((q.x * k, (q.y - .006) * k + .006, q.z + lift * u * u)))
            rows.append(row)
        rows.append([V((q.x * top, (q.y - .006) * top + .006, q.z + lift * .62)) for q in rows[-1]])
        return self.part.loft(rows, color, caps=(False, True), colors=colors or (lambda i, j: rim if rim and i == 0 else light if light and i >= 3 else None))

    def visor(self, color, z, reach=.075, wide=.070, droop=.016, y=-.100, under=None, thick=.005):
        """Peak of a cap: an arc from temple to temple."""
        top, low = [], []
        n = 8
        for i in range(n + 1):
            a = math.radians(-80 + 160 * i / n)
            inner = V((math.sin(a) * wide * self.k[0], y + (1 - math.cos(a)) * .070, z + .004 * math.cos(a)))
            tip = V((math.sin(a) * wide * self.k[0] * 1.06, y - math.cos(a) * reach + (1 - math.cos(a)) * .070, z - droop * (1 + .6 * math.sin(a) ** 2)))
            top.append([inner, tip])
        rings = [[a, b, b - Z * thick, a - Z * thick] for a, b in top]
        self.part.loft(rings, color, colors=lambda i, j: under if under and j == 2 else None)


PLACE = Matrix.Translation(V((0, -.022, 1.446))) @ Matrix.Diagonal((1.12, 1.12, 1.12, 1))


# -- clothes ----------------------------------------------------------------------------
CUT = [(.780, .204, .162), (.824, .206, .164), (.842, .197, .155), (.930, .186, .142), (1.020, .172, .126), (1.120, .172, .123), (1.220, .185, .128),
       (1.310, .194, .124), (1.366, .187, .111), (1.404, .152, .098), (1.432, .096, .084)]


def cut(w=1.0, d=1.0, belly=0.0, bust=0.0, hem=.780, waist=0.0):
    """Outline of the trunk; belly and bust only swell the front."""
    out = []
    for z, a, b in CUT:
        if z < hem - .001:
            continue
        slim = 1 - waist * math.exp(-((z - 1.08) / .09) ** 2)
        front = belly * math.exp(-((z - 1.00) / .12) ** 2) + bust * math.exp(-((z - 1.235) / .060) ** 2)
        shoulder = 1 + (w - 1) * (1 - .6 * smooth(1.25, 1.40, z))
        out.append((z, a * shoulder * slim, b * (1 + (d - 1) * (1 - .6 * smooth(1.25, 1.40, z))) * slim, front))
    return out


class Trunk:
    """The shell of a garment and the places on it."""

    def __init__(self, table, color, colors=None, lining="ink", sides=12):
        self.part, self.table = Part(), table
        self.rings = [self.ring(*row, sides) for row in table]
        shell = self.part.loft(self.rings, color, caps=(False, True), colors=colors)
        self.part.bm.normal_update()
        self.tree = BVHTree.FromBMesh(self.part.bm)
        z, w, d, front = table[0]
        self.part.loft([self.ring(z, w, d, front, sides), self.ring(z + .020, w * .92, d * .92, front, sides), self.ring(z + .12, w * .80, d * .76, front, sides)], lining, caps=(False, True))
        self.shell = shell

    def ring(self, z, w, d, front, sides=12):
        points = base.section((0, .004, z), (0, 0, 1), (0, -1, 0), w, d, sides)
        return [V((q.x, q.y - front * max(0, -(q.y - .004) / d) ** 1.4, q.z)) for q in points]

    def front(self, x, z, lift=0.0):
        return onto(self.tree, x, z, lift)

    def back(self, x, z, lift=0.0):
        hit, normal, _, _ = self.tree.ray_cast(V((x, 1, z)), V((0, -1, 0)))
        normal = normal if normal.y > 0 else -normal
        return hit + normal * lift, normal

    def over(self, x, y, lift=0.0):
        """The shoulder, seen from above."""
        hit, _, _, _ = self.tree.ray_cast(V((x, y, 2)), V((0, 0, -1)))
        return hit + V((0, 0, lift))

    def sew(self, size, x, z, color, chamfer=.004, lift=0.0, slant=0.0):
        """A box lying on the front."""
        at, n = self.front(x, z, lift)
        turn = Matrix.Rotation(math.atan2(n.x, -n.y), 3, "Z") @ Matrix.Rotation(math.radians(slant), 3, "Y")
        self.part.box(size, at, color, chamfer, turn=turn)

    def panel(self, outline, color, lift=.004, thick=.0):
        patch(self.part, self.tree, outline, lift, color, thick)

    def placket(self, color, x=0.0, wide=.017, low=None, high=1.36, buttons=None, spots=(), lift=.006):
        low = self.table[0][0] + .002 if low is None else low
        zs = [low] + [z for z, *_ in self.table if low + .01 < z < high - .01] + [high]
        rings = []
        for z in zs:
            a, b = self.front(x - wide, z)[0], self.front(x + wide, z)[0]
            rings.append([a + V((0, .010, 0)), a + V((0, -lift, 0)), b + V((0, -lift, 0)), b + V((0, .010, 0))])
        self.part.loft(rings, color)
        for z in spots:
            self.part.box((.012, .008, .012), self.front(x, z)[0] + V((0, -lift - .001, 0)), buttons, .002)

    def neckline(self, color, outline=None, lift=.004, above=1.425, wide=.062):
        """What shows under an open neck: the top of the shell and a tongue on the chest."""
        for g in self.shell:
            q = g.calc_center_median() if g.is_valid else V()
            if q.z > above or q.z > 1.385 and q.y < -.05 and abs(q.x) < wide:
                self.part.paint([g], color)
        if outline:
            self.panel(outline, color, lift)

    def collar(self, color, light=None, size=1.0, open_=.020, low=1.365):
        path = [V((x, y, z)) for x, y, z in ((-open_, -.112, low), (-.056, -.094, 1.396), (-.078, -.030, 1.430), (-.058, .050, 1.448), (0, .072, 1.453), (.058, .050, 1.448), (.078, -.030, 1.430), (.056, -.094, 1.396), (open_, -.112, low))]
        rings = []
        for i, q in enumerate(path):
            away = V((q.x, q.y, 0)).normalized()
            k = size * (.80 if i in (0, 8) else 1)
            rings.append([q + away * a * k + Z * (h * k) for a, h in ((-.010, -.014), (-.006, .018), (.004, .022), (.026, -.020), (.014, -.026))])
        self.part.loft(rings, color, colors=lambda i, j: light if light and j == 1 else None)


def sleeve(side, color, cuff, skin, k=1.0, style="long", light=None, scale=1.12, glove=None, seed=9):
    """Arm in one of three sleeves, with its hand."""
    p, s = Part(), SIDES[side]
    a, b, c = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
    rng = random.Random(seed + s)
    fold = lambda f: [1 + rng.uniform(-f, f) for _ in range(8)]
    dark = shade(skin)
    if style == "short":
        rows = [(-.10, .022, .034), (-.045, .047, .060), (.06, .066, .072), (.20, .070, .074), (.44, .070, .074, fold(.03)), (.60, .073, .077), (.64, .072, .076), (.64, .052, .056)]
        base.limb(p, (a, b, c), (0, 1, 0), [(r[0], r[1] * k, r[2] * k, *r[3:]) for r in rows], color, sides=8, caps=(True, True), colors=lambda i, j: cuff if i >= 5 else None)
        bare = [(.50, .044, .048), (.92, .041, .045), (1.06, .041, .046), (1.28, .043, .046), (1.70, .033, .034), (2.02, .032, .027)]
        base.limb(p, (a, b, c), (0, 1, 0), [(t, w * k, d * k) for t, w, d in bare], skin, sides=8, colors=lambda i, j: dark if i == 1 and j in (4, 7) else None)
    else:
        if style == "puff":
            rows = [(-.10, .022, .034), (-.045, .050, .062)]
            for n in range(5):
                t = .06 + n * .364
                w = .071 - .0026 * n
                rows += [(t, w - .006, w - .001), (t + .095, w + .007, w + .012), (t + .269, w + .006, w + .011)]
            rows += [(1.88, .050, .053), (1.88, .036, .038)]
        else:
            rows = [(-.10, .022, .034), (-.045, .047, .060), (.06, .066, .072), (.195, .068, .072), (.36, .064, .068, fold(.03)), (.62, .058, .062, fold(.04)), (.95, .055, .060), (1.05, .055, .060),
                    (1.42, .051, .054, fold(.03)), (1.70, .047, .050), (1.72, .052, .054), (1.88, .050, .052), (1.88, .036, .038)]
        end = len(rows) - 3
        base.limb(p, (a, b, c), (0, 1, 0), [(r[0], r[1] * k, r[2] * k, *r[3:]) for r in rows], color, sides=8, caps=(True, True),
                  colors=lambda i, j: cuff if style == "long" and i >= end or style == "puff" and i == end + 1 else light if light and style == "puff" and i % 3 == 0 and i and j in (2, 3) else None)
        base.limb(p, (a, b, c), (0, 1, 0), [(1.80, .034, .034), (2.02, .032, .027)], glove or skin)
    d, palm = lucia.rest_hand(side)
    hand(p, c, d, palm, s, scale, (24, 38, 30), (6, 16, 20), glove or skin, "iron_lt" if glove == "iron" else dark)
    return p


def trousers(side, color, dark, light=None, k=1.0, patch_=False):
    p = Part()
    joints = [joint(f"{n}.{side}") for n in ("thigh", "shin", "foot")]
    rng = random.Random(20 + SIDES[side])
    fold = lambda f: [1 + rng.uniform(-f, f) for _ in range(8)]
    rows = [(-.10, .034, .040), (-.03, .054, .062), (.12, .062, .076), (.34, .081, .097), (.58, .078, .088, fold(.03)), (.84, .067, .076, fold(.02)), (.94, .066, .077),
            (1.05, .065, .075), (1.17, .062, .070, fold(.02)), (1.45, .062, .069, fold(.03)), (1.72, .060, .066, fold(.03)), (1.80, .066, .072, fold(.04)), (1.93, .063, .069, fold(.04)), (1.93, .044, .048)]
    base.limb(p, joints, (0, -1, 0), [(r[0], r[1] * k, r[2] * k, *r[3:]) for r in rows], color, sides=8, caps=(True, True),
              colors=lambda i, j: dark if i in (11, 12) else (light if light and i in (5, 6) and j in (1, 2) else None))
    return p


def stockings(side, color, dark, k=1.0):
    p = Part()
    joints = [joint(f"{n}.{side}") for n in ("thigh", "shin", "foot")]
    rows = [(.60, .050, .056), (.84, .052, .060), (.96, .050, .058), (1.08, .047, .056), (1.30, .048, .060), (1.60, .036, .044), (1.90, .032, .037), (2.0, .034, .038)]
    base.limb(p, joints, (0, -1, 0), [(t, w * k, d * k) for t, w, d in rows], color, sides=8, caps=(True, True), colors=lambda i, j: dark if i in (2, 3) and j in (1, 2) else None)
    return p


def shoes(side, table):
    """The father's trainer in other colours."""
    p = padre.shoe(side)
    recolor(p, table)
    return p


def plain(color, sole, laces=None):
    return {"stone": color, "zocalo_red": color, "paper": laces or color, "stone_dk": color, "canvas": sole, "stone_lt": sole}


def pumps(side, color, sole, skin):
    """Low women's shoe that leaves the instep free."""
    p = Part()
    turn = Matrix.Rotation(math.radians(5 * SIDES[side]), 3, "Z")
    place = lambda x, y, z: joint(f"foot.{side}") + turn @ V((x, y, z - padre.ANKLE))
    ring = lambda y, w, high, top, low=.024: [place(-w, y, low), place(w, y, low), place(w * 1.03, y, low + (high - low) * .5), place(w * top, y, high), place(-w * top, y, high), place(-w * 1.03, y, low + (high - low) * .5)]
    p.loft([ring(.070, .030, .070, .8), ring(.030, .034, .100, .85), ring(-.020, .036, .092, .8), ring(-.080, .042, .058, .7), ring(-.130, .040, .048, .6)], skin)
    p.loft([ring(.084, .032, .078, .74), ring(.062, .041, .082, .84), ring(.020, .042, .062, .95), ring(-.045, .045, .046, 1.0), ring(-.085, .050, .058, .72), ring(-.128, .050, .056, .62), ring(-.164, .042, .048, .6), ring(-.182, .028, .040, .6)], color)
    p.loft([[place(-w, y, .028), place(w, y, .028), place(w, y, z), place(-w, y, z)] for y, w, z in
            ((.090, .033, .003), (padre.HEEL, .044, 0), (.030, .046, 0), (.014, .044, .010), (-.040, .046, .010), (-padre.BALL + .008, .054, 0), (-.140, .054, 0), (-.170, .044, .004), (-.190, .030, .012))], sole)
    return p


def skirt(rows, color, dark, hem=None, pleats=18, fold=.03, lining="ink", y=.006, belly=0.0):
    """Rows are (height, half width, half depth)."""
    p = Part()
    rings = []
    for n, (z, w, d) in enumerate(rows):
        f = fold * n / (len(rows) - 1)
        ring = []
        for i in range(pleats):
            a = math.tau * (i + .5) / pleats
            k = 1 + (f if i % 2 else -f)
            front = belly * max(0, -math.sin(a)) ** 1.4 * max(0, 1 - n / 3)
            ring.append(V((math.cos(a) * w * k, y + math.sin(a) * d * k - front, z)))
        rings.append(ring)
    last = len(rows) - 2
    p.loft(rings, color, caps=(False, False), colors=lambda i, j: hem if hem and i == last else dark if j % 2 and i else None)
    under = [[V((q.x * k, y + (q.y - y) * k, q.z + up)) for q in rings[r]] for r, k, up in ((-1, 1, 0), (-1, .94, .008), (1, .82, .0))]
    p.loft(under, lining, caps=(False, True))
    return p


def skin_skirt(q):
    """Below the hips each half of a skirt goes with its own leg, most of all in front."""
    low = 1 - smooth(.78, .98, q.z)
    follow = low * (.96 - .30 * smooth(-.05, .16, q.y))
    out = {}
    share = smooth(-.11, .11, q.x)
    for side, k in (("l", share), ("r", 1 - share)):
        for bone, w in padre.along(side, q, ("thigh", "shin"), (.090,)).items():
            out[bone] = w * k * follow
    a, b = smooth(.94, 1.06, q.z), smooth(1.07, 1.21, q.z)
    for bone, w in (("hips", 1 - a), ("spine", a * (1 - b)), ("chest", b)):
        out[bone] = w * (1 - follow)
    return out


# -- people --------------------------------------------------------------------------------
class Person:
    """Collects skinned parts and the things that hang from one bone."""

    def __init__(self, name, scale):
        self.name, self.scale, self.parts, self.loose = name, scale, [], []

    def wear(self, part, weigh):
        self.parts.append((part, weigh))

    def head(self, face, extra=None):
        whole = Part()
        whole.add(face.part, PLACE)
        self.wear(whole, lambda q: {"head": 1})
        neck = padre.neck()
        recolor(neck, {"human": face.skin, "human_dk": face.dark})
        self.wear(neck, padre.skin_neck)

    def arms(self, *args, **more):
        for side in SIDES:
            self.wear(sleeve(side, *args, **more), padre.skin_arm(side))

    def legs(self, make, *args, **more):
        for side in SIDES:
            self.wear(make(side, *args, **more), (lambda s: lambda q: padre.along(s, q, ("thigh", "shin"), (.075,)))(side))

    def shoes(self, make, *args):
        for side in SIDES:
            self.wear(make(side, *args), padre.skin_shoe(side))

    def pelvis(self, color):
        p = padre.pelvis()
        recolor(p, {"wool_blue": color})
        self.wear(p, lambda q: {"hips": 1})

    def hang(self, part, name, bone, at, hidden=False):
        self.loose.append((part, name, bone, V(at), hidden))

    def build(self):
        rig = lucia.armature(self.name)
        made = []
        for n, (part, weigh) in enumerate(self.parts):
            if isinstance(weigh, tuple):
                import ropa
                made.append(ropa.dress(part, f"{self.name}_{n}", weigh, rig))
            else:
                made.append(bind(part.finish(f"{self.name}_{n}"), weigh, rig))
        out = {f"{self.name}_mesh": merge(made, f"{self.name}_mesh")}
        for part, name, bone, at, hidden in self.loose:
            obj = part.finish(name, at=at)
            obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bone
            bpy.context.view_layer.update()
            obj.matrix_world = Matrix.Translation(at)
            if hidden:
                obj["hidden"] = True
            out[name] = obj
        rig["walk_speed"] = round(SPEEDS["walk"] * self.scale, 3)
        rig.scale = (self.scale,) * 3
        return rig, out


PALM = lambda side, along, depth: joint(f"hand.{side}") + (lambda d, p: d * along + (d.cross(p).cross(d)).normalized() * depth)(*lucia.rest_hand(side))


def dona_rosa():
    """Shopkeeper of about sixty: curls, round glasses, wool cardigan and an apron."""
    who = Person("dona_rosa", .90)
    f = Face("honey", width=1.06, jaw=1.06, cheek=.075, tall=.985)
    f.nose(1.05, .82, 0)
    f.eyes(1.12, lid=.22, smile=.9, lash=.6)
    f.brows("ash", .75, .004, 1.1, .05)
    f.smile(.0095, "lips", .034, 1.05)
    f.lines(.8)
    f.cheeks()
    f.ears("yellow")
    f.glasses("zocalo_red", .0265, .0215)
    f.crop("ash", "ash_lt", (.214, .206, .180, .150, .110, .070, .060), 1.09, 1.12, .020, seed=2)
    rng = random.Random(6)
    for j, z, r in ((0, .236, .030), (1, .226, .029), (11, .228, .029), (2, .200, .031), (10, .202, .031), (3, .165, .029), (9, .167, .029), (4, .200, .036), (8, .198, .036), (5, .132, .038), (7, .134, .038)):
        q = f.at(j, z)
        c = V((q.x * 1.10, (q.y - .006) * 1.10 + .006, q.z + (.012 if z > .2 else 0)))
        f.part.lathe([(r * .80, -r * .5), (r, r * .05), (r * .60, r * .62), (0, r * .78)], 6, c, "ash", phase=rng.random(), colors=["ash", "ash", "ash_lt" if rng.random() < .5 else "ash"],
                     turn=(c - V((0, .01, .12))).to_track_quat("Z", "Y").to_matrix())
    for x in (-.034, 0, .034):
        f.part.lathe([(0, -.022), (.020, -.012), (.024, .004), (.012, .019), (0, .021)], 6, (x, .000, .284 - abs(x) * .3), "ash_lt" if x == 0 else "ash")
    who.head(f)

    table = cut(1.02, 1.12, belly=.030, bust=.040, hem=.780)
    t = Trunk(table, "teal", lambda i, j: "wall_white" if j == 2 and i > 1 else "teal_dk" if i in (0, 1) else None, "teal_dk")
    t.neckline("wall_white", [(-.036, 1.422), (-.044, 1.330), (0, 1.300), (.044, 1.330), (.036, 1.422)])
    for s in (1, -1):
        t.placket("teal_dk", .050 * s, .011, high=1.400, lift=.007)
    for z in (.88, .98, 1.08, 1.18, 1.28):
        t.part.box((.014, .009, .014), t.front(.050, z)[0] + V((0, -.010, 0)), "wool_lt", .003)
    t.collar("wall_white", None, .95, .030, 1.372)
    who.wear(t.part, padre.skin_torso)
    who.wear(skirt([(1.02, .150, .118), (.92, .178, .150), (.78, .200, .172), (.62, .212, .196), (.47, .222, .212), (.44, .224, .215)], "zocalo_blue", "blue_wood_dk", "wool_lt", 16, .030, "blue_wood_dk", belly=.02), skin_skirt)
    # Apron: bib, skirt with a patch pocket, straps and a bow behind.
    rows = []
    for z, w, d, span in ((1.275, .150, .185, 26), (1.200, .178, .178, 30), (1.080, .182, .176, 40), (.985, .192, .186, 60), (.880, .200, .186, 62), (.760, .212, .194, 62), (.620, .222, .212, 60), (.555, .226, .220, 54)):
        rows.append([V((math.sin(math.radians(span * k)) * w, .004 - math.cos(math.radians(span * k)) * d - (.040 * math.exp(-((z - 1.0) / .14) ** 2)) - .010, z)) for k in (-1, -.6, -.2, .2, .6, 1)])
    p = Part()
    p.loft(rows, "white", closed=False, colors=lambda i, j: "canvas_red" if i == 6 else None)
    p.bm.normal_update()
    front = [g for g in p.bm.faces]
    if sum(g.normal.y for g in front) > 0:
        import bmesh
        bmesh.ops.reverse_faces(p.bm, faces=front)
    p.loft([[q + V((0, .010, 0)) for q in row[::-1]] for row in rows], "white_dk", closed=False)
    p.loft([[a, b, b + V((0, .010, 0)), a + V((0, .010, 0))] for a, b in zip([r[0] for r in rows], [r[0] + V((.010, -.003, 0)) for r in rows])], "canvas_red")
    p.loft([[a, b, b + V((0, .010, 0)), a + V((0, .010, 0))] for a, b in zip([r[-1] + V((-.010, -.003, 0)) for r in rows], [r[-1] for r in rows])], "canvas_red")
    p.box((.150, .014, .100), (0, -.203, .800), "white", .004, turn=Matrix.Rotation(math.radians(-5), 3, "X"))
    p.box((.156, .018, .018), (0, -.206, .848), "canvas_red", .003)
    who.wear(p, lambda q: skin_skirt(q) if q.z < 1.0 else padre.skin_torso(q))
    p = Part()
    band = [base.section((0, .004 - .018, z), (0, 0, 1), (0, -1, 0), w, d, 12) for z, w, d in ((.968, .196, .172), (.970, .202, .178), (1.000, .200, .176), (1.002, .194, .170))]
    p.loft(band, "white", caps=(False, False))
    for s in (1, -1):
        knot = V((0, .166, .985))
        p.loft([[knot + V((0, 0, .008)), knot + V((0, .010, 0)), knot + V((0, 0, -.008))], [knot + V((.060 * s, .006, .030)), knot + V((.066 * s, .014, .006)), knot + V((.056 * s, .006, -.016))]], "white")
        p.loft([[knot + V((-.008, 0, 0)), knot + V((.008, 0, 0)), knot + V((0, .010, 0))], [knot + V((.026 * s - .010, .012, -.120)), knot + V((.026 * s + .010, .012, -.120)), knot + V((.026 * s, .018, -.120))]], "white")
        strap = [t.front(.062 * s, 1.275, .016)[0], t.front(.066 * s, 1.345, .014)[0], V((.082 * s, -.060, 1.424)), V((.086 * s, .010, 1.440)), V((.076 * s, .070, 1.424)), t.back(.050 * s, 1.300, .012)[0], t.back(.030 * s, 1.150, .012)[0], V((.014 * s, .160, 1.000))]
        p.sweep([(-.011, -.004), (.011, -.004), (.011, .004), (-.011, .004)], strap, "canvas_red", up=(s, 0, .4))
    who.wear(p, padre.skin_torso)
    who.arms("teal", "teal_dk", "honey", .98, scale=1.02)
    who.legs(stockings, "honey", "honey_dk", 1.12)
    who.shoes(pumps, "zocalo_red", "ink", "honey")
    return who


def felt_hat():
    """The hat he will still be wearing, before the brim was bitten."""
    part, n, seat = Part(), 14, .196

    def loop(rx, ry, z, dip=0.0, warp=0.0, oy=.004):
        out = []
        for i in range(n):
            a = math.tau * (i + .5) / n - math.pi / 2
            x, y = math.cos(a), math.sin(a)
            out.append(V((x * rx, y * ry + oy, z + warp * x * x - dip * max(0, -y) ** 2 - dip * .5 * max(0, y) ** 2)))
        return out

    part.loft([loop(.101, .128, seat + .010), loop(.140, .166, seat + .010, .008, .006), loop(.186, .212, seat + .008, .022, .026), loop(.183, .209, seat - .003, .022, .026), loop(.140, .166, seat - .003, .008, .006), loop(.098, .124, seat - .004)],
              "felt", caps=(False, False), colors=lambda i, j: "felt_lt" if i == 1 else None)
    crown = [loop(.101, .128, seat + .008), loop(.1005, .127, seat + .038), loop(.096, .121, seat + .042), loop(.090, .112, seat + .100), loop(.073, .090, seat + .128)]
    for q in crown[-1]:
        q.z -= .010 if q.y < -.05 else 0
    part.loft(crown + [[V((q.x * .42, q.y * .72, q.z - .026)) for q in crown[-1]]], "felt", caps=(False, True), colors=lambda i, j: "felt_band" if i == 0 else ("felt_lt" if i == 4 else None))
    part.box((.012, .030, .030), (.1045, .010, seat + .024), "felt_band", .004)
    return part


STRIPES = ((4, "wool"), (5, "wool_lt"), (8, "wool_red"), (9, "wool_lt"), (11, "wool"), (14, "wool_blue"), (15, "wool_lt"))


def blanket():
    """His ruana: the one of ropa.py closed in front, with the stripes everybody knows, simulated over the clips of the street.

    It ends at the elbows, so that he can wave and hand things over.
    """
    import ropa
    ropa.CLIPS, ropa.SLIT, ropa.SIDE, ropa.FRONT = CLIPS, False, STRIPES[-1][0], 22
    ropa.CACHE = os.environ.get("ZP_RUANA_VIVA")
    ropa.COLS = (0,) + tuple(c for c, _ in STRIPES)
    ropa.ROWS = (-22, -18, -14, -10, -7, -4, -2, 0, 2, 4, 7, 11, 15, 19, 23)
    ropa.TAKES = (("idle", 30, 60), ("walk", 20, 108), ("talk", 20, 240), ("sit", 40, 60), ("wave", 40, 120), ("buy", 30, 150))
    ropa.SPOTS = [(c, f) for c, step, stop in (("idle", 240, 240), ("walk", 6, 54), ("talk", 30, 240), ("sit", 240, 240), ("wave", 15, 120), ("buy", 18, 150)) for f in range(0, stop, step)]
    whole = ropa.body_parts
    ropa.body_parts = lambda hands=True, load=False: whole(hands)       # he carries nothing under it
    part, weigh = ropa.ruana(lambda i, j: next(color for edge, color in STRIPES if abs(i) < edge))
    # Fringe on both hems, with the weights of the edge it hangs from.
    grid, index, rest, weights, faces = ropa.ruana_cloth()
    points, known = [q for q in weigh[0]], [w for w in weigh[1]]
    rng = random.Random(4)
    for j, step in ((-22, -18), (23, 19)):
        for right in (True, False):
            cols = [c if right else -c for c in ropa.COLS]
            for a, b in zip(cols, cols[1:]):
                ends = [ropa.corner(index, i, r, right) for r in (j, step) for i in (a, b)]
                if None in ends:
                    continue
                p, q, u, w = (V(rest[n]) for n in ends)
                count = max(1, round(abs(b - a) * .8))
                for k in range(count):
                    m, n = p.lerp(q, (k + .2) / count), p.lerp(q, (k + .8) / count)
                    fall = ((p - u).normalized() + (q - w).normalized() + V((0, 0, -1.4))).normalized()
                    tip = (m + n) / 2 + fall * rng.uniform(.045, .060)
                    side, deep = (n - m) * .24, fall.cross(n - m).normalized() * .008
                    ring0, ring1 = [m, n, (m + n) / 2 + deep], [tip - side, tip + side, tip + deep * .5]
                    part.loft([ring0, ring1], "wool_lt")
                    share = weights[ends[0]] * (1 - (k + .5) / count) + weights[ends[1]] * (k + .5) / count
                    points += [tuple(x) for x in ring0 + ring1]
                    known += [share] * 6
    import numpy as np
    return part, (np.array([tuple(q) for q in points]), np.array(known))


def don_hernando():
    """The arepa seller, alive: the ruana, the hat and the moustache of the first infected."""
    who = Person("don_hernando", .97)
    f = Face("human", width=1.03, jaw=1.03, cheek=.045)
    f.nose(1.10, 1.0, .003)
    f.eyes(1.10, lid=.25, smile=1.0)
    f.brows("hair", 1.25, .003, 1.2, .12)
    f.smile(.0100, "clay", .036, 1.05, .0560)
    f.lines(.75, .040)
    f.cheeks()
    f.moustache("hair", "hair_lt", 1.05, .85)
    f.ears()
    f.fringe_of_hair("hair", "hair_lt")
    f.part.add(felt_hat(), Matrix.Translation((0, -.002, .200)) @ Matrix.Rotation(math.radians(4), 4, "X") @ Matrix.Translation((0, 0, -.206)))
    who.head(f)
    t = Trunk(cut(.93, .92, belly=.012, hem=.842), "shirt", None, "trouser")
    t.collar("shirt", None, 1.0, .018, 1.375)
    # Red neckerchief.
    t.part.loft([base.section((0, -.002, z), (0, -.10, 1), (0, -1, 0), w, d, 10) for z, w, d in ((1.418, .080, .080), (1.426, .088, .092), (1.452, .076, .080), (1.462, .064, .068))], "wool_red", caps=(False, False))
    t.part.loft([[V((x, -.088, 1.430)) for x in (-.040, .040)] + [V((0, -.070, 1.430))], [V((x, -.142, 1.375)) for x in (-.020, .020)] + [V((0, -.120, 1.370))], [V((x, -.146, 1.335)) for x in (-.003, .003)] + [V((0, -.136, 1.335))]], "wool_red")
    who.wear(t.part, padre.skin_torso)
    # White apron from the waist, its hem below the ruana.
    rows = []
    for z, w, d, span in ((1.000, .176, .140, 62), (.930, .188, .152, 66), (.820, .196, .164, 66), (.700, .200, .172, 64), (.600, .204, .178, 60), (.560, .204, .178, 50)):
        rows.append([V((math.sin(math.radians(span * k)) * w, .004 - math.cos(math.radians(span * k)) * d, z)) for k in (-1, -.6, -.2, .2, .6, 1)])
    p = Part()
    p.loft([row + [q + V((0, .009, 0)) for q in row[::-1]] for row in rows], "apron", colors=lambda i, j: "shirt_dk" if 5 <= j <= 10 else None)
    p.loft([base.section((0, .004, z), (0, 0, 1), (0, -1, 0), w, d, 12) for z, w, d in ((.968, .180, .146), (.972, .186, .152), (1.006, .182, .148), (1.010, .174, .140))], "wool_lt", caps=(False, False))
    who.wear(p, skin_skirt)
    who.arms("shirt", "shirt_dk", "human", .94, seed=5)
    who.legs(trousers, "trouser", "trouser_dk", "trouser_lt", .98)
    who.shoes(shoes, plain("shoe", "shoe_sole", "shoe"))
    who.pelvis("trouser")
    who.wear(*blanket())
    return who


def don_alvaro():
    """Doorman of the tower: navy uniform, peaked cap, radio on the belt and his thermos."""
    who = Person("don_alvaro", 1.0)
    f = Face("copper", width=1.05, jaw=1.08, cheek=.050, chin=.004)
    f.nose(1.20, .95, .002)
    f.eyes(1.05, lid=.34, smile=.8)
    f.brows("hair_grey", 1.05, .002, 1.0, .06)
    f.smile(.0085, "clay", .035, 1.0, .0570)
    f.lines(.65, .039)
    f.moustache("hair_grey", None, .62, .35)
    f.ears()
    f.crop("ash", "hair_grey", (.212, .202, .178, .124, .112, .066, .056), 1.05, 1.06, .010)
    # Cap: a band, a crown wider than the head, a shiny peak and a plain shield.
    dome = lambda k, z, dy=0.0, up=0.0: [V((f.at(j, .200).x * k, (f.at(j, .200).y - .006) * k + .006 + dy, z + up * -(f.at(j, .200).y))) for j in range(12)]
    f.part.loft([dome(1.08, .196), dome(1.13, .196), dome(1.13, .228), dome(1.15, .230), dome(1.42, .262, -.004, .10), dome(1.40, .272, -.004, .10), dome(1.05, .288, 0, .06), dome(.40, .290, 0, .04)], "navy", caps=(False, True),
                colors=lambda i, j: "navy_dk" if i in (0, 1) else "navy_lt" if i >= 5 else None)
    f.part.loft([dome(1.14, .224), dome(1.155, .225), dome(1.155, .231), dome(1.14, .232)], "yellow", caps=(False, False))
    f.visor("ink", .200, .052, .074, .026, -.112)
    f.part.loft([[V((x, -.1270 - .002 * lift, z)) for x, z in ((-.014, .252), (.014, .252), (.015, .238), (0, .222), (-.015, .238))] for lift in (0, 3.5)], "yellow", caps=(True, True))
    who.head(f)
    t = Trunk(cut(1.03, 1.10, belly=.040, hem=.842), "navy", lambda i, j: "navy_dk" if i == 0 else None, "navy_dk")
    t.neckline("glass_lt", [(-.052, 1.415), (0, 1.235), (.052, 1.415)], .004)
    knot = t.front(0, 1.372, .010)[0]
    t.part.loft([[t.front(x, z, l)[0] for x, l in ((-w, .006), (0, .014), (w, .006))] for z, w in ((1.385, .014), (1.365, .010), (1.300, .017), (1.245, .016))], "ink", closed=False)
    t.collar("navy_lt", None, 1.25, .030, 1.340)
    t.placket("navy_dk", 0, .014, high=1.245, buttons="yellow", spots=(.90, .99, 1.08, 1.17))
    for s in (1, -1):
        t.sew((.078, .016, .080), .092 * s, 1.200, "navy_lt", .005)
        t.sew((.084, .024, .028), .092 * s, 1.240, "navy_dk", .004)
        q = V((.135 * s, .000, 1.402))
        t.part.box((.082, .052, .014), q, "navy_dk", .004, turn=Matrix.Rotation(math.radians(20 * s), 3, "Y"))
        t.part.box((.010, .040, .017), q + V((.020 * s, 0, -.006)), "yellow", .002, turn=Matrix.Rotation(math.radians(20 * s), 3, "Y"))
    t.sew((.050, .012, .016), -.092, 1.272, "white", .002, .006)
    t.sew((.030, .012, .036), .092, 1.285, "yellow", .006, .006)
    # Belt with buckle, radio on the left and keys on the right.
    b = Part()
    waist = lambda z, k: t.ring(z, .188 * 1.03 * k, .146 * 1.10 * k, .034)
    b.loft([waist(.905, 1.0), waist(.906, 1.05), waist(.946, 1.04), waist(.947, .99)], "ink", caps=(False, False))
    b.box((.050, .014, .046), t.front(0, .926, .014)[0], "yellow", .004)
    b.box((.050, .036, .110), (.208, -.030, .930), "iron", .008, turn=Matrix.Rotation(math.radians(80), 3, "Z"))
    b.lathe([(.006, 0), (.005, .100), (.0, .102)], 6, (.212, -.048, .980), "ink")
    b.box((.030, .006, .026), (.228, -.032, .955), "glass_lt", .002, turn=Matrix.Rotation(math.radians(80), 3, "Z"))
    for k in range(3):
        b.box((.010, .006, .044), (-.200, -.040 + .012 * k, .885 - .004 * k), "chrome", .002, turn=Matrix.Rotation(math.radians(10 * k - 10), 3, "X"))
    who.wear(t.part, padre.skin_torso)
    who.wear(b, padre.skin_torso)
    who.arms("navy", "navy_dk", "copper", 1.0)
    for s in (1, -1):
        a, c = joint("upper_arm.l" if s > 0 else "upper_arm.r"), joint("forearm.l" if s > 0 else "forearm.r")
        badge = Part()
        d = (c - a).normalized()
        out = (V((s, 0, 0)) - d * d.x * s).normalized()
        m = kit.frame(a.lerp(c, .42) + out * .066, V((0, -s, 0)), -d)
        badge.prism([(-.020, .024), (.020, .024), (.020, -.008), (0, -.026), (-.020, -.008)][::-1], .006, m, "yellow")
        badge.prism([(-.011, .013), (.011, .013), (.011, -.005), (0, -.014), (-.011, -.005)][::-1], .009, m, "canvas_red")
        who.wear(badge, padre.skin_arm("l" if s > 0 else "r"))
    who.legs(trousers, "navy_dk", "navy_dk", None, 1.0)
    who.shoes(shoes, plain("ink", "iron", "ink"))
    who.pelvis("navy_dk")
    # Steel thermos with a red cup, carried by its handle.
    at = PALM("l", .066, .030)
    p = Part()
    c = at + V((.0, -.012, -.115))
    p.lathe([(.046, -.130), (.052, -.124), (.052, .080), (.044, .098), (.044, .106), (.050, .108), (.048, .160), (.040, .168), (0, .170)], 10, c, "steel", colors=["steel_dk", "steel", "steel_dk", "wool_red", "wool_red", "canvas_red", "canvas_red", "canvas_red"])
    p.lathe([(.0525, -.030), (.0525, .034)], 10, c, "canvas_red", caps=(False, False))
    p.sweep([(-.010, -.004), (.010, -.004), (.010, .004), (-.010, .004)], [c + V((0, y, z)) for y, z in ((.050, .060), (.086, .050), (.090, -.050), (.050, -.070))], "steel_dk", up=(1, 0, 0))
    who.hang(p, "termo", "hand.l", at)
    return who


def ball(p, c, r=.108):
    """Football of flat patches: a coarse globe with dark pentagons."""
    import bmesh
    made = bmesh.ops.create_icosphere(p.bm, subdivisions=2, radius=r, matrix=Matrix.Translation(c))
    faces = list({f for v in made["verts"] for f in v.link_faces})
    p.paint(faces, "white")
    poles = [v for v in made["verts"] if len(v.link_edges) == 5]
    for v in poles:
        for f in list(v.link_faces):
            p.paint([f], "ink")
    return p


def vecino_camiseta():
    """Barely twenty: the yellow shirt, jeans and red soles of the infected fan, and a ball."""
    who = Person("vecino_camiseta", .99)
    f = Face("honey", width=.99, jaw=.92, cheek=.030, tall=.975)
    f.nose(.98, .90)
    f.eyes(1.16, lid=.16, smile=.6)
    f.brows("hair", 1.05, .003, 1.1, -.02)
    f.grin("lips", .031, .0165)
    f.ears()
    f.crop("hair", "hair_lt", (.214, .210, .188, .146, .128, .088, .078), 1.05, 1.15, .034, seed=8, share=.12)
    f.locks("hair", "hair_lt", ((.030, -.060, .268, .016, -.044, .010, .030), (-.020, -.066, .270, -.006, -.046, .010, .032), (.004, -.010, .286, .014, -.040, .012, .034), (.040, .000, .270, .024, -.030, .006, .028), (-.040, .004, .272, -.020, -.032, .010, .030)))
    who.head(f)
    t = Trunk(cut(.93, .90, hem=.780), "yellow_lt", lambda i, j: "yellow" if i == 0 else None, "yellow_dk")
    t.part.loft([base.section((0, .000, z), (0, -.12, 1), (0, -1, 0), w, d, 12) for z, w, d in ((1.422, .096, .088), (1.428, .106, .100), (1.446, .092, .090), (1.446, .078, .074))], "wool_blue", caps=(False, False))
    t.neckline("honey", wide=0)
    who.wear(t.part, padre.skin_torso)
    who.arms("yellow_lt", "wool_blue", "honey", .96, "short")
    who.legs(trousers, "blue_wood_dk", "wool_blue", "blue_wood", .95)
    who.shoes(shoes, {"stone": "paper", "zocalo_red": "paper", "paper": "white", "stone_dk": "paper", "canvas": "canvas_red", "stone_lt": "canvas_red"})
    who.pelvis("blue_wood_dk")
    # The ball travels on his back in a net; the cord crosses his chest.
    c = V((-.075, .268, 1.060))
    who.hang(ball(Part(), c), "balon", "pack", c)
    p = Part()
    path = [V((-.075, .250, 1.180)), V((-.020, .175, 1.260)), t.back(.050, 1.345, .010)[0], t.over(.096, .050, .010), t.over(.104, -.010, .009), t.over(.102, -.055, .009)] + [t.front(x, z, .008)[0] for x, z in ((.095, 1.340), (.040, 1.220), (-.020, 1.120), (-.090, 1.010))] + [V((-.176, -.030, .965)), V((-.186, .040, .965)), V((-.150, .140, .985)), V((-.095, .232, .955))]
    p.sweep([(-.010, 0), (0, -.005), (.010, 0), (0, .006)], path, "wool_red", up=(0, -.3, 1))
    for k in range(5):
        a = math.tau * k / 5
        arc = [c + V((math.cos(a) * .112 * math.cos(b), math.sin(a) * .112 * math.cos(b), .112 * math.sin(b))) for b in (math.radians(h) for h in (-88, -50, -10, 30, 65, 88))]
        p.sweep([(-.0025, 0), (0, -.002), (.0025, 0), (0, .003)], arc, "wool_red", up=(-math.sin(a), math.cos(a), 0))
    who.wear(p, lambda q: {"pack": 1} if q.y > .14 else padre.skin_torso(q))
    return who


def handbag(p, hold, way=V((0, 1, 0)), short=False):
    """The red handbag of the infected lady, hanging from `hold`."""
    drop = .16 if short else .0
    turn = Matrix.Rotation(math.atan2(-way.x, way.y), 3, "Z")
    at = lambda x, y, z: hold + turn @ V((x, y, z + drop))
    p.box((.10, .27, .20), at(0, 0, -.36), "zocalo_red", .025, turn=turn, taper=(.8, .86))
    p.box((.115, .16, .07), at(0, 0, -.29), "tile_d", .015, turn=turn)
    p.box((.012, .030, .022), at(.060, 0, -.315), "yellow", .004, turn=turn)
    for s in (-1, 1):
        rise = -.06 if not short else -.14
        path = [at(s * .03, -.09, -.27), at(s * .030, -.06, rise - .06), at(s * .010, 0, rise + .045 if short else .010), at(s * .030, .06, rise - .06), at(s * .03, .09, -.27)]
        p.sweep([(-.008, -.005), (.008, -.005), (.008, .005), (-.008, .005)], path, "tile_d", up=(1, 0, 0))
    return p


def vecina_cartera():
    """The lady who waits for the bus: grey bun, purple cardigan, long skirt, red handbag."""
    who = Person("vecina_cartera", .92)
    f = Face("ivory", width=.98, jaw=.94, cheek=.030)
    f.nose(.90, .92, .003)
    f.eyes(1.14, lid=.26, smile=.75, lash=.8)
    f.brows("hair_grey", .70, .005, 1.2, .06)
    f.smile(.0080, "canvas_red", .030, 1.0)
    f.lines(.85, .034)
    f.cheeks()
    f.ears("white")
    f.crop("hair_grey", "stone_lt", (.214, .202, .172, .146, .116, .072, .062), 1.08, 1.10, .018, seed=3, share=.25)
    f.part.add(distant.bun())
    who.head(f)
    t = Trunk([(z, w + .020 * smooth(1.0, .85, z), d + .020 * smooth(1.0, .85, z), f_) for z, w, d, f_ in cut(.92, .94, bust=.022, hem=.842, waist=.03)], "knit", lambda i, j: "knit_dk" if i in (0, 1) else None, "knit_dk")
    t.neckline("wall_white", [(-.038, 1.420), (-.030, 1.350), (0, 1.310), (.030, 1.350), (.038, 1.420)])
    t.collar("wall_white", None, .85, .014, 1.380)
    t.placket("knit_dk", 0, .013, high=1.315, buttons="wool_lt", spots=(.90, .99, 1.08, 1.17, 1.26))
    for k in range(9):
        a = math.radians(-60 + 120 * k / 8)
        t.part.box((.010, .010, .010), (math.sin(a) * .066, -math.cos(a) * .098 - .010, 1.405 - .030 * math.cos(a)), "white", .003)
    who.wear(t.part, padre.skin_torso)
    who.wear(skirt([(1.00, .140, .104), (.90, .158, .124), (.74, .186, .164), (.56, .204, .200), (.36, .214, .226), (.32, .216, .230)], "skirt", "skirt_dk", None, 18, .045, "skirt_dk"), skin_skirt)
    who.arms("knit", "knit_dk", "ivory", .92, scale=1.0)
    who.legs(stockings, "skirt_dk", "skirt_dk", .95)
    who.shoes(pumps, "ink", "ink", "skirt_dk")
    at = PALM("l", .066, .030)
    who.hang(handbag(Part(), at, short=True), "cartera", "hand.l", at)
    # On her knees when she sits, so it is placed for the hips of that clip.
    lap = V((0, -.185, .725)) + joint("hips") - V(SEAT)
    p = Part()
    p.box((.27, .100, .185), lap, "zocalo_red", .025, taper=(.90, .80))
    p.box((.16, .112, .070), lap + V((0, 0, .058)), "tile_d", .015)
    p.box((.030, .012, .022), lap + V((0, -.058, .034)), "yellow", .004)
    for y in (-.03, .03):
        p.sweep([(-.008, -.005), (.008, -.005), (.008, .005), (-.008, .005)], [lap + V(q) for q in ((-.09, y, .080), (-.055, y * 1.3, .150), (.055, y * 1.3, .150), (.09, y, .080))], "tile_d", up=(0, 1, 0))
    who.hang(p, "cartera_regazo", "hips", lap, hidden=True)
    return who


def puffer(who, color, dark, light, w=1.0, d=1.0, belly=0.0, bust=0.0, zip_="chrome", hem=.80, sleeves=True, skin="honey", scale=1.12, collar=True):
    """Quilted jacket: bulging bands with a seam between them."""
    outline = cut(w, d, belly, bust, hem=.78)

    def along(z):
        for a, b in zip(outline, outline[1:]):
            if z <= b[0]:
                k = (z - a[0]) / (b[0] - a[0])
                return [a[n] + (b[n] - a[n]) * k for n in range(1, 4)]
        return outline[-1][1:]

    table, n = [], 6
    step = (1.372 - hem) / n
    for i in range(n):
        for z, puff in ((hem + step * i, -.007), (hem + step * (i + .26), .009), (hem + step * (i + .74), .009)):
            a, b, c = along(z)
            table.append((z, a + puff, b + puff, c))
    table += [(1.372, *[q - .008 * (k < 2) for k, q in enumerate(along(1.372))]), (1.404, .152, .100, 0), (1.432, .096, .084, 0)]
    t = Trunk(table, color, lambda i, j: light if light and i % 3 == 1 and i < 18 and j in (1, 4) else dark if i == 0 else None, dark)
    t.placket(dark, 0, .010, high=1.372, lift=.008)
    t.placket(zip_, 0, .0035, high=1.372, lift=.011)
    if collar:
        rows = [base.section((0, .004, z), (0, -.10, 1), (0, -1, 0), a, b, 12) for z, a, b in ((1.392, .104, .102), (1.410, .114, .112), (1.446, .108, .106), (1.470, .094, .092), (1.468, .080, .080), (1.430, .078, .078))]
        t.part.loft(rows, color, caps=(False, False), colors=lambda i, j: dark if i >= 3 else light if i == 1 and j in (1, 4) else None)
    who.wear(t.part, padre.skin_torso)
    if sleeves:
        who.arms(color, dark, skin, .98 * min(1, w), "puff", light, scale)
    return t


def domiciliario():
    """Delivery rider: helmet with the visor up, striped jacket and the big square box."""
    who = Person("domiciliario", 1.0)
    f = Face("copper", width=1.0, jaw=1.0, cheek=.01, beard=None)
    f.nose(1.12, .92)
    f.eyes(1.08, lid=.24, smile=.5)
    f.brows("hair", 1.0, .003, 1.0, .04)
    f.smile(.0130, "lips", .035, 1.05)
    # Goatee and thin moustache.
    stroke(f.part, f.tree, [(k * .031, .0800 - .0020 * k * k, .0024 - .0010 * abs(k)) for k in (-1, -.5, 0, .5, 1)], "hair", .0008, .0030)
    patch(f.part, f.tree, [(-.017, .0420), (.017, .0420), (.021, .020), (0, .010), (-.021, .020)], .0030, "hair", .0020)
    f.ears()
    f.fringe_of_hair("hair", "hair_lt", 1.03, .180)
    who.head(f)
    h = Face("copper")
    h.part = Part()
    h.dome((.206, .200, .168, .052, .034, .022, .018), 1.34, "white", None, .040, "ink", (0, .25, .5, .75, 1), .60,
           colors=lambda i, j: "ink" if i == 0 else "violet" if j in (0, 11) and i > 1 else "white_dk" if i == 1 else None)
    # Visor pushed up over the brow and the strap under the chin.
    arc = []
    for i in range(9):
        a = math.radians(-78 + 156 * i / 8)
        low, high = V((math.sin(a) * .131, .000 - math.cos(a) * .155, .220 - .008 * math.cos(a))), V((math.sin(a) * .119, .012 - math.cos(a) * .136, .266))
        n = V((math.sin(a), -math.cos(a), .25)).normalized()
        arc.append([low, low + n * .006, high + n * .006, high])
    h.part.loft(arc, "glass")
    for s in (1, -1):
        h.part.box((.012, .030, .030), (.124 * s, .000, .206), "ink", .004)
    h.part.sweep([(-.008, -.002), (.008, -.002), (.008, .002), (-.008, .002)], [V(q) for q in ((-.092, .000, .060), (-.066, -.030, .008), (0, -.052, -.010), (.066, -.030, .008), (.092, .000, .060))], "ink", up=(0, 1, .2))
    cover = Part()
    cover.add(h.part, PLACE)
    at = PLACE @ V((0, 0, .15))
    who.hang(cover, "casco", "head", at)
    t = Trunk(cut(1.0, .98, hem=.780), "canvas_red", lambda i, j: "ink" if i in (0, 1) else None, "ink")
    t.collar("ink", None, 1.1, .014, 1.385)
    t.placket("ink", 0, .012, high=1.385)
    for z in (1.055, 1.120):
        rows = [t.ring(z + dz, *(lambda r: (r[1] + o, r[2] + o, r[3]))(min(t.table, key=lambda r: abs(r[0] - z)))) for dz, o in ((-.016, -.004), (-.015, .006), (.015, .006), (.016, -.004))]
        t.part.loft(rows, "chrome" if z < 1.1 else "yellow_lt", caps=(False, False))
    who.wear(t.part, padre.skin_torso)
    for side in SIDES:
        p = sleeve(side, "canvas_red", "ink", "copper", 1.0, glove="iron")
        base.limb(p, [joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand")], (0, 1, 0), [(.40, .062, .066), (.40, .071, .075), (.52, .069, .073), (.52, .058, .062)], "chrome", sides=8)
        who.wear(p, padre.skin_arm(side))
    who.legs(trousers, "iron", "ink", "iron_lt", 1.0)
    who.shoes(shoes, {"stone": "iron_lt", "zocalo_red": "violet", "paper": "iron_lt", "stone_dk": "ink", "canvas": "white", "stone_lt": "white"})
    who.pelvis("iron")
    # The box: lid, reflective piping, a steaming bowl and the word everybody knows.
    p = Part()
    c = V((0, .362, 1.170))
    p.box((.440, .380, .440), c, "violet", .016)
    p.box((.452, .392, .060), c + V((0, 0, .215)), "violet_dk", .012)
    p.box((.448, .388, .014), c + V((0, 0, -.120)), "chrome", .003)
    behind = kit.frame(c + V((0, .1905, .108)), (-1, 0, 0), (0, 0, 1))
    kit.text(p, "DOMICILIOS", .050, behind, "white", 1.5, 1.9, lift=.0015)
    bowl = kit.frame(c + V((0, .1905, -.020)), (-1, 0, 0), (0, 0, 1))
    p.prism([(-.062, .012), (.062, .012), (.050, -.026), (.026, -.046), (-.026, -.046), (-.050, -.026)][::-1], .004, bowl, "yellow")
    p.prism([(-.070, .024), (.070, .024), (.070, .012), (-.070, .012)][::-1], .005, bowl, "white")
    for x in (-.030, 0, .030):
        p.prism([(x - .004, .034), (x + .004, .034), (x + .010, .046), (x + .003, .058), (x - .005, .058), (x + .002, .046)][::-1], .004, bowl, "white")
    for s in (1, -1):
        side = kit.frame(c + V((.2205 * s, 0, .070)), (0, s, 0), (0, 0, 1))
        kit.text(p, "A LA PUERTA", .034, side, "yellow", 1.5, 1.9, lift=.0015)
    who.hang(p, "caja", "pack", c)
    p = Part()
    for s in (1, -1):
        strap = [(.110, .176, 1.330), (.130, .100, 1.404), (.137, .030, 1.426), (.139, -.040, 1.414), (.139, -.100, 1.345), (.140, -.122, 1.250), (.146, -.112, 1.140), (.168, -.066, 1.050), (.182, .030, 1.005), (.150, .176, .995)]
        p.sweep([(-.021, -.006), (.021, -.006), (.021, .008), (-.021, .008)], [V((x * s, y, z)) for x, y, z in strap], "violet_dk", up=(s, -.3, .8))
    who.wear(p, lambda q: {"pack": 1} if q.y > .115 else {**{k: v * (1 - smooth(0, .115, q.y)) for k, v in padre.skin_torso(q).items()}, "pack": smooth(0, .115, q.y)})
    return who


def peaton_a():
    """Woman in her thirties: olive puffer jacket, ponytail and a woven shoulder bag."""
    who = Person("peaton_a", .94)
    f = Face("ivory", width=.96, jaw=.90, cheek=.030)
    f.nose(.84, .82)
    f.eyes(1.22, lid=.14, smile=.5, lash=1.0)
    f.brows("chestnut", .72, .003, 1.2, .16)
    f.smile(.0070, "lips", .029, 1.15)
    f.cheeks()
    f.ears("yellow")
    f.crop("chestnut", "chestnut_lt", (.214, .200, .166, .140, .112, .080, .074), 1.07, 1.10, .020, seed=5, share=.22)
    tail = [(0, .108, .214), (0, .140, .222), (0, .176, .196), (0, .190, .140), (0, .184, .070), (0, .168, .010), (0, .160, -.020)]
    size = (.020, .024, .040, .046, .042, .028, .006)
    pts = [V(q) for q in tail]
    f.part.loft([base.section(q, (pts[min(i + 1, 6)] - pts[max(i - 1, 0)]).normalized(), (1, 0, 0), r, r * .9, 8) for i, (q, r) in enumerate(zip(pts, size))], "chestnut", colors=lambda i, j: "chestnut_lt" if (i + j) % 4 == 0 else None)
    f.part.lathe([(.022, -.010), (.030, -.008), (.030, .008), (.022, .010)], 8, (0, .128, .220), "magenta", turn=Matrix.Rotation(math.radians(-72), 3, "X"))
    who.head(f)
    t = puffer(who, "olive", "olive_dk", None, .93, .98, bust=.020, skin="ivory", scale=1.0)
    who.legs(trousers, "blue_wood", "blue_wood_dk", "blue_wood_lt", .90)
    who.shoes(shoes, {"stone": "white", "zocalo_red": "flower_pink", "paper": "white", "stone_dk": "white_dk", "canvas": "white", "stone_lt": "white_dk"})
    who.pelvis("blue_wood")
    # Woven bag: a soft bucket with stepped figures, its strap across the chest.
    p = Part()
    c = V((.236, .020, .790))
    n, rows = 12, []
    for z, w, d in ((-.150, .030, .050), (-.140, .056, .086), (-.095, .070, .104), (-.050, .072, .108), (-.005, .070, .106), (.040, .066, .100), (.085, .060, .094), (.100, .062, .096), (.100, .050, .084), (.060, .046, .080)):
        rows.append([c + V((math.cos(math.tau * i / n) * w, math.sin(math.tau * i / n) * d, z)) for i in range(n)])

    def weave(i, j):
        if i in (1, 6):
            return "wool_dk"
        if i in (2, 4):
            return "wool_dk" if j % 3 == 0 else None
        if i == 3:
            return None if j % 3 == 0 else "wool_dk" if j % 3 == 1 else None
        return "wool_red" if i == 7 else "wool_dk" if i > 7 else None
    p.loft(rows, "wool_lt", caps=(True, True), colors=weave)
    path = [c + V((0, .094, .080)), V((.206, .096, .980))] + [t.back(x, z, .014)[0] for x, z in ((.130, 1.080), (.050, 1.180), (-.030, 1.290))] + [t.over(x, y, .012) for x, y in ((-.096, .050), (-.108, -.005), (-.104, -.052))] + \
           [t.front(x, z, .016)[0] for x, z in ((-.080, 1.310), (-.020, 1.200), (.050, 1.090), (.120, .990))] + [V((.206, -.066, .930)), c + V((0, -.096, .080))]
    p.sweep([(-.016, -.004), (.016, -.004), (.016, .004), (-.016, .004)], path, "wool_red", up=(0, -.2, 1))
    who.wear(p, lambda q: {"hips": .75, "spine": .25} if q.z < .91 else padre.skin_torso(q))
    return who


def peaton_b():
    """Grandfather out for bread: flat cap, thick glasses, quilted vest over a jersey."""
    who = Person("peaton_b", .95)
    f = Face("ivory", width=.97, jaw=.96, cheek=-.020, chin=.004, tall=1.03, socket=True)
    f.nose(1.10, 1.14, .006)
    f.eyes(1.0, lid=.40, smile=.7)
    f.brows("white_dk", 1.35, .001, .8, .10)
    f.smile(.0065, "clay", .032, .85, .0560)
    f.lines(1.0, .035)
    f.moustache("white_dk", None, .80, .55)
    f.ears()
    f.fringe_of_hair("white_dk", "hair_grey", 1.06, .190)
    f.glasses("ink", .0255, .0185, True)
    # Flat cap pulled towards the brow.
    dome = lambda k, z, dy, tip: [V((f.at(j, .198).x * k, (f.at(j, .198).y - .006) * k * 1.04 + .002 + dy, z + tip * -f.at(j, .198).y)) for j in range(12)]
    f.part.loft([dome(1.02, .200, 0, -.10), dome(1.10, .200, 0, -.10), dome(1.17, .222, -.004, -.10), dome(1.14, .248, -.010, -.16), dome(.86, .272, -.012, -.18), dome(.35, .280, -.010, -.16)], "stone_dk", caps=(False, True),
                colors=lambda i, j: "seat_dk" if i == 1 else "stone" if (i + j) % 3 == 0 and i > 1 else None)
    f.visor("seat_dk", .210, .038, .070, .016, -.108)
    who.head(f)
    t = puffer(who, "khaki", "adobe_dk", None, .92, .90, sleeves=False, collar=False, zip_="wood")
    t.neckline("zocalo_blue", [(-.046, 1.410), (0, 1.318), (.046, 1.410)], .012, wide=.09)
    t.part.loft([base.section((0, .000, z), (0, -.10, 1), (0, -1, 0), w, d, 10) for z, w, d in ((1.405, .086, .084), (1.424, .080, .080), (1.468, .068, .070), (1.468, .058, .060))], "zocalo_blue", caps=(False, False), colors=lambda i, j: "wool_blue" if j % 2 else None)
    who.arms("zocalo_blue", "wool_blue", "ivory", .88)
    who.legs(trousers, "wood_lt", "wood", None, .92)
    who.shoes(shoes, plain("wood_dk", "ink", "wood"))
    who.pelvis("wood_lt")
    return who


def peaton_c():
    """Student: navy puffer, black cap, magenta backpack and grey joggers."""
    who = Person("peaton_c", 1.03)
    f = Face("cocoa", width=.99, jaw=.98, cheek=.015)
    f.nose(1.28, .86)
    f.eyes(1.16, lid=.18, smile=.5)
    f.brows("ink", .95, .002, 1.0, 0)
    f.grin("lips_dk", .032, .0170)
    f.ears()
    f.fringe_of_hair("ink", "hair", 1.03, .186, (.090, .080, .076))
    f.dome((.212, .206, .190, .172, .160, .150, .148), 1.15, "iron", "iron_lt", .034, "ink")
    f.visor("iron", .208, .082, .072, .014, -.104, "ink")
    f.part.box((.018, .018, .008), (0, .004, .292), "iron_lt", .003)
    for s in (1, -1):
        f.part.box((.003, .006, .024), (.012 * s, -.120, .243), "magenta", 0, turn=Matrix.Rotation(math.radians(34 * s), 3, "Y"))
    who.head(f)
    t = puffer(who, "navy", "navy_dk", "navy_lt", 1.0, .98, skin="cocoa")
    who.legs(trousers, "steel_dk", "iron_lt", None, .98)
    who.shoes(shoes, {"stone": "yellow_lt", "zocalo_red": "ink", "paper": "white", "stone_dk": "yellow", "canvas": "white", "stone_lt": "white_dk"})
    who.pelvis("steel_dk")
    p = Part()
    p.box((.290, .150, .400), (0, .225, 1.165), "magenta", .034, taper=(.88, .82))
    p.box((.230, .060, .200), (0, .312, 1.080), "magenta_dk", .020, taper=(.92, .78))
    p.box((.200, .012, .012), (0, .338, 1.160), "ink", .002)
    p.box((.262, .010, .012), (0, .296, 1.300), "ink", .002, turn=Matrix.Rotation(math.radians(6), 3, "X"))
    for s in (1, -1):
        strap = [(.105, .162, 1.340), (.128, .100, 1.408), (.137, .030, 1.434), (.139, -.040, 1.424), (.139, -.108, 1.350), (.140, -.142, 1.250), (.148, -.132, 1.140), (.176, -.076, 1.050), (.196, .030, 1.005), (.140, .168, 1.000)]
        p.sweep([(-.021, -.006), (.021, -.006), (.021, .010), (-.021, .010)], [V((x * s, y, z)) for x, y, z in strap], "magenta_dk", up=(s, -.3, .8))
    who.wear(p, lambda q: {"pack": 1} if q.y > .115 else {**{k: v * (1 - smooth(0, .115, q.y)) for k, v in padre.skin_torso(q).items()}, "pack": smooth(0, .115, q.y)})
    return who


PEOPLE = {f.__name__: f for f in (dona_rosa, don_hernando, don_alvaro, vecino_camiseta, vecina_cartera, domiciliario, peaton_a, peaton_b, peaton_c)}


# -- movement ---------------------------------------------------------------------------------
SPEEDS = {"walk": 1.3}
ARMS = ("clavicle", "upper_arm", "forearm", "hand")


def toward(pose, side, k, place):
    """Take an arm part of the way (0..1) from where it is to where `place` puts it."""
    names = [f"{n}.{side}" for n in ARMS]
    before = {n: pose.turn[n].to_quaternion() for n in names}
    place()
    for n in names:
        after = pose.turn[n].to_quaternion()
        pose.turn[n] = before[n].slerp(after, min(1, max(0, k))).to_matrix()


def standing(t, nod=1.0):
    """At ease; the left arm stays low, because it may be carrying something."""
    pose = Pose()
    breath = swell(t * 2)
    pose.hips = V((-.014 + .008 * wave(t), .012, .917 + .002 * breath))
    pose.spine(rot(Y, 1.6) @ rot(Z, 2), rot(Y, .6) @ rot(X, 1), rot(Z, -2) @ rot(X, 2 + 1.0 * breath), rot(X, 3), rot(Z, 8 * nod * wave(t) - 1) @ rot(Y, 2 * nod * wave(t + .2)) @ rot(X, 1 + 1.5 * nod * wave(t * 2 + .2)))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, -.4 * breath)
    pose.leg("r", -.02, out=.012, yaw=9)
    pose.leg("l", .06, out=.030, yaw=12)
    pose.arm("r", 3 + breath, 16, 9, shrug=1.4 * breath)
    pose.arm("l", 3 - breath, 13, 10, shrug=1.4 * breath)
    return pose


def idle(t):
    return standing(t)


def walk(t):
    return lucia.gait(t, "walk", 32 / 54, .335, .046, 13, 46, .884, .012, .03, .018, 2.5, 6, (15, 1, 12, 10, 10), out=-.010)


def talk(t):
    """Right hand tells the story, the left one only backs it up."""
    pose = standing(t, 0)
    a, b, c = wave(t), wave(t * 2 + .1), wave(t * 4)
    pose.spine(rot(Y, 1.6 + a) @ rot(Z, 2 + 2 * a), rot(Y, .6) @ rot(X, 1), rot(Z, -2 + 5 * wave(t + .1)) @ rot(X, 3 + 1.5 * b), rot(X, 3), rot(Z, 5 * a) @ rot(Y, 4 * wave(t + .3)) @ rot(X, 1 + 4 * wave(t * 3)))
    pose.leg("r", -.02, out=.012, yaw=9)
    pose.leg("l", .06, out=.030, yaw=12)
    show = smooth(.03, .14, t) - smooth(.40, .50, t) + .75 * (smooth(.55, .65, t) - smooth(.88, .98, t))
    pose.arm("l", 5 + 4 * show, 17 + 10 * show, 10)
    pose.arm("r", 6, 24, 9)
    toward(pose, "r", .12 + .88 * show, lambda: pose.grab("r", (.255 + .035 * b, -.300 - .020 * c, 1.130 + .030 * c), (.55, .55, -.70), (.05 + .20 * b, -.95, .30), (-.55, .10, .85), shrug=2))
    return pose


def wave_hand(t):
    """Greets with the right arm."""
    pose = standing(t, 0)
    beat = wave(t * 4)
    pose.spine(rot(Y, 3), rot(Y, 2), rot(Y, 2.5) @ rot(X, 0) @ rot(Z, 3), rot(X, 1), rot(Y, -5 + 1.5 * wave(t * 2)) @ rot(X, -2) @ rot(Z, 2))
    pose.leg("r", -.02, out=.012, yaw=9)
    pose.leg("l", .06, out=.030, yaw=12)
    pose.arm("l", 3, 14, 10)
    pose.grab("r", (.330 + .042 * beat, -.250, 1.450 - .006 * beat * beat), (.60, .30, -.80), (.10 + .40 * beat, -.10, 1), (0, -1, -.08), shrug=5)
    return pose


SEAT = (0, .060, .568)


def sit(t):
    """On a seat 45 cm high, hands on the knees. The hips stay over the origin."""
    pose = Pose()
    breath = swell(t * 2)
    pose.hips = V(SEAT)
    pose.spine(rot(X, -4), rot(X, 1), rot(X, 5 + 1.0 * breath), rot(X, 4), rot(Z, 14 * wave(t)) @ rot(X, 2 + 1.5 * wave(t * 2)))
    pose.turn["pack"] = pose.turn["chest"] @ rot(X, -.4 * breath)
    pose.leg("r", .360, yaw=8, out=.020)
    pose.leg("l", .390, yaw=10, out=.026)
    for side in SIDES:
        pose.grab(side, (.128, -.128, .640), (.62, .25, .70), (-.18, .10, -1), (-.10, 1, .12), frame=f"thigh.{side}")
    return pose


REACH = (30, 80)            # frames between which the hand of `buy` is out


def buy(t):
    """Holds out the right hand, palm up, and takes it back. Begins and ends standing."""
    f = t * CLIPS["buy"][0]
    out = keyed(f, ((0, 0), (REACH[0], 1), (REACH[1], 1), (122, 0), (150, 0)))
    pose, rest = standing(0), standing(0)
    pose.spine(rot(Y, 1.6) @ rot(Z, 2 + 4 * out), rot(Y, .6) @ rot(X, 1 + 4 * out), rot(Z, -2 + 10 * out) @ rot(X, 3 + 8 * out), rot(X, 3 + 4 * out), rot(Z, -1) @ rot(Y, 2 * wave(.2) * (1 - out)) @ rot(X, 1 + 1.5 * wave(.2) + 5 * out))
    pose.turn.update({n: padre.mixed(rest, pose, smooth(0, .15, out))[n] for n in ("hips", "spine", "chest", "neck", "head", "pack")})
    pose.leg("r", -.02, out=.012, yaw=9)
    pose.leg("l", .06, out=.030, yaw=12)
    pose.arm("r", 4, 16, 9, shrug=1.4)
    pose.arm("l", 2, 13, 10, shrug=1.4)
    dip = .015 * math.sin(math.pi * min(1, max(0, (f - REACH[0]) / (REACH[1] - REACH[0]))))
    toward(pose, "r", out, lambda: pose.grab("r", (.165, -.440, 1.120 - dip), (.45, .35, -.85), (-.10, -1, .10), (-.12, .10, 1), shrug=2))
    return pose


CLIPS = {"idle": (240, idle), "walk": (54, walk), "talk": (240, talk), "sit": (240, sit), "wave": (120, wave_hand), "buy": (150, buy)}
STEP = {"idle": 6, "sit": 6, "talk": 3, "wave": 2, "buy": 2}


def clips():
    """The clips alone, on a bare copy of the bones."""
    begin()
    rig = lucia.armature("vecinos_rig")
    lucia.animate(rig, CLIPS, step=STEP, lag=False)
    return rig


def deliver(name):
    begin()
    rig, out = PEOPLE[name]().build()
    print("STATS %-16s" % name, {n: kit.stats([o])[0] for n, o in out.items()}, "total", sum(kit.stats([o])[0] for o in out.values()), kit.stats(list(out.values()))[1:])
    kit.save_blend(name)
    path = lucia.export(name, rig, list(out.values()), animations=False)
    print("EXPORT", path, os.path.getsize(path))


# -- pictures -------------------------------------------------------------------------------------
VIEWS = {**padre.VIEWS, "face": ((.30, -1.30, 1.66), (0, 0, 1.585), 85), "half": ((.85, -1.02, 1.68), (0, 0, 1.585), 85), "profile": ((1.35, 0, 1.64), (0, 0, 1.585), 85), "nape": ((-.7, 1.2, 1.72), (0, 0, 1.56), 80),
         "bust": ((.5, -1.9, 1.55), (0, 0, 1.30), 60), "met": ((.4, -2.0, 1.65), (0, 0, 1.25), 40), "feet": ((.75, -1.0, .60), (.02, -.03, .10), 60), "rear": ((-1.3, 3.2, 1.75), (0, 0, .92), 50), "other": ((-3.4, 0, 1.0), (0, 0, .88), 50),
         "front": ((1.1, -3.3, 1.45), (0, 0, .90), 50), "lap": ((1.5, -2.4, 1.3), (0, -.1, .75), 55)}


def look(folder, shots):
    """Quick pictures; every person is built once and posed by the shared clips."""
    begin()
    order = []
    for shot in shots:
        name = shot.split(":")[0]
        if name not in order:
            order.append(name)
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    for name in order:
        rig, out = PEOPLE[name]().build()
        lucia.animate(rig, CLIPS, step=STEP, lag=False)
        print("STATS %-16s" % name, {n: kit.stats([o])[0] for n, o in out.items()}, sum(kit.stats([o])[0] for o in out.values()))
        for shot in shots:
            who, clip, frame, view = shot.split(":")
            if who != name:
                continue
            for n, o in out.items():
                o.hide_render = n == "cartera_regazo" and clip != "sit" or n == "cartera" and clip == "sit"
            padre.show(rig, clip, int(frame))
            eye, target, lens = VIEWS[view]
            k = rig.scale[0]
            kit.shoot(os.path.join(folder, "v_" + shot.replace(":", "_") + ".png"), V(eye) * k, V(target) * k, lens, samples=24, size=(480, 560))
        for o in [*out.values(), rig]:
            bpy.data.objects.remove(o, do_unlink=True)
        for action in list(bpy.data.actions):
            bpy.data.actions.remove(action)


def preview(samples=96, path=None):
    """The delivered files: everybody in a row with the father for scale and, below, their faces."""
    bpy.context.scene.render.fps = FPS
    acts = lucia.bring("vecinos_clips")["vecinos_rig"]
    father = lucia.bring("padre")["padre"]
    clip = lambda name: lucia.clip_of(acts, name)
    crowd = (("domiciliario", "walk", 6, 24), ("peaton_b", "idle", 90, 14), ("dona_rosa", "buy", 55, 34), ("don_hernando", "talk", 160, 8), ("padre", "idle", 0, 0), ("don_alvaro", "idle", 30, -6), ("vecino_camiseta", "wave", 4, -8), ("vecina_cartera", "walk", 30, -26),
             ("peaton_a", "talk", 150, -16), ("peaton_c", "walk", 4, -34))
    rigs = {"padre": father}
    for n, (name, act, frame, turn) in enumerate(crowd):
        if name != "padre":
            kin = lucia.bring(name)
            rigs[name] = kin[name]
            for obj in kin.values():
                obj.hide_render = bool(obj.get("hidden"))
        size = rigs[name].scale.copy()
        lucia.freeze(rigs[name], lucia.clip_of(father, act) if name == "padre" else clip(act), frame)
        lucia.stand(rigs[name], -3.06 + .68 * n, .16 * (n % 2), turn)
        rigs[name].scale = size
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    with tempfile.TemporaryDirectory() as folder:
        file = lambda name: os.path.join(folder, name + ".png")
        kit.shoot(file("all"), (0, -9.2, 1.75), (0, 0, .90), 49, (1920, 700), samples)
        pieces, left = [(file("all"), 0, 0)], 0
        faces = [q[0] for q in crowd if q[0] != "padre"]
        for n, name in enumerate(faces):
            rig = rigs[name]
            lucia.freeze(rig, clip("idle"), 0)
            k, x, y = rig.scale[0], rig.location.x, rig.location.y
            lucia.stand(rig, x, y, 0)
            for other in rigs.values():
                for obj in (other, *other.children_recursive):
                    obj.hide_render = other != rig or bool(obj.get("hidden"))
            wide = 214 if n < 3 else 213
            kit.shoot(file(name), (x + .34 * k, y - 1.42 * k, 1.63 * k), (x, y, 1.595 * k), 78, (wide, 380), samples)
            pieces.append((file(name), left, 700))
            left += wide
        lucia.tile(path or os.path.join(kit.PREVIEWS, "vecinos.png"), (1920, 1080), pieces)


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2:])
    elif wanted[:1] == ["preview"]:
        preview(*map(int, wanted[1:2]), *wanted[2:3])
    elif wanted[:1] == ["clips"]:
        rig = clips()
        path = lucia.export("vecinos_clips", rig, [])
        print("EXPORT", path, os.path.getsize(path))
    else:
        for name in wanted or PEOPLE:
            kit.reset()
            deliver(name)
