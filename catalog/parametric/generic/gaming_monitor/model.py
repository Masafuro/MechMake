"""Reference 27-inch slim gaming monitor (VESA back at X=0, screen facing -X)."""

from __future__ import annotations

import build123d as b3d


def build(
    width_mm: float = 612.0,
    height_mm: float = 364.0,
    depth_mm: float = 24.0,
) -> b3d.Part:
    """Build a slim monitor spanning X=-depth_mm..0, centered on Y=0 and Z=0."""
    w = float(width_mm)
    h = float(height_mm)
    d = float(depth_mm)

    with b3d.BuildPart() as builder:
        # Thin outer panel chassis (X = -d..0)
        with b3d.Locations((-d / 2.0, 0.0, 0.0)):
            b3d.Box(d, w, h)
        # Recessed screen bezel pocket on front (-X) face for clean visual distinction
        with b3d.Locations((-d + 1.5, 0.0, 0.0)):
            b3d.Box(4.0, w - 16.0, h - 22.0, mode=b3d.Mode.SUBTRACT)

    part = builder.part
    b3d.RigidJoint(
        label="vesa_back",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(0.0, 1.0, 0.0), z_dir=(1.0, 0.0, 0.0)
        ).location,
    )
    return part
