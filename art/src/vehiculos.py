"""Shared pieces of the Bogotá vehicles, and their previews.

The first half is the workbench: extra swatches and letters, number plates,
wheels and `Shell`, the half car body that taxi.py and carros.py cut into shape.
Run as a script it renders the previews from the delivered GLBs.

Run: Blender --background --factory-startup --python vehiculos.py -- [SHOT...]
"""
import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
from kit import GLASS, Part, frame, text

V = Vector

# The atlas has three free cells. Only the blue buses use them; everything else
# on wheels keeps to the shared palette.
EXTRA = {"bus_blue": "1A62D2", "bus_blue_dk": "124795", "bus_blue_lt": "3C82EA"}

# base, dark and light swatch of each coat of paint
PAINTS = {
    "taxi": ("yellow", "yellow_dk", "yellow_lt"),
    "gris": ("steel_dk", "chrome_dk", "steel"),
    "blanco": ("plate", "bus_grey", "plate"),
    "rojo": ("bus_red", "bus_red_dk", "bus_red_lt"),
    "negro": ("plastic", "ink", "plastic_lt"),
    "azul": ("blue_wood", "blue_wood_dk", "blue_wood_lt"),
    "verde": ("cart_green", "cart_green_dk", "cart_green"),
}

# Letters the kit does not have, on its 4 x 6 cell.
C = .9
_U = [(0, 6), (0, C), (C, 0), (4 - C, 0), (4, C), (4, 6)]
_A = [[(0, 0), (0, 6 - C), (C, 6), (4 - C, 6), (4, 6 - C), (4, 0)], [(0, 2.4), (4, 2.4)]]
GLYPHS = {
    "B": (4, [[(0, 0), (0, 6), (4 - C, 6), (4, 6 - C), (4, 3 + C), (4 - C, 3), (4, 3 - C), (4, C), (4 - C, 0), (0, 0)], [(0, 3), (4 - C, 3)]]),
    "F": (3.6, [[(3.6, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]]),
    "G": (4, [[(4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, C), (C, 0), (4 - C, 0), (4, C), (4, 2.8), (2.2, 2.8)]]),
    "H": (4, [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]]),
    "K": (4, [[(0, 0), (0, 6)], [(4, 6), (0, 2.6)], [(1.4, 3.8), (4, 0)]]),
    "Y": (4, [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]]),
    "6": (4, [[(4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, C), (C, 0), (4 - C, 0), (4, C), (4, 3.4 - C), (4 - C, 3.4), (0, 3.4)]]),
    "9": (4, [[(0, C), (C, 0), (4 - C, 0), (4, C), (4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, 2.6 + C), (C, 2.6), (4, 2.6)]]),
    "Á": (4, _A + [[(1.6, 7.3), (2.6, 8.3)]]),
    "Ú": (4, [_U, [(1.6, 7.3), (2.6, 8.3)]]),
    ".": (.4, [[(0, 0), (.4, 0)]]),
}
for _letter, _shape in GLYPHS.items():
    kit.GLYPHS.setdefault(_letter, _shape)


def colours():
    """Add the extra swatches and build the atlas without touching the shared file."""
    for name, value in EXTRA.items():
        if name not in kit.PALETTE:
            kit.PALETTE[name] = value
            kit.NAMES.append(name)
    assert len(kit.NAMES) <= kit.GRID ** 2
    keep = kit.MODELS
    with tempfile.TemporaryDirectory() as kit.MODELS:
        kit.materials()
    kit.MODELS = keep


# -- geometry -----------------------------------------------------------------
def P(w, l, z):
    """Half-width, distance forward, height."""
    return Vector((w, -l, z))


def ids(*names):
    return {kit.NAMES.index(n) for n in names}


def side_poly(points):
    return [(-l, z) for l, z in points]


def box2d(l0, l1, z0, z1):
    return side_poly([(l0, z0), (l1, z0), (l1, z1), (l0, z1)])


def circle(cx, cz, r, n=14):
    return side_poly([(cx + r * math.cos(math.tau * (i + .5) / n), cz + r * math.sin(math.tau * (i + .5) / n)) for i in range(n)])


