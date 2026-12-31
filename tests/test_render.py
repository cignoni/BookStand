"""The render must show the same view as the editor. Small and noisy pictures."""

import json
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path
import numpy as np
import pyvista as pv
from bookstand import project, render
from bookstand.contact import catalogue


class TestRender(unittest.TestCase):
    def picture(self, **change):
        view = dict(
            position=[-450, 262, 380],
            target=[58, 91, 75],
            up=[0, 1, 0],
            height=250,
            aspect=1.5,
            book=None,
            width=240,
            samples=8,
        )
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            project.save(folder / "design.json", project.REFERENCE)
            (folder / "view.json").write_text(json.dumps(view | change))
            render.run(folder)
            return np.array(
                pv.read_texture(folder / "render.png").to_array()[..., :3], int
            )

    def test_view(self):
        """Edges of the stand in pixels, against a parallel projection of its size."""
        for up, position, expected in [
            # 1.5625 mm per pixel. Far parts look up to a tenth smaller.
            ([0, 1, 0], [-900, 91, 75], [72, 168, 21, 139]),
            ([0, 0, 1], [58, -900, 75], [83, 158, 32, 128]),
        ]:
            image = self.picture(up=up, position=position)
            self.assertEqual(image.shape, (160, 240, 3))
            blue = image[..., 2] - image[..., 0] > 60
            y, x = np.nonzero(blue)
            found = [x.min(), x.max(), y.min(), y.max()]
            np.testing.assert_allclose(found, expected, atol=6)
            # Nothing may reach further out than in the editor, beyond a blurred pixel.
            grown = (np.array(found) - expected) * [-1, 1, -1, 1]
            self.assertLessEqual(grown.max(), 1)

    def test_book(self):
        item = catalogue()[-1][0]
        image = self.picture(book=asdict(item))
        red = image[..., 0] - image[..., 2] > 40
        self.assertGreater(red.mean(), 0.05)


if __name__ == "__main__":
    unittest.main()
