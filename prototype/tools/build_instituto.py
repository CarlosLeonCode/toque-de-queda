"""Bake the institute for the browser: a stretch of Calle 26 with the red buses' station,
and beside it the compound that soldiers guarded and left in a hurry. Its main building is a
comb of 100 by 100 metres and two storeys, as the real one: a low front with the reception,
a long bar, three pavilions behind it and covered ways between them. One enters the
reception, the middle of the bar on both storeys and the cold room in the middle pavilion;
everything else is shut, and looks it.

The pieces come from art/src/instituto.py, instituto_dentro.py, universidad.py and ayuelos.py and from the
delivered models; where everything stands is in instituto_plan.py. Its drawing has the south
above, so the hills are at the left. Day 23 is the only day.

Run: Blender --background --factory-startup --python tools/build_instituto.py -- [look folder [view ...] | nobake] [debug path]
"""
import math
import os
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Matrix

import predio as p
import ayuelos
import calle
import instituto as i
import instituto_cuartos as cuartos
import instituto_26 as i26
import instituto_plan as plan
import kit
import universidad as u
from ayuelos import GRASS, KERB, bar
from instituto_ciudad import CITY
from instituto_26 import BRICK, BRICK_DK, BRICK_LT, CEMENT, CEMENT_DK, JOINT, LEAF, LEAF_DK, PAVE, PAVER, PAVER_DK, PLASTER, PLASTER_DK, ROAD_DK, ROAD_LT, TURF, TURF_DK, bricks
from instituto_26 import ROAD as ASPHALT
from instituto_plan import BAR, BAY, BOOTH, COLD, CROSS, DRIVE, EAST, FALLEN, FENCE, FRONT, GATE, HALL, LINKS, LOW, NECK, OPEN_0, OPEN_1, PAD, PAVILIONS, ROAD, TOP, TOWERS, UP, WING
from kit import Part
from predio import Shell, Zone, across, along, ceiling, centred, cube, face_of, floor, panes, rails, rim, stand, wall

Y0, Y1 = KERB, KERB + UP
TALL = 3.35                      # of the rooms: over their ceilings there is room for pipes
SLAB = UP - TALL
PALE = "wall_white_dk"
p.SHADES.update(R=((ASPHALT,), (1,)), A=(("asphalt",), (1,)), W=((PAVE,), (1,)), G=((TURF,), (1,)), P=(("adobe_dk",), (1,)))
SILL, HEAD = .95, 2.75           # of the long windows
zone = Zone("instituto", (925, 896), plan)
put, doors = zone.stock.put, zone.doors


def low(x, z):
    return p.HEIGHT[p.KINDS[int(zone.ground.kind(p.np.array([x]), p.np.array([z]))[0])]]


# -- buildings from outside ------------------------------------------------------------------------
def windows(front, a, b, sill, head, rng, step=1.05):
    """One unbroken strip of dark windows with thin uprights, as the real front has."""
    n = max(1, round((b - a) / step))
    for k in range(n):
        c, d, tone = a + (b - a) * k / n, a + (b - a) * (k + 1) / n, rng.random()
        front.panel(c, d, sill, head, "seat_dk" if tone < .60 else "ink" if tone < .84 else "glass", .012)
        if tone > .90:                                                                       # blinds that somebody let down
            front.panel(c + .03, d - .03, head - 9 * (tone - .85), head, "curtain", .020)
    for k in range(n + 1):
        v = a + (b - a) * k / n
        front.slab(max(a, v - .025), min(b, v + .025), sill, head, "iron", .05)
    front.slab(a, b, sill - .07, sill + .02, CEMENT, .09)


def mass(name, box, storeys=2, sides="NSEW", real=(), gates=(), blank=(), seed=1, thick=.3, back=None, dado="wall_green", dense=.35, roof=(("bus_grey", "plate", "stone_lt"), (14, 2, 1))):
    """A building in bands: brick, a strip of dark windows, a slab of concrete, and again.
    `real` says where one looks through the windows, `gates` where there is a hole for a
    door, and `blank` where a wall has none: side, storey, from, to (and bottom, top) in
    metres of the plan."""
    rng = random.Random(seed)
    x0, z0, x1, z1 = box
    for side in sides:
        out = Part()
        for k in range(storeys):
            top = k == storeys - 1
            y, high, head = Y0 + UP * k, TOP if top else UP, 2.65 if top else HEAD
            spot = {"S": lambda v: x0 + v, "N": lambda v: x1 - v, "E": lambda v: z1 - v, "W": lambda v: z0 + v}[side]
            long = x1 - x0 if side in "NS" else z1 - z0
            bays = max(1, round(long / BAY))
            w = long / bays
            within = lambda list_, c: any(s == side and k == q and a < c < b for s, q, a, b, *_ in list_)
            what = ["blank" if within(blank, spot(w * (n + .5))) else "real" if within(real, spot(w * (n + .5))) else "gate" if within(gates, spot(w * (n + .5))) else "shut" for n in range(bays)]
            holes = [(*sorted((spot(w * n + .12), spot(w * (n + 1) - .12))), SILL, head) for n in range(bays) if what[n] == "real"] + [g[2:] for g in gates if g[0] == side and g[1] == k]
            a, b = dict(S=((x0, z1), (x1, z1)), N=((x1, z0), (x0, z0)), E=((x1, z1), (x1, z0)), W=((x0, z0), (x0, z1)))[side]
            to = {"S": lambda v: v - x0, "N": lambda v: x1 - v, "E": lambda v: z1 - v, "W": lambda v: v - z0}[side]
            front, _ = wall(out, a, b, y, high, [(*sorted((to(q), to(r))), c, d) for q, r, c, d in holes], thick, BRICK, back, PALE, None, dado, SILL)
            for n in range(bays):
                if what[n] == "real":
                    panes(front, w * n + .12, w * (n + 1) - .12, SILL, head, 4, 1, .10, "iron", "glass", .05, broken=[j for j in range(4) if rng.random() < .14], planks=[j for j in range(4) if k == 0 and rng.random() < .07])
                    front.slab(w * n + .12, w * (n + 1) - .12, SILL - .07, SILL, CEMENT, .09)
            for n, m in p.runs([q == "shut" for q in what]):
                windows(front, w * n + (.55 if n == 0 else .02), w * m - (.55 if m == bays else .02), SILL, head, rng)
                if k == 0 and rng.random() < .8:
                    c = rng.uniform(w * n + 1, w * m - 2.6)
                    front.planks(c, c + 1.7, SILL + .1, head - .1, seed + n, .07, .42)
            # The slabs that run round, brick over the last one, and its unevenness.
            if top:
                front.slab(-.35, long + .35, head, head + .52, CEMENT, .38, 0)
                front.slab(0, long, TOP, TOP + .66, BRICK, .0, -.26)
                front.slab(-.02, long + .02, TOP + .66, TOP + .72, BRICK_LT, .03, -.30)
                bricks(front, 0, long, head + .52, TOP + .66, seed, dense)
            else:
                front.slab(-.22, long + .22, UP - .62, UP, CEMENT, .26, 0)
                bricks(front, 0, long, head, UP - .62, seed + 1, dense)
            ways = [tuple(sorted((to(g[2]), to(g[3])))) for g in gates if g[0] == side and g[1] == k]
            for n in range(bays):
                if what[n] == "blank":
                    bricks(front, w * n, w * (n + 1), SILL, head, seed + n, dense, False, gaps=ways)
            bricks(front, 0, long, 0, SILL - .07, seed + 2, dense, False, gaps=ways)
            if not k:
                shown = [(0, long)]
                for c, d in sorted(tuple(sorted((to(g[2]), to(g[3])))) for g in gates if g[0] == side and g[1] == 0 and g[4] == 0):
                    a0, b0 = shown.pop()
                    shown += [(a0, c), (d, b0)]
                for c, d in shown:
                    if d - c > .1:
                        front.slab(c, d, -.1, .16, CEMENT_DK, .05)
        centred(out.finish(f"out_{name}_{side}"))
    lid = Part()
    h = Y0 + UP * (storeys - 1) + TOP
    floor(lid, (x0, z0, x1, z1), h + .02, roof[0], step=3, weights=roof[1], seed=seed)
    for _ in range(round((x1 - x0) * (z1 - z0) / 200)):                                      # tanks and vents
        a, c, s = rng.uniform(x0 + 2, x1 - 2), rng.uniform(z0 + 2, z1 - 2), rng.uniform(.5, 1.3)
        cube(lid, a - s, c - s * .7, a + s, c + s * .7, h, h + rng.uniform(.5, 1.3), rng.choice(("steel", "bus_grey", CEMENT)))
    centred(lid.finish(f"out_{name}_roof"))


def front_row(name, x0, x1, seed):
    """What one sees of the institute from the avenue: below, dark glass set back in the
    shade; over it a slab, a band of brick, the strip of windows, a slab and brick again."""
    rng, out, z, long = random.Random(seed), Part(), FRONT[1], x1 - x0
    low = face_of(out, (x1, z + 1.2), (x0, z + 1.2), Y0)
    low.panel(0, long, 0, .30, BRICK_DK)
    n = round(long / 1.55)
    for k in range(n):
        a, b, tone = long * k / n, long * (k + 1) / n, rng.random()
        low.panel(a, b, .30, UP - .62, "ink" if tone < .45 else "seat_dk" if tone < .86 else "glass", .0)
        low.slab(a, min(long, a + .07), 0, UP - .62, "iron", .06)
        if tone > .93:
            low.planks(a + .1, b - .1, .5, 2.4, seed + k, .07, .42)
    low.slab(0, long, 2.55, 2.63, "iron", .05)
    cube(out, x0, z - .16, x1, z + 1.3, Y1 - .62, Y1, CEMENT)
    front, _ = wall(out, (x1, z), (x0, z), Y1, TOP, [], .3, BRICK, None, PALE)
    windows(front, .5, long - .5, 1.05, 2.68, rng, 1.05)
    front.slab(0, long, 2.68, 3.22, CEMENT, .30, 0)
    front.slab(0, long, TOP, TOP + .66, BRICK, .0, -.26)
    front.slab(0, long, TOP + .66, TOP + .72, BRICK_LT, .03, -.30)
    bricks(front, 0, long, 0, .98, seed, 1.5)
    bricks(front, 0, long, 3.22, TOP + .66, seed + 1, 1.5)
    centred(out.finish(f"out_{name}_N"))


def passage(name, box):
    """A way between two pavilions: open between columns, and a glass passage above it."""
    x0, z0, x1, z1 = box
    part, east = Part(), x1 - x0 > z1 - z0
    long, wide = (x1 - x0, z1 - z0) if east else (z1 - z0, x1 - x0)
    n = max(2, round(long / 4))
    for k in range(n + 1):
        v = .35 + (long - .7) * k / n
        for s in (.12, wide - .12):
            a, c = (x0 + v, z0 + s) if east else (x0 + s, z0 + v)
            cube(part, a - .13, c - .13, a + .13, c + .13, Y0, Y1 - .62, CEMENT)
    g = .35
    cube(part, *((x0, z0 - g, x1, z1 + g) if east else (x0 - g, z0, x1 + g, z1)), Y1 - .62, Y1, CEMENT)
    cube(part, x0, z0, x1, z1, Y1, Y1 + 3.0, BRICK)
    cube(part, *((x0, z0 - g, x1, z1 + g) if east else (x0 - g, z0, x1 + g, z1)), Y1 + 2.9, Y1 + TOP - .1, CEMENT)
    for a, b in ((((x0, z1), (x1, z1)), ((x1, z0), (x0, z0))) if east else (((x1, z1), (x1, z0)), ((x0, z0), (x0, z1)))):
        front = face_of(part, a, b, Y1)
        windows(front, .05, front.long - .05, .9, 2.65, random.Random(long), 1.3)
    centred(part.finish(f"out_way_{name}"))


def tower(name, x, z, foot=True):
    """The round stair towers at the ends of the pavilions, white from above: shut, with
    slits for light."""
    part, r = Part(), 2.6
    tall = UP + TOP + 1.5
    part.lathe([(r, 0), (r, tall)], 18, color="wall_white", caps=(False, False))
    part.lathe([(r + .16, tall), (r + .16, tall + .35), (0, tall + .45)], 18, color="bus_grey", caps=(True, False))
    part.lathe([(r + .06, 0), (r + .06, .4)], 18, color=CEMENT_DK, caps=(False, False))
    for k in range(6):
        a = math.tau * (k + .25) / 6
        part.box((.05, .34, 5.6), ((r + .005) * math.cos(a), (r + .005) * math.sin(a), 4.8), "seat_dk", turn=ayuelos.Z(math.degrees(a)))
        b = a + .5
        part.box((.04, .5, 1.4), ((r - .005) * math.cos(b), (r - .005) * math.sin(b), tall - .75), "wall_white_dk", turn=ayuelos.Z(math.degrees(b)))
    stand(part, f"solid_block_tower_{name}", x, z, 0, Y0)


def hangar(name, box, color, sheet, dark, tall=3.4):
    """The low sheds at the side of the junction: a roof of ribbed sheet over plain walls."""
    x0, z0, x1, z1 = box
    part, mid = Part(), (x0 + x1) / 2
    for n, (a, b) in enumerate((((x0, z1), (x1, z1)), ((x1, z1), (x1, z0)), ((x1, z0), (x0, z0)), ((x0, z0), (x0, z1)))):
        front, _ = wall(part, a, b, Y0, tall, [], .2, color, None)
        front.slab(0, front.long, 0, .3, CEMENT_DK, .04)
        if n % 2:
            for k in range(round(front.long / 5)):
                front.panel(5 * k + 1.2, min(front.long - .4, 5 * k + 3.8), 1.6, 2.6, "seat_dk", .02)
        else:
            v = front.long / 2
            front.shutter(v - 1.6, v + 1.6, 0, 2.7, .02)
            part.face([front.at(0, tall), front.at(front.long, tall), front.at(v, tall + 1.7)], color)
    n = round((z1 - z0) / 1.0)
    for k in range(n):
        a, b = z0 - .3 + (z1 - z0 + .6) * k / n, z0 - .3 + (z1 - z0 + .6) * (k + 1) / n
        for q in (x0 - .4, x1 + .4):
            quad = [(q, -b, tall + Y0 - .1), (q, -a, tall + Y0 - .1), (mid, -a, tall + Y0 + 1.75), (mid, -b, tall + Y0 + 1.75)]
            part.face(quad if q > mid else quad[::-1], sheet if k % 2 else dark)
    centred(part.finish(f"out_shed_{name}"))


