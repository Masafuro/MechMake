"""Parametric 2020 aluminum extrusion protective end cap (MISUMI HFC5-2020)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 20x20x2.5 mm chamfered ABS end cap seated on Z = 0..2.5 mm."""
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.XY):
            b3d.Rectangle(20.0, 20.0)
            b3d.chamfer(builder.vertices(), length=1.2)
        b3d.extrude(amount=2.5)
    return builder.part
