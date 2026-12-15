#!/usr/bin/env python3
"""Splice embed-page*.html into index.html between markers."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
PDF_HTML = ROOT / "assets/cv-pdf-html"


def embed(page: int) -> str:
    path = PDF_HTML / f"embed-page{page}.html"
    if not path.is_file():
        sys.exit(f"Run scripts/build-cv-pdf-html.py first — missing {path}")
    return path.read_text(encoding="utf-8").strip()


def main() -> None:
    text = INDEX.read_text(encoding="utf-8")
    for page in (1, 2):
        marker = f"<!-- cv-pdf-embed-page{page} -->"
        end = f"<!-- /cv-pdf-embed-page{page} -->"
        pattern = re.compile(
            re.escape(marker) + r".*?" + re.escape(end),
            flags=re.S,
        )
        replacement = marker + "\n" + embed(page) + "\n          " + end
        if not pattern.search(text):
            sys.exit(f"Markers not found for page {page}")
        text = pattern.sub(replacement, text)
    INDEX.write_text(text, encoding="utf-8")
    print("Updated", INDEX)


if __name__ == "__main__":
    main()