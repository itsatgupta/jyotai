import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { BirthInput, TransitShown, TransitsResponse } from "../lib/contracts";
import { TRANSITS_HEADING, TRANSITS_UNAVAILABLE, TransitsSection } from "./Transits";

// NEXT-TRANSITS-01: a synthetic birth and a synthetic response, shaped as the API sends it.
const birth: BirthInput = { birth_date: "1990-01-21", birth_time: "12:00:00", timezone: "Asia/Kolkata", latitude: 28.61, longitude: 77.21 };
const planet = (body: string, name: string, sign: string, lagna: number, moon: number, extra: Partial<TransitShown> = {}): TransitShown => ({
  body, name, sign, degree_in_sign_dms: "13°46′", nakshatra: "Uttara Bhadrapada", pada: 4, retrograde: false, house_from_lagna: lagna, house_from_moon: moon,
  entered_on: "29 Mar 2025", entered_from: "Aquarius", entered_at_utc: "2025-03-29T16:14:42+00:00", leaves_on: "3 Jun 2027", leaves_for: "Aries", leaves_at_utc: "2027-06-02T23:58:16+00:00",
  line: `${name} is in ${sign}: your ${lagna}th house from the Lagna and the ${moon}th sign from your Moon.`, ...extra,
});
export const transits: TransitsResponse = {
  response_version: "transits-response-v1",
  calculation_version: "gochara-v1",
  instant_utc: "2026-12-20T06:30:00+00:00",
  date_label: "20 Dec 2026",
  timezone: "Asia/Kolkata",
  natal_lagna_sign: "Aries",
  natal_moon_sign: "Scorpio",
  lead: "Where each planet is moving on 20 Dec 2026, as calculated facts: its sign, the house that sign is counted from your Lagna and from your Moon, and the dates it entered the sign and leaves it.",
  highlighted: [
    planet("saturn", "Saturn", "Pisces", 12, 5, { moon_line: "Saturn is moving through the 5th sign from your Moon, from 29 Mar 2025 to 3 Jun 2027." }),
    planet("jupiter", "Jupiter", "Leo", 5, 10, { retrograde: true, moon_line: "Jupiter is moving through the 10th sign from your Moon, from 31 Oct 2026 to 25 Jan 2027." }),
  ],
  planets: [planet("sun", "The Sun", "Sagittarius", 9, 2), planet("rahu", "Rahu", "Capricorn", 10, 3, { retrograde: true })],
  notes: ["AstroAtul shows where the planets are moving as calculated facts. It gives no verdict or advice on any transit, and the order of the planets says nothing about any of them."],
  plain_words: { template_version: "transits-panel-v1", label: "Prepared by AstroAtul from the transits above with fixed texts, without AI; the calculated facts are the source of truth.", model_id: "none", paragraphs: [
    { topic: "basis", text: "Your Lagna is Aries and your Moon is in Scorpio in your birth chart." },
    { topic: "sign", heading: "Pisces: Saturn", text: "Counting from Aries as the 1st, Pisces is the 12th; counting from Scorpio as the 1st, it is the 5th." },
  ] },
  interpretation_release: "jyotish.transit.interpretation@v1",
  readings: [],
};

describe("Transits now", () => {
  let bodies: Record<string, unknown>[] = [];
  beforeEach(() => {
    bodies = [];
    vi.stubGlobal("fetch", vi.fn((url: string, init: RequestInit) => {
      if (url.endsWith("/api/v1/transits")) bodies.push(JSON.parse(String(init.body)));
      return Promise.resolve({ ok: true, json: async () => transits });
    }));
  });
  afterEach(() => { vi.unstubAllGlobals(); });

  it("shows today's transits, Saturn and Jupiter first, with each planet's houses and dates", async () => {
    render(<TransitsSection birth={birth} />);
    expect(screen.getByRole("heading", { name: TRANSITS_HEADING })).toBeInTheDocument();
    expect(screen.getByText("Calculating the transits…")).toBeInTheDocument();
    await screen.findByText(transits.lead);
    expect(bodies).toEqual([{ birth_input: birth }]); // today: no date sent
    const [first, second] = document.querySelectorAll<HTMLElement>(".transits-list");
    expect(within(first).getAllByRole("listitem").map((item) => item.dataset.body)).toEqual(["saturn", "jupiter"]);
    expect(within(second).getAllByRole("listitem").map((item) => item.dataset.body)).toEqual(["sun", "rahu"]);
    expect(screen.getByRole("heading", { name: "Saturn and Jupiter" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "The other planets" })).toBeInTheDocument();
    const saturn = within(first).getAllByRole("listitem")[0];
    expect(within(saturn).getByText(transits.highlighted[0].moon_line!)).toBeInTheDocument();
    expect(saturn).toHaveTextContent("From your Lagna: 12th · From your Moon: 5th · Entered: 29 Mar 2025 · Leaves: 3 Jun 2027");
    // A retrograde planet is marked; Rahu and Ketu are not (backward is their usual motion).
    expect(within(first).getAllByRole("listitem")[1]).toHaveTextContent("Leo 13°46′ ℞");
    expect(within(second).getAllByRole("listitem")[1]).not.toHaveTextContent("℞");
    expect(screen.getByText("In plain words")).toBeInTheDocument();
    expect(document.querySelectorAll(".plain-words")).toHaveLength(0);
    expect(document.querySelectorAll(".transits-plain-words [data-topic=sign]")).toHaveLength(1);
    expect(document.body.textContent).not.toMatch(/dosha|remed|beware|\bbad\b|\bgood\b/i);
  });

  it("asks for a chosen date, and goes back to today", async () => {
    render(<TransitsSection birth={birth} />);
    await screen.findByText(transits.lead);
    fireEvent.change(screen.getByLabelText("Date"), { target: { value: "2027-10-20" } });
    fireEvent.click(screen.getByRole("button", { name: "Show transits" }));
    await waitFor(() => expect(bodies.at(-1)).toEqual({ birth_input: birth, date: "2027-10-20" }));
    fireEvent.click(screen.getByRole("button", { name: "Today" }));
    await waitFor(() => expect(bodies.at(-1)).toEqual({ birth_input: birth }));
    expect(screen.getByLabelText("Date")).toHaveValue("");
  });

  it("says so when the transits cannot be loaded", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve({ ok: true, json: async () => ({ unexpected: true }) })));
    render(<TransitsSection birth={birth} />);
    expect(await screen.findByText(TRANSITS_UNAVAILABLE)).toBeInTheDocument();
  });
});
