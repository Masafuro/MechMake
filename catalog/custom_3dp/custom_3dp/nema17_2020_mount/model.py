"""Parametric 3D-printed NEMA-17 mount bracket for 2020 aluminum extrusions."""

from __future__ import annotations

import build123d as b3d


def build(wall_thickness: float = 6.0) -> b3d.Part:
    """Build a support-free printable L-bracket with clear pocket for a 42.3x42.3 NEMA-17.

    Coordinate frame:
      - Back mounting face lies on Y = 0 (Y >= 0 extends forward into motor shelf).
      - Bottom sits at Z = 0; motor shelf top sits at Z = wall_thickness (default 6 mm).
      - Motor pocket spans X = -22..+22 (44 mm wide > 42.3 mm motor width) between side gussets.
    """
    t = float(wall_thickness)
    total_w = 52.0  # 44 mm clear pocket + 2 x 4 mm gusset walls
    back_h = 34.0
    shelf_depth = 52.0
    gusset_w = 4.0
    motor_cy = 29.0  # motor Y span: 29 +/- 21.15 = 7.85..50.15 (clear of Y=0..6 back wall!)

    with b3d.BuildPart() as builder:
        # Back vertical plate: X=-26..26, Y=0..t, Z=0..back_h
        with b3d.Locations((0.0, t / 2.0, back_h / 2.0)):
            b3d.Box(total_w, t, back_h)

        # Horizontal motor shelf: X=-26..26, Y=0..shelf_depth, Z=0..t
        with b3d.Locations((0.0, shelf_depth / 2.0, t / 2.0)):
            b3d.Box(total_w, shelf_depth, t)

        # Left and right stiffening gussets outside the 44 mm motor pocket
        for x_sign in (-1.0, 1.0):
            x_center = x_sign * (total_w / 2.0 - gusset_w / 2.0)
            with b3d.BuildSketch(b3d.Plane.YZ.offset(x_center)):
                b3d.Polygon((t, t), (shelf_depth - 2.0, t), (t, back_h - 2.0), align=None)
            b3d.extrude(amount=gusset_w / 2.0, both=True)

        # Two M5 mounting through-holes on backplate (for 2020 frame at Z=10)
        for x_hole in (-14.0, 14.0):
            with b3d.Locations(b3d.Pos(x_hole, t / 2.0, 10.0) * b3d.Rot(90.0, 0.0, 0.0)):
                b3d.Cylinder(radius=2.75, height=t * 2.5, mode=b3d.Mode.SUBTRACT)

        # Center relief bore + 4x M3 insert holes (31 mm NEMA-17 pitch) on motor shelf
        with b3d.Locations((0.0, motor_cy, t / 2.0)):
            b3d.Cylinder(radius=11.25, height=t * 2.5, mode=b3d.Mode.SUBTRACT)
        half_pitch = 15.5
        for dx in (-half_pitch, half_pitch):
            for dy in (-half_pitch, half_pitch):
                with b3d.Locations((dx, motor_cy + dy, t / 2.0)):
                    b3d.Cylinder(radius=2.1, height=t * 2.5, mode=b3d.Mode.SUBTRACT)

    return builder.part
