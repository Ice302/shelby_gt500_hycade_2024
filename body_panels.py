"""Class-A S650 Mustang Body Panels, Cowl Ram-Air/Louvered Hood, and Seamless Hycade Widebody Fenders (v2 Precision Seams)."""

import math
import bpy
import bmesh
from mathutils import Vector

from .geom_utils import (
    ensure_collection,
    create_mesh_object,
    loft_grid_into_bmesh,
    add_mirror_x,
    add_solidify,
    add_subsurf,
    add_bevel,
    add_weighted_normal,
    extrude_profile_along_x,
)


def _hood_base_z(y: float) -> float:
    """Smooth longitudinal S650 hood crown Z(y) from nose brow (-2.292) to cowl (-0.858)."""
    u = max(0.0, min(1.0, (y - (-2.292)) / (-0.858 - (-2.292))))
    return 0.708 + 0.188 * (u ** 0.78)


def _hood_outer_x(y: float) -> float:
    """Hood-to-fender shutline X(y), running from mid-outer headlamp brow (0.718m) to cowl (0.778m)."""
    u = max(0.0, min(1.0, (y - (-2.292)) / (-0.858 - (-2.292))))
    return 0.718 + 0.060 * (u ** 0.85)


def _door_trailing_x_at_zfrac(zf: float) -> float:
    """Shared exact X(zf) profile at the B-pillar door-to-rear-quarter shutline (Y = +0.413m)."""
    if zf < 0.16:
        base = 0.952 - 0.014 * (zf / 0.16)
    elif zf < 0.84:
        tb = (zf - 0.16) / 0.68
        base = 0.938 + 0.022 * math.sin(tb * math.pi)
    else:
        ts = (zf - 0.84) / 0.16
        base = 0.942 - 0.036 * ts
    return base


