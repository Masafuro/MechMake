"""Custom 3DP self-tracking crowned conveyor roller along Y (Y = -width/2..+width/2)."""

from __future__ import annotations

import build123d as b3d


def build(
    width: float = 84.0,
    diameter: float = 28.0,
    crown_mm: float = 1.2,
    bore_mm: float = 8.2,
) -> b3d.Part:
    """Build a crowned belt roller centered at origin with axis along Y and 8.2mm shaft bore."""
    w = float(width)
    half_w = w / 2.0
    r_edge = float(diameter) / 2.0
    r_mid = (float(diameter) + float(crown_mm)) / 2.0
    bore_r = float(bore_mm) / 2.0
    flat_half = w * 0.22

    # Build axisymmetric crowned profile revolved around Z, then rotate to Y axis
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.XZ):
            pts = [
                (bore_r, -half_w),
                (r_edge, -half_w),
                (r_mid, -flat_half),
                (r_mid, flat_half),
                (r_edge, half_w),
                (bore_r, half_w),
            ]
            with b3d.BuildLine():
                b3d.Polyline(*pts, close=True)
            b3d.make_face()
        b3d.revolve(axis=b3d.Axis.Z)

    # Rotate so roller axis aligns with Y (centered at origin)
    rotated = builder.part.moved(b3d.Rot(90.0, 0.0, 0.0))
    part = b3d.Part(children=[rotated])
    b3d.RigidJoint(
        label="center",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 1.0, 0.0)
        ).location,
    )
    return part
