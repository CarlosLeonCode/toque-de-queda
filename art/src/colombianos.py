"""What makes the game Colombian: the pan, the radio with its cassettes, what goes
into the pot and what comes out of it.

Same rules as objetos.py: one object per item, origin at the centre of its base,
real size with slightly thick shapes, labels turned to -Y. The cassette door is a
child of the radio with its origin on the hinge: turning it about X opens it.
The build prints where to hold the pan, measured from its origin.

Run: Blender --background --factory-startup --python colombianos.py [-- look DIR MODE ITEM... | -- preview]
MODE is close, far (from 1.5 m) or icon (128 px); the pictures show the exported GLB.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
import objetos
from kit import GLASS, Part, frame, text
from objetos import UP, disc, flat, front, rect, rod, round_text, settle, turn, wrap

V = Vector
C = objetos.C
kit.GLYPHS["B"] = (4, [[(0, 0), (0, 6), (4 - C, 6), (4, 6 - C), (4, 3 + C), (4 - C, 3), (4, 3 - C), (4, C), (4 - C, 0), (0, 0)], [(0, 3), (4 - C, 3)]])


# -- helpers ------------------------------------------------------------------
def at(x=0, y=0, z=0, spin=0, tilt=0, lean=0):
    """Place a thing: turned about Z, then tipped about its own X and Y."""
    return Matrix.Translation((x, y, z)) @ turn(spin) @ turn(tilt, "X") @ turn(lean, "Y")


def put(p, make, place, *rest, **more):
    """Build something in its own space and set it down in another."""
    q = Part()
    make(q, *rest, **more)
    return p.add(q, place)


def scrawl(p, words, width, height, place, color, seed, weight=1.5, gap=1.4):
    """Hand lettering: no two letters stand quite alike. Fills `width` if `height` lets it."""
    rng = random.Random(seed)
    cells = sum(kit.GLYPHS[c][0] + gap + weight for c in words) - gap
    unit = min(height / (6 + weight), width / cells)
    x = -cells * unit / 2 + weight * unit / 2
    for n, char in enumerate(words):
        advance, strokes = kit.GLYPHS[char]
        lean, size = math.radians(rng.uniform(-5, 5)), rng.uniform(.93, 1.07)
        hop, shift = rng.uniform(-.35, .35), {}
        for index, stroke in enumerate(strokes):
            points = [tuple(a + b for a, b in zip(q, shift.setdefault(q, (rng.uniform(-.22, .22), rng.uniform(-.22, .22))))) for q in stroke]
            for quad in kit._stroke(points, weight * rng.uniform(.44, .56)):
                spots = []
                for q in quad:
                    u, v = (q.x - advance / 2) * size, (q.y - 3) * size
                    u, v = u * math.cos(lean) - v * math.sin(lean), u * math.sin(lean) + v * math.cos(lean) + hop
                    spots.append(place @ V((x + (u + advance / 2) * unit, v * unit, .0012 + index * .0004)))
                p.face(spots, color)
        x += (advance + gap + weight) * unit


def ring(outline, z, k=1.0, wobble=None, amount=0.0):
    return [V((x * k, y * k, z + (wobble.uniform(-amount, amount) if wobble else 0))) for x, y in outline]


def blob(rng, r, n, rough=.12, squash=1.0):
    """Irregular round outline."""
    return [(r * k * math.cos(math.tau * i / n), r * k * squash * math.sin(math.tau * i / n)) for i in range(n) for k in (1 + rng.uniform(-rough, rough),)]


# -- the pan --------------------------------------------------------------------
GRIP = V((.300, 0, .0575))          # from the centre of the pan
PAN_FLOOR = .0095


def skillet(p):
    """Cast iron, its long handle towards +X."""
    n = 16
    faces = p.lathe([(.099, 0), (.105, .004), (.127, .043), (.133, .046), (.133, .052), (.125, .052), (.121, .047), (.104, .0125), (.098, PAN_FLOOR), (0, PAN_FLOOR)], n, (0, 0, 0), "iron",
                    colors=["iron", "iron", "iron_lt", "iron_lt", "plastic_lt", "plastic", "plastic", "plastic", "iron_lt"], caps=(True, False))
    # A lip on each side to pour the fat.
    for v in {v for f in faces for v in f.verts}:
        if v.co.z > .042 and abs(v.co.x) < .03:
            v.co.y *= 1.07
            v.co.z -= .003
    sections = [(.118, .030, .034, .010), (.136, .024, .041, .009), (.165, .0135, .049, .0075), (.215, .0125, .0535, .0080), (.300, .0160, .0575, .0090), (.352, .0175, .0600, .0085), (.366, .0130, .0605, .0065)]
    bar = p.loft([[V((x, y * w, z + h * t)) for y, h in ((-1, -.4), (-.6, -1), (.6, -1), (1, -.4), (1, .4), (.55, 1), (-.55, 1), (-1, .4))] for x, w, z, t in sections], "iron",
                 colors=lambda i, j: "iron_lt" if j in (4, 6) else None)
    top = frame((.262, 0, .0650), (1, 0, .055), (0, 1, 0))
    flat(p, top, [(-.060, -.0030), (.060, -.0050), (.066, 0), (.060, .0050), (-.060, .0030)], "ink", .0018)
    rod(p, [(.381 + .0185 * math.cos(math.tau * i / 9), .0165 * math.sin(math.tau * i / 9), .0608) for i in range(9)], .0062, "iron", 5, closed=True)
    return bar


def fried(p, seed, r=.046, yolk=.0175):
    """Fried egg with a lacy brown edge, lying on z = 0."""
    rng = random.Random(seed)
    edge = blob(rng, r, 11, .13)
    p.loft([ring(edge, 0), ring(edge, .0028, .97), ring(edge, .0050, .80), ring(edge, .0062, .42)], "plate", colors=lambda i, j: "arepa" if i == 0 else None)
    x, y = rng.uniform(-.1, .1) * r, rng.uniform(-.1, .1) * r
    p.lathe([(yolk, .004), (yolk * .93, .0105), (yolk * .55, .0165), (0, .0180)], 9, (x, y, 0), "yellow", colors=["yellow_dk", "yellow", "yellow_lt"], caps=(False, False))


def sarten():
    p = Part()
    skillet(p)
    return p


def sarten_huevos():
    p = Part()
    skillet(p)
    put(p, fried, at(-.036, -.026, PAN_FLOOR + .0004), 3, .052, .0215)
    put(p, fried, at(.038, .036, PAN_FLOOR + .0010, 40), 8, .048, .0205)
    return p


# -- music ----------------------------------------------------------------------
DOOR = (.066, -.0440, .0290)       # hinge of the cassette door
DOOR_SIZE = (.118, .076)


def radio_portatil():
    """Portable cassette player: one big speaker, a dial and its aerial up."""
    p = Part()
    w, d, h = .310, .088, .176
    p.box((w, d, h), (0, 0, h / 2 + .006), "canvas_red", .012)
    face = [f for f in p.bm.faces if f.calc_center_median().y < -d / 2 + .0005]
    x, _, z = DOOR
    a, b = DOOR_SIZE[0] / 2 - .003, DOOR_SIZE[1]
    well = p.cut(face, [(x - a, z + .003), (x + a, z + .003), (x + a, z + b - .003), (x - a, z + b - .003)], "Y")
    p.sink(well, (0, .024, 0), "ink")
    p.paint([f for f in p.bm.faces if abs(f.calc_center_median().y + d / 2 - .024) < 1e-4], "ink")
    for s in (-1, 1):
        p.lathe([(.0052, 0), (.0040, .012)], 6, (x + s * .021, -d / 2 + .0235, z + .040), "canvas", turn=Matrix.Rotation(math.pi / 2, 3, "X"))
    m = front(-d / 2, 0)
    # Speaker: chrome ring, dark cone and a slatted grille.
    c = V((-.082, -d / 2, .094))
    p.lathe([(.064, 0), (.064, .007), (.056, .010), (.053, .003), (0, .003)], 16, c, "chrome", turn=Matrix.Rotation(math.pi / 2, 3, "X"), colors=["chrome_dk", "chrome", "chrome_dk", "ink"], caps=(False, False))
    for i in range(-3, 4):
        v = i * .0145
        half = math.sqrt(.054 ** 2 - v * v)
        p.box((half * 2, .004, .0052), (c.x, c.y - .0070, c.z + v), "chrome", 0)
    p.box((.017, .005, .017), (c.x, c.y - .0095, c.z), "canvas_red", 0, turn=Matrix.Rotation(math.pi / 4, 3, "Y"))
    # Dial with its needle, and the row of keys.
    flat(p, m, rect(.066, .1345, .134, .033), "plastic", .0008)
    flat(p, m, rect(.050, .1345, .090, .023), "canvas", .0016)
    for i in range(9):
        flat(p, m, rect(.012 + i * .0095, .1290 + (.0015 if i % 2 == 0 else 0), .0016, .009 if i % 2 == 0 else .006), "ink", .0022)
    flat(p, m, rect(.059, .1345, .0030, .023), "bus_red", .0028)
    p.lathe([(.0125, 0), (.0125, .010), (.0095, .013)], 10, (.115, -d / 2, .1345), "chrome", turn=Matrix.Rotation(math.pi / 2, 3, "X"), colors=["chrome_dk", "chrome"])
    p.box((.0030, .003, .011), (.115, -d / 2 - .0125, .139), "ink", 0)
    for i, c in enumerate(("canvas", "canvas", "canvas", "canvas", "yellow_lt")):
        p.box((.0170, .020, .010), (.026 + i * .0200, -.024, h + .010), c, .0025)
    # Carrying handle, feet and aerial.
    p.sweep([(-.013, -.006), (.013, -.006), (.013, .006), (-.013, .006)], [(-.126, .012, h - .004), (-.126, .012, h + .040), (-.108, .012, h + .056), (.108, .012, h + .056), (.126, .012, h + .040), (.126, .012, h - .004)], "plastic", up=(0, 1, 0))
    for s in (-1, 1):
        p.box((.040, .070, .008), (s * .110, 0, .004), "plastic", 0)
    foot, way = V((.140, .032, h + .002)), V((-.40, .06, 1)).normalized()
    p.lathe([(.0070, -.004), (.0070, .010)], 6, foot, "plastic")
    rod(p, [foot + way * .006, foot + way * .105], .0032, "chrome", 5)
    rod(p, [foot + way * .105, foot + way * .200], .0022, "chrome", 5)
    p.lathe([(0, 0), (.0048, .003), (.0048, .009), (0, .012)], 6, foot + way * .196, "chrome_dk", caps=(False, False), turn=way.to_track_quat("Z", "Y").to_matrix())
    return p


def radio_portatil_puerta():
    """The cassette door, standing on its hinge."""
    p = Part()
    w, h = DOOR_SIZE
    for size, spot in (((w, .0070, .014), (0, 0, .007)), ((w, .0070, .012), (0, 0, h - .006)), ((.014, .0070, h - .026), (-w / 2 + .007, 0, h / 2 + .001)), ((.014, .0070, h - .026), (w / 2 - .007, 0, h / 2 + .001))):
        p.box(size, spot, "chrome", 0)
    p.box((w - .028, .0024, h - .026), (0, .0010, h / 2 + .001), "glass", 0, slot=GLASS)
    flat(p, front(-.0035, h - .006), [(-.006, -.003), (.006, -.003), (0, .003)], "ink", .0006)
    return p


def cassette(words, shell, dark, label, ink, band, seed):
    """Upright cassette with a strip of paper lettered by hand."""
    p = Part()
    w, d, h = .104, .0130, .067
    p.box((w, d, h), (0, 0, h / 2), shell, .0028)
    p.loft([[V((x, y, z)) for x, z in ((-.036, 0), (.036, 0), (.031, .0145), (-.031, .0145))] for y in (-d / 2 - .0024, d / 2 + .0024)], dark)
    for s in (-1, 1):
        for x in (-.022, .022):
            flat(p, frame((x, s * (d / 2 + .0024), .0065), (-s, 0, 0), UP), disc(0, 0, .0024, 6), "ink", .0004)
    m = front(-d / 2, 0)
    flat(p, m, rect(0, .0395, .094, .0460), label, .0005)
    flat(p, m, rect(0, .0265, .094, .0200), band, .0010)
    # Window, the two hubs and the wound tape behind it.
    flat(p, m, [(-.031, .0180), (.031, .0180), (.034, .0210), (.034, .0320), (.031, .0350), (-.031, .0350), (-.034, .0320), (-.034, .0210)], dark, .0016)
    flat(p, m, rect(0, .0265, .0225, .0110), "wood_dk", .0022)
    flat(p, m, rect(.0055, .0265, .0070, .0110), "glass_lt", .0028)
    for s in (-1, 1):
        q = m @ Matrix.Translation((s * .0215, .0265, 0))
        flat(p, q, disc(0, 0, .0072, 10), "plate", .0024)
        flat(p, q, disc(0, 0, .0046, 6), "ink", .0030)
        for i in range(3):
            flat(p, q @ turn(i * 120 + 20), rect(.0036, 0, .0022, .0014), "plate", .0036)
    scrawl(p, words, .086, .0180, m @ Matrix.Translation((0, .0498, .0001)), ink, seed, 1.6, 1.3)
    # Plain back label.
    flat(p, frame((0, d / 2, .0395), (-1, 0, 0), UP), rect(0, 0, .094, .0460), label, .0005)
    flat(p, frame((0, d / 2, .0265), (-1, 0, 0), UP), rect(0, 0, .068, .0170), dark, .0012)
    return p


def casete_salsa():
    return cassette("SALSA", "canvas_red", "zocalo_red", "canvas", "canvas_red", "yellow_lt", 5)


def casete_vallenato():
    return cassette("VALLENATO", "yellow", "yellow_dk", "canvas", "zocalo_green", "cart_green", 11)


def casete_cumbia():
    return cassette("CUMBIA", "wall_blue", "blue_wood_dk", "canvas", "zocalo_blue", "flower_pink", 21)


# -- what goes into the pot --------------------------------------------------------
def huevos():
    """Half a tray: fifteen places, two of them already used."""
    p = Part()
    step, cols, rows = .045, 5, 3
    w, d = step * cols, step * rows
    # Pulp tray with scalloped sides.
    outline = []
    for (ax, ay), (bx, by), count in (((-w / 2, -d / 2), (w / 2, -d / 2), cols), ((w / 2, -d / 2), (w / 2, d / 2), rows), ((w / 2, d / 2), (-w / 2, d / 2), cols), ((-w / 2, d / 2), (-w / 2, -d / 2), rows)):
        nx, ny = (by - ay), -(bx - ax)
        length = math.hypot(nx, ny)
        for i in range(count):
            for t, out in ((i / count, -.004), ((i + .5) / count, .005)):
                outline.append((ax + (bx - ax) * t + nx / length * out, ay + (by - ay) * t + ny / length * out))
    p.loft([ring(outline, 0, .93), ring(outline, .025, 1.01), ring(outline, .027, .97), ring(outline, .019, .93)], "stone", colors=lambda i, j: ("stone", "stone_lt", "stone_dk")[i])
    for i in range(1, cols):
        for j in range(1, rows):
            p.lathe([(.0125, .017), (.0050, .037)], 4, (-w / 2 + i * step, -d / 2 + j * step, 0), "stone_lt", phase=0)
    rng = random.Random(2)
    for i in range(cols):
        for j in range(rows):
            x, y = -w / 2 + (i + .5) * step, -d / 2 + (j + .5) * step
            if (i, j) in ((3, 0), (0, 2)):
                p.lathe([(.0190, .0200), (.0110, .0192)], 6, (x, y, 0), "stone_dk", colors=["joint"], caps=(False, True))
                continue
            p.lathe([(.0205, .023), (.0198, .038), (.0135, .0515), (.0055, .0575)], 6, (x, y, 0), rng.choice(("arepa", "plank_lt", "plank_lt", "plank_lt")), phase=rng.random(), caps=(False, True))
    return p


def leche_polvo():
    """Big tin of powdered milk with a plastic lid and a cow that nobody owns."""
    p = Part()
    r, h, n = .056, .148, 12
    k = r * math.cos(math.pi / n)
    p.lathe([(r * .95, 0), (r, .004), (r, h - .016), (r * 1.05, h - .015), (r * 1.05, h - .003), (r * .97, h), (r * .80, h - .002), (0, h - .002)], n, (0, 0, 0), "plate",
            colors=["steel_dk", "plate", "wall_blue", "wall_blue", "blue_wood_lt", "wall_blue", "blue_wood_lt"], caps=(True, False))
    wrap(p, k, .008, .046, -6, 6, n, "wall_blue")
    wrap(p, k, .046, .050, -6, 6, n, "yellow_lt", .0016)
    round_text(p, "EHCEL", .0200, r, .1165, "zocalo_blue", 1.8, 1.4)
    round_text(p, "EN POLVO", .0125, r, .0270, "canvas", 1.6, 1.4, .0026)
    # The cow looks out over the band.
    m = front(-k - .0016, .0745)
    for s in (-1, 1):
        flat(p, m, [(s * u, v) for u, v in ((.010, .012), (.019, .019), (.022, .012), (.014, .005))][::s], "ink", .0004)
        flat(p, m, [(s * u, v) for u, v in ((.004, .017), (.009, .015), (.0095, .0235))][::s], "arepa_dk", .0002)
    flat(p, m, [(-.0085, -.010), (.0085, -.010), (.0125, .006), (.0095, .0170), (-.0095, .0170), (-.0125, .006)], "chrome", .0010)
    flat(p, m, [(-.0075, -.010), (.0075, -.010), (.0112, .006), (.0085, .0160), (-.0085, .0160), (-.0112, .006)], "canvas", .0016)
    flat(p, m, [(.0010, .0160), (.0085, .0160), (.0112, .006), (.0085, .0000), (.0025, .0030)], "ink", .0022)
    flat(p, m, [(-.0105, -.0190), (.0105, -.0190), (.0135, -.0125), (.0095, -.0050), (-.0095, -.0050), (-.0135, -.0125)], "flower_pink", .0028)
    for s in (-1, 1):
        flat(p, m, rect(s * .0050, -.0120, .0026, .0040), "knit_dk", .0034)
        flat(p, m, rect(s * .0060, .0060, .0032, .0046), "ink" if s < 0 else "canvas", .0030)
    return p


def sprig(p, r, color):
    """Three-lobed leaf, a little domed and closed below."""
    edge = [V((-.12, 0, 0)), V((.10, -.55, 0)), V((.42, -.78, 0)), V((.52, -.30, 0)), V((1, -.22, 0)), V((1, .22, 0)), V((.52, .30, 0)), V((.42, .78, 0)), V((.10, .55, 0))]
    verts, peak = [p.bm.verts.new(q * r) for q in edge], p.bm.verts.new((.36 * r, 0, .30 * r))
    faces = [p.bm.faces.new([a, b, peak]) for a, b in zip(verts, verts[1:] + verts[:1])]
    p.paint(faces, color)
    p.paint([p.bm.faces.new(verts[::-1])], color)


def cilantro():
    """Bunch tied with string, lying down, leaves towards +X."""
    p = Part()
    rng = random.Random(7)
    knot = V((-.030, 0, .017))
    for i in range(13):
        a = math.tau * i / 13 * 2.4
        k = math.sqrt((i + .5) / 13)
        side = V((0, math.cos(a), math.sin(a) * .85))
        start = V((-.135 + rng.uniform(-.010, .012), 0, .016)) + side * k * .021
        start.z = max(.0030, start.z)
        end = V((.045 + rng.uniform(0, .03), 0, .030)) + side * k * .040
        end.z = max(.006, end.z)
        rod(p, [start, knot + side * k * .011, end], .0028, ("hill_e", "leaf", "hill_c")[i % 3], 3)
    p.lathe([(.0165, -.007), (.0180, -.003), (.0180, .003), (.0165, .007)], 8, knot, "canvas_red", axis="X", colors=["zocalo_red", "canvas_red", "zocalo_red"])
    p.lathe([(0, -.050), (.030, -.030), (.034, .012), (0, .048)], 6, (.074, 0, .036), "hill_d", axis="X", caps=(False, False))
    # Leaves cover an egg-shaped bush, each one facing away from its middle.
    middle = V((.074, 0, .036))
    count = 37
    for i in range(count):
        z = 1 - (i + .5) / count * 1.62
        a = i * 2.39996
        way = V((math.sqrt(max(0, 1 - z * z)) * math.cos(a), math.sqrt(max(0, 1 - z * z)) * math.sin(a), z))
        spot = middle + V((way.x * .062, way.y * .052, way.z * .036)) * rng.uniform(.90, 1.08)
        spot.z = max(.005, spot.z)
        ahead = (V((1.0, way.y * .9, .25)) + way * .4).normalized()
        side = way.cross(ahead).normalized()
        ahead = side.cross(way).normalized()
        m = Matrix((ahead, side, way)).transposed().to_4x4()
        q = Part()
        sprig(q, rng.uniform(.027, .033), ("cart_green", "hill_a", "hill_c", "cart_green", "hill_b")[i % 5])
        p.add(q, Matrix.Translation(spot) @ m @ turn(rng.uniform(-35, 35)) @ turn(rng.uniform(0, 18), "Y"))
    return p


def platano():
    """Plantain, angular and long-necked, so ripe that it has gone black in patches."""
    p = Part()
    path, sizes = [], []
    for t, k in ((-.05, .30), (.03, .34), (.10, .42), (.21, .86), (.36, 1.02), (.52, 1.08), (.68, 1.02), (.83, .80), (.94, .36), (1.0, .24)):
        a = math.radians(-31 + 62 * t)
        path.append(V((.270 * math.sin(a), -.270 * math.cos(a) + .25, .0245 + .016 * abs(2 * t - 1) ** 2)))
        sizes.append(k)
    five = [(math.cos(math.tau * i / 5 + .3) * .0265, math.sin(math.tau * i / 5 + .3) * .0265) for i in range(5)]
    faces = [f for f in p.sweep(five, path, "yellow", up=(0, 0, 1), scale=sizes) if f.is_valid]
    p.bm.normal_update()
    low, high = path[1].x, path[-2].x
    for f in faces:
        x = f.calc_center_median().x
        if x < low or x > high:
            p.paint([f], "wool_dk")
        elif x < path[2].x + .004:
            p.paint([f], "yellow_dk")
        elif f.normal.z > .55:
            p.paint([f], "yellow_lt")
    # Long bruises follow the ridges; small ones fall anywhere.
    rng = random.Random(15)
    for f in [f for f in faces if f.calc_area() > 3e-4 and f.normal.z > -.35]:
        a, b = f.verts[1].co - f.verts[0].co, f.verts[-1].co - f.verts[0].co
        if abs(a.x) < abs(b.x):
            a, b = b, a
        for n in range(2):
            spot = f.verts[0].co + a * rng.uniform(.25, .75) + b * rng.uniform(.25, .75)
            q = frame(spot, a, b)
            if q.col[2].xyz.dot(f.normal) < 0:
                q = frame(spot, b, a) @ turn(90)
            size, long = (rng.uniform(.0042, .0060), 2.5) if n == 0 else (rng.uniform(.0025, .0040), 1.2)
            flat(p, q @ turn(rng.uniform(-14, 14)), [(c * long, s) for c, s in blob(rng, size, 7, .28)], "wool_dk", .0007)
    return p


def crackling(p, teeth, sweep, inner, reach, thick, seed=1):
    """Strip of fried pork belly, curled round its rind, the meat cut into teeth.

    It lies on z = 0 round the origin and opens towards -Y.
    """
    rng = random.Random(seed)
    a0 = math.radians(90 - sweep / 2)
    spot = lambda a, r, z: V((r * math.cos(a), r * math.sin(a), z))
    each = math.radians(sweep) / teeth
    rind = []
    for i in range(teeth + 1):
        a = a0 + each * i
        rind.append([spot(a, inner - .007, thick * .10), spot(a, inner + .004, 0), spot(a, inner + .004, thick * .92), spot(a, inner - .007, thick * .80)])
    p.loft(rind, "gas_dk", colors=lambda i, j: "tile_b" if j in (2, 3) else None)
    for i in range(teeth):
        a, out, high = a0 + each * (i + .5), reach * rng.uniform(.90, 1.08), thick * rng.uniform(.92, 1.10)
        lean = rng.uniform(-.05, .05)
        rings = []
        for r, half, z0, z1 in ((inner, .47, .04, .90), (inner + out * .24, .45, .02, .98), (inner + out * .46, .37, .0, 1.02), (inner + out * .88, .33, .02, .96), (inner + out, .20, .18, .74)):
            h, b = each * half * (inner + out * .30) / r, a + lean * (r - inner) / out
            rings.append([spot(b - h, r, high * z0), spot(b + h, r, high * z0), spot(b + h, r, high * z1), spot(b - h, r, high * z1)])
        meat = ("tile_a", "adobe_dk", "tile_b")[i % 3]
        p.loft(rings, meat, colors=lambda i, j: ("arepa", "arepa_dk", meat, "arepa_dk")[i])


def chicharron():
    """One strip on a sheet of butcher's paper, its edges still folded up."""
    p = Part()
    rng = random.Random(3)
    cols, rows = (-.130, -.098, 0, .098, .128), (-.092, -.066, .070, .096)
    grid = []
    for j, y in enumerate(rows):
        line = []
        for i, x in enumerate(cols):
            rim = (i in (0, 4)) + (j in (0, 3))
            line.append(V((x + rng.uniform(-.006, .006), y + rng.uniform(-.005, .005), .0012 + rim * rng.uniform(.013, .024))))
        grid.append(line)
    sheet = p.loft(grid, "paper", closed=False, colors=lambda j, i: "wall_white_dk" if i in (0, 3) or j in (0, 2) else None)
    p.bm.normal_update()
    if sheet[0].normal.z < 0:
        bmesh.ops.reverse_faces(p.bm, faces=sheet)
    under = {}
    for f in sheet:
        p.paint([p.bm.faces.new([under.setdefault(v, p.bm.verts.new(v.co - V((0, 0, .0012)))) for v in reversed(f.verts)])], "wall_white_dk")
    # Grease comes through the paper.
    flat(p, Matrix.Translation((.004, .004, .0012)), [(x * 1.35, y) for x, y in blob(rng, .062, 11, .12)], "cover", .0005)
    put(p, crackling, at(0, -.024, .0022), 8, 205, .036, .056, .030, 5)
    return p


