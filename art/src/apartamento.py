"""The father's flat, number 502 on the fifth floor of a brick tower, day 23.

One level at z = 0, metres, Z up. The street lies towards -Y and the tower's hallway
towards +Y. The distribution is the usual one of a Bogotá flat: kitchen with a bar beside
the entrance, living and dining room along the street windows behind a free-standing wall,
study nook, laundry, bathroom, one bedroom, which is Lucía's, and an open spare space
where her father sleeps, facing her door. Rooms are separate objects, so that the game can
cull them; every wall face belongs to the room that sees it, and a dark hull behind all of
them keeps cracks and light out. The hallway, the stairs and the lobby are in torre.py,
which shares these axes and joins this file at the outer face of the front door's wall,
y = HALL.

Run: Blender --background --factory-startup --python apartamento.py [-- look DIR VIEW... | -- preview]
"""
import math
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Matrix, Vector

import kit
from carrito_arepas import cylinder
from kit import GLASS, GLOW, frame, text

V = Vector
UP = V((0, 0, 1))

# The three spare swatches of the shared atlas; this file carries its own copy.
EXTRA = {"lila": "9A86C8", "rosado": "E9B5AE", "aguamarina": "3FA9A5"}

# Letters the kit does not have, on its 4 x 6 cell.
C = .9
GLYPHS = {
    "B": (4, [[(0, 0), (0, 6), (4 - C, 6), (4, 6 - C), (4, 3 + C), (4 - C, 3), (4, 3 - C), (4, C), (4 - C, 0), (0, 0)], [(0, 3), (4 - C, 3)]]),
    "F": (3.6, [[(3.6, 6), (0, 6), (0, 0)], [(0, 3), (3, 3)]]),
    "G": (4, [[(4, 6 - C), (4 - C, 6), (C, 6), (0, 6 - C), (0, C), (C, 0), (4 - C, 0), (4, C), (4, 2.8), (2.2, 2.8)]]),
    "H": (4, [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]]),
    "Y": (4, [[(0, 6), (2, 3), (4, 6)], [(2, 3), (2, 0)]]),
    "6": (4, [[(4, 6), (C, 6), (0, 6 - C), (0, C), (C, 0), (4 - C, 0), (4, C), (4, 3 - C), (4 - C, 3), (0, 3)]]),
}

# -- plan -------------------------------------------------------------------
CEIL, LINE = 2.70, 1.10     # ceiling and the edge between the two wall colours
STREET = .20                # thickness of the outer wall: brick and plaster
X0, X1, Y0, Y1 = -2.70, 4.37, -2.80, 3.10                   # clear inside, from party wall to party wall
LX, RX0 = 1.82, 1.94                                        # living room | Lucía's room, and bathroom | father's corner
PS, PN = -.07, .05                                          # free-standing wall and Lucía's wall: street side, passage side
FREE = (-.54, .92)                                          # the free-standing wall, from end to end
PF, BX0, BX1, BY0 = 1.04, .54, 1.82, 1.16                   # hallway side of the passage; bathroom, up to Y1
NX, NOOK = .42, 1.60                                        # study nook: its east and its north wall
QX, LX0, LY0 = -.62, -.50, 1.72                             # laundry: hall side of its doors, inside, south wall
KX = -1.48                                                  # end of the bar and edge of the kitchen's tiles
HALL = 3.26                                                 # south face of the tower's hallway
SLAB = .18                                                  # concrete between storeys

# Clear openings: along the wall, then height.
FRONT = (-1.74, -.74, 2.15)
ROPAS = (1.80, 2.86, 2.12)
LUCIA = (2.22, 3.22, 2.12)
BATH = (.82, 1.74, 2.12)
WINDOW = (-2.28, -.48, .90, 2.15)
TABLE_WINDOW = (.55, 1.55, .90, 2.15)
ROOM_WINDOW = (2.08, 3.38, .95, 2.15)
WINDOWS = (WINDOW, TABLE_WINDOW, ROOM_WINDOW)
OPENINGS = (WINDOW, TABLE_WINDOW, FRONT, ROPAS, LUCIA)      # every height that cuts a green wall
BREAKS = (.14, .60, LINE, 1.65, 2.20)

GREEN = ("wall_green", "wall_white")
PINK = ("rosado", "canvas")
SEA = ("glass_lt", "plate")


# -- helpers ------------------------------------------------------------------
class Part(kit.Part):
    """The kit's part, sparing bevels too small to be seen from a step away."""

    def box(self, size, at=(0, 0, 0), color="stone", chamfer=0.0, *rest, **more):
        return super().box(size, at, color, 0 if chamfer < .004 or min(size) < .0155 else chamfer, *rest, **more)


def spin(degrees, axis="Z"):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def at(x, y, z=0.0, turn=0.0):
    return Matrix.Translation((x, y, z)) @ spin(turn)


def block(p, xs, ys, zs, color, chamfer=.010, turn=None, slot=0, taper=(1, 1), segments=1):
    """Box given by its extents."""
    size = [b - a for a, b in (xs, ys, zs)]
    return p.box(size, [(a + b) / 2 for a, b in (xs, ys, zs)], color, chamfer, turn.to_3x3() if turn else None, taper, slot, segments)


def rod(p, path, r, color, sides=6, closed=False):
    """Round bar along a polyline, with an up axis that no stretch follows."""
    path = [V(q) for q in path]
    runs = [(b - a).normalized() for a, b in zip(path, path[1:])]
    up = max((V((0, 0, 1)), V((0, 1, 0)), V((1, 0, 0))), key=lambda axis: min(d.cross(axis).length for d in runs))
    return p.sweep([(r * math.cos(math.tau * (i + .5) / sides), r * math.sin(math.tau * (i + .5) / sides)) for i in range(sides)], path, color, up=up, closed=closed)


def quad(p, points, color, toward, slot=0):
    """Flat face turned to look in a given direction."""
    points = [V(q) for q in points]
    normal = (points[1] - points[0]).cross(points[2] - points[0])
    return p.face(points if normal.dot(V(toward)) > 0 else points[::-1], color, slot)


def flat(p, place, points, color, lift=.002, slot=0):
    return p.face([place @ V((u, v, lift)) for u, v in points], color, slot)


def round_points(cx, cy, r, n=8, squash=1.0, phase=.5):
    return [(cx + r * math.cos(math.tau * (i + phase) / n), cy + r * squash * math.sin(math.tau * (i + phase) / n)) for i in range(n)]


def star(cx, cy, r, n=5, waist=.45, turn=90):
    return [(cx + (r if i % 2 == 0 else r * waist) * math.cos(math.radians(turn) + math.pi * i / n),
             cy + (r if i % 2 == 0 else r * waist) * math.sin(math.radians(turn) + math.pi * i / n)) for i in range(n * 2)]


def heart(cx, cy, r):
    return [(cx + x * r, cy + y * r) for x, y in ((0, -1), (.62, -.32), (.98, .22), (.88, .62), (.50, .80), (.16, .66), (0, .40), (-.16, .66), (-.50, .80), (-.88, .62), (-.98, .22), (-.62, -.32))]


def sheet(p, rows, color, slot=0):
    """Cloth: quads over a grid of points; `color(i, j)` names each one."""
    grid = [[p.bm.verts.new(q) for q in row] for row in rows]
    for i in range(len(grid) - 1):
        for j in range(len(grid[0]) - 1):
            p.paint([p.bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))], color(i, j), slot)


def hollow(w, d, h, t, color, inner, chamfer=.012, segments=1, top=False):
    """Cabinet with one open side: the front, or the top for chests."""
    p = Part()
    p.box((w, d, h), (0, -d / 2, h / 2), color, chamfer, segments=segments)
    p.bm.normal_update()
    if top:
        side = [f for f in p.bm.faces if f.normal.z > .9]
        hole = p.cut(side, [(-w / 2 + t, -t), (w / 2 - t, -t), (w / 2 - t, t - d), (-w / 2 + t, t - d)], "Z")
        moved, _ = p.sink(hole, (0, 0, t - h), inner)
    else:
        side = [f for f in p.bm.faces if f.normal.y < -.9]
        hole = p.cut(side, [(-w / 2 + t, t), (w / 2 - t, t), (w / 2 - t, h - t), (-w / 2 + t, h - t)], "Y")
        moved, _ = p.sink(hole, (0, d - t, 0), inner)
    p.paint(moved, inner)
    return p


def crate(w=.42, d=.30, h=.26, color=("plank", "plank_dk", "plank_lt")):
    """Slatted wooden crate, open on top."""
    p = Part()
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((.03, .03, h), (x * (w / 2 - .022), y * (d / 2 - .022), h / 2), color[1])
    for i in range(3):
        z = .045 + i * (h - .08) / 2
        for s in (-1, 1):
            p.box((w, .014, .062), (0, s * (d / 2 - .004), z), color[(i + (s > 0)) % 3], .003)
            p.box((.014, d - .02, .062), (s * (w / 2 - .004), 0, z), color[(i + 1 + (s > 0)) % 3], .003)
    p.box((w - .03, d - .03, .014), (0, 0, .02), color[1])
    return p


# -- architecture ---------------------------------------------------------------
def face_of(a, b):
    """Frame of a wall whose viewer has `a` on the left: u along, v up, n inwards."""
    return frame((*a, 0), V((*b, 0)) - V((*a, 0)), UP)


def hole(a, b, opening):
    """World extents along a wall turned into the wall's own u."""
    axis = 0 if a[1] == b[1] else 1
    u = sorted(abs(c - a[axis]) for c in opening[:2])
    return (*u, *((0, opening[2]) if len(opening) == 3 else opening[2:]))


def wall(p, a, b, colors, holes=(), base=0.0, top=CEIL, step=.75, room=()):
    """Inner face with real openings. The grid is fine enough to carry baked light;
    `room` lists every opening around, so that both walls of a corner share their rows."""
    place, run = face_of(a, b), (V(b) - V(a)).length
    us = {0, run} | {u for h in holes for u in h[:2]}
    for lo, hi in zip(sorted(us), sorted(us)[1:]):
        n = math.ceil((hi - lo) / step - 1e-6)
        us |= {lo + (hi - lo) * i / n for i in range(1, n)}
    us = sorted(us)
    zs = sorted({base, top} | {z for z in BREAKS if base < z < top} | {z for o in room for z in o[2:] if base < z < top} | {z for h in holes for z in h[2:] if base < z < top} | {z * -.45 for z in range(1, 6) if base < z * -.45})
    for u0, u1 in zip(us, us[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            u, z = (u0 + u1) / 2, (z0 + z1) / 2
            if any(h[0] < u < h[1] and h[2] < z < h[3] for h in holes):
                continue
            p.face([place @ V(q) for q in ((u0, z0, 0), (u1, z0, 0), (u1, z1, 0), (u0, z1, 0))], colors[z > LINE])
    return place


def trim(p, a, b, z0, z1, out, color, holes=(), margin=.09):
    """Moulding along a wall, stopped by whatever opening crosses its height."""
    place, run = face_of(a, b), (V(b) - V(a)).length
    spans, u = [], 0
    for h in sorted(h for h in holes if h[2] < z1 and h[3] > z0):
        gap = margin if h[2] <= 0 else 0
        spans.append((u, h[0] - gap))
        u = h[1] + gap
    spans.append((u, run))
    lip = min(.012, out * .5, (z1 - z0) * .4)
    for lo, hi in spans:
        if hi - lo > .02:
            p.loft([[place @ V((u, z, n)) for z, n in ((z0, -.002), (z0, out), (z1 - lip, out), (z1, out - lip), (z1, -.002))] for u in (lo, hi)], color)


def dress(p, a, b, holes=(), skirt="wood_dk", band="zocalo_green"):
    """Skirting, the painted band between both colours and a crown."""
    trim(p, a, b, 0, .14, .022, skirt, holes)
    trim(p, a, b, LINE - .025, LINE + .025, .010, band, holes)
    trim(p, a, b, CEIL - .07, CEIL, .040, "plate", holes)


def corner(p, x, y, sx, sy, skirt="wood_dk", band="zocalo_green"):
    """Return of the three mouldings round a corner that sticks out into the room."""
    for z0, z1, out, color in ((0, .134, .022, skirt), (LINE - .019, LINE + .019, .010, band), (CEIL - .064, CEIL, .040, "plate")):
        block(p, sorted((x - sx * .002, x + sx * out)), sorted((y - sy * .002, y + sy * out)), (z0, z1), color, 0)


def boards(p, x0, x1, y0, y1, rng, side=.50, colors=("wood_lt", "adobe_dk", "wood_lt", "wood"), z=0.0, within=None):
    """Parquet of the seventies: squares of four strips, each turned to its neighbours.
    `within` lists the rectangles (x, x, y, y) that keep a floor of any other outline."""
    within = within or [(x0, x1, y0, y1)]
    for a, b, c, d in within:
        quad(p, [(a, c, z - .007), (b, c, z - .007), (b, d, z - .007), (a, d, z - .007)], "wood_dk", UP)
    nx, ny, k = round((x1 - x0) / side), round((y1 - y0) / side), .0035
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            tone = rng.choice(colors)
            for s in range(4):
                a, b = s / 4, (s + 1) / 4
                u0, u1, v0, v1 = (0, 1, a, b) if (i + j) % 2 else (a, b, 0, 1)
                xs, ys = (x0 + (i + u0) * dx + k, x0 + (i + u1) * dx - k), (y0 + (j + v0) * dy + k, y0 + (j + v1) * dy - k)
                color = tone if rng.random() < .6 else rng.choice(colors)
                for q in within:
                    (a, b), (c, d) = (max(xs[0], q[0]), min(xs[1], q[1])), (max(ys[0], q[2]), min(ys[1], q[3]))
                    if b - a > .003 and d - c > .003:
                        quad(p, [(a, c, z), (b, c, z), (b, d, z), (a, d, z)], color, UP)


def ceiling(p, x0, x1, y0, y1, color="wall_white_dk", step=.95, top=CEIL):
    """Smooth plaster under the slab of the next storey."""
    nx, ny = math.ceil((x1 - x0) / step), math.ceil((y1 - y0) / step)
    xs, ys = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)], [y0 + (y1 - y0) * i / ny for i in range(ny + 1)]
    for i in range(nx):
        for j in range(ny):
            quad(p, [(xs[i], ys[j], top), (xs[i + 1], ys[j], top), (xs[i + 1], ys[j + 1], top), (xs[i], ys[j + 1], top)], color, -UP)


def doorway(lining, sides, axis, near, far, opening, color="wood", stop=None, rim=.09):
    """Lined opening through a wall. `sides` are the parts that see its low and
    its high face; `stop` puts the strip that a closed leaf rests on."""
    lo, hi, top = opening
    m = Matrix() if axis == "y" else Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    w = lambda c, n, z: m @ V((c, n, z))
    along = lambda c: m @ V((c, 0, 0))
    quad(lining, [w(lo, near, 0), w(lo, far, 0), w(lo, far, top), w(lo, near, top)], color, along(1))
    quad(lining, [w(hi, near, 0), w(hi, far, 0), w(hi, far, top), w(hi, near, top)], color, along(-1))
    quad(lining, [w(lo, near, top), w(hi, near, top), w(hi, far, top), w(lo, far, top)], color, -UP)
    quad(lining, [w(lo, near, 0), w(hi, near, 0), w(hi, far, 0), w(lo, far, 0)], "wood_dk", UP)

    def piece(part, cs, ns, zs, c, chamfer):
        block(part, *((cs, ns) if axis == "y" else (ns, cs)), zs, c, chamfer)

    for part, plane, s in ((sides[0], near, -1), (sides[1], far, 1)):
        if part is None:
            continue
        ns = tuple(sorted((plane - s * .020, plane + s * .026)))
        piece(part, (lo - rim, lo + .004), ns, (0, top + .09), color, .007)
        piece(part, (hi - .004, hi + rim), ns, (0, top + .09), color, .007)
        piece(part, (lo + .004, hi - .004), ns, (top - .004, top + .09), color, .007)
    if stop:
        piece(lining, (lo, lo + .014), stop, (0, top), color, 0)
        piece(lining, (hi - .014, hi), stop, (0, top), color, 0)
        piece(lining, (lo + .014, hi - .014), stop, (top - .014, top), color, 0)


def leaf(w, h, panels, colors, t=.046, stile=.105, sides=(1, -1)):
    """Panelled leaf in (u, v, n), hinge edge at u = 0. `sides` get the joinery."""
    core, rail, field = colors
    p = Part()
    p.box((w - .004, h - .004, t - .016), (w / 2, h / 2, 0), core)
    zs = [0, *(z for pair in panels for z in pair), h]
    for s in sides:
        n = s * (t / 2 - .008)
        for x in (stile / 2, w - stile / 2):
            p.box((stile, h, .016), (x, h / 2, n), rail, .004)
        for z0, z1 in zip(zs[::2], zs[1::2]):
            p.box((w - stile * 2, z1 - z0, .016), (w / 2, (z0 + z1) / 2, n), rail, .004)
        for z0, z1 in panels:
            loop = lambda k, lift: [(x, z, s * (t / 2 - .008 + lift)) for x, z in ((stile + k, z0 + k), (w - stile - k, z0 + k), (w - stile - k, z1 - k), (stile + k, z1 - k))]
            p.loft([loop(.014, .0006), loop(.040, .009)], field, caps=(False, True))
    return p


def window(p, place, opening, columns=3, transom=.34, sill=True, depth=STREET, metal="chrome", reveal="wall_white_dk", pane=("glass_lt", GLASS)):
    """Sliding aluminium window in a wall's frame: reveal, sashes and glass.
    `opening` is (u0, u1, v0, v1); returns the frame that lies on the glass."""
    u0, u1, v0, v1 = opening
    w = lambda u, v, n: place @ V((u, v, n))
    way = lambda x, y, z: (place.to_3x3() @ V((x, y, z)))
    quad(p, [w(u0, v0, 0), w(u0, v0, -depth), w(u0, v1, -depth), w(u0, v1, 0)], reveal, way(1, 0, 0))
    quad(p, [w(u1, v0, 0), w(u1, v0, -depth), w(u1, v1, -depth), w(u1, v1, 0)], reveal, way(-1, 0, 0))
    quad(p, [w(u0, v1, 0), w(u1, v1, 0), w(u1, v1, -depth), w(u0, v1, -depth)], reveal, way(0, -1, 0))
    quad(p, [w(u0, v0, 0), w(u1, v0, 0), w(u1, v0, -depth), w(u0, v0, -depth)], reveal, way(0, 1, 0))
    q = Part()
    if sill:
        block(q, (u0 - .06, u1 + .06), (v0 - .035, v0 + .004), (-.02, .055), "plate", .008)
    k, back, front = .042, -depth + .035, -depth + .085
    for us in ((u0, u0 + k), (u1 - k, u1)):
        block(q, us, (v0, v1), (back, front), metal, .005)
    for vs in ((v0, v0 + k), (v1 - k, v1)):
        block(q, (u0 + k, u1 - k), vs, (back, front), metal, .005)
    top = v1 - transom if transom else v1 - k
    if transom:
        block(q, (u0 + k, u1 - k), (top - .02, top + .02), (back + .004, front - .004), metal, .004)
    for i in range(1, columns):
        c = u0 + (u1 - u0) * i / columns
        # The sashes run on two rails, so they overlap where they meet.
        block(q, (c - .030, c + .004), (v0 + k, top - .02), (back + .010, back + .032), metal, .004)
        block(q, (c - .004, c + .030), (v0 + k, top - .02), (back + .026, back + .046), metal, .004)
    if transom and columns > 1:
        c = (u0 + u1) / 2
        block(q, (c - .016, c + .016), (top + .02, v1 - k), (back + .010, front - .010), metal, .004)
    p.add(q, place)
    n = back + .022
    quad(p, [w(u0 + k, v0 + k, n), w(u1 - k, v0 + k, n), w(u1 - k, v1 - k, n), w(u0 + k, v1 - k, n)], pane[0], way(0, 0, 1), pane[1])
    return place @ Matrix.Translation((0, 0, n))


def tape(p, place, lines, color="canvas", width=.040, lift=.014):
    """Strips of masking tape across the glass; each ends in a torn edge."""
    for i, (a, b) in enumerate(lines):
        a, b = V((*a, 0)), V((*b, 0))
        d = (b - a).normalized()
        s = V((-d.y, d.x, 0)) * width / 2
        flat(p, place, [(q.x, q.y) for q in (a - s, b - s - d * .012, b + s, a + s + d * .010)], color, lift + .0012 * i)


def drape(p, place, us, vs, n, colors, folds, deep=.028, gather=0.0, hem=.0):
    """Hanging cloth with folds; `gather` pulls its foot towards the first edge."""
    (u0, u1), (top, low) = us, vs
    rows = []
    for t in (0, .10, .55, 1):
        v = top + (low - top) * t
        pull = 1 - gather * math.sin(math.pi * min(1, t * .62))
        rows.append([place @ V((u0 + (u1 - u0) * j / folds * pull, v + (hem * (j % 3) if t == 1 else 0), n + (deep if j % 2 else -deep) * (.55 + .45 * t))) for j in range(folds + 1)])
    sheet(p, rows[::-1], (lambda i, j: colors[j % len(colors)]))


def bricks(p, place, outline, cracks, rng, top=CEIL - .07):
    """Plaster fallen off the wall: the tower's own brick, cut by the hole."""
    middle = [sum(q[k] for q in outline) / len(outline) for k in (0, 1)]
    grown = [(u + math.copysign(.026, u - middle[0]), v if v >= top - 1e-6 else v - .022) for u, v in outline]
    flat(p, place, grown, "wall_white_dk", .0015)
    flat(p, place, outline, "stone", .003)

    def span(v):
        """Where a level line enters and leaves the hole."""
        hits = [a[0] + (b[0] - a[0]) * (v - a[1]) / (b[1] - a[1]) for a, b in zip(outline, outline[1:] + outline[:1]) if (a[1] - v) * (b[1] - v) < 0]
        return (min(hits), max(hits)) if len(hits) > 1 else None

    low, course = min(v for _, v in outline), .086
    for r in range(int((top - low) / course)):
        v1 = top - r * course - .004
        v0 = v1 - course + .012
        ends = [span(v) for v in (v0 + .004, v1 - .004)]
        if None in ends:
            continue
        lo, hi = max(e[0] for e in ends) + .008, min(e[1] for e in ends) - .008
        u = lo - (r % 2) * .125
        while u < hi:
            a, b = max(lo, u), min(hi, u + .238)
            if b - a > .045:
                out = rng.uniform(.012, .020)
                loop = lambda c, n: [place @ V(q) for q in ((a + c, v0 + c, n), (b - c, v0 + c, n), (b - c, v1 - c, n), (a + c, v1 - c, n))]
                p.loft([loop(0, .002), loop(.008, out)], rng.choice(["clay", "clay", "tile_b", "tile_a", "wall_terra_dk"]), caps=(False, True))
            u += .250
    crack(p, place, cracks)


