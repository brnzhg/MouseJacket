"""Design parameters for the jacket (all mm, Lift frame: Z up, -Y front, +X thumb side)."""

# --- Fit to the mouse (cavity.py) -------------------------------------------------------------
CLEARANCE = 0.5         # gap to the mouse housing; 1.0 fits, with less grip
BUTTON_GAP = 2.0        # extra gap where the jacket hovers over a button
BUTTON_EDGE_GAP = 1.0   # extra gap already at the button's edge
BUTTON_GAP_RAMP = 5.0   # distance into a button over which the gap ramps in
BUTTON_GAP_LEAD = 4.0   # the gap starts to open this far behind the button's edge
NORMAL_SIGMA = 4.0      # smoothing of the surface normals used for offsetting
SECTION_Y_MIN = -36.0   # cavity loft sampling
SECTION_STEP = 2.0
SECTION_POINTS = 96

# --- Where the buttons are, measured on reference/lift.stl --------------------------------------
CLICK_SEAM = [(21.0, -8.5), (61.0, -9.8)]   # rear edge of the click buttons: (z, y)
ACTION_BUTTON = (-12.6, -16.2, 44.5)        # center of the small round button
BACK_BUTTON_END_Y = -0.3                    # rear edge of the back button

# --- Outer body (body.py): one broad dome -----------------------------------------------------
# Cross-sections (constant y) through the same named points, front to back. The surface is a
# smooth loft through them. Palm-side points roughly follow the clay; the thumb side is a plain
# upright face that flares out to the mouse's base. The scoop below then cuts the thumb platform.
#        low palm    palm        palm        shoulder    near top   top       top       top        thumb      thumb      thumb      foot      below
BODY = {
    2.0:  [(-31.7, 7.8), (-35.7, 25), (-32.7, 42.2), (-24, 56.5), (-11.4, 66.6), (1.9, 72.2), (13.2, 71.7), (22.5, 66.5), (27.7, 57.2), (28.7, 46.2), (33.1, 36.4), (41.7, 28.2), (42.2, 8)],
    12.0: [(-31.7, 7.8), (-36.2, 25), (-33.2, 41.3), (-24.5, 55.5), (-11.9, 65.6), (1.4, 71.2), (12.7, 70.7), (22, 66), (27.7, 57.2), (28.7, 46.2), (33.1, 36.4), (41.7, 28.2), (42.2, 8)],
    22.0: [(-29.7, 7.8), (-34.7, 24.5), (-31.7, 40.3), (-23.5, 53), (-11.8, 62.1), (0.4, 66.7), (11.1, 66.7), (20.9, 64.1), (26.7, 55.7), (27.7, 45.2), (32.1, 34.9), (40.4, 27.7), (41, 8)],
    31.0: [(-24.8, 8.7), (-30.9, 23.9), (-28.3, 37.3), (-21.1, 48.1), (-10.9, 55.3), (0.3, 59.4), (9.5, 60.4), (18.5, 58.8), (24.3, 51.4), (26.4, 41.2), (29.6, 32.9), (37, 26.6), (37, 9)],
    39.0: [(-17, 10.5), (-23.6, 22.8), (-21.5, 32.9), (-15.7, 40.8), (-8, 45.5), (0.8, 48.6), (8.6, 48.9), (15.6, 46.7), (20.4, 41.1), (23, 34.9), (26.3, 30), (32.8, 24.2), (32.5, 10.5)],
}
BODY_TIP = (2.0, 52.0, 10.0)  # rearmost point; the dome closes here. Keep it well below the base cut (z ~ 21).

# Overhang over the click buttons: ahead of LIP_START the body curls down toward the buttons,
# ending LIP_THICKNESS above the mouse at PALM_FRONT_Y.
LIP_START = 2.0
PALM_FRONT_Y = -19.0     # 10 mm past the seam
LIP_THICKNESS = 4.0

# --- Thumb platform: a scoop cut into the dome, running front to back --------------------------
# Side profile of the platform (y, z), seen from the thumb side: nearly level for ~20 mm behind the
# back button, then it rolls over and down into the palm. The level part is 5 mm lower than in the
# first prints; the lower end barely moves, so the roll is gentler.
PLATFORM = [(-20, 55.8), (6, 55.6), (14, 55.4), (20, 54.9), (24, 54.0), (28, 52.5), (32, 50.2), (36, 46.8),
            (40, 41.9), (44, 34.2), (48, 22), (56, -10)]
# The scoop's palm-side wall: y, then its x at z = 70 and at z = 40. Upright beside the crest. It
# steps toward the thumb at y ~ 20 so the shell closes over the back of the crest at full
# thickness, then leans back so the base of the thumb rolls over into the palm.
SCOOP_WALL = [(-20, 3, 14), (5, 3, 14), (14, 3, 14), (20, 6, 17), (27, 1, 17), (37, -12, 14), (60, -30, 12)]
SCOOP_COVE = 8.0        # softness of the bend where the platform sweeps up into the wall
SCOOP_ROUND = [(10, 3), (35, 7)]  # rounding radius of the scoop's outline: (y, radius), softer at the back
THUMB_FRONT_Y = BACK_BUTTON_END_Y + 1.0  # platform ends just behind the back button
THUMB_CORNER = 2.0      # rounding around the platform's front end

# --- Edges ------------------------------------------------------------------------------------
EDGE_ROUND = 1.5        # rounding of the overhang's front edge
RIDGE_OFFSET = 0.5      # jacket bottom edge sits this far above the base crease ring (ridge.py)
ACTION_HOLE_RADIUS = 6.0  # notch in the overhang around the small round button, open to the front
