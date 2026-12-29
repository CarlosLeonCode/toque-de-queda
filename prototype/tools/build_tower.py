"""Bake the flats, the hallways and the way down to the street for the browser.

Opens art/models/apartamento.glb and torre.glb, which share their axes, and sets
them down behind the front that build_street.py puts at the west end: everything
this writes is in the street's own coordinates. Bakes five lights apart (day,
lamps, flames, the exit sign and the lift's own, so that the game can colour and
move each one) and writes public/level/tower.*. Nothing under art/ is modified.

Run: Blender --background --factory-startup --python tools/build_tower.py
"""
import math
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import numpy as np
from mathutils import Matrix, Vector

from planes import apart as unstick
from bake import CELL, PROJECT, Walk, arrays, bake, baked, border, bring, encode, neutral_materials, points_of, rows_of, scene, sky, split, write

import apartamento as flat
import kit
import torre

V = Vector
WEST = -16.6                     # as in build_street.py: the front of the entrance
# From the tower's axes to the street's: turned round, entrance on the facade,
# and the lobby two steps above the cobbles.
PLACE = Matrix.Translation((torre.EX, WEST + torre.FRONT, torre.FIRST - torre.GROUND)) @ Matrix.Rotation(math.pi, 4, "Z")
BACK = PLACE.inverted()

# Neighbours' flats that may not be modelled yet: until they are, their door stays
# shut and a dark box stands behind it.
NEIGHBOURS = {n: f"apto_{n}" for n in ("501", "503", "401") if os.path.exists(os.path.join(PROJECT, "art", "models", f"apto_{n}.glb"))}
SEALED = ["door_lucia", "fridge_door", "door_basuras", *(f"door_{n}" for n in ("501", "503", "401") if n not in NEIGHBOURS)]
# These bare what is behind them, so both of their poses are lit.
LIDS = ("alacena_door_l", "alacena_door_r", "baul_lid")
FOLDS = {f"door_ropas_{side}_fold": f"door_ropas_{side}" for side in "lr"}       # leaves hinged on another leaf
FOLDS |= {f"door_501_ropas_{side}_fold": f"door_501_ropas_{side}" for side in "lr"} if "501" in NEIGHBOURS else {}
FOLDS |= {f"door_ropas_{side}_503_fold": f"door_ropas_{side}_503" for side in "lr"} if "503" in NEIGHBOURS else {}
CUPBOARDS = {
    "501": ("door_501_nevera", "door_501_alacena_l", "door_501_alacena_r", "door_501_botiquin", *(f"door_501_armario_{k}" for k in range(1, 5))),
    "503": ("fridge_door_503", *(f"{piece}_door_{side}_503" for piece in ("alacena", "armario") for side in "lr")),
    "401": (),
}
# What the puzzles move: the leaves that hide something, and how far (in the tower's axes) the
# rest goes while the second pose is lit, so that nothing the player uncovers is dark.
HIDING = ("door_buzon", "door_aseo", "door_cucu")
AWAY = (0, 0, -60)
SHOWN = {
    "prop_cajon": (0, .30, 0), "prop_cucu": (0, -.11, 0),
    # Taken away for good: what they cover is lit without their shadow.
    **{name: AWAY for name in ("prop_cinta_401", "prop_candado_401", "prop_fusible_1", "prop_fusible_2", "prop_fusible_3")},
}
# Hung so high that nobody bumps into them: to walk by, they are part of the wall.
HIGH = ("door_501_alacena_l", "door_501_alacena_r", "door_501_botiquin")
LEAVES = [f"lift_door_{n}_{side}" for n in (0, 5) for side in "lr"]
BARING = (*LIDS, *HIDING, *FOLDS.values(), *FOLDS, *LEAVES, *(name for n in NEIGHBOURS for name in CUPBOARDS[n]))
# How far the family left some of them open, as a share of their way.
LEFT = {}
# What the game moves: the axis (Y up, in the street) and how far, in radians or metres.
MOVES = {
    **{f"lift_door_{n}_{side}": ("slide-x", by) for n in (0, 5) for side, by in (("l", .52), ("r", -.52))},
    "lift_cabin": ("slide-y", torre.GROUND),
}
FLAT = ("shell", "hull", "kitchen", "living", "study", "father_corner", "laundry", "bathroom", "door_lucia", "fridge_door", "drawing", "plate", "pinwheel", "radio", "padlock", "door_front", "door_bathroom", *LIDS, *(f"door_ropas_{side}{more}" for side in "lr" for more in ("", "_fold")))
# A solid may be this high and still be stepped over.
STEP, STAIR = .10, .25
# Loose pieces are drawn with the place they lie in, whatever their names say.
LOOSE = {"door_buzon": "lobby", "prop_llave_aseo": "lobby", "door_aseo": "stairs", "prop_fusibles": "stairs", "prop_tarjeta": "401", "door_401": "between", "hull_401": "between"}


