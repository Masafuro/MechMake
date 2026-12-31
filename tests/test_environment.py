"""Phase 0 environment smoke tests: Docker + build123d + OCCT stability."""

from __future__ import annotations

import importlib
import time
import warnings
from pathlib import Path

import pytest

import mechmake

b3d = pytest.importorskip("build123d")


def test_occt_single_thread_patch_active() -> None:
    """Verify mechmake applies the OCCT single-threaded Boolean patch on import."""
    assert mechmake.is_occt_patch_applied() is True
    backend = mechmake.get_occt_backend()
    assert backend in {"nanocct", "OCP"}

    bop_algo = importlib.import_module(f"{backend}.BOPAlgo")
    brep_algo = importlib.import_module(f"{backend}.BRepAlgoAPI")

    assert bop_algo.BOPAlgo_Options.GetParallelMode_s() is False

    for cls_name in ("BRepAlgoAPI_Fuse", "BRepAlgoAPI_Cut", "BRepAlgoAPI_Common"):
        op = getattr(brep_algo, cls_name)()
        op.SetRunParallel(True)
        assert op.RunParallel() is False


def test_boolean_operations_fast_and_accurate() -> None:
    """Verify fuse/cut/intersect run without WSL2 Docker OCCT deadlocks."""
    start = time.perf_counter()

    box = b3d.Box(20.0, 20.0, 20.0)
    hole = b3d.Cylinder(radius=5.0, height=20.0)
    boss = b3d.Pos(10.0, 0.0, 0.0) * b3d.Box(10.0, 10.0, 10.0)

    cut_part = box - hole
    fused_part = cut_part + boss
    common_part = box & boss

    elapsed = time.perf_counter() - start

    assert elapsed < 5.0, f"OCCT Boolean took too long ({elapsed:.2f}s)"
    expected_cut_vol = 20.0**3 - 3.141592653589793 * (5.0**2) * 20.0
    assert cut_part.volume == pytest.approx(expected_cut_vol, rel=1e-3)
    assert common_part.volume == pytest.approx(5.0 * 10.0 * 10.0, rel=1e-3)
    assert fused_part.volume == pytest.approx(expected_cut_vol + 5.0 * 10.0 * 10.0, rel=1e-3)


def test_joint_attach_without_deprecation_warnings() -> None:
    """Verify Joint.attach() connects RigidJoints cleanly without deprecation warnings."""
    base = b3d.Box(40.0, 20.0, 10.0)
    b3d.RigidJoint(
        label="top_center",
        to_part=base,
        joint_location=b3d.Location((0.0, 0.0, 5.0)),
    )

    block = b3d.Box(10.0, 10.0, 10.0)
    b3d.RigidJoint(
        label="bottom_center",
        to_part=block,
        joint_location=b3d.Location((0.0, 0.0, -5.0)),
    )

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        base.joints["top_center"].attach(block.joints["bottom_center"])

    dep_warnings = [w for w in caught if issubclass(w.category, DeprecationWarning)]
    assert dep_warnings == []

    # After attaching bottom_center (z=-5) to top_center (z=+5), block center is at z=+10.
    bb = block.bounding_box()
    assert bb.min.Z == pytest.approx(5.0, abs=1e-5)
    assert bb.max.Z == pytest.approx(15.0, abs=1e-5)


def test_cad_exports_and_step_roundtrip(tmp_path: Path) -> None:
    """Verify STEP, STL, and glTF/GLB export plus STEP re-import inside the container."""
    part = b3d.Box(30.0, 20.0, 10.0) - b3d.Cylinder(radius=4.0, height=10.0)
    part.label = "smoke_bracket"
    part.color = b3d.Color(0.2, 0.5, 0.8)

    step_path = tmp_path / "smoke.step"
    stl_path = tmp_path / "smoke.stl"
    glb_path = tmp_path / "smoke.glb"

    b3d.export_step(part, str(step_path))
    b3d.export_stl(part, str(stl_path))
    b3d.export_gltf(part, str(glb_path), binary=True)

    assert step_path.stat().st_size > 0
    assert stl_path.stat().st_size > 0
    assert glb_path.stat().st_size > 0

    reloaded = b3d.import_step(str(step_path))
    assert reloaded.volume == pytest.approx(part.volume, rel=1e-3)
