"""First version of the taxi, kept for reference. It exports as taxi_v1."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
from kit import GLASS, GLOW, Part, frame, text

PLATE = "ZPL 023"
AXLE, WHEEL_R, HUB_Z = 1.16, 0.315, 0.315


def P(w, l, z):
    """Half-width, distance forward, height."""
    return Vector((w, -l, z))


# Each station runs sill, rocker, crease, shoulder, belt, rail, edge, mid, centre.
STATIONS = [
    [(.70, -1.70, .25), (.735, -1.74, .37), (.75, -1.775, .63), (.725, -1.765, .85), (.685, -1.73, .955),
     (.60, -1.765, .97), (.46, -1.79, .98), (.24, -1.81, .985), (0, -1.82, .99)],
    [(.775, -1.46, .22), (.80, -1.46, .35), (.825, -1.46, .63), (.80, -1.45, .85), (.745, -1.43, .955),
     (.625, -1.36, 1.40), (.52, -1.42, 1.475), (.28, -1.46, 1.505), (0, -1.47, 1.515)],
    [(.785, -.78, .22), (.81, -.78, .35), (.83, -.78, .63), (.80, -.78, .85), (.755, -.78, .945),
     (.645, -.78, 1.435), (.545, -.78, 1.52), (.29, -.78, 1.553), (0, -.78, 1.553)],
    [(.785, -.06, .22), (.81, -.06, .35), (.83, -.06, .63), (.80, -.06, .85), (.76, -.06, .93),
     (.65, -.06, 1.445), (.55, -.06, 1.53), (.29, -.06, 1.563), (0, -.06, 1.563)],
    [(.785, .78, .22), (.81, .78, .35), (.83, .78, .63), (.795, .80, .83), (.745, .90, .905),
     (.63, .30, 1.43), (.53, .345, 1.50), (.28, .40, 1.53), (0, .42, 1.54)],
    [(.785, .78, .22), (.81, .78, .35), (.83, .78, .63), (.795, .80, .83), (.745, .90, .905),
     (.72, .955, .915), (.655, 1.03, .925), (.34, 1.12, .95), (0, 1.15, .96)],
    [(.775, 1.30, .22), (.805, 1.30, .35), (.825, 1.32, .62), (.79, 1.34, .795), (.72, 1.36, .855),
     (.67, 1.38, .87), (.56, 1.42, .885), (.29, 1.47, .905), (0, 1.49, .912)],
    [(.69, 1.62, .25), (.73, 1.655, .37), (.745, 1.68, .57), (.72, 1.67, .72), (.665, 1.63, .775),
     (.60, 1.68, .785), (.47, 1.725, .792), (.24, 1.76, .80), (0, 1.77, .803)],
]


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


def fascia(station, bulge):
    """Close one end of the shell with a grid that reuses the station's points."""
    side, lip = station[:5], station[4:]
    rows = []
    for r, corner in enumerate(side):
        row = []
        for c, top in enumerate(lip):
            if r == 4:
                row.append(P(*top))
                continue
            t = 1 - top[0] / lip[0][0]
            row.append(P(corner[0] * (1 - t), corner[1] + (top[1] - lip[0][1]) + (bulge[r] * min(1, t * 2.2)), corner[2]))
        rows.append(row)
    return rows


def side_poly(points):
    return [(-l, z) for l, z in points]


def circle(cx, cz, r, n=14):
    return side_poly([(cx + r * math.cos(math.tau * (i + .5) / n), cz + r * math.sin(math.tau * (i + .5) / n)) for i in range(n)])


def strip(a, b, width):
    a, b = Vector((*a, 0)), Vector((*b, 0))
    d = (b - a).normalized()
    n = Vector((-d.y, d.x, 0)) * width / 2
    return side_poly([(p.x, p.y) for p in (a - n, b - n, b + n, a + n)])


def pane(part, faces, outline, axis, inward, rim=.032, border="rubber", shines=()):
    """Cut a window: a sunken rubber frame around a deeper sheet of glass."""
    hole = part.cut(faces, outline, axis)
    hole, _ = part.sink(hole, Vector(inward) * .014, border)
    part.paint(hole, border)
    glass = part.cut(hole, inset2d(outline, rim), axis)
    glass, _ = part.sink(glass, Vector(inward) * .010, border)
    part.paint(glass, "glass", GLASS)
    for shine in shines:
        part.paint(part.cut(glass, shine, axis), "glass_lt", GLASS)
        glass = part.rest
    return glass


