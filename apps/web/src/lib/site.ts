// NEXT-V170 (owner's brief, 2026-12-28): AstroAtul is a free community service. The app version, and
// the owner's contact links. The contacts come from the build's environment (vite.config.ts names
// the only three variables read); a missing or malformed one hides its link. Every link opens the
// reader's own WhatsApp or email app with a short message they can change before sending: the app
// sends and stores nothing, and no birth detail, name or question is ever put in a message.

import type { Language } from "./i18n";
import { t, tf } from "./i18n";

export type SiteContacts = { whatsapp: string; consultEmail: string; feedbackEmail: string };

/** The page a reader sends feedback from: a fixed name, never an address or a profile. */
export type PageName = "Welcome" | "Your chart" | "Consultation" | "Match two charts" | "About";

/** "v1.7.0": package.json's version. */
export const APP_VERSION = `v${__APP_VERSION__}`;

/** NEXT-DOMAIN: the site's own address, for every link that leaves the page (messages, About).
 * jyotai.vercel.app serves the same app; the links inside the app stay relative. */
export const SITE_URL = "https://astroatul.com";
export const SITE_NAME = "astroatul.com";

export const FREE_SERVICE = "AstroAtul is a free community service. It has no ads and takes no payments.";
export const CONSULTATION_NOTE = "Personal consultations are arranged directly and are not part of the app.";
export const TAGLINE = "Your chart, calculated exactly and explained simply";
// NEXT-V181 (owner's brief, 2026-12-29): the home page in plain words; the method is on the About page.
export const WHAT_IT_OFFERS = "Free Vedic birth chart, Dasha periods and readings, in English and Hindi, explained in simple words.";
export const HOW_IT_IS_MADE = "Calculated from your birth details; readings come from approved classical texts.";
// NEXT-V183 (owner's brief, 2026-12-29): "What you get", under the hero, one short line each.
export const LIFE_AREAS = ["Career", "Marriage", "Wealth", "Property", "Children", "Education"] as const;
export const FEATURES = ["Kundli matching for two charts", "Yogas in your chart", "Transits for today or any date", "Your full Dasha timeline", "Your horoscope as a PDF to download", "In English and Hindi", "Free, with no ads"] as const;
export const CONSULTATION_OFFER = "An astro consultant speaks with you directly and answers your questions. This is a human service.";
export const CONSULTATION_APART = "It is separate from the answers in this app. Those are calculated from your birth details and approved texts, and they keep their limits.";
export const CONSULTATION_NO_CONTACT = "Contact details are not available here yet.";
const CONSULTATION_MESSAGE = "Hello, I found this contact in the AstroAtul app. I would like to know about a personal consultation.";
const FEEDBACK_HINT = "Please do not include birth details.";

const EMAIL = /^[^\s@<>?&"',;:]+@[^\s@<>?&"',;:]+\.[^\s@<>?&"',;:]+$/;

/** The number as wa.me takes it (country code and digits only), or null if it is not one. */
export function whatsappNumber(value: string): string | null {
  const digits = value.trim().replace(/^\+/, "").replace(/[\s()-]/g, "");
  return /^[1-9]\d{9,14}$/.test(digits) ? digits : null;
}

function email(value: string): string | null {
  const address = value.trim();
  return EMAIL.test(address) ? address : null;
}

function mailto(address: string, subject: string, body: string): string {
  return `mailto:${encodeURIComponent(address).replace("%40", "@")}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}

export type SiteLink = { id: "consult-whatsapp" | "consult-email"; label: string; href: string };

export function consultationLinks(contacts: SiteContacts): SiteLink[] {
  const number = whatsappNumber(contacts.whatsapp);
  const address = email(contacts.consultEmail);
  const message = t(CONSULTATION_MESSAGE);
  const links: SiteLink[] = [];
  if (number) links.push({ id: "consult-whatsapp", label: t(address ? "Personal consultation (WhatsApp)" : "Personal consultation"), href: `https://wa.me/${number}?text=${encodeURIComponent(`${message}\n${SITE_URL}`)}` });
  if (address) links.push({ id: "consult-email", label: t(number ? "Personal consultation (email)" : "Personal consultation"), href: mailto(address, t("AstroAtul: personal consultation"), `${message}\r\n${SITE_URL}`) });
  return links;
}

export function feedbackLink(contacts: SiteContacts, page: PageName, language: Language): string | null {
  const address = email(contacts.feedbackEmail);
  if (!address) return null;
  const lines = [`AstroAtul ${APP_VERSION} · ${SITE_URL}`, tf("Page: {page}", { page: t(page) }), tf("Language: {language}", { language: language === "hi" ? "हिंदी" : "English" }), t(FEEDBACK_HINT), "", t("My feedback:"), ""];
  return mailto(address, tf("AstroAtul feedback ({version})", { version: APP_VERSION }), lines.join("\r\n"));
}

/** The contacts of this build. */
export function siteContacts(): SiteContacts {
  return { whatsapp: __CONSULT_WHATSAPP__, consultEmail: __CONSULT_EMAIL__, feedbackEmail: __OWNER_FEEDBACK_EMAIL__ };
}
