"""Parametric 4040 aluminum extrusion protective end cap (MISUMI HFC8-4040)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 40x40x3 mm chamfered ABS end cap seated on Z = 0..3 mm."""
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.XY):
            b3d.Rectangle(40.0, 40.0)
            b3d.chamfer(builder.vertices(), length=1.5)
        b3d.extrude(amount=3.0)
    return builder.part
