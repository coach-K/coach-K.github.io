"""Post-process pdf2htmlEX page-2 embed: education split + volunteer shift.

Applied from build-cv-pdf-html.py so regeneration keeps owner content changes.
Uses self-hosted Poppins (full glyphs) for patch text — pdf2htmlEX subset fonts miss
letters that were not in the original PDF text.

Layout uses the same trick as pdf2htmlEX .t spans: 4× font metrics inside
.cv-edu-flow-inner, then transform:scale(0.25) with transform-origin 0 0.
"""
from __future__ import annotations

import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/cv-pdf-html"
EMBED_PAGE2 = OUT / "embed-page2.html"
CSS_PATH = OUT / "cv-pdf.css"

PAGE_W = 612.0
PAGE_H = 792.0
X_COL = 294.19
# Keztrip bullet column (PDF page 2, top-origin).
BULLET_TEXT_RIGHT = 598.58
COL_W = BULLET_TEXT_RIGHT - X_COL
FLOW_TOP = 317.0
# Reserve painted area (page px) so scaled inner + element screenshots stay visible.
FLOW_BOX_H = 452.0

PDF_SCALE = 0.25
INNER = 1.0 / PDF_SCALE  # 4×

# pdf2htmlEX fs* sizes (pre-transform), same as cv-pdf.css.
FS_SEC = 60.197997
FS_ROLE = 52.662664
FS_META = 45.155553
FS_BUL = 37.619998
LH_BUL = 13.5 * INNER

# Vertical rhythm in page px (pre-transform); multiplied inside inner.
GAP_ROLE_META = 7.0
GAP_META_SEC = 24.0
GAP_SEC_ROLE = 12.0
GAP_META_BUL = 8.0  # halved — matches Keztrip meta → first bullet
GAP_BUL_ITEM = 0.0
GAP_SEC_BLOCK = 24.0
GAP_NEST_ROLE = 4.0
GAP_ROLE_BUL = 10.0
BULLET_TEXT_INDENT = (306.41 - X_COL) * INNER
BULLET_GLYPH_LEFT = (300.0 - X_COL) * INNER
BULLET_DOT = 2.5 * INNER


def _px(page_px: float) -> float:
    return page_px * INNER

# Keep bottom-right bullets left of the yellow arc (page px).
NEST_BULLET_PAD_RIGHT = 36.0
BULLET_TAIL_PAD_RIGHT = 28.0


def strip_legacy_pdf2html_education(html_text: str) -> str:
    """Remove leftover pdf2htmlEX education/volunteer text (replaced by HTML patch)."""
    html_text = re.sub(
        r'<div class="t m0 x14 hd y(?:6[b-z]|7[0-2]|8[d-e]) ff6 fs5 fc1 sc0 ls0 ws0">[^<]*</div>\s*',
        "",
        html_text,
    )
    html_text = re.sub(r'<div class="c x1 y73 w11 he"></div>\s*', "", html_text)
    html_text = re.sub(r'<div class="c x0 y6a w10 h1d"></div>\s*', "", html_text)
    return html_text


def poppins_faces_css() -> str:
    return """
@font-face{font-family:"Poppins";font-style:normal;font-weight:300;font-display:swap;
src:url("../fonts/poppins-latin-300.woff2") format("woff2");}
@font-face{font-family:"Poppins";font-style:normal;font-weight:400;font-display:swap;
src:url("../fonts/poppins-latin-400.woff2") format("woff2");}
@font-face{font-family:"Poppins";font-style:normal;font-weight:500;font-display:swap;
src:url("../fonts/poppins-latin-500.woff2") format("woff2");}
@font-face{font-family:"Poppins";font-style:normal;font-weight:600;font-display:swap;
src:url("../fonts/poppins-latin-600.woff2") format("woff2");}
@font-face{font-family:"Poppins";font-style:normal;font-weight:700;font-display:swap;
src:url("../fonts/poppins-latin-700.woff2") format("woff2");}
"""


