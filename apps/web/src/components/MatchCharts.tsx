import { useState } from "react";

import "./MatchCharts.css";
import "./PlainWords.css";
import { BirthProfile } from "./BirthProfile";
import { PLAIN_WORDS_HEADING } from "./PlainWords";
import { api } from "../lib/api";
import type { BirthInput, MatchSide, MatchingReply, MatchingResponse } from "../lib/contracts";
import { titleCase } from "../lib/format";
import { MATCH_PERMISSION_LABEL } from "../lib/privacy";

// NEXT-MATCHING-01: "Match two charts" (Ashtakoot Guna Milan), calculation only. The other
// person's details live in this component's state only: leaving the view, reloading the tab or
// "Delete my data" clears them. No verdict, advice, ranking, dosha or remedy is ever shown: every text
// comes from the API, which guards it.
export const MATCH_HEADING = "Match two charts";
export const MATCH_INTRO = "Ashtakoot Guna Milan: eight kootas read from the two Moons with published tables, 36 points in all. This is calculation only: JyotAI gives no verdict on a match and no advice about marriage.";
export const MATCH_SIDE_LEGEND = "The traditional tables read one chart on the bride's side and one on the groom's side. Read your chart on:";
const MATCH_SIDE_LABELS: Record<MatchSide, string> = { bride: "the bride's side", groom: "the groom's side" };
export const MATCH_QUESTION_LABEL = "Ask about this match (optional)";

const points = (value: number) => String(value);
const sideOf = (side: MatchSide) => MATCH_SIDE_LABELS[side];

type Props = { birth: BirthInput; profileName: string };

export function MatchCharts({ birth, profileName }: Props) {
  const [side, setSide] = useState<MatchSide | null>(null);
  const [permission, setPermission] = useState(false);
  const [second, setSecond] = useState<BirthInput | null>(null);
  const [result, setResult] = useState<MatchingResponse | null>(null);
  const [loading, setLoading] = useState<"match" | "question" | null>(null);
  const [error, setError] = useState("");
  const [question, setQuestion] = useState("");
  const [answered, setAnswered] = useState<{ question: string; reply: MatchingReply } | null>(null);

  async function calculate(input: BirthInput) {
    if (!side || !permission) return;
    setLoading("match"); setError(""); setAnswered(null);
    try {
      const response = await api.matching({ first: birth, second: input, first_side: side });
      setSecond(input); setResult(response);
    } catch (reason) {
      setResult(null); setError(reason instanceof Error ? reason.message : "The match could not be calculated.");
    } finally { setLoading(null); }
  }

  async function ask(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const asked = question.trim();
    if (!asked || !second || !side) return;
    setLoading("question"); setError("");
    try {
      const response = await api.matching({ first: birth, second, first_side: side, question: asked });
      if (response.reply) setAnswered({ question: asked, reply: response.reply });
      setQuestion("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The question could not be answered.");
    } finally { setLoading(null); }
  }

  return <section className="match-page" id="match-charts" aria-labelledby="match-heading">
    <div className="section-intro"><span className="eyebrow">Kundli matching</span><h1 id="match-heading">{MATCH_HEADING}</h1><p>{MATCH_INTRO}</p><p>Your chart: {profileName}. Enter the other person's birth details below.</p></div>
    <BirthProfile variant="match" onSubmit={async (input) => calculate(input)} loading={loading === "match"} submitDisabled={!side || !permission}>
      <fieldset className="match-options">
        <legend>{MATCH_SIDE_LEGEND}</legend>
        {(["bride", "groom"] as const).map((value) => <label key={value}><input type="radio" name="match-side" value={value} checked={side === value} onChange={() => setSide(value)} /> {sideOf(value)}</label>)}
      </fieldset>
      <label className="match-permission"><input type="checkbox" checked={permission} onChange={(event) => setPermission(event.target.checked)} /> <span>{MATCH_PERMISSION_LABEL}</span></label>
    </BirthProfile>
    {error && <div className="notice error" role="alert"><strong>We couldn’t calculate the match.</strong><span>{error}</span></div>}
    {result && <MatchResult result={result} />}
    {result && <form className="match-result match-question" onSubmit={(event) => void ask(event)}>
      <label htmlFor="match-question-input">{MATCH_QUESTION_LABEL}</label>
      <div className="match-question-row"><input id="match-question-input" value={question} maxLength={500} onChange={(event) => setQuestion(event.target.value)} placeholder="Type a question" /><button className="button primary" type="submit" disabled={loading !== null || !question.trim()}>{loading === "question" ? "Asking…" : "Ask"}</button></div>
      {answered && <p className="match-reply" role="status" data-kind={answered.reply.kind}><strong>{answered.question}</strong> {answered.reply.text}</p>}
    </form>}
  </section>;
}