def on_the_roof():
    """The cream blocks with a brick shaft between them that look over the entrance."""
    part, h, z = Part(), Y0 + UP + TOP, 95.6
    cube(part, 76.8, z, 86.0, z + 7, h, h + 2.75, "wall_white")
    cube(part, 76.6, z - .25, 86.2, z + 7.1, h + 2.75, h + 2.95, "wall_white_dk")
    front = face_of(part, (86, z), (76.8, z), h)
    windows(front, .4, 5.4, .85, 2.2, random.Random(3), .9)
    for u_ in (6.1, 7.9):
        front.slab(u_, u_ + .55, .25, 2.2, "ink", .02)
    for u_ in (7.1, 8.8):
        a = front.at(u_, 2.0, .02)
        part.lathe([(.16, 0), (.16, .05)], 10, (a.x, a.y, a.z), "ink", "Y")
    cube(part, 67.6, z + .4, 74.6, z + 7, h, h + 3.2, "wall_white")
    cube(part, 67.4, z + .1, 74.8, z + 7.1, h + 3.2, h + 3.38, "wall_white_dk")
    cube(part, 74.6, z - .6, 76.8, z + 3, h, h + 3.6, BRICK_DK)
    cube(part, 74.9, z - .2, 76.3, z + 2, h + 3.6, h + 3.75, "iron_lt")
    rails(part, [(69.4, 92.0), (85, 92.0)], h, .95, "steel_dk", post=1.6, bars=2)
    for x, t in ((75.2, 2.6), (77.6, 2.0), (70.4, 1.2)):
        bar(part, (x, -z - 1, h + 3), (x, -z - 1, h + 3.5 + t), .035, "steel_dk")
        for k in range(3):
            bar(part, (x - .55 + .12 * k, -z - 1, h + 3.3 + t - .28 * k), (x + .55 - .12 * k, -z - 1, h + 3.3 + t - .28 * k), .02, "steel_dk")
    for x in (72.6, 80.8):                                                                   # two floodlights on the edge
        part.box((.5, .3, .35), (x, -92.0, h + 1.15), "iron", turn=ayuelos.Z(20))
    centred(part.finish("out_roof_houses"))


def outside():
    n0, n1 = NECK[0], NECK[2]
    front_row("front_w", FRONT[0], 69, 3)
    front_row("front_e", 85, FRONT[2], 4)
    mass("front_w", (FRONT[0], FRONT[1], 69, FRONT[3]), sides="SW", seed=3, dense=.8)
    mass("front_e", (85, FRONT[1], FRONT[2], FRONT[3]), sides="SE", seed=4, dense=.8)
    on_the_roof()
    mass("bar", BAR, seed=5, back=PLASTER, dado="wall_green",
         real=[("N", 0, 47, 71), ("N", 0, 83, 107), ("N", 1, 59, 95), ("S", 0, 51, 75), ("S", 0, 79, 103), ("S", 1, 59, 75), ("S", 1, 79, 95)],
         gates=[("N", 0, n0 + .3, n1 - .3, 0, 2.95), ("S", 0, 75.9, 78.1, 0, 2.3), ("S", 0, *HUIDA, 0, 2.15)],
         blank=[("S", 0, 43, 51), ("S", 0, 103, 111), ("S", 1, 43, 51), ("S", 1, 75, 79), ("S", 1, 103, 111)])
    for name, r, seed in zip("abc", PAVILIONS, (11, 12, 13)):
        middle, sides = (r[0] + r[2]) / 2, []
        for side in "EW":
            if (name, side) not in (("a", "W"), ("c", "E")):
                sides += [(side, 0, 148, 152), (side, 1, 148, 152)]
        ends = [("N", 1, middle - 4, middle + 4), ("N", 0, middle - 4, middle + 4), ("S", 0, middle - 4, middle + 4), ("S", 1, middle - 4, middle + 4)]
        dark = (("zocalo_grey", CEMENT_DK), (5, 1)) if name == "b" else (("bus_grey", "plate", "stone_lt"), (14, 2, 1))
        if name == "b":
            mass("pavilion_b", r, seed=seed, back=PLASTER, real=[("E", 0, 120, 140), ("W", 0, 120, 128), ("W", 0, 136, 144), ("N", 0, 69, 73), ("N", 0, 81, 85)],
                 gates=[("N", 0, 76.1, 77.9, 0, 2.2), ("E", 0, 141.4, 142.6, 0, 2.15)], blank=[*sides, *ends, ("W", 0, 128, 136), ("E", 0, 140, 144)], roof=dark)
        else:
            mass(f"pavilion_{name}", r, seed=seed, blank=[*sides, *ends], roof=dark)
        ends = Part()
        cube(ends, middle - 1.3, r[3], middle + 1.3, 179.2, Y0, Y0 + UP + TOP, BRICK)
        centred(ends.finish(f"out_end_{name}"))
        letter = Part()
        face_of(letter, (r[2], r[1]), (r[0], r[1]), Y0).words("PABELLÓN " + name.upper(), 3.0, 1.9, .42, "wall_white", .03, weight=1.5)
        centred(letter.finish(f"out_name_{name}"))
    for n, r in enumerate((*LINKS, *CROSS)):
        passage(n, r)
    for n, (x, z) in enumerate(TOWERS):
        tower(n, x, z)
    mass("wing", WING, sides="NEW", seed=21, blank=[("N", 0, 75, 79)])
    mass("low_0", LOW[0], 1, seed=31, dense=.3)
    hangar("ribbed", LOW[1], BRICK, "zocalo_grey", "iron_lt")
    hangar("blue", LOW[2], "wall_white_dk", "wall_blue", "wall_blue_dk", 3.0)
    extra = Part()
    front = face_of(extra, (WING[2], WING[1]), (WING[0], WING[1]), Y0)
    front.shutter(48.4, 51.6, 0, 2.6, .02)
    front.words("BLOQUE 2", 50, 3.2, .34, "wall_white", .03, weight=1.5)
    centred(extra.finish("out_shutters"))
    for n, z in enumerate((129.6, 132, 134.4)):
        put("solid_condenser", i.condenser, 68.2, z, -90, GRASS)


# -- the reception -----------------------------------------------------------------------------------
def mural(front, u, v, wide, tall):
    """Ours: the hills, the sun, the river and three drops, in the colours of a school wall."""
    a, b = u - wide / 2, v - tall / 2
    q = lambda points, color, o: front.part.face([front.at(a + wide * x, b + tall * y, o) for x, y in points], color)
    front.slab(a - .08, a + wide + .08, b - .08, b + tall + .08, "iron_lt", .03)
    q([(0, 0), (1, 0), (1, 1), (0, 1)], "aguamarina", .035)
    q([(.70 + .14 * math.cos(math.tau * k / 12), .76 + .12 * math.sin(math.tau * k / 12)) for k in range(12)], "yellow", .040)
    q([(0, .30), (.62, .30), (.30, .78)], "zocalo_green", .042)
    q([(.35, .30), (1, .30), (1, .55), (.72, .70)], "hill_c", .044)
    q([(0, 0), (1, 0), (1, .34), (0, .34)], "zocalo_red", .046)
    q([(.10, 0), (.45, 0), (.62, .34), (.52, .34)], "wall_blue", .048)
    for n, x in enumerate((.18, .72, .88)):
        q([(x, .10), (x + .05, .15), (x + .035, .21), (x, .29), (x - .035, .21), (x - .05, .15)], ("plate", "orange", "yellow")[n], .050)


def hall():
    """Two storeys high behind the portal, and the neck that leads to the bar."""
    y, tall = Y0, UP + TOP
    x0, z0, x1, z1 = HALL
    out = Part()
    front, _ = wall(out, (85, 84), (69, 84), y, tall, [(6.7, 9.3, 0, 2.5), (5.1, 6.5, .12, 2.5), (9.5, 10.9, .12, 2.5), (5.1, 10.9, 2.75, 6.6)], .3, "seat_dk", PLASTER, "bus_grey")
    panes(front, 5.1, 6.5, .12, 2.5, 1, 1, .12, "bus_grey", "glass_lt", .08)
    panes(front, 9.5, 10.9, .12, 2.5, 1, 1, .12, "bus_grey", "glass_lt", .08, broken=(0,))
    panes(front, 5.1, 10.9, 2.75, 6.6, 4, 2, .12, "bus_grey", "glass", .08, broken=(2,), planks=(7,))
    # The portal: brick on both sides, a heavy beam, and two columns that rise over it.
    for a, b in ((-1.0, 5.0), (11.0, 17.0)):
        front.slab(a, b, 0, 6.75, BRICK, 1.0, 0)
    face = face_of(out, (86, 83.0), (68, 83.0), y)
    for n, (a, b) in enumerate(((0, 6), (12, 18))):
        bricks(face, a, b, .1, 6.7, 40 + n, 1.3)
        face.slab(a, b, 0, .16, CEMENT_DK, .05)
    front.slab(-1.4, 17.4, 6.75, 7.80, "stone_lt", 1.35, 0)
    front.slab(-1.4, 17.4, 6.70, 6.80, CEMENT_DK, 1.30, 0)
    for u_ in (4.0, 12.0):
        front.slab(u_ - .36, u_ + .36, 0, 9.05, "stone_lt", 2.0, 1.1)
        front.slab(u_ - .44, u_ + .44, 0, .3, CEMENT_DK, 2.08, 1.0)
    front.slab(0, 16, 7.80, tall + .10, CEMENT_DK, .3, 0)
    i.shield(out, face, 3.1, 4.5, 1.0)
    mural(face, 15.0, 3.7, 2.5, 3.4)
    centred(out.finish("out_hall_N"))
    back = Part()
    front, _ = wall(back, (69, 91.6), (85, 91.6), y, tall, [(2.3, 13.7, 0, 2.95), (2.3, 13.7, 5.0, 7.0)], .3, BRICK, PLASTER, PALE)
    panes(front, 2.3, 13.7, 5.0, 7.0, 10, 1, .10, "iron", "glass", .05, broken=(4,))
    front.slab(0, 16, tall - .1, tall + .3, CEMENT, .3)
    across(back, 69.1, z0, z1, y, tall, out=None, back=PLASTER, dado_back="wall_blue", line=1.1)
    across(back, x1, z0, z1, y, tall, back=None, out=PLASTER, dado="wall_blue", line=1.1)
    centred(back.finish("in_hall_walls"))
    flat = Part()
    floor(flat, (x0, z0, x1, z1), y, ("bus_grey", "steel"), step=1.0)
    floor(flat, (71.3, z1, 82.7, 95.3), y, ("bus_grey", "steel"), step=1.0)
    ceiling(flat, (x0, z0, x1, z1), y + tall - .3, PLASTER)
    ceiling(flat, (71.3, z1, 82.7, 95.3), y + TALL, PLASTER)
    floor(flat, (69, 84, 85, 91.6), y + tall + .02, ("bus_grey", "plate"), step=4, weights=(6, 1))
    cube(flat, 70.6, 91.6, 83.4, 95, y + UP - .2, y + UP + .1, CEMENT)
    centred(flat.finish("in_hall_floor"))
    neck = Part()
    for a, b in (((71, 91.6), (71, 95)), ((83, 95), (83, 91.6))):
        front, _ = wall(neck, a, b, y, UP - .1, [(.4, 3.0, SILL, HEAD)], .3, BRICK, PLASTER, PALE, None, "wall_blue", SILL)
        panes(front, .4, 3.0, SILL, HEAD, 3, 1, .10, "iron", "glass", .05)
    centred(neck.finish("in_neck"))
    zone.inside += [(x0, z0, x1, z1, y, y + tall), (71.3, z1, 82.7, 95.3, y, y + TALL)]
    doors.pair("entrada", 77.0, 84.16, y, 2.6, 2.47, "x", 1, "glass", left=(.0, .8))

    put("solid_arch", i.arch, 75.6, 86.0, 0, y)
    put("solid_arch", None, 79.6, 86.2, 12, y)
    stand(i.scanner(), "solid_scanner", 82.6, 86.1, 90, y)
    stand(i.reception(), "solid_reception", 72.2, 88.6, 0, y)
    stand(u.lantern(), "solid_lamp_lobby", 73.4, 88.6, 0, y + 1.08)
    put("solid_swivel", u.swivel, 71.6, 89.8, 160, y)
    put("solid_wheelchair", i.wheelchair, 80.8, 89.8, 40, y)
    put("solid_suit_0", lambda: i.suit(0), 77.4, 87.6, 70, y)
    put("solid_bin", i.bin_, 74.0, 85.0, 180, y)
    for x, z, turn in ((83.9, 89.6, -90),):
        put("solid_waiting", u.waiting, x, z, turn, y)
    put("solid_machine", lambda: u.machine("MECATO"), 70.0, 85.6, 90, y)
    put("solid_planter", lambda: ayuelos.planter(2, 1.5), 70.6, 90.6, 0, y)
    look("mira_escaner", 82.6, 86.1, y + 1.7, "Mirar el escáner", "Apagado hace días. Ya nadie revisaba a la entrada.", .6)
    papers(y, ((78.6, 90.4), (75.0, 87.4), (80.8, 87.8), (76.4, 93.6)), 2)
    zone.thing("in-sede-agua", "agua", 71.2, 88.5, y + 1.4)
    zone.checks["reception"] = (77.6, 89, y)


# -- and inside ----------------------------------------------------------------------------------------
def holes(*spots, tall=2.15, wide=1.0):
    """Door holes in a wall, by their middles."""
    return [(c - wide / 2, c + wide / 2, 0, tall) for c in spots]


def vents(*spans):
    """High openings that let into the corridor what light there is."""
    out = []
    for a, b in spans:
        n = max(1, round((b - a) / 2.4))
        out += [(a + .1 + (b - a) * k / n, a - .1 + (b - a) * (k + 1) / n, 2.55, 3.05) for k in range(n)]
    return out


def storey(name, y, tall, alongs, acrosses, dado, tiles, rect, floors=(), roofs=(), plaster=PLASTER):
    """The rooms of a storey: walls that run east by their z, walls that run south by their x."""
    looks = dict(out=plaster, back=plaster, dado=dado, dado_back=dado, line=1.1)
    part = Part()
    floor(part, rect, y, tiles, floors, step=1.0)
    ceiling(part, rect, y + tall, plaster, roofs)
    for hole in roofs:
        rim(part, hole, y + tall, y + tall + SLAB)
    centred(part.finish(f"in_{name}_floor"))
    part = Part()
    for z, a, b, open_ in alongs:
        along(part, z, a, b, y, tall, open_, **looks)
    centred(part.finish(f"in_{name}_along"))
    part = Part()
    for x, a, b, open_ in acrosses:
        across(part, x, a, b, y, tall, open_, **looks)
    centred(part.finish(f"in_{name}_across"))


def labels(name, y, south=(), north=(), color="wall_blue_dk"):
    """Names over doors: on faces that look south, z and words with their x; on those that
    look north, the same."""
    part = Part()
    for z, words in south:
        side = face_of(part, (0, z), (200, z), y)
        for text, x in words:
            side.slab(x - .8, x + .8, 2.22, 2.48, color, .03, 0, .005)
            side.words(text, x, 2.35, min(.15, 1.45 / len(text) * 1.25), "plate", .034)
    for z, words in north:
        side = face_of(part, (200, z), (0, z), y)
        for text, x in words:
            side.slab(200 - x - .8, 200 - x + .8, 2.22, 2.48, color, .03, 0, .005)
            side.words(text, 200 - x, 2.35, min(.15, 1.45 / len(text) * 1.25), "plate", .034)
    centred(part.finish(f"in_names_{name}"))


def look(name, x, z, y, words, line, radius=.45):
    zone.look_at(name, x, z, y, words, line, radius)


def papers(y, spots, seed=1):
    rng = random.Random(seed)
    for n, (x, z) in enumerate(spots):
        put(f"paper_{n % 3}", lambda: calle.newspaper(n), x, z, rng.uniform(0, 360), y + .012)


