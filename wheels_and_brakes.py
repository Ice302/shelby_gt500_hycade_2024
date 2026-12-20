"""Detailed 20-inch Forged Deep-Concave Y-Spoke Wheels, Michelin Pilot Sport Tires & 6-Piston Brembo Brakes."""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix

from .geom_utils import (
    ensure_collection,
    create_mesh_object,
    add_bevel,
    add_weighted_normal,
)


def _build_tire_bmesh(outer_radius: float, rim_radius: float, width: float, is_right: bool) -> bmesh.types.BMesh:
    """
    Build a road-legal Michelin Pilot Sport 4S / Cup 2 tire around local X axis (centered at origin).
    Includes bead seat, rim-protector rib, curved sidewalls, 4 circumferential rain grooves,
    and sculpted shoulder tread blocks.
    """
    bm = bmesh.new()
    hw = width * 0.5
    sign = 1.0 if is_right else -1.0  # +X or -X is outboard face

    # Cross-section (x_local, r) from inboard bead -> outboard bead
    # Note: x_norm in [-1 (inboard), +1 (outboard)], multiplied by hw * sign
    grooves = [-0.40, -0.14, 0.14, 0.40]
    g_half = 0.036
    g_depth = 0.0068

    profile_u = [
        (-0.84, rim_radius - 0.003),
        (-0.90, rim_radius + 0.007),   # inboard rim protector
        (-0.97, rim_radius + 0.024),
        (-1.00, rim_radius + (outer_radius - rim_radius) * 0.48),  # max sidewall bulge
        (-0.96, outer_radius - 0.017),  # inboard shoulder
        (-0.84, outer_radius - 0.0045),
        (-0.66, outer_radius - 0.0012),
    ]
    for g in grooves:
        profile_u.extend([
            (g - g_half * 1.15, outer_radius - 0.0003),
            (g - g_half * 0.65, outer_radius - g_depth),
            (g + g_half * 0.65, outer_radius - g_depth),
            (g + g_half * 1.15, outer_radius - 0.0003),
        ])
    profile_u.extend([
        (0.66, outer_radius - 0.0012),
        (0.84, outer_radius - 0.0045),  # outboard shoulder tread zone
        (0.96, outer_radius - 0.017),
        (1.01, rim_radius + (outer_radius - rim_radius) * 0.58),  # raised sidewall letter band
        (1.015, rim_radius + (outer_radius - rim_radius) * 0.46),
        (0.99, rim_radius + (outer_radius - rim_radius) * 0.34),
        (0.95, rim_radius + 0.020),
        (0.92, rim_radius + 0.009),     # Michelin rim protector lip
        (0.84, rim_radius - 0.003),
    ])

    seg_circ = 144  # 72 tread pitch pairs (block + sipes)
    n_prof = len(profile_u)
    rings = []
    for s in range(seg_circ):
        theta = 2.0 * math.pi * s / float(seg_circ)
        ca, sa = math.cos(theta), math.sin(theta)
        # Every 2nd circumferential segment gets subtle shoulder tread sipes
        is_sipe = (s % 2 == 1)
        ring = []
        for u, r_base in profile_u:
            r = r_base
            # Sculpted Michelin asymmetric shoulder & intermediate rib tread sipes
            if is_sipe and (0.64 <= abs(u) <= 0.93):
                r -= 0.0024
            elif is_sipe and (0.20 <= abs(u) <= 0.33):
                r -= 0.0012
            # Subtle diagonal skew ONLY on outer tread crown/shoulders, never on rim bead lip!
            skew_theta = theta + (0.014 * u if (abs(u) < 0.91 and r_base > rim_radius + 0.05) else 0.0)
            x = u * hw * sign
            y = math.cos(skew_theta) * r
            z = math.sin(skew_theta) * r
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for s in range(seg_circ):
        sn = (s + 1) % seg_circ
        r0, r1 = rings[s], rings[sn]
        for p in range(n_prof - 1):
            verts = (r0[p], r0[p + 1], r1[p + 1], r1[p]) if is_right else (r0[p], r1[p], r1[p + 1], r0[p + 1])
            try:
                bm.faces.new(verts)
            except ValueError:
                pass
        # Close inner bead base so tire is completely manifold
        v_close = (r0[n_prof - 1], r0[0], r1[0], r1[n_prof - 1]) if is_right else (r0[n_prof - 1], r1[n_prof - 1], r1[0], r0[0])
        try:
            bm.faces.new(v_close)
        except ValueError:
            pass

    return bm


