"""What stands and hangs in a street of La Candelaria: sweets cart, bus stop, neon
notices, posts with their tangle of cables, dead telephone, bollards, mural, graffiti.

Three files: carrito_dulces.glb (standing and knocked over), paradero.glb, and
callejero.glb with one node per piece. Front to -Y, origin at the centre of the base.
Posts, lamp and bus stop have it on the axis of the pole. Pieces for a wall (`aviso_*`,
`grafiti_*`, `mural_*`, `toldo`) have their back on y = 0 and grow towards -Y.
`cables_*` start at the foot of one post and end 12 m further along +Y; they fit the
hooks of calle_utility_pole too. `open` is in degrees; it turns about the vertical
unless `axis` says otherwise.

Run: Blender --background --factory-startup --python callejero.py [-- look DIR MODE ITEM... | -- preview]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector

import kit
import lucia
from calle import HOOKS
from colombianos import at, blob, scrawl
from kit import GLOW, Part, frame, text
from objetos import GLYPHS, UP, disc, flat, front, rect, rod, settle, turn, wrap

V = Vector
C = .9
TONES = {
    "neon_y": "F7F02E", "neon_p": "FF5CA8", "neon_o": "FF8420", "neon_g": "6BE35A", "bus_blue": "1A62D2", "bus_blue_dk": "124795", "teal": "1E9A9A", "teal_dk": "12505C",
    "violet": "6B4BA6", "violet_dk": "35285F", "peach": "F9B98A", "lime": "B4D64B", "paint": "F8F4EA",
}
NEON = ("neon_y", "neon_p", "neon_o", "neon_g")
TICK = lambda x: [(x - .5, 7.3), (x + .5, 8.3)]
G = kit.GLYPHS
G.update(GLYPHS)
G.update({
    "Y": (4, [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]]), "Q": (4, G["O"][1] + [[(2.4, 1.6), (4.3, -.4)]]), "$": (4, G["S"][1] + [[(2, 7.6), (2, 5.8)], [(2, .2), (2, -1.6)]]),
    "6": (4, [[(4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, C), (C, 0), (4 - C, 0), (4, C), (4, 3.4 - C), (4 - C, 3.4), (0, 3.4)]]),
    "9": (4, [[(0, C), (C, 0), (4 - C, 0), (4, C), (4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, 2.6 + C), (C, 2.6), (4, 2.6)]]),
    "Á": (4, G["A"][1] + [TICK(2)]), "É": (3.6, G["E"][1] + [TICK(1.8)]), "Í": (0, G["I"][1] + [TICK(0)]), "Ó": (4, G["O"][1] + [TICK(2)]),
    "Ñ": (4, G["N"][1] + [[(.6, 7.4), (1.5, 8.1), (2.5, 7.4), (3.4, 8.1)]]), ".": (.3, [[(0, 0), (.3, 0)]]),
})
WALL = frame((0, 0, 0), (1, 0, 0), UP)          # u to the right, v up, n out of the wall


# -- helpers ------------------------------------------------------------------
def lifted(m, n):
    return m @ Matrix.Translation((0, 0, n))


def clip(points, box):
    """Keep the part of an outline that lies inside a rectangle."""
    u0, u1, v0, v1 = box
    for axis, limit, keep in ((0, u0, 1), (0, u1, -1), (1, v0, 1), (1, v1, -1)):
        fresh = []
        for a, b in zip(points, points[1:] + points[:1]):
            p, q = (a[axis] - limit) * keep, (b[axis] - limit) * keep
            if p >= 0:
                fresh.append(a)
            if p * q < 0:
                t = p / (p - q)
                fresh.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        points = fresh
        if len(points) < 3:
            return []
    return points


def shape(p, m, points, color, lift, box=None):
    """Flat outline in any order of turning, cut to a rectangle if asked."""
    points = [tuple(q) for q in points]
    if box:
        points = clip(points, box)
        points = [q for i, q in enumerate(points) if math.dist(q, points[i - 1]) > 1e-5]
    if len(points) < 3:
        return
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    if abs(area) > 1e-7:
        flat(p, m, points if area > 0 else points[::-1], color, lift)


def line(p, m, points, wide, color, lift):
    """Brush stroke of constant width."""
    for quad in kit._stroke(points, wide / 2):
        p.face([m @ V((q.x, q.y, lift)) for q in quad], color)


def place(u, v, size=1.0, angle=0.0, mirror=False):
    """Function that puts an outline drawn at the origin somewhere on the wall."""
    a = math.radians(angle)
    s = -size if mirror else size
    return lambda points: [(u + s * (x * math.cos(a) - y * math.sin(a)), v + size * (x * math.sin(a) + y * math.cos(a))) for x, y in points]


def tuft(p, x, y, size, seed, blades=6, colors=("leaf", "leaf_dk")):
    rng = random.Random(seed)
    for i in range(blades):
        a = math.tau * i / blades + rng.uniform(-.4, .4)
        way, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)) * size * .13
        foot = V((x, y, 0)) + way * size * .15
        tip = foot + way * size * .5 + UP * size * rng.uniform(.7, 1.2)
        p.loft([[foot - side, foot + side, foot + way * size * .10 + UP * .004], [tip, tip.copy(), tip.copy()]], colors[i % len(colors)])


# -- neon notices ----------------------------------------------------------------
def notice(w, h, color, seed, lines, tear=None, bitten=1.0):
    """Neon cardboard taped to a wall and lettered with a thick marker.
    `lines` holds (words, u, v, width, height, weight)."""
    p = Part()
    rng = random.Random(seed)
    a, b = w / 2, .0
    corners = {"bl": [(-a, b)], "br": [(a, b + .008)], "tr": [(a - .004, h)], "tl": [(-a + .005, h - .008)]}
    if tear:
        # A bite out of one corner, with the paper's pale core along the rip.
        x, y = (1 if tear[1] == "r" else -1), (1 if tear[0] == "t" else -1)
        bite = [(.26, 0), (.21, .035), (.17, .028), (.13, .075), (.075, .070), (.045, .125), (0, .150)]
        rip = [(x * (a - u * bitten * w / .62), (h - v * bitten if y > 0 else v * bitten)) for u, v in bite]
        corners[tear] = rip if x * y < 0 else rip[::-1]
    outline = corners["bl"] + corners["br"] + corners["tr"] + corners["tl"]
    p.loft([[WALL @ V((u, v, n)) for u, v in outline] for n in (.001, .008)], color)
    if tear:
        line(p, WALL, corners[tear], .010, "paint", .0092)
    m = lifted(WALL, .0082)
    for i, (words, u, v, wide, high, weight) in enumerate(lines):
        scrawl(p, words, wide, high, m @ Matrix.Translation((u, v, 0)), "ink", seed + i, weight, 1.3)
    for name, (x, y) in {"bl": (-1, -1), "br": (1, -1), "tr": (1, 1), "tl": (-1, 1)}.items():
        if name == tear:
            continue
        u, v, s = x * (a - .004), (h - .004 if y > 0 else .004), .045 * rng.uniform(.85, 1.1)
        t = .014
        ring = [(u - x * (s + t), v + y * (0 - t + .006), .0100), (u - x * (s - t), v + y * (t + .006), .0030), (u + x * (t + .006), v - y * (s - t), .0030), (u + x * (0 - t + .006), v - y * (s + t), .0100)]
        ring = [WALL @ V(q) for q in ring]
        face = p.face(ring, "arepa")
        face.normal_update()
        if face.normal.y > 0:
            face.normal_flip()
    return p


def aviso_minutos():
    p = notice(.74, .52, "neon_y", 3, [("MINUTOS", 0, .415, .66, .150, 2.0), ("$200", 0, .205, .52, .225, 1.8), ("A TODO OPERADOR", 0, .048, .62, .052, 1.5)])
    line(p, WALL, [(-.31, .096), (.30, .102)], .008, "bus_red", .0092)
    return p


def aviso_arriendo():
    p = notice(.84, .54, "neon_p", 8, [("SE", -.20, .455, .16, .105, 2.0), ("ARRIENDA", 0, .285, .76, .170, 2.0), ("INFORMES AQUÍ", 0, .085, .62, .070, 1.6)])
    line(p, WALL, [(-.36, .170), (.36, .176)], .011, "ink", .0092)
    # A little house, drawn in a hurry.
    line(p, WALL, [(.06, .430), (.06, .465), (.14, .515), (.22, .465), (.22, .405), (.06, .405), (.06, .440)], .010, "ink", .0092)
    shape(p, WALL, [(.115, .405), (.155, .405), (.155, .452), (.115, .452)], "ink", .0100)
    return p


def aviso_tamales():
    p = notice(.80, .56, "neon_o", 12, [("HAY", -.17, .455, .36, .145, 2.1), ("TAMALES", 0, .265, .72, .180, 2.1), ("SÁBADO Y DOMINGO", 0, .070, .68, .060, 1.5)])
    q = place(.22, .455, 1)
    shape(p, WALL, q([(-.075, -.050), (.055, -.055), (.085, .000), (.040, .040), (-.045, .040), (-.095, .000)]), "green_wood", .0092)
    shape(p, WALL, q([(-.030, .034), (.030, .034), (.075, .080), (.030, .066), (.005, .092), (-.020, .066), (-.070, .082)]), "leaf", .0100)
    line(p, WALL, q([(-.030, .038), (.030, .038)]), .012, "paint", .0110)
    line(p, WALL, q([(-.002, .036), (.012, -.052)]), .008, "paint", .0118)
    return p


def aviso_hielo():
    p = notice(.62, .46, "neon_g", 17, [("SE VENDE", 0, .355, .50, .105, 1.9), ("HIELO", 0, .175, .54, .190, 2.2)])
    line(p, WALL, [(-.25, .052), (.24, .058)], .012, "bus_blue", .0092)
    return p


def aviso_pan():
    return notice(.60, .42, "neon_p", 23, [("NO HAY", 0, .320, .46, .115, 2.0), ("PAN", .07, .135, .38, .185, 2.2)], tear="bl")


def aviso_hijo():
    """The only one that asks for something: a photograph too faded to see the face."""
    p = notice(.46, .66, "neon_y", 31, [("BUSCO A", -.03, .590, .32, .070, 1.9), ("MI HIJO", 0, .505, .39, .092, 2.0), ("ANDRÉS", 0, .152, .30, .060, 1.8), ("17 AÑOS", 0, .068, .27, .054, 1.7)], tear="tr", bitten=.5)
    shape(p, WALL, rect(0, .322, .210, .240), "paint", .0092)
    shape(p, WALL, rect(0, .322, .182, .212), "glass_lt", .0104)
    shape(p, WALL, [(-.074, .217), (.074, .217), (.066, .270), (.024, .290), (-.024, .290), (-.066, .270)], "wall_blue", .0116)
    shape(p, WALL, disc(0, .338, .040, 9), "arepa_dk", .0128)
    shape(p, WALL, [(-.043, .334), (-.040, .374), (0, .392), (.040, .374), (.043, .334), (.028, .358), (-.028, .358)], "hair", .0140)
    return p


# -- posts and cables ---------------------------------------------------------------
LEAN = 6.0


def tangle(p, x, y, z, seed, loops=3, r=.21):
    """Spare cable coiled and left hanging from the post."""
    rng = random.Random(seed)
    for i in range(loops):
        k, tilt = r * rng.uniform(.80, 1.20), rng.uniform(-.25, .25)
        path = [(x + k * .82 * math.sin(math.tau * j / 9) + .02 * i, y - .03 - .022 * i + tilt * .10 * math.cos(math.tau * j / 9), z - k + k * 1.05 * math.cos(math.tau * j / 9)) for j in range(9)]
        rod(p, path, .011, ("ink", "plastic", "ink")[i % 3], 3, closed=True)


def droop(p, a, b, sag, color="ink", r=.010, steps=6):
    a, b = V(a), V(b)
    rod(p, [a.lerp(b, i / steps) - UP * sag * 4 * (i / steps) * (1 - i / steps) for i in range(steps + 1)], r, color, 3)


def crossarm(p, color="plank_dk"):
    p.box((1.70, .10, .12), (0, -.13, 6.72), color, .012)
    for s in (-1, 1):
        rod(p, [(s * .50, -.13, 6.68), (0, -.115, 6.30)], .012, "iron", 3)
    for x, _ in HOOKS[:4]:
        p.lathe([(.022, 6.78), (.045, 6.82), (.030, 6.86), (.045, 6.90), (.018, 6.95)], 6, (x, -.13, 0), "zocalo_red")
    for z in (6.05, 5.80):
        p.box((.10, .16, .06), (0, -.15, z), "iron")


def poste_luz():
    """Concrete post with transformer, street lamp, meters and years of cable."""
    p = Part()
    p.lathe([(.175, 0), (.170, .42), (.100, 7.95), (.05, 7.98)], 8, color="slab_a", colors=["kerb_dk", "slab_a", "slab_b"])
    for i in range(5):
        z = .42 + .19 * i
        p.lathe([(.1725 - .0018 * i, z), (.1710 - .0018 * i, z + .19)], 8, color="yellow" if i % 2 == 0 else "ink", caps=(False, False))
    crossarm(p)
    # Transformer on its bracket, with fins and bushings.
    x, z = .43, 4.92
    p.lathe([(.20, 0), (.235, .04), (.235, .68), (.20, .73), (.05, .76)], 10, (x, .02, z), "steel_dk", colors=["chrome_dk", "steel_dk", "steel", "steel"])
    for i in range(6):
        a = -math.pi / 2 + (i - 2.5) * .42
        p.box((.05, .016, .50), (x + .250 * math.cos(a), .02 + .250 * math.sin(a), z + .36), "steel", turn=Matrix.Rotation(a, 3, "Z"))
    for dx in (-.09, .09):
        p.lathe([(.034, 0), (.020, .05), (.030, .09), (.014, .16)], 6, (x + dx, .02, z + .72), "zocalo_red")
    for dz in (.12, .58):
        p.box((.30, .10, .07), (.15, .02, z + dz), "iron")
    flat(p, frame((x, -.2165, z + .36), (1, 0, 0), UP), [(-.055, -.05), (.055, -.05), (0, .055)], "yellow", .036)
    # Lamp over the road, on the side of the kerb.
    rod(p, [(-.06, 0, 7.20), (-.42, 0, 7.62), (-1.20, 0, 7.78)], .030, "steel", 5)
    p.box((.16, .12, .05), (-.05, 0, 7.18), "steel_dk")
    p.loft([[V((-1.12, y * .06, 7.77 + h * .035)) for y, h in ((-1, -1), (1, -1), (.7, 1), (-.7, 1))], [V((-1.34, y * .12, 7.80 + h * .055)) for y, h in ((-1, -1), (1, -1), (.7, 1), (-.7, 1))], [V((-1.66, y * .08, 7.80 + h * .03)) for y, h in ((-1, -1), (1, -1), (.7, 1), (-.7, 1))]], "steel_dk")
    p.box((.30, .15, .035), (-1.42, 0, 7.735), "lamp", 0, slot=GLOW, taper=(1.12, 1.12))
    # Conduit, meter boxes and the cables that nobody dares to touch.
    rod(p, [(.02, -.178, .10), (.02, -.172, 1.55)], .020, "stone", 5)
    p.box((.24, .12, .34), (0, -.215, 1.72), "steel", .010)
    flat(p, front(-.275, 1.74), rect(0, 0, .13, .12), "glass", .0015)
    rod(p, [(.05, -.200, 1.88), (.05, -.170, 3.40), (.02, -.150, 5.40)], .013, "ink", 4)
    p.box((.30, .16, .22), (-.10, -.20, 5.28), "plastic_lt", .010)
    tangle(p, -.14, -.16, 5.18, 4, 4, .24)
    for a, b, sag, c in (((-.72, -.13, 6.78), (-.10, -.16, 5.40), .28, "ink"), ((-.30, -.13, 6.78), (.34, .02, 5.80), .18, "plastic"), ((.30, -.13, 6.78), (.52, .02, 5.80), .14, "ink"), ((.72, -.13, 6.78), (.52, .02, 5.80), .10, "zocalo_red"),
                         ((0, -.20, 5.80), (-.22, -.22, 5.22), .22, "ink"), ((0, -.20, 6.05), (.10, -.18, 5.10), .30, "bus_grey")):
        droop(p, a, b, sag, c)
    # A cut end that sways over the pavement.
    rod(p, [(-.18, -.24, 5.20), (-.26, -.30, 4.30), (-.22, -.33, 3.30), (-.30, -.34, 2.95)], .011, "ink", 3)
    # Bills pasted over older bills.
    for a, b, z0, z1, c in ((-1, 2, 1.95, 2.30, "neon_p"), (-2, 0, 2.18, 2.46, "paint"), (1, 3, 1.40, 1.80, "neon_g"), (3, 5, 1.60, 2.02, "neon_y")):
        r = (.170 - (z0 - .42) * .0093) * math.cos(math.pi / 8)
        wrap(p, r, z0, z1, a, b, 8, c, .004 if c != "paint" else .007)
    m = front(-.1530, 2.125)
    for v, wide in ((.10, .085), (.045, .095), (-.010, .070), (-.075, .095)):
        flat(p, m, rect(0, v, wide, .028), "ink", .009)
    return p


def poste_torcido():
    """The old post further down: no lamp, no transformer, and it leans."""
    p = Part()
    q = Part()
    q.lathe([(.150, .02), (.092, 7.30), (.04, 7.33)], 8, color="slab_b", colors=["slab_b", "kerb_dk"])
    q.lathe([(.1475, .55), (.1410, 1.35)], 8, color="wall_blue", caps=(False, False))
    crossarm(q, "wood_lt")
    for z in (2.40, 3.65, 4.90):
        q.lathe([(.1360 - (z - 2.4) * .0080, z), (.1360 - (z - 2.4) * .0080, z + .05)], 8, color="iron", caps=(False, False))
    tangle(q, .10, -.13, 5.72, 9, 5, .27)
    tangle(q, -.06, -.13, 4.55, 13, 2, .17)
    q.box((.20, .13, .26), (.10, -.17, 5.05), "steel_dk", .010)
    for a, b, sag, c in (((-.72, -.13, 6.78), (.06, -.18, 5.18), .55, "ink"), ((-.30, -.13, 6.78), (.16, -.18, 5.18), .30, "plastic"), ((.72, -.13, 6.78), (.16, -.16, 5.16), .50, "ink"), ((0, -.20, 6.05), (0, -.17, 4.55), .20, "ink")):
        droop(q, a, b, sag, c)
    rod(q, [(-.05, -.16, 4.60), (-.20, -.26, 3.60), (-.12, -.30, 2.70), (-.22, -.34, 2.25)], .011, "ink", 3)
    # Bare iron where the concrete has come away.
    m = frame((0, -.1360 * math.cos(math.pi / 8) - .002, 1.75), (1, 0, 0), UP)
    flat(q, m, [(-.045, -.17), (.020, -.20), (.048, -.02), (.030, .16), (-.030, .20), (-.050, .02)], "slab_c", .003)
    for u in (-.018, .014):
        flat(q, m, rect(u, 0, .010, .26), "tile_d", .007)
    p.add(q, turn(LEAN, "Y"))
    # Rough collar poured to hold it.
    p.lathe([(.30, 0), (.27, .09), (.19, .13), (.10, .13)], 9, color="kerb_dk", colors=["kerb", "kerb_dk", "kerb"])
    tuft(p, .28, -.12, .16, 5)
    tuft(p, -.27, .10, .12, 6)
    return p


def sneakers(p, spot):
    """A pair thrown over the cable by their laces."""
    spot, k = V(spot), 1.25
    for s, long, spin in ((-1, .34, 30), (1, .62, -25)):
        toe = spot + V((s * .05, s * .05, -long))
        rod(p, [spot + V((0, 0, .015)), spot + V((s * .020, s * .02, -.05)), toe], .006, "paint", 3)
        m = Matrix.Translation(toe) @ turn(spin) @ turn(62, "X") @ Matrix.Scale(k, 4)
        side = lambda z, k, a, b: [m @ V((x * k, y, z)) for x, y in ((-.030, b), (.030, b), (.042, b - .06), (.040, a + .03), (.018, a), (-.018, a), (-.040, a + .03), (-.042, b - .06))]
        p.loft([side(-.055, 1, -.20, .06), side(-.028, 1.02, -.20, .06)], "paint")
        p.loft([side(-.028, .94, -.19, .055), side(.012, .84, -.165, .055), side(.030, .60, -.05, .05)], "canvas_red", colors=lambda i, j: "ink" if i == 1 and j == 0 else None)


def cables(goal):
    """Twelve metres of power, telephone and television, post to post along +Y."""
    p = Part()
    ends = [(goal @ V((x, -.13, z))) + V((0, 12, 0)) for x, z in HOOKS]
    for k, (x, z) in enumerate(HOOKS):
        droop(p, (x, -.13, z), ends[k], .30 + .07 * (k % 3), r=.013, steps=9)
    for k, (dz, sag, c) in enumerate(((-.10, .62, "ink"), (-.18, .74, "plastic"), (-.05, .95, "ink"))):
        a = V((.05 - .05 * k, -.18, 5.80 + dz))
        droop(p, a, goal @ a + V((0, 12, 0)), sag, c, .012 + .004 * (k == 1), 9)
    a, b = V((.0, -.13, 5.80)), ends[5]
    t = 5 / 9
    sneakers(p, a.lerp(b, t) - UP * (.30 + .07 * 2) * 4 * t * (1 - t))
    # A kite that stayed up there.
    t = 7 / 9
    top = V((.72, -.13, 6.92)).lerp(ends[3], t) - UP * .30 * 4 * t * (1 - t)
    m = Matrix.Translation(top + V((0, 0, -.22))) @ turn(70) @ turn(18, "Y")
    for back in (0, 1):
        for pts, c in ((((0, .24), (-.16, .06), (0, .06)), "neon_y"), (((0, .24), (0, .06), (.16, .06)), "canvas_red"), (((0, -.22), (0, .06), (-.16, .06)), "bus_blue"), (((0, -.22), (.16, .06), (0, .06)), "neon_y")):
            tri = [m @ V((x, .003 * back, z)) for x, z in pts]
            p.face(tri[::-1] if back else tri, c)
    rod(p, [m @ V(c) for c in ((0, 0, -.22), (.06, .02, -.45), (-.04, .03, -.70), (.05, .02, -.95))], .006, "canvas_red", 3)
    return p


# -- on the pavement ---------------------------------------------------------------------
CORD = V((-.10, -.135, 1.30))            # where the telephone's cord comes out


def telefono_publico():
    """Pay phone that has not worked for years."""
    p = Part()
    w, d, h0, h1 = .58, .42, .92, 1.86
    p.box((w, d, h0 - .06), (0, 0, (h0 - .06) / 2 + .06), "steel", .012)
    p.box((w - .06, d - .06, .07), (0, 0, .035), "iron")
    for s in (-1, 1):
        p.box((.035, d, h1 - h0), (s * (w / 2 - .0175), 0, (h0 + h1) / 2), "steel_dk")
    p.box((w - .07, .04, h1 - h0), (0, d / 2 - .02, (h0 + h1) / 2), "steel_dk")
    # Rounded hood with its band.
    hood = [(-d / 2 - .05, 1.80), (-d / 2 - .05, 1.98), (-d / 2 + .02, 2.05), (d / 2 - .06, 2.05), (d / 2, 1.98), (d / 2, 1.80)]
    p.loft([[V((x, y, z)) for y, z in hood] for x in (-w / 2 - .015, w / 2 + .015)], "bus_blue_dk", colors=lambda i, j: ("bus_blue", "bus_blue_dk", "bus_blue_dk", "bus_blue_dk", "steel_dk", "bus_blue_dk")[j])
    text(p, "TELÉFONO", .068, front(-d / 2 - .05, 1.885), "paint", 1.5, 1.5, lift=.0025)
    p.box((w - .07, d - .05, .014), (0, 0, h0 + .007), "chrome_dk")
    # The set itself: screen, keys, slot and an empty hook.
    p.box((.30, .115, .46), (.03, .115, 1.42), "bus_grey", .012)
    m = front(.0575, 1.42)
    flat(p, m, rect(.065, .165, .135, .050), "ink", .002)
    flat(p, m, [(.005, .150), (.060, .150), (.040, .185), (.005, .185)], "glass", .004)
    for i in range(3):
        for j in range(4):
            if (i, j) not in ((0, 3), (2, 1)):
                flat(p, m, rect(.040 + .036 * i, .095 - .034 * j, .026, .024), "plastic", .003)
            else:
                flat(p, m, rect(.040 + .036 * i, .095 - .034 * j, .020, .018), "ink", .002)
    flat(p, m, rect(.075, -.085, .070, .010), "ink", .002)
    flat(p, m, rect(.075, -.165, .090, .055), "steel_dk", .002)
    flat(p, m, rect(.075, -.165, .070, .035), "ink", .004)
    p.box((.060, .050, .040), (-.080, .050, 1.555), "plastic")
    p.box((.060, .050, .030), (-.080, .050, 1.325), "plastic")
    p.lathe([(.016, 0), (.014, .03)], 6, CORD + V((0, .185, 0)), "chrome_dk", turn=turn(90, "X").to_3x3())
    rod(p, [CORD + V((0, .160, 0)), CORD + V((0, .06, .008)), CORD], .009, "chrome", 4)
    # What the years have left on it: tags, bills, rust, weeds.
    side = frame((-w / 2, 0, 0), (0, -1, 0), UP)
    line(p, side, [(-.13, 1.18), (-.06, 1.42), (-.02, 1.20), (.05, 1.44), (.08, 1.22), (.15, 1.36)], .022, "violet", .003)
    line(p, side, [(-.14, 1.13), (.16, 1.10)], .016, "violet", .003)
    other = frame((w / 2, 0, 0), (0, 1, 0), UP)
    line(p, other, [(.14, 1.52), (.02, 1.62), (-.10, 1.50), (0, 1.40), (.12, 1.44), (.02, 1.54), (-.04, 1.48)], .022, "neon_p", .003)
    m = front(-d / 2, .50)
    flat(p, m, rect(-.09, .10, .22, .28), "neon_g", .003)
    flat(p, m, [(.010, -.02), (.19, .01), (.17, .27), (.10, .24), (.02, .26)], "paint", .006)
    for v, wide in ((.17, .16), (.12, .13), (.07, .16), (.02, .10)):
        flat(p, m, rect(-.10, v, wide, .026), "ink", .005)
    for v, wide in ((.17, .11), (.13, .12), (.09, .09)):
        flat(p, m, rect(.095, v, wide, .014), "bus_red_dk", .008)
    for u, v, s in ((-.22, -.36, .07), (-.10, -.39, .05), (.20, -.38, .08)):
        flat(p, m, [(u + x, max(-.435, v + y * .8)) for x, y in blob(random.Random(int(s * 999)), s, 7, .3)], "tile_d", .002)
    tuft(p, -.33, -.10, .17, 2)
    tuft(p, .32, .08, .14, 3)
    tuft(p, .20, -.25, .11, 4, 5)
    return p


def telefono_auricular():
    """Handset at the end of its armoured cord; the origin is where the cord hangs from."""
    p = Part()
    drop = -.46
    rod(p, [(0, 0, 0), (0, -.10, -.03), (0, -.145, -.14), (0, -.140, -.30), (0, -.140, drop)], .008, "chrome", 4)
    m = Matrix.Translation((0, -.140, drop - .105)) @ turn(12, "X")
    p.sweep([(-.015, -.012), (.015, -.012), (.015, .012), (-.015, .012)], [m @ V(c) for c in ((0, .012, .085), (0, -.010, .055), (0, -.014, 0), (0, -.010, -.055), (0, .012, -.085))], "ink", up=(1, 0, 0))
    for s in (-1, 1):
        p.lathe([(.022, -.026), (.032, -.012), (.030, .012)], 8, m @ V((0, .010, s * .088)), "ink", turn=(turn(12, "X") @ turn(-90 + s * 12, "X")).to_3x3(), colors=["plastic", "plastic"])
    return p


def bolardo(lean=0.0):
    """Iron bollard with a bright collar."""
    p = Part()
    q = Part()
    q.lathe([(.085, 0), (.080, .56), (.095, .58), (.095, .64), (.078, .66), (.078, .74), (.060, .80), (.0, .825)], 10, color="iron_green", colors=["iron_green", "iron_green", "yellow", "yellow", "iron_green", "iron_green", "iron_green"])
    q.lathe([(.0835, .20), (.0820, .30)], 10, color="paint", caps=(False, False))
    p.add(q, Matrix.Translation((0, 0, .019)) @ turn(lean, "Y") if lean else None)
    p.lathe([(.135, 0), (.130, .035), (.100, .050)], 10, color="kerb_dk" if lean else "iron", colors=["iron", "iron"])
    if lean:
        flat(p, Matrix(), [(-.20, -.03), (-.13, -.09), (-.02, -.17), (.10, -.15), (.19, -.05), (.17, .10), (.04, .18), (-.12, .14)], "ink", .004)
        tuft(p, -.15, -.06, .12, 8, 5)
    return p


HINGE = .86


def caneca():
    """Frame of a street bin; the drum hangs from it and tips over to be emptied."""
    p = Part()
    for s in (-1, 1):
        rod(p, [(s * .245, .0, .02), (s * .245, 0, 1.02)], .021, "iron_green", 6)
        p.box((.13, .13, .02), (s * .245, 0, .010), "iron")
        p.lathe([(.026, -.018), (.026, .018)], 6, (s * .232, 0, HINGE), "chrome_dk", axis="X")
    rod(p, [(-.245, 0, 1.02), (.245, 0, 1.02)], .021, "iron_green", 6)
    p.box((.36, .012, .13), (0, 0, 1.10), "cart_green", 0)
    for s in (-1, 1):
        text(p, "BASURA", .058, frame((0, s * .006, 1.10), (-s, 0, 0), UP), "paint", 1.5, 1.5, lift=.002)
    return p


def caneca_balde():
    p = Part()
    r, low, high = .200, .20 - HINGE, .94 - HINGE
    p.lathe([(r * .86, low), (r * .93, low + .04), (r, high - .05), (r * 1.06, high - .04), (r * 1.06, high), (r * .95, high), (r * .90, high - .12), (0, high - .14)], 12, color="steel", caps=(True, False),
            colors=["steel_dk", "steel", "cart_green_dk", "cart_green", "cart_green_dk", "chrome_dk", "ink"])
    for i in range(12):
        a = math.tau * i / 12
        for row in range(3):
            k = (r * (.945 + .020 * row)) * math.cos(math.pi / 12)
            z = low + .16 + .17 * row
            m = frame((k * math.cos(a), k * math.sin(a), z), (-math.sin(a), math.cos(a), 0), UP)
            flat(p, m, [(-.020, 0), (0, -.045), (.020, 0), (0, .045)], "ink", .006)
    # What nobody came to collect.
    for x, y, z, s, c in ((-.06, .03, .02, .085, "bag"), (.07, -.03, .015, .075, "paint"), (.02, .08, .03, .06, "neon_g")):
        p.lathe([(s, -.06), (s * .9, .02), (s * .35, .06), (s * .45, .09)], 6, (x, y, high - .10 + z), c)
    return p


def concertina():
    """Two metres of razor wire for the top of a wall."""
    p = Part()
    turns, each, r = 9, 7, .17
    path = [(-1.0 + 2.0 * i / (turns * each), r * 1.02 * math.cos(math.tau * i / each) * (1 if (i // each) % 2 else .86), .185 + r * math.sin(math.tau * i / each) * (1 if (i // each) % 2 else .9)) for i in range(turns * each + 1)]
    rod(p, path, .0090, "steel", 3)
    for i in range(2, len(path) - 1, 3):
        a, b = V(path[i]), V(path[i + 1])
        way = (b - a).normalized()
        side = way.cross(V((1, 0, 0))).normalized()
        c = a.lerp(b, .5)
        for s in (-1, 1):
            p.face([c - way * .016, c + way * .016, c + side * s * .046][::s], "chrome")
            p.face([c + way * .016, c - way * .016, c + side * s * .046][::s], "chrome")
    for z in (.035, .33):
        rod(p, [(-1, 0, z), (1, 0, z)], .005, "steel_dk", 3)
    for x in (-.92, .92):
        rod(p, [(x, 0, 0), (x, 0, .40)], .012, "iron", 4)
        p.box((.09, .09, .010), (x, 0, .005), "iron")
    return p


def tyre(p, z, color, tread, r=.31):
    """Old tyre on its side, painted by the neighbours."""
    lines = [(r * .56, .030), (r * .90, 0), (r, .035), (r, .155), (r * .90, .190), (r * .56, .160), (r * .56, .030)]
    rows = [[V((q * math.cos(math.tau * j / 14), q * math.sin(math.tau * j / 14), z + h)) for j in range(14)] for q, h in lines]
    p.loft(rows, color, colors=lambda i, j: tread if i == 2 and j % 2 else color, caps=(False, False))


def soil(p, z, r=.31):
    flat(p, Matrix.Translation((0, 0, z)), disc(0, 0, r * .62, 10), "wood_dk", 0)


def matera_llanta_alta():
    """Two tyres and a geranium."""
    p = Part()
    rng = random.Random(4)
    tyre(p, 0, "neon_p", "paint")
    tyre(p, .185, "yellow", "yellow_dk")
    soil(p, .330)
    for i in range(24):
        a, k = i * 2.39996, .30 * math.sqrt((i + .5) / 24)
        c = V((k * .95 * math.cos(a), k * .95 * math.sin(a), .40 + .24 * (1 - (k / .31) ** 2) + rng.uniform(-.02, .02)))
        s = rng.uniform(.060, .085)
        m = Matrix.Translation(c) @ turn(math.degrees(a)) @ turn(20 + 45 * k / .3, "Y")
        p.loft([[m @ V((x * s, y * s, -.012)) for x, y in ((-.8, -.4), (-.2, -1), (.7, -.8), (1, 0), (.7, .8), (-.2, 1), (-.8, .4))], [m @ V((.05 * s, 0, .022))] * 7], ("leaf_dk", "green_wood_lt", "leaf")[i % 3])
    for i in range(8):
        a, k = i * 2.39996 + .5, .27 * math.sqrt((i + .5) / 8)
        c = V((k * math.cos(a), k * math.sin(a), .52 + .23 * (1 - (k / .31) ** 2) + rng.uniform(0, .04)))
        rod(p, [c - UP * .16, c], .006, "leaf_dk", 3)
        p.lathe([(0, -.030), (.048, -.006), (.036, .026), (0, .036)], 6, c, ("flower_red", "flower_pink")[i % 2], caps=(False, False))
    return p


def matera_llanta_baja():
    """One tyre with aloe, the plant that keeps bad luck away."""
    p = Part()
    rng = random.Random(6)
    tyre(p, 0, "paint", "bus_blue")
    soil(p, .150)
    for ringful, tilt, long in ((8, 62, .34), (6, 36, .42), (4, 14, .46)):
        for i in range(ringful):
            m = Matrix.Translation((0, 0, .145)) @ turn(360 * i / ringful + tilt * 3 + rng.uniform(-8, 8)) @ turn(tilt + rng.uniform(-6, 6), "Y")
            k = long * rng.uniform(.88, 1.1)
            p.loft([[m @ V((x, y, z)) for x, y in ((t * .4, -w), (-t * .6, 0), (t * .4, w))] for z, w, t in ((0, .034, .030), (k * .45, .032, .022), (k, .002, .002))], "green_wood_lt", colors=lambda a, j: ("leaf", "green_wood_lt", "green_wood")[j])
    return p


def toldo():
    """Striped awning for a shop front; its bottom edge at z = 0."""
    p = Part()
    w, out, n = 2.20, .95, 10
    wall, edge = (0, .58), (-out, .20)
    for i in range(n):
        a, b, color = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n, ("canvas_red", "canvas")[i % 2]
        mid = (a + b) / 2
        dark = ("bus_red_dk", "wall_white_dk")[i % 2]
        for dz, c, up in ((0, color, 1), (-.008, dark, -1)):
            p.face([V((a, wall[0], wall[1] + dz)), V((a, edge[0], edge[1] + dz)), V((b, edge[0], edge[1] + dz)), V((b, wall[0], wall[1] + dz))][::up], c)
        lap = [(a, .20), (a, .055), (a + (b - a) * .2, .014), (mid, 0), (b - (b - a) * .2, .014), (b, .055), (b, .20)]
        p.face([V((u, -out, v)) for u, v in lap], color)
        p.face([V((u, -out + .008, v)) for u, v in reversed(lap)], dark)
    for s in (-1, 1):
        rod(p, [(s * (w / 2 - .02), -.01, .10), (s * (w / 2 - .02), -out + .02, .19)], .014, "iron", 4)
        rod(p, [(s * (w / 2 - .02), -.01, .555), (s * (w / 2 - .02), -out + .02, .185)], .014, "iron", 4)
        p.box((.05, .02, .56), (s * (w / 2 - .02), -.010, .34), "iron")
    rod(p, [(-w / 2, -out + .02, .19), (w / 2, -out + .02, .19)], .014, "iron", 4)
    p.box((w + .04, .04, .05), (0, -.020, .585), "iron")
    return p


def mesa_plastica():
    p = Part()
    s, h = .78, .72
    p.box((s, s, .030), (0, 0, h - .015), "paint", .008)
    p.box((s - .06, s - .06, .055), (0, 0, h - .055), "wall_white_dk", 0)
    flat(p, Matrix.Translation((0, 0, h)), disc(0, 0, .030, 8), "ink", .001)
    for x in (-1, 1):
        for y in (-1, 1):
            p.loft([[V((x * (s / 2 - .05 - k) + dx, y * (s / 2 - .05 - k) + dy, z)) for dx, dy in ((-t, -t), (t, -t), (t, t), (-t, t))] for z, k, t in ((0, -.03, .020), (h - .06, 0, .032))], "paint", colors=lambda i, j: "paint" if j % 2 else "wall_white")
    return p


def silla_plastica():
    """The one-piece plastic chair of every shop and every wake."""
    p = Part()
    h = .43
    for x in (-1, 1):
        for y, lean in ((-1, .03), (1, .06)):
            p.loft([[V((x * (.20 + k), y * (.19 + lean * (1 if z == 0 else 0)), z)) + V((dx, dy, 0)) for dx, dy in ((-t, -t), (t, -t), (t, t), (-t, t))] for z, k, t in ((0, .035, .014), (h - .02, 0, .024))], "paint", colors=lambda i, j: "wall_white" if j % 2 else None)
    seat = [(-.215, -.225), (.215, -.225), (.225, .02), (.200, .215), (-.200, .215), (-.225, .02)]
    p.loft([[V((x, y, h - .030)) for x, y in seat], [V((x * 1.02, y * 1.02, h - .004)) for x, y in seat], [V((x * .92, y * .92, h + .004)) for x, y in seat], [V((x * .80, y * .80, h - .010)) for x, y in seat]], "paint", colors=lambda i, j: ("wall_white_dk", "paint", "wall_white")[i])
    # Back: a bowed panel with slots, and arms that run into it.
    bow = lambda x: .245 - .30 * x * x
    tilt = lambda z: (z - h) * .20
    post = lambda x0, x1, z0, z1, c="paint": p.loft([[V((x, bow(x) + tilt(z) + t, z)) for x, t in ((x0, 0), (x1, 0), (x1, .018), (x0, .018))] for z in (z0, z1)], c)
    for a, b in ((-.200, -.165), (-.115, -.085), (-.045, -.015), (.015, .045), (.085, .115), (.165, .200)):
        post(a, b, h - .01, .76)
    for z0, z1 in ((.74, .85), (.50, .54)):
        cols = [-.205, -.10, 0, .10, .205]
        p.loft([[V((x, bow(x) + tilt(z) + t, z)) for z, t in ((z0, -.004), (z1 - (.030 if abs(x) > .2 else 0), -.004), (z1 - (.030 if abs(x) > .2 else 0), .024), (z0, .024))] for x in cols], "paint")
    for s in (-1, 1):
        path = [(s * .205, bow(.2) + tilt(.66) + .01, .66), (s * .245, .06, .655), (s * .240, -.215, .635)]
        p.sweep([(-.024, -.010), (.024, -.010), (.024, .010), (-.024, .010)], path, "paint", up=(.02, .02, 1))
        p.loft([[V((x + s * c, y + d, z)) for c, d in ((-.022 * s, -.016), (.022 * s, -.016), (.022 * s, .016), (-.022 * s, .016))] for x, y, z in ((s * .206, -.200, h - .02), (s * .240, -.196, .632))], "paint")
    return p


def sombrilla():
    """Market umbrella standing in a paint bucket full of concrete."""
    p = Part()
    p.lathe([(.155, 0), (.175, .30), (.180, .30), (.180, .33), (.160, .33), (.158, .30), (0, .30)], 10, color="paint", colors=["paint", "bus_blue", "bus_blue", "bus_blue", "kerb", "kerb"], caps=(True, False))
    rod(p, [(0, 0, .28), (0, 0, 2.52)], .020, "plank_lt", 6)
    n, r, low, high = 8, 1.20, 2.02, 2.46
    rim = [V((r * math.cos(math.tau * (i + .5) / n), r * math.sin(math.tau * (i + .5) / n), low)) for i in range(n)]
    top, mid = V((0, 0, high)), [V((c.x * .5, c.y * .5, low + (high - low) * .62)) for c in rim]
    for i in range(n):
        a, b, c, d = rim[i], rim[(i + 1) % n], mid[i], mid[(i + 1) % n]
        color, dark = (("yellow", "yellow_dk"), ("teal", "teal_dk"))[i % 2]
        p.face([a, b, d, c], color)
        p.face([c, d, top], color)
        drop = V((0, 0, -.012))
        p.face([q + drop for q in (c, d, b, a)], dark)
        p.face([q + drop for q in (top, d, c)], dark)
        hang = [a, a - UP * .13, a.lerp(b, .5) - UP * .19, b - UP * .13, b]
        p.face(hang, color)
        inward = (a + b).normalized() * V((1, 1, 0)).x * -.008
        p.face([q + V((inward.x, inward.y, 0)) for q in reversed(hang)], dark)
        if i % 2 == 0:
            rod(p, [(0, 0, 1.86), a.lerp(top, .46) - UP * .05], .007, "steel", 3)
    p.lathe([(.040, high - .01), (.022, high + .05), (0, high + .10)], 6, color="canvas_red")
    p.lathe([(.032, 1.83), (.032, 1.89)], 6, color="steel_dk")
    return p


# -- painted walls ---------------------------------------------------------------------
def throwup(p, words, unit, m, seed, layers, squash=1.0, gap=.55, weight=3.0):
    """Fat round letters shoulder to shoulder. `layers`: (weight, color, lift, du, dv)."""
    rng = random.Random(seed)
    cells = sum(G[c][0] + gap + weight for c in words) - gap
    x = -cells * unit / 2 + weight * unit / 2
    for char in words:
        advance, strokes = G[char]
        lean, size, hop = math.radians(rng.uniform(-7, 7)), rng.uniform(.96, 1.10), rng.uniform(-.5, .5)
        for wide, color, lift, du, dv in layers:
            for index, stroke in enumerate(strokes):
                for quad in kit._stroke(stroke, wide / 2):
                    spots = []
                    for q in quad:
                        u, v = (q.x - advance / 2) * size, (q.y - 3) * size * squash
                        u, v = u * math.cos(lean) - v * math.sin(lean), u * math.sin(lean) + v * math.cos(lean) + hop
                        spots.append(m @ V((x + (u + advance / 2) * unit + du, v * unit + dv, lift + index * .0004)))
                    p.face(spots, color)
        x += (advance + gap + weight) * unit


def drips(p, m, spots, color, lift):
    for u, v, long, wide in spots:
        shape(p, m, [(u - wide, v), (u + wide, v), (u + wide * .8, v - long * .9), (u, v - long), (u - wide * .8, v - long * .9)], color, lift)


def grafiti_2600():
    """The height of the city, in letters as tall as a child."""
    p = Part()
    cloud = [(-1.42, .30), (-1.30, .10), (-.95, .05), (-.60, .12), (-.25, 0), (.20, .06), (.62, 0), (1.02, .10), (1.34, .12), (1.46, .42), (1.40, .78), (1.20, 1.04), (.80, 1.10), (.42, 1.20), (.02, 1.10), (-.40, 1.21), (-.85, 1.10), (-1.24, 1.04), (-1.44, .74)]
    shape(p, WALL, cloud, "violet", .003)
    shape(p, WALL, [(u * .945, .60 + (v - .60) * .90) for u, v in cloud], "teal", .005)
    m = WALL @ Matrix.Translation((0, .59, 0))
    throwup(p, "2600", .0905, m, 6, ((3.3, "ink", .0075, .045, -.045), (3.3, "ink", .0095, 0, 0), (2.0, "neon_p", .0120, 0, 0)))
    # Light along the upper left of each letter.
    for u, v, long in ((-1.10, .92, .20), (-.40, .92, .15), (.30, .93, .20), (.98, .92, .20)):
        line(p, WALL, [(u, v), (u + long, v + .012)], .034, "paint", .0145)
    for u, v, s in ((-1.24, .24, .07), (1.24, .94, .08), (.02, .16, .05)):
        shape(p, WALL, [(u + s * k * math.cos(math.tau * i / 8), v + s * k * math.sin(math.tau * i / 8)) for i in range(8) for k in (1 if i % 2 == 0 else .32,)], "neon_y", .0165)
    drips(p, WALL, ((-.72, .28, .20, .012), (.16, .26, .24, .010), (.88, .28, .16, .012)), "ink", .0085)
    return p


def grafiti_vivos():
    """Rolled on in a hurry by whoever was still in the block."""
    p = Part()
    m = WALL
    scrawl(p, "SEGUIMOS", 1.75, .42, m @ Matrix.Translation((0, .92, .003)), "bus_red", 5, 1.7, 1.2)
    scrawl(p, "VIVOS", 1.55, .56, m @ Matrix.Translation((.02, .42, .003)), "bus_red", 9, 1.9, 1.3)
    line(p, m, [(-.86, .085), (-.20, .060), (.40, .100), (.90, .078)], .055, "bus_red", .0045)
    drips(p, m, ((-.475, .805, .25, .012), (-.045, .805, .18, .010), (.530, .805, .28, .012), (-.575, .215, .14, .012), (.285, .225, .21, .013), (.645, .225, .23, .011)), "bus_red", .0034)
    return p


def grafiti_firmas():
    """Tags on top of tags, a crown, an arrow and an eye that watches the street."""
    p = Part()
    m = WALL
    shape(p, m, [(-.92, .10), (-.30, .02), (-.18, .52), (-.80, .60)], "paint", .003)
    line(p, m, [(-.84, .18), (-.72, .50), (-.64, .20), (-.52, .52), (-.46, .22), (-.32, .44), (-.26, .16)], .040, "ink", .0055)
    line(p, m, [(-.88, .10), (-.22, .08), (-.34, .02)], .028, "ink", .0060)
    # Eye.
    shape(p, m, [(-.10, .44), (.10, .62), (.34, .67), (.58, .60), (.76, .42), (.56, .28), (.32, .22), (.10, .28)], "ink", .0050)
    shape(p, m, [(-.02, .44), (.13, .57), (.34, .61), (.55, .55), (.67, .42), (.53, .33), (.32, .28), (.13, .33)], "paint", .0070)
    shape(p, m, disc(.33, .445, .150, 12), "teal", .0090)
    shape(p, m, disc(.33, .445, .080, 9), "ink", .0110)
    shape(p, m, disc(.38, .495, .030, 6), "paint", .0130)
    for a in range(5):
        t = math.radians(52 + a * 19)
        line(p, m, [(.33 + .30 * math.cos(t) * 1.25, .42 + .26 * math.sin(t)), (.33 + .42 * math.cos(t) * 1.25, .42 + .36 * math.sin(t))], .026, "ink", .0055)
    shape(p, m, [(.335, .190), (.375, .110), (.370, .065), (.335, .040), (.300, .065), (.295, .110)], "teal", .0040)
    # Crown and arrow.
    line(p, m, [(-.74, .70), (-.80, .94), (-.66, .82), (-.56, 1.00), (-.46, .82), (-.32, .94), (-.38, .70), (-.74, .70)], .034, "neon_y", .0045)
    line(p, m, [(-.10, .84), (.20, .92), (.52, .86), (.86, .96)], .036, "neon_p", .0045)
    shape(p, m, [(.80, .87), (1.00, 1.00), (.77, 1.06)], "neon_p", .0060)
    line(p, m, [(.74, .12), (.90, .22), (.80, .32), (.98, .40)], .030, "violet", .0045)
    return p


def frailejon(p, u, v, s, seed, box, lift):
    """Plant of the high moors: a furry trunk and a star of pale leaves."""
    rng = random.Random(seed)
    put = place(u, v, s)
    shape(p, WALL, put([(-.10, 0), (.10, 0), (.125, .16), (.110, .40), (-.110, .40), (-.125, .16)]), "wood_lt", lift, box)
    for k in range(3):
        y = .06 + .11 * k
        shape(p, WALL, put([(-.135, y), (-.07, y + .05), (-.02, y), (.05, y + .05), (.135, y), (.120, y + .09), (-.120, y + .09)]), "wood", lift + .002, box)
    for i in range(13):
        a = math.radians(4 + 172 * i / 12 + rng.uniform(-3, 3))
        long, w = rng.uniform(.27, .34), .052
        tip, side = (long * math.cos(a), .38 + long * math.sin(a)), (-math.sin(a) * w, math.cos(a) * w)
        mid = (long * .55 * math.cos(a), .38 + long * .55 * math.sin(a))
        shape(p, WALL, put([(0, .36), (mid[0] - side[0], mid[1] - side[1]), tip, (mid[0] + side[0], mid[1] + side[1])]), ("lime", "leaf", "paint")[i % 3], lift + .004 + .0006 * (i % 2), box)
    for x, y in ((-.15, .74), (-.05, .84), (.06, .82), (.16, .72)):
        line(p, WALL, put([(x * .3, .42), (x, y)]), .016 * s, "lime", lift + .0062)
        shape(p, WALL, put(disc(x, y, .046, 7)), "yellow_lt", lift + .0080, box)
        shape(p, WALL, put(disc(x, y, .020, 6)), "yellow_dk", lift + .0095, box)


def mural_colibri():
    """Our own mural: a hummingbird over the hills at first light. 5 x 2.6 m."""
    p = Part()
    W, H = 5.0, 2.6
    box = (-W / 2, W / 2, 0, H)
    base = [(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)]
    shape(p, WALL, base, "violet_dk", .003)
    # Dawn in broad rings on the right, stars still out on the left.
    sun = (1.18, 1.18)
    for i, (r, color) in enumerate(((2.45, "violet"), (1.92, "flower_pink"), (1.46, "neon_o"), (1.06, "peach"), (.66, "yellow_lt"))):
        shape(p, WALL, [(sun[0] + r * math.cos(math.tau * k / 26), sun[1] + r * math.sin(math.tau * k / 26)) for k in range(26)], color, .005 + .002 * i, box)
    rng = random.Random(3)
    for u, v, s in ((-2.25, 2.35, .05), (-1.95, 1.75, .035), (-2.30, 1.35, .04), (-1.55, 2.42, .035), (-2.05, 2.08, .03)):
        shape(p, WALL, [(u + s * k * math.cos(math.tau * i / 8), v + s * k * math.sin(math.tau * i / 8)) for i in range(8) for k in (1 if i % 2 == 0 else .35,)], "neon_y", .007)
    # The hills, and the white church on the highest one.
    far = [(-2.5, .30), (-2.5, .98), (-2.05, 1.18), (-1.60, 1.02), (-1.15, 1.10), (-.60, .92), (-.05, 1.02), (.45, 1.30), (.80, 1.58), (1.02, 1.64), (1.30, 1.60), (1.62, 1.30), (1.95, 1.18), (2.5, 1.36), (2.5, .30)]
    shape(p, WALL, far, "teal_dk", .0155, box)
    q = place(1.12, 1.60)
    shape(p, WALL, q([(-.16, 0), (.16, 0), (.16, .13), (-.16, .13)]), "paint", .0175)
    shape(p, WALL, q([(-.055, .10), (.055, .10), (.055, .27), (0, .35), (-.055, .27)]), "paint", .0190)
    shape(p, WALL, q([(-.022, 0), (.022, 0), (.022, .08), (-.022, .08)]), "teal_dk", .0205)
    near = [(-2.5, .20), (-2.5, .66), (-2.0, .84), (-1.45, .66), (-.85, .80), (-.30, .62), (.30, .84), (.95, 1.04), (1.45, .84), (2.00, .92), (2.5, .74), (2.5, .20)]
    shape(p, WALL, near, "teal", .0175, box)
    for a, b in (((-2.3, .62), (-1.9, .74)), ((-.75, .68), (-.40, .56)), ((.45, .78), (.95, .92)), ((1.75, .78), (2.15, .82))):
        line(p, WALL, [a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + .04), b], .040, "lime", .0195)
    # A row of the neighbourhood's houses.
    walls = ("yellow_lt", "neon_p", "wall_blue", "paint", "neon_o", "lime", "canvas_red", "peach", "teal_dk", "yellow_lt", "neon_p")
    x = -2.46
    for i, c in enumerate(walls):
        w = (.44, .38, .50, .42, .47)[i % 5]
        h = (.24, .31, .22, .28, .25)[(i * 2) % 5]
        if x + w > 2.49:
            w = 2.49 - x
        y = .36
        shape(p, WALL, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], c, .0215, box)
        shape(p, WALL, [(x - .02, y + h - .01), (x + w + .02, y + h - .01), (x + w - .03, y + h + .09), (x + .03, y + h + .09)], "tile_a" if i % 2 else "tile_b", .0235, box)
        shape(p, WALL, [(x + w * .16, y), (x + w * .40, y), (x + w * .40, y + h * .66), (x + w * .16, y + h * .66)], ("green_wood", "wood_dk", "bus_blue_dk")[i % 3], .0235)
        shape(p, WALL, [(x + w * .58, y + h * .32), (x + w * .84, y + h * .32), (x + w * .84, y + h * .70), (x + w * .58, y + h * .70)], ("wood", "teal_dk", "violet_dk")[i % 3], .0235)
        x += w + .012
    frailejon(p, -2.02, .60, 1.12, 5, box, .0255)
    frailejon(p, 2.12, .52, 1.28, 7, box, .0255)
    frailejon(p, 1.55, .50, .72, 9, box, .0255)
    # The bird. Drawn flying up to the right, then set in the middle of the wall.
    q = place(-.62, 1.36, 1.0, 4)
    lift = .0350
    feather = lambda a, long, w, root=(0, 0): (lambda c, s: [(root[0], root[1]), (root[0] + long * .55 * c + w * s, root[1] + long * .55 * s - w * c), (root[0] + long * .93 * c + w * .55 * s, root[1] + long * .93 * s - w * .55 * c), (root[0] + long * c, root[1] + long * s), (root[0] + long * .90 * c - w * .6 * s, root[1] + long * .90 * s + w * .6 * c), (root[0] + long * .50 * c - w * s, root[1] + long * .50 * s + w * c)])(math.cos(math.radians(a)), math.sin(math.radians(a)))
    # Far wing.
    for i in range(5):
        shape(p, WALL, q(feather(88 - i * 11, 1.02 - i * .10, .070, (.10, .20))), ("violet_dk", "bus_blue_dk")[i % 2], lift + .0006 * i, box)
    # Tail with its two long streamers.
    for a, long, w, c in ((-128, .78, .060, "teal_dk"), (-108, .74, .060, "bus_blue_dk"), (-122, .66, .055, "violet"), (-114, .62, .055, "teal")):
        shape(p, WALL, q(feather(a, long, w, (-.20, -.20))), c, lift + .004, box)
    body = [(.52, .37), (.44, .48), (.32, .50), (.20, .43), (.06, .27), (-.10, .07), (-.24, -.14), (-.33, -.36), (-.20, -.36), (-.02, -.24), (.16, -.06), (.31, .10), (.44, .24)]
    shape(p, WALL, q(body), "teal", lift + .006, box)
    shape(p, WALL, q([(-.33, -.36), (-.20, -.36), (-.02, -.24), (.16, -.06), (.31, .10), (.36, .20), (.20, .12), (.02, -.02), (-.14, -.18)]), "lime", lift + .008, box)
    shape(p, WALL, q([(.52, .35), (.44, .24), (.31, .10), (.24, .04), (.24, .18), (.32, .30), (.42, .37)]), "flower_pink", lift + .010, box)
    shape(p, WALL, q([(.50, .42), (.44, .48), (.32, .50), (.20, .43), (.30, .42), (.42, .40)]), "bus_blue", lift + .010, box)
    shape(p, WALL, q([(.50, .42), (.52, .345), (1.08, .52)]), "ink", lift + .012, box)
    shape(p, WALL, q(disc(.405, .405, .040, 9)), "paint", lift + .012, box)
    shape(p, WALL, q(disc(.412, .407, .024, 7)), "ink", lift + .014, box)
    # Near wing over the back: long feathers, then the short ones that cover them.
    root = (.10, .16)
    for i in range(8):
        shape(p, WALL, q(feather(104 + i * 12.5, 1.16 - i * .075, .078, root)), ("bus_blue", "violet", "teal_dk")[i % 3], lift + .0120 + .0006 * i, box)
    for i in range(6):
        shape(p, WALL, q(feather(106 + i * 15, .60 - i * .030, .068, root)), ("lime", "teal", "neon_y")[i % 3], lift + .0180 + .0005 * i, box)
    for i in range(4):
        shape(p, WALL, q(feather(112 + i * 19, .30, .058, root)), ("flower_pink", "neon_o")[i % 2], lift + .0220 + .0005 * i, box)
    # The flower it has come for.
    f = place(.62, 1.98, 1.0)
    line(p, WALL, [(1.02, 2.60), (.92, 2.34), (.72, 2.06)], .040, "leaf_dk", lift)
    for a, s in ((35, 1), (200, .8), (-15, .8)):
        shape(p, WALL, place(.90, 2.30, s, a)([(0, 0), (.12, -.07), (.30, 0), (.12, .07)]), "leaf", lift + .002, box)
    for i in range(6):
        a = 360 * i / 6 + 10
        shape(p, WALL, f([(0, 0), *[(r * math.cos(math.radians(a + d)), r * math.sin(math.radians(a + d))) for r, d in ((.15, -24), (.24, -14), (.265, 0), (.24, 14), (.15, 24))]]), ("canvas_red", "neon_o")[i % 2], lift + .004 + .0006 * (i % 2), box)
    shape(p, WALL, f(disc(0, 0, .070, 8)), "neon_y", lift + .0070, box)
    # Words of the neighbours along the foot of the wall.
    shape(p, WALL, [(-W / 2, 0), (W / 2, 0), (W / 2, .36), (-W / 2, .36)], "violet_dk", .0255)
    text(p, "AQUÍ NOS CUIDAMOS", .215, WALL @ Matrix.Translation((0, .155, 0)), "paint", 1.6, 1.5, lift=.0275)
    for v in p.bm.verts:                    # paint, not relief: the layers only keep apart
        v.co.y *= .6
    return p


# -- sweets cart ----------------------------------------------------------------------------
SWEETS = ("canvas_red", "neon_g", "yellow_lt", "flower_pink", "wall_blue", "neon_o", "paint", "violet")


def wheel(p, spot, r, wide):
    p.lathe([(r * .30, -wide * .62), (r * .60, -wide * .45), (r, -wide * .36), (r, wide * .36), (r * .60, wide * .45), (r * .30, wide * .62)], 8, spot, "rubber", axis="X", colors=["bus_grey", "rubber", "plastic", "rubber", "bus_grey"])


def pushchair(p):
    """What is left of the pushchair that carries everything."""
    for s in (-1, 1):
        rod(p, [(s * .25, -.36, .10), (s * .25, -.08, .54), (s * .25, .30, .93), (s * .25, .50, 1.04)], .013, "steel", 5)
        rod(p, [(s * .25, .34, .12), (s * .25, -.10, .58), (s * .25, -.42, .60)], .013, "steel", 5)
        rod(p, [(s * .25, .24, .86), (s * .25, .06, .87), (s * .25, .0, .62)], .011, "steel_dk", 4)
        wheel(p, (s * .275, -.36, .095), .095, .045)
        wheel(p, (s * .275, .34, .115), .115, .045)
    for y, z in ((-.36, .095), (.34, .115), (-.02, .58), (.24, .86)):
        rod(p, [(-.25, y, z), (.25, y, z)], .010, "steel_dk", 4)
    rod(p, [(-.25, .50, 1.04), (.25, .50, 1.04)], .020, "ink", 6)
    p.loft([[V((x, y + t, z + t * .5)) for x, t in ((-.235, 0), (.235, 0), (.235, .008), (-.235, .008))] for y, z in ((.20, .80), (.10, .42), (-.02, .33), (-.24, .40))], "wool_blue", colors=lambda i, j: "wall_blue" if i == 1 else None)


def candy(p, x, y, z, r, color, spin=0.0):
    p.lathe([(0, 0), (r, r * .75), (0, r * 1.5)], 4, (x, y, z), color, phase=spin, caps=(False, False))


def tray(p, full=1.0, seed=2):
    """Wooden box with six compartments; origin under its middle."""
    rng = random.Random(seed)
    w, d, h, t = .64, .42, .085, .014
    p.box((w, d, t), (0, 0, t / 2), "plank_dk")
    for s in (-1, 1):
        p.box((w, t, h), (0, s * (d - t) / 2, h / 2), "plank")
        p.box((t, d - 2 * t, h), (s * (w - t) / 2, 0, h / 2), "plank_lt")
        p.box((.010, d - 2 * t, h * .72), (s * w / 6, 0, t + h * .36), "plank_dk")
    p.box((w - 2 * t, .010, h * .72), (0, 0, t + h * .36), "plank_dk")
    for i in range(3):
        for j in range(2):
            pair = SWEETS[(i * 2 + j * 3) % 8], SWEETS[(i * 2 + j * 3 + 1) % 8]
            for k in range(5):
                if rng.random() < full:
                    candy(p, (i - 1) * w / 3 + (k % 3 - 1) * .060 + rng.uniform(-.008, .008), (j - .5) * d * .46 + (k // 3 - .5) * .085 + rng.uniform(-.008, .008), t + rng.uniform(0, .016), rng.uniform(.026, .034), pair[k % 2], rng.random())


def packet(p, m, w, d, h, color, band):
    """Small box of sweets or biscuits, standing on the origin of `m`."""
    q = Part()
    q.box((w, d, h), (0, 0, h / 2), color)
    flat(q, front(-d / 2, h * .56), rect(0, 0, w * .80, h * .38), band, .0015)
    p.add(q, m)


def stand(p, packets=True, seed=5):
    """Three wooden steps with packets, rising towards +Y; origin under its front edge."""
    rng = random.Random(seed)
    w = .64
    for s in (-1, 1):
        p.prism([(0, 0), (.33, 0), (.33, .30), (.24, .30), (0, .075)], .014, frame((s * (w / 2 - .007) - .007, 0, 0), (0, 1, 0), UP), "plank_dk")
    for i in range(3):
        y, z = .055 + .105 * i, .035 + .085 * i
        p.box((w - .028, .105, .014), (0, y, z), "plank")
        p.box((w - .028, .012, .085), (0, y + .052, z + .042), "plank_lt")
        if packets:
            x = -w / 2 + .030
            while x < w / 2 - .085:
                wide = rng.choice((.062, .074, .086))
                c = rng.choice(SWEETS)
                packet(p, at(x + wide / 2, y - .004, z + .007, rng.uniform(-4, 4)), wide, .060, rng.uniform(.095, .125), c, "ink" if c == "paint" else rng.choice(("paint", "yellow_lt")) if c != "yellow_lt" else "bus_red")
                x += wide + .010


def basket(p):
    """White plastic crate for the flasks."""
    w, d, h, t = .54, .34, .20, .012
    box = lambda k, z: [(-w / 2 + k, -d / 2 + k, z), (w / 2 - k, -d / 2 + k, z), (w / 2 - k, d / 2 - k, z), (-w / 2 + k, d / 2 - k, z)]
    p.loft([box(.012, 0), box(0, h), box(t, h), box(t + .01, .014)], "paint", colors=lambda i, j: "wall_white_dk" if i == 2 else None)
    for s in (-1, 1):
        for m, long, n in ((frame((0, s * d / 2, 0), (-s, 0, 0), UP), w, 6), (frame((s * w / 2, 0, 0), (0, s, 0), UP), d, 4)):
            for i in range(n):
                for v in (.050, .115):
                    flat(p, m, rect(-long / 2 + long * (i + .5) / n, v, long / n * .60, .042), "steel", .003 - .010 * (1 - v / h))


def flask(p, m, color, dark):
    """Thermos of black coffee, with its cup for a lid."""
    q = Part()
    q.lathe([(.055, 0), (.062, .012), (.062, .235), (.046, .270), (.046, .280), (.052, .282), (.048, .345), (.040, .352)], 9, color=color, colors=[dark, color, color, "bus_grey", "ink", "paint", "paint"])
    q.sweep([(-.009, -.006), (.009, -.006), (.009, .006), (-.009, .006)], [(.058, 0, .215), (.108, 0, .205), (.108, 0, .085), (.058, 0, .070)], dark, up=(0, 1, 0))
    p.add(q, m)


def price(p, m):
    """Neon board of the cart, in (u, v, n) round its own middle."""
    q = Part()
    w, h = .48, .37
    q.box((w, h, .008), (0, 0, .004), "neon_o")
    scrawl(q, "MINUTOS", w * .88, .110, Matrix.Translation((0, .105, .0085)), "ink", 3, 2.0, 1.3)
    scrawl(q, "$200", w * .82, .185, Matrix.Translation((0, -.055, .0085)), "ink", 9, 1.8, 1.3)
    flat(q, turn(180, "Y"), rect(0, 0, w * .9, h * .9), "card", .0005)
    p.add(q, m)


def carrito_dulces():
    p = Part()
    pushchair(p)
    q = Part()
    tray(q)
    p.add(q, at(0, -.285, .625, 0, 14))
    q = Part()
    stand(q)
    p.add(q, at(0, -.085, .665))
    q = Part()
    basket(q)
    flask(q, at(-.165, .02, .016, 200), "wall_blue", "blue_wood_dk")
    flask(q, at(-.020, .05, .016, 100), "canvas_red", "bus_red_dk")
    q.lathe([(.034, .016), (.041, .200), (.043, .212)], 8, (.120, .060, 0), "paint", colors=["paint", "wall_white_dk"])
    q.lathe([(.034, .016), (.041, .150), (.043, .162)], 8, (.205, .040, 0), "paint", colors=["paint", "wall_white_dk"])
    q.box((.13, .10, .13), (.160, -.070, .080), "yellow_lt", .010)
    p.add(q, at(0, .420, .935))
    for s in (-1, 1):
        p.box((.022, .34, .022), (s * .22, .420, .925), "plank_dk")
        p.box((.022, .022, .36), (s * .22, .300, .755), "plank_dk")
    price(p, frame((0, -.505, .455), (1, 0, 0), (0, .10, 1)))
    # Lollipops stuck in a block of foam on the left of the tray.
    p.box((.075, .30, .055), (-.365, -.270, .700), "green_wood_lt", .006, turn=turn(14, "X").to_3x3())
    p.box((.06, .03, .06), (-.335, -.20, .655), "plank_dk")
    for i in range(7):
        x, y = -.382 + .034 * (i % 2), -.390 + .034 * i
        z = .727 + (y + .27) * .25
        rod(p, [(x, y, z - .02), (x + (.012 if i % 2 else -.012), y, z + .075)], .0028, "paint", 3)
        p.lathe([(0, -.019), (.019, -.002), (.013, .015), (0, .020)], 5, (x + (.012 if i % 2 else -.012), y, z + .090), SWEETS[i], caps=(False, False))
    # Packets of plantain chips clipped to a string on the right.
    rod(p, [(.352, -.02, 1.000), (.352, -.02, .52)], .004, "ink", 3)
    for i in range(4):
        z = .985 - .122 * i
        p.loft([[V((.362 + a, -.02 + b, z - c)) for a, b in ((-t, -.045), (t, -.045), (t, .045), (-t, .045))] for c, t in ((0, .003), (.050, .020), (.112, .004))], ("yellow", "canvas_red", "neon_g", "wall_blue")[i], colors=lambda a, j: "paint" if j == 1 and a == 0 else None)
    return p


def carrito_dulces_volcado():
    """The same cart after everybody ran: on its side, its goods across the pavement."""
    p = Part()
    rng = random.Random(17)
    q = Part()
    pushchair(q)
    r = Part()
    stand(r, packets=False)
    q.add(r, at(0, -.085, .665))
    p.add(q, at(-.10, .26, .298, -14) @ turn(90, "Y"))
    q = Part()
    tray(q, .35, 8)
    p.add(q, at(.52, -.40, .115, 24, -38))
    q = Part()
    basket(q)
    p.add(q, at(-.42, .02, .175, 34) @ turn(97, "X"))
    flask(p, at(-.36, -.42, .062, 62) @ turn(90, "Y"), "wall_blue", "blue_wood_dk")
    flask(p, at(.10, -.56, .062, -28) @ turn(90, "Y"), "canvas_red", "bus_red_dk")
    price(p, at(-.02, -.28, .012, 16, 3, -4))
    # Coffee that nobody drank.
    flat(p, at(.47, -.80, 0, -28), [(x * 1.7, y) for x, y in blob(rng, .10, 9, .2)], "wood_dk", .003)
    for i in range(11):
        c = rng.choice(SWEETS)
        a, d = rng.uniform(math.pi * .95, math.pi * 2.05), rng.uniform(.30, .72)
        m = at(.12 + d * math.cos(a), -.22 + d * .72 * math.sin(a), .031, rng.uniform(0, 360), 90)
        packet(p, m, rng.choice((.062, .074, .086)), .060, .110, c, "ink" if c == "paint" else "paint")
    for i in range(34):
        a, d = rng.uniform(math.pi * .85, math.pi * 2.15), rng.uniform(.15, .85)
        candy(p, .14 + d * math.cos(a), -.26 + d * .78 * math.sin(a), 0, rng.uniform(.024, .032), rng.choice(SWEETS), rng.random())
    for i in range(3):
        m = at((-.52, -.60, .30)[i], (-.30, -.18, -.74)[i], .038, (20, 130, 75)[i]) @ turn(90, "Y")
        q = Part()
        q.lathe([(.030, 0), (.040, .088), (.034, .088), (.026, .010)], 8, color="paint", colors=["paint", "wall_white", "wall_white_dk"])
        p.add(q, m)
    return p


# -- bus stop ---------------------------------------------------------------------------------
def paradero():
    """Blue sign of the city's buses on its own pole, printed on both sides."""
    p = Part()
    w, low, high = .64, 1.32, 3.06
    p.lathe([(.045, .02), (.045, high + .06), (.030, high + .085)], 8, color="steel", colors=["steel", "steel_dk"])
    p.box((.26, .26, .022), (0, 0, .011), "steel_dk")
    for x in (-1, 1):
        for y in (-1, 1):
            p.lathe([(.018, .02), (.014, .045)], 6, (x * .095, y * .095, 0), "chrome_dk")
    p.box((w, .10, high - low), (0, 0, (low + high) / 2), "bus_grey", .010)
    for s in (-1, 1):
        m = frame((0, s * .05, 0), (-s, 0, 0), UP)
        flat(p, m, rect(0, high - .125, w - .03, .210), "yellow", .002)
        text(p, "ZPL 12", .112, m @ Matrix.Translation((0, high - .125, 0)), "ink", 1.5, 1.6, lift=.004)
        flat(p, m, rect(0, high - .580, w - .03, .670), "bus_blue", .002)
        text(p, "PARADERO", .062, m @ Matrix.Translation((0, high - .310, 0)), "paint", 1.4, 1.6, lift=.004)
        # Pictogram: a bus from the side.
        q = m @ Matrix.Translation((0, high - .535, 0))
        flat(p, q, [(-.215, -.135), (.215, -.135), (.230, -.120), (.230, .120), (.215, .135), (-.215, .135), (-.230, .120), (-.230, -.120)], "paint", .004)
        flat(p, q, [(-.180, -.075), (.180, -.075), (.180, .060), (.168, .085), (-.168, .085), (-.180, .072)], "ink", .006)
        for i in range(4):
            flat(p, q, rect(-.130 + .076 * i, .030, .058, .056), "paint", .008)
        flat(p, q, [(.140, .000), (.172, .000), (.172, .058), (.140, .058)], "paint", .008)
        flat(p, q, rect(0, -.030, .330, .010), "paint", .008)
        for x in (-.105, .105):
            flat(p, q, disc(x, -.078, .034, 10), "ink", .009)
            flat(p, q, disc(x, -.078, .015, 8), "paint", .011)
        text(p, "LA CANDELARIA", .046, m @ Matrix.Translation((0, high - .755, 0)), "paint", 1.4, 1.5, lift=.004)
        text(p, "CALLE 12 CON CARRERA 4", .029, m @ Matrix.Translation((0, high - .840, 0)), "paint", 1.2, 1.4, lift=.004)
        flat(p, m, rect(0, high - 1.140, w - .05, .390), "paint", .002)
        for i, (code, goal, c) in enumerate((("Z10", "CENTRO", "canvas_red"), ("Z21", "LAS AGUAS", "cart_green"), ("Z34", "PALOQUEMAO", "neon_o"), ("Z08", "LA 26", "violet"))):
            v = high - 1.000 - .093 * i
            flat(p, m, rect(-.222, v, .110, .072), c, .004)
            text(p, code, .040, m @ Matrix.Translation((-.222, v, 0)), "paint", 1.4, 1.5, lift=.006)
            long = (sum(G[k][0] + 2.8 for k in goal) - 2.8) * .036 / 7.3
            text(p, goal, .036, m @ Matrix.Translation((-.148 + long / 2, v, 0)), "ink", 1.3, 1.5, lift=.004)
    # Somebody has signed the empty panel, and somebody else is looking for a cat.
    m = frame((0, -.05, 0), (1, 0, 0), UP)
    line(p, m, [(-.24, 1.38), (-.19, 1.52), (-.14, 1.39), (-.09, 1.54), (-.05, 1.40), (.02, 1.50)], .016, "violet", .003)
    flat(p, m, [(.10, 1.35), (.27, 1.36), (.265, 1.62), (.095, 1.61)], "neon_y", .003)
    text(p, "GATO", .040, m @ Matrix.Translation((.182, 1.575, 0)), "ink", 1.7, 1.4, lift=.005)
    flat(p, m, [(.135, 1.40), (.230, 1.40), (.232, 1.470), (.225, 1.530), (.205, 1.500), (.160, 1.500), (.140, 1.530), (.132, 1.470)], "plastic", .005)
    for u in (.165, .200):
        flat(p, m, disc(u, 1.465, .009, 6), "neon_g", .007)
    return p


