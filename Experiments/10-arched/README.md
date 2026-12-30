# 10 · Pointed arches

[Stand STL](exports/arched.stl) · [Test arch STL](exports/test-arch.stl) · [Four-copy layout](batch.scad) · [Generator](arches.py)

![Stand](exports/display.png)

Use the exported sideways orientation. Try the 3.3 g test arch first with supports disabled and the same filament, cooling and layer height as the stand. It reproduces opening 8 with a 3.0 mm shallow tip, surrounded by a narrow frame. Check for sag beneath the crown. A brim may help this small sample. The full print rises 150 mm and may behave differently. The four-copy layout uses the same offsets as 09.

![Roof comparison](exports/roofs.png)

The 42 openings retain the original layout. Each roof is clipped to a pointed arch with a rise of 1.09 per mm of run. The generator chooses the apex that retains the most open area, then grows openings toward the bed around the arches below. Tip rounding is gentler on the book support. The minimum planar web measures 3.50 mm. The rounded cross-sections use experiment 09's smoothing.

[STL check](check.py) groups connected downward triangles shallower than 45° above horizontal, excluding the build plate. It measures each group's projected extent along its panel in the print plane. The maximum drops from [36.8 mm](roofs09.csv) to [3.0 mm](roofs10.csv). This is a geometric proxy. Actual bridge toolpaths and support generation depend on slicing. No physical prints yet.

## Structural tradeoff

Solid PLA increases from 108.46 to 119.60 g. Under the same 1 kg book cases as experiment 09, the 1.8 mm two-layer CalculiX model predicts the following. Stress is recovered boundary von Mises stress in MPa. Motion is maximum midplane displacement in mm.

| Case | Peak 09 → 10 | Area P99 09 → 10 | Motion 09 → 10 |
|---|---:|---:|---:|
| Grip | 1.01 → 1.69 | 0.71 → 0.70 | 0.370 → 0.352 |
| Sliding rear | 1.26 → 2.14 | 0.91 → 0.87 | 4.97 → 5.00 |

The tips concentrate stress. Local peaks are sensitive to mesh resolution. The final wider front margin and softened tips reduced the first trial's peaks of 2.23 and 2.66 MPa. Only the reinforced version is exported for printing. [Grip PLY](meshes/reinforced_grip.ply) and [slide PLY](meshes/reinforced_slide.ply) carry vertex quality in MPa. Files prefixed arched in the simulation outputs refer to the first trial.

Run from this directory using the environment and sibling experiments of 09. Run arches.py, coupon.py, check.py and chart.py with Python and the Agg plotting backend. For the final simulation set CCX to the CalculiX executable and run the following in Python.

```python
import arches as a
a.install(a.design())
a.smooth.solve(1.8, 1, "reinforced")
```
