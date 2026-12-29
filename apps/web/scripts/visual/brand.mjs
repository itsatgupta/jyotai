// NEXT-V180. Usage: AUDIT_LANG=hi node scripts/visual/brand.mjs [baseUrl] [outDir]
// The logo, the hero, the "Personal consultation" section and every "In short" on phone and desktop
// in both themes: images load, no sideways scroll, the poster only in its own section, each section's
// summary at its top and none left in English in Hindi. Synthetic birth only.
import { chromium } from "playwright";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const out = process.argv[3];
if (out) fs.mkdirSync(out, { recursive: true });
const pin = JSON.parse(fs.readFileSync(new URL("./audit-browser.json", import.meta.url), "utf8"));
const executablePath = process.env.CHROME_PATH ?? path.join(os.homedir(), "Library/Caches/ms-playwright", `chromium_headless_shell-${pin.chromiumRevision}`, "chrome-headless-shell-mac-arm64/chrome-headless-shell");
const browser = await chromium.launch({ executablePath });
const problems = [];
let checks = 0;
const check = (ok, what) => { checks += 1; if (!ok) problems.push(what); };
const shot = async (target, name) => { if (out) await target.screenshot({ path: path.join(out, `${name}-${LANG}.png`) }); };

for (const [device, viewport] of [["desktop", { width: 1440, height: 900 }], ["phone", { width: 390, height: 844 }]]) {
  for (const theme of ["light", "dark"]) {
    const at = `${device}/${theme}`;
    const context = await browser.newContext({ viewport, deviceScaleFactor: 1 });
    const page = await context.newPage();
    await initLanguage(page);
    await page.addInitScript((value) => localStorage.setItem("jyotai-theme", value), theme);
// The place search has no provider in a local run; every other request must answer.
    page.on("response", (response) => { if (response.status() >= 400 && !response.url().includes("/locations/")) problems.push(`${at}: ${response.status()} ${new URL(response.url()).pathname}`); });
    page.on("pageerror", (error) => problems.push(`${at}: ${error.message.slice(0, 120)}`));
    const loaded = async (where) => {
      for (const image of await page.locator("img:visible").all()) { await image.scrollIntoViewIfNeeded(); await image.evaluate((node) => node.decode().catch(() => undefined)); check(await image.evaluate((node) => node.naturalWidth > 0), `${at} ${where}: an image did not load`); }
      check(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), `${at} ${where}: sideways scroll`);
      check(await page.evaluate(() => [...document.querySelectorAll('img[src*="poster"]')].every((node) => node.closest(".consultation-offer"))), `${at} ${where}: the poster outside its section`);
    };
    await page.goto(base); await page.waitForLoadState("networkidle");
    await loaded("home");
    await page.evaluate(() => window.scrollTo(0, 0)); await page.waitForTimeout(150);
    await shot(page, `home-${device}-${theme}`);
    if (theme === "light") await shot(page.locator(".preview-brand"), `logo-${device}`);
    await page.locator(".consultation-offer").scrollIntoViewIfNeeded();
    await shot(page.locator(".consultation-offer"), `consultation-${device}-${theme}`);
    await page.goto(`${base}#about`); await page.waitForTimeout(300);
    check(await page.locator(".about-page .consultation-offer").count() === 1, `${at} about: no consultation section`);
    await loaded("about");
    await page.evaluate(() => window.scrollTo(0, 0));
    if (theme === "light") await shot(page, `about-${device}`);
    await page.goto(base); await page.waitForLoadState("networkidle");
    await makeProfile(page);
    for (const section of ["chart", "dasha", "house-lords", "yogas", "transits"]) {
      const summary = page.locator(`[data-in-short="${section}"]`).first();
      await summary.waitFor({ timeout: 20000 });
      const text = await summary.innerText();
      check(text.startsWith(L("In short")), `${at} ${section}: heading`);
      check(LANG === "en" || /[\u0900-\u097f]/.test(text.slice(12)), `${at} ${section}: not in Hindi`);
      check(await summary.evaluate((node) => node.scrollWidth <= node.clientWidth + 1), `${at} ${section}: overflow`);
      if (theme === "light") await shot(summary, `in-short-${section}-${device}`);
    }
    await loaded("chart page");
    await context.close();
  }
}
await browser.close();
console.log(JSON.stringify({ language: LANG, checks, problems }, null, 1));
process.exit(problems.length ? 1 : 0);
