"""3D-printed 2020-mounted test nest fixture for M5Stack Stamp-S3."""

from __future__ import annotations

import build123d as b3d


def build(clearance_mm: float = 0.4) -> b3d.Part:
    """Build a Stamp-S3 nest fixture with USB-C clearance notch and M5 rail holes.

    Coordinate frame:
      - Bottom sits on Z=0 (mounts on top face of a horizontal 2020 extrusion along X).
      - Pocket floor sits at Z=4.0 mm; outer retaining rim rises to Z=8.0 mm.
      - Stamp-S3 normalized envelope: 18.294 x 26.115 x 4.7 mm, centered around X=0, Y=0.
    """
    c = float(clearance_mm)
    pcb_w = 18.294 + 2.0 * c
    pcb_d = 26.115 + 2.0 * c
    base_w = 54.0
    base_d = 34.0
    floor_h = 4.0
    rim_h = 4.0

    with b3d.BuildPart() as builder:
        # Base mounting flange (X=-27..27, Y=-17..17, Z=0..4)
        with b3d.Locations((0.0, 0.0, floor_h / 2.0)):
            b3d.Box(base_w, base_d, floor_h)

        # Raised pocket frame around PCB (Z=4..8)
        with b3d.Locations((0.0, 0.0, floor_h + rim_h / 2.0)):
            b3d.Box(pcb_w + 6.0, pcb_d + 6.0, rim_h)
            b3d.Box(pcb_w, pcb_d, rim_h + 0.5, mode=b3d.Mode.SUBTRACT)

        # Front USB-C cable access notch (-Y side of rim)
        with b3d.Locations((0.0, -(pcb_d / 2.0 + 1.5), floor_h + rim_h / 2.0)):
            b3d.Box(12.0, 6.0, rim_h + 0.5, mode=b3d.Mode.SUBTRACT)

        # Two M5 rail-mounting through-holes on left/right ears (X = +/- 20, Y = 0)
        for x_hole in (-20.0, 20.0):
            with b3d.Locations((x_hole, 0.0, floor_h / 2.0)):
                b3d.Cylinder(radius=2.75, height=floor_h + 2.0, mode=b3d.Mode.SUBTRACT)

    return builder.part
