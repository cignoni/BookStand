# 06 · Rounded Voronoi

[Variable wall](exports/voronoi.stl) · [Uniform wall](exports/uniform.stl) · [Four nested copies](exports/four.stl) · [OpenSCAD](voronoi.scad)

![Voronoi stand](exports/display.png)

The 56 openings follow rounded, inset Voronoi cells. The shelf and back centre planes are perpendicular. The lower back thickens to 3.2 mm, the crown reaches 2.85 mm and the rear tapers to 2.1 mm. Both versions use the same openings. Solid PLA estimates are 131.5 g for the variable version and 121.9 g for the uniform 2.4 mm version.

Print sideways as exported. The single footprint is 117 × 183 mm and the four-copy plate is 241 × 229 mm, both 150 mm tall. Use layer-by-layer printing for the batch. Some cells have shallow roofs and may need bridging or supports. Check those layers, brim spacing and printer exclusions in the slicer before batching. No physical tests yet.

## Static comparison

![Book-facing surface, unfolded, with peak locations](exports/stress.png)

| Feet | Wall | Peak MPa | 99th percentile MPa | Max movement mm |
|---|---|---:|---:|---:|
| Grip | Uniform | 2.99 | 1.66 | 0.98 |
| Grip | Variable | 1.74 | 0.95 | 0.48 |
| Rear slides | Uniform | 2.77 | 1.60 | 5.64 |
| Rear slides | Variable | 1.71 | 1.14 | 4.60 |

The first row of ribs is most stressed with gripping feet. With a free rear foot, the variable design shifts the peak to the outer edge near the crown. Grip has a large effect on movement. Compare the lower ribs and rear foot spread on a real print with a 1 kg book.

The model applies 9.81 N resolved into normal loads over a 20 mm shelf strip and an 80 mm back strip centred 115 mm above the bend, each spanning the middle 130 mm. This approximates a 240 × 30 mm book section. Loads are distributed across remaining material. The front contact line is fixed in depth and height, the rear in height and optionally depth. One transverse degree of freedom removes rigid translation. Both supports allow rotation.

The custom linear shell solver uses four-node elements with edge-interpolated transverse shear, isotropic E = 2500 MPa and Poisson ratio 0.35. Stress is the larger face von Mises value at element centres from membrane and bending terms. The table uses 1.5 mm nominal spacing. Across 3, 2 and 1.5 mm meshes, variable-wall grip peaks ranged from 1.64 to 1.84 MPa and uniform grip peaks from 2.80 to 3.21 MPa. Vertical reactions were checked against book weight.

Treat hot regions as more reliable than individual peak values. The mesh steps around holes and omits the end caps. Prescribed loads, ideal line supports and homogeneous elasticity omit changing contact, self-weight, large deflections, layer bonding, creep and buckling. These are comparative estimates, not a load rating.

## Reproduce

Edit [design.py](design.py) for dimensions, seed and thickness ramps. Run these commands in this folder with Python and Shapely 2.1+ using GEOS 3.12+.

```sh
python3 -m pip install numpy scipy 'shapely>=2.1' matplotlib
python3 design.py
python3 simulate.py
python3 plot.py
```

[simulate.py](simulate.py) prints each refinement and saves the final arrays in results. [plot.py](plot.py) renders the default fine mesh. In the generated SCAD select print or four and render before STL export. Disable graded for the control. The four-copy offsets are for the default dimensions.
