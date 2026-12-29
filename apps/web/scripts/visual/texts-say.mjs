// NEXT-V150. Usage: AUDIT_LANG=hi node scripts/visual/texts-say.mjs [baseUrl] [outDir]
// "What the texts say for your chart" at the top of each domain answer, at 360/390/430 px and 1440 px:
// "In short" (NEXT-V180) and then the section come first, every reading has a label, an area with none says so, the first answer's
// "In plain words" panel is open and a later one is not, no sentence of the section is in view
// twice in an answer, nothing is wider than the page. Synthetic birth only. Needs API + Vite (PLAIN_WORDS_ENABLED).
import { mkdirSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const areas = ["career", "marriage", "wealth", "property", "children", "education", "business"];
const questions = [...areas.map((area) => `What does my chart say about ${area}?`), "What does my chart say about career and wealth?", "When is a career-related period indicated?"];
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const failures = [];
const inspect = (turn) => turn.evaluate((node) => {
  const answers = [...node.querySelectorAll(".detailed-answer")];
  const visible = (element) => element.checkVisibility?.() ?? true;
  const report = { answers: answers.length, sections: 0, items: 0, unlabelled: 0, first: true, empty: 0, open: 0, panels: 0, repeats: [], olderRepeats: 0 };
  const seen = new Map();
  const inSection = new Set();
  for (const answer of answers) {
    const section = answer.querySelector(".texts-say");
    if (section) { report.sections += 1; { const top = answer.firstElementChild; report.first &&= top?.matches("[data-in-short]") && top.nextElementSibling === section; } }
    for (const item of answer.querySelectorAll(".texts-say-item")) { report.items += 1; if (!item.querySelector(".provisional-badge")?.textContent.trim()) report.unlabelled += 1; }
    if (section && !section.querySelector('[data-scope="area"] .texts-say-item')) report.empty += 1;
    const panel = answer.querySelector(".plain-words");
    if (panel) { report.panels += 1; if (panel.open) report.open += 1; }
    for (const element of answer.querySelectorAll("p, li")) {
      if (!visible(element) || element.querySelector("p, li")) continue;
      const copy = element.cloneNode(true);
      copy.querySelectorAll(".provisional-badge").forEach((badge) => badge.remove());
      for (const sentence of copy.textContent.split(/(?<=[.!?।])\s+(?=[^a-z\d\s])/)) {
        const text = sentence.trim();
        if (text.split(/\s+/).length < 6) continue;
        seen.set(text, (seen.get(text) ?? 0) + 1);
        if (element.closest(".texts-say")) inSection.add(text);
      }
    }
  }
  // A sentence is in view once: neither the section's nor, since NEXT-V160, the answer body's own
  // (its Overview and its fact panel) are repeated.
  const twice = [...seen].filter(([, count]) => count > 1).map(([text]) => text);
  report.repeats = twice.filter((text) => inSection.has(text));
  report.olderRepeats = twice.length - report.repeats.length;
  return report;
});
async function run(width) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  await initLanguage(ctx);
  const page = await ctx.newPage();
  await page.goto(base);
  await makeProfile(page, "1990-05-15", "10:30", "2026-12-28");
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  for (const [index, question] of questions.entries()) {
    await page.locator("#question").fill(question);
    await page.getByRole("button", { name: L("Ask AstroAtul") }).click();
    const turn = page.locator(`.consultation-turn[data-turn="${index + 1}"]`);
    await turn.waitFor({ timeout: 60000 });
    const report = await inspect(turn);
    const wide = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
    const ok = report.sections === report.answers && report.first && !report.unlabelled && report.open === (index === 0 ? 1 : 0) && !report.repeats.length && !report.olderRepeats && !wide;
    console.log(`${ok ? "PASS" : "FAIL"} ${width}px ${LANG} ${question} ${JSON.stringify(report)}${wide ? " OVERFLOW" : ""}`);
    if (!ok) failures.push(`${width} ${question}`);
    if (out && index === 0 && [390, 1440].includes(width)) await turn.screenshot({ path: `${out}/texts-say-${LANG}-${width}.png` });
  }
  await ctx.close();
}
await Promise.all([360, 390, 430, 1440].map(run));
await browser.close();
process.exit(failures.length ? 1 : 0);
