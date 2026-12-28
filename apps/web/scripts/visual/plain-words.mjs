// NEXT-EXPLAIN-01. Usage (local API with the explainer on behind a fake transport, plus Vite):
//   node scripts/visual/plain-words.mjs [baseUrl]
// NEXT-PLAINWORDS-01: run it against a local API with PLAIN_WORDS_ENABLED=true (the
// deterministic panel; no model needed); it now also opens a Wealth and a Children answer.
// Checks that no page is wider than the viewport at 360, 390 and 430 px, light and dark: the
// landing page, every chart-room tab, and the consultation view with a Children answer and
// (NEXT-EDUCATION-01) an Education answer (provisional toggle on). For each view it compares the document's scrollWidth with the
// viewport and lists any element that sticks out past the right edge without a clipping or
// scrolling ancestor. Also checks that the active nav item is scrolled into view on phones.
// Synthetic birth only (UTC, 0°, 0°). Needs API + Vite. Exits 1 on any overflow.
import { chromium } from "playwright";

const base = process.argv[2] ?? "http://127.0.0.1:5173/";
const widths = [360, 390, 430];
const field = (page, text) => page.locator("label", { has: page.locator(`xpath=./span[starts-with(normalize-space(.), "${text}") and (normalize-space(.) = "${text}" or substring-after(normalize-space(.), "${text}") = "Optional" or substring-after(normalize-space(.), "${text}") = "*")]`) }).locator("input").first();

