# 09 · Rounded rib sections

[Printable STL](exports/rounded.stl) · [Four-copy layout](batch.scad) · [Profile generator](smooth.py)

![Upright view](exports/display.png)

The print is oriented sideways like 08. The 42 openings have rounded rims on both faces. The print footprint is 116.7 × 183.1 mm, with 150 mm print height. The OpenSCAD layout references the single STL and repeats the previous offsets. Inspect the opening roofs in the slicer before printing a batch.

![Sections cut from the exported STL](exports/sections.png)

## Geometry

The generator samples a right-angle cross-section every 0.125 mm and applies 64 synchronous Laplacian steps with neighbour weights 0.25, 0.5 and 0.25. It maps that profile along both sides of each hole, scaling down on thin walls and tapering off within 1.65 mm of the rim. This local approach preserves the sites, shelf, outer edges and feet. The surface mesh uses extra refinement near openings. There is no global smoothing pass. The original profile and the rounded variant use the same print tessellation for comparing material. Their solid PLA equivalents are 110.54 and 108.46 g. Slicer consumption can differ.

## Matched CalculiX comparison

Both variants use the [08 design](../08-stress-lloyd/README.md), two quadratic wedges through the thickness, identical midplane forces and the same 1 kg book cases. The solid model omits end caps as in 08. It samples the smoothing profile at FEM nodes, so small radii are approximated more coarsely than the print mesh.

| Mesh and section | Grip peak MPa | Grip motion mm | Sliding peak MPa | Sliding motion mm |
|---|---:|---:|---:|---:|
| 2.5 mm sharp | 1.053 | 0.357 | 1.249 | 4.666 |
| 2.5 mm rounded | 0.997 | 0.370 | 1.255 | 4.954 |
| 1.8 mm sharp | 1.005 | 0.357 | 1.249 | 4.683 |
| 1.8 mm rounded | 1.014 | 0.370 | 1.257 | 4.967 |

Motion is maximum midplane displacement. Peak is recovered boundary von Mises stress. The coarse gripping peak reduction disappears with refinement. The fine area-weighted 99th percentile rises from 0.679 to 0.711 MPa with grip and 0.864 to 0.912 MPa with sliding. Removing material from the outer fibres reduces bending stiffness. The exact local peak is mesh-sensitive. There is no demonstrated strength increase. Neither print nor material behaviour has been physically tested.

| Boundary PLY | Grip | Rear slides |
|---|---|---|
| Rounded | [Grip](meshes/fine_round_grip.ply) | [Slide](meshes/fine_round_slide.ply) |
| Sharp control | [Grip](meshes/fine_sharp_grip.ply) | [Slide](meshes/fine_sharp_slide.ply) |

PLY quality and von_mises_MPa are per-vertex MPa. Displacement is in mm. Color spans 0–2 MPa. Checks include balanced reactions, closed oriented edges and read-back of PLY fields.

Run in this directory alongside 07 and 08 using the same Python environment. Set CCX to the CalculiX executable. Run python3 print_mesh.py and python3 sections.py for geometry and sections. To rerun both fine cases use python3 smooth.py 1.8 0 fine_sharp and python3 smooth.py 1.8 1 fine_round. Use mesh size 2.5 and tags sharp and rounded for the coarser pair. Blender runs render.py for the preview.
