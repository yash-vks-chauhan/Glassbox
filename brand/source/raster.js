// Rasterise an SVG or HTML file to PNG with Chromium (exact; outlined SVGs need no fonts).
// usage: node raster.js <input.svg|html> <out.png> <width> <height> [scale] [transparent:1|0]
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");

(async () => {
  const [input, out, w, h, scale = "1", transparent = "1"] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({
    viewport: { width: Number(w), height: Number(h) },
    deviceScaleFactor: Number(scale),
  });
  let target = path.resolve(input);
  let tmp = null;
  if (input.endsWith(".svg")) {
    // A file:// page may load a sibling file:// image; about:blank may not.
    tmp = path.join(path.dirname(target), `.raster-${process.pid}.html`);
    fs.writeFileSync(
      tmp,
      `<!doctype html><html><head><style>html,body{margin:0;background:transparent}</style></head>` +
        `<body><img src="${path.basename(target)}" style="display:block;width:${w}px;height:${h}px"></body></html>`,
    );
    target = tmp;
  }
  await page.goto("file://" + target);
  await page.waitForLoadState("load");
  await page.waitForTimeout(300);
  await page.screenshot({
    path: out,
    omitBackground: transparent === "1",
    clip: { x: 0, y: 0, width: Number(w), height: Number(h) },
  });
  await browser.close();
  if (tmp) fs.unlinkSync(tmp);
})();
