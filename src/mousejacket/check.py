"""Sanity checks on out/jacket.step and out/jacket.stl, and on their fit on the mouse.

The STEP solid is read back and meshed the way viewers and slicers do, coarse and fine: a solid can
export a closed STL and still lose whole faces elsewhere.

Clearance is the exact signed distance from jacket surface samples to the scanned mouse
(negative = interference).
"""

import copy
import sys

import numpy as np
import trimesh
from build123d import import_step
from scipy.spatial import cKDTree

from . import params as P
from .cavity import past_seam
from .paths import LIFT, OUT


def clearance(mesh, pts, reach=4.0):
    d, _ = cKDTree(mesh.vertices).query(pts, distance_upper_bound=reach)
    q = pts[np.isfinite(d)]
    if len(q) == 0:
        return None
    pq = trimesh.proximity.ProximityQuery(mesh)
    sd = np.concatenate([pq.signed_distance(q[i:i + 2000]) for i in range(0, len(q), 2000)])
    return -sd  # >0 = gap


def mesh_solid(solid, tolerance, angle):
    solid = copy.deepcopy(solid)
    verts, faces = solid.tessellate(tolerance, angle)
    m = trimesh.Trimesh(np.array([tuple(v) for v in verts]), np.array(faces))
    m.merge_vertices()
    return m


def check_solid(stl):
    solids = import_step(OUT / "jacket.step").solids()
    ok = len(solids) == 1 and solids[0].is_valid and stl.is_watertight and stl.body_count == 1
    print(f"STEP: solids={len(solids)} valid={solids[0].is_valid} faces={len(solids[0].faces())}")
    # coarse facets cut a little off the palm's curve, so the volume may differ more there
    for tolerance, angle, volume_limit in ((0.1, 0.2, 0.04), (0.02, 0.1, 0.01)):
        m = mesh_solid(solids[0], tolerance, angle)
        same = abs(m.volume / stl.volume - 1) < volume_limit and abs(m.area / stl.area - 1) < 0.01
        ok &= m.is_watertight and same
        print(f"  meshed at {tolerance} mm: watertight={m.is_watertight} volume={m.volume / 1000:.1f} cm3 "
              f"area={m.area / 100:.1f} cm2 (STL {stl.area / 100:.1f})")
    print("solid OK" if ok else "SOLID BROKEN: has holes or missing faces")
    return ok


def main():
    j = trimesh.load(OUT / "jacket.stl")
    ok = check_solid(j)
    print(f"jacket: watertight={j.is_watertight} volume={j.volume / 1000:.1f} cm3 "
          f"bbox={np.round(j.extents, 1)} mm")
    pts, _ = trimesh.sample.sample_surface(j, 60000, seed=0)

    lift = trimesh.load(LIFT)
    over = past_seam(pts) > P.BUTTON_GAP_RAMP
    for what, q, least in (("housing", pts[~over], 0.6 * P.CLEARANCE),
                           ("click buttons", pts[over], 0.6 * (P.CLEARANCE + P.BUTTON_GAP))):
        c = clearance(lift, q)
        ok &= c.min() > least
        print(f"gap to {what:13s} min {c.min():.2f} mm (needs {least:.2f}), p1 {np.percentile(c, 1):.2f}")
    print("PASS" if ok else "FAIL")
    sys.exit(not ok)


if __name__ == "__main__":
    main()
