"""Unified part loader (`load_part`) across parametric, STEP/Proxy, and BOM-only layers."""

from __future__ import annotations

import hashlib
import importlib.util
import shutil
import sys
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from mechmake.registry import CatalogRegistry
from mechmake.spec import JointSpec, PartSpec
from mechmake.transform import apply_transform, build_fallback_geometry

_DEFAULT_REGISTRY: CatalogRegistry | None = None
_PARAMETRIC_MODULE_CACHE: dict[Path, tuple[int, ModuleType]] = {}
_ORIENTED_LINEAR_JOINT_CLS: type[Any] | None = None
_DEFAULT_ANGULAR_RANGE: tuple[float, float] = (-360.0, 360.0)


def _get_oriented_linear_joint_cls() -> type[Any]:
    """Lazily construct a `LinearJoint` subclass that honors an outward face normal `x_dir`."""
    global _ORIENTED_LINEAR_JOINT_CLS
    if _ORIENTED_LINEAR_JOINT_CLS is not None:
        return _ORIENTED_LINEAR_JOINT_CLS

    import build123d as b3d

    class _OrientedLinearJoint(b3d.LinearJoint):
        def __init__(
            self,
            label: Any = None,
            to_part: Any = None,
            axis: Any = None,
            linear_range: tuple[float, float] = (0.0, float("inf")),
            x_dir: tuple[float, float, float] | None = None,
        ) -> None:
            self.face_x_dir = x_dir
            super().__init__(
                label=label,
                to_part=to_part,
                axis=axis if axis is not None else b3d.Axis.Z,
                linear_range=linear_range,
            )

        def relative_to(self, other: Any, **kwargs: Any) -> Any:
            if self.face_x_dir is None or not isinstance(other, b3d.RigidJoint):
                return super().relative_to(other, **kwargs)

            position = kwargs.get("position")
            position = sum(self.linear_range) / 2.0 if position is None else float(position)
            if not self.linear_range[0] <= position <= self.linear_range[1]:
                raise ValueError(f"position ({position}) must in range of {self.linear_range}")
            self.position = position
            self.angle = 0.0

            pos = self.relative_axis.position + self.relative_axis.direction * position
            frame = b3d.Plane(
                origin=pos,
                x_dir=self.face_x_dir,
                z_dir=self.relative_axis.direction,
            ).location
            return frame * other.relative_location.inverse()

    _ORIENTED_LINEAR_JOINT_CLS = _OrientedLinearJoint
    return _ORIENTED_LINEAR_JOINT_CLS


def make_linear_joint(
    label: str,
    to_part: Any,
    *,
    origin: tuple[float, float, float],
    direction: tuple[float, float, float] = (0.0, 0.0, 1.0),
    linear_range: tuple[float, float] = (0.0, float("inf")),
    x_dir: tuple[float, float, float] | None = None,
) -> Any:
    """Create a `LinearJoint` optionally oriented by an outward face normal `x_dir`."""
    import build123d as b3d

    cls = _get_oriented_linear_joint_cls()
    return cls(
        label=label,
        to_part=to_part,
        axis=b3d.Axis(origin, direction),
        linear_range=linear_range,
        x_dir=x_dir,
    )


def get_default_registry() -> CatalogRegistry:
    """Return a cached process-wide default CatalogRegistry."""
    global _DEFAULT_REGISTRY
    if _DEFAULT_REGISTRY is None:
        _DEFAULT_REGISTRY = CatalogRegistry()
    return _DEFAULT_REGISTRY


def reset_default_registry() -> None:
    """Clear the cached default CatalogRegistry (e.g. after adding new recipes)."""
    global _DEFAULT_REGISTRY
    _DEFAULT_REGISTRY = None


class StepFileMissingError(FileNotFoundError):
    """Raised when a STEP file is missing locally and `allow_proxy=False`."""


class StepChecksumMismatchError(ValueError):
    """Raised when a downloaded or cached STEP file fails SHA-256 verification."""


