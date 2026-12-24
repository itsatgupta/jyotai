import { render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { setCurrentLanguage, t } from "../lib/i18n";
import { About } from "./About";
import { GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL } from "./AstrologersView";
import { OWNER_ONLY_LABEL, PLAIN_WORDS_GLOSSARY_OWNER_NOTE } from "./PlainWords";
import { OWNER_APPROVED_LABEL } from "./Reading";

function labelsCard(): HTMLElement {
  render(<About onDelete={() => Promise.resolve("deleted")} />);
  return screen.getByRole("heading", { name: t("What the review labels mean") }).closest("article") as HTMLElement;
}

afterEach(() => setCurrentLanguage("en"));

// NEXT-COMMENTARY-02 (owner decision 4, 2026-12-06): users can see what each label means.
describe("About page: what the review labels mean", () => {
  it("explains every label in use, and not the general approval no item carries (NEXT-V125)", () => {
    const card = labelsCard();
    expect(within(card).getAllByRole("term").map((term) => term.textContent)).toEqual([
      "Reviewed rules", REVIEWED_COMMENTARY_LABEL, OWNER_APPROVED_LABEL, OWNER_ONLY_LABEL, "Provisional", "Hindi",
    ]);
    expect(card).not.toHaveTextContent(GENERAL_APPROVAL_LABEL);
    expect(card).not.toHaveTextContent(/general approval/i);
    expect(PLAIN_WORDS_GLOSSARY_OWNER_NOTE).toContain(OWNER_ONLY_LABEL);
  });

  it("says what was approved as a whole and what individually, with the dates (NEXT-V125)", () => {
    const card = labelsCard();
    expect(card).toHaveTextContent("On 23 Dec 2026 he approved the review packs together, as a whole");
    expect(card).toHaveTextContent("On 24 Dec 2026 he approved two Career timing readings individually, as written");
    expect(card).toHaveTextContent("They are not reviewed rules, not predictions and not a verdict.");
    expect(card).toHaveTextContent("could frighten someone or that speaks of whether children will come");
    expect(card).toHaveTextContent("Pandit Shastri has not reviewed it yet. No reading carries this label at the moment.");
    expect(card).toHaveTextContent("no independent expert has certified it");
    expect(card).toHaveTextContent("It appears only when you switch on \"Show provisional interpretations (beta)\". There are none at the moment.");
    expect(card).toHaveTextContent("it is not a prediction");
  });

  it("says the same in Hindi", () => {
    setCurrentLanguage("hi");
    const card = labelsCard();
    for (const label of [REVIEWED_COMMENTARY_LABEL, OWNER_APPROVED_LABEL, OWNER_ONLY_LABEL]) {
      expect(t(label)).not.toBe(label);
      expect(within(card).getByText(t(label))).toBeInTheDocument();
    }
    expect(card).toHaveTextContent("23 दिसंबर 2026 को उन्होंने समीक्षा संग्रहों को एक साथ, समग्र रूप से स्वीकृत किया");
    expect(card).toHaveTextContent("24 दिसंबर 2026 को उन्होंने करियर के समय से जुड़े दो पाठ अलग-अलग");
    expect(card).not.toHaveTextContent("सामान्य स्वीकृति");
  });
});
