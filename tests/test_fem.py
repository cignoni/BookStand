"""Numerical invariants for the Gmsh / CalculiX pipeline."""

from pathlib import Path
import tempfile
import unittest
import numpy as np
from plyfile import PlyData
from bookstand import fem, project
from bookstand.solid import make_solid, deck, shape_gradients
from bookstand.profile import profile
from bookstand.pattern import design


class TestFEM(unittest.TestCase):
    def test_stress(self):
        actual = fem.von_mises(
            np.array([[7, 7, 7, 0, 0, 0], [1, 0, 0, 0, 0, 0], [0, 0, 0, 2, 0, 0]])
        )
        np.testing.assert_allclose(actual, [0, 1, 2 * np.sqrt(3)])

    def test_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "short.frd"
            path.write_text(" -4  DISP\n -3\n")
            with self.assertRaises(ValueError):
                fem.read_fields(path, 3)

    def test_steep_crown(self):
        """Every wedge must keep a positive volume where the solver integrates."""
        gradients = shape_gradients()
        for change in [
            dict(drop=57.0),
            dict(width=100, height=120.0, lean=30, drop=60.0, front=False),
        ]:
            model = profile(dict(project.DEFAULT, **change))
            s = make_solid(model, design(model), 3.2, 1, 1)
            wedges = s.nodes[s.elements].astype(float)
            jacobian = np.einsum("pnd,enk->epdk", gradients, wedges)
            self.assertGreater(np.linalg.det(jacobian).min(), 0)
            np.testing.assert_allclose(s.force.sum(axis=0), [0, -9.81], atol=1e-8)

    def test_solid(self):
        model = profile(
            dict(project.DEFAULT, width=160, shelf=57, lean=14, rows=11, columns=8)
        )
        openings = design(model)
        for layers in (1, 2):
            s = make_solid(model, openings, 4, layers, 1.5)
            np.testing.assert_allclose(s.force.sum(axis=0), [0, -14.715], atol=1e-8)
            # Openings in the shelf must not move the load towards the bend.
            weight = s.force @ model.u
            ends = s.nodes[s.mid : s.mid + len(weight), :2] @ model.n
            middle = model.curve(model.breaks[[3]] - 10)[0] @ model.n
            use = weight < -1e-9
            self.assertAlmostEqual(
                weight[use] @ ends[use] / weight[use].sum(), middle, delta=0.5
            )
            self.assertEqual(s.elements.shape[1], 15)
            self.assertEqual(len(np.unique(s.elements)), len(s.nodes))
            edges = s.faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
            keys = edges[:, 0] * len(s.nodes) + edges[:, 1]
            self.assertEqual(len(np.unique(keys)), len(keys))
            np.testing.assert_equal(
                np.sort(keys), np.sort(edges[:, 1] * len(s.nodes) + edges[:, 0])
            )
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "slide.inp"
                deck(path, s, "slide", 2100, 0.32)
                self.assertIn("2100.000000,0.320000", path.read_text())
                mock = {
                    k: np.zeros((len(s.nodes), n))
                    for k, n in [("STRESS", 6), ("DISP", 3), ("FORC", 3)]
                }
                with self.assertRaises(ValueError):
                    fem.export(path.with_suffix(".ply"), s, mock)
                mock["FORC"][s.mid + s.front[0], 1] = 14.715
                mock["DISP"][:, 0] = 0.5
                fem.export(path.with_suffix(".ply"), s, mock)
                data = PlyData.read(path.with_suffix(".ply"))["vertex"]
                np.testing.assert_allclose(data["ux"], 0.5)
                np.testing.assert_allclose(data["displacement_mm"], 0.5)
