"""Stress Build 07: 3-Tier Automated Storage Rack (ASRS) + XYZ Stacker Crane + 170cm Operator."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view
from mechmake.registry import REPO_ROOT


def build_asrs_rack(
    *,
    crane_x_mm: float = 1000.0,
    crane_z_mm: float = 820.0,
    mode: BuildMode = "proxy",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a 2000x800x1800 mm 3-bay x 3-tier 4040 ASRS rack with XYZ stacker crane."""
    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    asm = MechAssembly("stress_07_asrs_rack", registry=reg, mode=mode, fetch=False)

    bays = 3
    bay_w = 640.0  # 3 bays * 640 + 40 = 1960 mm total width
    depth = 760.0  # Y = 0..760
    height = 1800.0
    tiers_z = (220.0, 760.0, 1300.0)

    # 8 vertical 4040 rack uprights
    for ix in range(bays + 1):
        px = 20.0 + ix * bay_w
        for side, py in (("f", 20.0), ("r", depth - 20.0)):
            asm.add(
                "misumi:hfs8_4040",
                name=f"col_{ix}_{side}",
                length=height,
                location=b3d.Pos(px, py, 0.0),
            )

    # Horizontal front/rear shelf beams + side cross-ties on 3 shelf tiers + top tie
    for t_idx, z_c in enumerate((*tiers_z, height - 20.0)):
        for ix in range(bays):
            bx = 40.0 + ix * bay_w
            asm.add(
                "misumi:hfs8_4040",
                name=f"beam_f_{t_idx}_{ix}",
                length=bay_w - 40.0,
                location=b3d.Pos(bx, 20.0, z_c) * b3d.Rot(0.0, 90.0, 0.0),
            )
            asm.add(
                "misumi:hfs8_4040",
                name=f"beam_r_{t_idx}_{ix}",
                length=bay_w - 40.0,
                location=b3d.Pos(bx, depth - 20.0, z_c) * b3d.Rot(0.0, 90.0, 0.0),
            )
        for ix in range(bays + 1):
            px = 20.0 + ix * bay_w
            asm.add(
                "misumi:hfs8_4040",
                name=f"tie_{t_idx}_{ix}",
                length=depth - 80.0,
                location=b3d.Pos(px, 40.0, z_c) * b3d.Rot(-90.0, 0.0, 0.0),
            )

    # Shelf deck panels + pallet workboxes on all 3 bays x 3 tiers (9 pallets!)
    for t_idx, z_c in enumerate(tiers_z):
        shelf_top = z_c + 20.0
        for ix in range(bays):
            sx = 45.0 + ix * bay_w
            asm.add(
                "generic:panel_sheet",
                name=f"shelf_{t_idx}_{ix}",
                width=bay_w - 50.0,
                height=depth - 60.0,
                thickness=6.0,
                location=b3d.Pos(sx, 30.0, shelf_top),
            )
            # Simulated cargo tote on each shelf (260x320x180 mm)
            asm.add(
                "generic:panel_sheet",
                name=f"tote_{t_idx}_{ix}",
                width=260.0,
                height=320.0,
                thickness=180.0,
                location=b3d.Pos(sx + 160.0, 220.0, shelf_top + 7.0),
            )

    # XYZ Stacker Crane in front aisle (Y = -420)
    total_w = bays * bay_w + 40.0
    asm.add(
        "misumi:hfs8_4040",
        name="crane_floor_rail",
        length=total_w,
        location=b3d.Pos(0.0, -420.0, 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    asm.add(
        "misumi:hfs8_4040",
        name="crane_top_rail",
        length=total_w,
        location=b3d.Pos(0.0, -420.0, height - 20.0) * b3d.Rot(0.0, 90.0, 0.0),
    )
    # Crane moving Z-mast at X = crane_x_mm (between floor Z=40 and top Z=1760)
    asm.add(
        "misumi:hfs8_4040",
        name="crane_mast",
        length=height - 80.0,
        location=b3d.Pos(crane_x_mm, -420.0, 40.0),
    )
    # Crane fork carriage reaching toward rack (+Y) at Z = crane_z_mm
    asm.add(
        "generic:panel_sheet",
        name="crane_fork",
        width=280.0,
        height=380.0,
        thickness=16.0,
        location=b3d.Pos(crane_x_mm - 140.0, -395.0, crane_z_mm),
    )
    # Crane drive NEMA-17 mounted at base of mast
    asm.add(
        "adafruit:nema17_324",
        name="crane_drive_motor",
        location=b3d.Pos(crane_x_mm + 50.0, -420.0, 45.0),
    )

    # 170cm Human operator standing beside the rack for scale comparison
    asm.add(
        "generic:human_operator",
        name="operator_170cm",
        height_mm=1700,
        pose="standing",
        location=b3d.Pos(total_w + 380.0, -250.0, 0.0),
    )

    return asm


def run_build(out_dir: str | Path = "outputs/stress_07_asrs_rack") -> dict[str, Any]:
    t0 = time.perf_counter()
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    asm = build_asrs_rack(crane_x_mm=1000.0, crane_z_mm=820.0, mode="proxy")
    inter = asm.check_interferences()
    mass = asm.compute_mass_properties()
    bom = BomGenerator.from_assembly(asm)
    bom.write_all(root)
    png = render_four_view(asm, root / "four_view.png")

    report = {
        "build": "stress_07_asrs_rack",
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