def _build_gt500_cowl_hood(col: bpy.types.Collection, mats: dict):
    """
    Build Hycade GT500 raised power-dome hood with:
      - Forward-facing central trapezoidal ram-air scoop at Y = -2.080m (460mm x 62mm)
      - Flanking recessed heat-extractor troughs (Y = -1.850 .. -1.320m, X = 0.270 .. 0.485m)
      - 5 rearward-angled carbon horizontal aero louver slats per side + internal blackout duct
    """
    bm = bmesh.new()

    y_stations = [
        -2.292,
        -2.210,
        -2.105,  # just ahead of ram-air scoop lip
        -2.078,  # ram-air scoop step-up lip!
        -1.970,
        -1.855,  # front edge of flanking heat-extractor troughs
        -1.760,
        -1.590,
        -1.410,
        -1.315,  # rear edge of flanking heat-extractor troughs
        -1.120,
        -0.960,
        -0.858,  # cowl base ahead of windshield wiper plenum
    ]

    grid = []
    for y in y_stations:
        zb = _hood_base_z(y)
        xo = _hood_outer_x(y)

        if y < -2.090:
            dome_h = 0.008 * max(0.0, (y - (-2.292)) / 0.20)
        else:
            u_dome = max(0.0, min(1.0, (y - (-2.090)) / (-0.858 - (-2.090))))
            dome_h = 0.048 * (1.0 - 0.25 * (u_dome ** 2))

        dome_w = 0.232 + 0.095 * max(0.0, (y - (-2.105)) / 1.25)
        in_trough_y = (-1.840 <= y <= -1.330)
        trough_d = -0.028 if in_trough_y else 0.0

        x_c3 = dome_w + 0.032
        x_c4 = 0.405
        x_c5 = 0.505
        x_c6 = xo - 0.065

        row = [
            (0.000, y, zb + dome_h + 0.004),
            (dome_w * 0.58, y, zb + dome_h + 0.002),
            (dome_w, y, zb + dome_h * 0.92),
            (x_c3, y, zb + trough_d - 0.002),
            (x_c4, y, zb + trough_d - 0.005),
            (x_c5, y, zb - 0.005),
            (x_c6, y, zb - 0.012),          # crisp outer S650 hood spear
            (xo, y, zb - 0.020),            # hood-to-fender 3mm shutline edge
        ]
        grid.append(row)

    loft_grid_into_bmesh(
        bm,
        grid,
        row_creases={3: 0.78, 5: 0.55, 9: 0.55},
        col_creases={2: 0.68, 3: 0.55, 5: 0.55, 6: 0.45},
        pin_boundaries=True,
        skip_col0_centerline=True,
    )

    hood_obj = create_mesh_object("Body_Hood_GT500_Cowl", bm, col, mats["body_striped"])
    add_mirror_x(hood_obj, use_clip=True)
    add_solidify(hood_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(hood_obj, levels=2, render_levels=2)

    # Ram-Air Scoop Recessed Honeycomb Throat + Heat-Extractor Louver Slats & Blackout Trays
    bm_louvers = bmesh.new()
    zb_sc = _hood_base_z(-2.080)
    scoop_yz = [
        (-2.084, zb_sc - 0.004),
        (-2.084, zb_sc + 0.044),
        (-1.900, zb_sc + 0.042),
        (-1.900, zb_sc - 0.012),
    ]
    extrude_profile_along_x(bm_louvers, scoop_yz, 0.0, 0.228, cap_ends=True)

    tray_yz = [
        (-1.850, _hood_base_z(-1.850) - 0.036),
        (-1.850, _hood_base_z(-1.850) - 0.026),
        (-1.320, _hood_base_z(-1.320) - 0.026),
        (-1.320, _hood_base_z(-1.320) - 0.036),
    ]
    extrude_profile_along_x(bm_louvers, tray_yz, 0.262, 0.500, cap_ends=True)

    n_slats = 5
    for i in range(n_slats):
        yc = -1.805 + i * (0.440 / float(n_slats - 1))
        z_slat = _hood_base_z(yc) - 0.012
        slat_yz = [
            (yc - 0.028, z_slat - 0.014),
            (yc + 0.016, z_slat + 0.006),
            (yc + 0.024, z_slat + 0.003),
            (yc - 0.020, z_slat - 0.017),
        ]
        extrude_profile_along_x(bm_louvers, slat_yz, 0.268, 0.495, cap_ends=True)

    louver_obj = create_mesh_object("Body_Hood_RamAir_And_Louvers", bm_louvers, col, mats["carbon_fiber"])
    add_mirror_x(louver_obj, use_clip=True)
    add_bevel(louver_obj, width=0.0012, segments=2)


def _build_roof_and_pillars(col: bpy.types.Collection, mats: dict):
    """
    Build S650 lowered fastback roof (Z peak = 1.350m) split cleanly at the laser-brazed roof drip rails.
    """
    bm_roof = bmesh.new()
    roof_stations = [
        (-0.215, 1.312, 1.298, 0.562),
        (-0.080, 1.341, 1.325, 0.560),
        (0.080, 1.351, 1.334, 0.556),   # exact 1.350m evaluated lowered roof crown peak
        (0.260, 1.342, 1.324, 0.548),
        (0.450, 1.318, 1.300, 0.538),
        (0.622, 1.284, 1.266, 0.526),
    ]
    rgrid = []
    for y, zc, zr, xr in roof_stations:
        rgrid.append([
            (0.000, y, zc),
            (xr * 0.36, y, zc - 0.003),
            (xr * 0.72, y, zc - 0.010),
            (xr * 0.94, y, zr + 0.003),
            (xr, y, zr - 0.004),
        ])
    loft_grid_into_bmesh(bm_roof, rgrid, col_creases={3: 0.45}, pin_boundaries=True, skip_col0_centerline=True)
    roof_obj = create_mesh_object("Body_Roof_Center_Panel", bm_roof, col, mats["body_striped"])
    add_mirror_x(roof_obj, use_clip=True)
    add_solidify(roof_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(roof_obj, levels=2, render_levels=2)

    # 2. A-Pillar -> Roof Cantrail -> Fastback C-Pillar Sail Panel
    bm_rail = bmesh.new()
    rail_stations = [
        # (y, x_in, z_in, x_mid, z_mid, x_out, z_out)
        (-0.880, 0.742, 0.892, 0.785, 0.898, 0.848, 0.888),  # A-pillar base meeting hood/fender/door
        (-0.650, 0.685, 1.045, 0.726, 1.052, 0.775, 1.032),
        (-0.420, 0.625, 1.190, 0.668, 1.196, 0.710, 1.174),
        (-0.215, 0.565, 1.298, 0.610, 1.304, 0.646, 1.284),
        (0.080, 0.559, 1.334, 0.602, 1.336, 0.638, 1.312),
        (0.395, 0.544, 1.308, 0.592, 1.310, 0.636, 1.280),
        (0.720, 0.524, 1.244, 0.588, 1.246, 0.656, 1.215),
        (1.080, 0.530, 1.164, 0.615, 1.162, 0.735, 1.078),
        (1.420, 0.538, 1.084, 0.645, 1.078, 0.772, 1.005),   # seals tightly to rear quarter inner edge (X=0.775)!
        (1.744, 0.545, 1.015, 0.658, 1.010, 0.772, 0.980),   # meets rear decklid + quarter haunch seamlessly!
    ]
    cgrid = []
    for y, xi, zi, xm, zm, xo, zo in rail_stations:
        cgrid.append([
            (xi, y, zi - 0.004),
            (xi + (xm - xi) * 0.35, y, zi + (zm - zi) * 0.55),
            (xm, y, zm),
            (xo - (xo - xm) * 0.25, y, zo + (zm - zo) * 0.35),
            (xo, y, zo),
        ])
    loft_grid_into_bmesh(bm_rail, cgrid, col_creases={1: 0.45, 3: 0.45}, pin_boundaries=True)
    rail_obj = create_mesh_object("Body_APillar_Cantrail_CPillar", bm_rail, col, mats["body_solid"])
    add_mirror_x(rail_obj, use_clip=False)
    add_solidify(rail_obj, thickness=0.0030, offset=-1.0)
    add_subsurf(rail_obj, levels=2, render_levels=2)


def _build_front_widebody_fenders(col: bpy.types.Collection, spec: dict, mats: dict):
    """
    Build seamless coachbuilt Hycade front widebody fenders (+72.5mm/side -> X = +/-1.031m):
      - Exact perimeter trace: Wheel Arch -> Diagonal Front Bumper Seam -> Headlamp Outer Corner ->
        Headlamp Upper Brow -> Hood Shutline (-2.288..-0.862) -> A-Pillar/Door Upper Corner ->
        65mm Behind-Wheel Vertical Air-Extraction Undercut + 3 Carbon Fins!
    """
    bm = bmesh.new()
    ya = spec["front_axle_y"]       # -1.360
    za = spec["front_tire_radius"]  # 0.3485
    ra = spec["front_arch_radius"]  # 0.382
    xw = spec["widebody_front_hx"]  # 1.031

    # Explicit perimeter waypoints (y_outer, z_outer, x_outer) mapped cleanly across 19 arch stations!
    n_stations = 19
    outer_pts = [
        (-1.744, 0.125, 1.025),  # 0: bottom front arch meets splitter/bumper corner
        (-1.785, 0.295, 1.022),  # 1: lower diagonal bumper-to-fender shutline
        (-1.905, 0.485, 0.975),  # 2: mid diagonal bumper-to-fender shutline
        (-2.075, 0.653, 0.885),  # 3: outer corner of angry-scowl S650 headlamp!
        (-2.205, 0.715, 0.805),  # 4: overhanging brow above outer half of S650 headlamp!
        (-2.295, 0.690, 0.722),  # 5: meets hood front outer corner (+3mm shutline)!
        (-2.080, _hood_base_z(-2.080) - 0.020, _hood_outer_x(-2.080) + 0.003),  # 6
        (-1.860, _hood_base_z(-1.860) - 0.020, _hood_outer_x(-1.860) + 0.003),  # 7
        (-1.620, _hood_base_z(-1.620) - 0.020, _hood_outer_x(-1.620) + 0.003),  # 8
        (-1.360, _hood_base_z(-1.360) - 0.020, _hood_outer_x(-1.360) + 0.003),  # 9: top dead center over front axle
        (-1.120, _hood_base_z(-1.120) - 0.020, _hood_outer_x(-1.120) + 0.003),  # 10
        (-0.960, _hood_base_z(-0.960) - 0.020, _hood_outer_x(-0.960) + 0.003),  # 11
        (-0.865, 0.882, 0.784),  # 12: A-pillar base corner
        (-0.916, 0.900, 0.906),  # 13: upper door leading shutline corner!
        (-0.917, 0.740, 0.935),  # 14: upper door seam transition into extractor undercut
        (-0.917, 0.560, 0.932),  # 15: deep 65mm behind-wheel extraction undercut!
        (-0.917, 0.390, 0.932),  # 16: mid extraction undercut
        (-0.917, 0.240, 0.935),  # 17: lower extraction undercut
        (-0.955, 0.114, 0.955),  # 18: meets carbon side skirt leading edge cleanly!
    ]

    grid = []
    for i in range(n_stations):
        u = i / float(n_stations - 1)
        theta = (0.02 + 0.96 * u) * math.pi
        ct, st = math.cos(theta), math.sin(theta)

        y_arch = ya - ct * ra
        z_arch = max(0.114, za + st * ra)

        # Widebody outer lip peaks at exact X = 1.031m over arch, tapering slightly only at very bottom tips
        flare_x = xw - 0.005 * ((u - 0.5) ** 4) * 8.0
        y_outer, z_outer, x_outer = outer_pts[i]

        y_bevel = ya - ct * (ra + 0.022)
        z_bevel = max(0.114, za + st * (ra + 0.022))

        y_mid = y_bevel + (y_outer - y_bevel) * 0.46
        z_mid = z_bevel + (z_outer - z_bevel) * 0.50
        if i >= 14:
            # Keep blister wide right up to the undercut extraction lip!
            x_mid = flare_x - 0.008
            y_mid = max(y_bevel + 0.035, -0.952)
        else:
            x_mid = flare_x - (flare_x - x_outer) * 0.30

        y_shoulder = y_bevel + (y_outer - y_bevel) * 0.80
        z_shoulder = z_bevel + (z_outer - z_bevel) * 0.84
        x_shoulder = x_outer + (x_mid - x_outer) * 0.38

        grid.append([
            (flare_x - 0.048, y_arch, z_arch),
            (flare_x, y_arch, z_arch),
            (flare_x, y_bevel, z_bevel),
            (x_mid, y_mid, z_mid),
            (x_shoulder, y_shoulder, z_shoulder),
            (x_outer, y_outer, z_outer),
        ])

    loft_grid_into_bmesh(
        bm,
        grid,
        col_creases={1: 0.72, 2: 0.58, 4: 0.40},
        flip_winding=True,
        pin_boundaries=True,
    )
    fender_obj = create_mesh_object("Body_Front_Widebody_Fenders", bm, col, mats["body_solid"])
    add_mirror_x(fender_obj, use_clip=False)
    add_solidify(fender_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(fender_obj, levels=2, render_levels=2)

    # Behind-Front-Wheel Horizontal Aero Extractor Fins
    bm_fins = bmesh.new()
    for zf in (0.265, 0.375, 0.485):
        fin_yz = [
            (-1.015, zf - 0.005),
            (-0.910, zf + 0.008),
            (-0.910, zf + 0.002),
            (-1.015, zf - 0.011),
        ]
        extrude_profile_along_x(bm_fins, fin_yz, 0.928, 1.016, cap_ends=True)
    fins_obj = create_mesh_object("Body_FrontFender_ExtractorFins", bm_fins, col, mats["carbon_fiber"])
    add_mirror_x(fins_obj, use_clip=False)
    add_bevel(fins_obj, width=0.0010, segments=2)


def _build_doors_and_aero_mirrors(col: bpy.types.Collection, spec: dict, mats: dict):
    """
    Build S650 coupe doors (Y = -0.914 .. +0.412m) with pinned 3mm shutlines + sharp angular S650 aero mirrors.
    """
    bm = bmesh.new()
    y_cols = [-0.914, -0.780, -0.580, -0.320, -0.040, 0.220, 0.412]
    z_fracs = [0.0, 0.16, 0.36, 0.60, 0.84, 0.94, 1.0]
    grid = []

    for zf in z_fracs:
        row = []
        for y in y_cols:
            u_y = (y - (-0.914)) / (0.412 - (-0.914))
            z_top = 0.900 + 0.044 * u_y
            z_bot = 0.118  # sits cleanly right above carbon side skirt top (Z = 0.112m)!
            z = z_bot + zf * (z_top - z_bot)

            x_trail = _door_trailing_x_at_zfrac(zf)
            # Slight cabin waist tuck mid-door, matching trailing seam at u_y = 1.0
            x_base = x_trail - 0.014 * (1.0 - (u_y ** 2)) * (0.4 + 0.6 * math.sin(zf * math.pi))

            # Leading behind-wheel air-extraction wash channel matching fender undercut (X ~ 0.932m)
            if y < -0.520 and 0.10 <= zf <= 0.72:
                wash = ((y - (-0.520)) / (-0.914 - (-0.520))) ** 1.35
                vert_mask = math.sin(((zf - 0.10) / 0.62) * math.pi)
                x_base -= 0.022 * wash * vert_mask

            row.append((x_base, y, z))
        grid.append(row)

    loft_grid_into_bmesh(
        bm,
        grid,
        row_creases={1: 0.50, 4: 0.62},
        pin_boundaries=True,
    )
    door_obj = create_mesh_object("Body_Coupe_Doors", bm, col, mats["body_solid"])
    add_mirror_x(door_obj, use_clip=False)
    add_solidify(door_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(door_obj, levels=2, render_levels=2)

    # Flush Sculpted Door Handles (Y = +0.155 .. +0.335m, Z = 0.790m)
    bm_dh = bmesh.new()
    dh_yz = [(0.155, 0.776), (0.335, 0.784), (0.330, 0.808), (0.160, 0.800)]
    extrude_profile_along_x(bm_dh, dh_yz, 0.938, 0.955, cap_ends=True)
    dh_obj = create_mesh_object("Body_Door_Handles", bm_dh, col, mats["body_solid"])
    add_mirror_x(dh_obj, use_clip=False)
    add_bevel(dh_obj, width=0.0020, segments=2)

    # Crisp Angular S650 Door-Mounted Aero Side Mirrors (exact X_tip = 1.045m -> 2,090.0mm mirror width!)
    bm_mir = bmesh.new()
    # Closed manifold swept aerodynamic stalk from door upper shoulder (X=0.908) out to mirror pod (X=0.962)
    stalk_sections = [
        (0.905, -0.745, -0.640, 0.902, 0.922),
        (0.935, -0.722, -0.635, 0.930, 0.952),
        (0.962, -0.700, -0.625, 0.952, 0.974),
    ]
    s_rings = []
    for sx, yf, yr, zb, zt in stalk_sections:
        pts = [(sx, yf, zb), (sx, yf - 0.006, zt), (sx, yr, zt), (sx, yr + 0.005, zb)]
        s_rings.append([bm_mir.verts.new(p) for p in pts])
    for s in range(len(s_rings) - 1):
        r0, r1 = s_rings[s], s_rings[s + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_mir.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm_mir.faces.new(list(reversed(s_rings[0])))
    bm_mir.faces.new(s_rings[-1])

    # Faceted angular S650 aerodynamic mirror housing pod (X = 0.955 .. 1.0450m)
    pod_sections = [
        (0.955, -0.688, -0.598, 0.950, 1.012),
        (0.985, -0.720, -0.594, 0.944, 1.024),
        (1.025, -0.712, -0.594, 0.948, 1.020),
        (1.045, -0.684, -0.596, 0.958, 1.008),  # exact 1.0450m outer tip!
    ]
    ring_verts = []
    for px, yf, yr, zb, zt in pod_sections:
        zm = (zb + zt) * 0.52
        pts = [
            (px, yf + 0.014, zb),
            (px, yf, zm),
            (px, yf + 0.018, zt),
            (px, yr - 0.004, zt - 0.003),
            (px, yr, zm),
            (px, yr - 0.004, zb + 0.003),
        ]
        ring_verts.append([bm_mir.verts.new(p) for p in pts])
    for s in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[s], ring_verts[s + 1]
        for k in range(6):
            kn = (k + 1) % 6
            bm_mir.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bm_mir.faces.new(list(reversed(ring_verts[0])))
    bm_mir.faces.new(ring_verts[-1])

    mir_obj = create_mesh_object("Body_SideMirror_Shells", bm_mir, col, mats["carbon_fiber"])
    add_mirror_x(mir_obj, use_clip=False)
    add_bevel(mir_obj, width=0.0022, segments=2)
    add_weighted_normal(mir_obj)

    # Rear-facing Reflective Mirror Glass Pane inside pod
    bm_mg = bmesh.new()
    mg_pts = [
        bm_mg.verts.new((0.960, -0.593, 0.952)),
        bm_mg.verts.new((1.038, -0.595, 0.960)),
        bm_mg.verts.new((1.036, -0.595, 1.004)),
        bm_mg.verts.new((0.960, -0.593, 1.014)),
    ]
    bm_mg.faces.new(mg_pts)
    mg_obj = create_mesh_object("Body_SideMirror_Glass", bm_mg, col, mats["mirror_glass"])
    add_mirror_x(mg_obj, use_clip=False)


def _build_rear_widebody_quarters(col: bpy.types.Collection, spec: dict, mats: dict):
    """
    Build Hycade seamless rear widebody quarter panels (+85.5mm/side -> X = +/-1.0440m = 2,088.0mm width):
      - Tangent-continuous G1/G2 transition from door trailing shutline (Y = +0.415m) swelling smoothly
        into the 2,088mm rear widebody haunch over the rear axle (Y = +1.360m)
      - Zero gap around C-pillar sail panel, rear decklid, S650 concave tail panel, and rear bumper!
    """
    bm = bmesh.new()
    ya = spec["rear_axle_y"]        # +1.360
    za = spec["rear_tire_radius"]   # 0.3545
    ra = spec["rear_arch_radius"]   # 0.392
    xw = spec["widebody_rear_hx"]   # 1.044

    # 21 explicit perimeter stations tracing:
    # Door Seam (Y=+0.415, Z=0.118->0.944) -> Quarter Window Sill -> C-Pillar Seam -> Decklid Seam ->
    # Concave Tail Panel Outer Edge (X=0.836, Z=0.962->0.742) -> Rear Bumper Horizontal Seam -> Rear Arch!
    outer_pts = [
        (0.415, 0.118, _door_trailing_x_at_zfrac(0.00) + 0.001),  # 0: bottom door seam on side skirt
        (0.415, 0.280, _door_trailing_x_at_zfrac(0.20) + 0.001),  # 1
        (0.415, 0.480, _door_trailing_x_at_zfrac(0.45) + 0.001),  # 2
        (0.415, 0.700, _door_trailing_x_at_zfrac(0.72) + 0.001),  # 3
        (0.415, 0.944, _door_trailing_x_at_zfrac(1.00) + 0.001),  # 4: upper beltline corner at B-pillar!
        (0.680, 0.966, 0.865),  # 5: mid quarter-window sill
        (0.950, 0.992, 0.822),  # 6: rear quarter-window sill
        (1.185, 1.028, 0.774),  # 7: quarter-window spear tip meeting C-pillar!
        (1.460, 1.002, 0.774),  # 8: hugs C-pillar sail panel outer edge!
        (1.742, 0.980, 0.774),  # 9: C-pillar meets rear decklid front corner!
        (1.960, 0.974, 0.773),  # 10: mid rear decklid shutline
        (2.160, 0.968, 0.773),  # 11: aft rear decklid shutline
        (2.335, 0.962, 0.835),  # 12: upper outer corner of S650 concave tail panel!
        (2.308, 0.836, 0.836),  # 13: V-kink valley outer edge of S650 concave tail panel!
        (2.344, 0.742, 0.840),  # 14: lower corner of tail panel meeting rear bumper shelf!
        (2.260, 0.735, 0.915),  # 15: horizontal rear-bumper-to-quarter shutline
        (2.120, 0.655, 0.978),  # 16: wrapping forward toward rear wheel arch
        (1.960, 0.545, 1.022),  # 17
        (1.835, 0.410, 1.036),  # 18
        (1.765, 0.275, 1.034),  # 19
        (1.754, 0.145, 1.028),  # 20: rear wheel arch trailing bottom lip!
    ]
    n_stations = len(outer_pts)

    grid = []
    for i in range(n_stations):
        u = i / float(n_stations - 1)
        theta = (0.02 + 0.96 * u) * math.pi
        ct, st = math.cos(theta), math.sin(theta)

        y_arch = ya - ct * ra
        z_arch = max(0.118, za + st * ra)

        # Widebody arch lip peaks at exact X = 1.0440m over rear axle!
        flare_x = xw - 0.006 * ((u - 0.50) ** 4) * 8.0
        y_outer, z_outer, x_outer = outer_pts[i]

        y_bevel = ya - ct * (ra + 0.024)
        z_bevel = max(0.118, za + st * (ra + 0.024))

        y_mid = y_bevel + (y_outer - y_bevel) * 0.48
        z_mid = z_bevel + (z_outer - z_bevel) * 0.50

        # Smooth coachbuilt S-curve swell from Y = +0.415m (flush with door!) out to X = 1.044m over rear wheel!
        swell_mid = max(0.0, min(1.0, (y_mid - 0.415) / (0.980 - 0.415)))
        swell_mid = swell_mid * swell_mid * (3.0 - 2.0 * swell_mid)
        # Sculpted NACA cooling scoop depression ahead of rear wheel (i in 1..4)
        scoop_inward = 0.045 * math.sin(((i - 0.5) / 4.5) * math.pi) if (1 <= i <= 4) else 0.0
        x_mid_target = flare_x - 0.008 - scoop_inward
        x_mid = x_outer + (x_mid_target - x_outer) * (0.32 + 0.68 * swell_mid)

        # Iconic S650 horizontal 'hip' haunch shoulder crease (smooth C2 blend across corners!)
        y_hip = y_bevel + (y_outer - y_bevel) * 0.76
        swell_hip = max(0.0, min(1.0, (y_hip - 0.415) / (1.020 - 0.415)))
        swell_hip = swell_hip * swell_hip * (3.0 - 2.0 * swell_hip)
        z_hip_blend = z_bevel + (z_outer - z_bevel) * 0.76
        if 4 <= i <= 14:
            w_sh = math.sin(((i - 4) / 10.0) * math.pi)
            z_hip = z_hip_blend + 0.024 * w_sh
        else:
            z_hip = z_hip_blend
        x_hip = x_outer + (flare_x - x_outer) * (0.24 + 0.48 * swell_hip)

        grid.append([
            (flare_x - 0.052, y_arch, z_arch),
            (flare_x, y_arch, z_arch),
            (flare_x, y_bevel, z_bevel),
            (x_mid, y_mid, z_mid),
            (x_hip, y_hip, z_hip),
            (x_outer, y_outer, z_outer),
        ])

    loft_grid_into_bmesh(
        bm,
        grid,
        col_creases={1: 0.72, 2: 0.55, 4: 0.28},
        flip_winding=True,
        pin_boundaries=True,
    )
    q_obj = create_mesh_object("Body_Rear_Widebody_Quarters", bm, col, mats["body_solid"])
    add_mirror_x(q_obj, use_clip=False)
    add_solidify(q_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(q_obj, levels=2, render_levels=2)

    # Carbon NACA Brake-Cooling Scoop Shroud & Dark Mesh Insert Ahead of Rear Wheel (Y = +0.78 .. +0.95m)
    bm_sc = bmesh.new()
    sc_grid = [
        [(0.962, 0.785, 0.245), (0.962, 0.785, 0.545)],
        [(1.018, 0.895, 0.245), (1.018, 0.895, 0.545)],
        [(0.950, 0.950, 0.255), (0.950, 0.950, 0.535)],
    ]
    loft_grid_into_bmesh(bm_sc, sc_grid, col_creases={0: 0.7, 1: 0.7})
    sc_obj = create_mesh_object("Body_RearFender_NACAScoop_Insert", bm_sc, col, mats["carbon_fiber"])
    add_mirror_x(sc_obj, use_clip=False)
    add_solidify(sc_obj, thickness=0.003, offset=-1.0)


def _build_decklid_and_concave_tail(col: bpy.types.Collection, spec: dict, mats: dict):
    """Build S650 V-plan rear decklid (body_striped) + V-kinked gloss-black concave tail panel + Shelby medallion."""
    bm_deck = bmesh.new()
    x_cols = [0.000, 0.190, 0.390, 0.580, 0.770]
    y_fracs = [0.0, 0.28, 0.58, 0.85, 1.0]
    dgrid = []
    for yf in y_fracs:
        row = []
        for x in x_cols:
            ux = x / 0.770
            y_start = 1.742 - 0.010 * (ux ** 2)
            y_end = 2.375 - 0.040 * (ux ** 1.6)
            y = y_start + yf * (y_end - y_start)
            z_start = 1.015 - 0.032 * (ux ** 2)
            z_end = 0.968 - 0.006 * (ux ** 2)
            z = z_start + yf * (z_end - z_start) + 0.006 * math.sin(yf * math.pi)
            row.append((x, y, z))
        dgrid.append(row)

    loft_grid_into_bmesh(bm_deck, dgrid, row_creases={4: 0.72}, pin_boundaries=True, skip_col0_centerline=True)
    deck_obj = create_mesh_object("Body_Rear_Decklid", bm_deck, col, mats["body_striped"])
    add_mirror_x(deck_obj, use_clip=True)
    add_solidify(deck_obj, thickness=0.0028, offset=-1.0)
    add_subsurf(deck_obj, levels=2, render_levels=2)

    # 2. Signature S650 Inward-Stepped V-Kinked Concave Gloss-Black Tail Panel
    bm_tail = bmesh.new()
    tx_cols = [0.000, 0.220, 0.450, 0.660, 0.835]
    tail_profiles = [
        (0.962, 2.372, -0.038),
        (0.898, 2.338, -0.034),
        (0.835, 2.308, -0.030),
        (0.785, 2.345, -0.033),
        (0.742, 2.382, -0.038),
    ]
    tgrid = []
    for z, yc, yd in tail_profiles:
        row = []
        for x in tx_cols:
            ux = x / 0.835
            row.append((x, yc + yd * (ux ** 1.6), z))
        tgrid.append(row)

    loft_grid_into_bmesh(
        bm_tail,
        tgrid,
        row_creases={0: 0.75, 2: 0.85, 4: 0.75},
        pin_boundaries=True,
        skip_col0_centerline=True,
    )
    tail_obj = create_mesh_object("Body_S650_Concave_TailPanel", bm_tail, col, mats["gloss_black"])
    add_mirror_x(tail_obj, use_clip=True)
    add_solidify(tail_obj, thickness=0.0030, offset=-1.0)
    add_subsurf(tail_obj, levels=2, render_levels=2)

    # 3. Centered Rear Shelby GT500 Medallion
    bm_med = bmesh.new()
    bmesh.ops.create_cone(
        bm_med,
        cap_ends=True,
        cap_tris=False,
        segments=32,
        radius1=0.046,
        radius2=0.042,
        depth=0.014,
    )
    for v in bm_med.verts:
        y_new = 2.314 + v.co.z
        z_new = 0.838 + v.co.y
        v.co.y = y_new
        v.co.z = z_new
    med_obj = create_mesh_object("Body_Rear_Shelby_Medallion", bm_med, col, mats["cobra_chrome"])
    add_bevel(med_obj, width=0.0015, segments=2)


def _build_chassis_blackout_and_undertray(col: bpy.types.Collection, spec: dict, mats: dict):
    """Build complete enclosed wheelhouse inner liners, engine/cabin blackout core & flat-floor aero undertray."""
    bm = bmesh.new()
    tub_stations = [
        (-2.280, 0.560, 0.092, 0.720, 0.680),
        (-1.820, 0.560, 0.094, 0.580, 0.700),
        (-1.360, 0.580, 0.095, 0.590, 0.750),
        (-0.880, 0.890, 0.095, 0.850, 0.870),
        (0.000, 0.920, 0.095, 0.880, 0.520),
        (0.840, 0.920, 0.095, 0.860, 0.560),
        (1.360, 0.580, 0.098, 0.590, 0.780),
        (1.880, 0.600, 0.105, 0.780, 0.790),
        (2.300, 0.650, 0.135, 0.810, 0.750),
    ]
    ugrid = []
    for y, xf, zf, xu, zu in tub_stations:
        ugrid.append([
            (0.000, y, zf),
            (xf, y, zf),
            (xu, y, (zf + zu) * 0.5),
            (xu, y, zu),
        ])
    loft_grid_into_bmesh(bm, ugrid, col_creases={1: 0.8, 3: 0.8}, flip_winding=True)

    for ya, za, ra, x_in, x_out in (
        (spec["front_axle_y"], spec["front_tire_radius"], spec["front_arch_radius"] + 0.005, 0.580, 1.012),
        (spec["rear_axle_y"], spec["rear_tire_radius"], spec["rear_arch_radius"] + 0.005, 0.580, 1.024),
    ):
        arch_rows = []
        for s in range(17):
            th = (0.02 + 0.96 * (s / 16.0)) * math.pi
            yy = ya - math.cos(th) * ra
            zz = max(0.110, za + math.sin(th) * ra)
            arch_rows.append([(x_in, yy, zz), (x_out, yy, zz)])
        loft_grid_into_bmesh(bm, arch_rows, flip_winding=False)

    tub_obj = create_mesh_object("Chassis_Undertray_And_WheelLiners", bm, col, mats["satin_black"])
    add_mirror_x(tub_obj, use_clip=True)
    add_solidify(tub_obj, thickness=0.004, offset=1.0)


def build_body_panels(root_col: bpy.types.Collection, spec: dict, mats: dict):
    """Build all separated Class-A exterior body panels, widebody fenders, doors, roof & undertray."""
    bcol = ensure_collection("Body_Panels_Widebody", root_col)
    _build_gt500_cowl_hood(bcol, mats)
    _build_roof_and_pillars(bcol, mats)
    _build_front_widebody_fenders(bcol, spec, mats)
    _build_doors_and_aero_mirrors(bcol, spec, mats)
    _build_rear_widebody_quarters(bcol, spec, mats)
    _build_decklid_and_concave_tail(bcol, spec, mats)
    _build_chassis_blackout_and_undertray(bcol, spec, mats)
    return bcol
