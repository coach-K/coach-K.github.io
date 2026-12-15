#!/usr/bin/env python3
"""Build full-width mobile panel cap SVGs from no-text PDF geometry."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NO_TEXT_SCRIPT = ROOT / "scripts/build-no-text-cv-pdf.py"
NO_TEXT_PDF = ROOT / ".tmp-mobile-cv-art/Kehinde-Ogunde-CV-no-text.pdf"
OUT_DIR = ROOT / "assets/mobile-cv"

# Sampled from no-text PDF / site palette
YELLOW = "#fadd34"
GREEN = "#b3d86b"
TEAL = "#21cdb4"
WHITE = "#ffffff"

PAGE_WIDTH = 612.0

# Circumcircles aligned to no-text PDF art, extended to x=612 at cap bottom.
CAP_GEOMETRY: dict[str, dict[str, float]] = {
    "panel-cap-exec": {"cx": 398.5, "cy": 214.66, "r": 236.04, "left": 185.0},
    "panel-cap-ach": {"cx": 335.0, "cy": 322.17857142857144, "r": 344.7132811097788, "left": 58.0},
}


def ensure_no_text_pdf() -> Path:
    src = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
    if not NO_TEXT_PDF.is_file() or NO_TEXT_PDF.stat().st_mtime < src.stat().st_mtime:
        subprocess.check_call([sys.executable, str(NO_TEXT_SCRIPT)], cwd=ROOT)
    return NO_TEXT_PDF


def render_cap(page_index: int, y0: float, y1: float):
    import fitz
    import numpy as np

    page = fitz.open(ensure_no_text_pdf())[page_index]
    clip = fitz.Rect(0, y0, PAGE_WIDTH, y1)
    pix = page.get_pixmap(matrix=fitz.Matrix(1, 1), clip=clip)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
    return arr.astype(float)


def masks_from_render(arr):
    import numpy as np

    Y = np.array([251.0, 233.0, 131.0])
    G = np.array([179.0, 216.0, 107.0])
    T = np.array([33.0, 205.0, 180.0])
    yellow = np.linalg.norm(arr - Y, axis=-1) < 45
    green = np.linalg.norm(arr - G, axis=-1) < 40
    teal = np.linalg.norm(arr - T, axis=-1) < 55
    white = arr.min(axis=-1) > 250
    return yellow, green, teal, white


def mask_to_path(mask, simplify: float = 1.8, min_area: float = 80.0) -> str:
    import cv2
    import numpy as np

    m = (mask.astype(np.uint8) * 255)
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return ""
    parts: list[str] = []
    for cnt in contours:
        if cv2.contourArea(cnt) < min_area:
            continue
        approx = cv2.approxPolyDP(cnt, simplify, True)
        pts = [(float(p[0][0]), float(p[0][1])) for p in approx]
        if len(pts) < 3:
            continue
        segs = [f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"]
        for x, y in pts[1:]:
            segs.append(f"L {x:.2f} {y:.2f}")
        segs.append("Z")
        parts.append(" ".join(segs))
    return " ".join(parts)


def build_cap_svg(page_index: int, y0: float, y1: float, svg_id: str) -> str:
    import numpy as np

    arr = render_cap(page_index, y0, y1)
    h, w = arr.shape[:2]
    yellow, green, teal, _white = masks_from_render(arr)
    geom = CAP_GEOMETRY[svg_id]
    cx, cy, radius, left_bottom = geom["cx"], geom["cy"], geom["r"], geom["left"]
    yy, xx = np.mgrid[0:h, 0:w]
    circle = ((xx - cx) ** 2 + (yy - cy) ** 2) <= radius * radius
    teal_draw = teal | (circle & (xx >= left_bottom - 2))
    green_draw = green | (yellow & teal_draw)
    yellow_draw = yellow & ~teal_draw

    yellow_path = mask_to_path(yellow_draw)
    green_path = mask_to_path(green_draw)
    # Teal as circle (clipped) for smooth right edge
    clip_id = f"{svg_id}-clip"
    return f'''<svg class="cv-mobile-panel-cap" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="100%" height="auto" preserveAspectRatio="xMidYMax meet" aria-hidden="true" focusable="false">
  <defs>
    <clipPath id="{clip_id}">
      <rect width="{w}" height="{h}"/>
    </clipPath>
  </defs>
  <rect width="{w}" height="{h}" fill="{WHITE}"/>
  <path fill="{YELLOW}" d="{yellow_path}"/>
  <path fill="{GREEN}" d="{green_path}"/>
  <circle cx="{cx:.3f}" cy="{cy:.3f}" r="{radius:.3f}" fill="{TEAL}" clip-path="url(#{clip_id})"/>
</svg>'''


def patch_index(exec_svg: str, ach_svg: str) -> None:
    index = ROOT / "index.html"
    text = index.read_text(encoding="utf-8")
    start_exec = '          <!-- cv-mobile-panel-cap-exec -->\n'
    end_exec = '          <!-- /cv-mobile-panel-cap-exec -->\n'
    start_ach = '          <!-- cv-mobile-panel-cap-ach -->\n'
    end_ach = '          <!-- /cv-mobile-panel-cap-ach -->\n'

    def replace_block(src: str, start: str, end: str, inner: str) -> str:
        i0 = src.find(start)
        i1 = src.find(end)
        if i0 == -1 or i1 == -1:
            raise SystemExit(f"Missing markers {start.strip()}")
        return src[: i0 + len(start)] + inner + src[i1:]

    # indent svg lines
    exec_block = "\n".join("          " + line if line else line for line in exec_svg.splitlines()) + "\n"
    ach_block = "\n".join("          " + line if line else line for line in ach_svg.splitlines()) + "\n"

    out = text
    if start_exec in out:
        out = replace_block(out, start_exec, end_exec, exec_block)
    else:
        out = out.replace(
            '          <img class="cv-mobile-panel-cap" src="assets/mobile-cv/panel-cap-page1.png" alt="" decoding="async" aria-hidden="true">',
            start_exec + exec_block + end_exec,
            1,
        )
    if start_ach in out:
        out = replace_block(out, start_ach, end_ach, ach_block)
    else:
        out = out.replace(
            '          <img class="cv-mobile-panel-cap" src="assets/mobile-cv/panel-cap-page2.png" alt="" decoding="async" aria-hidden="true">',
            start_ach + ach_block + end_ach.rstrip("\n"),
            1,
        )
    index.write_text(out, encoding="utf-8")


def main() -> None:
    try:
        import fitz  # noqa: F401
        import cv2  # noqa: F401
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pymupdf", "opencv-python-headless"])

    exec_svg = build_cap_svg(0, 198, 312, "panel-cap-exec")
    ach_svg = build_cap_svg(1, 0, 118, "panel-cap-ach")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "panel-cap-exec.svg").write_text(exec_svg, encoding="utf-8")
    (OUT_DIR / "panel-cap-ach.svg").write_text(ach_svg, encoding="utf-8")
    patch_index(exec_svg, ach_svg)
    print("Wrote panel cap SVGs and patched index.html")


if __name__ == "__main__":
    main()