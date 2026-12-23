// NEXT-LAUNCH-02. Usage:
//   node scripts/visual/privacy-journey.mjs <outDir> [baseUrl]
// The consent and "Delete my data" flow on a phone (390 x 844, light theme), in a fresh browser:
// 1 the consent notice before the first chart (no API call before agreeing), 2 the birth form
// after agreeing, 3 the footer disclaimer, 4 the About page disclaimer, 5 its privacy notice,
// 6 the delete confirmation, 7 the deleted status, 8 the consent notice shown again. Between 2
// and 6 a chart is made and two consultations are asked. Checks that the place search is a POST
// with no query string, that the delete sends every consultation id of the page, that the server
// then refuses a follow-up on them (409), that no "jyotai-" key is left in local or session
// storage, and that no page is wider than the viewport. Writes <outDir>/privacy-journey.json.
// Synthetic birth only (1960-04-01 12:00 UTC, 0°, 0°). Exits 1 on any failure.
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";

// NEXT-HINDI-02: AUDIT_LANG=hi runs this check in Hindi (the page starts in हिंदी, controls are
// found by their Hindi labels and the Hindi run types its questions in Devanagari).
const X = (english, hindi) => (LANG === "hi" ? hindi : english);
import fs from "node:fs";

const out = process.argv[2];
const base = process.argv[3] ?? "http://127.0.0.1:5173/";
if (!out) throw new Error("usage: privacy-journey.mjs <outDir> [baseUrl]");
fs.mkdirSync(out, { recursive: true });

const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "${L("Optional")}" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();
const overflow = (page) => page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) > document.documentElement.clientWidth);
const checks = [];
const check = (name, ok, detail = "") => { checks.push({ name, ok: Boolean(ok), detail }); console.log(ok ? "ok  " : "FAIL", name, detail); };

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, reducedMotion: "reduce" });
await initLanguage(ctx);
const page = await ctx.newPage();
const api = [];
page.on("request", (request) => { const url = request.url(); if (url.includes("/api/v1/")) api.push({ method: request.method(), url, body: request.postData() }); });
const shots = [];
async function shot(name, locator) {
  const target = locator ?? page;
  if (locator) await locator.evaluate((element) => element.scrollIntoView({ block: "start" }));
  await page.waitForTimeout(250);
  await target.screenshot({ path: `${out}/${name}.png` });
  shots.push({ name, overflow: await overflow(page) });
}

await page.goto(base);
await page.waitForLoadState("networkidle");
const consent = page.locator(".consent-section");
check("consent notice shown before the first chart", await consent.isVisible());
check("no birth form before agreeing", (await page.getByRole("button", { name: L("Create My Horoscope") }).count()) === 0);
check("no API call before agreeing", api.length === 0, `${api.length} calls`);
await shot("1-consent-notice", consent);

await page.getByRole("button", { name: L("I agree, continue") }).click();
check("consent stored in this browser", (await page.evaluate(() => localStorage.getItem("jyotai-consent"))) !== null);
await shot("2-birth-form-after-consent", page.locator("#birth-profile"));

await field(page, L("Name")).fill("Synthetic Test");
await field(page, L("Date of Birth")).fill("1960-04-01");
await field(page, L("Time of Birth")).fill("12:00");
await page.getByPlaceholder(L("Search city, town, or address")).fill("Synthetic Town");
await page.waitForTimeout(900);
const search = api.find((call) => call.url.includes("/locations/search"));
check("place search is a POST without a query string", search && search.method === "POST" && !search.url.includes("?") && !search.url.includes("Synthetic"), search ? `${search.method} ${new URL(search.url).pathname}` : "no search call");
await page.locator(".advanced-details summary").click();
for (const [label, value] of [["Selected timezone", "UTC"], ["Latitude", "0"], ["Longitude", "0"], ["As-of date", "2026-01-01"], ["As-of time", "00:00"], ["As-of timezone", "UTC"]]) await field(page, L(label)).fill(value);
await page.getByRole("button", { name: L("Create My Horoscope") }).click();
await page.locator("#profile-heading").waitFor({ timeout: 60000 });

