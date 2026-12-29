"""Arepa seller's street cart: griddle, arepas, umbrella and gas cylinder.

Loose pieces are separate objects so that the cart can be found overturned.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
from kit import GLASS, Part, frame, text

L, W = 1.30, .66             # body length (x) and depth (y)
LOW, TOP = .42, .92
AXLE = (-.30, .30)


def ring_path(r, n, x=0.0, z=0.0, y=0.0):
    return [Vector((x + r * math.cos(math.tau * i / n), y, z + r * math.sin(math.tau * i / n))) for i in range(n)]


TUBE = [(.014 * math.cos(math.tau * i / 5), .014 * math.sin(math.tau * i / 5)) for i in range(5)]


def glass_case(part):
    """Two shelves of finished arepas behind glass."""
    x0, x1, y0, y1, z0, z1 = .16, .62, .02, .30, TOP + .036, TOP + .40
    for x in (x0, x1):
        for y in (y0, y1):
            part.box((.022, .022, z1 - z0), (x, y, (z0 + z1) / 2), "steel_dk")
    part.box((x1 - x0 + .05, y1 - y0 + .05, .03), ((x0 + x1) / 2, (y0 + y1) / 2, z1 + .012), "steel", .008)
    part.box((x1 - x0, y1 - y0 - .02, .012), ((x0 + x1) / 2, (y0 + y1) / 2, z0 + .17), "steel")
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        part.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], "glass_lt", GLASS)
    for row, z in enumerate((z0 + .008, z0 + .186)):
        for i in range(3):
            for n in range(2 - row):
                arepa(part, (x0 + .09 + i * .14, (y0 + y1) / 2 + (.012 if i % 2 else -.01), z + n * .026), .058)


def cabinet(case=True):
    """Cart body; `case` adds the glass case, which breaks when it tips over."""
    part = Part()
    mid = (LOW + TOP) / 2
    part.box((L, W, TOP - LOW), (0, 0, mid), "cart_green", .022)
    # Pressed panels, trims and lettering on both long sides.
    for s in (-1, 1):
        place = frame((0, s * W / 2, mid), (-s, 0, 0), (0, 0, 1))
        rect = lambda w, h, n: [place @ Vector(p) for p in ((-w, -h, n), (w, -h, n), (w, h, n), (-w, h, n))]
        part.loft([rect(.56, .185, -.002), rect(.545, .17, .012)], "cart_green_dk", caps=(False, True))
        part.loft([rect(.52, .145, .010), rect(.51, .135, .018)], "canvas", caps=(False, True))
        text(part, "AREPAS", .155, place, "canvas_red", weight=1.45, gap=1.35, lift=.021)
        for z in (LOW + .018, TOP - .018):
            part.box((L + .03, .02, .036), (0, s * (W / 2 + .006), z), "yellow", .005)
    for s in (-1, 1):
        part.box((.014, W * .62, .30), (s * (L / 2 + .004), 0, mid), "cart_green_dk", .004)
    # Steel counter with a raised lip and a cutting board.
    part.box((L + .12, W + .12, .035), (0, 0, TOP + .017), "steel", .010)
    for s in (-1, 1):
        part.box((L + .12, .018, .05), (0, s * (W / 2 + .052), TOP + .045), "steel_dk", .004)
        part.box((.018, W + .09, .05), (s * (L / 2 + .052), 0, TOP + .045), "steel_dk", .004)
    part.box((.30, .24, .025), (.44, -.17, TOP + .048), "plank", .006)
    if case:
        glass_case(part)
    # Frame: legs, axle, push handle.
    for x in (.50,):
        for s in (-1, 1):
            part.sweep(TUBE, [(x, s * .27, LOW + .02), (x + .05, s * .29, .02)], "steel_dk", up=(0, 1, 0))
            part.box((.06, .06, .02), (x + .05, s * .29, .010), "rubber")
        part.sweep(TUBE, [(x + .028, -.28, .20), (x + .028, .28, .20)], "steel_dk")
    part.sweep(TUBE, [(AXLE[0], -W / 2 - .10, AXLE[1]), (AXLE[0], W / 2 + .10, AXLE[1])], "steel_dk")
    for s in (-1, 1):
        part.box((.05, .03, .16), (AXLE[0], s * .27, LOW - .07), "steel_dk")
    part.sweep([(u * 1.25, v * 1.25) for u, v in TUBE],
               [(L / 2 - .02, -.27, TOP - .10), (L / 2 + .22, -.27, TOP + .06), (L / 2 + .27, -.20, TOP + .07), (L / 2 + .27, .20, TOP + .07), (L / 2 + .22, .27, TOP + .06), (L / 2 - .02, .27, TOP - .10)],
               "steel", up=(0, 0, 1))
    part.box((.045, .30, .045), (L / 2 + .27, 0, TOP + .07), "rubber", .010)
    # Shelf for the gas cylinder and the socket that holds the umbrella.
    part.box((.34, .38, .03), (-L / 2 - .17, 0, LOW + .03), "steel_dk", .006)
    for s in (-1, 1):
        part.sweep(TUBE, [(-L / 2 - .32, s * .16, LOW + .05), (-L / 2 - .02, s * .16, LOW + .30)], "steel_dk", up=(0, 1, 0), caps=(True, True))
    part.lathe([(.034, TOP + .03), (.034, TOP + .16)], 8, (.02, .20, 0), "steel_dk")
    return part


def wheel():
    """Spoked wheel lying in the XZ plane."""
    part = Part()
    part.sweep([(-.018, -.022), (.018, -.022), (.022, .010), (.0, .024), (-.022, .010)], ring_path(.275, 16), "rubber", up=(0, 1, 0), closed=True)
    part.sweep([(-.013, -.010), (.013, -.010), (.013, .010), (-.013, .010)], ring_path(.245, 16), "steel", up=(0, 1, 0), closed=True)
    part.lathe([(.032, -.045), (.032, .045)], 8, color="steel_dk", axis="Y")
    for i in range(8):
        a = math.tau * (i + .5) / 8
        part.box((.225, .010, .012), (.13 * math.cos(a), 0, .13 * math.sin(a)), "steel", turn=Matrix.Rotation(-a, 3, "Y"))
    return part


def arepa(part, at, r, turn=None, bitten=False):
    """Flat corn cake with toasted patches."""
    n = 9
    rings = []
    for k, z in ((.86, 0), (1, .008), (1, .017), (.86, .025)):
        ring = []
        for i in range(n):
            q = k * (.50 if bitten and i in (2, 3) else .72 if bitten and i in (1, 4) else 1)
            ring.append(Vector((r * q * math.cos(math.tau * i / n), r * q * math.sin(math.tau * i / n), z)))
        rings.append(ring)
    m = Matrix.Translation(at) @ (turn.to_4x4() if turn else Matrix())
    faces = part.loft(rings, "arepa", colors=lambda i, j: "arepa_dk" if i == 1 else None)
    part.move(faces, m)
    for a, b, w in ((.35, .20, .30), (-.30, -.32, .22), (-.25, .42, .16)):
        quad = [(a - w * .6, b - w * .3), (a + w * .5, b - w * .5), (a + w * .6, b + w * .4), (a - w * .4, b + w * .5)]
        part.face([m @ Vector((x * r, y * r, .0265)) for x, y in quad], "arepa_dk")
    return part


def griddle():
    """Round cast-iron plate on its burner; origin under the burner."""
    part = Part()
    part.lathe([(.16, 0), (.19, .05), (.16, .055)], 10, color="steel_dk")
    for i in range(3):
        a = math.tau * i / 3
        part.box((.035, .035, .07), (.17 * math.cos(a), .17 * math.sin(a), .075), "iron")
    part.lathe([(.24, .105), (.265, .115), (.272, .150), (.258, .150), (.250, .125)], 14, color="iron", colors=["iron", "iron_lt", "iron_lt", "iron"])
    for s in (-1, 1):
        part.sweep([(-.009, -.009), (.009, -.009), (.009, .009), (-.009, .009)], [(s * .262, -.05, .13), (s * .315, -.045, .135), (s * .315, .045, .135), (s * .262, .05, .13)], "iron_lt")
    return part


def umbrella(radius=1.05, tall=1.55):
    """Beach umbrella; origin at the foot of its pole, pole along +Z."""
    part = Part()
    n = 8
    part.lathe([(.020, 0), (.020, tall + .02)], 6, color="canvas")
    part.lathe([(.034, tall + .02), (.024, tall + .07), (0, tall + .10)], 6, color="canvas_red")
    profile = [(.02, tall), (.40 * radius, tall - .10), (.78 * radius, tall - .25), (radius, tall - .40)]
    rows = [[Vector((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z)) for i in range(n)] for r, z in profile]
    paint = lambda i, j: "canvas_red" if j % 2 else "canvas"
    outer = part.loft(rows, "canvas", colors=paint, caps=(False, False))
    part.bm.normal_update()
    for f in outer:
        if f.is_valid and f.normal.z < 0:
            f.normal_flip()
    under = [[p * 1 - Vector((0, 0, .012)) for p in row] for row in rows]
    inner = part.loft(under, "canvas", colors=paint, caps=(False, False))
    part.bm.normal_update()
    for f in inner:
        if f.is_valid and f.normal.z > 0:
            f.normal_flip()
    # Scalloped valance, double sided.
    rim = rows[-1]
    for i in range(n):
        a, b = rim[i], rim[(i + 1) % n]
        color = paint(0, i)
        out = Vector(((a + b) / 2).to_tuple()).normalized() * .004
        out.z = 0
        for k in range(3):
            p, q = a.lerp(b, k / 3), a.lerp(b, (k + 1) / 3)
            down = Vector((0, 0, -.11))
            shape = [p, p + down * .75, p.lerp(q, .5) + down, q + down * .75, q]
            part.face([v + out for v in shape], color)
            part.face([v - out for v in reversed(shape)], color)
        # Ribs on the inside.
        part.sweep([(-.006, -.006), (.006, -.006), (.006, .006), (-.006, .006)], [p + Vector((0, 0, -.022)) for p in (rows[0][i], rows[1][i], rows[2][i], rows[3][i])], "steel_dk")
        part.sweep([(-.005, -.005), (.005, -.005), (.005, .005), (-.005, .005)], [Vector((0, 0, tall - .52)), rows[1][i] + Vector((0, 0, -.026))], "steel_dk")
    part.lathe([(.032, tall - .56), (.032, tall - .49)], 6, color="canvas_red")
    return part


def cylinder():
    """Gas cylinder with collar, valve and dents; origin on its base."""
    part = Part()
    part.lathe([(.115, 0), (.115, .045)], 10, color="gas_dk", caps=(True, False))
    part.lathe([(.10, .035), (.150, .075), (.158, .12), (.158, .38), (.145, .44), (.085, .48)], 12, color="gas", colors=["gas_dk", "gas", "gas", "gas", "gas_dk"])
    part.lathe([(.158, .235), (.1605, .240), (.1605, .285), (.158, .290)], 12, color="canvas", caps=(False, False))
    for s in (0, 1, 2):
        a = math.tau * s / 3
        part.box((.022, .10, .14), (.093 * math.cos(a), .093 * math.sin(a), .535), "gas_dk", .004, turn=Matrix.Rotation(a, 3, "Z"))
    part.lathe([(.105, .595), (.118, .60), (.118, .625), (.105, .63)], 12, color="gas_dk")
    part.lathe([(.022, .47), (.022, .55), (.034, .555), (.034, .58), (.012, .585)], 6, color="chrome_dk")
    return part


def condiments():
    """Sauce bottles and a napkin box, all standing on z = 0."""
    part = Part()
    for x, color, cap in ((0, "canvas_red", "canvas"), (.075, "yellow_lt", "canvas_red")):
        part.lathe([(.028, 0), (.031, .01), (.031, .10), (.016, .125), (.014, .135)], 8, (x, 0, 0), color)
        part.lathe([(.016, .135), (.013, .15), (.004, .185)], 6, (x, 0, 0), cap)
    part.box((.14, .10, .07), (.20, .0, .035), "steel_dk", .008)
    part.box((.10, .06, .02), (.20, .0, .078), "paper")
    return part


def tongs():
    part = Part()
    for s in (-1, 1):
        part.sweep([(-.008, -.003), (.008, -.003), (.008, .003), (-.008, .003)], [(0, 0, .012), (.13, s * .022, .012), (.24, s * .012, .012)], "steel")
        part.box((.05, .020, .006), (.258, s * .010, .012), "steel_dk")
    return part


def build():
    root = kit.empty("carrito_arepas")
    objects = [root]

    def put(part, name, at=(0, 0, 0), turn=None):
        obj = part.finish(name, root)
        obj.location = at
        if turn:
            obj.rotation_euler = [math.radians(a) for a in turn]
        objects.append(obj)
        return obj

    put(cabinet(), "cart_body")
    for s, label in ((-1, "left"), (1, "right")):
        put(wheel(), f"cart_wheel_{label}", (AXLE[0], s * (W / 2 + .075), AXLE[1]), (0, 11 * s, 0))
    put(griddle(), "cart_griddle", (-.36, -.02, TOP + .034))
    batch = Part()
    for i, (x, y) in enumerate(((0, 0), (.125, .02), (-.12, .045), (.04, .125), (-.03, -.125), (.115, -.10), (-.14, -.075))):
        arepa(batch, (x, y, .126), .056, Matrix.Rotation(i * 1.7, 3, "Z"))
    put(batch, "cart_arepas", (-.36, -.02, TOP + .034))
    put(umbrella(), "cart_umbrella", (.02, .20, TOP + .04), (3, 4, 10))
    put(cylinder(), "cart_gas", (-L / 2 - .17, 0, LOW + .045))
    put(condiments(), "cart_condiments", (.06, -.24, TOP + .036))
    put(tongs(), "cart_tongs", (.36, -.20, TOP + .061), (0, 0, 20))
    return objects


VIEWS = {
    "front": ((2.2, -3.9, 2.0), (0, 0, 1.10), 45),
    "close": ((-1.2, -2.0, 1.75), (-.05, 0, .92), 45),
    "back": ((-2.9, 3.0, 1.5), (0, 0, 1.05), 45),
    "low": ((.9, -2.9, .75), (0, 0, 1.0), 42),
}

if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    objects = build()
    print("STATS", kit.stats(objects))
    if wanted and wanted[0] == "look":
        for obj in objects[1:]:
            print("STATS", obj.name, kit.stats([obj])[0])
        kit.stage()
        for view in wanted[2:]:
            kit.shoot(os.path.join(wanted[1], f"cart_{view}.png"), *VIEWS[view], samples=24)
    else:
        kit.save_blend("carrito_arepas")
        print("EXPORT", kit.export("carrito_arepas", objects))
