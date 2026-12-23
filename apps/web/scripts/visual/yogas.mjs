// NEXT-YOGAS-01: "Yogas in your chart" in a browser. Usage:
//   node scripts/visual/yogas.mjs <outDir> [baseUrl]
// At 390 px, light and dark: a synthetic profile (1970-03-24 10:00 UTC, 0°, 0°, whose D1 meets ten
// yogas of five families), the chart page's section (each yoga's condition, how the chart meets it,
// the planets, houses and source; the walkthrough and the sources opened when the API sends them),
// then a Career and a Wealth answer with the yogas beside them. Checks: one list item per yoga; each
// item has its condition, its "In your chart" line and a source or the no-verse note; the walkthrough
// (where present) has one paragraph per yoga; beside Career only Raja, Neecha Bhanga Raja and
// Viparita Raja yogas, beside Wealth only Dhana yogas; no strength, ranking, outcome or fear-based
// word in the section; no horizontal overflow. Screenshots of each step. Needs API + Vite
// (CHROME_PATH for the pinned Chromium).
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";
import { L, LANG, initLanguage, readingsLabelled, textWithoutReadings } from "./lang.mjs";

// NEXT-HINDI-02: AUDIT_LANG=hi runs this check in Hindi (the page starts in हिंदी, controls are
// found by their Hindi labels and the Hindi run types its questions in Devanagari).
const X = (english, hindi) => (LANG === "hi" ? hindi : english);

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: node scripts/visual/yogas.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });
const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "${L("Optional")}" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
// Hindi words have Devanagari edges (a vowel sign is not a \w character for \b).
const hindiWords = (words) => new RegExp(`(?<![\u0900-\u0963\u0971-\u097f])(?:${words})(?![\u0900-\u0963\u0971-\u097f])`);
const banned = X(/\b(?:strong\w*|weak\w*|powerful|rank\w*|best|cancel\w*|kemadrum\w*|daridr\w*|shakat\w*|guarantee\w*|you will become|rich|famous)\b/i, hindiWords("शक्तिशाली|बलवान|प्रबल|कमज़ोर|कमजोर|सर्वश्रेष्ठ|सबसे अच्छा|रैंक|रद्द|भंग होता|केमद्रुम|दरिद्र|शकट|गारंटी|बनेंगे|बनोगे|बनेगा|अमीर|धनवान बनेंगे|प्रसिद्ध"));
const checks = [];
const check = (name, ok, detail = "") => { checks.push({ name, ok }); console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? ` (${detail})` : ""}`); };
const overflowing = (page) => page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > document.documentElement.clientWidth);

async function itemsAreComplete(scope) {
  const items = scope.locator(".yoga-item");
  const count = await items.count();
  let complete = 0;
  for (let i = 0; i < count; i += 1) {
    const item = items.nth(i);
    const condition = await item.locator(".yoga-condition").count();
    const met = await item.locator(".yoga-met").count();
    const source = ((await item.locator(".yoga-source").textContent()) ?? "").trim();
    complete += condition === 1 && met === 1 && source.length > L("Source:").length ? 1 : 0;
  }
  return [count, complete];
}

async function ask(page, question) {
  const before = await page.locator(".consultation-turn").count();
  await page.locator("#question").fill(question);
  await page.locator("#question").press("Enter");
  await page.locator(".consultation-turn").nth(before).waitFor({ timeout: 30000 });
  await page.waitForTimeout(300);
  return page.locator(".consultation-turn").nth(before);
}

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
for (const theme of ["light", "dark"]) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, reducedMotion: "reduce" });
  await initLanguage(ctx);
  await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
  const page = await ctx.newPage();
  await page.goto(base);
  await page.waitForLoadState("networkidle");
  { const agree = page.getByRole("button", { name: L("I agree, continue") }); if (await agree.count()) await agree.click(); }
  await field(page, L("Date of Birth")).fill("1970-03-24");
  await field(page, L("Time of Birth")).fill("10:00");
  await page.getByPlaceholder(L("Search city, town, or address")).fill("Test Location");
  await page.locator(".advanced-details summary").click();
  for (const [label, value] of [["Selected timezone", "UTC"], ["Latitude", "0"], ["Longitude", "0"], ["As-of date", "2026-01-01"], ["As-of time", "00:00"], ["As-of timezone", "UTC"]]) await field(page, L(label)).fill(value);
  await page.getByRole("button", { name: L("Create My Horoscope") }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
  const section = page.locator("#yogas");
  await section.locator(".yogas").waitFor({ timeout: 30000 });
  const [count, complete] = await itemsAreComplete(section);
  check(`${theme}: the chart page lists the yogas met (ten for this synthetic chart)`, count === 10, `${count}`);
  check(`${theme}: each yoga shows its condition, how the chart meets it and a source`, complete === count);
  const walkthrough = section.locator(".yogas-plain-words");
  if (await walkthrough.count()) {
    await walkthrough.locator("> summary").click();
    check(`${theme}: the walkthrough explains each yoga once`, (await walkthrough.locator("[data-topic=yoga]").count()) === count);
  }
  await section.locator(".yogas-sources > summary").click();
  // The readings and verses keep their sources' words ("says that one born with it ... is famous").
  const labelled = await readingsLabelled(section);
  check(`${theme}: every reading carries its label`, labelled.ok, labelled.count);
  const sectionText = await textWithoutReadings(section);
  const found = sectionText.match(banned);
  check(`${theme}: no strength, ranking, outcome or fear-based word in the section`, found === null, found?.[0] ?? "");
  check(`${theme}: no horizontal overflow on the chart page`, !(await overflowing(page)));
  await section.screenshot({ path: path.join(out, `${theme}-1-chart-page.png`) });
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  for (const [index, question, families] of [[2, X("How is my career?", "मेरा करियर कैसा है?"), ["raja", "neecha_bhanga_raja", "viparita_raja"]], [3, X("What does my chart say about wealth?", "मेरी कुंडली धन के बारे में क्या कहती है?"), ["dhana"]]]) {
    const turn = await ask(page, question);
    const beside = turn.locator(".yogas-in-answer");
    await beside.waitFor({ timeout: 30000 });
    const shown = await beside.locator(".yoga-item").evaluateAll((items) => items.map((item) => item.getAttribute("data-family")));
    check(`${theme}: "${question}" shows only its domain's yogas`, shown.length > 0 && shown.every((family) => families.includes(family)), shown.join(","));
    check(`${theme}: every reading beside "${question}" carries its label`, (await readingsLabelled(beside)).ok);
    const text = (await textWithoutReadings(beside)).match(banned);
    check(`${theme}: no strength, ranking, outcome or fear-based word beside "${question}"`, text === null, text?.[0] ?? "");
    check(`${theme}: no horizontal overflow after "${question}"`, !(await overflowing(page)));
    await beside.screenshot({ path: path.join(out, `${theme}-${index}-beside-answer.png`) });
  }
  await ctx.close();
}
await browser.close();
const failed = checks.filter((item) => !item.ok).length;
console.log(failed ? `FAIL ${failed} of ${checks.length}` : `PASS ${checks.length}/${checks.length} checks`);
process.exit(failed ? 1 : 0);
