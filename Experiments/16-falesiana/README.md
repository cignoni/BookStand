# 16 · Officina Falesiana

[Sideways STL](exports/falesiana.stl) · [Generator](logo.py) · [Four-copy layout](batch.scad)

![Full stand](exports/display.png)

The front lip of experiment 15 rises an extra 8.5 mm at the centre, tapering smoothly towards both ends. The monogram faces the viewer even when the stand holds a book. The lattice and shelf are unchanged.

![Recessed monogram](exports/detail.png)

The generator reads the vector path from the original SVG in the parent folder. It expands the filled strokes by 0.15 mm per side for FDM, then recesses the 10.6 × 13.8 mm mark by 0.34 mm. The resulting solid PLA estimate is 114.90 g.

The closed mesh passed orientation and edge checks. The longest shallow projections measure [7.91 mm](original.csv) and [7.09 mm](flipped.csv). Preview the fine strokes in the slicer before printing a batch. No slicing, physical testing or new FEM run was performed.

Run `python logo.py` from this folder with the experiment 15 environment, fontTools and Shapely 2.2. Keep the sibling folders in place. HEIGHT controls the vector height before stroke expansion, RISE the extra lip height, DEPTH the recess and OFFSET the stroke expansion. Run `blender -b -P render.py` for the previews.
