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
    // NEXT-GENERAL-APPROVAL (owner's record, 2026-12-11): it covers the review packs, not only the
    // commentaries; it still makes nothing reviewed and shows nothing held back.
    expect(card).toHaveTextContent("approved the content of the review packs as a whole for launch, without yet going through each item one by one");
    expect(card).toHaveTextContent("appear by default in their own part of the answer and are not reviewed rules");
    expect(card).toHaveTextContent("They were written by AI from the classical text");
    expect(card).toHaveTextContent("He will review each one after launch: any he changes is updated, and any he rejects is removed.");
    expect(card).toHaveTextContent("It does not make any reading a reviewed rule.");
    expect(card).toHaveTextContent("pronounce fate, or speak of childlessness or a child's sex");
    expect(card).toHaveTextContent("It appears only when you switch on \"Show provisional interpretations (beta)\". There are none at the moment.");
    expect(card).toHaveTextContent("it is not a prediction");
  });
});
