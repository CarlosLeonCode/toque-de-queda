"""Red two-section articulated city bus. Original design, no brand or logo.

The front section and the rear section each have their origin on the joint, so
the bus bends by turning the rear one. The bellows are built for the bend.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
from mathutils import Matrix, Vector

import kit
from kit import GLASS, GLOW, Part, frame, text
from taxi import P, fascia, pane, side_poly

SIGN = "SIN SERVICIO"
TYRE = .48
FRONT, REAR = 10.0, -7.6       # ends of the sections, measured from the joint
GAP = .42                      # half length of the bellows

# Half cross-section, from the sill up to the middle of the roof.
HULL = [(1.20, .34), (1.275, .46), (1.275, 1.20), (1.255, 2.56), (1.215, 2.80), (1.04, 2.97), (.72, 3.01), (.36, 3.03), (0, 3.04)]
NOSE = [(1.12, 9.60, .36), (1.17, 9.66, .46), (1.17, 9.68, 1.20), (1.14, 9.50, 2.56), (1.11, 9.44, 2.78),
        (.98, 9.60, 2.87), (.70, 9.72, 2.92), (.36, 9.79, 2.94), (0, 9.81, 2.95)]
TAIL = [(1.14, -7.40, .36), (1.19, -7.44, .46), (1.19, -7.44, 1.20), (1.16, -7.38, 2.56), (1.12, -7.34, 2.78),
        (1.00, -7.44, 2.88), (.70, -7.50, 2.93), (.36, -7.53, 2.95), (0, -7.54, 2.96)]

FRONT_DOORS = [(8.12, 9.12), (3.30, 4.66)]
FRONT_WINDOWS = [(6.62, 7.98), (4.80, 6.48), (1.72, 3.16), (.62, 1.58)]
FRONT_AXLES = [7.22, 1.62]
REAR_DOORS = [(-3.30, -1.94)]
REAR_WINDOWS = [(-1.80, -.62), (-4.92, -3.44), (-6.56, -5.06)]
REAR_AXLES = [-5.10]
RED = ("bus_red", "bus_red_dk", "bus_red_lt")


def ids(*names):
    return {kit.NAMES.index(n) for n in names}


def box2d(l0, l1, z0, z1):
    return side_poly([(l0, z0), (l1, z0), (l1, z1), (l0, z1)])


def hull(end, joint, waist):
    """Half shell between the joint and one end, cut and painted."""
    part = Part()
    bm = part.bm
    near = joint
    flat = lambda l: [(w, l, z) for w, z in HULL]
    stations = sorted([flat(near), flat(waist), end], key=lambda s: s[0][1])
    part.loft([[P(*p) for p in s] for s in stations], "bus_red", closed=False)
    bulge = (0, .10, .12, .10) if end is NOSE else (0, -.05, -.06, -.05)
    part.loft(fascia(end, bulge), "bus_red", closed=False)
    part.weld(dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE")
    middle = (near + end[0][1]) / 2
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        reach = max(-abs(near - middle) + .6, min(abs(near - middle) - .6, -c.y - middle))
        if f.normal.dot(c - Vector((0, -(middle + reach), 1.6))) < 0:
            f.normal_flip()
    bm.normal_update()
    return part


def side(part, z0=0, z1=4, colors=None):
    wanted = ids(*colors) if colors else None
    return [f for f in part.bm.faces if f.is_valid and f.normal.x > .6 and z0 < f.calc_center_median().z < z1
            and (wanted is None or f[part.color] in wanted) and f.material_index == 0]


def flank(part, windows, doors, axles, span):
    """Glass band, windows, doors, arches and livery on one side."""
    low, high = 1.26, 2.50
    part.paint(part.cut(side(part, .3, 2.9), box2d(*span, low, high), "X"), "ink")
    for a, b in windows:
        start = a + (b - a) * .12
        glints = [side_poly([(l, 1.0), (l + w, 1.0), (l + w + .62, 2.7), (l + .62, 2.7)]) for l, w in ((start, .16), (start + .24, .05))]
        area = side(part, 1.0, 2.7, ("ink",))
        pane(part, area, box2d(a, b, 1.32, 2.44), "X", (-1, 0, 0), rim=.035, border="rubber", shines=glints)
        # Hopper vent across the top of each window.
        part.box((.02, b - a - .06, .035), (1.262, -(a + b) / 2, 2.13), "rubber")
    for a, b in doors:
        well = part.cut(side(part, .3, 2.7), box2d(a, b, .42, 2.50), "X")
        well, _ = part.sink(well, (-.045, 0, 0), "ink")
        part.paint(well, "bus_red_dk")
        half = (b - a) / 2
        for k in range(2):
            leaf = box2d(a + half * k + .03, a + half * (k + 1) - .03, .52, 2.42)
            panel = [f for f in side(part, .3, 2.7, ("bus_red_dk",)) if a < -f.calc_center_median().y < b]
            pane(part, panel, leaf, "X", (-1, 0, 0), rim=.05, border="plastic_lt")
        for s in (-1, 1):
            part.box((.03, .03, .62), (1.262, -(a + b) / 2 + s * .10, 1.30), "yellow", .006)
    for l in axles:
        ring = lambda r: side_poly([(l + r * math.cos(math.tau * (i + .5) / 14), .50 + r * math.sin(math.tau * (i + .5) / 14)) for i in range(14)])
        lip = part.cut(side(part, .2, 1.3), ring(.66), "X")
        part.cut(lip, ring(.60), "X")
        part.sink(part.rest, (.018, 0, 0), "bus_red_dk")
        hole = [f for f in part.bm.faces if f[part.mark] == 1]
        moved, _ = part.sink(hole, (-.50, 0, 0), "rubber")
        part.paint(moved, "rubber")
        for v in {v for f in moved for v in f.verts}:
            v.co.x = .74
    # Skirt, a pale pinstripe and panel seams.
    ends = (min(span) - 2, max(span) + 2)
    part.paint(part.cut(side(part, .3, 1.3, RED[:1]), box2d(*ends, .2, .66), "X"), "bus_red_dk")
    part.paint(part.cut(side(part, .3, 1.3, RED[:1]), box2d(*ends, 1.02, 1.09), "X"), "plate")
    for l in (span[0] + .9, sum(span) / 2 + .35, span[1] - 1.7):
        if not any(a - .05 < l < b + .05 for a, b in doors) and all(abs(l - x) > .72 for x in axles):
            part.paint(part.cut(side(part, .3, 1.02, RED), box2d(l - .007, l + .007, .3, 1.02), "X"), "ink")


def finish_half(part):
    """Close up: drop faces on the mirror plane, line the inside and mirror."""
    bm = part.bm
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.x) < 1e-4 for v in f.verts)], context="FACES")
    part.tidy(bm.faces[:])
    bm.normal_update()
    roof = [f for f in bm.faces if f.normal.z > .5 and f.calc_center_median().z > 2.75]
    part.paint(roof, "bus_grey")
    lining = Part()
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z > 1.0 and f.material_index == 0 and f[part.color] in ids("bus_red", "bus_grey", "ink"):
            pts = [Vector((v.co.x * .955, v.co.y * .992, 1.0 + (v.co.z - 1.0) * .965 - .01)) for v in f.verts]
            lining.face(pts[::-1], "bus_grey")
    part.add(lining)
    part.mirror()
    return part


def seats(part, rows, floor=.92):
    for l, turn in rows:
        for x in (-.86, .86):
            part.box((.72, .42, .09), (x, -l, floor + .42), "blue_wood", .02)
            part.box((.72, .07, .62), (x, -l + .22 * turn, floor + .74), "blue_wood_dk", .02)
            part.box((.08, .30, .38), (x * 1.18, -l, floor + .19), "plastic")


def poles(part, spots, floor=.92):
    for l in spots:
        for x in (-.44, .44):
            part.lathe([(.022, floor), (.022, 2.86)], 5, (x, -l, 0), "yellow", caps=(False, False))


def pod(part, l, length, width, height, color="bus_grey"):
    part.box((width, length, height), (0, -l, 3.03 + height / 2 - .03), color, .06, taper=(.90, .94))
    for i in range(3):
        part.box((width * .62, .05, .02), (0, -l + (i - 1) * .16, 3.03 + height - .025), "chrome_dk")


def front_section():
    part = hull(NOSE, GAP, 9.0)
    flank(part, FRONT_WINDOWS, FRONT_DOORS, FRONT_AXLES, (.56, 9.30))
    bm = part.bm
    face = lambda z0, z1, colors=RED: [f for f in bm.faces if f.is_valid and f.normal.y < -.35 and z0 < f.calc_center_median().z < z1
                                       and f[part.color] in ids(*colors)]
    # Black mask with the windscreen inside, lamps and lower grille.
    mask = part.cut(face(1.0, 3.0), [(-.09, 1.10), (1.20, 1.10), (1.17, 2.74), (-.09, 2.80)], "Y")
    part.paint(mask, "ink")
    pane(part, face(1.0, 3.0, ("ink",)), [(-.09, 1.20), (1.06, 1.22), (1.03, 2.34), (-.09, 2.36)], "Y", (0, .9, -.1), rim=.035,
         shines=[[(.30, 1.0), (.46, 1.0), (.90, 2.6), (.74, 2.6)], [(.54, 1.0), (.60, 1.0), (1.04, 2.6), (.98, 2.6)]])
    lamp = part.cut(face(.45, 1.1), [(.62, .66), (1.10, .70), (1.12, .92), (.70, .88)], "Y")
    lamp, _ = part.sink(lamp, (0, .03, 0), "ink")
    part.paint(lamp, "lens")
    part.paint(part.cut(lamp, [(.94, .5), (1.3, .5), (1.3, 1.1), (1.0, 1.1)], "Y"), "amber")
    grille = part.cut(face(.45, 1.1), [(-.09, .70), (.52, .70), (.56, .84), (-.09, .84)], "Y")
    grille, _ = part.sink(grille, (0, .04, 0), "ink")
    part.paint(grille, "plastic")
    finish_half(part)
    # Bumper following the plan of the nose.
    path = [(1.23, 9.10), (1.25, 9.52), (1.02, 9.86), (.60, 10.03), (0, 10.09), (-.60, 10.03), (-1.02, 9.86), (-1.25, 9.52), (-1.23, 9.10)]
    part.sweep([(-.10, 0), (.03, .02), (.05, .10), (.05, .24), (.0, .29), (-.10, .29)], [(-x, -l, .30) for x, l in path], "plastic", up=(0, 0, 1))
    # Destination box over the windscreen.
    part.box((1.86, .16, .34), (0, -9.90, 2.56), "ink", .025)
    text(part, SIGN, .185, frame((0, -9.985, 2.56), (1, 0, 0), (0, 0, 1)), "led", slot=GLOW, weight=1.15, gap=1.15)
    # Wipers, mirrors on curved arms, roof markers.
    for s in (1, -1):
        bar = [(-.010, -.008), (.010, -.008), (.010, .008), (-.010, .008)]
        part.sweep(bar, [(s * .52, -10.02, 1.16), (s * .46, -10.03, 1.55), (s * .28, -10.02, 1.86)], "ink", up=(0, 1, 0))
        part.sweep([(-.025, -.025), (.025, -.025), (.025, .025), (-.025, .025)], [(s * 1.10, -9.50, 2.72), (s * 1.36, -9.86, 2.76), (s * 1.44, -10.10, 2.62), (s * 1.44, -10.12, 2.44)], "bus_red_dk", up=(1, 0, .2))
        part.box((.25, .13, .46), (s * 1.44, -10.10, 2.22), "bus_red_dk", .03)
        part.box((.20, .012, .38), (s * 1.44, -10.030, 2.22), "chrome", .0)
        part.box((.10, .09, .05), (s * .92, -9.30, 2.955), "amber", .012)
    part.box((.60, .02, .17), (0, -10.145, .47), "plate", .006)
    text(part, "ZPL 157", .092, frame((0, -10.157, .47), (1, 0, 0), (0, 0, 1)), "ink", lift=.002, weight=1.2, gap=1.1)
    # Side destination boxes next to the front doors.
    for s in (1, -1):
        place = frame((s * 1.292, -7.30, 2.66), (0, s, 0), (0, 0, 1))
        part.box((.05, 1.30, .20), (s * 1.255, -7.30, 2.66), "ink", .01)
        text(part, SIGN, .115, place @ Matrix.Translation((0, 0, -.010)), "led", slot=GLOW, gap=1.1)
    # Cabin: floor, dashboard, driver's seat, passenger rows.
    part.box((2.34, 9.0, .06), (0, -5.0, .90), "plastic")
    part.box((2.0, .52, .42), (0, -9.42, 1.12), "plastic", .05)
    part.box((.56, .52, .12), (.62, -8.62, 1.34), "seat", .03)
    part.box((.54, .12, .78), (.62, -8.34, 1.72), "seat_dk", .03)
    seats(part, [(6.9, 1), (6.0, 1), (5.2, 1), (2.8, 1), (2.0, 1), (1.2, -1)])
    poles(part, (7.9, 4.6, 3.3, 1.0))
    pod(part, 5.6, 2.4, 1.5, .26)
    pod(part, 2.2, .9, .9, .14, "plate")
    pod(part, 8.0, .8, .8, .12, "plate")
    part.box((2.0, 8.8, .22), (0, -4.9, .40), "ink")
    part.box((2.36, .04, 2.48), (0, -GAP - .02, 1.66), "bellows_dk")
    return part


def rear_section():
    part = hull(TAIL, -GAP, -6.9)
    flank(part, REAR_WINDOWS, REAR_DOORS, REAR_AXLES, (-6.72, -.56))
    bm = part.bm
    face = lambda z0, z1, colors=RED: [f for f in bm.faces if f.is_valid and f.normal.y > .35 and z0 < f.calc_center_median().z < z1
                                       and f[part.color] in ids(*colors)]
    pane(part, face(1.2, 2.8), [(-.09, 1.62), (.92, 1.62), (.88, 2.42), (-.09, 2.42)], "Y", (0, -.9, 0), rim=.05,
         shines=[[(.20, 1.0), (.36, 1.0), (.80, 2.6), (.64, 2.6)]])
    vent = part.cut(face(.5, 1.6), [(-.09, .74), (.74, .74), (.74, 1.36), (-.09, 1.36)], "Y")
    vent, _ = part.sink(vent, (0, -.04, 0), "ink")
    part.paint(vent, "plastic")
    for z0, z1, color in ((.72, .98, "red_light"), (1.0, 1.14, "amber"), (1.16, 1.34, "red_light")):
        lamp = part.cut(face(.5, 1.6), [(.88, z0), (1.08, z0), (1.08, z1), (.88, z1)], "Y")
        lamp, _ = part.sink(lamp, (0, .012, 0), "ink")
        part.paint(lamp, color)
    finish_half(part)
    for i in range(5):
        part.box((1.44, .03, .035), (0, 7.60, .82 + i * .115), "ink")
    path = [(1.25, -6.9), (1.24, -7.40), (.70, -7.62), (-.70, -7.62), (-1.24, -7.40), (-1.25, -6.9)]
    part.sweep([(-.10, 0), (.03, .02), (.04, .10), (.04, .24), (.0, .29), (-.10, .29)], [(x, -l, .30) for x, l in path], "plastic", up=(0, 0, 1))
    part.box((1.30, .10, .24), (0, 7.62, 2.66), "ink", .02)
    text(part, SIGN, .135, frame((0, 7.676, 2.66), (-1, 0, 0), (0, 0, 1)), "led", slot=GLOW, gap=1.1)
    part.box((2.34, 6.7, .06), (0, 3.85, .90), "plastic")
    seats(part, [(-1.0, 1), (-1.7, 1), (-3.9, -1), (-4.7, 1), (-5.6, 1), (-6.4, 1)])
    poles(part, (-1.4, -3.4, -5.2))
    pod(part, -4.0, 2.2, 1.5, .26)
    pod(part, -1.4, .9, .9, .14, "plate")
    part.box((2.0, 6.6, .22), (0, 3.9, .40), "ink")
    part.box((2.36, .04, 2.48), (0, GAP + .02, 1.66), "bellows_dk")
    return part


def bellows(bend):
    """Accordion folds fanned between both sections; bend in degrees."""
    part = Part()
    folds = 9
    rings = []
    for i in range(folds * 2 + 1):
        t = i / (folds * 2)
        turn = Matrix.Rotation(math.radians(bend) * t, 4, "Z")
        # Keep the ring planes fanning around the joint without crossing.
        slide = GAP * (1 - 2 * t)
        k = .985 if i % 2 else .93
        half = [(1.27, .62), (1.27, 2.60), (1.20, 2.86), (1.02, 2.98), (0, 3.02)]
        ring = [(x * k, 1.7 + (z - 1.7) * k) for x, z in half] + [(-x * k, 1.7 + (z - 1.7) * k) for x, z in half[-2::-1]]
        rings.append([turn @ Vector((x, -slide, z)) for x, z in ring])
    part.loft(rings, "bellows", colors=lambda i, j: "bellows_dk" if i % 2 else "bellows")
    part.lathe([(.95, .30), (.95, .56)], 14, color="ink")
    return part


def wheel():
    part = Part()
    r = TYRE / math.cos(math.pi / 16)
    part.lathe([(.30, -.16), (r - .04, -.16), (r, -.11), (r, .10), (r - .04, .15), (.31, .16), (.29, .10)], 16, color="rubber", axis="X",
               colors=["rubber", "rubber", "ink", "rubber", "plastic", "chrome_dk"])
    part.lathe([(.29, .10), (.25, .06), (.17, .07), (.15, .13), (.09, .16)], 16, color="chrome", axis="X", colors=["chrome", "chrome_dk", "chrome", "chrome"], caps=(False, True))
    for i in range(8):
        a = math.tau * i / 8
        part.box((.03, .035, .035), (.085, .21 * math.cos(a), .21 * math.sin(a)), "chrome")
    return part


def build(bend=0):
    """`bend` turns the rear section around the joint, in degrees."""
    root = kit.empty("bus_articulado")
    tail = kit.empty("bus_rear_joint")
    tail.parent = root
    tail.rotation_euler = (0, 0, math.radians(bend))
    objects = [root, tail, front_section().finish("bus_front", root), rear_section().finish("bus_rear", tail), bellows(bend).finish("bus_bellows", root)]
    for axles, parent, label in ((FRONT_AXLES, root, "front"), (REAR_AXLES, tail, "rear")):
        for n, l in enumerate(axles):
            for s in (1, -1):
                obj = wheel().finish(f"bus_wheel_{label}_{n}_{'left' if s > 0 else 'right'}", parent)
                obj.location = (s * 1.09, -l, TYRE)
                if s < 0:
                    obj.rotation_euler = (0, 0, math.pi)
                objects.append(obj)
    return objects


VIEWS = {
    "front": ((9.5, -19.5, 3.4), (0, -4.0, 1.5), 40),
    "rear": ((-9.5, 17.0, 4.6), (0, 1.0, 1.5), 40),
    "side": ((27, -1.2, 1.9), (0, -1.2, 1.6), 50),
    "nose": ((2.6, -14.8, 1.9), (0, -9.6, 1.7), 42),
    "close": ((5.6, -9.6, 1.8), (.6, -7.4, 1.7), 38),
    "joint": ((6.2, 1.2, 3.6), (.6, 0, 1.7), 38),
}

if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    look = wanted and wanted[0] == "look"
    objects = build(24 if "bent" in wanted else 0)
    print("STATS", kit.stats(objects))
    if look:
        for obj in objects:
            if obj.type == "MESH":
                print("STATS", obj.name, kit.stats([obj])[0])
        kit.stage()
        for view in [w for w in wanted[2:] if w != "bent"]:
            kit.shoot(os.path.join(wanted[1], f"bus_{view}.png"), *VIEWS[view], samples=24)
    else:
        kit.save_blend("bus_articulado")
        print("EXPORT", kit.export("bus_articulado", objects))
