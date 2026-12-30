# 15 · Uniform curved Voronoi

[Sideways STL](exports/curves.stl) · [Four-copy layout](batch.scad) · [Generator](curves.py)

![Experiment 13 on the left and 15 on the right](exports/comparison.png)

Each panel starts with 14 × 10 staggered sites. Four uniform Lloyd updates follow the curved outline. Each cell is inset by half the nominal 1.95 mm web and intersected with its reflection about the local line giving the most overlap. This retains matching roofs for either print direction. The crown, lip, solid shelf and 90° bearing angle follow experiment 13.

A Gaussian filter smooths the perimeter by arc length (σ = 1.65 mm). 197 of 280 openings already meet the 6.85 mm design target. For the other 83, paired parabolas shorten the shallow span and a second smoothing pass blends the joins. The 45° threshold is used only for measurement. Rib rims use the same Laplacian rounding as 13.

![Upright view](exports/display.png)

The closed, consistently oriented STL measures 116.71 × 183.14 × 150 mm in print orientation. Estimated solid PLA mass is 114.29 g at 1.24 g/cm³, down 10.6% from 127.82 g. Longest connected shallow projections on the rounded mesh are [7.01 mm](original.csv) and [7.09 mm](flipped.csv), within the 8 mm target. Experiment 13 reached 6.85 mm. These projections do not predict sag. The thinner webs have no new FEM validation. Check the sliced paths and test one stand before batching.

Run `python curves.py` here with the experiment 14 Python environment and sibling folders present. Edit ROWS, ACROSS, WEB, SIGMA and TARGET to change the pattern. Run `blender -b -P render.py` to refresh both views.
