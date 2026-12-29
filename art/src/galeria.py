"""Every finished model side by side, to open and look around in Blender.

Two scenes: "Modelos" with a label under each piece, and "Calle" with the whole
street. Built from the exported GLBs, so it shows the delivered files. Run it
again after exporting a model.

Run: Blender --background --factory-startup --python galeria.py [-- look DIR]
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(os.path.dirname(HERE), "models")
FPS, LAST = 30, 240
V = Vector


def material(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    shader = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = 1
    return m


def label(text, at, size=.36):
    curve = bpy.data.curves.new(text, "FONT")
    curve.body, curve.size, curve.align_x = text, size, "CENTER"
    curve.materials.append(INK)
    obj = bpy.data.objects.new(f"letrero {text}", curve)
    obj.location = V((*at, .03)[:3])
    obj.visible_shadow = False
    obj.rotation_euler.x = math.radians(58)   # leaning back, like a museum card
    bpy.context.scene.collection.objects.link(obj)


def load(name, title, at, turn=0, sign=None, size=.36):
    """Import one model into a collection of its own; returns its objects."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, f"{name}.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    for obj in [o for o in fresh if o.name.startswith("Icosphere")]:  # bone shape of the importer
        fresh.remove(obj)
        obj.hide_viewport = obj.hide_render = True
    group = bpy.data.collections.new(title)
    bpy.context.scene.collection.children.link(group)
    for obj in fresh:
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        group.objects.link(obj)
    for obj in [o for o in fresh if o.parent is None]:
        obj.rotation_mode = "XYZ"
        obj.rotation_euler.z += math.radians(turn)
        obj.location = V(at) + obj.location
    if sign:
        label(title, sign, size)
    return fresh


def play(objects, clip):
    rig = next(o for o in objects if o.type == "ARMATURE")
    rig.show_in_front = False
    rig.hide_viewport = False
    rig.data.display_type = "WIRE"
    data = rig.animation_data
    action = next(a for a in {s.action for t in data.nla_tracks for s in t.strips} | {data.action} if a and a.name.split(".")[0] == clip)
    data.action = None
    for track in list(data.nla_tracks):
        data.nla_tracks.remove(track)
    strip = data.nla_tracks.new().strips.new(clip, 1, action)
    strip.action_slot = action.slots[0]
    strip.repeat = math.ceil(LAST / (strip.frame_end - strip.frame_start))


def sun(power, elevation, side):
    data = bpy.data.lights.new("sol", "SUN")
    data.energy, data.color, data.angle = power, (1, .93, .82), math.radians(1.5)
    lamp = bpy.data.objects.new("sol", data)
    up, turn = math.radians(elevation), math.radians(side)
    lamp.rotation_euler = V((math.sin(turn) * math.cos(up), math.cos(turn) * math.cos(up), -math.sin(up))).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(lamp)


def camera(scene, eye, target, lens):
    data = bpy.data.cameras.new("camara")
    data.lens, data.clip_end = lens, 3000
    cam = bpy.data.objects.new("camara", data)
    cam.location = eye
    cam.rotation_euler = (V(target) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam


bpy.ops.wm.read_factory_settings()
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
scene = bpy.context.scene
scene.name = "Modelos"
scene.render.fps, scene.frame_start, scene.frame_end = FPS, 1, LAST
scene.view_settings.view_transform = "Standard"
INK = material("tinta", (.03, .03, .04))

# People, facing the visitor.
for name, title, x in (("zombie_ruana", "Zombie de ruana", -11.5), ("zombie_ruana_rest", "En reposo", -9), ("zombie_hincha", "Zombie hincha", -6.5), ("zombie_senora", "Zombie señora", -4)):
    load(name, title, (x, 0, 0), sign=(x, -1.7))
for clip, title, x in (("idle", "Papá, quieto", -1), ("walk", "Papá, camina", 1.5), ("run", "Papá, corre", 4), ("crouch_idle", "Papá, agachado", 6.5), ("crouch_walk", "Papá, sigiloso", 9)):
    play(load("padre", title, (x, 0, 0), 25, sign=(x, -1.7)), clip)

# Loot on a table.
if os.path.exists(os.path.join(MODELS, "objetos.glb")):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-8.05, -11.4, .4))
    bpy.context.object.scale = (3.4, 1.7, .8)
    bpy.context.object.name = "mesa"
    bpy.context.object.data.materials.append(material("mesa", (.23, .11, .05)))
    load("objetos", "Objetos para recoger (en proceso)", (-8, -11, .8), sign=(-8.05, -13))

