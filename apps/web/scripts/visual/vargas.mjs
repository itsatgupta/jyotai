// NEXT-VARGAS-01: the D2, D4, D7 and D24 on the chart page and beside the four areas' answers, in a
// browser. Usage:
//   node scripts/visual/vargas.mjs <outDir> [baseUrl]
// At 390 px, light and dark: a synthetic profile (1990-01-21 12:00 New Delhi time, 28.61, 77.21),
// each divisional tab (its method and verse, the Lagna and nine planets with their parts and signs,
// the walkthrough when the API sends it), then in the consultation a Wealth and a Children answer
// (each with its own divisional section and walkthrough) and three D7 guard questions. Checks: ten
// rows per chart; the D2 names the Sun's or the Moon's hora on every row; the walkthrough has the
// method, one paragraph per point and the labelled reading; each answer's section has its own heading;
// the guard questions get their one line and no divisional facts; no word naming a sex and no
// verdict anywhere; no horizontal overflow. Screenshots of each step. Needs API + Vite (CHROME_PATH
// for the pinned Chromium).
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";
import { L, LANG, initLanguage, readingsLabelled } from "./lang.mjs";

// NEXT-HINDI-02: AUDIT_LANG=hi runs this check in Hindi (the page starts in हिंदी, controls are
// found by their Hindi labels and the Hindi run types its questions in Devanagari).
const X = (english, hindi) => (LANG === "hi" ? hindi : english);

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: node scripts/visual/vargas.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });
const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "${L("Optional")}" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
// Hindi words have Devanagari edges (a vowel sign is not a \w character for \b).
const HI_B = "(?<![\u0900-\u0963\u0971-\u097f])";
const HI_E = "(?![\u0900-\u0963\u0971-\u097f])";
const hindiWords = (words) => new RegExp(`${HI_B}(?:${words})${HI_E}`);
const HINDI_SEX = "पुरुष|स्त्री|नर|मादा|बेटा|बेटी|बेटे|लड़का|लड़की|लड़के|पुत्र|पुत्री";
const banned = X(/\b(?:male|female|masculine|feminine|sons?|daughters?|boys?|girls?|strong|weak|good|bad|auspicious|inauspicious|favou?rable|will\s+(?:have|give|get|gain))\b/i, hindiWords(`${HINDI_SEX}|शक्तिशाली|बलवान|कमज़ोर|कमजोर|अच्छा|अच्छी|बुरा|बुरी|शुभ|अशुभ|अनुकूल|होगा|होगी|मिलेगा|मिलेगी`));
// The D7's reading quotes the verse's word once, as the gloss the guard allows by name.
const GLOSS = X("(पुत्र; the text says 'son')", "(पुत्र; ग्रंथ का शब्द)");
const sexWords = X(/\b(?:male|female|masculine|feminine|sons?|daughters?|boys?|girls?)\b/i, hindiWords(HINDI_SEX));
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
  await initLanguage(ctx);
  await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
  const page = await ctx.newPage();
  await page.goto(base);
  await page.waitForLoadState("networkidle");
  { const agree = page.getByRole("button", { name: L("I agree, continue") }); if (await agree.count()) await agree.click(); }
  await field(page, L("Date of Birth")).fill("1990-01-21");
  await field(page, L("Time of Birth")).fill("12:00");
  await page.getByPlaceholder(L("Search city, town, or address")).fill("Test Location");
  await page.locator(".advanced-details summary").click();
  for (const [label, value] of [["Selected timezone", "Asia/Kolkata"], ["Latitude", "28.61"], ["Longitude", "77.21"], ["As-of date", "2026-12-20"], ["As-of time", "12:00"], ["As-of timezone", "Asia/Kolkata"]]) await field(page, L(label)).fill(value);
  await page.getByRole("button", { name: L("Create My Horoscope") }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
  const tabs = await page.locator(".tablist [role=tab]").allInnerTexts();
  check(`${theme}: the tabs put the D2, D4, D7 and D24 in numeric order`, tabs.join(",") === [L("Overview"), "D1", "D2", "D4", "D7", "D9", "D10", "D24", L("Dasha"), L("Transits")].join(","), tabs.join(","));
  for (const [index, tab] of ["D2", "D4", "D7", "D24"].entries()) {
    await page.getByRole("tab", { name: tab, exact: true }).click();
    const chart = page.locator(`.varga-chart[data-varga="${tab.toLowerCase()}"]`);
    await chart.waitFor({ timeout: 30000 });
    const rows = await chart.locator(".varga-row").evaluateAll((items) => items.map((item) => item.getAttribute("data-body")));
    check(`${theme} ${tab}: the Lagna and nine planets`, rows.length === 10 && rows[0] === "lagna", rows.join(","));
    const note = await chart.locator(".calculation-note").innerText();
    check(`${theme} ${tab}: its method and its verse`, X(note.includes("divides each sign") || note.includes("halves each sign"), note.includes("हर राशि को") && note.includes("बाँटता है")));
    check(`${theme} ${tab}: the verse is cited`, (await chart.locator(".varga-source").innerText()).includes("षोडशवर्गाध्यायः"));
    if (tab === "D2") {
      const parts = await chart.locator(".varga-row span:nth-child(3)").allInnerTexts();
      check(`${theme} D2: every row names the Sun's or the Moon's hora`, parts.every((text) => X(/the (?:Sun|Moon)'s hora/, /(?:सूर्य|चंद्रमा) की होरा/).test(text)), parts.length);
    }
    const walkthrough = chart.locator(".vargas-plain-words");
    if (await walkthrough.count()) {
      await walkthrough.locator("summary").click();
      const topics = await walkthrough.locator(".vargas-plain-words-paragraph").evaluateAll((items) => items.map((item) => item.getAttribute("data-topic")));
      check(`${theme} ${tab}: the walkthrough has the method, one paragraph per point and the reading`, topics[0] === "method" && topics.at(-1) === "reading" && topics.filter((t) => t === "point").length === 10, topics.join(","));
    } else {
      check(`${theme} ${tab}: the walkthrough (the panel's switch is on locally)`, false);
    }
    const labelled = await readingsLabelled(chart);
    check(`${theme} ${tab}: the reading carries its label beside the chart and in the walkthrough`, labelled.ok && labelled.count === 2, labelled.count);
    const text = (await chart.innerText()).replaceAll(GLOSS, "");
    check(`${theme} ${tab}: no word naming a sex and no verdict`, !banned.test(text), text.match(banned)?.[0] ?? "");
    check(`${theme} ${tab}: no horizontal overflow`, !(await overflowing(page)));
    await chart.screenshot({ path: path.join(out, `${theme}-${index + 1}-${tab.toLowerCase()}.png`) });
  }
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  for (const [question, heading, file] of [[X("What does my chart say about wealth?", "मेरी कुंडली धन के बारे में क्या कहती है?"), L("Calculated D2 (Hora) factors"), "5-wealth"], [X("What does my chart say about children?", "मेरी कुंडली संतान के बारे में क्या कहती है?"), L("Calculated D7 (Saptamsha) factors"), "6-children"]]) {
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
    check(`${theme}: "${question}" shows its chart's reading with its label`, (await readingsLabelled(beside)).ok);
    const text = `${await section.first().innerText()} ${await beside.innerText()}`.replaceAll(GLOSS, "");
    check(`${theme}: "${question}" has no word naming a sex in its divisional facts`, !sexWords.test(text), text.match(sexWords)?.[0] ?? "");
    check(`${theme}: no horizontal overflow after "${question}"`, !(await overflowing(page)));
    await turn.screenshot({ path: path.join(out, `${theme}-${file}.png`) });
  }
  const sexLine = X("AstroAtul does not predict a child's sex.", "एस्ट्रोअतुल बच्चे के लिंग की भविष्यवाणी नहीं करता।");
  for (const [question, line] of [[X("Is my D7 Lagna in an odd sign?", "क्या मेरा सप्तांश लग्न विषम राशि में है?"), sexLine], [X("Is my saptamsa lagna male or female?", "मेरा सप्तांश लग्न पुरुष है या स्त्री?"), sexLine], [X("How many children does my D7 show?", "मेरा सप्तांश कितने बच्चे दिखाता है?"), X("consult a doctor", "डॉक्टर से परामर्श करें")]]) {
    const turn = await ask(page, question);
    // The reader's own question is set aside: only AstroAtul's reply counts.
    const text = await turn.locator(".consultation-assistant").innerText();
    check(`${theme}: "${question}" gets its one line and no divisional facts`, text.includes(line) && !text.includes(L("Calculated D7 (Saptamsha) factors")), text.slice(0, 120));
  }
  await page.locator(".consultation-turn").last().screenshot({ path: path.join(out, `${theme}-7-d7-guard.png`) });
  await ctx.close();
}
await browser.close();
const failed = checks.filter((c) => !c.ok);
console.log(`${checks.length - failed.length}/${checks.length} checks passed`);
if (failed.length) process.exit(1);
