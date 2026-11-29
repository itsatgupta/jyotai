import { CONSENT_AGREE_LABEL, CONSENT_ITEMS, DISCLAIMER_SHORT } from "../lib/privacy";

// NEXT-LAUNCH-02: shown before the first chart (and before any place search), once per
// browser and notice version. Nothing is sent anywhere until the person agrees.
export function ConsentNotice({ onAgree }: { onAgree: () => void }) {
  return <section className="birth-section consent-section" id="birth-profile" aria-labelledby="consent-heading">
    <div className="section-intro"><span className="eyebrow">Before your first chart</span><h2 id="consent-heading">How JyotAI uses your details</h2><p>Please read this short notice. Your chart is calculated only after you agree.</p></div>
    <div className="birth-card consent-card">
      <dl className="consent-list">{CONSENT_ITEMS.map((item) => <div key={item.term}><dt>{item.term}</dt><dd>{item.detail}</dd></div>)}</dl>
      <p className="consent-disclaimer">{DISCLAIMER_SHORT}</p>
      <p className="consent-links"><a href="#about">Read the full privacy notice and disclaimer</a></p>
      <button type="button" className="button primary" onClick={onAgree}>{CONSENT_AGREE_LABEL}</button>
    </div>
  </section>;
}
