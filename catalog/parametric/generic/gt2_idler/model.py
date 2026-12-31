"""Parametric GT2 bearing-equipped idler pulley (Z = 0..total_h, centered on belt_center)."""

from __future__ import annotations

import math

import build123d as b3d


def build(
    teeth: int = 20,
    bore_mm: float = 5.0,
    belt_width_mm: float = 6.0,
) -> b3d.Part:
    """Build a symmetrical flanged GT2 idler pulley spanning Z = 0..total_h."""
    teeth = int(teeth)
    bore_r = float(bore_mm) / 2.0
    belt_w = float(belt_width_mm)

    pitch_dia = (2.0 * teeth) / math.pi
    drum_r = max(bore_r + 2.5, (pitch_dia - 0.508) / 2.0)
    flange_r = drum_r + 2.0
    flange_t = 1.2
    belt_slot_w = belt_w + 1.0
    total_h = flange_t * 2.0 + belt_slot_w

    with b3d.BuildPart() as builder:
        b3d.Cylinder(
            radius=flange_r,
            height=flange_t,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        with b3d.Locations((0.0, 0.0, flange_t)):
            b3d.Cylinder(
                radius=drum_r,
                height=belt_slot_w,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            )
        with b3d.Locations((0.0, 0.0, flange_t + belt_slot_w)):
            b3d.Cylinder(
                radius=flange_r,
                height=flange_t,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            )
        b3d.Cylinder(
            radius=bore_r,
            height=total_h + 2.0,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            mode=b3d.Mode.SUBTRACT,
        )

    part = builder.part
    b3d.RigidJoint(
        label="face_min",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="belt_center",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, total_h / 2.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="face_max",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, total_h), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
