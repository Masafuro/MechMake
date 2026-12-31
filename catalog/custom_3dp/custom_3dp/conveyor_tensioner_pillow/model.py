"""Custom 3DP slotted belt-tensioner 608ZZ pillow block (Z=0 rail seat, +/-10mm slide slots)."""

from __future__ import annotations

import build123d as b3d


def build(
    shaft_height: float = 26.0,
    slot_travel_mm: float = 20.0,
    bearing_od_clearance: float = 0.2,
) -> b3d.Part:
    """Build a slotted tensioner 608ZZ pillow block with M5 tensioning boss along +X."""
    sh = float(shaft_height)
    travel = float(slot_travel_mm)
    bore_r = (22.0 + float(bearing_od_clearance)) / 2.0
    housing_r = 16.0
    thickness = 14.0
    base_len = 54.0 + travel  # extra length for +/-10mm clamping slots

    with b3d.BuildPart() as builder:
        # Extended slotted base flange on 2020 top face
        b3d.Box(
            base_len,
            thickness,
            7.0,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # Neck + tensioner boss on +X side
        b3d.Box(
            housing_r * 2.0,
            thickness,
            sh,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        with b3d.Locations(b3d.Pos(0.0, 0.0, sh) * b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=housing_r, height=thickness)

        # Through shaft clearance hole (dia 14 mm)
        with b3d.Locations(b3d.Pos(0.0, 0.0, sh) * b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=7.0, height=thickness + 2.0, mode=b3d.Mode.SUBTRACT)

        # 608ZZ pocket (Y = -3.5..+3.7, inserted from -Y)
        with b3d.Locations(b3d.Pos(0.0, -thickness / 2.0 - 0.5, sh) * b3d.Rot(-90.0, 0.0, 0.0)):
            b3d.Cylinder(
                radius=bore_r,
                height=thickness / 2.0 + 3.7 + 0.5,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
                mode=b3d.Mode.SUBTRACT,
            )

        # Two elongated M5 adjustment slots on -X and +X base ears
        slot_offset = housing_r + 4.0 + travel * 0.5
        for side in (-1.0, 1.0):
            with b3d.BuildSketch(b3d.Plane.XY):
                with b3d.Locations((side * slot_offset, 0.0)):
                    b3d.SlotOverall(width=travel * 0.7 + 5.5, height=5.5)
            b3d.extrude(amount=10.0, mode=b3d.Mode.SUBTRACT)

        # Horizontal M5 tensioning bolt bore entering from +X face at Z=13mm
        with b3d.Locations(b3d.Pos(housing_r, 0.0, 13.0) * b3d.Rot(0.0, 90.0, 0.0)):
            b3d.Cylinder(radius=2.7, height=14.0, mode=b3d.Mode.SUBTRACT)

    part = builder.part
    b3d.RigidJoint(
        label="rail_mount",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="bearing_seat",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, -3.5, sh), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0)
        ).location,
    )
    return part
