"""3D-printed tilt-axis sensor head arm for Build 02 pan-tilt sweep."""

from __future__ import annotations

import build123d as b3d


def build() -> b3d.Part:
    """Build an L-shaped sensor head mounted on the tilt servo spline (Z=0, extends Z>=0).

    Local frame when attached to sideways servo (+Z = world +X, +X = world -Z):
      - Horn hub spans Z = 0..5.
      - Arm extends toward local -X (world +Z UP when tilt=0) by 26 mm with a sensor pod.
    """
    with b3d.BuildPart() as builder:
        # Horn hub disk at Z = 0..5
        with b3d.Locations((0.0, 0.0, 2.5)):
            b3d.Cylinder(radius=7.0, height=5.0)
        # Swing arm extending along local -X (length 26 mm, width 14 mm, thick 5 mm)
        with b3d.Locations((-13.0, 0.0, 2.5)):
            b3d.Box(26.0, 14.0, 5.0)
        # Sensor pod at tip (local X = -26, Z = 0..14)
        with b3d.Locations((-26.0, 0.0, 7.0)):
            b3d.Box(14.0, 20.0, 14.0)
        # Lens bore facing local +Y (forward)
        with b3d.Locations(b3d.Pos(-26.0, 10.0, 7.0) * b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=4.5, height=8.0, mode=b3d.Mode.SUBTRACT)
    return builder.part
