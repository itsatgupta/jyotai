// NEXT-V170: the free-service line, "Personal consultation", "Send feedback" and the version.
// Synthetic contacts and birth data only.
import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import packageJson from "../../package.json";
import { setCurrentLanguage, t } from "../lib/i18n";
import { CONSENT_STORAGE_KEY, CONSENT_VERSION } from "../lib/privacy";
import * as site from "../lib/site";
import type { SiteContacts } from "../lib/site";
import { context, suggestion } from "../test/appFixtures";
import { installStorage } from "../test/storage";
import { ServiceCard } from "./SiteLinks";

const NONE: SiteContacts = { whatsapp: "", consultEmail: "", feedbackEmail: "" };
const ALL: SiteContacts = { whatsapp: "+91 90000 00000", consultEmail: "consult@example.org", feedbackEmail: "feedback@example.org" };
let contacts = NONE;

vi.mock("../lib/site", async (original) => ({ ...(await original<typeof site>()), siteContacts: () => contacts }));

const text = (href: string | null) => decodeURIComponent(href ?? "");

// After any navigation a previous test queued (``App.privacy.test.tsx``).
beforeEach(async () => { contacts = NONE; await new Promise((resolve) => setTimeout(resolve, 0)); window.history.replaceState(null, "", "/"); });
afterEach(() => setCurrentLanguage("en"));

