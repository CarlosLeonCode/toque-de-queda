"""The picture behind the start screen: a wet street of La Candelaria at dusk, the
father from behind, a motorbike, the lit lamps, a tower and Monserrate in the haze.

  Blender --background --python art/src/portada.py -- look <folder>
  Blender --background --python art/src/portada.py -- full <folder>
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector

import calle
import concepto
import kit
import monserrate
import padre  # its skin is in the palette from here on
from kit import Part

V = Vector
EYE, AIM, LENS = V((-.95, -1.3, 1.62)), V((.25, 10, 2.22)), 27
HAZE = "5E7084"
WARM = (1.0, .66, .33)


def bulb(at, watts, size=.12, colour=WARM):
    lamp = bpy.data.objects.new("bulb", bpy.data.lights.new("bulb", "POINT"))
    lamp.data.energy, lamp.data.shadow_soft_size, lamp.data.color = watts, size, colour
    lamp.location = at
    bpy.context.scene.collection.objects.link(lamp)


def glow(name, colour, strength):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    light, out = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
    light.inputs[0].default_value, light.inputs[1].default_value = (*colour, 1), strength
    links.new(light.outputs[0], out.inputs[0])
    return material


def pane(at, wide, high, material, turn=0):
    bpy.ops.mesh.primitive_plane_add(size=1, location=at, rotation=(math.radians(90), 0, math.radians(turn)))
    obj = bpy.context.object
    obj.scale = (wide, high, 1)
    obj.data.materials.append(material)


def lamps():
    lit = glow("lamp_lit", (1.0, .74, .42), 22)
    for i, (x, y) in enumerate(((-2.72, 9.6), (2.74, 20.2), (-2.72, 24.5))):
        post = concepto.put(calle.lamp_post(), f"post_{i}", (x, y, calle.KERB))
        post.visible_shadow = False
        bpy.context.view_layer.update()
        top = max((post.matrix_world @ v.co).z for v in post.data.vertices)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=.165, subdivisions=2, location=(x, y, top - .42))
        bpy.context.object.data.materials.append(lit)
        bpy.context.object.visible_shadow = False
        bulb((x, y, top - .42), 150 if i == 0 else 120)


def water():
    """Rain that has stayed between the cobbles: they stand out of it."""
    material = bpy.data.materials.new("rain")
    material.use_nodes = True
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (.012, .015, .02, 1)
    shader.inputs["Roughness"].default_value = .04
    for x, y, wide, long, z in ((-.95, 3.5, 1.2, .8, -.022), (-1.1, 8.4, .7, 1.1, -.022), (1.1, 13.0, .8, 1.3, -.022)):
        rng = random.Random(int(y * 10))
        part = Part()
        ring = [(x + math.cos(a) * wide * r, y + math.sin(a) * long * r, z) for a, r in ((i / 14 * math.tau, rng.uniform(.62, 1)) for i in range(14))]
        for _ in range(2):  # rounder
            ring = [p for a, b in zip(ring, ring[1:] + ring[:1]) for p in (tuple(.75 * m + .25 * n for m, n in zip(a, b)), tuple(.25 * m + .75 * n for m, n in zip(a, b)))]
        part.face(ring, "joint")
        obj = part.finish("rain")
        obj.data.materials.clear()
        obj.data.materials.append(material)


def wet():
    """The road and the pavements shine a little: it has rained."""
    made = {}
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(("road", "pavement")):
            continue
        for slot in obj.material_slots:
            if slot.material.name.startswith("wet_"):
                continue
            if slot.material not in made:
                made[slot.material] = copy = slot.material.copy()
                copy.name = "wet_" + slot.material.name
                shader = next(n for n in copy.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                for link in list(shader.inputs["Roughness"].links):
                    copy.node_tree.links.remove(link)
                shader.inputs["Roughness"].default_value = .3
            slot.material = made[slot.material]
    material = bpy.data.materials["rain"]
    for x0, x1 in ((-2.5, -.3), (.3, 2.5)):
        part = Part()
        part.face([(x0, -4, -.040), (x1, -4, -.040), (x1, 52, -.040), (x0, 52, -.040)], "joint")
        obj = part.finish("rain")
        obj.data.materials.clear()
        obj.data.materials.append(material)


def sky():
    world = bpy.context.scene.world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    new = nodes.new
    out, seen, fill, path, mix = new("ShaderNodeOutputWorld"), new("ShaderNodeBackground"), new("ShaderNodeBackground"), new("ShaderNodeLightPath"), new("ShaderNodeMixShader")
    where, split, ramp = new("ShaderNodeTexCoord"), new("ShaderNodeSeparateXYZ"), new("ShaderNodeValToRGB")
    stretch, noise, clouds, blend = new("ShaderNodeMapping"), new("ShaderNodeTexNoise"), new("ShaderNodeValToRGB"), new("ShaderNodeMixRGB")
    first, last = ramp.color_ramp.elements
    first.color, last.color, last.position = (*kit.linear("8E9DAC"), 1), (*kit.linear("3C4C60"), 1), .5
    stretch.inputs["Scale"].default_value = (1.6, 1.6, 6.5)
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 1.7, 5
    clouds.color_ramp.elements[0].position, clouds.color_ramp.elements[1].position = .42, .68
    blend.inputs[2].default_value = (*kit.linear("566779"), 1)
    links.new(where.outputs["Generated"], split.inputs[0])
    links.new(split.outputs["Z"], ramp.inputs[0])
    links.new(where.outputs["Generated"], stretch.inputs[0])
    links.new(stretch.outputs[0], noise.inputs[0])
    links.new(noise.outputs[0], clouds.inputs[0])
    links.new(clouds.outputs[0], blend.inputs[0])
    links.new(ramp.outputs[0], blend.inputs[1])
    links.new(blend.outputs[0], seen.inputs[0])
    fill.inputs[0].default_value, fill.inputs[1].default_value = (*kit.linear("8FA9CC"), 1), .46
    links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(fill.outputs[0], mix.inputs[1])
    links.new(seen.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs[0])


def haze(reach, most):
    concepto.HAZE = HAZE
    concepto.haze(reach)
    for material in kit.materials():
        tree = material.node_tree
        mix = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"].links[0].from_node
        share = mix.inputs[0].links[0].from_socket
        cap = tree.nodes.new("ShaderNodeMath")
        cap.operation, cap.inputs[1].default_value = "MULTIPLY", most
        tree.links.new(share, cap.inputs[0])
        tree.links.new(cap.outputs[0], mix.inputs[0])


def father(at, turn):
    objects = concepto.bring("padre")
    print("PADRE", [(o.name, o.type) for o in objects], [a.name for a in bpy.data.actions][:8])
    keep = ("padre_mesh", "carga_canguro")
    rig = next(o for o in objects if o.type == "ARMATURE")
    for obj in objects:
        if obj.type == "MESH" and obj.name.split(".")[0] not in keep:
            obj.hide_render = True
    idle = next((a for a in bpy.data.actions if a.name.split(".")[0] == "idle"), None)
    if idle:
        rig.animation_data_create().action = idle
    rig.location, rig.rotation_euler = at, (0, 0, math.radians(turn))


def build():
    concepto.ground()
    concepto.row(-1, -1.6, ["casa_blanca", "casa_candelaria", "casa_blanca", "casa_ocre"])
    concepto.row(1, -3.4, ["casa_terracota", "casa_candelaria_b", "casa_ocre", "casa_blanca"])
    concepto.far_side()
    for obj in bpy.context.scene.objects:
        if obj.name.startswith("monserrate") and not obj.parent:
            obj.location = (-85, 760, 0)
    tower = concepto.bring("torre_fachada")
    concepto.place(tower, (17.5, 70, 0), 8)
    print("TOWER", [(o.name, o.parent and o.parent.name) for o in tower][:12])
    concepto.place(concepto.bring("moto"), (2.0, 5.3, 0), 152)
    father((.86, 3.9, 0), 172)
    kit.stage()
    bpy.data.objects.remove(bpy.data.objects["stage_ground"])
    sun = bpy.data.objects["sun"]
    sun.rotation_euler = V((.42, .5, -.76)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy, sun.data.color, sun.data.angle = .45, (.72, .82, 1.0), math.radians(12)
    water()
    lamps()
    # The lamps on the walls light their own piece of wall.
    lit = bpy.data.materials["lamp_lit"]
    bpy.context.view_layer.update()
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and "lamp" in obj.name and not obj.name.startswith(("post", "lamp_post")) and obj.matrix_world.translation.y < 60:
            obj.visible_shadow = False
            spots = [obj.matrix_world @ V(c) for c in obj.bound_box]
            # The lantern hangs from the end of its arm, over the street.
            side = math.copysign(1, spots[0].x)
            middle = V((min(abs(c.x) for c in spots) * side + .12 * side, sum(c.y for c in spots) / 8, min(c.z for c in spots) + .2))
            bpy.ops.mesh.primitive_ico_sphere_add(radius=.08, subdivisions=2, location=middle)
            bpy.context.object.data.materials.append(lit)
            bpy.context.object.visible_shadow = False
            bulb((middle.x - math.copysign(.16, middle.x), middle.y, middle.z - .05), 26, .06)
    haze(120, .80)
    wet()
    sky()
    church = next(o for o in bpy.context.scene.objects if o.name.startswith("monserrate_church"))
    spots = [church.matrix_world @ V(c) for c in church.bound_box]
    bulb(sum(spots, V()) / 8 + V((-6, -34, 4)), 4.5e5, 3)


def shoot(path, size, samples):
    scene = bpy.context.scene
    kit.shoot(path, EYE, AIM, LENS, (64, 36), 1)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = float(os.environ.get("ZP_EXPOSURE", "0.62"))
    scene.cycles.samples = samples
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.camera.data.clip_end = 5000
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    kit.reset()
    mode, folder = kit.args()
    build()
    shoot(os.path.join(folder, f"portada-{mode}.png"), *(((960, 540), 24) if mode == "look" else ((1920, 1080), 128)))
