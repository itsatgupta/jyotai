import "./PlainWords.css";
import type { PlainWordsExplanation, PlainWordsParagraph } from "../lib/contracts";
import { t, textLanguage } from "../lib/i18n";
import { REVIEWED_LABEL } from "./Reading";
import { labelText } from "../lib/labels";

// NEXT-EXPLAIN-01: the heading is fixed wording (owner task brief); keep it verbatim.
export const PLAIN_WORDS_HEADING = "In plain words";
// NEXT-PLAINWORDS-01: the deterministic panel's label and glossary notes (owner sign-off:
// docs/review/plain-words-review.md, Part C; a backend test keeps the sheet's copy equal).
export const PLAIN_WORDS_PANEL_LABEL = "Prepared by AstroAtul from the answer above with fixed texts, without AI; the evidence is the source of truth.";
export const PLAIN_WORDS_GLOSSARY_NOTE = "Term explanations come from a provisional glossary, pending owner and expert review.";
// NEXT-V125: the label on the panel's plain words, explained on the About page.
export const PLAIN_WORDS_GLOSSARY_OWNER_NOTE = "Term explanations are owner-approved, not independently certified.";
export const PLAIN_WORDS_PROVISIONAL_LABEL = "Provisional";
export const DETERMINISTIC_EXPLAINER = "plain-words-deterministic-v1";

/** NEXT-TIMING-FIX: a commentary's label, with the reviewer and its sources in the tooltip (as in
 * the Astrologer's view); any other provisional paragraph's badge. */
function Badge({ paragraph }: { paragraph: PlainWordsParagraph }) {
  const shown = paragraph.commentary;
  const words = shown?.label ?? paragraph.badge ?? PLAIN_WORDS_PROVISIONAL_LABEL;
  const label = labelText(words, shown?.reviewed_on ?? paragraph.reviewed_on);
  const general = shown ? shown.label !== REVIEWED_LABEL : paragraph.general_approval;
  const title = shown ? `${label} (${t(shown.reviewer)}): ${shown.sources.join("; ")}` : undefined;
  return <span className={general ? "provisional-badge general-approval-badge" : "provisional-badge"} title={title}>{label}</span>;
}

function paragraphClass(paragraph: PlainWordsParagraph): string {
  if (paragraph.topic === "commentary") return "plain-words-paragraph plain-words-commentary";
  return paragraph.provisional ? "plain-words-paragraph plain-words-provisional" : "plain-words-paragraph";
}

/** NEXT-EXPLAIN-01: the collapsible panel under a deterministic answer. Rendered only when the API
 * sent one; draft provisional paragraphs only while the provisional toggle is on, those under the
 * reviewer's general approval always (NEXT-GENERAL-APPROVAL), labelled. It never changes the
 * answer. NEXT-PLAINWORDS-01: the deterministic panel (no AI) carries its own label, and each
 * provisional paragraph its item's badge. NEXT-ASTRO-VIEW-01: the live AI explainer is retired;
 * the panel is always the deterministic one (the AI-written text is the Astrologer's view).
 * NEXT-TIMING-FIX: up to two of the astrologer's commentaries after the walkthrough, word for word,
 * each with its label (fixed texts, no AI at runtime).
 * NEXT-V150: ``open`` on the first answer of a consultation; ``listed``: the readings "What the
 * texts say for your chart" already shows above, left out here so that nothing is said twice. */
export function PlainWords({ explanation, showProvisional = false, open = false, listed }: { explanation?: PlainWordsExplanation | null; showProvisional?: boolean; open?: boolean; listed?: ReadonlySet<string> }) {
  if (!explanation) return null;
  const above = (paragraph: PlainWordsParagraph) => paragraph.cites.some((cite) => listed?.has(cite.replace(/^(paraphrase|commentary):/, "")));
  const paragraphs = explanation.paragraphs.filter((paragraph) => !above(paragraph)).filter((paragraph) => showProvisional || !paragraph.provisional || paragraph.general_approval);
  if (!paragraphs.length) return null;
  const glossaryNote = explanation.glossary_owner_approved ? PLAIN_WORDS_GLOSSARY_OWNER_NOTE : explanation.glossary_status === "PROVISIONAL" ? PLAIN_WORDS_GLOSSARY_NOTE : null;
  return <details className="plain-words" data-explainer={explanation.explainer_version} open={open || undefined}>
    <summary>{t(PLAIN_WORDS_HEADING)}</summary>
    <p className="plain-words-label">{t(PLAIN_WORDS_PANEL_LABEL)}</p>
    {paragraphs.map((paragraph, index) => <p className={paragraphClass(paragraph)} key={`${paragraph.topic}-${index}`} data-topic={paragraph.topic} data-cites={paragraph.cites.join(" ")} data-commentary={paragraph.commentary?.commentary_id}>
      {(paragraph.provisional || paragraph.commentary || paragraph.badge) && <Badge paragraph={paragraph} />} {paragraph.topic === "commentary" || paragraph.topic === "rule" || paragraph.topic === "provisional" ? <span lang={textLanguage(paragraph.text)}>{paragraph.text}</span> : paragraph.text}
    </p>)}
    {glossaryNote && <p className="plain-words-note">{t(glossaryNote)}</p>}
  </details>;
}
