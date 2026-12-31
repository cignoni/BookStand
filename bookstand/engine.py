"""Build the same design at viewport or export resolution."""

from .profile import profile, sculpt
from .pattern import design
from .surface import mesh
from .inlay import engrave
from .project import has_logo, validate
import numpy as np


def build(p, draft=True, status=print, holes=None):
    """Return the body, the logo inlay or None, and the filled exterior."""
    model = profile(validate(p))
    if holes is None:
        status("Relaxing Voronoi sites")
        holes = design(model)
    status("Meshing panels")
    v, f = mesh(model, holes, draft)
    v = sculpt(model, v)
    if not has_logo(p):
        return (v, f), None, (v, f)
    status("Fitting monogram")
    return engrave(model, v, f)


def mass(v, f):
    total = 0.0
    for start in range(0, len(f), 100000):
        a, b, c = v[f[start : start + 100000]].astype(float).transpose(1, 0, 2)
        total += np.sum(np.cross(b - a, c - a) * a)
    return total * 0.00124 / 6
