"""Unit tests for mechmake.spec."""

from __future__ import annotations

from pathlib import Path

from conftest import write_yaml

from mechmake.spec import DEFAULT_SCHEMA_PATH, PartSpec, load_spec


def test_default_schema_bundled_inside_package() -> None:
    """Ensure part.schema.json is located inside the mechmake package for wheel distribution."""
    assert DEFAULT_SCHEMA_PATH.is_file()
    assert DEFAULT_SCHEMA_PATH.parent.name == "schemas"
    assert DEFAULT_SCHEMA_PATH.parent.parent.name == "mechmake"


def test_part_number_normalizes_integer_floats() -> None:
    """Verify 100.0 and 100 produce identical part numbers so BOM rows never split."""
    spec = PartSpec.from_dict(
        {
            "id": "misumi:hfs5_2020",
            "name": "2020 Frame",
            "vendor": "MISUMI",
            "part_number": "HFS5-2020-{length}",
            "category": "frame",
            "source": {"type": "bom_only", "default_params": {"length": 100.0}},
        }
    )
    assert spec.resolve_part_number() == "HFS5-2020-100"
    assert spec.resolve_part_number({"length": 100}) == "HFS5-2020-100"
    assert spec.resolve_part_number({"length": 125.5}) == "HFS5-2020-125.5"


def test_load_spec_from_yaml_preserves_archive_member_and_fasteners(tmp_path: Path) -> None:
    """Verify load_spec parses nested fetch, transform, and fastener params cleanly."""
    yaml_path = write_yaml(
        tmp_path / "part.yaml",
        {
            "id": "vendor:sample_part",
            "name": "Sample Part",
            "vendor": "VENDOR",
            "part_number": "VP-100",
            "category": "enclosure",
            "source": {
                "type": "step",
                "file": "model.step",
                "fetch": {
                    "mode": "direct_url",
                    "url": "https://example.com/cad.zip",
                    "archive_member": "STEP/vp100.step",
                },
                "transform": {"scale": 1.0, "rotation_deg": [90, 0, 0], "anchor": "min_corner"},
            },
            "required_fasteners": [
                {"part_id": "jis:shcs_m3", "qty": 4, "params": {"length": 8}},
            ],
        },
    )
    spec = load_spec(yaml_path)
    assert spec.namespace == "vendor"
    assert spec.slug == "sample_part"
    assert spec.spec_dir == tmp_path
    assert spec.source.fetch is not None
    assert spec.source.fetch.archive_member == "STEP/vp100.step"
    assert spec.required_fasteners[0].params == {"length": 8}
