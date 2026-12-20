"""Geometric spline, Class-A surface lofting, panel flange, and bmesh utilities for Blender 5.3+."""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix


def ensure_collection(name: str, parent: bpy.types.Collection | None = None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def link_to_collection(obj: bpy.types.Object, col: bpy.types.Collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def create_mesh_object(
    name: str,
    bm: bmesh.types.BMesh,
    col: bpy.types.Collection,
    material: bpy.types.Material | None = None,
    recalc_normals: bool = True,
    smooth: bool = True,
) -> bpy.types.Object:
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    if recalc_normals and len(bm.faces) > 0:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    return obj


def add_mirror_x(obj: bpy.types.Object, merge_threshold: float = 0.0005, use_clip: bool = True):
    mod = obj.modifiers.new(name="MirrorX", type="MIRROR")
    mod.use_axis[0] = True
    mod.use_axis[1] = False
    mod.use_axis[2] = False
    mod.use_clip = use_clip
    mod.merge_threshold = merge_threshold
    return mod


def add_solidify(obj: bpy.types.Object, thickness: float = 0.0028, offset: float = -1.0):
    mod = obj.modifiers.new(name="PanelThickness", type="SOLIDIFY")
    mod.thickness = thickness
    mod.offset = offset
    mod.use_even_offset = True
    mod.use_rim = True
    return mod


def add_subsurf(obj: bpy.types.Object, levels: int = 2, render_levels: int | None = None):
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = render_levels if render_levels is not None else levels
    mod.use_creases = True
    return mod


def add_bevel(obj: bpy.types.Object, width: float = 0.0015, segments: int = 2, angle_deg: float = 32.0):
    mod = obj.modifiers.new(name="EdgeBevel", type="BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_deg)
    mod.harden_normals = False
    return mod


def add_weighted_normal(obj: bpy.types.Object):
    mod = obj.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
    mod.keep_sharp = True
    return mod


def catmull_rom_point(p0: Vector, p1: Vector, p2: Vector, p3: Vector, t: float) -> Vector:
    """Centripetal/uniform Catmull-Rom spline interpolation between p1 and p2."""
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def sample_catmull_rom(points: list[tuple[float, float, float] | Vector], subdivisions: int = 4) -> list[Vector]:
    """Subdivide a 3D control polyline smoothly using Catmull-Rom interpolation."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    if n < 2 or subdivisions <= 1:
        return pts
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out: list[Vector] = []
    for i in range(n - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for s in range(subdivisions):
            t = s / float(subdivisions)
            out.append(catmull_rom_point(p0, p1, p2, p3, t))
    out.append(pts[-1].copy())
    return out


def get_edge_crease_layer(bm: bmesh.types.BMesh):
    if hasattr(bm.edges.layers, "float"):
        layer = bm.edges.layers.float.get("crease_edge")
        if layer is None:
            layer = bm.edges.layers.float.new("crease_edge")
        return layer
    return bm.edges.layers.crease.verify()


def _insert_boundary_support_loops(
    grid: list[list[tuple[float, float, float] | Vector]],
    skip_col0_centerline: bool = False,
    alpha: float = 0.08,
) -> tuple[list[list[Vector]], dict[int, int], dict[int, int]]:
    """
    Insert tight Catmull-Clark support loops (at `alpha` from open perimeter edges)
    so Subsurf panels hold exact millimeter shutlines & sharp corners without pillowing,
    while preserving G2 mirror smoothness across X=0 when `skip_col0_centerline=True`.
    Returns (new_grid, row_index_map, col_index_map).
    """
    vgrid = [[Vector(p) for p in row] for row in grid]
    R = len(vgrid)
    C = len(vgrid[0])

    # 1. Columns support
    col_specs: list[tuple[int, int, float]] = [(0, 0, 0.0)]
    if not skip_col0_centerline and C >= 2:
        col_specs.append((0, 1, alpha))
    for c in range(1, C - 1):
        col_specs.append((c, c, 0.0))
    if C >= 2:
        col_specs.append((C - 2, C - 1, 1.0 - alpha))
    if C > 1:
        col_specs.append((C - 1, C - 1, 0.0))

    col_map: dict[int, int] = {}
    for new_c, (ca, cb, t) in enumerate(col_specs):
        if ca == cb:
            col_map[ca] = new_c

    g_cols: list[list[Vector]] = []
    for r in range(R):
        nrow = []
        for ca, cb, t in col_specs:
            nrow.append(vgrid[r][ca].lerp(vgrid[r][cb], t) if ca != cb else vgrid[r][ca].copy())
        g_cols.append(nrow)

    # 2. Rows support
    row_specs: list[tuple[int, int, float]] = [(0, 0, 0.0)]
    if R >= 2:
        row_specs.append((0, 1, alpha))
    for r in range(1, R - 1):
        row_specs.append((r, r, 0.0))
    if R >= 2:
        row_specs.append((R - 2, R - 1, 1.0 - alpha))
    if R > 1:
        row_specs.append((R - 1, R - 1, 0.0))

    row_map: dict[int, int] = {}
    for new_r, (ra, rb, t) in enumerate(row_specs):
        if ra == rb:
            row_map[ra] = new_r

    C_new = len(g_cols[0])
    g_final: list[list[Vector]] = []
    for ra, rb, t in row_specs:
        if ra == rb:
            g_final.append([p.copy() for p in g_cols[ra]])
        else:
            g_final.append([g_cols[ra][c].lerp(g_cols[rb][c], t) for c in range(C_new)])

    return g_final, row_map, col_map


def loft_grid_into_bmesh(
    bm: bmesh.types.BMesh,
    grid: list[list[tuple[float, float, float] | Vector]],
    row_creases: dict[int, float] | None = None,
    col_creases: dict[int, float] | None = None,
    flip_winding: bool = False,
    pin_boundaries: bool = False,
    skip_col0_centerline: bool = False,
) -> list[list[bmesh.types.BMVert]]:
    """
    Build a quad surface grid in bmesh from `rows x cols` 3D points.
    Optionally insert tight boundary support loops (`pin_boundaries=True`) and assign Sub-D creases.
    """
    if pin_boundaries and len(grid) >= 2 and len(grid[0]) >= 2:
        grid_use, rmap, cmap = _insert_boundary_support_loops(grid, skip_col0_centerline=skip_col0_centerline)
        if row_creases:
            row_creases = {rmap[k]: v for k, v in row_creases.items() if k in rmap}
        if col_creases:
            col_creases = {cmap[k]: v for k, v in col_creases.items() if k in cmap}
    else:
        grid_use = grid

    rows = len(grid_use)
    cols = len(grid_use[0])
    vgrid: list[list[bmesh.types.BMVert]] = []
    for r in range(rows):
        vrow = []
        for c in range(cols):
            vrow.append(bm.verts.new(Vector(grid_use[r][c])))
        vgrid.append(vrow)

    for r in range(rows - 1):
        for c in range(cols - 1):
            v00 = vgrid[r][c]
            v01 = vgrid[r][c + 1]
            v11 = vgrid[r + 1][c + 1]
            v10 = vgrid[r + 1][c]
            verts = (v00, v10, v11, v01) if flip_winding else (v00, v01, v11, v10)
            try:
                bm.faces.new(verts)
            except ValueError:
                pass

    if row_creases or col_creases:
        bm.edges.ensure_lookup_table()
        clayer = get_edge_crease_layer(bm)
        if row_creases:
            for r_idx, weight in row_creases.items():
                if 0 <= r_idx < rows:
                    for c in range(cols - 1):
                        e = bm.edges.get((vgrid[r_idx][c], vgrid[r_idx][c + 1]))
                        if e is not None:
                            e[clayer] = weight
        if col_creases:
            for c_idx, weight in col_creases.items():
                if 0 <= c_idx < cols:
                    for r in range(rows - 1):
                        e = bm.edges.get((vgrid[r][c_idx], vgrid[r + 1][c_idx]))
                        if e is not None:
                            e[clayer] = weight

    return vgrid


def extrude_profile_along_x(
    bm: bmesh.types.BMesh,
    yz_loop: list[tuple[float, float]],
    x0: float,
    x1: float,
    cap_ends: bool = True,
):
    """Create a clean quad prism/foil spanning x0..x1 from a closed 2D (y, z) profile."""
    ring0 = [bm.verts.new((x0, y, z)) for (y, z) in yz_loop]
    ring1 = [bm.verts.new((x1, y, z)) for (y, z) in yz_loop]
    n = len(yz_loop)
    for i in range(n):
        j = (i + 1) % n
        try:
            bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        except ValueError:
            pass
    if cap_ends and n >= 3:
        try:
            bm.faces.new(list(reversed(ring0)))
            bm.faces.new(ring1)
        except ValueError:
            pass
    return ring0, ring1


def add_swept_tube(
    bm: bmesh.types.BMesh,
    path_pts: list[tuple[float, float, float] | Vector],
    radius_fn,
    sides: int = 16,
    cap_ends: bool = False,
):
    """Sweep a circular/elliptical tube along a 3D path with parallel-transport framing."""
    pts = [Vector(p) for p in path_pts]
    n = len(pts)
    if n < 2:
        return []

    rings = []
    prev_up = Vector((0.0, 0.0, 1.0))
    for i, p in enumerate(pts):
        if i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()

        if abs(tangent.dot(prev_up)) > 0.96:
            prev_up = Vector((1.0, 0.0, 0.0))
        side = tangent.cross(prev_up).normalized()
        up = side.cross(tangent).normalized()
        prev_up = up

        rad = radius_fn(i / float(max(1, n - 1))) if callable(radius_fn) else radius_fn
        rx, rz = (float(rad[0]), float(rad[1])) if isinstance(rad, tuple) else (float(rad), float(rad))

        ring = []
        for s in range(sides):
            ang = 2.0 * math.pi * s / float(sides)
            offset = side * (math.cos(ang) * rx) + up * (math.sin(ang) * rz)
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            try:
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            except ValueError:
                pass

    if cap_ends:
        try:
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])
        except ValueError:
            pass
    return rings
