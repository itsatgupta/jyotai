import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { CONSENT_VERSION } from "./lib/privacy";
import type * as provisional from "./lib/provisional";
import { installStorage } from "./test/storage";

// How many drafts the app has: none today (NEXT-POLISH: then the switch is not shown).
let drafts = 0;
vi.mock("./lib/provisional", async (original) => ({ ...(await original<typeof provisional>()), get DRAFT_ITEMS_AVAILABLE() { return drafts; } }));


const planet = (body: string, sign: string, house_number = 2, retrograde = false) => ({ body, sign, degree_in_sign: 12.34, house_number, retrograde, motion_speed: 0.1, nakshatra: { nakshatra: "rohini", pada: 2 } });
// D1 planets carry the server's DD°MM′ degree (NEXT-FIX-DEG-01); D9/D10 planets do not.
const d1Planet = (body: string, sign: string, house_number = 2, retrograde = false) => ({ ...planet(body, sign, house_number, retrograde), degree_in_sign_dms: "12°20′" });
const houses = ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"].map((sign, index) => ({ number: index + 1, sign }));
const transit = (body: string, sign: string, retrograde = false) => ({ body, sign, degree_in_sign: 12.34, retrograde, motion_speed: 0.1, nakshatra: "rohini", pada: 2 });
const context = { birth_input: { display_name: "Asha", place_name: "Gurugram, Haryana, India", birth_date: "1990-01-15", birth_time: "09:30:00", timezone: "Asia/Kolkata", latitude: 28.4595, longitude: 77.0266 }, requested_as_of: "2026-10-02T12:00:00Z", normalized_as_of_utc: "2026-10-02T12:00:00Z", d1: { methodology: { chart_type: "D1/Rashi" }, ascendant: { sign: "aries", degree_in_sign: 2.5, nakshatra: { nakshatra: "ashwini", pada: 1 } }, houses, planets: [d1Planet("moon", "taurus", 2), d1Planet("sun", "aries", 1), d1Planet("rahu", "aries", 1, true), d1Planet("ketu", "libra", 7)] }, d9: { methodology: { chart_type: "d9" }, houses, planets: [planet("moon", "taurus")] }, d10: { methodology: { chart_type: "d10" }, houses, planets: [planet("sun", "aries")] }, active_dasha: { instant: "2026-10-02T12:00:00Z", mahadasha: { lord: "rahu", start: "2019-12-13T00:00:00Z", end: "2037-12-13T00:00:00Z" }, antardasha: { lord: "saturn", start: "2025-01-18T00:00:00Z", end: "2027-11-25T00:00:00Z" } }, transit_snapshot: { normalized_utc_instant: "2026-10-02T12:00:00Z", positions: [transit("jupiter", "gemini"), transit("saturn", "pisces", true), transit("rahu", "aquarius", true), transit("ketu", "leo", true)] } };
const evidence = { rule_id: "bphs.rule", rule_version: "v1", domain: "general", evaluation_status: "true", evidence_direction: "contextual", posture: "static", resolved_facts: [{ fact_id: "fact.id", value: 9 }], condition_trace: { status: "true" }, governance_provenance: { passage_id: "passage" }, fact_provenance: { methodology_id: "facts" } };
const selection = (items = [evidence]) => ({ question_intent: { intent_id: "intent-general", domain: "general", shape: "descriptive", temporal_intent: "future_general", requires_timing: false }, selected_matched: items, relevant_unmatched: [], relevant_unknown: [], excluded: [], capability_summary: { timing_requested: false, timing_answerability_established: false, has_matched_evidence: Boolean(items.length) } });
const suggestion = { display_name: "Gurugram, Haryana, India", latitude: 28.4595, longitude: 77.0266, timezone: "Asia/Kolkata", provider_id: "place-id" };
const dashboard = { insights: [
  { domain: "career", answers: [{ answer: "Reviewed career wording.", referenced_evidence_item_ids: [], timing_answered: false, corpus_limitation: false, interpretation_contract_sha256: "a", manifest_id: "hidden", manifest_version: "hidden" }], has_matched_evidence: true, matched_count: 1, unmatched_count: 0, unknown_count: 0 },
  { domain: "wealth", answers: [], has_matched_evidence: false, matched_count: 0, unmatched_count: 1, unknown_count: 0 },
  { domain: "education", answers: [], has_matched_evidence: false, matched_count: 0, unmatched_count: 0, unknown_count: 1 },
  ...["business", "children", "spirituality", "travel"].map((domain) => ({ domain, answers: [], has_matched_evidence: false, matched_count: 0, unmatched_count: 1, unknown_count: 0 })),
  { domain: "friends", answers: [], has_matched_evidence: false, matched_count: 0, unmatched_count: 0, unknown_count: 0 },
] };

