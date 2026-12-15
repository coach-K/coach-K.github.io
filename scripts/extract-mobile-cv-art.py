#!/usr/bin/env python3
"""Crop Canva/PDF sidebar graphics for mobile (<768px) from Kehinde-Ogunde-CV.pdf."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
OUT = ROOT / "assets/mobile-cv"
TMP = ROOT / ".tmp-mobile-cv-art"
RENDER_DPI = 216

# Crop boxes: (page, x0, y0, x1, y1) in PDF points; y from top of page.
CROPS = {
    "hero-page1.png": (1, 0, 0, 262, 218),
    "panel-cap-page1.png": (1, 0, 208, 262, 328),
    "panel-cap-page2.png": (2, 0, 0, 262, 70),
}


def pt_to_px() -> float:
    return RENDER_DPI / 72.0


def render_page(page: int, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    out_base = dest.with_suffix("")
    subprocess.check_call(
        [
            "pdftocairo",
            "-png",
            "-f",
            str(page),
            "-l",
            str(page),
            "-singlefile",
            "-r",
            str(RENDER_DPI),
            str(PDF),
            str(out_base),
        ],
        cwd=ROOT,
    )
    return out_base.with_suffix(".png")


def crop_box(page_box: tuple[int, float, float, float, float]) -> tuple[int, int, int, int]:
    _, x0, y0, x1, y1 = page_box
    scale = pt_to_px()
    return (
        int(round(x0 * scale)),
        int(round(y0 * scale)),
        int(round(x1 * scale)),
        int(round(y1 * scale)),
    )


# Headshot circle in PDF points (from assets/cv-page1-deco.svg clip paths).
PHOTO_CX_PT = 158.398438
PHOTO_CY_PT = 119.226562
PHOTO_R_PT = 77.0


def measure_headshot_bbox_ratio(image_path: Path) -> float:
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow", "numpy"])
        import numpy as np
        from PIL import Image

    scale = pt_to_px()
    cx = PHOTO_CX_PT * scale
    cy = PHOTO_CY_PT * scale
    r = PHOTO_R_PT * scale

    im = Image.open(image_path).convert("RGB")
    a = np.asarray(im)
    h, w = a.shape[:2]
    yy, xx = np.ogrid[:h, :w]
    annulus = ((xx - cx) ** 2 + (yy - cy) ** 2 <= (r * 0.92) ** 2) & (
        (xx - cx) ** 2 + (yy - cy) ** 2 >= (r * 0.55) ** 2
    )
    rch, gch, bch = a[..., 0], a[..., 1], a[..., 2]
    coral = (rch > 200) & (gch < 130) & (bch < 110)
    yellow = (rch > 220) & (gch > 210) & (bch < 180)
    white = (rch > 245) & (gch > 245) & (bch > 245)
    photo = annulus & (~coral) & (~yellow) & (~white)
    ys, xs = np.where(photo)
    if len(xs) < 80:
        return float("nan")
    bw = int(xs.max()) - int(xs.min()) + 1
    bh = int(ys.max()) - int(ys.min()) + 1
    return bw / bh


def main() -> None:
    try:
        from PIL import Image
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
        from PIL import Image

    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(exist_ok=True)
    pages_needed = {box[0] for box in CROPS.values()}
    rasters: dict[int, Path] = {}
    scale = pt_to_px()
    expect_w = int(round(612 * scale))
    expect_h = int(round(792 * scale))
    for page in pages_needed:
        raster = TMP / f"page{page}.png"
        if raster.is_file():
            from PIL import Image

            with Image.open(raster) as probe:
                if probe.size != (expect_w, expect_h):
                    raster.unlink()
        if not raster.is_file():
            raster = render_page(page, raster.with_suffix(""))
        rasters[page] = raster

    meta: dict[str, tuple[int, int]] = {}
    for filename, page_box in CROPS.items():
        page = page_box[0]
        im = Image.open(rasters[page])
        box = crop_box(page_box)
        cropped = im.crop(box)
        dest = OUT / filename
        cropped.save(dest, optimize=True)
        meta[filename] = cropped.size
        print("Wrote", dest, box, cropped.size)

    hero = OUT / "hero-page1.png"
    ratio = measure_headshot_bbox_ratio(hero)
    print(f"headshot_bbox_ratio={ratio:.4f}")
    if not (0.98 <= ratio <= 1.02):
        print("WARNING: headshot bbox ratio outside 0.98–1.02", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()