import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { clearAstroViews, loadAstroView } from "../lib/astroView";
import type { AstrologersView as View } from "../lib/contracts";
import { ASTRO_VIEW_HEADING, ASTRO_VIEW_LABEL, ASTRO_VIEW_PENDING, AstrologersView, AstrologersViewLoader, GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL } from "./AstrologersView";

const view: View = {
  view_version: "astro-view-v1", input_version: "astro-view-input-v2", writer_prompt_version: "astro-view-writer-v2",
  judge_prompt_version: "astro-view-judge-v2", checks_version: "astro-view-checks-v2", provider_id: "anthropic",
  writer_model: "claude-sonnet-5-5", judge_model: "claude-sonnet-5-5", input_sha256: "a".repeat(64),
  mentions_provisional: false, writer_latency_ms: 4000, judge_latency_ms: 3000, cached: false,
  paragraphs: [
    { text: "For wealth, AstroAtul reads your 2nd and 11th houses and their lords.", cites: ["fact:area_houses"] },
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
    expect(section).toHaveTextContent("AstroAtul reads your 2nd and 11th houses");
    expect(section.querySelector("p.astro-view-paragraph")).toHaveAttribute("data-cites", "fact:area_houses");
  });

  it("marks each reviewed commentary and keeps the paragraph's text (NEXT-COMMENTARY-01)", () => {
    const commentary = "When the lord of your 10th house sits in your 4th house, your work and your private life are tied together.";
    const withCommentary: View = {
      ...view,
      input_version: "astro-view-input-v7",
      commentaries: [{ commentary_id: "career.natal.lord10_in_4", commentary_version: "v1", label: "Reviewed by Pandit Shastri", reviewed_on: "23 Dec 2026", reviewer: "Pandit Shastri", sources: ["BPHS (selected edition), verse 73"] }],
      commentary_release: "jyotish.commentary@v1",
      paragraphs: [
        view.paragraphs[0],
        {
          text: `A senior astrologer reads the rule like this: ${commentary}`,
          cites: ["comm:c1"],
          segments: [{ text: "A senior astrologer reads the rule like this:" }, { text: commentary, commentary: "career.natal.lord10_in_4" }],
        },
        view.paragraphs[2],
      ],
    };
    render(<AstrologersView view={withCommentary} />);
    expect(REVIEWED_COMMENTARY_LABEL).toBe("Reviewed by Pandit Shastri");
    const marked = document.querySelectorAll(".astro-view-commentary");
    expect(marked).toHaveLength(1);
    expect(marked[0]).toHaveAttribute("data-commentary", "career.natal.lord10_in_4");
    expect(marked[0]).toHaveTextContent(`${REVIEWED_COMMENTARY_LABEL} · 23 Dec 2026 ${commentary}`);
    const label = marked[0].querySelector(".astro-view-commentary-label");
    expect(label).toHaveAttribute("title", "Reviewed by Pandit Shastri (Pandit Shastri): BPHS (selected edition), verse 73");
    const paragraphs = document.querySelectorAll("p.astro-view-paragraph");
    expect(paragraphs[1]).toHaveTextContent(`A senior astrologer reads the rule like this: ${REVIEWED_COMMENTARY_LABEL} · 23 Dec 2026 ${commentary}`);
    expect(paragraphs[0].querySelector(".astro-view-commentary")).toBeNull();
  });

  it("marks a generally approved commentary with the label the API sent (NEXT-COMMENTARY-02)", () => {
    const commentary = "When the Dasha of your 10th lord runs and that lord sits in your 4th house, the text calls the period rajya-pradayini.";
    const general: View = {
      ...view,
      input_version: "astro-view-input-v7",
      commentaries: [{ commentary_id: "career.timing.v87_lord10_in_4_md", commentary_version: "v1", label: GENERAL_APPROVAL_LABEL, reviewer: "Pandit Shastri", sources: ["BPHS (selected edition), verse 87"] }],
      commentary_release: "jyotish.commentary@v2",
      paragraphs: [
        view.paragraphs[0],
        {
          text: `The answer also shows a reviewed timing rule, read like this: ${commentary}`,
          cites: ["comm:c1"],
          segments: [{ text: "The answer also shows a reviewed timing rule, read like this:" }, { text: commentary, commentary: "career.timing.v87_lord10_in_4_md" }],
        },
        view.paragraphs[2],
      ],
    };
    render(<AstrologersView view={general} />);
    expect(GENERAL_APPROVAL_LABEL).toBe("Approved by Pandit Shastri (general approval); itemised review after launch");
    const marked = document.querySelector(".astro-view-commentary");
    expect(marked).toHaveTextContent(`${GENERAL_APPROVAL_LABEL} ${commentary}`);
    expect(marked).not.toHaveTextContent(REVIEWED_COMMENTARY_LABEL);
    expect(marked?.querySelector(".astro-view-commentary-label")).toHaveAttribute("title", `${GENERAL_APPROVAL_LABEL} (Pandit Shastri): BPHS (selected edition), verse 87`);
  });

  it("without provider credit: no view, no error, one fetch per answer (NEXT-COMMENTARY-02)", async () => {
    clearAstroViews();
    // The API answers "unavailable" when the provider failed (e.g. no credit); the page shows
    // nothing in place of the view and never an error, and asks once per answer's ticket.
    const fetchView = vi.fn(() => Promise.resolve({ status: "unavailable" as const }));
    const load = (ticket: string) => loadAstroView(ticket, fetchView);
    const { container, rerender } = render(<AstrologersViewLoader ticket={"n".repeat(32)} load={load} />);
    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
    rerender(<AstrologersViewLoader ticket={"n".repeat(32)} load={load} showProvisional />);
    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
    expect(fetchView).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(container.textContent).toBe("");
    rerender(<AstrologersViewLoader ticket={"m".repeat(32)} load={load} />);
    await vi.waitFor(() => expect(container).toBeEmptyDOMElement());
    expect(fetchView).toHaveBeenCalledTimes(2);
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
