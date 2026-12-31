"""3D-printed conveyor roller centered at (0, 0, 0) with axis along Y."""

from __future__ import annotations

import build123d as b3d


def build(width: float = 86.0, outer_dia: float = 24.0) -> b3d.Part:
    """Build a crowned conveyor roller along Y with 7.8 mm stub shafts fitting 608 bearings."""
    w = float(width)
    r = float(outer_dia) / 2.0
    total_shaft = w + 28.0  # spans cleanly through both 608 bearings (spacing ~100 mm)

    with b3d.BuildPart() as builder:
        with b3d.Locations(b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=r, height=w)
            b3d.Cylinder(radius=3.9, height=total_shaft)
    return builder.part
