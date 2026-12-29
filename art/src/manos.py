"""What the father sees of himself, for the first-person camera.

Two arms, each a forearm in its denim sleeve with the hand of padre.py: mano_izq_linterna,
closed round the torch, and mano_der, whose shape key `cierra` closes it from open and
relaxed to holding something 7 cm wide. In Three.js -Z points away from the eyes and +Y up,
so here the eyes look along +Y. The origin is the middle of what the hand holds, open or
closed. The torch itself stays in objetos.glb: LINTERNA says where its node goes.
And his two backpacks, open before him: morral_chico_abierto and morral_grande_abierto. They
stand upright with the origin in the middle of the opening; MORRAL says how he sees them.
For the first infected: mano_izq_empuja and mano_der_empuja, open, with the origin on the
palm that touches; and mano_der_mango, closed round a handle, whose child agarre_mango takes
a weapon as agarre_r of padre.glb does. EMPUJE and MANGO say where they go.
For the guns: vista_der and vista_izq on a skeleton of their own, with clips; all of it in vista.py.

Run: Blender --background --factory-startup --python manos.py [-- look DIR | -- bags DIR | -- preview]
"""
import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from mathutils import Euler, Matrix, Vector

import gestos
import kit
import padre
import zombie_ruana as base
from kit import Part

V = Vector
AHEAD = V((0, 1, 0))
# The middle of the grip in the torch's own node (glTF axes), and the node's place under the hand.
LINTERNA = {"grip": (.0115, .0315, .0016), "position": (.0016, -.0315, -.0115), "rotation_y": -math.pi / 2, "axis": (0, 0, -1), "lens": .1165, "radius": .0175}
# Where the fingers, the inside of the palm and the forearm look.
SLANT = math.radians(padre.GRIPS["l"][1])
UNDER = V((-.10, 0, 1)).normalized()                       # the palm lies under the torch
LEFT = AHEAD * math.cos(SLANT) + AHEAD.cross(UNDER) * math.sin(SLANT), UNDER, V((.60, .74, .30))
RIGHT = V((-.27, .90, .30)), V((-.30, .22, -.93)), V((-.40, .82, .42))


def colours():
    """His palette, without rewriting the shared file on disk."""
    keep = kit.MODELS
    with tempfile.TemporaryDirectory() as kit.MODELS:
        kit.materials()
    kit.MODELS = keep


def arm(sign, fingers, palm, forearm, closed, grip=None, curl=1.0):
    """Hand and sleeve, moved so that the middle of what he holds is the origin."""
    p, f = Part(), V(forearm).normalized()
    middle, axis, _ = padre.hand(Part(), V((0, 0, 0)), fingers, palm, sign, closed, f, grip, curl)
    wrist = -middle
    padre.hand(p, wrist, fingers, palm, sign, closed, f, grip, curl)
    pole = -V(palm)
    ring = lambda back, w, d: base.section(wrist - f * back, f, pole, w, d, 8)
    cuff = [(.052, .034, .031), (.030, .0385, .0355), (.028, .0445, .0415), (.034, .0465, .0435), (.082, .0470, .0440), (.085, .0425, .0395)]
    cloth = [(.150, .0420, .0400), (.230, .0445, .0425), (.330, .0480, .0460), (.450 if sign > 0 else .680, .0520, .0500)]
    p.loft([ring(*s) for s in cuff + cloth], "blue_wood_lt", caps=(False, True), colors=lambda i, j: "blue_wood_dk" if i == 0 else "blue_wood" if i < 5 else None)
    return p, axis


def build():
    colours()
    left, axis = arm(1, *LEFT, True)
    assert (axis - AHEAD).length < 1e-4, axis
    left = left.finish("mano_izq_linterna")
    for key, value in LINTERNA.items():
        left[f"linterna_{key}"] = value
    right, shut = (arm(-1, *RIGHT, closed)[0].finish(name) for closed, name in ((False, "mano_der"), (True, "shut")))
    assert [set(f.vertices) for f in right.data.polygons] == [set(f.vertices) for f in shut.data.polygons]
    right.shape_key_add(name="Basis", from_mix=False)
    key = right.shape_key_add(name="cierra", from_mix=False)
    for n, v in enumerate(shut.data.vertices):
        if (v.co - right.data.vertices[n].co).length > 1e-6:
            key.data[n].co = v.co
    key.value = 0
    bpy.data.objects.remove(shut, do_unlink=True)
    import vista
    return [left, right, *(bag(name) for name in OPEN), *pushing(), fist(), *vista.hands()]


