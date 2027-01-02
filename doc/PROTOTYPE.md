# Current desktop prototype

## Geometry

The package runs from the project root. It reads the shared SVG and archived PLY data but never imports the experimental scripts. The application opens the light stand with a deterministic seed. Lengths are in mm. Print Z runs across the stand. Upright Y is vertical in use.

| Module | Responsibility |
|---|---|
| project | Parameter names, units, bounds, defaults, explanations and JSON version 10 |
| profile | Right-angle shelf, tangent bends, light and reference thickness ramps, side ribs, crown and lip deformation |
| pattern | Diamonds, circles, and Voronoi cells of grid, random or Poisson-disk sites on the curved outline, openings in the shelf and over the crown, Lloyd relaxation, local mirroring, Gaussian curve smoothing and conditional parabolic caps |
| packing | Tangent circles that fill a panel, and the passes that pack them |
| graph | Graph of the wall thickness, and its editing |
| surface | Gmsh triangulation, two-sided extrusion and Laplacian rib profiles |
| inlay | SVG letter, concentric copyleft symbol and complementary print volumes |
| engine, worker, package | Geometry orchestration, metrics, topology checks, bridge checks and STL or 3MF writing |
| contact | Example books, where a book touches the stand and how its weight is shared. Used by both the solid model and the display |
| book | Displayed book with its cover, and the FEM load areas cut from the displayed surface |
| render, picture | Photorealistic still of the current view, and the window that shows and saves it |
| help | Explanations on hover and from the info buttons |
| arcball | View rotation, pan and zoom, computed without Qt or VTK |
| viewer, window | PyVista camera and fields, PySide6 controls, process lifecycle and file dialogs |

The 35 controls vary the profile, lattice and finish. Four are switches, for the front lip, the logo and the openings in the shelf and crown. Five are choices, for the pattern, large circular openings, the pattern of the shelf and crown, the wall profile and the length of the side ribs. One is a curve, drawn in a graph. Controls without effect on the chosen pattern are hidden.

- **Height** runs from the table to the middle of the crown and sets the length of the back. 183 gives the back length of experiment 18. The finished mesh is within 0.8 mm of it, depending on panel thickness. Version 1 files had a fixed back length. Opening one computes the matching height from its tilt and switches lip and logo on.
- **Crown drop** goes up to half the height. The top edge is a circular arc while its slope at the sides stays below 0.92. Deeper drops keep that slope on straight flanks around a smaller arc, so the crown stays under 45° in the sideways print up to about 3/8 of the width. Beyond that the flanks must be steeper and need supports. The drop is spread over more of the panels when it is deep, so that they do not fold.
- **Rows** is a maximum. Columns whose side is much shorter than the centre, or would get rows closer than 7 mm, use fewer. Cells with less than 4 mm² of opening stay solid. The window reports how many openings fit.
- **Pattern** places the openings, or the sites of their Voronoi cells, on each finished panel laid flat, so distances are true lengths. The front and rear panels are independent, and their openings cross no fold unless the crown is open. Version 1 and 2 files open as the grid, and version 3 and 4 files keep their pattern. Circles above about 9 mm, which had pointed ends in version 4, open as ellipses.
  - *Staggered grid* is the pattern of experiment 18, with a small random shift.
  - *Diamond grid* is a square grid turned by 45°. The spacing is adjusted so that a whole number of squares fits across the stand. They are 6% lower than wide, which puts their sides near 47° in the sideways print. At exactly 45° the export check counts whole sides as roofs. Squares cut by the border become smaller openings.
  - *Tangent circles* have random sizes between the smallest and the largest. Each is placed against two others or the border where possible. When the largest no longer fits, the largest empty circle is added, tangent to three neighbours, until it would be smaller than the smallest. The circles that touch are half a rib wider than the openings, so the rib width is the material left at each contact. The largest can be 40 mm. Above about 9 mm a circle exceeds the roof target, and **Large openings** offers two ways out. *Ellipses* all have one proportion, set by the largest: 40 mm wide openings are about 16 mm tall in use, which is upright in the sideways print. Circles are packed in a plane squashed by that proportion and stretched back, which keeps them tangent. *Full circles* stay round. Their roof is about 0.7 times the diameter, so above about 11 mm the window shows "long roofs" and the export warns about them.
  - **Packing passes** move and enlarge all the tangent circles together. Each pass is a linear programme over centres and radii. It maximizes the covered area, to first order, with changes of at most 1 mm, and no two circles may overlap or leave the frame. The linearised distances never exceed the true ones, so each step stays valid. Some circles shrink so that larger ones can grow, within the smallest and largest size. A very slight pull towards the foot settles circles that have room to spare. When the area stops growing, new circles go into the gaps that opened, and the passes go on until there are none. Then nearly every circle touches at least three others or the border. Usually 10 passes are enough. With 0 the circles stay where they were placed, which is what files up to version 6 open with.
  - *Random points* are independent and uniform on the panel. Openings narrower than 3 mm stay solid, so there are fewer of them than points and the stand is heavier.
  - *Poisson disk* is a maximal sample: no two sites are closer than the minimum distance r, and no further site fits. The discs of radius r/2 must lie inside the panel frame, so every cell contains a disc of diameter r and none is a sliver at the border. Dart throwing fills most of the panel. The farthest points of the clipped Voronoi cells then fill the last gaps, until no vertex is farther than r from its site, which proves that the sample is maximal.
  - Lloyd passes start at 0 when leaving the grid, because they turn any pattern into an even one. Diamonds and circles do not use them. After one pass a Poisson-disk sample no longer keeps its exact distance.
  - The other patterns use a stricter roof measure than the grid, up to 49°, or 46° for diamonds, and without the microscopic edges that can hide a long roof. The grid keeps its original measure so that saved designs rebuild unchanged. That measure sometimes misses a roof: 6 of 24 seeds at the default settings had one opening above the target.
