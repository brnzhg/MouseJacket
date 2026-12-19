"""Sanity checks on out/jacket.stl against the Lift CAD parts.

Clearance is the exact signed distance from jacket surface samples to the watertight Lift
envelope and to each button (negative = interference).
"""

import glob

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from .paths import LIFT_ENVELOPE, OUT, REF


def clearance(mesh, pts, reach=4.0):
    d, _ = cKDTree(mesh.vertices).query(pts, distance_upper_bound=reach)
    q = pts[np.isfinite(d)]
    if len(q) == 0:
        return None
    pq = trimesh.proximity.ProximityQuery(mesh)
    sd = np.concatenate([pq.signed_distance(q[i:i + 2000]) for i in range(0, len(q), 2000)])
    return -sd  # >0 = gap


def main():
    j = trimesh.load(OUT / "jacket.stl")
    print(f"jacket: watertight={j.is_watertight} volume={j.volume / 1000:.1f} cm3 "
          f"bbox={np.round(j.extents, 1)} mm")
    pts, _ = trimesh.sample.sample_surface(j, 60000, seed=0)

    c = clearance(trimesh.load(LIFT_ENVELOPE), pts)
    print(f"mouse envelope: min clearance {c.min():.2f} mm, p1 {np.percentile(c, 1):.2f}, "
          f"median of contact zone {np.median(c):.2f}")
    for f in sorted(glob.glob(str(REF / "lift_*.stl"))):
        name = f.split("lift_")[-1][:-4]
        if not ("button" in name or name == "scroll_wheel"):
            continue
        c = clearance(trimesh.load(f), pts)
        if c is not None:
            print(f"  {name:20s} min clearance {c.min():.2f} mm")


if __name__ == "__main__":
    main()
