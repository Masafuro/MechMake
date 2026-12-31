"""Shared helpers for MechMake test suites."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def write_yaml(path: Path, data: dict[str, Any]) -> Path:
    """Write a dictionary to a YAML file, creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


def export_raw_box_step(
    path: Path,
    size: tuple[float, float, float],
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Path:
    """Create a synthetic raw vendor STEP file containing an offset box."""
    import build123d as b3d

    path.parent.mkdir(parents=True, exist_ok=True)
    raw = b3d.Pos(*pos) * b3d.Box(*size)
    b3d.export_step(raw, str(path))
    return path