def crack(p, place, lines, color="stone_dk", width=.004):
    """Hairline cracks: thin quads that taper along each line."""
    for line in lines:
        for (a, b), (c, d) in zip(line, line[1:]):
            t = V((b - d, c - a, 0)).normalized() * width
            flat(p, place, [(a - t.x, b - t.y), (c - t.x * .6, d - t.y * .6), (c + t.x * .6, d + t.y * .6), (a + t.x, b + t.y)], color, .0025)


def hook(p, place, color="wood_lt"):
    """Iron hook on a wooden plate; the clothesline used to hang here."""
    q = Part()
    q.box((.105, .150, .024), (0, 0, .012), color, .007)
    rod(q, [(0, .020, .018), (0, .012, .060), (0, -.030, .100), (0, -.050, .135), (0, -.020, .160), (0, .030, .158)], .0125, "iron", 6)
    for v in (-.055, .055):
        q.box((.016, .016, .008), (0, v, .027), "iron")
    p.add(q, place)


def bulb(p, x, y, low, color="green_wood", lit=False):
    """Hanging lamp with an enamel shade."""
    rod(p, [(x, y, CEIL), (x, y, low + .17)], .006, "ink", 4)
    p.lathe([(.045, CEIL - .02 - low), (.045, CEIL - low)], 8, (x, y, low), "plastic")
    p.lathe([(.020, .20), (.030, .165), (.050, .150), (.150, .055), (.158, .040)], 10, (x, y, low), color, caps=(True, False))
    # The kit turns every shell outwards; this one is seen from below.
    inner = p.lathe([(.156, .040), (.146, .050), (.040, .140)], 10, (x, y, low), "canvas", caps=(False, False))
    kit.bmesh.ops.reverse_faces(p.bm, faces=[f for f in inner if f.is_valid])
    p.lathe([(.0, .0), (.026, .012), (.036, .040), (.022, .085), (.018, .12)], 8, (x, y, low), "lamp", slot=GLOW if lit else 0)


def rose(p, x, y, lit=False):
    """Bare bulb straight on the ceiling, above every head."""
    p.lathe([(.040, -.050), (.062, -.012), (.062, 0)], 9, (x, y, CEIL), "plastic")
    p.lathe([(0, -.158), (.030, -.146), (.040, -.112), (.024, -.066), (.020, -.045)], 8, (x, y, CEIL), "lamp", slot=GLOW if lit else 0)


def shell():
    """Everything that is open to the passage: the floors, the green walls and the ceilings of
    the living room, the kitchen, the study nook and the father's corner, and the hull."""
    p = Part()
    rng = random.Random(23)
    boards(p, X0, X1, Y0, Y1, rng, within=[(X0, LX, Y0, PN), (KX, X1, PN, PF), (KX, QX, PF, Y1), (QX, NX, PF, NOOK), (RX0, X1, PF, Y1)])
    # Baked tiles in the kitchen, with a brass strip where the wood starts.
    side = .305
    nx, ny = round((KX - X0) / side), round((Y1 - PN) / side)
    dx, dy = (KX - X0) / nx, (Y1 - PN) / ny
    quad(p, [(X0, PN, -.007), (KX, PN, -.007), (KX, Y1, -.007), (X0, Y1, -.007)], "stone_dk", UP)
    for i in range(nx):
        for j in range(ny):
            a, c = X0 + i * dx + .004, PN + j * dy + .004
            quad(p, [(a, c, 0), (a + dx - .008, c, 0), (a + dx - .008, c + dy - .008, 0), (a, c + dy - .008, 0)], rng.choice(("tile_a", "tile_b", "tile_c", "tile_a")), UP)
    quad(p, [(KX - .014, PN, .003), (KX + .014, PN, .003), (KX + .014, Y1, .003), (KX - .014, Y1, .003)], "chrome_dk", UP)
    for a in ((X0, LX, Y0, PS), (X0, X1, PS, PF), (X0, QX, PF, Y1), (QX, NX, PF, NOOK), (RX0, X1, PF, Y1)):
        ceiling(p, *a)

    south, west, north = ((LX, Y0), (X0, Y0)), ((X0, Y0), (X0, Y1)), ((X0, Y1), (QX, Y1))
    nook, bed_wall, door_wall = ((QX, NOOK), (NX, NOOK)), ((RX0, Y1), (X1, Y1)), ((X1, PN), (LX, PN))
    pegs, east = ((RX0, PF), (RX0, Y1)), ((LX, PN), (LX, Y0))
    free = ((FREE[0], PS), (FREE[1], PS)), ((FREE[1], PN), (FREE[0], PN)), ((FREE[0], PN), (FREE[0], PS)), ((FREE[1], PS), (FREE[1], PN))
    for run, openings in ((south, [WINDOW, TABLE_WINDOW]), (west, []), (north, [FRONT]), (((QX, Y1), (QX, NOOK)), [ROPAS]), (nook, []), (((NX, NOOK), (NX, PF)), []),
                          (((NX, PF), (RX0, PF)), [BATH]), (pegs, []), (bed_wall, []), (((X1, Y1), (X1, PN)), []), (door_wall, [LUCIA]), (east, []), *((r, None) for r in free)):
        holes = [hole(*run, o) for o in openings or []]
        wall(p, *run, GREEN, holes, room=OPENINGS)
        if openings is not None:
            dress(p, *run, holes)
    # One moulding goes round the free-standing wall; the other corners get their returns.
    for z0, z1, out, color, chamfer in ((0, .14, .022, "wood_dk", .006), (LINE - .025, LINE + .025, .010, "zocalo_green", .005), (CEIL - .07, CEIL - .001, .040, "plate", .010)):
        block(p, (FREE[0] - out, FREE[1] + out), (PS - out, PN + out), (z0, z1), color, chamfer)
    for spot in ((RX0, PF, 1, -1), (NX, PF, -1, -1), (QX, NOOK, -1, -1), (LX, PN, -1, 1)):
        corner(p, *spot)
    doorway(p, (p, None), "y", Y1, HALL, FRONT, stop=(Y1 + .054, Y1 + .078))
    doorway(p, (p, None), "x", QX, LX0, ROPAS, "plate")
    doorway(p, (None, p), "y", PS, PN, LUCIA, "wall_ochre_dk", stop=(PN - .013, PN - .001))
    doorway(p, (p, None), "y", PF, BY0, BATH, stop=(BY0 - .078, BY0 - .054))

    # Two aluminium windows. The curtain of the wide one is half drawn, a blanket hides the
    # lamp from the street and tape holds the glass; nothing hangs from the two hooks.
    seen = face_of(*south)
    u = lambda x: LX - x
    x0, x1, z0, z1 = WINDOW
    glass = window(p, seen, hole(*south, WINDOW))
    step = (x1 - x0) / 3
    for i, (a, b) in enumerate(((x0 + .07, x0 + step - .05), (x0 + step + .06, x0 + 2 * step - .05))):
        tape(p, glass, [((u(b), z0 + .07), (u(a), z1 - .40)), ((u(a), z0 + .07), (u(b), z1 - .40))])
    tape(p, glass, [((u(x0 + .10), z1 - .30), (u(x0 + .86), z1 - .07))])
    crack(p, glass @ Matrix.Translation((0, 0, .004)), [[(u(x0 + step + .30), z0 + .46), (u(x0 + step + .16), z0 + .62), (u(x0 + step + .12), z0 + .82)], [(u(x0 + step + .30), z0 + .46), (u(x0 + step + .46), z0 + .58)], [(u(x0 + step + .30), z0 + .46), (u(x0 + step + .24), z0 + .20)]], "plate", .0035)
    rod(p, [seen @ V((u(x1 + .075), 2.215, .085)), seen @ V((u(x0 - .065), 2.215, .085))], .012, "chrome_dk", 6)
    for x in (x1 + .05, x0 - .04):
        block(p, (x - .012, x + .012), (Y0, Y0 + .10), (2.195, 2.235), "chrome_dk", .004)
    drape(p, seen, (u(x0 - .03), u(x0 + .52)), (2.205, .74), .085, ("canvas", "curtain", "canvas", "wall_white_dk"), 11, .030, .34)
    blanket(p, seen @ Matrix.Translation((u(x1 - .475), 0, 0)))
    # Two bare hooks where the clothesline hung in front of the window.
    for x in (x0 - .14, x1 + .16):
        hook(p, seen @ Matrix.Translation((u(x), 2.26, 0)))
    a, b, c, d = TABLE_WINDOW
    glass = window(p, seen, hole(*south, TABLE_WINDOW), 2)
    tape(p, glass, [((u(b - .06), c + .07), (u(a + .56), d - .40)), ((u(a + .56), c + .07), (u(b - .06), d - .40)), ((u(a + .44), c + .07), (u(a + .07), d - .40)), ((u(a + .07), c + .07), (u(a + .44), d - .40))])
    rod(p, [seen @ V((u(b + .09), 2.215, .070)), seen @ V((u(a - .09), 2.215, .070))], .010, "chrome_dk", 6)
    drape(p, seen, (u(b + .07), u(b - .20)), (2.205, .82), .070, ("canvas", "curtain", "canvas"), 7, .026, .30)
    drape(p, seen, (u(a - .07), u(a + .16)), (2.205, .82), .070, ("canvas", "curtain", "canvas"), 7, .026, .24)

    # Damp, patches and the brick under the plaster.
    long = LX - X0
    flat(p, seen, [(long - 1.35, CEIL - .07), (long - .10, CEIL - .07), (long - .22, 2.52), (long - .62, 2.44), (long - 1.15, 2.54)], "wall_white_dk")
    flat(p, seen, [(long - .95, .14), (long, .14), (long, .74), (long - .45, .60), (long - .80, .34)], "wall_green_dk")
    w = face_of(*west)
    flat(p, w, [(0, .14), (.95, .14), (.70, .40), (.30, .52), (0, .86)], "wall_green_dk")
    flat(p, w, [(1.55, CEIL - .07), (1.75, 2.46), (2.10, 2.40), (2.45, 2.55), (2.60, CEIL - .07)], "wall_white_dk")
    n = face_of(*bed_wall)
    flat(p, n, [(1.0, .14), (2.43, .14), (2.43, .62), (2.0, .48), (1.5, .52), (1.15, .30)], "wall_green_dk")
    bricks(p, n, [(1.30, CEIL - .07), (1.36, 2.50), (1.55, 2.42), (1.66, 2.26), (1.92, 2.18), (2.10, 2.34), (2.16, 2.48), (2.34, 2.54), (2.40, CEIL - .07)],
          [[(1.66, 2.26), (1.58, 2.12), (1.64, 2.00), (1.56, 1.88)], [(2.10, 2.34), (2.22, 2.24), (2.25, 2.12)]], rng)
    e = face_of(*east)
    flat(p, e, [(1.35, CEIL - .07), (1.70, 2.52), (2.20, 2.56), (2.45, CEIL - .07)], "wall_white_dk")
    crack(p, face_of(*pegs), [[(.02, 2.34), (.16, 2.22), (.13, 2.08), (.30, 1.96)], [(.16, 2.22), (.34, 2.27)]])
    crack(p, face_of(*free[1]), [[(.20, CEIL - .07), (.26, 2.44), (.18, 2.30), (.24, 2.16)]])
    # Yellow cardboard arrow, at her height: this way to the yellow door.
    m = face_of(*free[1]) @ Matrix.Translation((1.12, 1.33, 0)) @ spin(3)
    flat(p, m, [(-.21, 0), (-.09, -.095), (-.09, -.048), (.17, -.048), (.17, .048), (-.09, .048), (-.09, .095)], "yellow_lt", .003)
    for u, c in ((-.085, "canvas_red"), (.02, "wall_blue"), (.115, "flower_pink")):
        flat(p, m, star(u, 0, .030, 5, .5), c, .0045)

    # Bolt keepers beside the front door, a light switch on the laundry's wall.
    for z in (.62, 1.56):
        block(p, (FRONT[0] - .070, FRONT[0] - .038), (Y1 - .058, Y1 - .018), (z - .034, z + .034), "iron", .005)
    block(p, (QX - .014, QX), (2.985, 3.065), (1.24, 1.36), "canvas", .004)
    block(p, (QX - .022, QX - .010), (3.010, 3.040), (1.275, 1.325), "plate", .003)
    # Staple for the padlock, on the casing outside Lucía's door.
    x, y = LUCIA[0] - .045, PN
    block(p, (x - .032, x + .032), (y + .024, y + .034), (1.200, 1.300), "iron", .004)
    rod(p, [(x, y + .030, 1.232), (x, y + .066, 1.232), (x, y + .066, 1.268), (x, y + .030, 1.268)], .0065, "chrome", 5)
    # Her height, year by year, pencilled beside the door.
    q = face_of(*door_wall)
    for i, z in enumerate((.82, .91, .99, 1.06)):
        at_u = X1 - LUCIA[1] - .29
        flat(p, q, [(at_u, z), (at_u + .11, z), (at_u + .11, z + .009), (at_u, z + .009)], "ink", .0025)
        text(p, "3456"[i], .045, q @ Matrix.Translation((at_u + .145, z + .004, 0)), "ink", 1.0, lift=.0025)
    rose(p, *PASSAGE_LAMP, True)
    rose(p, .20, -1.40)
    rose(p, -1.05, 1.40)
    hull(p)
    return p


PASSAGE_LAMP = (2.60, .62)                                  # the one bulb that still burns, by her door


def blanket(p, place):
    """Wool blanket nailed over half of the window, in (u, v, n); one corner has given
    way, and there the day comes in."""
    stripes = ("wool", "wool", "wool_lt", "wool_red", "wool_lt", "wool", "wool_blue", "wool_lt", "wool_blue", "wool", "wool_lt", "wool_red", "wool_lt", "wool", "wool")
    half, top, low, n = .53, 2.30, .80, len(stripes)
    rows = []
    for i in range(n + 1):
        t = i / n
        row = []
        for j in range(7):
            s = j / 6
            sag = .055 * math.sin(math.pi * ((s * 2) % 1)) * (1 - t) ** 2
            slip = .30 * max(0, s - .5) ** 2 * 4 * (1 - t * .8)          # the loose corner
            row.append(place @ V((-half + 2 * half * s - .10 * slip, top + (low - top) * t - sag - slip, .052 + .022 * math.sin(j * 2.1 + t * 3) + .045 * t)))
        rows.append(row)
    sheet(p, rows[::-1], lambda i, j: stripes[n - 1 - i])
    for u in (-half + .02, -.02):
        p.lathe([(.016, 0), (.012, .012), (0, .014)], 6, place @ V((u, top - .018, .060)), "steel", turn=place.to_3x3(), caps=(False, False))
    for j in range(13):                                                  # wool fringe
        u = -half + 2 * half * (j + .5) / 13
        q = [place @ V(c) for c in ((u - .022, low + .006, .097), (u + .022, low + .006, .097), (u + .008, low - .055, .100), (u - .008, low - .055, .100))]
        p.face(q, "wool_lt")


def hull(p):
    """Dark skin behind the rooms, pierced only by the windows and the front door."""
    x0, x1, y0, y1, z0, z1 = X0 - STREET, X1 + .08, Y0 - STREET, (Y1 + HALL) / 2, -SLAB / 2, CEIL + SLAB / 2
    for y, color, openings in ((y0, "clay", WINDOWS), (y1, "inside", [(FRONT[0], FRONT[1], 0, FRONT[2])])):
        skin = Part()
        quad(skin, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], color, (0, y, 0))
        for a, b, c, d in openings:
            gone = skin.cut(skin.bm.faces[:], [(a, c), (b, c), (b, d), (a, d)], "Y")
            kit.bmesh.ops.delete(skin.bm, geom=gone, context="FACES_ONLY")
        p.add(skin)
    for x in (x0, x1):
        quad(p, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], "inside", (x, 0, 0))
    for z, look in ((z0, -UP), (z1, UP)):
        quad(p, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "inside", look)


def number(words):
    """Enamel number plate in (u, v, n)."""
    p = Part()
    p.box((.21, .13, .014), (0, 0, .007), "zocalo_blue", .005)
    p.box((.185, .105, .004), (0, 0, .015), "plate", .001)
    text(p, words, .066, Matrix.Translation((0, 0, .018)), "zocalo_blue", 1.4)
    return p


# -- kitchen --------------------------------------------------------------------
# The kitchen is built along its own wall, y = 0, seen from +Y, and turned onto the flat's west
# wall: x runs towards the street, so that a place at world y is found at x = -y.
ALONG = at(X0, 0, 0, -90)
FRIDGE, COUNTER, STOVE, BAR = (-2.165, -1.625), (-1.615, -.99), (-.98, -.48), (-.47, 0)


def chocolatera():
    """Aluminium chocolate jug with its wooden whisk."""
    p = Part()
    p.lathe([(.066, 0), (.074, .010), (.076, .075), (.052, .140), (.048, .165), (.060, .200)], 10, (0, 0, 0), "steel", colors=["steel_dk", "steel", "steel", "steel_dk", "steel"])
    p.lathe([(.055, .190), (.0, .186)], 10, (0, 0, 0), "wood_dk", caps=(False, False))
    p.loft([[(-.045, -.022, .165), (-.045, .022, .165), (-.045, 0, .120)], [(-.088, -.004, .202), (-.088, .004, .202), (-.084, 0, .196)]], "steel")
    rod(p, [(.050, 0, .125), (.090, 0, .150), (.205, 0, .185)], .013, "wood", 6)
    rod(p, [(.0, 0, .10), (.030, .018, .345)], .009, "wood_lt", 6)
    p.lathe([(.010, 0), (.020, .012), (.020, .030), (.010, .042)], 6, (.030, .018, .340), "wood_lt")
    return p


def caldero():
    """Cast rice pot with a lid and two loops."""
    p = Part()
    p.lathe([(.085, 0), (.125, .035), (.140, .110), (.148, .112), (.148, .122)], 12, (0, 0, 0), "iron_lt", colors=["iron", "iron_lt", "steel_dk", "steel_dk"])
    p.lathe([(.143, .122), (.120, .142), (.040, .158), (.0, .160)], 12, (0, 0, 0), "steel_dk", caps=(False, False))
    p.lathe([(.014, .156), (.024, .174), (.024, .186), (.0, .192)], 6, (0, 0, 0), "ink", caps=(False, False))
    for s in (-1, 1):
        rod(p, [(s * .138, -.040, .092), (s * .185, -.030, .100), (s * .185, .030, .100), (s * .138, .040, .092)], .009, "iron", 5)
    return p


def bucket(color, water=True, r=.135, h=.27):
    p = Part()
    p.lathe([(r * .74, 0), (r * .98, h - .03), (r * 1.08, h - .03), (r * 1.08, h), (r * .97, h), (r * .95, h * .82)], 11, (0, 0, 0), color)
    p.lathe([(r * .952, h * .82), (0, h * .82 + .001)], 11, (0, 0, 0), "glass_lt" if water else "plastic", caps=(False, False))
    path = [(r * 1.08 * math.cos(a), .012 - .10 * math.sin(a) * 0 + r * 1.16 * math.sin(a) * .55, h - .015 - .07 * math.sin(a)) for a in [math.pi * i / 6 for i in range(7)]]
    rod(p, [(x, -r * 1.02 * math.sin(math.pi * i / 6), z) for i, (x, _, z) in enumerate(path)], .005, "steel", 4)
    return p


def bottle(color="glass_lt", cap="blue_wood_lt", r=.042, h=.27):
    """Refilled plastic bottle."""
    p = Part()
    p.lathe([(r, 0), (r, h * .30), (r * .88, h * .36), (r, h * .42), (r, h * .68), (r * .36, h * .90)], 7, (0, 0, 0), color)
    p.lathe([(r * .46, h * .90), (r * .46, h)], 6, (0, 0, 0), cap)
    return p


def demijohn():
    """Twenty-litre water jug."""
    p = Part()
    p.lathe([(.125, 0), (.138, .02), (.138, .11), (.128, .13), (.138, .15), (.138, .25), (.128, .27), (.138, .29), (.130, .34), (.050, .41), (.042, .43)], 11, (0, 0, 0), "glass_lt",
            colors=["blue_wood_lt", "glass_lt", "wall_blue", "wall_blue", "glass_lt", "wall_blue", "wall_blue", "glass_lt", "glass_lt", "glass_lt"])
    p.lathe([(.050, .42), (.050, .465)], 8, (0, 0, 0), "zocalo_blue")
    return p


def candle(h=.12, r=.022, saucer=True, lit=True):
    """Candle on a saucer with a run of wax and, if lit, a flame."""
    p = Part()
    z = 0
    if saucer:
        p.lathe([(.040, 0), (.068, .014), (.062, .016), (.0, .010)], 9, (0, 0, 0), "plate", caps=(True, False))
        z = .010
    p.lathe([(r * 1.5, z), (r * 1.1, z + .012), (r, z + .02), (r, z + h * .9), (r * .7, z + h)], 7, (0, 0, 0), "canvas")
    p.box((.012, .010, h * .45), (r * .95, 0, z + h * .66), "wall_white", .003)
    rod(p, [(0, 0, z + h), (.002, 0, z + h + .012)], .0025, "ink", 4)
    if lit:
        p.lathe([(0, 0), (.010, .014), (.007, .028), (0, .048)], 6, (0, 0, z + h + .008), "lamp", slot=GLOW)
    return p


def mug(color="plate", rim="zocalo_blue"):
    p = Part()
    p.lathe([(.034, 0), (.038, .008), (.038, .070), (.041, .072), (.041, .080), (.034, .080), (.033, .062)], 9, (0, 0, 0), color, colors=[color, color, rim, rim, rim, "wool_dk"])
    p.lathe([(.034, .062), (0, .062)], 9, (0, 0, 0), "wool_dk", caps=(False, False))
    rod(p, [(.036, 0, .060), (.062, 0, .056), (.062, 0, .026), (.036, 0, .018)], .006, color, 5)
    return p


