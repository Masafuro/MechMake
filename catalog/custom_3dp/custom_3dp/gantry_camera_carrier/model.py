"""3D-printed sliding inspection camera carrier for a 2020 gantry crossbar."""

from __future__ import annotations

import build123d as b3d


def build(drop_mm: float = 28.0) -> b3d.Part:
    """Build a sliding camera carrier whose local Z runs along the 2020 crossbar axis.

    Coordinate frame (designed to mate directly onto a `LinearJoint` whose axis is +Z):
      - Mounting plane lies at X = 0 (part extends into X > 0, i.e., downward from top crossbar
        when attached to a horizontal crossbar's bottom-facing slot).
      - Width along crossbar (local Z): 44 mm (-22..+22).
      - Depth across crossbar (local Y): 28 mm (-14..+14).
    """
    drop = float(drop_mm)
    plate_t = 6.0
    width_z = 44.0
    depth_y = 28.0

    with b3d.BuildPart() as builder:
        # Saddle plate hugging the crossbar face (X = 0..6)
        with b3d.Locations((plate_t / 2.0, 0.0, 0.0)):
            b3d.Box(plate_t, depth_y, width_z)

        # Two side standoffs extending to camera plate (X = 6..drop)
        for z_pos in (-17.0, 17.0):
            with b3d.Locations((plate_t + (drop - plate_t) / 2.0, 0.0, z_pos)):
                b3d.Box(drop - plate_t, depth_y, 6.0)

        # Camera lens bezel plate at X = drop-5..drop
        with b3d.Locations((drop - 2.5, 0.0, 0.0)):
            b3d.Box(5.0, depth_y, width_z)
            # Central lens aperture (dia 14 mm)
            b3d.Locations(b3d.Rot(0.0, 90.0, 0.0))
        with b3d.Locations(b3d.Pos(drop - 2.5, 0.0, 0.0) * b3d.Rot(0.0, 90.0, 0.0)):
            b3d.Cylinder(radius=7.0, height=10.0, mode=b3d.Mode.SUBTRACT)

        # Two M5 mounting holes on the crossbar saddle (X=0..6, Z=+/-14)
        for z_hole in (-14.0, 14.0):
            with b3d.Locations(b3d.Pos(plate_t / 2.0, 0.0, z_hole) * b3d.Rot(0.0, 90.0, 0.0)):
                b3d.Cylinder(radius=2.75, height=plate_t + 2.0, mode=b3d.Mode.SUBTRACT)

    return builder.part
