"""Schema validation tests for schema/part.schema.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema" / "part.schema.json"


@pytest.fixture(scope="module")
def part_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def validator(part_schema: dict[str, Any]) -> jsonschema.Draft202012Validator:
    jsonschema.Draft202012Validator.check_schema(part_schema)
    return jsonschema.Draft202012Validator(part_schema)


def test_schema_is_valid_draft_2020_12(part_schema: dict[str, Any]) -> None:
    """Verify part.schema.json itself conforms to JSON Schema Draft 2020-12."""
    jsonschema.Draft202012Validator.check_schema(part_schema)


def test_valid_step_part_with_transform_and_fallback(
    validator: jsonschema.Draft202012Validator,
) -> None:
    """Validate a Layer 2/3 vendor STEP recipe with non-destructive transform & anchor."""
    recipe = {
        "id": "takachi:sw_100",
        "name": "TAKACHI SW-100 Enclosure",
        "vendor": "TAKACHI",
        "part_number": "SW-100B",
        "category": "enclosure",
        "source": {
            "type": "step",
            "file": "model.step",
            "official_url": "https://www.takachi-el.co.jp/products/SW",
            "fetch": {
                "mode": "direct_url",
                "url": "https://example.com/sw100.zip",
                "archive_member": "STEP/SW-100B.step",
                "instructions": "Download STEP AP214 from the official product page.",
            },
            "transform": {
                "scale": 1.0,
                "rotation_deg": [90.0, 0.0, 0.0],
                "anchor": "min_corner",
                "offset_mm": [0.0, 0.0, 0.0],
            },
            "fallback": {
                "shape": "box",
                "size_mm": [100.0, 65.0, 35.0],
                "anchor": "min_corner",
                "offset_mm": [0.0, 0.0, 0.0],
            },
        },
        "physical": {"mass_g": 48.0, "color": [0.15, 0.15, 0.17]},
        "joints": {
            "bottom_origin": {
                "type": "rigid",
                "origin": [0.0, 0.0, 0.0],
                "x_dir": [1.0, 0.0, 0.0],
                "z_dir": [0.0, 0.0, 1.0],
            }
        },
    }
    validator.validate(recipe)


def test_valid_parametric_custom_3dp_with_fastener_params(
    validator: jsonschema.Draft202012Validator,
) -> None:
    """Validate a Layer 4 custom 3DP recipe referencing parameterized fasteners."""
    recipe = {
        "id": "custom_3dp:nema17_2020_mount",
        "name": "NEMA17 2020 Frame Mount",
        "vendor": "3D-PRINT",
        "category": "mount",
        "source": {
            "type": "parametric",
            "file": "model.py",
            "entry": "build",
            "default_params": {"wall_thickness": 6.0, "slot_clearance": 0.3},
        },
        "manufacturing": {
            "process": "fdm_3dp",
            "material": "PETG",
            "layer_height_mm": 0.2,
            "infill_pct": 30,
            "supports_required": False,
            "print_orientation": [0.0, 0.0, 0.0],
        },
        "required_fasteners": [
            {"part_id": "misumi:hntt5_5", "qty": 2, "note": "T-slot nuts"},
            {"part_id": "jis:shcs_m5", "qty": 2, "params": {"length": 12}},
            {"part_id": "generic:insert_m3_5", "qty": 4},
        ],
    }
    validator.validate(recipe)


def test_valid_bom_only_part(validator: jsonschema.Draft202012Validator) -> None:
    """Validate a BOM-only consumable/fastener recipe without 3D geometry."""
    recipe = {
        "id": "generic:insert_m3_5",
        "name": "M3 Heat-Set Brass Insert (L=5mm)",
        "vendor": "GENERIC",
        "part_number": "INSERT-M3-5",
        "category": "fastener",
        "source": {"type": "bom_only"},
        "physical": {"mass_g": 0.4},
    }
    validator.validate(recipe)


@pytest.mark.parametrize(
    "bad_recipe",
    [
        # Invalid namespaced id
        {
            "id": "INVALID_ID",
            "name": "Bad ID",
            "vendor": "TEST",
            "category": "other",
            "source": {"type": "bom_only"},
        },
        # Invalid transform anchor
        {
            "id": "test:bad_anchor",
            "name": "Bad Anchor",
            "vendor": "TEST",
            "category": "enclosure",
            "source": {
                "type": "step",
                "file": "model.step",
                "transform": {"anchor": "top_left_corner"},
            },
        },
        # Non-positive transform scale
        {
            "id": "test:bad_scale",
            "name": "Bad Scale",
            "vendor": "TEST",
            "category": "enclosure",
            "source": {
                "type": "step",
                "file": "model.step",
                "transform": {"scale": 0.0},
            },
        },
        # Unknown top-level property
        {
            "id": "test:extra_field",
            "name": "Extra Field",
            "vendor": "TEST",
            "category": "other",
            "source": {"type": "bom_only"},
            "unexpected_key": True,
        },
    ],
)
def test_invalid_recipes_rejected(
    validator: jsonschema.Draft202012Validator,
    bad_recipe: dict[str, Any],
) -> None:
    """Ensure malformed part definitions are rejected by the schema."""
    with pytest.raises(jsonschema.ValidationError):
        validator.validate(bad_recipe)
