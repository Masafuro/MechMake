"""STEP coordinate inspection and Proxy consistency verification helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from mechmake.spec import PartSpec, TransformSpec, Vec3
from mechmake.transform import apply_transform, build_fallback_geometry, compute_anchor_shift


@dataclass(frozen=True)
class BBoxSummary:
    """Axis-aligned bounding box summary in millimeters."""

    min_mm: Vec3
    max_mm: Vec3
    size_mm: Vec3
    center_mm: Vec3

    @classmethod
    def from_bbox(cls, bbox: Any) -> BBoxSummary:
        min_v = (float(bbox.min.X), float(bbox.min.Y), float(bbox.min.Z))
        max_v = (float(bbox.max.X), float(bbox.max.Y), float(bbox.max.Z))
        size_v = (max_v[0] - min_v[0], max_v[1] - min_v[1], max_v[2] - min_v[2])
        center_v = (
            (min_v[0] + max_v[0]) / 2.0,
            (min_v[1] + max_v[1]) / 2.0,
            (min_v[2] + max_v[2]) / 2.0,
        )
        return cls(min_mm=min_v, max_mm=max_v, size_mm=size_v, center_mm=center_v)

    def to_dict(self) -> dict[str, list[float]]:
        return {
            "min_mm": [round(v, 4) for v in self.min_mm],
            "max_mm": [round(v, 4) for v in self.max_mm],
            "size_mm": [round(v, 4) for v in self.size_mm],
            "center_mm": [round(v, 4) for v in self.center_mm],
        }


@dataclass(frozen=True)
class ProxyComparison:
    """Comparison between a normalized STEP bounding box and its fallback Proxy."""

    step_bbox: BBoxSummary
    proxy_bbox: BBoxSummary
    size_delta_mm: Vec3
    min_delta_mm: Vec3
    max_delta_mm: Vec3
    max_abs_error_mm: float
    tolerance_mm: float
    within_tolerance: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_bbox": self.step_bbox.to_dict(),
            "proxy_bbox": self.proxy_bbox.to_dict(),
            "size_delta_mm": [round(v, 4) for v in self.size_delta_mm],
            "min_delta_mm": [round(v, 4) for v in self.min_delta_mm],
            "max_delta_mm": [round(v, 4) for v in self.max_delta_mm],
            "max_abs_error_mm": round(self.max_abs_error_mm, 4),
            "tolerance_mm": self.tolerance_mm,
            "within_tolerance": self.within_tolerance,
        }


@dataclass(frozen=True)
class StepInspectionReport:
    """Structured inspection result for authoring or verifying a STEP `part.yaml` recipe."""

    step_path: Path
    raw_bbox: BBoxSummary
    normalized_bbox: BBoxSummary
    applied_transform: TransformSpec
    suggested_transforms: dict[str, dict[str, Any]]
    proxy_comparison: ProxyComparison | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_path": str(self.step_path),
            "raw_bbox": self.raw_bbox.to_dict(),
            "normalized_bbox": self.normalized_bbox.to_dict(),
            "applied_transform": {
                "scale": self.applied_transform.scale,
                "rotation_deg": list(self.applied_transform.rotation_deg),
                "anchor": self.applied_transform.anchor,
                "offset_mm": list(self.applied_transform.offset_mm),
            },
            "suggested_transforms": self.suggested_transforms,
            "proxy_comparison": (
                self.proxy_comparison.to_dict() if self.proxy_comparison is not None else None
            ),
        }

    def format_summary(self) -> str:
        """Render a concise human-readable inspection report."""
        lines = [
            f"STEP Inspection: {self.step_path}",
            f"  Raw size (mm)        : {tuple(round(v, 3) for v in self.raw_bbox.size_mm)}",
            f"  Raw min..max (mm)    : {tuple(round(v, 3) for v in self.raw_bbox.min_mm)}"
            f" .. {tuple(round(v, 3) for v in self.raw_bbox.max_mm)}",
            f"  Normalized size (mm) : {tuple(round(v, 3) for v in self.normalized_bbox.size_mm)}",
            f"  Normalized min..max  : {tuple(round(v, 3) for v in self.normalized_bbox.min_mm)}"
            f" .. {tuple(round(v, 3) for v in self.normalized_bbox.max_mm)}",
        ]
        if self.proxy_comparison is not None:
            status = "PASS" if self.proxy_comparison.within_tolerance else "MISMATCH"
            lines.append(
                f"  Proxy match ({status}): "
                f"max_abs_error={self.proxy_comparison.max_abs_error_mm:.3f} mm "
                f"(tolerance={self.proxy_comparison.tolerance_mm:.3f} mm)"
            )
        return "\n".join(lines)


def compare_bboxes(
    step_bbox: BBoxSummary,
    proxy_bbox: BBoxSummary,
    *,
    tolerance_mm: float = 1.0,
) -> ProxyComparison:
    """Compare normalized STEP and Proxy bounding boxes."""
    size_delta = tuple(step_bbox.size_mm[i] - proxy_bbox.size_mm[i] for i in range(3))
    min_delta = tuple(step_bbox.min_mm[i] - proxy_bbox.min_mm[i] for i in range(3))
    max_delta = tuple(step_bbox.max_mm[i] - proxy_bbox.max_mm[i] for i in range(3))
    max_err = max(abs(v) for v in (*min_delta, *max_delta))
    return ProxyComparison(
        step_bbox=step_bbox,
        proxy_bbox=proxy_bbox,
        size_delta_mm=(size_delta[0], size_delta[1], size_delta[2]),
        min_delta_mm=(min_delta[0], min_delta[1], min_delta[2]),
        max_delta_mm=(max_delta[0], max_delta[1], max_delta[2]),
        max_abs_error_mm=max_err,
        tolerance_mm=tolerance_mm,
        within_tolerance=max_err <= tolerance_mm,
    )


def inspect_step(
    step_path: str | Path,
    *,
    spec: PartSpec | None = None,
    transform: TransformSpec | None = None,
    tolerance_mm: float = 1.0,
) -> StepInspectionReport:
    """Inspect a raw STEP file's bounds, suggest `transform` configs, and verify Proxy fit."""
    import build123d as b3d

    path = Path(step_path)
    raw_shape = b3d.import_step(str(path))
    raw_bb = raw_shape.bounding_box()
    raw_summary = BBoxSummary.from_bbox(raw_bb)

    active_transform = (
        transform
        if transform is not None
        else (
            spec.source.transform
            if (spec is not None and spec.source.transform is not None)
            else TransformSpec()
        )
    )
    normalized_shape = apply_transform(raw_shape, active_transform)
    norm_summary = BBoxSummary.from_bbox(normalized_shape.bounding_box())

    suggested: dict[str, dict[str, Any]] = {}
    for anchor_name in ("min_corner", "bottom_center", "center"):
        shift = compute_anchor_shift(raw_bb, anchor_name)  # type: ignore[arg-type]
        suggested[anchor_name] = {
            "scale": 1.0,
            "rotation_deg": [0.0, 0.0, 0.0],
            "anchor": anchor_name,
            "offset_mm": [0.0, 0.0, 0.0],
            "equivalent_raw_shift_mm": [round(v, 4) for v in shift],
        }

    proxy_cmp: ProxyComparison | None = None
    if spec is not None and spec.source.fallback is not None:
        proxy_shape = build_fallback_geometry(spec.source.fallback)
        proxy_summary = BBoxSummary.from_bbox(proxy_shape.bounding_box())
        proxy_cmp = compare_bboxes(norm_summary, proxy_summary, tolerance_mm=tolerance_mm)

    return StepInspectionReport(
        step_path=path,
        raw_bbox=raw_summary,
        normalized_bbox=norm_summary,
        applied_transform=active_transform,
        suggested_transforms=suggested,
        proxy_comparison=proxy_cmp,
    )