def flow_layout_css() -> str:
    inner_w = COL_W * INNER
    return f"""
#pf2 .cv-edu-flow,
#pf2 .cv-edu-flow-inner,
#pf2 .cv-edu-flow-inner *{{
letter-spacing:0!important;word-spacing:normal!important;
font-kerning:normal!important;font-feature-settings:normal!important;
font-variant-ligatures:normal!important;font-variant-numeric:normal!important;
-moz-font-feature-settings:normal!important;-webkit-font-feature-settings:normal!important;
white-space:normal!important;unicode-bidi:normal!important;
text-align:left!important;font-synthesis:none!important;
font-family:"Poppins",system-ui,sans-serif!important;
text-decoration:none!important;
}}
#pf2 .cv-edu-flow{{
position:absolute;left:{X_COL:.2f}px;top:{FLOW_TOP:.2f}px;width:{COL_W:.2f}px;height:{FLOW_BOX_H:.2f}px;
margin:0;padding:0;overflow:visible;z-index:2;
}}
#pf2 .cv-edu-flow-inner{{
position:absolute;left:0;top:0;width:{inner_w:.2f}px;
transform:scale({PDF_SCALE});transform-origin:0 0;
-moz-transform:scale({PDF_SCALE});-moz-transform-origin:0 0;
-webkit-transform:scale({PDF_SCALE});-webkit-transform-origin:0 0;
text-rendering:geometricPrecision;
--cv-g-role-meta:{_px(GAP_ROLE_META):.2f}px;
--cv-g-meta-sec:{_px(GAP_META_SEC):.2f}px;
--cv-g-sec-role:{_px(GAP_SEC_ROLE):.2f}px;
--cv-g-meta-bul:{_px(GAP_META_BUL):.2f}px;
--cv-g-bul-item:{_px(GAP_BUL_ITEM):.2f}px;
--cv-g-sec-block:{_px(GAP_SEC_BLOCK):.2f}px;
--cv-g-nest-role:{_px(GAP_NEST_ROLE):.2f}px;
--cv-g-role-bul:{_px(GAP_ROLE_BUL):.2f}px;
}}
#pf2 .cv-edu-sec{{
margin:0 0 var(--cv-g-sec-role) 0;padding:0;
font-weight:700;font-size:{FS_SEC:.4f}px;line-height:1;
color:rgb(236,81,54);
}}
#pf2 .cv-edu-sec.cv-edu-sec--block{{margin-top:var(--cv-g-sec-block);}}
#pf2 .cv-edu-meta + .cv-edu-sec{{
margin-top:var(--cv-g-meta-sec);margin-bottom:var(--cv-g-sec-role);
}}
#pf2 .cv-edu-meta:has(+ .cv-edu-sec){{margin-bottom:0;}}
#pf2 .cv-edu-role{{
margin:0 0 var(--cv-g-role-meta) 0;padding:0;
font-weight:500;font-size:{FS_ROLE:.4f}px;line-height:1;
color:rgb(33,205,180);
}}
#pf2 .cv-edu-meta{{
margin:0 0 var(--cv-g-meta-bul) 0;padding:0;
font-weight:500;font-size:{FS_META:.4f}px;line-height:1;
color:rgb(80,89,91);
}}
#pf2 .cv-edu-bul{{
margin:0;padding:0;list-style:none;
}}
#pf2 .cv-edu-bul li{{
position:relative;margin:0 0 var(--cv-g-bul-item) 0;
padding:0 0 0 {BULLET_TEXT_INDENT:.2f}px;text-indent:0;
font-weight:300;font-size:{FS_BUL:.4f}px;line-height:{LH_BUL:.2f}px;
color:rgb(80,89,91);
}}
#pf2 .cv-edu-bul li::before{{
content:"";position:absolute;left:{BULLET_GLYPH_LEFT:.2f}px;top:{LH_BUL * 0.5:.2f}px;
width:{BULLET_DOT:.2f}px;height:{BULLET_DOT:.2f}px;border-radius:50%;
background:rgb(80,89,91);transform:translate(-50%,-50%);
}}
#pf2 .cv-edu-role.cv-edu-role--nest{{margin-top:var(--cv-g-nest-role);margin-bottom:var(--cv-g-role-bul);}}
#pf2 .cv-edu-bul.cv-edu-bul--nest,
#pf2 .cv-edu-sec--block ~ .cv-edu-bul{{
padding-right:{_px(BULLET_TAIL_PAD_RIGHT):.2f}px;box-sizing:border-box;
}}
#pf2 .cv-edu-bul.cv-edu-bul--nest{{
padding-right:{_px(NEST_BULLET_PAD_RIGHT):.2f}px;
}}
#pf2 .cv-edu-measure{{
position:absolute;left:-9999px;top:0;width:1px;height:1px;overflow:hidden;
pointer-events:none;visibility:hidden;margin:0;padding:0;
}}
#pf2 .cv-edu-measure-inner{{
transform:scale({PDF_SCALE});transform-origin:0 0;width:{inner_w:.2f}px;
}}
#pf2 .cv-edu-measure .cv-edu-sec,
#pf2 .cv-edu-measure .cv-edu-role,
#pf2 .cv-edu-measure .cv-edu-meta,
#pf2 .cv-edu-measure .cv-edu-bul li{{margin:0;}}
"""


