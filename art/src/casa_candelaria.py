"""Two-storey colonial house for La Candelaria, with two colour schemes."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
from mathutils import Matrix, Vector

import kit
from kit import GLASS, GLOW, Part, frame, text

SCHEMES = {
    "casa_candelaria": dict(wall="wall_blue", wall_dk="wall_blue_dk", base="zocalo_red", trim="wall_white",
                            trim_dk="wall_white_dk", wood="wood", wood_dk="wood_dk", wood_lt="wood_lt"),
    "casa_candelaria_b": dict(wall="wall_white", wall_dk="wall_white_dk", base="zocalo_red", trim="wall_ochre",
                              trim_dk="wall_ochre_dk", wood="green_wood", wood_dk="green_wood_dk", wood_lt="green_wood_lt"),
}

W, D = 3.2, 2.6            # half width and half depth
F = -D                     # street-side wall plane
TOP = 5.45                 # wall height at the eaves
FLOOR = 2.85               # upper floor
THICK = 0.32
DOOR = (-2.38, -1.12, 0.12, 2.42)
WINDOW = (0.62, 1.98, 1.0, 2.25)
FRENCH = [(-2.20, -1.30, FLOOR + .06, 5.02), (-0.55, 0.35, FLOOR + .06, 5.02)]
UPPER = (1.72, 2.62, 3.72, 4.95)
BALCONY = (-2.72, 0.92, 0.82)
PITCH = math.radians(27)
EAVE = 0.98
LAMP = -.16


def use(**layout):
    """Override the module-level layout, so that variants share the joinery."""
    globals().update(layout)
    globals()["F"] = -globals()["D"]


def wall_frame(x, z, out=0.0):
    """Local axes: u to the right, v up, n towards the street."""
    return frame((x, F - out, z), (1, 0, 0), (0, 0, 1))


def rect(opening, grow=0.0):
    x0, x1, z0, z1 = opening
    return [(x0 - grow, z0 - grow), (x1 + grow, z0 - grow), (x1 + grow, z1 + grow), (x0 - grow, z1 + grow)]


def surround(part, c, opening, width=.13, out=.035, sill=False):
    """Moulded trim up one side of an opening, across and down the other."""
    x0, x1, z0, z1 = opening
    profile = [(-width, -.01), (-width, out * .7), (-width * .8, out), (.004, out), (.004, -.01)]      # a hair into the opening: its reveal must not share a plane with it
    path = [(x0, F, z0), (x0, F, z1), (x1, F, z1), (x1, F, z0)]
    rings = []
    for (x, y, z), (dx, dz) in zip(path, ((-1, 0), (-1, 1), (1, 1), (1, 0))):
        rings.append([Vector((x + dx * -u, F - n, z + dz * -u)) for u, n in profile])
    part.loft(rings, c["trim"])
    if sill:
        part.box((x1 - x0 + .36, .16, .09), ((x0 + x1) / 2, F - .055, z0 - .045), c["trim"], .015)


def walls(c, rng):
    part = Part()
    ridge = TOP + D * math.tan(PITCH)
    front = part.face([(-W, F, 0), (W, F, 0), (W, F, TOP), (-W, F, TOP)], c["wall"])
    part.face([(W, D, 0), (-W, D, 0), (-W, D, TOP), (W, D, TOP)], c["wall_dk"])
    part.face([(W, F, 0), (W, D, 0), (W, D, TOP), (W, 0, ridge), (W, F, TOP)], c["wall"])
    part.face([(-W, D, 0), (-W, F, 0), (-W, F, TOP), (-W, 0, ridge), (-W, D, TOP)], c["wall"])
    # Ground-floor room, so the door opens onto something.
    t = THICK
    x0, x1, y0, y1, z0, z1 = -W + t, W - t, F + t, D - t, .10, 2.62
    part.face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], "tile_d")
    part.face([(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], "wood_dk")
    part.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], "wall_white_dk")
    part.face([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], "wall_white_dk")
    part.face([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], "wall_white_dk")
    inner = part.face([(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)], "wall_white_dk")
    for opening in (DOOR, WINDOW):
        seen = [f for f in part.bm.faces if all(abs(v.co.y - y0) < 1e-4 for v in f.verts)]
        bmesh.ops.delete(part.bm, geom=part.cut(seen, rect(opening), "Y"), context="FACES_ONLY")

    def street():
        return [f for f in part.bm.faces if all(abs(v.co.y - F) < 1e-4 for v in f.verts)]

    for opening in (DOOR, WINDOW):
        hole, _ = part.sink(part.cut(street(), rect(opening), "Y"), (0, THICK, 0), c["trim_dk"])
        bmesh.ops.delete(part.bm, geom=hole, context="FACES_ONLY")
    for opening in FRENCH + [UPPER]:
        hole, _ = part.sink(part.cut(street(), rect(opening), "Y"), (0, .20, 0), c["trim_dk"])
        part.paint(hole, "inside")

    # Fallen plaster over adobe bricks. `outlines` are convex pieces of one hole.
    def patch(outlines, axis, wall, inward, place, rows):
        for outline in outlines:
            tagged = part.cut(wall(), outline, axis)
            part.paint(tagged, "adobe_dk")
        bed = [f for f in wall() if f[part.color] == kit.NAMES.index("adobe_dk")]
        part.sink(bed, Vector(inward) * .05, "wall_white_dk")
        for z, spans in rows:
            for x, w in spans:
                half, tall, out = w / 2 - .008, .056, rng.uniform(.024, .046)
                skew = rng.uniform(-.004, .004)
                m = place(x, z)
                loop = lambda k, n: [m @ Vector(p) for p in ((-half + k, -tall + k + skew, n), (half - k, -tall + k - skew, n), (half - k, tall - k - skew, n), (-half + k, tall - k + skew, n))]
                part.loft([loop(0, 0), loop(.012, out)], rng.choice(["adobe", "adobe", "adobe", "clay"]), caps=(False, True))

    def plane(axis, value):
        return lambda: [f for f in part.bm.faces if all(abs(v.co[axis] - value) < 1e-4 for v in f.verts)]

    def damp(outlines, axis, wall):
        for outline in outlines:
            clean = [f for f in wall() if f[part.color] in (kit.NAMES.index(c["wall"]),)]
            part.paint(part.cut(clean, outline, axis), c["wall_dk"])

    left, right = plane(0, -W), plane(0, W)
    patch([[(2.36, .80), (3.2, .80), (3.2, 1.52), (2.62, 1.58), (2.30, 1.22)], [(2.72, 1.30), (3.2, 1.22), (3.2, 1.98), (3.02, 2.06), (2.84, 1.80)]],
          "Y", street, (0, 1, 0), lambda x, z: frame((x, F + .05, z), (1, 0, 0), (0, 0, 1)),
          [(.88, [(2.55, .28), (2.85, .28), (3.10, .19)]), (1.01, [(2.44, .20), (2.70, .28), (3.00, .28)]), (1.14, [(2.52, .28), (2.82, .28), (3.08, .20)]),
           (1.27, [(2.48, .22), (2.74, .26), (3.03, .28)]), (1.40, [(2.62, .28), (2.92, .28)]), (1.53, [(2.90, .24), (3.11, .16)]),
           (1.66, [(2.98, .28)]), (1.79, [(2.95, .16), (3.11, .14)]), (1.92, [(3.05, .22)])])
    patch([[(-1.95, 3.55), (-1.10, 3.35), (-.72, 3.70), (-1.00, 4.12), (-1.70, 4.10)], [(-1.30, 3.80), (-.62, 3.92), (-.40, 4.28), (-.86, 4.62), (-1.36, 4.42)]],
          "X", left, (1, 0, 0), lambda y, z: frame((-W + .05, y, z), (0, -1, 0), (0, 0, 1)),
          [(3.50, [(-1.38, .28), (-1.10, .22)]), (3.63, [(-1.62, .28), (-1.32, .28), (-1.02, .28)]), (3.76, [(-1.70, .24), (-1.44, .24), (-1.16, .28), (-.88, .20)]),
           (3.89, [(-1.58, .24), (-1.30, .28), (-1.00, .28)]), (4.02, [(-1.52, .28), (-1.22, .28), (-.92, .28), (-.64, .20)]),
           (4.15, [(-1.14, .28), (-.84, .28), (-.60, .16)]), (4.28, [(-1.20, .22), (-.94, .26), (-.66, .24)]), (4.41, [(-1.10, .28), (-.82, .24)])])
    patch([[(.45, 1.35), (1.45, 1.05), (1.95, 1.45), (1.60, 1.92), (.70, 1.90)], [(1.15, 1.70), (1.95, 1.62), (2.25, 2.05), (1.80, 2.42), (1.25, 2.25)]],
          "X", right, (-1, 0, 0), lambda y, z: frame((W - .05, y, z), (0, 1, 0), (0, 0, 1)),
          [(1.28, [(1.02, .28), (1.34, .28), (1.60, .20)]), (1.41, [(.74, .28), (1.05, .28), (1.36, .28), (1.67, .28)]), (1.54, [(.70, .20), (.96, .26), (1.26, .28), (1.56, .28)]),
           (1.67, [(.82, .28), (1.12, .28), (1.42, .28), (1.68, .2)]), (1.80, [(.84, .24), (1.12, .26), (1.42, .28), (1.72, .28), (1.95, .14)]),
           (1.93, [(1.36, .24), (1.64, .28), (1.94, .28)]), (2.06, [(1.42, .28), (1.72, .28), (2.02, .24)]), (2.19, [(1.50, .24), (1.78, .28)])])
    # Rising damp above the plinth.
    damp([[(-.95, .80), (.10, .80), (-.12, 1.02), (-.55, 1.16), (-.88, 1.0)], [(.05, .80), (.62, .80), (.62, .93), (.30, .98)], [(-3.2, .80), (-2.53, .80), (-2.53, 1.22), (-2.86, 1.06), (-3.2, 1.34)]], "Y", street)
    damp([[(-2.6, .80), (-1.2, .80), (-1.5, 1.20), (-2.2, 1.42), (-2.6, 1.30)], [(-.9, .80), (1.3, .80), (.9, 1.05), (.1, 1.30), (-.6, 1.02)], [(1.6, .80), (2.6, .80), (2.6, 1.62), (2.2, 1.40)]], "X", left)
    damp([[(-2.6, .80), (-1.0, .80), (-1.4, 1.15), (-2.1, 1.02), (-2.6, 1.38)], [(-.4, .80), (.7, .80), (.4, 1.12), (.0, 1.22)], [(1.9, .80), (2.6, .80), (2.6, 1.5), (2.3, 1.24)]], "X", right)
    part.tidy(part.bm.faces[:])

    # Painted plinth all round, broken by the door.
    ring = [(DOOR[1] + .16, F, 0), (W, F, 0), (W, D, 0), (-W, D, 0), (-W, F, 0), (DOOR[0] - .16, F, 0)]
    part.sweep([(-.01, 0), (.06, 0), (.06, .76), (.025, .82), (-.01, .82)], ring, c["base"])
    # String course between floors and a cornice under the eaves.
    belt = [(-W, F, 2.60), (W, F, 2.60)]
    part.sweep([(-.01, 0), (.045, .02), (.045, .10), (-.01, .13)], belt, c["trim"])
    crown = [(-W, F, TOP - .20), (W, F, TOP - .20)]
    part.sweep([(-.01, 0), (.04, .03), (.09, .13), (.09, .20), (-.01, .20)], crown, c["trim"])

    # Trims around the openings.
    surround(part, c, DOOR, .15, .05)
    for opening in FRENCH:
        surround(part, c, opening, .11)
    surround(part, c, UPPER, .11, sill=True)
    # Keystone over the door and worn stone steps.
    part.loft([[(-1.75 + s * .10, F - .05, 2.40), (-1.75 + s * .14, F - .05, 2.66), (-1.75 + s * .14, F - .085, 2.66), (-1.75 + s * .10, F - .085, 2.40)]
               for s in (-1, 1)], c["trim_dk"])
    part.box((1.70, .46, .12), (-1.75, F - .20, .06), "stone", .02)
    part.box((1.26, .34, .06), (-1.75, F + .15, .10), "stone_dk")
    # Number tile, meter box and its conduit.
    part.box((.36, .03, .19), (-2.86, F - .012, 1.86), "wall_white", .008)
    place = wall_frame(-2.86, 1.86, .028)
    text(part, "3-20", .095, place, "wool_blue", weight=1.5, gap=1.3, lift=.003)
    part.box((.28, .13, .40), (-.62, F - .06, 1.42), "stone_lt", .015)
    part.box((.17, .02, .13), (-.62, F - .128, 1.50), "ink", .006)
    tube = [(.018 * math.cos(math.tau * i / 5), .018 * math.sin(math.tau * i / 5)) for i in range(5)]
    part.sweep(tube, [(-.62, F - .035, 1.60), (-.62, F - .035, 2.52)], "iron_lt", up=(0, 1, 0))
    # Gutter spout down the right-hand corner.
    tube = [(.045 * math.cos(math.tau * (i + .5) / 6), .045 * math.sin(math.tau * (i + .5) / 6)) for i in range(6)]
    part.sweep(tube, [(W - .14, F - .10, 5.30), (W - .14, F - .10, .42), (W - .14, F - .24, .26)], "clay", up=(1, 0, 0))
    for z in (1.0, 2.9, 4.7):
        part.box((.15, .12, .05), (W - .14, F - .075, z), "iron", .008)
    return part


def leaf_panel(w, h, c, rows, glass=(), thick=.05, back=True):
    """Joinery leaf in local (u, v, n) space, origin at its lower-left corner."""
    part = Part()
    stile = min(.10, w * .2)
    part.box((w, h, thick), (w / 2, h / 2, 0), c["wood_dk"])
    lift, deep = thick / 2 + .012, .024
    for x in (stile / 2, w - stile / 2):
        part.box((stile, h, deep), (x, h / 2, lift - .002), c["wood"])
    edges = [0]
    for r in rows:
        edges.append(edges[-1] + r)
    total = edges[-1]
    for i, e in enumerate(edges):
        z = min(max(e / total * h, stile / 2), h - stile / 2)
        part.box((w - stile * 2, stile, deep), (w / 2, z, lift - .002), c["wood"])
    for i in range(len(rows)):
        z0 = max(edges[i] / total * h, stile / 2) + stile / 2 + .012
        z1 = min(edges[i + 1] / total * h, h - stile / 2) - stile / 2 - .012
        x0, x1 = stile + .012, w - stile - .012
        base = thick / 2 + .001
        if i in glass:
            part.face([(x0, z0, base), (x1, z0, base), (x1, z1, base), (x0, z1, base)], "curtain")
            split = x0 + (x1 - x0) * .45
            part.face([(x0, z0, base + .001), (split, z0, base + .001), (split - .07, z1, base + .001), (x0, z1, base + .001)], "glass")
            part.box(((x1 - x0), .028, deep * .8), ((x0 + x1) / 2, (z0 + z1) / 2, lift - .004), c["wood"])
        else:
            k = min(.035, (x1 - x0) * .2)
            low = [(x0, z0, base), (x1, z0, base), (x1, z1, base), (x0, z1, base)]
            high = [(x0 + k, z0 + k, base + .024), (x1 - k, z0 + k, base + .024), (x1 - k, z1 - k, base + .024), (x0 + k, z1 - k, base + .024)]
            part.loft([low, high], c["wood_lt"])
    return part


def street_door(c, side):
    """One leaf of the street door, origin on its hinge."""
    w, h = (DOOR[1] - DOOR[0]) / 2 - .012, DOOR[3] - DOOR[2] - .03
    leaf = leaf_panel(w, h, c, (1.0, .8, 1.1, .8), thick=.06)
    shift = Matrix.Translation((0 if side < 0 else -w, 0, 0))
    turned = Part()
    turned.add(leaf, frame((0, 0, 0), (1, 0, 0), (0, 0, 1)) @ shift)
    x = (w - .09) * (-side)
    for z in (.22, 1.02, 2.10):
        turned.box((.20, .015, .045), (.12 * -side, -.062, z), "iron", .004)
    if side < 0:
        turned.lathe([(.05, 0), (.05, .02), (.03, .03)], 8, (x, -.055, 1.28), "iron", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"))
        ring = [Vector((x + .055 * math.sin(math.tau * i / 8), -.10, 1.225 + .055 * math.cos(math.tau * i / 8))) for i in range(8)]
        turned.sweep([(-.011, -.011), (.011, -.011), (.011, .011), (-.011, .011)], ring, "iron_lt", up=(0, 1, 0), closed=True)
    else:
        turned.box((.05, .02, .14), (x, -.062, 1.05), "iron", .006)
    return turned


def baluster(part, at, height, color):
    k = height
    part.lathe([(.030, 0), (.030, .10 * k), (.015, .16 * k), (.034, .40 * k), (.014, .68 * k), (.028, .84 * k), (.028, k)], 4,
               at, color, caps=(False, False))


def carved_bracket(part, x, z, reach, drop, width, color):
    """Corbel cut from a plank: an S-curve seen from the side."""
    outline = [(0, 0), (reach, 0), (reach, -.09), (reach * .88, -.13), (reach * .72, -.12), (reach * .62, -.16),
               (reach * .50, -drop * .62), (reach * .30, -drop * .70), (reach * .16, -drop), (0, -drop)]
    side = Matrix.Translation((x + width / 2, F, z)) @ Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    part.prism(outline, width, side, color)


def balcony(c):
    part = Part()
    x0, x1, deep = BALCONY
    bays = max(1, round((x1 - x0) / 1.82))
    mid, span = (x0 + x1) / 2, x1 - x0
    y = F - deep
    corbels = bays * 2 + 1
    for i in range(corbels):
        carved_bracket(part, x0 + .16 + (span - .32) * i / (corbels - 1), FLOOR - .12, deep - .02, .42, .13, c["wood_dk"])
    part.box((span + .10, deep + .05, .07), (mid, F - deep / 2, FLOOR - .085), c["wood_dk"], .012)
    boards = max(3, round(span / .345))
    for i in range(boards):
        w = (span + .16) / boards
        part.box((w - .014, deep + .10, .045), (x0 - .08 + w * (i + .5), F - deep / 2 - .02, FLOOR - .02), c["wood_lt"] if i % 3 == 1 else c["wood"])
    # Turned posts up to a carved beam that carries the eaves.
    beam = TOP - .55
    posts = [x0 + .07 + (span - .14) * i / bays for i in range(bays + 1)]
    for x in posts:
        sizes = [(.070, 0), (.070, .98), (.052, 1.03), (.066, 1.12), (.040, 1.24), (.050, 1.62), (.040, 1.92), (.066, 2.00), (.066, beam - FLOOR)]
        part.loft([[(x + a * s, y + .07 + b * s, FLOOR + h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for s, h in sizes], c["wood"])
        for s in (-1, 1):
            if (x == posts[0] and s < 0) or (x == posts[-1] and s > 0):
                continue
            arm = [(0, 0), (.42, 0), (.42, -.05), (.33, -.07), (.27, -.14), (.17, -.16), (.10, -.27), (0, -.29)]
            m = Matrix.Translation((x + .06 * s, y + .07 + .035, beam)) @ Matrix(((s, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
            part.prism(arm, .07, m, c["wood_lt"])
    part.box((span + .24, .15, .15), (mid, y + .07, beam + .075), c["wood"], .018)
    for x in (posts[0], posts[-1]):
        part.box((.13, deep - .08, .13), (x, F - deep / 2 + .02, beam + .075), c["wood"], .012)
    # Railing: panelled foot, balusters and a broad handrail.
    rail, foot = FLOOR + .96, FLOOR + .30
    runs = [((a + .07, y + .07), (b - .07, y + .07)) for a, b in zip(posts, posts[1:])]
    runs += [((posts[0], F - .01), (posts[0], y + .14)), ((posts[-1], y + .14), (posts[-1], F - .01))]
    for index, (a, b) in enumerate(runs):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        run = (b - a).length
        d = (b - a) / run
        local = Part()
        local.box((run, .055, .05), (run / 2, 0, foot), c["wood"])
        local.box((run, .055, .05), (run / 2, 0, FLOOR + .035), c["wood"])
        local.box((run + .02, .12, .055), (run / 2, 0, rail), c["wood_lt"], .012)
        cells = 3 if index < bays else 1
        for i in range(cells):
            w = run / cells
            cx = w * (i + .5)
            local.box((w, .025, foot - FLOOR - .08), (cx, 0, (foot + FLOOR) / 2), c["wood_dk"])
            half, tall = w / 2 - .07, .075
            for side in (-1, 1):
                y0 = .0135 * side
                ring = [(cx - half, y0, 0), (cx, y0, -tall), (cx + half, y0, 0), (cx, y0, tall)]
                peak = [(cx, y0 + .022 * side, 0)] * 4
                centre = (foot + FLOOR) / 2
                local.loft([[(p[0], p[1], p[2] + centre) for p in ring], [(p[0], p[1], p[2] + centre) for p in peak]], c["wood_lt"], caps=(False, False))
        count = max(2, round(run / .185))
        for i in range(count):
            baluster(local, (run * (i + .5) / count, 0, foot + .02), rail - foot - .045, c["wood_lt"])
        m = Matrix((d, Vector((-d.y, d.x, 0)), Vector((0, 0, 1)))).transposed().to_4x4()
        part.add(local, Matrix.Translation((a.x, a.y, 0)) @ m)
    return part


def french_door(part, c, opening, swing=0):
    """Glazed double door; `swing` opens the right leaf inwards."""
    x0, x1, z0, z1 = opening
    w = (x1 - x0) / 2
    for s in (-1, 1):
        leaf = leaf_panel(w - .01, z1 - z0 - .03, c, (1.1, 1.4, 1.2), glass=(1, 2))
        hinge = Matrix.Translation(((x0 if s < 0 else x1), F + .13, z0 + .015)) @ Matrix.Rotation(math.radians(swing) if s > 0 else 0, 4, "Z")
        part.add(leaf, hinge @ frame((0, 0, 0), (1, 0, 0), (0, 0, 1)) @ Matrix.Translation((0 if s < 0 else -(w - .01), 0, 0)))


def shutter_window(part, c, opening, rng, flowers=True):
    """Casements with open shutters and, optionally, a flower box."""
    x0, x1, z0, z1 = opening
    w = (x1 - x0) / 2
    for s in (-1, 1):
        leaf = leaf_panel(w - .005, z1 - z0, c, (1, 1), glass=(0, 1), thick=.04)
        part.add(leaf, frame((x0 if s < 0 else x0 + w + .005, F + .12, z0), (1, 0, 0), (0, 0, 1)))
        shutter = leaf_panel(w, z1 - z0 + .06, c, (1, 1.2), thick=.04)
        hinge = Matrix.Translation(((x0 - .02 if s < 0 else x1 + .02), F - .06, z0 - .03)) @ Matrix.Rotation(math.radians(14 * -s), 4, "Z")
        part.add(shutter, hinge @ frame((0, 0, 0), (1, 0, 0), (0, 0, 1)) @ Matrix.Translation((-w if s < 0 else 0, 0, 0)))
    if not flowers:
        return
    mid = (x0 + x1) / 2
    part.box((.92, .20, .17), (mid, F - .24, z0 + .02), c["wood"], .015, taper=(1.05, 1.15))
    for x in (mid - .30, mid + .30):
        part.box((.05, .24, .05), (x, F - .20, z0 - .09), "iron")
    for i in range(6):
        bush(part, (mid - .37 + i * .148, F - .24, z0 + .155), .095, rng, ("flower_red", "flower_pink")[i % 2])


def grille_window(part, c, opening):
    """Street window behind a projecting turned-wood grille."""
    x0, x1, z0, z1 = opening
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2 + .10
    out = .27
    w = (x1 - x0) / 2
    for s in (-1, 1):
        leaf = leaf_panel(w - .005, z1 - z0, c, (1, 1), glass=(0, 1), thick=.04)
        part.add(leaf, frame((x0 if s < 0 else mid + .005, F + .17, z0), (1, 0, 0), (0, 0, 1)))
    lip = lambda grow, z: [(mid - half - grow, F + .0, z), (mid + half + grow, F + .0, z), (mid + half + grow, F - out - grow, z), (mid - half - grow, F - out - grow, z)]
    part.loft([lip(-.16, z0 - .30), lip(-.05, z0 - .20), lip(-.05, z0 - .14), lip(.05, z0 - .08), lip(.05, z0 - .01)], c["wood_dk"])
    part.loft([lip(.05, z1 + .01), lip(.05, z1 + .07), lip(.10, z1 + .11), lip(.10, z1 + .16), lip(-.02, z1 + .30)], c["wood_dk"])
    for x, y in ((mid - half, F - out), (mid + half, F - out), (mid - half, F - .03), (mid + half, F - .03)):
        part.box((.07, .07, z1 - z0 + .02), (x, y, (z0 + z1) / 2), c["wood"])
    for z in (z0 + (z1 - z0) / 3, z0 + (z1 - z0) * 2 / 3):
        part.box((half * 2, .045, .035), (mid, F - out, z), c["wood"])
        for s in (-1, 1):
            part.box((.045, out, .035), (mid + s * half, F - out / 2, z), c["wood"])
    bars = max(4, round(half * 2 / .195))
    for i in range(1, bars):
        baluster(part, (mid - half + half * 2 * i / bars, F - out, z0 - .01), z1 - z0 + .02, c["wood_lt"])
    for s in (-1, 1):
        baluster(part, (mid + s * half, F - out / 2, z0 - .01), z1 - z0 + .02, c["wood_lt"])


def openings(c, rng):
    part = Part()
    for opening, swing in zip(FRENCH, (0, 58)):
        french_door(part, c, opening, swing)
    shutter_window(part, c, UPPER, rng)
    grille_window(part, c, WINDOW)
    return part


def bush(part, at, size, rng, bloom=None):
    """Faceted clump of leaves, optionally with blossoms."""
    rings = [(.55, -.5), (1.0, -.05), (.82, .45)]
    sides = 5
    turn = rng.uniform(0, 1)
    loops = []
    for r, h in rings:
        loops.append([Vector((at[0] + size * r * rng.uniform(.8, 1.15) * math.cos(math.tau * (i + turn) / sides),
                              at[1] + size * r * rng.uniform(.8, 1.15) * math.sin(math.tau * (i + turn) / sides),
                              at[2] + size * (h + rng.uniform(-.12, .12)))) for i in range(sides)])
        turn += .3
    top = Vector((at[0], at[1], at[2] + size * 1.0))
    loops.append([top.copy() for _ in range(sides)])
    part.loft(loops, "leaf", colors=lambda i, j: "leaf_dk" if (i + j) % 3 == 0 else "leaf")
    if bloom:
        for i in range(3):
            a = math.tau * (i / 3) + turn
            p = Vector((at[0] + size * .8 * math.cos(a), at[1] + size * .8 * math.sin(a), at[2] + size * rng.uniform(.35, .75)))
            part.lathe([(0, -size * .34), (size * .40, 0), (0, size * .34)], 5, p, bloom, turn=Matrix.Rotation(a, 3, "Z") @ Matrix.Rotation(.5, 3, "X"))


def lamp(c):
    """Colonial wall lantern on a wrought-iron arm."""
    part = Part()
    x, z = LAMP, 2.30
    part.box((.10, .03, .34), (x, F - .015, z - .02), "iron", .010)
    bar = [(-.014, -.014), (.014, -.014), (.014, .014), (-.014, .014)]
    part.sweep(bar, [(x, F - .02, z + .08), (x, F - .20, z + .13), (x, F - .42, z + .11), (x, F - .50, z + .05)], "iron", up=(1, 0, 0))
    part.sweep(bar, [(x, F - .02, z - .12), (x, F - .14, z - .07), (x, F - .24, z + .02), (x, F - .27, z + .12)], "iron", up=(1, 0, 0))
    at = (x, F - .50, z - .36)
    part.lathe([(.012, .41), (.030, .385), (.125, .315), (.135, .295)], 6, at, "iron")
    part.lathe([(.108, .295), (.070, .05)], 6, at, "lamp", slot=GLOW)
    part.lathe([(.078, .05), (.078, .03), (.030, .0), (.012, -.035)], 6, at, "iron")
    for i in range(6):
        a = math.tau * (i + .5) / 6
        top = Vector((at[0] + .112 * math.cos(a), at[1] + .112 * math.sin(a), at[2] + .297))
        low = Vector((at[0] + .074 * math.cos(a), at[1] + .074 * math.sin(a), at[2] + .048))
        part.sweep([(-.007, -.007), (.007, -.007), (.007, .007), (-.007, .007)], [low, top], "iron", caps=(False, False))
    return part


def roof(c, rng):
    part = Part()
    run = D + EAVE
    rise = run * math.tan(PITCH)
    eave_z = TOP - EAVE * math.tan(PITCH) + .12
    ridge_z = eave_z + rise
    length = run / math.cos(PITCH)
    side = W + .16
    slopes = [((0, F - EAVE, eave_z), (1, 0, 0), (0, math.cos(PITCH), math.sin(PITCH))),
              ((0, D + EAVE, eave_z), (-1, 0, 0), (0, -math.cos(PITCH), math.sin(PITCH)))]
    step, columns = .53, round(side * 2 / .336)
    pitch_u = side * 2 / columns
    rows = math.ceil(length / step)
    gaps = {(0, 13, 1), (0, 14, 1), (0, 5, 4)}
    for s, spec in enumerate(slopes):
        local = Part()
        # Boarding: dark on top, timber below.
        local.box((side * 2, length, .06), (0, length / 2, -.03), "tile_d")
        local.box((side * 2 - .04, length - .03, .02), (0, length / 2 + .01, -.072), c["wood_dk"])
        for col in range(columns):
            u = -side + pitch_u * (col + .5)
            drift = rng.uniform(-.012, .012)
            for row in range(rows):
                if (s, col, row) in gaps:
                    continue
                v0 = row * step - .05 + rng.uniform(-.012, .012)
                v1 = min(v0 + step + .06, length + .02)
                slip = -.10 if (s, col, row) == (0, 13, 2) else 0
                a, b = pitch_u * .47, pitch_u * .40
                lift = rng.uniform(.0, .008)
                section = lambda r, v, n: [(u + drift - r, v, n - .01), (u + drift - r * .55, v, n + r * .62), (u + drift + r * .55, v, n + r * .62), (u + drift + r, v, n - .01)]
                low, high = section(a, v0 + slip, .034 + lift), section(b, v1 + slip, .004 + lift)
                color = rng.choices(["tile_a", "tile_b", "tile_c"], (5, 3, 2))[0]
                local.loft([low, high], color, closed=False)
                local.face(low[::-1], "tile_d" if row else color)      # its lower end looks down the slope
        local.bm.normal_update()
        for f in local.bm.faces:
            if f.normal.z < -.05 and f.calc_center_median().z > 0:
                f.normal_flip()
        part.add(local, frame(*spec))
    # Ridge tiles.
    count = 13
    for i in range(count):
        x0 = -side - .02 + (side * 2 + .04) * i / count
        x1 = x0 + (side * 2 + .04) / count + .05
        ring = lambda x, r: [(x, -r, ridge_z - .02), (x, -r * .62, ridge_z + r * .62), (x, r * .62, ridge_z + r * .62), (x, r, ridge_z - .02)]
        part.loft([ring(x0, .17), ring(x1, .145)], rng.choice(["tile_a", "tile_c", "tile_b"]))
    # Rafter tails and bargeboards.
    for spec in slopes:
        local = Part()
        for i in range(11):
            u = -side + .14 + (side * 2 - .28) * i / 10
            tail = [(0, -.08), (0, -.13), (.09, -.21), (EAVE / math.cos(PITCH), -.21), (EAVE / math.cos(PITCH), -.08)]
            m = Matrix.Translation((u - .045, .05, 0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
            local.prism(tail, .09, m, c["wood"])
        for s in (-1, 1):
            local.box((.05, length, .17), (s * (side - .01), length / 2, -.075), c["wood"])
        part.add(local, frame(*spec))
    # Weeds that took root where the tiles slipped.
    base = frame(*slopes[0])
    for u, v in ((-side + pitch_u * 14.0, .74), (-side + pitch_u * 5.5, 2.35)):
        for i in range(5):
            a = math.tau * i / 5 + rng.uniform(-.3, .3)
            foot = base @ Vector((u + .03 * math.cos(a), v + .03 * math.sin(a), 0))
            tip = foot + Vector((.11 * math.cos(a), .09 * math.sin(a) - .03, rng.uniform(.18, .30)))
            across = Vector((-math.sin(a), math.cos(a), 0)) * .024
            part.loft([[foot - across, foot + across, foot + Vector((0, 0, .02))], [tip, tip.copy(), tip.copy()]], "leaf" if i % 2 else "leaf_dk")
    # Clay gutter along the street eave.
    trough = [(-.075, .05), (-.06, -.03), (0, -.065), (.06, -.03), (.075, .05), (.05, .05), (.0, -.03), (-.05, .05)]
    part.sweep(trough, [(-side - .03, F - EAVE - .03, eave_z - .06), (side + .03, F - EAVE - .03, eave_z - .06)], "clay")
    return part


def build(name, offset=(0, 0, 0)):
    c = SCHEMES[name]
    rng = random.Random(23)
    root = kit.empty(name)
    objects = [root]
    for label, part in (("walls", walls(c, rng)), ("balcony", balcony(c)), ("windows", openings(c, rng)),
                        ("lamp", lamp(c)), ("roof", roof(c, rng))):
        objects.append(part.finish(f"{name}_{label}", root))
    for side, label in ((-1, "left"), (1, "right")):
        door = street_door(c, side).finish(f"{name}_door_{label}", root)
        door.location = (DOOR[0] + .004 if side < 0 else DOOR[1] - .004, F + .12, DOOR[2] + .02)
        door.rotation_euler = (0, 0, math.radians(0 if side < 0 else -34))
        objects.append(door)
    root.location = offset
    return objects


VIEWS = {
    "front": ((7.5, -13.5, 3.2), (0, -1.2, 3.1), 42),
    "left": ((-8.5, -11.5, 5.2), (0, -1.0, 3.0), 42),
    "flat": ((0, -18, 2.6), (0, 0, 3.2), 52),
    "balcony": ((-4.4, -8.2, 3.9), (-.9, -2.8, 3.9), 50),
    "door": ((-.6, -6.6, 1.6), (-1.1, -2.6, 1.5), 40),
    "street": ((3.9, -6.4, 1.7), (1.0, -2.6, 2.0), 38),
    "roof": ((3.5, -9.0, 9.5), (0, -1.6, 5.6), 45),
    "back": ((-8.5, 11.5, 6.0), (0, 0, 3.0), 42),
}

if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted and wanted[0] == "look":
        name = "casa_candelaria"
        views = wanted[2:]
        if views[0] == "b":
            name, views = "casa_candelaria_b", views[1:]
        objects = build(name)
        print("STATS", kit.stats(objects))
        for obj in objects[1:]:
            print("STATS", obj.name, kit.stats([obj])[0])
        kit.stage()
        for view in views:
            kit.shoot(os.path.join(wanted[1], f"casa_{view}.png"), *VIEWS[view], samples=24)
    else:
        for name in SCHEMES:
            kit.reset()
            objects = build(name)
            print("STATS", kit.stats(objects))
            kit.save_blend(name)
            print("EXPORT", kit.export(name, objects))
