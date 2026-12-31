"""Parametric 2020 corner gusset bracket (MISUMI HBLFSN5)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 28x28x18 mm corner bracket with inner corner at (0, 0, 0), X>=0, Z>=0."""
    leg = 28.0
    width = 18.0
    thick = 4.5
    rib = 3.0

    # Base L-shape in X-Z plane extruded symmetrically in Y (-9..+9)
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

        # Left and right triangular gusset ribs
        for y_sign in (-1.0, 1.0):
            y_pos = y_sign * (width / 2.0 - rib / 2.0)
            with b3d.BuildSketch(b3d.Plane.XZ.offset(y_pos)):
                b3d.Polygon((thick, thick), (leg - 2.0, thick), (thick, leg - 2.0), align=None)
            b3d.extrude(amount=rib / 2.0, both=True)

        # M5 mounting through-holes on both legs
        with b3d.Locations((16.0, 0.0, 0.0)):
            b3d.Cylinder(radius=2.75, height=thick * 2.5, mode=b3d.Mode.SUBTRACT)
        with b3d.Locations(b3d.Pos(0.0, 0.0, 16.0) * b3d.Rot(0.0, 90.0, 0.0)):
            b3d.Cylinder(radius=2.75, height=thick * 2.5, mode=b3d.Mode.SUBTRACT)

    return builder.part
