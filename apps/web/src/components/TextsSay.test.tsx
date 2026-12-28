import { render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import type { PlainWordsExplanation, TextsSay as Section } from "../lib/contracts";
import { setCurrentLanguage } from "../lib/i18n";
import { PlainWords } from "./PlainWords";
import { listedReadings } from "../lib/textsSay";
import { TextsSay } from "./TextsSay";

const section: Section = {
  response_version: "texts-say-v1",
  lead: "Synthetic lead.",
  groups: [
    { scope: "area", title: "About career", note: "Synthetic note.", items: [
      { kind: "rule", reading_id: "rule.a", heading: "Your 10th lord is placed.", text: "Synthetic rule text.", label: "Reviewed by Pandit Shastri", reviewed_on: "23 Dec 2026" },
      { kind: "timing_reading", reading_id: "timing.b", text: "Synthetic timing text.", label: "Owner-approved, not independently certified", periods: ["Saturn Mahadasha: 1 Jan 2030 to 1 Jan 2049."] },
    ] },
    { scope: "chart", title: "For your chart as a whole", note: "Synthetic chart note.", items: [{ kind: "yoga", reading_id: "yoga.c", heading: "Raja yoga", text: "Synthetic yoga text.", label: "Reviewed by Pandit Shastri" }] },
  ],
};
const panel = { explainer_version: "plain-words-deterministic-v1", glossary_status: "APPROVED", paragraphs: [
  { topic: "derivation", text: "Synthetic walkthrough.", cites: ["fact:lagna"] },
  { topic: "rule", text: "Synthetic rule text.", cites: ["paraphrase:rule.a"] },
  { topic: "rule", text: "Another rule.", cites: ["paraphrase:rule.z"] },
] } as unknown as PlainWordsExplanation;

describe("What the texts say for your chart (NEXT-V150)", () => {
  afterEach(() => setCurrentLanguage("en"));

  it("lists every reading with its label, its reason and its periods", () => {
    render(<TextsSay section={section} first />);
    expect(screen.getByRole("heading", { name: "What the texts say for your chart" })).toBeInTheDocument();
    const items = [...document.querySelectorAll<HTMLElement>(".texts-say-item")];
    expect(items).toHaveLength(3);
    for (const item of items) expect(item.querySelector(".provisional-badge")?.textContent).toBeTruthy();
    expect(within(items[0]).getByText("Reviewed by Pandit Shastri · 23 Dec 2026")).toBeInTheDocument();
    expect(within(items[1]).getByText("Saturn Mahadasha: 1 Jan 2030 to 1 Jan 2049.")).toBeInTheDocument();
    expect(document.querySelector("details[data-scope=chart]")).toHaveAttribute("open");
  });

  it("keeps the chart's readings one tap away after the first answer, and says when none applies", () => {
    const none: Section = { ...section, groups: [{ scope: "area", title: "About business", note: "No approved reading about business applies to your chart.", items: [] }, section.groups[1]] };
    render(<TextsSay section={none} />);
    expect(screen.getByText("No approved reading about business applies to your chart.")).toBeVisible();
    expect(document.querySelector("details[data-scope=chart]")).not.toHaveAttribute("open");
  });

  it("shows nothing for an answer without the section", () => {
    const { container } = render(<TextsSay section={undefined} />);
    expect(container).toBeEmptyDOMElement();
    expect(listedReadings(undefined).size).toBe(0);
  });

  it("has its heading in Hindi", () => {
    setCurrentLanguage("hi");
    render(<TextsSay section={section} />);
    expect(screen.getByText("आपकी कुंडली के लिए ग्रंथ क्या कहते हैं")).toBeInTheDocument();
  });

  it("opens the first answer's panel, without the readings listed above", () => {
    const { rerender } = render(<PlainWords explanation={panel} open listed={listedReadings(section)} />);
    expect(document.querySelector(".plain-words")).toHaveAttribute("open");
    expect(screen.queryByText("Synthetic rule text.")).not.toBeInTheDocument();
    expect(screen.getByText("Another rule.")).toBeInTheDocument();
    rerender(<PlainWords explanation={panel} />);
    expect(document.querySelector(".plain-words")).not.toHaveAttribute("open");
    expect(screen.getByText("Synthetic rule text.")).toBeInTheDocument();
  });
});
