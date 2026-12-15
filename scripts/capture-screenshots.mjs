import { chromium } from "playwright";
import { mkdir } from "fs/promises";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..");
const outDir = path.join(root, "docs/screenshots");
const baseUrl = process.env.CV_BASE_URL || "http://127.0.0.1:8765/";

async function screenshotPage(page, viewport, name) {
  await page.setViewportSize(viewport);
  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(outDir, name), fullPage: true });
}

async function main() {
  await mkdir(outDir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await screenshotPage(page, { width: 1440, height: 2200 }, "portfolio-desktop-1440.png");
  await screenshotPage(page, { width: 820, height: 2600 }, "portfolio-tablet-820.png");
  await screenshotPage(page, { width: 390, height: 4200 }, "portfolio-mobile-390.png");

  await page.setViewportSize({ width: 1440, height: 1200 });
  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(400);
  await page.locator(".page-1 .cv-page-inner").screenshot({ path: path.join(outDir, "site-page1-crop-1440.png") });
  await page.locator(".page-2 .cv-page-inner").screenshot({ path: path.join(outDir, "site-page2-crop-1440.png") });

  await browser.close();
  console.log("Done:", outDir);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});