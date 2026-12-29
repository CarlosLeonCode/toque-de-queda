"""Loot for the first chapters: what a flat, a corner shop and a drugstore still hold.

One object per item, origin at the centre of its base, real size with slightly
thick shapes, labels turned to -Y. In the file they stand in rows; the game only
needs each object's mesh. The build prints the offset, from the machete's origin to
that of `machete_funda`, at which the blade is put away.

Run: Blender --background --factory-startup --python objetos.py [-- look DIR ITEM... | -- preview]
"""
import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector

import kit
from kit import GLASS, Part, frame, text

V = Vector
UP = V((0, 0, 1))

# Letters the kit does not have, on its 4 x 6 cell.
C = .9
GLYPHS = {
    "F": (3.6, [[(3.6, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]]),
    "G": (4, [[(4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, C), (C, 0), (4 - C, 0), (4, C), (4, 2.8), (2.2, 2.8)]]),
    "H": (4, [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]]),
    "+": (3.6, [[(0, 3), (3.6, 3)], [(1.8, 1.2), (1.8, 4.8)]]),
    "Y": (4, [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]]),
    "É": (3.6, kit.GLYPHS["E"][1] + [[(1.3, 7.3), (2.3, 8.3)]]),
    "Í": (0, kit.GLYPHS["I"][1] + [[(-.5, 7.3), (.5, 8.3)]]),
    "Ú": (4, kit.GLYPHS["U"][1] + [[(1.5, 7.3), (2.5, 8.3)]]),
}


# -- helpers ------------------------------------------------------------------
def turn(degrees, axis="Z"):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def rod(p, path, r, color, sides=6, closed=False):
    path = [V(q) for q in path]
    runs = [(b - a).normalized() for a, b in zip(path, path[1:])]
    up = max((V((0, 0, 1)), V((0, 1, 0)), V((1, 0, 0))), key=lambda axis: min(d.cross(axis).length for d in runs))
    return p.sweep([(r * math.cos(math.tau * (i + .5) / sides), r * math.sin(math.tau * (i + .5) / sides)) for i in range(sides)], path, color, up=up, closed=closed)


def flat(p, place, points, color, lift=.0008):
    return p.face([place @ V((u, v, lift)) for u, v in points], color)


def rect(u, v, w, h):
    return [(u - w / 2, v - h / 2), (u + w / 2, v - h / 2), (u + w / 2, v + h / 2), (u - w / 2, v + h / 2)]


def disc(u, v, r, n=10):
    return [(u + r * math.cos(math.tau * (i + .5) / n), v + r * math.sin(math.tau * (i + .5) / n)) for i in range(n)]


def front(y, z=0.0, x=0.0):
    """Label plane on a face that looks towards -Y."""
    return frame((x, y, z), (1, 0, 0), UP)


def cross(p, place, u, v, size, color, lift=.0010):
    """Plain pharmacy cross in one piece."""
    a, b = size / 2, size / 6
    flat(p, place, [(u - b, v - a), (u + b, v - a), (u + b, v - b), (u + a, v - b), (u + a, v + b), (u + b, v + b), (u + b, v + a), (u - b, v + a), (u - b, v + b), (u - a, v + b), (u - a, v - b), (u - b, v - b)], color, lift)


def wrap(p, r, z0, z1, a0, a1, sides, color, lift=.0012):
    """Label round a lathe, between two faces counted from the front one. `r` is the
    distance to the middle of a face; a face looks forward when 4 divides `sides`."""
    half = math.pi / sides
    k = (r + lift) / math.cos(half)
    for i in range(a0, a1):
        a = -math.pi / 2 + (i * 2) * half
        lo, hi = a - half, a + half
        p.face([V((k * math.cos(lo), k * math.sin(lo), z0)), V((k * math.cos(hi), k * math.sin(hi), z0)), V((k * math.cos(hi), k * math.sin(hi), z1)), V((k * math.cos(lo), k * math.sin(lo), z1))], color)


def round_text(p, words, height, r, z, color, weight=1.5, gap=1.5, lift=.0016, turned=0.0):
    """Lettering bent round a can; `turned` moves it round to the right, in degrees."""
    faces = text(p, words, height, Matrix(), color, weight, gap, lift=lift)
    for v in {v for f in faces for v in f.verts}:
        a = -math.pi / 2 + v.co.x / r + math.radians(turned)
        v.co = V(((r + v.co.z) * math.cos(a), (r + v.co.z) * math.sin(a), z + v.co.y))
    return faces


def pouch(p, w, d, h, color, seal=.030, waist=.90, back=None):
    """Filled plastic bag: flat foot, full belly and a crimped seal on top."""
    ring = lambda z, kx, ky: [(x * w / 2 * kx, y * d / 2 * ky, z) for x, y in ((-1, -.55), (-.62, -1), (.62, -1), (1, -.55), (1, .55), (.62, 1), (-.62, 1), (-1, .55))]
    p.loft([ring(0, .90, .84), ring(h * .10, 1, 1), ring(h * .62, 1.0, 1.0), ring(h - seal * 1.7, waist, .62), ring(h - seal, waist, .10)], color)
    p.box((w * waist, .007, seal), (0, 0, h - seal / 2), back or color, 0)


# -- food ---------------------------------------------------------------------
def arroz():
    """Kilo of rice in a clear bag with a printed band."""
    p = Part()
    pouch(p, .165, .085, .245, "plate", back="canvas_red")
    m = front(-.0432, .098)
    flat(p, m, rect(0, .012, .104, .108), "canvas_red", .0006)
    text(p, "DAYANA", .0170, m @ Matrix.Translation((0, .046, 0)), "canvas", 1.8, 1.5, lift=.0022)
    # A heaped plate with a few grains still falling.
    flat(p, m, [(-.030, -.004), (.030, -.004), (.024, .012), (.010, .021), (-.008, .022), (-.023, .013)], "canvas", .0012)
    flat(p, m, [(-.024, -.014), (.024, -.014), (.040, -.004), (-.040, -.004)], "yellow_lt", .0016)
    for u, v, a in ((-.036, .020, 35), (.034, .022, -30), (.022, .029, 20), (-.020, .029, -15)):
        flat(p, m @ Matrix.Translation((u, v, 0)) @ turn(a), [(-.0016, -.0038), (.0016, -.0038), (.0022, 0), (0, .0048), (-.0022, 0)], "canvas", .0014)
    flat(p, m, rect(0, -.0285, .062, .018), "canvas", .0014)
    text(p, "ARROZ", .0112, m @ Matrix.Translation((0, -.0285, 0)), "canvas_red", 1.7, 1.7, lift=.0022)
    flat(p, frame((0, .0432, .11), (-1, 0, 0), UP), rect(0, 0, .104, .108), "canvas_red", .0006)
    return p


