"""Reference GT3 sequential shifter + upright handbrake side pod (base Z=0)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a side-by-side sequential shifter + handbrake assembly seated at Z=0."""
    solids: list[b3d.Shape] = []

    # Shared aluminum mounting baseplate (Z = 0..8)
    solids.append(b3d.Pos(0.0, 0.0, 4.0) * b3d.Box(160.0, 140.0, 8.0))

    # Sequential shifter housing + tall vertical lever + cylindrical knob
    solids.append(b3d.Pos(0.0, -34.0, 46.0) * b3d.Box(110.0, 56.0, 76.0))
    solids.append(b3d.Pos(0.0, -34.0, 155.0) * b3d.Cylinder(radius=6.0, height=150.0))
    solids.append(b3d.Pos(0.0, -34.0, 240.0) * b3d.Cylinder(radius=16.0, height=70.0))

    # Hydraulic handbrake housing + angled lever + grip
    solids.append(b3d.Pos(-10.0, 34.0, 42.0) * b3d.Box(130.0, 48.0, 68.0))
    solids.append(b3d.Pos(15.0, 34.0, 160.0) * b3d.Rot(0.0, 12.0, 0.0) * b3d.Box(16.0, 14.0, 185.0))
    solids.append(
        b3d.Pos(35.0, 34.0, 255.0)
        * b3d.Rot(0.0, 12.0, 0.0)
        * b3d.Cylinder(radius=15.0, height=95.0)
    )

    part = b3d.Compound(children=solids)
    b3d.RigidJoint(
        label="base_mount",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
