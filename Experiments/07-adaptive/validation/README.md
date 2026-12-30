# 07 · Independent solid FEM comparison

The same fixed [experiment 07](../README.md) was solved in CalculiX 2.24. No design parameters were optimized. The finer original shell run reproduced the archived stress arrays for both support cases.

![Two methods on the same book contact surface](comparison.png)

## Stress meshes

| Model | Both feet grip | Rear slides |
|---|---|---|
| Closed solid boundary, vertex scalars | [grip.ply](meshes/grip.ply) | [slide.ply](meshes/slide.ply) |
| Original 1.25 mm shell midsurface, quad face scalars | [shell_grip.ply](meshes/shell_grip.ply) | [shell_slide.ply](meshes/shell_slide.ply) |

All files are undeformed in mm. X runs towards the rear, Y points up and Z runs across the width. The scalar is von Mises stress in MPa, duplicated as quality for MeshLab and von_mises_MPa. RGB uses the same inferno scale from 0 to 2 MPa for every PLY. Solid files also include displacement_mm. Shell faces carry the larger of the two surface stresses. Solid files contain the actual two surfaces and the hole walls separately. Each solid boundary includes midside nodes, with triangular facets between them. The exporter checks paired opposite edges and reads back the written PLY data.

## Results

Maximum displacement is measured on the midplane for comparison with the shell. Peak stress uses element centres for the shell and recovered boundary nodal tensors for the solid. These sample different locations. The plot and solid P99 use the larger of opposing skin values. Solid P99 weights linear subtriangles by developed area, shell P99 counts cells equally. The double layer row samples the two outer skins and midplane rim in the same manner as the single layer.

| Model | Wedges | Grip mm | Grip peak MPa | Grip P99 | Slide mm | Slide peak MPa | Slide P99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original shell 1.5 | — | .415 | 1.472 | .820 | 4.544 | 1.415 | .953 |
| Original shell 1.25 | — | .378 | 1.397 | .789 | 4.760 | 1.688 | .968 |
| Solid 4 | 11080 | .367 | 1.345 | .769 | 4.759 | 1.699 | .947 |
| Solid 2.5 | 19260 | .375 | 1.324 | .773 | 4.713 | 1.691 | .941 |
| Solid 2.5, two layers | 38520 | .378 | 1.323 | .784 | 4.739 | 1.689 | .939 |
| Solid 1.65, exported | 36523 | .370 | 1.343 | .770 | 4.751 | 1.707 | .944 |

The exported mesh has 175,076 volume nodes. Including the outside faces, its maximum movements are 0.379 and 4.755 mm. Both cases resolve about 8.391 N at the front and 1.419 N at the rear. The lower ribs share several close peaks when both feet grip, so the exact worst rib changes with resolution. The sliding peak is on the outer strip beside the uppermost opening. The initial 1.5 mm shell estimate understated that peak by about 17% relative to the fine solid.

## Method and limits

Gmsh 5 generates a quadratic triangular mesh on the developed sheet with 56 hole loops, a separate front support line and extra divisions around bends. Mesh labels give the nominal maximum size in mm. Hole polygon simplification tolerance is 0.018 times that size. The script maps nodes onto the curved profile and sweeps them through the selected wall thickness into [CalculiX C3D15 wedges](https://web.mit.edu/calculix_v2.7/CalculiX/ccx_2.7/doc/ccx/node35.html). The end sections are square at the centreline endpoints, omitting the printable rounded end caps as in the shell. Mesh sizes and through-wall sensitivity were checked separately.

The linear elastic model uses E = 2500 MPa and Poisson ratio 0.35. As in 07, a 1 kg book loads a 20 mm shelf strip and an 80 mm back strip over the central 130 mm of width. Forces normal to the two planes total 9.81 N down. Triangle centroids select the patches and area-weighted loads go to midplane corners. The front tangent and rear edge constrain vertical motion. Both restrain depth for grip, only the front for sliding. One front point restrains translation across the width. Reactions are checked against the applied load.

Agreement checks the numerical model under shared assumptions. Actual contact, friction, long-term creep, layer bonding, large rotations and buckling remain untested. The next design search should retain the two support cases and recheck finalists with the solid solver.

## Reproduce

[Fine CalculiX decks, mesh mapping and run logs](calculix-inputs.zip) are included. From this directory use Python with numpy, scipy, shapely 2.1 or later with GEOS 3.12+, matplotlib, plyfile and gmsh. Set CCX to the CalculiX executable if ccx is outside PATH.

```sh
python3 solve.py 1.65
python3 post.py /path/printed/by/solve fine --ply
python3 shell.py
python3 compare.py
```

For the additional runs use 4, 2.5 or 2.5 --double with solve.py, then post.py with the corresponding folder and label coarse, medium or double, omitting --ply. Each run writes per-case JSON with reaction vectors and peak coordinates. The two-layer case is for numerical comparison only.
