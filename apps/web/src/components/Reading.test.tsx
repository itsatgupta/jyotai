import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { setCurrentLanguage, t, textLanguage } from "../lib/i18n";
import { About } from "./About";
import { LabelledText, OWNER_APPROVED_LABEL, PendingNote, REVIEWED_LABEL, Readings } from "./Reading";
import { labelText } from "../lib/labels";

const HINDI_LABEL = "एस्ट्रोअतुल के संचालक द्वारा अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं";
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
    // NEXT-V130: the Hindi of the readings carries Pandit Shastri's label with its own date.
    const reviewed = "यहाँ दिखाई गई व्याख्याओं की हिंदी: पंडित शास्त्री द्वारा समीक्षित · 25 दिसंबर 2026।";
    rerender(<PendingNote response={{ localization: { hindi_reviewed_note: reviewed } }} />);
    expect(screen.getByText(reviewed)).toHaveAttribute("lang", "hi");
    rerender(<PendingNote response={{ localization: { pending_note: null } }} />);
    expect(container).toBeEmptyDOMElement();
  });

  // NEXT-V11-REVIEWED: a reading Pandit Shastri approved carries his label and the date.
  it("shows a reviewed reading with the reviewer's label and the date, in both languages", () => {
    const { rerender } = render(<Readings className="yogas-readings" readings={[{ reading_id: "yoga.raja.v1", label: REVIEWED_LABEL, reviewed_on: "23 Dec 2026", text: TEXT }]} />);
    expect(screen.getByText("Reviewed by Pandit Shastri · 23 Dec 2026")).toHaveClass("provisional-badge");
    setCurrentLanguage("hi");
    expect(labelText(REVIEWED_LABEL, "23 दिसंबर 2026")).toBe("पंडित शास्त्री द्वारा समीक्षित · 23 दिसंबर 2026");
    rerender(<p><LabelledText label={REVIEWED_LABEL} text={TEXT} /></p>);
    expect(screen.getByText("पंडित शास्त्री द्वारा समीक्षित")).toBeInTheDocument();
  });

  it("explains the reviewed label and the owner-approved one on the About page (NEXT-GENTLE-LIVE)", () => {
    render(<About onDelete={() => Promise.resolve("deleted")} />);
    expect(screen.getByText(REVIEWED_LABEL)).toBeInTheDocument();
    expect(screen.getByText(/he approved the review packs together, as a whole/)).toBeInTheDocument();
    expect(screen.getByText(/not reviewed rules, not predictions and not a verdict/)).toBeInTheDocument();
    expect(screen.getByText(OWNER_APPROVED_LABEL)).toBeInTheDocument();
  });
});
