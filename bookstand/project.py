"""Shared controls and versioned project format. Lengths in mm."""

import json
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parents[1]
# group, key, title, default, min, max, increment, unit, explanation
# A maximum can depend on the parameters listed before it. Switches have no range.
# A choice lists its values and their names instead of a minimum.
CONTROLS = [
    ("Profile", "width", "Width", 150, 100, 200, 1, "mm",
     "Size of the stand from left to right. It is printed on its side, so this is also the height of the print."),
    ("Profile", "height", "Height", 160.0, 120, 240, 1, "mm",
     "Height from the table to the middle of the crown. The bottom of the back and both feet keep their shape."),
    ("Profile", "shelf", "Shelf depth", 50, 35, 65, 1, "mm",
     "Front to back size of the shelf the book sits on. A deeper shelf takes thicker books."),
    ("Profile", "lean", "Back tilt", 10, 7, 30, 1, "°",
     "How far the back leans away from vertical. The shelf stays square to the back, so it slopes by the same angle. More tilt suits reading on a table and makes the stand deeper."),
    ("Profile", "drop", "Crown drop", 22.0, 0, lambda p: p["height"] / 2, 0.5, "mm",
     "How much lower the top edge is at the two sides than in the middle. 0 gives a straight top. The limit is half the height. Above about 3/8 of the width, the sides overhang too much to print without supports."),
    ("Profile", "front", "Front lip", True, None, None, None, "",
     "The raised front edge that stops the book and its pages from sliding forward. Without it the shelf ends in a plain rounded edge, and there is no place for the logo."),
    ("Profile", "lip", "Lip drop", 8.5, 0, 9, 0.5, "mm",
     "How much lower the front lip is at the two sides than in the middle. 0 gives a straight lip."),
    ("Lattice", "pattern", "Pattern", "grid",
     dict(grid="Staggered grid", diamond="Diamond grid", random="Random points", poisson="Poisson disk", circles="Tangent circles"), None, None, "",
     "How the centres of the openings are placed. The staggered grid is close to regular. The diamond grid is a square grid turned by 45°, 6% lower than wide so that its sides print without supports. Random points are independent, so openings differ a lot in size and some are too small to cut. Poisson disk is irregular too, but keeps the centres a minimum distance apart and leaves no gap where another would fit. Tangent circles fill the panel with touching circles of different sizes."),
    ("Lattice", "square", "Square size", 13.0, 8, 18, 0.5, "mm",
     "Side of the squares, from rib to rib. It is adjusted a little so that a whole number of squares fits across the stand. Squares cut by the edge of the panel become smaller openings."),
    ("Lattice", "largest", "Largest circle", 9.0, 6, 40, 0.5, "mm",
     "Size of the largest openings from left to right. Above about 9 mm the large-opening setting decides whether they stay round."),
    ("Lattice", "smallest", "Smallest circle", 4.0, 3, 6, 0.5, "mm",
     "Diameter of the smallest openings, or their height if they are ellipses. Gaps are filled with the largest opening that fits, down to this size. A lower value makes the stand lighter."),
    ("Lattice", "shape", "Large openings", "ellipse",
     dict(ellipse="Ellipses", circle="Full circles"), None, None, "",
     "What happens when the largest circle is above about 9 mm. Ellipses are wider than tall, all in the same proportion, and print without supports because the stand is printed on its side. Full circles stay round and are stronger, but their roofs are long and may sag without supports."),
    ("Lattice", "packing", "Packing passes", 10, 0, 20, 1, "",
     "How many times the tangent circles are moved and enlarged together to fill the gaps between them. 0 leaves them where they were placed. About 10 passes are enough for nearly all to touch at least three others or the border, which makes the stand lighter. More passes help only when there are many small circles."),
    ("Lattice", "points", "Points per panel", 140, 60, 200, 1, "",
     "Random points on each of the front and rear panels. Each makes one opening, except where points fall so close together that the opening would be too small."),
    ("Lattice", "distance", "Minimum distance", 10.5, 8.5, 16, 0.1, "mm",
     "Poisson-disk radius: no two centres are closer than this, measured on the flat panel, and no further centre fits. A smaller distance gives more and smaller openings."),
    ("Lattice", "rows", "Rows", 14, 10, 16, 1, "",
     "Openings from bottom to top on the front and rear panels. More rows give smaller openings. Where a low or steeply curved side is too short for them all, fewer are made."),
    ("Lattice", "columns", "Columns", 10, 7, 11, 1, "",
     "Openings from left to right on each panel. More columns give narrower openings."),
    ("Lattice", "open_shelf", "Open shelf", True, None, None, None, "",
     "Cuts openings into the shelf too. The strip next to the back stays solid, so that thin books rest on it."),
    ("Lattice", "shelf_size", "Shelf openings", 100, 60, 150, 5, "%",
     "Size of the openings in the shelf compared with those of the panels. Smaller openings support thin books better."),
    ("Lattice", "open_crown", "Open crown", True, None, None, None, "",
     "Cuts openings over the curved top too. Their roofs are kept shorter than on the panels, because a roof on a curve sags more while printing."),
    ("Lattice", "zones", "Shelf and crown", "same",
     dict(same="Same pattern", grid="Staggered grid"), None, None, "",
     "Pattern of the openings in the shelf and over the crown. Same pattern continues the one of the panels over the crown to its highest line. Staggered grid gives even openings that follow Columns."),
    ("Lattice", "web", "Rib width", 1.95, 1.6, 3, 0.05, "mm",
     "Smallest amount of material left between two openings. Wider ribs are stronger and heavier."),
    ("Lattice", "sigma", "Curve smoothing", 1.65, 0.8, 2.1, 0.05, "mm",
     "How soft the corners of the openings are. Low values keep them angular, high values make them rounder and a little smaller."),
    ("Lattice", "lloyd", "Lloyd passes", 4, 0, 10, 1, "",
     "How many times the pattern is evened out. 0 leaves the centres where the pattern put them. More passes make the openings similar in size and spacing. With Poisson disk, any pass gives up the exact minimum distance."),
    ("Lattice", "seed", "Random seed", 42, 1, 999, 1, "",
     "Picks one of many variations of the pattern. The same number always gives the same openings."),
    ("Lattice", "target", "Roof target", 6.85, 5, 7.5, 0.05, "mm",
     "Longest nearly flat roof allowed in an opening while printing. Openings above it get a more pointed top. Lower values are easier to print without supports."),
    ("Finish", "rounding", "Rim rounding", 1.0, 0, 1, 0.05, "",
     "How rounded the edges of the ribs are. 0 leaves sharp edges, 1 is fully rounded."),
    ("Finish", "ramp", "Wall profile", "ribbed",
     dict(ribbed="Light with side ribs", light="Light", reference="Experiment 18", custom="Custom curve"), None, None, "",
     "How the thickness changes along the stand. Light puts the plastic where the calculation shows that the stand bends, for the least weight. Light with side ribs has thinner panels and needs side ribs of about 2.5 mm along the whole side. Experiment 18 is the earlier, thicker profile. Custom curve is the one you draw in the graph."),
    ("Finish", "curve", "Thickness curve", [], 1.2, 5, 0.05, "mm",
     "Shows the wall thickness from the front lip to the rear foot in a graph below the stand. Drag a point to change it and its neighbours, or hold Shift to move it alone. The arrow keys also choose and move a point. Changes become the custom curve, and the other wall profiles stay available. The profiles of the app never go below 1.65 mm. Side ribs come on top, and Panel thickness scales the curve."),
    ("Finish", "rib", "Side ribs", 2.5, 0, 3, 0.25, "mm",
     "Extra thickness of the two side borders. It is added behind the front panel and inside the stand, so the book still rests on a flat face. 0 leaves the borders as thick as the panels."),
    ("Finish", "rib_length", "Rib length", "full",
     dict(full="Whole side", front="Lower front"), None, None, "",
     "Where the side ribs run. Whole side goes from the lower bend over the crown to the rear foot and makes the stand much stiffer for its weight. Lower front fades out on the front panel, and strengthens only the part that carries most of the load."),
    ("Finish", "wall", "Panel thickness", 100, 85, 120, 1, "%",
     "Thickness of the front and rear panels compared with the chosen wall profile. Thicker panels are stiffer, heavier and slower to print."),
    ("Finish", "logo", "Logo", True, None, None, None, "",
     "The Officina Falesiana monogram in a second colour, on a small rise in the middle of the front lip. Without it the rise is removed too, and the stand prints in one material."),
    ("Finish", "stroke", "Ring and gap", 0.68, 0.54, 0.79, 0.01, "mm",
     "Line width of the ring around the logo and of the gap inside it. Check values near your nozzle size in the slicer."),
    ("Finish", "depth", "Inlay depth", 0.8, 0.4, 1, 0.05, "mm",
     "How deep the second colour goes into the lip. Deeper gives a more solid colour and uses more of the second material."),
]  # fmt: skip
# Values of a custom curve, which other wall profiles leave empty.
CURVE_POINTS = 33
DEFAULT = {key: d for _, key, _, d, *_ in CONTROLS}
# Experiment 18, the reference of the profile and of older project files.
REFERENCE = dict(
    DEFAULT,
    height=183.0,
    open_shelf=False,
    open_crown=False,
    zones="grid",
    ramp="reference",
    rib=0.0,
    packing=0,
)
# Straight length of the back in experiment 18.
BACK = 173.21600305701176