def clay_pot(r=.09, h=.14):
    """Pot from Ráquira."""
    p = Part()
    p.lathe([(r * .55, 0), (r, h * .38), (r * .95, h * .62), (r * .66, h * .84), (r * .76, h), (r * .64, h), (r * .56, h * .84)], 9, (0, 0, 0), "clay", colors=["tile_b", "clay", "tile_c", "clay", "tile_d", "tile_d"])
    return p


def bar():
    """Breakfast bar in kitchen space: a low wall with a thick top that leaves room for the
    knees on the living room's side. What is left to cook with stands on it."""
    p = Part()
    a, b = BAR
    long = KX - X0
    block(p, (a + .21, a + .33), (0, long - .05), (0, .93), "wall_white", .008)
    block(p, (a + .20, a + .34), (0, long - .045), (0, .10), "tile_b", .006)
    block(p, (a, b), (0, long), (.93, .985), "wood_lt", .014)
    # Three rows of the same tiles as the splashback, on the side of the stools.
    look = frame((a + .33, 0, 0), (0, 1, 0), UP)
    n, side = 9, (long - .05) / 9
    for i in range(n):
        for j in range(2):
            u, v, k = side * (i + .5), .64 + side * (j + .5), side / 2 - .004
            flat(p, look, [(u - k, v - k), (u + k, v - k), (u + k, v + k), (u - k, v + k)], "plate" if (i + j) % 4 else "wall_blue", .004)
    return p


