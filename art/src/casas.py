"""House variants for La Candelaria, sharing the joinery of casa_candelaria.

Each layout lists its openings as (kind, x0, x1, z0, z1). Kinds: door, boarded,
shop (open and dark inside), french, shutters, grille and blind (nailed shut).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh
from mathutils import Matrix, Vector

import calle
import casa_candelaria as casa
import kit
from kit import Part, frame, text

V = Vector
SHOP = 2.5                  # depth of the shop rooms
WOOD = dict(wood="wood", wood_dk="wood_dk", wood_lt="wood_lt")
GREEN = dict(wood="green_wood", wood_dk="green_wood_dk", wood_lt="green_wood_lt")
BLUE = dict(wood="blue_wood", wood_dk="blue_wood_dk", wood_lt="blue_wood_lt")

LAYOUTS = {
    # Narrow ochre house with iron balconies; its door has been boarded up.
    "casa_ocre": dict(
        W=2.45, TOP=5.75, FLOOR=3.0, colors=dict(wall="wall_ochre", wall_dk="wall_ochre_dk", base="zocalo_green", trim="wall_white", trim_dk="wall_white_dk", **GREEN),
        openings=[("boarded", -.60, .60, .12, 2.45), ("blind", -2.08, -1.22, 1.0, 2.2), ("grille", 1.10, 1.95, 1.02, 2.2),
                  ("french", -1.75, -.80, 3.06, 5.15), ("french", .80, 1.75, 3.06, 5.15)],
        iron=[(-2.02, -.53), (.53, 2.02)], lamp=-.92, number=("4-15", 2.24), patches=[(.05, 4.15, .55), (2.2, 5.0, .4)], swing=(0, 40)),
    # Wide single-storey shop, looted: open and dark inside.
    "casa_terracota": dict(
        W=3.6, TOP=3.75, FLOOR=None, colors=dict(wall="wall_terra", wall_dk="wall_terra_dk", base="zocalo_grey", trim="wall_white", trim_dk="wall_white_dk", **WOOD),
        openings=[("shop", -1.05, 1.25, .12, 2.55), ("grille", -2.95, -1.75, .98, 2.35), ("door", 2.05, 2.95, .12, 2.42)],
        sign=("TIENDA", .10, 3.02), lamp=1.66, number=("4-31", -1.43), patches=[(-1.42, 1.0, .50), (3.42, 1.55, .55), (-3.3, 2.7, .5)]),
    # Tall white house with blue woodwork and a balcony across its whole front.
    "casa_blanca": dict(
        W=3.0, TOP=5.95, FLOOR=3.1, colors=dict(wall="wall_white", wall_dk="wall_white_dk", base="zocalo_blue", trim="blue_wood_lt", trim_dk="blue_wood", **BLUE),
        openings=[("door", 1.25, 2.35, .12, 2.50), ("grille", -2.30, -1.10, 1.0, 2.25), ("french", -2.15, -1.25, 3.16, 5.35), ("french", -.45, .45, 3.16, 5.35), ("french", 1.25, 2.15, 3.16, 5.35)],
        balcony=(-2.72, 2.72, .80), lamp=.35, number=("4-08", .82), patches=[(-2.72, 1.35, .55), (.15, 1.10, .50)], swing=(52, 0, 0)),
    # Slim green house with a boarded window and a bakery sign.
    "casa_verde": dict(
        W=2.15, TOP=5.25, FLOOR=2.8, colors=dict(wall="wall_green", wall_dk="wall_green_dk", base="zocalo_red", trim="wall_white", trim_dk="wall_white_dk", **WOOD),
        openings=[("shop", -1.55, -.30, .12, 2.38), ("blind", .55, 1.60, .98, 2.15), ("shutters", -1.30, -.45, 3.45, 4.60), ("shutters", .55, 1.40, 3.45, 4.60)],
        sign=("PAN", -.92, 2.62), lamp=.12, number=("4-22", 1.92), patches=[(.15, 4.1, .50), (-1.95, 1.25, .42), (1.95, 3.0, .45)]),
}


def inside(poly, p):
    signs = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(poly, poly[1:] + poly[:1])]
    return all(s >= 0 for s in signs) or all(s <= 0 for s in signs)


def plaster(part, wall, spots, openings, limit, rng):
    """Plaster fallen off the adobe: a ragged hole filled with bricks."""
    F = casa.F
    for x, z, size in spots:
        blobs = []
        for dx, dz, k in ((0, 0, 1), (rng.choice((-1, 1)) * .42, .52, .72)):
            count = 7
            blobs.append([(max(-limit, min(limit, x + dx * size + size * k * rng.uniform(.74, 1.08) * math.cos(math.tau * (i + .3) / count))),
                           max(.82, z + dz * size + size * k * .82 * rng.uniform(.74, 1.08) * math.sin(math.tau * (i + .3) / count))) for i in range(count)])
        for blob in blobs:
            hull = [p.co.xz for p in convex(blob)]
            part.paint(part.cut(wall(), [tuple(p) for p in hull], "Y"), "adobe_dk")
        bed = [f for f in wall() if f[part.color] == kit.NAMES.index("adobe_dk")]
        moved, _ = part.sink(bed, (0, .05, 0), "wall_white_dk")
        shapes = [[tuple(p.co.xz) for p in convex(blob)] for blob in blobs]
        row = math.floor((z - size) / .13)
        while row * .13 < z + size * 1.6:
            zz = row * .13
            xx = x - size * 1.7 + (.15 if row % 2 else 0) + rng.uniform(-.02, .02)
            while xx < x + size * 1.7:
                w = .28
                spots_ = [(xx + s * w * .42, zz + t * .05) for s in (-1, 1) for t in (-1, 1)]
                blocked = any(o[1] - .30 < xx < o[2] + .30 and o[3] - .22 < zz < o[4] + .22 for o in openings)
                if not blocked and all(any(inside(shape, p) for shape in shapes) for p in spots_):
                    m = frame((xx, F + .05, zz), (1, 0, 0), (0, 0, 1))
                    half, tall, out = w / 2 - .010, .056, rng.uniform(.022, .046)
                    ring = lambda k, n: [m @ V(p) for p in ((-half + k, -tall + k, n), (half - k, -tall + k, n), (half - k, tall - k, n), (-half + k, tall - k, n))]
                    part.loft([ring(0, 0), ring(.012, out)], rng.choice(["adobe", "adobe", "adobe", "clay"]), caps=(False, True))
                xx += .30
            row += 1


class convex(list):
    """Convex hull of 2D points, kept as objects with a `.co.xz` pair."""

    class Point:
        def __init__(self, p):
            self.co = V((p[0], 0, p[1]))

    def __init__(self, points):
        points = sorted(set(points))
        turn = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        halves = []
        for run in (points, points[::-1]):
            chain = []
            for p in run:
                while len(chain) > 1 and turn(chain[-2], chain[-1], p) <= 0:
                    chain.pop()
                chain.append(p)
            halves += chain[:-1]
        super().__init__(self.Point(p) for p in halves)


def shell(spec, c, rng):
    part = Part()
    W, D, F, TOP, FLOOR = casa.W, casa.D, casa.F, casa.TOP, casa.FLOOR
    ridge = TOP + D * math.tan(casa.PITCH)
    part.face([(-W, F, 0), (W, F, 0), (W, F, TOP), (-W, F, TOP)], c["wall"])
    part.face([(W, D, 0), (-W, D, 0), (-W, D, TOP), (W, D, TOP)], c["wall_dk"])
    part.face([(W, F, 0), (W, D, 0), (W, D, TOP), (W, 0, ridge), (W, F, TOP)], c["wall"])
    part.face([(-W, D, 0), (-W, F, 0), (-W, F, TOP), (-W, 0, ridge), (-W, D, TOP)], c["wall"])

    def street():
        return [f for f in part.bm.faces if all(abs(v.co.y - F) < 1e-4 for v in f.verts)]

    t = casa.THICK
    shops = [o for o in spec["openings"] if o[0] == "shop"]
    if shops:
        x0, x1, y0, y1, z0, z1 = -W + .2, W - .2, F + t, F + SHOP, .10, (FLOOR or TOP) - .25
        for pts, color in (([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], "tile_d"), ([(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], "inside"),
                           ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], "wall_white_dk"), ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], "wall_white_dk"),
                           ([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], "wall_white_dk"), ([(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)], "inside")):
            part.face(pts, color)
        for _, *box in shops:
            seen = [f for f in part.bm.faces if all(abs(v.co.y - y0) < 1e-4 for v in f.verts)]
            bmesh.ops.delete(part.bm, geom=part.cut(seen, casa.rect(box), "Y"), context="FACES_ONLY")
    for kind, *box in spec["openings"]:
        deep = t if kind == "shop" else .20
        hole, _ = part.sink(part.cut(street(), casa.rect(box), "Y"), (0, deep, 0), c["trim_dk"])
        if kind == "shop":
            bmesh.ops.delete(part.bm, geom=hole, context="FACES_ONLY")
        else:
            part.paint(hole, "inside")

    plain = lambda: [f for f in street() if f[part.color] in (kit.NAMES.index(c["wall"]), kit.NAMES.index("adobe_dk"))]
    plaster(part, plain, spec["patches"], spec["openings"], W, rng)
    # Damp rising from the plinth.
    x = -W
    while x < W - .3:
        w = rng.uniform(.6, 1.3)
        end = min(W, x + w)
        shape = [(x, .80), (end, .80), (end - w * .22, .80 + rng.uniform(.12, .32)), (x + w * .35, .80 + rng.uniform(.18, .46)), (x + .03, .80 + rng.uniform(.08, .2))]
        clean = [f for f in street() if f[part.color] == kit.NAMES.index(c["wall"])]
        if rng.random() < .62:
            part.paint(part.cut(clean, [tuple(p.co.xz) for p in convex(shape)], "Y"), c["wall_dk"])
        x = end + rng.uniform(.1, .5)
    part.tidy(part.bm.faces[:])

    # Plinth, interrupted by every opening that reaches the ground.
    gaps = sorted((o[1] - .16, o[2] + .16) for o in spec["openings"] if o[3] < .5)
    profile = [(-.01, 0), (.06, 0), (.06, .76), (.025, .82), (-.01, .82)]
    part.sweep(profile, [(gaps[-1][1], F, 0), (W, F, 0), (W, D, 0), (-W, D, 0), (-W, F, 0), (gaps[0][0], F, 0)], c["base"])
    for a, b in zip(gaps, gaps[1:]):
        part.sweep(profile, [(a[1], F, 0), (b[0], F, 0)], c["base"])
    if FLOOR:
        part.sweep([(-.01, 0), (.045, .02), (.045, .10), (-.01, .13)], [(-W, F, FLOOR - .25), (W, F, FLOOR - .25)], c["trim"])
    part.sweep([(-.01, 0), (.04, .03), (.09, .13), (.09, .20), (-.01, .20)], [(-W, F, TOP - .20), (W, F, TOP - .20)], c["trim"])
    for kind, *box in spec["openings"]:
        ground = box[2] < .5
        if kind != "grille":
            casa.surround(part, c, box, .15 if ground else .11, .05 if ground else .035, sill=kind in ("shutters", "blind"))
        if ground:
            mid, wide = (box[0] + box[1]) / 2, box[1] - box[0]
            part.box((wide + .44, .46, .12), (mid, F - .20, .06), "stone", .02)
            part.box((wide, .34, .06), (mid, F + .15, .10), "stone_dk")
    # Number tile, meter box and the gutter spout.
    number, tile = spec["number"]
    part.box((.36, .03, .19), (tile, F - .012, 1.92), "wall_white", .008)
    text(part, number, .095, casa.wall_frame(tile, 1.92, .028), "wool_blue", weight=1.5, gap=1.3, lift=.003)
    tube = [(.045 * math.cos(math.tau * (i + .5) / 6), .045 * math.sin(math.tau * (i + .5) / 6)) for i in range(6)]
    part.sweep(tube, [(-W + .14, F - .10, TOP - .15), (-W + .14, F - .10, .42), (-W + .14, F - .24, .26)], "clay", up=(1, 0, 0))
    for z in (1.0, TOP * .52, TOP - .7):
        part.box((.15, .12, .05), (-W + .14, F - .075, z), "iron", .008)
    return part


def iron_balcony(part, x0, x1):
    """Stone slab with a wrought-iron railing."""
    F, floor = casa.F, casa.FLOOR
    deep, mid, span = .52, (x0 + x1) / 2, x1 - x0
    part.box((span, deep, .10), (mid, F - deep / 2, floor - .02), "stone_lt", .015)
    for s in (-1, 1):
        casa.carved_bracket(part, mid + s * span * .36, floor - .07, deep - .06, .34, .12, "stone")
    y = F - deep + .05
    for z, h in ((floor + .96, .035), (floor + .12, .025), (floor + .80, .020)):
        part.box((span - .06, .035, h), (mid, y, z), "iron")
        for s in (-1, 1):
            part.box((.035, deep - .06, h), (mid + s * (span / 2 - .045), F - deep / 2 + .02, z), "iron")
    count = round(span / .125)
    for i in range(count + 1):
        x = x0 + .045 + (span - .09) * i / count
        part.box((.018, .018, .95), (x, y, floor + .50), "iron")
        if i % 2 and i < count:
            part.lathe([(0, -.045), (.030, 0), (0, .045)], 4, (x, y, floor + .46), "iron_lt")
    for s in (-1, 1):
        for k in (1, 2, 3):
            part.box((.018, .018, .95), (mid + s * (span / 2 - .045), F - deep + .05 + k * .115, floor + .50), "iron")
        part.lathe([(.022, 0), (.036, .04), (0, .09)], 6, (mid + s * (span / 2 - .045), y, floor + .97), "iron")


def joinery(spec, c, rng):
    part = Part()
    F = casa.F
    swings = iter(spec.get("swing", ()))
    seed = 40
    for kind, *box in spec["openings"]:
        x0, x1, z0, z1 = box
        mid, wide = (x0 + x1) / 2, x1 - x0
        if kind in ("door", "boarded"):
            for s in (-1, 1):
                leaf = casa.leaf_panel(wide / 2 - .008, z1 - z0 - .02, c, (1.0, .8, 1.1, .8), thick=.06)
                part.add(leaf, frame((x0 if s < 0 else mid + .008, F + .12, z0 + .01), (1, 0, 0), (0, 0, 1)))
                part.lathe([(.035, 0), (.045, .02), (.02, .05)], 8, (mid + s * .09, F + .075, 1.20), "iron", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"))
        if kind == "french":
            casa.french_door(part, c, box, next(swings, 0))
        if kind == "shutters":
            casa.shutter_window(part, c, box, rng)
        if kind == "grille":
            casa.grille_window(part, c, box)
        if kind == "blind":
            for s in (-1, 1):
                leaf = casa.leaf_panel(wide / 2 - .005, z1 - z0, c, (1, 1), glass=(0, 1), thick=.04)
                part.add(leaf, frame((x0 if s < 0 else mid + .005, F + .12, z0), (1, 0, 0), (0, 0, 1)))
        if kind in ("boarded", "blind"):
            seed += 1
            nailed = calle.boards(wide, (z1 - z0) * .92, seed, 5 if kind == "boarded" else 4)
            part.add(nailed, Matrix.Translation((mid, F - .035, z0 + .06)))
        if kind == "shop":
            shop(part, c, box, rng)
    for x0, x1 in spec.get("iron", ()):
        iron_balcony(part, x0, x1)
    if spec.get("sign"):
        words, x, z = spec["sign"]
        wide = .36 * len(words) + .30
        part.box((wide, .07, .50), (x, F - .075, z), c["wood_dk"], .02)
        part.box((wide - .12, .02, .38), (x, F - .115, z), "canvas", .006)
        text(part, words, .25, casa.wall_frame(x, z, .126), "canvas_red", weight=1.35, gap=1.5, lift=.002)
        for s in (-1, 1):
            part.box((.05, .10, .05), (x + s * (wide / 2 - .15), F - .03, z + .22), "iron")
    return part


def shop(part, c, box, rng):
    """Half-lowered roller shutter over a dark room with looted shelves."""
    F = casa.F
    x0, x1, z0, z1 = box
    mid, wide = (x0 + x1) / 2, x1 - x0
    low = z1 - .62
    slats = 7
    for i in range(slats):
        h = (z1 - low) / slats
        z = low + h * (i + .5)
        tilt = .10 if i == 0 else 0
        part.box((wide, .035, h * .92), (mid, F + .12, z + tilt * .1), "steel" if i % 2 else "steel_dk", .008)
    part.box((wide, .05, .06), (mid, F + .12, low - .02), "steel_dk", .01, turn=Matrix.Rotation(math.radians(1.5), 3, "Y"))
    for s in (-1, 1):
        part.box((.05, .07, z1 - z0), (mid + s * (wide / 2 - .025), F + .12, (z0 + z1) / 2), "steel_dk")
    # Shelves at the back, mostly emptied.
    back = F + SHOP - .22
    for k in range(3):
        part.box((wide * 1.2, .32, .04), (mid, back, .62 + k * .52), "plank_dk")
        for i in range(5):
            if rng.random() < .42:
                continue
            x = mid - wide * .5 + wide * i / 4
            h = rng.uniform(.14, .26)
            part.box((.16, .16, h), (x, back - .04, .64 + k * .52 + h / 2), rng.choice(["canvas_red", "yellow", "card", "wall_blue"]), .01)
    for s in (-1, 1):
        part.box((.05, .34, 1.9), (mid + s * wide * .6, back, 1.05), "plank_dk")
    part.box((wide * .55, .45, .95), (mid - wide * .18, F + 1.35, .575), c["wood"], .02)
    part.box((wide * .60, .52, .05), (mid - wide * .18, F + 1.35, 1.07), c["wood_lt"], .01)


def build(name, offset=(0, 0, 0), turn=0, label=None, **changes):
    """Build one layout; keyword arguments replace entries of its spec."""
    spec = {**LAYOUTS[name], **changes}
    c = spec["colors"]
    keep = {k: getattr(casa, k) for k in ("W", "D", "TOP", "FLOOR", "BALCONY", "LAMP")}
    casa.use(W=spec["W"], D=2.6, TOP=spec["TOP"], FLOOR=spec["FLOOR"], LAMP=spec["lamp"], BALCONY=spec.get("balcony"))
    rng = random.Random(sum(map(ord, name)))
    label = label or name
    root = kit.empty(label)
    objects = [root]
    parts = [("walls", shell(spec, c, rng)), ("joinery", joinery(spec, c, rng)), ("lamp", casa.lamp(c)), ("roof", casa.roof(c, rng))]
    if spec.get("balcony"):
        parts.append(("balcony", casa.balcony(c)))
    casa.use(**keep)
    for piece, part in parts:
        objects.append(part.finish(f"{label}_{piece}", root))
    root.location = offset
    root.rotation_euler = (0, 0, math.radians(turn))
    return objects


VIEWS = {
    "front": ((5.0, -12.5, 2.6), (0, -1.4, 2.8), 42),
    "low": ((-3.6, -7.0, 1.6), (.2, -2.6, 2.1), 34),
}

if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted and wanted[0] == "look":
        chosen = [w for w in wanted[2:] if w in LAYOUTS] or list(LAYOUTS)
        for name in chosen:
            kit.reset()
            objects = build(name)
            print("STATS", name, kit.stats(objects))
            kit.stage()
            for view in [w for w in wanted[2:] if w in VIEWS]:
                kit.shoot(os.path.join(wanted[1], f"{name}_{view}.png"), *VIEWS[view], samples=24)
    else:
        for name in LAYOUTS:
            kit.reset()
            objects = build(name)
            print("STATS", kit.stats(objects))
            kit.save_blend(name)
            print("EXPORT", kit.export(name, objects))
