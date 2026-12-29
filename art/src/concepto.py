"""Concept scene: a La Candelaria street on Day 23, late in the afternoon.

Assembled from the kit in this folder. The camera looks along +Y, east,
towards Monserrate, with the low sun behind it and to the left.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix, Vector

import bus_articulado
import calle
import carrito_arepas as cart
import casa_candelaria
import casas
import kit
import monserrate
import taxi
import zombies_fondo
from kit import Part

V = Vector
FRONT = calle.ROAD / 2 + calle.WALK           # distance from the axis to the facades
EYE, LENS, SHIFT = V((-.10, 0, 1.50)), 28, -.030
SUN = tuple(map(float, os.environ.get("ZP_SUN", "24,30").split(",")))                                # elevation and azimuth off the street axis
HAZE = "A9CDE6"


def place(objects, at, turn=0, tilt=(0, 0)):
    root = objects[0]
    root.location = at
    root.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(turn))
    return objects


def put(part, name, at, turn=(0, 0, 0), scale=1):
    obj = part.finish(name)
    obj.location = at
    obj.rotation_euler = [math.radians(a) for a in turn]
    obj.scale = (scale,) * 3
    return obj


def rest(x, y, radius=.07):
    """Height of the paving under a small object, measured on the meshes."""
    view = bpy.context.evaluated_depsgraph_get()
    hits = []
    for dx, dy in ((0, 0), (radius, 0), (-radius, 0), (0, radius), (0, -radius)):
        ok, spot, *_ = bpy.context.scene.ray_cast(view, V((x + dx, y + dy, .5)), V((0, 0, -1)))
        hits.append(spot.z if ok else 0)
    return max(hits)


def copies(source, name, spots):
    """Instances that share one mesh; `source` itself takes the first spot."""
    for i, (at, turn) in enumerate(spots):
        obj = source if i == 0 else bpy.data.objects.new(f"{name}_{i}", source.data)
        if i:
            bpy.context.scene.collection.objects.link(obj)
        obj.location = at
        obj.rotation_euler = (0, 0, math.radians(turn))


def bring(name):
    """Append a finished model and share this scene's materials."""
    with bpy.data.libraries.load(os.path.join(kit.MODELS, f"{name}.blend")) as (there, here):
        here.objects = there.objects
    shared = {m.name: m for m in kit.materials()}
    for obj in here.objects:
        bpy.context.scene.collection.objects.link(obj)
        for slot in obj.material_slots:
            slot.material = shared[slot.material.name.split(".")[0]]
    return sorted(here.objects, key=lambda o: o.parent is not None)


def row(side, start, names):
    """Houses wall to wall along the street; `side` is -1 (left) or 1."""
    y = start
    for i, name in enumerate(names):
        half = casas.LAYOUTS[name]["W"] if name in casas.LAYOUTS else casa_candelaria.W
        at = (side * (FRONT + 2.6), y + half, 0)
        label = f"{name}_{'left' if side < 0 else 'right'}_{i}"
        if name in casas.LAYOUTS:
            casas.build(name, at, -90 * side, label)
        else:
            place(casa_candelaria.build(name), at, -90 * side)
        y += half * 2
    return y


