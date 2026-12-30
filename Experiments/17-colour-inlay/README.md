# 17 · Two-colour Falesiana

[Multipart 3MF](exports/Falesiana.3mf) · [Body STL](exports/stand.stl) · [Logo STL](exports/monogram.stl)

![Inlay](exports/detail.png)

The logo fills a 0.80 mm deep pocket. The three disconnected strokes share one material assignment. The body and monogram meet on identical triangles. Print them together in the supplied sideways orientation.

## Bambu Studio

1. Load the 3MF as geometry and select your actual printer, nozzle and two compatible filaments. Expand the object. Assign Stand to filament 1 and Monogram to filament 2. The blue and warm ivory render is a colour suggestion.
2. If the parts are merged, select both STLs in a single import and choose one object with multiple parts. Keep the relative positions. Dropping the monogram to the plate separately breaks alignment.
3. Preview the two colours around Z 69.70–80.30 mm. Check that the narrow gaps around the spiral and the cross stroke survive slicing. Confirm filament selection and purge volume before printing.
4. For batches, duplicate the assembled object at the same Z and print by layer. Leave space for the prime tower. Aligned copies can share filament changes.

![Full stand](exports/display.png)

The Bambu Studio CLI loaded both meshes and reported 92,706 mm³ total. It reported one active filament, so verify the assignments manually. The model contains about 114.88 g of body and 0.049 g of accent PLA, excluding purge and tower. The colour band spans about 53 layers at 0.20 mm. Actual tool changes depend on slicing. The exterior passed the 8 mm geometric span check in both directions. No physical or slicing test was performed.

Run `python inlay.py` then `python package.py` here with the experiment 16 environment and sibling folders present. DEPTH controls the pocket in mm. Run `blender -b -P render.py` for previews.
