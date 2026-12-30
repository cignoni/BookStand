# BookStand Studio · Proposed implementation plan

**Decision proposed** — A local desktop application using Python, PySide6 with Qt Widgets and PyVistaQt with VTK. Keep the computational library usable from Python and the command line. Prototype on the current Mac first. Preserve experiments 01–18 as reproducible references.

## What the first session should feel like

Open experiment 18, drag the site count and rib width, and see the openings change. Switch between the upright and print orientations. Inspect the longest shallow roof in either direction. Pin this revision, run both supports, click a stress hotspot and inspect the corresponding rib. Start a constrained search, compare the lightest feasible candidate against the pinned design, and export a matched body and inlay.

| Left inspector | Central viewport | Right inspector |
|---|---|---|
| Preset, dimensions, shelf and lip | Upright, print, developed panels, section | Mass, footprint, clearance and bridge warnings |
| Sites, Lloyd weighting, symmetry, curvature | Sites, cells, rib identifiers, colour parts | Selected cell or edge and its local overrides |
| Wall profile, smoothing and logo | Stress, displacement, deformed shape | Load case, scale, maximum, percentile, probe |
| Load, material, mesh and search limits | Linked before and after cameras | Candidate history and feasibility |

Bottom strip with current revision, active job, stage, cancellation and solver log. Distinguish preview, checked print mesh and analysis mesh. Show a stale badge when an edit invalidates results.

## Toolkit options

| Route | Best fit | Main cost |
|---|---|---|
| Python + PySide6 + PyVistaQt | Local engineering workstation, scientific field inspection, shared Python objects | VTK distribution size and macOS packaging tests |
| Python + FastAPI + TypeScript + Three.js | Browser access and future shared design sessions | Additional language, mesh transport and scientific visualization work |
| C++ + Qt + VTK, binding Python via pybind11 where useful | Native distribution and integration into an existing C++ environment | More build and binding work, potential duplication of existing Python algorithms |

The decision gate is a prototype that displays the full experiment 18 mesh, colours an existing stress PLY, and remains responsive while cancelling a worker. Benchmark before moving numerical code to C++. See [Qt embedding](https://qt.pyvista.org/usage.html), [scalar rendering](https://docs.pyvista.org/api/plotting/_autosummary/pyvista.plotter.add_mesh) and [Qt process management](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QProcess.html).

## Refactoring map

| Existing work | New responsibility |
|---|---|
| 01–05 | Historical OpenSCAD designs, original controls via adapter, assembly previews and exports. Keep flat-pack contact modelling separate. |
| 06–07 | Centreline, local coordinates, thickness functions, fast shell model, solid mesh, reactions and field export |
| 08–11 | Site relaxation, stress weighting, per-edge widths, section rounding, arch options and bridge checks |
| 12–15 | Reversible roofs, silhouette deformation, graded and uniform density, smooth curve constraints |
| 16–18 | SVG import, spacing rule, engraving, complementary solids and multipart packaging |

Create a package under src/bookstand with modules for parameters, profile, patterns, surface, print checks, branding, FEM, search, project storage, workers and UI. Remove working-directory imports, module-level mutable models, import-time file reads and hard-coded dimensions. Pass explicit parameters and geometry between stages. Share the profile, deformation and rounding functions across print and analysis. Name every approximation.

A saved project contains versioned JSON, seed, source SVG, resolved sites and edge widths, material and load assumptions, plus a revision history. Store generated arrays and large meshes separately. Cache by inputs, code and solver versions. Reuse an existing field only on compatible geometry. Make a change to colour independent of the structural solve. Geometric pocket changes require a new check or explicit simplification.

## Delivery sequence and acceptance checks

1. **Baseline and environment.** Lock a compatible Python environment and configure CalculiX outside temporary directories. Test Gmsh, CCX and rendering on the Mac. Inventory all experiments and archive reference metrics, including mesh conventions, support reactions and file units. The existing Python and CCX installations are under /private/tmp.
2. **Standalone engine.** First reproduce 15 and 18 from a clean working directory. Check 280 openings, 90° shelf, about 114.3 and 114.9 g respectively, both roof projections within 8 mm and three 0.68 mm logo dimensions. Verify watertightness and coincident material interfaces. Add tests for invalid dimensions and disconnected ribs.
3. **Interactive editor.** Add preset selection, typed units, sliders, undo and redo, save and reopen. While dragging update a simplified preview. Rebuild a checked surface on demand. Cancel obsolete jobs and keep the last valid model visible. Include STL, multipart 3MF and geometry checks here. Port remaining pattern families incrementally and label historical presets by actual editability.
4. **Structural analysis.** Run Gmsh and CalculiX in isolated job folders, with progress, cancellation, timeout, log and deck retention. Reproduce 07 and 14 before interpreting new results. Compare grip and slide separately under the same book weight, verify force balance and mesh refinement, and report peak and area-weighted p99 von Mises stress, displacement and reactions. Save PLY point fields in MPa and mm. Label isotropic linear elasticity, approximate contact and any omitted logo detail. Never present an untested FDM strength guarantee.
5. **Optimization.** Minimize volume at fixed density. Let the user lock dimensions and define minimum feature size, bridge limit in both directions, stress and displacement limits for each support. Start with fixed sites and stress-guided changes to individual ribs and the wall profile. Evaluate each candidate again. Then enable stress-weighted Lloyd motion and density changes, remapping widths after topology changes. Reject invalid candidates before solving. Keep feasible results and rejection reasons. Recheck finalists on a finer mesh and the final rounded print surface. Report when no candidate meets the constraints.
6. **Production and distribution.** Add batch nesting with plate, purge tower and clearance controls. Verify the matched parts and filament assignments in the slicer. Test a clean macOS install with dependencies and license notices. Save a reproducible headless command for every GUI run.

## Scope of the first release

Prioritize a complete edit → check → solve → optimize → compare → export path for the one-piece Voronoi family. Keep every earlier design accessible. Multi-part contact FEM, simulation of layer bonding and automated printer control are separate projects. Mesh checks and solver results require physical validation before load ratings or production batches.
