#!/usr/bin/env python3
"""Crop mobile CV graphics from a text-stripped PDF (uniform 216 DPI)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_PDF = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
OUT = ROOT / "assets/mobile-cv"
TMP = ROOT / ".tmp-mobile-cv-art"
NO_TEXT_PDF = TMP / "Kehinde-Ogunde-CV-no-text.pdf"
RENDER_DPI = 216
MOBILE_TEAL = (33, 205, 180)
CAP_TEAL_PAD_PT = 16

# Crop boxes: (page, x0, y0, x1, y1) in PDF points; y from top of page.
CROPS: dict[str, tuple[int, float, float, float, float]] = {
    "hero-page1.png": (1, 0, 0, 262, 206),
    # Full page width so mobile caps span edge to edge (612pt page).
    "panel-cap-page1.png": (1, 0, 198, 612, 312),
    "panel-cap-page2.png": (2, 0, 0, 612, 118),
}
CAP_IMAGES = frozenset({"panel-cap-page1.png", "panel-cap-page2.png"})
PAGE_WIDTH_PT = 612.0

PHOTO_CX_PT = 158.398438
PHOTO_CY_PT = 119.226562
PHOTO_R_PT = 77.0


def pt_to_px() -> float:
    return RENDER_DPI / 72.0


def ensure_no_text_pdf() -> Path:
    script = ROOT / "scripts/build-no-text-cv-pdf.py"
    if not NO_TEXT_PDF.is_file() or NO_TEXT_PDF.stat().st_mtime < SRC_PDF.stat().st_mtime:
        subprocess.check_call([sys.executable, str(script)], cwd=ROOT)
    return NO_TEXT_PDF


def render_page(pdf: Path, page: int, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    out = dest.with_suffix(".png") if dest.suffix else dest
    if not str(dest).endswith(".png"):
        out = Path(str(dest) + ".png")
    try:
        out_base = out.with_suffix("")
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
                str(pdf),
                str(out_base),
            ],
            cwd=ROOT,
        )
        return out_base.with_suffix(".png")
    except (FileNotFoundError, subprocess.CalledProcessError):
        try:
            import fitz
        except ImportError:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pymupdf"])
            import fitz

        doc = fitz.open(pdf)
        zoom = RENDER_DPI / 72.0
        pix = doc[page - 1].get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        pix.save(str(out))
        return out


def crop_box(page_box: tuple[int, float, float, float, float]) -> tuple[int, int, int, int]:
    _, x0, y0, x1, y1 = page_box
    scale = pt_to_px()
    return (
        int(round(x0 * scale)),
        int(round(y0 * scale)),
        int(round(x1 * scale)),
        int(round(y1 * scale)),
    )


def finish_panel_cap(im: "Image.Image", sidebar_pt: float = PAGE_WIDTH_PT) -> "Image.Image":
    import numpy as np
    from PIL import Image

    arr = np.asarray(im.convert("RGB"))
    h, w = arr.shape[:2]

    def is_fillable_lime_row(row: np.ndarray) -> bool:
        r, g, b = row[:, 0], row[:, 1], row[:, 2]
        lime = (g > 165) & (r < 210) & (b < 170)
        white = (r > 245) & (g > 245) & (b > 245)
        return lime.mean() > 0.45 and white.mean() < 0.08

    y = h - 1
    while y >= 0 and is_fillable_lime_row(arr[y]):
        arr[y] = MOBILE_TEAL
        y -= 1

    px_per_pt = w / sidebar_pt
    pad_px = max(2, int(round(CAP_TEAL_PAD_PT * px_per_pt)))
    pad = np.full((pad_px, w, 3), MOBILE_TEAL, dtype=np.uint8)
    return Image.fromarray(np.vstack([arr, pad]))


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


def cap_has_baked_heading(image_path: Path) -> bool:
    """Detect white label-like strokes in the lower cap (graphics-only caps should not)."""
    import numpy as np
    from PIL import Image

    im = Image.open(image_path)
    a = np.asarray(im.convert("RGB"))
    h, w = a.shape[:2]
    band = a[int(h * 0.52) : int(h * 0.78), int(w * 0.15) : int(w * 0.95)]
    r, g, b = band[..., 0], band[..., 1], band[..., 2]
    on_teal = (g > 150) & (r < 120)
    white = (r > 246) & (g > 246) & (b > 246)
    return float((white & on_teal).mean()) > 0.004


def main() -> None:
    try:
        from PIL import Image
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
        from PIL import Image

    pdf = ensure_no_text_pdf()
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(exist_ok=True)

    pages_needed = {box[0] for box in CROPS.values()}
    scale = pt_to_px()
    expect_w = int(round(612 * scale))
    expect_h = int(round(792 * scale))
    rasters: dict[int, Path] = {}
    for page in pages_needed:
        raster = TMP / f"page{page}-notext.png"
        if raster.is_file():
            with Image.open(raster) as probe:
                if probe.size != (expect_w, expect_h):
                    raster.unlink()
        if not raster.is_file():
            raster = render_page(pdf, page, raster.with_suffix(""))
        rasters[page] = raster

    dimensions: dict[str, list[int]] = {}
    for filename, page_box in CROPS.items():
        page = page_box[0]
        im = Image.open(rasters[page])
        cropped = im.crop(crop_box(page_box))
        if filename in CAP_IMAGES:
            cropped = finish_panel_cap(cropped)
        dest = OUT / filename
        cropped.save(dest, optimize=True)
        dimensions[filename] = [cropped.width, cropped.height]
        print("Wrote", dest, cropped.size)

        if filename in CAP_IMAGES and cap_has_baked_heading(dest):
            print(f"WARNING: baked heading detected in {filename}", file=sys.stderr)
            sys.exit(3)

    (OUT / "dimensions.json").write_text(json.dumps(dimensions, indent=2) + "\n", encoding="utf-8")

    hero = OUT / "hero-page1.png"
    ratio = measure_headshot_bbox_ratio(hero)
    print(f"headshot_bbox_ratio={ratio:.4f}")
    if not (0.98 <= ratio <= 1.02):
        print("WARNING: headshot bbox ratio outside 0.98–1.02", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()