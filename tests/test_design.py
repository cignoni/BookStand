import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from shapely import LineString, Polygon, contains_xy, points
from bookstand import project
from bookstand.engine import build, mass
from bookstand.profile import CURVE, profile, sampled, sculpt
from bookstand.inlay import mark
from bookstand.package import BED, place
from bookstand.packing import tangent_circles
from bookstand.pattern import design, ellipse, ellipse_height, poisson_disk, roof_stats
from bookstand.surface import rim_mapping
from bookstand.worker import check, spans, stl


# Controls that came with each version of the project format.
ADDED = {
    3: ("pattern", "points", "distance"),
    4: ("square", "largest", "smallest"),
    5: ("shape",),
    6: ("open_shelf", "open_crown", "ramp"),
    7: ("packing",),
    8: ("shelf_size", "zones"),
    9: ("rib", "rib_length"),
    10: ("curve",),
}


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

    def test_limits(self):
        p = dict(project.DEFAULT, height=140.0, drop=70.0)
        self.assertIs(project.validate(p), p)
        for bad in [dict(p, drop=70.5), dict(p, logo=1), dict(p, lean=31)]:
            with self.assertRaises(ValueError):
                project.validate(bad)

    def test_version_1(self):
        """Older projects keep their fixed back length, lip and logo."""
        old = {
            k: v
            for k, v in project.REFERENCE.items()
            if k not in ("height", "front", "logo", *sum(ADDED.values(), ()))
        }
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "old.json"
            for lean in (7, 10, 17):
                data = dict(bookstand=1, design=dict(old, lean=lean))
                path.write_text(json.dumps(data))
                p = project.load(path)
                self.assertAlmostEqual(project.back_length(p), project.BACK, delta=0.01)
                if lean == 10:
                    self.assertEqual(p, project.REFERENCE)
            path.write_text(json.dumps(dict(bookstand=1, design=dict(old, rows=2))))
            with self.assertRaises(ValueError):
                project.load(path)

    def test_version_2(self):
        """Older projects keep their pattern, the closed shelf and crown, and their walls."""
        v9 = {k: v for k, v in project.REFERENCE.items() if k not in ADDED[10]}
        v8 = {k: v for k, v in v9.items() if k not in ADDED[9]}
        v7 = {k: v for k, v in v8.items() if k not in ADDED[8]}
        v6 = {k: v for k, v in v7.items() if k not in ADDED[7]}
        v5 = {k: v for k, v in v6.items() if k not in ADDED[6]}
        v4 = {k: v for k, v in v5.items() if k not in ADDED[5]}
        v3 = {k: v for k, v in v4.items() if k not in ADDED[4]}
        old = {k: v for k, v in v3.items() if k not in ADDED[3]}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "old.json"
            path.write_text(json.dumps(dict(bookstand=2, design=dict(old, rows=12))))
            self.assertEqual(project.load(path), dict(project.REFERENCE, rows=12))
            v9 = dict(v9, ramp="ribbed", rib=2.0)
            path.write_text(json.dumps(dict(bookstand=9, design=v9)))
            self.assertEqual(project.load(path), {**project.REFERENCE, **v9})
            v8 = dict(v8, open_shelf=True, open_crown=True, ramp="light", zones="same")
            path.write_text(json.dumps(dict(bookstand=8, design=v8)))
            self.assertEqual(project.load(path), {**project.REFERENCE, **v8})
            self.assertEqual(project.load(path)["rib"], 0)
            v7 = dict(
                v7, open_shelf=True, open_crown=True, pattern="circles", packing=5
            )
            path.write_text(json.dumps(dict(bookstand=7, design=v7)))
            self.assertEqual(project.load(path), {**project.REFERENCE, **v7})
            self.assertEqual(project.load(path)["zones"], "grid")
            v6 = dict(v6, open_shelf=True, pattern="circles")
            path.write_text(json.dumps(dict(bookstand=6, design=v6)))
            self.assertEqual(project.load(path), {**project.REFERENCE, **v6})
            v5 = dict(v5, height=160.0)
            path.write_text(json.dumps(dict(bookstand=5, design=v5)))
            self.assertEqual(project.load(path), {**project.REFERENCE, **v5})
            v4 = dict(v4, pattern="circles", largest=20.0)
            path.write_text(json.dumps(dict(bookstand=4, design=v4)))
            self.assertEqual(project.load(path), {**project.REFERENCE, **v4})
            v3 = dict(v3, pattern="poisson", distance=12.0)
            path.write_text(json.dumps(dict(bookstand=3, design=v3)))
            self.assertEqual(project.load(path), {**project.REFERENCE, **v3})
            path.write_text(json.dumps(dict(bookstand=3, design=old)))
            with self.assertRaises(ValueError):
                project.load(path)
        for bad in ("hexagons", ["grid"], None):
            with self.assertRaises(ValueError):
                project.validate(dict(project.DEFAULT, pattern=bad))

    def test_poisson_disk(self):
        """No two points are too close, and no further disc fits the frame."""
        frame = Polygon([(0, 0), (150, 0), (170, 70), (150, 140), (0, 140)])
        for distance in (8.5, 10.5, 16):
            for seed in range(4):
                pts = poisson_disk(frame, distance, np.random.default_rng(seed))
                tree = cKDTree(pts)
                self.assertGreaterEqual(tree.query(pts, 2)[0][:, 1].min(), distance)
                inside = frame.buffer(-distance / 2 + 1e-9)
                self.assertTrue(contains_xy(inside, pts).all())
                x = np.random.default_rng(99).uniform((0, 0), (170, 140), (200000, 2))
                x = x[contains_xy(inside, x)]
                self.assertLess(tree.query(x)[0].max(), distance + 2e-6)

    def test_tangent_circles(self):
        """Circles touch, never overlap, and leave no gap for another one."""
        frame = Polygon([(0, 0), (150, 0), (170, 70), (150, 140), (0, 140)])
        for least, most in ((3, 5.5), (4, 4), (2.5, 11)):
            c, r = tangent_circles(frame, least, most, np.random.default_rng(3))
            self.assertTrue(r.min() > least - 2e-6 and r.max() <= most)
            gap = np.linalg.norm(c[:, None] - c, axis=2) - r - r[:, None]
            np.fill_diagonal(gap, np.inf)
            border = frame.exterior.distance(points(c)) - r
            self.assertGreater(min(gap.min(), border.min()), -1e-9)
            touching = (gap < 1e-3).sum(axis=1) + (border < 1e-3)
            self.assertGreaterEqual(touching.min(), 1)
            self.assertGreater((touching >= 2).mean(), 0.95)
            x = np.random.default_rng(9).uniform((0, 0), (170, 140), (50000, 2))
            x = x[contains_xy(frame, x)]
            room = np.linalg.norm(x[:, None] - c, axis=2) - r
            room = np.minimum(room.min(axis=1), frame.exterior.distance(points(x)))
            self.assertLess(room.max(), least + 1e-3)

    def test_packing(self):
        """Packing covers more area until neighbours hold every circle in place."""
        panel = [(0, 0), (150, 0), (170, 70), (150, 140), (0, 140)]
        strip = [(0, 0), (34, 0), (34, 140), (0, 140)]
        for corners, most, gain in (
            (panel, 5.5, 1.1),
            (panel, 21, 1),
            (strip, 5.5, 1.1),
        ):
            frame = Polygon(corners)
            ends = np.array(corners)
            sides = [LineString(q) for q in zip(ends, np.roll(ends, -1, axis=0))]
            _, start = tangent_circles(frame, 3, most, np.random.default_rng(3))
            c, r = tangent_circles(frame, 3, most, np.random.default_rng(3), 20)
            self.assertGreater(r @ r, gain * (start @ start))
            self.assertTrue(r.min() > 3 - 2e-6 and r.max() < most + 1e-6)
            gap = np.linalg.norm(c[:, None] - c, axis=2) - r - r[:, None]
            np.fill_diagonal(gap, np.inf)
            gap = np.vstack([gap, [s.distance(points(c)) - r for s in sides]])
            self.assertGreater(gap.min(), -1e-6)
            self.assertGreaterEqual((gap < 1e-3).sum(axis=0).min(), 3)

    def test_ellipses(self):
        """Ellipses meet the roof target and leave a full rib where they touch."""
        self.assertEqual(ellipse_height(9.0, 6.85, 1.15), 9)
        web, width = 1.95, 40.0
        height = ellipse_height(width, 6.85, 1.15)
        self.assertGreater(height, 15)
        ratio = (width + web) / (height + web)
        for r, s in ((3.0, 8.9), (8.9, 8.9), (4.0, 5.0)):
            for angle in np.linspace(0, np.pi / 2, 9):
                # Tangent circles in the plane before it is stretched.
                offset = (r + s) * np.array([np.cos(angle), np.sin(angle)])
                a = ellipse(np.zeros(2), r, ratio * r, web)
                b = ellipse(offset * [1, ratio], s, ratio * s, web)
                self.assertGreater(a.distance(b), web - 0.02)
                self.assertLess(roof_stats(b, slope=1.15), 6.9)

    def test_full_circles(self):
        """Large circles stay round and separate, and are flagged for their roofs."""
        p = dict(project.DEFAULT, pattern="circles", largest=40.0, shape="circle")
        self.assertTrue(project.long_roofs(p))
        self.assertFalse(project.long_roofs(dict(p, shape="ellipse")))
        self.assertFalse(project.long_roofs(dict(p, largest=9.0)))
        model = profile(p)
        holes = design(model)
        body, _, outer = build(p, holes=holes)
        for part in (body, outer):
            check(part, 2 - 2 * len(holes))
        self.assertGreater(max(spans(model, outer)), 8)

    def test_roofs(self):
        """A microscopic edge at the top must not split a roof in two."""
        top = [(0, 0), (0, 5), (5, 6), (5 + 5e-7, 6), (10, 5), (10, 0)]
        self.assertAlmostEqual(roof_stats(Polygon(top), slope=1), 10, places=4)

    def test_patterns(self):
        """Irregular openings stay separate, wide enough and printable."""
        for change in [
            dict(pattern="random"),
            dict(pattern="random", points=200, web=1.6, width=100, height=120.0),
            dict(pattern="poisson", seed=903),
            dict(pattern="diamond"),
            dict(pattern="diamond", square=16.5, sigma=2.0, lean=28, drop=57.5),
            dict(pattern="circles"),
            dict(pattern="circles", packing=0),
            dict(pattern="circles", largest=20, smallest=3, width=190, logo=False),
            dict(pattern="circles", largest=40, web=1.6, width=100, height=120.0),
            dict(pattern="poisson", distance=8.5, width=200, lean=30, front=False),
            dict(pattern="poisson", distance=16, height=240.0, logo=False, lloyd=4),
        ]:
            with self.subTest(change):
                p = {**project.DEFAULT, "lloyd": 0, **change}
                model = profile(p)
                holes = design(model)
                self.assertTrue(all(a.equals(b) for a, b in zip(holes, design(model))))
                body, inlay, outer = build(p, holes=holes)
                for part in (body, outer):
                    check(part, 2 - 2 * len(holes))
                self.assertLess(max(spans(model, outer)), 8)

    def test_profile(self):
        for tilt in (7, 10, 17):
            m = profile(dict(project.DEFAULT, lean=tilt))
            self.assertAlmostEqual(m.u @ m.n, 0.0)
            self.assertTrue(np.all(m.t(np.arange(434)) > 0))

    def test_custom_curve(self):
        """A custom curve starts from any wall profile, and its limits can be built."""
        n = project.CURVE_POINTS
        self.assertEqual(n, len(CURVE) - 2)
        for ramp, close in (("ribbed", 0.11), ("light", 0.06), ("reference", 0.15)):
            for change in (dict(), dict(front=False, height=220.0, lean=20, wall=85)):
                p = dict(project.DEFAULT, ramp=ramp, **change)
                old = profile(p)
                new = profile(dict(p, ramp="custom", curve=sampled(p)))
                s = np.linspace(0, old.breaks[-1], 2000)
                self.assertLess(abs(new.t(s) - old.t(s)).max(), close)
        p = dict(project.DEFAULT, ramp="custom", curve=[2.0] * n)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "curve.json"
            project.save(path, p)
            self.assertEqual(project.load(path), p)
        for bad in ([], [2.0] * (n - 1), [2.0] * (n - 1) + [5.1], [True] * n, None):
            with self.assertRaises(ValueError):
                project.validate(dict(p, curve=bad))
        with self.assertRaises(ValueError):
            project.validate(dict(p, ramp="light"))
        for change in (
            dict(curve=[1.2] * n, wall=85),
            dict(curve=[5.0] * n, wall=120, rib=3.0),
            dict(curve=[1.2, 5.0] * (n // 2) + [1.2]),
            dict(curve=[5.0, 1.2] * (n // 2) + [5.0], front=False, pattern="circles"),
        ):
            with self.subTest(change):
                q = dict(p, **change)
                holes = design(profile(q))
                for part in build(q, holes=holes)[::2]:
                    check(part, 2 - 2 * len(holes))

    def test_mark(self):
        logo = mark(75, 0.68)
        ring = next(q for q in logo.geoms if q.interiors)
        c = min(logo.geoms, key=lambda q: q.area)
        self.assertAlmostEqual(ring.distance(c), 0.68, places=3)

    def test_preview(self):
        for p, euler, grams in [
            (project.REFERENCE, -558, 114.924),
            (project.DEFAULT, -684, 79.344),
        ]:
            body, inlay, outer = build(p)
            for part, number in [(body, euler), (outer, euler), (inlay, 4)]:
                check(part, number)
            self.assertAlmostEqual(mass(*body) + mass(*inlay), mass(*outer), places=4)
            self.assertAlmostEqual(mass(*outer), grams, delta=0.45)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "stand.stl"
            stl(path, outer)
            self.assertEqual(path.stat().st_size, 84 + 50 * len(outer[1]))

    def test_options(self):
        """Corners of the ranges, the optional parts and a formerly pinched logo."""
        plain = dict(front=False)
        for change in [
            dict(logo=False),
            dict(plain, width=100, height=120.0, lean=7, drop=60.0, rows=16),
            dict(plain, width=200, height=240.0, lean=30, drop=120.0),
            dict(width=100, height=240.0, lean=30, drop=120.0, columns=11, lloyd=0),
            dict(width=200, height=120.0, shelf=65, lean=30, drop=0, wall=120),
            dict(width=139, rows=10, columns=7, lloyd=0),
        ]:
            with self.subTest(change):
                p = dict(project.DEFAULT, **change)
                holes = design(profile(p))
                body, inlay, outer = build(p, holes=holes)
                check(body, 2 - 2 * len(holes))
                check(outer, 2 - 2 * len(holes))
                self.assertEqual(inlay is not None, project.has_logo(p))
                if inlay:
                    check(inlay, 4)
                x, y, z = np.ptp(outer[0], axis=0)
                self.assertAlmostEqual(y, p["height"], delta=0.8)
                self.assertAlmostEqual(z, p["width"], places=3)
                corner = outer[0][:, :2] + place(outer[0])
                self.assertTrue(corner.min() > 0 and corner.max() < BED)

    def test_open_shelf_and_crown(self):
        """Openings stay separate and printable for any size and pattern."""
        for change in [
            dict(open_shelf=False),
            dict(open_crown=False, ramp="reference"),
            dict(front=False, shelf=35, lean=30, height=240.0),
            dict(shelf=65, width=200, columns=11, drop=60.0),
            dict(width=100, columns=11, drop=37.0, height=120.0),
            dict(drop=0, lloyd=0, seed=7, wall=85),
            dict(pattern="diamond", drop=40.0, sigma=0.8),
            dict(pattern="circles", web=3.0, lean=20),
            dict(pattern="circles", largest=30.0, shelf_size=60),
            dict(pattern="random", lloyd=0, width=200, shelf_size=150),
            dict(pattern="poisson", lloyd=0, height=120.0, open_shelf=False),
            dict(pattern="poisson", zones="grid"),
        ]:
            with self.subTest(change):
                p = dict(project.DEFAULT, **change)
                model = profile(p)
                holes = design(model)
                # Compare finished positions, since the sheet stretches over the crown.
                edges = []
                for q in holes:
                    s, z = np.array(q.segmentize(0.2).exterior.coords).T
                    edges.append(sculpt(model, np.c_[model.curve(s), z]))
                index = np.repeat(np.arange(len(edges)), [len(e) for e in edges])
                near = cKDTree(np.vstack(edges)).query_pairs(
                    0.75 * p["web"], output_type="ndarray"
                )
                self.assertTrue(np.all(index[near[:, 0]] == index[near[:, 1]]))
                body, _, outer = build(p, holes=holes)
                for part in (body, outer):
                    check(part, 2 - 2 * len(holes))
                longest = max(spans(model, outer))
                if longest > 8:
                    # The preview mesh is coarse, so measure the export.
                    longest = max(spans(model, build(p, False, holes=holes)[2]))
                if longest > 8:
                    # Only an opening of the panels may be longer, as before.
                    closed = dict(p, open_shelf=False, open_crown=False)
                    before = max(spans(profile(closed), build(closed)[2]))
                    self.assertLess(longest, before + 0.05)

    def test_side_ribs(self):
        """Ribs are printable, stay off the table and leave the book's side flat."""
        for change in [
            dict(rib=3.0),
            dict(rib_length="front", ramp="light"),
            dict(rib=3.0, pattern="circles", drop=50.0),
            dict(rib=3.0, width=100, height=240.0, lean=7, drop=37.0, wall=120),
        ]:
            with self.subTest(change):
                p = dict(project.DEFAULT, **change)
                model = profile(p)
                holes = design(model)
                outer = build(p, False, holes=holes)[2]
                check(outer, 2 - 2 * len(holes))
                self.assertLess(max(spans(model, outer)), 8)
                plain = profile(dict(p, rib=0.0))
                low = [build(q, holes=holes)[2][0] for q in (p, dict(p, rib=0.0))]
                self.assertAlmostEqual(low[0][:, 1].min(), low[1][:, 1].min(), places=3)
                s = np.linspace(0, model.breaks[-1], 300)
                uv = np.c_[s, np.full(300, 1.0)]
                front, back = [
                    [
                        rim_mapping(m, holes)(uv, np.full(300, k), 0)
                        for m in (model, plain)
                    ]
                    for k in (-1, 1)
                ]
                np.testing.assert_allclose(*front)
                added = np.linalg.norm(back[0] - back[1], axis=1)
                self.assertGreater(added.max(), 0.5 * p["rib"])
                self.assertEqual(added[s < model.breaks[3]].max(), 0)

    def test_same_pattern(self):
        """The pattern of the panels runs on over the crown and into the shelf."""
        for pattern in ("diamond", "random", "poisson", "circles"):
            with self.subTest(pattern):
                p = dict(project.DEFAULT, pattern=pattern, lloyd=0)
                counts = []
                for change in (dict(), dict(zones="grid"), dict(shelf_size=60)):
                    model = profile(dict(p, **change))
                    b = model.breaks
                    x = np.array([q.centroid.x for q in design(model)])
                    counts.append([sum((x > b[i]) & (x < b[i + 1])) for i in (2, 5)])
                same, grid, small = counts
                self.assertNotEqual(same, grid)
                self.assertGreater(small[0], same[0])
                self.assertEqual(small[1], same[1])
                self.assertGreater(min(same), 8)

    def test_deep_crown(self):
        """The crown stays below 45° in the print up to 3/8 of the width."""
        for lean in (7, 30):
            p = dict(project.DEFAULT, width=160, lean=lean, drop=60.0)
            self.assertLess(max(spans(profile(p), build(p, False)[2])), 9)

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
        holes = design(profile(p))
        body, inlay, outer = build(p, holes=holes)
        check(outer, 2 - 2 * len(holes))
        self.assertAlmostEqual(np.ptp(body[0][:, 2]), 160)
