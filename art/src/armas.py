"""The weapons one finds, and what goes into them.

Everything is modelled as it is held: +X along the barrel or towards the end that
strikes, +Z up, +Y to the left. `lay` then puts it down as it rests on a floor, with
the origin on the ground under its centre. Its nodes in the file:

    <name>              the weapon; what does not move
    <name>_<part>       a moving part, its origin where it turns or slides, no turn of its own
    <name>_grip_r, _l   empties in the middle of each hand's hold, +X and +Z as held
    <name>_fist_r       only where the fist does not close along +X: the same place with +X up the
                        handle (revolver, pistola, cauchera), or turned for a wrist that aims from
                        the shoulder (both shotguns)
    <name>_muzzle       empty at the mouth, or at the point that strikes

In his hand: weapon = agarre_r * inverse(fist_r if there is one, else grip_r).

These are toys on purpose: the shapes are generic and there is nothing inside them.
The build prints every node with its axis and its range, as three.js will see them.

Run: Blender --background --factory-startup --python armas.py [-- sheet DIR WHICH...]
WHICH is floor, side, quarter, open or ammo; the pictures show the exported GLB.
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
import objetos
from kit import Part, frame, text
from objetos import UP, disc, flat, front, rect, rod, turn

V = Vector
C = objetos.C
kit.GLYPHS["B"] = (4, [[(0, 0), (0, 6), (4 - C, 6), (4, 6 - C), (4, 3 + C), (4 - C, 3), (4, 3 - C), (4, C), (4 - C, 0), (0, 0)], [(0, 3), (4 - C, 3)]])
kit.GLYPHS["Ó"] = (4, kit.GLYPHS["O"][1] + [[(1.5, 7.3), (2.5, 8.3)]])

# How a weapon lies: on its left side with the top away from the viewer, or, for the
# sling, flat on its back with the fork away from him.
APART = .205                                # between both hands on a bar, as in golpes.py
SIDE = turn(-90, "X")
BACK = Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))


# -- helpers ------------------------------------------------------------------
class Weapon:
    """A body, the parts that move on it, and the places that others need to know."""

    def __init__(self, lies=SIDE):
        self.lies, self.body, self.parts, self.spots, self.moves = lies, Part(), {}, {}, []

    def part(self, name, pivot, under=None):
        self.parts[name] = (Part(), V(pivot), under)
        return self.parts[name][0]

    def spot(self, name, at, pitch=0, under=None, roll=0):
        """`pitch` lifts its +X, and then `roll` turns it about that +X, in degrees."""
        self.spots[name] = (V(at), pitch, roll, under)

    def move(self, name, how, axis, low, high, words):
        self.moves.append((name, how, V(axis).normalized(), low, high, words))


OCT = ((-1, -.45), (-.5, -1), (.5, -1), (1, -.45), (1, .45), (.5, 1), (-.5, 1), (-1, .45))
# Which side of a limb each strip of faces is.
RIGHT, TOP, LEFT, BOTTOM = 1, 3, 5, 7


def limb(p, stations, color, colors=None, caps=(True, True)):
    """Chamfered bar along a line in the XZ plane: (x, z, half height, half width) each."""
    line = [V((s[0], 0, s[1])) for s in stations]
    rings = []
    for i, (at, (_, _, h, w)) in enumerate(zip(line, stations)):
        along = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        up = along.cross(V((0, 1, 0)))
        rings.append([at + up * h * u + V((0, w * v, 0)) for u, v in OCT])
    return p.loft(rings, color, colors=colors, caps=caps)


def slab(p, outline, thick, color, chamfer=.002, y=0.0):
    """Plate standing in the XZ plane, `thick` across."""
    return p.prism(outline, thick, frame((0, y + thick / 2, 0), (1, 0, 0), UP), color, chamfer)


def sides(p, y, points, color, lift=.0008, which=(-1, 1)):
    """The same flat patch on the right side and on the left one."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    points = points if area > 0 else points[::-1]
    for s in which:
        place = frame((0, s * y, 0), (-s, 0, 0), UP)
        flat(p, place, [(-s * u, v) for u, v in points][::-s], color, lift)


def tube(p, x0, x1, r, z=0.0, y=0.0, color="iron", n=10, caps=(True, True)):
    return p.lathe([(r, x0), (r, x1)], n, (0, y, z), color, axis="X", caps=caps)


def mouth(p, x, r, bore, z=0.0, y=0.0, color="iron_lt", n=10, deep=.006):
    """The end of a barrel, dark inside."""
    p.lathe([(r, x - .010), (r, x - .0015), (r - .0015, x), (bore, x), (bore * .92, x - deep), (0, x - deep)], n, (0, y, z), color, axis="X",
            colors=[color, color, color, "ink", "ink"], caps=(False, False))


def guard(p, path, thick=.0075, wide=.0125, color="iron"):
    """Bow round a trigger."""
    p.sweep([(-wide / 2, -thick / 2), (wide / 2, -thick / 2), (wide / 2, thick / 2), (-wide / 2, thick / 2)], [(x, 0, z) for x, z in path], color)


def trigger(w, at, size=1.0, color="chrome_dk", y=0.0, p=None):
    """Curved blade hanging from its pivot."""
    x, z = at
    p = p or w.part("trigger", (x, 0, z))
    slab(p, [(x + a * size, z + b * size) for a, b in ((-.0040, .004), (.0045, .004), (.0035, -.008), (.0070, -.019), (.0035, -.021), (-.0025, -.012))], .0075 * size, color, 0, y)
    return p


def bullet(p, place, r, case, nose, tip, brass="yellow_dk", lead="tile_b", n=8):
    """One round standing on its base, larger than life."""
    q = Part()
    q.lathe([(r * 1.08, 0), (r * 1.08, .0018), (r * .90, .0026), (r, .0042), (r, case), (r * .92, case), (r * .80, case + nose * .5), (tip, case + nose)], n, (0, 0, 0), brass,
            colors=["yellow_dk", "wood_lt", brass, "yellow", lead, lead, lead], caps=(True, False))
    flat(q, Matrix.Translation((0, 0, case + nose)), disc(0, 0, tip, n), lead, 0)
    flat(q, frame((0, 0, 0), (1, 0, 0), (0, -1, 0)), disc(0, 0, r * .45, 6), "steel_dk", .0004)
    p.add(q, place)