def palo_escoba():
    """Broomstick in striped plastic, its thread bare since the brush was unscrewed."""
    p = Part()
    r, half, n = .0125, .600, 7
    p.lathe([(r * .45, -half - .006), (r * 1.25, -half), (r * 1.25, -half + .050), (r, -half + .056)], n, (0, 0, r * 1.25), "ink", axis="X")
    # The stripes wind round because every ring is turned a little further.
    steps = 22
    a, b = -half + .056, half - .062
    rows = [[V((a + (b - a) * i / steps, r * math.cos(math.tau * j / 6 + i * .9), r * 1.25 + r * math.sin(math.tau * j / 6 + i * .9))) for j in range(6)] for i in range(steps + 1)]
    p.loft(rows, "canvas_red", colors=lambda i, j: "canvas" if j in (0, 3) else None, caps=(False, False))
    p.lathe([(r * 1.12, b - .004), (r * 1.12, b + .008), (r * .80, b + .010), (r * .98, b + .017), (r * .80, b + .024), (r * .98, b + .031), (r * .80, b + .038), (r * .98, b + .045), (r * .80, b + .052), (r * .55, b + .058)], n, (0, 0, r * 1.25), "plank_lt", axis="X",
            colors=["cart_green", "cart_green", "plank", "plank_lt", "plank", "plank_lt", "plank", "plank_lt", "plank_lt"])
    rod(p, [(-half - .002 + dx, dy, r * 1.25 + dz) for dx, dy, dz in ((0, .005, 0), (-.022, .012, -.006), (-.034, 0, -.009), (-.022, -.012, -.006), (0, -.005, 0))], .0024, "ink", 4)
    return p


