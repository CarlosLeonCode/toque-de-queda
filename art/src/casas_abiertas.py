"""The houses of La Candelaria with their rooms: `casa_<name>_abierta`.

The street side comes from casas.py and casa_candelaria.py, piece by piece, so that an
open house can take the place of its closed model. Behind it every wall face belongs to
the room that sees it, and a hollow wall is closed by the lining of its openings.

Metres, Z up, street towards -Y; the ground floor is finished at z = G. Each house is one
file: `front`, `floor_0`, `floor_1` (with the ceiling below it), `roof` (with the last
ceiling), `patio`; `door_*` and `shutter_*` move, `after_*` belongs to the disaster,
`light_*` and `spot_*` are marks. `open` is in degrees about the vertical axis, with the
same sign in Blender (z) and in glTF (y); `lift` is in metres.

Run: Blender --background --factory-startup --python casas_abiertas.py [-- NAME...]
     ... -- check NAME...  |  -- look DIR NAME VIEW...  |  -- preview [NAME...]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import apartamento as apto
import calle
import carrito_arepas
import casa_candelaria as casa
import casas
import kit
import torre
from kit import GLASS, GLOW, frame, text

V = Vector
UP = V((0, 0, 1))
G = .12                     # finished ground floor, level with the street door
YARD = .05                  # paving of the patio
SLAB = .20                  # upper floor, from its boards to the plaster below
SIDE, BACK, T = .20, .20, .10          # side walls, back wall, partitions
THIN = .165                 # upper street wall: its doors fold back against it
STAIR = .94
RUN = .25


# -- low-poly versions of the kit's solids ----------------------------------------
class Part(kit.Part):
    """The kit's part without the bevels and sides that a room this size does not show."""

    def box(self, size, at=(0, 0, 0), color="stone", chamfer=0.0, *rest, **more):
        return super().box(size, at, color, chamfer if chamfer >= .020 and min(size) > .07 else 0, *rest, **more)

    def lathe(self, profile, sides, at=(0, 0, 0), color="stone", *rest, **more):
        return super().lathe(profile, min(sides, 8), at, color, *rest, **more)


ROD = apto.rod


def rod(p, path, r, color, sides=4, closed=False):
    return ROD(p, path, r, color, min(sides, 4), closed)


for module in (apto, torre, carrito_arepas):
    module.Part = Part
for module in (apto, torre):
    module.rod = rod
from apartamento import at, block, face_of, flat, quad, round_points, sheet, spin, star


def flip(m):
    """A frame that faces the other way, around its own v axis."""
    return m @ spin(180, "Y")


def area(outline):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1])) / 2


# -- a house ------------------------------------------------------------------------
class House:
    def __init__(self, name, layout):
        self.name = name
        self.upper = casa.FLOOR or 99
        self.turns = {}                     # leaves that open less than their neighbours
        self.rng = random.Random(name)
        self.layout = layout
        self.parts, self.moving, self.marks, self.gaps, self.pieces = {}, [], [], [], []

    def __getitem__(self, key):
        return self.parts.setdefault(key, Part())

    # -- openings and walls
    def gap(self, axis, lo, hi, z0, z1, planes, key="floor_0", lining="wood", casing=(1, 1), sill=None):
        """Opening through a wall that runs along `axis`, between its two faces. The walls
        that are built later leave it free; `lining` closes the hollow between them."""
        self.gaps.append((axis, lo, hi, z0, z1, planes))
        if not lining:
            return
        p, (near, far) = self[key], planes
        w = (lambda c, n, z: V((c, n, z))) if axis == "x" else (lambda c, n, z: V((n, c, z)))
        along = V((1, 0, 0)) if axis == "x" else V((0, 1, 0))
        for c, look in ((lo, along), (hi, -along)):
            quad(p, [w(c, near, z0), w(c, far, z0), w(c, far, z1), w(c, near, z1)], lining, look)
        quad(p, [w(lo, near, z1), w(hi, near, z1), w(hi, far, z1), w(lo, far, z1)], lining, -UP)
        quad(p, [w(lo, near, z0), w(hi, near, z0), w(hi, far, z0), w(lo, far, z0)], lining if sill in (None, "ledge") else sill, UP)
        for plane, s, wanted in ((near, -1, casing[0]), (far, 1, casing[1])):
            if not wanted:
                continue
            k, m = .07, face_of((lo, plane), (hi, plane)) if axis == "x" else face_of((plane, lo), (plane, hi))
            if s * (m @ V((0, 0, 1)) - m @ V((0, 0, 0)))[1 if axis == "x" else 0] < 0:
                m = face_of((hi, plane), (lo, plane)) if axis == "x" else face_of((plane, hi), (plane, lo))
            rim(p, m, (0, hi - lo, z0, z1), lining)
            if sill == "ledge":
                ns, cs = sorted((plane, plane + s * .05)), (lo - k - .03, hi + k + .03)
                block(p, *((cs, ns) if axis == "x" else (ns, cs)), (z0 - .04, z0), lining, 0)

    def walls(self, key, outline, z0, z1, hi, lo=None, line=1.0, skip=(), skirt=None, band=None):
        """Faces around a room, seen from inside; `outline` runs clockwise from above."""
        if area(outline) > 0:
            outline = outline[::-1]
        p = self[key]
        for i, (a, b) in enumerate(zip(outline, outline[1:] + outline[:1])):
            if i in skip:
                continue
            k = 0 if abs(a[1] - b[1]) < 1e-6 else 1
            run, plane = abs(b[k] - a[k]), a[1 - k]
            holes = []
            for axis, c0, c1, h0, h1, planes in self.gaps:
                if axis == "xy"[k] and any(abs(plane - q) < .004 for q in planes) and min(a[k], b[k]) - 1e-4 <= c0 and c1 <= max(a[k], b[k]) + 1e-4 and h0 < z1 and h1 > z0:
                    holes.append((*sorted((abs(c0 - a[k]), abs(c1 - a[k]))), h0, h1))
            place = face_of(a, b)
            holes = [(*h[:2], h[2] - (.005 if h[2] <= z0 + 1e-4 else 0), h[3]) for h in holes]
            us = sorted({0, run, *(u for h in holes for u in h[:2])})
            edge = z0 + line
            zs = sorted({z0 - .005, z1, *([edge] if lo else []), *(z for h in holes for z in h[2:] if z0 < z < z1)})
            for u0, u1 in zip(us, us[1:]):
                for v0, v1 in zip(zs, zs[1:]):
                    u, v = (u0 + u1) / 2, (v0 + v1) / 2
                    if u1 - u0 > 1e-5 and not any(h[0] < u < h[1] and h[2] < v < h[3] for h in holes):
                        p.face([place @ V(q) for q in ((u0, v0, 0), (u1, v0, 0), (u1, v1, 0), (u0, v1, 0))], lo if lo and v < edge else hi)
            for color, v0, v1, out in ((skirt, z0, z0 + .10, .014), (band, edge - .02, edge + .02, .003)):
                if not color:
                    continue
                spans, u = [], 0
                for h in sorted(h for h in holes if h[2] < v1 and h[3] > v0):
                    spans.append((u, h[0] - .07))
                    u = h[1] + .07
                for u0, u1 in spans + [(u, run)]:
                    if u1 - u0 > .02:
                        flat(p, place, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], color, out)
                        if out > .01:
                            p.face([place @ V(q) for q in ((u0, v1, out), (u1, v1, out), (u1, v1, 0), (u0, v1, 0))], color)

    # -- floors
    def floor(self, key, rects, z, style, a, *tones, size=.42, border=None):
        """Tiles or boards over a union of rectangles (x0, x1, y0, y1). They end a hair below
        `z`, so that whatever stands on them hides what is under it."""
        p, rng = self[key], self.rng
        z -= .003
        put = lambda pts, color, lift: quad(p, [(x, y, z + lift) for x, y in pts], color, UP)
        if style == "boards":
            for x0, x1, y0, y1 in rects:
                n = max(1, round((y1 - y0) / size))
                for i in range(n):
                    b, t = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                    cuts = [x0, x1] if x1 - x0 < 1.6 else [x0, x0 + (x1 - x0) * rng.uniform(.3, .7), x1]
                    for c, d in zip(cuts, cuts[1:]):
                        put([(c, b), (d, b), (d, t), (c, t)], rng.choice((a, *tones)), .0015)
            return
        for x0, x1, y0, y1 in rects:
            put([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], a, 0)
        inside = lambda x, y: any(r[0] - 1e-4 <= x <= r[1] + 1e-4 and r[2] - 1e-4 <= y <= r[3] + 1e-4 for r in rects)
        x0, x1, y0, y1 = min(r[0] for r in rects), max(r[1] for r in rects), min(r[2] for r in rects), max(r[3] for r in rects)
        nx, ny = round((x1 - x0) / size), round((y1 - y0) / size)
        dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
        for i in range(nx):
            for j in range(ny):
                cx, cy = x0 + dx * (i + .5), y0 + dy * (j + .5)
                if not all(inside(cx + s * dx * .499, cy + t * dy * .499) for s in (-1, 1) for t in (-1, 1)):
                    continue
                edge = border and not all(inside(cx + s * dx, cy + t * dy) for s, t in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if edge:
                    put([(cx - dx / 2, cy - dy / 2), (cx + dx / 2, cy - dy / 2), (cx + dx / 2, cy + dy / 2), (cx - dx / 2, cy + dy / 2)], border, .0015)
                elif style == "checks" and (i + j) % 2:
                    put([(cx - dx / 2, cy - dy / 2), (cx + dx / 2, cy - dy / 2), (cx + dx / 2, cy + dy / 2), (cx - dx / 2, cy + dy / 2)], tones[0], .0015)
                elif style == "diamonds":
                    put([(cx - dx * .38, cy), (cx, cy - dy * .38), (cx + dx * .38, cy), (cx, cy + dy * .38)], tones[0], .0015)
                    if inside(cx + dx, cy + dy):
                        k, x, y = .15, cx + dx / 2, cy + dy / 2
                        put([(x - dx * k, y), (x, y - dy * k), (x + dx * k, y), (x, y + dy * k)], tones[-1], .0015)
                elif style == "stars" and (i + j) % 2:
                    r, q = .46, .16
                    for s, t in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                        put([(cx, cy), (cx + dx * q * (s + t), cy + dy * q * (t - s)), (cx + dx * r * s, cy + dy * r * t), (cx + dx * q * (s - t), cy + dy * q * (t + s))], tones[(s == 0) % len(tones)], .0015)

    def ceiling(self, key, rects, z, color, beams=None, step=.95):
        """Plaster seen from below, with beams across the short side if they have a colour."""
        p = self[key]
        for x0, x1, y0, y1 in rects:
            quad(p, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], color, -UP)
            if not beams:
                continue
            across = x1 - x0 < y1 - y0
            n = max(1, round((y1 - y0 if across else x1 - x0) / step))
            for i in range(n):
                c = (y0 + (y1 - y0) * (i + .5) / n) if across else (x0 + (x1 - x0) * (i + .5) / n)
                xs, ys = ((x0, x1), (c - .055, c + .055)) if across else ((c - .055, c + .055), (y0, y1))
                block(p, xs, ys, (z - .11, z + .01), beams, 0)

    # -- stairs
    def flight(self, key, start, way, across, n, rise, colors, width=STAIR, run=RUN, sides=(0, 0), base=None, arrive=True, tile=None):
        """`n` risers from the corner `start`; `across` leads to the other edge. `sides` close
        the near and the far flank down to `base`: a colour, or a colour and how many steps
        of it are in sight. The last riser meets a floor or a landing."""
        p, o, d, s = self[key], V(start), V((*way, 0)), V((*across, 0))
        riser, tread, nose = colors
        base = o.z if base is None else base
        for i in range(n):
            a, low, top = o + d * run * i, o.z + rise * i, o.z + rise * (i + 1)
            c = lambda u, v, z: V((a.x, a.y, 0)) + d * u + s * v + UP * z
            quad(p, [c(0, 0, low), c(0, width, low), c(0, width, top), c(0, 0, top)], riser, -d)
            if tile:
                for k in range(3):
                    v, m, r = width * (k + .5) / 3, (low + top) / 2 - .012, .055
                    quad(p, [c(-.002, v - r * 1.5, m), c(-.002, v, m - r), c(-.002, v + r * 1.5, m), c(-.002, v, m + r)], tile, -d)
            deep = run if i < n - 1 else 0
            quad(p, [c(-.022, 0, top + .001), c(-.022, width, top + .001), c(.03, width, top + .001), c(.03, 0, top + .001)], nose, UP)
            quad(p, [c(-.022, 0, top - .035), c(-.022, width, top - .035), c(-.022, width, top + .001), c(-.022, 0, top + .001)], nose, -d)
            if deep:
                quad(p, [c(.03, 0, top), c(.03, width, top), c(deep, width, top), c(deep, 0, top)], tread, UP)
                for v, wanted, look in ((0, sides[0], -s), (width, sides[1], s)):
                    wanted, last = wanted if isinstance(wanted, tuple) else (wanted, n)
                    if wanted and i < last:
                        quad(p, [c(0, v, base), c(deep, v, base), c(deep, v, top), c(0, v, top)], wanted, look)

    def rail(self, key, path, color, bars="iron", height=.92, gap=.16, posts=(1, 1), drop=.0, foot=.06):
        """Handrail over a polyline on the floor or on the noses of the steps."""
        p = self[key]
        path = [V(q) for q in path]
        for k, (a, b) in enumerate(zip(path, path[1:])):
            long = V((b.x - a.x, b.y - a.y, 0)).length
            n = max(1, round(long / gap))
            for i in range(n):
                q = a.lerp(b, (i + .5) / n)
                r = .010
                p.loft([[q + V((x * r, y * r, z)) for x, y in ((-1.2, -.7), (1.2, -.7), (0, 1.3))] for z in (-drop, height - .02)], bars, caps=(False, False))
            p.sweep([(-.030, -.020), (.030, -.020), (.022, .022), (-.022, .022)], [a + UP * height, b + UP * height], color)
            if a.z == b.z and foot:
                p.sweep([(-.014, -.012), (.014, -.012), (.014, .012), (-.014, .012)], [a + UP * foot, b + UP * foot], bars, caps=(False, False))
        for i, q in enumerate(path):
            if posts[0 if i == 0 else -1] if i in (0, len(path) - 1) else True:
                block(p, (q.x - .04, q.x + .04), (q.y - .04, q.y + .04), (q.z - drop, q.z + height + .07), color, 0)

    # -- contents
    def put(self, key, label, piece, m=Matrix(), wall=False):
        """Stand a piece of furniture in a room and remember it for the checks."""
        first = len(self[key].bm.faces)
        self[key].add(piece, m)
        self.pieces.append((key, label, [m @ v.co for v in piece.bm.verts], [[v.index for v in f.verts] for f in self.indexed(piece)], (first, len(self[key].bm.faces))))

    @staticmethod
    def indexed(piece):
        piece.bm.verts.index_update()
        return piece.bm.faces

    def spot(self, name, x, y, z):
        self.marks.append((f"spot_{name}", (x, y, z)))

    def light(self, name, x, y, z):
        self.marks.append((f"light_{name}", (x, y, z)))

    def bulb(self, key, name, x, y, top, low, color="green_wood"):
        """Hanging lamp and its mark."""
        p = Part()
        bulb(p, x, y, top, low, color)
        self.put(key, f"lamp {name}", p, wall=True)
        self.light(name, x, y, low - .04)

    def leaf(self, name, part, hinge, degrees, **more):
        self.moving.append((name, part, tuple(hinge), {"open": float(degrees), **more}))

    def door(self, name, axis, lo, hi, z0, z1, plane, into, hinge="lo", degrees=95, colors=("wood_dk", "wood", "wood_lt"), rows=(1, 1.3), glass=()):
        """Single door flush with the wall face at `plane`, opening towards `into` (+1, -1)."""
        w, h, t = hi - lo - .012, z1 - z0 - .012, .040
        c = dict(wood_dk=colors[0], wood=colors[1], wood_lt=colors[2])
        q = Part()
        q.box((w, h, t - .006), (w / 2, h / 2, 0), colors[0])
        for turn in (Matrix(), flip(Matrix.Translation((w, 0, 0)))):
            q.add(panels(w, h, rows, glass, c), turn @ Matrix.Translation((0, 0, t / 2 - .003)))
        for side in (1, -1):
            q.box((.035, .12, .012), (w - .055, 1.0, side * (t / 2 + .006)), "iron")
            q.box((.11, .022, .020), (w - .09, 1.02, side * (t / 2 + .028)), "chrome_dk")
        start, s = (lo, 1) if hinge == "lo" else (hi, -1)
        n = plane - into * (t / 2 + .004)
        d = V((s, 0, 0)) if axis == "x" else V((0, s, 0))
        look = V((0, into, 0)) if axis == "x" else V((into, 0, 0))
        foot = V((start + s * .006, n, z0 + .006)) if axis == "x" else V((n, start + s * .006, z0 + .006))
        p = Part()
        p.add(q, frame(foot, d, UP))
        pin = V((start + s * .004, plane + into * .004, z0)) if axis == "x" else V((plane + into * .004, start + s * .004, z0))
        self.leaf(name, p, pin, math.copysign(degrees, d.cross(look).z))

    # -- the finished file
    def build(self):
        root = kit.empty(self.name)
        objects = [root]
        cull(self)
        for key, part in self.parts.items():
            objects.append(part.finish(key, root))
        for name, part, pivot, told in self.moving:
            obj = part.finish(name, root, at=pivot)
            for k, value in told.items():
                obj[k] = value
            objects.append(obj)
        for name, place in self.marks:
            mark = kit.empty(name)
            mark.parent, mark.location = root, place
            mark.empty_display_type, mark.empty_display_size = "PLAIN_AXES", .15
            objects.append(mark)
        assert len({o.name for o in objects}) == len(objects) and not any("." in o.name for o in objects), [o.name for o in objects]
        return objects


DIRECTIONS = [V((r * math.cos(a), r * math.sin(a), z)) for z, r, n, k in ((.97, .24, 3, 0), (.72, .69, 6, .3), (.38, .92, 7, .1), (.12, .99, 6, .5)) for a in [math.tau * (i + k) / n for i in range(n)]]


def samples(face):
    """Points spread over a face, a third of a metre apart at most."""
    pts = [v.co for v in face.verts]
    middle = sum(pts, V()) / len(pts)
    found = [middle] + [middle.lerp(q, .93) for q in pts]
    if face.calc_area() < .05:
        return found
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n = max(1, math.ceil((b - a).length / .30))
        m = max(1, math.ceil(max((a - middle).length, (b - middle).length) / .30))
        found += [middle.lerp(a.lerp(b, (i + .5) / n), (j + .8) / m) for i in range(n) for j in range(m)]
    return found


def sights(face, tree, z=.0006):
    """What a face looks at: the sky (None) and the fronts of other faces, by index."""
    n, seen = face.normal, {}
    turn = n.to_track_quat("Z", "Y").to_matrix()
    rays = [turn @ d for d in DIRECTIONS]
    for q in samples(face):
        for ray in rays:
            place, normal, index, far = tree.ray_cast(q + n * z, ray)
            if place is None or (normal.dot(ray) < 0 and far > .03):
                seen[index] = seen.get(index, 0) + 1
    return seen


def unseen(parts, ground=True):
    """Faces of these parts that no eye can reach: undersides on floors, backs against
    walls, whatever lies in the attic or inside the hollow walls. A face can be seen if it
    looks at the sky or at another face that can."""
    points, faces, every = [], [], []
    for part in parts:
        part.bm.normal_update()
        part.bm.verts.index_update()
        base = len(points)
        points += [v.co.copy() for v in part.bm.verts]
        for f in part.bm.faces:
            if f.material_index != GLASS:
                faces.append([base + v.index for v in f.verts])
                every.append((part, f))
    if ground:
        base = len(points)
        points += [V(q) for q in ((-40, -40, -.004), (-40, 40, -.004), (40, 40, -.004), (40, -40, -.004))]
        faces.append([base, base + 1, base + 2, base + 3])
    tree = BVHTree.FromPolygons(points, faces, epsilon=1e-6)
    views = [sights(f, tree) if f.calc_area() > 1e-9 else {} for _, f in every]
    open_, seers = [False] * len(every), {}
    for i, view in enumerate(views):
        for k in view:
            if k is not None:
                seers.setdefault(k, []).append(i)
    queue = [i for i, view in enumerate(views) if view.get(None, 0) > 1]
    for i in queue:
        open_[i] = True
    light = [0] * len(every)
    while queue:
        k = queue.pop()
        for i in seers.get(k, ()):
            if not open_[i]:
                light[i] += views[i][k]
                if light[i] > 1:
                    open_[i] = True
                    queue.append(i)
    return [q for q, shown in zip(every, open_) if not shown]


def cull(house):
    """Drop those faces from the rooms and, leaf by leaf, from the doors."""
    lasting = {k: p for k, p in house.parts.items() if not k.startswith("after_")}
    for parts, ground in [(list(lasting.values()), True)] + [([part], False) for _, part, *_ in house.moving]:
        gone = {}
        for part, face in unseen(parts, ground):
            gone.setdefault(id(part), (part, []))[1].append(face)
        for key, base in (("floor_0", G), ("floor_1", house.upper), ("patio", YARD)) if ground else ():
            if key in lasting:                              # undersides that no eye gets below
                part, found = gone.setdefault(id(lasting[key]), (lasting[key], []))
                known = set(found)
                found += [f for f in lasting[key].bm.faces if f not in known and f.normal.z < -.95 and base < f.calc_center_median().z < base + .80]
        for part, found in gone.values():
            if ground:
                key = next(k for k, p in lasting.items() if p is part)
                print("CULL %-10s %5d of %5d" % (key, sum(len(f.verts) - 2 for f in found), sum(len(f.verts) - 2 for f in part.bm.faces)))
            bmesh.ops.delete(part.bm, geom=found, context="FACES_ONLY")


# -- the street side ------------------------------------------------------------------
def panels(w, h, rows, glass, c, pane="wall_white"):
    """The room side of a leaf in (u, v, n): flat frame, raised fields, lit panes."""
    p = Part()
    m, stile = Matrix(), min(.085, w * .17)
    flat(p, m, [(0, 0), (w, 0), (w, h), (0, h)], c["wood"], .001)
    v, total = 0, sum(rows)
    for i, r in enumerate(rows):
        low, high = v / total * h + stile * (.5 if i else 1), (v + r) / total * h - stile * (.5 if i < len(rows) - 1 else 1)
        v += r
        a, b = stile, w - stile
        flat(p, m, [(a, low), (b, low), (b, high), (a, high)], c["wood_dk"], .002)
        k = .016
        if i in glass:
            flat(p, m, [(a + k, low + k), (b - k, low + k), (b - k, high - k), (a + k, high - k)], pane, .003)
            p.box((b - a, .022, .008), ((a + b) / 2, (low + high) / 2, .005), c["wood"])
        else:
            loop = lambda q, n: [(a + q, low + q, n), (b - q, low + q, n), (b - q, high - q, n), (a + q, high - q, n)]
            p.loft([loop(k, .002), loop(k + .028, .012)], c["wood_lt"], caps=(False, True))
    return p


def strip(part, box):
    """Take the dark room of the closed model out of its walls."""
    x0, x1, y0, y1, z0, z1 = box
    e = 2e-3
    gone = [f for f in part.bm.faces if all(x0 - e < v.co.x < x1 + e and y0 - e < v.co.y < y1 + e and z0 - e < v.co.z < z1 + e for v in f.verts)]
    bmesh.ops.delete(part.bm, geom=gone, context="FACES_ONLY")


def deepen(part, opening, y):
    """Open the dark recess of a door or a window up to the room's wall face."""
    x0, x1, z0, z1 = opening
    e, back = 2e-3, casa.F + .20
    blind = [f for f in part.bm.faces if all(abs(v.co.y - back) < e and x0 - e < v.co.x < x1 + e and z0 - e < v.co.z < z1 + e for v in f.verts)]
    assert blind, opening
    verts = {v for f in blind for v in f.verts}
    bmesh.ops.delete(part.bm, geom=blind, context="FACES_ONLY")
    for v in verts:
        v.co.y = y


def pierce(part, x0, x1, z0, z1, color):
    """Opening in the back wall of the closed model, plinth included."""
    D = casa.D
    seen = [f for f in part.bm.faces if all(abs(v.co.y - D) < 1e-4 for v in f.verts)]
    bmesh.ops.delete(part.bm, geom=part.cut(seen, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], "Y"), context="FACES_ONLY")
    if z0 > .8:
        return
    foot = [f for f in part.bm.faces if all(D - .02 < v.co.y < D + .07 and v.co.z < .83 for v in f.verts) and not all(abs(v.co.y - D) < 1e-4 for v in f.verts)]
    bmesh.ops.delete(part.bm, geom=part.cut(foot, [(x0, z0), (x1, z0), (x1, 2), (x0, 2)], "Y"), context="FACES_ONLY")
    quad(part, [(x0, D - .01, z0), (x1, D - .01, z0), (x1, D + .06, z0), (x0, D + .06, z0)], "stone_dk", UP)
    for x, look in ((x0, 1), (x1, -1)):
        quad(part, [(x, D, z0), (x, D + .06, z0), (x, D + .06, .76), (x, D + .025, .82), (x, D, .82)], color, (look, 0, 0))


def street_leaves(h, name, opening, y, thick, rows, glass, c, outside, turn):
    """Both leaves of a street door: the approved side out, the same joinery inside."""
    x0, x1, z0, z1 = opening
    for side, tag in ((-1, "l"), (1, "r")):
        part, (a, b, low, high) = outside(side)
        part_in = panels(b - a, high - low, rows, glass, c)
        part.add(part_in, frame((b, y + thick / 2, low), (-1, 0, 0), UP))
        if side < 0:                                        # strip that covers the joint
            part.box((.045, .012, high - low), (b, y + thick / 2 + .007, (low + high) / 2), c["wood_dk"])
        hinge = (x0 if side < 0 else x1, y + thick / 2 + .013, z0)
        wide = h.turns.get(f"{name}_{tag}", turn)
        h.leaf(f"{name}_{tag}", part, hinge, wide if side < 0 else -wide)


def window_inside(h, opening, y, plane, c, key, curtain=None, sill=True):
    """Room side of a street window whose leaves end at `y`."""
    x0, x1, z0, z1 = opening
    h.gap("x", x0, x1, z0, z1, (plane,), lining=None)
    p, mid = h[key], (x0 + x1) / 2
    for a, b in ((x0, mid - .005), (mid + .005, x1)):
        p.add(panels(b - a, z1 - z0, (1, 1), (0, 1), c), frame((b, y, z0), (-1, 0, 0), UP))
    block(p, (mid - .022, mid + .022), (y, y + .014), (z0, z1), c["wood_dk"], 0)
    m = face_of((x1, plane), (x0, plane))
    rim(p, m, (0, x1 - x0, z0, z1), c["wood"], sill)
    if sill:
        block(p, (x0 - .10, x1 + .10), (plane, plane + .07), (z0 - .04, z0), c["wood"], 0)
    if curtain:
        h.put(key, "curtain", drapes(x1 - x0 + .36, .70 if z0 - .9 > 0 else 1.5, *curtain), frame(((x0 + x1) / 2, plane, z1 + .16), (-1, 0, 0), UP), wall=True)


def rim(p, m, hole, color, sill=False, w=.07, lift=.004):
    """Painted border around an opening."""
    u0, u1, v0, v1 = hole
    for pts in ([(u0 - w, v0), (u0, v0), (u0, v1 + w), (u0 - w, v1 + w)], [(u1, v0), (u1 + w, v0), (u1 + w, v1 + w), (u1, v1 + w)], [(u0, v1), (u1, v1), (u1, v1 + w), (u0, v1 + w)]):
        flat(p, m, pts, color, lift)


def drapes(w, drop, a, b, folds=4, share=.24):
    """Two short curtains on a rod, in (u, v, n) from the middle of the rod."""
    p = Part()
    rod(p, [(-w / 2 - .05, 0, .06), (w / 2 + .05, 0, .06)], .011, "wood_dk")
    for s in (-1, 1):
        block(p, (s * w / 2 - .012, s * w / 2 + .012), (-.012, .012), (0, .06), "iron", 0)
        rows = [[(s * (w / 2 - w * share * (1 - .25 * t * t) * j / folds), .01 - drop * t, .06 + (.022 if j % 2 else -.018)) for j in range(folds + 1)] for t in (1, .5, 0)]
        sheet(p, rows if s < 0 else [r[::-1] for r in rows], lambda i, j: (a, b)[j % 2])
    return p


