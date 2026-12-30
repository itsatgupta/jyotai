// NEXT-POLISH. Usage: AUDIT_LANG=hi node scripts/visual/in-short-stable.mjs [baseUrl] [outDir]
// The "In short" box must not move the page when it arrives late: its request alone is held back,
// then answered or failed, and nothing beside it may change place. Synthetic birth only. Needs API + Vite.
import { mkdirSync } from "node:fs";
import { chromium } from "playwright";
import { LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "http://localhost:5173/";
const out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
// The longest and a short summary of 112 synthetic charts, and the usual one.
const BIRTHS = [["1990-05-15", "10:30"], ["1986-01-17", "07:25"], ["1979-08-17", "01:25"]];
let failures = 0;
async function run(width, [date, time], fail) {
  const ctx = await browser.newContext({ viewport: { width, height: 844 }, reducedMotion: "reduce" });
  await initLanguage(ctx);
  const page = await ctx.newPage();
  let release;
  const held = new Promise((resolve) => { release = resolve; });
  await page.route("**/api/v1/in-short", async (route) => { await held; await (fail ? route.fulfill({ status: 503, body: "{}" }) : route.continue()); });
  await page.goto(base);
  await makeProfile(page, date, time, "2026-12-30");
  await page.locator(".timeline-mahadashas").waitFor({ timeout: 60000 });
  await page.waitForFunction(() => !document.querySelector(".section-status:not(.error)"), null, { timeout: 60000 });
  await page.evaluate(() => document.fonts.ready);
  const tops = () => page.evaluate(() => Object.fromEntries([".chart-explorer", ".dasha-section", ".timeline-mahadashas", "#house-lords"].map((selector) => [selector, Math.round(document.querySelector(selector).getBoundingClientRect().top + scrollY)])));
  const shot = (name) => out && width === 390 && date === BIRTHS[0][0] ? page.locator("#chart-panel").evaluate((item) => scrollTo(0, item.getBoundingClientRect().top + scrollY - 160)).then(() => page.screenshot({ path: `${out}/${name}-${LANG}-${width}.png` })) : null;
  if (!fail) await shot("in-short-waiting");
  const before = await tops();
  const answered = page.waitForResponse("**/api/v1/in-short");
  release();
  await answered;
  await page.waitForTimeout(500);
  const after = await tops();
  await shot(fail ? "in-short-failed" : "in-short-arrived");
  const moved = Object.fromEntries(Object.keys(before).map((key) => [key, after[key] - before[key]]));
  const text = await page.locator('[data-in-short="chart"] p').innerText().catch(() => null);
  const ok = Object.values(moved).every((by) => by === 0) && (fail || Boolean(text?.length > 100));
  if (!ok) failures += 1;
  console.log(`${ok ? "PASS" : "FAIL"} ${LANG} ${width}px ${date}${fail ? " failed request" : ""} moved ${JSON.stringify(moved)}`);
  await ctx.close();
}
await Promise.all([320, 360, 390, 430, 768, 1440].map(async (width) => { for (const birth of BIRTHS) await run(width, birth, false); }));
await run(390, BIRTHS[0], true);
await browser.close();
process.exit(failures ? 1 : 0);
