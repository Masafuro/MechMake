"""Stress Build 01: Gantry Camera Inspection Jig (closed 2020 portal + LinearJoint slide)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view


def build_gantry_jig(
    *,
    slide_pos_mm: float = 90.0,
    mode: BuildMode = "full",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a closed-loop 2020 gantry inspection jig with sliding camera carrier."""
    asm = MechAssembly(
        "stress_01_gantry_jig",
        registry=registry,
        mode=mode,
        fetch=False,
        allow_proxy=True,
    )

    portal_w = 220.0  # total outer X width (0..220)
    portal_h = 180.0  # total outer Z height (0..180)
    post_h = portal_h - 40.0  # vertical posts between bottom & top rails (Z=20..160)

    # Bottom horizontal rail: X=0..220, Y=-10..10, Z=0..20
    asm.add(
        "misumi:hfs5_2020",
        name="bottom_rail",
        length=portal_w,
        location=b3d.Pos(0.0, 0.0, 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )

    # Left and right vertical posts: Z=20..160
    asm.add(
        "misumi:hfs5_2020",
        name="post_left",
        length=post_h,
        location=b3d.Pos(10.0, 0.0, 20.0),
    )
    asm.add(
        "misumi:hfs5_2020",
        name="post_right",
        length=post_h,
        location=b3d.Pos(portal_w - 10.0, 0.0, 20.0),
    )

    # Top crossbar closing the portal loop: X=0..220, Y=-10..10, Z=160..180
    # Rot(0, 90, 0) maps local +Z -> world +X, local +X -> world -Z (downward!).
    # Therefore `slot_px` (local X=+10, axis +Z) lies on the BOTTOM face (Z=160) running +X!
    asm.add(
        "misumi:hfs5_2020",
        name="top_crossbar",
        length=portal_w,
        location=b3d.Pos(0.0, 0.0, portal_h - 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )

    # 4 inner corner brackets closing all 4 corners of the portal
    asm.add("misumi:hblfsn5", name="bkt_bl", location=b3d.Pos(20.0, 0.0, 20.0))
    asm.add(
        "misumi:hblfsn5",
        name="bkt_br",
        location=b3d.Pos(portal_w - 20.0, 0.0, 20.0) * b3d.Rot(0.0, 0.0, 180.0),
    )
    asm.add(
        "misumi:hblfsn5",
        name="bkt_tl",
        location=b3d.Pos(20.0, 0.0, portal_h - 20.0) * b3d.Rot(180.0, 0.0, 0.0),
    )
    asm.add(
        "misumi:hblfsn5",
        name="bkt_tr",
        location=b3d.Pos(portal_w - 20.0, 0.0, portal_h - 20.0) * b3d.Rot(0.0, 180.0, 0.0),
    )

    # 3DP PCB nest fixture centered on top of bottom_rail (X=110, Y=0, Z=20)
    asm.add(
        "custom_3dp:stamp_s3_fixture",
        name="pcb_fixture",
        location=b3d.Pos(portal_w / 2.0, 0.0, 20.0),
    )

    # Real STEP M5Stack Stamp-S3 seated inside fixture pocket via RigidJoint attach
    asm.attach(
        "pcb_fixture",
        "pcb_origin",
        "m5stack:stamp_s3",
        "bottom_origin",
        name="dut_stamp_s3",
    )

    # Sliding 3DP camera carrier attached directly to top_crossbar's bottom LinearJoint!
    asm.attach(
        "top_crossbar",
        "slot_px",
        "custom_3dp:gantry_camera_carrier",
        "slot_mount",
        name="camera_carrier",
        position=slide_pos_mm,
    )

    return asm


def run_build(out_dir: str | Path = "outputs/stress_01_gantry_jig") -> dict[str, Any]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    asm = build_gantry_jig(slide_pos_mm=110.0, mode="full")
    inter = asm.check_interferences()
    mass = asm.compute_mass_properties()
    bom = BomGenerator.from_assembly(asm)
    exp = asm.export_all(root)
    bom_paths = bom.write_all(root)
    png_path = render_four_view(asm, root / "four_view.png")

    report = {
        "build": "stress_01_gantry_jig",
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
