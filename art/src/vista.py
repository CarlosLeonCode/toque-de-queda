"""The guns in first person: two arms for manos.glb on a skeleton of four bones, and their clips.

Everything is thought in the axes of the father (he looks along -Y, his left is +X) from his eyes, so that
the places of armado.py serve here too, and turned round at the end to the space of the camera. The clips
have the times of those of armado.py, and the same notes. The sleeve's bone is a child of its hand's, at the
wrist, and only turns.
"""
import json
import math
import struct

import bpy
from mathutils import Matrix, Vector

import armado
import conduce
import golpes
import padre
from armado import BOMBA, DOBLE, FORE, PISTOLA, REVOLVER, UP, fore, gun, moved, place, reach, tipped
from gestos import ALONG
from kit import Part
from lucha import SKIN, basis, track
from padre import smooth, swell, wave

V = Vector
ROUND = (.026, 78)                                          # what the left hand closes round, and its slant
SHOULDER = {"r": V((-.250, .150, -.330)), "l": V((.225, .070, -.330))}
AIMED = {"r": V((-.280, .200, -.260)), "l": V((.200, -.120, -.330))}
ARM = .300, .262
BELT = place((.235, -.200, -.520), (-.45, .88, -.10), (-.35, -.60, .40), (.80, .45, -.40))
AWAY = place((.300, -.180, -.540), (-.75, .15, -.60), (-.35, -.90, .30), (.75, .45, -.60))
TO_CAMERA = Matrix.Rotation(math.pi, 4, "Z")                # to Blender axes with the eyes along +Y, which are those of the camera in the file


# -- meshes --------------------------------------------------------------------------------
Y = V((0, 1, 0))
DOWN = V((0, 0, -1))
BONES = {"vista_mano_r": None, "vista_manga_r": "vista_mano_r", "vista_mano_l": None, "vista_manga_l": "vista_mano_l"}


def arm(sign, closed, grip):
    """Hand and sleeve with the wrist at the origin, for an arm that looks along +Y with the palm down."""
    import manos
    p = Part()
    found = padre.hand(p, V((0, 0, 0)), Y, DOWN, sign, closed, None, grip)
    ring = lambda back, w, d: manos.base.section(-Y * back, Y, V((0, 0, 1)), w, d, 8)
    rings = [(.052, .034, .031), (.030, .0385, .0355), (.028, .0445, .0415), (.034, .0465, .0435), (.082, .0470, .0440), (.085, .0425, .0395), (.150, .0420, .0400), (.230, .0445, .0425), (.360, .0490, .0470)]
    p.loft([ring(*r) for r in rings], "blue_wood_lt", caps=(False, True), colors=lambda i, j: "blue_wood_dk" if i == 0 else "blue_wood" if i < 5 else None)
    return p, found


def sockets():
    """In the space of each wrist: what the right hand holds, and what the left fingers bring."""
    middle, axis, _ = padre.hand(Part(), V((0, 0, 0)), Y, DOWN, -1, True, None, padre.HANDLE)
    axis = axis.normalized()
    up = -(Y - axis * Y.dot(axis)).normalized()
    (ahead, thumb, out), lean = armado.PINCH
    a = math.radians(lean)
    x, y = Y * math.cos(a) - DOWN * math.sin(a), Y * math.sin(a) + DOWN * math.cos(a)
    return {"agarre_vista": ("vista_mano_r", Matrix.Translation(middle) @ Matrix((axis, up.cross(axis), up)).transposed().to_4x4()),
            "dedos_vista": ("vista_mano_l", Matrix.Translation(Y * ahead + DOWN * out - Y.cross(DOWN) * thumb) @ Matrix((x, y, x.cross(y))).transposed().to_4x4())}