# -- files ------------------------------------------------------------------------------------
POSTS = ("poste_luz", "poste_torcido", "cables_rectos", "cables_a_torcido")
WALLS = ("aviso_minutos", "aviso_arriendo", "aviso_tamales", "aviso_hielo", "aviso_pan", "aviso_hijo", "toldo", "grafiti_2600", "grafiti_vivos", "grafiti_firmas", "mural_colibri")
# Rows of callejero.glb: depth, gap between pieces, names.
ROWS = (
    (0, .30, ("aviso_minutos", "aviso_arriendo", "aviso_tamales", "aviso_hielo", "aviso_pan", "aviso_hijo", "toldo")),
    (3, .40, ("grafiti_2600", "grafiti_vivos", "grafiti_firmas", "mural_colibri")),
    (-2.2, .60, ("telefono_publico", "bolardo", "bolardo_torcido", "caneca", "matera_llanta_alta", "matera_llanta_baja", "mesa_plastica", "silla_plastica", "sombrilla", "concertina")),
    (6, 2.0, ("poste_luz", "poste_torcido")),
)
MAKE = {
    "bolardo_torcido": lambda: bolardo(13.0),
    "cables_rectos": lambda: cables(Matrix()),
    "cables_a_torcido": lambda: cables(turn(LEAN, "Y")),
}
MOVING = {"telefono_publico": ("telefono_auricular", CORD, {}), "caneca": ("caneca_balde", V((0, 0, HINGE)), {"open": 115.0, "axis": "x"})}
FILES = {"carrito_dulces": ("carrito_dulces", "carrito_dulces_volcado"), "paradero": ("paradero",), "callejero": tuple(n for _, _, names in ROWS for n in names) + ("cables_rectos", "cables_a_torcido")}
FIXED = POSTS + WALLS + ("paradero", "bolardo", "bolardo_torcido", "caneca", "sombrilla", "poste_luz")


