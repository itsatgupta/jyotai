// NEXT-CHILDREN-01 (open item 21). Usage:
//   node scripts/visual/overflow.mjs [baseUrl]
// Checks that no page is wider than the viewport at 360, 390 and 430 px, light and dark: the
// landing page, every chart-room tab, and the consultation view with a Children answer and
// (NEXT-EDUCATION-01) an Education answer, and (NEXT-TIMING-FIX) Career and Marriage answers whose
// "In plain words" panel, opened, shows two commentaries (birth 1970-03-24 10:00) (NEXT-GENERAL-APPROVAL: with the readings
// under general approval, shown by default; the toggle on). For each view it compares the document's scrollWidth with the
// viewport and lists any element that sticks out past the right edge without a clipping or
// scrolling ancestor. Also checks that the active nav item is scrolled into view on phones.
// NEXT-MATCHING-01: and "Match two charts" (the form, the result with its walkthrough and sources
// open, and a guard reply). NEXT-YOGAS-01: the chart page waits for "Yogas in your chart".
// Synthetic birth only (UTC, 0°, 0°). Needs API + Vite. Exits 1 on any overflow.
import { chromium } from "playwright";
import { L, LANG, initLanguage, openReadings, openPanel } from "./lang.mjs";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const widths = [360, 390, 430];
const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "${L("Optional")}" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();

