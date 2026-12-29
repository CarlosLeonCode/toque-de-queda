"""Two colours in one plane flicker in the browser. `planes.py` keeps them apart inside every
piece before the light is baked; this finds those left between pieces in a finished level,
if somebody can see them, and brings the smaller one three millimetres forward.

Run after a build: Blender --background --factory-startup --python tools/clashes.py -- houses FOLDER
It writes the level's .json and .bin into FOLDER; copy them over public/level.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from planes import shared
from mathutils.bvhtree import BVHTree
from mathutils import Vector
name, dest = sys.argv[-2:]; L = os.path.join(HERE, '..', 'public', 'level', '')
j = json.load(open(L + name + '.json')); b = open(L + name + '.bin', 'rb').read(); at = 0; out = []
for kind, w in (('<f4', 3), ('<u2', 3), ('u1', 1), ('u1', 1)):
    rows = []
    for v, t in j['meshes']:
        n = (v if kind == '<f4' else t) * w; rows.append(np.frombuffer(b, kind, n, at).reshape(-1, w)); at += n * np.dtype(kind).itemsize
    out.append(rows)
lights = max(1, len(j.get('lights') or [1])); groups = {}
for i, e in enumerate(j['instances']):
    k = e['mesh']; t = len(out[1][k])
    if e.get('far') or e['name'] == 'earth': drawn = np.ones(t, bool)
    else: drawn = np.frombuffer(b, 'u1', t * 3 * lights, at).reshape(t, -1).any(1); at += t * 3 * lights
    groups.setdefault(e.get('kind', 0), []).append((i, e, drawn))
rng = np.random.default_rng(2); fan = rng.normal(size=(9, 3)); fan /= np.linalg.norm(fan, axis=1, keepdims=True)
move = {}; HOW = .003
for kind, some in groups.items():
    T, C, O, I = [], [], [], []
    for i, e, drawn in some:
        if e.get('day') == 0: continue
        m = np.array(e['matrix'], float).reshape(3, 4); k = e['mesh']; p = out[0][k].astype(float) @ m[:, :3].T + m[:, 3]
        t = p[out[1][k]][drawn]; T.append(t); C.append(out[2][k][:, 0].astype(int)[drawn]); O.append(np.full(len(t), i)); I.append(np.flatnonzero(drawn))
    T, C, O, I = map(np.concatenate, (T, C, O, I))
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); big = np.abs(n).argmax(1); back = n[np.arange(len(n)), big] < 0
    F = T.copy(); F[back] = F[back][:, ::-1]
    pairs, normal, depth, size, _ = shared(F, C, .0004, 6e-4)
    tree = BVHTree.FromPolygons(T.reshape(-1, 3).tolist(), np.arange(len(T) * 3).reshape(-1, 3).tolist(), all_triangles=True)
    plane = {}
    key = lambda t: (int(O[t]), int(C[t]), tuple(np.round(normal[t], 2)), round(float(depth[t]), 3))
    for t in {t for p in pairs for t in p}: plane[key(t)] = plane.get(key(t), 0) + size[t]
    count = 0
    for a, c in pairs:
        if back[a] != back[c]: continue
        s = a if size[a] < size[c] else c; mid = T[s].mean(0); look = normal[a] * (-1 if back[a] else 1); start = Vector(mid + look * .003); free = 0
        for f in fan:
            f = f * np.sign(f @ look) + look * .4; free += tree.ray_cast(start, Vector(f / np.linalg.norm(f)), .7)[0] is None
        if free < 5: continue
        # Of two in one plane, the colour that covers less of it goes in front.
        s = a if (plane[key(a)], key(a)) < (plane[key(c)], key(c)) else c; e = j['instances'][O[s]]; m = np.array(e['matrix'], float).reshape(3, 4)[:, :3]
        move.setdefault(e['mesh'], {})[int(I[s])] = tuple(np.round(m.T @ look, 3)); count += 1
    print('==', name, j['kinds'][kind]['name'] if 'kinds' in j else '', 'clashes', count, flush=True)
at, offs = 0, []
for w, who in ((12, 0), (6, 1), (1, 1), (1, 1)):
    offs.append([]); 
    for m in j['meshes']: offs[-1].append(at); at += m[who] * w
f = bytearray(b); extra = {}
for k, faces in move.items():
    tri = out[1][k].copy(); pos = out[0][k]; fresh, rows = {}, []
    for t, way in faces.items():
        for q in range(3):
            v = int(out[1][k][t, q]); g = (v, way)
            if g not in fresh: fresh[g] = len(pos) + len(rows); rows.append(pos[v] + np.array(way) * HOW)
            tri[t, q] = fresh[g]
    if len(pos) + len(rows) > 65535: print('too many', k); continue
    f[offs[1][k]:offs[1][k] + tri.size * 2] = tri.astype('<u2').tobytes(); extra[k] = np.array(rows, '<f4')
parts, last = [], 0
for k in sorted(extra):
    cut = offs[0][k] + j['meshes'][k][0] * 12; parts += [bytes(f[last:cut]), extra[k].tobytes()]; last = cut; j['meshes'][k][0] += len(extra[k])
parts.append(bytes(f[last:])); new = b''.join(parts)
open(f'{dest}/{name}.bin', 'wb').write(new); json.dump(j, open(f'{dest}/{name}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print('MOVED', sum(map(len, move.values())), 'faces in', len(extra), 'meshes', len(b), '->', len(new), flush=True)