function consultationResponse(analysis: unknown) {
  return {
    state: { consultation_id: "test-consultation", turn_id: crypto.randomUUID() },
    analysis,
    reply: null,
    status: "answered",
    source_references: [],
    resolved_claim_ids: [],
  };
}

describe("AstroAtul consumer experience", () => {
  beforeEach(() => { drafts = 0; installStorage({ "jyotai-consent": CONSENT_VERSION }); document.documentElement.removeAttribute("data-theme"); vi.stubGlobal("fetch", vi.fn((url: string) => Promise.resolve({ ok: true, json: async () => url.includes("locations") ? { results: [suggestion] } : url.includes("insights/dashboard") ? dashboard : context }))); });
  async function profile() { render(<App />); fireEvent.change(screen.getByLabelText("Date of Birth"), { target: { value: "1990-01-15" } }); fireEvent.change(screen.getByLabelText("Time of Birth"), { target: { value: "09:30" } }); fireEvent.change(screen.getByLabelText(/Place of Birth/), { target: { value: "Gurgaon" } }); await screen.findByRole("option"); fireEvent.click(screen.getByText("Gurugram, Haryana, India")); fireEvent.click(screen.getByRole("button", { name: "Create My Horoscope" })); await screen.findByRole("heading", { name: "Asha’s Vedic profile" }); await screen.findByText("Reviewed career wording."); }
  it("keeps birth details collapsed and derives Dasha progress from the supplied period", async () => {
    await profile();
    expect(screen.getByText("View birth details").closest("details")).not.toHaveAttribute("open");
    const progress = screen.getByRole("img", { name: /percent through current mahadasha/i });
    const expected = (Date.parse(context.active_dasha.instant) - Date.parse(context.active_dasha.mahadasha.start)) / (Date.parse(context.active_dasha.mahadasha.end) - Date.parse(context.active_dasha.mahadasha.start)) * 100;
    expect(Number.parseFloat(progress.querySelector("span")?.style.width ?? "0")).toBeCloseTo(expected, 5);
    expect(screen.getByText("View exact UTC periods").closest("details")).not.toHaveAttribute("open");
    expect(screen.getByText("Read all 12 house placements")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Kundli" })).toHaveAttribute("href", "#workspace-heading");
    expect(screen.getByRole("link", { name: "Dasha" })).toHaveAttribute("href", "#dasha");
    expect(screen.getByRole("link", { name: "Consultation" })).toHaveAttribute("href", "#ask-jyotishai");
    expect(screen.getByRole("link", { name: "Evidence" })).toHaveAttribute("href", "#insights-heading");
    fireEvent.click(screen.getByRole("tab", { name: "D1" }));
    fireEvent.click(screen.getByRole("link", { name: "Dasha" }));
    expect(screen.getByRole("tab", { name: "Dasha" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("Active Dasha").closest("article")).toHaveAttribute("id", "dasha");
  });
  it("uses the approved celestial shell and retains birth location input", async () => { render(<App />); expect(screen.getByRole("heading", { name: "Your chart, calculated exactly and explained simply" })).toBeInTheDocument(); expect(screen.getByRole("link", { name: /Create your birth chart/i })).toHaveAttribute("href", "#birth-profile"); expect(screen.getByRole("link", { name: "AstroAtul home" }).querySelector("svg.wordmark, svg")).not.toBeNull(); expect(screen.getByLabelText("Latitude")).toBeInTheDocument(); expect(screen.getByText("Advanced location details")).toBeInTheDocument(); fireEvent.change(screen.getByLabelText(/Place of Birth/), { target: { value: "Gurgaon" } }); expect(await screen.findByRole("option")).toHaveTextContent("Gurugram"); fireEvent.click(screen.getByText("Gurugram, Haryana, India")); expect(screen.getByText(/Selected: Gurugram/)).toBeInTheDocument(); });
  it("switches light and dark themes and remembers the selection", () => { render(<App />); const toggle = screen.getByRole("button", { name: "Switch to dark theme" }); expect(document.documentElement).toHaveAttribute("data-theme", "light"); fireEvent.click(toggle); expect(document.documentElement).toHaveAttribute("data-theme", "dark"); expect(window.localStorage.getItem("jyotai-theme")).toBe("dark"); expect(screen.getByRole("button", { name: "Switch to light theme" })).toHaveAttribute("aria-pressed", "true"); fireEvent.click(screen.getByRole("button", { name: "Switch to light theme" })); expect(document.documentElement).toHaveAttribute("data-theme", "light"); });
  it("sends selected normalized place and an explicit offset-bearing as-of instant", async () => { await profile(); const calls = vi.mocked(fetch).mock.calls; const contextCall = calls.find(([url]) => String(url).includes("context")); expect(contextCall).toBeTruthy(); const body = JSON.parse(String(contextCall?.[1] && (contextCall[1] as RequestInit).body)); expect(body.birth_input).toMatchObject({ place_name: "Gurugram, Haryana, India", latitude: 28.4595, longitude: 77.0266, timezone: "Asia/Kolkata" }); expect(body.as_of).toMatch(/(?:Z|[+-]\d\d:\d\d)$/); });
  it("renders D1 Kundli, supported chart education, dasha, and factual transits", async () => { await profile(); expect(screen.getByText("Lagna / Rashi Chart (D1)")).toBeInTheDocument(); expect(screen.getByLabelText(/North Indian style Lagna Kundli/)).toBeInTheDocument(); expect(screen.getAllByTestId("kundli-house")).toHaveLength(12); expect(screen.getAllByText("ASC").length).toBeGreaterThan(0); ["sun", "moon", "rahu", "ketu"].forEach((body) => expect(screen.getByTestId(`kundli-planet-${body}`)).toBeInTheDocument()); expect(screen.getByTestId("kundli-planet-rahu")).toHaveTextContent("℞"); expect(screen.getByText("Current Mahadasha")).toBeInTheDocument(); fireEvent.click(screen.getByRole("tab", { name: "D9" })); expect(screen.getByText("D9 / Navamsha")).toBeInTheDocument(); fireEvent.click(screen.getByRole("tab", { name: "D10" })); expect(screen.getByText("D10 / Dasamsha")).toBeInTheDocument(); expect(screen.getAllByRole("tab").map((tab) => tab.textContent)).toEqual(["Overview", "D1", "D2", "D4", "D7", "D9", "D10", "D24", "Dasha", "Transits"]); fireEvent.click(screen.getByRole("tab", { name: "Transits" })); expect(screen.getByText("Jupiter")).toBeInTheDocument(); expect(screen.getAllByText("Saturn").length).toBeGreaterThan(0); expect(screen.getByText("True Rahu")).toBeInTheDocument(); expect(screen.getByText("Ketu")).toBeInTheDocument(); });
  it("opens a new chart at its results, with the focus on its heading (NEXT-V183)", async () => {
    const scrolled: string[] = [];
    const before = Element.prototype.scrollIntoView;
    Element.prototype.scrollIntoView = function scrollIntoView() { scrolled.push(this.id); };
    try {
      await profile();
      expect(scrolled).toEqual(["dashboard"]);
      expect(document.activeElement).toHaveAttribute("id", "profile-heading");
    } finally { Element.prototype.scrollIntoView = before; }
  });
  it("binds planet cards to supplied chart variants", async () => {
    await profile();
    const moon = screen.getByRole("button", { name: "Moon, Taurus, house 2; highlight in chart" });
    fireEvent.click(moon);
    expect(moon).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByTestId("kundli-planet-moon")).toHaveClass("kundli-planet-selected");
    expect(screen.getByText(/Moon is in Taurus, house 2/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "D9" }));
    expect(screen.getByRole("button", { name: "Moon, Taurus, house 2; highlight in chart" })).toHaveAttribute("aria-pressed", "false");
    expect(screen.getByLabelText(/North Indian style Lagna Kundli, D9/)).toBeInTheDocument();
  });
  it("shows calculated degree, nakshatra, pada and retrograde on D1 planet cards and details", async () => {
    await profile();
    expect(screen.getByTestId("planet-card-position-moon")).toHaveTextContent("Taurus 12°20′");
    expect(screen.getByTestId("planet-card-nakshatra-moon")).toHaveTextContent("Rohini · Pada 2");
    const rahu = screen.getByRole("button", { name: "Rahu, Aries, house 1; highlight in chart" });
    expect(rahu).toHaveTextContent("℞ Retrograde");
    expect(rahu).toHaveAttribute("title", "Rahu · Aries 12°20′ · Rohini · Pada 2 · House 1 · Retrograde");
    expect(screen.getByRole("button", { name: "Moon, Taurus, house 2; highlight in chart" })).not.toHaveTextContent("Retrograde");
    fireEvent.click(screen.getByRole("tab", { name: "D1" }));
    const details = screen.getByText("D1 planetary details").closest("article")!;
    expect(within(details).getAllByText("12°20′")).toHaveLength(4);
    expect(within(details).queryByText("12.34°")).not.toBeInTheDocument();
    // Calculated facts only: no avastha or strength wording; combustion shows only when the API
    // sends it (NEXT-TRANSITS-01, tested below), and this fixture has none.
    expect(document.body.textContent).not.toMatch(/combust|avastha|\borb\b|strength/i);
  });
  it("marks a combust planet on the D1 cards and details as a calculated fact (NEXT-TRANSITS-01)", async () => {
    const d1_combustion = { facts: [{ body: "moon", separation: "8.5", orb: "12", retrograde_orb: false, combust: true }, { body: "mars", separation: "40", orb: "17", retrograde_orb: false, combust: false }] };
    vi.mocked(fetch).mockImplementation((url: RequestInfo | URL) => Promise.resolve({ ok: true, json: async () => String(url).includes("locations") ? { results: [suggestion] } : String(url).includes("insights/dashboard") ? dashboard : { ...context, d1_combustion } } as Response));
    await profile();
    const moon = screen.getByRole("button", { name: "Moon, Taurus, house 2; highlight in chart" });
    expect(screen.getByTestId("planet-card-combust-moon")).toHaveTextContent("Combust");
    expect(screen.getByTestId("planet-card-combust-moon")).toHaveAttribute("title", "Combust: within 12° of the Sun (calculated fact)");
    expect(moon.getAttribute("title")).toMatch(/ · Combust$/);
    expect(screen.queryByTestId("planet-card-combust-sun")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "D1" }));
    const details = screen.getByText("D1 planetary details").closest("article")!;
    expect(within(details).getAllByText("Combust")).toHaveLength(1);
    // The D9 and D10 cards never show it (combustion is a D1 fact).
    fireEvent.click(screen.getByRole("tab", { name: "D9" }));
    expect(screen.queryByTestId("planet-card-combust-moon")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "Transits" }));
    expect(screen.getByText(/Each planet's house from your Lagna and your Moon, with its dates: see/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Transits now" })).toHaveAttribute("href", "#transits-now");
  });
  it("shows an unavailable state for incomplete Dasha data", async () => {
    vi.mocked(fetch).mockImplementation((url: RequestInfo | URL) => Promise.resolve({ ok: true, json: async () => String(url).includes("locations") ? { results: [suggestion] } : String(url).includes("insights/dashboard") ? dashboard : { ...context, active_dasha: undefined } } as Response));
    await profile();
    expect(screen.getByText("Calculated Dasha periods are unavailable for this chart.")).toBeInTheDocument();
    expect(screen.queryByText("Current Mahadasha")).not.toBeInTheDocument();
  });
  it("shows D9 and D10 as supplied factual charts and supports arrow-key tabs", async () => { await profile(); const overview = screen.getByRole("tab", { name: "Overview" }); overview.focus(); fireEvent.keyDown(overview, { key: "ArrowRight" }); expect(screen.getByRole("tab", { name: "D1" })).toHaveFocus(); fireEvent.keyDown(screen.getByRole("tab", { name: "D1" }), { key: "ArrowRight" }); expect(screen.getByRole("tab", { name: "D2" })).toHaveFocus(); fireEvent.click(screen.getByRole("tab", { name: "D9" })); screen.getByRole("tab", { name: "D9" }).focus(); expect(screen.getByText("Chart calculations are available; there are no approved D9/D10 readings yet.")).toBeInTheDocument(); expect(screen.getByLabelText(/North Indian style Lagna Kundli, D9/)).toBeInTheDocument(); expect(screen.getByTestId("kundli-planet-moon")).toBeInTheDocument(); expect(screen.getAllByText("Calculated chart · d9")).toHaveLength(1); fireEvent.keyDown(screen.getByRole("tab", { name: "D9" }), { key: "ArrowRight" }); expect(screen.getByRole("tab", { name: "D10" })).toHaveFocus(); expect(screen.getByLabelText(/North Indian style Lagna Kundli, D10/)).toBeInTheDocument(); expect(screen.getByTestId("kundli-planet-sun")).toBeInTheDocument(); expect(screen.queryByText(/traditionally examined/i)).not.toBeInTheDocument(); });
  it("renders the ordered governed dashboard once, with distinct match, no-match, unknown, and no-rule states", async () => { await profile(); await screen.findByText("Reviewed career wording."); expect(vi.mocked(fetch).mock.calls.filter(([url]) => String(url).includes("insights/dashboard"))).toHaveLength(1); const headings = screen.getAllByRole("heading", { level: 3 }).map((heading) => heading.textContent); expect(headings.indexOf("Career")).toBeLessThan(headings.indexOf("Wealth")); expect(headings.indexOf("Wealth")).toBeLessThan(headings.indexOf("Education")); expect(screen.getAllByText("No approved reading is available for this area yet.").length).toBeGreaterThan(0); expect(screen.getByText("Available chart facts are not sufficient to evaluate the reviewed rules for this area.")).toBeInTheDocument(); expect(screen.getByText("No approved production rule is available for this area. No interpretation is shown.")).toBeInTheDocument(); expect(screen.getByText("Could not evaluate · UNKNOWN")).toBeInTheDocument(); expect(screen.getAllByText("Rule did not match · FALSE").length).toBeGreaterThan(0); expect(screen.queryByText(/negative chart conclusion/i)).not.toBeInTheDocument(); expect(screen.getAllByText("View the sources and method")[0].closest("details")).not.toHaveAttribute("open"); });
  it("keeps the chart and period landmarks and all governed quick prompts accessible", async () => { await profile(); expect(screen.getByText("Where you are in time")).toBeInTheDocument(); expect(screen.getByText(/not automatic predictions/i)).toBeInTheDocument(); ["Career", "Wealth", "Education", "Business", "Children", "Spirituality", "Travel", "Friends"].forEach((prompt) => expect(screen.getByRole("button", { name: prompt })).toBeInTheDocument()); expect(screen.getByText("Approved reading")).toBeInTheDocument(); expect(screen.getByText("Deterministic chart calculation")).toBeInTheDocument(); });
  it("renders a supplied Senior Astrologer narrative with collapsed provenance", async () => { await profile(); vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse({ context, routing: { status: "routable", intents: [selection().question_intent], issues: [] }, selections: [selection()], answers: [{ answer: "Your D1 chart contains reviewed contextual evidence relevant to Career.", referenced_evidence_item_ids: ["career-1"], timing_answered: false, corpus_limitation: false, interpretation_contract_sha256: "a".repeat(64), manifest_id: "jyotish.production.cumulative", manifest_version: "v10", narrative: { summary: "A validated Senior Astrologer summary.", explanation: "A validated explanation.", question_relevance: "This is relevant to your career question." }, why_it_applies: ["Your D1 tenth-house lord is placed in the ninth house."], reviewed_interpretations: ["Approved reviewed source wording."], limitations: ["This evidence does not establish a specific profession."], evidence: [{ placement_explanation: "Your D1 tenth-house lord is placed in the ninth house.", reviewed_statement: "Approved reviewed source wording.", question_framing: "This placement is being considered only as contextual natal evidence for career matters.", source_work: "BPHS", source_section: "Verse 77", chart_scope: "D1/Rashi", posture: "static/contextual", domain: "career" }] }] }) } as Response); fireEvent.click(screen.getByRole("button", { name: "Career" })); fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" })); await screen.findByText("How AstroAtul understood your question"); expect(screen.getByText("A validated Senior Astrologer summary.")).toBeInTheDocument(); expect(screen.getByText("Why this applies")).toBeInTheDocument(); expect(screen.getByText("Reviewed interpretation")).toBeInTheDocument(); expect(screen.getByText("What this does not establish")).toBeInTheDocument(); const details = screen.getAllByText("View the sources and method").at(-1)?.closest("details"); expect(details).not.toHaveAttribute("open"); fireEvent.click(screen.getAllByText("View the sources and method").at(-1)!); expect(screen.getByText("Source work")).toBeInTheDocument(); expect(screen.queryByText("bphs.rule@v1")).not.toBeInTheDocument(); });
  it("shows intentional no-evidence and timing-unavailable states", async () => { await profile(); const empty = { ...selection([]), capability_summary: { timing_requested: true, timing_answerability_established: false, has_matched_evidence: false } }; vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse({ context, routing: { status: "routable", intents: [empty.question_intent], issues: [] }, selections: [empty], answers: [{ answer: "No approved reading is available for this area yet. No approved timing rule applies to this answer.", referenced_evidence_item_ids: [], timing_answered: false, corpus_limitation: true, interpretation_contract_sha256: "d".repeat(64), manifest_id: "jyotish.production.cumulative", manifest_version: "v10", limitations: [] }] }) } as Response); fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "When?" } }); fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" })); await waitFor(() => expect(screen.getByText("Timing")).toBeInTheDocument()); expect(screen.getByText("No approved timing rule applies to this answer.")).toBeInTheDocument(); });
  it("shows the factual no-timing-rule line for a non-Career timing question in the Timing section", async () => { await profile(); const empty = { ...selection([]), capability_summary: { timing_requested: true, timing_answerability_established: false, has_matched_evidence: false } }; vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse({ context, routing: { status: "routable", intents: [empty.question_intent], issues: [] }, selections: [empty], answers: [{ answer: "No approved reading is available for this area yet. No reviewed timing rule is available for this area.", referenced_evidence_item_ids: [], timing_answered: false, corpus_limitation: true, interpretation_contract_sha256: "d".repeat(64), manifest_id: "jyotish.production.cumulative", manifest_version: "v10", limitations: [] }] }) } as Response); fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "When?" } }); fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" })); await waitFor(() => expect(screen.getByText("Timing")).toBeInTheDocument()); expect(screen.getByText("No reviewed timing rule is available for this area.")).toBeInTheDocument(); });
  it("calls analyze and shows a visible failure without inventing interpretation", async () => { await profile(); vi.mocked(fetch).mockResolvedValueOnce({ ok: false, json: async () => ({ detail: "Analysis unavailable" }) } as Response); fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "Career?" } }); fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" })); await screen.findByText("We couldn’t answer that question right now."); expect(vi.mocked(fetch).mock.calls.some(([url]) => String(url).includes("/api/v1/consultation"))).toBe(true); expect(screen.queryByText("Interpretation layer not enabled yet.")).not.toBeInTheDocument(); });
  it("keeps the corpus-limit message primary", async () => { await profile(); const health = { ...selection([]), question_intent: { intent_id: "intent-health", domain: "health", shape: "descriptive", temporal_intent: "timeless", requires_timing: false } }; vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse({ context, routing: { status: "routable", intents: [health.question_intent], issues: [] }, selections: [health], answers: [{ answer: "No approved reading is available for this area yet.", referenced_evidence_item_ids: [], timing_answered: false, corpus_limitation: true, interpretation_contract_sha256: "b".repeat(64), manifest_id: "jyotish.production.cumulative", manifest_version: "v10", limitations: [] }] }) } as Response); fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "Health?" } }); fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" })); await screen.findAllByText("No approved reading is available for this area yet."); expect(screen.getByRole("heading", { name: "Overview", level: 4 })).toBeInTheDocument(); expect(screen.queryByText("AstroAtul answer")).not.toBeInTheDocument(); expect(screen.queryByText("Advanced provenance")).not.toBeInTheDocument(); });
  it("continues to distinguish UNKNOWN from no-match", async () => { await profile(); const unknown = { ...evidence, evaluation_status: "unknown", rule_id: "bphs.unknown" }; const unknownSelection = { ...selection([]), relevant_unknown: [unknown], capability_summary: { timing_requested: false, timing_answerability_established: false, has_matched_evidence: false } }; vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse({ context, routing: { status: "routable", intents: [unknownSelection.question_intent], issues: [] }, selections: [unknownSelection], answers: [{ answer: "No approved reading is available for this area yet.", referenced_evidence_item_ids: [], timing_answered: false, corpus_limitation: true, interpretation_contract_sha256: "c".repeat(64), manifest_id: "jyotish.production.cumulative", manifest_version: "v10", limitations: ["Some reviewed rules for this area could not be evaluated because the required chart facts were not available."] }] }) } as Response); fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "What is unresolved?" } }); fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" })); await screen.findByText("What this does not establish"); expect(screen.getByText("Some reviewed rules for this area could not be evaluated because the required chart facts were not available.")).toBeInTheDocument(); fireEvent.click(screen.getAllByText("View the sources and method").at(-1)!); expect(screen.getByText(/UNKNOWN is not treated as a negative conclusion/)).toBeInTheDocument(); });

  it("keeps a two-turn consultation and clears it on request", async () => {
    await profile();
    const firstAnalysis = {
      context,
      routing: { status: "routable", intents: [selection().question_intent], issues: [] },
      selections: [selection()],
      answers: [{ answer: "Reviewed contextual Career evidence.", referenced_evidence_item_ids: ["career-1"], timing_answered: false, corpus_limitation: false, interpretation_contract_sha256: "a".repeat(64), manifest_id: "production", manifest_version: "v1", limitations: [] }],
    };
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse(firstAnalysis) } as Response);
    fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "How is my career?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await screen.findByText("Reviewed contextual Career evidence.");
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({
      state: { consultation_id: "test-consultation", turn_id: "second" },
      analysis: null, reply: "The approved placement supports only static context.", status: "answered",
      source_references: ["BPHS, verse 87"], resolved_claim_ids: ["career-claim"],
    }) } as Response);
    fireEvent.change(screen.getByLabelText("Ask a follow-up"), { target: { value: "Why did you say that?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await screen.findByText("The approved placement supports only static context.");
    expect(screen.getByRole("log")).toHaveTextContent("How is my career?");
    expect(screen.getByRole("log")).toHaveTextContent("Why did you say that?");
    const consultationCalls = vi.mocked(fetch).mock.calls.filter(([url]) => String(url).includes("/api/v1/consultation"));
    const secondBody = JSON.parse(String((consultationCalls[1][1] as RequestInit).body));
    expect(secondBody.consultation_id).toBe("test-consultation");
    fireEvent.click(screen.getByRole("button", { name: "New Consultation" }));
    expect(screen.queryByRole("log")).not.toBeInTheDocument();
  });

  it("keeps five consecutive questions and answers in one chronological consultation", async () => {
    await profile();
    fireEvent.click(screen.getByRole("link", { name: "Consultation" }));
    expect(document.querySelector(".integrated-app")).toHaveAttribute("data-consultation-view", "true");
    expect(screen.getByRole("link", { name: "Consultation" })).toHaveAttribute("aria-current", "page");
    const questions = [
      "How will my career be in 2027?",
      "Why did you say that?",
      "Which Dasha applies?",
      "What about next year?",
      "Is next year better?",
    ];
    const answers = [
      "Reviewed career context for 2027.",
      "The reviewed career claim supports that context.",
      "Calculated Vimshottari periods apply to the requested range.",
      "Reviewed career context for the next year.",
      "The evidence does not establish that one year is better.",
    ];
    const firstAnalysis = {
      context,
      routing: { status: "routable", intents: [selection().question_intent], issues: [] },
      selections: [selection()],
      answers: [{ answer: answers[0], referenced_evidence_item_ids: ["career-1"], timing_answered: false, corpus_limitation: false, interpretation_contract_sha256: "a".repeat(64), manifest_id: "production", manifest_version: "v1", limitations: [] }],
    };
    for (let index = 0; index < questions.length; index += 1) {
      vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({
        state: { consultation_id: "five-turn-session", turn_id: `turn-${index + 1}` },
        analysis: index === 0 ? firstAnalysis : null,
        reply: index === 0 ? null : answers[index],
        status: "answered",
        source_references: index === 1 ? ["BPHS, career source"] : index === 2 ? ["Vimshottari period source"] : [],
        resolved_claim_ids: index === 1 ? ["career-claim"] : [],
      }) } as Response);
      fireEvent.change(screen.getByLabelText(index === 0 ? "Your astrology question" : "Ask a follow-up"), { target: { value: questions[index] } });
      fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
      await screen.findByText(answers[index]);
      expect(screen.getByLabelText("Ask a follow-up")).toBeInTheDocument();
    }
    const turns = within(screen.getByRole("log", { name: "Consultation conversation" })).getAllByRole("article").filter((article) => article.classList.contains("consultation-turn"));
    expect(turns).toHaveLength(5);
    turns.forEach((turn, index) => { expect(turn).toHaveTextContent(questions[index]); expect(turn).toHaveTextContent(answers[index]); });
    expect(turns[0]).not.toHaveTextContent("BPHS, career source");
    expect(turns[1]).toHaveTextContent("BPHS, career source");
    expect(turns[2]).toHaveTextContent("Vimshottari period source");
    expect(turns[3]).not.toHaveTextContent("Vimshottari period source");
    const calls = vi.mocked(fetch).mock.calls.filter(([url]) => String(url).includes("/api/v1/consultation"));
    expect(calls).toHaveLength(5);
    calls.slice(1).forEach(([, options]) => expect(JSON.parse(String((options as RequestInit).body)).consultation_id).toBe("five-turn-session"));
    fireEvent.click(screen.getByRole("link", { name: "Kundli" }));
    expect(document.querySelector(".integrated-app")).toHaveAttribute("data-consultation-view", "false");
    fireEvent.click(screen.getByRole("link", { name: "Consultation" }));
    expect(within(screen.getByRole("log", { name: "Consultation conversation" })).getAllByRole("article").filter((article) => article.classList.contains("consultation-turn"))).toHaveLength(5);
  });

  it("clears the old conversation when the birth profile changes", async () => {
    await profile();
    const analysis = { context, routing: { status: "routable", intents: [selection().question_intent], issues: [] }, selections: [selection()], answers: [{ answer: "Old profile answer.", referenced_evidence_item_ids: [], timing_answered: false, corpus_limitation: false, interpretation_contract_sha256: "a".repeat(64), manifest_id: "production", manifest_version: "v1", limitations: [] }] };
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse(analysis) } as Response);
    fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "Career?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await screen.findByText("Old profile answer.");
    fireEvent.click(screen.getByText("Edit birth details"));
    fireEvent.change(screen.getByLabelText("Date of Birth"), { target: { value: "1991-01-15" } });
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({ ...context, birth_input: { ...context.birth_input, birth_date: "1991-01-15" } }) } as Response);
    // NEXT-V150: the chart page asks for the Dasha timeline first.
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({ mahadashas: [], as_of_in_cycle: true }) } as Response);
    // NEXT-V180: and for "In short" of the chart and the timeline.
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({ chart: [], dasha: [] }) } as Response);
    // NEXT-V160: then for the house lords.
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({ lords: [], lead: "", note: "" }) } as Response);
    // NEXT-YOGAS-01: the chart page asks for the yogas before the dashboard insights.
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({ yogas: [], notes: [], sources: [], readings: [], lead: "" }) } as Response);
    // NEXT-TRANSITS-01: then "Transits now", then the dashboard insights.
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({ highlighted: [], planets: [], notes: [], readings: [], lead: "" }) } as Response);
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => dashboard } as Response);
    fireEvent.click(screen.getByRole("button", { name: "Create My Horoscope" }));
    await waitFor(() => expect(screen.queryByRole("log")).not.toBeInTheDocument());
    expect(screen.queryByText("Old profile answer.")).not.toBeInTheDocument();
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse(analysis) } as Response);
    fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "Career for this profile?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await screen.findByText("Old profile answer.");
    const calls = vi.mocked(fetch).mock.calls.filter(([url]) => String(url).includes("/api/v1/consultation"));
    const body = JSON.parse(String((calls.at(-1)![1] as RequestInit).body));
    expect(body.birth_input.birth_date).toBe("1991-01-15");
    expect(body.consultation_id).toBeUndefined();
  });

  it("recovers from a missing process-local consultation without remembered history", async () => {
    await profile();
    const firstAnalysis = {
      context,
      routing: { status: "routable", intents: [selection().question_intent], issues: [] },
      selections: [selection()],
      answers: [{ answer: "Reviewed Career context.", referenced_evidence_item_ids: [], timing_answered: false, corpus_limitation: false, interpretation_contract_sha256: "a".repeat(64), manifest_id: "production", manifest_version: "v1", limitations: [] }],
    };
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse(firstAnalysis) } as Response);
    fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "How is my career?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await screen.findByText("Reviewed Career context.");
    vi.mocked(fetch).mockResolvedValueOnce({ ok: false, status: 409, json: async () => ({ detail: "Previous consultation is no longer available. Start a new consultation." }) } as Response);
    fireEvent.change(screen.getByLabelText("Ask a follow-up"), { target: { value: "Why did you say that?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await screen.findByText("Previous consultation is no longer available. Start a new consultation.");
    expect(screen.getByLabelText("Ask a follow-up")).toBeDisabled();
    expect(screen.getByText("Session ended")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "New Consultation" }));
    expect(screen.queryByRole("log")).not.toBeInTheDocument();
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => consultationResponse(firstAnalysis) } as Response);
    fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "How is my career?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await screen.findByText("Reviewed Career context.");
    const calls = vi.mocked(fetch).mock.calls.filter(([url]) => String(url).includes("/api/v1/consultation"));
    const body = JSON.parse(String((calls.at(-1)![1] as RequestInit).body));
    expect(body.consultation_id).toBeUndefined();
  });
  it("remembers the provisional toggle and sends include_provisional only when it is on, where there are drafts", async () => {
    drafts = 2;
    await profile();
    const toggle = screen.getByRole("switch", { name: "Show provisional interpretations (beta)" });
    expect(toggle).not.toBeChecked();
    const answer = consultationResponse({ context, routing: { status: "routable", intents: [selection().question_intent], issues: [] }, selections: [selection()], answers: [] });
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => answer } as Response);
    fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "Spirituality?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await waitFor(() => expect(vi.mocked(fetch).mock.calls.filter(([url]) => String(url).includes("/api/v1/consultation"))).toHaveLength(1));
    const bodies = () => vi.mocked(fetch).mock.calls.filter(([url]) => String(url).includes("/api/v1/consultation")).map(([, init]) => JSON.parse(String((init as RequestInit).body)));
    expect(bodies()[0]).not.toHaveProperty("include_provisional");
    fireEvent.click(toggle);
    expect(window.localStorage.getItem("jyotai-show-provisional")).toBe("on");
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => ({ ...answer, state: { consultation_id: "test-consultation", turn_id: "second" } }) } as Response);
    fireEvent.change(screen.getByLabelText("Ask a follow-up"), { target: { value: "Spirituality?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    await waitFor(() => expect(bodies()).toHaveLength(2));
    expect(bodies()[1].include_provisional).toBe(true);
  });
  it("shows no provisional switch while there are no drafts, and an earlier \"on\" asks for nothing (NEXT-POLISH)", async () => {
    window.localStorage.setItem("jyotai-show-provisional", "on");
    await profile();
    expect(screen.queryByRole("switch")).toBeNull();
    expect(screen.queryByText(/provisional interpretations|none at the moment/i)).toBeNull();
    const answer = consultationResponse({ context, routing: { status: "routable", intents: [selection().question_intent], issues: [] }, selections: [selection()], answers: [] });
    vi.mocked(fetch).mockResolvedValueOnce({ ok: true, json: async () => answer } as Response);
    fireEvent.change(screen.getByLabelText("Your astrology question"), { target: { value: "Spirituality?" } });
    fireEvent.click(screen.getByRole("button", { name: "Ask AstroAtul" }));
    const sent = () => vi.mocked(fetch).mock.calls.filter(([url]) => String(url).includes("/api/v1/consultation"));
    await waitFor(() => expect(sent()).toHaveLength(1));
    expect(JSON.parse(String((sent()[0][1] as RequestInit).body))).not.toHaveProperty("include_provisional");
  });

});
