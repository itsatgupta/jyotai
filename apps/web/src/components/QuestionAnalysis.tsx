import { useEffect, useRef, useState } from "react";

import "./QuestionAnalysis.css";
import { CareerComparison } from "./CareerComparison";
import { HoroscopeDownload } from "./HoroscopeDownload";
import { PlainWords } from "./PlainWords";
import { InShort } from "./InShort";
import { TextsSay } from "./TextsSay";
import { AREA_QUESTIONS, AskNextChips, VoicedAnswer, WHICH_AREA } from "./Voice";
import { suggestionLabel } from "../lib/suggestions";
import { listedReadings } from "../lib/textsSay";
import { PendingNote } from "./Reading";
import { labelText } from "../lib/labels";
import { YogasInAnswer } from "./Yogas";
import { VargasInAnswer } from "./Vargas";
import { AstrologersViewLoader, GENERAL_APPROVAL_LABEL } from "./AstrologersView";
import { DASHA_CONTEXT_HEADING, DOMAIN_SECTION_HEADINGS, SECTION_HEADINGS } from "./sectionHeadings";
import type { CareerYearComparison, AnalysisResult, BirthInput, CareerClaimLedger, CareerTimingContext, ConsultationMessage, ConsultationSection, DetailedComposedAnswer, Intent, Localization, ProvisionalInterpretation, RuleReviewType, Selection } from "../lib/contracts";
import { titleCase } from "../lib/format";
import { currentLanguage, formatDate, planetName, t, tf, textLanguage, type Language } from "../lib/i18n";
import { HINDI_MONTHS } from "../lib/hindi";
import { DRAFT_ITEMS_AVAILABLE, GENERAL_APPROVAL_HEADING, GENERAL_APPROVAL_NOTE, NO_DRAFTS_HINT, OWNER_APPROVED_HEADING, OWNER_APPROVED_NOTE, PROVISIONAL_TOGGLE_LABEL, REVIEWED_HEADING, reviewedNote } from "../lib/provisional";

const prompts = ["Career", "Wealth", "Education", "Business", "Children", "Spirituality", "Travel", "Friends"];
// Timing lines the API appends to a non-ledger answer; NEXT-CLEANUP-01 adds the factual line
// used outside Career.
const timingSentences = ["No approved timing rule applies to this answer.", "No reviewed timing rule is available for this area.", "इस उत्तर पर कोई स्वीकृत समय-नियम लागू नहीं होता।", "इस क्षेत्र के लिए कोई समीक्षित समय-नियम उपलब्ध नहीं है।"] as const;
const unsupportedDomains = new Set(["property", "marriage", "health"]);
// The domains answered on the domain template (NEXT-WEALTH-01 … NEXT-EDUCATION-01).
const templateDomains = new Set(["marriage", "wealth", "property", "children", "education"]);

type ClaimReference = { reference_turn_id: string; claim_ids: string[] };
type AnalyzeAction = (question: string, displayQuestion?: string, reference?: ClaimReference) => Promise<boolean | void>;

