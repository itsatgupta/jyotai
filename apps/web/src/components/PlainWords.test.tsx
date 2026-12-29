import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PLAIN_WORDS_GLOSSARY_NOTE, PLAIN_WORDS_GLOSSARY_OWNER_NOTE, PLAIN_WORDS_HEADING, PLAIN_WORDS_PANEL_LABEL, PlainWords } from "./PlainWords";
import { QuestionAnalysis } from "./QuestionAnalysis";
import type { AnalysisResult, PlainWordsExplanation, PlainWordsParagraph } from "../lib/contracts";

const paragraph = (topic: PlainWordsParagraph["topic"], text: string, provisional = false): PlainWordsParagraph => ({
  topic, text, cites: ["fact:lagna"], evidence_item_ids: [], fact_ids: [], rule_ids: [], glossary_ids: [], provisional,
});

const explanation: PlainWordsExplanation = {
  explainer_version: "plain-words-v2", prompt_version: "plain-words-prompt-v2", validator_version: "plain-words-validator-v2", packet_version: "plain-words-packet-v2",
  glossary_id: "jyotish.glossary.plain-words", glossary_version: "v1", glossary_status: "PROVISIONAL", language: "en",
  provider_id: "fake", model_id: "fake", input_sha256: "0".repeat(64),
  paragraphs: [
    paragraph("derivation", "Your Lagna is Virgo, so Virgo is your 1st house."),
    paragraph("provisional", "This item is provisional, not yet checked by the expert reviewer.", true),
  ],
};

const deterministic = "Your D1 chart contains reviewed contextual evidence relevant to Spirituality.";

function result(withExplanation: boolean): AnalysisResult {
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain: "spirituality", shape: "descriptive", temporal_intent: "timeless", requires_timing: false }], issues: [] },
    selections: [],
    answers: [{
      answer: deterministic, referenced_evidence_item_ids: [], timing_answered: false, corpus_limitation: false,
      policy_id: "p", policy_version: "v1", prompt_version: "v1", interpretation_contract_sha256: "a".repeat(64),
      manifest_id: "m", manifest_version: "v1", provider_id: "deterministic-detailed-answer-builder", model_id: "none",
      ...(withExplanation ? { plain_words: explanation } : {}),
    } as AnalysisResult["answers"][number]],
  };
}

