#!/usr/bin/env python3
"""Deterministically slice concept_mobile_ui_icons.png into 9 RGBA 256x256 UI icons.

Uses pure Python + Pillow (no numpy dependency required) so it runs in any
environment with Pillow installed.

Algorithm:
1. Detects the 3x3 grid split lines from row/column foreground-energy valleys.
2. Samples each cell's local matte background RGB from its borders.
3. Flood-fills exterior background AND safe flat charcoal interior pockets
   (e.g. inside bowstring triangles and kamandalu handle loop) while preserving
   warm dark-brown/bronze shadow strokes inside icon artwork.
4. Performs soft edge feathering + unpremultiplied background decontamination
   so edges and the diya flame glow have clean transparency with zero black halo.
5. Resizes in premultiplied-alpha space with LANCZOS and centers each icon on
   a 256x256 RGBA canvas, writing identical PNGs to:
     - Ramayana/ArtSource/Textures/UI/icon_<name>.png
     - Ramayana/Content/UI/Icons/icon_<name>.png
6. Generates Ramayana/ArtSource/Textures/UI/preview_icons_alpha.png over a
   light/mid checkerboard transparency grid for immediate visual QA.

Does NOT modify Ramayana/ArtSource/Concepts/concept_mobile_ui_icons.png.
"""

from __future__ import annotations

import math
import os
import sys
from collections import deque
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFont

# Row-major icon mapping verified visually against concept_mobile_ui_icons.png
ICON_NAMES: List[str] = [
    "bow_arrow",   # r0c0: curved Kodanda bow with drawn arrow
    "sword",       # r0c1: curved ancient Indian talwar/khanda blade
    "shield",      # r0c2: scalloped bronze buckler shield
    "herb",        # r1c0: medicinal forest herb sprig
    "diya_lamp",   # r1c1: lit terracotta clay diya lamp with glowing flame
    "scroll",      # r1c2: rolled parchment lore scroll tied with cord
    "lotus",       # r2c0: sacred blooming lotus emblem
    "quiver",      # r2c1: woven quiver with feathered arrows
    "kamandalu",   # r2c2: spouted bronze healing pot / kamandalu
]

CANVAS_SIZE = 256
SAFE_PADDING = 18  # leaves 220x220 max icon footprint inside 256x256


def median(values: List[int]) -> float:
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2 == 1:
        return float(s[mid])
    return 0.5 * (s[mid - 1] + s[mid])


def color_dist(r: int, g: int, b: int, bg: Tuple[float, float, float]) -> float:
    dr = r - bg[0]
    dg = g - bg[1]
    db = b - bg[2]
    return math.sqrt(dr * dr + dg * dg + db * db)