export function QuestionAnalysis({ result, messages, onNewConsultation, onAnalyze, loading, error, sessionExpired = false, showProvisional = false, onShowProvisionalChange, horoscope }: { result: AnalysisResult | null; messages?: ConsultationMessage[]; onNewConsultation?: () => void; onAnalyze: AnalyzeAction; loading: boolean; error: string; sessionExpired?: boolean; showProvisional?: boolean; onShowProvisionalChange?: (value: boolean) => void; horoscope?: { birth: BirthInput; asOf: string } }) {
  const [question, setQuestion] = useState("");
  // NEXT-ADFIXES: on a phone the follow-up box is one line while an answer is read, and opens at a
  // tap (integration.css). State, not :focus-within: iOS does not focus a tapped button.
  const [composing, setComposing] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);
  useEffect(() => {
    if (!composing) return;
    const leave = (event: Event) => { if (event.target instanceof Node && !formRef.current?.contains(event.target)) setComposing(false); };
    document.addEventListener("pointerdown", leave);
    document.addEventListener("focusin", leave);
    return () => { document.removeEventListener("pointerdown", leave); document.removeEventListener("focusin", leave); };
  }, [composing]);
  // NEXT-HINDI-01: a suggestion shown in Hindi sends the English question it stands for (routing
  // never depends on the language); the thread shows what the reader saw.
  const chipQuestions = useRef(new Map<string, string>());
  const offer = (english: string, shown = suggestionLabel(english)) => { chipQuestions.current.set(shown, english); return shown; };
  const threadRef = useRef<HTMLDivElement>(null);
  const followLatest = useRef(true);
  useEffect(() => {
    const trackPosition = () => { followLatest.current = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 160; };
    window.addEventListener("scroll", trackPosition, { passive: true });
    window.addEventListener("resize", trackPosition);
    return () => { window.removeEventListener("scroll", trackPosition); window.removeEventListener("resize", trackPosition); };
  }, []);
  useEffect(() => {
    if (!messages?.length || !followLatest.current) return;
    const frame = window.requestAnimationFrame(() => {
      const latest = threadRef.current?.lastElementChild?.querySelector(".consultation-assistant");
      latest?.scrollIntoView?.({ block: "start", behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [messages?.length]);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim() || loading || sessionExpired) return;
    const asked = question.trim();
    const english = chipQuestions.current.get(asked);
    const accepted = await (english && english !== asked ? onAnalyze(english, asked) : onAnalyze(asked));
    if (accepted !== false) { setQuestion(""); setComposing(false); }
  }
  function onQuestionKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }
  const last = messages?.slice().reverse().find((message) => Boolean(message.response.analysis));
  const latestComparison = messages?.length ? comparisonOf(messages[messages.length - 1]) : null;
  const suggestionGroups: SuggestionGroup[] = latestComparison ? [{ items: comparisonFollowUps(latestComparison) }] : last ? followUpGroups(last) : [];
  // NEXT-V150: the consultation's first answer opens its "In plain words" panel.
  const firstAnswered = messages?.findIndex((message) => (message.response.analysis?.answers?.length ?? 0) > 0) ?? -1;
  const explainYear = (question: string, label: string) => { void onAnalyze(question, label); };
  const suggestions = suggestionGroups.map((group) => group.items.length > 0 && <div className="prompt-chips" key={group.part ?? "follow-ups"} aria-label={group.part ? tf("Suggested follow-ups for “{part}”", { part: group.part }) : t("Suggested follow-ups")}>{group.items.map((suggestion) => <button type="button" key={suggestion} onClick={() => setQuestion(offer(suggestion))}>{suggestionLabel(suggestion)}</button>)}</div>);
  // NEXT-VOICE: beside an answer in the astrologer's voice, the questions about its evidence fold away.
  const voiced = last?.response.analysis?.answers?.some((answer) => answer.voice) ?? false;
  const compact = Boolean(messages?.length) && !composing && !loading && !error && !sessionExpired;
  return <section className="question-section consult-section" id="ask-jyotishai" aria-labelledby="ask-heading">
    <div className="consultation-workspace" aria-label={t("Consultation workspace")}>
      <div className="consultation-toolbar"><div><h2 id="ask-heading">{t("Consultation")}</h2><span>{t(sessionExpired ? "Session ended" : messages?.length ? "Conversation in progress" : "New conversation")}</span></div>{onShowProvisionalChange && <div className="provisional-switch"><label className="provisional-toggle"><input type="checkbox" role="switch" checked={showProvisional} aria-describedby={DRAFT_ITEMS_AVAILABLE ? undefined : "provisional-hint"} onChange={(event) => onShowProvisionalChange(event.target.checked)} /><span>{t(PROVISIONAL_TOGGLE_LABEL)}</span></label>{!DRAFT_ITEMS_AVAILABLE && <span className="provisional-hint" id="provisional-hint">{t(NO_DRAFTS_HINT)}</span>}</div>}{onNewConsultation && <button type="button" onClick={() => { setQuestion(""); onNewConsultation(); }} disabled={loading}>{t("New Consultation")}</button>}</div>
      {messages && messages.length > 0 ? <div className="consultation-thread" role="log" aria-label={t("Consultation conversation")} aria-live="polite" ref={threadRef}>{messages.map((message, index) => <article className="consultation-turn" key={message.response.state.turn_id} data-turn={index + 1}>
        <div className="consultation-user"><span>{t("You")}</span><p className="consultation-question">{message.question}</p></div>
        <div className={`consultation-assistant ${message.response.status}`}><span className="eyebrow">{t("AstroAtul")}</span>
          <PendingNote response={message.response} />
          {message.response.analysis ? <><AnalysisPanels result={message.response.analysis} onExplainYear={explainYear} loading={loading || sessionExpired} showProvisional={showProvisional} first={index === firstAnswered} language={answerLanguage(message.response)} />{horoscope && message.response.analysis.answers?.some((answer) => answer.texts_say) && <HoroscopeDownload birth={horoscope.birth} asOf={horoscope.asOf} language={answerLanguage(message.response)} />}{index === messages.length - 1 && !sessionExpired && <AskNextChips questions={askNext(message.response.analysis)} onAsk={explainYear} disabled={loading} language={answerLanguage(message.response)} />}</> : <div className="consultation-reply">{message.response.status === "clarification" && !offersQuestions(message.response) && <h3>{t("Choose what to explain")}</h3>}{message.response.career_comparison ? <CareerComparison comparison={message.response.career_comparison} onExplainYear={explainYear} disabled={loading || sessionExpired} /> : <FollowUpReply reply={message.response.reply} sections={message.response.consultation_sections} />}{message.response.choices?.length ? <ServerChoices response={message.response} prior={messages.slice(0, index).reverse().find((item) => item.response.analysis) ?? null} onAnalyze={onAnalyze} loading={loading || sessionExpired} /> : message.response.status === "clarification" && <ClarificationChoices prior={messages.slice(0, index).reverse().find((item) => item.response.analysis) ?? null} onAnalyze={onAnalyze} loading={loading || sessionExpired} />}{message.response.source_references.length > 0 && <details className="reply-evidence"><summary>{t("View approved sources and claim references")}</summary><p>{message.response.source_references.join("; ")}</p><p>{t("Resolved claims:")} {message.response.resolved_claim_ids.join(", ") || "—"}</p></details>}</div>}
        </div>
      </article>)}</div> : <div className="consultation-empty"><span aria-hidden="true">✦</span><p>{t("Your conversation will appear here. Ask a question to begin.")}</p></div>}
      <form className={`question-form consult-card${compact ? " is-compact" : ""}`} ref={formRef} onSubmit={submit} onFocus={() => setComposing(true)} onClick={() => setComposing(true)} aria-busy={loading}>
        <label htmlFor="question">{t(messages?.length ? "Ask a follow-up" : "Your astrology question")}</label>
        <textarea id="question" value={question} onChange={(event) => { setQuestion(event.target.value); setComposing(true); }} onKeyDown={onQuestionKeyDown} placeholder={t(messages?.length ? "Ask a follow-up…" : "What would you like to ask about your chart?")} rows={2} readOnly={loading} disabled={sessionExpired} enterKeyHint="send" />
        {!messages?.length && <div className="prompt-chips" aria-label={t("Question prompts")}>{prompts.map((prompt) => <button type="button" key={prompt} onClick={() => setQuestion(offer(`What does my chart say about ${prompt.toLowerCase()}?`, tf("What does my chart say about {area}?", { area: t(prompt.toLowerCase()) })))}>{t(prompt)}</button>)}<button type="button" onClick={() => setQuestion(offer("When is a career-related period indicated?"))}>{t("Career timing")}</button></div>}
        {!sessionExpired && (voiced && suggestionGroups.some((group) => group.items.length > 0) ? <details className="evidence-questions"><summary>{t("Ask about the evidence")}</summary>{suggestions}</details> : suggestions)}
        <div className="question-form-footer"><span>{t(sessionExpired ? "This session ended. Start a new consultation to continue." : "Enter to send · Shift+Enter for a new line")}</span><button className="button primary" disabled={loading || sessionExpired || !question.trim()}>{t(loading ? "Reviewing evidence…" : "Ask AstroAtul")}</button></div>
        {loading && <p className="section-status" role="status">{t("Reviewing the available chart evidence…")}</p>}
        {error && <div className="question-error" role="alert"><strong>{t(sessionExpired ? "This consultation has ended." : "We couldn’t answer that question right now.")}</strong><span>{error}</span></div>}
      </form>
    </div>
    {!messages && result && <><PendingNote response={result} /><AnalysisPanels result={result} showProvisional={showProvisional} first language={answerLanguage(result)} /></>}
  </section>;
}

/** The language an answer is written in: an answer in Hindi says so, unless it fell back. */
function answerLanguage(response: { localization?: Partial<Localization> | null }): Language {
  return response.localization?.language === "hi" && !response.localization.fallback ? "hi" : "en";
}

/** NEXT-V192: whole questions to tap (no reading of the earlier answer to choose from). */
function offersQuestions(response: ConsultationMessage["response"]): boolean {
  return Boolean(response.choices?.length) && response.choices!.every((choice) => choice.claim_ids.length === 0);
}

function ServerChoices({ response, prior, onAnalyze, loading }: { response: ConsultationMessage["response"]; prior: ConsultationMessage | null; onAnalyze: AnalyzeAction; loading: boolean }) {
  // A choice without claim ids (e.g. "Career" for a bare year comparison) needs no prior
  // analysed turn and is sent without a turn reference.
  const choices = (response.choices ?? []).filter((choice) => prior || choice.claim_ids.length === 0);
  if (!choices.length) return null;
  return <div className="clarification-choices" aria-label={t(response.status === "clarification" ? "Choose what to explain" : "Explore further")}><p>{t(response.status === "clarification" ? "Choose one:" : "Explore further:")}</p>{choices.map((choice) => <button type="button" key={`${choice.label}-${choice.claim_ids.join(",")}`} disabled={loading} onClick={() => void onAnalyze(choice.question, choice.label, prior ? { reference_turn_id: prior.response.state.turn_id, claim_ids: choice.claim_ids } : undefined)}>{choice.label}</button>)}</div>;
}

function ClarificationChoices({ prior, onAnalyze, loading }: { prior: ConsultationMessage | null; onAnalyze: AnalyzeAction; loading: boolean }) {
  const analysis = prior?.response.analysis;
  const ledger = analysis?.answers[0]?.claim_ledger;
  if (!ledger) return null;
  const choices = ledger.claims.filter((claim) => claim.kind === "APPROVED_INTERPRETATION" || claim.kind === "APPROVED_TIMING_INTERPRETATION" || (claim.kind === "INSUFFICIENT_EVIDENCE" && claim.claim_id.includes("timing")));
  if (choices.length < 2) return null;
  const placement = ledger.claims.find((claim) => claim.kind === "CALCULATED_FACT")?.permitted_wording ?? "";
  const house = placement.match(/\bin the (\w+) house\b/i)?.[1];
  const year = analysis?.routing.intents[0]?.time_range?.start_date.slice(0, 4);
  return <div className="clarification-choices" aria-label={t("Choose an approved claim to explain")}><p>{t("Choose a reference from the answer above:")}</p>{choices.map((claim) => <button type="button" key={claim.claim_id} disabled={loading} onClick={() => void onAnalyze(`Explain claim ${claim.claim_id}`, clarificationLabel(claim, house, year), { reference_turn_id: prior!.response.state.turn_id, claim_ids: [claim.claim_id] })}>{clarificationLabel(claim, house, year)}</button>)}</div>;
}

function clarificationLabel(claim: CareerClaimLedger["claims"][number], house?: string, year?: string) {
  if (currentLanguage() === "hi") {
    if (claim.kind === "APPROVED_INTERPRETATION") return t("Explain the natal Career interpretation");
    if (claim.kind === "INSUFFICIENT_EVIDENCE") return year ? tf("Explain the {year} Career timing limitation", { year }) : t("Explain the Career timing limitation");
    const hindiLords = claim.period_lords ?? [];
    if (hindiLords.length) return hindiLords[1] ? tf("Explain the reviewed timing indication for {md} Mahadasha with {ad} Antardasha", { md: planetName(hindiLords[0]), ad: planetName(hindiLords[1]) }) : tf("Explain the reviewed timing indication for {md} Mahadasha", { md: planetName(hindiLords[0]) });
    return t("Explain the reviewed Career timing period");
  }
  if (claim.kind === "APPROVED_INTERPRETATION") return `Explain the ${house ? `${house}-house` : "natal"} Career interpretation`;
  if (claim.kind === "INSUFFICIENT_EVIDENCE") return `Explain the ${year ? `${year} ` : ""}Career timing limitation`;
  const lords = claim.period_lords ?? [];
  if (lords.length) return `Explain the reviewed timing indication for ${titleCase(lords[0])} Mahadasha${lords[1] ? ` with ${titleCase(lords[1])} Antardasha` : ""}`;
  return `Explain the reviewed Career timing period`;
}

function comparisonOf(message: ConsultationMessage): CareerYearComparison | null {
  return message.response.career_comparison ?? message.response.analysis?.answers.find((answer) => answer.career_comparison)?.career_comparison ?? null;
}

function comparisonFollowUps(comparison: CareerYearComparison): string[] {
  return ["Why?", `Explain ${comparison.years[0]}`, `Explain ${comparison.years[1]}`];
}

type SuggestionGroup = { part?: string; items: string[] };

// NEXT-LAUNCH-01 (open item 28): after a combined answer, follow-ups for each answered part.
// With one answered part the consultation anchors follow-ups to it, so its own follow-ups
// apply; with several, each part's button asks that part on its own.
function followUpGroups(message: ConsultationMessage): SuggestionGroup[] {
  const analysis = message.response.analysis;
  if (!analysis || analysis.routing.status !== "routable") return [];
  const parts = analysis.parts ?? [];
  if (!parts.length) return analysis.answers.length === 1 ? [{ items: followUps(analysis, 0) }] : [];
  const answered = parts.map((part, index) => ({ part, index })).filter(({ part, index }) => !part.guarded && analysis.answers[index]);
  if (answered.length === 1) {
    const { part, index } = answered[0];
    const items = followUps(analysis, index);
    // An outlook part (no periods, no claims) still gets a button: "Which Dasha applies?" is
    // answered for a domain-template answer by pointing to a timing question for that domain.
    if (!items.length && templateDomains.has(analysis.routing.intents[index]?.domain ?? "")) items.push("Which Dasha applies?");
    return [{ part: part.question, items }];
  }
  return answered.map(({ part }) => ({ part: part.question, items: [part.question] }));
}

function followUps(analysis: AnalysisResult, index: number): string[] {
  const answer = analysis.answers[index];
  const intent = analysis.routing.intents[index];
  const claims = answer.claim_ledger?.claims ?? [];
  const suggestions: string[] = [];
  if (claims.filter((claim) => claim.kind === "APPROVED_INTERPRETATION").length === 1) suggestions.push("Which planetary placement supports this?");
  // NEXT-EDUCATION-01 (A2): after every domain answer that lists periods, as after a Career year answer.
  const listsPeriods = answer.consultation_sections?.some((section) => section.kind === "periods") ?? false;
  if ((intent?.domain === "career" && intent?.time_range) || listsPeriods) suggestions.push("Which Dasha applies?");
  const approved = claims.filter((claim) => claim.kind === "APPROVED_INTERPRETATION" || claim.kind === "APPROVED_TIMING_INTERPRETATION");
  if (approved.length === 1) suggestions.push("Why did you say that?");
  if (approved.length === 1 && answer.timing && (answer.timing.status === "NO_MATCH" || answer.timing.status === "UNKNOWN")) suggestions.push("Why no reviewed Career timing rule matched?");
  if (claims.length > 0) suggestions.push("What does this interpretation NOT establish?");
  const range = intent?.time_range;
  if (range && range.start_date.slice(0, 4) === range.end_date.slice(0, 4) && intent?.domain === "career") suggestions.push(`What about ${Number(range.start_date.slice(0, 4)) + 1}?`);
  return suggestions;
}

// The router's issues that are about the time of a question, not about its subject.
const TIME_ISSUES = new Set(["invalid_time_range", "reference_instant_required"]);

/** NEXT-VOICE: the questions to offer under the latest answer. */
function askNext(analysis: AnalysisResult): string[] {
  if (analysis.routing.status !== "routable") return analysis.routing.issues.length && !analysis.routing.issues.some((issue) => TIME_ISSUES.has(issue)) ? AREA_QUESTIONS : [];
  return analysis.answers?.flatMap((answer) => answer.voice?.follow_ups.map((item) => item.question) ?? []).slice(0, 3) ?? [];
}

type ExplainYear = (question: string, label: string) => void;

function AnalysisPanels({ result, onExplainYear, loading = false, showProvisional = false, first = false, language }: { result: AnalysisResult; onExplainYear?: ExplainYear; loading?: boolean; showProvisional?: boolean; first?: boolean; language: Language }) {
  if (result.routing.status !== "routable") return result.routing.issues.some((issue) => TIME_ISSUES.has(issue)) || !result.routing.issues.length ? <article className="notice warning"><strong>{t(result.routing.status === "unsupported" ? "This question is not supported yet." : "A clarification is needed.")}</strong><span>{result.routing.issues.map((issue) => t(titleCase(issue))).join(" · ") || t("Please ask a supported domain question.")}</span></article> : <div className="voice"><p data-kind="reply">{t(WHICH_AREA)}</p></div>;
  return <div className="analysis-results"><DetailedAnswers answers={result.answers ?? []} selections={result.selections} intents={result.routing.intents} onExplainYear={onExplainYear} loading={loading} showProvisional={showProvisional} first={first} language={language} /></div>;
}

function QuestionUnderstanding({ intents }: { intents: Intent[] }) {
  return <details className="routing-details"><summary>{t("How AstroAtul understood your question")}</summary><p>{t("Your question is organized into separate supported domains before evidence is selected.")}</p><div className="intent-grid">{intents.map((intent) => <article className="intent-card" key={intent.intent_id}><strong>{tf("{domain} question", { domain: t(titleCase(intent.domain)) })}</strong><dl><dt>{t("Question shape")}</dt><dd>{t(titleCase(intent.shape))}</dd><dt>{t("Requires timing")}</dt><dd>{t(intent.requires_timing ? "Yes" : "No")}</dd></dl></article>)}</div></details>;
}

function DetailedAnswers({ answers, selections, intents, onExplainYear, loading = false, showProvisional = false, first = false, language }: { answers: DetailedComposedAnswer[]; selections: Selection[]; intents: Intent[]; onExplainYear?: ExplainYear; loading?: boolean; showProvisional?: boolean; first?: boolean; language: Language }) {
  return <section className="detailed-answers" aria-live="polite">{answers.length ? answers.map((answer, index) => { const body = answer.career_comparison ? <article className="detailed-answer comparison-answer" key={`${answer.interpretation_contract_sha256}-${index}`}><InShort sentences={answer.in_short} section="answer" /><TextsSay section={answer.texts_say} first={first && index === 0} /><CareerComparison comparison={answer.career_comparison} onExplainYear={onExplainYear} disabled={loading} /><PlainWords explanation={answer.plain_words} showProvisional={showProvisional} open={first && index === 0} listed={listedReadings(answer.texts_say)} /><AstrologersViewLoader ticket={answer.astro_view_ticket} showProvisional={showProvisional} /><details className="evidence-details"><summary>{t("View the sources and method")}</summary><p className="evidence-state-line">{tf("Comparison view {version} · ranking {status}", { version: answer.career_comparison.view_version, status: t(answer.career_comparison.ranking_status) })}</p><QuestionUnderstanding intents={intents} /></details></article> : <DetailedAnswer key={`${answer.interpretation_contract_sha256}-${index}`} answer={answer} selection={selections[index]} intents={intents} showProvisional={showProvisional} first={first && index === 0} />; return answer.voice ? <VoicedAnswer key={`${answer.interpretation_contract_sha256}-${index}`} voice={answer.voice} language={language}>{body}</VoicedAnswer> : body; }) : <p className="section-status">{t("No answer was supplied for this question.")}</p>}</section>;
}

function DetailedAnswer({ answer, selection, intents, showProvisional = false, first = false }: { answer: DetailedComposedAnswer; selection: Selection | undefined; intents: Intent[]; showProvisional?: boolean; first?: boolean }) {
  // NEXT-PROVISIONAL-01: provisional content renders apart from the reviewed answer, always
  // labelled. NEXT-GENERAL-APPROVAL: an item under the reviewer's general approval by default, a
  // draft only while the toggle is on.
  const items = answer.provisional_interpretations ?? [];
  const approved = items.filter((item) => item.approval === "REVIEWER_GENERAL_APPROVAL" && !item.wording_held);
  // NEXT-V11-REVIEWED: the readings the reviewer approved, in their own part, labelled and dated.
  const reviewed = items.filter((item) => item.approval === "REVIEWER_APPROVED" && !item.wording_held);
  // NEXT-GENTLE-LIVE: gentler wordings of held readings, approved by the owner.
  // NEXT-V142: his approval is final; the earlier status is read too, while the API still sends it.
  const ownerApproved = items.filter((item) => (item.approval === "OWNER_APPROVED_FINAL" || item.approval === "OWNER_APPROVED_REVIEW_PENDING") && !item.wording_held);
  const drafts = showProvisional ? items.filter((item) => item.approval === undefined || item.approval === "DRAFT") : [];
  const timingSentence = timingSentences.find((sentence) => answer.answer.endsWith(sentence));
  const hasTiming = timingSentence !== undefined;
  const directAnswer = timingSentence ? answer.answer.slice(0, -timingSentence.length).trim() : answer.answer;
  const details = answer.evidence ?? [];
  const narrative = answer.narrative;
  const ledger = answer.claim_ledger;
  const allPlannedSections = answer.consultation_sections ?? [];
  const glance = allPlannedSections.find((section) => section.kind === "glance");
  const plannedSections = allPlannedSections.filter((section) => section.kind !== "glance");
  const hasPlannedConsultation = plannedSections.length > 0;
  // NEXT-UX-SUMMARY: the calculated chronology and lord relationships sit in a collapsed
  // "Chart details" disclosure; Why, natal context and Reviewed timing stay visible.
  const visibleSections = plannedSections.slice(1).filter((section) => !CHART_DETAIL_KINDS.has(section.kind));
  const chartDetails = plannedSections.filter((section) => CHART_DETAIL_KINDS.has(section.kind));
  const glanceYear = answer.career_answer_plan?.requested_time_scope?.start_date.slice(0, 4);
  const timingFocus = ledger?.requested_question_shape === "period" || ledger?.requested_question_shape === "promotion";
  const supportedClaims = ledger?.claims.filter((claim) => hasPlannedConsultation ? claim.kind === "APPROVED_INTERPRETATION" || claim.kind === "APPROVED_TIMING_INTERPRETATION" : timingFocus ? claim.kind === "APPROVED_TIMING_INTERPRETATION" : claim.kind === "APPROVED_INTERPRETATION") ?? [];
  const placement = ledger?.claims.find((claim) => claim.kind === "CALCULATED_FACT")?.permitted_wording;
  const natalInterpretations = ledger?.claims.filter((claim) => claim.kind === "APPROVED_INTERPRETATION").map((claim) => claim.permitted_wording) ?? [];
  const primaryAnswer = ledger ? natalInterpretations.reduce((value, wording) => value.replace(wording, ""), placement ? directAnswer.replace(placement, "") : directAnswer).trim() : directAnswer;
  const unsupported = selection && unsupportedDomains.has(selection.question_intent.domain);
  // With no matched timing rule the Overview only repeats the glance, so the view hides it;
  // the direct section stays in the data (and in the plain-text answer).
  // NEXT-V160: likewise an Overview made only of the placement and the reviewed statement, each of
  // which has its own part, with its own label, just below.
  const hideOverview = hasPlannedConsultation
    ? Boolean(glance) && (answer.career_answer_plan?.timing_evidence_ids.length ?? 0) === 0
    : Boolean(ledger) && !unsupported && !primaryAnswer;
  const answerDomain = selection?.question_intent.domain ?? intents[0]?.domain;
  const state = t(!selection || (!selection.selected_matched.length && !selection.relevant_unknown.length && !selection.relevant_unmatched.length) ? "No approved rule" : selection.selected_matched.length ? "MATCH · reviewed evidence" : selection.relevant_unknown.length ? "UNKNOWN · could not evaluate" : "NO_MATCH/FALSE · rule did not match");
  // NEXT-V150: the approved readings are listed in plain words at the top; their full wordings, as
  // recorded, are one tap away, and the blocks below do not repeat them.
  const listed = listedReadings(answer.texts_say);
  // NEXT-ADFIXES: the "no approved reading" line speaks of the area's own rules only. An area with
  // none (family) can still have readings that apply (its house lords), listed just above.
  const readingsAbove = answer.texts_say?.groups?.some((group) => group.scope === "area" && group.items.length > 0) ?? false;
  const noReadingLine = !hasPlannedConsultation && (unsupported || (Boolean(answer.corpus_limitation) && !ledger && !narrative));
  const onlyReadingsAbove = noReadingLine && readingsAbove;
  const fullReadings = <>
    {reviewed.length > 0 && <ApprovedReadings items={reviewed} heading={REVIEWED_HEADING} note={reviewedNote(reviewed)} className="reviewed-readings general-approval-readings" />}
    {approved.length > 0 && <ApprovedReadings items={approved} heading={GENERAL_APPROVAL_HEADING} note={t(GENERAL_APPROVAL_NOTE)} className="general-approval-readings" />}
    {ownerApproved.length > 0 && <ApprovedReadings items={ownerApproved} heading={OWNER_APPROVED_HEADING} note={t(OWNER_APPROVED_NOTE)} className="owner-approved-readings general-approval-readings" />}
  </>;
  const hasReadings = reviewed.length + approved.length + ownerApproved.length > 0;
  return <article className="detailed-answer">
    <InShort sentences={answer.in_short} section="answer" />
    <TextsSay section={answer.texts_say} first={first} />
    {glance && <YearGlance section={glance} year={glanceYear} />}
    {!hideOverview && <section className="direct-answer"><h4>{t("Overview")}</h4>
      {onlyReadingsAbove ? null : hasPlannedConsultation ? <p>{plannedSections[0].text}</p> : unsupported ? <p>{t("No approved reading is available for this area yet.")}</p> : ledger ? <p>{primaryAnswer}</p> : narrative ? <><p>{narrative.summary}</p><p>{narrative.explanation}</p><p>{narrative.question_relevance}</p>{narrative.follow_up && <p>{narrative.follow_up}</p>}</> : <p>{directAnswer}</p>}
      {(onlyReadingsAbove || (answer.corpus_limitation && !ledger)) && <p className="muted">{t("This answer uses the readings approved so far.")}</p>}
    </section>}
    {hasPlannedConsultation && visibleSections.map((section) => <ConsultationBlock key={section.kind} section={section} domain={answerDomain} />)}
    {hasPlannedConsultation && chartDetails.length > 0 && <details className="chart-details"><summary>{t(CHART_DETAILS_HEADING)}</summary>{chartDetails.map((section) => <ConsultationBlock key={section.kind} section={section} domain={answerDomain} />)}</details>}
    {!hasPlannedConsultation && ledger && placement && <section className="fact-panel"><span className="eyebrow">{t("02 · Calculated fact")}</span><h4>{t("Calculated placement")}</h4><p>{placement}</p></section>}
    {!hasPlannedConsultation && ledger && natalInterpretations.length > 0 && <section className="reviewed-panel"><span className="eyebrow">{t("03 · Reviewed context")}</span><h4>{t("Reviewed interpretation")}</h4>{natalInterpretations.map((wording) => <p key={wording} lang={textLanguage(wording)}>{wording}</p>)}</section>}
    {!unsupported && !hasPlannedConsultation && <>
      {!ledger && (answer.why_it_applies?.length ?? 0) > 0 && <section><h4>{t("Why this applies")}</h4><ul>{answer.why_it_applies?.map((item) => <li key={item}>{item}</li>)}</ul></section>}
      {!ledger && (answer.reviewed_interpretations?.length ?? 0) > 0 && <section><h4>{t("Reviewed interpretation")}</h4>{answer.reviewed_interpretations?.map((item) => <p key={item} lang={textLanguage(item)}>{item}</p>)}</section>}
      {!ledger && (answer.limitations?.length ?? 0) > 0 && <section><h4>{t("What this does not establish")}</h4><ul>{answer.limitations?.map((item) => <li key={item}>{item}</li>)}</ul></section>}
      {answer.timing ? <CareerTiming timing={answer.timing} concise={Boolean(ledger)} /> : hasTiming && <section><h4>{t("Timing")}</h4><p>{timingSentence}</p></section>}
      {ledger && (answer.limitations?.length ?? 0) > 0 && <section className="limitation-panel"><h4>{t("What this does not establish")}</h4><ul>{answer.limitations?.map((item) => <li key={item}>{item}</li>)}</ul></section>}
    </>}
    {!answer.texts_say ? fullReadings : hasReadings && <details className="full-readings"><summary>{t(FULL_READINGS_HEADING)}</summary>{fullReadings}</details>}
    {drafts.length > 0 && <ProvisionalInterpretations items={drafts} />}
    <YogasInAnswer result={answer.yogas} listed={listed} />
    <VargasInAnswer result={answer.vargas} listed={listed} />
    <PlainWords explanation={answer.plain_words} showProvisional={showProvisional} open={first} listed={listed} />
    <AstrologersViewLoader ticket={answer.astro_view_ticket} showProvisional={showProvisional} />
    <details className="evidence-details"><summary>{t("View the sources and method")}</summary>
      <p className="evidence-state-line">{unsupported ? t("No approved rule") : ledger && answer.timing ? tf("Natal {state} · Career timing {status}", { state, status: t(answer.timing.status) }) : state}</p>
      {hasPlannedConsultation && answer.career_answer_plan && <div className="dasha-audit"><p><strong>{t("Answerability:")}</strong> {t(answer.career_answer_plan.answerability.replaceAll("_", " "))}</p>{answer.career_answer_plan.dasha_segments.map((segment) => <p key={segment.segment_id}><strong>{tf("{md} Mahadasha / {ad} Antardasha:", { md: planetName(segment.mahadasha_lord), ad: planetName(segment.antardasha_lord) })}</strong> {tf("overlap {start} to {end} (end exclusive). Source Mahadasha {mdStart} to {mdEnd}; source Antardasha {adStart} to {adEnd}.", { start: formatTimingInstant(segment.effective_start), end: formatTimingInstant(segment.effective_end), mdStart: formatTimingInstant(segment.mahadasha_start), mdEnd: formatTimingInstant(segment.mahadasha_end), adStart: formatTimingInstant(segment.antardasha_start), adEnd: formatTimingInstant(segment.antardasha_end) })}</p>)}</div>}
      {hasPlannedConsultation && <SynthesisCitations section={plannedSections.find((section) => section.kind === "why")} />}
      {hasPlannedConsultation && <DashaContextFacts section={plannedSections.find((section) => section.kind === "dasha_context")} />}
      {ledger ? <div className="claim-list">{supportedClaims.length > 0 && <p><strong>{t("Approved interpretation sources:")}</strong> {supportedClaims.map((claim) => `${claim.rule_ids[0]} · ${claim.source_reference}`).join("; ")}</p>}<details className="technical-disclosure"><summary>{t("Technical claim and rule details")}</summary>{ledger.claims.map((claim) => <article className="evidence-item" key={claim.claim_id}><strong>{claim.kind === "CALCULATED_FACT" ? t("Calculated placement fact") : claim.kind === "INSUFFICIENT_EVIDENCE" ? t("Nonmatching or unavailable rule diagnostic") : t(titleCase(claim.kind))} · {t(claim.evaluation_status)}</strong><dl><dt>{t("Claim ID")}</dt><dd>{claim.claim_id}</dd><dt>{t(claim.kind === "CALCULATED_FACT" ? "Interpretive rule" : "Rule")}</dt><dd>{claim.kind === "CALCULATED_FACT" ? t("Not applicable to a calculated fact") : claim.rule_ids.join(", ") || "—"}</dd><dt>{t(claim.kind === "CALCULATED_FACT" ? "Linked interpretation evidence ID" : "Evidence ID")}</dt><dd>{claim.evidence_item_ids.join(", ") || "—"}</dd><dt>{t("Fact")}</dt><dd>{claim.fact_ids.join(", ") || "—"}</dd><dt>{t(claim.kind === "CALCULATED_FACT" ? "Calculated fact provenance" : "Source / locator")}</dt><dd>{claim.source_reference}</dd><dt>{t("Methodology")}</dt><dd>{claim.methodology_version} · {claim.calculation_version}</dd>{claim.authorized_precision && <><dt>{t("Precision")}</dt><dd>{t(titleCase(claim.authorized_precision))}</dd></>}{claim.timing_reference && <><dt>{t("Timing interval")}</dt><dd>{claim.timing_reference}</dd></>}{claim.missing_evidence.length > 0 && <><dt>{t("Missing")}</dt><dd>{claim.missing_evidence.join(", ")}</dd></>}</dl></article>)}{selection && <><p className="evidence-state-line">{selection.selected_matched.length} {t("MATCH")} · {selection.relevant_unmatched.length} {t("NO_MATCH/FALSE")} · {selection.relevant_unknown.length} {t("UNKNOWN")}</p><RuleDiagnostics selection={selection} /></>}</details></div> : !unsupported && details.length ? details.map((item, index) => <article className="evidence-item" key={`${item.source_section}-${index}`}><strong>{item.placement_explanation}</strong><span>{item.question_framing}</span><dl><dt>{t("Source work")}</dt><dd>{item.source_work}</dd><dt>{t("Source section")}</dt><dd>{item.source_section}</dd>{item.source_reference && <><dt>{t("Reference")}</dt><dd>{item.source_reference}</dd></>}<dt>{t("Chart scope")}</dt><dd>{t(item.chart_scope)} · {t(item.posture)}</dd></dl></article>) : <CorpusDetails selection={selection} />}
      {!ledger && selection && <details className="technical-disclosure"><summary>{t("Technical rule details")}</summary><p className="evidence-state-line">{selection.selected_matched.length} {t("MATCH")} · {selection.relevant_unmatched.length} {t("NO_MATCH/FALSE")} · {selection.relevant_unknown.length} {t("UNKNOWN")}</p><RuleDiagnostics selection={selection} /></details>}
      {hasPlannedConsultation && answer.timing && <CareerTiming timing={answer.timing} concise />}
      <RuleReviewTypes items={answer.rule_review_types} />
      {reviewed.length > 0 && <ProvisionalJustifications items={reviewed} heading={t("Readings reviewed by Pandit Shastri: full justification")} />}
      {approved.length > 0 && <ProvisionalJustifications items={approved} heading={t("Readings under general approval: full justification")} />}
      {ownerApproved.length > 0 && <ProvisionalJustifications items={ownerApproved} heading={t("Readings approved by AstroAtul's owner: full justification")} />}
      {drafts.length > 0 && <ProvisionalJustifications items={drafts} />}
      <QuestionUnderstanding intents={intents} />
    </details>
  </article>;
}

function CareerTiming({ timing, concise = false }: { timing: CareerTimingContext; concise?: boolean }) {
  return <section className="career-timing"><div className="timing-heading"><div><span className="eyebrow">{t("04 · Timing rules")}</span><h4>{t("Career Timing Context")}</h4></div><span className="timing-status">{t(timing.status === "MATCH" ? "Reviewed period context" : "Timing not established")}{timing.partially_supported ? t(" · partial range") : ""}</span></div>
    <p>{timing.message}</p>
    {timing.scope === "requested_range" && timing.requested_start_date && timing.requested_end_date && <p className="requested-period"><strong>{t("Requested period")}</strong> {tf("{start} through {end} (inclusive{zone}).", { start: timing.requested_start_date, end: timing.requested_end_date, zone: timing.calendar_timezone_offset ? `, UTC${timing.calendar_timezone_offset.slice(0, 3)}:${timing.calendar_timezone_offset.slice(3)}` : "" })}</p>}
    {timing.scope === "default_40_year_horizon" && <p>{t("Period checked: the next 40 years.")}</p>}
    {timing.scope === "historical_unbounded" && <p>{t("Period: in the past, where the timing rules do not apply.")}</p>}
    {timing.evaluated_start && timing.evaluated_end && <p>{tf("Evaluated interval: {start} to {end} (end exclusive).", { start: formatTimingDate(timing.evaluated_start, timing.calendar_timezone_offset), end: formatTimingDate(timing.evaluated_end, timing.calendar_timezone_offset) })}</p>}
    {timing.partially_supported && <p>{t("Only the part shown here was checked; the timing rules look ahead only.")}</p>}
    {timing.status === "UNSUPPORTED" && <p>{t("No Career timing evidence was evaluated for this request.")}</p>}
    {timing.status === "MATCH" && <div className="timing-windows">{timing.windows.map((window, index) => <article className="timing-window" key={`${window.rule_id}-${window.effective_start}-${window.effective_end}`}><span className="timing-step" aria-hidden="true">{String(index + 1).padStart(2, "0")}</span><div><span className={`timing-precision timing-precision-${window.precision.toLowerCase()}`}>{timingPrecisionLabel(window.precision)}</span><p className="timing-dates">{tf("Displayed intersection: {start} to {end} (end exclusive).", { start: formatTimingDate(window.effective_start, timing.calendar_timezone_offset), end: formatTimingDate(window.effective_end, timing.calendar_timezone_offset) })}</p>{index > 0 && Date.parse(window.effective_start) < Date.parse(timing.windows[index - 1].effective_end) && <p className="timing-overlap">{t("This period overlaps the previous displayed window.")}</p>}{window.mahadasha_lord && <p>{t("Calculated Mahadasha:")} {planetName(window.mahadasha_lord)}{window.antardasha_lord ? ` · ${t("Antardasha:")} ${planetName(window.antardasha_lord)}` : ""}</p>}{!concise && <><p>{t("Background for this period; this is not an event prediction.")}</p><h5>{t("Why this period applies")}</h5><p>{window.why_this_period_applies}</p><h5>{t("Source-backed timing interpretation")}</h5><p lang={textLanguage(window.reviewed_statement)}>{window.reviewed_statement}</p><h5>{t("What this does not establish")}</h5><ul>{window.limitations.map((item) => <li key={item}>{item}</li>)}</ul></>}<details className="timing-provenance"><summary>{t("View timing evidence & methodology")}</summary><dl><dt>{t("Displayed intersection UTC")}</dt><dd>{tf("{start} to {end} (end exclusive)", { start: formatTimingInstant(window.effective_start), end: formatTimingInstant(window.effective_end) })}</dd><dt>{t("Full period")}</dt><dd>{tf("{start} to {end} (end exclusive)", { start: formatTimingInstant(window.source_start), end: formatTimingInstant(window.source_end) })}</dd><dt>{t("Rule ID")}</dt><dd>{window.rule_id}</dd><dt>{t("Release")}</dt><dd>{timing.timing_release_id} {timing.timing_release_version}</dd><dt>{t("Source work")}</dt><dd>{window.source.source_work}</dd><dt>{t("Section")}</dt><dd>{window.source.section}</dd><dt>{t("Verse")}</dt><dd>{window.source.verse}</dd><dt>{t("Chart scope")}</dt><dd>{t(window.source.chart_scope)}</dd><dt>{t("Dasha scope")}</dt><dd>{t(window.source.dasha_scope)}</dd><dt>{t("Precision")}</dt><dd>{timingPrecisionLabel(window.source.precision)}</dd></dl></details></div></article>)}</div>}{timing.evaluated_start && timing.evaluated_end && <details className="timing-provenance"><summary>{t("View exact evaluated UTC interval")}</summary><p>{tf("{start} to {end} (end exclusive)", { start: formatTimingInstant(timing.evaluated_start), end: formatTimingInstant(timing.evaluated_end) })}</p></details>}</section>;
}

function formatTimingDate(value: string, offset?: string | null): string {
  const minutes = offset && /^[+-]\d{4}$/.test(offset) ? (offset[0] === "-" ? -1 : 1) * (Number(offset.slice(1, 3)) * 60 + Number(offset.slice(3, 5))) : null;
  const date = new Date(Date.parse(value) + (minutes ?? 0) * 60_000);
  if (currentLanguage() === "hi") return formatDate(date, minutes !== null ? "UTC" : undefined);
  return new Intl.DateTimeFormat("en", { dateStyle: "medium", ...(minutes !== null ? { timeZone: "UTC" } : {}) }).format(date);
}

function timingPrecisionLabel(precision: "BROAD_PERIOD" | "SUB_PERIOD"): string {
  return t(precision === "BROAD_PERIOD" ? "Broad period" : "Sub-period");
}

function formatTimingInstant(value: string): string {
  return new Date(value).toISOString().slice(0, 16).replace("T", " ") + " UTC";
}

function CorpusDetails({ selection }: { selection: Selection | undefined }) {
  if (!selection) return <p>{t("No sources are available.")}</p>;
  if (selection.relevant_unknown.length) return <p>{t("Some reviewed rules could not be evaluated because required chart facts were not available. UNKNOWN is not treated as a negative conclusion.")}</p>;
  return <p>{t("No matched reviewed rule is being presented as a negative conclusion.")}</p>;
}

function RuleDiagnostics({ selection }: { selection: Selection }) {
  const groups = [
    { label: t("Matched rules"), items: selection.selected_matched },
    { label: t("Rules that did not match"), items: selection.relevant_unmatched },
    { label: t("Rules awaiting facts"), items: selection.relevant_unknown },
  ];
  return <details className="rule-diagnostics"><summary>{t("View rule evaluation details")}</summary>{groups.map((group) => group.items.length > 0 && <section key={group.label}><h5>{group.label}</h5>{group.items.map((item) => <dl key={`${item.rule_id}-${item.rule_version}`}><dt>{t("Rule")}</dt><dd>{item.rule_id} · {item.rule_version}</dd><dt>{t("Status")}</dt><dd>{t(item.evaluation_status)}</dd><dt>{t("Resolved facts")}</dt><dd>{item.resolved_facts.map((fact) => fact.fact_id).join(", ") || "—"}</dd></dl>)}</section>)}{selection.excluded.length > 0 && <section><h5>{t("Excluded rules")}</h5>{selection.excluded.map((item) => <p key={`${item.rule_id}-${item.rule_version}`}>{item.rule_id} · {item.rule_version}: {t(item.exclusion_reason)}</p>)}</section>}</details>;
}

const CHART_DETAILS_HEADING = "Chart details";
const FULL_READINGS_HEADING = "Full wording of the approved readings";
const CHART_DETAIL_KINDS = new Set<ConsultationSection["kind"]>(["dasha", "dasha_context"]);
// Sections whose server sentences are shown one per line (nothing is reworded here).
const LIST_KINDS = new Set<ConsultationSection["kind"]>(["chart_factors", "periods", "dasha", "d9_factors", "varga_factors"]);

function ConsultationBlock({ section, domain }: { section: ConsultationSection; domain?: string }) {
  const lines = LIST_KINDS.has(section.kind) && section.synthesis_sentences?.length ? section.synthesis_sentences.map((sentence) => sentence.text) : null;
  return <section className={`consultation-section consultation-${section.kind}`}><h4>{t((domain && DOMAIN_SECTION_HEADINGS[domain]?.[section.kind]) ?? SECTION_HEADINGS[section.kind])}</h4>{lines ? <ul>{lines.map((text) => <li key={text}>{text}</li>)}</ul> : <p>{section.kind === "natal" ? saidOnce(section.text) : section.text}</p>}</section>;
}

/** ``text`` with each of its sentences once: two reviewed statements can close with the same one
 * in Hindi (NEXT-V160). Nothing is reworded. */
function saidOnce(text: string): string {
  const sentences = text.split(/(?<=[.!?।])\s+/);
  const kept = [...new Set(sentences)];
  return kept.length === sentences.length ? text : kept.join(" ");
}

/** "<Year> at a glance": one bullet per server sentence; nothing is reworded here. */
function YearGlance({ section, year }: { section: ConsultationSection; year?: string }) {
  const bullets = section.synthesis_sentences?.length ? section.synthesis_sentences.map((sentence) => sentence.text) : [section.text];
  return <section className="consultation-section consultation-glance year-glance" aria-label={year ? tf("{year} at a glance", { year }) : t("At a glance")}><h4>{year ? tf("{year} at a glance", { year }) : t("At a glance")}</h4><ul>{bullets.map((text) => <li key={text}>{text}</li>)}</ul></section>;
}

function SynthesisCitations({ section }: { section: ConsultationSection | undefined }) {
  if (!section?.synthesis_links?.length) return null;
  // NEXT-TONE-01: the Why framing sentence is shown here, in the evidence disclosure, not in the visible Why text.
  return <div className="dasha-audit"><p><strong>{t("Synthesis citations:")}</strong> {t("each line, its shared reference, and the claim and Dasha fact and rule IDs it cites.")}</p>{section.framing && <p className="synthesis-framing">{section.framing}</p>}{section.synthesis_links.map((link) => <p key={`${link.link_type}-${link.claim_id}-${link.shared_reference}-${link.segment_ids.join(",")}`}><strong>{t(link.link_type)} · {sharedReference(link.shared_reference)}:</strong> {tf("claim {claim} (rules {rules}; facts {facts}) · Dasha (rules {dashaRules}; facts {dashaFacts}; calculation method {method})", { claim: link.claim_id, rules: link.claim_rule_ids.join(", "), facts: link.claim_fact_ids.join(", "), dashaRules: link.dasha_rule_ids.join(", ") || t("none admitted"), dashaFacts: link.dasha_fact_ids.join(", "), method: link.calc_method_ids.join(", ") })}</p>)}</div>;
}

/** NEXT-V184: a link's shared house or planet ("house:10", "planet:saturn") in words on a Hindi page. */
function sharedReference(value: string): string {
  if (currentLanguage() !== "hi") return value;
  const [kind, name] = value.split(":");
  return kind === "house" ? tf("House {number}", { number: name }) : kind === "planet" ? planetName(name) : value;
}

function DashaContextFacts({ section }: { section: ConsultationSection | undefined }) {
  if (!section?.fact_sentences?.length) return null;
  return <div className="dasha-audit"><p><strong>{t("Dasha context fact mapping:")}</strong> {t("each sentence and the linkage fact IDs it was generated from.")}</p>{section.fact_sentences.map((sentence) => <p key={sentence.text}><strong>{sentence.fact_ids.join(", ")}:</strong> {sentence.text}</p>)}{(section.interpretation_rule_ids?.length ?? 0) > 0 && <p><strong>{t("Admitted Dasha rules:")}</strong> {section.interpretation_rule_ids?.join(", ")}</p>}</div>;
}

type ReplyPeriod = { mahadasha: string; antardasha: string; start: string; end: string };

// NEXT-PLAINWORDS-02: the API writes each period bound as a date ("1 Jan 2027"); an API
// before it wrote an ISO instant, still read here so either side can be rolled back alone.
const REPLY_BOUND = String.raw`(\d{4}-\d{2}-\d{2}T[^\s]+|\d{1,2} [A-Z][a-z]{2} \d{4})`;
const DASHA_REPLY_PERIOD = new RegExp(String.raw`([A-Z][a-z]+) Mahadasha, ([A-Z][a-z]+) Antardasha:[\s\S]*?local overlap ${REPLY_BOUND} to ${REPLY_BOUND} \(end exclusive\)\.`, "g");

// NEXT-HINDI-02: the same reply in Hindi, as the API's Hindi texts write it ("शनि महादशा, बृहस्पति
// अंतर्दशा: … स्थानीय साझा समय 1 जनवरी 2027 से 1 जनवरी 2028 (अंतिम तिथि शामिल नहीं)।"; the bounds are
// Hindi dates with Western digits, shown as written).
const HINDI_REPLY_BOUND = String.raw`(\d{1,2} (?:${HINDI_MONTHS.join("|")}) \d{4})`;
const HINDI_DASHA_REPLY_PERIOD = new RegExp(String.raw`(\S+) महादशा, (\S+) अंतर्दशा:[\s\S]*?स्थानीय साझा समय ${HINDI_REPLY_BOUND} से ${HINDI_REPLY_BOUND} \(अंतिम तिथि शामिल नहीं\)।`, "g");
const HINDI_DASHA_MARKER = "गणना की गई विंशोत्तरी अवधियाँ ये हैं:";

function parseDashaReply(reply: string): { intro: string; periods: ReplyPeriod[]; conclusion: string } | null {
  const hindi = !reply.includes("calculated Vimshottari periods are:");
  if (hindi && !reply.includes(HINDI_DASHA_MARKER)) return null;
  const matches = [...reply.matchAll(hindi ? HINDI_DASHA_REPLY_PERIOD : DASHA_REPLY_PERIOD)];
  if (!matches.length || matches.some((item) => !formatReplyBound(item[3]) || !formatReplyBound(item[4]))) return null;
  const first = matches[0];
  const last = matches.at(-1)!;
  return {
    intro: reply.slice(0, first.index).trim(),
    periods: matches.map((item) => ({ mahadasha: item[1], antardasha: item[2], start: item[3], end: item[4] })),
    conclusion: reply.slice(last.index + last[0].length).trim(),
  };
}

/** A period bound as the API wrote it: a date is shown as written; an ISO instant (an older
 * API) as its local date and time. */
function formatReplyBound(value: string): string | null {
  if (new RegExp(`^${HINDI_REPLY_BOUND}$`).test(value)) return value;
  return /^\d{1,2} [A-Z][a-z]{2} \d{4}$/.test(value) ? value : formatLocalInstant(value);
}

function formatLocalInstant(value: string): string | null {
  const match = /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}):\d{2}(?:\.\d+)?(Z|[+-]\d{2}:\d{2})$/.exec(value);
  if (!match || !Number.isFinite(Date.parse(value))) return null;
  const date = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeZone: "UTC" }).format(new Date(`${match[1]}T00:00:00Z`));
  return `${date}, ${match[2]} ${match[3] === "Z" ? "UTC" : `UTC${match[3]}`}`;
}

