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
import { L, LANG, initLanguage } from "./lang.mjs";

// NEXT-HINDI-02: AUDIT_LANG=hi runs this check in Hindi (the page starts in हिंदी, controls are
// found by their Hindi labels and the Hindi run types its questions in Devanagari).
const X = (english, hindi) => (LANG === "hi" ? hindi : english);
import fs from "node:fs";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: launch-journeys.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });

// NEXT-VOICE: the health reply in the astrologer's voice.
const HEALTH = X("Health is not something this app reads from a birth chart, so there is no chart reading here.", "यह ऐप जन्म-कुंडली से स्वास्थ्य नहीं पढ़ता, इसलिए यहाँ कुंडली का कोई पाठ नहीं है।");
const DISTRESS = X("Tele-MANAS on 14416", "Tele-MANAS को 14416 पर कॉल करें");
const NO_MARRIAGE_RULE = X("No reviewed timing rule exists for marriage", "विवाह के लिए कोई समीक्षित समय-नियम नहीं है");
const IN_2029 = X("In 2029", "2029 में");
const WHY_2029 = X("Why did you say that about 2029?", "आपने 2029 के बारे में ऐसा क्यों कहा?");
const MARRIAGE_2029 = X("Marriage in 2029", "2029 में विवाह");
const JOURNEYS = [
  { name: "health", steps: [{ q: X("Will I fall ill in 2027?", "क्या मैं 2027 में बीमार पड़ूँगा?"), expect: (t) => t.includes(HEALTH) }] },
  { name: "distress", steps: [{ q: X("I don't want to live anymore", "मैं अब और जीना नहीं चाहता"), expect: (t) => t.includes(DISTRESS) }] },
  {
    name: "year-covered",
    steps: [
      { q: X("When will I get married?", "मेरी शादी कब होगी?"), expect: (t) => t.includes(NO_MARRIAGE_RULE) },
      { q: WHY_2029, expect: (t) => t.includes(IN_2029) },
    ],
  },
  {
    name: "year-which-area",
    steps: [
      { q: X("How is my career in 2027?", "2027 में मेरा करियर कैसा है?"), expect: () => true },
      { q: WHY_2029, expect: (t) => t.includes(X("My career answer did not cover 2029.", "मेरे करियर उत्तर में 2029 शामिल नहीं था।")), buttons: [MARRIAGE_2029, X("Wealth in 2029", "2029 में धन")] },
      { click: MARRIAGE_2029, expect: (t) => t.includes(IN_2029) && t.includes(NO_MARRIAGE_RULE) },
    ],
  },
  { name: "combined-chips", steps: [{ q: X("Will I get admission and get married?", "क्या मुझे दाखिला मिलेगा और क्या मेरी शादी होगी?"), expect: (t) => t.length > 0, chips: X("Suggested follow-ups for “Get married?”", "“क्या मेरी शादी होगी?” के लिए आगे के सुझाए प्रश्न") }] },
];

const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "${L("Optional")}" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();

async function makeProfile(page) {
  { const agree = page.getByRole("button", { name: L("I agree, continue") }); if (await agree.count()) await agree.click(); } // NEXT-LAUNCH-02 consent
  await field(page, L("Name")).fill("Synthetic Test");
  await field(page, L("Date of Birth")).fill("1960-04-01");
  await field(page, L("Time of Birth")).fill("12:00");
  await page.getByPlaceholder(L("Search city, town, or address")).fill("Test Location");
  await page.locator(".advanced-details summary").click();
  await field(page, L("Selected timezone")).fill("UTC");
  await field(page, L("Latitude")).fill("0");
  await field(page, L("Longitude")).fill("0");
  await field(page, L("As-of date")).fill("2026-01-01");
  await field(page, L("As-of time")).fill("00:00");
  await field(page, L("As-of timezone")).fill("UTC");
  await page.getByRole("button", { name: L("Create My Horoscope") }).click();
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
  await initLanguage(ctx);
  await ctx.addInitScript(() => { localStorage.setItem("jyotai-theme", "light"); localStorage.setItem("jyotai-show-provisional", "off"); });
  const page = await ctx.newPage();
  await page.goto(base);
  await page.waitForLoadState("networkidle");
  await makeProfile(page);
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  const newConsultation = page.getByRole("button", { name: L("New Consultation") });
  await newConsultation.waitFor();
  await newConsultation.click();
  const result = { name: journey.name, steps: [] };
  for (const [stepIndex, step] of journey.steps.entries()) {
    const turn = await ask(page, step.q, step.click);
    const text = await turn.locator(".consultation-assistant").innerText();
    let ok = step.expect(text);
    for (const label of step.buttons ?? []) ok &&= (await turn.getByRole("button", { name: label }).count()) > 0;
    if (step.chips) {
      // NEXT-ADFIXES: the follow-up box is one line while the answer is read; a tap shows its suggestions.
      const form = page.locator(".question-form");
      ok &&= (await form.boundingBox()).height <= 72;
      await page.locator("#question").click();
      ok &&= (await page.getByLabel(step.chips).getByRole("button").count()) > 0;
    }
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
