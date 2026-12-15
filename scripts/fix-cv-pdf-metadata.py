#!/usr/bin/env python3
"""Set PDF document metadata without changing page content."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
TITLE = "Kehinde Ogunde - Software Engineer CV"
AUTHOR = "Kehinde Ogunde"


def main() -> None:
    import pikepdf

    with pikepdf.open(PDF, allow_overwriting_input=True) as pdf:
        with pdf.open_metadata() as meta:
            meta["dc:title"] = TITLE
            meta["pdf:Author"] = AUTHOR
        if pdf.docinfo is not None:
            pdf.docinfo["/Title"] = pikepdf.String(TITLE)
            pdf.docinfo["/Author"] = pikepdf.String(AUTHOR)
        pdf.save(PDF)
    print(f"Updated metadata: {PDF}")


if __name__ == "__main__":
    main()