def facade(h, back=()):
    """Everything the street sees, from the modules of the closed houses. `back` lists the
    openings of the rear wall. Returns the colours."""
    W, D, F, TOP, FLOOR = casa.W, casa.D, casa.F, casa.TOP, casa.FLOOR
    front, low, high = h["front"], casa.F + casa.THICK, casa.F + THIN
    name = h.name.replace("_abierta", "")

    def double(name, box, turn, plane):
        """French door: hung just inside the thin wall."""
        x0, x1, z0, z1 = box
        w, tall = (x1 - x0) / 2 - .01, z1 - z0 - .03

        def outside(side):
            q = Part()
            a = x0 if side < 0 else x1 - w
            q.add(casa.leaf_panel(w, tall, c, (1.1, 1.4, 1.2), glass=(1, 2)), frame((a, F + .13, z0 + .015), (1, 0, 0), UP))
            return q, (a, a + w, z0 + .015, z0 + .015 + tall)
        street_leaves(h, name, box, F + .13, .05, (1.1, 1.4, 1.2), (1, 2), c, outside, turn)
        h.gap("x", *box, (plane,), lining=None)

    if name in casa.SCHEMES:
        c, rng = casa.SCHEMES[name], random.Random(23)
        walls = casa.walls(c, rng)
        t = casa.THICK
        strip(walls, (-W + t, W - t, F + t, D - t, .10, 2.62))
        for o in casa.FRENCH + [casa.UPPER]:
            deepen(walls, o, high)
        front.add(casa.balcony(c))

        def outside(side):
            q, w = Part(), (casa.DOOR[1] - casa.DOOR[0]) / 2 - .012
            x = casa.DOOR[0] + .004 if side < 0 else casa.DOOR[1] - .004
            q.add(casa.street_door(c, side), Matrix.Translation((x, F + .12, casa.DOOR[2] + .02)))
            return q, (*((x, x + w) if side < 0 else (x - w, x)), casa.DOOR[2] + .02, casa.DOOR[3] - .01)
        street_leaves(h, "door_street", casa.DOOR, F + .12, .06, (1, .8, 1.1, .8), (), c, outside, 88)
        h.gap("x", *casa.DOOR, (low,), lining=None)
        for i, o in enumerate(casa.FRENCH):
            double(f"door_balcony_{i + 1}", o, 162, high)
        casa.shutter_window(front, c, casa.UPPER, rng)
        casa.grille_window(front, c, casa.WINDOW)
    else:
        spec = casas.LAYOUTS[name]
        c, rng = spec["colors"], random.Random(sum(map(ord, name)))
        walls = casas.shell(spec, c, rng)
        if any(o[0] == "shop" for o in spec["openings"]):
            strip(walls, (-W + .2, W - .2, F + casa.THICK, F + casas.SHOP, .10, (FLOOR or TOP) - .25))
        seed, french = 40, 0
        for kind, *box in spec["openings"]:
            x0, x1, z0, z1 = box
            mid, wide = (x0 + x1) / 2, x1 - x0
            plane = high if z0 > 2.5 or (kind == "door" and wide < 1) else low
            if kind != "shop":
                deepen(walls, box, plane)
            if kind in ("door", "boarded"):
                def outside(side):
                    q, w = Part(), wide / 2 - .008
                    a = x0 if side < 0 else mid + .008
                    q.add(casa.leaf_panel(w, z1 - z0 - .02, c, (1.0, .8, 1.1, .8), thick=.06), frame((a, F + .12, z0 + .01), (1, 0, 0), UP))
                    kit.Part.lathe(q, [(.035, 0), (.045, .02), (.02, .05)], 8, (mid + side * .09, F + .075, 1.20), "iron", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"))
                    return q, (a, a + w, z0 + .01, z1 - .01)
                street_leaves(h, "door_street", box, F + .12, .06, (1, .8, 1.1, .8), (), c, outside, 162 if plane == high else 88)
                h.gap("x", *box, (plane,), lining=None)
            if kind == "french":
                french += 1
                double(f"door_balcony_{french}", box, 162, plane)
            if kind == "shutters":
                casa.shutter_window(front, c, box, rng)
            if kind == "grille":
                casa.grille_window(front, c, box)
            if kind == "blind":
                for s in (-1, 1):
                    front.add(casa.leaf_panel(wide / 2 - .005, z1 - z0, c, (1, 1), glass=(0, 1), thick=.04), frame((x0 if s < 0 else mid + .005, F + .12, z0), (1, 0, 0), UP))
            if kind in ("boarded", "blind"):
                seed += 1
                h["after_boards_door" if kind == "boarded" else "after_boards_window"].add(calle.boards(wide, (z1 - z0) * .92, seed, 5 if kind == "boarded" else 4), Matrix.Translation((mid, F - .035, z0 + .06)))
            if kind == "shop":
                casas.shop(kit.Part(), c, box, rng)          # the looted room, only for its share of the dice
                shutter(h, box)
                h.gap("x", *box, (low,), lining=None)
        front.add(casas.joinery({**spec, "openings": []}, c, rng))
        if spec.get("balcony"):
            front.add(casa.balcony(c))
    for x0, x1, z0, z1 in back:
        pierce(walls, x0, x1, z0, z1, c["base"])
    front.add(walls)
    front.add(casa.lamp(c))
    h["roof"].add(plain_rear(casa.roof(c, rng), c))
    return c


def plain_rear(part, c):
    """The rear slope is only seen from other roofs: long tiles, half as many, no rafters."""
    run = casa.D + casa.EAVE
    slope, side = math.tan(casa.PITCH), casa.W + .16
    ridge = casa.TOP - casa.EAVE * slope + .12 + run * slope
    tiles = [kit.NAMES.index(n) for n in ("tile_a", "tile_b", "tile_c", "tile_d")]
    part.bm.normal_update()
    layer = part.bm.faces.layers.int.get("color") or part.bm.faces.layers.int.verify()
    gone = []
    for f in part.bm.faces:
        q = f.calc_center_median()
        if q.y > .20 and f.calc_area() < .30 and abs(q.x) < side - .04:
            gone.append(f)
    bmesh.ops.delete(part.bm, geom=gone, context="FACES")
    rng, columns = random.Random(5), round(side * 2 / .52)
    m = frame((0, run, ridge - run * slope), (-1, 0, 0), (0, -math.cos(casa.PITCH), math.sin(casa.PITCH)))
    length, wide = run / math.cos(casa.PITCH), side * 2 / columns
    for i in range(columns):
        u = -side + wide * (i + .5)
        for k in range(2):
            v0, v1 = length * k / 2 - .05, min(length * (k + 1) / 2 + .02, length + .02)
            ring = lambda r, v, n: [m @ V(q) for q in ((u - r, v, n - .01), (u - r * .5, v, n + r * .5), (u + r * .5, v, n + r * .5), (u + r, v, n - .01))]
            low, high = ring(wide * .47, v0, .030), ring(wide * .43, v1, .006)
            color = rng.choices(["tile_a", "tile_b", "tile_c"], (5, 3, 2))[0]
            for j in range(3):
                quad(part, [low[j], low[j + 1], high[j + 1], high[j]], color, V((0, .4, 1)) + V((0, 0, 0)))
            if k == 0:
                quad(part, low, "tile_d", (0, 1, 0))
    return part


def shutter(h, box):
    """Roller shutter where the closed model has it; the lintel hides it once it is up."""
    F = casa.F
    x0, x1, z0, z1 = box
    mid, wide, low, slats = (x0 + x1) / 2, x1 - x0, z1 - .62, 7
    p = kit.Part()
    for i in range(slats):
        tall = (z1 - low) / slats
        p.box((wide, .035, tall * .92), (mid, F + .12, low + tall * (i + .5) + (.01 if i == 0 else 0)), "steel" if i % 2 else "steel_dk", .008)
    p.box((wide, .05, .06), (mid, F + .12, low - .02), "steel_dk", .01, turn=Matrix.Rotation(math.radians(1.5), 3, "Y"))
    for s in (-1, 1):
        h["front"].box((.05, .07, z1 - z0), (mid + s * (wide / 2 - .025), F + .12, (z0 + z1) / 2), "steel_dk")
    h.moving.append(("shutter_shop", p, (mid, F + .12, low - .05), {"lift": .66}))


# -- light versions of what every home has -------------------------------------------
def soft(p, size, at_, color, k=.03, turn=None):
    """Cushion: a box whose upper edges are taken off."""
    w, d, h = (q / 2 for q in size)
    m = Matrix.Translation(at_) @ (turn.to_4x4() if turn else Matrix())
    ring = lambda a, b, z: [m @ V(q) for q in ((-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z))]
    p.loft([ring(w, d, -h), ring(w, d, h - k), ring(w - k, d - k, h)], color)


def gas_cylinder():
    """Orange cylinder with its collar, for the stove."""
    p = Part()
    p.lathe([(.150, 0), (.160, .06), (.160, .50), (.07, .60)], 8, (0, 0, 0), "orange", caps=(False, True))
    p.lathe([(.105, .575), (.105, .69)], 6, (0, 0, 0), "orange", caps=(False, False))
    inner = p.lathe([(.100, .575), (.100, .69)], 6, (0, 0, 0), "clay", caps=(False, False))
    bmesh.ops.reverse_faces(p.bm, faces=[f for f in inner if f.is_valid])
    p.box((.05, .05, .09), (0, 0, .64), "wall_ochre")
    return p


def geranium(h=.17, r=.10, color="flower_red", rng=random, pot="clay"):
    """Clay pot with a clump of leaves and three heads of flowers."""
    p = Part()
    rim_ = "tile_c" if pot == "clay" else pot
    p.lathe([(r * .68, 0), (r * .98, h * .72), (r * 1.10, h)], 6, (0, 0, 0), pot, colors=[pot, rim_])
    turn, z, k = rng.uniform(0, 1), h + r * .55, r * 1.3
    rings = [[(k * q * rng.uniform(.82, 1.15) * math.cos(math.tau * (i + turn + t) / 5), k * q * rng.uniform(.82, 1.15) * math.sin(math.tau * (i + turn + t) / 5), z + k * (v + rng.uniform(-.1, .1))) for i in range(5)] for q, v, t in ((.5, -.5, 0), (1.05, .05, .3), (.0, .95, .6))]
    rings[-1] = [(0, 0, z + k * .95)] * 5
    p.loft(rings, "leaf", colors=lambda i, j: "leaf_dk" if (i + j) % 3 == 0 else "leaf")
    for i in range(3):
        a, q = math.tau * i / 3 + rng.uniform(-.4, .4), r * rng.uniform(.55, .95)
        p.lathe([(0, -.030), (.042, 0), (0, .030)], 4, (q * math.cos(a), q * math.sin(a), h + r * rng.uniform(1.35, 1.8)), color, caps=(False, False))
    return p


def bulb(p, x, y, top, low, color="green_wood"):
    """Hanging lamp with an enamel shade, pale inside."""
    rod(p, [(x, y, top), (x, y, low + .17)], .006, "ink", 3)
    p.lathe([(.020, .20), (.050, .150), (.155, .045)], 8, (x, y, low), color, caps=(True, False))
    inner = p.lathe([(.153, .045), (.040, .145)], 8, (x, y, low), "canvas", caps=(False, False))
    bmesh.ops.reverse_faces(p.bm, faces=[f for f in inner if f.is_valid])
    p.lathe([(.0, .0), (.034, .035), (.018, .12)], 6, (x, y, low), "lamp", slot=GLOW, caps=(False, False))


def sofa(w=1.62, d=.76, body="wool", dark="wool_dk", cushions=("wool_red", "wall_ochre"), seats=2):
    """Back at y = 0; its seat is at .45 and its back ends at .84."""
    p = Part()
    p.box((w - .10, d - .10, .20), (0, -d / 2, .22), dark)
    for x in (-1, 1):
        for y in (-.09, -d + .09):
            p.box((.05, .05, .12), (x * (w / 2 - .10), y, .06), "wood_dk")
        soft(p, (.14, d - .03, .48), (x * (w / 2 - .07), -d / 2, .36), body, .035)
    step = (w - .30) / seats
    for i in range(seats):
        x = -w / 2 + .15 + step * (i + .5)
        soft(p, (step - .012, d - .20, .14), (x, -d / 2 - .07, .385), body, .030)
    soft(p, (w - .28, .17, .52), (0, -.12, .60), body, .040, Matrix.Rotation(math.radians(-7), 3, "X"))
    for i, color in enumerate(cushions):
        x = (w / 2 - .33) * (1 if i else -1)
        m = Matrix.Translation((x, -.30, .60)) @ spin(-20, "X") @ spin(14 if i else -10, "Y")
        ring = lambda k, n: [m @ V(q) for q in ((-k, n, -k), (k, n, -k), (k, n, k), (-k, n, k))]
        p.loft([ring(.10, -.075), ring(.165, 0), ring(.10, .06)], color)
    return p


def armchair(body="knit", dark="knit_dk", throw=("canvas", "wall_white_dk")):
    """Grandmother's chair, centred, with a crocheted throw over its back."""
    p = Part()
    w, d = .80, .74
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((.05, .05, .11), (x * (w / 2 - .07), y * (d / 2 - .07), .055), "wood_dk")
        soft(p, (.15, d - .04, .46), (x * (w / 2 - .075), -.02, .34), body, .040)
    p.box((w - .10, d - .06, .20), (0, 0, .20), dark)
    soft(p, (w - .31, d - .20, .15), (0, -.07, .365), body, .035)
    tilt = Matrix.Rotation(math.radians(-8), 3, "X")
    soft(p, (w - .10, .16, .66), (0, d / 2 - .10, .60), body, .045, tilt)
    if throw:
        m = Matrix.Translation((0, d / 2 - .10, .60)) @ spin(-8, "X")
        xs = [-.20 + .40 * i / 4 for i in range(5)]
        rows = [[(x, .06, .338) for x in xs], [(x, -.086, .338) for x in xs], [(x, -.090, .12) for x in xs], [(x, -.094, -.02 - (.05 if i % 2 else 0)) for i, x in enumerate(xs)]]
        sheet(p, [[m @ V(q) for q in row] for row in rows[::-1]], lambda i, j: throw[(i + j) % 2])
    return p


def pot(r=.14, h=.12, color="iron_lt", lid="steel_dk", sides=8):
    """Cooking pot with its lid and two ears."""
    p = Part()
    p.lathe([(r * .7, 0), (r * .95, h * .3), (r, h)], sides, (0, 0, 0), color, caps=(False, False))
    p.lathe([(r * 1.05, h), (r * .9, h + .022), (0, h + .035)], sides, (0, 0, 0), lid, caps=(False, False))
    p.box((.035, .035, .03), (0, 0, h + .045), "ink")
    for s in (-1, 1):
        p.box((.035, .07, .016), (s * (r + .015), 0, h * .8), "ink")
    return p


def chocolate_jug():
    """Aluminium jug with its wooden whisk, the molinillo."""
    p = Part()
    p.lathe([(.074, 0), (.076, .075), (.050, .145), (.060, .20)], 8, (0, 0, 0), "steel", colors=["steel", "steel", "steel_dk"], caps=(False, False))
    p.lathe([(.056, .190), (.0, .188)], 8, (0, 0, 0), "wood_dk", caps=(False, False))
    p.loft([[(-.045, -.022, .165), (-.045, .022, .165), (-.045, 0, .120)], [(-.088, -.004, .202), (-.088, .004, .202), (-.084, 0, .196)]], "steel")
    rod(p, [(.050, 0, .135), (.205, 0, .185)], .013, "wood")
    rod(p, [(.0, 0, .17), (.030, .018, .345)], .009, "wood_lt")
    p.box((.036, .036, .036), (.031, .019, .36), "wood_lt", turn=Matrix.Rotation(.4, 3, "Z"))
    return p


def bucket(color="wall_blue", water=True, r=.135, h=.27):
    p = Part()
    p.lathe([(r * .75, 0), (r, h)], 8, (0, 0, 0), color, caps=(False, False))
    inner = p.lathe([(r * .92, h * .72), (r * .99, h)], 8, (0, 0, 0), color, caps=(False, False))
    bmesh.ops.reverse_faces(p.bm, faces=[f for f in inner if f.is_valid])
    flat(p, Matrix.Translation((0, 0, h * .73)), round_points(0, 0, r * .92, 8), "glass_lt" if water else "ink")
    rod(p, [(-r, 0, h - .01), (-r * .7, -r * .9, h * .62), (r * .7, -r * .9, h * .62), (r, 0, h - .01)], .006, "steel", 3)
    return p


def radio(body="zocalo_red", face="canvas"):
    """Small set with a long antenna, centred on its base."""
    p = Part()
    p.box((.30, .10, .18), (0, 0, .09), body)
    m = frame((0, -.05, .09), (1, 0, 0), UP)
    flat(p, m, [(-.135, -.075), (.135, -.075), (.135, .075), (-.135, .075)], face, .002)
    flat(p, m, round_points(-.065, -.004, .056, 8), "plastic", .004)
    flat(p, m, round_points(-.065, -.004, .024, 6), "steel_dk", .005)
    flat(p, m, [(.010, .012), (.122, .012), (.122, .052), (.010, .052)], "led", .004)
    flat(p, m, [(.078, .014), (.084, .014), (.084, .050), (.078, .050)], "bus_red", .005)
    for x in (.036, .096):
        p.box((.034, .020, .034), (x, -.058, .058), "ink", turn=Matrix.Rotation(.6, 3, "Y"))
    rod(p, [(-.11, 0, .175), (-.11, 0, .215), (.11, 0, .215), (.11, 0, .175)], .008, "ink", 3)
    rod(p, [(.13, .03, .17), (.235, .045, .47)], .005, "chrome", 3)
    return p


def television(cloth=True, body="plastic"):
    """Heavy old set with its rabbit ears, under a lace cloth."""
    p = Part()
    p.box((.52, .30, .40), (0, 0, .21), body, taper=(.98, .92))
    p.box((.42, .16, .30), (0, .22, .21), "ink", taper=(.9, .8))
    m = frame((-.045, -.150, .22), (1, 0, 0), V((0, .038, 1)))
    a, b = .170, .132
    flat(p, m, [(-a * 1.1, -b * 1.12), (a * 1.1, -b * 1.12), (a * 1.1, b * 1.12), (-a * 1.1, b * 1.12)], "ink", .003)
    flat(p, m, [(-a, -b), (a, -b), (a, b), (-a, b)], "glass", .005)
    flat(p, m, [(-.10, -b), (-.04, -b), (.08, b), (.02, b)], "glass_lt", .006)
    for z, k in ((.31, .036), (.24, .036), (.16, .020)):
        p.box((k, .018, k), (.20, -.146, z), "chrome_dk", turn=Matrix.Rotation(.5, 3, "Y"))
    if cloth:
        p.add(lace(.42, .24, .10, teeth=5), Matrix.Translation((0, .11, .410)))
    for s in (-1, 1):
        rod(p, [(s * .02, .02, .41), (s * .17, .04, .66)], .005, "chrome", 3)
    p.box((.09, .06, .025), (0, .02, .422), "ink")
    return p


def wardrobe(w=.96, d=.50, h=1.92, colors=("wood", "wood_lt", "wood_dk"), glass=True):
    """Two doors, one of them with a mirror; back at y = 0."""
    p = Part()
    p.box((w, d, h - .06), (0, -d / 2, .06 + (h - .06) / 2), colors[0])
    p.box((w + .06, d + .04, .05), (0, -d / 2 - .008, h), colors[2])
    p.box((w - .06, d - .05, .06), (0, -d / 2, .03), colors[2])
    for s in (-1, 1):
        x = s * w / 4
        m = frame((x, -d - .022, h / 2), (1, 0, 0), UP)
        p.box((w / 2 - .03, .022, h - .18), (x, -d - .010, h / 2), colors[1])
        fields = [(-h * .30, .20), (h * .13, .27)] if s < 0 or not glass else [(0, .40)]
        for mid, half in fields:
            half *= h * .72
            flat(p, m, [(-w * .16, mid - half), (w * .16, mid - half), (w * .16, mid + half), (-w * .16, mid + half)], "glass_lt" if s > 0 and glass else colors[0], .001)
        p.box((.022, .026, .09), (s * .045, -d - .030, h * .48), "chrome")
    if glass:
        m = frame((w / 4, -d - .022, h / 2), (1, 0, 0), UP)
        flat(p, m, [(-w * .16, -.30), (-w * .10, -.46), (w * .16, .22), (w * .10, .38)], "plate", .002)
    return p


def drawers(w, d, h, rows, colors=("wood", "wood_lt", "wood_dk")):
    """Chest of drawers with its back at y = 0; its top is at `h` + .014."""
    p = Part()
    p.box((w, d, h - .06), (0, -d / 2, .06 + (h - .06) / 2), colors[0])
    p.box((w + .03, d + .02, .028), (0, -d / 2 - .004, h), colors[2])
    for x in (-1, 1):
        p.box((.05, d - .04, .06), (x * (w / 2 - .04), -d / 2, .03), colors[2])
    step = (h - .10) / rows
    for i in range(rows):
        z = .075 + step * (i + .5)
        p.box((w - .05, .020, step - .022), (0, -d - .006, z), colors[1])
        for x in (-1, 1) if w > .5 else (0,):
            p.box((.035, .022, .022), (x * w * .27, -d - .024, z), "chrome")
    return p


def chest(w=.84, d=.46, h=.46, colors=("wood_lt", "wood_dk", "iron")):
    """Old travelling trunk with iron bands; back at y = 0."""
    p = Part()
    p.box((w, d, h - .10), (0, -d / 2, (h - .10) / 2), colors[0])
    ring = lambda k, z: [(-w / 2 - .01, -d / 2 - k, z), (w / 2 + .01, -d / 2 - k, z), (w / 2 + .01, -d / 2 + k, z), (-w / 2 - .01, -d / 2 + k, z)]
    p.loft([ring(d / 2, h - .098), ring(d / 2, h - .05), ring(d / 2 - .06, h)], colors[1])
    for x in (-w * .32, w * .32):
        p.box((.045, .012, h - .02), (x, -d - .003, (h - .02) / 2), colors[2])
    p.box((.09, .022, .10), (0, -d - .008, h - .12), "wall_ochre")
    return p


def rug(w=1.7, d=1.1, field="wool_red", stripes=("canvas", "wool_dk"), n=3):
    """Woven rug: a field with bands at both ends, a few millimetres thick."""
    p = Part()
    z = .010
    quad(p, [(-w / 2, -d / 2, z), (w / 2, -d / 2, z), (w / 2, d / 2, z), (-w / 2, d / 2, z)], field, UP)
    for a, b in (((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)), ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2))):
        quad(p, [(*a, 0), (*b, 0), (*b, z), (*a, z)], stripes[1], V((a[0] + b[0], a[1] + b[1], 0)))
    for s in (-1, 1):
        for i in range(n):
            x = s * (w / 2 - .07 - i * .11)
            quad(p, [(x - .028, -d / 2, z + .001), (x + .028, -d / 2, z + .001), (x + .028, d / 2, z + .001), (x - .028, d / 2, z + .001)], stripes[i % 2], UP)
    k = d * .30
    flat(p, Matrix.Translation((0, 0, z)), [(-k * 1.3, 0), (0, -k), (k * 1.3, 0), (0, k)], stripes[0], .001)
    flat(p, Matrix.Translation((0, 0, z)), [(-k * .8, 0), (0, -k * .6), (k * .8, 0), (0, k * .6)], stripes[1], .002)
    return p


def candle(h=.10, r=.018, lit=True):
    p = Part()
    p.lathe([(r, 0), (r, h)], 6, (0, 0, 0), "canvas", caps=(False, True))
    if lit:
        p.lathe([(0, h), (.011, h + .018), (0, h + .045)], 4, (0, 0, 0), "lamp", slot=GLOW, caps=(False, False))
    return p


# -- furniture: back at y = 0, front towards -y; tables and loose things are centred ----
def legs(p, w, d, h, t, color, inset=.0):
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((t, t, h), (x * (w / 2 - t / 2 - inset), y * (d / 2 - t / 2 - inset), h / 2), color)


def table(w, d, h=.74, top="wood_lt", leg="wood"):
    p = Part()
    p.box((w, d, .036), (0, 0, h - .018), top)
    p.box((w - .12, d - .12, .07), (0, 0, h - .07), leg)
    legs(p, w, d, h - .03, .055, leg, .03)
    return p


def oilcloth(w, d, h, a, b, n=5, drop=.17):
    """Checked cloth over a table of this size."""
    p = Part()
    m = max(2, round(n * d / w))
    k = .006
    xs, ys = [(-w / 2 - k) + (w + 2 * k) * i / n for i in range(n + 1)], [(-d / 2 - k) + (d + 2 * k) * i / m for i in range(m + 1)]
    z = h + .003
    quad(p, [(xs[0], ys[0], z), (xs[-1], ys[0], z), (xs[-1], ys[-1], z), (xs[0], ys[-1], z)], a, UP)
    for i in range(n):
        for j in range(m):
            if (i + j) % 2:
                quad(p, [(xs[i], ys[j], z + .001), (xs[i + 1], ys[j], z + .001), (xs[i + 1], ys[j + 1], z + .001), (xs[i], ys[j + 1], z + .001)], b, UP)
    for c, run, look in (((ys[0]), xs, (0, -1, 0)), ((ys[-1]), xs, (0, 1, 0)), ((xs[0]), ys, (-1, 0, 0)), ((xs[-1]), ys, (1, 0, 0))):
        for i, (s, t) in enumerate(zip(run, run[1:])):
            f = (lambda u, v, o: (u, c + look[1] * o, v)) if look[0] == 0 else (lambda u, v, o: (c + look[0] * o, u, v))
            quad(p, [f(s, z, 0), f(t, z, 0), f(t, z - drop, .02), f(s, z - drop, .02)], b if i % 2 else a, look)
    return p


