# 13 · Arched silhouette

[Stand STL](exports/silhouette.stl) · [Generator](silhouette.py) · [Four-copy layout](batch.scad)

![12 on the left and 13 on the right](exports/comparison.png)

The crest drops 22 mm from the centre to each end. The front lip drops 8.5 mm along its inclined axis. The bend at the shelf stays in place. The crown radius increases towards the sides to preserve tangency to the two panels. The upper openings adapt to the curve while retaining paired arches.

![Upright view](exports/display.png)

The lip saves 1.10 g compared with a straight lip on this crown. The wider top fold and smaller upper openings offset most of that saving relative to 12. The complete model is 127.82 g of solid PLA versus 127.86 g for 12.

Print sideways. The largest connected shallow patch is 6.85 mm in [both](original.csv) [directions](flipped.csv). A few openings have multiple shallow patches. The STL passed the closed-edge and orientation checks. The bridge estimate is geometric. No slicing, physical test or new FEM run was performed.

Edit CROWN_DROP and LIP_DROP in silhouette.py. Run it in this directory with the experiment 11 Python environment and sibling experiments available. Run render.py in Blender to regenerate the previews.