def band(a, b, width):
    """Thin rectangle along a line, for grooves and strips."""
    a, b = Vector((*a, 0)), Vector((*b, 0))
    d = (b - a).normalized()
    n = Vector((-d.y, d.x, 0)) * width / 2
    return [tuple(p.xy) for p in (a - n, b - n, b + n, a + n)]


def strip(a, b, width):
    return side_poly(band(a, b, width))


def inset2d(outline, d):
    """Shrink a convex outline by d."""
    pts = [Vector((*p, 0)) for p in outline]
    area = sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1]))
    s = 1 if area > 0 else -1
    lines = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        t = (b - a).normalized()
        lines.append((a + Vector((-t.y, t.x, 0)) * d * s, t))
    out = []
    for (p, t), (q, r) in zip(lines[-1:] + lines[:-1], lines):
        k = (q - p).cross(r).z / t.cross(r).z
        x = p + t * k
        out.append((x.x, x.y))
    return out


def holds(outline, y, z):
    """True when (y, z) lies inside a convex outline."""
    signs = [(b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (y - a[0]) for a, b in zip(outline, outline[1:] + outline[:1])]
    return all(s >= 0 for s in signs) or all(s <= 0 for s in signs)


def rod(part, path, r, color, sides=5, closed=False, caps=(True, True)):
    """Round bar along a polyline."""
    path = [V(q) for q in path]
    runs = [(b - a).normalized() for a, b in zip(path, path[1:])]
    up = max((V((0, 0, 1)), V((0, 1, 0)), V((1, 0, 0))), key=lambda axis: min(d.cross(axis).length for d in runs))
    ring = [(r * math.cos(math.tau * (i + .5) / sides), r * math.sin(math.tau * (i + .5) / sides)) for i in range(sides)]
    return part.sweep(ring, path, color, up=up, closed=closed, caps=caps)


def quad(part, place, w, h, color, u=0.0, v=0.0, lift=0.0, slot=0):
    return part.face([place @ V((u + a * w / 2, v + b * h / 2, lift)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], color, slot)


def fascia(station, bulge):
    """Close one end of the shell with a grid that reuses the station's points."""
    side, lip = station[:5], station[4:]
    rows = []
    for r, corner in enumerate(side):
        row = []
        for top in lip:
            if r == 4:
                row.append(P(*top))
                continue
            t = 1 - top[0] / lip[0][0]
            row.append(P(corner[0] * (1 - t), corner[1] + (top[1] - lip[0][1]) + (bulge[r] * min(1, t * 2.2)), corner[2]))
        rows.append(row)
    return rows


def pane(part, faces, outline, axis, inward, rim=.032, border="rubber", shines=(), step=.014):
    """Cut a window: a rubber frame, sunk by `step`, around a deeper sheet of glass."""
    hole = part.cut(faces, outline, axis)
    if step:
        hole, _ = part.sink(hole, Vector(inward) * step, border)
    part.paint(hole, border)
    glass = part.cut(hole, inset2d(outline, rim), axis)
    glass, _ = part.sink(glass, Vector(inward) * (.024 - step), border if step else "ink")
    part.paint(glass, "glass", GLASS)
    for shine in shines:
        part.paint(part.cut(glass, shine, axis), "glass_lt", GLASS)
        glass = part.rest
    return glass


def lift_out(body, faces, inward, rim, lining):
    """Move faces into a part of their own; both raw edges get a wall `inward`
    deep and the piece an inner skin, so that it is closed when it swings."""
    bm, inward = body.bm, Vector(inward)
    chosen = set(faces)
    border = {e for f in faces for e in f.edges if any(g not in chosen for g in e.link_faces)}
    table, piece = {}, Part()
    for f in faces:
        for v in f.verts:
            if v not in table:
                table[v] = piece.bm.verts.new(v.co)
    made = {f: piece.bm.faces.new([table[v] for v in f.verts]) for f in faces}
    for f, fresh in made.items():
        piece.paint([fresh], kit.NAMES[f[body.color]], f.material_index)
    # Skin: whatever faces out and is not the bottom of a window.
    skin = {f for f in faces if f.material_index != GLASS and abs(f.normal.dot(inward.normalized())) > .25}

    def wall(part, a, b, depth, color):
        part.face([b, a, a + depth, b + depth], color)

    for f in skin:
        piece.face([v.co + inward for v in reversed(f.verts)], lining)
        for loop in f.loops:
            other = [g for g in loop.edge.link_faces if g is not f]
            if loop.edge not in border and other and other[0] not in skin:
                a, b = loop.vert.co + inward, loop.link_loop_next.vert.co + inward
                wall(piece, b, a, -inward * .62, lining)
    kept = []
    for e in border:
        for f in e.link_faces:
            loop = next(l for l in f.loops if l.edge == e)
            ends = (loop.vert.co.copy(), loop.link_loop_next.vert.co.copy())
            if f in chosen:
                wall(piece, *ends, inward, rim)
            else:
                kept.append(ends)
    kit.bmesh.ops.delete(bm, geom=list(faces), context="FACES")
    for ends in kept:
        wall(body, *ends, inward, rim)
    return piece


# Which way the glass is set back in each kind of window.
RECESS = {"side": (-1, 0, -.2), "front": (0, .8, -.6), "rear": (0, -.9, -.3)}


class Shell(Part):
    """Half a car body, x > 0. Each station is a ring of nine points (half
    width, forward, height) that runs sill, rocker, crease, shoulder, belt,
    rail, edge, mid, centre. Cut and paint it first, mirror it last."""

    def __init__(self, stations, paint, nose=(0, .02, .03, .015), tail=(0, -.02, -.03, -.01)):
        super().__init__()
        self.base, self.dark, self.light = paint
        self.stations, self.nose, self.tail = stations, nose, tail
        self.loft([[P(*p) for p in s] for s in stations], self.base, closed=False)
        self.loft(fascia(stations[-1], nose), self.base, closed=False)
        self.loft(fascia(stations[0], tail), self.base, closed=False)
        self.weld(dist=1e-4)
        # Planar facets let every later cut dissolve cleanly.
        kit.bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:], quad_method="SHORT_EDGE")
        # The open bottom would confuse the normal solver, so orient by hand.
        self.bm.normal_update()
        for f in self.bm.faces:
            c = f.calc_center_median()
            if f.normal.dot(c - Vector((0, c.y * .75, .7))) < 0:
                f.normal_flip()
        self.bm.normal_update()

    # -- choosing faces ---------------------------------------------------
    def pick(self, faces, z0, z1, painted=True):
        plain = kit.NAMES.index(self.base)
        return [f for f in self.bm.faces if f.is_valid and f.material_index == 0 and faces(f.normal)
                and z0 < f.calc_center_median().z < z1 and (not painted or f[self.color] == plain)]

    def side(self, z0=0, z1=3, painted=True):
        return self.pick(lambda n: n.x > .55, z0, z1, painted)

    def front(self, z0=0, z1=3, painted=True):
        return self.pick(lambda n: n.y < -.35 and n.x < .75, z0, z1, painted)

    def rear(self, z0=0, z1=3, painted=True):
        return self.pick(lambda n: n.y > .35 and n.x < .75, z0, z1, painted)

    def top(self, l0, l1, z0=0, z1=3):
        return [f for f in self.pick(lambda n: n.z > .6, z0, z1) if l0 < -f.calc_center_median().y < l1]

    # -- cutting ----------------------------------------------------------
    def side_window(self, outline, shines=(), rim=.026):
        belt = min(z for _, z in outline)
        pane(self, self.side(belt - .06, 3), outline, "X", RECESS["side"], rim=rim, shines=shines, step=0)

    def windscreen(self, outline, shines=(), rim=.030):
        pane(self, self.front(outline[1][1] + .02, 3), outline, "Y", RECESS["front"], rim=rim, shines=shines, step=0)

    def backlight(self, outline, shines=(), rim=.030):
        pane(self, self.rear(outline[1][1] - .05, 3), outline, "Y", RECESS["rear"], rim=rim, shines=shines, step=0)

    def arches(self, axles, hub, r, lip=.035, inner=.44):
        """Raised lips, then the openings with their liners."""
        for l in axles:
            ring = circle(l, hub, r, 13)
            edge = self.cut(self.side(.1, hub + r + .45), circle(l, hub, r + lip, 13), "X")
            self.cut(edge, ring, "X")
            self.sink(self.rest, (.014, 0, 0), self.dark)
            hole = [f for f in self.bm.faces if f[self.mark] == 1]
            low = min(v.co.z for f in hole for v in f.verts)
            skin = [v.co.copy() for v in {v for f in hole for v in f.verts}]
            kit.bmesh.ops.delete(self.bm, geom=hole, context="FACES")
            # Clip the ring at the sill, where the body ends.
            pts = []
            for (y0, z0), (y1, z1) in zip(ring, ring[1:] + ring[:1]):
                if z0 >= low:
                    pts.append((y0, z0))
                if (z0 < low) != (z1 < low):
                    k = (low - z0) / (z1 - z0)
                    pts.append((y0 + (y1 - y0) * k, low))
            near = lambda y, z: min(skin, key=lambda c: (c.y - y) ** 2 + (c.z - z) ** 2).x
            outer = [V((near(y, z) + .013, y, z)) for y, z in pts]
            for a, b in zip(outer, outer[1:] + outer[:1]):
                if max(a.z, b.z) > low + 1e-4:
                    face = self.face([a, b, V((inner, b.y, b.z)), V((inner, a.y, a.z))], "rubber")
                    face.normal_update()
                    if face.normal.dot(V((0, -l, hub)) - face.calc_center_median()) < 0:
                        face.normal_flip()
            back = self.face([V((inner, y, z)) for y, z in pts], "rubber")
            back.normal_update()
            if back.normal.x < 0:
                back.normal_flip()

    def grooves(self, lines, width=.012, z=(.2, 1.3)):
        """Shut lines on the flank, given as (forward, height) pairs."""
        for a, b in lines:
            self.paint(self.cut(self.side(*z), strip(a, b, width), "X"), "ink")

    def moulding(self, a, b, width, color="plastic", out=.016, crown=None):
        moved, _ = self.sink(self.cut(self.side(.2, 1.2), strip(a, b, width), "X"), (out, 0, 0), color)
        self.paint(moved, crown or color)

    def lamp(self, outline, flank, end, z, color, accents=(), out=.012):
        """Lamp round a corner: one cut from the end, one from the flank."""
        faces = self.front(*z) if end < 0 else self.rear(*z)
        lens = self.cut(faces, outline, "Y")
        if flank:
            lens += self.cut([f for f in self.side(z[0] - .1, z[1] + .1) if f.calc_center_median().y * end > 0], side_poly(flank), "X")
        moved, _ = self.sink([f for f in lens if f.is_valid], (out / 2, out * end, 0), "rubber")
        self.paint(moved, color)
        for shape, accent in accents:
            self.paint(self.cut([f for f in moved if f.is_valid], shape, "Y"), accent)
            moved = [f for f in self.bm.faces if f[self.mark] in (1, 2)]
        return moved

    def clean_seam(self):
        """Drop the walls that the cutter left on the mirror plane."""
        walls = [f for f in self.bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts)]
        kit.bmesh.ops.delete(self.bm, geom=walls, context="FACES")
        self.tidy(self.bm.faces[:], 5)

    def line_roof(self, z=.97, color="stone_lt"):
        """Inner skin for pillars, window frames and roof, seen through the glass.
        For the mirrored body, once the doors are out."""
        wanted, frame_color = ids(self.base, "rubber"), kit.NAMES.index("rubber")
        inner = lambda p: V((p.x * .955, p.y * .965, z - .015 + (p.z - z + .015) * .955 - .004))
        skin = [f for f in self.bm.faces if f[self.color] in wanted and f.calc_center_median().z > z and f.material_index == 0]
        chosen, sheets = set(skin), []
        for f in skin:
            edging = f[self.color] == frame_color
            sheets.append(([inner(v.co) for v in reversed(f.verts)], "plastic" if edging else color, None))
            for loop in f.loops if edging else ():
                other = [g for g in loop.edge.link_faces if g not in chosen]
                if not other:
                    continue
                # From the edge of the glass, behind the recess, to this skin.
                a, b = (p.co.copy() for p in loop.edge.verts)
                deep = V(RECESS["side" if abs(f.normal.x) > .55 else "front" if f.normal.y < 0 else "rear"]) * .024
                if deep.x * f.normal.x > 0:
                    deep.x = -deep.x
                sheets.append(([a + deep, b + deep, inner(b), inner(a)], "plastic", other[0].normal.copy()))
        for ring, tint, facing in sheets:
            face = self.face(ring, tint)
            face.normal_update()
            if facing and face.normal.dot(facing) < 0:
                face.normal_flip()

    def take_door(self, sign, outlines, depth=.055):
        """Move the door inside the outlines (side_poly) out of the mirrored body."""
        def inside(f):
            c = f.calc_center_median()
            return c.x * sign > .5 and any(holds(o, c.y, c.z) for o in outlines)
        return lift_out(self, [f for f in self.bm.faces if inside(f)], (-depth * sign, 0, 0), self.dark, "plastic")


