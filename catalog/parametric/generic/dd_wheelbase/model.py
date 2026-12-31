"""Reference 15Nm Direct-Drive wheelbase + 300mm GT3 butterfly steering wheel (facing -X)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a DD wheelbase seated at Z=0 with wheel rim centered at X=-215, Z=68 facing -X."""
    solids: list[b3d.Shape] = []

    # 1. CNC aluminum DD motor housing (X = -110..+110, Y = -65..+65, Z = 0..130)
    solids.append(b3d.Pos(0.0, 0.0, 65.0) * b3d.Box(220.0, 130.0, 130.0))
    # Front billet collar + quick-release shaft extending toward driver (-X: X = -205..-110)
    solids.append(
        b3d.Pos(-155.0, 0.0, 65.0)
        * b3d.Rot(0.0, 90.0, 0.0)
        * b3d.Cylinder(radius=28.0, height=95.0)
    )

    # 2. 300mm GT3 butterfly / yoke steering wheel at X = -215, centered at (Y=0, Z=65)
    wx = -215.0
    wz = 65.0
    # Center carbon button plate
    solids.append(b3d.Pos(wx, 0.0, wz) * b3d.Box(22.0, 210.0, 145.0))
    # Left & right ergonomic vertical grips (at Y = +/-136 mm, total width 300 mm!)
    for sy in (-136.0, 136.0):
        solids.append(b3d.Pos(wx, sy, wz) * b3d.Box(30.0, 28.0, 155.0))
        # Top & bottom rim bridges connecting grips to center plate
        solids.append(b3d.Pos(wx, sy * 0.72, wz + 66.0) * b3d.Box(26.0, 75.0, 22.0))
        solids.append(b3d.Pos(wx, sy * 0.72, wz - 66.0) * b3d.Box(26.0, 75.0, 22.0))
    # Magnetic carbon shift paddles behind wheel
    for sy in (-78.0, 78.0):
        solids.append(b3d.Pos(wx + 24.0, sy, wz + 8.0) * b3d.Box(6.0, 56.0, 32.0))

    part = b3d.Compound(children=solids)
    b3d.RigidJoint(
        label="base_mount",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="wheel_center",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(wx, 0.0, wz), x_dir=(-1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
