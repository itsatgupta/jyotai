// NEXT-EXPLAIN-PREVIEW: the owner's preview of "In plain words". Opened once with
// ?preview=<token>, the app stores the token, removes it from the address bar, shows a badge and
// sends the token only as a header on the answer requests; "Delete my data" ends it. Without the
// parameter nothing changes. Synthetic data only.
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import { PREVIEW_BADGE_LABEL, PREVIEW_HEADER, PREVIEW_STORAGE_KEY } from "./lib/preview";
import { CONSENT_STORAGE_KEY, CONSENT_VERSION } from "./lib/privacy";
import { context, suggestion } from "./test/appFixtures";
import { installStorage } from "./test/storage";

// A test value with the server's shape, not a secret.
const TOKEN = "preview-A1b2C3d4A1b2C3d4A1b2C3d4A1b2C3d4";
type Call = { url: string; init?: RequestInit };
let calls: Call[] = [];

function stubFetch() {
  let consultations = 0;
  calls = [];
  vi.stubGlobal("fetch", vi.fn((url: string, init?: RequestInit) => {
    calls.push({ url, init });
    const body = (value: unknown) => Promise.resolve({ ok: true, status: 200, json: async () => value } as Response);
    if (url.includes("consultation/forget")) return body({ status: "deleted" });
    if (url.includes("consultation")) { consultations += 1; return body({ state: { consultation_id: `synthetic-consultation-${consultations}`, turn_id: crypto.randomUUID() }, analysis: null, reply: "Health, illness, longevity and medical questions are out of scope for AstroAtul; please consult a doctor.", status: "answered", source_references: [], resolved_claim_ids: [] }); }
    if (url.includes("locations")) return body({ results: [suggestion] });
    if (url.includes("insights/dashboard")) return body({ insights: [] });
    return body(context);
  }));
}

async function resetUrl(url = "/") { await new Promise((resolve) => setTimeout(resolve, 0)); window.history.replaceState(null, "", url); }

async function createChartAndAsk() {
  fireEvent.change(screen.getByLabelText("Date of Birth"), { target: { value: "1990-01-15" } });
  fireEvent.change(screen.getByLabelText("Time of Birth"), { target: { value: "09:30" } });
  fireEvent.change(screen.getByLabelText(/Place of Birth/), { target: { value: "Gurgaon" } });
  await screen.findByRole("option");
  fireEvent.click(screen.getByText("Gurugram, Haryana, India"));
  fireEvent.click(screen.getByRole("button", { name: "Create My Horoscope" }));
  await screen.findByRole("heading", { name: "Asha’s Vedic profile" });
  fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "How is my health?" } });
  fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
  await waitFor(() => expect(screen.getAllByText(/out of scope for AstroAtul/).length).toBeGreaterThan(0));
}

function sentHeaders() {
  return calls.map(({ url, init }) => [url, (init?.headers ?? {}) as Record<string, string>] as const);
}

describe("owner preview of In plain words", () => {
  beforeEach(() => { stubFetch(); });

  it("without ?preview= shows no badge and sends no preview header", async () => {
    await resetUrl();
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    render(<App />);
    expect(screen.queryByText(PREVIEW_BADGE_LABEL)).not.toBeInTheDocument();
    await createChartAndAsk();
    expect(sentHeaders().some(([, headers]) => PREVIEW_HEADER in headers)).toBe(false);
    expect(storage.has(PREVIEW_STORAGE_KEY)).toBe(false);
  });

  it("opened with ?preview=<token> stores it, strips the URL, shows the badge and sends the header", async () => {
    await resetUrl(`/?preview=${TOKEN}#about`);
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    render(<App />);
    expect(window.location.search).toBe("");
    expect(window.location.hash).toBe("#about");
    expect(window.location.href).not.toContain(TOKEN);
    expect(storage.get(PREVIEW_STORAGE_KEY)).toBe(TOKEN);
    expect(screen.getByText(PREVIEW_BADGE_LABEL)).toBeInTheDocument();
    act(() => { window.location.hash = "#top"; window.dispatchEvent(new HashChangeEvent("hashchange")); });
    await createChartAndAsk();
    const answer = sentHeaders().filter(([url]) => url.endsWith("/api/v1/consultation"));
    expect(answer.length).toBeGreaterThan(0);
    for (const [, headers] of answer) expect(headers[PREVIEW_HEADER]).toBe(TOKEN);
    // NEXT-YOGAS-01: the yogas' walkthrough follows the preview token as the panel does.
    // NEXT-TRANSITS-01: so does the transits' walkthrough (NEXT-VARGAS-01: and the vargas').
    for (const [url, headers] of sentHeaders()) if (!url.endsWith("/api/v1/consultation") && !url.endsWith("/api/v1/yogas") && !url.endsWith("/api/v1/transits") && !url.endsWith("/api/v1/vargas")) expect(PREVIEW_HEADER in headers).toBe(false);
    expect(sentHeaders().some(([url, headers]) => url.endsWith("/api/v1/yogas") && PREVIEW_HEADER in headers)).toBe(true);
    expect(sentHeaders().some(([url, headers]) => url.endsWith("/api/v1/transits") && PREVIEW_HEADER in headers)).toBe(true);
  });

  it("stays on after a reload without the parameter", async () => {
    await resetUrl();
    installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION, [PREVIEW_STORAGE_KEY]: TOKEN });
    render(<App />);
    expect(screen.getByText(PREVIEW_BADGE_LABEL)).toBeInTheDocument();
  });

  it("ignores a malformed token", async () => {
    await resetUrl("/?preview=too-short");
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    render(<App />);
    expect(window.location.search).toBe("");
    expect(storage.has(PREVIEW_STORAGE_KEY)).toBe(false);
    expect(screen.queryByText(PREVIEW_BADGE_LABEL)).not.toBeInTheDocument();
  });

  it("ends with Delete my data: badge gone, token gone, no header afterwards", async () => {
    await resetUrl(`/?preview=${TOKEN}`);
    const storage = installStorage({ [CONSENT_STORAGE_KEY]: CONSENT_VERSION });
    render(<App />);
    await createChartAndAsk();
    act(() => { window.location.hash = "#about-your-data"; window.dispatchEvent(new HashChangeEvent("hashchange")); });
    fireEvent.click(screen.getByRole("button", { name: "Delete my data" }));
    fireEvent.click(screen.getByRole("button", { name: "Yes, delete my data" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Your data has been deleted.");
    expect(storage.has(PREVIEW_STORAGE_KEY)).toBe(false);
    expect(screen.queryByText(PREVIEW_BADGE_LABEL)).not.toBeInTheDocument();
    const forget = calls.find(({ url }) => url.includes("consultation/forget"));
    expect(JSON.stringify(forget?.init?.headers ?? {})).not.toContain(TOKEN);
  });
});
