"""Symmetric curved Voronoi openings on both physical panels."""

from .profile import sag
from shapely.affinity import scale
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.ndimage import gaussian_filter1d
from shapely import Polygon, MultiPoint, voronoi_polygons, intersection


def flip(p, z):
    return scale(p, yfact=-1, origin=(0, z))


def roof_stats(p):
    # Traverse clockwise so the opening roof runs left to right.
    v = np.array(p.exterior.coords)
    if p.exterior.is_ccw:
        v = v[::-1]
    dx, dz = np.diff(v, axis=0).T
    bad = dx > abs(dz) + 1e-6
    runs = np.split(
        np.roll(dx * bad, -np.argmin(bad)), np.where(~np.roll(bad, -np.argmin(bad)))[0]
    )
    return max(a.sum() for a in runs)


def round_loop(p, z, sigma):
    # Gaussian convolution of a periodic arc-length parametrization.
    v = np.asarray(p.exterior.coords)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=1))]
    u = np.arange(256) * t[-1] / 256
    xy = np.array([np.interp(u, t, c) for c in v.T]).T
    xy = gaussian_filter1d(xy, sigma * 256 / t[-1], axis=0, mode="wrap")
    return MultiPoint(np.vstack([xy, xy * [1, -1] + [0, 2 * z]])).convex_hull


def design(model):
    p = model.p
    ROWS, ACROSS = p["rows"], p["columns"]
    WEB, SIGMA, TARGET, CROWN_DROP = p["web"], p["sigma"], p["target"], p["drop"]
    panels = [
        (model.breaks[4], model.breaks[5], 1, None),
        (model.breaks[7], model.breaks[6], -1, None),
    ]
    back = model.unit(90 + model.rear)
    bis = -(model.u + back)
    bis /= np.linalg.norm(bis)
    gain = (bis @ model.u) / (-bis[1] - bis @ model.n)

    def warp(xy, reverse=False):
        x, z = xy.T
        sign = np.where(x < model.breaks[5] + 10, 1, -1)
        tangent = np.where(sign == 1, model.breaks[5], model.breaks[6])
        ratio = 1 + gain * sag(model, z, CROWN_DROP) / 78
        return np.c_[
            x
            + sign
            * np.maximum(0, (x - tangent) * sign + 78)
            * ((1 / ratio if reverse else ratio) - 1),
            z,
        ]

    def cells(spec):
        foot, top, sign, _ = spec
        z = np.linspace(4, model.width - 4, 101)
        frame = Polygon(
            [
                (foot + 5 * sign, 4),
                *zip(top + sign * (gain * sag(model, z, CROWN_DROP) - 5), z),
                (foot + 5 * sign, model.width - 4),
            ]
        )
        seeds = []
        for i in range(ROWS):
            for j in range(ACROSS):
                h = 4 + (model.width - 8) * (j + 0.5 + (-1) ** i * 0.23) / ACROSS
                x = foot + sign * (
                    5
                    + (i + 0.5)
                    * (abs(top - foot) - 10 + gain * sag(model, h, CROWN_DROP))
                    / ROWS
                )
                seeds.append((x, h))
        pts = np.array(seeds) + np.random.default_rng(p["seed"] + sign).uniform(
            -1.35, 1.35, (len(seeds), 2)
        )
        for k in range(p["lloyd"] + 1):
            regions = intersection(
                voronoi_polygons(MultiPoint(pts), ordered=True).geoms, frame
            )
            pts = np.array([p.centroid.coords[0] for p in regions])
        return regions

    def opening(cell):
        p = cell.buffer(-WEB / 2)
        _, b, _, d = p.bounds

        def overlap(z):
            return p.intersection(flip(p, z))

        z = minimize_scalar(
            lambda h: -overlap(h).area, bounds=(b, d), method="bounded"
        ).x
        q = round_loop(overlap(z), z, SIGMA)
        corrected = roof_stats(q) > TARGET
        if corrected:
            # A parabolic cap has unit slope at +/-R. Round the joins too.
            a, b, c, d = q.bounds
            x = np.linspace(a, c, 129)
            for radius in (3.15, 2.85, 2.55, 2.25):
                y = d - (x - (a + c) / 2) ** 2 / (2 * radius)
                upper = Polygon([*zip(x, y), (c, b - 30), (a, b - 30)])
                r = round_loop(
                    q.intersection(upper).intersection(flip(upper, z)), z, 0.64
                )
                if roof_stats(r) <= TARGET:
                    break
            q = r
        assert (
            q.is_valid and q.area > 4 and q.symmetric_difference(flip(q, z)).area < 1e-5
        )
        return q, corrected

    holes, corrected = zip(*(opening(p) for spec in panels for p in cells(spec)))

    return [
        Polygon(warp(np.array(p.segmentize(0.55).exterior.coords), True)).simplify(
            0.007
        )
        for p in holes
    ]
