// NEXT-LAUNCH-02: consent before the first chart, the disclaimer, and "Delete my data".
// NEXT-MATCHING-01: the notice covers a second person's birth details for "Match two charts"
// (MATCH_PERMISSION_LABEL is ticked before each match); flagged for the owner's lawyer.
// Wording mirrors docs/legal/PRIVACY_NOTICE.md and docs/legal/DISCLAIMER.md (both DRAFT,
// pending the owner's legal review). Change the documents and this file together.

export const CONSENT_STORAGE_KEY = "jyotai-consent";
// Bump when the notice changes materially: every browser is asked again.
// NEXT-EXPLAIN-01 (owner decision): bumped for the keyed-fingerprint wording; every browser that
// agreed to the 2026-11-29 draft is asked once more.
// NEXT-MATCHING-01: bumped for "Match two charts" (a second person's birth details, handled and
// deleted like the reader's own); every browser is asked once more. Flagged for the owner's lawyer.
// NEXT-V150: bumped for "Download my horoscope (PDF)" (made on request, sent only to the reader's
// own browser, no copy kept); every browser is asked once more. Flagged for the owner's lawyer.
// NEXT-V170: bumped for the links to WhatsApp and email ("Personal consultation", "Send feedback"),
// which open on the reader's device and store nothing; every browser is asked once more. Flagged
// for the owner's lawyer.
// NEXT-VISITS: bumped for the visit count (one total, nothing about who visits), since the notice
// said "no analytics"; every browser is asked once more. Flagged for the owner's lawyer.
export const CONSENT_VERSION = "privacy-notice-draft-2026-12-30";
export const PREVIOUS_CONSENT_VERSIONS: readonly string[] = ["privacy-notice-draft-2026-11-29", "privacy-notice-draft-2026-11-29b", "privacy-notice-draft-2026-12-13", "privacy-notice-draft-2026-12-28", "privacy-notice-draft-2026-12-28b"];
export const STORAGE_PREFIX = "jyotai-";

export const CONSENT_AGREE_LABEL = "I agree, continue";
export const DELETE_LABEL = "Delete my data";
export const DELETE_CONFIRM_LABEL = "Yes, delete my data";
// NEXT-MATCHING-01: ticked in the match form before the other person's details are sent.
export const MATCH_PERMISSION_LABEL = "I have this person's permission to enter their birth details. They are used only to calculate this match, stay in this tab, and are cleared with “Delete my data”.";

export const DISCLAIMER_SHORT =
  "Astrology is interpretive, not scientific certainty. AstroAtul gives no medical, legal or financial advice and does not predict a child's sex.";

export const DISCLAIMER_POINTS: readonly string[] = [
  "Astrology is an interpretive tradition, not a science. AstroAtul's chart positions are calculated; what they mean is interpretation, and no answer is a prediction or a certainty.",
  "AstroAtul does not give medical, mental-health, legal, financial or investment advice. For health questions please consult a doctor; for legal or money decisions, a qualified professional.",
  "AstroAtul does not predict, and will not hint at, the sex of a child.",
  "If you are in distress, please talk to someone you trust, or call Tele-MANAS on 14416 (free, 24 hours, India). In immediate danger, call 112.",
  "Decisions you make remain your own. Please do not rely on AstroAtul alone for anything important.",
];

export type ConsentItem = { term: string; detail: string };

export const CONSENT_ITEMS: readonly ConsentItem[] = [
  { term: "What is used", detail: "Your date, time and place of birth (with its coordinates and timezone), the name you enter (optional), and the questions you ask. If you use “Match two charts”, also the other person's date, time and place of birth and a name (optional), which you enter only with their permission." },
  { term: "Why", detail: "Only to calculate your chart, answer your questions and, when you ask for one, calculate a match or make your horoscope PDF. It is not sold and not used for advertising." },
  { term: "How long it is kept", detail: "Your birth details, chart and answers, and the other person's details for a match, stay in this browser tab and are gone when you close or reload it. The server does not store anyone's birth details or questions: it works out each answer or match and returns it. A horoscope PDF is made when you press its button and sent only to your own browser; the server keeps no copy. The file you save stays on your device until you delete it. To answer follow-ups, it keeps an open consultation's last answer and a pseudonymised (keyed) fingerprint of your birth details (never your question) in memory, deleted after 30 minutes, or at once with “Delete my data”, which also clears the other person's details." },
  { term: "Who else receives it", detail: "The place you type (yours, or the other person's for a match) is sent to Geoapify to find its coordinates. Our hosting providers (Vercel, Render) keep standard request logs (time, page, IP address) without anyone's birth details or questions." },
  // NEXT-V170: three points of the full notice (PRIVACY_NOTICE.md) that this short form left out.
  { term: "What AstroAtul does not do", detail: "No AI provider receives your data: the AI writing layer is switched off. AstroAtul counts how many times the site is opened, as one total with nothing about who opened it; it uses no other analytics, and no tracking or cookies. “Delete my data” cannot remove the logs or place searches that these providers keep under their own policies." },
  { term: "Links to WhatsApp and email", detail: "“Personal consultation” and “Send feedback”, where they are shown, open WhatsApp or your email app on your own device with a short message, which you can change before you send it. AstroAtul puts no birth details in it, sends nothing itself and keeps nothing. What you send goes to AstroAtul's owner through WhatsApp or your email provider, under their own terms." },
];

type ReadStorage = Pick<Storage, "getItem">;
type WriteStorage = Pick<Storage, "setItem">;
type ClearableStorage = Pick<Storage, "removeItem"> & Partial<Pick<Storage, "key" | "length">>;

export function readConsent(storage: ReadStorage | undefined = globalThis.localStorage): boolean {
  try { return storage?.getItem(CONSENT_STORAGE_KEY) === CONSENT_VERSION; }
  catch { return false; }
}

export function writeConsent(storage: WriteStorage | undefined = globalThis.localStorage): void {
  try { storage?.setItem(CONSENT_STORAGE_KEY, CONSENT_VERSION); }
  catch { /* Storage may be unavailable; consent then lasts for this page only. */ }
}

// Every key AstroAtul writes starts with "jyotai-"; these four are the ones in use
// (NEXT-EXPLAIN-PREVIEW: the owner's preview token, lib/preview.ts).
// NEXT-HINDI-01: and the language choice ("jyotai-language", lib/i18n.ts).
export const KNOWN_STORAGE_KEYS: readonly string[] = ["jyotai-theme", "jyotai-show-provisional", CONSENT_STORAGE_KEY, "jyotai-explainer-preview", "jyotai-language"];

/** Remove every AstroAtul key from the given storages; returns the keys removed. */
export function clearLocalData(storages: readonly (ClearableStorage | undefined)[] = [safeStorage("localStorage"), safeStorage("sessionStorage")]): string[] {
  const removed = new Set<string>();
  for (const storage of storages) {
    if (!storage) continue;
    try {
      const keys = new Set(KNOWN_STORAGE_KEYS);
      if (typeof storage.key === "function" && typeof storage.length === "number") {
        for (let index = 0; index < storage.length; index += 1) {
          const key = storage.key(index);
          if (key?.startsWith(STORAGE_PREFIX)) keys.add(key);
        }
      }
      for (const key of keys) { storage.removeItem(key); removed.add(key); }
    } catch { /* Storage may be unavailable. */ }
  }
  return [...removed];
}

function safeStorage(name: "localStorage" | "sessionStorage"): Storage | undefined {
  try { return globalThis[name]; }
  catch { return undefined; }
}
