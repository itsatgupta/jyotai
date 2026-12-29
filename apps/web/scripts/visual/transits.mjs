// NEXT-TRANSITS-01: "Transits now", combustion on the planet cards and the transit questions in a
// browser. Usage:
//   node scripts/visual/transits.mjs <outDir> [baseUrl]
// At 390 px, light and dark: a synthetic profile (1990-01-21 12:00 New Delhi time, 28.61, 77.21;
// its D1 has Venus and Saturn combust), the chart page's "Transits now" (today, then 2028-10-20,
// then today again; the walkthrough opened when the API sends it), the D1 planet cards' combust
// badges, then "Am I in Sade Sati?" and "Is Saturn bad for me?" in the consultation. Checks: nine
// planets, Saturn and Jupiter first, each with its houses from the Lagna and the Moon and its dates;
// a chosen date is shown with its own lead; the walkthrough has one paragraph per occupied sign;
// the combust badges; each question gets one line of calculated fact; no dosha, warning, fear,
// remedy or verdict word anywhere; no horizontal overflow. Screenshots of each step. Needs API +
// Vite (CHROME_PATH for the pinned Chromium).
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";
import { L, LANG, initLanguage, readingsLabelled } from "./lang.mjs";

// NEXT-HINDI-02: AUDIT_LANG=hi runs this check in Hindi (the page starts in हिंदी, controls are
// found by their Hindi labels and the Hindi run types its questions in Devanagari).
const X = (english, hindi) => (LANG === "hi" ? hindi : english);

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: node scripts/visual/transits.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });
const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "${L("Optional")}" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
// Hindi words have Devanagari edges (a vowel sign is not a \w character for \b).
const hindiWords = (words) => new RegExp(`(?<![\u0900-\u0963\u0971-\u097f])(?:${words})(?![\u0900-\u0963\u0971-\u097f])`);
const HINDI_DOSHA_FEAR = "दोष|उपाय|मंत्र|रत्न|पूजा|सावधान|सावधानी|चेतावनी|डर|भय|खतरा|ख़तरा|खतरे|ख़तरे";
const banned = X(/\b(?:dosh\w*|remed\w*|mantra\w*|gemstone\w*|beware|warn\w*|fear\w*|danger\w*|malefic|bad|good|auspicious|inauspicious|favou?rable|unfavou?rable|will)\b/i, hindiWords(`${HINDI_DOSHA_FEAR}|पापी|क्रूर|बुरा|बुरी|अच्छा|अच्छी|शुभ|अशुभ|अनुकूल|प्रतिकूल|होगा|होगी|होंगे`));
const replyWords = X(/\b(?:dosh\w*|remed\w*|beware|warn\w*|fear\w*)\b/i, hindiWords(HINDI_DOSHA_FEAR));
const factsLine = X(/From your Lagna: \d+\w\w · From your Moon: \d+\w\w · Entered: \d+ \w{3} \d{4} · Leaves: \d+ \w{3} \d{4}/, new RegExp(`${L("From your Lagna:")} \\d+\\S+ · ${L("From your Moon:")} \\d+\\S+ · ${L("Entered:")} \\d+ \\S+ \\d{4} · ${L("Leaves:")} \\d+ \\S+ \\d{4}`));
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
  // The D1 planet cards: Venus and Saturn are combust in this synthetic chart.
  const combust = await page.locator(".planet-card-combust").evaluateAll((items) => items.map((item) => item.getAttribute("data-testid")));
  check(`${theme}: the D1 cards mark the combust planets (Venus, Saturn)`, combust.join(",") === "planet-card-combust-venus,planet-card-combust-saturn", combust.join(","));
  const section = page.locator("#transits-now");
  await section.locator(".transits").waitFor({ timeout: 30000 });
  const bodies = await section.locator(".transit-now").evaluateAll((items) => items.map((item) => item.getAttribute("data-body")));
  check(`${theme}: nine planets, Saturn and Jupiter first`, bodies.length === 9 && bodies[0] === "saturn" && bodies[1] === "jupiter", bodies.join(","));
  const facts = await section.locator(".transit-now-facts").allInnerTexts();
  check(`${theme}: each planet shows its houses from the Lagna and the Moon and its dates`, facts.length === 9 && facts.every((text) => factsLine.test(text)), facts[0]);
  check(`${theme}: Saturn and Jupiter each have their line from the Moon`, (await section.locator(".transit-now-moon-line").count()) === 2);
  const walkthrough = section.locator(".transits-plain-words");
  if (await walkthrough.count()) {
    await walkthrough.locator("> summary").click();
    const signs = await walkthrough.locator("[data-topic=sign]").count();
    const occupied = new Set(await section.locator(".transit-now").evaluateAll((items) => items.map((item) => item.getAttribute("data-sign")))).size;
    check(`${theme}: the walkthrough counts each occupied sign once`, signs === occupied, `${signs} of ${occupied}`);
  }
  // NEXT-GENTLE-LIVE: a held reading of Saturn or Jupiter is shown only in its gentler wording.
  const gentle = await readingsLabelled(section);
  check(`${theme}: each reading of Saturn and Jupiter today carries its label, a gentler wording the owner's`, gentle.ok && gentle.owner > 0, `${gentle.owner} of ${gentle.count}`);
  check(`${theme}: no line that AstroAtul does not restate a result`, !/does not restate|दोहराता नहीं/.test(await section.innerText()));
  let found = (await section.innerText()).match(banned);
  check(`${theme}: no dosha, warning, fear, remedy or verdict word in "Transits now"`, found === null, found?.[0] ?? "");
  check(`${theme}: no horizontal overflow on the chart page`, !(await overflowing(page)));
  await section.screenshot({ path: path.join(out, `${theme}-1-transits-today.png`) });
  await section.locator("#transits-date-input").fill("2028-10-20");
  await section.getByRole("button", { name: L("Show transits") }).click();
  await section.locator(".transits[data-date='2028-10-20']").waitFor({ timeout: 30000 });
  check(`${theme}: a chosen date is shown with its own lead`, (await section.locator(".transits-lead").innerText()).includes(X("20 Oct 2028", "20 अक्टूबर 2028")));
  const labelled = await readingsLabelled(section);
  check(`${theme}: Saturn's reading carries its label`, labelled.ok, labelled.count);
  found = (await section.innerText()).match(banned);
  check(`${theme}: no banned word on the chosen date`, found === null, found?.[0] ?? "");
  check(`${theme}: no horizontal overflow on the chosen date`, !(await overflowing(page)));
  await section.screenshot({ path: path.join(out, `${theme}-2-transits-2028-10-20.png`) });
  await section.getByRole("button", { name: L("Today") }).click();
  await section.locator(".transits[data-date='today']").waitFor({ timeout: 30000 });
  check(`${theme}: "Today" goes back to today's transits`, true);
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  for (const [index, question, start] of [[3, X("Am I in Sade Sati?", "क्या मेरी साढ़ेसाती चल रही है?"), X("As of 20 Dec 2026, Saturn is moving through the 5th sign from your Moon", "20 दिसंबर 2026 की स्थिति में शनि आपके चंद्रमा से 5वीं राशि")], [4, X("Is Saturn bad for me?", "क्या शनि मेरे लिए बुरा है?"), X("AstroAtul gives no verdict on any planet or transit for you.", "एस्ट्रोअतुल आपके लिए किसी ग्रह या गोचर पर कोई निर्णय नहीं देता।")]]) {
    const turn = await ask(page, question);
    // The reader's own question is set aside: only AstroAtul's reply counts.
    const text = await turn.locator(".consultation-assistant").innerText();
    check(`${theme}: "${question}" gets its line of calculated fact`, text.includes(start), text.slice(0, 100));
    const word = text.replace("AstroAtul gives no verdict", "").match(replyWords);
    check(`${theme}: no dosha, warning, fear or remedy word in the reply to "${question}"`, word === null, word?.[0] ?? "");
    check(`${theme}: no horizontal overflow after "${question}"`, !(await overflowing(page)));
    await turn.screenshot({ path: path.join(out, `${theme}-${index}-reply.png`) });
  }
  await ctx.close();
}
await browser.close();
const failed = checks.filter((item) => !item.ok).length;
console.log(failed ? `FAIL ${failed} of ${checks.length}` : `PASS ${checks.length}/${checks.length} checks`);
process.exit(failed ? 1 : 0);
