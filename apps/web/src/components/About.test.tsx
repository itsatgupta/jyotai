import { render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { setCurrentLanguage, t } from "../lib/i18n";
import { About } from "./About";
import { GENERAL_APPROVAL_LABEL, REVIEWED_COMMENTARY_LABEL } from "./AstrologersView";
import { PLAIN_WORDS_GLOSSARY_OWNER_NOTE } from "./PlainWords";
import { OWNER_APPROVED_LABEL } from "./Reading";

function labelsCard(): HTMLElement {
  render(<About onDelete={() => Promise.resolve("deleted")} />);
  return screen.getByRole("heading", { name: t("What the review labels mean") }).closest("article") as HTMLElement;
}

afterEach(() => setCurrentLanguage("en"));

// NEXT-TAP: GeoNames' licence (CC BY 4.0) asks for a credit with a link to it and to the licence.
describe("About page: the credit for Hindi place names", () => {
  it.each([
    ["en", "Credits", "Some of the Hindi place names in the birthplace search are a selection from GeoNames, used under the CC BY 4.0 licence."],
    ["hi", "श्रेय", "जन्मस्थान की खोज में काम आने वाले स्थानों के कुछ हिंदी नाम GeoNames से चुने गए हैं और CC BY 4.0 लाइसेंस के अंतर्गत उपयोग किए गए हैं।"],
  ] as const)("is worded in %s and links to both", (language, heading, line) => {
    setCurrentLanguage(language);
    render(<About onDelete={() => Promise.resolve("deleted")} />);
    const card = screen.getByRole("heading", { name: heading }).closest("article") as HTMLElement;
    expect(within(card).getByText((_, item) => item?.tagName === "P")).toHaveTextContent(line);
    expect(within(card).getByRole("link", { name: "GeoNames" })).toHaveAttribute("href", "https://www.geonames.org/");
    expect(within(card).getByRole("link", { name: "CC BY 4.0" })).toHaveAttribute("href", "https://creativecommons.org/licenses/by/4.0/");
  });
});

// NEXT-COMMENTARY-02 (owner decision 4, 2026-12-06): users can see what each label means.
describe("About page: what the review labels mean", () => {
  it("explains every label in use, and none that no text carries (NEXT-V125, NEXT-V142)", () => {
    const card = labelsCard();
    expect(within(card).getAllByRole("term").map((term) => term.textContent)).toEqual([
      "Reviewed rules", REVIEWED_COMMENTARY_LABEL, OWNER_APPROVED_LABEL, "Hindi",
    ]);
    expect(card).not.toHaveTextContent(GENERAL_APPROVAL_LABEL);
    expect(card).not.toHaveTextContent(/general approval/i);
    // One label, in the panel's sentence and on a gentler wording.
    expect(PLAIN_WORDS_GLOSSARY_OWNER_NOTE.toLowerCase()).toContain(OWNER_APPROVED_LABEL.toLowerCase());
    expect(card).not.toHaveTextContent(/pending/i);
  });

  it("says what was approved as a whole and what individually, with the dates (NEXT-V125)", () => {
    const card = labelsCard();
    expect(card).toHaveTextContent("On 23 Dec 2026 he approved the review packs together, as a whole");
    expect(card).toHaveTextContent("On 24 Dec 2026 he approved two Career timing readings individually, as written");
    expect(card).toHaveTextContent("They are not reviewed rules, not predictions and not a verdict.");
    expect(card).toHaveTextContent("could frighten someone or that speaks of whether children will come");
    expect(card).toHaveTextContent("for some of these it shows a gentler wording, under the next label");
    // NEXT-V170: his own reading, and whose words it is in.
    expect(card).toHaveTextContent("On 28 Dec 2026 he gave a reading of his own for one more placement");
    expect(card).toHaveTextContent("The reading is his, not the classical text's.");
    expect(card).toHaveTextContent("Its wording was written with AI from what he decided.");
    // NEXT-V130: the Hindi of the readings is reviewed too.
    expect(card).toHaveTextContent("AstroAtul's owner approved the Hindi of its own texts. Pandit Shastri reviewed the Hindi of the others: that of the readings on 25 Dec 2026");
    // NEXT-GENTLE-LIVE: what a gentler wording is, what it can leave out, and who has approved it.
    expect(card).toHaveTextContent("The gentler wordings are the exception");
    expect(card).toHaveTextContent("can leave out part of what the verse says");
    expect(card).toHaveTextContent("AstroAtul's owner approved them in English and Hindi on 26 Dec 2026");
    expect(card).toHaveTextContent("he has not reviewed these wordings one by one, and no such review is planned");
    expect(card).toHaveTextContent("no independent expert has certified it");
    expect(card).toHaveTextContent("it is not a prediction");
  });

  it("says the same in Hindi", () => {
    setCurrentLanguage("hi");
    const card = labelsCard();
    for (const label of [REVIEWED_COMMENTARY_LABEL, OWNER_APPROVED_LABEL]) {
      expect(t(label)).not.toBe(label);
      expect(within(card).getByText(t(label))).toBeInTheDocument();
    }
    expect(card).toHaveTextContent("23 दिसंबर 2026 को उन्होंने समीक्षा संग्रहों को एक साथ, समग्र रूप से स्वीकृत किया");
    expect(card).toHaveTextContent("24 दिसंबर 2026 को उन्होंने करियर के समय से जुड़े दो पाठ अलग-अलग");
    expect(card).not.toHaveTextContent("सामान्य स्वीकृति");
    expect(card).toHaveTextContent("व्याख्याओं की हिंदी की 25 दिसंबर 2026 को");
    expect(card).not.toHaveTextContent("लंबित");
    expect(card).toHaveTextContent("श्लोक की कोई बात छूट सकती है");
  });
});
