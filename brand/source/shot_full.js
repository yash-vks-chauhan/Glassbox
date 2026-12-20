// Full-page screenshot of a local HTML file at 1600 px wide.
// usage: node shot_full.js <page.html> <out.png> [scale]
const { chromium } = require("playwright");
const path = require("node:path");

(async () => {
  const [input, out, scale = "1"] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: Number(scale) });
  await page.goto("file://" + path.resolve(input));
  await page.waitForLoadState("load");
  await page.waitForTimeout(500);
  await page.screenshot({ path: out, fullPage: true });
  await browser.close();
})();
