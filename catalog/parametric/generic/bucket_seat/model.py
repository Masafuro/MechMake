"""Reference FIA-style GT3 full bucket racing seat facing +X (L-bracket base at Z=0)."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a lightweight faceted GT3 bucket seat facing +X (base rails seat at Z=0)."""
    solids: list[b3d.Shape] = []

    # 1. Steel L-bracket side mounts resting at Z=0 (Y = +/- 215 mm, X = -190..+190 mm)
    for sy in (-215.0, 215.0):
        # Bottom flange resting on 4040 seat rails (Z = 0..6)
        solids.append(b3d.Pos(0.0, sy, 3.0) * b3d.Box(380.0, 42.0, 6.0))
        # Vertical side plate bolting into seat shell (Z = 6..125)
        solids.append(
            b3d.Pos(0.0, sy - (18.0 if sy > 0 else -18.0), 65.0) * b3d.Box(340.0, 6.0, 120.0)
        )

    # 2. Reclined GT3 seat pan (tilted 12 deg upward toward +X for thigh support)
    pan_tilt = b3d.Pos(40.0, 0.0, 100.0) * b3d.Rot(0.0, -12.0, 0.0)
    solids.append(pan_tilt * b3d.Box(460.0, 380.0, 48.0))
    # Deep thigh side bolsters
    for sy in (-202.0, 202.0):
        solids.append(pan_tilt * b3d.Pos(10.0, sy, 75.0) * b3d.Box(430.0, 36.0, 145.0))

    # 3. Reclined GT3 backrest (reclined 20 deg back toward -X, rising ~800mm)
    back_frame = b3d.Pos(-185.0, 0.0, 130.0) * b3d.Rot(0.0, -20.0, 0.0)
    # Main spine shell
    solids.append(back_frame * b3d.Pos(0.0, 0.0, 370.0) * b3d.Box(60.0, 370.0, 740.0))
    # Rib/torso side bolsters
    for sy in (-198.0, 198.0):
        solids.append(back_frame * b3d.Pos(65.0, sy, 250.0) * b3d.Box(150.0, 38.0, 460.0))
    # Shoulder & halo-style head wings (classic GT3 race bucket silhouette!)
    for sy in (-225.0, 225.0):
        solids.append(back_frame * b3d.Pos(40.0, sy, 520.0) * b3d.Box(115.0, 42.0, 170.0))
    # Headrest pad
    solids.append(back_frame * b3d.Pos(15.0, 0.0, 760.0) * b3d.Box(68.0, 230.0, 140.0))

    part = b3d.Compound(children=solids)
    b3d.RigidJoint(
        label="rail_mount",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="hip_point",
        to_part=part,
        joint_location=b3d.Plane(
            origin=(-45.0, 0.0, 185.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return part
