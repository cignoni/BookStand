"""The displayed load areas must match the ones used by the solid model."""

import unittest
import numpy as np
import pyvista as pv
from bookstand import book, project
from bookstand.contact import MASS, Book, catalogue, contacts, corner, rest, tips
from bookstand.engine import build
from bookstand.pattern import design
from bookstand.profile import profile
from bookstand.solid import make_solid


EXAMPLE, KG = catalogue()[0]


class TestBook(unittest.TestCase):
    def test_areas(self):
        short = dict(height=120.0, lean=30, drop=60.0, front=False, logo=False)
        for change, item in [
            ({}, None),
            (
                dict(
                    width=125, shelf=35, lean=17, rows=11, columns=8, drop=27, wall=120
                ),
                None,
            ),
            (short, None),
            (dict(width=100, height=240.0, lean=7, drop=120.0, logo=False), None),
            ({}, EXAMPLE),
            (short, EXAMPLE),
            (dict(width=125, shelf=35, lean=17), Book(90, 130, 25)),
            (dict(lean=20, front=False), Book(210, 297, 40)),
        ]:
            p = dict(project.DEFAULT, **change)
            model = profile(p)
            (v, f), *_ = build(p)
            patches = book.areas(model, pv.PolyData.from_regular_faces(v, f), item)
            # A steep crown shears the sheet, which stretches the elements.
            slack = 1.5 if p["drop"] > 27 else 1
            h = 3.2  # Loaded triangles are chosen whole, so edges agree to one element.
            s = make_solid(model, design(model), h, 1, 1, item)
            mid = s.nodes[s.mid : s.mid + len(s.force)]
            for patch, (*_, normal) in zip(patches, contacts(model, item)):
                self.assertGreater(patch.area, 0)
                tangent = np.array([normal[1], -normal[0]])
                loaded = mid[s.force @ normal < -1e-9]
                shown = patch.points
                for a, b in [
                    (loaded[:, :2] @ tangent, shown[:, :2] @ tangent),
                    (loaded[:, 2], shown[:, 2]),
                ]:
                    np.testing.assert_allclose(
                        [a.min(), a.max()], [b.min(), b.max()], atol=h * slack
                    )

    def test_balance(self):
        """The load must equal the weight acting at the centre of the book."""
        for change, item in [
            ({}, EXAMPLE),
            (dict(pattern="random", lloyd=0), EXAMPLE),
            (dict(height=120.0, lean=7), EXAMPLE),
            ({}, catalogue()[1][0]),
            ({}, catalogue()[3][0]),
            # Once stalled on rounding errors just before the exact balance.
            (dict(width=200, wall=120, web=3.0, height=210.0), catalogue()[3][0]),
            ({}, catalogue()[6][0]),
            ({}, Book(210, 297, 25)),
            ({}, Book(100, 150, 5)),
            (dict(front=False), catalogue()[2][0]),
            (dict(front=False, logo=False), Book(200, 280, 70)),
        ]:
            model = profile(dict(project.DEFAULT, **change))
            s = make_solid(model, design(model), 4, 1, KG, item)
            mid = s.nodes[s.mid : s.mid + len(s.force)].astype(float)
            force = np.c_[s.force, np.zeros(len(mid))]
            centre = (
                corner(model) + (model.u * item.height - model.n * item.thickness) / 2
            )
            arm = mid - [*centre, model.width / 2]
            np.testing.assert_allclose(force.sum(axis=0), [0, -9.81 * KG, 0], atol=1e-9)
            np.testing.assert_allclose(np.cross(arm, force).sum(axis=0), 0, atol=1e-8)
            # The stand can only push the book.
            self.assertLess((s.force @ model.u).max(), 1e-12)
            self.assertGreater((s.force @ model.n).min(), -1e-12)

    def test_limits(self):
        for change, size, message in [
            ({}, (145, 215, 60), "shelf depth of 64 mm"),
            (dict(shelf=65), (140, 214, 65), "Use no front lip"),
            (dict(front=False), (145, 80, 100), "fall forward"),
            (dict(height=120.0), (145, 300, 8), "too tall"),
        ]:
            with self.assertRaisesRegex(ValueError, message):
                rest(profile(dict(project.DEFAULT, **change)), Book(*size))
        with self.assertRaises(ValueError):
            Book(145, 215, 0)
        thick = catalogue()[2][0]
        for lean, item, expected in [
            (10, EXAMPLE, False),
            (15, thick, True),
            (16, thick, False),
        ]:
            model = profile(dict(project.DEFAULT, front=False, lean=lean))
            self.assertEqual(tips(model, item), expected)

    def test_catalogue(self):
        self.assertEqual(
            (EXAMPLE.width, EXAMPLE.height, EXAMPLE.thickness), (145, 215, 17)
        )
        self.assertEqual(KG, 0.42)
        model = profile(project.DEFAULT)
        for item, kg in catalogue():
            self.assertTrue(MASS[0] <= kg <= MASS[1])
            sheets = book.covers(model, item)
            sizes = [(item.width, -model.n), (item.thickness, None)]
            files = [item.cover, item.spine]
            self.assertEqual(len(sheets), 2 if item.spine else 1)
            # Pictures keep their proportions. The cover faces the reader.
            for (page, picture), (wide, out), file in zip(sheets, sizes, files):
                self.assertEqual(picture is None, file is None)
                if picture:
                    a, b = picture.to_image().dimensions[:2]
                    self.assertAlmostEqual(a / b, wide / item.height, delta=0.01)
                facing = page.face_normals[0]
                if out is None:
                    self.assertLess(facing[2], -0.99)
                else:
                    self.assertGreater(facing[:2] @ out, 0.99)

    def test_clearance(self):
        for shelf in (35, 50, 65):
            for lean, height in ((7, 183.0), (17, 183.0), (30, 120.0), (7, 240.0)):
                for wall in (85, 120):
                    p = dict(shelf=shelf, lean=lean, wall=wall, height=height)
                    p["front"] = height != 120
                    model = profile(dict(project.DEFAULT, **p))
                    solids = [book.solid(model), book.solid(model, EXAMPLE)]
                    s = np.linspace(0, model.breaks[5], 3000)
                    gap = 0.0001
                    t = (model.curve(s + gap) - model.curve(s - gap)) / (2 * gap)
                    top = model.curve(s) + (model.t(s) / 2)[:, None] * (
                        t[:, ::-1] * [-1, 1]
                    )
                    probe = pv.PolyData(np.c_[top, np.full(len(s), model.width / 2)])
                    for solid in solids:
                        self.assertTrue(solid.is_manifold)
                        distance = probe.compute_implicit_distance(solid)[
                            "implicit_distance"
                        ]
                        self.assertGreater(distance.min(), -0.02)
                        self.assertLess(distance.min(), 0.1)


if __name__ == "__main__":
    unittest.main()
