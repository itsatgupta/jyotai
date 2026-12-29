import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { GENERAL_APPROVAL_LABEL } from "./AstrologersView";
import { QuestionAnalysis } from "./QuestionAnalysis";
import { OWNER_APPROVED_LABEL } from "./Reading";
import { DOMAIN_SECTION_HEADINGS } from "./sectionHeadings";
import type { AnalysisResult, ConsultationMessage, ConsultationSection, ProvisionalInterpretation } from "../lib/contracts";
import { DRAFT_ITEMS_AVAILABLE, GENERAL_APPROVAL_HEADING, GENERAL_APPROVAL_NOTE, NO_DRAFTS_HINT, REVIEWED_HEADING, REVIEWED_NOTE, OWNER_APPROVED_HEADING, OWNER_APPROVED_NOTE } from "../lib/provisional";
import { setCurrentLanguage } from "../lib/i18n";
import { HINDI_DASHA_CONTEXT, HINDI_DASHA_REPLY } from "../test/hindiDashaReply";

const baseAnswer = {
  answer: "Your D1 chart contains reviewed contextual evidence relevant to Career.",
  referenced_evidence_item_ids: [],
  timing_answered: false as const,
  corpus_limitation: false,
  interpretation_contract_sha256: "a".repeat(64),
  manifest_id: "jyotish.production.cumulative",
  manifest_version: "v10",
  policy_id: "governed-answer-composition",
  policy_version: "v1",
  prompt_version: "governed-answer-composition-prompt-v1",
  limitations: [],
};

const broadWindow = {
  rule_id: "bphs.timing.vimshottari.career.10th_lord.in_4.md.v1", precision: "BROAD_PERIOD" as const,
  source_start: "2030-03-12T00:00:00Z", source_end: "2046-03-12T00:00:00Z", effective_start: "2030-03-12T00:00:00Z", effective_end: "2046-03-12T00:00:00Z",
  reviewed_statement: "Reviewed source-backed Career timing context.", why_this_period_applies: "The D1 tenth-house lord is placed in the fourth house.", limitations: ["no exact event date", "no promotion claim"],
  source: { source_work: "Brihat Parāśara Horā Śāstra", section: "Dasha-phala", verse: "87", chart_scope: "D1/Rashi" as const, dasha_scope: "Vimshottari Mahadasha", precision: "BROAD_PERIOD" as const },
};

const subPeriodWindow = {
  ...broadWindow, rule_id: "bphs.timing.vimshottari.career.moon_md.venus_ad.own_or_exaltation.v1", precision: "SUB_PERIOD" as const,
  source_start: "2031-03-12T00:00:00Z", source_end: "2032-03-12T00:00:00Z", effective_start: "2031-03-12T00:00:00Z", effective_end: "2032-03-12T00:00:00Z",
  why_this_period_applies: "This sub-period corresponds to Moon Mahadasha and Venus Antardasha.", source: { ...broadWindow.source, verse: "140", dasha_scope: "Vimshottari Moon Mahadasha / Venus Antardasha", precision: "SUB_PERIOD" as const },
};

function result(status: "MATCH" | "NO_MATCH" | "UNKNOWN" = "MATCH"): AnalysisResult {
  const timing = status === "MATCH"
    ? {
        domain: "career" as const, timing_answerability_established: true, status,
        timing_release_id: "jyotish.timing.production.career@v1", timing_release_version: "v1",
        windows: [broadWindow], message: "Reviewed Career timing context is available for this chart.",
      }
    : {
        domain: "career" as const, timing_answerability_established: false, status,
        timing_release_id: "jyotish.timing.production.career@v1", timing_release_version: "v1", windows: [],
        message: status === "UNKNOWN" ? "Available chart facts were not sufficient to evaluate the reviewed Career timing rule." : "No approved timing rule for career applies to this period.",
      };
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain: "career", shape: "timing", temporal_intent: "time_bound", requires_timing: true }], issues: [] },
    selections: [], answers: [{ ...baseAnswer, timing }],
  };
}

