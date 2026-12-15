#!/usr/bin/env python3
"""Crop Canva/PDF sidebar graphics for mobile (<768px) from Kehinde-Ogunde-CV.pdf."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
OUT = ROOT / "assets/mobile-cv"
PAGE_RENDER_WIDTH = 1836

# Crop boxes: (page, x0, y0, x1, y1) in PDF points; y0/y1 measured from top of page.
CROPS = {
    "hero-page1.png": (1, 0, 0, 262, 205),
    "panel-cap-page1.png": (1, 0, 202, 262, 285),
    "panel-cap-page2.png": (2, 0, 0, 262, 62),
}


def render_page(page: int, scale_to_x: int, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(
        [
            "pdftocairo",
            "-png",
            "-f",
            str(page),
            "-l",
            str(page),
            "-singlefile",
            "-scale-to-x",
            str(scale_to_x),
            str(PDF),
            str(dest.with_suffix("")),
        ],
        cwd=ROOT,
    )


def main() -> None:
    try:
        from PIL import Image
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
        from PIL import Image

    OUT.mkdir(parents=True, exist_ok=True)
    tmp = ROOT / ".tmp-mobile-cv-art"
    tmp.mkdir(exist_ok=True)
    for filename, (page, x0, y0, x1, y1) in CROPS.items():
        raster = tmp / f"page{page}"
        if not raster.with_suffix(".png").exists():
            render_page(page, PAGE_RENDER_WIDTH, raster)
        im = Image.open(raster.with_suffix(".png"))
        sx = im.width / 612.0
        sy = im.height / 792.0
        box = (int(x0 * sx), int(y0 * sy), int(x1 * sx), int(y1 * sy))
        im.crop(box).save(OUT / filename, optimize=True)
        print("Wrote", OUT / filename, box)


if __name__ == "__main__":
    main()