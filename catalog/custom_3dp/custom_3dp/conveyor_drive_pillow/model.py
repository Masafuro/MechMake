"""Custom 3DP 608ZZ pillow block (Z=0 rail seat, bearing axis along Y at Z=shaft_height)."""

from __future__ import annotations

import build123d as b3d


def build(shaft_height: float = 26.0, bearing_od_clearance: float = 0.2) -> b3d.Part:
    """Build a 3DP 608ZZ pillow block (base Z=0..7, bearing axis at Z=shaft_height)."""
    sh = float(shaft_height)
    bore_r = (22.0 + float(bearing_od_clearance)) / 2.0
    housing_r = 16.0
    thickness = 14.0  # Y = -7..+7 (bearing 7mm centered at Y = -3.5..+3.5)

    with b3d.BuildPart() as builder:
        # Base flange sitting flush on 2020 top face (X = -26..+26, Y = -7..+7, Z = 0..7)
        b3d.Box(
            52.0,
            thickness,
            7.0,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # Neck connecting flange to bearing housing
        b3d.Box(
            housing_r * 2.0,
            thickness,
            sh,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        # Cylindrical bearing boss along Y
        with b3d.Locations(b3d.Pos(0.0, 0.0, sh) * b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=housing_r, height=thickness)

        # Through shaft clearance hole (dia 14 mm for 608 inner race clearance)
        with b3d.Locations(b3d.Pos(0.0, 0.0, sh) * b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=7.0, height=thickness + 2.0, mode=b3d.Mode.SUBTRACT)

        # Centered 608ZZ bearing pocket (depth 7.2 mm around Y=0, open from -Y)
        with b3d.Locations(b3d.Pos(0.0, -3.5, sh) * b3d.Rot(-90.0, 0.0, 0.0)):
            b3d.Cylinder(
                radius=bore_r,
                height=7.2,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
                mode=b3d.Mode.SUBTRACT,
            )
        # Insertion entry from -Y side to Y = -3.5 so 608ZZ seats cleanly without collision
        with b3d.Locations(b3d.Pos(0.0, -thickness / 2.0 - 0.5, sh) * b3d.Rot(-90.0, 0.0, 0.0)):
            b3d.Cylinder(
                radius=bore_r,
                height=thickness / 2.0 - 3.0 + 0.5,
                align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
                mode=b3d.Mode.SUBTRACT,
            )

        # Two M5 mounting holes on flange ears (X = +/- 20 mm)
        for hx in (-20.0, 20.0):
            with b3d.Locations((hx, 0.0, 3.5)):
                b3d.Cylinder(radius=2.7, height=10.0, mode=b3d.Mode.SUBTRACT)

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
