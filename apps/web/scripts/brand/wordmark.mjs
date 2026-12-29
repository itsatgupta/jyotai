// NEXT-V181. Usage: node scripts/brand/wordmark.mjs   (from apps/web)
// Writes the wordmark's files from src/lib/wordmark.ts and the gold of src/theme/tokens.css: SVG and
// PNG (transparent) for dark and light grounds, the PDF's two copies, the app's icons (the logo's O with its star) and the picture shown when the
// site is shared (the owner's green artwork, cropped clear of the image tool's grey star).
import { chromium } from "playwright";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { WORDMARK_BOX, WORDMARK_PATH, WORDMARK_RATIO, WORDMARK_STROKE } from "../../src/lib/wordmark.ts";

const web = fileURLToPath(new URL("../../", import.meta.url));
const brand = path.join(web, "public/brand");
const pdf = path.join(web, "../api/src/astrologer/assets/brand");
const tokens = fs.readFileSync(path.join(web, "src/theme/tokens.css"), "utf8");
const [light, dark] = tokens.split(/\n(?=\[data-theme="dark"\])/);
const gold = (block, end) => tokens.match(new RegExp(`${block.match(new RegExp(`--ui-wordmark-${end}: var\\((--[a-z0-9-]+)\\)`))[1]}: (#[0-9a-f]{6})`))[1];
const { x, y, width, height } = WORDMARK_BOX;
const svg = (block) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${x} ${y} ${width} ${height}" width="${width}" height="${height}" role="img" aria-label="AstroAtul"><defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="168"><stop offset="0" stop-color="${gold(block, "from")}"/><stop offset="1" stop-color="${gold(block, "to")}"/></linearGradient></defs><path d="${WORDMARK_PATH}" fill="none" stroke="url(#g)" stroke-width="${WORDMARK_STROKE}"/></svg>`;

const pin = JSON.parse(fs.readFileSync(new URL("../visual/audit-browser.json", import.meta.url), "utf8"));
const executablePath = process.env.CHROME_PATH ?? path.join(os.homedir(), "Library/Caches/ms-playwright", `chromium_headless_shell-${pin.chromiumRevision}`, "chrome-headless-shell-mac-arm64/chrome-headless-shell");
const browser = await chromium.launch({ executablePath });
const page = await browser.newPage();
const png = async (markup, wide, file) => {
  const tall = Math.round(wide / WORDMARK_RATIO);
  await page.setViewportSize({ width: wide, height: tall });
  await page.setContent(`<style>*{margin:0}svg{display:block;width:${wide}px;height:${tall}px}</style>${markup}`);
  await page.screenshot({ path: file, omitBackground: true });
};
for (const [ground, block] of [["dark", dark], ["light", light]]) {
  const markup = svg(block);
  fs.writeFileSync(path.join(brand, `astroatul-wordmark-on-${ground}.svg`), `${markup}\n`);
  for (const wide of [480, 1600]) await png(markup, wide, path.join(brand, `astroatul-wordmark-on-${ground}-${wide}.png`));
  await png(markup, ground === "dark" ? 1400 : 700, path.join(pdf, `wordmark-on-${ground}.png`));
}
// The icon: the logo's round O, and its star drawn slim enough to leave the O whole at 32 px.
const star = (long, waist) => `M256 ${256 - long}Q${256 + waist} ${256 - waist} ${256 + long} 256Q${256 + waist} ${256 + waist} 256 ${256 + long}Q${256 - waist} ${256 + waist} ${256 - long} 256Q${256 - waist} ${256 - waist} 256 ${256 - long}Z`;
const icon = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs><linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b3a38"/><stop offset="1" stop-color="#04171b"/></linearGradient><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${gold(dark, "from")}"/><stop offset="1" stop-color="${gold(dark, "to")}"/></linearGradient></defs><rect width="512" height="512" fill="url(#b)"/><circle cx="256" cy="256" r="168" fill="none" stroke="url(#g)" stroke-width="44"/><path d="${star(138, 20)}" fill="#fff3cf"/></svg>`;
fs.writeFileSync(path.join(web, "public/favicon.svg"), `${icon}\n`);
for (const [file, side] of [["favicon-32.png", 32], ["apple-touch-icon.png", 180], ["icon-192.png", 192], ["icon-512.png", 512]]) {
  await page.setViewportSize({ width: side, height: side });
  await page.setContent(`<style>*{margin:0}svg{display:block;width:${side}px;height:${side}px}</style>${icon}`);
  await page.screenshot({ path: path.join(web, "public", file) });
}
const art = fs.readFileSync(path.join(brand, "astroatul-logo.png")).toString("base64");
await page.setViewportSize({ width: 1200, height: 630 });
await page.setContent(`<style>*{margin:0}body{width:1200px;height:630px;background:url(data:image/png;base64,${art}) 0 -286px/1200px auto}</style>`);
await page.screenshot({ path: path.join(web, "public/brand/astroatul-share.jpg"), type: "jpeg", quality: 88 });
await browser.close();
