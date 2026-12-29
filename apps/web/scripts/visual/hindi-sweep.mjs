// NEXT-V184. Usage: node scripts/visual/hindi-sweep.mjs [baseUrl] [report.json]
// Every page in Hindi, with every tab and disclosure opened: lists each text and each spoken label
// (aria-label, title, placeholder, alt) that still holds an English word, and exits 1 when one is
// not allowed below (ALLOWED, KEPT). Synthetic birth only (UTC, 0°, 0°). Needs API + Vite.
import { chromium } from "playwright";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

process.env.AUDIT_LANG = "hi";
const { L, initLanguage } = await import("./lang.mjs");
const { makeProfile } = await import("./profile.mjs");
const base = process.argv[2] ?? "http://localhost:5173/";
const report = process.argv[3];
const pin = JSON.parse(fs.readFileSync(new URL("./audit-browser.json", import.meta.url), "utf8"));
const executablePath = process.env.CHROME_PATH ?? path.join(os.homedir(), "Library/Caches/ms-playwright", `chromium_headless_shell-${pin.chromiumRevision}`, "chrome-headless-shell-mac-arm64/chrome-headless-shell");
const browser = await chromium.launch({ executablePath });
const found = new Map();
// Names, codes and keys that stay in Latin letters.
const ALLOWED = /\b(D\d+|PDF|AI|ID|IP|UTC|IANA|BPHS|OCR|DRAFT|AstroAtul|WhatsApp|Geoapify|Vercel|Render|Tele-MANAS|Enter|Shift|Home|Hz|Asia\/Kolkata|OnlineJyotish|aaps\.space|archive\.org|wisdomlib|ParasharaHoraSastra|Test Location|Language|career-timing-status)\b|\(true\)/g;
// Rule, fact and release ids: no spaces, with a dot, colon, underscore, "@" or digit in them.
const IDS = /[\w./:@+-]*[._:@\d][\w./:@+-]*/g;
// What is not the app's own wording: the reader's question; Sanskrit; source citations. NEXT-V192:
// the evidence of a reading and the themes of a period are in Hindi, so they are checked too.
const KEPT = [".consultation-question", ".language-switch", ".match-reply > strong", "[lang=sa]", ".claim-list > p", ".reply-evidence > p", ".rule-diagnostics", ".comparison-provenance", ".yogas-sources", ".routing-details"];
const residue = (text) => (text.replace(ALLOWED, " ").replace(IDS, " ").match(/[A-Za-z]{2,}/g) ?? []).join(" ");

async function sweep(page, view) {
  await page.waitForTimeout(200);
  await page.evaluate(() => document.querySelectorAll("details").forEach((item) => { item.open = true; }));
  await page.waitForTimeout(100);
  const items = await page.evaluate((kept) => {
    const out = [];
    const where = (node) => { const parts = []; for (let at = node; at && at !== document.body && parts.length < 3; at = at.parentElement) parts.unshift(at.tagName.toLowerCase() + (typeof at.className === "string" && at.className ? `.${at.className.trim().split(/\s+/)[0]}` : "")); return parts.join(" > "); };
    const lang = (node) => (node.closest(kept) ? "kept" : "own");
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode; const parent = node.parentElement;
      if (!parent || ["SCRIPT", "STYLE", "NOSCRIPT"].includes(parent.tagName)) continue;
      if (/[A-Za-z]{2}/.test(node.data) && parent.checkVisibility()) out.push({ kind: "text", text: node.data.replace(/\s+/g, " ").trim(), where: where(parent), lang: lang(parent) });
    }
    for (const node of document.body.querySelectorAll("[aria-label],[title],[placeholder],[alt],[aria-valuetext],[aria-roledescription],[aria-description]")) for (const name of ["aria-label", "title", "placeholder", "alt", "aria-valuetext", "aria-roledescription", "aria-description"]) {
      const value = node.getAttribute(name);
      if (value && /[A-Za-z]{2}/.test(value)) out.push({ kind: name, text: value.replace(/\s+/g, " ").trim(), where: where(node), lang: lang(node) });
    }
    if (/[A-Za-z]{2}/.test(document.title)) out.push({ kind: "tab title", text: document.title, where: "head", lang: "own" });
    return out;
  }, KEPT.join(", "));
  for (const item of items) { const key = `${item.kind}|${item.text}|${item.where}`; if (!found.has(key)) found.set(key, { ...item, view }); }
}

