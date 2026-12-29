// NEXT-DOMAIN. Usage: AUDIT_LANG=hi node scripts/visual/live-domain.mjs [siteUrl] [outDir]
// One reader's journey on the live site, one page and one step at a time: the page loads, a chart is
// made, a question is answered and the PDF is downloaded, with no console error, no refused
// (CORS) request and no reply of 400 or more. Synthetic birth only. Exits 1 on a failure.
import { mkdirSync, readFileSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "https://astroatul.com/";
const out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
await initLanguage(page);
const errors = [];
const calls = new Set();
page.on("console", (message) => { if (message.type() === "error") errors.push(message.text().slice(0, 220)); });
page.on("pageerror", (error) => errors.push(error.message.slice(0, 220)));
// The app cancels a place search itself when the form is sent or the text changes; a request that the
// server or the browser refuses (CORS) fails with another error and also shows in the console.
const cancelled = (request) => request.url().endsWith("/locations/search") && request.failure()?.errorText === "net::ERR_ABORTED";
page.on("requestfailed", (request) => cancelled(request) || errors.push(`failed: ${request.method()} ${new URL(request.url()).pathname} ${request.failure()?.errorText}`));
page.on("response", (response) => { const url = new URL(response.url()); if (url.pathname.startsWith("/api/")) calls.add(`${response.status()} ${url.host}${url.pathname}`); });
let failed = false;
async function step(name, run) {
  if (failed) { console.log(`SKIP ${LANG} ${name}`); return; }
  try { console.log(`PASS ${LANG} ${name}: ${await run()}`); }
  catch (error) { failed = true; console.log(`FAIL ${LANG} ${name}: ${String(error.message).split("\n")[0]}`); }
}
await step("loads", async () => {
  const reply = await page.goto(base);
  await page.waitForLoadState("networkidle");
  const tls = await reply.securityDetails();
  return `${reply.status()} at ${page.url()}, ${await page.locator(".app-version").first().innerText()}, certificate ${tls?.subjectName} by ${tls?.issuer}, canonical ${await page.locator("link[rel=canonical]").getAttribute("href").catch(() => "none")}`;
});
await step("chart", async () => {
  await makeProfile(page);
  await page.waitForLoadState("networkidle");
  return `${await page.locator(".kundli-card .eyebrow").first().innerText()}, ${await page.locator(".kundli-ascendant").first().textContent()}`;
});
await step("PDF", async () => {
  const button = page.getByRole("button", { name: L("Download my horoscope (PDF)") }).first();
  const [download] = await Promise.all([page.waitForEvent("download", { timeout: 90000 }), button.click()]);
  const file = readFileSync(await download.path());
  if (file.subarray(0, 5).toString() !== "%PDF-") throw new Error("not a PDF");
  return `${download.suggestedFilename()}, ${file.length} bytes`;
});
await step("question", async () => {
  if (!(await page.locator("#question").isVisible())) await page.locator("nav a[href='#consultation']:visible").first().click();
  await page.locator("#question").fill(LANG === "hi" ? "मेरा करियर 2027 में कैसा रहेगा?" : "How is my career in 2027?");
  await page.locator("#question").press("Enter");
  await page.locator("article.detailed-answer").first().waitFor({ timeout: 60000 });
  return (await page.locator("article.detailed-answer").first().innerText()).replace(/\s+/g, " ").slice(0, 160);
});
if (out) await page.screenshot({ path: `${out}/live-${LANG}.png` });
console.log(`${errors.length ? "FAIL" : "PASS"} ${LANG} console and network: ${JSON.stringify(errors)}`);
console.log(`calls: ${[...calls].join(" | ")}`);
await browser.close();
process.exit(failed || errors.length ? 1 : 0);
