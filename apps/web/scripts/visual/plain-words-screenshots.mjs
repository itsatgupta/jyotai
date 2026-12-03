// NEXT-PLAINWORDS-02. Usage:
//   PREVIEW_TOKEN=<the local API's EXPLAINER_PREVIEW_TOKEN> node scripts/visual/plain-words-screenshots.mjs <outDir> [baseUrl]
// Screenshots of the opened "In plain words" panel reached with the owner's preview token
// (PLAIN_WORDS_ENABLED off), one answer per domain, at 390 x 844 and 1440 x 900, light and dark.
// The token is read from the environment, opened once per browser context as ?preview=<token>
// (the app stores it and removes it from the address bar) and never written to a file.
// Synthetic births only (12:00 UTC, 0°, 0°), each chosen so its panel shows an owner-approved
// paraphrase; the provisional toggle is on so provisional paraphrases can show. The preview badge
// is checked, then hidden with the sticky composer for the capture. Needs API + Vite.
// Exits 1 if a panel or the badge is missing, no paraphrase shows, or the page is wider than the
// viewport.
import { chromium } from "playwright";
import fs from "node:fs";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
const token = process.env.PREVIEW_TOKEN ?? "";
if (!out || !/^[A-Za-z0-9._~-]{32,256}$/.test(token)) {
  console.error("usage: PREVIEW_TOKEN=<token> node scripts/visual/plain-words-screenshots.mjs <outDir> [baseUrl]");
  process.exit(2);
}
fs.mkdirSync(out, { recursive: true });
const viewports = { 390: { width: 390, height: 844 }, 1440: { width: 1440, height: 900 } };
// Domain, synthetic birth date, question. The rule each chart's panel paraphrases is listed in
// docs/design/screenshots/next-plainwords-02/README.md.
const answers = [
  ["career", "1955-11-25", "How is my career in 2027?"],
  ["marriage", "1957-09-11", "When will I get married?"],
  ["wealth", "1956-07-28", "What does my chart say about wealth?"],
  ["property", "1956-07-28", "What does my chart say about property?"],
  ["children", "1955-05-04", "When will I have children?"],
  ["education", "1957-09-11", "What does my chart say about my education?"],
];

const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "Optional" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
async function makeProfile(page, birthDate) {
  { const agree = page.getByRole("button", { name: "I agree, continue" }); if (await agree.count()) await agree.click(); } // NEXT-LAUNCH-02 consent
  await field(page, "Name").fill("Synthetic Test");
  await field(page, "Date of Birth").fill(birthDate);
  await field(page, "Time of Birth").fill("12:00");
  await page.getByPlaceholder("Search city, town, or address").fill("Test Location");
  await page.locator(".advanced-details summary").click();
  await field(page, "Selected timezone").fill("UTC");
  await field(page, "Latitude").fill("0");
  await field(page, "Longitude").fill("0");
  await field(page, "As-of date").fill("2026-12-03");
  await field(page, "As-of time").fill("00:00");
  await field(page, "As-of timezone").fill("UTC");
  await page.getByRole("button", { name: "Create My Horoscope" }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
}

const url = new URL(base); url.searchParams.set("preview", token);
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const problems = []; let shots = 0;
for (const [domain, birthDate, question] of answers) {
  for (const [width, viewport] of Object.entries(viewports)) {
    for (const theme of ["light", "dark"]) {
      const tag = `${domain}-${width}-${theme}`;
      const ctx = await browser.newContext({ viewport, deviceScaleFactor: 2, reducedMotion: "reduce" });
      await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
      const page = await ctx.newPage();
      await page.goto(url.toString()); await page.waitForLoadState("networkidle");
      if (page.url().includes(token)) problems.push(`${tag}: token left in the address bar`);
      await makeProfile(page, birthDate);
      await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
      const toggle = page.getByRole("switch", { name: "Show provisional interpretations (beta)" });
      await toggle.waitFor(); await toggle.check();
      await page.locator("#question").fill(question); await page.locator("#question").press("Enter");
      const panel = page.locator(".plain-words").last();
      try { await panel.waitFor({ timeout: 30000 }); } catch { problems.push(`${tag}: no panel`); await ctx.close(); continue; }
      await panel.locator("summary").click();
      await page.waitForTimeout(300);
      const text = await panel.innerText();
      if (!text.includes("In plain words (owner-approved, not independently certified):")) problems.push(`${tag}: no approved paraphrase shown`);
      const { scrollWidth, clientWidth } = await page.evaluate(() => ({ scrollWidth: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth), clientWidth: document.documentElement.clientWidth }));
      if (scrollWidth > clientWidth) problems.push(`${tag}: page ${scrollWidth}px wider than ${clientWidth}px`);
      // The preview badge proves the token path; check it, then hide it and the sticky composer
      // (both fixed) so neither covers the panel's text in the capture.
      const badge = (await page.getByTestId("preview-badge").innerText().catch(() => "")).trim();
      if (badge !== "Preview: In plain words") problems.push(`${tag}: preview badge "${badge}"`);
      await page.addStyleTag({ content: ".question-form, .preview-mode-badge { visibility: hidden !important; }" });
      await panel.evaluate((element) => element.scrollIntoView({ block: "start" }));
      await panel.screenshot({ path: `${out}/${tag}.png` });
      shots += 1;
      await ctx.close();
      console.log("done", tag);
    }
  }
}
await browser.close();
for (const problem of problems) console.log("PROBLEM", problem);
console.log(`${shots} panel screenshots, ${problems.length} problems`);
process.exit(problems.length ? 1 : 0);