def shell(p, place, r=.0110, long=.062, n=10):
    """One cartridge standing on its brass."""
    q = Part()
    brass = long * .28
    q.lathe([(r * 1.10, 0), (r * 1.10, .0024), (r, .0032), (r, brass), (r * .97, brass), (r * .97, long - .003), (r * .80, long), (r * .62, long - .0022), (0, long - .0022)], n, (0, 0, 0), "yellow",
            colors=["yellow_dk", "wood_lt", "yellow", "yellow_dk", "canvas_red", "bus_red_dk", "bus_red_dk", "zocalo_red"], caps=(True, False))
    flat(q, frame((0, 0, 0), (1, 0, 0), (0, -1, 0)), disc(0, 0, r * .36, 6), "steel_dk", .0004)
    p.add(q, place)


# -- guns ---------------------------------------------------------------------
def revolver():
    """Short and heavy, blue steel gone grey, the wood polished by one hand for years."""
    w = Weapon()
    p = w.body
    axis, sides_of = -.0140, .0100
    # Frame round the window of the cylinder, open where that swings out.
    slab(p, [(-.004, .012), (-.004, -.0400), (.0475, -.0400), (.0475, .012), (.060, .012), (.060, -.028), (.052, -.049), (.002, -.053), (-.022, -.053), (-.040, -.028), (-.038, -.010), (-.022, .008), (-.014, .012)], sides_of * 2, "iron", .0025)
    slab(p, [(-.020, .008), (.060, .008), (.060, .0185), (-.012, .0205), (-.022, .014)], .0160, "iron", .0025)
    p.box((.007, .013, .006), (-.009, 0, .0225), "iron_lt", .0012)
    # Barrel, the heavy lug under it and a sight like a fin.
    p.lathe([(.0125, .056), (.0125, .112), (.0135, .114), (.0135, .1245)], 10, (0, 0, 0), "iron_lt", axis="X", caps=(True, False))
    mouth(p, .126, .0135, .0072)
    slab(p, [(.056, -.006), (.112, -.006), (.112, -.014), (.104, -.0245), (.056, -.0245)], .0150, "iron", .0025)
    slab(p, [(.050, .008), (.124, .008), (.124, .0165), (.050, .0175)], .0080, "iron", 0)
    slab(p, [(.098, .014), (.122, .014), (.121, .0235), (.114, .0255)], .0050, "canvas_red", 0)
    guard(p, [(.036, -.049), (.040, -.064), (.030, -.078), (.010, -.081), (-.006, -.074), (-.012, -.052)])
    # The grip flares at the foot; paler where the palm rubs.
    grip = [(-.018, -.034, .0190, .0125), (-.027, -.052, .0160, .0140), (-.036, -.076, .0170, .0155), (-.045, -.102, .0215, .0170), (-.051, -.122, .0245, .0180), (-.053, -.129, .0210, .0150)]
    worn = {(2, RIGHT): "wood_lt", (2, LEFT): "wood_lt", (1, RIGHT): "wood_lt", (3, 2): "wood_lt", (3, 4): "wood_lt", (2, BOTTOM): "plank_dk", (2, TOP): "plank_dk"}
    limb(p, grip, "wood", colors=lambda i, j: worn.get((i, j)))
    for s in (-1, 1):
        p.lathe([(.0062, 0), (.0050, .0020), (0, .0024)], 8, (-.030, s * .0142, -.060), "chrome", turn=Matrix.Rotation(-s * math.pi / 2, 3, "X"), caps=(False, False))
    p.box((.018, .003, .009), (-.013, .0112, -.018), "iron_lt", .001)

    hammer = w.part("hammer", (-.024, 0, -.008))
    slab(hammer, [(-.017, -.012), (-.013, .004), (-.016, .017), (-.028, .029), (-.046, .034), (-.048, .028), (-.036, .019), (-.034, .002), (-.032, -.014)], .0085, "chrome_dk", .0012)
    w.move("hammer", "turn", (0, -1, 0), 0, 42, "back to cock it, forward again when it fires")
    trigger(w, (.012, -.048), 1.05)
    w.move("trigger", "turn", (0, 1, 0), 0, 18, "pulled")

    hinge = (.045, .0080, -.0400)
    crane = w.part("crane", hinge)
    crane.box((.0045, .0080, .0300), (.0448, .0040, -.0275), "chrome_dk", 0, turn=Matrix.Rotation(.28, 3, "X"))
    w.move("crane", "turn", (-1, 0, 0), 0, 105, "the cylinder swings out to the left, for loading")
    drum = w.part("cylinder", (.021, 0, axis), "crane")
    r, rings = .0250, []
    for x, k, flute in ((-.0015, .94, 0), (.0010, 1, 0), (.0130, 1, 0), (.0190, 1, 1), (.0410, 1, 1), (.0425, .93, 1)):
        ring = []
        for i in range(6):
            for degrees, deep in ((-30, 0), (-15, 0), (0, 1), (15, 0)):
                a = math.radians(60 * i + degrees)
                k2 = r * k * (.80 if deep and flute else 1)
                ring.append(V((x, k2 * math.cos(a), axis + k2 * math.sin(a))))
        rings.append(ring)
    drum.loft(rings, "iron_lt", colors=lambda i, j: "iron" if i >= 2 and j % 4 in (1, 2) else "chrome_dk" if i in (0, 4) else None)
    for i in range(6):
        a = math.radians(60 * i + 30)
        y, z = .0152 * math.cos(a), axis + .0152 * math.sin(a)
        flat(drum, frame((-.0015, y, z), (0, -1, 0), UP), disc(0, 0, .0062, 8), "yellow_dk", .0005)
        flat(drum, frame((-.0015, y, z), (0, -1, 0), UP), disc(0, 0, .0024, 6), "wood_lt", .0010)
        flat(drum, frame((.0425, y, z), (0, 1, 0), UP), disc(0, 0, .0056, 8), "ink", .0005)
    w.move("cylinder", "turn", (1, 0, 0), 0, 360, "60 for each shot")

    w.spot("grip_r", (-.036, 0, -.074))
    w.spot("fist_r", (-.036, 0, -.074), 70)
    w.spot("muzzle", (.126, 0, 0))
    return w


