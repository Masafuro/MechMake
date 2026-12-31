"""Reference 100kg load-cell 3-pedal sim racing set (baseplate at Z=0, facing -X)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 3-pedal load-cell unit (X=-160..+160, Y=-170..+170, Z=0..240)."""
    solids: list[b3d.Shape] = []

    # Baseplate & heel rest (Z = 0..10)
    solids.append(b3d.Pos(0.0, 0.0, 5.0) * b3d.Box(320.0, 340.0, 10.0))

    # Three pedal towers: Clutch (Y=+105), Brake (Y=0), Throttle (Y=-105)
    for py, face_w, face_h in ((105.0, 56.0, 100.0), (0.0, 68.0, 105.0), (-105.0, 54.0, 130.0)):
        # Pivot housing + load-cell damper cylinder behind pedal
        solids.append(b3d.Pos(55.0, py, 35.0) * b3d.Box(110.0, 44.0, 50.0))
        solids.append(
            b3d.Pos(95.0, py, 110.0)
            * b3d.Rot(0.0, 70.0, 0.0)
            * b3d.Cylinder(radius=14.0, height=95.0)
        )
        # Upright pedal lever arm tilted slightly toward driver
        solids.append(
            b3d.Pos(30.0, py, 125.0) * b3d.Rot(0.0, -10.0, 0.0) * b3d.Box(18.0, 22.0, 210.0)
        )
        # Machined pedal face plate facing -X
        solids.append(
            b3d.Pos(8.0, py, 175.0) * b3d.Rot(0.0, -10.0, 0.0) * b3d.Box(10.0, face_w, face_h)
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