def panela():
    """Block of cane sugar in a dry leaf wrapper tied with twine; one corner open."""
    p = Part()
    p.box((.150, .110, .058), (0, 0, .031), "arepa_dk", .012, taper=(.92, .90))
    p.box((.104, .118, .062), (-.026, 0, .031), "plank_lt", .012, taper=(.93, .91))
    for x in (-.060, .006):
        p.box((.008, .122, .066), (x, 0, .032), "wood", .003, taper=(.93, .91))
    p.box((.112, .008, .006), (-.026, 0, .064), "wood", 0)
    for s in (-1, 1):
        p.loft([[(-.028, -.004, .064), (-.024, .004, .064), (-.026, 0, .070)], [(-.026 + s * .034, -.020, .070), (-.026 + s * .040, .010, .070), (-.026 + s * .036, -.004, .080)]], "wood")
    flat(p, frame((.050, 0, .0602), (1, 0, 0), (0, 1, 0)), [(-.010, -.030), (.014, -.026), (.010, -.004), (-.008, .004)], "gas_dk", .0006)
    return p


def tin(p, r, h, sides, body):
    """Can with rolled rims and a ribbed wall."""
    p.lathe([(r * .94, 0), (r, .003), (r, .008), (r * .965, .011), (r * .965, h - .011), (r, h - .008), (r, h - .003), (r * .93, h - .001)], sides, (0, 0, 0), body, colors=["steel_dk", "steel", "steel_dk", body, "steel_dk", "steel", "steel"], caps=(True, False))
    p.lathe([(r * .93, h - .001), (r * .90, h - .005), (0, h - .0045)], sides, (0, 0, 0), "steel_dk", colors=["steel", "steel_dk"], caps=(False, False))
    p.box((.012, r * .72, .003), (0, -r * .22, h - .002), "steel", 0)
    p.lathe([(r * .24, h - .003), (r * .24, h)], 6, (0, -r * .55, 0), "chrome")


def atun():
    p = Part()
    r, h = .046, .042
    n = 12
    tin(p, r, h, n, "wall_blue")
    k = r * .965 * math.cos(math.pi / n)
    wrap(p, k, .0115, .0140, -6, 6, n, "yellow_lt")
    round_text(p, "CAMPOS", .0115, r * .965, .0207, "canvas", 1.9, 1.5, .0008)
    round_text(p, "DON", .0066, r * .965, .0315, "yellow_lt", 1.8, 1.6, .0008)
    # The gentleman himself on both sides, in his hat.
    for s in (-1, 1):
        m = turn(60 * s) @ front(-k, .0225)
        fish = [(-.012, 0), (-.006, .0052), (.003, .0050), (.007, .0014), (.012, .0052), (.0105, 0), (.012, -.0052), (.007, -.0014), (.003, -.0050), (-.006, -.0052)]
        flat(p, m, fish, "canvas", .0006)
        flat(p, m, rect(-.0065, .0012, .0022, .0022), "ink", .0011)
        flat(p, m, [(-.0115, .0046), (.0015, .0056), (.0014, .0070), (-.0116, .0060)], "yellow_lt", .0011)
        flat(p, m, [(-.0080, .0062), (-.0025, .0066), (-.0034, .0104), (-.0074, .0101)], "yellow_lt", .0011)
    return p


def frijoles():
    p = Part()
    r, h, n = .042, .118, 12
    tin(p, r, h, n, "zocalo_red")
    k = r * .965 * math.cos(math.pi / n)
    wrap(p, k, .012, .030, -6, 6, n, "cart_green")
    wrap(p, k, .068, .104, -6, 6, n, "canvas", .0010)
    round_text(p, "MENÚ", .0185, r * .965, .0835, "zocalo_red", 2.0, 1.5, .0020)
    round_text(p, "FRÍJOLES", .0088, r * .965, .0205, "canvas", 1.6, 1.5, .0020)
    for u, v, a in ((-.014, -.002, 25), (.001, .005, -30), (.016, -.001, 60), (-.001, -.007, -12)):
        m = front(-k - .0008, .0505) @ Matrix.Translation((u, v, 0)) @ turn(a)
        flat(p, m, [(-.0065, -.001), (-.003, -.0042), (.003, -.0042), (.0065, -.001), (.0050, .0034), (0, .0018), (-.0050, .0034)], "arepa", .0004)
    return p


def agua():
    """Litre and a half of water."""
    p = Part()
    r, n = .044, 12
    p.lathe([(.034, 0), (r, .010), (r, .060), (r * .92, .070), (r, .080), (r, .175), (r * .86, .200), (.016, .245), (.016, .252)], n, (0, 0, 0), "glass_lt", colors=["wall_blue", "glass_lt", "wall_blue", "glass_lt", "glass_lt", "glass_lt", "canvas", "canvas"])
    p.lathe([(.021, .250), (.021, .275), (.018, .278)], 8, (0, 0, 0), "blue_wood_lt")
    p.lathe([(.022, .247), (.022, .251)], 8, (0, 0, 0), "blue_wood_lt", caps=(True, False))
    wrap(p, r * math.cos(math.pi / n), .092, .165, -6, 6, n, "blue_wood_lt")
    k = r * math.cos(math.pi / n)
    wrap(p, k, .086, .093, -6, 6, n, "canvas", .0016)
    round_text(p, "VIDRIO", .0175, r, .1335, "canvas", 1.9, 1.5, .0020)
    round_text(p, "AGUA PURA", .0082, r, .1120, "canvas", 1.6, 1.6, .0020)
    m = front(-k - .0014, .1535)
    flat(p, m, [(0, .0095), (.0046, .000), (.0036, -.0050), (0, -.0072), (-.0036, -.0050), (-.0046, .000)], "canvas", .0006)
    return p


