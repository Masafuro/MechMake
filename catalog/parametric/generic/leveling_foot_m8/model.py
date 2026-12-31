"""Parametric heavy-duty M8 anti-vibration leveling foot (floor Z=0, rail seat Z=height_mm)."""

from __future__ import annotations

import build123d as b3d


def build(diameter_mm: float = 40.0, height_mm: float = 30.0) -> b3d.Part:
    """Build a rubber-pad + steel-stem M8 leveling foot spanning Z = 0..height_mm."""
    pad_r = float(diameter_mm) / 2.0
    h = float(height_mm)
    pad_h = min(14.0, h * 0.5)
    stem_h = max(4.0, h - pad_h)

    with b3d.BuildPart() as builder:
        # Rubber anti-vibration base pad (Z = 0..pad_h)
        b3d.Cylinder(
            radius=pad_r,
            height=pad_h,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # Steel M8 hex collar + stem (Z = pad_h..h)
        with b3d.Locations((0.0, 0.0, pad_h)):
            b3d.Cylinder(
                radius=6.0,
                height=stem_h,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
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
