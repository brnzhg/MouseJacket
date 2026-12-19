# MouseJacket

A 3D-printable jacket for the Logitech Lift. It thickens the palm and thumb areas to fit my hand.
It's modelled in build123d from a scan of the mouse with clay pressed on (`mouse_scan.glb`).

**Print:** `out/jacket.stl` (CAD solid: `out/jacket.step`).

```sh
uv run python -m mousejacket.fields   # scan -> thickness field -> cross-sections (data/)
uv run python -m mousejacket.jacket   # build123d solid -> out/
uv run python -m mousejacket.check    # clearance to the mouse and buttons
```

Design settings are in `src/mousejacket/params.py`. `reference/` holds the Lift parts,
taken from a public Onshape model (document `ad0e75829774099d0f26cc60`).
Large files are stored with git LFS.
