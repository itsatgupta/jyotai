// NEXT-POLISH: an area card says that no approved reading applies only where none does. Synthetic data only.
import { render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "../lib/api";
import type { DashboardInsight, TextsSayGroup } from "../lib/contracts";
import { context } from "../test/appFixtures";
import { GovernedInsights } from "./GovernedInsights";

const OLD_LINE = "No approved reading is available for this area yet.";
const NONE = "No approved reading about business applies to your chart.";
const group = (title: string, note: string, texts: string[]): TextsSayGroup => ({
  scope: "area", title, note,
  items: texts.map((text, index) => ({ kind: "signification", reading_id: `r${index}`, text, label: "Owner-approved, not independently certified" })),
});
const card = (domain: DashboardInsight["domain"], readings?: TextsSayGroup): DashboardInsight => ({ domain, answers: [], has_matched_evidence: false, matched_count: 0, unmatched_count: 3, unknown_count: 0, ...(readings ? { readings } : {}) });
const area = async (name: string) => within((await screen.findByRole("heading", { name })).closest("article")!);

afterEach(() => vi.restoreAllMocks());

describe("the area cards", () => {
  it("list the approved readings of an area whose rules do not match, and never deny them", async () => {
    vi.spyOn(api, "dashboardInsights").mockResolvedValue({ insights: [card("wealth", group("About wealth", "They apply.", ["One reading.", "Another reading."]))] });
    render(<GovernedInsights birth={context.birth_input} asOf={context.normalized_as_of_utc} />);
    const wealth = await area("Wealth");
    expect(wealth.getByText("Approved readings")).toBeInTheDocument();
    expect(wealth.getByText("What the texts say for your chart")).toBeInTheDocument();
    for (const text of ["One reading.", "Another reading."]) expect(wealth.getByText(text)).toBeInTheDocument();
    expect(wealth.queryByText(/No approved reading|Rule did not match/)).toBeNull();
  });
  it("say that none applies where none does, in the consultation's words; an older API keeps the old line", async () => {
    vi.spyOn(api, "dashboardInsights").mockResolvedValue({ insights: [card("business", group("About business", NONE, [])), card("travel")] });
    render(<GovernedInsights birth={context.birth_input} asOf={context.normalized_as_of_utc} />);
    const business = await area("Business");
    expect(business.getByText(NONE)).toBeInTheDocument();
    expect(business.queryByText(OLD_LINE)).toBeNull();
    expect((await area("Travel")).getByText(OLD_LINE)).toBeInTheDocument();
  });
});
