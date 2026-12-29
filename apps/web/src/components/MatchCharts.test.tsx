import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import type { BirthInput, MatchingResponse } from "../lib/contracts";
import { CONSENT_VERSION, MATCH_PERMISSION_LABEL } from "../lib/privacy";
import { context, suggestion } from "../test/appFixtures";
import { installStorage } from "../test/storage";
import { MATCH_HEADING, MATCH_INTRO, MATCH_QUESTION_LABEL, MatchCharts } from "./MatchCharts";

// NEXT-MATCHING-01: synthetic births and a synthetic response (shaped as the API sends it).
const me: BirthInput = { display_name: "Asha", place_name: "Chennai", birth_date: "1995-02-20", birth_time: "18:00:00", timezone: "Asia/Kolkata", latitude: 13.08, longitude: 80.27 };
const koota = (k: MatchingResponse["kootas"][number]["koota"], name: string, points: number, max: number) => ({ koota: k, name, points, max_points: max, compares: `Compares the ${name} groups.`, bride_value: "a", groom_value: "b", source_ids: ["s"] });
export const matching: MatchingResponse = {
  response_version: "matching-response-v1",
  calculation_version: "ashtakoot-v1",
  methodology: { tradition: "vedic/jyotish", zodiac: "sidereal", ayanamsa: "lahiri", kootas_from: "the D1 Moon's sign, degree and nakshatra of each chart", houses: "whole sign" },
  people: [
    { chart: "first", side: "bride", display_name: "Asha", moon: { sign: "libra", degree_in_sign: "11.2", nakshatra: "swati", pada: 2 }, moon_degree_dms: "11°12′", lagna_sign: "leo", mars: { mars_sign: "cancer", from_lagna: 12, from_moon: 10, from_venus: 8 }, mars_line: "Mars is in Cancer: the 12th house from the Lagna, the 10th from the Moon and the 8th from Venus." },
    { chart: "second", side: "groom", moon: { sign: "scorpio", degree_in_sign: "25.3", nakshatra: "jyeshtha", pada: 3 }, moon_degree_dms: "25°17′", lagna_sign: "libra", mars: { mars_sign: "taurus", from_lagna: 8, from_moon: 7, from_venus: 10 }, mars_line: "Mars is in Taurus: the 8th house from the Lagna, the 7th from the Moon and the 10th from Venus." },
  ],
  kootas: [koota("varna", "Varna", 1, 1), koota("vashya", "Vashya", 1, 2), koota("tara", "Tara", 1.5, 3), koota("yoni", "Yoni", 2, 4), koota("graha_maitri", "Graha Maitri", 3, 5), koota("gana", "Gana", 0, 6), koota("bhakoot", "Bhakoot", 0, 7), koota("nadi", "Nadi", 8, 8)],
  total: 16.5,
  max_total: 36,
  total_line: "Total: 16.5 of 36 points.",
  total_note: "Traditional tables differ slightly between sources, so other software may show a point or so either way.",
  notes: [
    "These are calculated points from the traditional tables. AstroAtul gives no verdict on a match and no advice about marriage.",
    "Each number is the table's, as published; AstroAtul applies none of the exceptions some texts give for single kootas.",
    "Mars placement, as calculated facts: Mars's house counted from the Lagna, the Moon and Venus in each chart.",
    "What each koota and the total are traditionally read to mean is with the expert reviewer, Pandit Shastri, and is not shown until he approves it.",
  ],
  exceptions_applied: false,
  sources: [{ source_id: "s", title: "Gana Koota Analysis (OnlineJyotish)", url: "https://example.org/gana", accessed_on: "2026-12-13", cites: "A verse numbered 29.", note: "As printed." }],
  plain_words: { template_version: "matching-panel-v1", label: "Prepared by AstroAtul from the match above with fixed texts, without AI; the table is the source of truth.", model_id: "none", paragraphs: [{ topic: "koota", koota: "nadi", text: "Nadi: each nakshatra belongs to one of three nadis." }] },
  interpretation_release: "jyotish.matching.interpretation@v1",
  readings: [],
};

type Call = { url: string; body: Record<string, unknown> };
let calls: Call[] = [];

function stubFetch() {
  calls = [];
  vi.stubGlobal("fetch", vi.fn((url: string, init?: RequestInit) => {
    const body = init?.body ? JSON.parse(String(init.body)) as Record<string, unknown> : {};
    calls.push({ url, body });
    const payload = url.includes("locations") ? { results: [suggestion] }
      : url.includes("matching") ? (body.question ? { ...matching, reply: { kind: "advice", text: "AstroAtul does not advise whether to marry and gives no verdict on a match." } } : matching)
      : url.includes("insights/dashboard") ? { insights: [], evidence: [] } : context;
    return Promise.resolve({ ok: true, json: async () => payload });
  }));
}

async function fillOtherPerson() {
  fireEvent.change(screen.getByLabelText("Date of Birth"), { target: { value: "1992-08-08" } });
  fireEvent.change(screen.getByLabelText("Time of Birth"), { target: { value: "12:00" } });
  fireEvent.change(screen.getByLabelText(/Place of Birth/), { target: { value: "Kolkata" } });
  await screen.findByRole("option");
  fireEvent.click(screen.getByText("Gurugram, Haryana, India"));
}

