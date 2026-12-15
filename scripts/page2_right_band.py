"""Shared page-2 right-column band (below Keztrip) for PNG cleanup and checks."""
from __future__ import annotations

import math
from typing import Sequence

PAGE_W = 612.0
PAGE_H = 792.0
# Right column; top just below last Keztrip bullet in the PDF (~255.7pt).
BAND_LEFT = 278.0
BAND_TOP = 258.0
BAND_WIDTH = PAGE_W - BAND_LEFT
BAND_HEIGHT = PAGE_H - BAND_TOP

# Yellow arc sampling (page coords, inside solid fill).
_ARC_SAMPLE_POINTS: Sequence[tuple[float, float]] = (
    (580.0, 680.0),
    (595.0, 710.0),
    (585.0, 735.0),
    (565.0, 655.0),
)

WHITE_MIN = 253
_GAP_FILL_MAX = 4


def sample_arc_yellow_rgb(pixels, width: int, height: int, zoom_x: float, zoom_y: float) -> tuple[int, int, int]:
    """Pick the brightest yellow RGB from the rendered page image."""
    best: tuple[int, int, int] | None = None
    best_score = -1.0
    for px, py in _ARC_SAMPLE_POINTS:
        x = min(width - 1, max(0, int(round(px * zoom_x))))
        y = min(height - 1, max(0, int(round(py * zoom_y))))
        r, g, b = pixels[x, y]
        if r < 180 or g < 160 or b > 200:
            continue
        score = (r + g) - b * 1.5
        if score > best_score:
            best_score = score
            best = (r, g, b)
    return best if best is not None else (251, 233, 131)


def _is_white(r: int, g: int, b: int) -> bool:
    return r >= WHITE_MIN and g >= WHITE_MIN and b >= WHITE_MIN