DOOR_LOW = side_poly([(.755, .930), (.755, .62), (.70, .33), (-.07, .33), (-.07, .967)])
DOOR_TOP = inset2d(side_poly([(.735, .945), (-.015, .968), (-.015, 1.405), (.275, 1.398)]), -.026)
HINGE = (.80, -.755, 0)


def holds(outline, y, z):
    """True when (y, z) lies inside a convex outline."""
    signs = [(b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (y - a[0]) for a, b in zip(outline, outline[1:] + outline[:1])]
    return all(s >= 0 for s in signs) or all(s <= 0 for s in signs)


def take_door(body, sign):
    """Move one front door out of the body and close both raw edges."""
    bm = body.bm
    middle = lambda f: f.calc_center_median()
    faces = [f for f in bm.faces if middle(f).x * sign > .56 and
             (holds(DOOR_LOW, middle(f).y, middle(f).z) or holds(DOOR_TOP, middle(f).y, middle(f).z))
             and f[body.color] != kit.NAMES.index("stone_lt")]
    door = Part()
    table = {}
    for f in faces:
        for v in f.verts:
            table.setdefault(v, None)
    for v in table:
        table[v] = door.bm.verts.new(v.co)
    for f in faces:
        door.paint([door.bm.faces.new([table[v] for v in f.verts])], kit.NAMES[f[body.color]], f.material_index)
    kit.bmesh.ops.delete(bm, geom=faces, context="FACES")
    inward = Vector((-.055 * sign, 0, 0))

    def edge_wall(part, edges, color):
        for e in edges:
            loop = next(l for l in e.link_faces[0].loops if l.edge == e)
            a, b = loop.vert.co, loop.link_loop_next.vert.co
            part.face([b, a, a + inward, b + inward], color)

    rim = [e for e in door.bm.edges if len(e.link_faces) == 1]
    skin = [f for f in door.bm.faces if f.material_index != GLASS and f.calc_center_median().z < .95 and abs(f.normal.x) >= 0]
    lining = [[v.co + inward for v in reversed(f.verts)] for f in skin if f.calc_area() > .002]
    edge_wall(door, rim, "yellow_dk")
    for pts in lining:
        door.face(pts, "plastic")
    door.box((.03, .50, .05), (.735 * sign, -.36, .74), "plastic_lt", .010)
    hole = [e for e in bm.edges if len(e.link_faces) == 1 and all(v.co.x * sign > .56 for v in e.verts)
            and all(holds(inset2d(DOOR_LOW, -.004), v.co.y, v.co.z) or holds(inset2d(DOOR_TOP, -.004), v.co.y, v.co.z) for v in e.verts)]
    edge_wall(body, hole, "yellow_dk")
    return door


def shell():
    part = Part()
    bm = part.bm
    rings = [[P(*p) for p in s] for s in STATIONS]
    part.loft(rings, "yellow", closed=False)
    part.loft(fascia(STATIONS[-1], (.0, .02, .03, .015)), "yellow", closed=False)
    part.loft(fascia(STATIONS[0], (0, -.02, -.03, -.01)), "yellow", closed=False)
    part.weld(dist=1e-4)
    # Planar facets let every later cut dissolve cleanly.
    kit.bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE")
    # The open bottom would confuse the normal solver, so orient by hand.
    heart = Vector((0, 0, .7))
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.dot(c - Vector((0, c.y * .75, heart.z))) < 0:
            f.normal_flip()
    bm.normal_update()

    side = lambda z0, z1: [f for f in bm.faces if f.is_valid and f.normal.x > .55 and z0 < f.calc_center_median().z < z1]
    front = lambda z0, z1: [f for f in bm.faces if f.is_valid and f.normal.y < -.35 and z0 < f.calc_center_median().z < z1
                            and f.normal.x < .75]
    rear = lambda z0, z1: [f for f in bm.faces if f.is_valid and f.normal.y > .35 and z0 < f.calc_center_median().z < z1
                           and f.normal.x < .75]

    # Glass.
    green = side(.96, 1.5)
    panes = []
    front_window = side_poly([(.735, .945), (-.015, .968), (-.015, 1.405), (.275, 1.398)])
    rear_window = side_poly([(-.115, .970), (-.80, .990), (-.80, 1.395), (-.115, 1.405)])
    quarter = side_poly([(-.86, .990), (-1.325, 1.005), (-1.215, 1.375), (-.86, 1.392)])
    # Slanted glints, painted rather than reflected, as the flat style asks.
    glints = [side_poly([(l, .9), (l + w, .9), (l + w + .26, 1.5), (l + .26, 1.5)]) for l, w in ((.08, .09), (.21, .03), (-.62, .09), (-.49, .03))]
    for outline in (front_window, rear_window, quarter):
        faces = [f for f in green if f.is_valid]
        tagged = part.cut(faces, outline, "X")
        panes.append((outline, tagged))
        green = [f for f in side(.90, 1.5)]
    for outline, _ in panes:
        area = [f for f in side(.90, 1.5) if f.material_index == 0]
        pane(part, area, outline, "X", (-1, 0, -.2), rim=.026, shines=glints)
    screen = [(-.09, .969), (.60, .934), (.505, 1.468), (-.09, 1.512)]
    pane(part, [f for f in front(.97, 1.6)], screen, "Y", (0, .8, -.6), rim=.03,
         shines=[[(.20, .9), (.34, .9), (.62, 1.6), (.48, 1.6)]])
    back = [(-.09, 1.047), (.535, 1.03), (.475, 1.435), (-.09, 1.467)]
    pane(part, [f for f in rear(1.0, 1.6)], back, "Y", (0, -.9, -.3), rim=.03)

    part.tidy(bm.faces[:])
    # Inner lining for pillars and roof, seen through the glass.
    lining = Part()
    for f in bm.faces:
        if f.calc_center_median().z > .97 and f[part.color] == kit.NAMES.index("yellow"):
            pts = [Vector((v.co.x * .955, v.co.y * .985, .955 + (v.co.z - .955) * .955 - .004)) for v in f.verts]
            lining.face(pts[::-1], "stone_lt")

    # Wheel arches: a raised lip, then the opening with its liner.
    for l in (AXLE, -AXLE):
        lip = part.cut(side(.1, .9), circle(l, HUB_Z, .415), "X")
        part.cut(lip, circle(l, HUB_Z, .368), "X")
        part.sink(part.rest, (.016, 0, 0), "yellow_dk")
        hole = [f for f in part.bm.faces if f[part.mark] == 1]
        moved, _ = part.sink(hole, (-.36, 0, 0), "rubber")
        part.paint(moved, "rubber")
        for v in {v for f in moved for v in f.verts}:
            v.co.x = .44

    # Door seams and side moulding.
    seams = [
        ((.755, .885), (.755, .62)), ((.755, .62), (.70, .33)), ((.70, .33), (-.07, .33)),
        ((-.07, .33), (-.07, .965)), ((-.07, .33), (-.675, .33)), ((-.675, .33), (-.735, .62)),
        ((-.735, .62), (-.835, .78)), ((-.835, .78), (-.835, .985)),
    ]
    for a, b in seams:
        groove = part.cut([f for f in side(.2, 1.02) if f[part.color] == kit.NAMES.index("yellow")], strip(a, b, .013), "X")
        part.paint(groove, "ink")
    for a, b in (((.70, .505), (-.052, .505)), ((-.088, .505), (-.69, .505))):
        bar = part.cut([f for f in side(.2, .9) if f[part.color] == kit.NAMES.index("yellow")], strip(a, b, .062), "X")
        moved, _ = part.sink(bar, (.016, 0, 0), "plastic")
        part.paint(moved, "plastic_lt")
    # Rocker panel in dark plastic keeps the car visually light.
    part.paint([f for f in side(.2, .345) if f[part.color] == kit.NAMES.index("yellow") and f.calc_center_median().y > -.8
                and f.calc_center_median().y < .8], "yellow_dk")

    # Lamps wrap around the corners: one cut from the front, one from the side.
    def lamp(front_outline, side_outline, faces, normal, color, accent=None, accent_color="amber"):
        lens = part.cut(faces, front_outline, "Y")
        lens += part.cut([f for f in side(.4, .98) if f.calc_center_median().y * normal > 0], side_outline, "X")
        lens = [f for f in lens if f.is_valid]
        moved, _ = part.sink(lens, (.006, .012 * normal, 0), "rubber")
        part.paint(moved, color)
        if accent:
            part.paint(part.cut(moved, accent, "Y"), accent_color)
        return moved

    lamp([(.44, .625), (.80, .60), (.80, .748), (.47, .738)],
         side_poly([(1.75, .60), (1.75, .748), (1.45, .752), (1.52, .66)]), front(.5, .80), -1, "lens",
         [(.625, .5), (.9, .5), (.9, .9), (.66, .9)])
    lamp([(.545, .66), (.80, .645), (.80, .925), (.60, .925)],
         side_poly([(-1.85, .645), (-1.85, .925), (-1.60, .90), (-1.64, .67)]), rear(.55, .97), 1, "red_light",
         [(.4, .745), (.9, .745), (.9, .82), (.4, .82)])

    # Grille and hood shut line.
    grille = part.cut([f for f in front(.5, .8) if f[part.color] == kit.NAMES.index("yellow")],
                      [(-.01, .625), (.36, .625), (.40, .735), (-.01, .745)], "Y")
    moved, _ = part.sink(grille, (0, .035, 0), "rubber")
    part.paint(moved, "ink")
    top = [f for f in bm.faces if f.normal.z > .6 and -1.75 < f.calc_center_median().y < -.95 and .792 < f.calc_center_median().z < .97
           and f[part.color] == kit.NAMES.index("yellow")]
    for a, b in (((.648, -1.0), (.575, -1.80)),):
        d = .0065
        groove = part.cut(top, [(a[0] - d, a[1]), (a[0] + d, a[1]), (b[0] + d, b[1]), (b[0] - d, b[1])], "Z")
        part.paint(groove, "ink")
    # Plastic cowl under the windscreen.
    hood = [f for f in bm.faces if f.normal.z > .8 and f.calc_center_median().z < .97 and f.calc_center_median().y < 0
            and f[part.color] in (kit.NAMES.index("yellow"), kit.NAMES.index("ink"))]
    part.paint(part.cut(hood, [(-.02, -1.205), (.34, -1.172), (.655, -1.078), (.72, -.985), (.72, -.9), (-.02, -.9)], "Z"), "plastic")
    # Tailgate seam.
    for a, b in (((.615, .985), (.655, .60)), ((.655, .60), (-.01, .60))):
        va, vb = Vector((*a, 0)), Vector((*b, 0))
        n = (vb - va).normalized()
        n = Vector((-n.y, n.x, 0)) * .0065
        yellow = [f for f in rear(.4, 1.0) if f[part.color] == kit.NAMES.index("yellow")]
        groove = part.cut(yellow, [tuple(p.xy) for p in (va - n, vb - n, vb + n, va + n)], "Y")
        part.paint(groove, "ink")
    # Walls that the cutter left on the mirror plane.
    seam = [f for f in bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts)]
    kit.bmesh.ops.delete(bm, geom=seam, context="FACES")
    part.tidy(bm.faces[:])
    # Exact outline of the front door, so that it can swing. It has to be the
    # last cut: tidying afterwards would dissolve it again.
    outer = lambda: [f for f in bm.faces if f.calc_center_median().x > .56 and abs(f.normal.x) > .3]
    part.cut(outer(), DOOR_LOW, "X")
    part.cut(outer(), DOOR_TOP, "X")
    part.add(lining)
    return part


