import { render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { BirthInput, YogasResponse } from "../lib/contracts";
import { YOGAS_HEADING, YOGAS_SOURCES_HEADING, YogasInAnswer, YogasSection } from "./Yogas";

// NEXT-YOGAS-01: a synthetic birth and a synthetic response, shaped as the API sends it.
const birth: BirthInput = { birth_date: "1992-08-08", birth_time: "12:00:00", timezone: "Asia/Kolkata", latitude: 22.57, longitude: 88.36 };
export const yogas: YogasResponse = {
  response_version: "yogas-response-v1",
  calculation_version: "yogas-v1",
  lead: "Yogas whose condition is met in your D1 chart, as calculated facts: each shows the condition, how your chart meets it, and the planets and houses involved.",
  yogas: [
    { yoga_id: "raja:mercury+saturn", kind: "raja", family: "raja", name: "Raja yoga", family_name: "Raja yoga", condition: "A lord of a kendra (the 1st, 4th, 7th or 10th house) and a lord of a trikona (the 5th or 9th house), two different planets, are related: in the same sign, aspecting each other, or each in a sign the other rules.", met: "Mercury, lord of your 9th house, and Saturn, lord of your 4th and 5th houses, aspect each other from your 4th and 10th houses.", planets: ["mercury", "saturn"], houses: [4, 5, 9, 10], source_ids: ["bphs.hi.rajayogadi.v24"] },
    { yoga_id: "budhaditya:sun+mercury", kind: "budhaditya", family: "budhaditya", name: "Budhaditya yoga", family_name: "Budhaditya yoga", condition: "The Sun and Mercury are in the same sign.", met: "The Sun and Mercury are both in Cancer, your 10th house.", planets: ["sun", "mercury"], houses: [10], source_ids: [], source_note: "No verse naming this condition was found in the BPHS edition AstroAtul uses or in Phaladeepika (chapters 6 and 7); it is the condition commonly given, and on 25 Dec 2026 Pandit Shastri approved it as AstroAtul checks it." },
    { yoga_id: "sasa:saturn", kind: "sasa", family: "pancha_mahapurusha", name: "Sasa yoga", family_name: "Pancha Mahapurusha yoga", condition: "Saturn is in its own sign or its exaltation sign, and in a kendra from the Lagna (the 1st, 4th, 7th or 10th house).", met: "Saturn is in Capricorn, its own sign, in your 4th house, a kendra from the Lagna.", planets: ["saturn"], houses: [4], source_ids: ["bphs.en.ch75.v1-2"] },
  ],
  notes: [
    "AstroAtul checks only the condition shown. It gives no verdict on any yoga, does not weigh the other factors some texts add (such as combustion), and lists the yogas in a fixed order by kind; the order says nothing about any yoga.",
    "What each yoga is traditionally read to mean is with the expert reviewer, Pandit Shastri, and is not shown until he approves it.",
  ],
  sources: [
    { source_id: "bphs.hi.rajayogadi.v24", work: "Brihat Parashara Hora Shastra, the Hindi edition AstroAtul uses", locator: "राजयोगादिफलाध्यायः, verse 24; PDF p. 219 (printed p. 221)", quote: "लक्ष्मीस्थानं त्रिकोणं च विष्णुस्थानं च केन्द्रकम्।", cite: "BPHS (the Hindi edition एस्ट्रोअतुल uses), राजयोगादिफलाध्यायः v.24, PDF p. 219" },
    { source_id: "bphs.en.ch75.v1-2", work: "Brihat Parashara Hora Sastra, English text", locator: "Ch. 75, verses 1-2", quote: "When Mangal, Budh, Guru, Sukr and Sani, being in their own, or exaltation Rasi, be in Kendra to Lagn ...", url: "https://archive.org/stream/ParasharaHoraSastra/x", cite: "BPHS Ch. 75 vv. 1-2 (Santhanam numbering)" },
  ],
  plain_words: { template_version: "yogas-panel-v1", label: "Prepared by AstroAtul from the yogas above with fixed texts, without AI; the calculated facts are the source of truth.", model_id: "none", paragraphs: [
    { topic: "lagna", text: "Your Lagna is Libra, so your houses are counted from Libra by whole signs, Libra being the 1st." },
    { topic: "yoga", yoga_id: "sasa:saturn", heading: "Sasa yoga: Saturn", text: "Saturn rules Capricorn and Aquarius and is exalted in Libra." },
  ] },
  interpretation_release: "jyotish.yoga.interpretation@v1",
  readings: [],
};

describe("Yogas in your chart", () => {
  let calls: string[] = [];
  beforeEach(() => {
    calls = [];
    vi.stubGlobal("fetch", vi.fn((url: string) => { calls.push(url); return Promise.resolve({ ok: true, json: async () => yogas }); }));
  });
  afterEach(() => { vi.unstubAllGlobals(); });

  it("shows each yoga's condition, how the chart meets it, the planets, houses and source", async () => {
    render(<YogasSection birth={birth} />);
    expect(screen.getByRole("heading", { name: YOGAS_HEADING })).toBeInTheDocument();
    await screen.findByText(yogas.yogas[0].met);
    expect(calls.some((url) => url.endsWith("/api/v1/yogas"))).toBe(true);
    const list = document.querySelector<HTMLElement>(".yogas-list");
    expect(list).not.toBeNull();
    const items = within(list as HTMLElement).getAllByRole("listitem");
    expect(items).toHaveLength(3);
    expect(within(items[0]).getByText(yogas.yogas[0].met)).toBeInTheDocument();
    expect(within(items[0]).getByText(/4th, 5th, 9th, 10th/)).toBeInTheDocument();
    expect(within(items[0]).getByText(/राजयोगादिफलाध्यायः v\.24/)).toBeInTheDocument();
    // A condition with no verse located says so instead of a citation.
    expect(within(items[1]).getByText(/No verse naming this condition was found/)).toBeInTheDocument();
    expect(within(items[2]).getByRole("heading", { name: /Sasa yoga · Pancha Mahapurusha yoga/ })).toBeInTheDocument();
    expect(screen.getByText("In plain words")).toBeInTheDocument();
    // Its own classes: the answer's "In plain words" panel stays the only .plain-words.
    expect(document.querySelectorAll(".plain-words")).toHaveLength(0);
    expect(document.querySelectorAll(".yogas-plain-words [data-topic=yoga]")).toHaveLength(1);
    expect(screen.getByText(YOGAS_SOURCES_HEADING)).toBeInTheDocument();
    const text = document.body.textContent?.toLowerCase() ?? "";
    for (const word of ["strong", "weak", "powerful", "rank", "cancel", "kemadruma", "daridra", "shakata"]) expect(text).not.toContain(word);
  });

  it("shows nothing beside an answer without yogas, and the list beside one with them", () => {
    const { container, rerender } = render(<YogasInAnswer result={undefined} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<YogasInAnswer result={{ ...yogas, domain: "career", lead: "The Raja yogas whose condition is met in your D1 chart.", yogas: [yogas.yogas[0]], plain_words: null }} />);
    expect(screen.getByRole("region", { name: YOGAS_HEADING })).toBeInTheDocument();
    expect(screen.getByText(yogas.yogas[0].met)).toBeInTheDocument();
    expect(screen.queryByText("In plain words")).not.toBeInTheDocument();
  });

  it("shows a notice when the API sends something that is not a yogas response", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve({ ok: true, json: async () => ({ d1: {} }) })));
    render(<YogasSection birth={birth} />);
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("The yogas are temporarily unavailable."));
  });
});