# -- parts --------------------------------------------------------------------
def bumper(part, station, sign, bulge, profile, colors, corner=.20, ink=(), tuck=1.0):
    """Chunky bumper along the plan curve of the nose (sign 1) or tail (-1).
    Half of it; `ink` lists profile strips that turn black in the middle and
    `tuck` scales how far its end stands out from the flank."""
    base = [v.copy() for v in fascia(station, bulge)[1]]
    path = [Vector((base[0].x + .068, base[0].y + sign * corner, 0))] + [Vector((p.x, p.y, 0)) for p in base]
    path.append(Vector((-path[-2].x, path[-2].y, 0)))
    rings = []
    for i, p in enumerate(path[:-1]):
        before = (p - path[i - 1]).normalized() if i else (path[1] - p).normalized()
        after = (path[i + 1] - p).normalized()
        d = (before + after).normalized()
        out = Vector((d.y, -d.x, 0)) * (1 if sign < 0 else -1)
        if out.y * -sign < -.05 and out.x < 0:
            out.negate()
        k = 1 / max(.6, math.sqrt((1 + before.dot(after)) / 2))
        if i == len(path) - 2:
            out, k = Vector((0, -sign, 0)), 1
        if i == 0:
            k *= tuck
        rings.append([Vector((p.x + out.x * o * k, p.y + out.y * o * k, z)) for o, z in profile])
    faces = part.loft(rings, colors[0], colors=lambda i, j: "ink" if i >= 3 and j in ink else colors[j], closed=False)
    faces.append(part.face(rings[0], colors[0]))
    part.weld(list({p for f in faces for p in f.verts}))
    part.outward(faces)
    if max(faces, key=lambda f: abs(f.normal.y)).normal.y * -sign < 0:
        kit.bmesh.ops.reverse_faces(part.bm, faces=faces)
    return path[-2].y - sign * max(o for o, _ in profile)


