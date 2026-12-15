#!/usr/bin/env python3
"""Generate favicon set, web manifest, and OG image from CV palette."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
HEADSHOT = ASSETS / "headshot.jpg"

TEAL = (33, 205, 180)
CORAL = (236, 81, 54)
YELLOW = (251, 233, 131)
WHITE = (255, 255, 255)
DARK = (80, 89, 91)

POPPINS_BOLD = FONTS / "poppins-latin-700.woff2"
POPPINS_MED = FONTS / "poppins-latin-500.woff2"


def _load_font(path: Path, size: int):
    from PIL import ImageFont

    try:
        return ImageFont.truetype(str(path), size=size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size=size)


def _rounded_rect_mask(size: int, radius_frac: float = 0.22) -> "Image.Image":
    from PIL import Image, ImageDraw

    mask = Image.new("L", (size, size), 0)
    r = int(size * radius_frac)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=r, fill=255)
    return mask


def _draw_ko_simple(size: int, letter_fill=WHITE) -> "Image.Image":
    """Small-size favicon: teal rounded square + bold KO only."""
    from PIL import Image, ImageDraw

    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    base = Image.new("RGBA", (size, size), TEAL + (255,))
    mask = _rounded_rect_mask(size)
    im.paste(base, mask=mask)
    draw = ImageDraw.Draw(im)
    font = _load_font(POPPINS_BOLD, int(size * 0.42))
    text = "KO"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) // 2 - bbox[0]
    y = (size - th) // 2 - bbox[1] - max(0, size // 32)
    draw.text((x, y), text, fill=letter_fill + (255,), font=font)
    return im


def _draw_ko_with_arc(size: int) -> "Image.Image":
    """Large icons: KO on teal with yellow arc tucked in bottom-right behind letters."""
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (size, size), TEAL)
    draw = ImageDraw.Draw(im)
    r_outer = int(size * 0.78)
    cx, cy = int(size * 1.12), int(size * 1.12)
    draw.pieslice((cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), 205, 320, fill=YELLOW)
    r_inner = int(r_outer * 0.62)
    draw.pieslice((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), 205, 320, fill=TEAL)

    font = _load_font(POPPINS_BOLD, int(size * 0.34))
    text = "KO"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) // 2 - bbox[0]
    y = (size - th) // 2 - bbox[1] - int(size * 0.03)
    draw.text((x, y), text, fill=CORAL, font=font)
    return im


def write_favicons() -> None:
    from PIL import Image

    simple = {16: _draw_ko_simple(16), 32: _draw_ko_simple(32), 48: _draw_ko_simple(48)}
    simple[32].convert("RGB").save(ASSETS / "favicon-32.png")

    ico_images = [simple[s].convert("RGBA") for s in (16, 32, 48)]
    ico_images[2].save(
        ASSETS / "favicon.ico",
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48)],
        append_images=ico_images[:2],
    )

    teal_hex = f"#{TEAL[0]:02x}{TEAL[1]:02x}{TEAL[2]:02x}"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="KO">
  <rect width="64" height="64" rx="14" fill="{teal_hex}"/>
  <text x="32" y="40" text-anchor="middle" font-family="Poppins,Arial,sans-serif" font-size="26" font-weight="700" fill="#ffffff">KO</text>
</svg>'''
    (ASSETS / "favicon.svg").write_text(svg, encoding="utf-8")

    _draw_ko_with_arc(180).save(ASSETS / "apple-touch-icon.png", optimize=True)
    _draw_ko_with_arc(192).save(ASSETS / "icon-192.png", optimize=True)
    _draw_ko_with_arc(512).save(ASSETS / "icon-512.png", optimize=True)


def write_manifest() -> None:
    manifest = {
        "name": "Kehinde Ogunde — Software Engineer",
        "short_name": "K. Ogunde",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#21cdb4",
        "theme_color": "#21cdb4",
        "icons": [
            {"src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    (ASSETS / "site.webmanifest").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def write_og_image() -> None:
    from PIL import Image, ImageDraw, ImageOps

    w, h = 1200, 630
    im = Image.new("RGB", (w, h), WHITE)
    draw = ImageDraw.Draw(im)

    teal_w = 380
    draw.rectangle((0, 0, teal_w, h), fill=TEAL)

    if HEADSHOT.is_file():
        photo = Image.open(HEADSHOT).convert("RGB")
        photo = ImageOps.fit(photo, (240, 240), method=Image.Resampling.LANCZOS)
        mask = Image.new("L", (240, 240), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 239, 239), fill=255)
        im.paste(photo, (70, (h - 240) // 2), mask=mask)

    text_x = teal_w + 48
    max_text_w = w - text_x - 56
    title_font = _load_font(POPPINS_BOLD, 58)
    sub_font = _load_font(POPPINS_MED, 34)
    detail_line = "Backend · Full-stack · React · NestJS · Node.js · Java"
    detail_size = 26
    detail_font = _load_font(POPPINS_MED, detail_size)
    detail_bb = draw.textbbox((0, 0), detail_line, font=detail_font)
    while (detail_bb[2] - detail_bb[0]) > max_text_w and detail_size > 20:
        detail_size -= 1
        detail_font = _load_font(POPPINS_MED, detail_size)
        detail_bb = draw.textbbox((0, 0), detail_line, font=detail_font)

    draw.text((text_x, 210), "Kehinde Ogunde", fill=CORAL, font=title_font)
    draw.text((text_x, 290), "Software Engineer", fill=DARK, font=sub_font)
    draw.text((text_x, 348), detail_line, fill=DARK, font=detail_font)

    # Yellow quarter-ring bottom-right (kept clear of the longer skills line)
    cx, cy = w + 110, h + 100
    r_outer = 310
    draw.pieslice((cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), 198, 278, fill=YELLOW)
    r_inner = int(r_outer * 0.68)
    draw.pieslice((cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner), 198, 278, fill=WHITE)

    out = ASSETS / "og-image.png"
    im.save(out, optimize=True)
    shot = ROOT / "docs" / "screenshots" / "og-image.png"
    shot.parent.mkdir(parents=True, exist_ok=True)
    im.save(shot, optimize=True)
    print("Wrote", out)


def write_favicon_preview() -> None:
    from PIL import Image

    tiles = [
        _draw_ko_simple(16).convert("RGB"),
        _draw_ko_simple(32).convert("RGB"),
        _draw_ko_with_arc(180),
    ]
    pad = 16
    row_h = max(t.height for t in tiles)
    row_w = sum(t.width for t in tiles) + pad * (len(tiles) + 1)
    preview = Image.new("RGB", (row_w, row_h + pad * 2), (245, 245, 245))
    x = pad
    for t in tiles:
        if t.mode == "RGBA":
            preview.paste(t, (x, pad), t.split()[-1])
        else:
            preview.paste(t, (x, pad))
        x += t.width + pad
    out = ROOT / "docs" / "screenshots" / "favicon-preview.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    preview.save(out, optimize=True)
    print("Wrote", out)


def main() -> None:
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        import subprocess
        import sys

        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pillow"])
    write_favicons()
    write_manifest()
    write_og_image()
    write_favicon_preview()
    print("Brand assets generated.")


if __name__ == "__main__":
    main()