async function makeProfile(page, date = "1960-04-01", time = "12:00") {
  { const agree = page.getByRole("button", { name: L("I agree, continue") }); if (await agree.count()) await agree.click(); } // NEXT-LAUNCH-02 consent
  await field(page, L("Name")).fill("Synthetic Test");
  await field(page, L("Date of Birth")).fill(date);
  await field(page, L("Time of Birth")).fill(time);
  await page.getByPlaceholder(L("Search city, town, or address")).fill("Test Location");
  await page.locator(".advanced-details summary").click();
  await field(page, L("Selected timezone")).fill("UTC");
  await field(page, L("Latitude")).fill("0");
  await field(page, L("Longitude")).fill("0");
  await field(page, L("As-of date")).fill("2026-01-01");
  await field(page, L("As-of time")).fill("00:00");
  await field(page, L("As-of timezone")).fill("UTC");
  await page.getByRole("button", { name: L("Create My Horoscope") }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
  await page.locator("#yogas .yogas").waitFor({ timeout: 30000 }); // NEXT-YOGAS-01
  await page.locator("#transits-now .transits").waitFor({ timeout: 30000 }); // NEXT-TRANSITS-01
}

// NEXT-MATCHING-01: "Match two charts": the other person's form (scoped to its own section, since the
// profile editor shares its labels), synthetic UTC 0°/0°, then the result with the walkthrough and
// the sources opened, then a guard question.
export async function makeMatch(page, date = "1962-07-15", time = "06:30") {
  await page.evaluate(() => { location.hash = "#match-charts"; });
  const scope = page.locator("#match-birth");
  await scope.waitFor({ timeout: 30000 });
  await scope.getByLabel(L("Date of Birth")).fill(date);
  await scope.getByLabel(L("Time of Birth")).fill(time);
  await scope.getByPlaceholder(L("Search city, town, or address")).fill("Test Location");
  await scope.locator(".advanced-details summary").click();
  await scope.getByLabel(L("Selected timezone")).fill("UTC");
  await scope.getByLabel(L("Latitude")).fill("0");
  await scope.getByLabel(L("Longitude")).fill("0");
  await page.getByLabel(L("the bride's side")).check();
  await page.locator(".match-permission input").check();
  await page.getByRole("button", { name: L("Calculate the match") }).click();
  await page.locator(".match-table").waitFor({ timeout: 30000 });
  await page.locator(".match-plain-words > summary").click();
  await page.locator(".match-sources > summary").click();
}

async function measure(page, label) {
  await page.waitForTimeout(250);
  return page.evaluate((view) => {
    const width = document.documentElement.clientWidth;
    const scrollWidth = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
    const clips = (element) => {
      for (let node = element.parentElement; node && node !== document.body; node = node.parentElement) {
        const style = getComputedStyle(node);
        if (["hidden", "auto", "scroll", "clip"].includes(style.overflowX)) return true;
      }
      return false;
    };
    const offenders = [];
    for (const element of document.body.querySelectorAll("*")) {
      const rect = element.getBoundingClientRect();
      if (rect.width === 0 || rect.right <= width + 0.5 || clips(element)) continue;
      const style = getComputedStyle(element);
      if (style.position === "fixed" || style.visibility === "hidden") continue;
      offenders.push(`${element.tagName.toLowerCase()}${element.className && typeof element.className === "string" ? "." + element.className.trim().split(/\s+/).join(".") : ""} right=${Math.round(rect.right)}`);
    }
    return { view, width, scrollWidth, overflow: scrollWidth > width, offenders: offenders.slice(0, 8) };
  }, label);
}

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const results = [];
for (const width of widths) {
  for (const theme of ["light", "dark"]) {
    const ctx = await browser.newContext({ viewport: { width, height: 844 }, deviceScaleFactor: 1, reducedMotion: "reduce" });
    await initLanguage(ctx);
    await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
    const page = await ctx.newPage();
    await page.goto(base);
    await page.waitForLoadState("networkidle");
    const tag = `${width}px ${theme}`;
    results.push({ tag, ...(await measure(page, "landing")) });
    // NEXT-LAUNCH-02: the About page, then the delete confirmation
    await page.evaluate(() => { location.hash = "#about"; });
    results.push({ tag, ...(await measure(page, "about")) });
    await page.getByRole("button", { name: L("Delete my data") }).click();
    results.push({ tag, ...(await measure(page, "about delete confirm")) });
    await page.getByRole("button", { name: L("Cancel") }).click();
    await page.evaluate(() => { location.hash = "#top"; });
    await makeProfile(page);
    results.push({ tag, ...(await measure(page, "profile")) });
    // NEXT-YOGAS-01: "Yogas in your chart" with its walkthrough (when sent) and sources opened.
    await page.evaluate(() => document.querySelectorAll("#yogas details").forEach((d) => { d.open = true; }));
    results.push({ tag, ...(await measure(page, "yogas in your chart (opened)")) });
    await page.evaluate(() => document.querySelectorAll("#transits-now details").forEach((d) => { d.open = true; }));
    results.push({ tag, ...(await measure(page, "transits now (opened)")) });
    const tabs = page.locator(".tablist [role=tab]");
    for (let index = 0; index < (await tabs.count()); index += 1) {
      const tab = tabs.nth(index);
      const name = (await tab.textContent())?.trim();
      await tab.click();
      // NEXT-VARGAS-01: a divisional tab loads its charts, then its walkthrough and verse open.
      if (["D2", "D4", "D7", "D24"].includes(name)) {
        await page.locator(".varga-chart").waitFor({ timeout: 30000 });
        await page.evaluate(() => document.querySelectorAll(".varga-chart details").forEach((d) => { d.open = true; }));
      }
      results.push({ tag, ...(await measure(page, `tab ${name}`)) });
      const visible = await tab.evaluate((element) => {
        const list = element.closest(".tablist").getBoundingClientRect();
        const rect = element.getBoundingClientRect();
        return rect.left >= list.left - 1 && rect.right <= list.right + 1;
      });
      if (!visible) results.push({ tag, view: `tab ${name} not scrolled into view`, overflow: true, offenders: [] });
    }
    await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
    const toggle = page.getByRole("switch", { name: L("Show provisional interpretations (beta)") });
    await toggle.waitFor();
    await toggle.check();
    await page.locator("#question").fill("When will I have children?");
    await page.locator("#question").press("Enter");
    await openReadings(page);
    await page.locator(".general-approval-readings").first().waitFor({ timeout: 30000 });
    results.push({ tag, ...(await measure(page, "consultation (Children answer, toggle on)")) });
    // NEXT-EDUCATION-01: an Education timing answer in a new consultation (toggle on).
    await page.getByRole("button", { name: L("New Consultation") }).click();
    await page.locator("#question").fill("How will my studies go in 2027?");
    await page.locator("#question").press("Enter");
    await page.getByRole("heading", { name: L("Calculated education factors") }).waitFor({ timeout: 30000 });
    results.push({ tag, ...(await measure(page, "consultation (Education answer, toggle on)")) });
    const nav = await page.evaluate(() => {
      const active = document.querySelector("[aria-current=page]");
      if (!active) return null;
      let scroller = active.parentElement;
      while (scroller && getComputedStyle(scroller).overflowX === "visible") scroller = scroller.parentElement;
      if (!scroller) return true;
      const box = scroller.getBoundingClientRect();
      const rect = active.getBoundingClientRect();
      return rect.left >= box.left - 1 && rect.right <= box.right + 1;
    });
    if (nav === false) results.push({ tag, view: "active nav item not scrolled into view", overflow: true, offenders: [] });
    // NEXT-MATCHING-01: "Match two charts", the form and the result (walkthrough and sources open).
    await page.evaluate(() => { location.hash = "#match-charts"; });
    await page.locator("#match-birth").waitFor({ timeout: 30000 });
    results.push({ tag, ...(await measure(page, "match two charts (form)")) });
    await makeMatch(page);
    results.push({ tag, ...(await measure(page, "match two charts (result, panel and sources open)")) });
    await page.locator("#match-question-input").fill("Should I marry her?");
    await page.getByRole("button", { name: L("Ask") }).click();
    await page.locator(".match-reply").waitFor({ timeout: 30000 });
    results.push({ tag, ...(await measure(page, "match two charts (guard reply)")) });
    await ctx.close();
    // NEXT-TIMING-FIX: the longer panel (two commentaries), opened, in a fresh session.
    const cctx = await browser.newContext({ viewport: { width, height: 844 }, deviceScaleFactor: 1, reducedMotion: "reduce" });
    await initLanguage(cctx);
    await cctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
    const cpage = await cctx.newPage();
    await cpage.goto(base);
    await cpage.waitForLoadState("networkidle");
    await makeProfile(cpage, "1970-03-24", "10:00");
    await cpage.evaluate(() => { location.hash = "#ask-jyotishai"; });
    for (const [area, question] of [["Career", "How is my career in 2027?"], ["Marriage", "What does my chart say about marriage?"]]) {
      const before = await cpage.locator(".detailed-answer").count();
      await cpage.locator("#question").fill(question);
      await cpage.locator("#question").press("Enter");
      const answer = cpage.locator(".detailed-answer").nth(before);
      await answer.locator(".plain-words > summary").waitFor({ timeout: 30000 });
      await openPanel(answer.locator(".plain-words"));
      const shown = await answer.locator('.plain-words-commentary, .texts-say-item[data-kind="commentary"]').count(); // NEXT-V150: listed above the panel
      if (shown < 1) results.push({ tag, view: `${area} answer has no commentary`, overflow: true, offenders: [] });
      results.push({ tag, ...(await measure(cpage, `consultation (${area} answer, panel open, ${shown} commentaries)`)) });
    }
    await cctx.close();
  }
}
await browser.close();
let failed = 0;
for (const row of results) {
  const status = row.overflow ? "OVERFLOW" : "ok";
  if (row.overflow) failed += 1;
  console.log(`${status.padEnd(8)} ${row.tag.padEnd(12)} ${row.view}${row.scrollWidth ? ` (scrollWidth ${row.scrollWidth} / ${row.width})` : ""}${row.offenders?.length ? `\n         ${row.offenders.join("\n         ")}` : ""}`);
}
console.log(`${results.length} checks, ${failed} overflow`);
process.exit(failed ? 1 : 0);
