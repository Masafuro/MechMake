"""Unit tests for mechmake.bom."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest
from conftest import write_yaml

from mechmake import BomGenerator, CatalogRegistry, MechAssembly
from mechmake.registry import PartNotFoundError


def _make_bom_catalog(tmp_path: Path) -> CatalogRegistry:
    cat = tmp_path / "catalog"

    # Frame (bom_only for fast pure-BOM testing, parameterized length)
    write_yaml(
        cat / "bom_only" / "misumi" / "hfs5_2020" / "part.yaml",
        {
            "id": "misumi:hfs5_2020",
            "name": "2020 Aluminum Extrusion",
            "vendor": "MISUMI",
            "part_number": "HFS5-2020-{length}",
            "category": "frame",
            "source": {"type": "bom_only", "default_params": {"length": 200.0}},
            "physical": {"mass_g": 110.0},
            "procurement": {
                "suppliers": [{"name": "MISUMI", "sku": "HFS5-2020", "approx_price_jpy": 350}]
            },
        },
    )

    # Corner bracket with required_fasteners (2 T-nuts + 2 M5x10 bolts)
    write_yaml(
        cat / "bom_only" / "misumi" / "hblfsn5" / "part.yaml",
        {
            "id": "misumi:hblfsn5",
            "name": "2020 Corner Bracket",
            "vendor": "MISUMI",
            "part_number": "HBLFSN5",
            "category": "bracket",
            "source": {"type": "bom_only"},
            "physical": {"mass_g": 12.0},
            "required_fasteners": [
                {"part_id": "misumi:hntt5_5", "qty": 2, "note": "T-slot nuts"},
                {"part_id": "jis:shcs_m5", "qty": 2, "params": {"length": 10}},
            ],
            "procurement": {
                "suppliers": [{"name": "MISUMI", "sku": "HBLFSN5", "approx_price_jpy": 180}]
            },
        },
    )

    # Custom 3DP mount needing M5x12 bolts + T-nuts + M3 inserts
    write_yaml(
        cat / "bom_only" / "custom_3dp" / "nema17_mount" / "part.yaml",
        {
            "id": "custom_3dp:nema17_mount",
            "name": "NEMA17 2020 Mount",
            "vendor": "3D-PRINT",
            "category": "mount",
            "source": {"type": "bom_only"},
            "physical": {"mass_g": 28.0},
            "required_fasteners": [
                {"part_id": "misumi:hntt5_5", "qty": 2},
                {"part_id": "jis:shcs_m5", "qty": 2, "params": {"length": 12}},
                {"part_id": "generic:insert_m3_5", "qty": 4, "note": "Heat-set inserts"},
            ],
        },
    )

    # Fasteners
    write_yaml(
        cat / "bom_only" / "misumi" / "hntt5_5" / "part.yaml",
        {
            "id": "misumi:hntt5_5",
            "name": "Pre-Assembly T-Slot Nut M5",
            "vendor": "MISUMI",
            "part_number": "HNTT5-5",
            "category": "fastener",
            "source": {"type": "bom_only"},
            "physical": {"mass_g": 2.5},
            "procurement": {
                "suppliers": [{"name": "MISUMI", "sku": "HNTT5-5", "approx_price_jpy": 25}]
            },
        },
    )
    write_yaml(
        cat / "bom_only" / "jis" / "shcs_m5" / "part.yaml",
        {
            "id": "jis:shcs_m5",
            "name": "Socket Head Cap Screw M5",
            "vendor": "JIS",
            "part_number": "SHCS-M5-{length}",
            "category": "fastener",
            "source": {"type": "bom_only", "default_params": {"length": 10}},
            "physical": {"mass_g": 3.0},
            "procurement": {
                "suppliers": [{"name": "MonotaRO", "sku": "SHCS-M5", "approx_price_jpy": 10}]
            },
        },
    )
    write_yaml(
        cat / "bom_only" / "generic" / "insert_m3_5" / "part.yaml",
        {
            "id": "generic:insert_m3_5",
            "name": "M3 Heat-Set Brass Insert",
            "vendor": "GENERIC",
            "part_number": "INSERT-M3-5",
            "category": "fastener",
            "source": {"type": "bom_only"},
            "physical": {"mass_g": 0.4},
            "procurement": {"suppliers": [{"name": "Generic", "approx_price_jpy": 15}]},
        },
    )

    return CatalogRegistry([cat], cache_dir=tmp_path / "cache")


def test_bom_expands_fasteners_merges_skus_and_exports_all_formats(tmp_path: Path) -> None:
    """Verify fastener expansion, parameter-specific bolt rows, merging, and CSV/MD/JSON output."""
    reg = _make_bom_catalog(tmp_path)
    asm = MechAssembly("frame_rig", registry=reg)

    # Two identical 200mm beams (one float default, one int override -> must merge to qty=2!)
    asm.add("misumi:hfs5_2020", name="beam_1")
    asm.add("misumi:hfs5_2020", name="beam_2", length=200)
    # One 300mm beam -> separate SKU!
    asm.add("misumi:hfs5_2020", name="beam_3", length=300)
    # Two corner brackets -> 4 T-nuts + 4 M5x10 bolts
    asm.add("misumi:hblfsn5", name="bkt_1")
    asm.add("misumi:hblfsn5", name="bkt_2")
    # One 3DP mount -> 2 T-nuts + 2 M5x12 bolts + 4 M3 inserts
    asm.add("custom_3dp:nema17_mount", name="motor_mount")

    report = BomGenerator.from_assembly(asm)
    by_pn = {(i.part_id, i.part_number): i for i in report.items}

    assert by_pn[("misumi:hfs5_2020", "HFS5-2020-200")].qty == 2
    assert by_pn[("misumi:hfs5_2020", "HFS5-2020-300")].qty == 1
    assert by_pn[("misumi:hblfsn5", "HBLFSN5")].qty == 2
    assert by_pn[("misumi:hntt5_5", "HNTT5-5")].qty == 6
    assert by_pn[("misumi:hntt5_5", "HNTT5-5")].fastener_qty == 6
    assert by_pn[("jis:shcs_m5", "SHCS-M5-10")].qty == 4
    assert by_pn[("jis:shcs_m5", "SHCS-M5-12")].qty == 2
    assert by_pn[("generic:insert_m3_5", "INSERT-M3-5")].qty == 4

    assert set(report.by_vendor()) == {"3D-PRINT", "GENERIC", "JIS", "MISUMI"}
    assert report.total_piece_count == 2 + 1 + 2 + 1 + 6 + 4 + 2 + 4

    # Export all 3 formats and verify parseability
    paths = report.write_all(tmp_path / "bom_out")
    rows = list(csv.DictReader(io.StringIO(paths["csv"].read_text(encoding="utf-8"))))
    assert len(rows) == report.total_unique_skus

    parsed_json = json.loads(paths["json"].read_text(encoding="utf-8"))
    assert parsed_json["summary"]["total_piece_count"] == report.total_piece_count

    md = paths["markdown"].read_text(encoding="utf-8")
    assert "# BOM — frame_rig" in md
    assert "HFS5-2020-200" in md
    assert "SHCS-M5-12" in md


def test_bom_cycle_detection_and_missing_fastener_modes(tmp_path: Path) -> None:
    """Verify circular fastener references raise ValueError and strict=False warns gracefully."""
    cat = tmp_path / "catalog"
    write_yaml(
        cat / "bom_only" / "demo" / "a" / "part.yaml",
        {
            "id": "demo:a",
            "name": "A",
            "vendor": "DEMO",
            "category": "other",
            "source": {"type": "bom_only"},
            "required_fasteners": [{"part_id": "demo:b", "qty": 1}],
        },
    )
    write_yaml(
        cat / "bom_only" / "demo" / "b" / "part.yaml",
        {
            "id": "demo:b",
            "name": "B",
            "vendor": "DEMO",
            "category": "other",
            "source": {"type": "bom_only"},
            "required_fasteners": [{"part_id": "demo:a", "qty": 1}],
        },
    )
    write_yaml(
        cat / "bom_only" / "demo" / "missing_ref" / "part.yaml",
        {
            "id": "demo:missing_ref",
            "name": "Missing Ref",
            "vendor": "DEMO",
            "category": "other",
            "source": {"type": "bom_only"},
            "required_fasteners": [{"part_id": "demo:ghost_bolt", "qty": 3}],
        },
    )

    reg = CatalogRegistry([cat])

    asm_cycle = MechAssembly("cycle", registry=reg)
    asm_cycle.add("demo:a")
    with pytest.raises(ValueError, match="Circular"):
        BomGenerator.from_assembly(asm_cycle)

    asm_missing = MechAssembly("missing", registry=reg)
    asm_missing.add("demo:missing_ref")
    with pytest.raises(PartNotFoundError):
        BomGenerator.from_assembly(asm_missing, strict=True)

    non_strict = BomGenerator.from_assembly(asm_missing, strict=False)
    assert len(non_strict.warnings) == 1
    assert any(i.part_id == "demo:ghost_bolt" and i.qty == 3 for i in non_strict.items)


def test_bom_computes_mass_for_parametric_density_fasteners(tmp_path: Path) -> None:
    """BUG-003: Parametric density-only fasteners expanded via required_fasteners get mass_g."""
    pytest.importorskip("build123d")
    cat = tmp_path / "catalog"
    bolt_dir = cat / "parametric" / "jis" / "demo_bolt"
    write_yaml(
        bolt_dir / "part.yaml",
        {
            "id": "jis:demo_bolt",
            "name": "Demo Parametric Bolt",
            "vendor": "JIS",
            "part_number": "BOLT-{length}",
            "category": "fastener",
            "source": {
                "type": "parametric",
                "file": "model.py",
                "default_params": {"length": 10.0},
            },
            "physical": {"density_g_cm3": 7.85},
        },
    )
    (bolt_dir / "model.py").write_text(
        "import build123d as b3d\n"
        "def build(length: float = 10.0):\n"
        "    return b3d.Box(10.0, 10.0, float(length))\n",
        encoding="utf-8",
    )

    write_yaml(
        cat / "bom_only" / "demo" / "bkt" / "part.yaml",
        {
            "id": "demo:bkt",
            "name": "Bracket Using Parametric Bolt",
            "vendor": "DEMO",
            "category": "bracket",
            "source": {"type": "bom_only"},
            "physical": {"mass_g": 15.0},
            "required_fasteners": [
                {"part_id": "jis:demo_bolt", "qty": 4, "params": {"length": 20}},
            ],
        },
    )

    reg = CatalogRegistry([cat], cache_dir=tmp_path / "cache")
    asm = MechAssembly("fastener_mass_test", registry=reg)
    asm.add("demo:bkt", name="b1")
    report = BomGenerator.from_assembly(asm)

    bolt_item = next(i for i in report.items if i.part_id == "jis:demo_bolt")
    # Volume = 10*10*20 = 2000 mm^3 = 2 cm^3 -> unit mass = 15.7 g, total (x4) = 62.8 g
    assert bolt_item.unit_mass_g == pytest.approx(15.7, rel=1e-3)
    assert bolt_item.total_mass_g == pytest.approx(62.8, rel=1e-3)
