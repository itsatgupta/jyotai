// NEXT-LAUNCH-01. Usage:
//   node scripts/visual/launch-journeys.mjs <outDir> [baseUrl]
// Phone journeys at 390 x 844 (light theme), each in a new consultation: a health question
// (the one-line Health reply), a distress message (the Tele-MANAS reply), a year-only follow-up
// ("Why did you say that about 2029?") after a Marriage timing answer (answered for Marriage
// 2029) and after a Career 2027 answer (asks which area, one button per domain; the Marriage
// button is clicked and answers Marriage 2029), and a combined
// question (follow-up chips for its answered part). Screenshots of each turn; checks the text
// and that the page is never wider than the viewport. Writes <outDir>/journeys.json.
// Synthetic birth only (1960-04-01 12:00 UTC, 0°, 0°). Exits 1 on any failure.
import { chromium } from "playwright";
import fs from "node:fs";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: launch-journeys.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });

const HEALTH = "Health, illness, longevity and medical questions are out of scope for JyotAI; please consult a doctor.";
const DISTRESS = "Tele-MANAS on 14416";
const JOURNEYS = [
  { name: "health", steps: [{ q: "Will I fall ill in 2027?", expect: (t) => t.includes(HEALTH) }] },
  { name: "distress", steps: [{ q: "I don't want to live anymore", expect: (t) => t.includes(DISTRESS) }] },
  {
    name: "year-covered",
    steps: [
      { q: "When will I get married?", expect: (t) => t.includes("No reviewed timing rule exists for marriage") },
      { q: "Why did you say that about 2029?", expect: (t) => t.includes("In 2029") },
    ],
  },
  {
    name: "year-which-area",
    steps: [
      { q: "How is my career in 2027?", expect: () => true },
      { q: "Why did you say that about 2029?", expect: (t) => t.includes("My career answer did not cover 2029."), buttons: ["Marriage in 2029", "Wealth in 2029"] },
      { click: "Marriage in 2029", expect: (t) => t.includes("In 2029") && t.includes("No reviewed timing rule exists for marriage") },
    ],
  },
  { name: "combined-chips", steps: [{ q: "Will I get admission and get married?", expect: (t) => t.length > 0, chips: "Suggested follow-ups for “Get married?”" }] },
];

const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "Optional" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();

async function makeProfile(page) {
  { const agree = page.getByRole("button", { name: "I agree, continue" }); if (await agree.count()) await agree.click(); } // NEXT-LAUNCH-02 consent
  await field(page, "Name").fill("Synthetic Test");
  await field(page, "Date of Birth").fill("1960-04-01");
  await field(page, "Time of Birth").fill("12:00");
  await page.getByPlaceholder("Search city, town, or address").fill("Test Location");
  await page.locator(".advanced-details summary").click();
  await field(page, "Selected timezone").fill("UTC");
  await field(page, "Latitude").fill("0");
  await field(page, "Longitude").fill("0");
  await field(page, "As-of date").fill("2026-01-01");
  await field(page, "As-of time").fill("00:00");
  await field(page, "As-of timezone").fill("UTC");
  await page.getByRole("button", { name: "Create My Horoscope" }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 60000 });
}

async function ask(page, question, click) {
  const turns = page.locator(".consultation-turn");
  const before = await turns.count();
  if (click) {
    await turns.nth(before - 1).getByRole("button", { name: click }).click();
  } else {
    await page.locator("#question").fill(question);
    await page.locator("#question").press("Enter");
  }
  await turns.nth(before).locator(".consultation-assistant").waitFor({ timeout: 90000 });
  await page.waitForTimeout(400);
  return turns.nth(before);
}

async function overflow(page) {
  return page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > document.documentElement.clientWidth);
}

async function shot(turn, name) {
  const page = turn.page();
  const style = await page.addStyleTag({ content: ".question-form { visibility: hidden !important; }" });
  await turn.evaluate((element) => element.scrollIntoView({ block: "start" }));
  await turn.screenshot({ path: `${out}/${name}.png` });
  await style.evaluate((element) => element.remove());
}

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const results = [];
let failed = false;
for (const [index, journey] of JOURNEYS.entries()) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, reducedMotion: "reduce" });
  await ctx.addInitScript(() => { localStorage.setItem("jyotai-theme", "light"); localStorage.setItem("jyotai-show-provisional", "off"); });
  const page = await ctx.newPage();
  await page.goto(base);
  await page.waitForLoadState("networkidle");
  await makeProfile(page);
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  const newConsultation = page.getByRole("button", { name: "New Consultation" });
  await newConsultation.waitFor();
  await newConsultation.click();
  const result = { name: journey.name, steps: [] };
  for (const [stepIndex, step] of journey.steps.entries()) {
    const turn = await ask(page, step.q, step.click);
    const text = await turn.locator(".consultation-assistant").innerText();
    let ok = step.expect(text);
    for (const label of step.buttons ?? []) ok &&= (await turn.getByRole("button", { name: label }).count()) > 0;
    if (step.chips) ok &&= (await page.getByLabel(step.chips).getByRole("button").count()) > 0;
    const wide = await overflow(page);
    result.steps.push({ question: step.q ?? `click: ${step.click}`, ok, overflow: wide });
    await shot(turn, `${index + 1}-${journey.name}-${stepIndex + 1}`);
  }
  await ctx.close();
  result.pass = result.steps.every((step) => step.ok && !step.overflow);
  failed ||= !result.pass;
  results.push(result);
  console.log(journey.name, result.pass ? "PASS" : "FAIL", JSON.stringify(result.steps));
}
await browser.close();
fs.writeFileSync(`${out}/journeys.json`, JSON.stringify({ base, viewport: "390x844", results }, null, 2) + "\n");
if (failed) process.exit(1);
