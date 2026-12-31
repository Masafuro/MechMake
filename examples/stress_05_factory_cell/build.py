"""Stress Build 05: Integrated Mini Factory Cell (Table + Conveyor + Gantry + Control Box).

Intentionally exercises merging multiple independent MechAssemblies onto one base table
using the current API (exposing the lack of native subassembly mounting / prefixing).
"""

from __future__ import annotations

import importlib.util
import json
import time
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view
from mechmake.registry import REPO_ROOT


def _load_example_module(rel_path: str, name: str) -> Any:
    path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _merge_subassembly_manually(
    target: MechAssembly,
    sub: MechAssembly,
    *,
    prefix: str,
    offset: b3d.Location,
) -> None:
    """Workaround showing current friction (BUG-010): no native `add_subassembly()` API."""
    for inst in sub.instances:
        if inst.part is not None:
            inst.part.location = offset * inst.part.location
        target.add(
            inst.loaded,
            name=f"{prefix}_{inst.instance_name}",
            note=inst.note,
        )


def build_factory_cell(
    *,
    mode: BuildMode = "full",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Combine a 2020 base table with Build 03 conveyor, Build 01 gantry, and Build 04 box."""
    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    cell = MechAssembly("stress_05_factory_cell", registry=reg, mode=mode, fetch=False)

    # 2020 Base table frame: X=0..480, Y=0..310, Z=0..20
    table_w = 480.0
    table_d = 310.0
    cell.add(
        "misumi:hfs5_2020",
        name="tbl_front",
        length=table_w,
        location=b3d.Pos(0.0, 10.0, 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    cell.add(
        "misumi:hfs5_2020",
        name="tbl_rear",
        length=table_w,
        location=b3d.Pos(0.0, table_d - 10.0, 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    cell.add(
        "misumi:hfs5_2020",
        name="tbl_left",
        length=table_d - 40.0,
        location=b3d.Pos(10.0, 20.0, 10.0) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    cell.add(
        "misumi:hfs5_2020",
        name="tbl_right",
        length=table_d - 40.0,
        location=b3d.Pos(table_w - 10.0, 20.0, 10.0) * b3d.Rot(-90.0, 0.0, 0.0),
    )

    # Sub-unit A: Mini belt conveyor (Build 03) along front of table (X=40..440, Y=70..180, Z=20)
    mod_conv = _load_example_module("examples/stress_03_conveyor/build.py", "stress_03_mod")
    sub_conv = mod_conv.build_conveyor(
        length_mm=400.0, rail_spacing_mm=110.0, mode=mode, registry=reg
    )
    _merge_subassembly_manually(
        cell,
        sub_conv,
        prefix="conv",
        offset=b3d.Pos(40.0, 75.0, 20.0),
    )

    # Sub-unit B: Camera inspection gantry (Build 01) on rear-left inspection bay (Y=265, Z=20)
    mod_gantry = _load_example_module("examples/stress_01_gantry_jig/build.py", "stress_01_mod")
    sub_gantry = mod_gantry.build_gantry_jig(slide_pos_mm=110.0, mode=mode, registry=reg)
    _merge_subassembly_manually(
        cell,
        sub_gantry,
        prefix="jig",
        offset=b3d.Pos(30.0, 265.0, 20.0),
    )

    # Sub-unit C: Electronics control box (Build 04) on rear-right corner (X=340..460, Y=205..295)
    mod_box = _load_example_module("examples/stress_04_control_box/build.py", "stress_04_mod")
    sub_box = mod_box.build_control_box(include_lid=True, mode=mode, registry=reg)
    _merge_subassembly_manually(
        cell,
        sub_box,
        prefix="ctrl",
        offset=b3d.Pos(340.0, 205.0, 20.0),
    )

    return cell


def run_build(out_dir: str | Path = "outputs/stress_05_factory_cell") -> dict[str, Any]:
    t0 = time.perf_counter()
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    cell = build_factory_cell(mode="full")
    inter = cell.check_interferences()
    mass = cell.compute_mass_properties()
    bom = BomGenerator.from_assembly(cell)
    exp = cell.export_all(root)
    bom.write_all(root)
    png = render_four_view(cell, root / "four_view.png")

    report = {
        "build": "stress_05_factory_cell",
        "parts": len(cell),
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "interference": inter.to_dict(),
        "mass_properties": {
            "total_mass_g": mass.to_dict()["total_mass_g"],
            "center_of_mass_mm": mass.to_dict()["center_of_mass_mm"],
            "missing_mass_parts": mass.to_dict()["missing_mass_parts"],
        },
        "bom_summary": bom.to_dict()["summary"],
        "stl_count": len(exp.stl_paths),
        "four_view_png": str(png),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run_build()
