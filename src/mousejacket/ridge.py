"""The crease ring where the Lift's base flares out. The jacket's bottom edge follows it.

data/ridge.npy holds its height as a low-order Fourier series in azimuth around CENTER. It was
fitted to an earlier CAD model of the mouse and agrees with the scan to within 1.5 mm where the
scan has a crease (thumb side and back).
"""

import numpy as np

from . import params as P
from .paths import DATA

CENTER = np.array([4.0, -8.0])
RIDGE = DATA / "ridge.npy"


def ridge_z(x, y):
    """Height of the jacket's bottom edge (ridge + P.RIDGE_OFFSET) at XY points."""
    coef = np.load(RIDGE)
    a = np.arctan2(np.asarray(y) - CENTER[1], np.asarray(x) - CENTER[0])
    z = coef[0] + sum(coef[2 * n - 1] * np.cos(n * a) + coef[2 * n] * np.sin(n * a)
                      for n in range(1, (len(coef) - 1) // 2 + 1))
    return z + P.RIDGE_OFFSET
