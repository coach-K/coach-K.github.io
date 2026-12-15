"""Page-2 right-column band: synthetic white + yellow annulus (clipped to page)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

PAGE_W = 612.0
PAGE_H = 792.0
BAND_LEFT = 278.0
BAND_TOP = 258.0
BAND_WIDTH = PAGE_W - BAND_LEFT
BAND_HEIGHT = PAGE_H - BAND_TOP

SOLID_YELLOW = (251, 233, 131)
WHITE = (255, 255, 255)
_SUPER = 4
_AA_PX = 1.0  # allowed deviation from synthetic model in page px


@dataclass(frozen=True)
class YellowGeometry:
    cx: float
    cy: float
    r_inner: float
    r_outer: float
    yellow: tuple[int, int, int]
    strip_left: float | None = None
    strip_top: float | None = None

    def coverage(self, x_page: float, y_page: float) -> float:
        """Fraction of pixel covered by yellow (0=white, 1=solid yellow)."""
        acc = 0.0
        n = 0
        for sy in range(_SUPER):
            for sx in range(_SUPER):
                x = x_page + (sx + 0.5) / _SUPER
                y = y_page + (sy + 0.5) / _SUPER
                if not self._in_page(x, y):
                    continue
                n += 1
                if self._is_yellow_point(x, y):
                    acc += 1.0
        if n == 0:
            return 0.0
        return acc / n

    def _in_page(self, x: float, y: float) -> bool:
        return 0.0 <= x <= PAGE_W and 0.0 <= y <= PAGE_H

    def _in_strip(self, x: float, y: float) -> bool:
        if self.strip_left is None or self.strip_top is None:
            return False
        return x >= self.strip_left and y >= self.strip_top and x <= PAGE_W and y <= PAGE_H

    def _in_annulus(self, x: float, y: float) -> bool:
        d = math.hypot(x - self.cx, y - self.cy)
        return self.r_inner <= d <= self.r_outer

    def _is_yellow_point(self, x: float, y: float) -> bool:
        return self._in_annulus(x, y) or self._in_strip(x, y)

    def expected_rgb(self, x_page: float, y_page: float) -> tuple[int, int, int]:
        cov = self.coverage(x_page, y_page)
        yr, yg, yb = self.yellow
        if cov <= 0.0:
            return WHITE
        if cov >= 1.0:
            return self.yellow
        return (
            int(round(255 + (yr - 255) * cov)),
            int(round(255 + (yg - 255) * cov)),
            int(round(255 + (yb - 255) * cov)),
        )


def _is_solid_yellow(r: int, g: int, b: int, ref: tuple[int, int, int]) -> bool:
    return all(abs(c - ref[i]) < 10 for i, c in enumerate((r, g, b)))


def _yellow_segments_row(
    pixels, y_px: int, x0_px: int, x1_px: int, yellow: tuple[int, int, int]
) -> list[tuple[int, int]]:
    segs: list[tuple[int, int]] = []
    on = False
    s = x0_px
    for x in range(x0_px, x1_px):
        if _is_solid_yellow(*pixels[x, y_px], yellow):
            if not on:
                s = x
                on = True
        elif on:
            segs.append((s, x - 1))
            on = False
    if on:
        segs.append((s, x1_px - 1))
    return segs


def sample_solid_yellow(
    pixels, width: int, height: int, zoom_x: float, zoom_y: float
) -> tuple[int, int, int]:
    for px, py in ((600.0, 750.0), (605.0, 770.0), (590.0, 720.0)):
        x = min(width - 1, max(0, int(round(px * zoom_x))))
        y = min(height - 1, max(0, int(round(py * zoom_y))))
        r, g, b = pixels[x, y]
        if r > 200 and g > 180 and b < 180:
            return (r, g, b)
    return SOLID_YELLOW


def _fit_circle(points: Sequence[tuple[float, float]]) -> tuple[float, float, float]:
    if len(points) < 3:
        raise ValueError("need >= 3 points to fit circle")
    import numpy as np

    pts = np.array(points, dtype=float)
    a = np.column_stack([2 * pts[:, 0], 2 * pts[:, 1], np.ones(len(pts))])
    b = pts[:, 0] ** 2 + pts[:, 1] ** 2
    cx, cy, k = np.linalg.lstsq(a, b, rcond=None)[0]
    r = math.sqrt(max(k + cx * cx + cy * cy, 0.0))
    return float(cx), float(cy), float(r)


def fit_yellow_geometry(reference_img, zoom_x: float, zoom_y: float) -> YellowGeometry:
    """Fit annulus (+ optional right strip) from no-text graphics render."""
    pixels = reference_img.load()
    w, h = reference_img.size
    yellow = sample_solid_yellow(pixels, w, h, zoom_x, zoom_y)
    x0 = int(round(BAND_LEFT * zoom_x))
    x1 = w
    y0_px = int(round(510 * zoom_y))
    y1_px = h

    outer_pts: list[tuple[float, float]] = []
    inner_rs: list[tuple[float, float]] = []

    for y_px in range(y0_px, y1_px, max(1, int(round(4 * zoom_y)))):
        segs = _yellow_segments_row(pixels, y_px, x0, x1, yellow)
        if not segs:
            continue
        py = y_px / zoom_y
        seg = max(segs, key=lambda s: s[1] - s[0])
        lx_px, rx_px = seg
        lx = lx_px / zoom_x
        rx = rx_px / zoom_x
        outer_pts.append((lx, py))
        if rx < PAGE_W - 1.5:
            inner_rs.append((rx, py))

    cx, cy, _ = _fit_circle(outer_pts)
    # outer radius from left edge samples
    outer_rs = [math.hypot(x - cx, y - cy) for x, y in outer_pts]
    r_outer = float(sorted(outer_rs)[len(outer_rs) // 2])

    if inner_rs:
        inner_d = [math.hypot(x - cx, y - cy) for x, y in inner_rs]
        r_inner = float(min(inner_d))
    else:
        r_inner = r_outer * 0.45

    strip_left: float | None = None
    strip_top: float | None = None

    return YellowGeometry(
        cx=cx,
        cy=cy,
        r_inner=r_inner,
        r_outer=r_outer,
        yellow=yellow,
        strip_left=strip_left,
        strip_top=strip_top,
    )


def band_bounds_px(zoom_x: float, zoom_y: float, width: int, height: int) -> tuple[int, int, int, int]:
    x0 = max(0, int(round(BAND_LEFT * zoom_x)))
    y0 = max(0, int(round(BAND_TOP * zoom_y)))
    x1 = min(width, int(round(PAGE_W * zoom_x)))
    y1 = min(height, int(round(PAGE_H * zoom_y)))
    return x0, y0, x1, y1


def render_band_layer(
    geom: YellowGeometry, zoom_x: float, zoom_y: float
) -> "Image.Image":
    from PIL import Image

    x0, y0, x1, y1 = band_bounds_px(zoom_x, zoom_y, int(PAGE_W * zoom_x), int(PAGE_H * zoom_y))
    layer = Image.new("RGB", (x1 - x0, y1 - y0), WHITE)
    px = layer.load()
    for dy in range(y1 - y0):
        py = (y0 + dy) / zoom_y
        for dx in range(x1 - x0):
            pxi = x0 + dx
            px_page = pxi / zoom_x
            rgb = geom.expected_rgb(px_page, py)
            px[dx, dy] = rgb
    return layer


def paint_band(img, geom: YellowGeometry, zoom_x: float, zoom_y: float) -> None:
    layer = render_band_layer(geom, zoom_x, zoom_y)
    x0, y0, x1, y1 = band_bounds_px(zoom_x, zoom_y, img.size[0], img.size[1])
    img.paste(layer, (x0, y0))


def check_seam(full_before, painted, geom: YellowGeometry, zoom_x: float, zoom_y: float) -> list[str]:
    """Band top row should match the row above when the model is continuous there."""
    x0, y0, x1, _ = band_bounds_px(zoom_x, zoom_y, full_before.size[0], full_before.size[1])
    if y0 <= 0:
        return []
    bp = full_before.load()
    ap = painted.load()
    errs: list[str] = []
    step = max(1, int(round(zoom_x)))
    for x in range(x0, x1, step):
        px = x / zoom_x
        py_above = (y0 - 1) / zoom_y
        py_band = y0 / zoom_y
        exp_a = geom.expected_rgb(px, py_above)
        exp_b = geom.expected_rgb(px, py_band)
        if max(abs(exp_a[i] - exp_b[i]) for i in range(3)) > 2:
            continue
        r0, g0, b0 = bp[x, y0 - 1]
        r1, g1, b1 = ap[x, y0]
        if max(abs(r0 - r1), abs(g0 - g1), abs(b0 - b1)) > 3:
            errs.append(f"seam mismatch at page ({px:.1f}, {py_band:.1f})")
            if len(errs) >= 5:
                break
    return errs


def band_pixel_violations(
    img,
    geom: YellowGeometry,
    zoom_x: float,
    zoom_y: float,
    *,
    max_report: int = 8,
) -> list[str]:
    pixels = img.load()
    x0, y0, x1, y1 = band_bounds_px(zoom_x, zoom_y, img.size[0], img.size[1])
    tol = int(round(3 * _AA_PX * max(zoom_x, zoom_y) / min(zoom_x, zoom_y)))
    tol = max(tol, 3)
    bad: list[str] = []
    count = 0
    for y in range(y0, y1):
        py = y / zoom_y
        for x in range(x0, x1):
            px = x / zoom_x
            er, eg, eb = geom.expected_rgb(px, py)
            r, g, b = pixels[x, y]
            if max(abs(r - er), abs(g - eg), abs(b - eb)) <= tol:
                continue
            count += 1
            if len(bad) < max_report:
                bad.append(
                    f"page ({px:.1f}, {py:.1f}) got ({r},{g},{b}) expected ({er},{eg},{eb})"
                )
    if count > len(bad):
        bad.append(f"... and {count - len(bad)} more mismatches ({count} total)")
    return bad