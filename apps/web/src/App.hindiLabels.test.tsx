import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { NorthIndianChart } from "./components/NorthIndianChart";
import type { Chart } from "./lib/contracts";
import { setCurrentLanguage, t } from "./lib/i18n";
import { quoteText } from "./lib/labels";

const LATIN = /[A-Za-z]{2,}/;

const chart = {
  methodology: { chart_type: "D1/Rashi" },
  houses: Array.from({ length: 12 }, (_, index) => ({ number: index + 1, sign: ["gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces", "aries", "taurus"][index] })),
  planets: [],
} as unknown as Chart;

afterEach(() => { cleanup(); setCurrentLanguage("en"); });

describe("NEXT-V184: the labels that were English on a Hindi page", () => {
  it("shows the chart card's eyebrow, Lagna mark and name in Hindi", () => {
    setCurrentLanguage("hi");
    const { container } = render(<NorthIndianChart chart={chart} title="लग्न कुंडली" />);
    expect(container.querySelector(".eyebrow")?.textContent).toBe("गणना की गई कुंडली · D1/राशि");
    expect(container.querySelector(".kundli-ascendant")?.textContent).toBe("लग्न");
    expect(container.querySelector("svg")?.getAttribute("aria-label")).not.toMatch(LATIN);
  });

  it("keeps the English card as it was", () => {
    const { container } = render(<NorthIndianChart chart={chart} title="Lagna Kundli" />);
    expect(container.querySelector(".eyebrow")?.textContent).toBe("Calculated chart · D1/Rashi");
    expect(container.querySelector(".kundli-ascendant")?.textContent).toBe("ASC");
    expect(screen.getByLabelText("North Indian style Lagna Kundli, Lagna Kundli. All labels use supplied backend house and sign placements.")).toBeTruthy();
  });

  // Codes the API sends: the dictionary test reads only literals in t(), so each is listed here.
  it.each([
    "MATCH", "NO_MATCH", "NO_MATCH/FALSE", "UNKNOWN", "NOT_EVALUATED", "UNSUPPORTED",
    "true", "false", "unknown", "unsupported", "domain_mismatch", "static/contextual",
    "REVIEWED TIMING CONTEXT", "NATAL CONTEXT ONLY", "FACTS ONLY",
    "SAME_PLANET", "SAME_HOUSE", "SAME_PERIOD", "Vimshottari Mahadasha",
    "Vimshottari Moon Mahadasha / Venus Antardasha", "High", "Medium", "Low",
    "Rule", "Source", "Verse / locator", "Original text", "Interpretive reasoning", "Conventions used",
    "Confidence", "Author", "Status", "Transcription notes", "Facts",
  ])("has Hindi for %s", (code) => {
    setCurrentLanguage("hi");
    expect(t(code)).not.toMatch(LATIN);
    setCurrentLanguage("en");
    expect(t(code)).toBe(code);
  });

  it("names the Hindi part of a quotation in the page's language", () => {
    expect(quoteText("श्लोक (Hindi: अर्थ)")).toBe("श्लोक (Hindi: अर्थ)");
    setCurrentLanguage("hi");
    expect(quoteText("श्लोक (Hindi: अर्थ)")).toBe("श्लोक (हिंदी: अर्थ)");
  });
});