describe("the contact links", () => {
  it("are hidden without a contact, and with one that is not valid", () => {
    expect(site.consultationLinks(NONE)).toEqual([]);
    expect(site.feedbackLink(NONE, "About", "en")).toBeNull();
    const wrong = { whatsapp: "call me", consultEmail: "not an address", feedbackEmail: "a@b?cc=x@y.zz" };
    expect(site.consultationLinks(wrong)).toEqual([]);
    expect(site.feedbackLink(wrong, "About", "en")).toBeNull();
    render(<ServiceCard />);
    // Only the site's own address is a link.
    expect(screen.getAllByRole("link").map((link) => link.getAttribute("href"))).toEqual(["https://astroatul.com"]);
    expect(screen.queryByText(site.CONSULTATION_NOTE)).not.toBeInTheDocument();
    expect(screen.getByText(site.FREE_SERVICE)).toBeInTheDocument();
  });

  it("takes a WhatsApp number as people write it", () => {
    expect(site.whatsappNumber("+91 90000-00000")).toBe("919000000000");
    expect(site.whatsappNumber("(91) 9000000000")).toBe("919000000000");
    expect(site.whatsappNumber("090000 00000")).toBeNull(); // no country code
    expect(site.whatsappNumber("12345")).toBeNull();
  });

  it("names each link by its channel only when both are set", () => {
    expect(site.consultationLinks({ ...NONE, whatsapp: ALL.whatsapp }).map((link) => link.label)).toEqual(["Personal consultation"]);
    expect(site.consultationLinks({ ...NONE, consultEmail: ALL.consultEmail }).map((link) => link.label)).toEqual(["Personal consultation"]);
    expect(site.consultationLinks(ALL).map((link) => link.label)).toEqual(["Personal consultation (WhatsApp)", "Personal consultation (email)"]);
  });

  it("opens WhatsApp or email with a message that names the app", () => {
    const [whatsapp, email] = site.consultationLinks(ALL);
    expect(whatsapp.href).toMatch(/^https:\/\/wa\.me\/919000000000\?text=/);
    expect(email.href).toMatch(/^mailto:consult@example\.org\?subject=/);
    for (const link of [whatsapp, email]) {
      expect(text(link.href)).toContain("AstroAtul app");
      expect(text(link.href)).toMatch(/\nhttps:\/\/astroatul\.com$/);
    }
    contacts = ALL;
    render(<ServiceCard />);
    const link = screen.getByRole("link", { name: "Personal consultation (WhatsApp)" });
    expect(link).toHaveAttribute("target", "_blank");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");
    expect(screen.getByText(site.CONSULTATION_NOTE)).toBeInTheDocument();
  });

  it("gives the version, the page and the language in the feedback email", () => {
    const body = text(site.feedbackLink(ALL, "Your chart", "en"));
    expect(body).toMatch(/^mailto:feedback@example\.org\?subject=AstroAtul feedback \(v/);
    expect(body).toContain(`AstroAtul v${packageJson.version} · https://astroatul.com\r\nPage: Your chart\r\nLanguage: English\r\n`);
    expect(body).toContain("Please do not include birth details.");
  });

  it("writes them in Hindi on a Hindi page", () => {
    setCurrentLanguage("hi");
    contacts = ALL;
    render(<ServiceCard />);
    for (const english of ["A free community service", site.FREE_SERVICE, site.CONSULTATION_NOTE, "Personal consultation (WhatsApp)", "Personal consultation (email)", "Send feedback"]) {
      expect(t(english)).not.toBe(english);
      expect(screen.getByText(t(english))).toBeInTheDocument();
    }
    expect(text(site.feedbackLink(ALL, "Match two charts", "hi"))).toContain("भाषा: हिंदी");
    for (const link of site.consultationLinks(ALL)) expect(text(link.href)).toContain("व्यक्तिगत परामर्श");
  });
});

describe("in the app", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn((url: string) => {
      const body = (value: unknown) => Promise.resolve({ ok: true, status: 200, json: async () => value } as Response);
      if (url.includes("locations")) return body({ results: [suggestion] });
      if (url.includes("insights/dashboard")) return body({ insights: [] });
      return body(context);
    }));
    installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
  });

  it("shows the version, and that the app is free, in the footer and on the About page", () => {
    render(<App />);
    const version = `v${packageJson.version}`;
    const footer = screen.getByRole("contentinfo");
    expect(within(footer).getByText(version)).toBeInTheDocument();
    expect(within(footer).getByText(site.FREE_SERVICE)).toBeInTheDocument();
    expect(within(footer).queryByRole("link", { name: "Send feedback" })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: /About$/ }));
    const card = screen.getByRole("heading", { name: "A free community service" }).closest("article") as HTMLElement;
    expect(card).toHaveTextContent(`Version ${version}`);
    expect(card).toHaveTextContent(site.FREE_SERVICE);
  });

  it("never puts a birth detail, a name or a question in a link", async () => {
    contacts = ALL;
    render(<App />);
    const links = () => [...document.querySelectorAll<HTMLAnchorElement>("[data-link]")];
    // In the "Personal consultation" section and in the footer (NEXT-V180).
    expect(links().map((link) => link.dataset.link)).toEqual(["consult-whatsapp", "consult-email", "consult-whatsapp", "consult-email", "feedback"]);
    expect(text(links()[4].href)).toContain("Page: Welcome");
    fireEvent.change(screen.getByLabelText("Date of Birth"), { target: { value: "1990-01-15" } });
    fireEvent.change(screen.getByLabelText("Time of Birth"), { target: { value: "09:30" } });
    fireEvent.change(screen.getByLabelText(/Place of Birth/), { target: { value: "Gurgaon" } });
    await screen.findByRole("option");
    fireEvent.click(screen.getByText("Gurugram, Haryana, India"));
    fireEvent.click(screen.getByRole("button", { name: "Create My Horoscope" }));
    await screen.findByRole("heading", { name: /Vedic profile/ });
    const birth = context.birth_input;
    const details = ["1990", "09:30", "Gurugram", "Gurgaon", birth.birth_date, birth.birth_time.slice(0, 5), birth.place_name, birth.display_name, String(birth.latitude), String(birth.longitude), birth.timezone];
    expect(links()).toHaveLength(5);
    expect(text(links()[4].href)).toContain("Page: Your chart");
    for (const link of links()) for (const detail of details) if (detail) expect(text(link.href)).not.toContain(detail);
  });
});
