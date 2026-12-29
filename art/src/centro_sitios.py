"""What one goes into in El Centro, and what three weeks left in its streets.

The rooms stand behind the fronts of centro_real.py (its ROOMS): x runs along the front from
the left of whoever looks at it, and z is negative towards the back. The things of the street
stand on their own origin. Words are our own and short: notes of people who looked for each
other, prices, orders of an army that is not here any more.
"""
import math
import random

from mathutils import Matrix, Vector

import bogota
import calle
import kit
from ayuelos import Z, bar
from centro import GOODS, KERB, Front, counter, goods, hanger, pack, rack, room, saint, till
from centro_real import AISLE, NAVE, ROOMS
from kit import GLASS, GLOW, Part

V = Vector
GOODS.setdefault("books", (("zocalo_red", "wall_blue_dk", "wood", "zocalo_green", "canvas", "wall_ochre", "knit", "seat_dk", "plate"), (.14, .34), (.19, .28)))


def holes(name, side="S"):
    return [(side, a, b, low, high) for a, b, low, high in ROOMS[name]["holes"]]


# -- rooms ---------------------------------------------------------------------------------
def cafe():
    """An old café on the corner: dark wood, a floor of black and white, a long bar with its
    copper urn, a billiard table at the back."""
    p, r = Part(), ROOMS["cafe"]
    x0, z0, x1, z1 = r["room"]
    w = room(p, x0, z0, x1, z1, r["tall"], "wall_ochre", "wood", ("canvas", "seat_dk"), "cream_dk", [*holes("cafe"), ("W", -6.6, -5.4, 0, 2.3)], .2, step=.5)
    for side in "NSEW":
        wall = w[side]
        wall.slab(0, wall.long, r["tall"] - .16, r["tall"], "wood", .08)
        if side != "S":
            wall.slab(0, wall.long, 1.12, 1.20, "wood_dk", .06)
    far, bar_wall, street = w["N"], w["E"], w["W"]
    # The bar, bottles behind it, a mirror over them.
    counter(p, x1 - 1.95, z0 + 1.5, x1 - 1.25, z1 - 2.4, "wood", "stone_lt", 1.08)
    p.box((.06, z1 - z0 - 4.1, .06), (x1 - 2.05, -(z0 + z1 - .9) / 2, KERB + .22), "chrome", .01)
    a, b = sorted((bar_wall.to(z0 + 1.2), bar_wall.to(z1 - 2.4)))
    rack(bar_wall, a, b, "food", 5, (.95, 1.35), .42, .30, "wood", "wood_dk")
    bar_wall.slab(a + .1, b - .1, 1.95, 2.95, "wood_dk", .05)
    bar_wall.panel(a + .2, b - .2, 2.03, 2.87, "bus_grey", .056)
    urn = (x1 - 1.6, -(z0 + 2.3), KERB + 1.08)
    p.lathe([(.22, 0), (.24, .08), (.20, .12), (.23, .22), (.23, .62), (.17, .74), (.05, .80), (.03, .92), (.07, .98), (0, 1.02)], 10, urn, "arepa_dk", colors=["chrome_dk", "chrome_dk", "arepa_dk", "gold", "arepa_dk", "gold", "chrome", "gold", "gold"])
    for s in (-1, 1):
        p.box((.05, .05, .04), (urn[0] - .26, urn[1] + s * .1, urn[2] + .16), "ink")
    till(p, x1 - 1.6, z0 + 4.0, -90)
    for k in range(7):                                                   # cups that nobody collected
        p.lathe([(.045, 0), (.05, .06), (0, .061)], 7, (x1 - 1.75 + .1 * (k % 3), -(z0 + 4.8 + .16 * k), KERB + 1.08), "plate")
    # The wall at the back: what there is, two pictures of rain, the cues.
    far.board("BILLARES", .9, 3.5, 2.55, 3.05, "zocalo_green", "yellow_lt", .06)
    far.slab(4.4, 7.7, 1.55, 2.95, "seat_dk", .04, 0, .01)
    for v, words in ((2.66, "TINTO 2"), (2.28, "PERICO 3"), (1.90, "AROMATICA 2")):
        far.words(words, 6.05, v, .22, "canvas", .046)
    for k in range(5):
        far.slab(.55 + .09 * k, .575 + .09 * k, 1.25, 2.35, ("wood_lt", "wood", "wood_lt")[k % 3], .05, .03)
    for u, c, d in ((1.6, "wall_blue_dk", "bus_grey"), (6.6, "olive", "cover")):
        street.slab(u - .62, u + .62, 1.62, 2.52, "wood_dk", .05, 0, .01)
        street.panel(u - .54, u + .54, 1.70, 2.44, d, .052)
        street.panel(u - .54, u + .54, 1.70, 1.98, c, .054)
        for k in range(4):
            street.panel(u - .4 + .24 * k, u - .28 + .24 * k, 1.9, 2.1 + .07 * (k % 2), "seat_dk", .056)
    # The billiard table.
    x, z = x0 + 2.35, z0 + 1.75
    p.box((2.55, 1.42, .16), (x, -z, KERB + .72), "wood", .02)
    p.box((2.30, 1.17, .02), (x, -z, KERB + .80), "cart_green", 0)
    for a, b, c, d in ((0, .65, 2.55, .12), (0, -.65, 2.55, .12), (1.21, 0, .12, 1.3), (-1.21, 0, .12, 1.3)):
        p.box((c, d, .07), (x + a, -z + b, KERB + .825), "wood_dk", .01)
    for sx in (-1.05, 1.05):
        for sy in (-.5, .5):
            p.box((.16, .16, .66), (x + sx, -z + sy, KERB + .33), "wood_dk", .02, taper=(.8, .8))
    for dx, dy, c in ((-.5, .2, "plate"), (.35, -.25, "bus_red"), (.52, .1, "yellow_lt")):
        p.lathe([(0, 0), (.026, .008), (.034, .03), (.026, .054), (0, .062)], 7, (x + dx, -z + dy, KERB + .81), c)
    bar(p, (x - .9, -z - .2, KERB + .84), (x + .3, -z + .45, KERB + .90), .012, "wood_lt")
    # Somebody has slept behind the bar.
    p.box((.62, 1.75, .07), (x1 - .62, -(z1 - 3.6), KERB + .04), "wall_blue_dk", .02)
    p.box((.44, .30, .12), (x1 - .62, -(z1 - 2.95), KERB + .11), "canvas", .04)
    w["S"].slab(w["S"].long - .9, w["S"].long - .35, 1.5, 1.9, "card", .03)
    return p


def pawnshop():
    """Buys and sells: everybody's radios and guitars behind a grille, each with its label."""
    p, r = Part(), ROOMS["compraventa"]
    x0, z0, x1, z1 = r["room"]
    w = room(p, x0, z0, x1, z1, r["tall"], "aguamarina", "zocalo_grey", ("slab_b", "slab_a"), "wall_white_dk", holes("compraventa"), .2, step=.7)
    rack(w["E"], .4, w["E"].long - .3, "radios", 51, (.30, .92, 1.54), .6, .42)
    rack(w["N"], .4, 3.1, "tools", 52, (.30, .74, 1.18, 1.62), .5)
    north, west = w["N"], w["W"]
    # Guitars on the wall, and a small sign that says the last word about one of them.
    for k, c in enumerate(("wood_lt", "arepa_dk", "wood")):
        m = north.at(3.75 + .72 * k, 1.75, .05)
        turn = Matrix((north.u, V((0, 0, 1)), north.n)).transposed()
        p.lathe([(.17, 0), (.17, .07), (0, .071)], 9, m, c, turn=turn)
        p.lathe([(.13, 0), (.13, .07), (0, .071)], 9, m + V((0, 0, .22)), c, turn=turn)
        p.lathe([(.045, .072), (0, .073)], 7, m + V((0, 0, .08)), "ink", turn=turn, caps=(False, False))
        north.slab(3.75 + .72 * k - .03, 3.75 + .72 * k + .03, 2.05, 2.62, "wood_dk", .10, .05)
    north.slab(4.1, 5.15, 1.12, 1.48, "canvas", .04)
    north.words("NO SE VENDE", 4.62, 1.38, .10, "bus_red", .046)
    north.words("ELLA VUELVE", 4.62, 1.22, .10, "ink", .046)
    west.board("ORO Y PLATA", .8, west.long - 1.6, 2.35, 2.85, "zocalo_red", "yellow_lt", .06)
    # A counter with a grille to the ceiling; its little door has been forced.
    z = z0 + 2.9
    counter(p, x0 + .05, z - .3, x1 - 1.75, z + .3, "zocalo_grey", "stone_lt")
    for k in range(17):
        x = x0 + .15 + k * (x1 - x0 - 2.0) / 16
        if k not in (7, 8):
            bar(p, (x, -z, KERB + .98), (x, -z, KERB + 2.75), .012, "iron")
    for v in (1.75, 2.72):
        bar(p, (x0 + .05, -z, KERB + v), (x1 - 1.8, -z, KERB + v), .02, "iron")
    p.box((.05, .92, 2.0), (x1 - 1.72, -(z - .62), KERB + 1.0), "iron_lt", .01, turn=Z(14))
    till(p, x0 + 1.0, z, 180)
    for k in range(4):                                                   # empty trays of rings
        p.box((.34, .24, .05), (x0 + 2.0 + .5 * k, -z + .04 * (k % 2), KERB + 1.0), "zocalo_red", .01, turn=Z(9 * k - 12))
    return p