function FollowUpReply({ reply, sections = [] }: { reply: string | null; sections?: ConsultationSection[] }) {
  if (!reply) return null;
  const dasha = parseDashaReply(reply);
  const context = sections.find((section) => section.kind === "dasha_context");
  const conclusion = dasha && context ? dasha.conclusion.replace(context.text, "").trim() : dasha?.conclusion;
  if (dasha) return <div className="reply-periods"><p>{dasha.intro}</p><div className="reply-period-grid">{dasha.periods.map((period, index) => <article className="reply-period" key={`${period.start}-${period.end}`}><span className="eyebrow">{tf("Period {n} · requested range overlap", { n: index + 1 })}</span><h4>{tf("{planet} Mahadasha", { planet: period.mahadasha })}</h4><strong>{tf("{planet} Antardasha", { planet: period.antardasha })}</strong><p>{formatReplyBound(period.start)} → {formatReplyBound(period.end)} <span>{t("(end exclusive)")}</span></p></article>)}</div>{context && <section className="consultation-section consultation-dasha_context"><h4>{t(DASHA_CONTEXT_HEADING)}</h4><p>{context.text}</p></section>}{conclusion && <p className="reply-limitation">{conclusion}</p>}<details className="reply-evidence"><summary>{t("View the full Dasha response")}</summary><p>{reply}</p><DashaContextFacts section={context} /></details></div>;
  const visible = reply.replace(/(\d{2}:\d{2}:\d{2})\.\d+(?=Z|[+-]\d{2}:\d{2})/g, "$1");
  const why = sections.find((section) => section.kind === "why");
  return <><p>{visible}</p>{(visible !== reply || why?.synthesis_links?.length) && <details className="reply-evidence"><summary>{t(why?.synthesis_links?.length ? "View synthesis citations" : "View exact response")}</summary>{visible !== reply && <p>{reply}</p>}<SynthesisCitations section={why} /></details>}</>;
}