@dataclass
class LoadedPart:
    """Runtime representation of a loaded part with geometry, spec, and provenance."""

    spec: PartSpec
    params: dict[str, Any]
    resolved_part_number: str | None
    part: Any
    is_proxy: bool = False
    source_file: Path | None = None
    warnings: tuple[str, ...] = ()
    base_location: Any | None = None

    @property
    def id(self) -> str:
        return self.spec.id

    @property
    def name(self) -> str:
        return self.spec.name

    @property
    def joints(self) -> dict[str, Any]:
        if self.part is None:
            return {}
        return self.part.joints

    @property
    def mass_g(self) -> float | None:
        """Return fixed mass_g if specified, else compute from volume * density_g_cm3."""
        if self.spec.physical.mass_g is not None:
            return self.spec.physical.mass_g
        if self.spec.physical.density_g_cm3 is not None and self.part is not None:
            volume_mm3 = float(self.part.volume)
            return (volume_mm3 / 1000.0) * self.spec.physical.density_g_cm3
        return None


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_sha256(path: Path, expected: str | None) -> None:
    if expected is None:
        return
    actual = _sha256_file(path)
    if actual.lower() != expected.lower():
        raise StepChecksumMismatchError(
            f"SHA-256 mismatch for {path}: expected {expected.lower()}, got {actual.lower()}"
        )