def lata_vacia():
    """Tin emptied in a hurry: lid bent back, label half torn off."""
    p = Part()
    r, h, n = .042, .112, 12
    p.lathe([(r * .94, 0), (r, .003), (r, .008), (r * .965, .011), (r * .965, .040), (r * .94, .046), (r * .965, .052), (r * .94, .058), (r * .965, .064), (r * .965, h - .011), (r, h - .008), (r, h - .001), (r * .92, h), (r * .90, h - .006), (r * .90, .010), (0, .009)], n, (0, 0, 0), "steel",
            colors=["steel_dk", "steel", "steel_dk", "steel", "steel_dk", "chrome", "steel_dk", "chrome", "steel", "steel_dk", "steel", "chrome", "steel_dk", "chrome_dk", "tile_d"], caps=(True, False))
    k = r * .965 * math.cos(math.pi / n)
    # What is left of the label, with a ragged top.
    half = math.pi / n
    edge = [.060, .092, .080, .098, .098, .086, .097, .058, .047, .030]
    for i in range(9):
        R = (k + .0014) / math.cos(half)
        lo, hi = -math.pi / 2 + (2 * i - 9) * half, -math.pi / 2 + (2 * i - 7) * half
        q = [V((R * math.cos(a), R * math.sin(a), z)) for a, z in ((lo, .014), (hi, .014), (hi, edge[i + 1]), (lo, edge[i]))]
        p.face(q, "zocalo_red")
        R += .0008
        p.face([V((R * math.cos(a), R * math.sin(a), z)) for a, z in ((lo, .014), (hi, .014), (hi, .026), (lo, .026))], "cart_green")
    # The lid stands on its last bit of rim; its cut edge is jagged.
    rng = random.Random(6)
    lid = [((r * .90) * k2 * math.cos(math.tau * i / 18), (r * .90) * k2 * math.sin(math.tau * i / 18)) for i in range(18) for k2 in (.93 if i % 2 else 1.03,)]
    m = Matrix.Translation((0, r * .93, h - .002)) @ turn(-8) @ turn(-68, "X") @ Matrix.Translation((0, -r * .90, 0))
    q = Part()
    q.loft([ring(lid, 0), ring(lid, .0016)], "chrome")
    for rr, z in ((.026, .0020), (.017, .0024)):
        flat(q, Matrix(), disc(0, 0, rr, 12), "steel_dk" if rr > .02 else "chrome", z)
        flat(q, turn(180, "X"), disc(0, 0, rr, 12), "steel_dk" if rr > .02 else "steel", z - .0016)
    p.add(q, m)
    p.box((.016, .003, .016), (-.001, r * .93, h + .003), "chrome", 0, turn=Matrix.Rotation(.3, 3, "X"))
    return p