// NEXT-THEMES-01: each cited rule's review type, from its existing record. Shown only here, in
// the evidence disclosure, never in the main answer text.
function RuleReviewTypes({ items }: { items?: RuleReviewType[] }) {
  if (!items?.length) return null;
  return <section className="rule-review-types"><h5>{t("Review type of each rule")}</h5><ul>{items.map((item) => <li key={item.rule_id}><code>{item.rule_id}</code>: {labelText(item.review_type, item.reviewed_on)}</li>)}</ul></section>;
}

const PROVISIONAL_NOTE = "These have not been through expert review yet. They are shown because provisional interpretations (beta) are switched on.";

const HELD_TRANSLATION = "Held with the wording until the expert review (it is in the final review pack).";
// NEXT-WEALTH-01: a shown statement (or a signification term) whose translation alone is held.
const TRANSLATION_ONLY_HELD = "Not shown in the app; the full translation is in the final review pack.";

function ProvisionalBadge({ label, reviewedOn }: { label: ProvisionalInterpretation["badge"]; reviewedOn?: string }) {
  return <span className={label === GENERAL_APPROVAL_LABEL ? "provisional-badge general-approval-badge" : "provisional-badge"}>{labelText(label, reviewedOn)}</span>;
}

/** The readings Pandit Shastri approved (NEXT-V11-REVIEWED), or that his general approval covers
 * (NEXT-GENERAL-APPROVAL), shown by default under one label and apart from the reviewed answer; each carries the label again in the evidence. */
