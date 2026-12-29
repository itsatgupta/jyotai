// NEXT-HINDI-01: English / हिंदी in the header, remembered in this browser and cleared by "Delete my
// data"; a Hindi page sends language "hi" (an English one sends no language field); a Hindi
// suggestion sends the English question it stands for. Synthetic data only.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import { LANGUAGE_STORAGE_KEY, setCurrentLanguage } from "./lib/i18n";
import { CONSENT_STORAGE_KEY, CONSENT_VERSION } from "./lib/privacy";
import { context, suggestion } from "./test/appFixtures";
import { installStorage } from "./test/storage";

type Call = { url: string; body: Record<string, unknown> };
let calls: Call[] = [];
const PENDING = "इस उत्तर में समीक्षित नियमों के पाठ, उनके सरल शब्दों में अर्थ और ज्योतिषी की टिप्पणियाँ अंग्रेज़ी में हैं: उनका हिंदी संस्करण विशेषज्ञ समीक्षा (पंडित शास्त्री) के लिए लंबित है।";

function stubFetch() {
  calls = [];
  vi.stubGlobal("fetch", vi.fn((url: string, init?: RequestInit) => {
    const body = init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {};
    calls.push({ url, body });
    const ok = (value: unknown) => Promise.resolve({ ok: true, status: 200, json: async () => value } as Response);
    if (url.includes("consultation/forget")) return ok({ status: "deleted" });
    if (url.includes("consultation")) {
      const hindi = body.language === "hi";
      return ok({ state: { consultation_id: "synthetic-1", turn_id: crypto.randomUUID() }, analysis: null, reply: hindi ? "स्वास्थ्य, बीमारी, आयु और चिकित्सा से जुड़े प्रश्न एस्ट्रोअतुल के दायरे से बाहर हैं; कृपया डॉक्टर से परामर्श करें।" : "Health, illness, longevity and medical questions are out of scope for AstroAtul; please consult a doctor.", status: "answered", source_references: [], resolved_claim_ids: [], ...(hindi ? { localization: { language: "hi", texts_version: "hindi-texts-v1", english_pending_review: ["x"], pending_note: PENDING, untranslated: [] } } : {}) });
    }
    if (url.includes("locations")) return ok({ results: [suggestion] });
    if (url.includes("insights/dashboard")) return ok({ insights: [] });
    return ok(context);
  }));
}

async function resetUrl() { await new Promise((resolve) => setTimeout(resolve, 0)); window.history.replaceState(null, "", "/"); }

async function createChart(dateLabel: string, timeLabel: string, placeLabel: RegExp, create: string) {
  fireEvent.change(screen.getByLabelText(dateLabel), { target: { value: "1990-01-15" } });
  fireEvent.change(screen.getByLabelText(timeLabel), { target: { value: "09:30" } });
  fireEvent.change(screen.getByLabelText(placeLabel), { target: { value: "Gurgaon" } });
  await screen.findByRole("option");
  fireEvent.click(screen.getByText("Gurugram, Haryana, India"));
  fireEvent.click(screen.getByRole("button", { name: create }));
}

describe("English / हिंदी", () => {
  beforeEach(async () => { await resetUrl(); stubFetch(); });
  afterEach(() => { setCurrentLanguage("en"); document.documentElement.lang = "en"; });

  it("switches the page to Hindi, remembers it in this browser and marks the document", () => {
    const storage = installStorage();
    const { unmount } = render(<App />);
    const group = screen.getByRole("group", { name: "Language / भाषा" });
    expect(within(group).getByRole("button", { name: "English" })).toHaveAttribute("aria-pressed", "true");
    fireEvent.click(within(group).getByRole("button", { name: "हिंदी" }));
    expect(within(group).getByRole("button", { name: "हिंदी" })).toHaveAttribute("aria-pressed", "true");
    expect(document.documentElement.lang).toBe("hi");
    expect(storage.get(LANGUAGE_STORAGE_KEY)).toBe("hi");
    expect(screen.getByRole("heading", { name: "एस्ट्रोअतुल आपके विवरण का उपयोग कैसे करता है" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "मैं सहमत हूँ, आगे बढ़ें" })).toBeInTheDocument();
    unmount();
    render(<App />);
    expect(screen.getByRole("button", { name: "मैं सहमत हूँ, आगे बढ़ें" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "English" }));
    expect(storage.get(LANGUAGE_STORAGE_KEY)).toBeUndefined();
    expect(screen.getByRole("button", { name: "I agree, continue" })).toBeInTheDocument();
  });

  it("sends language hi only from a Hindi page, and a Hindi suggestion sends its English question", async () => {
    installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION, [LANGUAGE_STORAGE_KEY]: "hi" });
    render(<App />);
    await createChart("जन्म तिथि", "जन्म समय", /जन्मस्थान/, "मेरी कुंडली बनाएँ");
    await screen.findByRole("heading", { name: "Asha की वैदिक प्रोफ़ाइल" });
    const snapshot = calls.find((call) => call.url.includes("context/snapshot"));
    expect(snapshot?.body).not.toHaveProperty("language");
    expect(calls.find((call) => call.url.includes("insights/dashboard"))?.body.language).toBe("hi");
    fireEvent.click(screen.getByRole("button", { name: "करियर" }));
    const box = screen.getByLabelText("आपका ज्योतिष प्रश्न");
    expect(box).toHaveValue("मेरी कुंडली करियर के बारे में क्या कहती है?");
    fireEvent.click(screen.getByRole("button", { name: "एस्ट्रोअतुल से पूछें" }));
    await screen.findByText(/एस्ट्रोअतुल के दायरे से बाहर हैं/);
    const asked = calls.filter((call) => call.url.endsWith("/api/v1/consultation"));
    expect(asked.at(-1)?.body).toMatchObject({ question: "What does my chart say about career?", language: "hi" });
    expect(screen.getByText("मेरी कुंडली करियर के बारे में क्या कहती है?", { selector: ".consultation-question" })).toBeInTheDocument();
    expect(screen.getByText(PENDING)).toBeInTheDocument();
  });

  it("sends no language field from an English page", async () => {
    installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    render(<App />);
    await createChart("Date of Birth", "Time of Birth", /Place of Birth/, "Create My Horoscope");
    await screen.findByRole("heading", { name: "Asha’s Vedic profile" });
    fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "Will I get cancer?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await screen.findByText(/out of scope for AstroAtul/);
    for (const call of calls) expect(call.body).not.toHaveProperty("language");
  });

  it("goes back to English when the data is deleted, and forgets the choice", async () => {
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION, [LANGUAGE_STORAGE_KEY]: "hi" });
    render(<App />);
    act(() => { window.location.hash = "#about-your-data"; window.dispatchEvent(new HashChangeEvent("hashchange")); });
    fireEvent.click(await screen.findByRole("button", { name: "मेरा डेटा हटाएँ" }));
    fireEvent.click(screen.getByRole("button", { name: "हाँ, मेरा डेटा हटाएँ" }));
    await waitFor(() => expect(screen.getByRole("button", { name: "English" })).toHaveAttribute("aria-pressed", "true"));
    expect(storage.get(LANGUAGE_STORAGE_KEY)).toBeUndefined();
    expect(document.documentElement.lang).toBe("en");
  });
});
