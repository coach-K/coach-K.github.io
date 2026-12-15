"""Post-process pdf2htmlEX page-2 embed: education split + volunteer shift.

Applied from build-cv-pdf-html.py so regeneration keeps owner content changes.
Uses self-hosted Poppins (full glyphs) for patch text — pdf2htmlEX subset fonts miss
letters that were not in the original PDF text.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/cv-pdf-html"
EMBED_PAGE2 = OUT / "embed-page2.html"
CSS_PATH = OUT / "cv-pdf.css"

PAGE_H = 792.0
X_COL = 294.19
X_BULLET = 306.41
BULLET_LINE = 13.5

# Volunteer block (PDF top origin) after fellowship bullets grow downward.
VOL_GAP_AFTER_BULLETS = 42.0


def _cover(left: float, top: float, w: float, h: float) -> str:
    return (
        f'<div class="cv-edu-cover" aria-hidden="true" style="left:{left:.2f}px;top:{top:.2f}px;'
        f'width:{w:.2f}px;height:{h:.2f}px"></div>'
    )


def poppins_faces_css() -> str:
    """Overlay styles; full Poppins files are in assets/fonts (see styles.css @font-face)."""
    return f"""
@font-face{{font-family:"Poppins";font-style:normal;font-weight:300;font-display:swap;
src:url("../fonts/poppins-latin-300.woff2") format("woff2");}}
@font-face{{font-family:"Poppins";font-style:normal;font-weight:400;font-display:swap;
src:url("../fonts/poppins-latin-400.woff2") format("woff2");}}
@font-face{{font-family:"Poppins";font-style:normal;font-weight:500;font-display:swap;
src:url("../fonts/poppins-latin-500.woff2") format("woff2");}}
@font-face{{font-family:"Poppins";font-style:normal;font-weight:700;font-display:swap;
src:url("../fonts/poppins-latin-700.woff2") format("woff2");}}
.cv-edu-patch .cv-edu-line,.cv-edu-patch .cv-edu-bul-item{{
position:absolute;margin:0;padding:0;
font-family:"Poppins",system-ui,sans-serif!important;
letter-spacing:0!important;transform:none!important;
font-synthesis:none;
}}
.cv-edu-patch .cv-edu-line{{white-space:pre;line-height:1.2;}}
.cv-edu-patch .cv-edu-sec{{
font-weight:700;font-size:15.0495pt;color:rgb(236,81,54);
}}
.cv-edu-patch .cv-edu-role{{
font-weight:500;font-size:13.1657pt;color:rgb(33,205,180);
}}
.cv-edu-patch .cv-edu-meta{{
font-weight:500;font-size:11.2889pt;color:rgb(80,89,91);
}}
.cv-edu-patch .cv-edu-bul-item{{
left:{X_BULLET:.2f}px;width:290px;
font-weight:300;font-size:9.405pt;color:rgb(80,89,91);
line-height:{BULLET_LINE:.2f}pt;
padding-left:0.85em;text-indent:-0.85em;
}}
"""


def _line(y_top: float, css_class: str, text: str, *, x: float = X_COL) -> str:
    esc = html.escape(text, quote=False)
    return (
        f'<div class="cv-edu-line {css_class}" style="left:{x:.2f}px;top:{y_top:.2f}px">'
        f"{esc}</div>"
    )


def _bullet_item(y_top: float, lines: list[str]) -> tuple[str, float]:
    """One logical bullet; browser wraps with hanging indent (matches Canva PDF)."""
    if not lines:
        return "", y_top
    body = " ".join(lines)
    inner = html.escape("• " + body, quote=False)
    est_lines = max(1, -(-len(body) // 52))
    block_h = BULLET_LINE * est_lines
    markup = f'<div class="cv-edu-bul-item" style="top:{y_top:.2f}px">{inner}</div>'
    return markup, y_top + block_h


def education_css_and_markup() -> tuple[str, str]:
    """Return (append_css, inner_html) for #pf2 .cv-edu-patch."""
    html_chunks: list[str] = []

    html_chunks.append(_cover(288.0, 312.0, 312.0, 46.0))
    # Baked Andela / fellowship bullets in the PNG (HTML overlays replace them).
    html_chunks.append(_cover(288.0, 355.0, 312.0, 185.0))
    html_chunks.append(_cover(288.0, 505.0, 312.0, 210.0))

    html_chunks.append(_line(317.0, "cv-edu-role", "MOSHOOD ABIOLA POLYTECHNIC"))
    html_chunks.append(_line(336.6, "cv-edu-meta", "Computer Science | 2011 - 2013"))
    html_chunks.append(_line(356.0, "cv-edu-sec", "INSTITUTIONS AND FELLOWSHIP"))
    html_chunks.append(_line(378.0, "cv-edu-role", "ANDELA FELLOW"))
    html_chunks.append(_line(398.0, "cv-edu-meta", "Software Engineering | 2015 - 2020"))

    # Meta line ends ~416.5; first bullet ~1pt below (matches old Andela block in Canva PDF).
    y_bul = 418.0
    andela_items = [
        [
            "Spearheaded the development of iReaction, a Java library for",
            "enhancing document management efficiency.",
        ],
        ["Listed on Stackify.com and DZone.com as top Java leader", "globally."],
        [
            "Awarded winner in hackathon, highlighting exceptional",
            "problem-solving skills and innovation.",
        ],
        ["Top 0.1% of software engineer at Andela, delivering cutting-edge solutions and mentorship."],
    ]
    for lines in andela_items:
        blk, y_bul = _bullet_item(y_bul, lines)
        html_chunks.append(blk)
        y_bul += 2.0

    vol_y = y_bul + VOL_GAP_AFTER_BULLETS
    html_chunks.append(_line(vol_y, "cv-edu-sec", "VOLUNTEER & OPEN SOURCE"))
    html_chunks.append(
        _line(vol_y + 37.8, "cv-edu-role", "(VOLUNTEER) PROGRAM MANAGER & LEADER")
    )
    html_chunks.append(
        _line(
            vol_y + 58.2,
            "cv-edu-meta",
            "The Salvation Army Division, San Diego, USA | 2023",
        )
    )

    y_v = vol_y + 83.2
    vol_items = [
        [
            "Inspired and educated kids aged 7-16 about faith, while",
            "facilitating diverse camping activities.",
        ],
        [
            "Organized and led activities such as campfires, archery,",
            "swimming, axe-throwing, and musical performances.",
        ],
        ["Fostered teamwork, creativity, and leadership skills."],
    ]
    for lines in vol_items:
        blk, y_v = _bullet_item(y_v, lines)
        html_chunks.append(blk)
        y_v += 2.0

    nestjs_title_y = y_v + 18.0
    html_chunks.append(_line(nestjs_title_y, "cv-edu-role", "(OPEN SOURCE) NESTJS"))
    njs_blk, _y_after_njs = _bullet_item(
        nestjs_title_y + 22.0,
        [
            "File upload: memory buffering vs disk storage and file size limits",
            "for Multer (merged by NestJS creator Kamil Myśliwiec)",
        ],
    )
    html_chunks.append(njs_blk)

    css_chunks = [
        poppins_faces_css(),
        "#pf2 .bi{z-index:0!important;}\n",
        "#pf2 .cv-edu-patch{z-index:20!important;isolation:isolate;}\n",
        "#pf2 .c.x1.y73.w11.he{display:none!important;}\n",
        "#pf2 .c.x0.y6a.w10.h1d{display:none!important;}\n",
    ]

    css = "/* cv-education-content-patch */\n" + "".join(css_chunks)
    inner = (
        '<!-- cv-edu-patch-begin --><div class="cv-edu-patch">'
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
    return re.sub(
        r"<!-- cv-edu-patch-begin -->.*?<!-- cv-edu-patch-end -->",
        "",
        html,
        flags=re.S,
    )


def apply_css_patch() -> None:
    css, _ = education_css_and_markup()
    base = CSS_PATH.read_text(encoding="utf-8") if CSS_PATH.is_file() else ""
    CSS_PATH.write_text(strip_existing_patch(base) + "\n" + css, encoding="utf-8")


def _insert_before_pc_close(body: str, inner: str) -> str:
    """Append patch as last child of .pc.pc2 (above PNG and pdf2htmlEX layers)."""
    start = body.find('<div class="pc pc2 w0 h0">')
    if start < 0:
        raise SystemExit("embed-page2: expected pc2 container")
    depth = 0
    i = start
    while i < len(body):
        if body.startswith("<div", i):
            depth += 1
            i = body.find(">", i) + 1
            continue
        if body.startswith("</div>", i):
            depth -= 1
            i += len("</div>")
            if depth == 0:
                return body[:i] + inner + body[i:]
            continue
        i += 1
    raise SystemExit("embed-page2: unclosed pc2 container")


def apply_embed_patch() -> None:
    if not EMBED_PAGE2.is_file():
        return
    _, inner = education_css_and_markup()
    body = strip_patch_markup(EMBED_PAGE2.read_text(encoding="utf-8"))
    body = _insert_before_pc_close(body, inner)
    EMBED_PAGE2.write_text(body, encoding="utf-8")


def apply_all() -> None:
    apply_css_patch()
    apply_embed_patch()
    print("Applied cv-education-content-patch to embed-page2.html and cv-pdf.css")


if __name__ == "__main__":
    apply_all()