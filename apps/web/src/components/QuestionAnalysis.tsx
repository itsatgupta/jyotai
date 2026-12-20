import { useEffect, useRef, useState } from "react";

import "./QuestionAnalysis.css";
import { CareerComparison } from "./CareerComparison";
import { PlainWords } from "./PlainWords";
import { YogasInAnswer } from "./Yogas";
import { VargasInAnswer } from "./Vargas";
import { AstrologersViewLoader, GENERAL_APPROVAL_LABEL } from "./AstrologersView";
import { DASHA_CONTEXT_HEADING, DOMAIN_SECTION_HEADINGS, SECTION_HEADINGS } from "./sectionHeadings";
import type { CareerYearComparison, AnalysisResult, CareerClaimLedger, CareerTimingContext, ConsultationMessage, ConsultationSection, DetailedComposedAnswer, Intent, ProvisionalInterpretation, RuleReviewType, Selection } from "../lib/contracts";
import { titleCase } from "../lib/format";
import { DRAFT_ITEMS_AVAILABLE, GENERAL_APPROVAL_HEADING, GENERAL_APPROVAL_NOTE, NO_DRAFTS_HINT, PROVISIONAL_TOGGLE_LABEL } from "../lib/provisional";

const prompts = ["Career", "Wealth", "Education", "Business", "Children", "Spirituality", "Travel", "Friends"];
// Timing lines the API appends to a non-ledger answer; NEXT-CLEANUP-01 adds the factual line
// used outside Career.
const timingSentences = ["Timing is not established by the current governed evidence.", "No reviewed timing rule is available for this area."] as const;
const unsupportedDomains = new Set(["property", "marriage", "health"]);
// The domains answered on the domain template (NEXT-WEALTH-01 … NEXT-EDUCATION-01).
const templateDomains = new Set(["marriage", "wealth", "property", "children", "education"]);

type ClaimReference = { reference_turn_id: string; claim_ids: string[] };
type AnalyzeAction = (question: string, displayQuestion?: string, reference?: ClaimReference) => Promise<boolean | void>;

export function QuestionAnalysis({ result, messages, onNewConsultation, onAnalyze, loading, error, sessionExpired = false, showProvisional = false, onShowProvisionalChange }: { result: AnalysisResult | null; messages?: ConsultationMessage[]; onNewConsultation?: () => void; onAnalyze: AnalyzeAction; loading: boolean; error: string; sessionExpired?: boolean; showProvisional?: boolean; onShowProvisionalChange?: (value: boolean) => void }) {
  const [question, setQuestion] = useState("");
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
    const accepted = await onAnalyze(question.trim());
    if (accepted !== false) setQuestion("");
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
  const explainYear = (question: string, label: string) => { void onAnalyze(question, label); };
  return <section className="question-section consult-section" id="ask-jyotishai" aria-labelledby="ask-heading">
    <div className="consultation-workspace" aria-label="Consultation workspace">
      <div className="consultation-toolbar"><div><h2 id="ask-heading">Consultation</h2><span>{sessionExpired ? "Session ended" : messages?.length ? "Conversation in progress" : "New conversation"}</span></div>{onShowProvisionalChange && <div className="provisional-switch"><label className="provisional-toggle"><input type="checkbox" role="switch" checked={showProvisional} aria-describedby={DRAFT_ITEMS_AVAILABLE ? undefined : "provisional-hint"} onChange={(event) => onShowProvisionalChange(event.target.checked)} /><span>{PROVISIONAL_TOGGLE_LABEL}</span></label>{!DRAFT_ITEMS_AVAILABLE && <span className="provisional-hint" id="provisional-hint">{NO_DRAFTS_HINT}</span>}</div>}{onNewConsultation && <button type="button" onClick={() => { setQuestion(""); onNewConsultation(); }} disabled={loading}>New Consultation</button>}</div>
      {messages && messages.length > 0 ? <div className="consultation-thread" role="log" aria-label="Consultation conversation" aria-live="polite" ref={threadRef}>{messages.map((message, index) => <article className="consultation-turn" key={message.response.state.turn_id} data-turn={index + 1}>
        <div className="consultation-user"><span>You</span><p className="consultation-question">{message.question}</p></div>
        <div className={`consultation-assistant ${message.response.status}`}><span className="eyebrow">JyotishAI</span>
          {message.response.analysis ? <AnalysisPanels result={message.response.analysis} onExplainYear={explainYear} loading={loading || sessionExpired} showProvisional={showProvisional} /> : <div className="consultation-reply">{message.response.status === "clarification" && <h3>Choose what to explain</h3>}{message.response.career_comparison ? <CareerComparison comparison={message.response.career_comparison} onExplainYear={explainYear} disabled={loading || sessionExpired} /> : <FollowUpReply reply={message.response.reply} sections={message.response.consultation_sections} />}{message.response.choices?.length ? <ServerChoices response={message.response} prior={messages.slice(0, index).reverse().find((item) => item.response.analysis) ?? null} onAnalyze={onAnalyze} loading={loading || sessionExpired} /> : message.response.status === "clarification" && <ClarificationChoices prior={messages.slice(0, index).reverse().find((item) => item.response.analysis) ?? null} onAnalyze={onAnalyze} loading={loading || sessionExpired} />}{message.response.source_references.length > 0 && <details className="reply-evidence"><summary>View approved sources and claim references</summary><p>{message.response.source_references.join("; ")}</p><p>Resolved claims: {message.response.resolved_claim_ids.join(", ") || "—"}</p></details>}</div>}
        </div>
      </article>)}</div> : <div className="consultation-empty"><span aria-hidden="true">✦</span><p>Your conversation will appear here. Ask a question to begin.</p></div>}
      <form className="question-form consult-card" onSubmit={submit} aria-busy={loading}>
        <label htmlFor="question">{messages?.length ? "Ask a follow-up" : "Your astrology question"}</label>
        <textarea id="question" value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={onQuestionKeyDown} placeholder={messages?.length ? "Ask a follow-up…" : "What would you like to ask about your chart?"} rows={2} readOnly={loading} disabled={sessionExpired} enterKeyHint="send" />
        {!messages?.length && <div className="prompt-chips" aria-label="Question prompts">{prompts.map((prompt) => <button type="button" key={prompt} onClick={() => setQuestion(`What does my chart say about ${prompt.toLowerCase()}?`)}>{prompt}</button>)}<button type="button" onClick={() => setQuestion("When is a career-related period indicated?")}>Career timing</button></div>}
        {!sessionExpired && suggestionGroups.map((group) => group.items.length > 0 && <div className="prompt-chips" key={group.part ?? "follow-ups"} aria-label={group.part ? `Suggested follow-ups for “${group.part}”` : "Suggested follow-ups"}>{group.items.map((suggestion) => <button type="button" key={suggestion} onClick={() => setQuestion(suggestion)}>{suggestion}</button>)}</div>)}
        <div className="question-form-footer"><span>{sessionExpired ? "This session ended. Start a new consultation to continue." : "Enter to send · Shift+Enter for a new line"}</span><button className="button primary" disabled={loading || sessionExpired || !question.trim()}>{loading ? "Reviewing evidence…" : "Ask JyotishAI"}</button></div>
        {loading && <p className="section-status" role="status">Reviewing the available chart evidence…</p>}
        {error && <div className="question-error" role="alert"><strong>{sessionExpired ? "This consultation has ended." : "We couldn’t answer that question right now."}</strong><span>{error}</span></div>}
      </form>
    </div>
    {!messages && result && <AnalysisPanels result={result} showProvisional={showProvisional} />}
  </section>;
}

