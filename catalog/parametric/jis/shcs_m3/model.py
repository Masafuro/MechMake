"""Parametric JIS B 1176 M3 socket head cap screw (seating plane at Z=0)."""

from __future__ import annotations

import build123d as b3d


def build(length: float = 8.0) -> b3d.Part:
    """Build an M3 SHCS with shank Z = -length..0 and head Z = 0..3.0 mm."""
    length = float(length)
    with b3d.BuildPart() as builder:
        # Threaded shank extending downward (-Z)
        with b3d.Locations((0.0, 0.0, -length / 2.0)):
            b3d.Cylinder(radius=1.5, height=length)
        # Cylindrical head (dia 5.5 mm, height 3.0 mm) extending upward (+Z)
        with b3d.Locations((0.0, 0.0, 1.5)):
            b3d.Cylinder(radius=2.75, height=3.0)
        # 2.5 mm hex socket recess
        with b3d.BuildSketch(b3d.Plane.XY.offset(3.0)):
            b3d.RegularPolygon(radius=1.44, side_count=6)
        b3d.extrude(amount=-1.5, mode=b3d.Mode.SUBTRACT)
    return builder.part
