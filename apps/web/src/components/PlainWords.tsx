import "./PlainWords.css";
import type { PlainWordsExplanation } from "../lib/contracts";

// NEXT-EXPLAIN-01: the heading is fixed wording (owner task brief); keep it verbatim.
export const PLAIN_WORDS_HEADING = "In plain words";
// NEXT-PLAINWORDS-01: the deterministic panel's label and glossary notes (owner sign-off:
// docs/review/plain-words-review.md, Part C; a backend test keeps the sheet's copy equal).
export const PLAIN_WORDS_PANEL_LABEL = "Prepared by JyotAI from the answer above with fixed texts, without AI; the evidence is the source of truth.";
export const PLAIN_WORDS_GLOSSARY_NOTE = "Term explanations come from a provisional glossary, pending owner and expert review.";
export const PLAIN_WORDS_GLOSSARY_OWNER_NOTE = "Term explanations are owner-approved, not independently certified.";
export const PLAIN_WORDS_PROVISIONAL_LABEL = "Provisional";
export const DETERMINISTIC_EXPLAINER = "plain-words-deterministic-v1";

/** NEXT-EXPLAIN-01: the collapsible panel under a deterministic answer. Rendered only when the API
 * sent one; draft provisional paragraphs only while the provisional toggle is on, those under the
 * reviewer's general approval always (NEXT-GENERAL-APPROVAL), labelled. It never changes the
 * answer. NEXT-PLAINWORDS-01: the deterministic panel (no AI) carries its own label, and each
 * provisional paragraph its item's badge. NEXT-ASTRO-VIEW-01: the live AI explainer is retired;
 * the panel is always the deterministic one (the AI-written text is the Astrologer's view). */
export function PlainWords({ explanation, showProvisional = false }: { explanation?: PlainWordsExplanation | null; showProvisional?: boolean }) {
  if (!explanation) return null;
  const paragraphs = explanation.paragraphs.filter((paragraph) => showProvisional || !paragraph.provisional || paragraph.general_approval);
  if (!paragraphs.length) return null;
  const glossaryNote = explanation.glossary_owner_approved ? PLAIN_WORDS_GLOSSARY_OWNER_NOTE : explanation.glossary_status === "PROVISIONAL" ? PLAIN_WORDS_GLOSSARY_NOTE : null;
  return <details className="plain-words" data-explainer={explanation.explainer_version}>
    <summary>{PLAIN_WORDS_HEADING}</summary>
    <p className="plain-words-label">{PLAIN_WORDS_PANEL_LABEL}</p>
    {paragraphs.map((paragraph, index) => <p className={paragraph.provisional ? "plain-words-paragraph plain-words-provisional" : "plain-words-paragraph"} key={`${paragraph.topic}-${index}`} data-topic={paragraph.topic} data-cites={paragraph.cites.join(" ")}>
      {paragraph.provisional && <span className={paragraph.general_approval ? "provisional-badge general-approval-badge" : "provisional-badge"}>{paragraph.badge ?? PLAIN_WORDS_PROVISIONAL_LABEL}</span>} {paragraph.text}
    </p>)}
    {glossaryNote && <p className="plain-words-note">{glossaryNote}</p>}
  </details>;
}
