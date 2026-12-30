# Current desktop prototype

## Geometry

The package runs from the project root. It reads the shared SVG and archived PLY data but never imports the experimental scripts. The application opens experiment 18 with a deterministic seed. Lengths are in mm. Print Z runs across the stand. Upright Y is vertical in use.

| Module | Responsibility |
|---|---|
| project | Parameter names, units, bounds, defaults and JSON version 1 |
| profile | Right-angle shelf, tangent bends, reference thickness ramp, crown and lip deformation |
| pattern | Staggered Voronoi sites on the curved outline, Lloyd relaxation, local mirroring, Gaussian curve smoothing and conditional parabolic caps |
| surface | Gmsh triangulation, two-sided extrusion and Laplacian rib profiles |
| inlay | SVG letter, concentric copyleft symbol and complementary print volumes |
| engine, worker, package | Geometry orchestration, metrics, topology checks, bridge checks and STL or 3MF writing |
| book | Illustrative book and the FEM load areas cut from the displayed surface |
| viewer, window | PyVista camera and fields, PySide6 controls, process lifecycle and file dialogs |

The 16 controls vary the profile, lattice and finish of experiment 18. Panel thickness scales the reference ramp with a transition at the feet. Rim rounding scales the displacement from the 64-pass kernel. Roof target controls the correction of planar cells before rounding. Export checks connected downward patches shallower than 45° on the final outer surface against 8 mm. This is a geometric warning, not a hard optimization constraint. The logo colour is represented by a separate solid sharing the body's interface. Single-material STL uses the continuous exterior.

## Jobs and checks

The window debounces edits for 280 ms. A QProcess starts a fresh worker with a parameter snapshot. New edits cancel stale preview jobs. Exports lock geometry controls and copy a completed file to the destination using a temporary sibling and replace. The rough viewport and the full model use the same site generation. The preview coarsens the perimeter and uses four intervals around the rim. Export uses quadratic surface refinement and sixteen intervals. The preview mass is indicative. Solid PLA uses 1.24 g/cm³.

Experiment 18 reference values are 280 openings, 114.924 g, 116.71 × 183.14 × 150 mm and 7.01 / 7.09 mm maximum projected roof spans. Inspect new parameter combinations in the slicer. Directed-edge, Euler and volume checks do not exclude every self-intersection. Batch layout and physical validation remain outside this prototype.

A worker can also be run from the root using a scratch directory with a project saved as design.json. Each run replaces its output files within that directory.

```sh
.venv/bin/python -m bookstand.worker outputs preview
.venv/bin/python -m bookstand.worker outputs 3mf
.venv/bin/python -m bookstand.worker outputs stl
```

## Current design analysis

The [FEM guide](FEM.md) explains the Gmsh solid model, the CalculiX worker, interactive controls and numerical comparisons. The solid model shares profile, pattern, rim and lip geometry code with the printable mesh.

## Structural references

![Archived experiment 14 with fixed rear foot](field.png)

The FEM selector reads experiment 13 and 14 boundary meshes from Experiments/14-graded/meshes. The reference mesh temporarily replaces the design in the viewport. The parameter panel remains associated with the editable design. Editing returns to preview. Imported triangular PLYs must have von_mises_MPa or quality in MPa. Optional displacement_mm stores the displacement magnitude. Files with ux, uy and uz also support deformation inspection.
