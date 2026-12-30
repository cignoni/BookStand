# 05 · Willow

[OpenSCAD source](willow.scad) · [Single STL](exports/willow.stl) · [Four-copy STL](exports/willow-four.stl)

![Willow in display orientation](exports/display.png)

The shelf and back remain perpendicular. The shelf has 40 mm of flat contact between the curves. The 5 mm bends at the lip and shelf and the 7 mm crown are measured at the wall centre. Both feet touch the same plane. Leaf openings leave an 8 mm central spine and an unbroken shelf.

The 2.4 mm wall saves material but may flex more than experiment 04. Rounded bends may reduce local stress. Check the book's lower corner against the fillet and test for spreading under load before printing a batch.

## Printing

Print sideways as supplied. Start with one copy, PLA, a 0.4 mm nozzle and 0.2 mm layers. Inspect the closing edges of the leaves in the slicer with supports off. Solid PLA equivalent is 128 g per stand.

The four-copy layout occupies 241.4 × 221.1 mm and rises 150 mm. Keep the arrangement and print all copies by layer. The closest walls have about 2.6 mm clearance. Check plate exclusions and avoid brims that join adjacent parts.

![Four nested profiles on the print bed](exports/plate.png)

## Customizing

In OpenSCAD adjust `bend`, `crown` or `wall`. Switch off `leaves` for a continuous sheet. Export `print`, `batch` or `four` for one, two or four copies. Recheck spacing after edits. The `nested` view shows the 41 mm offset used for printing. Stored stands may settle closer together.

![Three stands with space between them](exports/nested.png)
