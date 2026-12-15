#!/usr/bin/env python3
"""Build a graphics-only copy of the CV PDF (strip BT..ET from all streams)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
OUT = ROOT / ".tmp-mobile-cv-art/Kehinde-Ogunde-CV-no-text.pdf"


def strip_text_from_stream(data: bytes) -> bytes:
    out: list[bytes] = []
    i = 0
    while i < len(data):
        bt = data.find(b"BT", i)
        if bt == -1:
            out.append(data[i:])
            break
        out.append(data[i:bt])
        et = data.find(b"ET", bt + 2)
        if et == -1:
            break
        i = et + 2
    return b"".join(out)


def main() -> None:
    try:
        import pikepdf
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "pikepdf"])
        import pikepdf

    changed = 0
    with pikepdf.open(SRC) as pdf:
        for obj in pdf.objects:
            if not isinstance(obj, pikepdf.Stream):
                continue
            try:
                raw = obj.read_bytes()
            except Exception:
                continue
            if b"BT" not in raw:
                continue
            cleaned = strip_text_from_stream(raw)
            if cleaned != raw:
                obj.write(cleaned)
                changed += 1
        OUT.parent.mkdir(parents=True, exist_ok=True)
        pdf.save(OUT)
    print(f"Wrote {OUT} (stripped {changed} streams)")


if __name__ == "__main__":
    main()