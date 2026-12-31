"""Comprehensive end-to-end integration tests covering all Engine v0.2 bugfixes (BUG-001..014)."""

from __future__ import annotations

import csv
import importlib.util
import io
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from conftest import export_raw_box_step, write_yaml
from PIL import Image

from mechmake import (
    BomGenerator,
    CatalogRegistry,
    MechAssembly,
    format_mass,
    render_four_view,
    render_zoom_view,
)
from mechmake.registry import REPO_ROOT
from mechmake.renderer import _format_mode_tag, _tessellate_assembly

b3d = pytest.importorskip("build123d")


def _load_example(rel_path: str, module_name: str) -> Any:
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_e2e_desktop_cell_pipeline_all_bugfixes_together(tmp_path: Path) -> None:
    """Full end-to-end benchtop cell exercising BUG-001..BUG-014 together in one pipeline."""
    # Overlay custom test parts on top of the real repo catalog
    overlay = tmp_path / "overlay_cat"

    # 1) Parametric lug with internal Pos(...) offset (BUG-012) & outward +X protrusion (BUG-004)
    lug_dir = overlay / "parametric" / "itest" / "offset_lug"
    write_yaml(
        lug_dir / "part.yaml",
        {
            "id": "itest:offset_lug",
            "name": "3DP Offset Slot Lug",
            "vendor": "3D-PRINT",
            "part_number": "ITEST-LUG",
            "category": "mount",
            "source": {"type": "parametric", "file": "model.py"},
            "physical": {"mass_g": 8.0, "color": [0.92, 0.22, 0.22]},
            "manufacturing": {
                "process": "fdm_3dp",
                "material": "PETG",
                "print_orientation": [0.0, 90.0, 0.0],
            },
            "joints": {"mount": {"type": "rigid", "origin": [0.0, 0.0, 0.0]}},
        },
    )
    (lug_dir / "model.py").write_text(
        "import build123d as b3d\n"
        "def build():\n"
        "    return b3d.Pos(7.5, 0.0, 0.0) * b3d.Box(15.0, 12.0, 12.0)\n",
        encoding="utf-8",
    )

    # 2) Real STEP + Proxy pair to exercise Mixed header (BUG-002) deterministically
    for slug in ("real_cam", "proxy_imu"):
        write_yaml(
            overlay / "step" / "itest" / slug / "part.yaml",
            {
                "id": f"itest:{slug}",
                "name": f"Sensor {slug}",
                "vendor": "ITEST",
                "category": "sensor",
                "source": {
                    "type": "step",
                    "file": "model.step",
                    "transform": {"anchor": "bottom_center"},
                    "fallback": {
                        "shape": "box",
                        "size_mm": [16.0, 16.0, 12.0],
                        "anchor": "bottom_center",
                    },
                },
                "physical": {"mass_g": 12.0, "color": [0.15, 0.78, 0.35]},
                "joints": {"base": {"type": "rigid", "origin": [0.0, 0.0, 0.0]}},
            },
        )

    # 3) Translucent safety glass panel (BUG-009)
    glass_dir = overlay / "parametric" / "itest" / "clear_guard"
    write_yaml(
        glass_dir / "part.yaml",
        {
            "id": "itest:clear_guard",
            "name": "Clear Polycarbonate Guard",
            "vendor": "GENERIC",
            "category": "enclosure",
            "source": {"type": "parametric", "file": "model.py"},
            "physical": {"mass_g": 45.0, "color": [0.55, 0.78, 0.92, 0.35]},
        },
    )
    (glass_dir / "model.py").write_text(
        "import build123d as b3d\n"
        "def build():\n"
        "    align = (b3d.Align.MIN, b3d.Align.MIN, b3d.Align.MIN)\n"
        "    return b3d.Box(260.0, 5.0, 160.0, align=align)\n",
        encoding="utf-8",
    )

    cache_dir = tmp_path / "cache"
    reg = CatalogRegistry([REPO_ROOT / "catalog", overlay], cache_dir=cache_dir)
    export_raw_box_step(
        reg.canonical_step_cache_path(reg.get("itest:real_cam")),
        (16.0, 16.0, 12.0),
        (10.0, 20.0, 30.0),
    )

    # --- Subassembly A: 2020 Portal with both slot_px & slot_nx (BUG-004) + rot_deg (BUG-005) ---
    sub_portal = MechAssembly("portal_unit", registry=reg, mode="full", allow_proxy=True)
    sub_portal.add(
        "misumi:hfs5_2020", name="post_l", length=180.0, location=b3d.Pos(10.0, 0.0, 0.0)
    )
    sub_portal.add(
        "misumi:hfs5_2020", name="post_r", length=180.0, location=b3d.Pos(190.0, 0.0, 0.0)
    )
    sub_portal.add(
        "misumi:hfs5_2020",
        name="top_bar",
        length=200.0,
        location=b3d.Pos(0.0, 0.0, 190.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    sub_portal.add(
        "misumi:hblfsn5",
        name="bkt_l",
        location=b3d.Pos(20.0, 0.0, 180.0) * b3d.Rot(180.0, 0.0, 0.0),
    )
    sub_portal.add(
        "misumi:hblfsn5",
        name="bkt_r",
        location=b3d.Pos(180.0, 0.0, 180.0) * b3d.Rot(0.0, 180.0, 0.0),
    )
    # Attach outward lugs on opposite slots (+X and -X) and verify zero beam penetration (BUG-004)
    sub_portal.attach(
        "post_l", "slot_nx", "itest:offset_lug", "mount", name="lug_outer_l", position=90.0
    )
    sub_portal.attach(
        "post_r", "slot_px", "itest:offset_lug", "mount", name="lug_outer_r", position=90.0
    )
    # Attach Z-up sensor flush onto top_bar's downward +X slot using rot_deg=(0, 90, 0) (BUG-005)!
    sub_portal.attach(
        "top_bar",
        "slot_px",
        "itest:real_cam",
        "base",
        name="top_cam",
        position=100.0,
        rot_deg=(0.0, 90.0, 0.0),
        offset_mm=(0.0, 0.0, 0.0),
    )
    assert sub_portal.check_interferences().passed is True
    assert sub_portal.check_connectivity().connected is True

    # --- Subassembly B: Pan-Tilt with NEGATIVE angle -45 deg (BUG-006) ---
    mod_pt = _load_example("examples/stress_02_pan_tilt/build.py", "itest_pt")
    sub_pt = mod_pt.build_pan_tilt(pan_deg=-45.0, tilt_deg=-35.0, mode="proxy", registry=reg)
    assert sub_pt.check_interferences().passed is True

    # --- Parent Desktop Cell: merge verified subassemblies (BUG-010) onto bench ---
    cell = MechAssembly("itest_desktop_cell", registry=reg, mode="full", allow_proxy=True)
    cell.add(
        "generic:panel_sheet",
        name="base_deck",
        width=500.0,
        height=300.0,
        thickness=12.0,
        location=b3d.Pos(0.0, 0.0, 0.0),
    )
    # Direct add of parametric Pos*Box part (BUG-012) resting cleanly on Z=12 deck
    direct_lug = cell.add(
        "itest:offset_lug",
        name="deck_lug",
        location=b3d.Pos(440.0, 240.0, 18.0),
    )
    assert direct_lug.part.bounding_box().min.Z == pytest.approx(12.0, abs=1e-3)

    cell.add_subassembly(
        sub_portal,
        prefix="gantry",
        location=b3d.Pos(40.0, 150.0, 12.0),
        skip_internal_interference=True,
    )
    cell.add_subassembly(
        sub_pt,
        prefix="robot",
        location=b3d.Pos(360.0, 150.0, 12.0),
        skip_internal_interference=True,
    )
    cell.add("itest:proxy_imu", name="deck_imu", location=b3d.Pos(440.0, 80.0, 12.0))
    cell.add("itest:clear_guard", name="front_guard", location=b3d.Pos(10.0, 5.0, 12.0))

    # 1. Interference passes & skips verified internal pairs (BUG-010)
    inter = cell.check_interferences()
    assert inter.passed is True, f"Unexpected interference: {inter.hits}"
    assert inter.skipped_internal_pairs > 0

    # 2. Connectivity passes for fully grounded desktop cell (BUG-008)
    conn = cell.check_connectivity()
    assert conn.connected is True, f"Unexpected floating parts: {conn.floating_parts}"

    # 3. BOM expands fasteners & computes non-null mass for parametric jis:shcs_m5 (BUG-003)
    bom = BomGenerator.from_assembly(cell)
    m5_items = [i for i in bom.items if i.part_id == "jis:shcs_m5"]
    assert m5_items, "Expected jis:shcs_m5 expanded from misumi:hblfsn5"
    assert all(i.unit_mass_g is not None and i.unit_mass_g > 0.0 for i in m5_items)
    bom_paths = bom.write_all(tmp_path / "bom")
    csv_rows = list(csv.DictReader(io.StringIO(bom_paths["csv"].read_text(encoding="utf-8"))))
    assert len(csv_rows) == bom.total_unique_skus
    md_text = bom_paths["markdown"].read_text(encoding="utf-8")
    assert format_mass(bom.total_mass_g) in md_text

    # 4. Export STEP/GLB + deduplicated 3DP STLs with manifest (BUG-007)
    exp = cell.export_all(tmp_path / "cad")
    assert exp.step_path is not None and exp.step_path.stat().st_size > 0
    assert exp.glb_path is not None and exp.glb_path.stat().st_size > 0
    assert "offset_lug_x3" in exp.stl_paths
    assert exp.stl_manifest_path is not None and exp.stl_manifest_path.is_file()
    manifest = json.loads(exp.stl_manifest_path.read_text(encoding="utf-8"))
    lug_entry = next(m for m in manifest if m["part_id"] == "itest:offset_lug")
    assert lug_entry["qty"] == 3
    # Verify exported STL is grounded at Z=0
    stl_mesh = b3d.import_stl(str(exp.stl_paths["offset_lug_x3"]))
    assert stl_mesh.bounding_box().min.Z == pytest.approx(0.0, abs=1e-2)

    # 5. Renderer checks: Mixed tag (BUG-002), grouped legend (BUG-001),
    #    hide_parts & six-view (BUG-009), zoom view on tiny sensor (BUG-014)
    assert "Mixed:" in _format_mode_tag(cell)
    _, legend = _tessellate_assembly(cell, group_legend=True)
    assert len(legend) < len(cell)

    four_png = render_four_view(cell, tmp_path / "four.png", panel_size=(320, 240))
    six_png = render_four_view(
        cell,
        tmp_path / "six_hidden.png",
        panel_size=(240, 180),
        views="six",
        hide_parts=["front_guard"],
    )
    zoom_png = render_zoom_view(
        cell,
        tmp_path / "zoom_cam.png",
        target="gantry_top_cam",
        padding_mm=20.0,
        panel_size=(240, 180),
    )
    assert Image.open(four_png).size[0] == 640
    assert Image.open(six_png).size[0] == 720
    assert float(np.asarray(Image.open(zoom_png)).std()) > 15.0


def test_e2e_stress_builds_01_to_05_regression(tmp_path: Path) -> None:
    """Regression suite running real Stress Builds 01-05 end-to-end against Engine v0.2."""
    reg = CatalogRegistry([REPO_ROOT / "catalog"], cache_dir=tmp_path / "empty_cache")

    # Build 01: Gantry jig — must still pass interference & connectivity cleanly
    mod_01 = _load_example("examples/stress_01_gantry_jig/build.py", "itest_s01")
    asm_01 = mod_01.build_gantry_jig(slide_pos_mm=110.0, mode="proxy", registry=reg)
    assert asm_01.check_interferences().passed is True
    assert asm_01.check_connectivity().connected is True

    # Build 02: Pan-Tilt — negative pan_deg=-45.0 now works natively (BUG-006)
    mod_02 = _load_example("examples/stress_02_pan_tilt/build.py", "itest_s02")
    asm_02 = mod_02.build_pan_tilt(pan_deg=-45.0, tilt_deg=-75.0, mode="proxy", registry=reg)
    assert asm_02.check_interferences().passed is True

    # Build 03: Conveyor — BUG-007 deduplicates 4 pillows + 2 rollers into 2 STL files;
    # BUG-008 catches the unmounted drive_nema17 floating outside the front bearing!
    mod_03 = _load_example("examples/stress_03_conveyor/build.py", "itest_s03")
    asm_03 = mod_03.build_conveyor(mode="proxy", registry=reg)
    assert asm_03.check_interferences().passed is True
    conn_03 = asm_03.check_connectivity(contact_margin_mm=0.5)
    assert conn_03.connected is False
    assert "drive_nema17" in conn_03.floating_parts
    exp_03 = asm_03.export_all(tmp_path / "s03_stl", export_step=False, export_glb=False)
    assert set(exp_03.stl_paths) == {"bearing_608_pillow_x4", "conveyor_roller_x2"}

    # Build 04: Control Box — BUG-009 hide_parts=['box_lid'] reveals interior boards on closed build
    mod_04 = _load_example("examples/stress_04_control_box/build.py", "itest_s04")
    asm_04 = mod_04.build_control_box(include_lid=True, mode="proxy", registry=reg)
    assert asm_04.check_interferences().passed is True
    p_closed = render_four_view(asm_04, tmp_path / "s04_closed.png", panel_size=(240, 180))
    p_open = render_four_view(
        asm_04,
        tmp_path / "s04_hidden_lid.png",
        panel_size=(240, 180),
        hide_parts=["box_lid"],
        views="six",
    )
    assert Image.open(p_closed).size[0] == 480
    assert Image.open(p_open).size[0] == 720

    # Build 05: Mini Factory Cell — interference passes, BOM computes shcs_m5 mass, grouped legend
    mod_05 = _load_example("examples/stress_05_factory_cell/build.py", "itest_s05")
    asm_05 = mod_05.build_factory_cell(mode="proxy", registry=reg)
    assert asm_05.check_interferences().passed is True
    bom_05 = BomGenerator.from_assembly(asm_05)
    shcs_rows = [i for i in bom_05.items if i.part_id == "jis:shcs_m5"]
    assert shcs_rows and all(i.total_mass_g is not None for i in shcs_rows)
    _, leg_05 = _tessellate_assembly(asm_05, group_legend=True)
    assert len(leg_05) <= 15  # compacted from 39 instances


def test_e2e_large_scale_asrs_and_shed_with_zoom_and_kg_formatting(tmp_path: Path) -> None:
    """Integration test on large-scale Build 07 (ASRS) & Build 08 (Aluminum Shed)."""
    reg = CatalogRegistry([REPO_ROOT / "catalog"], cache_dir=tmp_path / "empty_cache")

    # Build 07: 72-part ASRS rack (>300 kg)
    mod_07 = _load_example("examples/stress_07_asrs_rack/build.py", "itest_s07")
    asm_07 = mod_07.build_asrs_rack(mode="proxy", registry=reg)
    assert asm_07.check_interferences().passed is True
    bom_07 = BomGenerator.from_assembly(asm_07)
    assert "kg" in bom_07.to_markdown()
    png_07 = render_four_view(asm_07, tmp_path / "s07.png", panel_size=(320, 240))
    # Compact grouped legend keeps total PNG height tight (< 750 px for 320x240 panels)
    assert Image.open(png_07).size[1] < 750

    # Build 08: 46-part gable-roof aluminum shed (45 deg braces + 24 deg rafters)
    mod_08 = _load_example("examples/stress_08_aluminum_shed/build.py", "itest_s08")
    asm_08 = mod_08.build_aluminum_shed(mode="proxy", registry=reg)
    assert asm_08.check_interferences().passed is True
    zoom_08 = render_zoom_view(
        asm_08,
        tmp_path / "s08_zoom_op.png",
        target="operator_inside",
        padding_mm=150.0,
        panel_size=(240, 180),
        hide_parts=["roof_panel_*"],
    )
    assert Image.open(zoom_08).size[0] == 480


def test_e2e_negative_error_paths_and_inter_subassembly_clash(tmp_path: Path) -> None:
    """Negative integration tests: inter-group clash, floating subassembly, invalid inputs."""
    reg = CatalogRegistry([REPO_ROOT / "catalog"], cache_dir=tmp_path / "empty_cache")
    mod_01 = _load_example("examples/stress_01_gantry_jig/build.py", "itest_s01_neg")
    sub = mod_01.build_gantry_jig(mode="proxy", registry=reg)

    # 1. Two verified subassemblies colliding -> must STILL fail interference!
    clash = MechAssembly("clash_test", registry=reg, mode="proxy")
    clash.add_subassembly(sub, prefix="a", location=b3d.Pos(0.0, 0.0, 0.0))
    clash.add_subassembly(sub, prefix="b", location=b3d.Pos(50.0, 0.0, 0.0))
    rep = clash.check_interferences(skip_verified_groups=True)
    assert rep.passed is False
    assert rep.skipped_internal_pairs > 0
    assert len(rep.hits) > 0

    # 2. Two separated subassemblies -> interference passes, connectivity flags 2 components!
    sep = MechAssembly("sep_test", registry=reg, mode="proxy")
    sep.add_subassembly(sub, prefix="a", location=b3d.Pos(0.0, 0.0, 0.0))
    sep.add_subassembly(sub, prefix="b", location=b3d.Pos(500.0, 0.0, 0.0))
    assert sep.check_interferences().passed is True
    conn = sep.check_connectivity()
    assert conn.connected is False
    assert conn.component_count == 2
    assert len(conn.floating_parts) == len(sub)

    # 3. Unmatched zoom target raises clear ValueError
    with pytest.raises(ValueError, match="No visible parts matched"):
        render_zoom_view(sep, tmp_path / "bad_zoom.png", target="does_not_exist_*")

    # 4. Out-of-range LinearJoint slide position raises clear ValueError
    bad_slide = MechAssembly("bad_slide", registry=reg, mode="proxy")
    bad_slide.add("misumi:hfs5_2020", name="rail", length=100.0)
    with pytest.raises(ValueError, match="position"):
        bad_slide.attach(
            "rail",
            "slot_px",
            "custom_3dp:gantry_camera_carrier",
            "slot_mount",
            position=500.0,
        )


def test_e2e_desktop_conveyor_tensioner_sweep_connectivity_and_bom(tmp_path: Path) -> None:
    """Desktop conveyor passes interference & zero-floating connectivity across +/-10mm travel."""
    reg = CatalogRegistry([REPO_ROOT / "catalog"])
    mod = _load_example("examples/desktop_conveyor/build.py", "itest_desktop_conveyor")

    for offset in (-10.0, 0.0, 10.0):
        asm = mod.build_desktop_conveyor(tension_offset_mm=offset, mode="full", registry=reg)
        # Single-box NEMA-17 Proxy covers the shaft zone (Z=35..55); ignore only on fresh clones
        # where the real STEP isn't cached yet (real STEP passes with zero ignored pairs!).
        ignore = (
            [
                ("drive_nema17", "motor_mount"),
                ("drive_nema17", "pulley_motor_20t"),
                ("drive_nema17", "belt_gt2_200"),
            ]
            if asm.get("drive_nema17").is_proxy
            else []
        )
        inter = asm.check_interferences(ignore_pairs=ignore)
        assert inter.passed is True, f"Collision at tension_offset={offset}: {inter.hits}"
        conn = asm.check_connectivity(contact_margin_mm=0.6)
        assert conn.connected is True, f"Floating parts at {offset}: {conn.floating_parts}"

    nominal = mod.build_desktop_conveyor(tension_offset_mm=0.0, mode="full", registry=reg)
    bom = BomGenerator.from_assembly(nominal)
    part_ids = {i.part_id for i in bom.items}
    assert {
        "misumi:hfs5_2020",
        "misumi:psfj8",
        "misumi:hfc5_2020",
        "generic:gt2_pulley",
        "generic:belt_loop",
        "generic:shaft_collar",
        "generic:rubber_foot",
        "generic:bearing_608",
        "jis:shcs_m3",
        "jis:shcs_m5",
        "jis:set_screw_m3",
        "jis:hex_nut_m5",
        "jis:washer_m5",
    }.issubset(part_ids)
    assert all(i.unit_mass_g is not None and i.unit_mass_g > 0.0 for i in bom.items)

    exp = nominal.export_all(tmp_path / "conv_out", export_step=False, export_glb=False)
    assert set(exp.stl_paths) == {
        "conveyor_drive_pillow_x2",
        "conveyor_crown_roller_x2",
        "motor_mount",
        "conveyor_tensioner_pillow_x2",
        "conveyor_bed_support_x2",
    }


def test_e2e_gt3_sim_cockpit_lhd_rhd_and_reference_bom(tmp_path: Path) -> None:
    """GT3 4080/4040 cockpit + triple monitors passes clearance (LHD & RHD) and FEAT-001 BOM."""
    reg = CatalogRegistry([REPO_ROOT / "catalog"], cache_dir=tmp_path / "empty_cache")
    mod = _load_example("examples/gt3_sim_cockpit/build.py", "itest_gt3_cockpit")

    for side in ("lhd", "rhd"):
        rig = mod.build_gt3_cockpit(
            drive_side=side,
            include_triple_monitors=True,
            include_references=True,
            mode="full",
            registry=reg,
        )
        # Zero collision even WITH seated 172cm driver, bucket seat, DD wheel, pedals, & 3 monitors
        inter = rig.check_interferences(include_references=True)
        assert inter.passed is True, f"Collision on GT3 cockpit ({side}): {inter.hits}"

        # Structural connectivity: exactly 2 independent floor-standing units (cockpit + monitor)
        conn = rig.check_connectivity(contact_margin_mm=1.0, include_references=False)
        assert conn.component_count == 2

    # Verify FEAT-001: reference gear & driver excluded from procurement BOM & bare rig mass!
    rig_lhd = mod.build_gt3_cockpit(drive_side="lhd", mode="full", registry=reg)
    bom_rig = BomGenerator.from_assembly(rig_lhd, include_references=False)
    bom_ids = {i.part_id for i in bom_rig.items}
    assert {
        "misumi:hfs8_4080",
        "misumi:shpt8_4080",
        "generic:triple_monitor_hinge",
        "generic:vesa_mount_100",
        "generic:leveling_foot_m8",
        "misumi:hfc8_4040",
        "misumi:hfc8_4080",
        "jis:shcs_m4",
        "jis:shcs_m8",
        "jis:washer_m8",
    }.issubset(bom_ids)
    # Must NOT contain driver, seat, wheelbase, pedals, shifter, or monitors!
    for ref_id in (
        "generic:human_operator",
        "generic:bucket_seat",
        "generic:dd_wheelbase",
        "generic:racing_pedals",
        "generic:sim_shifter_handbrake",
        "generic:gaming_monitor",
    ):
        assert ref_id not in bom_ids

    bare_mass = rig_lhd.compute_mass_properties(include_references=False).total_mass_g
    loaded_mass = rig_lhd.compute_mass_properties(include_references=True).total_mass_g
    assert loaded_mass > bare_mass + 25000.0
