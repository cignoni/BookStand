# Book stand experiments

The prototypes are listed in design order. Each folder contains its own OpenSCAD source, print files and assembled preview. None has been physically tested.

| Design | Main feature | Solid PLA estimate |
|---|---|---:|
| [01 · Flat-pack open frame](01-flat-pack-open-frame/README.md) | Horizontal shelf and two slotted crossbars | 56.6 g |
| [02 · Flat-pack frame with panel](02-flat-pack-panel/README.md) | Inclined shelf and a removable perforated back | 69.6 g |
| [03 · One-piece stand with large diamonds](03-one-piece-large-diamonds/README.md) | One large opening in each inclined wall | 177.2 g |
| [04 · One-piece stand with diamond grid](04-one-piece-diamond-grid/README.md) | A 4 × 4 grid gives the book more contact area | 188.5 g |
| [05 · Willow](05-one-piece-willow/README.md) | Rounded folds, leaf openings and a nested four-copy layout | 127.8 g |
| [06 · Voronoi](06-voronoi/README.md) | Rounded cells, variable wall thickness and stress maps | 131.5 g |
| [07 · Stress-adaptive Voronoi](07-adaptive/README.md) | Joint search over opening sizes and wall thickness | 118.6 g |
| [08 · Stress-weighted Lloyd](08-stress-lloyd/README.md) | 42 relaxed sites and 92 individually sized ribs | 110.5 g |
| [09 · Rounded ribs](09-rounded-ribs/README.md) | Local Laplacian smoothing of rib sections | 108.5 g |
| [10 · Pointed arches](10-arched/README.md) | Sideways print with short rounded roof tips | 119.6 g |
| [11 · Bridge-aware Lloyd](11-bridge-aware/README.md) | 119 openings, 8 mm roof constraint | 111.1 g |
| [12 · Mirrored arches](12-mirrored-arches/README.md) | Matching arch profiles for printing on either side | 127.9 g |
| [13 · Arched silhouette](13-arched-silhouette/README.md) | Curved crown and front lip with mirrored openings | 127.8 g |
| [14 · Graded Voronoi](14-graded/README.md) | Sparse centres, rounded ribs and matched FEM checks | 123.4 g |
| [15 · Uniform curved Voronoi](15-uniform-curves/README.md) | 280 openings with smooth reversible roofs | 114.3 g |
| [16 · Officina Falesiana](16-falesiana/README.md) | Engraved monogram on the front lip | 114.9 g |
| [17 · Two-colour Falesiana](17-colour-inlay/README.md) | Flush second-colour inlay, excluding purge | 114.9 g |
| [18 · Equal spacing](18-equal-spacing/README.md) | Copyleft ring, gap and reversed C each 0.68 mm | 114.9 g |

Estimates include all parts at 1.24 g/cm³. Actual filament use depends on slicing. Experiments 01 and 03 were reconstructed from the earlier designs. Experiments 02 and 04 retain their original files and detailed printing notes.
