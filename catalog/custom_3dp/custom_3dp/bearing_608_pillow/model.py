"""3D-printed 608 bearing pillow block mounting on top of a 2020 extrusion."""

from __future__ import annotations

import build123d as b3d


def build(shaft_height_mm: float = 22.0) -> b3d.Part:
    """Build a 608 pillow block seated on Z=0 with bearing bore axis along +Y at Z=shaft_height."""
    sh = float(shaft_height_mm)
    thick_y = 11.0  # Y = -5.5..+5.5; bearing pocket centered at Y = -3.5..+3.5 (7 mm)
    base_w = 54.0
    base_h = 6.0
    boss_r = 16.0

    with b3d.BuildPart() as builder:
        # Mounting base flange (X=-27..27, Y=-5.5..5.5, Z=0..6)
        with b3d.Locations((0.0, 0.0, base_h / 2.0)):
            b3d.Box(base_w, thick_y, base_h)

        # Bearing housing upright tower + rounded crown around (0, 0, sh)
        with b3d.Locations((0.0, 0.0, sh / 2.0)):
            b3d.Box(boss_r * 2.0, thick_y, sh)
        with b3d.Locations(b3d.Pos(0.0, 0.0, sh) * b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=boss_r, height=thick_y)

        # 608 bearing bore (OD 22.2 mm clearance) along Y across entire thickness
        with b3d.Locations(b3d.Pos(0.0, 0.0, sh) * b3d.Rot(90.0, 0.0, 0.0)):
            b3d.Cylinder(radius=11.1, height=thick_y + 2.0, mode=b3d.Mode.SUBTRACT)

        # Two M5 mounting holes on flange ears (X = +/-21, Y = 0)
        for x_hole in (-21.0, 21.0):
            with b3d.Locations((x_hole, 0.0, base_h / 2.0)):
                b3d.Cylinder(radius=2.75, height=base_h + 2.0, mode=b3d.Mode.SUBTRACT)

    return builder.part
