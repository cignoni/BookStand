"""Folded centreline and thickness profile derived from experiments 07 and 13."""

import numpy as np
from scipy.interpolate import PchipInterpolator
from types import SimpleNamespace
from .project import back_length

# Least weight for the movement and stress limits in doc/FEM.md, with openings in
# the shelf and crown. Position on the sheet of experiment 18 and thickness in mm.
# The lip before the first position is that of experiment 18.
LIGHT = np.array([
    (18, 1.65),
    (30, 1.67),
    (44, 2.39),
    (57.9, 2.55),
    (65.7, 3.36),
    (78, 3.96),
    (91.5, 4.14),
    (104.9, 3.52),
    (118.4, 3.06),
    (131.8, 2.48),
    (145.3, 2.03),
    (158.7, 1.77),
    (172.2, 1.94),
    (185.6, 2.28),
    (199.1, 2.51),
    (212.5, 2.93),
    (226, 3.05),
    (238.9, 3.51),
    (248.9, 3.01),
    (258.8, 2.51),
    (272, 2.14),
    (286.6, 2.08),
    (301.2, 2),
    (315.8, 1.99),
    (330.4, 1.83),
    (345, 1.81),
    (359.6, 1.65),
    (374.2, 1.65),
    (388.8, 1.65),
    (403.4, 1.65),
    (418, 1.65),
    (434.51, 2.4),
])  # fmt: skip

# With side ribs the panels keep this share of the light profile, but at least 1.65 mm.
# The full thickness remains at the lower bend and the rear foot, and more at the crown.
RIBBED = np.array([
    (73.7, 1),
    (87.7, 0.6),
    (190, 0.6),
    (215, 0.72),
    (245, 0.72),
    (270, 0.6),
    (418, 0.6),
    (434.51, 1),
])  # fmt: skip
# Positions of a custom curve, in the coordinates of LIGHT. They follow the bends of
# the profiles above, to start from any of them. The ends are fixed.
CURVE = np.array([
    18, 30, 44, 57.9, 65.7, 73.7, 80.5, 87.7, 96, 104.9, 118.4, 131.8,
    145.3, 158.7, 172.2, 185.6, 199.1, 212.5, 226, 238.9, 248.9, 258.8,
    272, 286.6, 301.2, 315.8, 330.4, 345, 359.6, 374.2, 388.8, 403.4,
    418, 428, 434.51,
])  # fmt: skip