async function ask(page, question) {
  const before = await page.locator("#question").count();
  if (!before) return;
  await page.locator("#question").fill(question);
  await page.locator("#question").press("Enter");
  await page.waitForFunction(() => !document.querySelector("#question")?.disabled, null, { timeout: 40000 }).catch(() => undefined);
  await page.waitForLoadState("networkidle");
  await sweep(page, `answer: ${question}`);
}
const QUESTIONS = [
  ["How is my career in 2027?", "What are my Dasha periods in 2027?", "Why?", "What about 2028?", "Compare 2027 and 2028 for my career"],
  ["What does my chart say about marriage?", "How will my marriage be in 2027?"],
  ["How is my wealth?", "Will I be rich in 2027?"], ["Tell me about property", "Will I buy a house in 2027?"],
  ["When will I have children?"], ["How will my studies go in 2027?", "Which Dasha applies?", "Will I pass my exams?"],
  ["Business"], ["Spirituality"], ["Travel"], ["Friends"], ["How is my health?"], ["Am I in Sade Sati?"], ["Am I Manglik?"], ["hello"], ["Which year is best for my career?"],
  ["How is my relationship with my family?"], ["Should I do business or a job?", "Will I work or study abroad?", "Which Dasha am I in now?", "How will next year be for me?", "Why?", "What are my lucky numbers?"],
];
async function openPages() {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: "no-preference" });
  const page = await context.newPage();
  await initLanguage(page);
  await page.goto(base); await page.waitForLoadState("networkidle");
  await sweep(page, "home");
  await page.getByRole("button", { name: L("I agree, continue") }).click();
  await sweep(page, "birth form");
  await page.locator("#birth-profile button[type=submit]").click();
  await sweep(page, "birth form, errors");
  await page.goto(`${base}#about`); await sweep(page, "about");
  await page.getByRole("button", { name: L("Delete my data") }).click(); await sweep(page, "about, delete");
  await page.getByRole("button", { name: L("Cancel") }).click();
}

async function chartPages([date, time]) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  await initLanguage(page);
  await page.goto(base); await page.waitForLoadState("networkidle");
  await makeProfile(page, date, time);
  for (const selector of ["#yogas .yogas", "#transits-now .transits", '[data-in-short="house-lords"]']) await page.locator(selector).first().waitFor({ timeout: 30000 });
  await sweep(page, `chart ${date}`);
  const tabs = page.locator(".tablist [role=tab]");
  for (let index = 0; index < await tabs.count(); index += 1) {
    await tabs.nth(index).click(); await page.waitForLoadState("networkidle"); await page.waitForTimeout(300);
    await sweep(page, `chart ${date}, tab ${await tabs.nth(index).innerText()}`);
  }
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  await sweep(page, "consultation");
  await page.getByRole("switch", { name: L("Show provisional interpretations (beta)") }).check();
  for (const group of QUESTIONS) {
    for (const question of group) await ask(page, question);
    const fresh = page.getByRole("button", { name: L("New Consultation") });
    if (await fresh.count()) await fresh.first().click();
  }
  await page.evaluate(() => { location.hash = "#match-charts"; });
  const scope = page.locator("#match-birth"); await scope.waitFor();
  await sweep(page, "match, form");
  await scope.getByLabel(L("Date of Birth")).fill("1962-07-15");
  await scope.getByLabel(L("Time of Birth")).fill("06:30");
  await scope.getByPlaceholder(L("Search city, town, or address")).fill("Test Location");
  await scope.locator(".advanced-details").evaluate((node) => { node.open = true; });
  await scope.getByLabel(L("Selected timezone")).fill("UTC");
  await scope.getByLabel(L("Latitude")).fill("0"); await scope.getByLabel(L("Longitude")).fill("0");
  await page.getByLabel(L("the bride's side")).check();
  await page.locator(".match-permission input").check();
  await page.getByRole("button", { name: L("Calculate the match") }).click();
  await page.locator(".match-table").waitFor({ timeout: 30000 });
  await sweep(page, "match, result");
  await page.locator("#match-question-input").fill("Should I marry her?");
  await page.getByRole("button", { name: L("Ask") }).click();
  await page.locator(".match-reply").waitFor({ timeout: 30000 });
  await sweep(page, "match, reply");
}

await Promise.all([openPages(), ...[["1960-04-01", "12:00"], ["1970-03-24", "10:00"]].map(chartPages)]);
await browser.close();

const items = [...found.values()].map((item) => ({ ...item, english: residue(item.text) }));
if (report) fs.writeFileSync(report, JSON.stringify(items, null, 1));
const left = items.filter((item) => item.lang === "own" && item.english);
for (const item of left) console.log(`ENGLISH ${item.view} | ${item.kind} | ${item.where} | ${item.english.slice(0, 80)} | ${item.text.slice(0, 160)}`);
console.log(JSON.stringify({ distinct: items.length, english_left: left.length }));
process.exit(left.length ? 1 : 0);
