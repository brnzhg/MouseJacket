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

## Design intent

The clay scan is a **rough guide**, not a surface to copy. The goal is a mostly smooth,
broad-strokes shell that is thicker where the clay is. Thickening very thin spots is fine.
Accuracy to the scan matters only for the features below.

### Overhang over the click buttons

The clay stops where the click buttons begin, because clay can't float over a button. The
jacket should **not** stop there, which would leave a sudden vertical face. It carries on
about 1 cm forward over the buttons, keeping the clay's thickness at the clay edge. It then
rounds down toward the buttons over that distance. It **hovers**: there is always a gap
under it (`BUTTON_GAP`), so it never touches or presses a button. Its job is to support the
fingers and round off the cliff.

- Over the buttons the outer surface must not add the hover gap on top of the thickness.
  Doing that made a step at the button seam. The seam behind the buttons should read as one
  smooth surface (`SEAM_BLEND`, `SEAM_SIGMA`).
- The small action button sits under the overhang, so the overhang has an access hole
  over it (`ACTION_HOLE_RADIUS`).
- Front edge of the overhang: `FRONT_CURVE` (palm side y ≈ −8). How it rounds: `FRONT_ROUND`.

### Thumb platform

Behind the back/forward buttons on the thumb side, the clay forms a **platform where the
thumb rests**. It's the most important ergonomic feature, so it must be clearly defined and
must not be smoothed away.

- It protrudes well out from the mouse's side. Its top is close to a surface at right angles
  to a vertical plane down the middle of the mouse: a shelf the thumb sits on, not a slope.
- It extends forward right up to the thumb buttons (stopping just short of the back button).
- From the back of the mouse, the palm and thumb should wrap smoothly forward onto it.

In the clay (Y slices, Y ≈ 4–34) the shelf top is flat at Z ≈ 61. Its outer face is
near-vertical at x ≈ 20.5, about 6 mm out from the mouse's side. Toward the back it rounds down and
inward.

How it's built (`shelf.py`): offsetting the mouse along its normals can't make a horizontal
ledge stick out from a vertical wall. So the shelf profile (`THUMB_SHELF`: flat top, vertical
face, rounded edge) is merged into each constant-Y slice of the outer skin. The join gets a
fillet (`SHELF_FILLET`), and the outer skin is lofted from those slices like everywhere else.
That keeps the shelf part of one smooth outer surface. Don't add it as a separate solid: that
left boolean seams and wrinkles. The wall just above the shelf is held to a thin, unsmoothed
skin, otherwise it bulges out over the shelf top.

Check it against vertical (constant-Y) slices of the clay when changing anything near it.

### Top crest

Above the thumb shelf the top of the mouse is raised (`CREST_*`, about 5 mm) to give the thumb
something to push against. This doesn't need to match the clay, which left the crest bare.
The raise applies only to upward-facing surface on the crest itself, so it doesn't spill over
the shelf.

### Bottom edge

The Lift has a crease ring where its lower base section flares out. The jacket **stops at
that ridge** (`RIDGE_OFFSET` above it, fitted in `ridge.py`). Below it doesn't help the
ergonomics, and crossing it caused tearing artefacts.

### Fit

The inner surface sits `CLEARANCE` off the housing and is lifted over every button.
The thumb-side edge stops short of the back button.
`check` must report positive clearance everywhere after any change.