# -- served ------------------------------------------------------------------------
def bread(p, long, wide, high, slashes=2):
    """Small loaf with a pale cut or two; it lies along X on z = 0."""
    side = [(-1, -.30), (-.72, -.86), (0, -1), (.72, -.86), (1, -.30), (1, .30), (.72, .86), (0, 1), (-.72, .86), (-1, .30)]
    edge = [(x * long / 2, y * wide / 2) for x, y in side]
    p.loft([ring(edge, 0, .86), ring(edge, high * .34, 1), ring(edge, high * .74, .86), ring(edge, high, .56)], "arepa_dk", colors=lambda i, j: ("arepa", "arepa_dk", "adobe")[i])
    for i in range(slashes):
        x = (i - (slashes - 1) / 2) * long * .20
        flat(p, Matrix.Translation((0, 0, high)), [(x - .0085, -wide * .20), (x - .0035, -wide * .20), (x + .0085, wide * .20), (x + .0035, wide * .20)], "canvas", .0006)


def aguapanela():
    """Enamel mug of hot cane-sugar water and a slab of fresh cheese on a leaf."""
    p = Part()
    q = Part()
    r, h, n = .043, .082, 12
    q.lathe([(r * .88, 0), (r * .97, .005), (r, h - .007), (r * 1.06, h - .005), (r * 1.06, h), (r * .95, h), (r * .92, h - .014), (0, h - .014)], n, (0, 0, 0), "plate",
            colors=["wall_blue", "plate", "wall_blue", "wall_blue", "wall_blue", "wall_white", "gas_dk"], caps=(True, False))
    flat(q, Matrix.Translation((0, 0, h - .014)), [(x - .004, y + .003) for x, y in disc(0, 0, r * .66, 10)], "arepa_dk", .0005)
    flat(q, Matrix.Translation((0, 0, h - .014)), [(x - .009, y + .007) for x, y in disc(0, 0, r * .30, 7)], "wall_ochre_dk", .0010)
    rod(q, [(r * .96, 0, .066), (r * 1.50, 0, .064), (r * 1.70, 0, .045), (r * 1.50, 0, .025), (r * .96, 0, .020)], .0056, "wall_blue", 6)
    # Chips in the enamel.
    k = r * .985 * math.cos(math.pi / n)
    for a, z, s in ((-1, .017, .0055), (2, .012, .0040), (0, .060, .0030)):
        flat(q, turn(a * 30) @ front(-k - .0004, z), blob(random.Random(int(z * 1000)), s, 6, .3), "ink", .0008)
    p.add(q, at(-.038, .012, 0, 12))
    leaf = [(-.052, -.004), (-.034, -.030), (0, -.040), (.036, -.030), (.062, 0), (.036, .030), (0, .038), (-.034, .028)]
    m = at(.066, -.016, 0, -14)
    q = Part()
    q.loft([ring(leaf, 0), ring(leaf, .0022, .97)], "cart_green")
    flat(q, Matrix.Translation((0, 0, .0022)), [(-.050, -.0012), (.056, -.0008), (.056, .0008), (-.050, .0012)], "hill_e", .0006)
    q.box((.056, .042, .022), (-.002, 0, .0135), "canvas", .0035)
    q.box((.013, .041, .021), (.036, -.004, .0125), "canvas", .0030, turn=Matrix.Rotation(-.18, 3, "Z") @ Matrix.Rotation(.45, 3, "Y"))
    top, side = Matrix.Translation((-.002, 0, .0245)), front(-.021, .0135, -.002)
    for u, v, s in ((-.015, .008, .0032), (.006, -.007, .0040), (.014, .010, .0026), (-.008, -.011, .0022)):
        flat(q, top, disc(u, v, s, 6), "wall_white_dk", .0005)
    for u, v, s in ((-.014, .002, .0030), (.003, -.003, .0024), (.015, .003, .0028)):
        flat(q, side, disc(u, v, s, 6), "wall_white_dk", .0005)
    p.add(q, m)
    return p


