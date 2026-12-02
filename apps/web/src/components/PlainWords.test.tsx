import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PLAIN_WORDS_GLOSSARY_NOTE, PLAIN_WORDS_HEADING, PLAIN_WORDS_LABEL, PlainWords } from "./PlainWords";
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
    expect(PLAIN_WORDS_LABEL).toBe("Explained by AI from the evidence above; the evidence is the source of truth.");
    expect(panel).toHaveTextContent(PLAIN_WORDS_LABEL);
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
