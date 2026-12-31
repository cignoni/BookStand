import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from bookstand import arcball
from bookstand.arcball import RADIUS, View


def view():
    turn = Rotation.from_rotvec([0.4, -1.1, 0.3]).as_matrix()
    return View(np.array([10.0, 90, 30]), turn, 250.0)


def seen(view, point):
    """Position of a model point in the view, in view heights."""
    return (view.axes.T @ (point - view.focus))[:2] / view.height


class TestArcball(unittest.TestCase):
    def test_grabbed_point_follows_pointer(self):
        v, start = view(), np.array([0.05, -0.12])
        ball = arcball.lift(start / RADIUS) * RADIUS * v.height
        grabbed = v.focus + v.axes @ ball
        np.testing.assert_allclose(seen(v, grabbed), start, atol=1e-12)
        for end in [(0.15, 0.1), (-0.18, 0.02), (0, 0)]:
            np.testing.assert_allclose(
                seen(arcball.rotate(v, start, end), grabbed), end, atol=1e-12
            )

    def test_returns_to_start(self):
        v = view()
        for gesture in (arcball.rotate, arcball.pan, arcball.zoom):
            for a, b in zip(gesture(v, (0.4, 0.3), (0.4, 0.3)), v):
                np.testing.assert_allclose(a, b)
            back = gesture(gesture(v, (0.1, 0), (-0.3, 0.5)), (-0.3, 0.5), (0.1, 0))
            for a, b in zip(back, v):
                np.testing.assert_allclose(a, b, atol=1e-12)

    def test_smooth_outside_the_ball(self):
        line = np.linspace(-3, 3, 6001)
        points = np.array([arcball.lift((x, 0.2)) for x in line])
        slope = np.diff(points[:, 2]) / np.diff(line)
        self.assertLess(abs(np.diff(slope)).max(), 0.01)
        angles = [arcball.rotation((0, 0), (x, 0)).magnitude() for x in line[3001:]]
        self.assertTrue((np.diff(angles) > 0).all())
        turn = arcball.rotate(view(), (0.5, 0.5), (-0.6, 0.1)).axes
        np.testing.assert_allclose(turn.T @ turn, np.eye(3), atol=1e-12)

    def test_pan_and_zoom(self):
        v, start, end = view(), np.array([0.1, 0.2]), np.array([-0.3, 0.4])
        point = v.focus + v.axes[:, :2] @ start * v.height
        moved = arcball.pan(v, start, end)
        np.testing.assert_allclose(seen(moved, point), end, atol=1e-12)
        self.assertAlmostEqual(arcball.zoom(v, (0, -0.5), (0, 0.5)).height, 750)


if __name__ == "__main__":
    unittest.main()