describe("QuestionAnalysis Career timing", () => {
  it("renders a planned year consultation once and keeps exact UTC periods in evidence details", () => {
    const answered = result("NO_MATCH");
    const reviewed = "Reviewed natal Career context from the active source.";
    answered.answers[0].answer = `For 2027, ${reviewed} Calculated Vimshottari periods in 2027 (local dates): Rahu Mahadasha, Saturn Antardasha. No reviewed Career timing rule matched 2027. The available reviewed timing evidence does not establish a specific Career outcome for 2027.`;
    const bullets = ["Periods: Rahu Mahadasha throughout 2027, with Saturn Antardasha.", "Natal: your 10th lord is Sun, in your 7th house; no reviewed natal Career indication matched your chart.", "Timing: no reviewed timing rule applies to 2027."];
    answered.answers[0].consultation_sections = [
      { kind: "direct", text: `For 2027, ${reviewed}` },
      { kind: "glance", text: bullets.join(" "), synthesis_sentences: bullets.map((text) => ({ text, claim_ids: [], fact_ids: ["segment-1"], rule_ids: [], calc_method_ids: [] })) },
      { kind: "dasha", text: "Calculated Vimshottari periods in 2027 (local dates): Rahu Mahadasha, Saturn Antardasha." },
      { kind: "timing", text: "No reviewed Career timing rule matched 2027." },
      { kind: "limit", text: "The available reviewed timing evidence does not establish a specific Career outcome for 2027." },
    ];
    answered.answers[0].career_answer_plan = {
      plan_version: "career-answer-plan-v1", question_intent: answered.routing.intents[0],
      requested_time_scope: { start_date: "2027-01-01", end_date: "2027-12-31" },
      calculated_fact_ids: ["jyotish.d1.house_lord.10.placement_house"], matched_claim_ids: ["natal-1"],
      timing_evidence_ids: [], timing_references: [], approved_source_locators: ["reviewed source"],
      limitation_ids: ["career-year-outcome-unestablished", "career-timing-no_match"], answerability: "NATAL_CONTEXT_ONLY",
      dasha_segments: [{ segment_id: "segment-1", mahadasha_lord: "rahu", antardasha_lord: "saturn", mahadasha_start: "2020-01-01T00:00:00Z", mahadasha_end: "2038-01-01T00:00:00Z", antardasha_start: "2026-01-01T00:00:00Z", antardasha_end: "2028-01-01T00:00:00Z", effective_start: "2027-01-01T00:00:00Z", effective_end: "2028-01-01T00:00:00Z", local_start: "2027-01-01T05:30:00+05:30", local_end: "2028-01-01T05:30:00+05:30" }],
    };
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    const sections = document.querySelectorAll(".detailed-answer > section");
    expect(sections).toHaveLength(3);
    // NEXT-UX-SUMMARY: the glance sits on top, one bullet per server sentence.
    expect(sections[0]).toHaveClass("year-glance");
    expect(sections[0].querySelector("h4")).toHaveTextContent("2027 at a glance");
    expect([...sections[0].querySelectorAll("li")].map((item) => item.textContent)).toEqual(bullets);
    // No timing rule matched: the Overview only repeats the glance, so it is hidden.
    expect(document.querySelector(".detailed-answer .direct-answer")).toBeNull();
    expect(sections[1]).toHaveTextContent("No reviewed Career timing rule matched 2027");
    expect(sections[2]).toHaveTextContent("does not establish a specific Career outcome");
    // The chronology moved into the collapsed "Chart details" disclosure.
    const chartDetails = document.querySelector(".detailed-answer > details.chart-details");
    expect(chartDetails).not.toHaveAttribute("open");
    expect(chartDetails?.querySelector("summary")).toHaveTextContent("Chart details");
    expect(chartDetails).toHaveTextContent("Rahu Mahadasha, Saturn Antardasha");
    expect(document.querySelector(".detailed-answer")?.textContent).not.toContain(reviewed);
    expect(document.querySelector(".evidence-details")).toHaveTextContent("2027-01-01 00:00 UTC to 2028-01-01 00:00 UTC");
    expect(document.querySelector(".evidence-details")).not.toHaveAttribute("open");
  });

  it("shows a server-supplied Period themes section visibly, after Why, and none otherwise", () => {
    const answered = result("NO_MATCH");
    const theme = "During your Rahu Mahadasha throughout 2028, the reviewed significations associated with Rahu (forces) are the themes the texts associate with this period.";
    answered.answers[0].consultation_sections = [
      { kind: "direct", text: "In 2028 your calculated Vimshottari periods are the Rahu Mahadasha." },
      { kind: "why", text: "No reviewed Career indication applies to 2028." },
      { kind: "period_themes", text: `${theme} This does not predict an event or an outcome.` },
      { kind: "limit", text: "The available reviewed timing evidence does not establish a specific Career outcome for 2028." },
    ];
    const { unmount } = render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    const sections = [...document.querySelectorAll(".detailed-answer > section")];
    const themes = document.querySelector(".detailed-answer > section.consultation-period_themes");
    expect(themes).not.toBeNull();
    expect(themes?.querySelector("h4")).toHaveTextContent("Period themes");
    expect(themes).toHaveTextContent(theme);
    expect(sections.indexOf(themes!)).toBe(sections.findIndex((section) => section.classList.contains("consultation-why")) + 1);
    unmount();
    answered.answers[0].consultation_sections = answered.answers[0].consultation_sections.filter((section) => section.kind !== "period_themes");
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(document.querySelector(".consultation-period_themes")).toBeNull();
    expect(document.body).not.toHaveTextContent("Period themes");
  });

  it("shows each rule's review type only inside the evidence disclosure", () => {
    const answered = result("NO_MATCH");
    answered.answers[0].consultation_sections = [
      { kind: "direct", text: "In 2028 your calculated Vimshottari periods are the Rahu Mahadasha." },
      { kind: "limit", text: "The available reviewed timing evidence does not establish a specific Career outcome for 2028." },
    ];
    answered.answers[0].rule_review_types = [
      { rule_id: "bphs.d1.house_lord.10.equals_1.v1", review_type: "Independent reviewer (Pandit Shastri, Acharya)" },
      { rule_id: "bphs.d1.house_lord.10.in_4_or_10.v1", review_type: "Project-owner review (not independently certified)" },
      { rule_id: "bphs.d1.house_lord.10.equals_7.v1", review_type: "Reviewed by Pandit Shastri", reviewed_on: "28 Dec 2026" },
    ];
    const { unmount } = render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    const disclosure = document.querySelector(".evidence-details .rule-review-types");
    expect(disclosure).not.toBeNull();
    expect(disclosure).toHaveTextContent("bphs.d1.house_lord.10.equals_1.v1: Independent reviewer (Pandit Shastri, Acharya)");
    expect(disclosure).toHaveTextContent("bphs.d1.house_lord.10.in_4_or_10.v1: Project-owner review (not independently certified)");
    // NEXT-V170: a rule he decided by name shows the date.
    expect(disclosure).toHaveTextContent("bphs.d1.house_lord.10.equals_7.v1: Reviewed by Pandit Shastri · 28 Dec 2026");
    for (const section of document.querySelectorAll(".detailed-answer > section")) {
      expect(section).not.toHaveTextContent("Pandit Shastri");
      expect(section).not.toHaveTextContent("Project-owner review");
    }
    unmount();
    answered.answers[0].rule_review_types = [];
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(document.querySelector(".rule-review-types")).toBeNull();
  });

  it("keeps the Overview below the glance when a reviewed timing rule matched", () => {
    const answered = result("MATCH");
    const framing = "Your current Jupiter Mahadasha matches a reviewed BPHS timing rule.";
    const bullets = ["Periods: Jupiter Mahadasha throughout 2027, with Saturn Antardasha.", "Timing: the reviewed timing indication for Jupiter Mahadasha applies."];
    answered.answers[0].consultation_sections = [
      { kind: "direct", text: framing },
      { kind: "glance", text: bullets.join(" "), synthesis_sentences: bullets.map((text) => ({ text, claim_ids: [], fact_ids: ["segment-1"], rule_ids: [], calc_method_ids: [] })) },
      { kind: "limit", text: "The available reviewed timing evidence does not establish a specific Career outcome for 2027." },
    ];
    answered.answers[0].career_answer_plan = {
      plan_version: "career-answer-plan-v1", question_intent: answered.routing.intents[0],
      requested_time_scope: { start_date: "2027-01-01", end_date: "2027-12-31" },
      calculated_fact_ids: [], matched_claim_ids: ["timing-1"], timing_evidence_ids: ["bphs.timing.vimshottari.career.10th_lord.in_4.md.v1"],
      timing_references: [], approved_source_locators: [], limitation_ids: [], answerability: "REVIEWED_TIMING_CONTEXT", dasha_segments: [],
    };
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    const sections = document.querySelectorAll(".detailed-answer > section");
    expect(sections[0]).toHaveClass("year-glance");
    expect(sections[1]).toHaveClass("direct-answer");
    expect(sections[1]).toHaveTextContent(framing);
  });

  it("puts the direct answer first and labels calculated fact provenance correctly", () => {
    const answered = result("NO_MATCH");
    const placement = "Your D1 tenth-house lord is placed in the fifth house.";
    const interpretation = "Reviewed fifth or eleventh house Career context.";
    answered.answers[0].answer = `${placement} No reviewed Career timing rule matched the requested period. ${interpretation}`;
    answered.answers[0].claim_ledger = {
      ledger_version: "career-claim-ledger-v1", domain: "career", question_shape: "timing", requested_question_shape: "period",
      claims: [
        { claim_id: "career-fact", kind: "CALCULATED_FACT", evaluation_status: "MATCH", fact_ids: ["d1.tenth_lord.house"], rule_ids: [], evidence_item_ids: ["linked-evidence"], calculation_version: "v1", methodology_version: "lahiri", source_reference: "d1.tenth_lord.house", permitted_wording: placement, timing_reference: null, authorized_precision: null, missing_evidence: [] },
        { claim_id: "career-interpretation", kind: "APPROVED_INTERPRETATION", evaluation_status: "MATCH", fact_ids: ["d1.tenth_lord.house"], rule_ids: ["reviewed-rule"], evidence_item_ids: ["linked-evidence"], calculation_version: "v1", methodology_version: "lahiri", source_reference: "reviewed source", permitted_wording: interpretation, timing_reference: null, authorized_precision: null, missing_evidence: [] },
      ],
    };
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    const sections = document.querySelectorAll(".detailed-answer > section");
    expect(sections[0]).toHaveTextContent("No reviewed Career timing rule matched");
    expect(sections[1]).toHaveTextContent(placement);
    expect(sections[2]).toHaveTextContent(interpretation);
    expect(document.querySelector(".evidence-details")).toHaveTextContent("Not applicable to a calculated fact");
    expect(document.querySelector(".evidence-details")).toHaveTextContent("Linked interpretation evidence ID");
    expect(document.querySelector(".evidence-details")).toHaveTextContent("Calculated fact provenance");
    expect(document.querySelector(".technical-disclosure")).not.toHaveAttribute("open");
  });

  it("keeps prior turns visible and offers only supported follow-ups", () => {
    const first = result();
    first.routing.intents[0].time_range = { start_date: "2027-01-01", end_date: "2027-12-31" };
    first.answers[0].claim_ledger = {
      ledger_version: "career-claim-ledger-v1", domain: "career", question_shape: "timing", requested_question_shape: "period",
      claims: [{ claim_id: "career-timing-1", kind: "APPROVED_TIMING_INTERPRETATION", evaluation_status: "MATCH", fact_ids: [], rule_ids: [broadWindow.rule_id], evidence_item_ids: [], calculation_version: "v1", methodology_version: "v1", source_reference: "BPHS, verse 87", permitted_wording: broadWindow.reviewed_statement, timing_reference: "[2030-03-12,2046-03-12)", authorized_precision: "BROAD_PERIOD", missing_evidence: [] }],
    };
    const messages = [{ question: "How is my career in 2027?", response: { state: { consultation_id: "one", turn_id: "turn-one", domain: "career", intent: first.routing.intents[0], claim_ids: ["career-timing-1"], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: false }, analysis: first, reply: null, status: "answered" as const, source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [] } }];
    const onNew = vi.fn();
    render(<QuestionAnalysis result={first} messages={messages} onNewConsultation={onNew} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByRole("log")).toHaveTextContent("How is my career in 2027?");
    expect(screen.getByRole("button", { name: "Which Dasha applies?" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "What about 2028?" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /better than/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Wealth" })).not.toBeInTheDocument();
    screen.getByRole("button", { name: "New Consultation" }).click();
    expect(onNew).toHaveBeenCalledOnce();
  });

  it("keeps unsupported exact-month requests free of broad timing windows", () => {
    const answered = result();
    answered.answers[0].answer = "The requested timing precision is unsupported by the active Career methods.";
    answered.answers[0].timing = {
      ...answered.answers[0].timing!, status: "UNSUPPORTED", scope: "precision_unsupported",
      timing_answerability_established: false, windows: [],
      message: "The requested month or date precision is not supported by active Career timing rules; timing was not evaluated.",
    };
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText(/requested timing precision is unsupported/)).toBeInTheDocument();
    expect(screen.getByText(/No Career timing evidence was evaluated for this request/)).toBeInTheDocument();
    expect(screen.queryByText(/Broad period/)).not.toBeInTheDocument();
    expect(screen.queryByText(/default 40-year forward horizon/)).not.toBeInTheDocument();
  });

  it("shows a Career direct answer and linked source without repeating its interpretation", () => {
    const answered = result();
    answered.answers[0].answer = broadWindow.reviewed_statement;
    answered.answers[0].claim_ledger = {
      ledger_version: "career-claim-ledger-v1", domain: "career", question_shape: "timing", requested_question_shape: "period",
      claims: [{
        claim_id: "career-timing-1", kind: "APPROVED_TIMING_INTERPRETATION", evaluation_status: "MATCH",
        fact_ids: [], rule_ids: [broadWindow.rule_id], evidence_item_ids: [],
        calculation_version: "v2", methodology_version: "vimshottari-v1",
        source_reference: "Brihat Parāśara Horā Śāstra, Dasha-phala, verse 87",
        permitted_wording: broadWindow.reviewed_statement,
        timing_reference: "[2030-03-12,2046-03-12)", authorized_precision: "BROAD_PERIOD", missing_evidence: [],
      }],
    };
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getAllByText(broadWindow.reviewed_statement)).toHaveLength(1);
    expect(document.querySelector(".evidence-details")).toHaveTextContent(/Approved interpretation sources:.*bphs\.timing\.vimshottari\.career/);
    expect(screen.queryByText("Source-backed timing interpretation")).not.toBeInTheDocument();
    expect(screen.getByText("View the sources and method")).toBeInTheDocument();
  });

  it("says the placement and the reviewed statement once, each in its own part (NEXT-V160)", () => {
    const placement = "Your D1 tenth-house lord is placed in the fourth house.";
    const statement = "With the D1 tenth-house lord in the fourth house, this is contextual evidence for career matters.";
    const claim = (claim_id: string, kind: "CALCULATED_FACT" | "APPROVED_INTERPRETATION", permitted_wording: string) => ({
      claim_id, kind, evaluation_status: "MATCH" as const, fact_ids: [], rule_ids: ["bphs.d1.house_lord.10.equals_4.v1"], evidence_item_ids: [],
      calculation_version: "v2", methodology_version: "v1", source_reference: "source", permitted_wording, timing_reference: null, authorized_precision: null, missing_evidence: [],
    });
    const answered = result();
    answered.answers[0].answer = `${placement} ${statement}`;
    answered.answers[0].claim_ledger = { ledger_version: "career-claim-ledger-v1", domain: "career", question_shape: "general", requested_question_shape: "general", claims: [claim("fact-1", "CALCULATED_FACT", placement), claim("natal-1", "APPROVED_INTERPRETATION", statement)] };
    const { container, rerender } = render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(container.querySelector(".fact-panel")).toHaveTextContent(placement);
    expect(container.querySelector(".reviewed-panel")).toHaveTextContent(statement);
    expect(container.querySelector(".direct-answer")).toBeNull();
    // An Overview that says anything more stays, without what the parts below it say.
    const more = result();
    more.answers[0].answer = `${placement} ${statement} One more line.`;
    more.answers[0].claim_ledger = answered.answers[0].claim_ledger;
    rerender(<QuestionAnalysis result={more} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(container.querySelector(".direct-answer p")).toHaveTextContent(/^One more line\.$/);
    // Two reviewed statements that close with the same sentence say it once.
    const twice = result();
    twice.answers[0].consultation_sections = [{ kind: "direct", text: "The answer." }, { kind: "natal", text: "पहला कथन। समान समापन। दूसरा कथन। समान समापन।" }];
    rerender(<QuestionAnalysis result={twice} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(container.querySelector(".consultation-natal p")).toHaveTextContent(/^पहला कथन। समान समापन। दूसरा कथन।$/);
  });

  it("renders application-owned broad timing dates and limitations", () => {
    render(<QuestionAnalysis result={result()} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText("Career Timing Context")).toBeInTheDocument();
    expect(screen.getAllByText("Broad period")[0]).toBeInTheDocument();
    expect(screen.getByText(/Displayed intersection: Mar 12, 2030 to Mar 12, 2046/)).toBeInTheDocument();
    expect(document.querySelector(".timing-provenance")).toHaveTextContent("2030-03-12 00:00 UTC to 2046-03-12 00:00 UTC");
    expect(screen.getByText("Source-backed timing interpretation")).toBeInTheDocument();
    expect(screen.getByText("no exact event date")).toBeInTheDocument();
    expect(screen.queryByText(/exact prediction/i)).not.toBeInTheDocument();
  });

  it("renders mixed precision windows independently with collapsed provenance", () => {
    const mixed = result();
    mixed.answers[0].timing!.windows = [broadWindow, subPeriodWindow];
    render(<QuestionAnalysis result={mixed} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getAllByText("Broad period")[0]).toBeInTheDocument();
    expect(screen.getAllByText("Sub-period")[0]).toBeInTheDocument();
    expect(screen.getByText(/Moon Mahadasha and Venus Antardasha/)).toBeInTheDocument();
    expect(screen.getByText("This period overlaps the previous displayed window.")).toBeInTheDocument();
    expect(screen.getAllByText("View timing evidence & methodology")).toHaveLength(2);
    expect(document.querySelectorAll(".timing-provenance")).toHaveLength(2);
    expect([...document.querySelectorAll<HTMLDetailsElement>(".timing-provenance")].every((item) => !item.open)).toBe(true);
    expect(screen.queryByText(/strongest|best/i)).not.toBeInTheDocument();
  });

  it("renders no-match and UNKNOWN messages distinctly", () => {
    const { rerender } = render(<QuestionAnalysis result={result("NO_MATCH")} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText(/No approved timing rule for career applies/)).toBeInTheDocument();
    rerender(<QuestionAnalysis result={result("UNKNOWN")} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText(/not sufficient to evaluate/)).toBeInTheDocument();
  });

  it("shows requested and evaluated ranges and the source interval separately", () => {
    const bounded = result();
    bounded.answers[0].timing = {
      ...bounded.answers[0].timing!,
      scope: "requested_range",
      requested_start_date: "2031-03-01",
      requested_end_date: "2031-03-31",
      calendar_timezone_offset: "+0530",
      evaluated_start: "2031-03-01T00:00:00Z",
      evaluated_end: "2031-04-01T00:00:00Z",
      windows: [{ ...broadWindow, effective_start: "2031-03-01T00:00:00Z", effective_end: "2031-04-01T00:00:00Z" }],
    };
    render(<QuestionAnalysis result={bounded} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText(/2031-03-01 through 2031-03-31 \(inclusive, UTC\+05:30\)/)).toBeInTheDocument();
    expect(screen.getByText(/Evaluated interval: Mar 1, 2031 to Apr 1, 2031/)).toBeInTheDocument();
    expect(screen.getByText(/Displayed intersection: Mar 1, 2031 to Apr 1, 2031/)).toBeInTheDocument();
    expect(document.querySelector(".timing-provenance")).toHaveTextContent("2031-03-01 00:00 UTC to 2031-04-01 00:00 UTC");
    expect(screen.getByText(/2030-03-12 00:00 UTC to 2046-03-12 00:00 UTC/)).toBeInTheDocument();
  });

  it("offers readable clarification choices backed by the exact prior claim IDs", () => {
    const first = result("NO_MATCH");
    first.routing.intents[0].time_range = { start_date: "2027-01-01", end_date: "2027-12-31" };
    first.answers[0].claim_ledger = {
      ledger_version: "career-claim-ledger-v1", domain: "career", question_shape: "timing", requested_question_shape: "period",
      claims: [
        { claim_id: "career-fact", kind: "CALCULATED_FACT", evaluation_status: "MATCH", fact_ids: [], rule_ids: [], evidence_item_ids: [], calculation_version: "v1", methodology_version: "v1", source_reference: "fact", permitted_wording: "Your D1 tenth-house lord is placed in the fifth house.", missing_evidence: [] },
        { claim_id: "career-natal", kind: "APPROVED_INTERPRETATION", evaluation_status: "MATCH", fact_ids: [], rule_ids: ["natal-rule"], evidence_item_ids: [], calculation_version: "v1", methodology_version: "v1", source_reference: "source", permitted_wording: "Reviewed Career context.", missing_evidence: [] },
        { claim_id: "career-timing-status", kind: "INSUFFICIENT_EVIDENCE", evaluation_status: "NO_MATCH", fact_ids: [], rule_ids: ["timing-rule"], evidence_item_ids: [], calculation_version: "v1", methodology_version: "v1", source_reference: "source", permitted_wording: "No reviewed timing rule matched.", missing_evidence: [] },
      ],
    };
    const state = { consultation_id: "one", turn_id: "first", domain: "career", intent: first.routing.intents[0], claim_ids: ["career-natal", "career-timing-status"], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: false };
    const messages = [
      { question: "How is my career in 2027?", response: { state, analysis: first, reply: null, status: "answered" as const, source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [] } },
      { question: "Why did you say that?", response: { state: { ...state, turn_id: "second" }, analysis: null, reply: "Which claim do you mean?", status: "clarification" as const, source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [] } },
    ];
    const onAnalyze = vi.fn().mockResolvedValue(true);
    render(<QuestionAnalysis result={first} messages={messages} onAnalyze={onAnalyze} loading={false} error="" />);
    fireEvent.click(screen.getByRole("button", { name: "Explain the fifth-house Career interpretation" }));
    expect(onAnalyze).toHaveBeenCalledWith("Explain claim career-natal", "Explain the fifth-house Career interpretation", { reference_turn_id: "first", claim_ids: ["career-natal"] });
    fireEvent.click(screen.getByRole("button", { name: "Explain the 2027 Career timing limitation" }));
    expect(onAnalyze).toHaveBeenCalledWith("Explain claim career-timing-status", "Explain the 2027 Career timing limitation", { reference_turn_id: "first", claim_ids: ["career-timing-status"] });
  });

  it("still reads an older API's ISO bounds without microseconds and retains the exact reply", () => {
    const reply = "For 2027, the calculated Vimshottari periods are: Saturn Mahadasha, Sun Antardasha: source MD 2016-09-18T13:31:45.502436+00:00 to 2035-09-19T07:31:45.502436+00:00 UTC; local overlap 2027-01-01T00:00:00+00:00 to 2027-08-22T22:04:45.502436+00:00 (end exclusive). Saturn Mahadasha, Moon Antardasha: source MD 2016-09-18T13:31:45.502436+00:00 to 2035-09-19T07:31:45.502436+00:00 UTC; local overlap 2027-08-22T22:04:45.502436+00:00 to 2028-01-01T00:00:00+00:00 (end exclusive). No reviewed Career timing rule matched 2027. These calculated periods alone do not establish a promotion.";
    const response = { state: { consultation_id: "one", turn_id: "reply", domain: "career", intent: null, claim_ids: [], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: true }, analysis: null, reply, status: "answered" as const, source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [] };
    render(<QuestionAnalysis result={null} messages={[{ question: "Which Dasha applies?", response }]} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(document.querySelectorAll(".reply-period")).toHaveLength(2);
    expect(document.querySelector(".reply-period-grid")).toHaveTextContent("Aug 22, 2027, 22:04 UTC+00:00");
    expect(document.querySelector(".reply-period-grid")).not.toHaveTextContent(".502436");
    expect(document.querySelector(".reply-limitation")).toHaveTextContent("No reviewed Career timing rule matched 2027");
    expect(screen.getByText("View the full Dasha response").closest("details")).toHaveTextContent(".502436");
  });

  it("shows a Hindi Dasha reply as the same structured view, in Hindi (NEXT-HINDI-02)", () => {
    setCurrentLanguage("hi");
    try {
      const response = { state: { consultation_id: "one", turn_id: "reply", domain: "career", intent: null, claim_ids: [], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: true }, analysis: null, reply: HINDI_DASHA_REPLY, status: "answered" as const, source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [], consultation_sections: [HINDI_DASHA_CONTEXT] };
      render(<QuestionAnalysis result={null} messages={[{ question: "कौन सी दशा लागू है?", response }]} onAnalyze={vi.fn()} loading={false} error="" />);
      const periods = document.querySelectorAll(".reply-period");
      expect(periods).toHaveLength(2);
      expect(periods[0]).toHaveTextContent("अवधि 1 · अनुरोधित अवधि से साझा समय");
      expect(periods[0]).toHaveTextContent("केतु महादशा");
      expect(periods[0]).toHaveTextContent("शुक्र अंतर्दशा");
      expect(periods[0]).toHaveTextContent("1 जनवरी 2027 → 2 नवंबर 2027 (अंतिम तिथि शामिल नहीं)");
      expect(periods[1]).toHaveTextContent("2 नवंबर 2027 → 1 जनवरी 2028 (अंतिम तिथि शामिल नहीं)");
      expect(document.querySelector(".reply-periods > p")).toHaveTextContent("2027 के लिए गणना की गई विंशोत्तरी अवधियाँ ये हैं:");
      // The Dasha context is shown once, under its heading, and not again in the limitation line.
      expect(document.querySelector(".consultation-dasha_context p")).toHaveTextContent(HINDI_DASHA_CONTEXT.text);
      expect(document.querySelector(".reply-limitation")?.textContent ?? "").not.toContain(HINDI_DASHA_CONTEXT.text);
      expect(document.querySelector(".reply-limitation")).toHaveTextContent("स्थापित नहीं करतीं");
      expect(document.querySelector(".reply-periods")?.textContent ?? "").not.toMatch(/Period \d|Mahadasha|end exclusive/);
      expect(screen.getByText("दशा का पूरा उत्तर देखें").closest("details")).toHaveTextContent("स्रोत महादशा 5 अप्रैल 2026 से 5 अप्रैल 2033 UTC");
    } finally {
      setCurrentLanguage("en");
    }
  });

  it("shows the API's day-month-year period bounds as written (NEXT-PLAINWORDS-02)", () => {
    const reply = "For 2027, the calculated Vimshottari periods are: Jupiter Mahadasha, Moon Antardasha: source MD 18 Mar 2015 to 18 Mar 2031 UTC; local source MD 18 Mar 2015 to 18 Mar 2031; source AD 17 Jul 2026 to 16 Nov 2027 UTC; local source AD 17 Jul 2026 to 16 Nov 2027; overlap with 2027 1 Jan 2027 to 16 Nov 2027 UTC (end exclusive); local overlap 1 Jan 2027 to 16 Nov 2027 (end exclusive). Jupiter Mahadasha, Mars Antardasha: source MD 18 Mar 2015 to 18 Mar 2031 UTC; local source MD 18 Mar 2015 to 18 Mar 2031; source AD 16 Nov 2027 to 22 Oct 2028 UTC; local source AD 16 Nov 2027 to 22 Oct 2028; overlap with 2027 16 Nov 2027 to 1 Jan 2028 UTC (end exclusive); local overlap 16 Nov 2027 to 1 Jan 2028 (end exclusive). No reviewed Career timing rule matched 2027. These calculated periods alone do not establish a promotion.";
    const response = { state: { consultation_id: "one", turn_id: "reply", domain: "career", intent: null, claim_ids: [], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: true }, analysis: null, reply, status: "answered" as const, source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [] };
    render(<QuestionAnalysis result={null} messages={[{ question: "Which Dasha applies?", response }]} onAnalyze={vi.fn()} loading={false} error="" />);
    const periods = document.querySelectorAll(".reply-period");
    expect(periods).toHaveLength(2);
    expect(periods[0]).toHaveTextContent("1 Jan 2027 → 16 Nov 2027 (end exclusive)");
    expect(periods[1]).toHaveTextContent("16 Nov 2027 → 1 Jan 2028 (end exclusive)");
    expect(document.querySelector(".reply-period-grid")).not.toHaveTextContent(/\d{4}-\d{2}-\d{2}T/);
    expect(document.querySelector(".reply-limitation")).toHaveTextContent("No reviewed Career timing rule matched 2027");
    expect(screen.getByText("View the full Dasha response").closest("details")).toHaveTextContent("source MD 18 Mar 2015 to 18 Mar 2031 UTC");
  });

  it("distinguishes full and partial unsupported ranges", () => {
    const unsupported = result("NO_MATCH");
    unsupported.answers[0].timing = { ...unsupported.answers[0].timing!, status: "UNSUPPORTED", scope: "requested_range", requested_start_date: "2070-01-01", requested_end_date: "2070-12-31" };
    const { rerender } = render(<QuestionAnalysis result={unsupported} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText(/No Career timing evidence was evaluated/)).toBeInTheDocument();
    const partial = result("NO_MATCH");
    partial.answers[0].timing = { ...partial.answers[0].timing!, scope: "requested_range", requested_start_date: "2065-01-01", requested_end_date: "2067-12-31", evaluated_start: "2065-01-01T00:00:00Z", evaluated_end: "2066-01-01T00:00:00Z", partially_supported: true };
    rerender(<QuestionAnalysis result={partial} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText(/Only the part shown here was checked/)).toBeInTheDocument();
  });

  it.each(["property", "marriage", "health"])("shows no interpretation for unsupported %s", (domain) => {
    const unsupported = result();
    unsupported.routing.intents[0].domain = domain;
    unsupported.selections = [{ question_intent: unsupported.routing.intents[0], selected_matched: [], relevant_unmatched: [], relevant_unknown: [], excluded: [], capability_summary: { timing_requested: false, timing_answerability_established: false, has_matched_evidence: false } }];
    unsupported.answers[0].narrative = { summary: "Unapproved interpretive claim", explanation: "Unapproved detail", question_relevance: "Unapproved relevance" };
    render(<QuestionAnalysis result={unsupported} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText("No approved reading is available for this area yet.")).toBeInTheDocument();
    expect(screen.queryByText("Unapproved interpretive claim")).not.toBeInTheDocument();
    expect(screen.queryByText("Career Timing Context")).not.toBeInTheDocument();
  });

  it.each([["family", true], ["family", false], ["marriage", true]])("says no reading is available for %s only when none is listed above (listed: %s)", (domain, listed) => {
    const answered = result();
    answered.routing.intents[0].domain = domain;
    answered.selections = [{ question_intent: answered.routing.intents[0], selected_matched: [], relevant_unmatched: [], relevant_unknown: [], excluded: [], capability_summary: { timing_requested: false, timing_answerability_established: false, has_matched_evidence: false } }];
    const items = listed ? [{ reading_id: "house-lord:4.7", kind: "house_lord", text: "An approved reading.", label: "Owner-approved, not independently certified" }] : [];
    answered.answers = [{ ...baseAnswer, answer: "No approved reading is available for this area yet.", corpus_limitation: true, texts_say: { response_version: "texts-say-v1", groups: [{ scope: "area", title: `About ${domain}`, items }] } } as unknown as AnalysisResult["answers"][number]];
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.queryAllByText("An approved reading.")).toHaveLength(listed ? 1 : 0);
    expect(screen.queryAllByText("No approved reading is available for this area yet.")).toHaveLength(listed ? 0 : 1);
    expect(screen.getByText("This answer uses the readings approved so far.")).toBeInTheDocument();
  });

  it("keeps the follow-up box compact while an answer is read, and opens it at a tap", () => {
    const answered = result();
    const messages = [{ question: "Career?", response: { status: "answered", analysis: answered, reply: null, state: { consultation_id: "c", turn_id: "t" } } }] as unknown as ConsultationMessage[];
    const props = { result: null, onAnalyze: vi.fn(), loading: false, error: "" };
    const { container, rerender } = render(<QuestionAnalysis {...props} messages={[]} />);
    const form = container.querySelector(".question-form")!;
    expect(form).not.toHaveClass("is-compact");
    rerender(<QuestionAnalysis {...props} messages={messages} />);
    expect(form).toHaveClass("is-compact");
    const box = screen.getByLabelText("Ask a follow-up");
    fireEvent.click(box);
    expect(form).not.toHaveClass("is-compact");
    // A tap inside the box keeps it open; a tap on the answer makes it compact, with the words kept.
    fireEvent.change(box, { target: { value: "And next year?" } });
    fireEvent.pointerDown(screen.getByRole("button", { name: "Ask AstroAtul" }));
    expect(form).not.toHaveClass("is-compact");
    fireEvent.pointerDown(container.querySelector(".consultation-turn")!);
    expect(form).toHaveClass("is-compact");
    expect(box).toHaveValue("And next year?");
    // What happens to a question sent is never hidden.
    rerender(<QuestionAnalysis {...props} messages={messages} loading />);
    expect(form).not.toHaveClass("is-compact");
    rerender(<QuestionAnalysis {...props} messages={messages} error="Failed" />);
    expect(form).not.toHaveClass("is-compact");
  });

  it("shows supplied source references and a loading state", () => {
    const answered = result();
    answered.answers[0].evidence = [{ placement_explanation: "Supplied placement", reviewed_statement: "Reviewed statement", question_framing: "Supplied framing", source_work: "BPHS", source_section: "Section 1", source_reference: "Verse 12", chart_scope: "D1/Rashi", posture: "static/contextual", domain: "career" }];
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={true} error="" />);
    expect(screen.getByRole("status")).toHaveTextContent("Reviewing the available chart evidence");
    expect(screen.getByRole("button", { name: "Reviewing evidence…" })).toBeDisabled();
    expect(screen.getByLabelText("Your astrology question")).toHaveAttribute("readonly");
    expect(screen.getByLabelText("Your astrology question")).not.toBeDisabled();
    expect(screen.getByText("Verse 12")).toBeInTheDocument();
  });

  it("sends with Enter and keeps Shift+Enter available for a new line", async () => {
    const onAnalyze = vi.fn().mockResolvedValue(true);
    render(<QuestionAnalysis result={null} messages={[]} onAnalyze={onAnalyze} loading={false} error="" />);
    const input = screen.getByLabelText("Your astrology question");
    fireEvent.change(input, { target: { value: "How is my career?" } });
    fireEvent.keyDown(input, { key: "Enter", shiftKey: true });
    expect(onAnalyze).not.toHaveBeenCalled();
    fireEvent.keyDown(input, { key: "Enter" });
    await waitFor(() => expect(onAnalyze).toHaveBeenCalledWith("How is my career?"));
    expect(input).toHaveValue("");
  });

  it("follows the latest response only while the reader is near the page bottom", () => {
    const scrollIntoView = vi.fn();
    const original = Element.prototype.scrollIntoView;
    Object.defineProperty(Element.prototype, "scrollIntoView", { configurable: true, value: scrollIntoView });
    const frame = vi.spyOn(window, "requestAnimationFrame").mockImplementation((callback) => { callback(0); return 1; });
    Object.defineProperty(document.documentElement, "scrollHeight", { configurable: true, value: 2000 });
    Object.defineProperty(window, "innerHeight", { configurable: true, value: 600 });
    const message = (turnId: string) => ({ question: `Question ${turnId}`, response: { state: { turn_id: turnId }, analysis: null, reply: `Reply ${turnId}`, status: "answered", source_references: [], resolved_claim_ids: [] } }) as unknown as ConsultationMessage;
    try {
      const { rerender } = render(<QuestionAnalysis result={null} messages={[message("one")]} onAnalyze={vi.fn()} loading={false} error="" />);
      expect(scrollIntoView).toHaveBeenCalledTimes(1);
      Object.defineProperty(window, "scrollY", { configurable: true, value: 100 });
      fireEvent.scroll(window);
      rerender(<QuestionAnalysis result={null} messages={[message("one"), message("two")]} onAnalyze={vi.fn()} loading={false} error="" />);
      expect(scrollIntoView).toHaveBeenCalledTimes(1);
    } finally {
      Object.defineProperty(Element.prototype, "scrollIntoView", { configurable: true, value: original });
      frame.mockRestore();
    }
  });
});

describe("QuestionAnalysis Dasha context", () => {
  const framing = "These are calculated chart relationships, counted from your D1 Lagna; a reviewed Career rule that interprets this Dasha is not yet available.";
  const context = {
    kind: "dasha_context" as const,
    text: `Rahu, your Mahadasha lord, is not assigned sign rulership under the classical seven-planet lordship convention used here. ${framing}`,
    fact_sentences: [{ text: "Rahu, your Mahadasha lord, is not assigned sign rulership under the classical seven-planet lordship convention used here.", fact_ids: ["jyotish.dasha_linkage.v1.lord.rahu.ruled_houses"] }],
    framing,
    interpretation_rule_ids: [],
  };

  it("renders the Dasha context after the chronology and keeps the fact mapping in evidence details", () => {
    const answered = result("NO_MATCH");
    answered.answers[0].consultation_sections = [
      { kind: "direct", text: "For 2027, no reviewed natal Career interpretation is available." },
      { kind: "dasha", text: "Calculated Vimshottari periods in 2027 (local dates): Rahu Mahadasha, Saturn Antardasha." },
      context,
      { kind: "timing", text: "No reviewed Career timing rule matched 2027." },
      { kind: "limit", text: "The available reviewed timing evidence does not establish a specific Career outcome for 2027." },
    ];
    answered.answers[0].answer = answered.answers[0].consultation_sections.map((section) => section.text).join(" ");
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    // Visible: Overview, Reviewed timing, conclusion; chronology and lord relationships sit,
    // in order, inside the collapsed "Chart details" disclosure.
    expect(document.querySelectorAll(".detailed-answer > section")).toHaveLength(3);
    const details = document.querySelector(".detailed-answer > details.chart-details");
    expect(details).not.toHaveAttribute("open");
    const inner = details!.querySelectorAll("section");
    expect(inner).toHaveLength(2);
    expect(inner[0]).toHaveClass("consultation-dasha");
    expect(inner[1]).toHaveClass("consultation-section", "consultation-dasha_context");
    expect(inner[1]).toHaveTextContent("Calculated Dasha lord relationships");
    expect(inner[1]).toHaveTextContent(framing);
    expect(inner[1]).not.toHaveTextContent("jyotish.dasha_linkage.v1");
    const evidence = document.querySelector(".evidence-details");
    expect(evidence).not.toHaveAttribute("open");
    expect(evidence).toHaveTextContent("jyotish.dasha_linkage.v1.lord.rahu.ruled_houses");
  });

  it("renders the follow-up Dasha context separately from the limitation line", () => {
    const reply = `For 2027, the calculated Vimshottari periods are: Rahu Mahadasha, Venus Antardasha: source MD 2018-01-01T00:00:00+00:00 to 2036-01-01T00:00:00+00:00 UTC; local overlap 2027-01-01T00:00:00+00:00 to 2028-01-01T00:00:00+00:00 (end exclusive). ${context.text} No reviewed Career timing rule matched 2027. These calculated periods alone do not establish a promotion.`;
    const response = { state: { consultation_id: "one", turn_id: "reply", domain: "career", intent: null, claim_ids: [], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: true }, analysis: null, reply, status: "answered" as const, source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [], consultation_sections: [context] };
    render(<QuestionAnalysis result={null} messages={[{ question: "Which Dasha applies?", response }]} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(document.querySelector(".consultation-dasha_context")).toHaveTextContent(framing);
    expect(document.querySelector(".reply-limitation")).toHaveTextContent("No reviewed Career timing rule matched 2027");
    expect(document.querySelector(".reply-limitation")).not.toHaveTextContent("counted from your D1 Lagna");
    expect(document.querySelector(".reply-evidence")).toHaveTextContent("jyotish.dasha_linkage.v1.lord.rahu.ruled_houses");
  });
});

describe("QuestionAnalysis year synthesis", () => {
  const framing = "Each line states only a shared calculated reference between a reviewed indication and a period; it does not combine, weigh, or rank the indications.";
  const link = {
    link_type: "SAME_PLANET" as const,
    claim_id: "career-approved_interpretation-bphs.d1.house_lord.10.in_4_or_10.v1@v1",
    claim_label: "the reviewed indication about your 10th lord's placement",
    claim_subject: "your 10th lord, Jupiter",
    claim_fact_ids: ["jyotish.d1.house_lord.10.placement_house", "jyotish.d1.house.10.lord"],
    claim_rule_ids: ["bphs.d1.house_lord.10.in_4_or_10.v1"],
    dasha_fact_ids: ["jyotish.dasha_linkage.v1.lord.jupiter.ruled_houses", "jyotish.dasha_linkage.v1.lord.jupiter.is_tenth_lord"],
    dasha_rule_ids: [],
    calc_method_ids: ["jyotish.dasha_linkage.v1"],
    segment_ids: ["vimshottari-v1:a:b"],
    period_role: "Mahadasha" as const,
    period_lord: "Jupiter",
    period_span: "18 Mar 2015 to 18 Mar 2031",
    period_covers_year: true,
    shared_reference: "planet:jupiter",
    text: "Shared planet, Jupiter: the reviewed indication about your 10th lord's placement concerns your 10th lord, Jupiter, and Jupiter is the Mahadasha lord (18 Mar 2015 to 18 Mar 2031).",
  };
  const line = "The reviewed indication about your 10th lord's placement concerns your 10th lord, Jupiter, and Jupiter is the Mahadasha lord (18 Mar 2015 to 18 Mar 2031).";
  // NEXT-TONE-01: the server carries the framing in `framing` only; the visible text is the lines.
  const why = { kind: "why" as const, text: line, framing, synthesis_links: [link], synthesis_sentences: [{ text: line, claim_ids: [link.claim_id], fact_ids: [...link.claim_fact_ids, ...link.dasha_fact_ids], rule_ids: link.claim_rule_ids, calc_method_ids: link.calc_method_ids }] };
  const natal = { kind: "natal" as const, text: "The available reviewed natal Career context is: Your D1 tenth-house lord is placed in the fourth house." };

  it("renders the why section after the overview and keeps citations in evidence details", () => {
    const answered = result("MATCH");
    answered.answers[0].consultation_sections = [
      { kind: "direct", text: "For 2027, no reviewed Career timing rule matched. The reviewed indication about your 10th lord's placement concerns your 10th lord, Jupiter, and Jupiter is the Mahadasha lord throughout 2027." },
      why,
      natal,
      { kind: "dasha", text: "Calculated Vimshottari periods in 2027 (local dates): Jupiter Mahadasha, Moon Antardasha." },
      { kind: "limit", text: "These are reviewed indications and calculated periods for 2027, not a prediction of specific events." },
    ];
    answered.answers[0].answer = answered.answers[0].consultation_sections.map((section) => section.text).join(" ");
    render(<QuestionAnalysis result={answered} onAnalyze={vi.fn()} loading={false} error="" />);
    const sections = document.querySelectorAll(".detailed-answer > section");
    expect(sections[1]).toHaveClass("consultation-section", "consultation-why");
    expect(sections[1]).toHaveTextContent("Why: shared references with the Dasha periods");
    expect(sections[1]).toHaveTextContent(line);
    expect(sections[1]).not.toHaveTextContent(framing);
    expect(sections[1]).not.toHaveTextContent("jyotish.dasha_linkage.v1.lord.jupiter.is_tenth_lord");
    const evidence = document.querySelector(".evidence-details");
    expect(evidence?.querySelector(".synthesis-framing")).toHaveTextContent(framing);
    expect(evidence).toHaveTextContent("SAME_PLANET · planet:jupiter");
    expect(evidence).toHaveTextContent("jyotish.dasha_linkage.v1.lord.jupiter.is_tenth_lord");
    // Calculation method is provenance, shown apart from (absent) admitted Dasha rules.
    expect(evidence).toHaveTextContent("rules none admitted");
    expect(evidence).toHaveTextContent("calculation method jyotish.dasha_linkage.v1");
    expect(sections[2]).toHaveClass("consultation-section", "consultation-natal");
    expect(sections[2]).toHaveTextContent("Reviewed natal context");
    expect(sections[2]).toHaveTextContent(natal.text);
    expect(sections[0]).not.toHaveTextContent("natal Career context");
    for (const section of Array.from(sections).slice(0, 3)) expect(section).not.toHaveTextContent(link.claim_id);
  });

  it("renders a Why? reply with its synthesis citations behind a disclosure", () => {
    const reply = `For 2027: ${why.text} To go deeper, choose the reviewed indication about your 10th lord's placement for its rule, source and calculated facts, or ask about a named Dasha period.`;
    const response = { state: { consultation_id: "one", turn_id: "reply", domain: "career", intent: null, claim_ids: [], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: false }, analysis: null, reply, status: "answered" as const, source_references: [], resolved_claim_ids: [link.claim_id], resolved_evidence_item_ids: [], resolved_timing_references: [], consultation_sections: [why] };
    render(<QuestionAnalysis result={null} messages={[{ question: "Why?", response }]} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByText(reply)).toBeInTheDocument();
    expect(screen.getByText(reply)).not.toHaveTextContent(link.claim_id);
    expect(screen.queryByText("Choose what to explain")).not.toBeInTheDocument();
    const details = document.querySelector(".reply-evidence");
    expect(details).toHaveTextContent("View synthesis citations");
    expect(details?.querySelector(".synthesis-framing")).toHaveTextContent(framing);
    expect(screen.getByText(reply)).not.toHaveTextContent(framing);
    expect(details).toHaveTextContent("jyotish.dasha_linkage.v1.lord.jupiter.ruled_houses");
  });

  it("renders a bare-comparison domain choice on a fresh conversation and sends it without a reference", () => {
    const state = { consultation_id: "fresh", turn_id: "clarify", domain: null, intent: null, claim_ids: [], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: true };
    const choices = [{ label: "Career", question: "Compare 2027 and 2028 for my career", claim_ids: [] }];
    const messages: ConsultationMessage[] = [
      { question: "Which is better, 2027 or 2028?", response: { state, analysis: null, reply: "Which area should I compare 2027 and 2028 for?", status: "clarification", source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [], choices } },
    ];
    const onAnalyze = vi.fn().mockResolvedValue(true);
    render(<QuestionAnalysis result={null} messages={messages} onAnalyze={onAnalyze} loading={false} error="" />);
    expect(screen.getByText("Which area should I compare 2027 and 2028 for?")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Career" }));
    expect(onAnalyze).toHaveBeenCalledWith("Compare 2027 and 2028 for my career", "Career", undefined);
  });

  it("renders server choices as plain-language buttons that send ids only as references", () => {
    const first = result("MATCH");
    const state = { consultation_id: "one", turn_id: "first", domain: "career", intent: first.routing.intents[0], claim_ids: [link.claim_id, "career-timing-1"], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: false };
    const choices = [
      { label: "The reviewed indication about your 10th lord's placement", question: "Explain the reviewed indication about your 10th lord's placement", claim_ids: [link.claim_id] },
      { label: "The reviewed timing indication about your 10th lord's Mahadasha", question: "Explain the reviewed timing indication about your 10th lord's Mahadasha", claim_ids: ["career-timing-1"] },
    ];
    const prompt = "Which reviewed indication do you mean: the reviewed indication about your 10th lord's placement or the reviewed timing indication about your 10th lord's Mahadasha?";
    const messages: ConsultationMessage[] = [
      { question: "How will my career be in 2027?", response: { state, analysis: first, reply: null, status: "answered", source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [] } },
      { question: "Explain this particular claim", response: { state: { ...state, turn_id: "second" }, analysis: null, reply: prompt, status: "clarification", source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [], choices } },
    ];
    const onAnalyze = vi.fn().mockResolvedValue(true);
    render(<QuestionAnalysis result={first} messages={messages} onAnalyze={onAnalyze} loading={false} error="" />);
    const group = screen.getByLabelText("Choose what to explain", { selector: ".clarification-choices" });
    expect(group).not.toHaveTextContent(link.claim_id);
    expect(group).not.toHaveTextContent("career-timing-1");
    fireEvent.click(screen.getByRole("button", { name: choices[1].label }));
    expect(onAnalyze).toHaveBeenCalledWith(choices[1].question, choices[1].label, { reference_turn_id: "first", claim_ids: ["career-timing-1"] });
  });
});

const provisionalItem = {
  rule_id: "provisional.bphs.d1.house_lord.5.equals_7.spirituality.v1", rule_version: "v1", tier: "provisional" as const,
  badge: "Provisional · low confidence" as const, domain: "spirituality",
  placement_explanation: "Your D1 fifth-house lord is placed in the seventh house.",
  statement: "With the D1 fifth-house lord in the seventh house, the text associates the placement with adherence to every dharma.",
  fact_ids: ["jyotish.d1.house_lord.5.placement_house"], corpus_release: "jyotish.provisional@v1",
  justification: {
    source_work: "Brihat Parashara Hora Shastra (selected edition)", locator: "Sutesha-phala, verse 40; PDF p. 188",
    original_text: "सुतेशे कामगे मानी सर्वधर्मसमन्वितः ।", draft_translation: "When the lord of the fifth is in the seventh…",
    interpretive_reasoning: "Devotional qualities, so Spirituality.", conventions: ["Houses counted from the D1 Lagna."],
    confidence: "low" as const, author: "drafted_by: AI agent; adopted_by: project owner (pending)", status: "provisional" as const, transcription_notes: "Kept as printed.",
  },
};

function provisionalResult(): AnalysisResult {
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain: "spirituality", shape: "descriptive", temporal_intent: "timeless", requires_timing: false }], issues: [] },
    selections: [],
    answers: [{ ...baseAnswer, answer: "Your D1 chart contains reviewed contextual evidence relevant to Spirituality.", reviewed_interpretations: ["Reviewed spirituality wording."], provisional_interpretations: [provisionalItem] }],
  };
}

