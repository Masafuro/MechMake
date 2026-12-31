"""MechMake: BOM-first, real-part-driven hardware build system."""

from mechmake._occt_patch import (
    apply_occt_single_thread_patch,
    get_occt_backend,
    get_patched_occt_classes,
    is_occt_patch_applied,
)
from mechmake.inspect import (
    BBoxSummary,
    ProxyComparison,
    StepInspectionReport,
    inspect_step,
)
from mechmake.loader import (
    LoadedPart,
    StepChecksumMismatchError,
    StepFileMissingError,
    load_part,
)
from mechmake.registry import (
    CatalogRegistry,
    DuplicatePartIdError,
    PartNotFoundError,
)
from mechmake.spec import (
    FallbackSpec,
    FastenerRef,
    FetchSpec,
    JointSpec,
    ManufacturingSpec,
    PartSpec,
    PhysicalSpec,
    SourceSpec,
    SupplierSpec,
    TransformSpec,
    load_spec,
    validate_part_dict,
)

__version__ = "0.1.0"

# Apply OCCT single-threaded Boolean patch automatically on import when OCCT is present.
apply_occt_single_thread_patch()

__all__ = [
    "BBoxSummary",
    "CatalogRegistry",
    "DuplicatePartIdError",
    "FallbackSpec",
    "FastenerRef",
    "FetchSpec",
    "JointSpec",
    "LoadedPart",
    "ManufacturingSpec",
    "PartNotFoundError",
    "PartSpec",
    "PhysicalSpec",
    "ProxyComparison",
    "SourceSpec",
    "StepChecksumMismatchError",
    "StepFileMissingError",
    "StepInspectionReport",
    "SupplierSpec",
    "TransformSpec",
    "__version__",
    "apply_occt_single_thread_patch",
    "get_occt_backend",
    "get_patched_occt_classes",
    "inspect_step",
    "is_occt_patch_applied",
    "load_part",
    "load_spec",
    "validate_part_dict",
]
