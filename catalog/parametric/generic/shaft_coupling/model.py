"""Parametric flexible shaft coupling (bore1 at Z=0, bore2 at Z=length_mm)."""

from __future__ import annotations

import build123d as b3d


def build(
    bore1_mm: float = 5.0,
    bore2_mm: float = 8.0,
    outer_dia_mm: float = 19.0,
    length_mm: float = 25.0,
) -> b3d.Part:
    """Build a flexible aluminum coupling spanning Z = 0..length_mm."""
    r1 = float(bore1_mm) / 2.0
    r2 = float(bore2_mm) / 2.0
    outer_r = float(outer_dia_mm) / 2.0
    length = float(length_mm)
    half = length / 2.0

    with b3d.BuildPart() as builder:
        b3d.Cylinder(
            radius=outer_r,
            height=length,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # Bore 1 (motor side: Z = 0..half)
        b3d.Cylinder(
            radius=r1,
            height=half + 0.5,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            mode=b3d.Mode.SUBTRACT,
        )
        # Bore 2 (drive shaft side: Z = half..length)
        with b3d.Locations((0.0, 0.0, half - 0.5)):
            b3d.Cylinder(
                radius=r2,
                height=half + 1.5,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
                mode=b3d.Mode.SUBTRACT,
            )
        # Visual flexure relief grooves at mid-body
        for gz in (half - 2.5, half + 2.5):
            with b3d.Locations((0.0, 0.0, gz)):
                b3d.Box(outer_r * 2.2, outer_r * 0.9, 1.0, mode=b3d.Mode.SUBTRACT)

    part = builder.part
    b3d.RigidJoint(
        label="shaft1_end",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="shaft2_end",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, length), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="center",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, half), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