def bookshop():
    """Old books to the ceiling, a table in the middle, and by the door the board where the
    whole street wrote to one another."""
    p, r = Part(), ROOMS["libreria"]
    x0, z0, x1, z1 = r["room"]
    w = room(p, x0, z0, x1, z1, r["tall"], "canvas", "wood", ("wood_lt", "wood"), "wall_white_dk", holes("libreria"), .25, step=.6)
    rows = (.25, .62, .99, 1.36, 1.73, 2.10, 2.47)
    rack(w["N"], .3, w["N"].long - .3, "books", 61, rows, .86, .30, "wood", "wood_dk")
    rack(w["E"], .3, w["E"].long - 1.0, "books", 62, rows, .8, .30, "wood", "wood_dk")
    west = w["W"]
    a = west.to(z0 + .4)
    rack(west, *sorted((a, west.to(z0 + 3.0))), "books", 63, rows[:6], .8, .30, "wood", "wood_dk")
    # The board with the messages.
    u0, u1 = sorted((west.to(z1 - .4), west.to(z1 - 3.0)))
    west.slab(u0, u1, 1.0, 2.25, "arepa_dk", .04, 0, .01)
    west.slab(u0, u1, 2.28, 2.58, "zocalo_green", .05, 0, .01)
    west.words("MENSAJES", (u0 + u1) / 2, 2.43, .19, "canvas", .056)
    lines = (("ANA ESTAMOS", "EN USME"), ("VISTE A", "TOMAS"), ("MAMA", "TODOS BIEN"), ("LUZ NO SALGAS", "VOY POR TI"), ("LA NIÑA TIENE", "FIEBRE"), ("PAPA AQUI", "ESTUVE"))
    for k, (one, two) in enumerate(lines):
        u, v = u0 + .47 + .82 * (k % 3), 1.68 - .56 * (k // 3) + .03 * (k % 2)
        west.panel(u - .36, u + .36, v, v + .44, ("paper", "yellow_lt", "plate", "canvas")[k % 4], .05)
        size = min(.10, .60 / max(1, len(one) * .78))
        west.words(one, u, v + .30, size, "ink", .056, weight=1.1)
        west.words(two, u, v + .13, min(.10, .60 / max(1, len(two) * .78)), "bus_red" if k in (1, 4) else "ink", .056, weight=1.1)
    # A table with what was on offer, the desk of the owner, a ladder.
    p.box((2.3, 1.1, .05), ((x0 + x1) / 2 - .2, -(z0 + 2.9), KERB + .74), "wood", .01)
    for sx in (-1.05, 1.05):
        for sy in (-.45, .45):
            p.box((.07, .07, .72), ((x0 + x1) / 2 - .2 + sx, -(z0 + 2.9) + sy, KERB + .36), "wood_dk")
    rng = random.Random(6)
    for k in range(11):
        x, y = (x0 + x1) / 2 - 1.15 + .34 * (k % 6) + rng.uniform(-.03, .03), -(z0 + 2.9) + (.26 if k < 6 else -.24)
        if k in (3, 8):
            continue
        for n in range(rng.randrange(1, 5)):
            p.box((.17, .24, .035), (x, y, KERB + .785 + .036 * n), rng.choice(GOODS["books"][0]), 0, turn=Z(rng.uniform(-9, 9)))
    counter(p, x1 - 1.9, z1 - 1.6, x1 - .6, z1 - 1.0, "wood", "wood_lt", .78)
    p.box((.34, .30, .13), (x1 - 1.4, -(z1 - 1.3), KERB + .85), "zocalo_green", .02)          # his typewriter
    p.box((.30, .10, .05), (x1 - 1.4, -(z1 - 1.3) + .08, KERB + .93), "ink", .01)
    p.box((.20, .01, .16), (x1 - 1.4, -(z1 - 1.3) + .10, KERB + 1.02), "plate", 0)
    foot, top = V((x0 + 3.5, -(z0 + 1.15), KERB)), V((x0 + 3.5, -(z0 + .42), KERB + 2.6))
    for s in (-.2, .2):
        bar(p, foot + V((s, 0, 0)), top + V((s, 0, 0)), .02, "wood_lt")
    for k in range(1, 8):
        c = foot.lerp(top, k / 8)
        bar(p, c - V((.2, 0, 0)), c + V((.2, 0, 0)), .014, "wood_lt")
    return p


def bags():
    """Bags, backpacks and suitcases, hung up to the ceiling; the best ones went first."""
    p, r = Part(), ROOMS["bolsos"]
    x0, z0, x1, z1 = r["room"]
    w = room(p, x0, z0, x1, z1, r["tall"], "lila", "knit", ("canvas", "wall_white_dk"), "wall_white_dk", holes("bolsos"), .25, step=.6)
    rack(w["N"], .3, w["N"].long - .3, "packs", 71, (.25, .95, 1.65), .34, .42)
    rack(w["E"], .3, w["E"].long - 1.3, "packs", 72, (.25, .95, 1.65), .30, .42)
    rng, wall = random.Random(5), w["W"]
    for v in (1.25, 1.95):
        for k in range(int((wall.long - 1.2) / .62)):
            u = .8 + .62 * k
            if rng.random() < .4:
                pack(p, wall.at(u, v, .15), wall.u, rng.choice(GOODS["packs"][0]), .44)
            else:
                wall.slab(u - .02, u + .02, v + .44, v + .48, "iron", .12)
    counter(p, x0 + 1.2, z0 + 1.7, x0 + 3.2, z0 + 2.3, "wood_lt", "stone_lt")
    till(p, x0 + 2.8, z0 + 2.0, 0)
    for k, (x, z, t, c) in enumerate(((x1 - 1.0, z1 - 1.0, 24, "wall_blue_dk"), (x1 - 1.5, z1 - 1.5, -40, "maroon"))):
        p.box((.46, .24, .66), (x, -z, KERB + .33), c, .04, turn=Z(t))
        p.box((.20, .04, .16), (x, -z, KERB + .74), "ink", .01, turn=Z(t))
    w["N"].board("PARA VIAJAR", .8, w["N"].long - .8, 2.42, 2.95, "orange", "ink", .06)
    return p


def looted(p, x0, z0, x1, z1, seed, count=26, colors=("plate", "canvas", "aguamarina", "rosado", "card")):
    """Boxes trodden into the floor."""
    rng = random.Random(seed)
    for _ in range(count):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        p.box((rng.uniform(.08, .2), rng.uniform(.06, .14), rng.uniform(.03, .07)), (x, -z, KERB + .03), rng.choice(colors), 0, turn=Z(rng.uniform(0, 180)))


# -- furniture of those rooms ------------------------------------------------------------------
def cafe_table():
    """A little marble table on one foot, with a cup."""
    p = Part()
    p.lathe([(.24, 0), (.22, .03), (.04, .06), (.035, .68), (.12, .71)], 8, color="iron")
    p.lathe([(.36, .71), (.36, .745), (0, .746)], 12, color="stone_lt")
    p.lathe([(.045, .746), (.05, .80), (0, .801)], 7, (.12, .08, 0), "plate")
    return p


def chair(color="wood"):
    """A plain chair of bent wood, its back to +Y."""
    p = Part()
    p.lathe([(.20, .43), (.21, .455), (0, .456)], 9, color="wood_lt")
    for x, y in ((-.15, -.15), (.15, -.15), (-.15, .15), (.15, .15)):
        bar(p, (x * 1.1, y * 1.1, 0), (x, y, .44), .018, color)
    for s in (-1, 1):
        bar(p, (s * .16, .16, .44), (s * .13, .23, .88), .018, color)
    bar(p, (-.13, .23, .88), (.13, .23, .88), .02, color)
    bar(p, (-.13, .205, .70), (.13, .205, .70), .016, color)
    return p


def hanging_lamp(drop=1.0, color="zocalo_green"):
    """A lamp on its cord, from the ceiling: origin at the ceiling."""
    p = Part()
    bar(p, (0, 0, -drop), (0, 0, 0), .008, "ink")
    p.lathe([(.24, -drop - .20), (.05, -drop)], 10, color=color, caps=(False, True))
    p.lathe([(.05, -drop), (.235, -drop - .195)], 10, color="plate", caps=(False, False))
    p.lathe([(0, -drop - .22), (.06, -drop - .16), (.03, -drop - .06)], 7, color="lamp", slot=GLOW, caps=(False, False))
    return p


def mattress(color="wall_blue", seed=1):
    """A place to sleep: a mattress, a blanket and what was under the head."""
    p, rng = Part(), random.Random(seed)
    p.box((.86, 1.85, .15), (0, 0, .075), "canvas", .03)
    p.box((.90, 1.15, .05), (rng.uniform(-.08, .08), -.30, .17), color, .02, turn=Z(rng.uniform(-9, 9)))
    p.box((.52, .32, .11), (0, .70, .20), "plate", .04, turn=Z(rng.uniform(-14, 14)))
    p.box((.34, .22, .24), (.66, .55, .12), ("zocalo_red", "cart_green", "orange")[seed % 3], .04)
    return p


def sheet_line(long=4.0, color="canvas", seed=1):
    """A sheet on a rope, for a little privacy: along X, 1.9 m high."""
    p, n, rng = Part(), 8, random.Random(seed)
    bar(p, (-long / 2, 0, 1.92), (long / 2, 0, 1.92), .01, "canvas")
    for s in (-1, 1):
        bar(p, (s * long / 2, 0, 0), (s * long / 2, 0, 1.95), .03, "wood")
    wave = [.05 * math.sin(k * 1.7 + seed) for k in range(n + 1)]
    for k in range(n):
        a, b = -long / 2 + .25 + (long - .5) * k / n, -long / 2 + .25 + (long - .5) * (k + 1) / n
        foot = .32 + .04 * (k % 3)
        quad = [(a, wave[k], foot), (b, wave[k + 1], foot), (b, wave[k + 1] * .3, 1.92), (a, wave[k] * .3, 1.92)]
        p.face(quad, color)
        p.face([(x, y + .01, z) for x, y, z in quad[::-1]], color)
    return p


# -- queues, orders and notes --------------------------------------------------------------------
def queue_post(down=False):
    """A post of the kind that keeps a queue in order."""
    p = Part()
    p.lathe([(.17, 0), (.17, .03), (.025, .05), (.025, .92), (.045, .93), (.045, 1.0), (0, 1.01)], 9, color="ink", colors=["ink", "ink", "steel", "yellow", "yellow", "yellow"])
    return p


def tape(points, seed=1, colors=("yellow", "ink"), high=.92):
    """Tape from post to post, in the axes of the plan; it sags, and here and there it broke."""
    p, rng = Part(), random.Random(seed)
    for a, b in zip(points, points[1:]):
        a, b = V((a[0], -a[1], 0)), V((b[0], -b[1], 0))
        long, n = (b - a).length, max(3, round((b - a).length / .28))
        torn = rng.random() < .3
        for k in range(n):
            if torn and k >= n * .55:
                break
            s, t = k / n, (k + 1) / n
            sag = lambda q: high - .16 * math.sin(math.pi * q) - (high * .9 * max(0, q - .3) / .26 if torn else 0)
            c, d = a.lerp(b, s), a.lerp(b, t)
            quad = [c + V((0, 0, max(.03, sag(s) - .05))), d + V((0, 0, max(.03, sag(t) - .05))), d + V((0, 0, max(.08, sag(t)))), c + V((0, 0, max(.08, sag(s))))]
            p.face(quad, colors[k % len(colors)])
            p.face(quad[::-1], colors[k % len(colors)])
    return p


def crosses(points, y=KERB, color="yellow_lt"):
    """Where each one in the queue had to stand: crosses of tape on the ground."""
    p = Part()
    for k, (x, z) in enumerate(points):
        a = math.radians(38 + 11 * (k % 3))
        for s in (0, math.pi / 2):
            u, v = V((math.cos(a + s), math.sin(a + s), 0)), V((-math.sin(a + s), math.cos(a + s), 0))
            c = V((x, -z, y + .014 + .002 * (s > 0)))
            p.face([c - u * .24 - v * .03, c + u * .24 - v * .03, c + u * .24 + v * .03, c - u * .24 + v * .03], color)
    return p


def hoarding(long=12.0, seed=1, notes=True, color="cart_green"):
    """A fence of works with green cloth, and on it sheets of people who look for people."""
    p, rng = Part(), random.Random(seed)
    n = round(long / 2)
    front = Front(p, (0, 0), (long, 0))
    for k in range(n + 1):
        front.slab(max(0, long * k / n - .04), min(long, long * k / n + .04), 0, 2.3, "steel_dk", .04, -.04)
        if k % 2 == 0:
            p.box((.5, .5, .16), (long * k / n, 0, .08), "stone", .02)
    for k in range(n):
        a, b = long * k / n + .04, long * (k + 1) / n - .04
        drop = .5 if (k + seed) % 5 == 3 else 0
        for out in (.02, -.02):
            q = [front.at(a, .12, out), front.at(b, .12, out), front.at(b, 2.2 - drop, out), front.at(a, 2.2, out)]
            p.face(q if out > 0 else q[::-1], (color, "hill_d")[(k + seed) % 3 == 1])
        front.slab(a, b, 1.10, 1.16, "steel_dk", .03, -.03)
    if notes:
        words = [("SE BUSCA", "CARMEN"), ("TOMAS ESTAMOS", "EN EL PARQUE"), ("JULIO VUELVE", "A CASA"), ("BUSCO A MI", "ESPOSA"), ("MAMA VOY A", "SUBA"), ("SE BUSCA", "NIÑO DE 6"), ("LLAMAR A", "ROSA"), ("NO TOMEN", "EL BUS"), ("HAY AGUA EN", "LA IGLESIA"), ("ELENA TE", "ESPERE"), ("SE BUSCA", "DON JAIME"), ("LUIS NO HAY", "MEDICINA")]
        rng.shuffle(words)
        for k, (one, two) in enumerate(words[:int(long / .92)]):
            u, v = .6 + k * .92 + rng.uniform(-.1, .1), 1.15 + rng.uniform(-.12, .28)
            front.panel(u - .33, u + .33, v, v + .46, ("paper", "plate", "yellow_lt", "canvas")[k % 4], .045)
            for q, (line, high) in enumerate(((one, .31), (two, .13))):
                front.words(line, u, v + high, min(.095, .56 / (len(line) * .78)), "bus_red" if "BUSC" in line else "ink", .052, weight=1.15)
    return p


def health_post():
    """A white awning where somebody took temperatures: a table, a cooler, a list of prices
    crossed out. Its front is towards -Y."""
    p = Part()
    w = 1.55
    for x in (-w, w):
        for y in (-w, w):
            bar(p, (x, y, 0), (x, y, 2.25), .025, "steel")
    tip = (0, 0, 3.0)
    ring = [(-w - .1, -w - .1, 2.25), (w + .1, -w - .1, 2.25), (w + .1, w + .1, 2.25), (-w - .1, w + .1, 2.25)]
    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        p.face([a, b, tip], "plate")
        p.face([b, a, (0, 0, 2.98)], "canvas")
        low = lambda q: (q[0], q[1], q[2] - .28)
        p.face([low(a), low(b), b, a], "plate")
        p.face([low(b), low(a), a, b], "canvas")
    front = Front(p, (-w - .1, w + .1), (w + .1, w + .1))
    front.words("PUESTO DE SALUD", w + .1, 2.11, .20, "zocalo_green", .012, weight=1.35)
    p.box((1.9, .7, .05), (.1, .1, .74), "plate", .01)
    for x in (-.75, .95):
        bar(p, (x, -.18, 0), (x, .38, .72), .02, "steel_dk")
        bar(p, (x, .38, 0), (x, -.18, .72), .02, "steel_dk")
    p.box((.52, .36, .34), (1.05, .95, .17), "wall_blue", .03)
    p.box((.54, .38, .07), (1.05, .95, .38), "plate", .02)
    rng = random.Random(3)
    for k in range(9):
        p.box((rng.uniform(.10, .2), .12, rng.uniform(.05, .14)), (-.7 + .18 * k, rng.uniform(-.1, .3), .80), rng.choice(("plate", "aguamarina", "rosado", "card")), 0, turn=Z(rng.uniform(-40, 40)))
    board = Front(p, (-1.5, 1.72), (-.45, 1.72))                        # what there was not
    board.slab(0, 1.05, .35, 1.55, "wood", .04, 0, .01)
    board.panel(.05, 1.0, .40, 1.50, "seat_dk", .046)
    for v, words, c in ((1.33, "HOY NO HAY", "canvas"), (1.08, "SEDANTES", "yellow_lt"), (.80, "TURNO 214", "canvas"), (.56, "NO INSISTA", "canvas")):
        board.words(words, .525, v, .125, c, .052, weight=1.2)
    return p


def sign_board(lines, wide=1.4, tall=.9, color="yellow", ink="ink", foot=.55):
    """An order painted on a board with two feet, read from both sides."""
    p = Part()
    for s in (-1, 1):
        bar(p, (s * wide * .4, 0, 0), (s * wide * .4, 0, foot + tall), .025, "steel_dk")
        bar(p, (s * wide * .4, -.32, .02), (s * wide * .4, .32, .02), .025, "steel_dk")
    p.box((wide, .04, tall), (0, 0, foot + tall / 2), color, .01)
    for s in (-1, 1):
        for k, line in enumerate(lines):
            size = min(tall / len(lines) * .60, (wide - .16) / (len(line) * .82))
            kit.text(p, line, size, kit.frame((0, s * .026, foot + tall * (1 - (k + .5) / len(lines))), (-s, 0, 0), (0, 0, 1)), ink, weight=1.4)
    return p


def sandbags(long=4.0, rows=5, seed=1):
    """A low wall of sacks: cover up to the waist."""
    p, rng = Part(), random.Random(seed)
    for r in range(rows):
        n = max(1, int(long / .56) - r // 2)
        for k in range(n):
            x = -n * .28 + .28 + .56 * k + (.14 if r % 2 else -.14)
            for y in ((-.17, .17) if r < 2 else (0,)):
                p.box((.58, .36, .19), (x + rng.uniform(-.03, .03), y + rng.uniform(-.02, .02), .095 + .18 * r), ("cover", "cover_dk", "cream_dk")[(k + r) % 3], .05, turn=Z(rng.uniform(-6, 6)))
    return p


# -- what was sold and played on the Séptima ----------------------------------------------------------
def bunting(wide, seed=1, colors=("yellow", "wall_blue", "bus_red")):
    """Little flags on a string across the street, along X; it hangs from both ends."""
    p, rng = Part(), random.Random(seed)
    n = round(wide / .42)
    spot = lambda t: V((-wide / 2 + wide * t, 0, -.75 * math.sin(math.pi * t)))
    for k in range(0, n, 3):
        bar(p, spot(k / n), spot(min(1, (k + 3) / n)), .008, "canvas")
    for k in range(n):
        if rng.random() < .13:                                           # some have flown away
            continue
        a, b = spot((k + .12) / n), spot((k + .88) / n)
        tip = (a + b) / 2 + V((0, rng.uniform(-.12, .12), -rng.uniform(.30, .38)))
        c = colors[k % len(colors)]
        p.face([tip, b, a], c)
        p.face([a, b, tip], c)
    return p


def newsstand():
    """The kiosk of the newspapers: its shutters up, the last front page still there."""
    p = Part()
    p.box((2.4, 1.5, .12), (0, 0, .06), "stone_dk", .01)
    p.box((2.3, .06, 2.2), (0, .72, 1.2), "green_wood_dk", 0)
    for s in (-1, 1):
        p.box((.06, 1.4, 2.2), (s * 1.12, 0, 1.2), "green_wood_dk", 0)
    p.box((2.7, 1.9, .12), (0, -.05, 2.38), "green_wood", .03)
    p.box((2.2, .06, .80), (0, -.68, .52), "green_wood", 0)
    p.box((2.26, .5, .05), (0, -.80, .94), "wood_lt", .01)
    rng = random.Random(4)
    for k in range(7):
        for n in range(rng.randrange(1, 5)):
            p.box((.26, .36, .014), (-.92 + .30 * k, -.80, .975 + .015 * n), rng.choice(("paper", "plate", "canvas")), 0, turn=Z(rng.uniform(-6, 6)))
    back = Front(p, (-1.08, -.68), (1.08, -.68))
    for r in range(3):
        for k in range(6):
            if rng.random() < .7:
                back.panel(.08 + .35 * k, .36 + .35 * k, 1.05 + .40 * r, 1.39 + .40 * r, rng.choice(("orange", "wall_blue", "flower_pink", "yellow", "cart_green", "lila", "zocalo_red", "plate")), .012)
    top = Front(p, (-1.35, 1.0), (1.35, 1.0))
    top.board("PRENSA", .2, 2.5, 2.46, 2.92, "yellow", "ink", .06)
    page = Front(p, (-1.15, .80), (0, .80))                              # the headline of the last day
    page.panel(.03, 1.02, .18, .82, "paper", .02)
    page.words("OTRA OLA", .52, .68, .13, "ink", .026, weight=1.5)
    page.words("HAY CALMA", .52, .50, .10, "ink", .026, weight=1.2)
    for k in range(3):
        page.panel(.10, .94 - .2 * (k % 2), .22 + .07 * k, .25 + .07 * k, "stone", .026)
    return p


def coffee_trolley():
    """Thermos flasks on a shopping trolley: a tinto on every corner."""
    p = Part()
    p.box((.55, .85, .04), (0, 0, .30), "steel_dk", 0)
    p.box((.60, .90, .05), (0, 0, .92), "bus_red", .01)
    for x in (-.26, .26):
        for y in (-.4, .4):
            bar(p, (x, y, .08), (x, y, .92), .018, "steel")
            p.lathe([(.07, -.02), (.07, .02)], 8, (x, y, .07), "ink", axis="X")
    for k, c in enumerate(("bus_red", "wall_blue", "zocalo_green", "bus_red", "yellow", "steel")):
        p.lathe([(.085, 0), (.085, .30), (.05, .34), (.05, .40), (0, .41)], 8, (-.16 + .32 * (k % 2), -.28 + .28 * (k // 2), .945), c)
    p.lathe([(.05, 0), (.05, .28)], 7, (0, .02, .945), "plate")
    kit.text(p, "TINTO", .16, kit.frame((0, -.455, .72), (1, 0, 0), (0, 0, 1)), "yellow_lt", weight=1.4)
    p.box((.52, .02, .26), (0, -.44, .72), "zocalo_red", 0)
    return p


def snacks(seed=1):
    """A little table of sweets and phone calls under a big umbrella."""
    p, rng = Part(), random.Random(seed)
    bogota.umbrella(p, .1, .25, 1.35, 2.35, (("bus_red", "canvas"), ("wall_blue", "yellow"), ("cart_green", "plate"), ("yellow", "orange"))[seed % 4], seed)
    p.box((1.30, .62, .06), (0, 0, .86), "wood_lt", .01)
    p.box((1.26, .58, .50), (0, 0, .58), ("yellow", "plate", "aguamarina", "orange")[seed % 4], .02)
    for x in (-.58, .58):
        for y in (-.24, .24):
            bar(p, (x, y, 0), (x, y, .86), .025, "iron")
    kit.text(p, ("MINUTOS", "TINTO", "DULCES", "JUGOS")[seed % 4], .20, kit.frame((0, -.305, .60), (1, 0, 0), (0, 0, 1)), "ink", weight=1.3)
    for k in range(9):
        h = rng.uniform(.10, .26)
        p.box((.12, .12, h), (-.52 + k * .13, rng.uniform(-.14, .16), .89 + h / 2), rng.choice(("bus_red", "yellow", "wall_blue", "cart_green", "orange", "plate")), .01)
    p.lathe([(.17, 0), (.15, .42)], 8, at=(.95, .35, 0), color=("bus_red", "wall_blue")[seed % 2])
    return p


def chess_table(seed=1):
    """The chess players of the Séptima: a board on a small table, two stools, a game that
    stopped halfway."""
    p, rng = Part(), random.Random(seed)
    p.box((.62, .62, .04), (0, 0, .70), "wood", .01)
    for x in (-.24, .24):
        for y in (-.24, .24):
            bar(p, (x, y, 0), (x * .9, y * .9, .69), .018, "wood_dk")
    c = .058
    p.box((c * 8 + .04, c * 8 + .04, .014), (0, 0, .727), "wood_dk", 0)
    for i in range(8):
        for j in range(8):
            x, y = (i - 3.5) * c, (j - 3.5) * c
            p.face([(x - c / 2, y - c / 2, .736), (x + c / 2, y - c / 2, .736), (x + c / 2, y + c / 2, .736), (x - c / 2, y + c / 2, .736)], ("canvas", "seat_dk")[(i + j) % 2])
            if (j in (0, 1, 6, 7) and rng.random() < .55) or rng.random() < .06:
                p.lathe([(.016, .736), (.009, .765), (.013, .785 + .02 * rng.random()), (0, .80)], 5, (x, y, 0), "plate" if j < 4 else "maroon", caps=(False, False))
    for s in (-1, 1):
        p.box((.32, .32, .04), (0, s * .62, .42), ("bus_red", "wall_blue")[s > 0], .01, turn=Z(rng.uniform(-14, 14)))
        for x in (-.12, .12):
            for y in (-.12, .12):
                bar(p, (x * 1.2, s * .62 + y * 1.2, 0), (x, s * .62 + y, .42), .014, "steel_dk")
    return p


def cuyes():
    """The game of the guinea pigs: small numbered houses in a bow, coins on some of them.
    Whoever kept the animals took them along."""
    p = Part()
    tones = ("yellow", "bus_red", "wall_blue", "cart_green", "orange", "lila", "aguamarina", "flower_pink", "plate", "zocalo_green")
    for k in range(10):
        a = math.radians(20 + 140 * k / 9)
        x, y, turn = 2.0 * math.cos(a), 2.0 * math.sin(a), Matrix.Rotation(a - math.pi / 2, 3, "Z")
        p.box((.30, .26, .20), (x, y, .10), tones[k], .02, turn=turn)
        p.face([V((x, y, .10)) + turn @ V(q) for q in ((-.06, -.134, -.10), (.06, -.134, -.10), (.06, -.134, .03), (-.06, -.134, .03))], "ink")
        kit.text(p, str(k + 1), .13, kit.frame((x, y, .203), turn @ V((1, 0, 0)), turn @ V((0, 1, 0))), "ink" if k in (0, 8) else "plate", weight=1.5)
        if k in (1, 4, 6):
            p.lathe([(.03, 0), (.03, .008), (0, .009)], 7, V((x, y, .203)) + turn @ V((.10, .08, 0)), "gold")
    p.box((.46, .34, .30), (-.2, -.5, .15), "wood_lt", .01, turn=Z(12))                       # their box, open
    p.box((.38, .26, .02), (-.2, -.5, .302), "ink", 0, turn=Z(12))
    p.box((.22, .22, .32), (.7, -.7, .16), "bus_red", .02)
    return p


def balloons(seed=1):
    """A seller's bunch of balloons, still tied to his stool; the lowest have gone soft."""
    p, rng = Part(), random.Random(seed)
    p.box((.36, .36, .40), (0, 0, .20), "wall_blue", .02)
    knot, tones = V((0, 0, .95)), ("bus_red", "wall_blue", "yellow", "flower_pink", "cart_green", "orange", "lila")
    bar(p, (0, 0, .4), knot, .012, "canvas")
    for k in range(17):
        low = k % 5 == 4
        a, r = 2.4 * k, (.62 if low else .16 + .13 * math.sqrt(k))
        c = V((r * math.cos(a), r * math.sin(a), rng.uniform(.25, .7) if low else 2.35 + .034 * k * (1 if k % 2 else -.6)))
        s = .11 if low else rng.uniform(.17, .21)
        p.lathe([(0, -s * 1.25), (s * .62, -s * .75), (s, .1 * s), (s * .7, s * .8), (0, s * 1.05)], 7, c, tones[k % 7], caps=(False, False))
        bar(p, knot, c - V((0, 0, s * 1.2)), .005, "canvas")
    return p


def tyres(seed=1):
    """A barricade of old tyres, high as a waist."""
    p, rng = Part(), random.Random(seed)

    def one(at, turn=None):
        p.lathe([(.18, .02), (.30, 0), (.34, .05), (.34, .15), (.30, .20), (.18, .18), (.18, .02)], 11, at, "ink", colors=["seat_dk", "ink", "ink", "ink", "seat_dk", "iron"], caps=(False, False), turn=turn)
    for k in range(4):
        x = -1.05 + .70 * k
        for n in range((4, 5, 3, 4)[(k + seed) % 4]):
            one((x + rng.uniform(-.05, .05), rng.uniform(-.06, .06), .20 * n))
    one((1.55, .30, .02))
    one((-.35, -.62, .10), Matrix.Rotation(.5, 3, "X"))
    return p


def tent(color="wall_blue", seed=1):
    """A sheet of plastic over a rope, where people waited for the buses out of the city."""
    p, rng = Part(), random.Random(seed)
    long, wide, high = 2.3, 1.25, 1.45
    for s in (-1, 1):
        bar(p, (s * long / 2, 0, 0), (s * long / 2, 0, high + .05), .025, "wood")
        bar(p, (s * long / 2, 0, high), (s * (long / 2 + .7), 0, .02), .008, "canvas")
        for k in range(4):
            a, b = -long / 2 + long * k / 4, -long / 2 + long * (k + 1) / 4
            sag = .04 * (k % 2)
            quad = [V((a, s * wide * (1 + sag), .06)), V((b, s * wide * (1.04 - sag), .06)), V((b, 0, high - .03 * (k % 2))), V((a, 0, high - .03 * ((k + 1) % 2)))]
            p.face(quad if s < 0 else quad[::-1], color)
            p.face([q - V((0, 0, .012)) for q in (quad[::-1] if s < 0 else quad)], color)
    p.box((1.7, .74, .10), (0, .12, .05), "canvas", .03)
    p.box((1.1, .78, .05), (rng.uniform(-.2, .2), .12, .12), ("zocalo_red", "olive", "wall_ochre")[seed % 3], .02, turn=Z(rng.uniform(-8, 8)))
    p.lathe([(.12, 0), (.13, .16), (0, .161)], 8, (long / 2 + .25, -.75, 0), "steel")          # a pot, black from the fire
    p.lathe([(.22, 0), (.12, .03), (0, .035)], 7, (long / 2 + .30, -1.2, 0), "ink")
    return p


def news_bundles(seed=1):
    """Bundles of a newspaper that nobody came to carry around."""
    p, rng = Part(), random.Random(seed)
    for k, (x, y, z) in enumerate(((0, 0, 0), (.50, .05, 0), (-.48, .10, 0), (.22, .02, .24), (-.25, .08, .24), (.05, .55, 0), (1.05, -.35, 0))):
        turn = Z(rng.uniform(-12, 12))
        p.box((.44, .34, .22), (x, y, z + .12), "paper" if k % 2 else "plate", .01, turn=turn)
        p.box((.46, .03, .226), (x, y, z + .12), "wood", 0, turn=turn)
        c = V((x, y, z + .234))
        p.face([c + turn @ V(q) for q in ((-.17, .05, 0), (.17, .05, 0), (.17, .12, 0), (-.17, .12, 0))], "ink")
    return p


def statue():
    """The bronze of the little park: a man of two hundred years ago with his cape, on a tall
    base of stone with steps. He has no name here."""
    p = Part()
    for k, (w, h) in enumerate(((4.6, .16), (3.7, .16), (2.8, .16))):
        p.box((w, w, h), (0, 0, h * (k + .5)), ("stone", "stone_lt", "stone")[k], .02)
    p.box((1.9, 1.9, .35), (0, 0, .65), "cover_dk", .04)
    p.box((1.45, 1.45, 1.9), (0, 0, 1.75), "cover", .05, taper=(.9, .9))
    p.box((1.6, 1.6, .20), (0, 0, 2.78), "cover_dk", .05)
    front = Front(p, (-.6, .745), (.6, .745))
    front.panel(.15, 1.05, 1.35, 2.05, "olive", .03)
    b, d, z = "arepa_dk", "wood", 2.88
    p.box((.62, .50, .10), (0, 0, z + .05), d)
    for s in (-1, 1):                                                    # boots, legs
        p.box((.19, .34, .16), (s * .14, -.05 - .06 * s, z + .18), d, .03)
        p.box((.18, .22, .84), (s * .13, -.05 * s, z + .62), b, .04, taper=(1.15, 1.15))
    p.box((.50, .30, .30), (0, 0, z + 1.12), b, .05)
    p.box((.52, .32, .56), (0, 0, z + 1.50), b, .06, taper=(1.14, 1.0))
    p.box((.70, .12, 1.45), (.03, .22, z + 1.02), d, .04, taper=(.78, .8))                     # the cape
    p.lathe([(.09, 0), (.08, .10)], 7, (0, 0, z + 1.78), b)
    p.lathe([(.06, 0), (.12, .06), (.135, .18), (.10, .30), (0, .34)], 8, (0, -.01, z + 1.86), b)
    p.box((.05, .06, .06), (0, -.14, z + 2.02), b, .01)
    bar(p, (-.32, 0, z + 1.70), (-.42, -.10, z + 1.34), .07, b)
    bar(p, (-.42, -.10, z + 1.34), (-.24, -.30, z + 1.24), .06, b)
    bar(p, (.33, 0, z + 1.70), (.44, .02, z + 1.32), .07, b)
    bar(p, (.44, .02, z + 1.32), (.42, -.12, z + 1.04), .06, b)
    p.lathe([(.035, 0), (.035, .34)], 7, (-.24, -.30, z + 1.10), "gold")                       # a roll of paper
    for x, y in ((.05, 0), (-.55, .5)):                                  # pigeons
        c = (x, y, z + (2.20 if x > 0 else 0))
        p.lathe([(0, 0), (.06, .04), (.05, .10), (.03, .15), (0, .18)], 6, c, "steel", caps=(False, False))
    return p


def shoeshine():
    """The high chair of a shoeshiner under its little roof, and his box."""
    p = Part()
    p.box((.9, 1.1, .32), (0, .1, .16), "wood", .02)
    p.box((.62, .52, .10), (0, .30, .70), "zocalo_red", .03)
    p.box((.62, .10, .70), (0, .58, 1.05), "zocalo_red", .03)
    for s in (-1, 1):
        p.box((.06, .52, .24), (s * .34, .30, .86), "wood", .01)
        bar(p, (s * .30, .1, .32), (s * .30, .1, .68), .03, "iron")
        bar(p, (s * .42, .66, .3), (s * .42, .66, 2.15), .02, "iron")
    p.box((1.1, 1.3, .05), (0, .15, 2.18), "wall_blue", .01, turn=Matrix.Rotation(-.10, 3, "X"))
    p.box((.36, .24, .24), (.08, -.62, .12), "wood_lt", .01)
    p.box((.12, .26, .05), (.08, -.62, .27), "wood_dk", .01)
    return p


def busker():
    """A singer's loudspeaker, his microphone on the ground and a hat with a few coins."""
    p = Part()
    p.box((.42, .36, .72), (0, 0, .36), "ink", .03)
    for z, r in ((.22, .13), (.52, .09)):
        p.lathe([(r, 0), (r * .8, .02), (0, .01)], 9, (0, -.185, z), "iron_lt", axis="Y", turn=Matrix.Rotation(math.pi, 3, "Z"))
    bar(p, (.55, -.7, .03), (1.25, -.35, .03), .014, "steel_dk")
    p.lathe([(.02, 0), (.035, .04), (.03, .10), (0, .11)], 7, (1.28, -.33, .03), "ink")
    p.lathe([(.26, 0), (.25, .02), (.14, .02), (.13, .13), (0, .14)], 10, (-.35, -.95, 0), "wood", caps=(True, False))
    for k in range(6):
        p.lathe([(.016, 0), (.016, .004)], 6, (-.05 + .07 * (k % 3), -1.05 + .09 * (k // 3), .004), "gold")
    return p


def luggage(seed=1, count=3):
    """Suitcases and bundles that somebody had to leave."""
    p, rng = Part(), random.Random(seed)
    for k in range(count):
        a = math.tau * k / count + rng.uniform(0, .6)
        x, y = .42 * math.cos(a), .42 * math.sin(a)
        lying = k == count - 1
        size = (.62, .44, .22) if lying else (.46, .22, .62)
        p.box(size, (x, y, size[2] / 2), rng.choice(("maroon", "wall_blue_dk", "wood", "olive", "zocalo_red", "knit")), .04, turn=Z(rng.uniform(0, 180)))
        if not lying:
            p.box((.16, .04, .10), (x, y, size[2] + .04), "ink", .01)
    p.box((.40, .34, .30), (-.1, .05, .15), "canvas", .10, turn=Z(30))
    return p


def pram():
    """A pushchair on its side."""
    p = Part()
    p.box((.40, .62, .20), (0, 0, .52), "wall_blue", .06)
    p.box((.38, .10, .42), (0, .30, .78), "wall_blue_dk", .04, turn=Matrix.Rotation(.3, 3, "X"))
    for s in (-1, 1):
        bar(p, (s * .20, -.34, .10), (s * .20, .50, .98), .014, "steel")
        bar(p, (s * .20, .34, .10), (s * .20, -.28, .60), .014, "steel")
        for y in (-.36, .36):
            p.lathe([(.09, -.015), (.09, .015)], 9, (s * .22, y, .09), "ink", axis="X")
    bar(p, (-.20, .50, .98), (.20, .50, .98), .018, "ink")
    return p


def shrine(seed=1):
    """Flowers and candles on the pavement, for somebody."""
    p, rng = Part(), random.Random(seed)
    for k in range(7):
        x, y = rng.uniform(-.55, .55), rng.uniform(-.28, .22)
        p.lathe([(.04, 0), (.04, rng.uniform(.10, .22))], 7, (x, y, 0), rng.choice(("plate", "bus_red", "canvas", "yellow_lt")))
    for k in range(9):
        x, y = rng.uniform(-.7, .7), rng.uniform(-.1, .40)
        calle.tuft(p, (x, y, 0), .22, rng, 3)
        p.lathe([(0, 0), (.055, .04), (.03, .08), (0, .07)], 6, (x, y, .16), rng.choice(("flower_red", "flower_pink", "yellow", "plate")))
    p.box((.36, .03, .46), (0, .42, .23), "wood", .01, turn=Matrix.Rotation(-.18, 3, "X"))
    kit.text(p, "TE QUEREMOS", .055, kit.frame((0, .40, .25), (1, 0, 0), (0, .18, 1)), "plate", weight=1.2)
    return p


def bus_glass(seed=1):
    """Glass of a windscreen on the ground: a handful of green crumbs."""
    p, rng = Part(), random.Random(seed)
    for _ in range(26):
        x, y, a, s = rng.gauss(0, .55), rng.gauss(0, .35), rng.uniform(0, 3), rng.uniform(.03, .08)
        p.face([(x + s * math.cos(a + t), y + s * math.sin(a + t), .012) for t in (0, 2.1, 4.2)], rng.choice(("glass_lt", "aguamarina", "bus_grey")))
    return p


# -- San Francisco, and the camp before the palace ----------------------------------------------------
def painting(wall, u, v, wide, tall, seed=1):
    """An old dark canvas in its gilded frame: a robe, a light and a hill, nobody in particular."""
    rng = random.Random(seed)
    sky, robe, second = rng.choice((("seat_dk", "zocalo_red", "wall_blue_dk"), ("wood_dk", "wall_blue_dk", "wall_ochre"), ("ink", "wool", "zocalo_red"), ("wood_dk", "green_wood_dk", "canvas")))
    a, b, c, d = u - wide / 2, u + wide / 2, v, v + tall
    for k, (p, q, r, s) in enumerate(((a, b, c, c + .13), (a, b, d - .13, d), (a, a + .13, c, d), (b - .13, b, c, d))):
        wall.slab(p, q, r, s, "wall_ochre" if k < 2 else "wall_ochre_dk", .10, 0, .02)
    wall.panel(a + .12, b - .12, c + .12, d - .12, sky, .03)

    def shape(points, color, out):
        wall.part.face([wall.at(a + .12 + (wide - .24) * x, c + .12 + (tall - .24) * y, out) for x, y in points], color)
    shape(((0, 0), (1, 0), (1, .22), (.62, .30), (.25, .18), (0, .26)), "wood", .036)
    lean = rng.uniform(-.08, .08)
    shape(((.30, .04), (.70, .04), (.62 + lean, .52), (.54 + lean, .66), (.44 + lean, .66), (.36 + lean, .52)), robe, .042)
    shape(((.50, .04), (.70, .04), (.62 + lean, .52), (.54 + lean, .60)), second, .046)
    shape([(.49 + lean + .13 * math.cos(math.tau * k / 9), .75 + .13 * wide / tall * math.sin(math.tau * k / 9)) for k in range(9)], "wall_ochre", .040)
    shape([(.49 + lean + .062 * math.cos(math.tau * k / 7), .74 + .075 * wide / tall * math.sin(math.tau * k / 7)) for k in range(7)], "wool", .050)
    if seed % 2:
        shape(((.80, .60), (.95, .72), (.86, .90), (.74, .78)), "canvas", .040)


def side_altar(p, wall, u, seed=1, wide=2.9, tall=4.9):
    """A small altar against a wall of the nave: a table, two turned columns, a saint in a
    niche and a rounded head."""
    gold, dark = "wall_ochre", "wall_ochre_dk"
    ground, robe = (("zocalo_red", "wall_white"), ("wall_blue_dk", "wool"), ("green_wood_dk", "canvas"), ("blood", "wall_blue"))[seed % 4]
    a, b = u - wide / 2, u + wide / 2
    wall.slab(a, b, 0, tall - 1.0, "wood", .10)
    wall.slab(a - .08, b + .08, 0, .22, "stone", .82, 0, .02)
    wall.slab(a + .16, b - .16, .22, 1.04, "wood_dk", .60, 0, .02)
    wall.slab(a + .34, b - .34, .36, .90, ground, .612)
    wall.slab(a, b, 1.04, 1.12, "stone_lt", .72, 0, .015)
    wall.slab(a + .06, b - .06, 1.12, 1.40, dark, .30, 0, .02)
    wall.slab(u - .62, u + .62, 1.40, 3.30, ground, .13)
    for s in (-1, 1):                                                    # columns, and beside them a narrow field
        c = u + s * (wide / 2 - .42)
        p.lathe([(.12, 0), (.15, .10), (.085, .26), (.12, .72), (.075, 1.15), (.12, 1.55), (.08, 1.80), (.16, 2.0)], 6, wall.at(c, 1.40, .24), gold, colors=[dark, gold, dark, gold, dark, gold, dark])
        wall.slab(*sorted((u + s * .70, u + s * .86)), 1.40, 3.30, gold, .17, 0, .02)
    wall.slab(a, b, 3.40, 3.62, gold, .40, 0, .03)
    wall.slab(a + .1, b - .1, 3.62, 3.74, dark, .30, 0, .02)
    arch = [(u + (wide / 2 - .25) * math.cos(math.pi * k / 8), 3.74 + (tall - 3.84) * math.sin(math.pi * k / 8)) for k in range(9)]
    p.face([wall.at(x, y, .16) for x, y in arch], dark)
    p.face([wall.at(u + (x - u) * .74, 3.74 + (y - 3.74) * .74, .17) for x, y in arch], ground)
    for (x0, y0), (x1, y1) in zip(arch, arch[1:]):
        p.face([wall.at(x0, y0, .16), wall.at(x0, y0, 0), wall.at(x1, y1, 0), wall.at(x1, y1, .16)], gold)
    for k in range(5):
        t = math.pi * (k + .5) / 5
        bar(p, wall.at(u, 3.78, .20), wall.at(u + .62 * math.cos(t), 3.78 + .62 * math.sin(t), .20), .03, "yellow_lt")
    saint(p, wall.at(u, 1.42, .24), robe, wall.n, 1.62)
    rng = random.Random(seed)                                            # what people brought: flowers in tins, wax that ran down
    for k in range(5):
        c = wall.at(a + .35 + (wide - .7) * k / 4, 1.12, .52)
        if k % 2:
            p.lathe([(.05, 0), (.055, .12), (0, .121)], 6, c, "steel")
            for q in range(3):
                bar(p, c + V((0, 0, .1)), c + V((rng.uniform(-.09, .09), rng.uniform(-.09, .09), rng.uniform(.26, .36))), .012, "hill_d")
                p.box((.07, .07, .06), c + V((rng.uniform(-.1, .1), rng.uniform(-.1, .1), rng.uniform(.28, .37))), rng.choice(("flower_red", "yellow", "flower_pink")), .01)
        else:
            p.box((.05, .05, rng.uniform(.08, .20)), c + V((0, 0, .07)), "canvas", 0)


def sheets_on_wall(wall, u0, u1, v, seed=1):
    """A line of children's drawings and notes, as people put up where they stay long."""
    rng = random.Random(seed)
    bar(wall.part, wall.at(u0, v + .30, .03), wall.at(u1, v + .30, .03), .006, "canvas")
    for k in range(round((u1 - u0) / .46)):
        u, w = u0 + .24 + .46 * k, rng.uniform(.14, .18)
        low = v + rng.uniform(-.03, .03)
        wall.panel(u - w, u + w, low, v + .30, ("paper", "plate", "canvas", "yellow_lt")[k % 4], .035)
        for q in range(3):
            x, y, r = u + rng.uniform(-.08, .08), low + rng.uniform(.07, .2), rng.uniform(.03, .05)
            wall.panel(x - r, x + r, y - r, y + r, rng.choice(("flower_red", "wall_blue", "cart_green", "orange")), .040 + .002 * q)


def soup_table():
    """A long table with the pot of the day, plates in a pile and water in drums. Along X."""
    p, rng = Part(), random.Random(12)
    p.box((2.4, .72, .05), (0, 0, .74), "wood_lt", .01)
    for x in (-1.05, 1.05):
        bar(p, (x, -.28, 0), (x, .28, .72), .025, "wood")
        bar(p, (x, .28, 0), (x, -.28, .72), .025, "wood")
    p.lathe([(.26, 0), (.28, .05), (.28, .40), (.24, .42), (.24, .36), (0, .361)], 10, (-.55, 0, .765), "steel", colors=["steel_dk", "steel", "steel", "steel_dk", "wall_ochre_dk"])
    bar(p, (-.62, .05, 1.08), (-.30, -.12, 1.42), .014, "steel_dk")
    for k in range(7):
        p.lathe([(.07, 0), (.12, .025), (0, .026)], 8, (.12, .06, .765 + .028 * k), "plate" if k % 3 else "wall_blue")
    for k in range(6):
        p.lathe([(.035, 0), (.04, .08), (0, .081)], 6, (.45 + .1 * (k % 3), -.16 + .12 * (k // 3), .765), rng.choice(("zocalo_red", "plate", "yellow", "cart_green")))
    p.box((.38, .28, .16), (.86, .12, .85), "card", .01, turn=Z(12))
    for x in (.15, .62):
        p.lathe([(.17, 0), (.18, .08), (.18, .42), (.07, .50), (.07, .56)], 8, (x, .12, 0), "wall_blue", colors=["wall_blue_dk", "wall_blue", "wall_blue", "plate"])
    return p


def camp_kitchen():
    """Where the camp cooked: bricks with an iron over them, a black pot, wood torn from
    stalls, a table made of crates."""
    p, rng = Part(), random.Random(21)
    for x, y, t in ((-.42, -.22, 4), (-.42, .22, -6), (.42, -.22, 3), (.42, .22, 8)):
        for k in range(2):
            p.box((.24, .12, .11), (x, y, .055 + .11 * k), "brick_old" if k else "wool", .01, turn=Z(t + 9 * k))
    for k in range(5):
        bar(p, (-.5, -.24 + .12 * k, .235), (.5, -.24 + .12 * k, .235), .010, "ink")
    p.lathe([(.20, 0), (.24, .06), (.24, .26), (.21, .28), (.20, .22), (0, .221)], 9, (-.12, .02, .245), "ink", colors=["ink", "ink", "iron", "ink", "wall_ochre_dk"])
    p.lathe([(.10, 0), (.12, .05), (.12, .14), (0, .141)], 8, (.32, -.06, .245), "steel")
    for k in range(9):                                                   # ash and burnt sticks
        a = rng.uniform(0, math.tau)
        bar(p, (.05 * math.cos(a), .05 * math.sin(a), .03), (.45 * math.cos(a), .38 * math.sin(a), .03 + .02 * (k % 3)), .022, ("ink", "wood_dk", "trunk")[k % 3])
    p.box((.62, .50, .02), (0, 0, .011), "seat_dk", 0)
    for k in range(3):                                                   # the crates: a table with what was left on it
        p.box((.52, .38, .34), (1.35 + .54 * k, .1, .17), ("wood_lt", "bus_red", "wood_lt")[k], .02)
    p.box((1.7, .56, .03), (1.88, .1, .36), "plank", .01, turn=Z(2))
    for k, c in enumerate(("plate", "zocalo_red", "plate", "steel")):
        p.lathe([(.06, 0), (.11, .03), (0, .031)], 8, (1.3 + .34 * k, .1 + .09 * (k % 2), .375), c)
    p.lathe([(.06, 0), (.06, .18), (0, .181)], 7, (2.52, .2, .375), "yellow")
    for k in range(7):                                                   # planks for the fire
        p.box((.9, .11, .03), (-1.35 + .03 * k, .06 * (k % 3), .02 + .032 * k), ("plank", "plank_dk", "plank_lt")[k % 3], 0, turn=Z(80 + 7 * k))
    p.lathe([(.16, 0), (.19, .30), (.17, .30), (.15, .03), (0, .031)], 9, (.75, -.75, 0), "wall_blue")
    return p


CLOTHES = ("wall_blue", "zocalo_red", "canvas", "yellow", "cart_green", "plate", "flower_pink", "wall_blue_dk")


def clothes_line(long=5.0, seed=1):
    """A rope between two poles, with what they washed: shirts, trousers, something small."""
    p, rng = Part(), random.Random(seed)
    for s in (-1, 1):
        bar(p, (s * long / 2, 0, 0), (s * long / 2, 0, 1.95), .028, "wood")
        p.box((.30, .30, .12), (s * long / 2, 0, .06), "stone", .02)
    sag = lambda x: 1.88 - .16 * (1 - (2 * x / long) ** 2)
    spots = [-long / 2 + long * k / 8 for k in range(9)]
    for a, b in zip(spots, spots[1:]):
        bar(p, (a, 0, sag(a)), (b, 0, sag(b)), .008, "canvas")
    x, k = -long / 2 + .45, seed
    while x < long / 2 - .5:
        c, kind = CLOTHES[k % len(CLOTHES)], k % 4
        y = sag(x)
        if kind == 0:                                                    # a shirt by its hem
            shape = [(-.24, 0), (.24, 0), (.24, -.46), (.42, -.52), (.38, -.66), (.20, -.62), (-.20, -.62), (-.38, -.66), (-.42, -.52), (-.24, -.46)]
        elif kind == 1:                                                  # trousers
            shape = [(-.20, 0), (.20, 0), (.24, -.82), (.05, -.82), (0, -.24), (-.05, -.82), (-.24, -.82)]
        elif kind == 2:                                                  # something of a child
            shape = [(-.14, 0), (.14, 0), (.24, -.12), (.18, -.20), (.14, -.16), (.18, -.44), (-.18, -.44), (-.14, -.16), (-.18, -.20), (-.24, -.12)]
        else:                                                            # a towel
            shape = [(-.30, 0), (.30, 0), (.29, -.72), (-.31, -.70)]
        turn = rng.uniform(-.05, .05)
        quad = [V((x + a, turn * b, y + b)) for a, b in shape]
        p.face(quad, c)
        p.face([q + V((0, .012, 0)) for q in quad[::-1]], c)
        for s in (-1, 1):
            p.box((.02, .03, .07), (x + s * .13, 0, y + .01), "yellow_lt", 0)
        x += (.92, .68, .60, .78)[kind]
        k += 1
    return p


def name_list():
    """A door stood on end, with the names of those who wait for a seat; some have left."""
    p = Part()
    p.box((1.1, .05, 2.0), (0, 0, 1.05), "green_wood", .01)
    for s in (-1, 1):
        bar(p, (s * .42, .03, 1.5), (s * .42, .62, .02), .025, "wood")
    w = Front(p, (-.55, .026), (.55, .026))
    w.panel(.08, 1.02, .30, 1.92, "paper", .006)
    w.words("LISTA DEL BUS", .55, 1.80, .085, "bus_red", .012, weight=1.3)
    names = ("ANA Y 2", "JORGE", "LOS RUIZ 5", "MARTA", "DON LUIS", "NELLY Y 1", "PABLO", "SOFIA Y 3")
    for k, name in enumerate(names):
        v = 1.62 - .155 * k
        w.words(name, .52, v, .075, "wall_blue_dk", .012, weight=1.15)
        if k in (0, 1, 3, 4):
            w.panel(.20, .86, v - .010, v + .010, "bus_red", .016)
    return p


def nave_walls():
    """What hangs and stands along the walls of San Francisco: small altars, dark canvases,
    pilasters under a cornice, high windows, and the drawings of the children who sleep there."""
    p = Part()
    x0, z0, x1, z1 = NAVE
    west, east = Front(p, (x0, z1), (x0, z0), KERB), Front(p, (x1, z0), (x1, z1), KERB)
    for wall, spots in ((west, (-35.0, -39.2, -44.6, -51.4, -57.4, -62.7, -68.6)), (east, (-35.0, -40.8, -46.6, -52.9, -59.3, -65.6))):
        for z in spots:
            u, low = wall.to(z), 3.2 if wall is east and z < -46 else 0
            wall.case(u - .24, u + .24, low, 5.5, 0, .10, "stone")
            wall.case(u - .32, u + .32, 5.28, 5.5, 0, .16, "stone_lt")
        wall.slab(0, wall.long, 5.5, 5.68, "stone", .16)
        wall.slab(0, wall.long, 5.68, 5.88, "wall_ochre_dk", .26, 0, .03)
        for z in (-37.8, -44.4, -51.0, -57.6, -64.2):                    # small windows close to the beams
            u = wall.to(z)
            wall.slab(u - .72, u + .72, 6.5, 8.3, "stone", .08, 0, .02)
            wall.panel(u - .56, u + .56, 6.66, 8.14, "glass_lt", .085)
            for a in (-.19, .19):
                wall.panel(u + a - .02, u + a + .02, 6.66, 8.14, "iron", .092)
            wall.panel(u - .56, u + .56, 7.36, 7.42, "iron", .092)
    for k, z in enumerate((-42.0, -48.0, -60.0, -65.7)):
        side_altar(p, west, west.to(z), k)
    side_altar(p, east, east.to(-43.7), 5)
    for wall, z, v, wide, tall, seed in ((west, -37.1, 2.3, 1.7, 2.4, 1), (west, -54.4, 2.6, 3.0, 2.3, 2), (east, -37.9, 2.3, 2.6, 2.5, 3), (east, -49.7, 4.05, 1.0, 1.15, 5), (east, -56.1, 4.05, 1.0, 1.15, 6), (east, -62.5, 4.05, 1.0, 1.15, 7)):
        painting(wall, wall.to(z), v, wide, tall, seed)
    sheets_on_wall(west, *sorted((west.to(-51.9), west.to(-56.9))), 1.72, 3)
    a0, b0, a1, b1 = AISLE
    side, end = Front(p, (a1, b0), (a1, b1), KERB), Front(p, (a0, b0), (a1, b0), KERB)
    side_altar(p, side, side.to(-61.0), 6, 2.4, 4.2)
    painting(side, side.to(-56.6), 2.0, 1.5, 2.1, 8)
    painting(side, side.to(-49.0), 2.0, 1.7, 2.3, 9)
    painting(end, end.long / 2, 2.0, 2.4, 1.9, 4)
    return p
