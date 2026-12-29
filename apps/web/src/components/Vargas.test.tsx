import { render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { ConsultationSection, Context, VargaInAnswer, VargasResponse } from "../lib/contracts";
import { DOMAIN_SECTION_HEADINGS } from "./sectionHeadings";
import { Workspace } from "./Workspace";
import { VARGA_COLUMNS, VARGA_WALKTHROUGH_HEADING, VARGAS_UNAVAILABLE, VargaChartPanel, VargasInAnswer } from "./Vargas";

// NEXT-VARGAS-01: a synthetic response, shaped as the API sends it (1990-01-21 12:00 New Delhi).
const point = (body: string, d1_sign: string, d1_degree: string, part_number: number, parts: number, sign: string, house_number: number, same_sign = false, hora?: "sun" | "moon") =>
  ({ body, d1_sign, d1_degree, part_number, parts, sign, house_number, same_sign, ...(hora ? { hora } : {}) });
const method7 = "The D7 (Saptamsha) divides each sign into seven equal parts of 4°17′08″ (30° divided by 7). In an odd sign (Aries, Gemini, Leo, Libra, Sagittarius and Aquarius) the parts are counted from the sign itself; in an even sign (Taurus, Cancer, Virgo, Scorpio, Capricorn and Pisces) they are counted from the 7th sign from it. The sign the count starts from is the 1st.";
const houses = (first: number) => Array.from({ length: 12 }, (_, index) => ({ number: index + 1, sign: ["aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"][(first + index) % 12] }));
export const vargas: VargasResponse = {
  response_version: "vargas-response-v1",
  calculation_version: "vargas-v2",
  lead: "Four divisional charts besides the D9 and D10, each calculated from your D1.",
  charts: [
    { chart_type: "d2", name: "D2 (Hora)", method: "The D2 (Hora) halves each sign.", source_ids: ["bphs.hi.shodashavarga.v4-5"], lagna: point("lagna", "aries", "10°53′", 1, 2, "leo", 1, false, "sun"), planets: [point("sun", "capricorn", "07°13′", 1, 2, "cancer", 12, false, "moon")], houses: houses(4), readings: [] },
    { chart_type: "d7", name: "D7 (Saptamsha)", method: method7, source_ids: ["bphs.hi.shodashavarga.v9"], lagna: point("lagna", "aries", "10°53′43″", 3, 7, "gemini", 1), planets: [point("sun", "capricorn", "07°13′53″", 2, 7, "leo", 3), point("jupiter", "gemini", "09°00′03″", 3, 7, "leo", 3)], houses: houses(2), readings: [],
      plain_words: { template_version: "vargas-panel-v1", label: "Prepared by AstroAtul from the positions above with fixed texts, without AI; the calculated positions are the source of truth.", model_id: "none", chart_type: "d7", paragraphs: [
        { topic: "method", text: method7 },
        { topic: "point", body: "lagna", text: "Your Lagna is at 10°53′43″ in Aries, an odd sign, in the 3rd part (08°34′17″ to 12°51′25″). Counting from the sign itself, Aries, the 3rd sign is Gemini, so your D7 Lagna is Gemini." },
        { topic: "pending", text: "What the D7 is read to mean awaits Pandit Shastri's review, so AstroAtul shows no reading of it." },
      ] } },
  ],
  notes: ["These are calculated positions: AstroAtul gives no verdict on a divisional chart and reads no meaning into it.", "The D7 is shown as positions only: AstroAtul does not read from it a child's sex, a count of children or whether children are to come."],
  sources: [
    { source_id: "bphs.hi.shodashavarga.v4-5", work: "Brihat Parashara Hora Shastra, the Hindi edition AstroAtul uses", locator: "षोडशवर्गाध्यायः, verses 4-5", quote: "सूर्येन्दोर्विषमे राशौ समे तद्विपरीतकम्॥४॥", cite: "BPHS (the Hindi edition एस्ट्रोअतुल uses), षोडशवर्गाध्यायः vv. 4-5, PDF p. 45" },
    { source_id: "bphs.hi.shodashavarga.v9", work: "Brihat Parashara Hora Shastra, the Hindi edition AstroAtul uses", locator: "षोडशवर्गाध्यायः, verse 9", quote: "सप्तमांशास्त्वोजगृहे गणनीया निजेशतः।", cite: "BPHS (the Hindi edition एस्ट्रोअतुल uses), षोडशवर्गाध्यायः v.9, PDF p. 47" },
  ],
  interpretation_release: "jyotish.varga.interpretation@v1",
};

describe("Divisional charts D2, D4, D7, D24", () => {
  afterEach(() => { vi.unstubAllGlobals(); });

  it("shows a chart's method, verse, every point's part and sign, the notes and the walkthrough", () => {
    render(<VargaChartPanel result={vargas} tab="D7" />);
    const chart = document.querySelector('[data-varga="d7"]') as HTMLElement;
    expect(within(chart).getByText(method7, { selector: ".calculation-note p" })).toBeInTheDocument();
    expect(within(chart).getByText(/षोडशवर्गाध्यायः v\.9, PDF p\. 47/)).toBeInTheDocument();
    const rows = chart.querySelectorAll(".varga-row");
    expect([...rows].map((row) => row.getAttribute("data-body"))).toEqual(["lagna", "sun", "jupiter"]);
    expect(rows[0].textContent).toContain("Aries 10°53′43″");
    expect(rows[0].textContent).toContain("3rd of 7");
    expect(rows[0].textContent).toContain("Gemini");
    VARGA_COLUMNS.forEach((column) => expect(chart.querySelector(".varga-head")?.textContent).toContain(column));
    expect(screen.getByText(VARGA_WALKTHROUGH_HEADING)).toBeInTheDocument();
    expect(chart.querySelectorAll(".vargas-plain-words-paragraph")).toHaveLength(3);
    // The walkthrough has its own classes: the answer's panel stays the only .plain-words.
    expect(document.querySelector(".plain-words")).toBeNull();
    // No word naming a sex anywhere on the D7.
    expect(chart.textContent).not.toMatch(/\b(?:male|female|masculine|feminine|son|daughter|boy|girl)\b/i);
  });

  it("names the hora in the D2 and leaves the walkthrough out when the API sent none", () => {
    render(<VargaChartPanel result={vargas} tab="D2" />);
    const chart = document.querySelector('[data-varga="d2"]') as HTMLElement;
    expect(chart.textContent).toContain("First half · the Sun's hora");
    expect(chart.textContent).toContain("First half · the Moon's hora");
    expect(chart.querySelector(".vargas-plain-words")).toBeNull();
  });

  it("says the charts are unavailable when the response lacks the tab's chart", () => {
    render(<VargaChartPanel result={vargas} tab="D24" />);
    expect(screen.getByRole("status")).toHaveTextContent(VARGAS_UNAVAILABLE);
  });

  it("shows the walkthrough beside an answer only when the API sent one", () => {
    const beside: VargaInAnswer = { response_version: "varga-answer-v1", calculation_version: "vargas-v2", domain: "children", chart_type: "d7", name: "D7 (Saptamsha)", plain_words: vargas.charts[1].plain_words, readings: [], interpretation_release: "jyotish.varga.interpretation@v1" };
    const { container, rerender } = render(<VargasInAnswer result={beside} />);
    expect(container.querySelector(".vargas-in-answer details summary")).toHaveTextContent(VARGA_WALKTHROUGH_HEADING);
    rerender(<VargasInAnswer result={{ ...beside, plain_words: null }} />);
    expect(container.querySelector(".vargas-in-answer")).toBeNull();
  });

  it("gives each area's divisional chart its own heading", () => {
    const kind: ConsultationSection["kind"] = "varga_factors";
    expect(DOMAIN_SECTION_HEADINGS.wealth?.[kind]).toBe("Calculated D2 (Hora) factors");
    expect(DOMAIN_SECTION_HEADINGS.property?.[kind]).toBe("Calculated D4 (Chaturthamsha) factors");
    expect(DOMAIN_SECTION_HEADINGS.children?.[kind]).toBe("Calculated D7 (Saptamsha) factors");
    expect(DOMAIN_SECTION_HEADINGS.education?.[kind]).toBe("Calculated D24 (Chaturvimshamsha) factors");
  });

  it("fetches the charts once when a divisional tab is opened, and says so if they cannot be loaded", async () => {
    const birth_input = { birth_date: "1990-01-21", birth_time: "12:00:00", timezone: "Asia/Kolkata", latitude: 28.61, longitude: 77.21 };
    const context = { birth_input } as unknown as Context;
    const calls: string[] = [];
    vi.stubGlobal("fetch", vi.fn((url: string) => { calls.push(String(url)); return Promise.resolve({ ok: true, json: async () => vargas }); }));
    const { unmount } = render(<Workspace context={context} active="D7" onActiveChange={() => undefined} />);
    await waitFor(() => expect(document.querySelector('[data-varga="d7"]')).not.toBeNull());
    expect(calls.filter((url) => url.endsWith("/api/v1/vargas"))).toHaveLength(1);
    unmount();
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve({ ok: true, json: async () => ({ detail: "Not Found" }) })));
    render(<Workspace context={context} active="D24" onActiveChange={() => undefined} />);
    expect(await screen.findByRole("status")).toHaveTextContent(VARGAS_UNAVAILABLE);
  });
});
