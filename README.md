# MouseJacket

A 3D-printable jacket for the Logitech Lift. It thickens the palm and thumb areas to fit my hand.
It's modelled in build123d from a scan of the mouse with clay pressed on (`mouse_scan.glb`).

**Print:** `out/jacket.stl` (CAD solid: `out/jacket.step`).

```sh
uv run python -m mousejacket.cavity   # inside: the Lift, offset for clearance (data/)
uv run python -m mousejacket.jacket   # build123d solid -> out/
uv run python -m mousejacket.check    # clearance to the mouse and buttons
uv run python scripts/compare_clay.py # cross-sections: jacket vs clay vs mouse
```

**View:** open OCP CAD Viewer in VS Code, then run `uv run python -m mousejacket.view`. It shows
the last built jacket on the mouse. Add `--build` to preview the current `params.py` without
saving to `out/`.

Design settings are in `src/mousejacket/params.py`. `reference/` holds the Lift parts,
taken from a public Onshape model (document `ad0e75829774099d0f26cc60`).
Large files are stored with git LFS.

## Design intent

**Simple, broad shapes.** The clay scan is a rough guide for size, not a surface to copy.
Earlier versions offset the mouse by the scanned clay thickness; that kept the clay's lumps and
blurred the features that matter. The outside is now two shapes, both in `body.py`:

1. **Dome** (`BODY`): one smooth loft through a small table of hand-set points. The palm side
   roughly follows the clay.
2. **Scoop** (`PLATFORM`, `SCOOP_WALL`): a smooth cut running front to back that makes the
   thumb platform.

Their meeting edge is rounded while the surface is computed (`SCOOP_ROUND`), so the outside is
one continuous surface. A CAD fillet can't build that edge.

Change the shape by editing those numbers. Don't add fields, smoothing passes or patches.

### Thumb platform

The most important ergonomic feature. It's a flat ledge behind the back/forward buttons that
the thumb sits **on**, so it must stay clearly defined.

- **Seen from the thumb side, its top follows the clay's curve** (`PLATFORM`): nearly level
  (Z ≈ 60) for about 20 mm behind the back button, then it rolls over and down into the palm, so
  the base of the thumb rests low. It must not slope near the buttons. The roll starts a little
  earlier than in the clay and sits 2–3 mm lower.
- Across the mouse it's level: at right angles to a vertical plane down the middle. The outer
  edge has only a small rounding at the front and a softer one at the back.
- It sticks out about 13 mm from the mouse's side and reaches forward to just behind the back
  button. The clay's ledge is narrower (about 6 mm). A rough Onshape prototype (document
  `af03a1a2d160ef44d89cd92a`) is wider (about 17 mm). Bigger or lower is fine.
- **Nothing covers the mouse's crest above the platform.** The clay was worked away there. Any
  material there fills the thumb's space and makes the platform disappear.
- Beside the crest the scoop's wall is upright. Toward the back it leans away (`SCOOP_WALL`), so
  the base of the thumb rolls over into the palm without a ridge.

### Overhang over the click buttons

The clay stops where the click buttons begin, because clay can't float over a button. The
jacket carries on about 1 cm further (`PALM_FRONT_Y`) and curls down toward the buttons
(`LIP_*`). It supports the fingers and avoids a sudden vertical face. It **hovers**: there is
always a gap under it (`BUTTON_GAP`), so it never touches a button. The small action button sits
under the overhang and has an access hole (`ACTION_HOLE_RADIUS`).

### Bottom edge

The Lift has a crease ring where its lower base section flares out. The jacket **stops at
that ridge** (`RIDGE_OFFSET` above it, fitted in `ridge.py`). Going below it doesn't help the
ergonomics.

### Fit

The inside follows the Lift closely: `CLEARANCE` off the housing, lifted over every button.
`check` must end in PASS after any change: positive clearance everywhere, and a solid without
holes in both the STEP and the STL.
