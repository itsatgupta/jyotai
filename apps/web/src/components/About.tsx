import { useState } from "react";

import { CONSENT_ITEMS, DELETE_CONFIRM_LABEL, DELETE_LABEL, DISCLAIMER_POINTS } from "../lib/privacy";

export type DeleteOutcome = "deleted" | "local-only";

type Props = { onDelete: () => Promise<DeleteOutcome> };

// NEXT-LAUNCH-02: the About page (#about): what JyotAI is, the disclaimer, the privacy
// notice and "Delete my data". The two legal texts are drafts pending legal review.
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
    <div className="section-intro"><span className="eyebrow">About JyotAI</span><h1 id="about-heading">About, privacy and disclaimer</h1><p>JyotAI calculates a Vedic birth chart (sidereal zodiac, Lahiri ayanamsa, Whole Sign houses, Vimshottari Dasha) with deterministic code and explains it using reviewed rules from classical texts. It shows the evidence behind every answer.</p></div>
    <article className="about-card" aria-labelledby="disclaimer-heading">
      <h2 id="disclaimer-heading">Disclaimer</h2>
      <ul>{DISCLAIMER_POINTS.map((point) => <li key={point}>{point}</li>)}</ul>
    </article>
    <article className="about-card" aria-labelledby="privacy-heading">
      <h2 id="privacy-heading">Your data</h2>
      <dl className="consent-list">{CONSENT_ITEMS.map((item) => <div key={item.term}><dt>{item.term}</dt><dd>{item.detail}</dd></div>)}</dl>
      <p className="about-draft">This notice and the disclaimer are drafts pending legal review.</p>
    </article>
    <article className="about-card" id="about-your-data" aria-labelledby="delete-heading">
      <h2 id="delete-heading">Delete my data</h2>
      <p>This removes your birth details, chart, consultation and preferences from this browser, and asks the server to delete this browser's consultation context now.</p>
      {step === "idle" && <button type="button" className="button primary" onClick={() => { setOutcome(null); setStep("confirm"); }}>{DELETE_LABEL}</button>}
      {step !== "idle" && <div className="delete-confirm" role="group" aria-label="Confirm deletion"><p>This cannot be undone. You will need to enter your birth details again.</p><div className="privacy-actions"><button type="button" className="button primary" disabled={step === "deleting"} onClick={() => void confirm()}>{step === "deleting" ? "Deleting…" : DELETE_CONFIRM_LABEL}</button><button type="button" className="button privacy-cancel" disabled={step === "deleting"} onClick={() => setStep("idle")}>Cancel</button></div></div>}
      {outcome === "deleted" && <p className="delete-status" role="status">Your data has been deleted. This browser holds no JyotAI data, and the server has deleted this browser's consultation context.</p>}
      {outcome === "local-only" && <p className="delete-status" role="status">Your data has been deleted from this browser. The server could not be reached; its consultation context holds no question text and is deleted on its own within 30 minutes.</p>}
    </article>
  </section>;
}
