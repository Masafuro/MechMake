"""Parametric 4040 heavy-duty corner gusset bracket (MISUMI HBLFSN8)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 38x38x36 mm 4040 corner bracket with inner corner at (0, 0, 0), X>=0, Z>=0."""
    leg = 38.0
    width = 36.0
    thick = 7.0
    rib = 5.0

    l_pts = [
        (0.0, 0.0),
        (leg, 0.0),
        (leg, thick),
        (thick, thick),
        (thick, leg),
        (0.0, leg),
    ]
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.XZ):
            b3d.Polygon(*l_pts, align=None)
        b3d.extrude(amount=width / 2.0, both=True)

        for y_sign in (-1.0, 1.0):
            y_pos = y_sign * (width / 2.0 - rib / 2.0)
            with b3d.BuildSketch(b3d.Plane.XZ.offset(y_pos)):
                b3d.Polygon((thick, thick), (leg - 3.0, thick), (thick, leg - 3.0), align=None)
            b3d.extrude(amount=rib / 2.0, both=True)

    return builder.part
