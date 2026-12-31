"""Parametric anti-vibration rubber foot (floor at Z=0, mounting face at Z=height_mm)."""

from __future__ import annotations

import build123d as b3d


def build(diameter_mm: float = 20.0, height_mm: float = 10.0) -> b3d.Part:
    """Build a tapered rubber foot spanning Z = 0..height_mm with recessed M5 bolt bore."""
    top_r = float(diameter_mm) / 2.0
    bot_r = top_r * 0.85
    h = float(height_mm)

    with b3d.BuildPart() as builder:
        b3d.Cone(
            bottom_radius=bot_r,
            top_radius=top_r,
            height=h,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # M5 through hole + underside counterbore for screw head
        b3d.Cylinder(
            radius=2.6,
            height=h + 2.0,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            mode=b3d.Mode.SUBTRACT,
        )
        b3d.Cylinder(
            radius=4.8,
            height=h * 0.55,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            mode=b3d.Mode.SUBTRACT,
        )

    part = builder.part
    b3d.RigidJoint(
        label="floor",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, -1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="top_mount",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, h), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
