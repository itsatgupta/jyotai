import { render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { BirthInput, DashaTimelineResponse, TimelineMahadasha } from "../lib/contracts";
import { setCurrentLanguage } from "../lib/i18n";
import { DashaTimeline, DashaTimelineList, TIMELINE_UNAVAILABLE } from "./DashaTimeline";

const LORDS = ["moon", "mars", "rahu", "jupiter", "saturn", "mercury", "ketu", "venus", "sun"];
const day = (year: number, month = 1) => new Date(Date.UTC(year, month - 1, 10)).toISOString();
// A synthetic timeline: ten-year Mahadashas from 1985, birth in 1990, today in 2026.
const mahadashas: TimelineMahadasha[] = LORDS.map((lord, index) => {
  const start = 1985 + index * 10;
  const status = start + 10 <= 2026 ? "completed" : start <= 2026 ? "current" : "upcoming";
  return {
    lord, start: day(start), end: day(start + 10), status, running_at_birth: index === 0,
    antardashas: LORDS.map((minor, step) => ({
      lord: minor, start: day(start + step), end: day(start + step + 1),
      status: start + step + 1 <= 2026 ? "completed" as const : start + step <= 2026 ? "current" as const : "upcoming" as const,
      running_at_birth: false, before_birth: start + step + 1 <= 1990,
    })),
  };
});
const timeline: DashaTimelineResponse = { response_version: "dasha-timeline-v1", calculation_version: "vimshottari-v1", birth_instant: day(1990, 5), as_of: day(2026, 6), timezone: "UTC", as_of_in_cycle: true, mahadashas };
const birth: BirthInput = { display_name: null, place_name: "Synthetic Town", birth_date: "1990-05-10", birth_time: "00:00:00", timezone: "UTC", latitude: 0, longitude: 0 };

const items = () => [...document.querySelectorAll<HTMLElement>(".timeline-mahadasha")];

describe("the full Dasha timeline (NEXT-V150)", () => {
  afterEach(() => { setCurrentLanguage("en"); vi.unstubAllGlobals(); });

  it("lists nine Mahadashas of nine Antardashas, one current at each level and the current one open", () => {
    render(<DashaTimelineList result={timeline} />);
    expect(items().map((item) => item.dataset.lord)).toEqual(LORDS);
    for (const item of items()) expect(item.querySelectorAll(".timeline-antardasha")).toHaveLength(9);
    const current = items().filter((item) => item.getAttribute("aria-current") === "date");
    expect(current.map((item) => item.dataset.lord)).toEqual(["saturn"]);
    expect(current[0].querySelector("details")).toHaveAttribute("open");
    expect(document.querySelectorAll(".timeline-mahadasha details[open]")).toHaveLength(1);
    expect(document.querySelectorAll(".timeline-antardasha[aria-current]")).toHaveLength(1);
    expect(within(items()[1]).getAllByText("Completed").length).toBeGreaterThan(0);
    expect(within(items()[8]).getAllByText("Upcoming")).toHaveLength(10);
  });

  it("starts the first Mahadasha at the birth and says when it began", () => {
    render(<DashaTimelineList result={timeline} />);
    expect(items()[0].querySelector("time")).toHaveAttribute("datetime", timeline.birth_instant);
    expect(screen.getByText("Already running at your birth; it began on Jan 10, 1985.")).toBeInTheDocument();
    expect(within(items()[0]).getAllByText("Before birth")).toHaveLength(5);
  });

  it("is in Hindi with Hindi planet names and dates", () => {
    setCurrentLanguage("hi");
    render(<DashaTimelineList result={timeline} />);
    expect(screen.getByText("शनि महादशा")).toBeInTheDocument();
    expect(screen.getAllByText("10 जनवरी 2025").length).toBeGreaterThan(0);
    expect(document.body.textContent).not.toMatch(/[A-Za-z]{2}/);
  });

  it("says so when the date is after the cycle, and when the service fails", async () => {
    const past = { ...timeline, as_of_in_cycle: false };
    const { unmount } = render(<DashaTimelineList result={past} />);
    expect(screen.getByText(/after the ninth Mahadasha/)).toBeInTheDocument();
    unmount();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 503, json: async () => ({}) }));
    vi.spyOn(console, "warn").mockImplementation(() => undefined);
    render(<DashaTimeline birth={birth} asOf={timeline.as_of} />);
    expect(await screen.findByText(TIMELINE_UNAVAILABLE)).toBeInTheDocument();
  });
});
