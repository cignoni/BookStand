"""Static CalculiX jobs and boundary fields. Use mm, N and MPa throughout."""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from plyfile import PlyData, PlyElement
from . import project
from .contact import MASS, Book
from .profile import profile
from .pattern import design
from .solid import make_solid, deck


def executable():
    local = project.ROOT / ".venv/ccx/bin/ccx"
    binary = os.environ.get("CCX") or (str(local) if local.is_file() else "ccx")
    path = shutil.which(binary)
    if not path:
        raise FileNotFoundError(
            "Set CCX to a CalculiX executable and restart BookStand Studio"
        )
    return str(Path(path).resolve())


def solve(binary, folder, case, count):
    # Keep the input and log for reproduction, discard the bulky solver scratch files.
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        work = Path(tmp)
        shutil.copyfile(folder / (case + ".inp"), work / (case + ".inp"))
        log = folder / (case + ".log")
        with log.open("w") as stream:
            subprocess.run(
                [binary, case],
                cwd=work,
                stdout=stream,
                stderr=subprocess.STDOUT,
                env=dict(os.environ, OMP_NUM_THREADS="3", OPENBLAS_NUM_THREADS="1"),
                timeout=1800,
                check=True,
            )
        text = log.read_text(errors="replace")
        if "Job finished" not in text or "*ERROR" in text:
            raise RuntimeError(f"Check solver output in {log}")
        return read_fields(work / (case + ".frd"), count)


def read_fields(path, count):
    fields = {}
    active = False
    with path.open() as stream:
        for line in stream:
            if line.startswith(" -4"):
                name = line.split()[1]
                active = name in ["DISP", "STRESS", "FORC"]
                if active:
                    fields[name] = np.full(
                        (count, 6 if name == "STRESS" else 3), np.nan
                    )
            elif line.startswith(" -3"):
                active = False
            elif active and line.startswith(" -1"):
                fields[name][int(line[3:13]) - 1] = [
                    float(line[k : k + 12]) for k in range(13, len(line.rstrip()), 12)
                ]
    if set(fields) != {"DISP", "STRESS", "FORC"} or not all(
        np.isfinite(x).all() for x in fields.values()
    ):
        raise ValueError("Incomplete CalculiX fields")
    return fields


def von_mises(stress):
    x, y, z, xy, yz, zx = stress.T
    return np.sqrt(
        0.5 * ((x - y) ** 2 + (y - z) ** 2 + (z - x) ** 2) + 3 * (xy**2 + yz**2 + zx**2)
    )


def export(path, solid, fields):
    ids, index = np.unique(solid.faces.ravel(), return_inverse=True)
    faces = index.reshape(-1, 3)
    xyz = solid.nodes[ids].astype(float)
    stress = von_mises(fields["STRESS"][ids])
    vector = fields["DISP"][ids]
    motion = np.linalg.norm(vector, axis=1)
    K = len(solid.force)
    residual = (
        fields["FORC"][solid.mid : solid.mid + K] - np.c_[solid.force, np.zeros(K)]
    )
    reactions = np.array(
        [residual[support].sum(axis=0) for support in [solid.front, solid.rear]]
    )
    load = np.r_[solid.force.sum(axis=0), 0]
    if not np.allclose(
        reactions.sum(axis=0), -load, atol=0.0002 * np.linalg.norm(load)
    ):
        raise ValueError(f"Unbalanced support reactions {reactions.sum(axis=0)}")
    a, b, c = xyz[faces].transpose(1, 0, 2)
    weights = np.bincount(
        faces.ravel(), np.repeat(np.linalg.norm(np.cross(b - a, c - a), axis=1), 3)
    )
    order = stress.argsort()
    p99 = stress[order[np.searchsorted(weights[order].cumsum(), weights.sum() * 0.99)]]
    props = "x y z quality von_mises_MPa displacement_mm ux uy uz".split()
    vertices = np.empty(len(ids), dtype=[(k, "f4") for k in props])
    for key, data in zip(props, [*xyz.T, stress, stress, motion, *vector.T]):
        vertices[key] = data
    triangles = np.empty(len(faces), dtype=[("vertex_indices", "i4", (3,))])
    triangles["vertex_indices"] = faces
    PlyData(
        [
            PlyElement.describe(vertices, "vertex"),
            PlyElement.describe(triangles, "face"),
        ],
        byte_order="<",
        comments=["Undeformed mm. quality = von_mises_MPa. ux uy uz in mm."],
    ).write(path)
    return dict(
        peak_MPa=stress.max(),
        p99_MPa=p99,
        peak_mm=motion.max(),
        location=xyz[stress.argmax()].tolist(),
        reactions_N=reactions.tolist(),
        load_N=load.tolist(),
    )


def run(folder):
    binary = executable()
    p = project.load(folder / "design.json")
    settings = json.loads((folder / "settings.json").read_text())
    kg, h, layers, E, nu, case = [
        settings[k] for k in ("kg", "h", "layers", "E", "nu", "case")
    ]
    if not (
        MASS[0] <= kg <= MASS[1]
        and 1.8 <= h <= 5
        and layers in [1, 2]
        and 100 <= E <= 30000
        and 0 <= nu <= 0.45
        and case in ["grip", "slide", "both"]
    ):
        raise ValueError("Invalid FEM settings")
    print("Gmsh · Building quadratic solid")
    model = profile(p)
    # Runs without a book, and those of earlier versions, use the generic load.
    book = Book(**settings["book"]) if settings.get("book") else None
    solid = make_solid(model, design(model), h, layers, kg, book)
    report = dict(
        nodes=len(solid.nodes), wedges=len(solid.elements), settings=settings, cases={}
    )
    for name in ["grip", "slide"] if case == "both" else [case]:
        print(f"CalculiX · {name} · {len(solid.elements):,} wedges")
        deck(folder / (name + ".inp"), solid, name, E, nu)
        fields = solve(binary, folder, name, len(solid.nodes))
        print(f"Checking {name} reactions and writing fields")
        report["cases"][name] = export(folder / (name + ".ply"), solid, fields)
    (folder / "report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    # Raising unwinds subprocess.run, which kills and reaps its child.
    def cancel(*_):
        raise SystemExit(130)

    signal.signal(signal.SIGTERM, cancel)
    run(Path(sys.argv[1]).resolve())