def plate(part, place, words, color="plate", w=.33, h=.155, city=False):
    """Number plate standing on a frame matrix: dark slab, field and letters."""
    part.box((w, h, .014), place @ V((0, 0, 0)), "ink", turn=place.to_3x3())
    quad(part, place, w - .014, h - .014, color, lift=.0100)
    # Tall narrow letters, squeezed to fill the plate.
    tall = h * .56
    cells = sum(kit.GLYPHS[c][0] + 2.3 for c in words) - 2.3
    squeeze = (w * .86) / (cells * tall / 7.3)
    text(part, words, tall, place @ Matrix.Translation((0, h * .10, 0)) @ Matrix.Diagonal((squeeze, 1, 1, 1)), "ink", lift=.0130, weight=1.3, gap=1.0)
    if city:
        text(part, "BOGOTÁ", h * .16, place @ Matrix.Translation((0, -h * .34, 0)), "ink", lift=.0130, weight=1.3, gap=1.6)
    else:
        quad(part, place, w * .34, h * .055, "ink", v=-h * .33, lift=.0130)


def wheel(r, width, rim="cover", sides=13):
    """Wheel on the X axis, outside towards +X, with a flat on the ground."""
    part = Part()
    sides = 15 if rim == "alloy" else sides
    R, w = r / math.cos(math.pi / sides), width / 2
    part.lathe([(R, -w), (R, w * .62), (R - .026, w), (.67 * r, w)], sides, color="rubber", axis="X", colors=["ink", "rubber", "plastic"], caps=(True, False))
    if rim == "alloy":
        ring = lambda radius, x: [Vector((x, radius * math.sin(math.tau * (s + .5) / 15), -radius * math.cos(math.tau * (s + .5) / 15))) for s in range(15)]
        faces = part.loft([ring(.67 * r, w), ring(.58 * r, w * .82), ring(.22 * r, w * .95), ring(.13 * r, w * 1.12)], "chrome", caps=(False, True))
        part.bm.normal_update()
        for f in faces:
            if f.is_valid and f.normal.x < 0:
                f.normal_flip()
        holes = [f for f in faces if f.is_valid and len(f.verts) == 4 and .30 * r < Vector(f.calc_center_median()).yz.length < .50 * r]
        holes.sort(key=lambda f: math.atan2(f.calc_center_median().y, -f.calc_center_median().z))
        moved, _ = part.sink([f for i, f in enumerate(holes) if i % 3 != 0], (-w * .4, 0, 0), "chrome_dk")
        part.paint(moved, "ink")
    else:
        plain, dark, hub = {"cover": ("chrome", "chrome_dk", "chrome"), "steel": ("steel_dk", "plastic", "steel")}[rim]
        ring = lambda radius, x: [Vector((x, radius * math.sin(math.tau * (s + .5) / sides), -radius * math.cos(math.tau * (s + .5) / sides))) for s in range(sides)]
        faces = part.loft([ring(.67 * r, w), ring(.57 * r, w * .72), ring(.40 * r, w * .78), ring(.24 * r, w * 1.04)], hub, caps=(False, True),
                          colors=lambda i, j: plain if i == 0 else "ink" if i == 1 and j % 2 else dark if i == 1 else hub)
        part.bm.normal_update()
        for f in faces:
            if f.is_valid and f.normal.x < 0:
                f.normal_flip()
    return part


