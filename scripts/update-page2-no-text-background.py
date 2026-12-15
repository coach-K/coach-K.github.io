#!/usr/bin/env python3
"""Composite page-2 .bi PNG and color-key the education band to white + yellow arc only."""
from __future__ import annotations

import base64
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMBED = ROOT / "assets/cv-pdf-html/embed-page2.html"
FULL_PDF = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
NO_TEXT_SCRIPT = ROOT / "scripts/build-no-text-cv-pdf.py"
NO_TEXT_PDF = ROOT / ".tmp-mobile-cv-art/Kehinde-Ogunde-CV-no-text.pdf"
PAGE_W = 612.0
PAGE_H = 792.0

sys.path.insert(0, str(ROOT / "scripts"))
from page2_right_band import (  # noqa: E402
    BAND_HEIGHT,
    BAND_LEFT,
    BAND_TOP,
    BAND_WIDTH,
    band_pixel_violations,
    color_key_right_band,
)

GRAPHICS_PATCHES = ((BAND_LEFT, BAND_TOP, BAND_WIDTH, BAND_HEIGHT),)


def _png_size(data: bytes) -> tuple[int, int]:
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _render_page(pdf_path: Path, zoom_x: float, zoom_y: float) -> bytes:
    try:
        import fitz
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pymupdf"])
        import fitz

    doc = fitz.open(pdf_path)
    page = doc[1]
    mat = fitz.Matrix(zoom_x, zoom_y)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    return pix.tobytes("png")


def _composite(full_png: bytes, clear_png: bytes, zoom_x: float, zoom_y: float) -> tuple[bytes, tuple[int, int, int]]:
    try:
        from PIL import Image
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "Pillow"])
        from PIL import Image

    from io import BytesIO

    full = Image.open(BytesIO(full_png)).convert("RGB")
    clear = Image.open(BytesIO(clear_png)).convert("RGB")
    if full.size != clear.size:
        clear = clear.resize(full.size, Image.Resampling.LANCZOS)
    arc_reference = full.copy()
    out = full.copy()
    for left, top, width, height in GRAPHICS_PATCHES:
        x0 = int(round(left * zoom_x))
        y0 = int(round(top * zoom_y))
        x1 = int(round((left + width) * zoom_x))
        y1 = int(round((top + height) * zoom_y))
        region = clear.crop((x0, y0, x1, y1))
        out.paste(region, (x0, y0))
    yellow = color_key_right_band(out, zoom_x, zoom_y, reference_img=arc_reference)
    violations = band_pixel_violations(
        out, zoom_x, zoom_y, yellow, reference_img=arc_reference
    )
    if violations:
        raise SystemExit(
            "page-2 band color-key left disallowed pixels:\n  " + "\n  ".join(violations)
        )
    buf = BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue(), yellow


def main() -> None:
    if not EMBED.is_file():
        sys.exit(f"Missing {EMBED}")
    subprocess.check_call([sys.executable, str(NO_TEXT_SCRIPT)], cwd=ROOT)

    html = EMBED.read_text(encoding="utf-8")
    m = re.search(
        r'<img\b[^>]*\bclass="bi[^"]*"[^>]*\bsrc="data:image/png;base64,([^"]+)"',
        html,
    )
    if not m:
        sys.exit("embed-page2: missing .bi base64 image")

    old_png = base64.b64decode(m.group(1))
    tw, th = _png_size(old_png)
    zoom_x, zoom_y = tw / PAGE_W, th / PAGE_H

    full_png = _render_page(FULL_PDF, zoom_x, zoom_y)
    clear_png = _render_page(NO_TEXT_PDF, zoom_x, zoom_y)
    out_png, yellow = _composite(full_png, clear_png, zoom_x, zoom_y)

    b64 = base64.b64encode(out_png).decode("ascii")
    html = html[: m.start(1)] + b64 + html[m.end(1) :]
    EMBED.write_text(html, encoding="utf-8")
    print(
        f"Composited page-2 .bi ({tw}x{th}), color-key band "
        f"y>={BAND_TOP} arc_yellow=rgb{yellow}"
    )


if __name__ == "__main__":
    main()