- **Open shelf** and **Open crown** cut openings outside the two panels. Files up to version 5 open with both off.
  - **Shelf and crown** chooses their pattern. *Same pattern* uses the pattern of the panels with its settings. *Staggered grid* cuts Voronoi cells of an even grid with the chosen number of columns and four Lloyd passes. That was the only way in versions 6 and 7, so files up to that version open with it. The control is hidden when the panels have the staggered grid.
  - With *Same pattern*, the front and rear patterns run on over the crown, each to the highest line, where one rib joins them. The panel frame is extended in true lengths along the finished crown, so there is no border at the fold. Large random and Poisson-disk cells there get the lower roof target below.
  - Roofs near the crown are measured on the outer face of the finished bend. Openings whose roof exceeds 5.6 mm get narrower in steps of 5%, down to 40%, and stay solid if that is not enough. This turns full circles into upright ellipses there.
  - **Shelf openings** scales the size of the openings in the shelf, in both patterns. At 100% they are as large as on the panels, or follow Columns with the grid.
  - The shelf openings end 5 mm before the bend next to the back. Thin books rest on this strip, and the peak stress is in the bend.
  - With the staggered grid, the crown openings lie between the frames of the two panels, in true lengths on the finished crown, whose radius grows towards the sides. They cross both folds. Their roofs are aimed at 4.95 mm, because a bridge on a curve sags more.
  - Openings of the staggered grid in the shelf and crown whose estimated roof on the finished stand exceeds 7.7 mm stay solid. This happens where a deep crown falls steeply.
