// NEXT-CONSOLIDATE-01 (item 6). Usage:
//   node scripts/visual/consolidate-journeys.mjs <outDir> [baseUrl]
// One scripted phone journey per domain at 390 x 844 (light theme): a new consultation, the
// domain's question and its answer, the provisional toggle switched on, "Which Dasha applies?",
// then a question about the next domain in the same consultation (open item 27: a fresh answer
// for that domain). Screenshots of each step's turn; checks that the switch is answered with a
// fresh answer (no clarification, no "Career claim ledger" reply), that no held-notice item is
// shown, and that the page is never wider than the viewport. Writes <outDir>/journeys.json.
// Synthetic birth only (1960-04-01 12:00 UTC, 0°, 0°). Exits 1 on any failure.
import { chromium } from "playwright";
import fs from "node:fs";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: consolidate-journeys.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });

const QUESTIONS = {
  career: "How is my career in 2027?",
  marriage: "When will I get married in 2027?",
  wealth: "How will my wealth be in 2027?",
  property: "When will I buy a property in 2027?",
  children: "When will I have children?",
  education: "How will my studies go in 2027?",
};
const DOMAINS = Object.keys(QUESTIONS);
const HELD_NOTICE = "its wording is held for the expert review";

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

async function ask(page, question) {
  const turns = page.locator(".consultation-turn");
  const before = await turns.count();
  await page.locator("#question").fill(question);
  await page.locator("#question").press("Enter");
  await turns.nth(before).locator(".consultation-assistant").waitFor({ timeout: 90000 });
  await page.waitForTimeout(400);
  return turns.nth(before);
}

async function overflow(page) {
  return page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > document.documentElement.clientWidth);
}

async function shot(turn, name) {
  // The sticky composer would be drawn over the turn; hide it only while capturing.
  const page = turn.page();
  const style = await page.addStyleTag({ content: ".question-form { visibility: hidden !important; }" });
  await turn.evaluate((element) => element.scrollIntoView({ block: "start" }));
  await turn.screenshot({ path: `${out}/${name}.png` });
  await style.evaluate((element) => element.remove());
}

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const results = [];
let failed = false;
for (const [index, domain] of DOMAINS.entries()) {
  const next = DOMAINS[(index + 1) % DOMAINS.length];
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
  const result = { domain, switch_to: next, steps: [] };

  const answer = await ask(page, QUESTIONS[domain]);
  result.steps.push({ step: "answer", fresh_answer: (await answer.locator(".detailed-answer").count()) > 0, overflow: await overflow(page) });
  await shot(answer, `${index + 1}-${domain}-1-answer`);

  const toggle = page.getByRole("switch", { name: "Show provisional interpretations (beta)" });
  await toggle.check();
  await page.waitForTimeout(300);
  result.steps.push({ step: "toggle on", checked: await toggle.isChecked(), overflow: await overflow(page) });

  const dasha = await ask(page, "Which Dasha applies?");
  const dashaText = await dasha.innerText();
  result.steps.push({ step: "Which Dasha applies?", fresh_answer: (await dasha.locator(".detailed-answer").count()) > 0, clarification: (await dasha.locator(".consultation-assistant.clarification").count()) > 0, no_ledger_reply: dashaText.includes("no Career claim ledger"), overflow: await overflow(page) });
  await shot(dasha, `${index + 1}-${domain}-2-dasha`);

  const switched = await ask(page, QUESTIONS[next]);
  const switchedText = await switched.innerText();
  result.steps.push({
    step: `switch to ${next}`,
    fresh_answer: (await switched.locator(".detailed-answer").count()) > 0,
    clarification: (await switched.locator(".consultation-assistant.clarification").count()) > 0,
    no_ledger_reply: switchedText.includes("no Career claim ledger"),
    provisional_shown: (await switched.locator(".general-approval-readings, .provisional-interpretations").count()) > 0,
    held_notice_shown: switchedText.includes(HELD_NOTICE),
    overflow: await overflow(page),
  });
  await shot(switched, `${index + 1}-${domain}-3-switch-to-${next}`);
  await ctx.close();

  const [first, toggled, followUp, change] = result.steps;
  result.pass = first.fresh_answer && toggled.checked && !followUp.fresh_answer && !followUp.clarification && !followUp.no_ledger_reply
    && change.fresh_answer && !change.clarification && !change.no_ledger_reply && !change.held_notice_shown
    && result.steps.every((step) => !step.overflow);
  failed ||= !result.pass;
  results.push(result);
  console.log(domain, "->", next, result.pass ? "PASS" : "FAIL", JSON.stringify(result.steps));
}
await browser.close();
fs.writeFileSync(`${out}/journeys.json`, JSON.stringify({ base, viewport: "390x844", results }, null, 2) + "\n");
if (failed) process.exit(1);
