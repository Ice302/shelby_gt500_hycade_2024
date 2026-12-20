# 2024 Ford Mustang Shelby GT500 (Hycade S650 Widebody Road-Legal Concept) — Blender 5.3+ Project

Parametric, millimeter-calibrated Blender (`bpy` / `bmesh`) Class-A subdivision surfacing and Cycles shader build of the **2024 Ford Mustang Shelby GT500 (Hycade S650 Widebody Road-Legal Concept)**.

## Output Assets
- `Ford_Mustang_Shelby_GT500_2024_Hycade.blend` — Complete native Blender 5.3+ scene (`1 unit = 1.000 m`) with live `Mirror`, `Solidify`, `Subdivision Surface`, `Bevel`, and `Weighted Normal` stacks, 25 procedural Cycles shaders, automotive softbox reflection studio, and 8 calibrated cameras.
- `Ford_Mustang_Shelby_GT500_2024_Hycade.glb` — Modifier-applied glTF 2.0 binary (`150,342` vertices / `144,753` polygons across `95` separated components) for instant real-time 3D WebGL / viewport inspection.
- `renders/` — 8-angle `1600×1000` Cycles Metal GPU showcase & orthographic blueprint verification renders.
- `geometric_audit_report.json` — Automated evaluated bounding-box, vertex/polygon, manifold, and material coverage audit.

## Verified Millimeter Envelope
| Metric | Blueprint Target | Evaluated `.blend` | Deviation |
| :--- | :---: | :---: | :---: |
| Wheelbase | `2,720.0 mm` | `2,720.0 mm` | `0.0 mm` |
| Widebody Width (excl. mirrors) | `2,088.0 mm` | `2,088.0 mm` | `0.0 mm` |
| Overall Width (incl. aero mirrors) | `2,090.0 mm` | `2,090.0 mm` | `0.0 mm` |
| Wing Peak Height (`Z_max`) | `1,385.0 mm` | `1,384.8 mm` | `-0.2 mm` |
| Overall Length (Splitter to Gurney) | `4,936.0 mm` | `4,934.7 mm` | `-1.3 mm` |

## Rebuilding or Customizing via CLI
```bash
# Rebuild .blend + .glb + run geometric audit without rendering:
/opt/homebrew/bin/blender --background --python build_shelby_gt500_2024.py -- --no-render --export-glb

# Rebuild + fast 1280x800 Cycles Metal GPU render pass:
/opt/homebrew/bin/blender --background --python build_shelby_gt500_2024.py -- --fast

# Full 1600x1000 showcase Cycles render pass + .glb export:
/opt/homebrew/bin/blender --background --python build_shelby_gt500_2024.py -- --export-glb
```
