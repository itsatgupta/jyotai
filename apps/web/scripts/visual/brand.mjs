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
    if (out) await page.screenshot({ path: path.join(out, `home-full-${device}-${theme}-${LANG}.png`), fullPage: true });
    await shot(page.locator(".preview-brand"), `wordmark-${device}-${theme}`);
    // NEXT-V181: the wordmark's size and contrast, the large name, no breadcrumb, the tab's title.
    const mark = await page.locator(".preview-brand svg").boundingBox();
    check(mark && mark.height >= (device === "desktop" ? 28 : 22) && mark.x < 60 && mark.y < 60, `${at}: the wordmark is ${JSON.stringify(mark)}`);
    const contrast = await page.evaluate(() => {
      const canvas = Object.assign(document.createElement("canvas"), { width: 1, height: 1 }).getContext("2d", { willReadFrequently: true });
      const rgba = (colour) => { canvas.clearRect(0, 0, 1, 1); canvas.fillStyle = colour; canvas.fillRect(0, 0, 1, 1); return [...canvas.getImageData(0, 0, 1, 1).data]; };
      const light = (c) => c.slice(0, 3).map((v) => { const x = v / 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; }).reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
      let node = document.querySelector(".preview-brand"); let ground = [0, 0, 0, 0];
      while (node && ground[3] < 255) { ground = rgba(getComputedStyle(node).backgroundColor); node = node.parentElement; }
      const g = light(ground);
      return [...document.querySelectorAll(".preview-brand svg stop")].map((stop) => { const s = light(rgba(getComputedStyle(stop).stopColor)); return (Math.max(s, g) + 0.05) / (Math.min(s, g) + 0.05); });
    });
    check(contrast.length >= 2 && contrast.every((ratio) => ratio >= 3), `${at}: wordmark contrast ${contrast}`);
    check((await page.locator(".hero-name").innerText()) === L("AstroAtul"), `${at}: the hero's name`);
    check(parseFloat(await page.locator(".hero-name").evaluate((node) => getComputedStyle(node).fontSize)) >= 40, `${at}: the hero's name is small`);
    // NEXT-V182: the wheel is there, turning, and clear of the hero's text.
    const wheel = await page.locator(".brand-hero .orbit-art").boundingBox();
    const clear = await page.evaluate(() => { const at = document.querySelector(".brand-hero .orbit-art").getBoundingClientRect(); return [...document.querySelectorAll(".hero-copy > *")].every((node) => { const range = document.createRange(); range.selectNodeContents(node); return [...range.getClientRects()].every((box) => box.right < at.left || box.bottom < at.top); }); });
    check(wheel && wheel.width >= 280 && clear, `${at}: the wheel ${JSON.stringify(wheel)} meets the text`);
    check(await page.locator('.orbit-art[data-auto-rotation="playing"]').count() === 1, `${at}: the wheel stands still`);
    // NEXT-V183: "What you get": after the hero on a phone; on desktop in the panel's left column, beside the card.
    const list = await page.evaluate(() => {
      const box = (selector) => { const { left, right, top, bottom } = document.querySelector(selector).getBoundingClientRect(); return { left, right, top, bottom }; };
      const lines = [...document.querySelectorAll(".what-you-get li")];
      return { hero: box(".brand-hero"), list: box(".what-you-get"), intro: box("#birth-profile .section-intro"), card: box("#birth-profile .birth-card"), icons: lines.filter((line) => line.querySelector("svg")).length, wrapped: lines.filter((line) => { const range = document.createRange(); range.selectNodeContents(line.querySelector("span")); return new Set([...range.getClientRects()].map((rect) => Math.round(rect.top))).size > 1; }).length };
    });
    check(list.icons === 13 && list.wrapped === 0, `${at}: what you get: ${list.icons} icons, ${list.wrapped} lines wrap`);
    check(list.list.top >= list.hero.bottom && (device === "desktop" ? list.list.right < list.card.left && list.list.top >= list.intro.bottom && list.list.top < list.card.bottom : list.list.bottom <= list.intro.top), `${at}: what you get stands wrong ${JSON.stringify(list)}`);
    // NEXT-V183: the wheel pauses out of view, and goes on in view.
    await page.locator(".preview-footer").scrollIntoViewIfNeeded(); await page.waitForTimeout(200);
    check(await page.locator(".orbit-auto").evaluate((node) => node.getAnimations().every((item) => item.playState === "paused")), `${at}: the wheel turns out of view`);
    await page.locator(".brand-hero .orbit-art").scrollIntoViewIfNeeded(); await page.waitForTimeout(200);
    check(await page.locator(".orbit-auto").evaluate((node) => node.getAnimations().some((item) => item.playState === "running")), `${at}: the wheel does not go on`);
    // ... and is a still picture without controls when the reader asks for reduced motion.
    await page.emulateMedia({ reducedMotion: "reduce" }); await page.waitForTimeout(200);
    const still = await page.evaluate(() => ({ controls: document.querySelectorAll(".orbit-controls, .brand-hero .orbit-auto").length, moving: document.querySelector(".brand-hero").getAnimations({ subtree: true }).length, width: document.querySelector(".brand-hero .orbit-still svg")?.getBoundingClientRect().width ?? 0 }));
    check(still.controls === 0 && still.moving === 0 && still.width >= 280, `${at}: reduced motion ${JSON.stringify(still)}`);
    if (theme === "dark") { await page.evaluate(() => window.scrollTo(0, 0)); await shot(page.locator(".brand-hero"), `reduced-motion-${device}`); }
    await page.emulateMedia({ reducedMotion: "no-preference" });
    check((await page.title()).startsWith("AstroAtul · "), `${at}: the tab's title`);
    check(!/PERSONAL ATLAS|WELCOME/.test(await page.locator("body").innerText()), `${at}: the breadcrumb`);
    await page.locator(".consultation-offer").scrollIntoViewIfNeeded();
    await shot(page.locator(".consultation-offer"), `consultation-${device}-${theme}`);
    await page.goto(`${base}#about`); await page.waitForTimeout(300);
    check(await page.locator(".about-page .consultation-offer").count() === 1, `${at} about: no consultation section`);
    await loaded("about");
    await page.evaluate(() => window.scrollTo(0, 0));
    if (theme === "light") await shot(page, `about-${device}`);
    await page.goto(base); await page.waitForLoadState("networkidle");
    await makeProfile(page);
    // NEXT-V183: a new chart opens at its results and stays there while the sections below load; the
    // overview's blocks take the full width, no planet card is cut, and titles stand under their labels.
    await page.locator('[data-in-short="transits"]').first().waitFor({ timeout: 20000 });
    const opened = await page.evaluate(() => {
      const width = (node) => node.getBoundingClientRect().width;
      const overview = document.querySelector(".overview");
      return {
        top: document.querySelector("#dashboard").getBoundingClientRect().top,
        focus: document.activeElement?.id,
        narrow: [...overview.children].filter((node) => width(node) < width(overview) - 2).map((node) => node.className),
        cut: [...document.querySelectorAll(".planet-card")].filter((card) => { const range = document.createRange(); range.selectNodeContents(card.querySelector(".planet-card-copy")); return [...range.getClientRects()].some((box) => box.right > card.getBoundingClientRect().right - 2); }).length,
        apart: [...document.querySelectorAll(".workspace-title")].filter((title) => title.checkVisibility() && Math.abs(title.querySelector("h2").getBoundingClientRect().left - title.firstElementChild.getBoundingClientRect().left) > 2).length,
      };
    });
    check(opened.top >= 0 && opened.top < viewport.height / 3 && opened.focus === "profile-heading", `${at}: a new chart opens at ${JSON.stringify(opened)}`);
    check(opened.narrow.length === 0 && opened.cut === 0 && opened.apart === 0, `${at}: the chart page is out of place ${JSON.stringify(opened)}`);
    await shot(page, `chart-opens-${device}-${theme}`);
    await shot(page.locator(".workspace"), `chart-overview-${device}-${theme}`);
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