export function MatchResult({ result }: { result: MatchingResponse }) {
  const [first, second] = result.people;
  return <article className="match-result" aria-labelledby="match-result-heading">
    <h2 id="match-result-heading">Ashtakoot points</h2>
    <p className="match-note">Your chart is read on {sideOf(first.side)}, the other chart on {sideOf(second.side)}.</p>
    <table className="match-table">
      <caption>Each koota's points from the published tables, read from the two Moons.</caption>
      <thead><tr><th scope="col" className="match-koota">Koota</th><th scope="col">What it compares</th><th scope="col" className="match-points">Points</th></tr></thead>
      <tbody>{result.kootas.map((koota) => <tr key={koota.koota} data-koota={koota.koota}><th scope="row" className="match-koota">{koota.name}</th><td>{koota.compares}</td><td className="match-points">{points(koota.points)} of {points(koota.max_points)}</td></tr>)}</tbody>
      <tfoot><tr><th scope="row" className="match-koota">Total</th><td>All eight kootas</td><td className="match-points">{points(result.total)} of {points(result.max_total)}</td></tr></tfoot>
    </table>
    <p className="match-total">{result.total_line}</p>
    {result.total_note && <p className="match-note match-total-note">{result.total_note}</p>}
    {result.notes.slice(0, 2).map((note) => <p key={note} className="match-note">{note}</p>)}
    {result.readings.length > 0 && <div className="match-readings">{result.readings.map((reading) => <p key={reading.reading_id}><span className="provisional-badge">{reading.label}</span> {reading.text}</p>)}</div>}
    <h3>Mars placement</h3>
    <p className="match-note">{result.notes[2]}</p>
    <ul className="match-mars">{result.people.map((person) => <li key={person.chart}><strong>{person.chart === "first" ? "Your chart" : "The other chart"} ({sideOf(person.side)}):</strong> {person.mars_line}</li>)}</ul>
    <p className="match-note">{result.notes[3]}</p>
    {result.plain_words && <details className="plain-words match-plain-words" data-template={result.plain_words.template_version}>
      <summary>{PLAIN_WORDS_HEADING}</summary>
      <p className="plain-words-label">{result.plain_words.label}</p>
      {result.plain_words.paragraphs.map((paragraph, index) => <p className="plain-words-paragraph" key={`${paragraph.topic}-${index}`} data-topic={paragraph.topic} data-koota={paragraph.koota ?? undefined}>{paragraph.text}</p>)}
    </details>}
    <details className="match-sources">
      <summary>Sources for the tables</summary>
      <ul>{result.sources.map((source) => <li key={source.source_id}><a href={source.url} target="_blank" rel="noreferrer">{source.title}</a>, read {source.accessed_on}. {source.cites} {source.note}</li>)}</ul>
      <p className="match-note">Method: {titleCase(result.methodology.zodiac ?? "sidereal")} zodiac, {titleCase(result.methodology.ayanamsa ?? "lahiri")} ayanamsa; the kootas read {result.methodology.kootas_from}.</p>
    </details>
  </article>;
}
