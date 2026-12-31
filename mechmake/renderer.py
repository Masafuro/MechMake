"""Headless zero-extra-dependency 4-view & zoom PNG renderer using OCCT, NumPy, and Pillow."""

from __future__ import annotations

import fnmatch
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from mechmake.assembly import MechAssembly
from mechmake.spec import Vec3

ViewSpec = tuple[Vec3, str, Vec3]
ViewPreset = Literal["four", "four_left", "six"]

_FONT_CANDIDATES = (
    "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf",
    "/usr/share/fonts/truetype/ipafont-gothic/ipagp.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)

_FALLBACK_PALETTE: tuple[Vec3, ...] = (
    (0.24, 0.48, 0.78),
    (0.86, 0.42, 0.16),
    (0.22, 0.58, 0.38),
    (0.56, 0.36, 0.72),
    (0.76, 0.62, 0.18),
    (0.20, 0.62, 0.66),
    (0.74, 0.28, 0.36),
    (0.52, 0.56, 0.62),
)

_VIEW_PRESETS: dict[ViewPreset, tuple[ViewSpec, ...]] = {
    "four": (
        ((0.0, -1.0, 0.0), "Front (-Y)", (0.0, 0.0, 1.0)),
        ((1.0, 0.0, 0.0), "Right (+X)", (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 1.0), "Top (+Z)", (0.0, 1.0, 0.0)),
        ((1.0, -1.15, 0.85), "Isometric", (0.0, 0.0, 1.0)),
    ),
    "four_left": (
        ((0.0, -1.0, 0.0), "Front (-Y)", (0.0, 0.0, 1.0)),
        ((-1.0, 0.0, 0.0), "Left (-X)", (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 1.0), "Top (+Z)", (0.0, 1.0, 0.0)),
        ((-1.0, -1.15, 0.85), "Isometric (-X)", (0.0, 0.0, 1.0)),
    ),
    "six": (
        ((0.0, -1.0, 0.0), "Front (-Y)", (0.0, 0.0, 1.0)),
        ((1.0, 0.0, 0.0), "Right (+X)", (0.0, 0.0, 1.0)),
        ((-1.0, 0.0, 0.0), "Left (-X)", (0.0, 0.0, 1.0)),
        ((0.0, 1.0, 0.0), "Back (+Y)", (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 1.0), "Top (+Z)", (0.0, 1.0, 0.0)),
        ((1.0, -1.15, 0.85), "Isometric", (0.0, 0.0, 1.0)),
    ),
}


@dataclass(frozen=True)
class _PartMesh:
    part_idx: int
    instance_name: str
    part_id: str
    label: str
    vertices: np.ndarray  # (N, 3) float32
    triangles: np.ndarray  # (M, 3) int32
    rgb: np.ndarray  # (3,) float32 in [0, 1]
    alpha: float = 1.0


def format_mass(mass_g: float) -> str:
    """Format mass in g (< 1000 g) or kg (>= 1000 g) for crisp display across scales."""
    if abs(mass_g) >= 10000.0:
        return f"{mass_g / 1000.0:.1f} kg"
    if abs(mass_g) >= 1000.0:
        return f"{mass_g / 1000.0:.2f} kg"
    return f"{mass_g:.1f} g"


def _format_mode_tag(assembly: MechAssembly) -> str:
    geom = [inst for inst in assembly.instances if inst.part is not None]
    real_step = sum(1 for i in geom if i.spec.source.type == "step" and not i.is_proxy)
    proxy = sum(1 for i in geom if i.is_proxy)
    if real_step > 0 and proxy > 0:
        return f"Mixed: {real_step} Real / {proxy} Proxy"
    if proxy > 0:
        return "Proxy"
    if real_step > 0:
        return "Real STEP"
    return "Parametric"


def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in _FONT_CANDIDATES:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _resolve_part_rgba(
    spec_color: tuple[float, ...] | None, fallback_idx: int
) -> tuple[Vec3, float]:
    if spec_color is not None and len(spec_color) >= 3:
        rgb = (float(spec_color[0]), float(spec_color[1]), float(spec_color[2]))
        alpha = float(spec_color[3]) if len(spec_color) >= 4 else 1.0
        return rgb, max(0.05, min(1.0, alpha))
    return _FALLBACK_PALETTE[fallback_idx % len(_FALLBACK_PALETTE)], 1.0


def _matches_any(instance_name: str, part_id: str, patterns: tuple[str, ...]) -> bool:
    return any(
        fnmatch.fnmatchcase(instance_name, pat) or fnmatch.fnmatchcase(part_id, pat)
        for pat in patterns
    )


def _tessellate_assembly(
    assembly: MechAssembly,
    *,
    tolerance: float = 0.4,
    hide_parts: Iterable[str] = (),
    hide_references: bool = False,
    group_legend: bool = True,
) -> tuple[list[_PartMesh], list[tuple[str, Vec3]]]:
    patterns = tuple(hide_parts)
    meshes: list[_PartMesh] = []
    raw_legend: list[tuple[str, str, str, Vec3, bool]] = []

    for idx, inst in enumerate(assembly.instances):
        if inst.part is None:
            continue
        if hide_references and inst.is_reference:
            continue
        if patterns and _matches_any(inst.instance_name, inst.spec.id, patterns):
            continue
        rgb, alpha = _resolve_part_rgba(inst.spec.physical.color, idx)
        ref_tag = " [ref]" if inst.is_reference else ""
        legend_label = f"{inst.instance_name} ({inst.spec.name}){ref_tag}"
        raw_legend.append(
            (inst.spec.id, inst.instance_name, inst.spec.name, rgb, inst.is_reference)
        )

        verts, tris = inst.part.tessellate(tolerance)
        if not verts or not tris:
            continue
        v_arr = np.array([(pt.X, pt.Y, pt.Z) for pt in verts], dtype=np.float32)
        t_arr = np.array(tris, dtype=np.int32)
        meshes.append(
            _PartMesh(
                part_idx=len(meshes),
                instance_name=inst.instance_name,
                part_id=inst.spec.id,
                label=legend_label,
                vertices=v_arr,
                triangles=t_arr,
                rgb=np.array(rgb, dtype=np.float32),
                alpha=alpha,
            )
        )

    if not group_legend:
        legend_entries = [
            (f"{iname} ({sname}){' [ref]' if is_ref else ''}", rgb)
            for _pid, iname, sname, rgb, is_ref in raw_legend
        ]
        return meshes, legend_entries

    grouped: dict[tuple[str, Vec3, bool], list[tuple[str, str]]] = {}
    for pid, iname, sname, rgb, is_ref in raw_legend:
        grouped.setdefault((pid, rgb, is_ref), []).append((iname, sname))

    legend_entries = []
    for (_pid, rgb, is_ref), items in grouped.items():
        ref_tag = " [ref]" if is_ref else ""
        if len(items) == 1:
            iname, sname = items[0]
            legend_entries.append((f"{iname} ({sname}){ref_tag}", rgb))
        else:
            _iname, sname = items[0]
            legend_entries.append((f"{sname}{ref_tag} (x{len(items)})", rgb))

    return meshes, legend_entries


def _camera_basis(view_dir: Vec3, up_hint: Vec3 = (0.0, 0.0, 1.0)) -> tuple[np.ndarray, ...]:
    f = np.array(view_dir, dtype=np.float32)
    norm_f = float(np.linalg.norm(f))
    if norm_f < 1e-8:
        raise ValueError("view_dir must be a non-zero vector")
    f = f / norm_f

    u = np.array(up_hint, dtype=np.float32)
    if abs(float(np.dot(f, u))) > 0.99:
        u = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    r = np.cross(u, f)
    r = r / np.linalg.norm(r)
    u = np.cross(f, r)
    return r, u, f


def _rasterize_panel(
    meshes: list[_PartMesh],
    *,
    view_dir: Vec3,
    title: str,
    width: int = 640,
    height: int = 480,
    up_hint: Vec3 = (0.0, 0.0, 1.0),
    com_mm: Vec3 | None = None,
    focus_vertices: np.ndarray | None = None,
) -> Image.Image:
    r, u, f = _camera_basis(view_dir, up_hint)

    light1 = 0.55 * f + 0.55 * u - 0.45 * r
    light1 /= np.linalg.norm(light1)
    light2 = 0.40 * f - 0.30 * u + 0.60 * r
    light2 /= np.linalg.norm(light2)

    frame_v = (
        focus_vertices if focus_vertices is not None else np.vstack([m.vertices for m in meshes])
    )
    px = frame_v @ r
    py = frame_v @ u
    xmin, xmax = float(px.min()), float(px.max())
    ymin, ymax = float(py.min()), float(py.max())
    span_x = max(xmax - xmin, 1e-3)
    span_y = max(ymax - ymin, 1e-3)
    margin = 0.12
    scale = min((width * (1.0 - 2.0 * margin)) / span_x, (height * (1.0 - 2.0 * margin)) / span_y)
    cx = (xmin + xmax) * 0.5
    cy = (ymin + ymax) * 0.5

    zbuf = np.full((height, width), -1e30, dtype=np.float32)
    cbuf = np.full((height, width, 3), 248, dtype=np.uint8)
    idbuf = np.full((height, width), -1, dtype=np.int32)
    nbuf = np.zeros((height, width, 3), dtype=np.float32)
    splat_mask = np.zeros((height, width), dtype=bool)

    opaque_meshes = [m for m in meshes if m.alpha >= 0.99]
    translucent_meshes = [m for m in meshes if m.alpha < 0.99]

    def _draw_mesh(mesh: _PartMesh, *, translucent: bool) -> None:
        v = mesh.vertices
        t = mesh.triangles
        v0 = v[t[:, 0]]
        v1 = v[t[:, 1]]
        v2 = v[t[:, 2]]
        n = np.cross(v1 - v0, v2 - v0)
        nlen = np.linalg.norm(n, axis=1, keepdims=True)
        valid = nlen[:, 0] > 1e-8
        if not np.any(valid):
            return
        n = n[valid] / nlen[valid]

        ndotf = n @ f
        flip = ndotf < 0
        n[flip] = -n[flip]

        d1 = np.maximum(0.0, n @ light1)
        d2 = np.maximum(0.0, n @ light2)
        shade = np.clip(0.32 + 0.52 * d1 + 0.20 * d2, 0.25, 1.05)
        tri_cols = np.clip(mesh.rgb[None, :] * shade[:, None] * 255.0, 0, 255).astype(np.uint8)

        sx = (v @ r - cx) * scale + width * 0.5
        sy = height * 0.5 - (v @ u - cy) * scale
        sz = v @ f

        tv = t[valid]
        x0, x1, x2 = sx[tv[:, 0]], sx[tv[:, 1]], sx[tv[:, 2]]
        y0, y1, y2 = sy[tv[:, 0]], sy[tv[:, 1]], sy[tv[:, 2]]
        z0, z1, z2 = sz[tv[:, 0]], sz[tv[:, 1]], sz[tv[:, 2]]

        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        keep = np.abs(area) > 0.05
        if not np.any(keep):
            return

        x0, x1, x2 = x0[keep], x1[keep], x2[keep]
        y0, y1, y2 = y0[keep], y1[keep], y2[keep]
        z0, z1, z2 = z0[keep], z1[keep], z2[keep]
        area = area[keep]
        tri_cols = tri_cols[keep]
        n = n[keep]

        bmin_x = np.maximum(0, np.floor(np.minimum(np.minimum(x0, x1), x2)).astype(np.int32))
        bmax_x = np.minimum(width - 1, np.ceil(np.maximum(np.maximum(x0, x1), x2)).astype(np.int32))
        bmin_y = np.maximum(0, np.floor(np.minimum(np.minimum(y0, y1), y2)).astype(np.int32))
        bmax_y = np.minimum(
            height - 1, np.ceil(np.maximum(np.maximum(y0, y1), y2)).astype(np.int32)
        )

        # Fast path: vectorized splat for tiny <=2x2 px triangles (huge speedup on detailed PCBs)
        bw = bmax_x - bmin_x
        bh = bmax_y - bmin_y
        in_view = (bmax_x >= bmin_x) & (bmax_y >= bmin_y)
        small_mask = (bw <= 2) & (bh <= 2) & in_view
        if np.any(small_mask) and not translucent:
            scx = np.clip(
                ((x0[small_mask] + x1[small_mask] + x2[small_mask]) / 3.0).astype(np.int32),
                0,
                width - 1,
            )
            scy = np.clip(
                ((y0[small_mask] + y1[small_mask] + y2[small_mask]) / 3.0).astype(np.int32),
                0,
                height - 1,
            )
            scz = (z0[small_mask] + z1[small_mask] + z2[small_mask]) / 3.0
            scols = tri_cols[small_mask]
            sn = n[small_mask]
            order = np.argsort(scz)
            scx, scy, scz, scols, sn = scx[order], scy[order], scz[order], scols[order], sn[order]
            closer = scz > zbuf[scy, scx]
            if np.any(closer):
                cx_ok, cy_ok = scx[closer], scy[closer]
                zbuf[cy_ok, cx_ok] = scz[closer]
                cbuf[cy_ok, cx_ok] = scols[closer]
                idbuf[cy_ok, cx_ok] = mesh.part_idx
                nbuf[cy_ok, cx_ok] = sn[closer]
                splat_mask[cy_ok, cx_ok] = True

        # Exact barycentric Z-buffer for remaining triangles (or all translucent triangles)
        large_idx = np.flatnonzero(in_view if translucent else (~small_mask & in_view))
        inv_area = 1.0 / area
        alpha = mesh.alpha
        t_zbuf = np.full((height, width), -1e30, dtype=np.float32) if translucent else None
        t_hit = np.zeros((height, width), dtype=bool) if translucent else None

        for k in large_idx:
            ix0, ix1 = int(bmin_x[k]), int(bmax_x[k])
            iy0, iy1 = int(bmin_y[k]), int(bmax_y[k])
            xs = np.arange(ix0, ix1 + 1, dtype=np.float32)[None, :] + 0.5
            ys = np.arange(iy0, iy1 + 1, dtype=np.float32)[:, None] + 0.5
            ax, ay = x0[k], y0[k]
            bx, by = x1[k], y1[k]
            cxp, cyp = x2[k], y2[k]
            ia = inv_area[k]
            w0 = ((bx - xs) * (cyp - ys) - (cxp - xs) * (by - ys)) * ia
            w1 = ((cxp - xs) * (ay - ys) - (ax - xs) * (cyp - ys)) * ia
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(inside):
                continue
            z = w0 * z0[k] + w1 * z1[k] + w2 * z2[k]
            if not translucent:
                sub_z = zbuf[iy0 : iy1 + 1, ix0 : ix1 + 1]
                mask = inside & (z > sub_z)
                if np.any(mask):
                    sub_z[mask] = z[mask]
                    cbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = tri_cols[k]
                    idbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = mesh.part_idx
                    nbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = n[k]
                    splat_mask[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = False
            else:
                assert t_zbuf is not None and t_hit is not None
                sub_opaque_z = zbuf[iy0 : iy1 + 1, ix0 : ix1 + 1]
                sub_tz = t_zbuf[iy0 : iy1 + 1, ix0 : ix1 + 1]
                mask = inside & (z > sub_opaque_z) & (z > sub_tz)
                if np.any(mask):
                    sub_tz[mask] = z[mask]
                    t_hit[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = True
                    dst = cbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][mask].astype(np.float32)
                    src = tri_cols[k].astype(np.float32)
                    blended = np.clip(alpha * src + (1.0 - alpha) * dst, 0.0, 255.0).astype(
                        np.uint8
                    )
                    cbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = blended

        if translucent and t_hit is not None and np.any(t_hit):
            t_edge = np.zeros((height, width), dtype=bool)
            t_edge[1:, :] |= t_hit[1:, :] != t_hit[:-1, :]
            t_edge[:, 1:] |= t_hit[:, 1:] != t_hit[:, :-1]
            cbuf[t_edge] = (cbuf[t_edge].astype(np.float32) * 0.65).astype(np.uint8)

    for mesh in opaque_meshes:
        _draw_mesh(mesh, translucent=False)

    # Silhouette / part-boundary and crease edge overlay for opaque geometry
    edge_id = np.zeros((height, width), dtype=bool)
    edge_id[1:, :] |= idbuf[1:, :] != idbuf[:-1, :]
    edge_id[:, 1:] |= idbuf[:, 1:] != idbuf[:, :-1]

    # Suppress internal crease false-positives on splatted curved surfaces (BUG-011)
    fg_exact = (idbuf >= 0) & (~splat_mask)
    dot_y = np.sum(nbuf[1:, :] * nbuf[:-1, :], axis=2)
    dot_x = np.sum(nbuf[:, 1:] * nbuf[:, :-1], axis=2)
    crease = np.zeros((height, width), dtype=bool)
    crease[1:, :] |= fg_exact[1:, :] & fg_exact[:-1, :] & (dot_y < 0.78)
    crease[:, 1:] |= fg_exact[:, 1:] & fg_exact[:, :-1] & (dot_x < 0.78)

    cbuf[crease] = (cbuf[crease].astype(np.float32) * 0.45).astype(np.uint8)
    cbuf[edge_id] = np.array([35, 38, 45], dtype=np.uint8)

    # Translucent pass sorted back-to-front by mesh centroid depth
    if translucent_meshes:
        translucent_meshes.sort(key=lambda m: float((m.vertices.mean(axis=0)) @ f))
        for mesh in translucent_meshes:
            _draw_mesh(mesh, translucent=True)

    img = Image.fromarray(cbuf, mode="RGB")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width - 1, height - 1], outline=(210, 214, 222), width=2)

    # Optional Center-of-Mass marker
    if com_mm is not None:
        com_v = np.array(com_mm, dtype=np.float32)
        mx = int(round((float(com_v @ r) - cx) * scale + width * 0.5))
        my = int(round(height * 0.5 - (float(com_v @ u) - cy) * scale))
        if 8 <= mx < width - 8 and 8 <= my < height - 8:
            draw.ellipse([mx - 6, my - 6, mx + 6, my + 6], outline=(220, 38, 38), width=2)
            draw.line([mx - 10, my, mx + 10, my], fill=(220, 38, 38), width=2)
            draw.line([mx, my - 10, mx, my + 10], fill=(220, 38, 38), width=2)

    draw.rectangle([10, 10, 180, 38], fill=(255, 255, 255), outline=(200, 205, 215))
    draw.text((18, 16), title, fill=(30, 35, 45), font=_get_font(15))
    return img


