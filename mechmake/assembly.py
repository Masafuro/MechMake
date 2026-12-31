"""Assembly management, O(N) broad-phase interference checking, mass/CoM, and CAD exports."""

from __future__ import annotations

import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from mechmake.loader import LoadedPart, get_default_registry, load_part
from mechmake.registry import CatalogRegistry
from mechmake.spec import PartSpec, Vec3
from mechmake.transform import compute_anchor_shift

BuildMode = Literal["full", "proxy"]

_3DP_PROCESSES = frozenset({"fdm_3dp", "sla_3dp", "sls_3dp"})


@dataclass
class AssemblyInstance:
    """A placed part instance inside a `MechAssembly`."""

    instance_name: str
    loaded: LoadedPart
    note: str | None = None

    @property
    def part(self) -> Any:
        return self.loaded.part

    @property
    def spec(self) -> PartSpec:
        return self.loaded.spec

    @property
    def joints(self) -> dict[str, Any]:
        return self.loaded.joints

    @property
    def mass_g(self) -> float | None:
        return self.loaded.mass_g

    @property
    def is_proxy(self) -> bool:
        return self.loaded.is_proxy


@dataclass(frozen=True)
class InterferenceHit:
    """A detected geometric interference between two assembly instances."""

    part_a: str
    part_b: str
    volume_mm3: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "part_a": self.part_a,
            "part_b": self.part_b,
            "volume_mm3": round(self.volume_mm3, 4),
        }


@dataclass(frozen=True)
class InterferenceReport:
    """Structured result of pairwise assembly interference checking."""

    passed: bool
    total_pairs: int
    bbox_candidates: int
    tolerance_mm3: float
    hits: tuple[InterferenceHit, ...]
    elapsed_sec: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "total_pairs": self.total_pairs,
            "bbox_candidates": self.bbox_candidates,
            "tolerance_mm3": self.tolerance_mm3,
            "elapsed_sec": round(self.elapsed_sec, 4),
            "hits": [h.to_dict() for h in self.hits],
        }


@dataclass(frozen=True)
class PartMassEntry:
    """Mass and world-space center of mass for one placed instance."""

    instance_name: str
    part_id: str
    mass_g: float | None
    center_mm: Vec3 | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "instance_name": self.instance_name,
            "part_id": self.part_id,
            "mass_g": round(self.mass_g, 3) if self.mass_g is not None else None,
            "center_mm": [round(v, 3) for v in self.center_mm] if self.center_mm else None,
        }


@dataclass(frozen=True)
class MassPropertiesReport:
    """Total assembly mass and center of mass (CoM)."""

    total_mass_g: float
    center_of_mass_mm: Vec3 | None
    entries: tuple[PartMassEntry, ...]
    missing_mass_parts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_mass_g": round(self.total_mass_g, 3),
            "center_of_mass_mm": (
                [round(v, 3) for v in self.center_of_mass_mm]
                if self.center_of_mass_mm is not None
                else None
            ),
            "missing_mass_parts": list(self.missing_mass_parts),
            "entries": [e.to_dict() for e in self.entries],
        }


@dataclass(frozen=True)
class ExportSummary:
    """Paths to all CAD artifacts produced by `MechAssembly.export_all()`."""

    out_dir: Path
    step_path: Path | None
    glb_path: Path | None
    stl_paths: dict[str, Path]

    def to_dict(self) -> dict[str, Any]:
        return {
            "out_dir": str(self.out_dir),
            "step_path": str(self.step_path) if self.step_path else None,
            "glb_path": str(self.glb_path) if self.glb_path else None,
            "stl_paths": {k: str(v) for k, v in self.stl_paths.items()},
        }


def _bboxes_overlap(a: Any, b: Any, margin_mm: float = 1e-4) -> bool:
    return (
        float(a.max.X) > float(b.min.X) + margin_mm
        and float(a.min.X) < float(b.max.X) - margin_mm
        and float(a.max.Y) > float(b.min.Y) + margin_mm
        and float(a.min.Y) < float(b.max.Y) - margin_mm
        and float(a.max.Z) > float(b.min.Z) + margin_mm
        and float(a.min.Z) < float(b.max.Z) - margin_mm
    )


def _part_center_mm(shape: Any) -> Vec3:
    try:
        c = shape.center()
        return (float(c.X), float(c.Y), float(c.Z))
    except Exception:  # noqa: BLE001
        bb = shape.bounding_box(optimal=False)
        c = bb.center()
        return (float(c.X), float(c.Y), float(c.Z))


