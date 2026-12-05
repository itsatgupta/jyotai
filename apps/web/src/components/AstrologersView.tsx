import "./AstrologersView.css";
import type { AstrologersView as AstrologersViewContract } from "../lib/contracts";

// NEXT-ASTRO-VIEW-01: fixed wording from the owner's brief; a backend test keeps it equal to the
// API's copy. The section sits under the "In plain words" panel.
export const ASTRO_VIEW_HEADING = "Astrologer's view";
export const ASTRO_VIEW_LABEL = "Written by AI from the evidence above; the evidence is the source of truth.";

/** NEXT-ASTRO-VIEW-01: the AI-written explanation of the panel, shown only when the API sent one
 * (every deterministic check and the judge accepted it). A view written with provisional items
 * shows only while the provisional toggle is on. It never changes the answer. */
export function AstrologersView({ view, showProvisional = false }: { view?: AstrologersViewContract | null; showProvisional?: boolean }) {
  if (!view || !view.paragraphs.length) return null;
  if (view.mentions_provisional && !showProvisional) return null;
  return <section className="astro-view" aria-labelledby={`astro-view-${view.input_sha256.slice(0, 12)}`} data-writer={view.writer_model} data-judge={view.judge_model}>
    <h4 id={`astro-view-${view.input_sha256.slice(0, 12)}`}>{ASTRO_VIEW_HEADING}</h4>
    <p className="astro-view-label">{ASTRO_VIEW_LABEL}</p>
    {view.paragraphs.map((paragraph, index) => <p className="astro-view-paragraph" key={index} data-cites={paragraph.cites.join(" ")}>{paragraph.text}</p>)}
  </section>;
}