def make(name):
    """One finished node, with its moving part."""
    part = MAKE.get(name, globals().get(name))()
    shift = V() if name in FIXED else settle(part)
    obj = part.finish(name)
    found = [obj]
    if name in MOVING:
        child, spot, extras = MOVING[name]
        sub = globals()[child]().finish(child, obj)
        sub.location = spot + shift
        for key, value in extras.items():
            sub[key] = value
        found.append(sub)
    if name.startswith("cables"):
        obj["span"] = 12.0
    return found


def build(title):
    objects = []
    if title == "callejero":
        for depth, gap, names in ROWS:
            made = [make(n) for n in names]
            width = sum(m[0].dimensions.x for m in made) + gap * (len(made) - 1)
            x = -width / 2
            for m in made:
                low = min(c[0] for c in m[0].bound_box)
                m[0].location = (x - low, depth, 0)
                x += m[0].dimensions.x + gap
                objects += m
        for name, start in (("cables_rectos", "poste_luz"), ("cables_a_torcido", "poste_torcido")):
            m = make(name)
            m[0].location = bpy.data.objects[start].location
            objects += m
    else:
        for i, name in enumerate(FILES[title]):
            m = make(name)
            m[0].location = (i * 1.9, 0, 0)
            objects += m
    return objects


def save(title, objects):
    kit.save_blend(title)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    path = os.path.join(kit.MODELS, f"{title}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_extras=True)
    print("EXPORT", path, os.path.getsize(path))


# -- pictures -----------------------------------------------------------------------------------
def imported(titles=FILES):
    for title in titles:
        bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, f"{title}.glb"))
    bpy.context.view_layer.update()


