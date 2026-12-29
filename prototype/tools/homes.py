"""The houses with their rooms, as build_street.py and build_houses.py share them.

A house comes from art/models/casa_*_abierta.glb. What the street sees of it, the
front and the roof, is lit where it stands; the rooms are the same in all houses
of a kind. Everything is told by the names of the nodes, so that a new model only
needs both builders to run again.
"""
import math
from collections import deque

import bpy
import numpy as np
from mathutils import Vector

from bake import CELL, bring, samples

import casa_candelaria
import casas
import kit

KINDS = ("candelaria", "candelaria_b", "terracota", "blanca", "ocre", "verde")
FRONT = -2.6                     # wall towards the street
ROOM = FRONT + casa_candelaria.THICK       # its inner face: from here on the house's own grid answers
GROUND = .12                     # finished floor at the street door
BODY = 1.16                      # a crouched body
# What lies overturned in the way of the game's body, which is 3 cm wider than the model's.
ASIDE = {
    "verde": {"after_mess_1": ((.92, -.78), (-1.5, 0, 0))},
    # The stool lay in the only way behind the counter.
    "terracota": {"after_mess_0": ((1.25, -1.25), (-2.70, -.55, 0))},
    # The chair lay half in front of the bedroom door.
    "blanca": {"after_mess_1": ((.12, .79), (-.42, .10, 0))},
}
LEDGE = .08                      # what is no more than this up or down is still the same floor


def sizes(kind):
    """Half its width, the eaves and the upper floor, if it has one."""
    spec = casas.LAYOUTS.get(f"casa_{kind}")
    return (spec["W"], spec["TOP"], spec["FLOOR"]) if spec else (casa_candelaria.W, casa_candelaria.TOP, casa_candelaria.FLOOR)


def openings(kind):
    """What the front has, as (sort, x0, x1, z0, z1)."""
    if f"casa_{kind}" in casas.LAYOUTS:
        return casas.LAYOUTS[f"casa_{kind}"]["openings"]
    c = casa_candelaria
    return [("door", *c.DOOR), ("grille", *c.WINDOW), ("shutters", *c.UPPER), *(("french", *f) for f in c.FRENCH)]


def cut(obj, name, mine):
    """Moves the faces that `mine` picks into an object of their own."""
    other = obj.copy()
    other.data, other.name = obj.data.copy(), name
    bpy.context.scene.collection.objects.link(other)
    for each, wanted in ((obj, False), (other, True)):
        bm = kit.bmesh.new()
        bm.from_mesh(each.data)
        kit.bmesh.ops.delete(bm, geom=[f for f in bm.faces if mine(f) != wanted], context="FACES")
        bm.to_mesh(each.data)
        bm.free()
    return other


def push(obj, spot, by):
    """Moves what stands around a spot of the house. The papers on the floor stay."""
    bm = kit.bmesh.new()
    bm.from_mesh(obj.data)
    left, ground, moved = set(bm.verts), min(v.co.z for v in bm.verts), 0
    while left:
        todo, piece = [left.pop()], []
        while todo:
            v = todo.pop()
            piece.append(v)
            near = {e.other_vert(v) for e in v.link_edges} & left
            left -= near
            todo += near
        middle = sum((v.co for v in piece), Vector()) / len(piece)
        if max(v.co.z for v in piece) > ground + .03 and (middle.xy - Vector(spot)).length < .55:
            moved += len(piece)
            for v in piece:
                v.co += Vector(by)
    assert moved, f"nothing stands at {spot} in {obj.name}"
    bm.to_mesh(obj.data)
    bm.free()


def house(kind, matrix=None):
    """One of a kind, by the names of its nodes, with some pieces taken out: the
    `ceiling` under the roof and the `lining`, the inner side of the walls, belong to
    the rooms, and not every shop has the `sign` of the model."""
    parts = bring(f"casa_{kind}_abierta") if matrix is None else bring(f"casa_{kind}_abierta", matrix)
    wide, top, _ = sizes(kind)
    within = lambda v: abs(v.co.x) < wide - .19 and FRONT + .15 < v.co.y < -FRONT - .19 and v.co.z < top - .04
    parts["ceiling"] = cut(parts["roof"], "ceiling", lambda f: all(within(v) for v in f.verts))
    def is_lining(f):
        if min(v.co.y for v in f.verts) <= FRONT + .16:
            return False
        # The outer face of the side and back walls is the street's, with everything in
        # it: the bricks where plaster fell have sides too, and without them one sees
        # the sky around them.
        if min(abs(v.co.x) for v in f.verts) > wide - .12:
            return False
        return min(v.co.y for v in f.verts) <= -FRONT - .12
    parts["lining"] = cut(parts["front"], "lining", is_lining)
    for name, by in ASIDE.get(kind, {}).items():
        push(parts[name], *by)
    sign = casas.LAYOUTS.get(f"casa_{kind}", {}).get("sign")
    if sign:
        parts["sign"] = cut(parts["front"], "sign", board(*sign))
    return parts