def way_out(x, z, y, turn, room, strength=1.0):
    """An emergency light on a wall, and what it gives to its room."""
    put("paper_emergency", i.emergency, x, z, turn, y + 2.72 if turn % 180 == 0 else y + 2.5)
    a = math.radians(turn)
    zone.glows.append((x + .25 * math.sin(a), z + .25 * math.cos(a), y + 2.4, strength, room))


def ceiling_lamp(name, x, z, y, room, turn=0, strength=.55, tall=TALL):
    """A tube of those that still flicker. Its name decides whether it has power."""
    stand(i.tube(), name, x, z, turn, y + tall)
    zone.glows.append((x, z, y + tall - .3, strength, room))


def shut_end(part, x, turn, y, seed):
    """The fire doors at an end of the corridor, chained and boarded up."""
    side = face_of(part, (x, 102.2), (x, 104.8), y) if turn > 0 else face_of(part, (x, 104.8), (x, 102.2), y)
    for a, b in ((.35, 1.27), (1.33, 2.25)):
        side.slab(a, b, 0, 2.2, "zocalo_red", .05)
        side.slab(a + .12, b - .12, 1.2, 1.8, "ink", .06)
    side.planks(.3, 2.3, .5, 1.9, seed, .10, .5)
    side.words("CERRADO", 1.3, 2.42, .20, "zocalo_red", .02, weight=1.5)


def inside():
    a0, z0, a1, z1 = OPEN_0
    b0, b1 = OPEN_1[0], OPEN_1[2]
    sx, sz, wide, deep = plan.STAIRS
    well = (sx - wide / 2, sz - deep, sx + wide / 2, sz)
    storey("bar_0", Y0, TALL, [
        (102.2, a0, 71.1, holes(53, 65) + vents((47.4, 58.8), (59.2, 70.8))), (102.2, 82.9, a1, holes(89, 101) + vents((83.2, 94.8), (95.2, 106.6))),
        (105.0, a0, a1, holes(57, 69, 85, 99) + [(75.2, 78.8, 0, 2.7)] + vents((47.4, 62.8), (63.2, 74.8), (79.2, 90.8), (91.2, 106.6))),
    ], [
        (46.9, z0, z1, []), (106.9, z0, z1, []), (58.9, z0, 102.0, []), (70.9, z0, 102.0, []), (82.9, z0, 102.0, []), (94.9, z0, 102.0, holes(100.6)),
        (62.9, 105.0, z1, holes(106.4)), (74.9, 105.0, z1, []), (78.9, 105.0, z1, []), (90.9, 105.0, z1, []),
    ], "wall_green", ("bus_grey", "steel"), (a0, z0, a1, z1), roofs=[well])
    storey("bar_1", Y1, TALL, [
        (102.2, b0, 71.1, holes(65) + vents((59.4, 70.8))), (102.2, 82.9, b1, holes(89, wide=1.5) + vents((83.2, 94.6))),
        (105.0, b0, b1, holes(67) + [(75.2, 78.8, 0, 2.7)] + holes(87, wide=1.5) + vents((59.4, 74.8), (79.2, 94.6))),
    ], [
        (b0 - .1, z0, z1, []), (b1 - .1, z0, z1, []), (70.9, z0, 102.0, []), (82.9, z0, 102.0, []), (74.9, 105.0, z1, []), (78.9, 105.0, z1, []),
    ], "wall_blue", ("steel", "bus_grey"), (b0, z0, b1, z1), floors=[well])
    zone.flight("altos", (sx, sz), "N", wide, deep, Y0, UP, open_="R")
    fences = Part()
    rails(fences, [(well[2] + .06, z0 + .1), (well[2] + .06, sz)], Y1, 1.02, "iron", post=1.35, bars=3)
    centred(fences.finish("in_rail_up"))
    zone.storey("piso_2", OPEN_1, Y1, (78.0, 103.4))
    zone.inside += [(a0, z0, a1, z1, Y0, Y0 + UP), (b0, z0, b1, z1, Y1, Y1 + UP)]
    ends = Part()
    shut_end(ends, 47.1, -1, Y0, 1)
    shut_end(ends, 106.9, 1, Y0, 2)
    shut_end(ends, b0 + .1, -1, Y1, 3)
    shut_end(ends, b1 - .1, 1, Y1, 4)
    front = face_of(ends, (78.6, 111.7), (75.4, 111.7), Y1)                                  # the passage to the next pavilion
    for c, d in ((.5, 1.58), (1.62, 2.7)):
        front.slab(c, d, 0, 2.2, "steel", .05)
        front.slab(c + .15, d - .15, 1.1, 1.9, "ink", .06)
    front.words("PABELLÓN B", 1.6, 2.5, .24, "wall_blue_dk", .02, weight=1.5)
    front.slab(.4, 2.8, .98, 1.06, "iron", .12, .05)
    centred(ends.finish("in_shut_ends"))
    labels("0", Y0, [(105.0, ())], [(104.8, (("ARCHIVO", 57), ("REGISTRO", 69), ("PABELLÓN B", 77), ("GUARDIA", 85), ("LABORATORIO 3", 99)))])
    labels("0b", Y0, [(102.2, (("MUESTRAS", 53), ("FARMACIA", 65), ("LABORATORIO 1", 89), ("LABORATORIO 2", 101)))], [])
    labels("1", Y1, [(102.2, (("DIRECCIÓN", 65), ("OBSERVACIÓN", 89)))], [(104.8, (("JUNTAS", 67), ("AISLAMIENTO", 87)))], "zocalo_green")
    for name, x, z, y, swing, style, left in (
            ("muestras", 53, 102.1, Y0, -1, "white", .3), ("farmacia", 65, 102.1, Y0, -1, "grate", 0), ("laboratorio_1", 89, 102.1, Y0, -1, "white", 0), ("laboratorio_2", 101, 102.1, Y0, -1, "white", .4),
            ("archivo", 57, 104.9, Y0, 1, "wood", 0), ("registro", 69, 104.9, Y0, 1, "wood", .35), ("guardia", 85, 104.9, Y0, 1, "steel", 0), ("laboratorio_3", 99, 104.9, Y0, 1, "white", 0),
            ("direccion", 65, 102.1, Y1, -1, "wood", 0), ("juntas", 67, 104.9, Y1, 1, "wood", .4)):
        doors.hang(name, x, z, y, 1.0, 2.15, "x", swing, style, "la reja" if style == "grate" else "la puerta", left=left)
    doors.pair("patio", 77, 111.85, Y0, 2.2, 2.28, "x", 1, "glass", left=(.7, 0))
    last_laboratory()
    ground_floor()
    upper_floor()


def ground_floor():
    y = Y0
    # The corridor and the stairs: what was carried as far as here.
    hallway = (47, 102, 107, 105, y, y + TALL)
    ceiling_lamp("solid_lamp_corridor_west", 53.4, 103.5, y, hallway, strength=.34)          # two tubes that fail, and dark between them; their light
    ceiling_lamp("solid_lamp_corridor_east", 99.4, 103.5, y, hallway, strength=.34)          # goes through ceilings, so not below the open rooms
    for x in (63.0, 73.0, 91.0):
        ceiling_lamp("solid_lamp_corridor_off", x, 103.5, y, hallway, strength=0)
    way_out(47.15, 103.5, y + .32, 90, hallway, .42)
    way_out(106.85, 103.5, y + .32, -90, hallway, .42)
    stairs = (71, 95, 83, 102.3, y, y + TALL)
    way_out(77, 101.0, y - .3, 0, stairs, .0)
    zone.glows.append((79, 98, y + 2.8, .35, stairs))
    put("solid_stretcher", u.stretcher, 73.0, 103.9 + .3, 88, y)
    put("solid_stretcher", None, 95.0, 102.75, 92, y)
    put("solid_wheelchair", None, 81.8, 96.4, 200, y)
    put("solid_waiting", u.waiting, 79.8, 95.75, 0, y)
    put("solid_notices", lambda: u.notices(2.4, 2), 71.12, 101.5, 90, y + 1.0)
    put("solid_suit_0", None, 84.9, 102.6, 178, y)               # along the wall: in the middle it left no way past
    put("solid_bin", None, 60.0, 104.4, 0, y)
    for x, z, turn in ((59.6, 102.24, 0), (92.6, 102.24, 0), (62.0, 104.76, 180), (94.4, 104.76, 180)):
        put("solid_notices", None, x, z, turn, y + 1.0)
    papers(y, ((55.4, 103.2), (67.4, 103.6), (78.6, 100.4), (87.0, 103.2), (103.4, 103.8), (76.0, 97.4)))

    # North side: samples, pharmacy, two laboratories.
    for x in (49.8, 56.0):
        put("solid_bench_wall", lambda: u.bench(4.4, .75, 1), x, 95.8, 0, y)
    put("solid_stretcher", None, 50.0, 99.4, 90, y)
    put("solid_stool", u.stool, 54.4, 97.4, 0, y)
    put("solid_cabinet", lambda: u.cabinet(.9, 1), 58.55, 99.6, -90, y)
    put("solid_fridge", u.fridge, 47.6, 101.3, 90, y)
    put("solid_microscope", u.microscope, 55.4, 95.8, -10, y + .92)
    for k in range(4):
        put("solid_rack_pharmacy", lambda: u.rack(1.6, 1.9, 5, False), 60.4 + 2.0 * k, 95.7, 180, y)
    put("solid_rack_pharmacy", None, 60.6, 98.2, 0, y)
    put("solid_rack_pharmacy", None, 62.6, 98.4, 8, y)
    put("solid_counter", lambda: u.counter(3.6, 1.05, "zocalo_green", "stone_lt"), 68.6, 99.4, 0, y)
    for x in (85.6, 91.2):
        put("solid_bench_wall", None, x, 95.8, 0, y)
    put("solid_bench_island", lambda: u.bench(4.6, 1.3, 2, shelf=True), 87.8, 98.7, 0, y)
    put("solid_microscope", None, 86.0, 95.8, -10, y + .92)
    put("solid_centrifuge", i.centrifuge, 92.0, 95.78, 0, y + .92)
    put("solid_stool", None, 84.4, 97.3, 0, y)
    put("solid_stool", None, 91.4, 98.8, 0, y)
    put("solid_fridge", None, 83.5, 101.2, 90, y)
    for x in (96.4, 98.6, 100.8):
        put("solid_safety", i.safety, x, 95.85, 0, y)
    put("solid_suit_1", lambda: i.suit(1), 99.0, 98.2, 200, y)
    put("solid_bench_wall", None, 104.4, 95.8, 0, y)
    put("solid_chest", i.chest, 105.8, 99.2, -90, y)
    put("solid_chest", None, 105.8, 99.2, -94, y + .5)
    put("solid_bin", None, 96.0, 98.4, 90, y)
    stand(u.lantern(), "solid_lamp_laboratory", 88.8, 98.7, 0, y + .92)
    zone.glows.append((88.8, 98.7, y + 1.4, .6, (83, 95, 95, 102.2, y, y + TALL)))

    # South side: the archive, the registry, the guards, washing up.
    for k in range(5):
        put(f"solid_bookcase_{k % 2}", lambda: u.bookcase(3.0, 2.1, k), (49.4, 51.8, 55.4, 57.8, 60.2)[k], 108.4, 90, y)
    for x, turn in ((57.6, 180), (59.6, 180), (61.6, 186)):
        put("solid_files", u.files, x, 111.3, turn, y)
    put("solid_files", None, 62.4, 109.0, -90, y)
    put("solid_files", None, 62.4, 109.7, -90, y)
    put("solid_table", u.table, 48.6, 111.1, 0, y)
    stand(u.lantern(), "solid_lamp_archive", 48.3, 111.1, 0, y + .76)
    zone.glows.append((48.3, 111.0, y + 1.3, .55, (47, 105, 63, 111.7, y, y + TALL)))
    put("solid_heap_0", lambda: u.book_heap(0), 53.2, 106.4, 20, y)
    put("solid_heap_0", None, 59.0, 107.8, 130, y)
    for x, z, turn in ((65.2, 110.8, 180), (69.6, 110.8, 180), (73.2, 107.0, -90)):
        put("solid_office", lambda: u.office(True, 1), x, z, turn, y)
    put("solid_swivel", None, 65.0, 109.6, 30, y)
    put("solid_swivel", None, 70.0, 109.4, 190, y)
    for x in (72.4, 73.1, 73.8):
        put("solid_files", None, x, 111.3, 180, y)
    for n, (x, z, turn) in enumerate(((80.3, 110.4, 0), (82.4, 110.4, 4), (84.5, 110.4, 0))):
        put(f"solid_cot_{n % 3}", lambda: i.cot(n), x, z, turn, y)
    put("solid_bunk", i.bunk, 90.5, 110.6, -90, y)
    put("solid_bunk", None, 90.5, 109.4, -90, y)
    put("solid_table", None, 87.6, 110.8, 0, y)
    put("solid_card", i.card, 87.3, 110.8, 30, y + .76)
    stand(u.lantern(), "solid_lamp_guards", 88.25, 110.8, 0, y + .76)
    zone.glows.append((88.0, 110.5, y + 1.3, .5, (79, 105, 91, 111.7, y, y + TALL)))
    put("solid_chest", None, 80.0, 105.9, 0, y)
    look("mira_tarjeta", 87.3, 110.8, y + .8, "Mirar la tarjeta", "Sin corriente eléctrica no abre ninguna puerta.", .35)
    put("solid_bench_wall", None, 94.4, 111.2, 180, y)
    put("solid_bench_wall", None, 100.0, 111.2, 180, y)
    put("solid_bench_island", None, 97.2, 108.2, 0, y)
    put("solid_cabinet", None, 106.5, 107.4, -90, y)
    put("solid_cabinet", None, 106.5, 108.5, -90, y)
    put("solid_stool", None, 102.2, 108.6, 0, y)
    put("solid_microscope", None, 95.4, 111.2, 170, y + .92)
    for n, room in enumerate(((47, 95, 59, 102.2), (59, 95, 71, 102.2), (95, 95, 107, 102.2), (63, 105, 75, 111.7), (79, 105, 91, 111.7), (91, 105, 107, 111.7))):
        zone.glows.append(((room[0] + room[2]) / 2, (room[1] + room[3]) / 2, y + 2.6, .16, (*room, y, y + TALL)))
    papers(y, ((52.2, 100.6), (66.0, 101.0), (89.4, 100.9), (102.6, 99.4), (56.8, 106.6), (55.0, 110.8), (67.4, 107.0), (86.8, 107.8), (96.0, 106.0), (104.0, 110.4)), 4)
    inst = "in-sede"
    zone.thing(f"{inst}-vendas", "vendas", 69.4, 99.4, y + 1.4)
    zone.thing(f"{inst}-alcohol", "alcohol", 67.7, 99.4, y + 1.4)
    zone.thing(f"{inst}-sedante", "sedante", 62.4, 95.86, y + 1.3)          # on the front edge: a search that starts inside a board ends under it
    zone.thing(f"{inst}-alcohol-2", "alcohol", 90.2, 96.02, y + 1.3)
    zone.thing(f"{inst}-pilas", "pilas", 87.75, 110.7, y + 1.0)
    zone.thing(f"{inst}-cinta", "cinta", 49.1, 110.86, y + 1.0)
    zone.thing(f"{inst}-cafe", "cafe", 65.9, 110.7, y + 1.0)
    zone.thing(f"{inst}-velas", "velas", 80.0, 105.9, y + .9)
    zone.checks.update({"corridor west": (49, 103.5, y), "corridor east": (105, 103.2, y), "stairs": (78, 98.6, y), "samples": (53, 99.6, y), "pharmacy": (65, 100.6, y), "lab 1": (89, 100.8, y), "lab 2": (101, 99, y), "archive": (57, 106.6, y), "registry": (68, 107, y), "guards": (85, 107.2, y), "lab 3": (100, 106.4, y), "passage": (77, 109, y)})