def pistola():
    """A police sidearm: a black brick with a green grip."""
    w = Weapon()
    p = w.body
    # Frame, with the barrel lying on it; the slide hides most of that.
    slab(p, [(-.092, -.001), (.098, -.001), (.098, -.020), (.090, -.029), (.032, -.032), (-.030, -.035), (-.052, -.040), (-.090, -.030), (-.100, -.016)], .0270, "rubber", .0030)
    tube(p, .000, .1085, .0085, .0060, color="chrome_dk")
    mouth(p, .1115, .0085, .0055, .0060, color="chrome")
    p.box((.030, .0285, .005), (.066, 0, -.0205), "plastic", .0010)
    guard(p, [(.036, -.030), (.040, -.052), (.034, -.062), (-.004, -.064), (-.020, -.050)], color="rubber")
    grip = [(-.046, -.022, .0250, .0135), (-.053, -.046, .0215, .0145), (-.062, -.078, .0220, .0155), (-.073, -.116, .0245, .0155)]
    limb(p, grip, "rubber")
    # Panels in the one colour that it has, scored across.
    for s in (-1, 1):
        plate = Part()
        limb(plate, [(-.0535, -.050, .0150, .0030), (-.0600, -.073, .0160, .0030), (-.0690, -.106, .0170, .0030)], "cart_green")
        p.add(plate, Matrix.Translation((0, s * .0142, 0)))
        for i in range(4):
            x, z = -.0560 - .0036 * i, -.060 - .0125 * i
            sides(p, .0172, [(x - .0115, z + .0046), (x + .0110, z - .0016), (x + .0105, z - .0040), (x - .0120, z + .0022)], "cart_green_dk", .0006, (s,))
    p.box((.012, .0300, .005), (-.028, 0, -.0270), "plastic_lt", .0010)

    slide = w.part("slide", (0, 0, .004))
    slab(slide, [(-.096, -.008), (-.096, .012), (-.089, .0215), (.098, .0215), (.106, .012), (.106, -.008)], .0310, "ink", .0042)
    for i in range(5):
        x = -.086 + i * .0068
        sides(slide, .0155, [(x, -.005), (x + .0034, -.005), (x + .0050, .0145), (x + .0016, .0145)], "plastic_lt", .0007)
    # The port, on the right and over the top.
    sides(slide, .0155, [(.004, .004), (.038, .004), (.038, .0172), (.004, .0172)], "chrome_dk", .0007, (-1,))
    flat(slide, frame((.021, -.0045, .0215), (1, 0, 0), (0, 1, 0)), rect(0, 0, .034, .0125), "chrome_dk", .0007)
    sides(slide, .0155, [(.052, -.0015), (.098, -.0015), (.096, .0010), (.052, .0010)], "plastic_lt", .0007)
    p2 = slide
    p2.box((.007, .0050, .0060), (.094, 0, .0240), "ink", 0)
    flat(p2, frame((.0905, 0, .0248), (0, -1, 0), UP), disc(0, 0, .0017, 6), "yellow_lt", .0004)
    for s in (-1, 1):
        p2.box((.008, .0060, .0065), (-.086, s * .0062, .0240), "ink", 0)
        flat(p2, frame((-.0900, s * .0062, .0248), (0, -1, 0), UP), disc(0, 0, .0015, 6), "yellow_lt", .0004)
    w.move("slide", "slide", (-1, 0, 0), 0, .036, "back and forward again with each shot")

    down = V((-.0110, 0, -.0380)).normalized()
    foot = V((-.0745, 0, -.1210))
    magazine = w.part("magazine", foot)
    top = foot - down * .088
    limb(magazine, [(top.x, top.z, .0145, .0085), (foot.x, foot.z, .0145, .0085)], "plastic_lt")
    plate = foot + down * .010
    limb(magazine, [(foot.x + .0004, foot.z + .0014, .0265, .0150), (plate.x, plate.z, .0275, .0160)], "plastic_lt")
    spot = Matrix.Translation(top - down * .001 + V((-.012, 0, 0))) @ turn(90 - 12, "Y")
    bullet(magazine, spot, .0062, .0150, .0090, .0020, n=6)
    w.move("magazine", "slide", down, 0, .10, "drops out of the grip")

    trigger(w, (.006, -.036), .95, "plastic_lt")
    w.move("trigger", "turn", (0, 1, 0), 0, 15, "pulled")
    w.spot("grip_r", (-.060, 0, -.072))
    w.spot("fist_r", (-.060, 0, -.072), 74)
    w.spot("muzzle", (.1115, 0, .0060))
    return w


def escopeta_celador():
    """The night watchman's: plain steel, pale wood where the hands go, a strap of cloth."""
    w = Weapon()
    p = w.body
    tube(p, .02, .546, .0135, color="iron_lt")
    mouth(p, .560, .0155, .0100, color="iron_lt")
    tube(p, .02, .440, .0130, -.0300, color="iron")
    p.lathe([(.0150, .436), (.0158, .440), (.0158, .456), (.0110, .463)], 10, (0, 0, -.0300), "chrome_dk", axis="X")
    slab(p, [(.408, .016), (.426, .016), (.426, -.046), (.408, -.046)], .0200, "iron", .0030)
    p.lathe([(.0045, 0), (.0045, .005), (0, .0070)], 6, (.548, 0, .0145), "yellow_lt", caps=(False, False))
    slab(p, [(-.112, .000), (-.092, .0195), (.050, .0195), (.062, .010), (.062, -.050), (-.080, -.054), (-.118, -.040)], .0420, "iron", .0055)
    sides(p, .0210, [(-.050, -.012), (.024, -.012), (.024, .009), (-.050, .009)], "ink", .0008, (-1,))
    sides(p, .0210, [(-.050, -.012), (-.002, -.012), (-.002, .007), (-.050, .007)], "chrome_dk", .0014, (-1,))
    for x, z in ((-.086, -.030), (.036, -.036)):
        sides(p, .0210, [(x + a, z + b) for a, b in disc(0, 0, .0042, 6)], "chrome_dk", .0008)
    guard(p, [(-.022, -.052), (-.018, -.070), (-.030, -.084), (-.066, -.086), (-.082, -.074), (-.088, -.050)])
    # Stock: thick at the shoulder, thin where it is held; the polish is gone there.
    wood = [(-.100, -.020, .0235, .0180), (-.132, -.032, .0185, .0160), (-.178, -.046, .0185, .0160), (-.230, -.058, .0290, .0185), (-.320, -.074, .0480, .0205), (-.412, -.088, .0590, .0215)]
    worn = {(1, RIGHT): "plank", (1, LEFT): "plank", (1, TOP): "plank_lt", (1, 2): "plank", (1, 4): "plank", (2, TOP): "plank", (3, TOP): "plank", (4, 2): "plank_dk", (0, TOP): "plank_dk"}
    limb(p, wood, "wood_lt", colors=lambda i, j: worn.get((i, j)))
    limb(p, [(-.412, -.0880, .0605, .0225), (-.432, -.0910, .0600, .0215)], "rubber")
    # Strap: woven cloth that has fallen beside it.
    path = [(-.352, -.128), (-.338, -.158), (-.270, -.196), (-.140, -.222), (.020, -.214), (.170, -.176), (.300, -.118), (.392, -.062), (.412, -.046)]
    wide = [.35, .95, 1, 1, 1, 1, 1, .95, .35]
    stripes = [(-.017, -.0016), (-.0055, -.0016), (.0055, -.0016), (.017, -.0016), (.017, .0016), (.0055, .0016), (-.0055, .0016), (-.017, .0016)]
    rings = []
    for i, (x, z) in enumerate(path):
        a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        along = V((b[0] - a[0], 0, b[1] - a[1])).normalized()
        across = V((-along.z, 0, along.x))
        sag = .0190 if 0 < i < len(path) - 1 else .0120
        rings.append([V((x, sag + v, z)) + across * u * wide[i] for u, v in stripes])
    p.loft(rings, "blue_wood", colors=lambda i, j: "canvas" if j in (1, 5) else None)
    for x, z in ((-.350, -.124), (.408, -.046)):
        p.box((.012, .018, .014), (x, .006, z), "chrome_dk", .002)

    pump = w.part("pump", (.232, 0, -.0300))
    stations, tones = [], []
    for i in range(6):
        x = .160 + i * .0245
        for dx, k in ((0, .86), (.0035, 1), (.0175, 1), (.0210, .86)):
            stations.append((x + dx, -.0345, .0225 * k, .0265 * k))
            tones.append("wood" if dx > .02 else None)
    limb(pump, stations, "wood_lt", colors=lambda i, j: tones[i] or ("plank" if j in (RIGHT, LEFT, 0, 6) and 4 <= i < 20 else None))
    w.move("pump", "slide", (-1, 0, 0), 0, .095, "back towards the shoulder and forward again")
    trigger(w, (-.050, -.052), 1.1)
    w.move("trigger", "turn", (0, 1, 0), 0, 16, "pulled")
    w.spot("grip_r", (-.152, 0, -.038))
    w.spot("fist_r", (-.152, 0, -.038), 35, roll=30)
    w.spot("grip_l", (.232, 0, -.0345), under="pump")
    w.spot("muzzle", (.560, 0, 0))
    return w


