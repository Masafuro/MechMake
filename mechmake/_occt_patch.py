"""OCCT single-threaded Boolean patch for WSL2 / Docker stability.

In build123d (0.14.x with OCP and 0.15.x with nanocct), internal Boolean
operations call `SetRunParallel(True)`, which can deadlock OpenCASCADE inside
Linux containers (especially under WSL2 Docker).

This module forces `SetRunParallel(False)` globally and intercepts per-instance
`SetRunParallel(True)` calls across both `nanocct` and `OCP` backends. Patched
class attributes are restored via `atexit` so nanobind shuts down cleanly
without reference-leak warnings.

Set `MECHMAKE_DISABLE_OCCT_PATCH=1` to opt out (e.g. for benchmarking).
"""

from __future__ import annotations

import atexit
import importlib
import os
from typing import Any

_PATCH_APPLIED = False
_OCCT_BACKEND: str | None = None
_PATCHED_CLASSES: list[str] = []
_ORIGINAL_METHODS: list[tuple[type[Any], Any]] = []


def is_occt_patch_applied() -> bool:
    """Return True if the OCCT single-threaded Boolean patch is active."""
    return _PATCH_APPLIED


def get_occt_backend() -> str | None:
    """Return the detected OCCT Python backend name ('nanocct' or 'OCP'), or None."""
    return _OCCT_BACKEND


def get_patched_occt_classes() -> tuple[str, ...]:
    """Return the names of OCCT classes whose `SetRunParallel` was patched."""
    return tuple(_PATCHED_CLASSES)


def _restore_patches() -> None:
    """Restore original class attributes at interpreter exit (prevents nanobind ref-leak logs)."""
    for cls, orig in reversed(_ORIGINAL_METHODS):
        try:
            cls.SetRunParallel = orig
        except Exception:  # noqa: BLE001
            pass
    _ORIGINAL_METHODS.clear()


def _patch_class(cls: type[Any]) -> bool:
    """Wrap `cls.SetRunParallel` so it always passes `False`."""
    orig = getattr(cls, "SetRunParallel", None)
    if orig is None or getattr(orig, "_mechmake_patched", False):
        return False

    def _single_threaded_set_run_parallel(self: Any, theFlag: bool = False) -> Any:  # noqa: ARG001
        return orig(self, False)

    _single_threaded_set_run_parallel._mechmake_patched = True  # type: ignore[attr-defined]
    cls.SetRunParallel = _single_threaded_set_run_parallel
    _ORIGINAL_METHODS.append((cls, orig))
    return True


def _import_occt_modules() -> tuple[str, Any, Any, Any | None] | None:
    """Import BOPAlgo / BRepAlgoAPI from either `nanocct` (b3d >=0.15) or `OCP` (b3d 0.14)."""
    for backend in ("nanocct", "OCP"):
        try:
            bop_algo = importlib.import_module(f"{backend}.BOPAlgo")
            brep_algo = importlib.import_module(f"{backend}.BRepAlgoAPI")
        except ImportError:
            continue

        try:
            brep_offset = importlib.import_module(f"{backend}.BRepOffsetAPI")
        except ImportError:
            brep_offset = None

        return backend, bop_algo, brep_algo, brep_offset

    return None


def apply_occt_single_thread_patch() -> bool:
    """Apply the OCCT single-threaded Boolean patch idempotently.

    Returns True if an OCCT backend (`nanocct` or `OCP`) was available and the
    patch is active, False if skipped (disabled via env var or no OCCT backend
    is installed in the current environment).
    """
    global _PATCH_APPLIED, _OCCT_BACKEND

    if _PATCH_APPLIED:
        return True

    if os.environ.get("MECHMAKE_DISABLE_OCCT_PATCH", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }:
        return False

    loaded = _import_occt_modules()
    if loaded is None:
        return False

    backend, bop_algo, brep_algo, brep_offset = loaded
    _OCCT_BACKEND = backend

    options_cls = getattr(bop_algo, "BOPAlgo_Options", None)
    if options_cls is not None and hasattr(options_cls, "SetParallelMode_s"):
        options_cls.SetParallelMode_s(False)

    target_specs: list[tuple[Any, str]] = [
        (bop_algo, "BOPAlgo_Options"),
        (bop_algo, "BOPAlgo_Builder"),
        (bop_algo, "BOPAlgo_BOP"),
        (bop_algo, "BOPAlgo_PaveFiller"),
        (brep_algo, "BRepAlgoAPI_BuilderAlgo"),
        (brep_algo, "BRepAlgoAPI_BooleanOperation"),
        (brep_algo, "BRepAlgoAPI_Fuse"),
        (brep_algo, "BRepAlgoAPI_Cut"),
        (brep_algo, "BRepAlgoAPI_Common"),
        (brep_algo, "BRepAlgoAPI_Section"),
        (brep_algo, "BRepAlgoAPI_Splitter"),
    ]
    if brep_offset is not None:
        target_specs.append((brep_offset, "BRepOffsetAPI_MakeThickSolid"))

    for mod, cls_name in target_specs:
        cls = getattr(mod, cls_name, None)
        if cls is not None and _patch_class(cls):
            _PATCHED_CLASSES.append(f"{backend}.{cls_name}")

    atexit.register(_restore_patches)
    _PATCH_APPLIED = True
    return True
