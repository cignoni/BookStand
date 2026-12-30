# BookStand Studio working notes for coding agents

The product is BookStand Studio. The directory is BookStand and the Python package is `bookstand`. Keep implementation notes in [doc](doc/README.md). This file records working agreements, adapted from the sibling MeshLab2 project.

## Working agreements

**Git belongs to the maintainer.** Never run state-changing Git or remote commands. This includes initialization, staging, commits, stash, checkout, worktrees, submodule updates, tags and pushes. The maintainer alone performs Git writes. If a repository exists, inspect its state with read-only commands before and after the task. Preserve unrelated work. Compare against a baseline with read-only operations.

**Handover.** Identify the files or directories changed, include a suggested commit message, and say which checks ran and which did not. Distinguish automated geometry tests, windowed tests, slicer inspection and physical print checks.

**Least code wins.** Reuse the shared geometry routines and parameter definitions. Fix faults at their source. Keep computational code usable without the GUI. Avoid preset-specific workarounds, silent failures and duplicated constants. Keep geometric units and load assumptions explicit.

**Respect the archive.** Preserve numbered experiments and their relative paths. For reorganizations record a source-to-destination map in doc, verify the actual contents and check consumers before moving files. Preserve distinct algorithm variants for comparison. Document algorithmic choices and ask about ambiguous conventions when they matter.

## Development

- Use the project-local .venv. Run `.venv/bin/python -m bookstand` from the root. See README.md for setup.
- Keep Qt and VTK on the UI thread and long-running computations in isolated jobs. Do not write to Experiments during an app run. Large scratch files belong in ignored outputs or a temporary directory.
- Test parameter validation, then exercise the changed pipeline with defaults and a variation. Check numerical behavior against the reference experiment. Use `.venv/bin/python -m unittest -v` for the core suite and `.venv/bin/python -m tests.gui_smoke` with a real display for viewport changes.
- Archive data is labelled by experiment. Never show an earlier stress field as a new calculation or describe geometric bridge checks as physical validation.
