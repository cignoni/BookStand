"""Symmetric curved Voronoi openings on both physical panels."""

from .packing import tangent_circles
from .profile import crown_radius, sag, sculpt
from shapely.affinity import scale
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.ndimage import gaussian_filter1d
from shapely import (
    Polygon,
    MultiPoint,
    box,
    contains_xy,
    voronoi_polygons,
    intersection,
)


# Least spacing between rows, in mm.
PITCH = 7
# Least width of an opening in the patterns other than the grid, in mm.
LEAST = 3
# Height of the diamonds over their width. Sides at exactly 45° would join the
# roofs of the print, these are near 47°.
DIAMOND = 0.94
# Distance between the rows of openings in the shelf and over the crown, in mm.
SHELF_PITCH, CROWN_PITCH = 11, 10
# Longest roof over the crown, in mm. Bridges on a curve sag more.
CROWN_TARGET = 4.95
# Column width that the pitches above are made for, in mm.
COLUMN = 14.2
# Openings in the shelf and crown with a longer roof than this are left out, in mm.
ROOF = 7.7
# Distance below the crown at which roofs start to bend with it, in mm.
CROWN_EDGE = 2
# Longest roof of a pattern that continues over the crown, in mm. Rounded rims add some.
BENT_ROOF = 5.6
# Lloyd passes for shelf and crown when the panels use another pattern.
EVEN = 4


def flip(p, z):
    return scale(p, yfact=-1, origin=(0, z))


def roof_stats(p, slope=None):
    """Longest nearly flat run across the roof of an opening.

    With a slope, only steeper edges count as walls, and the microscopic hull
    edges that can split a roof in two are skipped. The grid keeps the plain 45°
    measure, so that saved designs rebuild unchanged.
    """
    # Traverse clockwise so the opening roof runs left to right.
    v = np.array(p.exterior.coords)
    if p.exterior.is_ccw:
        v = v[::-1]
    edges = np.diff(v, axis=0)
    if slope:
        edges = edges[np.linalg.norm(edges, axis=1) > 1e-4]
    return longest(*edges.T, slope or 1)


def longest(dx, dz, slope=1):
    """Longest run of edges to the right that are flatter than a slope."""
    bad = slope * dx > abs(dz) + 1e-6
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


def uniform(area, count, rng):
    """Independent, uniformly distributed points in a polygon."""
    a, b, c, d = area.bounds
    pts = np.empty((0, 2))
    while len(pts) < count:
        new = rng.uniform((a, b), (c, d), (2 * count, 2))
        pts = np.vstack([pts, new[contains_xy(area, new)]])
    return pts[:count]


def voronoi(pts, area):
    """Voronoi cells of the points, in their order and clipped to a polygon."""
    return intersection(
        voronoi_polygons(MultiPoint(pts), extend_to=area, ordered=True).geoms, area
    )


def poisson_disk(frame, distance, rng):
    """Maximal Poisson-disk sample whose discs of half the distance fit the frame.

    Darts are thrown until gaps are rare. Then the farthest points of the clipped
    Voronoi cells, which are always vertices, either fill a gap or prove that no
    further point fits.
    """
    area = frame.buffer(-distance / 2)
    darts = uniform(area, int(4 * area.area), rng)
    chosen = []
    while len(darts):
        chosen.append(darts[0])
        darts = darts[np.linalg.norm(darts - darts[0], axis=1) >= distance]
    pts = np.array(chosen)
    while True:
        corners = [np.array(q.exterior.coords) for q in voronoi(pts, area)]
        reach = [np.linalg.norm(v - x, axis=1) for v, x in zip(corners, pts)]
        i = np.argmax([r.max() for r in reach])
        if reach[i].max() < distance + 1e-6:
            return pts
        pts = np.vstack([pts, corners[i][reach[i].argmax()]])


def ellipse_height(width, target, slope):
    """Height in use of an ellipse whose roof in the print just meets the target.

    The stand is printed on its side, so the width of an opening is upright there.
    The roof is the part flatter than the slope. Small ellipses are full circles.
    """
    s, t, b = slope**2, target**2, width / 2
    a = np.sqrt((t * s + np.sqrt((t * s) ** 2 + 16 * s * t * b**2)) / (8 * s))
    return min(width, 2 * a)


def ellipse(centre, height, width, web):
    """Ellipse that leaves half a rib inside a larger one of the given half axes."""
    angle = np.linspace(0, 2 * np.pi, 256, endpoint=False)
    c, s = np.cos(angle), np.sin(angle)
    a, b = height - web / 2, width - web / 2
    # Shorter half axes alone would leave slightly thinner ribs at an angle.
    fit = (np.hypot(height * c, width * s) - web / 2) / np.hypot(a * c, b * s)
    return Polygon(centre + min(1, fit.min()) * np.c_[a * c, b * s])


