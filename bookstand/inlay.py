import xml.etree.ElementTree as ET
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from shapely import Polygon, constrained_delaunay_triangles, orient_polygons
from shapely.affinity import affine_transform
from scipy.interpolate import LinearNDInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import numpy as np
from shapely import Point, MultiPolygon, box
from .project import ROOT


def original(center):
    pen = RecordingPen()
    parse_path(
        ET.parse(ROOT / "Experiments" / "logo officina falesiana.svg")
        .find(".//{*}path")
        .get("d"),
        pen,
    )
    shape = Polygon()
    for cmd, v in pen.value:
        if cmd == "moveTo":
            points = [v[0]]
        elif cmd == "lineTo":
            points.append(v[0])
        elif cmd == "curveTo":
            t = np.linspace(0, 1, 25)[1:, None]
            points.extend(
                np.hstack(
                    [(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3]
                )
                @ np.array([points[-1], *v])
            )
        elif cmd == "closePath":
            shape = shape.symmetric_difference(Polygon(points).buffer(0))
        else:
            raise ValueError(cmd)
    a, b, c, d = shape.bounds
    s = 13.5 / (d - b)
    return orient_polygons(
        affine_transform(
            shape, [s, 0, 0, -s, center - s * (a + c) / 2, -1.3 + s * (b + d) / 2]
        )
        .buffer(0)
        .simplify(0.012)
    )


def mark(center, WIDTH):
    svg = original(center)
    letter = max(svg.geoms, key=lambda p: p.bounds[3])
    outer = next(p for p in svg.geoms if p.interiors)
    a, b, c, d = outer.bounds
    x, y = (a + c) / 2, (b + d) / 2
    radius = (c - a + d - b) / 4

    def disk(i):
        return Point(x, y).buffer(radius - i * WIDTH, quad_segs=32)

    ring = disk(0) - disk(1)
    reverse_c = (disk(2) - disk(3)) - box(a - 1, y - WIDTH / 2, x, y + WIDTH / 2)
    assert abs(ring.distance(reverse_c) - WIDTH) < 0.001
    shape = orient_polygons(MultiPolygon([letter, ring, reverse_c]))
    assert shape.is_valid
    return shape


RISE = 8.5  # Extra lip height behind the logo.


def raise_lip(m, v):
    """Raise the middle of the lip to make room for the logo."""
    center = m.width / 2
    h = (v[:, :2] - m.A) @ m.u
    depth = (v[:, :2] - m.A) @ m.n
    x = v[:, 2].astype(float)
    rise = (
        RISE
        * np.exp(-(((x - center) / 17) ** 2))
        * np.clip(1 + h / 10, 0, 1)
        * (depth < 3)
    )
    v[:, :2] += rise[:, None] * m.u
    return h + rise, depth, x


def pieces(f):
    """Label triangles that are connected through shared edges."""
    edges = np.sort(f[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    _, edge = np.unique(edges, axis=0, return_inverse=True)
    order = np.argsort(edge, kind="stable")
    same = edge[order][1:] == edge[order][:-1]
    a, b = order[1:][same] // 3, order[:-1][same] // 3
    graph = coo_matrix((np.ones(len(a)), (a, b)), shape=(len(f), len(f)))
    return connected_components(graph, directed=False)[1]


def engrave(m, v, f):
    DEPTH = m.p["depth"]
    center = m.width / 2
    h, depth, x = raise_lip(m, v)
    sel = (
        (depth < -0.80) & (h >= -10.0001) & (h < RISE + 0.001) & (abs(x - center) < 17)
    )
    cut = sel[f].all(axis=1)
    while True:
        edges = f[cut][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
        boundary = set(map(tuple, edges)) - set(map(tuple, edges[:, ::-1]))
        nxt = dict(boundary)
        if len(nxt) == len(boundary):
            break
        # The coarse mesh can leave pieces that touch at one vertex. Keep the
        # largest one, or trim a piece that touches itself.
        ids = np.flatnonzero(cut)
        label = pieces(f[ids])
        size = np.bincount(label)
        if len(size) > 1:
            cut[ids[label != size.argmax()]] = False
        else:
            starts, count = np.unique([a for a, _ in boundary], return_counts=True)
            cut &= ~np.isin(f, starts[count > 1]).any(axis=1)
    loop = [next(iter(nxt))]
    while loop[-1] in nxt:
        loop.append(nxt.pop(loop[-1]))
    assert not nxt and loop[0] == loop[-1]
    uv = np.c_[x, h]
    face = Polygon(uv[loop])
    logo = mark(center, m.p["stroke"])

    assert face.is_valid and face.contains(logo) and face.exterior.is_ccw
    interp = LinearNDInterpolator(uv[sel], depth[sel])
    ids = {(tuple(uv[i]), 0): i for i in loop}
    verts = []
    tris = []

    def index(p, k):
        key = (tuple(p), k)
        if key not in ids:
            ids[key] = len(v) + len(verts)
            verts.append([*p, k])
        return ids[key]

    for part, k in [(face.difference(logo), 0), (logo, 1)]:
        if k == 1:
            seam = len(tris)
        for tri in orient_polygons(constrained_delaunay_triangles(part)).geoms:
            tris.append([index(p, k) for p in tri.exterior.coords[:-1]])
    top = [
        [index(p, 0) for p in tri.exterior.coords[:-1]]
        for tri in orient_polygons(constrained_delaunay_triangles(logo)).geoms
    ]
    for poly in logo.geoms:
        for ring in [poly.exterior, *poly.interiors]:
            for p, q in zip(ring.coords, ring.coords[1:]):
                a, b, c, d = index(p, 0), index(q, 0), index(q, 1), index(p, 1)
                tris.extend([[a, b, c], [a, c, d]])
    z, y, k = np.array(verts).T
    dist = interp(z, y) + DEPTH * k
    assert np.isfinite(dist).all()
    xyz = np.c_[m.A + y[:, None] * m.u + dist[:, None] * m.n, z]
    faces = np.vstack([f[~cut], tris])
    allv = np.vstack([v, xyz]).astype("f4")

    def compact(t):
        used, idx = np.unique(t.ravel(), return_inverse=True)
        return allv[used], idx.reshape(-1, 3)

    insert = np.vstack([top, np.array(tris[seam:])[:, ::-1]])
    outside = np.vstack([f[~cut], tris[:seam], top])
    return compact(faces), compact(insert), compact(outside)
