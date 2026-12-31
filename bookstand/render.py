"""Photorealistic still of the design in the current view, made with Mitsuba 3.

It runs as one isolated job on the full resolution mesh. Lengths in mm.
"""

import json
import sys
from pathlib import Path
import numpy as np
import pyvista as pv
from . import book
from .contact import Book
from .engine import build
from .profile import profile
from .project import load

# The first one that runs is used: Mac GPU, processor with LLVM, plain processor.
VARIANTS = "metal_ad_rgb", "llvm_ad_rgb", "scalar_rgb"
WIDTH, SAMPLES, PASS = 1920, 320, 8
DISTANCE = 900  # Of the camera, so that close views stay outside the model.
LAYER = 0.2  # Printed layer height.
BODY, LOGO, PLAIN, PAPER = "#2272a0", "#ffd27a", "#8a6f5a", [0.74, 0.70, 0.62]


def start_mitsuba():
    try:
        import mitsuba as mi
    except ImportError:
        raise SystemExit(
            "Rendering needs Mitsuba. Install it from the project folder with\n\n"
            ".venv/bin/python -m pip install -r requirements.txt"
        )
    for name in VARIANTS:
        if name not in mi.variants():
            continue
        try:
            mi.set_variant(name)
            # A variant can load even though its GPU or LLVM library is missing.
            np.array(mi.TensorXf(np.ones(4, "f4")) + 1)
            return mi
        except Exception as error:
            print(f"{name} is not available: {error}", file=sys.stderr)
    raise SystemExit("No Mitsuba variant runs on this computer")


def linear(color):
    c = np.array(pv.Color(color).float_rgb)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def encode(c):
    """Exposure, soft highlights and sRGB curve, as 8 bit values."""
    c = c * 1.32
    c = np.where(c > 0.75, 1 - 0.25 * np.exp(-(np.maximum(c, 0.75) - 0.75) / 0.25), c)
    c = np.where(
        c < 0.0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055
    )
    return (c.clip(0, 1) * 255 + 0.5).astype("u1")


def shape(mi, name, mesh, bsdf, uv=None, smooth=True):
    normals = None
    if smooth:
        # Keep edges sharp, such as those of the logo and of the pages.
        mesh = mesh.compute_normals(
            cell_normals=False,
            split_vertices=True,
            feature_angle=35,
            consistent_normals=False,
            auto_orient_normals=False,
        )
        normals = mesh.point_data["Normals"]
    if callable(uv):
        uv = uv(mesh.points)

    def tensor(x, k, kind=mi.TensorXf, dtype="f4"):
        x = np.zeros((0, k)) if x is None else x
        return kind(np.ascontiguousarray(x, dtype))

    result = mi.Mesh(
        name,
        tensor(mesh.regular_faces, 3, mi.TensorXu, "u4"),
        tensor(mesh.points, 3),
        tensor(normals, 3),
        tensor(uv, 2),
    )
    result.set_bsdf(mi.load_dict(bsdf))
    return result


def bitmap(mi, pixels, raw=True):
    return dict(type="bitmap", bitmap=mi.Bitmap(np.array(pixels)), raw=raw)


def glossy(color, roughness):
    if not isinstance(color, dict):
        color = dict(type="rgb", value=list(color))
    bsdf = dict(type="principled", base_color=color, roughness=roughness, specular=0.5)
    return dict(type="twosided", bsdf=bsdf)


def stand(mi, parts):
    ridge = np.abs(np.sin(np.linspace(0, np.pi, 32, endpoint=False))) ** 0.6
    ridge = np.tile(ridge.astype("f4")[None, :, None], (4, 1, 1))
    result = {}
    for i, (part, color) in enumerate(zip(parts, [BODY, LOGO])):
        if part is None:
            continue
        mesh = pv.PolyData.from_regular_faces(*part)
        plain = glossy(linear(color), 0.33)
        layered = dict(
            type="bumpmap", height=bitmap(mi, ridge), scale=0.035, bsdf=plain["bsdf"]
        )
        # Layer lines cannot show on faces that lie in a layer.
        side = abs(mesh.compute_normals(point_normals=False)["Normals"][:, 2]) > 0.6
        for name, faces, bsdf in [("ribs", ~side, layered), ("sides", side, plain)]:
            if faces.any():
                result[f"{name}{i}"] = shape(
                    mi,
                    name,
                    pv.PolyData.from_regular_faces(part[0], part[1][faces]),
                    bsdf,
                    lambda x: np.c_[x[:, 2], x[:, 0] + x[:, 1]] / LAYER,
                )
    return result


