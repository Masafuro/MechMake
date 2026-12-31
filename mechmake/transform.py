"""Non-destructive STEP normalization transforms and fallback proxy geometry."""

from __future__ import annotations

from typing import Any

from mechmake.spec import Anchor, FallbackSpec, TransformSpec, Vec3


def compute_anchor_shift(bbox: Any, anchor: Anchor) -> Vec3:
    """Compute the (dx, dy, dz) translation needed to align `bbox` to `anchor`."""
    if anchor == "none":
        return (0.0, 0.0, 0.0)
    if anchor == "min_corner":
        return (-float(bbox.min.X), -float(bbox.min.Y), -float(bbox.min.Z))
    if anchor == "bottom_center":
        cx = (float(bbox.min.X) + float(bbox.max.X)) / 2.0
        cy = (float(bbox.min.Y) + float(bbox.max.Y)) / 2.0
        return (-cx, -cy, -float(bbox.min.Z))
    if anchor == "center":
        cx = (float(bbox.min.X) + float(bbox.max.X)) / 2.0
        cy = (float(bbox.min.Y) + float(bbox.max.Y)) / 2.0
        cz = (float(bbox.min.Z) + float(bbox.max.Z)) / 2.0
        return (-cx, -cy, -cz)
    raise ValueError(f"Unsupported anchor mode: {anchor!r}")


def _wrap_baked(shape: Any) -> Any:
    """Wrap `shape` in a Compound at identity location so Joint.attach() preserves normalization."""
    import build123d as b3d

    # Wrapping in a fresh Compound with identity location keeps the child's relative
    # transform intact even when `Joint.attach()` overwrites the outer part's `.location`.
    return b3d.Compound(children=[shape])


def apply_transform(shape: Any, transform: TransformSpec | None) -> Any:
    """Apply non-destructive normalization: scale -> rotation_deg -> anchor -> offset_mm.

    Returns a `build123d.Compound` whose own `.location` is identity so downstream
    `Joint.attach()` operations never overwrite the normalization transform.
    """
    import build123d as b3d

    if transform is None:
        return _wrap_baked(shape)

    current = shape

    # 1. Scale
    if transform.scale != 1.0:
        current = b3d.scale(current, by=transform.scale)

    # 2. Rotation (Euler XYZ degrees)
    rx, ry, rz = transform.rotation_deg
    if rx != 0.0 or ry != 0.0 or rz != 0.0:
        current = b3d.Rot(rx, ry, rz) * current

    # 3. Anchor alignment based on post-rotation bounding box
    ax, ay, az = compute_anchor_shift(current.bounding_box(), transform.anchor)

    # 4. Final manual offset
    ox, oy, oz = transform.offset_mm
    dx, dy, dz = ax + ox, ay + oy, az + oz
    if dx != 0.0 or dy != 0.0 or dz != 0.0:
        current = b3d.Pos(dx, dy, dz) * current

    return _wrap_baked(current)


def build_fallback_geometry(fallback: FallbackSpec) -> Any:
    """Build a lightweight Proxy envelope matching the normalized part coordinate frame."""
    import build123d as b3d

    if fallback.shape == "box":
        if fallback.size_mm is None:
            raise ValueError("Fallback shape 'box' requires 'size_mm'")
        sx, sy, sz = fallback.size_mm
        primitive: Any = b3d.Box(sx, sy, sz)
    elif fallback.shape == "cylinder":
        if fallback.diameter_mm is None or fallback.height_mm is None:
            raise ValueError("Fallback shape 'cylinder' requires 'diameter_mm' and 'height_mm'")
        primitive = b3d.Cylinder(radius=fallback.diameter_mm / 2.0, height=fallback.height_mm)
    else:
        raise ValueError(f"Unsupported fallback shape: {fallback.shape!r}")

    ax, ay, az = compute_anchor_shift(primitive.bounding_box(), fallback.anchor)
    ox, oy, oz = fallback.offset_mm
    dx, dy, dz = ax + ox, ay + oy, az + oz
    if dx != 0.0 or dy != 0.0 or dz != 0.0:
        primitive = b3d.Pos(dx, dy, dz) * primitive

    return _wrap_baked(primitive)
