"""Bogotá taxi: a small, upright five-door hatchback, no real brand.

No sign on the roof. The white plate goes on the rear doors, SERVICIO PÚBLICO
on the front ones and the side number below, as the city asks.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
from kit import Part, frame, text
import vehiculos as v
from vehiculos import P, Shell, circle, fascia, holds, inset2d, pane, side_poly, strip  # noqa: F401 (shared with bus_articulado)

PLATE, NUMBER = "ZPL 023", "50437"
FRONT, REAR, WHEEL_R = 1.15, -1.19, .285

# Each station runs sill, rocker, crease, shoulder, belt, rail, edge, mid, centre.
STATIONS = [
    [(.655, -1.60, .25), (.700, -1.645, .37), (.725, -1.68, .60), (.715, -1.685, .80), (.680, -1.665, .945),
     (.60, -1.695, .965), (.46, -1.725, .972), (.24, -1.745, .976), (0, -1.75, .978)],
    [(.745, -1.40, .22), (.772, -1.40, .35), (.790, -1.40, .60), (.775, -1.40, .82), (.735, -1.42, .955),
     (.632, -1.475, 1.43), (.535, -1.54, 1.50), (.28, -1.58, 1.532), (0, -1.59, 1.54)],
    [(.755, -.78, .22), (.782, -.78, .35), (.800, -.78, .60), (.785, -.78, .82), (.745, -.78, .945),
     (.645, -.78, 1.450), (.550, -.78, 1.538), (.29, -.78, 1.574), (0, -.78, 1.578)],
    [(.755, -.06, .22), (.782, -.06, .35), (.800, -.06, .60), (.785, -.06, .82), (.747, -.06, .930),
     (.647, -.06, 1.452), (.552, -.06, 1.540), (.29, -.06, 1.576), (0, -.06, 1.580)],
    [(.755, .80, .22), (.782, .80, .35), (.800, .80, .60), (.775, .81, .80), (.735, .89, .900),
     (.630, .37, 1.435), (.533, .42, 1.508), (.28, .47, 1.538), (0, .49, 1.547)],
    [(.755, .80, .22), (.782, .80, .35), (.800, .80, .60), (.775, .81, .80), (.735, .89, .900),
     (.710, .94, .912), (.645, 1.01, .925), (.33, 1.09, .945), (0, 1.12, .955)],
    [(.745, 1.23, .22), (.775, 1.23, .35), (.790, 1.24, .60), (.765, 1.26, .780), (.700, 1.28, .845),
     (.650, 1.30, .865), (.550, 1.33, .885), (.285, 1.38, .905), (0, 1.40, .912)],
    [(.655, 1.53, .25), (.700, 1.565, .37), (.722, 1.595, .57), (.700, 1.59, .715), (.650, 1.56, .778),
     (.585, 1.60, .792), (.46, 1.64, .802), (.24, 1.675, .812), (0, 1.685, .815)],
]
DOOR_LOW = side_poly([(.742, .915), (.742, .62), (.690, .315), (-.070, .315), (-.070, .955)])
FRONT_WINDOW = side_poly([(.725, .938), (-.015, .955), (-.015, 1.418), (.290, 1.405)])
REAR_WINDOW = side_poly([(-.115, .957), (-1.190, .985), (-1.075, 1.395), (-.115, 1.418)])
DOOR_TOP = inset2d(FRONT_WINDOW, -.026)
HINGE = (.775, -.742, 0)


def shell():
    part = Shell(STATIONS, v.PAINTS["taxi"])
    # Slanted glints, painted rather than reflected, as the flat style asks.
    glints = [side_poly([(l, .9), (l + w, .9), (l + w + .26, 1.5), (l + .26, 1.5)]) for l, w in ((.10, .09), (-.62, .10))]
    part.side_window(FRONT_WINDOW, glints[:1])
    part.side_window(REAR_WINDOW, glints[1:])
    part.windscreen([(-.09, .966), (.600, .934), (.508, 1.478), (-.09, 1.520)], [[(.20, .9), (.34, .9), (.62, 1.6), (.48, 1.6)]])
    part.backlight([(-.09, 1.040), (.560, 1.030), (.505, 1.440), (-.09, 1.482)], [[(.16, .9), (.28, .9), (.52, 1.6), (.40, 1.6)]])
    part.tidy(part.bm.faces[:], 5)
    part.arches((FRONT, REAR), WHEEL_R, .338)
    part.grooves([((.742, .885), (.742, .62)), ((.742, .62), (.690, .315)), ((.690, .315), (-.070, .315)), ((-.070, .315), (-.070, .955)),
                  ((-.070, .315), (-.720, .315)), ((-.720, .315), (-.790, .510)), ((-.790, .510), (-.930, .680)), ((-.930, .680), (-1.190, .800)), ((-1.190, .800), (-1.190, .975))])
    # The black strip that every one of them wears along the doors.
    part.moulding((.700, .535), (-.056, .535), .070, crown="rubber")
    part.moulding((-.084, .535), (-.775, .535), .070, crown="rubber")
    part.paint([f for f in part.side(.2, .345) if -.85 < f.calc_center_median().y < .85], "plastic")

    part.lamp([(.385, .625), (.80, .585), (.80, .790), (.455, .775)], [(1.70, .60), (1.70, .770), (1.375, .790), (1.44, .655)], -1, (.5, .83), "lens",
              accents=[([(.640, .5), (.9, .5), (.9, .9), (.672, .9)], "amber")])
    part.lamp([(.565, .640), (.80, .625), (.80, .935), (.615, .930)], [(-1.80, .625), (-1.80, .935), (-1.565, .920), (-1.595, .660)], 1, (.55, .97), "red_light",
              accents=[([(.4, .735), (.9, .735), (.9, .800), (.4, .800)], "lens"), ([(.4, .800), (.9, .800), (.9, .850), (.4, .850)], "amber")])
    grille, _ = part.sink(part.cut(part.front(.5, .83), [(-.01, .650), (.300, .655), (.345, .760), (-.01, .775)], "Y"), (0, .035, 0), "rubber")
    part.paint(grille, "ink")
    for a, b in (((.630, -.985), (.560, -1.72)),):
        part.paint(part.cut(part.top(.92, 1.72, .78, .97), v.band(a, b, .012), "Z"), "ink")
    # Plastic cowl under the windscreen.
    hood = [f for f in part.bm.faces if f.normal.z > .8 and f.calc_center_median().z < .96 and f.calc_center_median().y < 0 and f[part.color] in v.ids(part.base, "ink")]
    part.paint(part.cut(hood, [(-.02, -1.175), (.34, -1.142), (.645, -1.058), (.715, -.965), (.715, -.88), (-.02, -.88)], "Z"), "plastic")
    # Tailgate: black band under the glass and its shut line.
    part.paint(part.cut(part.rear(.85, 1.06), [(-.01, .915), (.44, .915), (.45, .985), (-.01, .992)], "Y"), "rubber")
    for a, b in (((.575, .965), (.535, .600)), ((.535, .600), (-.01, .600))):
        part.paint(part.cut(part.rear(.4, 1.0), v.band(a, b, .012), "Y"), "ink")
    part.clean_seam()
    # Exact outline of the front door, so that it can swing. It has to be the
    # last cut: tidying afterwards would dissolve it again.
    for outline in (DOOR_LOW, DOOR_TOP):
        part.cut([f for f in part.bm.faces if f.calc_center_median().x > .56 and abs(f.normal.x) > .3], outline, "X")
    return part


def bumpers(part):
    """Yellow above with a black strip across, black below."""
    profile = [(-.07, .215), (.020, .205), (.048, .250), (.056, .340), (.060, .395), (.060, .445), (.050, .500), (-.07, .530)]
    colors = ["plastic", "plastic", "plastic", "yellow", "rubber", "yellow", "yellow_lt", "yellow"]
    return [v.bumper(part, STATIONS[k], s, b, profile, colors) for k, s, b in ((-1, 1, part.nose), (0, -1, part.tail))]


def trim(part, doors, ends):
    """Mirrors, handles, wipers, badge, plates and lettering."""
    for s in (1, -1):
        flip = Matrix.Diagonal((s, 1, 1, 1))
        half = Part()
        v.wing_mirror(half, (.735, -.685, .965))
        v.handle(half, .782, .070, .862)
        doors[s].add(half, flip)
        rear = Part()
        v.handle(rear, .782, -1.030, .872)
        rear.box((.020, .034, .43), (.692, .930, 1.190), "rubber", turn=Matrix.Rotation(math.radians(-11), 3, "Y"))
        rear.box((.012, .06, .035), (.800, -.80, .70), "amber")
        part.add(rear, flip)
        # What the city makes them paint on each flank.
        text(doors[s], "SERVICIO PÚBLICO", .053, frame((.7885 * s, -.325, .425), (0, s, 0), (.018 * s, 0, .25)), "ink", lift=.003, weight=1.4, gap=1.25)
        text(part, NUMBER, .080, frame((.7885 * s, .400, .425), (0, s, 0), (.018 * s, 0, .25)), "ink", lift=.003, weight=1.4, gap=1.3)
        v.plate(part, frame((.7960 * s, .500, .735), (0, s, 0), (-.015 * s, 0, .22)), PLATE, w=.36, h=.170, city=True)
    for z, l in ((.690, 1.722), (.732, 1.715)):
        part.sweep([(-.011, -.008), (.011, -.008), (.011, .008), (-.011, .008)], [(-.31, -l + .05, z), (0, -l - .002, z), (.31, -l + .05, z)], "chrome_dk")
    part.box((.10, .03, .062), (0, -1.740, .711), "chrome", taper=(.8, 1))
    for x0, x1 in ((.50, .06), (-.02, -.44)):
        v.wiper(part, STATIONS[5], STATIONS[4], x0, x1)
    v.plate(part, frame((0, ends[0] - .006, .340), (1, 0, 0), (0, 0, 1)), PLATE)
    v.plate(part, frame((0, 1.797, .755), (-1, 0, 0), (0, 0, 1)), PLATE)
    # Exhaust, aerial, brake light and rear wiper.
    v.rod(part, [(-.40, 1.60, .215), (-.40, 1.86, .205)], .024, "chrome_dk")
    part.sweep([(-.004, -.004), (.004, -.004), (.004, .004), (-.004, .004)], [(-.40, -.34, 1.520), (-.41, -.02, 1.80)], "ink")
    part.box((.24, .03, .024), (0, 1.585, 1.512), "red_light")
    part.sweep([(-.009, -.006), (.009, -.006), (.009, .008), (-.009, .008)], [(0, 1.752, 1.005), (.34, 1.705, 1.105)], "ink")
    v.tricolour(part, (0, -.440, 1.375))


def underbody(part):
    part.box((1.30, 1.50, .16), (0, 0, .290), "ink")
    part.box((.84, 3.20, .16), (0, .03, .285), "ink")


def build(swing=(0, 0)):
    """`swing` opens the left and right front doors, in degrees."""
    body = shell()
    ends = bumpers(body)
    body.mirror()
    body.bm.normal_update()
    doors = {s: body.take_door(s, (DOOR_LOW, DOOR_TOP)) for s in (1, -1)}
    body.line_roof()
    v.interior(body, .690, .585, 1.075, .10, -.80, roof=1.425)
    trim(body, doors, ends)
    underbody(body)
    hinged = [(f"door_{label}", doors[s], (HINGE[0] * s, HINGE[1], 0), "Z", -angle * s) for s, label, angle in ((1, "left", swing[0]), (-1, "right", swing[1]))]
    return v.assemble("taxi", body, hinged, v.four_wheels(lambda: v.wheel(WHEEL_R, .165), .690, FRONT, REAR, WHEEL_R))


VIEWS = {
    "front": ((3.2, -4.0, 1.62), (0, -.05, .68), 48),
    "rear": ((-3.0, 4.0, 1.62), (0, .05, .68), 48),
    "side": ((7.5, 0, 1.3), (0, 0, .78), 66),
    "nose": ((.0, -6.0, 1.62), (0, 0, .75), 85),
    "tail": ((.0, 6.0, 1.62), (0, 0, .75), 85),
    "door": ((2.6, -1.0, 1.62), (.35, -.2, .75), 35),
    "flank": ((2.6, .1, 1.62), (.70, .1, .72), 45),
}

if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    objects = build((62, 0) if "open" in wanted else (0, 0))
    wanted = [w for w in wanted if w != "open"]
    if wanted and wanted[0] == "look":
        print("STATS", kit.stats(objects), [(o.name, kit.stats([o])[0]) for o in objects])
        v.look(wanted[1], "taxi", VIEWS, wanted[2:])
    else:
        v.deliver("taxi", objects)