def board(words, x, z):
    """Whether a face is part of the board that carries these words."""
    half = (.36 * len(words) + .30) / 2 + .02
    return lambda f: all(abs(v.co.x - x) < half and abs(v.co.z - z) < .29 and FRONT - .16 < v.co.y < FRONT + .025 for v in f.verts)


def moves(obj):
    """How a node of the model moves when somebody opens it, in the game's words."""
    if "open" in obj:
        return ["turn-y", round(math.radians(obj["open"]), 4)]
    return ["slide-y", round(obj["lift"], 4)] if "lift" in obj else None


# -- where one can go in it -------------------------------------------------------------
def rise_of(corners, floor):
    """The height of a step: the one that finds a tread at each of its multiples."""
    flat = np.ptp(corners[:, :, 2], axis=1) < 1e-3
    level = corners[flat, 0, 2]
    edges = corners[flat]
    area = np.abs(np.cross(edges[:, 1, :2] - edges[:, 0, :2], edges[:, 2, :2] - edges[:, 0, :2])) / 2
    best, found = 0, None
    for n in range(12, 20):
        rise = (floor - GROUND) / n
        least = min(area[np.abs(level - GROUND - rise * i) < .004].sum() for i in range(1, n))
        if least > best:
            best, found = least, rise
    if best < .15:
        raise SystemExit("No stairs found")
    return found