def hands():
    """The skeleton with both arms on it."""
    right = arm(-1, True, padre.HANDLE)[0].finish("vista_der")
    left, shut = arm(1, False, ROUND)[0].finish("vista_izq"), arm(1, True, ROUND)[0].finish("shut")
    left.shape_key_add(name="Basis", from_mix=False)
    key = left.shape_key_add(name="cierra", from_mix=False)
    for n, v in enumerate(shut.data.vertices):
        if (v.co - left.data.vertices[n].co).length > 1e-6:
            key.data[n].co = v.co
    key.value = 0
    bpy.data.objects.remove(shut, do_unlink=True)
    rig = bpy.data.objects.new("vista", bpy.data.armatures.new("vista"))
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, above in BONES.items():
        bone = rig.data.edit_bones.new(name)
        bone.head, bone.tail, bone.roll = (0, 0, 0), (0, .05, 0), 0
        bone.parent = rig.data.edit_bones[above] if above else None
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj, s in ((right, "r"), (left, "l")):
        hand, cloth = (obj.vertex_groups.new(name=f"vista_{n}_{s}") for n in ("mano", "manga"))
        for v in obj.data.vertices:
            share = 1 if in_cloth(v.co) else 1 - smooth(-.026, .022, v.co.y)
            if share > 0:
                cloth.add([v.index], share, "REPLACE")
            if share < 1:
                hand.add([v.index], 1 - share, "REPLACE")
        obj.parent = rig
        obj.modifiers.new("vista", "ARMATURE").object = rig
    for bone in rig.pose.bones:
        bone.rotation_mode = "QUATERNION"
    return [rig, right, left]


def in_cloth(co):
    """Cuff and sleeve are wider than the wrist that goes into them."""
    return co.y < -.0275 and (co.x / .0325) ** 2 + (co.z / .0295) ** 2 > 1


# -- arms ------------------------------------------------------------------------------------
WORST = {}


def forearm(wrist, shoulder, pole):
    """Where the forearm looks, from an elbow that is never seen."""
    a, b = ARM
    way = wrist - shoulder
    dist, w = min(way.length, (a + b) * .995), way.normalized()
    WORST["short"] = max(WORST.get("short", 0), way.length - dist)
    e = (V(pole) - w * V(pole).dot(w)).normalized()
    cos = (a * a + dist * dist - b * b) / (2 * a * dist)
    elbow = shoulder + w * (a * cos) + e * (a * math.sqrt(max(0, 1 - cos * cos)))
    return (wrist - elbow).normalized()


def placed(m, side, shoulder, pole):
    """A hand at its place and the turn of its sleeve within it."""
    turn = m.to_3x3()
    f = turn.transposed() @ forearm(m.translation, shoulder, pole)
    WORST[side] = max(WORST.get(side, 0), math.degrees(V((0, 1, 0)).angle(f)))
    return m, V((0, 1, 0)).rotation_difference(f)


def right_hand(kind, g, socket, shoulder, pole):
    return placed(g @ armado.fist_of(kind) @ socket.inverted(), "r", shoulder, pole)


def left_hand(where, shoulder):
    spot, palm, fingers, pole, depth = where
    h = fingers.normalized()
    n = (palm - h * palm.dot(h)).normalized()
    wrist = spot - h * ALONG - n * depth
    turn = basis(h, n) @ basis(V((0, 1, 0)), V((0, 0, -1))).transposed()
    return placed(Matrix.Translation(wrist) @ turn.to_4x4(), "l", shoulder, pole)


# -- clips -------------------------------------------------------------------------------------
POLE_R = {True: (-.60, .25, -.75), False: (-.82, .10, -.55)}      # with one hand, and with a stock
ONE = {
    "lista": dict(g=(-.165, -.430, -.185), b=(.07, -1, .05), u=(.05, 0, 1)),
    "apunta": dict(g=(0, -.470, -.112), b=(0, -1, 0), u=(0, 0, 1)),
}
TWO = {
    "lista": dict(g=(-.150, -.330, -.205), b=(.16, -1, .07), u=(-.10, 0, 1), aim=(.75,)),
    "apunta": dict(g=(0, -.285, -.092), b=(0, -1, 0), u=(0, 0, 1), aim=(1,)),
}


def shoulders(aim):
    return {s: SHOULDER[s].lerp(AIMED[s], aim) for s in "rl"}


def scene(kind, c, left=None):
    """The gun by its keys; `left` gives the place of the left hand from it."""
    at = shoulders(c.get("aim", 0))
    g = gun(kind, c["g"], c["b"], c["u"])
    return g, left(g) if left else AWAY, at