def _resolve_views(views: ViewPreset | Sequence[ViewSpec]) -> tuple[ViewSpec, ...]:
    if isinstance(views, str):
        if views not in _VIEW_PRESETS:
            raise ValueError(f"Unknown view preset {views!r}. Choose from {sorted(_VIEW_PRESETS)}")
        return _VIEW_PRESETS[views]
    resolved = tuple(views)
    if not resolved:
        raise ValueError("views must contain at least one view specification")
    return resolved


def _compose_grid_image(
    *,
    panels: list[Image.Image],
    header: str,
    legend_entries: list[tuple[str, Vec3]],
    grid_cols: int,
    max_legend_rows: int = 12,
) -> Image.Image:
    pw, ph = panels[0].size
    grid_rows = (len(panels) + grid_cols - 1) // grid_cols
    canvas_w = pw * grid_cols
    header_h = 52

    leg_cols = 3 if canvas_w >= 960 else 2
    max_entries = max_legend_rows * leg_cols
    shown_entries = list(legend_entries)
    if len(shown_entries) > max_entries:
        overflow = len(shown_entries) - (max_entries - 1)
        shown_entries = shown_entries[: max_entries - 1]
        shown_entries.append((f"... (+{overflow} more)", (0.75, 0.77, 0.80)))

    leg_rows = max(1, (len(shown_entries) + leg_cols - 1) // leg_cols)
    legend_h = 28 + leg_rows * 28

    canvas = Image.new("RGB", (canvas_w, header_h + ph * grid_rows + legend_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, canvas_w, header_h], fill=(30, 36, 48))
    max_header_chars = max(40, (canvas_w - 36) // 10)
    shown_header = (
        header if len(header) <= max_header_chars else header[: max_header_chars - 3] + "..."
    )
    draw.text((18, 14), shown_header, fill=(255, 255, 255), font=_get_font(18))

    for i, panel in enumerate(panels):
        c = i % grid_cols
        r = i // grid_cols
        canvas.paste(panel, (c * pw, header_h + r * ph))

    ly = header_h + ph * grid_rows + 12
    draw.text((18, ly), "Legend:", fill=(40, 45, 55), font=_get_font(14))
    font_leg = _get_font(13)
    col_w = (canvas_w - 110) // leg_cols
    max_chars = max(24, (col_w - 30) // 8)
    for idx, (label, rgb) in enumerate(shown_entries):
        col = idx % leg_cols
        row = idx // leg_cols
        x = 95 + col * col_w
        y = ly + row * 28
        c = tuple(int(v * 255) for v in rgb)
        draw.rectangle([x, y + 2, x + 16, y + 18], fill=c, outline=(40, 40, 40))
        if len(label) <= max_chars:
            short_label = label
        elif label.endswith(")") and " (x" in label:
            base, suffix = label.rsplit(" (x", 1)
            suffix = f" (x{suffix}"
            keep_len = max(8, max_chars - len(suffix) - 3)
            short_label = base[:keep_len] + "..." + suffix
        else:
            short_label = label[: max_chars - 3] + "..."
        draw.text((x + 24, y + 2), short_label, fill=(30, 35, 45), font=font_leg)

    return canvas


def render_view(
    assembly: MechAssembly,
    out_path: str | Path,
    *,
    view_dir: Vec3 = (1.0, -1.15, 0.85),
    up_hint: Vec3 = (0.0, 0.0, 1.0),
    title: str = "Isometric",
    size: tuple[int, int] = (800, 600),
    show_com: bool = False,
    tessellate_tolerance: float = 0.4,
    hide_parts: Iterable[str] = (),
) -> Path:
    """Render a single orthographic view PNG of `assembly`."""
    meshes, _ = _tessellate_assembly(
        assembly,
        tolerance=tessellate_tolerance,
        hide_parts=hide_parts,
    )
    if not meshes:
        raise ValueError(f"Assembly '{assembly.name}' has no geometric parts to render")

    com_mm = assembly.compute_mass_properties().center_of_mass_mm if show_com else None
    img = _rasterize_panel(
        meshes,
        view_dir=view_dir,
        title=title,
        width=size[0],
        height=size[1],
        up_hint=up_hint,
        com_mm=com_mm,
    )
    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest)
    return dest


def render_four_view(
    assembly: MechAssembly,
    out_path: str | Path,
    *,
    title: str | None = None,
    panel_size: tuple[int, int] = (640, 480),
    show_com: bool = True,
    tessellate_tolerance: float = 0.4,
    hide_parts: Iterable[str] = (),
    hide_references: bool = False,
    group_legend: bool = True,
    max_legend_rows: int = 12,
    views: ViewPreset | Sequence[ViewSpec] = "four",
) -> Path:
    """Render a multi-view PNG (default 4-view; supports `'four_left'` / `'six'` & `hide_parts`)."""
    meshes, legend_entries = _tessellate_assembly(
        assembly,
        tolerance=tessellate_tolerance,
        hide_parts=hide_parts,
        hide_references=hide_references,
        group_legend=group_legend,
    )
    if not meshes:
        raise ValueError(f"Assembly '{assembly.name}' has no geometric parts to render")

    mass_rep = assembly.compute_mass_properties()
    com_mm = mass_rep.center_of_mass_mm if show_com else None

    all_v = np.vstack([m.vertices for m in meshes])
    span = all_v.max(axis=0) - all_v.min(axis=0)
    mode_tag = _format_mode_tag(assembly)
    header = title or (
        f"MechMake — {assembly.name} [{mode_tag}]  |  "
        f"{span[0]:.1f} x {span[1]:.1f} x {span[2]:.1f} mm  |  {format_mass(mass_rep.total_mass_g)}"
    )

    view_specs = _resolve_views(views)
    pw, ph = panel_size
    panels = [
        _rasterize_panel(
            meshes,
            view_dir=vd,
            title=vtitle,
            width=pw,
            height=ph,
            up_hint=uh,
            com_mm=com_mm,
        )
        for vd, vtitle, uh in view_specs
    ]

    grid_cols = 3 if len(panels) == 6 else 2
    canvas = _compose_grid_image(
        panels=panels,
        header=header,
        legend_entries=legend_entries,
        grid_cols=grid_cols,
        max_legend_rows=max_legend_rows,
    )

    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dest)
    return dest


def render_zoom_view(
    assembly: MechAssembly,
    out_path: str | Path,
    *,
    target: str | Iterable[str],
    padding_mm: float = 30.0,
    view_dir: Vec3 | None = None,
    up_hint: Vec3 = (0.0, 0.0, 1.0),
    title: str | None = None,
    panel_size: tuple[int, int] = (480, 360),
    hide_parts: Iterable[str] = (),
    hide_references: bool = False,
    show_com: bool = False,
    tessellate_tolerance: float = 0.25,
    views: ViewPreset | Sequence[ViewSpec] = "four",
) -> Path:
    """Render a zoomed 4-view (or single view when `view_dir` is set) focused on `target` parts."""
    target_patterns = (target,) if isinstance(target, str) else tuple(target)
    if not target_patterns:
        raise ValueError("target must specify at least one instance name or glob pattern")

    meshes, _ = _tessellate_assembly(
        assembly,
        tolerance=tessellate_tolerance,
        hide_parts=hide_parts,
        hide_references=hide_references,
        group_legend=True,
    )
    if not meshes:
        raise ValueError(f"Assembly '{assembly.name}' has no geometric parts to render")

    matched = [m for m in meshes if _matches_any(m.instance_name, m.part_id, target_patterns)]
    if not matched:
        available = ", ".join(m.instance_name for m in meshes[:10])
        raise ValueError(
            f"No visible parts matched zoom target {list(target_patterns)} in '{assembly.name}'. "
            f"Sample instances: {available}"
        )

    tv = np.vstack([m.vertices for m in matched])
    vmin = tv.min(axis=0) - float(padding_mm)
    vmax = tv.max(axis=0) + float(padding_mm)
    # 8 corners of the padded focus box so any camera direction frames the target cleanly
    focus_corners = np.array(
        [
            [x, y, z]
            for x in (vmin[0], vmax[0])
            for y in (vmin[1], vmax[1])
            for z in (vmin[2], vmax[2])
        ],
        dtype=np.float32,
    )

    com_mm = assembly.compute_mass_properties().center_of_mass_mm if show_com else None
    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if view_dir is not None:
        img = _rasterize_panel(
            meshes,
            view_dir=view_dir,
            title=title or f"Zoom: {', '.join(target_patterns)}",
            width=panel_size[0],
            height=panel_size[1],
            up_hint=up_hint,
            com_mm=com_mm,
            focus_vertices=focus_corners,
        )
        img.save(dest)
        return dest

    view_specs = _resolve_views(views)
    pw, ph = panel_size
    panels = [
        _rasterize_panel(
            meshes,
            view_dir=vd,
            title=vtitle,
            width=pw,
            height=ph,
            up_hint=uh,
            com_mm=com_mm,
            focus_vertices=focus_corners,
        )
        for vd, vtitle, uh in view_specs
    ]

    span = tv.max(axis=0) - tv.min(axis=0)
    header = title or (
        f"MechMake Zoom — {assembly.name} [{', '.join(target_patterns)}]  |  "
        f"target {span[0]:.1f} x {span[1]:.1f} x {span[2]:.1f} mm"
    )
    target_legend = [(m.label, tuple(float(c) for c in m.rgb)) for m in matched]
    grid_cols = 3 if len(panels) == 6 else 2
    canvas = _compose_grid_image(
        panels=panels,
        header=header,
        legend_entries=target_legend,
        grid_cols=grid_cols,
        max_legend_rows=6,
    )
    canvas.save(dest)
    return dest