class MechAssembly:
    """BOM-first mechanical assembly with Joint attachment, verification, and CAD export."""

    def __init__(
        self,
        name: str = "assembly",
        *,
        registry: CatalogRegistry | None = None,
        mode: BuildMode = "full",
        fetch: bool = False,
        allow_proxy: bool = True,
    ) -> None:
        self.name = name
        self.registry = registry if registry is not None else get_default_registry()
        self.mode: BuildMode = mode
        self.fetch = fetch
        self.allow_proxy = allow_proxy
        self._instances: dict[str, AssemblyInstance] = {}
        self._slug_counters: dict[str, int] = {}

    @property
    def instances(self) -> tuple[AssemblyInstance, ...]:
        return tuple(self._instances.values())

    @property
    def warnings(self) -> tuple[str, ...]:
        out: list[str] = []
        for inst in self._instances.values():
            out.extend(inst.loaded.warnings)
        return tuple(out)

    def __len__(self) -> int:
        return len(self._instances)

    def __contains__(self, instance_name: str) -> bool:
        return instance_name in self._instances

    def get(self, instance_name: str) -> AssemblyInstance:
        try:
            return self._instances[instance_name]
        except KeyError as exc:
            available = ", ".join(self._instances) or "(empty assembly)"
            raise KeyError(
                f"Instance '{instance_name}' not found in assembly '{self.name}'. "
                f"Available: {available}"
            ) from exc

    def _next_instance_name(self, spec: PartSpec) -> str:
        base = spec.slug
        idx = self._slug_counters.get(base, 0) + 1
        while f"{base}_{idx}" in self._instances:
            idx += 1
        self._slug_counters[base] = idx
        return f"{base}_{idx}"

    def _resolve_loaded(
        self,
        part_or_id: str | LoadedPart,
        params: dict[str, Any] | None = None,
    ) -> LoadedPart:
        if isinstance(part_or_id, LoadedPart):
            return part_or_id
        return load_part(
            part_or_id,
            registry=self.registry,
            fetch=self.fetch,
            allow_proxy=self.allow_proxy,
            force_proxy=(self.mode == "proxy"),
            **(params or {}),
        )

    def _register(
        self,
        loaded: LoadedPart,
        *,
        name: str | None = None,
        note: str | None = None,
    ) -> AssemblyInstance:
        inst_name = name if name is not None else self._next_instance_name(loaded.spec)
        if inst_name in self._instances:
            raise ValueError(f"Duplicate instance name '{inst_name}' in assembly '{self.name}'")
        if loaded.part is not None:
            loaded.part.label = inst_name
        inst = AssemblyInstance(instance_name=inst_name, loaded=loaded, note=note)
        self._instances[inst_name] = inst
        return inst

    def add(
        self,
        part_or_id: str | LoadedPart,
        *,
        name: str | None = None,
        location: Any | None = None,
        note: str | None = None,
        **params: Any,
    ) -> AssemblyInstance:
        """Load (or accept) a part and place it in the assembly."""
        loaded = self._resolve_loaded(part_or_id, params)
        if location is not None and loaded.part is not None:
            loaded.part.location = location
        return self._register(loaded, name=name, note=note)

    def attach(
        self,
        parent_name: str,
        parent_joint: str,
        child_part_or_id: str | LoadedPart,
        child_joint: str,
        *,
        name: str | None = None,
        note: str | None = None,
        params: dict[str, Any] | None = None,
        **joint_kwargs: Any,
    ) -> AssemblyInstance:
        """Attach a child part onto an existing parent instance via `Joint.attach()`."""
        parent = self.get(parent_name)
        if parent.part is None:
            raise ValueError(f"Parent instance '{parent_name}' has no geometry (bom_only)")
        if parent_joint not in parent.joints:
            raise KeyError(
                f"Joint '{parent_joint}' not found on parent '{parent_name}'. "
                f"Available: {sorted(parent.joints)}"
            )

        child_loaded = self._resolve_loaded(child_part_or_id, params)
        if child_loaded.part is None:
            raise ValueError(f"Child part '{child_loaded.id}' has no geometry (bom_only)")
        if child_joint not in child_loaded.joints:
            raise KeyError(
                f"Joint '{child_joint}' not found on child '{child_loaded.id}'. "
                f"Available: {sorted(child_loaded.joints)}"
            )

        parent.joints[parent_joint].attach(child_loaded.joints[child_joint], **joint_kwargs)
        return self._register(child_loaded, name=name, note=note)

    def check_interferences(
        self,
        *,
        tolerance_mm3: float = 1e-3,
        bbox_margin_mm: float = 1e-4,
        ignore_pairs: Iterable[tuple[str, str]] = (),
    ) -> InterferenceReport:
        """Run O(N) fast BBox broad-phase followed by exact B-rep intersection volume."""
        t0 = time.perf_counter()
        ignored = {frozenset((a, b)) for a, b in ignore_pairs}
        geom_items = [inst for inst in self._instances.values() if inst.part is not None]

        # Precompute conservative fast bounding boxes once: O(N), never O(N^2) optimal=True.
        bboxes = [inst.part.bounding_box(optimal=False) for inst in geom_items]

        total_pairs = 0
        bbox_candidates = 0
        hits: list[InterferenceHit] = []

        n = len(geom_items)
        for i in range(n):
            for j in range(i + 1, n):
                total_pairs += 1
                inst_a, inst_b = geom_items[i], geom_items[j]
                if frozenset((inst_a.instance_name, inst_b.instance_name)) in ignored:
                    continue
                if not _bboxes_overlap(bboxes[i], bboxes[j], margin_mm=bbox_margin_mm):
                    continue
                bbox_candidates += 1
                inter = inst_a.part & inst_b.part
                vol = float(getattr(inter, "volume", 0.0))
                if vol > tolerance_mm3:
                    hits.append(
                        InterferenceHit(
                            part_a=inst_a.instance_name,
                            part_b=inst_b.instance_name,
                            volume_mm3=vol,
                        )
                    )

        elapsed = time.perf_counter() - t0
        return InterferenceReport(
            passed=len(hits) == 0,
            total_pairs=total_pairs,
            bbox_candidates=bbox_candidates,
            tolerance_mm3=tolerance_mm3,
            hits=tuple(hits),
            elapsed_sec=elapsed,
        )

    def compute_mass_properties(self) -> MassPropertiesReport:
        """Compute total mass (g) and weighted center of mass (mm)."""
        entries: list[PartMassEntry] = []
        missing: list[str] = []
        total_mass = 0.0
        weighted_mass = 0.0
        wx = wy = wz = 0.0

        for inst in self._instances.values():
            mass = inst.mass_g
            center = _part_center_mm(inst.part) if inst.part is not None else None
            entries.append(
                PartMassEntry(
                    instance_name=inst.instance_name,
                    part_id=inst.spec.id,
                    mass_g=mass,
                    center_mm=center,
                )
            )
            if mass is None:
                missing.append(inst.instance_name)
                continue
            total_mass += mass
            if center is not None and mass > 0.0:
                weighted_mass += mass
                wx += mass * center[0]
                wy += mass * center[1]
                wz += mass * center[2]

        com: Vec3 | None = (
            (wx / weighted_mass, wy / weighted_mass, wz / weighted_mass)
            if weighted_mass > 0.0
            else None
        )
        return MassPropertiesReport(
            total_mass_g=total_mass,
            center_of_mass_mm=com,
            entries=tuple(entries),
            missing_mass_parts=tuple(missing),
        )

    def to_compound(self) -> Any:
        """Return a `build123d.Compound` containing all geometric instances."""
        import build123d as b3d

        children = [inst.part for inst in self._instances.values() if inst.part is not None]
        return b3d.Compound(label=self.name, children=children)

    def export_3dp_stl(
        self,
        instance_name: str,
        out_path: str | Path,
        *,
        tolerance: float = 0.05,
        angular_tolerance: float = 0.1,
    ) -> Path:
        """Export a single 3DP part STL oriented by `print_orientation` and grounded at Z=0."""
        import build123d as b3d

        inst = self.get(instance_name)
        if inst.part is None:
            raise ValueError(f"Instance '{instance_name}' has no geometry to export as STL")

        # Return a local-frame copy without mutating the assembled instance's world location.
        local_shape = inst.part.moved(inst.part.location.inverse())

        rx, ry, rz = (
            inst.spec.manufacturing.print_orientation
            if inst.spec.manufacturing is not None
            else (0.0, 0.0, 0.0)
        )
        if rx != 0.0 or ry != 0.0 or rz != 0.0:
            local_shape = b3d.Rot(rx, ry, rz) * local_shape

        dx, dy, dz = compute_anchor_shift(local_shape.bounding_box(), "bottom_center")
        if dx != 0.0 or dy != 0.0 or dz != 0.0:
            local_shape = b3d.Pos(dx, dy, dz) * local_shape

        dest = Path(out_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        b3d.export_stl(
            local_shape,
            str(dest),
            tolerance=tolerance,
            angular_tolerance=angular_tolerance,
        )
        return dest

    def export_all(
        self,
        out_dir: str | Path,
        *,
        export_step: bool = True,
        export_glb: bool = True,
        export_3dp_stl: bool = True,
        glb_linear_deflection: float = 0.1,
        glb_angular_deflection: float = 0.2,
        stl_tolerance: float = 0.05,
    ) -> ExportSummary:
        """Export assembly STEP, deflection-tuned GLB, and print-ready 3DP STLs."""
        import build123d as b3d

        root = Path(out_dir)
        root.mkdir(parents=True, exist_ok=True)
        compound = self.to_compound()

        step_path: Path | None = None
        if export_step and compound.children:
            step_path = root / f"{self.name}.step"
            b3d.export_step(compound, str(step_path))

        glb_path: Path | None = None
        if export_glb and compound.children:
            glb_path = root / f"{self.name}.glb"
            b3d.export_gltf(
                compound,
                str(glb_path),
                binary=True,
                linear_deflection=glb_linear_deflection,
                angular_deflection=glb_angular_deflection,
            )

        stl_paths: dict[str, Path] = {}
        if export_3dp_stl:
            stl_dir = root / "stl"
            for inst in self._instances.values():
                mfg = inst.spec.manufacturing
                if mfg is None or mfg.process not in _3DP_PROCESSES or inst.part is None:
                    continue
                stl_file = stl_dir / f"{inst.instance_name}.stl"
                stl_paths[inst.instance_name] = self.export_3dp_stl(
                    inst.instance_name,
                    stl_file,
                    tolerance=stl_tolerance,
                )

        return ExportSummary(
            out_dir=root,
            step_path=step_path,
            glb_path=glb_path,
            stl_paths=stl_paths,
        )