def quiet(kind, state, left=None):
    def clip(t):
        c = {k: V(v) if len(v) > 1 else v[0] for k, v in state.items()}
        c["g"] = c["g"] + V((.0014 * wave(t), 0, .0022 * swell(t * 2)))
        return scene(kind, c, left)
    return clip


def shot(kind, state, frames, climb, back, left=None):
    def clip(t):
        g, b = V(state["g"]), V(state["b"])
        c = track(t * frames, {0: state, 2: dict(state, g=tuple(g + V((0, back, climb * .10))), b=tuple(b + V((.01, 0, climb)))), 6: dict(state, g=tuple(g + V((0, back * .6, climb * .06))), b=tuple(b + V((.005, 0, climb * .55)))), frames: state})
        return scene(kind, c, left)
    return clip


def held(kind, at=FORE):
    return lambda g: fore(g, at, kind)


OPEN = dict(g=(-.075, -.370, -.165), b=(-.05, -.86, -.42), u=(-.05, 0, 1))


def revolver_abre(t):
    f = t * armado.ABRE["frames"]
    high = dict(OPEN, g=(-.090, -.360, -.200), b=(.06, -.50, .86), u=(.05, .86, .50))
    c = track(f, {0: ONE["lista"], 11: dict(OPEN, b=(.10, -.98, .16), g=(-.085, -.375, -.165)), 21: high, 25: dict(high, g=(-.090, -.360, -.222)), armado.ABRE["frames"]: OPEN})
    out = moved("revolver_abre", "revolver_crane", f) / 105

    def left(g):
        x = g.to_3x3().col[0]
        rod = (g @ V((.085, .040, -.040)), -x, V((-.80, -.10, .60)), V((.85, .10, -.50)), SKIN)
        return reach(f, [(0, AWAY), (9, armado.drum_side(g, out)), (15, armado.drum_side(g, out)), (21, rod), (25, (rod[0] - x * .012, *rod[1:])), (armado.ABRE["frames"], armado.bullet_at(g, 0))])
    return scene(REVOLVER, c, left)


def revolver_bala(t):
    f = t * armado.BALA["frames"]
    c = track(f, {0: OPEN, 16: dict(OPEN, g=(-.077, -.368, -.172)), armado.BALA["frames"]: OPEN})
    return scene(REVOLVER, c, lambda g: reach(f, [(0, armado.bullet_at(g, 0)), (3, armado.bullet_at(g, .012)), (14, BELT), (18, BELT), (30, armado.bullet_at(g, .036)), (armado.BALA["frames"], armado.bullet_at(g, 0))]))


def revolver_cierra(t):
    f = t * armado.CIERRA["frames"]
    c = track(f, {0: OPEN, 9: dict(OPEN, b=(.10, -.98, -.10), g=(-.085, -.380, -.160)), armado.CIERRA["frames"]: ONE["lista"]})
    out = moved("revolver_cierra", "revolver_crane", f) / 105
    return scene(REVOLVER, c, lambda g: reach(f, [(0, armado.bullet_at(g, 0)), (6, armado.drum_side(g, out)), (12, armado.drum_side(g, out)), (armado.CIERRA["frames"], AWAY)]))


def pistola_recarga(t):
    f, end = t * armado.RECARGA["frames"], armado.RECARGA["frames"]
    up = dict(g=(-.090, -.385, -.135), b=(.20, -.95, .24), u=(-.38, .10, .92))
    rack = dict(g=(-.060, -.400, -.150), b=(.26, -.96, .06), u=(-.12, 0, 1))
    c = track(f, {0: ONE["lista"], 12: up, 44: up, 50: dict(up, g=(-.090, -.385, -.120)), 62: rack, 70: dict(rack, g=(-.064, -.414, -.150)), 76: rack, end: ONE["lista"]})
    out, back = moved("pistola_recarga", "pistola_magazine", f), moved("pistola_recarga", "pistola_slide", f)
    return scene(PISTOLA, c, lambda g: reach(f, [(0, AWAY), (22, BELT), (28, BELT), (43, armado.magazine_at(g, out)), (52, armado.magazine_at(g, out)), (62, armado.slide_at(g, 0)), (71, armado.slide_at(g, back)), (76, armado.slide_at(g, .030)), (end, AWAY)]))


