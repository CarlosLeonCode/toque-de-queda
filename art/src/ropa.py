"""Clothes for the father, each one a mesh skinned to the bones of padre.glb.

Nothing here has a skeleton of its own making: bones, rest pose and clips come
from padre.py. The ruana is simulated once over his whole repertoire and then
translated into bone weights that follow the simulation as closely as they can.

Run: Blender --background --factory-startup --python ropa.py [-- look DIR OUTFIT SHOT... | -- loose DIR | -- check | -- preview]
OUTFIT is a list of garments joined by "+"; a SHOT is clip:frame:view, as in padre.py.
"""
import json
import math
import os
import struct
import sys
import tempfile
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils.kdtree import KDTree

import kit
import objetos
import padre
import zombie_ruana as base
from kit import Part, frame, text
from objetos import UP, disc, flat, rect, rod
from padre import BONES, CLIPS, SIDES, joint, smooth

V = Vector
INDEX = {b: i for i, b in enumerate(BONES)}
HEADS = np.array([joint(b) for b in BONES])
CACHE = os.environ.get("ZP_RUANA")      # a file that saves the simulation between trials


# -- the father in numbers ------------------------------------------------------
def moment(pose):
    """Rotation and shift of every bone, away from the standing pose."""
    turns = np.array([np.array(pose.turn[b]) for b in BONES])
    places = np.array([np.array(pose.place(b)) for b in BONES])
    return turns, places - np.einsum("bij,bj->bi", turns, HEADS)


def standing():
    pose = padre.Pose()
    pose.turn = {b: Matrix.Identity(3) for b in BONES}
    return pose


def clip_pose(name, frame_):
    frames, make = CLIPS[name]
    return make((frame_ % frames) / frames)


def between(a, b, t):
    pose = padre.Pose()
    pose.turn = {n: a.turn[n].to_quaternion().slerp(b.turn[n].to_quaternion(), t).to_matrix() for n in BONES}
    pose.hips = a.hips.lerp(b.hips, t)
    return pose


def table(weigh, points):
    """Weights as a matrix: four bones at most, adding up to one."""
    out = np.zeros((len(points), len(BONES)))
    for n, q in enumerate(points):
        found = sorted(((w, b) for b, w in weigh(V(q)).items() if w > .004), reverse=True)[:4]
        for w, b in found:
            out[n, INDEX[b]] = w
    return out / out.sum(1, keepdims=True)


def carry(points, weights, now):
    turns, shifts = now
    each = np.einsum("bij,nj->nbi", turns, points) + shifts
    return np.einsum("nb,nbi->ni", weights, each)


class Piece:
    """Points, triangles and weights of one part."""

    def __init__(self, part, weigh):
        bm = part.bm
        bm.verts.index_update()
        self.points = np.array([v.co for v in bm.verts])
        self.faces = [[v.index for v in f.verts] for f in bm.faces]
        self.weights = weigh if isinstance(weigh, np.ndarray) else table(weigh, self.points)

    def tree(self, now=None):
        points = self.points if now is None else carry(self.points, self.weights, now)
        return BVHTree.FromPolygons([V(p) for p in points], self.faces)


def skin_pack(q):
    """As in padre.build(): straps on the jacket, bag on its own bone."""
    if q.y > .115:
        return {"pack": 1}
    t = smooth(.0, .115, q.y)
    return {**{k: v * (1 - t) for k, v in padre.skin_torso(q).items()}, "pack": t}


def body_parts(hands=True, load=False):
    """The father as padre.py builds him, piece by piece; his hands may stay out of it.

    `load` adds what he carries under a ruana: the straps of the backpack and the carriel.
    """
    out = {"torso": Piece(padre.torso(), padre.skin_torso), "pelvis": Piece(padre.pelvis(), lambda q: {"hips": 1})}
    for side in SIDES:
        out[f"arm_{side}"] = Piece(padre.arm(side), padre.skin_arm(side))
        out[f"leg_{side}"] = Piece(padre.leg(side), (lambda s: lambda q: padre.along(s, q, ("thigh", "shin"), (.075,)))(side))
        if not hands:
            piece, wrist = out[f"arm_{side}"], INDEX[f"hand.{side}"]
            piece.faces = [f for f in piece.faces if piece.weights[f][:, wrist].max() < .2]
    if load:
        out["straps"] = Piece(padre.backpack(), skin_pack)
        out["straps"].faces = [f for f in out["straps"].faces if out["straps"].points[f][:, 1].max() < .115]
        part, (points, weights) = carriel()
        tree = KDTree(len(points))
        for n, q in enumerate(points):
            tree.insert(q, n)
        tree.balance()
        out["carriel"] = Piece(part, np.array([weights[tree.find(v.co)[1]] for v in part.bm.verts]))
    return out


def depth(tree, q):
    """Signed distance to a closed piece, and the way out."""
    spot, normal, _, d = tree.find_nearest(q)
    inside = (q - spot).dot(normal) < 0
    way = (spot - q) if inside else (q - spot)
    return (-d if inside else d), (way.normalized() if d > 1e-6 else normal), normal


# -- the ruana --------------------------------------------------------------------
CELL = .0325
OVERLAP = .06
SLIT = True                                     # open all the way down the front
SIDE, FRONT, BACK, HOLE = 18, 19, 23, 4         # from the middle of the neck, in cells
SPOTS = [(c, f) for c, step, frames in (("idle", 240, 240), ("walk", 4, 44), ("run", 2, 36), ("crouch_walk", 5, 60), ("crouch_idle", 240, 240), ("jump", 4, 64), ("fall", 18, 72)) for f in range(0, frames, step)]
# The long take of the simulation: clip, frames to get into it, frames of it.
TAKES = (("idle", 30, 60), ("walk", 16, 88), ("run", 16, 72), ("crouch_walk", 26, 120), ("crouch_idle", 16, 60), ("jump", 26, 64), ("fall", 12, 72))
FAN = np.array([(math.cos(math.tau * k / 48), math.sin(math.tau * k / 48)) for k in range(48)])
LEVELS, DROP = 30, .030


def collar_ring(i, j, flank):
    """Where the neck of the ruana lies: round the sheepskin, open in a V in front."""
    a = math.atan2(j, i)
    s, c = math.sin(a), math.cos(a)
    if s >= 0:
        return V((.134 * c, .012 + .118 * s, 1.446 - .004 * s))
    f = -s
    x = .134 * c if j != -HOLE else i / HOLE * .104 + flank * .010
    return V((x, .012 - .166 * f ** 1.2, 1.446 - .062 * f ** 1.5 - (.075 * (1 - abs(i) / HOLE) if j == -HOLE else 0)))


def flat_spot(i, j, flank=0):
    """Grid corner on the blanket as it was woven, its four corners a little rounded.

    The two halves of the front are cut wide enough to meet once the arms have taken their share.
    """
    u, v = i / SIDE, j / (BACK if j > 0 else FRONT)
    side = flank or (1 if i > 0 else -1)
    lap = OVERLAP * max(0, -j - HOLE) / (FRONT - HOLE) * (1 - abs(u)) if SLIT else 0
    return i * CELL * math.sqrt(1 - .24 * v * v) - side * lap, j * CELL * math.sqrt(1 - .24 * u * u)


def samples():
    """Points all over what the ruana has to cover, with their weights."""
    points, weights = [], []
    for name, piece in body_parts(load=True).items():
        rng = np.random.default_rng(1)
        for f in piece.faces:
            q = piece.points[f]
            if name.startswith("arm") and piece.weights[f][:, INDEX["hand." + name[-1]]].max() > .6 or name.startswith("leg") and q[:, 2].min() < .45:
                continue
            count = max(2, int(np.ptp(q, axis=0).max() / .025))
            mix = rng.dirichlet(np.ones(len(f)) * .7, count)
            points.append(mix @ q)
            weights.append(mix @ piece.weights[f])
    return np.vstack(points), np.vstack(weights)


def envelope(points, now, margin=.026, fall=.30):
    """Tent over the father: what a heavy cloth cannot get past in this pose.

    Every level is the convex outline of what is there or above it, so that nothing
    falls between an arm and the body.
    """
    turns, shifts = now
    chest = INDEX["chest"]
    neck = turns[chest] @ np.array((0, .005, 1.470)) + shifts[chest]
    rows, reach = [], None
    for k in range(LEVELS):
        z = neck[2] - .012 - k * DROP
        near = points[np.abs(points[:, 2] - z) < DROP * .75]
        here = (near[:, :2] @ FAN.T).max(0) + margin if len(near) > 3 else neck[:2] @ FAN.T + .05
        reach = here if reach is None else np.maximum(here, reach - fall * DROP)
        left, right, front_, back = reach[24], reach[0], reach[36], reach[12]
        c = np.array(((right - left) / 2, (back - front_) / 2))
        local = reach - FAN @ c
        cos = FAN @ FAN.T
        with np.errstate(divide="ignore"):
            r = np.where(cos > .05, local[None, :] / np.maximum(cos, .05), 9).min(1)
        rows.append(np.column_stack((c + FAN * r[:, None], np.full(48, z))))
    return np.vstack(rows)


