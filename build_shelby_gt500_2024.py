"""Master Blender 5.3+ Build, Audit & Cycles Render Script for 2024 Ford Mustang Shelby GT500 (Hycade S650 Widebody)."""

import os
import sys
import json
import bpy

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from shelby_gt500_hycade_2024.specs import SPEC
from shelby_gt500_hycade_2024.geom_utils import ensure_collection
from shelby_gt500_hycade_2024.materials import build_all_materials
from shelby_gt500_hycade_2024.body_panels import build_body_panels
from shelby_gt500_hycade_2024.aero_and_fascias import build_aero_and_fascias
from shelby_gt500_hycade_2024.lighting_and_glass import build_lighting_and_glass
from shelby_gt500_hycade_2024.wheels_and_brakes import build_wheels_and_brakes
from shelby_gt500_hycade_2024.interior_cockpit import build_interior_cockpit
from shelby_gt500_hycade_2024.studio_and_audit import (
    setup_automotive_studio,
    run_geometric_audit,
    render_verification_views,
)


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)
    for lgt in list(bpy.data.lights):
        bpy.data.lights.remove(lgt)


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    blend_path = os.path.join(out_dir, "Ford_Mustang_Shelby_GT500_2024_Hycade.blend")
    audit_path = os.path.join(out_dir, "geometric_audit_report.json")
    renders_dir = os.path.join(out_dir, "renders")

    clear_scene()

    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    root_col = ensure_collection("Shelby_GT500_Hycade_2024")
    vehicle_col = ensure_collection("Vehicle_Assembly", root_col)

    mats = build_all_materials()
    build_body_panels(vehicle_col, SPEC, mats)
    build_aero_and_fascias(vehicle_col, SPEC, mats)
    build_lighting_and_glass(vehicle_col, SPEC, mats)
    build_wheels_and_brakes(vehicle_col, SPEC, mats)
    build_interior_cockpit(vehicle_col, SPEC, mats)

    cameras = setup_automotive_studio(root_col)

    # Save master .blend file
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[GT500] Saved .blend -> {blend_path}")

    # Optional glTF 2.0 (.glb) export of the vehicle assembly (excluding studio floor)
    if "--export-glb" in sys.argv:
        glb_path = os.path.join(out_dir, "Ford_Mustang_Shelby_GT500_2024_Hycade.glb")
        bpy.ops.object.select_all(action="DESELECT")
        def select_col(c):
            for o in c.objects:
                if o.type == "MESH":
                    o.select_set(True)
            for ch in c.children:
                select_col(ch)
        select_col(vehicle_col)
        bpy.ops.export_scene.gltf(
            filepath=glb_path,
            export_format="GLB",
            use_selection=True,
            export_apply=True,
        )
        print(f"[GT500] Exported .glb -> {glb_path}")

    # Run dimensional & topology audit
    report = run_geometric_audit(vehicle_col, report_path=audit_path)
    summary = {k: v for k, v in report.items() if k != "objects"}
    print("[GT500] GEOMETRIC AUDIT SUMMARY:")
    print(json.dumps(summary, indent=2))

    # Render all 8 verification camera views unless --no-render passed
    if "--no-render" not in sys.argv:
        res_x = 1280 if "--fast" in sys.argv else 1600
        res_y = 800 if "--fast" in sys.argv else 1000
        samples = 48 if "--fast" in sys.argv else 80
        rendered = render_verification_views(
            cameras,
            renders_dir,
            res_x=res_x,
            res_y=res_y,
            samples=samples,
        )
        print(f"[GT500] Rendered {len(rendered)} verification views -> {renders_dir}")


if __name__ == "__main__":
    main()
