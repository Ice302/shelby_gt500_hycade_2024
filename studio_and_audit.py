"""Automotive Cycles studio lighting, 8-angle camera rig, clay mode, and geometric audit."""

import json
import math
import os
import bpy
from mathutils import Vector


def _point_camera_at(cam_obj: bpy.types.Object, target: Vector):
    direction = target - cam_obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()


def setup_automotive_studio(root_col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Build automotive reflection studio softboxes, cyclorama floor, Cycles Metal GPU & 8 cameras."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"

    # Enable Apple Metal GPU raytracing if available
    try:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        avail_types = [x[0] for x in cprefs.get_device_types(bpy.context)]
        if "METAL" in avail_types:
            cprefs.compute_device_type = "METAL"
            cprefs.get_devices()
            for dev in cprefs.devices:
                dev.use = (dev.type == "METAL")
            scene.cycles.device = "GPU"
        else:
            scene.cycles.device = "CPU"
    except Exception:
        scene.cycles.device = "CPU"

    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8

    # AgX / Filmic high-contrast automotive color management
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0

    # World dark studio gradient environment
    world = bpy.data.worlds.get("GT500_StudioWorld") or bpy.data.worlds.new("GT500_StudioWorld")
    scene.world = world
    if hasattr(world, "use_nodes") and not world.use_nodes:
        world.use_nodes = True
    wtree = world.node_tree
    wtree.nodes.clear()
    wout = wtree.nodes.new("ShaderNodeOutputWorld")
    bg = wtree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.018, 0.020, 0.025, 1.0)
    bg.inputs["Strength"].default_value = 0.85
    wtree.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    studio_col = bpy.data.collections.get("Studio_And_Cameras")
    if studio_col is None:
        studio_col = bpy.data.collections.new("Studio_And_Cameras")
        root_col.children.link(studio_col)

    # Studio dark satin reflective floor plane at Z = 0.0
    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Studio_Cyclorama_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    studio_col.objects.link(floor)

    fmat = bpy.data.materials.new("GT500_StudioFloorMat")
    if hasattr(fmat, "use_nodes") and not fmat.use_nodes:
        fmat.use_nodes = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.020, 0.022, 0.026, 1.0)
    fbsdf.inputs["Metallic"].default_value = 0.15
    fbsdf.inputs["Roughness"].default_value = 0.22
    if "Specular IOR Level" in fbsdf.inputs:
        fbsdf.inputs["Specular IOR Level"].default_value = 0.45
    floor.data.materials.append(fmat)

    def add_area_light(name, loc, target, energy, size_x, size_y, color=(1.0, 0.99, 0.98)):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.shape = "RECTANGLE"
        ldata.size = size_x
        ldata.size_y = size_y
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = Vector(loc)
        lobj.visible_camera = False
        if name in ("Light_Front_Fill", "Light_Rear_Fill", "Light_Cockpit_Fill"):
            lobj.visible_transmission = False
        studio_col.objects.link(lobj)
        _point_camera_at(lobj, Vector(target))
        return lobj

    # Physically calibrated Blender Cycles studio softbox wattages (zero overexposure, rich metallic contrast!)
    add_area_light("Light_Overhead_Ribbon", (0.0, 0.0, 4.4), (0.0, 0.0, 0.8), 260.0, 2.2, 7.6)
    add_area_light("Light_SideStrip_Left", (-3.8, -0.2, 1.25), (0.0, 0.0, 0.62), 115.0, 6.2, 0.95, (0.94, 0.97, 1.0))
    add_area_light("Light_SideStrip_Right", (3.8, -0.2, 1.25), (0.0, 0.0, 0.62), 115.0, 6.2, 0.95, (1.0, 0.98, 0.95))
    add_area_light("Light_Front_Fill", (0.0, -4.8, 1.05), (0.0, -2.1, 0.55), 85.0, 2.8, 1.1)
    add_area_light("Light_Rear_Fill", (0.0, 5.0, 1.15), (0.0, 2.1, 0.65), 85.0, 2.8, 1.1)
    add_area_light("Light_Cockpit_Fill", (0.0, -0.12, 1.24), (0.15, -0.45, 0.78), 18.0, 0.65, 0.55)

    # -------------------------------------------------------------------------
    # 8 Calibrated Verification Cameras
    # Convention: X = right (+), left (-); Y = front (-), rear (+); Z = up (+), ground = 0
    # -------------------------------------------------------------------------
    cameras: dict[str, bpy.types.Object] = {}

    def make_cam(name, loc, target, lens=55.0, ortho_scale=None):
        cdata = bpy.data.cameras.new(name)
        if ortho_scale is not None:
            cdata.type = "ORTHO"
            cdata.ortho_scale = ortho_scale
        else:
            cdata.type = "PERSP"
            cdata.lens = lens
        cdata.clip_start = 0.03
        cdata.clip_end = 100.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = Vector(loc)
        studio_col.objects.link(cobj)
        _point_camera_at(cobj, Vector(target))
        cameras[name] = cobj
        return cobj

    make_cam("cam_hero_front_34", (-4.15, -4.95, 1.26), (0.0, -0.05, 0.58), lens=42.0)
    make_cam("cam_hero_rear_34", (-4.25, 5.05, 1.32), (0.0, 0.08, 0.64), lens=42.0)
    make_cam("cam_ortho_side", (-5.5, 0.02, 0.69), (0.0, 0.02, 0.69), ortho_scale=5.45)
    make_cam("cam_ortho_front", (0.0, -5.5, 0.72), (0.0, 0.0, 0.72), ortho_scale=2.55)
    make_cam("cam_ortho_rear", (0.0, 5.5, 0.74), (0.0, 0.0, 0.74), ortho_scale=2.55)
    make_cam("cam_ortho_top", (0.0, 0.02, 6.0), (0.0, 0.02, 0.6), ortho_scale=5.45)
    cameras["cam_ortho_top"].rotation_euler = (0.0, 0.0, -math.pi / 2.0)

    # Full front wheel + 420mm 6-piston Brembo + Michelin tread + widebody fender blister & carbon extractor fins
    make_cam("cam_macro_wheel_brembo", (-2.28, -1.82, 0.44), (-0.82, -1.36, 0.36), lens=50.0)

    # True-LHD (+X Driver) cockpit view between Recaro headrests looking forward at Shelby wheel, curved OLED & drift brake
    make_cam("cam_interior_cockpit", (0.10, 0.24, 1.04), (0.18, -0.54, 0.77), lens=20.0)

    scene.camera = cameras["cam_hero_front_34"]
    return cameras


