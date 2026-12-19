"""build123d model of the Lift jacket.

jacket = (outer_body ∩ coverage) − inner_body − action_button_hole

outer_body / inner_body are smooth lofts through the Y-sections from fields.py.
coverage is the region behind FRONT_CURVE and above Z_BOTTOM (see params.py).
"""

import time

import numpy as np
from build123d import (
    Cylinder, Plane, Polyline, Solid, Spline, Vector, Wire, export_step, export_stl, extrude, make_face,
)

from . import params as P
from .fields import front_curve_xy
from .paths import FIELDS, OUT, SECTIONS


def loft_sections(secs):
    wires = [Wire([Spline(*[tuple(p) for p in s], periodic=True)]) for s in secs]
    return Solid.loft(wires)


def coverage_solid():
    c = front_curve_xy(60)
    top = 200.0
    spline = Spline(*[(x, y, P.Z_BOTTOM) for x, y in c])
    closing = Polyline((c[-1, 0], c[-1, 1], P.Z_BOTTOM), (c[-1, 0], top, P.Z_BOTTOM),
                       (c[0, 0], top, P.Z_BOTTOM), (c[0, 0], c[0, 1], P.Z_BOTTOM))
    face = make_face([spline, closing])
    return extrude(face, amount=120.0)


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
    body = (outer & coverage_solid()) - inner - action_hole()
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