def escopeta_doble():
    """The one from the farm: two old barrels, and tape where the stock once split."""
    w = Weapon()
    p = w.body
    slab(p, [(-.004, .0190), (-.004, -.0165), (.046, -.0165), (.056, -.024), (.050, -.040), (-.050, -.050), (-.108, -.046), (-.122, -.022), (-.104, -.002), (-.060, .012), (-.030, .0190)], .0470, "chrome_dk", .0055)
    sides(p, .0235, [(-.086, -.036), (-.020, -.040), (-.012, -.022), (-.030, -.008), (-.074, -.010), (-.092, -.022)], "steel_dk", .0008)
    sides(p, .0235, [(a - .052, b - .024) for a, b in ((-.013, 0), (0, -.0085), (.013, 0), (0, .0085))], "chrome_dk", .0015)
    p.box((.030, .0110, .0055), (-.046, 0, .0185), "iron", .0015, turn=Matrix.Rotation(.28, 3, "Y"))
    guard(p, [(-.012, -.046), (-.010, -.066), (-.024, -.080), (-.066, -.082), (-.082, -.070), (-.092, -.046)])
    wood = [(-.102, -.022, .0225, .0190), (-.140, -.032, .0180, .0160), (-.190, -.044, .0185, .0160), (-.240, -.058, .0280, .0185), (-.330, -.080, .0460, .0205), (-.420, -.098, .0600, .0215)]
    worn = {(1, TOP): "wood_lt", (1, RIGHT): "wood_lt", (1, LEFT): "wood_lt", (3, TOP): "wood_lt", (4, 2): "wood_lt", (4, BOTTOM): "wood_dk", (3, BOTTOM): "wood_dk"}
    limb(p, wood, "wood", colors=lambda i, j: worn.get((i, j)))
    limb(p, [(-.420, -.0980, .0605, .0220), (-.430, -.1000, .0590, .0205)], "iron")
    # Three turns of tape, none quite straight, and its loose end.
    for i, (x0, x1, c, grow) in enumerate(((-.204, -.232, "steel", .0028), (-.226, -.252, "chrome", .0040), (-.247, -.272, "steel", .0030))):
        def at(x):
            k = (x + .190) / (-.330 + .190)
            return -.044 - .036 * k, (.0205 + .0215 * k) + grow, .0172 + .0028 * k + grow
        (z0, h0, w0), (z1, h1, w1) = at(x0), at(x1)
        lean = (.004, -.003, .003)[i]
        q = Part()
        limb(q, [(x0, z0, h0, w0), (x1, z1, h1, w1)], c, colors=lambda _, j: "steel_dk" if j in (0, 6, 7) else None)
        for v in q.bm.verts:
            v.co.x += lean * (1 if v.co.z > -.06 else -1)
        p.add(q)
    slab(p, [(-.250, -.094), (-.232, -.090), (-.226, -.112), (-.232, -.108), (-.238, -.115), (-.246, -.110)], .0026, "steel", 0, -.016)

    # Both barrels and the wood under them tip down round a pin.
    barrels = w.part("barrels", (.038, 0, -.0260))
    for s in (-1, 1):
        y = s * .0142
        barrels.lathe([(.0165, 0), (.0165, .050), (.0145, .085), (.0140, .586)], 10, (0, y, .0010), "iron_lt", axis="X", colors=["iron_lt", "iron_lt", "iron_lt"], caps=(True, False))
        mouth(barrels, .596, .0148, .0102, .0010, y, "chrome_dk")
        flat(barrels, frame((0, y, .0010), (0, -1, 0), UP), disc(0, 0, .0125, 10), "yellow_dk", .0004)
        flat(barrels, frame((0, y, .0010), (0, -1, 0), UP), disc(0, 0, .0104, 10), "ink", .0008)
        for x, long, c in ((.300, .020, "tile_d"), (.452, .034, "wood"), (.390, .012, "tile_d")):
            sides(barrels, .0142 + .0141 * math.cos(math.pi / 10) - .0002, [(x, -.0028), (x + long, -.0024), (x + long * .8, .0044), (x + long * .2, .0040)], c, .0008, (s,))
    slab(barrels, [(.004, .0060), (.590, .0060), (.590, .0150), (.004, .0175)], .0080, "iron", 0)
    barrels.lathe([(.0042, 0), (.0042, .004), (0, .0060)], 6, (.584, 0, .0150), "yellow_lt", caps=(False, False))
    fore = [(.060, -.0220, .0120, .0220), (.072, -.0235, .0160, .0265), (.190, -.0215, .0150, .0265), (.262, -.0160, .0110, .0215), (.278, -.0130, .0060, .0130)]
    limb(barrels, fore, "wood", colors=lambda i, j: {(1, RIGHT): "wood_lt", (1, LEFT): "wood_lt", (1, 0): "wood_lt", (2, BOTTOM): "wood_dk"}.get((i, j)))
    w.move("barrels", "turn", (0, 1, 0), 0, 38, "the mouths tip down and the back opens, for loading")
    for s, name in ((-1, "hammer_r"), (1, "hammer_l")):
        q = w.part(name, (-.034, s * .0150, .0060))
        slab(q, [(-.028, .002), (-.010, .017), (-.008, .025), (-.022, .031), (-.040, .042), (-.047, .038), (-.038, .025), (-.042, .004)], .0085, "iron", .0012, s * .0150)
        w.move(name, "turn", (0, -1, 0), 0, 40, "back to cock it, forward when it fires")
    blade = trigger(w, (-.034, -.046), 1.0)
    trigger(w, (-.056, -.047), 1.0, p=blade)
    w.move("trigger", "turn", (0, 1, 0), 0, 14, "pulled; both blades are one part")
    w.spot("grip_r", (-.158, 0, -.036))
    w.spot("fist_r", (-.158, 0, -.036), 35, roll=30)
    w.spot("grip_l", (.165, 0, -.0220), under="barrels")
    w.spot("muzzle", (.596, 0, .0010), under="barrels")
    return w