describe("Match two charts", () => {
  beforeEach(() => { installStorage({ "jyotai-consent": CONSENT_VERSION }); stubFetch(); });
  afterEach(() => { vi.unstubAllGlobals(); });

  it("asks for the side and the other person's permission before anything is sent", async () => {
    render(<MatchCharts birth={me} profileName="Asha" />);
    expect(screen.getByRole("heading", { name: MATCH_HEADING })).toBeInTheDocument();
    expect(screen.getByText(MATCH_INTRO)).toBeInTheDocument();
    await fillOtherPerson();
    const submit = screen.getByRole("button", { name: "Calculate the match" });
    expect(submit).toBeDisabled();
    fireEvent.click(screen.getByLabelText("the groom's side"));
    expect(submit).toBeDisabled();
    fireEvent.click(screen.getByLabelText(MATCH_PERMISSION_LABEL));
    expect(submit).toBeEnabled();
    expect(calls.some((call) => call.url.includes("matching"))).toBe(false);
    // No as-of fields in the other person's form.
    expect(screen.queryByLabelText("As-of date")).not.toBeInTheDocument();
  });

  it("sends both births and the side, then shows the eight kootas, the total, Mars and the walkthrough", async () => {
    render(<MatchCharts birth={me} profileName="Asha" />);
    await fillOtherPerson();
    fireEvent.click(screen.getByLabelText("the bride's side"));
    fireEvent.click(screen.getByLabelText(MATCH_PERMISSION_LABEL));
    fireEvent.click(screen.getByRole("button", { name: "Calculate the match" }));
    const table = await screen.findByRole("table");
    const call = calls.find((item) => item.url.includes("/api/v1/matching"));
    expect(call?.body).toMatchObject({ first: me, first_side: "bride", second: { birth_date: "1992-08-08", birth_time: "12:00:00", timezone: "Asia/Kolkata" } });
    expect(call?.body).not.toHaveProperty("question");
    const rows = within(table).getAllByRole("row");
    expect(rows).toHaveLength(1 + 8 + 1);
    expect(within(table).getByText("1.5 of 3")).toBeInTheDocument();
    expect(within(table).getByText("16.5 of 36")).toBeInTheDocument();
    // NEXT-YOGAS-01: the owner's note right under the total.
    const total = screen.getByText(matching.total_line);
    expect(total.nextElementSibling).toHaveTextContent(matching.total_note ?? "missing");
    expect(screen.getByText(/Your chart \(the bride's side\):/)).toBeInTheDocument();
    expect(screen.getByText(matching.people[1].mars_line)).toBeInTheDocument();
    expect(screen.getByText("In plain words")).toBeInTheDocument();
    expect(screen.getByText("Sources for the tables")).toBeInTheDocument();
    const text = document.body.textContent?.toLowerCase() ?? "";
    for (const word of ["compatible", "dosha", "manglik", "should marry", "remedy", "recommend"]) expect(text).not.toContain(word);
  });

  it("answers a question beside the match with the API's one line", async () => {
    render(<MatchCharts birth={me} profileName="Asha" />);
    await fillOtherPerson();
    fireEvent.click(screen.getByLabelText("the bride's side"));
    fireEvent.click(screen.getByLabelText(MATCH_PERMISSION_LABEL));
    fireEvent.click(screen.getByRole("button", { name: "Calculate the match" }));
    await screen.findByRole("table");
    fireEvent.change(screen.getByLabelText(MATCH_QUESTION_LABEL), { target: { value: "Should I marry her?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));
    const status = await screen.findByRole("status");
    expect(status).toHaveTextContent("Should I marry her? AstroAtul does not advise whether to marry");
    const asked = calls.filter((item) => item.url.includes("/api/v1/matching")).at(-1);
    expect(asked?.body).toMatchObject({ question: "Should I marry her?", first_side: "bride" });
  });
});

describe("Match two charts in the app", () => {
  beforeEach(() => { installStorage({ "jyotai-consent": CONSENT_VERSION }); stubFetch(); window.location.hash = ""; });
  afterEach(() => { vi.unstubAllGlobals(); window.location.hash = ""; });

  it("offers the entry once the reader's chart exists and opens the view", async () => {
    render(<App />);
    expect(screen.queryByRole("link", { name: /Match two charts/ })).not.toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Date of Birth"), { target: { value: "1990-01-15" } });
    fireEvent.change(screen.getByLabelText("Time of Birth"), { target: { value: "09:30" } });
    fireEvent.change(screen.getByLabelText(/Place of Birth/), { target: { value: "Gurgaon" } });
    await screen.findByRole("option");
    fireEvent.click(screen.getByText("Gurugram, Haryana, India"));
    fireEvent.click(screen.getByRole("button", { name: "Create My Horoscope" }));
    await screen.findByRole("heading", { name: "Asha’s Vedic profile" });
    const entry = screen.getByRole("link", { name: /Match two charts/ });
    expect(entry).toHaveAttribute("href", "#match-charts");
    fireEvent.click(entry);
    expect(await screen.findByRole("heading", { name: MATCH_HEADING })).toBeInTheDocument();
    await waitFor(() => expect(screen.getByRole("link", { name: /Match two charts/ })).toHaveAttribute("aria-current", "page"));
    expect(document.querySelector(".preview-topbar")).toHaveTextContent("Match two charts");
    expect(document.title).toBe("AstroAtul · Match two charts");
  });
});
