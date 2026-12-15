#!/usr/bin/env python3
"""Side-by-side: PDF hero crop (uniform DPI) vs live mobile hero at 390px."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / ".tmp-mobile-cv-art/Kehinde-Ogunde-CV-no-text.pdf"
SRC_PDF = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
RENDER_DPI = 216
HERO_BOX_PT = (0, 0, 262, 206)


def pt_to_px() -> float:
    return RENDER_DPI / 72.0


def pdf_path() -> Path:
    if not PDF.is_file():
        subprocess.check_call([sys.executable, str(ROOT / "scripts/build-no-text-cv-pdf.py")], cwd=ROOT)
    return PDF if PDF.is_file() else SRC_PDF


def pdf_hero_crop() -> "Image.Image":
    try:
        from PIL import Image
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
        from PIL import Image

    tmp = ROOT / ".tmp-mobile-cv-art"
    tmp.mkdir(exist_ok=True)
    base = tmp / "compare-p1"
    png = tmp / "compare-p1.png"
    if not png.is_file():
        subprocess.check_call(
            [
                "pdftocairo",
                "-png",
                "-f",
                "1",
                "-l",
                "1",
                "-singlefile",
                "-r",
                str(RENDER_DPI),
                str(pdf_path()),
                str(base),
            ],
            cwd=ROOT,
        )
    x0, y0, x1, y1 = HERO_BOX_PT
    s = pt_to_px()
    box = (int(round(x0 * s)), int(round(y0 * s)), int(round(x1 * s)), int(round(y1 * s)))
    return Image.open(png).convert("RGB").crop(box)


def main() -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
        from PIL import Image, ImageDraw, ImageFont

    out_dir = Path(sys.argv[1])
    site_hero = out_dir / "mobile-hero-site-390.png"
    if not site_hero.is_file():
        sys.exit(1)

    canva = pdf_hero_crop()
    site = Image.open(site_hero).convert("RGB")
    target_w = min(site.width, canva.width)
    site = site.resize((target_w, int(site.height * target_w / site.width)), Image.Resampling.LANCZOS)
    canva = canva.resize((target_w, int(canva.height * target_w / canva.width)), Image.Resampling.LANCZOS)
    h = max(canva.height, site.height)
    pad = 24
    label_h = 36
    canvas = Image.new("RGB", (target_w * 2 + pad * 3, h + label_h + pad * 2), "#f5f5f5")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    draw.text((pad, pad), f"Canva PDF ({RENDER_DPI} DPI crop)", fill="#333", font=font)
    draw.text((target_w + pad * 2, pad), "Mobile site @390px", fill="#333", font=font)
    y0 = pad + label_h
    canvas.paste(canva, (pad, y0))
    canvas.paste(site, (target_w + pad * 2, y0))
    dest = out_dir / "mobile-hero-vs-canva.png"
    canvas.save(dest)
    print("Wrote", dest)


if __name__ == "__main__":
    main()