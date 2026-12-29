"""Blue neighbourhood bus of Bogotá and its short sister, the buseta.

One script, two sizes: `SIZES` holds the measures and `build` makes either one.
No operator, brand or logo; the number code is invented. The player walks in:
real steps, a clear aisle and doors on the right side, two leaves each, that
swing outwards around their outer edge.

Run: Blender --background --factory-startup --python bus_azul.py -- [NAME...]
     ... -- look DIR NAME VIEW... [open]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit
from kit import GLASS, GLOW, Part, frame, text
import vehiculos as v
from vehiculos import P, fascia, ids, rod

v.colours()
V = Vector
BLUE, DARK, LIGHT = "bus_blue", "bus_blue_dk", "bus_blue_lt"
WALL = .06                      # thickness of the flanks
SILL, WELL = .30, .57           # height and depth of the way in

# Lengths are measured forward from the middle of the bus. Doors are on the
# right; `rows` lists the seats of each flank, `pair` how many abreast.
SIZES = {
    "bus_azul": dict(
        half=1.25, front=5.0, rear=-5.0, side=2.60, roof=3.09, floor=.84, rake=0.0, tyre=.48, axles=(2.42, -2.92),
        doors={"front": (3.14, 4.24), "rear": (-.62, .58)},
        right=[(1.90, 3.02), (.72, 1.80), (-1.82, -.76), (-2.98, -1.92), (-4.14, -3.08)],
        left=[(3.18, 4.20), (2.04, 3.08), (.90, 1.94), (-.24, .80), (-1.38, -.34), (-2.52, -1.48), (-3.66, -2.62), (-4.52, -3.76)],
        rows={1: (2.52, [2.42, 1.62, .82, .02, -.78, -1.58, -2.38, -3.18, -3.98]), -1: (2, [2.42, 1.62, .90, -1.12, -1.92, -2.72, -3.52, -4.26])},
        code="ZP4-2157", plate="ZPL 215"),
    "buseta_azul": dict(
        half=1.08, front=3.50, rear=-3.50, side=2.54, roof=3.03, floor=.80, rake=.16, tyre=.41, axles=(2.22, -1.42),
        doors={"front": (.56, 1.58), "rear": (-3.04, -2.06)},
        right=[(1.74, 2.56), (-.42, .42), (-1.34, -.52), (-1.98, -1.44)],
        left=[(1.74, 2.56), (.72, 1.62), (-.28, .62), (-1.28, -.38), (-2.28, -1.38), (-3.10, -2.38)],
        rows={1: (2, [.98, .22, -.54, -1.30, -2.06, -2.82]), -1: (1, [.24, -.50, -1.24])},
        code="ZP7-0364", plate="ZPL 036"),
}


# -- walls --------------------------------------------------------------------
def board(part, place, u, z, holes, depth, front, back, rim="ink", back_from=None, front_holes=(), back_holes=()):
    """Flat wall with rectangular holes, closed all round the holes.

    `u` and `z` are the extents on the frame `place`; `front` lists (from, colour)
    bands upwards. `front_holes` and `back_holes` pierce only that skin.
    """
    def skin(cuts, levels, n, colour, facing):
        us = sorted({u[0], u[1]} | {e for h in cuts for e in h[:2] if u[0] < e < u[1]})
        zs = sorted(set(levels) | {e for h in cuts for e in h[2:] if levels[0] < e < levels[-1]})
        for z0, z1 in zip(zs, zs[1:]):
            start = None
            for a, b in list(zip(us, us[1:])) + [(None, None)]:
                solid = a is not None and not any(h[0] < (a + b) / 2 < h[1] and h[2] < (z0 + z1) / 2 < h[3] for h in cuts)
                if solid and start is None:
                    start = a
                if not solid and start is not None:
                    end = a if a is not None else us[-1]
                    points = [V((start, z0, n)), V((end, z0, n)), V((end, z1, n)), V((start, z1, n))]
                    part.face([place @ p for p in (points if facing > 0 else points[::-1])], colour((z0 + z1) / 2))
                    start = None

    paint = lambda height: next(c for start, c in reversed(front) if height > start)
    skin(list(holes) + list(front_holes), sorted({z[0], z[1]} | {b for b, _ in front if z[0] < b < z[1]}), 0, paint, 1)
    if back:
        skin(list(holes) + list(back_holes), [back_from or z[0], z[1]], -depth, lambda _: back, -1)
    for a, b, low, high in holes:
        loop = [(a, low), (b, low), (b, high), (a, high)]
        for (u0, z0), (u1, z1) in zip(loop, loop[1:] + loop[:1]):
            if z0 == z1 and z0 <= z[0]:
                continue
            part.face([place @ V(p) for p in ((u0, z0, 0), (u1, z1, 0), (u1, z1, -depth), (u0, z0, -depth))], rim)


def glazing(part, place, hole, sunk=.014, rim=.034, glint=.14, bar=None):
    """Rubber frame and glass inside a hole of a board; `bar` splits the top."""
    a, b, low, high = hole
    outer = [(a, low), (b, low), (b, high), (a, high)]
    inner = [(a + rim, low + rim), (b - rim, low + rim), (b - rim, high - rim), (a + rim, high - rim)]
    at = lambda p, n: place @ V((p[0], p[1], n))
    for i in range(4):
        k = (i + 1) % 4
        part.face([at(outer[i], -sunk), at(outer[k], -sunk), at(inner[k], -sunk), at(inner[i], -sunk)], "rubber")
        part.face([at(outer[k], -sunk - .022), at(outer[i], -sunk - .022), at(inner[i], -sunk - .022), at(inner[k], -sunk - .022)], "rubber")
        part.face([at(inner[i], -sunk), at(inner[k], -sunk), at(inner[k], -sunk - .022), at(inner[i], -sunk - .022)], "ink")
    (x0, z0), (x1, z1) = inner[0], inner[2]
    tall, start = (z1 - z0) * .36, x0 + (x1 - x0) * .10
    lean = [(x0, x0), (start, min(start + tall, x1)), (start + glint, min(start + tall + glint, x1)), (x1, x1)]
    n = -sunk - .010
    for i, color in enumerate(("glass", "glass_lt", "glass")):
        part.face([at((lean[i][0], z0), n), at((lean[i + 1][0], z0), n), at((lean[i + 1][1], z1), n), at((lean[i][1], z1), n)], color, GLASS)
    if bar:
        part.box((x1 - x0, .034, .020), place @ V(((x0 + x1) / 2, bar, -sunk - .006)), "rubber", turn=place.to_3x3())


def flank_frame(s, half):
    """Frame of a flank: `s` 1 for the left, -1 for the right. u is -s * l."""
    return frame((s * half, 0, 0), (0, s, 0), (0, 0, 1))


def span(s, a, b):
    return (-s * b, -s * a) if s > 0 else (a, b)


def arch(part, s, half, l, hub, r, box, inner):
    """Panel with a round opening, a raised lip and the liner of the wheel."""
    at = lambda dl, z, x=0.0: V((s * (half + x), -(l + dl), z))
    w, top = box
    first = math.asin((SILL - hub) / r)
    count = 12
    ring = [first + (math.pi - 2 * first) * i / count for i in range(count + 1)]
    curve = [(r * math.cos(a), hub + r * math.sin(a)) for a in ring]
    lip = [((r + .045) * math.cos(a), max(SILL, hub + (r + .045) * math.sin(a))) for a in ring]
    mid = count // 2

    def add(points, color, away=None):
        f = part.face(points, color)
        f.normal_update()
        if f.normal.dot(away) < 0:
            f.normal_flip()

    out = V((s, 0, 0))
    add([at(*p) for p in [(0, top), (w, top), (w, SILL)] + curve[:mid + 1]], BLUE, out)
    add([at(*p) for p in [(0, top), (-w, top), (-w, SILL)] + curve[:mid - 1:-1]], BLUE, out)
    for i in range(count):
        add([at(*curve[i], .014), at(*curve[i + 1], .014), at(*lip[i + 1], .014), at(*lip[i], .014)], DARK, out)
        a = (ring[i] + ring[i + 1]) / 2
        away = V((0, -math.cos(a), math.sin(a)))
        add([at(*lip[i], .014), at(*lip[i + 1], .014), at(*lip[i + 1]), at(*lip[i])], DARK, away)
        add([at(*curve[i], .014), at(*curve[i + 1], .014), at(*curve[i + 1], inner - half), at(*curve[i], inner - half)], "rubber", -away)
    add([at(*p, inner - half) for p in curve], "rubber", out)


# -- outer shell --------------------------------------------------------------
def rings(z):
    """Cross-sections from the tail to the nose, sill up to the roof ridge."""
    w, F, R, S, T, k = z["half"], z["front"], z["rear"], z["side"], z["roof"], z["rake"]
    flat = lambda l: [(w, l, SILL), (w, l, .42), (w, l, 1.02), (w, l, S), (w - .04, l, T - .25), (w - .20, l, T - .09), (w - .53, l, T - .03), (.36, l, T - .01), (0, l, T)]
    corner = [(w - .05, F - .42, SILL), (w - .04, F - .40, .42), (w - .035, F - .40, 1.02), (w - .05, F - .50 - k, S), (w - .09, F - .53 - k, T - .25),
              (w - .24, F - .50 - k, T - .12), (w - .53, F - .48 - k, T - .07), (.36, F - .47 - k, T - .05), (0, F - .46 - k, T - .045)]
    nose = [(w - .20, F - .32, SILL), (w - .16, F - .26, .42), (w - .15, F - .24, 1.02), (w - .16, F - .40 - k, S), (w - .20, F - .435 - k, T - .25),
            (w - .34, F - .38 - k, T - .16), (w - .59, F - .34 - k, T - .12), (.34, F - .32 - k, T - .105), (0, F - .31 - k, T - .10)]
    tail = [(w - .09, R + .10, SILL), (w - .06, R + .08, .42), (w - .06, R + .08, 1.02), (w - .08, R + .14, S), (w - .12, R + .17, T - .25),
            (w - .26, R + .13, T - .13), (w - .55, R + .10, T - .08), (.36, R + .085, T - .06), (0, R + .08, T - .055)]
    return tail, flat(R + .30), flat(F - .72 - k), corner, nose


def hull(z):
    """Roof and both ends as a half, cut, painted and mirrored."""
    part = Part()
    bm = part.bm
    tail, back, front, corner, nose = rings(z)
    line = lambda ring: [P(*p) for p in ring]
    part.loft([line(tail), line(back)], BLUE, closed=False)
    part.loft([line(back)[3:], line(front)[3:]], BLUE, closed=False)
    part.loft([line(front), line(corner), line(nose)], BLUE, closed=False)
    part.loft(fascia(nose, (.08, .10, .11, .07)), BLUE, closed=False)
    part.loft(fascia(tail, (0, -.02, -.03, -.02)), BLUE, closed=False)
    part.weld(dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE")
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.dot(c - V((0, max(-z["front"] + 1.6, min(-z["rear"] - 1.6, c.y)), 1.7))) < 0:
            f.normal_flip()
    bm.normal_update()
    plain = ids(BLUE)

    def end(sign, z0, z1, colors=plain):
        return [f for f in bm.faces if f.is_valid and f.normal.y * sign > .35 and z0 < f.calc_center_median().z < z1 and f[part.color] in colors and f.material_index == 0]

    w, S, T = z["half"], z["side"], z["roof"]
    # Front: one black mask with the windscreen and the sign, inside a blue frame.
    mask = part.cut(end(-1, .9, T), [(-.09, 1.00), (w - .50, 1.02), (w - .24, 1.14), (w - .245, S), (w - .30, T - .22), (-.09, T - .20)], "Y")
    part.paint(mask, "ink")
    top = S - .16
    shine = lambda a, b: [(a, 1.0), (b, 1.0), (b + .44, 2.7), (a + .44, 2.7)]
    v.pane(part, end(-1, 1.0, T, ids("ink")), [(-.09, 1.20), (w - .30, 1.27), (w - .295, top), (-.09, top + .02)], "Y", (0, .9, 0), rim=.026,
           shines=[shine(.22, .36), shine(.44, .49)])
    part.paint(part.cut(end(-1, .45, 1.1), [(w - .66, .60), (w - .10, .74), (w - .04, .95), (w - .34, .90), (w - .68, .76)], "Y"), "ink")
    slot, _ = part.sink(part.cut(end(-1, .3, .6), [(-.09, .365), (w - .44, .365), (w - .50, .455), (-.09, .455)], "Y"), (0, .03, 0), "ink")
    part.paint(slot, "ink")
    # Rear: black panel round the window, louvres and lamps at the corners.
    part.paint(part.cut(end(1, 1.2, T), [(-.09, 1.50), (w - .22, 1.50), (w - .26, T - .30), (-.09, T - .28)], "Y"), "ink")
    v.pane(part, end(1, 1.2, T, ids("ink")), [(-.09, 1.78), (w - .32, 1.78), (w - .345, S - .22), (-.09, S - .22)], "Y", (0, -.9, 0), rim=.03, shines=[shine(.10, .24)])
    vent, _ = part.sink(part.cut(end(1, .4, 1.5), [(-.09, .74), (.62, .74), (.62, 1.18), (-.09, 1.18)], "Y"), (0, -.03, 0), "ink")
    part.paint(vent, "ink")
    for low, high, color in ((.70, .92, "red_light"), (.94, 1.04, "amber"), (1.06, 1.16, "lens")):
        lens, _ = part.sink(part.cut(end(1, .4, 1.5), [(w - .235, low), (w - .095, low), (w - .095, high), (w - .235, high)], "Y"), (0, .012, 0), "ink")
        part.paint(lens, color)
    # The black band runs on to the corner behind the windscreen pillar.
    side = lambda: [f for f in bm.faces if f.is_valid and f.normal.x > .75 and f[part.color] in plain and -f.calc_center_median().y > front[0][1] - .1]
    part.paint(part.cut(side(), v.box2d(front[0][1] - .1, z["front"], 1.22, S - .10), "X"), "ink")
    part.paint([f for f in bm.faces if f.normal.z > .9 and all(back[0][1] - .01 < -p.co.y < front[0][1] + .01 for p in f.verts)], "bus_grey")
    part.paint([f for f in bm.faces if f[part.color] in plain and f.calc_center_median().z < .42], DARK)
    walls = [f for f in bm.faces if all(abs(p.co.x) < 1e-4 for p in f.verts)]
    bmesh.ops.delete(bm, geom=walls, context="FACES")
    part.tidy(bm.faces[:], 2)

    # Inner skin of both ends, seen past the windows.
    lining = Part()
    floor = z["floor"]
    for f in bm.faces:
        c = f.calc_center_median()
        if f.material_index or not (-c.y > front[0][1] or -c.y < back[0][1]) or c.z < floor or f[part.color] not in ids(BLUE, "ink", "bus_grey", "rubber") or abs(f.normal.z) > .8:
            continue
        s = -1 if c.y < 0 else 1
        ring = [V((p.co.x * .95, p.co.y - s * .05, p.co.z - .09 * max(0, p.co.z - 2.4))) for p in reversed(f.verts)]
        lining.face(ring, "plastic")
        if f[part.color] in ids("rubber"):
            lining.face([p + V((0, -s * .004, 0)) for p in reversed(ring)], "plastic")
    part.add(lining)
    part.mirror()
    return part


class Skin:
    """Finds the outside of the shell, to stand things on it."""

    def __init__(self, part):
        part.bm.normal_update()
        self.tree = BVHTree.FromBMesh(part.bm)

    def hit(self, x, z, sign):
        """Distance of the end surface at (x, z); sign -1 front, 1 rear."""
        return self.tree.ray_cast(V((x, sign * 9, z)), V((0, -sign, 0)))[0]

    def place(self, x, width, z, sign, tall=.1):
        """Frame that leans on the surface across `width`, clear of its curve."""
        u = V((-sign, 0, 0))
        a, b = self.hit(x - width / 2, z, sign), self.hit(x + width / 2, z, sign)
        low, high = self.hit(x, z - tall / 2, sign), self.hit(x, z + tall / 2, sign)
        across = (b - a) if (b - a).dot(u) > 0 else (a - b)
        m = frame((a + b) / 2, across, high - low)
        n = m.to_3x3().col[2]
        spots = [self.hit(x + width * k / 8, z + tall * j / 2, sign) for k in range(-4, 5) for j in (-1, 0, 1)]
        return Matrix.Translation(n * max((p - m.translation).dot(n) for p in spots)) @ m


# -- inside -------------------------------------------------------------------
def seat(part, s, x, l, abreast, width, floor, color):
    """Seat for one or two, facing forward, with a yellow grip on the aisle."""
    wide = abreast * width
    middle = s * (x - wide / 2)
    part.box((wide - .02, .42, .09), (middle, -l, floor + .42), color, taper=(1, .94))
    part.box((.08, .30, .38), (s * (x - wide * .45), -l, floor + .19), "plastic")
    for k in range(abreast):
        at = s * (x - width * (k + .5))
        part.box((width - .035, .07, .64), (at, -l + .235, floor + .76), color, .024, turn=Matrix.Rotation(math.radians(-7), 3, "X"), taper=(.90, 1))
    edge = s * (x - wide + .035)
    rod(part, [(edge, -l + .27, floor + .92), (edge, -l + .32, floor + 1.17), (s * (x - wide + .20), -l + .32, floor + 1.17)], .014, "yellow", 4, caps=(False, False))


def well(part, z, a, b):
    """Two steps between the street and the floor, with yellow edges."""
    half, floor = z["half"], z["floor"]
    middle, edge = (SILL + floor) / 2, -(half - WELL - .05)
    outer, step = -half + .01, -(half - .32)
    tread = lambda x0, x1, h, color: part.face([V((x0, -b, h)), V((x1, -b, h)), V((x1, -a, h)), V((x0, -a, h))], color)
    riser = lambda x, z0, z1, color: part.face([V((x, -a, z0)), V((x, -b, z0)), V((x, -b, z1)), V((x, -a, z1))], color)
    for x0, x1, h in ((outer, step, SILL), (step, edge, middle)):
        tread(x0, x0 + .045, h, "yellow")
        tread(x0 + .045, x1, h, "plastic_lt")
    tread(edge, edge + .045, floor, "yellow")
    riser(step, SILL, middle, "plastic")
    riser(edge, middle, floor, "plastic")
    for l, turn in ((a, 1), (b, -1)):
        for x0, x1, low in ((outer, step, SILL), (step, edge, middle)):
            points = [V((x0, -l, low)), V((x1, -l, low)), V((x1, -l, floor)), V((x0, -l, floor))]
            part.face(points if turn > 0 else points[::-1], "bus_grey")
    part.box((.035, b - a, .05), (-half - .004, -(a + b) / 2, SILL + .005), "yellow")
    return edge


def cabin(part, z):
    """Floor, ceiling, steps, rails, seats and the driver's place."""
    half, floor, T, F, R = z["half"], z["floor"], z["roof"], z["front"], z["rear"]
    inner, end = half - WALL, F - .72 - z["rake"]
    # Floor in strips, so that the way in stays open.
    edge = 0
    for a, b in z["doors"].values():
        edge = well(part, z, a, b)
    ground = lambda x0, x1, a, b, color="plastic_lt": part.face([V((x0, -b, floor)), V((x1, -b, floor)), V((x1, -a, floor)), V((x0, -a, floor))], color)
    ahead = F - .60 - z["rake"]
    ground(edge + .045, inner, R + .28, ahead)
    part.face([V((x, -l, floor)) for x, l in ((-inner, ahead), (.34 - inner, ahead + .30), (inner - .34, ahead + .30), (inner, ahead))], "plastic_lt")
    cuts = sorted(l for door in z["doors"].values() for l in door)
    for a, b in zip([R + .28] + cuts[1::2], cuts[0::2] + [ahead]):
        ground(-inner, edge + .045, a, b)
    # Ceiling with two rows of lights.
    arc = [(inner, z["side"]), (half - .10, T - .30), (half - .30, T - .16), (.50, T - .12), (0, T - .115)]
    arc += [(-x, h) for x, h in arc[-2::-1]]
    for (x0, h0), (x1, h1) in zip(arc, arc[1:]):
        part.face([V((x1, -end, h1)), V((x1, -R - .30, h1)), V((x0, -R - .30, h0)), V((x0, -end, h0))], "plate")
    for s in (1, -1):
        for l in (F - 2.4, (F + R) / 2 - .3, R + 1.6):
            part.box((.16, 1.0, .02), (s * .44, -l, T - .130), "lens", slot=GLOW)
    # Back wall round the rear window.
    top = z["side"] - .22
    wall = frame((0, -R - .30, 0), (1, 0, 0), (0, 0, 1))
    part.face([wall @ V((x, h, 0)) for x, h in arc], "bus_grey")
    board(part, wall, (-inner, inner), (floor, z["side"]), [(-(half - .32), half - .32, 1.78, top)], .14, [(0, "bus_grey")], None, "plastic")
    # Dashboard, wheel, driver's seat and the screen behind it.
    d = F - z["rake"] * .5
    plan = [(-(half - .12), d - .76), (half - .12, d - .76), (half - .22, d - .40), (.60, d - .24), (-.60, d - .24), (-(half - .22), d - .40)]
    part.loft([[V((x, -l, h)) for x, l in plan] for h in (floor, 1.17)], "plastic")
    big = half > 1.2
    x = half - (.56 if big else .49)
    part.box((.74, .30, .30), (x, -d + .84, 1.14), "plastic", .04, taper=(.94, .7))
    ring = [V((.21 * math.cos(math.tau * i / 10), .21 * math.sin(math.tau * i / 10), 0)) for i in range(10)]
    faces = part.sweep([(-.014, -.014), (.014, -.014), (.014, .014), (-.014, .014)], ring, "ink", closed=True) + part.box((.38, .05, .02), (0, 0, 0), "ink")
    part.move(faces, Matrix.Translation((x, -d + 1.06, 1.36)) @ Matrix.Rotation(math.radians(-34), 4, "X"))
    rod(part, [(x, -d + 1.06, 1.35), (x, -d + .88, 1.18)], .025, "ink", 4)
    part.box((.50 if big else .44, .48, .12), (x, -d + 1.46, floor + .46), "seat", .03)
    part.box((.48 if big else .42, .12, .80), (x, -d + 1.74, floor + .86), "seat_dk", .03, turn=Matrix.Rotation(math.radians(-6), 3, "X"))
    part.box((.30, .30, .40), (x, -d + 1.46, floor + .20), "ink")
    screen = -d + 1.94
    part.box((half - .46, .03, .92), ((half + .34) / 2, screen, floor + .46), "bus_grey")
    sign = frame((0, -(F - .86 - z["rake"]), T - .25), (-1, 0, 0), (0, 0, 1))
    part.box((.74, .05, .17), sign.translation, "ink")
    text(part, "PARADA", .105, sign @ Matrix.Translation((0, 0, .025)), "led", slot=GLOW, weight=1.3, gap=1.4, lift=.004)
    # Yellow rails: along the ceiling, by the doors and behind the driver.
    high = T - .36
    for s in (1, -1):
        rod(part, [(s * .52, -(F - 2.0), high), (s * .52, -(R + .75), high)], .017, "yellow", 5)
        for l in (F - 2.1, (F + R) / 2, R + .9):
            rod(part, [(s * .52, -l, high), (s * .52, -l, T - .12)], .012, "yellow", 4, caps=(False, False))
        # Straps to hold on to.
        for k in range(5 if half > 1.2 else 3):
            l = F - 2.55 - k * (F - R - 3.8) / (4.6 if half > 1.2 else 2.6)
            part.box((.012, .030, .15), (s * .52, -l, high - .080), "ink")
            rod(part, [(s * .52, -l + a, high - b) for a, b in ((0, .145), (.055, .235), (-.055, .235))], .010, "yellow", 4, closed=True)
    rod(part, [(.37, screen, floor), (.37, screen, T - .12)], .018, "yellow", 5, caps=(False, False))
    for a, b in z["doors"].values():
        for l, way in ((a - .035, -1), (b + .035, 1)):
            rod(part, [(edge + .02, -l, floor), (edge + .02, -l, T - .13)], .018, "yellow", 5, caps=(False, False))
            part.box((inner + edge - .02, .025, .72), (-(inner - edge - .02) / 2 + .01, -l, floor + .40), "bus_grey")
            rod(part, [(edge + .02, -l, floor + .86), (-inner, -l, floor + .86)], .014, "yellow", 4, caps=(False, False))
        # Stop button on the post behind each door.
        part.box((.05, .05, .07), (edge + .045, -a + .040, floor + 1.22), "yellow_lt")
        part.box((.03, .012, .03), (edge + .045, -a + .070, floor + 1.225), "red_light")
    # Card reader next to the front door.
    b = z["doors"]["front"][1]
    reader = edge + (.07 if big else 0)
    part.box((.13, .10, .24), (reader, -b - .06, floor + 1.10), "ink", .02)
    part.box((.10, .012, .07), (reader, -b - .005, floor + 1.15), "led", slot=GLOW)
    # Boxes over the wheels, then the seats.
    for l in z["axles"]:
        for s in (1, -1):
            box = part.box((.44, 2 * z["tyre"] + .26, z["tyre"] * 2 + .16 - floor), (0, 0, 0), "plastic", taper=(1, .92))
            kit.bmesh.ops.delete(part.bm, geom=[f for f in box if f.normal.x * s > .9], context="FACES")
            part.move([f for f in box if f.is_valid], Matrix.Translation((s * (inner - .22), -l, z["tyre"] + .08 + floor / 2)))
    width = .385 if half > 1.2 else .355
    for s, (abreast, places) in z["rows"].items():
        for n, l in enumerate(places):
            seat(part, s, inner - .01, l, int(abreast), width if abreast >= 2 else .42, floor, "bus_red" if n == 0 else "blue_wood")
    return edge


