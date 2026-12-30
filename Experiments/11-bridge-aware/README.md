# 11 · Bridge-aware Lloyd relaxation

[Stand STL](exports/dense.stl) · [Test bridge STL](exports/test-bridge.stl) · [Four-copy OpenSCAD layout](batch.scad) · [Generator](dense.py)

![Stand](exports/display.png)

The print is oriented sideways. Try the 1.55 g coupon with supports off and the intended filament, layer height and cooling. It reproduces opening 47 (zero based), including its rounded 6.87 mm shallow roof. Inspect the underside for sag and check the slicer paths. The 150 mm tall print may cool differently. The batch layout uses the offsets from 08 and assumes printing by layer.

![Profiles in print orientation](exports/roofs.png)

## How the constraint works

The generator starts from 63 jittered sites on the backrest and 56 on the rear. Four Lloyd updates use 08's CalculiX stress envelope. After a new solve with both foot conditions, two more updates use the new envelope and reinforce the lower back. The through-wall profile and rounded cross-sections follow 09. The 297 shared widths range from 2.35 to 5.60 mm, with a median of 3.08 mm.

Each update tries three step lengths. For each trial, erode the cell according to the edge widths, search for steep shoulders enclosing a short crown, then round the profile. Reject trials exceeding 7 mm of connected downward edge shallower than 45°. This reserves 1 mm for rim rounding and meshing. The selection cost combines stress-weighted squared site distance with area lost to trimming. The per-panel history in [design.json](results/second/design.json) records accepted step, removed area, maximum untrimmed span and maximum trimmed span.

The same final sites and widths without roof trimming would give a 21.05 mm maximum on the 2D profiles. The trimmed maximum is 6.67 mm. [Export verification](export.py) groups connected downward STL facets shallower than 45° and measures their projected extent along the panel parallel to the bed. The largest of [119 measured patches](roofs.csv) is 6.87 mm. This is a geometric proxy for bridging. Extrusion direction, local support and actual bridge lengths depend on slicing. No physical print has been tested.

## Comparison

| Experiment | Solid PLA | Max shallow patch | Grip peak / motion | Sliding peak / motion |
|---|---:|---:|---:|---:|
| 09 | 108.5 g | 36.8 mm | 1.01 MPa / 0.370 mm | 1.26 MPa / 4.97 mm |
| 10 | 119.6 g | 3.0 mm | 1.69 MPa / 0.352 mm | 2.14 MPa / 5.00 mm |
| 11 | 111.1 g | 6.87 mm | 1.37 MPa / 0.414 mm | 1.61 MPa / 5.14 mm |

Final checks use the same 1 kg book with two quadratic solid layers and a nominal 1.8 mm mesh. Boundary nodal von Mises peaks are sensitive to mesh resolution, particularly on narrow ribs. The 70,302 wedges approximate an isotropic elastic solid. The model omits actual printed layer bonding, creep and changing contact. The two coarse design solves used one layer and unrounded cross-sections for speed.

[Grip PLY](meshes/dense_grip.ply) · [Sliding PLY](meshes/dense_slide.ply). Quality stores per-vertex MPa. Both files include displacement in mm.

Use the 09 Python environment, set CCX to CalculiX, and run from this directory with sibling experiments 07–10 available. Run dense.py to repeat relaxation and simulation. To reuse saved sites, run export.py, coupon.py and chart.py in order. Set MPLBACKEND=Agg for headless plots. Run render.py with Blender for the upright preview.