def wing_mirror(part, at, color="plastic"):
    """Left door mirror on a stub; `at` is the foot of the stub on the door."""
    x, y, z = at
    ring = lambda k, dy: [(x + .185 + u * k, y + dy, z + .062 + v * k) for u, v in ((-.055, -.062), (.055, -.055), (.072, .012), (.040, .066), (-.050, .062), (-.070, 0))]
    part.loft([ring(1, .06), ring(1.02, -.005), ring(.62, -.060)], color)
    part.face([V((x + .185 + u * .84, y + .0640, z + .062 + v * .84)) for u, v in ((-.055, -.062), (.055, -.055), (.072, .012), (.040, .066), (-.050, .062), (-.070, 0))][::-1], "chrome")
    part.sweep([(-.022, -.018), (.022, -.018), (.022, .018), (-.022, .018)], [(x - .03, y - .020, z), (x + .06, y, z + .012), (x + .15, y + .010, z + .035)], color)


def handle(part, x, l, z, color="ink"):
    part.box((.026, .155, .036), (x, -l, z), color, taper=(1, .8))


def wiper(part, station, roof, x0, x1):
    """Arm and blade lying on the windscreen between the cowl and roof rings."""
    base, top = [station[k] for k in (8, 7, 6)], [roof[k] for k in (8, 7, 6)]
    n = (P(*top[0]) - P(*base[0])).cross(V((1, 0, 0))).normalized()
    if n.z < 0:
        n.negate()

    def on(x, t, lift=.012):
        i = 0 if abs(x) < base[1][0] else 1
        def at(curve):
            (w0, l0, z0), (w1, l1, z1) = curve[i], curve[i + 1]
            k = (abs(x) - w0) / (w1 - w0)
            return V((x, -(l0 + (l1 - l0) * k), z0 + (z1 - z0) * k))
        return at(base).lerp(at(top), t) + n * lift

    span = x1 - x0
    part.sweep([(-.011, -.006), (.011, -.006), (.011, .008), (-.011, .008)], [on(x0, -.03), on(x0 + span * .45, .085, .022), on(x1, .16, .016)], "ink")
    a, b = on(x0 + span * .30, .085, .006), on(x1 - .02, .20, .006)
    part.sweep([(-.007, -.006), (.007, -.006), (.007, .008), (-.007, .008)], [a, b], "rubber")