def bowl(p, r, h, n, outside, inside, soup, level):
    p.lathe([(r * .50, 0), (r * .52, .006), (r * .82, h * .42), (r, h * .86), (r, h), (r * .90, h), (r * .88, h * .86), (r * .80, level), (0, level)], n, (0, 0, 0), outside,
            colors=[inside, outside, outside, inside, inside, inside, inside, soup], caps=(True, False))


def changua():
    """Milk and egg soup from the highlands, with coriander and stale bread."""
    p = Part()
    r, h, z = .086, .062, .0490
    bowl(p, r, h, 16, "clay", "tile_c", "canvas", z)
    for a in (0, 180):
        q = turn(a) @ Matrix.Translation((r * .97, 0, h * .80))
        rod(p, [q @ V(c) for c in ((-.004, -.022, 0), (.016, -.015, .002), (.016, .015, .002), (-.004, .022, 0))], .0062, "tile_b", 5)
    rng = random.Random(9)
    q = Part()
    edge = blob(rng, .035, 11, .12)
    q.loft([ring(edge, -.002, 1.06), ring(edge, .0035, .95), ring(edge, .0075, .60)], "plate", colors=lambda i, j: "wall_white_dk" if i == 0 else None)
    q.lathe([(.0165, .004), (.0150, .0120), (.0085, .0170), (0, .0182)], 9, (0, 0, 0), "yellow", colors=["yellow_dk", "yellow", "yellow_lt"], caps=(False, False))
    p.add(q, Matrix.Translation((-.020, -.016, z)))
    # Bread soaking on the far side.
    slab = Part()
    crust = [(-.036, 0), (.036, 0), (.041, .030), (.030, .050), (0, .057), (-.030, .050), (-.041, .030)]
    slab.prism(crust, .015, frame((0, .0075, 0), (1, 0, 0), UP), "arepa_dk", .0020)
    for s in (-1, 1):
        flat(slab, frame((0, s * .0075, 0), (-s, 0, 0), UP), [(x * .86, .004 + y * .87) for x, y in crust], "arepa", .0006)
    p.add(slab, at(.024, .034, z - .012, -28, -20))
    green = ("cart_green", "hill_a", "hill_b")
    placed = [(-.020, -.016, .037)]
    count = 0
    while count < 17:
        a, d = rng.uniform(0, math.tau), .066 * math.sqrt(rng.random())
        x, y = d * math.cos(a), d * math.sin(a)
        if any(math.hypot(x - u, y - v) < k for u, v, k in placed) or y > .012 + .5 * -x and y > .010:
            continue
        placed.append((x, y, .011))
        flat(p, at(x, y, z, rng.uniform(0, 360)), [(-.0050, -.0014), (0, -.0042), (.0058, -.0016), (.0058, .0016), (0, .0042), (-.0050, .0014)], green[count % 3], .0008)
        count += 1
    for x, y, s in ((-.030, -.026, .0040), (-.006, -.030, .0034), (-.036, -.006, .0034)):
        flat(p, at(x, y, z + .0068, x * 9000), [(-s * 1.2, -s * .3), (0, -s), (s * 1.2, -s * .3), (s * 1.2, s * .3), (0, s), (-s * 1.2, s * .3)], green[0], .0008)
    return p


