"""Stress Build 06: 4040 Heavy Safety Booth with Swing Door Sweep + 170cm Human Operator."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view
from mechmake.registry import REPO_ROOT


def build_safety_booth(
    *,
    door_angle_deg: float = 0.0,
    include_panels: bool = True,
    mode: BuildMode = "proxy",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a 1500x1200x1800 mm 4040 safety enclosure with swing door and 170cm operator."""
    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    asm = MechAssembly(
        f"stress_06_safety_booth_d{int(door_angle_deg)}",
        registry=reg,
        mode=mode,
        fetch=False,
    )

    w, d, h = 1500.0, 1200.0, 1800.0
    door_w = 760.0  # Door opening X = 40..800

    # 4 corner 4040 vertical posts + 1 front door-jamb post at X=820
    for tag, px, py in (
        ("post_fl", 20.0, 20.0),
        ("post_fr", w - 20.0, 20.0),
        ("post_rl", 20.0, d - 20.0),
        ("post_rr", w - 20.0, d - 20.0),
        ("post_jamb", 40.0 + door_w + 20.0, 20.0),
    ):
        asm.add("misumi:hfs8_4040", name=tag, length=h, location=b3d.Pos(px, py, 0.0))

    # Top perimeter 4040 beams (Z = h - 20 = 1780)
    asm.add(
        "misumi:hfs8_4040",
        name="top_front_l",
        length=door_w,
        location=b3d.Pos(40.0, 20.0, h - 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs8_4040",
        name="top_front_r",
        length=w - 80.0 - door_w - 40.0,
        location=b3d.Pos(40.0 + door_w + 40.0, 20.0, h - 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs8_4040",
        name="top_rear",
        length=w - 80.0,
        location=b3d.Pos(40.0, d - 20.0, h - 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs8_4040",
        name="top_left",
        length=d - 80.0,
        location=b3d.Pos(20.0, 40.0, h - 20.0) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hfs8_4040",
        name="top_right",
        length=d - 80.0,
        location=b3d.Pos(w - 20.0, 40.0, h - 20.0) * b3d.Rot(-90.0, 0.0, 0.0),
    )

    # Bottom + mid-height (Z=900) horizontal rails on rear, left, right, and front-right
    for z_tag, z_c in (("btm", 20.0), ("mid", 900.0)):
        asm.add(
            "misumi:hfs8_4040",
            name=f"{z_tag}_rear",
            length=w - 80.0,
            location=b3d.Pos(40.0, d - 20.0, z_c) * b3d.Rot(0.0, 90.0, 0.0),
        )
        asm.add(
            "misumi:hfs8_4040",
            name=f"{z_tag}_left",
            length=d - 80.0,
            location=b3d.Pos(20.0, 40.0, z_c) * b3d.Rot(-90.0, 0.0, 0.0),
        )
        asm.add(
            "misumi:hfs8_4040",
            name=f"{z_tag}_right",
            length=d - 80.0,
            location=b3d.Pos(w - 20.0, 40.0, z_c) * b3d.Rot(-90.0, 0.0, 0.0),
        )
        asm.add(
            "misumi:hfs8_4040",
            name=f"{z_tag}_front_r",
            length=w - 120.0 - door_w,
            location=b3d.Pos(40.0 + door_w + 40.0, 20.0, z_c) * b3d.Rot(0.0, 90.0, 0.0),
        )

    # 8 heavy 4040 corner brackets at top corners (auto-expanding M8 nuts & bolts)
    asm.add(
        "misumi:hblfsn8",
        name="bkt_tl",
        location=b3d.Pos(40.0, 20.0, h - 40.0) * b3d.Rot(180.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hblfsn8",
        name="bkt_tr",
        location=b3d.Pos(w - 40.0, 20.0, h - 40.0) * b3d.Rot(0.0, 180.0, 0.0),
    )
    asm.add(
        "misumi:hblfsn8",
        name="bkt_rl",
        location=b3d.Pos(40.0, d - 20.0, h - 40.0) * b3d.Rot(180.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hblfsn8",
        name="bkt_rr",
        location=b3d.Pos(w - 40.0, d - 20.0, h - 40.0) * b3d.Rot(0.0, 180.0, 0.0),
    )

    # Safety polycarbonate panels (upper tier Z=925..1755) on rear, right, and front-right
    if include_panels:
        asm.add(
            "generic:panel_sheet",
            name="panel_rear",
            width=w - 90.0,
            height=830.0,
            thickness=4.0,
            location=b3d.Pos(45.0, d - 18.0, 925.0) * b3d.Rot(90.0, 0.0, 0.0),
        )
        asm.add(
            "generic:panel_sheet",
            name="panel_front_r",
            width=w - 130.0 - door_w,
            height=830.0,
            thickness=4.0,
            location=b3d.Pos(40.0 + door_w + 45.0, 22.0, 925.0) * b3d.Rot(90.0, 0.0, 0.0),
        )

    # Swing door leaf (2020 frame leaf hinged around Z axis at X=40, Y=0, opens outward -angle!)
    hinge = b3d.Pos(45.0, -5.0, 0.0) * b3d.Rot(0.0, 0.0, -door_angle_deg)
    leaf_w = door_w - 16.0  # 744 mm (clearance each side)
    leaf_h = h - 70.0  # 1730 mm (Z=20..1750)
    asm.add(
        "misumi:hfs5_2020",
        name="door_stile_l",
        length=leaf_h,
        location=hinge * b3d.Pos(10.0, -10.0, 20.0),
    )
    asm.add(
        "misumi:hfs5_2020",
        name="door_stile_r",
        length=leaf_h,
        location=hinge * b3d.Pos(leaf_w - 10.0, -10.0, 20.0),
    )
    asm.add(
        "misumi:hfs5_2020",
        name="door_top",
        length=leaf_w - 40.0,
        location=hinge * b3d.Pos(20.0, -10.0, 20.0 + leaf_h - 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs5_2020",
        name="door_btm",
        length=leaf_w - 40.0,
        location=hinge * b3d.Pos(20.0, -10.0, 30.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    if include_panels:
        asm.add(
            "generic:panel_sheet",
            name="door_window",
            width=leaf_w - 50.0,
            height=leaf_h - 50.0,
            thickness=4.0,
            location=hinge * b3d.Pos(25.0, -8.0, 45.0) * b3d.Rot(90.0, 0.0, 0.0),
        )

    # Interior robot pedestal (750mm tall) + NEMA-17 actuator inside the booth
    asm.add(
        "misumi:hfs8_4040",
        name="robot_pedestal",
        length=750.0,
        location=b3d.Pos(w / 2.0, d / 2.0, 0.0),
    )
    asm.add(
        "adafruit:nema17_324",
        name="interior_motor",
        location=b3d.Pos(w / 2.0, d / 2.0, 750.0),
    )

    # 170cm Human operator standing outside front-right (safe from 95 deg outward door swing!)
    asm.add(
        "generic:human_operator",
        name="operator_170cm",
        height_mm=1700,
        pose="standing",
        location=b3d.Pos(1180.0, -420.0, 0.0),
    )

    return asm


def run_build(out_dir: str | Path = "outputs/stress_06_safety_booth") -> list[dict[str, Any]]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []
    for tag, angle in (("closed", 0.0), ("open_95deg", 95.0)):
        t0 = time.perf_counter()
        pdir = root / tag
        asm = build_safety_booth(door_angle_deg=angle, mode="proxy")
        inter = asm.check_interferences()
        mass = asm.compute_mass_properties()
        bom = BomGenerator.from_assembly(asm)
        png = render_four_view(asm, pdir / "four_view.png")
        if tag == "open_95deg":
            bom.write_all(pdir)
        results.append(
            {
                "pose": tag,
                "door_angle_deg": angle,
                "parts": len(asm),
                "elapsed_sec": round(time.perf_counter() - t0, 3),
                "interference": inter.to_dict(),
                "total_mass_g": round(mass.total_mass_g, 1),
                "center_of_mass_mm": mass.to_dict()["center_of_mass_mm"],
                "bom_summary": bom.to_dict()["summary"],
                "four_view_png": str(png),
            }
        )
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return results


if __name__ == "__main__":
    run_build()
