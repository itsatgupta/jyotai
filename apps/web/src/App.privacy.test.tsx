// NEXT-LAUNCH-02: consent before the first chart, the disclaimer in the footer and on the
// About page, and "Delete my data" (browser and server). Synthetic data only.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import { CONSENT_STORAGE_KEY, CONSENT_VERSION, DISCLAIMER_SHORT, PREVIOUS_CONSENT_VERSIONS } from "./lib/privacy";
import { context, suggestion } from "./test/appFixtures";
import { installStorage } from "./test/storage";

type Call = { url: string; init?: RequestInit };
let calls: Call[] = [];
let forgetFails = false;

function reply(id: string) {
  return { state: { consultation_id: id, turn_id: crypto.randomUUID() }, analysis: null, reply: "Health, illness, longevity and medical questions are out of scope for AstroAtul; please consult a doctor.", status: "answered", source_references: [], resolved_claim_ids: [] };
}

function stubFetch() {
  let consultations = 0;
  calls = [];
  vi.stubGlobal("fetch", vi.fn((url: string, init?: RequestInit) => {
    calls.push({ url, init });
    const body = (value: unknown, ok = true) => Promise.resolve({ ok, status: ok ? 200 : 503, json: async () => value } as Response);
    if (url.includes("consultation/forget")) return forgetFails ? Promise.reject(new TypeError("Failed to fetch")) : body({ status: "deleted" });
    if (url.includes("consultation")) { consultations += 1; return body(reply(`synthetic-consultation-${consultations}`)); }
    if (url.includes("locations")) return body({ results: [suggestion] });
    if (url.includes("insights/dashboard")) return body({ insights: [] });
    return body(context);
  }));
}

// Reset the URL without a hashchange event, after any navigation a previous test queued.
async function resetUrl() { await new Promise((resolve) => setTimeout(resolve, 0)); window.history.replaceState(null, "", "/"); }

function goTo(hash: string) { act(() => { window.location.hash = hash; window.dispatchEvent(new HashChangeEvent("hashchange")); }); }

async function createChart() {
  fireEvent.change(screen.getByLabelText("Date of Birth"), { target: { value: "1990-01-15" } });
  fireEvent.change(screen.getByLabelText("Time of Birth"), { target: { value: "09:30" } });
  fireEvent.change(screen.getByLabelText(/Place of Birth/), { target: { value: "Gurgaon" } });
  await screen.findByRole("option");
  fireEvent.click(screen.getByText("Gurugram, Haryana, India"));
  fireEvent.click(screen.getByRole("button", { name: "Create My Horoscope" }));
  await screen.findByRole("heading", { name: "Asha’s Vedic profile" });
}

async function ask(question: string) {
  fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: question } });
  fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
  await waitFor(() => expect(screen.getAllByText(/out of scope for AstroAtul/).length).toBeGreaterThan(0));
}