def _add_revolved_profile(
    bm: bmesh.types.BMesh,
    xr_loop: list[tuple[float, float]],
    segments: int = 72,
    flip: bool = False,
):
    n = len(xr_loop)
    rings = []
    for s in range(segments):
        ang = 2.0 * math.pi * s / float(segments)
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new((x, ca * r, sa * r)) for (x, r) in xr_loop])
    for s in range(segments):
        sn = (s + 1) % segments
        r0, r1 = rings[s], rings[sn]
        for i in range(n):
            inext = (i + 1) % n
            verts = (r0[i], r1[i], r1[inext], r0[inext]) if flip else (r0[i], r0[inext], r1[inext], r1[i])
            try:
                bm.faces.new(verts)
            except ValueError:
                pass


def _add_box_in_wheel_frame(
    bm: bmesh.types.BMesh,
    pts_local: list[Vector],
):
    """Create a hexahedron from 8 corners [0..3 bottom/inboard, 4..7 top/outboard]."""
    v = [bm.verts.new(p) for p in pts_local]
    faces = [
        (v[0], v[3], v[2], v[1]),
        (v[4], v[5], v[6], v[7]),
        (v[0], v[1], v[5], v[4]),
        (v[1], v[2], v[6], v[5]),
        (v[2], v[3], v[7], v[6]),
        (v[3], v[0], v[4], v[7]),
    ]
    for f in faces:
        try:
            bm.faces.new(f)
        except ValueError:
            pass


