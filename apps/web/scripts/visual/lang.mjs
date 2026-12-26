// NEXT-HINDI-01: the browser checks in either language. AUDIT_LANG=hi starts every page in Hindi
// (the app's "jyotai-language" choice) and finds controls by their Hindi labels, read from the
// app's own dictionary (src/lib/hindi.ts), so the checks follow the texts the reader sees.
import { HINDI } from "../../src/lib/hindi.ts";

export const LANG = process.env.AUDIT_LANG === "hi" ? "hi" : "en";
/** The label as shown in the checked language. */
export const L = (english) => (LANG === "hi" ? HINDI[english] ?? english : english);
/** Start this browser context in the checked language. */
export const initLanguage = (ctx) => ctx.addInitScript((language) => { if (language === "hi") localStorage.setItem("jyotai-language", "hi"); }, LANG);

// NEXT-V11-REVIEWED: a reading Pandit Shastri approved carries this label and the date, everywhere.
export const REVIEWED_LABEL = L("Reviewed by Pandit Shastri");
export const READING_LABEL = `${REVIEWED_LABEL} · ${LANG === "hi" ? "23 दिसंबर 2026" : "23 Dec 2026"}`;
/** NEXT-GENTLE-LIVE: the label of a held reading's gentler wording. */
export const OWNER_LABEL = LANG === "hi" ? "संचालक द्वारा स्वीकृत; पंडित शास्त्री की समीक्षा लंबित" : "Owner-approved; Pandit Shastri's review pending";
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
