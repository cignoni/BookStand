# 07 · Stress-adaptive Voronoi

[Independent Gmsh and CalculiX comparison with stress PLY files](validation/README.md)

[Single STL](exports/adaptive.stl) · [Four nested copies](exports/four.stl) · [OpenSCAD](adaptive.scad) · [Search history](results/search.json)

![Adaptive stand](exports/display.png)

The 56 openings retain their centres and grow by different amounts. Total opening area increases 15.9%. Adjacent openings stay at least 3.7 mm apart. Wall thickness varies along the folded profile from 1.65 mm at the lip bend and lower rear to 3.75 mm behind the lower book contact. Solid PLA equivalent falls from 131.5 to 118.6 g per copy.

Print sideways as supplied. The four-copy layout occupies 240.7 × 229.2 mm and rises 150 mm. Keep the arrangement and print by layer. Inspect shallow hole roofs, narrow wall paths, brim spacing and keep-outs in the slicer before batching. This design has not been sliced or physically tested.

![Backrest stress envelope and wall thickness](exports/comparison.png)

## Simulation and selection

We used [experiment 06's load and support assumptions](../06-voronoi/README.md) with a 1 kg book. Each opening is weighted by the 95th percentile of the higher of the two stresses within 6 mm of its boundary. Two offsets control front and rear opening sizes. Smooth ramps vary the thickness along the profile. The search holds cell layout, angles and overall size fixed.

The objective is minimum integrated solid volume. The 14 combinations in [optimize.py](optimize.py) were screened at 2 mm with 5% tolerance against the corresponding baseline. Of these, the five lighter than the selected design missed at least one coarse limit. Candidates that could improve the best mass were eligible for a 1.5 mm solve with no tolerance. The limits are the original maximum displacement, peak face stress and 99th percentile stress for each support case. The selected design also met all six limits on a further 1.25 mm check. This discrete search does not establish a global optimum.

| Mesh | Feet | Peak stress 06 → 07 (MPa) | Max movement 06 → 07 (mm) |
|---|---|---|---|
| 1.5 mm | Grip | 1.744 → 1.472 | 0.477 → 0.415 |
| 1.5 mm | Sliding rear | 1.714 → 1.415 | 4.604 → 4.544 |
| 1.25 mm | Grip | 1.672 → 1.397 | 0.443 → 0.378 |
| 1.25 mm | Sliding rear | 1.773 → 1.688 | 4.850 → 4.760 |

The coarse mesh gave slightly higher sliding stress and movement than 06. Treat sliding performance as comparable. The chart uses 1.5 mm elements. Stair-stepped openings affect local peaks. The linear isotropic shell model omits layer bonding, creep, buckling and evolving book contact. These estimates compare shapes and cannot certify a load.

## Reproduce

Use Python with NumPy, SciPy, Matplotlib and Shapely 2.1+ with GEOS 3.12+. Run `python3 optimize.py` here to regenerate the results and adaptive.scad, then `python3 report.py` for the plot. OpenSCAD views are print, display and four. Recheck the layout after changing dimensions in design.py.

Search arrays list movement, peak stress and 99th percentile stress for grip followed by the same metrics for sliding. The parameter order is front offset, rear offset, lower back, upper back, rear leg, rear tail and shelf transition, all in mm. The checkTrue and checkFalse arrays contain the 1.25 mm baseline and selected results respectively. The robust files record a supplementary check of a heavier 120.2 g candidate.
