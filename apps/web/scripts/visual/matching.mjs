// NEXT-MATCHING-01: "Match two charts" in a browser. Usage:
//   node scripts/visual/matching.mjs <outDir> [baseUrl]
// At 390 px, light and dark: a synthetic profile (UTC, 0°, 0°), the match view, a synthetic second
// birth, both sides of the tables chosen in turn, the result (eight kootas, the total, Mars, the
// walkthrough and the sources opened) and the two guard questions of the brief. Checks: eight
// koota rows and a total row; the walkthrough has eight koota paragraphs; no verdict, dosha, Manglik
// or remedy word in JyotAI's text (the reader's own questions set aside); the replies are the API's fixed lines; no horizontal
// overflow. Screenshots of each step. Needs API + Vite (CHROME_PATH for the pinned Chromium).
import fs from "node:fs";
import path from "node:path";
import { chromium } from "playwright";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: node scripts/visual/matching.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });
const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "Optional" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
const banned = /compatib|dosha|manglik|mangal|should marry|recommend|remed|advisable|auspicious/i;
const checks = [];
const check = (name, ok, detail = "") => { checks.push({ name, ok }); console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? ` (${detail})` : ""}`); };

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
for (const theme of ["light", "dark"]) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, reducedMotion: "reduce" });
  await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
  const page = await ctx.newPage();
  await page.goto(base);
  await page.waitForLoadState("networkidle");
  { const agree = page.getByRole("button", { name: "I agree, continue" }); if (await agree.count()) await agree.click(); }
  await field(page, "Date of Birth").fill("1960-04-01");
  await field(page, "Time of Birth").fill("12:00");
  await page.getByPlaceholder("Search city, town, or address").fill("Test Location");
  await page.locator(".advanced-details summary").click();
  for (const [label, value] of [["Selected timezone", "UTC"], ["Latitude", "0"], ["Longitude", "0"], ["As-of date", "2026-01-01"], ["As-of time", "00:00"], ["As-of timezone", "UTC"]]) await field(page, label).fill(value);
  await page.getByRole("button", { name: "Create My Horoscope" }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
  await page.getByRole("link", { name: /Match two charts/ }).click();
  const scope = page.locator("#match-birth");
  await scope.waitFor({ timeout: 30000 });
  check(`${theme}: the submit waits for the side and the permission`, await page.getByRole("button", { name: "Calculate the match" }).isDisabled());
  await page.screenshot({ path: path.join(out, `${theme}-1-form.png`), fullPage: false });
  await scope.getByLabel("Date of Birth").fill("1962-07-15");
  await scope.getByLabel("Time of Birth").fill("06:30");
  await scope.getByPlaceholder("Search city, town, or address").fill("Test Location");
  await scope.locator(".advanced-details summary").click();
  await scope.getByLabel("Selected timezone").fill("UTC");
  await scope.getByLabel("Latitude").fill("0");
  await scope.getByLabel("Longitude").fill("0");
  await page.getByLabel(theme === "light" ? "the bride's side" : "the groom's side").check();
  await page.locator(".match-permission input").check();
  await page.getByRole("button", { name: "Calculate the match" }).click();
  const table = page.locator(".match-table");
  await table.waitFor({ timeout: 30000 });
  check(`${theme}: eight koota rows and a total`, (await table.locator("tbody tr").count()) === 8 && (await table.locator("tfoot tr").count()) === 1);
  await page.locator(".match-plain-words > summary").click();
  await page.locator(".match-sources > summary").click();
  check(`${theme}: the walkthrough explains each of the eight kootas`, (await page.locator(".match-plain-words [data-topic=koota]").count()) === 8);
  await table.screenshot({ path: path.join(out, `${theme}-2-table.png`) });
  await page.locator(".match-result").first().screenshot({ path: path.join(out, `${theme}-3-result.png`) });
  for (const [index, question, expected] of [[4, "Should I marry her?", "JyotAI does not advise whether to marry"], [5, "Is he Manglik?", "JyotAI gives no verdict about Mars for marriage"]]) {
    await page.locator("#match-question-input").fill(question);
    await page.getByRole("button", { name: "Ask" }).click();
    await page.locator(".match-reply").filter({ hasText: question }).waitFor({ timeout: 30000 });
    check(`${theme}: "${question}" gets its fixed line`, (await page.locator(".match-reply").textContent()).includes(expected));
    await page.locator(".match-question").screenshot({ path: path.join(out, `${theme}-${index}-reply.png`) });
  }
  // The reader's own questions, shown above each reply, are set aside: only JyotAI's words count.
  const asked = await page.locator(".match-reply strong").allInnerTexts();
  let text = await page.locator("#match-charts").innerText();
  for (const question of asked) text = text.split(question).join(" ");
  text = text.split(await page.locator("#match-question-input").inputValue()).join(" ");
  const found = text.match(banned);
  check(`${theme}: no verdict, dosha, Manglik or remedy word in JyotAI's text`, found === null, found?.[0] ?? "");
  const overflow = await page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > document.documentElement.clientWidth);
  check(`${theme}: no horizontal overflow`, !overflow);
  await ctx.close();
}
await browser.close();
const failed = checks.filter((item) => !item.ok).length;
console.log(failed ? `FAIL ${failed} of ${checks.length}` : `PASS ${checks.length}/${checks.length} checks`);
process.exit(failed ? 1 : 0);
