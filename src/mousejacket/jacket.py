"""build123d model of the Lift jacket.

jacket = ((outer_body ∪ thumb_shelf) ∩ coverage) − inner_body − action_button_hole

outer_body / inner_body are smooth lofts through the Y-sections from fields.py.
coverage is the region behind FRONT_CURVE and above the base ridge (see params.py, ridge.py).
"""

import time

import numpy as np
from build123d import (
    Cylinder, Edge, Face, Plane, Polyline, Solid, Spline, Vector, Wire, export_step, export_stl, extrude, make_face,
)

from . import params as P
from .fields import front_curve_xy
from .ridge import CENTER, ridge_z
from .paths import FIELDS, OUT, SECTIONS


def loft_sections(secs):
    wires = [Wire([Spline(*[tuple(p) for p in s], periodic=True)]) for s in secs]
    return Solid.loft(wires)


def coverage_solid():
    """Everything behind FRONT_CURVE (seen from above) and above the base ridge."""
    c = front_curve_xy(60)
    top, z0 = 200.0, -1.0
    spline = Spline(*[(x, y, z0) for x, y in c])
    closing = Polyline((c[-1, 0], c[-1, 1], z0), (c[-1, 0], top, z0),
                       (c[0, 0], top, z0), (c[0, 0], c[0, 1], z0))
    behind_front = extrude(make_face([spline, closing]), amount=120.0)
    return behind_front - below_ridge_solid()


def below_ridge_solid():
    """Solid under a smooth height-field surface that runs just above the base ridge."""
    xs, ys = np.linspace(-75, 75, 31), np.linspace(-90, 80, 35)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    Z = ridge_z(X, Y)
    # ridge_z is defined by azimuth; blend to its mean near the center where azimuth is singular
    r = np.hypot(X - CENTER[0], Y - CENTER[1])
    w = np.clip(r / 25, 0, 1) ** 2
    Z = Z.mean() + (Z - Z.mean()) * w
    pts = [[(X[i, j], Y[i, j], Z[i, j]) for j in range(len(ys))] for i in range(len(xs))]
    surf = Face.make_surface_from_array_of_points(pts)
    return extrude(surf, amount=60.0, dir=(0, 0, -1))


def thumb_shelf():
    """Solid for the thumb shelf: slices in XZ with a flat top and a vertical outer face."""
    r = P.SHELF_CORNER
    wires = []
    for y, zt, xf in P.THUMB_SHELF:
        x0, z0 = P.SHELF_X_IN, P.SHELF_Z_BOTTOM
        c = 1 - np.sqrt(0.5)
        edges = [
            Edge.make_line((x0, y, z0), (xf, y, z0)),
            Edge.make_line((xf, y, z0), (xf, y, zt - r)),
            Edge.make_three_point_arc((xf, y, zt - r), (xf - r * c, y, zt - r * c), (xf - r, y, zt)),
            Edge.make_line((xf - r, y, zt), (x0, y, zt)),
            Edge.make_line((x0, y, zt), (x0, y, z0)),
        ]
        wires.append(Wire(edges))
    return Solid.loft(wires)


def above_shelf_cut():
    """Region above the shelf top on the thumb side of the crest, left bare like the clay."""
    y0, y1 = P.SHELF_CREST_Y
    ramp_len, ramp_rise = P.SHELF_CREST_RAMP
    ys, zs = np.array([r[0] for r in P.THUMB_SHELF]), np.array([r[1] for r in P.THUMB_SHELF])
    x0, x1, ztop = P.SHELF_CREST_X, 60.0, 120.0
    wires = []
    for y in np.r_[np.linspace(y0, y1, 4), y1 + ramp_len * np.array([0.25, 0.5, 0.75, 1.0])]:
        u = np.clip((y - y1) / ramp_len, 0, 1)
        z = float(np.interp(y, ys, zs)) + 0.02 + ramp_rise * u * u
        wires.append(Wire(Polyline((x0, y, z), (x1, y, z), (x1, y, ztop), (x0, y, ztop), close=True).edges()))
    return Solid.loft(wires)


def action_hole():
    z = np.load(FIELDS)
    names = list(z["names"])
    m = z["lab"] == names.index("action_button")
    V, N = z["V"][m], z["N"][m]
    c = V.mean(0)
    n = N.mean(0); n /= np.linalg.norm(n)
    plane = Plane(origin=Vector(*(c - 5 * n)), z_dir=Vector(*n))
    return plane * Cylinder(P.ACTION_HOLE_RADIUS, 40, align=None)


def build():
    s = np.load(SECTIONS)
    t0 = time.time()
    outer = loft_sections(s["outer"])
    inner = loft_sections(s["inner"])
    print(f"lofts {time.time() - t0:.1f}s valid={outer.is_valid}/{inner.is_valid}")
    body = ((outer + thumb_shelf()) & coverage_solid()) - inner - action_hole() - above_shelf_cut()
    print(f"booleans {time.time() - t0:.1f}s valid={body.is_valid} volume={body.volume:.0f} mm3")
    return body, outer, inner


def main():
    OUT.mkdir(exist_ok=True)
    body, outer, inner = build()
    export_step(body, str(OUT / "jacket.step"))
    export_stl(body, str(OUT / "jacket.stl"), tolerance=0.02, angular_tolerance=0.1)
    export_stl(outer, str(OUT / "debug_outer.stl"), tolerance=0.05)
    export_stl(inner, str(OUT / "debug_inner.stl"), tolerance=0.05)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
