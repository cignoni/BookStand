# 08 · Stress-weighted Lloyd relaxation

[Single STL](exports/adaptive.stl) · [Four nested copies](exports/four.stl) · [OpenSCAD](adaptive.scad) · [Rib data](edges.csv)

![Stand](exports/display.png)

The 07 fold and through-wall profile are preserved. I chose 23 front and 19 rear sites to reduce rib length. The 42 openings leave larger spans than 07. Print sideways and inspect bridging and adhesion before batching. The four-copy layout measures 240.7 × 229.1 × 150 mm. Keep the layout and print by layer.

## Comparison

![Two panels, two support cases and assigned widths](exports/comparison.png)

| Fine solid model | Solid PLA | Grip peak | Grip movement | Slide peak | Slide movement |
|---|---:|---:|---:|---:|---:|
| 07 | 118.6 g | 1.343 MPa | 0.370 mm | 1.707 MPa | 4.751 mm |
| 08 | 110.5 g | 1.029 MPa | 0.354 mm | 1.282 MPa | 4.672 mm |

Both use the [07 solid model assumptions](../07-adaptive/validation/README.md), a 1 kg book and 1.65 mm nominal meshing. Movement is the largest midplane displacement. The 2.5 mm run gave 1.063 and 1.260 MPa peaks, and 0.354 and 4.647 mm movements. Treat sliding movement as comparable. The load is distributed over available material, so changing openings shifts the resultant slightly. Linear isotropic simulations omit layer bonding, creep, buckling and actual book contact. No print tests yet.

## Algorithm

1. Take the higher von Mises stress across the two skins and both support cases. Fill openings by nearest vertex on a 1 mm grid. For the first update use 07's fine solution.
2. Smooth with a 7 mm Gaussian and use density 0.15 plus squared smoothed stress in MPa. Estimate each clipped cell's weighted centroid on a 0.65 mm grid and move 80% towards it. Run eight iterations, solve again, then run two and one more with refreshed fields.
3. Give every shared edge its own width keyed by its two site IDs. Sample 41 points on the edge using a 2 mm smoothed field. Use the 85th percentile to drive a damped multiplicative update. Reinforce long-axis ribs near the shelf and adjust the outer margins. Clip both adjacent cells by half the assigned width plus a 4.5 mm rounding allowance, then dilate by 4.5 mm. The target range is 3.4–10 mm. Rounded junctions can consume short edges. The CSV includes the actual closest gap between openings and the stress used to drive the last update.
4. Re-solve both cases after each update. The first 100.6 g trial moved 6.01 mm with a sliding foot. Two final reinforcement settings branched from the fourth trial. The lighter sixth trial met the 07 fine stress and displacement targets on refinement. This is a stress-guided heuristic with tuned gains. It does not establish a global optimum or isolate the effect of site count.

## Files and reproduction

[Grip PLY](results/fine/meshes/grip.ply) · [Slide PLY](results/fine/meshes/slide.ply) · [CalculiX decks](results/fine/inputs.zip) · [Sites and widths](results/fine/design.json)

The closed PLY surfaces store per-vertex quality and von_mises_MPa, displacement_mm and colors over 0–2 MPa. Axes are depth, height and width. Each trial folder includes the design, stress fields and metrics.

Run from this directory with experiment 07 alongside it and the same Python environment as its validation. Set CCX to the CalculiX executable. Run python3 lloyd.py to repeat the search, python3 publish.py to regenerate the SCAD and CSV, and python3 chart.py to plot. The latter two can use the saved results. Export the print and four views in OpenSCAD.
