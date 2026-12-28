// NEXT-V160. Usage: AUDIT_LANG=hi node scripts/visual/house-lords.mjs [baseUrl] [outDir]
// "Your house lords" on the chart page, at 360/390/430 px and 1440 px, light and dark: twelve lords
// in order, each with its placement line and either labelled readings or "No approved reading"; no
// sentence of a reading twice; the page's language; nothing wider than the page. Synthetic birth
// only. Needs API + Vite.
import { mkdirSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const none = LANG === "hi" ? "कोई स्वीकृत पाठ नहीं" : "No approved reading";
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const failures = [];
async function run(width, theme) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  await initLanguage(ctx);
  await ctx.addInitScript((value) => localStorage.setItem("jyotai-theme", value), theme);
  const page = await ctx.newPage();
  await page.goto(base);
  await makeProfile(page, "1990-05-15", "10:30", "2026-12-28");
  const section = page.locator("#house-lords");
  await section.locator(".house-lord").first().waitFor({ timeout: 60000 });
  const heading = (await section.locator("h2").textContent()).trim();
  const report = await section.evaluate((node, absent) => {
    const lords = [...node.querySelectorAll(".house-lord")];
    const sentences = [...node.querySelectorAll(".house-lord-reading p")].flatMap((p) => p.textContent.split(/(?<=[.!?।])\s+(?=[^a-z\d\s])/));
    return {
      lords: lords.map((lord) => Number(lord.dataset.house)).join(","),
      readings: node.querySelectorAll(".house-lord-reading").length,
      unlabelled: [...node.querySelectorAll(".house-lord-reading")].filter((item) => !item.querySelector(".provisional-badge")?.textContent.trim()).length,
      incomplete: lords.filter((lord) => !lord.querySelector("h3")?.textContent.trim() || Boolean(lord.querySelector(".house-lord-reading")) === (lord.querySelector(".house-lord-none")?.textContent === absent)).length,
      repeats: sentences.length - new Set(sentences).size,
      english: [...node.querySelectorAll("h3, p")].filter((item) => item.lang === "en" || !/[\u0900-\u097f]/.test(item.textContent)).length,
    };
  }, none);
  const wide = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
  const ok = heading === L("Your house lords") && report.lords === "1,2,3,4,5,6,7,8,9,10,11,12" && report.readings > 0 && !report.unlabelled && !report.incomplete && !report.repeats && (LANG !== "hi" || report.english === 0) && !wide;
  console.log(`${ok ? "PASS" : "FAIL"} ${width}px ${theme} ${LANG} ${JSON.stringify(report)}${wide ? " OVERFLOW" : ""}`);
  if (!ok) failures.push(width);
  if (out && [390, 1440].includes(width)) await section.screenshot({ path: `${out}/house-lords-${LANG}-${width}${theme === "dark" ? "-dark" : ""}.png` });
  await ctx.close();
}
await Promise.all([[360, "light"], [390, "light"], [390, "dark"], [430, "light"], [1440, "light"]].map(([width, theme]) => run(width, theme)));
await browser.close();
process.exit(failures.length ? 1 : 0);