# -- things to strike with --------------------------------------------------------
def bolillo():
    """Baton of the building guards, with its handle at the side and a leather loop."""
    w = Weapon()
    p = w.body
    profile = [(.0125, -.262), (.0185, -.256), (.0190, -.244), (.0146, -.236)]
    tones = ["plastic", "plastic_lt", "plastic"]
    for i in range(5):
        x = -.232 + i * .0190
        profile += [(.0146, x), (.0162, x + .0035), (.0162, x + .0125), (.0146, x + .0160)]
        tones += ["ink", "plastic", "plastic", "ink"]
    profile += [(.0165, -.134), (.0165, .118), (.0180, .121), (.0180, .137), (.0165, .140), (.0165, .286), (.0140, .298), (.0070, .304)]
    tones += ["ink", "rubber", "cart_green", "cart_green", "cart_green", "rubber", "plastic", "plastic"]
    p.lathe(profile, 8, (0, 0, 0), "rubber", axis="X", colors=tones)
    # Side handle, with a collar where it is screwed on.
    p.lathe([(.0215, -.018), (.0215, .018)], 8, (-.108, 0, 0), "plastic", axis="X")
    p.lathe([(.0120, .012), (.0135, .030), (.0150, .062), (.0135, .092), (.0185, .100), (.0190, .112), (.0130, .118)], 8, (-.108, 0, 0), "rubber", turn=Matrix.Rotation(math.pi, 3, "X"),
            colors=["plastic", "rubber", "rubber", "plastic", "plastic_lt", "plastic"])
    rod(p, [(-.250, .004, -.010), (-.276, .008, -.016), (-.300, .010, -.022), (-.340, .012, -.042), (-.376, .012, -.026), (-.374, .012, .010), (-.336, .012, .020), (-.300, .010, .004), (-.276, .008, .006), (-.254, .006, .008)], .0042, "wood_lt", 5)
    p.box((.014, .015, .040), (-.300, .010, -.010), "wood", .003, turn=Matrix.Rotation(.10, 3, "Y"))
    w.spot("grip_r", (-.190, 0, 0))
    w.spot("muzzle", (.290, 0, 0))
    return w


