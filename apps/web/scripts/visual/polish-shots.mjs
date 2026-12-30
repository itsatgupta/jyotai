// NEXT-POLISH. Usage: AUDIT_LANG=hi node scripts/visual/polish-shots.mjs <outDir> [baseUrl] [tag]
// Phone pictures of the consultation's toolbar and the area cards, folded and open; fails if the drafts'
// switch or its line is shown, if a card with readings denies them, or if the page is wider than the screen.
import { mkdirSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";
const [out, base = "http://localhost:5173/", tag = "after"] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, reducedMotion: "reduce" });
await initLanguage(ctx);
const page = await ctx.newPage();
await page.goto(base);
await makeProfile(page, "1990-05-15", "10:30", "2026-12-30");
const cards = page.locator(".insight-card");
await cards.first().waitFor({ timeout: 60000 });
await page.locator("#transits-now .transits").waitFor({ timeout: 60000 });
const report = await cards.evaluateAll((items) => items.map((item) => [item.querySelector("h3").textContent, item.className.match(/insight-(match|readings|no-match|no-rule|unknown|unavailable)/)[1], item.querySelectorAll(".texts-say-item").length, item.querySelector(":scope > p")?.textContent ?? ""]));
for (const line of report) console.log(line.join(" · "));
const wide = async () => page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
let failed = report.some(([, state, readings]) => (state === "readings") !== (readings > 0)) || await wide();
const shot = async (locator, name) => locator.screenshot({ path: `${out}/${name}-${LANG}-${tag}.png` });
await shot(page.locator(".insight-grid"), "cards");
const list = page.locator(".insight-readings-list");
if (await list.count()) { await list.first().locator("summary").click(); await shot(page.locator(".insight-readings").first(), "card-open"); failed ||= await wide(); }
await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
await page.locator("#question").waitFor();
await page.locator(".consultation-toolbar").evaluate((item) => scrollTo({ top: item.getBoundingClientRect().top + scrollY - 190, behavior: "instant" }));
await page.waitForTimeout(400);
failed ||= await page.getByRole("switch", { name: L("Show provisional interpretations (beta)") }).count() > 0;
await page.screenshot({ path: `${out}/consultation-${LANG}-${tag}.png` });
await browser.close();
console.log(failed ? "FAIL" : "PASS");
process.exit(failed ? 1 : 0);