def sample_sheet_bg(im: Image.Image) -> Tuple[float, float, float]:
    w, h = im.size
    px = im.load()
    rs: List[int] = []
    gs: List[int] = []
    bs: List[int] = []
    band = max(8, min(w, h) // 48)
    for x in range(w):
        for y in list(range(band)) + list(range(h - band, h)):
            r, g, b = px[x, y]
            rs.append(r)
            gs.append(g)
            bs.append(b)
    return (median(rs), median(gs), median(bs))


def find_grid_splits(im: Image.Image, bg: Tuple[float, float, float]) -> Tuple[List[int], List[int]]:
    """Find 4 row boundaries and 4 col boundaries defining the 3x3 cells."""
    w, h = im.size
    px = im.load()

    def best_valley(energies: List[float], approx: int, search_rad: int) -> int:
        lo = max(1, approx - search_rad)
        hi = min(len(energies) - 2, approx + search_rad)
        # Prefer center of the lowest-energy plateau so gaps split evenly
        min_e = min(energies[lo : hi + 1])
        thresh = min_e + max(1.0, min_e * 0.25)
        best_start = best_end = approx
        cur_start = None
        for i in range(lo, hi + 1):
            if energies[i] <= thresh:
                if cur_start is None:
                    cur_start = i
            else:
                if cur_start is not None:
                    if (i - 1 - cur_start) >= (best_end - best_start):
                        best_start, best_end = cur_start, i - 1
                    cur_start = None
        if cur_start is not None and (hi - cur_start) >= (best_end - best_start):
            best_start, best_end = cur_start, hi
        return (best_start + best_end) // 2

    row_energy = [0.0] * h
    col_energy = [0.0] * w
    for y in range(h):
        row_max = 0.0
        for x in range(w):
            r, g, b = px[x, y]
            d = color_dist(r, g, b, bg)
            if d > row_max:
                row_max = d
            if d > col_energy[x]:
                col_energy[x] = d
        row_energy[y] = row_max

    r1 = best_valley(row_energy, h // 3, h // 10)
    r2 = best_valley(row_energy, (2 * h) // 3, h // 10)
    c1 = best_valley(col_energy, w // 3, w // 10)
    c2 = best_valley(col_energy, (2 * w) // 3, w // 10)
    return ([0, r1, r2, h], [0, c1, c2, w])


def sample_cell_bg(cell: Image.Image) -> Tuple[float, float, float]:
    w, h = cell.size
    px = cell.load()
    rs: List[int] = []
    gs: List[int] = []
    bs: List[int] = []
    border = 6
    for x in range(w):
        for y in range(border):
            for yy in (y, h - 1 - y):
                r, g, b = px[x, yy]
                rs.append(r)
                gs.append(g)
                bs.append(b)
    for y in range(border, h - border):
        for x in range(border):
            for xx in (x, w - 1 - x):
                r, g, b = px[xx, y]
                rs.append(r)
                gs.append(g)
                bs.append(b)
    return (median(rs), median(gs), median(bs))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def extract_rgba_cell(cell_rgb: Image.Image, is_glow_icon: bool = False) -> Image.Image:
    """Extract clean unpremultiplied RGBA from a matte-charcoal icon cell."""
    w, h = cell_rgb.size
    px = cell_rgb.load()
    bg = sample_cell_bg(cell_rgb)
    bg_lum = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]

    # Step 1: Identify definite background candidates (close to flat matte charcoal)
    # Warm dark brown shadows inside artwork have higher R-B chroma, so cap chroma too.
    dists = [[0.0] * w for _ in range(h)]
    is_neutral_bg = [[False] * w for _ in range(h)]
    is_glow_halo = [[False] * w for _ in range(h)]

    # Locate bright flame center on glow icons so we restrict soft-halo keying to the
    # ambient zone around the flame (never touching the solid terracotta bowl).
    flame_cx, flame_cy, flame_max_y = -1, -1, -1
    if is_glow_icon:
        best_l = 0.0
        for y in range(h):
            for x in range(w):
                r, g, b = px[x, y]
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                if lum > best_l:
                    best_l = lum
                    flame_cx, flame_cy = x, y
        # Find bottom edge of the bright teardrop flame (keep charred wick below it solid)
        flame_max_y = flame_cy
        for y in range(flame_cy, min(h, flame_cy + 36)):
            r, g, b = px[flame_cx, y]
            if 0.299 * r + 0.587 * g + 0.114 * b >= 145.0:
                flame_max_y = y
            else:
                break

    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            d = color_dist(r, g, b, bg)
            dists[y][x] = d
            chroma = max(r, g, b) - min(r, g, b)
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            # Flat dark matte charcoal pixel (also tolerant of minor JPEG noise)
            if d <= 15.0 and chroma <= 9 and abs(lum - bg_lum) <= 13.0:
                is_neutral_bg[y][x] = True

            if is_glow_icon and flame_cx >= 0:
                # Smooth dark-amber glow envelope around the flame teardrop & above spout
                dx = x - flame_cx
                dy = y - flame_cy
                in_glow_zone = (abs(dx) <= 95 and -95 <= dy <= 55)
                # Keep the vertical charred wick stem directly under the flame tip solid
                is_wick_stem = (abs(dx) <= 5 and flame_max_y < y <= flame_max_y + 18)
                if in_glow_zone and not is_wick_stem:
                    # Smooth outer glow pixels sit strictly below the crisp flame rim
                    # (solid flame jumps sharply to r>=170, g>=105, b>=70).
                    if r < 145 and g < 98 and b < 52 and r >= g >= b and lum < 105.0:
                        is_glow_halo[y][x] = True

    # Step 2: Flood-fill exterior background (plus connected glow halo on diya) from edges
    bg_mask = [[False] * w for _ in range(h)]
    q: deque[Tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if (is_neutral_bg[y][x] or is_glow_halo[y][x]) and not bg_mask[y][x]:
                bg_mask[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if (is_neutral_bg[y][x] or is_glow_halo[y][x]) and not bg_mask[y][x]:
                bg_mask[y][x] = True
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and not bg_mask[ny][nx]:
                if is_neutral_bg[ny][nx] or is_glow_halo[ny][nx]:
                    bg_mask[ny][nx] = True
                    q.append((nx, ny))

    # Step 3: Detect large enclosed neutral-charcoal pockets (bowstring, kamandalu handle)
    # Require >= 24 connected strict flat charcoal pixels so dark outlines are untouched.
    visited = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if bg_mask[y][x] or visited[y][x]:
                continue
            r, g, b = px[x, y]
            chroma = max(r, g, b) - min(r, g, b)
            if dists[y][x] <= 11.5 and chroma <= 6:
                comp: List[Tuple[int, int]] = []
                pq: deque[Tuple[int, int]] = deque([(x, y)])
                visited[y][x] = True
                while pq:
                    px_, py_ = pq.popleft()
                    comp.append((px_, py_))
                    for nx, ny in ((px_ - 1, py_), (px_ + 1, py_), (px_, py_ - 1), (px_, py_ + 1)):
                        if 0 <= nx < w and 0 <= ny < h and not bg_mask[ny][nx] and not visited[ny][nx]:
                            rr, gg, bb = px[nx, ny]
                            ch = max(rr, gg, bb) - min(rr, gg, bb)
                            if dists[ny][nx] <= 13.5 and ch <= 7:
                                visited[ny][nx] = True
                                pq.append((nx, ny))
                if len(comp) >= 24:
                    for cx_, cy_ in comp:
                        bg_mask[cy_][cx_] = True

    # Step 4: Distance transform (BFS, up to 6 px) from bg_mask so only border
    # pixels are feathered/decontaminated; deep solid interior stays alpha=255.
    max_band = 6
    bg_prox = [[max_band + 1] * w for _ in range(h)]
    dq: deque[Tuple[int, int]] = deque()
    for y in range(h):
        for x in range(w):
            if bg_mask[y][x]:
                bg_prox[y][x] = 0
                dq.append((x, y))
    while dq:
        cx, cy = dq.popleft()
        nd = bg_prox[cy][cx] + 1
        if nd > max_band:
            continue
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h and bg_prox[ny][nx] > nd:
                bg_prox[ny][nx] = nd
                dq.append((nx, ny))

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if bg_mask[y][x]:
                # For diya soft flame halo, recover subtle pure warm golden light
                # fading smoothly to zero alpha — never a dark brown oval!
                if is_glow_icon and is_glow_halo[y][x]:
                    dr = max(0.0, r - bg[0])
                    dg = max(0.0, g - bg[1])
                    db = max(0.0, b - bg[2])
                    if dr >= 12.0:
                        # Subtle translucent amber aura (max ~45% alpha right at flame rim)
                        t = smoothstep(12.0, 96.0, dr)
                        a_glow = t * 0.42
                        # Warm luminous tint free of charcoal residue
                        opx[x, y] = (255, int(round(182 + 40 * t)), int(round(78 + 30 * t)), int(round(a_glow * 255.0)))
                    else:
                        opx[x, y] = (0, 0, 0, 0)
                else:
                    opx[x, y] = (0, 0, 0, 0)
                continue

            prox = bg_prox[y][x]
            d = dists[y][x]

            if prox <= 3:
                a = smoothstep(8.0, 42.0, d)
                if d < 18.0 and (max(r, g, b) - min(r, g, b)) <= 10:
                    a *= 0.35
                if prox >= 2 and d >= 34.0:
                    a = 1.0
                elif prox == 3 and d >= 28.0:
                    a = 1.0
            else:
                a = 1.0

            if a <= 0.015:
                opx[x, y] = (0, 0, 0, 0)
                continue

            if a < 0.999:
                denom = max(a, 0.12)
                fr = int(round(max(0.0, min(255.0, (r - (1.0 - a) * bg[0]) / denom))))
                fg = int(round(max(0.0, min(255.0, (g - (1.0 - a) * bg[1]) / denom))))
                fb = int(round(max(0.0, min(255.0, (b - (1.0 - a) * bg[2]) / denom))))
                opx[x, y] = (fr, fg, fb, int(round(max(0.0, min(255.0, a * 255.0)))))
            else:
                opx[x, y] = (r, g, b, 255)

    return out


def strip_isolated_specks(icon_rgba: Image.Image, min_pixels: int = 16) -> Image.Image:
    """Zero out tiny disconnected compression-noise specks without touching artwork."""
    w, h = icon_rgba.size
    px = icon_rgba.load()
    seen = [[False] * w for _ in range(h)]
    out = icon_rgba.copy()
    opx = out.load()

    for y in range(h):
        for x in range(w):
            if seen[y][x] or px[x, y][3] == 0:
                continue
            comp: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(x, y)])
            seen[y][x] = True
            while q:
                cx, cy = q.popleft()
                comp.append((cx, cy))
                for nx in range(max(0, cx - 1), min(w, cx + 2)):
                    for ny in range(max(0, cy - 1), min(h, cy + 2)):
                        if not seen[ny][nx] and px[nx, ny][3] > 0:
                            seen[ny][nx] = True
                            q.append((nx, ny))
            if len(comp) < min_pixels:
                for cx, cy in comp:
                    opx[cx, cy] = (0, 0, 0, 0)
    return out


def premultiply_resize_and_center(icon_rgba: Image.Image, canvas_size: int, padding: int) -> Image.Image:
    """Tight-crop on visible alpha, resize cleanly in premultiplied space, and center."""
    icon_rgba = strip_isolated_specks(icon_rgba, min_pixels=16)
    w, h = icon_rgba.size
    px = icon_rgba.load()

    # Find visible bbox (alpha >= 20 ignores sub-noise edge wisps while preserving soft diya glow)
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if px[x, y][3] >= 20:
                if x < min_x:
                    min_x = x
                if y < min_y:
                    min_y = y
                if x > max_x:
                    max_x = x
                if y > max_y:
                    max_y = y

    if max_x < min_x or max_y < min_y:
        raise RuntimeError("Extracted icon is empty (no visible foreground pixels).")

    # Keep 2px breathing margin around tight crop before scaling
    min_x = max(0, min_x - 2)
    min_y = max(0, min_y - 2)
    max_x = min(w - 1, max_x + 2)
    max_y = min(h - 1, max_y + 2)
    cropped = icon_rgba.crop((min_x, min_y, max_x + 1, max_y + 1))

    cw, ch = cropped.size
    target_box = canvas_size - 2 * padding
    scale = min(target_box / cw, target_box / ch)
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))

    # Premultiply RGB by alpha before LANCZOS so transparent pixels never bleed black edges
    prem = Image.new("RGBA", (cw, ch))
    cpx = cropped.load()
    ppx = prem.load()
    for y in range(ch):
        for x in range(cw):
            r, g, b, a = cpx[x, y]
            af = a / 255.0
            ppx[x, y] = (int(round(r * af)), int(round(g * af)), int(round(b * af)), a)

    resized_prem = prem.resize((nw, nh), Image.Resampling.LANCZOS)

    # Unpremultiply after resize
    resized = Image.new("RGBA", (nw, nh))
    rpx = resized_prem.load()
    upx = resized.load()
    for y in range(nh):
        for x in range(nw):
            r, g, b, a = rpx[x, y]
            if a == 0:
                upx[x, y] = (0, 0, 0, 0)
            else:
                af = a / 255.0
                upx[x, y] = (
                    min(255, int(round(r / af))),
                    min(255, int(round(g / af))),
                    min(255, int(round(b / af))),
                    a,
                )

    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    ox = (canvas_size - nw) // 2
    oy = (canvas_size - nh) // 2
    canvas.paste(resized, (ox, oy), mask=None)
    return canvas


def build_checkerboard_preview(icons: List[Tuple[str, Image.Image]], out_path: Path) -> None:
    """Composite all 9 RGBA icons over a light/mid checkerboard grid with labels."""
    cell_w, cell_h = 288, 308
    pad = 16
    cols, rows = 3, 3
    sheet_w = cols * cell_w + (cols + 1) * pad
    sheet_h = rows * cell_h + (rows + 1) * pad

    sheet = Image.new("RGBA", (sheet_w, sheet_h), (64, 62, 58, 255))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    tile = 16
    c_light = (224, 224, 224, 255)
    c_mid = (176, 176, 176, 255)

    for idx, (name, icon) in enumerate(icons):
        row = idx // cols
        col = idx % cols
        x0 = pad + col * (cell_w + pad)
        y0 = pad + row * (cell_h + pad)

        # Draw 256x256 checkerboard tile box inside cell
        bx = x0 + (cell_w - CANVAS_SIZE) // 2
        by = y0 + 12
        for ty in range(0, CANVAS_SIZE, tile):
            for tx in range(0, CANVAS_SIZE, tile):
                color = c_light if ((tx // tile) + (ty // tile)) % 2 == 0 else c_mid
                draw.rectangle(
                    [bx + tx, by + ty, bx + min(tx + tile, CANVAS_SIZE) - 1, by + min(ty + tile, CANVAS_SIZE) - 1],
                    fill=color,
                )
        draw.rectangle([bx - 1, by - 1, bx + CANVAS_SIZE, by + CANVAS_SIZE], outline=(40, 38, 35, 255), width=1)

        sheet.alpha_composite(icon, dest=(bx, by))

        label = f"icon_{name}.png"
        bbox = draw.textbbox((0, 0), label, font=font)
        tw = bbox[2] - bbox[0]
        tx = x0 + (cell_w - tw) // 2
        ty = by + CANVAS_SIZE + 10
        draw.text((tx, ty), label, fill=(240, 232, 214, 255), font=font)

    sheet.convert("RGB").save(out_path, format="PNG")


def icon_stats(icon: Image.Image) -> Tuple[float, float, int]:
    """Return (% transparent px, % opaque px, alpha min-edge-border sum)."""
    w, h = icon.size
    px = icon.load()
    total = w * h
    trans = 0
    opaque = 0
    border_alpha = 0
    for y in range(h):
        for x in range(w):
            a = px[x, y][3]
            if a == 0:
                trans += 1
            elif a == 255:
                opaque += 1
            if x == 0 or y == 0 or x == w - 1 or y == h - 1:
                border_alpha += a
    return (100.0 * trans / total, 100.0 * opaque / total, border_alpha)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[3]
    src_path = repo_root / "Ramayana" / "ArtSource" / "Concepts" / "concept_mobile_ui_icons.png"
    art_out = repo_root / "Ramayana" / "ArtSource" / "Textures" / "UI"
    ue_out = repo_root / "Ramayana" / "Content" / "UI" / "Icons"

    if not src_path.is_file():
        print(f"ERROR: Source sprite sheet not found: {src_path}", file=sys.stderr)
        return 1

    art_out.mkdir(parents=True, exist_ok=True)
    ue_out.mkdir(parents=True, exist_ok=True)

    im = Image.open(src_path).convert("RGB")
    bg = sample_sheet_bg(im)
    row_splits, col_splits = find_grid_splits(im, bg)
    print(f"Source: {src_path.name} {im.size}, sheet_bg={tuple(round(v, 1) for v in bg)}")
    print(f"Detected splits: rows={row_splits}, cols={col_splits}")

    preview_items: List[Tuple[str, Image.Image]] = []
    for idx, name in enumerate(ICON_NAMES):
        r = idx // 3
        c = idx % 3
        box = (col_splits[c], row_splits[r], col_splits[c + 1], row_splits[r + 1])
        cell = im.crop(box)
        rgba_raw = extract_rgba_cell(cell, is_glow_icon=(name == "diya_lamp"))
        icon_256 = premultiply_resize_and_center(rgba_raw, CANVAS_SIZE, SAFE_PADDING)

        filename = f"icon_{name}.png"
        art_file = art_out / filename
        ue_file = ue_out / filename
        icon_256.save(art_file, format="PNG")
        icon_256.save(ue_file, format="PNG")

        pct_trans, pct_opaque, border_a = icon_stats(icon_256)
        print(
            f"  OK {filename:20s} cell={box} mode={icon_256.mode} size={icon_256.size} "
            f"trans={pct_trans:5.1f}% opaque={pct_opaque:5.1f}% border_alpha={border_a} "
            f"bytes={art_file.stat().st_size}"
        )
        if border_a != 0:
            print(f"  WARN: {filename} has non-zero alpha on outer edge (sum={border_a})", file=sys.stderr)
        preview_items.append((name, icon_256))

    preview_path = art_out / "preview_icons_alpha.png"
    build_checkerboard_preview(preview_items, preview_path)
    print(f"Preview written: {preview_path} ({preview_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