def martillo():
    """Claw hammer from any drawer, its handle dipped in red."""
    w = Weapon()
    p = w.body
    wood = [(-.172, 0, .0130, .0100), (-.164, 0, .0180, .0140), (-.120, 0, .0162, .0132), (-.060, .001, .0145, .0118), (-.040, .001, .0145, .0118), (.040, 0, .0120, .0095), (.112, 0, .0140, .0100), (.142, 0, .0135, .0095)]
    limb(p, wood, "plank", colors=lambda i, j: "canvas_red" if i < 3 else "canvas" if i == 3 else "plank_lt" if j == TOP else None)
    limb(p, [(-.1735, 0, .0110, .0085), (-.1715, 0, .0125, .0095)], "canvas_red")
    # Head: the face looks down, the claw up and back.
    slab(p, [(.102, -.020), (.140, -.020), (.142, .018), (.132, .026), (.104, .024)], .0300, "steel_dk", .0040)
    p.lathe([(.0125, .016), (.0125, .032), (.0180, .038), (.0180, .056), (.0160, .060)], 8, (.121, 0, 0), "steel_dk", turn=Matrix.Rotation(math.pi, 3, "X"),
            colors=["chrome_dk", "steel_dk", "steel_dk", "chrome"])
    flat(p, frame((.121, 0, -.060), (1, 0, 0), (0, -1, 0)), disc(0, 0, .0150, 8), "chrome", .0004)
    for s in (-1, 1):
        path = [(.120, .0070, .020), (.120, .0080, .042), (.110, .0098, .062), (.092, .0118, .080), (.076, .0130, .090)]
        size = [(.0135, .0068), (.0125, .0062), (.0100, .0052), (.0070, .0042), (.0025, .0030)]
        rings = []
        for i, (x, y, z) in enumerate(path):
            a, b = V(path[max(i - 1, 0)]), V(path[min(i + 1, len(path) - 1)])
            along = V((b.x - a.x, 0, b.z - a.z)).normalized()
            thick, wide = size[i]
            across = V((-along.z, 0, along.x))
            rings.append([V((x, s * y, z)) + across * thick * u + V((0, wide * v, 0)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        p.loft(rings, "steel_dk", colors=lambda i, j: "chrome" if i == 3 else "steel" if j == 0 else None)
    flat(p, frame((.142, 0, 0), (0, 1, 0), UP), rect(0, 0, .003, .022), "steel", .0006)
    w.spot("grip_r", (-.110, 0, 0))
    w.spot("muzzle", (.121, 0, -.060))
    return w


def tubo():
    """Length of water pipe with an elbow still screwed to it."""
    w = Weapon()
    p = w.body
    r, n = .0150, 10
    p.lathe([(.0100, -.246), (.0100, -.258), (.0128, -.258), (.0128, -.232), (r, -.229), (r, .196)], n, (0, 0, 0), "steel", axis="X",
            colors=["ink", "chrome_dk", "chrome_dk", "steel_dk", "steel"], caps=(True, False))
    for i in range(3):
        p.lathe([(.0142, -.254 + i * .0075), (.0142, -.2505 + i * .0075)], n, (0, 0, 0), "adobe_dk" if i == 1 else "steel_dk", axis="X")
    p.lathe([(.0156, .176), (.0156, .194)], n, (0, 0, 0), "canvas", axis="X")
    # The elbow and the stump of the next pipe.
    bend = [(.190, 0), (.216, 0), (.236, -.008), (.246, -.028), (.246, -.052)]
    ring = [(math.cos(math.tau * (i + .5) / n), math.sin(math.tau * (i + .5) / n)) for i in range(n)]
    p.sweep([(.0205 * a, .0205 * b) for a, b in ring], [(x, 0, z) for x, z in bend], "chrome_dk", up=(0, 1, 0))
    p.lathe([(.0245, .188), (.0245, .204)], n, (0, 0, 0), "steel_dk", axis="X")
    down = Matrix.Rotation(math.pi, 3, "X")
    p.lathe([(.0245, .042), (.0245, .058)], n, (.246, 0, 0), "steel_dk", turn=down)
    p.lathe([(.0145, .050), (.0145, .084), (.0110, .084), (.0105, .074), (0, .074)], n, (.246, 0, 0), "steel", turn=down, colors=["adobe_dk", "chrome_dk", "ink", "ink"], caps=(False, False))
    # Rust, where the zinc has gone.
    k = r * math.cos(math.pi / n)
    for x, long, c in ((-.060, .052, "adobe"), (-.044, .022, "adobe_dk"), (.090, .030, "adobe")):
        sides(p, k, [(x, -.0040), (x + long * .7, -.0044), (x + long, .0010), (x + long * .5, .0042), (x + long * .1, .0030)], c, .0010 if c == "adobe_dk" else .0006)
    w.spot("grip_r", (-.180, 0, 0))
    w.spot("muzzle", (.246, 0, -.040))
    return w


def pata_de_cabra():
    """Heavy wrecking bar: blue paint, bare steel where it bites."""
    w = Weapon()
    p = w.body
    hexagon = [(math.cos(math.tau * i / 6), math.sin(math.tau * i / 6)) for i in range(6)]
    p.sweep([(.0140 * a, .0140 * b) for a, b in hexagon], [(-.270, 0, 0), (-.258, 0, 0), (.236, 0, 0), (.272, 0, .010), (.306, 0, .006), (.328, 0, -.018), (.334, 0, -.046)], "blue_wood_lt", up=(0, 1, 0),
            scale=[.90, 1, 1, 1.04, 1.10, 1.10, 1.0])
    # Chisel at the back.
    limb(p, [(-.262, 0, .0125, .0130), (-.300, .004, .0085, .0165), (-.346, .014, .0020, .0190)], "steel_dk", colors=lambda i, j: "chrome" if i == 1 and j in (TOP, 2, 4) else None)
    # Two teeth with the notch for a nail between them.
    for s in (-1, 1):
        rings = []
        for x, z, h, y0, y1 in ((.334, -.040, .0120, .0000, .0140), (.332, -.064, .0090, .0012, .0175), (.322, -.088, .0055, .0055, .0200), (.306, -.108, .0015, .0085, .0195)):
            across = V((.96, 0, -.28)) * h
            rings.append([V((x, s * y0, z)) - across, V((x, s * y1, z)) - across, V((x, s * y1, z)) + across, V((x, s * y0, z)) + across])
        p.loft(rings, "steel_dk", colors=lambda i, j: "chrome" if i == 2 or j == 2 else None)
    # Chips in the paint.
    k = .0140 * math.cos(math.pi / 6)
    for x, long in ((-.190, .030), (-.020, .018), (.070, .040), (.180, .016)):
        for s in (-1, 1):
            place = frame((0, 0, 0), (1, 0, 0), UP) if s < 0 else frame((0, 0, 0), (-1, 0, 0), UP)
            flat(p, place @ Matrix.Translation((0, 0, k)), [(-s * u, v) for u, v in ((x, -.0030), (x + long, -.0020), (x + long * .7, .0040), (x + long * .15, .0030))][::-s], "steel_dk", .0006)
    w.spot("grip_r", (-.040, 0, 0))
    w.spot("grip_l", (-.040 - APART, 0, 0))
    w.spot("muzzle", (.310, 0, -.104))
    return w


def cauchera():
    """A forked branch, two strips of inner tube and a scrap of leather."""
    w = Weapon(BACK)
    p = w.body
    ring = lambda at, along, r, turned: [at + (V((1, 0, 0)) * math.cos(a) + V((1, 0, 0)).cross(along).normalized() * math.sin(a)) * r for a in (math.tau * (i + turned) / 7 for i in range(7))]

    def branch(path, sizes, colors):
        points = [V((x, y, z)) for x, y, z in path]
        rings = [ring(q, (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized(), sizes[i], .5) for i, q in enumerate(points)]
        p.loft(rings, "wood_lt", colors=colors)

    branch([(0, .004, -.112), (0, .004, -.106), (0, .003, -.060), (0, -.002, -.020), (0, 0, .006), (0, 0, .018)], [.0105, .0135, .0138, .0135, .0165, .0120], lambda i, j: "plank_lt" if i == 0 else "wood" if j in (2, 5) else None)
    for s in (-1, 1):
        branch([(0, 0, -.004), (0, s * .018, .016), (0, s * .036, .042), (0, s * .044, .074), (0, s * .046, .098), (0, s * .046, .102)], [.0125, .0120, .0108, .0100, .0098, .0070], lambda i, j: "plank_lt" if i == 4 else "wood" if (j + i) % 5 == 0 else None)
        # Tied on with a strip of the same rubber.
        p.lathe([(.0118, .078), (.0126, .080), (.0126, .090), (.0118, .092)], 7, (0, s * .045, 0), "canvas_red", colors=["bus_red_dk", "canvas_red", "bus_red_dk"])
    # Where a twig was cut, and a wrapping of cord for the hand.
    p.lathe([(.0070, 0), (.0058, .012)], 6, (0, .008, -.030), "wood_lt", turn=Matrix.Rotation(-1.0, 3, "X"), colors=["wood"])
    for i in range(4):
        p.lathe([(.0144, 0), (.0152, .003), (.0152, .006), (.0144, .009)], 7, (0, .0038 - i * .0002, -.092 + i * .0092), "canvas", colors=["shirt_dk", "canvas", "shirt_dk"])

    rubber = w.part("rubber", (.0100, 0, .085))
    for s in (-1, 1):
        path = [(.0135, s * .045, .078), (.0145, s * .0455, .100), (.0060, s * .046, .150), (.0030, s * .036, .200), (.0040, s * .020, .238)]
        rings = []
        for i, (x, y, z) in enumerate(path):
            a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
            along = V((0, b[1] - a[1], b[2] - a[2])).normalized()
            across = V((0, along.z, -along.y))
            rings.append([V((x, y, z)) + across * u + V((v, 0, 0)) for u, v in ((-.0060, -.0014), (.0060, -.0014), (.0060, .0014), (-.0060, .0014))])
        rubber.loft(rings, "plastic", colors=lambda i, j: "plastic_lt" if j == 2 else None)
    pouch = [(-.030, -.006), (-.022, -.015), (.022, -.015), (.030, -.006), (.030, .006), (.022, .015), (-.022, .015), (-.030, .006)]
    rubber.loft([[V((x, y * k, .246 + z * k)) for y, z in pouch] for x, k in ((.0010, .94), (.0040, 1), (.0080, .94))], "wood", colors=lambda i, j: "wood_lt")
    flat(rubber, frame((.0080, 0, .246), (0, 1, 0), UP), disc(0, 0, .0090, 7), "wood_dk", .0006)
    w.move("rubber", "turn", (0, -1, 0), 0, 180, "0 as on the floor, 90 drawn back towards the eye, 180 hanging; scale.z from 1 to 2 stretches it")
    w.spot("grip_r", (0, .003, -.062))
    w.spot("fist_r", (0, .003, -.062), 90)
    w.spot("muzzle", (0, 0, .092))
    return w


# -- ammunition -------------------------------------------------------------------
def carton(p, size, color, dark, lid=.62):
    """Open box of card with its lid thrown back. Returns the plane of its front."""
    wide, deep, high = size
    p.box((wide, deep, high), (0, 0, high / 2), color, .0025)
    p.box((wide - .007, deep - .007, .0020), (0, 0, high), "ink", 0)
    q = Part()
    q.box((wide, .0035, deep * lid), (0, 0, deep * lid / 2), color, 0)
    flat(q, frame((0, -.00175, deep * lid / 2), (1, 0, 0), UP), rect(0, 0, wide - .010, deep * lid - .010), dark, .0006)
    p.add(q, Matrix.Translation((0, deep / 2 - .002, high - .002)) @ turn(-24, "X"))
    return front(-deep / 2, high / 2)


def label(p, words, wide, place, color, weight=1.8, gap=1.5):
    """A word as wide as it is told to be."""
    cells = sum(kit.GLYPHS[c][0] + gap + weight for c in words) - gap
    text(p, words, wide / cells * (6 + weight), place, color, weight, gap, lift=.0012)


def box_of(rounds, size, color, dark, band, word, columns, lines, paint_round):
    w = Weapon(Matrix())
    p = w.body
    m = carton(p, size, color, dark)
    wide, deep, high = size
    flat(p, m, rect(0, 0, wide - .006, high * .74), band, .0006)
    if rounds == "cartucho":
        label(p, word, wide - .016, m @ Matrix.Translation((0, high * .15, 0)), "zocalo_red")
    else:
        label(p, "BALAS", wide * .62, m @ Matrix.Translation((-wide * .12, high * .12, 0)), color)
        label(p, word, wide * .62, m @ Matrix.Translation((-wide * .12, -high * .21, 0)), "ink")
    for i in range(columns):
        for j in range(lines):
            x, y = (i - (columns - 1) / 2) * (wide - .010) / columns, (j - (lines - 1) / 2) * (deep - .010) / lines
            paint_round(p, x, y, high, i * lines + j)
    return w, p, m


def drawn(p, m, u, v, k, brass, lead):
    """A round, drawn on the label."""
    flat(p, m, [(u - .0040 * k, v - .0120 * k), (u + .0040 * k, v - .0120 * k), (u + .0040 * k, v + .0020 * k), (u - .0040 * k, v + .0020 * k)], brass, .0012)
    flat(p, m, [(u - .0050 * k, v - .0130 * k), (u + .0050 * k, v - .0130 * k), (u + .0050 * k, v - .0108 * k), (u - .0050 * k, v - .0108 * k)], "wood_lt", .0016)
    flat(p, m, [(u - .0040 * k, v + .0028 * k), (u + .0040 * k, v + .0028 * k), (u + .0030 * k, v + .0085 * k), (u, v + .0120 * k), (u - .0030 * k, v + .0085 * k)], lead, .0012)


def balas_revolver():
    """Little red box, half used up."""
    def one(p, x, y, high, i):
        if i in (3, 7):
            return
        bullet(p, Matrix.Translation((x, y, high - .0140)), .0060, .0150, .0110, .0030, n=6)
    w, p, m = box_of("bala", (.084, .046, .044), "zocalo_red", "tile_d", "canvas", "REVÓLVER", 4, 2, one)
    drawn(p, m, .0310, 0, 1.12, "yellow_dk", "tile_b")
    return w


def balas_pistola():
    """The same, in the green of the police."""
    def one(p, x, y, high, i):
        if i in (8, 9, 5):
            return
        bullet(p, Matrix.Translation((x, y, high - .0150)), .0052, .0150, .0095, .0018, "yellow", "chrome_dk", 6)
    w, p, m = box_of("bala", (.084, .046, .044), "green_wood", "green_wood_dk", "canvas", "PISTOLA", 5, 2, one)
    drawn(p, m, .0310, 0, 1.12, "yellow", "chrome_dk")
    return w


def cartuchos():
    """A box of red cartridges; two are gone."""
    def one(p, x, y, high, i):
        if i in (5, 7):
            return
        shell(p, Matrix.Translation((x, y, high + .0100)) @ turn(180, "X") @ Matrix.Translation((0, 0, -.0100)), .0098, .040, 8)
    w, p, m = box_of("cartucho", (.112, .062, .062), "yellow", "yellow_dk", "canvas", "CARTUCHOS", 4, 2, one)
    flat(p, m, rect(0, -.0125, .092, .0165), "zocalo_red", .0012)
    for i in range(5):
        u = -.036 + i * .018
        flat(p, m, rect(u + .0020, -.0125, .0095, .0095), "canvas_red" if i < 3 else "tile_d", .0018)
        flat(p, m, rect(u - .0045, -.0125, .0035, .0110), "yellow_lt" if i < 3 else "wood_lt", .0018)
    return w


def bala_suelta():
    """One round lying down, its nose towards +X."""
    w = Weapon(Matrix())
    bullet(w.body, turn(90, "Y"), .0070, .0190, .0130, .0030, n=10)
    return w


def cartucho_suelto():
    w = Weapon(Matrix())
    shell(w.body, turn(90, "Y"), .0115, .066, 12)
    return w


# Rows as they stand in the file: depth, width of the row, items.
ROWS = (
    (.62, 2.40, ("escopeta_celador", "escopeta_doble")),
    (.22, 2.00, ("bolillo", "tubo", "pata_de_cabra")),
    (-.12, 1.30, ("martillo", "cauchera", "revolver", "pistola")),
    (-.42, .90, ("balas_revolver", "balas_pistola", "cartuchos", "bala_suelta", "cartucho_suelto")),
)
NAMES = [name for _, _, names in ROWS for name in names]


# -- assembly ---------------------------------------------------------------------
def seen(v):
    """A direction or a point of Blender as three.js has it."""
    return tuple(round(c, 4) + 0.0 for c in (v[0], v[2], -v[1]))


def lay(name, w):
    """Put a weapon down and make its nodes. Returns them all, the root first."""
    parts = {"": (w.body, V(), None), **w.parts}
    corners = [w.lies @ v.co for p, _, _ in parts.values() for f in p.bm.faces for v in f.verts]
    low, high = [min(c[i] for c in corners) for i in range(3)], [max(c[i] for c in corners) for i in range(3)]
    place = Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2])) @ w.lies
    objects, origins = {}, {}
    for key, (p, pivot, under) in parts.items():
        kit.bmesh.ops.transform(p.bm, matrix=place, verts=p.bm.verts[:])
        origins[key] = place @ pivot if key else V()
        obj = p.finish(f"{name}_{key}" if key else name, at=origins[key] if key else None)
        if key:
            obj.parent = objects[under or ""]
            obj.location = origins[key] - origins[under or ""]
        objects[key] = obj
    turned = w.lies.to_3x3().to_4x4()
    for key, (at, pitch, roll, under) in w.spots.items():
        obj = kit.empty(f"{name}_{key}")
        obj.empty_display_type, obj.empty_display_size = "ARROWS", .05
        obj.parent = objects[under or ""]
        obj.matrix_local = Matrix.Translation(place @ at - origins[under or ""]) @ turned @ turn(-pitch, "Y") @ turn(roll, "X")
        objects[key] = obj
        print("SPOT %-28s under %-26s at %s" % (obj.name, obj.parent.name, seen(place @ at)))
    for key, how, axis, a, b, words in w.moves:
        axis = turned @ axis
        print("MOVE %-28s under %-20s %-5s axis %s  %s to %s %s  origin %s  %s" % (f"{name}_{key}", objects[key].parent.name, how, seen(axis), a, b, "deg" if how == "turn" else "m", seen(origins[key]), words))
    return list(objects.values())


def build():
    objetos.colours()
    objects, roots = [], []
    for depth, span, names in ROWS:
        row = []
        for name in names:
            family = lay(name, globals()[name]())
            objects += family
            bpy.context.view_layer.update()
            xs = [(o.matrix_world @ v.co).x for o in family if o.type == "MESH" for v in o.data.vertices]
            row.append((family[0], max(xs) - min(xs)))
        gap, x = (span - sum(width for _, width in row)) / (len(row) - 1), -span / 2
        for obj, width in row:
            obj.location = (x + width / 2, depth, 0)
            x += width + gap
        roots += [obj for obj, _ in row]
    return objects, roots


# -- pictures -----------------------------------------------------------------------
def imported():
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, "armas.glb"))
    bpy.context.view_layer.update()
    return {name: bpy.data.objects[name] for name in NAMES}


