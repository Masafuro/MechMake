"""Parametric set-screw shaft collar (Z = 0..width_mm)."""

from __future__ import annotations

import build123d as b3d


def build(
    bore_mm: float = 8.0,
    outer_dia_mm: float = 16.0,
    width_mm: float = 8.0,
) -> b3d.Part:
    """Build a shaft collar spanning Z = 0..width_mm centered on the Z axis."""
    bore_r = float(bore_mm) / 2.0
    outer_r = float(outer_dia_mm) / 2.0
    width = float(width_mm)

    with b3d.BuildPart() as builder:
        b3d.Cylinder(
            radius=outer_r,
            height=width,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        b3d.Cylinder(
            radius=bore_r,
            height=width + 2.0,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            mode=b3d.Mode.SUBTRACT,
        )
        # Radial M3 set-screw tap hole at mid-width along +X
        with b3d.Locations(b3d.Pos(outer_r * 0.5, 0.0, width / 2.0) * b3d.Rot(0.0, 90.0, 0.0)):
            b3d.Cylinder(radius=1.5, height=outer_r, mode=b3d.Mode.SUBTRACT)

    part = builder.part
    b3d.RigidJoint(
        label="face_min",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="face_max",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, width), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