describe("In plain words (NEXT-EXPLAIN-01)", () => {
  it("is a collapsed panel with the fixed label and the glossary note", () => {
    render(<PlainWords explanation={explanation} />);
    const panel = document.querySelector("details.plain-words");
    expect(panel).not.toBeNull();
    expect(panel).not.toHaveAttribute("open");
    expect(screen.getByText(PLAIN_WORDS_HEADING).tagName).toBe("SUMMARY");
    // NEXT-ASTRO-VIEW-01: the live AI explainer is retired; the panel always carries the
    // deterministic label (the AI-written text is the separate Astrologer's view).
    expect(panel).toHaveTextContent(PLAIN_WORDS_PANEL_LABEL);
    expect(panel).not.toHaveTextContent("Explained by AI");
    expect(panel).toHaveTextContent(PLAIN_WORDS_GLOSSARY_NOTE);
    expect(panel).toHaveTextContent("Your Lagna is Virgo");
  });

  it("shows provisional paragraphs only while the toggle is on, labelled", () => {
    const { rerender } = render(<PlainWords explanation={explanation} />);
    expect(screen.queryByText(/not yet checked by the expert reviewer/)).toBeNull();
    rerender(<PlainWords explanation={explanation} showProvisional />);
    const provisional = document.querySelector(".plain-words-provisional");
    expect(provisional).toHaveTextContent("Provisional");
    expect(provisional).toHaveTextContent("not yet checked by the expert reviewer");
  });

  it("renders nothing without an explanation (flag off) or with only provisional paragraphs and the toggle off", () => {
    const { container, rerender } = render(<PlainWords explanation={undefined} />);
    expect(container).toBeEmptyDOMElement();
    rerender(<PlainWords explanation={{ ...explanation, paragraphs: [explanation.paragraphs[1]] }} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("sits under the answer and leaves the deterministic answer unchanged", () => {
    const { unmount } = render(<QuestionAnalysis result={result(false)} onAnalyze={vi.fn()} loading={false} error="" />);
    const without = document.querySelector(".detailed-answer")?.innerHTML;
    expect(document.querySelector(".plain-words")).toBeNull();
    unmount();
    render(<QuestionAnalysis result={result(true)} onAnalyze={vi.fn()} loading={false} error="" />);
    const article = document.querySelector(".detailed-answer");
    const panel = article?.querySelector(".plain-words");
    expect(panel).not.toBeNull();
    expect(screen.getByText(deterministic).compareDocumentPosition(panel as Node) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    panel?.remove();
    expect(article?.innerHTML).toBe(without);
  });
});

describe("deterministic In plain words panel (NEXT-PLAINWORDS-01)", () => {
  const panel: PlainWordsExplanation = {
    ...explanation,
    explainer_version: "plain-words-deterministic-v1", prompt_version: "none", validator_version: "none", packet_version: "plain-words-packet-v3",
    template_version: "plain-words-template-v1", paraphrase_corpus: "jyotish.plain-words.paraphrases@v1", glossary_owner_approved: false,
    provider_id: "jyotai-deterministic", model_id: "none",
    paragraphs: [
      paragraph("derivation", "Your Lagna, the sign rising in the east at your birth, is Gemini."),
      paragraph("dasha", "Your Dasha periods start from the Moon."),
      { ...paragraph("provisional", "The provisional item above reads: \"…\"", true), badge: "Provisional · medium confidence" },
    ],
  };

  it("says no AI wrote it and keeps the glossary note while the glossary is not owner-approved", () => {
    render(<PlainWords explanation={panel} />);
    const details = document.querySelector("details.plain-words");
    expect(PLAIN_WORDS_PANEL_LABEL).toBe("Prepared by AstroAtul from the answer above with fixed texts, without AI; the evidence is the source of truth.");
    expect(details).toHaveTextContent(PLAIN_WORDS_PANEL_LABEL);
    expect(details).not.toHaveTextContent("Explained by AI");
    expect(details).toHaveTextContent(PLAIN_WORDS_GLOSSARY_NOTE);
    expect(details?.querySelector('[data-topic="dasha"]')).toHaveTextContent("start from the Moon");
  });

  it("shows a paragraph under general approval with the toggle off, with its label (NEXT-GENERAL-APPROVAL)", () => {
    const label = "Approved by Pandit Shastri (general approval); itemised review after launch";
    const approved = { ...paragraph("provisional", "In plain words, the reading above under general approval means (owner-approved, not independently certified): …", true), badge: label, general_approval: true };
    render(<PlainWords explanation={{ ...panel, paragraphs: [...panel.paragraphs, approved] }} />);
    const shown = document.querySelectorAll(".plain-words-provisional");
    expect(shown).toHaveLength(1);
    expect(shown[0].querySelector(".general-approval-badge")).toHaveTextContent(label);
  });

  it("shows a reviewed reading's paragraph with the reviewer's label and the date (NEXT-V11-REVIEWED)", () => {
    const reviewed = { ...paragraph("provisional", "In plain words, the reading above reviewed by Pandit Shastri means (owner-approved, not independently certified): …", false), badge: "Reviewed by Pandit Shastri", reviewed_on: "23 Dec 2026" };
    render(<PlainWords explanation={{ ...panel, paragraphs: [...panel.paragraphs, reviewed] }} />);
    const shown = document.querySelector('[data-topic="provisional"] .provisional-badge');
    expect(shown).toHaveTextContent("Reviewed by Pandit Shastri · 23 Dec 2026");
    expect(shown).not.toHaveClass("general-approval-badge");
  });

  it("shows each provisional paragraph with its own badge, only with the toggle on", () => {
    const { rerender } = render(<PlainWords explanation={panel} />);
    expect(document.querySelector(".plain-words-provisional")).toBeNull();
    rerender(<PlainWords explanation={panel} showProvisional />);
    expect(document.querySelector(".plain-words-provisional .provisional-badge")).toHaveTextContent("Provisional · medium confidence");
  });

  // NEXT-TIMING-FIX: commentaries after the walkthrough, word for word, each with its label.
  const LABEL = "Approved by Pandit Shastri (general approval); itemised review after launch" as const;
  const commentary = (id: string, text: string, provisional = true, general = true): PlainWordsParagraph => ({
    ...paragraph("commentary", text, provisional), cites: [`commentary:${id}`], badge: LABEL,
    ...(general ? { general_approval: true } : {}),
    commentary: { commentary_id: id, commentary_version: "v1", label: LABEL, reviewer: "Pandit Shastri", sources: ["BPHS (selected edition), verse 73"] },
  });

  it("shows each commentary with its label, the reviewer and sources in the tooltip (NEXT-TIMING-FIX)", () => {
    const text = "When the lord of your 10th house sits in your 4th house, your work and your private life are tied together.";
    const shown = { ...panel, paragraphs: [panel.paragraphs[0], panel.paragraphs[1], commentary("career.natal.lord10_in_4", text), ...panel.paragraphs.slice(2)] };
    render(<PlainWords explanation={shown} />);
    const found = document.querySelectorAll(".plain-words-commentary");
    expect(found).toHaveLength(1);
    expect(found[0]).toHaveTextContent(text);
    expect(found[0]).toHaveAttribute("data-commentary", "career.natal.lord10_in_4");
    const badge = found[0].querySelector(".general-approval-badge");
    expect(badge).toHaveTextContent(LABEL);
    expect(badge).toHaveAttribute("title", `${LABEL} (Pandit Shastri): BPHS (selected edition), verse 73`);
    // A commentary is not a provisional item's paragraph.
    expect(document.querySelector(".plain-words-provisional")).toBeNull();
    // After the walkthrough, in the API's order.
    const topics = [...document.querySelectorAll(".plain-words-paragraph")].map((node) => node.getAttribute("data-topic"));
    expect(topics.slice(0, 3)).toEqual(["derivation", "dasha", "commentary"]);
  });

  it("shows a commentary on a rule under the general approval by default (NEXT-PANEL-FIX)", () => {
    // The API marks it general_approval when its provisional rule is shown by default (v.56).
    const byDefault = commentary("marriage.natal.lord7_in_12", "When the lord of your 7th house sits in your 12th house …");
    render(<PlainWords explanation={{ ...panel, paragraphs: [...panel.paragraphs, byDefault] }} />);
    expect(document.querySelector(".plain-words-commentary .general-approval-badge")).toHaveTextContent(LABEL);
  });

  it("shows a commentary on a draft provisional rule only while the toggle is on", () => {
    const onProvisional = commentary("marriage.natal.lord7_in_12", "When the lord of your 7th house sits in your 12th house …", true, false);
    const { rerender } = render(<PlainWords explanation={{ ...panel, paragraphs: [...panel.paragraphs, onProvisional] }} />);
    expect(document.querySelector(".plain-words-commentary")).toBeNull();
    rerender(<PlainWords explanation={{ ...panel, paragraphs: [...panel.paragraphs, onProvisional] }} showProvisional />);
    expect(document.querySelector(".plain-words-commentary .provisional-badge")).toHaveTextContent(LABEL);
  });

  it("labels term explanations owner-approved once the owner approved the glossary", () => {
    render(<PlainWords explanation={{ ...panel, glossary_owner_approved: true }} />);
    expect(PLAIN_WORDS_GLOSSARY_OWNER_NOTE).toBe("Term explanations are owner-approved, not independently certified.");
    expect(document.querySelector(".plain-words-note")).toHaveTextContent(PLAIN_WORDS_GLOSSARY_OWNER_NOTE);
  });
});
