"""Align the clay scan (arbitrary photogrammetry units) to the Lift frame (mm).

Steps:
  1. RANSAC-fit the table plane in the scan.
  2. Keep the connected cluster of points above the table (the mouse + clay).
  3. Fit a similarity transform (scale, yaw, small tilt, translation) that puts
     the *black* (clay-free) scan points onto the bare Lift.

Writes data/scan_to_lift.npy (4x4, scan glTF world -> Lift mm) and
data/scan_aligned.ply (scan mesh, vertex colours, in Lift mm).

Lift frame: Z up (Z=0 is the desk), -Y is the front (buttons), +X is the thumb side.
"""

import numpy as np
import scipy.sparse as sp
import trimesh
from scipy.optimize import minimize
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as R

from .paths import DATA, LIFT, SCAN, SCAN_ALIGNED, SCAN_TO_LIFT


def is_clay(rgb):
    r, _, b = rgb.T.astype(float)
    return (r - b > 35) & (r > 70)


def is_black(rgb):
    return (rgb.max(1) < 90) & ~is_clay(rgb)


def fit_table(v, rng):
    best = None
    for _ in range(2000):
        p = v[rng.choice(len(v), 3, replace=False)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(n) < 1e-12:
            continue
        n /= np.linalg.norm(n)
        cnt = (np.abs((v - p[0]) @ n) < 0.003).sum()
        if best is None or cnt > best[0]:
            best = (cnt, n, p[0])
    _, n, p0 = best
    d = (v - p0) @ n
    if (d > 0.02).sum() < (d < -0.02).sum():
        n = -n
    return n, p0


def main():
    rng = np.random.default_rng(0)
    scene = trimesh.load(SCAN)
    g = list(scene.geometry.values())[0]  # Object_0: mouse + table (Object_1 is table noise)
    v = g.vertices
    col = g.visual.to_color().vertex_colors[:, :3]

    nrm, p0 = fit_table(v, rng)
    u = np.cross(nrm, [1, 0, 0]); u /= np.linalg.norm(u)
    w = np.cross(nrm, u)
    B = np.c_[u, w, nrm].T  # rows: table-frame axes
    Xp = (v - p0) @ B.T

    # mouse cluster
    idx = np.where(Xp[:, 2] > 0.006)[0]
    pairs = cKDTree(Xp[idx]).query_pairs(0.008, output_type="ndarray")
    A = sp.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(idx),) * 2)
    _, lab = connected_components(A, directed=False)
    mouse = idx[lab == np.argmax(np.bincount(lab))]
    X, C = Xp[mouse], col[mouse]
    off = np.r_[X[:, :2].mean(0), 0]
    S = X[is_black(C) & (X[:, 2] > 0.008)] - off

    lift = trimesh.load(LIFT)
    P, _ = trimesh.sample.sample_surface(lift, 80000, seed=0)
    P = P[P[:, 2] > 2]
    T = cKDTree(P)

    def xf(p, Y):
        s, yaw, tx, ty, tz, rx, ry = p
        return (Y / s) @ R.from_euler("zyx", [yaw, ry, rx]).as_matrix().T + [tx, ty, tz]

    def cost(p, Y, cap):
        if not 0.0020 < p[0] < 0.0031:  # otherwise shrinking everything onto one point "fits"
            return cap ** 2
        d, _ = T.query(xf(p, Y))
        return np.mean(np.minimum(d, cap) ** 2)

    sub = S[rng.choice(len(S), 1500, replace=False)]
    cs = np.r_[S[S[:, 2] < 0.03, :2].mean(0), 0]
    cp = P[P[:, 2] < 10, :2].mean(0)
    grid = []
    for s in np.linspace(0.0021, 0.0029, 9):
        for yaw in np.radians(np.arange(0, 360, 5)):
            q = xf([s, yaw, 0, 0, 0, 0, 0], cs[None])[0]
            p = [s, yaw, cp[0] - q[0], cp[1] - q[1], 0, 0, 0]
            grid.append((cost(p, sub, 10), p))
    grid.sort(key=lambda t: t[0])
    cands = []
    for _, p in grid[:6]:
        p = minimize(cost, p, args=(sub, 8), method="Nelder-Mead",
                     options={"maxiter": 3000, "xatol": 1e-5, "fatol": 1e-4}).x
        cands.append((cost(p, sub, 8), p))
    p = min(cands, key=lambda t: t[0])[1]
    mid = S[rng.choice(len(S), 5000, replace=False)]
    for cap in (4, 2.5):
        p = minimize(cost, p, args=(mid, cap), method="Nelder-Mead", options={"maxiter": 4000}).x
    d, _ = T.query(xf(p, S))
    print(f"scale {1 / p[0]:.1f} mm/unit, residual median {np.median(d):.2f} mm, p90 {np.percentile(d, 90):.2f} mm")

    s, yaw, tx, ty, tz, rx, ry = p
    Rm = R.from_euler("zyx", [yaw, ry, rx]).as_matrix()
    M = np.eye(4)
    M[:3, :3] = Rm @ B / s
    M[:3, 3] = Rm @ (-(B @ p0) - off) / s + [tx, ty, tz]

    Xm = trimesh.transform_points(v, M)
    m = trimesh.Trimesh(Xm, g.faces, vertex_colors=g.visual.to_color().vertex_colors, process=False)
    keep = np.linalg.norm(Xm[:, :2], axis=1) < 90
    m.update_faces(keep[g.faces].all(1))
    m.remove_unreferenced_vertices()
    DATA.mkdir(exist_ok=True)
    np.save(SCAN_TO_LIFT, M)
    m.export(SCAN_ALIGNED)
    print("wrote", SCAN_TO_LIFT, SCAN_ALIGNED)


if __name__ == "__main__":
    main()