def crown_rise(lean):
    """Height of the crown at the reference back length, up to a constant."""
    a = math.radians(lean)
    return BACK * math.cos(a) - 12 * math.sin(a)


def back_length(p):
    change = p["height"] - REFERENCE["height"]
    change -= crown_rise(p["lean"]) - crown_rise(REFERENCE["lean"])
    return BACK + change / math.cos(math.radians(p["lean"]))


# Lattice controls that have no effect on every pattern, by pattern.
PATTERN_KEYS = dict(
    grid=["rows", "columns", "sigma", "lloyd", "seed"],
    diamond=["square", "sigma", "zones"],
    random=["points", "sigma", "lloyd", "seed", "zones"],
    poisson=["distance", "sigma", "lloyd", "seed", "zones"],
    circles=["largest", "smallest", "shape", "packing", "seed", "zones"],
)


def openings(p):
    """Openings asked for, or None where the design itself decides."""
    if p["open_shelf"] or p["open_crown"]:
        return None
    return dict(grid=2 * p["rows"] * p["columns"], random=2 * p["points"]).get(
        p["pattern"]
    )


def long_roofs(p):
    """Whether full circles are so large that their roofs exceed the 8 mm limit."""
    round_ = p["pattern"] == "circles" and p["shape"] == "circle"
    return round_ and p["largest"] * math.sqrt(0.5) > 8