def held(roots):
    """Stand them as in the hand: back from how they lie, hung up before a wall."""
    rows = ((1.42, ("escopeta_celador",)), (1.10, ("escopeta_doble",)), (.80, ("pata_de_cabra", "tubo")), (.52, ("bolillo", "martillo")), (.20, ("revolver", "pistola", "cauchera")))
    spread = {1: (0,), 2: (-.36, .36), 3: (-.40, 0, .40)}
    for name in NAMES:
        for o in [roots[name], *roots[name].children_recursive]:
            o.hide_render = not any(name in names for _, names in rows)
    for z, names in rows:
        for name, x in zip(names, spread[len(names)]):
            o = roots[name]
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = (BACK if name == "cauchera" else SIDE).inverted().to_quaternion()
            o.location = (x, 0, z)


# Every part at the end of its range: turn in degrees about an axis of Blender, or shift.
OPEN = (("revolver_hammer", "Z", 42), ("revolver_trigger", "Z", -18), ("revolver_crane", "X", -105), ("escopeta_doble_barrels", "Z", -38), ("escopeta_doble_hammer_r", "Z", 40), ("escopeta_doble_hammer_l", "Z", 40), ("cauchera_rubber", "X", -90),
        ("pistola_slide", None, (-.036, 0, 0)), ("escopeta_celador_pump", None, (-.095, 0, 0)), ("pistola_magazine", None, (-.0195, -.0672, 0)))


