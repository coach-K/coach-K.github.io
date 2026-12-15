"""Post-process pdf2htmlEX page-2 embed: education split + volunteer shift.

Applied from build-cv-pdf-html.py so regeneration keeps owner content changes.
Desktop background PNG still shows the Canva PDF; covers hide replaced lines and
HTML text overlays match pdf2htmlEX classes (coral fc0 headings, teal fc2 roles).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/cv-pdf-html"
EMBED_PAGE2 = OUT / "embed-page2.html"
CSS_PATH = OUT / "cv-pdf.css"

PAGE_H = 792.0
# Volunteer block shift to clear extended fellowship bullets (PDF pt, top-origin).
VOL_BLOCK_SHIFT = 42.0


def _bottom(y_max: float) -> float:
    return PAGE_H - y_max


def _cover(left: float, top: float, w: float, h: float) -> str:
    return (
        f'<div class="cv-edu-cover" aria-hidden="true" style="left:{left:.2f}px;top:{top:.2f}px;'
        f'width:{w:.2f}px;height:{h:.2f}px"></div>'
    )


def _line(
    y_top: float,
    line_h: float,
    y_class: str,
    classes: str,
    text: str,
    *,
    x_class: str = "x1",
) -> tuple[str, str]:
    y_max = y_top + line_h
    css = f".{y_class}{{bottom:{_bottom(y_max):.4f}px;}}\n"
    return (
        css,
        f'<div class="t m0 {x_class} hd {y_class} {classes} sc0 ls0 ws0">'
        f"{text}</div>",
    )


def education_css_and_markup() -> tuple[str, str]:
    """Return (append_css, inner_html) for #pf2 .cv-edu-patch."""
    css_chunks: list[str] = []
    html_chunks: list[str] = []

    # Hide baked-in PDF text we replace (right column).
    # Old Andela title lines in the baked PNG (keep "SCHOOLS ATTENDED" heading).
    html_chunks.append(_cover(288.0, 312.0, 312.0, 46.0))
    # Old Andela bullets in the PNG only (HTML overlays sit lower).
    html_chunks.append(_cover(288.0, 355.0, 312.0, 58.0))
    # Volunteer + NestJS title in PNG; NestJS body lines stay as HTML overlays.
    html_chunks.append(_cover(288.0, 505.0, 312.0, 188.0))

    # Schools + fellowship (positions from Canva PDF, page 2).
    rows: list[tuple[float, float, str, str, str]] = [
        (317.0, 18.5, "y_edu_map", "ff2 fs3 fc2", "MOSHOOD ABIOLA POLYTECHNIC"),
        (336.6, 18.5, "y_edu_cs", "ff5 fs2 fc1", "Computer Science | 2011 - 2013"),
        (356.0, 24.7, "y_edu_iff", "ff1 fs1 fc0", "INSTITUTIONS AND FELLOWSHIP"),
        (378.0, 21.6, "y_edu_af", "ff2 fs3 fc2", "ANDELA FELLOW"),
        (398.0, 18.5, "y_edu_se", "ff5 fs2 fc1", "Software Engineering | 2015 - 2020"),
    ]
    for y_top, lh, ycls, cl, txt in rows:
        c, h = _line(y_top, lh, ycls, cl, txt)
        css_chunks.append(c)
        html_chunks.append(h)

    andela_bullets = [
        "Spearheaded the development of iReaction, a Java library for",
        "enhancing document management efficiency.",
        "Listed on Stackify.com and DZone.com as top Java leader",
        "globally.",
        "Awarded winner in hackathon, highlighting exceptional",
        "problem-solving skills and innovation.",
        "Top 0.1% of software engineer at Andela, delivering cutting-",
        "edge solutions and mentorship.",
    ]
    bullet_top0 = 436.5
    line_step = 13.5
    for i, txt in enumerate(andela_bullets):
        y_top = bullet_top0 + i * line_step
        ycls = f"y_edu_ab{i}"
        c, h = _line(y_top, 15.4, ycls, "ff6 fs5 fc1", txt, x_class="x14")
        css_chunks.append(c)
        css_chunks.append(f"#pf2 .{ycls}::before{{content:\"•  \";}}\n")
        html_chunks.append(h)

    vol_y = 511.9 + VOL_BLOCK_SHIFT
    vol_rows: list[tuple[float, float, str, str, str, str]] = [
        (vol_y, 24.7, "y_edu_vol", "ff1 fs1 fc0", "VOLUNTEER &amp; OPEN SOURCE", "x1"),
        (
            vol_y + 37.8,
            21.6,
            "y_edu_vr",
            "ff2 fs3 fc2",
            "(VOLUNTEER) PROGRAM MANAGER &amp; LEADER",
            "x1",
        ),
        (
            vol_y + 58.2,
            18.5,
            "y_edu_vm",
            "ff5 fs2 fc1",
            "The Salvation Army Division, San Diego, USA | 2023",
            "x1",
        ),
        (
            vol_y + 83.2,
            15.4,
            "y_edu_vb0",
            "ff6 fs5 fc1",
            "Inspired and educated kids aged 7-16 about faith, while",
            "x14",
        ),
        (
            vol_y + 96.6,
            15.4,
            "y_edu_vb1",
            "ff6 fs5 fc1",
            "facilitating diverse camping activities.",
            "x14",
        ),
        (
            vol_y + 110.0,
            15.4,
            "y_edu_vb2",
            "ff6 fs5 fc1",
            "Organized and led activities such as campfires, archery,",
            "x14",
        ),
        (
            vol_y + 123.4,
            15.4,
            "y_edu_vb3",
            "ff6 fs5 fc1",
            "swimming, axe-throwing, and musical performances.",
            "x14",
        ),
        (
            vol_y + 136.8,
            15.4,
            "y_edu_vb4",
            "ff6 fs5 fc1",
            "Fostered teamwork, creativity, and leadership skills.",
            "x14",
        ),
        (vol_y + 166.2, 21.6, "y_edu_njs", "ff2 fs3 fc2", "(OPEN SOURCE) NESTJS", "x1"),
    ]
    for y_top, lh, ycls, cl, txt, xc in vol_rows:
        c, h = _line(y_top, lh, ycls, cl, txt, x_class=xc)
        css_chunks.append(c)
        html_chunks.append(h)

    css_chunks.append("#pf2 .c.x1.y73.w11.he{display:none!important;}\n")
    for vb in ("y_edu_vb0", "y_edu_vb1", "y_edu_vb2", "y_edu_vb3", "y_edu_vb4"):
        css_chunks.append(f"#pf2 .{vb}::before{{content:\"•  \";}}\n")

    css = "/* cv-education-content-patch */\n" + "".join(css_chunks)
    inner = (
        "<!-- cv-edu-patch-begin --><div class=\"cv-edu-patch\">"
        + "".join(html_chunks)
        + "</div><!-- cv-edu-patch-end -->"
    )
    return css, inner