def chocolate():
    """Box of table chocolate with a tablet broken out of it."""
    p = Part()
    p.box((.150, .058, .110), (0, .012, .055), "wood_dk", .004)
    m = front(-.017, .055)
    flat(p, m, rect(0, .034, .142, .034), "yellow", .0006)
    text(p, "DIADEMA", .0225, m @ Matrix.Translation((0, .034, 0)), "canvas_red", 1.9, 1.5, lift=.0014)
    # A steaming mug, drawn.
    flat(p, m, [(-.052, -.040), (-.022, -.040), (-.016, .004), (-.058, .004)], "canvas", .0006)
    flat(p, m, rect(-.037, .0015, .042, .005), "arepa_dk", .0012)
    flat(p, m, [(-.021, -.008), (-.010, -.008), (-.010, -.030), (-.021, -.030), (-.021, -.025), (-.0145, -.025), (-.0145, -.013), (-.021, -.013)], "canvas", .0006)
    for u in (-.046, -.034):
        flat(p, m, [(u, .008), (u + .004, .008), (u + .008, .014), (u + .004, .014)], "canvas", .0006)
    # The mug wears a hair band with its bow.
    flat(p, m, [(-.060, .0025), (-.056, .0010), (-.037, .0075), (-.018, .0010), (-.014, .0025), (-.037, .0115)], "flower_pink", .0018)
    for s in (-1, 1):
        flat(p, m, [(-.037, .0095), (-.037 + s * .008, .0045), (-.037 + s * .008, .0145)][::s], "flower_pink", .0022)
    text(p, "CHOCOLATE", .0100, m @ Matrix.Translation((.0305, -.012, 0)), "canvas", 1.6, 1.4, lift=.0014)
    text(p, "DE MESA", .0082, m @ Matrix.Translation((.0305, -.029, 0)), "yellow", 1.6, 1.5, lift=.0014)
    # Tablet of four pastilles lying in front.
    p.box((.066, .040, .009), (.034, -.048, .0045), "wool_dk", 0, turn=Matrix.Rotation(-.2, 3, "Z"))
    for i in range(2):
        for j in range(2):
            q = Matrix.Rotation(-.2, 3, "Z") @ V((-.0155 + .031 * i, -.0095 + .019 * j, 0))
            p.box((.026, .015, .007), (.034 + q.x, -.048 + q.y, .012), "wool", .003, turn=Matrix.Rotation(-.2, 3, "Z"))
    return p


def arepas():
    """Packet of five white-corn arepas, seen through the film."""
    p = Part()
    n = 12
    for i in range(5):
        z, dx, dy = .004 + i * .0155, .003 * math.sin(i * 2.1), .003 * math.cos(i * 1.7)
        p.lathe([(.054, 0), (.060, .004), (.060, .010), (.054, .0145)], n, (dx, dy, z), "arepa", colors=["arepa_dk", "canvas" if i % 2 else "arepa", "arepa_dk"], phase=.5 + i * .3)
    for x, y, r in ((-.018, .016, .010), (.020, .022, .008), (.012, -.018, .011), (-.026, -.014, .007), (-.002, .040, .006)):
        flat(p, Matrix.Translation((.003, .003, .0815)), disc(x, y, r, 6), "arepa_dk", .0006)
    # Printed sleeve round the pile, with the film's crimped ends.
    p.box((.082, .128, .084), (0, 0, .0425), "cart_green", .006)
    m = front(-.064, .0425)
    flat(p, m, rect(0, 0, .076, .036), "canvas", .0006)
    text(p, "AREPAS", .0132, m, "canvas_red", 1.7, 1.4, lift=.0014)
    top = frame((0, 0, .0845), (1, 0, 0), (0, 1, 0))
    flat(p, top, disc(0, 0, .034, 12), "arepa", .0006)
    for x, y, r in ((-.010, .010, .007), (.012, .004, .006), (-.002, -.014, .007)):
        flat(p, top, disc(x, y, r, 6), "arepa_dk", .0012)
    return p


def cafe():
    """Pound of ground coffee, folded and clipped."""
    p = Part()
    w, d, h = .105, .070, .180
    ring = lambda z, kx, ky, dy=0: [(-w / 2 * kx, -d / 2 * ky + dy, z), (w / 2 * kx, -d / 2 * ky + dy, z), (w / 2 * kx, d / 2 * ky + dy, z), (-w / 2 * kx, d / 2 * ky + dy, z)]
    faces = p.loft([ring(0, 1, 1), ring(h, .98, .96)], "zocalo_red")
    p.bevel(faces, .007)
    p.box((w * .96, d * .62, .020), (0, 0, h + .008), "zocalo_red", .005)
    p.box((w * 1.02, .012, .010), (0, -.012, h + .020), "steel", 0)
    m = front(-d / 2, .0)
    text(p, "SELLO", .0198, m @ Matrix.Translation((0, .150, 0)), "canvas", 1.9, 1.5, lift=.0018)
    text(p, "FLOJO", .0198, m @ Matrix.Translation((0, .1225, 0)), "canvas", 1.9, 1.5, lift=.0018)
    # A wax seal that has not had its coffee yet: scalloped, limp ribbons, half asleep.
    for s in (-1, 1):
        flat(p, m, [(s * .002, .050), (s * .020, .044), (s * .030, .022), (s * .022, .024), (s * .017, .014)][::-s], "yellow_lt", .0010)
    flat(p, m, [((.030 if i % 2 else .0265) * math.cos(math.tau * i / 24), .066 + (.030 if i % 2 else .0265) * math.sin(math.tau * i / 24)) for i in range(24)], "canvas", .0016)
    flat(p, m, disc(0, .066, .0215, 12), "arepa", .0022)
    for s in (-1, 1):
        u = s * .0090
        flat(p, m, [(u - .0060, .0700), (u + .0060, .0700), (u + .0045, .0660), (u, .0645), (u - .0045, .0660)], "wool_dk", .0028)
        flat(p, m, [(u - .0060, .0700), (u + .0060, .0700), (u + .0060, .0722), (u - .0060, .0722)], "arepa_dk", .0034)
    flat(p, m, [(-.0040, .0545), (.0050, .0535), (.0058, .0565), (.0010, .0595), (-.0035, .0580)], "wool_dk", .0028)
    text(p, "CAFÉ", .0105, m @ Matrix.Translation((0, .0165, 0)), "canvas", 1.7, 1.6, lift=.0036)
    return p


