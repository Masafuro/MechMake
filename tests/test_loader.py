"""Unit tests for mechmake.loader."""

from __future__ import annotations

import hashlib
import http.server
import threading
import zipfile
from pathlib import Path
from typing import Any

import pytest
from conftest import export_raw_box_step, write_yaml

import mechmake
from mechmake import (
    CatalogRegistry,
    StepChecksumMismatchError,
    StepFileMissingError,
    load_part,
)

b3d = pytest.importorskip("build123d")


def test_load_step_proxy_to_real_seamless_swap(tmp_path: Path) -> None:
    """Verify Proxy and normalized real STEP share identical BBox and Joint placement."""
    raw_step = export_raw_box_step(tmp_path / "raw.step", (40.0, 20.0, 10.0), (100.0, -50.0, 25.0))

    catalog_dir = tmp_path / "catalog"
    cache_dir = tmp_path / "cache"
    write_yaml(
        catalog_dir / "step" / "takachi" / "demo_box" / "part.yaml",
        {
            "id": "takachi:demo_box",
            "name": "Demo Enclosure",
            "vendor": "TAKACHI",
            "part_number": "DEMO-401020",
            "category": "enclosure",
            "source": {
                "type": "step",
                "file": "model.step",
                "official_url": "https://example.com/demo",
                "fetch": {"mode": "manual"},
                "transform": {
                    "scale": 1.0,
                    "rotation_deg": [90.0, 0.0, 0.0],
                    "anchor": "min_corner",
                },
                "fallback": {
                    "shape": "box",
                    "size_mm": [40.0, 10.0, 20.0],
                    "anchor": "min_corner",
                },
            },
            "physical": {"mass_g": 35.0, "color": [0.2, 0.2, 0.25]},
            "joints": {
                "bottom_origin": {
                    "type": "rigid",
                    "origin": [0.0, 0.0, 0.0],
                    "x_dir": [1.0, 0.0, 0.0],
                    "z_dir": [0.0, 0.0, 1.0],
                }
            },
        },
    )

    reg = CatalogRegistry([catalog_dir], cache_dir=cache_dir)

    proxy_loaded = load_part("takachi:demo_box", registry=reg)
    assert proxy_loaded.is_proxy is True
    assert len(proxy_loaded.warnings) == 1
    assert "https://example.com/demo" in proxy_loaded.warnings[0]

    canonical_step = reg.canonical_step_cache_path(reg.get("takachi:demo_box"))
    canonical_step.parent.mkdir(parents=True, exist_ok=True)
    canonical_step.write_bytes(raw_step.read_bytes())

    real_loaded = load_part("takachi:demo_box", registry=reg)
    assert real_loaded.is_proxy is False
    assert real_loaded.source_file == canonical_step
    assert real_loaded.mass_g == pytest.approx(35.0)

    pbb = proxy_loaded.part.bounding_box()
    rbb = real_loaded.part.bounding_box()
    assert (rbb.min.X, rbb.min.Y, rbb.min.Z) == pytest.approx(
        (pbb.min.X, pbb.min.Y, pbb.min.Z), abs=1e-4
    )
    assert (rbb.max.X, rbb.max.Y, rbb.max.Z) == pytest.approx(
        (pbb.max.X, pbb.max.Y, pbb.max.Z), abs=1e-4
    )


def test_load_parametric_and_bom_only_parts(tmp_path: Path) -> None:
    """Verify parametric generator execution, part_number expansion, joints, and bom_only."""
    catalog_dir = tmp_path / "catalog"
    frame_dir = catalog_dir / "parametric" / "misumi" / "demo_beam"

    write_yaml(
        frame_dir / "part.yaml",
        {
            "id": "misumi:demo_beam",
            "name": "Demo 2020 Beam",
            "vendor": "MISUMI",
            "part_number": "HFS5-2020-{length}",
            "category": "frame",
            "source": {
                "type": "parametric",
                "file": "model.py",
                "entry": "build",
                "default_params": {"length": 100.0},
            },
            "physical": {"density_g_cm3": 2.7, "color": [0.75, 0.77, 0.80]},
            "joints": {
                "end_min": {
                    "type": "rigid",
                    "origin": [0.0, 0.0, 0.0],
                    "z_dir": [0.0, 0.0, -1.0],
                }
            },
        },
    )
    (frame_dir / "model.py").write_text(
        """
import build123d as b3d

def build(length: float = 100.0) -> b3d.Part:
    beam = b3d.Pos(0.0, 0.0, length / 2.0) * b3d.Box(20.0, 20.0, length)
    b3d.LinearJoint(
        label="slot_px",
        to_part=beam,
        axis=b3d.Axis((10.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
        linear_range=(0.0, float(length)),
    )
    return beam
""".strip()
        + "\n",
        encoding="utf-8",
    )

    write_yaml(
        catalog_dir / "bom_only" / "generic" / "insert_m3_5" / "part.yaml",
        {
            "id": "generic:insert_m3_5",
            "name": "M3 Heat-Set Insert",
            "vendor": "GENERIC",
            "part_number": "INSERT-M3-5",
            "category": "fastener",
            "source": {"type": "bom_only"},
            "physical": {"mass_g": 0.4},
        },
    )

    reg = CatalogRegistry([catalog_dir], cache_dir=tmp_path / "cache")

    beam = load_part("misumi:demo_beam", registry=reg, length=250)
    assert beam.resolved_part_number == "HFS5-2020-250"
    assert beam.is_proxy is False
    assert "slot_px" in beam.joints
    assert "end_min" in beam.joints
    assert beam.mass_g == pytest.approx(270.0, rel=1e-3)

    insert = load_part("generic:insert_m3_5", registry=reg)
    assert insert.part is None
    assert insert.joints == {}
    assert insert.mass_g == pytest.approx(0.4)
    assert insert.resolved_part_number == "INSERT-M3-5"


