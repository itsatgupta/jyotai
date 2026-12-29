// NEXT-DOMAIN. Usage: AUDIT_LANG=hi node scripts/visual/form-errors.mjs [baseUrl] [outDir]
// The birth form with its errors showing: fields side by side keep their labels and inputs on one
// line and at one height, and no placeholder is cut mid-letter. No birth detail is entered and
// nothing is sent. Exits 1 on a failure.
import { mkdirSync } from "node:fs";
import { chromium } from "playwright";
import { L, LANG, initLanguage } from "./lang.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const out = process.argv[3];
if (out) mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
let failed = 0;
for (const width of [360, 430, 820, 1100, 1440]) {
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  await initLanguage(page);
  await page.goto(base);
  const agree = page.getByRole("button", { name: L("I agree, continue") });
  if (await agree.count()) await agree.click();
  const form = page.locator("#birth-profile");
  await form.getByRole("button", { name: L("Create My Horoscope") }).click();
  await form.getByText(L("Enter your birth date.")).waitFor();
  const { rows, wrong } = await form.evaluate((node) => {
    const wrong = [];
    let rows = 0;
    for (const grid of node.querySelectorAll(".form-grid")) {
      const byTop = new Map();
      for (const label of grid.querySelectorAll(":scope > label")) {
        const input = label.querySelector("input");
        if (!input.getClientRects().length) continue;
        const top = Math.round(label.getBoundingClientRect().top);
        const box = input.getBoundingClientRect();
        byTop.set(top, [...(byTop.get(top) ?? []), { name: label.querySelector("span").textContent, top: box.top, height: box.height }]);
        if (input.placeholder && getComputedStyle(input).textOverflow !== "ellipsis") wrong.push(`cut: ${input.placeholder}`);
      }
      for (const [first, ...rest] of byTop.values()) {
        if (rest.length) rows += 1;
        for (const other of rest) if (Math.abs(first.top - other.top) > 1 || Math.abs(first.height - other.height) > 1) wrong.push({ first, other });
      }
    }
    return { rows, wrong };
  });
  if (wrong.length) failed += 1;
  console.log(`${wrong.length ? "FAIL" : "PASS"} ${width}px ${LANG} rows of two: ${rows} ${JSON.stringify(wrong)}`);
  if (out) await form.screenshot({ path: `${out}/form-errors-${LANG}-${width}.png` });
  await page.close();
}
await browser.close();
process.exit(failed ? 1 : 0);
