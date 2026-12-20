"""S650 Angry-Scowl Tri-Bar LED Headlamps, V-Kinked 3D Sequential Tail Lamps, Thin-Wall Glasshouse & LHD Wipers (v2)."""

import math
import bpy
import bmesh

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


def _headlamp_y(x: float) -> float:
    """Recessed 15mm under overhanging S650 angry shark-nose brow across X in [0.525, 0.885]."""
    u = max(0.0, min(1.0, (x - 0.525) / (0.885 - 0.525)))
    return -2.332 + 0.256 * (u ** 1.45)


def _headlamp_z_bounds(x: float) -> tuple[float, float]:
    """Authentic 2024 S650 Mustang angry inward-scowl headlamp height (rises +26mm outward!)."""
    u = max(0.0, min(1.0, (x - 0.525) / (0.885 - 0.525)))
    z_bot = 0.638 + 0.015 * (u ** 1.2)
    z_top = 0.692 + 0.036 * (u ** 1.1)
    return z_bot, z_top


def _build_s650_tribar_headlamps(col: bpy.types.Collection, mats: dict):
    """Build S650 angry-scowl triple-projector + tri-bar DRL headlamps + outer amber side marker."""
    x_stations = [0.525, 0.615, 0.705, 0.795, 0.885]

    # 1. Recessed Dark Internal Headlamp Bucket
    bm_hsg = bmesh.new()
    hsg_grid = []
    for is_top, y_depth in ((True, 0.003), (True, 0.095), (False, 0.095), (False, 0.003)):
        row = []
        for x in x_stations:
            zb, zt = _headlamp_z_bounds(x)
            row.append((x, _headlamp_y(x) + y_depth, zt if is_top else zb))
        hsg_grid.append(row)
    loft_grid_into_bmesh(bm_hsg, hsg_grid, row_creases={1: 0.8, 2: 0.8})
    hsg_obj = create_mesh_object("Light_Headlamp_Housing", bm_hsg, col, mats["satin_black"])
    add_mirror_x(hsg_obj, use_clip=False)
    add_solidify(hsg_obj, thickness=0.0025, offset=-1.0)

    # 2. 3 Bevel-Cut Bi-LED Projector Optic Cubes + 3 Signature S650 Tri-Bar White DRL Blades
    bm_proj = bmesh.new()
    bm_drl = bmesh.new()

    for xc in (0.585, 0.682, 0.778):
        yc = _headlamp_y(xc) + 0.032
        zb, zt = _headlamp_z_bounds(xc)
        zc = (zb + zt) * 0.48

        hw, hh = 0.017, 0.013
        proj_yz = [(yc - 0.010, zc - hh), (yc - 0.012, zc + hh), (yc + 0.035, zc + hh), (yc + 0.035, zc - hh)]
        extrude_profile_along_x(bm_proj, proj_yz, xc - hw, xc + hw, cap_ends=True)

        bx = xc - 0.026
        by = _headlamp_y(bx) + 0.014
        bzb, bzt = _headlamp_z_bounds(bx)
        drl_yz = [
            (by - 0.003, bzb + 0.006),
            (by - 0.007, bzt - 0.005),
            (by + 0.012, bzt - 0.005),
            (by + 0.016, bzb + 0.006),
        ]
        extrude_profile_along_x(bm_drl, drl_yz, bx - 0.0045, bx + 0.0045, cap_ends=True)

    # Continuous slim S650 angry-brow LED DRL light bar across top of all 3 projectors
    brow_rows = []
    for dz, dy in ((-0.011, 0.009), (-0.004, 0.011), (-0.004, 0.024), (-0.011, 0.024)):
        row = []
        for x in [0.545, 0.640, 0.738, 0.835]:
            _, zt = _headlamp_z_bounds(x)
            row.append((x, _headlamp_y(x) + dy, zt + dz))
        brow_rows.append(row)
    loft_grid_into_bmesh(bm_drl, brow_rows)

    proj_obj = create_mesh_object("Light_Headlamp_BiLED_Projectors", bm_proj, col, mats["projector_optic"])
    add_mirror_x(proj_obj, use_clip=False)
    add_bevel(proj_obj, width=0.0020, segments=2)

    drl_obj = create_mesh_object("Light_Headlamp_TriBar_DRLs", bm_drl, col, mats["led_white"])
    add_mirror_x(drl_obj, use_clip=False)
    add_bevel(drl_obj, width=0.0010, segments=2)

    # 3. Road-Legal Outer Amber Side Marker (X = 0.850 .. 0.878m)
    bm_amb = bmesh.new()
    ya = _headlamp_y(0.864) + 0.015
    azb, azt = _headlamp_z_bounds(0.864)
    amb_yz = [(ya, azb + 0.005), (ya - 0.004, azt - 0.008), (ya + 0.024, azt - 0.009), (ya + 0.026, azb + 0.005)]
    extrude_profile_along_x(bm_amb, amb_yz, 0.850, 0.874, cap_ends=True)
    amb_obj = create_mesh_object("Light_Headlamp_AmberSideMarker", bm_amb, col, mats["led_amber"])
    add_mirror_x(amb_obj, use_clip=False)

    # 4. Flush Thin-Wall Outer Clear Polycarbonate Headlamp Lens Cover (pinned boundaries!)
    bm_lens = bmesh.new()
    lens_grid = []
    for z_frac in (1.0, 0.65, 0.30, 0.0):
        row = []
        for x in x_stations:
            zb, zt = _headlamp_z_bounds(x)
            z = zb + z_frac * (zt - zb)
            bulge = -0.004 * math.sin(z_frac * math.pi)
            row.append((x, _headlamp_y(x) + bulge, z))
        lens_grid.append(row)
    loft_grid_into_bmesh(bm_lens, lens_grid, pin_boundaries=True)
    lens_obj = create_mesh_object("Light_Headlamp_ClearLens", bm_lens, col, mats["headlight_lens"])
    add_mirror_x(lens_obj, use_clip=False)
    add_subsurf(lens_obj, levels=2, render_levels=2)