def _build_forged_yspoke_rim_bmesh(
    rim_radius: float,
    width: float,
    concave_depth: float,
    is_right: bool,
) -> tuple[bmesh.types.BMesh, bmesh.types.BMesh]:
    """
    Build a 20-inch deep-concave 5-twin-Y-spoke forged Shelby/Hycade wheel + chrome hardware (lugs, center cap, valve).
    Returns (bm_alloy, bm_hardware).
    """
    bm = bmesh.new()
    bm_hw = bmesh.new()
    sign = 1.0 if is_right else -1.0
    hw = width * 0.44  # rim flange half-width

    x_out = hw * sign
    x_in = -hw * sign
    x_lip_step = (hw - 0.022) * sign
    x_hub_face = (hw - concave_depth) * sign
    x_hub_back = (hw - concave_depth - 0.036) * sign

    # 1. Stepped forged outer barrel & bead flanges (144 segments matching tire so lip circle is razor-concentric!)
    barrel_loop = [
        (x_out + 0.002 * sign, rim_radius + 0.0105),
        (x_out - 0.006 * sign, rim_radius + 0.0105),
        (x_out - 0.011 * sign, rim_radius - 0.003),
        (x_lip_step, rim_radius - 0.005),
        (x_lip_step - 0.008 * sign, rim_radius - 0.015),
        (x_in + 0.014 * sign, rim_radius - 0.017),
        (x_in + 0.006 * sign, rim_radius + 0.008),
        (x_in, rim_radius + 0.008),
        (x_in, rim_radius - 0.023),
        (x_out - 0.004 * sign, rim_radius - 0.021),
    ]
    _add_revolved_profile(bm, barrel_loop, segments=144)

    # 2. Central concave hub bowl (with center bore R = 0.035m for Shelby Cobra cap)
    r_bore = 0.035
    r_hub_outer = 0.084
    hub_loop = [
        (x_hub_face, r_bore),
        (x_hub_face + 0.005 * sign, r_bore + 0.010),
        (x_hub_face - 0.008 * sign, 0.056),  # recessed lug pocket ring
        (x_hub_face + 0.004 * sign, r_hub_outer),
        (x_hub_back, r_hub_outer - 0.006),
        (x_hub_back, r_bore),
    ]
    _add_revolved_profile(bm, hub_loop, segments=60)

    # 3. 5 Twin Y-Spokes (10 sculpted forged branches with concave sweep & side chamfers)
    n_spokes = 5
    r_root = r_hub_outer - 0.006
    r_split = rim_radius * 0.49
    r_tip = rim_radius - 0.013

    for i in range(n_spokes):
        base_ang = 2.0 * math.pi * i / float(n_spokes)
        # Main stem from r_root -> r_split, then bifurcates into two Y-branches (+/- 0.255 rad at rim)
        for branch_sign in (-1.0, 1.0):
            stations = [
                # (r, angle_offset, x_center, half_tangent_w, half_x_thick)
                (r_root, branch_sign * 0.042, x_hub_face - 0.005 * sign, 0.0105, 0.013),
                (r_root + 0.025, branch_sign * 0.050, x_hub_face + 0.004 * sign, 0.0095, 0.012),
                (r_split, branch_sign * 0.072, x_hub_face + (x_lip_step - x_hub_face) * 0.36, 0.0082, 0.011),
                ((r_split + r_tip) * 0.5, branch_sign * 0.165, x_hub_face + (x_lip_step - x_hub_face) * 0.72, 0.0074, 0.010),
                (r_tip + 0.004, branch_sign * 0.255, x_lip_step - 0.006 * sign, 0.0088, 0.0115),
            ]
            rings = []
            for r_st, a_off, xc, htw, hxt in stations:
                ang = base_ang + a_off
                rad_dir = Vector((0.0, math.cos(ang), math.sin(ang)))
                tan_dir = Vector((0.0, -math.sin(ang), math.cos(ang)))
                c_pt = Vector((xc, 0.0, 0.0)) + rad_dir * r_st
                # 6-sided chamfered forged spoke cross-section
                sec = [
                    c_pt + Vector((hxt * sign, 0, 0)) + tan_dir * (htw * 0.72),
                    c_pt + Vector((hxt * 0.35 * sign, 0, 0)) + tan_dir * htw,
                    c_pt + Vector((-hxt * sign, 0, 0)) + tan_dir * (htw * 0.85),
                    c_pt + Vector((-hxt * sign, 0, 0)) - tan_dir * (htw * 0.85),
                    c_pt + Vector((hxt * 0.35 * sign, 0, 0)) - tan_dir * htw,
                    c_pt + Vector((hxt * sign, 0, 0)) - tan_dir * (htw * 0.72),
                ]
                rings.append([bm.verts.new(p) for p in sec])

            for st_i in range(len(rings) - 1):
                r0, r1 = rings[st_i], rings[st_i + 1]
                for k in range(6):
                    kn = (k + 1) % 6
                    try:
                        bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                    except ValueError:
                        pass
            try:
                bm.faces.new(list(reversed(rings[0])))
                bm.faces.new(rings[-1])
            except ValueError:
                pass

        # 4. 5x114.3mm Lug Bolts (placed between main stems at base_ang + pi/5)
        lug_ang = base_ang + math.pi / 5.0
        r_pcd = 0.05715  # 114.3mm PCD / 2
        ly, lz = math.cos(lug_ang) * r_pcd, math.sin(lug_ang) * r_pcd
        hex_r = 0.0095
        lx0 = x_hub_face - 0.012 * sign
        lx1 = x_hub_face + 0.008 * sign
        h0 = [bm_hw.verts.new((lx0, ly + math.cos(2 * math.pi * k / 6) * hex_r, lz + math.sin(2 * math.pi * k / 6) * hex_r)) for k in range(6)]
        h1 = [bm_hw.verts.new((lx1, ly + math.cos(2 * math.pi * k / 6) * hex_r * 0.86, lz + math.sin(2 * math.pi * k / 6) * hex_r * 0.86)) for k in range(6)]
        for k in range(6):
            kn = (k + 1) % 6
            try:
                bm_hw.faces.new((h0[k], h0[kn], h1[kn], h1[k]))
            except ValueError:
                pass
        try:
            bm_hw.faces.new(h1)
            bm_hw.faces.new(list(reversed(h0)))
        except ValueError:
            pass

    # 5. Central Shelby Cobra Flush Center Cap
    cap_loop = [
        (x_hub_face - 0.004 * sign, 0.001),
        (x_hub_face + 0.0045 * sign, 0.001),
        (x_hub_face + 0.0055 * sign, 0.026),
        (x_hub_face + 0.003 * sign, r_bore - 0.0005),
        (x_hub_face - 0.004 * sign, r_bore - 0.0005),
    ]
    _add_revolved_profile(bm_hw, cap_loop, segments=36)

    # 6. TPMS Metal Valve Stem at bottom lip
    vang = -math.pi * 0.5
    vx = x_lip_step - 0.003 * sign
    vr0 = rim_radius - 0.006
    vr1 = rim_radius - 0.028
    vrad = 0.0042
    v_ring0, v_ring1 = [], []
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0
        dx = math.cos(a) * vrad
        dy = math.sin(a) * vrad
        v_ring0.append(bm_hw.verts.new((vx + dx, math.cos(vang) * vr0 + dy, math.sin(vang) * vr0)))
        v_ring1.append(bm_hw.verts.new((vx + dx * 0.8 + 0.005 * sign, math.cos(vang) * vr1 + dy * 0.8, math.sin(vang) * vr1)))
    for k in range(10):
        kn = (k + 1) % 10
        try:
            bm_hw.faces.new((v_ring0[k], v_ring0[kn], v_ring1[kn], v_ring1[k]))
        except ValueError:
            pass
    try:
        bm_hw.faces.new(v_ring1)
    except ValueError:
        pass

    return bm, bm_hw


