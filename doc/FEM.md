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

In settings.json, book holds the size of a real book. It is null for the generic load, and runs saved without it use the generic load. The worker writes files into that directory. The GUI creates a unique folder for each run. Logs and input decks persist. The temporary FRD and solver scratch files are discarded. Every case has a 30-minute solver timeout. The numerical and display tests are separate.

```sh
.venv/bin/python -m unittest -v
.venv/bin/python -m tests.fem_gui
```

## Model and interpretation

Gmsh meshes the developed panels and holes of the active design. Quadratic triangles are extruded into one or two layers of 15-node solid wedges using the print profile, thickness, rounding, lip rise and crown deformation. Openings may cross a fold, which stays a mesh line. The nominal mesh size is an upper target, with local refinement near folds. The inlay is modelled as continuous material. Changing the colour interface alone has no structural effect. The curved free-end caps and local details are approximated.

The load is either a real book or the generic load of the earlier experiments, which stays the default.

For the **generic load**, book mass times 9.81 is resolved along the two perpendicular bearing normals. Forces are distributed by developed area to midplane corner nodes on a 20 mm shelf strip and an upper backrest patch 75–155 mm from the lower bend. The contact width is centred and limited to 130 mm. When the straight back is shorter than 160 mm, the patch and the illustrated book shrink in proportion, because a 240 mm book would tip over the top. A crown drop above 27 mm trims the patch where the back ends and leaves the rest in place. With an open shelf the load on the strip is adjusted linearly to stay centred, because an even load would follow the remaining material towards the bend. For a **real book**, chosen under **Book** or entered as width, height, thickness and mass:

- The book is closed, rigid, upright and centred, with its weight at the middle of its volume. Friction is ignored, so the shelf carries W cos(tilt) and the back W sin(tilt).
- It touches the flat shelf and the flat back wherever its faces cover them, outside the two folds and below the crown. A book wider or taller than the stand sticks out and loads only what is behind it.
- On each surface the pressure varies linearly and is never negative. It is set on the finished node positions so that the total force and moments equal those of the weight at the centre of the book. A book whose centre faces the middle of the back presses evenly. A tall one presses more towards the top, and beyond a point not at all at the bottom. **See-through** leaves that part blue.
- Without friction the moments do not fix a single answer: both centres of pressure can shift together. The model puts them opposite the centre of the book, and moves them only when the stand does not reach there, as for a very thin book or a short back. A real book can lean more on its top or bottom edge, and a stand that bends changes the pressure. Neither is modelled.
- A book too thick for the space behind the lip, or one that would tip over the back or off the shelf, is refused with an explanation.

The front foot restrains X and Y, with a single Z anchor. The rear restrains Y in both cases and X for grip. X points rearward, Y upward and Z across the stand. Each case must balance the applied force before publication. The feet can pull on the table in this model, so the panel warns when the rear foot would lift and the stand tip forward. This happens around 120 mm height with 7° tilt. The weight of the stand is not included.

Where rim rounding folds a small wedge, which happens with deep crowns, it is faded locally until every integration point has a positive volume.

**Book** above the design preview draws these load areas in orange on the visible surface, from the same definition the solid model uses. The solver selects whole triangles, so its edges can differ by up to one element. The 240 × 170 × 30 mm book is an illustration, shorter on short stands. Its section follows experiment 06, its page width is an estimate, and neither its size nor the mass setting changes the areas. A real book is drawn solid with its cover, and **See-through** shows the areas behind it.

The stress field is von Mises stress from recovered nodal tensors. P99 uses boundary area weights. Peaks are boundary maxima and depend on mesh resolution. PLY properties are quality and von_mises_MPa, displacement_mm, and displacement components ux, uy, uz in mm. Surface triangles include midside nodes. The two support cases idealize contact. The linear isotropic model omits changing contact, friction limits, large rotations, buckling, creep and printed layer anisotropy. Interpret the results as comparisons, especially for large motion. They are not a load rating.

