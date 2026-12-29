import "./Consultation.css";
import { t } from "../lib/i18n";
import { CONSULTATION_APART, CONSULTATION_NO_CONTACT, CONSULTATION_NOTE, CONSULTATION_OFFER, consultationLinks, siteContacts } from "../lib/site";

/** NEXT-V180 (owner's brief, 2026-12-29): the human consultation service, with the owner's poster.
 * The poster and its taglines appear only here (and on the PDF's last page), never beside an
 * answer the app calculates. */
export function Consultation({ id }: { id: string }) {
  const links = consultationLinks(siteContacts());
  return <section className="consultation-offer" id={id} aria-labelledby={`${id}-heading`}>
    <img className="consultation-poster" src="/brand/consultation-poster.webp" srcSet="/brand/consultation-poster-small.webp 480w, /brand/consultation-poster.webp 864w" sizes="(max-width: 700px) 86vw, 320px" width={864} height={990} loading="lazy" alt={t("AstroAtul poster: Know your future path. Consult personally. Every query answered.")} />
    <div className="consultation-copy">
      <span className="eyebrow">{t("With an astro consultant")}</span>
      <h2 id={`${id}-heading`}>{t("Personal consultation")}</h2>
      <p>{t(CONSULTATION_OFFER)}</p>
      <p>{t(CONSULTATION_APART)}</p>
      {links.length > 0
        ? <p className="consultation-links">{links.map((link) => <a key={link.id} className="button primary" href={link.href} data-link={link.id} {...(link.id === "consult-whatsapp" ? { target: "_blank", rel: "noopener noreferrer" } : {})}>{link.label}</a>)}</p>
        : <p className="consultation-none">{t(CONSULTATION_NO_CONTACT)}</p>}
      <p className="consultation-note">{t(CONSULTATION_NOTE)}</p>
    </div>
  </section>;
}