def design(model):
    p = model.p
    ROWS, ACROSS = p["rows"], p["columns"]
    WEB, SIGMA, TARGET, CROWN_DROP = p["web"], p["sigma"], p["target"], p["drop"]
    panels = [
        (model.breaks[4], model.breaks[5], 1, None),
        (model.breaks[7], model.breaks[6], -1, None),
    ]
    gain, blend = model.slide, model.blend

    regular = p["pattern"] == "grid"
    # Long sides of uneven cells near 45° extend a roof once the rims are rounded,
    # so slopes up to 49° count there. The sides of diamonds are near 47°,
    # and strong smoothing flattens them at the tips.
    slope = dict(grid=None, diamond=1.045).get(p["pattern"], 1.15)

    def warp(xy, reverse=False):
        x, z = xy.T
        sign = np.where(x < model.breaks[5] + 10, 1, -1)
        tangent = np.where(sign == 1, model.breaks[5], model.breaks[6])
        ratio = 1 + gain * sag(model, z, CROWN_DROP) / blend
        return np.c_[
            x
            + sign
            * np.maximum(0, (x - tangent) * sign + blend)
            * ((1 / ratio if reverse else ratio) - 1),
            z,
        ]

    # Whether the pattern of the panels also fills the shelf and the crown. The grid
    # has its own even rows there.
    same = p["zones"] == "same" and not regular
    size = p["shelf_size"] / 100
    b5, b6 = model.breaks[5:7]
    middle, half = (b5 + b6) / 2, (b6 - b5) / 2

    def over(x, z):
        """Sheet positions of true lengths measured from the middle of the crown."""
        k = crown_radius(model, z) / model.crown
        ratio = 1 + gain * sag(model, z, CROWN_DROP) / blend
        d = abs(x)
        inside = np.minimum(d, half * k) / k
        return middle + np.sign(x) * (inside + np.maximum(0, d - half * k) / ratio)

    def strip(lo, hi, pitch, target, slope, lean=lambda q: q, size=1):
        """Even openings between two curves across the stand, as on the grid."""
        ACROSS = max(1, round(p["columns"] / size))
        pitch *= size
        z = np.linspace(4, model.width - 4, 101)
        frame = Polygon([*zip(lo(z), z), *zip(hi(z)[::-1], z[::-1])])
        # Narrow columns get lower rows, so that openings keep their proportions.
        pitch *= min(1, (model.width - 8) / ACROSS / COLUMN)
        seeds = []
        for j in range(ACROSS):
            for i in range(20):
                h = 4 + (model.width - 8) * (j + 0.5 + (-1) ** i * 0.23) / ACROSS
                a, b = lo(np.array([h]))[0], hi(np.array([h]))[0]
                n = max(1, round((b - a) / pitch))
                if i < n:
                    seeds.append((i, a + (i + 0.5) * (b - a) / n, h))
        # Row by row, which fixes the order of the random shifts.
        pts = np.array(sorted(seeds, key=lambda q: q[0]))[:, 1:]
        pts = pts + np.random.default_rng([p["seed"], 7]).uniform(-1, 1, pts.shape)
        regions = relax(pts, frame, p["lloyd"] if regular else EVEN)
        found = [opening(smooth(q), target, slope, False) for q in regions]

        def fits(q):
            r = lean(q)
            return max(roof_stats(r, 1), roof_stats(flip(r, 0), 1)) <= ROOF

        # The few that cannot be printed stay solid.
        return [q for q in found if q is not None and fits(q)]

    def shelf():
        """The strip next to the back stays solid for thin books and the bend."""
        lo = model.breaks[2] + (1 if p["front"] else 5)
        hi = model.breaks[3] - 5
        if same:
            frame = box(lo, 4, hi, model.width - 4)
            found = [opening(q) for q in shapes(frame, lo - 5, 1, 3, size)]
            return [q for q in found if q is not None]
        return strip(
            lambda z: np.full_like(z, lo),
            lambda z: np.full_like(z, hi),
            SHELF_PITCH,
            TARGET,
            slope,
            size=size,
        )

    def crown():
        """Openings over the bend, from one panel frame to the other."""

        def edge(z):
            return half * crown_radius(model, z) / model.crown + 5

        # The falling crown tilts roofs, so steeper edges count there.
        target = min(TARGET, CROWN_TARGET)
        result = []

        def sheared(q):
            """Shape on the finished stand, where the crown falls to the sides."""
            x, z = np.array(q.exterior.coords).T
            fall = gain * sag(model, z, CROWN_DROP)
            return Polygon(np.c_[x - np.sign(q.centroid.x) * fall, z])

        for q in strip(lambda z: -edge(z), edge, CROWN_PITCH, target, 1.4, sheared):
            x, z = np.array(q.segmentize(0.55).exterior.coords).T
            result.append(Polygon(np.c_[over(x, z), z]).simplify(0.007))
        return result

    def relax(pts, frame, passes):
        """Voronoi cells after some Lloyd passes."""
        for k in range(passes + 1):
            regions = voronoi(pts, frame)
            pts = np.array([q.centroid.coords[0] for q in regions])
        return regions

    def grid(spec):
        foot, top, sign, _ = spec
        seeds = []
        full = abs(top - foot) - 10
        for i in range(ROWS):
            for j in range(ACROSS):
                h = 4 + (model.width - 8) * (j + 0.5 + (-1) ** i * 0.23) / ACROSS
                height = full + gain * sag(model, h, CROWN_DROP)
                # Short columns get fewer rows, so that openings stay printable.
                rows = min(
                    ROWS,
                    int(np.ceil(ROWS * height / (0.75 * full))),
                    int(height / PITCH),
                )
                if i < rows:
                    x = foot + sign * (5 + (i + 0.5) * height / rows)
                    seeds.append((x, h))
        return np.array(seeds) + np.random.default_rng(p["seed"] + sign).uniform(
            -1.35, 1.35, (len(seeds), 2)
        )

    def diamonds(frame, foot, sign, size):
        """Squares standing on a corner, a whole number across the stand."""
        across = model.width - 8
        half = across / round(across / (size * p["square"] * np.sqrt(2))) / 2
        tall = DIAMOND * half
        # Rows and columns of corners. Centres are where their sum is odd.
        i, j = np.indices((int(model.breaks[-1] / tall), round(across / half) + 1))
        odd = (i + j) % 2 == 1
        x, z = foot + sign * (5 + tall * i[odd]), 4 + half * j[odd]
        squares = [
            Polygon([(a - tall, b), (a, b - half), (a + tall, b), (a, b + half)])
            for a, b in zip(x, z)
        ]
        clipped = intersection(squares, frame)
        return [q for q in clipped if q.geom_type == "Polygon" and not q.is_empty]

    def panel(spec, end):
        """The finished panel laid flat, so that distances are true lengths."""
        foot, top, sign, _ = spec
        z = np.linspace(4, model.width - 4, 101)
        return Polygon(
            [
                (foot + 5 * sign, 4),
                *zip(top + sign * (gain * sag(model, z, CROWN_DROP) + end(z)), z),
                (foot + 5 * sign, model.width - 4),
            ]
        )

    def shapes(frame, foot, sign, key, size=1):
        """Openings of a frame before the roofs are checked, and their axes.

        The key sets the random numbers apart from those of the other frames.
        """
        if p["pattern"] == "circles":
            height = width = max(p["smallest"], size * p["largest"])
            if p["shape"] == "ellipse":
                height = ellipse_height(width, TARGET, slope)
            least, most = [(x + WEB) / 2 for x in (p["smallest"], height)]
            # Tangent circles stay tangent when the plane is stretched to ellipses.
            squash = (height + WEB) / (width + WEB)
            rng = np.random.default_rng([p["seed"], key])
            squashed = scale(frame, yfact=squash, origin=(0, 0))
            centres, radii = tangent_circles(squashed, least, most, rng, p["packing"])
            centres = centres / [1, squash]
            return [
                (ellipse(c, r, r / squash, WEB), c[1]) for c, r in zip(centres, radii)
            ]
        if p["pattern"] == "diamond":
            return [smooth(q) for q in diamonds(frame, foot, sign, size)]
        spec = panels[0] if sign > 0 else panels[1]
        if regular:
            pts = grid(spec)
        else:
            rng = np.random.default_rng([p["seed"], key])
            if p["pattern"] == "random":
                # As dense as on the panel, whose frame ends below the crown.
                area = panel(spec, lambda z: 0 * z - 5).area
                count = round(p["points"] * frame.area / area / size**2)
                pts = uniform(frame, count, rng)
            else:
                pts = poisson_disk(frame, size * p["distance"], rng)
        return [smooth(q) for q in relax(pts, frame, p["lloyd"])]

    def smooth(cell):
        p = cell.buffer(-WEB / 2)
        if p.is_empty:
            return None
        _, b, _, d = p.bounds

        def overlap(z):
            return p.intersection(flip(p, z))

        z = minimize_scalar(
            lambda h: -overlap(h).area, bounds=(b, d), method="bounded"
        ).x
        if overlap(z).area <= 4:
            return None
        return round_loop(overlap(z), z, SIGMA), z

    def opening(shape, TARGET=TARGET, slope=slope, round_=p["pattern"] == "circles"):
        if shape is None:
            return None
        q, z = shape
        if round_:
            return q  # Its shape already sets the roof.
        if roof_stats(q, slope) > TARGET:
            # A parabolic cap has unit slope at +/-R. Round the joins too.
            a, b, c, d = q.bounds
            x = np.linspace(a, c, 129)
            peak = (a + c) / 2
            if not regular:
                # Uneven cells lean, so put the cap on the middle of their top.
                peak = q.intersection(box(a, d - 0.05, c, d)).centroid.x
            # A roof over the curved crown sags more, so it may be shorter still.
            tight = (1.95, 1.7) if TARGET <= CROWN_TARGET else ()
            for radius in (3.15, 2.85, 2.55, 2.25, *tight):
                y = d - (x - peak) ** 2 / (2 * radius)
                base = min(b - 30, y.min() - 1)
                upper = Polygon([*zip(x, y), (c, base), (a, base)])
                r = round_loop(
                    q.intersection(upper).intersection(flip(upper, z)), z, 0.64
                )
                if roof_stats(r, slope) <= TARGET:
                    break
            q = r
        if q.area <= 4 or not regular and q.buffer(-LEAST / 2).is_empty:
            return None
        assert q.is_valid and q.symmetric_difference(flip(q, z)).area < 1e-5
        return q

    def bend(z):
        """True length from the top of a panel to the middle of the crown."""
        return half * crown_radius(model, z) / model.crown

    def onto(q, spec):
        """Sheet position of an opening that may reach over the crown."""
        _, top, sign, _ = spec
        xy = np.array(q.segmentize(0.55).exterior.coords)
        beyond = (xy[:, 0] - top) * sign - gain * sag(model, xy[:, 1], CROWN_DROP)
        flat = warp(np.c_[xy[:, 0] - sign * np.maximum(beyond, 0), xy[:, 1]], True)
        flat[:, 0] += (
            sign * np.maximum(beyond, 0) * model.crown / crown_radius(model, xy[:, 1])
        )
        return Polygon(flat)

    def solid_roof(q):
        """Longest roof of an opening on the finished stand, in both directions."""
        s, z = np.array(q.exterior.coords)[:: -1 if q.exterior.is_ccw else 1].T
        place = sculpt(model, np.c_[model.curve(s), z])[:, :2].astype(float)
        step = np.linalg.norm(np.diff(place, axis=0), axis=1) * np.sign(np.diff(s))
        # The outer face of the bend is longer than the middle of the wall.
        s, middle = (s[1:] + s[:-1]) / 2, (z[1:] + z[:-1]) / 2
        bent = (s > b5) & (s < b6)
        step[bent] *= (1 + model.t(s) / 2 / crown_radius(model, middle))[bent]
        # The path closes only on the panels, so measure the edges, not the shape.
        return max(longest(step * k, np.diff(z), 1.15) for k in (1, -1))

    def continued(spec):
        """Openings of a panel and of the half of the crown that follows it."""
        foot, _, sign, _ = spec
        result = []
        for shape in shapes(panel(spec, bend), foot, sign, sign + 1):
            if shape is None:
                continue
            x, z = shape[0].centroid.coords[0]
            beyond = (x - spec[1]) * sign - gain * sag(
                model, np.array([z]), CROWN_DROP
            )[0]
            bent = beyond > -CROWN_EDGE and p["pattern"] in ("random", "poisson")
            q = opening(shape, CROWN_TARGET, 1.4) if bent else opening(shape)
            # A steep crown tilts roofs. Narrow the openings whose roof gets too long.
            for factor in np.arange(1, 0.35, -0.05):
                if q is None:
                    break
                r = onto(scale(q, factor, 1, origin="centroid"), spec)
                if beyond < -2 * half or solid_roof(r) <= BENT_ROOF:
                    if factor == 1 or not r.buffer(-LEAST / 2).is_empty:
                        result.append(r.simplify(0.007))
                    break
        return result

    extra = shelf() if p["open_shelf"] else []
    if p["open_crown"] and same:
        return extra + [q for spec in panels for q in continued(spec)]
    if p["open_crown"]:
        extra += crown()
    # Slivers along a steep crown or between close sites are too small to print and stay solid.
    openings = [
        opening(q)
        for spec in panels
        for q in shapes(panel(spec, lambda z: 0 * z - 5), spec[0], spec[2], spec[2] + 1)
    ]
    holes = [q for q in openings if q is not None]
    return extra + [
        Polygon(warp(np.array(p.segmentize(0.55).exterior.coords), True)).simplify(
            0.007
        )
        for p in holes
    ]