def stool(seat="wood_lt", cushion=None):
    """High stool for the bar."""
    p = Part()
    for i in range(4):
        a = math.tau * (i + .5) / 4
        c, s = math.cos(a), math.sin(a)
        ring = lambda r, z, k: [(c * r + x * k, s * r + y * k, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        p.loft([ring(.165, 0, .016), ring(.105, .655, .020)], "wood")
    rod(p, [(.148 * math.cos(math.tau * (i + .5) / 4), .148 * math.sin(math.tau * (i + .5) / 4), .20) for i in range(4)], .011, "wood_dk", 5, closed=True)
    p.lathe([(.150, .650), (.162, .662), (.162, .682), (.150, .692)], 10, (0, 0, 0), seat)
    if cushion:
        p.lathe([(.140, .690), (.156, .705), (.146, .728), (0, .732)], 10, (0, 0, 0), cushion)
    return p


def kitchen():
    p = Part()
    w0, front = 0, .58
    # Tiled splashback: white with a lozenge on every third tile.
    look = frame((-.14, 0, 0), (-1, 0, 0), UP)
    long = -.14 - FRIDGE[1]
    flat(p, look, [(0, .84), (long, .84), (long, 1.455), (0, 1.455)], "stone_lt", .012)
    count, side = 12, long / 12
    for i in range(count):
        for j in range(5):
            u, v, k = side * (i + .5), .845 + side * (j + .5), side / 2 - .004
            if v + k > 1.46:
                continue
            flat(p, look, [(u - k, v - k), (u + k, v - k), (u + k, v + k), (u - k, v + k)], "plate" if (i + j) % 5 else "canvas", .014)
            if (i + j * 2) % 4 == 0:
                flat(p, look, [(u - k * .72, v), (u, v - k * .72), (u + k * .72, v), (u, v + k * .72)], "wall_blue", .0152)
    block(p, (FRIDGE[1], -.14), (0, .020), (1.455, 1.485), "wall_blue", .005)

    # Masonry counter with a sink and a cloth curtain.
    x0, x1 = COUNTER
    for xs in ((x0, x0 + .07), (x1 - .07, x1)):
        block(p, xs, (w0, front - .03), (0, .82), "wall_white", .010)
    block(p, (x0, x1), (w0, front - .05), (0, .07), "tile_b", .006)
    quad(p, [(x0, w0 + .02, .05), (x1, w0 + .02, .05), (x1, w0 + .02, .83), (x0, w0 + .02, .83)], "inside", (0, 1, 0))
    top = Part()
    top.box((x1 - x0 + .004, .60, .055), ((x0 + x1) / 2, w0 + .30, .848), "tile_a", .010)
    top.bm.normal_update()
    basin = [(x0 + .10, w0 + .13), (x0 + .52, w0 + .13), (x0 + .52, w0 + .47), (x0 + .10, w0 + .47)]
    cut = top.cut([f for f in top.bm.faces if f.normal.z > .9], basin, "Z")
    cut, _ = top.sink(cut, (0, 0, .006), "steel")
    top.paint(cut, "steel")
    inner = top.cut(cut, [(a + (.025 if i in (0, 3) else -.025), b + (.025 if i < 2 else -.025)) for i, (a, b) in enumerate(basin)], "Z")
    inner, _ = top.sink(inner, (0, 0, -.15), "steel_dk")
    top.paint(inner, "steel_dk")
    top.bm.normal_update()
    below = top.cut([f for f in top.bm.faces if f.normal.z < -.9 and f.calc_center_median().z > .80], [(a - .01 if i in (0, 3) else a + .01, b - .01 if i < 2 else b + .01) for i, (a, b) in enumerate(basin)], "Z")
    kit.bmesh.ops.delete(top.bm, geom=below, context="FACES_ONLY")
    p.add(top)
    cx = x0 + .31
    rod(p, [(cx, w0 + .075, .87), (cx, w0 + .075, 1.10), (cx, w0 + .13, 1.15), (cx, w0 + .22, 1.13), (cx, w0 + .24, 1.07)], .014, "chrome", 6)
    block(p, (cx - .05, cx + .05), (w0 + .055, w0 + .095), (.872, .90), "chrome_dk", .006)
    # Curtain on a wire under the counter.
    n = 9
    rows = [[(x0 + .075 + (x1 - x0 - .15) * j / n, front - .055 + (.016 if j % 2 else -.012) * (1 + .5 * i), .775 - .335 * i) for j in range(n + 1)] for i in range(3)]
    sheet(p, rows, lambda i, j: ("wool_red", "canvas", "canvas")[j % 3])
    rod(p, [(x0 + .06, front - .055, .782), (x1 - .06, front - .055, .782)], .005, "steel", 4)
    block(p, (x0 + .54, x0 + .605), (w0 + .40, w0 + .455), (.876, .898), "leaf", .007)

    # Enamel stove with four burners.
    x0, x1 = STOVE
    mid = (x0 + x1) / 2
    block(p, (x0, x1), (w0 + .04, front), (.05, .845), "plate", .014)
    for x in (x0 + .05, x1 - .05):
        block(p, (x - .025, x + .025), (w0 + .06, front - .03), (0, .06), "ink")
    block(p, (x0 + .045, x1 - .045), (front - .004, front + .016), (.17, .61), "canvas", .012)
    block(p, (x0 + .11, x1 - .11), (front + .014, front + .020), (.27, .50), "ink", .004)
    look = frame((mid, front + .021, 0), (-1, 0, 0), UP)
    flat(p, look, [(-.12, .28), (-.06, .28), (.04, .49), (-.02, .49)], "glass", .0005)
    rod(p, [(x0 + .09, front + .045, .585), (x1 - .09, front + .045, .585)], .010, "chrome", 6)
    for x in (x0 + .10, x1 - .10):
        block(p, (x - .008, x + .008), (front + .010, front + .045), (.577, .593), "chrome")
    block(p, (x0 + .012, x1 - .012), (front - .002, front + .008), (.665, .785), "steel", .004)
    for i in range(5):
        x = x0 + .07 + i * (x1 - x0 - .14) / 4
        p.lathe([(.027, 0), (.022, .026), (0, .027)], 8, (x, front + .007, .725), "canvas_red" if i == 2 else "ink", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"))
    block(p, (x0 - .002, x1 + .002), (w0 + .03, front + .008), (.838, .862), "steel", .006)
    block(p, (x0 + .01, x1 - .01), (w0 + .022, w0 + .045), (.85, 1.16), "plate", .010)
    burners = [(x0 + .135, w0 + .185), (x1 - .135, w0 + .185), (x0 + .135, w0 + .425), (x1 - .135, w0 + .425)]
    for x, y in burners:
        p.lathe([(.055, .861), (.050, .872), (.030, .876), (.0, .877)], 8, (x, y, 0), "iron", caps=(False, False))
        for turn in (45, -45):
            p.box((.205, .012, .012), (x, y, .884), "ink", turn=Matrix.Rotation(math.radians(turn), 3, "Z"))
    p.add(chocolatera(), at(*burners[2], .890, 150) @ Matrix.Diagonal((1.12, 1.12, 1.12, 1)))
    p.add(caldero(), at(*burners[1], .890, 10))

    # The bar, with the gas under its kitchen side: the orange cylinder and its hose.
    p.add(bar())
    gx, gy = BAR[0] + .045, .80
    p.add(cylinder(), at(gx, gy))
    rod(p, [(gx, gy, .57), (gx + .02, gy - .08, .64), (gx + .06, gy - .20, .56), (gx + .08, gy - .24, .40), (x1 - .02, .42, .36)], .011, "canvas_red", 5)
    # On it: a dish rack with two enamel plates and an upturned mug, the last two potatoes, water.
    z = .985
    for k in range(5):
        block(p, (BAR[0] + .13, BAR[0] + .34), (.16 + k * .06, .17 + k * .06), (z + .001, z + .025 + .022 * (k % 2)), "steel")
    for k in range(2):
        p.lathe([(.0, 0), (.060, .003), (.095, .016), (.092, .019), (.0, .006)], 10, (BAR[0] + .235, .21 + k * .06, z + .110), "plate", axis="Y", caps=(False, False), turn=Matrix.Rotation(.18, 3, "X"))
    p.add(mug("wall_blue", "plate"), at(BAR[0] + .235, .40, z + .100) @ spin(180, "X"))
    p.lathe([(.070, 0), (.110, .035), (.140, .080), (.132, .080), (.100, .034), (0, .020)], 10, (BAR[0] + .25, .72, z), "wood", caps=(True, False), colors=["wood", "wood_lt", "wood", "wood_dk", "wood_dk"])
    for dx, dy, dz in ((-.04, .01, .052), (.035, -.025, .054)):
        p.lathe([(0, -.030), (.030, -.018), (.036, .004), (.024, .026), (0, .032)], 7, (BAR[0] + .25 + dx, .72 + dy, z + dz), "plank", caps=(False, False))
    p.add(bottle(cap="canvas_red"), at(BAR[0] + .16, 1.00, z))
    p.add(stool(cushion="canvas_red"), at(.035, .42, 0, 20))
    p.add(stool("plank"), at(.04, .88, 0, -8))

    # Shelf over the counter: clay, jars and pans on hooks.
    a, b, z = FRIDGE[1] + .06, -.30, 1.72
    block(p, (a, b), (w0, w0 + .21), (z - .028, z), "wood_lt", .007)
    for x in (a + .18, b - .18):
        p.prism([(0, 0), (.17, 0), (.17, -.03), (.03, -.17), (0, -.17)], .03, Matrix.Translation((x - .015, w0, z - .028)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), "wood")
    p.add(clay_pot(.095, .15), at(a + .13, w0 + .11, z))
    p.add(clay_pot(.070, .105), at(a + .31, w0 + .10, z))
    for i, (lid, fill) in enumerate((("canvas_red", "canvas"), ("canvas_red", "tile_d"), ("cart_green", "arepa"))):
        x = a + .48 + i * .125
        p.lathe([(.046, 0), (.050, .01), (.050, .075), (.050, .120), (.040, .135)], 8, (x, w0 + .105, z), "glass_lt", colors=[fill, fill, "glass_lt", "glass_lt"])
        p.lathe([(.045, .132), (.045, .160)], 8, (x, w0 + .105, z), lid)
    p.lathe([(.085, 0), (.110, .10), (.116, .10), (.116, .112), (.0, .118)], 10, (b - .16, w0 + .11, z), "wall_blue", colors=["wall_blue", "ink", "ink", "wall_blue"], caps=(True, False))
    p.lathe([(.016, .115), (.020, .14), (0, .145)], 6, (b - .16, w0 + .11, z), "ink", caps=(False, False))
    rail = z - .09
    rod(p, [(a + .27, w0 + .055, rail), (b - .27, w0 + .055, rail)], .007, "iron", 5)
    for x in (a + .28, b - .28):
        block(p, (x - .007, x + .007), (w0, w0 + .055), (rail - .007, rail + .007), "iron")
    pan = Part()
    pan.lathe([(.085, 0), (.105, .032), (.098, .032), (.080, .008), (0, .008)], 10, (0, -.21, 0), "iron", caps=(True, False))
    pan.box((.026, .20, .014), (0, -.02, .024), "ink", .004)
    p.add(pan, frame((a + .46, w0 + .035, rail - .02), (-1, 0, 0), UP))
    ladle = Part()
    ladle.box((.018, .26, .008), (0, -.12, .008), "steel", .002)
    ladle.lathe([(0, -.030), (.030, -.020), (.040, .004), (.034, .004)], 8, (0, -.27, .016), "steel_dk", caps=(False, False))
    p.add(ladle, frame((a + .71, w0 + .045, rail - .01), (-1, 0, 0), UP))
    strainer = Part()
    rod(strainer, [(.055 * math.cos(math.tau * i / 8), -.10 + .055 * math.sin(math.tau * i / 8), .02) for i in range(8)], .005, "steel", 4, closed=True)
    strainer.lathe([(.053, .02), (.035, -.0), (0, -.012)], 8, (0, -.10, 0), "wool", caps=(False, False))
    strainer.box((.012, .06, .008), (0, -.018, .02), "wood", .002)
    p.add(strainer, frame((a + .61, w0 + .06, rail - .01), (-1, 0, 0), UP))
    bulb(p, -1.18, .52, 1.98, "green_wood", True)

    q = Part()
    q.add(p, ALONG)
    q.add(fridge_body(), FRIDGE_AT)
    q.add(cupboard_body(), CUPBOARD_AT)
    # The bar for the door leans beside it, and the aloe hangs over the lintel.
    q.add(tranca(), Matrix.Translation((QX - .110, NOOK + .055, 0)) @ spin(2.5, "Y"))
    q.add(aloe(), face_of((X0, Y1), (QX, Y1)) @ Matrix.Translation(((FRONT[0] + FRONT[1]) / 2 - X0, 2.44, .012)))
    return q


FRIDGE_AT = ALONG @ at(sum(FRIDGE) / 2, .09, 0, 180)
FRIDGE_SIZE = (.54, .52, 1.55)


def fridge_body():
    w, d, h = FRIDGE_SIZE
    p = Part()
    box = hollow(w, d, h - .05, .045, "plate", "canvas", .022)
    p.add(box, Matrix.Translation((0, 0, .05)))
    for x in (-1, 1):
        p.box((.05, .40, .05), (x * (w / 2 - .05), -d / 2, .026), "ink")
    for z in (.42, .72, 1.08):
        block(p, (-w / 2 + .046, w / 2 - .046), (-d + .03, -.05), (z, z + .010), "glass_lt")
    # What is left: half an onion's worth of jar, a lonely egg.
    p.lathe([(.040, 0), (.044, .01), (.044, .08), (.036, .09)], 8, (-.10, -.25, .73), "glass_lt", colors=["zocalo_red", "zocalo_red", "glass_lt"])
    p.lathe([(.040, .088), (.040, .108)], 8, (-.10, -.25, .73), "canvas")
    p.lathe([(0, 0), (.018, .008), (.021, .022), (.012, .044), (0, .050)], 7, (.12, -.30, .43), "arepa", caps=(False, False))
    # A basket on top.
    p.lathe([(.14, 0), (.17, .05), (.18, .11), (.165, .11), (.13, .02), (0, .02)], 10, (.02, -.26, h), "plank", colors=["plank_dk", "plank", "plank_dk", "plank_dk", "plank_dk"], caps=(True, False))
    for x, y, c in ((-.04, -.30, "leaf"), (.07, -.22, "tile_c"), (.05, -.33, "leaf_dk")):
        p.lathe([(0, 0), (.040, .02), (.048, .05), (.030, .085), (0, .095)], 7, (x, y, h + .03), c, caps=(False, False))
    return p


def fridge_door():
    """In the fridge's own space, with the hinge pin: on the side of the counter, so that the
    open door never meets the pantry's."""
    w, d, h = FRIDGE_SIZE
    p = Part()
    y0, y1 = -d - .062, -d - .003
    for zs in ((.075, 1.075), (1.085, h)):
        block(p, (-w / 2, w / 2), (y0, y1), zs, "plate", .020)
    for zs in ((.80, 1.03), (1.13, 1.33)):
        rod(p, [(w / 2 - .055, y0 + .01, zs[0]), (w / 2 - .055, y0 - .032, zs[0] + .02), (w / 2 - .055, y0 - .032, zs[1] - .02), (w / 2 - .055, y0 + .01, zs[1])], .011, "chrome", 6)
    p.box((.12, .010, .032), (-.15, y0 - .003, 1.44), "chrome_dk", .004)
    block(p, (-w / 2 + .05, w / 2 - .05), (y1 - .002, y1 + .06), (.22, .32), "canvas", .008)
    return p, (-w / 2, y1, 0), y0


def drawing():
    """Crayon drawing from day 0: father, girl and pinwheel; origin at its middle."""
    p = Part()
    w, h = .19, .145
    m = Matrix()
    paper = [[(-w, -h, .004), (-w * .4, -h, .001), (w * .5, -h, .001), (w, -h, .014)], [(-w, 0, .001), (-w * .4, 0, .001), (w * .5, 0, .001), (w, 0, .001)], [(-w, h, .001), (-w * .4, h, .001), (w * .5, h, .001), (w, h, .003)]]
    sheet(p, paper, lambda i, j: "paper")
    ink = lambda points, color, lift: flat(p, m, points, color, lift)
    line = lambda a, b, t, color, lift: ink([(a[0] - t * (b[1] - a[1]) / math.dist(a, b), a[1] + t * (b[0] - a[0]) / math.dist(a, b)), (a[0] + t * (b[1] - a[1]) / math.dist(a, b), a[1] - t * (b[0] - a[0]) / math.dist(a, b)),
                                             (b[0] + t * (b[1] - a[1]) / math.dist(a, b), b[1] - t * (b[0] - a[0]) / math.dist(a, b)), (b[0] - t * (b[1] - a[1]) / math.dist(a, b), b[1] + t * (b[0] - a[0]) / math.dist(a, b))], color, lift)
    ink([(-.165, -.118), (.10, -.122), (.155, -.112), (.10, -.096), (-.02, -.103), (-.165, -.094)], "leaf", .0022)
    ink(round_points(-.145, .098, .024, 8), "yellow_lt", .0022)
    for i in range(3):
        a = -math.pi / 2 + i * .75 - .1
        line((-.145 + .031 * math.cos(a), .098 + .031 * math.sin(a)), (-.145 + .050 * math.cos(a), .098 + .050 * math.sin(a)), .0035, "yellow_lt", .0022)
    # The father, large, in his blue jacket.
    for x in (-.082, -.052):
        line((x, -.105), (x, -.045), .010, "zocalo_blue", .003)
    ink([(-.100, -.050), (-.034, -.050), (-.040, .030), (-.094, .030)], "blue_wood_lt", .0036)
    line((-.095, .022), (-.130, -.030), .008, "blue_wood_lt", .0036)
    line((-.040, .022), (.004, -.026), .008, "blue_wood_lt", .0036)
    ink(round_points(-.067, .057, .028, 8), "arepa", .0036)
    ink([(-.097, .060), (-.037, .060), (-.044, .085), (-.067, .094), (-.092, .085)], "ink", .0042)
    line((-.078, .044), (-.056, .044), .0028, "canvas_red", .0044)
    # Lucía, small, with two bunches and a dress.
    for x in (.026, .044):
        line((x, -.105), (x, -.070), .006, "arepa", .003)
    ink([(.002, -.074), (.068, -.074), (.043, -.018), (.027, -.018)], "flower_pink", .0036)
    line((.028, -.026), (.004, -.026), .006, "arepa", .0032)
    line((.043, -.026), (.082, -.006), .006, "arepa", .0032)
    ink(round_points(.035, .003, .022, 8), "arepa", .0038)
    ink([(.012, .006), (.058, .006), (.052, .024), (.035, .030), (.018, .024)], "wool_dk", .0044)
    for x in (.006, .064):
        ink(round_points(x, .008, .010, 6), "wool_dk", .0042)
    line((.026, -.006), (.044, -.006), .0024, "canvas_red", .0046)
    # Her pinwheel.
    line((.084, -.050), (.096, .050), .0035, "wood_lt", .0036)
    for i, color in enumerate(("canvas_red", "yellow_lt", "wall_blue", "cart_green")):
        a = math.tau * i / 4 + .3
        r = lambda t, k: (.097 + k * math.cos(a + t), .056 + k * math.sin(a + t))
        ink([(.097, .056), r(0, .050), r(.85, .036)], color, .0042)
    text(p, "PAPA Y YO", .026, Matrix.Translation((.022, .118, 0)), "lila", 1.4, lift=.0026)
    line((.0035, .1345), (.0095, .1405), .0022, "lila", .0026)
    p.lathe([(.017, 0), (.019, .004), (.015, .012), (0, .013)], 8, (-.105, h - .012, .002), "canvas_red", caps=(True, False))
    return p


CUPBOARD_AT = at(X0 + .005, 2.635, 0, 90)
CUPBOARD = (.86, .40, 1.86)


def cupboard_body():
    """Painted pine cupboard; the doors are separate objects."""
    w, d, h = CUPBOARD
    p = Part()
    p.add(hollow(w, d, h - .10, .035, "blue_wood", "wood_lt", .010), Matrix.Translation((0, 0, .07)))
    for x in (-1, 1):
        for y in (-.045, -d + .045):
            p.box((.06, .06, .08), (x * (w / 2 - .04), y, .04), "blue_wood_dk", taper=(1, 1))
    for z in (.46, .84, 1.22):
        block(p, (-w / 2 + .036, w / 2 - .036), (-d + .035, -.036), (z, z + .022), "wood")
    block(p, (-w / 2 - .03, w / 2 + .03), (-d - .055, 0), (h - .035, h + .012), "blue_wood_dk", .012)
    block(p, (-w / 2 - .012, w / 2 + .012), (-d - .035, 0), (.055, .10), "blue_wood_dk", .008)
    # On top: a suitcase and a rolled mat.
    block(p, (-.36, .16), (-.34, -.04), (h + .012, h + .19), "wool", .020)
    for x in (-.24, .04):
        block(p, (x - .018, x + .018), (-.346, -.034), (h + .010, h + .194), "wood_dk", .004)
    rod(p, [(-.15, -.342, h + .10), (-.15, -.366, h + .12), (-.05, -.366, h + .12), (-.05, -.342, h + .10)], .008, "wood_dk", 5)
    p.lathe([(.055, -.13), (.060, -.12), (.060, .12), (.055, .13)], 8, (.29, -.20, h + .072), "plank", axis="Y")
    return p


def cupboard_door(side):
    """`side` is -1 for the left door as one faces it; hinge on the outer edge."""
    w, d, h = CUPBOARD
    q = leaf(w / 2 - .006, h - .16, [(.09, .62), (.74, 1.58)], ("blue_wood_dk", "blue_wood_lt", "blue_wood"), .036, .070, (1,))
    knob = V((w / 2 - .042, .80, .018))
    q.lathe([(.008, 0), (.008, .014), (.018, .020), (.016, .034), (0, .036)], 7, knob, "chrome", caps=(False, False))
    p = Part()
    m = frame((side * w / 2, -d - .019, .105), (1, 0, 0), UP)
    p.add(q, m if side < 0 else m @ Matrix.Diagonal((-1, 1, 1, 1)))
    return p, (side * w / 2, -d - .037, 0)


# -- living ---------------------------------------------------------------------
TABLE = (1.36, -1.72)                                       # its long side runs away from the window


def table():
    """Dining table under a checked plastic cloth, centred on its own origin."""
    p = Part()
    w, d, h = 1.14, .76, .75
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((.06, .06, h - .02), (x * (w / 2 - .07), y * (d / 2 - .07), (h - .02) / 2), "wood", .008)
    block(p, (-w / 2 + .05, w / 2 - .05), (-d / 2 + .05, d / 2 - .05), (h - .10, h - .022), "wood_dk")
    block(p, (-w / 2, w / 2), (-d / 2, d / 2), (h - .024, h - .004), "wood", .004)
    nx, ny, drop = 12, 8, (.0, .10, .21)
    xs, ys = [-w / 2 - .004 + (w + .008) * i / nx for i in range(nx + 1)], [-d / 2 - .004 + (d + .008) * i / ny for i in range(ny + 1)]
    tone = lambda i, j: ("canvas_red", "canvas", "wall_white")[(i % 2) + (j % 2)] if (i % 2) + (j % 2) < 2 else "plate"
    sheet(p, [[(x, y, h) for x in xs] for y in ys], lambda i, j: tone(i, j))
    loop = [(x, ys[0]) for x in xs[:-1]] + [(xs[-1], y) for y in ys[:-1]] + [(x, ys[-1]) for x in xs[:0:-1]] + [(xs[0], y) for y in ys[:0:-1]]
    rows = []
    for k, fall in enumerate(drop):
        row = []
        for i, (x, y) in enumerate(loop + loop[:1]):
            i %= len(loop)
            out = V((x / (w / 2), y / (d / 2), 0))
            out = V((out.x if abs(out.x) > .99 else 0, out.y if abs(out.y) > .99 else 0, 0))
            wave = (.012 if i % 2 else .030) * k
            row.append((x + out.x * wave, y + out.y * wave, h - fall - (.010 if i % 4 == 0 and k == 2 else 0)))
        rows.append(row)
    sheet(p, rows[::-1], lambda i, j: tone(j, i))
    return p


def plastic_chair(color="plate", shade="canvas"):
    """The white stacking chair of every Colombian patio."""
    p = Part()
    for x in (-1, 1):
        for y, lean in ((-1, -.03), (1, .045)):
            foot, head = V((x * .235, y * .215 + lean, 0)), V((x * .195, y * .185, .44))
            ring = lambda c, a, b: [(c.x - a, c.y - b, c.z), (c.x + a, c.y - b, c.z), (c.x + a, c.y + b, c.z), (c.x - a, c.y + b, c.z)]
            p.loft([ring(foot, .022, .022), ring(head, .034, .034)], color)
        p.sweep([(-.024, -.010), (.024, -.010), (.024, .010), (-.024, .010)], [(x * .215, -.20, .42), (x * .235, -.215, .64), (x * .235, .10, .66), (x * .200, .235, .70)], color, up=(1, 0, 0))
    p.box((.46, .44, .035), (0, -.005, .435), color, .012)
    p.box((.34, .32, .006), (0, -.01, .455), shade, .002)
    back = Part()
    back.box((.44, .030, .075), (0, 0, .40), color, .012)
    back.box((.42, .028, .050), (0, 0, .045), color, .008)
    for x in (-.19, -.095, 0, .095, .19):
        back.box((.052 if abs(x) < .15 else .046, .022, .34), (x, 0, .22), color, .006)
    p.add(back, Matrix.Translation((0, .205, .44)) @ spin(-12, "X"))
    return p


def wooden_chair(k=1.0, seat="plank", wood="wood"):
    """Straight chair with a woven seat; `k` scales it down for a child."""
    p = Part()
    w, d, h, t = .40 * k, .38 * k, .45 * k, .036 * (k + 1) / 2
    for x in (-1, 1):
        p.box((t, t, h), (x * (w - t) / 2, -(d - t) / 2, h / 2), wood)
        p.box((t, t, h * 2.05), (x * (w - t) / 2, (d - t) / 2, h * 1.025), wood)
        for z in (.35, .65):
            p.box((t * .5, d - t, t * .7), (x * (w - t) / 2, 0, h * z), wood)
    for y in (-1, 1):
        p.box((w - t, t * .6, t * .6), (0, y * (d - t) / 2, h * .5), wood)
    p.box((w, d, .030), (0, 0, h), wood, .006)
    for i in range(4):
        u = -w / 2 + .03 + (w - .06) * (i + .5) / 4
        p.box(((w - .06) / 4 - .006, d - .06, .008), (u, 0, h + .017), seat if i % 2 else "plank_lt")
    for z in (1.45, 1.90):
        p.box((w - t, t * .55, h * .20), (0, (d - t) / 2, h * z), "wood_lt", .005)
    return p


def radio():
    """Small set with a long antenna, origin at the centre of its base."""
    p = Part()
    p.box((.27, .085, .165), (0, 0, .0885), "zocalo_red", .014)
    look = frame((0, -.0425, .0885), (1, 0, 0), UP)
    for s in (-1, 1):
        p.box((.03, .06, .012), (s * .10, 0, .006), "ink")
    p.box((.245, .010, .140), (0, -.040, .0885), "canvas", .004)
    q = look @ Matrix.Translation((-.055, -.005, .0025))
    flat(p, q, round_points(0, 0, .052, 10), "plastic", .0015)
    for i in range(4):
        v = -.030 + i * .020
        half = math.sqrt(.046 ** 2 - v ** 2)
        flat(p, q, [(-half, v - .003), (half, v - .003), (half, v + .003), (-half, v + .003)], "steel_dk", .003)
    q = look @ Matrix.Translation((.058, .035, .0025))
    flat(p, q, [(-.050, -.018), (.050, -.018), (.050, .018), (-.050, .018)], "led", .0015)
    for i in range(6):
        flat(p, q, [(-.042 + i * .016, -.004), (-.039 + i * .016, -.004), (-.039 + i * .016, .012), (-.042 + i * .016, .012)], "ink", .0025)
    flat(p, q, [(.012, -.015), (.016, -.015), (.016, .015), (.012, .015)], "bus_red", .003)
    for x in (.032, .084):
        p.lathe([(.017, 0), (.014, .014), (0, .015)], 8, (x, -.045, .060), "ink", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    rod(p, [(-.10, 0, .165), (-.10, 0, .205), (.10, 0, .205), (.10, 0, .165)], .007, "ink", 5)
    rod(p, [(.118, .030, .165), (.120, .030, .185), (.225, .045, .470)], .0042, "chrome", 5)
    p.lathe([(0, -.007), (.008, 0), (0, .007)], 5, (.225, .045, .472), "chrome", caps=(False, False))
    return p


def thermos():
    p = Part()
    p.lathe([(.050, 0), (.055, .008), (.055, .055), (.055, .175), (.055, .200), (.036, .235)], 10, (0, 0, 0), "aguamarina", colors=["ink", "aguamarina", "canvas", "aguamarina", "ink"])
    p.lathe([(.040, .230), (.044, .235), (.040, .300), (.0, .304)], 10, (0, 0, 0), "canvas_red", caps=(True, False))
    rod(p, [(.050, 0, .190), (.088, 0, .180), (.088, 0, .080), (.053, 0, .068)], .008, "ink", 5)
    return p


def bed_frame(blanket, w=.88, l=1.90):
    """Sofa bed: back against the wall (y = 0), head towards -X in its own space."""
    p = Part()
    for x in (-1, 1):
        for y in (-.08, -w + .06):
            p.box((.06, .06, .13), (x * (l / 2 - .08), y, .065), "wood_dk", .006)
    block(p, (-l / 2, l / 2), (-w, -.01), (.12, .25), "zocalo_blue", .018)
    block(p, (-l / 2 + .01, l / 2 - .01), (-w + .008, -.17), (.25, .40), "wool_blue", .035)
    # Backrest in three cushions.
    for i in range(3):
        x = (i - 1) * (l / 3)
        p.box((l / 3 - .012, .15, .40), (x, -.095, .50), "zocalo_blue", .035, turn=Matrix.Rotation(math.radians(-7), 3, "X"))
    for x in (-1, 1):
        block(p, (x * l / 2 - .055, x * l / 2 + .055), (-w - .004, -.01), (.12, .54), "zocalo_blue", .030)
    # Pillow, flattened by nights of little sleep, and a kicked-back blanket.
    p.box((.34, .50, .12), (-l / 2 + .26, -.52, .455), "canvas", .040, turn=Matrix.Rotation(math.radians(8), 3, "Y"))
    n, rows = 9, []
    rng = random.Random(4)
    for i in range(n + 1):
        t = i / n
        x = -.16 + t * (l / 2 + .10)
        slip = .10 * (1 - t) ** 2
        lump = lambda k: rng.uniform(-.008, .022) + (.050 if i < 2 and k < 5 else 0)
        rows.append([(x + .03, -.19, .41 + lump(0)), (x, -.34, .418 + lump(1)), (x - .02, -.52, .420 + lump(2)), (x, -.70, .418 + lump(3)), (x, -w - .002 + slip * .2, .405 + lump(4)),
                     (x + .01, -w - .034, .29), (x - .01, -w - .044 - .012 * (i % 2), .13 + slip * .4)])
    sheet(p, rows, blanket)
    return p


def trunk_body():
    """Wooden chest with iron straps; the lid is a separate object."""
    w, d, h = .94, .50, .36
    p = Part()
    p.add(hollow(w, d, h - .03, .030, "wood_lt", "wood_dk", .008, top=True), Matrix.Translation((0, 0, .03)))
    for x in (-1, 1):
        for y in (-.05, -d + .05):
            p.box((.07, .07, .04), (x * (w / 2 - .06), y, .02), "wood_dk")
        block(p, (x * .30 - .025, x * .30 + .025), (-d - .006, -d + .010), (.03, h - .004), "iron", .003)
        block(p, (x * (w / 2 - .02) - .026, x * (w / 2 - .02) + .026), (-d - .007, -d + .03), (.03, .10), "iron", .004)
        rod(p, [(x * w / 2, -d / 2 - .07, .22), (x * (w / 2 + .035), -d / 2 - .06, .19), (x * (w / 2 + .035), -d / 2 + .06, .19), (x * w / 2, -d / 2 + .07, .22)], .009, "iron", 5)
    block(p, (-.045, .045), (-d - .010, -d + .010), (h - .11, h - .012), "chrome_dk", .005)
    return p


def trunk_lid():
    w, d, h = .94, .50, .36
    p = Part()
    arch = [(0, 0), (0, .055), (-.08, .115), (-.25, .140), (-.42, .115), (-d, .055), (-d, 0)]
    # A closed vault with a hollow underside.
    outer = [[(x, y, h + z + .002) for y, z in arch] for x in (-w / 2, w / 2)]
    p.loft(outer, "wood", caps=(True, True))
    p.bm.normal_update()
    under = p.cut([f for f in p.bm.faces if f.normal.z < -.9], [(-w / 2 + .03, -.03), (w / 2 - .03, -.03), (w / 2 - .03, -d + .03), (-w / 2 + .03, -d + .03)], "Z")
    moved, _ = p.sink(under, (0, 0, .05), "wood_dk")
    p.paint(moved, "wood_dk")
    for x in (-.30, .30):
        ring = lambda q, k: [(q, y * (1 + .012 * k) - (.006 * k if y == 0 else 0) * -1 * 0, h + .002 + z + (.006 if z > 0 else 0)) for y, z in arch]
        p.loft([ring(x - .025, 1), ring(x + .025, 1)], "iron")
    p.box((.075, .012, .085), (0, -d - .007, h + .010), "chrome_dk", .004)
    return p, (0, 0, h)


def picture(w, h, wood="wood_lt", paper="canvas"):
    """Framed picture in (u, v, n); the caller paints on n = .012."""
    p = Part()
    p.box((w, h, .010), (0, 0, .006), paper)
    k = .032
    for s in (-1, 1):
        p.box((k, h + k, .026), (s * w / 2, 0, .013), wood, .005)
        p.box((w - k, k, .026), (0, s * h / 2, .013), wood, .005)
    return p


def monserrate(w=.52, h=.36):
    """The hill everyone in Bogotá finds their way by."""
    p = picture(w, h, "wood", "wall_blue")
    m = Matrix.Translation((0, 0, .0115))
    a, b = w / 2 - .016, h / 2 - .016
    flat(p, m, [(-a, -b), (a, -b), (a, -.03), (.13, .015), (.045, .085), (-.045, .085), (-.12, .02), (-a, -.05)], "hill_a", .001)
    flat(p, m, [(-a, -b), (.02, -b), (-.04, -.02), (-.10, .005), (-a, -.05)], "hill_b", .002)
    flat(p, m, [(.05, -b), (a, -b), (a, -.05), (.14, -.02)], "hill_c", .002)
    flat(p, m, [(-.030, .083), (.030, .083), (.030, .108), (.010, .108), (.010, .130), (0, .142), (-.010, .130), (-.010, .108), (-.030, .108)], "plate", .002)
    flat(p, m, [(-a, -b), (a, -b), (a, -b + .045), (-a, -b + .030)], "tile_a", .003)
    return p


def sacred_heart(w=.30, h=.40):
    """Heart with rays in a gilded frame, as in any grandmother's room."""
    p = picture(w, h, "wall_ochre", "zocalo_blue")
    m = Matrix.Translation((0, .0, .0115))
    for i in range(12):
        a, t = math.tau * (i + .5) / 12, .10
        r0, r1 = .070, .132 if i % 2 else .112
        flat(p, m, [(r0 * math.cos(a - t), r0 * math.sin(a - t)), (r1 * math.cos(a), r1 * math.sin(a)), (r0 * math.cos(a + t), r0 * math.sin(a + t))], "yellow_lt", .001)
    flat(p, m, heart(0, -.010, .082), "canvas_red", .003)
    flat(p, m, [(-.026, .036), (.026, .036), (.016, .076), (0, .118), (-.014, .072)], "amber", .0045)
    flat(p, m, [(-.070, -.004), (.070, .010), (.070, .022), (-.070, .008)], "wood_dk", .0042)
    return p


def calendar():
    """Shop calendar with twenty-three days crossed out."""
    p = Part()
    p.box((.27, .44, .012), (0, 0, .006), "paper", .002)
    m = Matrix.Translation((0, 0, .0125))
    flat(p, m, [(-.125, .055), (.125, .055), (.125, .210), (-.125, .210)], "wall_blue", .0005)
    flat(p, m, [(-.125, .055), (.125, .055), (.125, .095), (.05, .150), (-.02, .125), (-.08, .165), (-.125, .120)], "hill_a", .001)
    flat(p, m, [(-.125, .055), (.125, .055), (.125, .085), (-.125, .075)], "cart_green", .0015)
    flat(p, m, round_points(.075, .180, .016, 8), "yellow_lt", .001)
    text(p, "TIENDA ROSA", .026, m @ Matrix.Translation((0, .030, 0)), "canvas_red", 1.4, lift=.0006)
    for i in range(31):
        c, r = i % 7, i // 7
        u, v, k = -.108 + c * .036, -.012 - r * .040, .011
        flat(p, m, [(u - .015, v - .017), (u + .015, v - .017), (u + .015, v + .017), (u - .015, v + .017)], "canvas" if c < 6 else "rosado", .0005)
        if i < 23:
            for s in (-1, 1):
                flat(p, m, [(u - k, v - s * k - .003), (u - k + .003, v - s * k - .003), (u + k, v + s * k), (u + k - .003, v + s * k + .003)], "bus_red", .0012 + .0004 * s)
    p.box((.27, .016, .018), (0, .220, .009), "canvas_red", .003)
    return p


def pinwheel():
    """Lucía's paper pinwheel; origin at the foot of its stick."""
    p = Part()
    rod(p, [(0, 0, 0), (0, 0, .40)], .007, "wood_lt", 6)
    hub = V((0, -.022, .385))
    for i, (front, back) in enumerate((("canvas_red", "rosado"), ("yellow_lt", "canvas"), ("wall_blue", "glass_lt"), ("lila", "plate"))):
        m = Matrix.Translation(hub) @ spin(90 * i + 14, "Y")
        # Each sail is half flat paper and half a corner folded to the hub.
        a, b, c, d = V((0, .008, 0)), V((.125, .008, 0)), V((.125, .000, .105)), V((.062, -.030, .062))
        p.face([m @ q for q in (a, b, c)], front)
        p.face([m @ q for q in (a, c, d)], back)
        p.face([m @ q for q in (V((.0, -.012, .004)), d, c)], front)
    p.lathe([(.013, -.022), (.016, -.014), (.010, .010)], 7, hub, "canvas_red", axis="Y")
    return p


def chiva():
    """Clay chiva, the painted country bus, as sold to every visitor."""
    p = Part()
    block(p, (-.15, .12), (-.050, .050), (.028, .052), "canvas_red", .004)
    block(p, (-.15, .06), (-.050, .050), (.052, .072), "yellow_lt")
    block(p, (.06, .15), (-.042, .042), (.040, .088), "canvas_red", .010)
    block(p, (.145, .156), (-.030, .030), (.045, .075), "steel", .003)
    for i in range(5):
        x = -.145 + i * .048
        block(p, (x - .004, x + .004), (-.050, .050), (.070, .128), ("wall_blue", "cart_green")[i % 2])
    for i in range(4):
        block(p, (-.135 + i * .048, -.107 + i * .048), (-.044, .044), (.070, .096), "wood")
    block(p, (-.156, .062), (-.056, .056), (.126, .138), "wall_blue", .003)
    for x, c, w in ((-.11, "leaf", .05), (-.05, "arepa", .045), (.005, "tile_c", .05)):
        block(p, (x - w / 2, x + w / 2), (-.035, .030), (.138, .162), c, .008)
    for x in (-.10, .09):
        for s in (-1, 1):
            p.lathe([(.026, -.007), (.026, .007)], 8, (x, s * .047, .026), "ink", axis="Y")
    return p


def television():
    """Heavy old set, dark since the power became a matter of luck."""
    p = Part()
    p.box((.50, .30, .40), (0, 0, .21), "plastic", .020, taper=(.98, .92))
    p.box((.44, .18, .30), (0, .20, .21), "ink", .030)
    look = frame((-.045, -.150, .22), (1, 0, 0), V((0, .038, 1)))
    p.add(Part(), None)
    screen = [(-.165, -.130), (.165, -.130), (.165, .130), (-.165, .130)]
    flat(p, look, [(u * 1.10, v * 1.12) for u, v in screen], "ink", .003)
    flat(p, look, screen, "glass", .0045)
    flat(p, look, [(-.10, -.130), (-.04, -.130), (.08, .130), (.02, .130)], "glass_lt", .0055)
    for z, r in ((.30, .022), (.235, .022), (.17, .012), (.13, .012)):
        p.lathe([(r, 0), (r * .8, .014), (0, .015)], 7, (.195, -.146, z), "chrome_dk", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    for s in (-1, 1):
        rod(p, [(s * .02, .02, .40), (s * .17, .04, .66)], .0035, "chrome", 4)
    p.box((.09, .06, .025), (0, .02, .405), "ink", .006)
    return p


def bookcase(w=1.16):
    """Low shelf unit against a wall."""
    d, h = .36, .62
    p = hollow(w, d, h, .028, "wood", "wood_dk", .009)
    block(p, (-w / 2 + .03, w / 2 - .03), (-d + .012, -.03), (.30, .322), "wood")
    block(p, (-.014, .014), (-d + .014, -.03), (.03, .60), "wood")
    rng = random.Random(11)
    for (x, end), z in (((-.54, -.12), .323), ((.04, .30), .029)):
        while x < end:
            t, tall = rng.uniform(.022, .042), rng.uniform(.17, .23)
            block(p, (x, x + t), (-d + .06, -d + .06 + rng.uniform(.13, .17)), (z, z + tall), rng.choice(["zocalo_red", "wool_blue", "wall_ochre", "zocalo_green", "canvas", "knit", "tile_c"]), .003)
            x += t + .002
    p.add(clay_pot(.075, .12), at(.42, -.18, .323))
    for i, c in enumerate(("wool_lt", "wool_red", "wool_blue")):
        block(p, (-.50 + .01 * i, -.14 - .012 * i), (-d + .05, -.06), (.030 + i * .062, .088 + i * .062), c, .018)
    p.lathe([(.075, 0), (.085, .03), (.060, .09), (.066, .10)], 9, (.20, -.18, .323), "plank_dk", colors=["plank", "plank_dk", "plank"])
    return p


def armchair():
    """Grandmother's armchair with a crocheted throw."""
    p = Part()
    w, d = .80, .74
    for x in (-1, 1):
        for y in (-1, 1):
            p.box((.05, .05, .11), (x * (w / 2 - .07), y * (d / 2 - .07), .055), "wood_dk", .006, taper=(1.3, 1.3))
        p.box((.15, d - .04, .44), (x * (w / 2 - .075), -.02, .33), "knit", .040)
    p.box((w - .06, d - .06, .20), (0, 0, .20), "knit_dk", .02)
    p.box((w - .31, d - .20, .15), (0, -.07, .365), "knit", .040)
    p.box((w - .10, .17, .64), (0, d / 2 - .10, .60), "knit", .045, turn=Matrix.Rotation(math.radians(-8), 3, "X"))
    # Throw over the back: cream crochet with a zigzag hem.
    m = Matrix.Translation((0, d / 2 - .10, .60)) @ spin(-8, "X")
    xs = [-.21 + .42 * i / 6 for i in range(7)]
    rows = [[(x, .092, .10) for x in xs], [(x, .092, .332) for x in xs], [(x, -.092, .332) for x in xs], [(x, -.094, .16) for x in xs], [(x, -.094, .02 - (.045 if i % 2 else 0)) for i, x in enumerate(xs)]]
    sheet(p, [[m @ V(q) for q in row] for row in rows[::-1]], lambda i, j: "canvas" if (i + j) % 2 else "wall_white_dk")
    return p


def ruana():
    """Ruana and hat on a row of pegs, with a black umbrella: Bogotá weather."""
    p = Part()
    p.box((.74, .075, .022), (0, 0, .011), "wood_lt", .006)
    for u in (-.28, 0, .28):
        rod(p, [(u, 0, .015), (u, .004, .070), (u, .028, .088)], .0095, "wood_dk", 6)
    stripes = ("wool", "wool_dk", "wool_lt", "wool_red", "wool_lt", "wool", "wool_blue", "wool", "wool_dk")
    n = len(stripes)
    rows = []
    for v, half, puff in ((-.03, .045, .050), (-.12, .130, .075), (-.36, .185, .080), (-.66, .215, .075), (-.80, .225, .070)):
        rows.append([(-.28 + half * (2 * j / n - 1), v - (.02 if v < -.7 and j % 2 else 0), puff + (.022 if j % 2 else -.012) * min(1, half * 6)) for j in range(n + 1)])
    sheet(p, rows[::-1], lambda i, j: stripes[j])
    side = lambda j: [[(r[j][0], r[j][1], r[j][2]) for r in rows], [(r[j][0], r[j][1], .003) for r in rows]]
    sheet(p, side(0), lambda i, j: "wool")
    sheet(p, side(-1), lambda i, j: "wool_dk")
    hat = Part()
    hat.lathe([(.165, 0), (.160, .012), (.090, .016), (.082, .038), (.074, .095), (.040, .105), (0, .100)], 12, (0, 0, 0), "felt", colors=["felt_lt", "felt", "wool_red", "felt", "felt", "felt_lt"], caps=(True, False))
    p.add(hat, Matrix.Translation((0, -.06, .035)))
    # Umbrella hooked by its handle.
    rod(p, [(.28, -.05, .045), (.255, .02, .062), (.28, .045, .062), (.305, .02, .062), (.305, -.12, .050)], .010, "wood", 6)
    p.lathe([(.012, 0), (.036, .05), (.030, .44), (.006, .50)], 7, (.305, -.12, .048), "ink", axis="Z", turn=Matrix.Rotation(math.pi / 2, 3, "X"), colors=["ink", "bag", "ink"])
    return p


def basket():
    """Laundry basket with folded clothes and the pegs nobody needs now."""
    p = Part()
    p.lathe([(.17, 0), (.21, .22), (.225, .22), (.225, .25), (.205, .25), (.17, .05)], 12, (0, 0, 0), "aguamarina")
    p.lathe([(.172, .05), (0, .05)], 12, (0, 0, 0), "glass", caps=(False, False))
    for i, (c, x, y) in enumerate((("wall_blue", -.03, .02), ("canvas", .03, -.02), ("rosado", -.01, .03))):
        p.box((.26, .20, .055), (x, y, .10 + i * .055), c, .018, turn=Matrix.Rotation(.35 * i, 3, "Z"))
    for i, (x, y) in enumerate(((.06, -.06), (.02, .06), (-.07, -.04))):
        p.box((.012, .075, .012), (x, y, .248), "plank_lt", turn=Matrix.Rotation(1.1 * i, 3, "Z"))
    return p


def rug():
    """Woven wool runner in the colours of a ruana."""
    p = Part()
    w, d = 1.50, .95
    bands = (("wool", .16), ("wool_lt", .05), ("wool_red", .12), ("wool_lt", .05), ("wool_blue", .09), ("wool", .16))
    bands = bands + bands[-2::-1]
    total, x = sum(b[1] for b in bands), -w / 2
    for color, share in bands:
        step = w * share / total
        quad(p, [(x, -d / 2, .009), (x + step, -d / 2, .009), (x + step, d / 2, .009), (x, d / 2, .009)], color, UP)
        for s in (-1, 1):
            quad(p, [(x, s * d / 2, 0), (x + step, s * d / 2, 0), (x + step, s * d / 2, .009), (x, s * d / 2, .009)], color, (0, s, 0))
        x += step
    for s in (-1, 1):
        for i in range(13):
            y = -d / 2 + d * (i + .5) / 13
            quad(p, [(s * w / 2, y - .022, .006), (s * w / 2, y + .022, .006), (s * (w / 2 + .055), y + .010, .001), (s * (w / 2 + .055), y - .010, .001)], "wool_lt", UP)
        quad(p, [(s * w / 2, -d / 2, 0), (s * w / 2, d / 2, 0), (s * w / 2, d / 2, .009), (s * w / 2, -d / 2, .009)], "wool", (s, 0, 0))
    return p


BED_AT = at(3.345, Y1 - .02)
TRUNK_AT = at(X1 - .16, 1.49, 0, -90)                       # room behind it for the lid
SHELF_AT = (-.18, NOOK, 1.22)                               # small shelf over the desk


def sofa(w=1.50, d=.74):
    """Two-seater of brown corduroy that has seen better days: one cushion has sunk, one arm
    is patched and a knitted square lies over the back. Its back is at y = 0."""
    p = Part()
    for x in (-1, 1):
        for y in (-.07, -d + .07):
            p.box((.055, .055, .10), (x * (w / 2 - .08), y, .05), "wood_dk", .006, taper=(1.25, 1.25))
    block(p, (-w / 2 + .04, w / 2 - .04), (-d + .02, -.02), (.09, .27), "wall_terra_dk", .020)
    for x in (-1, 1):
        block(p, sorted((x * w / 2, x * (w / 2 - .17))), (-d, -.01), (.09, .56), "wall_terra", .045)
    inner = w / 2 - .165
    for i, (sink, color) in enumerate(((.0, "wall_terra"), (.045, "wall_terra"))):
        xs = (-inner, -.005) if i == 0 else (.005, inner)
        block(p, xs, (-d - .012, -.17), (.255, .425 - sink), color, .040)
        p.box((inner - .01, .17, .46), ((xs[0] + xs[1]) / 2, -.115, .595 - sink * .4), color, .050, turn=Matrix.Rotation(math.radians(-9 - i * 2), 3, "X"))
    # The patch on the arm, sewn by somebody who is not used to sewing.
    m = frame((w / 2 - .085, -d - .0005, .36), (1, 0, 0), UP)
    flat(p, m, [(-.052, -.060), (.044, -.066), (.050, .052), (-.046, .062)], "wool_blue", .003)
    for i in range(4):
        for s in (-1, 1):
            flat(p, m, [(-.040 + i * .026, s * .058 - .010), (-.034 + i * .026, s * .058 - .010), (-.034 + i * .026, s * .058 + .010), (-.040 + i * .026, s * .058 + .010)], "canvas", .0045)
    # Knitted squares over the back and one cushion.
    q = Matrix.Translation((-.32, -.115, .60)) @ spin(-9, "X")
    xs = [-.24 + .48 * i / 6 for i in range(7)]
    rows = [[(x, .094, .02) for x in xs], [(x, .094, .243) for x in xs], [(x, -.094, .243) for x in xs], [(x, -.097, .10) for x in xs], [(x, -.097, -.05 - (.03 if i % 2 else 0)) for i, x in enumerate(xs)]]
    sheet(p, [[q @ V(c) for c in row] for row in rows[::-1]], lambda i, j: ("wall_ochre", "canvas", "aguamarina")[(i + j) % 3])
    p.box((.38, .13, .36), (.36, -.30, .565), "wall_ochre", .050, turn=(spin(-20, "X") @ spin(9, "Y")).to_3x3())
    return p


def parques(p, m, side=.30):
    """Board of parqués, the game of every Colombian family, with two colours in play."""
    k = side / 2
    p.box((side, side, .008), m @ V((0, 0, .004)), "wood", 0, turn=m.to_3x3())
    flat(p, m, [(-k + .008, -k + .008), (k - .008, -k + .008), (k - .008, k - .008), (-k + .008, k - .008)], "canvas", .0095)
    for i, c in enumerate(("canvas_red", "yellow_lt", "wall_blue", "cart_green")):
        sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i]
        a, b = sorted((sx * .046, sx * (k - .014))), sorted((sy * .046, sy * (k - .014)))
        flat(p, m, [(a[0], b[0]), (a[1], b[0]), (a[1], b[1]), (a[0], b[1])], c, .0105)
        flat(p, m, round_points(sx * .090, sy * .090, .026, 8), "canvas", .0115)
        flat(p, m, [(q.x, q.y) for q in (spin(90 * i) @ V(c2) for c2 in ((-.012, -.034, 0), (.012, -.034, 0), (.012, -k + .014, 0), (-.012, -k + .014, 0)))], c, .0105)
    flat(p, m, star(0, 0, .034, 4, .55, 45), "ink", .0115)
    for x, y, c in ((-.090, -.084, "canvas_red"), (-.010, -.095, "canvas_red"), (.030, .012, "canvas_red"), (.088, .094, "wall_blue"), (.098, .080, "wall_blue"), (.094, -.018, "wall_blue")):
        p.lathe([(.009, .010), (.006, .020), (.007, .026), (0, .030)], 6, m @ V((x, y, 0)), c, caps=(False, False))


def plant():
    """Snake plant in a clay pot; dust on some leaves, and still alive."""
    p = Part()
    p.add(clay_pot(.150, .25))
    p.lathe([(.090, .215), (0, .222)], 9, (0, 0, 0), "wood_dk", caps=(False, False))
    for i in range(7):
        a, tall, lean = i * 2.4, (.62, .48, .74, .40)[i % 4], .05 + .05 * (i % 3)
        out, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        base = out * (.018 + .006 * i) + V((0, 0, .21))
        ring = lambda t, half, thick: [base + out * lean * t * t * 1.6 + V((0, 0, tall * t)) + q for q in (-side * half, out * thick, side * half, -out * thick)]
        p.loft([ring(0, .020, .007), ring(.45, .031, .008), ring(.8, .024, .006), ring(1, .002, .002)], ("wall_green", "leaf_dk", "hill_b")[i % 3] if i != 5 else "wool_lt")
    return p


def crate_table():
    """The coffee table: a market crate with a plank top."""
    p = Part()
    p.add(crate(.60, .32, .34))
    for i in range(3):
        block(p, (-.33, .33), (-.18 + i * .121, -.18 + i * .121 + .117), (.34, .362), ("plank_lt", "plank", "plank_lt")[i], .004)
    return p


def shopping_list():
    """Everything is still on it."""
    p = Part()
    p.box((.16, .22, .004), (0, 0, .002), "paper")
    for i, word in enumerate(("ARROZ", "AGUA", "VELAS")):
        text(p, word, .024, Matrix.Translation((-.012, .075 - i * .045, 0)), "wool_blue", 1.2, lift=.005)
    flat(p, Matrix(), [(-.060, -.068), (.050, -.064), (.050, -.058), (-.060, -.062)], "bus_red", .005)
    p.box((.010, .125, .009), (.055, -.03, .009), "yellow", .002, turn=Matrix.Rotation(-.5, 3, "Z"))
    return p


def alarm_clock():
    p = Part()
    p.lathe([(.050, -.020), (.055, -.012), (.055, .016), (.048, .020)], 10, (0, 0, .062), "cart_green", axis="Y")
    flat(p, frame((0, -.021, .062), (1, 0, 0), UP), round_points(0, 0, .043, 10), "plate", .001)
    for a, r in ((2.4, .026), (.5, .034)):
        flat(p, frame((0, -.021, .062), (1, 0, 0), UP), [(.004 * math.sin(a), -.004 * math.cos(a)), (r * math.cos(a), r * math.sin(a)), (-.004 * math.sin(a), .004 * math.cos(a))], "ink", .002)
    for s in (-1, 1):
        p.lathe([(.020, 0), (.014, .014), (0, .018)], 6, (s * .030, 0, .110), "steel", caps=(True, False))
        p.box((.012, .012, .02), (s * .032, 0, .008), "steel")
    return p


def living():
    """Living and dining room, along the street windows."""
    p = Part()
    tx, ty = TABLE
    p.add(table(), at(tx, ty, 0, 90))
    p.add(thermos(), at(tx + .18, ty + .02, .75, 200))
    p.add(candle(.125, .024), at(*CANDLE, .75))
    p.add(mug(), at(tx - .20, ty - .30, .75, 140))
    p.add(shopping_list(), at(tx - .20, ty - .06, .7505, -82))
    # His chair and hers, pushed in.
    p.add(wooden_chair(), at(tx - .52, ty - .24, 0, 97))
    p.add(wooden_chair(.72, "canvas_red", "wall_ochre"), at(tx - .47, ty + .26, 0, 88))

    # The old set faces a sofa where nobody has sat for three weeks; the game is unfinished.
    p.add(bookcase(), at(X0, -1.66, 0, 90))
    p.add(television(), at(X0 + .20, -1.78, .62, 86))
    p.add(chiva(), at(X0 + .20, -1.26, .62, 70))
    p.add(rug(), at(-1.36, -1.72, 0, 92))
    p.add(sofa(), at(-.24, -1.76, 0, -90))
    top = at(-1.30, -1.72, 0, 90)
    p.add(crate_table(), top)
    parques(p, top @ Matrix.Translation((.10, .005, .3625)) @ spin(12))
    p.add(mug("canvas_red", "canvas"), top @ at(-.20, -.06, .362, 40))
    # Tight in the corner behind the sofa: nobody can land between the pot, the sofa and the wall.
    p.add(plant(), at(-.24 + .165, Y0 + .195, 0, 150))
    # Water, under the window where the light helps to count it.
    box = Part()
    box.add(crate(.50, .34, .28))
    for i in range(6):
        box.add(bottle(cap=("blue_wood_lt", "canvas_red", "plate")[i % 3]), at(-.155 + (i % 3) * .155, -.07 + (i // 3) * .14, .03))
    p.add(box, at(-1.54, Y0 + .22))
    p.add(demijohn(), at(-1.12, Y0 + .19))
    p.add(bucket("canvas_red", True, .135, .27), at(-2.00, Y0 + .26, 0, 30))
    p.add(plastic_chair(), at(X0 + .32, Y0 + .30, 0, 92))
    west, east, screen = face_of((X0, Y0), (X0, Y1)), face_of((LX, PN), (LX, Y0)), face_of((FREE[0], PS), (FREE[1], PS))
    p.add(monserrate(), west @ Matrix.Translation((-1.66 - Y0, 1.66, 0)))
    p.add(portrait(), screen @ Matrix.Translation(((FREE[1] - FREE[0]) / 2, 1.62, 0)))
    p.add(calendar(), east @ Matrix.Translation((1.50, 1.72, 0)))
    # Shelf over the table with the saints' candle and a jar of dry flowers.
    m = east @ Matrix.Translation((2.02, 1.50, 0))
    q = Part()
    block(q, (-.24, .24), (-.026, 0), (0, .15), "wood_lt", .006)
    for s in (-1, 1):
        q.prism([(0, 0), (.11, 0), (.11, -.020), (.02, -.10), (0, -.10)], .022, Matrix(((0, 0, 1, s * .17 - .011), (0, 1, 0, -.026), (1, 0, 0, 0), (0, 0, 0, 1))), "wood")
    p.add(q, m)
    up = m @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, .075), (0, 0, 0, 1)))
    p.add(candle(.09, .030, True, False), up @ at(-.12, 0))
    p.add(clay_pot(.055, .10), up @ at(.09, 0))
    for i in range(5):
        a = i * 1.35
        tip = V((.09 + .055 * math.cos(a), .055 * math.sin(a) * .6, .235 + .012 * (i % 3)))
        rod(p, [up @ V((.09, 0, .09)), up @ tip], .003, "wool", 3)
        p.lathe([(0, -.014), (.017, -.004), (.013, .010), (0, .015)], 6, up @ tip, ("wool_red", "wall_ochre_dk", "rosado")[i % 3], caps=(False, False))
    return p


def study():
    """Lucía's place for homework between the entrance and the bathroom, and the shelf where
    her pinwheel stands in a bottle."""
    p = Part()
    a, b, y = QX + .12, NX - .012, NOOK - .012
    block(p, (a, b), (y - .46, y), (.715, .745), "wood_lt", .007)
    for x in (a + .035, b - .035):
        for k in (y - .43, y - .035):
            p.box((.045, .045, .715), (x, k, .3575), "wood", .006)
    block(p, (a + .06, b - .06), (y - .445, y - .425), (.60, .715), "wood", .004)
    p.box((.05, .018, .018), ((a + b) / 2, y - .455, .66), "chrome_dk", .003)
    for i, (c, w, t) in enumerate((("zocalo_blue", .21, 4), ("canvas_red", .20, -5), ("leaf", .19, 9))):
        p.box((w, .27, .022), (b - .17, y - .17, .757 + i * .0225), c, .004, turn=Matrix.Rotation(math.radians(t), 3, "Z"))
    # The exercise book lies open where she left it: two lines written, the rest blank.
    m = at(a + .33, y - .27, .7455, 4)
    for s in (-1, 1):
        p.box((.135, .19, .008), m @ V((s * .068, 0, .005)), "paper", .002, turn=m.to_3x3())
        for i in range(6):
            v = .070 - i * .027
            flat(p, m, [(s * .068 - .054, v), (s * .068 + .054, v), (s * .068 + .054, v + .0025), (s * .068 - .054, v + .0025)], "glass_lt", .0098)
    for i, end in enumerate((.050, .022)):
        flat(p, m, [(-.120, .074 - i * .027), (-.068 + end, .074 - i * .027), (-.068 + end, .082 - i * .027), (-.120, .082 - i * .027)], "wool_blue", .0102)
    p.box((.009, .13, .009), m @ V((.030, -.045, .015)), "yellow", .002, turn=Matrix.Rotation(1.1, 3, "Z"))
    # Desk lamp with an elbow, off.
    p.lathe([(.062, 0), (.058, .016), (0, .022)], 9, (a + .09, y - .10, .745), "zocalo_green", caps=(True, False))
    rod(p, [(a + .09, y - .10, .76), (a + .075, y - .07, .93), (a + .16, y - .17, 1.06)], .009, "chrome", 5)
    p.lathe([(.020, .045), (.030, .030), (.062, -.030), (.052, -.030), (.0, .020)], 8, (a + .175, y - .185, 1.045), "zocalo_green", caps=(True, False))
    p.add(wooden_chair(.86, "plank", "wood"), at((a + b) / 2 - .02, y - .42, 0, 176))
    # Her timetable, five columns and a sun.
    p.add(timetable(), face_of((QX, NOOK), (NX, NOOK)) @ Matrix.Translation((.82, 1.42, 0)) @ spin(-1.5))
    x, y, z = SHELF_AT
    block(p, (x - .20, x + .20), (y - .16, y), (z - .026, z), "wood_lt", .006)
    for s in (-1, 1):
        p.prism([(0, 0), (.12, 0), (.12, -.025), (.025, -.12), (0, -.12)], .026, Matrix(((0, 0, 1, x + s * .13 - .013), (-1, 0, 0, y), (0, 1, 0, z - .026), (0, 0, 0, 1))), "wood")
    p.lathe([(.030, 0), (.034, .01), (.034, .09), (.016, .13), (.016, .165), (.019, .167), (.019, .175)], 8, (x - .07, y - .08, z), "leaf_dk", colors=["leaf_dk", "leaf_dk", "leaf_dk", "leaf", "leaf", "leaf_dk"], caps=(True, False))
    p.lathe([(.036, 0), (.030, .035), (.036, .06), (0, .058)], 8, (x + .11, y - .08, z), "rosado", caps=(True, False))
    return p


def timetable():
    """School timetable in (u, v, n)."""
    p = Part()
    p.box((.30, .22, .006), (0, 0, .003), "paper", .001)
    m = Matrix.Translation((0, 0, .006))
    text(p, "HORARIO", .026, m @ Matrix.Translation((-.03, .085, 0)), "zocalo_blue", 1.4, lift=.001)
    flat(p, m, round_points(.115, .085, .016, 7), "yellow_lt", .001)
    for i in range(5):
        for j in range(4):
            u, v = -.112 + i * .056, .040 - j * .036
            flat(p, m, [(u - .025, v - .015), (u + .025, v - .015), (u + .025, v + .015), (u - .025, v + .015)], ("rosado", "glass_lt", "yellow_lt", "aguamarina", "lila", "canvas")[(i * 2 + j * 3) % 6], .001)
    for s in (-1, 1):
        p.box((.05, .018, .002), (s * .135, .105, .007), "canvas", turn=Matrix.Rotation(-s * .7, 3, "Z"))
    return p


def father_corner():
    """The spare space, open to the passage: he sleeps where he can see her door."""
    p = Part()
    stripes = ("tile_c", "tile_c", "wool_lt", "tile_d", "wool_lt", "tile_c", "tile_c", "wool_lt", "tile_d")
    p.add(bed_frame(lambda i, j: stripes[i % 9] if j % 3 else ("wool" if stripes[i % 9] == "tile_c" else "tile_c")), BED_AT)
    p.add(trunk_body(), TRUNK_AT)
    # A crate for a bedside table: candle end, clock, and the lamp he takes on his rounds.
    x, y = RX0 + .205, Y1 - .20
    p.add(crate(.36, .34, .40), at(x, y))
    block(p, (x - .195, x + .195), (y - .18, y + .18), (.40, .418), "plank_lt", .004)
    p.add(candle(.05, .026, True, False), at(x - .10, y + .08, .418))
    p.add(alarm_clock(), at(x + .07, y + .01, .418, 14))
    # Grandmother's armchair, pulled up to the door where he spends the evenings.
    p.add(armchair(), at(3.93, .52, 0, -84))
    p.add(mug("wall_blue", "plate"), at(3.40, .84, 0, 30))
    p.add(rug(), at(2.90, 1.42, 0, 2))
    wall_w, wall_n = face_of((RX0, PF), (RX0, Y1)), face_of((RX0, Y1), (X1, Y1))
    p.add(ruana(), wall_w @ Matrix.Translation((1.16, 1.74, 0)))
    p.add(sacred_heart(), wall_n @ Matrix.Translation((.72, 1.66, 0)))
    # Small raincoat and boots, waiting beside his things.
    p.add(raincoat(), wall_w @ Matrix.Translation((.42, 1.16, 0)))
    for s in (-1, 1):
        p.add(boot(), at(RX0 + .125, PF + .42 + s * .062, 0, 90 + 4 * s))
    # His work shoes by the bed, side by side.
    for s in (-1, 1):
        q = Part()
        q.box((.082, .24, .020), (0, 0, .010), "shoe_sole", .003)
        q.loft([[(-.036, -.11, .02), (.036, -.11, .02), (.038, .11, .02), (-.038, .11, .02)], [(-.028, -.095, .052), (.028, -.095, .052), (.032, .105, .085), (-.032, .105, .085)]], "shoe")
        q.box((.046, .070, .012), (0, .055, .086), "ink")
        p.add(q, at(2.62 + s * .055, 2.02, 0, 176 + 5 * s))
    return p


CANDLE = (TABLE[0] - .06, TABLE[1] - .20)


def aloe():
    """Aloe hung head down on a red thread, for luck, in (u, v, n)."""
    p = Part()
    for i in range(7):
        a, long = math.radians(-138 + i * 16), (.24, .29, .26)[i % 3]
        across, away = V((-math.sin(a), math.cos(a), 0)), V((math.cos(a), math.sin(a), 0))
        ring = lambda t, half, thick: [V((0, .055, .024 + .016 * (i % 2))) + away * long * t + q for q in (-across * half, across * half, across * half * .4 + V((0, 0, thick)), -across * half * .4 + V((0, 0, thick)))]
        p.loft([ring(0, .019, .020), ring(.35, .024, .026), ring(1, .002, .003)], ("wall_green", "leaf", "wall_green_dk")[i % 3])
    p.lathe([(.024, 0), (.030, .012), (.030, .030), (.024, .042)], 7, (0, .035, .032), "canvas_red", turn=Matrix.Rotation(-math.pi / 2, 3, "X"))
    for s in (-1, 1):
        p.face([V(q) for q in ((s * .004, .050, .064), (s * .034, -.030, .068), (s * .016, -.034, .068))], "canvas_red")
    rod(p, [(0, .080, .030), (0, .165, .010)], .004, "canvas_red", 4)
    p.box((.014, .014, .016), (0, .165, .008), "iron")
    return p


def tranca():
    """Heavy bar for the front door."""
    p = Part()
    p.box((.075, .055, 1.25), (0, 0, .625), "wood", .010)
    for z in (.10, 1.15):
        p.box((.082, .062, .05), (0, 0, z), "iron", .004)
    return p


def portrait():
    """Three frames on one nail line; the middle one is gone, its pale mark is not."""
    p = Part()
    for u, c, d in ((-.36, "wall_ochre", "hill_a"), (.36, "wood_lt", "wall_terra")):
        q = picture(.22, .28, c, "wall_white_dk")
        m = Matrix.Translation((0, 0, .0115))
        if u < 0:
            flat(q, m, [(-.09, -.12), (.09, -.12), (.09, -.02), (-.09, -.05)], d, .001)
            flat(q, m, star(0, .03, .055, 8, .55), "yellow_lt", .001)
        else:
            flat(q, m, [(-.09, -.12), (.09, -.12), (.09, -.04), (-.09, -.04)], "cobble_a", .001)
            flat(q, m, [(-.07, -.04), (.07, -.04), (.07, .05), (-.07, .05)], d, .001)
            flat(q, m, [(-.085, .05), (.085, .05), (.055, .09), (-.055, .09)], "tile_b", .002)
            flat(q, m, [(-.015, -.04), (.025, -.04), (.025, .02), (-.015, .02)], "wood", .002)
        p.add(q, Matrix.Translation((u, 0, 0)))
    flat(p, Matrix(), [(-.13, -.16), (.13, -.16), (.13, .16), (-.13, .16)], "plate", .0025)
    p.box((.010, .010, .020), (0, .13, .010), "iron")
    return p


def raincoat():
    """A child's yellow raincoat on its peg, in (u, v, n)."""
    p = Part()
    p.box((.10, .06, .018), (0, 0, .009), "wood_lt", .005)
    rod(p, [(0, 0, .015), (0, .004, .060), (0, .022, .072)], .008, "wood_dk", 6)
    loops = []
    for v, a, b in ((.005, .030, .020), (-.045, .095, .035), (-.20, .115, .042), (-.45, .155, .050)):
        loops.append([(-a, v, .020), (-a * .6, v, .020 + b), (a * .6, v, .020 + b), (a, v, .020), (a * .5, v, .006), (-a * .5, v, .006)])
    p.loft(loops, "yellow_lt")
    for s in (-1, 1):
        p.loft([[(s * (.085 + x), v, n) for x, v, n in ((0, -.045, .020), (.03, -.060, .022), (.03, -.060, .050), (0, -.050, .052))],
                [(s * (.120 + x), v, n) for x, v, n in ((0, -.31, .018), (.045, -.300, .020), (.045, -.300, .052), (0, -.31, .054))]], "yellow_lt" if s > 0 else "yellow")
    p.loft([[(-.055, -.030, .030), (.055, -.030, .030), (.055, -.030, .066), (-.055, -.030, .066)], [(-.038, .030, .026), (.038, .030, .026), (.030, .024, .058), (-.030, .024, .058)]], "yellow")
    for v in (-.12, -.21, -.30):
        p.box((.016, .016, .010), (0, v, .066 + (-v) * .02), "canvas_red", .003)
    return p


def boot():
    p = Part()
    ring = lambda z, x, y0, y1: [(-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z)]
    p.loft([ring(0, .034, -.105, .050), ring(.045, .036, -.100, .052), ring(.075, .034, -.030, .050), ring(.180, .040, -.036, .052)], "canvas_red", colors=lambda i, j: "ink" if i == 0 and False else "canvas_red")
    p.box((.076, .162, .014), (0, -.027, .007), "canvas", .003)
    p.box((.066, .074, .004), (0, .008, .1805), "ink")
    return p


# -- bathroom -----------------------------------------------------------------
def tiled(p, runs, rows=(.35, .60, .85), colors=SEA, band=("wall_blue", "wall_ochre")):
    """Tiled walls: `runs` lists (from, to, openings). A band of lozenges at eye level of a
    child, grout lines below it."""
    for a, b, openings in runs:
        holes = [hole(a, b, o) for o in openings]
        m = wall(p, a, b, colors, holes, room=openings)
        trim(p, a, b, 0, .10, .014, "wall_blue", holes, .08)
        trim(p, a, b, LINE - .05, LINE + .05, .010, "plate", holes, .08)
        trim(p, a, b, CEIL - .06, CEIL, .024, "plate", holes)
        length = (V(b) - V(a)).length
        n = max(1, round(length / .13))
        for i in range(n):
            u = length * (i + .5) / n
            if not any(h[0] - .12 < u < h[1] + .12 and h[2] < LINE < h[3] for h in holes):
                flat(p, m, [(u - .042, LINE), (u, LINE - .036), (u + .042, LINE), (u, LINE + .036)], band[i % 2], .0115)
        for z in rows:
            spans, u = [], 0
            for h in holes:
                spans.append((u, h[0] - .09))
                u = h[1] + .09
            for lo, hi in (*spans, (u, length)):
                if hi - lo > .05:
                    flat(p, m, [(lo, z - .004), (hi, z - .004), (hi, z + .004), (lo, z + .004)], "plate", .002)


def chequer(p, x0, x1, y0, y1, colors, side=.20):
    nx, ny = round((x1 - x0) / side), round((y1 - y0) / side)
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            quad(p, [(a, c, 0), (b, c, 0), (b, d, 0), (a, d, 0)], colors[(i + j) % 2], UP)


def lavadero():
    """Concrete washing sink with its ribbed board, as in every Colombian flat: back at y = 0.
    The tank is full; that water is for everything but drinking."""
    p = Part()
    w, d, h = .62, .54, .86
    for x in (-1, 1):
        block(p, sorted((x * w / 2, x * (w / 2 - .09))), (-d + .05, 0), (0, h - .24), "wall_white_dk", .008)
    top = Part()
    top.box((w, d, .26), (0, -d / 2, h - .13), "stone_lt", .016)
    top.bm.normal_update()
    tank = top.cut([f for f in top.bm.faces if f.normal.z > .9], [(-.27, -.25), (.27, -.25), (.27, -.045), (-.27, -.045)], "Z")
    tank, _ = top.sink(tank, (0, 0, -.055), "stone")
    top.paint(tank, "glass_lt")
    top.bm.normal_update()
    board = top.cut([f for f in top.bm.faces if f.normal.z > .9 and f.calc_center_median().z > h - .02], [(-.25, -.50), (.25, -.50), (.25, -.285), (-.25, -.285)], "Z")
    board, _ = top.sink(board, (0, 0, -.060), "stone_dk")
    top.paint(board, "stone")
    p.add(top)
    for i in range(9):
        x = -.22 + i * .055
        p.sweep([(-.013, 0), (.013, 0), (0, .016)], [(x, -.492, h - .058), (x, -.293, h - .036)], "stone_lt")
    rod(p, [(0, -.002, 1.06), (0, -.075, 1.07), (0, -.115, 1.02)], .012, "chrome", 6)
    p.box((.075, .016, .016), (0, -.060, 1.095), "chrome_dk", .004)
    # Blue soap in one piece, a scrubbing brush.
    p.box((.105, .050, .042), (-.17, -.268, h + .021), "blue_wood_lt", .010)
    p.box((.12, .046, .020), (.18, -.268, h + .024), "wood_lt", .006)
    p.box((.11, .038, .014), (.18, -.268, h + .008), "canvas")
    return p


def washing_machine():
    """Top loader without a brand, idle since the power became a matter of luck; back at y = 0."""
    p = Part()
    w, d, h = .56, .56, .88
    for x in (-1, 1):
        for y in (-.07, -d + .07):
            p.lathe([(.025, 0), (.025, .04)], 6, (x * (w / 2 - .06), y, 0), "ink")
    block(p, (-w / 2, w / 2), (-d, -.02), (.035, h), "plate", .022)
    block(p, (-w / 2 + .012, w / 2 - .012), (-d + .012, -.02), (h - .002, h + .018), "bus_grey", .008)
    block(p, (-w / 2 + .05, w / 2 - .05), (-d + .035, -.18), (h + .016, h + .030), "plate", .008)
    block(p, (-.10, .10), (-d + .028, -d + .050), (h + .018, h + .036), "chrome", .004)
    block(p, (-w / 2 + .006, w / 2 - .006), (-.15, -.02), (h + .010, h + .15), "plate", .020)
    m = frame((0, -.1505, h + .085), (1, 0, 0), UP)
    flat(p, m, [(-.24, -.040), (.24, -.040), (.24, .040), (-.24, .040)], "zocalo_blue", .001)
    for x, r in ((-.16, .026), (-.075, .018), (.15, .030)):
        p.lathe([(r, 0), (r * .85, .022), (0, .023)], 8, m @ V((x, 0, .001)), "chrome", axis="Y", turn=Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    flat(p, m, [(0, -.012), (.07, -.012), (.07, .012), (0, .012)], "ink", .002)
    block(p, (-w / 2 + .03, w / 2 - .03), (-d - .003, -d + .004), (.10, .125), "bus_grey")
    # A stain of rust that runs down from the lid.
    flat(p, frame((0, -d - .0005, 0), (1, 0, 0), UP), [(.13, .84), (.19, .84), (.18, .66), (.165, .52), (.150, .70)], "adobe", .001)
    return p


def laundry():
    """Behind the folding doors: the machine, the lavadero, and shirts on a broomstick,
    because the line is gone."""
    p = Part()
    x0, x1, y0, y1 = LX0, NX, LY0, Y1
    chequer(p, x0, x1, y0, y1, ("canvas", "stone_lt"), .23)
    tiled(p, (((x1, y0), (x0, y0), []), ((x0, y0), (x0, y1), [ROPAS]), ((x0, y1), (x1, y1), []), ((x1, y1), (x1, y0), [])), (.35, .60, .85), ("plate", "wall_white"), ("wall_blue", "aguamarina"))
    ceiling(p, x0, x1, y0, y1, "canvas")
    p.add(lavadero(), at(x1, 2.075, 0, -90))
    p.add(washing_machine(), at(x1, 2.745, 0, -90))
    p.add(bucket("wall_blue", True, .125, .25), at(x1 - .26, 2.07, 0, 70))
    p.add(basket(), at(x1 - .355, 2.745, .911, 40) @ Matrix.Diagonal((.84, .84, .95, 1)))
    # Shelf with the detergent and an old iron.
    m = face_of((x1, y1), (x1, y0))
    a, b, z = .10, 1.28, 1.32
    q = Part()
    block(q, (a, b), (z - .026, z), (0, .20), "wood_lt", .006)
    for u in (a + .14, b - .14):
        q.prism([(0, 0), (.15, 0), (.15, -.025), (.025, -.13), (0, -.13)], .026, Matrix(((0, 0, 1, u - .013), (0, 1, 0, z - .026), (1, 0, 0, 0), (0, 0, 0, 1))), "wood")
    block(q, (a + .10, a + .27), (z, z + .23), (.05, .13), "wall_ochre", .008)
    block(q, (a + .10, a + .27), (z + .09, z + .16), (.128, .134), "canvas_red")
    block(q, (a + .33, a + .47), (z, z + .19), (.05, .12), "cart_green", .008)
    q.loft([[(a + .68, z, .05), (a + .90, z, .05), (a + .90, z, .15), (a + .72, z, .15)], [(a + .72, z + .055, .07), (a + .89, z + .055, .07), (a + .89, z + .055, .13), (a + .74, z + .055, .13)]], "steel")
    rod(q, [(a + .87, z + .05, .10), (a + .86, z + .115, .10), (a + .75, z + .115, .10), (a + .75, z + .05, .10)], .010, "ink", 5)
    p.add(q, m)
    # Broomstick between the walls, with two shirts of his and a small jumper.
    line = (x0 + x1) / 2 + .02
    rod(p, [(line, y0, 2.10), (line, y1, 2.10)], .013, "plank_lt", 6)
    for y, c, dk, k in ((2.02, "wall_blue", "wall_blue_dk", 1), (2.30, "wall_white", "wall_white_dk", 1), (2.66, "lila", "rosado", .62)):
        p.add(shirt(c, dk, k), at(line, y, 2.113))
    broom = Part()
    rod(broom, [(0, 0, .22), (0, 0, 1.42)], .012, "plank_lt", 6)
    broom.loft([[(-.03, -.022, .26), (.03, -.022, .26), (.03, .022, .26), (-.03, .022, .26)], [(-.07, -.030, .19), (.07, -.030, .19), (.07, .030, .19), (-.07, .030, .19)], [(-.13, -.034, 0), (.13, -.034, 0), (.13, .034, 0), (-.13, .034, 0)]], "wall_ochre", colors=lambda i, j: "canvas_red" if i == 0 else "wall_ochre")
    p.add(broom, at(x0 + .20, y1 - .145, 0, 0) @ spin(-3.5, "X"))
    return p


def shirt(color, dark, k=1.0):
    """Shirt on a hanger; it hangs across the stick, whose top is at the origin."""
    p = Part()
    rod(p, [(0, 0, -.045 * k), (0, 0, -.010), (0, .016, .006), (0, .030, -.010)], .0035, "steel", 4)
    rod(p, [(-.19 * k, 0, -.115 * k), (0, 0, -.045 * k), (.19 * k, 0, -.115 * k)], .006, "wood_lt", 4)
    ring = lambda x, t, z: [(-x * k, -t, z * k), (x * k, -t, z * k), (x * k, t, z * k), (-x * k, t, z * k)]
    p.loft([ring(.070, .020, -.055), ring(.205, .030, -.125), ring(.190, .040, -.34), ring(.205, .034, -.72)], color)
    for s in (-1, 1):
        p.loft([[(s * .165 * k, -.026, -.115 * k), (s * .215 * k, -.026, -.135 * k), (s * .215 * k, .026, -.135 * k), (s * .165 * k, .026, -.115 * k)],
                [(s * .205 * k, -.024, -.44 * k), (s * .270 * k, -.024, -.42 * k), (s * .270 * k, .024, -.42 * k), (s * .205 * k, .024, -.44 * k)]], dark)
    return p


def bathroom():
    """Basin and toilet along the laundry's wall, the shower across the end."""
    p = Part()
    x0, x1, y0, y1 = BX0, BX1, BY0, Y1
    chequer(p, x0, x1, y0, y1, ("wall_blue", "plate"), .195)
    tiled(p, (((x1, y0), (x0, y0), [BATH]), ((x0, y0), (x0, y1), []), ((x0, y1), (x1, y1), []), ((x1, y1), (x1, y0), [])))
    ceiling(p, x0, x1, y0, y1, "canvas")
    doorway(Part(), (None, p), "y", PF, BY0, BATH, rim=.08)          # the shell keeps the lining
    side = at(x0, 0, 0, 90)                                              # out of the laundry's wall

    # Toilet with its cistern.
    q = Part()
    q.box((.40, .17, .34), (0, -.10, .60), "plate", .020)
    q.box((.43, .20, .035), (0, -.105, .785), "plate", .010)
    q.box((.05, .02, .02), (-.12, -.195, .70), "chrome", .004)
    egg = lambda k, z, shift=0: [(.185 * k * math.sin(a), -.40 + shift - .235 * k * math.cos(a) * (1 if math.cos(a) > 0 else .72), z) for a in [math.tau * i / 10 for i in range(10)]]
    q.loft([egg(.62, 0, .06), egg(.60, .12, .06), egg(.98, .36), egg(1.0, .40)], "plate")
    q.loft([egg(1.03, .402), egg(1.03, .422), egg(.98, .430)], "canvas")
    q.box((.24, .16, .42), (0, -.15, .21), "plate", .015)
    p.add(q, side @ Matrix.Translation((2.00, 0, 0)) @ Matrix.Diagonal((.90, .76, .98, 1)))
    # Basin on a pedestal, tap, mirror and a shelf with two brushes.
    q = Part()
    q.loft([[(x * .11, -.17 + y * .09, 0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x * .075, -.16 + y * .07, .10) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(x * .085, -.16 + y * .08, .70) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]], "plate")
    top = Part()
    top.box((.46, .38, .13), (0, -.19, .775), "plate", .025)
    top.bm.normal_update()
    bowl = top.cut([f for f in top.bm.faces if f.normal.z > .9], [(-.16, -.30), (-.10, -.34), (.10, -.34), (.16, -.30), (.16, -.14), (.10, -.10), (-.10, -.10), (-.16, -.14)], "Z")
    bowl, _ = top.sink(bowl, (0, 0, -.09), "glass_lt")
    top.paint(bowl, "canvas")
    q.add(top)
    rod(q, [(0, -.055, .83), (0, -.055, .93), (0, -.13, .95), (0, -.15, .925)], .011, "chrome", 6)
    m = frame((0, 0, 1.52), (1, 0, 0), UP)
    glass = picture(.36, .48, "wall_blue", "glass_lt")
    for a, b in ((-.12, .045), (-.055, .016)):
        flat(glass, Matrix(), [(a, -.22), (a + b, -.22), (a + b + .15, .22), (a + .15, .22)], "chrome", .0125)
    q.add(glass, m)
    q.box((.34, .10, .016), (0, -.05, 1.20), "plate", .004)
    q.lathe([(.026, 0), (.030, .075), (.026, .075), (.024, .03)], 8, (-.09, -.055, 1.208), "aguamarina")
    for x, c, tall in ((-.10, "canvas_red", .15), (-.08, "lila", .12)):
        q.box((.009, .009, tall), (x, -.055, 1.23 + tall / 2), c, turn=Matrix.Rotation(.12 if x < -.09 else -.15, 3, "Y"))
        q.box((.014, .016, .028), (x + (.012 if x < -.09 else -.010), -.055, 1.225 + tall), "plate")
    p.add(q, side @ Matrix.Translation((1.485, 0, 0)) @ Matrix.Diagonal((.92, .74, 1, 1)))
    # Shower behind a low kerb: curtain, head, and the bucket that replaced it.
    k = 2.29
    block(p, (x0, x1), (k, k + .07), (0, .095), "wall_blue", .010)
    quad(p, [(x0, k + .07, .012), (x1, k + .07, .012), (x1, y1, .012), (x0, y1, .012)], "glass_lt", UP)
    p.lathe([(.035, 0), (.035, .004), (0, .005)], 8, (1.18, 2.74, .012), "steel_dk", caps=(False, False))
    rod(p, [(x0, k + .035, 2.05), (x1, k + .035, 2.05)], .010, "chrome", 6)
    n = 8
    rows = [[(x0 + .03 + .44 * j / n, k + .035 + (.026 if j % 2 else -.022) * (1 + .3 * i), (2.04, 1.2, .16)[i]) for j in range(n + 1)] for i in range(3)]
    sheet(p, rows[::-1], lambda i, j: "canvas" if j % 3 else "aguamarina")
    y = 2.76
    rod(p, [(x1, y, 1.98), (x1 - .14, y, 2.03), (x1 - .22, y, 1.96)], .012, "chrome", 6)
    p.lathe([(.022, .05), (.070, .015), (.070, 0), (0, 0)], 9, (x1 - .23, y, 1.91), "plate", caps=(True, False))
    for c in (y - .08, y + .08):
        p.lathe([(.028, 0), (.020, .03), (0, .032)], 7, (x1, c, 1.10), "chrome", axis="X", turn=Matrix.Rotation(math.pi, 3, "Z"), caps=(False, False))
    p.add(bucket("wall_blue"), at(1.42, 2.86, .012, 20))
    p.lathe([(0, 0), (.045, .012), (.062, .045), (.056, .045), (0, .02)], 9, (1.42, 2.86, .236), "wool", caps=(False, False))
    p.add(bucket("yellow", False, .120, .24), at(1.66, 2.60, .012, 100))
    # Towel on a rail over the cistern, paper within reach, a vent into the duct.
    m = face_of((x0, y0), (x0, y1))
    a = 2.00 - y0
    rod(p, [m @ V((a - .26, 1.44, .05)), m @ V((a + .26, 1.44, .05))], .009, "chrome", 5)
    for u in (a - .24, a + .24):
        rod(p, [m @ V((u, 1.44, .0)), m @ V((u, 1.44, .05))], .009, "chrome", 5)
    sheet(p, [[m @ V((a - .17 + .34 * j / 4, v, .064 + (.006 if j % 2 else 0))) for j in range(5)] for v in (.95, 1.00, 1.05, 1.45)], lambda i, j: "canvas" if i == 1 else "wall_terra")
    p.lathe([(.050, -.045), (.050, .045)], 9, m @ V((a + .235, .62, .062)), "plate", axis="Y")
    p.lathe([(.018, -.047), (.018, .047)], 6, m @ V((a + .235, .62, .062)), "wool", axis="Y")
    a = 2.70 - y0
    block_in = lambda us, vs, ns, c: p.add((lambda q: (block(q, us, vs, ns, c, .003), q)[1])(Part()), m)
    block_in((a - .14, a + .14), (2.26, 2.46), (0, .012), "plate")
    for i in range(4):
        block_in((a - .115, a + .115), (2.285 + i * .042, 2.312 + i * .042), (.012, .020), "stone")
    # A candle in a glass on the cistern is all the light there is.
    p.lathe([(.030, 0), (.034, .010), (.034, .085), (.030, .085), (.029, .045)], 8, (x0 + .10, 1.90, .786), "canvas_red", caps=(True, False))
    p.lathe([(.029, .045), (0, .046)], 8, (x0 + .10, 1.90, .786), "canvas", caps=(False, False))
    p.lathe([(0, .050), (.009, .062), (.007, .074), (0, .094)], 6, (x0 + .10, 1.90, .786), "lamp", slot=GLOW)
    rose(p, 1.20, 1.90)
    return p


# -- Lucía's room -------------------------------------------------------------
KID_BED = (X1 - .01, -1.45)


def rope(p, path, color="yellow_lt", r=.0115, steps=3):
    """Clothesline: a Catmull-Rom curve through the given points."""
    path = [V(q) for q in path]
    ends = [path[0] * 2 - path[1], *path, path[-1] * 2 - path[-2]]
    curve = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        for k in range(steps):
            t = k / steps
            curve.append((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    rod(p, curve + [path[-1]], r, color, 5)


def kite():
    """August kite with a tail of rags, in (u, v, n)."""
    p = Part()
    a, b, c, d, o = (0, .30), (.21, .06), (0, -.34), (-.21, .06), (0, .06)
    for (q, r), color in zip(((a, b), (b, c), (c, d), (d, a)), ("canvas_red", "wall_blue", "yellow_lt", "cart_green")):
        p.face([V((*k, .014 if k == o else .002)) for k in (o, r, q)], color)
    line = [(0, -.34), (.05, -.46), (-.03, -.58), (.05, -.70)]
    for q, r in zip(line, line[1:]):
        flat(p, Matrix(), [(q[0] - .004, q[1]), (r[0] - .004, r[1]), (r[0] + .004, r[1]), (q[0] + .004, q[1])], "ink", .003)
    for (x, y), color in zip(line[1:], ("canvas_red", "yellow_lt", "wall_blue")):
        for s in (-1, 1):
            flat(p, Matrix(), [(x, y), (x + s * .055, y + .026), (x + s * .055, y - .026)], color, .005)
    return p


def capybara():
    """Stuffed chigüiro."""
    p = Part()
    p.box((.20, .12, .12), (0, 0, .095), "wool", .035)
    p.box((.11, .10, .10), (.125, 0, .150), "wool", .025)
    p.box((.035, .080, .065), (.185, 0, .135), "wool_dk", .012)
    for s in (-1, 1):
        p.box((.020, .024, .026), (.095, s * .042, .205), "wool_dk", .005)
        p.box((.012, .008, .014), (.150, s * .051, .170), "ink")
        for x in (-.06, .06):
            p.box((.045, .045, .06), (x, s * .040, .030), "wool_dk", .010)
    p.box((.030, .106, .018), (.075, 0, .118), "canvas_red", .004)
    return p


def lucia_room():
    p = Part()
    rng = random.Random(5)
    x0, x1, y0, y1 = RX0, X1, Y0, PS
    boards(p, x0, x1, y0, y1, rng)
    ceiling(p, x0, x1, y0, y1)
    south, north, east, west = ((x1, y0), (x0, y0)), ((x0, y1), (x1, y1)), ((x1, y1), (x1, y0)), ((x0, y0), (x0, y1))
    for run, openings in ((south, [ROOM_WINDOW]), (north, [LUCIA]), (east, []), (west, [])):
        holes = [hole(*run, o) for o in openings]
        wall(p, *run, PINK, holes, room=(LUCIA, ROOM_WINDOW))
        dress(p, *run, holes, "plate", "lila")
    doorway(Part(), (p, None), "y", PS, PN, LUCIA, "wall_ochre_dk")   # the shell keeps the lining
    # Her curtains stay shut, day and night; tape across the glass behind them.
    a, b, c, d = ROOM_WINDOW
    mid = (a + b) / 2
    m = face_of(*south)
    u = lambda x: x1 - x
    glass = window(p, m, hole(*south, ROOM_WINDOW), 2)
    for lo, hi in ((a + .07, mid - .05), (mid + .05, b - .07)):
        tape(p, glass, [((u(hi), c + .07), (u(lo), d - .40)), ((u(lo), c + .07), (u(hi), d - .40))])
    rod(p, [m @ V((u(b + .14), 2.235, .085)), m @ V((u(a - .125), 2.235, .085))], .012, "plate", 6)
    for x in (a - .112, b + .12):
        block(p, (x - .012, x + .012), (y0, y0 + .10), (2.215, 2.255), "plate", .004)
    drape(p, m, (u(a - .10), u(mid - .035)), (2.225, .80), .085, ("lila", "lila", "rosado"), 13, .026, .05)
    drape(p, m, (u(b + .10), u(mid + .015)), (2.225, .80), .085, ("lila", "rosado", "lila"), 13, .026, .03)

    # Bed: turned posts, a crocheted blanket in squares and the clothesline.
    q = Part()
    w, l = .90, 1.86
    for x in (-1, 1):
        for y in (-.04, -w + .04):
            tall = .92 if x < 0 else .60
            q.box((.06, .06, tall), (x * (l / 2 - .03), y, tall / 2), "wood_lt", .010)
            q.lathe([(.020, 0), (.036, .020), (.030, .050), (0, .062)], 7, (x * (l / 2 - .03), y, tall), "wood_lt", caps=(True, False))
        block(q, (x * (l / 2 - .03) - .015, x * (l / 2 - .03) + .015), (-w + .06, -.06), (.36, .84 if x < 0 else .53), "wood", .008)
    for y in (-.05, -w + .05):
        block(q, (-l / 2 + .05, l / 2 - .05), (y - .016, y + .016), (.24, .35), "wood_lt", .006)
    block(q, (-l / 2 + .06, l / 2 - .06), (-w + .07, -.07), (.28, .46), "plate", .030)
    q.box((.32, .56, .11), (-l / 2 + .27, -w / 2, .50), "rosado", .040, turn=Matrix.Rotation(math.radians(9), 3, "Y"))
    n, side = 9, (.42, .28, .12)
    yarn = ("lila", "wall_ochre", "canvas_red", "aguamarina", "flower_pink", "leaf")
    rows = []
    for i in range(n + 1):
        x = -.34 + i * (l / 2 + .34 - .075) / n
        lift = lambda: rng.uniform(-.004, .008)
        rows.append([(x, -.070, .40), (x, -.11, .478 + lift())] + [(x, -.11 - (w - .22) * k / 5, .482 + lift()) for k in range(1, 5)] + [(x, -w + .11, .478 + lift()), (x, -w + .030, .42), (x, -w - .002, .29 + .02 * (i % 2)), (x, -w - .012, .17 + .02 * (i % 2))])
    sheet(q, rows, lambda i, j: yarn[(i * 2 + j * 3) % 6])
    # Each square has its own cream centre, a touch above the wool.
    for i in range(n):
        for j in range(len(rows[0]) - 1):
            corners = [V(rows[i][j]), V(rows[i][j + 1]), V(rows[i + 1][j + 1]), V(rows[i + 1][j])]
            c = sum(corners, V()) / 4
            normal = (corners[1] - corners[0]).cross(corners[2] - corners[0]).normalized()
            normal = normal if normal.dot(V((0, -.35, 1))) > 0 else -normal
            pts = [c + (k - c) * .52 + normal * .005 for k in corners]
            quad(q, pts, "canvas" if (i + j) % 2 else yarn[(i * 2 + j * 3 + 3) % 6], normal)
    # Her skipping rope, once the clothesline: wound on the foot post, a loop left
    # open on the blanket and the rest on the floor.
    px, py, r = l / 2 - .03, -w + .04, .046
    turns = [(px + r * math.cos(a), py + r * math.sin(a), .385 + .021 * a / math.tau) for a in [math.tau * i / 7 for i in range(29)]]
    rod(q, turns, .0125, "yellow_lt", 4)
    q.lathe([(0, -.034), (.030, -.014), (.030, .014), (0, .034)], 6, (px - .046, py - .040, .435), "yellow_lt", caps=(False, False))
    rope(q, [(px - .046, py - .040, .455), (px - .070, py + .02, .515), (px - .16, py + .16, .515), (px - .34, py + .24, .515), (px - .52, py + .18, .513), (px - .56, py + .34, .513), (px - .40, py + .44, .513), (px - .26, py + .34, .516), (px - .36, py + .20, .532), (px - .50, py + .30, .528)])
    rope(q, [(px - .050, py - .048, .425), (px - .060, py - .080, .30), (px - .070, py - .110, .08), (px - .12, py - .15, .014), (px - .30, py - .20, .013), (px - .44, py - .12, .013), (px - .38, py - .03, .013), (px - .22, py - .06, .024), (px - .20, py - .22, .024), (px - .38, py - .30, .013), (px - .60, py - .24, .013)])
    p.add(q, at(x1 - .02, KID_BED[1], 0, -90))
    p.add(capybara(), at(x1 - .42, KID_BED[1] + .74, .54, 220))
    p.add(toy_chest(), at(x1 - .02, y0 + .020, 0, 180))

    # The chair where he sits by her bed, with the book he reads aloud.
    p.add(wooden_chair(), at(x1 - 1.38, -1.52, 0, 84))
    q = Part()
    for s in (-1, 1):
        q.box((.13, .19, .016), (s * .064, 0, .014), "paper", .003, turn=Matrix.Rotation(s * .14, 3, "Y"))
        q.box((.138, .20, .006), (s * .066, 0, .004), "wall_blue", turn=Matrix.Rotation(s * .14, 3, "Y"))
    p.add(q, at(x1 - 1.38, -1.52, .474, 106))
    # Desk under the window with crayons in a jar; no new drawings.
    q = Part()
    block(q, (-.40, .40), (-.42, 0), (.53, .56), "wall_ochre", .008)
    for x in (-1, 1):
        for y in (-.04, -.38):
            q.box((.045, .045, .53), (x * .36, y, .265), "wood_lt", .006)
    block(q, (-.36, .36), (-.40, -.02), (.45, .53), "wall_ochre_dk")
    q.lathe([(.036, 0), (.040, .09), (.034, .09), (.033, .03)], 8, (.26, -.13, .56), "canvas_red")
    for i, c in enumerate(("wall_blue", "yellow", "cart_green", "lila", "flower_red")):
        a = math.tau * i / 5
        rod(q, [(.26 + .012 * math.cos(a), -.13 + .012 * math.sin(a), .58), (.26 + .034 * math.cos(a), -.13 + .034 * math.sin(a), .70)], .006, c, 5)
    for i in range(3):
        block(q, (-.33 + .01 * i, -.12), (-.30, -.10 - .012 * i), (.56 + i * .028, .586 + i * .028), ("zocalo_blue", "canvas_red", "leaf")[i], .004)
    p.add(q, at(mid, y0, 0, 180))
    p.add(wooden_chair(.72, "canvas_red", "wall_ochre"), at(mid - .10, y0 + .335, 0, -2))      # pushed in: nobody fits behind it
    # School pinafore on its hook, bag below; toys on a low shelf.
    m = face_of(*west)
    p.add(pinafore(), m @ Matrix.Translation((-.62 - y0, 1.58, 0)))
    q = hollow(.80, .28, .56, .024, "plate", "rosado", .008)
    block(q, (-.376, .376), (-.268, -.026), (.27, .29), "plate")
    q.lathe([(0, 0), (.065, .02), (.082, .075), (.065, .13), (0, .15)], 9, (-.22, -.14, .292), "canvas_red", caps=(False, False), colors=["canvas_red", "canvas", "wall_blue", "canvas_red"])
    for i, c in enumerate(("yellow_lt", "wall_blue", "canvas_red")):
        q.box((.085, .085, .085), (.05 + i * .10, -.15, .068 if i != 1 else .068), c, .008, turn=Matrix.Rotation(.2 * i, 3, "Z"))
    q.box((.085, .085, .085), (.10, -.15, .155), "cart_green", .008, turn=Matrix.Rotation(.5, 3, "Z"))
    for i in range(6):
        block(q, (.02 + i * .044, .058 + i * .044), (-.24, -.08), (.29, .29 + .17 + .02 * (i % 3)), ("lila", "yellow", "aguamarina", "flower_pink", "leaf", "zocalo_blue")[i], .003)
    spin_top = [(.004, 0), (.045, .045), (.045, .062), (.012, .075), (.010, .10)]
    q.lathe(spin_top, 8, (-.05, -.12, .565), "wall_ochre", colors=["wood", "canvas_red", "wall_ochre", "wood"])
    p.add(q, at(x0, y0 + .425, 0, 90))                                   # up to the window wall, no pocket beside the desk
    p.add(kite(), m @ Matrix.Translation((-1.62 - y0, 1.92, .012)) @ spin(24))
    q = Part()
    q.box((.27, .14, .34), (0, 0, .17), "zocalo_blue", .030)
    q.box((.21, .05, .16), (0, -.085, .11), "wall_blue", .015)
    q.box((.28, .15, .09), (0, -.004, .32), "zocalo_blue", .030)
    p.add(q, at(x0 + .16, -.62, 0, 92))
    # Round rag rug.
    for r, c, z in ((.62, "lila", .006), (.48, "canvas", .008), (.34, "flower_pink", .010), (.18, "canvas", .012)):
        p.lathe([(r, 0), (r - .008, z), (0, z)], 14, (mid - .02, -1.34, 0), c, caps=(False, False))
    # Paper stars on threads.
    for i, (dx, dy, z, c) in enumerate(((.0, .0, 1.98, "yellow_lt"), (.24, .14, 2.12, "flower_pink"), (-.20, .20, 2.05, "wall_blue"), (.12, -.24, 2.20, "lila"), (-.16, -.14, 2.24, "canvas_red"))):
        x, y = mid - .1 + dx, -1.2 + dy
        rod(p, [(x, y, z + .05), (x, y, CEIL)], .0022, "canvas", 3)
        s = star(0, 0, .072)
        tips = lambda off: [spin(40 * i) @ V((u, off, v)) + V((x, y, z)) for u, v in s]
        for off in (-.014, .014):
            c0 = p.bm.verts.new(spin(40 * i) @ V((0, off, 0)) + V((x, y, z)))
            ring = [p.bm.verts.new(q) for q in tips(0)]
            fan = [p.bm.faces.new((c0, ring[k], ring[(k + 1) % 10])) for k in range(10)]
            p.paint(fan, c)
    # Paper flowers along the wall by the bed.
    m = face_of(*east)
    for i in range(7):
        u, v = .45 + i * .30, 1.50 + .10 * math.sin(i * 1.7)
        flat(p, m, star(u, v, .075, 6, .55, 20 * i), ("flower_pink", "lila", "wall_ochre")[i % 3], .003)
        flat(p, m, round_points(u, v, .024, 6), "canvas", .005)
    return p


def toy_chest():
    """Painted chest as high as the bed. It fills the slot between the foot of the bed and the
    window wall, where a player who fell in could not get out. Its left end, seen from the
    window, is at x = 0 and its back at y = 0."""
    p = Part()
    w, d, h = .885, .368, .50
    block(p, (0, w), (-d, 0), (.03, h), "aguamarina", .014)
    block(p, (.03, w - .03), (-d + .03, -.02), (0, .03), "wood_dk", 0)
    block(p, (-.006, w + .010), (-d - .008, 0), (h, h + .045), "plate", .012)
    # The end that looks into the room: a handle and a star of hers.
    m = frame((w, -d / 2, 0), (0, 1, 0), UP)
    flat(p, m, star(0, .20, .085, 5, .5), "yellow_lt", .002)
    p.box((.012, .11, .022), (w + .006, -d / 2, .395), "chrome_dk", .004)
    # Folded blankets on the lid, up to the height of the mattress.
    for i, (color, k) in enumerate((("lila", 0), ("canvas", .03))):
        block(p, (.08 + k, w - .10 - k), (-d + .05, -.05), (h + .044 + i * .042, h + .088 + i * .042), color, .018)
    return p


def pinafore():
    """Pleated checked school pinafore over a hanger, in (u, v, n)."""
    p = Part()
    p.box((.10, .06, .018), (0, 0, .009), "wood_lt", .005)
    rod(p, [(0, 0, .015), (0, .004, .060), (0, .022, .072)], .008, "iron", 6)
    rod(p, [(-.155, -.095, .050), (0, -.030, .050), (.155, -.095, .050)], .008, "wood_lt", 5)
    rod(p, [(0, -.030, .050), (0, .008, .056)], .004, "steel", 4)
    # White blouse shoulders under the bib, then the bib and the skirt.
    p.loft([[(-.125, -.080, .030), (.125, -.080, .030), (.125, -.080, .070), (-.125, -.080, .070)], [(-.145, -.17, .022), (.145, -.17, .022), (.145, -.17, .078), (-.145, -.17, .078)], [(-.118, -.33, .024), (.118, -.33, .024), (.118, -.33, .074), (-.118, -.33, .074)]], "plate")
    for s in (-1, 1):
        p.loft([[(s * .118, -.082, .032), (s * .165, -.110, .032), (s * .165, -.110, .068), (s * .118, -.082, .068)], [(s * .140, -.215, .028), (s * .215, -.200, .028), (s * .215, -.200, .072), (s * .140, -.215, .072)]], "plate")
        p.sweep([(-.020, -.004), (.020, -.004), (.020, .004), (-.020, .004)], [(s * .070, -.20, .083), (s * .075, -.090, .078), (s * .072, -.070, .055)], "zocalo_blue", up=(0, 0, 1))
        p.face([V((s * a, b, .083)) for a, b in (((0, -.085), (.058, -.078), (.040, -.128)) if s > 0 else ((0, -.085), (.040, -.128), (.058, -.078)))], "plate")
    p.box((.17, .15, .012), (0, -.255, .083), "zocalo_blue", .004)
    p.box((.245, .034, .066), (0, -.335, .051), "wool_blue", .006)
    n = 12
    rows = []
    for k, (v, half) in enumerate(((-.350, .120), (-.46, .160), (-.58, .195), (-.70, .225))):
        rows.append([(-half + 2 * half * j / n, v, .056 + (.030 if j % 2 else .004)) for j in range(n + 1)])
    sheet(p, rows[::-1], lambda i, j: ("zocalo_blue", "wall_blue", "zocalo_blue")[i] if j % 4 else "canvas_red")
    sheet(p, [[(r[0][0], r[0][1], r[0][2]) for r in rows], [(r[0][0], r[0][1], .003) for r in rows]], lambda i, j: "wool_blue")
    sheet(p, [[(r[-1][0], r[-1][1], .003) for r in rows], [(r[-1][0], r[-1][1], r[-1][2]) for r in rows]], lambda i, j: "wool_blue")
    return p


# -- doors and story props ------------------------------------------------------
def knob(p, u, v, n, color="chrome", deep=1):
    """Round handle with its plate on one face of a leaf; `n` carries the side."""
    s = 1 if n > 0 else -1
    p.box((.055, .16, .008), (u, v, n + s * .003), "iron_lt" if color != "iron" else "iron", .003)
    p.lathe([(r, d * deep) for r, d in ((.011, 0), (.011, .026), (.029, .034), (.031, .050), (.020, .064), (0, .066))], 8, (u, v + .02, n + s * .005), color, turn=Matrix() .to_3x3() if s > 0 else Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    p.box((.010, .022, .004), (u, v - .045, n + s * .008), "ink")


def door_front():
    w, h, t = .984, 2.13, .050
    p = leaf(w, h, [(.17, .74), (.90, 1.36), (1.50, 2.00)], ("wood_dk", "wood", "wood_lt"), t, .115)
    f = t / 2
    knob(p, w - .062, 1.06, f)
    knob(p, w - .062, 1.06, -f)
    for s in (1, -1):
        p.lathe([(.022, 0), (.022, .008), (.012, .010), (.012, .006), (0, .006)], 8, (w / 2, 1.43, s * f), "chrome", turn=Matrix().to_3x3() if s > 0 else Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
        p.lathe([(.011, .0072), (0, .0072)], 8, (w / 2, 1.43, s * f), "ink", turn=Matrix().to_3x3() if s > 0 else Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
    # Inside: two bolts that run over the casing, a chain and a steel band.
    for z in (.61, 1.55):
        p.box((.20, .062, .010), (w - .125, z, f + .005), "iron", .003)
        rod(p, [(w - .235, z, f + .026), (w + .076, z, f + .026)], .0125, "chrome", 6)
        for u in (w - .19, w - .06):
            p.box((.026, .052, .036), (u, z, f + .020), "iron_lt", .004)
        rod(p, [(w - .125, z, f + .030), (w - .125, z - .008, f + .066)], .009, "chrome", 5)
    p.box((.09, .040, .010), (w - .085, 1.30, f + .005), "chrome_dk", .003)
    chain = [(w - .11, 1.30, f + .016), (w - .09, 1.255, f + .030), (w - .045, 1.235, f + .034), (w - .004, 1.27, f + .034)]
    rod(p, chain, .0065, "chrome", 5)
    # Hinges, and the number seen from the hallway.
    for z in (.25, 1.06, 1.88):
        p.box((.10, .070, .006), (.052, z, f + .002), "iron", .002)
        rod(p, [(.0, z - .045, f - .002), (.0, z + .045, f - .002)], .009, "iron", 6)
    q = Part()
    x, y = FRONT[1] - .008, Y1 + .005
    # Hinged on the side of the laundry, so that it opens away from the pantry.
    q.add(p, frame((x, y + f, .010), (1, 0, 0), UP) @ Matrix.Diagonal((-1, 1, 1, 1)))
    q.add(number("502"), frame((x - w / 2, y + t + .001, 1.73), (-1, 0, 0), UP))
    return q, (x, y, 0)


def door_lucia():
    w, h, t = .984, 2.10, .046
    p = leaf(w, h, [(.16, .66), (1.14, 1.96)], ("wall_ochre_dk", "wall_ochre", "yellow_lt"), t, .115)
    f = t / 2
    knob(p, w - .060, .99, f)
    knob(p, w - .060, .99, -f)
    # Hasp screwed to the outside, folded over the staple on the casing.
    p.box((.105, .066, .010), (w - .062, 1.24, f + .005), "iron", .003)
    for u in (w - .098, w - .040):
        for v in (1.22, 1.26):
            p.box((.011, .011, .005), (u, v, f + .011), "chrome")
    rod(p, [(w - .012, 1.208, f + .014), (w - .012, 1.272, f + .014)], .010, "iron_lt", 6)
    p.sweep([(-.027, -.004), (.027, -.004), (.027, .004), (-.027, .004)], [(w - .012, 1.24, f + .020), (w + .014, 1.24, f + .056), (w + .088, 1.24, f + .056)], "iron_lt", up=(0, 0, 1))
    # Stickers low on the broad rail, where a child reaches.
    m = Matrix.Translation((0, 0, f))
    for points, color, lift in (
            (star(.20, .93, .052), "canvas_red", .0015), (heart(.345, .80, .043), "flower_pink", .0015), (star(.50, .955, .047, 6, .55), "plate", .0015), (round_points(.50, .955, .016, 6), "canvas_red", .003),
            (round_points(.215, .765, .036, 10), "wall_blue", .0015), (round_points(.215, .765, .022, 10), "canvas", .003), (star(.640, .805, .050, 5, .5, 70), "lila", .0015), (heart(.775, .93, .036), "canvas_red", .0015),
            ([(.415, .735), (.452, .752), (.452, .700), (.415, .715)], "aguamarina", .0015), ([(.489, .752), (.526, .735), (.526, .715), (.489, .700)], "aguamarina", .0015), ([(.452, .748), (.489, .748), (.489, .704), (.452, .704)], "cart_green", .003),
            (star(.565, .880, .026), "yellow", .0015), (star(.70, .725, .028), "plate", .0015)):
        flat(p, m, points, color, lift)
    # Name board, made at school.
    q = Part()
    q.box((.50, .155, .016), (0, 0, .008), "plate", .006)
    x = -.165
    for char, color in zip("LUCIA", ("canvas_red", "wall_blue", "cart_green", "flower_pink", "lila")):
        text(q, char, .092, Matrix.Translation((x, -.008, .016)), color, 1.7, lift=.001)
        x += .088 if char not in "CI" else .066
    flat(q, Matrix.Translation((.095, .052, .016)), [(-.006, -.006), (.008, -.004), (.020, .014), (.006, .014)], "flower_pink", .001)
    rod(q, [(-.17, .075, .006), (0, .150, .004), (.17, .075, .006)], .003, "wool_dk", 4)
    p.add(q, Matrix.Translation((w / 2, 1.52, f + .001)) @ spin(-2.5))
    q = Part()
    q.add(p, frame((LUCIA[1] - .008, PN - .015 - f, .010), (-1, 0, 0), UP))
    return q, (LUCIA[1] - .008, PN - .015 - t, 0)


def door_bathroom():
    w, h, t = BATH[1] - BATH[0] - .016, 2.10, .044
    p = leaf(w, h, [(.16, .92), (1.06, 1.96)], ("wood_dk", "wood", "wood_lt"), t, .110)
    for s in (1, -1):
        knob(p, w - .058, 1.0, s * t / 2, deep=.5)                     # flat, the way past the toilet is narrow
    q = Part()
    q.add(p, frame((BATH[1] - .008, BY0 - .005 - t / 2, .010), (-1, 0, 0), UP))
    return q, (BATH[1] - .008, BY0 - .005, 0)


def door_ropas(side):
    """Louvred folding door of the laundry; `side` is -1 for the left half as one faces it from
    the hall. Returns the panel hinged on the jamb and the one that folds back over it. They
    fold inwards and stay out of the hall: 88 degrees the first, twice that and back the second."""
    w, h, t = (ROPAS[1] - ROPAS[0]) / 4 - .0045, 2.095, .028
    panel = Part()
    for x in ((0, .036), (w - .036, w)):
        block(panel, x, (0, h), (-t / 2, t / 2), "plate", .004)
    for z in ((0, .11), (.98, 1.05), (h - .07, h)):
        block(panel, (.036, w - .036), z, (-t / 2 + .002, t / 2 - .002), "plate", 0)
    for z0, z1, n in ((.11, .98, 6), (1.05, h - .07, 7)):
        pitch = (z1 - z0) / n
        for k in range(n):
            panel.box((w - .072, pitch * 1.10, .007), (w / 2, z0 + pitch * (k + .5), 0), "wall_white" if k % 4 else "wall_white_dk", 0, turn=Matrix.Rotation(math.radians(16 * side), 3, "X"))
    jamb, inside = (ROPAS[1] - .004 if side < 0 else ROPAS[0] + .004), LX0 - .004
    pieces = []
    for i in range(2):
        q = Part()
        q.add(panel, Matrix.Translation(((w + .003) * i, 0, 0)))
        if i:
            q.lathe([(.007, 0), (.007, .012), (.015, .018), (.013, .030), (0, .032)], 7, (2 * w - .022, 1.02, (t / 2) * -side), "chrome", turn=Matrix().to_3x3() if side < 0 else Matrix.Rotation(math.pi, 3, "X"), caps=(False, False))
        done = Part()
        done.add(q, frame((inside - t / 2, jamb, .010), (0, side, 0), UP))
        # The first turns on its inner face, the second on the face towards the hall.
        pieces.append((done, (inside, jamb, 0) if i == 0 else (inside - t, jamb + side * (w + .0015), 0)))
    return pieces


def padlock():
    """Hangs from its shackle; origin at the top of the bow."""
    p = Part()
    p.box((.034, .080, .068), (0, 0, -.074), "chrome", .009)
    p.box((.036, .070, .014), (0, 0, -.074), "chrome_dk", .002)
    rod(p, [(0, -.024, -.045), (0, -.024, -.014), (0, -.012, 0), (0, .012, 0), (0, .024, -.014), (0, .024, -.045)], .0080, "steel_dk", 6)
    p.box((.004, .010, .020), (-.018, 0, -.090), "ink")
    return p


def plate():
    """Rice, beans, an arepa and an egg, gone cold."""
    p = Part()
    p.lathe([(.075, 0), (.130, .018), (.136, .020), (.136, .025), (.126, .024), (.085, .009), (0, .008)], 14, (0, 0, 0), "plate", colors=["plate", "wall_blue", "wall_blue", "wall_blue", "plate", "plate"], caps=(True, False))
    p.lathe([(.056, .008), (.044, .034), (.020, .046), (0, .048)], 8, (-.032, .028, 0), "canvas", caps=(False, False))
    p.lathe([(.050, .008), (.040, .022), (0, .026)], 8, (.045, .034, 0), "tile_d", caps=(False, False))
    for i in range(6):
        a = math.tau * i / 6
        p.box((.017, .010, .010), (.045 + .022 * math.cos(a), .034 + .022 * math.sin(a), .026), "zocalo_red" if i % 2 else "tile_d", .003, turn=Matrix.Rotation(a, 3, "Z"))
    p.lathe([(.045, .010), (.048, .016), (.044, .026), (0, .027)], 9, (.030, -.050, 0), "arepa", caps=(False, False), colors=["arepa_dk", "arepa", "arepa"])
    for x, y in ((.018, -.040), (.044, -.060), (.030, -.068)):
        p.box((.014, .010, .003), (x, y, .0275), "arepa_dk")
    p.lathe([(.040, .010), (.036, .016), (0, .017)], 8, (-.052, -.046, 0), "plate", caps=(False, False))
    p.lathe([(.017, .016), (.012, .026), (0, .028)], 7, (-.052, -.046, 0), "yellow", caps=(False, False))
    # Spoon laid beside the food, clean.
    p.box((.012, .150, .005), (.150, -.02, .0265), "steel", .001, turn=Matrix.Rotation(.10, 3, "Z"))
    p.lathe([(0, 0), (.020, .003), (.022, .008), (0, .004)], 7, (.142, .064, .021), "steel", caps=(False, False))
    return p


# -- assembly -------------------------------------------------------------------
RADIO = (TABLE[0] - .04, TABLE[1] + .36, .75)
PLATE = (2.535, .46, 0)
DRAWING = (.03, -FRIDGE_SIZE[1] - .064, .915)

# name: (position, direction that its -Y axis takes)
EMPTIES = {
    "spawn_bed": ((3.10, 1.62, 0), (-.34, -.94, 0)),
    "use_alacena": ((-1.625, 2.635, 0), (-1, 0, 0)), "use_baul": ((X1 - 1.15, 1.49, 0), (1, 0, 0)), "use_radio": ((RADIO[0], RADIO[1] + .79, 0), (0, -1, 0)),
    "use_bed": ((3.345, Y1 - 1.40, 0), (0, 1, 0)), "use_drawing": ((-1.38, 1.925, 0), (-1, 0, 0)), "use_lucia_door": (((LUCIA[0] + LUCIA[1]) / 2, PN + .88, 0), (0, -1, 0)),
    "light_window": (((WINDOW[0] + WINDOW[1]) / 2, Y0 - .02, 1.75), (0, 1, 0)), "light_kitchen": ((-2.18, 1.18, 1.96), (0, -1, 0)), "light_candle": ((*CANDLE, .75 + .172), (0, 1, 0)),
    "light_passage": ((*PASSAGE_LAMP, CEIL - .17), (0, 1, 0)), "light_bathroom": ((BX0 + .12, 1.90, .89), (0, 1, 0)),
}
MOVING = ("door_front", "door_lucia", "door_bathroom", "door_ropas_l", "door_ropas_l_fold", "door_ropas_r", "door_ropas_r_fold", "alacena_door_l", "alacena_door_r", "baul_lid", "fridge_door", "plate", "drawing", "pinwheel", "radio", "padlock")
# Degrees about z that open each leaf; exported as the extra `open` of its node. The lid of the
# trunk turns about its own hinge, along y.
OPEN = {"door_front": 88, "door_lucia": 92, "door_bathroom": -90, "door_ropas_l": 88, "door_ropas_l_fold": -176, "door_ropas_r": -88, "door_ropas_r_fold": 176,
        "alacena_door_l": -88, "alacena_door_r": 88, "fridge_door": -100}
ROOMS = (("shell", shell), ("kitchen", kitchen), ("living", living), ("study", study), ("father_corner", father_corner), ("laundry", laundry), ("bathroom", bathroom), ("lucia_room", lucia_room))


def colours():
    """Add the extra swatches and letters, and build the atlas out of the way."""
    for name, value in EXTRA.items():
        if name not in kit.PALETTE:
            kit.PALETTE[name] = value
            kit.NAMES.append(name)
    assert len(kit.NAMES) <= kit.GRID ** 2
    kit.GLYPHS.update(GLYPHS)
    # The first use of the palette saves it to disk; the shared file stays as it is.
    keep = kit.MODELS
    with tempfile.TemporaryDirectory() as kit.MODELS:
        kit.materials()
    kit.MODELS = keep


def moved(piece, matrix, pivot):
    """Take a part and its hinge from furniture space into the room."""
    p = Part()
    p.add(piece, matrix)
    return p, tuple(matrix @ V(pivot))


def build():
    colours()
    root = kit.empty("apartamento")
    objects = [root]
    for name, make in ROOMS:
        objects.append(make().finish(name, root))

    door, pin, skin = fridge_door()
    on_door = FRIDGE_AT @ frame(DRAWING, (1, 0, 0), UP) @ spin(-2.5)
    pieces = {
        "door_front": door_front(), "door_lucia": door_lucia(), "door_bathroom": door_bathroom(), **dict(zip(("door_ropas_l", "door_ropas_l_fold", "door_ropas_r", "door_ropas_r_fold"), (*door_ropas(-1), *door_ropas(1)))),
        "alacena_door_l": moved(*(lambda d: (d[0], CUPBOARD_AT, d[1]))(cupboard_door(-1))), "alacena_door_r": moved(*(lambda d: (d[0], CUPBOARD_AT, d[1]))(cupboard_door(1))),
        "baul_lid": moved(*(lambda d: (d[0], TRUNK_AT, d[1]))(trunk_lid())), "fridge_door": moved(door, FRIDGE_AT, pin),
        "plate": moved(plate(), at(*PLATE, -30), (0, 0, 0)), "drawing": moved(drawing(), on_door, (0, 0, 0)),
        "pinwheel": moved(pinwheel(), Matrix.Translation((SHELF_AT[0] - .07, SHELF_AT[1] - .08, SHELF_AT[2] + .02)) @ spin(-10) @ spin(4, "Y"), (0, 0, 0)),
        "radio": moved(radio(), at(*RADIO, 176), (0, 0, 0)),
        "padlock": (moved(padlock(), spin(-90), (0, 0, 0))[0], None),
    }
    for name in MOVING:
        part, pivot = pieces[name]
        if pivot is None:
            obj = part.finish(name, root)
            obj.location = (LUCIA[0] - .045, PN + .059, 1.258)
        else:
            obj = part.finish(name, root, at=pivot)
        if name in OPEN:
            obj["open"] = OPEN[name]
        objects.append(obj)
    for name, (place, look) in EMPTIES.items():
        mark = kit.empty(name)
        mark.parent = root
        mark.empty_display_type, mark.empty_display_size = "ARROWS", .25
        mark.location = place
        mark.rotation_euler.z = math.atan2(look[1], look[0]) + math.pi / 2
        objects.append(mark)
    # The drawing travels with the fridge door it hangs on, a folding panel with its other half.
    for child, parent in (("drawing", "fridge_door"), ("door_ropas_l_fold", "door_ropas_l"), ("door_ropas_r_fold", "door_ropas_r")):
        child, parent = bpy.data.objects[child], bpy.data.objects[parent]
        child.parent = parent
        child.location = child.location - parent.location
    return objects


def export(name, objects):
    """Like the kit's, and with the extras that say how far a leaf opens."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    path = os.path.join(kit.MODELS, f"{name}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_extras=True)
    return path


# -- pictures -------------------------------------------------------------------
LENS = 18 / (math.tan(math.radians(34)) * 16 / 9)      # 68 degrees of vertical view at 16:9
EYE = 1.65
VIEWS = {
    "entrance": ((-1.24, 3.75, EYE), (-.95, -.6, 1.15)), "front": ((-1.24, 2.55, EYE), (-1.0, -1.2, 1.15)), "front_out": ((-1.20, .60, EYE), (-1.24, 3.1, 1.25)),
    "kitchen": ((-.85, .75, EYE), (-2.7, 1.45, 1.05)), "kitchen_n": ((-1.75, .75, EYE), (-2.35, 2.75, 1.05)), "kitchen_s": ((-1.70, 2.45, EYE), (-1.95, -.6, .95)), "bar": ((-1.75, -1.25, EYE), (-2.05, .60, 1.05)),
    "living_w": ((1.35, -.45, EYE), (-2.2, -2.0, .85)), "living_e": ((-1.95, -.62, EYE), (1.6, -2.1, .85)), "living_n": ((-1.95, -2.05, 1.60), (.6, .1, 1.10)), "table": ((.10, -.75, EYE), (1.5, -2.2, .90)), "sofa": ((-1.95, -.75, EYE), (-.55, -2.2, .60)),
    "passage": ((-1.00, .55, EYE), (3.2, .50, 1.05)), "passage_w": ((1.65, .55, EYE), (-2.4, .75, 1.10)), "nook": ((-.10, .30, EYE), (.02, 1.6, .95)), "laundry": ((-1.45, 2.20, EYE), (.2, 2.40, .95)),
    "corner": ((2.10, .60, EYE), (3.65, 2.45, .70)), "corner_w": ((3.45, 1.70, EYE), (1.95, .9, 1.05)), "corner_e": ((2.25, 2.05, EYE), (4.1, .55, .70)), "lucia_door": ((2.85, 1.65, EYE), (2.70, .05, 1.10)), "padlock": ((2.35, .62, 1.38), (2.18, .05, 1.20)),
    "room": ((2.62, -.42, EYE), (3.2, -2.6, .80)), "room_back": ((3.25, -2.10, EYE), (2.35, -.1, .95)), "room_w": ((3.30, -.75, EYE), (1.95, -1.7, .95)),
    "bathroom": ((1.40, 1.28, EYE), (1.0, 3.0, .75)), "bath_back": ((1.42, 2.70, EYE), (.95, 1.1, .95)), "fridge": ((-1.30, 1.90, 1.45), (-2.2, 1.92, 1.0)),
    "hero": ((-1.05, 1.12, 1.62), (.15, -2.60, 1.02)), "spawn": ((3.10, 1.62, EYE), (2.52, .05, 1.10)),
}


def lights(day=1.0):
    """Stand-ins for the game's lights, placed on the exported marks."""
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("street")
    world.use_nodes = True
    back = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    back.inputs[0].default_value = (*kit.linear("C4D3DE"), 1)
    back.inputs[1].default_value = 1.4 * day

    def lamp(kind, place, energy, color, **more):
        data = bpy.data.lights.new("lamp", kind)
        data.energy, data.color = energy, kit.linear(color)
        turn = more.pop("turn", None)
        for key, value in more.items():
            setattr(data, key, value)
        obj = bpy.data.objects.new("lamp", data)
        obj.location = place
        if turn:
            obj.rotation_euler = [math.radians(a) for a in turn]
        scene.collection.objects.link(obj)
        return obj

    mark = lambda name: bpy.data.objects[name].matrix_world.translation
    lamp("SUN", (0, 0, 5), 5.0 * day, "FFF1D8", angle=math.radians(2), turn=(-52, 0, 16)).rotation_euler = (V((.20, .74, -.62))).to_track_quat("-Z", "Y").to_euler()
    lamp("POINT", mark("light_kitchen") - V((0, 0, .02)), 34, "FFC98A", shadow_soft_size=.05)
    lamp("POINT", mark("light_candle") + V((0, 0, .02)), 9, "FF9E4A", shadow_soft_size=.03)
    lamp("POINT", mark("light_bathroom") + V((.02, 0, .03)), 7, "FF9E4A", shadow_soft_size=.03)
    return lamp


def evening(lamp):
    """The hour when the last of the day gets past the blanket: warm pools over the kitchen,
    the table and the father's corner, dark corners and a ceiling that stays in shadow."""
    for o in [o for o in bpy.context.scene.objects if o.type == "LIGHT"]:
        if o.data.type == "SUN":
            o.data.energy, o.data.color, o.data.angle = 9.0, kit.linear("FFE2B0"), math.radians(.8)
        else:
            o.data.energy = min(o.data.energy, 15)
    # Cold day behind the glass, and just enough of it bounced into the corners.
    made = [lamp("AREA", (x, Y0 + .10, 1.80), power, "A9C4E0", shape="RECTANGLE", size=wide, size_y=.9) for x, power, wide in ((-1.38, 16, 1.2), (1.05, 9, .7))]
    # What little day comes round the lilac curtains.
    made.append(lamp("AREA", (2.73, Y0 + .42, 1.55), 9, "B9C0E2", shape="RECTANGLE", size=1.2, size_y=1.1))
    for o in made:
        o.rotation_euler = V((0, 1, -.45)).to_track_quat("-Z", "Z").to_euler()
    made.append(lamp("AREA", (-.4, -1.4, 2.35), 7, "7F9CC4", shape="DISK", size=2.4))
    made.append(lamp("AREA", (-1.1, 2.2, 2.45), 3, "7F9CC4", shape="DISK", size=1.2))
    # One bulb still burns at the end of the passage, by Lucía's door.
    made.append(lamp("POINT", bpy.data.objects["light_passage"].matrix_world.translation - V((0, 0, .06)), 15, "FFC98A", shadow_soft_size=.10))
    for o in made:
        o.visible_camera = o.visible_glossy = False


def shoot(path, eye, target, lens=None, size=(1120, 630), samples=40):
    kit.shoot(path, eye, target, lens or LENS, size, samples)


def imported():
    """The delivered file, not the working scene."""
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, "apartamento.glb"))
    bpy.context.view_layer.update()


def plan(path, samples=64):
    """From above without the ceilings, turned like the plan it follows: street on top."""
    middle = V(((X0 + X1) / 2, (Y0 + Y1) / 2, 12))
    shoot(path, middle, middle - V((0, .0001, 12)), size=(16, 9), samples=1)
    scene, cam = bpy.context.scene, bpy.context.scene.camera
    cam.data.type, cam.data.ortho_scale, cam.data.clip_start = "ORTHO", X1 - X0 + .55, 12 - 2.40
    cam.rotation_euler = (0, 0, math.pi)
    scene.render.resolution_x, scene.render.resolution_y = 1400, 1180
    scene.cycles.samples = samples
    noon = bpy.data.objects.new("noon", bpy.data.lights.new("noon", "SUN"))
    noon.data.energy, noon.rotation_euler = 2.4, (math.radians(12), math.radians(-14), 0)
    scene.collection.objects.link(noon)
    kept = {o: o.location.z for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "POINT"}
    ceilings = [o for o in bpy.data.objects if o.type == "MESH" and o.name in dict(ROOMS)]
    # The sun comes in from above: what lies over the cut is hidden from it.
    cut = []
    for o in ceilings:
        for f in o.data.polygons:
            if all((o.matrix_world @ o.data.vertices[i].co).z > CEIL - .001 for i in f.vertices):
                cut.append((o, f.index))
    for o in {o for o, _ in cut}:
        bm = kit.bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        kit.bmesh.ops.delete(bm, geom=[bm.faces[i] for q, i in cut if q is o], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(noon)
    cam.data.type, cam.data.clip_start = "PERSP", .1


def look(folder, wanted):
    imported()
    evening(lights())
    for name in sorted(wanted, key=lambda n: n == "top"):
        path = os.path.join(folder, f"apto_{name}.png")
        if name == "top":
            plan(path, 32)
        else:
            shoot(path, *VIEWS[name], size=(960, 540), samples=24)
            bpy.context.scene.camera.data.clip_start = .05
        print("LOOK", path)


def preview():
    imported()
    evening(lights())
    shoot(os.path.join(kit.PREVIEWS, "apartamento.png"), *VIEWS["hero"], 20.5, (1920, 1080), 200)
    plan(os.path.join(kit.PREVIEWS, "apartamento_planta.png"), 96)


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
            if obj.type == "MESH":
                print("STATS %-16s %6d" % (obj.name, kit.stats([obj])[0]))
        kit.save_blend("apartamento")
        path = export("apartamento", objects)
        print("EXPORT", path, os.path.getsize(path))
