"""Turn the aligned clay scan into smooth jacket surfaces.

On the Lift envelope mesh we compute:
  * clay thickness (ray cast along the surface normal to the aligned scan),
  * a smoothed thickness field t, extrapolated forward over the buttons for the overhang,
    tapered to T_MIN at the jacket boundary,
  * a hover gap over buttons.

Two offset surfaces of the envelope come out of this:
  inner = mouse + CLEARANCE + gap        (the cavity, never touches buttons)
  outer = inner + t                      (the hand-side surface)
Both are sliced in planes of constant Y into closed loops, which jacket.py lofts in build123d.
"""

import glob

import numpy as np
import trimesh
from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from . import params as P
from .align_scan import is_clay
from .paths import BASE_FIELDS, FIELDS, LIFT_ENVELOPE, REF, SCAN_ALIGNED, SECTIONS

BUTTONS = {"left_click_button", "right_click_button", "scroll_wheel", "action_button",
           "forward_button", "back_button"}


def front_curve_xy(n=400):
    pts = np.array(P.FRONT_CURVE)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    return make_interp_spline(s, pts, k=3)(np.linspace(0, s[-1], n))


def region_polygon_xy():
    c = front_curve_xy()
    return Polygon(np.vstack([c, [[c[-1, 0], 300], [c[0, 0], 300]]]))


def in_region(V):
    poly = region_polygon_xy()
    from matplotlib.path import Path as MPath
    inside = MPath(np.asarray(poly.exterior.coords)).contains_points(V[:, :2])
    return inside & (V[:, 2] >= P.Z_BOTTOM)


def smooth_on_surface(V, N, values, weights, sigma, tree=None):
    tree = tree or cKDTree(V)
    num = np.zeros(len(V))
    den = np.zeros(len(V))
    for i, js in enumerate(tree.query_ball_point(V, 3 * sigma)):
        js = np.asarray(js)
        k = np.exp(-np.sum((V[js] - V[i]) ** 2, 1) / (2 * sigma ** 2)) * np.clip(N[js] @ N[i], 0, 1) * weights[js]
        num[i] = k @ values[js]
        den[i] = k.sum()
    return num, den


def part_labels(V):
    names, pts, labs = [], [], []
    for f in sorted(glob.glob(str(REF / "lift_*.stl"))):
        n = f.split("lift_")[-1][:-4]
        if n in ("all", "envelope"):
            continue
        p, _ = trimesh.sample.sample_surface(trimesh.load(f), 40000, seed=0)
        names.append(n); pts.append(p); labs.append(np.full(len(p), len(names) - 1))
    _, i = cKDTree(np.vstack(pts)).query(V)
    lab = np.concatenate(labs)[i]
    return np.isin(lab, [names.index(b) for b in BUTTONS]), lab, names


def clay_thickness(V, N):
    scan = trimesh.load(SCAN_ALIGNED)
    clay_v = is_clay(scan.visual.vertex_colors[:, :3])
    clay_f = clay_v[scan.faces].mean(1) > 0.5
    ri = trimesh.ray.ray_triangle.RayMeshIntersector(scan)
    back = 3.0
    orig = V - N * back
    loc, ir, it = ri.intersects_location(orig, N, multiple_hits=True)
    s = np.einsum("ij,ij->i", loc - orig[ir], N[ir]) - back
    ok = (s > -back) & (s < 25)
    ir, it, s = ir[ok], it[ok], s[ok]
    t = np.full(len(V), np.nan)
    clay = np.zeros(len(V), bool)
    o = np.argsort(s)  # keep the outermost hit per ray
    t[ir[o]] = s[o]
    clay[ir[o]] = clay_f[it[o]]
    return t, clay


def base_fields():
    """Expensive, design-independent fields (cached in data/base_fields.npz)."""
    if BASE_FIELDS.exists():
        z = np.load(BASE_FIELDS)
        return {k: z[k] for k in z.files}
    env = trimesh.load(LIFT_ENVELOPE)
    V, F = env.vertices, env.faces
    tree = cKDTree(V)
    N0 = env.vertex_normals
    # well-smoothed normals so large offsets don't fold at seams and ridges
    N = np.c_[[smooth_on_surface(V, N0, N0[:, k], np.ones(len(V)), P.NORMAL_SIGMA, tree)[0] for k in range(3)]].T
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    is_button, lab, names = part_labels(V)
    t_hit, hit_clay = clay_thickness(V, N0)
    raw = np.where(hit_clay, np.clip(t_hit, 0, P.T_MAX), 0.0)
    w = (np.isfinite(t_hit) & ~is_button).astype(float)  # buttons carry no data: thickness is extrapolated over them
    num, den = smooth_on_surface(V, N, np.nan_to_num(raw), w, P.SMOOTH_SIGMA, tree)
    t_ext = np.where(den > 1e-3, num / np.maximum(den, 1e-9), 0.0)
    # smoothed positions: the outer skin is offset from these so it doesn't inherit the grip ribs
    Vs = np.c_[[smooth_on_surface(V, N, V[:, k], np.ones(len(V)), P.OUTER_BASE_SIGMA, tree)[0] /
                smooth_on_surface(V, N, np.ones(len(V)), np.ones(len(V)), P.OUTER_BASE_SIGMA, tree)[0]
                for k in range(3)]].T
    out = dict(V=V, Vs=Vs, F=F, N=N, raw=raw, t_ext=t_ext, is_button=is_button, lab=lab, names=np.array(names))
    np.savez(BASE_FIELDS, **out)
    return out


