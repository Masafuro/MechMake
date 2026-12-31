"""3D-printed pan-tilt U-bracket holding a sideways tilt micro servo."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a U-bracket sitting on pan horn (Z=0) and mounting a tilt servo on left wall.

    Coordinate frame:
      - Base sits at Z = 0..5, spanning X = -20..+20, Y = -18..+18.
      - Left upright wall stands at X = -20..-14, Z = 0..42 (inner face at X = -14).
      - Tilt servo bottom seats at X = -14, Y = 0, Z = 28 with its +Z pointing +X
        (so the servo body spans X = -14..+16.68, completely clear of the left wall!).
    """
    base_t = 5.0
    wall_t = 6.0
    wall_h = 42.0

    with b3d.BuildPart() as builder:
        # Base platform on pan horn (Z=0..5)
        with b3d.Locations((0.0, 0.0, base_t / 2.0)):
            b3d.Box(40.0, 36.0, base_t)

        # Left vertical servo support arm (X=-20..-14, Y=-18..+18, Z=0..42)
        with b3d.Locations((-20.0 + wall_t / 2.0, 0.0, wall_h / 2.0)):
            b3d.Box(wall_t, 36.0, wall_h)

        # Center pan-horn screw clearance bore
        with b3d.Locations((0.0, 0.0, base_t / 2.0)):
            b3d.Cylinder(radius=2.0, height=base_t + 2.0, mode=b3d.Mode.SUBTRACT)

    return builder.part
