"""Quadratic solid model on the developed sheet. Adapted from experiments 07–14."""

from functools import cache
from dataclasses import dataclass
import numpy as np
import gmsh
from shapely import box, get_parts, orient_polygons, set_precision, union_all
from .contact import contact_limits, contact_width, contacts, corner, pressure, rest
from .profile import sculpt
from .inlay import raise_lip
from .project import has_logo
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


def triangulate(model, holes, h, contact, book=None):
    breaks, width = model.breaks, model.width
    gmsh.initialize([])
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("adaptive")
    g = gmsh.model.geo

    points = {}

    def point(a, b):
        # Neighbouring parts share points that differ by rounding errors.
        key = round(a, 6), round(b, 6)
        if key in points:
            return points[key]
        near = any(
            x - 0.01 <= a <= y + 0.01
            for x, y in zip(breaks[[1, 3, 5]], breaks[[2, 4, 6]])
        )
        points[key] = g.addPoint(a, b, 0, min(h, 1.6) if near else h)
        return points[key]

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

    # The shelf area starts on a mesh line. The back area follows whole triangles.
    cuts = np.unique(np.r_[breaks, contact, contacts(model, book)[0][0]])
    holes = [poly.simplify(h * 0.018) for poly in holes]
    for a, b in zip(cuts, cuts[1:]):
        inside = [q for q in holes if q.bounds[2] > a and q.bounds[0] < b]
        sheet = box(a, 0, b, width)
        if all(sheet.contains(q) for q in inside):
            loops = [loop([(a, 0), (b, 0), (b, width), (a, width)])]
            loops += [loop(q.exterior.coords[:-1]) for q in inside]
            g.addPlaneSurface(loops)
            continue
        # An opening crosses this fold, so cut the sheet around it.
        solid = set_precision(sheet.difference(union_all(inside)), 1e-6)
        for part in get_parts(orient_polygons(solid)):
            rings = [part.exterior, *part.interiors]
            g.addPlaneSurface([loop(ring.coords[:-1]) for ring in rings])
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


def shape_gradients():
    """Gradients of the C3D15 shape functions at the nine integration points."""
    result = []
    for z in (-np.sqrt(0.6), 0, np.sqrt(0.6)):
        for r, s in [(1 / 6, 1 / 6), (2 / 3, 1 / 6), (1 / 6, 2 / 3)]:
            L = np.array([1 - r - s, r, s])
            dL = np.array([[-1, -1], [1, 0], [0, 1]])
            i, j = [0, 1, 2], [1, 2, 0]
            edge = 2 * (dL[i] * L[j, None] + dL[j] * L[i, None])
            quad = L * (2 * L - 1)
            dquad = dL * (4 * L - 1)[:, None]
            lens = 1 - z * z
            corners = [
                np.c_[(dquad * (1 + e * z) - dL * lens) / 2, quad * e / 2 + L * z]
                for e in (-1, 1)
            ]
            mids = [np.c_[edge * (1 + e * z), 2 * L[i] * L[j] * e] for e in (-1, 1)]
            result.append(np.vstack([*corners, *mids, np.c_[dL * lens, -2 * z * L]]))
    return np.array(result)


def untangle(xyz, plain, elements):
    """Fade the rim rounding where it folds a wedge that the solver would reject.

    Deep crowns leave openings with tight corners in the developed sheet. The
    plain positions are those of the same nodes without rounding.
    """
    gradients = shape_gradients()

    def inverted(w):
        jacobian = np.einsum("pnd,enk->epdk", gradients, xyz[w].astype(float))
        return (np.linalg.det(jacobian) <= 0).any(axis=1)

    bad = np.flatnonzero(inverted(elements))
    for _ in range(20):
        if not len(bad):
            return
        nodes = np.unique(elements[bad])
        xyz[nodes] = (xyz[nodes] + plain[nodes]) / 2
        # Moving a shared node can affect its neighbours.
        near = np.flatnonzero(np.isin(elements, nodes).any(axis=1))
        bad = near[inverted(elements[near])]
    raise ValueError(
        "The FEM mesh folds. Try a different mesh size or a smaller crown drop."
    )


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


def book_load(model, book, kg, uv, tri, area, nodes):
    """Nodal forces with the total and the moments of the weight at the book's centre."""
    force = np.zeros((len(nodes), 2))
    cent = uv[tri].mean(axis=1)
    origin = corner(model)
    for (a, b, axis), along, at in zip(
        contacts(model, book), [-model.n, model.u], rest(model, book)
    ):
        low, high = contact_limits(model, a, b, cent[:, 1], book)
        use = (
            (cent[:, 0] >= low)
            & (cent[:, 0] <= high)
            & (abs(cent[:, 1] - model.width / 2) <= contact_width(model, book) / 2)
        )
        share = np.bincount(tri[use].ravel(), np.repeat(area[use], 3), len(nodes))
        ids = np.flatnonzero(share)
        # Use the finished positions, so that the moments hold in the solver.
        points = np.c_[(nodes[ids, :2] - origin) @ along, nodes[ids, 2]]
        part = np.maximum(pressure(points, share[ids], [at, model.width / 2]), 0)
        force[ids] -= 9.81 * kg * axis * axis[1] * (part * share[ids])[:, None]
    return force


def generic_load(model, kg, uv, tri, area):
    """Even load on the strips of experiment 06, whatever the book."""
    force = np.zeros((tri.max() + 1, 2))
    cent = uv[tri].mean(axis=1)
    for a, b, axis in contacts(model):
        low, high = contact_limits(model, a, b, cent[:, 1])
        use = (
            (cent[:, 0] >= low)
            & (cent[:, 0] <= high)
            & (abs(cent[:, 1] - model.width / 2) <= contact_width(model) / 2)
        )
        share = area[use] / area[use].sum()
        if model.p["open_shelf"] and a < model.breaks[4]:
            # Openings must not shift the load, so keep it centred on the strip.
            middle = [(a + b) / 2, model.width / 2]
            share = np.maximum(pressure(cent[use], share, middle), 0) * share
        np.add.at(
            force, tri[use], -9.81 * kg * axis * axis[1] * share[:, None, None] / 3
        )
    return force


def make_solid(model, holes, h, layers, kg, book=None):
    """Solid mesh loaded by a book, or by the generic load of experiment 06."""
    breaks = model.breaks
    contact = breaks[3] + model.bend * np.radians(model.p["lean"])
    try:
        uv, tri, K = triangulate(model, holes, h, contact, book)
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

    def place(rounding):
        sheet = [coords(uv[:k], np.full(k, f), rounding) for f, k in sections]
        xyz = sculpt(model, np.vstack(sheet))
        if has_logo(model.p):
            raise_lip(model, xyz)
        return xyz

    xyz = place(model.p["rounding"])
    untangle(xyz, place(0), elements)
    # Distribute the book weight across the shelf and back.
    v = uv[c]
    area = np.linalg.det(v[:, 1:] - v[:, :1]) / 2
    if area.min() <= 0:
        raise ValueError("Inverted panel triangle")
    if book is None:
        force = generic_load(model, kg, uv, c, area)
    else:
        middle = slice(2 * N, 2 * N + K)
        force = book_load(model, book, kg, uv, c, area, xyz[middle].astype(float))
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
