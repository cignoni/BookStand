# 14 · Graded Voronoi ribs

[Stand STL](exports/graded.stl) · [Four-copy layout](batch.scad) · [Parameters](results/graded.json) · [Edge widths and circularity](edges.csv)

![Original 13 on left, graded 14 on right](exports/comparison.png)

The arched lip and crown follow 13. The 44 front and 40 rear sites are sparser around the centre of each panel. Seven damped Lloyd passes use a radial density bias combined with the smoothed envelope of both experiment 13 stress maps. The 196 shared edges have separate insets based on local stress. Each opening is intersected with its reflection and fitted with matching shoulders. Wider junctions mean actual material widths can exceed nominal insets.

## Comparison

![Book-facing surface stress](exports/stress.png)

Both solids were solved with Gmsh and CalculiX under the 1 kg book assumptions in [07](../07-adaptive/validation/README.md), at 1.8 mm nominal size with two layers of quadratic wedges. The crown and lip transformations act on the nodes. Load patches are applied in reference sheet coordinates, so the load distribution changes slightly with the holes. Vertical reactions balance 9.81 N in both support cases.

| Design | Solid PLA | Grip peak / P99 MPa | Grip motion mm | Sliding peak / P99 MPa | Sliding motion mm |
|---|---:|---:|---:|---:|---:|
| 13 | 127.82 g | 1.208 / 0.694 | 0.365 | 1.589 / 0.769 | 2.938 |
| 14 | 123.36 g | 0.949 / 0.714 | 0.363 | 1.057 / 0.752 | 2.875 |

Motion is maximum midplane displacement. Peak is the highest recovered surface von Mises stress. P99 weights boundary nodes by adjacent triangle area. Peaks are mesh-sensitive and the grip P99 rose slightly. Local stiffness, print quality, layer bonding, creep and buckling need physical validation.

| Stress PLY | Grip | Sliding |
|---|---|---|
| 13 | [Grip](meshes/baseline13_grip.ply) | [Slide](meshes/baseline13_slide.ply) |
| 14 | [Grip](meshes/graded_grip.ply) | [Slide](meshes/graded_slide.ply) |

PLY vertex quality is von Mises stress in MPa. The models are undeformed. Displacement magnitude is in mm.

## Material and smoothing

The first 113.8 g trial reached 4.30 mm sliding motion on the coarse solve. Four screening rounds at 3.3 mm used local stress to adjust rib width, with manually tuned gains and wall thickness ramps to recover stiffness. The final model retains more thickness in the upper panels. This was a targeted search, not a global minimum.

![Measured section distribution](exports/sections.png)

The 0.125 mm cross-section stencil runs 196 Laplacian steps instead of 64. Smoothing tapers towards thin walls and rib centres. The chart samples actual STL sections at the midpoints of Voronoi edges at least 10 mm long. 157 yielded closed contours containing the midpoint. Circularity is 4π area / perimeter². Wide ribs and junctions remain oval.

Print sideways. The largest shallow patch was 6.95 mm in [either](original.csv) [direction](flipped.csv). Check bridging in the slicer. The geometric test does not guarantee support-free printing.

## Reproduce

Keep sibling experiments 07–13 available. Use their Python environment with CCX set to the CalculiX executable. From this directory run fem.py for the baseline, graded.py for all trials and the final STL, then report.py for plots. To regenerate only the STL use python3 -c "from graded import print_model; print_model('graded')". Run render.py in Blender to regenerate the previews.
