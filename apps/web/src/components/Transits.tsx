import { InShort } from "./InShort";
import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import "./Transits.css";
import { api } from "../lib/api";
import type { BirthInput, TransitShown, TransitsResponse } from "../lib/contracts";
import { GlyphTile } from "./AstroGlyph";
import { PLAIN_WORDS_HEADING } from "./PlainWords";
import { LabelledText, PendingNote, Readings } from "./Reading";
import { ordinalLabel, planetName, signName, t } from "../lib/i18n";

// NEXT-TRANSITS-01: "Transits now" (owner's brief, 2026-12-20). The texts come from the API (fixed
// texts, DRAFT for the owner: docs/review/plain-words-review.md, Part F); only the headings, the
// date field and the labels below are the web's. Calculated facts only: no verdict;
// Saturn's and Jupiter's readings carry their review label. The walkthrough has its own classes, so the answer's
// "In plain words" panel (.plain-words) stays the only one a selector finds.
export const TRANSITS_HEADING = "Transits now";
export const TRANSITS_UNAVAILABLE = "The transits are temporarily unavailable.";
const EARLIEST = "1900-01-02";
const LATEST = "2100-12-30";

const ordinal = ordinalLabel;

function isTransits(value: unknown): value is TransitsResponse {
  return typeof value === "object" && value !== null && Array.isArray((value as TransitsResponse).highlighted) && Array.isArray((value as TransitsResponse).planets);
}

function TransitCard({ item, highlighted }: { item: TransitShown; highlighted: boolean }) {
  return <li className={`transit-now${highlighted ? " transit-now-highlighted" : ""}`} data-body={item.body} data-sign={item.sign}>
    <div className="transit-now-head"><GlyphTile as="i" kind="planet" name={item.body} /><strong>{planetName(item.body)}</strong><span>{signName(item.sign)} {item.degree_in_sign_dms}{item.retrograde && item.body !== "rahu" && item.body !== "ketu" ? " ℞" : ""}</span></div>
    {item.moon_line && <p className="transit-now-moon-line">{item.moon_line}</p>}
    <p className="transit-now-line">{item.line}</p>
    <p className="transit-now-facts"><span className="transit-now-label">{t("From your Lagna:")}</span> {ordinal(item.house_from_lagna)} · <span className="transit-now-label">{t("From your Moon:")}</span> {ordinal(item.house_from_moon)} · <span className="transit-now-label">{t("Entered:")}</span> <time dateTime={item.entered_at_utc}>{item.entered_on}</time> · <span className="transit-now-label">{t("Leaves:")}</span> <time dateTime={item.leaves_at_utc}>{item.leaves_on}</time></p>
  </li>;
}

/** The transits of one response: Saturn and Jupiter first, then the other planets; the notes;
 * the readings, each with its label; the walkthrough when the API sent one. */
export function TransitsList({ result }: { result: TransitsResponse }) {
  return <div className="transits" data-response={result.response_version} data-date={result.requested_date ?? "today"}>
    <PendingNote response={result} />
    <InShort sentences={result.in_short} section="transits" />
    <p className="transits-lead">{result.lead}</p>
    <h3 className="transits-group">{t("Saturn and Jupiter")}</h3>
    <ul className="transits-list">{result.highlighted.map((item) => <TransitCard key={item.body} item={item} highlighted />)}</ul>
    <h3 className="transits-group">{t("The other planets")}</h3>
    <ul className="transits-list">{result.planets.map((item) => <TransitCard key={item.body} item={item} highlighted={false} />)}</ul>
    {result.notes.map((note) => <p key={note} className="transits-note">{note}</p>)}
    <Readings readings={result.readings} className="transits-readings" />
    {result.plain_words && <details className="transits-plain-words" data-template={result.plain_words.template_version}>
      <summary>{t(PLAIN_WORDS_HEADING)}</summary>
      <p className="transits-plain-words-label">{result.plain_words.label}</p>
      {result.plain_words.paragraphs.map((paragraph, index) => <p className="transits-plain-words-paragraph" key={`${paragraph.topic}-${index}`} data-topic={paragraph.topic}>{paragraph.heading && <strong className="transit-walkthrough-heading">{paragraph.heading}. </strong>}<LabelledText label={paragraph.label} text={paragraph.text} reviewedOn={paragraph.reviewed_on} /></p>)}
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
      else setError(t(TRANSITS_UNAVAILABLE));
    }).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : t(TRANSITS_UNAVAILABLE));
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
    <div className="workspace-title"><span className="eyebrow">{t("Calculated facts")}</span><h2 id="transits-heading">{t(TRANSITS_HEADING)}</h2></div>
    <form className="transits-date" onSubmit={submit}>
      <label htmlFor="transits-date-input">{t("Date")}</label>
      <input id="transits-date-input" type="date" min={EARLIEST} max={LATEST} value={date} onChange={(event) => setDate(event.target.value)} />
      <button type="submit" className="button primary">{t("Show transits")}</button>
      <button type="button" className="button transits-today" onClick={today} disabled={!shown && !date}>{t("Today")}</button>
    </form>
    {error && <p className="section-status" role="status">{error}</p>}
    {!error && !result && <p className="section-status">{t("Calculating the transits…")}</p>}
    {result && <TransitsList result={result} />}
  </section>;
}