class Storeys:
    """Every place where feet can be, found by walking in from the street door:
    over a floor, and from one floor to the next only by the stairs."""
    BIN = .02

    def __init__(self, triangles, low, high, floor, start):
        self.low = low
        self.nx, self.ny = (round((high[k] - low[k]) / CELL) for k in (0, 1))
        self.floor = floor
        everything = np.concatenate([c for _, c in triangles])
        self.rise = rise_of(everything, floor) if floor else 0
        self.fill(everything)
        self.walk(start)

    def cells(self, p):
        ix, iy = (np.floor((p[:, k] - self.low[k]) / CELL).astype(int) for k in (0, 1))
        k = np.floor((p[:, 2] + .1) / self.BIN).astype(int)
        ok = (ix >= 0) & (iy >= 0) & (k >= 0) & (ix < self.nx) & (iy < self.ny) & (k < self.solid.shape[0])
        return k[ok], iy[ok], ix[ok], p[ok, 2]

    def fill(self, corners):
        shape = (math.ceil(((self.floor or GROUND) + 2.4) / self.BIN), self.ny, self.nx)
        self.solid, self.top = np.zeros(shape, bool), np.full(shape, -1.0)
        normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        up = normal[:, 2] > .8 * (np.linalg.norm(normal, axis=1) + 1e-12)
        for p in samples(corners, CELL * .5):
            k, iy, ix, _ = self.cells(p)
            self.solid[k, iy, ix] = True
        for p in samples(corners[up], CELL * .5):
            k, iy, ix, z = self.cells(p)
            np.maximum.at(self.top, (k, iy, ix), z)

    def tread(self, z):
        """Whether a height is one of the steps."""
        if not self.floor:
            return False
        n = (z - GROUND) / self.rise
        return abs(n - round(n)) * self.rise < .012 and .5 < n < (self.floor - GROUND) / self.rise - .5

    def walk(self, start):
        room = round(BODY / self.BIN)
        over = round(.30 / self.BIN)
        clear = np.zeros(self.solid.shape, bool)            # room for a crouched body on top of it
        count = np.cumsum(np.concatenate([np.zeros((1, self.ny, self.nx), int), self.solid.astype(int)]), 0)
        for k in range(self.solid.shape[0]):
            a, b = min(k + over, len(count) - 1), min(k + room, len(count) - 1)
            clear[k] = count[b] == count[a]
        ix, iy = (int((start[i] - self.low[i]) / CELL) for i in (0, 1))
        self.found = {}
        queue = deque([(iy, ix, GROUND)])
        while queue:
            y, x, z = queue.popleft()
            for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if not (0 <= v < self.ny and 0 <= u < self.nx):
                    continue
                column = self.top[:, v, u]
                far = self.rise + .012
                span = range(max(0, int((z - far + .1) / self.BIN)), min(len(column), int((z + far + .1) / self.BIN) + 1))
                best = max((column[k] for k in span if column[k] > -1 and clear[k, v, u] and (abs(column[k] - z) <= LEDGE or (abs(column[k] - z) <= far and (self.tread(column[k]) or self.tread(z))))), default=None)
                if best is None:
                    continue
                known = self.found.setdefault((v, u), [])
                if any(abs(best - other) < .05 for other in known):
                    continue
                known.append(float(best))
                queue.append((v, u, float(best)))

    def storey(self, upper):
        """Floor of one storey with its part of the stairs, where the steps are, and
        where there is nothing at all. Both know the stairs a little past the middle,
        where one takes over from the other."""
        middle = self.middle
        if upper is None:
            wanted = lambda z: True
        else:
            wanted = (lambda z: z > middle - .7) if upper else (lambda z: z < middle + .7)
        rest = self.floor if upper else GROUND
        floor = np.full((self.ny, self.nx), np.nan)
        steps = np.zeros(floor.shape, bool)
        doubt = []
        for (y, x), heights in self.found.items():
            mine = [z for z in heights if wanted(z)]
            if not mine:
                continue
            both = [z for z in mine if abs(z - middle) < .7] if self.floor else []
            if len(mine) > 1:
                doubt.append((round(self.low[0] + x * CELL, 2), round(self.low[1] + y * CELL, 2), [round(z, 2) for z in mine]))
            floor[y, x] = float(both[0] if both else min(mine, key=lambda z: abs(z - rest)))
            steps[y, x] = self.tread(floor[y, x])
        known = ~np.isnan(floor)
        full = np.where(known, floor, 0)
        # The floor goes on under the furniture and into the walls.
        have = known.copy()
        for _ in range(24):
            total, count = np.zeros(floor.shape), np.zeros(floor.shape)
            for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
                near = np.roll(have, s, a)
                total += np.roll(full, s, a) * near
                count += near
            fresh = ~have & (count > 0)
            full[fresh] = (total / np.maximum(count, 1))[fresh]
            have |= fresh
        full[~have] = rest
        around = grown(steps, 3)
        full = np.where(around, self.slope(full, have), full)
        nothing = np.ones(floor.shape, bool)
        for k in range(self.solid.shape[0]):
            z = k * self.BIN - .1
            nothing &= ~(self.solid[k] & (z > full - .3) & (z < full + .75))
        if doubt:
            print("  ONE ABOVE THE OTHER", len(doubt), "cells", *doubt[:: max(1, len(doubt) // 6)], flush=True)
        return full, around, nothing | ~have

    @staticmethod
    def slope(z, have):
        """Steps as the even slope through their middles: a mean over one tread."""
        share = np.array((.125, .25, .25, .25, .125))
        total, weight = np.zeros(z.shape), np.zeros(z.shape)
        for j in range(-2, 3):
            for i in range(-2, 3):
                near = np.roll(z, (j, i), (0, 1))
                w = share[j + 2] * share[i + 2] * (np.roll(have, (j, i), (0, 1)) & (np.abs(near - z) < .42))
                total += near * w
                weight += w
        return total / np.maximum(weight, 1e-6)

    @property
    def middle(self):
        return (GROUND + self.floor) / 2 if self.floor else 99

    def landing(self, room):
        """The spot on the upper floor nearest to the last step where, by the metres
        around every cell, somebody fits."""
        tops = [(y, x) for (y, x), heights in self.found.items() if any(self.tread(z) and z > self.floor - 1.5 * self.rise for z in heights)]
        y, x = np.mean(tops, 0)
        flat = [(math.hypot(v - y, u - x), v, u) for (v, u), heights in self.found.items() if room[v, u] > .3 and any(abs(z - self.floor) < .03 for z in heights)]
        _, v, u = min(flat)
        return self.low[0] + (u + .5) * CELL, self.low[1] + (v + .5) * CELL


def grown(area, by):
    for _ in range(by):
        area = area | np.roll(area, 1, 0) | np.roll(area, -1, 0) | np.roll(area, 1, 1) | np.roll(area, -1, 1)
    return area