def lace(w, d, drop=.12, color="wall_white", teeth=6):
    """White cloth laid over something, with a pointed hem in front and at the sides."""
    p = Part()
    quad(p, [(-w / 2, -d, .003), (w / 2, -d, .003), (w / 2, 0, .003), (-w / 2, 0, .003)], color, UP)
    for a, b, look, n in (((-w / 2, -d), (w / 2, -d), (0, -1, 0), teeth), ((w / 2, -d), (w / 2, 0), (1, 0, 0), max(2, teeth // 2)), ((-w / 2, 0), (-w / 2, -d), (-1, 0, 0), max(2, teeth // 2))):
        a, b, o = V((*a, .003)), V((*b, .003)), V(look) * .004
        quad(p, [a + o, b + o, b + o - UP * drop * .4, a + o - UP * drop * .4], color, look)
        for i in range(n):
            s, t = a.lerp(b, i / n) + o - UP * drop * .4, a.lerp(b, (i + 1) / n) + o - UP * drop * .4
            quad(p, [s, t, s.lerp(t, .5) - UP * drop * .6], color, look)
    return p


def console(w=.95, d=.38, h=.52, wood=("wood", "wood_lt", "wood_dk"), doors=2):
    """Low cabinet with doors."""
    p = Part()
    p.box((w, d, h - .08), (0, -d / 2, .08 + (h - .08) / 2), wood[0])
    p.box((w + .03, d + .02, .025), (0, -d / 2 - .008, h + .006), wood[2])
    legs_ = [(x * (w / 2 - .04), y) for x in (-1, 1) for y in (-.05, -d + .05)]
    for x, y in legs_:
        p.box((.05, .05, .08), (x, y, .04), wood[2])
    for i in range(doors):
        x = -w / 2 + w * (i + .5) / doors
        m, a, b = frame((x, -d, h / 2 + .04), (1, 0, 0), UP), (w / doors - .04) / 2, (h - .15) / 2
        flat(p, m, [(-a, -b), (a, -b), (a, b), (-a, b)], wood[2], .001)
        flat(p, m, [(-a + .012, -b + .012), (a - .012, -b + .012), (a - .012, b - .012), (-a + .012, b - .012)], wood[1], .002)
        p.box((.02, .02, .06), (x + (.5 - i % 2) * 2 * (w / doors / 2 - .06), -d - .010, h / 2 + .06), "chrome_dk")
    return p


def shelf(w, d=.22, wood=("wood_lt", "wood")):
    """Board on two brackets; its top is at z = 0."""
    p = Part()
    p.box((w, d, .026), (0, -d / 2, -.013), wood[0])
    for x in (-1, 1):
        for a, b in ((0, 1),):
            c = x * (w / 2 - .10)
            p.loft([[(c - .012, 0, -.026), (c + .012, 0, -.026), (c + .012, 0, -.19), (c - .012, 0, -.19)], [(c - .012, -d + .03, -.026), (c + .012, -d + .03, -.026), (c + .012, -d + .03, -.045), (c - .012, -d + .03, -.045)]], wood[1])
    return p


def rocking_chair(wood="wood", seat="plank", cushion="wool_red"):
    p = Part()
    for s in (-1, 1):
        x = s * .25
        arc = [(x, y, .018 + .13 * (y / .48) ** 2) for y in (-.44, -.24, 0, .26, .50)]
        p.sweep([(-.018, -.018), (.018, -.018), (.018, .018), (-.018, .018)], arc, wood, up=(1, 0, 0))
        rod(p, [(x, -.20, .03), (x, -.24, .62)], .026, wood)
        rod(p, [(x, .20, .03), (x, .20, .42), (x, .40, 1.12)], .026, wood)
        p.box((.055, .52, .028), (x, .02, .635), "wood_lt")
    p.box((.50, .48, .035), (0, -.02, .42), seat)
    p.box((.42, .40, .06), (0, -.03, .465), cushion, .022)
    lean = lambda t: (.20 + .20 * t, .42 + .70 * t)
    for t, tall in ((.42, .05), (.97, .10)):
        y, z = lean(t)
        p.box((.48, .026, tall), (0, y, z), "wood_lt", turn=Matrix.Rotation(-.28, 3, "X"))
    for x in (-.12, 0, .12):
        (y0, z0), (y1, z1) = lean(.06), lean(.95)
        rod(p, [(x, y0, z0), (x, y1, z1)], .016, wood)
    return p


def chair(seat="plank", wood="wood"):
    """Straight wooden chair, looking towards -y."""
    p = Part()
    w, d, h = .40, .39, .45
    for x in (-1, 1):
        p.box((.034, .034, h), (x * (w / 2 - .02), -d / 2 + .02, h / 2), wood)
        p.box((.034, .034, .92), (x * (w / 2 - .02), d / 2 - .02, .46), wood)
    p.box((w, d, .032), (0, 0, h), wood)
    flat(p, Matrix.Translation((0, 0, h + .016)), [(-w / 2 + .03, -d / 2 + .03), (w / 2 - .03, -d / 2 + .03), (w / 2 - .03, d / 2 - .05), (-w / 2 + .03, d / 2 - .05)], seat, .002)
    for z in (.64, .84):
        p.box((w - .06, .020, .085), (0, d / 2 - .02, z), "wood_lt")
    return p


def stool(color="wall_blue", dark="blue_wood_dk"):
    """The plastic stool of every shop, with its arched sides."""
    p = Part()
    ring = lambda k, z: [(x * k, y * k, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p.loft([ring(.175, 0), ring(.135, .40), ring(.150, .405), ring(.150, .43)], color)
    for i in range(4):
        m = spin(90 * i) @ frame((0, -.1755, 0), (1, 0, 0), (0, .04 / .40, 1))
        flat(p, m, [(-.095, .0), (.095, .0), (.080, .20), (.045, .27), (-.045, .27), (-.080, .20)], dark, .002)
    flat(p, Matrix.Translation((0, 0, .43)), round_points(0, 0, .035, 6), dark, .001)
    return p


def bed(w=1.2, l=1.92, wood=("wood", "wood_dk"), stripes=("wool_red", "wool_lt", "wool", "wool_lt"), pillows=2, fold="wall_white"):
    """Head at y = 0; it reaches towards -y."""
    p = Part()
    p.box((w + .04, .045, .72), (0, -.025, .58), wood[0])
    flat(p, frame((0, -.048, .66), (1, 0, 0), UP), [(-w / 2 + .09, -.20), (w / 2 - .09, -.20), (w / 2 - .09, .14), (-w / 2 + .09, .14)], wood[1], .002)
    p.box((w + .04, .045, .34), (0, -l + .025, .37), wood[0])
    for x in (-1, 1):
        p.box((.07, .07, 1.02), (x * (w / 2 - .01), -.035, .51), wood[1])
        p.box((.07, .07, .60), (x * (w / 2 - .01), -l + .035, .30), wood[1])
        p.box((.035, l - .10, .16), (x * (w / 2 - .012), -l / 2, .27), wood[0])
    p.box((w - .05, l - .10, .20), (0, -l / 2, .42), "canvas", .035)
    for i in range(pillows):
        x = 0 if pillows == 1 else (i - .5) * w * .48
        p.box((w * (.42 if pillows == 2 else .62), .34, .11), (x, -.26, .565), "wall_white", .038, turn=Matrix.Rotation(math.radians(6), 3, "X"))
    top, foot, n, half = -.50, -l + .055, max(4, len(stripes)), w / 2 - .012
    for i in range(n):
        a, b = top + (foot - top) * i / n, top + (foot - top) * (i + 1) / n
        color = stripes[i % len(stripes)]
        quad(p, [(-half, a, .545), (half, a, .545), (half, b, .545), (-half, b, .545)], color, UP)
        for s in (-1, 1):
            quad(p, [(s * half, a, .545), (s * half, b, .545), (s * (half + .03), b, .24), (s * (half + .03), a, .24)], color, (s, 0, 0))
    p.box((w - .01, .16, .024), (0, top + .04, .548), fold)
    return p


def night_table(wood=("wood", "wood_lt", "wood_dk")):
    p = Part()
    legs(p, .42, .36, .55, .04, wood[2])
    p.box((.42, .36, .20), (0, 0, .46), wood[0])
    p.box((.46, .40, .024), (0, 0, .572), wood[2])
    p.box((.34, .012, .13), (0, -.184, .46), wood[1])
    p.box((.03, .02, .02), (0, -.196, .46), "chrome")
    p.box((.38, .32, .018), (0, 0, .16), wood[0])
    return Matrix.Translation((0, 0, 0)) and p


def small_lamp(shade="canvas", foot="clay"):
    p = Part()
    p.lathe([(.055, 0), (.065, .03), (.030, .11), (.018, .15), (.014, .20)], 7, (0, 0, 0), foot)
    p.lathe([(.125, .17), (.070, .32)], 8, (0, 0, 0), shade, caps=(False, False))
    p.lathe([(0, .17), (.030, .19), (.026, .25), (0, .27)], 6, (0, 0, 0), "lamp", slot=GLOW, caps=(False, False))
    flat(p, Matrix.Translation((0, 0, .318)), round_points(0, 0, .069, 8), shade)
    return p


def clock(color="wood", hour=4.2):
    p = Part()
    p.lathe([(.15, 0), (.15, .025), (.125, .035)], 8, (0, 0, 0), color)
    flat(p, Matrix.Translation((0, 0, .035)), round_points(0, 0, .118, 8), "plate", .001)
    for i in range(4):
        a = math.tau * i / 4
        p.face([V((.10 * math.cos(a) + x, .10 * math.sin(a) + y, .037)) for x, y in ((-.009, -.009), (.009, -.009), (.009, .009), (-.009, .009))], "ink")
    for turn, r in ((hour / 12, .060), (hour % 1, .092)):
        a = math.pi / 2 - math.tau * turn
        d, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)) * .006
        p.face([q + V((0, 0, .038)) for q in (-s, d * r - s * .4, d * r + s * .4, s)], "ink")
    return p


def photo(w, h, people, back="glass_lt", wood="wood_dk", mat="paper"):
    """Framed family picture. People are flat shapes without features:
    (place, height of the head, clothes, hair, skin)."""
    p = Part()
    p.box((w, h, .020), (0, 0, .010), wood)
    k, m = .028, Matrix.Translation((0, 0, .020))
    a, b = w / 2 - k, h / 2 - k
    flat(p, m, [(-a, -b), (a, -b), (a, b), (-a, b)], mat, .001)
    a, b = a - .016, b - .016
    flat(p, m, [(-a, -b), (a, -b), (a, b), (-a, b)], back, .002)
    for i, (u, top, cloth, hair, skin) in enumerate(people):
        u, v, r, lift = u * a, -b + top * 2 * b, b * .24, .003 + .0012 * i
        flat(p, m, [(max(-a, u - r * 1.9), -b), (min(a, u + r * 1.9), -b), (min(a, u + r * 1.5), v - r * 1.7), (u + r * .6, v - r), (u - r * .6, v - r), (max(-a, u - r * 1.5), v - r * 1.7)], cloth, lift)
        flat(p, m, round_points(u, v + r * .15, r * 1.18, 6), hair, lift + .0004)
        flat(p, m, round_points(u, v - r * .12, r * .92, 6), skin, lift + .0008)
    return p


def pegs(ruana=True, hat="felt", umbrella=True, stripes=("wool", "wool_dk", "wool_lt", "wool_red", "wool_lt", "wool_blue", "wool", "wool_dk")):
    """Row of pegs with a ruana, a hat and the umbrella that Bogotá asks for."""
    p = Part()
    p.box((.74, .080, .022), (0, 0, .011), "wood_lt")
    for u in (-.27, .0, .28):
        rod(p, [(u, .0, .015), (u, .018, .095)], .012, "wood_dk")
    if ruana:
        n = len(stripes)
        rows = [[(-.27 + half * (2 * j / n - 1), v - (.03 if v < -.7 and j % 2 else 0), puff + (.020 if j % 2 else -.010) * min(1, half * 6)) for j in range(n + 1)]
                for v, half, puff in ((.0, .035, .055), (-.12, .130, .075), (-.78, .220, .065))]
        sheet(p, rows[::-1], lambda i, j: stripes[j])
        sheet(p, [[r[0] for r in rows], [(r[0][0], r[0][1], .003) for r in rows]], lambda i, j: stripes[0])
        sheet(p, [[(r[-1][0], r[-1][1], .003) for r in rows], [r[-1] for r in rows]], lambda i, j: stripes[-1])
    if hat:
        p.lathe([(.155, .0), (.150, .014), (.088, .018), (.080, .045), (.068, .10)], 7, (0, -.05, .035), hat, colors=[hat, hat, "wool_red", hat], caps=(False, True))
    if umbrella:
        rod(p, [(.28, -.06, .05), (.255, .03, .070), (.305, .03, .070), (.305, -.12, .055)], .012, "wood")
        p.lathe([(.012, 0), (.034, .06), (.006, .52)], 5, (.305, -.12, .050), "ink", turn=Matrix.Rotation(math.pi / 2, 3, "X"))
    return p


def round_table(r=.27, h=.60, top="wood_lt", leg="wood_dk"):
    p = Part()
    p.lathe([(r, h - .03), (r, h)], 8, (0, 0, 0), top)
    p.lathe([(.16, 0), (.15, .03), (.03, .07), (.03, h - .03)], 6, (0, 0, 0), leg)
    return p


def altar():
    """Small altar on its table: a blue lady without a face, candles and flowers."""
    p = Part()
    p.add(console(.72, .34, .80, doors=2))
    p.add(lace(.78, .37, .20, teeth=7), Matrix.Translation((0, 0, .82)))
    z, y = .824, -.17
    arch = [(-.17, 0), (.17, 0), (.17, .42), (0, .57), (-.17, .42)]
    m = frame((0, -.012, z), (1, 0, 0), UP)
    p.loft([[m @ V((a, b, 0)) for a, b in arch], [m @ V((a, b, .03)) for a, b in arch]], "wall_ochre")
    flat(p, m, [(a * .84, .02 + b * .92) for a, b in arch], "wall_blue", .032)
    p.box((.16, .14, .05), (0, y, z + .025), "wood_lt")
    p.lathe([(.064, .05), (.044, .24), (.050, .30), (.0, .40)], 6, (0, y, z), "blue_wood_lt", caps=(False, False))
    p.box((.052, .03, .20), (0, y - .046, z + .155), "wall_white", taper=(.6, .6))
    p.lathe([(0, .315), (.024, .335), (.022, .365), (0, .38)], 6, (0, y - .030, z), "arepa", caps=(False, False))
    flat(p, frame((0, y + .06, z + .355), (1, 0, 0), UP), star(0, 0, .085, 8, .62), "yellow_lt", .001)
    for s in (-1, 1):
        p.add(candle(.11 if s < 0 else .075, .020, s < 0), at(s * .13, y - .08, z))
        p.lathe([(.030, 0), (.036, .06), (.022, .12)], 6, (s * .26, y - .01, z), "glass_lt", caps=(False, True))
        for i in range(3):
            a = math.tau * i / 3 + s
            p.lathe([(0, -.035), (.042, 0), (0, .03)], 4, (s * .26 + .040 * math.cos(a), y - .01 + .040 * math.sin(a), z + .16 + .03 * i), ("flower_red", "wall_white", "flower_pink")[i], caps=(False, False))
    return p


# -- kitchen things
def stove(w=.54, d=.56, color="plate"):
    """Enamel gas stove with four burners; its plate is at .87."""
    p = Part()
    p.box((w, d - .02, .80), (0, -d / 2, .45), color)
    p.box((w - .06, d - .08, .06), (0, -d / 2 + .01, .03), "ink")
    p.box((w - .10, .020, .42), (0, -d - .002, .36), "canvas")
    p.box((w - .24, .008, .20), (0, -d - .014, .38), "ink")
    rod(p, [(-w / 2 + .09, -d - .035, .60), (w / 2 - .09, -d - .035, .60)], .012, "chrome")
    for i in range(4):
        p.box((.040, .030, .040), (-w / 2 + .08 + i * (w - .16) / 3, -d - .005, .735), "ink")
    p.box((w + .004, d, .022), (0, -d / 2, .861), "steel")
    p.box((w - .02, .022, .30), (0, -.011, 1.02), color)
    for x in (-1, 1):
        for y in (-.17, -d + .15):
            flat(p, Matrix.Translation((x * w * .24, y, .872)), round_points(0, 0, .058, 6), "iron", .001)
            for turn in (45, -45):
                q = Matrix.Translation((x * w * .24, y, .881)) @ spin(turn)
                flat(p, q, [(-.10, -.008), (.10, -.008), (.10, .008), (-.10, .008)], "ink", .0)
    return p


def counter(w, d=.58, h=.86, sink=None, top="tile_a", body="wall_white", cloth=("wool_red", "canvas"), doors=False):
    """Masonry counter, open below behind a cloth; `sink` is the middle of its basin."""
    p = Part()
    for x in (-w / 2 + .035, w / 2 - .035):
        p.box((.07, d - .03, h - .05), (x, -d / 2 + .015, (h - .05) / 2), body)
    p.box((w - .14, d - .06, .07), (0, -d / 2 + .03, .035), "tile_b")
    slab = Part()
    slab.box((w + .02, d, .05), (0, -d / 2, h - .025), top)
    if sink is not None:
        slab.bm.normal_update()
        a, b = sink - .21, sink + .21
        rim_ = [(a, -.12), (b, -.12), (b, -d + .11), (a, -d + .11)]
        inner = slab.cut([f for f in slab.bm.faces if f.normal.z > .9], rim_, "Z")
        inner, _ = slab.sink(inner, (0, 0, -.13), "steel")
        slab.paint(inner, "steel_dk")
        rod(p, [(sink, -.06, h), (sink, -.06, h + .24), (sink, -.22, h + .24), (sink, -.22, h + .19)], .016, "chrome")
        p.box((.11, .03, .026), (sink, -.06, h + .035), "chrome_dk")
    slab.bm.normal_update()
    bmesh.ops.delete(slab.bm, geom=[f for f in slab.bm.faces if f.normal.z < -.9 and f.calc_area() > .3 * w * d], context="FACES_ONLY")
    p.add(slab)
    y, n = -d + .045, max(4, round((w - .14) / .13))
    if doors:
        k = max(1, round((w - .14) / .42))
        for i in range(k):
            x = -w / 2 + .07 + (w - .14) * (i + .5) / k
            p.box(((w - .14) / k - .01, .025, h - .13), (x, y, .07 + (h - .13) / 2), cloth[0])
            p.box((.02, .02, .09), (x + (w - .14) / k * .35, y - .02, h * .68), "chrome_dk")
    else:
        rows = [[(-w / 2 + .07 + (w - .14) * j / n, y + (.014 if j % 2 else -.014) * (1 + i), h - .055 - (h - .13) * i) for j in range(n + 1)] for i in (1, 0)]
        sheet(p, rows, lambda i, j: cloth[j % len(cloth)])
    return p


def splash(p, place, u0, u1, v0, v1, a="plate", b="wall_blue", side=.17):
    """Glazed tiles with a lozenge on every other one."""
    flat(p, place, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], a, .006)
    n, m = max(1, round((u1 - u0) / side)), max(1, round((v1 - v0) / side))
    du, dv = (u1 - u0) / n, (v1 - v0) / m
    for i in range(n):
        for j in range(m):
            if (i + j) % 2 == 0:
                u, v = u0 + du * (i + .5), v0 + dv * (j + .5)
                flat(p, place, [(u - du * .36, v), (u, v - dv * .36), (u + du * .36, v), (u, v + dv * .36)], b, .0075)
    flat(p, place, [(u0, v1), (u1, v1), (u1, v1 + .03), (u0, v1 + .03)], b, .0075)


def fridge(color="plate", h=1.55, w=.58, d=.56):
    p = Part()
    p.box((w, d - .06, h - .06), (0, -(d - .06) / 2, .06 + (h - .06) / 2), color, .022)
    for z0, z1 in ((.09, h * .68), (h * .69, h - .01)):
        block(p, (-w / 2 + .004, w / 2 - .004), (-d, -d + .055), (z0, z1), color, .020)
        block(p, (-w / 2 + .05, -w / 2 + .08), (-d - .035, -d + .002), (z1 - .30 if z0 < .5 else z0 + .05, z1 - .06 if z0 < .5 else z0 + .25), "chrome", 0)
    p.box((w - .06, d - .10, .06), (0, -d / 2 + .04, .03), "ink")
    return p


def greca(h=.44):
    """The tall aluminium coffee urn, with its tap."""
    p = Part()
    p.lathe([(.105, 0), (.105, .05), (.085, .06), (.085, h * .60), (.100, h * .62), (.100, h * .90), (.0, h)], 8, (0, 0, 0), "steel", colors=["steel_dk", "steel_dk", "steel", "chrome_dk", "chrome", "steel"], caps=(False, False))
    p.box((.036, .036, .05), (0, 0, h + .01), "ink")
    p.box((.022, .07, .022), (0, -.12, .13), "chrome")
    p.box((.016, .016, .06), (0, -.135, .165), "ink")
    for s in (-1, 1):
        p.box((.035, .03, h * .22), (s * .120, 0, h * .76), "ink")
    return p


def pan(r=.11):
    """Frying pan hung by its handle, in (u, v, n)."""
    p = Part()
    p.lathe([(r * .82, 0), (r, .035), (r * .92, .035), (r * .78, .010), (0, .010)], 8, (0, -.24, 0), "iron", caps=(True, False))
    p.box((.026, .20, .014), (0, -.06, .026), "ink")
    return p


def cup(color="plate", r=.036, h=.08):
    p = Part()
    p.lathe([(r * .85, 0), (r, h), (r * .8, h), (r * .7, h * .75), (0, h * .75)], 7, (0, 0, 0), color, colors=[color, color, "wool_dk", "wool_dk"], caps=(True, False))
    rod(p, [(r * .9, 0, h * .8), (r * 1.8, 0, h * .7), (r * 1.7, 0, h * .3), (r * .85, 0, h * .2)], .006, color, 3)
    return p


def dish(r=.12, color="plate", food=None):
    p = Part()
    p.lathe([(r * .55, 0), (r, .022), (r * .6, .010), (0, .010)], 8, (0, 0, 0), color, caps=(True, False))
    if food:
        p.lathe([(r * .5, .010), (r * .3, .04), (0, .045)], 7, (0, 0, 0), food, caps=(False, False))
    return p


def goods(p, x0, x1, y, z, rng, deep=.14, tall=(.10, .22), colors=("canvas_red", "yellow", "card", "wall_blue", "cart_green", "canvas", "orange"), gap=.02, cans=.35):
    """Row of packets and tins along x, all standing on z."""
    x = x0
    while x < x1 - .06:
        color, h = rng.choice(colors), rng.uniform(*tall)
        if rng.random() < cans:
            r = min(.045, deep / 2)
            if x + 2 * r > x1:
                break
            p.lathe([(r, 0), (r, h * .7)], 6, (x + r, y, z), color, caps=(False, True))
            x += 2 * r + gap
        else:
            w = rng.uniform(.09, .15)
            if x + w > x1:
                break
            d = deep * rng.uniform(.6, .95)
            p.box((w, d, h), (x + w / 2, y, z + h / 2), color)
            band = rng.choice(("paper", "canvas", "yellow_lt"))
            if band != color:
                quad(p, [(x + .008, y - d / 2 - .002, z + h * .45), (x + w - .008, y - d / 2 - .002, z + h * .45), (x + w - .008, y - d / 2 - .002, z + h * .75), (x + .008, y - d / 2 - .002, z + h * .75)], band, (0, -1, 0))
            x += w + gap


def broom():
    p = Part()
    rod(p, [(0, 0, .22), (0, 0, 1.36)], .016, "plank_lt")
    p.loft([[(-.04, -.022, .27), (.04, -.022, .27), (.04, .022, .27), (-.04, .022, .27)], [(-.13, -.032, 0), (.13, -.032, 0), (.13, .032, 0), (-.13, .032, 0)]], "wall_ochre")
    return p


# -- shop things
def lozenge(p, at_, r, color, squash=1.0):
    """Fruit, bread or potato."""
    p.lathe([(0, -r * squash), (r, -r * .25 * squash), (r * .82, r * .55 * squash), (0, r * squash)], 5, at_, color, caps=(False, False))


def crate(w=.50, d=.36, h=.24, color="cart_green", fruit=("orange",), rng=random, n=10, size=.055):
    """Open plastic crate heaped with fruit; origin at the centre of its base."""
    p, t = Part(), .018
    ring = lambda k, z: [(-w / 2 + k, -d / 2 + k, z), (w / 2 - k, -d / 2 + k, z), (w / 2 - k, d / 2 - k, z), (-w / 2 + k, d / 2 - k, z)]
    p.loft([ring(.02, 0), ring(0, h), ring(t, h)], color, caps=(True, False))
    p.loft([ring(t, h - .10), ring(t, h)][::-1], color, caps=(False, False), fix=False)
    for s in (-1, 1):                                       # slots of the long sides
        m = frame((0, s * d / 2, 0), (-s, 0, 0), UP)
        for v in (.34, .62):
            flat(p, m, [(-w * .40, h * v), (w * .40, h * v), (w * .40, h * (v + .13)), (-w * .40, h * (v + .13))], color + "_dk" if color + "_dk" in kit.NAMES else "ink", .004 - .010 * (1 - v))
    quad(p, ring(t, h - .05), fruit[0], UP)
    cols = max(2, round(n / 2))
    for i in range(n):
        x, y = -w / 2 + .07 + (w - .14) * ((i % cols) + .5 * (i // cols)) / (cols - .5), (-.25 + .5 * (i // cols)) * d * .8
        lozenge(p, (x + rng.uniform(-.01, .01), y, h - .02 + rng.uniform(0, .02)), size * rng.uniform(.9, 1.12), rng.choice(fruit), .8)
    return p


def drink_crates(n=2, colors=("canvas_red", "wall_blue"), bottles=True):
    """Stacked crates of returnable bottles."""
    p = Part()
    for i in range(n):
        z, c = .27 * i, colors[i % len(colors)]
        p.box((.44, .32, .25), (0, 0, z + .125), c, turn=Matrix.Rotation(.06 * (i % 2), 3, "Z"))
        for s in (-1, 1):
            m = frame((0, s * .16, z + .15), (-s, 0, 0), UP)
            flat(p, m, [(-.08, -.02), (.08, -.02), (.08, .03), (-.08, .03)], "ink", .012)
    if bottles:
        for i in range(4):
            for j in range(3):
                p.lathe([(.030, 0), (.012, .055), (.012, .085)], 5, (-.15 + .10 * i, -.10 + .10 * j, .27 * n - .02), "wood_dk" if (i + j) % 3 else "leaf_dk", caps=(False, True))
    return p


def rack(w, h, levels, rng, d=.30, wood=("plank", "plank_dk"), empty=(), tall=None, **more):
    """Shelves full of goods; back at y = 0. Returns the part and the heights of the boards."""
    p, heights = Part(), []
    for x in [-w / 2 + .02, w / 2 - .02] + [-w / 2 + w * i / round(w / 1.2) for i in range(1, round(w / 1.2))]:
        p.box((.035, d, h), (x, -d / 2, h / 2), wood[1])
    step = (h - .10) / levels
    for i in range(levels):
        z = .10 + step * i
        heights.append(z)
        p.box((w - .04, d - .01, .026), (0, -d / 2, z - .013), wood[0])
        cells = round(w / 1.2)
        for k in range(cells):
            a, b = -w / 2 + w * k / cells + .035, -w / 2 + w * (k + 1) / cells - .035
            if (i, k) not in empty:
                goods(p, a, b, -d / 2 - .01 if d < .25 else -d / 2 - .03, z, rng, min(.17, d - .05), tall or (.11, step - .10), **more)
    p.box((w + .02, d + .02, .03), (0, -d / 2, h), wood[1])
    return p, heights


def shop_counter(w=2.4, d=.50, h=.95, colors=("green_wood", "green_wood_lt", "green_wood_dk", "plank_lt")):
    """Painted counter, its front towards -y; behind, two boards and a drawer."""
    p = Part()
    p.box((w, .04, h - .04), (0, -d + .02, (h - .04) / 2), colors[0])
    for x in (-w / 2 + .02, w / 2 - .02):
        p.box((.04, d - .04, h - .04), (x, -d / 2 + .02, (h - .04) / 2), colors[0])
    p.box((w + .06, d + .05, .045), (0, -d / 2, h - .02), colors[3])
    p.box((w - .08, d - .06, .025), (0, -d / 2 + .02, .42), "plank_dk")
    p.box((w - .08, d - .06, .06), (0, -d / 2 + .02, .06), "plank_dk")
    n = round(w / .60)
    m = frame((0, -d, 0), (1, 0, 0), UP)
    for i in range(n):
        a, b = -w / 2 + w * i / n + .05, -w / 2 + w * (i + 1) / n - .05
        flat(p, m, [(a, .16), (b, .16), (b, h - .14), (a, h - .14)], colors[2], .001)
        flat(p, m, [(a + .025, .185), (b - .025, .185), (b - .025, h - .165), (a + .025, h - .165)], colors[1], .002)
    flat(p, m, [(-w / 2, 0), (w / 2, 0), (w / 2, .09), (-w / 2, .09)], colors[2], .002)
    p.box((.46, .30, .11), (w * .25, -.20, h - .105), colors[1])
    p.box((.08, .02, .02), (w * .25, -.042, h - .105), "chrome")
    return p


def vitrine(w=.90, d=.40, h=.34, rng=random, food=("arepa", "arepa_dk", "wool_lt"), wood="wood", tray="steel"):
    """Glass case with a tray of food; stands on a counter, centred."""
    p = Part()
    p.box((w, d, .03), (0, 0, .015), wood)
    p.box((w, d, .02), (0, 0, h), wood)
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((.02, .02, h - .04), (x * (w / 2 - .01), y * (d / 2 - .01), h / 2), wood)
    p.box((w - .10, d - .10, .015), (0, 0, .045), tray)
    n = round(w / .115)
    for i in range(n):
        for j in range(3):
            lozenge(p, (-w / 2 + .09 + (w - .18) * i / (n - 1), -.10 + .10 * j, .085), .048 * rng.uniform(.92, 1.08), food[(i // 2 + j) % len(food)], .72)
    a, b, z0, z1 = w / 2 - .012, d / 2 - .008, .032, h - .012
    for pts, look in (([(-a, -b, z0), (a, -b, z0), (a, -b, z1), (-a, -b, z1)], (0, -1, 0)), ([(-a, -b, z0), (-a, b, z0), (-a, b, z1), (-a, -b, z1)], (-1, 0, 0)), ([(a, -b, z0), (a, b, z0), (a, b, z1), (a, -b, z1)], (1, 0, 0))):
        quad(p, pts, "glass_lt", look, GLASS)
    return p


def scale():
    """Shop scale: a dial and a steel tray."""
    p = Part()
    p.box((.24, .20, .09), (0, 0, .045), "canvas_red", taper=(.8, .8))
    p.box((.05, .05, .06), (0, 0, .11), "ink")
    p.lathe([(.09, .138), (.17, .168), (.155, .168), (0, .150)], 8, (0, 0, 0), "steel", colors=["steel_dk", "chrome", "steel"], caps=(True, False))
    p.box((.20, .05, .20), (0, .105, .17), "canvas_red")
    m = frame((0, .080, .19), (1, 0, 0), UP)
    flat(p, m, round_points(0, 0, .075, 8), "plate", .001)
    flat(p, m, [(-.004, 0), (.004, 0), (.034, .056), (.028, .058)], "ink", .002)
    return p


def drinks_fridge(w=.66, d=.60, h=1.86, rng=random, body="canvas_red"):
    """Upright cooler with a glass door; what is inside is drawn on its back."""
    p = Part()
    p.box((w, d, h), (0, -d / 2, h / 2), body)
    m = frame((0, -d, 0), (1, 0, 0), UP)
    a, z0, z1 = w / 2 - .06, .30, h - .32
    flat(p, m, [(-a - .025, z0 - .025), (a + .025, z0 - .025), (a + .025, z1 + .025), (-a - .025, z1 + .025)], "steel_dk", .001)
    flat(p, m, [(-a, z0), (a, z0), (a, z1), (-a, z1)], "plate", .002)
    rows, n = 4, 6
    for i in range(rows):
        v = z0 + (z1 - z0) * i / rows
        flat(p, m, [(-a, v), (a, v), (a, v + .02), (-a, v + .02)], "steel_dk", .004)
        color = rng.sample(["canvas_red", "orange", "leaf_dk", "wall_blue", "yellow", "wood_dk"], 3)
        for k in range(n):
            u, c = -a + 2 * a * (k + .5) / n, color[k * 3 // n]
            flat(p, m, [(u - .032, v + .02), (u + .032, v + .02), (u + .032, v + .15), (u + .013, v + .21), (u + .013, v + .25), (u - .013, v + .25), (u - .013, v + .21), (u - .032, v + .15)], c, .003)
    flat(p, m, [(-a * .7, z0 + .1), (-a * .45, z0 + .1), (a * .5, z1 - .1), (a * .25, z1 - .1)], "glass_lt", .006, GLASS)
    p.box((.03, .04, .40), (a - .01, -d - .022, h * .52), "chrome")
    flat(p, m, [(-a, h - .24), (a, h - .24), (a, h - .06), (-a, h - .06)], "canvas", .002)
    text(p, "FRÍO", .10, m @ Matrix.Translation((0, h - .15, .002)), "wall_blue", 1.6, 1.4, lift=.002)
    flat(p, m, [(-a, .06), (a, .06), (a, .20), (-a, .20)], "ink", .001)
    return p


def snacks(n=9, rows=2, hang=.40, colors=("yellow", "canvas_red", "wall_blue", "cart_green", "orange")):
    """Packets clipped to a rail, along x; the rail is at z = 0."""
    p = Part()
    rod(p, [(-n * .085, 0, 0), (n * .085, 0, 0)], .008, "steel_dk", 3)
    for s in (-1, 1):
        rod(p, [(s * n * .07, 0, 0), (s * n * .07, 0, hang)], .005, "iron", 3)
    for j in range(rows):
        for i in range(n):
            u, z = -n * .085 + .085 + .17 * i, -.02 - .22 * j
            a, b, c = .066, z - .19, colors[(i // 2 + j * 2) % len(colors)]
            mid = [(-a, 0, z), (a, 0, z), (a, 0, b), (-a, 0, b)]
            for look in (-1, 1):
                q = [V((u + x, .014 * look * (1 if k > 1 else .2), v)) for k, (x, _, v) in enumerate(mid)]
                quad(p, q, c, (0, look, 0))
                quad(p, [V((u + x * a * .7, .016 * look, z + v)) for x, v in ((-1, -.05), (1, -.05), (1, -.12), (-1, -.12))], "paper" if c != "paper" else "ink", (0, look, 0))
    return p


def board_sign(lines, w, h, height=.09, small=1.0, color="canvas_red", back="canvas", frame_="wood_dk", weight=1.4):
    """Hand-painted board in (u, v, n)."""
    p = Part()
    p.box((w, h, .022), (0, 0, .011), frame_)
    flat(p, Matrix(), [(-w / 2 + .025, -h / 2 + .025), (w / 2 - .025, -h / 2 + .025), (w / 2 - .025, h / 2 - .025), (-w / 2 + .025, h / 2 - .025)], back, .023)
    for i, words in enumerate(lines):
        v = (len(lines) - 1) * height * .78 - i * height * 1.56
        text(p, words, height * (small if i else 1), Matrix.Translation((0, v, .024)), color if i % 2 == 0 else "wall_blue", weight, 1.5, lift=.001)
    return p


def sack(color="canvas", dark="wool_lt", fill=None, h=.46):
    """Full sack; an open one shows what it holds."""
    p = Part()
    ring = lambda a, b, z: [(a * math.cos(math.tau * (i + .5) / 8), b * math.sin(math.tau * (i + .5) / 8), z) for i in range(8)]
    if fill:
        p.loft([ring(.17, .14, 0), ring(.21, .17, h * .35), ring(.18, .15, h * .82), ring(.21, .18, h * .92)], color, caps=(True, False), colors=lambda i, j: dark if i == 2 else color)
        p.lathe([(.185, h * .84), (0, h * .97)], 8, (0, 0, 0), fill, caps=(False, False))
    else:
        p.loft([ring(.17, .13, 0), ring(.21, .16, h * .4), ring(.17, .12, h * .92), ring(.05, .04, h), ring(.09, .07, h * 1.10)], color, colors=lambda i, j: dark if i > 2 else color)
    return p


def plantains(n=7, color="leaf"):
    """Bunch hanging from its stalk, top at z = 0."""
    p = Part()
    rod(p, [(0, 0, 0), (0, 0, -.42)], .016, "leaf_dk", 3)
    for i in range(n):
        a, z = math.tau * i / n * 2.0, -.10 - .28 * i / n
        d = V((math.cos(a), math.sin(a), 0))
        pts = [d * .02 + UP * z, d * .10 + UP * (z - .03), d * .13 + UP * (z + .13)]
        p.sweep([(-.022, -.018), (.022, -.018), (0, .026)], pts, "yellow" if i % 3 == 0 else color, scale=[.8, 1.1, .3])
    return p


def notebook(color="wool_blue"):
    """Open account book with a pencil."""
    p = Part()
    p.box((.30, .21, .012), (0, 0, .006), color)
    for s in (-1, 1):
        quad(p, [(s * .004, -.095, .018), (s * .140, -.095, .014), (s * .140, .095, .014), (s * .004, .095, .018)], "paper", UP)
        for i in range(3):
            y = .055 - .045 * i
            quad(p, [(s * .025, y, .0185), (s * .115, y, .0170), (s * .115, y + .008, .0170), (s * .025, y + .008, .0185)], "zocalo_blue", UP)
    rod(p, [(-.02, -.05, .024), (.10, .04, .022)], .005, "yellow", 3)
    return p


def tin_plant(rng, h=.18, color="yellow", k=1.0):
    """Herbs in an old oil tin."""
    p = Part()
    p.box((.16 * k, .16 * k, h), (0, 0, h / 2), color)
    p.box((.164 * k, .164 * k, h * .35), (0, 0, h * .5), "canvas_red")
    for i in range(6):
        a = math.tau * i / 6 + rng.uniform(-.3, .3)
        d = V((math.cos(a), math.sin(a), 0))
        side = V((-d.y, d.x, 0)) * .035 * k
        foot, tip = V((0, 0, h - .01)) + d * .02, V((0, 0, h)) + d * .15 * k * rng.uniform(.8, 1.2) + UP * .24 * k * rng.uniform(.7, 1.1)
        mid = foot.lerp(tip, .55) + UP * .04
        for look in (1, -1):
            quad(p, [foot, mid + side, tip, mid - side], "leaf" if i % 2 else "leaf_dk", (UP - d) * look)
    return p


# -- patio
def laundry_sink(w=1.10, d=.62):
    """Cast concrete sink: a tank and a ribbed slab to scrub on."""
    p = Part()
    body = Part()
    body.box((w, d, .84), (0, -d / 2, .42), "stone_lt")
    body.bm.normal_update()
    split = w * .08
    tank = body.cut([f for f in body.bm.faces if f.normal.z > .9], [(-w / 2 + .06, -.07), (-split, -.07), (-split, -d + .06), (-w / 2 + .06, -d + .06)], "Z")
    tank, _ = body.sink(tank, (0, 0, -.12), "stone")
    body.paint(tank, "glass_lt")
    p.add(body)
    us = [-split + .06 + (w / 2 + split - .12) * i / 12 for i in range(13)]
    sheet(p, [[(x, -d + .08, .842 + .016 * (i % 2)) for i, x in enumerate(us)], [(x, -.08, .842 + .016 * (i % 2)) for i, x in enumerate(us)]], lambda i, j: ("stone", "stone_lt")[j % 2])
    rod(p, [(-w * .28, .0, 1.12), (-w * .28, -.16, 1.12), (-w * .28, -.16, 1.04)], .015, "chrome_dk")
    p.box((.05, .02, .02), (-w * .28, -.08, 1.15), "iron")
    p.box((.09, .055, .035), (w * .40, -.08, .876), "wall_blue")
    return p


def washing(a, b, items, sag=.10):
    """Clothes on a line; `items` are (share of the line, kind, colour)."""
    p = Part()
    a, b = V(a), V(b)
    q = lambda t: a.lerp(b, t) - UP * (sag * 4 * t * (1 - t))
    rod(p, [q(i / 6) for i in range(7)], .006, "canvas", 3)
    along = (b - a).normalized()
    shapes = {"shirt": [[(-.16, 0), (.16, 0), (.15, -.52), (-.15, -.52)], [(-.16, 0), (-.15, -.16), (-.20, -.25), (-.28, -.17)], [(.16, 0), (.28, -.17), (.20, -.25), (.15, -.16)]],
              "trousers": [[(-.15, 0), (.15, 0), (.15, -.20), (-.15, -.20)], [(-.15, -.20), (-.01, -.20), (-.04, -.72), (-.17, -.72)], [(.01, -.20), (.15, -.20), (.17, -.72), (.04, -.72)]],
              "sheet": [[(-.40, 0), (.40, 0), (.40, -.80), (-.40, -.80)]], "towel": [[(-.20, 0), (.20, 0), (.20, -.55), (-.20, -.55)], [(-.20, -.42), (.20, -.42), (.20, -.48), (-.20, -.48)]],
              "socks": [[(-.12, 0), (-.05, 0), (-.05, -.20), (-.12, -.20)], [(.05, 0), (.12, 0), (.12, -.20), (.05, -.20)]]}
    for t, kind, color in items:
        m = frame(q(t), along, UP)
        for i, shape in enumerate(shapes[kind]):
            tone = "plate" if kind == "towel" and i else color
            flat(p, m, shape[::-1], tone, .003 + .003 * i)
            flat(p, flip(m), [(-u, v) for u, v in shape], tone, .003 + .003 * i)
        for s in (-1, 1):
            u = s * abs(shapes[kind][0][1][0]) * .8
            p.box((.012, .02, .05), m @ V((u, .005, 0)), "plank_lt")
    return p


def patio(h, x0, x1, y0, y1, wall="wall_white", dado="zocalo_red", tall=2.25, paving=("slab_a", "slab_b"), size=.62):
    """Walled yard behind the house; x0..x1 are its outer faces."""
    p, t = h["patio"], .16
    a, b, c = x0 + t, x1 - t, y1 - t
    h.floor("patio", [(a, b, y0, c)], YARD, "checks", *paving, size=size)
    h.walls("patio", [(a, y0), (a, c), (b, c), (b, y0)], YARD, tall, wall, dado, .62, skip=(3,))
    for pts, look in (([(x0, y0), (x0, y1)], (-1, 0, 0)), ([(x0, y1), (x1, y1)], (0, 1, 0)), ([(x1, y1), (x1, y0)], (1, 0, 0))):
        (ax, ay), (bx, by) = pts
        quad(p, [(ax, ay, 0), (bx, by, 0), (bx, by, tall), (ax, ay, tall)], wall, look)
    # Clay coping, one ridge per wall.
    k = t / 2 + .06
    for s, e in (((x0 + t / 2, y0), (x0 + t / 2, y1)), ((x0, y1 - t / 2), (x1, y1 - t / 2)), ((x1 - t / 2, y0), (x1 - t / 2, y1))):
        s, e = V((*s, tall)), V((*e, tall))
        side = (e - s).normalized().cross(UP) * k
        n = max(2, round((e - s).length / .55))
        for i in range(n):
            u, v = s.lerp(e, i / n), s.lerp(e, (i + 1) / n)
            for w in (side, -side):
                quad(p, [u + w - UP * .02, v + w - UP * .02, v + UP * .10, u + UP * .10], ("tile_a", "tile_b", "tile_c")[(i * 2 + (w is side)) % 3], w + UP * .5)
                quad(p, [u + w - UP * .02, v + w - UP * .02, v, u], "tile_d", -UP)


# -- after the outbreak
def planks(w, tall, seed, count=4):
    """Boards nailed over an opening, in its (x, z) plane, facing -y."""
    p, rng = Part(), random.Random(seed)
    for i in range(count):
        z, long, tilt = tall * (i + .5) / count + rng.uniform(-.05, .05), w + rng.uniform(.14, .34), rng.uniform(-9, 9)
        m = Matrix.Translation((rng.uniform(-.04, .04), -.025 - .022 * (i % 2), z)) @ spin(tilt, "Y")
        q = Part()
        q.box((long, .024, rng.uniform(.13, .18)), (0, 0, 0), ("plank", "plank_lt", "plank_dk")[rng.randrange(3)])
        for s in (-1, 1):
            flat(q, frame((s * (long / 2 - .09), -.012, 0), (1, 0, 0), UP), [(-.012, -.012), (.012, -.012), (.012, .012), (-.012, .012)], "iron", .001)
        p.add(q, m)
    return p


def shards(rng, n=7, spread=.45, color="glass_lt"):
    """Broken glass on the floor."""
    p = Part()
    for i in range(n):
        a, r, x, y = rng.uniform(0, 6.28), rng.uniform(.03, .09), rng.gauss(0, spread / 2), rng.gauss(0, spread / 2)
        flat(p, Matrix.Translation((x, y, .003 + .001 * (i % 3))), [(r * math.cos(a + t), r * k * math.sin(a + t)) for t, k in ((0, 1), (2.0, .6), (4.1, .9))], color)
    return p


def papers(rng, n=5, spread=.5, colors=("paper", "canvas", "paper", "card")):
    p = Part()
    for i in range(n):
        m = Matrix.Translation((rng.gauss(0, spread / 2), rng.gauss(0, spread / 2), .004 + .002 * i)) @ spin(rng.uniform(0, 360))
        flat(p, m, [(-.10, -.14), (.10, -.14), (.10, .14), (-.10, .14)], rng.choice(colors), 0)
    return p


def bag(seed=1):
    """Tied rubbish bag, with fewer folds than the one in the street."""
    p, rng = Part(), random.Random(seed)
    rings = [[(r * rng.uniform(.88, 1.1) * math.cos(math.tau * i / 6), r * rng.uniform(.88, 1.1) * math.sin(math.tau * i / 6), z) for i in range(6)] for r, z in ((.16, 0), (.27, .10), (.24, .30), (.05, .46), (.10, .56))]
    p.loft(rings, "bag", colors=lambda i, j: "bag_lt" if (i + j) % 4 == 0 else "bag")
    return p


def fallen(piece, axis="X", degrees=90, turn=0):
    """A piece of furniture lying on the floor."""
    m = spin(turn) @ spin(degrees, axis)
    low = min((m @ v.co).z for v in piece.bm.verts)
    p = Part()
    p.add(piece, Matrix.Translation((0, 0, -low)) @ m)
    return p


# -- places on walls ---------------------------------------------------------------
def north(x, y, z=0.0, turn=0.0):
    """Against the wall at `y`, looking to the street; the others look into their room."""
    return at(x, y, z, turn)


def south(x, y, z=0.0, turn=0.0):
    return at(x, y, z, 180 + turn)


def east(x, y, z=0.0, turn=0.0):
    return at(x, y, z, -90 + turn)


def west(x, y, z=0.0, turn=0.0):
    return at(x, y, z, 90 + turn)


def on(side, x, y, z):
    """Frame (u, v, n) of something hung on a wall."""
    return side(x, y, z) @ frame((0, 0, 0), (1, 0, 0), UP)


def stairwell(h, outline, low, high, color, skip=()):
    """Edges of the upper floor around the stairs."""
    h.walls("floor_1", outline, low, high, color, skip=skip)


def glazed(h, axis, lo, hi, z0, z1, planes, key="floor_0", color="wood", bars=(2, 2), casing=(1, 1)):
    """Fixed window that can be seen through, for the rear wall."""
    h.gap(axis, lo, hi, z0, z1, planes, key, color, casing, "ledge")
    p, mid, t = h[key], planes[1] - .06, .022
    box = lambda cs, zs, k=t: block(p, *((cs, (mid - k, mid + k)) if axis == "x" else ((mid - k, mid + k), cs)), zs, color, 0)
    for cs in ((lo, lo + .05), (hi - .05, hi)):
        box(cs, (z0, z1))
    for zs in ((z0, z0 + .05), (z1 - .05, z1)):
        box((lo + .05, hi - .05), zs)
    for i in range(1, bars[0]):
        c = lo + (hi - lo) * i / bars[0]
        box((c - .014, c + .014), (z0 + .05, z1 - .05), .014)
    for i in range(1, bars[1]):
        c = z0 + (z1 - z0) * i / bars[1]
        box((lo + .05, hi - .05), (c - .014, c + .014), .012)
    w = (lambda c, z: (c, mid, z)) if axis == "x" else (lambda c, z: (mid, c, z))
    pts = [w(lo + .05, z0 + .05), w(hi - .05, z0 + .05), w(hi - .05, z1 - .05), w(lo + .05, z1 - .05)]
    for look in (-1, 1):
        quad(p, [V(q) + (V((0, look * .002, 0)) if axis == "x" else V((look * .002, 0, 0))) for q in pts], "glass_lt", (0, look, 0) if axis == "x" else (look, 0, 0), GLASS)


# -- the grandparents' house -----------------------------------------------------------
def casa_candelaria():
    h = House("casa_candelaria_abierta", {})
    rng = h.rng
    F, L, X, N = casa.F, casa.FLOOR, casa.W - SIDE, casa.D - BACK
    S, S1, C0, C1 = F + casa.THICK, F + THIN, L - SLAB, casa.TOP - .05
    rise = (L - G) / 15
    sx, ly = -X + STAIR, N - STAIR                          # open edge of the stairs, front of the landing
    y0, bx, hy = ly - 9 * RUN, sx + 4 * RUN, ly - 8 * RUN    # first riser, last riser, edge of the well
    M, P = .30, .80                                         # partitions: living room | kitchen, hall | bedroom
    end = casa.D + 2.60

    yard_door, yard_window = (-.80, .15, G, 2.22), (.62, 1.56, 1.28, 2.10)
    c = facade(h, [yard_door, yard_window])
    window_inside(h, casa.WINDOW, F + .19, S, c, "floor_0", ("canvas", "wall_white"))
    window_inside(h, casa.UPPER, F + .14, S1, c, "floor_1", ("rosado", "canvas"))
    h.gap("x", -1.78, -.88, G, 2.22, (M, M + T))
    h.gap("x", *yard_door, (N, casa.D), casing=(1, 0), sill="stone_dk")
    glazed(h, "x", *yard_window, (N, casa.D))
    h.gap("y", -.92, -.02, L, L + 2.12, (P, P + T), "floor_1")
    pantry = (-1.84, -1.10)
    h.gap("x", *pantry, G + .42, G + 1.62, (ly - T,), lining=None)

    # Ground floor: living room with the stairs, kitchen behind.
    room, cook = "wall_white", "canvas"
    h.walls("floor_0", [(-X, S), (-X, N), (bx, N), (bx, ly), (sx, ly), (sx, M), (X, M), (X, S)], G, C0, room, "wall_green", skip=(2,), skirt="zocalo_green", band="zocalo_green")
    h.walls("floor_0", [(sx + T, M + T), (sx + T, ly - T), (bx + T, ly - T), (bx + T, N), (X, N), (X, M + T)], G, C0, cook, "glass_lt", skirt="wall_blue", band="wall_blue")
    h.floor("floor_0", [(-X, X, S, M)], G, "diamonds", "wall_white_dk", "zocalo_red", "zocalo_green", size=.50, border="tile_b")
    h.floor("floor_0", [(sx + T, X, M + T, ly - T), (bx + T, X, ly - T, N)], G, "checks", "plate", "wall_blue", size=.40)
    colors = ("wall_white", "tile_b", "wood")
    h.flight("floor_0", (-X, y0, G), (0, 1), (1, 0), 10, rise, colors, sides=(0, "wall_white"), tile="wall_blue")
    zl = G + 10 * rise
    quad(h["floor_0"], [(-X, ly, zl), (sx, ly, zl), (sx, N, zl), (-X, N, zl)], "tile_b", UP)
    h.flight("floor_0", (sx, ly, zl), (1, 0), (0, 1), 5, rise, colors, tile="wall_blue")
    slope = lambda y: G + rise * ((y - y0) / RUN + .55)
    h.rail("floor_0", [(sx + .014, y0 + .05, slope(y0 + .05)), (sx + .014, M - .02, slope(M - .02))], "wood", "wood_lt", height=.90, posts=(1, 0), drop=.15)

    # Upper floor: a hall with the altar and the balcony, and the bedroom.
    h.floor("floor_1", [(-X, sx, S1, hy), (sx, P, S1, ly), (bx, P, ly, N)], L, "boards", "wood_lt", "adobe_dk", "wood_lt", "wood", size=.24)
    h.floor("floor_1", [(P + T, X, S1, N)], L, "boards", "wood_lt", "wood", "adobe_dk", size=.24)
    h.ceiling("floor_1", [(-X, sx, S, hy), (sx, X, S, M), ], C0, "wall_white", "wood")
    h.ceiling("floor_1", [(sx + T, X, M + T, ly - T), (bx + T, X, ly - T, N)], C0, "wall_white", None)
    stairwell(h, [(-X, hy), (-X, N), (bx, N), (bx, ly), (sx, ly), (sx, hy)], C0, L, room, skip=(2,))
    h.walls("floor_1", [(-X, S1), (-X, N), (P, N), (P, S1)], L, C1, room, "wall_green", skirt="zocalo_green", band="zocalo_green")
    h.walls("floor_1", [(P + T, S1), (P + T, N), (X, N), (X, S1)], L, C1, "canvas", "rosado", skirt="wood", band="flower_pink")
    h.ceiling("roof", [(-X, P, S1, N), (P + T, X, S1, N)], C1, "wall_white", "wood")
    h.rail("floor_1", [(-X, hy - .04, L), (sx + .04, hy - .04, L), (sx + .04, ly - .04, L), (bx - .02, ly - .04, L)], "wood", "wood_lt", posts=(0, 1))
    m = face_of((X, S1), (-X, S1))
    for x0, x1, z0, z1 in casa.FRENCH:
        rim(h["floor_1"], m, (X - x1, X - x0, z0, z1), "wood")
    x0, x1, z0, z1 = casa.DOOR
    rim(h["floor_0"], face_of((X, S), (-X, S)), (X - x1, X - x0, z0, z1), "wood")

    h.door("door_patio", "x", *yard_door, N, -1, "lo", 96, glass=(1,), rows=(1, 1.1))
    h.door("door_bedroom", "y", -.92, -.02, L, L + 2.12, P + T, 1, "lo", 160)

    # Living room: the radio, the rocking chair and the television under its lace.
    p = "floor_0"
    h.put(p, "pegs", pegs(), on(south, -.27, S, 1.86), True)
    h.put(p, "sofa", sofa(1.62), north(.55, M - .01, G))
    
    h.put(p, "rug", rug(1.6, 1.0), at(.62, -1.02, G))
    h.put(p, "console", console(.92, .40, .50), east(X, -.30, G))
    h.put(p, "television", television(), east(X - .24, -.30, G + .52, 8))
    h.put(p, "radio table", round_table(.25, .62), at(2.72, -1.04, G))
    h.put(p, "radio", radio(), at(2.74, -1.04, G + .62, -72))
    h.put(p, "rocking chair", rocking_chair(), at(2.44, -1.72, G, 225))
    skin, hair = "arepa", "hair"
    for x, z, w, t, people, back in ((-.18, 1.72, .30, .36, [(-.30, .80, "wool_blue", "hair_grey", skin), (.34, .70, "flower_pink", "hair_grey", skin)], "wall_ochre"),
                                     (.24, 1.80, .40, .30, [(-.62, .66, "canvas_red", hair, skin), (-.16, .84, "wool", hair, "adobe"), (.24, .74, "lila", "hair_lt", skin), (.64, .52, "yellow_lt", hair, "adobe")], "glass_lt"),
                                     (.70, 1.70, .26, .34, [(0, .74, "wall_white", hair, skin)], "wall_blue"), (1.10, 1.79, .34, .28, [(-.34, .70, "ink", hair, "adobe"), (.32, .66, "plate", hair, skin)], "leaf")):
        h.put(p, "photo", photo(w, t, people, back, rng.choice(("wood_dk", "wall_ochre", "wood"))), on(north, x, M, z), True)
    h.put(p, "monserrate", apto.monserrate(), on(east, X, -1.50, 1.70), True)
    h.put(p, "clock", clock(), on(north, 2.15, M, 1.86), True)
    h.put(p, "plant", geranium(.30, .15, "flower_pink", rng), at(1.62, M - .20, G))
    h.bulb(p, "sala", .55, -1.0, C0, 2.12, "zocalo_green")

    # Kitchen: chocolate on the stove and a pantry under the stairs.
    h.put(p, "counter", counter(1.42, .55, sink=-.02), north(1.07, N, G))
    h.put(p, "stove", stove(), north(2.09, N, G))
    h.put(p, "gas", gas_cylinder(), at(2.68, N - .30, G))
    splash(h[p], face_of((bx + T, N), (X, N)), .36 - bx - T, X - bx - T, G + .87, G + 1.10)
    h.put(p, "chocolate jug", chocolate_jug(), at(1.96, N - .41, G + .882, 200))
    h.put(p, "rice pot", pot(), at(2.20, N - .19, G + .882))
    h.put(p, "greca", greca(), at(1.56, N - .24, G + .862))
    h.put(p, "cups", cup(), at(.52, N - .30, G + .862, 200))
    h.put(p, "cups", cup("wall_blue"), at(.62, N - .21, G + .862, 120))
    h.put(p, "spice shelf", shelf(.95, .20), north(2.42, N, 1.74))
    q = Part()
    q.add(apto.clay_pot(.08, .13), at(-.32, -.10))
    goods(q, -.16, .44, -.10, 0, rng, .14, (.10, .17), gap=.05)
    h.put(p, "jars", q, north(2.42, N, 1.74))
    h.put(p, "pan", pan(), on(north, 1.72, N, 1.92), True)
    h[p].box((.03, .04, .03), (1.72, N - .02, 1.93), "iron")
    h.put(p, "fridge", fridge(), east(X, .80, G))
    h.put(p, "table", table(.95, .50), at(.72, M + T + .27, G))
    h.put(p, "oilcloth", oilcloth(.95, .50, .74, "canvas", "canvas_red", 7), at(.72, M + T + .27, G))
    h.put(p, "fruit", dish(.13, "clay", "tile_c"), at(.86, M + T + .27, G + .745))
    h.put(p, "chair", chair(), at(-.02, M + T + .27, G, 90))
    h.put(p, "stool", stool("canvas_red", "bus_red_dk"), at(1.45, M + T + .27, G))
    niche(h, p, pantry, G + .42, G + 1.62, ly - T, .34, "wood", rng)
    h.bulb(p, "cocina", .55, 1.18, C0, 2.14, "canvas_red")

    # Upper hall: one meets the altar on coming up.
    p = "floor_1"
    h.put(p, "altar", altar(), east(P, 1.90, L))
    h.light("altar", P - .27, 1.77, L + 1.02)
    h.put(p, "armchair", armchair(), at(.30, .52, L, -50))
    h.put(p, "side table", round_table(.22, .56), at(.53, 1.18, L))
    h.put(p, "glasses case", photo(.16, .20, [(0, .72, "wool_red", "hair_grey", skin)], "wall_ochre"), at(.56, 1.18, L + .66, -70) @ frame((0, 0, 0), (1, 0, 0), (0, .25, 1)))
    h.put(p, "chest", chest(), west(-X, -1.55, L))
    for x, r, tone in ((-1.04, .11, "flower_red"), (-.76, .09, "flower_pink")):
        h.put(p, "geranium", geranium(.22, r, tone, rng), at(x, S1 + .16, L))
    for y, z, w, t, people in ((1.62, 1.50, .32, .40, [(0, .76, "wool_red", "hair_grey", skin)]), (.95, 1.62, .28, .34, [(-.3, .74, "zocalo_green", hair, skin), (.3, .74, "canvas", hair, "adobe")]), (.30, 1.55, .26, .32, [(0, .6, "canvas_red", hair, skin)])):
        h.put(p, "photo", photo(w, t, people, "wall_ochre", "wood_dk"), on(west, -X, y, L + z), True)
    h.bulb(p, "arriba", -.55, -.65, C1, L + 1.98, "zocalo_green")

    # Bedroom.
    h.put(p, "bed", bed(1.24, 1.94), east(X, N - .66, L))
    h.put(p, "night table", night_table(), east(X - .22, N - 1.56, L))
    h.put(p, "night lamp", small_lamp(), at(X - .20, N - 1.60, L + .585))
    h.light("alcoba", X - .20, N - 1.60, L + .82)
    h.put(p, "heart", apto.sacred_heart(), on(east, X, N - .66, L + 1.62), True)
    h.put(p, "wardrobe", wardrobe(.96, .50, 1.92), east(X, -.75, L))
    h.put(p, "dresser", drawers(.78, .40, .84, 3), west(P + T, .62, L))
    h.put(p, "dresser cloth", lace(.83, .43, .12), west(P + T + .002, .62, L + .856))
    h.put(p, "comb box", casket(), west(P + T + .10, .42, L + .869))
    h.put(p, "mirror", mirror(), on(west, P + T, .62, L + 1.52), True)
    h.put(p, "chair", chair("wool_red"), at(1.30, S1 + .34, L, 205))
    h.bulb(p, "cama", 1.95, -.55, C1, L + 2.02, "rosado")

    # Patio with the laundry sink, a clothes line and geraniums.
    p = "patio"
    patio(h, -casa.W, casa.W, casa.D, end)
    a, b, e = -casa.W + .16, casa.W - .16, end - .16
    h.put(p, "laundry sink", laundry_sink(), at(-1.85, e, YARD))
    h.put(p, "washing", washing((a, casa.D + 1.30, 2.02), (b, casa.D + 1.30, 2.02), [(.16, "sheet", "wall_white"), (.36, "shirt", "wall_blue"), (.66, "trousers", "wool_blue"), (.80, "towel", "canvas_red"), (.92, "socks", "wool_red")]), wall=True)
    h.put(p, "bucket", bucket("aguamarina"), at(-1.02, e - .24, YARD, 30))
    h.put(p, "broom", broom(), at(b - .06, e - .72, YARD, 90) @ spin(-5, "X"))
    for x, y, t, r, tone in ((b - .22, e - .22, .30, .17, "flower_red"), (b - .60, e - .19, .22, .13, "flower_pink"), (b - .20, e - 1.20, .24, .14, "canvas"), (.55, e - .20, .26, .15, "flower_red")):
        h.put(p, "geranium", geranium(t, r, tone, rng), at(x, y, YARD))
    h.put(p, "stool", stool("wall_blue"), at(1.9, casa.D + .55, YARD, 20))
    h.light("patio", -.35, casa.D + .30, 2.35)
    p = "patio"
    h.put(p, "patio lamp", wall_lamp(), on(south, -.35, casa.D, 2.42), True)

    # Marks.
    for name, place in {"mesa_radio": (2.58, -1.14, G + .62), "consola": (X - .22, -.68, G + .53), "alacena_1": (-1.30, ly + .02, G + .835), "alacena_2": (-1.24, ly + .02, G + 1.235),
                        "meson": (.80, N - .40, G + .862), "mesa_cocina": (.52, M + T + .30, G + .746), "baul": (-X + .28, -1.72, L + .50), "altar": (P - .28, 2.12, L + .825),
                        "mesa_noche": (X - .30, N - 1.44, L + .585), "comoda": (P + T + .24, .82, L + .866)}.items():
        h.spot(name, *place)

    # After the outbreak.
    h["after_boards_door"].add(planks(1.26, 2.1, 5, 4), Matrix.Translation((-1.75, F - .05, .22)))
    h["after_boards_window"].add(planks(1.36, 1.1, 6, 3), Matrix.Translation((1.30, F - .30, 1.05)))
    r = random.Random(9)
    h["after_mess_0"].add(fallen(chair("plank"), "X", 92, 30), at(.10, -1.30, G))
    h["after_mess_0"].add(papers(r, 6, .9), at(1.1, -1.2, G + .012))
    h["after_mess_0"].add(papers(r, 4, .5), at(-.3, 1.35, G + .003))
    h["after_mess_1"].add(fallen(stool("plate", "canvas"), "X", 100, 20), at(-.55, .75, L))
    h["after_mess_1"].add(papers(r, 5, .7), at(-.6, -1.0, L + .002))
    h["after_glass_0"].add(shards(r, 9, .6), at(1.3, S + .55, G + .003))
    h["after_glass_1"].add(shards(r, 8, .5), at(2.1, S1 + .60, L + .002))
    h["after_rubbish"].add(bag(3), at(2.35, casa.D + .42, YARD))
    h["after_rubbish"].add(bag(4), at(2.72, casa.D + .75, YARD))
    h.targets = {"sala": (.2, -1.0, G), "cocina": (.2, 1.4, G), "patio": (.0, 3.6, YARD), "corredor": (-.6, .2, L), "alcoba": (1.7, .1, L), "balcon": (-.9, F - .36, L), "ventana": (2.2, S1 + .45, L)}
    return h


# -- doña Rosa's shop -------------------------------------------------------------------
def casa_terracota():
    h = House("casa_terracota_abierta", {})
    rng = h.rng
    W, F, X, N = casa.W, casa.F, casa.W - SIDE, casa.D - BACK
    S, S1, C = F + casa.THICK, F + THIN, 3.10
    Q0, Q1, M, B0 = 1.49, 1.59, .35, -.10                    # shop | hall, front | back, bedroom | kitchen
    end = casa.D + 2.10
    yard_door, yard_window, room_window = (.12, 1.07, G, 2.22), (1.42, 2.32, 1.28, 2.10), (-1.75, -.85, 1.15, 2.05)
    c = facade(h, [yard_door, yard_window, room_window])
    window_inside(h, (-2.95, -1.75, .98, 2.35), F + .19, S, c, "floor_0", ("canvas_red", "canvas"))
    to_hall, to_kitchen, to_room = (-.90, .04, G, 2.22), (1.75, 2.69, G, 2.22), (1.33, 2.28, G, 2.22)
    h.gap("y", *to_hall, (Q0, Q1))
    h.gap("x", *to_kitchen, (M, M + T))
    h.gap("y", *to_room, (B0, B0 + T))
    h.gap("x", *yard_door, (N, casa.D), casing=(1, 0), sill="stone_dk")
    glazed(h, "x", *yard_window, (N, casa.D))
    glazed(h, "x", *room_window, (N, casa.D))

    p = "floor_0"
    h.walls(p, [(-X, S), (-X, M), (Q0, M), (Q0, S)], G, C, "glass_lt", "aguamarina", 1.05, skirt="zocalo_blue", band="plate")
    h.walls(p, [(Q1, S1), (Q1, M), (X, M), (X, S1)], G, C, "canvas", "wall_terra", 1.05, skirt="zocalo_red", band="zocalo_red")
    h.walls(p, [(B0 + T, M + T), (B0 + T, N), (X, N), (X, M + T)], G, C, "wall_white", "wall_ochre", skirt="wood", band="wood")
    h.walls(p, [(-X, M + T), (-X, N), (B0, N), (B0, M + T)], G, C, "canvas", "lila", skirt="wood_dk", band="knit")
    h.floor(p, [(-X, Q0, S, M)], G, "checks", "canvas", "zocalo_red", size=.42)
    h.floor(p, [(Q1, X, S1, M)], G, "diamonds", "wall_white_dk", "zocalo_blue", "zocalo_red", size=.45, border="tile_b")
    h.floor(p, [(B0 + T, X, M + T, N)], G, "stars", "canvas", "zocalo_green", "wall_terra", size=.42)
    h.floor(p, [(-X, B0, M + T, N)], G, "boards", "wood_lt", "wood", "adobe_dk", size=.24)
    h.ceiling("roof", [(-X, Q0, S, M)], C, "wall_white", "plank_dk", 1.05)
    h.ceiling("roof", [(Q1, X, S1, M), (B0 + T, X, M + T, N), (-X, B0, M + T, N)], C, "wall_white")
    rim(h[p], face_of((X, S), (-X, S)), (X - 1.25, X + 1.05, G, 2.55), "wood")
    rim(h[p], face_of((X, S1), (-X, S1)), (X - 2.95, X - 2.05, G, 2.42), "wood")
    h.door("door_shop", "y", *to_hall, Q1, 1, "lo", 172, colors=("green_wood_dk", "green_wood", "green_wood_lt"))
    h.door("door_patio", "x", *yard_door, N, -1, "hi", 96, glass=(1,), rows=(1, 1.1))
    h.door("door_bedroom", "y", *to_room, B0, -1, "hi", 93)

    # The shop: a counter to stand behind, and everything the block needs.
    h.put(p, "counter", shop_counter(2.36), north(-.70, -.86, G))
    top = G + .952
    h.put(p, "vitrine", vitrine(.92, .38, .34, rng), at(-1.32, -1.12, top))
    h.put(p, "scale", scale(), at(-.42, -1.10, top))
    h.put(p, "accounts", notebook(), at(.12, -1.08, top, -14))
    h.put(p, "sweets", jar(rng), at(-.70, -1.16, top))
    goods_rack, boards = rack(3.60, 2.05, 5, rng, colors=("canvas_red", "yellow", "card", "wall_blue", "cart_green", "canvas", "orange", "flower_pink"))
    h.put(p, "rack", goods_rack, north(-.55, M, G))
    h.put(p, "cooler", drinks_fridge(rng=rng), west(-X, -.42, G))
    h.put(p, "plantains", plantains(), at(-2.02, -1.32, C - .11))
    h.put(p, "snacks", snacks(8, hang=C - 2.62), at(-.62, -1.05, 2.62))
    for x, color, fruit, n in ((-3.10, "cart_green", ("wool_lt", "adobe"), 10), (-2.57, "cart_green", ("orange", "yellow"), 10), (-2.04, "wall_blue", ("canvas_red", "clay"), 10)):
        h.put(p, "fruit", crate(color=color, fruit=fruit, rng=rng, n=n), at(x, S + .20, G + .30))
        h.put(p, "crate below", empty_crate("wall_blue" if color == "cart_green" else "cart_green"), at(x, S + .20, G))
    h.put(p, "drinks", drink_crates(2), at(-3.14, -1.16, G, 90))
    h.put(p, "stool", stool("canvas_red", "bus_red_dk"), at(-2.62, -1.42, G, 12))
    h.put(p, "no credit", board_sign(("HOY NO FÍO,", "MAÑANA SÍ"), 1.02, .40, .115), on(north, -.55, M, G + 2.42), True)
    h.put(p, "coffee", board_sign(("TINTO", "Y AROMÁTICA"), .80, .32, .090, .72, "wood_dk", "yellow_lt"), on(west, -X, -1.42, 1.92), True)
    h.put(p, "calendar", calendar("wall_ochre"), on(west, -X, .16, 1.75), True)
    h.put(p, "sack", sack(fill="arepa"), at(-2.76, .10, G))
    h.bulb(p, "tienda", -.45, -1.62, C, 2.36, "aguamarina")
    h.bulb(p, "tienda_2", -2.30, -.40, C, 2.36, "aguamarina")

    # Hall and dining corner behind the side door.
    h.put(p, "table", table(.86, .58), east(X, -.98, G) @ Matrix.Translation((0, -.30, 0)))
    h.put(p, "oilcloth", oilcloth(.86, .58, .74, "yellow_lt", "wall_white", 6), east(X, -.98, G) @ Matrix.Translation((0, -.30, 0)))
    h.put(p, "chair", chair("zocalo_blue"), at(X - .30, -1.44, G, 180))
    h.put(p, "chair", chair("zocalo_blue"), at(X - .30, -.52, G, 0))
    h.put(p, "radio", radio("wall_blue", "plate"), at(3.20, -.80, G + .745, -72))
    h.put(p, "cup", cup("wall_white"), at(3.02, -1.14, G + .745, 40))
    h.put(p, "pegs", pegs(ruana=False), on(north, 3.03, M, 1.80), True)
    skin, hair = "arepa", "hair_grey"
    h.put(p, "photo", photo(.44, .34, [(-.4, .74, "flower_pink", hair, skin), (.1, .62, "wall_blue", "hair", "adobe"), (.5, .5, "yellow", "hair", skin)], "leaf", "wall_ochre"), on(east, X, -.98, 1.78), True)
    h.bulb(p, "zaguan", 2.42, -.95, C, 2.30, "canvas_red")

    # Her kitchen.
    h.put(p, "counter", counter(1.34, .55, sink=-.12, top="zocalo_green", cloth=("yellow", "canvas")), north(1.84, N, G))
    h.put(p, "stove", stove(color="wall_white"), north(2.80, N, G))
    h.put(p, "gas", gas_cylinder(), at(3.23, N - .22, G))
    splash(h[p], face_of((B0 + T, N), (X, N)), 1.17, X, G + .87, G + 1.10, "plate", "zocalo_green")
    h.put(p, "greca", greca(), at(2.67, N - .40, G + .882))
    h.put(p, "pot", pot(.13, .12, "canvas_red", "steel"), at(2.93, N - .19, G + .882))
    h.put(p, "jug", chocolate_jug(), at(2.32, N - .34, G + .862, 200))
    h.put(p, "arepas", dish(.12, "plate", "arepa"), at(1.33, N - .28, G + .862))
    h.put(p, "shelf", shelf(.92, .20), north(2.90, N, 1.72))
    q = Part()
    goods(q, -.40, .40, -.10, 0, rng, .14, (.10, .18), gap=.05)
    h.put(p, "jars", q, north(2.90, N, 1.72))
    h.put(p, "fridge", fridge("aguamarina", 1.42), east(X, .82, G))
    stock, _ = rack(.72, 1.70, 5, rng, .17, colors=("card", "canvas", "card_dk", "wool_lt", "cart_green"))
    h.put(p, "stock", stock, south(.40, M + T, G))
    h.put(p, "apron", apron(), on(south, 1.18, M + T, 1.62), True)
    h.bulb(p, "cocina", 1.75, 1.18, C, 2.20, "yellow")

    # Her room.
    h.put(p, "bed", bed(1.12, 1.88, ("adobe_dk", "wood"), ("flower_pink", "canvas", "wall_blue", "canvas", "yellow_lt", "canvas"), 1, "wall_white"), north(-2.80, N, G))
    h.put(p, "night table", night_table(("adobe_dk", "adobe", "wood")), north(-1.98, N - .20, G))
    h.put(p, "night lamp", small_lamp("yellow_lt", "wall_blue"), at(-1.92, N - .18, G + .585))
    h.light("alcoba", -1.92, N - .18, G + .82)
    h.put(p, "wardrobe", wardrobe(.94, .48, 1.90, ("adobe_dk", "adobe", "wood")), south(-1.62, M + T, G))
    h.put(p, "dresser", drawers(.74, .40, .80, 3, ("adobe_dk", "adobe", "wood")), south(-.58, M + T, G))
    h.put(p, "television", television(False), south(-.60, M + T + .24, G + .815))
    h.put(p, "hats", pegs(True, "wool_lt", False, ("knit", "knit_dk", "flower_pink", "knit", "canvas", "knit_dk")), on(south, -2.75, M + T, 1.86), True)
    h.put(p, "portrait", photo(.34, .42, [(-.3, .76, "ink", "hair", "adobe"), (.32, .68, "wall_white", "hair", skin)], "rosado", "wood_dk"), on(west, -X, 1.55, 1.72), True)
    h.put(p, "rug", rug(1.0, .62, "knit", ("canvas", "flower_pink"), 2), at(-1.55, 1.52, G))
    h.put(p, "curtain", drapes(1.22, .98, "flower_pink", "canvas"), on(north, -1.30, N, 2.22), True)
    h.bulb(p, "alcoba_techo", -1.45, 1.30, C, 2.30, "rosado")

    # Patio: herbs in oil tins, crates that go back to the depot, aprons on the line.
    p = "patio"
    patio(h, -W, W, casa.D, end, "wall_ochre", "wall_terra", paving=("tile_c", "tile_a"), size=.50)
    a, b, e = -W + .16, W - .16, end - .16
    h.put(p, "laundry sink", laundry_sink(1.0, .58), at(2.72, e, YARD))
    h.put(p, "washing", washing((a, casa.D + .84, 2.02), (b, casa.D + 1.02, 2.02), [(.13, "towel", "flower_pink"), (.26, "sheet", "wall_white"), (.44, "shirt", "canvas")]), wall=True)
    for x, y, n, cs in ((-3.10, e - .28, 4, ("canvas_red", "wall_blue")), (-2.52, e - .20, 3, ("cart_green", "canvas_red")), (-3.12, e - .78, 2, ("wall_blue", "canvas_red"))):
        h.put(p, "crates", drink_crates(n, cs, False), at(x, y, YARD, 90 if n != 3 else 0))
    h.put(p, "plank", shelf(1.30, .26), north(-.75, e, .72))
    for i, (x, color) in enumerate(((-1.22, "yellow"), (-.92, "steel"), (-.62, "wall_blue"), (-.32, "yellow"))):
        h.put(p, "herbs", tin_plant(rng, .17, color), at(x, e - .14, .72))
    h.put(p, "geranium", geranium(.32, .18, "flower_red", rng), at(1.55, e - .24, YARD))
    h.put(p, "bucket", bucket("canvas_red"), at(1.98, e - .22, YARD, 30))
    h.put(p, "broom", broom(), at(b - .06, casa.D + .75, YARD, 90) @ spin(-5, "X"))
    h.put(p, "patio lamp", wall_lamp(), on(south, .60, casa.D, 2.42), True)
    h.light("patio", .60, casa.D + .30, 2.35)

    for name, place in {"mostrador": (.32, -1.20, top + .002), "cajon": (-.11, -1.06, G + .436), "estante_1": (1.02, M - .24, G + boards[1] + .002), "estante_2": (-2.18, M - .22, G + boards[2] + .002),
                        "nevera": (-X + .30, -.42, G + 1.862), "mesa": (2.98, -.95, G + .746), "cocina": (1.52, N - .40, G + .862), "despensa": (.40, M + T + .09, G + 1.722),
                        "mesa_noche": (-2.10, N - .30, G + .585), "patio": (-3.10, e - .28, YARD + 1.08)}.items():
        h.spot(name, *place)

    h["after_boards_door"].add(planks(1.02, 2.1, 15, 4), Matrix.Translation((2.50, F - .05, .22)))
    h["after_boards_window"].add(planks(1.30, 1.2, 16, 3), Matrix.Translation((-2.35, F - .30, 1.05)))
    r = random.Random(19)
    q = Part()
    goods(q, -.9, .5, 0, 0, r, .15, (.12, .18), gap=.12)
    h["after_mess_0"].add(fallen(q, "X", 90), at(-.25, -1.70, G + .002))
    h["after_mess_0"].add(fallen(stool("wall_blue"), "X", 100, 40), at(1.12, -1.10, G))
    h["after_mess_0"].add(papers(r, 7, 1.2), at(.2, -1.8, G + .002))
    h["after_mess_0"].add(fallen(chair("zocalo_blue"), "X", 92, 65), at(-.9, casa.D + 1.25, YARD))
    h["after_mess_0"].add(papers(r, 4, .5), at(-1.2, 1.6, G + .013))
    h["after_glass_0"].add(shards(r, 10, .7), at(-2.3, S + .72, G + .003))
    h["after_glass_1"].add(shards(r, 8, .5), at(-.7, -1.55, G + .003))
    h["after_rubbish"].add(bag(5), at(-1.9, casa.D + .40, YARD))
    h["after_rubbish"].add(bag(6), at(-2.45, casa.D + .42, YARD))
    h.targets = {"tienda": (.3, -1.70, G), "mostrador": (-.6, -.42, G), "zaguan": (2.3, -1.0, G), "cocina": (1.9, 1.35, G), "alcoba": (-1.4, 1.35, G), "patio": (.4, 3.4, YARD)}
    return h


# -- the seamstress's house ----------------------------------------------------------------
def sewing_machine():
    """Black machine on its treadle table; back at y = 0, one sits in front."""
    p = Part()
    p.box((1.02, .46, .035), (0, -.23, .735), "wood_lt")
    p.box((.98, .42, .06), (0, -.23, .69), "wood")
    p.box((.20, .015, .11), (-.38, -.445, .655), "wood_dk")
    for x in (-.40, .40):
        for a, b in (((x, -.06, .02), (x, -.34, .67)), ((x, -.40, .02), (x, -.12, .67))):
            rod(p, [a, b], .016, "iron", 4)
        p.box((.04, .44, .03), (x, -.23, .015), "iron")
    p.box((.80, .03, .03), (0, -.23, .33), "iron")
    p.box((.36, .24, .02), (0, -.25, .10), "iron_lt", turn=Matrix.Rotation(.18, 3, "X"))
    p.lathe([(.15, -.015), (.15, .015)], 8, (.34, -.14, .28), "iron", axis="X")
    z = .7525
    p.box((.46, .18, .035), (.06, -.24, z + .0175), "ink")
    p.box((.08, .11, .24), (.24, -.24, z + .15), "ink", taper=(.8, .8))
    p.box((.40, .075, .075), (.06, -.24, z + .275), "ink")
    p.box((.075, .085, .17), (-.11, -.24, z + .225), "ink")
    rod(p, [(-.11, -.24, z + .15), (-.11, -.24, z + .04)], .007, "chrome", 3)
    p.lathe([(.065, 0), (.065, .022)], 8, (.285, -.24, z + .265), "chrome", axis="X")
    p.lathe([(.022, 0), (.022, .06)], 6, (.13, -.24, z + .31), "flower_pink")
    m = frame((.05, -.2775, z + .275), (1, 0, 0), UP)
    flat(p, m, [(-.12, -.012), (.15, -.012), (.15, .012), (-.12, .012)], "wall_ochre", .001)
    flat(p, m, [(-.05, -.258), (.18, -.258), (.18, -.244), (-.05, -.244)], "wall_ochre", .001)
    cloth = [[(-.30, -.02, z + .003), (.02, -.02, z + .003)], [(-.30, -.16, z + .038), (.02, -.16, z + .038)], [(-.32, -.33, z + .038), (.00, -.33, z + .038)], [(-.34, -.462, z + .004), (-.02, -.462, z + .004)], [(-.35, -.475, z - .30), (-.03, -.475, z - .26)]]
    sheet(p, cloth[::-1], lambda i, j: "flower_pink" if i % 2 else "rosado")
    return p


def party_dress(main="flower_pink", light="rosado"):
    """The dress of a girl who turns fifteen, on its dummy."""
    p = Part()
    n = 12
    ring = lambda a, z, k=0.0: [((a + (k if i % 2 else -k)) * math.cos(math.tau * i / n), (a + (k if i % 2 else -k)) * .92 * math.sin(math.tau * i / n), z) for i in range(n)]
    p.loft([ring(.43, .03, .025), ring(.38, .34, .015)], light, caps=(False, False), colors=lambda i, j: light if j % 2 else "wall_white")
    p.loft([ring(.41, .30, .022), ring(.31, .62, .012), ring(.13, .98)], main, caps=(False, False), colors=lambda i, j: main if j % 2 else light)
    p.lathe([(.135, .97), (.125, 1.04), (.165, 1.26), (.16, 1.31), (.0, 1.33)], 8, (0, 0, 0), light, colors=["yellow_lt", light, light, "canvas"], caps=(False, False))
    p.lathe([(.05, 1.32), (.045, 1.40), (.0, 1.46)], 6, (0, 0, 0), "wood_lt", caps=(False, False))
    for s in (-1, 1):
        p.lathe([(0, -.07), (.075, 0), (0, .07)], 5, (s * .185, 0, 1.25), main, caps=(False, False))
    p.lathe([(.16, 0), (.15, .03)], 6, (0, 0, 0), "wood_dk")
    return p


def cutting_table(w=1.45, d=.78, h=.88):
    """Work table with a length of cloth, a paper pattern, scissors and the tape."""
    p = Part()
    p.add(table(w, d, h, "plank_lt", "wood"))
    p.box((w - .16, d - .16, .025), (0, 0, .22), "plank")
    z = h + .001
    sheet(p, [[(-.62, -.41, z - .34), (.02, -.41, z - .30)], [(-.62, -.394, z + .002), (.02, -.394, z + .002)], [(-.62, .30, z + .002), (.02, .30, z + .002)]], lambda i, j: "wall_blue" if i else "blue_wood_lt")
    m = Matrix.Translation((0, 0, z + .002))
    flat(p, m, [(-.52, -.30), (-.18, -.32), (-.10, -.05), (-.20, .20), (-.46, .22), (-.56, -.02)], "paper", .002)
    flat(p, m, [(-.44, -.22), (-.24, -.23), (-.19, -.04), (-.27, .13), (-.42, .14), (-.48, -.02)], "canvas", .003)
    for turn in (8, -8):                                     # scissors
        q = Matrix.Translation((.20, -.16, z)) @ spin(35 + turn)
        flat(p, q, [(-.004, .0), (.012, .0), (.004, .15)], "chrome", .004 + .001 * (turn > 0))
        flat(p, q, round_points(.02 if turn < 0 else -.02, -.05, .030, 6), "canvas_red", .004)
        flat(p, q, round_points(.02 if turn < 0 else -.02, -.05, .017, 6), "plank_lt", .0045)
    tape = [(.30, .20), (.42, .10), (.50, .22), (.62, .12), (.68, .24)]
    for a, b in zip(tape, tape[1:]):
        a, b = V((*a, z)), V((*b, z))
        k = (b - a).normalized().cross(UP) * .010
        quad(p, [a - k, b - k, b + k, a + k], "yellow", UP)
    for x, y, c in ((.36, -.24, "canvas_red"), (.45, -.20, "cart_green"), (.41, -.12, "yellow")):
        p.lathe([(.024, 0), (.024, .06)], 6, (x, y, z), c)
    p.box((.30, .24, .05), (-.40, .0, .2575), "flower_pink")
    p.box((.28, .22, .05), (-.40, .0, .3075), "aguamarina")
    return p


def garment_rail(w=1.25, colors=("flower_red", "wall_white", "blue_wood_lt", "yellow", "knit", "cart_green", "canvas", "rosado"), h=1.58):
    """Rail with finished clothes, along x; it stands on two feet, centred."""
    p = Part()
    rod(p, [(-w / 2, 0, h), (w / 2, 0, h)], .014, "chrome", 4)
    for s in (-1, 1):
        rod(p, [(s * w / 2, 0, .03), (s * w / 2, 0, h)], .014, "chrome", 4)
        p.box((.03, .42, .03), (s * w / 2, 0, .015), "chrome_dk")
    n = len(colors)
    for i, c in enumerate(colors):
        x, long = -w / 2 + .10 + (w - .20) * (i + .5) / n, (.92, .66, 1.02, .74)[i % 4]
        p.box((.075, .40, long), (x, 0, h - .09 - long / 2), c, taper=(.7, .86))
        p.box((.02, .20, .05), (x, 0, h - .065), "wood_lt", taper=(1, .1))
    return p


def cloth_shelf(w, deep, tall, rng, shelves=2, wood="blue_wood", colors=("flower_red", "wall_white", "aguamarina", "yellow", "flower_pink", "wall_blue", "lila", "canvas", "cart_green", "orange", "rosado", "knit")):
    """Recess with folded lengths of cloth."""
    p, t = Part(), .03
    p.add(apto.hollow(w, deep, tall, t, wood, wood + "_dk", chamfer=0))
    step = tall / (shelves + 1)
    for i in range(shelves + 1):
        z = step * i + (.011 if i else t)
        if i:
            p.box((w - 2 * t, deep - t - .02, .022), (0, -(deep + t) / 2 + .02, step * i), wood + "_lt")
        n = 3
        for k in range(n):
            x, y = -w / 2 + .04 + (w - .08) * (k + .5) / n, z
            for j in range(rng.randint(3, 5)):
                thick = rng.uniform(.045, .075)
                if y + thick > z + step - .07:
                    break
                p.box(((w - .12) / n - rng.uniform(.0, .04), .22, thick), (x, -deep + .13, y + thick / 2), colors[(i * 5 + k * 3 + j) % len(colors)])
                y += thick
    return p


def spool_board(rows=3, n=7, colors=("flower_red", "orange", "yellow", "cart_green", "aguamarina", "wall_blue", "lila", "knit", "wall_white", "ink")):
    """Threads on pegs, in (u, v, n)."""
    p = Part()
    w, h = n * .095 + .05, rows * .125 + .05
    p.box((w, h, .018), (0, 0, .009), "wood_lt")
    for j in range(rows):
        for i in range(n):
            u, v = -w / 2 + .0725 + .095 * i, -h / 2 + .085 + .125 * j
            p.box((.044, .066, .044), (u, v, .042), colors[(i + j * 4) % len(colors)])
            p.box((.056, .012, .054), (u, v - .038, .044), "canvas")
    return p


def ironing_board():
    """Along x, centred, with the iron standing at one end."""
    p = Part()
    top = [(-.62, -.16), (.40, -.16), (.60, -.07), (.60, .07), (.40, .16), (-.62, .16)]
    p.loft([[(x, y, .82) for x, y in top], [(x, y, .855) for x, y in top]], "wall_blue")
    flat(p, Matrix.Translation((0, 0, .855)), [(x * .94, y * .84) for x, y in top], "canvas", .002)
    for s in (-1, 1):
        for y in (-.11, .11):
            rod(p, [(s * .42, y, .82), (-s * .36, y, .01)], .012, "steel", 3)
        p.box((.03, .30, .02), (s * .36, 0, .01), "steel_dk")
    sole = [(-.10, -.055), (.03, -.05), (.12, 0), (.03, .05), (-.10, .055)]
    m = at(-.46, 0, .857, 20)
    p.loft([[m @ V((x * k, y * k, z)) for x, y in sole] for k, z in ((1, 0), (.98, .02), (.72, .075))], "canvas_red", colors=lambda i, j: "chrome" if i == 0 else "canvas_red")
    rod(p, [m @ V(q) for q in ((-.07, 0, .07), (-.08, 0, .13), (.05, 0, .13), (.05, 0, .07))], .013, "ink", 4)
    return p


def hutch(w=.98, h=1.84, wood=("blue_wood", "blue_wood_lt", "blue_wood_dk"), plates=("plate", "wall_blue", "plate", "yellow_lt")):
    """Dresser with the good plates; back at y = 0."""
    p = Part()
    p.add(console(w, .40, .84, wood))
    p.box((w - .04, .02, h - .86), (0, -.01, (h + .86) / 2), wood[0])
    for x in (-1, 1):
        p.box((.03, .24, h - .86), (x * (w / 2 - .035), -.13, (h + .86) / 2), wood[0])
    p.box((w + .04, .28, .035), (0, -.14, h), wood[2])
    step = (h - .88) / 2
    p.box((w - .08, .22, .022), (0, -.12, .87 + step), wood[1])
    tilt = Matrix.Rotation(math.radians(78), 3, "X")
    for j in range(2):
        z, n = .866 + step * j + (.016 if j else 0), 4
        for i in range(n):
            x, r = -w / 2 + .05 + (w - .10) * (i + .5) / n, .098
            if j == 1 and i == 1:
                p.add(chocolate_jug(), at(x, -.13, z - .0, 200) @ Matrix.Diagonal((.9, .9, .9, 1)))
                continue
            c = plates[(i + j) % len(plates)]
            m = Matrix.Translation((x, -.045, z + r)) @ frame((0, 0, 0), (1, 0, 0), (0, .18, 1))
            p.loft([[m @ V((r * k * math.cos(math.tau * (a + .5) / 8), r * k * math.sin(math.tau * (a + .5) / 8), n_)) for a in range(8)] for k, n_ in ((1, 0), (.96, .014))], c)
            flat(p, m, round_points(0, 0, r * .58, 8), "wall_blue" if c == "plate" else "plate", .015)
    for i in range(3):
        p.add(cup(("plate", "wall_blue", "plate")[i]), at(-.24 + .24 * i, -.32, .864, 200 + 30 * i))
    return p


def rag_doll():
    """Rag doll sitting, looking towards -y."""
    p = Part()
    p.box((.15, .10, .18), (0, 0, .10), "flower_red", taper=(.6, .8))
    p.lathe([(0, .17), (.062, .215), (.058, .275), (0, .31)], 6, (0, 0, 0), "adobe", caps=(False, False))
    p.lathe([(.066, .245), (.062, .29), (0, .325)], 6, (0, .008, 0), "hair", caps=(False, False))
    for s in (-1, 1):
        rod(p, [(s * .045, -.03, .035), (s * .065, -.19, .03)], .020, "canvas", 4)
        rod(p, [(s * .055, 0, .16), (s * .125, -.03, .07)], .016, "adobe", 4)
        p.lathe([(0, -.045), (.030, 0), (0, .045)], 4, (s * .080, .005, .235), "hair", caps=(False, False))
    return p


def drawing(kind=0):
    """A child's drawing pinned to the wall, in (u, v, n)."""
    p, m = Part(), Matrix()
    flat(p, m, [(-.16, -.12), (.16, -.12), (.16, .12), (-.16, .12)], "yellow_lt" if kind else "glass_lt", .002)
    flat(p, m, [(-.145, -.105), (.145, -.105), (.145, .105), (-.145, .105)], "plate", .003)
    if kind == 0:
        flat(p, m, [(-.09, -.09), (.03, -.09), (.03, .0), (-.09, .0)], "canvas_red", .004)
        flat(p, m, [(-.11, .0), (.05, .0), (-.03, .07)], "wall_blue", .004)
        flat(p, m, round_points(.10, .065, .025, 6), "yellow", .004)
    else:
        for u, c in ((-.07, "flower_pink"), (.04, "wall_blue")):
            flat(p, m, [(u - .035, -.09), (u + .035, -.09), (u + .012, .01), (u - .012, .01)], c, .004)
            flat(p, m, round_points(u, .035, .022, 6), "adobe", .004)
        flat(p, m, [(-.13, -.10), (.13, -.10), (.13, -.09), (-.13, -.09)], "leaf", .005)
    return p


def casa_blanca():
    h = House("casa_blanca_abierta", {})
    rng = h.rng
    W, F, L, X, N = casa.W, casa.F, casa.FLOOR, casa.W - SIDE, casa.D - BACK
    S, S1, C0, C1 = F + casa.THICK, F + THIN, L - SLAB, casa.TOP - .05
    rise = (L - G) / 16
    ly = N - STAIR
    x0, bx, hx = 1.80, 1.80 - 15 * RUN, 1.55                # first riser, last riser, near end of the well
    Q0, Q1, P = .75, .85, .80
    end = casa.D + 2.30
    yard_door = (1.78, 2.77, G, 2.22)
    h.turns = {"door_balcony_1_r": 150, "door_balcony_2_l": 150, "door_balcony_2_r": 135, "door_balcony_3_l": 135}
    c = facade(h, [yard_door])
    window_inside(h, (-2.30, -1.10, 1.0, 2.25), F + .19, S, c, "floor_0", ("wall_blue", "canvas"))
    to_shop, to_bed = (-.60, .36, G, 2.22), (.22, 1.16, L, L + 2.12)
    h.gap("y", *to_shop, (Q0, Q1), lining="blue_wood")
    h.gap("x", *yard_door, (N, casa.D), casing=(1, 0), sill="stone_dk", lining="blue_wood")
    h.gap("y", *to_bed, (P, P + T), "floor_1", lining="blue_wood")
    recess = (-1.72, -.52)
    h.gap("x", *recess, G + .30, G + 1.62, (ly - T, ly), lining=None)

    p = "floor_0"
    h.walls(p, [(-X, S), (-X, ly - T), (Q0, ly - T), (Q0, S)], G, C0, "wall_white", "rosado", skirt="blue_wood", band="blue_wood_lt")
    h.walls(p, [(Q1, S), (Q1, ly), (bx, ly), (bx, N), (X, N), (X, S)], G, C0, "wall_white", "wall_blue", skirt="blue_wood_dk", band="blue_wood_dk")
    h.floor(p, [(-X, Q0, S, ly - T)], G, "boards", "plank", "plank_lt", "adobe", size=.25)
    h.floor(p, [(Q1, X, S, ly), (x0, X, ly, N)], G, "stars", "wall_white", "wall_blue", "zocalo_blue", size=.40)
    h.flight(p, (x0, ly, G), (-1, 0), (0, 1), 16, rise, ("wall_white", "plank", "blue_wood"), sides=(("wall_white", 4), 0))
    slope = lambda x: G + rise * ((x0 - x) / RUN + .55)
    h.rail(p, [(x0 - .05, ly - .014, slope(x0 - .05)), (Q1 + .02, ly - .014, slope(Q1 + .02))], "blue_wood", "blue_wood_lt", height=.90, posts=(1, 0), drop=.15)

    h.floor("floor_1", [(-X, P, S1, ly), (-X, bx, ly, N)], L, "boards", "wood_lt", "plank_dk", "adobe", size=.25)
    h.floor("floor_1", [(P + T, X, S1, ly - T), (hx + T, X, ly - T, N)], L, "boards", "plank_dk", "wood_lt", "adobe", size=.25)
    h.ceiling("floor_1", [(-X, Q0, S, ly - T)], C0, "wall_white", "blue_wood")
    h.ceiling("floor_1", [(Q1, X, S, ly), (hx, X, ly, N)], C0, "wall_white")
    stairwell(h, [(bx, ly), (bx, N), (hx, N), (hx, ly)], C0, L, "wall_white")
    h.walls("floor_1", [(-X, S1), (-X, N), (hx, N), (hx, ly), (P, ly), (P, S1)], L, C1, "wall_white", "yellow_lt", skirt="blue_wood", band="blue_wood_lt")
    h.walls("floor_1", [(P + T, S1), (P + T, ly - T), (hx + T, ly - T), (hx + T, N), (X, N), (X, S1)], L, C1, "wall_white", "lila", skirt="blue_wood", band="blue_wood_lt")
    h.ceiling("roof", [(-X, P, S1, ly), (P + T, X, S1, ly - T)], C1, "wall_white", "blue_wood", 1.05)
    h.ceiling("roof", [(-X, hx, ly, N), (hx + T, X, ly - T, N)], C1, "wall_white")
    h.rail("floor_1", [(bx + .02, ly - .04, L), (P, ly - .04, L)], "blue_wood", "blue_wood_lt", posts=(1, 0))
    for a0, a1, z0, z1 in [q[1:] for q in casas.LAYOUTS["casa_blanca"]["openings"] if q[0] == "french"]:
        rim(h["floor_1"], face_of((X, S1), (-X, S1)), (X - a1, X - a0, z0, z1), "blue_wood_lt")
    rim(h[p], face_of((X, S), (-X, S)), (X - 2.35, X - 1.25, G, 2.50), "blue_wood_lt")
    blue = ("blue_wood_dk", "blue_wood", "blue_wood_lt")
    h.door("door_patio", "x", *yard_door, N, -1, "hi", 88, blue, glass=(1,), rows=(1, 1.1))
    h.door("door_bedroom", "y", *to_bed, P + T, 1, "lo", 170, blue)

    # Workshop: the machine at the window, the dress for Saturday on its dummy.
    h.put(p, "sewing machine", sewing_machine(), south(-1.70, S + .02, G))
    h.put(p, "chair", chair("wool_red", "wood"), at(-1.62, S + .84, G, 0))
    h.put(p, "cutting table", cutting_table(), at(-1.00, .06, G))
    h.put(p, "dress", party_dress(), at(.32, S + .43, G))
    h.put(p, "garments", garment_rail(), at(-X + .25, -.10, G, 90))
    h.put(p, "cloth", cloth_shelf(recess[1] - recess[0], .34, 1.32, rng), north(sum(recess) / 2, ly - T + .34 - .008, G + .30), True)
    h.put(p, "ironing board", ironing_board(), at(-.02, ly - T - .22, G))
    h.put(p, "rolls", rolls(rng), at(-2.50, .86, G))
    h.put(p, "threads", spool_board(), on(west, -X, -1.62, 1.78), True)
    h.put(p, "mirror", mirror(.52, 1.35, "blue_wood"), on(east, Q0, -1.35, 1.22), True)
    h.put(p, "sign", board_sign(("ARREGLOS", "Y COSTURA"), .92, .36, .10, 1, "canvas_red", "canvas", "blue_wood"), on(north, .10, ly - T, 1.98), True)
    h.put(p, "pattern", paper_pattern(), on(west, -X, .82, 1.72), True)
    h.bulb(p, "taller", -1.05, -.35, C0, 2.26, "blue_wood_lt")

    # Hall that is also the kitchen.
    h.put(p, "fridge", fridge("plate", 1.50), east(X, -1.33, G))
    h.put(p, "counter", counter(1.16, .55, sink=.18, top="wall_white", cloth=("flower_red", "canvas")), east(X, -.43, G))
    h.put(p, "stove", stove(), east(X, .43, G))
    h.put(p, "gas", gas_cylinder(), at(X - .18, .90, G))
    splash(h[p], face_of((X, N), (X, S)), N - .72, N + 1.02, G + .87, G + 1.10, "plate", "flower_red")
    h.put(p, "greca", greca(), at(X - .40, .30, G + .882, -90))
    h.put(p, "pot", pot(.12, .13, "wall_blue", "steel"), at(X - .18, .56, G + .882, -90))
    h.put(p, "dish", dish(.13, "clay", "tile_c"), at(X - .30, -.86, G + .862))
    h.put(p, "shelf", shelf(1.10, .20, ("blue_wood_lt", "blue_wood")), east(X, -.38, 1.62))
    q = Part()
    goods(q, -.48, .20, -.10, 0, rng, .14, (.10, .18), gap=.05)
    for i in range(2):
        q.add(cup(("wall_blue", "plate")[i]), at(.30 + .13 * i, -.10, 0, 250))
    h.put(p, "jars", q, east(X, -.38, 1.62))
    h.put(p, "umbrella", pegs(False, "wall_ochre"), on(west, Q1, -1.32, 1.80), True)
    h.put(p, "calendar", calendar("wall_blue"), on(west, Q1, .82, 1.72), True)
    h.bulb(p, "cocina", 1.72, -.40, C0, 2.26, "canvas_red")

    # Upper floor: living room over the balcony; a girl does her homework here.
    p = "floor_1"
    h.put(p, "sofa", sofa(1.66, .76, "blue_wood_lt", "blue_wood", ("yellow", "flower_pink")), west(-X, -1.22, L))
    h.put(p, "doll", rag_doll(), west(-X + .40, -1.02, L + .455))
    h.put(p, "rug", rug(1.5, 1.0, "wall_blue", ("canvas", "zocalo_blue")), at(-1.35, -1.22, L, 90))
    h.put(p, "coffee table", table(.80, .46, .40, "plank_lt", "blue_wood"), at(-1.45, -1.22, L, 90))
    h.put(p, "homework", notebook("flower_red"), at(-1.47, -1.36, L + .401, 75))
    h.put(p, "flowers", vase(), at(-1.42, -1.00, L + .401))
    h.put(p, "hutch", hutch(), west(-X, .12, L))
    h.put(p, "television", television(), east(P - .24, -.86, L + .53, 6))
    h.put(p, "television table", console(.86, .42, .51, ("plank", "plank_lt", "plank_dk")), east(P, -.86, L))
    h.put(p, "drawing", drawing(0), on(west, -X, -1.62, L + 1.46), True)
    h.put(p, "drawing", drawing(1), on(west, -X, -1.22, L + 1.58), True)
    h.put(p, "photo", photo(.30, .38, [(-.28, .80, "wall_blue", "hair", "adobe"), (.36, .56, "flower_pink", "hair", "adobe")], "yellow_lt", "blue_wood"), on(west, -X, -.76, L + 1.52), True)
    h.put(p, "geranium", geranium(.26, .14, "flower_red", rng), at(.58, -1.60, L))
    h.put(p, "clock", clock("blue_wood", 7.7), on(east, P, -.86, L + 1.72), True)
    h.bulb(p, "sala", -1.0, -.30, C1, L + 2.10, "blue_wood_lt")

    h.put(p, "bed", bed(1.10, 1.90, ("blue_wood", "blue_wood_dk"), ("flower_pink", "aguamarina", "yellow_lt", "wall_white", "lila", "flower_red", "wall_white"), 2), north((hx + T + X) / 2, N, L))
    h.put(p, "wardrobe", wardrobe(.96, .50, 1.95, blue), east(X, -.62, L))
    h.put(p, "dresser", drawers(.72, .38, .82, 3, blue), west(P + T, -1.42 + .10, L))
    h.put(p, "lamp", small_lamp("rosado", "wall_white"), at(P + T + .18, -1.10, L + .834))
    h.light("alcoba", P + T + .18, -1.10, L + 1.07)
    h.put(p, "mirror", mirror(.42, .56, "blue_wood_lt"), on(west, P + T, -1.42, L + 1.46), True)
    h.put(p, "robe", apron("aguamarina", "wall_white"), on(north, 1.22, ly - T, L + 1.72), True)
    h.put(p, "cushion rug", rug(.9, .55, "flower_pink", ("canvas", "lila"), 2), at(1.62, .05, L, 90))
    h.bulb(p, "cama", 1.80, -.20, C1, L + 2.10, "rosado")

    # Patio: lengths of dyed cloth drying in the sun.
    p = "patio"
    patio(h, -W, W, casa.D, end, "wall_white", "zocalo_blue", paving=("slab_c", "slab_a"), size=.60)
    a, b, e = -W + .16, W - .16, end - .16
    h.put(p, "laundry sink", laundry_sink(1.10, .60), at(-1.95, e, YARD))
    h.put(p, "washing", washing((a, casa.D + .75, 2.04), (b, casa.D + 1.45, 2.04), [(.14, "sheet", "aguamarina"), (.31, "sheet", "yellow"), (.48, "sheet", "flower_pink"), (.76, "shirt", "wall_white"), (.90, "socks", "canvas_red")]), wall=True)
    h.put(p, "bucket", bucket("wall_blue"), at(-1.10, e - .22, YARD, 20))
    h.put(p, "bench", table(1.05, .32, .42, "plank_lt", "plank_dk"), at(.55, e - .18, YARD))
    h.put(p, "basket", basket(), at(.78, e - .18, YARD + .421))
    h.put(p, "geranium", geranium(.30, .17, "flower_pink", rng), at(b - .24, e - .24, YARD))
    h.put(p, "geranium", geranium(.22, .13, "flower_red", rng), at(b - .62, e - .20, YARD))
    h.put(p, "herbs", tin_plant(rng, .18, "wall_blue"), at(.20, e - .18, YARD + .421))
    h.put(p, "patio lamp", wall_lamp(), on(south, 1.50, casa.D, 2.30), True)
    h.light("patio", 1.50, casa.D + .30, 2.23)

    for name, place in {"maquina": (-2.08, S + .20, G + .754), "mesa_corte": (-.52, .22, G + .884), "telas": (-.72, ly + .02, G + .30 + .455), "meson": (X - .34, -.30, G + .862), "repisa": (X - .10, .10, 1.622),
                        "nevera": (X - .28, -1.33, G + 1.502), "mesa_sala": (-1.30, -1.50, L + .402), "vajilla": (-X + .30, .44, L + .858), "comoda": (P + T + .22, -1.52, L + .836), "banca": (.38, e - .18, YARD + .422)}.items():
        h.spot(name, *place)

    h["after_boards_door"].add(planks(1.24, 2.2, 25, 4), Matrix.Translation((1.80, F - .05, .20)))
    h["after_boards_window"].add(planks(1.30, 1.1, 26, 3), Matrix.Translation((-1.70, F - .30, 1.05)))
    r_ = random.Random(29)
    h["after_mess_0"].add(fallen(chair("wool_red"), "X", 92, 25), at(-.55, -1.25, G))
    h["after_mess_0"].add(papers(r_, 6, .9, ("paper", "canvas")), at(-.8, -1.0, G + .002))
    q = Part()
    for i, col in enumerate(("aguamarina", "yellow", "flower_red")):
        q.box((.40, .28, .06), (.30 * i, .12 * (i % 2), .03), col, turn=Matrix.Rotation(.7 * i, 3, "Z"))
    h["after_mess_0"].add(q, at(-1.9, .92, G))
    h["after_mess_1"].add(papers(r_, 6, .8), at(-.6, -1.4, L + .002))
    h["after_mess_1"].add(fallen(table(.42, .42, .44, "plank_lt", "blue_wood"), "Y", 90, 20), at(-.10, .70, L))
    h["after_glass_0"].add(shards(r_, 9, .6), at(-1.7, S + 1.15, G + .003))
    h["after_glass_1"].add(shards(r_, 8, .5), at(-.2, S1 + .60, L + .002))
    h["after_rubbish"].add(bag(7), at(b - .32, casa.D + .75, YARD))
    h["after_rubbish"].add(bag(8), at(b - .36, casa.D + 1.35, YARD))
    h.targets = {"taller": (-.4, -.95, G), "zaguan": (1.6, -.6, G), "patio": (.6, 3.6, YARD), "sala": (-.4, .2, L), "alcoba": (1.55, -.6, L), "balcon": (-1.7, F - .36, L), "balcon_2": (1.7, F - .36, L), "descanso": (-2.3, 1.9, L)}
    return h


# -- the baker's house ------------------------------------------------------------------------
def loaf(p, x, y, z, l=.13, r=.045, color="arepa_dk", turn=0.0, cuts=False):
    """Long bread lying on z."""
    m = Matrix.Translation((x, y, z + r * .7)) @ spin(turn) @ Matrix.Diagonal((1, 1, .8, 1))
    q = Part()
    q.lathe([(0, -l), (r, -l * .55), (r, l * .55), (0, l)], 6, (0, 0, 0), color, axis="X", caps=(False, False))
    if cuts:
        for u in (-.4, 0, .4):
            quad(q, [(l * u - .012, -r * .5, r * .93), (l * u + .012, -r * .3, r * .95), (l * u + .012, r * .5, r * .93), (l * u - .012, r * .3, r * .95)], "arepa", UP)
    p.add(q, m)


def bread_basket(rng, w=.42, d=.32, kind=0, color="plank_lt"):
    """Low basket: 0 rolls, 1 long loaves, 2 rings with guava."""
    p, h = Part(), .10
    ring = lambda k, z: [(-w / 2 + k, -d / 2 + k, z), (w / 2 - k, -d / 2 + k, z), (w / 2 - k, d / 2 - k, z), (-w / 2 + k, d / 2 - k, z)]
    p.loft([ring(.03, 0), ring(0, h)], color, caps=(False, False))
    quad(p, ring(.019, h - .045), "canvas", UP)
    p.loft([ring(.019, h - .045), ring(.002, h)], "plank", caps=(False, False), fix=False)
    if kind == 0:
        for i in range(6):
            lozenge(p, (-w / 2 + .085 + (w - .17) * (i % 3) / 2, -.065 + .13 * (i // 3) + rng.uniform(-.01, .01), h), .066, ("arepa", "arepa_dk", "adobe")[(i * 2) % 3], .75)
    elif kind == 1:
        for i in range(4):
            loaf(p, -w / 2 + .08 + (w - .16) * i / 3, 0, h - .03, .15, .046, ("arepa_dk", "adobe")[i % 2], 90 + rng.uniform(-6, 6), i % 2 == 0)
    else:
        for i in range(2):
            c = (-w / 4 + w / 2 * i, 0, h + .005)
            for k in range(5):
                a = math.tau * k / 5
                lozenge(p, (c[0] + .060 * math.cos(a), .060 * math.sin(a), c[2]), .044, "flower_red" if k % 5 == i else "arepa_dk", .8)
    return p


def bread_wall(rng, w=1.8, levels=3):
    """Tilted shelves with baskets of bread; back at y = 0."""
    p = Part()
    for x in (-w / 2 + .02, w / 2 - .02):
        p.box((.04, .36, 1.92), (x, -.18, .96), "wood")
    p.box((w, .38, .04), (0, -.19, 1.94), "wood_dk")
    p.box((w - .08, .34, .50), (0, -.17, .25), "wood_lt")
    for i in range(3):
        x = -w / 2 + .04 + (w - .08) * (i + .5) / 3
        flat(p, frame((x, -.34, .25), (1, 0, 0), UP), [(-w / 6 + .04, -.20), (w / 6 - .04, -.20), (w / 6 - .04, .20), (-w / 6 + .04, .20)], "wood", .001)
        p.box((.10, .02, .02), (x, -.35, .40), "wood_dk")
    tilt = spin(14, "X")
    for j in range(levels):
        z = .66 + .43 * j
        m = Matrix.Translation((0, -.17, z)) @ tilt
        q = Part()
        q.box((w - .08, .36, .022), (0, 0, -.011), "plank")
        q.box((w - .08, .02, .05), (0, -.18, .012), "wood_lt")
        for i in range(4):
            q.add(bread_basket(rng, (w - .16) / 4 - .03, .30, (i + j) % 3 if j else (i % 2)), Matrix.Translation((-w / 2 + .08 + (w - .16) * (i + .5) / 4, .005, 0)))
        p.add(q, m)
    return p


def brick_oven(w=1.45, d=1.10, h=1.72):
    """Wood-fired oven: brick front, arched mouth with embers; back at y = 0."""
    p, rng = Part(), random.Random(3)
    p.box((w, d, h), (0, -d / 2, h / 2), "wall_white")
    p.box((w + .04, d + .03, .06), (0, -d / 2 - .012, h + .01), "tile_c")
    m = frame((0, -d, 0), (1, 0, 0), UP)
    p.box((w - .10, .09, .05), (0, -d - .045, .86), "stone")
    arch = lambda r, up: [(-r, .885)] + [(-r * math.cos(math.pi * i / 6), .885 + up + r * .72 * math.sin(math.pi * i / 6)) for i in range(7)] + [(r, .885)]
    flat(p, m, arch(.46, .16)[::1][::-1], "tile_b", .004)
    flat(p, m, arch(.34, .12)[::-1], "ink", .007)
    flat(p, m, [(-.24, .89), (.24, .89), (.18, .95), (.06, .985), (-.08, .96), (-.20, .94)], "gas", .009, GLOW)
    flat(p, m, [(-.14, .89), (.15, .89), (.08, .94), (-.04, .955)], "lamp", .011, GLOW)
    n = 9
    for i in range(n):                                       # voussoirs
        a = math.pi * (i + .5) / n
        c, s = math.cos(a), math.sin(a)
        q = m @ Matrix.Translation((-.405 * c, 1.025 + .30 * s, .005)) @ Matrix.Rotation(a - math.pi / 2, 4, "Z")
        flat(p, q, [(-.045, -.050), (.045, -.050), (.050, .055), (-.050, .055)], ("tile_a", "tile_c", "clay")[i % 3], .001)
    for row, z in enumerate((.12, .27, .42, .57, .72)):
        for k in range(5):
            u = -w / 2 + .16 + (w - .32) * (k + (.25 if row % 2 else 0)) / 4.25
            if abs(u) < .30 and z < .66:
                continue
            flat(p, m, [(u - .10, z - .05), (u + .10, z - .05), (u + .10, z + .05), (u - .10, z + .05)], rng.choice(("tile_a", "tile_c", "clay", "adobe")), .003)
    flat(p, m, [(-.26, .06), (.26, .06), (.26, .62), (-.26, .62)], "ink", .003)
    for i in range(7):                                       # firewood
        q = Part()
        q.lathe([(.062, -.06), (.062, .04)], 6, (0, 0, 0), "trunk", axis="Y", caps=(True, True))
        p.add(q, Matrix.Translation((-.17 + .115 * (i % 4) + (.055 if i > 3 else 0), -d - .015, .125 + .105 * (i // 4))))
    return p


def tray_rack(rng, levels=6, w=.56, d=.50):
    """Trolley with trays of bread, some still raw."""
    p = Part()
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((.03, .03, 1.62), (x * w / 2, y * d / 2, .89), "steel")
            p.box((.05, .05, .08), (x * w / 2, y * d / 2, .04), "ink")
    p.box((w + .03, d + .03, .03), (0, 0, 1.70), "steel_dk")
    for i in range(levels):
        z = .26 + .235 * i
        p.box((w - .01, d + .02, .018), (0, 0, z), "steel_dk")
        if i == 4:
            continue
        for k in range(6):
            x, y = -w / 2 + .11 + (w - .22) * (k % 3) / 2, -.12 + .24 * (k // 3)
            if i % 2:
                loaf(p, x, y, z + .009, .085, .040, "arepa_dk" if i > 2 else "canvas", 90)
            else:
                lozenge(p, (x, y, z + .035), .055, "arepa" if i < 4 else "arepa_dk", .7)
    return p


def kneading_table(w=1.50, d=.74, h=.86):
    """Floured table with dough, a rolling pin and cut rolls."""
    p = Part()
    p.box((w, d, .06), (0, 0, h - .03), "plank_lt")
    legs(p, w, d, h - .05, .08, "wood_lt", .05)
    p.box((w - .16, d - .16, .03), (0, 0, .20), "plank")
    m = Matrix.Translation((0, 0, h))
    flat(p, m, [(-.60, -.20), (-.30, -.30), (.10, -.24), (.34, -.05), (.10, .22), (-.35, .27), (-.62, .10)], "plate", .001)
    p.lathe([(.17, 0), (.18, .04), (.10, .10), (0, .115)], 8, (-.32, .02, h), "canvas", caps=(False, False))
    q = Part()
    q.lathe([(.018, -.24), (.018, -.17), (.034, -.165), (.034, .165), (.018, .17), (.018, .24)], 6, (0, 0, 0), "wood_lt", axis="X")
    p.add(q, Matrix.Translation((.10, -.14, h + .036)) @ spin(24))
    for i in range(6):
        lozenge(p, (.42 + .13 * (i % 2), -.18 + .16 * (i // 2), h + .03), .050, "canvas", .7)
    p.box((.20, .012, .10), (.12, .16, h + .010), "steel", turn=Matrix.Rotation(1.45, 3, "X"))
    return p


def mixer():
    """Dough mixer: a steel bowl under a heavy arm."""
    p = Part()
    p.box((.42, .30, .74), (0, .24, .37), "wall_white")
    p.box((.36, .74, .20), (0, 0, .92), "wall_white")
    p.box((.42, .30, .10), (0, .24, .79), "wall_white")
    p.box((.50, .80, .07), (0, 0, .035), "steel_dk")
    p.lathe([(.16, .16), (.27, .34), (.28, .62), (.265, .62), (.25, .52), (0, .50)], 8, (0, -.12, 0), "steel", colors=["steel", "chrome", "chrome_dk", "steel_dk", "canvas"], caps=(True, False))
    p.box((.16, .16, .10), (0, -.12, .11), "steel_dk")
    rod(p, [(0, -.12, .83), (0, -.12, .62), (.10, -.12, .55)], .022, "chrome_dk", 4)
    for i, c in enumerate(("cart_green", "canvas_red")):
        p.box((.05, .02, .05), (-.05 + .10 * i, -.375, .94), c)
    return p


def peel():
    """The baker's long shovel, standing."""
    p = Part()
    rod(p, [(0, 0, .02), (0, 0, 1.42)], .016, "plank_lt", 4)
    p.loft([[(x, y, 1.40 + z) for x, z in ((-.10, .02), (.10, .02), (.14, .12), (.14, .38), (.08, .44), (-.08, .44), (-.14, .38), (-.14, .12))] for y in (-.009, .009)], "plank")
    return p


def trophies(rng):
    """Shelf of a man who raced on Sundays; its board is at z = 0, back at y = 0."""
    p = Part()
    p.add(shelf(1.30, .20))
    for x, k, c in ((-.50, 1.0, "yellow"), (-.24, .75, "steel"), (.28, 1.2, "yellow"), (.52, .7, "adobe")):
        p.box((.09 * k, .09 * k, .05 * k), (x, -.10, .025 * k), "wood_dk")
        p.lathe([(.012 * k, .05 * k), (.016 * k, .10 * k), (.055 * k, .15 * k), (.060 * k, .23 * k)], 6, (x, -.10, 0), c, caps=(False, True))
        for s in (-1, 1):
            rod(p, [(x + s * .052 * k, -.10, .21 * k), (x + s * .095 * k, -.10, .20 * k), (x + s * .045 * k, -.10, .14 * k)], .007 * k, c, 3)
    p.lathe([(.10, 0), (.115, .045), (.07, .11), (0, .13)], 7, (.02, -.10, 0), "canvas_red", colors=["ink", "canvas_red", "plate"], caps=(True, False))
    for i, c in enumerate(("yellow", "steel", "adobe")):     # medals below the board
        u = -.18 + .18 * i
        m = frame((u, -.205, -.03), (1, 0, 0), UP)
        flat(p, m, [(-.018, -.20), (.018, -.20), (.018, .025), (-.018, .025)], ("wall_blue", "canvas_red", "yellow_lt")[i], .002)
        flat(p, m, round_points(0, -.23, .036, 8), c, .004)
    return p


def jersey():
    """Climber's jersey in a frame: white with red spots, in (u, v, n)."""
    p, m = Part(), Matrix()
    p.box((.66, .72, .025), (0, 0, .0125), "wood_dk")
    flat(p, m, [(-.30, -.33), (.30, -.33), (.30, .33), (-.30, .33)], "zocalo_blue", .026)
    flat(p, m, [(-.15, -.27), (.15, -.27), (.16, .06), (.24, -.02), (.29, .08), (.14, .26), (.05, .28), (0, .24), (-.05, .28), (-.14, .26), (-.29, .08), (-.24, -.02), (-.16, .06)], "plate", .028)
    for i in range(9):
        flat(p, m, round_points(-.10 + .10 * (i % 3) + (.02 if i // 3 % 2 else -.01), -.20 + .15 * (i // 3), .034, 6), "canvas_red", .030)
    for s in (-1, 1):
        flat(p, m, round_points(s * .215, .085, .030, 6), "canvas_red", .030)
    return p


def bicycle(color="canvas_red"):
    """Racing bicycle, in (u, v, n): wheels .62 apart from the middle, hung on a wall."""
    p = Part()
    n0 = .11
    wheels, r = ((-.50, 0), (.50, 0)), .33
    for cu, cv in wheels:
        for k0, k1, c in ((r, r - .028, "ink"), (r - .028, r - .046, "chrome")):
            n = 14
            outer = [(cu + k0 * math.cos(math.tau * i / n), cv + k0 * math.sin(math.tau * i / n)) for i in range(n)]
            inner = [(cu + k1 * math.cos(math.tau * i / n), cv + k1 * math.sin(math.tau * i / n)) for i in range(n)]
            for i in range(n):
                j = (i + 1) % n
                quad(p, [(*outer[i], n0), (*outer[j], n0), (*inner[j], n0), (*inner[i], n0)], c, UP)
        for i in range(4):
            a = math.pi * i / 4
            d, s = V((math.cos(a), math.sin(a), 0)) * (r - .04), V((-math.sin(a), math.cos(a), 0)) * .003
            q = V((cu, cv, n0 - .002))
            quad(p, [q - d - s, q + d - s, q + d + s, q - d + s], "chrome_dk", UP)
        p.box((.035, .035, .06), (cu, cv, n0), "chrome_dk")
    crank, seat, head, fork = V((-.06, -.03, n0)), V((-.17, .40, n0)), V((.34, .42, n0)), V((.50, 0, n0))
    rear = V((-.50, 0, n0))
    for a, b, c in ((crank, seat, color), (seat, head, color), (crank, head, color), (rear, crank, color), (rear, seat.lerp(crank, .15), color), (head, fork, "chrome")):
        rod(p, [a, b], .014, c, 4)
    rod(p, [head, head + V((.02, .08, 0)), head + V((.12, .09, 0)), head + V((.15, .01, 0)), head + V((.07, -.03, 0))], .012, "ink", 4)
    rod(p, [seat, seat + V((-.02, .08, 0))], .011, "chrome", 4)
    p.box((.22, .035, .10), seat + V((-.02, .10, 0)), "ink")
    p.lathe([(.075, -.006), (.075, .006)], 8, crank, "chrome")
    rod(p, [crank + V((0, 0, .03)), crank + V((.10, -.13, .03))], .010, "chrome_dk", 3)
    p.box((.08, .02, .06), crank + V((.10, -.14, .05)), "ink")
    for u in (-.12, .28):                                    # hooks under the top tube
        rod(p, [(u, .385, 0), (u, .385, n0 + .035), (u, .43, n0 + .035)], .010, "iron", 3)
    return p


def casa_verde():
    h = House("casa_verde_abierta", {})
    rng = h.rng
    W, F, D, L, X, N = casa.W, casa.F, casa.D, casa.FLOOR, casa.W - SIDE, casa.D - BACK
    S, S1, C0, C1 = F + casa.THICK, F + THIN, L - SLAB, casa.TOP - .05
    rise, y0 = (L - G) / 15, 2.15
    Q0, Q1, M, R = .91, 1.01, .35, .0                       # stair wall; shop | kitchen; living room | bedroom
    top, U0, soffit, ys = y0 - 14 * RUN, -.865, 2.36, -1.35
    end = D + 2.75                                          # the workshop takes the old yard
    E = end - .16
    to_shop, to_kitchen, to_stairs = (-.12, .80, G, 2.22), (-.12, .80, G, 2.22), (1.02, 1.94, G, 2.22)
    c = facade(h, [to_kitchen, to_stairs])
    window_inside(h, (.55, 1.60, .98, 2.15), F + .14, S, c, "floor_0", ("canvas_red", "canvas"))
    for x0 in (-1.30, .55):
        window_inside(h, (x0, x0 + .85, 3.45, 4.60), F + .14, S1, c, "floor_1", ("leaf", "canvas") if x0 > 0 else ("canvas", "leaf"))
    h.gap("x", *to_shop, (M, M + T))
    h.gap("x", *to_kitchen, (N, D))
    h.gap("x", *to_stairs, (N, D), casing=(0, 1))
    to_bed = (-.06, .86, L, L + 2.12)
    h.gap("x", *to_bed, (R, R + T), "floor_1")

    p = "floor_0"
    h.walls(p, [(-X, S), (-X, M), (Q0, M), (Q0, U0), (X, U0), (X, S)], G, C0, "wall_white", "plate", 1.10, skip=(3,), skirt="canvas_red", band="canvas_red")
    h.walls(p, [(Q0, U0), (X, U0), (X, S), (Q0, S)], G, soffit, "wall_white", "plate", 1.10, skip=(1, 2, 3), skirt="canvas_red", band="canvas_red")
    h.walls(p, [(-X, M + T), (-X, N), (Q0, N), (Q0, M + T)], G, C0, "canvas", "aguamarina", skirt="wood", band="wood")
    h.walls(p, [(Q1, U0 + T), (Q1, N), (X, N), (X, U0 + T)], G, C0, "wall_white", None, skip=(3,))
    quad(h[p], [(Q1, U0 + T, soffit), (Q1, top, soffit), (Q1, top, C0), (Q1, U0 + T, C0)], "wall_white", (1, 0, 0))
    quad(h[p], [(Q1, U0 + T, soffit - .30), (Q1, U0, soffit - .30), (Q1, U0, soffit), (Q1, U0 + T, soffit)], "wall_white", (1, 0, 0))
    quad(h[p], [(X, U0 + T, G), (X, U0, G), (X, U0, C0), (X, U0 + T, C0)], "wall_white", (-1, 0, 0))
    quad(h[p], [(Q0, U0, soffit), (Q0, ys, soffit), (Q0, ys, C0), (Q0, U0, C0)], "wall_white", (-1, 0, 0))
    quad(h[p], [(Q0, ys, soffit), (X, ys, soffit), (X, ys, C0), (Q0, ys, C0)], "wall_white", (0, -1, 0))
    h.ceiling(p, [(Q0, X, ys, U0)], soffit, "wall_white")
    h.floor(p, [(-X, Q0, S, M), (Q0, X, S, U0)], G, "checks", "plate", "zocalo_grey", size=.36)
    h.floor(p, [(-X, Q0, M + T, N)], G, "diamonds", "canvas", "aguamarina", "tile_a", size=.42)
    h.flight(p, (Q1, y0, G), (0, -1), (1, 0), 15, rise, ("tile_a", "plank", "wood"))
    quad(h[p], [(Q1, y0, G), (X, y0, G), (X, D, G), (Q1, D, G)], "stone", UP)
    rim(h[p], face_of((X, S), (-X, S)), (X + .30, X + 1.55, G, 2.38), "wood")

    # Workshop under a zinc roof, against the old back wall.
    z0_, z1_ = 2.98, 2.50
    h.walls(p, [(-X, D), (-X, E), (X, E), (X, D)], G, z1_, "wall_white", "plate", 1.30, skip=(3,), skirt="zocalo_grey", band="wall_blue")
    h.floor(p, [(-X, X, D, E)], G, "checks", "slab_c", "slab_a", size=.48)
    q = h[p]
    for s in (-1, 1):
        quad(q, [(s * X, D, z1_), (s * X, E, z1_), (s * X, D, z0_)], "wall_white", (-s, 0, 0))
        quad(q, [(s * W, D, 0), (s * W, end, 0), (s * W, end, z1_), (s * W, D, z0_ + .02)], "wall_green_dk", (s, 0, 0))
    quad(q, [(-W, end, 0), (W, end, 0), (W, end, z1_), (-W, end, z1_)], "wall_green_dk", (0, 1, 0))
    # The outer wall of the house, whitewashed where the workshop leans on it.
    strips = [(-X, to_kitchen[0]), (to_kitchen[1], to_stairs[0]), (to_stairs[1], X)]
    m = face_of((X, D + .066), (-X, D + .066))
    for a, b in strips:
        flat(q, m, [(X - b, G), (X - a, G), (X - a, 1.42), (X - b, 1.42)], "plate", .0)
        flat(q, m, [(X - b, 1.42), (X - a, 1.42), (X - a, 2.22), (X - b, 2.22)], "wall_white", .0)
    flat(q, m, [(0, 2.22), (2 * X, 2.22), (2 * X, z0_), (0, z0_)], "wall_white", .0)
    for a, b, *_ in (to_kitchen, to_stairs):
        for x, look in ((a, 1), (b, -1)):
            quad(q, [(x, D, G), (x, D + .066, G), (x, D + .066, 2.22), (x, D, 2.22)], "wood", (look, 0, 0))
        quad(q, [(a, D, 2.22), (b, D, 2.22), (b, D + .066, 2.22), (a, D + .066, 2.22)], "wood", -UP)
        quad(q, [(a, N, G), (b, N, G), (b, D + .07, G), (a, D + .07, G)], "stone_dk", UP)
        rim(q, m, (X - b, X - a, G, 2.22), "wood")
    zinc(h, -W - .10, W + .10, D + .02, end + .16, z0_ + .05, z1_ - .015, (z0_, z1_, X, E))

    # Upper floor.
    h.floor("floor_1", [(-X, Q1, S1, R), (Q1, X, S1, top)], L, "boards", "wood_lt", "plank_dk", "adobe_dk", size=.24)
    h.floor("floor_1", [(-X, Q0, R + T, N)], L, "boards", "plank_dk", "wood_lt", "adobe_dk", size=.24)
    h.ceiling("floor_1", [(-X, Q0, S, M)], C0, "wall_white", "wood")
    h.ceiling("floor_1", [(Q0, X, S, ys), (-X, Q0, M + T, N)], C0, "wall_white")
    stairwell(h, [(Q1, top), (Q1, N), (X, N), (X, top)], C0, L, "wall_white", skip=(3,))
    h.walls("floor_1", [(-X, S1), (-X, R), (Q1, R), (Q1, N), (X, N), (X, S1)], L, C1, "canvas", "wall_green", skirt="wood", band="zocalo_green")
    h.walls("floor_1", [(-X, R + T), (-X, N), (Q0, N), (Q0, R + T)], L, C1, "wall_white", "wall_terra", skirt="wood", band="zocalo_red")
    h.ceiling("roof", [(-X, X, S1, R), (-X, Q0, R + T, N)], C1, "wall_white", "wood", 1.05)
    h.ceiling("roof", [(Q1, X, R, N)], C1, "wall_white")
    h.rail("floor_1", [(Q1 - .04, top + .02, L), (Q1 - .04, R, L)], "wood", "wood_lt", posts=(1, 0))
    h.door("door_kitchen", "x", *to_shop, M + T, 1, "lo", 172)
    h.door("door_workshop", "x", *to_kitchen, D + .066, 1, "lo", 168, glass=(1,), rows=(1, 1.1))
    h.door("door_bedroom", "x", *to_bed, R + T, 1, "hi", 88)

    # The shop: warm bread behind the counter, a table for coffee by the window.
    h.put(p, "counter", shop_counter(1.90, .50, .95, ("canvas_red", "bus_red_lt", "bus_red_dk", "plank_lt")), north(-1.00, -.86, G))
    t = G + .952
    h.put(p, "vitrine", vitrine(1.02, .40, .36, rng, ("arepa", "arepa_dk", "flower_pink"), "wood", "plate"), at(-1.36, -1.11, t))
    h.put(p, "till", till(), at(-.36, -1.06, t, 180))
    h.put(p, "bread", bread_wall(rng, 1.74), north(-1.06, M, G))
    h.put(p, "menu", board_sign(("PAN FRESCO", "ALMOJÁBANA Y PANDEBONO"), 1.62, .36, .105, .66, "canvas_red", "canvas"), on(north, -1.03, M, G + 2.19), True)
    h.put(p, "table", round_table(.30, .74, "plate", "iron"), at(1.36, -1.94, G))
    h.put(p, "stool", stool("canvas_red", "bus_red_dk"), at(1.755, -2.05, G, 0))
    h.put(p, "stool", stool("canvas_red", "bus_red_dk"), at(.97, -1.86, G, 80))
    h.put(p, "cup", cup("plate"), at(1.24, -1.98, G + .742, 30))
    h.put(p, "roll", dish(.10, "plate", "arepa_dk"), at(1.46, -1.86, G + .742))
    h.put(p, "greca", greca(.48), at(-.70, -1.04, t))
    h.put(p, "calendar", calendar("canvas_red"), on(east, X, -1.42, 1.72), True)
    h.put(p, "crate", drink_crates(2, ("yellow", "canvas_red")), at(-X + .27, S + .20, G))
    h.put(p, "crate", drink_crates(1, ("wall_blue",)), at(-X + .27, S + .58, G))
    h.bulb(p, "tienda", -.55, -1.62, C0, 2.26, "canvas_red")

    # Kitchen of the family, between the shop and the oven.
    h.put(p, "counter", counter(1.18, .55, sink=-.10, top="tile_a", cloth=("aguamarina", "canvas")), west(-X, 1.08, G))
    h.put(p, "stove", stove(), west(-X, 1.97, G))
    splash(h[p], face_of((-X, M + T), (-X, N)), .04, N - M - T, G + .87, G + 1.10, "plate", "aguamarina")
    h.put(p, "pot", pot(.13, .13), at(-X + .17, 1.84, G + .882, 90))
    h.put(p, "jug", chocolate_jug(), at(-X + .40, 2.10, G + .882, 60))
    h.put(p, "shelf", shelf(1.10, .20), west(-X, 1.05, 1.66))
    q = Part()
    goods(q, -.48, .46, -.10, 0, rng, .14, (.10, .18), gap=.05)
    h.put(p, "jars", q, west(-X, 1.05, 1.66))
    h.put(p, "cup", cup("yellow"), at(-X + .32, .66, G + .862))
    h.put(p, "fridge", fridge("wall_blue", 1.46), north(-.72, N, G))
    h.put(p, "apron", apron("plate", "canvas_red"), on(east, Q0, 1.10, 1.70), True)
    h.put(p, "hat", pegs(False, "wool_lt"), on(east, Q0, 1.86, 1.80), True)
    h.bulb(p, "cocina", -.55, 1.25, C0, 2.20, "aguamarina")

    # Workshop.
    h.put(p, "oven", brick_oven(), north(-1.18, E, G))
    h.put(p, "flue", flue(z1_ - G - 1.75 + .10), at(-1.18, E - .30, G + 1.76))
    h.light("horno", -1.18, E - 1.24, 1.15)
    h.put(p, "table", kneading_table(1.30, .70), east(X, E - .67, G) @ Matrix.Translation((0, -.35, 0)))
    h.put(p, "trays", tray_rack(rng), at(.02, E - .32, G))
    h.put(p, "mixer", mixer(), at(.86, E - .42, G))
    h.put(p, "peel", peel(), at(-.34, E - .06, G) @ spin(-3, "X"))
    for x, y, turn, fill in ((-1.72, 2.84, 5, None), (-1.72, 3.18, -8, None), (-1.31, 3.02, 30, "plate")):
        h.put(p, "flour", sack("canvas", "wall_white_dk", fill, .52), at(x, y, G, turn))
    h.put(p, "tins", shelf(1.10, .24), east(X, E - .67, 1.60))
    q = Part()
    goods(q, -.48, .48, -.12, 0, rng, .18, (.12, .24), ("yellow", "steel", "canvas_red", "plate"), .05, .7)
    h.put(p, "tins", q, east(X, E - .67, 1.60))
    h.put(p, "flour sign", board_sign(("HORNO",), .62, .20, .10, 1, "tile_a", "canvas"), on(north, .45, E, 2.12), True)
    h.bulb(p, "taller", .10, 3.75, z0_ - (3.75 - D) * (z0_ - z1_) / (E - D) + .06, 2.22, "steel_dk")

    # Living room of a man who raced bicycles.
    p = "floor_1"
    h.put(p, "sofa", sofa(1.50, .74, "tile_a", "tile_d", ("canvas", "leaf")), west(-X, -1.66, L))
    h.put(p, "bicycle", bicycle(), on(north, -1.02, R, L + 1.44), True)
    h.put(p, "jersey", jersey(), on(west, -X, -1.90, L + 1.56), True)
    h.put(p, "trophies", trophies(rng), west(-X, -.86, L + 1.52))
    h.put(p, "rug", rug(1.3, .9, "zocalo_green", ("canvas", "wall_ochre"), 2), at(-.69, -1.42, L, 90))
    h.put(p, "television table", console(.70, .40, .50), south(.14, S1, L))
    h.put(p, "television", television(True, "wood_dk"), south(.14, S1 + .22, L + .52))
    h.put(p, "plant", geranium(.30, .16, "orange", rng), at(X - .24, S1 + .26, L))
    h.put(p, "photo", photo(.30, .36, [(0, .70, "yellow", "hair", "adobe")], "glass_lt", "wood_dk"), on(east, X, -1.86, L + 1.55), True)
    h.bulb(p, "sala", -.42, -1.15, C1, L + 1.96, "leaf")

    h.put(p, "bed", bed(1.34, 1.90, ("wood_lt", "wood"), ("wall_terra", "canvas", "zocalo_green", "canvas"), 2), west(-X, N - .70, L))
    h.put(p, "night table", night_table(), west(-X + .20, .68, L))
    h.put(p, "alarm clock", alarm(), at(-X + .20, .60, L + .585, 70))
    h.put(p, "night lamp", small_lamp("canvas", "leaf"), at(-X + .14, .78, L + .585))
    h.light("alcoba", -X + .14, .78, L + .82)
    h.put(p, "wardrobe", wardrobe(.90, .48, 1.92), north(Q0 - .455, N, L))
    h.put(p, "ruana", pegs(True, "wool_lt", False, ("wool_blue", "canvas", "wool_blue", "wool_lt", "wool_dk", "wool_blue")), on(south, -.95, R + T, L + 1.82), True)
    h.put(p, "wedding", photo(.38, .46, [(-.32, .78, "ink", "hair", "adobe"), (.34, .70, "plate", "hair", "arepa")], "rosado", "wall_ochre"), on(north, -1.00, N, L + 1.56), True)
    h.put(p, "rug", rug(.95, .55, "wool_red", ("canvas", "wool_dk"), 2), at(-.62, .56, L))
    h.bulb(p, "cama", -.45, 1.05, C1, L + 1.96, "tile_a")

    for name, place in {"mostrador": (-.05, -1.18, t + .002), "canastas": (-.46, -1.14, G + .436), "mesa": (1.46, -2.08, G + .744), "meson": (-X + .40, 1.36, G + .862), "nevera": (-.72, N - .28, G + 1.462),
                        "mesa_trabajo": (X - .22, E - 1.20, G + .862), "bandeja": (.02, E - .32, G + 1.225), "harina": (-1.36, 3.52, G + .004), "tv": (.42, S1 + .16, L + .522), "mesa_noche": (-X + .34, .78, L + .585)}.items():
        h.spot(name, *place)

    r_ = random.Random(41)
    h["after_mess_0"].add(fallen(stool("canvas_red", "bus_red_dk"), "X", 100, 30), at(.72, -2.02, G))
    q = Part()
    for i in range(7):
        loaf(q, r_.uniform(-.5, .5), r_.uniform(-.35, .35), 0, .12, .042, r_.choice(("arepa_dk", "adobe")), r_.uniform(0, 180))
    h["after_mess_0"].add(q, at(-.75, -1.82, G))
    h["after_mess_0"].add(papers(r_, 5, .7), at(.2, 1.3, G + .003))
    flat(h["after_mess_0"], Matrix.Translation((-.75, 3.62, G)), [(-.42, -.10), (-.15, -.36), (.25, -.30), (.46, .02), (.20, .30), (-.22, .26)], "plate", .003)
    h["after_mess_1"].add(fallen(chair("plank"), "X", 92, 40), at(.62, -.42, L))
    h["after_mess_1"].add(papers(r_, 5, .6), at(-.2, 1.2, L + .002))
    h["after_glass_0"].add(shards(r_, 9, .5), at(-.95, S + .30, G + .003))
    h["after_glass_1"].add(shards(r_, 8, .4), at(-.85, S1 + .45, L + .002))
    h["after_rubbish"].add(bag(9), at(-.90, 3.02, G))
    h.targets = {"tienda": (-.6, -1.75, G), "mesa": (.62, -1.5, G), "mostrador": (-.8, -.42, G), "cocina": (.1, 1.4, G), "taller": (.1, 3.5, G), "sala": (.3, -.9, L), "alcoba": (.0, .7, L)}
    return h


def zinc(h, x0, x1, y0, y1, z0, z1, inner):
    """Lean-to roof of corrugated sheets, seen from both sides, on three rafters."""
    p, n = h["roof"], 17
    under0, under1, X, E = inner
    slope = lambda y: z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        k = lambda j: .024 if j % 2 else 0
        for look, drop in ((UP, .035), (-UP, .0)):
            quad(p, [(a, y0, slope(y0) + k(i) + drop), (b, y0, slope(y0) + k(i + 1) + drop), (b, y1, slope(y1) + k(i + 1) + drop), (a, y1, slope(y1) + k(i) + drop)], "steel" if i % 2 else "steel_dk", look)
    for s, e in (((x0, y0), (x0, y1)), ((x1, y1), (x1, y0)), ((x0, y1), (x1, y1))):
        (ax, ay), (bx, by) = s, e
        quad(p, [(ax, ay, slope(ay)), (bx, by, slope(by)), (bx, by, slope(by) + .06), (ax, ay, slope(ay) + .06)], "steel_dk", V((ax + bx - x0 - x1, ay + by - 2 * y0 - .5, 0)) if ax == bx else (0, 1, 0))
    for x in (-X * .62, 0, X * .62):
        a, b = V((x, casa.D + .02, slope(casa.D + .02))), V((x, E + .02, slope(E + .02)))
        side, low = V((.045, 0, 0)), UP * .10
        p.loft([[q - side - low, q + side - low, q + side + UP * .004, q - side + UP * .004] for q in (a, b)], "wood")


def flue(tall):
    """Brick chimney over the oven, up to the roof and out of it."""
    p = Part()
    p.box((.46, .46, tall + .55), (0, 0, (tall + .55) / 2), "tile_b")
    p.box((.54, .54, .07), (0, 0, tall + .58), "tile_c")
    p.box((.30, .30, .02), (0, 0, tall + .625), "ink")
    for i, (u, v) in enumerate(((-.10, .12), (.09, .24), (-.05, .37), (.11, .48))):
        flat(p, frame((0, -.23, 0), (1, 0, 0), UP), [(u - .09, v - .04), (u + .09, v - .04), (u + .09, v + .04), (u - .09, v + .04)], ("tile_a", "clay")[i % 2], .003)
    return p


def till():
    """Old cash register."""
    p = Part()
    p.box((.36, .34, .10), (0, 0, .05), "zocalo_grey")
    p.box((.32, .28, .16), (0, .02, .18), "zocalo_grey", taper=(1, .62))
    p.box((.24, .05, .11), (0, .08, .30), "iron")
    m = frame((0, .054, .30), (1, 0, 0), UP)
    flat(p, m, [(-.10, -.035), (.10, -.035), (.10, .035), (-.10, .035)], "leaf", .001)
    m = frame((0, -.112, .165), (1, 0, 0), (0, .35, 1))
    for i in range(9):
        u, v = -.09 + .06 * (i % 3), -.05 + .05 * (i // 3)
        flat(p, m, [(u - .02, v - .016), (u + .02, v - .016), (u + .02, v + .016), (u - .02, v + .016)], "canvas_red" if i == 8 else "canvas", .010)
    p.box((.06, .02, .02), (0, -.178, .05), "chrome")
    return p


def alarm(color="canvas_red"):
    """Alarm clock of someone who gets up at three."""
    p = Part()
    p.lathe([(.055, -.02), (.055, .02)], 8, (0, 0, .062), color, axis="Y")
    m = frame((0, -.0205, .062), (1, 0, 0), UP)
    flat(p, m, round_points(0, 0, .044, 8), "plate", .001)
    flat(p, m, [(-.003, 0), (.003, 0), (.003, .036), (-.003, .036)], "ink", .002)
    flat(p, m, [(0, -.003), (.026, -.003), (.026, .003), (0, .003)], "ink", .002)
    for s in (-1, 1):
        p.box((.035, .02, .022), (s * .030, 0, .122), "chrome", turn=Matrix.Rotation(s * .5, 3, "Y"))
        p.box((.012, .012, .02), (s * .03, 0, .010), "chrome_dk")
    return p


# -- the students' house ------------------------------------------------------------------------
BOOKS = ("canvas_red", "wall_blue", "zocalo_green", "wall_ochre", "canvas", "wool", "aguamarina", "tile_b", "plate")


def books(p, x0, x1, y, z, rng, tall=(.17, .26), deep=.16):
    """Row of books along x, their backs towards -y; one of them leans."""
    x = x0
    while x < x1 - .02:
        w, h = rng.uniform(.028, .055), rng.uniform(*tall)
        if x + w > x1:
            break
        lean = Matrix.Rotation(-.22, 3, "Y") if x + w > x1 - .06 else None
        p.box((w - .003, deep, h), (x + w / 2 - (.030 if lean else 0) + (.022 if lean else 0), y, z + h / 2 - (.002 if lean else 0)), rng.choice(BOOKS), turn=lean)
        x += w


def pile(rng, n=5):
    """Books lying on each other."""
    p, z = Part(), 0
    for i in range(n):
        h = rng.uniform(.028, .05)
        p.box((rng.uniform(.15, .19), rng.uniform(.21, .26), h - .002), (rng.uniform(-.012, .012), 0, z + h / 2), BOOKS[(i * 4 + n) % len(BOOKS)], turn=Matrix.Rotation(rng.uniform(-.3, .3), 3, "Z"))
        z += h
    return p


def brick_shelf(rng, w=1.12, levels=3, d=.24, step=.34):
    """What every student builds: planks on loose bricks; back at y = 0."""
    p = Part()
    for i in range(levels):
        z = (step + .03) * i
        for x in (-w / 2 + .10, w / 2 - .10):
            for k in range(3):
                p.box((.10, d - .02, step / 3 - .006), (x + (.008 if k % 2 else -.004), -d / 2, z + step * (k + .5) / 3), ("tile_b", "clay", "tile_a")[(k + i) % 3])
        p.box((w, d, .03), (0, -d / 2, z + step + .015), ("plank", "plank_lt", "plank")[i % 3])
        if i:
            books(p, -w / 2 + .18, w / 2 - .20 - .16 * (i % 2), -d / 2, z, rng)
    return p


def pallet_bed(w=1.0, l=1.90, cover="wall_blue", band="canvas", pillow="plate"):
    """Mattress on two pallets; head at y = 0, it reaches towards -y."""
    p = Part()
    for i in range(6):
        y = -.08 - (l - .16) * i / 5
        p.box((w, .11, .022), (0, y, .129), ("plank", "plank_lt")[i % 2])
    for x in (-w / 2 + .05, 0, w / 2 - .05):
        p.box((.09, l, .118), (x, -l / 2, .059), "plank_dk")
    soft(p, (w - .02, l - .02, .17), (0, -l / 2, .225), "canvas", .02)
    y0, y1, x, z = -.52, -l - .002, w / 2 + .002, .318
    ring = lambda y: [(-x, y, .16), (-x, y, z - .02), (-x + .03, y, z), (x - .03, y, z), (x, y, z - .02), (x, y, .16)]
    cuts = [y0, y0 - .12, y0 - .24, y1 + .30, y1 + .18, y1]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        for (q, r), (s, t) in zip(zip(ring(a), ring(a)[1:]), zip(ring(b), ring(b)[1:])):
            quad(p, [q, r, t, s], band if i in (0, 3) else cover, V(q) + V(r) - V((0, a + b - .0, .30)) + V((0, a + b, 0)) - V((0, 2 * a, 0)))
    flat(p, frame((0, y1, 0), (1, 0, 0), UP), [(-x, .16), (x, .16), (x, z - .02), (x - .03, z), (-x + .03, z), (-x, z - .02)], cover, .0)
    soft(p, (w * .62, .34, .10), (0, -.24, .355), pillow, .03, turn=Matrix.Rotation(.10, 3, "Z"))
    return p


def poster(kind):
    """Taped to the wall, in (u, v, n), about half a metre wide."""
    p, m = Part(), Matrix()
    box = lambda x0, y0, x1, y1, color, n=.004: flat(p, m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color, n)
    disc = lambda x, y, r, color, n=.005, k=10: flat(p, m, round_points(x, y, r, k), color, n)
    if kind == "cine":                                       # a projector throws its light
        box(-.25, -.35, .25, .35, "zocalo_blue")
        flat(p, m, [(-.06, -.04), (.25, -.19), (.25, .13)], "yellow_lt", .005)
        box(-.20, -.12, -.05, .02, "canvas_red", .006)
        for x, r in ((-.17, .055), (-.07, .045)):
            disc(x, .06, r, "plate", .007, 8)
            disc(x, .06, r * .35, "zocalo_blue", .008, 6)
        text(p, "CINECLUB", .075, Matrix.Translation((0, .24, .006)), "canvas", 1.4, lift=.001)
        text(p, "JUEVES 6 PM", .040, Matrix.Translation((0, -.27, .006)), "yellow", 1.3, lift=.001)
    elif kind == "bones":                                    # anatomy sheet
        box(-.24, -.45, .24, .45, "zocalo_blue")
        for y in (-.455, .455):
            p.box((.52, .026, .020), (0, y, .012), "wood_dk")
        c = "canvas"
        disc(0, .33, .062, c, k=8)
        box(-.030, .235, .030, .285, c, .005)
        for x in (-.024, .024):
            disc(x, .335, .017, "zocalo_blue", .007, 6)
        box(-.012, -.05, .012, .235, c, .005)
        for i in range(5):
            w, y = (.085, .10, .10, .092, .075)[i], .195 - .042 * i
            box(-w, y - .009, w, y + .009, c, .006)
        flat(p, m, [(-.075, -.03), (.075, -.03), (.045, -.10), (-.045, -.10)], c, .006)
        for s in (-1, 1):
            for a, b in (((.10, .20), (.145, .04)), ((.145, .04), (.165, -.12)), ((.045, -.09), (.058, -.25)), ((.058, -.25), (.052, -.40))):
                (ax, ay), (bx, by) = a, b
                pts = [(s * ax - .010, ay), (s * ax + .010, ay), (s * bx + .009, by), (s * bx - .009, by)]
                flat(p, m, pts[::-1], c, .005)
        for y in (.15, -.02, -.20):
            box(.175, y - .004, .215, y + .004, "canvas_red", .005)
    elif kind == "paramo":                                   # frailejones under a wide sky
        box(-.27, -.36, .27, .36, "glass_lt")
        disc(.12, .20, .065, "yellow")
        flat(p, m, [(-.27, -.36), (.27, -.36), (.27, .02), (.12, .12), (-.03, .01), (-.15, .08), (-.27, -.02)], "zocalo_green", .005)
        flat(p, m, [(-.27, -.36), (.27, -.36), (.27, -.14), (.02, -.08), (-.27, -.18)], "leaf", .006)
        for x, y, k in ((-.12, -.24, 1.0), (.12, -.28, .8)):
            box(x - .020 * k, y, x + .020 * k, y + .20 * k, "wool_dk", .007)
            flat(p, m, star(x, y + .25 * k, .115 * k, 9, .42), "canvas", .008)
            disc(x, y + .25 * k, .03 * k, "yellow", .009, 6)
    elif kind == "map":                                      # the country, and a pin on Bogotá
        box(-.36, -.52, .36, .52, "glass_lt")
        land = [(.16, .46), (.07, .40), (-.02, .37), (-.10, .33), (-.17, .24), (-.22, .20), (-.19, .08), (-.24, -.04), (-.28, -.14), (-.16, -.20), (-.06, -.27), (.06, -.29), (.16, -.46), (.18, -.34), (.15, -.21), (.28, -.22), (.26, -.08), (.30, .06), (.18, .11), (.08, .15), (.05, .26), (.11, .38)]
        flat(p, m, land if area(land) > 0 else land[::-1], "leaf", .005)
        for pts in ([(-.21, -.15), (-.16, .02), (-.13, .22), (-.18, .04)], [(-.18, -.17), (-.09, .02), (-.05, .24), (-.12, .04)], [(-.15, -.19), (-.03, .00), (.06, .24), (-.06, .03)]):
            flat(p, m, pts if area(pts) > 0 else pts[::-1], "wall_ochre", .006)
        disc(-.045, .02, .020, "canvas_red", .008, 6)
    elif kind == "theatre":                                  # two masks
        box(-.23, -.32, .23, .32, "canvas_red")
        for x, y, s, c in ((-.07, .08, 1, "yellow"), (.07, -.06, -1, "canvas")):
            flat(p, m, [(x - .10, y + .10), (x - .085, y - .04), (x, y - .12), (x + .085, y - .04), (x + .10, y + .10)], c, .005 if s > 0 else .007)
            for u in (-.04, .04):
                disc(x + u, y + .035, .018, "ink", .008, 6)
            flat(p, m, [(x - .045, y - .035), (x, y - .035 - .035 * s), (x + .045, y - .035), (x, y - .035 - .012 * s)][::1 if s > 0 else -1], "ink", .008)
        text(p, "TEATRO", .070, Matrix.Translation((0, .235, .006)), "canvas", 1.4, lift=.001)
        text(p, "EN EL PATIO", .038, Matrix.Translation((0, -.255, .006)), "canvas", 1.3, lift=.001)
    return p


def parques():
    """Parqués, the board game of every Colombian table, with its tokens."""
    p = Part()
    p.box((.38, .38, .014), (0, 0, .007), "wood_dk")
    m = Matrix.Translation((0, 0, .0145))
    flat(p, m, [(-.18, -.18), (.18, -.18), (.18, .18), (-.18, .18)], "plate", .0)
    for (s, t), c in zip(((1, 1), (-1, 1), (-1, -1), (1, -1)), ("canvas_red", "yellow", "wall_blue", "cart_green")):
        flat(p, m, sorted_ccw([(s * .06, t * .06), (s * .175, t * .06), (s * .175, t * .175), (s * .06, t * .175)]), c, .001)
        flat(p, m, round_points(s * .118, t * .118, .035, 8), "plate", .002)
        flat(p, m, sorted_ccw([(0, 0), (s * .055, t * .055), (s * .055, -t * .055)] if s * t > 0 else [(0, 0), (s * .055, t * .055), (-s * .055, t * .055)]), c, .001)
        for k in range(2):
            x, y = s * (.118 - .03 * k), t * (.10 + .03 * k)
            p.lathe([(.011, 0), (.006, .014), (.008, .020), (0, .026)], 5, (x, y, .016), c, caps=(False, False))
    for k in range(3):
        a = .05 + .12 * k
        for s in (-1, 1):
            flat(p, m, sorted_ccw([(-.055, s * (.065 + .038 * k)), (.055, s * (.065 + .038 * k)), (.055, s * (.070 + .038 * k)), (-.055, s * (.070 + .038 * k))]), "zocalo_grey", .001)
    for x, y in ((.03, -.14), (-.02, .13)):
        p.box((.016, .016, .016), (x, y, .0235), "canvas")
    return p


def sorted_ccw(points):
    cx, cy = sum(q[0] for q in points) / len(points), sum(q[1] for q in points) / len(points)
    return sorted(points, key=lambda q: math.atan2(q[1] - cy, q[0] - cx))


def laptop(color="steel_dk"):
    p = Part()
    p.box((.34, .23, .018), (0, 0, .009), color)
    m = Matrix.Translation((0, .02, .0185))
    flat(p, m, [(-.145, -.055), (.145, -.055), (.145, .075), (-.145, .075)], "ink", .001)
    turn = Matrix.Rotation(math.radians(-14), 3, "X")
    p.box((.34, .012, .22), V((0, .115, .018)) + turn @ V((0, 0, .11)), color, turn=turn)
    s = Matrix.Translation(V((0, .115, .018))) @ turn.to_4x4() @ frame((0, -.0065, 0), (1, 0, 0), UP)
    flat(p, s, [(-.155, .02), (.155, .02), (.155, .208), (-.155, .208)], "glass_dk" if "glass_dk" in kit.NAMES else "ink", .001)
    flat(p, s, [(-.13, .15), (.02, .15), (.02, .165), (-.13, .165)], "glass_lt", .002)
    flat(p, s, [(-.13, .11), (.08, .11), (.08, .125), (-.13, .125)], "glass_lt", .002)
    return p


def computer():
    """Old family computer: monitor, keyboard and mouse, looking towards -y."""
    p = Part()
    p.box((.22, .20, .03), (0, .10, .015), "canvas")
    p.box((.12, .12, .05), (0, .10, .05), "wool_lt")
    p.box((.40, .10, .33), (0, .02, .235), "canvas")
    p.box((.36, .28, .29), (0, .21, .235), "canvas", taper=(1, 1))
    m = frame((0, -.031, .245), (1, 0, 0), UP)
    flat(p, m, [(-.165, -.12), (.165, -.12), (.165, .13), (-.165, .13)], "ink", .001)
    flat(p, m, [(-.13, -.10), (-.05, -.10), (.10, .115), (.02, .115)], "zocalo_blue", .002)
    p.box((.015, .006, .008), (.14, -.033, .082), "cart_green")
    p.box((.38, .14, .022), (0, -.17, .011), "canvas")
    flat(p, Matrix.Translation((0, -.17, .022)), [(-.175, -.055), (.175, -.055), (.175, .055), (-.175, .055)], "wool_lt", .001)
    p.box((.055, .09, .025), (.26, -.17, .0125), "canvas", taper=(.7, .8))
    return p


def cardboard_house():
    """Architecture homework: a model of a block with two towers."""
    p = Part()
    p.box((.52, .38, .02), (0, 0, .01), "card")
    flat(p, Matrix.Translation((0, 0, .02)), [(-.24, -.17), (-.10, -.17), (.02, .17), (-.24, .17)], "leaf", .001)
    for x, y, w, d, h, c in ((.12, .06, .14, .14, .30, "plate"), (.00, -.06, .10, .10, .19, "canvas"), (.17, -.10, .12, .08, .10, "plate")):
        p.box((w, d, h), (x, y, .02 + h / 2), c)
        for k in range(int(h / .055)):
            flat(p, frame((x, y - d / 2, .02), (1, 0, 0), UP), [(-w * .38, .022 + .052 * k), (w * .38, .022 + .052 * k), (w * .38, .045 + .052 * k), (-w * .38, .045 + .052 * k)], "wall_blue", .001)
    for x, y in ((-.18, .10), (-.16, -.09), (-.08, .12)):
        p.lathe([(.035, .03), (.028, .07), (0, .10)], 5, (x, y, .02), "zocalo_green", caps=(True, False))
    return p


def drafting_table(d=.52):
    """Tilted board with a plan, a T-square and a lamp on an arm; back at y = 0."""
    p = Part()
    for x in (-.38, .38):
        rod(p, [(x, -.05, 0), (x, -d + .10, .76)], .016, "steel_dk", 4)
        rod(p, [(x, -d + .03, 0), (x, -.12, .86)], .016, "steel_dk", 4)
    rod(p, [(-.38, -d / 2, .43), (.38, -d / 2, .43)], .012, "steel_dk", 4)
    m = Matrix.Translation((0, -d / 2, .86)) @ spin(18, "X") @ Matrix.Diagonal((1, d / .64, 1, 1))
    q = Part()
    q.box((1.02, .64, .028), (0, 0, 0), "plank_lt")
    q.box((1.02, .035, .03), (0, -.32, .010), "plank")
    s = Matrix.Translation((0, 0, .014))
    flat(q, s, [(-.36, -.24), (.30, -.24), (.30, .24), (-.36, .24)], "plate", .001)
    for pts in ([(-.28, -.16), (.10, -.16), (.10, -.15), (-.28, -.15)], [(-.28, -.16), (-.27, -.16), (-.27, .16), (-.28, .16)], [(.09, -.16), (.10, -.16), (.10, .16), (.09, .16)], [(-.28, .15), (.10, .15), (.10, .16), (-.28, .16)],
                [(-.10, -.15), (-.09, -.15), (-.09, .02), (-.10, .02)], [(-.27, .02), (-.02, .02), (-.02, .03), (-.27, .03)]):
        flat(q, s, pts, "zocalo_blue", .002)
    flat(q, s, [(.14, -.20), (.27, -.20), (.27, -.07)], "yellow", .004)
    q.box((.86, .035, .010), (-.05, -.205, .020), "wood_lt")
    p.add(q, m)
    rod(p, [(.44, -.08, .94), (.44, -.02, 1.20), (.24, -.26, 1.40)], .011, "canvas_red", 4)
    p.lathe([(.02, .06), (.075, -.04)], 8, (.21, -.29, 1.37), "canvas_red", caps=(True, False))
    p.lathe([(.055, -.030), (0, -.050)], 6, (.21, -.29, 1.37), "lamp", slot=GLOW, caps=(False, False))
    return p


def beanbag(color="orange", dark="tile_a"):
    p = Part()
    n = 9
    ring = lambda r, z, k=0: [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n) + k, z) for i in range(n)]
    p.loft([ring(.30, 0), ring(.40, .12), ring(.38, .26, .02), ring(.24, .44, .10), ring(.07, .54, .15)], color, caps=(False, True), colors=lambda i, j: dark if j % 3 == 0 else color)
    return p


def hammock(a, b, colors=("canvas_red", "yellow", "canvas_red", "canvas"), sag=.62, wide=.80):
    """Striped hammock between two walls, with its fringe."""
    p, n = Part(), 8
    a, b = V(a), V(b)
    along = (b - a).normalized()
    side = V((-along.y, along.x, 0))
    line = lambda t: a.lerp(b, t) - UP * (sag * 4 * t * (1 - t))
    rows = []
    for i in range(n + 1):
        k = math.sin(math.pi * (.06 + .88 * i / n)) ** .6
        rows.append([line(.16 + .68 * i / n) + side * wide * k * s + UP * (1.1 * k * s * s) for s in (-.5, -.25, 0, .25, .5)])
    for i in range(n):
        for j in range(4):
            q = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
            up = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
            up = up if up.z > 0 else -up
            quad(p, q, colors[j], up)
            quad(p, [v - up * .006 for v in q], colors[j], -up)
    for end, row in ((a, rows[0]), (b, rows[-1])):
        for j in (0, 2, 4):
            rod(p, [end, row[j]], .006, "canvas", 3)
        p.box((.05, .05, .05), end, "iron")
    for j, s in ((0, -1), (4, 1)):                           # fringe
        for i in range(1, n - 1):
            q0, q1 = rows[i][j], rows[i + 1][j]
            pts = [q0, q1, q0.lerp(q1, .5) - UP * .13 + side * s * .02]
            p.face(pts, "canvas")
            p.face(pts[::-1], "canvas")
    return p


def mural():
    """Hummingbird painted by the students on the yard wall, in (u, v, n), three metres wide."""
    p, m, layer = Part(), Matrix(), [0]

    def shape(points, color):
        layer[0] += 1
        flat(p, m, points if area(points) > 0 else points[::-1], color, .003 + .0012 * layer[0])
    disc = lambda x, y, r, color, n=10: shape(round_points(x, y, r, n), color)
    leaf = lambda x, y, dx, dy, k, color: shape([(x, y), (x + dx * .5 - dy * k, y + dy * .5 + dx * k), (x + dx, y + dy), (x + dx * .5 + dy * k, y + dy * .5 - dx * k)], color)
    shape([(-1.55, -.70), (1.55, -.70), (1.55, .42), (1.18, .64), (.30, .58), (-.45, .70), (-1.10, .56), (-1.55, .60)], "zocalo_blue")
    disc(.72, .12, .44, "orange", 12)
    disc(.72, .12, .33, "yellow", 12)
    for q in ((1.50, -.68, -.30, .72, .20, "cart_green"), (1.10, -.68, .02, .62, .22, "leaf"), (.66, -.68, .24, .46, .22, "aguamarina"), (-1.50, -.68, .30, .66, .20, "leaf"), (-1.10, -.68, -.10, .50, .22, "cart_green"), (-.62, -.68, -.20, .34, .24, "aguamarina"), (.10, -.68, .16, .30, .26, "leaf")):
        leaf(*q)
    for k in range(5):                                       # flower
        a = math.tau * k / 5 + .2
        leaf(.98, .06, .30 * math.cos(a), .30 * math.sin(a), .30, "flower_pink" if k % 2 else "flower_red")
    disc(.98, .06, .075, "yellow", 8)
    shape([(-.06, .22), (-.16, .60), (.08, .66), (.06, .30)], "wall_blue")
    for tip in ((-.98, -.40), (-.86, -.52), (-.72, -.58)):   # tail
        leaf(-.36, -.10, tip[0] + .36, tip[1] + .10, .10, "lila" if tip[0] == -.86 else "wall_blue")
    shape([(.08, .36), (-.08, .34), (-.34, .10), (-.50, -.18), (-.30, -.17), (-.04, -.06), (.12, .10)], "aguamarina")
    shape([(.16, .16), (.06, .20), (-.10, .02), (-.04, -.06), (.12, .08)], "flower_red")
    disc(.09, .25, .125, "cart_green", 9)
    shape([(.18, .29), (.18, .22), (.80, .10)], "ink")
    disc(.12, .28, .034, "plate", 8)
    disc(.125, .28, .018, "ink", 6)
    shape([(-.10, .24), (-.40, .16), (-.92, .52), (-.62, .60), (-.24, .44)], "leaf")
    shape([(-.12, .24), (-.36, .18), (-.70, .42), (-.30, .36)], "yellow_lt")
    return p


def football():
    p = Part()
    p.lathe([(0, -.11), (.075, -.08), (.108, -.02), (.108, .03), (.07, .085), (0, .11)], 8, (0, 0, .11), "plate", colors=["plate", "ink", "plate", "ink", "plate"], caps=(False, False))
    return p


def backpack(color="cart_green", dark="zocalo_green"):
    """Hung by its strap, in (u, v, n)."""
    p = Part()
    m = Matrix.Rotation(math.pi / 2, 3, "X")
    p.box((.30, .40, .15), (0, -.24, .085), color)
    p.box((.24, .20, .05), (0, -.32, .185), dark)
    p.box((.28, .02, .012), (0, -.12, .164), "canvas")
    rod(p, [(-.08, -.05, .06), (-.03, .03, .03), (.03, .03, .03), (.08, -.05, .06)], .010, dark, 4)
    p.box((.03, .03, .05), (0, .025, .025), "iron")
    return p


def pennants(a, b, n=9, colors=("canvas_red", "yellow", "wall_blue", "cart_green", "orange"), sag=.12):
    """Paper flags left over from a party."""
    p = Part()
    a, b = V(a), V(b)
    q = lambda t: a.lerp(b, t) - UP * (sag * 4 * t * (1 - t))
    rod(p, [q(i / 6) for i in range(7)], .004, "canvas", 3)
    for i in range(n):
        u, v = q((i + .15) / n), q((i + .85) / n)
        tip = u.lerp(v, .5) - UP * .15
        p.face([u, v, tip], colors[i % len(colors)])
        p.face([v, u, tip], colors[i % len(colors)])
    return p


def chores():
    """Blackboard with the turns for cleaning, in (u, v, n)."""
    p, m = Part(), Matrix()
    p.box((.66, .56, .022), (0, 0, .011), "wood_lt")
    flat(p, m, [(-.30, -.25), (.30, -.25), (.30, .25), (-.30, .25)], "zocalo_green", .023)
    text(p, "TURNOS", .062, Matrix.Translation((0, .165, .024)), "yellow", 1.4, lift=.001)
    for i, words in enumerate(("ANA LOZA", "LEO PISO", "PACHO PAN")):
        text(p, words, .042, Matrix.Translation((0, .055 - .095 * i, .024)), "plate", 1.3, lift=.001)
    p.box((.30, .03, .035), (0, -.275, .035), "wood_lt")
    p.box((.05, .012, .012), (.05, -.275, .058), "plate")
    return p


def casa_ocre():
    h = House("casa_ocre_abierta", {})
    rng = h.rng
    W, F, D, L, X, N = casa.W, casa.F, casa.D, casa.FLOOR, casa.W - SIDE, casa.D - BACK
    S, S1, C0, C1 = F + casa.THICK, F + THIN, L - SLAB, casa.TOP - .05
    rise, ly = (L - G) / 16, N - STAIR
    Q1 = X - STAIR                                          # stairs along the right wall, then along the back
    Q0, bx, ya, zl = Q1 - T, Q1 - 7 * RUN, ly - 7 * RUN, G + 8 * rise
    M, M1, P0, P1, R = .30, .40, .10, .20, .05               # common room | kitchen; bedrooms | landing; between bedrooms
    end = D + 2.30
    arch, yard_door = (-.50, .56, G, 2.30), (-1.58, -.62, G, 2.22)
    to_a, to_b = (-1.07, -.14, L, L + 2.12), (.14, 1.07, L, L + 2.12)
    recess = (-.43, .29)
    green = ("green_wood_dk", "green_wood", "green_wood_lt")
    h.turns = {"door_balcony_1_l": 130, "door_balcony_2_l": 148, "door_balcony_2_r": 120}    # beside the beds they close what would be a trap
    c = facade(h, [yard_door])
    for a0, a1, z0, z1 in ((-2.08, -1.22, 1.0, 2.2), (1.10, 1.95, 1.02, 2.2)):
        window_inside(h, (a0, a1, z0, z1), F + (.14 if a0 < 0 else .19), S, c, "floor_0", ("orange", "canvas") if a0 < 0 else ("canvas", "orange"))
    h.gap("x", *arch, (M, M1), lining="green_wood")
    h.gap("x", *yard_door, (N, D), casing=(1, 0), sill="stone_dk", lining="green_wood")
    h.gap("x", *to_a, (P0, P1), "floor_1", lining="green_wood")
    h.gap("x", *to_b, (P0, P1), "floor_1", lining="green_wood")
    h.gap("x", *recess, G, G + 1.74, (ly - T, ly), lining=None)

    p = "floor_0"
    h.walls(p, [(-X, S), (-X, M), (Q1, M), (Q1, ly), (bx, ly), (bx, N), (X, N), (X, S)], G, C0, "wall_white", "orange", 1.05, skirt="green_wood", band="green_wood")
    h.walls(p, [(-X, M1), (-X, N), (bx - T, N), (bx - T, ly - T), (Q0, ly - T), (Q0, M1)], G, C0, "wall_white", "lime" if "lime" in kit.NAMES else "leaf", 1.05, skirt="green_wood_dk", band="green_wood_dk")
    h.floor(p, [(-X, X, S, M)], G, "boards", "plank", "wood_lt", "adobe", size=.24)
    h.floor(p, [(-X, Q0, M1, ly - T), (-X, bx - T, ly - T, N)], G, "checks", "canvas", "tile_b", size=.32)
    h.flight(p, (Q1, ya, G), (0, 1), (1, 0), 8, rise, ("yellow", "plank", "green_wood"), sides=(("wall_white", 3), 0))
    h.flight(p, (Q1, ly, zl), (-1, 0), (0, 1), 8, rise, ("yellow", "plank", "green_wood"))
    quad(h[p], [(Q1, ly + .029, zl), (X, ly + .029, zl), (X, N, zl), (Q1, N, zl)], "plank", UP)
    slope = lambda y: G + rise * ((y - ya) / RUN + .55)
    h.rail(p, [(Q1 - .014, ya + .05, slope(ya + .05)), (Q1 - .014, M - .015, slope(M - .015))], "green_wood", "green_wood_lt", height=.90, posts=(1, 0), drop=.15)
    # Hollow under the stairs for the refrigerator.
    q, (a, b), z, back = h[p], recess, G + 1.74, ly + .54
    quad(q, [(a, back, G), (b, back, G), (b, back, z), (a, back, z)], "wall_white", (0, -1, 0))
    for x, look in ((a, 1), (b, -1)):
        quad(q, [(x, ly - T, G), (x, back, G), (x, back, z), (x, ly - T, z)], "wall_white", (look, 0, 0))
    quad(q, [(a, ly - T, z), (b, ly - T, z), (b, back, z), (a, back, z)], "wall_white", -UP)
    quad(q, [(a, ly - T, G - .003), (b, ly - T, G - .003), (b, back, G - .003), (a, back, G - .003)], "tile_b", UP)

    h.floor("floor_1", [(-X, -R, S1, P0), (R, X, S1, P0)], L, "boards", "wood_lt", "plank_dk", "adobe", size=.25)
    h.floor("floor_1", [(-X, Q1, P1, ly), (-X, bx, ly, N)], L, "boards", "plank_dk", "wood_lt", "adobe", size=.25)
    h.ceiling("floor_1", [(-X, Q1, S, M)], C0, "wall_white", "green_wood")
    h.ceiling("floor_1", [(Q1, X, S, P1), (-X, Q0, M1, ly - T), (-X, bx - T, ly - T, N)], C0, "wall_white")
    stairwell(h, [(bx, ly), (bx, N), (X, N), (X, P1), (Q1, P1), (Q1, ly)], C0, L, "wall_white")
    trims = dict(skirt="green_wood", band="green_wood")
    h.walls("floor_1", [(-X, S1), (-X, P0), (-R, P0), (-R, S1)], L, C1, "wall_white", "wall_blue", 1.05, **trims)
    h.walls("floor_1", [(R, S1), (R, P0), (X, P0), (X, S1)], L, C1, "wall_white", "yellow", 1.05, **trims)
    h.walls("floor_1", [(-X, P1), (-X, N), (X, N), (X, P1)], L, C1, "wall_white", "aguamarina", 1.05, **trims)
    h.ceiling("roof", [(-X, -R, S1, P0), (R, X, S1, P0)], C1, "wall_white", "green_wood", 1.05)
    h.ceiling("roof", [(-X, X, P1, N)], C1, "wall_white", "green_wood", 1.3)
    h.rail("floor_1", [(bx + .02, ly - .04, L), (Q1 - .04, ly - .04, L), (Q1 - .04, P1, L)], "green_wood", "green_wood_lt", posts=(1, 0))
    for _, a0, a1, z0, z1 in casas.LAYOUTS["casa_ocre"]["openings"][3:]:
        rim(h["floor_1"], face_of((X, S1), (-X, S1)), (X - a1, X - a0, z0, z1), "green_wood")
    rim(h[p], face_of((X, S), (-X, S)), (X - .60, X + .60, G, 2.45), "green_wood")
    h.door("door_patio", "x", *yard_door, N, -1, "hi", 88, green, glass=(1,), rows=(1, 1.1))
    h.door("door_bedroom_1", "x", *to_a, P0, -1, "hi", 88, green)
    h.door("door_bedroom_2", "x", *to_b, P0, -1, "lo", 88, green)

    # Common room: a borrowed sofa, a game half played and books on bricks.
    h.put(p, "sofa", sofa(1.50, .76, "zocalo_green", "leaf_dk", ("orange", "canvas")), west(-X, M - .25 - .75, G))
    h.put(p, "crates", empty_crate("yellow", .40, .44, .36), at(-1.12, -.80, G))
    h.put(p, "crates", empty_crate("yellow", .40, .44, .36), at(-1.12, -.35, G))
    h.put(p, "game", parques(), at(-1.12, -.70, G + .361, 8))
    h.put(p, "cup", cup("canvas_red"), at(-1.18, -.28, G + .361, 40))
    h.put(p, "shelf", brick_shelf(rng, 1.24), north(-1.34, M, G))
    h.put(p, "radio", radio("orange"), at(-1.60, M - .13, G + 1.112))
    h.put(p, "plant", tin_plant(rng, .16), at(-.95, M - .12, G + 1.112))
    h.put(p, "poster", poster("cine"), on(west, -X, -1.38, 1.76), True)
    h.put(p, "poster", poster("theatre"), on(west, -X, -.72, 1.76), True)
    h.put(p, "desk", table(.88, .52, .74, "plank_lt", "steel_dk"), south(X - .45, S + .02, G) @ Matrix.Translation((0, -.26, 0)))
    h.put(p, "laptop", laptop(), at(1.72, S + .26, G + .741, 180))
    h.put(p, "books", pile(rng, 5), at(2.08, S + .24, G + .741, 20))
    h.put(p, "stool", stool("wall_blue"), at(1.80, S + .64, G, 12))
    h.put(p, "map", poster("map"), on(east, X, -.76, 1.86), True)
    h.put(p, "backpack", backpack(), on(east, X, -1.34, 1.62), True)
    h.put(p, "football", football(), at(2.06, S + .22, G))
    h.put(p, "flags", pennants((-X + .01, S + .25, C0 - .16), (X - .01, -.95, C0 - .16), 14), wall=True)
    h.bulb(p, "sala", -.20, -.95, C0, 2.28, "orange")

    # Kitchen with whatever each of them brought from home.
    h.put(p, "counter", counter(1.10, .55, sink=.12, top="tile_c", cloth=("yellow", "canvas")), west(-X, 1.00, G))
    h.put(p, "stove", stove(), west(-X, 1.86, G))
    splash(h[p], face_of((-X, M1), (-X, N)), .04, N - M1, G + .87, G + 1.10, "plate", "orange")
    h.put(p, "pot", pot(.14, .15, "canvas_red", "steel"), at(-X + .18, 1.73, G + .882, 90))
    h.put(p, "greca", greca(.30), at(-X + .40, 1.99, G + .882, 60))
    for i, (y, z) in enumerate(((.62, .10), (.94, .13))):
        h.put(p, "pan", pan(z), on(west, -X, y, 1.86), True)
    h.put(p, "shelf", shelf(.70, .20, ("green_wood_lt", "green_wood")), west(-X, 1.45, 1.66))
    q = Part()
    goods(q, -.30, .30, -.10, 0, rng, .14, (.10, .20), gap=.04)
    h.put(p, "jars", q, west(-X, 1.45, 1.66))
    for i, col in enumerate(("wall_blue", "yellow", "canvas_red")):
        h.put(p, "cup", cup(col), at(-X + .16 + .12 * i, .54 + .02 * i, G + .862, 50 * i))
    h.put(p, "fridge", fridge("orange", 1.44, .58, .54), north((a + b) / 2, back - .02, G))
    h.put(p, "chores", chores(), on(north, .84, ly - T, 1.62), True)
    h.put(p, "table", round_table(.30, .72, "yellow", "steel_dk"), at(.86, .74, G))
    h.put(p, "stool", stool("canvas_red", "bus_red_dk"), at(1.02, 1.17, G, 10))
    h.put(p, "dish", dish(.12, "wall_blue", "arepa"), at(.90, .66, G + .722))
    h.put(p, "jug", chocolate_jug(), at(.74, .86, G + .722, 30))
    h.bulb(p, "cocina", -.62, .88, C0, 2.24, "yellow")

    # Landing: the shared computer.
    p = "floor_1"
    h.put(p, "desk", table(1.16, .52, .74, "plank_lt", "green_wood_dk"), west(-X, 1.32, L) @ Matrix.Translation((0, -.27, 0)))
    h.put(p, "computer", computer(), west(-X, 1.32, L + .741) @ Matrix.Translation((0, -.37, 0)))
    h.put(p, "books", pile(rng, 4), at(-X + .24, .90, L + .741, 80))
    h.put(p, "chair", chair("canvas_red", "steel_dk"), at(-1.42, 1.34, L, -90 + 12))
    h.put(p, "shelf", shelf(1.10, .20, ("green_wood_lt", "green_wood")), west(-X, 1.32, L + 1.48))
    q = Part()
    books(q, -.50, .22, -.10, 0, rng)
    h.put(p, "books", q, west(-X, 1.32, L + 1.48))
    h.put(p, "poster", poster("paramo"), on(north, -1.40, N, L + 1.52), True)
    h.put(p, "plant", geranium(.30, .16, "yellow", rng), at(-X + .22, N - .24, L))
    h.bulb(p, "estudio", -1.05, 1.00, C1, L + 2.06, "aguamarina")

    # Ana studies medicine and sleeps on pallets.
    h.put(p, "bed", pallet_bed(1.0, 1.88, "zocalo_blue", "canvas"), north(-1.72, P0, L))
    h.put(p, "poster", poster("bones"), on(west, -X, -1.02, L + 1.62), True)
    h.put(p, "books", pile(rng, 7), at(-.22, -1.72, L, 8))
    h.put(p, "shelf", brick_shelf(rng, .82, 2), east(-R, -1.18, L))
    h.put(p, "night lamp", small_lamp("orange", "green_wood"), at(-R - .13, -1.34, L + .742))
    h.light("alcoba_1", -R - .13, -1.34, L + .98)
    h.put(p, "photo", photo(.26, .32, [(-.28, .76, "canvas_red", "hair", "adobe"), (.30, .68, "yellow", "hair", "adobe")], "glass_lt", "green_wood"), on(north, -1.72, P0, L + 1.50), True)
    h.bulb(p, "ana", -1.02, -1.10, C1, L + 2.06, "wall_blue")

    # Leo studies architecture: his board, his model, his rolls of plans.
    h.put(p, "bed", bed(.86, 1.86, ("steel_dk", "ink"), ("cart_green", "canvas", "cart_green", "yellow_lt", "cart_green"), 1), north(X - .45, P0, L))
    h.put(p, "drafting table", drafting_table(), west(R, -1.34, L))
    h.put(p, "books", pile(rng, 6), at(R + .15, -2.02, L, 5))
    h.put(p, "shelf", shelf(.62, .40, ("green_wood_lt", "green_wood")), east(X, -.95, L + 1.42))
    h.put(p, "model", cardboard_house(), east(X, -.95, L + 1.42) @ Matrix.Translation((0, -.20, 0)))
    h.put(p, "plans", rolls(rng, 5, ("plate", "canvas", "paper", "wall_blue")), at(-X + .20, .44, L))
    h.bulb(p, "leo", 1.02, -1.10, C1, L + 2.06, "yellow")

    # Patio with the hammock.
    p = "patio"
    patio(h, -W, W, D, end, "wall_ochre", "zocalo_green", paving=("slab_b", "slab_a"), size=.60)
    a, b, e = -W + .16, W - .16, end - .16
    h.put(p, "mural", mural(), on(north, .66, e, 1.40), True)
    h.put(p, "hammock", hammock((a + .42, D + .025, 1.70), (a + .42, e - .025, 1.70), sag=.46, wide=.72), wall=True)
    h.put(p, "laundry sink", laundry_sink(1.05, .60), at(b - .31, D + .74, YARD, -90))
    h.put(p, "washing", washing((a, D + .42, 2.08), (b, D + .20, 2.08), [(.52, "shirt", "canvas_red"), (.66, "trousers", "wall_blue"), (.78, "socks", "yellow"), (.90, "shirt", "canvas")]), wall=True)
    h.put(p, "bottles", drink_crates(2, ("canvas_red", "yellow")), at(.42, D + .28, YARD))
    h.put(p, "geranium", geranium(.28, .16, "flower_red", rng), at(-.24, D + .26, YARD))
    h.put(p, "herbs", tin_plant(rng, .20, "wall_blue"), at(.88, D + .20, YARD))
    h.put(p, "patio lamp", wall_lamp(), on(south, -.30, D, 2.32), True)
    h.light("patio", -.30, D + .30, 2.25)

    for name, place in {"juego": (-1.02, -.42, G + .363), "repisa": (-1.26, M - .12, G + 1.114), "escritorio": (1.45, S + .36, G + .742), "meson": (-X + .36, .78, G + .862), "nevera": (-.07, back - .28, G + 1.442),
                        "mesa_cocina": (1.02, .88, G + .722), "computador": (-X + .20, 1.78, L + .742), "libros": (-X + .10, 1.76, L + 1.482), "ladrillos": (-R - .13, -.98, L + .742), "tablero": (R + .12, -1.02, L + .001)}.items():
        h.spot(name, *place)

    r_ = random.Random(53)
    h["after_mess_0"].add(fallen(stool("wall_blue"), "X", 98, 40), at(.95, -1.10, G))
    h["after_mess_0"].add(papers(r_, 7, .8), at(.1, -1.0, G + .003))
    for i in range(3):
        h["after_mess_0"].add(pile(r_, 1), at(-.62 + .30 * i, -.30 - .12 * i, G, 40 * i))
    h["after_mess_1"].add(fallen(chair("canvas_red", "steel_dk"), "X", 92, -90), at(-1.12, .78, L))
    h["after_mess_1"].add(papers(r_, 6, .7), at(.35, .75, L + .002))
    h["after_glass_0"].add(shards(r_, 9, .5), at(-1.4, S + .28, G + .003))
    h["after_glass_1"].add(shards(r_, 8, .5), at(1.2, S1 + .40, L + .002))
    h["after_rubbish"].add(bag(11), at(-.62, e - .32, YARD))
    h["after_rubbish"].add(bag(12), at(-.08, e - .28, YARD))
    h.targets = {"sala": (0, -1.2, G), "escalera": (1.75, -.75, G), "cocina": (.0, .85, G), "patio": (.3, D + 1.15, YARD), "estudio": (-.95, 1.9, L), "alcoba_1": (-.75, -1.2, L), "alcoba_2": (.95, -1.2, L), "balcon": (-1.27, F - .10, L), "balcon_2": (1.27, F - .10, L)}
    return h


# -- the musician's house ------------------------------------------------------------------------
GUITAR = ((0, -.24), (.11, -.225), (.170, -.14), (.150, -.05), (.105, .02), (.130, .10), (.095, .185), (.03, .20))
TIPLE = ((0, -.20), (.10, -.19), (.150, -.11), (.120, -.03), (.080, .02), (.112, .09), (.075, .155), (.03, .165))
BANDOLA = ((0, -.19), (.10, -.165), (.165, -.08), (.165, .02), (.115, .10), (.05, .155), (.03, .20))
BASS = ((0, -.50), (.22, -.48), (.33, -.33), (.31, -.16), (.19, -.03), (.20, .08), (.27, .16), (.24, .30), (.10, .42), (.05, .50))


def strung(shape, neck, color="plank_lt", side="wood", deep=.075, hole=.042, pegs_=3, wide=.024):
    """Plucked instrument from half its outline, in (u, v, n); its back is at n = 0."""
    p, m = Part(), Matrix()
    ring = [(x, y) for x, y in shape] + [(-x, y) for x, y in shape[::-1] if x]
    p.loft([[(x, y, n) for x, y in ring] for n in (0, deep)], side, caps=(False, False))
    flat(p, m, ring, color, deep)
    low, top = shape[0][1], shape[-1][1]
    if hole:
        flat(p, m, round_points(0, top * .28, hole * 1.35, 8), side, deep + .001)
        flat(p, m, round_points(0, top * .28, hole, 8), "ink", deep + .002)
    flat(p, m, [(-.055, low * .56 - .010), (.055, low * .56 - .010), (.055, low * .56 + .010), (-.055, low * .56 + .010)], "wood_dk", deep + .003)
    p.box((wide * 2, neck, .020), (0, top + neck / 2 - .03, deep + .002), "wood_dk")
    p.box((wide * 3.0, .13 if pegs_ < 5 else .17, .018), (0, top + neck + .03, deep - .004), side)
    for s in (-1, 1):
        flat(p, m, [(s * wide * 2.1 - .012, top + neck - .02), (s * wide * 2.1 + .012, top + neck - .02), (s * wide * 2.1 + .012, top + neck + .08), (s * wide * 2.1 - .012, top + neck + .08)], "chrome", deep + .001)
    flat(p, m, [(-.007, low * .56), (.007, low * .56), (.007, top + neck - .03), (-.007, top + neck - .03)], "plate", deep + .0135)
    return p


def upright_piano(w=1.40, d=.56, h=1.20, color="wood_dk", light="wood"):
    """Old upright piano with a score open on it; back at y = 0."""
    p = Part()
    p.box((w, .30, h - .04), (0, -.15, (h - .04) / 2), color)
    p.box((w + .05, .35, .04), (0, -.17, h - .02), light)
    p.box((w, .28, .09), (0, -.42, .645), color)
    for x in (-w / 2 + .04, w / 2 - .04):
        p.box((.08, .24, .60), (x, -.41, .30), color)
        p.box((.08, .24, .10), (x, -.41, .74), light)
    m = Matrix.Translation((0, 0, .690))
    a = w / 2 - .09
    flat(p, m, [(-a, -.545), (a, -.545), (a, -.32), (-a, -.32)], "plate", .003)
    n = 28
    for i in range(n):
        if i % 7 in (2, 6):
            continue
        x = -a + 2 * a * (i + 1) / n
        flat(p, m, [(x - .012, -.45), (x + .012, -.45), (x + .012, -.32), (x - .012, -.32)], "ink", .008)
    f = frame((0, -.30, 0), (1, 0, 0), UP)
    for x in (-w / 4, w / 4):
        flat(p, f, [(x - w / 5, .12), (x + w / 5, .12), (x + w / 5, .54), (x - w / 5, .54)], light, .002)
    flat(p, f, [(-w / 2 + .10, .80), (w / 2 - .10, .80), (w / 2 - .10, 1.10), (-w / 2 + .10, 1.10)], light, .002)
    p.box((.52, .05, .02), (0, -.325, .84), light)
    p.add(score(2), Matrix.Translation((0, -.330, .97)) @ spin(-10, "X") @ frame((0, 0, 0), (1, 0, 0), UP))
    for x in (-.07, .07):
        p.box((.05, .10, .02), (x, -.34, .05), "yellow")
    return p


def score(pages=1, k=1.0):
    """Sheet music in (u, v, n), centred."""
    p, m = Part(), Matrix()
    for s in ((0,) if pages == 1 else (-1, 1)):
        c, w, h = s * .108 * k, .10 * k, .135 * k
        flat(p, m, [(c - w, -h), (c + w, -h), (c + w, h), (c - w, h)], "paper", .002)
        for i in range(4):
            v = h * (.62 - .42 * i)
            flat(p, m, [(c - w * .8, v - .010), (c + w * .8, v - .010), (c + w * .8, v + .010), (c - w * .8, v + .010)], "zocalo_grey", .003)
    return p


def music_stand():
    p = Part()
    for i in range(3):
        a = math.tau * i / 3 + .5
        rod(p, [(.20 * math.cos(a), .20 * math.sin(a), .008), (0, 0, .30)], .009, "ink", 3)
    rod(p, [(0, 0, .26), (0, 0, 1.06)], .011, "ink", 4)
    m = Matrix.Translation((0, -.02, 1.14)) @ spin(-22, "X") @ frame((0, 0, 0), (1, 0, 0), UP)
    for look in (Matrix(), flip(Matrix())):
        flat(p, m @ look, [(-.24, -.15), (.24, -.15), (.24, .15), (-.24, .15)], "ink", .0)
    p.box((.48, .05, .012), m @ V((0, -.15, .02)), "ink")
    p.add(score(2), m @ Matrix.Translation((0, -.004, .002)))
    return p


def record_player():
    """Wooden player with its lid up and a record on it, looking towards -y."""
    p = Part()
    p.box((.46, .36, .13), (0, 0, .065), "wood")
    m = Matrix.Translation((0, 0, .130))
    flat(p, m, [(-.21, -.16), (.21, -.16), (.21, .16), (-.21, .16)], "canvas", .001)
    for r, c, n in ((.142, "ink", 12), (.050, "canvas_red", 8)):
        flat(p, m, round_points(-.045, .0, r, n), c, .006 if c == "ink" else .008)
    rod(p, [(.16, .11, .14), (.16, .11, .165), (.07, -.05, .15)], .007, "chrome", 3)
    p.box((.05, .05, .02), (.16, .11, .14), "zocalo_grey")
    for x in (.12, .17):
        p.box((.022, .022, .02), (x, -.13, .14), "wood_dk")
    turn = Matrix.Rotation(math.radians(-18), 3, "X")
    p.box((.46, .025, .36), V((0, .18, .13)) + turn @ V((0, 0, .18)), "wood", turn=turn)
    return p


SLEEVES = ("canvas_red", "wall_blue", "yellow", "ink", "canvas", "cart_green", "orange", "flower_pink", "zocalo_blue", "plate")


def records(p, x0, x1, y, z, rng, size=.31):
    """Records standing side by side, their edges towards -y."""
    x = x0
    while x < x1:
        w = min(rng.uniform(.035, .09), x1 - x)
        c, k = rng.choice(SLEEVES), rng.uniform(-.012, .012)
        f = frame((x + w / 2, y - size / 2 + k, z), (1, 0, 0), UP)
        flat(p, f, [(-w / 2, 0), (w / 2 - .003, 0), (w / 2 - .003, size), (-w / 2, size)], c, 0)
        quad(p, [(x, y - size / 2 + k, z + size), (x + w - .003, y - size / 2 + k, z + size), (x + w - .003, y + size / 2, z + size), (x, y + size / 2, z + size)], c, UP)
        x += w


def record_cabinet(rng, w=1.30, d=.40, wood=("wood", "wood_lt", "wood_dk")):
    """Low open cabinet full of records; back at y = 0, top at .56."""
    p, h = Part(), .56
    for x in (-w / 2 + .02, 0, w / 2 - .02):
        p.box((.04, d, h - .04), (x, -d / 2, (h - .04) / 2), wood[0])
    p.box((w + .02, d + .02, .04), (0, -d / 2, h - .02), wood[1])
    p.box((w - .04, d - .02, .04), (0, -d / 2 + .01, .10), wood[0])
    quad(p, [(-w / 2, -.02, .10), (w / 2, -.02, .10), (w / 2, -.02, h - .04), (-w / 2, -.02, h - .04)], wood[2], -V((0, 1, 0)))
    records(p, -w / 2 + .05, -.03, -d / 2, .121, rng)
    records(p, .03, w / 2 - .20, -d / 2, .121, rng)
    return p


def speaker(h=.62, w=.30, d=.26):
    p = Part()
    p.box((w, d, h), (0, 0, h / 2), "wood_dk")
    m = frame((0, -d / 2, 0), (1, 0, 0), UP)
    flat(p, m, [(-w / 2 + .02, .02), (w / 2 - .02, .02), (w / 2 - .02, h - .02), (-w / 2 + .02, h - .02)], "zocalo_grey", .002)
    for v, r in ((h * .34, .105), (h * .76, .055)):
        flat(p, m, round_points(0, v, r, 8), "ink", .004)
        flat(p, m, round_points(0, v, r * .4, 6), "chrome_dk", .006)
    return p


def framed_record(disc="ink", label="yellow", back="canvas_red"):
    p, m = Part(), Matrix()
    p.box((.42, .42, .02), (0, 0, .010), "wood_dk")
    flat(p, m, [(-.19, -.19), (.19, -.19), (.19, .19), (-.19, .19)], back, .021)
    flat(p, m, round_points(0, 0, .155, 12), disc, .023)
    flat(p, m, round_points(0, 0, .055, 8), label, .025)
    return p


def tambora(r=.23, h=.44):
    """Drum with roped skins, standing."""
    p, n = Part(), 8
    p.lathe([(r, 0), (r + .012, .02), (r + .012, .07), (r, .075), (r, h - .075), (r + .012, h - .07), (r + .012, h - .01), (r - .01, h)], n, (0, 0, 0), "canvas_red", colors=["plank"] * 3 + ["canvas_red"] + ["plank"] * 3, caps=(False, True))
    flat(p, Matrix.Translation((0, 0, h)), round_points(0, 0, r - .02, n), "canvas", .001)
    for i in range(n):
        a = math.tau * (i + .5) / n
        out, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        o = out * (r * math.cos(math.pi / n) + .003)
        s = 1 if i % 2 else -1
        quad(p, [o + side * (s * .075 - .009) + UP * .08, o + side * (s * .075 + .009) + UP * .08, o + side * (-s * .075 + .009) + UP * (h - .08), o + side * (-s * .075 - .009) + UP * (h - .08)], "canvas", out)
    for s in (-1, 1):                                        # sticks across the skin
        rod(p, [(-.16, s * .05, h + .012), (.17, -s * .04, h + .012 + (.016 if s > 0 else 0))], .009, "plank_lt", 3)
    return p


def maracas():
    p = Part()
    for x, y, a, c in ((0, 0, 20, "canvas_red"), (.10, .07, -35, "yellow")):
        q = Part()
        q.lathe([(.011, -.12), (.013, .0), (.045, .03), (.052, .08), (0, .125)], 6, (0, 0, 0), c, axis="X", colors=["wood", c, "canvas", c], caps=(True, False))
        p.add(q, Matrix.Translation((x, y, .047)) @ spin(a) @ spin(-14, "Y") @ Matrix.Translation((0, 0, 0)))
    return p


def metronome():
    p = Part()
    p.box((.12, .12, .22), (0, 0, .11), "wood", taper=(.42, .42))
    m = frame((0, -.0605, 0), (1, 0, 0), V((0, .035, .22)).normalized())
    flat(p, m, [(-.040, .03), (.040, .03), (.020, .20), (-.020, .20)], "canvas", .001)
    flat(p, m, [(-.003, .035), (.003, .035), (.020, .185), (.014, .185)], "ink", .003)
    return p


def lemon_tree(rng):
    """Small lemon tree in half a barrel."""
    p = Part()
    p.lathe([(.23, 0), (.27, .18), (.25, .36)], 8, (0, 0, 0), "plank", colors=["plank", "plank_dk"], caps=(False, False))
    flat(p, Matrix.Translation((0, 0, .36)), round_points(0, 0, .250, 8), "plank_dk", 0)
    flat(p, Matrix.Translation((0, 0, .36)), round_points(0, 0, .215, 8), "wood_dk", .002)
    # The crown hangs low, so that nobody gets stuck under it on the barrel.
    rod(p, [(0, 0, .30), (.03, .02, .62), (-.02, 0, 1.0)], .028, "trunk", 4)
    rod(p, [(.03, .02, .62), (.20, -.06, .92)], .017, "trunk", 3)
    for x, y, z, r, c in ((-.05, .02, 1.23, .33, "leaf"), (.24, -.08, .99, .24, "leaf_dk"), (-.22, -.06, .93, .22, "cart_green")):
        lozenge(p, (x, y, z), r, c, .8)
    for i in range(6):
        a = math.tau * i / 6 + .4
        lozenge(p, (.02 + .31 * math.cos(a), .27 * math.sin(a), .99 + .13 * (i % 3)), .038, "yellow")
    return p


def mola():
    """Framed mola, the layered cloth of the Guna people, in (u, v, n): a bird in a maze."""
    p, m = Part(), Matrix()
    p.box((1.10, .80, .02), (0, 0, .010), "wood_dk")
    for i, c in enumerate(("canvas_red", "ink", "orange", "canvas_red", "ink", "yellow")):
        a, b = .52 - .048 * i, .37 - .048 * i
        flat(p, m, [(-a, -b), (a, -b), (a, b), (-a, b)], c, .021 + .002 * i)
    bird = [(-.20, -.02), (-.10, -.09), (.08, -.09), (.16, .00), (.23, .02), (.16, .07), (.10, .09), (.04, .01), (-.08, .02)]
    flat(p, m, bird if area(bird) > 0 else bird[::-1], "zocalo_blue", .034)
    flat(p, m, [(-.08, -.05), (.04, -.05), (-.02, .00)], "canvas_red", .036)
    flat(p, m, round_points(.12, .045, .014, 6), "canvas", .036)
    for s in (-1, 1):
        for k in range(3):
            v = -.16 + .16 * k
            flat(p, m, [(s * .43 - .055, v - .035), (s * .43 + .055, v - .035), (s * .43, v + .045)], "aguamarina" if k % 2 else "yellow", .034)
    return p


def scarf_hat():
    """Stage clothes: white hat and red neckerchief on a peg, in (u, v, n)."""
    p = Part()
    p.box((.34, .06, .018), (0, 0, .009), "wood")
    ring = lambda r, n: [(r * math.cos(math.tau * i / 8), .02 + r * math.sin(math.tau * i / 8), n) for i in range(8)]
    p.loft([ring(.17, .055), ring(.10, .065), ring(.085, .15), ring(.0001, .155)], "canvas", colors=lambda i, j: "ink" if i == 1 else "canvas", caps=(False, False))
    p.loft([ring(.10, .050), ring(.17, .055)], "wool_lt", caps=(False, False), fix=False)
    flat(p, Matrix(), [(.13, -.02), (.16, -.30), (.22, -.34), (.25, -.24), (.19, -.02)], "canvas_red", .022)
    flat(p, Matrix(), [(.12, -.02), (.08, -.24), (.13, -.27), (.17, -.02)], "bus_red_dk", .020)
    return p


def concert():
    """Poster of a serenade under the moon, in (u, v, n)."""
    p, m = Part(), Matrix()
    box = lambda x0, y0, x1, y1, color, n: flat(p, m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color, n)
    box(-.27, -.38, .27, .38, "zocalo_blue", .004)
    flat(p, m, round_points(.12, .13, .10, 10), "yellow_lt", .005)
    flat(p, m, [(-.27, -.38), (.27, -.38), (.27, -.10), (.14, -.02), (.02, -.13), (-.12, -.04), (-.27, -.14)], "zocalo_green", .006)
    c = [(x * .62 - .09, y * .62 - .06) for x, y in TIPLE] + [(-x * .62 - .09, y * .62 - .06) for x, y in TIPLE[::-1] if x]
    flat(p, m, c, "orange", .008)
    flat(p, m, round_points(-.09, -.03, .026, 8), "ink", .010)
    box(-.102, .04, -.078, .22, "wood_dk", .009)
    box(-.115, .22, -.065, .27, "wood_dk", .009)
    text(p, "SERENATA", .062, Matrix.Translation((0, .318, .005)), "canvas", 1.4, lift=.001)
    text(p, "SÁBADO 8 PM", .040, Matrix.Translation((0, -.31, .007)), "yellow", 1.3, lift=.001)
    return p


def casa_candelaria_b():
    h = House("casa_candelaria_b_abierta", {})
    rng = h.rng
    F, D, L, X, N = casa.F, casa.D, casa.FLOOR, casa.W - SIDE, casa.D - BACK
    S, S1, C0, C1 = F + casa.THICK, F + THIN, L - SLAB, casa.TOP - .05
    rise, ly, xs = (L - G) / 15, N - STAIR, -1.85           # one flight along the back wall, from left to right
    bx, hx = xs + 14 * RUN, xs + RUN
    K0, K1, PX, P0, P1 = .45, .55, .80, .40, .50            # music room | kitchen; hall | bedroom
    end = D + 2.45
    arch, yard_door, to_bed = (-.40, .62, G, 2.24), (1.86, 2.80, G, 2.22), (1.02, 1.94, L, L + 2.12)
    green = ("green_wood_dk", "green_wood", "green_wood_lt")
    c = facade(h, [yard_door])
    window_inside(h, casa.WINDOW, F + .19, S, c, "floor_0", ("canvas_red", "canvas"))
    window_inside(h, casa.UPPER, F + .14, S1, c, "floor_1", ("wall_ochre", "canvas"))
    h.gap("y", *arch, (K0, K1), lining="green_wood")
    h.gap("x", *yard_door, (N, D), casing=(1, 0), sill="stone_dk", lining="green_wood")
    h.gap("x", *to_bed, (P0, P1), "floor_1", lining="green_wood")

    p = "floor_0"
    h.walls(p, [(-X, S), (-X, N), (bx, N), (bx, ly), (K0, ly), (K0, S)], G, C0, "wall_white", "canvas_red", skip=(2,), skirt="wood_dk", band="wall_ochre")
    h.walls(p, [(K1, S), (K1, ly - T), (bx + T, ly - T), (bx + T, N), (X, N), (X, S)], G, C0, "yellow_lt", "tile_a", skirt="green_wood", band="green_wood")
    h.floor(p, [(-X, K0, S, ly), (-X, xs, ly, N)], G, "stars", "canvas", "wall_ochre", "canvas_red", size=.62)
    h.floor(p, [(K1, X, S, ly - T), (bx + T, X, ly - T, N)], G, "checks", "plate", "cart_green", size=.52)
    h.flight(p, (xs, ly, G), (1, 0), (0, 1), 15, rise, ("canvas_red", "plank", "wood_dk"), sides=(("wall_white", 10), 0))
    slope = lambda x: G + rise * ((x - xs) / RUN + .55)
    h.rail(p, [(xs + .05, ly - .014, slope(xs + .05)), (K0 - .015, ly - .014, slope(K0 - .015))], "green_wood", "green_wood_lt", height=.90, posts=(1, 0), drop=.15)
    h.ceiling("floor_1", [(-X, K0, S, ly)], C0, "wall_white", "wood")
    h.ceiling("floor_1", [(-X, hx, ly, N), (K1, X, S, ly - T), (bx + T, X, ly - T, N)], C0, "wall_white")
    rim(h[p], face_of((X, S), (-X, S)), (X - casa.DOOR[1], X - casa.DOOR[0], *casa.DOOR[2:]), "green_wood")

    h.floor("floor_1", [(-X, PX, S1, ly), (-X, hx, ly, N), (PX, X, P1, ly), (bx, X, ly, N)], L, "boards", "wood_lt", "plank_dk", "adobe", size=.30)
    h.floor("floor_1", [(PX + T, X, S1, P0)], L, "boards", "plank_dk", "wood_lt", "adobe", size=.30)
    stairwell(h, [(hx, ly), (hx, N), (bx, N), (bx, ly)], C0, L, "wall_white", skip=(2,))
    h.walls("floor_1", [(-X, S1), (-X, N), (X, N), (X, P1), (PX, P1), (PX, S1)], L, C1, "wall_white", "wall_ochre", skirt="wood_dk", band="canvas_red")
    h.walls("floor_1", [(PX + T, S1), (PX + T, P0), (X, P0), (X, S1)], L, C1, "canvas", "wool_blue", skirt="wood_dk", band="wall_ochre")
    h.ceiling("roof", [(-X, PX, S1, N)], C1, "wall_white", "wood", 1.2)
    h.ceiling("roof", [(PX, X, P1, N), (PX + T, X, S1, P0)], C1, "wall_white")
    h.rail("floor_1", [(hx - .04, N, L), (hx - .04, ly - .04, L), (bx - .02, ly - .04, L)], "green_wood", "green_wood_lt", posts=(0, 1), gap=.19)
    for a0, a1, z0, z1 in casa.FRENCH:
        rim(h["floor_1"], face_of((X, S1), (-X, S1)), (X - a1, X - a0, z0, z1), "green_wood")
    h.door("door_patio", "x", *yard_door, N, -1, "hi", 98, green, glass=(1,), rows=(1, 1.1))
    h.door("door_bedroom", "x", *to_bed, P0, -1, "lo", 88, green)

    # Music room: tiple, bandola and guitar, the trio of the Andes, and an inherited piano.
    h.put(p, "tiple", strung(TIPLE, .26, "plank_lt", "wood", pegs_=6), on(west, -X, .42, 1.62), True)
    h.put(p, "bandola", strung(BANDOLA, .24, "orange", "wood_dk", hole=.034, pegs_=6), on(west, -X, -.04, 1.62), True)
    h.put(p, "guitar", strung(GUITAR, .34, "plank", "wood_dk"), on(west, -X, -.54, 1.58), True)
    h.put(p, "bench", table(1.50, .40, .42, "wood_lt", "wood_dk"), west(-X, .02, G) @ Matrix.Translation((0, -.21, 0)))
    q = Part()
    for x, col in ((-.48, "wall_ochre"), (.0, "zocalo_blue"), (.48, "wall_ochre")):
        soft(q, (.46, .38, .07), (x, -.21, .035), col, .02)
    h.put(p, "cushions", q, west(-X, .02, G + .42))
    h.put(p, "piano", upright_piano(1.30), north(-.28, ly, G))
    h.put(p, "piano stool", round_table(.17, .48, "canvas_red", "wood_dk"), at(-.28, .74, G))
    h.put(p, "metronome", metronome(), at(.22, ly - .18, G + 1.201))
    h.put(p, "rug", rug(1.5, 1.1, "zocalo_blue", ("canvas", "wall_ochre"), 2), at(-.98, -.62, G, 90))
    h.put(p, "stand", music_stand(), at(-.80, S + .27, G, 145))
    h.put(p, "chair", chair("canvas_red", "wood_dk"), at(-.26, S + .22, G, 180))
    h.put(p, "record cabinet", record_cabinet(rng, 1.24), east(K0, -1.40, G))
    h.put(p, "player", record_player(), east(K0, -1.62, G + .561) @ Matrix.Translation((0, -.21, 0)))
    h.put(p, "maracas", maracas(), at(K0 - .22, -.98, G + .561, 70))
    h.put(p, "poster", concert(), on(east, K0, -1.02, 1.72), True)
    h.put(p, "disc", framed_record(), on(east, K0, -1.68, 1.74), True)
    h.put(p, "drum", tambora(), at(-X + .28, S + .29, G))
    h.bulb(p, "musica", -1.15, -.35, C0, 2.18, "canvas_red")

    # Kitchen on the street window.
    h.put(p, "counter", counter(1.16, .55, sink=.14, top="wall_white", cloth=("wall_blue", "canvas")), east(X, -1.69, G))
    h.put(p, "stove", stove(), east(X, -.82, G))
    h.put(p, "fridge", fridge("canvas_red", 1.40), east(X, -.23, G))
    splash(h[p], face_of((X, N), (X, S)), N + .54, N + 2.27, G + .87, G + 1.10, "plate", "wall_blue")
    h.put(p, "pot", pot(.13, .13, "wall_blue", "steel"), at(X - .18, -.69, G + .882, -90))
    h.put(p, "greca", greca(.32), at(X - .40, -.95, G + .882, -90))
    h.put(p, "shelf", shelf(.90, .20, ("green_wood_lt", "green_wood")), east(X, -1.62, 1.64))
    q = Part()
    goods(q, -.40, .16, -.10, 0, rng, .14, (.10, .18), gap=.05)
    q.add(cup("canvas_red"), at(.28, -.10))
    h.put(p, "jars", q, east(X, -1.62, 1.64))
    h.put(p, "table", table(.86, .52, .74, "plank_lt", "green_wood_dk"), at(1.25, S + .30, G))
    h.put(p, "chair", chair("yellow", "wood_dk"), at(1.25, S + .54, G, 0))
    h.put(p, "cup", cup("plate"), at(1.10, S + .34, G + .741, 200))
    h.put(p, "bread", dish(.11, "wall_blue", "arepa_dk"), at(1.40, S + .30, G + .741))
    h.put(p, "photo", photo(.40, .30, [(-.50, .74, "canvas", "hair_grey", "arepa"), (0, .84, "canvas", "hair", "adobe"), (.50, .72, "canvas", "hair", "arepa")], "wall_terra", "wood_dk"), on(north, 1.12, ly - T, 1.70), True)
    h.put(p, "calendar", calendar("wall_blue"), on(east, X, .62, 1.70), True)
    h.put(p, "crate", drink_crates(2, ("yellow", "canvas_red")), at(X - .20, .30, G, 90))
    h.put(p, "plant", geranium(.28, .15, "yellow", rng), at(K1 + .22, ly - T - .22, G))
    h.bulb(p, "cocina", 1.60, -.70, C0, 2.18, "wall_blue")

    # Upper hall over the balcony, where he writes his songs.
    p = "floor_1"
    h.put(p, "sofa", sofa(1.50, .74, "wool_blue", "zocalo_blue", ("wall_ochre", "canvas_red")), west(-X, .22, L))
    h.put(p, "disc", framed_record("ink", "canvas_red", "wall_ochre"), on(west, -X, -.10, L + 1.62), True)
    h.put(p, "disc", framed_record("yellow", "canvas", "zocalo_blue"), on(west, -X, .46, L + 1.62), True)
    h.put(p, "writing table", table(.96, .50, .74, "wood_lt", "wood_dk"), east(PX, -.70, L) @ Matrix.Translation((0, -.25, 0)))
    h.put(p, "chair", chair("wall_ochre", "wood_dk"), at(PX - .74, -.70, L, 90))
    for i, (x, y, t) in enumerate(((-.27, -.62, 84), (-.20, -.86, 100))):
        h.put(p, "score", score(1), at(PX + x, y, L + .741 + .002 * i, t))
    h.put(p, "lamp", small_lamp("wall_ochre", "canvas_red"), at(PX - .15, -.34, L + .741))
    h.light("escritorio", PX - .15, -.34, L + .98)
    h.put(p, "rug", rug(1.7, 1.1, "canvas_red", ("canvas", "zocalo_blue"), 2), at(-1.10, -.50, L, 90))
    h.put(p, "mola", mola(), on(north, .10, N, L + 1.62), True)
    h.put(p, "photo", photo(.30, .38, [(0, .78, "ink", "hair_grey", "adobe")], "yellow_lt", "wood_dk"), on(east, PX, -.86, L + 1.58), True)
    h.put(p, "double bass", strung(BASS, .60, "tile_c", "wood_dk", .19, 0, 4, .030), at(-X + .16, N - .42, L + .497, 90) @ frame((0, 0, 0), (1, 0, 0), (0, .10, 1)))
    h.bulb(p, "salon", -1.05, -.35, C1, L + 1.98, "canvas_red")
    h.bulb(p, "pasillo", 2.30, 1.40, C1, L + 1.98, "canvas_red")

    h.put(p, "bed", bed(1.10, 1.90, ("wood", "wood_dk"), ("wool_red", "canvas", "wall_ochre", "canvas"), 1), east(X, S1 + .57, L))
    h.put(p, "night table", night_table(), at(X - .22, S1 + 1.40, L, -90))
    h.put(p, "radio", radio("zocalo_green"), at(X - .22, S1 + 1.40, L + .585, -70))
    h.put(p, "wardrobe", wardrobe(.92, .48, 1.90), north(X - .50, P0, L))
    h.put(p, "stage clothes", scarf_hat(), on(west, PX + T, -1.10, L + 1.72), True)
    h.bulb(p, "cama", 1.90, -.70, C1, L + 2.02, "wall_ochre")

    # Patio with the lemon tree.
    p = "patio"
    patio(h, -casa.W, casa.W, D, end, "wall_white", "zocalo_red", paving=("slab_a", "slab_c"), size=.80)
    a, b, e = -casa.W + .16, casa.W - .16, end - .16
    h.put(p, "lemon tree", lemon_tree(rng), at(-.60, e - .45, YARD))
    h.put(p, "laundry sink", laundry_sink(1.05, .60), at(a + .31, D + .535, YARD, 90))
    h.put(p, "washing", washing((a + .07, D + .02, 2.10), (a + .07, e, 2.04), [(.34, "shirt", "wall_white"), (.62, "trousers", "ink")]), wall=True)
    h.put(p, "bench", table(1.05, .32, .42, "plank_lt", "green_wood_dk"), at(1.10, e - .18, YARD))
    h.put(p, "geranium", geranium(.28, .16, "flower_red", rng), at(b - .24, e - .24, YARD))
    h.put(p, "patio lamp", wall_lamp(), on(south, 1.45, D, 2.32), True)
    h.light("patio", 1.45, D + .30, 2.25)

    for name, place in {"piano": (-.62, ly - .16, G + 1.202), "cojines": (-X + .22, .30, G + .492), "discos": (K0 - .14, -1.90 + .02, G + .562), "meson": (X - .36, -2.10, G + .862), "nevera": (X - .28, -.23, G + 1.402), "mesa_cocina": (.96, S + .22, G + .742),
                        "escritorio": (PX - .38, -1.06, L + .742), "sofa": (-X + .38, .30, L + .458), "mesa_noche": (X - .34, S1 + 1.28, L + .585), "banca": (.78, e - .18, YARD + .422)}.items():
        h.spot(name, *place)

    h["after_boards_door"].add(planks(1.26, 2.1, 35, 4), Matrix.Translation((-1.75, F - .05, .22)))
    h["after_boards_window"].add(planks(1.36, 1.1, 36, 3), Matrix.Translation((1.30, F - .30, 1.05)))
    r_ = random.Random(61)
    h["after_mess_0"].add(papers(r_, 6, .8), at(-1.4, -.1, G + .003))
    for i, col in enumerate(("canvas_red", "yellow", "wall_blue")):
        flat(h["after_mess_0"], at(-1.9 + .42 * i, .42 + .16 * (i % 2), G + .004) @ spin(25 * i), [(-.155, -.155), (.155, -.155), (.155, .155), (-.155, .155)], col, .001)
        flat(h["after_mess_0"], at(-1.78 + .42 * i, .52 + .16 * (i % 2), G + .006), round_points(0, 0, .14, 10), "ink", .001)
    h["after_mess_1"].add(papers(r_, 6, .7), at(-.7, -.4, L + .002))
    h["after_mess_1"].add(fallen(round_table(.17, .48, "canvas_red", "wood_dk"), "X", 96, 30), at(-2.45, -1.5, L))
    h["after_glass_0"].add(shards(r_, 8, .5), at(1.9, S + .30, G + .003))
    h["after_glass_1"].add(shards(r_, 7, .4), at(-.2, S1 + .45, L + .002))
    h["after_rubbish"].add(bag(15), at(b - .34, D + .60, YARD))
    h.targets = {"sala": (-1.75, -.30, G), "cocina": (1.7, -.2, G), "patio": (1.6, D + 1.1, YARD), "salon": (-1.0, -.6, L), "pasillo": (2.3, 1.2, L), "alcoba": (1.6, -.7, L), "balcon": (-.9, F - .36, L)}
    return h


def rolls(rng, n=5, colors=("flower_red", "aguamarina", "yellow", "lila", "canvas")):
    """Bolts of cloth standing in a box, in a corner."""
    p = Part()
    p.box((.42, .42, .36), (0, 0, .18), "plank")
    flat(p, Matrix.Translation((0, 0, .36)), [(-.19, -.19), (.19, -.19), (.19, .19), (-.19, .19)], "ink", .001)
    for i in range(n):
        a = math.tau * i / n
        x, y, tall = .11 * math.cos(a), .11 * math.sin(a), rng.uniform(.95, 1.35)
        m = Matrix.Translation((x, y, .362)) @ Matrix.Rotation(.10 * math.cos(a), 4, "Y") @ Matrix.Rotation(-.10 * math.sin(a), 4, "X")
        q = Part()
        q.lathe([(.055, 0), (.055, tall - .36)], 7, (0, 0, 0), colors[i % len(colors)])
        flat(q, Matrix.Translation((0, 0, tall - .36)), round_points(0, 0, .022, 6), "card", .001)
        p.add(q, m)
    return p


def paper_pattern():
    """Pieces of a paper pattern pinned to the wall, in (u, v, n)."""
    p, m = Part(), Matrix()
    flat(p, m, [(-.30, -.36), (.02, -.38), (.04, .02), (-.05, .30), (-.22, .32), (-.33, .05)], "card", .003)
    flat(p, m, [(.10, -.30), (.32, -.28), (.34, .16), (.20, .28), (.08, .10)], "plank_lt", .004)
    for pts in ([(-.24, -.30), (-.23, -.30), (-.17, .26), (-.18, .26)], [(.20, -.24), (.21, -.24), (.21, .20), (.20, .20)]):
        flat(p, m, pts, "canvas_red", .006)
    return p


def vase(color="aguamarina", blooms=("flower_red", "yellow", "wall_white")):
    p = Part()
    p.lathe([(.035, 0), (.050, .06), (.025, .13), (.034, .16)], 7, (0, 0, 0), color)
    for i, c in enumerate(blooms):
        a = math.tau * i / len(blooms)
        q = V((.055 * math.cos(a), .055 * math.sin(a), .27 + .03 * i))
        rod(p, [(0, 0, .15), q], .005, "leaf_dk", 3)
        p.lathe([(0, -.03), (.042, 0), (0, .025)], 5, q, c, caps=(False, False))
    return p


def basket(cloth="wall_white", color="plank_lt"):
    p = Part()
    p.lathe([(.14, 0), (.20, .20), (.185, .20), (.18, .16)], 8, (0, 0, 0), color, colors=[color, "plank_dk", color], caps=(True, False))
    p.lathe([(.182, .15), (.12, .21), (0, .23)], 8, (0, 0, 0), cloth, caps=(False, False))
    return p


def jar(rng, colors=("canvas_red", "yellow", "orange", "flower_pink")):
    """Glass jar of sweets with a red lid."""
    p = Part()
    p.lathe([(.075, 0), (.085, .05), (.085, .15), (.06, .19)], 8, (0, 0, 0), "glass_lt", colors=["flower_pink", "yellow", "glass_lt"], caps=(False, False))
    p.lathe([(.068, .185), (.068, .225)], 8, (0, 0, 0), "canvas_red")
    return p


def empty_crate(color="wall_blue", w=.50, d=.36, h=.30):
    """Crate turned upside down, as a stand."""
    p = Part()
    p.box((w, d, h), (0, 0, h / 2), color, taper=(.95, .93))
    dark = color + "_dk" if color + "_dk" in kit.NAMES else "ink"
    for s in (-1, 1):
        m = frame((0, s * (d / 2 - .001), 0), (-s, 0, 0), (0, -s * d * .035 / h, 1))
        for v in (.25, .55):
            flat(p, m, [(-w * .40, h * v), (w * .40, h * v), (w * .40, h * (v + .15)), (-w * .40, h * (v + .15))], dark, .002)
    return p


def calendar(color="canvas_red", days=30):
    """Wall calendar with its picture, in (u, v, n)."""
    p = Part()
    flat(p, Matrix(), [(-.16, -.25), (.16, -.25), (.16, .25), (-.16, .25)], "paper", .004)
    flat(p, Matrix(), [(-.145, .02), (.145, .02), (.145, .235), (-.145, .235)], "wall_blue", .005)
    flat(p, Matrix(), [(-.145, .02), (.145, .02), (.145, .07), (.05, .16), (-.03, .10), (-.09, .14), (-.145, .08)], "leaf_dk", .006)
    flat(p, Matrix(), [(-.145, -.035), (.145, -.035), (.145, .005), (-.145, .005)], color, .005)
    for i in range(3):
        flat(p, Matrix(), [(-.135, -.075 - .055 * i), (.135, -.075 - .055 * i), (.135, -.055 - .055 * i), (-.135, -.055 - .055 * i)], "steel", .005)
    return p


def apron(color="canvas_red", dark="wall_white"):
    """Apron on a nail, in (u, v, n)."""
    p = Part()
    p.box((.02, .02, .05), (0, 0, .025), "iron")
    rows = [[(-.20, -.72, .05), (-.07, -.74, .03), (.07, -.74, .06), (.20, -.72, .03)], [(-.17, -.34, .04), (-.06, -.34, .02), (.06, -.34, .05), (.17, -.34, .02)], [(-.09, -.12, .03), (-.03, -.12, .02), (.03, -.12, .04), (.09, -.12, .02)]]
    sheet(p, rows, lambda i, j: color if (i, j) != (0, 1) else dark)
    rod(p, [(-.09, -.12, .03), (0, .0, .04), (.09, -.12, .02)], .006, dark, 3)
    return p


def niche(h, key, xs, z0, z1, plane, deep, color, rng, shelves=2):
    """Pantry sunk into the hollow behind the wall at `plane`; its gap has to be open."""
    (x0, x1), p, t = xs, Part(), .03
    w, tall = x1 - x0, z1 - z0
    p.add(apto.hollow(w, deep, tall, t, color, "wood_dk", chamfer=0))
    for i in range(1, shelves + 1):
        p.box((w - 2 * t, deep - t - .02, .022), (0, -(deep + t) / 2 + .02, tall * i / (shelves + 1)), "wood_lt")
    for i in range(shelves + 1):
        goods(p, -w / 2 + .05, w / 2 - (.26 if i == 1 else .10), -deep + .13, tall * i / (shelves + 1) + (.011 if i else t), rng, .15, (.10, tall / (shelves + 1) - .10))
    h.put(key, "pantry", p, north((x0 + x1) / 2, plane + deep - .012, z0), True)


def casket(color="wood_dk", top="wool_red"):
    """Jewel box."""
    p = Part()
    p.box((.20, .14, .08), (0, 0, .04), color)
    p.box((.21, .15, .03), (0, 0, .095), top, taper=(.8, .7))
    return p


def mirror(w=.46, h=.62, wood="wood_dk"):
    p = Part()
    p.box((w, h, .024), (0, 0, .012), wood)
    flat(p, Matrix(), [(-w / 2 + .035, -h / 2 + .035), (w / 2 - .035, -h / 2 + .035), (w / 2 - .035, h / 2 - .035), (-w / 2 + .035, h / 2 - .035)], "glass_lt", .025)
    flat(p, Matrix(), [(-w / 2 + .06, -h / 2 + .10), (-w / 2 + .14, -h / 2 + .035), (w / 2 - .06, h / 2 - .14), (w / 2 - .14, h / 2 - .035)], "plate", .026)
    return p


def wall_lamp():
    """Enamel shade on a short arm, in (u, v, n)."""
    p = Part()
    p.box((.08, .12, .02), (0, 0, .01), "iron")
    rod(p, [(0, 0, .02), (0, .04, .14), (0, -.02, .22)], .012, "iron")
    down = Matrix.Rotation(math.pi / 2, 3, "X")
    p.lathe([(.02, -.02), (.11, .05)], 8, (0, -.01, .22), "zocalo_green", turn=down, caps=(True, False))
    p.lathe([(0, .02), (.032, .035), (.024, .07), (0, .08)], 6, (0, -.01, .22), "lamp", slot=GLOW, turn=down, caps=(False, False))
    return p


HOUSES = {"casa_candelaria": casa_candelaria, "casa_terracota": casa_terracota, "casa_blanca": casa_blanca, "casa_verde": casa_verde, "casa_ocre": casa_ocre, "casa_candelaria_b": casa_candelaria_b}


# -- files, checks and pictures --------------------------------------------------------
def make(name):
    """One house from an empty scene, with the layout that the street modules use."""
    kit.reset()
    torre.start()
    keep = {k: getattr(casa, k) for k in ("W", "D", "TOP", "FLOOR", "BALCONY", "LAMP")}
    if name in casas.LAYOUTS:
        spec = casas.LAYOUTS[name]
        casa.use(W=spec["W"], D=2.6, TOP=spec["TOP"], FLOOR=spec["FLOOR"], LAMP=spec["lamp"], BALCONY=spec.get("balcony"))
    house = HOUSES[name]()
    casa.use(**keep)
    furniture(house)
    return house, house.build()


def furniture(house):
    """Pieces that cross each other, and pieces that touch nothing."""
    trees = []
    for key, label, points, faces, span in house.pieces:
        low = [min(q[i] for q in points) for i in range(3)]
        high = [max(q[i] for q in points) for i in range(3)]
        trees.append((key, label, points, BVHTree.FromPolygons(points, faces), low, high, span))
    for i, a in enumerate(trees):
        for b in trees[i + 1:]:
            if all(min(a[5][k], b[5][k]) - max(a[4][k], b[4][k]) > .006 for k in range(3)):
                pairs = a[3].overlap(b[3])
                if pairs:
                    print("CROSS %s: %s / %s (%d)" % (a[0], a[1], b[1], len(pairs)))
    points, faces, first = [], [], {}
    for key, part in house.parts.items():
        if not key.startswith("after_"):
            part.bm.verts.index_update()
            base, first[key] = len(points), len(faces)
            points += [v.co.copy() for v in part.bm.verts]
            faces += [([base + v.index for v in f.verts]) for f in part.bm.faces]
    whole = BVHTree.FromPolygons(points, faces)
    for key, label, pts, tree, low, high, (a, b) in trees:
        # Something else has to be within a centimetre of one of its points.
        own = range(first[key] + a, first[key] + b)
        if not any(index not in own for q in pts for _, _, index, _ in whole.find_nearest_range(q, .012)):
            print("FLOATS %s: %s, lowest %.3f" % (key, label, low[2]))


def deliver(name):
    house, objects = make(name)
    title = f"{name}_abierta"
    if os.environ.get("ZOMPOL_TABLE"):
        for key, label, points, faces, _ in sorted(house.pieces, key=lambda q: -sum(len(f) - 2 for f in q[3])):
            print("PIECE %-8s %-18s %5d" % (key, label, sum(len(f) - 2 for f in faces)))
        print("PIECES", {k: sum(len(f) - 2 for q in house.pieces if q[0] == k for f in q[3]) for k in house.parts})
    tris, size, low = kit.stats(objects)
    for obj in objects:
        if obj.type == "MESH":
            print("STATS %-22s %6d%s" % (obj.name, kit.stats([obj])[0], "  open %g" % obj["open"] if "open" in obj else ""))
    print("STATS", title, tris, size, low)
    kit.save_blend(title)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    path = os.path.join(kit.MODELS, f"{title}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_extras=True)
    print("EXPORT", path, os.path.getsize(path) // 1024, "KB")
    return house


def bring(name, doors=True, after=False, folder=None):
    """The delivered file, with its doors open and without what came later."""
    bpy.ops.import_scene.gltf(filepath=os.path.join(folder or kit.MODELS, f"{name}_abierta.glb"))
    found = []
    for obj in list(bpy.context.selected_objects):
        obj.rotation_mode = "XYZ"
        if doors and "open" in obj:
            obj.rotation_euler.z += math.radians(obj["open"])
        if doors and "lift" in obj:
            obj.location.z += obj["lift"]
        if obj.name.startswith("after_") and not after:
            bpy.data.objects.remove(obj)
            continue
        found.append(obj)
    bpy.context.view_layer.update()
    return found


def soup(objects):
    points, faces, names, glass = [], [], [], []
    for obj in objects:
        if obj.type != "MESH":
            continue
        base = len(points)
        points += [obj.matrix_world @ v.co for v in obj.data.vertices]
        faces += [[base + i for i in f.vertices] for f in obj.data.polygons]
        names += [obj.name] * len(obj.data.polygons)
    return points, faces, names


def walk(tree, box, radius, tall=1.75, cell=.05, step=.195):
    """Everywhere a capsule gets to from the street. Returns {(i, j): [heights]} and the drops."""
    x0, x1, y0, y1 = box
    nx, ny = int((x1 - x0) / cell), int((y1 - y0) / cell)
    place = lambda i, j: (x0 + (i + .5) * cell, y0 + (j + .5) * cell)

    def floor(x, y, z):
        hit = tree.ray_cast(V((x, y, z + step + .004)), -UP, 6)
        return hit[0].z if hit[0] is not None and hit[1].z > 0 else None

    def free(x, y, z):
        low, high = z + (step + .005 + radius if radius < .3 else 1.25), z + tall - radius    # shoulders only for a wide body
        n = max(1, math.ceil((high - low) / .12))
        return all(tree.find_nearest(V((x, y, low + (high - low) * k / n)), radius - .004)[0] is None for k in range(n + 1))

    start = (nx // 2, 2)
    seen, queue, drops = {start: [0.0]}, [(start, 0.0)], []
    while queue:
        (i, j), z = queue.pop()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if not (0 <= a < nx and 0 <= b < ny):
                continue
            x, y = place(a, b)
            f = floor(x, y, z)
            if f is None or f < z - step - .01:
                if free(x, y, z):
                    drops.append((round(x, 2), round(y, 2), round(z, 2), f and round(f, 2)))
                continue
            if any(abs(f - q) < .03 for q in seen.get((a, b), ())) or not free(x, y, f):
                continue
            seen.setdefault((a, b), []).append(f)
            queue.append(((a, b), f))
    return seen, drops, place


def check(name, folder=None):
    """Measure the exported file and walk through it."""
    kit.reset()
    house = plan(name)
    kit.reset()
    title = f"{name}_abierta"
    objects = bring(name, doors=False, after=True, folder=folder)
    tris, size, low = kit.stats(objects)
    print("FILE", title, tris, "triangles", size, "m, lowest", low, os.path.getsize(os.path.join(folder or kit.MODELS, title + ".glb")) // 1024, "KB")
    print("  doors", {o.name: o["open"] for o in objects if "open" in o}, "shutters", {o.name: o["lift"] for o in objects if "lift" in o})
    print("  marks", sum(o.name.startswith("spot_") for o in objects), "spots,", sum(o.name.startswith("light_") for o in objects), "lights;  after", sorted(o.name for o in objects if o.name.startswith("after_")))
    # Shut doors: no ray from inside may get out or meet the back of a face.
    still = [o for o in objects if not o.name.startswith("after_")]
    points, faces, names = soup(still)
    tree = BVHTree.FromPolygons(points, faces, epsilon=1e-6)
    golden = math.pi * (3 - math.sqrt(5))
    for room, (x, y, z) in house.targets.items():
        if room in ("patio", "balcon"):
            continue
        lost, backs, n = [], {}, 6000
        eye = V((x, y, z + 1.55))
        for i in range(n):
            t = 1 - 2 * (i + .5) / n
            d = V((math.sqrt(1 - t * t) * math.cos(golden * i), math.sqrt(1 - t * t) * math.sin(golden * i), t))
            hit, normal, index, far = tree.ray_cast(eye, d)
            if hit is None:
                lost.append(tuple(round(q, 2) for q in d))
            elif normal.dot(d) > 1e-4:
                backs.setdefault(names[index], []).append(tuple(round(q, 2) for q in hit))
        print("  %-10s rays lost %d %s, backs %s" % (room, len(lost), lost[:3], {k: (len(v), v[:3]) for k, v in backs.items()}))
    # Open doors.
    for o in still:
        if "open" in o:
            o.rotation_euler.z += math.radians(o["open"])
        if "lift" in o:
            o.location.z += o["lift"]
    bpy.context.view_layer.update()
    for label, more in (("", []), (" after", [o for o in objects if o.name.startswith("after_") and "boards" not in o.name])):
        points, faces, names = soup(still + more)
        base = len(points)
        points += [V(q) for q in ((-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0))]
        faces.append([base, base + 1, base + 2, base + 3])
        tree = BVHTree.FromPolygons(points, faces, epsilon=1e-6)
        W, end = house.width, house.end
        for radius in ((.25, .42) if not label else (.25,)):
            seen, drops, place = walk(tree, (-W - .6, W + .6, casa.F - 1.6, end + .3), radius, cell=.05 if radius < .3 else .03)
            reached = {}
            for room, (x, y, z) in house.targets.items():
                far = min((math.hypot(place(*k)[0] - x, place(*k)[1] - y) for k, hs in seen.items() if any(abs(q - z) < .08 for q in hs)), default=9)
                reached[room] = "yes" if far < .12 else "NO (%.2f)" % far
            inner = [(round(place(*k)[0], 2), round(place(*k)[1], 2)) for k, hs in seen.items() if min(hs) < .04 and abs(place(*k)[0]) < W - .2 and casa.F + .35 < place(*k)[1] < end - .2]
            print("  walk%s r %.2f: %s; %s" % (label, radius, reached, "drops %d %s; holes %d %s" % (len(drops), sorted(set(drops))[:6], len(inner), inner[:4]) if radius < .3 else "shoulders only"))
            if radius == .25 and not label:
                chart(seen, place, name)
        pockets(tree, (-W - .6, W + .6, casa.F - 1.6, end + .3), label)


def pockets(tree, box, label="", narrow=.18, wide=.35, near=.31):
    """Blind gaps that trap a player: where a body .36 m wide gets to and one .70 m wide
    finds no room nearby. Low furniture counts, unlike in the walk of the wide body."""
    slim, _, place = walk(tree, box, narrow)
    broad = {}
    for (i, j), zs in slim.items():
        for z in zs:
            low, high = z + .20 + wide, z + 1.75 - wide
            if z > .04 and all(tree.find_nearest(V((*place(i, j), low + (high - low) * n / 7)), wide - .004)[0] is None for n in range(8)):
                broad.setdefault((i, j), []).append(z)
    k = int(near / .05) + 1
    ring = [(i, j) for i in range(-k, k + 1) for j in range(-k, k + 1) if math.hypot(i, j) * .05 <= near]
    left = {(i, j, round(z, 2)) for (i, j), zs in slim.items() for z in zs
            if z > .04 and not any(abs(z - q) < .45 for a, b in ring for q in broad.get((i + a, j + b), ()))}
    while left:
        group, queue = [], [left.pop()]
        while queue:
            i, j, z = queue.pop()
            group.append((*place(i, j), z))
            for other in [q for q in left if abs(q[0] - i) < 2 and abs(q[1] - j) < 2 and abs(q[2] - z) < .25]:
                left.discard(other)
                queue.append(other)
        if len(group) > 3:
            low, high = [min(q[n] for q in group) for n in range(3)], [max(q[n] for q in group) for n in range(3)]
            print("  POCKET%s %3d cells, x %.2f..%.2f, y %.2f..%.2f, floor %.2f..%.2f" % (label, len(group), low[0], high[0], low[1], high[1], low[2], high[2]))


def chart(seen, place, name):
    """Plan of the cells that were walked, one character per 10 cm."""
    folder = os.environ.get("ZOMPOL_SCRATCH")
    if not folder:
        return
    levels = {}
    for (i, j), hs in seen.items():
        for q in hs:
            levels.setdefault("up" if q > 1.2 else "down", set()).add((i // 2, j // 2))
    with open(os.path.join(folder, f"walk_{name}.txt"), "w") as f:
        for level, cells in levels.items():
            f.write(level + "\n")
            for j in range(max(c[1] for c in cells), -1, -1):
                f.write("".join("#" if (i, j) in cells else "." for i in range(max(c[0] for c in cells) + 1)) + "\n")


def plan(name):
    """The house without its file: targets and size for the checks."""
    torre.start()
    keep = {k: getattr(casa, k) for k in ("W", "D", "TOP", "FLOOR", "BALCONY", "LAMP")}
    if name in casas.LAYOUTS:
        spec = casas.LAYOUTS[name]
        casa.use(W=spec["W"], D=2.6, TOP=spec["TOP"], FLOOR=spec["FLOOR"], LAMP=spec["lamp"], BALCONY=spec.get("balcony"))
    house = HOUSES[name]()
    house.width = casa.W
    house.end = max(v.co.y for k in ("patio", "front", "floor_0") if k in house.parts for v in house.parts[k].bm.verts)
    casa.use(**keep)
    return house


def culled():
    """The game's materials, faces seen from behind included: they are not there."""
    torre.start()
    ready = {m.name: m for m in kit.materials()}
    for material in ready.values():
        tree = material.node_tree
        out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
        shader = out.inputs["Surface"].links[0].from_node
        if shader.type == "MIX_SHADER":
            continue
        mix, clear, geo = tree.nodes.new("ShaderNodeMixShader"), tree.nodes.new("ShaderNodeBsdfTransparent"), tree.nodes.new("ShaderNodeNewGeometry")
        tree.links.new(geo.outputs["Backfacing"], mix.inputs[0])
        tree.links.new(shader.outputs[0], mix.inputs[1])
        tree.links.new(clear.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], out.inputs["Surface"])
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            for slot in obj.material_slots:
                base = slot.material.name.split(".")[0] if slot.material else ""
                if base in ready:
                    slot.material = ready[base]


def lamps(energy=26, only=None):
    for obj in [o for o in bpy.data.objects if o.type == "EMPTY" and o.name.startswith("light_")]:
        data = bpy.data.lights.new("lamp", "POINT")
        data.energy, data.color, data.shadow_soft_size = energy * (.25 if "altar" in obj.name else 1), kit.linear("FFDDB0"), .10
        lamp = bpy.data.objects.new("lamp", data)
        lamp.location = obj.matrix_world.translation - V((0, 0, .06))
        bpy.context.scene.collection.objects.link(lamp)


LENS = 18 / (math.tan(math.radians(34)) * 16 / 9)          # 68 degrees of vertical view
VIEWS = {
    "casa_candelaria": {
        "sala": ((-1.2, -2.0, G), (1.6, .2, 1.05)), "sala_b": ((2.6, .0, G), (-2.6, -1.0, 1.0)), "sala_c": ((.4, .05, G), (2.4, -2.2, .9)), "cocina": ((-.7, .7, G), (1.9, 2.3, 1.0)), "cocina_b": ((2.4, 1.5, G), (-1.6, .9, 1.0)),
        "escalera": ((-2.5, -1.6, G), (-2.5, 1.2, 1.6)), "subida": ((-1.9, 1.9, 2.5), (.8, 1.9, 3.7)), "corredor": ((.5, 2.1, 2.85), (-1.8, -2.2, 3.7)), "corredor_b": ((-2.6, -2.1, 2.85), (.5, 1.2, 3.6)),
        "alcoba": ((1.2, -2.1, 2.85), (2.4, 2.2, 3.5)), "alcoba_b": ((1.3, .9, 2.85), (2.6, -2.2, 3.7)), "patio": ((-.3, 2.75, YARD), (.2, 5.2, .9)), "patio_b": ((2.4, 4.7, YARD), (-1.4, 2.7, 1.5)),
    },
    "casa_terracota": {
        "tienda": ((.75, -2.05, G), (-1.4, .2, 1.15)), "tienda_b": ((-2.3, -.1, G), (-.2, -1.6, 1.0)), "tienda_c": ((-1.3, -1.6, G), (-3.4, -1.4, .9)), "mostrador": ((1.1, -.42, G), (-1.6, -.6, 1.0)),
        "zaguan": ((1.85, -2.0, G), (3.2, .2, 1.0)), "zaguan_b": ((2.6, .1, G), (2.0, -2.4, 1.1)), "cocina": ((.45, 1.3, G), (3.2, 1.9, 1.0)), "cocina_b": ((3.0, 1.45, G), (.2, .8, 1.0)),
        "alcoba": ((-.35, 1.8, G), (-3.0, 1.2, .8)), "alcoba_b": ((-2.0, 1.75, G), (-.6, .4, 1.0)), "patio": ((.6, 2.8, YARD), (-2.6, 4.6, .7)), "patio_b": ((-2.4, 3.2, YARD), (3.0, 4.2, .9)),
    },
    "casa_blanca": {
        "taller": ((.45, -.2, G), (-2.4, -1.3, 1.0)), "taller_b": ((-2.0, .85, G), (.3, -1.8, .9)), "taller_c": ((-.5, -1.4, G), (-1.4, 1.3, 1.0)), "zaguan": ((1.55, -1.9, G), (2.4, .6, 1.0)), "escalera": ((2.45, 1.0, G), (.2, 2.1, 1.6)),
        "zaguan_b": ((2.3, 1.9, G), (1.4, -2.2, 1.1)), "descanso": ((-2.4, 2.0, 3.1), (0, -1.0, 3.9)), "sala": ((.45, 1.1, 3.1), (-2.6, -1.0, 3.7)), "sala_b": ((-2.3, -1.9, 3.1), (.8, .4, 3.9)),
        "alcoba": ((1.2, -2.1, 3.1), (2.2, 2.0, 3.6)), "alcoba_b": ((1.35, .95, 3.1), (2.0, -2.3, 3.9)), "patio": ((2.2, 2.8, YARD), (-1.8, 4.6, .9)),
    },
    "casa_verde": {
        "tienda": ((.55, -1.95, G), (-1.4, .2, 1.05)), "tienda_b": ((-1.75, -.35, G), (1.2, -1.7, .9)), "mostrador": ((.45, -.30, G), (-1.6, -.5, 1.1)), "cocina": ((.55, .75, G), (-1.7, 1.9, 1.0)), "taller": ((.45, 2.85, G), (-1.0, 5.0, 1.1)),
        "taller_b": ((-.3, 4.0, G), (1.7, 3.4, 1.1)), "taller_c": ((-.1, 4.3, G), (-.3, 2.6, 1.2)), "escalera": ((1.35, 3.6, G), (1.5, .6, 1.7)), "sala": ((1.5, -1.9, 2.8), (-1.3, -.5, 3.9)), "sala_b": ((.6, -.3, 2.8), (-.9, -2.2, 3.6)),
        "alcoba": ((.55, .35, 2.8), (-1.6, 1.8, 3.4)), "alcoba_b": ((-.1, .75, 2.8), (.7, 2.3, 3.7)),
    },
    "casa_ocre": {
        "sala": ((.45, -2.0, G), (-1.7, -.3, .95)), "sala_b": ((-1.9, .0, G), (1.6, -1.8, .9)), "escalera": ((.7, -2.0, G), (1.8, .6, 1.3)), "cocina": ((1.0, .62, G), (-2.0, 1.4, .9)), "cocina_b": ((-1.5, 2.0, G), (.9, .7, 1.0)),
        "estudio": ((.6, .45, 3.0), (-2.2, 1.7, 3.8)), "estudio_b": ((-1.9, 2.1, 3.0), (1.4, .8, 3.6)), "alcoba_1": ((-.35, -2.1, 3.0), (-1.8, -.2, 3.6)), "alcoba_1b": ((-.75, -.1, 3.0), (-.7, -2.2, 3.7)),
        "alcoba_2": ((.95, -.05, 3.0), (.9, -2.2, 3.7)), "alcoba_2b": ((.35, -2.1, 3.0), (1.9, -.2, 3.7)), "patio": ((-1.1, 2.85, YARD), (.5, 4.6, 1.2)), "patio_b": ((1.7, 4.2, YARD), (-1.7, 3.4, .9)),
    },
    "casa_candelaria_b": {
        "sala": ((-1.75, -2.05, G), (-.9, 1.2, 1.0)), "sala_b": ((-.1, .55, G), (-2.9, -.6, 1.2)), "sala_c": ((-2.6, .9, G), (.4, -1.6, 1.0)), "cocina": ((.85, .5, G), (2.8, -1.2, 1.0)), "cocina_b": ((2.1, -1.9, G), (1.6, 1.4, 1.1)),
        "salon": ((.45, .9, 2.85), (-2.8, -.5, 3.6)), "salon_b": ((-2.4, -1.9, 2.85), (.6, -.3, 3.6)), "salon_c": ((-.6, -.6, 2.85), (-2.6, 2.2, 3.7)), "alcoba": ((1.3, .1, 2.85), (2.6, -2.0, 3.4)), "alcoba_b": ((1.3, -1.0, 2.85), (2.6, .4, 3.7)), "patio": ((2.3, 2.85, YARD), (-1.2, 4.4, .9)),
    },
}


def look(folder, name, wanted, source=None, samples=20, size=(880, 495)):
    kit.reset()
    bring(name, folder=source)
    culled()
    kit.stage()
    lamps()
    for view in wanted or VIEWS[name]:
        if view in STREET:
            eye, target, lens = STREET[view]
        else:
            (x, y, z), target = VIEWS[name][view]
            eye, lens = (x, y, z + 1.62), LENS
        kit.shoot(os.path.join(folder, f"{name}_{view}.png"), eye, target, lens, size, samples)
        bpy.context.scene.camera.data.clip_start = .05
        print("LOOK", view)


BEST = {"casa_candelaria": "sala", "casa_terracota": "tienda", "casa_blanca": "taller", "casa_verde": "tienda", "casa_ocre": "sala", "casa_candelaria_b": "sala"}


def preview(folder, wanted=()):
    """The six houses side by side like doll's houses, and one room of each at eye height."""
    if not wanted or "all" in wanted:
        kit.reset()
        for i, name in enumerate(HOUSES):
            place = V((-8.4 + 8.4 * (i % 3), 0 if i > 2 else 17.0, 0))
            for obj in bring(name):
                if obj.name.startswith(("roof", "front", "shutter_", "door_street", "door_balcony", "door_shop")):
                    bpy.data.objects.remove(obj)
                elif obj.parent is None:
                    obj.location += place
        bpy.context.view_layer.update()
        culled()
        kit.stage()
        lamps(60)
        kit.shoot(os.path.join(folder, "casas_abiertas.png"), (0, -27, 22.5), (0, 8.2, .6), 44, (1920, 1200), 48)
    for name in [n for n in HOUSES if not wanted or n in wanted]:
        kit.reset()
        bring(name)
        culled()
        kit.stage()
        lamps()
        (x, y, z), target = VIEWS[name][BEST[name]]
        kit.shoot(os.path.join(folder, f"casas_abiertas_{name[5:]}.png"), (x, y, z + 1.62), target, LENS, (1600, 900), 48)


STREET = {"front": ((5.0, -12.5, 2.6), (0, -1.4, 2.8), 42), "back": ((-6.5, 12.5, 7.0), (0, 1.0, 2.0), 40)}

if __name__ == "__main__":
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(os.path.abspath(wanted[1]), wanted[2], wanted[3:], os.environ.get("ZOMPOL_MODELS"))
    elif wanted[:1] == ["preview"]:
        preview(kit.PREVIEWS if hasattr(kit, "PREVIEWS") else os.path.join(os.path.dirname(kit.MODELS), "previews"), wanted[1:])
    elif wanted[:1] == ["check"]:
        for name in wanted[1:] or HOUSES:
            check(name, os.environ.get("ZOMPOL_MODELS"))
    else:
        if os.environ.get("ZOMPOL_MODELS"):                 # drafts go somewhere else
            kit.MODELS = os.environ["ZOMPOL_MODELS"]
        for name in wanted or HOUSES:
            deliver(name)