function ServerChoices({ response, prior, onAnalyze, loading }: { response: ConsultationMessage["response"]; prior: ConsultationMessage | null; onAnalyze: AnalyzeAction; loading: boolean }) {
  // A choice without claim ids (e.g. "Career" for a bare year comparison) needs no prior
  // analysed turn and is sent without a turn reference.
  const choices = (response.choices ?? []).filter((choice) => prior || choice.claim_ids.length === 0);
  if (!choices.length) return null;
  return <div className="clarification-choices" aria-label={response.status === "clarification" ? "Choose what to explain" : "Explore further"}><p>{response.status === "clarification" ? "Choose one:" : "Explore further:"}</p>{choices.map((choice) => <button type="button" key={`${choice.label}-${choice.claim_ids.join(",")}`} disabled={loading} onClick={() => void onAnalyze(choice.question, choice.label, prior ? { reference_turn_id: prior.response.state.turn_id, claim_ids: choice.claim_ids } : undefined)}>{choice.label}</button>)}</div>;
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
  return <div className="clarification-choices" aria-label="Choose an approved claim to explain"><p>Choose a reference from the answer above:</p>{choices.map((claim) => <button type="button" key={claim.claim_id} disabled={loading} onClick={() => void onAnalyze(`Explain claim ${claim.claim_id}`, clarificationLabel(claim, house, year), { reference_turn_id: prior!.response.state.turn_id, claim_ids: [claim.claim_id] })}>{clarificationLabel(claim, house, year)}</button>)}</div>;
}

