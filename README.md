# BookStand Studio

A local PySide6 and PyVista editor for a one-piece, sideways-printed book stand. The default is [experiment 18](Experiments/18-equal-spacing/README.md), with 280 curved openings and a flush, two-material Officina Falesiana monogram.

![BookStand Studio editing experiment 18](doc/editor.png)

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
2. Under **Lattice**, choose a **Pattern**: the staggered grid, a diamond grid, random points, a maximal Poisson-disk distribution or tangent circles. Each shows its own controls. With the grid, change Rows from 14 to 12. The opening count updates immediately and the background job rebuilds the preview after a short pause. Drag to orbit, Shift-drag to pan and scroll to zoom.
3. Use **Finish** to vary panel thickness, section rounding and the logo. Choose **Logo** to inspect the equal stroke and gap. **Print** shows the sideways build direction. **Book** shows the book chosen under FEM, and **See-through** the areas it loads.
4. **Save as** stores the design parameters in JSON. **Open** restores them. Edits are in memory until saved.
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
