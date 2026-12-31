"""Stress Build 03: Mini Belt Conveyor Unit (parallel 2020 + 608 bearings + coaxial NEMA-17)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view


def build_conveyor(
    *,
    length_mm: float = 400.0,
    rail_spacing_mm: float = 110.0,
    mode: BuildMode = "full",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a parallel-2020 mini conveyor with coaxial NEMA-17 drive and 4x 608 bearings."""
    asm = MechAssembly(
        "stress_03_conveyor",
        registry=registry,
        mode=mode,
        fetch=False,
        allow_proxy=True,
    )

    # Two parallel 2020 side rails along +X (Y = 0 and Y = rail_spacing_mm, Z = 0..20)
    asm.add(
        "misumi:hfs5_2020",
        name="rail_front",
        length=length_mm,
        location=b3d.Pos(0.0, 0.0, 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs5_2020",
        name="rail_rear",
        length=length_mm,
        location=b3d.Pos(0.0, rail_spacing_mm, 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )

    # Two end crossbars between rails (Y = 10..rail_spacing_mm-10)
    cross_len = rail_spacing_mm - 20.0
    asm.add(
        "misumi:hfs5_2020",
        name="cross_left",
        length=cross_len,
        location=b3d.Pos(10.0, 10.0, 10.0) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hfs5_2020",
        name="cross_right",
        length=cross_len,
        location=b3d.Pos(length_mm - 10.0, 10.0, 10.0) * b3d.Rot(-90.0, 0.0, 0.0),
    )

    # Four horizontal corner brackets tying the rectangular frame
    asm.add(
        "misumi:hblfsn5",
        name="bkt_fl",
        location=b3d.Pos(20.0, 10.0, 10.0) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hblfsn5",
        name="bkt_fr",
        location=b3d.Pos(length_mm - 20.0, 10.0, 10.0) * b3d.Rot(-90.0, 0.0, 180.0),
    )
    asm.add(
        "misumi:hblfsn5",
        name="bkt_rl",
        location=b3d.Pos(20.0, rail_spacing_mm - 10.0, 10.0) * b3d.Rot(90.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hblfsn5",
        name="bkt_rr",
        location=b3d.Pos(length_mm - 20.0, rail_spacing_mm - 10.0, 10.0)
        * b3d.Rot(90.0, 0.0, 180.0),
    )

    # Four 608 pillow blocks + 4x 608ZZ bearings (2 at drive end X=55, 2 at idler end X=345)
    shaft_z = 42.0  # rail top Z=20 + pillow shaft_height 22
    drive_x = 55.0
    idler_x = length_mm - 55.0

    for tag, px in (("drive", drive_x), ("idler", idler_x)):
        for side, py in (("front", 0.0), ("rear", rail_spacing_mm)):
            pname = f"pillow_{tag}_{side}"
            asm.add(
                "custom_3dp:bearing_608_pillow",
                name=pname,
                location=b3d.Pos(px, py, 20.0),
            )
            asm.attach(
                pname,
                "bearing_seat",
                "generic:bearing_608",
                "face_min",
                name=f"bearing_{tag}_{side}",
            )

        # Roller coaxial with both 608 bearings at (px, rail_spacing/2, shaft_z)
        asm.add(
            "custom_3dp:conveyor_roller",
            name=f"roller_{tag}",
            width=rail_spacing_mm - 24.0,
            location=b3d.Pos(px, rail_spacing_mm / 2.0, shaft_z),
        )

    # Real STEP NEMA-17 mounted coaxially outside the front drive bearing (shaft pointing +Y!)
    # NEMA-17 normalized: base Z=0, flange Z=35, shaft Z=35..55.
    # Rot(-90, 0, 0) maps local +Z -> world +Y.
    # Placing base at Y = -62 puts shaft tip at Y = -7 (just outside front pillow Y=-5.5, clear!).
    asm.add(
        "adafruit:nema17_324",
        name="drive_nema17",
        location=b3d.Pos(drive_x, -62.0, shaft_z) * b3d.Rot(-90.0, 0.0, 0.0),
    )

    return asm


def run_build(out_dir: str | Path = "outputs/stress_03_conveyor") -> dict[str, Any]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    asm = build_conveyor(mode="full")
    inter = asm.check_interferences()
    mass = asm.compute_mass_properties()
    bom = BomGenerator.from_assembly(asm)
    exp = asm.export_all(root)
    bom_paths = bom.write_all(root)
    png_path = render_four_view(asm, root / "four_view.png")

    report = {
        "build": "stress_03_conveyor",
        "interference": inter.to_dict(),
        "mass_properties": mass.to_dict(),
        "bom_summary": bom.to_dict()["summary"],
        "exports": {
            **exp.to_dict(),
            "bom": {k: str(v) for k, v in bom_paths.items()},
            "four_view_png": str(png_path),
        },
        "warnings": list(asm.warnings),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run_build()
