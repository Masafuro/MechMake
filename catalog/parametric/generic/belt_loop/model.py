"""Parametric closed-loop tangent belt wrapping two pulleys/rollers (GT2 or flat conveyor belt)."""

from __future__ import annotations

import math

import build123d as b3d


def _belt_loop_face(center_dist: float, r1: float, r2: float) -> b3d.Face:
    """Create a 2D closed tangent stadium/envelope Face around (0,0,r1) and (center_dist,0,r2)."""
    if abs(r2 - r1) >= center_dist:
        raise ValueError(
            f"center_distance_mm ({center_dist}) must exceed |r2 - r1| ({abs(r2 - r1)})"
        )
    sin_a = (r2 - r1) / center_dist
    cos_a = math.sqrt(max(1e-9, 1.0 - sin_a * sin_a))

    p1_top = (-r1 * sin_a, r1 * cos_a)
    p2_top = (center_dist - r2 * sin_a, r2 * cos_a)
    p2_bot = (center_dist - r2 * sin_a, -r2 * cos_a)
    p1_bot = (-r1 * sin_a, -r1 * cos_a)

    p1_left = (-r1, 0.0)
    p2_right = (center_dist + r2, 0.0)

    wire = b3d.Wire(
        [
            b3d.Edge.make_line(p1_top, p2_top),
            b3d.Edge.make_three_point_arc(p2_top, p2_right, p2_bot),
            b3d.Edge.make_line(p2_bot, p1_bot),
            b3d.Edge.make_three_point_arc(p1_bot, p1_left, p1_top),
        ]
    )
    return b3d.Face(wire)


def build(
    center_distance_mm: float = 100.0,
    dia1_mm: float = 20.0,
    dia2_mm: float = 20.0,
    width_mm: float = 6.0,
    thickness_mm: float = 1.5,
    belt_type: str = "gt2",
    clearance_mm: float = 0.15,
) -> b3d.Part:
    """Build a closed-loop belt centered on Z=0 wrapping pulley1 at (0,0) and pulley2 at (C,0)."""
    _ = belt_type
    c = float(center_distance_mm)
    r1_in = float(dia1_mm) / 2.0 + float(clearance_mm)
    r2_in = float(dia2_mm) / 2.0 + float(clearance_mm)
    t = float(thickness_mm)
    w = float(width_mm)

    outer_face = _belt_loop_face(c, r1_in + t, r2_in + t)
    inner_face = _belt_loop_face(c, r1_in, r2_in)
    ring_face = outer_face - inner_face

    solid = b3d.extrude(ring_face, amount=w / 2.0, both=True)
    baked = b3d.Part(children=[solid])

    b3d.RigidJoint(
        label="axis1_center",
        to_part=baked,
        joint_location=b3d.Plane(
            origin=(0.0, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    b3d.RigidJoint(
        label="axis2_center",
        to_part=baked,
        joint_location=b3d.Plane(
            origin=(c, 0.0, 0.0), x_dir=(1.0, 0.0, 0.0), z_dir=(0.0, 0.0, 1.0)
        ).location,
    )
    return baked