def film(obj, takes, folder):
    """Play a list of point sets on a mesh, one per frame, ahead of its other modifiers."""
    path = os.path.join(folder, obj.name + ".pc2")
    data = np.asarray(takes, dtype="<f4")
    with open(path, "wb") as f:
        f.write(struct.pack("<12siiffi", b"POINTCACHE2\0", 1, data.shape[1], 1.0, 1.0, data.shape[0]))
        f.write(data.tobytes())
    mod = obj.modifiers.new("film", "MESH_CACHE")
    mod.cache_format, mod.filepath, mod.frame_start = "PC2", path, 1
    mod.forward_axis, mod.up_axis = "POS_Y", "POS_Z"


def corner(index, i, j, right):
    return index.get((i, j, 0), index.get((i, j, 1 if right else -1)))


def simulate():
    """Lay the blanket on the standing father, then walk him through every clip.

    Returns the grid keys, the standing drape and one drape per entry of SPOTS.
    """
    if CACHE and os.path.exists(CACHE):
        kept = np.load(CACHE)
        return [tuple(k) for k in kept["keys"]], kept["rest"], kept["drapes"]
    scene = bpy.context.scene
    # One long take: stand, then two rounds of each gait and one of the rest, with a passage before each.
    take, notes = [standing()] * 60, {}
    for name, passage, frames in TAKES:
        length, still = CLIPS[name][0], name.endswith("idle")
        first = clip_pose(name, 0)
        last = take[-1]
        take += [between(last, first, smooth(0, 1, (k + 1) / (passage + 1))) for k in range(passage)]
        begin = len(take)
        take += [first if still else clip_pose(name, k) for k in range(frames)]
        for clip, f in SPOTS:
            if clip == name:
                notes[clip, f] = len(take) if still else begin + (length if frames > length else 0) + f + 1
    moments = [moment(pose) for pose in take]
    points, weights = samples()
    tents = [envelope(carry(points, weights, now), now) for now in moments]
    # Two frames of smoothing on either side: wool does not twitch.
    tents = [np.mean(tents[max(0, n - 2):n + 3], axis=0) for n in range(len(tents))]
    faces = [(k * 48 + a, (k + 1) * 48 + a, (k + 1) * 48 + (a + 1) % 48, k * 48 + (a + 1) % 48) for k in range(LEVELS - 1) for a in range(48)] + [tuple(range(48))]
    mesh = bpy.data.meshes.new("tent")
    mesh.from_pydata([V(q) for q in tents[0]], [], faces)
    tent = bpy.data.objects.new("tent", mesh)
    scene.collection.objects.link(tent)
    shelf = tempfile.TemporaryDirectory()
    film(tent, tents, shelf.name)
    tent.modifiers.new("hit", "COLLISION")
    tent.collision.thickness_outer = .004
    tent.collision.thickness_inner = .06
    tent.collision.cloth_friction = 3

    keys, verts, faces, index = [], [], [], {}
    for i in range(-SIDE, SIDE + 1):
        for j in range(-FRONT, BACK + 1):
            if abs(i) < HOLE and abs(j) < HOLE:
                continue
            # Open all the way down the front (y < 0), so the middle has two edges.
            for flank in ((-1, 1) if SLIT and i == 0 and j < 0 else (0,)):
                index[i, j, flank] = len(keys)
                keys.append((i, j, flank))
                x, y = flat_spot(i, j, flank)
                verts.append(collar_ring(i, j, flank) if max(abs(i), abs(j)) == HOLE else V((x, y, 1.492 - .10 * max(0, abs(x) - .20))))
    for i in range(-SIDE, SIDE):
        for j in range(-FRONT, BACK):
            quad = [corner(index, a, b, i >= 0) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if None not in quad:
                faces.append(quad)
    mesh = bpy.data.meshes.new("cloth")
    mesh.from_pydata(verts, [], faces)
    cloth = bpy.data.objects.new("cloth", mesh)
    scene.collection.objects.link(cloth)
    pins = [n for (i, j, _), n in index.items() if max(abs(i), abs(j)) == HOLE]
    cloth.vertex_groups.new(name="pin").add(pins, 1.0, "REPLACE")
    # The neck rides on the chest bone.
    chest, seat = INDEX["chest"], np.array(verts)
    film(cloth, [seat @ turns[chest].T + shifts[chest] for turns, shifts in moments], shelf.name)
    mod = cloth.modifiers.new("cloth", "CLOTH")
    s = mod.settings
    s.quality = 7
    s.time_scale = 25 / padre.FPS * 1.6
    s.vertex_group_mass = "pin"
    s.mass = .8
    s.tension_stiffness = s.compression_stiffness = 40
    s.shear_stiffness = 4
    s.bending_stiffness = .8
    s.air_damping = 1.5
    s.tension_damping = s.compression_damping = s.shear_damping = 15
    mod.collision_settings.collision_quality = 3
    mod.collision_settings.distance_min = .006
    mod.collision_settings.use_self_collision = False
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, len(take)
    scene.render.fps = padre.FPS
    scene.frame_start, scene.frame_end = 1, len(take)

    want = {n: k for k, n in notes.items()}
    drapes, first = {}, None
    for n in range(1, len(take) + 1):
        scene.frame_set(n)
        if n == 60 or n in want:
            shape = cloth.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            points = np.array([v.co for v in shape.vertices])
            if n == 60:
                first = points
            if n in want:
                drapes[want[n]] = points
    drapes = np.array([drapes[k] for k in SPOTS])
    if CACHE:
        np.savez(CACHE, keys=np.array(keys), rest=first, drapes=drapes)
    for obj in (cloth, tent):
        bpy.data.objects.remove(obj, do_unlink=True)
    shelf.cleanup()
    return keys, first, drapes


COLS = (0, 2, 4, 6, 8.5, 11, 12, 14, 15, 17, 18)
ROWS = (-19, -18, -16, -15, -13, -12, -9, -6, -4, -2, 0, 2, 4, 7, 10, 13, 16, 17, 19, 20, 22, 23)
MOVERS = ["hips", "spine", "chest"] + [f"{b}.{s}" for b in ("clavicle", "upper_arm", "forearm", "thigh") for s in SIDES]


def nonnegative(a, b):
    """Least squares with no negative answer (Lawson and Hanson), from normal equations."""
    n = len(b)
    x, live = np.zeros(n), np.zeros(n, bool)
    for _ in range(4 * n):
        slope = b - a @ x
        slope[live] = -1
        k = int(np.argmax(slope))
        if live.all() or slope[k] < 1e-10:
            break
        live[k] = True
        while True:
            trial = np.zeros(n)
            trial[live] = np.linalg.solve(a[np.ix_(live, live)] + np.eye(live.sum()) * 1e-9, b[live])
            if trial[live].min() > 0:
                x = trial
                break
            bad = live & (trial <= 0)
            step = np.min(x[bad] / (x[bad] - trial[bad] + 1e-15))
            x = x + step * (trial - x)
            live &= x > 1e-9
            x[~live] = 0
            if not live.any():
                break
    return x


def follow(rest, targets, moments, near, trust, soft=.02, rounds=6):
    """Rest points and bone weights whose skinning comes closest to the wanted drapes."""
    cols = [INDEX[b] for b in MOVERS]
    turns = np.array([m[0][cols] for m in moments])
    shifts = np.array([m[1][cols] for m in moments])
    n, count = len(rest), len(cols)
    rest = rest.copy()
    weights = np.zeros((n, count))
    weights[:, 2] = 1
    pull = trust[:, None]
    for turn in range(rounds):
        final = turn >= rounds - 2
        every = np.einsum("pbij,nj->pnbi", turns, rest) + shifts[:, None]
        fresh = weights.copy()
        for v in range(n):
            a = (every[:, v] * pull[:, :, None] ** .5).transpose(0, 2, 1).reshape(-1, count)
            b = (targets[:, v] * pull ** .5).reshape(-1)
            mean = weights[near[v]].mean(0)
            normal = a.T @ a + np.eye(count) * soft + 50
            right = a.T @ b + soft * mean + 50
            if final:
                keep = np.sort(np.argsort(weights[v])[-4:])
                w = np.zeros(count)
                w[keep] = nonnegative(normal[np.ix_(keep, keep)], right[keep])
            else:
                w = nonnegative(normal, right)
            fresh[v] = w / w.sum()
        weights = fresh
        # Then the best place at rest for those weights, kept close to the drape.
        r = np.einsum("nb,pbij->pnij", weights, turns)
        t = np.einsum("nb,pbi->pni", weights, shifts)
        left = np.einsum("p,pnji,pnjk->nik", trust, r, r) + np.eye(3) * trust.sum() * .15
        right = np.einsum("p,pnji,pnj->ni", trust, r, targets - t) + rest * trust.sum() * .15
        rest = np.linalg.solve(left, right[:, :, None])[:, :, 0]
    out = np.zeros((n, len(BONES)))
    out[:, cols] = weights
    return rest, out


def clearance(points, faces, trees, wanted, reach=.05):
    """How far each corner has to move for every facet to lie `wanted` outside the body."""
    push, total, worst = np.zeros_like(points), np.zeros(len(points)), 1.0
    spots = ((1, 0, 0, 0), (.25, .25, .25, .25), (.5, .5, 0, 0), (0, .5, .5, 0), (0, 0, .5, .5), (.5, 0, 0, .5))
    for f in faces:
        for mix in spots:
            mix = np.array(mix[:len(f)] if len(f) == 4 else (1 / 3,) * 3)
            q = V(mix @ points[f])
            for tree in trees:
                d, way, normal = depth(tree, q)
                if -reach < d < wanted:
                    worst = min(worst, d)
                    move = np.array(way) * (wanted - d)
                    share = mix / (mix @ mix)
                    for n, k in zip(f, share):
                        if k:
                            push[n] += move * k * mix.max()
                            total[n] += mix.max()
    return push / np.maximum(total, 1)[:, None], worst


def pokes(points, faces, rim, body, normals, wanted=.015):
    """Spots of the body that stand outside the cloth, and what the cloth has to do about it."""
    tree = BVHTree.FromPolygons([V(q) for q in points], faces)
    push, total, worst, count = np.zeros_like(points), np.zeros(len(points)), 0.0, 0
    for p, n in zip(body, normals):
        spot, m, f, _ = tree.find_nearest(V(p), .05)
        if f is None or rim[f] or m.dot(V(n)) < .1:
            continue
        out = (V(p) - spot).dot(m)
        if out > -wanted:
            if out > .001:
                worst, count = max(worst, out), count + 1
            for k in faces[f]:
                push[k] += np.array(m) * (out + wanted)
                total[k] += 1
    return push / np.maximum(total, 1)[:, None], worst, count


def skin_samples(parts):
    """Points on his trunk and sleeves, with their outward direction.

    The last list marks the forearms, which may come out in front of the ruana.
    """
    points, weights, normals, late = [], [], [], []
    free = [INDEX[f"{b}.{s}"] for b in ("thigh", "shin") for s in SIDES]
    for name, piece in parts.items():
        elbow, wrist = (joint(f"{b}.{name[-1]}") if name.startswith("arm") else V() for b in ("forearm", "hand"))
        tree = piece.tree()
        for f in piece.faces:
            q = piece.points[f]
            if q[:, 2].max() < .72 or piece.weights[f][:, free].sum(1).max() > .65:
                continue
            down = (V(q.mean(0)) - elbow).dot((wrist - elbow).normalized()) if name.startswith("arm") else 0
            if down > .19:
                continue
            n = np.cross(q[1] - q[0], q[2] - q[1])
            if np.linalg.norm(n) < 1e-9:
                continue
            mixes = [np.ones(len(f)) / len(f)] + [np.eye(len(f))[k] * .8 + .2 / len(f) for k in range(len(f))]
            for mix in mixes:
                points.append(mix @ q)
                weights.append(mix @ piece.weights[f])
                normals.append(n / np.linalg.norm(n))
                late.append(down > .08)
    return np.array(points), np.array(weights), np.array(normals), np.array(late)


def arm_samples():
    """Points on each forearm and hand with their weights."""
    out = {}
    for side in SIDES:
        piece = body_parts()[f"arm_{side}"]
        low = [INDEX[f"forearm.{side}"], INDEX[f"hand.{side}"]]
        seen = np.unique(np.concatenate([np.array(f) for f in piece.faces if piece.weights[f][:, low].sum(1).min() > .5]))
        out[side] = piece.points[seen], piece.weights[seen]
    return out


def part_front(cloth, grid, arms, now):
    """Push each front half aside where a forearm comes forward, so it leaves by the slit."""
    cloth = cloth.copy()
    for side, (points, weights) in arms.items() if SLIT else ():
        way = 1 if side == "l" else -1
        arm = carry(points, weights, now)
        half = [n for n, (i, j, k) in enumerate(grid) if j <= -HOLE and (i * way > 0 or i == 0 and k == way)]
        skin = cloth[half]
        for n in half:
            i, j, _ = grid[n]
            loose = smooth(-HOLE, -HOLE - 5, j)
            q = cloth[n]
            level = np.abs(arm[:, 2] - q[2]) < .07
            if not loose or not level.any():
                continue
            # The cloth in front at this height, and what of the arm is ahead of it.
            same = skin[np.abs(skin[:, 2] - q[2]) < .07]
            ahead = arm[level]
            ahead = ahead[ahead[:, 1] < np.median(same[:, 1]) + .05]
            if not len(ahead):
                continue
            edge, far = (ahead[:, 0] * way).max() + .035, .34
            x = q[0] * way
            if edge > 0 and x < far:
                edge = min(edge, .22)
                cloth[n, 0] = way * (x + (edge + x * (1 - edge / far) - x) * loose)
    return cloth


def turned(points, faces):
    """Positive when most of the cloth looks up and outwards."""
    return sum(np.cross(points[f[1]] - points[f[0]], points[f[2]] - points[f[1]])[2] for f in faces)


@lru_cache
def ruana_cloth():
    """Coarse blanket that follows the simulation: grid, rest points, weights, facets."""
    keys, first, drapes = simulate()
    fine = {tuple(k): n for n, k in enumerate(keys)}
    cols = sorted({-c for c in COLS} | set(COLS))
    grid = [(i, j, k) for i in cols for j in ROWS if not (abs(i) < HOLE and abs(j) < HOLE) for k in ((-1, 1) if SLIT and i == 0 and j < 0 else (0,))]
    index = {k: n for n, k in enumerate(grid)}

    # Iron out the fine creases, which a coarse blanket could only turn into splinters.
    beside = [[m for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) for m in (corner(fine, i + a, j + b, k > 0 or i + a > 0 or (i > 0)),) if m is not None] for i, j, k in fine]
    held = np.array([max(abs(i), abs(j)) == HOLE for i, j, _ in fine])

    def pick(cloth):
        for _ in range(4):
            calm = np.array([cloth[b].mean(0) for b in beside])
            cloth = np.where(held[:, None], cloth, cloth * .4 + calm * .6)
        rows = []
        for i, j, k in grid:
            pairs = {(a, b) for a in (math.floor(i), math.ceil(i)) for b in (math.floor(j), math.ceil(j))}
            rows.append(np.mean([cloth[fine[a, b, k]] for a, b in pairs], 0))
        return np.array(rows)

    faces = []
    for a, b in zip(cols, cols[1:]):
        for c, d in zip(ROWS, ROWS[1:]):
            quad = [corner(index, i, j, a >= 0) for i, j in ((a, c), (b, c), (b, d), (a, d))]
            if None not in quad and not (abs(a + b) < 2 * HOLE and abs(c + d) < 2 * HOLE):
                faces.append(quad)
    near = [set() for _ in grid]
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            near[a].add(b)
            near[b].add(a)
    near = [list(q) for q in near]
    moments = [moment(clip_pose(*k)) for k in SPOTS]
    # In the air his arms go where no blanket follows on ten bones: it gives way there, but is not cut for it.
    airborne = np.array([c in ("jump", "fall") for c, _ in SPOTS])
    trust = np.array([6.0 if c.endswith("idle") else .12 if up else 1.0 for (c, _), up in zip(SPOTS, airborne)])
    targets = np.array([pick(d) for d in drapes])
    body = body_parts(hands=False, load=True)
    trees = [[piece.tree(now) for piece in body_parts(load=True).values()] for now in moments]
    skin, bones, out, late = skin_samples(body)
    used = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            used[frozenset((a, b))] = used.get(frozenset((a, b)), 0) + 1
    rim = [any(used[frozenset((a, b))] == 1 for a, b in zip(f, f[1:] + f[:1])) for f in faces]
    if turned(pick(first), faces) < 0:
        faces = [f[::-1] for f in faces]
    arms = arm_samples()
    targets = np.array([part_front(cloth, grid, arms, now) for cloth, now in zip(targets, moments)])
    drape = targets.copy()
    rest, weights = follow(pick(first), targets, moments, near, trust)
    best = None
    for turn in range(RELAX):
        report, off = {c: [0, 0] for c in CLIPS}, []
        for p, now in enumerate(moments):
            points = carry(rest, weights, now)
            off.append(np.linalg.norm(points - drape[p], axis=1).mean())
            push, _ = clearance(points, faces, trees[p], .016)
            here = carry(skin, bones, now)
            facing = np.einsum("nb,bij,nj->ni", bones, now[0], out)
            under = ~late | (here[:, 1] > .0)
            more, deep, count = pokes(points, faces, rim, here[under], facing[under])
            trust[p] = min(trust[p] * (1.35 if count else 1), .5 if airborne[p] else 12)
            note = report[SPOTS[p][0]]
            note[0], note[1] = max(note[0], deep), max(note[1], count)
            targets[p] += push * .6 + more * .7
        print("RUANA round", turn, "gap to the drape %.3f" % np.mean(off), " ".join("%s %.0f mm x%d" % (c, d * 1000, n) for c, (d, n) in report.items()))
        score = sum((d * 1000 + n) * (.1 if c in ("jump", "fall") else 1) for c, (d, n) in report.items())
        if best is None or score < best[0]:
            best = score, rest, weights
        if turn < RELAX - 1:
            rest, weights = follow(rest, targets, moments, near, trust, rounds=3)
    _, rest, weights = best
    return grid, index, rest, weights, faces