describe("consent before the first chart", () => {
  beforeEach(async () => { await resetUrl(); forgetFails = false; stubFetch(); });

  it("shows the notice first, sends nothing, and shows the form only after agreeing", () => {
    const storage = installStorage();
    render(<App />);
    const notice = screen.getByRole("region", { name: "How AstroAtul uses your details" });
    for (const term of ["What is used", "Why", "How long it is kept", "Who else receives it"]) expect(within(notice).getByText(term)).toBeInTheDocument();
    expect(within(notice).getByText(/deleted after 30 minutes/)).toBeInTheDocument();
    expect(within(notice).getByText(/sent to Geoapify/)).toBeInTheDocument();
    expect(within(notice).getByText(DISCLAIMER_SHORT)).toBeInTheDocument();
    expect(screen.queryByLabelText("Date of Birth")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Create My Horoscope" })).not.toBeInTheDocument();
    expect(calls).toEqual([]);

    fireEvent.click(screen.getByRole("button", { name: "I agree, continue" }));

    expect(storage.get(CONSENT_STORAGE_KEY)).toBe(CONSENT_VERSION);
    expect(screen.getByLabelText("Date of Birth")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "How AstroAtul uses your details" })).not.toBeInTheDocument();
  });

  it("asks again when the notice version changed", () => {
    installStorage({ [CONSENT_STORAGE_KEY]: "privacy-notice-older" });
    render(<App />);
    expect(screen.getByRole("button", { name: "I agree, continue" })).toBeInTheDocument();
  });

  it.each(["privacy-notice-draft-2026-11-29", "privacy-notice-draft-2026-11-29b", "privacy-notice-draft-2026-12-28", "privacy-notice-draft-2026-12-28b"])("asks again once a browser that agreed to an earlier notice (%s) returns", (earlier) => {
    // NEXT-MATCHING-01: the notice now covers a second person's details for a match.
    // NEXT-V170: and the links to WhatsApp and email. NEXT-VISITS: and the visit count.
    expect(CONSENT_VERSION).toBe("privacy-notice-draft-2026-12-30");
    expect(PREVIOUS_CONSENT_VERSIONS).toContain(earlier);
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: earlier });
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "I agree, continue" }));
    expect(storage.get(CONSENT_STORAGE_KEY)).toBe(CONSENT_VERSION);
  });

  it("does not ask again once agreed in this browser", () => {
    installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    render(<App />);
    expect(screen.queryByRole("button", { name: "I agree, continue" })).not.toBeInTheDocument();
    expect(screen.getByLabelText("Date of Birth")).toBeInTheDocument();
  });

  it("keeps the skip link and hero button pointing at the notice", () => {
    installStorage();
    render(<App />);
    expect(document.getElementById("birth-profile")).toHaveClass("consent-section");
  });
});

describe("disclaimer in the footer and on the About page", () => {
  beforeEach(async () => { await resetUrl(); stubFetch(); installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION }); });

  it("shows the disclaimer and the About links in the footer", () => {
    render(<App />);
    const footer = screen.getByRole("contentinfo");
    expect(within(footer).getByText(DISCLAIMER_SHORT)).toBeInTheDocument();
    expect(within(footer).getByRole("link", { name: "About, privacy and disclaimer" })).toHaveAttribute("href", "#about");
    expect(within(footer).getByRole("link", { name: "Delete my data" })).toHaveAttribute("href", "#about-your-data");
  });

  it("opens the About page from the navigation, with the full disclaimer and privacy notice", () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: /About$/ }));
    const about = screen.getByRole("region", { name: "About, privacy and disclaimer" });
    expect(within(about).getByRole("heading", { name: "Disclaimer" })).toBeInTheDocument();
    expect(within(about).getByText(/interpretive tradition, not a science/)).toBeInTheDocument();
    expect(within(about).getByText(/does not give medical, mental-health, legal, financial or investment advice/)).toBeInTheDocument();
    expect(within(about).getByText("AstroAtul does not predict, and will not hint at, the sex of a child.")).toBeInTheDocument();
    expect(within(about).getByText(/Tele-MANAS on 14416/)).toBeInTheDocument();
    expect(within(about).getByRole("heading", { name: "Your data" })).toBeInTheDocument();
    expect(within(about).queryByText(/draft|pending legal review/i)).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: /About$/ })).toHaveAttribute("aria-current", "page");
    expect(screen.getByText("Begin with the details only you know.").closest("[hidden]")).not.toBeNull();
    expect(within(screen.getByRole("contentinfo")).getByText(DISCLAIMER_SHORT)).toBeInTheDocument();
  });

  it("opens on #about and leaves when another section is chosen", () => {
    window.location.hash = "#about";
    render(<App />);
    expect(screen.getByRole("region", { name: "About, privacy and disclaimer" })).toBeInTheDocument();
    goTo("#top");
    expect(screen.queryByRole("region", { name: "About, privacy and disclaimer" })).not.toBeInTheDocument();
  });
});

