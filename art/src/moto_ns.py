"""Naked sports motorbike of 200 cc, the one that half of Bogotá rides. Our own design:
the badge says "PULSERA 200" and nothing on it is copied from a real maker.

Same skeleton as motos.py, so that the same code rides it: the origin is on the
ground between the wheels, `moto_ns_steer` holds the tilt of the headstock and its
child `moto_ns_fork` turns about its own vertical axis with the front wheel. Wheels
roll about X. The kickstand is down; the parked bike leans `LEAN` degrees to its left.

Run: Blender --background --factory-startup --python moto_ns.py
     ... -- look DIR VIEW... [turned]
     ... -- preview
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
import motos
import vehiculos as v
from kit import Part, frame, text
from motos import LEAN, L, body, drum, ring_of
from vehiculos import rod

V = Vector
NAME, PLATE = "moto_ns", "ZPL 20N"
REAR, FRONT = -.68, .68                    # axles, measured forward
R_FRONT, R_REAR = .296, .307               # 100/80 and 130/70 on 17 inch rims
RAKE, TRAIL = 25, .095
v.PAINTS.update(azul_ns=("bus_blue", "bus_blue_dk", "bus_blue_lt"), rojo_ns=("bus_red", "bus_red_dk", "bus_red_lt"))


def side(s):
    """Matrix from (forward, height, out) to the flank `s` of the bike, 1 is left."""
    return Matrix(((0, 0, s, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def panel(part, s, outline, x, color, deep=.030, grow=1.10, edge=None, lean=-.12, middle=None):
    """Chamfered fairing panel: a flat outer face over a wider base. `outline` lists
    (forward, height); `x` is its half width at z = .80 and `lean` how it closes upwards."""
    m = side(s)
    cl, cz = middle or (sum(l for l, _ in outline) / len(outline), sum(z for _, z in outline) / len(outline))
    at = lambda l, z, out: m @ V((l, z, x + lean * (z - .80) + out))
    base = [at(cl + (l - cl) * grow, cz + (z - cz) * grow, -deep) for l, z in outline]
    top = [at(l, z, 0) for l, z in outline]
    return part.loft([base, top], color, colors=lambda i, j: edge or color)


def wheel(front):
    """Cast wheel with five split spokes; the rear one is much fatter."""
    part = Part()
    r, w = (R_FRONT, .049) if front else (R_REAR, .067)
    top = r / math.cos(math.pi / 16)
    rim = .072 if front else .078
    ring_of(part, [(top - rim + .014, -w * .74), (top - .036, -w), (top - .010, -w * .66), (top, -w * .22), (top, w * .22), (top - .010, w * .66), (top - .036, w), (top - rim + .014, w * .74), (top - rim - .012, w * .60), (top - rim - .012, -w * .60)], 16,
            ["rubber", "rubber", "ink", "ink", "ink", "rubber", "rubber", "plastic_lt", "plastic", "plastic_lt"])
    reach = top - rim - .008
    for i in range(5):
        spin = Matrix.Rotation(math.tau * i / 5, 3, "X")
        for k in (-1, 1):
            a, b = V((0, k * .011, .030)), V((0, k * .038, reach))
            d = b - a
            part.box((.032, .026, d.length), spin @ ((a + b) / 2), "plastic_lt", turn=spin @ Matrix.Rotation(-math.atan2(d.y, d.z), 3, "X"), taper=(.85, .80))
    drum(part, -.048, .048, .040, (0, 0), "plastic")
    out = .064 if front else -.082
    for x, radius, color in ((out, .125 if front else .098, "steel"), (out + math.copysign(.004, out), .070 if front else .056, "ink")):
        part.lathe([(radius, x - .003), (radius, x + .003)], 12, color=color, axis="X")
    if not front:
        part.lathe([(.088, .080), (.088, .087)], 12, color="steel_dk", axis="X")
    return part


# -- what turns with the handlebar ----------------------------------------------------
def nose(x, z):
    """How far forward the face of the mask lies: a ridge at the lamp, swept back at the sides."""
    return .668 - .46 * max(0, z - .865) - .40 * max(0, .865 - z) - .50 * abs(x)


def mask(part, paint):
    """Headlamp unit: a narrow shield with a lamp like a cut stone and two lit eyebrows."""
    base, dark, light = paint
    rows = [(.752, .022, .530), (.800, .050, .490), (.865, .084, .462), (.952, .126, .440), (.988, .092, .438), (1.004, .062, .440)]
    rings = [[L(x, nose(x, z), z) for x in (-w, 0, w)] + [L(w * .92, back, z), L(-w * .92, back, z)] for z, w, back in rows]
    part.loft(rings, base, colors=lambda i, j: "ink" if j == 3 else "plastic" if i < 2 else light if i == 3 else base)
    on = lambda x, z, lift: L(x, nose(x, z) + lift, z)

    def field(rows, color, lift):
        """Strip over the face, in quads on both sides of the middle."""
        for (z0, w0), (z1, w1) in zip(rows, rows[1:]):
            for s in (1, -1):
                ring = [on(0, z0, lift), on(s * w0, z0, lift), on(s * w1, z1, lift), on(0, z1, lift)]
                part.face(ring if s > 0 else ring[::-1], color)

    field([(.768, .020), (.800, .043), (.865, .074), (.900, .070), (.918, .030)], "ink", .003)
    field([(.788, .018), (.812, .036), (.865, .060), (.892, .056)], "lens", .008)
    field([(.862, .0585), (.868, .0590)], "chrome", .0095)
    for s in (1, -1):
        # Eyebrow: a blade, low by the lamp and high at the temple.
        for ring, lift, color in (([(.030, .920), (.112, .980), (.128, .954), (.106, .922), (.076, .908)], .004, "ink"), ([(.046, .923), (.108, .966), (.117, .950), (.100, .931), (.074, .917)], .009, "plate")):
            pts = [on(s * x, z, lift) for x, z in ring]
            part.face(pts[::-1] if s > 0 else pts, color)
        rod(part, [L(s * .070, .470, .815), L(s * .088, .415, .815)], .012, "ink", 4)
    # Short smoked screen over the clocks.
    screen = [(1.000, .064, .580, .470), (1.045, .054, .552, .462), (1.078, .030, .516, .455)]
    part.loft([[L(-w, l - .030, z), L(0, l + .004, z), L(w, l - .030, z), L(w * .9, b, z), L(-w * .9, b, z)] for z, w, l, b in screen], "ink", colors=lambda i, j: "plastic_lt" if j in (0, 1) else "ink")


def fork(paint):
    """Everything that turns with the handlebar, in bike coordinates."""
    base, dark, light = paint
    part = Part()
    back, up = -math.sin(math.radians(RAKE)), math.cos(math.radians(RAKE))
    leg = lambda x, d, off=0.0: L(x, FRONT + back * d + off * up, R_FRONT + up * d - off * back)
    for s in (1, -1):
        rod(part, [leg(s * .092, -.030), leg(s * .092, .330)], .028, "plastic_lt", 6)
        rod(part, [leg(s * .092, .330), leg(s * .092, .350)], .032, "ink", 6)
        rod(part, [leg(s * .092, .350), leg(s * .092, .752)], .022, "steel", 6)
    part.box((.034, .046, .075), leg(.092, .125, -.055), "chrome_dk", .008, turn=Matrix.Rotation(math.radians(-RAKE), 3, "X"))      # caliper
    drum(part, -.120, .120, .014, (-FRONT, R_FRONT), "chrome_dk", 6)
    tilt = Matrix.Rotation(math.radians(-RAKE), 3, "X")
    for d, h in ((.520, .048), (.728, .032)):
        part.box((.250, .100, h), leg(0, d, -.026), "plastic", .012, turn=tilt)
    rod(part, [leg(0, .49, -.042), leg(0, .74, -.042)], .030, "ink", 7)
    # Short mudguard that hugs the tyre, with a cheek down to each leg.
    r = R_FRONT + .026
    arc = [(FRONT + (r + k) * math.cos(math.radians(a)), R_FRONT + (r + k) * math.sin(math.radians(a))) for a, k in ((40, .012), (62, .004), (86, 0), (110, 0), (134, .002), (158, .008))]
    part.sweep([(-.066, -.030), (-.050, .002), (0, .014), (.050, .002), (.066, -.030), (.054, -.030), (0, 0), (-.054, -.030)], [L(0, *p) for p in arc], base, up=(0, -.3, 1), scale=[.62, .92, 1, 1, .95, .70])
    for s in (1, -1):
        panel(part, s, [(.690, .575), (.600, .600), (.545, .520), (.592, .420), (.622, .420)], .088, dark, .022, 1.05, lean=0)
    mask(part, paint)
    # Clocks: a rev counter beside a screen.
    slope, dash = math.radians(38), L(0, .432, 1.030)
    part.box((.176, .088, .040), dash, "ink", .012, turn=Matrix.Rotation(-slope, 3, "X"))
    face = frame(dash + V((0, math.sin(slope), math.cos(slope))) * .0205, (-1, 0, 0), (0, -math.cos(slope), math.sin(slope)))
    part.face([face @ V((-.040 + .034 * math.cos(math.tau * i / 8), .034 * math.sin(math.tau * i / 8), .003)) for i in range(8)], "plate")
    part.face([face @ V((-.040 + p, q, .005)) for p, q in ((-.004, -.003), (.004, -.003), (.022, .022))], "red_light")
    v.quad(part, face, .066, .044, "glass_lt", u=.040, lift=.003)
    # Bars in two halves, clipped to the legs over the yoke; grips, levers, mirrors, indicators.
    half = Part()
    bar = [L(.092, .352, .985), L(.140, .338, 1.012), L(.225, .296, 1.028), L(.382, .228, 1.018)]
    half.lathe([(.034, -.020), (.034, .020)], 7, bar[0] + V((0, .004, -.004)), "chrome_dk", turn=tilt)
    rod(half, bar, .012, "chrome_dk", 6)
    out = (bar[3] - bar[2]).normalized()
    rod(half, [bar[2] + out * .040, bar[3]], .020, "rubber", 6)
    rod(half, [bar[3], bar[3] + out * .016], .017, "chrome_dk", 6)
    half.box((.044, .050, .046), bar[2] + out * .018, "ink", .008)
    turn = Matrix.Rotation(math.atan2(out.y, out.x), 3, "Z")
    half.box((.165, .013, .016), (bar[2] + bar[3]) / 2 + V((-.012, -.052, .004)), "chrome_dk", turn=turn)
    rod(half, [L(.205, .312, 1.040), L(.235, .330, 1.105), L(.296, .318, 1.165)], .007, "ink", 4)
    shape = [(-.080, -.020), (.040, -.034), (.078, .004), (.060, .034), (-.050, .030)]
    spot = L(.318, .315, 1.182)
    half.loft([[spot + V((x * k, y, z * k)) for x, z in shape] for y, k in ((.016, 1), (-.010, .94), (-.030, .55))], "ink")
    half.face([spot + V((x * .86, .0190, z * .86)) for x, z in shape][::-1], "chrome")
    rod(half, [L(.075, .480, .858), L(.150, .482, .862)], .008, "ink", 4)
    half.box((.062, .040, .026), L(.172, .484, .864), "amber", .008, taper=(.8, .7))
    part.add(half)
    part.add(half, Matrix.Diagonal((-1, 1, 1, 1)))
    rod(part, [L(.215, .322, 1.012), L(.150, .430, .930), L(.040, .400, .800)], .006, "ink", 4)
    rod(part, [L(-.215, .322, 1.012), L(-.130, .420, .940), L(-.092, .600, .480)], .006, "ink", 4)
    return part


# -- the rest --------------------------------------------------------------------------
SHROUD = [(-.060, .862), (.110, .934), (.300, .918), (.500, .790), (.545, .600), (.430, .660), (.270, .738), (.050, .772)]


def badge(part, s):
    """PULSERA 200 along the shroud, over the flat outer face."""
    up = V((-s * .12, 0, 1)).normalized()
    fall = math.radians(12)
    # Along the bike and in the plane of the panel, a little lower towards the front.
    ahead = V((s * .12 * math.sin(fall), -math.cos(fall), -math.sin(fall)))
    l, z = .237, .797
    m = frame(V((s * (.196 - .12 * (z - .80)), -l, z)), ahead if s < 0 else -ahead, up)
    text(part, "PULSERA 200", .050, m, "plate", weight=1.5, gap=1.1, lift=.003)


def chassis(paint):
    """Frame, engine, tank, seats and tail."""
    base, dark, light = paint
    part = Part()
    head = lambda z: FRONT + TRAIL - z * math.tan(math.radians(RAKE))
    rod(part, [L(0, head(.945), .945), L(0, head(.775), .775)], .038, "ink", 7)
    # The two beams that run round the engine, from the headstock to the pivot of the swingarm.
    for s in (1, -1):
        path = [L(s * .045, .372, .850), L(s * .118, .270, .772), L(s * .142, .020, .628), L(s * .140, -.150, .505), L(s * .128, -.205, .360)]
        part.sweep([(-.016, -.046), (.012, -.046), (.018, -.030), (.018, .030), (.012, .046), (-.016, .046)], path, "chrome_dk", up=(0, 0, 1), scale=[.75, .95, 1.05, 1.1, .85])
        drum(part, s * .125, s * .160, .030, (.180, .420), "ink", 8)
        # Swingarm of square tube, tail tube and rider's peg on its plate.
        part.sweep([(-.016, -.034), (.016, -.034), (.016, .034), (-.016, .034)], [L(s * .108, -.170, .415), L(s * .112, -.450, .375), L(s * .108, REAR - .045, R_REAR)], "plastic_lt", scale=[1.1, 1, .72])
        rod(part, [L(s * .115, -.060, .640), L(s * .100, -.560, .800)], .016, "ink", 5)
        part.box((.014, .110, .130), L(s * .150, -.210, .365), "plastic", turn=Matrix.Rotation(math.radians(-18), 3, "X"), taper=(1, .6))
        rod(part, [L(s * .140, -.185, .335), L(s * .175, -.185, .336)], .012, "ink", 4)
        part.box((.085, .032, .022), L(s * .212, -.185, .338), "rubber", .006)
        rod(part, [L(s * .095, -.400, .720), L(s * .140, -.420, .500), L(s * .165, -.420, .500)], .012, "ink", 4)
        part.box((.070, .028, .020), L(s * .195, -.420, .500), "rubber")
    drum(part, -.118, .118, .016, (-REAR, R_REAR), "chrome_dk", 6)
    # Engine: crankcase, covers, a barrel that leans forward and its head.
    part.box((.215, .330, .175), L(0, -.010, .345), "steel_dk", .026)
    drum(part, .100, .150, .092, (.070, .350), "chrome_dk", 10)
    drum(part, -.158, -.100, .102, (.045, .350), "chrome_dk", 10)
    drum(part, -.166, -.150, .060, (.045, .350), "plastic", 8)
    drum(part, .100, .135, .052, (-.085, .345), "plastic", 8)
    lean = Matrix.Rotation(math.radians(24), 3, "X")
    part.box((.150, .150, .200), L(0, .115, .505), "plastic_lt", .012, turn=lean)
    for k in (-1, 0, 1):
        part.box((.164, .164, .012), L(0, .115 + k * .0183, .505 + k * .041), "steel_dk", turn=lean)
    part.box((.176, .170, .090), L(0, .172, .635), "plastic", .016, turn=lean)
    part.box((.155, .330, .170), L(0, .020, .705), "ink")
    part.box((.150, .280, .180), L(0, -.235, .660), "ink")
    # Radiator between the shrouds, with its fan housing.
    tilt = Matrix.Rotation(math.radians(-10), 3, "X")
    part.box((.255, .040, .230), L(0, .352, .610), "ink", .010, turn=tilt)
    for k in range(5):
        part.box((.225, .010, .014), L(0, .375 + (2 - k) * .0072, .610 + (k - 2) * .041), "steel_dk", turn=tilt)
    for s in (1, -1):
        rod(part, [L(s * .105, .335, .510 if s > 0 else .690), L(s * .112, .240, .470 if s > 0 else .670), L(s * .060, .150, .440 if s > 0 else .640)], .013, "ink", 5)
    # Exhaust: down in front of the engine and out of a short box under the belly.
    rod(part, [L(-.030, .215, .600), L(-.045, .286, .530), L(-.055, .286, .360), L(-.070, .200, .235)], .021, "chrome", 6)
    a, b = L(-.100, -.020, .222), L(-.150, -.375, .250)
    part.lathe([(.034, 0), (.056, .040), (.060, .110), (.060, .285), (.046, .335), (.030, .358), (.020, .340)], 8, a, "steel_dk", colors=["chrome_dk", "steel_dk", "steel_dk", "chrome_dk", "ink", "ink"], turn=(b - a).to_track_quat("Z", "Y").to_matrix())
    # Belly pan: a keel that points at the front wheel.
    body(part, [(.352, .292, .372, .012, .032, .026), (.270, .200, .372, .045, .098, .104), (.080, .166, .318, .062, .132, .136), (-.085, .176, .268, .055, .122, .124)], base, colors=lambda i, j: dark if j in (0, 1, 7) else base)
    for s in (1, -1):
        m = side(s)
        ring = [m @ V(p) for p in ((.262, .334, .1075), (.080, .296, .1385), (-.060, .254, .1290), (.080, .272, .1380), (.255, .300, .1070))]
        part.face(ring if s < 0 else ring[::-1], "plate")
    # Shock absorber in the middle, chain and its guard on the left.
    low, high = L(0, -.330, .430), L(0, -.235, .705)
    d = high - low
    part.lathe([(.016, 0), (.016, .03), (.044, .035), (.034, .070), (.044, .105), (.034, .140), (.044, .175), (.034, .205), (.040, .230), (.022, .235), (.022, d.length)], 7, low, "ink",
               colors=["steel", "ink", "bus_red", "bus_red_dk", "bus_red", "bus_red_dk", "bus_red", "ink", "ink", "steel"], turn=d.to_track_quat("Z", "Y").to_matrix())
    part.box((.016, .400, .046), L(.088, -.420, .432), "ink", turn=Matrix.Rotation(math.radians(9), 3, "X"), taper=(1, .9))
    for z, k in ((.040, .045), (-.030, -.078)):
        rod(part, [L(.0835, -.085, .345 + z), L(.0835, REAR, R_REAR + k)], .007, "ink", 4)
    # Tank: high and broad in front of the knees, narrow between them.
    body(part, [(-.115, .750, .832, .050, .074, .044), (-.040, .735, .905, .066, .100, .056), (.050, .735, .982, .090, .150, .078), (.165, .745, 1.012, .110, .178, .092), (.262, .775, .990, .100, .160, .084), (.310, .830, .945, .060, .098, .060)], base,
         colors=lambda i, j: dark if j == 0 else light if j == 4 and i in (2, 3) else None)
    ring = [(.052, .036), (.052, -.036)]
    v.quad(part, frame(L(0, .110, 1.0035), (1, 0, 0), (0, -.965, .255)), .074, .118, "ink", lift=.0015)
    part.lathe([(.034, 0), (.034, .010), (.022, .016)], 8, L(0, .180, 1.008), "chrome")
    for s in (1, -1):
        panel(part, s, SHROUD, .196, base, .050, 1.07, edge=dark, middle=(.24, .82))
        # Graphite blade under the shroud: the mouth that feeds the radiator.
        panel(part, s, [(.080, .762), (.262, .734), (.428, .650), (.536, .588), (.470, .560), (.330, .610), (.200, .690)], .176, "plastic", .045, 1.04)
        badge(part, s)
        # Side cover, cut off along the beam.
        panel(part, s, [(-.050, .742), (-.330, .782), (-.440, .770), (-.300, .640), (-.200, .590)], .128, "plastic", .040, 1.06, edge="ink")
        panel(part, s, [(-.110, .728), (-.330, .764), (-.392, .756), (-.300, .690)], .136, base, .014, 1.0, edge=dark)
    # Seat in two steps: hers is a hand higher than his.
    body(part, [(.010, .770, .850, .046, .070, .042), (-.090, .748, .824, .070, .104, .076), (-.225, .745, .810, .088, .142, .112), (-.345, .765, .826, .088, .136, .104), (-.392, .800, .880, .070, .108, .082)], "ink")
    body(part, [(-.372, .845, .902, .060, .104, .080), (-.480, .862, .926, .060, .112, .088), (-.640, .888, .942, .046, .086, .066), (-.745, .908, .938, .030, .056, .042)], "ink")
    # Tail: short, sharp and pointing up.
    body(part, [(-.300, .700, .775, .050, .104, .090), (-.385, .735, .800, .054, .116, .090), (-.430, .752, .868, .056, .122, .104), (-.620, .806, .908, .048, .102, .088), (-.800, .866, .944, .036, .070, .060), (-.872, .872, .948, .030, .056, .046)], base,
         colors=lambda i, j: "plastic" if j in (0, 1, 7) else light if j in (3, 5) and i == 3 else base)
    rear = frame(L(0, -.8765, .910), (-1, 0, 0), (0, 0, 1))
    v.quad(part, rear, .100, .072, "ink", lift=.001)
    for s in (1, -1):
        # Two upright red strips, a little wider apart at the top.
        lamp = [(s * .020, -.040), (s * .040, -.036), (s * .052, .040), (s * .032, .040)]
        faces = part.loft([[rear @ V((x, y, z)) for x, y in lamp] for z in (-.010, .012)], "red_light")
        rod(part, [L(s * .104, -.455, .880), L(s * .134, -.560, .930), L(s * .118, -.740, .968), L(s * .058, -.790, .950)], .012, "plastic", 5)
        rod(part, [L(s * .030, -.905, .770), L(s * .110, -.925, .772)], .008, "ink", 4)
        part.box((.058, .038, .026), L(s * .134, -.928, .773), "amber", .008)
    # Plate holder hanging from the tail, and the mudguard over the tyre.
    part.sweep([(-.052, -.010), (0, .006), (.052, -.010), (.044, -.018), (-.044, -.018)], [L(0, -.700, .850), L(0, -.850, .830), L(0, -.955, .720), L(0, -1.010, .560)], "ink", up=(0, -.2, 1), scale=[1.2, 1, .9, .9])
    part.sweep([(-.074, -.022), (-.050, .004), (.050, .004), (.074, -.022), (0, -.012)], [L(0, -.348, .425), L(0, -.425, .545), L(0, -.545, .628), L(0, -.690, .650)], "plastic", up=(0, 0, 1), scale=[1.25, .95, 1, .85])
    n = frame(L(0, -1.000, .625), (-1, 0, 0), (0, -.052, .160))
    v.plate(part, n @ Matrix.Translation((0, 0, .014)), PLATE, "yellow", .215, .125)
    # Gear lever and brake pedal.
    rod(part, [L(.160, -.150, .330), L(.170, .000, .300), L(.212, .005, .302)], .008, "chrome_dk", 4)
    rod(part, [L(-.160, -.160, .320), L(-.176, .000, .290), L(-.216, .005, .292)], .008, "chrome_dk", 4)
    return part


def build(paint="azul_ns", stand=0, turned=0):
    """Angles in degrees: `stand` folds the kickstand (80 is up), `turned` steers left."""
    v.colours()
    paint = v.PAINTS[paint]
    leg, pivot = motos.kickstand()
    marks = {"seat": L(0, -.215, .812), "grip_l": L(.320, .255, 1.022), "grip_r": L(-.320, .255, 1.022), "peg_l": L(.212, -.185, .350), "peg_r": L(-.212, -.185, .350)}
    objects = motos.join(NAME, kit.empty(NAME), chassis(paint), fork(paint), motos.steering(FRONT, RAKE, TRAIL, .84), (L(0, FRONT, R_FRONT), L(0, REAR, R_REAR)), (wheel(True), wheel(False)), marks, [("kickstand", leg, pivot, stand)])
    next(o for o in objects if o.name == f"{NAME}_fork").rotation_euler.z = math.radians(turned)
    return objects


VIEWS = {
    "front": ((2.0, -2.5, 1.25), (0, -.02, .58), 46), "right": ((-2.0, -2.4, 1.25), (0, 0, .58), 46), "rear": ((1.8, 2.5, 1.35), (0, .05, .60), 46),
    "side": ((4.0, 0, .85), (0, .02, .60), 56), "off": ((-4.0, 0, .85), (0, .02, .60), 56), "nose": ((0, -3.6, 1.15), (0, 0, .66), 62), "tail": ((0, 3.6, 1.35), (0, 0, .66), 62),
    "ride": ((0, .34, 1.62), (0, -1.0, .80), 24), "face": ((.55, -1.75, 1.10), (0, -.55, .88), 62),
}


def preview():
    """The delivered file from both ends, resting on its stand."""
    for x, y, turn in ((-1.02, 0, -48), (1.16, .25, 128)):
        before = set(kit.bpy.data.objects)
        kit.bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, f"{NAME}.glb"))
        root = next(o for o in set(kit.bpy.data.objects) - before if o.parent is None)
        root.rotation_mode = "QUATERNION"
        root.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(LEAN), 4, "Y")
    kit.stage()
    kit.bpy.data.objects["sun"].data.energy = 4.6
    kit.shoot(os.path.join(kit.PREVIEWS, f"{NAME}.png"), (.2, -5.6, 1.55), (.06, 0, .62), 47, (1600, 760), 64)


if __name__ == "__main__":
    wanted = kit.args()
    kit.reset()
    if wanted[:1] == ["preview"]:
        preview()
    else:
        objects = build(turned=25 if "turned" in wanted else 0)
        print("STATS", kit.stats(objects), [(o.name, kit.stats([o])[0]) for o in objects if o.type == "MESH"])
        if wanted[:1] == ["look"]:
            v.look(wanted[1], NAME, VIEWS, [w for w in wanted[2:] if w != "turned"])
        else:
            print("EXPORT", kit.export(NAME, objects))
