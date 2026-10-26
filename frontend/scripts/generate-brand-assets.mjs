// Generates the CropValue brand assets from the supplied logo (public/logo.png, 2132x738).
// Everything runs locally in a headless Chromium canvas (Playwright is already a dev
// dependency); no image service or new package is used.
//
//   cd frontend && node scripts/generate-brand-assets.mjs
//
// Outputs (public/):
//   brand/cropvalue-mark.webp     emblem only, transparent background, 128x128 (navbar, footer, auth cards)
//   brand/cropvalue-logo.webp     emblem + wordmark + tagline, 1200 px wide (README / documentation)
//   favicon-16.png, favicon-32.png, favicon.ico   emblem, transparent background
//   apple-touch-icon.png          emblem on the logo's cream background, 180x180
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "public");
const source = "data:image/png;base64," + readFileSync(join(root, "logo.png")).toString("base64");

// Regions measured on the supplied 2132x738 logo (non-background bounding boxes):
// emblem x 114-479 / y 167-603; wordmark + tagline x 536-1805 / y 222-569; app icon x 1887-2048.
const EMBLEM = { x: 58, y: 147, size: 476 }; // square around the emblem with ~20 px margin
const FULL = { x: 84, y: 137, w: 1752, h: 496 }; // emblem + wordmark + tagline, without the app icon

const browser = await chromium.launch();
const page = await browser.newPage();
const images = await page.evaluate(
  async ({ source, EMBLEM, FULL }) => {
    const img = new Image();
    img.src = source;
    await img.decode();

    const canvas = (w, h) => {
      const c = document.createElement("canvas");
      c.width = w;
      c.height = h;
      return c;
    };

    // Crop a region and scale it down in halving steps (sharper than a single big downscale).
    const crop = (x, y, w, h, outW, outH) => {
      let c = canvas(w, h);
      c.getContext("2d").drawImage(img, x, y, w, h, 0, 0, w, h);
      while (c.width / 2 >= outW) {
        const n = canvas(Math.round(c.width / 2), Math.round(c.height / 2));
        const g = n.getContext("2d");
        g.imageSmoothingQuality = "high";
        g.drawImage(c, 0, 0, n.width, n.height);
        c = n;
      }
      const out = canvas(outW, outH);
      const g = out.getContext("2d");
      g.imageSmoothingQuality = "high";
      g.drawImage(c, 0, 0, outW, outH);
      return out;
    };

    // Make the cream background transparent: flood-fill from the edges through near-background
    // pixels, giving anti-aliased edge pixels partial transparency (colour un-blended from cream).
    const knockOut = (c) => {
      const g = c.getContext("2d");
      const { width: W, height: H } = c;
      const data = g.getImageData(0, 0, W, H);
      const d = data.data;
      const bg = [d[0], d[1], d[2]];
      const dist = (i) => Math.abs(d[i] - bg[0]) + Math.abs(d[i + 1] - bg[1]) + Math.abs(d[i + 2] - bg[2]);
      const seen = new Uint8Array(W * H);
      const queue = [];
      for (let x = 0; x < W; x++) queue.push(x, (H - 1) * W + x);
      for (let y = 0; y < H; y++) queue.push(y * W, y * W + W - 1);
      while (queue.length) {
        const p = queue.pop();
        if (seen[p]) continue;
        seen[p] = 1;
        const i = p * 4;
        const diff = dist(i);
        if (diff > 90) continue; // part of the artwork
        const a = Math.max(0, Math.min(1, (diff - 10) / 80));
        if (a > 0) for (let k = 0; k < 3; k++) d[i + k] = Math.round(Math.max(0, Math.min(255, (d[i + k] - bg[k] * (1 - a)) / a)));
        d[i + 3] = Math.round(a * 255);
        if (diff > 40) continue; // only spread through clearly-background pixels
        const x = p % W, y = (p - x) / W;
        if (x > 0) queue.push(p - 1);
        if (x < W - 1) queue.push(p + 1);
        if (y > 0) queue.push(p - W);
        if (y < H - 1) queue.push(p + W);
      }
      g.putImageData(data, 0, 0);
      return c;
    };

    const png = (c) => c.toDataURL("image/png").split(",")[1];
    const webp = (c, q) => c.toDataURL("image/webp", q).split(",")[1];
    const mark = (size) => knockOut(crop(EMBLEM.x, EMBLEM.y, EMBLEM.size, EMBLEM.size, size, size));

    // Apple touch icon: the emblem on the logo's own cream background, with padding.
    const touch = canvas(180, 180);
    const tg = touch.getContext("2d");
    tg.fillStyle = "#fdfcf8";
    tg.fillRect(0, 0, 180, 180);
    tg.imageSmoothingQuality = "high";
    tg.drawImage(mark(152), 14, 14);

    return {
      mark128: webp(mark(128), 0.9),
      fav32: png(mark(32)),
      fav16: png(mark(16)),
      touch: png(touch),
      full: webp(crop(FULL.x, FULL.y, FULL.w, FULL.h, 1200, Math.round((FULL.h * 1200) / FULL.w)), 0.88),
    };
  },
  { source, EMBLEM, FULL },
);
await browser.close();

const buf = (b64) => Buffer.from(b64, "base64");
mkdirSync(join(root, "brand"), { recursive: true });
writeFileSync(join(root, "brand", "cropvalue-mark.webp"), buf(images.mark128));
writeFileSync(join(root, "brand", "cropvalue-logo.webp"), buf(images.full));
writeFileSync(join(root, "favicon-32.png"), buf(images.fav32));
writeFileSync(join(root, "favicon-16.png"), buf(images.fav16));
writeFileSync(join(root, "apple-touch-icon.png"), buf(images.touch));

// favicon.ico holding the 16 and 32 px PNGs (PNG-in-ICO, supported by all current browsers).
const entries = [
  [16, buf(images.fav16)],
  [32, buf(images.fav32)],
];
const header = Buffer.alloc(6 + 16 * entries.length);
header.writeUInt16LE(0, 0);
header.writeUInt16LE(1, 2);
header.writeUInt16LE(entries.length, 4);
let offset = header.length;
entries.forEach(([size, data], n) => {
  const e = 6 + n * 16;
  header.writeUInt8(size, e);
  header.writeUInt8(size, e + 1);
  header.writeUInt16LE(1, e + 4); // colour planes
  header.writeUInt16LE(32, e + 6); // bits per pixel
  header.writeUInt32LE(data.length, e + 8);
  header.writeUInt32LE(offset, e + 12);
  offset += data.length;
});
writeFileSync(join(root, "favicon.ico"), Buffer.concat([header, ...entries.map(([, data]) => data)]));
console.log("brand assets written to", root);
