# 18 · Equal spacing

[Multipart 3MF](exports/Falesiana.3mf) · [Body](exports/stand.stl) · [Monogram](exports/monogram.stl)

![Revised logo](exports/detail.png)

The **f** follows the supplied SVG without stroke expansion. The copyleft symbol uses concentric circles centred on the original ring with its mean diameter. The outer stroke, gap, reversed C stroke and opening each measure 0.68 mm. The pocket and inlay are 0.80 mm deep. Both parts have changed since experiment 17. Use the matched pair.

In Bambu Studio assign Stand and Monogram to separate filaments. If needed, import both STLs together as a single object with multiple parts. Inspect the thin crossbar in the sliced preview. The CLI reported manifold geometry. Colour mapping, slicing and physical print were not tested.

Use the experiment 17 environment. Run `python inlay.py`, `python measure.py` and `python package.py` here. WIDTH controls the four equal dimensions. The measurement script verifies the exported insert along three radii. Run `blender -b -P render.py` for the previews.
