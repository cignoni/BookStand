# One-piece sideways-print stand

`book_stand_one_piece.scad` is a parametric one-piece alternative to the flat-pack model. `exports/book_stand_one_piece.stl` is already oriented for printing sideways: the side-profile shape is on the bed and the 150 mm width is the print height. `exports/one_piece_assembly.png` shows the stand in use. No assembly or cable ties are needed.

The shelf is perpendicular to the leaning back. Broad surfaces support the book, and a grid of small diamond openings and a larger rear opening reduce material while leaving broad book support. The openings taper at no more than 45 degrees from the print direction; the model is intended to print without supports. Check the slicer preview for the chosen layer height and settings before printing.

Default dimensions are approximately 150 mm wide, 180 mm high, and 111 mm deep. The side profile occupies about 111 × 180 mm on the bed and rises 150 mm while printing. Two copies should fit side by side on a nominal 256 × 256 mm bed, subject to slicer keep-outs, spacing and brim. Print one first: the tall, thin walls can be sensitive to bed adhesion, wobble and cooling. Start with PLA, a 0.4 mm nozzle, 0.2 mm layers, 3 walls, and a brim if needed. Avoid placing the model in the standing orientation for printing. If the brim makes two copies too large, reduce it or print one at a time.

The rendered solid volume is approximately 152 cm³, equivalent to about 189 g of solid PLA at 1.24 g/cm³. Actual use and time depend on slicing settings. This is more material than the earlier skeletal frame but avoids assembly. The broad surfaces may allow partial nesting when stored; exact fit and stability need physical testing, and no positive stacking feature is built in.

Open the source in OpenSCAD to change dimensions; choose `print` or `assembly` in the Customizer. Render with F6 and export the print view to STL. After changing dimensions, check that the diamond openings leave sufficient material and remain printable. This is an untested prototype, not a load-rated stand; verify stability and strength with the intended book.
