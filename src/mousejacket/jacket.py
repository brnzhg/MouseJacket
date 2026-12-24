"""build123d model of the Lift jacket.

jacket = outer body (body.py) − below the base ridge − cavity (cavity.py) − notch for the round button
"""

import time

import numpy as np
import trimesh
from build123d import Box, Cylinder, Face, Plane, Pos, Vector, export_step, export_stl, extrude

from . import params as P
from .body import checked, loft, outer_body
from .paths import LIFT, OUT, SECTIONS
from .ridge import CENTER, ridge_z


def cavity():
    return loft(np.load(SECTIONS)["inner"])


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


def action_notch():
    """Room for the round button: a hole square to the mouse's surface, open to the front."""
    lift = trimesh.load(LIFT)
    c = np.array(P.ACTION_BUTTON)
    n = lift.vertex_normals[np.linalg.norm(lift.vertices - c, axis=1) < 8].mean(0)
    r = P.ACTION_HOLE_RADIUS
    plane = Plane(origin=Vector(*c), x_dir=Vector(*np.cross(n, [0, 1, 0])), z_dir=Vector(*n))
    forward = 1 if plane.y_dir.Y < 0 else -1
    return plane * (Cylinder(r, 40) + Pos(0, forward * 15, 0) * Box(2 * r, 30, 40))


def build():
    t0 = time.time()
    outer = outer_body(below_ridge_solid())
    print(f"outer {time.time() - t0:.1f}s valid={outer.is_valid} faces={len(outer.faces())}")
    parts = (outer - cavity() - action_notch()).solids()
    body = checked(max(parts, key=lambda s: s.volume), "cavity cut")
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
