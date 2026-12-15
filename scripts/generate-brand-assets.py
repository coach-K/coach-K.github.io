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


def _load_font(size: int):
    from PIL import ImageFont

    for path in (FONTS / "montserrat-latin-700.ttf", FONTS / "poppins-latin-700.woff2"):
        try:
            return ImageFont.truetype(str(path), size=size)
        except OSError:
            continue
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size=size)
    except OSError:
        return ImageFont.load_default()


def _draw_ko_icon(size: int) -> "Image.Image":
    from PIL import Image, ImageDraw

    im = Image.new("RGB", (size, size), TEAL)
    draw = ImageDraw.Draw(im)
  # yellow arc motif (bottom-right)
    r = int(size * 0.72)
    cx, cy = int(size * 1.08), int(size * 1.08)
    draw.pieslice((cx - r, cy - r, cx + r, cy + r), 200, 320, fill=YELLOW)
    inner = int(r * 0.62)
    draw.pieslice((cx - inner, cy - inner, cx + inner, cy + inner), 200, 320, fill=TEAL)

    font = _load_font(int(size * 0.38))
    text = "KO"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) // 2 - bbox[0]
    y = (size - th) // 2 - bbox[1] - int(size * 0.02)
    draw.text((x, y), text, fill=CORAL, font=font)
    return im


def write_favicons() -> None:
    from PIL import Image

    sizes = {16: _draw_ko_icon(16), 32: _draw_ko_icon(32), 48: _draw_ko_icon(48)}
    sizes[32].save(ASSETS / "favicon.ico", format="ICO", sizes=[(s, s) for s in (16, 32, 48)])
    sizes[32].save(ASSETS / "favicon-32.png")

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="KO">
  <rect width="64" height="64" fill="#{TEAL[0]:02x}{TEAL[1]:02x}{TEAL[2]:02x}"/>
  <path fill="#{YELLOW[0]:02x}{YELLOW[1]:02x}{YELLOW[2]:02x}" d="M64 64H18a46 46 0 0 1 46-46Z"/>
  <text x="32" y="38" text-anchor="middle" font-family="Poppins,Arial,sans-serif" font-size="24" font-weight="700" fill="#{CORAL[0]:02x}{CORAL[1]:02x}{CORAL[2]:02x}">KO</text>
</svg>'''
    (ASSETS / "favicon.svg").write_text(svg, encoding="utf-8")

    _draw_ko_icon(180).save(ASSETS / "apple-touch-icon.png", optimize=True)
    _draw_ko_icon(192).save(ASSETS / "icon-192.png", optimize=True)
    _draw_ko_icon(512).save(ASSETS / "icon-512.png", optimize=True)


def write_manifest() -> None:
    manifest = {
        "name": "Kehinde Ogunde — Senior Software Engineer",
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
    # teal left band
    draw.rectangle((0, 0, 420, h), fill=TEAL)
    # yellow arc
    r = 520
    draw.pieslice((w - r * 2 + 80, h - r, w + 180, h + r), 200, 290, fill=YELLOW)
    draw.pieslice((w - r + 200, h - r + 40, w + 60, h + r - 60), 200, 290, fill=WHITE)

    if HEADSHOT.is_file():
        photo = Image.open(HEADSHOT).convert("RGB")
        photo = ImageOps.fit(photo, (220, 220), method=Image.Resampling.LANCZOS)
        mask = Image.new("L", (220, 220), 0)
        mdraw = ImageDraw.Draw(mask)
        mdraw.ellipse((0, 0, 219, 219), fill=255)
        im.paste(photo, (100, (h - 220) // 2), mask=mask)

    title_font = _load_font(56)
    sub_font = _load_font(32)
    draw.text((360, 200), "Kehinde Ogunde", fill=CORAL, font=title_font)
    draw.text(
        (360, 280),
        "Senior Software Engineer",
        fill=DARK,
        font=sub_font,
    )
    draw.text(
        (360, 330),
        "Backend · NestJS · Node.js · TypeScript",
        fill=DARK,
        font=_load_font(26),
    )

    out = ASSETS / "og-image.png"
    im.save(out, optimize=True)
    (ROOT / "docs" / "screenshots" / "og-image.png").parent.mkdir(parents=True, exist_ok=True)
    im.save(ROOT / "docs" / "screenshots" / "og-image.png", optimize=True)
    print("Wrote", out)


def write_favicon_preview() -> None:
    from PIL import Image

    tiles = [_draw_ko_icon(s) for s in (16, 32, 180)]
    pad = 16
    row_h = max(t.height for t in tiles)
    row_w = sum(t.width for t in tiles) + pad * (len(tiles) + 1)
    preview = Image.new("RGB", (row_w, row_h + pad * 2), (245, 245, 245))
    x = pad
    for t in tiles:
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