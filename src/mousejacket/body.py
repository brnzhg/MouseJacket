"""The jacket's outside: a dome (BODY table) with a scoop cut for the thumb (PLATFORM, SCOOP_WALL).

Both are plain smooth surfaces. Their meeting edge is rounded while the surface is computed, not
with a CAD fillet (the kernel can't build that one), so dome, platform and the transition between
them come out as one continuous surface. jacket.py then only trims it.
"""

import numpy as np
import trimesh
from build123d import Edge, Plane, Polyline, Solid, Vector, Wire, extrude, make_face
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial import cKDTree
from shapely.geometry import LineString

from . import params as P
from .cavity import slice_loop
from .paths import LIFT_ENVELOPE

SECTION_CENTER = (3.0, 25.0)  # (x, z) inside every section; sections are described around it


def loft(sections):
    """Smooth closed solid through sections that have matching points (n, m, 3)."""
    # the same knots in every section (from the average spacing) keep the surface light and ripple-free
    step = np.linalg.norm(np.roll(sections, -1, 1) - sections, axis=2)
    step = (step / step.sum(1, keepdims=True)).mean(0)
    knots = [0.0, *np.cumsum(step)[:-1].tolist(), 1.0]
    return Solid.loft([Wire([Edge.make_spline([Vector(*p) for p in s], periodic=True, parameters=knots)])
                       for s in sections])


def _mouse_point(poly, xz):
    """Where the ray from SECTION_CENTER through xz leaves the mouse section."""
    c = np.array(SECTION_CENTER)
    d = np.asarray(xz, float) - c
    hit = poly.exterior.intersection(LineString([c, c + d / np.hypot(*d) * 200]))
    pts = [np.array(g.coords[0]) for g in getattr(hit, "geoms", [hit])]
    return max(pts, key=lambda p: np.hypot(*(p - c)))


