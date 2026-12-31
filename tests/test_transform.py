"""Unit tests for mechmake.transform."""

from __future__ import annotations

import pytest

from mechmake.spec import FallbackSpec, TransformSpec
from mechmake.transform import apply_transform, build_fallback_geometry

b3d = pytest.importorskip("build123d")


def test_apply_transform_order_and_attach_preservation() -> None:
    """Verify scale -> rotation_deg -> anchor -> offset_mm survives Joint.attach()."""
    raw = b3d.Pos(100.0, -50.0, 25.0) * b3d.Box(40.0, 20.0, 10.0)
    # Rotate +90 deg around X -> size becomes (40, 10, 20); anchor min_corner to (0, 0, 0).
    normalized = apply_transform(
        raw,
        TransformSpec(
            scale=1.0,
            rotation_deg=(90.0, 0.0, 0.0),
            anchor="min_corner",
            offset_mm=(0.0, 0.0, 0.0),
        ),
    )

    bb = normalized.bounding_box()
    assert (bb.min.X, bb.min.Y, bb.min.Z) == pytest.approx((0.0, 0.0, 0.0), abs=1e-4)
    assert (bb.max.X, bb.max.Y, bb.max.Z) == pytest.approx((40.0, 10.0, 20.0), abs=1e-4)

    b3d.RigidJoint(label="origin", to_part=normalized, joint_location=b3d.Location((0.0, 0.0, 0.0)))
    base = b3d.Box(100.0, 100.0, 10.0)
    b3d.RigidJoint(label="mount", to_part=base, joint_location=b3d.Location((5.0, 10.0, 5.0)))
    base.joints["mount"].attach(normalized.joints["origin"])

    attached_bb = normalized.bounding_box()
    assert (attached_bb.min.X, attached_bb.min.Y, attached_bb.min.Z) == pytest.approx(
        (5.0, 10.0, 5.0), abs=1e-4
    )
    assert (attached_bb.max.X, attached_bb.max.Y, attached_bb.max.Z) == pytest.approx(
        (45.0, 20.0, 25.0), abs=1e-4
    )


def test_build_fallback_geometry_box_and_cylinder() -> None:
    """Verify fallback box and cylinder primitives honor anchor and offset_mm."""
    box = build_fallback_geometry(
        FallbackSpec(shape="box", size_mm=(30.0, 20.0, 10.0), anchor="min_corner")
    )
    bbb = box.bounding_box()
    assert (bbb.min.X, bbb.min.Y, bbb.min.Z) == pytest.approx((0.0, 0.0, 0.0), abs=1e-4)
    assert (bbb.max.X, bbb.max.Y, bbb.max.Z) == pytest.approx((30.0, 20.0, 10.0), abs=1e-4)

    cyl = build_fallback_geometry(
        FallbackSpec(
            shape="cylinder",
            diameter_mm=20.0,
            height_mm=15.0,
            anchor="bottom_center",
            offset_mm=(0.0, 0.0, 2.0),
        )
    )
    cbb = cyl.bounding_box()
    assert (cbb.min.X, cbb.min.Y, cbb.min.Z) == pytest.approx((-10.0, -10.0, 2.0), abs=1e-4)
    assert (cbb.max.X, cbb.max.Y, cbb.max.Z) == pytest.approx((10.0, 10.0, 17.0), abs=1e-4)
