"""MechMake MVP E2E Example: 2020 Frame Rig with 3DP Mount, NEMA-17, Stamp-S3, and DYNAMIXEL.

Run inside the MechMake Docker container:
    docker compose run --rm mechmake python examples/mvp_frame_rig/build.py --mode proxy
    docker compose run --rm mechmake python examples/mvp_frame_rig/build.py --mode full --fetch
"""

from __future__ import annotations

import argparse
import json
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
)


def build_mvp_frame_rig(
    *,
    mode: BuildMode = "proxy",
    fetch: bool = False,
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Assemble a 4-layer hardware rig combining parametric, STEP, 3DP, and BOM-only parts."""
    asm = MechAssembly(
        "mvp_frame_rig",
        registry=registry,
        mode=mode,
        fetch=fetch,
        allow_proxy=True,
    )

    # Layer 1: Horizontal 2020 base rail along +X (X=0..180, Y=-10..10, Z=0..20)
    asm.add(
        "misumi:hfs5_2020",
        name="base_rail",
        length=180,
        location=b3d.Pos(0.0, 0.0, 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )

    # Layer 1: Vertical 2020 upright post along +Z (X=0..20, Y=-10..10, Z=20..180)
    asm.add(
        "misumi:hfs5_2020",
        name="upright_post",
        length=160,
        location=b3d.Pos(10.0, 0.0, 20.0),
    )

    # Layer 1: Corner bracket in inner corner (X=20, Y=0, Z=20) -> auto-expands T-nuts & M5x10
    asm.add(
        "misumi:hblfsn5",
        name="corner_bracket",
        location=b3d.Pos(20.0, 0.0, 20.0),
    )

    # Layer 4: Custom 3D-printed NEMA-17 mount on front face (Y=+10) of base_rail
    asm.add(
        "custom_3dp:nema17_2020_mount",
        name="motor_mount",
        location=b3d.Pos(100.0, 10.0, 0.0),
    )

    # Layer 2: NEMA-17 stepper motor attached cleanly onto the 3DP mount shelf
    asm.attach(
        "motor_mount",
        "motor_seat",
        "adafruit:nema17_324",
        "base",
        name="nema17_motor",
    )

    # Layer 2: M5Stack Stamp-S3 controller mounted flat on top of base_rail (Z=20)
    asm.add(
        "m5stack:stamp_s3",
        name="stamp_s3",
        location=b3d.Pos(150.0, -9.0, 20.0),
    )

    # Layer 3 (manual STEP with Proxy fallback): DYNAMIXEL XL430 attached on top of upright_post
    asm.attach(
        "upright_post",
        "end_max",
        "robotis:xl430_w250",
        "bottom_mount",
        name="xl430_servo",
    )

    return asm


def run_build(
    out_dir: str | Path,
    *,
    mode: BuildMode = "proxy",
    fetch: bool = False,
    registry: CatalogRegistry | None = None,
) -> dict[str, Any]:
    """Execute full MechMake build: assemble -> verify -> BOM -> export -> 4-view PNG."""
    t0 = time.perf_counter()
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    asm = build_mvp_frame_rig(mode=mode, fetch=fetch, registry=registry)
    interference = asm.check_interferences()
    mass_props = asm.compute_mass_properties()
    bom = BomGenerator.from_assembly(asm)

    export_summary = asm.export_all(root)
    bom_paths = bom.write_all(root)
    png_path = render_four_view(asm, root / "four_view.png")

    report = {
        "assembly": asm.name,
        "mode": mode,
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "interference": interference.to_dict(),
        "mass_properties": mass_props.to_dict(),
        "bom_summary": bom.to_dict()["summary"],
        "exports": {
            **export_summary.to_dict(),
            "bom": {k: str(v) for k, v in bom_paths.items()},
            "four_view_png": str(png_path),
        },
        "warnings": list(asm.warnings),
    }
    (root / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the MechMake MVP Frame Rig example.")
    parser.add_argument(
        "--mode",
        choices=("proxy", "full"),
        default="proxy",
        help="Build mode: 'proxy' for fast iteration or 'full' for real vendor STEPs.",
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Automatically download direct_url STEP files into cache/ when missing.",
    )
    parser.add_argument(
        "--out",
        default="outputs/mvp_frame_rig",
        help="Output directory for build artifacts.",
    )
    args = parser.parse_args()

    report = run_build(args.out, mode=args.mode, fetch=args.fetch)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["interference"]["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