def dome_sections(n_body=60, n_lip=16, m=360):
    """Dense (section, point, xyz) grid on the dome, front to back."""
    ys = sorted(P.BODY)
    pts = np.array([P.BODY[y] for y in ys], float)           # station, point, (x, z)
    tip = np.tile([P.BODY_TIP[0], P.BODY_TIP[2]], (1, pts.shape[1], 1))
    track = np.concatenate([np.concatenate([pts, tip]),
                            np.r_[ys, P.BODY_TIP[1]][:, None, None] * np.ones((1, pts.shape[1], 1))], axis=2)
    # parameterise by typical travel of the points, so the dome closes roundly at the tip
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(track, axis=0), axis=2).mean(1))]
    q = CubicSpline(u, track, bc_type="natural")(u[-1] * np.sin(np.linspace(0, np.pi / 2 * 0.97, n_body)))
    body = q[:, :, [0, 2, 1]]

    # front lip: quarter-ellipse from the full body down to LIP_THICKNESS over the mouse
    env = trimesh.load(LIFT_ENVELOPE)
    c = np.array(SECTION_CENTER)
    y_end = P.PALM_FRONT_Y - 0.3  # a little past the cut
    first = body[0]
    slope = (body[1] - body[0]) / (body[1][0, 1] - body[0][0, 1])
    ma, mb = (np.array([_mouse_point(slice_loop(env, y), p) for p in first[:, [0, 2]]]) for y in (y_end, P.LIP_START))
    lip = []
    for a in np.sin(np.linspace(0, np.pi / 2, n_lip + 1))[1:]:
        y = P.LIP_START + (y_end - P.LIP_START) * a
        full = (first + slope * (y - P.LIP_START))[:, [0, 2]]
        on_mouse = mb + (ma - mb) * a
        d = on_mouse - c
        thin = on_mouse + d / np.linalg.norm(d, axis=1, keepdims=True) * P.LIP_THICKNESS
        xz = thin + (full - thin) * np.sqrt(1 - (0.97 * a) ** 2)
        lip.append(np.c_[xz[:, 0], np.full(len(xz), y), xz[:, 1]])
    table = np.array(lip[::-1] + list(body))

    # closed smooth curve through the table's points, same parameter in every section
    ring = np.concatenate([table, table[:, :1]], axis=1)
    v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ring, axis=1), axis=2)[n_lip:n_lip + n_body // 2].mean(0))]
    return CubicSpline(v, ring, axis=1, bc_type="periodic")(np.linspace(0, v[-1], m, endpoint=False))


def scoop_surface(n=160):
    """(row, point, xyz) grid on the scoop: the PLATFORM curve sweeping up into SCOOP_WALL."""
    pl, w = np.array(P.PLATFORM, float), np.array(P.SCOOP_WALL, float)
    floor = CubicSpline(pl[:, 0], pl[:, 1], bc_type="natural")
    at70, at40 = PchipInterpolator(w[:, 0], w[:, 1]), PchipInterpolator(w[:, 0], w[:, 2])
    y = np.linspace(pl[0, 0], pl[-1, 0], n)[:, None]
    f, run = floor(y), (at40(y) - at70(y)) / 30              # run: how far the wall leans, per mm up
    foot = at40(y) - run * (f - 40)
    u = np.sinh(np.linspace(-2.6, 2.6, n)) / np.sinh(2.6)    # finer around the bend
    x = foot + np.where(u < 0, u * 60 * run, u * 60)
    h = (foot - x) / run                                     # height of the bare wall above the floor
    return np.stack([x, y * np.ones_like(x), f + (h + np.hypot(h, P.SCOOP_COVE)) / 2], axis=2)


class _Side:
    """Signed distance to a gridded surface, positive on the side its normals point to."""

    def __init__(self, grid, closed, toward):
        dv = (np.roll(grid, -1, 1) - np.roll(grid, 1, 1)) if closed else np.gradient(grid, axis=1)
        n = np.cross(np.gradient(grid, axis=0), dv)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        n *= np.sign((n * toward(grid)).sum())
        self.p, self.n = grid.reshape(-1, 3), n.reshape(-1, 3)
        self.tree = cKDTree(self.p)

    def __call__(self, q):
        d, i = self.tree.query(q, k=4)
        w = 1 / (d ** 2 + 1e-6)
        s = np.einsum("ijk,ijk->ij", q[:, None] - self.p[i], self.n[i])
        return (s * w).sum(1) / w.sum(1)


def outer_sections():
    """Dome minus scoop with a rounded edge, as matching sections around SECTION_CENTER."""
    dome = dome_sections()
    c0 = np.array([SECTION_CENTER[0], 0, SECTION_CENTER[1]])
    out_of_dome = _Side(dome, True, lambda g: g - g.mean(1, keepdims=True))
    into_scoop = _Side(scoop_surface(), False, lambda g: np.array([0, 0, 1.0]))

    # finer steps over the platform and its edges than round the plain palm side
    # (starting at the bottom, so the surface's seam is trimmed off with the base)
    ang = np.radians(np.r_[np.arange(-90, 30, 3), np.arange(30, 125, 1.25), np.arange(125, 270, 3.5)])
    ys = dome[:, 0, 1]
    ys = np.interp(np.linspace(0, 1, 56), np.linspace(0, 1, len(ys)), ys)
    t = np.clip((ys - 30) / (P.BODY_TIP[1] - 30), 0, 1)[:, None]
    t = t * t * (3 - 2 * t)
    cx = SECTION_CENTER[0] + (P.BODY_TIP[0] - SECTION_CENTER[0]) * t
    cz = SECTION_CENTER[1] + (P.BODY_TIP[2] - SECTION_CENTER[1]) * t
    at = lambda r: np.stack([cx + r * np.cos(ang), ys[:, None] * np.ones_like(r), cz + r * np.sin(ang)], 2).reshape(-1, 3)
    shape = (len(ys), len(ang))
    R = np.interp(at(np.ones(shape))[:, 1], *np.array(P.SCOOP_ROUND, float).T)

    def outside(r):
        q = at(r)
        a, b = out_of_dome(q), into_scoop(q)
        # inside both by more than R: plain max; otherwise a quarter-round of radius R
        return (np.minimum(np.maximum(a, b), -R) + np.hypot(np.maximum(a + R, 0), np.maximum(b + R, 0))).reshape(shape)

    lo, hi = np.zeros(shape), np.full(shape, 90.0)
    for _ in range(18):
        mid = (lo + hi) / 2
        o = outside(mid) > 0
        lo, hi = np.where(o, lo, mid), np.where(o, mid, hi)
    return at((lo + hi) / 2).reshape(*shape, 3)


def front_trim():
    """Everything to remove in front: the palm side ends at PALM_FRONT_Y, the thumb side at THUMB_FRONT_Y."""
    x_step = 8.0  # inside the mouse, so the step itself never shows
    cut = extrude(make_face(Plane.XY * Polyline(
        (-90, -90), (90, -90), (90, P.THUMB_FRONT_Y), (x_step, P.THUMB_FRONT_Y),
        (x_step, P.PALM_FRONT_Y), (-90, P.PALM_FRONT_Y), (-90, -90))), amount=120, both=True)
    return cut


def checked(solid, what):
    """Stop rather than carry on with a solid the kernel got wrong."""
    if solid is None or not solid.is_valid or solid.volume <= 0:
        raise RuntimeError(f"{what} produced a broken solid")
    return solid


def _try_fillet(body, radius, edges, what):
    """Round edges, stepping the radius down if the kernel can't build it."""
    for r in (radius, radius * 0.75, radius * 0.5, radius * 0.3):
        try:
            out = body.fillet(r, edges)
        except ValueError:
            continue
        if out.is_valid:
            if r != radius:
                print(f"note: {what} rounded {r:.2f} instead of {radius:.2f} mm")
            return out
    print(f"WARNING: could not round {what}")
    return body


def _box(e):
    b = e.bounding_box()
    return b.min, b.max


def outer_body(below_base):
    # base first: it removes the surface's seam, which the front trim can't cut across
    body = checked((loft(outer_sections()) - below_base).solid(), "base cut")
    body = checked((body - front_trim()).solid(), "front trim")
    front = lambda lo, hi, y: abs(lo.Y - y) < 1e-3 and abs(hi.Y - y) < 1e-3

    # round the platform's front end: down the thumb side and across the top
    end = [e for e in body.edges() for lo, hi in [_box(e)]
           if front(lo, hi, P.THUMB_FRONT_Y) and hi.X > 26 and hi.Z - lo.Z > 15]
    body = _try_fillet(body, P.THUMB_CORNER, end, "platform front end")

    # front edge of the overhang (outer side)
    lip = [e for e in body.edges() for lo, hi in [_box(e)]
           if front(lo, hi, P.PALM_FRONT_Y) and lo.X < -20 and hi.Z - lo.Z > 30]
    return _try_fillet(body, P.EDGE_ROUND, lip, "overhang front edge")
