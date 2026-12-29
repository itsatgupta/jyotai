import "./InShort.css";
import { t, textLanguage } from "../lib/i18n";

// NEXT-V180 (owner's brief, 2026-12-29): "In short", two to four plain sentences at the top of a
// section. The sentences come from the API (docs/review/in-short-sheet.md); only the heading is the web's.
export const IN_SHORT_HEADING = "In short";

export function InShort({ sentences, section }: { sentences?: string[] | null; section: string }) {
  if (!sentences?.length) return null;
  return <div className="in-short" role="group" aria-label={t(IN_SHORT_HEADING)} data-in-short={section}>
    <strong className="in-short-heading">{t(IN_SHORT_HEADING)}</strong>
    <p lang={textLanguage(sentences[0])}>{sentences.join(" ")}</p>
  </div>;
}
