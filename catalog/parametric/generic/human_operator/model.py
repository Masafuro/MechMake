"""Lightweight faceted ISO 7250 ergonomic human operator mannequin (feet at Z=0, facing +Y).

Uses only planar boxes and octagonal prisms (no curved NURBS spheres/cylinders) so
tessellation stays under ~600 triangles and 4-view rendering finishes in ~0.1-0.2s.
"""

from __future__ import annotations

import build123d as b3d


def _faceted_limb(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    *,
    sides: int = 8,
) -> b3d.Solid:
    """Create a lightweight regular-polygon prism connecting 3D points p0 -> p1."""
    v0 = b3d.Vector(*p0)
    v1 = b3d.Vector(*p1)
    diff = v1 - v0
    length = diff.length
    plane = b3d.Plane(origin=v0, z_dir=diff.normalized())
    with b3d.BuildPart() as builder:
        with b3d.BuildSketch(plane):
            b3d.RegularPolygon(radius=radius, side_count=sides)
        b3d.extrude(amount=length)
    return builder.part.solid()


def build(height_mm: float = 1700.0, pose: str = "standing") -> b3d.Compound:
    """Build a lightweight faceted ergonomic human operator standing on Z=0 facing +Y.

    Supported poses:
      - 'standing': relaxed standing posture (feet at Z=0, facing +Y)
      - 'working' : elbows bent forward at ~1030 mm workbench operating height (facing +Y)
      - 'driving' : GT3 seated racing posture (hip origin at (0,0,0), facing +Y)
    """
    s = float(height_mm) / 1700.0
    parts: list[b3d.Shape] = []

    def pt(x: float, y: float, z: float) -> tuple[float, float, float]:
        return (x * s, y * s, z * s)

    if pose == "driving":
        # Seated GT3 driving posture: hip datum at (0, 0, 0), facing +Y
        # Pelvis seated inside bucket seat pan
        parts.append(b3d.Pos(*pt(0.0, 20.0, 45.0)) * b3d.Box(290.0 * s, 170.0 * s, 100.0 * s))
        # Torso reclined 20 deg back toward -Y
        parts.append(
            b3d.Pos(*pt(0.0, -68.0, 302.0))
            * b3d.Rot(20.0, 0.0, 0.0)
            * b3d.Box(310.0 * s, 185.0 * s, 430.0 * s)
        )
        # Shoulder bar, neck, and helmeted octagonal head + visor (eye level ~Z=705)
        parts.append(_faceted_limb(pt(-185.0, -145.0, 485.0), pt(185.0, -145.0, 485.0), 44.0 * s))
        parts.append(_faceted_limb(pt(0.0, -145.0, 510.0), pt(0.0, -160.0, 595.0), 48.0 * s))
        parts.append(
            _faceted_limb(pt(0.0, -160.0, 595.0), pt(0.0, -160.0, 795.0), 92.0 * s, sides=8)
        )
        parts.append(b3d.Pos(*pt(0.0, -70.0, 705.0)) * b3d.Box(110.0 * s, 26.0 * s, 46.0 * s))

        for side in (-1.0, 1.0):
            # Thighs angled upward 12 deg along seat pan to knees
            hip = pt(side * 95.0, 35.0, 35.0)
            knee = pt(side * 105.0, 435.0, 130.0)
            ankle = pt(side * 100.0, 785.0, -15.0)
            parts.append(_faceted_limb(hip, knee, 62.0 * s))
            parts.append(_faceted_limb(knee, ankle, 46.0 * s))
            # Racing shoes upright facing pedals
            parts.append(
                b3d.Pos(*pt(side * 100.0, 825.0, 45.0))
                * b3d.Rot(-12.0, 0.0, 0.0)
                * b3d.Box(82.0 * s, 60.0 * s, 210.0 * s)
            )
            # Arms reaching forward to 9-and-3 grips of 300mm GT3 wheel (~Y=385, Z=425)
            shoulder = pt(side * 185.0, -145.0, 485.0)
            elbow = pt(side * 205.0, 80.0, 295.0)
            wrist = pt(side * 145.0, 325.0, 415.0)
            hand = pt(side * 140.0, 375.0, 425.0)
            parts.append(_faceted_limb(shoulder, elbow, 40.0 * s))
            parts.append(_faceted_limb(elbow, wrist, 33.0 * s))
            parts.append(_faceted_limb(wrist, hand, 26.0 * s, sides=6))

        return b3d.Compound(children=parts)

    # Feet / shoes resting flat on Z = 0..65 mm (pointing +Y)
    for side in (-1.0, 1.0):
        parts.append(
            b3d.Pos(*pt(side * 105.0, 45.0, 32.5)) * b3d.Box(95.0 * s, 250.0 * s, 65.0 * s)
        )
        # Shins (ankle Z=65 -> knee Z=470)
        parts.append(
            _faceted_limb(pt(side * 105.0, 0.0, 65.0), pt(side * 105.0, 10.0, 470.0), 50.0 * s)
        )
        # Thighs (knee Z=470 -> hip Z=860)
        parts.append(
            _faceted_limb(pt(side * 105.0, 10.0, 470.0), pt(side * 100.0, 0.0, 860.0), 68.0 * s)
        )

    # Pelvis block (Z = 830..960)
    parts.append(b3d.Pos(*pt(0.0, 0.0, 895.0)) * b3d.Box(310.0 * s, 195.0 * s, 130.0 * s))

    # Torso / chest (Z = 960..1400)
    parts.append(b3d.Pos(*pt(0.0, 0.0, 1180.0)) * b3d.Box(360.0 * s, 215.0 * s, 440.0 * s))

    # Shoulder beam connecting left/right shoulder joints (Z = 1355)
    parts.append(_faceted_limb(pt(-215.0, 0.0, 1355.0), pt(215.0, 0.0, 1355.0), 50.0 * s))

    # Neck (Z = 1400..1495)
    parts.append(_faceted_limb(pt(0.0, 0.0, 1400.0), pt(0.0, 0.0, 1495.0), 52.0 * s))

    # Faceted octagonal head (Z = 1495..1700) + forward face visor indicating +Y viewing direction
    parts.append(_faceted_limb(pt(0.0, 0.0, 1495.0), pt(0.0, 0.0, 1700.0), 98.0 * s, sides=8))
    parts.append(b3d.Pos(*pt(0.0, 92.0, 1605.0)) * b3d.Box(115.0 * s, 28.0 * s, 46.0 * s))

    # Arms according to pose
    for side in (-1.0, 1.0):
        shoulder = pt(side * 215.0, 0.0, 1355.0)
        if pose == "working":
            elbow = pt(side * 220.0, 110.0, 1060.0)
            wrist = pt(side * 165.0, 390.0, 1030.0)
            hand = pt(side * 155.0, 470.0, 1020.0)
        else:
            elbow = pt(side * 235.0, 10.0, 1055.0)
            wrist = pt(side * 230.0, 45.0, 790.0)
            hand = pt(side * 225.0, 60.0, 710.0)

        parts.append(_faceted_limb(shoulder, elbow, 42.0 * s))
        parts.append(_faceted_limb(elbow, wrist, 35.0 * s))
        parts.append(_faceted_limb(wrist, hand, 30.0 * s, sides=6))

    return b3d.Compound(children=parts)
