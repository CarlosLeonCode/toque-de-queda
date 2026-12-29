"""Street kit for La Candelaria: cobbles, pavements, posts, cables and litter.

Road and pavement pieces are 4 m long along Y and repeat without a seam.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector

import kit
from kit import GLOW, Part

ROAD, LENGTH, WALK, KERB = 5.0, 4.0, 1.25, .15
V = Vector


def stone(part, x0, x1, y0, y1, rng, color, top=.0, deep=.045, soft=.022, jitter=.010):
    """One cobble: a tilted cap on four sloping sides."""
    gap = .007
    j = lambda: rng.uniform(-jitter, jitter)
    corners = [(x0 + gap + abs(j()), y0 + gap + abs(j())), (x1 - gap - abs(j()), y0 + gap + abs(j())), (x1 - gap - abs(j()), y1 - gap - abs(j())), (x0 + gap + abs(j()), y1 - gap - abs(j()))]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tilt_x, tilt_y = rng.uniform(-.035, .035), rng.uniform(-.035, .035)
    low = [part.bm.verts.new((x, y, top - deep)) for x, y in corners]
    high = [part.bm.verts.new((x + (soft if x < cx else -soft), y + (soft if y < cy else -soft), top + (x - cx) * tilt_x + (y - cy) * tilt_y)) for x, y in corners]
    faces = [part.bm.faces.new(high)] + [part.bm.faces.new((low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i])) for i in range(4)]
    part.paint(faces, color)


def tuft(part, at, size, rng, blades=5):
    for i in range(blades):
        a = math.tau * i / blades + rng.uniform(-.4, .4)
        foot = V(at) + V((size * .22 * math.cos(a), size * .22 * math.sin(a), -.01))
        tip = foot + V((size * .7 * math.cos(a), size * .7 * math.sin(a), size * rng.uniform(.7, 1.2)))
        side = V((-math.sin(a), math.cos(a), 0)) * size * .14
        part.loft([[foot - side, foot + side, foot + V((0, 0, size * .1))], [tip, tip.copy(), tip.copy()]], "leaf" if i % 2 else "leaf_dk")


def road(seed, holes=()):
    """Cobbled carriageway with a flagstone gutter down the middle."""
    part = Part()
    rng = random.Random(seed)
    part.face([(-ROAD / 2, -LENGTH / 2, -.078), (ROAD / 2, -LENGTH / 2, -.078), (ROAD / 2, LENGTH / 2, -.078), (-ROAD / 2, LENGTH / 2, -.078)], "joint")
    rows = 16
    gutter = .24
    for r in range(rows):
        y0, y1 = -LENGTH / 2 + LENGTH * r / rows, -LENGTH / 2 + LENGTH * (r + 1) / rows
        for sign in (-1, 1):
            x, end = gutter, ROAD / 2
            first = True
            while x < end - .02:
                w = rng.uniform(.25, .38) * (rng.uniform(.5, .9) if first and r % 2 else 1)
                first = False
                nxt = x + w
                if end - nxt < .16:
                    nxt = end
                a, b = (x, nxt) if sign > 0 else (-nxt, -x)
                centre = ((a + b) / 2, (y0 + y1) / 2)
                if not any((centre[0] - hx) ** 2 + (centre[1] - hy) ** 2 < hr ** 2 for hx, hy, hr in holes):
                    # The surface falls gently towards the gutter.
                    fall = -.035 * (1 - abs(centre[0]) / (ROAD / 2))
                    tone = rng.choices(["cobble_a", "cobble_b", "cobble_c", "cobble_d"], (5, 4, 3, 2))[0]
                    stone(part, a, b, y0, y1, rng, tone, top=fall + rng.uniform(-.008, .010), deep=.06)
                x = nxt
    slabs = 5
    for i in range(slabs):
        y0, y1 = -LENGTH / 2 + LENGTH * i / slabs, -LENGTH / 2 + LENGTH * (i + 1) / slabs
        stone(part, -gutter, gutter, y0, y1, rng, ("slab_b", "slab_a", "kerb_dk")[i % 3], top=-.052 + rng.uniform(-.004, .004), deep=.03, soft=.018, jitter=.004)
    for hx, hy, hr in holes:
        for _ in range(3):
            a = rng.uniform(0, math.tau)
            tuft(part, (hx + hr * .5 * math.cos(a), hy + hr * .5 * math.sin(a), -.075), .15, rng)
    for _ in range(3):
        tuft(part, (rng.choice((-1, 1)) * (ROAD / 2 - .03), rng.uniform(-1.9, 1.9), -.02), rng.uniform(.07, .12), rng)
    return part


def pavement(seed, broken=False):
    """Raised walk with kerb stones on -X and slabs towards +X; origin at the kerb line."""
    part = Part()
    rng = random.Random(seed)
    part.box((WALK - .10, LENGTH, KERB + .08), ((WALK + .10) / 2, 0, (KERB - .022 - .10) / 2), "joint")
    y = -LENGTH / 2
    cuts = [.9, 1.05, .95, 1.1]
    for i, w in enumerate(cuts):
        faces = part.box((.24, w - .012, KERB + .10), (.12, y + w / 2, KERB / 2 - .05 + rng.uniform(-.004, .004)), "kerb" if i % 2 else "kerb_dk", .022,
                         turn=Matrix.Rotation(rng.uniform(-.006, .006), 3, "Z"))
        if broken and i == 1:
            hit = [f for f in part.bm.faces if f in set(faces)]
            part.move(hit, Matrix.Translation((-.03, 0, -.035)) @ Matrix.Rotation(.05, 4, "X"))
        y += w
    columns, rows = 2, 7
    for c in range(columns):
        for r in range(rows):
            x0 = .25 + (WALK - .25) * c / columns
            x1 = .25 + (WALK - .25) * (c + 1) / columns
            shift = .28 if c else 0
            y0 = max(-LENGTH / 2, -LENGTH / 2 + LENGTH * r / rows - shift)
            y1 = min(LENGTH / 2, y0 + LENGTH / rows) if r < rows - 1 or not c else LENGTH / 2
            if r == 0 and c:
                y1 = -LENGTH / 2 + LENGTH / rows - shift
            if broken and (c, r) in ((1, 3),):
                tuft(part, ((x0 + x1) / 2, (y0 + y1) / 2, KERB - .02), .13, rng)
                tuft(part, (x0 + .1, y0 + .12, KERB - .02), .09, rng)
                stone(part, x0, x0 + .22, y1 - .2, y1, rng, "slab_b", top=KERB, deep=.02, soft=.008)
                continue
            stone(part, x0, x1, y0, y1, rng, rng.choice(["slab_a", "slab_a", "slab_b", "slab_c"]), top=KERB + rng.uniform(-.004, .005), deep=.03, soft=.010, jitter=.003)
    return part


def drain():
    """Round iron cover in a square concrete collar, flush with the cobbles."""
    part = Part()
    n = 16
    square = []
    for i in range(n):
        a = math.tau * (i + .5) / n
        k = .52 / max(abs(math.cos(a)), abs(math.sin(a)))
        square.append(V((k * math.cos(a), k * math.sin(a), 0)))
    circle = lambda r, z: [V((r * math.cos(math.tau * (i + .5) / n), r * math.sin(math.tau * (i + .5) / n), z)) for i in range(n)]
    part.loft([[p + V((0, 0, -.05)) for p in square], [p * .97 + V((0, 0, .022)) for p in square], circle(.40, .024), circle(.39, .006), circle(.365, .006), circle(.355, .026)], "slab_b",
              colors=lambda i, j: ("slab_b", "slab_b", "iron", "iron", "iron_lt")[i], caps=(False, True))
    part.paint([f for f in part.bm.faces if len(f.verts) == n], "iron_lt")
    for r, count in ((.29, 12), (.19, 8), (.09, 4)):
        for i in range(count):
            a = math.tau * (i + .5) / count
            part.box((.045, .085, .014), (r * math.cos(a), r * math.sin(a), .032), "iron", .004, turn=Matrix.Rotation(a, 3, "Z"))
    return part


def lamp_post(tall=3.7):
    """Cast-iron street lamp with a hexagonal lantern."""
    part = Part()
    part.lathe([(.20, 0), (.20, .10), (.15, .16), (.15, .50), (.11, .60), (.125, .66), (.075, .74)], 8, color="iron_green")
    part.lathe([(.062, .70), (.048, tall - .62), (.075, tall - .58), (.075, tall - .52), (.045, tall - .46), (.045, tall - .16), (.13, tall - .10), (.13, tall - .06)], 8, color="iron_green")
    for s in (-1, 1):
        part.sweep([(-.016, -.016), (.016, -.016), (.016, .016), (-.016, .016)], [(0, 0, tall - .72), (s * .16, 0, tall - .60), (s * .30, 0, tall - .66)], "iron_green", up=(0, 1, 0))
        part.lathe([(0, -.03), (.028, 0), (0, .03)], 6, (s * .31, 0, tall - .66), "iron_green")
    part.lathe([(.10, tall - .06), (.185, tall + .34)], 6, color="lamp", slot=GLOW)
    part.lathe([(.22, tall + .33), (.23, tall + .36), (.12, tall + .50), (.05, tall + .54), (.03, tall + .62), (0, tall + .68)], 6, color="iron_green")
    for i in range(6):
        a = math.tau * (i + .5) / 6
        part.sweep([(-.010, -.010), (.010, -.010), (.010, .010), (-.010, .010)], [(.104 * math.cos(a), .104 * math.sin(a), tall - .07), (.190 * math.cos(a), .190 * math.sin(a), tall + .345)], "iron_green", caps=(False, False))
    return part


HOOKS = [(-.72, 6.92), (-.30, 6.92), (.30, 6.92), (.72, 6.92), (.0, 6.05), (.0, 5.80)]   # where cables start: x and height


def utility_pole():
    """Concrete pole with crossarm, insulators and a transformer."""
    part = Part()
    part.lathe([(.17, -.1), (.10, 7.5)], 8, color="slab_a")
    part.lathe([(.174, .0), (.168, .35)], 8, color="kerb_dk", caps=(False, False))
    part.box((1.70, .10, .12), (0, -.13, 6.72), "plank_dk", .012)
    for x, z in HOOKS[:4]:
        part.lathe([(.022, 6.78), (.045, 6.82), (.030, 6.86), (.045, 6.90), (.020, 6.95)], 6, (x, -.13, 0), "zocalo_red")
    for z in (6.05, 5.80):
        part.box((.10, .16, .06), (0, -.15, z), "iron")
    part.lathe([(.21, 0), (.23, .04), (.23, .62), (.21, .66), (.06, .70)], 10, (.40, .02, 5.15), "steel_dk")
    for i in range(5):
        a = math.tau * i / 10 - .6
        part.box((.05, .015, .48), (.40 + .245 * math.cos(a), .02 + .245 * math.sin(a), 5.48), "steel", turn=Matrix.Rotation(a + math.pi / 2, 3, "Z"))
    for x in (.32, .48):
        part.lathe([(.030, 0), (.018, .14)], 6, (x, .02, 5.83), "zocalo_red")
    part.box((.26, .10, .08), (.14, .02, 5.62), "iron")
    part.box((.26, .10, .08), (.14, .02, 5.28), "iron")
    part.box((.20, .10, .30), (0, -.18, 1.75), "steel", .012)
    return part


def cable(part, a, b, sag=.35, radius=.013, steps=9, color="ink"):
    """Hanging cable between two points."""
    a, b = V(a), V(b)
    path = [a.lerp(b, i / steps) - V((0, 0, sag * 4 * (i / steps) * (1 - i / steps))) for i in range(steps + 1)]
    tube = [(radius * math.cos(math.tau * i / 4), radius * math.sin(math.tau * i / 4)) for i in range(4)]
    part.sweep(tube, path, color)


def crate():
    """Slatted fruit crate."""
    part = Part()
    x, y, z = .52, .34, .30
    for sx in (-1, 1):
        for sy in (-1, 1):
            part.box((.035, .035, z), (sx * (x / 2 - .02), sy * (y / 2 - .02), z / 2), "plank_dk")
    for i, h in enumerate((.045, .15, .255)):
        for s in (-1, 1):
            part.box((x, .014, .075), (0, s * (y / 2 + .004), h), ("plank", "plank_lt", "plank")[(i + (s > 0)) % 3], .003)
            part.box((.014, y, .075), (s * (x / 2 + .004), 0, h), ("plank_lt", "plank", "plank")[(i + (s > 0)) % 3], .003)
    for i in range(4):
        part.box((x - .02, .07, .012), (0, -y / 2 + .05 + i * .08, .012), "plank_dk")
    return part


def bottle_crate():
    """Plastic crate for returnable bottles."""
    part = Part()
    x, y, z = .42, .30, .24
    for s in (-1, 1):
        part.box((x, .022, z), (0, s * y / 2, z / 2), "canvas_red", .006)
        part.box((.022, y, z), (s * x / 2, 0, z / 2), "canvas_red", .006)
        part.box((.13, .026, .045), (0, s * y / 2, z - .06), "bus_red_dk")
        part.box((.026, .11, .045), (s * x / 2, 0, z - .06), "bus_red_dk")
    part.box((x - .02, y - .02, .02), (0, 0, .02), "bus_red_dk")
    for i in range(4):
        for j in range(3):
            if (i, j) in ((1, 2), (3, 0), (2, 1)):
                continue
            part.lathe([(.032, .03), (.032, .17), (.013, .23), (.013, .28)], 6, (-.15 + i * .10, -.09 + j * .09, 0), "leaf_dk" if (i + j) % 2 else "wood_dk")
    return part


def rubbish_bag(seed):
    """Tied plastic bag with pinched folds."""
    part = Part()
    rng = random.Random(seed)
    n = 11
    folds = [rng.uniform(.86, 1.12) for _ in range(n)]
    lean = V((rng.uniform(-.05, .05), rng.uniform(-.05, .05), 0))
    rings = []
    for r, z, k in ((.17, 0, .5), (.27, .05, .8), (.31, .17, 1), (.27, .32, 1), (.17, .44, 1.2), (.055, .52, 1.5), (.035, .545, 1), (.085, .61, 2.4), (.10, .64, 2.6)):
        rings.append([V((r * (1 + (folds[i] - 1) * k) * math.cos(math.tau * i / n), r * (1 + (folds[i] - 1) * k) * math.sin(math.tau * i / n), z + (.02 * (folds[i] - 1) * 8 if z > .6 else 0))) + lean * z * 3 for i in range(n)])
    part.loft(rings, "bag", colors=lambda i, j: "bag_lt" if (folds[j] > 1.03 and i in (2, 3, 4)) or i == 5 else None)
    return part


def boards(width, tall, seed, count=5):
    """Planks nailed across an opening, in its (x, z) plane, facing -Y."""
    part = Part()
    rng = random.Random(seed)
    for i in range(count):
        z = tall * (i + .5) / count + rng.uniform(-.05, .05)
        angle = math.radians(rng.uniform(-9, 9))
        w = width + rng.uniform(.10, .34)
        depth = -.022 - .020 * (i % 2)
        h = rng.uniform(.14, .19)
        shape = [(-w / 2, -h / 2), (-w / 2 + .015, -.01), (-w / 2 - .02, h / 2), (w / 2 - .01, h / 2), (w / 2 + .02, .02), (w / 2, -h / 2)]
        m = Matrix.Translation((rng.uniform(-.05, .05), depth, z)) @ Matrix.Rotation(angle, 4, "Y") @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        back = [m @ V((x, y, 0)) for x, y in shape]
        front = [m @ V((x, y, .026)) for x, y in shape]
        part.loft([back, front], ("plank", "plank_lt", "plank_dk")[rng.randrange(3)])
        for s in (-1, 1):
            for dy in (-.035, .035):
                p = m @ V((s * (w / 2 - .09), dy, .027))
                part.box((.018, .008, .018), p, "iron")
    return part


def carton():
    """Open cardboard box with bent flaps."""
    part = Part()
    x, y, z = .46, .36, .30
    ring = lambda k, h: [V((-x / 2 * k, -y / 2 * k, h)), V((x / 2 * k, -y / 2 * k, h)), V((x / 2 * k, y / 2 * k, h)), V((-x / 2 * k, y / 2 * k, h))]
    part.loft([ring(1, 0), ring(1, z), ring(.965, z), ring(.965, .012)], "card", colors=lambda i, j: "card_dk" if i == 2 else None)
    for (a, b), out, drop in (((0, 1), (0, -1), .05), ((2, 3), (0, 1), -.06), ((1, 2), (1, 0), .10), ((3, 0), (-1, 0), -.02)):
        p, q = ring(1, z)[a], ring(1, z)[b]
        d = V((out[0], out[1], 0)) * .15 - V((0, 0, drop))
        n = V((0, 0, .008))
        part.loft([[p, q, q + n, p + n], [p + d, q + d, q + d + n, p + d + n]], "card_dk" if drop > 0 else "card")
    part.box((x + .004, .06, .004), (0, 0, .0), "plank_lt")
    return part


def newspaper(seed):
    """Crumpled sheets with columns of print."""
    part = Part()
    rng = random.Random(seed)
    nx, ny = 4, 3
    pts = [[V(((i / nx - .5) * .56, (j / ny - .5) * .40, .008 + rng.uniform(0, .035) * (1 if 0 < i < nx else .5))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            quad = [pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]]
            part.face(quad, "paper")
            if (i + j) % 3:
                c = sum(quad, V()) / 4
                part.face([c + (p - c) * .72 + V((0, 0, .002)) for p in quad], "shirt_dk")
            part.face([p - V((0, 0, .003)) for p in reversed(quad)], "paper")
    return part


def build():
    """Lay the kit out on a grid, one named object per piece."""
    root = kit.empty("calle")
    objects = [root]
    wires = Part()
    for k, (x, z) in enumerate(HOOKS):
        cable(wires, (x, -.13, z), (x, 11.87, z), .30 + .05 * (k % 3))
    pieces = [("road_a", road(1), (0, 0)), ("road_b", road(2, holes=((1.45, .6, .36),)), (0, 4)), ("pavement_a", pavement(3), (2.5, 0)), ("pavement_b", pavement(4, True), (2.5, 4)),
              ("drain_cover", drain(), (5.4, 0)), ("lamp_post", lamp_post(), (5.4, 2.0)), ("utility_pole", utility_pole(), (7.4, 4.0)), ("cables", wires, (7.4, 4.0)),
              ("crate", crate(), (5.4, -1.4)), ("bottle_crate", bottle_crate(), (6.3, -1.4)), ("carton", carton(), (7.2, -1.4)), ("newspaper", newspaper(5), (6.6, -.5)),
              ("rubbish_bag_a", rubbish_bag(6), (8.1, -1.4)), ("rubbish_bag_b", rubbish_bag(9), (8.8, -1.1)), ("boards", boards(1.2, 2.2, 8), (7.0, 1.2))]
    for name, part, (x, y) in pieces:
        obj = part.finish(f"calle_{name}", root)
        obj.location = (x, y, 0)
        objects.append(obj)
    return objects


VIEWS = {
    "all": ((9.5, -9.0, 5.0), (4.0, .6, .9), 40),
    "road": ((1.6, -5.0, 1.7), (1.0, .4, 0), 35),
    "props": ((7.6, -5.2, 1.9), (7.0, -.4, .45), 42),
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
        # The plain ground would cover the sunken joints of the road.
        kit.bpy.data.objects["stage_ground"].location.z = -.12
        for view in wanted[2:]:
            kit.shoot(os.path.join(wanted[1], f"calle_{view}.png"), *VIEWS[view], samples=24)
    else:
        kit.save_blend("calle")
        print("EXPORT", kit.export("calle", objects))