# Width of a side rib at full height, and of its slope per mm of height. The slope
# stays under 45° in the sideways print, and openings that cut it keep short roofs.
RIB_WIDTH, RIB_SLOPE = 1.5, 2.7
# Widest slope, in mm. Under a deep crown the ribs get lower instead.
RIB_REACH = 20


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def profile(p):
    lean, shelf, width = p["lean"], p["shelf"], p["width"]
    rear = 7
    lip, bend, crown = 15, 5, 7
    front = p["front"]

    wall = 2.4

    def unit(a):
        return np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]).T

    u, n = unit(90 - lean), unit(-lean)
    C = np.array([shelf - bend, bend + wall / 2])
    # Without a lip the flat shelf reaches the same depth and starts the sheet.
    flat = shelf - (2 * bend if front else bend)
    L = C - flat * n
    A = L - bend * n + (lip - bend) * u if front else L
    B = C + bend * n
    T = B + back_length(p) * u
    crown_center = T + crown * n
    D = crown_center + crown * unit(rear)
    F = D + (D[1] - wall / 2) / np.cos(np.radians(rear)) * unit(rear - 90)
    length = np.linalg.norm
    breaks = np.cumsum(
        [
            0,
            (lip - bend) * front,
            np.pi * bend / 2 * front,
            flat,
            np.pi * bend / 2,
            length(T - B),
            np.radians(180 - lean - rear) * crown,
            length(F - D),
        ]
    )

    def curve(s):
        k = np.clip(np.searchsorted(breaks, s, side="right") - 1, 0 if front else 2, 6)
        d = s - breaks[k]
        return np.stack(
            [
                A - d[:, None] * u,
                L + bend * unit(180 - lean + np.degrees(d / bend)),
                L - bend * u + d[:, None] * n,
                C + bend * unit(270 - lean + np.degrees(d / bend)),
                B + d[:, None] * u,
                crown_center + crown * unit(180 - lean - np.degrees(d / crown)),
                D + d[:, None] * unit(rear - 90),
            ]
        )[k, np.arange(len(s))]

    heel, low, high, leg, tail = 3.35, 3.75, 3.1, 2.9, 1.65

    # Map the resized panels to the reference thickness ramp.
    used = slice(None) if front else [0, 3, 4, 5, 6, 7]
    reference = np.array(
        [
            0,
            10,
            17.85398163,
            57.85398163,
            65.70796327,
            238.92396632,
            258.83817309,
            434.5013095,
        ]
    )[used]

    def thickness(s):
        original = s
        s = np.interp(s, breaks[used], reference)
        knots = [
            0,
            12,
            30,
            44,
            55,
            59,
            66,
            79,
            107,
            137,
            156,
            182,
            222,
            239,
            259,
            282,
            308,
            346,
            390,
            423,
            434.51,
        ]
        values = [
            2.4,
            1.65,
            1.65,
            2.1,
            2.4,
            2.4,
            heel,
            low,
            low,
            2.45,
            high - 0.25,
            high,
            high,
            2.85,
            leg,
            leg,
            leg - 0.1,
            leg - 0.4,
            tail,
            tail,
            2.4,
        ]
        i = np.clip(np.searchsorted(knots, s) - 1, 0, len(knots) - 2)
        a = np.array(knots)
        v = np.array(values)
        t = (s - a[i]) / (a[i + 1] - a[i])
        base = v[i] + (v[i + 1] - v[i]) * t * t * (3 - 2 * t)
        if p["ramp"] != "reference":
            x, y = LIGHT.T
            if p["ramp"] == "custom":
                # The ends stay, for the logo and the rounded edge of the foot.
                x, y = CURVE, np.r_[y[0], p["curve"], y[-1]]
            light = PchipInterpolator(x, y)
            base = np.where(s < LIGHT[0, 0], base, light(np.maximum(s, LIGHT[0, 0])))
        if p["ramp"] == "ribbed":
            base = np.maximum(base * np.interp(s, *RIBBED.T), np.minimum(base, 1.65))
        factor = np.interp(
            original,
            [breaks[4], breaks[4] + 12, breaks[-1] - 12, breaks[-1]],
            [1, p["wall"] / 100, p["wall"] / 100, 1],
        )
        return base * factor

    def rib(s, z):
        """Extra thickness of the side borders, all on the face away from the book."""
        if not p["rib"]:
            return np.zeros_like(s)
        # Start behind the line where the lower bend touches the table.
        start = breaks[3] + bend * np.radians(lean + 25)
        along = smooth((s - start) / (breaks[4] + 1 - start))
        if p["rib_length"] == "full":
            along = along * smooth((breaks[7] - 5 - s) / 35)
        else:
            along = along * smooth(1 - (s - breaks[4]) / (0.6 * length(T - B)))
        # The crown already leans over in the print, so the slope there is gentler.
        away = np.maximum(np.maximum(breaks[5] - s, s - breaks[6]), 0)
        tilt = steep * smooth(1 - away / 20)
        room = (1 - tilt) / RIB_SLOPE
        ramp = np.minimum(p["rib"] / room, RIB_REACH)
        inside = np.minimum(z, width - z) - RIB_WIDTH
        return ramp * room * along * smooth(1 - inside / ramp)

    # Lowering the crown slides the tangent points along both panels.
    back = unit(90 + rear)
    bisector = -(u + back)
    bisector /= np.linalg.norm(bisector)
    growth = bisector @ n
    # Spread a deep drop over more of the panels, so that they never fold.
    slide = (bisector @ u) / (-bisector[1] - growth)
    blend = min(max(78, -slide * p["drop"] / 0.45), length(T - B), length(F - D))

    model = SimpleNamespace(
        back=back,
        bisector=bisector,
        growth=growth,
        slide=slide,
        blend=blend,
        width=width,
        unit=unit,
        rear=rear,
        breaks=breaks,
        u=u,
        n=n,
        A=A,
        T=T,
        crown=crown,
        crown_center=crown_center,
        D=D,
        lip=lip,
        bend=bend,
        curve=curve,
        t=thickness,
        knots=np.interp(CURVE[1:-1], reference, breaks[used]),
        rib=rib,
        p=p,
    )
    # Slope of the crown at the two sides.
    steep = -np.diff(sag(model, np.array([0, 0.1]), p["drop"]))[0] / 0.1
    return model