def zone(name):
    """The stretch of the building that a piece is drawn and coloured with."""
    if name in FLAT:
        return "flat"
    if name in LOOSE:
        return LOOSE[name]
    if name.startswith(("prop_", "cucu_", "door_cucu")):
        return "between"
    for n in NEIGHBOURS:
        if n in name and name != f"door_{n}":
            return n
    if name.startswith(("lift_cabin", "digit_cabin")):
        return "cabin"
    if name.startswith("lift_door"):
        return "leaf"
    if name.startswith(("stairs", "stair_ends", "barricade", "number", "emergency")):
        return "stairs"
    if name.startswith(("hall_4", "hall_3", "hall_2", "stair_door_4", "stair_door_2")):
        return "between"
    return "lobby" if "lobby" in name or "entrance" in name or name.endswith("_0") else "shaft" if name == "shaft" else "hall"


# -- scene ------------------------------------------------------------------------
def gather():
    """Both models without Lucia's room: nothing of it may ever reach the game."""
    kit.reset()
    torre.start()
    parts = bring("apartamento", PLACE)
    bpy.data.objects.remove(parts.pop("lucia_room"))
    parts |= bring("torre", PLACE)
    for n, model in NEIGHBOURS.items():
        bpy.data.objects.remove(parts.pop(f"hull_{n}"))
        parts |= bring(model, PLACE)
    hang(parts)
    x0, x1, z0, z1 = flat.ROOM_WINDOW
    y = flat.Y0 - flat.STREET
    blind = bpy.data.meshes.new("blind")
    blind.from_pydata([PLACE @ V(p) for p in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))], [], [(0, 1, 2, 3)])
    scene().collection.objects.link(bpy.data.objects.new("blind", blind))
    peel(parts)
    digits(parts)
    recess(parts)
    neutral_materials()
    shader = next(n for n in bpy.data.materials["zp_glass"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Alpha"].default_value = 0          # daylight comes through
    bpy.context.view_layer.update()
    return parts


def hang(parts):
    """The models tell how far every leaf opens, and the lid of the trunk lifts its
    free edge. Leaves that hang on others have already found their place."""
    for name, obj in parts.items():
        if name.startswith(("prop_", "cucu_")):
            MOVES[name] = ("slide-x", 0)                       # the game moves, hides or turns them by itself
        if "open" in obj and name not in SEALED:
            MOVES[name] = ("turn-y", math.radians(obj["open"]))
            if "start" in obj:
                LEFT[name] = obj["start"] / obj["open"]
    lid = parts["baul_lid"]
    out = sum((lid.matrix_world @ V(corner)).x for corner in lid.bound_box) / 8 - lid.matrix_world.translation.x
    MOVES["baul_lid"] = ("turn-z", math.copysign(math.radians(82), out))
    missing = [name for name in (*(name for name in BARING if name not in LEAVES), "door_front") if name not in MOVES]
    if missing:
        raise SystemExit(f"No leaf called {missing}")
    print("HUNG", {name: round(math.degrees(by)) for name, (way, by) in MOVES.items() if way.startswith("turn")}, flush=True)


def without(obj, doomed):
    bm = kit.bmesh.new()
    bm.from_mesh(obj.data)
    kit.bmesh.ops.delete(bm, geom=[f for f in bm.faces if doomed(f)], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()


def peel(parts):
    """The dark box around the rooms becomes a piece of its own, in large faces:
    it only has to stop the sun, and to show where two walls do not quite meet."""
    shell = parts["shell"]
    points = np.array([v.co for v in shell.data.vertices])
    low, high = points.min(0), points.max(0)
    outside = {f.index for f in shell.data.polygons if any(all(abs(shell.data.vertices[v].co[k] - edge[k]) < 1e-4 for v in f.vertices) for k in range(3) for edge in (low, high))}
    hull = parts["hull"] = shell.copy()
    hull.data, hull.name = shell.data.copy(), "hull"
    scene().collection.objects.link(hull)
    for obj, mine in ((shell, False), (hull, True)):
        without(obj, lambda f: (f.index in outside) != mine)
    print("HULL", len(outside), "faces", flush=True)


def outlook(parts):
    """From where the street can be seen: the flats on that side, a piece of hallway
    while their doors are open, and the lobby as far as the foot of the stairs."""
    def around(name, beyond=0.0):
        corners = np.array([parts[name].matrix_world @ V(corner) for corner in parts[name].bound_box])
        return [*(corners.min(0) - (beyond, beyond, 0)), *(corners.max(0) + (beyond, beyond, 0))]
    z = PLACE.translation.z
    views = [(around("shell"), None), (around("lobby", 2), None)]
    a, b, _ = flat.FRONT
    fronts = [(a, b, "door_front")]
    if "501" in NEIGHBOURS:
        views.append((around("shell_501"), None))
        fronts.append((torre.EX - around("door_501")[3], torre.EX - around("door_501")[0], "door_501"))
    for a, b, door in fronts:
        x0, y0, x1, y1 = turned((a - 1.2, torre.HY0 - .3, b + 1.2, torre.HY1 + .1))
        views.append(((x0, y0, z, x1, y1, z + torre.CEIL), door))
    return [[boxed(box), door] for box, door in views]


def boxed(box):
    """A box of Blender's as one of the browser's."""
    u0, v0, w0, u1, v1, w1 = box
    return [round(float(v), 2) for v in (u0, w0, -v1, u1, w1, -v0)]


def rooms(parts):
    """The neighbours' flats, which are only drawn from inside or while their door
    is open."""
    found = {}
    for n in NEIGHBOURS:
        corners = np.array([parts[f"shell_{n}"].matrix_world @ V(corner) for corner in parts[f"shell_{n}"].bound_box])
        found[n] = [boxed([*corners.min(0), *corners.max(0)]), f"door_{n}"]
    return found


def recess(parts):
    """The edge of each landing and the riser of the step below it share a plane,
    where they would flicker. The edge goes back by less than one can see."""
    moved = 0
    for mesh in {o.data for name, o in parts.items() if name.startswith("stairs_")}:
        for face in mesh.polygons:
            at = [mesh.vertices[v].co for v in face.vertices]
            for y, back in ((torre.EDGE, -.0005), (torre.TURN, .0005)):
                if all(abs(v.y - y) < 1e-4 for v in at) and max(v.z for v in at) - min(v.z for v in at) > .29:
                    moved += 1
                    for v in at:
                        v.y += back
    if not moved:
        raise SystemExit("No landing edge found")


def digits(parts):
    """The storey numbers of the lift become loose digits, for the game to change."""
    a, b, top = torre.LIFT
    front = torre.face_of(*torre.NORTH) @ Matrix.Translation(((a + b) / 2 - torre.HX0 - .050, top + .21, .0326))
    c = torre.CABIN
    inside = Matrix.Translation((torre.CX, torre.CY, 0)) @ torre.face_of((c, c), (c, -c)) @ Matrix.Translation((c * 2 - .20, 1.28 + .305, .0172))
    led = kit.NAMES.index("led")
    for show, host, place, tall in (("hall", "hall_5", front, .085), ("lobby", "lobby", torre.level(torre.GROUND) @ front, .085), ("cabin", "lift_cabin", inside, .040)):
        obj = parts[host]
        uv = obj.data.uv_layers[0].data
        near = (BACK @ obj.matrix_world).inverted() @ place.translation
        gone = set()
        for face in obj.data.polygons:
            u, v = uv[face.loop_start].uv
            if int(u * kit.GRID) + int((1 - v) * kit.GRID) * kit.GRID == led and (face.center - near).length < tall * .6:
                gone.add(face.index)
        if not gone:
            raise SystemExit(f"No storey number found on {host}")
        without(obj, lambda f: f.index in gone)
        for n in range(1, 6):
            p = kit.Part()
            kit.text(p, str(n), tall, Matrix(), "led", 1.6, slot=kit.GLOW)
            name = f"digit_{show}_{n}"
            digit = parts[name] = p.finish(name)
            digit.matrix_world = PLACE @ place
    print("DIGITS", len([k for k in parts if k.startswith("digit")]), flush=True)


# -- light --------------------------------------------------------------------------
def lamp(kind, place, energy, look=None, **more):
    data = bpy.data.lights.new("lamp", kind)
    data.energy = energy
    for key, value in more.items():
        setattr(data, key, value)
    obj = bpy.data.objects.new("lamp", data)
    scene().collection.objects.link(obj)
    turn = V(look).to_track_quat("-Z", "Y").to_matrix().to_4x4() if look else Matrix()
    obj.matrix_world = PLACE @ Matrix.Translation(place) @ turn
    return obj


def mark(name):
    return BACK @ bpy.data.objects[name].matrix_world.translation


def panel(place, energy, look, width, height):
    return lamp("AREA", place, energy, look, shape="RECTANGLE", size=width, size_y=height)


def fill(x0, x1, y0, y1, energy):
    """What bounces between the walls of a room, from under its ceiling."""
    return lamp("AREA", ((x0 + x1) / 2, (y0 + y1) / 2, 2.35), energy, (0, 0, -1), shape="DISK", size=min(x1 - x0, y1 - y0) * .8)


def neighbours_day():
    """Their windows, and what bounces from wall to wall, as in their previews."""
    bounce = lambda x, y, power, size, z=0: lamp("AREA", (x, y, 2.38 + z), power, (0, 0, -1), shape="DISK", size=size)
    shining = []
    if "501" in NEIGHBOURS:
        shining += [panel(mark(f"light_501_{name}") + V((0, .14, .05)), power, (0, 1, -.45), wide, .9) for name, power, wide in (("window", 20, 1.1), ("window_table", 11, .7), ("window_alcoba", 12, .5))]
        shining += [bounce(*each) for each in ((9.3, -1.4, 9, 2.2), (10.1, 2.0, 4, 1.2), (5.9, .9, 6, 1.8))]
    if "503" in NEIGHBOURS:
        shining += [panel(mark(f"light_{name}_503") + V(look) * .05, power, (*look[:2], -.42), wide, 1.1) for name, look, power, wide in (
            ("living", (0, -1, 0), 44, 1.7), ("bedroom_1", (0, -1, 0), 26, 1.2), ("bedroom_2", (0, -1, 0), 26, 1.2), ("bedroom_3", (1, 0, 0), 26, 1.1))]
        shining += [bounce(*each) for each in ((3.7, 6.6, 15, 1.6), (3.7, 9.6, 7, 1.8), (.6, 8.0, 5, .9), (1.95, 6.1, 5, .5), (.5, 6.4, 6, .8), (-1.4, 10.0, 4, 1.4), (1.2, 10.0, 4, 1.2), (-1.5, 6.6, 3.5, 1.2), (-2.0, 7.9, 1.6, .7))]
    if "401" in NEIGHBOURS:                                   # one curtain, always drawn
        shining += [panel(mark("light_401_window") + V((0, .30, .10)), 13, (0, 1, -.35), 1.4, 1.0)]
        shining += [bounce(*each, -torre.STOREY) for each in ((10.0, -1.2, 6, 2.0), (10.0, 1.8, 5, 1.6))]
    return shining


def day():
    """Overcast sky through the planks and the glass of the entrance, and what
    comes in by the windows of the stairs and hallways."""
    sky(.9)
    a, b = flat.TABLE_WINDOW[:2]
    window = mark("light_window") + V((0, .12, .05))
    return [panel(window, 20, (0, 1, -.35), 1.2, .9), panel(V(((a + b) / 2, *window[1:])), 11, (0, 1, -.35), .7, .9),
            *neighbours_day(),
            fill(flat.X0, flat.LX, flat.Y0, flat.PS, 11), fill(flat.KX, flat.LX0, flat.PF, flat.Y1, 4), fill(flat.RX0, flat.X1, flat.PN, flat.Y1, 4),
            *(panel(mark(f"light_hall_{n}_window") - V((.10, 0, 0)), power, (-1, 0, -.12), 1.25, 1.2) for n, power in ((5, 34), (4, 24), (2, 42))),
            *(panel(mark(f"light_hall_{n}_niche") + V((.10, 0, 0)), 16, (1, 0, -.10), 1.1, 1.4) for n in (5, 4, 2)),
            *(panel(mark(f"light_stairs_{n}") - V((0, .12, 0)), 34, (0, -1, -.45), 1.1, .45) for n in range(2, 7)),
            panel(mark("light_lobby_door") + V((0, .06, 0)), 130, (0, 1, -.16), 3.1, 2.1)]


def lamps():
    """The bulbs of the flat, the tubes that still work and the emergency lights."""
    sky(0)
    return [lamp("POINT", mark("light_kitchen") - V((0, 0, .02)), 15, shadow_soft_size=.05), lamp("POINT", mark("light_passage") - V((0, 0, .06)), 13, shadow_soft_size=.10),
            *(panel(mark(name) - V((0, 0, .04)), power, (0, 0, -1), 1.0, .3) for name, power in (("light_hall_5", 26), ("light_hall_3", 12), ("light_lobby_desk", 34), ("light_lobby_lift", 16))),
            *(lamp("POINT", mark(f"light_501_{name}") - V((0, 0, .03)), power, shadow_soft_size=.08) for name, power in (("bar", 15), ("passage", 13), ("bathroom", 9), ("tocador", 9), ("alcoba", 11)) if "501" in NEIGHBOURS),
            *(lamp("POINT", mark("light_401") - V((0, 0, .05)), 14, shadow_soft_size=.08) for _ in range("401" in NEIGHBOURS)),
            *(lamp("POINT", mark(f"light_emergency_{n}") + V((0, .12, 0)), 9, shadow_soft_size=.08) for n in (5, 3, 1))]


def flames():
    """The candle on the table, the ones left for somebody, and a lantern."""
    sky(0)
    return [lamp("POINT", mark("light_candle") + V((0, 0, .02)), 15, shadow_soft_size=.03), lamp("POINT", mark("light_bathroom") + V((.02, 0, .03)), 7, shadow_soft_size=.03),
            lamp("POINT", mark("light_lantern_3") + V((-.02, .02, .06)), 19, shadow_soft_size=.05),
            *(lamp("POINT", mark(name), 5, shadow_soft_size=.04) for name in ("light_candles_4", "light_candles_3", "light_candle_3_west", "light_lobby_shrine", "light_lobby_candles"))]


def sign():
    sky(0)
    return [lamp("POINT", mark("light_exit_sign") - V((0, .12, .10)), 3, shadow_soft_size=.08)]


def lift():
    """The same cabin seen at both ends of its way."""
    sky(0)
    car = bpy.data.objects["lift_cabin"]
    other = bpy.data.objects.new("cabin_below", car.data)
    scene().collection.objects.link(other)
    other.matrix_world = Matrix.Translation((0, 0, torre.GROUND)) @ car.matrix_world
    top = V((torre.CX, torre.CY, 2.08))
    return [other, *(lamp("POINT", top + V((0, 0, z)), 16, shadow_soft_size=.12) for z in (0, torre.GROUND))]


LIGHTS = (day, lamps, flames, sign, lift)


def moved(name, share):
    """What a share of its way does to a piece, and to all that hangs on it. The
    game's vertical is Blender's Z, and its Z is Blender's -Y."""
    kind, by = MOVES[name]
    if kind == "slide-x":
        return Matrix.Translation((by * share, 0, 0))
    pin = Matrix.Translation(REST[name].translation)
    turn = pin @ Matrix.Rotation(by * share, 4, V((0, 0, 1)) if kind == "turn-y" else V((0, -1, 0))) @ pin.inverted()
    return moved(FOLDS[name], share) @ turn if name in FOLDS else turn


def pose(share):
    """Lids, cupboards, folding doors and lift doors, shut or open. The doors that
    the family left ajar stay so: light comes through them."""
    for name in {*BARING, *LEFT}:
        bpy.data.objects[name].matrix_world = moved(name, share if name in BARING else LEFT[name]) @ REST[name]
    for name, way in SHOWN.items():
        bpy.data.objects[name].matrix_world = Matrix.Translation(PLACE.to_3x3() @ V(way) * share) @ REST[name]
    # The letter lies where the drawer brings it: before that it is nowhere.
    bpy.data.objects["prop_carta"].matrix_world = Matrix.Translation(V(AWAY) * (1 - share)) @ REST["prop_carta"]
    bpy.context.view_layer.update()


def shut():
    for name, matrix in REST.items():
        bpy.data.objects[name].matrix_world = matrix
    bpy.context.view_layer.update()


REST = {}


# -- where a body fits ----------------------------------------------------------------
SEAM = torre.EDGE - torre.RUN / 2                 # where the slope through the middle of the steps begins
WELL = sum(torre.WELL) / 2
DOOR = torre.FRONT + .10                          # the leaves of the entrance: here the street's grid takes over
STOREYS = {5: 0, 4: -torre.STOREY, 3: -2 * torre.STOREY, 2: -3 * torre.STOREY, 1: torre.GROUND}
UNIT = torre.RISE / torre.RUN * CELL / 3          # a slope is a whole number of these from cell to cell


def slope(y):
    return np.clip((y - SEAM) * torre.RISE / torre.RUN, 0, torre.STOREY / 2)


def storey(n):
    """Floor of a storey, and the first steps of the flights that leave it."""
    z = STOREYS[n]
    steps = lambda y: np.select([y > torre.FRONT, y > torre.FRONT - .76, y > torre.FRONT - 1.10], [0, 0, -.16], -.32)
    return lambda x, y: z + (steps(y) if n == 1 else 0) + np.where(x > WELL, -slope(y) if n > 1 else 0, slope(y))


def flight(n):
    """From storey n down to the next: one flight on each side of the well."""
    z = STOREYS[n]
    return lambda x, y: z + np.where(x > WELL, -slope(y), slope(y) - torre.STOREY)


# Both ways from a landing: up, and down.
UP, DOWN = (torre.SX0 + torre.WELL[0]) / 2, (torre.WELL[1] + torre.SX1) / 2


def grids():
    """Name, floor, the rectangle it answers for with how much further it goes to
    each side of y, and where one can stand, by the marks of the models."""
    past, west, east = 1.2, flat.X0 - .4, torre.HX1 + .3
    x0, x1, y0, y1 = torre.HX0 - torre.NICHE[2] - .2, torre.HX1 + .3, torre.HY0 - .31, torre.EDGE
    # Behind the hallway, beside the stairs. Of two that answer for a spot at the
    # same height, the first one does.
    if "503" in NEIGHBOURS:
        yield "503", lambda x, y: np.zeros_like(x), (-3.0, torre.HY1 + .06, 5.25, 12.25), (past, 0), [mark("use_fridge_503"), mark("use_armario_503")]
    yield "5", storey(5), (west, flat.Y0 - .5, east, y1), (0, past), [mark("spawn_hall_5")]
    for n in (4, 3, 2):
        # The one of storey 4 goes on into 401.
        yield str(n), storey(n), (x0, flat.Y0 - .5 if n == 4 and "401" in NEIGHBOURS else y0, x1, y1), (0, past), [V((UP, y1 - .5, 0)), V((DOWN, y1 + .3, 0))]
    yield "1", storey(1), (torre.LX0 - .35, DOOR, torre.LX1 + .35, y1), (2.1, past), [mark("exit_street")]
    for n in (5, 4, 3, 2):
        yield f"{n}-{n - 1}", flight(n), (torre.SX0 - .28, y1, torre.SX1 + .3, torre.SY1 + .3), (past, 0), [V((UP, y1 + .8, 0)), V((DOWN, y1 + .8, 0))]


def turned(rect):
    """A rectangle of the tower's plan, in the street's."""
    a, b = PLACE @ V((rect[0], rect[1], 0)), PLACE @ V((rect[2], rect[3], 0))
    return min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y)


def walks(triangles, picture=None):
    """A grid per storey and per flight. Doors that open are left to the game."""
    solid = [(name, corners) for name, corners in triangles if (name not in MOVES or name in (*LIDS, *HIGH) or name == "lift_cabin") and not name.startswith("digit")]
    below = next(corners for name, corners in solid if name == "lift_cabin") + np.array([0, 0, torre.GROUND])
    solid.append(("cabin_below", below.astype(np.float32)))
    # Lucia's plate leaves no room to walk around it: he steps over, as over shoes.
    step = lambda name: STAIR if name.startswith(("stairs", "entrance")) else STEP
    layers, about = [], []
    for name, floor, own, (south, north), starts in grids():
        x0, y0, x1, y1 = turned((own[0], own[1] - south, own[2], own[3] + north))
        low, high = V([math.floor(v / CELL) * CELL for v in (x0, y0)]), V([math.ceil(v / CELL) * CELL for v in (x1, y1)])
        base = STOREYS[int(name[0])] - (torre.STOREY if "-" in name else 0) - torre.GROUND + torre.FIRST - 36 * UNIT
        there = lambda x, y: floor(torre.EX - x, WEST + torre.FRONT - y) - torre.GROUND + torre.FIRST
        # Nobody goes past what the next grid answers for.
        shut = [(-9, torre.EDGE + .95, 20, 20)] if "-" not in name else [(-9, -9, 20, torre.EDGE - .95), (WELL - .08, -9, WELL + .08, SEAM - .1)]
        if name == "503":
            shut = [(-9, -9, 20, torre.HY1 - .9), (-9, -9, 1.6, torre.HY1 + .06), (4.6, -9, 20, torre.HY1 + .06)]
        if name == "1":
            shut += [(-9, -20, 20, torre.FRONT - 1.7), (-9, -20, torre.EX - 1.9, torre.FRONT), (torre.EX + 1.9, -20, 20, torre.FRONT)]
        walk = Walk(solid, low, high, step, floor=there, walls=[turned(r) for r in shut], base=base, unit=UNIT)
        print("GRID", name, flush=True)
        layers += walk.close(*((PLACE @ p)[:2] for p in starts), picture=picture and f"{picture}_{name}.pgm")
        x0, y0, x1, y1 = turned(own)
        about.append(dict(**walk.info, name=name, own=[round(v, 3) for v in (x0, -y1, x1, -y0)], **({"stairs": True} if "-" in name else {})))
    return layers, about


# ----------------------------------------------------------------------------------------
def main():
    t = time.time()
    parts = gather()
    objects = [o for o in parts.values() if o.type == "MESH"]
    names = {o: name for name, o in parts.items()}
    firsts = {}
    for obj in objects:
        firsts.setdefault(obj.data, obj)
    # What lies a millimetre or two before a wall is meant to; only shared planes flicker indoors.
    print("APART", sum(unstick([obj], .0006) for obj in firsts.values() if names[obj] != "hull"), "faces", round(time.time() - t, 1), "s", flush=True)
    for mesh, obj in firsts.items():
        if zone(names[obj]) in NEIGHBOURS:
            split(mesh, .3, .45, .03)
        elif zone(names[obj]) in ("flat", "cabin", "leaf"):
            if names[obj] != "hull":
                split(mesh, .25, .36, .02)
        else:
            split(mesh, .375, .55, .05)
    order = {mesh: i for i, mesh in enumerate(firsts)}
    packs = [arrays(mesh) for mesh in firsts]
    base = {o: o.data for o in objects}
    REST.update({name: parts[name].matrix_world.copy() for name in {*BARING, *LEFT, *SHOWN, "prop_carta"}})
    print("ASSEMBLED", len(objects), "objects", sum(len(packs[order[base[o]]]["swatch"]) for o in objects), "triangles", round(time.time() - t, 1), "s", flush=True)

    cooked = "nobake" not in sys.argv
    if cooked:
        for obj in objects:
            obj.data = obj.data.copy()                 # every copy is lit where it stands
        for share in (0, 1):
            pose(share)
            for i, light in enumerate(LIGHTS):
                if share and light is sign:
                    continue
                shining = light()
                bake(objects, f"{i}{share}")
                for obj in shining:
                    bpy.data.objects.remove(obj)
            print("BAKED", round(time.time() - t, 1), "s", flush=True)
        shut()

    instances, triangles, lights = [], [], []
    for obj in objects:
        name, k = names[obj], order[base[obj]]
        pack = packs[k]
        entry = dict(mesh=k, name=name, matrix=rows_of(obj.matrix_world), zone=zone(name))
        if name in MOVES:
            entry["move"] = [MOVES[name][0], round(MOVES[name][1], 4)]
        if name in FOLDS:
            entry["on"] = FOLDS[name]
        if name in LEFT:                                # the browser eases every door in and out
            entry["left"] = round(.5 - math.sin(math.asin(1 - 2 * LEFT[name]) / 3), 4)
        instances.append(entry)
        triangles.append((name, points_of(pack, obj.matrix_world)[pack["tri"].reshape(-1, 3)]))
        lights.append([np.maximum(*(baked(obj, pack, f"{i}{share}") for share in (0, 1 if light is not sign else 0))) if cooked else np.ones(len(pack["tri"])) * .3 for i, light in enumerate(LIGHTS)])
    everything = [np.concatenate([rows[i] for rows in lights]) for i in range(len(LIGHTS))]
    scales = [float(np.percentile(all_[all_ > .004] if (all_ > .004).any() else all_, 99.6)) for all_ in everything]
    print("SCALES", [round(s, 3) for s in scales])

    layers, about = walks(triangles, sys.argv[sys.argv.index("debug") + 1] if "debug" in sys.argv else None)
    marks = {}
    gate = turned((torre.GATE[0] - .25, DOOR, torre.GATE[1] + .25, DOOR))
    for name, obj in parts.items():
        if obj.type == "EMPTY" and name.startswith(("spawn_", "exit_", "use_", "light_", "spot_")):
            at, look = obj.matrix_world.translation, obj.matrix_world.to_3x3() @ V((0, -1, 0))
            marks[name] = [round(v, 3) for v in (at.x, at.z, -at.y, math.atan2(-look.x, look.y))]
    near = lambda name: zone(name) not in ("flat", "cabin", "leaf") and "door" not in name and not name.startswith(("prop_", "cucu_"))
    write(("tower.json", "tower.bin", "tower.walk.bin"), packs, encode(triangles, lights, scales, unknown=.02, drop=near), layers,
          dict(instances=instances, lamps=[], lights=[round(s, 4) for s in scales], marks=marks, border=border(gate), outlook=outlook(parts), rooms=rooms(parts), walk=about))
    print("DONE", round(time.time() - t, 1), "s")


main()
