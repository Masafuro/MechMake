"""Parametric 4040 heavy-duty T-slot aluminum extrusion (MISUMI HFS8-4040)."""

from __future__ import annotations

import build123d as b3d

from mechmake.loader import make_linear_joint


def build(length: float = 1000.0) -> b3d.Part:
    """Build an HFS8-4040 extrusion spanning Z = 0..length centered on X=0, Y=0."""
    length = float(length)
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.XY):
            b3d.Rectangle(40.0, 40.0)
            b3d.chamfer(builder.vertices(), length=1.5)
            # Center M8 tap bore (dia 6.8 mm)
            b3d.Circle(radius=3.4, mode=b3d.Mode.SUBTRACT)
            # Four 8-series T-slots (10.2 mm mouth + 18.0 mm inner pocket)
            for angle in (0.0, 90.0, 180.0, 270.0):
                with b3d.Locations(b3d.Rot(0.0, 0.0, angle)):
                    with b3d.Locations((16.5, 0.0)):
                        b3d.Rectangle(7.0, 10.2, mode=b3d.Mode.SUBTRACT)
                    with b3d.Locations((11.5, 0.0)):
                        b3d.Rectangle(4.5, 18.0, mode=b3d.Mode.SUBTRACT)
        b3d.extrude(amount=length)

    part = builder.part
    b3d.RigidJoint(
        label="end_min",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, 0.0, -1.0),
        ).location,
    )
    b3d.RigidJoint(
        label="end_max",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, length),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, 0.0, 1.0),
        ).location,
    )
    for lbl, ox, oy, nx, ny in (
        ("slot_px", 20.0, 0.0, 1.0, 0.0),
        ("slot_nx", -20.0, 0.0, -1.0, 0.0),
        ("slot_py", 0.0, 20.0, 0.0, 1.0),
        ("slot_ny", 0.0, -20.0, 0.0, -1.0),
    ):
        make_linear_joint(
            label=lbl,
            to_part=part,
            origin=(ox, oy, 0.0),
            direction=(0.0, 0.0, 1.0),
            linear_range=(0.0, length),
            x_dir=(nx, ny, 0.0),
        )
    return part