def upper_floor():
    y = Y1
    corridor = (59, 102, 95, 105, y, y + TALL)
    way_out(59.25, 103.5, y + .32, 90, corridor, .5)
    way_out(94.75, 103.5, y + .32, -90, corridor, .5)
    for x in (64.0, 88.0):
        ceiling_lamp("solid_lamp_corridor_off", x, 103.5, y, corridor, strength=0)
    ward = (83, 95, 95, 102.2, y, y + TALL)
    ceiling_lamp("solid_lamp_ward_off", 89, 98.8, y, ward, strength=0)
    stand(u.lantern(), "solid_lamp_ward", 84.2, 101.42, 0, y + .76)                          # a warm one, where somebody sat up at night
    zone.glows.append((84.5, 101.0, y + 1.3, .5, ward))
    # The director's room, over the way in.
    put("solid_desk_head", lambda: u.reading_table(1), 62.4, 98.4, 90, y)
    put("solid_swivel", None, 61.0, 98.4, 90, y)
    put("solid_chair", u.chair, 64.4, 97.6, -80, y)
    put("solid_chair", None, 64.6, 99.4, -110, y)
    put("solid_bookcase_1", None, 69.2, 95.75, 180, y)
    put("solid_files", None, 59.6, 101.4, 90, y)
    put("solid_files", None, 59.6, 100.7, 90, y)
    put("solid_wait_sofa", lambda: u.waiting(3), 70.45, 99.0, -90, y)
    # The meeting room, where they decided what to take.
    stand(i.meeting(6.0), "solid_meeting", 67.0, 109.0, 0, y)
    for k in range(5):
        if k != 1:
            put("solid_swivel", None, 64.8 + 1.15 * k, 107.8, 180 + 14 * k, y)
        if k != 3:
            put("solid_swivel", None, 64.7 + 1.15 * k, 110.3, 10 * k, y)
    stand(u.board(("1. MUESTRAS", "2. GENTE"), 2.8, 1.15), "solid_board_meeting", 59.2, 108.6, 90, y + .95)
    look("mira_plan", 59.2, 108.6, y + 1.5, "Leer el tablero", "«Primero asegurar las muestras. Después, evacuar a la gente.»", .7)
    for k in range(3):
        put(f"solid_servers_{k % 2}", lambda: i.servers(k), 72.8 + .68 * k, 111.2, 180, y)
    # Those who were watched, and those who were locked in.
    for n, x in enumerate((84.6, 87.4, 90.4, 93.2)):
        put(f"solid_bed_{n % 2}", lambda: u.bed(("paper", "aguamarina")[n % 2], 30), x, 96.7, 28 if n == 2 else 0, y)
        if n < 3:
            put(f"solid_curtain_{n % 2}", lambda: u.curtain(2.0, 2.0, n, ("aguamarina", "wall_blue")[n % 2], (1.0, .5)[n % 2]), x + 1.45, 96.6, 90, y)
    put("solid_drip", u.drip, 86.0 - .5, 96.0, 0, y)
    put("solid_drip", None, 94.3, 96.2, 0, y)
    put("solid_cabinet", None, 94.5, 100.6, -90, y)
    put("solid_table", None, 84.2, 100.9, 90, y)
    for n, x in enumerate((81.0, 84.0, 90.0, 93.0)):
        put(f"solid_bed_{n % 2}", None, x, 110.3, 180 if n != 1 else 194, y)
    put("solid_curtain_0", None, 82.5, 110.2, 90, y)
    put("solid_curtain_0", None, 91.5, 110.2, 90, y)
    put("solid_drip", None, 88.8, 110.8, 0, y)
    put("solid_bin", None, 79.6, 105.7, 180, y)
    put("solid_suit_1", None, 89.6, 106.6, 60, y)
    put("solid_table", None, 94.2, 106.6, 90, y)
    put("paper_note", board_clip, 94.2, 106.4, 12, y + .76)
    look("nota_cama", 94.2, 106.4, y + .8, "Leer la planilla", "«Cama 4: despertó con frío y con hambre.»", .35)
    put("solid_stretcher", None, 70.0, 102.75, 88, y)
    for x, z, turn in ((61.6, 102.24, 0), (71.6, 104.76, 180), (93.0, 104.76, 180)):
        put("solid_notices", None, x, z, turn, y + 1.0)
    put("solid_wheelchair", None, 80.8, 97.0, 120, y)
    put("solid_waiting", None, 77.0, 95.75, 0, y)
    for room in ((59, 95, 71, 102.2), (71, 95, 83, 105), (59, 105, 75, 111.7), (79, 105, 95, 111.7)):
        zone.glows.append(((room[0] + room[2]) / 2, (room[1] + room[3]) / 2, y + 2.6, .16, (*room, y, y + TALL)))
    papers(y, ((66.4, 100.6), (72.8, 103.6), (79.8, 100.4), (88.0, 103.2), (63.4, 106.4), (72.8, 106.8), (86.2, 107.6), (91.6, 100.4)), 5)
    inst = "in-altos"
    zone.thing(f"{inst}-pilas", "pilas", 62.4, 97.6, y + 1.1)
    zone.thing(f"{inst}-vendas", "vendas", 84.2, 100.7, y + 1.1)
    zone.thing(f"{inst}-sedante", "sedante", 91.4, 100.0, y + 1.1)            # on the trolley: behind the glass of the cabinet no hand gets it
    zone.thing(f"{inst}-fosforos", "fosforos", 65.95, 108.55, y + 1.1)
    zone.checks.update({"head": (66, 100.6, y), "landing": (78, 99, y), "meeting": (67, 106.2, y), "ward": (89, 100.4, y), "isolation": (87, 107, y), "bridge": (77, 109, y)})


def board_clip():
    part = Part()
    part.box((.23, .32, .012), (0, 0, .006), "wood")
    part.box((.20, .28, .008), (0, -.01, .015), "plate")
    part.box((.10, .03, .02), (0, .14, .018), "chrome")
    for k in range(6):
        part.box((.15, .008, .002), (0, .09 - .035 * k, .020), "seat")
    return part


def cold_wing():
    """The end of the middle pavilion that is open: a lock, the cold room, its machines."""
    x0, z0, x1, z1 = COLD
    y, inner = Y0, (x0, z0, x1, z1 - .1)
    part = Part()
    floor(part, inner, y, ("stone", "stone_lt"), step=1.0)
    ceiling(part, inner, y + TALL, PLASTER)
    centred(part.finish("in_cold_floor"))
    looks = dict(out=PLASTER, back=PLASTER, dado="wall_blue", dado_back="wall_blue", line=1.1)
    part = Part()
    metal = dict(line=1.0, edge="steel")
    along(part, 128.2, x0, 79.2, y, TALL, holes(75.5, wide=1.3), out="bus_grey", back=PLASTER, dado_back="wall_blue", dado="steel", **metal)
    along(part, 128.2, 79.2, x1, y, TALL, [(80.6, 83.4, 0, 2.6)], **looks)
    side, _ = across(part, 79.0, 128.2, 136.0, y, TALL, [(130.6, 133.4, 1.1, 2.1)], out="bus_grey", back=PLASTER, dado="steel", dado_back="wall_blue", **metal)
    panes(side, 2.4, 5.2, 1.1, 2.1, 2, 1, .10, "steel", "glass_lt", .06)
    along(part, 136.2, x0, 79.2, y, TALL, [], out=PLASTER, back="bus_grey", dado="wall_blue", dado_back="steel", **metal)
    along(part, 136.2, 79.2, x1, y, TALL, holes(82, wide=1.1), **looks)
    along(part, 144.1, x0, x1, y, TALL, [], out=None, back=PLASTER, dado_back="wall_blue", line=1.1)
    west = face_of(part, (x0 + .03, 136.0), (x0 + .03, 128.2), y)
    west.panel(0, 7.8, 0, 1.0, "steel")
    west.panel(0, 7.8, 1.0, TALL, "bus_grey")
    for z in (129.5, 130.8, 132.1, 133.4, 134.7):                                            # the joints of its panels
        cube(part, x0 + .03, z - .02, x0 + .05, z + .02, y, y + TALL, "steel_dk")
    cube(part, x0, 128.2, 79.0, 136.0, y + 2.75, y + 2.85, "bus_grey")
    centred(part.finish("in_cold_walls"))
    zone.inside.append((*inner, y, y + TALL))
    labels("cold", y, [], [(128.0, (("CUARTO FRÍO", 75.5),))], "zocalo_red")
    doors.pair("pabellon_b", 77, 120.15, y, 1.8, 2.18, "x", 1, "steel", left=(0, .75))
    doors.hang("frio", 75.5, 128.1, y, 1.3, 2.15, "x", 1, "cold", "el cuarto frío", left=.45)
    doors.hang("maquinas", 82, 136.1, y, 1.1, 2.15, "x", 1, "steel", left=.3)
    doors.hang("jardin", 84.85, 142, y, 1.2, 2.13, "z", 1, "steel")
    # The lock.
    lock = (x0, z0, x1, 128, y, y + TALL)
    way_out(77, 120.35, y, 0, lock, .8)
    for x in (70.4, 71.6):
        put("solid_bunk", i.bunk, x, 127.6, 180, y)
    put("solid_suit_0", None, 73.4, 124.4, 30, y)
    put("solid_suit_1", None, 80.2, 125.6, 140, y)
    put("solid_bin", None, 84.2, 122.4, -90, y)
    put("solid_bin", None, 84.2, 123.2, -90, y)
    put("solid_waiting", None, 70.0, 123.6, 90, y)
    put("solid_table", None, 84.0, 126.6, 90, y)
    # The cold room.
    cold = (x0, 128.2, 79.0, 136.0, y, y + 2.75)
    stand(i.vault(), "solid_vault", 74.4, 134.9, 180, y)
    stand(u.lantern(), "solid_lamp_cold", 72.4, 134.9, 0, y + 1.0)
    stands = Part()
    cube(stands, 72.0, 134.6, 72.8, 135.2, y, y + 1.0, "steel", .02)
    centred(stands.finish("solid_cold_stand"))
    zone.glows.append((73.6, 133.6, y + 1.9, 1.0, cold))
    for x, z, turn in ((69.7, 130.0, 90), (69.7, 132.2, 90), (78.55, 129.6, -90), (78.55, 134.8, -90)):
        put("solid_rack", lambda: u.rack(1.6, 1.9, 3), x, z, turn, y)
    look("mira_congelador", 74.4, 134.9, y + 1.0, "Mirar el congelador", "Vacío. Alcanzaron a llevarse lo que quedaba.", .8)
    # Beside it the way on, and the machines.
    for z in (130.2, 133.6):
        put("solid_drum", drum, 84.2, z, 10, y)
    put("solid_chest", None, 79.7, 134.8, 90, y)
    way_out(82, 143.75, y, 180, (x0, 136.2, x1, z1, y, y + TALL), .8)
    for n, x in enumerate((71.2, 74.8)):
        put(f"solid_boiler_{n}", lambda: i.machine_room(n), x, 141.6, 0, y)
    put("solid_files", None, 69.7, 138.0, 90, y)
    put("solid_table", None, 77.4, 143.3, 0, y)
    put("solid_pallet_0", lambda: i.pallet(0, 5), 78.6, 138.0, 5, y)
    pipes = Part()
    for z, color in ((137.0, "zocalo_red"), (137.4, "wall_blue_dk"), (137.75, "steel")):
        bar(pipes, (x0 + .1, -z, y + 2.95), (x1 - .1, -z, y + 2.95), .08, color)
    centred(pipes.finish("in_pipes"))
    papers(y, ((78.4, 123.0), (81.8, 130.0), (75.8, 130.6), (80.6, 140.2)), 12)
    zone.thing("in-frio-sedante", "sedante", 69.86, 132.2, y + 1.3)
    zone.thing("in-frio-alcohol", "alcohol", 83.8, 126.4, y + 1.1)
    zone.thing("in-maquinas-cinta", "cinta", 77.0, 143.2, y + 1.1)
    zone.thing("in-maquinas-pata", "pata_de_cabra", 76.4, 143.2, y + 1.1, 1.1)
    zone.thing("in-maquinas-botella", "botella", 77.6, 143.2, y + 1.1, .4)
    zone.checks.update({"lock": (77, 124, y), "cold room": (74.4, 131.6, y), "beside": (82, 132, y), "machines": (81, 141.6, y)})


# -- the booth ----------------------------------------------------------------------------------------------
def booth():
    x0, z0, x1, z1 = BOOTH
    inner, tall, y = (x0 + .2, z0 + .2, x1 - .2, z1 - .2), 2.7, KERB
    gaps = dict(W=[(50.0, 52.4, .95, 2.2)], N=[(125.6, 128.0, .95, 2.2)], S=[(126.4, 127.4, 0, 2.15)], E=[(50.2, 52.0, .95, 2.2)])
    part = Part()
    shell = Shell(part, BOOTH, y, tall + .1, gaps, thick=.2, out=BRICK, back="wall_white", dado_back="wall_green", line=.8)
    for side, ((a, b, c, d), *_) in gaps.items():
        if c:
            front, v0, v1 = shell.on(side, a, b)
            panes(front, v0, v1, c, d, 2, 1, .10, "iron", "glass_lt", .05, broken=(1,) if side == "W" else ())
    floor(part, inner, y, ("slab_b", "slab_a"), step=.8)
    ceiling(part, inner, y + tall, "wall_white")
    cube(part, x0 - .5, z0 - .5, x1 + .5, z1 + .5, y + tall + .1, y + tall + .34, CEMENT, .03)
    centred(part.finish("out_booth"))
    zone.inside.append((*inner, y, y + tall))
    doors.hang("garita", 126.9, z1 - .1, y, 1.0, 2.15, "x", 1, "wood", left=.5)
    put("solid_office", None, 125.7, 50.6, 90, y)
    put("solid_swivel", None, 127.0, 50.6, -70, y)
    stand(u.lantern(), "solid_lamp_booth", 125.6, 50.1, 0, y + .75)
    stand(u.keys(), "solid_keys", 128.3, 52.3, -90, y + 1.2)
    look("mira_llaves", 128.2, 52.3, y + 1.45, "Mirar las llaves", "Colgadas todas, menos la del cuarto frío.", .45)
    zone.thing("in-garita-linterna", "linterna", 125.65, 51.1, y + 1.0, 1.2)
    zone.thing("in-garita-pistola", "pistola", 125.1, 51.1, y + 1.0, .6)
    zone.thing("in-garita-balas", "balas_pistola", 124.6, 51.1, y + 1.0, .2)
    zone.thing("in-garita-bolillo", "bolillo", 126.2, 51.1, y + 1.0, 1.3)
    zone.checks["booth"] = (127.3, 51.6, y)