# Vehicles.
load("carrito_arepas", "Carrito de arepas", (-13, 8, 0), -20, sign=(-13, 5.9))
load("taxi", "Taxi", (-7.5, 8, 0), 40, sign=(-7.5, 5.4))
load("bus_articulado", "Bus articulado", (6.5, 9, 0), -90, sign=(6.5, 6.4))

# Houses.
x = -23.0
for name, title, half in (("casa_ocre", "Casa ocre", 2.7), ("casa_blanca", "Casa blanca", 3.2), ("casa_candelaria", "Casa de La Candelaria", 3.4), ("casa_candelaria_b", "La misma, en blanco", 3.4), ("casa_terracota", "Tienda", 3.8), ("casa_verde", "Panadería", 2.4)):
    x += half
    load(name, title, (x, 24, 0), sign=(x, 20.4, 8.1), size=.62)
    x += half + 1.6

# The apartment as a doll's house: this copy loses its ceiling.
if os.path.exists(os.path.join(MODELS, "apartamento.glb")):
    import bmesh
    for obj in load("apartamento", "Apartamento sin techo (en proceso)", (1.5, -11.5, .02), sign=(5.4, -15.6)):
        if obj.type != "MESH":
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        spin = obj.matrix_world.to_quaternion()
        top = [f for f in bm.faces if abs((spin @ f.normal).z) > .9 and (obj.matrix_world @ f.calc_center_median()).z > 2.55]
        bmesh.ops.delete(bm, geom=top, context="FACES")
        bm.to_mesh(obj.data)
        bm.free()

# The hill is 900 metres wide: here it is a scale model.
hill = load("monserrate", "Monserrate, en miniatura", (0, 0, 0), sign=(21.5, 5.4))
for obj in [o for o in hill if o.parent is None]:
    obj.scale *= .012
    obj.location = (21.5, 11, .05)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
bpy.context.object.scale = (3000, 3000, 1)
bpy.context.object.name = "piso"
bpy.context.object.data.materials.append(material("piso", (.30, .25, .19)))
sun(4.2, 42, 28)
world = scene.world or bpy.data.worlds.new("cielo")
scene.world = world
world.use_nodes = True
sky = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
sky.inputs[0].default_value, sky.inputs[1].default_value = (.30, .55, .86, 1), .55
camera(scene, (1.5, -33, 15.5), (1.5, 1.5, 1.2), 28)

# The whole street, as assembled for the concept image.
with bpy.data.libraries.load(os.path.join(MODELS, "concepto.blend")) as (source, wanted):
    wanted.scenes = list(source.scenes)
street = wanted.scenes[0]
street.name = "Calle"
street.view_settings.view_transform = "Standard"
camera(street, (-.1, 0, 1.5), (-.1, 10, 1.5), 28)

for s in (scene, street):
    s.render.engine = "BLENDER_EEVEE"
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1600, 900, 100
bpy.context.view_layer.update()

# Open on the camera, lit and without the editing clutter.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type != "VIEW_3D":
            continue
        space = area.spaces.active
        space.shading.type = "RENDERED"
        space.overlay.show_overlays = False
        space.show_gizmo = False
        space.clip_end = 3000
        space.region_3d.view_perspective = "CAMERA"
for image in bpy.data.images:
    if image.users and not image.packed_file and image.source == "FILE":
        image.pack()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS, "galeria.blend"), compress=True)
print("SAVED", len(bpy.data.objects), "objects", [s.name for s in bpy.data.scenes])

if "look" in sys.argv:
    folder = sys.argv[sys.argv.index("look") + 1]
    for s in (scene, street):
        s.frame_set(12)
        s.render.filepath = os.path.join(folder, f"{s.name}.png")
        bpy.ops.render.render(write_still=True, scene=s.name)
