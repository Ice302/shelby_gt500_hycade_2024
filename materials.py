"""Procedural Cycles automotive shader & Shelby stripe livery library (Blender 5.3+)."""

import bpy


def _clear_and_get_tree(name: str):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    if hasattr(mat, "use_nodes") and not mat.use_nodes:
        mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (550, 0)
    tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, tree, bsdf, out


def _set_bsdf(bsdf, **kwargs):
    mapping = {
        "base_color": "Base Color",
        "metallic": "Metallic",
        "roughness": "Roughness",
        "ior": "IOR",
        "alpha": "Alpha",
        "specular": "Specular IOR Level",
        "anisotropic": "Anisotropic",
        "anisotropic_rotation": "Anisotropic Rotation",
        "transmission": "Transmission Weight",
        "coat": "Coat Weight",
        "coat_roughness": "Coat Roughness",
        "coat_ior": "Coat IOR",
        "sheen": "Sheen Weight",
        "sheen_roughness": "Sheen Roughness",
        "emission_color": "Emission Color",
        "emission_strength": "Emission Strength",
        "thin_wall": "Thin Wall",
    }
    for key, val in kwargs.items():
        sock_name = mapping.get(key, key)
        if sock_name in bsdf.inputs:
            bsdf.inputs[sock_name].default_value = val


