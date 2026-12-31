"""Headless zero-extra-dependency 4-view PNG renderer using OCCT tessellation, NumPy, and Pillow."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from mechmake.assembly import MechAssembly
from mechmake.spec import Vec3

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


@dataclass(frozen=True)
class _PartMesh:
    part_idx: int
    label: str
    vertices: np.ndarray  # (N, 3) float32
    triangles: np.ndarray  # (M, 3) int32
    rgb: np.ndarray  # (3,) float32 in [0, 1]


def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in _FONT_CANDIDATES:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _resolve_part_rgb(spec_color: tuple[float, ...] | None, fallback_idx: int) -> Vec3:
    if spec_color is not None and len(spec_color) >= 3:
        return (float(spec_color[0]), float(spec_color[1]), float(spec_color[2]))
    return _FALLBACK_PALETTE[fallback_idx % len(_FALLBACK_PALETTE)]


def _tessellate_assembly(
    assembly: MechAssembly,
    *,
    tolerance: float = 0.4,
) -> tuple[list[_PartMesh], list[tuple[str, Vec3]]]:
    meshes: list[_PartMesh] = []
    legend_entries: list[tuple[str, Vec3]] = []

    for idx, inst in enumerate(assembly.instances):
        if inst.part is None:
            continue
        rgb = _resolve_part_rgb(inst.spec.physical.color, idx)
        legend_label = f"{inst.instance_name} ({inst.spec.name})"
        legend_entries.append((legend_label, rgb))

        verts, tris = inst.part.tessellate(tolerance)
        if not verts or not tris:
            continue
        v_arr = np.array([(pt.X, pt.Y, pt.Z) for pt in verts], dtype=np.float32)
        t_arr = np.array(tris, dtype=np.int32)
        meshes.append(
            _PartMesh(
                part_idx=len(meshes),
                label=legend_label,
                vertices=v_arr,
                triangles=t_arr,
                rgb=np.array(rgb, dtype=np.float32),
            )
        )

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
) -> Image.Image:
    r, u, f = _camera_basis(view_dir, up_hint)

    light1 = 0.55 * f + 0.55 * u - 0.45 * r
    light1 /= np.linalg.norm(light1)
    light2 = 0.40 * f - 0.30 * u + 0.60 * r
    light2 /= np.linalg.norm(light2)

    all_v = np.vstack([m.vertices for m in meshes])
    px = all_v @ r
    py = all_v @ u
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

    for mesh in meshes:
        v = mesh.vertices
        t = mesh.triangles
        v0 = v[t[:, 0]]
        v1 = v[t[:, 1]]
        v2 = v[t[:, 2]]
        n = np.cross(v1 - v0, v2 - v0)
        nlen = np.linalg.norm(n, axis=1, keepdims=True)
        valid = nlen[:, 0] > 1e-8
        if not np.any(valid):
            continue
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
            continue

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
        small_mask = (bw <= 2) & (bh <= 2) & (bmax_x >= bmin_x) & (bmax_y >= bmin_y)
        if np.any(small_mask):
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
            # Sort back-to-front so nearer triangles win on identical pixels
            order = np.argsort(scz)
            scx, scy, scz, scols, sn = scx[order], scy[order], scz[order], scols[order], sn[order]
            closer = scz > zbuf[scy, scx]
            if np.any(closer):
                cx_ok, cy_ok = scx[closer], scy[closer]
                zbuf[cy_ok, cx_ok] = scz[closer]
                cbuf[cy_ok, cx_ok] = scols[closer]
                idbuf[cy_ok, cx_ok] = mesh.part_idx
                nbuf[cy_ok, cx_ok] = sn[closer]

        # Exact barycentric Z-buffer for remaining triangles
        large_idx = np.flatnonzero(~small_mask & (bmax_x >= bmin_x) & (bmax_y >= bmin_y))
        inv_area = 1.0 / area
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
            sub_z = zbuf[iy0 : iy1 + 1, ix0 : ix1 + 1]
            mask = inside & (z > sub_z)
            if np.any(mask):
                sub_z[mask] = z[mask]
                cbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = tri_cols[k]
                idbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = mesh.part_idx
                nbuf[iy0 : iy1 + 1, ix0 : ix1 + 1][mask] = n[k]

    # Silhouette / part-boundary and crease edge overlay
    edge_id = np.zeros((height, width), dtype=bool)
    edge_id[1:, :] |= idbuf[1:, :] != idbuf[:-1, :]
    edge_id[:, 1:] |= idbuf[:, 1:] != idbuf[:, :-1]

    fg = idbuf >= 0
    dot_y = np.sum(nbuf[1:, :] * nbuf[:-1, :], axis=2)
    dot_x = np.sum(nbuf[:, 1:] * nbuf[:, :-1], axis=2)
    crease = np.zeros((height, width), dtype=bool)
    crease[1:, :] |= fg[1:, :] & fg[:-1, :] & (dot_y < 0.78)
    crease[:, 1:] |= fg[:, 1:] & fg[:, :-1] & (dot_x < 0.78)

    cbuf[crease] = (cbuf[crease].astype(np.float32) * 0.45).astype(np.uint8)
    cbuf[edge_id] = np.array([35, 38, 45], dtype=np.uint8)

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
) -> Path:
    """Render a single orthographic view PNG of `assembly`."""
    meshes, _ = _tessellate_assembly(assembly, tolerance=tessellate_tolerance)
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
) -> Path:
    """Render a 4-view (Front / Right / Top / Isometric) PNG with color legend and metadata."""
    meshes, legend_entries = _tessellate_assembly(assembly, tolerance=tessellate_tolerance)
    if not meshes:
        raise ValueError(f"Assembly '{assembly.name}' has no geometric parts to render")

    mass_rep = assembly.compute_mass_properties()
    com_mm = mass_rep.center_of_mass_mm if show_com else None

    all_v = np.vstack([m.vertices for m in meshes])
    span = all_v.max(axis=0) - all_v.min(axis=0)
    has_proxy = any(inst.is_proxy for inst in assembly.instances if inst.part is not None)
    mode_tag = "Proxy" if has_proxy else "Real STEP"
    header = title or (
        f"MechMake — {assembly.name} [{mode_tag}]  |  "
        f"{span[0]:.1f} x {span[1]:.1f} x {span[2]:.1f} mm  |  {mass_rep.total_mass_g:.1f} g"
    )

    views: tuple[tuple[Vec3, str, Vec3], ...] = (
        ((0.0, -1.0, 0.0), "Front (-Y)", (0.0, 0.0, 1.0)),
        ((1.0, 0.0, 0.0), "Right (+X)", (0.0, 0.0, 1.0)),
        ((0.0, 0.0, 1.0), "Top (+Z)", (0.0, 1.0, 0.0)),
        ((1.0, -1.15, 0.85), "Isometric", (0.0, 0.0, 1.0)),
    )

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
        for vd, vtitle, uh in views
    ]

    header_h = 52
    cols = 3
    rows = max(1, (len(legend_entries) + cols - 1) // cols)
    legend_h = 28 + rows * 28

    canvas = Image.new("RGB", (pw * 2, header_h + ph * 2 + legend_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, pw * 2, header_h], fill=(30, 36, 48))
    draw.text((18, 14), header, fill=(255, 255, 255), font=_get_font(18))

    canvas.paste(panels[0], (0, header_h))
    canvas.paste(panels[1], (pw, header_h))
    canvas.paste(panels[2], (0, header_h + ph))
    canvas.paste(panels[3], (pw, header_h + ph))

    ly = header_h + ph * 2 + 12
    draw.text((18, ly), "Legend:", fill=(40, 45, 55), font=_get_font(14))
    font_leg = _get_font(13)
    col_w = (pw * 2 - 110) // cols
    for idx, (label, rgb) in enumerate(legend_entries):
        col = idx % cols
        row = idx // cols
        x = 95 + col * col_w
        y = ly + row * 28
        c = tuple(int(v * 255) for v in rgb)
        draw.rectangle([x, y + 2, x + 16, y + 18], fill=c, outline=(40, 40, 40))
        short_label = label if len(label) <= 40 else label[:37] + "..."
        draw.text((x + 24, y + 2), short_label, fill=(30, 35, 45), font=font_leg)

    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dest)
    return dest
