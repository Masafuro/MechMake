"""Unit tests for mechmake.renderer."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from conftest import write_yaml
from PIL import Image

from mechmake import (
    CatalogRegistry,
    MechAssembly,
    format_mass,
    render_four_view,
    render_view,
    render_zoom_view,
)
from mechmake.renderer import _format_mode_tag, _tessellate_assembly

pytest.importorskip("build123d")


def _build_render_assembly(tmp_path: Path) -> MechAssembly:
    cat = tmp_path / "catalog"
    base_dir = cat / "parametric" / "demo" / "base"
    write_yaml(
        base_dir / "part.yaml",
        {
            "id": "demo:base",
            "name": "Base Block",
            "vendor": "DEMO",
            "category": "frame",
            "source": {"type": "parametric", "file": "model.py", "entry": "build"},
            "physical": {"mass_g": 80.0, "color": [0.55, 0.58, 0.62]},
            "joints": {"top": {"type": "rigid", "origin": [0.0, 0.0, 5.0]}},
        },
    )
    (base_dir / "model.py").write_text(
        "import build123d as b3d\ndef build():\n    return b3d.Box(80.0, 50.0, 10.0)\n",
        encoding="utf-8",
    )

    tower_dir = cat / "parametric" / "demo" / "tower"
    write_yaml(
        tower_dir / "part.yaml",
        {
            "id": "demo:tower",
            "name": "Tower Cylinder",
            "vendor": "DEMO",
            "category": "actuator",
            "source": {"type": "parametric", "file": "model.py", "entry": "build"},
            "physical": {"mass_g": 40.0, "color": [0.18, 0.48, 0.82]},
            "joints": {"bottom": {"type": "rigid", "origin": [0.0, 0.0, 0.0]}},
        },
    )
    (tower_dir / "model.py").write_text(
        "import build123d as b3d\n"
        "def build():\n"
        "    return b3d.Pos(0.0, 0.0, 15.0) * b3d.Cylinder(radius=12.0, height=30.0)\n",
        encoding="utf-8",
    )

    reg = CatalogRegistry([cat], cache_dir=tmp_path / "cache")
    asm = MechAssembly("render_demo", registry=reg)
    asm.add("demo:base", name="base")
    asm.attach("base", "top", "demo:tower", "bottom", name="tower")
    return asm


def test_render_four_view_produces_colored_non_blank_png(tmp_path: Path) -> None:
    """Verify render_four_view creates a properly sized, shaded, non-blank PNG."""
    asm = _build_render_assembly(tmp_path)
    out_png = tmp_path / "four_view.png"

    result = render_four_view(asm, out_png, panel_size=(320, 240), show_com=True)
    assert result == out_png
    assert out_png.is_file()

    img = Image.open(out_png)
    assert img.size[0] == 640
    assert img.size[1] > 480

    arr = np.asarray(img)
    # Must contain multiple distinct colors (background, dark header, shaded parts, CoM red)
    assert float(arr.std()) > 20.0
    # Verify blue-ish tower pixels are present
    blue_pixels = int(np.sum((arr[:, :, 2] > 110) & (arr[:, :, 0] < 90)))
    assert blue_pixels > 100


def test_render_single_view(tmp_path: Path) -> None:
    """Verify render_view creates a single orthographic view PNG."""
    asm = _build_render_assembly(tmp_path)
    out_png = tmp_path / "iso.png"

    render_view(asm, out_png, size=(400, 300), title="Zoom Iso")
    img = Image.open(out_png)
    assert img.size == (400, 300)
    assert float(np.asarray(img).std()) > 15.0


def test_format_mass_and_mode_tag_mixed_proxy(tmp_path: Path) -> None:
    """BUG-002 & BUG-013: format_mass scales g->kg and mode tag distinguishes Mixed vs Proxy."""
    from conftest import export_raw_box_step

    assert format_mass(491.7) == "491.7 g"
    assert format_mass(2620.1) == "2.62 kg"
    assert format_mass(656909.1) == "656.9 kg"

    cat = tmp_path / "catalog"
    cache = tmp_path / "cache"
    for slug in ("real_part", "proxy_part"):
        write_yaml(
            cat / "step" / "demo" / slug / "part.yaml",
            {
                "id": f"demo:{slug}",
                "name": slug,
                "vendor": "DEMO",
                "category": "sensor",
                "source": {
                    "type": "step",
                    "file": "model.step",
                    "fallback": {"shape": "box", "size_mm": [20.0, 20.0, 20.0]},
                },
            },
        )
    reg = CatalogRegistry([cat], cache_dir=cache)
    export_raw_box_step(
        reg.canonical_step_cache_path(reg.get("demo:real_part")), (20.0, 20.0, 20.0)
    )

    asm_mixed = MechAssembly("mixed", registry=reg, mode="full", allow_proxy=True)
    asm_mixed.add("demo:real_part", name="r1")
    asm_mixed.add("demo:proxy_part", name="p1")
    assert _format_mode_tag(asm_mixed) == "Mixed: 1 Real / 1 Proxy"

    asm_real = MechAssembly("real_only", registry=reg, mode="full")
    asm_real.add("demo:real_part", name="r1")
    assert _format_mode_tag(asm_real) == "Real STEP"

    asm_proxy = MechAssembly("proxy_only", registry=reg, mode="proxy")
    asm_proxy.add("demo:real_part", name="r1")
    assert _format_mode_tag(asm_proxy) == "Proxy"


def test_grouped_legend_compacts_many_instances(tmp_path: Path) -> None:
    """BUG-001: Grouped Legend merges duplicate parts into `(xN)` and avoids towering images."""
    import build123d as b3d

    cat = tmp_path / "catalog"
    pdir = cat / "parametric" / "demo" / "cube"
    write_yaml(
        pdir / "part.yaml",
        {
            "id": "demo:cube",
            "name": "Demo Cube",
            "vendor": "DEMO",
            "category": "frame",
            "source": {"type": "parametric", "file": "model.py"},
            "physical": {"mass_g": 10.0, "color": [0.4, 0.5, 0.6]},
        },
    )
    (pdir / "model.py").write_text(
        "import build123d as b3d\ndef build():\n    return b3d.Box(20.0, 20.0, 20.0)\n",
        encoding="utf-8",
    )
    reg = CatalogRegistry([cat], cache_dir=tmp_path / "cache")
    asm = MechAssembly("many_cubes", registry=reg)
    for i in range(24):
        asm.add("demo:cube", name=f"c_{i}", location=b3d.Pos(i * 30.0, 0.0, 0.0))

    _, grouped_entries = _tessellate_assembly(asm, group_legend=True)
    assert len(grouped_entries) == 1
    assert "(x24)" in grouped_entries[0][0]

    png_grouped = render_four_view(asm, tmp_path / "grouped.png", panel_size=(320, 240))
    png_raw = render_four_view(
        asm,
        tmp_path / "raw.png",
        panel_size=(320, 240),
        group_legend=False,
        max_legend_rows=20,
    )
    assert Image.open(png_grouped).size[1] < Image.open(png_raw).size[1]


def test_hide_parts_six_view_translucent_and_zoom_view(tmp_path: Path) -> None:
    """BUG-009 & BUG-014: hide_parts, six-view (-X), translucent alpha, and render_zoom_view."""
    import build123d as b3d

    cat = tmp_path / "catalog"
    for slug, color, code in (
        (
            "shell",
            [0.4, 0.4, 0.45],
            "return b3d.Box(2000.0, 1000.0, 50.0)",
        ),
        (
            "glass",
            [0.5, 0.75, 0.9, 0.35],
            "return b3d.Box(120.0, 8.0, 120.0)",
        ),
        (
            "core",
            [0.95, 0.15, 0.15],
            "return b3d.Box(20.0, 20.0, 20.0)",
        ),
        (
            "lid",
            [0.2, 0.2, 0.25],
            "return b3d.Box(60.0, 60.0, 60.0)",
        ),
    ):
        pdir = cat / "parametric" / "demo" / slug
        write_yaml(
            pdir / "part.yaml",
            {
                "id": f"demo:{slug}",
                "name": slug,
                "vendor": "DEMO",
                "category": "enclosure",
                "source": {"type": "parametric", "file": "model.py"},
                "physical": {"mass_g": 10.0, "color": color},
            },
        )
        (pdir / "model.py").write_text(
            f"import build123d as b3d\ndef build():\n    {code}\n",
            encoding="utf-8",
        )

    reg = CatalogRegistry([cat], cache_dir=tmp_path / "cache")
    asm = MechAssembly("vis_test", registry=reg)
    asm.add("demo:shell", name="big_base", location=b3d.Pos(0.0, 0.0, -50.0))
    asm.add("demo:core", name="tiny_red_core", location=b3d.Pos(800.0, 0.0, 30.0))
    asm.add("demo:lid", name="opaque_lid", location=b3d.Pos(800.0, 0.0, 30.0))
    asm.add("demo:glass", name="front_glass", location=b3d.Pos(800.0, -80.0, 30.0))

    # 1. Six-view preset includes Left (-X) -> 3 columns wide
    six_png = render_four_view(
        asm,
        tmp_path / "six.png",
        panel_size=(240, 180),
        views="six",
        hide_parts=["opaque_lid"],
    )
    assert Image.open(six_png).size[0] == 720

    # 2. Zoom view on tiny 20mm red core inside 2000mm rig with opaque_lid hidden & glass in front
    zoom_png = render_zoom_view(
        asm,
        tmp_path / "zoom.png",
        target="tiny_red_*",
        padding_mm=20.0,
        panel_size=(240, 180),
        hide_parts=["opaque_lid"],
        view_dir=(0.0, -1.0, 0.0),
    )
    z_arr = np.asarray(Image.open(zoom_png))
    # Red core must shine clearly through the translucent glass in zoomed Front (-Y) view!
    red_ish = int(np.sum((z_arr[:, :, 0] > 120) & (z_arr[:, :, 0] > z_arr[:, :, 1] + 25)))
    assert red_ish > 200


def test_sphere_rendering_suppresses_splat_speckle(tmp_path: Path) -> None:
    """BUG-011: Smooth sphere rendered via splat path has no black internal speckle noise."""
    cat = tmp_path / "catalog"
    sdir = cat / "parametric" / "demo" / "sphere"
    write_yaml(
        sdir / "part.yaml",
        {
            "id": "demo:sphere",
            "name": "Smooth Sphere",
            "vendor": "DEMO",
            "category": "other",
            "source": {"type": "parametric", "file": "model.py"},
            "physical": {"mass_g": 10.0, "color": [0.85, 0.72, 0.58]},
        },
    )
    (sdir / "model.py").write_text(
        "import build123d as b3d\ndef build():\n    return b3d.Sphere(radius=40.0)\n",
        encoding="utf-8",
    )
    reg = CatalogRegistry([cat], cache_dir=tmp_path / "cache")
    asm = MechAssembly("sphere_test", registry=reg)
    asm.add("demo:sphere", name="head")

    out = render_view(asm, tmp_path / "sphere.png", size=(240, 240), tessellate_tolerance=0.2)
    arr = np.asarray(Image.open(out))
    # Check interior center 80x80 patch of the sphere: must not have dark crease speckles (< 60)
    center_patch = arr[80:160, 80:160]
    dark_pixels = int(np.sum(center_patch.mean(axis=2) < 60))
    assert dark_pixels == 0
