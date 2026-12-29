"""Small work motorbike, plain or with a delivery box, its helmet and a bicycle.

Built to be ridden. The origin is on the ground between the wheels. `*_steer` is
an empty that holds the tilt of the headstock, so its child `*_fork` turns with a
plain rotation about its own vertical axis and takes the front wheel, the
handlebar and the grips along. Wheels roll about X. The kickstand is down; the
parked bike leans `LEAN` degrees to its left until the foot touches.

Run: Blender --background --factory-startup --python motos.py -- [NAME...]
     ... -- look DIR NAME VIEW...
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
from kit import Part, frame, text
import vehiculos as v
from vehiculos import rod

V = Vector
PLATE = "ZPL 80E"
REAR, FRONT, R = -.64, .64, .30     # axles, measured forward, and wheel radius
RAKE, TRAIL = 26, .09
LEAN = 9.5


def L(x, l, z):
    """Left, forward, up."""
    return V((x, -l, z))


def steering(axle, rake, trail, z):
    """Tilted frame of a headstock: its local Z is the steering axis."""
    ground = axle + trail
    return Matrix.Translation(L(0, ground - z * math.tan(math.radians(rake)), z)) @ Matrix.Rotation(math.radians(-rake), 4, "X")


def body(part, sections, color, colors=None):
    """Eight-sided hull along the bike. Section: forward, low, high and the
    half widths at the bottom, the belly and the top."""
    rings = []
    for l, low, high, w0, w1, w2 in sections:
        a, b = low + (high - low) * .30, low + (high - low) * .72
        rings.append([L(x, l, z) for x, z in ((-w0, low), (w0, low), (w1, a), (w1 * .95, b), (w2, high), (-w2, high), (-w1 * .95, b), (-w1, a))])
    return part.loft(rings, color, colors=colors)


def ring_of(part, profile, sides, colors, phase=.5):
    """Closed profile (radius, x) turned round the X axis."""
    rings = [[V((x, r * math.sin(math.tau * (s + phase) / sides), -r * math.cos(math.tau * (s + phase) / sides))) for s in range(sides)] for r, x in profile + profile[:1]]
    return part.loft(rings, colors[0], colors=lambda i, j: colors[i], caps=(False, False))


def drum(part, x0, x1, r, at, color, sides=8, cap=None):
    """Short cylinder across the bike."""
    y, z = at
    part.lathe([(r, x0), (r, x1)], sides, (0, y, z), color, axis="X")


def moto_wheel(front):
    """Cast wheel of six spokes; disc in front, drum behind."""
    part = Part()
    w = .042 if front else .050
    top = R / math.cos(math.pi / 16)
    ring_of(part, [(top - .062, -w * .62), (top - .030, -w), (top - .008, -w * .62), (top, 0), (top - .008, w * .62), (top - .030, w), (top - .062, w * .62), (top - .080, w * .50), (top - .080, -w * .50)], 16,
            ["rubber", "rubber", "ink", "ink", "rubber", "rubber", "chrome_dk", "plastic", "chrome_dk"])
    for i in range(6):
        spin = Matrix.Rotation(math.tau * i / 6, 3, "X")
        part.box((.026, .034, .190), spin @ V((0, 0, .128)), "plastic", turn=spin, taper=(.8, .66))
    drum(part, -.045, .045, .036, (0, 0), "chrome_dk")
    if front:
        part.lathe([(.108, .050), (.108, .056)], 12, color="steel", axis="X")
        part.lathe([(.050, .045), (.050, .062)], 8, color="plastic", axis="X")
    else:
        drum(part, -.066, -.034, .076, (0, 0), "steel_dk", 10)
        part.lathe([(.092, .054), (.092, .060)], 12, color="steel_dk", axis="X")
    return part


def fork(paint):
    """Everything that turns with the handlebar, in bike coordinates."""
    base, dark, light = paint
    part = Part()
    back, up = -math.sin(math.radians(RAKE)), math.cos(math.radians(RAKE))
    leg = lambda x, d, off=0.0: L(x, FRONT + back * d + off * up, R + up * d - off * back)
    for s in (1, -1):
        rod(part, [leg(s * .078, -.02), leg(s * .078, .31)], .027, "steel_dk", 6)
        rod(part, [leg(s * .078, .31), leg(s * .078, .335)], .031, "ink", 6)
        rod(part, [leg(s * .078, .335), leg(s * .078, .735)], .019, "chrome", 6)
    tilt = Matrix.Rotation(math.radians(-RAKE), 3, "X")
    for d, h in ((.50, .045), (.705, .035)):
        part.box((.215, .10, h), leg(0, d, -.030), "plastic", .010, turn=tilt)
    rod(part, [leg(0, .47, -.050), leg(0, .72, -.050)], .030, "ink", 7)
    # Mudguard over the wheel, held by the legs.
    arc = [(FRONT + (R + .038) * math.cos(math.radians(a)), R + (R + .038) * math.sin(math.radians(a))) for a in (44, 68, 92, 116, 140, 166)]
    part.sweep([(-.058, -.012), (0, .008), (.058, -.012), (.050, -.020), (0, 0), (-.050, -.020)], [L(0, *p) for p in arc], base, up=(0, -.3, 1))
    part.box((.176, .05, .022), L(0, FRONT - .075, R + .345), "ink")
    # Headlamp, small cowl, clocks and indicators.
    at = leg(0, .615, .105)
    part.lathe([(.040, -.085), (.078, -.050), (.092, .0), (.092, .018), (.082, .022)], 12, at, "ink", axis="Y", colors=["ink", "ink", "chrome", "chrome"], turn=Matrix.Rotation(math.radians(4), 3, "X"))
    part.lathe([(.082, .018), (.040, .034)], 12, at, "lens", axis="Y", turn=Matrix.Rotation(math.radians(4), 3, "X"))
    part.loft([[at + V((x, y, z)) for x, y, z in ring] for ring in (
        [(-.100, -.030, .040), (.100, -.030, .040), (.088, .060, .060), (-.088, .060, .060)],
        [(-.066, -.015, .125), (.066, -.015, .125), (.066, .060, .135), (-.066, .060, .135)],
        [(-.036, .030, .172), (.036, .030, .172), (.036, .058, .176), (-.036, .058, .176)])], base)
    dash = leg(0, .775, .030)
    slope = math.radians(42)
    part.box((.17, .100, .045), dash, "ink", .012, turn=Matrix.Rotation(-slope, 3, "X"))
    face = frame(dash + V((0, math.sin(slope), math.cos(slope))) * .0235, (-1, 0, 0), (0, -math.cos(slope), math.sin(slope)))
    for x in (-.042, .042):
        part.face([face @ V((x + .032 * math.cos(math.tau * i / 8), .032 * math.sin(math.tau * i / 8), .003)) for i in range(8)], "plate")
        part.face([face @ V((x + p, q, .005)) for p, q in ((-.003, -.004), (.004, .002), (.018, .020))], "red_light")
    for s in (1, -1):
        rod(part, [at + V((s * .07, .030, 0)), at + V((s * .150, .030, 0))], .008, "ink", 4)
        part.box((.042, .052, .042), at + V((s * .165, .026, 0)), "amber", .010)
    # Handlebar, grips, levers and mirrors.
    clamp = leg(0, .745, -.030)
    bar = [L(0, .250, .985), L(.085, .250, .985), L(.175, .195, 1.050), L(.250, .165, 1.055), L(.365, .120, 1.045)]
    half = Part()
    rod(half, bar, .012, "chrome_dk", 6)
    rod(half, [bar[3], bar[4]], .019, "rubber", 6)
    half.box((.045, .050, .045), bar[3] + V((-.022, 0, 0)), "ink", .008)
    half.box((.150, .012, .014), L(.300, .205, 1.050), "steel", turn=Matrix.Rotation(math.radians(20), 3, "Z"))
    rod(half, [L(.215, .185, 1.060), L(.245, .200, 1.165), L(.285, .190, 1.215)], .007, "ink", 4)
    shape = [(-.056, -.030), (.050, -.036), (.070, .008), (.044, .040), (-.048, .036), (-.066, .004)]
    spot = L(.315, .190, 1.240)
    half.loft([[spot + V((x * k, y, z * k)) for x, z in shape] for y, k in ((.016, 1), (-.012, .92), (-.028, .55))], "ink")
    half.face([spot + V((x * .86, .0190, z * .86)) for x, z in shape][::-1], "chrome")
    part.add(half)
    part.add(half, Matrix.Diagonal((-1, 1, 1, 1)))
    part.box((.10, .055, .040), L(0, .255, .972), "plastic", .008)
    rod(part, [L(.215, .235, 1.040), L(.150, .345, .960), L(.060, .330, .800)], .006, "ink", 4)
    rod(part, [L(-.215, .235, 1.040), L(-.130, .350, .950), L(.030, .320, .790)], .006, "ink", 4)
    return part, leg


def chassis(paint, box):
    """Frame, engine, tank, seat and tail."""
    base, dark, light = paint
    accent = "bus_red" if base == "plastic" else "plate"
    part = Part()
    head = lambda z: FRONT + TRAIL - z * math.tan(math.radians(RAKE))
    rod(part, [L(0, head(.93), .93), L(0, head(.76), .76)], .036, "ink", 7)
    rod(part, [L(0, head(.79), .79), L(0, .215, .520), L(0, .185, .270)], .020, "ink", 5)
    rod(part, [L(0, head(.86), .86), L(0, -.02, .700), L(0, -.170, .600), L(0, -.185, .300)], .020, "ink", 5)
    for s in (1, -1):
        rod(part, [L(s * .06, .185, .270), L(s * .10, .120, .215), L(s * .10, -.150, .215), L(s * .08, -.185, .320)], .014, "ink", 4)
        rod(part, [L(s * .080, -.100, .690), L(s * .085, -.700, .755)], .014, "ink", 4)
        rod(part, [L(s * .080, -.190, .500), L(s * .085, -.480, .725)], .013, "ink", 4)
        part.box((.026, .48, .040), L(s * .082, -.415, .328), "plastic", turn=Matrix.Rotation(math.radians(5.5), 3, "X"))
        # Shock absorber with a red spring.
        low, high = L(s * .108, -.555, .345), L(s * .100, -.455, .700)
        d = high - low
        part.lathe([(.013, 0), (.013, .07), (.028, .075), (.022, .12), (.028, .16), (.022, .20), (.028, .24), (.022, .28), (.026, .31), (.018, .315), (.018, d.length)], 6, low, "ink",
                   colors=["steel", "ink", "bus_red", "bus_red_dk", "bus_red", "bus_red_dk", "bus_red", "ink", "ink", "steel"], turn=d.to_track_quat("Z", "Y").to_matrix())
    # Engine: crankcase, side covers, finned barrel, head and air box.
    part.box((.200, .330, .170), L(0, .005, .335), "steel_dk", .024)
    drum(part, .095, .142, .098, (-.045, .345), "steel", 10)
    drum(part, -.150, -.095, .104, (-.030, .340), "steel", 10)
    drum(part, .095, .130, .062, (.110, .345), "chrome_dk", 8)
    lean = Matrix.Rotation(math.radians(12), 3, "X")
    part.box((.105, .110, .200), L(0, .085, .515), "plastic", turn=lean)
    for k in range(5):
        part.box((.158, .160, .014), L(0, .066 + k * .0072, .440 + k * .034), "steel_dk", turn=lean)
    part.box((.120, .135, .070), L(0, .112, .628), "steel", .014, turn=lean)
    part.box((.110, .150, .120), L(0, -.080, .580), "ink", .014)
    part.box((.060, .110, .050), L(0, .010, .585), "chrome_dk")
    # Chain guard on the left, exhaust on the right.
    part.box((.020, .470, .070), L(.098, -.390, .372), "ink", turn=Matrix.Rotation(math.radians(5.5), 3, "X"), taper=(1, .92))
    rod(part, [L(-.030, .180, .610), L(-.050, .262, .560), L(-.080, .262, .330), L(-.115, .190, .215), L(-.140, -.060, .215), L(-.155, -.240, .270)], .019, "chrome", 6)
    a, b = L(-.158, -.215, .262), L(-.172, -.830, .405)
    part.lathe([(.022, 0), (.044, .055), (.050, .12), (.050, .52), (.040, .600), (.018, .604)], 8, a, "steel", colors=["chrome_dk", "steel", "steel", "steel", "ink"], turn=(b - a).to_track_quat("Z", "Y").to_matrix())
    part.box((.014, .250, .062), L(-.216, -.440, .335), "ink", turn=Matrix.Rotation(math.radians(13), 3, "X"))
    # Tank with a light flash on each side, seat and tail.
    body(part, [(-.070, .742, .800, .050, .070, .045), (-.010, .722, .888, .070, .108, .060), (.120, .712, .938, .085, .138, .082), (.245, .738, .932, .080, .130, .076), (.310, .800, .882, .045, .078, .042)], base,
         colors=lambda i, j: dark if j == 0 else None)
    # Painted flash that crosses both flanks of the tank.
    for s in (1, -1):
        low, high = ((-.010, .772, .108), (.120, .780, .138), (.245, .796, .130)), ((-.010, .806, .1045), (.120, .834, .1335), (.245, .866, .1255))
        for i in range(2):
            ring = [L(s * (w + .0035), l, z) for l, z, w in (low[i], low[i + 1], high[i + 1], high[i])]
            part.face(ring[::-1] if s > 0 else ring, accent)
    part.lathe([(.032, 0), (.032, .012), (.020, .018)], 8, L(0, .160, .944), "chrome")
    body(part, [(.010, .755, .815, .055, .075, .050), (-.130, .735, .797, .080, .115, .085), (-.330, .745, .805, .090, .130, .105), (-.540, .770, .842, .085, .128, .100), (-.640, .795, .835, .060, .090, .065)], "ink")
    body(part, [(-.230, .655, .748, .060, .098, .080), (-.450, .690, .775, .060, .108, .085), (-.690, .735, .800, .045, .085, .060), (-.790, .765, .800, .035, .055, .040)], base, colors=lambda i, j: "plastic" if i == 2 else dark if j == 0 else None)
    for s in (1, -1):
        outline = [(.015, .690), (-.270, .715), (-.250, .560), (-.110, .490), (-.030, .560)]
        m = Matrix(((0, 0, s, s * .072), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        faces = part.loft([[m @ V((l, z, 0)) for l, z in outline], [m @ V((-.125 + (l + .125) * .86, .605 + (z - .605) * .84, .034)) for l, z in outline]], base)
        part.sweep([(-.006, -.006), (.006, -.006), (.006, .006), (-.006, .006)], [L(s * .108, -.180, .640), L(s * .108, -.060, .620)], accent)
        # Pegs: rider and passenger.
        rod(part, [L(s * .090, -.060, .270), L(s * .165, -.060, .272)], .012, "ink", 4)
        part.box((.095, .036, .026), L(s * .205, -.060, .275), "rubber", .007)
        rod(part, [L(s * .090, -.330, .400), L(s * .165, -.345, .372)], .011, "ink", 4)
        part.box((.075, .028, .022), L(s * .195, -.345, .372), "rubber")
        # Rear indicators.
        rod(part, [L(s * .05, -.770, .745), L(s * .135, -.785, .745)], .008, "ink", 4)
        part.box((.042, .052, .042), L(s * .150, -.785, .745), "amber", .010)
    # Shift lever and brake pedal.
    rod(part, [L(.145, .010, .290), L(.165, .120, .255), L(.205, .125, .258)], .008, "chrome_dk", 4)
    rod(part, [L(-.130, -.030, .260), L(-.165, .110, .250), L(-.205, .115, .252)], .008, "chrome_dk", 4)
    # Grab rail, tail lamp, mudguard and the yellow plate.
    if not box:
        rod(part, [L(.118, -.420, .775), L(.128, -.560, .865), L(.110, -.770, .885), L(-.110, -.770, .885), L(-.128, -.560, .865), L(-.118, -.420, .775)], .012, "ink", 5)
        part.box((.190, .150, .012), L(0, -.690, .880), "ink")
    part.box((.105, .060, .060), L(0, -.808, .772), "red_light", .014, taper=(.85, 1))
    part.sweep([(-.062, -.012), (0, .008), (.062, -.012), (.052, -.020), (0, 0), (-.052, -.020)], [L(0, -.330, .560), L(0, -.480, .672), L(0, -.690, .705), L(0, -.845, .640), L(0, -.955, .500)], "ink", up=(0, 0, 1))
    n = frame(L(0, -.930, .585), (-1, 0, 0), (0, -.115, .140))
    v.plate(part, n @ Matrix.Translation((0, 0, .014)), PLATE, "yellow", .215, .125)
    return part


# -- the delivery box -----------------------------------------------------------
BOX = dict(l0=-.950, l1=-.500, half=.225, low=.905, high=1.290)


def crate(color=("cart_green", "cart_green_dk"), ink="canvas"):
    """Open box on a rack, and its lid. Both are closed on the inside too."""
    b, t = BOX, .018
    half, low, high = b["half"], b["low"], b["high"]
    part, lid = Part(), Part()
    outer = [L(-half, b["l1"], 0), L(-half, b["l0"], 0), L(half, b["l0"], 0), L(half, b["l1"], 0)]
    middle = L(0, (b["l0"] + b["l1"]) / 2, 0)
    ring = lambda shrink, z: [V((middle.x + (p.x - middle.x) * (1 - shrink / half), middle.y + (p.y - middle.y) * (1 - shrink / half), z)) for p in outer]
    part.loft([ring(.012, low), ring(0, low + .02), ring(0, high), ring(t, high), ring(t, low + .02)], color[0], colors=lambda i, j: color[1] if i in (0, 3) else color[0])
    for s in (1, -1):
        rod(part, [L(s * .118, -.420, .775), L(s * .135, b["l1"] + .02, low - .012), L(s * .135, b["l0"] + .03, low - .012)], .013, "ink", 5)
        rod(part, [L(s * .070, -.700, .770), L(s * .135, b["l0"] + .16, low - .012)], .011, "ink", 4)
    for l in (b["l1"] - .06, b["l0"] + .08):
        part.box((.30, .030, .014), L(0, l, low - .007), "ink")
    faces = {"back": frame(L(0, b["l0"], 0), (-1, 0, 0), (0, 0, 1)), "left": frame(L(half, middle.y * -1, 0), (0, 1, 0), (0, 0, 1)), "right": frame(L(-half, middle.y * -1, 0), (0, -1, 0), (0, 0, 1))}
    for m in faces.values():
        v.quad(part, m, .39, .030, "plate", v=low + .070, lift=.002)
        for k in range(3):
            v.quad(part, m, .055, .030, "red_light", u=-.13 + k * .13, v=low + .070, lift=.004)
        cells = sum(kit.GLYPHS[c][0] + 2.7 for c in "DOMICILIOS") - 2.7
        text(part, "DOMICILIOS", .082, m @ Matrix.Translation((0, low + .205, 0)) @ Matrix.Diagonal((.385 / (cells * .082 / 7.3), 1, 1, 1)), ink, weight=1.4, gap=1.3, lift=.003)
    top, over = .062, .010
    rim = lambda grow, z: [V((middle.x + (p.x - middle.x) * (1 + grow / half), middle.y + (p.y - middle.y) * (1 + grow / half), z)) for p in outer]
    lid.loft([rim(-t, high + .030), rim(-t, high + .002), rim(over, high + .002), rim(over, high + top * .7), rim(-.02, high + top)], color[1], colors=lambda i, j: color[0] if i == 3 else color[1])
    lid.box((.08, .022, .040), L(0, b["l0"] - over - .008, high + .004), "chrome_dk")
    return part, lid, (0, -b["l1"], high + .002)


def kickstand():
    """Side stand, down. Its foot meets the ground when the bike leans."""
    part = Part()
    pivot, foot = L(.105, -.120, .225), L(.235, -.080, .0)
    foot.z = foot.x * math.tan(math.radians(LEAN)) + .006
    rod(part, [pivot, foot + V((0, 0, .012))], .013, "ink", 5)
    part.box((.060, .075, .012), foot, "ink", turn=Matrix.Rotation(math.radians(LEAN), 3, "Y"))
    return part, tuple(pivot)


def join(name, root, frame_part, fork_part, m, axle, wheels, marks, extra=()):
    """Hierarchy shared by motorbike and bicycle; see the note on top."""
    objects = [root, frame_part.finish(f"{name}_frame", root)]
    steer = kit.empty(f"{name}_steer")
    steer.parent = root
    steer.matrix_local = m
    back = m.inverted()
    kit.bmesh.ops.transform(fork_part.bm, matrix=back, verts=fork_part.bm.verts[:])
    turning = fork_part.finish(f"{name}_fork", steer)
    front, rear = wheels
    front, rear = front.finish(f"{name}_wheel_front", turning), rear.finish(f"{name}_wheel_rear", root)
    front.location, rear.location = back @ axle[0], axle[1]
    # The wheel stands upright again inside the tilted fork.
    front.rotation_euler = (-m.to_euler().x, 0, 0)
    objects += [steer, turning, front, rear]
    for label, at in marks.items():
        mark = kit.empty(label)
        mark.empty_display_size = .06
        held = label.startswith("grip")
        mark.parent = turning if held else root
        mark.location = back @ at if held else at
        objects.append(mark)
    for label, part, hinge, angle in extra:
        obj = part.finish(f"{name}_{label}", root, at=hinge)
        obj.rotation_euler.x = math.radians(angle)
        objects.append(obj)
    return objects


def build(name="moto", paint="rojo", box=False, open_lid=0, stand=0, turned=0):
    """`paint` is a key of vehiculos.PAINTS. Angles in degrees: `open_lid` lifts
    the lid, `stand` folds the kickstand (80 is up), `turned` steers left."""
    paint = v.PAINTS[paint]
    root = kit.empty(name)
    front, leg = fork(paint)
    part = chassis(paint, box)
    leg_part, pivot = kickstand()
    extra = [("kickstand", leg_part, pivot, stand)]
    if box:
        crate_part, lid, hinge = crate()
        part.add(crate_part)
        extra.append(("box_lid", lid, hinge, open_lid))
    marks = {"seat": L(0, -.200, .800), "grip_l": L(.310, .142, 1.050), "grip_r": L(-.310, .142, 1.050), "peg_l": L(.205, -.060, .288), "peg_r": L(-.205, -.060, .288)}
    objects = join(name, root, part, front, steering(FRONT, RAKE, TRAIL, .84), (L(0, FRONT, R), L(0, REAR, R)), (moto_wheel(True), moto_wheel(False)), marks, extra)
    next(o for o in objects if o.name == f"{name}_fork").rotation_euler.z = math.radians(turned)
    return objects


# -- helmet and bicycle -----------------------------------------------------------
def helmet(name="casco", paint="rojo"):
    """Full-face helmet, origin at the centre of its rim. The number of the
    bike is painted on the back, as the law asks in Bogotá."""
    base, dark, light = v.PAINTS[paint]
    part = Part()
    # Rings from the rim to the crown: height, half width, back, front, chin.
    levels = [(.000, .098, .105, .128), (.028, .116, .128, .158), (.085, .124, .142, .164), (.100, .125, .144, .152), (.165, .126, .146, .138), (.180, .124, .144, .134), (.225, .104, .118, .104), (.255, .062, .070, .058), (.265, 0, 0, 0)]
    sides = 14

    def ring(h, w, rear, nose):
        out = []
        for i in range(sides):
            a = math.tau * i / sides
            x, y = math.sin(a), -math.cos(a)
            out.append(V((w * x, .010 + (nose if y < 0 else rear) * y, h)))
        return out

    def tint(i, j):
        ahead = min(j, sides - 1 - j)          # 0 beside the nose, growing backwards
        if i in (3, 4) and ahead < 3:
            return "ink"
        if i in (2, 5) and ahead < 3:
            return "plastic"
        if i == 0:
            return "ink"
        return light if i in (5, 6) and ahead in (5,) else dark if i == 1 else base

    faces = part.loft([ring(*level) for level in levels], base, colors=tint, caps=(False, False))
    inner = [ring(h, w - .014, rear - .014, nose - .014) for h, w, rear, nose in levels[:1]] + [ring(.070, .100, .112, .110)]
    part.loft([ring(*levels[0]), inner[0], inner[1]], "plastic", colors=lambda i, j: "ink" if i == 0 else "plastic", caps=(False, True), fix=False)
    part.bm.normal_update()
    for f in part.bm.faces:
        c = f.calc_center_median()
        if f not in set(g for g in faces if g.is_valid):
            want = V((0, 0, -1)) if abs(f.normal.z) > .7 else V((-c.x, .010 - c.y, 0))
            if f.normal.dot(want) < 0:
                f.normal_flip()
    # Visor glint, vents and hinges.
    for s in (1, -1):
        drum(part, s * .122, s * .134, .020, (.004, .134), "plastic", 8)
        part.box((.020, .012, .016), (s * .030, -.150, .046), "ink")
    m = frame((0, .1575, .118), (-1, 0, 0), (0, -.01, 1))
    cells = sum(kit.GLYPHS[c][0] + 2.3 for c in PLATE) - 2.3
    v.quad(part, m, .108, .040, "yellow", lift=-.0010)
    text(part, PLATE, .024, m @ Matrix.Diagonal((.094 / (cells * .024 / 7.3), 1, 1, 1)), "ink", weight=1.35, gap=1.0, lift=.0010)
    return [part.finish(name)]


def bicycle(name="bicicleta", paint="azul"):
    """Plain mountain bike, chained to half the posts of the city."""
    base, dark, light = v.PAINTS[paint]
    r, rear, front = .335, -.52, .52
    root = kit.empty(name)

    def bike_wheel():
        part = Part()
        top = r / math.cos(math.pi / 16)
        ring_of(part, [(top - .034, -.018), (top, -.012), (top, .012), (top - .034, .018), (top - .052, 0)], 16, ["rubber", "ink", "rubber", "steel_dk", "steel_dk"])
        for i in range(10):
            spin = Matrix.Rotation(math.tau * i / 10, 3, "X")
            part.face([spin @ V(p) for p in ((.012 * (-1) ** i, -.004, .02), (.012 * (-1) ** i, .004, .02), (0, .003, r - .045), (0, -.003, r - .045))], "steel")
            part.face([spin @ V(p) for p in ((.012 * (-1) ** i, .004, .02), (.012 * (-1) ** i, -.004, .02), (0, -.003, r - .045), (0, .003, r - .045))], "steel")
        drum(part, -.045, .045, .020, (0, 0), "steel_dk", 6)
        return part

    part = Part()
    m = steering(front, 19, .07, .80)
    head = lambda z: front + .07 - z * math.tan(math.radians(19))
    crank, saddle = L(0, -.060, .290), L(0, -.235, .800)
    seat_tube = L(0, -.200, .690)
    rod(part, [L(0, head(.86), .86), L(0, head(.72), .72)], .024, base, 6)
    rod(part, [L(0, head(.83), .83), seat_tube], .018, base, 6)
    rod(part, [L(0, head(.75), .75), crank], .021, base, 6)
    rod(part, [crank, seat_tube], .018, base, 6)
    rod(part, [seat_tube, saddle], .013, "steel", 5)
    for s in (1, -1):
        rod(part, [crank + V((s * .030, 0, 0)), L(s * .055, rear, r)], .010, base, 4)
        rod(part, [seat_tube + V((s * .020, 0, -.04)), L(s * .055, rear, r)], .009, base, 4)
        # Cranks and pedals, one up and one down.
        end = crank + V((s * .070, -s * .050, -s * .160))
        rod(part, [crank + V((s * .050, 0, 0)), end], .010, "steel_dk", 4)
        part.box((.085, .060, .018), end + V((s * .050, 0, 0)), "ink")
    part.lathe([(.090, -.052), (.090, -.044)], 12, crank, "steel_dk", axis="X")
    part.lathe([(.045, -.050), (.045, -.030)], 8, L(0, rear, r), "steel_dk", axis="X")
    for z in (.086, -.086):
        a, b = crank + V((-.048, 0, z)), L(-.048, rear, r + z * .45)
        rod(part, [a, b], .005, "ink", 4)
    part.loft([[L(x, l, z) for x, z in ((-w, .806), (w, .806), (w * .8, .838), (-w * .8, .838))] for l, w in ((-.080, .018), (-.200, .038), (-.335, .078), (-.365, .060))], "ink")
    turning = Part()
    up = m.to_3x3().col[2]
    crown = m.translation - up * .110
    for s in (1, -1):
        rod(turning, [crown + V((s * .045, 0, 0)), crown + V((s * .050, -.030, -.060)), L(s * .050, front, r)], .013, "ink", 5)
    turning.box((.115, .045, .030), crown, "ink", turn=m.to_3x3())
    stem = m.translation + up * .125
    rod(turning, [crown, stem, stem + V((0, -.080, .015))], .014, "ink", 5)
    bar = stem + V((0, -.080, .015))
    rod(turning, [bar + V((x, y, z)) for x, y, z in ((-.300, .030, .025), (-.100, 0, .012), (.100, 0, .012), (.300, .030, .025))], .011, "steel", 5)
    for s in (1, -1):
        rod(turning, [bar + V((s * .195, .016, .0185)), bar + V((s * .305, .031, .0255))], .017, "rubber", 6)
        rod(turning, [bar + V((s * .185, -.012, .012)), bar + V((s * .265, -.024, -.004))], .006, "ink", 4)
    marks = {"seat": L(0, -.240, .838), "grip_l": bar + V((.250, .023, .022)), "grip_r": bar + V((-.250, .023, .022)), "peg_l": crank + V((.120, -.050, -.151)), "peg_r": crank + V((-.120, .050, .169))}
    return join(name, root, part, turning, m, (L(0, front, r), L(0, rear, r)), (bike_wheel(), bike_wheel()), marks)


# What goes out: file name and how to build it.
DELIVERIES = {
    "moto": lambda **pose: build("moto", "rojo", **pose),
    "moto_negra": lambda **pose: build("moto", "negro", **pose),
    "moto_domicilios": lambda **pose: build("moto", "negro", box=True, **pose),
    "casco": lambda: helmet("casco", "rojo"),
    "bicicleta": lambda: bicycle("bicicleta", "azul"),
}
VIEWS = {
    "front": ((1.75, -2.1, 1.35), (0, -.02, .56), 42),
    "right": ((-1.75, -1.9, 1.35), (0, .0, .56), 42),
    "rear": ((1.6, 2.2, 1.45), (0, .05, .58), 42),
    "side": ((3.6, 0, .85), (0, 0, .62), 50),
    "off": ((-3.6, 0, .85), (0, 0, .62), 50),
    "nose": ((0, -3.4, 1.2), (0, 0, .62), 55),
    "tail": ((0, 3.4, 1.4), (0, 0, .62), 55),
    "ride": ((0, .34, 1.62), (0, -1.0, .80), 24),
    "small": ((.55, -.75, .45), (0, 0, .13), 50),
    "behind": ((-.45, .80, .40), (0, 0, .13), 50),
}

if __name__ == "__main__":
    wanted = kit.args()
    if wanted and wanted[0] == "look":
        kit.reset()
        pose = dict(open_lid=100 if "open" in wanted else 0, turned=25 if "turned" in wanted else 0) if wanted[2].startswith("moto") else {}
        objects = DELIVERIES[wanted[2]](**pose)
        print("STATS", kit.stats(objects), [(o.name, kit.stats([o])[0]) for o in objects if o.type == "MESH"])
        v.look(wanted[1], wanted[2], VIEWS, [w for w in wanted[3:] if w not in ("open", "turned")])
    else:
        for file in wanted or DELIVERIES:
            kit.reset()
            v.deliver(file, DELIVERIES[file]())
