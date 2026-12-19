"""Design parameters for the jacket (all mm, Lift CAD frame: Z up, -Y front, +X thumb side)."""

# Fit to the mouse
CLEARANCE = 0.45        # gap between jacket inner surface and the mouse housing
BUTTON_GAP = 1.50       # extra gap where the jacket hovers over a button
BUTTON_EDGE_GAP = 0.5   # extra gap already at the button's edge
BUTTON_GAP_RAMP = 2.0   # distance into a button over which the gap ramps in

# Shape
T_MIN = 2.0             # minimum wall thickness (thin areas are thickened to this)
T_MAX = 16.0            # clamp for clay thickness
SMOOTH_SIGMA = 2.0      # Gaussian smoothing of the clay thickness field
OUTER_BASE_SIGMA = 3.0  # smoothing of the mouse surface the outer skin is offset from
NORMAL_SIGMA = 4.0      # smoothing of the surface normals used for offsetting
FRONT_ROUND = 10.0      # the front lip curls down to T_MIN over this distance (the whole ~1 cm overhang)
SEAM_BLEND = 12.0       # band either side of the palm-side button seam that gets extra smoothing
SEAM_SIGMA = 6.0        # smoothing used in that band (removes the crease behind the buttons)
THUMB_ROUND = 1.5       # tighter rounding at the thumb-side front edge (keeps the thumb platform)
THUMB_SIDE_X = 12.0     # x beyond which the front edge counts as thumb side
BOTTOM_ROUND = 4.0      # same, at the bottom edge

# Coverage boundary
RIDGE_OFFSET = 0.5      # jacket bottom edge sits this far above the base crease ring (see ridge.py)
# Front edge, seen from above (x, y). The jacket keeps everything behind (+Y of) this curve.
# Palm side: clay stops at the button rear edge (y ~ +2); the overhang runs ~1 cm forward to y = -8.
# Top ridge: the clay tongue runs forward to y ~ -25.
# Thumb side: stop just behind the back button (its rear edge is at y = 4.8).
FRONT_CURVE = [
    (-60.0, -8.0),
    (-45.0, -8.0),
    (-30.0, -8.0),
    (-18.0, -8.0),
    (-8.0, -8.2),
    (-1.0, -12.0),
    (2.5, -22.0),
    (7.0, -26.0),
    (11.0, -22.0),
    (12.0, -12.0),
    (12.3, -1.0),
    (13.6, 4.5),
    (20.0, 5.8),
    (60.0, 5.8),
]

# Thumb rest: the clay has a well-defined, slightly cupped face behind the thumb buttons.
# Inside this outline (y, z), seen from the thumb side, the outer skin is a plane fitted to
# that face, blended into the rest over PLATFORM_BLEND.
THUMB_PLATFORM = [(4.5, 41.0), (4.5, 60.0), (27.0, 60.5), (32.0, 56.0), (36.0, 46.0), (37.0, 41.0)]
PLATFORM_BLEND = 5.0
PLATFORM_EDGE_SIGMA = 1.5  # rounding of the platform's edges

# Access hole over the small action button that sits under the overhang
ACTION_HOLE_RADIUS = 6.0

# Loft sampling
SECTION_Y_MIN = -36.0
SECTION_STEP = 2.0
SECTION_POINTS = 96
