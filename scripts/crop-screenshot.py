#!/usr/bin/env python3
"""Crop a PNG: crop-screenshot.py src dest left top width height (pixels)."""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 7:
        sys.exit("usage: crop-screenshot.py src dest left top width height")
    src, dest, left, top, width, height = sys.argv[1:7]
    from PIL import Image

    box = (int(left), int(top), int(left) + int(width), int(top) + int(height))
    with Image.open(src) as im:
        im.crop(box).save(dest)
    Path(src).unlink(missing_ok=True)


if __name__ == "__main__":
    main()