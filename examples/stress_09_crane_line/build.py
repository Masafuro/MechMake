"""Stress Build 09: 3.6m Overhead Gantry Crane Production Line (200x Scale Contrast Test)."""

from __future__ import annotations

import importlib.util
import json
import time
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view
from mechmake.registry import REPO_ROOT


def _load_mod(rel: str, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _merge(target: MechAssembly, sub: MechAssembly, *, prefix: str, offset: b3d.Location) -> None:
    for inst in sub.instances:
        if inst.part is not None:
            inst.part.location = offset * inst.part.location
        target.add(inst.loaded, name=f"{prefix}_{inst.instance_name}", note=inst.note)


def build_crane_line(
    *,
    crane_x_mm: float = 1750.0,
    mode: BuildMode = "proxy",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a 3600x1400x2000 mm 4040 overhead crane straddling a 3-conveyor production line."""
    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    asm = MechAssembly("stress_09_crane_line", registry=reg, mode=mode, fetch=False)

    w, d, h = 3600.0, 1400.0, 2000.0

    # 6 tall 4040 crane portal columns (X=20, 1800, 3580 x Y=20, 1380)
    for ix, px in enumerate((20.0, w / 2.0, w - 20.0)):
        for side, py in (("f", 20.0), ("r", d - 20.0)):
            asm.add(
                "misumi:hfs8_4040",
                name=f"crane_col_{ix}_{side}",
                length=h,
                location=b3d.Pos(px, py, 0.0),
            )

    # Two 3,600 mm overhead runway rails resting on top of the 6 columns (Z=h..h+40)
    asm.add(
        "misumi:hfs8_4040",
        name="runway_front",
        length=w,
        location=b3d.Pos(0.0, 20.0, h + 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs8_4040",
        name="runway_rear",
        length=w,
        location=b3d.Pos(0.0, d - 20.0, h + 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )

    # End tie beams at Z = h - 20 (X=20, X=w-20)
    for tag, px in (("left", 20.0), ("right", w - 20.0)):
        asm.add(
            "misumi:hfs8_4040",
            name=f"portal_tie_{tag}",
            length=d - 80.0,
            location=b3d.Pos(px, 40.0, h - 20.0) * b3d.Rot(-90.0, 0.0, 0.0),
        )

    # Moving overhead bridge beam at X = crane_x_mm sitting on top of runway rails (Z = h+40..h+80)
    asm.add(
        "misumi:hfs8_4040",
        name="crane_bridge",
        length=d,
        location=b3d.Pos(crane_x_mm, 0.0, h + 60.0) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    # Hanging hoist carriage + NEMA-17 drive under bridge (Z = h-260..h+40)
    asm.add(
        "misumi:hfs8_4040",
        name="hoist_drop",
        length=360.0,
        location=b3d.Pos(crane_x_mm, d / 2.0, h - 320.0),
    )
    asm.add(
        "adafruit:nema17_324",
        name="hoist_motor",
        location=b3d.Pos(crane_x_mm, d / 2.0, h + 80.0),
    )

    # 850 mm tall production workbench underneath (X=400..3200, Y=420..980)
    bench_h = 850.0
    for ix, px in enumerate((420.0, 1800.0, 3180.0)):
        for side, py in (("f", 440.0), ("r", 960.0)):
            asm.add(
                "misumi:hfs8_4040",
                name=f"bench_leg_{ix}_{side}",
                length=bench_h,
                location=b3d.Pos(px, py, 0.0),
            )
    asm.add(
        "generic:panel_sheet",
        name="bench_top",
        width=2800.0,
        height=560.0,
        thickness=12.0,
        location=b3d.Pos(400.0, 420.0, bench_h),
    )

    # Mount 3 chained Build 03 mini conveyors (1,240 mm line) + Build 01 gantry + Build 04 box
    deck_z = bench_h + 12.0
    mod_conv = _load_mod("examples/stress_03_conveyor/build.py", "conv_mod_09")
    for idx in range(3):
        sub_c = mod_conv.build_conveyor(mode=mode, registry=reg)
        _merge(
            asm, sub_c, prefix=f"conv{idx + 1}", offset=b3d.Pos(520.0 + idx * 430.0, 560.0, deck_z)
        )

    mod_gantry = _load_mod("examples/stress_01_gantry_jig/build.py", "gantry_mod_09")
    sub_g = mod_gantry.build_gantry_jig(mode=mode, registry=reg)
    _merge(asm, sub_g, prefix="jig", offset=b3d.Pos(2050.0, 700.0, deck_z))

    mod_box = _load_mod("examples/stress_04_control_box/build.py", "box_mod_09")
    sub_b = mod_box.build_control_box(include_lid=True, mode=mode, registry=reg)
    _merge(asm, sub_b, prefix="ctrl", offset=b3d.Pos(2650.0, 620.0, deck_z))

    # Two 170cm operators along front of the 3.6m line
    asm.add(
        "generic:human_operator",
        name="operator_left",
        height_mm=1700,
        pose="working",
        location=b3d.Pos(1100.0, 40.0, 0.0),
    )
    asm.add(
        "generic:human_operator",
        name="operator_right",
        height_mm=1700,
        pose="standing",
        location=b3d.Pos(2600.0, 40.0, 0.0),
    )

    return asm


def run_build(out_dir: str | Path = "outputs/stress_09_crane_line") -> dict[str, Any]:
    t0 = time.perf_counter()
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    asm = build_crane_line(mode="proxy")
    inter = asm.check_interferences()
    mass = asm.compute_mass_properties()
    bom = BomGenerator.from_assembly(asm)
    bom.write_all(root)
    png = render_four_view(asm, root / "four_view.png")

    report = {
        "build": "stress_09_crane_line",
        "parts": len(asm),
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "interference": inter.to_dict(),
        "total_mass_g": round(mass.total_mass_g, 1),
        "center_of_mass_mm": mass.to_dict()["center_of_mass_mm"],
        "bom_summary": bom.to_dict()["summary"],
        "four_view_png": str(png),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run_build()
