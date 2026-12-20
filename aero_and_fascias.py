"""Front/Rear Fascias, 3D Shelby Cobra Honeycomb Grille, Open Corner Intakes, Unified Rear Bumper & Compound GT Wing (v2)."""

import math
import bpy
import bmesh
from mathutils import Vector

from .geom_utils import (
    ensure_collection,
    create_mesh_object,
    loft_grid_into_bmesh,
    extrude_profile_along_x,
    add_swept_tube,
    add_mirror_x,
    add_solidify,
    add_subsurf,
    add_bevel,
    add_weighted_normal,
)


def _build_front_fascia_and_grille(col: bpy.types.Collection, spec: dict, mats: dict):
    """
    Build S650 + Hycade GT500 front fascia with WIDE-OPEN lower open-jaw mouth and WIDE-OPEN
    deep recessed polygonal corner brake-cooling intakes (zero sheetmetal blocking apertures!).
    """
    # 1. Shark-Nose Upper Brow Header (overhangs cleanly 15mm ahead of angry-scowl S650 headlamps!)
    bm_brow = bmesh.new()
    x_cols = [0.000, 0.180, 0.360, 0.525, 0.630, 0.720]
    brow_rows = [
        (-2.292, -0.003, 0.708, -0.018),  # meets hood front shutline cleanly across X=0..0.720
        (-2.332, 0.020, 0.703, -0.010),
        (-2.356, 0.046, 0.696, 0.012),    # overhanging S650 shark-nose brow peak!
        (-2.346, 0.052, 0.666, 0.038),    # upper grille ceiling & inner headlamp brow
        (-2.292, 0.040, 0.660, 0.036),
    ]
    bgrid = []
    for yc, yd, zc, zd in brow_rows:
        row = []
        for x in x_cols:
            ux = x / 0.720
            row.append((x, yc + yd * (ux ** 1.65), zc + zd * (ux ** 1.8)))
        bgrid.append(row)
    loft_grid_into_bmesh(
        bm_brow,
        bgrid,
        row_creases={2: 0.65, 3: 0.72},
        pin_boundaries=True,
        skip_col0_centerline=True,
    )
    brow_obj = create_mesh_object("Fascia_Front_SharkNose_Brow", bm_brow, col, mats["body_striped"])
    add_mirror_x(brow_obj, use_clip=True)
    add_solidify(brow_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(brow_obj, levels=2, render_levels=2)

    # 2. Sculpted Bumper Panels AROUND (never across!) the Open-Jaw Lower Grille & Open Corner Intakes
    bm_bmp = bmesh.new()

    # A. 65mm Horizontal GT500 Central Grille Crossbar (Z = 0.430 .. 0.492m, X = 0.000 .. 0.565m)
    bar_grid = [
        [(0.0, -2.305, 0.492), (0.28, -2.298, 0.492), (0.565, -2.275, 0.492)],
        [(0.0, -2.358, 0.488), (0.28, -2.350, 0.488), (0.565, -2.318, 0.486)],
        [(0.0, -2.360, 0.434), (0.28, -2.352, 0.434), (0.565, -2.320, 0.432)],
        [(0.0, -2.305, 0.430), (0.28, -2.298, 0.430), (0.565, -2.275, 0.430)],
    ]
    loft_grid_into_bmesh(bm_bmp, bar_grid, row_creases={1: 0.65, 2: 0.65}, pin_boundaries=True, skip_col0_centerline=True)

    # B. Upper Bumper Cheek Beam (sits flush BELOW angry-scowl S650 headlamp and ABOVE open corner intake!)
    #    flip_winding=True so front face normals point OUTWARD (-Y/+X)!
    upper_cheek = [
        [
            (0.525, -2.330, 0.638),
            (0.660, -2.288, 0.642),
            (0.790, -2.192, 0.648),
            (0.885, -2.075, 0.653),  # meets fender at headlamp outer corner!
            (0.975, -1.905, 0.485),  # follows diagonal fender seam!
        ],
        [
            (0.535, -2.336, 0.555),
            (0.675, -2.296, 0.558),
            (0.815, -2.202, 0.556),
            (0.925, -2.078, 0.542),
            (0.998, -1.855, 0.445),
        ],
        [
            (0.555, -2.328, 0.480),
            (0.695, -2.286, 0.482),
            (0.840, -2.192, 0.482),
            (0.942, -2.078, 0.480),
            (1.015, -1.805, 0.395),
        ],
    ]
    loft_grid_into_bmesh(bm_bmp, upper_cheek, row_creases={2: 0.65}, flip_winding=True, pin_boundaries=True)

    # C. Outer Widebody Bumper Wing Pillar (outboard of open corner brake intake, flip_winding=True -> outward +X/-Y normals!)
    outer_wing = [
        [(0.935, -2.078, 0.480), (0.985, -1.900, 0.480), (1.020, -1.785, 0.295)],
        [(0.955, -2.065, 0.310), (1.005, -1.895, 0.310), (1.024, -1.762, 0.215)],
        [(0.968, -2.055, 0.165), (1.012, -1.890, 0.162), (1.025, -1.748, 0.150)],
        [(0.625, -2.325, 0.145), (0.968, -2.055, 0.112), (1.025, -1.744, 0.112)],
    ]
    loft_grid_into_bmesh(bm_bmp, outer_wing, row_creases={0: 0.55, 3: 0.70}, flip_winding=True, pin_boundaries=True)

    bmp_obj = create_mesh_object("Fascia_Front_BumperCheeks", bm_bmp, col, mats["body_solid"])
    add_mirror_x(bmp_obj, use_clip=False)
    add_solidify(bmp_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(bmp_obj, levels=2, render_levels=2)

    # 3. Protruding Gloss-Black Open-Jaw Lower Grille Surround + Deep Open Corner Intake Ducts + Headlight 'Fangs'
    bm_gb = bmesh.new()
    # A. Open-Jaw Inverted-Trapezoid Lower Grille Bezel (WIDE OPEN center from X=0..0.575, Z=0.146..0.432!)
    jaw_outer = [
        (0.000, -2.378, 0.434),
        (0.505, -2.342, 0.432),
        (0.625, -2.332, 0.112),
        (0.000, -2.382, 0.110),
    ]
    jaw_inner = [
        (0.000, -2.378, 0.402),
        (0.468, -2.344, 0.400),
        (0.575, -2.335, 0.146),
        (0.000, -2.382, 0.144),
    ]
    jaw_back = [
        (0.000, -2.255, 0.402),
        (0.468, -2.245, 0.400),
        (0.575, -2.240, 0.146),
        (0.000, -2.255, 0.144),
    ]
    loft_grid_into_bmesh(bm_gb, [jaw_outer, jaw_inner, jaw_back], row_creases={0: 0.80, 1: 0.80})

    # Pillar divider between lower open-jaw bezel and corner brake intake (X = 0.505..0.635)
    div_grid = [
        [(0.505, -2.342, 0.432), (0.565, -2.325, 0.480)],
        [(0.625, -2.332, 0.112), (0.655, -2.318, 0.145)],
    ]
    loft_grid_into_bmesh(bm_gb, div_grid)

    # B. Deep Open Polygonal Corner Brake-Cooling Intake Duct (X = 0.565 .. 0.962m, Z = 0.145 .. 0.480m)
    shroud_front = [
        (0.565, -2.325, 0.480),
        (0.935, -2.078, 0.480),
        (0.968, -2.055, 0.145),
        (0.635, -2.322, 0.145),
        (0.565, -2.325, 0.480),
    ]
    shroud_in = [
        (0.600, -2.315, 0.450),
        (0.905, -2.095, 0.450),
        (0.935, -2.075, 0.178),
        (0.665, -2.312, 0.178),
        (0.600, -2.315, 0.450),
    ]
    shroud_deep = [(x * 0.95, y + 0.155, z) for (x, y, z) in shroud_in]
    loft_grid_into_bmesh(bm_gb, [shroud_front, shroud_in, shroud_deep], row_creases={0: 0.85, 1: 0.85})
    # Cap back of corner brake duct so zero light leaks through
    bm_gb.faces.new([bm_gb.verts.new(p) for p in shroud_deep[:4]])

    # Internal horizontal aero flow-divider fin inside open corner brake shroud
    fin_grid = [
        [(0.615, -2.320, 0.318), (0.918, -2.088, 0.320)],
        [(0.615, -2.320, 0.304), (0.918, -2.088, 0.306)],
        [(0.615, -2.175, 0.304), (0.885, -1.965, 0.306)],
    ]
    loft_grid_into_bmesh(bm_gb, fin_grid)

    # C. Hycade Outer Headlight Downward-Angled Vertical Intake 'Fang' (S550 GT500 homage!)
    fang_grid = [
        [(0.855, -2.085, 0.650), (0.895, -2.025, 0.650)],
        [(0.895, -2.082, 0.482), (0.935, -2.035, 0.482)],
    ]
    loft_grid_into_bmesh(bm_gb, fang_grid)

    gb_obj = create_mesh_object("Fascia_Front_GlossBlack_OpenJaw_And_Shrouds", bm_gb, col, mats["gloss_black"])
    add_mirror_x(gb_obj, use_clip=False)
    add_solidify(gb_obj, thickness=0.003, offset=-1.0)
    add_bevel(gb_obj, width=0.0015, segments=2)

    # 4. 3D Performance Honeycomb Mesh Lattice (Upper Grille + Lower Open-Jaw Grille)
    bm_mesh = bmesh.new()
    for z_low, z_hi, x_max, y_plane in (
        (0.490, 0.662, 0.530, -2.295),
        (0.146, 0.404, 0.568, -2.305),
    ):
        for d in range(-10, 24):
            x0 = d * 0.030
            x1 = x0 + (z_hi - z_low) * 0.85
            for xa, xb in ((x0, x1), (x1, x0)):
                ca = max(0.0, min(x_max, xa))
                cb = max(0.0, min(x_max, xb))
                if abs(cb - ca) < 0.008:
                    continue
                ya = y_plane + 0.025 * ((ca / x_max) ** 1.6)
                yb = y_plane + 0.025 * ((cb / x_max) ** 1.6)
                v0 = bm_mesh.verts.new((ca, ya, z_low))
                v1 = bm_mesh.verts.new((ca + 0.0035, ya, z_low))
                v2 = bm_mesh.verts.new((cb + 0.0035, yb, z_hi))
                v3 = bm_mesh.verts.new((cb, yb, z_hi))
                try:
                    bm_mesh.faces.new((v0, v1, v2, v3))
                except ValueError:
                    pass

    mesh_obj = create_mesh_object("Fascia_Front_3DHoneycomb_Mesh", bm_mesh, col, mats["satin_black"])
    add_mirror_x(mesh_obj, use_clip=False)
    add_solidify(mesh_obj, thickness=0.004, offset=1.0)

    # 5. Front Supercharger Heat-Exchanger / Intercooler Finned Core
    bm_ic = bmesh.new()
    for i in range(18):
        zf = 0.175 + i * 0.023
        ic_yz = [(-2.242, zf), (-2.242, zf + 0.014), (-2.185, zf + 0.014), (-2.185, zf)]
        extrude_profile_along_x(bm_ic, ic_yz, 0.0, 0.435, cap_ends=True)
    tank_yz = [(-2.250, 0.165), (-2.250, 0.605), (-2.178, 0.605), (-2.178, 0.165)]
    extrude_profile_along_x(bm_ic, tank_yz, 0.435, 0.480, cap_ends=True)
    ic_obj = create_mesh_object("Fascia_Front_Supercharger_Intercooler", bm_ic, col, mats["radiator_alu"])
    add_mirror_x(ic_obj, use_clip=True)

    # 6. Dead-Center Upright 3D Coiled Shelby Cobra Emblem (115mm tall x 75mm wide + dark backing shield)
    bm_cob = bmesh.new()
    cobra_spine = [
        (-0.026, -2.316, 0.502),
        (0.028, -2.318, 0.512),
        (-0.030, -2.322, 0.532),
        (0.024, -2.325, 0.550),
        (0.000, -2.330, 0.580),
        (0.000, -2.338, 0.610),
        (0.000, -2.348, 0.602),
    ]
    def cobra_rad(t: float):
        if t < 0.55:
            r = 0.0055 + 0.0075 * (t / 0.55)
            return (r, r * 0.78)
        elif t < 0.82:
            hood_t = math.sin(((t - 0.55) / 0.27) * math.pi)
            return (0.013 + 0.025 * hood_t, 0.0085)
        else:
            return (0.014, 0.0105)

    add_swept_tube(bm_cob, cobra_spine, cobra_rad, sides=16, cap_ends=True)
    cob_obj = create_mesh_object("Fascia_Front_ShelbyCobra_3DEmblem", bm_cob, col, mats["cobra_chrome"])
    add_subsurf(cob_obj, levels=1, render_levels=2)


def _build_front_splitter_canards_and_side_skirts(col: bpy.types.Collection, spec: dict, mats: dict):
    """Build Hycade protruding two-part carbon front splitter, 135mm endplates, dive canards & side skirts."""
    bm_sp = bmesh.new()
    sp_stations = [
        (0.000, -2.431, -2.180, 0.080, 0.106),
        (0.320, -2.426, -2.180, 0.080, 0.106),
        (0.625, -2.405, -2.160, 0.081, 0.108),
        (0.860, -2.285, -2.010, 0.082, 0.109),
        (0.975, -2.125, -1.820, 0.084, 0.111),
        (1.028, -2.010, -1.744, 0.085, 0.112),
    ]
    top_grid, bot_grid, lead_grid = [], [], []
    for x, yl, yt, zb, zt in sp_stations:
        top_grid.append([(x, yl + 0.012, zt), (x, (yl + yt) * 0.5, zt + 0.004), (x, yt, zt + 0.006)])
        bot_grid.append([(x, yl + 0.018, zb), (x, (yl + yt) * 0.5, zb), (x, yt, zb + 0.004)])
        lead_grid.append([(x, yl + 0.012, zt), (x, yl, (zb + zt) * 0.55), (x, yl + 0.018, zb)])
    loft_grid_into_bmesh(bm_sp, top_grid, flip_winding=True)
    loft_grid_into_bmesh(bm_sp, bot_grid, flip_winding=False)
    loft_grid_into_bmesh(bm_sp, lead_grid, col_creases={1: 0.75}, flip_winding=False)

    # Vertical 135mm Splitter Endplate Winglet at X = 1.022..1.031m
    ep_yz = [(-2.005, 0.086), (-1.750, 0.088), (-1.760, 0.222), (-1.915, 0.215)]
    extrude_profile_along_x(bm_sp, ep_yz, 1.022, 1.031, cap_ends=True)

    sp_obj = create_mesh_object("Aero_Front_Carbon_Splitter", bm_sp, col, mats["carbon_fiber"])
    add_mirror_x(sp_obj, use_clip=True)
    add_bevel(sp_obj, width=0.0015, segments=2)

    # Twin Stainless Splitter Support Tie-Rods
    bm_rod = bmesh.new()
    add_swept_tube(bm_rod, [(0.310, -2.405, 0.105), (0.310, -2.358, 0.220)], 0.0045, sides=12, cap_ends=True)
    rod_obj = create_mesh_object("Aero_Front_Splitter_TieRods", bm_rod, col, mats["cobra_chrome"])
    add_mirror_x(rod_obj, use_clip=False)

    # Swept Carbon Corner Dive-Plane Canards (kept cleanly inside X <= 1.031m widebody front envelope!)
    bm_can = bmesh.new()
    can_grid = [
        [(0.945, -2.070, 0.295), (0.992, -1.885, 0.355)],
        [(0.992, -2.055, 0.308), (1.030, -1.875, 0.372)],
    ]
    loft_grid_into_bmesh(bm_can, can_grid)
    can_obj = create_mesh_object("Aero_Front_Carbon_DiveCanards", bm_can, col, mats["carbon_fiber"])
    add_mirror_x(can_obj, use_clip=False)
    add_solidify(can_obj, thickness=0.005, offset=0.0)
    add_bevel(can_obj, width=0.0012, segments=2)

    # Extended Carbon Side Skirts (Z = 0.090 .. 0.114m) + 170mm Tall Rear Shark-Fin Winglets
    bm_sk = bmesh.new()
    sk_yz = [(-0.965, 0.090), (0.955, 0.090), (0.955, 0.114), (-0.965, 0.114)]
    extrude_profile_along_x(bm_sk, sk_yz, 0.910, 1.030, cap_ends=True)

    rk_yz = [(-0.945, 0.114), (0.920, 0.114), (0.920, 0.145), (-0.945, 0.145)]
    extrude_profile_along_x(bm_sk, rk_yz, 0.910, 0.955, cap_ends=True)

    fin_yz = [(0.680, 0.112), (0.955, 0.090), (0.935, 0.262), (0.840, 0.252)]
    extrude_profile_along_x(bm_sk, fin_yz, 1.022, 1.033, cap_ends=True)

    sk_obj = create_mesh_object("Aero_Side_Carbon_Skirts_And_Winglets", bm_sk, col, mats["carbon_fiber"])
    add_mirror_x(sk_obj, use_clip=False)
    add_bevel(sk_obj, width=0.0018, segments=2)


def _build_rear_fascia_diffuser_and_quad_exhaust(col: bpy.types.Collection, spec: dict, mats: dict):
    """
    Build ONE unified full-width Subsurf rear bumper (eliminating any split seam between center & corners!)
    with dual material slots (striped center + solid outer corners), 4-strake carbon diffuser & 125mm quad pipes.
    """
    # 1. Unified Continuous Full-Width Rear Bumper (X = 0.000 -> 1.036m, Z = 0.398 .. 0.742m)
    bm_rb = bmesh.new()
    x_cols = [0.000, 0.190, 0.240, 0.360, 0.540, 0.720, 0.845, 0.960, 1.034]

    # Top row matches concave tail panel (X <= 0.84) & rear widebody quarter seam (outer_pts[14..18]) to 2mm!
    row_top = [
        (0.000, 2.382, 0.742),
        (0.190, 2.378, 0.742),
        (0.240, 2.375, 0.742),
        (0.360, 2.368, 0.742),
        (0.540, 2.356, 0.742),
        (0.720, 2.346, 0.742),
        (0.842, 2.342, 0.741),
        (0.978, 2.118, 0.653),
        (1.035, 1.835, 0.412),
    ]
    row_shelf = [
        (0.000, 2.432, 0.692),
        (0.190, 2.428, 0.692),
        (0.240, 2.424, 0.692),
        (0.360, 2.416, 0.690),
        (0.540, 2.402, 0.685),
        (0.720, 2.385, 0.675),
        (0.845, 2.345, 0.650),
        (0.975, 2.145, 0.560),
        (1.035, 1.825, 0.345),
    ]
    # License plate alcove recesses smoothly by 28mm inside X <= 0.190m
    row_alc_top = [
        (0.000, 2.402, 0.632),
        (0.190, 2.400, 0.632),
        (0.240, 2.424, 0.632),
        (0.360, 2.418, 0.628),
        (0.540, 2.404, 0.618),
        (0.720, 2.388, 0.600),
        (0.855, 2.342, 0.565),
        (0.980, 2.140, 0.465),
        (1.034, 1.810, 0.275),
    ]
    row_alc_bot = [
        (0.000, 2.402, 0.478),
        (0.190, 2.400, 0.478),
        (0.240, 2.424, 0.478),
        (0.360, 2.418, 0.476),
        (0.540, 2.404, 0.472),
        (0.720, 2.388, 0.462),
        (0.860, 2.338, 0.445),
        (0.972, 2.135, 0.360),
        (1.032, 1.785, 0.210),
    ]
    row_bot = [
        (0.000, 2.438, 0.398),
        (0.190, 2.434, 0.398),
        (0.240, 2.430, 0.398),
        (0.360, 2.422, 0.398),
        (0.540, 2.408, 0.398),
        (0.720, 2.392, 0.396),
        (0.865, 2.335, 0.382),
        (0.960, 2.130, 0.275),
        (1.028, 1.758, 0.148),
    ]

    loft_grid_into_bmesh(
        bm_rb,
        [row_top, row_shelf, row_alc_top, row_alc_bot, row_bot],
        row_creases={1: 0.62, 4: 0.72},
        pin_boundaries=True,
        skip_col0_centerline=True,
    )
    # Assign material slot 0 (body_striped) to central faces (x_center < 0.34m) and slot 1 (body_solid) outboard
    for f in bm_rb.faces:
        x_avg = sum(v.co.x for v in f.verts) / float(len(f.verts))
        f.material_index = 0 if x_avg < 0.34 else 1

    rb_obj = create_mesh_object("Fascia_Rear_Bumper_Unified", bm_rb, col, mats["body_striped"])
    rb_obj.data.materials.append(mats["body_solid"])
    add_mirror_x(rb_obj, use_clip=True)
    add_solidify(rb_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(rb_obj, levels=2, render_levels=2)

    # 2. Aggressive Multi-Strake Carbon Rear Diffuser (Protrudes to exact Y = +2.487m, Z = 0.102 .. 0.398m)
    bm_dif = bmesh.new()
    dif_x = [0.000, 0.220, 0.435, 0.610, 0.785, 0.905]
    dif_shroud = [
        [(x, 2.020 - 0.05 * (x / 0.905), 0.102) for x in dif_x],
        [(x, 2.260 - 0.06 * (x / 0.905), 0.155 if x < 0.44 else 0.285) for x in dif_x],
        [(x, 2.487 - 0.085 * ((x / 0.905) ** 1.7), 0.245 if x < 0.44 else 0.345) for x in dif_x],
        [(x, 2.442 - 0.075 * ((x / 0.905) ** 1.7), 0.398) for x in dif_x],
    ]
    loft_grid_into_bmesh(bm_dif, dif_shroud, row_creases={2: 0.78, 3: 0.75}, pin_boundaries=True, skip_col0_centerline=True)

    for sx, z_top, y_back in ((0.110, 0.275, 2.487), (0.320, 0.275, 2.482), (0.860, 0.365, 2.415)):
        strake_yz = [(2.050, 0.102), (y_back, 0.108), (y_back - 0.018, z_top), (2.120, z_top - 0.045)]
        extrude_profile_along_x(bm_dif, strake_yz, sx - 0.007, sx + 0.007, cap_ends=True)

    for zv in (0.280, 0.365, 0.450):
        vyz = [(2.040, zv), (2.175, zv + 0.012), (2.175, zv + 0.004), (2.040, zv - 0.008)]
        extrude_profile_along_x(bm_dif, vyz, 0.945, 1.002, cap_ends=True)

    dif_obj = create_mesh_object("Aero_Rear_Carbon_Diffuser", bm_dif, col, mats["carbon_fiber"])
    add_mirror_x(dif_obj, use_clip=True)
    add_solidify(dif_obj, thickness=0.003, offset=-1.0)
    add_bevel(dif_obj, width=0.0015, segments=2)

    # 3. Oversized 125mm (5.0-inch) Rolled Double-Wall Circular Quad Exhaust Tailpipes
    bm_ex = bmesh.new()
    bm_soot = bmesh.new()
    r_out = 0.0625
    r_in = 0.0545
    for ex_x, y_tip in ((0.535, 2.465), (0.675, 2.447)):
        y_base = 2.080
        zc = 0.235
        segs = 48
        prof = [
            (y_base, r_out - 0.004),
            (y_tip - 0.008, r_out),
            (y_tip, r_out - 0.002),
            (y_tip - 0.004, r_in),
            (y_base + 0.020, r_in),
        ]
        rings = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / float(segs)
            ca, sa = math.cos(ang), math.sin(ang)
            slash = 0.007 * sa
            rings.append([bm_ex.verts.new((ex_x + ca * r, yy + slash, zc + sa * r)) for (yy, r) in prof])
        for s in range(segs):
            sn = (s + 1) % segs
            r0, r1 = rings[s], rings[sn]
            for p in range(len(prof) - 1):
                bm_ex.faces.new((r0[p], r1[p], r1[p + 1], r0[p + 1]))

        soot_verts = [
            bm_soot.verts.new((ex_x + math.cos(2 * math.pi * s / 24) * r_in, y_base + 0.04, zc + math.sin(2 * math.pi * s / 24) * r_in))
            for s in range(24)
        ]
        bm_soot.faces.new(soot_verts)

    ex_obj = create_mesh_object("Exhaust_Quad_125mm_TitaniumTips", bm_ex, col, mats["exhaust_tip"])
    add_mirror_x(ex_obj, use_clip=False)
    soot_obj = create_mesh_object("Exhaust_Quad_InnerSootCore", bm_soot, col, mats["exhaust_inner"])
    add_mirror_x(soot_obj, use_clip=False)


def _build_ducktail_and_compound_gt_wing(col: bpy.types.Collection, spec: dict, mats: dict):
    """Build carbon ducktail lip + dual-pedestal fixed carbon compound GT wing calibrated to Z_peak = 1.385m."""
    bm_dt = bmesh.new()
    dx_cols = [0.000, 0.220, 0.440, 0.620, 0.768]
    dt_rows = []
    for dy, dz in ((-0.065, 0.001), (0.042, 0.045), (0.046, 0.036), (-0.015, -0.003)):
        row = []
        for x in dx_cols:
            ux = x / 0.768
            taper = 1.0 - 0.35 * (ux ** 2.2)
            y_base = 2.375 - 0.040 * (ux ** 1.6)
            z_base = 0.968 - 0.006 * (ux ** 2)
            row.append((x, y_base + dy * taper, z_base + dz * taper))
        dt_rows.append(row)
    loft_grid_into_bmesh(bm_dt, dt_rows, row_creases={1: 0.75, 2: 0.75}, pin_boundaries=True, skip_col0_centerline=True)
    dt_obj = create_mesh_object("Aero_Rear_Carbon_DucktailLip", bm_dt, col, mats["carbon_fiber"])
    add_mirror_x(dt_obj, use_clip=True)
    add_subsurf(dt_obj, levels=1, render_levels=2)

    # Dual-Pedestal Compound Carbon GT Wing (Z_peak calibrated to exact 1.385m!)
    bm_wing = bmesh.new()
    wx_cols = [0.000, 0.200, 0.410, 0.680, 0.936]
    foil_pts = [
        (0.00, 0.012),
        (0.18, 0.021),
        (0.52, 0.023),
        (0.85, 0.028),
        (1.00, 0.035),
        (0.82, 0.010),
        (0.42, -0.006),
        (0.12, -0.002),
        (0.00, 0.012),
    ]
    wgrid = []
    for uc, z_off in foil_pts:
        row = []
        for x in wx_cols:
            ux = x / 0.936
            chord = 0.278 - 0.026 * (ux ** 1.8)
            y_lead = 2.185 - 0.045 * (ux ** 1.5)
            gull_z = 1.298 + 0.020 * math.sin(min(1.0, ux * 1.35) * math.pi * 0.5) - 0.006 * (ux ** 3)
            aoa_z = uc * 0.028
            row.append((x, y_lead + uc * chord, gull_z + aoa_z + z_off))
        wgrid.append(row)
    loft_grid_into_bmesh(bm_wing, wgrid, row_creases={0: 0.45, 4: 0.80})

    # Secondary Trailing Flap + Stepped 35mm Gurney Wickerbill (exact Z_peak = 1.385m!)
    flap_pts = [
        (0.00, 0.000),
        (0.65, 0.016),
        (1.00, 0.042),
        (0.96, 0.036),
        (0.60, 0.009),
        (0.00, -0.005),
        (0.00, 0.000),
    ]
    fgrid = []
    for uc, z_off in flap_pts:
        row = []
        for x in wx_cols:
            ux = x / 0.936
            y_f0 = 2.415 - 0.055 * (ux ** 1.6)
            f_chord = 0.090 - 0.010 * (ux ** 1.5)
            z_f0 = 1.326 + 0.016 * math.sin(min(1.0, ux * 1.35) * math.pi * 0.5)
            row.append((x, y_f0 + uc * f_chord, z_f0 + z_off))
        fgrid.append(row)
    loft_grid_into_bmesh(bm_wing, fgrid, row_creases={2: 0.85, 3: 0.85})

    # Swept Carbon Pedestal Uprights (X = 0.410m, 14mm thick) + Trunk Baseplate
    ped_yz = [(2.020, 0.974), (2.265, 0.968), (2.385, 1.316), (2.170, 1.304)]
    extrude_profile_along_x(bm_wing, ped_yz, 0.403, 0.417, cap_ends=True)

    base_yz = [(1.985, 0.970), (2.290, 0.964), (2.285, 0.980), (1.995, 0.984)]
    extrude_profile_along_x(bm_wing, base_yz, 0.388, 0.432, cap_ends=True)

    # Shield-Shaped Carbon Endplates (390mm x 225mm, canted 4 deg outward, top peak = 1.385m)
    ep_profile = [
        (2.115, 1.335),
        (2.495, 1.385),
        (2.465, 1.182),
        (2.230, 1.152),
        (2.105, 1.248),
    ]
    r_in, r_out = [], []
    for yy, zz in ep_profile:
        cant = (zz - 1.260) * math.tan(math.radians(4.0))
        r_in.append(bm_wing.verts.new((0.932 + cant, yy, zz)))
        r_out.append(bm_wing.verts.new((0.940 + cant, yy, zz)))
    n_ep = len(ep_profile)
    for k in range(n_ep):
        kn = (k + 1) % n_ep
        bm_wing.faces.new((r_in[k], r_in[kn], r_out[kn], r_out[k]))
    bm_wing.faces.new(list(reversed(r_in)))
    bm_wing.faces.new(r_out)

    wing_obj = create_mesh_object("Aero_Rear_Compound_Carbon_GTWing", bm_wing, col, mats["carbon_fiber"])
    add_mirror_x(wing_obj, use_clip=True)
    add_bevel(wing_obj, width=0.0014, segments=2)
    add_weighted_normal(wing_obj)


def build_aero_and_fascias(root_col: bpy.types.Collection, spec: dict, mats: dict):
    """Build complete front & rear fascias, Cobra grille, intercooler, carbon aero kit, quad exhaust & GT wing."""
    acol = ensure_collection("Fascias_Aero_And_Exhaust", root_col)
    _build_front_fascia_and_grille(acol, spec, mats)
    _build_front_splitter_canards_and_side_skirts(acol, spec, mats)
    _build_rear_fascia_diffuser_and_quad_exhaust(acol, spec, mats)
    _build_ducktail_and_compound_gt_wing(acol, spec, mats)
    return acol