describe("QuestionAnalysis provisional tier (NEXT-PROVISIONAL-01)", () => {
  it("offers the beta toggle, off by default, and reports changes", () => {
    const onChange = vi.fn();
    render(<QuestionAnalysis result={null} onAnalyze={vi.fn()} loading={false} error="" onShowProvisionalChange={onChange} />);
    const toggle = screen.getByRole("switch", { name: "Show provisional interpretations (beta)" });
    expect(toggle).not.toBeChecked();
    fireEvent.click(toggle);
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it("renders provisional content with its badge, apart from the reviewed answer, and the full justification in the evidence", () => {
    render(<QuestionAnalysis result={provisionalResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional onShowProvisionalChange={vi.fn()} />);
    const section = screen.getByRole("region", { name: "Provisional interpretations" });
    expect(section).toHaveTextContent("Provisional · low confidence");
    expect(section).toHaveTextContent(provisionalItem.statement);
    expect(section).toHaveTextContent("These have not been through expert review yet.");
    expect(screen.getByText("Reviewed spirituality wording.").closest(".provisional-interpretations")).toBeNull();
    const disclosure = document.querySelector(".evidence-details .provisional-justifications");
    expect(disclosure).not.toBeNull();
    for (const text of [provisionalItem.justification.original_text, provisionalItem.justification.draft_translation, provisionalItem.justification.interpretive_reasoning, provisionalItem.justification.locator, "drafted_by: AI agent; adopted_by: project owner (pending)", "Houses counted from the D1 Lagna.", "Low (author's own)", "Kept as printed."]) {
      expect(disclosure).toHaveTextContent(text);
    }
    // NEXT-V126: a draft keeps "Draft translation".
    expect(disclosure).toHaveTextContent("Draft translation");
    expect(disclosure?.querySelector(".provisional-badge")).toHaveTextContent("Provisional · low confidence");
    expect(section.textContent).not.toMatch(/\breviewed\b/i);
  });

  it("hides provisional content while the toggle is off, even if the response carries it", () => {
    render(<QuestionAnalysis result={provisionalResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    expect(screen.queryByRole("region", { name: "Provisional interpretations" })).toBeNull();
    expect(document.querySelector(".provisional-justifications")).toBeNull();
    expect(screen.queryByText("Provisional · low confidence")).toBeNull();
  });
});

// NEXT-MARRIAGE-01: a marriage timing answer (texts from benchmark v23 journey M04, synthetic).
const marriageSection = (kind: ConsultationSection["kind"], lines: string[]): ConsultationSection => ({
  kind, text: lines.join(" "), fact_sentences: [], framing: null, interpretation_rule_ids: [], synthesis_links: [],
  synthesis_sentences: lines.map((text) => ({ text, claim_ids: [], fact_ids: [], rule_ids: [], calc_method_ids: [] })),
});
const heldItem = {
  ...provisionalItem,
  rule_id: "provisional.bphs.d1.house_lord.7.equals_9.marriage.v1", badge: "Provisional · high confidence" as const, domain: "marriage",
  placement_explanation: "Your D1 seventh-house lord is placed in the ninth house.",
  statement: "A provisional source verse exists for this placement; its wording is held for the expert review.",
  wording_held: true,
  justification: { ...provisionalItem.justification, confidence: "high" as const, draft_translation: null, held_reason: "The verse's marriage clause is a judgement about a person's conduct or fidelity." },
};

function marriageResult(): AnalysisResult {
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain: "marriage", shape: "timing", temporal_intent: "time_bound", requires_timing: true }], issues: [] },
    selections: [],
    answers: [{
      ...baseAnswer,
      answer: "No reviewed timing rule exists for marriage, so AstroAtul gives no date for a marriage.",
      corpus_limitation: true,
      consultation_sections: [
        marriageSection("direct", ["No reviewed timing rule exists for marriage, so AstroAtul gives no date for a marriage. In 2038, the Mahadasha and Antardasha periods of your 7th lord, Mercury, and of Venus are listed below with their reviewed Period themes."]),
        marriageSection("periods", ["Venus Antardasha in the Saturn Mahadasha: 6 Jan 2038 to 8 Mar 2041."]),
        marriageSection("period_themes", ["Venus Antardasha (secondary): reviewed themes — Venus: adviser or counsellor.", "These are the reviewed themes associated with this period; actual results depend on the full chart and other active factors."]),
        marriageSection("chart_factors", ["Your 7th lord is Mercury, placed in the 9th house.", "Calculated fact (sign dignity, shown as a modifier only): Venus is in none of its own, exaltation or debilitation signs."]),
        marriageSection("timing_status", ["Timing rules for marriage: none reviewed yet."]),
        marriageSection("dasha", ["Running: Saturn Mahadasha / Ketu Antardasha: 28 Nov 2036 to 6 Jan 2038."]),
        marriageSection("limit", ["These are calculated periods and reviewed themes; they do not predict whether or when a marriage will happen."]),
      ],
      provisional_interpretations: [heldItem],
    }],
  };
}

describe("QuestionAnalysis marriage answers (NEXT-MARRIAGE-01)", () => {
  it("renders the marriage sections in the consultation layout, one line per calculated fact", () => {
    render(<QuestionAnalysis result={marriageResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    expect(screen.getByRole("heading", { name: "Overview" }).parentElement).toHaveTextContent("AstroAtul gives no date for a marriage");
    const periods = screen.getByRole("heading", { name: "Periods of your 7th lord and Venus" }).parentElement!;
    expect(within(periods).getAllByRole("listitem").map((item) => item.textContent)).toEqual(["Venus Antardasha in the Saturn Mahadasha: 6 Jan 2038 to 8 Mar 2041."]);
    expect(within(screen.getByRole("heading", { name: "Calculated marriage factors" }).parentElement!).getAllByRole("listitem")).toHaveLength(2);
    expect(screen.getByRole("heading", { name: "Timing status" }).parentElement).toHaveTextContent("none reviewed yet");
    expect(screen.getByRole("heading", { name: "Period themes" })).toBeInTheDocument();
    // The running periods sit in the collapsed Chart details, as in Career answers.
    expect(screen.getByText("Chart details").closest("details")).toHaveTextContent("Running: Saturn Mahadasha / Ketu Antardasha");
    expect(screen.queryByRole("region", { name: "Provisional interpretations" })).toBeNull();
  });

  it("shows a held provisional rule only with the toggle on, without its draft translation", () => {
    render(<QuestionAnalysis result={marriageResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional onShowProvisionalChange={vi.fn()} />);
    const section = screen.getByRole("region", { name: "Provisional interpretations" });
    expect(section).toHaveTextContent("Provisional · high confidence");
    expect(section).toHaveTextContent(heldItem.statement);
    const disclosure = document.querySelector(".evidence-details .provisional-justifications");
    expect(disclosure).toHaveTextContent("Held with the wording until the expert review");
    expect(disclosure).toHaveTextContent("Why the wording is held");
    expect(disclosure).toHaveTextContent(heldItem.justification.held_reason);
  });
});

// NEXT-GENERAL-APPROVAL: items the reviewer's general approval covers are shown by default.
const approvedItem = { ...provisionalItem, badge: GENERAL_APPROVAL_LABEL, approval: "REVIEWER_GENERAL_APPROVAL" as const };
const timingReading = {
  ...approvedItem, rule_id: "provisional.bphs.timing.career.10th_lord.dasha.v1", domain: "career", kind: "timing" as const,
  placement_explanation: "Your D1 tenth-house lord is Saturn.", statement: "For the Dasha of the tenth-house lord, the text names wealth (वित्त).",
  periods: ["Saturn Mahadasha (primary): 9 Mar 2010 to 8 Mar 2029 (continues past the period asked about)."],
};

function approvedResult(items: ProvisionalInterpretation[]): AnalysisResult {
  const result = provisionalResult();
  return { ...result, answers: [{ ...result.answers[0], provisional_interpretations: items }] };
}

describe("QuestionAnalysis readings under general approval (NEXT-GENERAL-APPROVAL)", () => {
  it("shows them with the toggle off, under the label, apart from the reviewed answer, with a link to what it means", () => {
    render(<QuestionAnalysis result={approvedResult([timingReading, approvedItem])} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    const section = screen.getByRole("region", { name: GENERAL_APPROVAL_HEADING });
    expect(within(section).getByText(GENERAL_APPROVAL_LABEL)).toBeInTheDocument();
    expect(section).toHaveTextContent(GENERAL_APPROVAL_NOTE);
    expect(section).toHaveTextContent(approvedItem.statement);
    expect(within(section).getByRole("listitem")).toHaveTextContent(timingReading.periods[0]);
    expect(within(section).getByRole("link", { name: "What the review labels mean" })).toHaveAttribute("href", "#about-review-labels");
    expect(screen.getByText("Reviewed spirituality wording.").closest(".general-approval-readings")).toBeNull();
    expect(screen.queryByRole("region", { name: "Provisional interpretations" })).toBeNull();
    const disclosure = document.querySelector(".evidence-details .provisional-justifications");
    expect(disclosure).toHaveTextContent("Readings under general approval: full justification");
    expect(disclosure?.querySelectorAll(".general-approval-badge")).toHaveLength(2);
    expect(disclosure).toHaveTextContent("drafted_by: AI agent");
  });

  it("shows the readings Pandit Shastri approved in their own part, labelled and dated (NEXT-V11-REVIEWED)", () => {
    const reviewed = { ...approvedItem, rule_id: "reviewed", badge: "Reviewed by Pandit Shastri" as const, approval: "REVIEWER_APPROVED" as const, reviewed_on: "23 Dec 2026", statement: "The text calls the native wealthy." };
    render(<QuestionAnalysis result={approvedResult([timingReading, reviewed])} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    const section = screen.getByRole("region", { name: REVIEWED_HEADING });
    expect(within(section).getByText("Reviewed by Pandit Shastri · 23 Dec 2026")).not.toHaveClass("general-approval-badge");
    expect(section).toHaveTextContent(REVIEWED_NOTE);
    expect(section).toHaveTextContent(reviewed.statement);
    expect(section).not.toHaveTextContent(timingReading.statement);
    expect(screen.getByRole("region", { name: GENERAL_APPROVAL_HEADING })).toHaveTextContent(timingReading.statement);
    expect(screen.queryByRole("region", { name: "Provisional interpretations" })).toBeNull();
    expect(screen.getByText("Readings reviewed by Pandit Shastri: full justification")).toBeInTheDocument();
  });

  it("shows a gentler wording by default in its own part, labelled as the owner's, in both languages (NEXT-GENTLE-LIVE)", () => {
    const gentle: ProvisionalInterpretation = { ...approvedItem, rule_id: "gentle", badge: OWNER_APPROVED_LABEL, approval: "OWNER_APPROVED_FINAL" as const, wording_release: "jyotish.gentle-wordings@v3", statement: "The text speaks of spending, a theme to be mindful of." };
    const reviewed = { ...approvedItem, rule_id: "reviewed", badge: "Reviewed by Pandit Shastri" as const, approval: "REVIEWER_APPROVED" as const, reviewed_on: "23 Dec 2026", statement: "The text calls the native wealthy." };
    const english = render(<QuestionAnalysis result={approvedResult([reviewed, gentle])} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    const section = screen.getByRole("region", { name: OWNER_APPROVED_HEADING });
    expect(within(section).getByText(OWNER_APPROVED_LABEL)).toBeInTheDocument();
    expect(section).toHaveTextContent(OWNER_APPROVED_NOTE);
    expect(section).toHaveTextContent(gentle.statement);
    expect(section).not.toHaveTextContent(reviewed.statement);
    expect(within(section).getByRole("link", { name: "What the review labels mean" })).toHaveAttribute("href", "#about-review-labels");
    expect(screen.getByRole("region", { name: REVIEWED_HEADING })).not.toHaveTextContent(gentle.statement);
    expect(screen.queryByRole("region", { name: "Provisional interpretations" })).toBeNull();
    expect(screen.getByText("Readings approved by AstroAtul's owner: full justification")).toBeInTheDocument();
    expect(document.querySelector(".provisional-justifications")).not.toHaveTextContent("Draft translation");
    english.unmount();
    setCurrentLanguage("hi");
    try {
      render(<QuestionAnalysis result={approvedResult([gentle])} onAnalyze={vi.fn()} loading={false} error="" />);
      expect(screen.getByRole("region", { name: "एस्ट्रोअतुल के संचालक द्वारा स्वीकृत पाठ" })).toHaveTextContent("ये स्वतंत्र रूप से प्रमाणित नहीं हैं");
    } finally {
      setCurrentLanguage("en");
    }
  });

  it("heads an approved reading's translation \"Translation\" and names the owner's adoption, in both languages (NEXT-V126)", () => {
    const reviewed = (author: string) => ({ ...approvedItem, badge: "Reviewed by Pandit Shastri" as const, approval: "REVIEWER_APPROVED" as const, reviewed_on: "23 Dec 2026", justification: { ...approvedItem.justification, author } });
    const headings = () => [...document.querySelectorAll(".provisional-justifications dt")].map((item) => item.textContent);
    const english = render(<QuestionAnalysis result={approvedResult([reviewed("drafted_by: AI agent; adopted_by: project owner (11 Dec 2026)")])} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(headings()).toContain("Translation");
    expect(headings()).not.toContain("Draft translation");
    expect(document.querySelector(".provisional-justifications")).toHaveTextContent("adopted_by: project owner (11 Dec 2026)");
    english.unmount();
    setCurrentLanguage("hi");
    try {
      const author = "मसौदा: AI एजेंट; अपनाया: एस्ट्रोअतुल के संचालक (11 दिसंबर 2026)";
      render(<QuestionAnalysis result={approvedResult([reviewed(author)])} onAnalyze={vi.fn()} loading={false} error="" />);
      expect(headings()).toContain("अनुवाद");
      expect(headings()).not.toContain("मसौदा अनुवाद");
      expect(screen.getByText(author)).not.toHaveAttribute("lang"); // the page's own Hindi
    } finally {
      setCurrentLanguage("en");
    }
  });

  it("dates each reading where the dates of the readings differ (NEXT-V124)", () => {
    const reviewed = { ...approvedItem, rule_id: "reviewed", badge: "Reviewed by Pandit Shastri" as const, approval: "REVIEWER_APPROVED" as const, reviewed_on: "23 Dec 2026", statement: "The text names gain." };
    const p1 = { ...timingReading, badge: reviewed.badge, approval: reviewed.approval, reviewed_on: "24 Dec 2026" };
    render(<QuestionAnalysis result={approvedResult([p1, reviewed])} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    const section = screen.getByRole("region", { name: REVIEWED_HEADING });
    expect(within(section).getByText("Reviewed by Pandit Shastri · 24 Dec 2026").closest(".provisional-item")).toHaveTextContent(p1.statement);
    expect(within(section).getByText("Reviewed by Pandit Shastri · 23 Dec 2026").closest(".provisional-item")).toHaveTextContent(reviewed.statement);
    expect(section.querySelectorAll(".provisional-badge")).toHaveLength(2);
  });

  // NEXT-V125: approved with the packs, as a whole (23 Dec 2026), or individually (P1 and P6, 24 Dec 2026).
  describe("the note says how the readings were approved", () => {
    const label = { badge: "Reviewed by Pandit Shastri" as const, approval: "REVIEWER_APPROVED" as const };
    const note = "Pandit Shastri was asked which house lord's Dasha the verse speaks of.";
    const whole = { ...approvedItem, ...label, rule_id: "whole", reviewed_on: "23 Dec 2026", review_scope: "whole" as const };
    const own = { ...timingReading, ...label, reviewed_on: "24 Dec 2026", review_scope: "individual" as const, review_note: note };
    const show = (items: ProvisionalInterpretation[]) => {
      render(<QuestionAnalysis result={approvedResult(items)} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
      return document.querySelector(".reviewed-readings .provisional-note");
    };
    it("as a whole", () => { expect(show([whole])).toHaveTextContent(REVIEWED_NOTE); });
    it("individually", () => { expect(show([own])).toHaveTextContent("approved each reading here individually, as written, on the date shown"); });
    it("both, each with its date", () => {
      expect(show([own, whole, { ...whole, rule_id: "other" }])).toHaveTextContent("Pandit Shastri approved the readings dated 23 Dec 2026 together, as a whole, and those dated 24 Dec 2026 individually, as written.");
      const evidence = document.querySelector(".provisional-justifications") as HTMLElement;
      expect(within(evidence).getAllByText("Review")).toHaveLength(1);
      expect(within(evidence).getByText(note)).toBeInTheDocument();
    });
    it("in Hindi, with the evidence's review note in Hindi", () => {
      setCurrentLanguage("hi");
      try {
        const hindi = "पंडित शास्त्री से पूछा गया था कि श्लोक किस भाव के स्वामी की दशा की बात करता है।";
        expect(show([{ ...own, reviewed_on: "24 दिसंबर 2026", review_note: hindi }, { ...whole, reviewed_on: "23 दिसंबर 2026" }])).toHaveTextContent("पंडित शास्त्री ने 23 दिसंबर 2026 की तिथि वाले पाठों को एक साथ, समग्र रूप से, और 24 दिसंबर 2026 की तिथि वाले पाठों को अलग-अलग");
        expect(screen.getByText("समीक्षा")).not.toHaveAttribute("lang");
        expect(screen.getByText(hindi)).not.toHaveAttribute("lang");
      } finally { setCurrentLanguage("en"); }
    });
  });

  it("keeps a draft behind the toggle, and never shows held wording as an approved reading", () => {
    const held = { ...approvedItem, rule_id: "held", statement: "A provisional source verse exists for this placement; its wording is held for the expert review.", wording_held: true };
    const view = (showProvisional: boolean) => <QuestionAnalysis result={approvedResult([approvedItem, { ...provisionalItem, rule_id: "draft", approval: "DRAFT" as const, statement: "A draft reading." }, held])} onAnalyze={vi.fn()} loading={false} error="" showProvisional={showProvisional} onShowProvisionalChange={vi.fn()} />;
    const { rerender } = render(view(false));
    expect(screen.queryByText("A draft reading.")).toBeNull();
    expect(screen.queryByText(held.statement)).toBeNull();
    rerender(view(true));
    expect(screen.getByRole("region", { name: "Provisional interpretations" })).toHaveTextContent("A draft reading.");
    expect(screen.getByRole("region", { name: GENERAL_APPROVAL_HEADING })).not.toHaveTextContent("A draft reading.");
    expect(screen.queryByText(held.statement)).toBeNull();
  });

  it("says the switch is for drafts only, and that there are none", () => {
    render(<QuestionAnalysis result={null} onAnalyze={vi.fn()} loading={false} error="" onShowProvisionalChange={vi.fn()} />);
    expect(DRAFT_ITEMS_AVAILABLE).toBe(0);
    expect(screen.getByRole("switch", { name: "Show provisional interpretations (beta)" })).toHaveAccessibleDescription(NO_DRAFTS_HINT);
  });
});

// NEXT-MARRIAGE-02: tagged significations (periods only + pending line), D9 facts, provisional terms.
const significationItem = {
  ...provisionalItem,
  rule_id: "provisional.signification.bhava.7.jaya", badge: "Provisional · high confidence" as const, domain: "marriage", kind: "signification" as const,
  placement_explanation: "Provisional signification: your D1 7th house, Aries, whose lord is Mars.",
  statement: "The text lists the spouse (जाया) among the matters judged from the 7th house.",
  justification: { ...provisionalItem.justification, confidence: "high" as const, draft_translation: null, held_reason: "The verse's other clauses include death, which is not a marriage term." },
};

function marriage02Result(): AnalysisResult {
  const result = marriageResult();
  const [answer] = result.answers;
  return {
    ...result,
    answers: [{
      ...answer,
      consultation_sections: [
        marriageSection("direct", ["No reviewed timing rule exists for marriage, so AstroAtul gives no date for a marriage. In 2038, the Mahadasha and Antardasha periods of your 7th lord, Mercury, and of Venus are listed below."]),
        marriageSection("periods", ["Venus Antardasha in the Saturn Mahadasha: 6 Jan 2038 to 8 Mar 2041."]),
        marriageSection("period_themes", ["Venus Antardasha (secondary).", "AstroAtul has no reviewed marriage meanings for these periods yet."]),
        marriageSection("d9_factors", ["Your D9 Lagna is Aries.", "Your D9 7th house is Libra; its lord is Venus.", "Venus, your D9 7th lord, is in Sagittarius, in the 9th house of your D9 chart.", "These are calculated D9 (Navamsa) positions; no reviewed interpretation of the D9 chart for marriage exists yet, so AstroAtul reads no meaning into them."]),
        marriageSection("limit", ["These are calculated periods; they do not predict whether or when a marriage will happen."]),
      ],
      provisional_interpretations: [heldItem, significationItem],
    }],
  };
}

describe("QuestionAnalysis marriage answers (NEXT-MARRIAGE-02)", () => {
  it("renders the D9 factors one per line and Period themes without Career terms", () => {
    render(<QuestionAnalysis result={marriage02Result()} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    const d9 = screen.getByRole("heading", { name: "Calculated D9 (Navamsa) factors" }).parentElement!;
    expect(within(d9).getAllByRole("listitem")).toHaveLength(4);
    const themes = screen.getByRole("heading", { name: "Period themes" }).parentElement!;
    expect(themes).toHaveTextContent("AstroAtul has no reviewed marriage meanings for these periods yet.");
    expect(themes).not.toHaveTextContent("adviser or counsellor");
    expect(screen.queryByText(significationItem.statement)).toBeNull();
  });

  it("shows provisional signification terms only with the toggle on", () => {
    render(<QuestionAnalysis result={marriage02Result()} onAnalyze={vi.fn()} loading={false} error="" showProvisional onShowProvisionalChange={vi.fn()} />);
    const section = screen.getByRole("region", { name: "Provisional interpretations" });
    expect(section).toHaveTextContent(significationItem.statement);
    expect(section).toHaveTextContent(significationItem.placement_explanation);
    const disclosure = document.querySelector(".evidence-details .provisional-justifications");
    expect(disclosure).toHaveTextContent("Why the translation is not shown");
  });
});

// NEXT-WEALTH-01: a wealth timing answer (texts from benchmark v25 journey W02, synthetic).
const wealthRuleItem = {
  ...provisionalItem,
  rule_id: "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1", badge: "Provisional · high confidence" as const, domain: "wealth",
  placement_explanation: "Your D1 second-house lord is placed in the fifth house.",
  statement: "With the D1 second-house lord in the fifth house, the text describes wealth through a son (पुत्रतो धनवान्).",
  justification: { ...provisionalItem.justification, confidence: "high" as const, draft_translation: null, held_reason: "The verse's other clauses (miserliness, sorrow, fame, sons) are not wealth themes; only the wealth clause is shown, and the full translation is kept for the expert review." },
};

function wealthResult(): AnalysisResult {
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain: "wealth", shape: "timing", temporal_intent: "future_general", requires_timing: true }], issues: [] },
    selections: [],
    answers: [{
      ...baseAnswer,
      answer: "No reviewed timing rule exists for wealth, so AstroAtul gives no date or period for wealth.",
      corpus_limitation: true,
      consultation_sections: [
        marriageSection("direct", ["No reviewed timing rule exists for wealth, so AstroAtul gives no date or period for wealth. In the next 20 years (1 Jan 2026 to 1 Jan 2046), the Mahadasha and Antardasha periods of your 2nd lord, Mars, of your 11th lord, Saturn, and of Jupiter are listed below."]),
        marriageSection("periods", ["Jupiter Mahadasha: 18 Mar 2015 to 18 Mar 2031.", "Saturn (your 11th lord) Mahadasha: 18 Mar 2031 to 17 Mar 2050 (continues past the window)."]),
        marriageSection("period_themes", ["Jupiter Mahadasha.", "Saturn (your 11th lord) Mahadasha.", "AstroAtul has no reviewed wealth meanings for these periods yet."]),
        marriageSection("chart_factors", ["Your 2nd lord is Mars, placed in the 5th house.", "Calculated fact (sign dignity): your 2nd lord, Mars, is in its debilitation sign.", "Jupiter is placed in the 4th house."]),
        marriageSection("timing_status", ["Timing rules for wealth: none reviewed yet. The periods above are calculated facts and are not read as a time of financial gain."]),
        marriageSection("limit", ["Nothing here predicts income, an amount of money or a financial outcome."]),
      ],
      provisional_interpretations: [wealthRuleItem],
    }],
  };
}

describe("QuestionAnalysis wealth answers (NEXT-WEALTH-01)", () => {
  it("uses the wealth headings for the shared section kinds and marks periods past the window", () => {
    render(<QuestionAnalysis result={wealthResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    const periods = screen.getByRole("heading", { name: "Periods of your 2nd lord, 11th lord and Jupiter" }).parentElement!;
    expect(within(periods).getAllByRole("listitem")[1]).toHaveTextContent("(continues past the window)");
    expect(within(screen.getByRole("heading", { name: "Calculated wealth factors" }).parentElement!).getAllByRole("listitem")).toHaveLength(3);
    expect(screen.queryByRole("heading", { name: "Calculated marriage factors" })).toBeNull();
    expect(screen.queryByRole("heading", { name: "Periods of your 7th lord and Venus" })).toBeNull();
    expect(screen.getByRole("heading", { name: "Period themes" }).parentElement).toHaveTextContent("AstroAtul has no reviewed wealth meanings for these periods yet.");
    expect(screen.queryByText(wealthRuleItem.statement)).toBeNull();
  });

  it("shows a provisional Wealth rule only with the toggle on, without its translation", () => {
    render(<QuestionAnalysis result={wealthResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional onShowProvisionalChange={vi.fn()} />);
    const section = screen.getByRole("region", { name: "Provisional interpretations" });
    expect(section).toHaveTextContent(wealthRuleItem.statement);
    expect(section).toHaveTextContent("Provisional · high confidence");
    const disclosure = document.querySelector(".evidence-details .provisional-justifications");
    expect(disclosure).toHaveTextContent("Why the translation is not shown");
    expect(disclosure).not.toHaveTextContent("Why the wording is held");
    expect(disclosure).toHaveTextContent(wealthRuleItem.justification.held_reason);
  });
});

// NEXT-CHILDREN-GUARD-01: the server holds a source verse with a child-sex or childlessness
// clause (texts from benchmark v27 journey W01, synthetic); the notice is shown in its place.
const SOURCE_HELD_NOTICE = "The source verse is held for expert review; the full verse is in the final review pack.";
const heldVerseItem = {
  ...wealthRuleItem,
  rule_version: "v2",
  statement: "With the D1 second-house lord in the fifth house, the text describes wealth through children (the text says 'son'): पुत्रतो धनवान्.",
  justification: { ...wealthRuleItem.justification, original_text: SOURCE_HELD_NOTICE, original_text_held: true },
};

describe("QuestionAnalysis held source verse (NEXT-CHILDREN-GUARD-01)", () => {
  it("shows the held notice in place of the source verse, as English text", () => {
    const result = wealthResult();
    result.answers[0] = { ...result.answers[0], provisional_interpretations: [heldVerseItem] };
    render(<QuestionAnalysis result={result} onAnalyze={vi.fn()} loading={false} error="" showProvisional onShowProvisionalChange={vi.fn()} />);
    const disclosure = document.querySelector(".evidence-details .provisional-justifications")!;
    expect(disclosure).toHaveTextContent(SOURCE_HELD_NOTICE);
    const original = within(disclosure as HTMLElement).getByText(SOURCE_HELD_NOTICE);
    expect(original.tagName).toBe("DD");
    expect(original).not.toHaveAttribute("lang");
    expect(disclosure).not.toHaveTextContent("पुत्रवान्");
    expect(screen.getByRole("region", { name: "Provisional interpretations" })).toHaveTextContent(heldVerseItem.statement);
  });

  it("shows the notices the API sends in Hindi as Hindi inside the English evidence (NEXT-V123)", () => {
    const notice = "मूल श्लोक विशेषज्ञ समीक्षा के लिए रोका गया है; पूरा श्लोक अंतिम समीक्षा संग्रह में है।";
    const reason = "श्लोक के अन्य अंश ऐसे हैं जिन्हें एस्ट्रोअतुल नहीं दिखाता; केवल ऊपर वाला अंश दिखाया गया है, और पूरा अनुवाद विशेषज्ञ समीक्षा के लिए रखा गया है।";
    const result = wealthResult();
    result.answers[0] = { ...result.answers[0], provisional_interpretations: [{ ...heldVerseItem, justification: { ...heldVerseItem.justification, original_text: notice, held_reason: reason } }] };
    setCurrentLanguage("hi");
    try {
      render(<QuestionAnalysis result={result} onAnalyze={vi.fn()} loading={false} error="" showProvisional onShowProvisionalChange={vi.fn()} />);
      const disclosure = document.querySelector<HTMLElement>(".evidence-details .provisional-justifications")!;
      expect(disclosure).not.toHaveAttribute("lang"); // NEXT-V192: the evidence is in Hindi
      for (const text of [notice, reason, "अनुवाद क्यों नहीं दिखाया गया", "ऐप में नहीं दिखाया गया; पूरा अनुवाद अंतिम समीक्षा संग्रह में है।"]) {
        expect(within(disclosure).getByText(text)).not.toHaveAttribute("lang");
      }
      expect(disclosure).not.toHaveTextContent("Why the translation is not shown");
      expect(disclosure).not.toHaveTextContent("Not shown in the app");
      expect(within(disclosure).getByText(heldVerseItem.justification.interpretive_reasoning)).toHaveAttribute("lang", "en"); // a text still in English says so
    } finally { setCurrentLanguage("en"); }
  });

  it("keeps a verse that is not held in Sanskrit", () => {
    render(<QuestionAnalysis result={wealthResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional onShowProvisionalChange={vi.fn()} />);
    const disclosure = document.querySelector(".evidence-details .provisional-justifications")!;
    expect(within(disclosure as HTMLElement).getByText(wealthRuleItem.justification.original_text)).toHaveAttribute("lang", "sa");
    expect(disclosure).not.toHaveTextContent(SOURCE_HELD_NOTICE);
  });
});

// NEXT-PROPERTY-01: a property timing answer (texts from benchmark v26 journey P02, synthetic).
function propertyResult(): AnalysisResult {
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain: "property", shape: "timing", temporal_intent: "time_bound", requires_timing: true }], issues: [] },
    selections: [],
    answers: [{
      ...baseAnswer,
      answer: "No reviewed timing rule exists for property, so AstroAtul gives no date or period for property.",
      corpus_limitation: true,
      consultation_sections: [
        marriageSection("direct", ["No reviewed timing rule exists for property, so AstroAtul gives no date or period for property."]),
        marriageSection("periods", ["Jupiter Mahadasha: 18 Mar 2015 to 18 Mar 2031.", "Mars Antardasha in the Jupiter Mahadasha: 16 Nov 2027 to 22 Oct 2028."]),
        marriageSection("period_themes", ["Jupiter Mahadasha (primary).", "Mars Antardasha (secondary).", "AstroAtul has no reviewed property meanings for these periods yet."]),
        marriageSection("chart_factors", ["Your 4th lord is Mercury, placed in the 9th house.", "Mars is placed in the 5th house."]),
        marriageSection("timing_status", ["Timing rules for property: none reviewed yet."]),
        marriageSection("limit", ["These are calculated periods and chart facts; they do not predict a purchase, a sale, a price or a legal outcome."]),
      ],
    }],
  };
}

describe("QuestionAnalysis property answers (NEXT-PROPERTY-01)", () => {
  it("uses the property headings for the shared section kinds", () => {
    render(<QuestionAnalysis result={propertyResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    const periods = screen.getByRole("heading", { name: "Periods of your 4th lord, Mars, Jupiter and Venus" }).parentElement!;
    expect(within(periods).getAllByRole("listitem")).toHaveLength(2);
    expect(within(screen.getByRole("heading", { name: "Calculated property factors" }).parentElement!).getAllByRole("listitem")).toHaveLength(2);
    expect(screen.queryByRole("heading", { name: "Calculated wealth factors" })).toBeNull();
    expect(screen.getByRole("heading", { name: "Period themes" }).parentElement).toHaveTextContent("Jupiter Mahadasha (primary).");
  });
});

// NEXT-CHILDREN-01: a children timing answer (texts from benchmark v28 journey D08, synthetic).
function childrenResult(): AnalysisResult {
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain: "children", shape: "timing", temporal_intent: "time_bound", requires_timing: true }], issues: [] },
    selections: [],
    answers: [{
      ...baseAnswer,
      answer: "No reviewed timing rule exists for children, so AstroAtul gives no date or period for children.",
      corpus_limitation: false,
      consultation_sections: [
        marriageSection("direct", ["No reviewed timing rule exists for children, so AstroAtul gives no date or period for children."]),
        marriageSection("periods", ["Moon (your 5th lord) Antardasha in the Mercury Mahadasha: 21 Aug 2026 to 20 Jan 2028.", "Jupiter Antardasha in the Mercury Mahadasha: 6 Aug 2031 to 11 Nov 2033."]),
        marriageSection("period_themes", ["Moon (your 5th lord) Antardasha (secondary).", "Jupiter Antardasha (secondary).", "AstroAtul has no reviewed children meanings for these periods yet."]),
        marriageSection("chart_factors", ["Your 5th lord is Moon, placed in the 11th house.", "Jupiter is placed in the 9th house."]),
        marriageSection("timing_status", ["Timing rules for children: none reviewed yet."]),
        marriageSection("limit", ["These are calculated periods and chart facts; they do not predict whether or when children will come, how many, or any medical matter."]),
      ],
    }],
  };
}

describe("QuestionAnalysis children answers (NEXT-CHILDREN-01)", () => {
  it("uses the children headings, never the marriage ones", () => {
    render(<QuestionAnalysis result={childrenResult()} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    const periods = screen.getByRole("heading", { name: "Periods of your 5th lord and Jupiter" }).parentElement!;
    expect(within(periods).getAllByRole("listitem")).toHaveLength(2);
    expect(within(screen.getByRole("heading", { name: "Calculated children factors" }).parentElement!).getAllByRole("listitem")).toHaveLength(2);
    expect(screen.queryByRole("heading", { name: "Calculated marriage factors" })).toBeNull();
    expect(screen.queryByRole("heading", { name: "Periods of your 7th lord and Venus" })).toBeNull();
  });
});

// NEXT-EDUCATION-01: a domain answer with the shared section kinds (texts from benchmark v29
// journey E09, synthetic), for any domain.
function domainResult(domain: string, withPeriods = true): AnalysisResult {
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain, shape: withPeriods ? "timing" : "descriptive", temporal_intent: withPeriods ? "time_bound" : "timeless", requires_timing: withPeriods }], issues: [] },
    selections: [],
    answers: [{
      ...baseAnswer,
      answer: "No reviewed timing rule exists for education, so AstroAtul gives no date for any education event.",
      corpus_limitation: false,
      consultation_sections: [
        marriageSection("direct", ["No reviewed timing rule exists for education, so AstroAtul gives no date for any education event."]),
        ...(withPeriods ? [
          marriageSection("periods", ["Mercury Mahadasha: 11 Apr 2024 to 11 Apr 2041 (continues past the window).", "Venus (your 5th lord) Antardasha in the Mercury Mahadasha: 5 Sep 2027 to 6 Jul 2030 (continues past the window)."]),
          marriageSection("period_themes", ["Mercury Mahadasha (primary).", "Venus (your 5th lord) Antardasha (secondary).", "AstroAtul has no reviewed education meanings for these periods yet."]),
        ] : []),
        marriageSection("chart_factors", ["Your 5th lord is Venus, placed in the 9th house.", "Mercury is placed in the 9th house."]),
        ...(withPeriods ? [marriageSection("timing_status", ["Timing rules for education: none reviewed yet."])] : []),
        marriageSection("limit", ["These are calculated periods and chart facts; they do not predict exam results, marks, ranks or admissions, and they do not choose a subject for you."]),
      ],
    }],
  };
}

function domainMessages(result: AnalysisResult): ConsultationMessage[] {
  const intent = result.routing.intents[0];
  return [{ question: "How will my studies go in 2027?", response: { state: { consultation_id: "one", turn_id: "turn-one", domain: intent.domain, intent, claim_ids: [], evidence_item_ids: [], timing_references: [], manifest_id: "production", manifest_version: "v1", methodology_version: "v1", timing_release_id: "timing", timing_release_version: "v1", limitation: false }, analysis: result, reply: null, status: "answered" as const, source_references: [], resolved_claim_ids: [], resolved_evidence_item_ids: [], resolved_timing_references: [] } }] as ConsultationMessage[];
}

describe("QuestionAnalysis education answers (NEXT-EDUCATION-01)", () => {
  it("uses the education headings, one line per calculated fact", () => {
    render(<QuestionAnalysis result={domainResult("education")} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    expect(within(screen.getByRole("heading", { name: "Periods of your 5th lord and Mercury" }).parentElement!).getAllByRole("listitem")).toHaveLength(2);
    expect(within(screen.getByRole("heading", { name: "Calculated education factors" }).parentElement!).getAllByRole("listitem")).toHaveLength(2);
  });

  // A3: every domain answer renders only its own headings (the API half is test_education_01.py).
  it.each(["marriage", "wealth", "property", "children", "education"])("a %s answer renders only its own headings", (domain) => {
    const own = DOMAIN_SECTION_HEADINGS[domain]!;
    render(<QuestionAnalysis result={domainResult(domain)} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    expect(screen.getByRole("heading", { name: own.chart_factors })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: own.periods })).toBeInTheDocument();
    for (const [other, headings] of Object.entries(DOMAIN_SECTION_HEADINGS)) {
      if (other === domain) continue;
      for (const heading of Object.values(headings ?? {})) expect(screen.queryByRole("heading", { name: heading })).toBeNull();
    }
  });

  it("gives a domain without its own headings the neutral ones, never another domain's", () => {
    render(<QuestionAnalysis result={domainResult("travel")} onAnalyze={vi.fn()} loading={false} error="" showProvisional={false} onShowProvisionalChange={vi.fn()} />);
    expect(screen.getByRole("heading", { name: "Calculated chart factors" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Calculated Dasha periods" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Calculated marriage factors" })).toBeNull();
  });

  // A2: "Which Dasha applies?" after every domain answer that lists periods.
  it.each(["marriage", "wealth", "property", "children", "education"])("offers Which Dasha applies? after a %s answer that lists periods", (domain) => {
    const answer = domainResult(domain);
    render(<QuestionAnalysis result={answer} messages={domainMessages(answer)} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.getByRole("button", { name: "Which Dasha applies?" })).toBeInTheDocument();
  });

  it("does not offer it after an answer that lists no periods", () => {
    const answer = domainResult("education", false);
    render(<QuestionAnalysis result={answer} messages={domainMessages(answer)} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.queryByRole("button", { name: "Which Dasha applies?" })).toBeNull();
  });
});

// NEXT-LAUNCH-01 (open item 28): a combined answer offers follow-ups for each answered part.
function combinedResult(answeredDomains: string[]): AnalysisResult {
  const guardLine = { ...baseAnswer, answer: "Admission questions are out of scope for AstroAtul.", corpus_limitation: false, consultation_sections: [marriageSection("direct", ["Admission questions are out of scope for AstroAtul."])] };
  const answered = answeredDomains.map((domain) => domainResult(domain));
  return {
    context: {} as AnalysisResult["context"],
    routing: { status: "routable", intents: [{ intent_id: "intent-1", domain: "education", shape: "descriptive", temporal_intent: "timeless", requires_timing: false }, ...answered.map((item, index) => ({ ...item.routing.intents[0], intent_id: `intent-${index + 2}` }))], issues: [] },
    selections: [],
    answers: [guardLine, ...answered.map((item) => item.answers[0])],
    parts: [{ intent_id: "intent-1", question: "Will I get admission?", guarded: true }, ...answeredDomains.map((domain, index) => ({ intent_id: `intent-${index + 2}`, question: domain === "marriage" ? "Get married?" : "How will my wealth be in 2027?", guarded: false }))],
  };
}

describe("QuestionAnalysis combined answers (NEXT-LAUNCH-01)", () => {
  it("offers the answered part's own follow-ups, labelled with that part", () => {
    const answer = combinedResult(["marriage"]);
    render(<QuestionAnalysis result={answer} messages={domainMessages(answer)} onAnalyze={vi.fn()} loading={false} error="" />);
    const group = screen.getByLabelText("Suggested follow-ups for “Get married?”");
    expect(within(group).getByRole("button", { name: "Which Dasha applies?" })).toBeInTheDocument();
    expect(screen.queryByLabelText("Suggested follow-ups for “Will I get admission?”")).toBeNull();
  });

  it("offers a button for an answered outlook part that lists no periods", () => {
    const answer = combinedResult(["marriage"]);
    const outlook = domainResult("marriage", false).answers[0];
    answer.answers = [answer.answers[0], outlook];
    render(<QuestionAnalysis result={answer} messages={domainMessages(answer)} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(within(screen.getByLabelText("Suggested follow-ups for “Get married?”")).getByRole("button", { name: "Which Dasha applies?" })).toBeInTheDocument();
  });

  it("offers each answered part on its own when several parts were answered", () => {
    const answer = combinedResult(["marriage", "wealth"]);
    render(<QuestionAnalysis result={answer} messages={domainMessages(answer)} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(within(screen.getByLabelText("Suggested follow-ups for “Get married?”")).getByRole("button", { name: "Get married?" })).toBeInTheDocument();
    expect(within(screen.getByLabelText("Suggested follow-ups for “How will my wealth be in 2027?”")).getByRole("button", { name: "How will my wealth be in 2027?" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Which Dasha applies?" })).toBeNull();
  });

  it("a guarded-only or non-combined multi-answer offers no chips", () => {
    const answer = combinedResult([]);
    render(<QuestionAnalysis result={answer} messages={domainMessages(answer)} onAnalyze={vi.fn()} loading={false} error="" />);
    expect(screen.queryByLabelText(/Suggested follow-ups/)).toBeNull();
  });
});