def sampled(p):
    """Values of the custom curve that keeps the thickness a design has now."""
    if p["ramp"] == "custom":
        return p["curve"]
    model = profile(dict(p, wall=100))
    return model.t(model.knots).round(3).tolist()


def sag(model, z, drop):
    """Circular arc across the stand. Straight flanks keep deep arcs printable."""
    if drop == 0:
        return np.zeros_like(z)
    half = model.width / 2
    slope = 0.92  # Just under 45° in the sideways print.
    if 2 * half * drop <= slope * (half**2 - drop**2):
        radius = (half**2 + drop**2) / (2 * drop)
        return radius - np.sqrt(radius**2 - (z - half) ** 2)
    radius = (slope * half - drop) / (np.sqrt(1 + slope**2) - 1)
    least = 0.4 * half
    if radius < least:
        # The drop is too deep for this width, so the flanks must be steeper.
        radius = least
        k = drop - least
        slope = (
            (k + np.sqrt(k**2 - (half**2 - least**2) * (k**2 - least**2) / half**2))
            * half
            / (half**2 - least**2)
        )
    x = abs(z - half)
    edge = radius * slope / np.sqrt(1 + slope**2)
    arc = radius - np.sqrt(radius**2 - np.minimum(x, edge) ** 2)
    return arc + slope * np.maximum(x - edge, 0)


def crown_radius(model, z):
    """Centreline radius of the finished crown at positions z across the stand."""
    lowered = sag(model, z, model.p["drop"]) / (-model.bisector[1] - model.growth)
    return model.crown + model.growth * lowered


def sculpt(model, v):
    CROWN_DROP, LIP_DROP = model.p["drop"], model.p["lip"]
    xy = v[:, :2].astype(float)
    z = np.clip(v[:, 2].astype(float), 0, model.width)
    if model.p["front"]:
        assert 0 <= LIP_DROP < model.lip - model.bend
        # Compress only the straight shank and translate its small rounded cap.
        h = (xy - model.A) @ model.u
        lip = (xy - model.A) @ model.n < 3
        shift = sag(model, z, LIP_DROP) * np.clip(
            1 + h / (model.lip - model.bend), 0, 1
        )
        xy[lip] -= shift[lip, None] * model.u
    # Lower the tangent top arc and increase its radius so both bearing
    # planes remain unchanged. Its centre travels along the angle bisector.
    back, bisector, growth = model.back, model.bisector, model.growth
    dist = sag(model, z, CROWN_DROP) / (-bisector[1] - growth)
    offset = xy - model.crown_center
    top = ((offset @ model.u) >= 0) & ((offset @ back) >= 0)
    # The lip and shelf also lie in front of the crown but must not move.
    active = top | ((xy - model.T) @ model.n > -4)
    front = (offset @ (model.n + model.unit(model.rear))) < 0
    for tangent, at, mask in [(model.u, model.T, front), (back, model.D, ~front)]:
        side = active & ~top & mask
        s = (xy[side] - at) @ tangent
        ratio = np.clip(1 + s / model.blend, 0, 1)
        xy[side] += tangent * (dist[side] * ratio * (bisector @ tangent))[:, None]
    radial = offset[top] / np.linalg.norm(offset[top], axis=1)[:, None]
    xy[top] += dist[top, None] * (bisector + growth * radial)
    return np.c_[xy, z].astype("f4")
