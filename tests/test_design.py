import tempfile
import unittest
from pathlib import Path
import numpy as np
from bookstand import project
from bookstand.engine import build, mass
from bookstand.profile import profile
from bookstand.inlay import mark
from bookstand.worker import check, stl


class TestDesign(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "revision.json"
            p = dict(project.DEFAULT, rows=12, seed=65, stroke=0.7)
            project.save(target, p)
            self.assertEqual(p, project.load(target))
            for bad in [
                dict(p, width=0),
                dict(p, rows=2.2),
                dict(p, lip=float("nan")),
                dict(p, bad=1),
            ]:
                with self.assertRaises(ValueError):
                    project.save(target, bad)

    def test_profile(self):
        for tilt in (7, 10, 17):
            m = profile(dict(project.DEFAULT, lean=tilt))
            self.assertAlmostEqual(m.u @ m.n, 0.0)
            self.assertTrue(np.all(m.t(np.arange(434)) > 0))

    def test_mark(self):
        logo = mark(75, 0.68)
        ring = next(q for q in logo.geoms if q.interiors)
        c = min(logo.geoms, key=lambda q: q.area)
        self.assertAlmostEqual(ring.distance(c), 0.68, places=3)

    def test_preview(self):
        body, inlay, outer = build(project.DEFAULT)
        for part, euler in [(body, -558), (outer, -558), (inlay, 4)]:
            check(part, euler)
        self.assertAlmostEqual(mass(*body) + mass(*inlay), mass(*outer), places=4)
        self.assertAlmostEqual(mass(*outer), 114.924, delta=0.45)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "stand.stl"
            stl(path, outer)
            self.assertEqual(path.stat().st_size, 84 + 50 * len(outer[1]))

    def test_changed_profile(self):
        p = dict(
            project.DEFAULT,
            width=160,
            shelf=57,
            lean=14,
            rows=11,
            columns=8,
            wall=90,
            seed=9,
            drop=17.0,
            lip=4.0,
        )
        body, inlay, outer = build(p)
        check(outer, 2 - 4 * 11 * 8)
        self.assertAlmostEqual(np.ptp(body[0][:, 2]), 160)
