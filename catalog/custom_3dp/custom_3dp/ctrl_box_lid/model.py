"""3D-printed control box top lid with display bezel window (min_corner at [0, 0, 0])."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build a 120x90x4 mm lid plate with central display cutout and 4 corner M3 holes."""
    w, d, t = 120.0, 90.0, 4.0

    with b3d.BuildPart() as builder:
        with b3d.Locations((w / 2.0, d / 2.0, t / 2.0)):
            b3d.Box(w, d, t)
        # Central 2.8" display viewing window (62 x 44 mm)
        with b3d.Locations((w / 2.0, d / 2.0, t / 2.0)):
            b3d.Box(62.0, 44.0, t + 2.0, mode=b3d.Mode.SUBTRACT)
        # 4 corner M3 clearance holes
        for bx, by in ((7.0, 7.0), (w - 7.0, 7.0), (7.0, d - 7.0), (w - 7.0, d - 7.0)):
            with b3d.Locations((bx, by, t / 2.0)):
                b3d.Cylinder(radius=1.7, height=t + 2.0, mode=b3d.Mode.SUBTRACT)

    return builder.part