# -- first aid -------------------------------------------------------------------
def vendas():
    """Two rolls of gauze, one of them loose, and a strip of tape."""
    p = Part()
    p.lathe([(.034, 0), (.036, .003), (.036, .067), (.034, .070)], 12, (-.024, .004, 0), "plate", colors=["canvas", "plate", "canvas"])
    for r, c in ((.027, "wall_white_dk"), (.020, "plate"), (.012, "wall_white_dk")):
        flat(p, Matrix.Translation((-.024, .004, .070)), disc(0, 0, r, 10), c, .0006 + (.027 - r) * .06)
    m = front(-.036 * math.cos(math.pi / 12) + .004 - .0004, .036, -.024)
    cross(p, m, 0, 0, .030, "flower_red")
    # The second roll lies down with its end run out.
    x, y, r = .036, .010, .025
    p.lathe([(r * .94, -.030), (r, -.027), (r, .027), (r * .94, .030)], 11, (x, y, r), "canvas", axis="Y", colors=["plate", "canvas", "plate"])
    for s in (-1, 1):
        q = frame((x, y + s * .030, r), (-s, 0, 0), UP)
        flat(p, q, disc(0, 0, .016, 9), "wall_white_dk", .0006)
        flat(p, q, disc(0, 0, .008, 7), "plate", .0012)
    p.loft([[(x, y - .027, .0030), (x, y + .027, .0030), (x, y + .027, .0004), (x, y - .027, .0004)], [(x + .024, y - .029, .0042), (x + .026, y + .025, .0042), (x + .026, y + .025, .0004), (x + .024, y - .029, .0004)], [(x + .042, y - .031, .0026), (x + .046, y + .022, .0026), (x + .046, y + .022, .0004), (x + .042, y - .031, .0004)]], "canvas")
    return p


def sedante():
    """Small pharmacy box, a plain cross, and a strip of pills."""
    p = Part()
    p.box((.105, .034, .066), (0, .014, .033), "plate", .003)
    m = front(-.003, .033)
    flat(p, m, rect(0, -.0215, .099, .017), "wall_blue", .0006)
    flat(p, m, rect(0, -.0110, .099, .0030), "glass_lt", .0006)
    cross(p, m, -.033, .011, .026, "cart_green", .0010)
    text(p, "SEDANTE", .0105, m @ Matrix.Translation((.016, .013, 0)), "zocalo_blue", 1.6, 1.4, lift=.0010)
    flat(p, m, rect(.016, .001, .046, .0032), "chrome", .0010)
    text(p, "10 MG", .0085, m @ Matrix.Translation((.028, -.0215, 0)), "plate", 1.5, 1.4, lift=.0014)
    # Blister with one pill gone.
    q = Part()
    q.box((.086, .036, .0025), (0, 0, .00125), "chrome", 0)
    for i in range(5):
        for j in range(2):
            at = (-.032 + i * .016, -.0085 + j * .017, .0025)
            if (i, j) == (4, 0):
                flat(q, Matrix.Translation(at), disc(0, 0, .0055, 6), "chrome_dk", .0004)
            else:
                q.lathe([(.0062, 0), (.0050, .0040), (0, .0052)], 6, at, "canvas" if j else "glass_lt", caps=(False, False))
    p.add(q, Matrix.Translation((.004, -.030, 0)) @ turn(-9))
    return p


def alcohol():
    """Half-litre of antiseptic alcohol."""
    p = Part()
    r, n = .035, 12
    p.lathe([(.031, 0), (r, .006), (r, .118), (.028, .134), (.014, .146), (.014, .152)], n, (0, 0, 0), "glass_lt", colors=["glass_lt", "glass_lt", "glass_lt", "canvas", "canvas"])
    p.lathe([(.019, .150), (.019, .174), (.016, .177)], 8, (0, 0, 0), "flower_red")
    k = r * math.cos(math.pi / n)
    wrap(p, k, .020, .108, -6, 6, n, "plate")
    wrap(p, k, .020, .036, -6, 6, n, "flower_red", .0020)
    m = front(-k - .0014, 0)
    cross(p, m, 0, .084, .022, "flower_red", .0008)
    # The word runs up the bottle, so that it is large enough to read.
    text(p, "70", .018, m @ Matrix.Translation((0, .054, 0)), "zocalo_blue", 1.8, lift=.0008)
    return p


# -- light and tools ----------------------------------------------------------
def velas():
    """Four candles tied with a string."""
    p = Part()
    for i, (x, y, h, c) in enumerate(((-.016, -.013, .165, "canvas"), (.016, -.013, .158, "plate"), (-.015, .015, .150, "plate"), (.016, .015, .168, "canvas"))):
        p.lathe([(.0145, 0), (.0150, .004), (.0150, h - .006), (.007, h)], 8, (x, y, 0), c)
        rod(p, [(x, y, h - .001), (x + .002, y, h + .013)], .0016, "ink", 4)
    outline = [(-.033, -.018), (-.024, -.030), (.024, -.030), (.033, -.018), (.033, .020), (.024, .032), (-.024, .032), (-.033, .020)]
    p.loft([[(x, y, z) for x, y in outline] for z in (.052, .092)], "wall_blue", caps=(False, False))
    p.loft([[(x * 1.02, y * 1.02, z) for x, y in outline] for z in (.068, .076)], "canvas_red", caps=(False, False))
    for s in (-1, 1):
        p.loft([[(0, -.031, .069), (0, -.031, .075), (0, -.036, .072)], [(s * .022, -.034, .064), (s * .022, -.034, .082), (s * .020, -.040, .073)]], "canvas_red")
    return p


