"""The inside of the jacket: the Lift, offset by CLEARANCE and lifted further over the click buttons.

Writes data/sections.npz: constant-Y loops of the offset surface, which jacket.py lofts.
"""

import numpy as np
import trimesh
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from . import params as P
from .paths import LIFT, SECTIONS


def smooth_normals(V, N0, sigma):
    """Gaussian-smoothed normals, so the offset doesn't fold at seams and ridges."""
    tree = cKDTree(V)
    out = np.zeros_like(N0)
    for i, js in enumerate(tree.query_ball_point(V, 3 * sigma)):
        js = np.asarray(js)
        k = np.exp(-np.sum((V[js] - V[i]) ** 2, 1) / (2 * sigma ** 2)) * np.clip(N0[js] @ N0[i], 0, 1)
        out[i] = k @ N0[js]
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def past_seam(V):
    """How far points lie in front of the click buttons' rear edge (negative: behind it)."""
    z, y = np.array(P.CLICK_SEAM).T
    return y[0] + (V[:, 2] - z[0]) * (y[1] - y[0]) / (z[1] - z[0]) - V[:, 1]


def slice_loop(mesh, y):
    """Outline of a mesh at constant y, as a shapely polygon in (x, z)."""
    sec = mesh.section([0, 1, 0], [0, y, 0])
    if sec is None:
        return None
    to_plane = np.linalg.inv(np.array([[1, 0, 0, 0], [0, 0, -1, y], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    planar, _ = sec.to_2D(to_2D=to_plane)
    polys = [p.buffer(0) for p in planar.polygons_full]
    if not polys:
        return None
    shape = unary_union(polys)
    if shape.geom_type == "MultiPolygon":
        shape = max(shape.geoms, key=lambda g: g.area)
    return Polygon(shape.exterior)


def resample(poly, n):
    """n points evenly along the outline, starting straight below its centroid."""
    ring = LineString(poly.exterior.coords if poly.exterior.is_ccw else list(poly.exterior.coords)[::-1])
    c = poly.centroid
    hit = ring.intersection(LineString([(c.x, c.y), (c.x, c.y - 500)]))
    pts = [hit] if hit.geom_type == "Point" else list(getattr(hit, "geoms", []))
    s0 = ring.project(min(pts, key=lambda p: p.y) if pts else Point(ring.coords[0]))
    return np.array([ring.interpolate((s0 + ring.length * k / n) % ring.length).coords[0] for k in range(n)])


def main():
    env = trimesh.load(LIFT)
    V, F = env.vertices, env.faces
    N = smooth_normals(V, env.vertex_normals, P.NORMAL_SIGMA)
    # everything ahead of the click buttons' seam is hovered over. The gap opens gradually, starting
    # just behind the seam: a sudden step makes the loft overshoot toward the mouse
    ahead = past_seam(V)
    gap = np.interp(ahead, [-P.BUTTON_GAP_LEAD, 0, P.BUTTON_GAP_RAMP], [0, P.BUTTON_EDGE_GAP, P.BUTTON_GAP])

    m = trimesh.Trimesh(V + N * (P.CLEARANCE + gap)[:, None], F, process=False)
    ymax = m.vertices[:, 1].max()
    ys = np.r_[np.arange(P.SECTION_Y_MIN, ymax - 6, P.SECTION_STEP), ymax - np.array([6, 4.5, 3.2, 2.2, 1.4, 0.8, 0.4])]
    inner = []
    for y in ys:
        poly = slice_loop(m, y)
        if poly is not None and poly.area >= 1.0:
            xz = resample(poly, P.SECTION_POINTS)
            inner.append(np.c_[xz[:, 0], np.full(len(xz), y), xz[:, 1]])
    np.savez(SECTIONS, inner=np.array(inner))
    print("cavity sections", np.array(inner).shape)


if __name__ == "__main__":
    main()