def _esc(text: str) -> str:
    return html.escape(text, quote=False)


def _bul_list(items: list[list[str]]) -> str:
    lis: list[str] = []
    for parts in items:
        body = " ".join(parts)
        lis.append(f"<li>{_esc(body)}</li>")
    return '<ul class="cv-edu-bul">' + "".join(lis) + "</ul>"


def education_css_and_markup() -> tuple[str, str]:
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

    flow = f"""
<div class="cv-edu-flow"><div class="cv-edu-flow-inner">
<p class="cv-edu-role">{_esc("MOSHOOD ABIOLA POLYTECHNIC")}</p>
<p class="cv-edu-meta">{_esc("Computer Science | 2011 - 2013")}</p>
<p class="cv-edu-sec">{_esc("INSTITUTIONS AND FELLOWSHIP")}</p>
<p class="cv-edu-role">{_esc("ANDELA FELLOW")}</p>
<p class="cv-edu-meta">{_esc("Software Engineering | 2015 - 2020")}</p>
{_bul_list(andela_items)}
<p class="cv-edu-sec cv-edu-sec--block">{_esc("VOLUNTEER & OPEN SOURCE")}</p>
<p class="cv-edu-role">{_esc("(VOLUNTEER) PROGRAM MANAGER & LEADER")}</p>
<p class="cv-edu-meta">{_esc("The Salvation Army Division, San Diego, USA | 2023")}</p>
{_bul_list(vol_items)}
<p class="cv-edu-role cv-edu-role--nest">{_esc("(OPEN SOURCE) NESTJS")}</p>
<ul class="cv-edu-bul cv-edu-bul--nest"><li>{_esc("File upload: memory buffering vs disk storage and file size limits for Multer (merged by NestJS creator Kamil Myśliwiec)")}</li></ul>
</div>
<div class="cv-edu-measure" aria-hidden="true"><div class="cv-edu-measure-inner">
<p class="cv-edu-sec" data-cv-ref="section">Mg</p>
<p class="cv-edu-role" data-cv-ref="role">Mg</p>
<p class="cv-edu-meta" data-cv-ref="meta">Mg</p>
<ul class="cv-edu-bul"><li data-cv-ref="bullet">Mg</li></ul>
</div></div></div>
"""

    css_chunks = [
        poppins_faces_css(),
        flow_layout_css(),
        "#pf2 .bi{z-index:0!important;}\n",
        "#pf2 .cv-edu-patch{z-index:20!important;isolation:isolate;pointer-events:none;}\n",
    ]

    css = "/* cv-education-content-patch */\n" + "".join(css_chunks)
    inner = (
        '<!-- cv-edu-patch-begin --><div class="cv-edu-patch">'
        + flow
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


def strip_patch_markup(html_text: str) -> str:
    return re.sub(
        r"<!-- cv-edu-patch-begin -->.*?<!-- cv-edu-patch-end -->",
        "",
        html_text,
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
    body = strip_legacy_pdf2html_education(body)
    body = _insert_before_pc_close(body, inner)
    EMBED_PAGE2.write_text(body, encoding="utf-8")


def apply_page2_no_text_background() -> None:
    script = ROOT / "scripts/update-page2-no-text-background.py"
    subprocess.check_call([sys.executable, str(script)], cwd=ROOT)


def apply_all() -> None:
    apply_css_patch()
    apply_embed_patch()
    apply_page2_no_text_background()
    print("Applied cv-education-content-patch to embed-page2.html and cv-pdf.css")


if __name__ == "__main__":
    apply_all()