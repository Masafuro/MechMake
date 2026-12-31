"""Stress Build 10: 4.0m x 3.0m x 2.75m Full Aluminum Extrusion Factory Building + Interior Line."""

from __future__ import annotations

import importlib.util
import json
import resource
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


def build_full_factory(
    *,
    include_roof_panels: bool = True,
    mode: BuildMode = "proxy",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Erect a 4.0m x 3.0m x 2.75m aluminum factory building housing full production equipment."""
    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    tag = "full_roof" if include_roof_panels else "open_roof"
    factory = MechAssembly(f"stress_10_factory_{tag}", registry=reg, mode=mode, fetch=False)

    # 1. Outer 4.0m x 3.0m x 2.75m 4040 Gable-Roof Building Shell (Build 08 scaled up!)
    mod_shed = _load_mod("examples/stress_08_aluminum_shed/build.py", "shed_mod_10")
    shell = mod_shed.build_aluminum_shed(
        width_mm=4000.0,
        depth_mm=3000.0,
        eave_h_mm=2200.0,
        ridge_rise_mm=550.0,
        include_roof_panels=include_roof_panels,
        include_operators=False,
        mode=mode,
        registry=reg,
    )
    _merge(factory, shell, prefix="bldg", offset=b3d.Location())

    # 2. Front-right Production Workbench (X=1200..3700, Y=420..980, Z=0..862)
    #    Clear of front doorway (X=40..1000) so operators walk straight in!
    bench_h = 850.0
    for ix, px in enumerate((1220.0, 2450.0, 3680.0)):
        for side, py in (("f", 440.0), ("r", 960.0)):
            factory.add(
                "misumi:hfs8_4040",
                name=f"line_leg_{ix}_{side}",
                length=bench_h,
                location=b3d.Pos(px, py, 0.0),
            )
    factory.add(
        "generic:panel_sheet",
        name="line_bench_top",
        width=2500.0,
        height=560.0,
        thickness=12.0,
        location=b3d.Pos(1200.0, 420.0, bench_h),
    )

    deck_z = bench_h + 12.0
    # 3x Chained Build 03 Mini Conveyors along the production bench
    mod_conv = _load_mod("examples/stress_03_conveyor/build.py", "conv_mod_10")
    for idx in range(3):
        sub_c = mod_conv.build_conveyor(mode=mode, registry=reg)
        _merge(
            factory,
            sub_c,
            prefix=f"conv{idx + 1}",
            offset=b3d.Pos(1280.0 + idx * 430.0, 560.0, deck_z),
        )

    # Build 01 Gantry Inspection Jig on bench right-mid
    mod_gantry = _load_mod("examples/stress_01_gantry_jig/build.py", "gantry_mod_10")
    sub_g = mod_gantry.build_gantry_jig(mode=mode, registry=reg)
    _merge(factory, sub_g, prefix="jig", offset=b3d.Pos(2650.0, 700.0, deck_z))

    # Build 04 Electronics Control Box on bench far-right
    mod_box = _load_mod("examples/stress_04_control_box/build.py", "box_mod_10")
    sub_b = mod_box.build_control_box(include_lid=True, mode=mode, registry=reg)
    _merge(factory, sub_b, prefix="ctrl", offset=b3d.Pos(3250.0, 620.0, deck_z))

    # 3. Rear-right Automated Storage Rack (Build 07: 1960x760x1800) along rear wall
    mod_asrs = _load_mod("examples/stress_07_asrs_rack/build.py", "asrs_mod_10")
    sub_asrs = mod_asrs.build_asrs_rack(
        crane_x_mm=1000.0, crane_z_mm=820.0, mode=mode, registry=reg
    )
    # Exclude ASRS's built-in operator so we place factory operators cleanly in aisles
    for inst in sub_asrs.instances:
        if inst.instance_name == "operator_170cm":
            continue
        if inst.part is not None:
            inst.part.location = b3d.Pos(1850.0, 2120.0, 0.0) * inst.part.location
        factory.add(inst.loaded, name=f"asrs_{inst.instance_name}", note=inst.note)

    # 4. Rear-left Pan-Tilt Inspection Robot Station (Build 02 on a 900mm 4040 pedestal)
    factory.add(
        "misumi:hfs8_4040",
        name="robot_pedestal",
        length=900.0,
        location=b3d.Pos(750.0, 2250.0, 0.0),
    )
    mod_pt = _load_mod("examples/stress_02_pan_tilt/build.py", "pt_mod_10")
    sub_pt = mod_pt.build_pan_tilt(pan_deg=30.0, tilt_deg=20.0, mode=mode, registry=reg)
    _merge(factory, sub_pt, prefix="robot", offset=b3d.Pos(750.0, 2250.0, 900.0))

    # 5. Two 170cm Human Operators inside the 4m x 3m factory!
    factory.add(
        "generic:human_operator",
        name="operator_line",
        height_mm=1700,
        pose="working",
        location=b3d.Pos(1900.0, 1450.0, 0.0) * b3d.Rot(0.0, 0.0, 180.0),
    )
    factory.add(
        "generic:human_operator",
        name="operator_entrance",
        height_mm=1700,
        pose="standing",
        location=b3d.Pos(520.0, 620.0, 0.0),
    )

    return factory


def run_build(out_dir: str | Path = "outputs/stress_10_full_factory") -> list[dict[str, Any]]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    for include_roof in (True, False):
        t0 = time.perf_counter()
        tag = "roof_on" if include_roof else "roof_off"
        pdir = root / tag
        asm = build_full_factory(include_roof_panels=include_roof, mode="proxy")
        inter = asm.check_interferences()
        mass = asm.compute_mass_properties()
        bom = BomGenerator.from_assembly(asm)
        png = render_four_view(asm, pdir / "four_view.png")
        if include_roof:
            bom.write_all(pdir)
        rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        results.append(
            {
                "variant": tag,
                "parts": len(asm),
                "elapsed_sec": round(time.perf_counter() - t0, 3),
                "peak_rss_mb": round(rss_mb, 1),
                "interference": inter.to_dict(),
                "total_mass_kg": round(mass.total_mass_g / 1000.0, 2),
                "center_of_mass_mm": mass.to_dict()["center_of_mass_mm"],
                "bom_summary": bom.to_dict()["summary"],
                "four_view_png": str(png),
            }
        )
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return results


if __name__ == "__main__":
    run_build()
