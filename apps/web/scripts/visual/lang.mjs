// NEXT-HINDI-01: the browser checks in either language. AUDIT_LANG=hi starts every page in Hindi
// (the app's "jyotai-language" choice) and finds controls by their Hindi labels, read from the
// app's own dictionary (src/lib/hindi.ts), so the checks follow the texts the reader sees.
import { HINDI } from "../../src/lib/hindi.ts";

export const LANG = process.env.AUDIT_LANG === "hi" ? "hi" : "en";
/** The label as shown in the checked language. */
export const L = (english) => (LANG === "hi" ? HINDI[english] ?? english : english);
/** Start this browser context in the checked language. */
export const initLanguage = (ctx) => ctx.addInitScript((language) => { if (language === "hi") localStorage.setItem("jyotai-language", "hi"); }, LANG);
