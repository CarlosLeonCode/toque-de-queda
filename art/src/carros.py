"""Private cars of Bogotá: sedan, compact hatchback and double-cab pickup.

No real brand. Yellow plates, the driver's door opens on all three, and so does
the boot of the sedan, which is hollow so that loot fits inside.

Run: Blender --background --factory-startup --python carros.py -- [NAME...]
     ... -- look DIR NAME VIEW... [open]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
from kit import Part, frame
import vehiculos as v
from vehiculos import Shell, inset2d, side_poly

V = Vector


def slab(l, *points):
    """Station with every point at the same distance forward."""
    return [(w, l, z) for w, z in points]


def nose_of(lower, *upper):
    return list(lower) + list(upper)


# Each station runs sill, rocker, crease, shoulder, belt, rail, edge, mid, centre.
_SEDAN_BACK = [(.785, -1.55, .24), (.815, -1.55, .37), (.835, -1.55, .64), (.820, -1.55, .87), (.775, -1.55, 1.02)]
_SEDAN_COWL = [(.795, .92, .24), (.825, .92, .37), (.845, .92, .64), (.820, .93, .84), (.775, 1.02, .945)]
SEDAN = [
    [(.70, -2.02, .28), (.745, -2.06, .40), (.775, -2.10, .64), (.765, -2.10, .86), (.725, -2.075, 1.02),
     (.64, -2.105, 1.045), (.50, -2.13, 1.055), (.26, -2.145, 1.060), (0, -2.15, 1.062)],
    nose_of(_SEDAN_BACK, (.735, -1.58, 1.035), (.64, -1.64, 1.045), (.33, -1.70, 1.055), (0, -1.72, 1.060)),
    nose_of(_SEDAN_BACK, (.640, -1.04, 1.395), (.545, -1.06, 1.465), (.28, -1.08, 1.492), (0, -1.09, 1.500)),
    slab(-.80, (.795, .24), (.825, .37), (.845, .64), (.830, .86), (.785, .995), (.665, 1.430), (.565, 1.505), (.30, 1.536), (0, 1.540)),
    slab(-.05, (.795, .24), (.825, .37), (.845, .64), (.830, .86), (.785, .980), (.668, 1.432), (.567, 1.508), (.30, 1.538), (0, 1.542)),
    nose_of(_SEDAN_COWL, (.650, .40, 1.415), (.550, .46, 1.482), (.29, .52, 1.508), (0, .54, 1.515)),
    nose_of(_SEDAN_COWL, (.750, 1.08, .957), (.68, 1.16, .970), (.35, 1.26, .990), (0, 1.29, 1.000)),
    [(.785, 1.50, .24), (.815, 1.50, .37), (.835, 1.51, .62), (.810, 1.53, .82), (.745, 1.55, .895),
     (.69, 1.57, .915), (.585, 1.60, .935), (.30, 1.65, .955), (0, 1.67, .962)],
    [(.69, 1.93, .28), (.74, 1.965, .40), (.765, 2.00, .60), (.742, 1.995, .745), (.69, 1.965, .810),
     (.62, 2.00, .825), (.49, 2.05, .838), (.255, 2.085, .848), (0, 2.10, .852)],
]
_SMALL_COWL = [(.760, .84, .22), (.790, .84, .35), (.810, .84, .62), (.785, .86, .80), (.742, .96, .905)]
COMPACT = [
    [(.66, -1.62, .26), (.71, -1.665, .38), (.735, -1.70, .62), (.725, -1.70, .84), (.685, -1.675, 1.02),
     (.60, -1.69, 1.040), (.46, -1.715, 1.048), (.24, -1.73, 1.052), (0, -1.735, 1.054)],
    [(.750, -1.38, .22), (.780, -1.38, .35), (.800, -1.38, .62), (.785, -1.38, .86), (.735, -1.40, 1.02),
     (.620, -1.42, 1.355), (.525, -1.47, 1.420), (.275, -1.50, 1.448), (0, -1.51, 1.455)],
    slab(-.72, (.760, .22), (.790, .35), (.810, .62), (.792, .84), (.748, .985), (.640, 1.395), (.545, 1.468), (.29, 1.500), (0, 1.505)),
    slab(.02, (.760, .22), (.790, .35), (.810, .62), (.790, .82), (.750, .950), (.642, 1.400), (.547, 1.475), (.29, 1.507), (0, 1.512)),
    nose_of(_SMALL_COWL, (.622, .34, 1.380), (.525, .41, 1.448), (.278, .47, 1.476), (0, .49, 1.484)),
    nose_of(_SMALL_COWL, (.715, 1.02, .918), (.65, 1.10, .932), (.335, 1.20, .952), (0, 1.23, .960)),
    [(.750, 1.30, .22), (.780, 1.30, .35), (.797, 1.31, .60), (.770, 1.33, .775), (.700, 1.35, .838),
     (.65, 1.37, .856), (.55, 1.40, .874), (.285, 1.45, .892), (0, 1.47, .898)],
    [(.655, 1.62, .25), (.70, 1.655, .37), (.722, 1.685, .56), (.70, 1.68, .695), (.645, 1.645, .755),
     (.58, 1.685, .768), (.455, 1.725, .778), (.24, 1.755, .786), (0, 1.765, .790)],
]
_CAB_COWL = [(.75, 1.00, .38), (.79, 1.00, .50), (.818, 1.00, .80), (.800, 1.00, .985), (.765, 1.08, 1.090)]
CAB = [
    [(.73, -.850, .40), (.775, -.855, .52), (.800, -.860, .80), (.792, -.862, 1.02), (.760, -.862, 1.160),
     (.70, -.870, 1.170), (.55, -.875, 1.172), (.28, -.880, 1.174), (0, -.880, 1.175)],
    [(.75, -.78, .38), (.79, -.78, .50), (.815, -.78, .80), (.805, -.78, 1.02), (.770, -.78, 1.160),
     (.665, -.80, 1.615), (.565, -.80, 1.685), (.30, -.80, 1.715), (0, -.80, 1.720)],
    slab(-.05, (.75, .38), (.79, .50), (.818, .80), (.808, 1.02), (.772, 1.150), (.672, 1.635), (.570, 1.708), (.30, 1.738), (0, 1.742)),
    nose_of(_CAB_COWL, (.655, .58, 1.615), (.555, .62, 1.680), (.295, .67, 1.706), (0, .69, 1.712)),
    nose_of(_CAB_COWL, (.740, 1.14, 1.102), (.67, 1.21, 1.115), (.345, 1.29, 1.135), (0, 1.32, 1.145)),
    [(.75, 1.60, .40), (.795, 1.60, .52), (.822, 1.60, .80), (.800, 1.62, .975), (.745, 1.63, 1.045),
     (.69, 1.65, 1.062), (.585, 1.68, 1.078), (.30, 1.72, 1.095), (0, 1.74, 1.100)],
    [(.70, 2.22, .44), (.745, 2.25, .54), (.770, 2.28, .76), (.752, 2.28, .92), (.70, 2.25, .985),
     (.63, 2.28, 1.000), (.49, 2.31, 1.012), (.255, 2.335, 1.020), (0, 2.345, 1.023)],
]
BED_AT = -1.70      # the bed is built round the origin and moved here
_BED = [(.80, .74), (.792, .98), (.775, 1.130), (.74, 1.150), (.50, 1.150), (.26, 1.150), (0, 1.150)]
BED = [slab(l, (.735, .42), (.780, .52), *_BED) for l in (-.80, .80)]

CARS = {
    "sedan": dict(
        stations=SEDAN, paint="gris", plate="ZPL 417", cowl=6, axles=(1.36, -1.29), wheel=(.31, .185, "alloy"), track=.725, arch=.365, belt=1.07,
        front_window=[(.835, .985), (-.035, 1.008), (-.035, 1.398), (.320, 1.385)],
        rear_window=[(-.135, 1.010), (-1.22, 1.040), (-.98, 1.375), (-.135, 1.398)],
        door=[(.855, .965), (.855, .66), (.800, .345), (-.095, .345), (-.095, 1.010)], hinge=(.825, -.855, 0),
        shut=[(-.095, .345), (-.800, .345), (-.850, .50), (-.980, .70), (-1.25, .86), (-1.25, 1.035)],
        windscreen=[(-.09, 1.012), (.635, .980), (.525, 1.452), (-.09, 1.488)],
        backlight=[(-.09, 1.090), (.605, 1.078), (.520, 1.435), (-.09, 1.470)],
        cowl_line=[(-.02, -1.345), (.36, -1.312), (.685, -1.21), (.755, -1.10), (.755, -1.0), (-.02, -1.0)],
        bonnet=((.665, -1.13), (.600, -2.02)),
        headlamp=([(.37, .655), (.86, .615), (.86, .822), (.45, .805)], [(2.10, .630), (2.10, .800), (1.70, .820), (1.79, .685)], (.53, .86), .660),
        tail=([(.585, .700), (.88, .680), (.88, 1.000), (.610, .990)], [(-2.22, .690), (-2.22, 1.000), (-1.95, .985), (-2.00, .720)], (.60, 1.04), (.800, .860, .920)),
        grille=[(-.01, .690), (.335, .690), (.360, .795), (-.01, .812)], bars=((.722, 2.131), (.770, 2.127)), bar=.325, badge=(2.128, .746),
        cabin=dict(half=.725, dash=.70, cowl=1.245, front=.16, back=-.78, lift=.02, roof=1.385),
        handles=((.826, .030, .905), (.822, -1.105, .925)), mirror=(.775, -.800, 1.005), pillar=None),
    "compacto": dict(
        stations=COMPACT, paint="blanco", plate="ZPL 306", cowl=5, axles=(1.20, -1.18), wheel=(.29, .175, "alloy"), track=.700, arch=.343, belt=1.03,
        front_window=[(.790, .945), (-.005, .975), (-.005, 1.368), (.265, 1.350)],
        rear_window=[(-.100, .980), (-1.10, 1.045), (-1.02, 1.315), (-.100, 1.365)],
        door=[(.805, .925), (.805, .62), (.750, .320), (-.055, .320), (-.055, .975)], hinge=(.788, -.805, 0),
        shut=[(-.055, .320), (-.700, .320), (-.765, .50), (-.900, .70), (-1.14, .84), (-1.14, 1.035)],
        windscreen=[(-.09, .972), (.605, .942), (.500, 1.418), (-.09, 1.458)],
        backlight=[(-.09, 1.110), (.555, 1.100), (.490, 1.365), (-.09, 1.402)],
        cowl_line=[(-.02, -1.285), (.345, -1.252), (.655, -1.15), (.720, -1.04), (.720, -.94), (-.02, -.94)],
        bonnet=((.635, -1.07), (.560, -1.69)),
        headlamp=([(.37, .600), (.85, .565), (.85, .775), (.46, .745)], [(1.80, .585), (1.80, .765), (1.36, .812), (1.50, .660)], (.48, .80), .650),
        tail=([(.560, .700), (.84, .680), (.84, 1.000), (.600, 1.000)], [(-1.82, .700), (-1.82, 1.000), (-1.49, .995), (-1.57, .730)], (.60, 1.04), (.790, .840, .890)),
        grille=[(-.01, .655), (.300, .655), (.340, .718), (-.01, .730)], bars=((.692, 1.794),), bar=.300, badge=(1.792, .692),
        cabin=dict(half=.675, dash=.64, cowl=1.185, front=.13, back=-.74, lift=-.018, roof=1.360),
        handles=((.789, .065, .872), (.787, -1.010, .905)), mirror=(.742, -.750, .965), pillar=None),
    "camioneta": dict(
        stations=CAB, paint="blanco", plate="ZPL 529", cowl=4, axles=(1.55, -1.62), wheel=(.35, .225, "alloy"), track=.690, arch=.410, belt=1.19,
        front_window=[(.900, 1.135), (.085, 1.152), (.085, 1.597), (.490, 1.585)],
        rear_window=[(-.015, 1.155), (-.665, 1.165), (-.645, 1.570), (-.015, 1.595)],
        door=[(.945, 1.110), (.945, .82), (.900, .500), (.030, .500), (.030, 1.155)], hinge=(.795, -.945, 0),
        shut=[(.030, .500), (-.735, .500), (-.735, 1.155)],
        windscreen=[(-.09, 1.158), (.625, 1.128), (.530, 1.652), (-.09, 1.684)],
        backlight=[(-.09, 1.215), (.560, 1.212), (.500, 1.645), (-.09, 1.668)],
        cowl_line=[(-.02, -1.375), (.355, -1.342), (.675, -1.26), (.745, -1.16), (.745, -1.06), (-.02, -1.06)],
        bonnet=((.655, -1.18), (.600, -2.28)),
        headlamp=([(.420, .775), (.86, .760), (.86, .955), (.420, .965)], [(2.38, .770), (2.38, .955), (2.05, .968), (2.05, .790)], (.70, 1.02), .660),
        tail=None,
        grille=[(-.01, .790), (.365, .790), (.365, .965), (-.01, .975)], bars=((.835, 2.379), (.880, 2.376), (.925, 2.372)), bar=.350, badge=(2.376, .880),
        cabin=dict(half=.710, dash=.78, cowl=1.275, front=.26, back=-.42, floor=.55, lift=.165, roof=1.580),
        handles=((.807, .150, 1.065), (.806, -.640, 1.070)), mirror=(.765, -.890, 1.150), pillar=None),
}
for _car in CARS.values():
    _car["door_top"] = inset2d(side_poly(_car["front_window"]), -.026)


def glints(l, z0, z1, width=.10):
    """Slanted light on a side window, painted rather than reflected."""
    k = (z1 - z0) * .45
    return [side_poly([(l, z0), (l + width, z0), (l + width + k, z1), (l + k, z1)])]


def shell(car, paint):
    s = CARS[car]
    part = Shell(s["stations"], paint)
    low, high = s["front_window"][0][1] - .1, s["front_window"][2][1] + .1
    part.side_window(side_poly(s["front_window"]), glints(s["front_window"][1][0] + .14, low, high))
    part.side_window(side_poly(s["rear_window"]), glints(s["rear_window"][1][0] + .42, low, high))
    part.windscreen(s["windscreen"], [[(.20, low), (.34, low), (.60, high), (.46, high)]])
    part.backlight(s["backlight"], [[(.16, low), (.28, low), (.50, high), (.38, high)]])
    part.tidy(part.bm.faces[:], 5)
    front, rear = s["axles"]
    r = s["wheel"][0]
    part.arches((front,) if car == "camioneta" else (front, rear), r, s["arch"])
    # The groove behind the B pillar is cut on the flank that has no door too.
    door = s["door"]
    lines = list(zip(door, door[1:])) + list(zip(s["shut"], s["shut"][1:]))
    lines[0] = ((door[0][0], door[0][1] - .03), door[1])
    part.grooves(lines, z=(.2, 1.17 if car == "camioneta" else 1.05))
    lamp, flank, z, split = s["headlamp"]
    low = min(q for _, q in lamp) + .062
    part.lamp(lamp, flank, -1, z, "lens", accents=[([(split, z[0]), (.95, z[0]), (.95, low), (split, low)], "amber"), ([(split + .03, low), (.95, low), (.95, z[1]), (split + .07, z[1])], "chrome")])
    if s["tail"]:
        lamp, flank, z, (a, b, c) = s["tail"]
        part.lamp(lamp, flank, 1, z, "red_light", accents=[([(.4, a), (.95, a), (.95, b), (.4, b)], "lens"), ([(.4, b), (.95, b), (.95, c), (.4, c)], "amber")])
    lows = [p[1] for p in s["grille"]]
    hole, _ = part.sink(part.cut(part.front(min(lows) - .2, max(lows) + .1), s["grille"], "Y"), (0, .035, 0), "rubber")
    part.paint(hole, "ink")
    cowl = s["stations"][s["cowl"]]
    a, b = s["bonnet"]
    part.paint(part.cut(part.top(cowl[6][1] - .10, 3, .7, cowl[8][2] + .03), v.band(a, b, .012), "Z"), "ink")
    hood = [f for f in part.bm.faces if f.normal.z > .8 and f.calc_center_median().z < cowl[8][2] + .01 and f.calc_center_median().y < 0 and f[part.color] in v.ids(part.base, "ink")]
    part.paint(part.cut(hood, s["cowl_line"], "Z"), "plastic")
    if car == "compacto":
        for a, b in (((.555, 1.060), (.520, .620)), ((.520, .620), (-.01, .620))):
            part.paint(part.cut(part.rear(.4, 1.1), v.band(a, b, .012), "Y"), "ink")
    part.clean_seam()
    # Last cuts: tidying afterwards would dissolve the outlines that swing.
    for outline in (side_poly(door), s["door_top"]):
        part.cut([f for f in part.bm.faces if f.calc_center_median().x > .56 and abs(f.normal.x) > .3], outline, "X")
    if car == "sedan":
        part.cut(part.top(-3, LID["l"] + .1, .98, 1.10), [(-.01, -LID["l"]), (LID["half"], -LID["l"]), (LID["half"], 2.6), (-.01, 2.6)], "Z")
        part.cut(part.rear(.40, 1.10), [(-.01, LID["low"]), (LID["half"], LID["low"]), (LID["half"], 1.3), (-.01, 1.3)], "Y")
    return part


# -- boot of the sedan ----------------------------------------------------------
LID = dict(l=-1.780, half=.560, low=.690)


def boot(body):
    """Take the lid out and line the hole; the lid hinges on its front edge."""
    def on_lid(f):
        c = f.calc_center_median()
        return abs(c.x) < LID["half"] and c.y > -LID["l"] and c.z > LID["low"] and f.normal.z + f.normal.y > .5
    lid = v.lift_out(body, [f for f in body.bm.faces if on_lid(f)], (0, -.030, -.040), body.dark, "plastic")
    floor, top, sill = .46, 1.018, .668
    plan = [(.575, -2.075), (.575, -1.675), (.430, -1.675), (.430, -1.300), (-.430, -1.300), (-.430, -1.675), (-.575, -1.675), (-.575, -2.075), (-.26, -2.110), (.26, -2.110)]
    corners = [V((x, -l, 0)) for x, l in plan]
    lift = lambda p, z: V((p.x, p.y, z))
    middle, made = V((0, 1.75, 0)), []
    for i, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
        high = sill if i >= 7 else top
        made.append(body.face([lift(a, floor), lift(b, floor), lift(b, high), lift(a, high)], "plastic_lt"))
    made.append(body.face([lift(p, floor) for p in reversed(corners)], "stone_dk"))
    for f in made:
        f.normal_update()
        c = f.calc_center_median()
        want = V((0, 0, 1)) if abs(f.normal.z) > .7 else V((middle.x - c.x, middle.y - c.y, 0))
        if f.normal.dot(want) < 0:
            f.normal_flip()
    return lid, (0, -LID["l"], 1.055)


# -- bed of the pickup ------------------------------------------------------------
def bed(paint, axle, r, hub):
    """Open box with its own skin, wheel housings, tailgate and lamps."""
    part = Shell(BED, paint, nose=(0, 0, 0, 0), tail=(0, 0, 0, 0))
    local = axle - BED_AT
    part.arches((local,), hub, r)
    part.lamp([(.660, .640), (.86, .640), (.86, .985), (.660, .985)], [(-.86, .640), (-.86, .985), (-.725, .985), (-.725, .640)], 1, (.5, 1.1), "red_light",
              accents=[([(.4, .760), (.95, .760), (.95, .820), (.4, .820)], "lens"), ([(.4, .820), (.95, .820), (.95, .880), (.4, .880)], "amber")])
    for a, b in (((.625, 1.13), (.625, .560)), ((.625, .560), (-.01, .560))):
        part.paint(part.cut(part.rear(.4, 1.15), v.band(a, b, .012), "Y"), "ink")
    part.sink(part.cut(part.rear(.5, 1.15), [(-.01, .690), (.500, .690), (.500, 1.030), (-.01, 1.030)], "Y"), (0, -.012, 0), part.dark)
    part.clean_seam()
    # The opening, the rim round it and the box below.
    half, l0, l1, floor, top = .700, -.745, .755, .770, 1.150
    hole = part.cut(part.top(-1, 1, 1.10, 1.20), [(-.01, -l1), (half, -l1), (half, -l0), (-.01, -l0)], "Z")
    kit.bmesh.ops.delete(part.bm, geom=hole, context="FACES")
    part.paint(part.top(-1, 1, 1.12, 1.20), "plastic")
    part.mirror()
    ring = [V((half, -l1, 0)), V((half, -l0, 0)), V((-half, -l0, 0)), V((-half, -l1, 0))]
    lift = lambda p, z: V((p.x, p.y, z))
    for a, b in zip(ring, ring[1:] + ring[:1]):
        face = part.face([lift(a, top), lift(a, floor), lift(b, floor), lift(b, top)], part.dark)
        face.normal_update()
        c = face.calc_center_median()
        if face.normal.dot(V((-c.x, -c.y, 0))) < 0:
            face.normal_flip()
    base = part.face([lift(p, floor) for p in ring], "plastic")
    base.normal_update()
    if base.normal.z < 0:
        base.normal_flip()
    # Ribs of the floor and the housings of the rear wheels.
    for x in (-.40, -.20, 0, .20, .40):
        part.box((.045, l1 - l0 - .06, .014), (x, -(l0 + l1) / 2, floor + .007), "rubber")
    for s in (1, -1):
        part.box((.27, .74, .11), (s * .575, -local, floor + .05), part.dark, taper=(.94, .84))
    part.box((.17, .022, .045), (0, .812, 1.080), "ink")
    return part


# -- the rest ---------------------------------------------------------------------
def bumpers(part, car, tail_station):
    base, dark = part.base, part.dark
    if car == "camioneta":
        profile = [(-.07, .420), (.050, .405), (.105, .450), (.118, .560), (.118, .640), (.100, .715), (.080, .742), (-.07, .755)]
        front = v.bumper(part, CAB[-1], 1, part.nose, profile, ["plastic", "plastic", base, base, base, base, base], ink=(2,), tuck=.3)
        return front, None
    if car == "sedan":
        profile = [(-.07, .240), (.025, .225), (.060, .265), (.066, .365), (.066, .450), (.058, .520), (.040, .565), (-.07, .590)]
    else:
        profile = [(-.07, .215), (.025, .200), (.056, .240), (.062, .370), (.062, .430), (.054, .490), (.038, .530), (-.07, .550)]
    colors = [dark, "plastic", base, base, base, base, base]
    front = v.bumper(part, part.stations[-1], 1, part.nose, profile, colors, ink=(2,), tuck=.3)
    rear = v.bumper(part, part.stations[0], -1, part.tail, profile, ["plastic", "plastic", "plastic", base, base, base, base], tuck=.3)
    return front, rear


def trim(part, car, door, ends, paint, lid):
    s = CARS[car]
    base = paint[0]
    for side in (1, -1):
        flip = Matrix.Diagonal((side, 1, 1, 1))
        front, rear = Part(), Part()
        v.wing_mirror(front, s["mirror"], "ink" if car == "sedan" else base)
        (x, l, z), (x2, l2, z2) = s["handles"]
        v.handle(front, x, l, z, base if car != "camioneta" else "ink")
        v.handle(rear, x2, l2, z2, base if car != "camioneta" else "ink")
        (door if side > 0 else part).add(front, flip)
        part.add(rear, flip)
    half, deep = s["bar"], .034
    for z, l in s["bars"]:
        part.sweep([(-.011, -.008), (.011, -.008), (.011, .008), (-.011, .008)], [(-half, -l + deep, z), (0, -l, z), (half, -l + deep, z)], "chrome_dk" if car == "sedan" else "chrome")
    l, z = s["badge"]
    part.lathe([(.040, 0), (.040, .014), (.028, .020)], 6, (0, -l + .004, z), "chrome", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"))
    cowl = s["stations"][s["cowl"]]
    for x0, x1 in ((.52, .06), (-.02, -.46)):
        v.wiper(part, cowl, s["stations"][s["cowl"] - 1], x0, x1)
    v.plate(part, frame((0, ends[0] - .006, .640 if car == "camioneta" else .420), (1, 0, 0), (0, 0, 1)), s["plate"], "yellow")
    if car == "sedan":
        v.plate(lid, frame((0, 2.188, .800), (-1, 0, 0), (0, 0, 1)), s["plate"], "yellow")
        lid.box((.36, .026, .026), (0, 2.180, .912), "chrome")
        part.box((.26, .05, .022), (0, 1.310, 1.090), "red_light")
        part.sweep([(-.004, -.004), (.004, -.004), (.004, .004), (-.004, .004)], [(0, -.36, 1.515), (0, -.08, 1.76)], "ink")
        v.rod(part, [(-.48, 1.95, .225), (-.48, 2.22, .215)], .024, "chrome_dk")
    elif car == "compacto":
        v.plate(part, frame((0, 1.782, .800), (-1, 0, 0), (0, 0, 1)), s["plate"], "yellow")
        part.box((.36, .026, .026), (0, 1.778, .912), "chrome")
        # Spoiler on the edge of the roof, with the third brake light.
        part.loft([[V((x * k, y, z)) for x, y, z in ((-.50, 1.40, 1.445), (.50, 1.40, 1.445), (.48, 1.62, 1.430), (-.48, 1.62, 1.430), )] for k in (1,)] + [[V(p) for p in ((-.50, 1.42, 1.470), (.50, 1.42, 1.470), (.48, 1.62, 1.448), (-.48, 1.62, 1.448))]], base)
        part.box((.22, .012, .014), (0, 1.622, 1.439), "red_light")
        part.sweep([(-.004, -.004), (.004, -.004), (.004, .004), (-.004, .004)], [(0, .96, 1.490), (0, 1.16, 1.63)], "ink")
        part.sweep([(-.009, -.006), (.009, -.006), (.009, .008), (-.009, .008)], [(0, 1.735, 1.075), (.33, 1.680, 1.170)], "ink")
        v.rod(part, [(-.42, 1.58, .205), (-.42, 1.80, .195)], .022, "chrome_dk")


def underbody(part, car):
    if car == "camioneta":
        part.box((1.30, 1.50, .14), (0, -.10, .520), "ink")
        part.box((.84, 4.55, .16), (0, .10, .500), "ink")
        v.rod(part, [(-.60, 1.62, .35), (.60, 1.62, .35)], .060, "ink", 6)
        v.rod(part, [(-.66, 1.95, .42), (-.66, 2.44, .40)], .030, "chrome_dk")
        # Step bumper and side steps.
        part.box((1.50, .15, .16), (0, 2.555, .500), "steel", .016)
        part.box((1.30, .13, .012), (0, 2.555, .586), "plastic")
        for s in (1, -1):
            part.box((.13, 1.62, .045), (s * .800, -.10, .400), "plastic", .010)
            part.box((.10, .05, .08), (s * .72, -.60, .430), "ink")
            part.box((.10, .05, .08), (s * .72, .40, .430), "ink")
    else:
        l = CARS[car]["stations"][-1][8][1]
        part.box((1.34, 1.55, .16), (0, 0, .310), "ink")
        part.box((.84, 2 * l - .40, .16), (0, .03, .305), "ink")


def build(name="sedan", paint=None, swing=0, lid=0):
    """`paint` is a key of vehiculos.PAINTS. `swing` opens the driver's door and
    `lid` the boot of the sedan, in degrees."""
    s = CARS[name]
    paint = v.PAINTS[paint or s["paint"]]
    body = shell(name, paint)
    ends = bumpers(body, name, s["stations"][0])
    body.mirror()
    body.bm.normal_update()
    door = body.take_door(1, (side_poly(s["door"]), s["door_top"]))
    hinged = [("door_left", door, s["hinge"], "Z", -swing)]
    hatch = None
    if name == "sedan":
        hatch, hinge = boot(body)
        hinged.append(("boot", hatch, hinge, "X", lid))
    body.line_roof(s["belt"])
    v.interior(body, **s["cabin"])
    # Trim of the right front door, which does not open and has no skin of its own.
    c = s["cabin"]
    l0, l1, low, high = c["front"] - .16, c["dash"] + .10, c.get("floor", .40), 1.01 + c["lift"]
    body.box((.02, l1 - l0, high - low), (.005 - c["half"], -(l0 + l1) / 2, (low + high) / 2), "plastic")
    if name == "sedan":
        body.box((1.32, .54, .024), (0, 1.400, 1.012), "seat_dk")
    r, width, rim = s["wheel"]
    front, rear = s["axles"]
    if name == "camioneta":
        body.add(bed(paint, rear, s["arch"], r), Matrix.Translation((0, -BED_AT, 0)))
        v.plate(body, frame((0, 2.640, .500), (-1, 0, 0), (0, 0, 1)), s["plate"], "yellow")
    trim(body, name, door, ends, paint, hatch)
    underbody(body, name)
    return v.assemble(name, body, hinged, v.four_wheels(lambda: v.wheel(r, width, rim), s["track"], front, rear, r))


DELIVERIES = ("sedan", "compacto", "camioneta")
VIEWS = {
    "front": ((3.6, -4.6, 1.62), (0, -.05, .72), 48),
    "rear": ((-3.4, 4.6, 1.62), (0, .05, .72), 48),
    "side": ((8.6, 0, 1.3), (0, 0, .78), 62),
    "nose": ((.0, -6.6, 1.62), (0, 0, .75), 85),
    "tail": ((.0, 6.6, 1.62), (0, 0, .75), 85),
    "door": ((2.7, -1.0, 1.62), (.35, -.25, .80), 35),
    "boot": ((1.2, 3.9, 1.72), (0, 1.9, .75), 42),
    "deck": ((1.3, 2.6, 2.3), (.4, 1.65, 1.0), 45),
    "bed": ((-2.0, 4.1, 2.1), (0, 1.6, .85), 40),
}

if __name__ == "__main__":
    wanted = kit.args()
    if wanted and wanted[0] == "look":
        kit.reset()
        pose = dict(swing=62, lid=72) if "open" in wanted else {}
        objects = build(wanted[2], **pose)
        print("STATS", kit.stats(objects), [(o.name, kit.stats([o])[0]) for o in objects if o.type == "MESH"])
        v.look(wanted[1], wanted[2], VIEWS, [w for w in wanted[3:] if w != "open"])
    else:
        for file in wanted or DELIVERIES:
            kit.reset()
            v.deliver(file, build(file))
