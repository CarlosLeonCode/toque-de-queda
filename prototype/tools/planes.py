"""Faces of two colours that share a plane and look the same way flicker in the browser:
which of them is in front changes with every step. `apart` finds them and puts the smaller
one a few millimetres before the other.
"""
import bmesh
import numpy as np


def clipped(a, b):
    """Area that two flat triangles share."""
    if np.cross(b[1] - b[0], b[2] - b[0]) < 0:
        b = b[::-1]
    shape = [tuple(p) for p in a]
    for i in range(3):
        (x0, y0), (x1, y1) = b[i], b[(i + 1) % 3]
        side = lambda p: (x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0)
        out = []
        for j, p in enumerate(shape):
            q = shape[j - 1]
            here, there = side(p), side(q)
            if (here >= 0) != (there >= 0):
                t = there / (there - here)
                out.append((q[0] + t * (p[0] - q[0]), q[1] + t * (p[1] - q[1])))
            if here >= 0:
                out.append(p)
        shape = out
        if len(shape) < 3:
            return 0.0
    x, y = np.array(shape).T
    return abs((x * np.roll(y, -1) - y * np.roll(x, -1)).sum()) / 2


def shared(tris, tint, need, least):
    """Pairs of triangles of two colours that lie closer than `need` over each other."""
    normal = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    size = np.linalg.norm(normal, axis=1)
    keep = np.flatnonzero(size > 2 * least)
    normal = normal / (size[:, None] + 1e-12)
    depth = (normal * tris[:, 0]).sum(1)
    turn = np.floor(normal * 60 + .37).astype(np.int64)
    key = ((turn[:, 0] + 99) * 200 + turn[:, 1] + 99) * 200 + turn[:, 2] + 99
    layer = np.floor(depth / need).astype(np.int64) + 5_000_000
    both = np.concatenate([keep, keep])
    where = np.concatenate([key[keep] * 10_000_000 + layer[keep], key[keep] * 10_000_000 + layer[keep] + 1])
    order = np.argsort(where, kind="stable")
    both, where = both[order], where[order]
    starts = np.flatnonzero(np.r_[True, where[1:] != where[:-1]])
    found = set()
    for start, end in zip(starts, np.r_[starts[1:], len(where)]):
        mine = both[start:end]
        if len(np.unique(tint[mine])) < 2:
            continue
        axis = int(np.abs(normal[mine[0]]).argmax())
        flat = tris[mine][:, :, [k for k in range(3) if k != axis]]
        low, high = flat.min(1), flat.max(1)
        order = np.argsort(low[:, 0])
        mine, flat, low, high = mine[order], flat[order], low[order], high[order]
        until = np.searchsorted(low[:, 0], high[:, 0] - 5e-4)
        for i in np.flatnonzero(until > np.arange(len(mine)) + 1):
            others = np.arange(i + 1, until[i])
            others = others[(low[others, 1] < high[i, 1] - 5e-4) & (high[others, 1] > low[i, 1] + 5e-4) & (tint[mine[others]] != tint[mine[i]])]
            for j in others:
                a, b = int(mine[i]), int(mine[j])
                pair = (min(a, b), max(a, b))
                if pair in found or abs(depth[a] - depth[b]) >= need - 1e-5 or normal[a] @ normal[b] < .9998:
                    continue
                if clipped(flat[i], flat[j]) > least:
                    found.add(pair)
    return found, normal, depth, size / 2, key


def apart(objects, need=.004, least=4e-5):
    """Moves faces of these objects, which stand in one place together. Gives back how many."""
    tris, face, owner, color = [], [], [], []
    count = 0
    for n, obj in enumerate(objects):
        mesh = obj.data
        mesh.calc_loop_triangles()
        size = len(mesh.loop_triangles)
        at, corner, polygon = np.empty(len(mesh.vertices) * 3, np.float32), np.empty(size * 3, np.int32), np.empty(size, np.int32)
        mesh.vertices.foreach_get("co", at)
        mesh.loop_triangles.foreach_get("vertices", corner)
        mesh.loop_triangles.foreach_get("polygon_index", polygon)
        uv, first = np.empty(len(mesh.loops) * 2, np.float32), np.empty(len(mesh.polygons), np.int32)
        mesh.uv_layers[0].data.foreach_get("uv", uv)
        mesh.polygons.foreach_get("loop_start", first)
        world = np.array(obj.matrix_world)
        tris.append((at.reshape(-1, 3).astype(float) @ world[:3, :3].T + world[:3, 3])[corner.reshape(-1, 3)])
        face.append(polygon + count)
        owner += [n] * len(mesh.polygons)
        color.append(np.round(uv.reshape(-1, 2)[first] * 1000).astype(np.int64) @ (10_000, 1))
        count += len(mesh.polygons)
    tris, face, color = np.concatenate(tris), np.concatenate(face), np.concatenate(color)
    pairs, normal, depth, area, key = shared(tris, color[face], need, least)
    if not pairs:
        return 0
    # Of two in the very same plane, the colour that covers less of it goes in front.
    sort = np.stack([key, np.round(depth / need).astype(np.int64), color[face], np.array(owner)[face]], 1)
    _, spot = np.unique(sort, axis=0, return_inverse=True)
    cover = np.bincount(spot.reshape(-1), area)[spot.reshape(-1)]
    level, spread, facing = np.zeros(count), np.zeros(count), np.zeros((count, 3))
    level[face], spread[face], facing[face] = depth, cover, normal
    beside = {}
    for a, b in pairs:
        f, g = int(face[a]), int(face[b])
        beside.setdefault(f, set()).add(g)
        beside.setdefault(g, set()).add(f)
    rank = lambda f: (round(level[f], 4), -round(spread[f], 4), f)
    lift = {}
    for f in sorted(beside, key=rank):
        under = [level[g] + lift.get(g, 0) + need - level[f] for g in beside[f] if rank(g) < rank(f)]
        if under and max(under) > 1e-5:
            lift[f] = min(max(under), need * 6)
    start = 0
    for n, obj in enumerate(objects):
        size = len(obj.data.polygons)
        mine = {f - start: up for f, up in lift.items() if start <= f < start + size}
        if mine:
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bm.faces.ensure_lookup_table()
            back = obj.matrix_world.to_3x3().inverted()
            old = [bm.faces[i] for i in mine]
            for face_, (i, up) in zip(old, mine.items()):
                fresh = face_.copy()
                by = back @ type(obj.location)(facing[start + i] * up)
                for v in fresh.verts:
                    v.co += by
            bmesh.ops.delete(bm, geom=old, context="FACES")
            bm.to_mesh(obj.data)
            bm.free()
        start += size
    return len(lift)