def _build_brembo_brake_assembly(
    col: bpy.types.Collection,
    prefix: str,
    center: Vector,
    rotor_radius: float,
    rotor_thickness: float,
    hub_face_x_offset: float,
    is_right: bool,
    is_front: bool,
    mats: dict,
):
    """Build 2-piece cross-drilled/slotted iron rotor, anodized floating hat, and 6-piston/4-piston Brembo caliper."""
    sign = 1.0 if is_right else -1.0
    x_rotor_center = hub_face_x_offset - 0.036 * sign
    ht = rotor_thickness * 0.5

    # 1. Vented Iron Brake Rotor Ring + Cross-Drilled / Slotted Surface Reliefs
    bm_rot = bmesh.new()
    r_inner = rotor_radius * 0.56
    # Dual friction discs separated by vented cooling vane gap
    for side_s in (-1.0, 1.0):
        x_outer_f = x_rotor_center + side_s * ht
        x_inner_f = x_rotor_center + side_s * (ht * 0.28)
        disc_loop = [
            (x_outer_f, r_inner),
            (x_outer_f, rotor_radius),
            (x_inner_f, rotor_radius),
            (x_inner_f, r_inner),
        ]
        _add_revolved_profile(bm_rot, disc_loop, segments=72)

    # 36 internal radial cooling vanes + spiral cross-drilled cooling hole dark recesses
    bm_holes = bmesh.new()
    for k in range(36):
        ang = 2.0 * math.pi * k / 36.0
        rd = Vector((0.0, math.cos(ang), math.sin(ang)))
        td = Vector((0.0, -math.sin(ang), math.cos(ang))) * 0.0028
        p_in = rd * (r_inner + 0.004)
        p_out = rd * (rotor_radius - 0.002)
        xa = x_rotor_center - ht * 0.28
        xb = x_rotor_center + ht * 0.28
        _add_box_in_wheel_frame(
            bm_rot,
            [
                Vector((xa, 0, 0)) + p_in - td,
                Vector((xa, 0, 0)) + p_out - td,
                Vector((xa, 0, 0)) + p_out + td,
                Vector((xa, 0, 0)) + p_in + td,
                Vector((xb, 0, 0)) + p_in - td,
                Vector((xb, 0, 0)) + p_out - td,
                Vector((xb, 0, 0)) + p_out + td,
                Vector((xb, 0, 0)) + p_in + td,
            ],
        )
        # 3 staggered cross-drilled holes per spiral arm on outboard & inboard rotor faces
        for h_idx, r_frac in enumerate((0.25, 0.54, 0.82)):
            hang = ang + h_idx * 0.055
            hr = r_inner + (rotor_radius - r_inner) * r_frac
            hy, hz = math.cos(hang) * hr, math.sin(hang) * hr
            bmesh.ops.create_cone(
                bm_holes,
                cap_ends=True,
                cap_tris=False,
                segments=8,
                radius1=0.0033,
                radius2=0.0033,
                depth=rotor_thickness + 0.0012,
                matrix=Matrix.Translation((x_rotor_center, hy, hz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            )

    rot_obj = create_mesh_object(f"{prefix}_Rotor_Iron", bm_rot, col, mats["brake_rotor"])
    rot_obj.location = center
    holes_obj = create_mesh_object(f"{prefix}_Rotor_DrilledHoles", bm_holes, col, mats["exhaust_inner"])
    holes_obj.location = center

    # 2. Black Anodized Aluminum Floating Hat + 10 Stainless Bobbins + Inner Knuckle Backing
    bm_hat = bmesh.new()
    hat_loop = [
        (hub_face_x_offset, 0.036),
        (hub_face_x_offset, 0.082),
        (x_rotor_center + 0.007 * sign, r_inner + 0.008),
        (x_rotor_center - 0.007 * sign, r_inner + 0.008),
        (hub_face_x_offset - 0.012 * sign, 0.075),
        (hub_face_x_offset - 0.085 * sign, 0.068),  # inner hub carrier / axle barrel
        (hub_face_x_offset - 0.085 * sign, 0.036),
    ]
    _add_revolved_profile(bm_hat, hat_loop, segments=48)

    # 10 floating rotor bobbins
    for k in range(10):
        ang = 2.0 * math.pi * k / 10.0
        by, bz = math.cos(ang) * (r_inner + 0.002), math.sin(ang) * (r_inner + 0.002)
        bmesh.ops.create_cone(
            bm_hat,
            cap_ends=True,
            cap_tris=False,
            segments=12,
            radius1=0.0055,
            radius2=0.0055,
            depth=rotor_thickness + 0.004,
            matrix=Matrix.Translation((x_rotor_center, by, bz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
        )

    hat_obj = create_mesh_object(f"{prefix}_Rotor_Hat_Hub", bm_hat, col, mats["rotor_hat"])
    hat_obj.location = center

    # 3. Sculpted Curved Brembo Monoblock Caliper (6-piston front, 4-piston rear + EPB)
    bm_cal = bmesh.new()
    # Front caliper sits inboard/rearward of front axle (+Y side = angle ~ 0.12 rad toward rear of car);
    # Rear caliper sits forward/upper of rear axle (-Y side = angle ~ pi - 0.18 rad)
    cal_center_ang = 0.15 if is_front else (math.pi - 0.20)
    cal_span = 0.50 if is_front else 0.36  # half-angular span -> ~58 deg front 6-piston!
    r_cal_in = rotor_radius * 0.64
    r_cal_out = rotor_radius + 0.024
    cal_half_x = ht + (0.031 if is_front else 0.025)

    arc_steps = 18
    rings = []
    for s in range(arc_steps + 1):
        u = -1.0 + 2.0 * s / float(arc_steps)
        ang = cal_center_ang + u * cal_span
        ca, sa = math.cos(ang), math.sin(ang)
        # Taper ends of monoblock caliper smoothly
        taper = 1.0 - 0.20 * (u ** 4)
        rin = r_cal_in + 0.012 * (u * u)
        rout = r_cal_in + (r_cal_out - r_cal_in) * taper
        hx = cal_half_x * (0.86 + 0.14 * math.cos(u * math.pi * 0.8))

        # 8-point chamfered monoblock caliper cross-section wrapping rotor
        xr_sec = [
            (x_rotor_center + hx * sign, rin + 0.008),
            (x_rotor_center + hx * sign, rout - 0.009),
            (x_rotor_center + (hx - 0.011) * sign, rout),
            (x_rotor_center - (hx - 0.011) * sign, rout),
            (x_rotor_center - hx * sign, rout - 0.009),
            (x_rotor_center - hx * sign, rin + 0.008),
            (x_rotor_center - (ht + 0.005) * sign, rin),
            (x_rotor_center + (ht + 0.005) * sign, rin),
        ]
        rings.append([bm_cal.verts.new((x, ca * r, sa * r)) for (x, r) in xr_sec])

    for s in range(arc_steps):
        r0, r1 = rings[s], rings[s + 1]
        for k in range(8):
            kn = (k + 1) % 8
            verts = (r0[k], r0[kn], r1[kn], r1[k]) if is_right else (r0[k], r1[k], r1[kn], r0[kn])
            try:
                bm_cal.faces.new(verts)
            except ValueError:
                pass
    try:
        if is_right:
            bm_cal.faces.new(list(reversed(rings[0])))
            bm_cal.faces.new(rings[-1])
        else:
            bm_cal.faces.new(rings[0])
            bm_cal.faces.new(list(reversed(rings[-1])))
    except ValueError:
        pass

    # Add outboard piston boss domes (3 outboard pistons for 6-piston front, 2 for 4-piston rear)
    n_pistons = 3 if is_front else 2
    for p_i in range(n_pistons):
        u_p = -0.58 + 1.16 * (p_i / float(max(1, n_pistons - 1))) if n_pistons > 1 else 0.0
        pang = cal_center_ang + u_p * cal_span
        pr = (r_cal_in + r_cal_out) * 0.50
        py, pz = math.cos(pang) * pr, math.sin(pang) * pr
        px = x_rotor_center + (cal_half_x + 0.002) * sign
        bmesh.ops.create_cone(
            bm_cal,
            cap_ends=True,
            cap_tris=False,
            segments=18,
            radius1=0.017 if is_front else 0.015,
            radius2=0.014 if is_front else 0.012,
            depth=0.008,
            matrix=Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.pi * 0.5 * sign, 4, "Y"),
        )

    cal_obj = create_mesh_object(f"{prefix}_Brembo_Caliper", bm_cal, col, mats["brembo_red"])
    cal_obj.location = center
    add_bevel(cal_obj, width=0.0018, segments=2)
    add_weighted_normal(cal_obj)

    # Secondary Rear Electronic Parking Brake (EPB) Satin Black Spot Caliper
    if not is_front:
        bm_epb = bmesh.new()
        epb_ang = 0.35
        for s in range(7):
            u = -1.0 + 2.0 * s / 6.0
            ang = epb_ang + u * 0.16
            ca, sa = math.cos(ang), math.sin(ang)
            rin = rotor_radius * 0.75
            rout = rotor_radius + 0.016
            hx = ht + 0.018
            xr_sec = [
                (x_rotor_center + hx * sign, rin),
                (x_rotor_center + hx * sign, rout),
                (x_rotor_center - hx * sign, rout),
                (x_rotor_center - hx * sign, rin),
            ]
            if s == 0:
                epb_rings = []
            epb_rings.append([bm_epb.verts.new((x, ca * r, sa * r)) for (x, r) in xr_sec])
        for s in range(6):
            r0, r1 = epb_rings[s], epb_rings[s + 1]
            for k in range(4):
                kn = (k + 1) % 4
                try:
                    bm_epb.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                except ValueError:
                    pass
        try:
            bm_epb.faces.new(list(reversed(epb_rings[0])))
            bm_epb.faces.new(epb_rings[-1])
        except ValueError:
            pass
        epb_obj = create_mesh_object(f"{prefix}_Rear_EPB_Caliper", bm_epb, col, mats["satin_black"])
        epb_obj.location = center
        add_bevel(epb_obj, width=0.0015, segments=2)


def build_wheels_and_brakes(root_col: bpy.types.Collection, spec: dict, mats: dict):
    """Build all 4 staggered widebody 20-inch wheels, Michelin Pilot Sport tires, and Brembo brakes."""
    wb_col = ensure_collection("Wheels_Tires_And_Brembos", root_col)

    corners = [
        ("FL", False, True, -spec["front_wheel_center_x"], spec["front_axle_y"], spec["front_tire_radius"], spec["front_tire_width"], spec["front_concave_depth"], spec["front_camber_deg"]),
        ("FR", True, True, spec["front_wheel_center_x"], spec["front_axle_y"], spec["front_tire_radius"], spec["front_tire_width"], spec["front_concave_depth"], spec["front_camber_deg"]),
        ("RL", False, False, -spec["rear_wheel_center_x"], spec["rear_axle_y"], spec["rear_tire_radius"], spec["rear_tire_width"], spec["rear_concave_depth"], spec["rear_camber_deg"]),
        ("RR", True, False, spec["rear_wheel_center_x"], spec["rear_axle_y"], spec["rear_tire_radius"], spec["rear_tire_width"], spec["rear_concave_depth"], spec["rear_camber_deg"]),
    ]

    rim_r = spec["rim_radius_20in"]
    for tag, is_right, is_front, wx, wy, tire_r, tire_w, concave, c_deg in corners:
        center = Vector((wx, wy, tire_r - 0.002))  # 2mm realistic tire contact patch compression on floor
        camber_rad = math.radians(c_deg * (-1.0 if is_right else 1.0))

        # 1. Michelin Tire
        bm_tire = _build_tire_bmesh(tire_r, rim_r, tire_w, is_right)
        tire_obj = create_mesh_object(f"Wheel_{tag}_MichelinTire", bm_tire, wb_col, mats["tire_rubber"])
        tire_obj.location = center
        tire_obj.rotation_euler.y = camber_rad

        # 2. 20" Forged Y-Spoke Rim + Hardware
        bm_rim, bm_hw = _build_forged_yspoke_rim_bmesh(rim_r, tire_w, concave, is_right)
        rim_obj = create_mesh_object(f"Wheel_{tag}_ForgedRim20in", bm_rim, wb_col, mats["wheel_forged"])
        rim_obj.location = center
        rim_obj.rotation_euler.y = camber_rad
        add_bevel(rim_obj, width=0.0010, segments=2)
        add_weighted_normal(rim_obj)

        hw_obj = create_mesh_object(f"Wheel_{tag}_LugHardware", bm_hw, wb_col, mats["cobra_chrome"])
        hw_obj.location = center
        hw_obj.rotation_euler.y = camber_rad

        # 3. Brembo 2-Piece Rotor + 6-Piston / 4-Piston Caliper
        sign = 1.0 if is_right else -1.0
        hub_face_x = (tire_w * 0.44 - concave - 0.036) * sign
        rot_r = spec["front_rotor_radius"] if is_front else spec["rear_rotor_radius"]
        rot_t = 0.038 if is_front else 0.030
        _build_brembo_brake_assembly(
            wb_col,
            f"Brake_{tag}",
            center,
            rot_r,
            rot_t,
            hub_face_x,
            is_right,
            is_front,
            mats,
        )

    return wb_col
