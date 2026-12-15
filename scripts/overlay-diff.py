#!/usr/bin/env python3
"""Build page crops and red-channel diffs vs PDF reference PNGs."""
from __future__ import annotations

import sys
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageEnhance
except ImportError:
    import subprocess

    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
    from PIL import Image, ImageChops, ImageEnhance

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/screenshots"
PAGE_W = 960  # matches min(96vw, 960px) at 1440 viewport


def crop_page(full: Image.Image, viewport: int, page_index: int, chrome_top: int = 36) -> Image.Image:
    scale = PAGE_W / 612
    page_h = int(round(792 * scale))
    gap = int(round(12 * scale))
    sx = (viewport - PAGE_W) // 2
    sy = chrome_top + page_index * (page_h + gap)
    return full.crop((sx, sy, sx + PAGE_W, sy + page_h))


def resize_ref(ref: Image.Image, target: tuple[int, int]) -> Image.Image:
    return ref.resize(target, Image.Resampling.LANCZOS)


def overlay_diff(site: Image.Image, ref: Image.Image, overlay_path: Path, diff_path: Path) -> None:
    ref = resize_ref(ref, site.size)
    overlay = Image.blend(ref.convert("RGBA"), site.convert("RGBA"), alpha=0.55)
    overlay.save(overlay_path)

    diff = ImageChops.difference(ref.convert("RGB"), site.convert("RGB"))
    diff = ImageEnhance.Contrast(diff).enhance(2.5)
    diff.save(diff_path)


def main() -> None:
    desktop = OUT / "portfolio-desktop-1440.png"
    if not desktop.exists():
        print("Missing", desktop, file=sys.stderr)
        sys.exit(1)
    full = Image.open(desktop)
    ref1_src = Path("/tmp/cv-ref-1.png")
    ref2_src = Path("/tmp/cv-ref-2.png")
    if ref1_src.exists():
        (OUT / "cv-ref-1.png").write_bytes(ref1_src.read_bytes())
    if ref2_src.exists():
        (OUT / "cv-ref-2.png").write_bytes(ref2_src.read_bytes())

    p1_path = OUT / "site-page1-crop-1440.png"
    p2_path = OUT / "site-page2-crop-1440.png"
    if not p1_path.exists():
        p1 = crop_page(full, 1440, 0)
        p1.save(p1_path)
    if not p2_path.exists():
        p2 = crop_page(full, 1440, 1)
        p2.save(p2_path)
    p1 = Image.open(p1_path)
    p2 = Image.open(p2_path)

    ref1 = OUT / "cv-ref-1.png"
    if ref1.exists():
        overlay_diff(p1, Image.open(ref1), OUT / "overlay-page1-1440.png", OUT / "diff-page1-1440.png")
    ref2 = OUT / "cv-ref-2.png"
    if ref2.exists():
        overlay_diff(p2, Image.open(ref2), OUT / "overlay-page2-1440.png", OUT / "diff-page2-1440.png")
    print("Overlays updated in", OUT)


if __name__ == "__main__":
    main()