# -- outside ------------------------------------------------------------------
def leaf(z, name, a, b, low_glass):
    """One door leaf between a and b (forward), closed on both sides."""
    part = Part()
    place = flank_frame(-1, z["half"] - .010)
    top = z["side"] - .14
    holes = [(a + .055, b - .055, 1.24, top - .07)] + ([(a + .055, b - .055, .46, 1.12)] if low_glass else [])
    board(part, place, (a, b), (SILL + .035, top - .006), holes, .036, [(0, "ink" if low_glass else BLUE), (1.18, "ink")], "plastic")
    for hole in holes:
        glazing(part, place, hole, sunk=.007, rim=.012, glint=.06)
    loop = [(a, SILL + .035), (b, SILL + .035), (b, top - .006), (a, top - .006)]
    for (u0, z0), (u1, z1) in zip(loop, loop[1:] + loop[:1]):
        part.face([place @ V(p) for p in ((u0, z0, 0), (u0, z0, -.036), (u1, z1, -.036), (u1, z1, 0))], "ink")
    l = (a + b) / 2
    rod(part, [place @ V((l, .80, -.036)), place @ V((l, .92, -.075)), place @ V((l, 1.62, -.075)), place @ V((l, 1.74, -.036))], .013, "yellow", 5, caps=(False, False))
    return part


