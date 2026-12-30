import { useState } from "react";

import { CONSENT_ITEMS, DELETE_CONFIRM_LABEL, DELETE_LABEL, DISCLAIMER_POINTS } from "../lib/privacy";
import { DRAFT_ITEMS_AVAILABLE, PROVISIONAL_TOGGLE_LABEL } from "../lib/provisional";
import { REVIEWED_COMMENTARY_LABEL } from "./AstrologersView";
import { OWNER_APPROVED_LABEL } from "./Reading";
import { t, tf } from "../lib/i18n";
import { Consultation } from "./Consultation";
import { Wordmark } from "./Wordmark";
import { ServiceCard } from "./SiteLinks";

export type DeleteOutcome = "deleted" | "local-only";

type Props = { onDelete: () => Promise<DeleteOutcome> };

const CREDIT_LINKS: Record<string, { label: string; href: string }> = {
  "{geonames}": { label: "GeoNames", href: "https://www.geonames.org/" },
  "{licence}": { label: "CC BY 4.0", href: "https://creativecommons.org/licenses/by/4.0/" },
};

/** NEXT-TAP: the credit GeoNames' licence asks for (apps/api, locations/data/hindi-city-names.json). */
function PlaceNamesCredit() {
  const parts = t("Some of the Hindi place names in the birthplace search are a selection from {geonames}, used under the {licence} licence.").split(/(\{\w+\})/);
  return <article className="about-card" id="about-credits" aria-labelledby="credits-heading">
    <h2 id="credits-heading">{t("Credits")}</h2>
    <p>{parts.map((part) => { const link = CREDIT_LINKS[part]; return link ? <a key={part} href={link.href} target="_blank" rel="noopener noreferrer">{link.label}</a> : part; })}</p>
  </article>;
}

