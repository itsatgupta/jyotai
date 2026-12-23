import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { setCurrentLanguage, t, textLanguage } from "../lib/i18n";
import { About } from "./About";
import { LabelledText, OWNER_APPROVED_LABEL, PendingNote, Readings } from "./Reading";

const HINDI_LABEL = "संचालक द्वारा स्वीकृत; पंडित शास्त्री की समीक्षा लंबित";
const TEXT = "Raja means 'king'. BPHS names a relation of lords (राजयोगादिकं भवेत्).";

afterEach(() => { cleanup(); setCurrentLanguage("en"); });

describe("readings shown on the owner's approval (NEXT-V1-ENABLE-ALL)", () => {
  it("shows each reading word for word after its label, and nothing for none", () => {
    const { container, rerender } = render(<Readings className="yogas-readings" readings={[{ reading_id: "yoga.raja.v1", label: OWNER_APPROVED_LABEL, text: TEXT }]} />);
    expect(screen.getByText(OWNER_APPROVED_LABEL)).toHaveClass("provisional-badge");
    expect(screen.getByText(TEXT)).toBeInTheDocument();
    expect(container.querySelector("[data-reading='yoga.raja.v1']")).not.toBeNull();
    expect(container.querySelector("[lang]:not([lang=''])")).toBeNull();
    rerender(<Readings className="yogas-readings" readings={[]} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("marks an English reading as English on a Hindi page, with the Hindi label", () => {
    setCurrentLanguage("hi");
    expect(t(OWNER_APPROVED_LABEL)).toBe(HINDI_LABEL);
    render(<p><LabelledText label={HINDI_LABEL} text={TEXT} /></p>);
    expect(screen.getByText(HINDI_LABEL)).toBeInTheDocument();
    expect(screen.getByText(TEXT)).toHaveAttribute("lang", "en");
    expect(textLanguage("यह नियम D1 कुंडली का है।")).toBeUndefined();
  });

  it("shows a paragraph without a label as it is", () => {
    const { container } = render(<p><LabelledText text="Your Lagna is Aries." /></p>);
    expect(container.innerHTML).toBe("<p>Your Lagna is Aries.</p>");
  });

  it("shows the Hindi answer's notes, and none on an English answer", () => {
    const { container, rerender } = render(<PendingNote response={{}} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<PendingNote response={{ localization: { owner_approved_note: "पहली सूचना।", pending_note: "दूसरी सूचना।", fallback: null } }} />);
    expect(screen.getByText("पहली सूचना। दूसरी सूचना।")).toHaveAttribute("lang", "hi");
    rerender(<PendingNote response={{ localization: { pending_note: null } }} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("explains the label on the About page", () => {
    render(<About onDelete={() => Promise.resolve("deleted")} />);
    expect(screen.getByText(OWNER_APPROVED_LABEL)).toBeInTheDocument();
    expect(screen.getByText(/They are not reviewed rules and not a verdict/)).toBeInTheDocument();
    expect(screen.queryByText(/awaiting the owner's sign-off/)).toBeNull();
  });
});
