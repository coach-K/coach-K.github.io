#!/usr/bin/env python3
"""Paint page-2 education band as synthetic white + fitted yellow annulus."""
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
    BAND_TOP,
    band_pixel_violations,
    check_seam,
    fit_yellow_geometry,
    paint_band,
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


def _paint_band_background(full_png: bytes, clear_png: bytes, zoom_x: float, zoom_y: float):
    try:
        from PIL import Image
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "Pillow"])
        from PIL import Image

    from io import BytesIO

    full = Image.open(BytesIO(full_png)).convert("RGB")
    clear = Image.open(BytesIO(clear_png)).convert("RGB")
    geom = fit_yellow_geometry(clear, zoom_x, zoom_y)
    before = full.copy()
    out = full.copy()
    paint_band(out, geom, zoom_x, zoom_y)
    seam_errs = check_seam(before, out, geom, zoom_x, zoom_y)
    if seam_errs:
        raise SystemExit("band seam check failed:\n  " + "\n  ".join(seam_errs))
    violations = band_pixel_violations(out, geom, zoom_x, zoom_y)
    if violations:
        raise SystemExit(
            "page-2 synthetic band pixel check failed:\n  " + "\n  ".join(violations)
        )
    buf = BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue(), geom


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
    out_png, geom = _paint_band_background(full_png, clear_png, zoom_x, zoom_y)

    b64 = base64.b64encode(out_png).decode("ascii")
    html = html[: m.start(1)] + b64 + html[m.end(1) :]
    EMBED.write_text(html, encoding="utf-8")
    print(
        f"Painted page-2 band (y>={BAND_TOP}) annulus "
        f"cx={geom.cx:.2f} cy={geom.cy:.2f} "
        f"r={geom.r_inner:.2f} R={geom.r_outer:.2f} yellow=rgb{geom.yellow}"
    )


if __name__ == "__main__":
    main()