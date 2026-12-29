// NEXT-VOICE: an answer in the astrologer's voice. Synthetic data only.
import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { AnalysisResult, ConsultationMessage, Voice } from "../lib/contracts";
import { setCurrentLanguage, t } from "../lib/i18n";
import { QuestionAnalysis } from "./QuestionAnalysis";
import { ASK_NEXT_HEADING, BEHIND_HEADING, WHICH_AREA } from "./Voice";

afterEach(() => setCurrentLanguage("en"));

const voice: Voice = {
  response_version: "voice-v1",
  paragraphs: [{ kind: "direct", text: "Your chart keeps work near the centre." }, { kind: "offer", text: "You can ask for a personal consultation." }],
  note: "This way of explaining is owner-approved, not independently certified.",
  reading_ids: [],
  follow_ups: [{ question: "What about 2027?" }, { question: "What does my chart say about marriage?" }, { question: "When is a career-related period indicated?" }],
};

function message(id: string, given: Voice | null, routing: Partial<AnalysisResult["routing"]> = {}): ConsultationMessage {
  const answer = { answer: "The recorded wording.", interpretation_contract_sha256: id, ...(given ? { voice: given } : {}) };
  const analysis = { routing: { status: "routable", issues: [], intents: [], ...routing }, selections: [], answers: routing.status ? [] : [answer] } as unknown as AnalysisResult;
  return { question: `Question ${id}`, response: { state: { consultation_id: "c", turn_id: id }, analysis, reply: null, status: "answered", source_references: [], resolved_claim_ids: [] } } as unknown as ConsultationMessage;
}

function show(messages: ConsultationMessage[], loading = false) {
  const onAnalyze = vi.fn(async () => true);
  const view = render(<QuestionAnalysis result={null} messages={messages} onAnalyze={onAnalyze} loading={loading} error="" />);
  return { onAnalyze, ...view };
}

describe("the astrologer's voice", () => {
  it("comes first, with its note, and the recorded answer stays one tap away", () => {
    const { container } = show([message("a", voice)]);
    const article = container.querySelector(".voiced-answer")!;
    expect(article.firstElementChild).toHaveClass("voice");
    expect(article.querySelector(".voice")).toHaveTextContent("not independently certified");
    const behind = article.querySelector("details.voice-behind")!;
    expect(behind).not.toHaveAttribute("open");
    expect(within(behind as HTMLElement).getByText(BEHIND_HEADING)).toBeInTheDocument();
    expect(behind).toHaveTextContent("The recorded wording.");
  });

  it("offers three questions under the latest answer only, and a tap asks at once", () => {
    const { onAnalyze } = show([message("a", voice), message("b", voice)]);
    const chips = within(screen.getByRole("group", { name: ASK_NEXT_HEADING })).getAllByRole("button");
    expect(chips.map((chip) => chip.textContent)).toEqual(voice.follow_ups.map((item) => item.question));
    fireEvent.click(chips[1]);
    expect(onAnalyze).toHaveBeenCalledExactlyOnceWith("What does my chart say about marriage?", "What does my chart say about marriage?");
  });

  it("shows a Hindi question and sends the English one", () => {
    setCurrentLanguage("hi");
    const { onAnalyze } = show([message("a", voice)]);
    fireEvent.click(screen.getByRole("button", { name: "मेरी कुंडली विवाह के बारे में क्या कहती है?" }));
    expect(onAnalyze).toHaveBeenCalledWith("What does my chart say about marriage?", "मेरी कुंडली विवाह के बारे में क्या कहती है?");
    for (const text of [ASK_NEXT_HEADING, BEHIND_HEADING, WHICH_AREA, "Ask about the evidence"]) expect(t(text)).not.toBe(text);
  });

  it("cannot be asked twice while an answer is on its way", () => {
    show([message("a", voice)], true);
    for (const chip of within(screen.getByRole("group", { name: ASK_NEXT_HEADING })).getAllByRole("button")) expect(chip).toBeDisabled();
  });

  it("shows a guarded reply alone, with no evidence to open and no chips when none are sent", () => {
    const { container } = show([message("a", { ...voice, note: null, follow_ups: [], paragraphs: [{ kind: "reply", text: "Please reach out now." }] })]);
    expect(container.querySelector(".voice")).toHaveTextContent("Please reach out now.");
    expect(container.querySelector(".voice-behind")).toBeNull();
    expect(screen.queryByRole("group", { name: ASK_NEXT_HEADING })).toBeNull();
  });

  it("asks which part of life when the question names none, but not for a problem with its dates", () => {
    const { unmount, onAnalyze } = show([message("a", null, { status: "needs_clarification", issues: ["ambiguous_domain"] })]);
    expect(screen.getByText(WHICH_AREA)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "What does my chart say about career?" }));
    expect(onAnalyze).toHaveBeenCalledOnce();
    unmount();
    show([message("b", null, { status: "needs_clarification", issues: ["invalid_time_range"] })]);
    expect(screen.queryByText(WHICH_AREA)).toBeNull();
    expect(screen.getByText("A clarification is needed.")).toBeInTheDocument();
  });

  it("leaves an answer without a voice as it was", () => {
    const { container } = show([message("a", null)]);
    expect(container.querySelector(".voiced-answer")).toBeNull();
    expect(container.querySelector(".detailed-answer")).toHaveTextContent("The recorded wording.");
  });
});
