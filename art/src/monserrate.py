"""Monserrate: a steep Andean hill with a small white church. Background only."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector, noise

import kit
from kit import Part

V = Vector
WIDE, DEEP = 900, 340            # footprint: the ridge runs along X
NX, NY = 84, 24
SUMMIT = 256
CHURCH = .56                     # scale of the church and the upper station
# Skyline as (x, height); the summit with the church sits near the middle.
SKYLINE = [(-450, 78), (-370, 128), (-300, 170), (-245, 196), (-190, 194), (-135, 212), (-82, 240), (-36, 256), (44, 256), (78, 240),
           (124, 222), (176, 226), (228, 212), (290, 172), (370, 116), (450, 64)]


def skyline(x):
    for (a, h), (b, k) in zip(SKYLINE, SKYLINE[1:]):
        if a <= x <= b:
            return h + (k - h) * (x - a) / (b - a)
    return SKYLINE[0][1]


def height(x, t):
    """Height at `x`, with t from the foot (0) to the ridge (1)."""
    rise = t ** .94
    # Ridged noise that runs down the slope: gullies between sharp spurs.
    spur = 1 - 2.4 * abs(noise.noise(V((x * .015 + 3, t * .55, 0)))) - .9 * abs(noise.noise(V((x * .037 + 9, t * 1.1, 2))))
    rough = noise.noise(V((x * .045, t * 8, 5)))
    envelope = math.sin(math.pi * min(1, t * 1.02)) ** 1.15 if t < 1 else 0
    # Keep the crest smooth under the church, so it is seen from the city.
    envelope *= min(1, max(abs(x - 3) / 75, (1 - t) / .30))
    return max(0, skyline(x) * rise + 34 * spur * envelope + 8 * rough * envelope)


def hill():
    part = Part()
    rng = random.Random(7)
    grid = []
    for j in range(NY + 1):
        t = j / NY
        row = []
        for i in range(NX + 1):
            x = (i / NX - .5) * WIDE
            wobble = 0 if j in (0, NY) else 1
            px = x + rng.uniform(-3.6, 3.6) * wobble
            pt = min(1, max(0, t + rng.uniform(-.016, .016) * wobble))
            row.append(part.bm.verts.new((px, -DEEP + DEEP * pt, height(px, pt) - (4 if j == 0 else 0))))
        grid.append(row)
    back = [part.bm.verts.new((v.co.x, 90, -4)) for v in grid[-1]]
    for j in range(NY):
        for i in range(NX):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            for tri in (((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d))):
                f = part.bm.faces.new(tri)
                f.normal_update()
                at = f.calc_center_median()
                slope = f.normal.z
                patch = noise.noise(V((at.x * .022, at.y * .03, 1.7)))
                if slope < .70 and patch > -.02 and at.z > 60:
                    color = "rock" if rng.random() < .55 else "rock_dk"
                elif patch > .26:
                    color = "hill_e" if rng.random() < .5 else "hill_c"
                elif patch < -.22:
                    color = "hill_d"
                else:
                    color = rng.choice(["hill_a", "hill_a", "hill_b", "hill_c"])
                part.paint([f], color)
    for i in range(NX):
        part.paint([part.bm.faces.new((grid[-1][i], grid[-1][i + 1], back[i + 1], back[i]))], "hill_d")
    return part


def tree(part, at, size, rng):
    """Rounded eucalyptus clump: two stacked faceted crowns."""
    turn = rng.uniform(0, 1)
    color = rng.choice(["hill_b", "hill_d", "hill_a"])
    part.lathe([(size * .30, -size * .15), (size * .48, size * .30), (size * .36, size * .72), (0, size * 1.10)], 5, at, color, phase=turn, colors=["hill_d", color, color], caps=(False, False))


def woods():
    part = Part()
    rng = random.Random(12)
    count = 0
    while count < 640:
        x, t = rng.uniform(-WIDE * .47, WIDE * .47), rng.uniform(.02, .93) ** 1.15
        if noise.noise(V((x * .022, (-DEEP + DEEP * t) * .03, 1.7))) > .12 or (abs(x - 3) < 30 and t > .90):
            continue
        z = height(x, t)
        tree(part, (x, -DEEP + DEEP * t, z - 1), rng.uniform(5.5, 10.5), rng)
        count += 1
    return part


def church():
    """White sanctuary with a bell tower, terrace and side wings."""
    part = Part()
    base = 166
    y = -6
    part.box((66, 26, 20), (3, y, base - 8), "wall_white_dk", taper=(.97, .92))
    part.box((62, 22, 1.2), (3, y, base + 2.2), "slab_c")

    def gabled(x, w, d, wall, rise, oy=0.0, along="Y"):
        part.box((w, d, wall), (x, y + oy, base + 2 + wall / 2), "wall_white")
        eave = 1.0
        if along == "Y":
            for s in (-1, 1):
                a = [V((x, y + oy - d / 2 - eave, base + 2 + wall + rise)), V((x, y + oy + d / 2 + eave, base + 2 + wall + rise)),
                     V((x + s * (w / 2 + eave), y + oy + d / 2 + eave, base + 2 + wall - .4)), V((x + s * (w / 2 + eave), y + oy - d / 2 - eave, base + 2 + wall - .4))]
                part.loft([a, [p + V((0, 0, -.9)) for p in a]], "tile_a")
            for s in (-1, 1):
                part.face([(x - w / 2, y + oy + s * d / 2, base + 2 + wall), (x + w / 2, y + oy + s * d / 2, base + 2 + wall), (x, y + oy + s * d / 2, base + 2 + wall + rise)][::-s], "wall_white")
        else:
            for s in (-1, 1):
                a = [V((x - w / 2 - eave, y + oy, base + 2 + wall + rise)), V((x + w / 2 + eave, y + oy, base + 2 + wall + rise)),
                     V((x + w / 2 + eave, y + oy + s * (d / 2 + eave), base + 2 + wall - .4)), V((x - w / 2 - eave, y + oy + s * (d / 2 + eave), base + 2 + wall - .4))]
                part.loft([a, [p + V((0, 0, -.9)) for p in a]], "tile_b")

    def hole(x, z, w, h, front, color="inside", arch=True):
        top = [(w / 2, h * .72), (w * .28, h), (-w * .28, h), (-w / 2, h * .72)] if arch else [(w / 2, h), (-w / 2, h)]
        part.face([(x + u, front - .06, base + 2 + z + v) for u, v in [(-w / 2, 0), (w / 2, 0)] + top], color)

    gabled(0, 15, 20, 13, 5.5)                          # nave, gable to the city
    gabled(20, 24, 13, 7.5, 3.2, 1.5, "X")              # right wing
    gabled(-17, 15, 12, 7, 3.0, 2, "X")                 # left wing
    front = y - 10
    hole(0, 0, 4.4, 7.5, front)
    hole(0, 9.6, 3.0, 3.6, front)
    part.box((16.4, .8, .9), (0, front - .2, base + 2 + 8.6), "wall_white_dk")
    for x in (12.5, 17.5, 22.5, 27.5):
        hole(x, 1.4, 2.4, 3.8, y + 1.5 - 6.5)
    for x in (-21, -16.5, -12):
        hole(x, 1.4, 2.2, 3.4, y + 2 - 6)
    # Bell tower, standing beside the facade.
    tx, ty = 10.4, front + 3.2
    part.box((7.4, 7.4, 19), (tx, ty, base + 2 + 9.5), "wall_white")
    part.box((8.4, 8.4, 1.0), (tx, ty, base + 2 + 19.2), "wall_white_dk")
    part.box((6.4, 6.4, 6.4), (tx, ty, base + 2 + 22.6), "wall_white")
    part.box((7.4, 7.4, .9), (tx, ty, base + 2 + 26.0), "wall_white_dk")
    part.lathe([(4.8, 0), (2.2, 3.6), (0, 7.4)], 4, (tx, ty, base + 2 + 26.4), "tile_a")
    part.box((.5, .5, 4.4), (tx, ty, base + 2 + 35), "iron")
    part.box((2.4, .5, .5), (tx, ty, base + 2 + 35.6), "iron")
    for z, w, h in ((21.0, 2.6, 4.2), (13.2, 1.8, 3.0), (6.4, 1.8, 3.0)):
        hole(tx, z, w, h, ty - (3.2 if z > 20 else 3.7))
    for z, w, h in ((21.0, 2.6, 4.2),):
        for s in (-1, 1):
            part.face([(tx + s * 3.26, ty + u * s, base + 2 + z + v) for u, v in ((-w / 2, 0), (w / 2, 0), (w / 2, h * .72), (w * .28, h), (-w * .28, h), (-w / 2, h * .72))], "inside")
    part.move(part.bm.faces[:], Matrix.Translation((4, -10, SUMMIT + 1)) @ Matrix.Scale(CHURCH, 4) @ Matrix.Translation((0, 6, -base - 2)))
    return part


def cable_car():
    """Two cables, pylons and a red cabin up the slope."""
    part = Part()
    foot, top = V((-120, -DEEP + 12, height(-120, .05) + 12)), V((-30, -14, SUMMIT + 3))
    spots = [0, .36, .70, 1]
    points = []
    for t in spots:
        p = foot.lerp(top, t)
        ground = height(p.x, 1 + p.y / DEEP) if t < 1 else p.z - 8
        p.z = max(p.z, ground + 14) if t else p.z
        points.append(p)
        if 0 < t < 1:
            part.box((2.2, 2.2, p.z - ground + 4), (p.x, p.y, (p.z + ground - 4) / 2), "steel", taper=(.5, .5))
            part.box((7.5, 1.2, 1.0), (p.x, p.y, p.z), "steel_dk")
    for s in (-1, 1):
        for a, b in zip(points, points[1:]):
            path = [a.lerp(b, k / 5) + V((s * 3, 0, -3.0 * 4 * k / 5 * (1 - k / 5))) for k in range(6)]
            part.sweep([(-.16, -.16), (.16, -.16), (.16, .16), (-.16, .16)], path, "iron")
    cabin = points[1].lerp(points[2], .55) + V((-3, 0, -3.0))
    part.box((4.6, 6.0, 4.6), cabin - V((0, 0, 5.2)), "bus_red", .6)
    part.box((4.7, 6.1, 1.6), cabin - V((0, 0, 4.6)), "glass_lt", 0)
    part.box((.4, .4, 3.2), cabin - V((0, 0, 1.6)), "iron")
    part.box((9, 7, 7), top - V((0, -2, 3.5)), "wall_white", .3)
    part.box((10.5, 8.5, 1.0), top - V((0, -2, -.4)), "tile_b")
    return part


def build():
    root = kit.empty("monserrate")
    return [root] + [part.finish(f"monserrate_{name}", root) for name, part in (("hill", hill()), ("woods", woods()), ("church", church()), ("cable_car", cable_car()))]


VIEWS = {
    "city": ((0, -1080, 2), (0, 0, 130), 45),
    "far": ((0, -1080, 2), (0, 0, 190), 110),
    "church": ((-40, -190, 280), (4, -6, 262), 60),
    "side": ((620, -560, 160), (0, -80, 60), 45),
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
            kit.shoot(os.path.join(wanted[1], f"hill_{view}.png"), *VIEWS[view], samples=24)
    else:
        kit.save_blend("monserrate")
        print("EXPORT", kit.export("monserrate", objects))
