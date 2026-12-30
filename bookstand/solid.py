"""Quadratic solid model on the developed sheet. Adapted from experiments 07–14."""

from functools import cache
from dataclasses import dataclass
import numpy as np
import gmsh
from .profile import sculpt
from .inlay import raise_lip
from .surface import rim_mapping


@dataclass
class Solid:
    nodes: np.ndarray
    elements: np.ndarray
    faces: np.ndarray
    force: np.ndarray
    front: np.ndarray
    rear: np.ndarray
    anchor: int
    mid: int


def triangulate(model, holes, h, contact):
    breaks, width = model.breaks, model.width
    gmsh.initialize([])
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("adaptive")
    g = gmsh.model.geo

    @cache
    def point(a, b):
        near = any(
            x - 0.01 <= a <= y + 0.01
            for x, y in zip(breaks[[1, 3, 5]], breaks[[2, 4, 6]])
        )
        return g.addPoint(a, b, 0, min(h, 1.6) if near else h)

    @cache
    def line(i, j):
        return g.addLine(i, j)

    def loop(xy):
        ids = [point(*p) for p in xy]
        return g.addCurveLoop(
            [
                line(i, j) if i < j else -line(j, i)
                for i, j in zip(ids, ids[1:] + ids[:1])
            ]
        )

    cuts = np.sort(np.r_[breaks, contact, breaks[3] - min(20, model.p["shelf"] - 10)])
    for a, b in zip(cuts, cuts[1:]):
        loops = [loop([(a, 0), (b, 0), (b, width), (a, width)])]
        for poly in holes:
            if a < poly.centroid.x < b:
                loops.append(loop(poly.simplify(h * 0.018).exterior.coords[:-1]))
        g.addPlaneSurface(loops)
    g.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.MeshSizeMax", h)
    gmsh.model.mesh.generate(2)
    gmsh.model.mesh.setOrder(2)
    ids, xyz, _ = gmsh.model.mesh.getNodes()
    tris = gmsh.model.mesh.getElementsByType(9)[1].reshape(-1, 6)
    corners = np.unique(tris[:, :3])
    order = np.r_[corners, np.setdiff1d(ids, corners)]
    lookup = np.zeros(int(ids.max()) + 1, int)
    lookup[ids] = np.arange(len(ids))
    uv = xyz.reshape(-1, 3)[lookup[order], :2]
    lookup[order] = np.arange(len(order))
    tri = lookup[tris]
    return uv, tri, len(corners)


def boundary(tri, N, K, layers):
    # Subdivide boundary quadratic triangles and eight-node side quads.
    top = tri[:, [[0, 3, 5], [1, 4, 3], [2, 5, 4], [3, 4, 5]]].reshape(-1, 3)
    skin = np.vstack([top + N, top[:, ::-1]])
    edges = tri[:, [[0, 1, 3], [1, 2, 4], [2, 0, 5]]].reshape(-1, 3)
    _, i, k = np.unique(edges[:, 2], return_index=True, return_counts=True)
    a, b, m = edges[i[k == 1]].T
    faces = [skin]
    for lo, hi, c in (
        [(0, N, 2 * N)] if layers == 1 else [(0, 2 * N, 3 * N), (2 * N, N, 3 * N + K)]
    ):
        q = np.c_[a + lo, m + lo, b + lo, b + c, b + hi, m + hi, a + hi, a + c]
        faces.append(
            q[
                :, [[0, 1, 7], [1, 2, 3], [3, 4, 5], [5, 6, 7], [1, 3, 5], [1, 5, 7]]
            ].reshape(-1, 3)
        )
    return np.vstack(faces)


def make_solid(model, holes, h, layers, kg):
    breaks = model.breaks
    contact = breaks[3] + model.bend * np.radians(model.p["lean"])
    try:
        uv, tri, K = triangulate(model, holes, h, contact)
    finally:
        if gmsh.isInitialized():
            gmsh.finalize()
    N = len(uv)
    c, m = tri[:, :3], tri[:, 3:]
    sections = [(-1, N), (1, N)]
    if layers == 1:
        sections.append((0, K))
        elements = np.c_[c, c + N, m, m + N, c + 2 * N]
    else:
        sections.extend([(0, N), (-0.5, K), (0.5, K)])
        elements = np.vstack(
            [
                np.c_[c, c + 2 * N, m, m + 2 * N, c + 3 * N],
                np.c_[c + 2 * N, c + N, m + 2 * N, m + N, c + 3 * N + K],
            ]
        )
    coords = rim_mapping(model, holes)
    xyz = sculpt(
        model,
        np.vstack(
            [coords(uv[:k], np.full(k, f), model.p["rounding"]) for f, k in sections]
        ),
    )
    raise_lip(model, xyz)
    # Distribute the book weight across the shelf and back in reference coordinates.
    v = uv[c]
    cent = v.mean(axis=1)
    area = np.linalg.det(v[:, 1:] - v[:, :1]) / 2
    if area.min() <= 0:
        raise ValueError("Inverted panel triangle")
    force = np.zeros((K, 2))
    for a, b, axis in [
        (breaks[3] - 20, breaks[3], model.u),
        (breaks[4] + 75, breaks[4] + 155, model.n),
    ]:
        use = (
            (cent[:, 0] >= a)
            & (cent[:, 0] <= b)
            & (abs(cent[:, 1] - model.width / 2) <= 65)
        )
        np.add.at(
            force,
            c[use],
            -9.81 * kg * axis * axis[1] * area[use, None, None] / (3 * area[use].sum()),
        )
    if not np.allclose(force.sum(axis=0), [0, -9.81 * kg]):
        raise ValueError("Load mismatch")
    front = np.flatnonzero(abs(uv[:K, 0] - contact) < 1e-6)
    rear = np.flatnonzero(abs(uv[:K, 0] - breaks[-1]) < 1e-6)
    if min(len(front), len(rear)) < 3:
        raise ValueError("Missing support nodes")
    anchor = front[np.argmin(abs(uv[front, 1] - model.width / 2))]
    return Solid(
        xyz, elements, boundary(tri, N, K, layers), force, front, rear, anchor, 2 * N
    )


def deck(path, solid, case, E, nu):
    mid = solid.mid + 1
    with path.open("w") as stream:

        def out(x):
            print(x, file=stream)

        out("*NODE,NSET=ALL")
        for i, (x, y, z) in enumerate(solid.nodes, 1):
            out(f"{i},{x:.10f},{y:.10f},{z:.10f}")
        out("*ELEMENT,TYPE=C3D15,ELSET=BODY")
        for i, w in enumerate(solid.elements + 1, 1):
            out(str(i) + "," + ",".join(map(str, w)))
        out(
            f"*MATERIAL,NAME=POLYMER\n*ELASTIC\n{E:.6f},{nu:.6f}\n*SOLID SECTION,ELSET=BODY,MATERIAL=POLYMER\n*BOUNDARY"
        )
        for i in solid.front:
            out(f"{i + mid},1,2")
        for i in solid.rear:
            out(f"{i + mid},{1 if case == 'grip' else 2},2")
        out(f"{solid.anchor + mid},3,3")
        out("*STEP\n*STATIC\n*CLOAD")
        for i, j in zip(*np.nonzero(solid.force)):
            out(f"{i + mid},{j + 1},{solid.force[i, j]:.12g}")
        out("*NODE FILE\nU,RF\n*EL FILE\nS\n*END STEP")