function clarificationLabel(claim: CareerClaimLedger["claims"][number], house?: string, year?: string) {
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

type ExplainYear = (question: string, label: string) => void;

function AnalysisPanels({ result, onExplainYear, loading = false, showProvisional = false }: { result: AnalysisResult; onExplainYear?: ExplainYear; loading?: boolean; showProvisional?: boolean }) {
  if (result.routing.status !== "routable") return <article className="notice warning"><strong>{result.routing.status === "unsupported" ? "This question is not supported yet." : "A clarification is needed."}</strong><span>{result.routing.issues.map(titleCase).join(" · ") || "Please ask a supported domain question."}</span></article>;
  return <div className="analysis-results"><DetailedAnswers answers={result.answers ?? []} selections={result.selections} intents={result.routing.intents} onExplainYear={onExplainYear} loading={loading} showProvisional={showProvisional} /></div>;
}

function QuestionUnderstanding({ intents }: { intents: Intent[] }) {
  return <details className="routing-details"><summary>How JyotishAI understood your question</summary><p>Your question is organized into separate supported domains before evidence is selected.</p><div className="intent-grid">{intents.map((intent) => <article className="intent-card" key={intent.intent_id}><strong>{titleCase(intent.domain)} question</strong><dl><dt>Question shape</dt><dd>{titleCase(intent.shape)}</dd><dt>Requires timing</dt><dd>{intent.requires_timing ? "Yes" : "No"}</dd></dl></article>)}</div></details>;
}

function DetailedAnswers({ answers, selections, intents, onExplainYear, loading = false, showProvisional = false }: { answers: DetailedComposedAnswer[]; selections: Selection[]; intents: Intent[]; onExplainYear?: ExplainYear; loading?: boolean; showProvisional?: boolean }) {
  return <section className="detailed-answers" aria-live="polite">{answers.length ? answers.map((answer, index) => answer.career_comparison ? <article className="detailed-answer comparison-answer" key={`${answer.interpretation_contract_sha256}-${index}`}><CareerComparison comparison={answer.career_comparison} onExplainYear={onExplainYear} disabled={loading} /><PlainWords explanation={answer.plain_words} showProvisional={showProvisional} /><AstrologersViewLoader ticket={answer.astro_view_ticket} showProvisional={showProvisional} /><details className="evidence-details"><summary>View governed evidence &amp; methodology</summary><p className="evidence-state-line">Comparison view {answer.career_comparison.view_version} · ranking {answer.career_comparison.ranking_status}</p><QuestionUnderstanding intents={intents} /></details></article> : <DetailedAnswer key={`${answer.interpretation_contract_sha256}-${index}`} answer={answer} selection={selections[index]} intents={intents} showProvisional={showProvisional} />) : <p className="section-status">No answer was supplied for this question.</p>}</section>;
}

function DetailedAnswer({ answer, selection, intents, showProvisional = false }: { answer: DetailedComposedAnswer; selection: Selection | undefined; intents: Intent[]; showProvisional?: boolean }) {
  // NEXT-PROVISIONAL-01: provisional content renders apart from the reviewed answer, always
  // labelled. NEXT-GENERAL-APPROVAL: an item under the reviewer's general approval by default, a
  // draft only while the toggle is on.
  const items = answer.provisional_interpretations ?? [];
  const approved = items.filter((item) => item.approval === "REVIEWER_GENERAL_APPROVAL" && !item.wording_held);
  const drafts = showProvisional ? items.filter((item) => item.approval !== "REVIEWER_GENERAL_APPROVAL") : [];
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
  // With no matched timing rule the Overview only repeats the glance, so the view hides it;
  // the direct section stays in the data (and in the plain-text answer).
  const hideOverview = Boolean(glance) && hasPlannedConsultation && (answer.career_answer_plan?.timing_evidence_ids.length ?? 0) === 0;
  const timingFocus = ledger?.requested_question_shape === "period" || ledger?.requested_question_shape === "promotion";
  const supportedClaims = ledger?.claims.filter((claim) => hasPlannedConsultation ? claim.kind === "APPROVED_INTERPRETATION" || claim.kind === "APPROVED_TIMING_INTERPRETATION" : timingFocus ? claim.kind === "APPROVED_TIMING_INTERPRETATION" : claim.kind === "APPROVED_INTERPRETATION") ?? [];
  const placement = ledger?.claims.find((claim) => claim.kind === "CALCULATED_FACT")?.permitted_wording;
  const natalInterpretations = ledger?.claims.filter((claim) => claim.kind === "APPROVED_INTERPRETATION").map((claim) => claim.permitted_wording) ?? [];
  const primaryAnswer = ledger ? natalInterpretations.reduce((value, wording) => value.replace(wording, ""), placement ? directAnswer.replace(placement, "") : directAnswer).trim() : directAnswer;
  const unsupported = selection && unsupportedDomains.has(selection.question_intent.domain);
  const answerDomain = selection?.question_intent.domain ?? intents[0]?.domain;
  const state = !selection || (!selection.selected_matched.length && !selection.relevant_unknown.length && !selection.relevant_unmatched.length) ? "No approved rule" : selection.selected_matched.length ? "MATCH · reviewed evidence" : selection.relevant_unknown.length ? "UNKNOWN · could not evaluate" : "NO_MATCH/FALSE · rule did not match";
  return <article className="detailed-answer">
    {glance && <YearGlance section={glance} year={glanceYear} />}
    {!hideOverview && <section className="direct-answer"><h4>Overview</h4>
      {hasPlannedConsultation ? <p>{plannedSections[0].text}</p> : unsupported ? <p>No reviewed interpretation is currently available for this area from the active governed corpus.</p> : ledger ? <p>{primaryAnswer || directAnswer}</p> : narrative ? <><p>{narrative.summary}</p><p>{narrative.explanation}</p><p>{narrative.question_relevance}</p>{narrative.follow_up && <p>{narrative.follow_up}</p>}</> : <p>{directAnswer}</p>}
      {answer.corpus_limitation && !ledger && <p className="muted">This answer reflects the current limited governed corpus.</p>}
    </section>}
    {hasPlannedConsultation && visibleSections.map((section) => <ConsultationBlock key={section.kind} section={section} domain={answerDomain} />)}
    {hasPlannedConsultation && chartDetails.length > 0 && <details className="chart-details"><summary>{CHART_DETAILS_HEADING}</summary>{chartDetails.map((section) => <ConsultationBlock key={section.kind} section={section} domain={answerDomain} />)}</details>}
    {!hasPlannedConsultation && ledger && placement && <section className="fact-panel"><span className="eyebrow">02 · Calculated fact</span><h4>Calculated placement</h4><p>{placement}</p></section>}
    {!hasPlannedConsultation && ledger && natalInterpretations.length > 0 && <section className="reviewed-panel"><span className="eyebrow">03 · Reviewed context</span><h4>Reviewed interpretation</h4>{natalInterpretations.map((wording) => <p key={wording}>{wording}</p>)}</section>}
    {!unsupported && !hasPlannedConsultation && <>
      {!ledger && (answer.why_it_applies?.length ?? 0) > 0 && <section><h4>Why this applies</h4><ul>{answer.why_it_applies?.map((item) => <li key={item}>{item}</li>)}</ul></section>}
      {!ledger && (answer.reviewed_interpretations?.length ?? 0) > 0 && <section><h4>Reviewed interpretation</h4>{answer.reviewed_interpretations?.map((item) => <p key={item}>{item}</p>)}</section>}
      {!ledger && (answer.limitations?.length ?? 0) > 0 && <section><h4>What this does not establish</h4><ul>{answer.limitations?.map((item) => <li key={item}>{item}</li>)}</ul></section>}
      {answer.timing ? <CareerTiming timing={answer.timing} concise={Boolean(ledger)} /> : hasTiming && <section><h4>Timing</h4><p>{timingSentence}</p></section>}
      {ledger && (answer.limitations?.length ?? 0) > 0 && <section className="limitation-panel"><h4>What this does not establish</h4><ul>{answer.limitations?.map((item) => <li key={item}>{item}</li>)}</ul></section>}
    </>}
    {approved.length > 0 && <GeneralApprovalReadings items={approved} />}
    {drafts.length > 0 && <ProvisionalInterpretations items={drafts} />}
    <YogasInAnswer result={answer.yogas} />
    <VargasInAnswer result={answer.vargas} />
    <PlainWords explanation={answer.plain_words} showProvisional={showProvisional} />
    <AstrologersViewLoader ticket={answer.astro_view_ticket} showProvisional={showProvisional} />
    <details className="evidence-details"><summary>View governed evidence &amp; methodology</summary>
      <p className="evidence-state-line">{unsupported ? "No approved rule" : ledger && answer.timing ? `Natal ${state} · Career timing ${answer.timing.status}` : state}</p>
      {hasPlannedConsultation && answer.career_answer_plan && <div className="dasha-audit"><p><strong>Answerability:</strong> {answer.career_answer_plan.answerability.replaceAll("_", " ")}</p>{answer.career_answer_plan.dasha_segments.map((segment) => <p key={segment.segment_id}><strong>{segment.mahadasha_lord} Mahadasha / {segment.antardasha_lord} Antardasha:</strong> overlap {formatTimingInstant(segment.effective_start)} to {formatTimingInstant(segment.effective_end)} (end exclusive). Source Mahadasha {formatTimingInstant(segment.mahadasha_start)} to {formatTimingInstant(segment.mahadasha_end)}; source Antardasha {formatTimingInstant(segment.antardasha_start)} to {formatTimingInstant(segment.antardasha_end)}.</p>)}</div>}
      {hasPlannedConsultation && <SynthesisCitations section={plannedSections.find((section) => section.kind === "why")} />}
      {hasPlannedConsultation && <DashaContextFacts section={plannedSections.find((section) => section.kind === "dasha_context")} />}
      {ledger ? <div className="claim-list">{supportedClaims.length > 0 && <p><strong>Approved interpretation sources:</strong> {supportedClaims.map((claim) => `${claim.rule_ids[0]} · ${claim.source_reference}`).join("; ")}</p>}<details className="technical-disclosure"><summary>Technical claim and rule details</summary>{ledger.claims.map((claim) => <article className="evidence-item" key={claim.claim_id}><strong>{claim.kind === "CALCULATED_FACT" ? "Calculated placement fact" : claim.kind === "INSUFFICIENT_EVIDENCE" ? "Nonmatching or unavailable rule diagnostic" : titleCase(claim.kind)} · {claim.evaluation_status}</strong><dl><dt>Claim ID</dt><dd>{claim.claim_id}</dd><dt>{claim.kind === "CALCULATED_FACT" ? "Interpretive rule" : "Rule"}</dt><dd>{claim.kind === "CALCULATED_FACT" ? "Not applicable to a calculated fact" : claim.rule_ids.join(", ") || "—"}</dd><dt>{claim.kind === "CALCULATED_FACT" ? "Linked interpretation evidence ID" : "Evidence ID"}</dt><dd>{claim.evidence_item_ids.join(", ") || "—"}</dd><dt>Fact</dt><dd>{claim.fact_ids.join(", ") || "—"}</dd><dt>{claim.kind === "CALCULATED_FACT" ? "Calculated fact provenance" : "Source / locator"}</dt><dd>{claim.source_reference}</dd><dt>Methodology</dt><dd>{claim.methodology_version} · {claim.calculation_version}</dd>{claim.authorized_precision && <><dt>Precision</dt><dd>{titleCase(claim.authorized_precision)}</dd></>}{claim.timing_reference && <><dt>Timing interval</dt><dd>{claim.timing_reference}</dd></>}{claim.missing_evidence.length > 0 && <><dt>Missing</dt><dd>{claim.missing_evidence.join(", ")}</dd></>}</dl></article>)}{selection && <><p className="evidence-state-line">{selection.selected_matched.length} MATCH · {selection.relevant_unmatched.length} NO_MATCH/FALSE · {selection.relevant_unknown.length} UNKNOWN</p><RuleDiagnostics selection={selection} /></>}</details></div> : !unsupported && details.length ? details.map((item, index) => <article className="evidence-item" key={`${item.source_section}-${index}`}><strong>{item.placement_explanation}</strong><span>{item.question_framing}</span><dl><dt>Source work</dt><dd>{item.source_work}</dd><dt>Source section</dt><dd>{item.source_section}</dd>{item.source_reference && <><dt>Reference</dt><dd>{item.source_reference}</dd></>}<dt>Chart scope</dt><dd>{item.chart_scope} · {item.posture}</dd></dl></article>) : <CorpusDetails selection={selection} />}
      {!ledger && selection && <details className="technical-disclosure"><summary>Technical rule details</summary><p className="evidence-state-line">{selection.selected_matched.length} MATCH · {selection.relevant_unmatched.length} NO_MATCH/FALSE · {selection.relevant_unknown.length} UNKNOWN</p><RuleDiagnostics selection={selection} /></details>}
      {hasPlannedConsultation && answer.timing && <CareerTiming timing={answer.timing} concise />}
      <RuleReviewTypes items={answer.rule_review_types} />
      {approved.length > 0 && <ProvisionalJustifications items={approved} heading="Readings under general approval: full justification" />}
      {drafts.length > 0 && <ProvisionalJustifications items={drafts} />}
      <QuestionUnderstanding intents={intents} />
    </details>
  </article>;
}

function CareerTiming({ timing, concise = false }: { timing: CareerTimingContext; concise?: boolean }) {
  return <section className="career-timing"><div className="timing-heading"><div><span className="eyebrow">04 · Governed timing</span><h4>Career Timing Context</h4></div><span className="timing-status">{timing.status === "MATCH" ? "Reviewed period context" : "Timing not established"}{timing.partially_supported ? " · partial range" : ""}</span></div>
    <p>{timing.message}</p>
    {timing.scope === "requested_range" && timing.requested_start_date && timing.requested_end_date && <p className="requested-period"><strong>Requested period</strong> {timing.requested_start_date} through {timing.requested_end_date} (inclusive{timing.calendar_timezone_offset ? `, UTC${timing.calendar_timezone_offset.slice(0, 3)}:${timing.calendar_timezone_offset.slice(3)}` : ""}).</p>}
    {timing.scope === "default_40_year_horizon" && <p>Scope: default 40-year forward horizon.</p>}
    {timing.scope === "historical_unbounded" && <p>Scope: historical question without a supported forward interval.</p>}
    {timing.evaluated_start && timing.evaluated_end && <p>Evaluated interval: {formatTimingDate(timing.evaluated_start, timing.calendar_timezone_offset)} to {formatTimingDate(timing.evaluated_end, timing.calendar_timezone_offset)} (end exclusive).</p>}
    {timing.partially_supported && <p>Only the displayed evaluated portion falls within the supported forward horizon.</p>}
    {timing.status === "UNSUPPORTED" && <p>No Career timing evidence was evaluated for this request.</p>}
    {timing.status === "MATCH" && <div className="timing-windows">{timing.windows.map((window, index) => <article className="timing-window" key={`${window.rule_id}-${window.effective_start}-${window.effective_end}`}><span className="timing-step" aria-hidden="true">{String(index + 1).padStart(2, "0")}</span><div><span className={`timing-precision timing-precision-${window.precision.toLowerCase()}`}>{timingPrecisionLabel(window.precision)}</span><p className="timing-dates">Displayed intersection: {formatTimingDate(window.effective_start, timing.calendar_timezone_offset)} to {formatTimingDate(window.effective_end, timing.calendar_timezone_offset)} (end exclusive).</p>{index > 0 && Date.parse(window.effective_start) < Date.parse(timing.windows[index - 1].effective_end) && <p className="timing-overlap">This period overlaps the previous displayed window.</p>}{window.mahadasha_lord && <p>Calculated Mahadasha: {titleCase(window.mahadasha_lord)}{window.antardasha_lord ? ` · Antardasha: ${titleCase(window.antardasha_lord)}` : ""}</p>}{!concise && <><p>Governed period context; this is not an event prediction.</p><h5>Why this period applies</h5><p>{window.why_this_period_applies}</p><h5>Source-backed timing interpretation</h5><p>{window.reviewed_statement}</p><h5>What this does not establish</h5><ul>{window.limitations.map((item) => <li key={item}>{item}</li>)}</ul></>}<details className="timing-provenance"><summary>View timing evidence &amp; methodology</summary><dl><dt>Displayed intersection UTC</dt><dd>{formatTimingInstant(window.effective_start)} to {formatTimingInstant(window.effective_end)} (end exclusive)</dd><dt>Original governed interval</dt><dd>{formatTimingInstant(window.source_start)} to {formatTimingInstant(window.source_end)} (end exclusive)</dd><dt>Rule ID</dt><dd>{window.rule_id}</dd><dt>Release</dt><dd>{timing.timing_release_id} {timing.timing_release_version}</dd><dt>Source work</dt><dd>{window.source.source_work}</dd><dt>Section</dt><dd>{window.source.section}</dd><dt>Verse</dt><dd>{window.source.verse}</dd><dt>Chart scope</dt><dd>{window.source.chart_scope}</dd><dt>Dasha scope</dt><dd>{window.source.dasha_scope}</dd><dt>Precision</dt><dd>{timingPrecisionLabel(window.source.precision)}</dd></dl></details></div></article>)}</div>}{timing.evaluated_start && timing.evaluated_end && <details className="timing-provenance"><summary>View exact evaluated UTC interval</summary><p>{formatTimingInstant(timing.evaluated_start)} to {formatTimingInstant(timing.evaluated_end)} (end exclusive)</p></details>}</section>;
}

function formatTimingDate(value: string, offset?: string | null): string {
  const minutes = offset && /^[+-]\d{4}$/.test(offset) ? (offset[0] === "-" ? -1 : 1) * (Number(offset.slice(1, 3)) * 60 + Number(offset.slice(3, 5))) : null;
  const date = new Date(Date.parse(value) + (minutes ?? 0) * 60_000);
  return new Intl.DateTimeFormat("en", { dateStyle: "medium", ...(minutes !== null ? { timeZone: "UTC" } : {}) }).format(date);
}

function timingPrecisionLabel(precision: "BROAD_PERIOD" | "SUB_PERIOD"): string {
  return precision === "BROAD_PERIOD" ? "Broad period" : "Sub-period";
}

function formatTimingInstant(value: string): string {
  return new Date(value).toISOString().slice(0, 16).replace("T", " ") + " UTC";
}

function CorpusDetails({ selection }: { selection: Selection | undefined }) {
  if (!selection) return <p>No governed evidence is available.</p>;
  if (selection.relevant_unknown.length) return <p>Some reviewed rules could not be evaluated because required chart facts were not available. UNKNOWN is not treated as a negative conclusion.</p>;
  return <p>No matched reviewed rule is being presented as a negative conclusion.</p>;
}

function RuleDiagnostics({ selection }: { selection: Selection }) {
  const groups = [
    { label: "Matched rules", items: selection.selected_matched },
    { label: "Rules that did not match", items: selection.relevant_unmatched },
    { label: "Rules awaiting facts", items: selection.relevant_unknown },
  ];
  return <details className="rule-diagnostics"><summary>View rule evaluation details</summary>{groups.map((group) => group.items.length > 0 && <section key={group.label}><h5>{group.label}</h5>{group.items.map((item) => <dl key={`${item.rule_id}-${item.rule_version}`}><dt>Rule</dt><dd>{item.rule_id} · {item.rule_version}</dd><dt>Status</dt><dd>{item.evaluation_status}</dd><dt>Resolved facts</dt><dd>{item.resolved_facts.map((fact) => fact.fact_id).join(", ") || "—"}</dd></dl>)}</section>)}{selection.excluded.length > 0 && <section><h5>Excluded rules</h5>{selection.excluded.map((item) => <p key={`${item.rule_id}-${item.rule_version}`}>{item.rule_id} · {item.rule_version}: {item.exclusion_reason}</p>)}</section>}</details>;
}

const CHART_DETAILS_HEADING = "Chart details";
const CHART_DETAIL_KINDS = new Set<ConsultationSection["kind"]>(["dasha", "dasha_context"]);
// Sections whose server sentences are shown one per line (nothing is reworded here).
const LIST_KINDS = new Set<ConsultationSection["kind"]>(["chart_factors", "periods", "dasha", "d9_factors", "varga_factors"]);

function ConsultationBlock({ section, domain }: { section: ConsultationSection; domain?: string }) {
  const lines = LIST_KINDS.has(section.kind) && section.synthesis_sentences?.length ? section.synthesis_sentences.map((sentence) => sentence.text) : null;
  return <section className={`consultation-section consultation-${section.kind}`}><h4>{(domain && DOMAIN_SECTION_HEADINGS[domain]?.[section.kind]) ?? SECTION_HEADINGS[section.kind]}</h4>{lines ? <ul>{lines.map((text) => <li key={text}>{text}</li>)}</ul> : <p>{section.text}</p>}</section>;
}

/** "<Year> at a glance": one bullet per server sentence; nothing is reworded here. */
function YearGlance({ section, year }: { section: ConsultationSection; year?: string }) {
  const bullets = section.synthesis_sentences?.length ? section.synthesis_sentences.map((sentence) => sentence.text) : [section.text];
  return <section className="consultation-section consultation-glance year-glance" aria-label={year ? `${year} at a glance` : "At a glance"}><h4>{year ? `${year} at a glance` : "At a glance"}</h4><ul>{bullets.map((text) => <li key={text}>{text}</li>)}</ul></section>;
}

function SynthesisCitations({ section }: { section: ConsultationSection | undefined }) {
  if (!section?.synthesis_links?.length) return null;
  // NEXT-TONE-01: the Why framing sentence is shown here, in the evidence disclosure, not in the visible Why text.
  return <div className="dasha-audit"><p><strong>Synthesis citations:</strong> each line, its shared reference, and the claim and Dasha fact and rule IDs it cites.</p>{section.framing && <p className="synthesis-framing">{section.framing}</p>}{section.synthesis_links.map((link) => <p key={`${link.link_type}-${link.claim_id}-${link.shared_reference}-${link.segment_ids.join(",")}`}><strong>{link.link_type} · {link.shared_reference}:</strong> claim {link.claim_id} (rules {link.claim_rule_ids.join(", ")}; facts {link.claim_fact_ids.join(", ")}) · Dasha (rules {link.dasha_rule_ids.join(", ") || "none admitted"}; facts {link.dasha_fact_ids.join(", ")}; calculation method {link.calc_method_ids.join(", ")})</p>)}</div>;
}

function DashaContextFacts({ section }: { section: ConsultationSection | undefined }) {
  if (!section?.fact_sentences?.length) return null;
  return <div className="dasha-audit"><p><strong>Dasha context fact mapping:</strong> each sentence and the linkage fact IDs it was generated from.</p>{section.fact_sentences.map((sentence) => <p key={sentence.text}><strong>{sentence.fact_ids.join(", ")}:</strong> {sentence.text}</p>)}{(section.interpretation_rule_ids?.length ?? 0) > 0 && <p><strong>Admitted Dasha rules:</strong> {section.interpretation_rule_ids?.join(", ")}</p>}</div>;
}

type ReplyPeriod = { mahadasha: string; antardasha: string; start: string; end: string };

// NEXT-PLAINWORDS-02: the API writes each period bound as a date ("1 Jan 2027"); an API
// before it wrote an ISO instant, still read here so either side can be rolled back alone.
const REPLY_BOUND = String.raw`(\d{4}-\d{2}-\d{2}T[^\s]+|\d{1,2} [A-Z][a-z]{2} \d{4})`;
const DASHA_REPLY_PERIOD = new RegExp(String.raw`([A-Z][a-z]+) Mahadasha, ([A-Z][a-z]+) Antardasha:[\s\S]*?local overlap ${REPLY_BOUND} to ${REPLY_BOUND} \(end exclusive\)\.`, "g");

function parseDashaReply(reply: string): { intro: string; periods: ReplyPeriod[]; conclusion: string } | null {
  if (!reply.includes("calculated Vimshottari periods are:")) return null;
  const matches = [...reply.matchAll(DASHA_REPLY_PERIOD)];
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
  if (dasha) return <div className="reply-periods"><p>{dasha.intro}</p><div className="reply-period-grid">{dasha.periods.map((period, index) => <article className="reply-period" key={`${period.start}-${period.end}`}><span className="eyebrow">Period {index + 1} · requested range overlap</span><h4>{period.mahadasha} Mahadasha</h4><strong>{period.antardasha} Antardasha</strong><p>{formatReplyBound(period.start)} → {formatReplyBound(period.end)} <span>(end exclusive)</span></p></article>)}</div>{context && <section className="consultation-section consultation-dasha_context"><h4>{DASHA_CONTEXT_HEADING}</h4><p>{context.text}</p></section>}{conclusion && <p className="reply-limitation">{conclusion}</p>}<details className="reply-evidence"><summary>View the full Dasha response</summary><p>{reply}</p><DashaContextFacts section={context} /></details></div>;
  const visible = reply.replace(/(\d{2}:\d{2}:\d{2})\.\d+(?=Z|[+-]\d{2}:\d{2})/g, "$1");
  const why = sections.find((section) => section.kind === "why");
  return <><p>{visible}</p>{(visible !== reply || why?.synthesis_links?.length) && <details className="reply-evidence"><summary>{why?.synthesis_links?.length ? "View synthesis citations" : "View exact response"}</summary>{visible !== reply && <p>{reply}</p>}<SynthesisCitations section={why} /></details>}</>;
}

// NEXT-THEMES-01: each cited rule's review type, from its existing record. Shown only here, in
// the evidence disclosure, never in the main answer text.
function RuleReviewTypes({ items }: { items?: RuleReviewType[] }) {
  if (!items?.length) return null;
  return <section className="rule-review-types"><h5>Review type of each rule</h5><ul>{items.map((item) => <li key={item.rule_id}><code>{item.rule_id}</code>: {item.review_type}</li>)}</ul></section>;
}

const PROVISIONAL_NOTE = "These have not been through expert review yet. They are shown because provisional interpretations (beta) are switched on.";

const HELD_TRANSLATION = "Held with the wording until the expert review (it is in the final review pack).";
// NEXT-WEALTH-01: a shown statement (or a signification term) whose translation alone is held.
const TRANSLATION_ONLY_HELD = "Not shown in the app; the full translation is in the final review pack.";

function ProvisionalBadge({ label }: { label: ProvisionalInterpretation["badge"] }) {
  return <span className={label === GENERAL_APPROVAL_LABEL ? "provisional-badge general-approval-badge" : "provisional-badge"}>{label}</span>;
}

/** NEXT-GENERAL-APPROVAL: the readings the reviewer's general approval covers, shown by default
 * under one label and apart from the reviewed answer; each carries the label again in the evidence. */
function GeneralApprovalReadings({ items }: { items: ProvisionalInterpretation[] }) {
  return <section className="general-approval-readings" aria-label={GENERAL_APPROVAL_HEADING}><h4>{GENERAL_APPROVAL_HEADING}</h4><ProvisionalBadge label={GENERAL_APPROVAL_LABEL} /><p className="provisional-note">{GENERAL_APPROVAL_NOTE} <a href="#about-review-labels">What the review labels mean</a></p>{items.map((item) => <article className="provisional-item" key={item.rule_id}><p className="provisional-placement">{item.placement_explanation}</p><p>{item.statement}</p>{item.periods && item.periods.length > 0 && <ul className="general-approval-periods">{item.periods.map((period) => <li key={period}>{period}</li>)}</ul>}</article>)}</section>;
}

/** NEXT-PROVISIONAL-01: matched draft provisional rules, kept apart from the reviewed answer. */
function ProvisionalInterpretations({ items }: { items: ProvisionalInterpretation[] }) {
  return <section className="provisional-interpretations" aria-label="Provisional interpretations"><h4>Provisional interpretations</h4><p className="provisional-note">{PROVISIONAL_NOTE}</p>{items.map((item) => <article className="provisional-item" key={item.rule_id}><ProvisionalBadge label={item.badge} /><p className="provisional-placement">{item.placement_explanation}</p><p>{item.statement}</p></article>)}</section>;
}

/** The full justification of each provisional rule, in the evidence disclosure. */
function ProvisionalJustifications({ items, heading = "Provisional rules: full justification" }: { items: ProvisionalInterpretation[]; heading?: string }) {
  return <section className="provisional-justifications"><h5>{heading}</h5>{items.map(({ justification: j, ...item }) => <article className="evidence-item provisional-justification" key={item.rule_id}><ProvisionalBadge label={item.badge} /><dl><dt>Rule</dt><dd><code>{item.rule_id}</code> · {item.rule_version} · {item.corpus_release}</dd><dt>Source</dt><dd>{j.source_work}</dd><dt>Verse / locator</dt><dd>{j.locator}</dd><dt>Original text</dt>{j.original_text_held ? <dd className="provisional-source-held">{j.original_text}</dd> : <dd lang="sa">{j.original_text}</dd>}<dt>Draft translation</dt><dd>{j.draft_translation ?? (item.wording_held ? HELD_TRANSLATION : TRANSLATION_ONLY_HELD)}</dd>{j.held_reason && <><dt>{item.wording_held ? "Why the wording is held" : "Why the translation is not shown"}</dt><dd>{j.held_reason}</dd></>}<dt>Interpretive reasoning</dt><dd>{j.interpretive_reasoning}</dd><dt>Conventions used</dt><dd><ul>{j.conventions.map((convention) => <li key={convention}>{convention}</li>)}</ul></dd><dt>Confidence</dt><dd>{titleCase(j.confidence)} (author's own)</dd><dt>Author</dt><dd>{j.author}</dd><dt>Status</dt><dd>{item.badge}</dd>{j.transcription_notes && <><dt>Transcription notes</dt><dd>{j.transcription_notes}</dd></>}<dt>Facts</dt><dd>{item.fact_ids.join(", ")}</dd></dl></article>)}</section>;
}
