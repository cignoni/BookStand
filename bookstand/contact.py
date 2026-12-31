"""Where a book rests on the stand and how its weight is shared. Lengths in mm."""

from dataclasses import dataclass
import json
from pathlib import Path
import numpy as np
from .profile import sag
from .project import CONTROLS

HERE = Path(__file__).parent
# Accepted sizes of a book.
LIMITS = dict(width=(50, 400), height=(80, 400), thickness=(5, 100))
# Accepted load in kg.
MASS = 0.05, 10
# The generic load has no book: strips of fixed size, from experiment 06.
CONTACT_WIDTH = 130
# The generic load follows the crown of the reference profile up to this drop. A
# deeper crown trims the loaded area and leaves the rest in place.
CONTACT_DROP = 27


@dataclass(frozen=True)
class Book:
    """Closed book, standing upright and centred, with its cover to the reader."""

    width: float
    height: float
    thickness: float
    name: str = "Custom book"
    cover: str | None = None
    spine: str | None = None

    def __post_init__(self):
        for key, (lo, hi) in LIMITS.items():
            if not lo <= getattr(self, key) <= hi:
                raise ValueError(f"Book {key} must be between {lo} and {hi} mm")


def catalogue():
    """The example books of books.json with their mass in kg."""
    return [
        (
            Book(**{k: v for k, v in entry.items() if k != "grams"}),
            entry["grams"] / 1000,
        )
        for entry in json.loads((HERE / "books.json").read_text(encoding="utf-8"))
    ]


def corner(model):
    """Where the planes through the highest points of the shelf and back meet."""
    k = model.breaks

    def plane(start, end, normal):
        half = model.t(np.linspace(start, end, 400)).max() / 2
        return model.curve(np.array([start]))[0] @ normal + half

    up, out = model.u, -model.n
    return plane(k[2], k[3], up) * up + plane(k[4], k[5], out) * out


def book_scale(model):
    """Share of the generic load height that the back can hold."""
    return min(1, (model.breaks[5] - model.breaks[4]) / 160)


def contact_width(model, book=None):
    return min(book.width if book else CONTACT_WIDTH, model.width)


def contacts(model, book=None):
    """Developed start, end and outward normal of the loaded shelf and back areas.

    A book touches the flat shelf and the flat back wherever its faces cover them.
    """
    b = model.breaks
    if book is None:
        k = book_scale(model)
        shelf = b[3] - 20, b[3]
        back = b[4] + 75 * k, b[4] + 155 * k
    else:
        (near, _), (low, _) = flats(model)
        front = b[3] - (book.thickness - near)
        # Do not leave a sliver between the edge of the book and the fold.
        shelf = b[2] if front < b[2] + 1 else front, b[3]
        back = b[4], min(b[5], b[4] + book.height - low)
    return [(*shelf, model.u), (*back, -model.n)]


def flats(model):
    """Extent of the flat shelf, outwards from the back, and of the flat back, upwards."""
    b = model.breaks
    x = (model.curve(b[[3, 2]]) - corner(model)) @ -model.n
    y = (model.curve(b[[4, 5]]) - corner(model)) @ model.u
    return x, y


def contact_limits(model, start, end, z, book=None):
    """Developed limits of a loaded area at positions z across the stand."""
    b, drop = model.breaks, model.p["drop"]
    if start < b[4] or (book is None and drop <= CONTACT_DROP):
        return np.full_like(z, start), np.full_like(z, end)
    # A book has straight edges on the finished back, so its area ignores the crown.
    held = 0 if book else -model.slide * sag(model, z, CONTACT_DROP)
    lower = -model.slide * sag(model, z, drop)
    result = []
    for s in (start, end):
        # Position on the finished back, then the sheet point that ends up there.
        y = s - b[5] - held * np.clip(1 + (s - b[5]) / 78, 0, 1)
        s = np.where(y < -model.blend, y, (y + lower) / (1 - lower / model.blend))
        result.append(b[5] + np.minimum(s, 0))
    return result


def rest(model, book):
    """Centres of pressure on the shelf, from the back, and on the back, from the shelf.

    Without friction the shelf carries W cos(lean) and the back W sin(lean). The
    moments balance when both act opposite the centre of the book, or when they
    shift together by dx = tan(lean) dy. Shift only as much as the stand requires.
    """
    (near, far), (low, high) = flats(model)
    if model.p["front"]:
        half = model.t(np.linspace(0, model.breaks[1], 100)).max() / 2
        room = near + model.breaks[3] - model.breaks[2] + model.bend - half
        if book.thickness > room:
            # The room grows with the shelf, which cannot be made deeper than its limit.
            needed = np.ceil(model.p["shelf"] + book.thickness - room)
            deepest = next(hi for _, key, *_, hi, _, _, _ in CONTROLS if key == "shelf")
            cure = "no front lip"
            if needed <= deepest:
                cure = f"a shelf depth of {needed:.0f} mm, or no front lip"
            raise ValueError(
                f"This book is too thick. Only {room:.0f} mm fit between the back and "
                f"the front lip. Use {cure}."
            )
    far, high = min(far, book.thickness), min(high, book.height)

    def inner(a, b):
        # A pressure spread over a third of the area, falling to zero, acts here.
        return a + (b - a) / 9, b - (b - a) / 9

    slope = np.tan(np.radians(model.p["lean"]))
    middle = np.array([book.thickness, book.height]) / 2
    x0, x1 = inner(near, far)
    y0, y1 = middle[0] + slope * (np.array(inner(low, high)) - middle[1])
    if y1 < x0:
        raise ValueError(
            "This book is too tall for the stand and would tip over its back. "
            "Use more height."
        )
    if y0 > x1:
        raise ValueError(
            "This book is too thick for the shelf and would fall forward. "
            "Use a deeper shelf or more tilt."
        )
    x = np.clip(middle[0], max(x0, y0), min(x1, y1))
    return x, middle[1] + (x - middle[0]) / slope


def tips(model, book):
    """Whether the weight of the book lies in front of the line where the stand rests."""
    heel = model.breaks[3] + model.bend * np.radians(model.p["lean"])
    centre = corner(model) + (model.u * book.height - model.n * book.thickness) / 2
    return bool(centre[0] < model.curve(np.array([heel]))[0, 0])


def pressure(points, area, centre):
    """Pressure at points of given areas, for a unit force acting exactly at a centre.

    It varies linearly over the area, as for a stiff book on an even, slightly soft
    bearing, and is uniform when the area is centred. The rest is negative, where the
    book does not press.
    """
    scale = np.ptp(points, axis=0)
    phi = np.c_[np.ones(len(points)), (points - centre) / scale]
    total = area.sum()
    area = area / total
    aim = np.array([1.0, 0, 0])

    def energy(q):
        return area @ np.maximum(phi @ q, 0) ** 2 / 2 - q @ aim

    def slope(q):
        return phi.T @ (area * np.maximum(phi @ q, 0)) - aim

    q = aim
    for _ in range(100):
        plane = phi @ q
        gradient = slope(q)
        error = abs(gradient).max()
        if error < 1e-12:
            return plane / total
        on = plane > 0
        step = np.linalg.lstsq((phi[on].T * area[on]) @ phi[on], gradient)[0]
        t = 1.0
        # Near the solution the energy differences drown in rounding errors, but a
        # good step still reduces the error in force and moments.
        while (
            energy(q - t * step) > energy(q) - 1e-4 * t * gradient @ step
            and abs(slope(q - t * step)).max() > error / 2
            and t > 1e-9
        ):
            t /= 2
        q = q - t * step
    raise ValueError("The book has too little contact with the stand at this mesh size")
