import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { AstrologersView as View } from "../lib/contracts";
import { ASTRO_VIEW_HEADING, ASTRO_VIEW_LABEL, AstrologersView } from "./AstrologersView";

const view: View = {
  view_version: "astro-view-v1", input_version: "astro-view-input-v1", writer_prompt_version: "astro-view-writer-v1",
  judge_prompt_version: "astro-view-judge-v1", checks_version: "astro-view-checks-v1", provider_id: "anthropic",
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
});
