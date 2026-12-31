"""Unit tests for mechmake.inspector."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import export_raw_box_step

from mechmake.inspector import inspect_step
from mechmake.spec import PartSpec, TransformSpec

pytest.importorskip("build123d")


def test_inspect_step_reports_proxy_match_and_mismatch(tmp_path: Path) -> None:
    """Verify inspect_step detects both matching and mismatched fallback Proxies."""
    raw_step = export_raw_box_step(
        tmp_path / "enclosure.step",
        (50.0, 30.0, 20.0),
        (15.0, -7.0, 3.0),
    )

    matching_spec = PartSpec.from_dict(
        {
            "id": "takachi:match_case",
            "name": "Match Case",
            "vendor": "TAKACHI",
            "category": "enclosure",
            "source": {
                "type": "step",
                "file": "enclosure.step",
                "transform": {"anchor": "bottom_center"},
                "fallback": {
                    "shape": "box",
                    "size_mm": [50.0, 30.0, 20.0],
                    "anchor": "bottom_center",
                },
            },
        }
    )
    report_ok = inspect_step(raw_step, spec=matching_spec, tolerance_mm=0.1)
    assert report_ok.proxy_comparison is not None
    assert report_ok.proxy_comparison.within_tolerance is True
    assert report_ok.proxy_comparison.max_abs_error_mm < 1e-4
    assert "min_corner" in report_ok.suggested_transforms
    assert "PASS" in report_ok.format_summary()

    mismatch_spec = PartSpec.from_dict(
        {
            "id": "takachi:mismatch_case",
            "name": "Mismatch Case",
            "vendor": "TAKACHI",
            "category": "enclosure",
            "source": {
                "type": "step",
                "file": "enclosure.step",
                "transform": {"anchor": "bottom_center"},
                "fallback": {
                    "shape": "box",
                    "size_mm": [60.0, 30.0, 20.0],
                    "anchor": "bottom_center",
                },
            },
        }
    )
    report_bad = inspect_step(raw_step, spec=mismatch_spec, tolerance_mm=0.5)
    assert report_bad.proxy_comparison is not None
    assert report_bad.proxy_comparison.within_tolerance is False
    assert report_bad.proxy_comparison.size_delta_mm[0] == pytest.approx(-10.0, abs=1e-4)
    assert "MISMATCH" in report_bad.format_summary()

    report_scaled = inspect_step(
        raw_step,
        transform=TransformSpec(scale=2.0, anchor="min_corner"),
    )
    assert report_scaled.normalized_bbox.size_mm == pytest.approx((100.0, 60.0, 40.0), abs=1e-3)


def test_inspect_step_includes_subshapes_and_rotation(tmp_path: Path) -> None:
    """Verify inspect_step reports subshapes and preserves requested rotation_deg."""
    raw_step = export_raw_box_step(tmp_path / "rot.step", (40.0, 20.0, 10.0), (5.0, 5.0, 5.0))
    rep = inspect_step(
        raw_step,
        transform=TransformSpec(rotation_deg=(90.0, 0.0, 0.0), anchor="min_corner"),
    )
    assert rep.solid_count == 1
    assert len(rep.subshapes) == 1
    assert rep.suggested_transforms["min_corner"]["rotation_deg"] == [90.0, 0.0, 0.0]
    assert "Topology" in rep.format_summary()