def bomba_corre(t):
    f, a = t * armado.CORRE["frames"], TWO["apunta"]
    c = track(f, {0: a, 11: dict(a, g=(-.004, -.280, -.108), b=(.02, -1, .05)), 21: dict(a, g=(0, -.290, -.094), b=(0, -1, -.008)), armado.CORRE["frames"]: a})
    return scene(BOMBA, c, held(BOMBA, FORE - moved("bomba_corre", "escopeta_celador_pump", f)))


LOAD = dict(g=(-.150, -.320, -.170), b=(.36, -.92, .20), u=(-.66, -.10, .74), aim=(0,))


def bomba_cartucho(t):
    f, end = t * armado.CARTUCHO["frames"], armado.CARTUCHO["frames"]
    c = track(f, {0: LOAD, 18: dict(LOAD, g=(-.152, -.318, -.176)), end: LOAD})
    return scene(BOMBA, c, lambda g: reach(f, [(0, armado.port(g, 0)), (4, armado.port(g, .020)), (17, BELT), (21, BELT), (35, armado.port(g, .062)), (end, armado.port(g, 0))]))


def doble_recarga(t):
    f, end = t * armado.DOBLE_RECARGA["frames"], armado.DOBLE_RECARGA["frames"]
    level = dict(g=(-.110, -.310, -.195), b=(.05, -1, .02), u=(-.10, 0, 1), aim=(.4,))
    down = dict(level, g=(-.105, -.310, -.215), b=(.03, -1, .10))
    c = track(f, {0: TWO["lista"], 14: level, 26: down, 92: down, 98: dict(down, b=(.04, -1, -.03), g=(-.108, -.300, -.215)), 106: dict(level, g=(-.110, -.310, -.180)), end: TWO["lista"]})
    angle = moved("doble_recarga", "escopeta_doble_barrels", f)

    def left(g):
        on = fore(tipped(g, angle), FORE - .010, DOBLE)
        b = lambda side, back: armado.breech(g, angle, side, back)
        return reach(f, [(0, on), (28, on), (44, BELT), (49, BELT), (62, b(1, .062)), (66, b(1, 0)), (70, b(1, .040)), (75, b(-1, .062)), (79, b(-1, 0)), (92, on), (end, on)])
    return scene(DOBLE, c, left)


REST = 120
# Name: (frames, gun, clip, the clip of armado.py whose notes it shares)
CLIPS = {}
for _name, _kind in (("pistola", PISTOLA), ("revolver", REVOLVER)):
    CLIPS[f"vista_{_name}_lista"] = (REST, _kind, quiet(_kind, ONE["lista"]), None)
    CLIPS[f"vista_{_name}_apunta"] = (REST, _kind, quiet(_kind, ONE["apunta"]), None)
    CLIPS[f"vista_{_name}_dispara"] = (armado.DISPARA["frames"], _kind, shot(_kind, ONE["apunta"], armado.DISPARA["frames"], .20, .035), "arma_dispara")
for _name, _kind in (("celador", BOMBA), ("doble", DOBLE)):
    CLIPS[f"vista_{_name}_lista"] = (REST, _kind, quiet(_kind, TWO["lista"], held(_kind)), None)
    CLIPS[f"vista_{_name}_apunta"] = (REST, _kind, quiet(_kind, TWO["apunta"], held(_kind)), None)
    CLIPS[f"vista_{_name}_dispara"] = (armado.ESTALLA["frames"], _kind, shot(_kind, TWO["apunta"], armado.ESTALLA["frames"], .13, .055, held(_kind)), "larga_dispara")
