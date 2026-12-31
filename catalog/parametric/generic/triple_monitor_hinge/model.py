"""Parametric 4040 triple-monitor pivot hinge block (40x40x40mm knuckle centered on origin)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a compact 40x40x40mm aluminum hinge knuckle centered on X=0, Y=0, Z=0."""
    with b3d.BuildPart() as builder:
        b3d.Box(38.0, 38.0, 38.0)
        b3d.Cylinder(radius=10.0, height=44.0)
        b3d.Cylinder(radius=4.3, height=46.0, mode=b3d.Mode.SUBTRACT)
    return builder.part
