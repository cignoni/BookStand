"""Shared controls and versioned project format. Lengths in mm."""

import json
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parents[1]
# group, key, title, default, min, max, increment, unit
CONTROLS = [
    ("Profile", "width", "Width", 150, 125, 180, 1, "mm"),
    ("Profile", "shelf", "Shelf depth", 50, 35, 65, 1, "mm"),
    ("Profile", "lean", "Back tilt", 10, 7, 17, 1, "°"),
    ("Profile", "drop", "Crown drop", 22.0, 0, 27, 0.5, "mm"),
    ("Profile", "lip", "Lip drop", 8.5, 0, 9, 0.5, "mm"),
    ("Lattice", "rows", "Rows", 14, 10, 16, 1, ""),
    ("Lattice", "columns", "Columns", 10, 7, 11, 1, ""),
    ("Lattice", "web", "Rib width", 1.95, 1.6, 3, 0.05, "mm"),
    ("Lattice", "sigma", "Curve smoothing", 1.65, 0.8, 2.1, 0.05, "mm"),
    ("Lattice", "lloyd", "Lloyd passes", 4, 0, 10, 1, ""),
    ("Lattice", "seed", "Random seed", 42, 1, 999, 1, ""),
    ("Lattice", "target", "Roof target", 6.85, 5, 7.5, 0.05, "mm"),
    ("Finish", "rounding", "Rim rounding", 1.0, 0, 1, 0.05, ""),
    ("Finish", "wall", "Panel thickness", 100, 85, 120, 1, "%"),
    ("Finish", "stroke", "Ring and gap", 0.68, 0.54, 0.79, 0.01, "mm"),
    ("Finish", "depth", "Inlay depth", 0.8, 0.4, 1, 0.05, "mm"),
]
DEFAULT = {key: d for _, key, _, d, *_ in CONTROLS}


def validate(p):
    if not isinstance(p, dict) or p.keys() != DEFAULT.keys():
        raise ValueError("Missing or unknown design parameters")
    for _, k, title, d, lo, hi, *_ in CONTROLS:
        x = p[k]
        if (
            type(x) not in (int, float)
            or not math.isfinite(x)
            or not lo <= x <= hi
            or (type(d) is int and type(x) is not int)
        ):
            raise ValueError(f"{title} must be between {lo} and {hi}")
    return p


def save(path, p):
    Path(path).write_text(
        json.dumps(dict(bookstand=1, design=validate(p)), indent=2) + "\n"
    )


def load(path):
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or data.get("bookstand") != 1:
        raise ValueError("Unsupported BookStand project")
    return validate(data.get("design"))
