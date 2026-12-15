#!/usr/bin/env python3
"""Ensure page-2 .bi background in the education band is only white/yellow arc."""
from __future__ import annotations

import base64
import re
import sys
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMBED = ROOT / "assets/cv-pdf-html/embed-page2.html"
PAGE_W = 612.0
PAGE_H = 792.0

sys.path.insert(0, str(ROOT / "scripts"))
from page2_right_band import band_pixel_violations  # noqa: E402


def main() -> None:
    if not EMBED.is_file():
        sys.exit(f"Missing {EMBED}")
    html = EMBED.read_text(encoding="utf-8")
    m = re.search(
        r'<img\b[^>]*\bclass="bi[^"]*"[^>]*\bsrc="data:image/png;base64,([^"]+)"',
        html,
    )
    if not m:
        sys.exit("embed-page2: missing .bi base64 image")
    try:
        from PIL import Image
    except ImportError:
        import subprocess

        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "Pillow"])
        from PIL import Image

    raw = base64.b64decode(m.group(1))
    tw = int.from_bytes(raw[16:20], "big")
    th = int.from_bytes(raw[20:24], "big")
    zoom_x, zoom_y = tw / PAGE_W, th / PAGE_H
    img = Image.open(BytesIO(raw)).convert("RGB")
    violations = band_pixel_violations(img, zoom_x, zoom_y)
    if violations:
        print("FAIL: page-2 band has non-white / non-yellow pixels:")
        for v in violations:
            print(" ", v)
        sys.exit(1)
    print(f"PASS: page-2 band pixels (y>={258}, x>={278}) are white or yellow-blend only")


if __name__ == "__main__":
    main()