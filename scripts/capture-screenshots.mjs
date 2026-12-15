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
  await desktop.close();

  const mobile = await browser.newContext({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 2,
  });
  const mobilePage = await mobile.newPage();
  await mobilePage.goto(baseUrl, { waitUntil: "networkidle" });
  await mobilePage.evaluate(() => document.fonts.ready);
  await mobilePage.waitForTimeout(400);
  const heroSitePath = path.join(outDir, "mobile-hero-site-390.png");
  await mobilePage.locator(".cv-mobile-hero-art").screenshot({ path: heroSitePath });
  await mobilePage.screenshot({ path: path.join(outDir, "portfolio-mobile-390.png"), fullPage: true });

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

  await mobile.close();

  await browser.close();

  const { spawnSync } = await import("child_process");
  const cmp = spawnSync(
    "python3",
    [path.join(__dirname, "build-mobile-hero-comparison.py"), outDir, path.join(root, "assets/mobile-cv/hero-page1.png")],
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