def bumper(part, station, sign):
    """Chunky bumper that follows the plan curve of the nose or tail."""
    rows = fascia(station, (0, .02, .03, .015) if sign > 0 else (0, -.02, -.03, -.01))
    base = [v.copy() for v in rows[1]]
    path = [Vector((.80, base[0].y + sign * .20, 0))] + base
    path = [Vector((p.x, p.y, 0)) for p in path]
    path.append(Vector((-path[-2].x, path[-2].y, 0)))
    profile = [(-.07, .245), (.018, .235), (.048, .285), (.060, .36), (.060, .41), (.052, .47), (.012, .50), (-.07, .50)]
    colors = ["plastic", "plastic", "yellow", "plastic", "yellow", "yellow_lt", "yellow", "yellow"]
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
            out = Vector((0, -sign, 0))
            k = 1
        rings.append([Vector((p.x + out.x * o * k, p.y + out.y * o * k, z)) for o, z in profile])
    faces = part.loft(rings, "yellow", colors=lambda i, j: "ink" if sign > 0 and i >= 3 and j in (1, 2) else colors[j], caps=(True, False))
    return faces


def wheel():
    part = Part()
    r = WHEEL_R / math.cos(math.pi / 15)
    tyre = [(.200, -.095), (r - .03, -.095), (r, -.06), (r, .055), (r - .028, .092), (.222, .098), (.205, .070)]
    part.lathe(tyre, 15, color="rubber", axis="X", colors=["rubber", "rubber", "ink", "rubber", "plastic", "chrome_dk"])
    # Rim: ten recessed windows leave five spokes.
    ring = lambda radius, x: [Vector((x, radius * math.sin(math.tau * (s + .5) / 15), -radius * math.cos(math.tau * (s + .5) / 15))) for s in range(15)]
    rows = [ring(.205, .070), ring(.180, .078), ring(.075, .088), ring(.052, .092), ring(.040, .108)]
    faces = part.loft(rows, "chrome", caps=(False, True))
    part.bm.normal_update()
    for f in faces:
        if f.is_valid and f.normal.x < 0:
            f.normal_flip()
    holes = [f for f in faces if f.is_valid and len(f.verts) == 4 and .10 < Vector(f.calc_center_median()).yz.length < .16]
    holes.sort(key=lambda f: math.atan2(f.calc_center_median().y, -f.calc_center_median().z))
    pairs = [f for i, f in enumerate(holes) if i % 3 != 0]
    moved, _ = part.sink(pairs, (-.035, 0, 0), "chrome_dk")
    part.paint(moved, "ink")
    return part