def look(folder, mode, wanted):
    imported([t for t, names in FILES.items() if set(names) & set(wanted)])
    kit.stage(sun_turn=(52, 0, 34))
    bpy.data.objects["sun"].data.energy = 4.0
    items = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "stage_ground"]
    for name in wanted:
        o = bpy.data.objects[name]
        family = [o, *o.children]
        for other in items:
            other.hide_render = other not in family
        corners = [k.matrix_world @ V(c) for k in family for c in k.bound_box]
        low, high = V(map(min, zip(*corners))), V(map(max, zip(*corners)))
        size, middle = max(high - low), (low + high) / 2
        if mode == "open":
            for k in o.children:
                k.rotation_mode, k.rotation_euler = "XYZ", (math.radians(k.get("open", 0)), 0, 0)
        path = os.path.join(folder, f"{mode}_{name}.png")
        if mode == "icon":
            kit.shoot(path, middle + V((-.60, -1.25, .55)).normalized() * size * 2.1, middle, 50, (128, 128), 32)
        elif mode == "far":
            kit.shoot(path, (middle.x - .4, low.y - 1.5, 1.65), middle, 24, (620, 520), 32)
        else:
            way = {"open": V((-.9, -1.1, .4)), "close": V((-.60, -1.25, .55)), "front": V((0, -1, .12)), "side": V((1.2, -.45, .4)), "back": V((.6, 1.2, .5)), "top": V((-.2, -.75, 1.1))}[mode]
            kit.shoot(path, middle + way.normalized() * size * 1.75, middle, 45, (620, 520), 32)
        print("LOOK", path)