describe("Delete my data", () => {
  beforeEach(async () => { await resetUrl(); forgetFails = false; stubFetch(); });

  async function chartWithConsultations(storage: Map<string, string>) {
    render(<App />);
    await createChart();
    fireEvent.click(screen.getByRole("button", { name: "Switch to dark theme" }));
    await ask("How is my health?");
    fireEvent.click(screen.getByRole("button", { name: "New Consultation" }));
    await ask("Will I fall ill?");
    expect(storage.get("jyotai-theme")).toBe("dark");
  }

  function forgetCalls() { return calls.filter((call) => call.url.includes("consultation/forget")); }

  it("clears the browser and asks the server to delete every consultation of this page", async () => {
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION, "jyotai-show-provisional": "on", "unrelated-site-key": "kept" });
    await chartWithConsultations(storage);
    goTo("#about-your-data");
    fireEvent.click(screen.getByRole("button", { name: "Delete my data" }));
    expect(screen.getByText(/This cannot be undone/)).toBeInTheDocument();
    expect(forgetCalls()).toHaveLength(0);

    fireEvent.click(screen.getByRole("button", { name: "Yes, delete my data" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Your data has been deleted. This browser holds no AstroAtul data, and the server has deleted this browser's consultation context.");
    expect(forgetCalls()).toHaveLength(1);
    const [forget] = forgetCalls();
    expect(forget.init?.method).toBe("POST");
    expect(JSON.parse(String(forget.init?.body))).toEqual({ consultation_ids: ["synthetic-consultation-1", "synthetic-consultation-2"] });
    expect([...storage.keys()]).toEqual(["unrelated-site-key"]);
    expect(document.documentElement).toHaveAttribute("data-theme", "light");

    goTo("#top");
    expect(screen.queryByRole("heading", { name: "Asha’s Vedic profile" })).not.toBeInTheDocument();
    expect(screen.queryByText(/out of scope for AstroAtul/)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "I agree, continue" })).toBeInTheDocument();
    expect(screen.queryByText("Asha")).not.toBeInTheDocument();
  });

  it("still clears the browser when the server cannot be reached, and says so", async () => {
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    await chartWithConsultations(storage);
    forgetFails = true;
    goTo("#about");
    fireEvent.click(screen.getByRole("button", { name: "Delete my data" }));
    fireEvent.click(screen.getByRole("button", { name: "Yes, delete my data" }));
    expect(await screen.findByRole("status")).toHaveTextContent("The server could not be reached; its consultation context holds no question text and is deleted on its own within 30 minutes.");
    expect([...storage.keys()]).toEqual([]);
  });

  it("does nothing when cancelled", async () => {
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    await chartWithConsultations(storage);
    goTo("#about");
    fireEvent.click(screen.getByRole("button", { name: "Delete my data" }));
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(forgetCalls()).toHaveLength(0);
    expect(storage.get(CONSENT_STORAGE_KEY)).toBe(CONSENT_VERSION);
    goTo("#top");
    expect(screen.getByRole("heading", { name: "Asha’s Vedic profile" })).toBeInTheDocument();
  });

  it("makes no server call when this page started no consultation", async () => {
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    render(<App />);
    goTo("#about");
    fireEvent.click(screen.getByRole("button", { name: "Delete my data" }));
    fireEvent.click(screen.getByRole("button", { name: "Yes, delete my data" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Your data has been deleted.");
    expect(calls).toEqual([]);
    expect([...storage.keys()]).toEqual([]);
  });

  it("sends the birthplace search in a POST body, never in the URL", async () => {
    installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    render(<App />);
    fireEvent.change(screen.getByLabelText(/Place of Birth/), { target: { value: "Gurgaon" } });
    await screen.findByRole("option");
    const search = calls.find((call) => call.url.includes("locations"));
    expect(search?.url).toBe("/api/v1/locations/search");
    expect(search?.init?.method).toBe("POST");
    expect(JSON.parse(String(search?.init?.body))).toEqual({ q: "Gurgaon" });
    expect(calls.some((call) => call.url.includes("Gurgaon"))).toBe(false);
  });
});
