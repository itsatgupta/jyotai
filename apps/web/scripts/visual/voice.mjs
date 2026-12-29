// NEXT-VOICE. Usage: AUDIT_LANG=hi node scripts/visual/voice.mjs [baseUrl] [outDir]
// Each answer in the astrologer's voice, at 360/390/430 px and 1440 px, light and dark: the voice
// comes first and what is behind it is folded; a full answer ends with three questions, each at
// least 44 px high, and a tap asks at once; health names 14416 and 112 and nothing of the chart;
// a question the app cannot place gets a friendly line and three to choose from (NEXT-V192); nothing is wider than the page.
// Synthetic birth only. Needs API + Vite (PLAIN_WORDS_ENABLED).
import { mkdirSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const cases = [
  ["What does my chart say about career?", { shape: true }],
  [null, { shape: true }], // the first question offered, by a tap
  ["How are my finances and marriage in 2027?", { shape: true, answers: 2 }],
  ["What does my chart say about children?", { shape: true }],
  ["Compare my career in 2027 vs 2028", { shape: true }],
  ["How is my health?", { reply: true, has: ["14416", "112"] }],
  ["Am I in Sade Sati?", {}],
  ["Give me an overall reading", { shape: true, fresh: true }],
  ["What are my career strengths?", {}],
  // NEXT-V192: the owner's questions.
  ["How is my relationship with my family?", { shape: true, fresh: true }],
  ["Should I do business or a job?", { shape: true }],
  ["Will I work or study abroad?", { shape: true }],
  ["Which Dasha am I in now?", { shape: true }],
  ["How will next year be for me?", { shape: true }],
  ["What are my lucky numbers?", { friendly: true }],
  ["What is the capital of France?", { friendly: true, fresh: true }],
];
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
let failed = 0;
async function run(width, theme) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  await initLanguage(ctx, { behind: false });
  await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
  const page = await ctx.newPage();
  await page.goto(base);
  await makeProfile(page, "1990-05-15", "10:30", "2026-12-28");
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  let turns = 0;
  for (const [index, [question, want]] of cases.entries()) {
    if (want.fresh) { turns = 0; await page.getByRole("button", { name: L("New Consultation") }).click(); }
    turns += 1;
    if (question === null) await page.locator(".ask-next button").first().click();
    else {
      await page.locator("#question").fill(question);
      await page.getByRole("button", { name: L("Ask AstroAtul") }).click();
    }
    const turn = page.locator(`.consultation-turn[data-turn="${turns}"]`);
    await turn.waitFor({ timeout: 60000 });
    await page.waitForTimeout(150);
    if (want.friendly) {
      const seen = await turn.evaluate((node) => ({ text: node.querySelector(".consultation-reply")?.innerText ?? "", chips: [...node.querySelectorAll(".clarification-choices button")].map((b) => Math.round(b.getBoundingClientRect().height)) }));
      const problems = [seen.chips.length !== 3 && `${seen.chips.length} choices`, seen.chips.some((height) => height < 44) && `heights ${seen.chips}`, /claim|ledger|domain|corpus|Choose what to explain/i.test(seen.text) && "technical words", LANG === "hi" && /[A-Za-z]{4,}/.test(seen.text) && "English in the Hindi reply", await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth) && "OVERFLOW"].filter(Boolean);
      if (problems.length) failed += 1;
      if (problems.length || width === 360) console.log(`${problems.length ? "FAIL" : "PASS"} ${width}px ${theme} ${LANG} ${question} ${problems.join("; ")}`);
      if (out && [390, 1440].includes(width)) await turn.screenshot({ path: `${out}/voice-${LANG}-${width}-${theme}-${index}.png` });
      continue;
    }
    const seen = await turn.evaluate((node) => ({
      voices: node.querySelectorAll(".voice").length,
      first: [...node.querySelectorAll(".voiced-answer")].every((item) => item.firstElementChild.matches(".voice")),
      behind: node.querySelectorAll(".voice-behind").length,
      open: node.querySelectorAll(".voice-behind[open]").length,
      kinds: [...new Set([...node.querySelectorAll(".voice p[data-kind]")].map((p) => p.dataset.kind))],
      chips: [...node.querySelectorAll(".ask-next button")].map((b) => Math.round(b.getBoundingClientRect().height)),
      text: node.querySelector(".voice")?.innerText ?? "",
      older: document.querySelectorAll(".ask-next").length,
    }));
    const wide = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
    const problems = [
      seen.voices !== (want.answers ?? 1) && `${seen.voices} voices`,
      !seen.first && "voice not first",
      seen.open > 0 && "what is behind is open",
      want.shape && !["direct", "chart", "timing", "step", "offer"].every((kind) => seen.kinds.includes(kind)) && `kinds ${seen.kinds}`,
      want.shape && seen.behind !== (want.answers ?? 1) && "nothing behind it",
      want.reply && seen.behind > 0 && "evidence beside a guarded reply",
      (want.has ?? []).some((word) => !seen.text.includes(word)) && "help line missing",
      seen.chips.length !== 3 && `${seen.chips.length} chips`,
      seen.chips.some((height) => height < 44) && `chip heights ${seen.chips}`,
      seen.older !== 1 && "chips under an older answer",
      LANG === "hi" && /[A-Za-z]{4,}/.test(seen.text.replace("Tele-MANAS", "")) && "English in the Hindi voice",
      wide && "OVERFLOW",
    ].filter(Boolean);
    if (problems.length) failed += 1;
    if (problems.length || width === 360) console.log(`${problems.length ? "FAIL" : "PASS"} ${width}px ${theme} ${LANG} ${question ?? "(tapped)"} ${problems.join("; ")}`);
    if (out && [390, 1440].includes(width) && [0, 5, 9, 10, 11].includes(index)) await turn.screenshot({ path: `${out}/voice-${LANG}-${width}-${theme}-${index}.png` });
  }
  await ctx.close();
}
await Promise.all([360, 390, 430, 1440].flatMap((width) => ["light", "dark"].map((theme) => run(width, theme))));
await browser.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
