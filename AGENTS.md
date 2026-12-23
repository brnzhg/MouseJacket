# Agent notes

- Python via uv (pinned 3.12; build123d's OCP kernel has no 3.14 wheels). Run modules with `uv run python -m mousejacket.<module>`.
- Pipeline: `align_scan` (rarely; only for comparing to the clay) → `cavity` (inside, only when fit settings change, ~50 s) → `jacket` (outside from `body.py`, minus cavity) → `check`. The bottom edge follows the base crease ring (`ridge.py`, cached in `data/ridge.npy`). Run `check` after any geometry change; it must end in PASS. It reads the STEP back and meshes it like a viewer would; a watertight STL alone doesn't prove the solid is good.
- Frame: mm, Z up (desk at Z=0), −Y = front/buttons, +X = thumb side.
- In `body.py`, cut the base first, then the front, then round edges; the kernel gives broken solids in other orders. Keep `BODY_TIP` well below the base cut, or the dome's closing point leaves a degenerate face that viewers drop. `jacket` stops on a broken solid and prints a note if a rounding was reduced or skipped.
- Compare side-profile changes (constant-x slices) as well as `scripts/compare_clay.py` (constant-y).
- Change design through `params.py` where possible. Read "Design intent" in README.md before changing geometry.
- Binaries (stl/step/glb/ply/npz) go through git LFS (see `.gitattributes`).
- Blender (MCP or `blender -b`) is handy for viewing. `scripts/make_envelope_blender.py` rebuilds `reference/lift_envelope.stl`.
- Printing uses the [p1s](https://github.com/brnzhg/p1s) command: `p1s slice out/jacket.stl --profile slicer/pla-jacket.toml --name mouse-jacket -o out/slice`, then `p1s print out/slice/mouse-jacket.gcode.3mf --spool A2`. First make sure the plate is clear: check a `p1s snapshot`, and ask, because a finished print can be below the camera's view. Then watch the print. Print it sitting as on the desk: standing on its back it fell over at layer 300. Prefer a print that succeeds over saving filament.