def interior(part):
    part.box((1.36, 2.35, .05), (0, .28, .60), "seat_dk")
    dash = [(.60, .93), (.98, .93), (1.04, .80), (.98, .62), (.70, .62), (.62, .74)]
    part.prism([(l, z) for l, z in dash], 1.36, Matrix.Translation((.68, 0, 0)) @ Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), "plastic")
    for x in (.34, -.34):
        lean = Matrix.Rotation(math.radians(-14), 3, "X")
        part.box((.46, .46, .14), (x, -.10, .69), "cover", .03)
        part.box((.46, .13, .56), (x, .20, .97), "cover", .03, turn=lean, taper=(.86, .8))
        part.box((.25, .09, .15), (x, .285, 1.315), "cover_dk", .02, turn=lean)
    part.box((1.2, .46, .14), (0, .84, .69), "seat", .03)
    part.box((1.2, .13, .50), (0, 1.13, .94), "cover_dk", .03, turn=Matrix.Rotation(math.radians(-16), 3, "X"), taper=(.94, .8))
    # Steering wheel on the driver's (left) side.
    tilt = Matrix.Rotation(math.radians(62), 4, "X")
    ring = [Vector((.17 * math.cos(math.tau * i / 10), .17 * math.sin(math.tau * i / 10), 0)) for i in range(10)]
    faces = part.sweep([(-.013, -.013), (.013, -.013), (.013, .013), (-.013, .013)], ring, "ink", closed=True)
    faces += part.box((.30, .045, .02), (0, 0, 0), "ink")
    part.move(faces, Matrix.Translation((.34, -.52, .99)) @ tilt)
    part.sweep([(-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02)], [(.34, -.52, .985), (.34, -.70, .86)], "ink")
    # Rear-view mirror with a small tricolour pennant.
    part.box((.20, .03, .055), (0, -.40, 1.41), "ink", .008)
    for i, color in enumerate(("yellow_lt", "wall_blue", "red_light")):
        z = 1.355 - i * .022
        half = .034 - i * .010
        part.face([(-half, -.40, z), (half, -.40, z), (half - .010, -.40, z - .022), (-half + .010, -.40, z - .022)], color)
        part.face([(-half + .010, -.399, z - .022), (half - .010, -.399, z - .022), (half, -.399, z), (-half, -.399, z)], color)