CLIPS.update({
    "vista_revolver_abre": (armado.ABRE["frames"], REVOLVER, revolver_abre, "revolver_abre"), "vista_revolver_bala": (armado.BALA["frames"], REVOLVER, revolver_bala, "revolver_bala"),
    "vista_revolver_cierra": (armado.CIERRA["frames"], REVOLVER, revolver_cierra, "revolver_cierra"), "vista_pistola_recarga": (armado.RECARGA["frames"], PISTOLA, pistola_recarga, "pistola_recarga"),
    "vista_celador_corre": (armado.CORRE["frames"], BOMBA, bomba_corre, "bomba_corre"), "vista_celador_cartucho": (armado.CARTUCHO["frames"], BOMBA, bomba_cartucho, "bomba_cartucho"),
    "vista_doble_recarga": (armado.DOBLE_RECARGA["frames"], DOBLE, doble_recarga, "doble_recarga"),
})
LOOPS = [name for name in CLIPS if name.endswith(("_lista", "_apunta", "_bala", "_cartucho"))]
# Both hands on a handlebar or a steering wheel. These are not before the camera but in the space of the vehicle, and
# are set by the angle of the steering, like the clips of conduce.py that they are taken from.
RIDES = {"vista_moto_giro": conduce.of(conduce.giro, "moto"), "vista_moto_ns_giro": conduce.of(conduce.giro, "moto_ns"), "vista_carro_giro": conduce.carro_giro, "vista_bus_giro": lambda t: conduce.bus_giro(t, **conduce.BUS_NEAR)}
CLIPS.update({name: (conduce.GIRO["frames"], None, make, None) for name, make in RIDES.items()})
# Where the camera sees road, handlebar and hands at once, in the space of the file: on a motorbike behind and below his real eyes.
EYES = {"vista_moto_giro": [0, 1.42, -.30], "vista_moto_ns_giro": [0, 1.40, -.20], "vista_carro_giro": [.345, 1.32, .10], "vista_bus_giro": [.69, 1.86, 3.56]}
# How far the left hand is closed (morph cierra): (frame, value).
SHUTS = {"vista_pistola_recarga": [(0, .3), (40, .4), (56, .4), (62, .7), (76, .7), (96, .3)], "vista_doble_recarga": [(0, .8), (28, .8), (40, .35), (84, .35), (92, .8), (132, .8)]}


def shut(name, f):
    rows = SHUTS.get(name) or [(0, .8 if ("celador" in name or "doble" in name) and "cartucho" not in name else .35)]
    for (f0, a), (f1, b) in zip(rows, rows[1:]):
        if f <= f1:
            return a + (b - a) * max(0, (f - f0) / (f1 - f0))
    return rows[-1][1]


def riding(make, t):
    """Both hands as the father has them there, but the left one as wide as this one closes."""
    old, golpes.HOLDS["l"] = golpes.HOLDS["l"], (.0205, ROUND[1])
    body = make(t)
    golpes.HOLDS["l"] = old
    out = []
    for s in "rl":
        d, n, _ = golpes.rest_of(s)
        turn = body.turn[f"hand.{s}"] @ basis(d, n) @ basis(V((0, 1, 0)), V((0, 0, -1))).transposed()
        wrist, elbow = (body.place(f"{b}.{s}") for b in ("hand", "forearm"))
        f = turn.transposed() @ (wrist - elbow).normalized()
        WORST[s] = max(WORST.get(s, 0), math.degrees(V((0, 1, 0)).angle(f)))
        out.append((Matrix.Translation(wrist) @ turn.to_4x4(), V((0, 1, 0)).rotation_difference(f)))
    return None, *out


def pose(name, f, socket):
    """Gun, right hand and left hand of a clip at a frame, before the camera (eyes at the origin, along +Y)."""
    frames, kind, make, _ = CLIPS[name]
    if kind is None:
        return riding(make, f / frames)
    g, where, at = make((f % frames if name in LOOPS else f) / frames)
    r, l = right_hand(kind, g, socket, at["r"], POLE_R[kind in (REVOLVER, PISTOLA)]), left_hand(where, at["l"])
    return TO_CAMERA @ g, (TO_CAMERA @ r[0], r[1]), (TO_CAMERA @ l[0], l[1])


def put(rig, row, last=None):
    """The bones at the places of one frame."""
    for s, (m, turn) in zip("rl", row):
        for bone, q in ((rig.pose.bones[f"vista_mano_{s}"], m.to_quaternion()), (rig.pose.bones[f"vista_manga_{s}"], turn.copy())):
            if last is not None:
                if bone.name in last and last[bone.name].dot(q) < 0:
                    q.negate()
                last[bone.name] = q
            bone.rotation_quaternion = q
        rig.pose.bones[f"vista_mano_{s}"].location = m.translation