def flanks(part, z):
    half, S = z["half"], z["side"]
    back, front = rings(z)[1][0][1], rings(z)[2][0][1]
    hub, r = z["tyre"], z["tyre"] + .085
    w, top = r + .06, hub + r + .06
    for s in (1, -1):
        place = flank_frame(s, half)
        panes = [(*span(s, *w0), 1.30, S - .16) for w0 in (z["left"] if s > 0 else z["right"])]
        doors = [(*span(s, *d), SILL, S - .14) for d in z["doors"].values()] if s < 0 else []
        arches = [(*span(s, l - w, l + w), SILL, top) for l in z["axles"]]
        bands = [(0, DARK), (.42, BLUE), (.86, "yellow"), (.91, BLUE), (1.22, "ink"), (S - .10, BLUE)]
        board(part, place, span(s, back, front), (SILL, S), panes + doors, WALL, bands, "bus_grey", "ink", back_from=z["floor"], front_holes=arches,
              back_holes=[(*span(s, l - r - .03, l + r + .03), z["floor"], hub + r + .03) for l in z["axles"]])
        for hole in panes:
            glazing(part, place, hole, bar=S - .50)
        for l in z["axles"]:
            arch(part, s, half, l, hub, r, (w, top), half - .42)
        # Seams, side lamps and the invented number.
        mark = z["axles"][0] - w - .50 if half > 1.2 else z["axles"][1] + w + .45
        doorway = lambda l: s < 0 and any(a - .1 < l < b + .1 for a, b in z["doors"].values())
        for l in ((back + z["axles"][1]) / 2 - .10, (z["axles"][0] + z["axles"][1]) / 2 - .55, z["axles"][1] + 1.0):
            if not doorway(l) and abs(l - mark) > .47:
                v.quad(part, place, .012, .82, "ink", -s * l, .81, .002)
        for l in (back + .35, (z["axles"][0] + z["axles"][1]) / 2 + .1, front - .12):
            if not doorway(l) and all(abs(l - axle) > w + .08 for axle in z["axles"]):
                part.box((.018, .10, .045), (s * half, -l, .56), "amber")
        text(part, z["code"], .150, place @ Matrix.Translation((-s * mark, 1.065, 0)), "plate", lift=.003, weight=1.35, gap=1.3)
        # Air intake behind the front wheel.
        l = z["axles"][0] - w - .42 if s > 0 or half > 1.2 else z["axles"][1] + w + .42
        for k in range(6):
            part.box((.016, .030, .30), (s * half, -(l - .20 + k * .08), .62), DARK)


