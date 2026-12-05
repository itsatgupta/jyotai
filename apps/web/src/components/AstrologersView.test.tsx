import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { clearAstroViews, loadAstroView } from "../lib/astroView";
import type { AstrologersView as View } from "../lib/contracts";
import { ASTRO_VIEW_HEADING, ASTRO_VIEW_LABEL, ASTRO_VIEW_PENDING, AstrologersView, AstrologersViewLoader } from "./AstrologersView";

const view: View = {
  view_version: "astro-view-v1", input_version: "astro-view-input-v2", writer_prompt_version: "astro-view-writer-v2",
  judge_prompt_version: "astro-view-judge-v2", checks_version: "astro-view-checks-v2", provider_id: "anthropic",
  writer_model: "claude-sonnet-5-5", judge_model: "claude-sonnet-5-5", input_sha256: "a".repeat(64),
  mentions_provisional: false, writer_latency_ms: 4000, judge_latency_ms: 3000, cached: false,
  paragraphs: [
    { text: "For wealth, JyotAI reads your 2nd and 11th houses and their lords.", cites: ["fact:area_houses"] },
    { text: "The answer shows no reviewed rule for this.", cites: [] },
    { text: "The Dasha dates shown are calculated periods, not dates of events.", cites: [] },
  ],
};

describe("Astrologer's view (NEXT-ASTRO-VIEW-01)", () => {
  it("is a section with the fixed heading and label, and every paragraph as sent", () => {
    render(<AstrologersView view={view} />);
    expect(ASTRO_VIEW_HEADING).toBe("Astrologer's view");
    expect(ASTRO_VIEW_LABEL).toBe("Written by AI from the evidence above; the evidence is the source of truth.");
    const section = screen.getByRole("region", { name: ASTRO_VIEW_HEADING });
    expect(section).toHaveTextContent(ASTRO_VIEW_LABEL);
    expect(section.querySelectorAll("p.astro-view-paragraph")).toHaveLength(3);
    expect(section).toHaveTextContent("JyotAI reads your 2nd and 11th houses");
    expect(section.querySelector("p.astro-view-paragraph")).toHaveAttribute("data-cites", "fact:area_houses");
  });

  it("renders nothing without a view (the flag off, or a rejected view)", () => {
    const { container } = render(<AstrologersView view={undefined} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("shows a view written with provisional items only while the toggle is on", () => {
    const provisional = { ...view, mentions_provisional: true };
    const { container, rerender } = render(<AstrologersView view={provisional} showProvisional={false} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<AstrologersView view={provisional} showProvisional />);
    expect(screen.getByText(ASTRO_VIEW_HEADING)).toBeInTheDocument();
  });

  it("loads after the answer: a small preparing line, then the view (owner decision, 2026-12-05)", async () => {
    let resolve: (value: View | null) => void = () => undefined;
    const load = vi.fn(() => new Promise<View | null>((done) => { resolve = done; }));
    render(<AstrologersViewLoader ticket={"t".repeat(32)} load={load} />);
    expect(screen.getByRole("status")).toHaveTextContent(ASTRO_VIEW_PENDING);
    expect(ASTRO_VIEW_PENDING).toBe("Preparing the astrologer's view…");
    resolve(view);
    expect(await screen.findByRole("region", { name: ASTRO_VIEW_HEADING })).toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
    expect(load).toHaveBeenCalledWith("t".repeat(32));
  });

  it("quietly shows nothing when the view fails or is rejected, and nothing without a ticket", async () => {
    const { container, rerender } = render(<AstrologersViewLoader ticket={"r".repeat(32)} load={() => Promise.resolve(null)} />);
    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
    rerender(<AstrologersViewLoader ticket={"f".repeat(32)} load={() => Promise.reject(new Error("offline"))} />);
    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
    rerender(<AstrologersViewLoader ticket={undefined} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("fetches each ticket once and reuses the result; Delete my data forgets them", async () => {
    clearAstroViews();
    const fetchView = vi.fn(() => Promise.resolve({ status: "ready" as const, view }));
    expect(await loadAstroView("a".repeat(32), fetchView)).toEqual(view);
    expect(await loadAstroView("a".repeat(32), fetchView)).toEqual(view);
    expect(fetchView).toHaveBeenCalledTimes(1);
    const unavailable = vi.fn(() => Promise.resolve({ status: "unavailable" as const }));
    expect(await loadAstroView("b".repeat(32), unavailable)).toBeNull();
    const failing = vi.fn(() => Promise.reject(new Error("503")));
    expect(await loadAstroView("c".repeat(32), failing)).toBeNull();
    clearAstroViews();
    await loadAstroView("a".repeat(32), fetchView);
    expect(fetchView).toHaveBeenCalledTimes(2);
  });
});