def has_logo(p):
    return p["front"] and p["logo"]


def maximum(p, hi):
    return hi(p) if callable(hi) else hi


def validate(p):
    if not isinstance(p, dict) or p.keys() != DEFAULT.keys():
        raise ValueError("Missing or unknown design parameters")
    for _, k, title, d, lo, hi, _, unit, _ in CONTROLS:
        x = p[k]
        if type(d) is bool:
            if type(x) is not bool:
                raise ValueError(f"{title} must be on or off")
            continue
        if type(d) is str:
            if type(x) is not str or x not in lo:
                raise ValueError(f"{title} must be one of {', '.join(lo)}")
            continue
        if type(d) is list:
            count = CURVE_POINTS if p["ramp"] == "custom" else 0
            if type(x) is not list or len(x) != count:
                raise ValueError(f"{title} must have {count} values")
            if not all(type(v) in (int, float) and lo <= v <= hi for v in x):
                raise ValueError(f"{title} must be between {lo} and {hi} {unit}")
            continue
        hi = maximum(p, hi)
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
        json.dumps(dict(bookstand=10, design=validate(p)), indent=2) + "\n"
    )


def load(path):
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or data.get("bookstand") not in range(1, 11):
        raise ValueError("Unsupported BookStand project")
    p = data.get("design")
    if data["bookstand"] == 1 and isinstance(p, dict):
        # Version 1 had a fixed back length and always a lip and a logo.
        lean = p.get("lean")
        if type(lean) is not int or not 7 <= lean <= 17:
            raise ValueError("Back tilt must be between 7 and 17")
        height = REFERENCE["height"] + crown_rise(lean)
        height -= crown_rise(REFERENCE["lean"])
        p = dict(p, height=round(height, 2), front=True, logo=True)
    # Controls that later versions added keep the stand of experiment 18.
    for version, keys in [
        (3, ("pattern", "points", "distance")),
        (4, ("square", "largest", "smallest")),
        (5, ("shape",)),
        (6, ("open_shelf", "open_crown", "ramp")),
        (7, ("packing",)),
        (8, ("shelf_size", "zones")),
        (9, ("rib", "rib_length")),
        (10, ("curve",)),
    ]:
        if data["bookstand"] < version and isinstance(p, dict):
            p = {k: REFERENCE[k] for k in keys} | p
    return validate(p)
