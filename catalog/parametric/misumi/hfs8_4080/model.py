"""Parametric 4080 heavy-duty T-slot aluminum extrusion (MISUMI HFS8-4080)."""

from __future__ import annotations

import build123d as b3d

from mechmake.loader import make_linear_joint


def build(length: float = 1000.0) -> b3d.Part:
    """Build an HFS8-4080 extrusion spanning X=-20..+20, Y=-40..+40, Z=0..length."""
    length = float(length)
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(b3d.Plane.XY):
            b3d.Rectangle(40.0, 80.0)
            b3d.chamfer(builder.vertices(), length=1.5)
            # Two M8 tap pilot bores at Y = -20 and Y = +20
            for cy in (-20.0, 20.0):
                with b3d.Locations((0.0, cy)):
                    b3d.Circle(radius=3.4, mode=b3d.Mode.SUBTRACT)
            # Two T-slots on +X and -X wide faces (at Y = -20 and +20)
            for sx in (-1.0, 1.0):
                for cy in (-20.0, 20.0):
                    with b3d.Locations((sx * 16.5, cy)):
                        b3d.Rectangle(7.0, 10.2, mode=b3d.Mode.SUBTRACT)
                    with b3d.Locations((sx * 11.5, cy)):
                        b3d.Rectangle(4.5, 18.0, mode=b3d.Mode.SUBTRACT)
            # Single T-slot on +Y and -Y narrow faces
            for sy in (-1.0, 1.0):
                with b3d.Locations((0.0, sy * 36.5)):
                    b3d.Rectangle(10.2, 7.0, mode=b3d.Mode.SUBTRACT)
                with b3d.Locations((0.0, sy * 31.5)):
                    b3d.Rectangle(18.0, 4.5, mode=b3d.Mode.SUBTRACT)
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
    for lbl, ox, oy, nx, ny in (
        ("slot_px_lo", 20.0, -20.0, 1.0, 0.0),
        ("slot_px_hi", 20.0, 20.0, 1.0, 0.0),
        ("slot_nx_lo", -20.0, -20.0, -1.0, 0.0),
        ("slot_nx_hi", -20.0, 20.0, -1.0, 0.0),
        ("slot_py", 0.0, 40.0, 0.0, 1.0),
        ("slot_ny", 0.0, -40.0, 0.0, -1.0),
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