def trim(part, doors):
    """Mirrors, handles, wipers, bars, sign, plates and lettering."""
    for s in (1, -1):
        flip = Matrix.Diagonal((s, 1, 1, 1))
        half, rear = Part(), Part()
        # Mirror: faceted housing on a stub that touches the door.
        housing = [
            [(.90, -.635, .955), (1.005, -.635, .965), (1.02, -.635, 1.035), (.985, -.635, 1.085), (.905, -.635, 1.08), (.885, -.635, 1.01)],
            [(.895, -.70, .955), (1.01, -.69, .965), (1.025, -.69, 1.035), (.985, -.69, 1.09), (.90, -.70, 1.085), (.88, -.70, 1.01)],
            [(.90, -.76, .985), (.97, -.75, .985), (.98, -.75, 1.03), (.955, -.75, 1.055), (.90, -.76, 1.055), (.89, -.76, 1.015)],
        ]
        half.loft(housing, "plastic")
        glass = [Vector((.945, -.634, 1.02)) + (Vector(p) - Vector((.945, -.634, 1.02))) * .84 for p in housing[0]]
        half.face([Vector((p.x, -.633, p.z)) for p in glass][::-1], "chrome")
        half.sweep([(-.022, -.018), (.022, -.018), (.022, .018), (-.022, .018)], [(.725, -.735, .955), (.81, -.715, .965), (.90, -.70, .985)], "plastic")
        for l, target in ((.10, half), (-.62, rear)):
            target.box((.022, .15, .034), (.810, -l, .802), "ink", .006)
            target.box((.03, .125, .022), (.826, -l, .809), "plastic_lt", .006)
        doors[s].add(half, flip)
        part.add(rear, flip)
    for z, l in ((.662, 1.822), (.708, 1.812)):
        path = [(-.37, -l + .055, z), (-.24, -l + .012, z), (0, -l - .002, z), (.24, -l + .012, z), (.37, -l + .055, z)]
        part.sweep([(-.012, -.008), (.012, -.008), (.012, .008), (-.012, .008)], path, "chrome_dk")
    part.box((.11, .03, .066), (0, -1.842, .684), "chrome", .014)
    def on_screen(x, t, lift=.012):
        base, top = [(0, 1.15, .96), (.34, 1.12, .95), (.655, 1.03, .925)], [(0, .42, 1.54), (.28, .40, 1.53), (.53, .345, 1.50)]
        half = abs(x)
        i = 0 if half < .32 else 1
        def at(curve):
            (x0, l0, z0), (x1, l1, z1) = curve[i], curve[i + 1]
            k = (half - x0) / (x1 - x0)
            return Vector((x, -(l0 + (l1 - l0) * k), z0 + (z1 - z0) * k))
        return at(base).lerp(at(top), t) + Vector((0, -.627, .778)) * lift

    for x0, x1 in ((.50, .06), (-.02, -.44)):
        pivot, tip = on_screen(x0, -.03), on_screen(x1, .16, .016)
        bend = on_screen(x0 + (x1 - x0) * .45, .085, .022)
        part.sweep([(-.011, -.006), (.011, -.006), (.011, .008), (-.011, .008)], [pivot, bend, tip], "ink")
        a, b = on_screen(x0 + (x1 - x0) * .30, .085, .006), on_screen(x1 - .02, .20, .006)
        part.sweep([(-.007, -.006), (.007, -.006), (.007, .008), (-.007, .008)], [a, a.lerp(b, .5), b], "rubber")
    # Roof sign.
    roof = lambda l: 1.565
    part.box((.66, .20, .035), (0, .02, 1.578), "ink", .008)
    rings = [[(-.26, .10, 1.594), (.26, .10, 1.594), (.26, -.08, 1.594), (-.26, -.08, 1.594)],
             [(-.225, .055, 1.752), (.225, .055, 1.752), (.225, -.035, 1.752), (-.225, -.035, 1.752)]]
    part.loft(rings, "lens", slot=GLOW)
    for s in (1, -1):
        cap = [[(s * .245, .092, 1.594), (s * .325, .080, 1.594), (s * .325, -.060, 1.594), (s * .245, -.074, 1.594)],
               [(s * .215, .063, 1.762), (s * .268, .050, 1.756), (s * .268, -.030, 1.756), (s * .215, -.043, 1.762)]]
        cap = [[Vector((p[0], p[1] + (.012 if p[1] > 0 else -.012), p[2])) for p in ring] for ring in cap]
        part.loft(cap, "orange")
    slope = Vector((0, .045, .158)).normalized()
    text(part, "TAXI", .098, frame((0, -.0602, 1.671), (1, 0, 0), slope), "ink", lift=.003, weight=1.55)
    slope = Vector((0, -.045, .158)).normalized()
    text(part, "TAXI", .098, frame((0, .0802, 1.671), (-1, 0, 0), slope), "ink", lift=.003, weight=1.55)
    # Plate number painted on doors and roof, as Bogotá taxis carry it.
    for s in (1, -1):
        up = Vector((-.03 * s, 0, .22)).normalized()
        text(doors[s], PLATE, .10, frame((.8182 * s, -.37, .705), (0, s, 0), up), "ink", lift=.003, weight=1.5, gap=1.2)
    text(part, PLATE, .16, frame((0, .43, 1.558), (1, 0, 0), (0, 1, -.0139)), "ink", lift=.003, weight=1.5)
    # Plates.
    for y, s, z in ((-1.893, 1, .385), (1.940, -1, .385)):
        part.box((.36, .016, .135), (0, y, z), "ink", .004)
        place = frame((0, y - .009 * s, z), (s, 0, 0), (0, 0, 1))
        w, h = .165, .053
        part.face([place @ Vector(p) for p in ((-w, -h, .001), (w, -h, .001), (w, h, .001), (-w, h, .001))], "plate")
        faces = text(part, PLATE, .056, place @ Matrix.Translation((0, .008, 0)), "ink", lift=.003, weight=1.2, gap=1.1)
        part.face([place @ Vector(p) for p in ((-.06, -.044, .003), (.06, -.044, .003), (.06, -.036, .003), (-.06, -.036, .003))], "ink")
    # Exhaust, aerial, rear wiper.
    part.lathe([(.022, 0), (.026, .16), (.018, .16), (.018, .12)], 8, (-.42, 1.76, .235), "chrome_dk", axis="Y",
               turn=Matrix.Rotation(math.pi, 3, "Z"))
    part.sweep([(-.004, -.004), (.004, -.004), (.004, .004), (-.004, .004)], [(-.40, -.30, 1.515), (-.41, -.02, 1.80)], "ink")
    part.box((.34, .05, .03), (0, 1.900, .665), "yellow_lt", .008)
    part.box((.26, .03, .025), (0, 1.44, 1.478), "red_light", .006)
    part.sweep([(-.009, -.006), (.009, -.006), (.009, .008), (-.009, .008)], [(0, 1.825, 1.02), (.10, 1.795, 1.075), (.33, 1.755, 1.115)], "ink")


