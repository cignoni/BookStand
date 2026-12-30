"""The displayed load areas must match the ones used by the solid model."""

import unittest
import numpy as np
import pyvista as pv
from bookstand import book, project
from bookstand.engine import build
from bookstand.pattern import design
from bookstand.profile import profile
from bookstand.solid import make_solid


class TestBook(unittest.TestCase):
    def test_areas(self):
        for change in [
            {},
            dict(width=125, shelf=35, lean=17, rows=11, columns=8, drop=27, wall=120),
        ]:
            p = dict(project.DEFAULT, **change)
            model = profile(p)
            (v, f), *_ = build(p)
            patches = book.areas(model, pv.PolyData.from_regular_faces(v, f))
            h = 3.2  # Loaded triangles are chosen whole, so edges agree to one element.
            s = make_solid(model, design(model), h, 1, 1)
            mid = s.nodes[s.mid : s.mid + len(s.force)]
            for patch, (*_, normal) in zip(patches, book.contacts(model)):
                self.assertGreater(patch.area, 0)
                tangent = np.array([normal[1], -normal[0]])
                loaded = mid[s.force @ normal < -1e-9]
                shown = patch.points
                for a, b in [
                    (loaded[:, :2] @ tangent, shown[:, :2] @ tangent),
                    (loaded[:, 2], shown[:, 2]),
                ]:
                    np.testing.assert_allclose(
                        [a.min(), a.max()], [b.min(), b.max()], atol=h
                    )

    def test_clearance(self):
        for shelf in (35, 50, 65):
            for lean in (7, 17):
                for wall in (85, 120):
                    model = profile(
                        dict(project.DEFAULT, shelf=shelf, lean=lean, wall=wall)
                    )
                    solid = book.solid(model)
                    self.assertTrue(solid.is_manifold)
                    s = np.linspace(0, model.breaks[5], 3000)
                    gap = 0.0001
                    t = (model.curve(s + gap) - model.curve(s - gap)) / (2 * gap)
                    top = model.curve(s) + (model.t(s) / 2)[:, None] * (
                        t[:, ::-1] * [-1, 1]
                    )
                    probe = pv.PolyData(np.c_[top, np.full(len(s), model.width / 2)])
                    distance = probe.compute_implicit_distance(solid)[
                        "implicit_distance"
                    ]
                    self.assertGreater(distance.min(), -0.02)
                    self.assertLess(distance.min(), 0.1)


if __name__ == "__main__":
    unittest.main()
