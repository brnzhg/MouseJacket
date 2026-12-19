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
from matplotlib.path import Path as MPath
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from . import params as P
from .align_scan import is_clay
from .ridge import ridge_z
from .shelf import add_shelf
from .paths import BASE_FIELDS, FIELDS, LIFT_ENVELOPE, REF, SCAN_ALIGNED, SECTIONS

WALL_W = None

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
    inside = MPath(np.asarray(poly.exterior.coords)).contains_points(V[:, :2])
    return inside & (V[:, 2] >= ridge_z(V[:, 0], V[:, 1]))


def smooth_on_surface(V, N, values, weights, sigma, tree=None, idx=None):
    """Normal-aware Gaussian smoothing on the surface (optionally only at vertices `idx`)."""
    tree = tree or cKDTree(V)
    num = np.zeros(len(V))
    den = np.zeros(len(V))
    idx = np.arange(len(V)) if idx is None else idx
    for i, js in zip(idx, tree.query_ball_point(V[idx], 3 * sigma)):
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


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def add_shelf_and_crest(V, N, t, region, tree):
    """Fold the thumb shelf and the raised crest into the thickness field (one smooth outer skin)."""
    # the steep wall above the shelf top stays a thin skin (field smoothing borrows the shelf's
    # clay thickness there and would bulge it out over the shelf)
    ys = np.array([r[0] for r in P.THUMB_SHELF]); zs = np.array([r[1] for r in P.THUMB_SHELF])
    ztop = np.interp(V[:, 1], ys, zs)
    wall = region & (V[:, 0] > 8) & (V[:, 1] > ys[0]) & (V[:, 1] < ys[-1]) & (V[:, 2] > ztop)
    t = np.where(wall, P.T_MIN, t)
    t0 = t.copy()
    # weight for using the unsmoothed surface on that wall (keeps the skin tight over the crest corner)
    global WALL_W
    WALL_W = np.where(wall, smoothstep((V[:, 2] - ztop) / 2.0), 0.0)
    # crest: raise the top of the mouse a bit
    y0, y1 = P.CREST_Y
    wy = smoothstep((V[:, 1] - (y0 - P.CREST_Y_BLEND)) / P.CREST_Y_BLEND) * \
        smoothstep(((y1 + P.CREST_Y_BLEND) - V[:, 1]) / P.CREST_Y_BLEND)
    wz = smoothstep((V[:, 2] - P.CREST_Z[0]) / (P.CREST_Z[1] - P.CREST_Z[0]))
    # only on upward-facing surface: the steep thumb-side wall above the shelf stays thin
    wz = wz * smoothstep((N[:, 2] - P.CREST_NZ[0]) / (P.CREST_NZ[1] - P.CREST_NZ[0]))
    wz = wz * smoothstep((P.CREST_X_MAX - V[:, 0]) / 3.0)  # stay off the shoulder above the shelf
    t = np.where(region, np.maximum(t, P.CREST_T * wy * wz), t)

    # smooth the joins of the raised crest
    changed = np.abs(t - t0) > 0.05
    near = np.zeros(len(V), bool)
    d, _ = cKDTree(V[changed]).query(V, distance_upper_bound=4 * P.SHELF_SMOOTH)
    near = np.isfinite(d) & region
    band = np.where(near)[0]
    num, den = smooth_on_surface(V, N, t, np.ones(len(V)), P.SHELF_SMOOTH, tree, idx=band)
    t[band] = num[band] / den[band]
    return t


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
    t_ext = np.where(dst, num / np.maximum(den, 1e-9), t_ext)  # only the carried-forward part
    # Blend away the crease along the palm-side button seam (where clay meets carried-forward shell)
    seam_btn = is_button & (V[:, 0] < P.THUMB_SIDE_X)
    d_seam, _ = cKDTree(V[seam_btn]).query(V)
    d_seam[seam_btn], _ = cKDTree(V[region & ~is_button]).query(V[seam_btn])
    zone = np.where(region & (d_seam < P.SEAM_BLEND) & (V[:, 0] < P.THUMB_SIDE_X))[0]
    num, den = smooth_on_surface(V, N, t_ext, region.astype(float), P.SEAM_SIGMA, tree, idx=zone)
    w = np.clip(1 - d_seam[zone] / P.SEAM_BLEND, 0, 1)
    w = w * w * (3 - 2 * w)
    t_ext[zone] = (1 - w) * t_ext[zone] + w * num[zone] / np.maximum(den[zone], 1e-9)
    below = V[:, 2] < ridge_z(V[:, 0], V[:, 1])
    ahead = ~region & ~below
    # Distance to the jacket edge, and a rounded (quarter-round) falloff over the last few mm.
    # The clay thickness is kept as-is; over the buttons it is carried forward (t_ext) so the
    # shell continues ~1 cm past the clay edge and only curls down toward the buttons at its lip.
    s = np.ones(len(V))
    front_len = np.where(V[region, 0] > P.THUMB_SIDE_X, P.THUMB_ROUND, P.FRONT_ROUND)
    for mask, length in ((ahead, front_len), (below, P.BOTTOM_ROUND)):
        d, _ = cKDTree(V[mask]).query(V[region])
        s[region] = np.minimum(s[region], np.clip(d / length, 0, 1))
    taper = np.sin(0.5 * np.pi * s)  # flat where it leaves the clay, curls down at the lip
    t = P.T_MIN + (np.clip(t_ext, P.T_MIN, P.T_MAX) - P.T_MIN) * taper
    t = np.where(region, t, P.T_MIN)
    num, den = smooth_on_surface(V, N, t, np.ones(len(V)), 1.0, tree)
    t = num / den
    t = add_shelf_and_crest(V, N, t, region, tree)

    d_btn = np.zeros(len(V))
    d_btn[is_button], _ = cKDTree(V[~is_button]).query(V[is_button])
    x = np.clip(d_btn / P.BUTTON_GAP_RAMP, 0, 1)
    # a little gap right at the button edge too (button corners stand slightly proud of the envelope)
    gap = np.where(is_button, P.BUTTON_EDGE_GAP + (P.BUTTON_GAP - P.BUTTON_EDGE_GAP) * x * x * (3 - 2 * x), 0.0)

    # smoothing the base surface pulls it inward on sharp convex parts (the top ridge);
    # add the (smoothed) inward shift back along the normal so thickness stays as designed
    Vs = b["Vs"]
    dn = np.einsum("ij,ij->i", Vs - V, N)
    num, den = smooth_on_surface(V, N, np.minimum(dn, 0), np.ones(len(V)), P.OUTER_BASE_SIGMA, tree)
    shrink = np.minimum(num / den, 0)
    Vs = Vs - N * shrink[:, None]

    Vs = Vs + (V - Vs) * WALL_W[:, None]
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


