#!/usr/bin/env python3
"""Place two PNGs side by side with a small gutter (for zoom comparison shots)."""
from __future__ import annotations

import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow required")

GUTTER = 24


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit("usage: stitch-side-by-side.py left.png right.png out.png")
    left_path, right_path, out_path = map(Path, sys.argv[1:4])
    left = Image.open(left_path).convert("RGB")
    right = Image.open(right_path).convert("RGB")
    h = max(left.height, right.height)
    out = Image.new("RGB", (left.width + GUTTER + right.width, h), (255, 255, 255))
    out.paste(left, (0, 0))
    out.paste(right, (left.width + GUTTER, 0))
    out.save(out_path)


if __name__ == "__main__":
    main()