def tricolour(part, at, size=.034):
    """Pennant that hangs from the mirror, seen from both sides."""
    x, y, z = at
    for i, color in enumerate(("yellow_lt", "wall_blue", "red_light")):
        top, half = z - i * size * .65, size * (1 - i * .30)
        low, less = top - size * .65, half - size * .30
        part.face([(x - half, y, top), (x - less, y, low), (x + less, y, low), (x + half, y, top)], color)
        part.face([(x - half, y + .001, top), (x + half, y + .001, top), (x + less, y + .001, low), (x - less, y + .001, low)], color)


def interior(part, half, dash, cowl, front, back, floor=.40, lift=-.025, roof=1.41, seats=("cover", "cover_dk"), rear=("seat", "seat_dk")):
    """Floor, dashboard, wheel, front seats and bench. Every place is given as
    the distance forward: `dash` its inner edge, `cowl` where it meets the glass,
    `front` and `back` the seats. `lift` raises everything above the floor."""
    end = back - .36
    part.box((2 * half, dash + .40 - end, .05), (0, -(dash + .40 + end) / 2, floor), "seat_dk")
    outline = [(dash, .93), (dash + .36, .93), (cowl, .915), (dash + .36, floor), (dash + .27, floor), (dash + .22, .68), (dash + .02, .74)]
    part.prism([(l, z + (lift if z > floor else 0)) for l, z in outline], 2 * half, Matrix.Translation((half, 0, 0)) @ Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), "plastic")
    lean = Matrix.Rotation(math.radians(-14), 3, "X")
    for x in (half / 2, -half / 2):
        part.box((.46, .46, .76 + lift - floor), (x, -front, (.76 + lift + floor) / 2), seats[0], taper=(.94, .96))
        part.box((.46, .13, .56), (x, -front + .30, .97 + lift), seats[0], turn=lean, taper=(.86, .7))
        part.box((.25, .09, .15), (x, -front + .385, 1.315 + lift), seats[1], turn=lean)
    part.box((2 * half - .10, .46, .76 + lift - floor), (0, -back, (.76 + lift + floor) / 2), rear[0])
    part.box((2 * half - .10, .13, .50), (0, -back + .29, .94 + lift), rear[1], turn=Matrix.Rotation(math.radians(-16), 3, "X"), taper=(.94, .8))
    # Flank below the glass, behind the front doors.
    for s in (1, -1):
        part.box((.02, front - .16 - end, 1.01 + lift - floor), (s * (half - .005), -(front - .16 + end) / 2, (1.01 + lift + floor) / 2), "plastic")
    # Steering wheel on the driver's (left) side.
    ring = [Vector((.17 * math.cos(math.tau * i / 10), .17 * math.sin(math.tau * i / 10), 0)) for i in range(10)]
    faces = part.sweep([(-.013, -.013), (.013, -.013), (.013, .013), (-.013, .013)], ring, "ink", closed=True)
    faces += part.box((.30, .045, .02), (0, 0, 0), "ink")
    part.move(faces, Matrix.Translation((half / 2, -dash + .08, .99 + lift)) @ Matrix.Rotation(math.radians(-62), 4, "X"))
    part.sweep([(-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02)], [(half / 2, -dash + .08, .985 + lift), (half / 2, -dash - .10, .86 + lift)], "ink")
    part.box((.20, .03, .055), (0, -dash + .20, roof), "ink")


