"""Stress Build 08: 2.4m x 2.0m x 2.5m Gable-Roof Aluminum Extrusion Shed with 45-deg Braces."""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view
from mechmake.registry import REPO_ROOT


def _beam_between(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    *,
    trim_each_end_mm: float = 0.0,
) -> tuple[float, b3d.Location]:
    """Compute extrusion length and build123d Location spanning from p0 to p1 along local +Z."""
    v0 = b3d.Vector(*p0)
    v1 = b3d.Vector(*p1)
    diff = v1 - v0
    total = diff.length
    z_dir = diff.normalized()
    start = v0 + z_dir * trim_each_end_mm
    length = total - 2.0 * trim_each_end_mm
    plane = b3d.Plane(origin=start, z_dir=z_dir)
    return length, plane.location


def build_aluminum_shed(
    *,
    width_mm: float = 2400.0,
    depth_mm: float = 2000.0,
    eave_h_mm: float = 2000.0,
    ridge_rise_mm: float = 480.0,
    include_roof_panels: bool = True,
    include_operators: bool = True,
    mode: BuildMode = "proxy",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Erect a 4040 gable-roof aluminum extrusion shed with 45-deg diagonal braces."""
    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    asm = MechAssembly(
        f"stress_08_shed_{int(width_mm)}x{int(depth_mm)}",
        registry=reg,
        mode=mode,
        fetch=False,
    )

    w, d, h = float(width_mm), float(depth_mm), float(eave_h_mm)
    mid_x = w / 2.0
    mid_y = d / 2.0
    door_jamb_x = 1040.0  # 960 mm wide doorway (X=40..1000, height 1960 mm)

    # 8 main 4040 vertical columns (Z = 0..h)
    columns = [
        ("col_fl", 20.0, 20.0),
        ("col_door", door_jamb_x, 20.0),
        ("col_fr", w - 20.0, 20.0),
        ("col_rl", 20.0, d - 20.0),
        ("col_rm", mid_x, d - 20.0),
        ("col_rr", w - 20.0, d - 20.0),
        ("col_ml", 20.0, mid_y),
        ("col_mr", w - 20.0, mid_y),
    ]
    for cname, cx, cy in columns:
        asm.add("misumi:hfs8_4040", name=cname, length=h, location=b3d.Pos(cx, cy, 0.0))

    # Horizontal perimeter eave beams (Z = h - 20) & sill/mid rails
    # Front eave lintel (spans door + right bay)
    asm.add(
        "misumi:hfs8_4040",
        name="eave_front_l",
        length=door_jamb_x - 60.0,
        location=b3d.Pos(40.0, 20.0, h - 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs8_4040",
        name="eave_front_r",
        length=(w - 40.0) - (door_jamb_x + 20.0),
        location=b3d.Pos(door_jamb_x + 20.0, 20.0, h - 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    # Front-right sill + window rail (X = door_jamb_x+20 .. w-40)
    for z_tag, z_c in (("sill", 20.0), ("win_btm", 950.0)):
        asm.add(
            "misumi:hfs8_4040",
            name=f"{z_tag}_front_r",
            length=(w - 40.0) - (door_jamb_x + 20.0),
            location=b3d.Pos(door_jamb_x + 20.0, 20.0, z_c) * b3d.Rot(0.0, 90.0, 0.0),
        )

    # Rear horizontal rails (2 bays: left & right of col_rm)
    for z_tag, z_c in (("sill", 20.0), ("mid", 1000.0), ("eave", h - 20.0)):
        asm.add(
            "misumi:hfs8_4040",
            name=f"{z_tag}_rear_l",
            length=mid_x - 60.0,
            location=b3d.Pos(40.0, d - 20.0, z_c) * b3d.Rot(0.0, 90.0, 0.0),
        )
        asm.add(
            "misumi:hfs8_4040",
            name=f"{z_tag}_rear_r",
            length=(w - 40.0) - (mid_x + 20.0),
            location=b3d.Pos(mid_x + 20.0, d - 20.0, z_c) * b3d.Rot(0.0, 90.0, 0.0),
        )

    # Left & right side horizontal rails (2 bays each: front & rear of mid column)
    for side, sx in (("l", 20.0), ("r", w - 20.0)):
        for z_tag, z_c in (("sill", 20.0), ("mid", 1000.0), ("eave", h - 20.0)):
            asm.add(
                "misumi:hfs8_4040",
                name=f"{z_tag}_{side}_f",
                length=mid_y - 60.0,
                location=b3d.Pos(sx, 40.0, z_c) * b3d.Rot(-90.0, 0.0, 0.0),
            )
            asm.add(
                "misumi:hfs8_4040",
                name=f"{z_tag}_{side}_r",
                length=(d - 40.0) - (mid_y + 20.0),
                location=b3d.Pos(sx, mid_y + 20.0, z_c) * b3d.Rot(-90.0, 0.0, 0.0),
            )

    # 4x Non-orthogonal 45-degree diagonal structural braces (left/right rear bays + rear wall!)
    braces = [
        ("brace_left", (20.0, mid_y + 60.0, 1060.0), (20.0, d - 60.0, h - 60.0)),
        ("brace_right", (w - 20.0, mid_y + 60.0, 1060.0), (w - 20.0, d - 60.0, h - 60.0)),
        ("brace_rear_l", (60.0, d - 20.0, 1060.0), (mid_x - 60.0, d - 20.0, h - 60.0)),
        ("brace_rear_r", (mid_x + 60.0, d - 20.0, h - 60.0), (w - 60.0, d - 20.0, 1060.0)),
    ]
    for bname, bp0, bp1 in braces:
        blen, bloc = _beam_between(bp0, bp1, trim_each_end_mm=35.0)
        asm.add("misumi:hfs8_4040", name=bname, length=round(blen, 1), location=bloc)

    # Gable roof trusses at X = 20, mid_x, w - 20
    # Ridge beam runs at Y = mid_y, Z = h + ridge_rise_mm (2480 mm)
    ridge_z = h + ridge_rise_mm
    asm.add(
        "misumi:hfs8_4040",
        name="ridge_beam",
        length=w,
        location=b3d.Pos(0.0, mid_y, ridge_z) * b3d.Rot(0.0, 90.0, 0.0),
    )

    truss_xs = (("front", 20.0), ("mid", mid_x), ("rear", w - 20.0))
    for ttag, tx in truss_xs:
        # Front sloped rafter: from (tx, 20, h+25) up to (tx, mid_y-25, ridge_z-25)
        rlen_f, rloc_f = _beam_between((tx, 20.0, h + 30.0), (tx, mid_y - 30.0, ridge_z - 30.0))
        asm.add(
            "misumi:hfs8_4040", name=f"rafter_{ttag}_f", length=round(rlen_f, 1), location=rloc_f
        )
        # Rear sloped rafter: from (tx, d-20, h+25) up to (tx, mid_y+25, ridge_z-25)
        rlen_r, rloc_r = _beam_between((tx, d - 20.0, h + 30.0), (tx, mid_y + 30.0, ridge_z - 30.0))
        asm.add(
            "misumi:hfs8_4040", name=f"rafter_{ttag}_r", length=round(rlen_r, 1), location=rloc_r
        )
        # Collar tie beam across truss at Z = h + 20 (optional middle tie clear of ridge)
        if ttag == "mid":
            asm.add(
                "misumi:hfs8_4040",
                name="truss_tie_mid",
                length=d - 80.0,
                location=b3d.Pos(tx, 40.0, h - 20.0) * b3d.Rot(-90.0, 0.0, 0.0),
            )

    # Sloped gable roof sheets sitting cleanly above rafters & ridge beam (zero overlap at peak)
    if include_roof_panels:
        slope_rad = math.atan2(ridge_rise_mm - 60.0, mid_y - 50.0)
        slope_deg = math.degrees(slope_rad)
        roof_slope_len = math.hypot(mid_y - 20.0, ridge_rise_mm - 30.0)
        roof_z0 = h + 65.0
        # Front roof panel (sloping up along +Y from Y=-20, stops 15 mm shy of peak centerline)
        asm.add(
            "generic:panel_sheet",
            name="roof_panel_front",
            width=w + 120.0,
            height=round(roof_slope_len, 1),
            thickness=6.0,
            location=b3d.Pos(-60.0, -20.0, roof_z0) * b3d.Rot(slope_deg, 0.0, 0.0),
        )
        # Rear roof panel (sloping up along -Y from Y=d+20, stops 15 mm shy of peak centerline)
        asm.add(
            "generic:panel_sheet",
            name="roof_panel_rear",
            width=w + 120.0,
            height=round(roof_slope_len, 1),
            thickness=6.0,
            location=b3d.Pos(w + 60.0, d + 20.0, roof_z0)
            * b3d.Rot(0.0, 0.0, 180.0)
            * b3d.Rot(slope_deg, 0.0, 0.0),
        )

    # 170cm Human operators: 1 at front doorway (headroom check!) + 1 working inside shed
    if include_operators:
        asm.add(
            "generic:human_operator",
            name="operator_doorway",
            height_mm=1700,
            pose="standing",
            location=b3d.Pos(520.0, -350.0, 0.0),
        )
        asm.add(
            "generic:human_operator",
            name="operator_inside",
            height_mm=1700,
            pose="working",
            location=b3d.Pos(1650.0, 1100.0, 0.0),
        )

    return asm


def run_build(out_dir: str | Path = "outputs/stress_08_aluminum_shed") -> dict[str, Any]:
    t0 = time.perf_counter()
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    asm = build_aluminum_shed(mode="proxy")
    inter = asm.check_interferences()
    mass = asm.compute_mass_properties()
    bom = BomGenerator.from_assembly(asm)
    bom.write_all(root)
    png = render_four_view(asm, root / "four_view.png")

    report = {
        "build": "stress_08_aluminum_shed",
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
