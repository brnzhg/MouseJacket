"""Design parameters for the jacket (all mm, Lift CAD frame: Z up, -Y front, +X thumb side)."""

# --- Fit to the mouse (cavity.py) -------------------------------------------------------------
CLEARANCE = 0.45        # gap between jacket inner surface and the mouse housing
BUTTON_GAP = 1.50       # extra gap where the jacket hovers over a button
BUTTON_EDGE_GAP = 0.5   # extra gap already at the button's edge
BUTTON_GAP_RAMP = 2.0   # distance into a button over which the gap ramps in
NORMAL_SIGMA = 4.0      # smoothing of the surface normals used for offsetting
SECTION_Y_MIN = -36.0   # cavity loft sampling
SECTION_STEP = 2.0
SECTION_POINTS = 96

# --- Outer body (body.py): one broad dome -----------------------------------------------------
# Cross-sections (constant y) through the same named points, front to back. The surface is a
# smooth loft through them. Palm-side points roughly follow the clay; the thumb side is a plain
# upright face that flares out to the mouse's base. The scoop below then cuts the thumb platform.
#        low palm    palm        palm        shoulder    near top   top       top       top        thumb      thumb      thumb      foot      below
BODY = {
    2.0:  [(-31, 8), (-35, 25), (-32, 42), (-23.5, 56), (-11, 66), (2, 71.5), (13, 71), (22, 66), (27, 57), (28, 46), (32.5, 36), (41, 28), (41.5, 8)],
    12.0: [(-31, 8), (-35.5, 25), (-32.5, 41), (-24, 55), (-11.5, 65), (1.5, 70.5), (12.5, 70), (21.5, 65.5), (27, 57), (28, 46), (32.5, 36), (41, 28), (41.5, 8)],
    22.0: [(-29, 8), (-34, 24.5), (-31, 40), (-23, 52.5), (-11.5, 61.5), (0.5, 66), (11, 66), (20.5, 63.5), (26, 55.5), (27, 45), (31.5, 34.5), (39, 27.5), (39.5, 8)],
    31.0: [(-24, 9), (-30, 24), (-27.5, 37), (-20.5, 47.5), (-10.5, 54.5), (0.5, 58.5), (9.5, 59.5), (18, 58), (23.5, 51), (25.5, 41), (28.5, 32.5), (33.8, 26.5), (33.5, 9)],
    39.0: [(-16, 11), (-22.5, 23), (-20.5, 32.5), (-15, 40), (-7.5, 44.5), (1, 47.5), (8.5, 47.8), (15, 45.8), (19.5, 40.5), (22, 34.5), (24, 29.5), (26.3, 24.5), (24, 11)],
}
BODY_TIP = (2.0, 51.0, 10.0)  # rearmost point; the dome closes here. Keep it well below the base cut (z ~ 21).

# Overhang over the click buttons: ahead of LIP_START the body curls down toward the buttons,
# ending about LIP_THICKNESS above the cavity at PALM_FRONT_Y.
LIP_START = 2.0
PALM_FRONT_Y = -8.0
LIP_THICKNESS = 3.0

# --- Thumb platform: a scoop cut into the dome, running front to back --------------------------
# Side profile of the platform (y, z), seen from the thumb side, following the clay: nearly level
# for ~20 mm behind the back button, then it rolls over and down into the palm.
PLATFORM = [(-20, 60.8), (6, 60.6), (14, 60.4), (20, 59.9), (24, 59.0), (28, 57.4), (32, 54.8), (36, 50.6),
            (40, 44.2), (44, 35), (48, 22), (56, -10)]
# The scoop's palm-side wall: y, then its x at z = 70 and at z = 40. Upright beside the crest. It
# steps toward the thumb at y ~ 20 so the shell closes over the back of the crest at full
# thickness, then leans back so the base of the thumb rolls over into the palm.
SCOOP_WALL = [(-20, 3, 14), (5, 3, 14), (14, 3, 14), (20, 6, 17), (27, 1, 17), (37, -12, 14), (60, -30, 12)]
SCOOP_COVE = 8.0        # softness of the bend where the platform sweeps up into the wall
SCOOP_ROUND = [(10, 3), (35, 7)]  # rounding radius of the scoop's outline: (y, radius), softer at the back
THUMB_FRONT_Y = 5.8     # platform ends here, just behind the back button (its rear edge is y = 4.8)
THUMB_CORNER = 2.0      # rounding around the platform's front end

# --- Edges ------------------------------------------------------------------------------------
EDGE_ROUND = 1.5        # rounding of the overhang's front edge
RIDGE_OFFSET = 0.5      # jacket bottom edge sits this far above the base crease ring (ridge.py)
ACTION_HOLE_RADIUS = 6.0  # access hole over the small action button under the overhang
