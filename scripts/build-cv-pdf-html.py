#!/usr/bin/env python3
"""Regenerate assets/cv-pdf-html from assets/Kehinde-Ogunde-CV.pdf via pdf2htmlEX."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "assets/Kehinde-Ogunde-CV.pdf"
OUT = ROOT / "assets/cv-pdf-html"
APPIMAGE_BIN = Path("/tmp/pdf2htmlex/squashfs-root/usr/bin/pdf2htmlEX")
DATA_DIR = Path("/tmp/pdf2htmlex/squashfs-root/usr/local/share/pdf2htmlEX")
PAGE_H = 792.0

# Extra link hit areas (PDF has no annotation): page, left, bottom, right, top in pt, href
# pypdf Rect is [x1, y1, x2, y2] with origin bottom-left; we use same here.
EXTRA_LINKS = [
    # email
    (2, 105.021041, 485.753825, 258.466884, 501.178025, "mailto:kehindeogundeca23@gmail.com"),
    # website label
    (2, 117.389037, 526.253823, 250.224197, 541.678023, "https://kehindeogunde.com/"),
    # stack overflow (two-line block)
    (2, 74.193692, 566.753822, 258.539146, 595.678021, "https://stackoverflow.com/users/5438811/ogunde-kehinde"),
]


def pdf_rect_to_css(rect: tuple[float, float, float, float]) -> dict[str, str]:
    x1, y1, x2, y2 = rect
    return {
        "left": f"{x1:.4f}px",
        "top": f"{PAGE_H - y2:.4f}px",
        "width": f"{x2 - x1:.4f}px",
        "height": f"{y2 - y1:.4f}px",
    }


def overlay_markup(page: int) -> str:
    chunks = []
    for p, x1, y1, x2, y2, href in EXTRA_LINKS:
        if p != page:
            continue
        css = pdf_rect_to_css((x1, y1, x2, y2))
        style = ";".join(f"{k}:{v}" for k, v in css.items())
        chunks.append(f'<a class="cv-pdf-hit" href="{href}" style="{style}"></a>')
    if not chunks:
        return ""
    return '<div class="cv-pdf-hits" aria-hidden="true">' + "".join(chunks) + "</div>"


def run_pdf2html() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if not APPIMAGE_BIN.is_file():
        sys.exit(f"Missing pdf2htmlEX binary at {APPIMAGE_BIN}")
    cmd = [
        str(APPIMAGE_BIN),
        "--data-dir",
        str(DATA_DIR),
        "--zoom",
        "1.0",
        "--embed-css",
        "1",
        "--embed-font",
        "1",
        "--embed-image",
        "1",
        "--embed-javascript",
        "0",
        "--split-pages",
        "1",
        "--dest-dir",
        str(OUT),
        "--page-filename",
        "cv-page",
        str(PDF),
    ]
    subprocess.check_call(cmd, cwd=ROOT)


def extract_css(full_html: Path) -> str:
    text = full_html.read_text(encoding="utf-8")
    styles = re.findall(r"<style[^>]*>(.*?)</style>", text, flags=re.S)
    if not styles:
        sys.exit("No <style> blocks in pdf2htmlEX output")
    return "\n".join(styles)


def inject_hits(page_html: str, page_no: int) -> str:
    hits = overlay_markup(page_no)
    if not hits:
        return page_html
    return page_html.replace(
        '<div class="pc pc',
        hits + '<div class="pc pc',
        1,
    )


def main() -> None:
    run_pdf2html()
    full = OUT / "Kehinde-Ogunde-CV.html"
    css = extract_css(full)
    (OUT / "cv-pdf.css").write_text(css, encoding="utf-8")

    for page_no in (1, 2):
        src = OUT / f"cv-page{page_no}"
        if not src.is_file():
            sys.exit(f"Missing {src}")
        body = src.read_text(encoding="utf-8").strip()
        body = inject_hits(body, page_no)
        (OUT / f"embed-page{page_no}.html").write_text(body + "\n", encoding="utf-8")

    import importlib.util

    patch_path = Path(__file__).resolve().parent / "cv-education-content-patch.py"
    spec = importlib.util.spec_from_file_location("cv_education_content_patch", patch_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    mod.apply_all()

    for name in (
        "compatibility.min.js",
        "pdf2htmlEX.min.js",
        "Kehinde-Ogunde-CV.html",
        "cv-page1",
        "cv-page2",
    ):
        p = OUT / name
        if p.is_file():
            p.unlink()

    # Keep raw page fragments for debugging in repo? Omit large cv-page1/2 duplicates — embed only.
    print("Wrote", OUT / "cv-pdf.css", "and embed-page*.html")


if __name__ == "__main__":
    main()