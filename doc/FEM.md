# Structural analysis in BookStand Studio

## Run and inspect

1. Edit the design and wait for its preview. Select **FEM**, choose the load, material, support and mesh settings, then click **Run FEM**. The design is locked during a solve. The camera remains interactive. **Cancel** terminates the worker and its active solver.
2. Select **Current FEM / Grip** or **Current FEM / Slide** above the viewport. The selector also lists reference meshes, labelled separately. Switch between stress in MPa and displacement magnitude in mm. Each field uses its own colour range.
3. Right-click a surface to read the nearest vertex of the picked triangle. The coordinates refer to the unloaded mesh. **Peak** selects the largest boundary value of the active field. Rotate the model to see points on hidden faces.
4. **Deform** displays the undeformed coordinates plus the displacement vector times a factor. Use 0× for the original shape or 1× for actual calculated motion. Exaggeration changes only the display. The numeric readouts remain unscaled.
5. **Run folder** opens the local directory with the design, settings, solver decks, logs, boundary PLYs and report. **Load run** accepts a report matching the current design and restores its analysis settings. To inspect another design, open its design.json first. Changing design or analysis settings clears current results in the window. Prior files remain available. **PLY** can also load an individual file as a reference.

## Reproduction

The Python environment includes Gmsh. Install the external CalculiX solver separately. The worker checks CCX, then .venv/ccx/bin/ccx, then ccx on PATH. The configured Mac uses CalculiX 2.24 copied with its runtime libraries into the ignored virtual environment. Recreating that environment requires restoring the solver or setting CCX.

A run stores the exact parameters as design.json and settings.json. To repeat a job, copy both files to a fresh directory, then run the worker from the project root. For example, with a prepared runs/replay directory, use

```sh
.venv/bin/python -m bookstand.fem runs/replay
```

The worker writes files into that directory. The GUI creates a unique folder for each run. Logs and input decks persist. The temporary FRD and solver scratch files are discarded. Every case has a 30-minute solver timeout. The numerical and display tests are separate.

```sh
.venv/bin/python -m unittest -v
.venv/bin/python -m tests.fem_gui
```

## Model and interpretation

Gmsh meshes the developed panels and holes of the active design. Quadratic triangles are extruded into one or two layers of 15-node solid wedges using the print profile, thickness, rounding, lip rise and crown deformation. The nominal mesh size is an upper target, with local refinement near folds. The inlay is modelled as continuous material. Changing the colour interface alone has no structural effect. The curved free-end caps and local details are approximated.

Book mass times 9.81 is resolved along the two perpendicular bearing normals. Forces are distributed by developed area to midplane corner nodes on a 20 mm shelf strip and an upper backrest patch 75–155 mm from the lower bend. The contact width is centred and limited to 130 mm. The front foot restrains X and Y, with a single Z anchor. The rear restrains Y in both cases and X for grip. X points rearward, Y upward and Z across the stand. Each case must balance the applied force before publication.

**Book** above the design preview draws these load areas in orange on the visible surface, from the same definition the solid model uses. The solver selects whole triangles, so its edges can differ by up to one element. The 240 × 170 × 30 mm book is an illustration. Its section follows experiment 06, its page width is an estimate, and neither its size nor the mass setting changes the areas.

The stress field is von Mises stress from recovered nodal tensors. P99 uses boundary area weights. Peaks are boundary maxima and depend on mesh resolution. PLY properties are quality and von_mises_MPa, displacement_mm, and displacement components ux, uy, uz in mm. Surface triangles include midside nodes. The two support cases idealize contact. The linear isotropic model omits changing contact, friction limits, large rotations, buckling, creep and printed layer anisotropy. Interpret the results as comparisons, especially for large motion. They are not a load rating.

## Experiment 18 reference run

Default geometry, 1 kg book, E = 2500 MPa, Poisson ratio 0.35. Local results are under runs/default-fem. The two-layer model has 269,067 nodes and 66,260 elements.

| Mesh and support | Peak MPa | P99 MPa | Peak mm |
|---|---:|---:|---:|
| 3.2 mm, one layer, grip | 2.222 | 1.065 | 0.560 |
| 3.2 mm, one layer, slide | 2.147 | 1.151 | 3.883 |
| 2.5 mm, two layers, grip | 2.241 | 0.993 | 0.555 |
| 2.5 mm, two layers, slide | 2.165 | 1.093 | 3.839 |

Both refined solutions locate peak stress at approximately (53.46, 16.28, 48.90) mm. Front and rear vertical reactions are about 8.426 N and 1.384 N. The quick and refined settings change both mesh size and layer count. This comparison alone does not establish convergence.

Replaying the historical experiment 07 grip deck with the new field reader reproduced all 159,047 archived boundary values within 0.000001 MPa and 0.000001 mm. This checks the solver and postprocessing against that deck. The current generator was separately checked on the default design and a modified 176-opening design at 1.5 kg.
