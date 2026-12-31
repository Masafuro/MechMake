"""Catalog discovery and local STEP cache path resolution."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from mechmake.spec import DEFAULT_SCHEMA_PATH, PartSpec, load_spec

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CATALOG_DIRS = (REPO_ROOT / "catalog", REPO_ROOT / "local_catalog")
DEFAULT_CACHE_DIR = REPO_ROOT / "cache"


class PartNotFoundError(KeyError):
    """Raised when a requested `vendor:part_id` is not registered in the catalog."""


class DuplicatePartIdError(ValueError):
    """Raised when two recipes declare the same `part_id` without override enabled."""


class CatalogRegistry:
    """Indexes `part.yaml` recipes across one or more catalog directories."""

    def __init__(
        self,
        catalog_dirs: Iterable[str | Path] | None = None,
        *,
        cache_dir: str | Path = DEFAULT_CACHE_DIR,
        schema_path: Path = DEFAULT_SCHEMA_PATH,
        allow_override: bool = True,
    ) -> None:
        raw_dirs = DEFAULT_CATALOG_DIRS if catalog_dirs is None else tuple(catalog_dirs)
        self.catalog_dirs: tuple[Path, ...] = tuple(Path(d) for d in raw_dirs)
        self.cache_dir = Path(cache_dir)
        self.schema_path = schema_path
        self.allow_override = allow_override
        self._specs: dict[str, PartSpec] = {}
        self.reload()

    def reload(self) -> None:
        """Scan all configured catalog directories for `part.yaml` files."""
        self._specs.clear()
        for catalog_dir in self.catalog_dirs:
            if not catalog_dir.exists():
                continue
            for yaml_path in sorted(catalog_dir.rglob("part.yaml")):
                spec = load_spec(yaml_path, validate=True, schema_path=self.schema_path)
                if spec.id in self._specs and not self.allow_override:
                    raise DuplicatePartIdError(
                        f"Duplicate part id '{spec.id}' found at {yaml_path}"
                    )
                self._specs[spec.id] = spec

    def register(self, spec: PartSpec, *, override: bool | None = None) -> None:
        """Register an in-memory `PartSpec` (useful for tests or dynamic parts)."""
        can_override = self.allow_override if override is None else override
        if spec.id in self._specs and not can_override:
            raise DuplicatePartIdError(f"Duplicate part id '{spec.id}'")
        self._specs[spec.id] = spec

    def get(self, part_id: str) -> PartSpec:
        """Look up a `PartSpec` by its namespaced `vendor:part_id`."""
        try:
            return self._specs[part_id]
        except KeyError as exc:
            available = ", ".join(sorted(self._specs)) or "(empty catalog)"
            raise PartNotFoundError(
                f"Part '{part_id}' not found in catalog. Available: {available}"
            ) from exc

    def __contains__(self, part_id: str) -> bool:
        return part_id in self._specs

    def __len__(self) -> int:
        return len(self._specs)

    def list_parts(
        self,
        *,
        category: str | None = None,
        vendor: str | None = None,
    ) -> list[PartSpec]:
        """Return registered parts sorted by id, optionally filtered."""
        results = list(self._specs.values())
        if category is not None:
            results = [s for s in results if s.category == category]
        if vendor is not None:
            vendor_lower = vendor.lower()
            results = [s for s in results if s.vendor.lower() == vendor_lower]
        return sorted(results, key=lambda s: s.id)

    def canonical_step_cache_path(self, spec: PartSpec) -> Path:
        """Return the canonical local cache location for a STEP recipe's geometry file."""
        filename = spec.source.file or "model.step"
        return self.cache_dir / "step" / spec.namespace / spec.slug / filename

    def resolve_step_path(self, spec: PartSpec) -> Path | None:
        """Locate an existing local STEP file for `spec`, or return None if missing.

        Search order:
          1. Alongside `part.yaml` (e.g. inside `local_catalog/.../model.step`)
          2. Canonical local cache (`cache/step/<namespace>/<slug>/<file>`)
        """
        filename = spec.source.file or "model.step"
        if spec.spec_dir is not None:
            beside_yaml = spec.spec_dir / filename
            if beside_yaml.is_file():
                return beside_yaml

        cached = self.canonical_step_cache_path(spec)
        if cached.is_file():
            return cached

        return None
