import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import "./Transits.css";
import { api } from "../lib/api";
import type { BirthInput, TransitShown, TransitsResponse } from "../lib/contracts";
import { GlyphTile } from "./AstroGlyph";
import { PLAIN_WORDS_HEADING } from "./PlainWords";

// NEXT-TRANSITS-01: "Transits now" (owner's brief, 2026-12-20). The texts come from the API (fixed
// texts, DRAFT for the owner: docs/review/plain-words-review.md, Part F); only the headings, the
// date field and the labels below are the web's. Calculated facts only: no verdict, no reading
// until the expert reviewer approves one. The walkthrough has its own classes, so the answer's
// "In plain words" panel (.plain-words) stays the only one a selector finds.
export const TRANSITS_HEADING = "Transits now";
export const TRANSITS_UNAVAILABLE = "The transits are temporarily unavailable.";
const EARLIEST = "1900-01-02";
const LATEST = "2100-12-30";

function ordinal(value: number): string {
  if (value % 100 >= 11 && value % 100 <= 13) return `${value}th`;
  return `${value}${({ 1: "st", 2: "nd", 3: "rd" } as Record<number, string>)[value % 10] ?? "th"}`;
}

function isTransits(value: unknown): value is TransitsResponse {
  return typeof value === "object" && value !== null && Array.isArray((value as TransitsResponse).highlighted) && Array.isArray((value as TransitsResponse).planets);
}

function TransitCard({ item, highlighted }: { item: TransitShown; highlighted: boolean }) {
  return <li className={`transit-now${highlighted ? " transit-now-highlighted" : ""}`} data-body={item.body} data-sign={item.sign}>
    <div className="transit-now-head"><GlyphTile as="i" kind="planet" name={item.body} /><strong>{item.name}</strong><span>{item.sign} {item.degree_in_sign_dms}{item.retrograde && item.body !== "rahu" && item.body !== "ketu" ? " ℞" : ""}</span></div>
    {item.moon_line && <p className="transit-now-moon-line">{item.moon_line}</p>}
    <p className="transit-now-line">{item.line}</p>
    <p className="transit-now-facts"><span className="transit-now-label">From your Lagna:</span> {ordinal(item.house_from_lagna)} · <span className="transit-now-label">From your Moon:</span> {ordinal(item.house_from_moon)} · <span className="transit-now-label">Entered:</span> <time dateTime={item.entered_at_utc}>{item.entered_on}</time> · <span className="transit-now-label">Leaves:</span> <time dateTime={item.leaves_at_utc}>{item.leaves_on}</time></p>
  </li>;
}

/** The transits of one response: Saturn and Jupiter first, then the other planets; the notes;
 * readings the expert reviewer approved (none yet); the walkthrough when the API sent one. */
export function TransitsList({ result }: { result: TransitsResponse }) {
  return <div className="transits" data-response={result.response_version} data-date={result.requested_date ?? "today"}>
    <p className="transits-lead">{result.lead}</p>
    <h3 className="transits-group">Saturn and Jupiter</h3>
    <ul className="transits-list">{result.highlighted.map((item) => <TransitCard key={item.body} item={item} highlighted />)}</ul>
    <h3 className="transits-group">The other planets</h3>
    <ul className="transits-list">{result.planets.map((item) => <TransitCard key={item.body} item={item} highlighted={false} />)}</ul>
    {result.notes.map((note) => <p key={note} className="transits-note">{note}</p>)}
    {result.readings.length > 0 && <div className="transits-readings">{result.readings.map((reading) => <p key={reading.reading_id}><span className="provisional-badge">{reading.label}</span> {reading.text}</p>)}</div>}
    {result.plain_words && <details className="transits-plain-words" data-template={result.plain_words.template_version}>
      <summary>{PLAIN_WORDS_HEADING}</summary>
      <p className="transits-plain-words-label">{result.plain_words.label}</p>
      {result.plain_words.paragraphs.map((paragraph, index) => <p className="transits-plain-words-paragraph" key={`${paragraph.topic}-${index}`} data-topic={paragraph.topic}>{paragraph.heading && <strong className="transit-walkthrough-heading">{paragraph.heading}. </strong>}{paragraph.text}</p>)}
    </details>}
  </div>;
}

/** The chart page's section: today's transits, or a chosen date's. */
export function TransitsSection({ birth }: { birth: BirthInput }) {
  const [date, setDate] = useState("");
  const [shown, setShown] = useState<string | undefined>(undefined);
  const [result, setResult] = useState<TransitsResponse | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setResult(null);
    setError("");
    api.transits(birth, shown).then((response) => {
      if (!active) return;
      if (isTransits(response)) setResult(response);
      else setError(TRANSITS_UNAVAILABLE);
    }).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : TRANSITS_UNAVAILABLE);
    });
    return () => { active = false; };
  }, [birth, shown]);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setShown(date || undefined);
  }
  function today() {
    setDate("");
    setShown(undefined);
  }
  return <section className="transits-section" id="transits-now" aria-labelledby="transits-heading">
    <div className="workspace-title"><span className="eyebrow">Calculated facts</span><h2 id="transits-heading">{TRANSITS_HEADING}</h2></div>
    <form className="transits-date" onSubmit={submit}>
      <label htmlFor="transits-date-input">Date</label>
      <input id="transits-date-input" type="date" min={EARLIEST} max={LATEST} value={date} onChange={(event) => setDate(event.target.value)} />
      <button type="submit" className="button primary">Show transits</button>
      <button type="button" className="button transits-today" onClick={today} disabled={!shown && !date}>Today</button>
    </form>
    {error && <p className="section-status" role="status">{error}</p>}
    {!error && !result && <p className="section-status">Calculating the transits…</p>}
    {result && <TransitsList result={result} />}
  </section>;
}
