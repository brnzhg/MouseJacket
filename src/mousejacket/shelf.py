"""The thumb shelf (see README, "Thumb platform").

Offsetting the mouse surface along its normals can't make a horizontal ledge stick out from
a vertical wall, so the shelf is added to the outer skin's constant-Y cross-sections instead.
Each slice of the outer skin is merged with the shelf profile at that y, and the inside corner
where they meet gets a fillet. The outer skin is then lofted from those slices like everywhere
else, so it stays one smooth surface.
"""

import numpy as np
from shapely.geometry import Polygon

from . import params as P


def shelf_profile(y, n_arc=8):
    """Shelf profile in the (x, z) plane at y, or None outside the shelf. Flat top, vertical face."""
    ys = np.array([r[0] for r in P.THUMB_SHELF])
    if y < ys[0] or y > ys[-1]:
        return None
    zt = float(np.interp(y, ys, [r[1] for r in P.THUMB_SHELF]))
    xf = float(np.interp(y, ys, [r[2] for r in P.THUMB_SHELF]))
    r, x0, z0 = P.SHELF_CORNER, P.SHELF_X_IN, P.SHELF_Z_BOTTOM
    a = np.linspace(0, np.pi / 2, n_arc)
    arc = np.c_[xf - r + r * np.cos(a), zt - r + r * np.sin(a)]
    return Polygon([(x0, z0), (xf, z0), *map(tuple, arc), (x0, zt)])


def add_shelf(poly, y):
    """Merge the shelf into an outer-skin slice (shapely polygon in x, z) and fillet the joins."""
    prof = shelf_profile(y)
    if prof is None:
        return poly
    merged = poly.union(prof)
    r = P.SHELF_FILLET
    out = merged.buffer(r, join_style="round").buffer(-r, join_style="round")
    if out.geom_type == "MultiPolygon":  # a sliver came off; keep the body
        out = max(out.geoms, key=lambda g: g.area)
    return Polygon(out.exterior)
