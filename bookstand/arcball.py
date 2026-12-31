"""View navigation with the behaviour of the MeshLab trackball, in parallel projection.

Points are (x, y) from the center of the view with y up. The unit is the ball
radius for rotations and the height of the view for the other gestures.
A View is a camera: focal point, axes (right, up and backward as columns) and
the visible height. The ball is centered on the focal point.
"""

from typing import NamedTuple
import numpy as np
from scipy.spatial.transform import Rotation

RADIUS = 1 / 3.5  # Of the ball, relative to the height of the view, as in MeshLab.


class View(NamedTuple):
    focus: np.ndarray
    axes: np.ndarray
    height: float


def axes(backward, up):
    z = np.array(backward, float)
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def lift(point):
    """Point of the ball under the pointer.

    From 45 degrees outward a hyperbolic sheet, z = 1 / 2d, replaces the sphere.
    The two meet there with the same slope, so nothing jumps at the outline.
    """
    x, y = point
    square = x * x + y * y
    z = np.sqrt(1 - square) if square < 0.5 else 0.5 / np.sqrt(square)
    return np.array([x, y, z])


def rotation(start, end):
    """Rotation of the model, in view axes, for a drag between two points."""
    a, b = lift(start), lift(end)
    normal = np.cross(a, b)
    sine = np.linalg.norm(normal)
    if sine < 1e-12:
        return Rotation.identity()
    # On the sheet the distance keeps the speed that the angle alone would lose.
    angle = max(np.arctan2(sine, a @ b), np.linalg.norm(b - a))
    return Rotation.from_rotvec(normal / sine * angle)


def rotate(view, start, end):
    turn = rotation(np.divide(start, RADIUS), np.divide(end, RADIUS)).as_matrix()
    return view._replace(axes=view.axes @ turn.T)


def pan(view, start, end):
    move = np.subtract(end, start) * view.height
    return view._replace(focus=view.focus - view.axes[:, :2] @ move)


def zoom(view, start, end):
    """Dragging up by the height of the view makes the model three times smaller."""
    return view._replace(height=view.height * 3 ** (end[1] - start[1]))