def run_geometric_audit(vehicle_col: bpy.types.Collection, report_path: str | None = None) -> dict:
    """Evaluate final modifier-applied mesh bounding boxes, polycounts, material coverage & sanity."""
    depsgraph = bpy.context.evaluated_depsgraph_get()

    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    body_min_x, body_max_x = 1e9, -1e9

    total_verts = 0
    total_faces = 0
    empty_meshes = []
    unassigned_materials = []
    nan_objects = []
    object_summaries = []

    def gather_objects(col):
        objs = list(col.objects)
        for child in col.children:
            objs.extend(gather_objects(child))
        return objs

    all_objs = gather_objects(vehicle_col)
    seen = set()
    for obj in all_objs:
        if obj.name in seen or obj.type != "MESH":
            continue
        seen.add(obj.name)

        eval_obj = obj.evaluated_get(depsgraph)
        emesh = eval_obj.to_mesh()
        vcount = len(emesh.vertices)
        fcount = len(emesh.polygons)
        total_verts += vcount
        total_faces += fcount

        if vcount == 0 or fcount == 0:
            empty_meshes.append(obj.name)
        if len(obj.data.materials) == 0 or obj.data.materials[0] is None:
            unassigned_materials.append(obj.name)

        mw = eval_obj.matrix_world
        has_nan = False
        omin = Vector((1e9, 1e9, 1e9))
        omax = Vector((-1e9, -1e9, -1e9))
        for v in emesh.vertices:
            co = mw @ v.co
            if any(math.isnan(c) or math.isinf(c) for c in co):
                has_nan = True
                break
            omin.x = min(omin.x, co.x)
            omin.y = min(omin.y, co.y)
            omin.z = min(omin.z, co.z)
            omax.x = max(omax.x, co.x)
            omax.y = max(omax.y, co.y)
            omax.z = max(omax.z, co.z)

        if has_nan:
            nan_objects.append(obj.name)
        elif vcount > 0:
            min_v.x = min(min_v.x, omin.x)
            min_v.y = min(min_v.y, omin.y)
            min_v.z = min(min_v.z, omin.z)
            max_v.x = max(max_v.x, omax.x)
            max_v.y = max(max_v.y, omax.y)
            max_v.z = max(max_v.z, omax.z)
            if "Mirror" not in obj.name and "SideMirror" not in obj.name:
                body_min_x = min(body_min_x, omin.x)
                body_max_x = max(body_max_x, omax.x)

        object_summaries.append(
            {
                "name": obj.name,
                "verts": vcount,
                "faces": fcount,
                "bbox_min": [round(omin.x, 4), round(omin.y, 4), round(omin.z, 4)],
                "bbox_max": [round(omax.x, 4), round(omax.y, 4), round(omax.z, 4)],
            }
        )
        eval_obj.to_mesh_clear()

    report = {
        "object_count": len(seen),
        "total_evaluated_vertices": total_verts,
        "total_evaluated_polygons": total_faces,
        "overall_length_m": round(max_v.y - min_v.y, 4),
        "overall_width_incl_mirrors_m": round(max_v.x - min_v.x, 4),
        "overall_width_excl_mirrors_m": round(body_max_x - body_min_x, 4),
        "overall_height_m": round(max_v.z - min_v.z, 4),
        "lowest_z_m": round(min_v.z, 4),
        "bbox_min_m": [round(min_v.x, 4), round(min_v.y, 4), round(min_v.z, 4)],
        "bbox_max_m": [round(max_v.x, 4), round(max_v.y, 4), round(max_v.z, 4)],
        "empty_meshes": empty_meshes,
        "unassigned_materials": unassigned_materials,
        "nan_objects": nan_objects,
        "objects": object_summaries,
    }
    if report_path:
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    return report


def render_verification_views(
    cameras: dict[str, bpy.types.Object],
    out_dir: str,
    view_names: list[str] | None = None,
    res_x: int = 1440,
    res_y: int = 900,
    samples: int = 80,
):
    """Render selected camera views to PNG files for visual verification."""
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.samples = samples

    targets = view_names if view_names is not None else list(cameras.keys())
    rendered = []
    for vname in targets:
        cam = cameras.get(vname)
        if cam is None:
            continue
        scene.camera = cam
        out_path = os.path.join(out_dir, f"{vname}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        rendered.append(out_path)
    return rendered
