// NEXT-V170. Usage: AUDIT_LANG=hi node scripts/visual/site-links.mjs [baseUrl] [outDir]
// The footer and the About page's "A free community service" card at 360/390/430 px and 1440 px,
// light and dark: the free-service line, the version, and the links to WhatsApp and email with no
// birth detail in them; nothing wider than the page. EXPECT_LINKS=0 checks a build without
// contacts (no link, no consultation line). SERIAL=1 opens one page at a time (the live site). Synthetic birth and contacts only. Needs API + Vite.
import { mkdirSync, readFileSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";
import { makeProfile } from "./profile.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const expected = process.env.EXPECT_LINKS === "0" ? "" : "consult-whatsapp,consult-email,feedback";
const version = `v${JSON.parse(readFileSync(new URL("../../package.json", import.meta.url))).version}`;
const free = L("AstroAtul is a free community service. It has no ads and takes no payments.");
const note = L("Personal consultations are arranged directly and are not part of the app.");
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const failures = [];
async function run(width, theme) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  await initLanguage(ctx);
  await ctx.addInitScript((value) => localStorage.setItem("jyotai-theme", value), theme);
  const page = await ctx.newPage();
  await page.goto(base);
  await makeProfile(page, "1990-05-15", "10:30", "2026-12-28");
  const look = async (selector) => {
    const scope = page.locator(selector);
    const text = await scope.innerText();
    const links = await scope.locator("[data-link]").evaluateAll((items) => items.map((item) => ({ id: item.dataset.link, href: decodeURIComponent(item.href) })));
    const personal = links.filter(({ href }) => /1990|10:30|15 May/.test(href)).length;
    return { ids: links.map(({ id }) => id).join(","), page: links.at(-1)?.href.match(/\r\n([^\r]*)\r\n/)?.[1] ?? "", personal, words: text.includes(free) && text.includes(version) && text.includes(note) === Boolean(expected) };
  };
  const wide = () => page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
  const footer = await look(".preview-footer");
  let overflow = await wide();
  if (out && [390, 1440].includes(width)) await page.locator(".preview-footer").screenshot({ path: `${out}/footer-${LANG}-${width}-${theme}.png` });
  await page.locator(".footer-links a[href='#about']").click();
  const card = await look("#about-service");
  overflow ||= await wide();
  if (out && [390, 1440].includes(width)) await page.locator("#about-service").screenshot({ path: `${out}/about-${LANG}-${width}-${theme}.png` });
  const ok = [footer, card].every((part) => part.ids === expected && part.words && part.personal === 0) && !overflow;
  console.log(`${ok ? "PASS" : "FAIL"} ${width}px ${theme} ${LANG} ${JSON.stringify({ footer, card })}${overflow ? " OVERFLOW" : ""}`);
  if (!ok) failures.push(width);
  await ctx.close();
}
const cases = [[360, "light"], [390, "light"], [390, "dark"], [430, "light"], [1440, "light"]];
if (process.env.SERIAL === "1") for (const [width, theme] of cases) await run(width, theme);
else await Promise.all(cases.map(([width, theme]) => run(width, theme)));
await browser.close();
process.exit(failures.length ? 1 : 0);