def assemble(name, body, doors, wheels, extra=()):
    """Root empty, body, hinged pieces and wheels, in that order.
    `doors`: (label, part, hinge, axis, degrees); `wheels`: (label, part, place)."""
    root = kit.empty(name)
    objects = [root, body.finish(f"{name}_body", root)]
    for label, part, hinge, axis, angle in doors:
        obj = part.finish(f"{name}_{label}", root, at=hinge)
        obj.rotation_euler["XYZ".index(axis)] = math.radians(angle)
        objects.append(obj)
    for label, part, place in wheels:
        obj = part.finish(f"{name}_wheel_{label}", root)
        obj.location = place
        if place[0] < 0:
            obj.rotation_euler = (0, 0, math.pi)
        objects.append(obj)
    return objects + list(extra)


def four_wheels(maker, track, front, rear, hub):
    return [(f"{'front' if l == front else 'rear'}_{'left' if s > 0 else 'right'}", maker(), (s * track, -l, hub)) for l in (front, rear) for s in (1, -1)]


# -- running a vehicle script ---------------------------------------------------
def look(folder, name, views, wanted, size=(720, 450), samples=16):
    kit.stage()
    for view in wanted:
        kit.shoot(os.path.join(folder, f"{name}_{view}.png"), *views[view], size=size, samples=samples)


