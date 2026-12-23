import { useState } from "react";

import { CONSENT_ITEMS, DELETE_CONFIRM_LABEL, DELETE_LABEL, DISCLAIMER_POINTS } from "../lib/privacy";
import { DRAFT_ITEMS_AVAILABLE, PROVISIONAL_TOGGLE_LABEL } from "../lib/provisional";
import { GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL } from "./AstrologersView";
import { OWNER_APPROVED_LABEL } from "./Reading";
import { t, tf } from "../lib/i18n";

export type DeleteOutcome = "deleted" | "local-only";

type Props = { onDelete: () => Promise<DeleteOutcome> };

// NEXT-LAUNCH-02: the About page (#about): what JyotAI is, the disclaimer, the privacy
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
    <div className="section-intro"><span className="eyebrow">{t("About JyotAI")}</span><h1 id="about-heading">{t("About, privacy and disclaimer")}</h1><p>{t("JyotAI calculates a Vedic birth chart (sidereal zodiac, Lahiri ayanamsa, Whole Sign houses, Vimshottari Dasha) with deterministic code and explains it using rules and readings from classical texts, each labelled with how far it has been reviewed. It shows the evidence behind every answer.")}</p></div>
    <article className="about-card" aria-labelledby="disclaimer-heading">
      <h2 id="disclaimer-heading">{t("Disclaimer")}</h2>
      <ul>{DISCLAIMER_POINTS.map((point) => <li key={point}>{t(point)}</li>)}</ul>
    </article>
    <article className="about-card" id="about-review-labels" aria-labelledby="review-labels-heading">
      <h2 id="review-labels-heading">{t("What the review labels mean")}</h2>
      <p>{t("JyotAI's expert reviewer is Pandit Shastri (Acharya). Each reading in an answer shows how far his review has gone:")}</p>
      <dl className="consent-list">
        <div><dt>{t("Reviewed rules")}</dt><dd>{t("The main part of an answer quotes rules from the classical text that went through JyotAI's human review. The evidence under the answer says who reviewed each rule.")}</dd></div>
        <div><dt>{t(GENERAL_APPROVAL_LABEL)}</dt><dd>{t("\"General approval\" means Pandit Shastri approved the content of the review packs as a whole for launch, without yet going through each item one by one. These readings appear by default in their own part of the answer and are not reviewed rules. They were written by AI from the classical text; the evidence under the answer shows the verse, how it was read and how confident that reading is. He will review each one after launch: any he changes is updated, and any he rejects is removed.")}</dd></div>
        <div><dt>{t("What general approval does not do")}</dt><dd>{t("It does not make any reading a reviewed rule. It does not show text JyotAI holds back because it could frighten or judge someone, pronounce fate, or speak of childlessness or a child's sex. It changes no safety rule.")}</dd></div>
        {/* NEXT-V1-ENABLE-ALL wording; owner-approved as written, 2026-12-23 (NEXT-V11-REVIEWED). */}
        <div><dt>{t(OWNER_APPROVED_LABEL)}</dt><dd>{t("JyotAI's owner approved these for display, and Pandit Shastri has not reviewed them yet: the readings of a match, of yogas, of Saturn's and Jupiter's transits and of the divisional charts. They are not reviewed rules and not a verdict; they say what a source links with a calculated fact. He will review each one: any he changes is updated, and any he rejects is removed.")}</dd></div>
        <div><dt>{t("Provisional")}</dt><dd>{tf("A reading that no approval covers yet. It appears only when you switch on \"{toggle}\".", { toggle: t(PROVISIONAL_TOGGLE_LABEL) })}{DRAFT_ITEMS_AVAILABLE ? "" : ` ${t("There are none at the moment.")}`}</dd></div>
        {/* NEXT-TIMING-FIX wording; owner-approved as written, 2026-12-12 (NEXT-MATCHING-01). */}
        <div><dt>{t(REVIEWED_COMMENTARY_LABEL)}</dt><dd>{t("The \"In plain words\" panel under Career and Marriage answers (and the Astrologer's view, an AI-written explanation, when it is switched on) can include short commentaries written in advance for situations found in a chart, at most two per answer. They were prepared with AI before launch and are shown word for word; nothing is written while you wait. This label means Pandit Shastri has reviewed and approved that commentary individually; until then a commentary carries the general-approval label.")}</dd></div>
        <div><dt>{t("Hindi")}</dt><dd>{t("In Hindi, JyotAI's own texts are shown in Hindi, and so are the rule texts from the classical text, their plain words and the astrologer's commentaries. The Hindi of those three is owner-approved and Pandit Shastri's review of it is pending; a short note in each answer says so. A text that has no Hindi version yet stays in English.")}</dd></div>
      </dl>
      <p>{t("A reading or commentary describes what the text says about a situation in your chart; it is not a prediction, and the evidence in the answer stays the source of truth.")}</p>
    </article>
    <article className="about-card" aria-labelledby="privacy-heading">
      <h2 id="privacy-heading">{t("Your data")}</h2>
      <dl className="consent-list">{CONSENT_ITEMS.map((item) => <div key={item.term}><dt>{t(item.term)}</dt><dd>{t(item.detail)}</dd></div>)}</dl>
    </article>
    <article className="about-card" id="about-your-data" aria-labelledby="delete-heading">
      <h2 id="delete-heading">{t("Delete my data")}</h2>
      <p>{t("This removes your birth details, chart, consultation and preferences from this browser, and asks the server to delete this browser's consultation context now.")}</p>
      {step === "idle" && <button type="button" className="button primary" onClick={() => { setOutcome(null); setStep("confirm"); }}>{t(DELETE_LABEL)}</button>}
      {step !== "idle" && <div className="delete-confirm" role="group" aria-label={t("Confirm deletion")}><p>{t("This cannot be undone. You will need to enter your birth details again.")}</p><div className="privacy-actions"><button type="button" className="button primary" disabled={step === "deleting"} onClick={() => void confirm()}>{step === "deleting" ? t("Deleting…") : t(DELETE_CONFIRM_LABEL)}</button><button type="button" className="button privacy-cancel" disabled={step === "deleting"} onClick={() => setStep("idle")}>{t("Cancel")}</button></div></div>}
      {outcome === "deleted" && <p className="delete-status" role="status">{t("Your data has been deleted. This browser holds no JyotAI data, and the server has deleted this browser's consultation context.")}</p>}
      {outcome === "local-only" && <p className="delete-status" role="status">{t("Your data has been deleted from this browser. The server could not be reached; its consultation context holds no question text and is deleted on its own within 30 minutes.")}</p>}
    </article>
  </section>;
}