RELAX = 9


def ruana(tone=None):
    """Undyed wool with a dark and ochre border; returns the part and its weights.

    `tone(i, j)` gives another colour to the facet at i cells across and j along.
    """
    grid, index, rest, weights, faces = cloth_once()
    p = Part()
    verts = [p.bm.verts.new(q) for q in rest]

    def rank(i, j):
        """Cells to the nearest hem."""
        return min(SIDE - abs(i), (BACK if j > 0 else FRONT) - abs(j))

    outer = []
    for f in faces:
        i, j = (sum(grid[n][k] for n in f) / 4 for k in (0, 1))
        edge = rank(i, j)
        face = p.bm.faces.new([verts[n] for n in f])
        outer += p.paint([face], tone(i, j) if tone else "wool_dk" if edge < 1 or 3 < edge < 4 else "arepa_dk" if edge < 3 else "wool" if 6 < edge < 7 else "wool_lt")
    p.bm.normal_update()
    if sum(f.normal.z * f.calc_area() for f in outer) < 0:
        bmesh.ops.reverse_faces(p.bm, faces=outer)
        p.bm.normal_update()
    # The hem is as thick as a blanket and turns in underneath.
    points, known = [np.array(q) for q in rest], [w for w in weights]
    normals = {v: v.normal.copy() for v in verts}
    number = {v: n for n, v in enumerate(verts)}
    rim = [e for e in p.bm.edges if len(e.link_faces) == 1]
    on_rim = {v for e in rim for v in e.verts}
    under, inside = {}, {}
    for v in on_rim:
        n = number[v]
        deep = [number[u] for f in v.link_faces for u in f.verts if u not in on_rim] or [n]
        q, w = np.mean([points[m] for m in deep], 0), np.mean([known[m] for m in deep], 0)
        for store, k, sunk in ((under, 0, .016), (inside, .55, .020)):
            spot = points[n] * (1 - k) + q * k - np.array(normals[v]) * sunk
            store[v] = p.bm.verts.new(spot)
            points.append(spot)
            known.append(known[n] * (1 - k) + w * k)
    for e in rim:
        loop = next(l for l in e.link_faces[0].loops if l.edge == e)
        a, b = loop.vert, loop.link_loop_next.vert
        p.paint([p.bm.faces.new([b, a, under[a], under[b]])], "wool_dk")
        p.paint([p.bm.faces.new([under[b], under[a], inside[a], inside[b]])], "cover_dk")
    return p, (np.array(points), np.array(known))


