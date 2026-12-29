"""Putting pieces on a plan whose z runs to the south."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector


def at(x, z, turn=0, y=0.0):
    """A spot of the plan."""
    return Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


def stand(part, name, x=0, z=0, turn=0, y=0.0, tilt=0):
    obj = part.finish(name)
    obj.matrix_world = at(x, z, turn, y) @ Matrix.Rotation(math.radians(tilt), 4, "X")
    return obj


def again(obj, name, x, z, turn=0, y=0.0):
    """The same shape at another place."""
    new = bpy.data.objects.new(name, obj.data)
    bpy.context.scene.collection.objects.link(new)
    new.matrix_world = at(x, z, turn, y)
    return new


def centred(obj):
    """Its origin in the middle, so that the browser knows where it is."""
    if not obj.data.vertices:
        return obj
    world = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
    middle = Vector(((world.min(0) + world.max(0)) / 2)[:2].tolist() + [0])
    obj.data.transform(Matrix.Translation(-middle) @ obj.matrix_world)
    obj.matrix_world = Matrix.Translation(middle)
    return obj