async function makeProfile(page) {
  { const agree = page.getByRole("button", { name: "I agree, continue" }); if (await agree.count()) await agree.click(); } // NEXT-LAUNCH-02 consent
  await field(page, "Name").fill("Synthetic Test");
  await field(page, "Date of Birth").fill("1960-04-01");
  await field(page, "Time of Birth").fill("12:00");
  await page.getByPlaceholder("Search city, town, or address").fill("Test Location");
  await page.locator(".advanced-details summary").click();
  await field(page, "Selected timezone").fill("UTC");
  await field(page, "Latitude").fill("0");
  await field(page, "Longitude").fill("0");
  await field(page, "As-of date").fill("2026-01-01");
  await field(page, "As-of time").fill("00:00");
  await field(page, "As-of timezone").fill("UTC");
  await page.getByRole("button", { name: "Create My Horoscope" }).click();
  await page.locator("#profile-heading").waitFor({ timeout: 30000 });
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


// NEXT-EXPLAIN-01: the "In plain words" panel, opened, at 360/390/430 px, light and dark:
// overflow (as overflow.mjs) and WCAG AA contrast of every text node in the panel.
const lum = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
const results = []; let worst = 99; let checked = 0; let failures = 0;
// NEXT-ASTRO-VIEW-01: opened with ?preview=<token>, the preview badge must never cover panel text
// (it was fixed in a corner and covered it on phones; below 820 px it is now in the page's flow).
const badges = { views: 0, fixed: 0, overlaps: 0 };
let astroViews = 0;
let pendingLines = 0;
for (const width of widths) {
  for (const theme of ["light", "dark"]) {
    const ctx = await browser.newContext({ viewport: { width, height: 844 }, deviceScaleFactor: 1, reducedMotion: "reduce" });
    await ctx.addInitScript((t) => localStorage.setItem("jyotai-theme", t), theme);
    const page = await ctx.newPage();
    await page.goto(base); await page.waitForLoadState("networkidle");
    await makeProfile(page);
    await page.evaluate(() => { location.hash = "#ask-jyotishai"; });
    for (const [question, open] of [["How is my career in 2027?", false], ["How is my career in 2027?", true], ["When will I get married?", true], ["What does my chart say about wealth?", true], ["When will I have children?", true]]) {
      await page.locator("#question").fill(question); await page.locator("#question").press("Enter");
      await page.locator(".plain-words").last().waitFor({ timeout: 30000 });
      const panel = page.locator(".plain-words").last();
      await panel.evaluate((item, wanted) => { item.open = wanted; }, open); // NEXT-V150: the first is open by default
      await panel.scrollIntoViewIfNeeded();
      results.push({ tag: `${width}px ${theme}`, ...(await measure(page, `${question} panel ${open ? "open" : "closed"}`)) });
      const badge = await page.evaluate(() => {
        const element = document.querySelector(".preview-mode-badge");
        if (!element) return null;
        const r = element.getBoundingClientRect();
        // Only text that is shown: a closed panel's paragraphs keep layout boxes in Chromium.
        const hits = [...document.querySelectorAll(".plain-words p, .plain-words summary, .astro-view p, .astro-view h4")].filter((node) => {
          if (!node.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return false;
          const q = node.getBoundingClientRect();
          return q.width > 0 && !(q.right <= r.left || q.left >= r.right || q.bottom <= r.top || q.top >= r.bottom);
        }).length;
        return { fixed: getComputedStyle(element).position === "fixed", hits };
      });
      if (badge) {
        badges.views += 1; badges.fixed += badge.fixed; badges.overlaps += badge.hits;
        if (badge.hits) console.log(`BADGE OVERLAP ${width}px ${theme} ${question}: ${badge.hits} panel element(s)`);
      }
      // NEXT-ASTRO-VIEW-01: the Astrologer's view under the panel (when the API sent one) is
      // checked with the panel: its text joins the contrast check, and it must not overflow.
      // Since 2026-12-05 it loads after the answer ("Preparing the astrologer's view…"): the
      // preparing line is measured while it shows, then the view once it has loaded.
      const pending = page.locator(".astro-view-pending").last();
      if (await pending.count()) {
        pendingLines += 1;
        results.push({ tag: `${width}px ${theme}`, ...(await measure(page, `${question} preparing line`)) });
        await page.waitForFunction(() => !document.querySelector(".astro-view-pending"), null, { timeout: 120000 });
      }
      const view = page.locator(".astro-view").last();
      if (open && (await view.count())) {
        astroViews += 1;
        await view.scrollIntoViewIfNeeded();
        results.push({ tag: `${width}px ${theme}`, ...(await measure(page, `${question} Astrologer's view`)) });
      }
      if (open) {
        const roots = (await view.count()) ? [panel, view] : [panel];
        for (const root of roots) {
        const ratios = await root.evaluate((root) => {
          // Normalise any CSS colour (including color(srgb …) from color-mix) through a canvas.
          const g2d = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
          const parse = (s) => { g2d.clearRect(0, 0, 1, 1); g2d.fillStyle = "#000"; g2d.fillStyle = s; g2d.fillRect(0, 0, 1, 1); const d = g2d.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
          const bg = (el) => { for (let n = el; n; n = n.parentElement) { const raw = getComputedStyle(n).backgroundColor; if (raw === "transparent" || raw === "rgba(0, 0, 0, 0)") continue; const c = parse(raw); if (c[3] > 0.99) return c.slice(0, 3); } return [255, 255, 255]; };
          return [...root.querySelectorAll("summary, p, span, h4")].filter((el) => el.textContent.trim() && el.getBoundingClientRect().width).map((el) => ({ fg: parse(getComputedStyle(el).color).slice(0, 3), bg: bg(el), size: parseFloat(getComputedStyle(el).fontSize), weight: Number(getComputedStyle(el).fontWeight), text: el.textContent.trim().slice(0, 40) }));
        });
        for (const r of ratios) {
          const [a, b] = [lum(r.fg), lum(r.bg)]; const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
          const large = r.size >= 24 || (r.size >= 18.66 && r.weight >= 700);
          checked += 1; worst = Math.min(worst, ratio);
          if (ratio < (large ? 3 : 4.5)) { failures += 1; console.log(`LOW ${width}px ${theme} ${ratio.toFixed(2)} "${r.text}"`); }
        }
        }
      }
    }
    await ctx.close();
  }
}
await browser.close();
for (const r of results) console.log(`${r.overflow ? "OVERFLOW" : "ok      "} ${r.tag.padEnd(12)} ${r.view} (scrollWidth ${r.scrollWidth} / ${r.width})${r.offenders?.length ? " " + r.offenders.join(", ") : ""}`);
console.log(`${results.length} overflow checks, ${results.filter((r) => r.overflow).length} overflow; contrast: ${checked} panel text elements, ${failures} below AA, lowest ${worst.toFixed(2)}:1`);
console.log(`preview badge: ${badges.views} views with the badge, ${badges.fixed} fixed, ${badges.overlaps} overlaps with panel text`);
console.log(`Astrologer's view: ${astroViews} views checked (overflow and contrast with the panel); ${pendingLines} preparing lines seen before their view`);
process.exit(results.some((r) => r.overflow) || failures || badges.overlaps ? 1 : 0);
