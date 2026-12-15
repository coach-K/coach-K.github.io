import { chromium } from "playwright";
import { mkdir } from "fs/promises";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..");
const outDir = path.join(root, "docs/screenshots");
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
      const scale = w / CV_W;
      inner.style.transform = `scale(${scale})`;
      inner.style.transformOrigin = "top left";
    });
  });
}

async function screenshotPage(page, viewport, name) {
  await page.setViewportSize(viewport);
  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await applyCvScale(page);
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(outDir, name), fullPage: true });
}

async function main() {
  await mkdir(outDir, { recursive: true });
  const browser = await chromium.launch();

  const desktop = await browser.newPage();
  await screenshotPage(desktop, { width: 1440, height: 2200 }, "portfolio-desktop-1440.png");
  await screenshotPage(desktop, { width: 820, height: 2600 }, "portfolio-tablet-820.png");

  await desktop.setViewportSize({ width: 1440, height: 1200 });
  await desktop.goto(baseUrl, { waitUntil: "networkidle" });
  await desktop.evaluate(() => document.fonts.ready);
  await applyCvScale(desktop);
  await desktop.waitForTimeout(400);
  await desktop.locator(".page-1 .cv-page-inner").screenshot({ path: path.join(outDir, "site-page1-crop-1440.png") });
  await desktop.locator(".page-2 .cv-page-inner").screenshot({ path: path.join(outDir, "site-page2-crop-1440.png") });
  await desktop.locator(".page-2 .cv-page-inner").screenshot({ path: path.join(outDir, "page2-full-1440.png") });

  await desktop.setViewportSize({ width: 820, height: 2600 });
  await desktop.goto(baseUrl, { waitUntil: "networkidle" });
  await desktop.evaluate(() => document.fonts.ready);
  await applyCvScale(desktop);
  await desktop.waitForTimeout(400);
  await desktop.locator(".page-2 .cv-page-inner").screenshot({ path: path.join(outDir, "page2-full-820.png") });

  await desktop.setViewportSize({ width: 1440, height: 2200 });
  await desktop.goto(baseUrl, { waitUntil: "networkidle" });
  await desktop.evaluate(() => document.fonts.ready);
  await applyCvScale(desktop);
  await desktop.locator(".page-2").scrollIntoViewIfNeeded();
  await desktop.waitForTimeout(400);

  const page2Inner = await desktop.locator(".page-2 .cv-page-inner").boundingBox();
  if (page2Inner) {
    const bottomTop = page2Inner.y + page2Inner.height * 0.62;
    const bottomHeight = page2Inner.height * 0.38;
    await desktop.screenshot({
      path: path.join(outDir, "page2-bottom-1440.png"),
      clip: {
        x: page2Inner.x,
        y: bottomTop,
        width: page2Inner.width,
        height: Math.ceil(bottomHeight),
      },
    });
  }

  await desktop.locator(".page-2").scrollIntoViewIfNeeded();
  await desktop.waitForTimeout(200);
  const eduClip1440 = await desktop.locator(".page-2 .cv-page-inner").boundingBox();
  if (eduClip1440) {
    const top = eduClip1440.y + eduClip1440.height * 0.36;
    const height = eduClip1440.height * 0.48;
    await desktop.screenshot({
      path: path.join(outDir, "education-1440.png"),
      clip: {
        x: eduClip1440.x,
        y: top,
        width: eduClip1440.width,
        height: Math.ceil(height),
      },
    });
  }

  const zoomCtx = await browser.newContext({
    viewport: { width: 1440, height: 2200 },
    deviceScaleFactor: 2,
  });
  const zoomPage = await zoomCtx.newPage();
  await zoomPage.goto(baseUrl, { waitUntil: "networkidle" });
  await zoomPage.evaluate(() => document.fonts.ready);
  await applyCvScale(zoomPage);
  await zoomPage.locator(".page-2").scrollIntoViewIfNeeded();
  await zoomPage.waitForTimeout(400);
  const eduFlowClip = await zoomPage.evaluate(() => {
    const inner = document.querySelector(".page-2 .cv-page-inner");
    if (!inner) return null;
    const r = inner.getBoundingClientRect();
    const scale = r.width / 612;
    const pad = 10 * scale;
    const left = 294.19;
    const top = 317;
    const width = 304.39;
    const height = 452;
    return {
      x: r.left + left * scale - pad,
      y: r.top + top * scale - pad,
      width: width * scale + pad * 2,
      height: height * scale + pad * 2,
    };
  });
  if (eduFlowClip) {
    await zoomPage.screenshot({
      path: path.join(outDir, "education-zoom-1440.png"),
      clip: eduFlowClip,
    });
  }

  const compareClips = await zoomPage.evaluate(() => {
    const inner = document.querySelector(".page-2 .cv-page-inner");
    if (!inner) return null;
    const scale = inner.getBoundingClientRect().width / 612;
    const box = (left, top, width, height) => {
      const r = inner.getBoundingClientRect();
      return {
        x: r.left + left * scale,
        y: r.top + top * scale,
        width: width * scale,
        height: height * scale,
      };
    };
    const andelaLi = document.querySelector("#pf2 .cv-edu-bul li");
    const andela = andelaLi?.getBoundingClientRect();
    const andelaClip = andela
      ? {
          x: andela.x - 12 * scale,
          y: andela.y - 8 * scale,
          width: andela.width + 24 * scale,
          height: andela.height * 4 + 16 * scale,
        }
      : null;
    return {
      keztrip: box(286, 138, 316, 92),
      andela: andelaClip,
    };
  });
  if (compareClips?.keztrip && compareClips?.andela) {
    const ktPath = path.join(outDir, "_keztrip-bul-tmp.png");
    const adPath = path.join(outDir, "_andela-bul-tmp.png");
    await zoomPage.screenshot({ path: ktPath, clip: compareClips.keztrip });
    await zoomPage.screenshot({ path: adPath, clip: compareClips.andela });
    const { spawnSync } = await import("child_process");
    const stitch = spawnSync(
      "python3",
      [
        path.join(__dirname, "stitch-side-by-side.py"),
        ktPath,
        adPath,
        path.join(outDir, "keztrip-vs-andela-zoom.png"),
      ],
      { stdio: "inherit", cwd: root },
    );
    if (stitch.status !== 0) {
      console.warn("keztrip-vs-andela-zoom.png stitch skipped");
    } else {
      const { unlinkSync } = await import("fs");
      try {
        unlinkSync(ktPath);
        unlinkSync(adPath);
      } catch {
        /* ignore */
      }
    }
  }

  await zoomCtx.close();

  await desktop.goto(`${baseUrl}contact/`, { waitUntil: "networkidle" });
  await desktop.waitForTimeout(300);
  await desktop.screenshot({ path: path.join(outDir, "contact-1440.png"), fullPage: true });

  await desktop.close();

  const mobile = await browser.newContext({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 2,
  });
  const mobilePage = await mobile.newPage();
  await mobilePage.goto(baseUrl, { waitUntil: "networkidle" });
  await mobilePage.evaluate(() => document.fonts.ready);
  await mobilePage.waitForTimeout(400);
  await mobilePage.locator(".cv-mobile-hero").screenshot({
    path: path.join(outDir, "mobile-hero-390.png"),
  });
  const execPanel = mobilePage.locator("section.cv-mobile-panel").first();
  await execPanel.scrollIntoViewIfNeeded();
  await mobilePage.waitForTimeout(200);
  await execPanel.screenshot({
    path: path.join(outDir, "mobile-exec-summary-390.png"),
  });
  await mobilePage.locator(".cv-mobile-panel--tail").screenshot({
    path: path.join(outDir, "mobile-achievements-390.png"),
  });
  await mobilePage.screenshot({ path: path.join(outDir, "portfolio-mobile-390.png"), fullPage: true });
  await mobilePage.goto(`${baseUrl}contact/`, { waitUntil: "networkidle" });
  await mobilePage.waitForTimeout(300);
  await mobilePage.screenshot({ path: path.join(outDir, "contact-390.png"), fullPage: true });

  const topClip390 = await mobilePage.evaluate(() => {
    const prose = document.querySelector(".cv-mobile-panel-prose--center");
    if (!prose) return null;
    const lh = parseFloat(getComputedStyle(prose).lineHeight) || 24;
    const end = prose.getBoundingClientRect().top + lh * 3;
    return { x: 0, y: 0, width: document.documentElement.clientWidth, height: Math.ceil(end) };
  });
  if (topClip390) {
    await mobilePage.screenshot({ path: path.join(outDir, "mobile-top-390.png"), clip: topClip390 });
  }

  const page2Region = await mobilePage.evaluate(() => {
    const headings = [...document.querySelectorAll(".cv-mobile-h")];
    const vol = headings.find((h) => /volunteer/i.test(h.textContent || ""));
    const achPanel = document.querySelector(".cv-mobile-panel--tail");
    if (!vol || !achPanel) return null;
    const dpr = window.devicePixelRatio || 1;
    const top = vol.getBoundingClientRect().top + window.scrollY - 4;
    const bottom = achPanel.getBoundingClientRect().bottom + window.scrollY + 8;
    const height = bottom - top;
    if (height < 80) return null;
    return {
      top,
      height,
      width: document.documentElement.clientWidth,
      dpr,
    };
  });
  await mobilePage.evaluate(() => {
    const headings = [...document.querySelectorAll(".cv-mobile-h")];
    const schools = headings.find((h) => /schools attended/i.test(h.textContent || ""));
    schools?.scrollIntoView({ block: "start" });
  });
  await mobilePage.waitForTimeout(300);
  const eduClip390 = await mobilePage.evaluate(() => {
    const headings = [...document.querySelectorAll(".cv-mobile-h")];
    const schools = headings.find((h) => /schools attended/i.test(h.textContent || ""));
    const volunteer = headings.find((h) => /volunteer/i.test(h.textContent || ""));
    if (!schools || !volunteer) return null;
    const top = Math.max(0, schools.getBoundingClientRect().top - 8);
    const bottom = volunteer.getBoundingClientRect().top + 12;
    const height = bottom - top;
    if (height < 40) return null;
    return {
      x: 0,
      y: top,
      width: document.documentElement.clientWidth,
      height: Math.ceil(height),
    };
  });
  if (eduClip390) {
    await mobilePage.screenshot({
      path: path.join(outDir, "education-390.png"),
      clip: eduClip390,
    });
  }

  if (page2Region) {
    const fullTmp = path.join(outDir, "_mobile-full-390-tmp.png");
    await mobilePage.screenshot({ path: fullTmp, fullPage: true });
    const { spawnSync } = await import("child_process");
    const crop = spawnSync(
      "python3",
      [
        path.join(__dirname, "crop-screenshot.py"),
        fullTmp,
        path.join(outDir, "mobile-page2-cap-390.png"),
        "0",
        String(Math.floor(page2Region.top * page2Region.dpr)),
        String(Math.floor(page2Region.width * page2Region.dpr)),
        String(Math.floor(page2Region.height * page2Region.dpr)),
      ],
      { stdio: "inherit", cwd: root },
    );
    if (crop.status !== 0) {
      console.warn("mobile-page2-cap-390.png crop skipped");
    }
  }

  const mobile360 = await browser.newContext({
    viewport: { width: 360, height: 800 },
    deviceScaleFactor: 2,
  });
  const mobile360Page = await mobile360.newPage();
  await mobile360Page.goto(baseUrl, { waitUntil: "networkidle" });
  await mobile360Page.evaluate(() => document.fonts.ready);
  await mobile360Page.waitForTimeout(400);
  await mobile360Page.screenshot({ path: path.join(outDir, "portfolio-mobile-360.png"), fullPage: true });
  await mobile360.close();

  for (const width of [360, 390, 430]) {
    const ctx = await browser.newContext({ viewport: { width, height: 800 }, deviceScaleFactor: 2 });
    const pg = await ctx.newPage();
    await pg.goto(baseUrl, { waitUntil: "networkidle" });
    await pg.waitForTimeout(200);
    const issues = await pg.evaluate(() => {
      const out = { overflow: false, caps: [] };
      out.overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
      const vw = document.documentElement.clientWidth;
      for (const panel of document.querySelectorAll("section.cv-mobile-panel")) {
        const cap = panel.querySelector(".cv-mobile-panel-cap");
        if (!cap) continue;
        const capW = cap.getBoundingClientRect().width;
        const panelW = panel.getBoundingClientRect().width;
        if (Math.abs(capW - panelW) > 1.5 || Math.abs(capW - vw) > 1.5) {
          out.caps.push({ capW, panelW, vw });
        }
      }
      return out;
    });
    if (issues.overflow) {
      console.error(`FAIL: horizontal scroll at viewport ${width}px`);
      process.exitCode = 1;
    }
    if (issues.caps.length) {
      console.error(`FAIL: panel cap width mismatch at ${width}px`, issues.caps);
      process.exitCode = 1;
    }
    await ctx.close();
  }

  await mobile.close();

  await browser.close();

  const { spawnSync } = await import("child_process");
  const cmp = spawnSync(
    "python3",
    [path.join(__dirname, "build-mobile-hero-comparison.py"), outDir],
    { stdio: "inherit", cwd: root },
  );
  if (cmp.status !== 0) {
    console.warn("Hero comparison image skipped (build-mobile-hero-comparison.py failed)");
  }

  console.log("Done:", outDir);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});