# MouseJacket

A 3D-printable jacket for the Logitech Lift. It thickens the palm and thumb areas to fit my hand.
It's modelled in build123d from a scan of the mouse with clay pressed on (`mouse_scan.glb`).

![The jacket (white) on the mouse, seen from the finger side and the thumb side](docs/jacket.png)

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
To redo the picture above, run `blender -b --python scripts/render_readme.py`.

Design settings are in `src/mousejacket/params.py`. `reference/lift.stl` is the
bare mouse: a scan from my Onshape prototype (document `af03a1a2d160ef44d89cd92a`), whose jacket
fits the real mouse. It's remeshed evenly and moved into this project's frame, which leans about
3° from the desk, so the mouse's flat base isn't exactly level in it.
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

- **Seen from the thumb side, its top follows the shape of the clay's curve** (`PLATFORM`): nearly
  level for about 20 mm behind the back button, then it rolls over and down into the palm, so
  the base of the thumb rests low. It must not slope near the buttons.
- The level part is at Z ≈ 55, to try a lower thumb. The first prints had it at the clay's
  height, Z ≈ 60, and felt good. The palm end stayed put, so the roll is now gentler.
- Across the mouse it's level: at right angles to a vertical plane down the middle. The outer
  edge has only a small rounding at the front and a softer one at the back.
- It sticks out about 13 mm from the mouse's side and reaches forward to just behind the back
  button. The clay's ledge is narrower (about 6 mm). The Onshape prototype is
  wider (about 17 mm). Bigger or lower is fine.
- **Nothing covers the mouse's crest above the platform.** The clay was worked away there. Any
  material there fills the thumb's space and makes the platform disappear.
- Beside the crest the scoop's wall is upright. Toward the back it leans away (`SCOOP_WALL`), so
  the base of the thumb rolls over into the palm without a ridge.

### Overhang over the click buttons

The clay stops where the click buttons begin, because clay can't float over a button. The
jacket carries on about 1 cm further (`PALM_FRONT_Y`) and curls down toward the buttons
(`LIP_*`). It supports the fingers and avoids a sudden vertical face. It **hovers**: there is
always a gap under it (`BUTTON_GAP`), so it never touches a button. The small round button behind the
wheel sits in a notch in the overhang's front edge (`ACTION_HOLE_RADIUS`).

### Bottom edge

The Lift has a crease ring where its lower base section flares out. The jacket **stops at
that ridge** (`RIDGE_OFFSET` above it, fitted in `ridge.py`). Going below it doesn't help the
ergonomics.

The hand doesn't touch the rim, so it can be as thick as it needs to be. Keep it at least 2.5 mm thick
from the thumb platform round to the palm (the low points of `BODY`); it was once 0.6 mm there.

### Fit

The inside follows the Lift closely: `CLEARANCE` off the housing, more over the click buttons.
It's 0.5 mm, for grip on the mouse, and that print came out well; 1 mm also fits, more loosely. If it changes, change `BUTTON_GAP` and `BUTTON_EDGE_GAP` the
opposite way, so the overhang stays about 2.5 mm above the click buttons.

The very first full print was too small: it used a CAD model of the Lift that was up to
1.5 mm too slim and had the click buttons' rear edge 8 mm too far back, so the overhang ended right where the buttons start. Measure the mouse only on
`reference/lift.stl`.

`check` must end in PASS after any change: at least 60% of the intended gap everywhere, and a solid without
holes in both the STEP and the STL.
