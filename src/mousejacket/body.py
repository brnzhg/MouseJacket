"""The jacket's outside: a dome lofted from the BODY table, with a scoop cut for the thumb."""

import numpy as np
import trimesh
from build123d import Plane, Polyline, Solid, Spline, Wire, extrude, fillet, make_face
from scipy.interpolate import CubicSpline
from shapely.geometry import LineString

from . import params as P
from .cavity import slice_loop
from .paths import LIFT_ENVELOPE

SECTION_CENTER = (3.0, 25.0)  # (x, z) the lip shrinks toward


def _mouse_point(poly, xz):
    """Where the ray from SECTION_CENTER through xz leaves the mouse section."""
    c = np.array(SECTION_CENTER)
    d = np.asarray(xz, float) - c
    hit = poly.exterior.intersection(LineString([c, c + d / np.hypot(*d) * 200]))
    pts = [np.array(g.coords[0]) for g in getattr(hit, "geoms", [hit])]
    return max(pts, key=lambda p: np.hypot(*(p - c)))


def body_sections():
    ys = sorted(P.BODY)
    pts = np.array([P.BODY[y] for y in ys], float)           # station, point, (x, z)
    tip = np.tile([P.BODY_TIP[0], P.BODY_TIP[2]], (1, pts.shape[1], 1))
    track = np.concatenate([np.concatenate([pts, tip]),
                            np.r_[ys, P.BODY_TIP[1]][:, None, None] * np.ones((1, pts.shape[1], 1))], axis=2)
    # parameterise by typical travel of the points, so the dome closes roundly at the tip
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(track, axis=0), axis=2).mean(1))]
    f = CubicSpline(u, track, bc_type="natural")
    secs = []
    for s in np.r_[np.linspace(0, u[-2], 13), u[-2] + (u[-1] - u[-2]) * np.array([.25, .5, .7, .85, .95])]:
        q = f(s)
        secs.append(np.c_[q[:, 0], q[:, 2], q[:, 1]])

    # front lip: quarter-ellipse from the full body down to LIP_THICKNESS over the mouse
    env = trimesh.load(LIFT_ENVELOPE)
    y_end = P.PALM_FRONT_Y - 0.3  # a little past the cut
    first = secs[0]
    slope = (secs[1] - secs[0]) / (secs[1][0, 1] - secs[0][0, 1])
    ma, mb = (np.array([_mouse_point(slice_loop(env, y), p) for p in first[:, [0, 2]]]) for y in (y_end, P.LIP_START))
    lip = []
    for a in np.linspace(0, 1, 7)[1:]:
        y = P.LIP_START + (y_end - P.LIP_START) * a
        full = (first + slope * (y - P.LIP_START))[:, [0, 2]]
        m = mb + (ma - mb) * a
        d = m - np.array(SECTION_CENTER)
        thin = m + d / np.linalg.norm(d, axis=1, keepdims=True) * P.LIP_THICKNESS
        w = np.sqrt(1 - (0.97 * a) ** 2)
        q = thin + (full - thin) * w
        lip.append(np.c_[q[:, 0], np.full(len(q), y), q[:, 1]])
    return lip[::-1] + secs


def dome():
    wires = [Wire([Spline(*[tuple(p) for p in s], periodic=True)]) for s in body_sections()]
    return Solid.loft(wires)


def scoop():
    """Prism along y: flat platform, cove, and a wall leaning back toward the palm side."""
    lean = np.tan(np.radians(P.SCOOP_LEAN))
    x_foot = P.SCOOP_RIM_X + (P.SCOOP_RIM_Z - P.PLATFORM_Z) * lean
    x_top = P.SCOOP_RIM_X - (100 - P.SCOOP_RIM_Z) * lean
    outline = make_face(Plane.XZ * Polyline((x_foot, P.PLATFORM_Z), (80, P.PLATFORM_Z), (80, 100),
                                            (x_top, 100), (x_foot, P.PLATFORM_Z)))
    foot = outline.vertices().sort_by_distance((x_foot, 0, P.PLATFORM_Z))[0]
    face = fillet(foot, P.SCOOP_COVE)
    return extrude(face, amount=100, both=True)


def front_trim():
    """Everything to remove in front: the palm side ends at PALM_FRONT_Y, the thumb side at THUMB_FRONT_Y."""
    x_step = 8.0  # inside the mouse, so the step itself never shows
    cut = extrude(make_face(Plane.XY * Polyline(
        (-90, -90), (90, -90), (90, P.THUMB_FRONT_Y), (x_step, P.THUMB_FRONT_Y),
        (x_step, P.PALM_FRONT_Y), (-90, P.PALM_FRONT_Y), (-90, -90))), amount=120, both=True)
    return cut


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
    # All trimming comes first: the kernel can't round the scoop's outline where it runs into the
    # curled lip, or the platform corner where it wraps under the base.
    body = (dome() - scoop() - front_trim() - below_base).solid()
    front = lambda lo, hi, y: abs(lo.Y - y) < 1e-3 and abs(hi.Y - y) < 1e-3

    # platform's front outer corner: the edge down the thumb side of its front face
    corner = [e for e in body.edges() for lo, hi in [_box(e)]
              if front(lo, hi, P.THUMB_FRONT_Y) and hi.X > 26 and hi.Z - lo.Z > 15]
    body = _try_fillet(body, P.THUMB_CORNER, corner, "platform front corner")

    # the scoop's outline: rim, back and platform edge form one continuous curve
    outline = [e for e in body.edges() for lo, hi in [_box(e)]
               if lo.Z > P.PLATFORM_Z - 0.01 and hi.Y > P.THUMB_FRONT_Y + 1
               and not (hi.X - lo.X < 1e-3 and hi.Z - lo.Z < 1e-3)]
    body = _try_fillet(body, P.SCOOP_FILLET, outline, "scoop outline")

    # front edge of the overhang (outer side)
    lip = [e for e in body.edges() for lo, hi in [_box(e)]
           if front(lo, hi, P.PALM_FRONT_Y) and lo.X < -20 and hi.Z - lo.Z > 30]
    return _try_fillet(body, P.EDGE_ROUND, lip, "overhang front edge")