def animate(rig):
    bpy.context.scene.render.fps = padre.FPS
    rig.animation_data_create()
    socket = sockets()["agarre_vista"][1]
    for name, (frames, *_) in CLIPS.items():
        WORST.clear()
        action, last = bpy.data.actions.new(name), {}
        rig.animation_data.action = action
        for f in range(frames + 1):
            put(rig, pose(name, f, socket)[1:], last)
            for bone in rig.pose.bones:
                bone.keyframe_insert("rotation_quaternion", frame=f)
                if "mano" in bone.name:
                    bone.keyframe_insert("location", frame=f)
        strip = rig.animation_data.nla_tracks.new()
        strip.name = name
        strip.strips.new(name, 0, action)
        strip.mute = True
        print("VISTA", name, frames, {k: round(v, 3 if k == "short" else 0) for k, v in WORST.items()})
    rig.animation_data.action = None
    # At rest in the file: the pistol held ready.
    put(rig, pose("vista_pistola_lista", 0, socket)[1:])


def notes():
    t = lambda frame: round(frame / padre.FPS, 4)
    shared = armado.notes()
    out = {}
    for name, (frames, _, _, twin) in CLIPS.items():
        if name in RIDES:
            space = next(k for k in ("carro", "bus", "moto") if k in name)
            most = conduce.STEER if space == "moto" else conduce.TURNS
            out[name] = {"seconds": t(frames), "loop": False, "space": space, "right": most, "left": most, "eyes": EYES[name], "down": 16, "cierra": [[0, 1]]}
            if space == "bus":
                out[name].update(down=24, wheel_at=conduce.bus_notes("giro", frames, t)["wheel_at"])
            continue
        row = {k: v for k, v in shared.get(twin, {}).items() if k in ("parts", "when")}
        own = "pistola" if "pistola" in name else "revolver" if "revolver" in name else "escopeta_" + name.split("_")[1]
        if "parts" in row:
            row["parts"] = {k: v for k, v in row["parts"].items() if k.startswith(own)}
        rows = SHUTS.get(name) or [(0, shut(name, 0))]
        out[name] = {"seconds": t(frames), "loop": name in LOOPS, "cierra": [[t(f), v] for f, v in rows], **row}
    return out


def note(path):
    """Writes the notes into the clips of the file, and adds the two places that move with the hands."""
    with open(path, "rb") as f:
        data = f.read()
    size = int.from_bytes(data[12:16], "little")
    doc, all_notes = json.loads(data[20:20 + size]), notes()
    for clip in doc["animations"]:
        clip["extras"] = all_notes[clip["name"]]
    assert len(doc["animations"]) == len(CLIPS)
    turned = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))

    def spot(m):
        at, turn, _ = m.decompose()
        return {"translation": [round(v, 5) for v in at], "rotation": [round(turn[n], 6) for n in (1, 2, 3, 0)]}
    skin = doc["skins"][0]
    a = doc["accessors"][skin["inverseBindMatrices"]]
    start = 28 + size + doc["bufferViews"][a["bufferView"]].get("byteOffset", 0) + a.get("byteOffset", 0)
    for name, (bone, m) in sockets().items():
        n = next(k for k, joint in enumerate(skin["joints"]) if doc["nodes"][joint]["name"] == bone)
        rest = Matrix([struct.unpack_from("<4f", data, start + 64 * n + 16 * r) for r in range(4)]).transposed()
        node = {"name": name, **spot(rest @ turned @ m @ turned.inverted())}
        if name == "dedos_vista":
            node["extras"] = {"grips": {thing: spot(turned @ q @ turned.inverted()) for thing, q in armado.in_fingers().items()}}
        doc["nodes"][skin["joints"][n]].setdefault("children", []).append(len(doc["nodes"]))
        doc["nodes"].append(node)
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    rest = data[20 + size:]
    with open(path, "wb") as f:
        f.write(data[:8] + (20 + len(text) + len(rest)).to_bytes(4, "little") + len(text).to_bytes(4, "little") + data[16:20] + text + rest)
