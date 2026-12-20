"""Detailed True-LHD (+X Driver when facing -Y Forward) 2024 S650 Shelby Digital Cockpit & Recaro Seats (v2)."""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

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
)


def _build_cabin_tub_doorcards_and_headliner(col: bpy.types.Collection, mats: dict):
    """Build carpeted cabin tub, parcel shelf, Alcantara headliner, electrochromic mirror & B&O door cards."""
    bm_tub = bmesh.new()
    floor_grid = [
        [(0.0, -0.880, 0.550), (0.42, -0.880, 0.550), (0.81, -0.860, 0.550)],
        [(0.0, -0.720, 0.220), (0.42, -0.720, 0.190), (0.82, -0.720, 0.195)],
        [(0.0, 0.150, 0.230), (0.42, 0.150, 0.188), (0.82, 0.150, 0.192)],
        [(0.0, 0.720, 0.250), (0.42, 0.720, 0.215), (0.78, 0.720, 0.225)],
        [(0.0, 1.180, 0.440), (0.42, 1.180, 0.420), (0.72, 1.180, 0.440)],
        [(0.0, 1.720, 0.960), (0.38, 1.720, 0.955), (0.55, 1.710, 0.950)],
    ]
    loft_grid_into_bmesh(bm_tub, floor_grid, flip_winding=True)

    hl_grid = [
        [(0.0, -0.220, 1.292), (0.32, -0.215, 1.286), (0.55, -0.205, 1.275)],
        [(0.0, 0.100, 1.326), (0.32, 0.100, 1.318), (0.55, 0.100, 1.300)],
        [(0.0, 0.580, 1.270), (0.32, 0.580, 1.262), (0.52, 0.580, 1.248)],
    ]
    loft_grid_into_bmesh(bm_tub, hl_grid, flip_winding=False)

    tub_obj = create_mesh_object("Cockpit_CabinFloor_And_Headliner", bm_tub, col, mats["interior_alcantara"])
    add_mirror_x(tub_obj, use_clip=True)
    add_solidify(tub_obj, thickness=0.004, offset=-1.0)

    # Sculpted Coupe Door Interior Panels + Floating Armrest Pulls + 165mm B&O Woofer Grilles
    bm_dc = bmesh.new()
    dc_grid = [
        [(0.840, -0.840, 0.892), (0.875, -0.350, 0.908), (0.872, 0.390, 0.932)],
        [(0.798, -0.820, 0.750), (0.816, -0.350, 0.760), (0.822, 0.390, 0.775)],
        [(0.762, -0.780, 0.610), (0.765, -0.250, 0.612), (0.788, 0.360, 0.620)],
        [(0.812, -0.780, 0.540), (0.818, -0.250, 0.545), (0.825, 0.380, 0.555)],
        [(0.828, -0.800, 0.215), (0.838, -0.300, 0.215), (0.838, 0.390, 0.215)],
    ]
    loft_grid_into_bmesh(bm_dc, dc_grid, row_creases={2: 0.72, 3: 0.65}, flip_winding=False)
    dc_obj = create_mesh_object("Cockpit_DoorCards", bm_dc, col, mats["interior_leather"])
    add_mirror_x(dc_obj, use_clip=False)
    add_subsurf(dc_obj, levels=1, render_levels=2)

    bm_hw = bmesh.new()
    bmesh.ops.create_cone(
        bm_hw,
        cap_ends=True,
        cap_tris=False,
        segments=28,
        radius1=0.0825,
        radius2=0.080,
        depth=0.012,
        matrix=Matrix.Translation((0.810, -0.590, 0.385)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    latch_yz = [(-0.420, 0.742), (-0.340, 0.742), (-0.345, 0.768), (-0.415, 0.764)]
    extrude_profile_along_x(bm_hw, latch_yz, 0.784, 0.810, cap_ends=True)
    hw_obj = create_mesh_object("Cockpit_Door_BO_Grilles_And_Latches", bm_hw, col, mats["interior_magnesium"])
    add_mirror_x(hw_obj, use_clip=False)

    # Frameless Electrochromic Interior Rearview Mirror
    bm_rvm = bmesh.new()
    rvm_yz = [(-0.345, 1.202), (-0.325, 1.202), (-0.322, 1.258), (-0.342, 1.258)]
    extrude_profile_along_x(bm_rvm, rvm_yz, -0.118, 0.118, cap_ends=True)
    stalk_yz = [(-0.395, 1.265), (-0.335, 1.235), (-0.335, 1.248), (-0.385, 1.278)]
    extrude_profile_along_x(bm_rvm, stalk_yz, -0.014, 0.014, cap_ends=True)
    rvm_obj = create_mesh_object("Cockpit_Interior_RearviewMirror", bm_rvm, col, mats["gloss_black"])
    add_bevel(rvm_obj, width=0.002, segments=2)


def _build_s650_dashboard_and_curved_oled_monolith(col: bpy.types.Collection, mats: dict):
    """
    Build True-LHD 2024 S650 fighter-jet dashboard:
      Note: Facing forward (-Y) with +Z up, Left-Hand-Drive (Driver) is +X (+0.375m) and Passenger is -X (-0.375m)!
      - Continuous curved magnesium-framed glass display monolith (735mm x 168mm):
        +0.560m (driver cluster left edge) across center to -0.175m (center 13.2" SYNC 4 angled 9.5 deg toward +X driver!)
    """
    bm_dash = bmesh.new()
    x_cols = [-0.815, -0.520, -0.150, 0.150, 0.375, 0.560, 0.815]
    dash_rows = [
        [(x, -0.865 + 0.025 * ((abs(x) / 0.815) ** 2), 0.884) for x in x_cols],
        [(x, -0.660 + 0.020 * ((abs(x) / 0.815) ** 2), 0.872) for x in x_cols],
        [(x, -0.535 + 0.015 * ((abs(x) / 0.815) ** 2), 0.842) for x in x_cols],
        [(x, -0.525 + 0.015 * ((abs(x) / 0.815) ** 2), 0.760) for x in x_cols],
        [(x, -0.630, 0.625) for x in x_cols],
    ]
    loft_grid_into_bmesh(bm_dash, dash_rows, row_creases={2: 0.72, 3: 0.68}, flip_winding=True, pin_boundaries=True)
    dash_obj = create_mesh_object("Cockpit_S650_Dashboard", bm_dash, col, mats["interior_leather"])
    add_subsurf(dash_obj, levels=1, render_levels=2)

    # Carbon-Weave Passenger (-X) Dash Trim Spear (X = -0.765 .. -0.200m, Z = 0.775 .. 0.830m)
    bm_sp = bmesh.new()
    sp_yz = [(-0.540, 0.775), (-0.518, 0.775), (-0.520, 0.830), (-0.542, 0.830)]
    extrude_profile_along_x(bm_sp, sp_yz, -0.765, -0.200, cap_ends=True)
    sp_obj = create_mesh_object("Cockpit_Dash_Passenger_CarbonSpear", bm_sp, col, mats["carbon_fiber"])
    add_bevel(sp_obj, width=0.002, segments=2)

    # 4 Rectangular S650 AC Vents + Switchgear Bar & Knurled 34mm Volume Knob + Ignition Button
    bm_vents = bmesh.new()
    for vx0, vx1 in ((-0.690, -0.580), (-0.140, -0.014), (0.014, 0.140), (0.580, 0.690)):
        vyz = [(-0.538, 0.768), (-0.510, 0.768), (-0.510, 0.810), (-0.538, 0.810)]
        extrude_profile_along_x(bm_vents, vyz, vx0, vx1, cap_ends=True)

    sw_yz = [(-0.535, 0.708), (-0.505, 0.712), (-0.508, 0.742), (-0.538, 0.742)]
    extrude_profile_along_x(bm_vents, sw_yz, -0.145, 0.145, cap_ends=True)
    bmesh.ops.create_cone(
        bm_vents,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=0.017,
        radius2=0.016,
        depth=0.018,
        matrix=Matrix.Translation((0.000, -0.498, 0.726)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
    )
    vents_obj = create_mesh_object("Cockpit_Dash_RectangularVents_And_Controls", bm_vents, col, mats["interior_magnesium"])
    add_bevel(vents_obj, width=0.0015, segments=2)

    # Continuous Curved Magnesium-Framed Dual Glass Display Monolith (X = -0.175m center-right -> +0.560m driver-left!)
    bm_frame = bmesh.new()
    bm_oled = bmesh.new()

    monolith_x = [-0.175, -0.050, 0.080, 0.195, 0.270, 0.375, 0.465, 0.560]
    frame_front, frame_back = [], []
    oled_top, oled_bot = [], []
    for x in monolith_x:
        if x >= 0.200:
            # 12.4" Driver Cluster centered on +0.375m
            y_face = -0.545 + 0.008 * (((x - 0.375) / 0.185) ** 2)
            z_top = 1.005
            z_bot = 0.865
        else:
            # 13.2" SYNC 4 Touchscreen angled 9.5 deg toward +X driver!
            dx = 0.200 - x
            y_face = -0.542 + dx * math.tan(math.radians(9.5))
            z_top = 1.023
            z_bot = 0.855

        frame_front.append([(x, y_face, z_bot), (x, y_face - 0.010, z_top)])
        frame_back.append([(x, y_face - 0.022, z_bot), (x, y_face - 0.032, z_top)])
        oled_bot.append((x, y_face + 0.0018, z_bot + 0.007))
        oled_top.append((x, y_face - 0.010 + 0.0018, z_top - 0.007))

    n_mx = len(monolith_x)
    f_grid = [
        [frame_back[i][0] for i in range(n_mx)],
        [frame_front[i][0] for i in range(n_mx)],
        [frame_front[i][1] for i in range(n_mx)],
        [frame_back[i][1] for i in range(n_mx)],
        [frame_back[i][0] for i in range(n_mx)],
    ]
    loft_grid_into_bmesh(bm_frame, f_grid, row_creases={1: 0.8, 2: 0.8, 3: 0.8})
    frame_obj = create_mesh_object("Cockpit_S650_Magnesium_MonolithFrame", bm_frame, col, mats["interior_magnesium"])
    add_bevel(frame_obj, width=0.0020, segments=2)

    loft_grid_into_bmesh(bm_oled, [oled_bot, oled_top], flip_winding=True)
    create_mesh_object("Cockpit_S650_Curved_DualOLED_Screen", bm_oled, col, mats["interior_oled"])


def _build_shelby_flatbottom_steering_wheel(col: bpy.types.Collection, mats: dict):
    """Build True-LHD Flat-Bottom Shelby Steering Wheel at X = +0.375m (Left-Hand Side facing -Y forward!)."""
    cx, cy, cz = 0.375, -0.335, 0.832
    tilt = math.radians(22.0)
    ct, st = math.cos(tilt), math.sin(tilt)

    def to_wheel_world(wx: float, wz: float, wy_depth: float = 0.0) -> Vector:
        # Looking forward (-Y), driver's right hand is -X, left hand is +X
        y_w = cy + wy_depth * ct - wz * st
        z_w = cz + wy_depth * st + wz * ct
        return Vector((cx - wx, y_w, z_w))

    bm_rim = bmesh.new()
    n_pts = 48
    d_ring_pts = []
    for i in range(n_pts + 1):
        ang = -math.pi * 0.5 + 2.0 * math.pi * (i / float(n_pts))
        wx = math.cos(ang) * 0.166
        wz = math.sin(ang) * 0.166
        if wz < -0.136:
            wz = -0.136
        d_ring_pts.append(to_wheel_world(wx, wz, 0.0))

    def rim_radius(t: float):
        ang = -math.pi * 0.5 + 2.0 * math.pi * t
        bolster = 0.0035 if (0.25 < math.sin(ang) < 0.72) else 0.0
        return 0.0185 + bolster

    add_swept_tube(bm_rim, d_ring_pts, rim_radius, sides=16, cap_ends=True)
    create_mesh_object("Cockpit_SteeringWheel_AlcantaraRim", bm_rim, col, mats["interior_alcantara"])

    # 12-O'Clock Red Motorsport Centering Band
    bm_red = bmesh.new()
    red_pts = [
        to_wheel_world(math.cos(math.pi * 0.5 + d) * 0.166, math.sin(math.pi * 0.5 + d) * 0.166, 0.0)
        for d in (-0.045, -0.015, 0.015, 0.045)
    ]
    add_swept_tube(bm_red, red_pts, 0.0196, sides=16, cap_ends=True)
    create_mesh_object("Cockpit_SteeringWheel_12OClock_RedStripe", bm_red, col, mats["interior_red"])

    # 3-Spoke Magnesium Frame, Central Airbag Boss, 115mm DCT Paddle Shifters & Driver Aluminum Pedals
    bm_hub = bmesh.new()
    add_swept_tube(
        bm_hub,
        [to_wheel_world(0.0, 0.0, 0.022), to_wheel_world(0.0, 0.0, -0.030), Vector((cx, -0.545, 0.765))],
        lambda t: 0.058 if t < 0.45 else 0.042,
        sides=24,
        cap_ends=True,
    )
    for sgn in (-1.0, 1.0):
        add_swept_tube(
            bm_hub,
            [to_wheel_world(sgn * 0.045, -0.005, 0.005), to_wheel_world(sgn * 0.155, -0.010, 0.0)],
            (0.012, 0.024),
            sides=10,
            cap_ends=True,
        )
        add_swept_tube(
            bm_hub,
            [to_wheel_world(sgn * 0.024, -0.042, 0.004), to_wheel_world(sgn * 0.030, -0.134, 0.0)],
            (0.008, 0.010),
            sides=8,
            cap_ends=True,
        )
        add_swept_tube(
            bm_hub,
            [
                to_wheel_world(sgn * 0.118, -0.038, -0.036),
                to_wheel_world(sgn * 0.130, 0.018, -0.038),
                to_wheel_world(sgn * 0.112, 0.075, -0.036),
            ],
            (0.004, 0.016),
            sides=8,
            cap_ends=True,
        )

    # Driver (+X) Footwell Aluminum Pedals (Dead pedal +0.515, wide DCT brake +0.385, accelerator +0.285)
    for px, pw, ph in ((0.515, 0.026, 0.085), (0.385, 0.048, 0.042), (0.285, 0.024, 0.092)):
        ped_yz = [(-0.745, 0.235), (-0.715, 0.235 + ph * 0.35), (-0.722, 0.242 + ph), (-0.752, 0.242 + ph * 0.65)]
        extrude_profile_along_x(bm_hub, ped_yz, px - pw, px + pw, cap_ends=True)

    hub_obj = create_mesh_object("Cockpit_SteeringHub_DCTPaddles_And_Pedals", bm_hub, col, mats["interior_magnesium"])
    add_bevel(hub_obj, width=0.0015, segments=2)

    # Chrome Shelby Cobra Medallion Ring on Steering Wheel Hub Center
    bm_med = bmesh.new()
    add_swept_tube(
        bm_med,
        [to_wheel_world(0.0, 0.0, 0.020), to_wheel_world(0.0, 0.0, 0.026)],
        0.026,
        sides=24,
        cap_ends=True,
    )
    create_mesh_object("Cockpit_SteeringWheel_CobraMedallion", bm_med, col, mats["cobra_chrome"])


def _build_lhd_center_console_and_drift_brake(col: bpy.types.Collection, mats: dict):
    """Build True-LHD Center Console: TREMEC DCT Shifter, +0.085m Driver Drift Brake & -0.065m Tandem Cupholders."""
    bm_con = bmesh.new()
    con_rows = [
        [(-0.155, y, 0.225) for y in (-0.530, -0.250, 0.150, 0.500)],
        [(-0.145, y, 0.555 if y < 0.19 else 0.615) for y in (-0.530, -0.250, 0.150, 0.500)],
        [(0.145, y, 0.555 if y < 0.19 else 0.615) for y in (-0.530, -0.250, 0.150, 0.500)],
        [(0.155, y, 0.225) for y in (-0.530, -0.250, 0.150, 0.500)],
    ]
    loft_grid_into_bmesh(bm_con, con_rows, row_creases={1: 0.72, 2: 0.72}, flip_winding=True)
    con_obj = create_mesh_object("Cockpit_CenterConsole_Tunnel", bm_con, col, mats["interior_leather"])
    add_subsurf(con_obj, levels=1, render_levels=2)

    bm_cf = bmesh.new()
    cf_yz = [(-0.460, 0.545), (0.185, 0.556), (0.185, 0.563), (-0.460, 0.552)]
    extrude_profile_along_x(bm_cf, cf_yz, -0.132, 0.132, cap_ends=True)
    cf_obj = create_mesh_object("Cockpit_CenterConsole_CarbonDeck", bm_cf, col, mats["carbon_fiber"])
    add_bevel(cf_obj, width=0.0015, segments=2)

    bm_ctrl = bmesh.new()
    # TREMEC DCT T-Handle Shifter at Y = -0.220m, X = +0.015m
    add_swept_tube(bm_ctrl, [(0.015, -0.220, 0.558), (0.015, -0.232, 0.655)], 0.014, sides=14, cap_ends=True)
    tbar_yz = [(-0.254, 0.648), (-0.212, 0.648), (-0.210, 0.676), (-0.256, 0.676)]
    extrude_profile_along_x(bm_ctrl, tbar_yz, -0.032, 0.062, cap_ends=True)

    # Driver-Side (+X = +0.085m) Upright Performance Electronic Drift Brake Lever (22-deg upward pitch!)
    add_swept_tube(
        bm_ctrl,
        [(0.085, 0.125, 0.562), (0.085, 0.015, 0.612), (0.085, -0.102, 0.658)],
        lambda t: 0.016 if t > 0.35 else 0.012,
        sides=16,
        cap_ends=True,
    )

    # Passenger-Side (-X = -0.065m) Tandem Dual 82mm Cupholder Bezels
    for cy_cup in (-0.045, 0.075):
        bmesh.ops.create_cone(
            bm_ctrl,
            cap_ends=True,
            cap_tris=False,
            segments=24,
            radius1=0.043,
            radius2=0.041,
            depth=0.010,
            matrix=Matrix.Translation((-0.065, cy_cup, 0.563)),
        )

    ctrl_obj = create_mesh_object("Cockpit_DCTShifter_And_DriftBrake", bm_ctrl, col, mats["interior_magnesium"])
    add_bevel(ctrl_obj, width=0.0015, segments=2)


def _build_recaro_front_and_rear_bucket_seats(col: bpy.types.Collection, mats: dict):
    """Build Front Recaro Performance Bucket Seats (X = +/-0.375m) with harness cutouts + Rear 2+2 Buckets."""
    bm_seat = bmesh.new()
    sx = 0.375

    cush_u = [-1.0, -0.72, -0.52, 0.0, 0.52, 0.72, 1.0]
    cush_y = [-0.325, -0.180, -0.020, 0.145]
    cgrid = []
    for y in cush_y:
        uy = (y - (-0.325)) / 0.470
        z_base = 0.365 - 0.038 * uy
        row = []
        for u in cush_u:
            bolster = 0.058 * math.exp(-((abs(u) - 0.76) ** 2) / 0.035) if abs(u) > 0.42 else 0.0
            row.append((sx + u * 0.262, y, z_base + bolster))
        cgrid.append(row)
    loft_grid_into_bmesh(bm_seat, cgrid, flip_winding=True)

    skirt_grid = [
        [(sx - 0.245, -0.310, 0.220), (sx + 0.245, -0.310, 0.220)],
        [(sx - 0.262, -0.325, 0.375), (sx + 0.262, -0.325, 0.375)],
    ]
    loft_grid_into_bmesh(bm_seat, skirt_grid, flip_winding=True)

    back_stations = [
        (0.345, 0.125, 0.248, 0.055),
        (0.495, 0.172, 0.258, 0.082),
        (0.665, 0.225, 0.275, 0.095),
        (0.795, 0.262, 0.242, 0.065),
        (0.895, 0.288, 0.158, 0.025),
        (0.985, 0.305, 0.132, 0.022),
        (1.060, 0.312, 0.105, 0.012),
    ]
    b_u = [-1.0, -0.76, -0.52, 0.0, 0.52, 0.76, 1.0]
    bgrid_front, bgrid_rear = [], []
    for z, yc, hw, bf in back_stations:
        frow, rrow = [], []
        for u in b_u:
            wing = bf * math.exp(-((abs(u) - 0.78) ** 2) / 0.045) if abs(u) > 0.38 else 0.0
            frow.append((sx + u * hw, yc - wing, z))
            rrow.append((sx + u * (hw * 0.94), yc + 0.068 - wing * 0.45, z))
        bgrid_front.append(frow)
        bgrid_rear.append(rrow)

    loft_grid_into_bmesh(bm_seat, bgrid_front, flip_winding=False)
    loft_grid_into_bmesh(bm_seat, bgrid_rear, flip_winding=True)

    seat_obj = create_mesh_object("Cockpit_Recaro_FrontBucketSeats", bm_seat, col, mats["interior_leather"])
    add_mirror_x(seat_obj, use_clip=False)
    add_solidify(seat_obj, thickness=0.018, offset=-1.0)
    add_subsurf(seat_obj, levels=2, render_levels=2)

    bm_hb = bmesh.new()
    for sgn in (-1.0, 1.0):
        hx = sx + sgn * 0.062
        hyz = [(0.268, 0.855), (0.358, 0.855), (0.364, 0.908), (0.275, 0.908)]
        extrude_profile_along_x(bm_hb, hyz, hx - 0.038, hx + 0.038, cap_ends=True)
    hb_obj = create_mesh_object("Cockpit_Recaro_HarnessBezels", bm_hb, col, mats["satin_black"])
    add_mirror_x(hb_obj, use_clip=False)
    add_bevel(hb_obj, width=0.002, segments=2)

    bm_rear = bmesh.new()
    rx = 0.330
    rc_grid = [
        [(rx - 0.22, 0.680, 0.380), (rx, 0.680, 0.355), (rx + 0.22, 0.680, 0.385)],
        [(rx - 0.22, 0.980, 0.345), (rx, 0.980, 0.320), (rx + 0.22, 0.980, 0.350)],
        [(rx - 0.21, 1.060, 0.580), (rx, 1.075, 0.560), (rx + 0.21, 1.060, 0.585)],
        [(rx - 0.18, 1.185, 0.895), (rx, 1.198, 0.885), (rx + 0.18, 1.185, 0.895)],
    ]
    loft_grid_into_bmesh(bm_rear, rc_grid, flip_winding=True)
    rear_obj = create_mesh_object("Cockpit_Rear_2Plus2_BucketSeats", bm_rear, col, mats["interior_leather"])
    add_mirror_x(rear_obj, use_clip=False)
    add_solidify(rear_obj, thickness=0.025, offset=-1.0)
    add_subsurf(rear_obj, levels=2, render_levels=2)


def build_interior_cockpit(root_col: bpy.types.Collection, spec: dict, mats: dict):
    """Build complete True-LHD 2024 S650 Shelby GT500 digital cockpit, controls & Recaro seats."""
    icol = ensure_collection("S650_Shelby_Digital_Cockpit", root_col)
    _build_cabin_tub_doorcards_and_headliner(icol, mats)
    _build_s650_dashboard_and_curved_oled_monolith(icol, mats)
    _build_shelby_flatbottom_steering_wheel(icol, mats)
    _build_lhd_center_console_and_drift_brake(icol, mats)
    _build_recaro_front_and_rear_bucket_seats(icol, mats)
    return icol