# -- against the infected -------------------------------------------------------------------
# In the space of the camera (Three.js), 68 degrees: where each origin goes, and Euler angles XYZ in degrees.
EMPUJE = {"ready": ((.160, -.190, -.34), (-12, 0, 0)), "pushed": ((.145, -.165, -.56), (0, 0, 0))}       # the right one; the left one has -x
MANGO = {"hold": ((.225, -.185, -.46), (0, 0, 0)), "up": ((.235, .045, -.40), (38, 0, -14)), "hit": ((.040, -.175, -.56), (-16, 28, 2))}


def pushing():
    """Both hands flat against somebody, fingers up and a little apart from the middle."""
    made = []
    for name, s in (("mano_izq_empuja", 1), ("mano_der_empuja", -1)):
        p, _ = arm(s, V((-.16 * s, -.10, 1)), V((.10 * s, 1, .10)), V((.20 * s, .74, .58)), False, (0, 90), .42)
        made.append(p.finish(name))
        for key, (at, turn) in EMPUJE.items():
            made[-1][key] = (-s * at[0], *at[1:], turn[0], -s * turn[1], -s * turn[2])
    return made


def fist():
    """The right hand round the handle of a weapon that stands up before him, leaning ahead."""
    slant = math.radians(padre.HANDLE[1])
    axis, forearm = V((-.14, .46, .88)).normalized(), V((-.34, .82, .32)).normalized()
    fingers = axis * math.cos(slant) + (forearm - axis * forearm.dot(axis)).normalized() * math.sin(slant)
    thumb = (axis - fingers * math.cos(slant)) / math.sin(slant)
    p, found = arm(-1, fingers, thumb.cross(fingers), forearm, True, padre.HANDLE)
    assert (found - axis).length < 1e-4, (found, axis)
    obj = p.finish("mano_der_mango")
    for key, (at, turn) in MANGO.items():
        obj[key] = (*at, *turn)
    up = -(fingers - axis * fingers.dot(axis)).normalized()
    place = bpy.data.objects.new("agarre_mango", None)
    bpy.context.scene.collection.objects.link(place)
    place.empty_display_size = .05
    place.parent = obj
    place.matrix_local = Matrix((axis, up.cross(axis), up)).transposed().to_4x4()
    return obj


# -- his backpacks, open -------------------------------------------------------------------
MORRAL = {"position": (.04, -.11, -.45), "rotation_x": math.radians(60), "mano_der": (.07, -.115, -.44), "mano_izq_linterna": (-.27, -.13, -.42)}      # in the space of the camera (Three.js)
OPEN = {"morral_chico_abierto": (gestos.small, "tapa_chico", V((0, .1975, .990 + .350 * .795)), "blue_wood_dk", "wall_blue"),
        "morral_grande_abierto": (gestos.big, "tapa_grande", V((0, .215, 1.312)), "tile_d", "tile_b")}


def bag(name):
    """The loose bag of the father with its lid thrown back, deeper, and with the straps as they fall when it hangs
    from his left shoulder. The far side is the one with the pocket."""
    make, hinge, mouth, dark, rim = OPEN[name]
    body, lid, _ = make()
    body.bm.normal_update()
    floor = [v for v in body.bm.verts if abs(v.co.z - (mouth.z - .16)) < 1e-4 and abs(v.co.x) < .15 and abs(v.co.y - mouth.y) < .08]
    inside = {f for v in floor for f in v.link_faces}
    for f in inside:
        body.paint([f], "ink" if f.normal.z > .9 else dark)
    body.paint([f for f in body.bm.faces if f.normal.z > .9 and abs(f.calc_center_median().z - mouth.z) < 1e-3], rim)
    for v in floor:
        v.co = V((v.co.x * .85, mouth.y + (v.co.y - mouth.y) * .85, v.co.z - .10))       # narrower, clear of the pocket
    at = gestos.HINGES[hinge]
    p, place = Part(), Matrix.Translation(-mouth)
    p.add(body, place)
    p.add(lid, place @ Matrix.Translation(at) @ Matrix.Rotation(math.radians(-118), 4, "X") @ Matrix.Translation(-at))
    near = -.070 if "chico" in name else -.088
    wide, thick = (.018, .005) if "chico" in name else (.021, .006)
    color = "blue_wood_dk" if "chico" in name else "tile_d"
    section = [(-wide, -thick), (wide, -thick), (wide, thick), (-wide, thick)]
    p.sweep(section, [V(q) for q in ((.080, near + .016, -.034), (.078, near - .022, .022), (.030, near - .110, .115), (-.060, near - .190, .215), (-.135, near - .250, .290), (-.150, near - .330, .300))], color, up=(0, -.7, .7))
    p.sweep(section, [V(q) for q in ((-.080, near + .016, -.030), (-.084, near - .016, -.024), (-.093, near - .030, -.070), (-.108, near - .034, -.180), (-.104, near - .026, -.300))], color, up=(0, -1, .1))
    return p.finish(name)


