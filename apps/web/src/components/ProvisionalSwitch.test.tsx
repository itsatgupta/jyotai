// NEXT-POLISH: the switch for drafts, in an app that has some (today's has none: DRAFT_ITEMS_AVAILABLE).
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { QuestionAnalysis } from "./QuestionAnalysis";
import type * as provisional from "../lib/provisional";

vi.mock("../lib/provisional", async (original) => ({ ...(await original<typeof provisional>()), DRAFT_ITEMS_AVAILABLE: 2 }));

describe("the switch for drafts, when there are drafts", () => {
  it("is shown, off by default, and reports changes", () => {
    const onChange = vi.fn();
    render(<QuestionAnalysis result={null} onAnalyze={vi.fn()} loading={false} error="" onShowProvisionalChange={onChange} />);
    const toggle = screen.getByRole("switch", { name: "Show provisional interpretations (beta)" });
    expect(toggle).not.toBeChecked();
    fireEvent.click(toggle);
    expect(onChange).toHaveBeenCalledWith(true);
  });
});