def sections(V, F, offset, smooth, shelf=False, n=None):
    m = trimesh.Trimesh(V + offset, F, process=False)
    ymax = m.vertices[:, 1].max()
    ys = list(np.arange(P.SECTION_Y_MIN, ymax - 6, P.SECTION_STEP))
    ys += list(ymax - np.array([6, 4.5, 3.2, 2.2, 1.4, 0.8, 0.4]))
    out = []
    for y in ys:
        poly = slice_loop(m, y)
        if poly is None or poly.area < 1.0:
            continue
        if shelf:
            poly = add_shelf(poly, y)
        xz = resample(poly, n or P.SECTION_POINTS, smooth)
        out.append(np.c_[xz[:, 0], np.full(len(xz), y), xz[:, 1]])
    return np.array(out)


def main(recompute=True):
    if recompute or not FIELDS.exists():
        V, Vs, F, N, t, gap = compute_fields()
    else:
        z = np.load(FIELDS)
        V, Vs, F, N, t, gap = z["V"], z["Vs"], z["F"], z["N"], z["t"], z["gap"]
    inner = sections(V, F, N * (P.CLEARANCE + gap)[:, None], smooth=0)
    # thickness is measured from the mouse surface; over buttons it only has to clear the hover gap,
    # so the gap is not added on top (that made a step at the button seams)
    outer = sections(Vs, F, N * (P.CLEARANCE + np.maximum(t, gap + P.T_MIN))[:, None], smooth=1.0,
                     shelf=True, n=P.OUTER_SECTION_POINTS)
    np.savez(SECTIONS, inner=inner, outer=outer)
    print("inner", inner.shape, "outer", outer.shape, "t range", t.min(), t.max())


if __name__ == "__main__":
    import sys
    main(recompute="--sections-only" not in sys.argv)