# -- bands that lie on a body -----------------------------------------------------
def meet(sources, origin, core):
    """Outermost surface on the way from `origin` to `core`: distance from the core and weights."""
    best = None
    way = (core - origin).normalized()
    for tree, points, faces, weights in sources:
        spot, _, f, _ = tree.ray_cast(origin, way)
        if spot is None or (spot - origin).length > (core - origin).length:
            continue
        r = (spot - core).length
        if best is None or r > best[0]:
            near = np.array(poly_3d_calc([V(points[n]) for n in faces[f]], spot))
            best = r, (near[:, None] * weights[faces[f]]).sum(0) / near.sum()
    return best


def source(piece):
    return piece.tree(), piece.points, piece.faces, piece.weights


def band(sources, core, u, v, start, stop, count, half, lift, blur=4):
    """Taut strap round `core` in the plane of u and v, between two angles in degrees.

    Returns stations of two edge points with their outward heading, and weights.
    """
    core, u, v = V(core), V(u).normalized(), V(v).normalized()
    n = u.cross(v).normalized()
    fine = np.radians(np.linspace(start, stop, 96))
    edges, rows = [], []
    for edge in (-half, half):
        middle = core + n * edge
        hits = [meet(sources, middle + (u * math.cos(a) + v * math.sin(a)) * .7, middle) for a in fine]
        known = [k for k, h in enumerate(hits) if h]
        r = np.array([hits[k][0] for k in known])
        # Pulled tight: the strap bridges every hollow.
        support = np.array([(r * np.cos(fine[known] - a))[np.cos(fine[known] - a) > 0].max() for a in fine])
        out = []
        for a in fine:
            turned_ = np.cos(fine - a)
            out.append((support[turned_ > .2] / turned_[turned_ > .2]).min() + lift)
        edges.append((middle, np.array(out)))
        rows.append(np.array([hits[known[int(np.argmin(np.abs(np.array(known) - k)))]][1] for k in range(len(fine))]))
    weights = np.mean(rows, 0)
    weights = np.array([weights[max(0, k - blur):k + blur + 1].mean(0) for k in range(len(fine))])
    stations = []
    for k in np.linspace(0, len(fine) - 1, count).round().astype(int):
        d = u * math.cos(fine[k]) + v * math.sin(fine[k])
        stations.append(([m + d * r[k] for m, r in edges], d, weights[k]))
    return stations


def ribbon(p, stations, thick, color, known, colors=None):
    """Mesh of a strap; adds its points and weights to `known`."""
    rings = []
    for (a, b), d, w in stations:
        ring = [a, b, b - d * thick, a - d * thick]
        rings.append(ring)
        for q in ring:
            known[0].append(np.array(q))
            known[1].append(np.array(w))
    return p.loft(rings, color, colors=colors)


def row(**bones):
    out = np.zeros(len(BONES))
    for b, w in bones.items():
        out[INDEX[b.replace("_l", ".l").replace("_r", ".r")]] = w
    return out


def tirantes_ruana():
    """The straps of the big backpack once more, on top of the ruana."""
    return straps_over("tile_d", .117, .157, 1.345, .019)


def tirantes_ruana_chico():
    """The same for the small one."""
    return straps_over("blue_wood_dk", .076, .112, 1.318, .017)


@lru_cache(None)
def cloth_once():
    return ruana_cloth()


def straps_over(color, inner, outer, height, half):
    """Straps that come over the ruana and end in the top of a bag, between two distances from the middle."""
    _, _, rest, weights, faces = cloth_once()
    cloth = [(BVHTree.FromPolygons([V(q) for q in rest], faces), rest, faces, weights)]
    p, known = Part(), ([], [])
    for s in SIDES.values():
        way = band(cloth, (.137 * s, .0, 1.22), (0, 1, 0), (0, 0, 1), 52, 205, 22, half, .013, 1)
        ends = [V((s * x, .165, height)) for x in ((inner, outer) if s > 0 else (outer, inner))]
        if (way[0][0][0] - ends[0]).length > (way[0][0][0] - ends[1]).length:
            ends.reverse()
        way.insert(0, (ends, V((0, .3, 1)).normalized(), row(pack=1)))
        ribbon(p, way, .012, color, known)
        (a, b), d, w = way[13]
        side, down = (b - a).normalized(), d.cross((b - a).normalized())
        m = Matrix((side, down, d)).transposed().to_4x4()
        m.translation = (a + b) / 2 + d * .003
        buckle = p.box((.054, .034, .010), (0, 0, 0), "chrome_dk", .003)
        p.move(buckle, m)
        for f in buckle:
            for v in f.verts:
                known[0].append(np.array(v.co))
                known[1].append(w)
    return p, tuple(np.array(k) for k in known)


