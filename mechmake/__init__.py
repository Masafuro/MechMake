"""MechMake: BOM-first, real-part-driven hardware build system."""

from mechmake._occt_patch import (
    apply_occt_single_thread_patch,
    get_occt_backend,
    get_patched_occt_classes,
    is_occt_patch_applied,
)
from mechmake.assembly import (
    AssemblyInstance,
    BuildMode,
    ConnectivityReport,
    ExportSummary,
    InterferenceHit,
    InterferenceReport,
    MassPropertiesReport,
    MechAssembly,
    PartMassEntry,
)
from mechmake.bom import (
    BomGenerator,
    BomItem,
    BomReport,
)
from mechmake.inspector import (
    BBoxSummary,
    ProxyComparison,
    StepInspectionReport,
    SubShapeSummary,
    inspect_step,
)
from mechmake.loader import (
    LoadedPart,
    StepChecksumMismatchError,
    StepFileMissingError,
    get_default_registry,
    load_part,
    reset_default_registry,
)
from mechmake.registry import (
    CatalogRegistry,
    DuplicatePartIdError,
    PartNotFoundError,
)
from mechmake.renderer import format_mass, render_four_view, render_view, render_zoom_view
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
    "AssemblyInstance",
    "BBoxSummary",
    "BomGenerator",
    "BomItem",
    "BomReport",
    "BuildMode",
    "CatalogRegistry",
    "ConnectivityReport",
    "DuplicatePartIdError",
    "ExportSummary",
    "FallbackSpec",
    "FastenerRef",
    "FetchSpec",
    "InterferenceHit",
    "InterferenceReport",
    "JointSpec",
    "LoadedPart",
    "ManufacturingSpec",
    "MassPropertiesReport",
    "MechAssembly",
    "PartMassEntry",
    "PartNotFoundError",
    "PartSpec",
    "PhysicalSpec",
    "ProxyComparison",
    "SourceSpec",
    "StepChecksumMismatchError",
    "StepFileMissingError",
    "StepInspectionReport",
    "SubShapeSummary",
    "SupplierSpec",
    "TransformSpec",
    "__version__",
    "apply_occt_single_thread_patch",
    "format_mass",
    "get_default_registry",
    "get_occt_backend",
    "get_patched_occt_classes",
    "inspect_step",
    "is_occt_patch_applied",
    "load_part",
    "load_spec",
    "render_four_view",
    "render_view",
    "render_zoom_view",
    "reset_default_registry",
    "validate_part_dict",
]