def strip_existing_patch(css: str) -> str:
    return re.sub(
        r"/\* cv-education-content-patch \*/.*",
        "",
        css,
        flags=re.S,
    ).rstrip() + "\n"


def strip_patch_markup(html: str) -> str:
    html = re.sub(
        r"<!-- cv-edu-patch-begin -->.*?<!-- cv-edu-patch-end -->",
        "",
        html,
        flags=re.S,
    )
    # Older embeds without comment markers (nested divs; stop before page canvas).
    return re.sub(
        r'<div class="cv-edu-patch">.*?(?=<div class="pc pc2)',
        "",
        html,
        count=1,
        flags=re.S,
    )


def apply_css_patch() -> None:
    css, _ = education_css_and_markup()
    base = CSS_PATH.read_text(encoding="utf-8") if CSS_PATH.is_file() else ""
    CSS_PATH.write_text(strip_existing_patch(base) + "\n" + css, encoding="utf-8")


def apply_embed_patch() -> None:
    if not EMBED_PAGE2.is_file():
        return
    _, inner = education_css_and_markup()
    body = strip_patch_markup(EMBED_PAGE2.read_text(encoding="utf-8"))
    needle = '<div class="pc pc2'
    if needle not in body:
        raise SystemExit("embed-page2: expected pc2 container")
    body = body.replace(needle, inner + needle, 1)
    EMBED_PAGE2.write_text(body, encoding="utf-8")


def apply_all() -> None:
    apply_css_patch()
    apply_embed_patch()
    print("Applied cv-education-content-patch to embed-page2.html and cv-pdf.css")


if __name__ == "__main__":
    apply_all()