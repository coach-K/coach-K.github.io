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
    if r >= 253 and g >= 253 and b >= 253:
        return True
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


def color_key_right_band(img, zoom_x: float, zoom_y: float) -> tuple[int, int, int]:
    """In-place: keep only white + yellow arc in the band; returns sampled yellow."""
    pixels = img.load()
    w, h = img.size
    yellow = sample_arc_yellow_rgb(pixels, w, h, zoom_x, zoom_y)
    x0 = int(round(BAND_LEFT * zoom_x))
    y0 = int(round(BAND_TOP * zoom_y))
    x1 = int(round((BAND_LEFT + BAND_WIDTH) * zoom_x))
    y1 = int(round(PAGE_H * zoom_y))
    for y in range(max(0, y0), min(h, y1)):
        for x in range(max(0, x0), min(w, x1)):
            r, g, b = pixels[x, y]
            if not pixel_allowed(r, g, b, yellow):
                pixels[x, y] = (255, 255, 255)
    return yellow


def band_pixel_violations(
    img,
    zoom_x: float,
    zoom_y: float,
    yellow: tuple[int, int, int] | None = None,
    *,
    max_report: int = 8,
) -> list[str]:
    """Return human-readable violations for pixels that are not white/yellow-blend."""
    pixels = img.load()
    w, h = img.size
    if yellow is None:
        yellow = sample_arc_yellow_rgb(pixels, w, h, zoom_x, zoom_y)
    x0 = int(round(BAND_LEFT * zoom_x))
    y0 = int(round(BAND_TOP * zoom_y))
    x1 = int(round((BAND_LEFT + BAND_WIDTH) * zoom_x))
    y1 = int(round(PAGE_H * zoom_y))
    bad: list[str] = []
    count = 0
    for y in range(max(0, y0), min(h, y1)):
        for x in range(max(0, x0), min(w, x1)):
            r, g, b = pixels[x, y]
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