def _add_transparent_shadow_pass(tree, bsdf, out, shadow_opacity: float = 0.12):
    """Allow studio lighting into interior/headlight housings without dark noisy shadow walls."""
    lp = tree.nodes.new("ShaderNodeLightPath")
    lp.location = (550, 280)
    trans = tree.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (550, -260)
    val = 1.0 - shadow_opacity
    trans.inputs["Color"].default_value = (val, val, val, 1.0)
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.location = (760, 0)
    tree.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    tree.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    tree.links.new(trans.outputs["BSDF"], mix.inputs[2])
    tree.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def build_all_materials() -> dict[str, bpy.types.Material]:
    """Create and return dictionary of all automotive shaders for the 2024 GT500 Hycade."""
    mats: dict[str, bpy.types.Material] = {}

    # -------------------------------------------------------------------------
    # 1. Dual-Coat Metallic Paint: Carbonized Gray / Iconic Silver Metallic
    # -------------------------------------------------------------------------
    silver_dark = (0.072, 0.077, 0.086, 1.0)   # Rich Carbonized Gray / Iconic Silver metallic base
    silver_hi = (0.155, 0.165, 0.182, 1.0)     # Fine aluminum metallic flake highlight
    abs_black = (0.005, 0.005, 0.006, 1.0)     # Jet Absolute Black factory painted stripe

    # Solid metallic body paint (sides, fenders, doors, mirrors, lower bumper)
    mat, tree, bsdf, _ = _clear_and_get_tree("GT500_Body_CarbonizedSilver")
    _set_bsdf(
        bsdf,
        metallic=0.88,
        roughness=0.23,
        specular=0.55,
        coat=1.0,
        coat_roughness=0.016,
        coat_ior=1.52,
    )
    tex_coord = tree.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-650, 0)
    vor = tree.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-400, 80)
    vor.inputs["Scale"].default_value = 950.0
    vor.inputs["Randomness"].default_value = 1.0
    tree.links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])

    col_mix = tree.nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.location = (-120, 120)
    col_mix.inputs["A"].default_value = silver_dark
    col_mix.inputs["B"].default_value = silver_hi
    tree.links.new(vor.outputs["Color"], col_mix.inputs["Factor"])
    tree.links.new(col_mix.outputs["Result"], bsdf.inputs["Base Color"])

    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (180, -160)
    bump.inputs["Strength"].default_value = 0.018
    bump.inputs["Distance"].default_value = 0.0004
    tree.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["body_solid"] = mat

    # -------------------------------------------------------------------------
    # 2. Over-The-Top Striped Metallic Paint (Hood, Roof, Decklid, Upper Nose/Tail)
    #    Twin Absolute Black Shelby stripes + outer 12mm Shelby pinstripes
    #    World/Object X = lateral across car, Y = longitudinal (-front to +rear)
    # -------------------------------------------------------------------------
    mat, tree, bsdf, _ = _clear_and_get_tree("GT500_Body_Striped_CarbonizedSilver")
    _set_bsdf(
        bsdf,
        coat=1.0,
        coat_roughness=0.015,
        coat_ior=1.52,
        specular=0.55,
    )
    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1200, 0)

    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-980, 0)
    # Use Object coordinates (all centered body panels have origin at (0,0,0))
    tree.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    abs_x = tree.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    abs_x.location = (-760, 120)
    tree.links.new(sep.outputs["X"], abs_x.inputs[0])

    # Subtle authentic Shelby taper along Y (-2.4m front nose slightly narrower than +2.4m rear)
    # scale_factor = 1.0 + 0.018 * Y  -> abs_x_norm = |X| / scale_factor
    mul_y = tree.nodes.new("ShaderNodeMath")
    mul_y.operation = "MULTIPLY"
    mul_y.location = (-760, -80)
    mul_y.inputs[1].default_value = 0.018
    tree.links.new(sep.outputs["Y"], mul_y.inputs[0])

    add_y = tree.nodes.new("ShaderNodeMath")
    add_y.operation = "ADD"
    add_y.location = (-580, -80)
    add_y.inputs[1].default_value = 1.0
    tree.links.new(mul_y.outputs[0], add_y.inputs[0])

    norm_x = tree.nodes.new("ShaderNodeMath")
    norm_x.operation = "DIVIDE"
    norm_x.location = (-400, 80)
    tree.links.new(abs_x.outputs[0], norm_x.inputs[0])
    tree.links.new(add_y.outputs[0], norm_x.inputs[1])

    # Main stripe band: 0.030 <= norm_x <= 0.205
    gt_main_in = tree.nodes.new("ShaderNodeMath")
    gt_main_in.operation = "GREATER_THAN"
    gt_main_in.location = (-200, 260)
    gt_main_in.inputs[1].default_value = 0.030
    tree.links.new(norm_x.outputs[0], gt_main_in.inputs[0])

    lt_main_out = tree.nodes.new("ShaderNodeMath")
    lt_main_out.operation = "LESS_THAN"
    lt_main_out.location = (-200, 120)
    lt_main_out.inputs[1].default_value = 0.205
    tree.links.new(norm_x.outputs[0], lt_main_out.inputs[0])

    in_main = tree.nodes.new("ShaderNodeMath")
    in_main.operation = "MULTIPLY"
    in_main.location = (-10, 190)
    tree.links.new(gt_main_in.outputs[0], in_main.inputs[0])
    tree.links.new(lt_main_out.outputs[0], in_main.inputs[1])

    # Outer pinstripe accent: 0.218 <= norm_x <= 0.232
    gt_pin_in = tree.nodes.new("ShaderNodeMath")
    gt_pin_in.operation = "GREATER_THAN"
    gt_pin_in.location = (-200, -40)
    gt_pin_in.inputs[1].default_value = 0.218
    tree.links.new(norm_x.outputs[0], gt_pin_in.inputs[0])

    lt_pin_out = tree.nodes.new("ShaderNodeMath")
    lt_pin_out.operation = "LESS_THAN"
    lt_pin_out.location = (-200, -180)
    lt_pin_out.inputs[1].default_value = 0.232
    tree.links.new(norm_x.outputs[0], lt_pin_out.inputs[0])

    in_pin = tree.nodes.new("ShaderNodeMath")
    in_pin.operation = "MULTIPLY"
    in_pin.location = (-10, -110)
    tree.links.new(gt_pin_in.outputs[0], in_pin.inputs[0])
    tree.links.new(lt_pin_out.outputs[0], in_pin.inputs[1])

    stripe_mask = tree.nodes.new("ShaderNodeMath")
    stripe_mask.operation = "MAXIMUM"
    stripe_mask.location = (160, 60)
    tree.links.new(in_main.outputs[0], stripe_mask.inputs[0])
    tree.links.new(in_pin.outputs[0], stripe_mask.inputs[1])

    # Metallic flake for silver portions
    vor2 = tree.nodes.new("ShaderNodeTexVoronoi")
    vor2.location = (-400, -340)
    vor2.inputs["Scale"].default_value = 950.0
    tree.links.new(tc.outputs["Object"], vor2.inputs["Vector"])

    silver_flake = tree.nodes.new("ShaderNodeMix")
    silver_flake.data_type = "RGBA"
    silver_flake.location = (-120, -340)
    silver_flake.inputs["A"].default_value = silver_dark
    silver_flake.inputs["B"].default_value = silver_hi
    tree.links.new(vor2.outputs["Color"], silver_flake.inputs["Factor"])

    final_col = tree.nodes.new("ShaderNodeMix")
    final_col.data_type = "RGBA"
    final_col.location = (340, 140)
    final_col.inputs["B"].default_value = abs_black
    tree.links.new(stripe_mask.outputs[0], final_col.inputs["Factor"])
    tree.links.new(silver_flake.outputs["Result"], final_col.inputs["A"])
    tree.links.new(final_col.outputs["Result"], bsdf.inputs["Base Color"])

    # Metallic & roughness shift between metallic silver (0.88 / 0.23) and gloss black stripe (0.12 / 0.08)
    met_mix = tree.nodes.new("ShaderNodeMix")
    met_mix.data_type = "FLOAT"
    met_mix.location = (340, -40)
    met_mix.inputs["A"].default_value = 0.88
    met_mix.inputs["B"].default_value = 0.12
    tree.links.new(stripe_mask.outputs[0], met_mix.inputs["Factor"])
    tree.links.new(met_mix.outputs["Result"], bsdf.inputs["Metallic"])

    rough_mix = tree.nodes.new("ShaderNodeMix")
    rough_mix.data_type = "FLOAT"
    rough_mix.location = (340, -200)
    rough_mix.inputs["A"].default_value = 0.23
    rough_mix.inputs["B"].default_value = 0.08
    tree.links.new(stripe_mask.outputs[0], rough_mix.inputs["Factor"])
    tree.links.new(rough_mix.outputs["Result"], bsdf.inputs["Roughness"])
    mats["body_striped"] = mat

    # -------------------------------------------------------------------------
    # 3. Exposed 2x2 Twill Clear-Coated Carbon Fiber (Splitter, Skirts, Diffuser, Wing)
    # -------------------------------------------------------------------------
    mat, tree, bsdf, _ = _clear_and_get_tree("GT500_CarbonFiber_2x2Twill")
    _set_bsdf(
        bsdf,
        metallic=0.22,
        roughness=0.28,
        anisotropic=0.55,
        coat=1.0,
        coat_roughness=0.032,
        coat_ior=1.52,
    )
    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-700, 0)
    wave = tree.nodes.new("ShaderNodeTexWave")
    wave.location = (-450, 80)
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 260.0
    tree.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    checker = tree.nodes.new("ShaderNodeTexChecker")
    checker.location = (-450, -140)
    checker.inputs["Scale"].default_value = 520.0
    checker.inputs["Color1"].default_value = (0.005, 0.005, 0.006, 1.0)
    checker.inputs["Color2"].default_value = (0.018, 0.019, 0.022, 1.0)
    tree.links.new(tc.outputs["Object"], checker.inputs["Vector"])

    cf_col = tree.nodes.new("ShaderNodeMix")
    cf_col.data_type = "RGBA"
    cf_col.location = (-160, 60)
    cf_col.inputs["B"].default_value = (0.022, 0.023, 0.026, 1.0)
    tree.links.new(wave.outputs["Fac"], cf_col.inputs["Factor"])
    tree.links.new(checker.outputs["Color"], cf_col.inputs["A"])
    tree.links.new(cf_col.outputs["Result"], bsdf.inputs["Base Color"])
    tree.links.new(wave.outputs["Fac"], bsdf.inputs["Anisotropic Rotation"])

    cf_bump = tree.nodes.new("ShaderNodeBump")
    cf_bump.location = (180, -180)
    cf_bump.inputs["Strength"].default_value = 0.06
    cf_bump.inputs["Distance"].default_value = 0.0005
    tree.links.new(wave.outputs["Fac"], cf_bump.inputs["Height"])
    tree.links.new(cf_bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["carbon_fiber"] = mat

    # -------------------------------------------------------------------------
    # 4. Exterior Trim, Grille, Undertray, Seals & Metals
    # -------------------------------------------------------------------------
    mat, _, bsdf, _ = _clear_and_get_tree("GT500_GlossPianoBlack")
    _set_bsdf(
        bsdf,
        base_color=(0.009, 0.009, 0.011, 1.0),
        metallic=0.15,
        roughness=0.05,
        coat=1.0,
        coat_roughness=0.015,
    )
    mats["gloss_black"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_SatinBlackTrim")
    _set_bsdf(
        bsdf,
        base_color=(0.022, 0.023, 0.026, 1.0),
        metallic=0.10,
        roughness=0.38,
    )
    mats["satin_black"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_RubberSeal")
    _set_bsdf(
        bsdf,
        base_color=(0.016, 0.016, 0.018, 1.0),
        metallic=0.0,
        roughness=0.72,
    )
    mats["rubber_seal"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_RadiatorAluminum")
    _set_bsdf(
        bsdf,
        base_color=(0.48, 0.50, 0.53, 1.0),
        metallic=0.92,
        roughness=0.36,
        anisotropic=0.6,
    )
    mats["radiator_alu"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_ShelbyCobraChrome")
    _set_bsdf(
        bsdf,
        base_color=(0.68, 0.70, 0.73, 1.0),
        metallic=1.0,
        roughness=0.10,
    )
    mats["cobra_chrome"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_ExhaustTitanium")
    _set_bsdf(
        bsdf,
        base_color=(0.24, 0.25, 0.27, 1.0),
        metallic=0.96,
        roughness=0.18,
    )
    mats["exhaust_tip"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_ExhaustSootInner")
    _set_bsdf(
        bsdf,
        base_color=(0.008, 0.008, 0.009, 1.0),
        metallic=0.05,
        roughness=0.88,
    )
    mats["exhaust_inner"] = mat

    # -------------------------------------------------------------------------
    # 5. Wheels, Tires & Brembo Brakes
    # -------------------------------------------------------------------------
    mat, tree, bsdf, _ = _clear_and_get_tree("GT500_MichelinTireRubber")
    _set_bsdf(
        bsdf,
        base_color=(0.020, 0.020, 0.022, 1.0),
        metallic=0.0,
        roughness=0.60,
        specular=0.30,
    )
    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-500, 0)
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (-250, 0)
    noise.inputs["Scale"].default_value = 650.0
    noise.inputs["Detail"].default_value = 8.0
    tree.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    tbump = tree.nodes.new("ShaderNodeBump")
    tbump.location = (120, -140)
    tbump.inputs["Strength"].default_value = 0.05
    tbump.inputs["Distance"].default_value = 0.0005
    tree.links.new(noise.outputs["Fac"], tbump.inputs["Height"])
    tree.links.new(tbump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["tire_rubber"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_WheelForgedGunmetal")
    _set_bsdf(
        bsdf,
        base_color=(0.055, 0.058, 0.064, 1.0),
        metallic=0.92,
        roughness=0.20,
        coat=0.6,
        coat_roughness=0.05,
    )
    mats["wheel_forged"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_BrakeRotorIron")
    _set_bsdf(
        bsdf,
        base_color=(0.46, 0.47, 0.49, 1.0),
        metallic=0.96,
        roughness=0.26,
        anisotropic=0.82,
    )
    mats["brake_rotor"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_RotorHatAnodized")
    _set_bsdf(
        bsdf,
        base_color=(0.035, 0.036, 0.040, 1.0),
        metallic=0.85,
        roughness=0.30,
    )
    mats["rotor_hat"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_BremboPerformanceRed")
    _set_bsdf(
        bsdf,
        base_color=(0.68, 0.018, 0.018, 1.0),
        metallic=0.25,
        roughness=0.16,
        coat=1.0,
        coat_roughness=0.03,
    )
    mats["brembo_red"] = mat

    # -------------------------------------------------------------------------
    # 6. Automotive Glass & S650 Tri-Bar Lighting (True Thin-Wall Fresnel Optical Glass!)
    # -------------------------------------------------------------------------
    mat, tree, bsdf, out = _clear_and_get_tree("GT500_WindshieldGlass")
    _set_bsdf(
        bsdf,
        base_color=(0.62, 0.68, 0.67, 1.0),
        metallic=0.0,
        roughness=0.006,
        ior=1.52,
        transmission=1.0,
        thin_wall=True,
    )
    _add_transparent_shadow_pass(tree, bsdf, out, shadow_opacity=0.08)
    mats["windshield_glass"] = mat

    mat, tree, bsdf, out = _clear_and_get_tree("GT500_SideRearGlass")
    _set_bsdf(
        bsdf,
        base_color=(0.22, 0.25, 0.27, 1.0),
        metallic=0.0,
        roughness=0.006,
        ior=1.52,
        transmission=1.0,
        thin_wall=True,
    )
    _add_transparent_shadow_pass(tree, bsdf, out, shadow_opacity=0.14)
    mats["side_glass"] = mat

    mat, tree, bsdf, out = _clear_and_get_tree("GT500_HeadlightClearLens")
    _set_bsdf(
        bsdf,
        base_color=(0.96, 0.98, 1.0, 1.0),
        metallic=0.0,
        roughness=0.008,
        ior=1.58,
        transmission=0.97,
        thin_wall=True,
    )
    _add_transparent_shadow_pass(tree, bsdf, out, shadow_opacity=0.04)
    mats["headlight_lens"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_MirrorGlass")
    _set_bsdf(
        bsdf,
        base_color=(0.88, 0.91, 0.94, 1.0),
        metallic=1.0,
        roughness=0.01,
    )
    mats["mirror_glass"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_DRL_LED_White")
    _set_bsdf(
        bsdf,
        base_color=(0.95, 0.98, 1.0, 1.0),
        roughness=0.1,
        emission_color=(0.90, 0.96, 1.0, 1.0),
        emission_strength=16.0,
    )
    mats["led_white"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_ProjectorOpticLens")
    _set_bsdf(
        bsdf,
        base_color=(0.85, 0.92, 1.0, 1.0),
        roughness=0.02,
        ior=1.65,
        transmission=0.95,
        emission_color=(0.75, 0.88, 1.0, 1.0),
        emission_strength=4.5,
    )
    mats["projector_optic"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_Taillight_TriBar_Red")
    _set_bsdf(
        bsdf,
        base_color=(0.45, 0.01, 0.01, 1.0),
        roughness=0.06,
        ior=1.49,
        transmission=0.55,
        coat=1.0,
        coat_roughness=0.015,
        emission_color=(1.0, 0.022, 0.012, 1.0),
        emission_strength=13.0,
    )
    mats["led_tail_red"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_AmberSideMarker")
    _set_bsdf(
        bsdf,
        base_color=(0.85, 0.25, 0.01, 1.0),
        roughness=0.12,
        emission_color=(1.0, 0.30, 0.01, 1.0),
        emission_strength=4.0,
    )
    mats["led_amber"] = mat

    # -------------------------------------------------------------------------
    # 7. Detailed S650 Shelby Digital Cockpit Materials
    # -------------------------------------------------------------------------
    mat, tree, bsdf, _ = _clear_and_get_tree("GT500_InteriorLeatherCharcoal")
    _set_bsdf(
        bsdf,
        base_color=(0.015, 0.016, 0.019, 1.0),
        metallic=0.0,
        roughness=0.44,
        specular=0.35,
    )
    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-500, 0)
    lvor = tree.nodes.new("ShaderNodeTexVoronoi")
    lvor.location = (-250, 0)
    lvor.inputs["Scale"].default_value = 420.0
    tree.links.new(tc.outputs["Object"], lvor.inputs["Vector"])
    lbump = tree.nodes.new("ShaderNodeBump")
    lbump.location = (120, -140)
    lbump.inputs["Strength"].default_value = 0.045
    lbump.inputs["Distance"].default_value = 0.0006
    tree.links.new(lvor.outputs["Distance"], lbump.inputs["Height"])
    tree.links.new(lbump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["interior_leather"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_InteriorAlcantara")
    _set_bsdf(
        bsdf,
        base_color=(0.010, 0.011, 0.013, 1.0),
        metallic=0.0,
        roughness=0.82,
        sheen=0.22,
        sheen_roughness=0.55,
    )
    if "Sheen Tint" in bsdf.inputs:
        bsdf.inputs["Sheen Tint"].default_value = (0.08, 0.08, 0.10, 1.0)
    mats["interior_alcantara"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_InteriorMagnesiumTrim")
    _set_bsdf(
        bsdf,
        base_color=(0.11, 0.12, 0.14, 1.0),
        metallic=0.90,
        roughness=0.26,
    )
    mats["interior_magnesium"] = mat

    mat, _, bsdf, _ = _clear_and_get_tree("GT500_InteriorRedAccent")
    _set_bsdf(
        bsdf,
        base_color=(0.68, 0.018, 0.018, 1.0),
        metallic=0.1,
        roughness=0.32,
    )
    mats["interior_red"] = mat

    # S650 Curved Dual OLED Glass Display (Authentic Circular Dual Shelby Gauges + SYNC 4 Telemetry)
    mat, tree, bsdf, _ = _clear_and_get_tree("GT500_S650_CurvedOLED")
    _set_bsdf(
        bsdf,
        base_color=(0.004, 0.005, 0.009, 1.0),
        metallic=0.0,
        roughness=0.02,
        coat=1.0,
        coat_roughness=0.01,
        emission_strength=3.2,
    )
    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1100, 0)
    sep_uv = tree.nodes.new("ShaderNodeSeparateXYZ")
    sep_uv.location = (-880, 0)
    tree.links.new(tc.outputs["Generated"], sep_uv.inputs["Vector"])

    # Two circular gauge centers in Generated space: Tach at (0.82, 0.48) and Speedo at (0.63, 0.48)
    def make_ring_mask(cx_val, cy_val, radius_val, thick_val, y_loc):
        dx = tree.nodes.new("ShaderNodeMath")
        dx.operation = "SUBTRACT"
        dx.location = (-650, y_loc + 60)
        dx.inputs[1].default_value = cx_val
        tree.links.new(sep_uv.outputs["X"], dx.inputs[0])
        # Aspect ratio correction (~4.3:1 monolith width:height -> scale X by 2.4)
        dxs = tree.nodes.new("ShaderNodeMath")
        dxs.operation = "MULTIPLY"
        dxs.location = (-490, y_loc + 60)
        dxs.inputs[1].default_value = 2.4
        tree.links.new(dx.outputs[0], dxs.inputs[0])

        dy = tree.nodes.new("ShaderNodeMath")
        dy.operation = "SUBTRACT"
        dy.location = (-650, y_loc - 60)
        dy.inputs[1].default_value = cy_val
        tree.links.new(sep_uv.outputs["Z"], dy.inputs[0])

        x2 = tree.nodes.new("ShaderNodeMath")
        x2.operation = "MULTIPLY"
        x2.location = (-330, y_loc + 60)
        tree.links.new(dxs.outputs[0], x2.inputs[0])
        tree.links.new(dxs.outputs[0], x2.inputs[1])

        y2 = tree.nodes.new("ShaderNodeMath")
        y2.operation = "MULTIPLY"
        y2.location = (-330, y_loc - 60)
        tree.links.new(dy.outputs[0], y2.inputs[0])
        tree.links.new(dy.outputs[0], y2.inputs[1])

        r2 = tree.nodes.new("ShaderNodeMath")
        r2.operation = "ADD"
        r2.location = (-180, y_loc)
        tree.links.new(x2.outputs[0], r2.inputs[0])
        tree.links.new(y2.outputs[0], r2.inputs[1])

        rad = tree.nodes.new("ShaderNodeMath")
        rad.operation = "SQRT"
        rad.location = (-40, y_loc)
        tree.links.new(r2.outputs[0], rad.inputs[0])

        diff = tree.nodes.new("ShaderNodeMath")
        diff.operation = "SUBTRACT"
        diff.location = (100, y_loc)
        diff.inputs[1].default_value = radius_val
        tree.links.new(rad.outputs[0], diff.inputs[0])

        adiff = tree.nodes.new("ShaderNodeMath")
        adiff.operation = "ABSOLUTE"
        adiff.location = (230, y_loc)
        tree.links.new(diff.outputs[0], adiff.inputs[0])

        ring = tree.nodes.new("ShaderNodeMath")
        ring.operation = "LESS_THAN"
        ring.location = (360, y_loc)
        ring.inputs[1].default_value = thick_val
        tree.links.new(adiff.outputs[0], ring.inputs[0])
        return ring

    tach_ring = make_ring_mask(0.83, 0.50, 0.30, 0.038, 220)
    spd_ring = make_ring_mask(0.62, 0.50, 0.30, 0.038, -40)
    sync_dial = make_ring_mask(0.24, 0.52, 0.24, 0.028, -300)

    or1 = tree.nodes.new("ShaderNodeMath")
    or1.operation = "MAXIMUM"
    or1.location = (500, 120)
    tree.links.new(tach_ring.outputs[0], or1.inputs[0])
    tree.links.new(spd_ring.outputs[0], or1.inputs[1])

    or2 = tree.nodes.new("ShaderNodeMath")
    or2.operation = "MAXIMUM"
    or2.location = (620, 40)
    tree.links.new(or1.outputs[0], or2.inputs[0])
    tree.links.new(sync_dial.outputs[0], or2.inputs[1])

    ui_mix = tree.nodes.new("ShaderNodeMix")
    ui_mix.data_type = "RGBA"
    ui_mix.location = (380, -320)
    ui_mix.inputs["A"].default_value = (0.005, 0.008, 0.018, 1.0)
    ui_mix.inputs["B"].default_value = (0.98, 0.22, 0.03, 1.0)  # Shelby Track-Mode Red-Orange OLED gauges!
    tree.links.new(or2.outputs[0], ui_mix.inputs["Factor"])
    tree.links.new(ui_mix.outputs["Result"], bsdf.inputs["Emission Color"])
    mats["interior_oled"] = mat

    return mats