def _build_s650_vkink_taillamps(col: bpy.types.Collection, mats: dict):
    """Build iconic 2024 S650 concave V-kinked 3D sequential tri-bar LED tail lamps + CHMSL + reverse lamp."""
    bm_tail = bmesh.new()

    for bx in (0.495, 0.620, 0.745):
        ux = bx / 0.835
        y_top = 2.372 - 0.038 * (ux ** 1.6)
        y_val = 2.308 - 0.030 * (ux ** 1.6)
        y_bot = 2.382 - 0.038 * (ux ** 1.6)

        chevron_yz = [
            (y_top - 0.004, 0.946),
            (y_top + 0.024, 0.942),
            (y_val + 0.028, 0.836),
            (y_bot + 0.024, 0.754),
            (y_bot - 0.004, 0.750),
            (y_val - 0.004, 0.836),
        ]
        extrude_profile_along_x(bm_tail, chevron_yz, bx - 0.024, bx + 0.024, cap_ends=True)

    chmsl_yz = [(0.635, 1.272), (0.685, 1.262), (0.685, 1.274), (0.635, 1.282)]
    extrude_profile_along_x(bm_tail, chmsl_yz, 0.0, 0.175, cap_ends=True)

    tail_obj = create_mesh_object("Light_Taillamp_S650_TriBars", bm_tail, col, mats["led_tail_red"])
    add_mirror_x(tail_obj, use_clip=True)
    add_bevel(tail_obj, width=0.0022, segments=2)
    add_weighted_normal(tail_obj)

    bm_rev = bmesh.new()
    rev_yz = [(2.440, 0.148), (2.476, 0.148), (2.476, 0.182), (2.440, 0.182)]
    extrude_profile_along_x(bm_rev, rev_yz, 0.0, 0.058, cap_ends=True)
    rev_obj = create_mesh_object("Light_Rear_ReverseLamp", bm_rev, col, mats["led_white"])
    add_mirror_x(rev_obj, use_clip=True)
    add_bevel(rev_obj, width=0.0015, segments=2)

    bm_lp = bmesh.new()
    lp_yz = [(2.400, 0.505), (2.408, 0.505), (2.408, 0.612), (2.400, 0.612)]
    extrude_profile_along_x(bm_lp, lp_yz, 0.0, 0.152, cap_ends=True)
    lp_obj = create_mesh_object("Trim_Rear_LicensePlate_Frame", bm_lp, col, mats["gloss_black"])
    add_mirror_x(lp_obj, use_clip=True)
    add_bevel(lp_obj, width=0.0015, segments=2)