# -- pictures -----------------------------------------------------------------------------
LENS = 18 / (math.tan(math.radians(34)) * 16 / 9)       # 68 degrees from top to bottom at 16:9
EYES = V((0, 0, 1.65))
GRIPS = {"mano_izq_linterna": V((-.18, .40, -.16)), "mano_der": V((.14, .42, -.17))}


def torch():
    """The delivered torch, placed as the game has to place it."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, "objetos.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    found = next(o for o in fresh if o.name.split(".")[0] == "linterna")
    for o in fresh:
        if o is not found:
            bpy.data.objects.remove(o, do_unlink=True)
    found.parent = None
    x, y, z = LINTERNA["position"]
    found.matrix_world = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(LINTERNA["rotation_y"], 4, "Z")
    return found


def set_up(arms):
    """Both arms before the eyes, the torch in its hand and something round where the other one closes."""
    light = torch()
    p = Part()
    p.lathe([(.034, -.055), (.034, .055)], 14, (0, 0, 0), "canvas_red")
    can = p.finish("lata")
    axis = arm(-1, *RIGHT, True)[1]
    can.matrix_world = V((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
    for obj, name in ((arms[0], None), (light, "mano_izq_linterna"), (arms[1], None), (can, "mano_der")):
        obj.matrix_world = Matrix.Translation(EYES + GRIPS[name or obj.name]) @ obj.matrix_world
    kit.stage(sun_turn=(50, 0, -20))
    bpy.data.objects["sun"].data.energy = 4.2
    return light, can


def look_in(folder, made, size=(960, 540), samples=32):
    """Looking down into each bag, first with the hand on its way and then with it in the opening."""
    arms, bags = made[:2], made[2:]
    if "sun" not in bpy.data.objects:
        kit.stage(sun_turn=(50, 0, -20))
    bpy.data.objects["sun"].data.energy = 4.2
    turn = MORRAL["rotation_x"]
    own = lambda name: V((MORRAL[name][0], -MORRAL[name][2], MORRAL[name][1]))
    seen = Matrix.Rotation(-turn, 3, "X")                 # from the camera's own space (ahead +Y, up +Z) to the world's
    way = seen @ AHEAD
    eyes = V((0, 0, 1.65))
    at = eyes + seen @ own("position")
    light = torch()
    arms[0].matrix_world = Matrix.Translation(eyes + seen @ own("mano_izq_linterna")) @ seen.to_4x4()
    light.matrix_world = arms[0].matrix_world @ light.matrix_world
    p = Part()
    p.lathe([(.034, -.055), (.034, .055)], 14, (0, 0, 0), "canvas_red")
    can = p.finish("lata")
    axis = arm(-1, *RIGHT, True)[1]
    arms[1].data.shape_keys.key_blocks["cierra"].value = 1
    files = []
    for obj in bags:
        for other in bags:
            other.hide_render = other is not obj
        obj.matrix_world = Matrix.Translation(at)
        for n, spot in enumerate((own("mano_der") + V((.18, -.02, .09)), own("mano_der"))):
            arms[1].matrix_world = Matrix.Translation(eyes + seen @ spot) @ seen.to_4x4()
            can.matrix_world = arms[1].matrix_world @ V((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
            files.append(os.path.join(folder, f"{obj.name}_{n}.png"))
            kit.shoot(files[-1], eyes, eyes + way, LENS, size, samples)
    for o in (*arms, light, can):
        o.hide_render = True
    for obj in bags:
        for other in bags:
            other.hide_render = other is not obj
        files.append(os.path.join(folder, f"{obj.name}_side.png"))
        kit.shoot(files[-1], at + V((-.75, -.45, .55)), at + V((0, 0, -.08)), 45, size, samples)
    return files


def look(folder, arms):
    for obj in arms[2:]:
        obj.hide_render = True
    light, can = set_up(arms[:2])
    grip = lambda share: setattr(arms[1].data.shape_keys.key_blocks["cierra"], "value", share)
    for share in (0, .5, 1):
        grip(share)
        can.hide_render = share < 1
        kit.shoot(os.path.join(folder, f"ojos_{share * 2:.0f}.png"), EYES, EYES + AHEAD, LENS, (960, 540), 32)
        for obj, s in ((arms[0], -1), (arms[1], 1)):
            at = EYES + GRIPS[obj.name]
            for name, eye in (("cerca", (-.10 * s, -.30, .20)), ("dentro", (-.36 * s, .06, .06)), ("fuera", (.30 * s, .16, .16)), ("frente", (-.04, .38, .06))):
                if obj is arms[1] or not share:
                    kit.shoot(os.path.join(folder, f"{obj.name}_{name}_{share * 2:.0f}.png"), at + V(eye), at, 40, (400, 360), 20)


def seen(at, degrees):
    """A place in the space of the camera (Three.js), before the eyes that look along +Y here."""
    turned = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    return Matrix.Translation(EYES) @ turned.inverted() @ Matrix.Translation(at) @ Euler([math.radians(d) for d in degrees]).to_matrix().to_4x4() @ turned


def look_fight(folder, made, size=(960, 540), samples=32):
    """Pushing, and the machete and the pan held, raised and landing."""
    import golpes
    left, right, fist = (next(o for o in made if o.name == name) for name in ("mano_izq_empuja", "mano_der_empuja", "mano_der_mango"))
    for o in made:
        o.hide_render = o not in (left, right)
    files = []

    def shoot(name):
        files.append(os.path.join(folder, f"{name}.png"))
        kit.shoot(files[-1], EYES, EYES + AHEAD, LENS, size, samples)
    for name, (at, turn) in EMPUJE.items():
        right.matrix_world = seen(at, turn)
        left.matrix_world = seen((-at[0], *at[1:]), (turn[0], -turn[1], -turn[2]))
        shoot(f"empuje_{name}")
    left.hide_render, right.hide_render, fist.hide_render = True, True, False
    for weapon, names in (("machete", ("hold", "up")), ("sarten", ("hit",))):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, golpes.WEAPONS[weapon][0]))
        fresh = [o for o in bpy.data.objects if o not in before]
        for o in fresh:
            o.hide_render = True
        held = next(o for o in fresh if o.name.split(".")[0] == weapon)
        held.parent, held.hide_render = None, False
        for name in names:
            fist.matrix_world = seen(*MANGO[name])
            bpy.context.view_layer.update()
            held.matrix_world = fist.children[0].matrix_world @ golpes.grip(weapon).inverted()
            shoot(f"mango_{name}")
        held.hide_render = True
    return files


def preview(arms):
    """From his eyes: the torch with the open and the closed hand, each bag open, and the hands of the fights."""
    made, arms = arms, arms[:2]
    light, can = set_up(arms)
    for obj in (can, *made[2:]):
        obj.hide_render = True
    size = (640, 360)
    with tempfile.TemporaryDirectory() as folder:
        files = []
        for share in (0, 1):
            arms[1].data.shape_keys.key_blocks["cierra"].value = share
            files.append(os.path.join(folder, f"{share}.png"))
            kit.shoot(files[-1], EYES, EYES + AHEAD, LENS, size, 96)
        light.hide_render = True
        files += [f for f in look_in(folder, made[:4], size, 96) if f.endswith("_1.png")]
        files += look_fight(folder, made, size, 96)
        import lucia
        lucia.tile(os.path.join(kit.PREVIEWS, "manos.png"), (1920, 1080), [(f, 640 * (n % 3), 360 * (n // 3)) for n, f in enumerate(files)])


if __name__ == "__main__":
    kit.reset()
    made = build()
    print("STATS", {o.name: kit.stats([o]) for o in made if o.type == "MESH"})
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], made)
    elif wanted[:1] == ["bags"]:
        print("FILES", *look_in(wanted[1], made[:4]))
    elif wanted[:1] == ["preview"]:
        preview(made)
    else:
        import vista
        rig = next(o for o in made if o.type == "ARMATURE")
        vista.animate(rig)
        kit.save_blend("manos")
        for strip in rig.animation_data.nla_tracks:
            strip.mute = False
        bpy.ops.object.select_all(action="DESELECT")
        for o in made:
            o.select_set(True)
            for child in o.children:
                child.select_set(True)
        path = os.path.join(kit.MODELS, "manos.glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_yup=True, export_animations=True, export_animation_mode="NLA_TRACKS",
                                  export_force_sampling=True, export_optimize_animation_size=True, export_skins=True, export_def_bones=False, export_extras=True)
        vista.note(path)
        print("EXPORT", path, os.path.getsize(path))