# -- out of doors ----------------------------------------------------------------------------------------------
def drum():
    part = Part()
    part.lathe([(.29, 0), (.29, .88)], 10, color="zocalo_red")
    for z in (.02, .30, .58, .86):
        part.lathe([(.305, z - .02), (.305, z + .02)], 10, color="iron")
    return part


def compound():
    """The lawn before the building with what the photos show on it, and over that what the
    soldiers left behind."""
    foot, fence = GRASS - .02, zone.stock
    x0, z0, x1, z1 = plan.SIZE
    walkers = (138.2, 141.2)                                                                 # the way in for people, through the tunnel
    def run(name, a, b, x=None, z=None, make=i26.fence):
        n = max(1, round((b - a) / 25))
        long = (b - a) / n
        for k in range(n):
            v = a + long * k
            fence.put(f"solid_fence_{round(long * 10)}", lambda: make(long, round(long * 10)), *((v, z, 0) if x is None else (x, v, -90)), foot)
    for a, b in ((EAST, FALLEN[0]), (FALLEN[1], 125.0), (GATE[1] + .1, walkers[0]), (walkers[1], x1)):
        run("n", a, b, z=FENCE)
    run("e", FENCE, 112, x=EAST)
    run("e", 0, EAST, z=112)
    run("e", 112, z1, x=0)
    run("w", FENCE, z1, x=x1)
    for a, b in ((0, WING[0]), (WING[2], x1)):
        run("s", a, b, z=z1)
    stand(i.fallen(FALLEN[1] - FALLEN[0]), "paper_fence_fallen", FALLEN[1], FENCE + .1, 180, GRASS)
    # What the real place has: the clock, the flag, the wall with the name, the gate.
    stand(i26.clock(), "solid_clock", *plan.CLOCK, 180, GRASS - .02)
    stand(i26.flag(), "solid_pole_flag", *plan.FLAG, 8, GRASS)
    stand(i26.name_wall(), "solid_name_wall", *plan.NAME, 180, GRASS)
    centred(stand(i26.wave(), "out_wave", 128.5, 50.2, 0, KERB))
    x0_, z0_, x1_, z1_ = plan.GLASS
    centred(stand(i26.glass_room(x1_ - x0_, z1_ - z0_), "out_glass_room", (x0_ + x1_) / 2, (z0_ + z1_) / 2, 180, KERB))
    stand(i26.leaf(), "solid_gate_leaf", 125.0, FENCE - .3, 0, KERB)
    pier = Part()
    pier.box((.9, 1.2, 3.0), (0, 0, 1.5), "adobe_dk", .02)
    pier.box((.5, .03, .7), (0, .61, 1.9), "wall_blue_dk")
    stand(pier, "solid_gate_pier", 129.3, 47.0, 0, KERB)
    stand(i26.flower_bed(13.0), "solid_flower_bed", 125.6, 45.6, 180, GRASS)
    stand(u.barrier(6.0, 34), "solid_pole_barrier", GATE[1] - .4, 50.6, 180, KERB)
    for n, (x, z, long) in enumerate(((38, 72.0, 30), (85.5, 77.4, 26), (88, 63.4, 20), (143.6, 66, 0))):
        if long:
            stand(i26.hedge(long, .85, .9, n), f"solid_hedge_{n}", x, z, 0, GRASS - .02)
    stand(i.notice(("ZONA MILITAR", "ALTO", "APAGUE LUCES"), 2.0, 1.2, "yellow"), "solid_pole_notice_a", 143.4, 46.6, 180, GRASS)
    stand(i.notice(("CUARENTENA", "ENTRE DE A UNO"), 2.0, 1.0, "orange"), "solid_pole_notice_b", 67.6, 78.2, 180, GRASS)
    # What the soldiers built, and where each thing stands: the gate, the camp, the portal.
    for x, z, turn, rows in ((129.4, 55.4, 90, 4), (135.6, 55.8, 0, 4), (131.4, 60.6, 8, 3), (72.2, 78.6, 15, 4), (81.6, 78.6, -15, 4), (69.8, 81.4, 90, 3), (84.8, 81.4, 90, 3), (55.8, 57.6, 90, 3), (39.8, 63.2, 10, 3), (25.4, 52.6, 90, 3), (128.4, 100.0, 90, 3), (128.4, 102.6, 90, 3)):
        put(f"solid_sandbags_{rows}", lambda: i.sandbags(2.4, rows, rows), x, z, turn, low(x, z))
    tx, tz = plan.TUNNEL
    centred(stand(i.tunnel(12.0), "solid_tunnel", tx, tz, 90, KERB))
    for n, z in enumerate((tz - 6.1, tz + 6.1)):
        stand(i.strips(1.9, 2.45, n), f"paper_strips_{n}", tx, z, 0, KERB)
    # Tents: two to sleep and give orders, one for the first sick.
    for x, z, turn in plan.TENTS:
        put("solid_tent", i.tent, x, z, turn, GRASS)
    ax, az, bx, bz, cx, cz = 17.2, -2.4, 14.4, -2.4, 19.6, 2.0                               # the three tents, from where they stood at first
    for n, (x, z, turn) in enumerate(((10.6, 58.0, 4), (10.7, 61.2, -5), (13.5, 59.2, 176), (13.4, 62.0, 183))):
        put(f"solid_cot_{n % 3}", None, x + ax, z + az, turn, GRASS)
    put("solid_chest", None, 10.4 + ax, 63.3 + az, 90, GRASS)
    put("solid_table", None, 20.7 + bx, 59.6 + bz, 90, GRASS)
    put("solid_table", None, 20.7 + bx, 61.4 + bz, 90, GRASS)
    put("solid_chair", None, 21.8 + bx, 60.2 + bz, -80, GRASS)
    put("solid_chest", None, 23.6 + bx, 62.4 + bz, 80, GRASS)
    put("solid_chest", None, 23.6 + bx, 61.2 + bz, 92, GRASS)
    for x, z, turn in ((10.0, 72.2, 90), (13.6, 72.2, 90), (10.4, 74.7, 90)):
        put("solid_stretcher", None, x + cx, z + cz, turn, GRASS)
    put("solid_drip", None, 11.8 + cx, 72.0 + cz, 0, GRASS)
    put("solid_table", None, 13.8 + cx, 74.8 + cz, 0, GRASS)
    put("solid_bin", None, 7.4 + cx, 76.4 + cz, 0, GRASS)
    for n, (x, z, turn) in enumerate(((25.2, 63.6, -110), (55.4, 49.8, 20), (67.6, 80.8, 130), (128.6, 57.8, 60), (86.6, 79.0, 170), (138.4, 84.6, 200), (21.0, 183.0, 30))):
        put("solid_flood", i.flood, x, z, turn, low(x, z))
    for x, z, turn in ((114.0, 67.4, 93), (42.6, 67.2, 86), (132.6, 128.0, 4)):
        put("solid_truck", i.truck, x, z, turn, KERB)
    for x, z, turn in ((24.6, 60.0, 90), (128.3, 106.4, 0), (64.6, 77.6, 180)):
        put("solid_generator", i.generator, x, z, turn, low(x, z))
    for n, (x, z) in enumerate(((41.2, 60.6), (42.0, 61.4), (71.0, 76.2), (83.2, 75.6), (90.4, 79.2), (129.0, 113.0), (138.6, 90.4))):
        put("solid_bin", None, x, z, 30 * n, low(x, z))
    for n, (x, z, turn) in enumerate(((134.4, 62.8, 20), (74.4, 80.4, 100), (80.2, 81.8, 200), (132.4, 103.4, 70), (45.0, 63.8, 10), (64.0, 116.6, 40))):
        put(f"solid_suit_{n % 2}", None, x, z, turn, low(x, z))
    for n, (x, z, turn) in enumerate(((52.4, 67.4, 8), (54.4, 68.6, 60), (129.0, 97.0, 0), (129.0, 109.2, 20), (139.6, 117.8, -8), (142.0, 119.0, 90), (57.4, 54.4, 12), (102.6, 79.0, 80))):
        put(f"solid_pallet_{n % 2}", lambda: i.pallet(n, 5 - n % 2), x, z, turn, low(x, z))
    for x, z, turn in ((129.4, 42.6, 14), (131.5, 42.0, 8), (137.6, 43.2, -20), (132.2, 58.2, 90), (62.8, 46.6, 6), (124.6, 71.2, 90), (57.2, 69.6, 80), (134.8, 86.2, 30)):
        put("solid_jersey", ayuelos.jersey, x, z, turn, low(x, z))
    stand(i.helipad(PAD[2]), "marks_helipad", PAD[0], PAD[1], 0, GRASS + .012)
    stand(i.windsock(), "solid_pole_windsock", 56.6, 60.8, 0, GRASS)
    for n, (x, z) in enumerate(((40.4, 50.4), (41.0, 51.2), (41.4, 50.2), (128.2, 108.4), (128.8, 109.0))):
        put("solid_drum", None, x, z, 40 * n, low(x, z))
    put("solid_chest", None, 44.8, 57.4, 40, low(44.8, 57.4))
    put("solid_chest", None, 49.0, 54.4, -20, low(49.0, 54.4))
    for n, (x, z) in enumerate(((93.4, 49.4), (109.4, 63.0), (70.4, 63.2), (66.6, 71.6))):
        put("solid_white_bin", white_bin, x, z, 20 * n, low(x, z))
    lines = Part()
    for k in range(34):
        z = 65.2 + 2.55 * k
        cube(lines, 137.3, z - .05, 142.8, z + .05, KERB + .008, KERB + .012, "yellow_dk")
    for k in range(11):
        x = 85 + 2.6 * k
        cube(lines, x - .05, 70.8, x + .05, 75.6, KERB + .008, KERB + .012, "yellow_dk")
    lines.finish("marks_places")
    camp = "in-carpa"
    zone.thing(f"{camp}-vendas", "vendas", 13.8 + cx, 74.8 + cz, KERB + 1.1)
    zone.thing(f"{camp}-pilas", "pilas", 20.7 + bx, 59.4 + bz, KERB + 1.1)
    zone.thing(f"{camp}-atun", "atun", 10.4 + ax, 63.3 + az, KERB + .9)
    zone.thing(f"{camp}-agua", "agua", 20.7 + bx, 61.8 + bz, KERB + 1.1)
    zone.thing(f"{camp}-gasolina", "gasolina", 26.4, 61.6, KERB + .6)
    zone.thing(f"{camp}-escopeta", "escopeta_celador", 35.1, 58.1, KERB + 1.1, 1.4)
    zone.thing(f"{camp}-cartuchos", "cartuchos", 35.1, 58.8, KERB + 1.1, .3)
    zone.thing(f"{camp}-botella", "botella", 34.4, 57.5, KERB + 1.1, .5)
    zone.checks.update({"tent 1": (29.2, 57.6, GRASS), "tent 2": (36.6, 55.2, GRASS), "tent 3": (33.6, 75.4, GRASS), "tunnel": (tx, tz, KERB), "circle": (47, 56.2, GRASS), "fallen fence": (64.2, 49.6, GRASS), "parking": (140, 110, KERB), "drive": (75, 67.5, KERB), "portal": (77, 82, KERB),
                        "court ab": (62, 132, GRASS), "court bc": (92, 136, GRASS), "court ab end": (60, 170, GRASS), "cross ab": (62, 150, KERB), "back": (77, 187, KERB), "left lawn": (25, 120, GRASS), "right lawn": (124, 150, GRASS), "link a": (47, 116, KERB)})


def white_bin():
    part = Part()
    part.lathe([(.05, 0), (.05, .35)], 6, color="iron")
    part.box((.44, .44, .72), (0, 0, .70), "plate", .04)
    part.box((.46, .46, .10), (0, 0, 1.08), "steel_dk", .03)
    return part


def worn(part, rect, seed, patches=20, cracks=14, holes=4, dark=ROAD_DK, light=ROAD_LT, y=.0):
    """What years do to a road: patches of other asphalt, cracks and manholes."""
    rng = random.Random(seed)
    x0, z0, x1, z1 = rect
    flat = lambda points, h, color: part.face([(x, -z, y + h) for x, z in points], color)
    for k in range(patches):
        a, b, w, d = rng.uniform(x0, x1 - 6), rng.uniform(z0 + .2, z1 - 2.8), rng.uniform(.9, 5.5), rng.uniform(.7, 2.4)
        s = rng.uniform(-.12, .12)
        flat([(a, b + d), (a + w, b + d + s), (a + w + s, b), (a + s, b + s)], .004 + .0004 * (k % 6), light if k % 3 else dark)
    for k in range(cracks):
        x, z, a = rng.uniform(x0 + 1, x1 - 1), rng.uniform(z0 + .3, z1 - .3), rng.uniform(0, math.tau)
        for _ in range(rng.randrange(3, 8)):
            a += rng.uniform(-.7, .7)
            q, r = x + 1.1 * math.cos(a), z + 1.1 * math.sin(a)
            if not (x0 < q < x1 and z0 < r < z1):
                break
            n = (-.018 * math.sin(a), .018 * math.cos(a))
            quad = [(x - n[0], z - n[1]), (q - n[0], r - n[1]), (q + n[0], r + n[1]), (x + n[0], z + n[1])]
            flat(quad[::-1], .009, dark)
            x, z = q, r
    for k in range(holes):
        x, z = rng.uniform(x0 + 3, x1 - 3), rng.uniform(z0 + 1, z1 - 1)
        for r, h, color in ((.42, .010, CEMENT_DK), (.33, .0115, "iron_lt")):
            flat([(x + r * math.cos(-math.tau * q / 12), z + r * math.sin(-math.tau * q / 12)) for q in range(12)], h, color)


def slabs(part, rect, step, y=KERB, color=JOINT, wide=.028):
    """The joints of a pavement of small slabs, in rows."""
    x0, z0, x1, z1 = rect
    flat = lambda a, b, c, d: part.face([(a, -d, y + .008), (c, -d, y + .008), (c, -b, y + .008), (a, -b, y + .008)], color)
    nx, nz = round((x1 - x0) / step), round((z1 - z0) / step)
    for k in range(nx + 1):
        x = x0 + (x1 - x0) * k / nx
        m = max(1, round((z1 - z0) / 3))
        for j in range(m):
            flat(x - wide / 2, z0 + (z1 - z0) * j / m, x + wide / 2, z0 + (z1 - z0) * (j + 1) / m)
    for k in range(nz + 1):
        z = z0 + (z1 - z0) * k / nz
        m = max(1, round((x1 - x0) / 3))
        for j in range(m):
            flat(x0 + (x1 - x0) * j / m, z - wide / 2, x0 + (x1 - x0) * (j + 1) / m, z + wide / 2)