def fosforos():
    """Matchbox half open, one match outside."""
    p = Part()
    p.box((.078, .050, .020), (-.006, 0, .010), "yellow", .0025)
    for s in (-1, 1):
        flat(p, frame((-.006, s * .025, .010), (-s, 0, 0), UP), rect(0, 0, .070, .011), "wool_dk", .0005)
    p.box((.034, .044, .015), (.040, 0, .0095), "canvas", 0)
    top = frame((-.006, 0, .020), (1, 0, 0), (0, 1, 0))
    flat(p, top, disc(-.018, 0, .0165, 10), "canvas_red", .0005)
    flat(p, top, [(-.026, -.009), (-.010, -.009), (-.008, .001), (-.013, .005), (-.017, .013), (-.022, .005), (-.028, .001)], "yellow_lt", .0010)
    for i, w in enumerate((.034, .024)):
        flat(p, top, rect(.018, .007 - .013 * i, w, .006), "canvas_red", .0005)
    for i in range(6):
        y = -.0165 + i * .0066
        p.box((.028, .0030, .0030), (.042, y, .0185), "plank_lt", 0)
        p.box((.0065, .0046, .0046), (.0555, y, .0185), "canvas_red", 0)
    p.box((.050, .0034, .0034), (.012, -.038, .0017), "plank_lt", 0, turn=Matrix.Rotation(.22, 3, "Z"))
    p.box((.0080, .0054, .0054), (.0388, -.0320, .0027), "canvas_red", 0, turn=Matrix.Rotation(.22, 3, "Z"))
    return p


def pilas():
    """Two large batteries side by side."""
    p = Part()
    for s in (-1, 1):
        x, r = s * .0215, .0200
        p.lathe([(r * .92, 0), (r, .002), (r, .036), (r, .056), (r * .92, .058), (.0080, .0585), (.0080, .0640), (0, .0641)], 12, (x, 0, 0), "ink", colors=["steel", "ink", "orange", "steel", "steel", "chrome", "chrome"], caps=(True, False))
        m = front(-r * math.cos(math.pi / 12), 0, x)
        flat(p, m, rect(0, .0455, .0085, .0024), "canvas", .0006)
        flat(p, m, rect(0, .0455, .0024, .0085), "canvas", .0008)
        flat(p, m, [(.0030, .031), (-.0050, .019), (-.0005, .019), (-.0030, .007), (.0050, .021), (.0005, .021)], "yellow_lt", .0006)
    return p


def linterna():
    """Rubber torch lying on its side, lens towards -X."""
    p = Part()
    p.lathe([(.0170, .110), (.0195, .106), (.0195, .078), (.0175, .076), (.0175, -.022), (.0215, -.030), (.0310, -.058), (.0330, -.062), (.0330, -.080), (.0290, -.082)], 10, (0, 0, .0315), "yellow", axis="X",
            colors=["plastic", "plastic", "plastic", "yellow", "plastic", "yellow", "plastic", "plastic", "plastic"], turn=None, caps=(True, False))
    p.lathe([(.0290, -.082), (.0270, -.0775), (0, -.0765)], 10, (0, 0, .0315), "lens", axis="X", colors=["plastic", "lens"], caps=(False, False))
    p.box((.030, .013, .008), (.008, 0, .0500), "canvas_red", .003)
    for i in range(3):
        p.lathe([(.0190, -.003), (.0190, .003)], 10, (.030 + i * .014, 0, .0315), "yellow_dk", axis="X")
    # A flat foot keeps it from rolling and a cord hangs from its tail.
    p.box((.018, .040, .012), (-.070, 0, .006), "plastic", .003)
    p.box((.016, .026, .016), (.092, 0, .008), "plastic", .003)
    rod(p, [(.108, 0, .0315), (.122, .010, .020), (.128, .022, .0032), (.112, .034, .0032), (.094, .028, .0032)], .0028, "ink", 4)
    return p


def cinta():
    """Roll of silver tape standing on its edge face, its end lifted."""
    p = Part()
    n, r, k, h = 16, .058, .038, .048
    p.lathe([(k, 0), (r, 0), (r, h), (k, h), (k, 0)], n, (0, 0, 0), "steel", colors=["steel_dk", "chrome", "steel_dk", "card"], caps=(False, False))
    for q, c in ((.0445, "chrome_dk"), (.0510, "chrome_dk")):
        p.lathe([(q, h + .0005), (q + .0016, h + .0005)], n, (0, 0, 0), c, caps=(False, False))
    a = -math.pi / 2 + math.pi / n
    x, y = r * math.cos(a), r * math.sin(a)
    path = [(x - .003, y, 0), (x + .020, y - .0025, 0), (x + .036, y - .011, 0)]
    p.loft([[(u, v - .0006, .001), (u, v - .0030, .001), (u, v - .0030, h - .001), (u, v - .0006, h - .001)] for u, v, _ in path], "steel_dk")
    return p


def handle(p, x0, x1, half, thick, z, color, rivets=2):
    """Two wooden scales with steel rivets, slightly swollen at the end."""
    ring = lambda x, k, t: [(x, -half * k, z - thick * t), (x, half * k, z - thick * t), (x, half * k, z + thick * t), (x, -half * k, z + thick * t)]
    faces = p.loft([ring(x0, .82, .9), ring(x0 + (x1 - x0) * .35, 1.0, 1), ring(x0 + (x1 - x0) * .75, .86, 1), ring(x1 - .006, 1.22, 1), ring(x1, 1.10, .8)], color)
    p.bevel(faces, .0035)
    for i in range(rivets):
        x = x0 + (x1 - x0) * (.22 + .5 * i / max(1, rivets - 1))
        for s in (-1, 1):
            p.lathe([(.0052, 0), (.0040, .0014), (0, .0015)], 6, (x, 0, z + s * thick), "chrome", turn=Matrix.Rotation(0 if s > 0 else math.pi, 3, "X"), caps=(False, False))


