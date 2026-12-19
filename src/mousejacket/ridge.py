"""The crease ring where the Lift's base flares out. The jacket's bottom edge follows it.

The ring is found as the outermost sharp edge of the CAD housing between Z 15 and 28,
binned by azimuth around the mouse's center. Its height is then fit with a low-order
Fourier series in azimuth.
"""

import numpy as np
import trimesh

from . import params as P
from .paths import DATA, REF

CENTER = np.array([4.0, -8.0])
RIDGE = DATA / "ridge.npy"


def fit_ridge(harmonics=3):
    h = trimesh.load(REF / "lift_main_housing.stl")
    e = h.face_adjacency_edges[h.face_adjacency_angles > np.radians(8)]
    p = h.vertices[e].mean(1)
    p = p[(p[:, 2] > 15) & (p[:, 2] < 28)]
    d = p[:, :2] - CENTER
    az, r = np.arctan2(d[:, 1], d[:, 0]), np.hypot(*d.T)
    ring = []
    for b in np.linspace(-np.pi, np.pi, 145)[:-1]:
        k = np.abs(np.angle(np.exp(1j * (az - b)))) < np.pi / 144
        if k.any():
            i = np.where(k)[0][np.argmax(r[k])]
            ring.append((az[i], p[i, 2]))
    a, z = np.array(ring).T
    cols = [np.ones_like(a)] + [f(n * a) for n in range(1, harmonics + 1) for f in (np.cos, np.sin)]
    coef, *_ = np.linalg.lstsq(np.c_[cols].T, z, rcond=None)
    np.save(RIDGE, coef)
    return coef


def ridge_z(x, y):
    """Height of the jacket's bottom edge (ridge + P.RIDGE_OFFSET) at XY points."""
    coef = np.load(RIDGE) if RIDGE.exists() else fit_ridge()
    a = np.arctan2(np.asarray(y) - CENTER[1], np.asarray(x) - CENTER[0])
    z = coef[0] + sum(coef[2 * n - 1] * np.cos(n * a) + coef[2 * n] * np.sin(n * a)
                      for n in range(1, (len(coef) - 1) // 2 + 1))
    return z + P.RIDGE_OFFSET


if __name__ == "__main__":
    c = fit_ridge()
    for deg in range(-180, 180, 30):
        a = np.radians(deg)
        x, y = CENTER + 40 * np.array([np.cos(a), np.sin(a)])
        print(f"az {deg:4d}  ({x:6.1f},{y:6.1f})  cut z {ridge_z(x, y):.1f}")
