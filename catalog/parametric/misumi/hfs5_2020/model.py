"""Parametric 2020 T-slot aluminum extrusion (MISUMI HFS5-2020)."""

from __future__ import annotations

import build123d as b3d


def build(length: float = 200.0) -> b3d.Part:
    """Build an HFS5-2020 extrusion spanning Z = 0..length centered on X=0, Y=0."""
    length = float(length)
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.XY):
            b3d.Rectangle(20.0, 20.0)
            b3d.chamfer(builder.vertices(), length=1.0)
            # Center M5 tap pilot bore
            b3d.Circle(radius=2.1, mode=b3d.Mode.SUBTRACT)
            # Four 5-series T-slots (6.2 mm mouth + 11.0 mm inner pocket)
            for angle in (0.0, 90.0, 180.0, 270.0):
                with b3d.Locations(b3d.Rot(0.0, 0.0, angle)):
                    with b3d.Locations((8.2, 0.0)):
                        b3d.Rectangle(3.6, 6.2, mode=b3d.Mode.SUBTRACT)
                    with b3d.Locations((5.8, 0.0)):
                        b3d.Rectangle(2.4, 11.0, mode=b3d.Mode.SUBTRACT)
        b3d.extrude(amount=length)

    part = builder.part
    b3d.RigidJoint(
        label="end_min",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, -1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="end_max",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, length), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    # 4 face-center LinearJoints along +Z
    b3d.LinearJoint(
        label="slot_px",
        to_part=part,
        axis=b3d.Axis((10.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        linear_range=(0.0, length),
    )
    b3d.LinearJoint(
        label="slot_nx",
        to_part=part,
        axis=b3d.Axis((-10.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        linear_range=(0.0, length),
    )
    b3d.LinearJoint(
        label="slot_py",
        to_part=part,
        axis=b3d.Axis((0.0, 10.0, 0.0), (0.0, 0.0, 1.0)),
        linear_range=(0.0, length),
    )
    b3d.LinearJoint(
        label="slot_ny",
        to_part=part,
        axis=b3d.Axis((0.0, -10.0, 0.0), (0.0, 0.0, 1.0)),
        linear_range=(0.0, length),
    )
    return part
