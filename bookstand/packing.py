"""Fill a convex panel with tangent circles."""

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_array
from scipy.spatial import cKDTree
from shapely import contains_xy

PITCH = 0.35  # Spacing of the search grid, in mm.
STEP = 1.0  # Largest move and change of radius in one packing pass, in mm.
SETTLED = 1e-5  # Relative gain in area below which the packing has settled.


def grow(centres, radii, normal, offset, least, most):
    """Move and resize all circles together, so that they cover more area.

    A linear programme finds the best small change. The distances are linearised.
    The true ones are never shorter, so the circles cannot overlap. A slight pull
    towards the origin lets circles with room around them come to rest on others.
    """
    n = len(radii)
    # Only neighbours that one step can bring into contact matter.
    pairs = cKDTree(centres).query_pairs(2 * (most + 3 * STEP), output_type="ndarray")
    i, j = pairs[np.lexsort(pairs.T)].T
    away = centres[i] - centres[j]
    size = np.linalg.norm(away, axis=1)
    gap = size - radii[i] - radii[j]
    near = gap < 5 * STEP
    i, j, gap, away = i[near], j[near], gap[near], (away / size[:, None])[near]
    room = centres @ normal.T - offset - radii[:, None]
    k, wall = np.nonzero(room < 3 * STEP)
    # Each row says that a gap may not become negative.
    a = np.arange(len(i))
    b = len(i) + np.arange(len(k))
    x, y, r = np.arange(3 * n).reshape(3, n)
    rows = [a, a, a, a, a, a, b, b, b]
    columns = [x[i], y[i], x[j], y[j], r[i], r[j], x[k], y[k], r[k]]
    one, single = np.ones(len(a)), np.ones(len(b))
    values = [*-away.T, *away.T, one, one, *-normal[wall].T, single]
    change = linprog(
        np.r_[np.full(2 * n, 1e-3 * least), -radii],
        csr_array(
            (np.concatenate(values), (np.concatenate(rows), np.concatenate(columns))),
            (len(a) + len(b), 3 * n),
        ),
        np.maximum(0, np.r_[gap, room[k, wall]]),
        bounds=np.c_[
            np.r_[np.full(2 * n, -STEP), np.maximum(least - radii, -STEP)],
            np.r_[np.full(2 * n, STEP), np.minimum(most - radii, STEP)],
        ],
        method="highs-ipm",
    )
    if not change.success:
        raise RuntimeError(f"Circle packing failed: {change.message}")
    return centres + change.x[: 2 * n].reshape(2, n).T, radii + change.x[2 * n :]


