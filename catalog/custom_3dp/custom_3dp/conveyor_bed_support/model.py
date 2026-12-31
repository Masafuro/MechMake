"""Custom 3DP inverted-U arch supporting the slider bed and side work-guide walls."""

from __future__ import annotations

import build123d as b3d


def build(rail_spacing: float = 116.0, bed_bottom_z: float = 37.4) -> b3d.Part:
    """Build an arch spanning Y=0 (front rail) to Y=rail_spacing (rear rail), Z=0 on rail top."""
    rs = float(rail_spacing)
    bz = float(bed_bottom_z)
    arch_w = 18.0  # X = -9..+9
    leg_t = 14.0  # Y width of each leg on 2020 rail top
    bridge_t = 6.0  # horizontal cross-bridge Z = bz-6 .. bz (clear above return belt!)

    with b3d.BuildPart() as builder:
        # Front leg on rail_front (Y = -7..+7, Z = 0..bz)
        b3d.Box(
            arch_w,
            leg_t,
            bz,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # Rear leg on rail_rear (Y = rs-7..rs+7, Z = 0..bz)
        with b3d.Locations((0.0, rs, 0.0)):
            b3d.Box(
                arch_w,
                leg_t,
                bz,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
            )
        # Horizontal bridge deck supporting slider bed (Y = -7..rs+7, Z = bz-bridge_t..bz)
        with b3d.Locations((0.0, -leg_t / 2.0, bz - bridge_t)):
            b3d.Box(
                arch_w,
                rs + leg_t,
                bridge_t,
                align=(b3d.Align.CENTER, b3d.Align.MIN, b3d.Align.MIN),
            )
        # Side guide retaining ears rising outside guide walls (Y = 7..11 and Y = rs-11..rs-7)
        for gy in (7.0, rs - 11.0):
            with b3d.Locations((0.0, gy, bz)):
                b3d.Box(
                    arch_w,
                    4.0,
                    18.0,
                    align=(b3d.Align.CENTER, b3d.Align.MIN, b3d.Align.MIN),
                )

        # M5 rail mounting holes in front and rear legs
        for ly in (0.0, rs):
            with b3d.Locations((0.0, ly, bz / 2.0)):
                b3d.Cylinder(radius=2.7, height=bz + 4.0, mode=b3d.Mode.SUBTRACT)

    part = builder.part
    b3d.RigidJoint(
        label="front_rail",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
