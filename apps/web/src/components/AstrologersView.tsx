import { useEffect, useState } from "react";
import "./AstrologersView.css";
import { loadAstroView } from "../lib/astroView";
import type { AstroViewParagraph, AstrologersView as AstrologersViewContract, CommentaryLabel, GeneralApprovalLabel } from "../lib/contracts";
import { t } from "../lib/i18n";
import { REVIEWED_LABEL } from "./Reading";
import { labelText } from "../lib/labels";

// NEXT-ASTRO-VIEW-01: fixed wording from the owner's brief; a backend test keeps it equal to the
// API's copy. The section sits under the "In plain words" panel.
export const ASTRO_VIEW_HEADING = "Astrologer's view";
export const ASTRO_VIEW_LABEL = "Written by AI from the evidence above; the evidence is the source of truth.";
// Owner decision, 2026-12-05: a small state while the view is written after the answer appears.
export const ASTRO_VIEW_PENDING = "Preparing the astrologer's view…";
// NEXT-COMMENTARY-01: the mark on a commentary the expert reviewer approved, shown with the date.
// NEXT-COMMENTARY-02: the mark while only his general approval of the set exists (itemised review
// after launch); the About page explains it. Backend tests keep both equal to the API's labels,
// and the API sends the one that applies with each commentary.
export const REVIEWED_COMMENTARY_LABEL: CommentaryLabel = REVIEWED_LABEL;
export const GENERAL_APPROVAL_LABEL: GeneralApprovalLabel = "Approved by Pandit Shastri (general approval); itemised review after launch";

/** One paragraph: as plain text, or (NEXT-COMMENTARY-01) in segments, each commentary marked
 * with the label the API sent for it, the reviewer and its sources in the tooltip. A commentary
 * the view does not list carries the general-approval label (the weaker claim). */
function Paragraph({ paragraph, view }: { paragraph: AstroViewParagraph; view: AstrologersViewContract }) {
  const cites = paragraph.cites.join(" ");
  if (!paragraph.segments?.length) return <p className="astro-view-paragraph" data-cites={cites}>{paragraph.text}</p>;
  return <p className="astro-view-paragraph" data-cites={cites}>
    {paragraph.segments.map((segment, index) => {
      const separator = index ? " " : "";
      if (!segment.commentary) return <span key={index}>{separator}{segment.text}</span>;
      const shown = view.commentaries?.find((item) => item.commentary_id === segment.commentary);
      const label = shown?.label ?? GENERAL_APPROVAL_LABEL;
      const title = shown ? `${label} (${shown.reviewer}): ${shown.sources.join("; ")}` : label;
      return <span key={index} className="astro-view-commentary" data-commentary={segment.commentary}>{separator}<span className="astro-view-commentary-label" title={title}>{labelText(label, shown?.reviewed_on)}</span> {segment.text}</span>;
    })}
  </p>;
}

/** NEXT-ASTRO-VIEW-01: the AI-written explanation of the panel, shown only when the API sent one
 * (every deterministic check and the judge accepted it). A view written with provisional items
 * shows only while the provisional toggle is on. It never changes the answer. */
export function AstrologersView({ view, showProvisional = false }: { view?: AstrologersViewContract | null; showProvisional?: boolean }) {
  if (!view || !view.paragraphs.length) return null;
  if (view.mentions_provisional && !showProvisional) return null;
  return <section className="astro-view" aria-labelledby={`astro-view-${view.input_sha256.slice(0, 12)}`} data-writer={view.writer_model} data-judge={view.judge_model}>
    <h4 id={`astro-view-${view.input_sha256.slice(0, 12)}`}>{t(ASTRO_VIEW_HEADING)}</h4>
    <p className="astro-view-label">{t(ASTRO_VIEW_LABEL)}</p>
    {view.paragraphs.map((paragraph, index) => <Paragraph key={index} paragraph={paragraph} view={view} />)}
  </section>;
}

type Load = (ticket: string) => Promise<AstrologersViewContract | null>;
type State = { ticket: string; view: AstrologersViewContract | null; done: boolean };

/** Owner decision, 2026-12-05: the answer and the panel are shown at once; the view loads after
 * them from the answer's ticket, with a small "Preparing…" line, and quietly shows nothing if it
 * fails or is rejected. */
export function AstrologersViewLoader({ ticket, showProvisional = false, load = loadAstroView }: { ticket?: string; showProvisional?: boolean; load?: Load }) {
  const [state, setState] = useState<State | null>(null);
  useEffect(() => {
    if (!ticket) return;
    let live = true;
    load(ticket).then((view) => { if (live) setState({ ticket, view, done: true }); }, () => { if (live) setState({ ticket, view: null, done: true }); });
    return () => { live = false; };
  }, [ticket, load]);
  if (!ticket) return null;
  if (!state || state.ticket !== ticket || !state.done) return <p className="astro-view-pending" role="status">{t(ASTRO_VIEW_PENDING)}</p>;
  return <AstrologersView view={state.view} showProvisional={showProvisional} />;
}
