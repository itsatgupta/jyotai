// NEXT-HINDI-01: English / हिंदी. The choice is remembered in this browser ("jyotai-language") and
// cleared by "Delete my data" (every "jyotai-" key is). The web's own texts are translated here
// from a fixed dictionary (lib/hindi.ts, owner-approved 2026-12-23, Part H of the review sheet); the
// API returns its answers in Hindi when a request carries language "hi". English is unchanged:
// an English request carries no language field.
import { HINDI, HINDI_NAKSHATRAS, HINDI_PLANETS, HINDI_SIGNS, HINDI_MONTHS } from "./hindi";

export type Language = "en" | "hi";
export const LANGUAGE_STORAGE_KEY = "jyotai-language";

export function readLanguage(storage: Pick<Storage, "getItem"> | undefined = globalThis.localStorage): Language {
  try { return storage?.getItem(LANGUAGE_STORAGE_KEY) === "hi" ? "hi" : "en"; }
  catch { return "en"; }
}

export function writeLanguage(language: Language, storage: Pick<Storage, "setItem" | "removeItem"> | undefined = globalThis.localStorage): void {
  try { if (language === "hi") storage?.setItem(LANGUAGE_STORAGE_KEY, "hi"); else storage?.removeItem(LANGUAGE_STORAGE_KEY); }
  catch { /* Storage may be unavailable; the choice then lasts for this page only. */ }
}

// The language the page is rendering in. App sets it while it renders, before its children, so
// every component and helper reads the same value in one pass (App's state holds the choice).
let current: Language = "en";
export function setCurrentLanguage(language: Language): void { current = language; }
export function currentLanguage(): Language { return current; }

/** The Hindi of one of the web's own texts when the page is in Hindi; the text itself otherwise
 * (or when the dictionary lacks it: a test keeps every text the web shows in the dictionary).
 * NEXT-V192: ``language`` is given for the labels under an answer, which follow the answer. */
export function t(text: string, language: Language = current): string {
  return language === "hi" ? HINDI[text] ?? text : text;
}

/** The language a text is in when it differs from the page's ("en" on a Hindi page, "hi" on an
 * English one; a text may quote a few words of the other script), else undefined. */
export function textLanguage(text: string): Language | undefined {
  const latin = text.match(/[A-Za-z]/g)?.length ?? 0;
  const devanagari = text.match(/[\u0900-\u097F]/g)?.length ?? 0;
  if (current === "hi") return latin > devanagari ? "en" : undefined;
  return devanagari > latin ? "hi" : undefined;
}

/** ``t`` for a text with named values: "{name}’s Vedic profile" and {name: "Asha"}. */
export function tf(template: string, values: Record<string, string | number>, language: Language = current): string {
  return t(template, language).replace(/\{(\w+)\}/g, (whole, key: string) => (key in values ? String(values[key]) : whole));
}

/** A request body with language "hi" when the page is in Hindi; unchanged in English. */
export function withLanguage<T extends object>(body: T, language: Language = current): T | (T & { language: "hi" }) {
  return language === "hi" ? { ...body, language: "hi" as const } : body;
}

const titleCase = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());

/** A planet, sign or nakshatra name as the API spells it ("jupiter", "purva_ashadha"). */
export function planetName(value: string): string { return current === "hi" ? HINDI_PLANETS[value.toLowerCase()] ?? titleCase(value) : titleCase(value); }
export function signName(value: string): string { return current === "hi" ? HINDI_SIGNS[value.toLowerCase()] ?? titleCase(value) : titleCase(value); }
export function nakshatraName(value: string): string { return current === "hi" ? HINDI_NAKSHATRAS[value.toLowerCase()] ?? titleCase(value) : titleCase(value); }

/** "3 Jun 2027" in English, "3 जून 2027" in Hindi (Western digits), for a date in ``timeZone``. */
export function formatDate(value: Date, timeZone?: string): string {
  if (current !== "hi") return new Intl.DateTimeFormat("en", { dateStyle: "medium", ...(timeZone ? { timeZone } : {}) }).format(value);
  const parts = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "numeric", year: "numeric", ...(timeZone ? { timeZone } : {}) }).formatToParts(value);
  const part = (type: string) => parts.find((item) => item.type === type)?.value ?? "";
  return `${Number(part("day"))} ${HINDI_MONTHS[Number(part("month")) - 1]} ${part("year")}`;
}

/** "10th" in English, "10वाँ" in Hindi (Western digits). */
export function ordinalLabel(value: number): string {
  if (current === "hi") {
    const irregular: Record<number, string> = { 1: "ला", 2: "रा", 3: "रा", 4: "था", 6: "ठा" };
    return `${value}${irregular[value] ?? "वाँ"}`;
  }
  if (value % 100 >= 11 && value % 100 <= 13) return `${value}th`;
  return `${value}${({ 1: "st", 2: "nd", 3: "rd" } as Record<number, string>)[value % 10] ?? "th"}`;
}
