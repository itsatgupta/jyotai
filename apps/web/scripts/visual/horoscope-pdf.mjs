// NEXT-V150. Usage: AUDIT_LANG=hi node scripts/visual/horoscope-pdf.mjs [baseUrl] [outDir]
// "Download my horoscope (PDF)" on the chart page and after an answer: the button is in view, at least
// 44 px high and not wider than the page at 360/390/430/1440 px, and pressing it downloads a PDF with
// the language's file name. Synthetic birth only. Needs API + Vite.
import { readFileSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const out = process.argv[3];
const name = LANG === "hi" ? "astroatul-horoscope-hindi.pdf" : "astroatul-horoscope.pdf";
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
let failed = 0;
async function check(page, width, place, block) {
  const button = block.getByRole("button", { name: L("Download my horoscope (PDF)") });
  await button.scrollIntoViewIfNeeded();
  const box = await button.boundingBox();
  const wide = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
  const [download] = await Promise.all([page.waitForEvent("download", { timeout: 90000 }), button.click()]);
  const file = readFileSync(await download.path());
  await block.getByText(L("Your PDF is ready: look in your downloads.")).waitFor();
  const ok = box.height >= 44 && box.x >= 0 && box.x + box.width <= width && !wide && download.suggestedFilename() === name && file.subarray(0, 5).toString() === "%PDF-";
  if (!ok) failed += 1;
  console.log(`${ok ? "PASS" : "FAIL"} ${width}px ${LANG} ${place} ${download.suggestedFilename()} ${file.length} bytes`);
  if (out && width === 390) await block.screenshot({ path: `${out}/horoscope-button-${LANG}-${place}.png` });
}
// WIDTHS=390 for the live site: its free server makes one PDF at a time in good time, not four.
const widths = (process.env.WIDTHS ?? "360,390,430,1440").split(",").map(Number);
await Promise.all(widths.map(async (width) => {
  const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce", acceptDownloads: true });
  await initLanguage(context);
  const page = await context.newPage();
  await page.goto(base);
  await makeProfile(page, "1990-05-15", "10:30", "2026-12-28");
  await check(page, width, "chart", page.locator("#dashboard > .horoscope-download"));
  await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
  await page.locator("#question").fill("What does my chart say about career?");
  await page.getByRole("button", { name: L("Ask AstroAtul") }).click();
  const turn = page.locator('.consultation-turn[data-turn="1"]');
  await turn.waitFor({ timeout: 60000 });
  await check(page, width, "answer", turn.locator(".horoscope-download"));
  await context.close();
}));
await browser.close();
process.exit(failed ? 1 : 0);
