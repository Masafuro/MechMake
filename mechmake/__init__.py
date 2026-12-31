"""MechMake: BOM-first, real-part-driven hardware build system."""

from mechmake._occt_patch import (
    apply_occt_single_thread_patch,
    get_occt_backend,
    get_patched_occt_classes,
    is_occt_patch_applied,
)

__version__ = "0.1.0"

# Apply OCCT single-threaded Boolean patch automatically on import when OCCT is present.
apply_occt_single_thread_patch()

__all__ = [
    "__version__",
    "apply_occt_single_thread_patch",
    "get_occt_backend",
    "get_patched_occt_classes",
    "is_occt_patch_applied",
]
