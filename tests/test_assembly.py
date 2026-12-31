"""Unit tests for mechmake.assembly."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import export_raw_box_step, write_yaml

from mechmake import CatalogRegistry, MechAssembly

b3d = pytest.importorskip("build123d")


def _setup_demo_catalog(tmp_path: Path) -> CatalogRegistry:
    cat_dir = tmp_path / "catalog"
    cache_dir = tmp_path / "cache"

    # Base plate (parametric, 100x60x10 mm, top_center at Z=+5)
    base_dir = cat_dir / "parametric" / "demo" / "plate"
    write_yaml(
        base_dir / "part.yaml",
        {
            "id": "demo:plate",
            "name": "Demo Baseplate",
            "vendor": "DEMO",
            "part_number": "PLATE-100x60",
            "category": "frame",
            "source": {"type": "parametric", "file": "model.py", "entry": "build"},
            "physical": {"mass_g": 100.0, "color": [0.6, 0.62, 0.66]},
            "joints": {
                "mount_left": {"type": "rigid", "origin": [-25.0, 0.0, 5.0]},
                "mount_right": {"type": "rigid", "origin": [25.0, 0.0, 5.0]},
                "mount_overlap": {"type": "rigid", "origin": [0.0, 0.0, 0.0]},
            },
        },
    )
    (base_dir / "model.py").write_text(
        "import build123d as b3d\ndef build():\n    return b3d.Box(100.0, 60.0, 10.0)\n",
        encoding="utf-8",
    )

    # Custom 3DP bracket (20x10x40 mm, rotated 90 deg around X for flat printing -> Z height 10)
    dp_dir = cat_dir / "custom_3dp" / "custom_3dp" / "demo_bracket"
    write_yaml(
        dp_dir / "part.yaml",
        {
            "id": "custom_3dp:demo_bracket",
            "name": "Demo 3DP Bracket",
            "vendor": "3D-PRINT",
            "category": "mount",
            "source": {"type": "parametric", "file": "model.py", "entry": "build"},
            "physical": {"mass_g": 20.0, "color": [0.2, 0.55, 0.85]},
            "manufacturing": {
                "process": "fdm_3dp",
                "material": "PETG",
                "print_orientation": [90.0, 0.0, 0.0],
            },
            "joints": {
                "bottom": {"type": "rigid", "origin": [0.0, 0.0, 0.0]},
            },
        },
    )
    (dp_dir / "model.py").write_text(
        "import build123d as b3d\n"
        "def build():\n"
        "    return b3d.Pos(0.0, 0.0, 20.0) * b3d.Box(20.0, 10.0, 40.0)\n",
        encoding="utf-8",
    )

    # STEP part (20x20x20 box, real STEP present in cache)
    write_yaml(
        cat_dir / "step" / "demo" / "sensor" / "part.yaml",
        {
            "id": "demo:sensor",
            "name": "Demo STEP Sensor",
            "vendor": "DEMO",
            "part_number": "SENS-20",
            "category": "sensor",
            "source": {
                "type": "step",
                "file": "model.step",
                "transform": {"anchor": "bottom_center"},
                "fallback": {
                    "shape": "box",
                    "size_mm": [20.0, 20.0, 20.0],
                    "anchor": "bottom_center",
                },
            },
            "physical": {"mass_g": 30.0, "color": [0.85, 0.4, 0.15]},
            "joints": {"base": {"type": "rigid", "origin": [0.0, 0.0, 0.0]}},
        },
    )
    reg = CatalogRegistry([cat_dir], cache_dir=cache_dir)
    step_dest = reg.canonical_step_cache_path(reg.get("demo:sensor"))
    export_raw_box_step(step_dest, (20.0, 20.0, 20.0), (50.0, -30.0, 10.0))

    # BOM-only insert
    write_yaml(
        cat_dir / "bom_only" / "generic" / "insert_m3_5" / "part.yaml",
        {
            "id": "generic:insert_m3_5",
            "name": "M3 Insert",
            "vendor": "GENERIC",
            "category": "fastener",
            "source": {"type": "bom_only"},
            "physical": {"mass_g": 0.5},
        },
    )
    reg.reload()
    return reg


def test_assembly_attach_interference_pass_and_mass_com(tmp_path: Path) -> None:
    """Verify clean attachment passes interference check and computes accurate total mass & CoM."""
    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("clean_rig", registry=reg, mode="full")

    asm.add("demo:plate", name="base")
    asm.attach("base", "mount_left", "custom_3dp:demo_bracket", "bottom", name="bracket_l")
    asm.attach("base", "mount_right", "demo:sensor", "base", name="sensor_r")
    asm.add("generic:insert_m3_5", name="extra_insert")

    assert asm.get("sensor_r").is_proxy is False

    report = asm.check_interferences()
    assert report.passed is True
    assert report.hits == ()
    assert report.total_pairs == 3
    assert report.bbox_candidates == 0

    # Mass: plate(100g @ 0,0,0) + bracket(20g @ -25,0,25) + sensor(30g @ +25,0,15) + insert(0.5g)
    mass_rep = asm.compute_mass_properties()
    assert mass_rep.total_mass_g == pytest.approx(150.5, abs=1e-4)
    assert mass_rep.missing_mass_parts == ()
    assert mass_rep.center_of_mass_mm is not None
    expected_x = (100.0 * 0.0 + 20.0 * -25.0 + 30.0 * 25.0) / 150.0
    expected_z = (100.0 * 0.0 + 20.0 * 25.0 + 30.0 * 15.0) / 150.0
    assert mass_rep.center_of_mass_mm == pytest.approx((expected_x, 0.0, expected_z), abs=1e-2)


def test_assembly_detects_interference_and_respects_ignore_pairs(tmp_path: Path) -> None:
    """Verify colliding parts report positive intersection volume unless ignored."""
    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("clash_rig", registry=reg, mode="full")

    asm.add("demo:plate", name="base")
    # Mount sensor at Z=0 (center of baseplate Z=-5..+5) -> 20x20x5 = 2000 mm^3 overlap!
    asm.attach("base", "mount_overlap", "demo:sensor", "base", name="clashing_sensor")

    report = asm.check_interferences()
    assert report.passed is False
    assert len(report.hits) == 1
    assert report.hits[0].volume_mm3 == pytest.approx(2000.0, rel=1e-2)

    ignored_report = asm.check_interferences(ignore_pairs=[("base", "clashing_sensor")])
    assert ignored_report.passed is True


def test_assembly_proxy_mode_forces_proxy_even_when_step_exists(tmp_path: Path) -> None:
    """Verify mode='proxy' forces lightweight fallback Proxy for fast iteration."""
    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("proxy_rig", registry=reg, mode="proxy")

    asm.add("demo:plate", name="base")
    sensor = asm.attach("base", "mount_right", "demo:sensor", "base", name="sensor_r")
    assert sensor.is_proxy is True
    assert asm.check_interferences().passed is True


def test_assembly_export_all_and_3dp_stl_bed_grounding(tmp_path: Path) -> None:
    """Verify export_all writes STEP, GLB, and print-oriented Z=0 grounded 3DP STL cleanly."""
    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("export_rig", registry=reg, mode="full")

    asm.add("demo:plate", name="base")
    bracket = asm.attach("base", "mount_left", "custom_3dp:demo_bracket", "bottom", name="bkt")
    asm.attach("base", "mount_right", "demo:sensor", "base", name="sensor")

    before_bb = bracket.part.bounding_box()
    out_dir = tmp_path / "build_out"
    summary = asm.export_all(out_dir)

    assert summary.step_path is not None and summary.step_path.stat().st_size > 0
    assert summary.glb_path is not None and summary.glb_path.stat().st_size > 0
    assert set(summary.stl_paths) == {"bkt"}
    stl_path = summary.stl_paths["bkt"]
    assert stl_path.stat().st_size > 0

    # Exporting oriented STL must NOT mutate the assembled part's position.
    after_bb = bracket.part.bounding_box()
    assert after_bb.min.X == pytest.approx(before_bb.min.X, abs=1e-4)
    assert after_bb.min.Z == pytest.approx(before_bb.min.Z, abs=1e-4)

    # Re-import STL and confirm print_orientation [90,0,0] laid the 40mm height flat (Z: 0..10)
    # and centered X/Y at origin on the print bed.
    mesh = b3d.import_stl(str(stl_path))
    mbb = mesh.bounding_box()
    assert mbb.min.Z == pytest.approx(0.0, abs=1e-2)
    assert mbb.max.Z == pytest.approx(10.0, abs=1e-2)
    assert mbb.size.X == pytest.approx(20.0, abs=1e-2)
    assert mbb.size.Y == pytest.approx(40.0, abs=1e-2)
    assert (mbb.min.X + mbb.max.X) / 2.0 == pytest.approx(0.0, abs=1e-2)
    assert (mbb.min.Y + mbb.max.Y) / 2.0 == pytest.approx(0.0, abs=1e-2)


def test_add_composes_location_preserving_parametric_offset(tmp_path: Path) -> None:
    """BUG-012: add(location=...) must preserve internal Pos(...) offset on parametric parts."""
    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("bug012_rig", registry=reg, mode="full")

    # demo_bracket is `Pos(0, 0, 20) * Box(20, 10, 40)` -> local Z spans 0..40.
    inst = asm.add(
        "custom_3dp:demo_bracket",
        name="shifted_bkt",
        location=b3d.Pos(100.0, 50.0, 10.0),
    )
    bb = inst.part.bounding_box()
    assert (bb.min.X, bb.max.X) == pytest.approx((90.0, 110.0), abs=1e-3)
    assert (bb.min.Y, bb.max.Y) == pytest.approx((45.0, 55.0), abs=1e-3)
    assert (bb.min.Z, bb.max.Z) == pytest.approx((10.0, 50.0), abs=1e-3)


def test_attach_rot_deg_and_offset_mm_in_joint_frame(tmp_path: Path) -> None:
    """BUG-005: attach(rot_deg=..., offset_mm=...) rotates/shifts around the joint frame."""
    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("bug005_rig", registry=reg, mode="full")

    asm.add("demo:plate", name="base")
    # Normal attach: demo_bracket (20 in X, 10 in Y, 40 in Z) at mount_left (-25, 0, 5)
    # With rot_deg=(0, 0, 90) and offset_mm=(0, 0, 5), X/Y swap (10 in X, 20 in Y) and Z shifts +5!
    bkt = asm.attach(
        "base",
        "mount_left",
        "custom_3dp:demo_bracket",
        "bottom",
        name="rotated_bkt",
        rot_deg=(0.0, 0.0, 90.0),
        offset_mm=(0.0, 0.0, 5.0),
    )
    bb = bkt.part.bounding_box()
    assert (bb.min.X, bb.max.X) == pytest.approx((-30.0, -20.0), abs=1e-3)
    assert (bb.min.Y, bb.max.Y) == pytest.approx((-10.0, 10.0), abs=1e-3)
    assert (bb.min.Z, bb.max.Z) == pytest.approx((10.0, 50.0), abs=1e-3)
    assert asm.check_interferences().passed is True


def test_add_subassembly_non_destructive_and_skips_internal_pairs(tmp_path: Path) -> None:
    """BUG-010: add_subassembly merges cleanly without mutating source and skips internal pairs."""
    reg = _setup_demo_catalog(tmp_path)

    sub = MechAssembly("unit", registry=reg, mode="full")
    sub.add("demo:plate", name="base")
    sub.attach("base", "mount_left", "custom_3dp:demo_bracket", "bottom", name="bkt")
    sub.attach("base", "mount_right", "demo:sensor", "base", name="sensor")
    orig_bb = sub.get("base").part.bounding_box()

    parent = MechAssembly("cell", registry=reg, mode="full")
    parent.add_subassembly(sub, prefix="u1", location=b3d.Pos(0.0, 0.0, 0.0))
    parent.add_subassembly(sub, prefix="u2", location=b3d.Pos(150.0, 0.0, 0.0))

    # Source subassembly must not be mutated.
    after_bb = sub.get("base").part.bounding_box()
    assert after_bb.min.X == pytest.approx(orig_bb.min.X, abs=1e-4)

    assert len(parent) == 6
    # 6 parts -> 15 total pairs; 2 subassemblies * 3 internal pairs = 6 skipped!
    rep = parent.check_interferences()
    assert rep.passed is True
    assert rep.total_pairs == 15
    assert rep.skipped_internal_pairs == 6

    # Inter-subassembly clash must still be caught even with skip_internal_interference=True!
    clash = MechAssembly("clash_cell", registry=reg, mode="full")
    clash.add_subassembly(sub, prefix="u1", location=b3d.Pos(0.0, 0.0, 0.0))
    clash.add_subassembly(sub, prefix="u2", location=b3d.Pos(20.0, 0.0, 0.0))
    clash_rep = clash.check_interferences()
    assert clash_rep.passed is False
    assert clash_rep.skipped_internal_pairs == 6
    assert len(clash_rep.hits) > 0


def test_export_all_deduplicates_3dp_stls_and_writes_manifest(tmp_path: Path) -> None:
    """BUG-007: Duplicate 3DP parts export one deduplicated STL + manifest.json with qty."""
    import json

    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("multi_3dp", registry=reg, mode="full")
    asm.add("demo:plate", name="base")
    asm.attach("base", "mount_left", "custom_3dp:demo_bracket", "bottom", name="bkt_l")
    asm.attach("base", "mount_right", "custom_3dp:demo_bracket", "bottom", name="bkt_r")

    summary = asm.export_all(tmp_path / "out_dedup", export_step=False, export_glb=False)
    assert list(summary.stl_paths) == ["demo_bracket_x2"]
    assert summary.stl_paths["demo_bracket_x2"].name == "demo_bracket_x2.stl"
    assert summary.stl_manifest_path is not None and summary.stl_manifest_path.is_file()

    manifest = json.loads(summary.stl_manifest_path.read_text(encoding="utf-8"))
    assert len(manifest) == 1
    assert manifest[0]["qty"] == 2
    assert manifest[0]["instances"] == ["bkt_l", "bkt_r"]

    # Opt-out deduplicate_stl=False keeps per-instance files
    legacy = asm.export_all(
        tmp_path / "out_legacy",
        export_step=False,
        export_glb=False,
        deduplicate_stl=False,
    )
    assert set(legacy.stl_paths) == {"bkt_l", "bkt_r"}


def test_check_connectivity_detects_floating_parts(tmp_path: Path) -> None:
    """BUG-008: check_connectivity flags floating/unsupported parts while passing connected rigs."""
    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("conn_rig", registry=reg, mode="full")
    asm.add("demo:plate", name="base")
    asm.attach("base", "mount_left", "custom_3dp:demo_bracket", "bottom", name="bkt")
    asm.attach("base", "mount_right", "demo:sensor", "base", name="sensor")

    connected_rep = asm.check_connectivity()
    assert connected_rep.connected is True
    assert connected_rep.component_count == 1
    assert connected_rep.floating_parts == ()

    # Add a floating sensor 100 mm in mid-air -> interference still PASSES, connectivity FLAGS it!
    asm.add("demo:sensor", name="floating_sensor", location=b3d.Pos(0.0, 0.0, 100.0))
    assert asm.check_interferences().passed is True

    floating_rep = asm.check_connectivity()
    assert floating_rep.connected is False
    assert floating_rep.component_count == 2
    assert floating_rep.floating_parts == ("floating_sensor",)


def test_reference_objects_excluded_from_bom_mass_stl_but_checked_for_clearance(
    tmp_path: Path,
) -> None:
    """FEAT-001: reference=True excluded from BOM/mass/STL/connectivity, kept in clearance."""
    from mechmake import BomGenerator
    from mechmake.renderer import _tessellate_assembly

    reg = _setup_demo_catalog(tmp_path)
    asm = MechAssembly("ref_rig", registry=reg, mode="full")
    asm.add("demo:plate", name="base")
    # Add a floating reference 3DP bracket far away (must NOT enter BOM, mass, STL, connectivity!)
    asm.add(
        "custom_3dp:demo_bracket",
        name="ref_human",
        location=b3d.Pos(200.0, 0.0, 50.0),
        reference=True,
    )

    # Mass & CoM reflect ONLY `base` (100g), excluding `ref_human` (20g)
    mass = asm.compute_mass_properties()
    assert mass.total_mass_g == pytest.approx(100.0, abs=1e-4)
    assert asm.compute_mass_properties(include_references=True).total_mass_g == pytest.approx(
        120.0, abs=1e-4
    )

    # BOM excludes `ref_human` by default
    bom = BomGenerator.from_assembly(asm)
    assert [i.part_id for i in bom.items] == ["demo:plate"]
    assert len(BomGenerator.from_assembly(asm, include_references=True).items) == 2

    # Connectivity excludes floating `ref_human` by default
    assert asm.check_connectivity().connected is True

    # STL export skips reference 3DP parts
    exp = asm.export_all(tmp_path / "ref_export", export_step=False, export_glb=False)
    assert exp.stl_paths == {}

    # Renderer shows `[ref]` by default and hides it when `hide_references=True`
    meshes_all, legend_all = _tessellate_assembly(asm)
    assert len(meshes_all) == 2
    assert any("[ref]" in lbl for lbl, _ in legend_all)
    meshes_no_ref, _ = _tessellate_assembly(asm, hide_references=True)
    assert len(meshes_no_ref) == 1

    # Interference check INCLUDES reference objects by default and tags `involves_reference=True`
    asm.add("demo:sensor", name="ref_clash", location=b3d.Pos(0.0, 0.0, 0.0), reference=True)
    rep = asm.check_interferences()
    assert rep.passed is False
    assert rep.hits[0].involves_reference is True
    assert asm.check_interferences(include_references=False).passed is True
