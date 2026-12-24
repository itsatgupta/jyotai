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

export function readShowProvisional(storage: Pick<Storage, "getItem"> | undefined = globalThis.localStorage): boolean {
  try { return storage?.getItem(PROVISIONAL_STORAGE_KEY) === "on"; }
  catch { return false; }
}

export function writeShowProvisional(value: boolean, storage: Pick<Storage, "setItem"> | undefined = globalThis.localStorage): void {
  try { storage?.setItem(PROVISIONAL_STORAGE_KEY, value ? "on" : "off"); }
  catch { /* Storage may be unavailable. */ }
}
