// NEXT-V150. Usage: AUDIT_LANG=hi node scripts/visual/dasha-timeline.mjs [baseUrl] [outDir]
// The full Dasha timeline on the chart page at 360/390/430 px and 1440 px, light and dark: nine
// Mahadashas of nine Antardashas, one current at each level and open, nothing past the viewport
// with every period open. Synthetic birth only (UTC, 0°, 0°). Needs API + Vite. Exits 1 on a failure.
import { mkdirSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const failures = [];
async function check(width, theme) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  await initLanguage(ctx);
  await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(base);
  await makeProfile(page);
  await page.getByRole("tab", { name: L("Dasha"), exact: true }).click();
  await page.locator(".timeline-mahadashas").waitFor({ timeout: 30000 });
  const state = await page.evaluate(() => ({
    major: document.querySelectorAll(".timeline-mahadasha").length,
    minor: document.querySelectorAll(".timeline-antardasha").length,
    current: document.querySelectorAll('[aria-current="date"]').length,
    open: document.querySelectorAll(".timeline-mahadasha details[open]").length,
  }));
  if (out && theme === "light" && [390, 1440].includes(width)) await page.locator("#dasha").screenshot({ path: `${out}/dasha-timeline-${LANG}-${width}.png` });
  await page.evaluate(() => document.querySelectorAll(".timeline-mahadasha details").forEach((d) => { d.open = true; }));
  const wide = await page.evaluate(() => {
    const limit = document.documentElement.clientWidth;
    return document.documentElement.scrollWidth > limit || [...document.querySelectorAll(".dasha-timeline *")].some((e) => e.getBoundingClientRect().right > limit + 0.5);
  });
  const ok = state.major === 9 && state.minor === 81 && state.current === 2 && state.open === 1 && !wide && !errors.length;
  console.log(`${ok ? "PASS" : "FAIL"} ${width}px ${theme} ${LANG} ${JSON.stringify(state)}${wide ? " OVERFLOW" : ""}${errors.join("; ")}`);
  if (!ok) failures.push(`${width} ${theme}`);
  await ctx.close();
}
await Promise.all([360, 390, 430, 1440].flatMap((width) => ["light", "dark"].map((theme) => check(width, theme))));
await browser.close();
process.exit(failures.length ? 1 : 0);
