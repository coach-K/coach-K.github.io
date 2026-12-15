"""Post-process pdf2htmlEX page-2 embed: education split + volunteer shift.

Applied from build-cv-pdf-html.py so regeneration keeps owner content changes.
Uses self-hosted Poppins (full glyphs) for patch text — pdf2htmlEX subset fonts miss
letters that were not in the original PDF text.

Typography matches pdf2htmlEX effective size: class font-size × .m0 scale (0.25),
in the same 612×792 px coordinate space as .pc (before cv-scale.js viewport scale).
"""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/cv-pdf-html"
EMBED_PAGE2 = OUT / "embed-page2.html"
CSS_PATH = OUT / "cv-pdf.css"

PAGE_W = 612.0
PAGE_H = 792.0
X_COL = 294.19
COL_W = PAGE_W - X_COL
FLOW_TOP = 317.0

# pdf2htmlEX fs* font-size × 0.25 → page px (Poppins weights from Canva PDF).
FS_SEC = 60.197997 * 0.25
FS_ROLE = 52.662664 * 0.25
FS_META = 45.155553 * 0.25
FS_BUL = 37.619998 * 0.25
LH_BUL = 13.5

# Vertical rhythm from Canva PDF page 2 (top-origin px between line tops).
GAP_ROLE_META = 7.0  # ~20.1px role-top → meta-top with line-height 1
GAP_META_SEC = 24.0  # section heading breathing (≈ SCHOOLS → first role)
GAP_SEC_ROLE = 12.0
GAP_META_BUL = 16.0
GAP_BUL_ITEM = 0.0
GAP_SEC_BLOCK = 26.0
GAP_NEST_ROLE = 8.0
GAP_ROLE_BUL = 12.0
BULLET_TEXT_INDENT = 306.41 - X_COL
BULLET_GLYPH_LEFT = 300.0 - X_COL
BULLET_DOT = 2.5


def _cover(left: float, top: float, w: float, h: float) -> str:
    return (
        f'<div class="cv-edu-cover" aria-hidden="true" style="left:{left:.2f}px;top:{top:.2f}px;'
        f'width:{w:.2f}px;height:{h:.2f}px"></div>'
    )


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
    return f"""
#pf2 .cv-edu-flow,
#pf2 .cv-edu-flow *{{
letter-spacing:0!important;word-spacing:normal!important;
font-kerning:normal!important;font-feature-settings:normal!important;
font-variant-ligatures:normal!important;font-variant-numeric:normal!important;
-moz-font-feature-settings:normal!important;-webkit-font-feature-settings:normal!important;
text-rendering:auto!important;white-space:normal!important;unicode-bidi:normal!important;
text-align:left!important;font-synthesis:none!important;
font-family:"Poppins",system-ui,sans-serif!important;
text-decoration:none!important;
}}
#pf2 .cv-edu-flow{{
position:absolute;left:{X_COL:.2f}px;top:{FLOW_TOP:.2f}px;width:{COL_W:.2f}px;
box-sizing:border-box;margin:0;padding:0;
--cv-g-role-meta:{GAP_ROLE_META:.2f}px;
--cv-g-meta-sec:{GAP_META_SEC:.2f}px;
--cv-g-sec-role:{GAP_SEC_ROLE:.2f}px;
--cv-g-meta-bul:{GAP_META_BUL:.2f}px;
--cv-g-bul-item:{GAP_BUL_ITEM:.2f}px;
--cv-g-sec-block:{GAP_SEC_BLOCK:.2f}px;
--cv-g-nest-role:{GAP_NEST_ROLE:.2f}px;
--cv-g-role-bul:{GAP_ROLE_BUL:.2f}px;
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
background:currentColor;transform:translate(-50%,-50%);
}}
#pf2 .cv-edu-role.cv-edu-role--nest{{margin-top:var(--cv-g-nest-role);margin-bottom:var(--cv-g-role-bul);}}
#pf2 .cv-edu-measure{{
position:absolute;left:-9999px;top:0;width:1px;height:1px;overflow:hidden;
pointer-events:none;visibility:hidden;white-space:nowrap;margin:0;padding:0;
}}
#pf2 .cv-edu-measure .cv-edu-sec,
#pf2 .cv-edu-measure .cv-edu-role,
#pf2 .cv-edu-measure .cv-edu-meta,
#pf2 .cv-edu-measure .cv-edu-bul li{{margin:0;}}
#pf2 .cv-edu-measure .t.cv-edu-pdf-ref{{
position:relative!important;font-family:"Poppins",system-ui,sans-serif!important;
transform:matrix(0.25,0,0,0.25,0,0)!important;transform-origin:0 100%!important;
}}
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

    covers = [
        _cover(286.0, 310.0, 322.0, 205.0),
        _cover(286.0, 498.0, 322.0, 240.0),
    ]

    flow = f"""
<div class="cv-edu-flow">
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
<ul class="cv-edu-bul"><li>{_esc("File upload: memory buffering vs disk storage and file size limits for Multer (merged by NestJS creator Kamil Myśliwiec)")}</li></ul>
<div class="cv-edu-measure" aria-hidden="true">
<div class="t m0 ff2 fs1 fc0 cv-edu-pdf-ref" data-cv-ref="section">Mg</div>
<div class="t m0 ff2 fs3 fc2 cv-edu-pdf-ref" data-cv-ref="role">Mg</div>
<div class="t m0 ff2 fs2 fc1 cv-edu-pdf-ref" data-cv-ref="meta">Mg</div>
<div class="t m0 x14 ff6 fs5 fc1 cv-edu-pdf-ref" data-cv-ref="bullet">Mg</div>
</div>
</div>
"""

    css_chunks = [
        poppins_faces_css(),
        flow_layout_css(),
        "#pf2 .bi{z-index:0!important;}\n",
        "#pf2 .cv-edu-patch{z-index:20!important;isolation:isolate;pointer-events:none;}\n",
        "#pf2 .cv-edu-cover{z-index:1;}\n",
        "#pf2 .cv-edu-flow{z-index:2;}\n",
        "#pf2 .c.x1.y73.w11.he{display:none!important;}\n",
        "#pf2 .c.x0.y6a.w10.h1d{display:none!important;}\n",
    ]

    css = "/* cv-education-content-patch */\n" + "".join(css_chunks)
    inner = (
        '<!-- cv-edu-patch-begin --><div class="cv-edu-patch">'
        + "".join(covers)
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
    body = _insert_before_pc_close(body, inner)
    EMBED_PAGE2.write_text(body, encoding="utf-8")


def apply_all() -> None:
    apply_css_patch()
    apply_embed_patch()
    print("Applied cv-education-content-patch to embed-page2.html and cv-pdf.css")


if __name__ == "__main__":
    apply_all()