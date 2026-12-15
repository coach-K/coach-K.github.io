#!/usr/bin/env python3
"""Composite page-2 .bi PNG: keep full-PDF text except patched education/volunteer bands."""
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

# Strip baked text + stray rules in the patched band; keep SCHOOLS heading in PNG above y≈305.
GRAPHICS_PATCHES = ((278.0, 305.0, 334.0, 487.0),)

# pdf2htmlEX no-text pass drops BT..ET only; vector bullets/rules stay in both renders.
# Paint these out after composite (page coords, top-origin).
LEGACY_ERASE_RECTS = (
    (273.0, 408.0, 30.0, 310.0),  # left-gutter bullet glyphs (volunteer / NestJS)
    (275.0, 558.0, 276.0, 14.0),  # teal divider above legacy volunteer block
    (275.0, 706.0, 288.0, 9.0),  # grey rule fragment above page foot / arc
)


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


def _composite(full_png: bytes, clear_png: bytes, zoom_x: float, zoom_y: float) -> bytes:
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
    out = full.copy()
    for left, top, width, height in GRAPHICS_PATCHES:
        x0 = int(round(left * zoom_x))
        y0 = int(round(top * zoom_y))
        x1 = int(round((left + width) * zoom_x))
        y1 = int(round((top + height) * zoom_y))
        region = clear.crop((x0, y0, x1, y1))
        out.paste(region, (x0, y0))
    for left, top, width, height in LEGACY_ERASE_RECTS:
        x0 = int(round(left * zoom_x))
        y0 = int(round(top * zoom_y))
        x1 = int(round((left + width) * zoom_x))
        y1 = int(round((top + height) * zoom_y))
        from PIL import ImageDraw

        ImageDraw.Draw(out).rectangle((x0, y0, x1, y1), fill=(255, 255, 255))

    buf = BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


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
    out_png = _composite(full_png, clear_png, zoom_x, zoom_y)

    b64 = base64.b64encode(out_png).decode("ascii")
    html = html[: m.start(1)] + b64 + html[m.end(1) :]
    EMBED.write_text(html, encoding="utf-8")
    print(f"Composited page-2 .bi ({tw}x{th}), {len(GRAPHICS_PATCHES)} graphics-only patches")


if __name__ == "__main__":
    main()