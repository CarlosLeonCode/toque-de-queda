"""Shared helpers for building zompol's low-poly models in Blender.

Conventions: metres, Z up, models face -Y (which becomes +Z in glTF),
origin on the ground at the centre. Every face stores a palette colour name
that becomes a UV into one shared swatch atlas when the mesh is finished.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "models")
PREVIEWS = os.path.join(ROOT, "previews")

PALETTE = {
    # taxi
    "yellow": "F7B011", "yellow_dk": "D98A0A", "yellow_lt": "FFC933", "rubber": "23242A",
    "plastic": "33353D", "plastic_lt": "4B4E58", "chrome": "B9BEC6", "chrome_dk": "7C828E",
    "lens": "EDEAD6", "amber": "F28A1C", "red_light": "C2211C", "plate": "F1F0E8",
    "ink": "17181C", "seat": "4A5563", "seat_dk": "343C48", "orange": "E8741A",
    "cover": "B99E78", "cover_dk": "94795A", "glass": "3F6670", "glass_lt": "8DB4B8",
    # house
    "wall_blue": "3E7FB0", "wall_blue_dk": "336C98", "wall_white": "F2E8D3", "wall_white_dk": "DCCDB0",
    "wall_ochre": "E2A23B", "wall_ochre_dk": "C98A2B", "zocalo_red": "A33B2C", "zocalo_green": "2F6B52",
    "tile_a": "C0592F", "tile_b": "AA4A28", "tile_c": "D06F3D", "tile_d": "8F3C24",
    "wood": "6B3F24", "wood_dk": "4C2B1A", "wood_lt": "8C5731", "green_wood": "2C6A4F",
    "green_wood_dk": "1F4E3B", "green_wood_lt": "3C8465", "stone": "A79F92", "stone_dk": "857D72",
    "stone_lt": "C2BAAB", "iron": "2B2D33", "iron_lt": "43464F", "adobe": "B9794A", "adobe_dk": "99603A",
    "leaf": "7C9A2C", "leaf_dk": "5E7A24", "flower_red": "D8342C", "flower_pink": "E8628F",
    "clay": "B4552F", "inside": "2A2228", "curtain": "D9CBB0", "lamp": "FFE2A0",
    # zombie
    "skin": "A9B08C", "skin_dk": "858E68", "skin_lt": "BEC4A4", "flesh": "9C2F2A", "flesh_dk": "6E1D1D", "bruise": "57424A",
    "bone": "E6DCC0", "hair": "2C2623", "hair_lt": "443A34", "eye": "F3E9B0", "gum": "571A1F",
    "wool": "8A5A36", "wool_dk": "5F3B24", "wool_lt": "E3D2AE", "wool_red": "A8352A", "wool_blue": "2F4A66",
    "felt": "3A3029", "felt_lt": "544538", "felt_band": "A8352A", "shirt": "D8D3C4", "shirt_dk": "B9B2A0",
    "trouser": "46505E", "trouser_dk": "353D49", "trouser_lt": "5B6675", "shoe": "3B261B", "shoe_sole": "1E1714",
    "blood": "7E1616", "apron": "EFE7D6", "asphalt": "5B5A60", "sidewalk": "CFC6B6",
    # street
    "cobble_a": "8F8983", "cobble_b": "827C77", "cobble_c": "9C958C", "cobble_d": "766F6B", "joint": "5A5350",
    "slab_a": "B9AF9F", "slab_b": "ADA292", "slab_c": "C4BAAA", "kerb": "CFC7B8", "kerb_dk": "A89F90",
    "plank": "B58B58", "plank_dk": "8D693F", "plank_lt": "CDA56F", "card": "C99C62", "card_dk": "A67C48",
    "bag": "2E3038", "bag_lt": "454854", "paper": "E9E4D6", "iron_green": "2E4A40",
    # bus
    "bus_red": "CF2A1E", "bus_red_dk": "A61F17", "bus_red_lt": "E2432F", "bus_grey": "C9CCD0", "bellows": "3C3D45",
    "bellows_dk": "26272D", "led": "FFB733",
    # cart
    "cart_green": "2F8F5B", "cart_green_dk": "237048", "steel": "B4BABF", "steel_dk": "8B9299", "arepa": "EDC979",
    "arepa_dk": "B77B36", "gas": "E0641E", "gas_dk": "B54C14", "canvas_red": "D83A2B", "canvas": "F4EAD2",
    # hills
    "hill_a": "4E8A3E", "hill_b": "3F7638", "hill_c": "639C45", "hill_d": "316234", "hill_e": "7BAE52", "rock": "9A8A70",
    "rock_dk": "7D6E58", "trunk": "6A4F38",
    # further houses and clothes
    "wall_terra": "CF6A46", "wall_terra_dk": "B45838", "wall_green": "6FA287", "wall_green_dk": "5C8D73",
    "zocalo_blue": "2C5583", "zocalo_grey": "6F6A68", "blue_wood": "2E5E92", "blue_wood_dk": "234A74", "blue_wood_lt": "417AB3",
    "knit": "8A4A6B", "knit_dk": "6D3853", "skirt": "3D4A3E", "skirt_dk": "2E3930", "hair_grey": "A5A29B",
}
NAMES = list(PALETTE)
GRID = 12
CELL = 8

GLASS = 1
GLOW = 2


def hex_rgb(value):
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def linear(value):
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in hex_rgb(value))


def swatch_uv(name):
    i = NAMES.index(name)
    return ((i % GRID + 0.5) / GRID, 1 - (i // GRID + 0.5) / GRID)


def atlas_image():
    image = bpy.data.images.get("zompol_palette")
    if image:
        return image
    side = GRID * CELL
    image = bpy.data.images.new("zompol_palette", side, side, alpha=False)
    pixels = [0.0] * (side * side * 4)
    for i, name in enumerate(NAMES):
        rgb = hex_rgb(PALETTE[name])
        cx, cy = i % GRID, GRID - 1 - i // GRID
        for y in range(cy * CELL, (cy + 1) * CELL):
            for x in range(cx * CELL, (cx + 1) * CELL):
                pixels[(y * side + x) * 4:(y * side + x) * 4 + 4] = [*rgb, 1.0]
    image.pixels = pixels
    image.filepath_raw = os.path.join(MODELS, "zompol_palette.png")
    image.file_format = "PNG"
    image.save()
    image.pack()
    return image


def _material(name):
    material = bpy.data.materials.get(name)
    if material:
        return material, None, None
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    return material, tree, shader


def materials():
    base, tree, shader = _material("zp_palette")
    if shader:
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = atlas_image()
        tex.interpolation = "Closest"
        tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = 0.72
        shader.inputs["Specular IOR Level"].default_value = 0.25
    glass, tree, shader = _material("zp_glass")
    if shader:
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = atlas_image()
        tex.interpolation = "Closest"
        tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = 0.12
        shader.inputs["Alpha"].default_value = 0.42
        glass.surface_render_method = "BLENDED"
    glow, tree, shader = _material("zp_glow")
    if shader:
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = atlas_image()
        tex.interpolation = "Closest"
        tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
        tree.links.new(tex.outputs["Color"], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 0.6
        shader.inputs["Roughness"].default_value = 0.5
    return [base, glass, glow]


class Part:
    """A bmesh whose faces carry a palette index and a material slot."""

    def __init__(self):
        self.bm = bmesh.new()
        # Adding a layer invalidates references, so create both before any face.
        self.bm.faces.layers.int.new("swatch")
        self.bm.faces.layers.int.new("cut")
        self.color = self.bm.faces.layers.int["swatch"]
        self.mark = self.bm.faces.layers.int["cut"]

    # -- faces -----------------------------------------------------------
    def paint(self, faces, color, slot=0):
        index = NAMES.index(color)
        for face in faces:
            face[self.color] = index
            face.material_index = slot
        return list(faces)

    def face(self, points, color, slot=0):
        verts = [self.bm.verts.new(p) for p in points]
        return self.paint([self.bm.faces.new(verts)], color, slot)[0]

    def outward(self, faces):
        bmesh.ops.recalc_face_normals(self.bm, faces=list(faces))
        return faces

    def loft(self, rings, color, closed=True, caps=(True, True), slot=0, colors=None, fix=True):
        """Bridge equal-length rings. `colors(i, j)` may override per quad."""
        rows = [[self.bm.verts.new(p) for p in ring] for ring in rings]
        faces = []
        count = len(rows[0])
        for i in range(len(rows) - 1):
            for j in range(count if closed else count - 1):
                k = (j + 1) % count
                quad = [rows[i][j], rows[i][k], rows[i + 1][k], rows[i + 1][j]]
                unique = []
                for v in quad:
                    if all((v.co - u.co).length > 1e-6 for u in unique):
                        unique.append(v)
                if len(unique) < 3:
                    continue
                name = colors(i, j) if colors else None
                faces += self.paint([self.bm.faces.new(unique)], name or color, slot)
        for end, wanted in zip((0, -1), caps):
            if closed and wanted:
                spread = max((v.co - rows[end][0].co).length for v in rows[end])
                if spread > 1e-5:
                    faces += self.paint([self.bm.faces.new(rows[end])], color, slot)
        if closed and fix:
            self.weld([v for r in rows for v in r])
            faces = [f for f in faces if f.is_valid]
            self.outward(faces)
        return faces

    def weld(self, verts=None, dist=1e-5):
        bmesh.ops.remove_doubles(self.bm, verts=verts or self.bm.verts[:], dist=dist)

    # -- solids ----------------------------------------------------------
    def box(self, size, at=(0, 0, 0), color="stone", chamfer=0.0, turn=None, taper=(1, 1), slot=0, segments=1):
        """Box centred on `at`; `taper` scales the top face."""
        sx, sy, sz = (s / 2 for s in size)
        tx, ty = taper
        ring = lambda z, kx, ky: [(-sx * kx, -sy * ky, z), (sx * kx, -sy * ky, z), (sx * kx, sy * ky, z), (-sx * kx, sy * ky, z)]
        faces = self.loft([ring(-sz, 1, 1), ring(sz, tx, ty)], color, slot=slot)
        verts = {v for f in faces for v in f.verts}
        if chamfer:
            faces = self.bevel(faces, chamfer, segments)
            verts = {v for f in faces for v in f.verts}
        matrix = Matrix.Translation(at) @ (turn.to_4x4() if turn else Matrix())
        bmesh.ops.transform(self.bm, matrix=matrix, verts=list(verts))
        return faces

    def bevel(self, faces, width, segments=1, angle=30, edges=None):
        faces = [f for f in faces if f.is_valid]
        color, slot = faces[0][self.color], faces[0].material_index
        if edges is None:
            edges = {e for f in faces for e in f.edges
                     if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)}
        result = bmesh.ops.bevel(self.bm, geom=list(edges), offset=width, offset_type="OFFSET",
                                 segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True,
                                 material=-1)
        fresh = [f for f in result["faces"]]
        for face in fresh:
            if face[self.color] == 0 and color != 0:
                face[self.color] = color
            face.material_index = slot
        keep = {f for f in faces if f.is_valid} | set(fresh)
        return list(keep)

    def prism(self, outline, depth, frame, color, chamfer=0.0, slot=0):
        """Extrude a 2D outline by `depth`; `frame` maps (u, v, n) to space."""
        back = [frame @ Vector((u, v, 0)) for u, v in outline]
        front = [frame @ Vector((u, v, depth)) for u, v in outline]
        faces = self.loft([back, front], color, slot=slot)
        return self.bevel(faces, chamfer) if chamfer else faces

    def lathe(self, profile, sides, at=(0, 0, 0), color="stone", axis="Z", colors=None, phase=0.5, slot=0, turn=None, caps=(True, True)):
        """Revolve (radius, height) pairs."""
        rings = []
        for radius, height in profile:
            ring = []
            for s in range(sides):
                a = math.tau * (s + phase) / sides
                ring.append(Vector((radius * math.cos(a), radius * math.sin(a), height)))
            rings.append(ring)
        spin = {"Z": Matrix(), "X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(math.pi / 2, 4, "X")}[axis]
        matrix = Matrix.Translation(at) @ (turn.to_4x4() if turn else Matrix()) @ spin
        rings = [[matrix @ p for p in ring] for ring in rings]
        return self.loft(rings, color, colors=(lambda i, j: colors[i]) if colors else None, slot=slot, caps=caps)

    def sweep(self, profile, path, color, up=(0, 0, 1), closed=False, caps=(True, True), slot=0, scale=None):
        """Sweep a 2D profile (side, up) along a polyline with mitred joints."""
        path = [Vector(p) for p in path]
        up = Vector(up)
        rings = []
        n = len(path)
        for i, p in enumerate(path):
            before = path[i - 1] if (i or closed) else None
            after = path[(i + 1) % n] if (i < n - 1 or closed) else None
            d0 = (p - before).normalized() if before is not None else None
            d1 = (after - p).normalized() if after is not None else None
            d = ((d0 or d1) + (d1 or d0)).normalized()
            side = d.cross(up).normalized()
            real_up = side.cross(d).normalized()
            stretch = 1.0
            if d0 is not None and d1 is not None:
                stretch = 1 / max(0.35, math.sqrt(max(0.0, (1 + d0.dot(d1)) / 2)))
            k = scale[i] if scale else 1.0
            # Mitre only in the plane of the bend.
            bend = (d1 - d0) if d0 is not None and d1 is not None else Vector()
            in_side = abs(bend.dot(side)) >= abs(bend.dot(real_up))
            ks, ku = (stretch, 1) if in_side else (1, stretch)
            rings.append([p + side * (u * k * ks) + real_up * (v * k * ku) for u, v in profile])
        if closed:
            rings.append([v.copy() for v in rings[0]])
            caps = (False, False)
        return self.loft(rings, color, caps=caps, slot=slot)

    # -- cutting ---------------------------------------------------------
    def cut(self, faces, outline, axis):
        """Knife a convex 2D outline into `faces`, projected along `axis`.

        `axis` is "X" (outline in y,z) or "Y" (outline in x,z) or "Z" (x,y).
        Returns the faces inside the outline.
        """
        lift = {"X": lambda a, b: Vector((0, a, b)), "Y": lambda a, b: Vector((a, 0, b)),
                "Z": lambda a, b: Vector((a, b, 0))}[axis]
        along = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}[axis]
        points = [lift(*p) for p in outline]
        centre = sum(points, Vector()) / len(points)
        tag = self.mark
        for f in self.bm.faces:
            f[tag] = 0
        for f in faces:
            if f.is_valid:
                f[tag] = 1
        for a, b in zip(points, points[1:] + points[:1]):
            normal = (b - a).cross(along).normalized()
            if normal.dot(centre - a) < 0:
                normal.negate()
            geom = set()
            for f in self.bm.faces:
                if f[tag] == 1:
                    geom.add(f)
                    geom.update(f.edges)
                    geom.update(f.verts)
            if not geom:
                break
            bmesh.ops.bisect_plane(self.bm, geom=list(geom), dist=1e-5, plane_co=a, plane_no=normal)
            for f in self.bm.faces:
                if f[tag] == 1 and (f.calc_center_median() - a).dot(normal) < 0:
                    f[tag] = 2
        # Faces that were offered but fall outside, for callers that need them.
        self.rest = [f for f in self.bm.faces if f[tag] == 2]
        return [f for f in self.bm.faces if f[tag] == 1]

    def sink(self, faces, offset, wall=None):
        """Extrude a face region by a vector and return (moved faces, walls)."""
        faces = list(dict.fromkeys(f for f in faces if f.is_valid))
        result = bmesh.ops.extrude_face_region(self.bm, geom=faces)
        moved = [g for g in result["geom"] if isinstance(g, bmesh.types.BMFace)]
        verts = {v for f in moved for v in f.verts}
        bmesh.ops.translate(self.bm, vec=Vector(offset), verts=list(verts))
        walls = {f for v in verts for f in v.link_faces} - set(moved)
        bmesh.ops.delete(self.bm, geom=[f for f in faces if f.is_valid], context="FACES_ONLY")
        walls = [f for f in walls if f.is_valid]
        if wall:
            self.paint(walls, wall)
        return moved, walls

    def tidy(self, faces, angle=0.4):
        """Dissolve coplanar cuts without crossing colour borders."""
        faces = [f for f in faces if f.is_valid]
        edges = {e for f in faces for e in f.edges
                 if len(e.link_faces) == 2 and e.link_faces[0][self.color] == e.link_faces[1][self.color]
                 and e.link_faces[0].material_index == e.link_faces[1].material_index
                 and e.calc_face_angle(9) < math.radians(angle)}
        if edges:
            bmesh.ops.dissolve_edges(self.bm, edges=list(edges), use_verts=False)
        loose = [v for v in self.bm.verts if v.is_valid and len(v.link_edges) == 2 and v.link_faces
                 and abs((v.link_edges[0].other_vert(v).co - v.co).normalized().dot(
                     (v.link_edges[1].other_vert(v).co - v.co).normalized()) + 1) < 1e-4]
        if loose:
            bmesh.ops.dissolve_verts(self.bm, verts=loose)

    # -- assembly --------------------------------------------------------
    def move(self, faces, matrix):
        verts = {v for f in faces if f.is_valid for v in f.verts}
        bmesh.ops.transform(self.bm, matrix=matrix, verts=list(verts))
        if matrix.determinant() < 0:
            bmesh.ops.reverse_faces(self.bm, faces=[f for f in faces if f.is_valid])
        return faces

    def mirror(self, faces=None, axis=0):
        """Duplicate across a plane through the origin and weld the seam."""
        faces = [f for f in (faces or self.bm.faces[:]) if f.is_valid]
        copy = bmesh.ops.duplicate(self.bm, geom=faces)["geom"]
        fresh = [g for g in copy if isinstance(g, bmesh.types.BMFace)]
        scale = [1, 1, 1]
        scale[axis] = -1
        self.move(fresh, Matrix.Diagonal((*scale, 1)))
        seam = [v for f in faces + fresh for v in f.verts if abs(v.co[axis]) < 1e-5]
        if seam:
            bmesh.ops.remove_doubles(self.bm, verts=list(set(seam)), dist=2e-5)
        return faces + [f for f in fresh if f.is_valid]

    def add(self, other, matrix=None):
        """Copy another part into this one."""
        table = {}
        flip = matrix is not None and matrix.determinant() < 0
        for v in other.bm.verts:
            table[v] = self.bm.verts.new(matrix @ v.co if matrix else v.co)
        faces = []
        for f in other.bm.faces:
            order = [table[v] for v in f.verts]
            fresh = self.bm.faces.new(order[::-1] if flip else order)
            fresh[self.color] = f[other.color]
            fresh.material_index = f.material_index
            faces.append(fresh)
        return faces

    def finish(self, name, parent=None, at=None):
        """Bake palette UVs, shade flat and create the object."""
        bm = self.bm
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], ngon_method="BEAUTY")
        if at:
            bmesh.ops.translate(bm, vec=-Vector(at), verts=bm.verts[:])
        uv = bm.loops.layers.uv.new("UVMap")
        for face in bm.faces:
            face.smooth = False
            spot = swatch_uv(NAMES[face[self.color]])
            for loop in face.loops:
                loop[uv].uv = spot
        mesh = bpy.data.meshes.new(name)
        for layer in ("swatch", "cut"):
            found = bm.faces.layers.int.get(layer)
            if found:
                bm.faces.layers.int.remove(found)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        for material in materials():
            mesh.materials.append(material)
        bpy.context.scene.collection.objects.link(obj)
        if at:
            obj.location = at
        if parent:
            obj.parent = parent
        return obj


def frame(origin, u, v):
    """Matrix whose columns are u, v and their normal."""
    u, v = Vector(u).normalized(), Vector(v).normalized()
    n = u.cross(v).normalized()
    m = Matrix((u, v, n)).transposed().to_4x4()
    return Matrix.Translation(origin) @ m


# -- lettering ----------------------------------------------------------------
# Own octagonal stencil letters as polylines on a 4 x 6 cell.
_C = 0.9
GLYPHS = {
    "T": (4, [[(0, 6), (4, 6)], [(2, 6), (2, 0)]]),
    "A": (4, [[(0, 0), (0, 6 - _C), (_C, 6), (4 - _C, 6), (4, 6 - _C), (4, 0)], [(0, 2.4), (4, 2.4)]]),
    "X": (4, [[(0, 0), (4, 6)], [(0, 6), (4, 0)]]),
    "I": (0, [[(0, 0), (0, 6)]]),
    "Z": (4, [[(0, 6), (4, 6), (0, 0), (4, 0)]]),
    "P": (4, [[(0, 0), (0, 6), (4 - _C, 6), (4, 6 - _C), (4, 2.6 + _C), (4 - _C, 2.6), (0, 2.6)]]),
    "L": (3.6, [[(0, 6), (0, 0), (3.6, 0)]]),
    "0": (4, [[(_C, 0), (0, _C), (0, 6 - _C), (_C, 6), (4 - _C, 6), (4, 6 - _C), (4, _C), (4 - _C, 0), (_C, 0)]]),
    "2": (4, [[(0, 5), (_C, 6), (4 - _C, 6), (4, 6 - _C), (4, 4), (0, 0), (4, 0)]]),
    "3": (4, [[(0, 6), (4 - _C, 6), (4, 6 - _C), (4, 3 + _C), (4 - _C, 3), (4, 3 - _C), (4, _C), (4 - _C, 0), (0, 0)],
              [(1, 3), (4 - _C, 3)]]),
    "-": (2, [[(0, 3), (2, 3)]]),
    "S": (4, [[(4, 6 - _C), (4 - _C, 6), (_C, 6), (0, 6 - _C), (0, 3 + _C), (_C, 3), (4 - _C, 3), (4, 3 - _C), (4, _C), (4 - _C, 0), (_C, 0), (0, _C)]]),
    "N": (4, [[(0, 0), (0, 6), (4, 0), (4, 6)]]),
    "E": (3.6, [[(3.6, 6), (0, 6), (0, 0), (3.6, 0)], [(0, 3), (3, 3)]]),
    "R": (4, [[(0, 0), (0, 6), (4 - _C, 6), (4, 6 - _C), (4, 2.6 + _C), (4 - _C, 2.6), (0, 2.6)], [(2, 2.6), (4, 0)]]),
    "V": (4, [[(0, 6), (2, 0), (4, 6)]]),
    "C": (4, [[(4, 6 - _C), (4 - _C, 6), (_C, 6), (0, 6 - _C), (0, _C), (_C, 0), (4 - _C, 0), (4, _C)]]),
    "O": (4, [[(_C, 0), (0, _C), (0, 6 - _C), (_C, 6), (4 - _C, 6), (4, 6 - _C), (4, _C), (4 - _C, 0), (_C, 0)]]),
    "D": (4, [[(0, 0), (0, 6), (4 - _C, 6), (4, 6 - _C), (4, _C), (4 - _C, 0), (0, 0)]]),
    "M": (4.6, [[(0, 0), (0, 6), (2.3, 2.6), (4.6, 6), (4.6, 0)]]),
    "U": (4, [[(0, 6), (0, _C), (_C, 0), (4 - _C, 0), (4, _C), (4, 6)]]),
    "J": (3.6, [[(3.6, 6), (3.6, _C), (3.6 - _C, 0), (_C, 0), (0, _C)]]),
    "1": (1.6, [[(0, 4.6), (1.6, 6), (1.6, 0)]]),
    "4": (4, [[(3, 0), (3, 6), (0, 2), (4, 2)]]),
    "5": (4, [[(4, 6), (0, 6), (0, 3.4), (4 - _C, 3.4), (4, 3.4 - _C), (4, _C), (4 - _C, 0), (0, 0)]]),
    "8": (4, [[(_C, 0), (0, _C), (0, 3 - _C), (_C, 3), (0, 3 + _C), (0, 6 - _C), (_C, 6), (4 - _C, 6), (4, 6 - _C), (4, 3 + _C), (4 - _C, 3), (4, 3 - _C), (4, _C), (4 - _C, 0), (_C, 0)],
              [(_C, 3), (4 - _C, 3)]]),
    "7": (4, [[(0, 6), (4, 6), (1.4, 0)]]),
    " ": (1.6, []),
}


def _stroke(points, half):
    """Return quads for a polyline of constant width, mitred at the joints."""
    pts = [Vector((*p, 0)) for p in points]
    closed = (pts[0] - pts[-1]).length < 1e-6
    if closed:
        pts = pts[:-1]
    n = len(pts)
    left, right = [], []
    for i, p in enumerate(pts):
        a = pts[i - 1] if (i or closed) else None
        b = pts[(i + 1) % n] if (i < n - 1 or closed) else None
        d0 = (p - a).normalized() if a is not None else (b - p).normalized()
        d1 = (b - p).normalized() if b is not None else d0
        n0, n1 = Vector((-d0.y, d0.x, 0)), Vector((-d1.y, d1.x, 0))
        m = (n0 + n1).normalized()
        k = half / max(0.45, m.dot(n0))
        ext0 = -d1 * half if a is None else Vector()
        ext1 = d0 * half if b is None else Vector()
        left.append(p + m * k + ext0 + ext1)
        right.append(p - m * k + ext0 + ext1)
    count = n if closed else n - 1
    return [[right[i], right[(i + 1) % n], left[(i + 1) % n], left[i]] for i in range(count)]


def text(part, words, height, place, color, weight=1.15, gap=1.7, slot=0, lift=0.0):
    """Write flat letters centred on `place` (a frame matrix)."""
    unit = height / (6 + weight)
    width = sum(GLYPHS[c][0] + gap + weight for c in words) - gap - weight
    x = -width / 2
    faces = []
    layer = lift
    for char in words:
        advance, strokes = GLYPHS[char]
        for index, stroke in enumerate(strokes):
            for quad in _stroke(stroke, weight / 2):
                pts = [place @ Vector(((p.x + x) * unit, (p.y - 3) * unit, layer + index * 0.0004)) for p in quad]
                faces.append(part.face(pts, color, slot))
        x += advance + gap + weight
    return faces


# -- scene --------------------------------------------------------------------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(MODELS, exist_ok=True)
    os.makedirs(PREVIEWS, exist_ok=True)


def empty(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def stats(objects):
    tris = 0
    low, high = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    bpy.context.view_layer.update()
    for obj in objects:
        if obj.type != "MESH":
            continue
        obj.data.calc_loop_triangles()
        tris += len(obj.data.loop_triangles)
        for v in obj.data.vertices:
            w = obj.matrix_world @ v.co
            low = Vector(map(min, low, w))
            high = Vector(map(max, high, w))
    return tris, tuple(round(c, 3) for c in high - low), round(low.z, 4)


def export(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    path = os.path.join(MODELS, f"{name}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_animations=False)
    return path


def save_blend(name):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS, f"{name}.blend"), compress=True)


def stage(sun_turn=(50, 0, -38), ground="CFC6B6", sky="5DB7E8"):
    """Warm sun, blue sky and a plain ground; not part of any export."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    out = next(n for n in nodes if n.type == "OUTPUT_WORLD")
    seen = next(n for n in nodes if n.type == "BACKGROUND")
    seen.inputs[0].default_value = (*linear(sky), 1)
    fill = nodes.new("ShaderNodeBackground")
    fill.inputs[0].default_value = (*linear("A9C4E6"), 1)
    fill.inputs[1].default_value = 0.75
    mix, ray = nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeLightPath")
    links.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(fill.outputs[0], mix.inputs[1])
    links.new(seen.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs["Surface"])
    light = bpy.data.lights.new("sun", "SUN")
    light.energy = 3.9
    light.angle = math.radians(1.2)
    light.color = (1.0, 0.89, 0.72)
    sun = bpy.data.objects.new("sun", light)
    sun.rotation_euler = [math.radians(a) for a in sun_turn]
    scene.collection.objects.link(sun)
    floor = bpy.data.meshes.new("stage_ground")
    floor.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    material = bpy.data.materials.new("stage_ground")
    material.use_nodes = True
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*linear(ground), 1)
    shader.inputs["Roughness"].default_value = 0.95
    shader.inputs["Specular IOR Level"].default_value = 0
    floor.materials.append(material)
    scene.collection.objects.link(bpy.data.objects.new("stage_ground", floor))


def shoot(path, eye, target, lens=50, size=(960, 600), samples=48):
    scene = bpy.context.scene
    cam = scene.camera
    if not cam:
        cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.lens = lens
    cam.data.clip_end = 3000
    cam.location = eye
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "METAL"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def args():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
