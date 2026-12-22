"""build123d model of the Lift jacket.

jacket = outer body (body.py) − below the base ridge − cavity (cavity.py) − action button hole
"""

import time

import numpy as np
from build123d import Cylinder, Face, Plane, Solid, Spline, Vector, Wire, export_step, export_stl, extrude

from . import params as P
from .body import outer_body
from .paths import FIELDS, OUT, SECTIONS
from .ridge import CENTER, ridge_z


def cavity():
    secs = np.load(SECTIONS)["inner"]
    return Solid.loft([Wire([Spline(*[tuple(p) for p in s], periodic=True)]) for s in secs])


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
    t0 = time.time()
    outer = outer_body(below_ridge_solid())
    print(f"outer {time.time() - t0:.1f}s valid={outer.is_valid} faces={len(outer.faces())}")
    parts = (outer - cavity() - action_hole()).solids()
    body = max(parts, key=lambda s: s.volume)
    print(f"booleans {time.time() - t0:.1f}s valid={body.is_valid} "
          f"pieces={[round(s.volume) for s in parts]}")
    return body


def main():
    OUT.mkdir(exist_ok=True)
    body = build()
    export_step(body, str(OUT / "jacket.step"))
    export_stl(body, str(OUT / "jacket.stl"), tolerance=0.02, angular_tolerance=0.1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
