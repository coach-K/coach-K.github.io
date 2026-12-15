import { chromium } from "playwright";

const baseUrl = process.env.CV_BASE_URL || "http://127.0.0.1:8765/";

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
      inner.style.transform = `scale(${w / CV_W})`;
      inner.style.transformOrigin = "top left";
    });
  });
}

async function runViewport(page, width, height, label) {
  await page.setViewportSize({ width, height });
  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await applyCvScale(page);
  await page.waitForTimeout(300);

  const result = await page.evaluate(() => {
    const errors = [];
    const pf2 = document.querySelector("#pf2");
    const inner = document.querySelector(".page-2 .cv-page-inner");
    const flow = document.querySelector("#pf2 .cv-edu-flow-inner");
    if (!pf2 || !inner || !flow) {
      return { errors: ["missing #pf2, page inner, or patch flow"] };
    }

    const scale = inner.getBoundingClientRect().width / 612;
    const innerRect = inner.getBoundingClientRect();
    const colRightPage = 568;
    const pageBottom = 792;

    const bandTop = 258;
    const bandLeft = 278;
    const legacyC = [...pf2.querySelectorAll(".pc div.c")].filter((el) => {
      if (el.className.includes("y4b")) return false;
      const r = el.getBoundingClientRect();
      const topPage = (r.top - innerRect.top) / scale;
      const leftPage = (r.left - innerRect.left) / scale;
      return topPage >= bandTop - 1 && leftPage >= bandLeft - 1;
    });
    if (legacyC.length) {
      errors.push(`pdf2htmlEX .c wrappers in education band: ${legacyC.length}`);
    }

    const cX1 = [...pf2.querySelectorAll(".pc .c.x1")];
    const strayC = cX1.filter((el) => !el.className.includes("y4b"));
    if (strayC.length) {
      errors.push(`legacy .c.x1 glyph containers: ${strayC.length}`);
    }

    const legacyT = [...pf2.querySelectorAll(".pc .t.m0")].filter((el) => {
      const cls = el.className;
      if (cls.includes("fc3")) return false;
      return /y(?:65|67|69|6[a-f]|7[0-9a-f]|8[0-9a-c])\b/.test(cls);
    });
    if (legacyT.length) {
      errors.push(`legacy volunteer/schools .t spans: ${legacyT.length}`);
    }

    const requiredSecs = [
      "SCHOOLS ATTENDED",
      "INSTITUTIONS AND FELLOWSHIP",
      "VOLUNTEER & OPEN SOURCE",
    ];
    const secTexts = [...flow.querySelectorAll(":scope > .cv-edu-sec")].map((el) =>
      (el.textContent || "").trim(),
    );
    for (const label of requiredSecs) {
      if (!secTexts.includes(label)) {
        errors.push(`missing HTML section heading: ${label}`);
      }
    }

    const patchEls = [
      ...flow.querySelectorAll(".cv-edu-bul li, .cv-edu-role, .cv-edu-meta, .cv-edu-sec"),
    ];
    for (const el of patchEls) {
      const r = el.getBoundingClientRect();
      const rightPage = (r.right - innerRect.left) / scale;
      const bottomPage = (r.bottom - innerRect.top) / scale;
      if (rightPage > colRightPage + 1.5) {
        errors.push(`text past arc margin: "${(el.textContent || "").trim().slice(0, 40)}"`);
      }
      if (bottomPage > pageBottom + 1) {
        errors.push(`text below page: "${(el.textContent || "").trim().slice(0, 40)}"`);
      }
    }

    // Probe legacy bullet gutter (~300px page x, volunteer block y≈530–620).
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");
    if (ctx) {
      const probes = [
        [300, 330],
        [300, 355],
        [300, 385],
        [300, 530],
        [300, 560],
        [300, 590],
        [300, 620],
        [300, 680],
      ];
      for (const [px, py] of probes) {
        const sx = innerRect.left + px * scale;
        const sy = innerRect.top + py * scale;
        const dot = document.elementFromPoint(sx, sy);
        if (dot && dot.closest && dot.closest(".cv-edu-flow")) continue;
        if (dot && dot.classList && dot.classList.contains("c")) {
          errors.push(`DOM stray at page ${px},${py}: .c element`);
        }
      }
    }

    const flowBottom =
      Math.max(
        ...patchEls.map((el) => (el.getBoundingClientRect().bottom - innerRect.top) / scale),
        0,
      ) || 0;

    return { errors, scale, flowBottom };
  });

  console.log(`\n=== page-2 artifacts ${label} (scale≈${result.scale?.toFixed(4) ?? "?"}) ===`);
  if (result.flowBottom != null) {
    console.log(`patch bottom (page px): ${result.flowBottom.toFixed(1)} / 792`);
  }
  if (result.errors.length) {
    for (const e of result.errors) console.error("FAIL:", e);
    return false;
  }
  console.log("PASS: no legacy DOM or arc overflow");
  return true;
}

async function main() {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const viewports = [
    { w: 1440, h: 2200, label: "1440" },
    { w: 1024, h: 1800, label: "1024" },
    { w: 820, h: 2600, label: "820" },
  ];
  let ok = true;
  for (const vp of viewports) {
    if (!(await runViewport(page, vp.w, vp.h, vp.label))) ok = false;
  }
  await browser.close();
  process.exit(ok ? 0 : 1);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});