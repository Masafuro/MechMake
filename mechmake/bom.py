"""BOM (Bill of Materials) expansion with recursive fastener/insert resolution."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mechmake.assembly import MechAssembly
from mechmake.loader import load_part
from mechmake.registry import CatalogRegistry, PartNotFoundError
from mechmake.spec import PartSpec


@dataclass(frozen=True)
class BomItem:
    """Aggregated line item in a generated Bill of Materials."""

    part_id: str
    name: str
    vendor: str
    part_number: str | None
    category: str
    qty: int
    direct_qty: int
    fastener_qty: int
    unit_mass_g: float | None = None
    total_mass_g: float | None = None
    unit_price_jpy: float | None = None
    total_price_jpy: float | None = None
    supplier: str | None = None
    supplier_sku: str | None = None
    used_by: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "part_id": self.part_id,
            "name": self.name,
            "vendor": self.vendor,
            "part_number": self.part_number,
            "category": self.category,
            "qty": self.qty,
            "direct_qty": self.direct_qty,
            "fastener_qty": self.fastener_qty,
            "unit_mass_g": round(self.unit_mass_g, 3) if self.unit_mass_g is not None else None,
            "total_mass_g": round(self.total_mass_g, 3) if self.total_mass_g is not None else None,
            "unit_price_jpy": self.unit_price_jpy,
            "total_price_jpy": self.total_price_jpy,
            "supplier": self.supplier,
            "supplier_sku": self.supplier_sku,
            "used_by": list(self.used_by),
            "notes": list(self.notes),
        }


@dataclass(frozen=True)
class BomReport:
    """Complete aggregated Bill of Materials for a `MechAssembly`."""

    assembly_name: str
    items: tuple[BomItem, ...]
    warnings: tuple[str, ...] = ()

    @property
    def total_unique_skus(self) -> int:
        return len(self.items)

    @property
    def total_piece_count(self) -> int:
        return sum(item.qty for item in self.items)

    @property
    def total_mass_g(self) -> float:
        return sum(item.total_mass_g for item in self.items if item.total_mass_g is not None)

    @property
    def approx_total_jpy(self) -> float:
        return sum(item.total_price_jpy for item in self.items if item.total_price_jpy is not None)

    def by_vendor(self) -> dict[str, tuple[BomItem, ...]]:
        grouped: dict[str, list[BomItem]] = {}
        for item in self.items:
            grouped.setdefault(item.vendor, []).append(item)
        return {k: tuple(v) for k, v in sorted(grouped.items())}

    def by_category(self) -> dict[str, tuple[BomItem, ...]]:
        grouped: dict[str, list[BomItem]] = {}
        for item in self.items:
            grouped.setdefault(item.category, []).append(item)
        return {k: tuple(v) for k, v in sorted(grouped.items())}

    def to_dict(self) -> dict[str, Any]:
        return {
            "assembly_name": self.assembly_name,
            "summary": {
                "total_unique_skus": self.total_unique_skus,
                "total_piece_count": self.total_piece_count,
                "total_mass_g": round(self.total_mass_g, 3),
                "approx_total_jpy": round(self.approx_total_jpy, 2),
            },
            "warnings": list(self.warnings),
            "items": [item.to_dict() for item in self.items],
        }

    def to_json(self, *, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent) + "\n"

    def to_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(
            [
                "vendor",
                "part_number",
                "part_id",
                "name",
                "category",
                "qty",
                "direct_qty",
                "fastener_qty",
                "unit_mass_g",
                "total_mass_g",
                "unit_price_jpy",
                "total_price_jpy",
                "supplier",
                "supplier_sku",
                "used_by",
                "notes",
            ]
        )
        for item in self.items:
            writer.writerow(
                [
                    item.vendor,
                    item.part_number or "",
                    item.part_id,
                    item.name,
                    item.category,
                    item.qty,
                    item.direct_qty,
                    item.fastener_qty,
                    f"{item.unit_mass_g:.3f}" if item.unit_mass_g is not None else "",
                    f"{item.total_mass_g:.3f}" if item.total_mass_g is not None else "",
                    f"{item.unit_price_jpy:.0f}" if item.unit_price_jpy is not None else "",
                    f"{item.total_price_jpy:.0f}" if item.total_price_jpy is not None else "",
                    item.supplier or "",
                    item.supplier_sku or "",
                    "; ".join(item.used_by),
                    "; ".join(item.notes),
                ]
            )
        return buf.getvalue()

    def to_markdown(self) -> str:
        lines = [
            f"# BOM — {self.assembly_name}",
            "",
            f"- **品目数 (Unique SKUs)**: {self.total_unique_skus}",
            f"- **総部品点数 (Total Pieces)**: {self.total_piece_count}",
            f"- **概算総質量**: {_format_bom_mass(self.total_mass_g)}",
            f"- **概算合計金額**: ¥{self.approx_total_jpy:,.0f}",
            "",
        ]
        for vendor, v_items in self.by_vendor().items():
            v_jpy = sum(i.total_price_jpy for i in v_items if i.total_price_jpy is not None)
            lines.append(f"## {vendor}（概算 ¥{v_jpy:,.0f}）")
            lines.append("")
            lines.append("| 型番 | 名称 | カテゴリ | 数量 | 質量(g) | 概算単価(JPY) | 備考 |")
            lines.append("|---|---|---|---:|---:|---:|---|")
            for item in v_items:
                pn = item.part_number or item.part_id
                mass_s = f"{item.total_mass_g:.1f}" if item.total_mass_g is not None else "-"
                price_s = f"¥{item.unit_price_jpy:,.0f}" if item.unit_price_jpy is not None else "-"
                note_parts = list(item.notes)
                if item.fastener_qty > 0 and item.used_by:
                    note_parts.append(f"for: {', '.join(item.used_by)}")
                note_s = " / ".join(note_parts)
                lines.append(
                    f"| `{pn}` | {item.name} | {item.category} | {item.qty} | "
                    f"{mass_s} | {price_s} | {note_s} |"
                )
            lines.append("")

        if self.warnings:
            lines.append("## Warnings")
            lines.append("")
            for w in self.warnings:
                lines.append(f"- {w}")
            lines.append("")

        return "\n".join(lines)

    def write_all(self, out_dir: str | Path, *, prefix: str = "bom") -> dict[str, Path]:
        """Write CSV, Markdown, and JSON BOM files into `out_dir`."""
        root = Path(out_dir)
        root.mkdir(parents=True, exist_ok=True)
        paths = {
            "csv": root / f"{prefix}.csv",
            "markdown": root / f"{prefix}.md",
            "json": root / f"{prefix}.json",
        }
        paths["csv"].write_text(self.to_csv(), encoding="utf-8")
        paths["markdown"].write_text(self.to_markdown(), encoding="utf-8")
        paths["json"].write_text(self.to_json(), encoding="utf-8")
        return paths


@dataclass
class _BomAccumulator:
    part_id: str
    name: str
    vendor: str
    part_number: str | None
    category: str
    direct_qty: int = 0
    fastener_qty: int = 0
    unit_mass_g: float | None = None
    unit_price_jpy: float | None = None
    supplier: str | None = None
    supplier_sku: str | None = None
    used_by: set[str] = field(default_factory=set)
    notes: set[str] = field(default_factory=set)

    def to_item(self) -> BomItem:
        qty = self.direct_qty + self.fastener_qty
        return BomItem(
            part_id=self.part_id,
            name=self.name,
            vendor=self.vendor,
            part_number=self.part_number,
            category=self.category,
            qty=qty,
            direct_qty=self.direct_qty,
            fastener_qty=self.fastener_qty,
            unit_mass_g=self.unit_mass_g,
            total_mass_g=(self.unit_mass_g * qty if self.unit_mass_g is not None else None),
            unit_price_jpy=self.unit_price_jpy,
            total_price_jpy=(
                self.unit_price_jpy * qty if self.unit_price_jpy is not None else None
            ),
            supplier=self.supplier,
            supplier_sku=self.supplier_sku,
            used_by=tuple(sorted(self.used_by)),
            notes=tuple(sorted(self.notes)),
        )


def _format_bom_mass(mass_g: float) -> str:
    if abs(mass_g) >= 10000.0:
        return f"{mass_g / 1000.0:.1f} kg"
    if abs(mass_g) >= 1000.0:
        return f"{mass_g / 1000.0:.2f} kg"
    return f"{mass_g:.1f} g"


def _primary_supplier(spec: PartSpec) -> tuple[str | None, str | None, float | None]:
    if not spec.suppliers:
        return (None, None, None)
    s = spec.suppliers[0]
    return (s.name, s.sku, s.approx_price_jpy)


class BomGenerator:
    """Expands a `MechAssembly` into a flat, vendor-grouped BOM including required fasteners."""

    def __init__(self, registry: CatalogRegistry, *, strict: bool = True) -> None:
        self.registry = registry
        self.strict = strict

    @classmethod
    def from_assembly(
        cls,
        assembly: MechAssembly,
        *,
        strict: bool = True,
        include_references: bool = False,
    ) -> BomReport:
        """Convenience entrypoint to generate a `BomReport` from `assembly`."""
        return cls(assembly.registry, strict=strict).generate(
            assembly,
            include_references=include_references,
        )

    def generate(
        self,
        assembly: MechAssembly,
        *,
        include_references: bool = False,
    ) -> BomReport:
        buckets: dict[tuple[str, str | None], _BomAccumulator] = {}
        warnings: list[str] = []
        fastener_mass_cache: dict[tuple[str, tuple[tuple[str, Any], ...]], float | None] = {}

        def _resolve_fastener_mass(f_spec: PartSpec, params: dict[str, Any]) -> float | None:
            if f_spec.physical.mass_g is not None:
                return f_spec.physical.mass_g
            if f_spec.source.type != "parametric" or f_spec.physical.density_g_cm3 is None:
                return None
            resolved = f_spec.resolve_params(params)
            cache_key = (f_spec.id, tuple(sorted(resolved.items())))
            if cache_key not in fastener_mass_cache:
                try:
                    loaded = load_part(f_spec.id, registry=self.registry, **resolved)
                    fastener_mass_cache[cache_key] = loaded.mass_g
                except ImportError:
                    fastener_mass_cache[cache_key] = None
            return fastener_mass_cache[cache_key]

        def _add_entry(
            spec: PartSpec,
            resolved_pn: str | None,
            qty: int,
            *,
            is_fastener: bool,
            unit_mass_g: float | None,
            used_by: str | None = None,
            note: str | None = None,
        ) -> None:
            key = (spec.id, resolved_pn)
            acc = buckets.get(key)
            if acc is None:
                sup_name, sup_sku, sup_jpy = _primary_supplier(spec)
                acc = _BomAccumulator(
                    part_id=spec.id,
                    name=spec.name,
                    vendor=spec.vendor,
                    part_number=resolved_pn,
                    category=spec.category,
                    unit_mass_g=unit_mass_g,
                    unit_price_jpy=sup_jpy,
                    supplier=sup_name,
                    supplier_sku=sup_sku,
                )
                buckets[key] = acc
            if is_fastener:
                acc.fastener_qty += qty
            else:
                acc.direct_qty += qty
            if acc.unit_mass_g is None and unit_mass_g is not None:
                acc.unit_mass_g = unit_mass_g
            if used_by:
                acc.used_by.add(used_by)
            if note:
                acc.notes.add(note)

        def _expand_fasteners(
            parent_spec: PartSpec,
            parent_label: str,
            multiplier: int,
            visited: frozenset[str],
        ) -> None:
            for fref in parent_spec.required_fasteners:
                if fref.part_id in visited:
                    raise ValueError(
                        f"Circular required_fasteners reference detected: "
                        f"'{parent_spec.id}' -> '{fref.part_id}'"
                    )
                f_qty = fref.qty * multiplier
                try:
                    f_spec = self.registry.get(fref.part_id)
                except PartNotFoundError:
                    if self.strict:
                        raise
                    warnings.append(
                        f"Fastener '{fref.part_id}' referenced by '{parent_spec.id}' "
                        f"is not registered in catalog"
                    )
                    key = (fref.part_id, None)
                    acc = buckets.setdefault(
                        key,
                        _BomAccumulator(
                            part_id=fref.part_id,
                            name=fref.part_id,
                            vendor="UNKNOWN",
                            part_number=None,
                            category="fastener",
                        ),
                    )
                    acc.fastener_qty += f_qty
                    acc.used_by.add(parent_label)
                    if fref.note:
                        acc.notes.add(fref.note)
                    continue

                f_pn = f_spec.resolve_part_number(fref.params)
                _add_entry(
                    f_spec,
                    f_pn,
                    f_qty,
                    is_fastener=True,
                    unit_mass_g=_resolve_fastener_mass(f_spec, fref.params),
                    used_by=parent_label,
                    note=fref.note,
                )
                if f_spec.required_fasteners:
                    _expand_fasteners(
                        f_spec,
                        parent_label,
                        f_qty,
                        visited | {f_spec.id},
                    )

        for inst in assembly.instances:
            if inst.is_reference and not include_references:
                continue
            _add_entry(
                inst.spec,
                inst.loaded.resolved_part_number,
                1,
                is_fastener=False,
                unit_mass_g=inst.mass_g,
                note=inst.note,
            )
            if inst.spec.required_fasteners:
                _expand_fasteners(
                    inst.spec,
                    inst.instance_name,
                    1,
                    frozenset({inst.spec.id}),
                )

        sorted_items = tuple(
            acc.to_item()
            for acc in sorted(
                buckets.values(),
                key=lambda a: (a.vendor.lower(), a.category, a.part_id, a.part_number or ""),
            )
        )
        return BomReport(
            assembly_name=assembly.name,
            items=sorted_items,
            warnings=tuple(warnings),
        )
