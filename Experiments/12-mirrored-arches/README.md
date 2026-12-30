# 12 · Mirrored arches

[Printable STL](exports/mirrored.stl) · [Three-quarter view](exports/display.png) · [Four-copy layout](batch.scad) · [Generator](mirrored.py)

![11 on the left and 12 on the right](exports/comparison.png)

Each of experiment 11's 119 openings has its own mirror plane perpendicular to the print axis. Each cell retains as much area as possible during the mirror intersection step, followed by matching shoulders and rounded edges. The overall pattern retains the irregular spacing of 11. Smaller voids produce wider webs. Solid PLA increases from 111.1 to 127.9 g.

Print on either side. To switch sides, rotate 180° around the printer X axis and place the model back on the bed. The largest connected shallow downward patch spans 6.85 mm in [one direction](original.csv) and [the other](flipped.csv). This is a geometric check against the 8 mm target. Actual bridging depends on the slicer and printer. No new FEM or physical print test was performed for this visual variation.

Run mirrored.py from this directory in the same environment as 11, keeping the sibling folders available. Run render.py in Blender to regenerate the previews.