def _is_yellow_family(
    r: int,
    g: int,
    b: int,
    yellow: tuple[int, int, int],
    *,
    tol_yellow: float = 42.0,
    tol_blend: float = 24.0,
) -> bool:
    if _is_white(r, g, b):
        return False
    if max(r, g, b) < 150:
        return False
    yr, yg, yb = yellow
    dist_y = math.sqrt((r - yr) ** 2 + (g - yg) ** 2 + (b - yb) ** 2)
    if dist_y <= tol_yellow:
        return True
    dr, dg, db = yr - 255, yg - 255, yb - 255
    len2 = dr * dr + dg * dg + db * db
    if len2 <= 0:
        return False
    t = ((r - 255) * dr + (g - 255) * dg + (b - 255) * db) / len2
    t = max(0.0, min(1.0, t))
    pr = 255 + t * dr
    pg = 255 + t * dg
    pb = 255 + t * db
    dist_line = math.sqrt((r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2)
    return dist_line <= tol_blend


def pixel_allowed(
    r: int,
    g: int,
    b: int,
    yellow: tuple[int, int, int],
    *,
    tol_yellow: float = 42.0,
    tol_blend: float = 24.0,
) -> bool:
    """True if pixel is white, arc yellow, or anti-aliased white→yellow edge."""
    if _is_white(r, g, b):
        return True
    return _is_yellow_family(r, g, b, yellow, tol_yellow=tol_yellow, tol_blend=tol_blend)


def band_bounds(zoom_x: float, zoom_y: float, width: int, height: int) -> tuple[int, int, int, int]:
    x0 = max(0, int(round(BAND_LEFT * zoom_x)))
    y0 = max(0, int(round(BAND_TOP * zoom_y)))
    x1 = min(width, int(round((BAND_LEFT + BAND_WIDTH) * zoom_x)))
    y1 = min(height, int(round(PAGE_H * zoom_y)))
    return x0, y0, x1, y1


def build_arc_mask(reference_img, zoom_x: float, zoom_y: float, yellow: tuple[int, int, int]) -> list[bytearray]:
    """Mask of arc graphics from pristine full-PDF render (before band paste)."""
    pixels = reference_img.load()
    w, h = reference_img.size
    x0, y0, x1, y1 = band_bounds(zoom_x, zoom_y, w, h)
    rows = [bytearray(x1 - x0) for _ in range(y1 - y0)]
    for y in range(y0, y1):
        row = rows[y - y0]
        for x in range(x0, x1):
            r, g, b = pixels[x, y]
            row[x - x0] = 1 if _is_yellow_family(r, g, b, yellow) else 0
    return rows


def _yellow_family_at(pixels, x: int, y: int, yellow: tuple[int, int, int]) -> bool:
    r, g, b = pixels[x, y]
    return _is_yellow_family(r, g, b, yellow)


def repair_arc_gaps(
    img,
    arc_mask: list[bytearray],
    zoom_x: float,
    zoom_y: float,
    yellow: tuple[int, int, int],
) -> None:
    """Fill white gaps inside the arc mask (mask paint + sandwiched thin white runs)."""
    pixels = img.load()
    w, h = img.size
    x0, y0, x1, y1 = band_bounds(zoom_x, zoom_y, w, h)
    for y in range(y0, y1):
        row_m = arc_mask[y - y0]
        for x in range(x0, x1):
            if not row_m[x - x0]:
                continue
            r, g, b = pixels[x, y]
            if _is_white(r, g, b):
                pixels[x, y] = yellow

    for _ in range(_GAP_FILL_MAX):
        for y in range(y0 + 1, y1 - 1):
            for x in range(x0, x1):
                r, g, b = pixels[x, y]
                if not _is_white(r, g, b):
                    continue
                if _yellow_family_at(pixels, x, y - 1, yellow) and _yellow_family_at(
                    pixels, x, y + 1, yellow
                ):
                    pixels[x, y] = yellow


def color_key_right_band(
    img,
    zoom_x: float,
    zoom_y: float,
    *,
    reference_img=None,
) -> tuple[int, int, int]:
    """In-place: keep only white + yellow arc in the band; repair arc white gaps."""
    pixels = img.load()
    w, h = img.size
    yellow = sample_arc_yellow_rgb(pixels, w, h, zoom_x, zoom_y)
    x0, y0, x1, y1 = band_bounds(zoom_x, zoom_y, w, h)
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b = pixels[x, y]
            if not pixel_allowed(r, g, b, yellow):
                pixels[x, y] = (255, 255, 255)
    arc_mask = build_arc_mask(reference_img, zoom_x, zoom_y, yellow) if reference_img is not None else None
    if arc_mask is not None:
        repair_arc_gaps(img, arc_mask, zoom_x, zoom_y, yellow)
    return yellow


def band_pixel_violations(
    img,
    zoom_x: float,
    zoom_y: float,
    yellow: tuple[int, int, int] | None = None,
    *,
    reference_img=None,
    max_report: int = 8,
) -> list[str]:
    """Return human-readable violations for disallowed band pixels."""
    pixels = img.load()
    w, h = img.size
    if yellow is None:
        yellow = sample_arc_yellow_rgb(pixels, w, h, zoom_x, zoom_y)
    arc_mask = (
        build_arc_mask(reference_img, zoom_x, zoom_y, yellow) if reference_img is not None else None
    )
    x0, y0, x1, y1 = band_bounds(zoom_x, zoom_y, w, h)
    bad: list[str] = []
    count = 0
    for y in range(y0, y1):
        row_m = arc_mask[y - y0] if arc_mask is not None else None
        for x in range(x0, x1):
            r, g, b = pixels[x, y]
            if row_m is not None and row_m[x - x0] and _is_white(r, g, b):
                count += 1
                if len(bad) < max_report:
                    bad.append(
                        f"white on arc mask at page ({x / zoom_x:.1f}, {y / zoom_y:.1f})"
                    )
                continue
            if pixel_allowed(r, g, b, yellow):
                continue
            count += 1
            if len(bad) < max_report:
                bad.append(
                    f"page ({x / zoom_x:.1f}, {y / zoom_y:.1f}) rgb=({r},{g},{b})"
                )
    if count > len(bad):
        bad.append(f"... and {count - len(bad)} more bad pixels ({count} total)")
    return bad