def compute_fields():
    b = base_fields()
    V, F, N, t_ext, is_button = b["V"], b["F"], b["N"], b["t_ext"], b["is_button"]
    tree = cKDTree(V)

    region = in_region(V)
    # Carry the clay-edge thickness straight forward over the buttons: each button vertex takes
    # the thickness of the nearest clay-covered housing vertex, then smooth lightly.
    src = region & ~is_button & (b["raw"] > 0.5)
    dst = region & is_button
    _, i = cKDTree(V[src]).query(V[dst])
    t_ext = t_ext.copy()
    t_ext[dst] = t_ext[src][i]
    num, den = smooth_on_surface(V, N, t_ext, region.astype(float), 2.5, tree)
    t_ext = np.where(region, num / np.maximum(den, 1e-9), t_ext)
    below = V[:, 2] < P.Z_BOTTOM
    ahead = ~region & ~below
    # Distance to the jacket edge, and a rounded (quarter-round) falloff over the last few mm.
    # The clay thickness is kept as-is; over the buttons it is carried forward (t_ext) so the
    # shell continues ~1 cm past the clay edge and only curls down toward the buttons at its lip.
    s = np.ones(len(V))
    for mask, length in ((ahead, P.FRONT_ROUND), (below, P.BOTTOM_ROUND)):
        d, _ = cKDTree(V[mask]).query(V[region])
        s[region] = np.minimum(s[region], np.clip(d / length, 0, 1))
    taper = np.sqrt(1 - (1 - s) ** 2)
    t = P.T_MIN + (np.clip(t_ext, P.T_MIN, P.T_MAX) - P.T_MIN) * taper
    t = np.where(region, t, P.T_MIN)
    num, den = smooth_on_surface(V, N, t, np.ones(len(V)), 2.0, tree)
    t = num / den

    d_btn = np.zeros(len(V))
    d_btn[is_button], _ = cKDTree(V[~is_button]).query(V[is_button])
    x = np.clip(d_btn / P.BUTTON_GAP_RAMP, 0, 1)
    gap = P.BUTTON_GAP * x * x * (3 - 2 * x)

    # smoothing the base surface pulls it inward on sharp convex parts (the top ridge);
    # add the (smoothed) inward shift back along the normal so thickness stays as designed
    Vs = b["Vs"]
    dn = np.einsum("ij,ij->i", Vs - V, N)
    num, den = smooth_on_surface(V, N, np.minimum(dn, 0), np.ones(len(V)), P.OUTER_BASE_SIGMA, tree)
    shrink = np.minimum(num / den, 0)
    Vs = Vs - N * shrink[:, None]

    np.savez(FIELDS, **{**b, "Vs": Vs}, t=t, gap=gap, region=region)
    return V, Vs, F, N, t, gap


def slice_loop(mesh, y):
    sec = mesh.section([0, 1, 0], [0, y, 0])
    if sec is None:
        return None
    # plane frame: 2D x = X, 2D y = Z
    to_plane = np.linalg.inv(np.array([[1, 0, 0, 0], [0, 0, -1, y], [0, 1, 0, 0], [0, 0, 0, 1.0]]))
    planar, _ = sec.to_2D(to_2D=to_plane)
    polys = [p.buffer(0) for p in planar.polygons_full]
    if not polys:
        return None
    shape = unary_union(polys)
    if shape.geom_type == "MultiPolygon":
        shape = max(shape.geoms, key=lambda g: g.area)
    return Polygon(shape.exterior)


def resample(poly, n, smooth):
    ring = LineString(poly.exterior.coords)
    if not poly.exterior.is_ccw:
        ring = LineString(list(poly.exterior.coords)[::-1])
    c = poly.centroid
    # start at the bottom: where a ray from the centroid straight down crosses the loop
    hit = ring.intersection(LineString([(c.x, c.y), (c.x, c.y - 500)]))
    pts = [hit] if hit.geom_type == "Point" else list(getattr(hit, "geoms", []))
    start = min(pts, key=lambda p: p.y) if pts else Point(ring.coords[0])
    s0 = ring.project(start)
    L = ring.length
    xz = np.array([ring.interpolate((s0 + L * k / n) % L).coords[0] for k in range(n)])
    if smooth > 0:
        xz = gaussian_filter1d(xz, smooth, axis=0, mode="wrap")
    return xz


def sections(V, F, offset, smooth):
    m = trimesh.Trimesh(V + offset, F, process=False)
    ymax = m.vertices[:, 1].max()
    ys = list(np.arange(P.SECTION_Y_MIN, ymax - 6, P.SECTION_STEP))
    ys += list(ymax - np.array([6, 4.5, 3.2, 2.2, 1.4, 0.8, 0.4]))
    out = []
    for y in ys:
        poly = slice_loop(m, y)
        if poly is None or poly.area < 1.0:
            continue
        xz = resample(poly, P.SECTION_POINTS, smooth)
        out.append(np.c_[xz[:, 0], np.full(len(xz), y), xz[:, 1]])
    return np.array(out)


def main(recompute=True):
    if recompute or not FIELDS.exists():
        V, Vs, F, N, t, gap = compute_fields()
    else:
        z = np.load(FIELDS)
        V, Vs, F, N, t, gap = z["V"], z["Vs"], z["F"], z["N"], z["t"], z["gap"]
    inner = sections(V, F, N * (P.CLEARANCE + gap)[:, None], smooth=0)
    outer = sections(Vs, F, N * (P.CLEARANCE + gap + t)[:, None], smooth=2.5)
    np.savez(SECTIONS, inner=inner, outer=outer)
    print("inner", inner.shape, "outer", outer.shape, "t range", t.min(), t.max())


if __name__ == "__main__":
    import sys
    main(recompute="--sections-only" not in sys.argv)