def pavement():
    """From the kerb to the lawn: a strip of brick, the cycle path with its yellow dashes, and
    grey slabs in rows with bands of brick across, as in the photos."""
    rng = random.Random(9)
    quad = lambda part, a, b, c, d, color, h=.010: part.face([(a, -d, KERB + h), (c, -d, KERB + h), (c, -b, KERB + h), (a, -b, KERB + h)], color)
    clear = lambda x: not 11.6 < x < 19.6                                                    # the road to the junction
    for n, (x0, x1) in enumerate(((-44, 12), (19.4, 60), (60, 104), (104, 150), (150, 200))):
        part = Part()
        if x1 <= 150 and x0 >= 0:
            slabs(part, (x0, 38.0, x1, 43.4), .9)
        elif x0 >= 150:
            slabs(part, (x0, 38.0, x1, 49.8), 1.8)
        k = x0
        while k < x1 - .1:                                                                   # bricks by the kerb
            e = min(x1, k + rng.choice((.9, 1.2, 1.8)))
            quad(part, k, 34.26, e - .02, 34.92, rng.choice((PAVER, PAVER, PAVER_DK)), .009)
            k = e
        for a, z, b in ((x0, 34.96, x1), (x0, 37.44, x1)):
            m = round((b - a) / 3)
            for j in range(m):
                quad(part, a + (b - a) * j / m, z, a + (b - a) * (j + 1) / m, z + .12, "kerb", .011)
        for k in range(round((x1 - x0) / 4.4)):
            x = x0 + .8 + 4.4 * k
            if x + 1.6 < x1:
                quad(part, x, 36.14, x + 1.6, 36.26, "yellow_dk")
        for k in range(round((x1 - x0) / 1.2)):                                              # the strip for the blind
            x = x0 + 1.2 * k
            quad(part, x + .03, 39.26, min(x1, x + 1.17), 39.60, "cobble_b" if k % 5 else JOINT, .012)
        for x in [v for v in range(28, 200, 13) if x0 < v < x1 - 2]:                         # bands of brick, between grey ones
            quad(part, x - .42, 38.0, x, 43.4, CEMENT_DK, .0125)
            quad(part, x + 1.9, 38.0, x + 2.32, 43.4, CEMENT_DK, .0125)
            for j in range(6):
                quad(part, x, 38.0 + .9 * j, x + 1.9, 38.0 + .9 * (j + 1) - .025, (PAVER, PAVER, PAVER_DK)[(j + x) % 3], .0125)
            for v in (39.18, 39.62):
                quad(part, x, v, x + 1.9, v + .06, CEMENT_DK, .0145)
        for _ in range(round((x1 - x0) / 6)):                                                # single slabs that somebody changed, and stains
            x, z = x0 + .9 * rng.randrange(1, max(2, round((x1 - x0) / .9) - 2)), 38.0 + .9 * rng.randrange(0, 5)
            quad(part, x + .03, z + .03, x + .9 * rng.choice((1, 1, 2)) - .03, z + .87, rng.choice((CEMENT, "cobble_b", "cobble_b")), .0065)
        part.finish(f"marks_pavement_{n}")
    part = Part()                                                                            # the way in for cars: worn pavers, once painted
    slabs(part, (GATE[0] - 1.4, 43.5, GATE[1] + 1.4, 47.2), .6)
    for _ in range(26):
        x, z = rng.uniform(GATE[0] - 1, GATE[1] - .6), rng.uniform(38.4, 46.6)
        quad(part, x, z, x + rng.uniform(.3, 1.3), z + rng.uniform(.14, .3), rng.choice(("yellow_dk", "yellow_dk", "wall_blue_dk")), .015)
    worn(part, (GATE[0] + .3, 48, GATE[1] - .3, 120), 5, 16, 10, 2, y=KERB)
    worn(part, (38, DRIVE[0] + .2, 130, DRIVE[1] - .2), 6, 18, 12, 3, y=KERB)
    slabs(part, (37.2, 80.2, 116.8, 84.9), 1.15)
    slabs(part, (70, 71, 83.6, 80), 1.15)
    n = 9                                                                                    # cars go over the kerb here
    for k in range(n):
        a, b = GATE[0] - .6 + 8.2 * k / n, GATE[0] - .6 + 8.2 * (k + 1) / n
        for (za, h0), (zb, h1) in (((33.1, .004), (33.98, KERB + .022)), ((33.98, KERB + .022), (34.3, KERB + .022)), ((34.3, KERB + .022), (34.6, KERB + .013))):
            part.face([(a, -zb, h1), (b, -zb, h1), (b, -za, h0), (a, -za, h0)], CEMENT_DK)
    part.finish("marks_gate")
    for n, (x, z) in enumerate(((127.6, 42.8), (127.6, 44.6), (140.2, 42.8), (121.4, 43.1), (144.4, 43.2), (10.2, 38.6), (10.2, 41.0), (20.8, 38.6), (20.8, 41.0))):
        put("solid_pole_bollard", i26.bollard, x, z, 0, KERB)


def avenue():
    """Calle 26: its carriageways with the lawn between them, what is left of the traffic, and
    what closes it."""
    lines = Part()
    flat = lambda a, b, c, d, color, h=.012: lines.face([(a, -d, h), (c, -d, h), (c, -b, h), (a, -b, h)], color)
    rng = random.Random(21)
    for z, on, off in ((27.0, 3.0, 4.6), (30.5, 3.0, 4.6), (5.0, 3.0, 4.6), (8.0, 3.0, 4.6), (-11.0, 3.0, 4.6), (-14.0, 3.0, 4.6), (-32.0, 3.0, 4.6), (-35.0, 3.0, 4.6)):
        x = -66
        while x < 196:
            if rng.random() < .93:
                flat(x, z - .06, x + on * rng.uniform(.6, 1), z + .06, "bus_grey")
            x += on + off
    for z in (23.95, 33.55, 2.4, 10.6, -8.4, -16.6, -29.4, -37.6):
        x = -70
        while x < 198:
            long = rng.uniform(2, 3.4)
            if rng.random() < .86 and not (z == 33.55 and 11 < x < 20):
                flat(x, z - .055, x + long * .97, z + .055, "bus_grey")
            x += long
    for z in (-6.6, .6):                                                                     # the red lanes
        for x in range(-70, 198, 3):
            flat(x, z - .06, x + 2.95, z + .06, "zocalo_red")
    for x0, z0 in ((87.4, 25.5), (87.4, 28.75)):                                                # "50", in its ring, as wide as a lane
        ring = lambda q, r, k: (x0 + q * math.cos(math.tau * k / 24), -z0 + r * math.sin(math.tau * k / 24), .013)
        for k in range(24):
            if k not in (5, 16):
                lines.face([ring(2.5, 1.35, k), ring(2.5, 1.35, k + 1), ring(2.15, 1.10, k + 1), ring(2.15, 1.10, k)], "bus_grey")
        kit.text(lines, "50", 1.45, kit.frame((x0, -z0, .012), (0, -1, 0), (1, 0, 0)), "bus_grey", weight=1.5)
    kit.text(lines, "AC 26", .62, kit.frame((112, -28.75, .012), (0, -1, 0), (1, 0, 0)), "bus_grey", weight=1.5)
    for k in range(9):                                                                       # white bars where the way round leaves the avenue
        x, z = 11.4 - .62 * k, 34.6 + .2 * k
        flat(x - 1.6, 31.2 + .22 * k, x - 1.2, 33.6, "bus_grey")
    lines.finish("marks_lines")
    old = Part()
    worn(old, (1, ROAD[0] + .2, 149, ROAD[1] - .2), 1, 58, 52, 9)
    worn(old, (-40, 2.2, 180, 10.8), 2, 34, 30, 5)
    worn(old, (-40, -16.8, 180, -8.2), 3, 24, 14, 2)
    old.finish("marks_worn")
    earth = Part()                                                                           # worn edges of the grass, and bare ground under trees
    rng = random.Random(8)
    def bare(x, z, a, b, color):
        n, t = 9, rng.uniform(0, 1)
        i26.turned(earth, [(x + a * rng.uniform(.65, 1.1) * math.cos(math.tau * k / n), -z + b * rng.uniform(.65, 1.1) * math.sin(math.tau * k / n), GRASS + .006 + .001 * t) for k in range(n)], p.V((0, 0, 1)), color)
    for z in (43.8, 47.4, 23.1, 11.5):
        for _ in range(26):
            x = rng.uniform(1, 149)
            if not (z > 40 and (11 < x < 20 or 122 < x < 144)):
                bare(x, z + rng.uniform(-.2, .2), rng.uniform(.4, 2.0), rng.uniform(.16, .40), rng.choice((TURF_DK, TURF_DK, "adobe_dk")))
    for x, z in plan.BROAD + plan.THIN + plan.YOUNG:
        bare(x, z, rng.uniform(.8, 1.4), rng.uniform(.7, 1.1), "adobe_dk")
    for _ in range(46):
        x, z = rng.uniform(24, 128), rng.uniform(49.5, 63.5)
        if low(x, z) == GRASS and math.dist((x, z), plan.CLOCK) > 7:
            bare(x, z, rng.uniform(.5, 2.2), rng.uniform(.4, 1.4), TURF_DK)
    earth.finish("marks_earth")
    rng = random.Random(6)
    for x in (.9, 149.1):
        for k in range(18):
            z = 12.6 + 2.03 * k
            if z < 47.4:
                put("solid_jersey", ayuelos.jersey, x + rng.uniform(-.06, .06), z, 90 + rng.uniform(-3, 3), low(x, z))
    for k in range(74):                                                                      # nobody crosses to the other half
        put("solid_jersey", None, 1.6 + 2.01 * k, 12.2 + rng.uniform(-.04, .04), rng.uniform(-2, 2), GRASS)
    zone.shut += [(-1, 0, 1.2, 112), (148.8, 0, 151, FENCE), (-1, 0, 151, 12.4)]
    for n, x in enumerate(range(-61, 199, 26)):
        near = 0 < x < 150
        for z, turn, y in ((42.9, 180, KERB), (12.9 if near else 12.0, 0, GRASS), (-18.2, 180, GRASS), (-39.0, 0, KERB)):
            if z > 40 and (10 < x < 22 or x > 196):
                continue
            put("solid_pole_mast" if near and z > 12 else "far_mast", i26.mast, x, z, turn, y)
    for words, x, z, turn, color in ((("DESVÍO", "VÍA CERRADA"), 24, 42.4, 90, "orange"), (("EL DORADO", "CENTRO"), 122, 14.4, -90, "zocalo_green")):
        sign = Part()
        ayuelos.sign(sign, words, 3.2, 1.4, (0, 0, 0), 0, color, "plate" if color != "orange" else "ink", .36)
        for v in (-1.2, 1.2):
            bar(sign, (v, .06, -2.6), (v, .06, .6), .04, "iron")
        stand(sign, f"solid_pole_sign_{x}", x, z, turn, 2.6 + low(x, z))
    for n, (x, z, turn, words, cross) in enumerate(((90.2, 22.9, -90, "50", False), (118, 22.9, -90, "50", False), (122.6, 38.4, 180, "", True), (8.6, 37.8, 90, "", True), (142.2, 38.4, 180, "P", True))):
        stand(i26.round_sign(words, cross), f"solid_pole_round_{n}", x, z, turn, low(x, z))
    for x, z, turn, how in ((106.0, 42.9, 180, 0), (50.0, 42.9, 180, 90), (68.0, 82.6, 0, 0), (92.0, 82.6, 0, 0), (100.0, 82.6, 0, 90), (60.0, 121.0, 90, 0), (96.4, 130.0, -90, 0), (62.0, 146.4, 0, 0), (28.0, 124.0, 90, 0)):
        put("solid_bench", ayuelos.bench, x, z, turn, low(x, z) + (.24 if how else 0), how)
    for x in (105.4, 54.0):
        put("solid_pole_hoops", i26.hoops, x, 34.55, 0, KERB)
    for n, (x, z) in enumerate(((25, 42.4), (26, 42.9), (53.4, 42.8), (106.4, 38.6), (107.2, 38.9), (41.2, 14.0), (87.4, 22.6), (128.8, 111.0), (129.2, 110.2), (66.2, 81.0), (43.0, 183.8))):
        put("solid_rubbish_bag", lambda: calle.rubbish_bag(6), x, z, 47 * n, low(x, z))
    for n, (x, z) in enumerate(((42.4, 15.4), (88.8, 20.9), (72.6, 42.6), (120.6, 55.6), (66.0, 83.0), (128.6, 94.6), (100.0, 118.0))):
        put("solid_carton", calle.carton, x, z, 61 * n, low(x, z))
    for n, (x, z, turn) in enumerate(((94.6, 42.4, 10), (95.3, 42.8, 40), (112.0, 41.4, 80), (133.8, 45.2, 20), (71.2, 41.6, 70))):
        put(f"solid_suitcase_{n % 2}", lambda: suitcase(n % 2), x, z, turn, KERB)
    zone.checks.update({"lawn between": (66, 18.4, GRASS), "26": (58, 29, 0), "pavement": (100, 40.4, KERB), "way round": (15.6, 60, 0)})


def suitcase(n):
    part = Part()
    part.box((.46, .24, .64), (0, 0, .36), ("wall_blue_dk", "zocalo_red")[n], .04)
    for x in (-.12, .12):
        bar(part, (x, .08, .68), (x, .08, .98), .01, "chrome")
    bar(part, (-.12, .08, .98), (.12, .08, .98), .014, "ink")
    for x in (-.18, .18):
        part.box((.05, .10, .05), (x, .06, .025), "ink")
    return part


