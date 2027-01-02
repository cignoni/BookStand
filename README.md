# BookStand Studio

A local PySide6 and PyVista editor for a one-piece, sideways-printed book stand. The default is a light stand of 79 g, 160 mm high, with 343 curved openings that continue over the shelf and the crown, side ribs and walls thickened only where the [structural calculation](doc/FEM.md#side-ribs) needs it, and a flush, two-material Officina Falesiana monogram. It derives from [experiment 18](Experiments/18-equal-spacing/README.md), 115 g and 183 mm high, which one button restores.

![BookStand Studio editing the light stand](doc/editor.png)

## Run

On the configured Mac, double-click **BookStand Studio.command** in Finder. From the project root you can also run

```sh
.venv/bin/python -m bookstand
```

For a new checkout use Python 3.13 and a local virtual environment. The direct dependency versions were tested on Apple Silicon.

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m bookstand
```

## Try a design

1. Hover a control, or click the small **i** next to its name, to read what it does. Under **Profile** set the size and tilt, and switch the front lip off for a plain shelf. Under **Finish** the logo can be switched off too.
2. Under **Lattice**, choose a **Pattern**: the staggered grid, a diamond grid, random points, a maximal Poisson-disk distribution or tangent circles. Each shows its own controls. With the grid, change Rows from 14 to 12. The opening count updates immediately and the background job rebuilds the preview after a short pause. The mouse works as in MeshLab: drag to rotate, Command-drag (Ctrl-drag elsewhere) or middle-drag to pan, scroll or Shift-drag to zoom, and double-click a point to center it. A right click on an FEM field reads its value. **Open shelf** and **Open crown** cut openings there too. The chosen pattern runs on over the crown and into the shelf. With another pattern than the staggered grid, **Shelf and crown** can bring the grid back there, and **Shelf openings** sets their size in the shelf.
3. Use **Finish** to choose the wall profile and vary panel thickness, section rounding and the logo. **Thickness curve** shows the wall thickness in a graph, where you can drag its points. Choose **Logo** to inspect the equal stroke and gap. **Print** shows the sideways build direction. **Book** shows the book chosen under FEM, and **See-through** the areas it loads.
4. **Save as** stores the design parameters in JSON. **Open** restores them, and files from earlier versions rebuild the same stand as before. **Light stand** and **Experiment 18** at the bottom restore the two designs. Edits are in memory until saved.
5. Open **FEM**, choose a **Book** or enter the size and mass of your own, and click **Run FEM**. The generic load of the earlier experiments is the default. Select the support case, switch between stress and displacement, right-click to probe, and vary **Deform**. The [FEM guide](doc/FEM.md) covers solver setup, assumptions and saved results. CalculiX is installed locally on the configured Mac. On a new machine provide the solver executable via CCX or PATH. Optimization is planned.
6. Return to **Design preview** and choose **Export print**. A full rebuild checks mesh closure and the longest shallow roof in each print direction. Choose **3MF** for the separate body and monogram or **STL** for a single solid with the inlay filled flush. Check filament assignments, fine details and support paths in your slicer. A geometric check cannot predict sag or load capacity.

7. **Render** makes a photorealistic picture of the current view, with the book if it is shown, and opens it in a window where it can be saved. It uses [Mitsuba 3](https://www.mitsuba-renderer.org) on the graphics processor of a Mac with macOS 15 and an M1 or newer. Elsewhere it runs on the processor and takes several minutes.

## Project map

- [Design documents](doc/README.md) include [current architecture](doc/PROTOTYPE.md) and the [longer-term plan](doc/APPLICATION_PLAN.md).
- [Experiments](Experiments/README.md) preserves the 18 historical designs. Keep the SVG and four experiment 14 reference PLYs available. Large generated prints, other PLYs and solver archives are ignored by default, so some historical download links are local only.
- [Agent working agreements](AGENTS.md) reserve Git writes for the maintainer.

## Verification

```sh
.venv/bin/python -m unittest -v
.venv/bin/python -m tests.gui_smoke
```

The second command opens a native window and requires a display. An optional output directory captures screenshots.
