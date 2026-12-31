"""Custom 3DP side NEMA-17 bracket anchoring to 2020 front face (Y=0) and rail top (Z=0)."""

from __future__ import annotations

import build123d as b3d


def build(shaft_height: float = 26.0, flange_offset_y: float = 22.0) -> b3d.Part:
    """Build a rigid 2020 side NEMA-17 mount.

    Local frame:
    - Z = 0 is the 2020 rail TOP face (rail occupies Z = -20..0, Y = 0..+20).
    - Y = 0 is the 2020 rail FRONT face.
    - NEMA-17 flange sits at Y = -flange_offset_y, shaft at (0, -flange_offset_y, shaft_height)
      pointing along +Y toward the drive pulley plane!
    """
    sh = float(shaft_height)
    fy = float(flange_offset_y)  # e.g. 22.0 -> wall spans Y = -22..-16
    wall_t = 6.0
    plate_w = 50.0
    plate_h = sh + 23.0  # covers Z = -20..sh+23 (43+26? Z=-20..+49)

    with b3d.BuildPart() as builder:
        # 1. Back clamp plate against 2020 front face (Y = -6..0, Z = -20..0, X = -25..+25)
        with b3d.Locations((0.0, -wall_t, -20.0)):
            b3d.Box(
                plate_w,
                wall_t,
                20.0,
                align=(b3d.Align.CENTER, b3d.Align.MIN, b3d.Align.MIN),
            )
        # 2. Horizontal bottom bridge connecting 2020 front clamp to NEMA-17 faceplate (Y=-fy..0)
        with b3d.Locations((0.0, -fy, -20.0)):
            b3d.Box(
                plate_w,
                fy,
                8.0,
                align=(b3d.Align.CENTER, b3d.Align.MIN, b3d.Align.MIN),
            )
        # 3. Two stiffening side gusset webs (X = +/- 22, Y = -fy..0, Z = -12..+4)
        for sx in (-22.0, 22.0):
            with b3d.Locations((sx, -fy, -12.0)):
                b3d.Box(
                    6.0,
                    fy,
                    16.0,
                    align=(b3d.Align.CENTER, b3d.Align.MIN, b3d.Align.MIN),
                )
        # 4. Vertical NEMA-17 faceplate (Y = -fy..-fy+wall_t, Z = -20..sh+23)
        with b3d.Locations((0.0, -fy, -20.0)):
            b3d.Box(
                plate_w,
                wall_t,
                plate_h + 20.0,
                align=(b3d.Align.CENTER, b3d.Align.MIN, b3d.Align.MIN),
            )

        # NEMA-17 central pilot boss hole (dia 23.0 mm) through faceplate at (0, -fy, sh)
        with b3d.Locations(b3d.Pos(0.0, -fy + wall_t / 2.0, sh) * b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=11.5, height=wall_t + 4.0, mode=b3d.Mode.SUBTRACT)

        # Four NEMA-17 M3 mounting holes (31.0 mm square pattern -> +/-15.5 mm)
        for dx in (-15.5, 15.5):
            for dz in (-15.5, 15.5):
                with b3d.Locations(
                    b3d.Pos(dx, -fy + wall_t / 2.0, sh + dz) * b3d.Rot(90.0, 0.0, 0.0)
                ):
                    b3d.Cylinder(radius=1.7, height=wall_t + 4.0, mode=b3d.Mode.SUBTRACT)

        # Two M5 mounting holes into 2020 front T-slot (X = +/-14 mm, Z = -10 mm)
        for hx in (-14.0, 14.0):
            with b3d.Locations(b3d.Pos(hx, -wall_t / 2.0, -10.0) * b3d.Rot(90.0, 0.0, 0.0)):
                b3d.Cylinder(radius=2.7, height=wall_t + 4.0, mode=b3d.Mode.SUBTRACT)

    part = builder.part
    b3d.RigidJoint(
        label="rail_front_top",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="nema17_flange",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, -fy, sh), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0)
        ).location,
    )
    return part