def tangent_circles(frame, least, most, rng, passes=0):
    """Centres and radii of circles that touch without overlapping.

    Circles of random size are placed first, each against two others or the border.
    When the largest one no longer fits, the largest empty circle is added, which
    touches three of them, until it would be smaller than the least radius.
    Packing passes then move and grow all circles together. When that settles,
    circles are added in the gaps that opened, for as long as there are any.
    """
    a, b, c, d = frame.bounds
    x, y = np.arange(a, c, PITCH), np.arange(b, d, PITCH)
    grid = np.stack(np.meshgrid(x, y, indexing="ij"), axis=-1)

    # Inward unit normals and offsets of the border.
    v = np.array(frame.exterior.coords)
    e = np.diff(v, axis=0)
    normal = e[:, ::-1] * [-1, 1] / np.linalg.norm(e, axis=1)[:, None]
    normal *= 1 if frame.exterior.is_ccw else -1
    offset = (normal * v[:-1]).sum(axis=1)
    # The crown is one smooth side made of many short edges.
    sides = [np.flatnonzero(np.abs(normal @ n - 1) < 1e-9) for n in [(0, 1), (0, -1)]]
    foot = np.flatnonzero(np.abs(np.abs(normal[:, 0]) - 1) < 1e-9)
    foot = foot[np.argsort(-np.linalg.norm(e[foot], axis=1))[:1]]
    rest = np.setdiff1d(np.arange(len(e)), np.r_[(*sides, foot)])
    walls = [k for k in (*sides, foot, rest) if len(k)]
    centres, radii = np.empty((0, 2)), np.empty(0)

    def gaps(p):
        """Distance and direction from every wall and circle to a point."""
        away = p - centres
        size = np.linalg.norm(away, axis=1)
        near = [k[np.argmin(normal[k] @ p - offset[k])] for k in walls]
        return (
            np.r_[normal[near] @ p - offset[near], size - radii],
            np.vstack([normal[near], away / size[:, None]]),
        )

    def room(points):
        r = (points @ normal.T - offset).min(axis=1)
        if len(radii):
            away = np.linalg.norm(points[:, None] - centres, axis=2) - radii
            r = np.minimum(r, away.min(axis=1))
        return r

    def slide(p, r):
        """Move a circle with room around it to the nearest object it can touch."""
        gap, direction = gaps(p)
        k = gap.argmin()
        low, high = 0, gap[k] - r
        for _ in range(40):
            middle = (low + high) / 2
            if room((p - middle * direction[k])[None])[0] >= r:
                low = middle
            else:
                high = middle
        return p - low * direction[k]

    def fill():
        """Add circles until no gap is left for the least one."""
        nonlocal centres, radii
        # Distance to the nearest and second nearest object, exact up to the reach.
        reach = 2 * most + PITCH
        first = np.full(grid.shape[:2], np.inf)
        second = first.copy()

        def add(distance, window=...):
            f, s = first[window], second[window]
            s[:] = np.minimum(s, np.maximum(f, distance))
            f[:] = np.minimum(f, distance)

        def surround(p, r):
            low = np.maximum(0, ((p - r - reach - (a, b)) / PITCH).astype(int))
            high = ((p + r + reach - (a, b)) / PITCH).astype(int) + 2
            window = tuple(slice(*s) for s in zip(low, high))
            add(np.linalg.norm(grid[window] - p, axis=-1) - r, window)

        for k in walls:
            add((grid @ normal[k].T - offset[k]).min(axis=-1))
        first[~contains_xy(frame, grid[..., 0], grid[..., 1])] = -np.inf
        for p, r in zip(centres, radii):
            surround(p, r)
        star = np.stack(np.meshgrid(*[np.linspace(-1, 1, 9)] * 2), -1).reshape(-1, 2)

        while True:
            i = np.unravel_index(first.argmax(), first.shape)
            if first[i] < least - PITCH:
                return
            if first[i] >= most:
                # Slide a circle of random size along one neighbour to a second.
                r = rng.uniform(least, most)
                touching = np.argwhere((first >= r) & (first < r + PITCH))
                start = touching[rng.integers(len(touching))]
                touching = touching[
                    (np.abs(touching - start) * PITCH).max(axis=1) < 2 * most
                ]
                p = begin = grid[tuple(touching[second[tuple(touching.T)].argmin()])]
                for _ in range(6):
                    gap, direction = gaps(p)
                    k = np.argsort(gap)[:2]
                    p = p + np.linalg.lstsq(direction[k], r - gap[k], rcond=1e-3)[0]
                if abs(room(p[None])[0] - r) > 1e-6:
                    p = slide(begin, r)  # No place for two.
                r = min(r, room(p[None])[0])
            else:
                p, step = grid[i], PITCH
                while step > 1e-5:
                    near = p + step * star
                    p = near[room(near).argmax()]
                    step /= 2.5
                r = room(p[None])[0]
                if r > most:
                    p, r = slide(p, most), most
            if r < least - 1e-6:
                # Too small. Skip this gap.
                first[tuple(slice(max(0, k - 2), k + 3) for k in i)] = -np.inf
                continue
            centres, radii = np.vstack([centres, p]), np.r_[radii, r]
            surround(p, r)

    fill()
    for _ in range(passes):
        before = radii @ radii
        centres, radii = grow(centres, radii, normal, offset, least, most)
        if radii @ radii < before * (1 + SETTLED):
            count = len(radii)
            fill()
            if len(radii) == count:
                break
    return centres, radii
