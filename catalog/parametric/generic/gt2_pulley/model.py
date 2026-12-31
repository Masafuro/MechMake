"""Parametric GT2 (2mm pitch) aluminum timing pulley (boss at Z=0, belt centered on belt_center)."""

from __future__ import annotations

import math

import build123d as b3d


def build(
    teeth: int = 20,
    bore_mm: float = 5.0,
    belt_width_mm: float = 6.0,
) -> b3d.Part:
    """Build a GT2 timing pulley spanning Z=0..total_h (boss at bottom, dual flanges)."""
    teeth = int(teeth)
    bore_r = float(bore_mm) / 2.0
    belt_w = float(belt_width_mm)

    # Standard 2GT pitch diameter = (2.0 * teeth) / pi; outer toothed radius slightly smaller
    pitch_dia = (2.0 * teeth) / math.pi
    drum_r = max(bore_r + 2.0, (pitch_dia - 0.508) / 2.0)
    flange_r = drum_r + 2.0
    boss_r = min(drum_r + 1.5, max(bore_r + 3.5, drum_r * 0.75))

    boss_h = 6.0
    flange_t = 1.2
    belt_slot_w = belt_w + 1.0
    belt_center_z = boss_h + flange_t + belt_slot_w / 2.0
    total_h = boss_h + flange_t + belt_slot_w + flange_t

    with b3d.BuildPart() as builder:
        # Mounting boss (Z = 0..boss_h)
        b3d.Cylinder(
            radius=boss_r,
            height=boss_h,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # Bottom flange
        with b3d.Locations((0.0, 0.0, boss_h)):
            b3d.Cylinder(
                radius=flange_r,
                height=flange_t,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            )
        # Toothed belt drum (clean smooth envelope at outer tooth diameter for fast B-rep)
        with b3d.Locations((0.0, 0.0, boss_h + flange_t)):
            b3d.Cylinder(
                radius=drum_r,
                height=belt_slot_w,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            )
        # Top flange
        with b3d.Locations((0.0, 0.0, boss_h + flange_t + belt_slot_w)):
            b3d.Cylinder(
                radius=flange_r,
                height=flange_t,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            )
        # Center shaft bore through full height
        b3d.Cylinder(
            radius=bore_r,
            height=total_h + 2.0,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            mode=b3d.Mode.SUBTRACT,
        )

    part = builder.part
    b3d.RigidJoint(
        label="bore_min",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="belt_center",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, belt_center_z), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="bore_max",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, total_h), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
