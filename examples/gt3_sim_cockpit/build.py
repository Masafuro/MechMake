"""Mid-Pro GT3 Sim Racing Cockpit (4080/4040 Extrusion + Independent 27"x3 Triple Monitor Stand).

Demonstrates:
- Heavy-duty 4080 main rails & uprights with 6mm CNC aluminum gusset plates (15Nm DD + 100kg brake)
- Independent straddle 27"x3 triple-monitor stand (55 deg angled wings) via `add_subassembly`
- `FEAT-001` (`reference=True`): seated GT3 driver, FIA bucket seat, DD wheelbase, 3-pedals,
  shifter/handbrake, and 3x 27" monitors included in renders & clearance checks, excluded from
  MISUMI/hardware procurement BOM & bare-rig mass/CoM.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any, Literal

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

DriveSide = Literal["lhd", "rhd"]


def _rot_4080_along_x() -> b3d.Location:
    """Orient HFS8-4080 so length runs +X, 40mm width runs Y, and 80mm height runs Z."""
    return b3d.Rot(90.0, 0.0, 0.0) * b3d.Rot(0.0, 90.0, 0.0)


def build_triple_monitor_stand(
    *,
    eye_z_mm: float = 1050.0,
    wing_angle_deg: float = 55.0,
    include_monitors: bool = True,
    mode: BuildMode = "full",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build an independent straddle 4080/4040 triple-monitor stand centered at X=0, Y=0."""
    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    stand = MechAssembly("gt3_triple_monitor_stand", registry=reg, mode=mode, fetch=False)

    foot_h = 30.0
    leg_y = 440.0  # straddles wide outside the 660mm-wide cockpit uprights!
    leg_len = 560.0  # X = -280..+280

    # 1. Floor legs (4040) on 4x M8 leveling feet + end caps
    for side_lbl, sy in (("r", -leg_y), ("l", leg_y)):
        for end_lbl, fx in (("b", -240.0), ("f", 240.0)):
            stand.add(
                "generic:leveling_foot_m8",
                name=f"foot_{side_lbl}{end_lbl}",
                location=b3d.Pos(fx, sy, 0.0),
            )
        stand.add(
            "misumi:hfs8_4040",
            name=f"leg_{side_lbl}",
            length=leg_len,
            location=b3d.Pos(-leg_len / 2.0, sy, foot_h + 20.0) * b3d.Rot(0.0, 90.0, 0.0),
        )
        stand.add(
            "misumi:hfc8_4040",
            name=f"leg_cap_{side_lbl}_b",
            location=b3d.Pos(-leg_len / 2.0, sy, foot_h + 20.0) * b3d.Rot(0.0, -90.0, 0.0),
        )
        stand.add(
            "misumi:hfc8_4040",
            name=f"leg_cap_{side_lbl}_f",
            location=b3d.Pos(leg_len / 2.0, sy, foot_h + 20.0) * b3d.Rot(0.0, 90.0, 0.0),
        )

    # 2. Two vertical 4080 monitor uprights (80mm deep along X, 40mm wide along Y, Z = 70..eye_z+60)
    up_z0 = foot_h + 40.0  # 70.0
    up_h = (eye_z_mm + 60.0) - up_z0
    for side_lbl, sy in (("r", -leg_y), ("l", leg_y)):
        stand.add(
            "misumi:hfs8_4080",
            name=f"upright_{side_lbl}",
            length=up_h,
            location=b3d.Pos(0.0, sy, up_z0) * b3d.Rot(0.0, 0.0, 90.0),
        )
        stand.add(
            "misumi:hfc8_4080",
            name=f"upright_cap_{side_lbl}",
            location=b3d.Pos(0.0, sy, up_z0 + up_h) * b3d.Rot(0.0, 0.0, 90.0),
        )
        # Front/back corner brackets tying upright to floor leg
        stand.add(
            "misumi:hblfsn8",
            name=f"leg_bkt_{side_lbl}_f",
            location=b3d.Pos(40.0, sy, up_z0),
        )
        stand.add(
            "misumi:hblfsn8",
            name=f"leg_bkt_{side_lbl}_b",
            location=b3d.Pos(-40.0, sy, up_z0) * b3d.Rot(0.0, 0.0, 180.0),
        )

    # 3. Main center horizontal 4040 crossbar mounted on -X (driver) face of uprights at Z = eye_z
    #    Uprights occupy X = -40..+40 -> center beam occupies X = -80..-40 (center X = -60)
    #    Hinges sit at Y = +/-336 so 55-deg wing arms align dead-center behind the side VESA plates!
    bar_x = -60.0
    center_bar_len = 634.0  # Y = -317..+317 (hinge knuckles at +/-336)
    stand.add(
        "misumi:hfs8_4040",
        name="center_beam",
        length=center_bar_len,
        location=b3d.Pos(bar_x, -center_bar_len / 2.0, eye_z_mm) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    # Bridge bar behind uprights connecting both uprights across Y = -420..+420 at Z = eye_z
    stand.add(
        "misumi:hfs8_4040",
        name="rear_tie_beam",
        length=840.0,
        location=b3d.Pos(0.0, -420.0, eye_z_mm) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    # Two short 4040 spacer blocks tying center_beam (X=-60) to rear_tie_beam (X=0)
    for side_lbl, sy in (("r", -240.0), ("l", 240.0)):
        stand.add(
            "misumi:hfs8_4040",
            name=f"beam_spacer_{side_lbl}",
            length=20.0,
            location=b3d.Pos(-40.0, sy, eye_z_mm) * b3d.Rot(0.0, 90.0, 0.0),
        )
    # Corner brackets tying rear_tie_beam to both uprights cleanly underneath (Z = eye_z - 20)
    stand.add(
        "misumi:hblfsn8",
        name="top_bkt_r",
        location=b3d.Pos(0.0, -420.0, eye_z_mm - 20.0)
        * b3d.Rot(0.0, 0.0, 90.0)
        * b3d.Rot(180.0, 0.0, 0.0),
    )
    stand.add(
        "misumi:hblfsn8",
        name="top_bkt_l",
        location=b3d.Pos(0.0, 420.0, eye_z_mm - 20.0)
        * b3d.Rot(0.0, 0.0, -90.0)
        * b3d.Rot(180.0, 0.0, 0.0),
    )

    # 4. Left & Right 55-deg angled wing arms + pivot hinges aligned to side VESA mounts
    arm_len = 600.0
    rad = math.radians(wing_angle_deg)
    hinge_y = 336.0
    for side_lbl, sign in (("r", -1.0), ("l", 1.0)):
        hy = sign * hinge_y
        stand.add(
            "generic:triple_monitor_hinge",
            name=f"hinge_{side_lbl}",
            location=b3d.Pos(bar_x, hy, eye_z_mm),
        )
        # Arm starts 33mm past hinge center so the 40x40 rotated corner clears the 38x38 knuckle!
        dir_x = -math.sin(rad)
        dir_y = sign * math.cos(rad)
        start_x = bar_x + 33.0 * dir_x
        start_y = hy + 33.0 * dir_y
        arm_plane = b3d.Plane(
            origin=(start_x, start_y, eye_z_mm),
            x_dir=(0.0, 0.0, 1.0),
            z_dir=(dir_x, dir_y, 0.0),
        )
        stand.add(
            "misumi:hfs8_4040",
            name=f"wing_arm_{side_lbl}",
            length=arm_len,
            location=arm_plane.location,
        )
        cap_plane = b3d.Plane(
            origin=(start_x + arm_len * dir_x, start_y + arm_len * dir_y, eye_z_mm),
            x_dir=(0.0, 0.0, 1.0),
            z_dir=(dir_x, dir_y, 0.0),
        )
        stand.add(
            "misumi:hfc8_4040",
            name=f"wing_cap_{side_lbl}",
            location=cap_plane.location,
        )

    # 5. Three VESA 100x100 mounts (BOM items) + Three 27" Gaming Monitors (`reference=True`)
    center_vesa_plane = b3d.Plane(
        origin=(bar_x - 20.0, 0.0, eye_z_mm),
        x_dir=(0.0, 1.0, 0.0),
        z_dir=(-1.0, 0.0, 0.0),
    )
    stand.add("generic:vesa_mount_100", name="vesa_center", location=center_vesa_plane.location)
    if include_monitors:
        stand.add(
            "generic:gaming_monitor",
            name="monitor_center",
            location=b3d.Pos(bar_x - 26.0, 0.0, eye_z_mm),
            reference=True,
        )

    # Side VESA plates mounted flush on the driver-facing face of each wing_arm (20mm from arm axis)
    mon_w = 612.0
    for side_lbl, sign in (("r", -1.0), ("l", 1.0)):
        dir_x = -math.sin(rad)
        dir_y = sign * math.cos(rad)
        in_x = -math.cos(rad)
        in_y = -sign * math.sin(rad)

        # Midpoint along wing_arm (370mm past hinge center) clears center bezel cleanly!
        arm_mid_x = bar_x + 370.0 * dir_x
        arm_mid_y = sign * hinge_y + 370.0 * dir_y
        vesa_rail_x = arm_mid_x + 20.0 * in_x
        vesa_rail_y = arm_mid_y + 20.0 * in_y
        vesa_back_x = vesa_rail_x + 6.0 * in_x
        vesa_back_y = vesa_rail_y + 6.0 * in_y

        vesa_plane = b3d.Plane(
            origin=(vesa_rail_x, vesa_rail_y, eye_z_mm),
            x_dir=(dir_x, dir_y, 0.0),
            z_dir=(in_x, in_y, 0.0),
        )
        stand.add("generic:vesa_mount_100", name=f"vesa_{side_lbl}", location=vesa_plane.location)
        if include_monitors:
            mon_yaw = math.degrees(math.atan2(-in_y, -in_x))
            stand.add(
                "generic:gaming_monitor",
                name=f"monitor_{side_lbl}",
                width_mm=mon_w,
                location=b3d.Pos(vesa_back_x, vesa_back_y, eye_z_mm) * b3d.Rot(0.0, 0.0, mon_yaw),
                reference=True,
            )

    return stand


def build_gt3_cockpit(
    *,
    drive_side: DriveSide = "lhd",
    driver_height_mm: float = 1720.0,
    include_triple_monitors: bool = True,
    include_references: bool = True,
    mode: BuildMode = "full",
    registry: CatalogRegistry | None = None,
) -> MechAssembly:
    """Build a complete Mid-Pro GT3 Sim Racing Cockpit with optional triple monitor stand."""
    reg = registry if registry is not None else CatalogRegistry([REPO_ROOT / "catalog"])
    rig = MechAssembly(f"gt3_sim_cockpit_{drive_side}", registry=reg, mode=mode, fetch=False)

    foot_h = 30.0
    rail_len = 1360.0
    rail_y = 270.0  # inner clearance Y = -250..+250 (500mm), outer Y = +/-290 (580mm)
    rail_z_center = foot_h + 40.0  # 4080 spans Z = 30..110
    rail_top_z = foot_h + 80.0  # Z = 110.0

    # 1. Six M8 heavy leveling feet supporting the 4080 main base rails (Z = 0..30)
    for x_lbl, fx in (("rear", 80.0), ("mid", 680.0), ("front", 1280.0)):
        for y_lbl, fy in (("r", -rail_y), ("l", rail_y)):
            rig.add(
                "generic:leveling_foot_m8",
                name=f"foot_{x_lbl}_{y_lbl}",
                location=b3d.Pos(fx, fy, 0.0),
            )

    # 2. Two 4080 heavy main longitudinal rails (X = 0..1360, Y = +/-270, Z = 30..110) + end caps
    for y_lbl, fy in (("r", -rail_y), ("l", rail_y)):
        rig.add(
            "misumi:hfs8_4080",
            name=f"main_rail_{y_lbl}",
            length=rail_len,
            location=b3d.Pos(0.0, fy, rail_z_center) * _rot_4080_along_x(),
        )
        rig.add(
            "misumi:hfc8_4080",
            name=f"main_cap_{y_lbl}_rear",
            location=b3d.Pos(0.0, fy, rail_z_center)
            * b3d.Rot(90.0, 0.0, 0.0)
            * b3d.Rot(0.0, -90.0, 0.0),
        )
        rig.add(
            "misumi:hfc8_4080",
            name=f"main_cap_{y_lbl}_front",
            location=b3d.Pos(rail_len, fy, rail_z_center) * _rot_4080_along_x(),
        )

    # 3. Four 4040 structural crossbars spanning Y = -250..+250 (Z = 70..110 flush with top!)
    cross_z = rail_top_z - 20.0  # Z = 90.0
    for cname, cx in (
        ("cross_rear", 20.0),
        ("cross_seat", 500.0),
        ("cross_pedal_rear", 940.0),
        ("cross_front", 1340.0),
    ):
        rig.add(
            "misumi:hfs8_4040",
            name=cname,
            length=500.0,
            location=b3d.Pos(cx, -250.0, cross_z) * b3d.Rot(-90.0, 0.0, 0.0),
        )
        # Brackets on both ends tucked cleanly inside under crossbar (Z = 30..70, Y inward!)
        rig.add(
            "misumi:hblfsn8",
            name=f"bkt_{cname}_r",
            location=b3d.Pos(cx, -250.0, cross_z - 20.0)
            * b3d.Rot(0.0, 0.0, 90.0)
            * b3d.Rot(180.0, 0.0, 0.0),
        )
        rig.add(
            "misumi:hblfsn8",
            name=f"bkt_{cname}_l",
            location=b3d.Pos(cx, 250.0, cross_z - 20.0)
            * b3d.Rot(0.0, 0.0, -90.0)
            * b3d.Rot(180.0, 0.0, 0.0),
        )

    # 4. Longitudinal 4040 Seat Rails on top of cross_rear & cross_seat (X = 20..520, Z = 110..150)
    seat_rail_z = rail_top_z + 20.0  # Z = 130.0 (top Z = 150.0)
    for y_lbl, sy in (("r", -215.0), ("l", 215.0)):
        rig.add(
            "misumi:hfs8_4040",
            name=f"seat_rail_{y_lbl}",
            length=500.0,
            location=b3d.Pos(20.0, sy, seat_rail_z) * b3d.Rot(0.0, 90.0, 0.0),
        )
        rig.add(
            "misumi:hfc8_4040",
            name=f"seat_cap_{y_lbl}_rear",
            location=b3d.Pos(20.0, sy, seat_rail_z) * b3d.Rot(0.0, -90.0, 0.0),
        )
        rig.add(
            "misumi:hfc8_4040",
            name=f"seat_cap_{y_lbl}_front",
            location=b3d.Pos(520.0, sy, seat_rail_z) * b3d.Rot(0.0, 90.0, 0.0),
        )

    # 5. Heavy 4080 Steering Uprights (X = 855, Y = +/-310 outside main rails, Z = 30..750)
    #    + 6mm CNC Aluminum Sandwich Gusset Plates (`misumi:shpt8_4080`)
    up_x = 855.0
    up_y = rail_y + 40.0  # +/-310 (flush outside main_rail Y = +/-290)
    up_h = 720.0
    for y_lbl, sign in (("r", -1.0), ("l", 1.0)):
        sy = sign * up_y
        rig.add(
            "misumi:hfs8_4080",
            name=f"steer_upright_{y_lbl}",
            length=up_h,
            location=b3d.Pos(up_x, sy, foot_h) * b3d.Rot(0.0, 0.0, 90.0),
        )
        rig.add(
            "misumi:hfc8_4080",
            name=f"steer_cap_{y_lbl}",
            location=b3d.Pos(up_x, sy, foot_h + up_h) * b3d.Rot(0.0, 0.0, 90.0),
        )
        # 6mm gusset plate bolted flush onto outer face (Y = +/-330..+/-336)
        # shpt8_4080 is in X=0..6, Y=-80..+80, Z=0..160 -> Rot(0, 0, +/-90) maps X->+/-Y, Y->X!
        g_y = sign * (up_y + 20.0)
        g_rot = b3d.Rot(0.0, 0.0, 90.0) if sign > 0 else b3d.Rot(0.0, 0.0, -90.0)
        rig.add(
            "misumi:shpt8_4080",
            name=f"gusset_{y_lbl}",
            location=b3d.Pos(up_x, g_y, foot_h) * g_rot,
        )

    # 6. Wheel Deck Crossbar (4040 between uprights at Z = 600..640) + 12 deg upward-tilted deck
    wheel_z = 620.0
    rig.add(
        "misumi:hfs8_4040",
        name="wheel_crossbar",
        length=580.0,  # Y = -290..+290 flush between uprights
        location=b3d.Pos(up_x, -290.0, wheel_z) * b3d.Rot(-90.0, 0.0, 0.0),
    )
    rig.add(
        "misumi:hblfsn8",
        name="wheel_bkt_r",
        location=b3d.Pos(up_x, -290.0, wheel_z - 20.0)
        * b3d.Rot(0.0, 0.0, 90.0)
        * b3d.Rot(180.0, 0.0, 0.0),
    )
    rig.add(
        "misumi:hblfsn8",
        name="wheel_bkt_l",
        location=b3d.Pos(up_x, 290.0, wheel_z - 20.0)
        * b3d.Rot(0.0, 0.0, -90.0)
        * b3d.Rot(180.0, 0.0, 0.0),
    )

    # 8mm wheel deck plate tilted +12 deg so steering rim points UP toward driver's shoulders.
    # Pivot at Z = wheel_z + 67 clears wheel_crossbar (Z=640), seated on short 4040 risers.
    for y_lbl, sy in (("r", -70.0), ("l", 70.0)):
        rig.add(
            "misumi:hfs8_4040",
            name=f"wheel_riser_{y_lbl}",
            length=23.5,
            location=b3d.Pos(up_x, sy, wheel_z + 20.0),
        )
    wheel_tilt = b3d.Pos(up_x + 10.0, 0.0, wheel_z + 67.0) * b3d.Rot(0.0, 12.0, 0.0)
    rig.add(
        "generic:panel_sheet",
        name="wheel_deck_plate",
        width=220.0,
        height=180.0,
        thickness=8.0,
        location=wheel_tilt * b3d.Pos(-110.0, -90.0, 0.0),
    )

    # 7. Heavy Load-Cell Pedal Deck (4040 risers at X=1340 + 12 deg tilted 8mm aluminum plate)
    #    Rear edge rests directly on cross_pedal_rear (X=940, Z=110); front edge rests on risers!
    for y_lbl, sy in (("r", -180.0), ("l", 180.0)):
        rig.add(
            "misumi:hfs8_4040",
            name=f"pedal_riser_{y_lbl}",
            length=72.0,
            location=b3d.Pos(1340.0, sy, rail_top_z),
        )
    pedal_origin = b3d.Pos(1165.0, 0.0, 152.0) * b3d.Rot(0.0, -12.0, 0.0)
    rig.add(
        "generic:panel_sheet",
        name="pedal_deck_plate",
        width=390.0,
        height=400.0,
        thickness=8.0,
        location=pedal_origin * b3d.Pos(-195.0, -200.0, 0.0),
    )

    # 8. Dual-Supported Shifter & Handbrake Side Arm (LHD -> right Y=-270; RHD -> left Y=+270)
    shifter_sign = -1.0 if drive_side == "lhd" else 1.0
    shifter_y = shifter_sign * rail_y
    shifter_arm_z = 560.0  # arm occupies Z = 540..580
    # Rear support pillar rising from main base rail at X = 480
    rig.add(
        "misumi:hfs8_4040",
        name="shifter_rear_post",
        length=shifter_arm_z - 20.0 - rail_top_z,
        location=b3d.Pos(480.0, shifter_y, rail_top_z),
    )
    rig.add(
        "misumi:hblfsn8",
        name="shifter_post_bkt",
        location=b3d.Pos(500.0, shifter_y, rail_top_z),
    )
    # Horizontal 4040 shifter arm spanning X = 460..815 (supported at BOTH ends)
    arm_len = (up_x - 40.0) - 460.0  # 355 mm
    rig.add(
        "misumi:hfs8_4040",
        name="shifter_arm",
        length=arm_len,
        location=b3d.Pos(460.0, shifter_y, shifter_arm_z) * b3d.Rot(0.0, 90.0, 0.0),
    )
    rig.add(
        "misumi:hfc8_4040",
        name="shifter_arm_cap",
        location=b3d.Pos(460.0, shifter_y, shifter_arm_z) * b3d.Rot(0.0, -90.0, 0.0),
    )
    rig.add(
        "misumi:hblfsn8",
        name="shifter_front_bkt",
        location=b3d.Pos(up_x - 40.0, shifter_y, shifter_arm_z - 20.0) * b3d.Rot(180.0, 0.0, 180.0),
    )

    # 9. Reference Equipment & Seated GT3 Driver (`FEAT-001: reference=True`)
    if include_references:
        # FIA Full Bucket Seat resting on seat rails (Z = 150)
        rig.add(
            "generic:bucket_seat",
            name="gt3_bucket_seat",
            location=b3d.Pos(270.0, 0.0, 150.0),
            reference=True,
        )
        # 15Nm Direct-Drive Wheelbase + 300mm GT3 Wheel on tilted wheel deck plate
        rig.add(
            "generic:dd_wheelbase",
            name="dd_wheelbase_15nm",
            location=wheel_tilt * b3d.Pos(0.0, 0.0, 8.0),
            reference=True,
        )
        # 100kg Load-Cell 3-Pedal Set on tilted pedal deck plate
        rig.add(
            "generic:racing_pedals",
            name="loadcell_pedals",
            location=pedal_origin * b3d.Pos(0.0, 0.0, 8.0),
            reference=True,
        )
        # Sequential Shifter + Handbrake on side arm (Z = 580)
        rig.add(
            "generic:sim_shifter_handbrake",
            name="shifter_handbrake",
            location=b3d.Pos(635.0, shifter_y, shifter_arm_z + 20.0),
            reference=True,
        )
        # Seated 172cm GT3 Driver (`pose="driving"`) — hip at (235, 0, 345), facing +X!
        rig.add(
            "generic:human_operator",
            name="gt3_driver_172cm",
            height_mm=driver_height_mm,
            pose="driving",
            location=b3d.Pos(235.0, 0.0, 345.0) * b3d.Rot(0.0, 0.0, -90.0),
            reference=True,
        )

    # 10. Independent Straddle 27"x3 Triple Monitor Stand merged via `add_subassembly`!
    if include_triple_monitors:
        # Stand upright at X = 930 -> center screen at X = 820 (65mm above DD motor)
        stand_sub = build_triple_monitor_stand(
            eye_z_mm=1050.0,
            wing_angle_deg=55.0,
            include_monitors=include_references,
            mode=mode,
            registry=reg,
        )
        rig.add_subassembly(
            stand_sub,
            prefix="mon",
            location=b3d.Pos(930.0, 0.0, 0.0),
            skip_internal_interference=False,
        )

    return rig


def run_build(out_dir: str | Path = "outputs/gt3_sim_cockpit") -> dict[str, Any]:
    """Build GT3 cockpit + triple monitors, verify clearance/connectivity/BOM, render views."""
    t0 = time.perf_counter()
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    rig = build_gt3_cockpit(
        drive_side="lhd",
        driver_height_mm=1720.0,
        include_triple_monitors=True,
        include_references=True,
        mode="full",
    )

    # Check BOTH full clearance (including driver & equipment) and bare structure connectivity!
    inter_all = rig.check_interferences(include_references=True)
    inter_struct = rig.check_interferences(include_references=False)
    # Note: cockpit + independent monitor stand are 2 separate floor-standing connected assemblies!
    conn = rig.check_connectivity(contact_margin_mm=1.0, include_references=False)

    mass_rig = rig.compute_mass_properties(include_references=False)
    mass_total = rig.compute_mass_properties(include_references=True)
    bom_rig = BomGenerator.from_assembly(rig, include_references=False)
    bom_paths = bom_rig.write_all(root)

    six_full = render_four_view(
        rig,
        root / "six_view_full.png",
        views="six",
        panel_size=(480, 360),
    )
    four_frame = render_four_view(
        rig,
        root / "four_view_frame_only.png",
        views="four",
        hide_references=True,
        panel_size=(560, 420),
    )
    zoom_ergo = render_zoom_view(
        rig,
        root / "zoom_driver_cockpit.png",
        target=("dd_wheelbase_15nm", "wheel_crossbar", "shifter_handbrake"),
        padding_mm=180.0,
        panel_size=(480, 360),
    )

    report = {
        "build": "gt3_sim_cockpit_lhd_triple27",
        "total_instances": len(rig),
        "structural_instances": sum(1 for i in rig.instances if not i.is_reference),
        "reference_instances": sum(1 for i in rig.instances if i.is_reference),
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "interference_structure_only": inter_struct.to_dict(),
        "interference_with_driver_and_gear": inter_all.to_dict(),
        "connectivity_structural_components": conn.to_dict(),
        "bare_rig_mass_kg": round(mass_rig.total_mass_g / 1000.0, 2),
        "bare_rig_com_mm": mass_rig.to_dict()["center_of_mass_mm"],
        "loaded_with_gear_mass_kg": round(mass_total.total_mass_g / 1000.0, 2),
        "bom_rig_summary": bom_rig.to_dict()["summary"],
        "outputs": {
            "bom": {k: str(v) for k, v in bom_paths.items()},
            "six_view_full_png": str(six_full),
            "four_view_frame_only_png": str(four_frame),
            "zoom_driver_cockpit_png": str(zoom_ergo),
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    run_build()
