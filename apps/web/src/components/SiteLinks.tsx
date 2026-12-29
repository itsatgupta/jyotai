import { currentLanguage, t } from "../lib/i18n";
import { APP_VERSION, CONSULTATION_NOTE, FREE_SERVICE, SITE_NAME, SITE_URL, consultationLinks, feedbackLink, siteContacts } from "../lib/site";
import type { PageName } from "../lib/site";

/** "Personal consultation" and "Send feedback": each shown only when its contact is set. They open
 * the reader's own WhatsApp or email app; nothing is sent from here. */
export function SiteLinks({ page }: { page: PageName }) {
  const contacts = siteContacts();
  const feedback = feedbackLink(contacts, page, currentLanguage());
  return <>
    {consultationLinks(contacts).map((link) => <a key={link.id} href={link.href} data-link={link.id} {...(link.id === "consult-whatsapp" ? { target: "_blank", rel: "noopener noreferrer" } : {})}>{link.label}</a>)}
    {feedback && <a href={feedback} data-link="feedback">{t("Send feedback")}</a>}
  </>;
}

/** The line under a consultation link; nothing without one. */
export function ConsultationNote({ className }: { className?: string }) {
  return consultationLinks(siteContacts()).length > 0 ? <p className={className}>{t(CONSULTATION_NOTE)}</p> : null;
}

/** The About page's card: free, no ads, no payments; the links; the version. */
export function ServiceCard() {
  return <article className="about-card" id="about-service" aria-labelledby="service-heading">
    <h2 id="service-heading">{t("A free community service")}</h2>
    <p>{t(FREE_SERVICE)}</p>
    <ConsultationNote />
    <p className="service-links"><SiteLinks page="About" /></p>
    <p className="app-version">{t("Version")} {APP_VERSION} · <a href={SITE_URL}>{SITE_NAME}</a></p>
  </article>;
}
