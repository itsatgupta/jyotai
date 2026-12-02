import "./PlainWords.css";
import type { PlainWordsExplanation } from "../lib/contracts";

// NEXT-EXPLAIN-01: the label is fixed wording (owner task brief); keep it verbatim.
export const PLAIN_WORDS_HEADING = "In plain words";
export const PLAIN_WORDS_LABEL = "Explained by AI from the evidence above; the evidence is the source of truth.";
export const PLAIN_WORDS_GLOSSARY_NOTE = "Term explanations come from a provisional glossary, pending owner and expert review.";
export const PLAIN_WORDS_PROVISIONAL_LABEL = "Provisional";

/** NEXT-EXPLAIN-01: the collapsible AI explanation under a deterministic answer. Rendered only
 * when the API sent one (the server flag is on and the validator accepted every paragraph);
 * provisional paragraphs only while the provisional toggle is on. It never changes the answer. */
export function PlainWords({ explanation, showProvisional = false }: { explanation?: PlainWordsExplanation | null; showProvisional?: boolean }) {
  if (!explanation) return null;
  const paragraphs = explanation.paragraphs.filter((paragraph) => showProvisional || !paragraph.provisional);
  if (!paragraphs.length) return null;
  return <details className="plain-words" data-explainer={explanation.explainer_version}>
    <summary>{PLAIN_WORDS_HEADING}</summary>
    <p className="plain-words-label">{PLAIN_WORDS_LABEL}</p>
    {paragraphs.map((paragraph, index) => <p className={paragraph.provisional ? "plain-words-paragraph plain-words-provisional" : "plain-words-paragraph"} key={`${paragraph.topic}-${index}`} data-cites={paragraph.cites.join(" ")}>
      {paragraph.provisional && <span className="provisional-badge">{PLAIN_WORDS_PROVISIONAL_LABEL}</span>} {paragraph.text}
    </p>)}
    {explanation.glossary_status === "PROVISIONAL" && <p className="plain-words-note">{PLAIN_WORDS_GLOSSARY_NOTE}</p>}
  </details>;
}