# -- hat ----------------------------------------------------------------------------
def hat(p, sides=32):
    """Sombrero vueltiao: black and cream plaits in rings, with little figures between them."""
    black, cream = "rubber", "wall_white"
    ellipse = lambda rx, ry, z: [V((rx * math.cos(math.tau * i / sides), ry * math.sin(math.tau * i / sides), z(math.tau * i / sides) if callable(z) else z)) for i in range(sides)]

    def bands(rings, looks):
        """Quads between rings: plain, teeth (triangles) or steps (checks)."""
        rows = [[p.bm.verts.new(q) for q in ring] for ring in rings]
        for n, look_ in enumerate(looks):
            for i in range(sides):
                k = (i + 1) % sides
                a, b, c, d = rows[n][i], rows[n][k], rows[n + 1][k], rows[n + 1][i]
                kind, one, two = (look_ + (None, None))[:3] if isinstance(look_, tuple) else ("plain", look_, None)
                if kind == "teeth":            # triangles two cells wide, point outwards
                    first, second = ((a, b, c), (a, c, d)) if i % 2 == 0 else ((a, b, d), (b, c, d))
                    p.paint([p.bm.faces.new(first)], one)
                    p.paint([p.bm.faces.new(second)], two)
                elif kind == "steps":
                    p.paint([p.bm.faces.new((a, b, c, d))], one if i // 2 % 2 else two)
                else:
                    p.paint([p.bm.faces.new((a, b, c, d))], one)
        return rows

    # Up at the sides, a little less in front and behind.
    curl = lambda k: lambda a: .034 * k ** 2 * (.55 + .45 * abs(math.cos(a))) - .010 * math.sin(math.pi * k)
    brim = [ellipse(.124 + .108 * k, .163 + .105 * k, curl(k)) for k in (0, .16, .30, .52, .66, .88, 1)]
    crown = [(1, 0), (1.0, .026), (.99, .042), (.98, .070), (.97, .084), (.93, .110), (.80, .127), (.50, .129), (0, .119)]
    shape = [ellipse(.124 * k, .163 * k, z) for k, z in crown[:-1]]
    bands(shape[::-1], [cream, black, ("teeth", black, cream), black, ("teeth", cream, black), cream, black])
    top = p.bm.verts.new((0, 0, .119))
    ring = [p.bm.verts.new(q) for q in shape[-1]]
    for i in range(sides):
        p.paint([p.bm.faces.new((ring[i], ring[(i + 1) % sides], top))], black if i // 2 % 2 else cream)
    bands(brim, [black, cream, ("teeth", black, cream), black, ("steps", cream, black), black])
    # Underside in plain cream, so that the edge has thickness.
    low = lambda ring, k: [q - V((0, 0, .006)) for q in ring]
    under = [brim[-1], low([q * .992 for q in brim[-1]], 0), low(brim[3], 0), low([V((q.x * .97, q.y * .97, q.z)) for q in brim[0]], 0), [V((q.x * .95, q.y * .95, q.z)) for q in shape[2]]]
    bands(under, [black, cream, "wall_white_dk", "wall_white_dk"])
    p.weld()
    return p


HAT = (0, -.020, 1.668)


def sombrero_vueltiao():
    p, worn = Part(), hat(Part())
    p.add(worn, Matrix.Translation(HAT) @ Matrix.Rotation(math.radians(-5), 4, "X"))
    return p, lambda q: {"head": 1}


# -- carriel --------------------------------------------------------------------------
def bag(p, place):
    """Leather body, hairy flap with its coloured trims, brass lock. Base at the origin, front along the normal."""
    body = [(-.100, .018), (-.082, 0), (.082, 0), (.100, .018), (.094, .140), (.080, .152), (-.080, .152), (-.094, .140)]
    p.prism(body, .056, place, "wood", .007)
    p.box((.196, .066, .018), place @ V((0, .150, .031)), "rubber", .005, turn=(place.to_3x3() @ Matrix.Rotation(math.radians(-90), 3, "X") @ Matrix.Rotation(math.radians(90), 3, "X")))
    outline = [(-.104, .154), (-.106, .060), (-.090, .036), (-.040, .026), (.040, .026), (.090, .036), (.106, .060), (.104, .154)]
    middle = V((0, .096))
    ring = lambda k, n: [place @ V((middle.x + (u - middle.x) * (1 - k / .105), middle.y + (v - middle.y) * (1 - k / .068), n)) for u, v in outline]
    trims = [(0, .054), (0, .064), (.007, .067), (.013, .067), (.019, .067), (.025, .067), (.032, .067)]
    colors = ["rubber", "rubber", "yellow_lt", "red_light", "cart_green", "rubber"]
    p.loft([ring(k, n) for k, n in trims], "wool", colors=lambda i, j: colors[i], caps=(False, True))
    # Cowhide: brown with pale patches.
    front_ = place @ Matrix.Translation((0, 0, .0672))
    flat(p, front_, [(-.072, .129), (-.073, .070), (-.052, .060), (-.034, .080), (-.010, .086), (.016, .106), (.020, .129)], "canvas")
    turn_ = place.to_3x3()
    p.box((.034, .040, .012), place @ V((0, .036, .069)), "yellow_dk", .003, turn=turn_)
    p.box((.010, .014, .006), place @ V((0, .034, .076)), "rubber", 0, turn=turn_)
    for s in (1, -1):
        p.box((.012, .026, .030), place @ V((.100 * s, .134, .029)), "yellow_dk", .003, turn=turn_)
    return p


BAG = frame((.044, .172, .722), (-1, .10, 0), (0, -.02, 1))


def carriel():
    p, known = Part(), ([], [])
    torso = Piece(padre.torso(), padre.skin_torso)
    straps = Piece(padre.backpack(), skin_pack)
    straps.faces = [f for f in straps.faces if straps.points[f][:, 1].max() < .115]
    core, shoulder = V((.03, .012, 1.19)), V((-.145, .012, 1.43))
    way = band([source(torso), source(straps)], core, shoulder - core, (0, -1, 0), -38, 172, 17, .013, .007)
    # From the hip round to the ring of the bag.
    n = (shoulder - core).cross(V((0, -1, 0))).normalized()
    for degrees_, z in ((14, .925), (36, .892), (55, .868)):
        d = V((math.cos(math.radians(degrees_)), math.sin(math.radians(degrees_)), 0))
        ends, rows = [], []
        for edge in (-.013, .013):
            c = V((0, .004, z + edge))
            r, w = meet([source(torso)], c + d * .6, c)
            ends.append(c + d * (r + .010))
            rows.append(w)
        way.append((ends, d, np.mean(rows, 0)))
    ring = BAG @ V((-.100, .140, .030))
    way.append(([ring - V((0, 0, .010)), ring + V((0, 0, .016))], V((.9, .5, 0)).normalized(), row(hips=1)))
    ribbon(p, way, .009, "wood_dk", known, colors=lambda i, j: "wood_lt" if j == 0 else None)
    before = set(p.bm.faces)
    bag(p, BAG)
    for v in {v for f in p.bm.faces if f not in before for v in f.verts}:
        known[0].append(np.array(v.co))
        known[1].append(row(hips=.92, thigh_l=.08))
    return p, tuple(np.array(k) for k in known)


# -- alpargatas -------------------------------------------------------------------------
def foot_place(side):
    turn_ = Matrix.Rotation(math.radians(5 * SIDES[side]), 3, "Z")
    return lambda x, y, z: joint(f"foot.{side}") + turn_ @ V((x, y, z - padre.ANKLE))


SOLE = ((.092, .032, .006), (padre.HEEL, .045, .0), (.022, .046, .0), (.008, .044, .005), (-.038, .046, .005), (-padre.BALL + .008, .055, .0), (-.140, .056, .0), (-.172, .046, .004), (-.192, .028, .012))


def sandal(p, place):
    """Plaited fique sole, white cotton toe and heel."""
    rings = []
    for y, w, z in SOLE:
        rings.append([place(-w, y, .030), place(w, y, .030), place(w + .004, y, .021), place(w, y, .012), place(w, y, z), place(-w, y, z), place(-w, y, .012), place(-w - .004, y, .021)])
    p.loft(rings, "plank_lt", colors=lambda i, j: "plank" if j in (1, 6) and i % 2 or j in (2, 5) and not i % 2 else "plank_dk" if j in (3, 7, 4) else None)
    # Toe piece: open towards the instep.
    cap = []
    for y, w, h in ((-.084, .054, .066), (-.112, .056, .062), (-.146, .053, .055), (-.174, .043, .046), (-.188, .024, .036)):
        cap.append([place(-w, y, .026), place(-w * .98, y, .026 + (h - .026) * .6), place(-w * .55, y, h), place(w * .55, y, h), place(w * .98, y, .026 + (h - .026) * .6), place(w, y, .026)])
    p.loft(cap, "paper", closed=False, colors=lambda i, j: "ink" if i == 0 and j in (0, 1, 2, 3, 4) else "shirt" if i == 2 and j in (1, 3) else None)
    p.face(cap[-1], "paper")
    heel = []
    for x, y in ((-.049, .020), (-.047, .056), (-.028, .088), (.028, .088), (.047, .056), (.049, .020)):
        heel.append([place(x, y, .026), place(x * .94, y * .98, .070)])
    p.loft(heel, "paper", closed=False)


def alpargatas():
    """His feet in fique sandals; this mesh brings its own skin up to the cuff."""
    p = Part()
    for side in SIDES:
        place = foot_place(side)
        ring = lambda y, w, high, top: [place(-w, y, .024), place(w, y, .024), place(w, y, .024 + (high - .024) * .55), place(w * top, y, high), place(-w * top, y, high), place(-w, y, .024 + (high - .024) * .55)]
        p.loft([ring(.076, .026, .080, .8), ring(.055, .037, .096, .8), ring(.020, .038, .100, .76), ring(-.022, .038, .096, .66), ring(-.062, .043, .074, .62), ring(-.105, .049, .054, .7), ring(-.150, .046, .046, .7), ring(-.180, .024, .034, .7)], "human")
        shin = (joint(f"shin.{side}") - joint(f"foot.{side}")).normalized()
        at = joint(f"foot.{side}")
        p.loft([base.section(at + shin * t + V((0, y, 0)), shin, (0, -1, 0), w, d, 8) for t, y, w, d in ((-.040, .004, .039, .050), (-.004, .002, .037, .045), (.032, 0, .036, .040), (.080, 0, .038, .042))], "human")
        sandal(p, place)
        # Black ribbon: crosses on the instep and goes round the ankle.
        for s in (1, -1):
            path = [place(.050 * s, -.080, .044), place(.030 * s, -.062, .080), place(-.012 * s, -.036, .098 + .003 * s), place(-.036 * s, -.016, .102), place(-.040 * s, .018, .101), place(-.023 * s, .046, .102 + .002 * s), place(0, .051, .103 + .002 * s)]
            p.sweep([(-.0065, -.0022), (.0065, -.0022), (.0065, .0022), (-.0065, .0022)], path, "ink", up=(0, -.5, 1))
        loop = [at + shin * .016 + V((math.cos(a) * .0385, math.sin(a) * .0445 + .001, 0)) for a in (math.tau * (k + .5) / 8 for k in range(8))]
        p.sweep([(-.0025, -.007), (.0025, -.007), (.0025, .007), (-.0025, .007)], loop, "ink", closed=True)
        # Bow on the outer side of the ankle.
        s = SIDES[side]
        knot = at + shin * .016 + V((.028 * s, -.032, 0))
        out = V((s * .75, -.66, 0))
        across = V((.66, s * .75, 0)) * s
        p.box((.013, .010, .013), knot + out * .003, "ink", .002, turn=Matrix((across, out, V((0, 0, 1)))).transposed())
        for k in (1, -1):
            p.loft([[knot + out * .004 + across * k * .004 + V((0, 0, h)) for h in (.004, -.004)] + [knot + out * .008 + across * k * .004 + V((0, 0, h)) for h in (-.004, .004)],
                    [knot + out * .006 + across * k * .026 + V((0, 0, h)) for h in (.009, -.008)] + [knot + out * .011 + across * k * .026 + V((0, 0, h)) for h in (-.008, .009)]], "ink")

    def weigh(q):
        side = "l" if q.x > 0 else "r"
        up = smooth(.090, .125, q.z)
        out_ = {k: v * (1 - up) for k, v in padre.skin_shoe(side)(q).items()}
        out_[f"shin.{side}"] = up
        return out_
    return p, weigh


# -- shirt ----------------------------------------------------------------------------------
SHIRT = [(.800, .197, .157), (.816, .197, .156), (.832, .195, .153), (.930, .183, .139), (1.020, .172, .126), (1.120, .172, .123), (1.220, .185, .128), (1.310, .192, .123), (1.366, .184, .110), (1.404, .148, .096), (1.428, .092, .082)]


def number(p, words, height, spot, color, way, lift=.0035):
    """Letters laid on whatever the shirt does there; `way` is the direction to press them."""
    p.bm.verts.index_update()
    tree = BVHTree.FromBMesh(p.bm)
    plain = Part()
    text(plain, words, height, spot, color, 1.7, 1.5)
    # Cut the strokes where the chest has its creases, so that they fold with it.
    for x, z in ((.0462, None), (-.0462, None), (None, 1.120), (None, 1.220)):
        at, normal = (V((x, 0, 0)), V((1, 0, 0))) if z is None else (V((0, 0, z)), V((0, 0, 1)))
        bmesh.ops.bisect_plane(plain.bm, geom=plain.bm.verts[:] + plain.bm.edges[:] + plain.bm.faces[:], dist=1e-5, plane_co=at, plane_no=normal)
    for v in plain.bm.verts:
        hit = tree.ray_cast(v.co - V(way) * .3, V(way))[0]
        if hit:
            v.co = hit - V(way) * (lift + (v.co - spot.translation).dot(-V(way)))
    p.add(plain)


def camiseta_amarilla():
    """Yellow football shirt; it brings the bare arms, because the jacket is gone."""
    p = Part()
    ring = lambda z, w, d, dy=0: base.section((0, .004 + dy, z), (0, 0, 1), (0, -1, 0), w, d, 12)
    p.loft([ring(*q) for q in SHIRT], "yellow_lt", caps=(False, False), colors=lambda i, j: {0: "red_light", 1: "wall_blue_dk"}.get(i))
    p.loft([ring(.800, .197, .157), ring(.812, .183, .143), ring(.900, .158, .116)], "yellow_dk", caps=(False, True))
    # Collar: blue band with a red edge, over his neck.
    p.loft([ring(1.428, .092, .082), ring(1.437, .080, .076), ring(1.441, .070, .070), ring(1.424, .062, .064)], "wall_blue_dk", caps=(False, False), colors=lambda i, j: "red_light" if i == 1 else None)
    p.loft([ring(1.404, .100, .080), ring(1.428, .066, .066)], "human", caps=(False, True))
    for side, s in SIDES.items():
        joints = tuple(joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
        sleeve = [(-.10, .022, .034), (-.045, .047, .060), (.06, .068, .075), (.17, .073, .078), (.36, .071, .076), (.50, .074, .079), (.545, .074, .079), (.59, .074, .079), (.59, .062, .066), (.45, .052, .056)]
        base.limb(p, joints, (0, 1, 0), sleeve, "yellow_lt", sides=8, caps=(True, True), colors=lambda i, j: {5: "wall_blue_dk", 6: "red_light", 7: "yellow_dk", 8: "yellow_dk"}.get(i))
        base.limb(p, joints, (0, 1, 0), [(.42, .048, .052), (.62, .048, .053), (.86, .042, .046), (1.0, .042, .046), (1.18, .044, .046), (1.45, .040, .040), (1.84, .034, .034)], "human", sides=8, caps=(False, False))
    number(p, "10", .130, frame((0, -.20, 1.185), (1, 0, 0), UP), "wall_blue_dk", (0, 1, 0))
    arms = {side: padre.skin_arm(side) for side in SIDES}
    trunk = np.array([q for r in ([ring(*q) for q in SHIRT]) for q in r])

    def weigh(q):
        # Sleeve and arm hang from the limb, everything else from the trunk.
        side = "l" if q.x > 0 else "r"
        a, b, c = (joint(f"{n}.{side}") for n in ("upper_arm", "forearm", "hand"))
        reach = min((q - (m + (n - m) * min(1, max(0, (q - m).dot(n - m) / (n - m).length_squared)))).length for m, n in ((a, b), (b, c)))
        on_trunk = np.min(np.linalg.norm(trunk - np.array(q), axis=1)) < 1e-4
        if on_trunk or reach > .094 or abs(q.x) < .125:
            return padre.skin_torso(q)
        return arms[side](q)
    return p, weigh


# -- to pick up --------------------------------------------------------------------------------
def ruana_doblada():
    """Folded in three, border on view."""
    p = Part()
    w, d = .190, .140
    stripes = ((-.112, .016, "wool_dk"), (-.082, .044, "arepa_dk"), (-.052, .016, "wool_dk"), (-.006, .014, "wool"))
    height = .034
    for n, (shift, spin, color) in enumerate((((0, .004), 1.5, "wool_lt"), ((-.005, -.004), -2, "wall_white_dk"), ((.004, 0), 1, "wool_lt"))):
        layer = Part()
        # A thick fold in front, loose edges behind; the border runs across it and over the fold.
        cuts = [-d]
        for y, h, _ in stripes:
            cuts += [y - h / 2, y + h / 2]
        cuts += [.090, d]
        section = lambda y: (.45, .55) if y <= -d else (.94, .06) if y < -.11 else (1.0, 0) if y < .12 else (.80, .20)
        rings = []
        for y in cuts:
            hi, lo = section(y)
            k = 1 if abs(y) < .13 else .975
            rings.append([V((-w * k, y, height * lo + .004)), V((-w * k + .008, y, height * lo)), V((w * k - .008, y, height * lo)), V((w * k, y, height * lo + .004)), V((w * k, y, height * hi - .005)), V((w * k - .010, y, height * hi)), V((-w * k + .010, y, height * hi)), V((-w * k, y, height * hi - .005))])
        look_ = {2 * m + 1: c for m, (_, _, c) in enumerate(stripes)}
        layer.loft(rings, color, colors=lambda i, j: look_.get(i) if n != 1 else {1: "wool_dk", 2: "wool_dk"}.get(i))
        p.add(layer, Matrix.Translation((*shift, height * .94 * n)) @ Matrix.Rotation(math.radians(spin), 4, "Z"))
    return p


def sombrero_suelto():
    return hat(Part())


def carriel_suelto():
    """Standing, with the strap fallen behind it."""
    p = Part()
    bag(p, frame((0, .030, 0), (1, 0, 0), (0, .06, 1)))
    path = [(-.100, .000, .136), (-.128, .010, .150), (-.150, .050, .100), (-.158, .090, .020), (-.120, .140, .006), (-.030, .165, .006), (.070, .160, .006), (.140, .120, .008), (.156, .070, .060), (.132, .016, .146), (.100, .000, .136)]
    p.sweep([(-.012, -.004), (.012, -.004), (.012, .004), (-.012, .004)], path, "wood_lt", up=(0, .3, 1))
    return p


def alpargatas_par():
    p = Part()
    for side, s in SIDES.items():
        one = Part()
        place = lambda x, y, z: V((x, y, z))
        sandal(one, place)
        for k in (1, -1):
            one.sweep([(-.0065, -.002), (.0065, -.002), (.0065, .002), (-.0065, .002)], [(.046 * k, -.082, .046), (.020 * k, -.050, .060), (-.024 * k, -.020, .040 + .004 * k), (-.056 * k, .020, .038), (-.070 * k, .064, .010), (-.060 * k, .105 + .01 * k, .004)], "ink", up=(0, 0, 1))
        p.add(one, Matrix.Translation((.082 * s, .012 * s, 0)) @ Matrix.Rotation(math.radians(7 * s), 4, "Z"))
    return p


def camiseta_doblada():
    """Folded like in a shop: collar on top, number in view."""
    p = Part()
    w, d = .150, .190
    outline = lambda z, g: [V((x * (w - g), y * (d - g), z)) for x, y in ((-1, -.95), (-.94, -1), (.94, -1), (1, -.95), (1, .95), (.94, 1), (-.94, 1), (-1, .95))]
    p.loft([outline(0, .006), outline(.005, 0), outline(.014, 0), outline(.017, .004)], "yellow_dk")
    p.loft([outline(.015, .005), outline(.021, .001), outline(.030, .001), outline(.036, .010)], "yellow_lt")
    m = frame((0, 0, .0362), (1, 0, 0), (0, 1, 0))
    p.loft([[V((math.cos(a) * r, .146 + math.sin(a) * r * .62, z)) for a in (math.tau * k / 12 for k in range(12))] for r, z in ((.074, .034), (.066, .044), (.056, .046), (.048, .036))], "wall_blue_dk", caps=(False, False), colors=lambda i, j: "red_light" if i == 1 else None)
    p.face([V((math.cos(a) * .050, .146 + math.sin(a) * .031, .0368)) for a in (math.tau * k / 12 for k in range(12))], "yellow_dk")
    text(p, "10", .150, m @ Matrix.Translation((0, -.030, 0)), "wall_blue_dk", 1.7, 1.5, lift=.0010)
    flat(p, m, rect(0, -.166, .262, .012), "wall_blue_dk", .0008)
    flat(p, m, rect(0, -.150, .262, .008), "red_light", .0008)
    for s in (1, -1):                       # sleeves folded over the back
        p.prism([(s * u, v) for u, v in ((.148, .150), (.172, .120), (.166, .010), (.148, -.010))][::s], .012, frame((0, 0, .010), (1, 0, 0), (0, 1, 0)), "yellow_lt")
        p.prism([(s * u, v) for u, v in ((.149, .008), (.1665, .010), (.165, -.012), (.148, -.012))][::s], .0128, frame((0, 0, .0098), (1, 0, 0), (0, 1, 0)), "wall_blue_dk")
    return p


LOOSE = {f.__name__: f for f in (ruana_doblada, sombrero_suelto, carriel_suelto, alpargatas_par, camiseta_doblada)}

# What the game must stop drawing on the father while he wears a piece. A triangle
# belongs to the bone that weighs most on its corners; colours are palette swatches.
SHOES = ["foot.l", "foot.r", "toes.l", "toes.r"]
HIDDEN = {
    "alpargatas": {"bones": SHOES},
    "camiseta_amarilla": {"not_bones": SHOES + ["pack", "head"], "swatches": ["blue_wood_lt", "blue_wood", "blue_wood_dk", "wall_white", "chrome", "wool_lt", "canvas"]},
}


def covered(obj, rule):
    """Faces of the father's mesh that a rule hides."""
    names = {g.index: g.name for g in obj.vertex_groups}
    uv = obj.data.uv_layers[0].data
    out = []
    for face in obj.data.polygons:
        share = {}
        for n in face.vertices:
            for g in obj.data.vertices[n].groups:
                share[names[g.group]] = share.get(names[g.group], 0) + g.weight
        bone = max(share, key=share.get)
        u, v = uv[face.loop_start].uv
        swatch = kit.NAMES[int(u * kit.GRID) + int((1 - v) * kit.GRID) * kit.GRID]
        if bone in rule.get("bones", [bone]) and bone not in rule.get("not_bones", []) and swatch in rule.get("swatches", [swatch]):
            out.append(face.index)
    return out


def undress(obj, wearing):
    gone = {n for name in wearing if name in HIDDEN for n in covered(obj, HIDDEN[name])}
    if gone:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[n] for n in gone], context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
    return len(gone)


# -- dressing ---------------------------------------------------------------------
def dress(part, name, weigh, rig):
    """Turn a part into a mesh skinned to the rig."""
    if isinstance(weigh, tuple):
        tree = KDTree(len(weigh[0]))
        for n, q in enumerate(weigh[0]):
            tree.insert(q, n)
        tree.balance()
        known = weigh[1]
        rows = lambda points: np.array([known[tree.find(q)[1]] for q in points])
    else:
        rows = lambda points: table(weigh, points)
    obj = part.finish(name)
    weights = rows([v.co.copy() for v in obj.data.vertices])
    # Four bones at most.
    drop = np.argsort(weights, axis=1)[:, :-4]
    np.put_along_axis(weights, drop, 0, axis=1)
    weights[weights < .004] = 0
    weights /= weights.sum(1, keepdims=True)
    for b in np.nonzero(weights.any(0))[0]:
        group = obj.vertex_groups.new(name=BONES[b])
        for n in np.nonzero(weights[:, b])[0]:
            group.add([int(n)], float(weights[n, b]), "REPLACE")
    obj.parent = rig
    obj.modifiers.new("rig", "ARMATURE").object = rig
    return obj


GARMENTS = {f.__name__: f for f in (ruana, tirantes_ruana, tirantes_ruana_chico, sombrero_vueltiao, carriel, alpargatas, camiseta_amarilla)}


# Which straps go over the ruana with which bag; the waist bag needs none.
STRAPS = {"carga_morral_chico": "tirantes_ruana_chico", "carga_morral_grande": "tirantes_ruana"}


def wardrobe(names):
    objetos.colours()
    rig = padre.armature()
    out = {}
    for name in names:
        part, weigh = GARMENTS[name]()
        out[name] = dress(part, name, weigh, rig)
    return rig, out


VIEWS = {**padre.VIEWS, "front": ((1.1, -3.3, 1.45), (0, 0, .90), 50), "third": ((.55, 2.6, 1.95), (0, -.3, 1.05), 40),
         "hat": ((.7, -1.3, 2.05), (0, 0, 1.66), 60), "feet": ((.75, -1.0, .60), (.02, -.03, .06), 60), "heels": ((.75, 1.0, .45), (.02, 0, .06), 60),
         "hip": ((.55, 1.6, 1.15), (.05, .1, .85), 60), "chest": ((.35, -1.7, 1.45), (0, 0, 1.18), 55), "belt": ((1.5, -1.0, 1.25), (.10, 0, .85), 70), "left": ((3.4, 0, 1.0), (0, 0, .88), 50), "right": ((-3.4, 0, 1.0), (0, 0, .88), 50)}


def look(folder, outfit, shots):
    """Father and garments together; `outfit` joins their names with a plus."""
    names = [n for n in outfit.split("+") if n]
    rig, clothes = wardrobe(names)
    other, skin = padre.build()
    padre.animate(other)
    undress(skin, names)
    for name, obj in clothes.items():
        print("STATS %-18s %5d" % (name, kit.stats([obj])[0]))
    for obj in clothes.values():
        obj.parent = other
        obj.modifiers["rig"].object = other
    kit.stage()
    bpy.data.objects["sun"].data.energy = 4.6
    for shot in shots:
        clip, frame_, view = shot.split(":")
        padre.show(other, clip, int(frame_))
        kit.shoot(os.path.join(folder, f"r_{clip}_{frame_}_{view}.png"), *VIEWS[view], samples=16, size=(480, 560))


def build():
    """Worn pieces on one copy of the father's bones, and the loose ones beside it."""
    rig, clothes = wardrobe(GARMENTS)
    rig.name = rig.data.name = "ropa_rig"
    for name, obj in clothes.items():
        if name in HIDDEN:
            obj["hide"] = json.dumps(HIDDEN[name])
        if name in STRAPS.values():
            obj["hidden"] = True        # until he wears a ruana with the bag they belong to
    loose = []
    for n, (name, make) in enumerate(LOOSE.items()):
        part = make()
        objetos.settle(part)
        obj = part.finish(name)
        obj.location = (-1.0 + .5 * n, -1.0, 0)
        loose.append(obj)
    return rig, list(clothes.values()), loose


def export(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    path = os.path.join(kit.MODELS, "ropa.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_yup=True, export_animations=False,
                              export_skins=True, export_def_bones=False, export_extras=True)
    return path


# -- the delivered files --------------------------------------------------------------------
def chunks(name):
    """Header and binary part of a .glb."""
    with open(os.path.join(kit.MODELS, name), "rb") as f:
        data = f.read()
    size = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + size]), data[28 + size:], len(data)


def skeleton(name):
    """Joint names in order, their parents, and the inverse bind matrices."""
    doc, blob, _ = chunks(name)
    skins = doc["skins"]
    view = doc["accessors"][skins[0]["inverseBindMatrices"]]
    start = doc["bufferViews"][view["bufferView"]].get("byteOffset", 0) + view.get("byteOffset", 0)
    binds = np.frombuffer(blob, "<f4", view["count"] * 16, start).reshape(-1, 16)
    joints = [doc["nodes"][n]["name"] for n in skins[0]["joints"]]
    return len(skins), joints, binds


def bring(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(kit.MODELS, name))
    return {o.name.split(".0")[0]: o for o in bpy.data.objects if o not in before}


def on(rig, garment):
    """What the game does: hang the garment from the father's own skeleton."""
    garment.parent = rig
    garment.matrix_parent_inverse.identity()
    for mod in garment.modifiers:
        if mod.type == "ARMATURE":
            mod.object = rig


def pose(rig, clip, frame_):
    action = next(t.strips[0].action for t in rig.animation_data.nla_tracks if t.name == clip) if rig.animation_data.nla_tracks else None
    if action:
        rig["clips"] = {t.name: t.strips[0].action.name for t in rig.animation_data.nla_tracks}
        for track in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(track)
    action = bpy.data.actions[rig["clips"][clip]]
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(int(action.frame_range[0]) + frame_)


def shape(obj):
    """World points and polygons as they are on screen now."""
    shown = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = shown.to_mesh()
    out = [shown.matrix_world @ v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons]
    shown.to_mesh_clear()
    return out


def check():
    bpy.context.scene.render.fps = padre.FPS
    for name in ("padre.glb", "ropa.glb"):
        print("CHECK", name, "%d bytes" % chunks(name)[2])
    (_, names, binds), (skins, mine, own) = skeleton("padre.glb"), skeleton("ropa.glb")
    print("CHECK skins", skins, "joints", len(mine), "same order", names == mine, "largest difference of bind matrices %.7f" % np.abs(binds - own).max())
    father, clothes = bring("padre.glb"), bring("ropa.glb")
    rig, skin = father["padre"], father["padre_mesh"]
    rng = lambda v: tuple(round(c, 3) for c in v)
    for name in (*GARMENTS, *LOOSE):
        obj = clothes[name]
        tris, size, low = kit.stats([obj])
        local = [v.co for v in obj.data.vertices]
        shares = [[g.weight for g in v.groups if g.weight > 0] for v in obj.data.vertices]
        note = "bones %d, most per corner %d, sums %.3f..%.3f" % (len(obj.vertex_groups), max(map(len, shares)), min(map(sum, shares)), max(map(sum, shares))) if name in GARMENTS else "base %.4f centre %s" % (min(q.z for q in local), rng([(min(q[i] for q in local) + max(q[i] for q in local)) / 2 for i in (0, 1)]))
        print("CHECK %-18s %5d tris  %s  slots %s  %s %s" % (name, tris, size, sorted({p.material_index for p in obj.data.polygons}), note, obj.get("hide", "")))
    for name, rule in HIDDEN.items():
        gone = covered(skin, rule)
        print("CHECK hidden by", name, len(gone), "faces of", len(skin.data.polygons))
    for name in GARMENTS:
        on(rig, clothes[name])
    # Body parts of the delivered father, told apart by their main bone.
    owner = {g.index: g.name for g in skin.vertex_groups}
    main = [owner[max(v.groups, key=lambda g: g.weight).group] for v in skin.data.vertices]
    faces = [tuple(f.vertices) for f in skin.data.polygons]
    group = lambda *stems: [f for f in faces if all(main[n].split(".")[0] in stems for n in f)]
    limbs = group("forearm", "hand", "thigh", "shin", "upper_arm")
    samples_, bones, out, late = skin_samples(body_parts(hands=False, load=True))
    # The hem turns in underneath; the outer layer is what has to cover him. Each of its
    # corners is looked up in the delivered mesh.
    corners = KDTree(len(clothes["ruana"].data.vertices))
    for n, q in enumerate(clothes["ruana"].data.vertices):
        corners.insert(q.co, n)
    corners.balance()
    _, _, rest, _, quads = cloth_once()
    near = [corners.find(q) for q in rest]
    print("CHECK outer layer of the ruana", len(quads), "facets, corners found within %.6f" % max(gap for _, _, gap in near))
    edges = {}
    for q in quads:
        for a, b in zip(q, q[1:] + q[:1]):
            edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
    rim = [any(edges[frozenset((a, b))] == 1 for a, b in zip(q, q[1:] + q[:1])) for q in quads]
    worst, touched = {}, {}
    strap = next(p.index for p in clothes["carriel"].data.polygons if p.center.z < .85 and p.center.y > .16)
    for clip, (frames, _) in CLIPS.items():
        for f in range(0, frames, 10 if clip.endswith("idle") else 1):
            pose(rig, clip, f)
            body, _ = shape(skin)
            seen = {n: shape(clothes[n]) for n in ("ruana", "sombrero_vueltiao", "carriel")}
            tree = {n: BVHTree.FromPolygons(*v) for n, v in seen.items()}
            hits = {"hat-backpack": len(tree["sombrero_vueltiao"].overlap(BVHTree.FromPolygons(*shape(father["carga_morral_grande"])))), "hat-ruana": len(tree["sombrero_vueltiao"].overlap(tree["ruana"])),
                    "carriel-limbs": len(tree["carriel"].overlap(BVHTree.FromPolygons(body, limbs)))}
            if hits["carriel-limbs"]:
                pairs = tree["carriel"].overlap(BVHTree.FromPolygons(body, limbs))
                touched.setdefault(clip, set()).update((main[limbs[b][0]], "bag" if max(p.index for p in clothes["carriel"].data.polygons[a:a + 1]) >= strap else "strap") for a, b in pairs)
            now = moment(clip_pose(clip, f))
            here, facing = carry(samples_, bones, now), np.einsum("nb,bij,nj->ni", bones, now[0], out)
            under = ~late | (here[:, 1] > .0)
            points = np.array([seen["ruana"][0][n] for _, n, _ in near])
            _, deep, count = pokes(points, quads, rim, here[under], facing[under])
            hits["body through ruana, mm"] = round(deep * 1000)
            hits["body through ruana, spots"] = count
            for k, v in hits.items():
                worst.setdefault(clip, {}).setdefault(k, []).append((v, f))
    print("CHECK carriel touches", touched)
    for clip, found in worst.items():
        print("CHECK", clip, {k: "max %d at %d, frames %d/%d" % (*max(v), sum(n > 0 for n, _ in v), len(v)) for k, v in found.items()})


def freeze(rig, clip, frame_):
    pose(rig, clip, frame_)
    kept = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    rig.animation_data_clear()
    for bone in rig.pose.bones:
        bone.matrix_basis = kept[bone.name]


def dressed(outfit, clip, frame_, x, y, turn, bag="carga_canguro"):
    """A father from the delivered files, wearing some of the delivered clothes and one bag."""
    father, clothes = bring("padre.glb"), bring("ropa.glb")
    rig, skin = father["padre"], father["padre_mesh"]
    undress(skin, outfit)
    for name in padre.BAGS:
        father[name].hide_render = name != bag
    outfit = [*outfit, STRAPS.get(bag)] if "ruana" in outfit else outfit
    for name, obj in clothes.items():
        if name in outfit:
            on(rig, obj)
    for name, obj in clothes.items():
        if name not in outfit:
            bpy.data.objects.remove(obj, do_unlink=True)
    freeze(rig, clip, frame_)
    rig.location, rig.rotation_mode, rig.rotation_euler = (x, y, 0), "XYZ", (0, 0, math.radians(turn))


def lay_out(spots):
    clothes = bring("ropa.glb")
    for name, obj in clothes.items():
        if name in spots:
            x, y, turn = spots[name]
            obj.rotation_mode = "XYZ"
            obj.location, obj.rotation_euler = (x, y, 0), (0, 0, math.radians(turn))
    for name, obj in clothes.items():
        if name not in spots:
            bpy.data.objects.remove(obj, do_unlink=True)


FULL = ["ruana", "sombrero_vueltiao", "carriel", "alpargatas"]


def preview(path=None, samples_=192):
    """Four fathers and, in front of them, what he finds lying about."""
    bpy.context.scene.render.fps = padre.FPS
    dressed(["sombrero_vueltiao"], "idle", 0, -1.50, 0, 18)
    dressed(["ruana", "sombrero_vueltiao"], "walk", 30, -.50, .05, 10, "carga_morral_chico")
    dressed(["camiseta_amarilla"], "idle", 60, .50, 0, -14)
    dressed(FULL, "walk", 8, 1.50, 0, 142, "carga_morral_grande")
    lay_out({"sombrero_suelto": (-1.36, -.86, 15), "ruana_doblada": (-.68, -.92, 12), "carriel_suelto": (.0, -.94, -8), "alpargatas_par": (.62, -.96, 20), "camiseta_doblada": (1.28, -.92, -12)})
    kit.stage(sun_turn=(50, 0, 24))
    bpy.data.objects["sun"].data.energy = 4.4
    kit.shoot(path or os.path.join(kit.PREVIEWS, "ropa.png"), (0, -6.3, 1.85), (0, 0, .80), 52, (1920, 1080), samples_)


def closer(folder):
    """The loose pieces: near, from 1.5 m and as icons."""
    clothes = bring("ropa.glb")
    kit.stage(sun_turn=(44, 0, 32))
    bpy.data.objects["sun"].data.energy = 4.2
    for name, obj in clothes.items():
        obj.hide_render = True
    for name in LOOSE:
        obj = clothes[name]
        obj.hide_render, obj.location = False, (0, 0, 0)
        r = max(obj.dimensions) / 2
        aim_, way = V((0, 0, obj.dimensions.z * .4)), V((.35, -1, .75)).normalized()
        kit.shoot(os.path.join(folder, f"l_{name}_close.png"), aim_ + way * r * 5.2, aim_, 60, (480, 400), 24)
        kit.shoot(os.path.join(folder, f"l_{name}_far.png"), aim_ + way * 1.5, aim_, 28, (480, 400), 24)
        kit.shoot(os.path.join(folder, f"l_{name}_icon.png"), aim_ + way * r * 5.2, aim_, 60, (128, 128), 24)
        obj.hide_render = True


if __name__ == "__main__":
    kit.reset()
    wanted = kit.args()
    if wanted[:1] == ["look"]:
        look(wanted[1], wanted[2], wanted[3:])
    elif wanted[:1] == ["loose"]:
        objetos.colours()
        closer(wanted[1])
    elif wanted[:1] == ["check"]:
        objetos.colours()
        check()
    elif wanted[:1] == ["preview"]:
        objetos.colours()
        preview(*wanted[1:2], *map(int, wanted[2:3]))
    else:
        rig, worn, loose = build()
        for obj in worn + loose:
            print("STATS %-18s %5d %s" % (obj.name, *kit.stats([obj])[:2]))
        kit.save_blend("ropa")
        path = export([rig, *worn, *loose])
        print("EXPORT", path, os.path.getsize(path))