def outside(part, z, skin, sign):
    """Sign, lamps, wipers, mirrors, plates, warnings and roof hatches."""
    half, S, T, F, R = z["half"], z["side"], z["roof"], z["front"], z["rear"]
    # LED sign over the windscreen, one behind the front door, one at the back.
    wide = 2 * half - .78
    cells = sum(kit.GLYPHS[c][0] + 2.55 for c in sign) - 2.55

    def led(place, w, h):
        """Dark box with the text, squeezed when it would not fit."""
        fit = min(1, (w - .09) / (cells * h * .60 / 7.3))
        part.box((w, h, .05), place @ V((0, 0, .010)), "ink", .010, turn=place.to_3x3())
        text(part, sign, h * .60, place @ Matrix.Translation((0, 0, .039)) @ Matrix.Diagonal((fit, 1, 1, 1)), "led", slot=GLOW, weight=1.3, gap=1.25)

    head = skin.place(0, .8, S + .02, -1, .12)
    led(frame(head.translation, (1, 0, 0), head.to_3x3().col[1]), wide, .29)
    a, b = z["right"][0]
    size = min(.16, (b - a - .10) / (len(sign) * 1.02))
    led(flank_frame(-1, half) @ Matrix.Translation(((a + b) / 2, S - .285, -.004)), b - a - .06, size / .60 * 1.02)
    back = skin.place(half * .32, .7, S - .08, 1, .08)
    small = min(.17, .95 / (len(sign) * .80))
    text(part, sign, small, frame((0, back.translation.y + .012, S - .045), (-1, 0, 0), (0, 0, 1)), "led", slot=GLOW, weight=1.3, gap=1.25, lift=.004)
    # Windscreen: middle bar and wipers that hang from the top.
    low, high = skin.hit(0, 1.22, -1), skin.hit(0, S - .17, -1)
    part.sweep([(-.016, -.010), (.016, -.010), (.016, .016), (-.016, .016)], [low, high], "ink", up=(0, -1, 0))
    for s in (1, -1):
        root, tip = skin.hit(s * .16, S - .17, -1), skin.hit(s * .46, S - .62, -1)
        part.sweep([(-.012, -.004), (.012, -.004), (.012, .020), (-.012, .020)], [root, tip], "rubber", up=(0, -1, 0))
        # Lamps: two round lenses in the black almond, amber below.
        for x, h, r in ((half - .50, .725, .070), (half - .30, .800, .058)):
            m = skin.place(s * x, .10, h, -1, .08)
            part.face([m @ V((r * math.cos(math.tau * i / 10), r * math.sin(math.tau * i / 10), .012)) for i in range(10)], "lens")
        m = skin.place(s * (half - .30), .12, .535, -1, .05)
        part.box((.12, .045, .02), m.translation, "amber", turn=m.to_3x3())
        # Mirrors on arms from the upper corners, with the yellow patch.
        foot = V((s * (half - .10), -(F - .55 - z["rake"]), T - .28))
        eye = V((s * (half + .10), -(F - .10), S - .42))
        part.sweep([(-.022, -.022), (.022, -.022), (.022, .022), (-.022, .022)], [foot, V((s * (half + .06), -(F - .26 - z["rake"] * .5), T - .24)), V((s * (half + .11), -(F - .12), T - .36)), eye + V((0, 0, .20))], "ink", up=(1, 0, .2))
        part.box((.21, .12, .46), eye, "ink", .03)
        part.box((.15, .012, .13), eye + V((0, -.062, -.02)), "yellow")
        part.box((.16, .012, .38), eye + V((0, .062, 0)), "chrome")
        part.box((.07, .05, .03), (s * (half - .42), -(F - .47 - z["rake"]), T - .075), "amber")
        # Blind-spot warning at the back corners.
        m = skin.place(s * (half - .30), .22, 1.345, 1, .16)
        tri = lambda r, lift, color: part.face([m @ V((r * math.cos(math.radians(d)), r * math.sin(math.radians(d)) - .018, lift)) for d in (210, 330, 90)], color)
        tri(.150, .004, "ink")
        tri(.128, .007, "yellow")
        car = [(-.045, -.055), (.045, -.055), (.045, -.022), (.030, -.018), (.020, .008), (-.020, .008), (-.030, -.018), (-.045, -.022)]
        part.face([m @ V((x, y, .010)) for x, y in car], "ink")
        text(part, "PUNTO CIEGO", .036, m @ Matrix.Translation((0, -.130, 0)), "plate", lift=.004, weight=1.3, gap=1.2)
    # Number and plate, front and back.
    code, number = z["code"], z["plate"]
    m = skin.place(*((-.51, .52) if half > 1.2 else (-.445, .40)), .555, -1, .10)
    text(part, code, .092 if half > 1.2 else .076, m, "plate", lift=.004, weight=1.35, gap=1.2)
    v.plate(part, skin.place(0, .33, .575, -1, .14) @ Matrix.Translation((0, 0, .007)), number)
    v.plate(part, skin.place(0, .33, .58, 1, .14) @ Matrix.Translation((0, 0, .007)), number)
    text(part, code, .100, skin.place(.30, .62, 1.345, 1, .10), "plate", lift=.004, weight=1.35, gap=1.2)
    # Third brake light and louvres.
    m = skin.place(0, .12, 1.64, 1, .10)
    part.face([m @ V((.055 * math.cos(math.tau * i / 10), .055 * math.sin(math.tau * i / 10), .006)) for i in range(10)], "red_light")
    y = skin.hit(0, .96, 1).y
    for i in range(5):
        part.box((1.20, .04, .035), (0, y - .002, .785 + i * .087), DARK)
    # Neutral oval badge.
    m = skin.place(0, .12, .80, -1, .06)
    part.face([m @ V((.062 * math.cos(math.tau * i / 8), .036 * math.sin(math.tau * i / 8), .010)) for i in range(8)], "chrome")
    # Bumper edges, hatches on the roof and the dark underside.
    for l in (F * .50, R * .52):
        part.box((.86, .92, .12), (0, -l, T + .035), "plate" if half > 1.2 else LIGHT, .05, taper=(.86, .86))
    edge = -(half - WELL - .05)
    cuts = [l for axle in z["axles"] for l in (axle + z["tyre"] + .12, axle - z["tyre"] - .12)]
    for a, b in ((cuts[0], F - .55), (cuts[2], cuts[1]), (R + .20, cuts[3])):
        part.box((half - .06 - edge, b - a, z["floor"] - .42), ((half - .06 + edge) / 2, -(a + b) / 2, (z["floor"] + .34) / 2 - .01), "ink")


