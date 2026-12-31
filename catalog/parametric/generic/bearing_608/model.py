"""Parametric 608ZZ deep groove ball bearing (ID 8, OD 22, width 7 mm)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 608ZZ bearing with axis along +Z and faces at Z = 0..7."""
    with b3d.BuildPart() as builder:
        with b3d.Locations((0.0, 0.0, 3.5)):
            b3d.Cylinder(radius=11.0, height=7.0)
            b3d.Cylinder(radius=4.0, height=8.0, mode=b3d.Mode.SUBTRACT)
        # Subtle shield recesses on both sides (OD 19, ID 11, depth 0.5)
        for z_face, depth in ((0.0, 0.5), (7.0, -0.5)):
            with b3d.BuildSketch(b3d.Plane.XY.offset(z_face)):
                b3d.Circle(radius=9.5)
                b3d.Circle(radius=5.5, mode=b3d.Mode.SUBTRACT)
            b3d.extrude(amount=depth, mode=b3d.Mode.SUBTRACT)
    return builder.part