def blade(p, stations, z, thick, color, edge):
    """Flat blade along X from (x, spine y, bevel y, edge y) stations."""
    for s in (-1, 1):
        for a, b in zip(stations, stations[1:]):
            for (u, w), c, t in (((1, 2), color, (1, 1)), ((2, 3), edge, (1, 0))):
                pts = [V((a[0], a[u], z + s * thick * t[0])), V((b[0], b[u], z + s * thick * t[0])), V((b[0], b[w], z + s * thick * t[1])), V((a[0], a[w], z + s * thick * t[1]))]
                unique = [q for i, q in enumerate(pts) if all((q - r).length > 1e-6 for r in pts[:i])]
                if len(unique) > 2:
                    normal = (unique[1] - unique[0]).cross(unique[2] - unique[0])
                    p.face(unique if normal.z * s > 0 else unique[::-1], c)
    for a, b in zip(stations, stations[1:]):
        p.face([V((a[0], a[1], z - thick)), V((a[0], a[1], z + thick)), V((b[0], b[1], z + thick)), V((b[0], b[1], z - thick))], edge)


def cuchillo():
    """Kitchen knife lying flat, point towards -X."""
    p = Part()
    z = .0085
    blade(p, [(.030, .017, -.012, -.022), (-.060, .017, -.012, -.021), (-.120, .013, -.008, -.015), (-.155, .006, -.004, -.007), (-.172, -.001, -.001, -.001)], z, .0016, "chrome", "plate")
    p.box((.012, .036, .013), (.034, -.001, z), "steel_dk", .003)
    handle(p, .038, .152, .0135, .0080, z, "wood", 3)
    return p


MACHETE_Z = .012


def machete():
    """Field machete lying flat, point towards -X."""
    p = Part()
    blade(p, [(.140, .020, -.012, -.022), (-.080, .022, -.015, -.027), (-.250, .025, -.021, -.034), (-.318, .022, -.018, -.031), (-.352, .004, -.004, -.014), (-.362, -.008, -.010, -.012)], MACHETE_Z, .0020, "steel_dk", "chrome")
    handle(p, .140, .290, .0165, .0110, MACHETE_Z, "canvas_red", 3)
    rod(p, [(.284, 0, MACHETE_Z), (.306, .012, .010), (.330, .004, .0040), (.322, -.016, .0040), (.300, -.012, .0060)], .0032, "ink", 4)
    return p


SHEATHED = (-.112, -.004, -.0010)


def machete_funda():
    """Stitched leather sheath with its fringe, as sold in any market town."""
    p = Part()
    z = .013
    outline = [(.240, .034), (-.150, .040), (-.215, .036), (-.252, .012), (-.252, -.022), (-.215, -.044), (-.150, -.044), (.240, -.036)]
    ring = lambda k, h: [(x - (.008 * k if x > 0 else -.008 * k), y * (1 - .16 * k), h) for x, y in outline]
    p.loft([ring(1, 0), ring(0, .005), ring(0, .021), ring(1, .026)], "wood_lt")
    # Dark throat, so that it reads as hollow.
    p.box((.004, .056, .011), (.2405, -.001, z), "ink", 0)
    for x in (.200, -.120):
        p.box((.026, .084 if x < 0 else .076, .029), (x, -.002, .0145), "wood_dk", .004)
    m = Matrix.Translation((0, 0, .026))
    for i in range(9):
        flat(p, m, rect(-.085 + i * .030, -.024, .014, .0028), "canvas", .0005)
        flat(p, m, rect(-.085 + i * .030, .021, .014, .0028), "canvas", .0005)
    flat(p, m, [(.010, -.002), (.040, .010), (.070, -.002), (.040, -.014)], "canvas_red", .0005)
    flat(p, m, [(.024, -.002), (.040, .0045), (.056, -.002), (.040, -.0085)], "yellow_lt", .0010)
    # Belt loop and tassels at the tip.
    p.loft([[(.150, .030, .010), (.186, .030, .010), (.186, .036, .018), (.150, .036, .018)], [(.146, .082, .006), (.190, .082, .006), (.190, .084, .014), (.146, .084, .014)]], "wood_dk")
    for i in range(4):
        y = -.018 + i * .010
        p.loft([[(-.250, y - .003, .010), (-.250, y + .003, .010), (-.250, y, .016)], [(-.296 - .008 * (i % 2), y - .006 + .004 * i - .004, .0004), (-.296 - .008 * (i % 2), y + .001 + .004 * i - .004, .0004), (-.294, y + .004 * i - .006, .006)]], "canvas_red" if i % 2 else "wood_dk")
    return p


def botella():
    """Empty glass bottle: noise for whoever needs to be elsewhere."""
    p = Part()
    n = 12
    p.lathe([(.030, 0), (.035, .006), (.035, .130), (.031, .152), (.0145, .186), (.0130, .236), (.0165, .238), (.0165, .250), (.0120, .251)], n, (0, 0, 0), "leaf_dk", slot=GLASS, colors=["cart_green_dk", "cart_green", "cart_green", "cart_green", "cart_green", "cart_green_dk", "cart_green_dk", "cart_green_dk"], caps=(True, False))
    # An inner wall keeps the glass from vanishing against the ground.
    p.lathe([(.026, .008), (.030, .014), (.030, .128), (.012, .184)], n, (0, 0, 0), "zocalo_green", slot=GLASS, caps=(True, False))
    k = .035 * math.cos(math.pi / n)
    wrap(p, k, .046, .108, -2, 3, n, "canvas")
    wrap(p, k, .046, .056, -2, 3, n, "canvas_red", .0022)
    wrap(p, k, .098, .108, -2, 3, n, "canvas_red", .0022)
    flat(p, front(-k - .0014, .077), [(0, .015), (.008, 0), (0, -.015), (-.008, 0)], "canvas_red", .0006)
    return p


