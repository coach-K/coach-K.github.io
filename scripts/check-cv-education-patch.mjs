import { chromium } from "playwright";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const baseUrl = process.env.CV_BASE_URL || "http://127.0.0.1:8765/";
const TOLERANCE = 0.05;
const WIDTH_TOLERANCE = 0.03;
const META_WIDTH_SAMPLE = "Computer Science | 2011 - 2013";

async function applyCvScale(page) {
  await page.evaluate(() => {
    const CV_W = 612;
    document.querySelectorAll(".cv-page-slot").forEach((slot) => {
      const inner = slot.querySelector(".cv-page-inner");
      if (!inner) return;
      if (window.matchMedia("(max-width: 767px)").matches) {
        inner.style.removeProperty("transform");
        return;
      }
      const w = slot.getBoundingClientRect().width;
      const scale = w / CV_W;
      inner.style.transform = `scale(${scale})`;
      inner.style.transformOrigin = "top left";
    });
  });
}

async function runCheck(page, viewport) {
  await page.setViewportSize(viewport);
  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await applyCvScale(page);
  await page.waitForTimeout(300);

  const result = await page.evaluate(
    ({ tolerance }) => {
      function capHeight(el) {
        const range = document.createRange();
        range.selectNodeContents(el);
        const rects = range.getClientRects();
        let max = 0;
        for (const r of rects) max = Math.max(max, r.height);
        return max;
      }

      function boxesOverlap(a, b) {
        return a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
      }

      function textRangeWidth(el) {
        const range = document.createRange();
        range.selectNodeContents(el);
        return range.getBoundingClientRect().width;
      }

      function naturalPoppinsWidth(el, text, scale) {
        const s = getComputedStyle(el);
        const host =
          inner.querySelector("#pf2 .cv-edu-flow-inner") ||
          inner.querySelector(".cv-edu-flow") ||
          inner;
        const m = document.createElement("span");
        m.textContent = text;
        m.style.cssText = [
          "position:absolute",
          "left:0",
          "top:0",
          "visibility:hidden",
          "pointer-events:none",
          `font-family:${s.fontFamily}`,
          `font-size:${s.fontSize}`,
          `font-weight:${s.fontWeight}`,
          "letter-spacing:0",
          "word-spacing:normal",
          "font-kerning:normal",
          "font-feature-settings:normal",
          "white-space:nowrap",
        ].join(";");
        host.appendChild(m);
        const w = m.getBoundingClientRect().width / scale;
        m.remove();
        return w;
      }

      const errors = [];
      const pf2 = document.querySelector("#pf2");
      const inner = document.querySelector(".page-2 .cv-page-inner");
      const flowOuter = document.querySelector("#pf2 .cv-edu-flow");
      const flow = flowOuter?.querySelector(".cv-edu-flow-inner") || flowOuter;
      if (!pf2 || !inner || !flowOuter || !flow) {
        errors.push("missing #pf2, page-2 inner, or .cv-edu-flow");
        return { errors };
      }

      const innerRect = inner.getBoundingClientRect();
      const scale = innerRect.width / 612;
      const bulletRightPage = 598.58;

      const flowOuterRect = flowOuter.getBoundingClientRect();
      const colLeft = flowOuterRect.left;
      const colRight = flowOuterRect.left + (bulletRightPage - 294.19) * scale;
      const pageBottom = innerRect.top + 792 * scale;

      const flowKids = [...flow.querySelectorAll(":scope > *:not(.cv-edu-measure)")];
      const rects = flowKids.map((el) => {
        const r = el.getBoundingClientRect();
        return { el, r };
      });

      for (let i = 0; i < rects.length; i++) {
        for (let j = i + 1; j < rects.length; j++) {
          if (boxesOverlap(rects[i].r, rects[j].r)) {
            const t1 = (rects[i].el.textContent || "").trim().slice(0, 40);
            const t2 = (rects[j].el.textContent || "").trim().slice(0, 40);
            errors.push(`overlap: "${t1}" ↔ "${t2}"`);
          }
        }
      }

      const liRects = [...flow.querySelectorAll(".cv-edu-bul li")].map((el) => ({
        el,
        r: el.getBoundingClientRect(),
      }));
      for (let i = 0; i < liRects.length; i++) {
        for (let j = i + 1; j < liRects.length; j++) {
          if (boxesOverlap(liRects[i].r, liRects[j].r)) {
            errors.push(`bullet overlap: items ${i + 1} and ${j + 1}`);
          }
        }
      }

      const allPatch = [...flow.querySelectorAll(":scope > *:not(.cv-edu-measure), .cv-edu-bul li")];
      for (const el of allPatch) {
        const r = el.getBoundingClientRect();
        if (r.right > colRight + 1) {
          errors.push(`overflow right: "${(el.textContent || "").trim().slice(0, 50)}"`);
        }
        if (r.bottom > pageBottom + 1) {
          errors.push(`overflow bottom: "${(el.textContent || "").trim().slice(0, 50)}"`);
        }
      }

      const measure =
        flowOuter.querySelector(".cv-edu-measure")?.querySelector(".cv-edu-measure-inner") ||
        flow.querySelector(".cv-edu-measure");
      const refMap = {
        section: measure?.querySelector('[data-cv-ref="section"]'),
        role: measure?.querySelector('[data-cv-ref="role"]'),
        meta: measure?.querySelector('[data-cv-ref="meta"]'),
        bullet: measure?.querySelector('[data-cv-ref="bullet"]'),
      };

      const samples = {
        section: flow.querySelector(":scope > .cv-edu-sec"),
        role: flow.querySelector(":scope > .cv-edu-role"),
        meta: flow.querySelector(":scope > .cv-edu-meta"),
        bullet: flow.querySelector(".cv-edu-bul li"),
      };

      for (const kind of ["section", "role", "meta", "bullet"]) {
        const ref = refMap[kind];
        const sample = samples[kind];
        if (!ref || !sample) {
          errors.push(`missing typography sample for ${kind}`);
          continue;
        }
        const rh = capHeight(ref);
        const sh = capHeight(sample);
        if (!rh || !sh) {
          errors.push(`could not measure cap height for ${kind}`);
          continue;
        }
        const rel = Math.abs(sh - rh) / rh;
        if (rel > tolerance) {
          errors.push(
            `font cap height ${kind}: patch ${sh.toFixed(2)}px vs ref ${rh.toFixed(2)}px (${(rel * 100).toFixed(1)}%)`,
          );
        }
      }

      let maxBottom = innerRect.top;
      for (const el of allPatch) {
        maxBottom = Math.max(maxBottom, el.getBoundingClientRect().bottom);
      }
      const flowBottomPage = (maxBottom - innerRect.top) / scale;

      const metaSample = flow.querySelector(":scope > .cv-edu-meta");
      if (metaSample) {
        const metaText = (metaSample.textContent || "").trim();
        if (metaText !== "Computer Science | 2011 - 2013") {
          errors.push(`unexpected meta sample text: "${metaText}"`);
        } else {
          const rendered = textRangeWidth(metaSample) / scale;
          const natural = naturalPoppinsWidth(metaSample, metaText, scale);
          const rel = Math.abs(rendered - natural) / natural;
          if (rel > 0.03) {
            errors.push(
              `meta line width drift: rendered ${rendered.toFixed(2)}px vs natural ${natural.toFixed(2)}px (${(rel * 100).toFixed(2)}%)`,
            );
          }
        }
      } else {
        errors.push("missing Computer Science meta line for width check");
      }

      return { errors, scale, flowBottomPage };
    },
    { tolerance: TOLERANCE, widthTolerance: WIDTH_TOLERANCE },
  );

  return { viewport, ...result };
}

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const viewports = [
    { width: 1440, height: 2200, label: "1440" },
    { width: 820, height: 2600, label: "820" },
  ];

  let failed = false;
  for (const vp of viewports) {
    const out = await runCheck(page, vp);
    console.log(`\n=== viewport ${vp.label} (scale≈${out.scale?.toFixed(4) ?? "?"}) ===`);
    if (out.flowBottomPage != null) {
      console.log(`patch flow bottom (page px): ${out.flowBottomPage.toFixed(1)} / 792`);
    }
    if (out.errors.length) {
      failed = true;
      for (const e of out.errors) console.error("FAIL:", e);
    } else {
      console.log("PASS: no overlap, overflow, or font-size mismatch");
    }
  }

  await browser.close();
  process.exit(failed ? 1 : 0);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});