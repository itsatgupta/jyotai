// NEXT-TRANSITS-01: "Transits now", combustion on the planet cards and the transit questions in a
// browser. Usage:
//   node scripts/visual/transits.mjs <outDir> [baseUrl]
// At 390 px, light and dark: a synthetic profile (1990-01-21 12:00 New Delhi time, 28.61, 77.21;
// its D1 has Venus and Saturn combust), the chart page's "Transits now" (today, then 2027-10-20,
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

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: node scripts/visual/transits.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });
const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "Optional" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
const banned = /\b(?:dosh\w*|remed\w*|mantra\w*|gemstone\w*|beware|warn\w*|fear\w*|danger\w*|malefic|bad|good|auspicious|inauspicious|favou?rable|unfavou?rable|will)\b/i;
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
  // The D1 planet cards: Venus and Saturn are combust in this synthetic chart.
  const combust = await page.locator(".planet-card-combust").evaluateAll((items) => items.map((item) => item.getAttribute("data-testid")));
  check(`${theme}: the D1 cards mark the combust planets (Venus, Saturn)`, combust.join(",") === "planet-card-combust-venus,planet-card-combust-saturn", combust.join(","));
  const section = page.locator("#transits-now");
  await section.locator(".transits").waitFor({ timeout: 30000 });
  const bodies = await section.locator(".transit-now").evaluateAll((items) => items.map((item) => item.getAttribute("data-body")));
  check(`${theme}: nine planets, Saturn and Jupiter first`, bodies.length === 9 && bodies[0] === "saturn" && bodies[1] === "jupiter", bodies.join(","));
  const facts = await section.locator(".transit-now-facts").allInnerTexts();
  check(`${theme}: each planet shows its houses from the Lagna and the Moon and its dates`, facts.length === 9 && facts.every((text) => /From your Lagna: \d+\w\w · From your Moon: \d+\w\w · Entered: \d+ \w{3} \d{4} · Leaves: \d+ \w{3} \d{4}/.test(text)));
  check(`${theme}: Saturn and Jupiter each have their line from the Moon`, (await section.locator(".transit-now-moon-line").count()) === 2);
  const walkthrough = section.locator(".transits-plain-words");
  if (await walkthrough.count()) {
    await walkthrough.locator("> summary").click();
    const signs = await walkthrough.locator("[data-topic=sign]").count();
    const occupied = new Set(await section.locator(".transit-now").evaluateAll((items) => items.map((item) => item.getAttribute("data-sign")))).size;
    check(`${theme}: the walkthrough counts each occupied sign once`, signs === occupied, `${signs} of ${occupied}`);
  }
  let found = (await section.innerText()).match(banned);
  check(`${theme}: no dosha, warning, fear, remedy or verdict word in "Transits now"`, found === null, found?.[0] ?? "");
  check(`${theme}: no horizontal overflow on the chart page`, !(await overflowing(page)));
  await section.screenshot({ path: path.join(out, `${theme}-1-transits-today.png`) });
  await section.locator("#transits-date-input").fill("2027-10-20");
  await section.getByRole("button", { name: "Show transits" }).click();
  await section.locator(".transits[data-date='2027-10-20']").waitFor({ timeout: 30000 });
  check(`${theme}: a chosen date is shown with its own lead`, (await section.locator(".transits-lead").innerText()).includes("20 Oct 2027"));
  found = (await section.innerText()).match(banned);
  check(`${theme}: no banned word on the chosen date`, found === null, found?.[0] ?? "");
  check(`${theme}: no horizontal overflow on the chosen date`, !(await overflowing(page)));
  await section.screenshot({ path: path.join(out, `${theme}-2-transits-2027-10-20.png`) });
  await section.getByRole("button", { name: "Today" }).click();
  await section.locator(".transits[data-date='today']").waitFor({ timeout: 30000 });
  check(`${theme}: "Today" goes back to today's transits`, true);
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  for (const [index, question, start] of [[3, "Am I in Sade Sati?", "As of 20 Dec 2026, Saturn is moving through the 5th sign from your Moon"], [4, "Is Saturn bad for me?", "JyotAI gives no verdict on any planet or transit for you."]]) {
    const turn = await ask(page, question);
    const text = await turn.innerText();
    check(`${theme}: "${question}" gets its line of calculated fact`, text.includes(start));
    const word = text.replace("JyotAI gives no verdict", "").match(/\b(?:dosh\w*|remed\w*|beware|warn\w*|fear\w*)\b/i);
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