- **Wall profile** chooses how thickness varies from the lip to the rear foot. *Light* comes from the [structural study](FEM.md#light-stand). *Light with side ribs* keeps 60% of it on the panels and 72% at the crown, but at least 1.65 mm, and is meant for ribs of about 2.5 mm along the whole side. *Experiment 18* is the earlier ramp, used by files up to version 5.
- **Thickness curve** shows a graph of the wall thickness below the stand, from the front edge to the rear foot, without the side ribs. Pointing at it outlines the same section on the stand.
  - Dragging a point copies the current profile into a *Custom curve* of 33 thicknesses between 1.2 and 5 mm, and changes that. The points sit closer together where the built-in profiles bend, and the copy is within 0.15 mm of them, or 0.11 mm for the two light ones. Neighbours within 35 mm follow with a smooth weight.
  - The values are thicknesses at 100% **Panel thickness**. Their positions stretch with the stand like the built-in profiles. The lip and the end of the rear foot are fixed, because the logo and the rounded edge need them.
  - Another wall profile leaves the curve out of the design file. The app keeps it until it closes, and *Custom curve* brings it back.
  - A hand-drawn curve has no strength check of its own. Use **Run FEM**.
- **Side ribs** thickens the two side borders, only on the face away from the book, so the book still rests on a flat face. The ribs start behind the line where the lower bend touches the table. **Rib length** ends them before the rear foot, or fades them out over the lower 60% of the front panel. Files up to version 8 open without ribs.
  - Each rib slopes down to the panel at about 30°, over 2.7 mm per mm of height. A steeper slope lengthens the roofs of the openings that cut it.
  - The crown already leans over in the sideways print, so the slope is gentler there. Under a deep crown it would get wider than 20 mm, and the rib gets lower instead.
- **Front lip** off ends the shelf in a rounded edge at the same depth, which also removes the logo. **Logo** off removes the inlay and the rise behind it, as in experiment 15.

 Panel thickness scales the wall profile with a transition at the feet. Rim rounding scales the displacement from the 64-pass kernel. Roof target controls the correction of planar cells before rounding. Export checks connected downward patches shallower than 45° on the final outer surface against 8 mm. With an open shelf or crown each roof is measured along its own direction, otherwise along the panels. This is a geometric warning, not a hard optimization constraint. The logo colour is represented by a separate solid sharing the body's interface. Single-material STL uses the continuous exterior.

## Jobs and checks

The window debounces edits for 280 ms. A QProcess starts a fresh worker with a parameter snapshot. New edits cancel stale preview jobs. Exports lock geometry controls and copy a completed file to the destination using a temporary sibling and replace. The rough viewport and the full model use the same site generation. The preview refines the lip around the logo, coarsens the perimeter and uses four intervals around the rim. Export uses quadratic surface refinement and sixteen intervals. The preview mass is indicative. Solid PLA uses 1.24 g/cm³.

The light stand has 343 openings, 79.344 g, 109.83 × 159.80 × 150 mm and 7.18 / 7.22 mm maximum roof spans. Experiment 18 reference values are 280 openings, 114.924 g, 116.71 × 183.14 × 150 mm and 7.01 / 7.09 mm maximum projected roof spans. Inspect new parameter combinations in the slicer. Directed-edge, Euler and volume checks do not exclude every self-intersection. 3MF files keep the usual position on a 256 mm bed and centre a stand that would leave it. The largest one, 234 × 240 mm, leaves no room for a prime tower. Batch layout and physical validation remain outside this prototype.

A worker can also be run from the root using a scratch directory with a project saved as design.json. Each run replaces its output files within that directory.

```sh
.venv/bin/python -m bookstand.worker outputs preview
.venv/bin/python -m bookstand.worker outputs 3mf
.venv/bin/python -m bookstand.worker outputs stl
```

## View navigation

The view turns with a virtual ball like the trackball of MeshLab, written independently of its source. The ball is centered in the view and its diameter is 4/7 of the view height. The pointer grabs a point of the ball, which then follows it. Beyond 45° a hyperbolic sheet continues the sphere, so a drag outside the ball keeps turning the stand smoothly. The rotation depends only on where the drag started and where the pointer is now, so going back to the start restores the view. The other gestures also follow MeshLab, including the wheel direction: scrolling up makes the stand smaller. Double-clicking a point centers it and enlarges the view by 1.25.

## Photorealistic pictures

**Render** starts bookstand.render as a job, like an export. It reads design.json and view.json from the job folder, builds the full resolution mesh and writes render.png, 1920 pixels wide. It uses the first Mitsuba variant that runs: metal_ad_rgb on the Mac's graphics processor, llvm_ad_rgb if an LLVM library is found, or scalar_rgb, which needs nothing else.

- **Camera.** The editor has a parallel projection and the render a perspective one, from 900 mm or more. The nearest point of the stand or book has the same size in both, and everything else looks slightly smaller in the render, so nothing visible in the editor is cut off.
- **Setting.** Paper that curves up behind the stand, one large soft light from the left and a weaker one from the right. They follow the camera. Seen from below there is no paper, because it would hide the stand. In the Print view the stand lies on its side without the book.
- **Materials.** The plastic has 0.2 mm printed layers, as shading only. The layer height, colours and gloss are illustrative and are not read from the print settings. The spine and back of a book take the colour at the left edge of its cover unless there is a picture of the spine.
- **Quality.** SAMPLES in render.py trades grain for time, in proportion. There is no denoiser.

## Current design analysis

The [FEM guide](FEM.md) explains the Gmsh solid model, the CalculiX worker, interactive controls and numerical comparisons. The solid model shares profile, pattern, rim and lip geometry code with the printable mesh.

## Example books

bookstand/books.json lists the examples. To add one, append an entry with name, width, height and thickness in mm and grams. cover is optional: the path of a picture of the front cover, upright, cropped to its edges and with the proportions of the book. spine is an optional picture of the spine, on the left of the cover. A book without a picture gets a plain cover. The repository is public, so it holds only degraded pictures: 400 px wide, enlarged to 1600 px, with the diagonal watermark "Low res sample for research purpose". A spine is reduced in the same proportion as its cover. Keep the original photos out of the folder. The book is part of the analysis settings, not of the design file.

## Structural references

![Archived experiment 14 with fixed rear foot](field.png)

The FEM selector reads experiment 13 and 14 boundary meshes from Experiments/14-graded/meshes. The reference mesh temporarily replaces the design in the viewport. The parameter panel remains associated with the editable design. Editing returns to preview. Imported triangular PLYs must have von_mises_MPa or quality in MPa. Optional displacement_mm stores the displacement magnitude. Files with ux, uy and uz also support deformation inspection.
