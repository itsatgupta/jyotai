import "./InShort.css";
import { currentLanguage, t, textLanguage } from "../lib/i18n";

// NEXT-V180 (owner's brief, 2026-12-29): "In short", two to four plain sentences at the top of a
// section. The sentences come from the API (docs/review/in-short-sheet.md); only the heading is the web's.
export const IN_SHORT_HEADING = "In short";

// NEXT-POLISH: the chart's and the Dasha timeline's summaries have a request of their own and can
// arrive after the page is shown. Their box keeps its place from the start, as high as the longest
// summary needs: unseen words of that length stand behind the text, so it is right at any width.
// The counts fit the longest of 112 synthetic charts from 320 to 1440 px (scripts/visual/in-short-stable.mjs).
const ROOM = {
  en: { chart: "in short ".repeat(34), dasha: "in short ".repeat(29) },
  hi: { chart: "संक्षेप में ".repeat(33), dasha: "संक्षेप में ".repeat(31) },
};
export type LateSummary = "waiting" | "arrived" | "failed";

export function InShort({ sentences, section, late }: { sentences?: string[] | null; section: string; late?: LateSummary }) {
  const text = sentences?.length ? sentences : null;
  if (!late && !text) return null;
  const waiting = late === "waiting" && !text;
  return <div className={late ? "in-short in-short-late" : "in-short"} role="group" aria-label={t(IN_SHORT_HEADING)} aria-busy={waiting || undefined} data-in-short={text ? section : undefined}>
    <strong className="in-short-heading">{t(IN_SHORT_HEADING)}</strong>
    <p lang={text ? textLanguage(text[0]) : undefined} data-room={late ? ROOM[currentLanguage()][section === "dasha" ? "dasha" : "chart"] : undefined}>{text ? <span>{text.join(" ")}</span> : waiting ? null : <span>{t("Unavailable")}</span>}</p>
  </div>;
}
