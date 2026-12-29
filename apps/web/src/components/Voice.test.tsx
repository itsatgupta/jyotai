// NEXT-VOICE: an answer in the astrologer's voice. Synthetic data only.
import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import type { AnalysisResult, BirthInput, ConsultationMessage, Voice } from "../lib/contracts";
import { setCurrentLanguage, t } from "../lib/i18n";
import { suggestionLabel } from "../lib/suggestions";
import { DOWNLOAD_LABEL, DOWNLOAD_NOTE } from "./HoroscopeDownload";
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

function inHindi(given: ConsultationMessage): ConsultationMessage {
  return { ...given, response: { ...given.response, localization: { language: "hi", texts_version: "v", english_pending_review: [], untranslated: [] } } };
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
    const { onAnalyze } = show([inHindi(message("a", voice))]);
    fireEvent.click(screen.getByRole("button", { name: "मेरी कुंडली विवाह के बारे में क्या कहती है?" }));
    expect(onAnalyze).toHaveBeenCalledWith("What does my chart say about marriage?", "मेरी कुंडली विवाह के बारे में क्या कहती है?");
    for (const text of [ASK_NEXT_HEADING, BEHIND_HEADING, WHICH_AREA, "Ask about the evidence"]) expect(t(text)).not.toBe(text);
  });

  // NEXT-V192: the page's language was switched after the answer came.
  it("keeps every label under an answer in the answer's language", () => {
    const horoscope = { birth: {} as BirthInput, asOf: "2026-12-29T00:00:00Z" };
    const withReadings = (id: string) => {
      const given = message(id, voice);
      given.response.analysis!.answers![0].texts_say = { heading: "h", note: "n", groups: [] } as never;
      return given;
    };
    for (const [page, shown, language] of [["en", inHindi(withReadings("a")), "hi"], ["hi", withReadings("b"), "en"]] as const) {
      setCurrentLanguage(page);
      const view = render(<QuestionAnalysis result={null} messages={[shown]} onAnalyze={vi.fn(async () => true)} loading={false} error="" horoscope={horoscope} />);
      for (const label of [BEHIND_HEADING, DOWNLOAD_NOTE, ASK_NEXT_HEADING]) expect(screen.getByText(t(label, language)).closest("[lang]")).toHaveAttribute("lang", language);
      expect(screen.getByRole("button", { name: new RegExp(t(DOWNLOAD_LABEL, language).replace(/[()]/g, ".")) })).toBeInTheDocument();
      expect(screen.getByRole("button", { name: suggestionLabel("What does my chart say about marriage?", language) })).toBeInTheDocument();
      view.unmount();
    }
  });

  it("offers whole questions after a friendly reply, with no heading about a claim", () => {
    const ask = "What does my chart say about family?";
    const reply = { question: "Hello", response: { state: { consultation_id: "c", turn_id: "f" }, analysis: null, reply: "You can ask about family.", status: "clarification", source_references: [], resolved_claim_ids: [], choices: [{ label: ask, question: ask, claim_ids: [] }] } } as unknown as ConsultationMessage;
    const { onAnalyze } = show([reply]);
    expect(screen.queryByText("Choose what to explain")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: ask }));
    expect(onAnalyze).toHaveBeenCalledWith(ask, ask, undefined);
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
