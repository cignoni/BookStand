# Parametric flat-pack book stand

An open-frame book display with an inclined shelf perpendicular to the back and a perforated book-support panel. Two side frames and two crossbars assemble with half-lap joints. The separate panel is secured to the sides with four small cable ties, and gives the book broad support while keeping the print light. No print supports are required.

## Files

- `book_stand.scad`: editable OpenSCAD model; set `view` to `plate`, `panel`, `assembly`, `side`, or `crossbar` in the Customizer.
- `exports/book_stand_plate.stl`: the two side frames and two crossbars laid out flat.
- `exports/book_support_panel.stl`: one perforated panel, printed separately.
- `exports/assembly.png`: assembled illustration; the panel is shown without cable ties.

## Default dimensions

The stand is 150 mm wide, 180 mm high, and 110 mm deep. The back leans approximately 10° from vertical; the shelf slopes down towards the back at the complementary angle, so the two support surfaces meet at 90°. The lip is 30 mm above the table, with less height above the inclined shelf. The panel is 150 × 150 × 1.2 mm. The sides sit 130 mm apart, centre to centre. Exact usable book depth is less than the nominal 50 mm shelf dimension due to member thickness and panel placement.

The frame plate is 225 × 214 mm. The panel needs a separate 150 × 150 mm area; several panels can be printed on a larger plate or arranged in the slicer. Both layouts fit individually on a nominal 256 × 256 mm bed, subject to slicer keep-out areas and any brim. To batch print, duplicate and arrange parts in the slicer; one frame plate plus one panel makes a stand. Do not scale the STL to change dimensions: edit the parameters and re-export so joint clearances and thickness remain controlled.

The flat components can be stacked compactly for storage and shipping before assembly. The assembled stands are not designed to nest: the crossbars and attached panel prevent one from sliding inside another. They can be disassembled by removing the cable ties.

## Print and assembly

1. Start with PLA, a 0.4 mm nozzle and 0.2 mm layers. Try 3 walls and 4 top/bottom layers for the frame. Print everything flat without supports. The thin panel is intended to be solid over its 1.2 mm thickness. PETG is an alternative, but may need different fit clearance. Use a brim if narrow parts lift; it can increase required plate area.
2. Slide the two bars into the bottom-open slots of both side frames, with the bars' slots facing upward. The side frames should be parallel with the lips facing the same way. Seat each joint fully, keeping the parts square. A small gap at the centre of each joint is intentional.
3. Set the panel against the front faces of the inclined side struts, with its bottom edge resting on the sloping shelf. Loop a small cable tie through each hole and around the nearby side strut, then tighten gently. Four holes are provided, two at the top and two at the bottom. Check that the ties do not interfere with the book; trim the tails.
4. Test one joint before committing to a batch. Change `fit_clearance` (default 0.30 mm total added slot width), export again, and adjust for the printer and filament. Avoid forcing a tight joint; light filing or a small increase in clearance can help. A loose joint can be secured with a suitable adhesive.
5. Test with the intended book on a stable surface before unattended use. This lightweight display is a starting point, not a load-rated product; heavy or unusually thick books may require wider struts, thicker parts, a deeper foot, or additional retention.

In OpenSCAD, open the source, choose a view, render (F6), then export as STL. Parameter changes can affect fit and plate size. If changing the panel height or stand geometry, check that the tie holes still line up with the inclined struts.
