import type { ProvisionalInterpretation } from "./contracts";
import { t, tf } from "./i18n";

// NEXT-PROVISIONAL-01: the "Show provisional interpretations (beta)" preference, per browser.
export const PROVISIONAL_STORAGE_KEY = "jyotai-show-provisional";
export const PROVISIONAL_TOGGLE_LABEL = "Show provisional interpretations (beta)";
// NEXT-GENERAL-APPROVAL: readings under the reviewer's general approval are shown by default; the
// switch is only for drafts. How many drafts the app could show today (a backend test keeps this
// equal to the corpora); with none, a hint beside the switch says so.
export const DRAFT_ITEMS_AVAILABLE: number = 0;
export const NO_DRAFTS_HINT = "For drafts only; there are none at the moment.";
// NEXT-GENERAL-APPROVAL: the part of an answer that shows the readings under general approval.
export const GENERAL_APPROVAL_HEADING = "Readings under general approval";
export const GENERAL_APPROVAL_NOTE = "Shown under Pandit Shastri's general approval of the review packs. He has not yet reviewed them one by one, so they are not reviewed rules, and he may change or remove any of them.";
// NEXT-V11-REVIEWED: the part of an answer that shows the readings Pandit Shastri approved.
export const REVIEWED_HEADING = "Readings reviewed by Pandit Shastri";
export const REVIEWED_NOTE = "Pandit Shastri approved these readings together, as a whole, on the date shown. They were written by AI from the classical text and are kept apart from the reviewed rules above.";
// NEXT-V125: the packs were approved together, as a whole; two Career timing readings individually.
export const REVIEWED_INDIVIDUALLY_NOTE = "Pandit Shastri approved each reading here individually, as written, on the date shown. They were written by AI from the classical text and are kept apart from the reviewed rules above.";
export const REVIEWED_MIXED_NOTE = "Pandit Shastri approved the readings dated {whole} together, as a whole, and those dated {individual} individually, as written. They were written by AI from the classical text and are kept apart from the reviewed rules above.";

/** The note above the reviewed readings: which were approved as a whole and which individually. An
 * item without a scope (an API older than the field) was approved with the packs, as a whole. */
export function reviewedNote(items: readonly Pick<ProvisionalInterpretation, "review_scope" | "reviewed_on">[]): string {
  const dates = (individual: boolean) => [...new Set(items.filter((item) => (item.review_scope === "individual") === individual).map((item) => item.reviewed_on ?? ""))].join(", ");
  const whole = dates(false);
  const individual = dates(true);
  if (!individual) return t(REVIEWED_NOTE);
  return whole ? tf(REVIEWED_MIXED_NOTE, { whole, individual }) : t(REVIEWED_INDIVIDUALLY_NOTE);
}

export function readShowProvisional(storage: Pick<Storage, "getItem"> | undefined = globalThis.localStorage): boolean {
  try { return storage?.getItem(PROVISIONAL_STORAGE_KEY) === "on"; }
  catch { return false; }
}

export function writeShowProvisional(value: boolean, storage: Pick<Storage, "setItem"> | undefined = globalThis.localStorage): void {
  try { storage?.setItem(PROVISIONAL_STORAGE_KEY, value ? "on" : "off"); }
  catch { /* Storage may be unavailable. */ }
}

// NEXT-GENTLE-LIVE: the gentler wordings of held readings, approved by the owner (2026-12-26);
// NEXT-V142: that approval is final. What such a wording is, is explained on the About page, not beside one.
export const OWNER_APPROVED_HEADING = "Readings approved by AstroAtul's owner";
export const OWNER_APPROVED_NOTE = "Written by AI from the classical text and approved by AstroAtul's owner; not independently certified. They are kept apart from the reviewed rules above.";
