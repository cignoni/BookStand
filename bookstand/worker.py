"""One isolated meshing job. The UI owns the job directory and publishes completed files."""

import sys
import json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from .engine import build, mass
from .profile import profile
from .package import package
from .pattern import design
from .project import load


def check(part, euler):
    v, f = part
    edges = f[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2).astype(np.int64)
    keys = np.sort(edges[:, 0] * len(v) + edges[:, 1])
    if (
        len(v) - len(f) // 2 != euler
        or np.any(np.diff(keys) == 0)
        or not np.array_equal(keys, np.sort(edges[:, 1] * len(v) + edges[:, 0]))
        or len(np.unique(v, axis=0)) != len(v)
        or not np.isfinite(v).all()
        or mass(v, f) <= 0
    ):
        raise ValueError(
            "Mesh failed closure or orientation checks. Adjust the parameters."
        )


def normals(triangles):
    a, b, c = triangles.astype(float).transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    lengths = np.linalg.norm(n, axis=1)
    if lengths.min() < 1.0e-10:
        raise ValueError("Degenerate face in mesh")
    return n / lengths[:, None]


def spans(model, part):
    v, f = part
    # Roofs on the shelf and crown run in other directions than those on the panels.
    turned = model.p["open_shelf"] or model.p["open_crown"]
    nz = np.concatenate(
        [normals(v[f[i : i + 100000]])[:, 2] for i in range(0, len(f), 100000)]
    )
    result = []
    for sign in [1, -1]:
        ids, index = np.unique(
            f[nz * sign < -np.sqrt(0.5)].ravel(), return_inverse=True
        )
        graph = coo_matrix(
            (
                np.ones(index.size),
                (index, np.roll(index.reshape(-1, 3), 1, axis=1).ravel()),
            ),
            shape=(len(ids), len(ids)),
        )
        count, label = connected_components(graph, directed=False)
        largest = 0.0
        for group in np.split(ids[label.argsort()], np.cumsum(np.bincount(label))[:-1]):
            xyz = v[group]
            if not len(xyz) or (
                xyz[:, 2].max() < 0.01
                if sign == 1
                else xyz[:, 2].min() > model.width - 0.01
            ):
                continue
            axis = (
                model.u
                if (xyz[:, :2].mean(axis=0) - model.crown_center) @ model.n < 0
                else model.unit(model.rear - 90)
            )
            if turned:
                flat = xyz[:, :2] - xyz[:, :2].mean(axis=0)
                axis = np.linalg.svd(flat, full_matrices=False)[2][0]
            largest = max(largest, np.ptp(xyz[:, :2] @ axis))
        result.append(float(largest))
    return result


def stl(path, part):
    v, f = part
    with path.open("wb") as stream:
        stream.write(bytes(80) + len(f).to_bytes(4, "little"))
        for i in range(0, len(f), 100000):
            tri = v[f[i : i + 100000]]
            raw = np.zeros(len(tri), dtype=[("n", "<3f4"), ("p", "<9f4"), ("a", "<u2")])
            raw["n"] = normals(tri)
            raw["p"] = tri.reshape(-1, 9)
            raw.tofile(stream)


def run(folder, mode):
    p = load(folder / "design.json")
    print("Relaxing Voronoi sites")
    holes = design(profile(p))
    body, accent, outer = build(p, mode == "preview", holes=holes)
    info = dict(
        openings=len(holes),
        grams=mass(*outer),
        size=np.ptp(outer[0], axis=0).tolist(),
        faces=len(outer[1]),
    )
    if mode == "preview":
        inlay = dict(a=accent[0], t=accent[1]) if accent else {}
        np.savez(folder / "mesh.npz", v=body[0], f=body[1], **inlay)
    else:
        print("Checking surfaces and both print directions")
        euler = 2 - 2 * len(holes)
        check(outer, euler)
        if mode == "3mf":
            check(body, euler)
            if accent:
                check(accent, 4)
        info["spans"] = spans(profile(p), outer)
        print("Writing print geometry")
        if mode == "3mf":
            package(folder / "model.3mf", body, accent)
        elif mode == "stl":
            stl(folder / "model.stl", outer)
        else:
            raise ValueError(mode)
    (folder / "info.json").write_text(json.dumps(info))


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2])
