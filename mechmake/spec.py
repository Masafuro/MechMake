"""Part specification models and JSON Schema validation for `part.yaml`."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import jsonschema
import yaml

Vec3 = tuple[float, float, float]
Anchor = Literal["none", "min_corner", "bottom_center", "center"]
SourceType = Literal["step", "parametric", "bom_only"]
JointType = Literal["rigid", "revolute", "linear", "cylindrical"]

DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema" / "part.schema.json"


def _as_vec3(raw: list[float] | tuple[float, float, float]) -> Vec3:
    return (float(raw[0]), float(raw[1]), float(raw[2]))


@lru_cache(maxsize=4)
def _get_validator(schema_path: Path = DEFAULT_SCHEMA_PATH) -> jsonschema.Draft202012Validator:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    return jsonschema.Draft202012Validator(schema)


def validate_part_dict(
    data: dict[str, Any],
    *,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> None:
    """Validate a raw `part.yaml` dictionary against `part.schema.json`."""
    _get_validator(schema_path).validate(data)


@dataclass(frozen=True)
class TransformSpec:
    """Non-destructive STEP transform: scale -> rotation_deg -> anchor -> offset_mm."""

    scale: float = 1.0
    rotation_deg: Vec3 = (0.0, 0.0, 0.0)
    anchor: Anchor = "none"
    offset_mm: Vec3 = (0.0, 0.0, 0.0)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TransformSpec:
        return cls(
            scale=float(data.get("scale", 1.0)),
            rotation_deg=_as_vec3(data.get("rotation_deg", (0.0, 0.0, 0.0))),
            anchor=data.get("anchor", "none"),
            offset_mm=_as_vec3(data.get("offset_mm", (0.0, 0.0, 0.0))),
        )


@dataclass(frozen=True)
class FetchSpec:
    """Download instructions or direct URL metadata for official STEP models."""

    mode: Literal["direct_url", "manual"]
    url: str | None = None
    sha256: str | None = None
    archive_member: str | None = None
    instructions: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FetchSpec:
        return cls(
            mode=data["mode"],
            url=data.get("url"),
            sha256=data.get("sha256"),
            archive_member=data.get("archive_member"),
            instructions=data.get("instructions"),
        )


@dataclass(frozen=True)
class FallbackSpec:
    """Lightweight envelope proxy used when an official STEP is not present locally."""

    shape: Literal["box", "cylinder"]
    size_mm: Vec3 | None = None
    diameter_mm: float | None = None
    height_mm: float | None = None
    anchor: Anchor = "center"
    offset_mm: Vec3 = (0.0, 0.0, 0.0)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FallbackSpec:
        return cls(
            shape=data["shape"],
            size_mm=_as_vec3(data["size_mm"]) if "size_mm" in data else None,
            diameter_mm=float(data["diameter_mm"]) if "diameter_mm" in data else None,
            height_mm=float(data["height_mm"]) if "height_mm" in data else None,
            anchor=data.get("anchor", "center"),
            offset_mm=_as_vec3(data.get("offset_mm", (0.0, 0.0, 0.0))),
        )


@dataclass(frozen=True)
class SourceSpec:
    """Geometry source specification for a part."""

    type: SourceType
    file: str | None = None
    entry: str = "build"
    default_params: dict[str, Any] = field(default_factory=dict)
    official_url: str | None = None
    step_license_note: str | None = None
    fetch: FetchSpec | None = None
    transform: TransformSpec | None = None
    fallback: FallbackSpec | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SourceSpec:
        return cls(
            type=data["type"],
            file=data.get("file"),
            entry=data.get("entry", "build"),
            default_params=dict(data.get("default_params", {})),
            official_url=data.get("official_url"),
            step_license_note=data.get("step_license_note"),
            fetch=FetchSpec.from_dict(data["fetch"]) if "fetch" in data else None,
            transform=(TransformSpec.from_dict(data["transform"]) if "transform" in data else None),
            fallback=FallbackSpec.from_dict(data["fallback"]) if "fallback" in data else None,
        )


@dataclass(frozen=True)
class PhysicalSpec:
    """Mass, density, and rendering color metadata."""

    mass_g: float | None = None
    density_g_cm3: float | None = None
    color: tuple[float, ...] | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PhysicalSpec:
        return cls(
            mass_g=float(data["mass_g"]) if "mass_g" in data else None,
            density_g_cm3=float(data["density_g_cm3"]) if "density_g_cm3" in data else None,
            color=tuple(float(c) for c in data["color"]) if "color" in data else None,
        )


@dataclass(frozen=True)
class JointSpec:
    """Named mechanical joint definition in the normalized part frame."""

    name: str
    type: JointType
    origin: Vec3
    axis: Vec3 | None = None
    x_dir: Vec3 | None = None
    z_dir: Vec3 | None = None
    linear_range: tuple[float, float] | None = None
    angular_range: tuple[float, float] | None = None
    note: str | None = None

    @classmethod
    def from_dict(cls, name: str, data: dict[str, Any]) -> JointSpec:
        return cls(
            name=name,
            type=data["type"],
            origin=_as_vec3(data["origin"]),
            axis=_as_vec3(data["axis"]) if "axis" in data else None,
            x_dir=_as_vec3(data["x_dir"]) if "x_dir" in data else None,
            z_dir=_as_vec3(data["z_dir"]) if "z_dir" in data else None,
            linear_range=(
                (float(data["linear_range"][0]), float(data["linear_range"][1]))
                if "linear_range" in data
                else None
            ),
            angular_range=(
                (float(data["angular_range"][0]), float(data["angular_range"][1]))
                if "angular_range" in data
                else None
            ),
            note=data.get("note"),
        )


@dataclass(frozen=True)
class FastenerRef:
    """Fastener or insert automatically expanded into the BOM per unit of a part."""

    part_id: str
    qty: int
    params: dict[str, Any] = field(default_factory=dict)
    note: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FastenerRef:
        return cls(
            part_id=data["part_id"],
            qty=int(data["qty"]),
            params=dict(data.get("params", {})),
            note=data.get("note"),
        )


@dataclass(frozen=True)
class ManufacturingSpec:
    """Fabrication metadata for custom 3D-printed or machined parts."""

    process: str | None = None
    material: str | None = None
    layer_height_mm: float | None = None
    infill_pct: float | None = None
    supports_required: bool | None = None
    print_orientation: Vec3 = (0.0, 0.0, 0.0)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ManufacturingSpec:
        return cls(
            process=data.get("process"),
            material=data.get("material"),
            layer_height_mm=(float(data["layer_height_mm"]) if "layer_height_mm" in data else None),
            infill_pct=float(data["infill_pct"]) if "infill_pct" in data else None,
            supports_required=data.get("supports_required"),
            print_orientation=_as_vec3(data.get("print_orientation", (0.0, 0.0, 0.0))),
        )


@dataclass(frozen=True)
class SupplierSpec:
    """Procurement supplier entry."""

    name: str
    sku: str | None = None
    url: str | None = None
    approx_price_jpy: float | None = None
    approx_price_usd: float | None = None
    region: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SupplierSpec:
        return cls(
            name=data["name"],
            sku=data.get("sku"),
            url=data.get("url"),
            approx_price_jpy=(
                float(data["approx_price_jpy"]) if "approx_price_jpy" in data else None
            ),
            approx_price_usd=(
                float(data["approx_price_usd"]) if "approx_price_usd" in data else None
            ),
            region=data.get("region"),
        )


@dataclass(frozen=True)
class PartSpec:
    """Validated, typed representation of a `part.yaml` recipe."""

    id: str
    name: str
    vendor: str
    category: str
    source: SourceSpec
    part_number: str | None = None
    description: str | None = None
    physical: PhysicalSpec = field(default_factory=PhysicalSpec)
    joints: dict[str, JointSpec] = field(default_factory=dict)
    required_fasteners: tuple[FastenerRef, ...] = ()
    manufacturing: ManufacturingSpec | None = None
    suppliers: tuple[SupplierSpec, ...] = ()
    spec_dir: Path | None = None

    @property
    def namespace(self) -> str:
        return self.id.split(":", 1)[0]

    @property
    def slug(self) -> str:
        return self.id.split(":", 1)[1]

    def resolve_params(self, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        """Merge `source.default_params` with caller overrides."""
        merged = dict(self.source.default_params)
        if overrides:
            merged.update(overrides)
        return merged

    def resolve_part_number(self, params: dict[str, Any] | None = None) -> str | None:
        """Expand format placeholders in `part_number` (e.g. `HFS5-2020-{length}`)."""
        if self.part_number is None:
            return None
        resolved_params = self.resolve_params(params)
        normalized = {
            k: int(v) if isinstance(v, float) and v.is_integer() else v
            for k, v in resolved_params.items()
        }
        try:
            return self.part_number.format(**normalized)
        except KeyError:
            return self.part_number

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        spec_dir: Path | None = None,
        validate: bool = True,
        schema_path: Path = DEFAULT_SCHEMA_PATH,
    ) -> PartSpec:
        if validate:
            validate_part_dict(data, schema_path=schema_path)

        joints = {
            name: JointSpec.from_dict(name, jdata) for name, jdata in data.get("joints", {}).items()
        }
        fasteners = tuple(FastenerRef.from_dict(f) for f in data.get("required_fasteners", []))
        procurement = data.get("procurement", {})
        suppliers = tuple(SupplierSpec.from_dict(s) for s in procurement.get("suppliers", []))

        return cls(
            id=data["id"],
            name=data["name"],
            vendor=data["vendor"],
            part_number=data.get("part_number"),
            category=data["category"],
            description=data.get("description"),
            source=SourceSpec.from_dict(data["source"]),
            physical=(
                PhysicalSpec.from_dict(data["physical"]) if "physical" in data else PhysicalSpec()
            ),
            joints=joints,
            required_fasteners=fasteners,
            manufacturing=(
                ManufacturingSpec.from_dict(data["manufacturing"])
                if "manufacturing" in data
                else None
            ),
            suppliers=suppliers,
            spec_dir=spec_dir,
        )


def load_spec(
    yaml_path: str | Path,
    *,
    validate: bool = True,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> PartSpec:
    """Load and validate a `part.yaml` file from disk."""
    path = Path(yaml_path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected YAML mapping in {path}, got {type(raw).__name__}")
    return PartSpec.from_dict(
        raw,
        spec_dir=path.parent,
        validate=validate,
        schema_path=schema_path,
    )