def ground():
    roads = [calle.road(1).finish("road_a"), calle.road(2, holes=((1.45, .6, .36),)).finish("road_b"), calle.road(3).finish("road_c")]
    spots = [[], [], []]
    for i in range(-1, 14):
        spots[(i * 2 + (i // 3)) % 3].append(((0, 2 + i * 4, 0), 180 * (i % 2)))
    for mesh, where in zip(roads, spots):
        copies(mesh, mesh.name, where)
    walks = [calle.pavement(3).finish("pavement_a"), calle.pavement(4, True).finish("pavement_b")]
    spots = [[], []]
    for i in range(-1, 5):
        for s in (-1, 1):
            spots[(i + (s > 0)) % 2].append(((s * calle.ROAD / 2, 2 + i * 4, 0), 0 if s > 0 else 180))
    for mesh, where in zip(walks, spots):
        copies(mesh, mesh.name, where)
    # Cross street: the same cobbles on both flanks of the junction.
    wide = calle.road(5).finish("road_cross")
    copies(wide, "road_cross", [((s * (calle.ROAD * k), 2 + i * 4, 0), 180 * ((i + k) % 2)) for s in (-1, 1) for k in (1, 2, 3) for i in (5, 6, 7, 8)])
    base = Part()
    base.face([(-400, -40, -.08), (400, -40, -.08), (400, 560, -.08), (-400, 560, -.08)], "joint")
    base.finish("earth")


def overturned_cart(at, turn):
    """The arepa cart upside down; what it carried is placed by litter()."""
    root = kit.empty("cart_overturned")
    body = cart.cabinet(case=False).finish("cart_body", root)
    wheels = [cart.wheel().finish(f"cart_wheel_{i}", root) for i in range(2)]
    for obj, s in zip(wheels, (-1, 1)):
        obj.location = (cart.AXLE[0], s * (cart.W / 2 + .075), cart.AXLE[1])
        obj.rotation_euler = (0, math.radians((8, 74)[s > 0]), 0)
    # Flat on its counter, wheels in the air and the lettering upside down.
    root.rotation_euler = (math.radians(180), 0, math.radians(turn))
    bpy.context.view_layer.update()
    low = min((o.matrix_world @ v.co).z for o in [body] + wheels for v in o.data.vertices)
    root.location = V(at) - V((0, 0, low + .045))


def litter():
    rng = random.Random(31)
    spin = lambda: rng.uniform(0, 360)
    put(cart.cylinder(), "gas", (.40, 7.0, .13), (90, 0, 128))
    put(cart.griddle(), "griddle", (.55, 5.05, -.02), (0, 0, 30))
    for x, y, bitten in ((.30, 4.25, True), (.72, 4.40, False), (-.02, 4.85, False), (1.05, 4.62, False), (.20, 5.55, False), (1.02, 5.35, False), (-.10, 6.15, True), (1.42, 4.40, False)):
        one = Part()
        cart.arepa(one, (0, 0, 0), .075, bitten=bitten)
        put(one, "arepa", (x, y, rest(x, y) + .004), (rng.uniform(-6, 6), rng.uniform(-6, 6), spin()))
    put(calle.drain(), "drain", (-.90, 7.90, -.012))
    put(calle.crate(), "crate_a", (3.18, 6.15, calle.KERB), (0, 0, 14))
    put(calle.crate(), "crate_b", (3.25, 6.22, calle.KERB + .30), (0, 0, -9))
    put(calle.crate(), "crate_c", (-2.10, 12.3, .17), (90, 0, 34))
    put(calle.rubbish_bag(6), "bag_a", (3.36, 7.00, calle.KERB), (0, 0, 40), 1.1)
    put(calle.rubbish_bag(9), "bag_b", (2.98, 7.30, calle.KERB), (6, 0, 160))
    put(calle.bottle_crate(), "bottles", (3.12, 5.45, calle.KERB), (0, 0, 68))
    for i, (x, y) in enumerate(((-.35, 7.4), (-.9, 10.4), (-1.7, 13.2), (2.75, 4.5))):
        put(calle.newspaper(20 + i), f"paper_{i}", (x, y, rest(x, y, .2) + .006), (0, 0, spin()))


def posts():
    left, far = (-2.72, 15.4), (-7.5, 37.0)
    for i, (x, y) in enumerate((left, far)):
        put(calle.utility_pole(), f"pole_{i}", (x, y, .10), (0, 0, 0))
    for i, (x, y) in enumerate(((2.74, 17.6),)):
        put(calle.lamp_post(), f"lamp_post_{i}", (x, y, calle.KERB))
    wires = Part()
    for k, (x, z) in enumerate(calle.HOOKS):
        calle.cable(wires, (left[0] + x, left[1] - .13, z + .1), (far[0] + x, far[1] - .13, z + .1), .32 + .05 * (k % 3))
        calle.cable(wires, (left[0] + x, left[1] - .13, z + .1), (left[0] + x - .1, -9, z + .1), .55 + .06 * (k % 3))
    calle.cable(wires, (left[0], left[1] - .13, 6.15), (FRONT - .02, 11.4, 5.05), .28)
    wires.finish("cables")


def far_side():
    """Low houses across the junction, trees and the mountain."""
    x = -17.5
    ochre = dict(casas.LAYOUTS["casa_ocre"]["colors"])
    for i, (name, changes) in enumerate((("casa_verde", {}), ("casa_ocre", {}), ("casa_terracota", dict(sign=None, colors=ochre)), ("casa_terracota", dict(sign=None)), ("casa_verde", {}), ("casa_blanca", {}))):
        half = casas.LAYOUTS[name]["W"]
        casas.build(name, (x + half, 39.6, 0), 0, f"far_{i}_{name}", **changes)
        x += half * 2
    trees = Part()
    rng = random.Random(77)
    for i in range(46):
        monserrate.tree(trees, (rng.uniform(-34, 34), rng.uniform(50, 74), rng.uniform(.5, 2.5)), rng.uniform(3.6, 5.6), rng)
    trees.finish("far_trees")
    place(monserrate.build(), (0, 1120, 0))


def lighting():
    kit.stage()
    bpy.data.objects.remove(bpy.data.objects["stage_ground"])
    sun = bpy.data.objects["sun"]
    up, side = map(math.radians, SUN)
    heading = V((math.sin(side) * math.cos(up), math.cos(side) * math.cos(up), -math.sin(up)))
    sun.rotation_euler = heading.to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 7.0
    sun.data.color = (1.0, .82, .58)
    sun.data.angle = math.radians(.8)
    fill = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND" and abs(n.inputs[1].default_value - .75) < 1e-6)
    fill.inputs[1].default_value = 1.10
    # Daylight from the back yard of the looted shop.
    for x, y, watts in ((-5.6, 15.3, 60), (-5.1, 21.3, 25)):
        lamp = bpy.data.objects.new("shop_light", bpy.data.lights.new("shop_light", "AREA"))
        lamp.data.energy, lamp.data.size = watts, 1.2
        lamp.data.color = (1.0, .90, .74)
        lamp.location = (x, y, 2.9 if y < 18 else 2.3)
        bpy.context.scene.collection.objects.link(lamp)
    # Clear sky: a soft gradient from the horizon up.
    nodes, links = bpy.context.scene.world.node_tree.nodes, bpy.context.scene.world.node_tree.links
    seen = next(n for n in nodes if n.type == "BACKGROUND" and abs(n.inputs[1].default_value - 1) < 1e-6)
    where, split, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*kit.linear("86D2F6"), 1)
    ramp.color_ramp.elements[1].color = (*kit.linear("2C9CEA"), 1)
    ramp.color_ramp.elements[1].position = .36
    links.new(where.outputs["Generated"], split.inputs[0])
    links.new(split.outputs["Z"], ramp.inputs[0])
    links.new(ramp.outputs[0], seen.inputs[0])


def haze(reach=2900):
    """Light aerial perspective: blend towards the horizon colour with depth."""
    for material in kit.materials():
        tree = material.node_tree
        nodes, links = tree.nodes, tree.links
        out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
        shader = out.inputs["Surface"].links[0].from_socket
        depth, scale, power, invert = nodes.new("ShaderNodeCameraData"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath")
        scale.operation, scale.inputs[1].default_value = "MULTIPLY", -1 / reach
        power.operation = "EXPONENT"
        invert.operation, invert.inputs[0].default_value = "SUBTRACT", 1
        air, mix = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeMixShader")
        air.inputs[0].default_value = (*kit.linear(HAZE), 1)
        links.new(depth.outputs["View Distance"], scale.inputs[0])
        links.new(scale.outputs[0], power.inputs[0])
        links.new(power.outputs[0], invert.inputs[1])
        links.new(invert.outputs[0], mix.inputs[0])
        links.new(shader, mix.inputs[1])
        links.new(air.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], out.inputs["Surface"])


def build():
    ground()
    row(-1, 5.05, ["casa_blanca", "casa_terracota", "casa_verde"])
    row(1, 2.4, ["casa_ocre", "casa_candelaria", "casa_candelaria_b"])
    far_side()
    posts()
    litter()
    overturned_cart((1.76, 5.0, 0), 10)
    place(taxi.build((0, 52)), (1.10, 12.4, 0), 8)
    bus = place(bus_articulado.build(34), (5.0, 29.4, 0), -45)
    hero = place(bring("zombie_ruana"), (-1.57, 4.35, 0), 14)
    place(zombies_fondo.build("zombie_hincha"), (-1.0, 13.9, 0), 10)
    place(zombies_fondo.build("zombie_senora"), (-2.36, 17.2, 0), 10)
    lighting()
    haze()
    return hero, bus


def camera(size, samples, path):
    scene = bpy.context.scene
    cam = scene.camera or bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    if not scene.camera:
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.shift_y = SHIFT
    kit.shoot(path, EYE, EYE + V((0, 10, 0)), LENS, size, samples)


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    build()
    print("STATS", kit.stats([o for o in bpy.context.scene.objects if o.type == "MESH"]))
    if wanted and wanted[0] == "look":
        camera((1280, 720), 32, os.path.join(wanted[1], "scene.png"))
    elif wanted and wanted[0] == "full":
        camera((2560, 1440), 48, os.path.join(wanted[1], "full.png"))
    else:
        kit.save_blend("concepto")
        camera((2560, 1440), 256, os.path.join(os.path.dirname(kit.ROOT), "concept", "style-09-blender.png"))
