"""Parametric precision linear/drive shaft (MISUMI PSFJ8, Z = 0..length)."""

from __future__ import annotations

import build123d as b3d


def build(length: float = 150.0, diameter_mm: float = 8.0) -> b3d.Part:
    """Build a chamfered precision shaft spanning Z = 0..length along the Z axis."""
    length = float(length)
    radius = float(diameter_mm) / 2.0
    chamfer_len = min(0.5, radius * 0.25)

    with b3d.BuildPart() as builder:
        b3d.Cylinder(
            radius=radius,
            height=length,
            align=(b3d.Align.CENTER, b3d.Align.CENTER, b3d.Align.MIN),
        )
        end_edges = builder.edges().filter_by(b3d.GeomType.CIRCLE)
        if end_edges:
            b3d.chamfer(end_edges, length=chamfer_len)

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
    b3d.RigidJoint(
        label="center",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, length / 2.0),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, 0.0, 1.0),
        ).location,
    )
    b3d.LinearJoint(
        label="along_axis",
        to_part=part,
        axis=b3d.Axis((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        linear_range=(0.0, length),
    )
    return part
