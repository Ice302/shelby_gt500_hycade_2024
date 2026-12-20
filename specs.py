"""Millimeter-verified master dimensions & station coordinates for 2024 Shelby GT500 (Hycade S650 Widebody)."""

# Blender Coordinate System (1.0 unit = 1.000 meter):
#   X : Lateral   (0.000 = centerline, -X = Left/Driver LHD, +X = Right/Passenger)
#   Y : Longitud. (0.000 = wheelbase midpoint, -Y = Front nose, +Y = Rear tail)
#   Z : Vertical  (0.000 = studio floor ground plane, +Z = Up)

SPEC = {
    # Wheelbase & Axles
    "wheelbase": 2.720,
    "front_axle_y": -1.360,
    "rear_axle_y": 1.360,

    # Overall Envelope Targets
    "splitter_tip_y": -2.431,      # +76mm protruding 2-part carbon splitter
    "nose_brow_y": -2.355,         # S650 shark-nose upper grille brow
    "cowl_base_y": -0.855,         # 1,500mm long V8 hood
    "door_front_y": -0.920,
    "door_rear_y": 0.415,          # 1,335mm coupe door
    "roof_header_y": -0.180,
    "roof_peak_y": 0.080,
    "rear_glass_base_y": 1.740,
    "decklid_center_y": 2.375,     # S650 V-plan decklid center peak
    "decklid_side_y": 2.335,
    "tail_valley_y": 2.310,        # S650 inward V-kink concave tail panel
    "diffuser_tip_y": 2.487,       # 4,918mm body/aero length (-2.431 to +2.487)
    "wing_trailing_y": 2.505,      # ~4,936mm overall length to Gurney edge

    # Widths (Half-Widths X)
    "cabin_waist_hx": 0.929,       # 1,858mm stock S650 upper door waist
    "roof_rail_hx": 0.635,
    "rear_glass_hx": 0.545,
    "widebody_front_hx": 1.031,    # 2,062mm Hycade front widebody fenders (+72.5mm/side)
    "widebody_rear_hx": 1.044,     # 2,088mm Hycade rear widebody quarters (+85.5mm/side)
    "mirror_tip_hx": 1.045,        # 2,090mm incl. aero door mirrors
    "wing_half_span": 0.940,       # 1,880mm compound carbon GT wing span

    # Heights (Z above ground = 0.000m, lowered road-legal coilover stance)
    "splitter_z": 0.080,
    "side_skirt_z": 0.090,
    "diffuser_low_z": 0.102,
    "nose_brow_z": 0.695,
    "cowl_z": 0.895,
    "roof_header_z": 1.315,
    "roof_peak_z": 1.350,          # 1,350mm lowered roof sheetmetal
    "decklid_z": 0.965,
    "tail_valley_z": 0.835,
    "wing_main_z": 1.352,
    "wing_peak_z": 1.385,

    # Staggered Widebody Wheels, Michelin Pilot Sport Cup 2 Tires & Brembo Brakes
    "rim_radius_20in": 0.254,      # 20-inch (508mm) forged monobloc bead seat
    "front_wheel_center_x": 0.856, # Tuned for -2.0 deg camber so bottom bulge tucks cleanly inside 1.031m front arch
    "rear_wheel_center_x": 0.861,  # Tuned for -1.7 deg camber so bottom bulge tucks cleanly inside 1.044m rear arch
    "front_tire_radius": 0.3485,   # 315/30ZR20 (697mm OD)
    "rear_tire_radius": 0.3545,    # 335/30ZR20 (709mm OD)
    "front_tire_width": 0.315,
    "rear_tire_width": 0.335,
    "front_concave_depth": 0.065,  # 65mm deep concave front Y-spoke
    "rear_concave_depth": 0.092,   # 92mm deep concave rear Y-spoke
    "front_camber_deg": 2.0,       # -2.0 deg road/track camber
    "rear_camber_deg": 1.7,        # -1.7 deg road/track camber
    "front_arch_radius": 0.382,
    "rear_arch_radius": 0.392,
    "front_rotor_radius": 0.210,   # 420mm 2-piece cross-drilled Brembo front rotor
    "rear_rotor_radius": 0.185,    # 370mm 2-piece cross-drilled Brembo rear rotor
}