def test_step_missing_and_checksum_errors(tmp_path: Path) -> None:
    """Verify allow_proxy=False and SHA-256 verification errors."""
    catalog_dir = tmp_path / "catalog"
    cache_dir = tmp_path / "cache"
    step_file = export_raw_box_step(tmp_path / "part.step", (10.0, 10.0, 10.0))
    valid_sha = hashlib.sha256(step_file.read_bytes()).hexdigest()

    write_yaml(
        catalog_dir / "step" / "demo" / "checked" / "part.yaml",
        {
            "id": "demo:checked",
            "name": "Checksummed Part",
            "vendor": "DEMO",
            "category": "other",
            "source": {
                "type": "step",
                "file": "model.step",
                "fetch": {"mode": "manual", "sha256": valid_sha},
                "fallback": {"shape": "box", "size_mm": [10.0, 10.0, 10.0]},
            },
        },
    )

    reg = CatalogRegistry([catalog_dir], cache_dir=cache_dir)

    with pytest.raises(StepFileMissingError):
        load_part("demo:checked", registry=reg, allow_proxy=False)

    dest = reg.canonical_step_cache_path(reg.get("demo:checked"))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(b"corrupted step data")

    with pytest.raises(StepChecksumMismatchError):
        load_part("demo:checked", registry=reg)

    dest.write_bytes(step_file.read_bytes())
    loaded = load_part("demo:checked", registry=reg)
    assert loaded.is_proxy is False


def test_direct_url_rejects_non_http_scheme(tmp_path: Path) -> None:
    """Ensure direct_url fetch rejects file:// and other non-HTTP(S) schemes."""
    catalog_dir = tmp_path / "catalog"
    write_yaml(
        catalog_dir / "step" / "demo" / "bad_url" / "part.yaml",
        {
            "id": "demo:bad_url",
            "name": "Bad Scheme",
            "vendor": "DEMO",
            "category": "other",
            "source": {
                "type": "step",
                "file": "model.step",
                "fetch": {"mode": "direct_url", "url": "file:///etc/passwd"},
            },
        },
    )
    reg = CatalogRegistry([catalog_dir], cache_dir=tmp_path / "cache")
    with pytest.raises(ValueError, match="non-HTTP"):
        load_part("demo:bad_url", registry=reg, fetch=True, allow_proxy=False)


def test_direct_url_zip_archive_member_extraction(tmp_path: Path) -> None:
    """Verify direct_url downloads a ZIP archive, extracts archive_member, and checks SHA-256."""
    raw_step = export_raw_box_step(tmp_path / "src.step", (25.0, 15.0, 10.0), (5.0, 5.0, 5.0))
    step_bytes = raw_step.read_bytes()
    expected_sha = hashlib.sha256(step_bytes).hexdigest()

    serve_dir = tmp_path / "www"
    serve_dir.mkdir()
    zip_path = serve_dir / "vendor_cad.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("README.txt", "vendor readme")
        zf.writestr("STEP/part_v1.step", step_bytes)

    class _QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(serve_dir), **kwargs)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _QuietHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        catalog_dir = tmp_path / "catalog"
        cache_dir = tmp_path / "cache"
        write_yaml(
            catalog_dir / "step" / "vendor" / "zipped_part" / "part.yaml",
            {
                "id": "vendor:zipped_part",
                "name": "Zipped STEP Part",
                "vendor": "VENDOR",
                "category": "enclosure",
                "source": {
                    "type": "step",
                    "file": "model.step",
                    "fetch": {
                        "mode": "direct_url",
                        "url": f"http://127.0.0.1:{port}/vendor_cad.zip",
                        "archive_member": "STEP/part_v1.step",
                        "sha256": expected_sha,
                    },
                    "transform": {"anchor": "min_corner"},
                    "fallback": {
                        "shape": "box",
                        "size_mm": [25.0, 15.0, 10.0],
                        "anchor": "min_corner",
                    },
                },
            },
        )
        reg = CatalogRegistry([catalog_dir], cache_dir=cache_dir)
        loaded = load_part("vendor:zipped_part", registry=reg, fetch=True, allow_proxy=False)
        assert loaded.is_proxy is False
        assert loaded.source_file == reg.canonical_step_cache_path(reg.get("vendor:zipped_part"))
        bb = loaded.part.bounding_box()
        assert (bb.size.X, bb.size.Y, bb.size.Z) == pytest.approx((25.0, 15.0, 10.0), abs=1e-3)
    finally:
        server.shutdown()
        server.server_close()


def test_public_exports_present() -> None:
    """Verify core public API is exported cleanly from top-level mechmake."""
    assert callable(mechmake.load_part)
    assert callable(mechmake.inspect_step)
    assert callable(mechmake.get_default_registry)
    assert callable(mechmake.reset_default_registry)
    assert mechmake.CatalogRegistry is CatalogRegistry
