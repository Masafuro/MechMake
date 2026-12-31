"""Stress Build 04: 2-Piece 3DP Control Box with 3 Real Vendor PCB STEPs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view


def build_control_box(
    *,
    include_lid: bool = True,
    mode: BuildMode = "full",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a 2-piece 3DP enclosure housing Feather M4, Stamp-S3, and PiTFT 2.8."""
    asm = MechAssembly(
        "stress_04_control_box" if include_lid else "stress_04_control_box_open",
        registry=registry,
        mode=mode,
        fetch=False,
        allow_proxy=True,
    )

    asm.add("custom_3dp:ctrl_box_bottom", name="box_bottom")
    asm.attach(
        "box_bottom", "feather_seat", "adafruit:feather_m4_3857", "bottom_origin", name="feather_m4"
    )
    asm.attach("box_bottom", "stamp_seat", "m5stack:stamp_s3", "bottom_origin", name="stamp_s3")
    asm.attach(
        "box_bottom", "pitft_seat", "adafruit:pitft_28_2423", "bottom_origin", name="pitft_28"
    )
    if include_lid:
        asm.attach(
            "box_bottom", "lid_seat", "custom_3dp:ctrl_box_lid", "bottom_origin", name="box_lid"
        )

    return asm


def run_build(out_dir: str | Path = "outputs/stress_04_control_box") -> dict[str, Any]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    asm = build_control_box(include_lid=True, mode="full")
    inter = asm.check_interferences()
    mass = asm.compute_mass_properties()
    bom = BomGenerator.from_assembly(asm)
    exp = asm.export_all(root)
    bom_paths = bom.write_all(root)
    png_closed = render_four_view(asm, root / "four_view_closed.png")

    report = {
        "build": "stress_04_control_box",
        "interference": inter.to_dict(),
        "mass_properties": mass.to_dict(),
        "bom_summary": bom.to_dict()["summary"],
        "exports": {
            **exp.to_dict(),
            "bom": {k: str(v) for k, v in bom_paths.items()},
            "four_view_closed_png": str(png_closed),
        },
        "warnings": list(asm.warnings),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run_build()