def underbody(part):
    part.box((1.36, 1.55, .16), (0, 0, .285), "ink")
    part.box((.86, 3.36, .20), (0, .02, .33), "ink")


def build(swing=(0, 0)):
    """`swing` opens the left and right front doors, in degrees."""
    root = kit.empty("taxi")
    body = shell()
    bumper(body, STATIONS[-1], 1)
    bumper(body, STATIONS[0], -1)
    body.mirror()
    interior(body)
    body.bm.normal_update()
    doors = {s: take_door(body, s) for s in (1, -1)}
    trim(body, doors)
    underbody(body)
    objects = [root, body.finish("taxi_body", root)]
    for s, label, angle in ((1, "left", swing[0]), (-1, "right", swing[1])):
        hinge = (HINGE[0] * s, HINGE[1], 0)
        door = doors[s].finish(f"taxi_door_{label}", root, at=hinge)
        door.rotation_euler = (0, 0, math.radians(-angle * s))
        objects.append(door)
    track = .715
    for name, x, y in (("front_left", track, -AXLE), ("front_right", -track, -AXLE), ("rear_left", track, AXLE), ("rear_right", -track, AXLE)):
        obj = wheel().finish(f"taxi_wheel_{name}", root)
        obj.location = (x, y, HUB_Z)
        if x < 0:
            obj.rotation_euler = (0, 0, math.pi)
        objects.append(obj)
    return objects


VIEWS = {
    "front": ((3.5, -4.6, 2.3), (0, -.05, .72), 50),
    "rear": ((-3.6, 4.4, 2.2), (0, .05, .72), 50),
    "side": ((7.5, 0, 1.2), (0, 0, .78), 62),
    "nose": ((.0, -6.5, 1.2), (0, 0, .78), 85),
    "tail": ((.0, 6.5, 1.3), (0, 0, .78), 85),
    "top": ((1.2, -3.4, 5.4), (0, 0, .7), 50),
    "close": ((2.0, -2.6, 1.5), (.35, -.9, .75), 45),
    "wheel": ((2.2, -1.9, .7), (.75, -1.16, .4), 60),
}

if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    objects = build((58, 0) if "open" in wanted else (0, 0))
    wanted = [w for w in wanted if w != "open"]
    print("STATS", kit.stats(objects))
    if wanted and wanted[0] == "look":
        kit.stage()
        for view in wanted[2:]:
            kit.shoot(os.path.join(wanted[1], f"taxi_{view}.png"), *VIEWS[view], samples=24)
    else:
        kit.save_blend("taxi_v1")
        print("EXPORT", kit.export("taxi_v1", objects))