def chocolate_caliente():
    """Frothy cup on its plate with a warm roll."""
    p = Part()
    p.lathe([(.060, 0), (.066, .004), (.098, .013), (.098, .017), (.090, .016), (.064, .0085), (0, .0085)], 16, (0, 0, 0), "canvas", colors=["canvas", "canvas", "cart_green", "cart_green", "canvas", "wall_white"], caps=(True, False))
    r, h, n = .041, .080, 12
    q = Part()
    q.lathe([(r * .62, 0), (r * .66, .005), (r * .92, .024), (r, h - .004), (r, h), (r * .90, h), (r * .88, h - .010), (0, h - .010)], n, (0, 0, 0), "canvas",
            colors=["cart_green", "canvas", "canvas", "cart_green", "cart_green", "canvas", "wool"], caps=(True, False))
    band = [(r * .948, .043), (r * .972, .054)]
    q.lathe([(a + .0008, z) for a, z in band], n, (0, 0, 0), "canvas_red", caps=(False, False))
    rod(q, [(r * .95, 0, .064), (r * 1.52, 0, .062), (r * 1.66, 0, .044), (r * 1.42, 0, .028), (r * .90, 0, .026)], .0054, "cart_green", 6)
    # Froth: a pale ring, a dark middle and bubbles.
    m = Matrix.Translation((0, 0, h - .010))
    flat(q, m, [(x * 1.0, y) for x, y in blob(random.Random(4), r * .60, 11, .14)], "wood", .0006)
    for x, y, s in ((-.022, .012, .0062), (-.026, -.004, .0044), (.018, .020, .0050), (.024, -.014, .0056), (-.006, -.026, .0050), (.004, .004, .0036)):
        q.lathe([(s, 0), (s * .7, s * .55), (0, s * .75)], 6, (x, y, h - .010), "adobe", colors=["adobe", "plank_lt"], caps=(False, False))
    p.add(q, at(-.032, .022, .0085, 205))
    put(p, bread, at(.040, -.030, .0095, 34), .084, .052, .036, 3)
    return p


