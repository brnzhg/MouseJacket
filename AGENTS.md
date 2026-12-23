# Agent notes

- Python via uv (pinned 3.12; build123d's OCP kernel has no 3.14 wheels). Run modules with `uv run python -m mousejacket.<module>`.
- Pipeline: `align_scan` (rarely; only for comparing to the clay) → `cavity` (inside, only when fit settings change, ~50 s) → `jacket` (outside from `body.py`, minus cavity) → `check`. The bottom edge follows the base crease ring (`ridge.py`, cached in `data/ridge.npy`). Run `check` after any geometry change; it must end in PASS. It reads the STEP back and meshes it like a viewer would; a watertight STL alone doesn't prove the solid is good.
- Frame: mm, Z up (desk at Z=0), −Y = front/buttons, +X = thumb side.
- In `body.py`, cut the base first, then the front, then round edges; the kernel gives broken solids in other orders. Keep `BODY_TIP` well below the base cut, or the dome's closing point leaves a degenerate face that viewers drop. `jacket` stops on a broken solid and prints a note if a rounding was reduced or skipped.
- Compare side-profile changes (constant-x slices) as well as `scripts/compare_clay.py` (constant-y).
- Change design through `params.py` where possible. Read "Design intent" in README.md before changing geometry.
- Binaries (stl/step/glb/ply/npz) go through git LFS (see `.gitattributes`).
- Blender (MCP or `blender -b`) is handy for viewing. `scripts/make_envelope_blender.py` rebuilds `reference/lift_envelope.stl`.
- Printing: `scripts/print_jacket.py` slices (`slicer/pla-jacket.toml`) and prints on the P1S through `../ShoulderRestWorkbench`; its docstring has the commands. Follow that repo's AGENTS.md "Printing" rules: look at a camera snapshot first and print only on an empty plate, then watch the print. The jacket prints standing on its back so the inside needs no support.