def sheet(folder, wanted):
    roots = imported()
    kit.stage(sun_turn=(48, 0, 30))
    bpy.data.objects["sun"].data.energy = 4.2
    for which in wanted:
        path = os.path.join(folder, f"armas_{which}.png")
        if which == "floor":
            kit.shoot(path, (0, -3.0, 2.55), (0, .10, 0), 61, (1600, 1000), 40)
        elif which == "ammo":
            kit.shoot(path, (.02, -1.42, .58), (.02, -.40, .03), 62, (1600, 560), 40)
        elif which == "small":
            kit.shoot(path, (0, -1.55, 1.25), (0, -.10, 0), 50, (1600, 620), 40)
        else:
            held(roots)
            if which == "open":
                for name, axis, by in OPEN:
                    o = bpy.data.objects[name]
                    o.rotation_mode = "QUATERNION"
                    o.matrix_basis = o.matrix_basis @ (turn(by, axis) if axis else Matrix.Translation(by))
            eye = {"side": (0, -7, .86), "quarter": (2.6, -4.6, 2.3), "open": (-2.9, 4.6, 2.2), "behind": (-2.6, 4.6, 2.3)}[which]
            kit.shoot(path, eye, (0, 0, .84), {"side": 130}.get(which, 104), (1500, 1300), 40)
        print("SHEET", path)


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["sheet"]:
        sheet(wanted[1], wanted[2:])
    else:
        objects, roots = build()
        print("STATS", kit.stats(objects))
        for root in roots:
            family = [root, *root.children_recursive]
            tris, size, low = kit.stats(family)
            print("STATS %-18s %5d  %s  floor %s" % (root.name, tris, size, low))
        kit.save_blend("armas")
        path = kit.export("armas", objects)
        print("EXPORT", path, os.path.getsize(path))
