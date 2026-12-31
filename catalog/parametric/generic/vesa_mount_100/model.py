"""Parametric VESA 100x100 to 4040 aluminum mounting plate (Z = 0..6 mm)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 120x120x6 mm VESA 100x100 mounting plate (4040 side Z=0, monitor side Z=6)."""
    with b3d.BuildPart() as builder:
        b3d.Box(
            120.0,
            120.0,
            6.0,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # VESA 100x100 M4 holes (+/-50 mm)
        for dx in (-50.0, 50.0):
            for dy in (-50.0, 50.0):
                with b3d.Locations((dx, dy, 3.0)):
                    b3d.Cylinder(radius=2.3, height=10.0, mode=b3d.Mode.SUBTRACT)
        # Two center M8 mounting holes for 4040 slot
        for dx in (-25.0, 25.0):
            with b3d.Locations((dx, 0.0, 3.0)):
                b3d.Cylinder(radius=4.3, height=10.0, mode=b3d.Mode.SUBTRACT)

    part = builder.part
    b3d.RigidJoint(
        label="rail_back",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="vesa_face",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 6.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
