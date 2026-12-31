"""Gmsh skin, rounded cross-sections and solid extrusion, from experiment 09."""

import gmsh
import numpy as np
from scipy.spatial import cKDTree
from .profile import crown_radius
from .project import has_logo


# Unit right angle, equally spaced neighbours down the two rays. Each
# synchronous Laplacian pass leaves the difference of coordinates invariant.
def kernel(steps=64, pitch=0.125):
    u = np.arange(-100, 101) * pitch
    xy = np.maximum(0, np.c_[u, -u])
    for _ in range(steps):
        xy[1:-1] = 0.5 * xy[1:-1] + 0.25 * (xy[:-2] + xy[2:])
    return u[100:], xy[100:, 1]


def samples(poly, pitch):
    p = np.asarray(poly.exterior.coords)
    a, b = p[:-1], p[1:]
    # Orientation independent, outward from opening into material.
    e = b - a
    lengths = np.linalg.norm(e, axis=1)
    n = e[:, [1, 0]] * [1, -1] / lengths[:, None] * (1 if poly.exterior.is_ccw else -1)
    v = n + np.roll(n, 1, axis=0)
    v /= np.linalg.norm(v, axis=1)[:, None]
    return np.vstack(
        [
            np.linspace([*x, *r], [*y, *s], int(np.ceil(d / pitch)), endpoint=False)
            for x, y, r, s, d in zip(a, b, v, np.roll(v, -1, axis=0), lengths)
        ]
    )


def rim_mapping(model, holes, draft=False):
    distance, delta = kernel()
    rim = np.vstack(
        [
            samples(p.simplify(0.055) if draft else p, 0.18 if draft else 0.035)
            for p in holes
        ]
    )
    tree = cKDTree(rim[:, :2])

    def coords(uv, factor, strength):
        # factor ranges from -1 to 1 across thickness. Restrict smoothing
        # to the nearest rim and fade to zero at the centre of thin walls.
        s, z = uv.T
        normal = (
            (model.curve(s + 0.0001) - model.curve(s - 0.0001))[:, ::-1]
            * [1, -1]
            / 0.0002
        )
        rib = model.rib(s, z)
        half = (model.t(s) + rib) / 2
        original = np.c_[
            model.curve(s) + normal * (half * factor + rib / 2)[:, None], z
        ]
        if not strength:
            return original
        d, idx = tree.query(uv, distance_upper_bound=1.65)
        use = d < 1.65
        near = rim[idx[use]]
        vector = near[:, 2:]
        along = np.maximum(0, ((uv[use] - near[:, :2]) * vector).sum(axis=1))
        depth = half[use] * (1 - abs(factor[use]))
        scale = np.minimum(1, half[use] / 1.58) * strength
        shift = np.interp((along + depth) / scale, distance, delta) * scale
        shift *= np.clip((1.65 - d[use]) / 0.35, 0, 1)
        tang = normal[use][:, ::-1] * [-1, 1]
        move = np.c_[
            tang * vector[:, :1] - normal[use] * np.sign(factor[use, None]),
            vector[:, 1],
        ]
        original[use] += move * shift[:, None]
        return original

    return coords


def mesh(model, holes, draft):
    steps = 4 if draft else 16
    coords = rim_mapping(model, holes, draft)

    def skin():
        gmsh.initialize([])
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("skin")
        g = gmsh.model.geo

        def loop(points, size):
            ids = [g.addPoint(x, y, 0, size) for x, y in points]
            return g.addCurveLoop(
                [g.addLine(a, b) for a, b in zip(ids, ids[1:] + ids[:1])]
            )

        end = model.breaks[-1]
        outline = loop([(0, 0), (end, 0), (end, model.width), (0, model.width)], 1.8)
        cuts = [
            loop(
                p.simplify(0.115 if draft else 0.009).exterior.coords[:-1],
                1.6 if draft else 0.48,
            )
            for p in holes
        ]
        g.addPlaneSurface([outline] + cuts)
        g.synchronize()

        bends = [
            (float(a) - 1, float(b) + 1)
            for a, b in zip(model.breaks[[1, 3, 5]], model.breaks[[2, 4, 6]])
        ]

        # A deep drop widens the crown towards the sides. Keep its facets small.
        logo = draft and has_logo(model.p)
        across = np.linspace(0, model.width, 201)
        crown = np.clip(0.65 * 15 / crown_radius(model, across), 0.3, 0.65)

        def size(dim, tag, s, z, y, lc):
            if bends[2][0] < s < bends[2][1]:
                return min(float(np.interp(z, across, crown)), lc)
            if any(a < s < b for a, b in bends):
                return min(0.65, lc)
            if logo and s < bends[0][0] and abs(z - model.width / 2) < 19:
                # Match the node spacing of the export around the logo.
                return min(0.9, lc)
            return min(1.8, lc)

        gmsh.model.mesh.setSizeCallback(size)
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
        gmsh.model.mesh.generate(2)
        if not draft:
            gmsh.model.mesh.setOrder(2)
        ids, xyz, _ = gmsh.model.mesh.getNodes()
        tri = gmsh.model.mesh.getElementsByType(2 if draft else 9)[1].reshape(
            -1, 3 if draft else 6
        )
        gmsh.finalize()
        lookup = np.zeros(int(ids.max()) + 1, int)
        lookup[ids] = np.arange(len(ids))
        tri = lookup[tri]
        if draft:
            return xyz.reshape(-1, 3)[:, :2], tri
        return xyz.reshape(-1, 3)[:, :2], tri[
            :, [[0, 3, 5], [1, 4, 3], [2, 5, 4], [3, 4, 5]]
        ].reshape(-1, 3)

    def surface(uv, faces, strength):
        N = len(uv)
        nodes = [coords(uv, np.full(N, j), strength) for j in [-1, 1]]
        triangles = [faces[:, ::-1], faces + N]
        edges = faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
        _, idx, count = np.unique(
            np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True
        )
        ids, inverse = np.unique(edges[idx[count == 1]].ravel(), return_inverse=True)
        i, j = inverse.reshape(-1, 2).T
        last = ids
        s = uv[ids, 0]
        for k in range(1, steps + 1):
            if k == steps:
                current = ids + N
            else:
                current = 2 * N + (k - 1) * len(ids) + np.arange(len(ids))
                v = coords(uv[ids], np.full(len(ids), 2 * k / steps - 1), strength)
                # Round the free ends of the lip and rear foot as in 08.
                for end, sign in [(0, -1), (model.breaks[-1], 1)]:
                    use = abs(s - end) < 1.0e-6
                    tangent = (
                        model.curve(s[use] + 0.001) - model.curve(s[use] - 0.001)
                    ) / 0.002
                    normal = tangent[:, ::-1] * [1, -1]
                    theta = np.pi * k / steps
                    v[use, :2] = model.curve(s[use]) + 1.2 * (
                        sign * np.sin(theta) * tangent - np.cos(theta) * normal
                    )
                nodes.append(v)
            triangles.extend(
                [
                    np.c_[last[i], last[j], current[j]],
                    np.c_[last[i], current[j], current[i]],
                ]
            )
            last = current
        return np.vstack(nodes).astype("f4"), np.vstack(triangles)

    try:
        return surface(*skin(), model.p["rounding"])
    finally:
        if gmsh.isInitialized():
            gmsh.finalize()