function ApprovedReadings({ items, heading, note, className }: { items: ProvisionalInterpretation[]; heading: string; note: string; className: string }) {
  // NEXT-V124: one label for the section, or one per reading where their dates differ.
  const dated = items.some((item) => item.reviewed_on !== items[0].reviewed_on);
  return <section className={className} aria-label={t(heading)}><h4>{t(heading)}</h4>{!dated && <ProvisionalBadge label={items[0].badge} reviewedOn={items[0].reviewed_on} />}<p className="provisional-note">{note} <a href="#about-review-labels">{t("What the review labels mean")}</a></p>{items.map((item) => <article className="provisional-item" key={item.rule_id}>{dated && <ProvisionalBadge label={item.badge} reviewedOn={item.reviewed_on} />}<p className="provisional-placement">{item.placement_explanation}</p><p lang={textLanguage(item.statement)}>{item.statement}</p>{item.periods && item.periods.length > 0 && <ul className="general-approval-periods">{item.periods.map((period) => <li key={period}>{period}</li>)}</ul>}</article>)}</section>;
}

/** NEXT-PROVISIONAL-01: matched draft provisional rules, kept apart from the reviewed answer. */
function ProvisionalInterpretations({ items }: { items: ProvisionalInterpretation[] }) {
  return <section className="provisional-interpretations" aria-label={t("Provisional interpretations")}><h4>{t("Provisional interpretations")}</h4><p className="provisional-note">{t(PROVISIONAL_NOTE)}</p>{items.map((item) => <article className="provisional-item" key={item.rule_id}><ProvisionalBadge label={item.badge} /><p className="provisional-placement">{item.placement_explanation}</p><p>{item.statement}</p></article>)}</section>;
}

