import type { ReactNode } from "react";

import "./Voice.css";
import type { Voice } from "../lib/contracts";
import { currentLanguage, t, textLanguage, type Language } from "../lib/i18n";
import { suggestionLabel } from "../lib/suggestions";

// NEXT-VOICE (owner's brief, 2026-12-29): an answer as a calm astrologer would explain it. The
// paragraphs come from the API (docs/review/astrologer-voice-samples.md); the readings, facts and
// evidence they rest on stay one tap away.
export const BEHIND_HEADING = "See the readings and facts behind this answer";
export const ASK_NEXT_HEADING = "You could ask next";
export const WHICH_AREA = "I could not tell which part of life you are asking about. Please choose one, or ask in your own words.";
export const AREA_QUESTIONS = ["career", "marriage", "wealth"].map((area) => `What does my chart say about ${area}?`);

export type AskNext = (question: string, label: string) => void;

// NEXT-V192: the labels under an answer are in the answer's language, also after the page's language
// was switched.
export function VoicedAnswer({ voice, children, language = currentLanguage() }: { voice: Voice; children: ReactNode; language?: Language }) {
  // A guarded reply has no reading or fact behind it.
  const onlyReply = voice.paragraphs.every((paragraph) => paragraph.kind === "reply");
  return <article className="voiced-answer">
    <div className="voice" data-voice={voice.response_version}>
      {voice.paragraphs.map((paragraph) => <p key={paragraph.text} data-kind={paragraph.kind} lang={textLanguage(paragraph.text)}>{paragraph.text}</p>)}
      {voice.note && <p className="voice-note" lang={textLanguage(voice.note)}>{voice.note}</p>}
    </div>
    {!onlyReply && <details className="voice-behind"><summary lang={textLanguage(t(BEHIND_HEADING, language))}>{t(BEHIND_HEADING, language)}</summary>{children}</details>}
  </article>;
}

/** Up to three questions of the existing set; a tap asks at once. */
export function AskNextChips({ questions, onAsk, disabled, language = currentLanguage() }: { questions: string[]; onAsk: AskNext; disabled: boolean; language?: Language }) {
  if (!questions.length) return null;
  return <div className="ask-next" role="group" aria-label={t(ASK_NEXT_HEADING, language)} lang={textLanguage(t(ASK_NEXT_HEADING, language))}>
    <strong>{t(ASK_NEXT_HEADING, language)}</strong>
    <div className="prompt-chips">{questions.map((question) => <button type="button" key={question} disabled={disabled} onClick={() => onAsk(question, suggestionLabel(question, language))}>{suggestionLabel(question, language)}</button>)}</div>
  </div>;
}
