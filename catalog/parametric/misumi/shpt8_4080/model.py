"""Parametric 6mm CNC aluminum sandwich gusset plate for 4080 sim-rig uprights."""

from __future__ import annotations

import build123d as b3d


def build(width: float = 160.0, height: float = 160.0, thickness: float = 6.0) -> b3d.Part:
    """Build a T/inverted-T gusset plate in X=0..thickness, Y=-width/2..+width/2, Z=0..height."""
    w = float(width)
    h = float(height)
    t = float(thickness)

    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.YZ):
            # Bottom 80mm horizontal band (4080 base) + centered 80mm vertical neck
            pts = [
                (-w / 2.0, 0.0),
                (w / 2.0, 0.0),
                (w / 2.0, 80.0),
                (40.0, h),
                (-40.0, h),
                (-w / 2.0, 80.0),
            ]
            with b3d.BuildLine():
                b3d.Polyline(*pts, close=True)
            b3d.make_face()
        b3d.extrude(amount=t)

        # Six M8 clearance holes (4 on base rail + 2 on vertical upright)
        for hy, hz in (
            (-60.0, 20.0),
            (-60.0, 60.0),
            (60.0, 20.0),
            (60.0, 60.0),
            (-20.0, h - 30.0),
            (20.0, h - 30.0),
        ):
            with b3d.Locations(b3d.Pos(t / 2.0, hy, hz) * b3d.Rot(0.0, 90.0, 0.0)):
                b3d.Cylinder(radius=4.3, height=t + 2.0, mode=b3d.Mode.SUBTRACT)

    return builder.part