// NEXT-LAUNCH-02: the About page (#about): what AstroAtul is, the disclaimer, the privacy
// notice (short form) and "Delete my data".
export function About({ onDelete }: Props) {
  const [step, setStep] = useState<"idle" | "confirm" | "deleting">("idle");
  const [outcome, setOutcome] = useState<DeleteOutcome | null>(null);
  async function confirm() {
    setStep("deleting");
    const result = await onDelete();
    setOutcome(result);
    setStep("idle");
  }
  return <section className="about-page" aria-labelledby="about-heading">
    <Wordmark className="about-wordmark" />
    <div className="section-intro"><span className="eyebrow">{t("About AstroAtul")}</span><h1 id="about-heading">{t("About, privacy and disclaimer")}</h1><p>{t("AstroAtul calculates a Vedic birth chart (sidereal zodiac, Lahiri ayanamsa, Whole Sign houses, Vimshottari Dasha) with deterministic code and explains it using rules and readings from classical texts, each labelled with how far it has been reviewed. It shows the evidence behind every answer.")}</p></div>
    <ServiceCard />
    <Consultation id="about-consultation" />
    <article className="about-card" aria-labelledby="disclaimer-heading">
      <h2 id="disclaimer-heading">{t("Disclaimer")}</h2>
      <ul>{DISCLAIMER_POINTS.map((point) => <li key={point}>{t(point)}</li>)}</ul>
    </article>
    <article className="about-card" id="about-review-labels" aria-labelledby="review-labels-heading">
      <h2 id="review-labels-heading">{t("What the review labels mean")}</h2>
      <p>{t("AstroAtul's expert reviewer is Pandit Shastri (Acharya). Each reading in an answer shows how far his review has gone:")}</p>
      <dl className="consent-list">
        <div><dt>{t("Reviewed rules")}</dt><dd>{t("The main part of an answer quotes rules from the classical text that went through AstroAtul's human review. The evidence under the answer says who reviewed each rule.")}</dd></div>
        {/* NEXT-V11-REVIEWED wording, this entry and the "Hindi" one below; owner-approved as written, 2026-12-24 (NEXT-V121). */}
        <div><dt>{t(REVIEWED_COMMENTARY_LABEL)}</dt><dd>{t("Pandit Shastri approved these on the date shown with the label. On 23 Dec 2026 he approved the review packs together, as a whole: the readings of a match, of yogas, of Saturn's and Jupiter's transits and of the divisional charts; the readings from the classical text shown in their own part of an answer; and the short commentaries in the \"In plain words\" panel, at most two per answer. On 24 Dec 2026 he approved two Career timing readings individually, as written: the one on the Dasha of the tenth-house lord, and the one on the Dasha of a fifth-house lord joined with the tenth-house lord. All were written with AI before they were shown, and appear word for word; nothing is written while you wait. They are not reviewed rules, not predictions and not a verdict. AstroAtul still holds back any reading, approved or not, that could frighten someone or that speaks of whether children will come; for some of these it shows a gentler wording, under the next label.")}</dd><dd>{t("On 28 Dec 2026 he gave a reading of his own for one more placement, the lord of the tenth house in the seventh house. The reading is his, not the classical text's. Its wording was written with AI from what he decided.")}</dd></div>
        {/* NEXT-V142: one label for the plain words and, on the owner's final approval (2026-12-26), the gentler wordings. No text carries the general-approval label (NEXT-V125). */}
        <div><dt>{t(OWNER_APPROVED_LABEL)}</dt><dd>{t("AstroAtul's owner approved the wording, and no independent expert has certified it. It marks the explanations in the \"In plain words\" panel: what a rule or reading says in simple language, and what a term means. In the evidence, \"Project-owner review\" on a rule means that AstroAtul's owner reviewed the rule, with no independent certification.")}</dd><dd>{t("It also marks the gentler wordings. Some verses of the classical texts speak of misfortune, and AstroAtul shows no such prediction. In place of some of these readings it shows a gentler wording, which names the subject the text speaks of and can leave out part of what the verse says. The wordings were written with AI, and AstroAtul's owner approved them in English and Hindi on 26 Dec 2026. Pandit Shastri agreed to gentler wording in principle; he has not reviewed these wordings one by one, and no such review is planned. They are not predictions and not a verdict. Where no honest gentler wording was found, AstroAtul shows nothing.")}</dd><dd>{t("The label is also on readings of where your house lords are placed. AstroAtul's owner approved them in English and Hindi on 28 Dec 2026. Each gives, in plain words, part of one verse of the Brihat Parashara Hora Shastra, and can leave out the rest. They were written with AI, and no expert has reviewed them. \"No approved reading\" beside a house lord means that AstroAtul has none to show for that placement.")}</dd></div>
        {/* Only while a draft exists: the card explains the labels in use (NEXT-V142). */}
        {DRAFT_ITEMS_AVAILABLE > 0 && <div><dt>{t("Provisional")}</dt><dd>{tf("A reading that no approval covers yet. It appears only when you switch on \"{toggle}\".", { toggle: t(PROVISIONAL_TOGGLE_LABEL) })}</dd></div>}
        <div><dt>{t("Hindi")}</dt><dd>{t("In Hindi, AstroAtul's own texts are shown in Hindi, and so are the rule texts from the classical text, their plain words, the astrologer's commentaries and the readings. AstroAtul's owner approved the Hindi of its own texts. Pandit Shastri reviewed the Hindi of the others: that of the readings on 25 Dec 2026, and that of the rule texts, their plain words and the commentaries on 23 and 24 Dec 2026. The gentler wordings are the exception: AstroAtul's owner approved their Hindi too, and no independent expert has certified it. The date beside a reading's label is that of the reading itself; a short note gives the date of its Hindi. A text that has no Hindi version yet stays in English.")}</dd></div>
      </dl>
      <p>{t("A reading or commentary describes what the text says about a situation in your chart; it is not a prediction, and the evidence in the answer stays the source of truth.")}</p>
    </article>
    <article className="about-card" aria-labelledby="privacy-heading">
      <h2 id="privacy-heading">{t("Your data")}</h2>
      <dl className="consent-list">{CONSENT_ITEMS.map((item) => <div key={item.term}><dt>{t(item.term)}</dt><dd>{t(item.detail)}</dd></div>)}</dl>
    </article>
    <PlaceNamesCredit />
    <article className="about-card" id="about-your-data" aria-labelledby="delete-heading">
      <h2 id="delete-heading">{t("Delete my data")}</h2>
      <p>{t("This removes your birth details, chart, consultation and preferences from this browser, and asks the server to delete this browser's consultation context now.")}</p>
      {step === "idle" && <button type="button" className="button primary" onClick={() => { setOutcome(null); setStep("confirm"); }}>{t(DELETE_LABEL)}</button>}
      {step !== "idle" && <div className="delete-confirm" role="group" aria-label={t("Confirm deletion")}><p>{t("This cannot be undone. You will need to enter your birth details again.")}</p><div className="privacy-actions"><button type="button" className="button primary" disabled={step === "deleting"} onClick={() => void confirm()}>{step === "deleting" ? t("Deleting…") : t(DELETE_CONFIRM_LABEL)}</button><button type="button" className="button privacy-cancel" disabled={step === "deleting"} onClick={() => setStep("idle")}>{t("Cancel")}</button></div></div>}
      {outcome === "deleted" && <p className="delete-status" role="status">{t("Your data has been deleted. This browser holds no AstroAtul data, and the server has deleted this browser's consultation context.")}</p>}
      {outcome === "local-only" && <p className="delete-status" role="status">{t("Your data has been deleted from this browser. The server could not be reached; its consultation context holds no question text and is deleted on its own within 30 minutes.")}</p>}
    </article>
  </section>;
}