def tyre(z):
    return v.wheel(z["tyre"], .27 if z["half"] > 1.2 else .22, "steel", 16)


def build(name="bus_azul", sign="SIN SERVICIO", swing=0):
    """`sign` is the LED text; `swing` opens every door leaf, in degrees."""
    z = SIZES[name]
    body = hull(z)
    skin = Skin(body)
    flanks(body, z)
    outside(body, z, skin, sign)
    cabin(body, z)
    hinged = []
    for label, (a, b) in z["doors"].items():
        middle, gap, x = (a + b) / 2, .004, -(z["half"] - .010)
        hinged += [(f"door_{label}_a", leaf(z, name, middle + .001, b - gap, label == "front"), (x, -(b - gap), 0), "Z", swing),
                   (f"door_{label}_b", leaf(z, name, a + gap, middle - .001, label == "front"), (x, -(a + gap), 0), "Z", -swing)]
    return v.assemble(name, body, hinged, v.four_wheels(lambda: tyre(z), z["half"] - .175, *z["axles"], z["tyre"]))


def views(name):
    z = SIZES[name]
    F, R, h = z["front"], z["rear"], z["half"]
    door = sum(z["doors"]["front"]) / 2
    return {
        "front": ((-h - 4.2, -F - 4.6, 1.62), (0, -F * .42, 1.45), 38),
        "left": ((h + 4.2, -F - 4.6, 1.62), (0, -F * .42, 1.45), 38),
        "rear": ((-h - 3.6, -R + 4.6, 1.62), (0, -R * .45, 1.45), 38),
        "side": ((-15.5, 0, 1.9), (0, 0, 1.55), 48),
        "nose": ((0, -F - 6.2, 1.62), (0, -F, 1.55), 50),
        "tail": ((0, -R + 6.2, 1.62), (0, -R, 1.55), 50),
        "door": ((-h - 2.6, -door, 1.62), (0, -door, 1.35), 28),
        "step": ((-h - .9, -door, 1.62), (.2, -door + .1, 1.3), 20),
        "aisle": ((-.05, -(F - 1.5), z["floor"] + 1.62), (0, -R, z["floor"] + 1.05), 18),
        "back": ((0, -(R + .75), z["floor"] + 1.62), (0, -F, z["floor"] + 1.15), 18),
        "driver": ((-.45, -(F - 2.3), z["floor"] + 1.62), (.35, -F, 1.35), 20),
    }


# What goes out: file name, size and text of the sign.
DELIVERIES = {
    "bus_azul": ("bus_azul", "SIN SERVICIO"),
    "bus_azul_centro": ("bus_azul", "CENTRO"),
    "buseta_azul": ("buseta_azul", "SIN SERVICIO"),
    "buseta_azul_centro": ("buseta_azul", "CENTRO"),
}

if __name__ == "__main__":
    wanted = kit.args()
    if wanted and wanted[0] == "look":
        kit.reset()
        v.colours()
        objects = build(wanted[2], "CENTRO" if "centro" in wanted else "SIN SERVICIO", 90 if "open" in wanted else 0)
        print("STATS", kit.stats(objects), [(o.name, kit.stats([o])[0]) for o in objects])
        v.look(wanted[1], wanted[2], views(wanted[2]), [w for w in wanted[3:] if w not in ("open", "centro")])
    else:
        for file in wanted or DELIVERIES:
            kit.reset()
            v.colours()
            v.deliver(file, build(*DELIVERIES[file]))