def green():
    """Trees, leaves and tufts. Before the building they stand as in the photos."""
    rng = random.Random(27)
    spare = [r for r in (*plan.PAVILIONS, FRONT, BAR, NECK, *LOW, BOOTH, plan.GLASS, WING, *LINKS, *CROSS)] + [(x - 2.6, z - 2.6, x + 2.6, z + 2.6) for x, z in TOWERS]
    spare += [(plan.CLOCK[0] - 6.4, plan.CLOCK[1] - 5, plan.CLOCK[0] + 6.4, plan.CLOCK[1] + 6), (PAD[0] - 6, PAD[1] - 6, PAD[0] + 6, PAD[1] + 6)]
    free = lambda x, z, by=.6: not any(a - by < x < c + by and b - by < z < d + by for a, b, c, d in spare)
    litter = lambda x, z, n=4: [put(f"paper_leaves_{rng.randrange(4)}", lambda: u.litter(rng.randrange(99)), x + q * math.cos(a), z + q * math.sin(a), rng.uniform(0, 360), low(x, z) + .012) for a, q in ((rng.uniform(0, math.tau), rng.uniform(.4, 3.4)) for _ in range(n))]
    for n, (x, z) in enumerate(plan.BROAD):
        k = n % 4
        put(f"solid_tree_broad_{k}", lambda: i26.broad(k + 1, (11.6, 9.8, 12.6, 8.8)[k], (5, 4, 6, 5)[k]), x, z, 77 * n, GRASS)
        litter(x, z)
    for n, (x, z) in enumerate(plan.THIN):
        k = n % 3
        put(f"solid_tree_thin_{k}", lambda: i26.thin(k + 1, (16.5, 14.0, 18.0)[k]), x, z, 101 * n, GRASS)
        litter(x, z, 2)
    for n, (x, z, tall) in enumerate(plan.PALMS):
        stand(i26.palm(n + 1, tall, 2.7 if tall > 1 else 1.9), f"solid_tree_palm_{n}", x, z, 40 * n, GRASS)
    for n, (x, z) in enumerate(plan.YOUNG):
        k = n % 3
        put(f"solid_tree_young_{k}", lambda: ayuelos.tree(k + 3, 3.6 + .6 * k), x, z, rng.uniform(0, 360), GRASS)
    for n, (x, z) in enumerate(plan.TREES):
        k = n % 3
        court = 55 < x < 99 and 112 < z < 178
        if court and n % 2:
            put(f"solid_tree_{k}", lambda: ayuelos.tree(k + 3, 5.8 + .9 * k), x, z, rng.uniform(0, 360), GRASS)
        elif n % 7 == 6:
            put(f"solid_tree_pine_{k}", lambda: u.pine(k + 1, 8.5 + 1.4 * k), x, z, rng.uniform(0, 360), GRASS)
        else:
            put(f"solid_tree_eucalyptus_{k}", lambda: i.eucalyptus(k + 1, 14.0 + 2.2 * k), x, z, rng.uniform(0, 360), GRASS)
        litter(x, z, 3)
    # Those that one only sees: along the avenue on both sides, across it, and round the junction.
    spots = [(x + rng.uniform(-2, 2), z + rng.uniform(-3, 3)) for x in (-66, -52, -38, -24, -10, 158, 172, 186, 198) for z in (17,)] + [(x + rng.uniform(-3, 3), z + rng.uniform(-3, 3)) for x in range(-66, 200, 13) for z in (-23, -46)]
    spots += [(x, z) for x, z in ((131, -44.5), (141, -49.5), (150.5, -45), (159, -48.5), (168, -44.8), (177, -48), (186, -45), (195, -48.6))]      # they hide most of the Gobernación
    spots += [(-13, 70), (-20, 80), (-10, 86), (-24, 66), (152, 48.0), (163, 51), (178, 51), (191, 50), (153, 116), (164, 118), (175, 119), (154, 134), (-40, 112), (-28, 118), (-12, 122), (-38, 140), (-22, 150), (-10, 142), (-36, 170), (-20, 184), (155, 160), (158, 180), (172, 188)]
    for n, (x, z) in enumerate(spots):
        k = n % 4
        put(f"far_tree_{k}", lambda: i26.broad(k + 7, (11.4, 9.6, 12.4, 10.4)[k], 4), x, z, 67 * n, 0)
    for n in range(200):
        x, z = rng.uniform(2, 148), rng.uniform(14, 188)
        if free(x, z):
            put(f"paper_leaves_{rng.randrange(4)}", None, x, z, rng.uniform(0, 360), low(x, z) + .016)
    parts = {}
    for n in range(1500):
        x, z = rng.uniform(1, 149), rng.uniform(13, 188)
        if free(x, z) and low(x, z) == GRASS:
            calle.tuft(parts.setdefault((int(x // 30), int(z // 30)), Part()), (x, -z, GRASS), rng.uniform(.18, .46), rng, 4)
    for (a, b), part in parts.items():
        centred(part.finish(f"tufts_{a}_{b}"))
    for n in range(120):
        x, z = rng.uniform(3, 147), rng.uniform(24, 118)
        if free(x, z):
            put(f"paper_{n % 3}", lambda: calle.newspaper(n), x, z, rng.uniform(0, 360), low(x, z) + .018)
    for n, (x, z, turn) in enumerate(((93.6, 58.6, 30), (124.4, 141.0, 140), (24.6, 127.0, 80), (96.0, 168.6, 20), (37.0, 176.0, 60), (58.4, 133.4, 100), (48, 19.4, 10))):
        put(f"solid_branch_{n % 2}", lambda: u.branch(n), x, z, turn, GRASS)


def around():
    """What one sees over the fence, where it is in reality: the neighbour in orange brick with
    its car park, the bridge and the station up the avenue, the Gobernación with its pyramid
    across it, Carrera 50 on its viaduct, and the hills to the east."""
    rng, near, far = random.Random(12), Part(), Part()
    across_ = lambda z: 84 + .67 * (z - 84) - 6 if z < 0 else z                              # the avenue is narrower here than it is
    stand(i26.pyramid(), "far_gobernacion", 183, -66, 180, 0)
    stand(i26.offices(30, 14, 2, 9, BRICK, BRICK_DK, False), "far_gobernacion_side", 150, -60, 180, 0)
    blocks = 0
    for x, z, w, d, n in CITY:
        z = across_(z)
        if (n, round(w)) == (3, 35):                                                         # the one with the pyramid
            continue
        if 150 < x < 232 and 84 < z < 200 and n > 1:
            stand(i26.offices(w, d, n, blocks, "tile_b" if blocks % 3 else BRICK, "tile_d", n > 3), f"far_neighbour_{blocks}", x, z, 0, 0)
            blocks += 1
            continue
        part = near if math.hypot(x - 75, z - 100) < 170 else far
        light, dark = rng.choice((("tile_b", "tile_d"), ("stone_lt", "stone_dk"), ("wall_white_dk", "stone"), (BRICK, BRICK_DK), ("bus_grey", "steel_dk")))
        rise = 3.0 if n > 2 else 3.6
        h = rise * n + .5
        a, b, c, e = x - w / 2, z - d / 2, x + w / 2, z + d / 2
        for k, (p0, p1) in enumerate((((a, e), (c, e)), ((c, b), (a, b)), ((c, e), (c, b)), ((a, b), (a, e)))):
            front = face_of(part, p0, p1, 0)
            front.panel(0, front.long, -2, h, dark if k > 1 else light)
            for s in range(n):
                front.panel(.6, front.long - .6, rise * s + 1.0, rise * s + 2.3, "seat_dk" if (s + n) % 5 else "glass", .05)
        part.face([(a, -e, h), (c, -e, h), (c, -b, h), (a, -b, h)], "zocalo_grey")
    near.finish("far_city_near")
    far.finish("far_city")
    stand(i26.curved(), "far_curved", -8, 236, 0, 0)
    # The neighbour's car park, its gate and the stalls before it.
    for n, z in enumerate((57, 66, 75, 84, 93, 102)):
        for k in range(16):
            if rng.random() < .62:
                c = rng.randrange(5)
                put(f"far_car_{c}", lambda: i26.car(("bus_grey", "plate", "iron_lt", "zocalo_red", "steel_dk")[c]), 156 + 2.7 * k, z, 180 * (n % 2) + rng.uniform(-3, 3), KERB)
    for k in range(4):
        if k != 1:
            put("far_fence", lambda: i26.fence(12.2, 4), 150.4 + 12.4 * k, 51, 0, GRASS)
    hut = Part()
    cube(hut, 166, 51.4, 172, 54.6, KERB, KERB + 2.7, BRICK)
    cube(hut, 164.6, 50.4, 173.4, 55.6, KERB + 2.7, KERB + 2.95, "plate")
    front = face_of(hut, (172, 51.4), (166, 51.4), KERB)
    front.panel(.5, 5.5, .9, 2.2, "seat_dk", .03)
    hut.finish("far_hut")
    stand(i26.pylon(), "far_pylon", 170.5, 45.4, 194, KERB)
    for n, (x, z, turn, cloth) in enumerate(((176.4, 44.6, 188, "stone_lt"), (173.0, 46.8, 196, "wall_white_dk"), (169.6, 48.6, 200, "stone_lt"))):
        stand(i26.stall(cloth, n), f"far_stall_{n}", x, z, turn, KERB)
    for n, (x, z) in enumerate(((180.6, 47.6), (184, 46.6), (188.4, 47.8))):
        put(f"far_umbrella_{n % 3}", lambda: i26.umbrella(*(("wall_blue", "plate"), ("orange", "yellow"), ("zocalo_green", "plate"))[n % 3]), x, z, 180 + 20 * n, KERB)
    stand(i26.footbridge(), "far_bridge", *plan.BRIDGE, 180, 0)
    stand(i.station(44.0, 5.0), "far_station", *plan.STATION, 0, KERB)
    road = Part()                                                                            # the avenue goes on
    for z0, z1, color in ((23.5, 34, ASPHALT), (2, 11, ASPHALT), (-7, 1, ASPHALT), (-17, -8, ASPHALT), (-38, -29, ASPHALT), (34, 44, PAVE), (11, 23.5, TURF), (-29, -17, TURF)):
        for a, b in ((200, 420), (-220, -72)):
            road.face([(a, -z1, -.02), (b, -z1, -.02), (b, -z0, -.02), (a, -z0, -.02)], color)
    for a, b, c, d in ((200, -200, 420, -38), (200, 44, 420, 330), (-220, -200, -72, -38), (-220, 44, -72, 330), (-72, -200, 200, -48), (-72, 228, 200, 330)):
        road.face([(a, -d, -.04), (c, -d, -.04), (c, -b, -.04), (a, -b, -.04)], TURF)
    road.finish("far_road")
    for n, x in enumerate((-48.6, -60.4)):
        put("far_viaduct", i26.viaduct, x, -4, 0, 0)
    p.horizon((75, 100), hills=(math.radians(214), 140), near=230, under=-2.2, roofs=0)
    rng, part = random.Random(4), Part()                                                     # and behind them the high ones, Monserrate among them
    peaks = []
    for k in range(49):
        a = math.radians(214 - 76 + 152 * k / 48)
        tall = 150 + 30 * math.sin(k * .42 + .6) + 15 * math.sin(k * 1.3) + rng.uniform(-6, 6)
        peaks.append((75 + 1050 * math.cos(a), -100 + 1050 * math.sin(a), tall * math.sin(math.pi * (k + 1.5) / 51) ** .45))
    for (a, b, h), (c, d, g) in zip(peaks, peaks[1:]):
        part.face([(c, d, -5), (a, b, -5), (a, b, h * .55), (c, d, g * .55)], "hill_d")
        part.face([(c, d, g * .55), (a, b, h * .55), (a, b, h), (c, d, g)], "zocalo_green")
    part.finish("far_hills_high")
    # The city in between: a belt of trees, and roofs of all colours over it.
    rng, belt, roofs = random.Random(15), Part(), Part()
    way = lambda x, z: abs(z + 2) < 46 or -76 < x < -36                                      # one looks along both avenues
    for k in range(230):
        a, far_ = math.tau * k / 230 + rng.uniform(-.02, .02), rng.uniform(188, 236)
        x, z = 75 + far_ * math.cos(a), 88 - far_ * math.sin(a)
        if way(x, z) and rng.random() < .8:
            continue
        r = rng.uniform(5, 9)
        i26.clump(belt, p.V((x, -z, rng.uniform(3.2, 4.6))), r, rng.uniform(9, 14), rng.choice((LEAF, LEAF_DK, LEAF_DK, "hill_d")), rng, 6)
    walls_ = (("tile_b", "tile_d"), (BRICK, BRICK_DK), ("wall_white_dk", "stone"), ("bus_grey", "steel_dk"), ("stone_lt", "stone_dk"), (BRICK, BRICK_DK))
    placed = []
    def fits_i(x, z, w, d, gap=6.0):
        rad = 0.5 * math.hypot(w, d)
        return all(math.hypot(x - ox, z - oz) >= rad + or_ + gap for ox, oz, or_ in placed)
    for x, z, w, d, h, ang, col in (
        (260, 220, 22, 18, 56, 0.08, BRICK), (310, 110, 24, 18, 68, -0.05, "steel_dk"),
        (190, -140, 22, 17, 52, 0.1, BRICK_DK), (-140, 195, 22, 18, 50, -0.08, "stone_lt"),
        (-165, 28, 20, 16, 46, 0.04, BRICK), (65, 290, 24, 18, 58, 0.02, "stone"),
        (28, -168, 22, 18, 54, -0.06, BRICK), (-125, -135, 20, 16, 44, 0.09, "wall_white_dk"),
    ):
        placed.append((x, z, 0.5 * math.hypot(w, d)))
        roofs.box((w, d, h), (x, -z, h / 2 - 2), col, turn=Matrix.Rotation(ang, 3, "Z"))
        roofs.box((w * 0.56, d * 0.56, 2.8), (x, -z, h + 1.4 - 2), "stone_dk", turn=Matrix.Rotation(ang, 3, "Z"))
    for k in range(120):
        w, d, n = rng.uniform(14, 34), rng.uniform(12, 24), rng.choice((3, 4, 5, 5, 6, 8, 11, 14))
        light, dark = rng.choice(walls_)
        for attempt in range(8):
            a, far_ = math.tau * k / 120 + rng.uniform(-.03, .03) + attempt * 0.025, rng.uniform(250, 390)
            x, z = 75 + far_ * math.cos(a), 88 - far_ * math.sin(a)
            if not way(x, z) and fits_i(x, z, w, d, 6.0):
                placed.append((x, z, 0.5 * math.hypot(w, d)))
                q = [(x - w / 2, z - d / 2), (x + w / 2, z - d / 2), (x + w / 2, z + d / 2), (x - w / 2, z + d / 2)]
                for j in range(4):
                    front = face_of(roofs, q[(j + 1) % 4], q[j], 0)
                    front.panel(0, front.long, -2, 3 * n + .6, light if j % 2 else dark)
                    for m in range(1, n):
                        front.panel(.8, front.long - .8, 3 * m + .9, 3 * m + 2.1, "seat_dk" if (m + k) % 6 else "glass", .12)
                roofs.face([(a_, -b_, 3 * n + .6) for a_, b_ in q[::-1]], "zocalo_grey")
                break
    # Closer inner ring (170..248 m) so surrounding Bogotá clearly reads with clear spacing.
    inner_walls = (BRICK, BRICK_DK, "wall_white_dk", "stone", "stone_lt", "tile_b")
    for k in range(95):
        w, d, h = rng.uniform(14, 26), rng.uniform(11, 20), rng.choice((12, 16, 22, 28, 36, 46))
        for attempt in range(8):
            a, far_ = math.tau * k / 95 + rng.uniform(-.03, .03) + attempt * 0.025, rng.uniform(170, 246)
            x, z = 75 + far_ * math.cos(a), 88 - far_ * math.sin(a)
            if not way(x, z) and fits_i(x, z, w, d, 6.0):
                placed.append((x, z, 0.5 * math.hypot(w, d)))
                turn = Matrix.Rotation(a + rng.choice((0, math.pi / 2)), 3, "Z")
                roofs.box((w, d, h), (x, -z, h / 2 - 2), rng.choice(inner_walls), turn=turn)
                if h >= 22:
                    roofs.box((w * 0.56, d * 0.56, 2.4), (x, -z, h + 1.2 - 2), "stone_dk", turn=turn)
                break
    belt.finish("far_belt")
    roofs.finish("far_roofs")
    for n, x in enumerate(range(214, 380, 15)):                                              # the lawn between the carriageways goes on
        for z in (17, -23):
            put(f"far_tree_{(n + z) % 4}", None, x, z + (n * 7) % 5 - 2, 70 * n, 0)


VEHICLES = [
    # What closes the avenue on both sides.
    ("bus_azul", "bus_azul", 5.2, 27.6, 14, 0, {}), ("camioneta", "camioneta", 9.4, 32.6, 60, 0, {}), ("bus_articulado", "bus_articulado", 137.0, 25.5, 92, 0, {}), ("buseta_azul", "buseta_azul", 143.6, 18.2, 74, GRASS, {}),
    # The jam: on this side all of it goes away from the hills.
    ("bus_azul", "bus_azul", 104.0, 25.4, 91, 0, {}), ("sedan", "sedan", 24.0, 29.0, 84, 0, {"sedan_door_left": -50}), ("camioneta", "camioneta", 46.0, 25.4, 100, 0, {}),
    ("compacto", "compacto", 31.6, 32.2, 90, 0, {}), ("sedan", "sedan", 62.0, 32.4, 98, 0, {}), ("taxi", "taxi", 77.0, 25.2, 94, 0, {"taxi_door_left": -52}), ("camioneta", "camioneta", 92.6, 32.2, 86, 0, {}), ("compacto", "compacto", 117.0, 25.6, 104, 0, {}), ("taxi", "taxi", 126.4, 28.9, 88, 0, {}), ("sedan", "sedan", 52.0, 19.6, 60, GRASS, {}),
    # And on the other carriageways, that one only sees.
    ("bus_articulado", "bus_articulado", 62.0, -3.0, 90, 0, {}), ("taxi", "taxi", 98.4, 6.6, 82, 0, {}), ("sedan", "sedan", 38.4, 3.6, 92, 0, {}), ("bus_azul", "bus_azul", 122.0, -12.6, -88, 0, {}), ("compacto", "compacto", 20.6, 9.2, 96, 0, {}),
    # In the compound.
    ("camioneta", "camioneta", 133.6, 72.0, 24, KERB, {}), ("camioneta", "camioneta", 88.0, 73.2, 2, KERB, {}), ("sedan", "sedan", 96.0, 73.4, 184, KERB, {"sedan_boot": [55, "x"]}), ("camioneta", "camioneta", 132.0, 99.0, 172, KERB, {}), ("compacto", "compacto", 140.0, 126.0, 90, KERB, {}), ("sedan", "sedan", 140.0, 90.6, 92, KERB, {}), ("taxi", "taxi", 60.0, 187.6, 84, KERB, {}),
    ("moto", "moto", 121.6, 56.0, 60, GRASS, {}), ("paradero", "paradero", 117.0, 42.6, 180, KERB, {}), ("callejero", "caneca", 74.6, 42.8, 0, KERB, {}), ("callejero", "caneca", 114.6, 42.8, 0, KERB, {}), ("callejero", "caneca", 87.6, 81.0, 0, KERB, {}),
]
BURNT = (6, 11, 18)                      # which of them the fire took


def burn(numbers):
    """Turns vehicles to soot and rust, windows and all."""
    soot = [kit.swatch_uv(name) for name in ("ink", "iron", "ink", "tile_d", "stone_dk", "wood_dk")]
    done = {}
    for obj in [o for o in p.scene().objects if o.type == "MESH"]:
        if not any(obj.name.startswith(f"solid_{VEHICLES[n][1]}_{n}") for n in numbers):
            continue
        if obj.data not in done:
            mesh = done[obj.data] = obj.data.copy()
            rng = random.Random(len(done))
            uv = mesh.uv_layers[0].data
            for face in mesh.polygons:
                face.material_index = 0
                tone = rng.choice(soot[:3] if face.normal.z > .5 else soot)
                for k in face.loop_indices:
                    uv[k].uv = tone
        obj.data = done[obj.data]
    print("BURNT", len(done), "meshes", flush=True)


HUIDA = (103.15, 104.25)           # the emergency door of the last laboratory, from x to x


def last_laboratory():
    """Where the only dose is kept, and the short way out from it into the garden."""
    y, x = Y0, sum(HUIDA) / 2
    doors.hang("huida", x, 111.85, y, HUIDA[1] - HUIDA[0], 2.15, "x", 1, "red", "la salida de emergencia")
    sign = Part()
    side = face_of(sign, (200, 111.7), (0, 111.7), y)
    side.slab(200 - x - .62, 200 - x + .62, 2.24, 2.54, "zocalo_green", .04)
    side.words("SALIDA", 200 - x, 2.39, .17, "plate", .045, weight=1.4)
    centred(sign.finish("in_sign_out"))
    way_out(x + 1.4, 111.65, y, 180, (91, 105, 107, 111.7, y, y + TALL), .9)
    # A small cold cabinet on the bench by that door: a box with a shelf, and its own door.
    cx, cz, base = 101.2, 111.34, y + .92
    box = Part()
    w, d, h = .58, .46, .62
    for a, b, c, e, f, g in ((-w / 2, -w / 2 + .04, -d / 2, d / 2, 0, h), (w / 2 - .04, w / 2, -d / 2, d / 2, 0, h), (-w / 2, w / 2, d / 2 - .04, d / 2, 0, h), (-w / 2, w / 2, -d / 2, d / 2, 0, .05), (-w / 2, w / 2, -d / 2, d / 2, h - .05, h)):
        box.box((b - a, e - c, g - f), ((a + b) / 2, (c + e) / 2, (f + g) / 2), "wall_white")
    box.box((w - .12, .012, .05), (0, d / 2 - .05, h - .10), "lens")                          # the light inside, and the rack for the tubes
    box.box((.34, .16, .035), (0, 0, .10), "steel")
    for k in (-1, 1):
        box.box((.03, .14, .09), (.155 * k, 0, .085), "steel")
    stand(box, "solid_dose_cabinet", cx, cz, 180, base)
    leaf = Part()
    leaf.box((w - .01, .045, h - .01), ((w - .01) / 2, 0, h / 2), "bus_grey", .008)
    leaf.box((.03, .05, .22), (w - .08, -.045, h * .5), "chrome", .006)
    leaf.box((.30, .006, .11), (w * .46, -.026, h * .74), "zocalo_red")
    kit.text(leaf, "MUESTRAS", .045, kit.frame((w * .46, -.030, h * .74), (1, 0, 0), (0, 0, 1)), "plate", weight=1.3)
    leaf.box((.12, .006, .05), (w * .46, -.026, h * .30), "ink")
    name = doors.leaf("dosis", leaf, (cx + w / 2, cz - d / 2 - .024), base, 180, -104)
    doors.plans.append(([name], "la nevera", True))
    zone.glows.append((cx, cz - .5, y + 1.7, .35, (91, 105, 107, 111.7, y, y + TALL)))
    zone.spots.append(("dosis", cx, cz, base + .40))
    zone.marks["huida"] = (x, y, 110.7, math.pi)                                             # before the door, looking out
    zone.marks["huida_afuera"] = (x, KERB, 113.8, math.pi)
    zone.checks.update({"last laboratory": (101.2, 110.2, y), "way out": (x, 113.8, KERB)})


def medicines_and_notes():
    """Where the story may lay the medicines and what was written about the virus."""
    y, up = Y0, Y1
    zone.spots += [("medicina_1", 68.55, 99.4, y + 1.4), ("medicina_2", 66.4, 95.72, y + 1.0), ("medicina_3", 60.6, 98.2, y + 1.0), ("medicina_4", 78.55, 129.6, y + 1.0), ("medicina_5", 69.7, 130.0, y + 1.0), ("medicina_6", 86.9, 96.02, y + 1.3)]
    notes = [("nota_1", 64.6, 110.6, y + 1.0), ("nota_2", 96.4, 108.0, y + 1.3), ("nota_3", 68.6, 109.5, up + 1.1), ("nota_4", 62.4, 99.3, up + 1.1)]
    zone.spots += notes


def compose(zone):
    x, z = plan.START
    zone.marks.update(start=(x, 0, z, math.pi), to_26=(x, 0, z - 1.2, 0))
    outside()
    hall()
    inside()
    cold_wing()
    medicines_and_notes()
    booth()
    compound()
    pavement()
    avenue()
    green()
    around()
    cuartos.furnish(sys.modules[__name__])
    p.neutral_materials()
    fresh = p.deliver(VEHICLES)
    burn(BURNT)
    return fresh


def photo(x, z, heading, pitch, fov, wide=1024, high=629, away=60, height=2.5):
    """The spot and the angle of a photo of the real street: metres along and away from the
    real front, compass, tilt, and the photo's own opening from top to bottom."""
    (a, c), t, u_ = plan.spot(x, z), math.radians(heading - 57), math.radians(pitch)
    lens = 18 / (math.tan(math.radians(fov / 2)) * wide / high)
    eye = (a, c, height)
    return eye, (a - away * math.sin(t), c + away * math.cos(t), height + away * math.tan(u_)), lens, (wide, high)


VIEWS = {
    "real_1": photo(65.6, -78.0, 62, 3, 45), "real_2": photo(95.3, -79.2, 70, 3, 60, 896, 550), "real_4": photo(65.6, -78.0, 66, 2, 20), "real_5": photo(135.6, -80.6, 45, 5, 80, 896, 550), "real_5a": photo(115.6, -80.3, 55, 4, 75, 896, 550),
    "real_6": photo(65.6, -78.0, 250, 5, 90, 896, 550), "real_7": photo(167.6, -82.9, 310, 6, 90, 896, 550), "real_9": ((126.1, -31, 2.5), (126.1 + 60 * math.sin(math.radians(13)), -31 - 60 * math.cos(math.radians(13)), 10.9), 18 / (896 / 550), (896, 550)), "real_8": photo(-.2, -70.7, 165, 6, 90, 896, 550),
    "laboratorio_3": ((94, 106, 1.8), (103, 111.4, 1.2), 14), "huida": ((99.4, 118.5, 1.65), (103.7, 112, 1.5), 18), "llegada_huida": ((127.6, 100, 1.65), (104, 113, 1.5), 24),
    "llegada": ((95, 40.4, 1.65), (84, 70, 3.4), 20), "porton": ((131, 37, 1.65), (131, 60, 3), 18), "campamento": ((47, 66, 1.65), (30, 57, 1.6), 20), "portal": ((86, 68, 1.65), (75, 84, 4.6), 18), "circulo": ((58, 64, 1.65), (45, 54, 1), 20), "patio": ((126, 82, 1.65), (84, 68, 3), 18), "larga": ((26, 78, 1.65), (100, 84, 4), 20), "prado": ((60, 15, 1.65), (80, 84, 5), 24),
    "parqueadero": ((134, 66, 1.65), (133, 120, 3), 20), "derecha": ((130, 182, 1.65), (112, 130, 3), 20), "jardin_a": ((61, 114.6, 1.65), (62, 152, 3), 18), "jardin_b": ((90, 174, 1.65), (92, 140, 3.4), 18), "ala": ((30, 187, 1.65), (90, 190, 3), 20), "izquierda": ((25, 100, 1.65), (12, 150, 3), 20), "cruce": ((24, 41, 1.65), (-40, 60, 4), 18),
    "recepcion": ((78, 87, 1.8), (76, 95, 2.0), 15), "escalera": ((82, 101.4, 1.8), (73, 97, 2.0), 15), "corredor": ((50, 103.6, 1.8), (100, 103.4, 1.5), 18), "archivo": ((57, 105.6, 1.8), (52, 111, 1.3), 14), "farmacia": ((65, 101.6, 1.8), (64, 96, 1.3), 14), "laboratorio": ((93.6, 101.6, 1.8), (86, 96, 1.2), 14), "laboratorio_2": ((96, 101.4, 1.8), (104, 96, 1.2), 14),
    "guardia": ((90, 105.8, 1.8), (81, 111, 1.2), 14), "arriba_corredor": ((60.4, 103.6, 6.4), (94, 103.4, 6.0), 18), "direccion": ((70, 101.4, 6.4), (61, 97, 5.8), 14), "juntas": ((74, 106, 6.4), (62, 110, 5.8), 14), "observacion": ((86.2, 101.3, 6.4), (92, 96, 5.6), 14), "esclusa": ((77, 121, 1.8), (75, 128, 1.4), 14), "frio": ((75.8, 128.9, 1.8), (74, 136, 1.1), 14), "maquinas": ((83.6, 143.2, 1.8), (72, 138, 1.4), 14), "garita": ((127.6, 52.6, 1.75), (125.6, 50, 1.1), 14),
    "samples": ((57.8, 101.4, 1.8), (50, 96, 1.2), 14), "lab_1": ((84.2, 97.6, 1.8), (93, 101.6, 1.4), 14), "lab_2": ((96.4, 96.8, 1.8), (105, 101.4, 1.3), 14), "lab_3": ((93, 110, 1.8), (103, 105.6, 1.4), 14),
    "families": ((76.6, 101.2, 1.8), (82.6, 98.6, 1.4), 16), "plan": ((80.2, 102.6, 1.75), (80.6, 104.8, 1.68), 20), "hallway": ((94, 103.6, 1.8), (60, 103.4, 1.6), 16), "registry": ((74, 110.4, 1.8), (64, 106, 1.3), 14), "guards": ((80, 111, 1.8), (89, 105.6, 1.3), 14), "passage": ((77, 105.6, 1.8), (77, 112, 1.3), 14),
    "lock": ((70.4, 126.8, 1.8), (82, 121.4, 1.3), 14), "lock_2": ((77.6, 121, 1.8), (75.4, 128, 1.5), 16), "cold": ((78.2, 134.6, 1.8), (71, 130, 1.1), 13), "cold_2": ((72.8, 134.2, 1.8), (76, 128.4, 1.5), 14),
    "landing": ((75.6, 101.4, 6.4), (82.8, 97.6, 5.8), 15), "meeting": ((60.4, 111, 6.4), (74, 105.8, 5.9), 14), "ward": ((84, 101.2, 6.4), (93.4, 97, 5.6), 13), "isolation": ((94.2, 105.8, 6.4), (80, 110, 5.6), 13), "isolation_2": ((82, 106, 6.4), (94, 110, 5.6), 13), "isolation_wall": ((84.4, 107.6, 6.4), (79.2, 108.6, 6.2), 16),
    "garden": ((103.8, 113.6, 1.7), (122, 116, 1.3), 16), "lobby": ((77, 85, 1.8), (80, 91, 1.6), 14), "garage": ((81, 142, 1.8), (76, 144, 1.7), 16),
    "reja_huida": ((95.4, 115.4, 1.7), (100, 113.0, 1.1), 17), "redoubt": ((103.9, 112.5, 1.8), (99.4, 113.4, 1.4), 15), "redoubt_up": ((100.4, 113.2, 2.75), (94, 114.6, .8), 16), "queue": ((82.6, 90.6, 1.8), (76, 86.6, .7), 14), "queue_2": ((76.4, 91.2, 1.8), (80.6, 86.6, .6), 15), "west": ((56.4, 103.8, 1.8), (47, 103.4, 1.5), 15), "east": ((96.6, 103.8, 1.8), (107, 103.2, 1.5), 15), "middle": ((62.4, 104.3, 1.8), (74, 102.6, 1.5), 16), "lines": ((94, 186, 1.7), (92, 160, 1.4), 18),
    "head": ((69.4, 101.2, 6.4), (60, 97.4, 5.7), 14), "arriba": ((75, 90, 300), (75, 89.9, 0), 45), "vuelo": ((70, -30, 60), (78, 90, 0), 24),
}
ENTRY = dict(about="The institute of health on Calle 26, after the real one: its lawn with the clock of flowers, a comb of 100 by 100 metres, laboratories, archive and cold room.", centre=(75, 104), half=118, height=(-.2, 10.6),
             powered=[(73.4, 88.6), (53.4, 103.5), (99.4, 103.5), (88.8, 98.7), (48.3, 111.1), (72.4, 134.9), (84.2, 101.42), (88.25, 110.8)],
             cold=[0, 1, 2, 3, 4, 5], candles=[6, 7])                    # tubes that fail, but for the ward and the guards, where people lived for days

if __name__ == "__main__":
    i26.colours()
    p.build(zone, compose, VIEWS, ENTRY)
