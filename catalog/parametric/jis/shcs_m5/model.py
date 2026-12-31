"""Parametric JIS B 1176 M5 socket head cap screw."""

from __future__ import annotations

import build123d as b3d


def build(length: float = 10.0) -> b3d.Part:
    """Build an M5 SHCS with under-head seat at Z=0, head Z=0..5, shank Z=-length..0."""
    length = float(length)
    with b3d.BuildPart() as builder:
        # Head (Z = 0..5)
        with b3d.Locations((0.0, 0.0, 2.5)):
            b3d.Cylinder(radius=4.25, height=5.0)
        # Shank (Z = -length..0)
        with b3d.Locations((0.0, 0.0, -length / 2.0)):
            b3d.Cylinder(radius=2.5, height=length)
        # 4 mm hex socket recess in head
        with b3d.BuildSketch(b3d.Plane.XY.offset(5.0)):
            b3d.RegularPolygon(radius=2.31, side_count=6)
        b3d.extrude(amount=-2.8, mode=b3d.Mode.SUBTRACT)
    return builder.part