/** NEXT-V126: "Draft translation" only while the reading is a draft (an API older than `approval` is
 * read as one); once approved, "Translation". */
function translationHeading(approval: ProvisionalInterpretation["approval"]): "Translation" | "Draft translation" {
  return approval === undefined || approval === "DRAFT" ? "Draft translation" : "Translation";
}

/** NEXT-V184: a heading of the evidence, in the page's language. */
function Term({ name }: { name: string }) {
  return <dt lang={textLanguage(t(name))}>{t(name)}</dt>;
}

/** The full justification of each provisional rule, in the evidence disclosure. */
function ProvisionalJustifications({ items, heading }: { items: ProvisionalInterpretation[]; heading?: string }) {
  return <section className="provisional-justifications"><h5>{heading ?? t("Provisional rules: full justification")}</h5>{items.map(({ justification: j, ...item }) => <article className="evidence-item provisional-justification" key={item.rule_id}><ProvisionalBadge label={item.badge} /><dl><Term name="Rule" /><dd><code>{item.rule_id}</code> · {item.rule_version} · {item.corpus_release}</dd><Term name="Source" /><dd lang={textLanguage(j.source_work)}>{j.source_work}</dd><Term name="Verse / locator" /><dd lang={textLanguage(j.locator)}>{j.locator}</dd><Term name="Original text" />{j.original_text_held ? <dd className="provisional-source-held" lang={textLanguage(j.original_text)}>{j.original_text}</dd> : <dd lang="sa">{j.original_text}</dd>}<dt lang={textLanguage(t(translationHeading(item.approval)))}>{t(translationHeading(item.approval))}</dt>{j.draft_translation ? <dd lang={textLanguage(j.draft_translation)}>{j.draft_translation}</dd> : <dd lang={textLanguage(t(TRANSLATION_ONLY_HELD))}>{item.wording_held ? t(HELD_TRANSLATION) : t(TRANSLATION_ONLY_HELD)}</dd>}{j.held_reason && <><dt lang={textLanguage(t("Why the translation is not shown"))}>{item.wording_held ? t("Why the wording is held") : t("Why the translation is not shown")}</dt><dd lang={textLanguage(j.held_reason)}>{j.held_reason}</dd></>}<Term name="Interpretive reasoning" /><dd lang={textLanguage(j.interpretive_reasoning)}>{j.interpretive_reasoning}</dd><Term name="Conventions used" /><dd><ul>{j.conventions.map((convention) => <li key={convention} lang={textLanguage(convention)}>{convention}</li>)}</ul></dd><Term name="Confidence" /><dd lang={textLanguage(t("High"))}>{tf("{confidence} (author's own)", { confidence: t(titleCase(j.confidence)) })}</dd><Term name="Author" /><dd lang={textLanguage(j.author)}>{j.author}</dd><Term name="Status" /><dd lang={textLanguage(t(item.badge))}>{t(item.badge)}</dd>{item.review_note && <><dt lang={textLanguage(t("Review"))}>{t("Review")}</dt><dd lang={textLanguage(item.review_note)}>{item.review_note}</dd></>}{j.transcription_notes && <><Term name="Transcription notes" /><dd lang={textLanguage(j.transcription_notes)}>{j.transcription_notes}</dd></>}<Term name="Facts" /><dd>{item.fact_ids.join(", ")}</dd></dl></article>)}</section>;
}

/** NEXT-HINDI-01: a suggested follow-up as shown (Hindi when the page is); the chip still sends the
 * English question it stands for. */
