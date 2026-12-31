"""Parametric ISO 7250 ergonomic human operator mannequin (feet at Z=0, facing +Y)."""

from __future__ import annotations

import build123d as b3d


def _limb(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
) -> b3d.Solid:
    """Create a capsule-like limb segment connecting 3D points p0 -> p1."""
    v0 = b3d.Vector(*p0)
    v1 = b3d.Vector(*p1)
    diff = v1 - v0
    length = diff.length
    plane = b3d.Plane(origin=v0, z_dir=diff.normalized())
    cyl = b3d.Solid.make_cylinder(radius=radius, height=length, plane=plane)
    s0 = b3d.Pos(*p0) * b3d.Sphere(radius=radius)
    s1 = b3d.Pos(*p1) * b3d.Sphere(radius=radius)
    return b3d.Compound(children=[cyl, s0, s1])


def build(height_mm: float = 1700.0, pose: str = "standing") -> b3d.Compound:
    """Build an articulated ergonomic human operator standing on Z=0 facing +Y.

    Supported poses:
      - 'standing': relaxed standing posture (arms down by sides)
      - 'working' : elbows bent forward at ~1040 mm workbench operating height
    """
    s = float(height_mm) / 1700.0
    parts: list[b3d.Shape] = []

    def pt(x: float, y: float, z: float) -> tuple[float, float, float]:
        return (x * s, y * s, z * s)

    # Feet / shoes resting flat on Z = 0..65 mm (pointing +Y)
    for side in (-1.0, 1.0):
        parts.append(
            b3d.Pos(*pt(side * 105.0, 45.0, 32.5)) * b3d.Box(95.0 * s, 250.0 * s, 65.0 * s)
        )
        # Shins (ankle Z=65 -> knee Z=470)
        parts.append(_limb(pt(side * 105.0, 0.0, 65.0), pt(side * 105.0, 10.0, 470.0), 48.0 * s))
        # Thighs (knee Z=470 -> hip Z=860)
        parts.append(_limb(pt(side * 105.0, 10.0, 470.0), pt(side * 100.0, 0.0, 860.0), 66.0 * s))

    # Pelvis block (Z = 830..960)
    parts.append(b3d.Pos(*pt(0.0, 0.0, 895.0)) * b3d.Box(310.0 * s, 195.0 * s, 130.0 * s))

    # Torso / chest (Z = 960..1400)
    parts.append(b3d.Pos(*pt(0.0, 0.0, 1180.0)) * b3d.Box(360.0 * s, 215.0 * s, 440.0 * s))

    # Shoulder bar connecting shoulder joints (Z = 1360)
    parts.append(_limb(pt(-205.0, 0.0, 1360.0), pt(205.0, 0.0, 1360.0), 52.0 * s))

    # Neck (Z = 1400..1495)
    parts.append(_limb(pt(0.0, 0.0, 1400.0), pt(0.0, 0.0, 1495.0), 52.0 * s))

    # Head (Z = 1500..1700, sphere + forward face visor indicating +Y viewing direction)
    parts.append(b3d.Pos(*pt(0.0, 0.0, 1600.0)) * b3d.Sphere(radius=100.0 * s))
    parts.append(b3d.Pos(*pt(0.0, 92.0, 1610.0)) * b3d.Box(115.0 * s, 28.0 * s, 48.0 * s))

    # Arms according to pose
    for side in (-1.0, 1.0):
        shoulder = pt(side * 215.0, 0.0, 1355.0)
        if pose == "working":
            elbow = pt(side * 220.0, 110.0, 1060.0)
            wrist = pt(side * 165.0, 390.0, 1030.0)
            hand = pt(side * 155.0, 465.0, 1020.0)
        else:
            elbow = pt(side * 235.0, 10.0, 1055.0)
            wrist = pt(side * 230.0, 45.0, 790.0)
            hand = pt(side * 225.0, 60.0, 710.0)

        parts.append(_limb(shoulder, elbow, 42.0 * s))
        parts.append(_limb(elbow, wrist, 34.0 * s))
        parts.append(_limb(wrist, hand, 30.0 * s))

    return b3d.Compound(children=parts)
