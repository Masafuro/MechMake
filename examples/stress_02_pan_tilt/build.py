"""Stress Build 02: 2-Axis Pan-Tilt Mechanism with RevoluteJoint kinematic sweep."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import build123d as b3d

from mechmake import BomGenerator, BuildMode, CatalogRegistry, MechAssembly, render_four_view


def build_pan_tilt(
    *,
    pan_deg: float = 0.0,
    tilt_deg: float = 0.0,
    mode: BuildMode = "full",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a 2-DOF pan-tilt head at specified pan/tilt RevoluteJoint angles."""
    asm = MechAssembly(
        f"stress_02_pan_tilt_p{int(pan_deg)}_t{int(tilt_deg)}",
        registry=registry,
        mode=mode,
        fetch=False,
        allow_proxy=True,
    )

    # Heavy 2020 base foot (100 mm along X)
    asm.add(
        "misumi:hfs5_2020",
        name="base_foot",
        length=100.0,
        location=b3d.Pos(-50.0, 0.0, 10.0) * b3d.Rot(0.0, 90.0, 0.0),
    )

    # Pan servo (DYNAMIXEL XL430 Proxy) seated on top of base_foot at Z=20
    asm.add(
        "robotis:xl430_w250",
        name="pan_servo",
        location=b3d.Pos(0.0, 0.0, 20.0),
    )

    # U-bracket attached to pan_servo's RevoluteJoint with dynamic pan_deg!
    asm.attach(
        "pan_servo",
        "horn_axis",
        "custom_3dp:pan_tilt_u_bracket",
        "pan_mount",
        name="u_bracket",
        angle=pan_deg,
    )

    # Real STEP micro servo mounted sideways on U-bracket inner wall
    asm.attach(
        "u_bracket",
        "tilt_servo_seat",
        "adafruit:micro_servo_1143",
        "bottom",
        name="tilt_servo",
    )

    # Sensor head attached to tilt_servo's RevoluteJoint with dynamic tilt_deg!
    asm.attach(
        "tilt_servo",
        "horn_axis",
        "custom_3dp:tilt_sensor_head",
        "horn_mount",
        name="sensor_head",
        angle=tilt_deg,
    )

    return asm


def run_sweep(out_dir: str | Path = "outputs/stress_02_pan_tilt") -> list[dict[str, Any]]:
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    poses = [
        ("neutral", 0.0, 0.0),
        ("angled", 45.0, 35.0),
        ("swept_back", 315.0, -75.0),
    ]
    results: list[dict[str, Any]] = []
    for tag, pan, tilt in poses:
        pdir = root / tag
        asm = build_pan_tilt(pan_deg=pan, tilt_deg=tilt, mode="full")
        inter = asm.check_interferences()
        mass = asm.compute_mass_properties()
        bom = BomGenerator.from_assembly(asm)
        png = render_four_view(asm, pdir / "four_view.png")
        if tag == "neutral":
            asm.export_all(pdir)
            bom.write_all(pdir)
        entry = {
            "pose": tag,
            "pan_deg": pan,
            "tilt_deg": tilt,
            "interference": inter.to_dict(),
            "center_of_mass_mm": mass.to_dict()["center_of_mass_mm"],
            "total_mass_g": mass.to_dict()["total_mass_g"],
            "four_view_png": str(png),
        }
        results.append(entry)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return results


if __name__ == "__main__":
    run_sweep()
