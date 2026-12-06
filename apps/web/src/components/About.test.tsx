import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { About } from "./About";
import { GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL } from "./AstrologersView";

// NEXT-COMMENTARY-02 (owner decision 4, 2026-12-06): users can see what "general approval" means.
describe("About page: what the review labels mean", () => {
  it("explains the general-approval label and the reviewed label", () => {
    render(<About onDelete={() => Promise.resolve("deleted")} />);
    const card = screen.getByRole("heading", { name: "What the review labels mean" }).closest("article");
    expect(card).not.toBeNull();
    const labels = within(card as HTMLElement);
    expect(GENERAL_APPROVAL_LABEL).toBe("Approved by Pandit Shastri (general approval); itemised review after launch");
    expect(labels.getByText(GENERAL_APPROVAL_LABEL)).toBeInTheDocument();
    expect(labels.getByText(REVIEWED_COMMENTARY_LABEL)).toBeInTheDocument();
    expect(card).toHaveTextContent("approved the set of commentaries as a whole for launch, without yet going through each one line by line");
    expect(card).toHaveTextContent("He will review each commentary individually after launch; any he changes is updated, and any he rejects is removed.");
    expect(card).toHaveTextContent("does not make any provisional rule reviewed and does not release any text held for review");
    expect(card).toHaveTextContent("it is not a prediction");
  });
});
