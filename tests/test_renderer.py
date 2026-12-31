"""Unit tests for mechmake.renderer."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from conftest import write_yaml
from PIL import Image

from mechmake import CatalogRegistry, MechAssembly, render_four_view, render_view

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
