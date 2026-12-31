"""Production-ready Desktop Belt Conveyor (500mm x 80mm, GT2 1:2 NEMA-17 drive, +/-10mm tensioner).

Designed with full mechanical BOM completeness, zero floating parts, real-world 3DP clearances,
crowned self-tracking rollers, anti-vibration rubber feet, slider bed, and side work guides.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import (
    BomGenerator,
    BuildMode,
    CatalogRegistry,
    MechAssembly,
    render_four_view,
    render_zoom_view,
)
from mechmake.registry import REPO_ROOT


def build_desktop_conveyor(
    *,
    length_mm: float = 500.0,
    rail_spacing_mm: float = 116.0,
    tension_offset_mm: float = 0.0,
    mode: BuildMode = "full",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a complete desktop belt conveyor at a given tensioner position (`-10..+10 mm`)."""
    if not -10.0 <= tension_offset_mm <= 10.0:
        raise ValueError(f"tension_offset_mm ({tension_offset_mm}) must be in [-10.0, +10.0]")

    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    tag = (
        "desktop_conveyor"
        if tension_offset_mm == 0.0
        else f"desktop_conveyor_tens_{int(tension_offset_mm):+d}"
    )
    asm = MechAssembly(tag, registry=reg, mode=mode, fetch=False, allow_proxy=True)

    foot_h = 10.0
    rail_z_center = foot_h + 10.0  # rails occupy Z = 10..30
    rail_top_z = foot_h + 20.0  # Z = 30.0
    shaft_z = rail_top_z + 26.0  # Z = 56.0 (9.5mm return-belt clearance above frame!)
    mid_y = rail_spacing_mm / 2.0  # Y = 58.0

    # 1. Anti-vibration rubber feet under all 4 corners (Z = 0..10)
    for tag_x, fx in (("l", 35.0), ("r", length_mm - 35.0)):
        for tag_y, fy in (("f", 0.0), ("r", rail_spacing_mm)):
            asm.add(
                "generic:rubber_foot",
                name=f"foot_{tag_x}{tag_y}",
                diameter_mm=20,
                height_mm=foot_h,
                location=b3d.Pos(fx, fy, 0.0),
            )

    # 2. Closed-loop 2020 aluminum extrusion frame (Z = 10..30)
    asm.add(
        "misumi:hfs5_2020",
        name="rail_front",
        length=length_mm,
        location=b3d.Pos(0.0, 0.0, rail_z_center) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs5_2020",
        name="rail_rear",
        length=length_mm,
        location=b3d.Pos(0.0, rail_spacing_mm, rail_z_center) * b3d.Rot(0.0, 90.0, 0.0),
    )
    cross_len = rail_spacing_mm - 20.0
    asm.add(
        "misumi:hfs5_2020",
        name="cross_left",
        length=cross_len,
        location=b3d.Pos(10.0, 10.0, rail_z_center) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hfs5_2020",
        name="cross_right",
        length=cross_len,
        location=b3d.Pos(length_mm - 10.0, 10.0, rail_z_center) * b3d.Rot(-90.0, 0.0, 0.0),
    )

    # 4 corner brackets tying the rectangular frame
    asm.add(
        "misumi:hblfsn5",
        name="bkt_fl",
        location=b3d.Pos(20.0, 10.0, rail_z_center) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hblfsn5",
        name="bkt_fr",
        location=b3d.Pos(length_mm - 20.0, 10.0, rail_z_center) * b3d.Rot(-90.0, 0.0, 180.0),
    )
    asm.add(
        "misumi:hblfsn5",
        name="bkt_rl",
        location=b3d.Pos(20.0, rail_spacing_mm - 10.0, rail_z_center) * b3d.Rot(90.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hblfsn5",
        name="bkt_rr",
        location=b3d.Pos(length_mm - 20.0, rail_spacing_mm - 10.0, rail_z_center)
        * b3d.Rot(90.0, 0.0, 180.0),
    )

    # 4 protective ABS end caps on cut rail ends
    for side, cy in (("f", 0.0), ("r", rail_spacing_mm)):
        asm.add(
            "misumi:hfc5_2020",
            name=f"cap_l{side}",
            location=b3d.Pos(0.0, cy, rail_z_center) * b3d.Rot(0.0, -90.0, 0.0),
        )
        asm.add(
            "misumi:hfc5_2020",
            name=f"cap_r{side}",
            location=b3d.Pos(length_mm, cy, rail_z_center) * b3d.Rot(0.0, 90.0, 0.0),
        )

    # 3. Drive Roller Sub-unit (X=55mm): 3DP pillows, 608ZZ, PSFJ8 shaft, collars, crowned roller
    drive_x = 55.0
    for side, py in (("front", 0.0), ("rear", rail_spacing_mm)):
        pname = f"pillow_drv_{side}"
        asm.add(
            "custom_3dp:conveyor_drive_pillow",
            name=pname,
            location=b3d.Pos(drive_x, py, rail_top_z),
        )
        asm.attach(
            pname,
            "bearing_seat",
            "generic:bearing_608",
            "face_min",
            name=f"bearing_drv_{side}",
        )

    # Precision 8mm hardened drive shaft extending out -Y to carry the GT2 40T drive pulley
    asm.add(
        "misumi:psfj8",
        name="shaft_drive",
        length=160,
        location=b3d.Pos(drive_x, -27.0, shaft_z) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    for cname, cy in (
        ("collar_drv_in_f", 7.0),
        ("collar_drv_in_r", rail_spacing_mm - 15.0),
        ("collar_drv_out_r", rail_spacing_mm + 7.0),
    ):
        asm.add(
            "generic:shaft_collar",
            name=cname,
            bore_mm=8,
            location=b3d.Pos(drive_x, cy, shaft_z) * b3d.Rot(-90.0, 0.0, 0.0),
        )

    roller_w = 84.0
    asm.add(
        "custom_3dp:conveyor_crown_roller",
        name="roller_drive",
        width=roller_w,
        diameter=28,
        crown_mm=1.2,
        location=b3d.Pos(drive_x, mid_y, shaft_z),
    )

    # 4. NEMA-17 Side Drive + GT2 20T->40T (1:2 Reduction) Timing Belt (commercial 2GT-200-6!)
    drive_center_dist = 70.0  # 20T + 40T at C=70mm -> belt length 200.6mm (commercial 2GT-200-6)
    motor_x = drive_x + drive_center_dist
    pulley_y0 = -25.8
    belt_plane_y = pulley_y0 + 10.7  # exact `belt_center` of both GT2 pulleys = -15.1 mm

    asm.add(
        "custom_3dp:conveyor_motor_mount",
        name="motor_mount",
        shaft_height=26.0,
        flange_offset_y=22.0,
        location=b3d.Pos(motor_x, -10.0, rail_top_z),
    )
    # Real STEP NEMA-17 seated flush against motor_mount faceplate (Y=-32, shaft Y=-32..-12)
    asm.add(
        "adafruit:nema17_324",
        name="drive_nema17",
        location=b3d.Pos(motor_x, -67.0, shaft_z) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    asm.add(
        "generic:gt2_pulley",
        name="pulley_motor_20t",
        teeth=20,
        bore_mm=5,
        belt_width_mm=6,
        location=b3d.Pos(motor_x, pulley_y0, shaft_z) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    asm.add(
        "generic:gt2_pulley",
        name="pulley_drive_40t",
        teeth=40,
        bore_mm=8,
        belt_width_mm=6,
        location=b3d.Pos(drive_x, pulley_y0, shaft_z) * b3d.Rot(-90.0, 0.0, 0.0),
    )

    dia_40t = (2.0 * 40) / math.pi - 0.508
    dia_20t = (2.0 * 20) / math.pi - 0.508
    asm.add(
        "generic:belt_loop",
        name="belt_gt2_200",
        center_distance_mm=drive_center_dist,
        dia1_mm=dia_40t,
        dia2_mm=dia_20t,
        width_mm=6.0,
        thickness_mm=1.38,
        belt_type="gt2",
        location=b3d.Pos(drive_x, belt_plane_y, shaft_z) * b3d.Rot(90.0, 0.0, 0.0),
    )

    # 5. Driven Tensioner Sub-unit (X = 445 + tension_offset_mm, +/-10mm slide adjustment)
    idler_x = length_mm - 55.0 + float(tension_offset_mm)
    for side, py in (("front", 0.0), ("rear", rail_spacing_mm)):
        pname = f"pillow_tens_{side}"
        asm.add(
            "custom_3dp:conveyor_tensioner_pillow",
            name=pname,
            location=b3d.Pos(idler_x, py, rail_top_z),
        )
        asm.attach(
            pname,
            "bearing_seat",
            "generic:bearing_608",
            "face_min",
            name=f"bearing_tens_{side}",
        )

    asm.add(
        "misumi:psfj8",
        name="shaft_idler",
        length=148,
        location=b3d.Pos(idler_x, -16.0, shaft_z) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    for cname, cy in (
        ("collar_tens_out_f", -15.0),
        ("collar_tens_in_f", 7.0),
        ("collar_tens_in_r", rail_spacing_mm - 15.0),
        ("collar_tens_out_r", rail_spacing_mm + 7.0),
    ):
        asm.add(
            "generic:shaft_collar",
            name=cname,
            bore_mm=8,
            location=b3d.Pos(idler_x, cy, shaft_z) * b3d.Rot(-90.0, 0.0, 0.0),
        )
    asm.add(
        "custom_3dp:conveyor_crown_roller",
        name="roller_idler",
        width=roller_w,
        diameter=28,
        crown_mm=1.2,
        location=b3d.Pos(idler_x, mid_y, shaft_z),
    )

    # 6. Slider Bed Arch Supports + Slider Bed Sheet + Side Work Guides + Endless Flat Conveyor Belt
    for idx, sx in enumerate((185.0, 340.0), start=1):
        asm.add(
            "custom_3dp:conveyor_bed_support",
            name=f"bed_support_{idx}",
            rail_spacing=rail_spacing_mm,
            bed_bottom_z=37.4,
            location=b3d.Pos(sx, 0.0, rail_top_z),
        )

    # Smooth slider bed sheet directly under upper conveyor belt (Z = 67.4..70.4)
    asm.add(
        "generic:panel_sheet",
        name="slider_bed",
        width=310.0,
        height=84.0,
        thickness=3.0,
        location=b3d.Pos(100.0, 16.0, rail_top_z + 37.4),
    )
    # Front and rear work-guide rails held by bed_support side ears (Y = 11..14 and Y = 102..105)
    asm.add(
        "generic:panel_sheet",
        name="work_guide_front",
        width=320.0,
        height=3.0,
        thickness=24.0,
        location=b3d.Pos(95.0, 11.0, rail_top_z + 37.4),
    )
    asm.add(
        "generic:panel_sheet",
        name="work_guide_rear",
        width=320.0,
        height=3.0,
        thickness=24.0,
        location=b3d.Pos(95.0, rail_spacing_mm - 14.0, rail_top_z + 37.4),
    )

    # Endless 80mm-wide flat conveyor belt wrapping both crowned rollers (outer crown dia = 29.2mm)
    conveyor_center_dist = idler_x - drive_x
    asm.add(
        "generic:belt_loop",
        name="belt_conveyor_flat",
        center_distance_mm=conveyor_center_dist,
        dia1_mm=29.2,
        dia2_mm=29.2,
        width_mm=80.0,
        thickness_mm=1.8,
        belt_type="flat",
        location=b3d.Pos(drive_x, mid_y, shaft_z) * b3d.Rot(90.0, 0.0, 0.0),
    )

    return asm


def run_build(out_dir: str | Path = "outputs/desktop_conveyor") -> dict[str, Any]:
    """Build nominal + tensioner-sweep poses, verify interference/connectivity, export BOM/CAD."""
    t0 = time.perf_counter()
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    # Verify full +/-10mm tensioner travel without any collisions or disconnected parts!
    sweep_results: list[dict[str, Any]] = []
    nominal_asm: MechAssembly | None = None
    for offset in (-10.0, 0.0, 10.0):
        asm = build_desktop_conveyor(tension_offset_mm=offset, mode="full")
        inter = asm.check_interferences()
        conn = asm.check_connectivity(contact_margin_mm=0.6)
        sweep_results.append(
            {
                "tension_offset_mm": offset,
                "interference_passed": inter.passed,
                "interference_hits": [h.to_dict() for h in inter.hits],
                "connected": conn.connected,
                "floating_parts": list(conn.floating_parts),
            }
        )
        if offset == 0.0:
            nominal_asm = asm

    assert nominal_asm is not None
    mass = nominal_asm.compute_mass_properties()
    bom = BomGenerator.from_assembly(nominal_asm)
    bom_paths = bom.write_all(root)
    exp = nominal_asm.export_all(root)

    six_png = render_four_view(
        nominal_asm,
        root / "six_view.png",
        views="six",
        panel_size=(480, 360),
    )
    zoom_drive = render_zoom_view(
        nominal_asm,
        root / "zoom_drive.png",
        target=("drive_nema17", "motor_mount", "pulley_*", "belt_gt2_*"),
        padding_mm=25.0,
        panel_size=(480, 360),
    )
    zoom_tens = render_zoom_view(
        nominal_asm,
        root / "zoom_tensioner.png",
        target=("pillow_tens_*", "roller_idler", "collar_tens_*"),
        padding_mm=25.0,
        panel_size=(480, 360),
    )

    report = {
        "build": "desktop_conveyor_500x80",
        "parts": len(nominal_asm),
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "tensioner_sweep": sweep_results,
        "mass_properties": {
            "total_mass_g": round(mass.total_mass_g, 1),
            "center_of_mass_mm": mass.to_dict()["center_of_mass_mm"],
        },
        "bom_summary": bom.to_dict()["summary"],
        "exports": {
            **exp.to_dict(),
            "bom": {k: str(v) for k, v in bom_paths.items()},
            "six_view_png": str(six_png),
            "zoom_drive_png": str(zoom_drive),
            "zoom_tensioner_png": str(zoom_tens),
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run_build()
