"""Unit tests for mechmake.registry."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import write_yaml

from mechmake.registry import CatalogRegistry, DuplicatePartIdError, PartNotFoundError


def test_registry_overlay_and_error_handling(tmp_path: Path) -> None:
    """Verify overlay precedence, duplicate detection, filtering, and lookup errors."""
    base_dir = tmp_path / "catalog"
    overlay_dir = tmp_path / "local_catalog"

    base_recipe = {
        "id": "demo:item",
        "name": "Base Item",
        "vendor": "DEMO",
        "category": "other",
        "source": {"type": "bom_only"},
    }
    overlay_recipe = {**base_recipe, "name": "Local Override Item"}

    write_yaml(base_dir / "bom_only" / "demo" / "item" / "part.yaml", base_recipe)
    write_yaml(overlay_dir / "bom_only" / "demo" / "item" / "part.yaml", overlay_recipe)

    reg = CatalogRegistry([base_dir, overlay_dir], allow_override=True)
    assert len(reg) == 1
    assert "demo:item" in reg
    assert reg.get("demo:item").name == "Local Override Item"
    assert len(reg.list_parts(vendor="demo", category="other")) == 1

    with pytest.raises(DuplicatePartIdError):
        CatalogRegistry([base_dir, overlay_dir], allow_override=False)

    with pytest.raises(PartNotFoundError):
        reg.get("demo:does_not_exist")


def test_registry_step_path_resolution_order(tmp_path: Path) -> None:
    """Verify beside-yaml STEP takes precedence over canonical cache path."""
    cat_dir = tmp_path / "catalog"
    cache_dir = tmp_path / "cache"
    part_dir = cat_dir / "step" / "vendor" / "box"
    write_yaml(
        part_dir / "part.yaml",
        {
            "id": "vendor:box",
            "name": "Box",
            "vendor": "VENDOR",
            "category": "enclosure",
            "source": {"type": "step", "file": "model.step"},
        },
    )

    reg = CatalogRegistry([cat_dir], cache_dir=cache_dir)
    spec = reg.get("vendor:box")
    assert reg.resolve_step_path(spec) is None

    canonical = reg.canonical_step_cache_path(spec)
    assert canonical == cache_dir / "step" / "vendor" / "box" / "model.step"
    canonical.parent.mkdir(parents=True, exist_ok=True)
    canonical.write_text("cached", encoding="utf-8")
    assert reg.resolve_step_path(spec) == canonical

    beside = part_dir / "model.step"
    beside.write_text("beside", encoding="utf-8")
    assert reg.resolve_step_path(spec) == beside