def deliver(name, objects):
    """Save and export one vehicle; prints what went out."""
    print("STATS", name, *kit.stats(objects))
    kit.save_blend(name)
    print("EXPORT", kit.export(name, objects))


# -- previews -------------------------------------------------------------------
# name: (models as (file, position, turn, *(node, axis, degrees)), eye, target, lens, size)
SHOTS = {
    "taxi": ([("taxi", (0, 0, 0), 0)], (3.7, -4.7, 1.75), (0, .02, .74), 50, (1280, 800)),
    "bus_azul": ([("bus_azul", (0, 0, 0), 0, ("bus_azul_door_front_a", "Z", 90), ("bus_azul_door_front_b", "Z", -90)),
                  ("buseta_azul_centro", (6.6, -.8, 0), 0)], (-7.0, -17.0, 1.75), (-1.7, -8.5, 1.62), 47, (1600, 800)),
    "motos": ([("moto", (-2.15, .1, 0), -52), ("moto_domicilios", (.05, .1, 0), -52, ("moto_box_lid", "X", 95)), ("bicicleta", (2.15, .15, 0), -52), ("casco", (-1.0, -1.05, 0), -20)],
              (.4, -6.8, 1.75), (-.02, 0, .72), 39, (1600, 720)),
    "carros": ([("sedan", (-4.3, .9, 0), 138, ("sedan_boot", "X", 72)), ("compacto", (.1, 0, 0), -48, ("compacto_door_left", "Z", -62)), ("camioneta", (4.6, 1.2, 0), -132)],
               (.3, -13.6, 2.9), (.1, .4, .80), 34, (1760, 640)),
    "vehiculos": ([("bus_azul_centro", (-9.4, 3.2, 0), 0), ("buseta_azul", (-5.7, 1.7, 0), 0), ("camioneta", (-2.7, .75, 0), 0), ("sedan", (-.25, .4, 0), 0), ("taxi", (2.0, .05, 0), 0),
                   ("compacto", (4.2, .05, 0), 0), ("moto", (5.95, -.65, 0), 0), ("moto_domicilios", (7.05, -.65, 0), 0), ("bicicleta", (8.05, -.70, 0), 0), ("casco", (8.75, -1.3, 0), 0), ("padre", (9.35, -1.0, 0), 0)],
                  (.6, -20.5, 2.6), (-.55, 0, 1.35), 33, (1920, 560)),
}


def main():
    import preview
    for name in kit.args() or SHOTS:
        kit.reset()
        models, eye, target, lens, size = SHOTS[name]
        for model in models:
            preview.load(*model[:3])
            for node, axis, degrees in model[3:]:   # hinged pieces shown open
                kit.bpy.data.objects[node].rotation_mode = "XYZ"
                kit.bpy.data.objects[node].rotation_euler["XYZ".index(axis)] += math.radians(degrees)
        kit.stage()
        kit.bpy.data.objects["sun"].data.energy = 4.6
        kit.shoot(os.path.join(kit.PREVIEWS, f"{name}.png"), eye, target, lens, size, 48)
        print("SHOT", name)


if __name__ == "__main__":
    main()