def gasolina():
    """Five-litre red canister."""
    p = Part()
    p.box((.215, .125, .235), (0, 0, .1175), "bus_red", .020)
    for s in (-1, 1):
        q = frame((0, s * .0625, .110), (-s, 0, 0), UP)
        for a in (1, -1):
            c, d = (.066 * a, -.066), (-.066 * a, .066)
            t = V((-(d[1] - c[1]), d[0] - c[0], 0)).normalized() * .008
            flat(p, q, [(c[0] - t.x, c[1] - t.y), (c[0] + t.x, c[1] + t.y), (d[0] + t.x, d[1] + t.y), (d[0] - t.x, d[1] - t.y)][::1 if a > 0 else 1], "bus_red_dk", .0008 + .0006 * (a > 0))
    m = front(-.0625, .110)
    flat(p, m, [(0, .046), (.046, 0), (0, -.046), (-.046, 0)], "yellow_lt", .0024)
    flat(p, m, [(-.017, -.022), (.017, -.022), (.021, -.004), (.010, .008), (.004, .028), (-.008, .012), (-.012, .002), (-.020, .004)], "ink", .0032)
    flat(p, m, [(-.007, -.022), (.009, -.022), (.010, -.010), (.001, .004), (-.008, -.010)], "yellow_lt", .0040)
    # Handle bridge and spout.
    p.sweep([(-.014, -.009), (.014, -.009), (.014, .009), (-.014, .009)], [(.078, 0, .228), (.070, 0, .272), (-.020, 0, .272), (-.030, 0, .228)], "bus_red_dk", up=(0, 1, 0))
    p.lathe([(.024, 0), (.024, .022)], 8, (-.072, 0, .230), "bus_red_dk", caps=(False, False))
    p.lathe([(.029, .020), (.029, .046), (.024, .050)], 8, (-.072, 0, .230), "ink")
    return p


def llave_moto():
    """Motorbike key with a leather tag, lying flat; oversized by a third."""
    p = Part()
    z = .0040
    head = [(.012, -.013), (.030, -.016), (.040, -.008), (.040, .008), (.030, .016), (.012, .013)]
    faces = p.loft([[(x, y, h) for x, y in head] for h in (0, .0085)], "ink")
    p.bevel(faces, .0020)
    p.lathe([(.0050, .0086), (0, .0087)], 6, (.034, 0, 0), "steel", caps=(False, False))
    p.box((.050, .0090, .0030), (-.012, .0010, z), "chrome", 0)
    p.box((.046, .0025, .0034), (-.012, .0008, z), "steel_dk", 0)
    for x, w in ((-.034, .006), (-.024, .005), (-.012, .007)):
        p.box((w, .0045, .0030), (x, -.0050, z), "chrome", 0)
    rod(p, [(.040 + .012 * math.cos(math.tau * i / 9), .012 * math.sin(math.tau * i / 9), z + .0015) for i in range(9)], .0014, "steel", 4, closed=True)
    # Tag with a road stripe and the number of a plate.
    tag = Part()
    tag.box((.060, .030, .0050), (.034, 0, .0025), "canvas_red", .0020)
    m = frame((.036, 0, .0050), (1, 0, 0), (0, 1, 0))
    flat(tag, m, rect(.002, 0, .046, .017), "canvas", .0004)
    text(tag, "MTX 45", .0088, m @ Matrix.Translation((.002, 0, 0)), "ink", 1.6, 1.4, lift=.0008)
    flat(tag, m, disc(-.0265, 0, .0024, 6), "ink", .0006)
    p.add(tag, Matrix.Translation((.050, .0, 0)) @ turn(-24))
    return p


# -- bags ------------------------------------------------------------------------
def strap_pair(p, w, d, h, color, wide=.040):
    """Shoulder straps on the back face (+Y)."""
    for s in (-1, 1):
        path = [(s * w * .24, d / 2 - .008, h * .93), (s * w * .26, d / 2 + .030, h * .90), (s * w * .29, d / 2 + .050, h * .64), (s * w * .33, d / 2 + .036, h * .32), (s * w * .38, d / 2 - .004, h * .10)]
        p.sweep([(-wide / 2, -.006), (wide / 2, -.006), (wide / 2, .006), (-wide / 2, .006)], path, color, up=(0, 1, .2))


def morral_chico():
    """School-size knapsack in blue canvas."""
    p = Part()
    w, d, h = .270, .130, .350
    p.box((w, d, h), (0, 0, h / 2), "wall_blue", .032, taper=(.88, .84))
    p.box((w * .74, .060, h * .42), (0, -d / 2 - .012, h * .26), "blue_wood_dk", .016, taper=(.96, .80))
    p.box((w * .76, .066, .026), (0, -d / 2 - .010, h * .475), "blue_wood", .007)
    # Zip over the top, with its pull.
    p.box((w * .80, .012, .010), (0, -d / 2 + .004, h * .78), "yellow_lt", 0)
    p.box((.012, .012, .030), (w * .34, -d / 2 + .000, h * .75), "canvas_red", .003)
    p.box((.030, .010, .030), (0, -d / 2 - .043, h * .455), "chrome", .003)
    rod(p, [(-.034, .020, h - .008), (-.028, .020, h + .030), (.028, .020, h + .030), (.034, .020, h - .008)], .0085, "blue_wood_dk", 5)
    flat(p, front(-d / 2 - .0428, h * .24), [(0, .034), (.030, 0), (0, -.034), (-.030, 0)], "yellow_lt", .0010)
    flat(p, front(-d / 2 - .0428, h * .24), [(0, .017), (.015, 0), (0, -.017), (-.015, 0)], "canvas_red", .0016)
    for x in (-1, 1):
        p.box((.020, d * .92, .020), (x * w * .485, 0, h * .30), "blue_wood_dk", .004)
    strap_pair(p, w, d, h, "blue_wood_dk", .036)
    return p


