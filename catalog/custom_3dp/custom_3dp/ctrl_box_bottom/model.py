"""3D-printed electronics control box bottom shell (min_corner at [0, 0, 0])."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 120x90x42 mm enclosure shell with PCB risers, corner bosses, and USB cutouts."""
    w, d, h = 120.0, 90.0, 42.0
    wall = 3.0
    floor = 3.0

    with b3d.BuildPart() as builder:
        # Outer box: X=0..120, Y=0..90, Z=0..42
        with b3d.Locations((w / 2.0, d / 2.0, h / 2.0)):
            b3d.Box(w, d, h)
        # Inner cavity: X=3..117, Y=3..87, Z=3..42
        with b3d.Locations((w / 2.0, d / 2.0, floor + (h - floor) / 2.0 + 1.0)):
            b3d.Box(w - 2 * wall, d - 2 * wall, h - floor + 2.0, mode=b3d.Mode.SUBTRACT)

        # Low standoff pads (Z=3..6) under Feather M4 (X=12..62, Y=12..35) and Stamp-S3 (X=82..100)
        for px, py in ((16.0, 16.0), (58.0, 16.0), (16.0, 31.0), (58.0, 31.0)):
            with b3d.Locations((px, py, floor + 1.5)):
                b3d.Cylinder(radius=2.5, height=3.0)
        for px, py in ((86.0, 16.0), (96.0, 34.0)):
            with b3d.Locations((px, py, floor + 1.5)):
                b3d.Cylinder(radius=2.2, height=3.0)

        # 4 corner lid-screw bosses (clear of internal PCBs) with M3 insert holes
        for bx, by in ((7.0, 7.0), (w - 7.0, 7.0), (7.0, d - 7.0), (w - 7.0, d - 7.0)):
            with b3d.Locations((bx, by, floor + (h - floor) / 2.0)):
                b3d.Cylinder(radius=4.0, height=h - floor)
            with b3d.Locations((bx, by, h - 3.5)):
                b3d.Cylinder(radius=2.1, height=7.0, mode=b3d.Mode.SUBTRACT)

        # Left wall Micro-USB access slot for Feather M4 (X=0..3, Y=23, Z=9)
        with b3d.Locations((wall / 2.0, 23.5, 9.5)):
            b3d.Box(wall + 2.0, 12.0, 7.0, mode=b3d.Mode.SUBTRACT)

        # Front wall USB-C access slot for Stamp-S3 (X=91, Y=0..3, Z=9)
        with b3d.Locations((91.0, wall / 2.0, 9.5)):
            b3d.Box(12.0, wall + 2.0, 7.0, mode=b3d.Mode.SUBTRACT)

    return builder.part
