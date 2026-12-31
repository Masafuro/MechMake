"""Parametric flat structural or polycarbonate glazing panel (min_corner at [0, 0, 0])."""

from __future__ import annotations

import build123d as b3d


def build(width: float = 600.0, height: float = 600.0, thickness: float = 4.0) -> b3d.Part:
    """Build a flat panel spanning X=0..width, Y=0..height, Z=0..thickness."""
    w, h, t = float(width), float(height), float(thickness)
    return b3d.Box(w, h, t, align=(b3d.Align.MIN, b3d.Align.MIN, b3d.Align.MIN))