def _build_fastback_glasshouse_and_wipers(col: bpy.types.Collection, mats: dict):
    """
    Build single-sheet Thin-Wall physical Fresnel glasshouse (NO double-wall Solidify so Cycles
    renders crystal-clear tinted transparency into the S650 cockpit without milky diffuse bounce!),
    with pinned perimeter shutlines and true LHD (+X driver) aero wipers.
    """
    # 1. Front Acoustic Windshield
    bm_ws = bmesh.new()
    ws_stations = [
        (0.00, -0.905, -0.870, 0.893, 0.892, 0.745),
        (0.25, -0.730, -0.698, 1.008, 1.002, 0.702),
        (0.55, -0.520, -0.492, 1.142, 1.134, 0.650),
        (0.82, -0.335, -0.315, 1.252, 1.242, 0.602),
        (1.00, -0.215, -0.205, 1.312, 1.298, 0.566),
    ]
    wgrid = []
    for _, yc, ys, zc, zs, xs in ws_stations:
        row = []
        for xf in (0.0, 0.30, 0.62, 0.88, 1.0):
            x = xs * xf
            curve = xf ** 1.85
            row.append((x, yc + (ys - yc) * curve, zc + (zs - zc) * curve))
        wgrid.append(row)
    loft_grid_into_bmesh(bm_ws, wgrid, pin_boundaries=True, skip_col0_centerline=True)
    ws_obj = create_mesh_object("Glass_Front_Windshield", bm_ws, col, mats["windshield_glass"])
    add_mirror_x(ws_obj, use_clip=True)
    add_subsurf(ws_obj, levels=2, render_levels=2)

    # 2. Sweeping 16-deg Fastback Rear Backlight Glass
    bm_rw = bmesh.new()
    rw_stations = [
        (0.620, 0.635, 1.284, 1.266, 0.526),
        (0.900, 0.915, 1.218, 1.202, 0.530),
        (1.190, 1.202, 1.150, 1.134, 0.536),
        (1.475, 1.482, 1.082, 1.066, 0.542),
        (1.744, 1.732, 1.015, 0.998, 0.546),
    ]
    rwgrid = []
    for yc, ys, zc, zs, xs in rw_stations:
        row = []
        for xf in (0.0, 0.35, 0.70, 1.0):
            x = xs * xf
            curve = xf ** 1.8
            row.append((x, yc + (ys - yc) * curve, zc + (zs - zc) * curve))
        rwgrid.append(row)
    loft_grid_into_bmesh(bm_rw, rwgrid, pin_boundaries=True, skip_col0_centerline=True)
    rw_obj = create_mesh_object("Glass_Rear_Fastback_Backlight", bm_rw, col, mats["side_glass"])
    add_mirror_x(rw_obj, use_clip=True)
    add_subsurf(rw_obj, levels=2, render_levels=2)

    # 3. Frameless Coupe Side Door Windows + Fastback Quarter Windows (pinned boundaries!)
    bm_sw = bmesh.new()
    door_glass_grid = [
        [
            (0.840, -0.820, 0.902),
            (0.896, -0.580, 0.912),
            (0.904, -0.220, 0.924),
            (0.900, 0.120, 0.935),
            (0.894, 0.392, 0.943),
        ],
        [
            (0.758, -0.635, 1.048),
            (0.774, -0.440, 1.110),
            (0.772, -0.140, 1.128),
            (0.766, 0.145, 1.128),
            (0.760, 0.392, 1.120),
        ],
        [
            (0.706, -0.435, 1.178),
            (0.646, -0.215, 1.284),
            (0.638, 0.060, 1.310),
            (0.636, 0.240, 1.300),
            (0.636, 0.392, 1.280),
        ],
    ]
    loft_grid_into_bmesh(bm_sw, door_glass_grid, flip_winding=True, pin_boundaries=True)

    q_glass_grid = [
        [
            (0.892, 0.438, 0.945),
            (0.865, 0.700, 0.968),
            (0.824, 0.960, 0.992),
            (0.772, 1.185, 1.028),
        ],
        [
            (0.758, 0.438, 1.115),
            (0.746, 0.690, 1.112),
            (0.740, 0.935, 1.092),
            (0.756, 1.160, 1.045),
        ],
        [
            (0.636, 0.438, 1.278),
            (0.654, 0.680, 1.220),
            (0.698, 0.910, 1.158),
            (0.748, 1.140, 1.058),
        ],
    ]
    loft_grid_into_bmesh(bm_sw, q_glass_grid, flip_winding=True, pin_boundaries=True)

    sw_obj = create_mesh_object("Glass_Side_Doors_And_Quarters", bm_sw, col, mats["side_glass"])
    add_mirror_x(sw_obj, use_clip=False)
    add_subsurf(sw_obj, levels=1, render_levels=2)

    # 4. Gloss-Black Flush B-Pillar Trim, Door-Corner Mirror Triangle & Roof Shark-Fin GPS Antenna
    bm_trim = bmesh.new()
    bp_grid = [
        [(0.894, 0.390, 0.942), (0.892, 0.440, 0.945)],
        [(0.760, 0.390, 1.118), (0.758, 0.440, 1.115)],
        [(0.636, 0.390, 1.280), (0.636, 0.440, 1.278)],
    ]
    loft_grid_into_bmesh(bm_trim, bp_grid, flip_winding=True)

    # Front door window corner mirror-mount triangle (closes front corner of door glass at A-pillar!)
    tri_grid = [
        [(0.848, -0.880, 0.892), (0.840, -0.785, 0.902)],
        [(0.775, -0.665, 1.032), (0.760, -0.635, 1.045)],
    ]
    loft_grid_into_bmesh(bm_trim, tri_grid, flip_winding=True)

    fin_yz = [(0.475, 1.295), (0.605, 1.284), (0.585, 1.362), (0.545, 1.356)]
    extrude_profile_along_x(bm_trim, fin_yz, 0.000, 0.014, cap_ends=True)

    trim_obj = create_mesh_object("Trim_GlossBlack_BPillar_And_SharkFin", bm_trim, col, mats["gloss_black"])
    add_mirror_x(trim_obj, use_clip=True)
    add_solidify(trim_obj, thickness=0.003, offset=-1.0)
    add_bevel(trim_obj, width=0.0012, segments=2)

    # 5. Cowl Wiper Plenum, EPDM Window Belt Seals & True LHD (+X Driver) Aero Windshield Wipers
    bm_cowl = bmesh.new()
    cowl_grid = [
        [(0.0, -0.858, 0.892), (0.38, -0.858, 0.890), (0.765, -0.860, 0.886)],
        [(0.0, -0.910, 0.886), (0.38, -0.905, 0.884), (0.750, -0.870, 0.882)],
    ]
    loft_grid_into_bmesh(bm_cowl, cowl_grid)

    add_swept_tube(
        bm_cowl,
        [
            (0.848, -0.875, 0.894),
            (0.904, -0.350, 0.920),
            (0.896, 0.390, 0.943),
            (0.865, 0.720, 0.968),
            (0.772, 1.185, 1.026),
        ],
        (0.006, 0.005),
        sides=10,
        cap_ends=True,
    )
    cowl_obj = create_mesh_object("Trim_CowlPlenum_And_BeltSeals", bm_cowl, col, mats["rubber_seal"])
    add_mirror_x(cowl_obj, use_clip=True)

    # True LHD (+X is Left/Driver side when facing -Y forward!) Twin Aero Flat-Blade Windshield Wipers
    bm_wip = bmesh.new()
    add_swept_tube(
        bm_wip,
        [(-0.080, -0.875, 0.896), (-0.360, -0.852, 0.912), (-0.665, -0.835, 0.908)],
        (0.004, 0.008),
        sides=8,
        cap_ends=True,
    )
    add_swept_tube(
        bm_wip,
        [(0.580, -0.868, 0.896), (0.310, -0.845, 0.914), (-0.040, -0.838, 0.916)],
        (0.004, 0.008),
        sides=8,
        cap_ends=True,
    )
    create_mesh_object("Trim_LHD_Aero_WindshieldWipers", bm_wip, col, mats["satin_black"])


def build_lighting_and_glass(root_col: bpy.types.Collection, spec: dict, mats: dict):
    """Build S650 angry-scowl tri-bar headlamps, V-kinked 3D sequential tail lamps, thin-wall glasshouse & wipers."""
    lcol = ensure_collection("Lighting_Glass_And_Trim", root_col)
    _build_s650_tribar_headlamps(lcol, mats)
    _build_s650_vkink_taillamps(lcol, mats)
    _build_fastback_glasshouse_and_wipers(lcol, mats)
    return lcol
