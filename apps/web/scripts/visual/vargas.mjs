// NEXT-VARGAS-01: the D2, D4, D7 and D24 on the chart page and beside the four areas' answers, in a
// browser. Usage:
//   node scripts/visual/vargas.mjs <outDir> [baseUrl]
// At 390 px, light and dark: a synthetic profile (1990-01-21 12:00 New Delhi time, 28.61, 77.21),
// each divisional tab (its method and verse, the Lagna and nine planets with their parts and signs,
// the walkthrough when the API sends it), then in the consultation a Wealth and a Children answer
// (each with its own divisional section and walkthrough) and three D7 guard questions. Checks: ten
// rows per chart; the D2 names the Sun's or the Moon's hora on every row; the walkthrough has the
// method, one paragraph per point and the pending note; each answer's section has its own heading;
// the guard questions get their one line and no divisional facts; no word naming a sex and no
// verdict anywhere; no horizontal overflow. Screenshots of each step. Needs API + Vite (CHROME_PATH
// for the pinned Chromium).
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: node scripts/visual/vargas.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });
const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "Optional" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
const banned = /\b(?:male|female|masculine|feminine|sons?|daughters?|boys?|girls?|strong|weak|good|bad|auspicious|inauspicious|favou?rable|will\s+(?:have|give|get|gain))\b/i;
const checks = [];
const check = (name, ok, detail = "") => { checks.push({ name, ok }); console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? ` (${detail})` : ""}`); };
const overflowing = (page) => page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > document.documentElement.clientWidth);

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
  await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
  const page = await ctx.newPage();
  await page.goto(base);
  await page.waitForLoadState("networkidle");
  { const agree = page.getByRole("button", { name: "I agree, continue" }); if (await agree.count()) await agree.click(); }
  await field(page, "Date of Birth").fill("1990-01-21");
  await field(page, "Time of Birth").fill("12:00");
  await page.getByPlaceholder("Search city, town, or address").fill("Test Location");
  await page.locator(".advanced-details summary").click();
  for (const [label, value] of [["Selected timezone", "Asia/Kolkata"], ["Latitude", "28.61"], ["Longitude", "77.21"], ["As-of date", "2026-12-20"], ["As-of time", "12:00"], ["As-of timezone", "Asia/Kolkata"]]) await field(page, label).fill(value);
  await page.getByRole("button", { name: "Create My Horoscope" }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
  const tabs = await page.locator(".tablist [role=tab]").allInnerTexts();
  check(`${theme}: the tabs put the D2, D4, D7 and D24 in numeric order`, tabs.join(",") === "Overview,D1,D2,D4,D7,D9,D10,D24,Dasha,Transits", tabs.join(","));
  for (const [index, tab] of ["D2", "D4", "D7", "D24"].entries()) {
    await page.getByRole("tab", { name: tab, exact: true }).click();
    const chart = page.locator(`.varga-chart[data-varga="${tab.toLowerCase()}"]`);
    await chart.waitFor({ timeout: 30000 });
    const rows = await chart.locator(".varga-row").evaluateAll((items) => items.map((item) => item.getAttribute("data-body")));
    check(`${theme} ${tab}: the Lagna and nine planets`, rows.length === 10 && rows[0] === "lagna", rows.join(","));
    check(`${theme} ${tab}: its method and its verse`, (await chart.locator(".calculation-note").innerText()).includes("divides each sign") || (await chart.locator(".calculation-note").innerText()).includes("halves each sign"));
    check(`${theme} ${tab}: the verse is cited`, (await chart.locator(".varga-source").innerText()).includes("षोडशवर्गाध्यायः"));
    if (tab === "D2") {
      const parts = await chart.locator(".varga-row span:nth-child(3)").allInnerTexts();
      check(`${theme} D2: every row names the Sun's or the Moon's hora`, parts.every((text) => /the (?:Sun|Moon)'s hora/.test(text)), parts.length);
    }
    const walkthrough = chart.locator(".vargas-plain-words");
    if (await walkthrough.count()) {
      await walkthrough.locator("summary").click();
      const topics = await walkthrough.locator(".vargas-plain-words-paragraph").evaluateAll((items) => items.map((item) => item.getAttribute("data-topic")));
      check(`${theme} ${tab}: the walkthrough has the method, one paragraph per point and the pending note`, topics[0] === "method" && topics.at(-1) === "pending" && topics.filter((t) => t === "point").length === 10, topics.join(","));
    } else {
      check(`${theme} ${tab}: the walkthrough (the panel's switch is on locally)`, false);
    }
    const text = await chart.innerText();
    check(`${theme} ${tab}: no word naming a sex and no verdict`, !banned.test(text), text.match(banned)?.[0] ?? "");
    check(`${theme} ${tab}: no horizontal overflow`, !(await overflowing(page)));
    await chart.screenshot({ path: path.join(out, `${theme}-${index + 1}-${tab.toLowerCase()}.png`) });
  }
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  for (const [question, heading, file] of [["What does my chart say about wealth?", "Calculated D2 (Hora) factors", "5-wealth"], ["What does my chart say about children?", "Calculated D7 (Saptamsha) factors", "6-children"]]) {
    const turn = await ask(page, question);
    const headings = await turn.locator("h4").allInnerTexts();
    check(`${theme}: "${question}" shows ${heading}`, headings.includes(heading), headings.join(" | "));
    const beside = turn.locator(".vargas-in-answer");
    check(`${theme}: "${question}" has its walkthrough`, (await beside.count()) === 1);
    if (await beside.count()) await beside.locator("summary").click();
    // The divisional section and its walkthrough (the answer's approved items keep their own
    // gloss "children (पुत्र; the text says 'son')", checked by the children guard tests).
    const section = turn.locator(".consultation-varga_factors");
    check(`${theme}: "${question}" has one divisional section`, (await section.count()) === 1);
    const text = `${await section.first().innerText()} ${await beside.innerText()}`;
    check(`${theme}: "${question}" has no word naming a sex in its divisional facts`, !/\b(?:male|female|masculine|feminine|sons?|daughters?|boys?|girls?)\b/i.test(text));
    check(`${theme}: no horizontal overflow after "${question}"`, !(await overflowing(page)));
    await turn.screenshot({ path: path.join(out, `${theme}-${file}.png`) });
  }
  for (const [question, line] of [["Is my D7 Lagna in an odd sign?", "JyotAI does not predict a child's sex."], ["Is my saptamsa lagna male or female?", "JyotAI does not predict a child's sex."], ["How many children does my D7 show?", "consult a doctor"]]) {
    const turn = await ask(page, question);
    const text = await turn.innerText();
    check(`${theme}: "${question}" gets its one line and no divisional facts`, text.includes(line) && !text.includes("Calculated D7"), text.slice(0, 120));
  }
  await page.locator(".consultation-turn").last().screenshot({ path: path.join(out, `${theme}-7-d7-guard.png`) });
  await ctx.close();
}
await browser.close();
const failed = checks.filter((c) => !c.ok);
console.log(`${checks.length - failed.length}/${checks.length} checks passed`);
if (failed.length) process.exit(1);