def preview():
    """A stretch of street made only for the picture."""
    imported()
    kit.stage(sun_turn=(46, 0, 30), ground="5B5A60")
    bpy.data.objects["sun"].data.energy = 4.1
    see = lambda name: bpy.data.objects[name]
    walk = Part()
    walk.box((21, 2.6, .15), (0, -1.3, .075), "slab_c")
    walk.box((21, .24, .17), (0, -2.60, .085), "kerb_dk")
    for i in range(27):
        walk.box((.012, 2.5, .004), (-10.4 + .8 * i, -1.25, .151), "slab_b")
    walk.box((21, .30, 3.35), (0, .15, 1.675), "wall_white")
    walk.box((21, .34, .10), (0, .15, 3.38), "tile_b")
    walk.box((7.85, .02, 3.33), (-6.58, -.01, 1.665), "tile_a")
    walk.finish("stage_wall")
    here = {
        "mural_colibri": (0, -.004, .36), "grafiti_2600": (-7.10, -.022, .80), "grafiti_firmas": (-4.15, -.022, .55), "toldo": (4.40, -.004, 2.42), "grafiti_vivos": (7.30, -.004, .72),
        "aviso_minutos": (3.62, -.004, 1.56), "aviso_arriendo": (4.52, -.004, 1.62), "aviso_tamales": (5.38, -.004, 1.50), "aviso_hielo": (3.72, -.004, .98), "aviso_pan": (5.30, -.004, .98), "aviso_hijo": (4.50, -.004, .84),
        "telefono_publico": (-2.82, -.45, .15), "poste_luz": (7.20, -2.20, .15), "poste_torcido": (-4.80, -2.20, .15), "cables_a_torcido": (7.20, -2.20, .15), "bolardo": (-3.35, -2.32, .15), "bolardo_torcido": (-2.45, -2.32, .15),
        "caneca": (-8.05, -1.90, .15), "paradero": (2.52, -2.10, .15), "matera_llanta_alta": (3.05, -.50, .15), "matera_llanta_baja": (-6.40, -.50, .15), "mesa_plastica": (5.35, -1.45, .15), "silla_plastica": (4.52, -1.60, .15),
        "sombrilla": (6.42, -.95, .15), "concertina": (-6.4, .15, 3.43), "carrito_dulces": (1.75, -3.85, 0), "carrito_dulces_volcado": (-1.25, -3.85, 0),
    }
    turns = {"poste_luz": 90, "poste_torcido": 90, "cables_a_torcido": 90, "carrito_dulces": -24, "silla_plastica": 62, "carrito_dulces_volcado": 10, "paradero": -8, "caneca": 12}
    for o in list(bpy.data.objects):
        if o.type != "MESH" or o.parent or o.name.startswith("stage"):
            continue
        if o.name not in here:
            o.hide_render = True
            for c in o.children:
                c.hide_render = True
            continue
        o.location = here[o.name]
        o.rotation_mode, o.rotation_euler = "XYZ", (0, 0, math.radians(turns.get(o.name, 0)))
    kit.shoot(os.path.join(kit.PREVIEWS, "callejero.png"), (-.3, -17.6, 3.5), (-.1, 0, 3.42), 34, (1920, 1080), 192)


if __name__ == "__main__":
    kit.reset()
    lucia.mix(TONES)
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2], wanted[3:])
    elif wanted[:1] == ["preview"]:
        lucia.colours()
        preview()
    else:
        for title in wanted or FILES:
            kit.reset()
            lucia.colours()
            objects = build(title)
            print("STATS", title, kit.stats(objects))
            for obj in objects:
                tris, size, low = kit.stats([obj])
                print("STATS %-24s %5d  %s  %s %s" % (obj.name, tris, size, low, dict((k, obj[k]) for k in ("open", "axis", "span") if k in obj)))
            save(title, objects)