await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
const turns = page.locator(".consultation-turn");
for (const [index, question] of [X("How is my career in 2027?", "2027 में मेरा करियर कैसा है?"), X("When will I get married?", "मेरी शादी कब होगी?")].entries()) {
  if (index > 0) await page.getByRole("button", { name: L("New Consultation") }).click();
  await page.locator("#question").fill(question);
  await page.locator("#question").press("Enter");
  await turns.first().locator(".consultation-assistant").waitFor({ timeout: 90000 });
}

await page.evaluate(() => { location.hash = "#top"; });
await shot("3-footer-disclaimer", page.locator(".preview-footer"));
check("footer shows the disclaimer", (await page.locator(".preview-footer .footer-disclaimer").innerText()).includes(X("does not predict a child's sex", "बच्चे के लिंग की भविष्यवाणी नहीं करता")));

await page.getByRole("link", { name: L("About"), exact: false }).first().click();
await page.locator(".about-page").waitFor();
await shot("4-about-disclaimer", page.locator(".about-page"));
check("About page shows the disclaimer", (await page.locator(".about-page").innerText()).includes(L("JyotAI does not predict, and will not hint at, the sex of a child.")));
await shot("5-about-your-data", page.locator("#privacy-heading").locator(".."));

const consultationIds = [];
const consultationResponses = api.filter((call) => call.url.endsWith("/api/v1/consultation")).length;
check("two consultations were asked", consultationResponses >= 2, `${consultationResponses} consultation calls`);

await page.getByRole("button", { name: L("Delete my data") }).click();
await shot("6-delete-confirm", page.locator("#about-your-data"));
const forgetRequest = page.waitForRequest((request) => request.url().includes("/consultation/forget"));
const forgetResponse = page.waitForResponse((response) => response.url().includes("/consultation/forget"));
await page.getByRole("button", { name: L("Yes, delete my data") }).click();
const sent = JSON.parse((await forgetRequest).postData() ?? "{}");
consultationIds.push(...(sent.consultation_ids ?? []));
const forgotten = await forgetResponse;
check("delete sends every consultation id of this page", consultationIds.length === 2, JSON.stringify(consultationIds.map((id) => id.slice(0, 8))));
check("server confirms the delete", forgotten.status() === 200 && (await forgotten.json()).status === "deleted");
// "Delete my data" also forgets the language choice, so the page is English from here on.
await page.getByRole("status").filter({ hasText: /Your data has been deleted|आपका डेटा हटा दिया गया है/ }).waitFor();
if (LANG === "hi") check("the page is back in English after Delete my data", (await page.evaluate(() => document.documentElement.lang)) === "en");
await shot("7-deleted", page.locator("#about-your-data"));
const left = await page.evaluate(() => [...Object.keys(localStorage), ...Object.keys(sessionStorage)].filter((key) => key.startsWith("jyotai-")));
check("no jyotai- key left in browser storage", left.length === 0, JSON.stringify(left));

const apiBase = new URL(api.find((call) => call.url.endsWith("/api/v1/consultation")).url).origin;
for (const id of consultationIds) {
  const status = await page.evaluate(async ([origin, consultationId]) => (await fetch(`${origin}/api/v1/consultation`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ birth_input: { birth_date: "1960-04-01", birth_time: "12:00:00", timezone: "UTC", latitude: 0, longitude: 0 }, as_of: "2026-01-01T00:00:00Z", question: "Why?", consultation_id: consultationId }) })).status, [apiBase, id]);
  check(`server refuses a follow-up on deleted consultation ${id.slice(0, 8)}`, status === 409, `HTTP ${status}`);
}

await page.getByRole("link", { name: "Overview" }).click();
await page.locator(".consent-section").waitFor();
check("consent notice shown again, no chart left", (await page.locator("#profile-heading").count()) === 0);
await shot("8-consent-again", page.locator(".consent-section"));

for (const item of shots) check(`no horizontal overflow: ${item.name}`, !item.overflow);
await browser.close();
const pass = checks.every((item) => item.ok);
fs.writeFileSync(`${out}/privacy-journey.json`, JSON.stringify({ base, viewport: "390x844", pass, checks, screenshots: shots.map((item) => `${item.name}.png`) }, null, 2) + "\n");
console.log(pass ? "PASS" : "FAIL", `${checks.filter((item) => item.ok).length}/${checks.length} checks`);
if (!pass) process.exit(1);