def volume(mi, model, item):
    """The book: pages, spine and back in the colour at the edge of the cover."""
    solid = book.solid(model, item).triangulate()
    solid = solid.compute_normals(point_normals=False, auto_orient_normals=True)
    normal = solid["Normals"]
    bound = (normal[:, 2] < -0.5) | (normal[:, :2] @ model.n > 0.9)
    deep = solid.points[:, :2] @ model.n
    # One stripe for each sheet of about 0.1 mm, averaged by the renderer.
    sheets = np.random.default_rng(1).normal(1, 0.12, max(int(item.thickness / 0.1), 8))
    stripes = (sheets[None, :, None] * PAPER).clip(0.3, 0.95).repeat(4, axis=0)
    pages = dict(type="diffuse", reflectance=bitmap(mi, stripes.astype("f4")))
    sheets = book.covers(model, item)
    edge = linear(PLAIN)
    if sheets[0][1]:
        edge = linear(
            np.median(sheets[0][1].to_array()[:, :20], axis=(0, 1)).astype(int)
        )

    def across(x):
        return np.c_[(x[:, :2] @ model.n - deep.min()) / np.ptp(deep), x[:, 1] / 50]

    faces = solid.regular_faces
    result = {}
    for name, use, bsdf, uv in [
        ("pages", ~bound, dict(type="twosided", bsdf=pages), across),
        ("bound", bound, glossy(edge, 0.4), None),
    ]:
        part = pv.PolyData.from_regular_faces(solid.points, faces[use])
        result[name] = shape(mi, name, part, bsdf, uv)
    for i, (page, picture) in enumerate(sheets):
        color = bitmap(mi, picture.to_array()[..., :3], False) if picture else edge
        # Mitsuba counts texture rows from the top.
        uv = np.asarray(page.active_texture_coordinates) * [1, -1] + [0, 1]
        result[f"cover{i}"] = shape(
            mi, "cover", page.triangulate(), glossy(color, 0.38), uv, smooth=False
        )
    return result


def vertical(view):
    """The stand rests on its feet, or on its side when it is shown as printed."""
    return 2 if abs(view["up"][2]) > abs(view["up"][1]) else 1


def studio(mi, view, bounds, shown):
    """Camera, paper sweep and soft lights, placed around the stand for this view."""
    look = mi.ScalarTransform4f().look_at
    at, up = np.array(view["target"], float), np.array(view["up"], float)
    ahead = at - view["position"]
    ahead /= np.linalg.norm(ahead)
    axis = vertical(view)
    rise = np.eye(3)[axis]
    flat = ahead if abs(ahead[axis]) < 0.95 else up
    flat = flat - flat[axis] * rise
    flat /= np.linalg.norm(flat)
    frame = np.array([np.cross(flat, rise), rise, flat])
    centre = np.array(bounds).reshape(3, 2).mean(axis=1)
    centre[axis] = 0
    # Everything grows with the visible height, so that wide views stay inside.
    grow = max(1, view["height"] / 500)

    def place(points):
        return centre + grow * np.array(points, float) @ frame

    def light(origin, target, size, radiance):
        turn = look(origin=place(origin), target=place(target), up=flat)
        return dict(
            type="rectangle",
            to_world=turn @ mi.ScalarTransform4f().scale([*(np.array(size) * grow), 1]),
            emitter=dict(type="area", radiance=dict(type="rgb", value=radiance)),
        )

    distance = max(DISTANCE, 3 * view["height"])
    eye = at - distance * ahead
    # The nearest point keeps its size in the editor, which has no perspective, so
    # that nothing in view there is cut off here.
    reach = min(distance, ((shown - eye) @ ahead).min())
    width = view.get("width", WIDTH)
    result = dict(
        sensor=dict(
            type="perspective",
            fov=float(np.degrees(2 * np.arctan(view["height"] / 2 / reach))),
            fov_axis="y",
            to_world=look(origin=eye, target=at, up=up),
            film=dict(
                type="hdrfilm",
                width=width,
                height=round(width / view["aspect"]),
                pixel_format="rgb",
                rfilter=dict(type="gaussian"),
            ),
        ),
        integrator=dict(type="path", max_depth=10),
        key=light([-670, 620, -140], [0, 70, 0], [130, 130], [33, 31, 28.5]),
        rim=light([560, 520, -20], [0, 90, 0], [90, 220], [14, 15, 16.5]),
        sky=dict(type="constant", radiance=dict(type="rgb", value=[0.22, 0.235, 0.26])),
    )
    if eye[axis] > 5:
        # Paper that curves up behind the stand. From below it would hide the stand.
        turn = np.linspace(0, np.pi / 2, 40)
        run = np.r_[-9000, 380 + 350 * np.sin(turn), 730]
        climb = np.r_[0, 350 - 350 * np.cos(turn), 9000]
        points = np.stack(
            [np.c_[np.full(len(run), x), climb, run] for x in (-9000, 9000)], axis=1
        ).reshape(-1, 3)
        i = 2 * np.arange(len(run) - 1)[:, None]
        faces = np.vstack([i + [0, 1, 3], i + [0, 3, 2]])
        paper = dict(
            type="diffuse", reflectance=dict(type="rgb", value=[0.66, 0.64, 0.61])
        )
        result["paper"] = shape(
            mi,
            "paper",
            pv.PolyData.from_regular_faces(place(points), faces),
            dict(type="twosided", bsdf=paper),
        )
    return result


def run(folder):
    mi = start_mitsuba()
    p = load(folder / "design.json")
    view = json.loads((folder / "view.json").read_text())
    model = profile(p)
    body, accent, outer = build(p, draft=False)
    print("Preparing scene")
    scene = dict(type="scene") | stand(mi, [body, accent])
    shown = outer[0]
    if view["book"] and vertical(view) == 1:
        item = Book(**view["book"])
        scene |= volume(mi, model, item)
        shown = np.vstack([shown, book.solid(model, item).points])
    bounds = np.c_[outer[0].min(axis=0), outer[0].max(axis=0)].ravel()
    scene = mi.load_dict(scene | studio(mi, view, bounds, shown))
    total = 0
    passes = view.get("samples", SAMPLES) // PASS
    for i in range(passes):
        print(f"Rendering {100 * i // passes}%")
        total = total + np.array(mi.render(scene, spp=PASS, seed=i))
    mi.Bitmap(encode(total / passes)).write(str(folder / "render.png"))
    print(f"Rendered with {mi.variant()}")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