def bandeja_paisa():
    """The great reward: everything at once on a black clay platter."""
    p = Part()
    rng = random.Random(31)
    n, a, b = 18, .190, .130
    oval = [(a * math.cos(math.tau * (i + .5) / n), b * math.sin(math.tau * (i + .5) / n)) for i in range(n)]
    z = .012
    p.loft([ring(oval, 0, .74), ring(oval, .024, 1.0), ring(oval, .029, .985), ring(oval, .027, .93), ring(oval, z, .82)], "ink", colors=lambda i, j: ("ink", "iron_lt", "iron_lt", "iron")[i])

    def heap(x, y, r, squash, high, colors, seed, count=9, rough=.08):
        q = random.Random(seed)
        edge = blob(q, r, count, rough, squash)
        layers = [ring(edge, 0), ring(edge, high * .55, .90, q, .002), ring(edge, high * .92, .60, q, .002)]
        return p.loft([[V((x, y, z)) + v for v in line] for line in layers], colors[0], colors=lambda i, j: colors[(i * 3 + j * 5 + seed) % len(colors)])

    # Rice in the middle, loose grains at its foot, and the egg on top of it.
    heap(.000, .026, .068, .92, .040, ("plate", "canvas", "plate"), 2, 11)
    for i in range(7):
        t = math.pi * (1.05 + .90 * i / 6) + rng.uniform(-.1, .1)
        d = rng.uniform(.056, .066)
        p.box((.0100, .0040, .0036), (d * math.cos(t), .026 + d * .92 * math.sin(t), z + .034 * (1 - (d - .040) / .032)), "plate", 0, turn=Matrix.Rotation(rng.uniform(0, 3), 3, "Z") @ Matrix.Rotation(.4, 3, "X"))
    put(p, fried, at(-.004, .012, z + .0365, 70, 14), 14, .054, .0215)
    # Beans on the left, thick and shining; only the upper half of each is there.
    heap(-.113, -.010, .062, 1.10, .015, ("wood", "wool_dk"), 5, 10)
    for i in range(22):
        t, d = i * 2.39996, .053 * math.sqrt((i + .5) / 22)
        rows = [[V((x + bend * .0015, r * math.cos(k), r * math.sin(k) * .95)) for k in (0, math.pi * .32, math.pi * .68, math.pi)] for x, r, bend in ((-.0118, .0024, 0), (-.0062, .0074, 0), (.0062, .0074, 0), (.0118, .0024, 0))]
        bean = Part()
        bean.loft(rows, "zocalo_red", closed=False, colors=lambda m, j: ("bus_red_dk", "zocalo_red", "tile_b")[i % 3])
        bean.bm.normal_update()
        if sum(f.normal.z for f in bean.bm.faces) < 0:
            bmesh.ops.reverse_faces(bean.bm, faces=bean.bm.faces[:])
        p.add(bean, Matrix.Translation((-.113 + d * math.cos(t), -.010 + d * 1.08 * math.sin(t), z + .0125 - 1.7 * d * d)) @ turn(rng.uniform(0, 180)) @ turn(rng.uniform(-10, 10), "Y"))
    # Ground meat in front of the rice.
    heap(.060, -.066, .050, .78, .023, ("wood_lt", "wood", "adobe_dk"), 8, 9, .14)
    for i in range(9):
        t, d = i * 2.4, .039 * math.sqrt((i + .5) / 9)
        p.box((.0135, .0110, .0090), (.060 + d * math.cos(t), -.066 + d * .76 * math.sin(t), z + .0205 - 9 * d * d), ("wood_lt", "wood", "adobe_dk", "wool")[i % 4], 0, turn=Matrix.Rotation(rng.uniform(0, 3), 3, "Z") @ Matrix.Rotation(rng.uniform(-.5, .5), 3, "X"), taper=(.6, .6))
    # Crackling stands behind like a crown.
    put(p, crackling, at(.080, .050, z + .016, -14, 50), 7, 190, .031, .050, .030, 4)
    # Slices of ripe plantain, overlapping.
    for x, y, s, t in ((.094, -.026, 74, 16), (.114, -.008, 82, 20), (.132, .010, 92, 24)):
        q = Part()
        edge = [(u * .041, v * .0205) for u, v in ((-1, -.2), (-.62, -.84), (.1, -1), (.74, -.72), (1, -.05), (.72, .72), (.05, 1), (-.66, .78))]
        q.loft([ring(edge, 0, .93), ring(edge, .009, 1)], "yellow_dk", colors=lambda i, j: "gas_dk", caps=(False, True))
        flat(q, Matrix.Translation((0, 0, .009)), [(u * .84, v * .78) for u, v in edge], "yellow", .0006)
        flat(q, Matrix.Translation((-.004, 0, .009)), [(u * .42, v * .18) for u, v in edge], "yellow_dk", .0012)
        p.add(q, at(x, y, z + .006, s, -t, 0))
    # Chorizo along the front, scored by the grill.
    q = Part()
    path = [V(c) for c in ((-.060, .008, 0), (-.052, .004, 0), (-.026, -.004, 0), (.004, -.007, 0), (.034, -.003, 0), (.054, .005, 0), (.062, .009, 0))]
    q.sweep([(.0165 * math.cos(math.tau * (i + .5) / 7), .0165 * math.sin(math.tau * (i + .5) / 7)) for i in range(7)], path, "bus_red_dk", scale=(.34, .88, 1.02, 1.05, 1.02, .88, .34))
    for x in (-.034, -.012, .010, .032):
        q.box((.0055, .0250, .005), (x, -.005, .0155), "wool_dk", 0, turn=Matrix.Rotation(.5, 3, "Z"))
    p.add(q, at(-.036, -.078, z + .0190, -12))
    # Small white arepa leaning on the rice at the back.
    q = Part()
    q.lathe([(.040, 0), (.044, .004), (.044, .011), (.040, .015)], 11, (0, 0, 0), "canvas", colors=["arepa", "canvas", "arepa"])
    for x, y, s in ((-.014, .012, .0070), (.014, .016, .0056), (.004, -.014, .0078), (-.020, -.012, .0050)):
        flat(q, Matrix.Translation((0, 0, .015)), disc(x, y, s, 6), "arepa_dk", .0006)
    p.add(q, at(-.072, .064, z + .034, 24, 50))
    # Half an avocado, stone and all.
    q = Part()
    pear = [(-.050, 0), (-.040, -.015), (-.014, -.022), (.014, -.029), (.036, -.023), (.045, 0), (.036, .023), (.014, .029), (-.014, .022), (-.040, .015)]
    q.loft([ring(pear, -.022, .45), ring(pear, 0, 1)], "green_wood")
    flat(q, Matrix(), [(x * .95, y * .93) for x, y in pear], "leaf", .0006)
    flat(q, Matrix(), [(x * .83 + .001, y * .78) for x, y in pear], "yellow_lt", .0012)
    q.lathe([(.0145, 0), (.0115, .0070), (0, .0095)], 7, (.013, 0, .001), "wood", colors=["wood", "wood_lt"], caps=(False, False))
    p.add(q, at(.006, -.092, z + .023, 12, 26))
    return p