def morral_grande():
    """The father's orange pack, as in padre.py, taken off and stood on the floor."""
    p = Part()
    x0 = lambda pts: [(x, -y + .235, z - .945) for x, y, z in pts]
    box = lambda size, at, *rest, tilt=0, **more: p.box(size, x0([at])[0], *rest, turn=Matrix.Rotation(math.radians(-tilt), 3, "X") if tilt else None, **more)
    box((.300, .165, .400), (0, .215, 1.145), "tile_c", .030, taper=(.92, .86))
    box((.312, .185, .075), (0, .214, 1.345), "tile_b", .024, taper=(.90, .84))
    box((.225, .070, .190), (0, .318, 1.045), "tile_b", .018, taper=(.94, .80))
    box((.232, .078, .040), (0, .314, 1.138), "tile_d", .010)
    for s in (1, -1):
        box((.026, .014, .190), (.070 * s, .303, 1.260), "wool_lt", 0, tilt=6)
        box((.036, .018, .026), (.070 * s, .312, 1.222), "chrome_dk", 0)
        path = [(.112, .150, 1.340), (.128, .112, 1.350), (.136, .086, 1.260), (.144, .084, 1.140), (.150, .104, 1.030), (.140, .150, .985)]
        p.sweep([(-.021, -.006), (.021, -.006), (.021, .007), (-.021, .007)], [V((x * s, y, z)) for x, y, z in x0(path)], "tile_d", up=(0, 1, .2))
    p.lathe([(.030, .0), (.034, .010), (.034, .125), (.016, .150), (.016, .165), (.020, .166), (.020, .186)], 7, x0([(.182, .215, .990)])[0], "blue_wood_lt", colors=["glass_lt"] * 4 + ["paper"] * 2)
    box((.055, .110, .110), (.172, .215, 1.010), "tile_b", .010)
    bands = [("wool_lt", .030), ("wool_red", .026), ("wool_lt", .022), ("wool_blue", .030), ("wool_lt", .150), ("wool_blue", .030), ("wool_lt", .022), ("wool_red", .026), ("wool_lt", .030)]
    x, profile, colors = -sum(w for _, w in bands) / 2, [], []
    profile.append((.040, x - .004))
    colors.append("wool")
    for color, width in bands:
        profile.append((.062, x))
        colors.append(color)
        x += width
    profile += [(.062, x), (.040, x + .004)]
    colors.append("wool")
    roll = x0([(0, .222, 1.436)])[0]
    p.lathe(profile, 8, roll, "wool_lt", axis="X", colors=colors)
    for s in (1, -1):
        p.lathe([(.066, -.012), (.066, .012)], 8, (.090 * s, roll[1], roll[2]), "tile_d", axis="X")
    return p


# Rows as they stand in the file and in the picture: depth, width of the row, items.
ROWS = (
    (.00, 2.20, ("morral_grande", "morral_chico", "gasolina", "agua", "botella", "alcohol", "velas")),
    (-.53, 2.02, ("arroz", "cafe", "chocolate", "frijoles", "arepas", "panela", "linterna")),
    (-.83, 1.84, ("atun", "sedante", "vendas", "cinta", "fosforos", "pilas", "llave_moto")),
    (-1.07, 1.80, ("cuchillo", "machete", "machete_funda")),
)


def colours():
    """Add the extra letters and build the atlas out of the way. No extra swatches."""
    kit.GLYPHS.update(GLYPHS)
    keep = kit.MODELS
    with tempfile.TemporaryDirectory() as kit.MODELS:
        kit.materials()
    kit.MODELS = keep


def settle(part):
    """Move a part so that its base is centred on the origin."""
    corners = [v.co for f in part.bm.faces for v in f.verts]
    low, high = [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]
    shift = V((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2]))
    kit.bmesh.ops.translate(part.bm, vec=shift, verts=part.bm.verts[:])
    return shift


def build():
    colours()
    objects, shifts = [], {}
    for depth, span, names in ROWS:
        row = []
        for name in names:
            part = globals()[name]()
            shifts[name] = settle(part)
            row.append(part.finish(name))
        # Even gaps between items of different widths.
        widths = [o.dimensions.x for o in row]
        gap, x = (span - sum(widths)) / (len(row) - 1), -span / 2
        for obj, width in zip(row, widths):
            obj.location = (x + width / 2, depth, 0)
            x += width + gap
        objects += row
    # Where the sheath goes, seen from the machete's own origin.
    offset = V(SHEATHED) + shifts["machete"] - shifts["machete_funda"]
    print("SHEATHED", tuple(round(c, 4) for c in offset))
    return objects


# -- pictures -------------------------------------------------------------------
def imported():
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, "objetos.glb"))
    bpy.context.view_layer.update()


def look(folder, wanted):
    """Items one by one, from the front and above."""
    imported()
    kit.stage(sun_turn=(48, 0, 38))
    bpy.data.objects["sun"].data.energy = 4.4
    items = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "stage_ground"]
    for name in wanted:
        o = bpy.data.objects[name]
        for other in items:
            other.hide_render = other is not o
        size, middle = max(o.dimensions), o.location + V((0, 0, o.dimensions.z / 2))
        path = os.path.join(folder, f"obj_{name}.png")
        kit.shoot(path, middle + V((-.55, -1.25, .75)) * size * 1.5, middle, 45, (620, 520), 32)
        print("LOOK", path)


def preview():
    """Every item in tidy rows."""
    imported()
    kit.stage(sun_turn=(44, 0, 32))
    bpy.data.objects["sun"].data.energy = 4.2
    kit.shoot(os.path.join(kit.PREVIEWS, "objetos.png"), (0, -3.46, 2.16), (0, -.41, .07), 50, (1920, 1080), 192)


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2:])
    elif wanted[:1] == ["preview"]:
        preview()
    else:
        objects = build()
        print("STATS", kit.stats(objects))
        for obj in objects:
            tris, size, _ = kit.stats([obj])
            print("STATS %-14s %5d  %s" % (obj.name, tris, size))
        kit.save_blend("objetos")
        path = kit.export("objetos", objects)
        print("EXPORT", path, os.path.getsize(path))
