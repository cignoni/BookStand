"""The displayed book and the modelled load areas, in the coordinates of the print mesh."""

import numpy as np
import pyvista as pv
from .contact import (
    HERE,
    Book,
    book_scale,
    contact_limits,
    contact_width,
    contacts,
    corner,
    pressure,
    rest,
)
from .profile import sculpt

# Experiment 06 assumed a 240 × 30 mm section. The page width is only illustrative.
HEIGHT, PAGE, THICKNESS = 240, 170, 30


def illustration(model):
    """Book drawn with the generic load, shorter on a stand it would tip over."""
    return Book(PAGE, HEIGHT * book_scale(model), THICKNESS)


def section(model, book=None):
    """Outline of the closed book, outwards from the back and upwards from the shelf."""
    # Round the section so that its lower edges clear the shelf bends. The other
    # edges of a real book stay sharp.
    shown = book or illustration(model)
    wide, tall = shown.thickness, shown.height
    r = min(model.bend, 0.49 * wide)
    front = r if book is None or wide > model.p["shelf"] - 2 * model.bend else 0.5
    top = r if book is None else 0.5
    turn = np.radians(np.linspace(0, 90, 9))
    arcs = [
        [x, y] + e * np.c_[np.cos(turn + q), np.sin(turn + q)]
        for x, y, e, q in [
            (wide - top, tall - top, top, 0),
            (top, tall - top, top, np.pi / 2),
            (r, r, r, np.pi),
            (wide - front, front, front, 3 * np.pi / 2),
        ]
    ]
    return np.vstack(arcs)


def solid(model, book=None):
    """Closed book touching the highest points of the shelf and back planes."""
    wide = (book or illustration(model)).width
    xy = corner(model) + section(model, book) @ np.array([-model.n, model.u])
    outline = np.c_[xy[::-1], np.full(len(xy), (model.width - wide) / 2)]
    face = pv.PolyData(outline, faces=[len(xy), *range(len(xy))])
    return face.extrude((0, 0, wide), capping=True)


def covers(model, book):
    """Front cover facing the reader and the spine if there is a picture of it."""
    left = (model.width - book.width) / 2
    tall, thick = book.height, book.thickness
    # Just outside the book, so that the surfaces do not flicker.
    gap = 0.1
    front = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
    place = np.c_[np.full(4, thick + gap), front[:, 1] * tall]
    sheets = [(place, left + front[:, 0] * book.width, front, book.cover)]
    if book.spine:
        side = section(model, book)
        sheets.append(
            (side, np.full(len(side), left - gap), side / [thick, tall], book.spine)
        )
    result = []
    for outline, z, uv, path in sheets:
        xy = corner(model) + outline @ np.array([-model.n, model.u])
        page = pv.PolyData(np.c_[xy, z], faces=[len(z), *range(len(z))])
        page.active_texture_coordinates = uv
        picture = pv.read_texture(HERE / path) if path else None
        if picture:
            picture.mipmap = True
        result.append((page, picture))
    return result


def areas(model, body, book=None):
    """Cut the loaded shelf and back areas out of the displayed surface."""
    centres = rest(model, book) if book else [None, None]
    z = np.linspace(0, model.width, 201)
    centers = body.cell_centers().points[:, :2]
    facing = body.compute_normals(
        point_normals=False, auto_orient_normals=False, consistent_normals=False
    )["Normals"][:, :2]
    result = []
    for (start, end, normal), at in zip(contacts(model, book), centres):
        tangent = normal[::-1] * [1, -1]
        # The crown drop slides the back along its plane, so limits vary with z.
        low, high = [
            sculpt(model, np.c_[model.curve(s), z])[:, :2] @ tangent
            for s in contact_limits(model, start, end, z, book)
        ]
        above = centers @ normal - model.curve(np.array([start]))[0] @ normal
        patch = body.extract_cells(
            (facing @ normal > 0.8) & (above > 0) & (above < model.bend)
        ).extract_surface(algorithm="dataset_surface")
        for limit in [
            lambda p: p[:, :2] @ tangent - np.interp(p[:, 2], z, low),
            lambda p: np.interp(p[:, 2], z, high) - p[:, :2] @ tangent,
            lambda p: contact_width(model, book) / 2 - abs(p[:, 2] - model.width / 2),
        ]:
            patch["inside"] = limit(patch.points)
            patch = patch.clip_scalar(scalars="inside", value=0, invert=False)
        if book:
            # Leave out the part where a tall or thick book does not press.
            patch = patch.triangulate()
            corners = patch.regular_faces
            size = np.repeat(patch.compute_cell_sizes()["Area"], 3)
            share = np.bincount(corners.ravel(), size, patch.n_points)
            along = -model.n if normal @ model.u > 0.5 else model.u
            points = np.c_[
                (patch.points[:, :2] - corner(model)) @ along, patch.points[:, 2]
            ]
            patch["inside"] = pressure(points, share, [at, model.width / 2])
            patch = patch.clip_scalar(scalars="inside", value=0, invert=False)
        patch.clear_data()
        result.append(patch)
    return result


def caption(model, book=None, kg=1):
    if book:
        lean = np.radians(model.p["lean"])
        shelf, back = 9.81 * kg * np.cos(lean), 9.81 * kg * np.sin(lean)
        return (
            f"Book presses on shelf {shelf:.1f} N, back {back:.1f} N     ·     "
            f"{book.name} {book.width:g} × {book.height:g} × {book.thickness:g} mm, {kg:g} kg"
        )
    width = contact_width(model)
    shelf, back = [f"{b - a:.0f} × {width:.0f}" for a, b, _ in contacts(model)]
    return (
        f"Orange    /    FEM load on shelf {shelf} mm, back {back} mm     ·     "
        f"Illustrative book {illustration(model).height:.0f} × {PAGE} × {THICKNESS} mm"
    )