## Light stand

The default from project version 6 to 8, now without the [side ribs](#side-ribs) of the default. Its walls were found by redistributing thickness for the least weight. The strain energy in 83 strips along the sheet predicts how movement changes with thickness, as its inverse cube, and surface stress as its inverse square. A constrained minimization changes 30 thickness values, the solid model is solved again, and this repeats until the prediction holds. The limits were:

- movement at most 1.5 times that of experiment 18, for each book, gripping and sliding;
- peak stress at most that of experiment 18, for each book, on the quick mesh;
- walls of at least 1.65 mm, as in experiment 18, and thickness changes of at most 0.07 mm per mm outside the lower bend.

The books were a 170 × 240 × 30 mm one of 1 kg, L'arte del fumetto, Le guerre di Lucas and Gente di Piombino. The profile fits 160 mm height with both openings. Check other sizes with **Run FEM**.

| Step, printed weight at the same limits | 183 mm high | 160 mm high |
|---|---:|---:|
| Walls redistributed | 100 g | 92 g |
| Openings in shelf and crown, walls redistributed again | 93 g | 84 g |

Quick settings unless noted, CalculiX 2.21 on Linux with one thread.

| Load | Grip peak MPa | Grip mm | Slide peak MPa | Slide mm |
|---|---:|---:|---:|---:|
| Generic, 1 kg | 2.02 | 0.66 | 1.99 | 3.72 |
| Generic, 2.5 mm mesh, 2 layers | 2.05 | 0.65 | 2.02 | 3.72 |
| Ghost in the Shell | 0.52 | 0.19 | 1.13 | 2.93 |
| L'arte del fumetto | 2.68 | 1.25 | 2.64 | 4.15 |
| Allegro ma non troppo | 0.17 | 0.08 | 0.37 | 0.81 |
| L'insostenibile leggerezza dell'essere | 0.52 | 0.12 | 0.53 | 1.50 |
| Le guerre di Lucas | 1.68 | 0.61 | 2.22 | 5.74 |
| Gente di Piombino | 4.18 | 1.45 | 6.64 | 17.62 |
| Gente di Piombino, 2.5 mm mesh, 2 layers | 4.24 | 1.43 | 7.11 | 17.56 |

The tables below give the same loads on experiment 18. On the finer mesh the peak for Gente di Piombino is 7% above that of experiment 18. Two books outside the search exceed its peak on the quick mesh when sliding, Ghost in the Shell and Allegro ma non troppo, both far below the others. Sliding assumes no friction. The rear foot holds with a friction coefficient of about 0.1 to 0.2, depending on the book.

## Side ribs

On the light stand the side borders of the front panel carry about 1.5 MPa under L'arte del fumetto, more than the ribs between the openings, and the peak lies at the corners of the lowest openings, just above the bend. These runs compare ways to strengthen them on the staggered grid. Book 1 is L'arte del fumetto, book 2 Gente di Piombino.

| Change | Weight g | Book 1 grip | Book 1 slide | Book 2 grip | Book 2 slide |
|---|---:|---:|---:|---:|---:|
| None | 84.4 | 2.68 MPa, 1.25 mm | 2.64, 4.15 | 4.18, 1.45 | 6.64, 17.62 |
| Borders up to 4 mm wider, lower front | 84.8 | 2.48, 1.21 | 2.45, 4.16 | 3.80, 1.39 | 6.64, 17.64 |
| Lower front 0.3 mm thicker everywhere | 85.4 | 2.41, 1.20 | 2.41, 4.09 | 3.67, 1.39 | 6.60, 17.45 |
| Ribs of 2 mm, lower front | 85.4 | 2.41, 1.07 | 2.41, 4.30 | 3.36, 1.19 | 6.64, 17.72 |
| Ribs of 2.5 mm, whole side, thinner panels (default) | 79.1 | 2.50, 1.10 | 2.48, 1.65 | 3.94, 1.46 | 5.76, 7.47 |

Ribs on the lower front help when the rear foot grips. When it slides, the crown and the rear leg bend, and only ribs along the whole side help. They are stiff enough for the panels to lose 40% of their thickness, down to the minimum of 1.65 mm. The first version, with an even 60% of the light profile, had a higher peak at the crown, so more is kept there.

The other patterns gain in the same way. Peaks are for the light stand and for the default, both with the pattern of the panels in shelf and crown.

| Pattern | Weight g | Book 1 grip MPa | Book 1 slide mm | Book 2 slide MPa |
|---|---:|---:|---:|---:|
| Diamonds | 76.6 → 72.9 | 4.33 → 4.75 | 5.38 → 1.75 | 9.19 → 6.32 |
| Packed circles, 9 mm | 86.3 → 80.4 | 2.19 → 2.28 | 4.66 → 1.80 | 6.15 → 5.89 |
| Poisson disk | 98.2 → 90.2 | 2.93 → 2.51 | 3.98 → 1.67 | 6.41 → 6.56 |

These are quick settings. With the 2.5 mm mesh and two layers the default gives 2.64 MPa and 1.10 mm for book 1 gripping, and 7.03 MPa and 7.48 mm for book 2 sliding.

## Experiment 18 reference run

Geometry of experiment 18, 1 kg book, E = 2500 MPa, Poisson ratio 0.35. Local results are under runs/default-fem. The two-layer model has 269,067 nodes and 66,260 elements.

| Mesh and support | Peak MPa | P99 MPa | Peak mm |
|---|---:|---:|---:|
| 3.2 mm, one layer, grip | 2.222 | 1.065 | 0.560 |
| 3.2 mm, one layer, slide | 2.147 | 1.151 | 3.883 |
| 2.5 mm, two layers, grip | 2.241 | 0.993 | 0.555 |
| 2.5 mm, two layers, slide | 2.165 | 1.093 | 3.839 |

Both refined solutions locate peak stress at approximately (53.46, 16.28, 48.90) mm. Front and rear vertical reactions are about 8.426 N and 1.384 N. The quick and refined settings change both mesh size and layer count. This comparison alone does not establish convergence.

## Effect of tilt and size

Quick settings, 1 kg, other parameters as in experiment 18. These are comparisons between designs, not load ratings.

| Change | Grip peak MPa | Grip mm | Slide peak MPa | Slide mm |
|---|---:|---:|---:|---:|
| None | 2.22 | 0.56 | 2.15 | 3.88 |
| No front lip | 2.24 | 0.51 | 2.17 | 3.88 |
| 20° tilt | 2.30 | 1.09 | 4.60 | 11.29 |
| 30° tilt | 5.08 | 2.49 | 8.49 | 17.59 |
| 30° tilt, 120% panels | 3.77 | 1.49 | 6.28 | 10.48 |
| 240 mm height | 2.32 | 0.64 | 2.26 | 7.95 |
| 120 mm height | 1.96 | 0.48 | 1.96 | 0.48 |

## Example books

Experiment 18, quick settings. The generic rows carry the same mass on the fixed areas, for comparison. These runs used CalculiX 2.21 on Linux with one thread.

| Load | Grip peak MPa | Grip mm | Slide peak MPa | Slide mm | Feet front / rear N |
|---|---:|---:|---:|---:|---:|
| Ghost in the Shell, 145 × 215 × 17 mm, 0.42 kg | 0.52 | 0.15 | 0.99 | 2.32 | 3.37 / 0.75 |
| Generic, 0.42 kg | 0.93 | 0.24 | 0.90 | 1.63 | 3.54 / 0.58 |
| L'arte del fumetto, 202 × 255 × 28 mm, 1.15 kg | 2.74 | 0.90 | 2.68 | 3.93 | 9.55 / 1.73 |
| Generic, 1.15 kg | 2.56 | 0.64 | 2.47 | 4.47 | 9.68 / 1.60 |
| L'arte del fumetto, 200 mm wide stand | 2.66 | 0.75 | 2.59 | 2.87 | 9.55 / 1.73 |
| L'arte del fumetto, 20° tilt | 2.81 | 0.83 | 5.12 | 11.91 | 7.75 / 3.53 |
| It, 140 × 214 × 65 mm, 0.94 kg, no lip, 10° tilt: tips | 5.70 | 2.73 | 6.68 | 9.37 | 10.67 / −1.45 |
| It, no lip, 20° tilt | 5.76 | 2.20 | 5.79 | 2.35 | 8.53 / 0.69 |
| Allegro ma non troppo, 110 × 175 × 7 mm, 0.09 kg | 0.11 | 0.06 | 0.25 | 0.65 | 0.71 / 0.18 |
| L'insostenibile leggerezza dell'essere, 126 × 197 × 21 mm, 0.34 kg | 0.55 | 0.12 | 0.57 | 1.20 | 2.90 / 0.44 |
| Le guerre di Lucas, 197 × 267 × 22 mm, 0.925 kg | 1.68 | 0.41 | 2.47 | 5.26 | 7.17 / 1.91 |
| Gente di Piombino, 290 × 330 × 30 mm, 2.5 kg | 6.14 | 2.42 | 6.48 | 11.74 | 18.84 / 5.69 |
| Gente di Piombino, 2.5 mm mesh, 2 layers | 6.18 | 2.38 | 6.67 | 11.66 | 18.84 / 5.69 |
| Gente di Piombino, 200 mm wide, 120% panels, 172 g | 4.51 | 1.39 | 4.37 | 4.89 | 18.96 / 5.56 |
| Gente di Piombino, the same with 3 mm ribs, 194 g | 3.65 | 1.10 | 3.60 | 3.78 | 18.96 / 5.56 |

It does not fit behind the lip at any shelf depth: 47 mm are free with the default 50 mm shelf and 62 mm with the deepest. Without the lip it needs at least 16° of tilt, because its weight otherwise lies in front of the bend where the stand rests on the table. Neither height nor shelf depth changes that. The legend says so before a run.

The middle of Gente di Piombino is 165 mm above the shelf, close to the top of the default back, so it presses only on the upper part. It does not tip the stand. A higher stand spreads the load but bends more with the rear foot sliding, and so does more tilt. A wider stand with thicker panels and ribs helps most.

The feet carry the same loads as a hand calculation with the weight at the centre of the book.

## Effect of the pattern

Quick settings, 1 kg, other parameters as in experiment 18, no Lloyd passes for the irregular patterns. Each row is the mean of five seeds, with the range of the peak stress, except the diamonds, which have no seed. In the second group the panel thickness brings every stand to 130 g. The diamonds also need wider ribs for that.

| Pattern | Weight g | Grip peak MPa | Grip mm | Slide peak MPa | Slide mm |
|---|---:|---:|---:|---:|---:|
| Staggered grid | 115 | 2.28 (2.22–2.39) | 0.57 | 2.20 (2.15–2.31) | 3.88 |
| Random points | 142 | 2.66 (2.28–3.06) | 0.41 | 2.58 (2.21–3.00) | 2.69 |
| Poisson disk | 130 | 2.27 (1.71–2.86) | 0.44 | 2.23 (1.67–2.86) | 3.16 |
| Diamond grid | 106 | 3.48 | 0.66 | 3.47 | 4.72 |
| Tangent circles | 129 | 1.84 (1.79–1.91) | 0.44 | 1.78 (1.73–1.86) | 3.24 |
| Grid, 118% panels | 130 | 1.77 (1.74–1.85) | 0.41 | 1.74 (1.71–1.79) | 2.43 |
| Diamonds, 118% panels, 2.36 mm ribs | 130 | 1.98 | 0.41 | 1.96 | 2.50 |
| Random, 88–90% panels | 130 | 3.04 (2.63–3.56) | 0.50 | 2.95 (2.55–3.49) | 3.73 |
| Poisson disk, 98–101% panels | 130 | 2.28 (1.74–2.86) | 0.44 | 2.24 (1.70–2.86) | 3.20 |

Larger openings in the tangent circles, with 100% panels. Each row is the mean of three seeds.

| Largest opening | Weight g | Grip peak MPa | Grip mm | Slide peak MPa | Slide mm |
|---|---:|---:|---:|---:|---:|
| Ellipses, 20 mm | 116 | 3.16 (2.89–3.38) | 0.61 | 3.17 (3.09–3.29) | 4.95 |
| Full circles, 20 mm | 108 | 2.54 (2.31–2.74) | 0.56 | 2.43 (2.24–2.62) | 4.46 |
| Ellipses, 40 mm | 109 | 4.44 (3.84–4.82) | 0.82 | 4.57 (4.48–4.69) | 6.64 |
| Full circles, 40 mm | 91 | 3.43 (3.03–3.66) | 0.72 | 3.25 (2.91–3.44) | 6.22 |

Full circles are lighter and stronger than ellipses of the same width, which leave thin ribs that run across the load.

The tables above are without packing passes. This one compares 0 and 10 passes on the light stand with tangent circles. The shelf and crown keep their even openings. Each row is the mean of the same three seeds.

| Largest opening | Weight g | Grip peak MPa | Grip mm | Slide peak MPa | Slide mm |
|---|---:|---:|---:|---:|---:|
| Circles, 9 mm | 94 | 1.78 (1.75–1.81) | 0.54 | 1.78 (1.74–1.80) | 3.57 |
| packed | 86 | 1.78 (1.74–1.80) | 0.62 | 1.78 (1.73–1.80) | 4.16 |
| packed, 113% panels | 94 | 1.78 (1.74–1.80) | 0.50 | 1.78 (1.74–1.80) | 2.96 |
| Ellipses, 20 mm | 86 | 2.86 (2.66–3.02) | 0.73 | 2.77 (2.60–2.92) | 5.09 |
| packed | 78 | 2.66 (2.53–2.83) | 0.88 | 2.58 (2.47–2.74) | 5.90 |
| Full circles, 20 mm | 79 | 2.12 (1.97–2.23) | 0.70 | 2.14 (2.10–2.18) | 4.90 |
| packed | 74 | 1.98 (1.90–2.08) | 0.77 | 2.09 (1.89–2.25) | 5.38 |
| Ellipses, 40 mm | 80 | 4.42 (4.12–4.62) | 0.98 | 4.26 (3.94–4.50) | 6.71 |
| packed | 74 | 4.05 (3.77–4.33) | 1.13 | 4.07 (3.68–4.32) | 7.52 |
| Full circles, 40 mm | 67 | 2.90 (2.79–3.02) | 0.94 | 2.89 (2.62–3.24) | 6.54 |
| packed | 65 | 2.94 (2.92–2.98) | 1.00 | 2.82 (2.53–3.11) | 6.87 |

Packing removes lumps of material that carry little load. The stand gets lighter and bends more, but the peak stress stays about the same. At equal weight the packed stand is the stiffer one.

At equal weight the staggered grid has the lowest peak stress and moves least. The diamonds are almost as stiff, with a slightly higher peak. The circles have nearly the peak stress of the grid, but bend more. Poisson disk and random points come last. With default settings the diamonds are the lightest and have the highest peak. The peak of an irregular pattern depends on the seed, so check the design you mean to print. These runs used CalculiX 2.21 on Linux.

Replaying the historical experiment 07 grip deck with the new field reader reproduced all 159,047 archived boundary values within 0.000001 MPa and 0.000001 mm. This checks the solver and postprocessing against that deck. The current generator was separately checked on the default design and a modified 176-opening design at 1.5 kg.
