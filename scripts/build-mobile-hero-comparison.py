#!/usr/bin/env python3
"""Side-by-side: PDF hero crop vs live mobile hero (same width)."""
from __future__ import annotations

import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    import subprocess

    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
    from PIL import Image, ImageDraw, ImageFont


def main() -> None:
    out_dir = Path(sys.argv[1])
    pdf_hero = Path(sys.argv[2])
    site_hero = out_dir / "mobile-hero-site-390.png"
    if not site_hero.is_file() or not pdf_hero.is_file():
        sys.exit(1)

    canva = Image.open(pdf_hero).convert("RGB")
    site = Image.open(site_hero).convert("RGB")
    target_w = min(site.width, 780)
    site = site.resize((target_w, int(site.height * target_w / site.width)), Image.Resampling.LANCZOS)
    canva = canva.resize((target_w, int(canva.height * target_w / canva.width)), Image.Resampling.LANCZOS)
    h = max(canva.height, site.height)
    pad = 24
    label_h = 36
    canvas = Image.new("RGB", (target_w * 2 + pad * 3, h + label_h + pad * 2), "#f5f5f5")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    draw.text((pad, pad), "Canva PDF (crop)", fill="#333", font=font)
    draw.text((target_w + pad * 2, pad), "Mobile site @390px", fill="#333", font=font)
    y0 = pad + label_h
    canvas.paste(canva, (pad, y0))
    canvas.paste(site, (target_w + pad * 2, y0))
    dest = out_dir / "mobile-hero-vs-canva.png"
    canvas.save(dest)
    print("Wrote", dest)


if __name__ == "__main__":
    main()