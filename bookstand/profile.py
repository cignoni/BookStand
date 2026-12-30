"""Folded centreline and thickness profile derived from experiments 07 and 13."""

import numpy as np
from types import SimpleNamespace


def profile(p):
    lean, shelf, width = p["lean"], p["shelf"], p["width"]
    rear, back_length = 7, 173.21600305701176
    lip, bend, crown = 15, 5, 7

    wall = 2.4

    def unit(a):
        return np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]).T

    u, n = unit(90 - lean), unit(-lean)
    C = np.array([shelf - bend, bend + wall / 2])
    L = C - (shelf - 2 * bend) * n
    A = L - bend * n + (lip - bend) * u
    B = C + bend * n
    T = B + back_length * u
    crown_center = T + crown * n
    D = crown_center + crown * unit(rear)
    F = D + (D[1] - wall / 2) / np.cos(np.radians(rear)) * unit(rear - 90)
    length = np.linalg.norm
    breaks = np.cumsum(
        [
            0,
            lip - bend,
            np.pi * bend / 2,
            shelf - 2 * bend,
            np.pi * bend / 2,
            length(T - B),
            np.radians(180 - lean - rear) * crown,
            length(F - D),
        ]
    )

    def curve(s):
        k = np.clip(np.searchsorted(breaks, s, side="right") - 1, 0, 6)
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

    def thickness(s):
        # Map the resized panels to the reference thickness ramp.
        original = s
        s = np.interp(
            s,
            breaks,
            [
                0,
                10,
                17.85398163,
                57.85398163,
                65.70796327,
                238.92396632,
                258.83817309,
                434.5013095,
            ],
        )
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
        factor = np.interp(
            original,
            [breaks[4], breaks[4] + 12, breaks[-1] - 12, breaks[-1]],
            [1, p["wall"] / 100, p["wall"] / 100, 1],
        )
        return base * factor

    return SimpleNamespace(
        width=width,
        unit=unit,
        rear=rear,
        breaks=breaks,
        u=u,
        n=n,
        A=A,
        T=T,
        crown_center=crown_center,
        D=D,
        lip=lip,
        bend=bend,
        curve=curve,
        t=thickness,
        p=p,
    )


# Width of the loaded areas across the stand, centred, in mm.
CONTACT_WIDTH = 130


def contacts(model):
    """Developed start, end and outward normal of the loaded shelf and back areas."""
    b = model.breaks
    return [(b[3] - 20, b[3], model.u), (b[4] + 75, b[4] + 155, -model.n)]


def sag(model, z, drop):
    if drop == 0:
        return np.zeros_like(z)
    half = model.width / 2
    radius = (half**2 + drop**2) / (2 * drop)
    return radius - np.sqrt(radius**2 - (z - half) ** 2)


def sculpt(model, v):
    CROWN_DROP, LIP_DROP = model.p["drop"], model.p["lip"]
    assert 0 <= LIP_DROP < model.lip - model.bend and 0 <= CROWN_DROP <= 28
    xy = v[:, :2].astype(float)
    z = np.clip(v[:, 2].astype(float), 0, model.width)
    # Compress only the straight shank and translate its small rounded cap.
    h = (xy - model.A) @ model.u
    lip = (xy - model.A) @ model.n < 3
    shift = sag(model, z, LIP_DROP) * np.clip(1 + h / (model.lip - model.bend), 0, 1)
    xy[lip] -= shift[lip, None] * model.u
    # Lower the tangent top arc and increase its radius so both bearing
    # planes remain unchanged. Its centre travels along the angle bisector.
    back = model.unit(90 + model.rear)
    bisector = -(model.u + back)
    bisector /= np.linalg.norm(bisector)
    growth = bisector @ model.n
    dist = sag(model, z, CROWN_DROP) / (-bisector[1] - growth)
    offset = xy - model.crown_center
    top = ((offset @ model.u) >= 0) & ((offset @ back) >= 0)
    active = top | (xy[:, 1] > min(model.T[1], model.D[1]) - 80)
    front = (offset @ (model.n + model.unit(model.rear))) < 0
    for tangent, at, mask in [(model.u, model.T, front), (back, model.D, ~front)]:
        side = active & ~top & mask
        s = (xy[side] - at) @ tangent
        ratio = np.clip(1 + s / 78, 0, 1)
        xy[side] += tangent * (dist[side] * ratio * (bisector @ tangent))[:, None]
    radial = offset[top] / np.linalg.norm(offset[top], axis=1)[:, None]
    xy[top] += dist[top, None] * (bisector + growth * radial)
    return np.c_[xy, z].astype("f4")
