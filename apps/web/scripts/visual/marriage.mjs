// NEXT-MARRIAGE-01. Usage: node scripts/visual/marriage.mjs <outDir> [baseUrl]
// Screenshots of a marriage timing answer with the provisional toggle off and on.
// Synthetic profile P_SEVENTH_IN_12 of benchmark v23 (1970-10-15 06:00 UTC, 0°, 0°): its D1
// 7th lord is in the twelfth, which matches the one shown provisional Marriage rule (v.56).
// Needs the API + Vite.
import { openReadings } from "./lang.mjs";
import { chromium } from "playwright";
import fs from "node:fs";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
fs.mkdirSync(out, { recursive: true });

const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "Optional" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
async function makeProfile(page) {
  { const agree = page.getByRole("button", { name: "I agree, continue" }); if (await agree.count()) await agree.click(); } // NEXT-LAUNCH-02 consent
  await field(page, "Name").fill("Synthetic Test");
  await field(page, "Date of Birth").fill("1970-10-15");
  await field(page, "Time of Birth").fill("06:00");
  await page.getByPlaceholder("Search city, town, or address").fill("Test Location");
  await page.locator(".advanced-details summary").click();
  await field(page, "Selected timezone").fill("UTC");
  await field(page, "Latitude").fill("0");
  await field(page, "Longitude").fill("0");
  await field(page, "As-of date").fill("2026-01-01");
  await field(page, "As-of time").fill("00:00");
  await field(page, "As-of timezone").fill("UTC");
  await page.getByRole("button", { name: "Create My Horoscope" }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
}

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
for (const [name, viewport] of Object.entries({ desktop: { width: 1440, height: 900 }, mobile: { width: 390, height: 844 } })) {
  for (const theme of ["light", "dark"]) {
    for (const provisional of [false, true]) {
      const ctx = await browser.newContext({ viewport, deviceScaleFactor: 2, reducedMotion: "reduce" });
      await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
      const page = await ctx.newPage();
      await page.goto(base);
      await page.waitForLoadState("networkidle");
      await makeProfile(page);
      await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
      const toggle = page.getByRole("switch", { name: "Show provisional interpretations (beta)" });
      await toggle.waitFor();
      if (provisional) await toggle.check();
      await page.locator("#question").fill("When will I get married?");
      await page.locator("#question").press("Enter");
      await page.locator(".consultation-periods").waitFor({ timeout: 30000 });
      // NEXT-GENERAL-APPROVAL: the readings under general approval show with the toggle off too.
      await openReadings(page);
      await page.locator(".general-approval-readings").first().waitFor({ timeout: 30000 });
      if (!provisional && await page.locator(".provisional-interpretations").count()) throw new Error("a draft shown with the toggle off");
      await page.waitForTimeout(400);
      await page.addStyleTag({ content: ".question-form { visibility: hidden !important; }" });
      const answer = page.locator(".detailed-answer").first();
      await answer.evaluate((element) => element.scrollIntoView({ block: "start" }));
      await answer.screenshot({ path: `${out}/answer-${provisional ? "on" : "off"}-${name}-${theme}.png` });
      await ctx.close();
      console.log("done", name, theme, provisional ? "on" : "off");
    }
  }
}
await browser.close();
