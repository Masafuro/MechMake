"""Catalog integrity tests and MVP E2E example verification."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from mechmake import CatalogRegistry, load_part
from mechmake.registry import REPO_ROOT

b3d = pytest.importorskip("build123d")

CATALOG_DIR = REPO_ROOT / "catalog"
ALLOWED_LAYERS = frozenset({"parametric", "step", "custom_3dp", "bom_only"})


def test_all_catalog_recipes_follow_schema_and_directory_convention() -> None:
    """Validate every recipe in `catalog/` matches schema and `<layer>/<namespace>/<slug>`."""
    yaml_files = sorted(CATALOG_DIR.rglob("part.yaml"))
    assert len(yaml_files) >= 8, "Expected MVP catalog recipes to be present"

    reg = CatalogRegistry([CATALOG_DIR], allow_override=False)
    assert len(reg) == len(yaml_files)

    for yaml_path in yaml_files:
        rel = yaml_path.relative_to(CATALOG_DIR)
        assert len(rel.parts) == 4, (
            f"Catalog path must be <layer>/<namespace>/<slug>/part.yaml, got: {rel}"
        )
        layer, namespace, slug, filename = rel.parts
        assert layer in ALLOWED_LAYERS
        assert filename == "part.yaml"

        expected_id = f"{namespace}:{slug}"
        spec = reg.get(expected_id)
        assert spec.spec_dir == yaml_path.parent
        if layer == "bom_only":
            assert spec.source.type == "bom_only"
        elif layer == "step":
            assert spec.source.type == "step"
        else:
            assert spec.source.type == "parametric"


def test_all_catalog_parts_load_cleanly_in_proxy_mode() -> None:
    """Ensure every catalog part loads offline via `load_part(..., force_proxy=True)`."""
    reg = CatalogRegistry([CATALOG_DIR])
    for spec in reg.list_parts():
        loaded = load_part(spec.id, registry=reg, force_proxy=True)
        if spec.source.type == "bom_only":
            assert loaded.part is None
        else:
            assert loaded.part is not None
            assert loaded.part.volume > 0.0


def test_mvp_frame_rig_e2e_build_proxy_mode(tmp_path: Path) -> None:
    """Run the full examples/mvp_frame_rig E2E build and verify zero interference + artifacts."""
    script_path = REPO_ROOT / "examples" / "mvp_frame_rig" / "build.py"
    spec = importlib.util.spec_from_file_location("mvp_frame_rig_build", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    reg = CatalogRegistry([CATALOG_DIR], cache_dir=tmp_path / "cache")
    out_dir = tmp_path / "mvp_out"
    report = mod.run_build(out_dir, mode="proxy", fetch=False, registry=reg)

    assert report["interference"]["passed"] is True
    assert report["interference"]["hits"] == []
    assert report["mass_properties"]["total_mass_g"] > 400.0
    assert report["bom_summary"]["total_unique_skus"] >= 9

    # Verify all artifacts exist and are non-empty
    assert (out_dir / "mvp_frame_rig.step").stat().st_size > 0
    assert (out_dir / "mvp_frame_rig.glb").stat().st_size > 0
    assert (out_dir / "stl" / "motor_mount.stl").stat().st_size > 0
    assert (out_dir / "bom.csv").stat().st_size > 0
    assert (out_dir / "bom.md").stat().st_size > 0
    assert (out_dir / "bom.json").stat().st_size > 0
    assert (out_dir / "four_view.png").stat().st_size > 0
    assert (out_dir / "report.json").stat().st_size > 0

    # Verify BOM expanded fasteners from both corner_bracket and motor_mount
    bom_md = (out_dir / "bom.md").read_text(encoding="utf-8")
    assert "HNTT5-5" in bom_md
    assert "SHCS-M5-10" in bom_md
    assert "SHCS-M5-12" in bom_md
    assert "INSERT-M3-5" in bom_md