# Rows as they stand in the file and in the picture: depth, width of the row, items.
ROWS = (
    (.30, 1.74, ("sarten", "radio_portatil", "sarten_huevos")),
    (.03, 1.24, ("palo_escoba",)),
    (-.17, 1.58, ("casete_salsa", "casete_vallenato", "casete_cumbia", "leche_polvo", "huevos", "lata_vacia")),
    (-.41, 1.42, ("platano", "chicharron", "cilantro")),
    (-.71, 1.38, ("aguapanela", "changua", "bandeja_paisa", "chocolate_caliente")),
)


def build():
    objetos.colours()
    objects, grips = [], {}
    for depth, span, names in ROWS:
        row, widths = [], []
        for name in names:
            part = globals()[name]()
            shift = settle(part)
            obj = part.finish(name)
            if name.startswith("sarten"):
                grips[name] = GRIP + shift
            if name == "radio_portatil":
                door = radio_portatil_puerta().finish("radio_portatil_puerta", obj)
                door.location = V(DOOR) + shift
                objects.append(door)
            row.append(obj)
            widths.append(obj.dimensions.x)
        gap, x = (span - sum(widths)) / max(1, len(row) - 1), -span / 2 if len(row) > 1 else -widths[0] / 2
        for obj, width in zip(row, widths):
            obj.location = (x + width / 2, depth, 0)
            x += width + gap
        objects += row
    for name, spot in grips.items():
        print("GRIP", name, "Blender", tuple(round(c, 4) for c in spot), "glTF", (round(spot.x, 4), round(spot.z, 4), round(-spot.y, 4)))
    return objects


# -- pictures -------------------------------------------------------------------
def imported():
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, "colombianos.glb"))
    bpy.context.view_layer.update()


def look(folder, mode, wanted):
    imported()
    kit.stage(sun_turn=(48, 0, 38))
    bpy.data.objects["sun"].data.energy = 4.4
    items = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "stage_ground"]
    for name in wanted or [n for _, _, names in ROWS for n in names]:
        o = bpy.data.objects[name]
        family = [o, *o.children]
        for other in items:
            other.hide_render = other not in family
        size, middle = max(o.dimensions), o.location + V((0, 0, o.dimensions.z / 2))
        path = os.path.join(folder, f"{mode}_{name}.png")
        if mode == "far":
            # Eyes 1.5 m away, the field of view of the game.
            kit.shoot(path, middle + V((-.45, -1.15, .84)).normalized() * 1.5, middle, 28, (640, 400), 24)
        else:
            kit.shoot(path, middle + V((-.55, -1.25, .85)) * size * (1.15 if mode == "close" else 1.75), middle, 45 if mode == "close" else 60, (620, 520) if mode == "close" else (128, 128), 32)
        print("LOOK", path)


def preview():
    imported()
    kit.stage(sun_turn=(44, 0, 32))
    bpy.data.objects["sun"].data.energy = 4.2
    kit.shoot(os.path.join(kit.PREVIEWS, "colombianos.png"), (0, -2.72, 1.92), (0, -.21, .05), 54, (1920, 1080), 192)


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2], wanted[3:])
    elif wanted[:1] == ["preview"]:
        preview()
    else:
        objects = build()
        print("STATS", kit.stats(objects))
        for obj in objects:
            tris, size, _ = kit.stats([obj])
            print("STATS %-22s %5d  %s" % (obj.name, tris, size))
        kit.save_blend("colombianos")
        path = kit.export("colombianos", objects)
        print("EXPORT", path, os.path.getsize(path))