def _extract_zip_member(zip_path: Path, member: str, out_path: Path) -> None:
    """Safely extract a single named member from a ZIP archive without path traversal."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        try:
            info = zf.getinfo(member)
        except KeyError as exc:
            available = ", ".join(zf.namelist()[:10])
            raise FileNotFoundError(
                f"Archive member '{member}' not found in {zip_path.name}. "
                f"Sample entries: {available}"
            ) from exc
        if info.is_dir():
            raise ValueError(f"Archive member '{member}' is a directory, expected a STEP file")
        with zf.open(info, "r") as src, out_path.open("wb") as dst:
            shutil.copyfileobj(src, dst, length=65536)


def _fetch_direct_step(spec: PartSpec, dest: Path, *, timeout_sec: float = 30.0) -> Path:
    fetch = spec.source.fetch
    if fetch is None or fetch.mode != "direct_url" or not fetch.url:
        raise ValueError(f"Part '{spec.id}' does not configure a direct_url fetch source")

    parsed = urllib.parse.urlparse(fetch.url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(
            f"Refusing non-HTTP(S) direct_url scheme '{parsed.scheme}' for '{spec.id}'"
        )

    dest.parent.mkdir(parents=True, exist_ok=True)
    download_path = dest.with_suffix(dest.suffix + ".download")
    tmp_path = dest.with_suffix(dest.suffix + ".tmp")
    req = urllib.request.Request(fetch.url, headers={"User-Agent": "MechMake/0.1"})
    try:
        with (
            urllib.request.urlopen(req, timeout=timeout_sec) as resp,
            download_path.open("wb") as out,
        ):
            shutil.copyfileobj(resp, out, length=65536)

        if fetch.archive_member:
            _extract_zip_member(download_path, fetch.archive_member, tmp_path)
            download_path.unlink()
        else:
            download_path.replace(tmp_path)

        _verify_sha256(tmp_path, fetch.sha256)
        tmp_path.replace(dest)
    except Exception:
        for p in (download_path, tmp_path):
            if p.exists():
                p.unlink()
        raise
    return dest


def _build_joint_location(j: JointSpec) -> Any:
    import build123d as b3d

    if j.x_dir is not None or j.z_dir is not None:
        z_dir = j.z_dir if j.z_dir is not None else (0.0, 0.0, 1.0)
        if j.x_dir is not None:
            plane = b3d.Plane(origin=j.origin, x_dir=j.x_dir, z_dir=z_dir)
        else:
            plane = b3d.Plane(origin=j.origin, z_dir=z_dir)
        return plane.location
    return b3d.Location(j.origin)


def attach_spec_joints(part: Any, joints: dict[str, JointSpec]) -> None:
    """Attach `part.yaml` joint definitions onto `part` (skipping names already defined)."""
    import build123d as b3d

    existing = getattr(part, "joints", {})
    for name, j in joints.items():
        if name in existing:
            continue
        if j.type == "rigid":
            b3d.RigidJoint(
                label=name,
                to_part=part,
                joint_location=_build_joint_location(j),
            )
        elif j.type == "revolute":
            axis_dir = j.axis if j.axis is not None else (0.0, 0.0, 1.0)
            angular_range = (
                j.angular_range if j.angular_range is not None else _DEFAULT_ANGULAR_RANGE
            )
            b3d.RevoluteJoint(
                label=name,
                to_part=part,
                axis=b3d.Axis(j.origin, axis_dir),
                angular_range=angular_range,
            )
        elif j.type == "linear":
            axis_dir = j.axis if j.axis is not None else (0.0, 0.0, 1.0)
            linear_range = j.linear_range if j.linear_range is not None else (0.0, float("inf"))
            if j.x_dir is not None:
                make_linear_joint(
                    label=name,
                    to_part=part,
                    origin=j.origin,
                    direction=axis_dir,
                    linear_range=linear_range,
                    x_dir=j.x_dir,
                )
            else:
                kwargs: dict[str, Any] = {}
                if j.linear_range is not None:
                    kwargs["linear_range"] = j.linear_range
                b3d.LinearJoint(
                    label=name,
                    to_part=part,
                    axis=b3d.Axis(j.origin, axis_dir),
                    **kwargs,
                )
        elif j.type == "cylindrical":
            axis_dir = j.axis if j.axis is not None else (0.0, 0.0, 1.0)
            kwargs = {
                "angular_range": (
                    j.angular_range if j.angular_range is not None else _DEFAULT_ANGULAR_RANGE
                )
            }
            if j.linear_range is not None:
                kwargs["linear_range"] = j.linear_range
            b3d.CylindricalJoint(
                label=name,
                to_part=part,
                axis=b3d.Axis(j.origin, axis_dir),
                **kwargs,
            )
        else:
            raise ValueError(f"Unsupported joint type: {j.type!r}")


def _apply_visual_metadata(part: Any, spec: PartSpec) -> None:
    import build123d as b3d

    part.label = spec.id
    if spec.physical.color is not None:
        c = spec.physical.color
        if len(c) == 4:
            part.color = b3d.Color(c[0], c[1], c[2], c[3])
        else:
            part.color = b3d.Color(c[0], c[1], c[2])


def _load_parametric_geometry(spec: PartSpec, params: dict[str, Any]) -> tuple[Any, Path]:
    if spec.spec_dir is None or not spec.source.file:
        raise ValueError(f"Parametric part '{spec.id}' must have both `spec_dir` and `source.file`")
    module_path = spec.spec_dir / spec.source.file
    if not module_path.is_file():
        raise FileNotFoundError(
            f"Parametric generator file not found for '{spec.id}': {module_path}"
        )

    resolved_path = module_path.resolve()
    mtime_ns = resolved_path.stat().st_mtime_ns
    cached = _PARAMETRIC_MODULE_CACHE.get(resolved_path)

    if cached is not None and cached[0] == mtime_ns:
        module = cached[1]
    else:
        path_hash = hashlib.sha1(str(resolved_path).encode("utf-8")).hexdigest()[:8]
        module_name = f"mechmake_catalog_{spec.namespace}_{spec.slug}_{path_hash}"
        import_spec = importlib.util.spec_from_file_location(module_name, resolved_path)
        if import_spec is None or import_spec.loader is None:
            raise ImportError(f"Unable to load Python module from {resolved_path}")

        module = importlib.util.module_from_spec(import_spec)
        sys.modules[module_name] = module
        import_spec.loader.exec_module(module)
        _PARAMETRIC_MODULE_CACHE[resolved_path] = (mtime_ns, module)

    entry_fn = getattr(module, spec.source.entry, None)
    if entry_fn is None or not callable(entry_fn):
        raise AttributeError(
            f"Entry function '{spec.source.entry}' not found in {resolved_path} for '{spec.id}'"
        )

    part = entry_fn(**params)
    return part, resolved_path


def _manual_download_hint(spec: PartSpec, target_path: Path) -> str:
    url = spec.source.official_url or (
        spec.source.fetch.url if spec.source.fetch and spec.source.fetch.url else "(official page)"
    )
    extra = (
        f" ({spec.source.fetch.instructions})"
        if spec.source.fetch and spec.source.fetch.instructions
        else ""
    )
    return (
        f"Official STEP for '{spec.id}' not found locally; using fallback Proxy. "
        f"Download from {url}{extra} and place it at: {target_path}"
    )


def load_part(
    part_id: str,
    *,
    registry: CatalogRegistry | None = None,
    fetch: bool = False,
    allow_proxy: bool = True,
    force_proxy: bool = False,
    **params: Any,
) -> LoadedPart:
    """Load any MechMake part (`parametric`, `step`, or `bom_only`) via a unified interface."""
    reg = registry if registry is not None else get_default_registry()
    spec = reg.get(part_id)
    resolved_params = spec.resolve_params(params)
    resolved_pn = spec.resolve_part_number(resolved_params)
    warnings_list: list[str] = []

    if spec.source.type == "bom_only":
        return LoadedPart(
            spec=spec,
            params=resolved_params,
            resolved_part_number=resolved_pn,
            part=None,
            is_proxy=False,
            source_file=None,
            warnings=(),
        )

    if spec.source.type == "parametric":
        part, module_path = _load_parametric_geometry(spec, resolved_params)
        attach_spec_joints(part, spec.joints)
        _apply_visual_metadata(part, spec)
        return LoadedPart(
            spec=spec,
            params=resolved_params,
            resolved_part_number=resolved_pn,
            part=part,
            is_proxy=False,
            source_file=module_path,
            warnings=(),
            base_location=part.location,
        )

    if spec.source.type == "step":
        import build123d as b3d

        if force_proxy and spec.source.fallback is not None:
            part = build_fallback_geometry(spec.source.fallback)
            attach_spec_joints(part, spec.joints)
            _apply_visual_metadata(part, spec)
            return LoadedPart(
                spec=spec,
                params=resolved_params,
                resolved_part_number=resolved_pn,
                part=part,
                is_proxy=True,
                source_file=None,
                warnings=(),
                base_location=part.location,
            )

        step_path = reg.resolve_step_path(spec)
        canonical_dest = reg.canonical_step_cache_path(spec)

        if (
            step_path is None
            and fetch
            and spec.source.fetch
            and spec.source.fetch.mode == "direct_url"
        ):
            step_path = _fetch_direct_step(spec, canonical_dest)

        if step_path is not None:
            if spec.source.fetch and spec.source.fetch.sha256:
                _verify_sha256(step_path, spec.source.fetch.sha256)
            raw_shape = b3d.import_step(str(step_path))
            part = apply_transform(raw_shape, spec.source.transform)
            attach_spec_joints(part, spec.joints)
            _apply_visual_metadata(part, spec)
            return LoadedPart(
                spec=spec,
                params=resolved_params,
                resolved_part_number=resolved_pn,
                part=part,
                is_proxy=False,
                source_file=step_path,
                warnings=(),
                base_location=part.location,
            )

        hint = _manual_download_hint(spec, canonical_dest)
        if not allow_proxy or spec.source.fallback is None:
            raise StepFileMissingError(hint)

        warnings_list.append(hint)
        part = build_fallback_geometry(spec.source.fallback)
        attach_spec_joints(part, spec.joints)
        _apply_visual_metadata(part, spec)
        return LoadedPart(
            spec=spec,
            params=resolved_params,
            resolved_part_number=resolved_pn,
            part=part,
            is_proxy=True,
            source_file=None,
            warnings=tuple(warnings_list),
            base_location=part.location,
        )

    raise ValueError(f"Unsupported source type: {spec.source.type!r}")
