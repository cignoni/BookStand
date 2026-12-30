"""Illustrative book and the modelled load areas, in the coordinates of the print mesh."""

import numpy as np
import pyvista as pv
from .profile import CONTACT_WIDTH, contacts, sculpt

# Experiment 06 assumed a 240 × 30 mm section. The page width is only illustrative.
HEIGHT, PAGE, THICKNESS = 240, 170, 30


def solid(model):
    """Closed book touching the highest points of the shelf and back planes."""
    k = model.breaks

    def plane(start, end, normal):
        half = model.t(np.linspace(start, end, 400)).max() / 2
        return model.curve(np.array([start]))[0] @ normal + half

    up, out = model.u, -model.n
    corner = plane(k[2], k[3], up) * up + plane(k[4], k[5], out) * out
    # Round the section so that its lower edges clear the shelf bends.
    r = model.bend
    turn = np.radians(np.linspace(0, 90, 9))
    arcs = [
        [x, y] + r * np.c_[np.cos(turn + q), np.sin(turn + q)]
        for x, y, q in [
            (THICKNESS - r, HEIGHT - r, 0),
            (r, HEIGHT - r, np.pi / 2),
            (r, r, np.pi),
            (THICKNESS - r, r, 3 * np.pi / 2),
        ]
    ]
    xy = corner + np.vstack(arcs) @ np.array([out, up])
    section = np.c_[xy[::-1], np.full(len(xy), (model.width - PAGE) / 2)]
    face = pv.PolyData(section, faces=[len(xy), *range(len(xy))])
    return face.extrude((0, 0, PAGE), capping=True)


def areas(model, body):
    """Cut the loaded shelf and back areas out of the displayed surface."""
    z = np.linspace(0, model.width, 201)
    centers = body.cell_centers().points[:, :2]
    facing = body.compute_normals(
        point_normals=False, auto_orient_normals=False, consistent_normals=False
    )["Normals"][:, :2]
    result = []
    for start, end, normal in contacts(model):
        tangent = normal[::-1] * [1, -1]
        # The crown drop slides the back along its plane, so limits vary with z.
        low, high = [
            sculpt(model, np.c_[model.curve(np.full(len(z), s)), z])[:, :2] @ tangent
            for s in (start, end)
        ]
        above = centers @ normal - model.curve(np.array([start]))[0] @ normal
        patch = body.extract_cells(
            (facing @ normal > 0.8) & (above > 0) & (above < model.bend)
        ).extract_surface(algorithm="dataset_surface")
        for limit in [
            lambda p: p[:, :2] @ tangent - np.interp(p[:, 2], z, low),
            lambda p: np.interp(p[:, 2], z, high) - p[:, :2] @ tangent,
            lambda p: CONTACT_WIDTH / 2 - abs(p[:, 2] - model.width / 2),
        ]:
            patch["inside"] = limit(patch.points)
            patch = patch.clip_scalar(scalars="inside", value=0, invert=False)
        patch.clear_data()
        result.append(patch)
    return result


def caption(model):
    width = min(CONTACT_WIDTH, model.width)
    shelf, back = [f"{b - a:.0f} × {width:.0f}" for a, b, _ in contacts(model)]
    return (
        f"Orange    /    FEM load on shelf {shelf} mm, back {back} mm     ·     "
        f"Illustrative book {HEIGHT} × {PAGE} × {THICKNESS} mm"
    )
