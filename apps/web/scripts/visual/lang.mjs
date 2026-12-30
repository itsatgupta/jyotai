// NEXT-HINDI-01: the browser checks in either language. AUDIT_LANG=hi starts every page in Hindi
// (the app's "jyotai-language" choice) and finds controls by their Hindi labels, read from the
// app's own dictionary (src/lib/hindi.ts), so the checks follow the texts the reader sees.
import { HINDI } from "../../src/lib/hindi.ts";

export const LANG = process.env.AUDIT_LANG === "hi" ? "hi" : "en";
/** The label as shown in the checked language. */
export const L = (english) => (LANG === "hi" ? HINDI[english] ?? english : english);
/** Start this browser context in the checked language. */
export async function initLanguage(ctx, { behind = true } = {}) {
  await ctx.addInitScript((language) => { if (language === "hi") localStorage.setItem("jyotai-language", "hi"); }, LANG);
  // NEXT-VOICE: the readings and facts fold away behind an answer's voice; the older checks look at
  // them, so they are opened as they arrive.
  if (behind) await ctx.addInitScript(() => new MutationObserver(() => document.querySelectorAll(".voice-behind:not([data-seen]), .evidence-questions:not([data-seen])").forEach((item) => { item.dataset.seen = "1"; item.open = true; })).observe(document, { childList: true, subtree: true }));
}

// NEXT-V11-REVIEWED: a reading Pandit Shastri approved carries this label and the date, everywhere.
export const REVIEWED_LABEL = L("Reviewed by Pandit Shastri");
export const READING_LABEL = `${REVIEWED_LABEL} · ${LANG === "hi" ? "23 दिसंबर 2026" : "23 Dec 2026"}`;
/** NEXT-GENTLE-LIVE: the label of a held reading's gentler wording. */
export const OWNER_LABEL = L("Owner-approved, not independently certified");
/** Every reading of ``scope`` (beside the facts and in an open walkthrough) carries its label;
 * ``owner``: how many are gentler wordings. */
export async function readingsLabelled(scope) {
  const labels = await scope.locator("[data-reading], [data-topic=reading]").evaluateAll((items) => items.map((item) => item.querySelector(".provisional-badge")?.textContent ?? ""));
  return { count: labels.length, owner: labels.filter((label) => label === OWNER_LABEL).length, ok: labels.length > 0 && labels.every((label) => label === READING_LABEL || label === OWNER_LABEL) };
}
/** The visible text of ``scope`` without its readings and quoted verses (words of the sources). */
export async function textWithoutReadings(scope) {
  let text = await scope.innerText();
  for (const part of (await scope.locator("[data-reading], [data-topic=reading], q").allInnerTexts()).sort((a, b) => b.length - a.length)) if (part) text = text.split(part).join(" ");
  return text;
}
/** NEXT-V150: the full wording of the readings is folded below "What the texts say for your
 * chart"; wait for the newest answer's and open every one. */
export async function openReadings(page) {
  await page.locator(".full-readings").last().waitFor({ state: "attached", timeout: 30000 });
  await page.locator(".full-readings").evaluateAll((items) => items.forEach((item) => { item.open = true; }));
}
/** NEXT-POLISH: open the consultation's drafts, where there are any: without them there is no switch. */
export async function draftsSwitch(page) {
  await page.locator(".consultation-toolbar").waitFor();
  const toggle = page.getByRole("switch", { name: L("Show provisional interpretations (beta)") });
  return { on: async () => { const shown = (await toggle.count()) > 0; if (shown) await toggle.check(); return shown; }, isOn: async () => (await toggle.count()) > 0 && toggle.isChecked() };
}
/** NEXT-V150: the first answer's "In plain words" panel is open already; open it if it is not. */
export const openPanel = (panel) => panel.evaluate((item) => { item.open = true; });
