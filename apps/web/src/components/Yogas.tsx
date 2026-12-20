import { useEffect, useState } from "react";

import "./Yogas.css";
import { api } from "../lib/api";
import type { BirthInput, YogasResponse } from "../lib/contracts";
import { titleCase } from "../lib/format";
import { PLAIN_WORDS_HEADING } from "./PlainWords";

// NEXT-YOGAS-01: "Yogas in your chart" (owner's brief, 2026-12-14). The texts come from the API
// (fixed texts, DRAFT for the owner: docs/review/plain-words-review.md, Part E); only the headings
// below are the web's. The walkthrough has its own classes (styled as "In plain words"), so the
// answer's own panel (.plain-words) stays the only one a selector finds.
export const YOGAS_HEADING = "Yogas in your chart";
export const YOGAS_SOURCES_HEADING = "Sources for the conditions";

function ordinal(value: number): string {
  if (value % 100 >= 11 && value % 100 <= 13) return `${value}th`;
  return `${value}${({ 1: "st", 2: "nd", 3: "rd" } as Record<number, string>)[value % 10] ?? "th"}`;
}

function isYogas(value: unknown): value is YogasResponse {
  return typeof value === "object" && value !== null && Array.isArray((value as YogasResponse).yogas) && Array.isArray((value as YogasResponse).notes);
}

/** The yogas of one response: each with its condition, how the chart meets it, the planets and
 * houses involved and its source; the notes; readings the expert reviewer approved (none yet);
 * the "In plain words" walkthrough when the API sent one; the sources. No verdict, no ranking. */
export function YogasList({ result, headingLevel = 3 }: { result: YogasResponse; headingLevel?: 3 | 4 }) {
  const Item = headingLevel === 3 ? "h3" : "h4";
  const sources = new Map(result.sources.map((source) => [source.source_id, source]));
  return <div className="yogas" data-response={result.response_version}>
    <p className="yogas-lead">{result.lead}</p>
    {result.yogas.length > 0 && <ul className="yogas-list">{result.yogas.map((yoga) => <li key={yoga.yoga_id} className="yoga-item" data-yoga={yoga.yoga_id} data-family={yoga.family}>
      <Item className="yoga-name">{yoga.name}{yoga.family_name !== yoga.name && <span className="yoga-family"> · {yoga.family_name}</span>}</Item>
      <p className="yoga-condition"><span className="yoga-label">Condition:</span> {yoga.condition}</p>
      <p className="yoga-met"><span className="yoga-label">In your chart:</span> {yoga.met}</p>
      <p className="yoga-involved"><span className="yoga-label">Planets:</span> {yoga.planets.map(titleCase).join(", ")} · <span className="yoga-label">Houses:</span> {yoga.houses.map(ordinal).join(", ")}</p>
      <p className="yoga-source"><span className="yoga-label">Source:</span> {yoga.source_ids.length ? yoga.source_ids.map((id) => sources.get(id)?.cite ?? id).join("; ") : yoga.source_note}</p>
    </li>)}</ul>}
    {result.notes.map((note) => <p key={note} className="yogas-note">{note}</p>)}
    {result.readings.length > 0 && <div className="yogas-readings">{result.readings.map((reading) => <p key={reading.reading_id}><span className="provisional-badge">{reading.label}</span> {reading.text}</p>)}</div>}
    {result.plain_words && <details className="yogas-plain-words" data-template={result.plain_words.template_version}>
      <summary>{PLAIN_WORDS_HEADING}</summary>
      <p className="yogas-plain-words-label">{result.plain_words.label}</p>
      {result.plain_words.paragraphs.map((paragraph, index) => <p className="yogas-plain-words-paragraph" key={`${paragraph.topic}-${index}`} data-topic={paragraph.topic} data-yoga={paragraph.yoga_id ?? undefined}>{paragraph.heading && <strong className="yoga-walkthrough-heading">{paragraph.heading}. </strong>}{paragraph.text}</p>)}
    </details>}
    {result.sources.length > 0 && <details className="yogas-sources">
      <summary>{YOGAS_SOURCES_HEADING}</summary>
      <ul>{result.sources.map((source) => <li key={source.source_id}><strong>{source.work}</strong>, {source.locator}{source.url && <> (<a href={source.url} target="_blank" rel="noreferrer">link</a>)</>}: <q lang={/[ऀ-ॿ]/.test(source.quote) ? "sa" : "en"}>{source.quote}</q>{source.note && <> {source.note}</>}</li>)}</ul>
    </details>}
  </div>;
}

/** The chart page's section: fetched once per profile. */
export function YogasSection({ birth }: { birth: BirthInput }) {
  const [result, setResult] = useState<YogasResponse | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setResult(null);
    setError("");
    api.yogas(birth).then((response) => {
      if (!active) return;
      if (isYogas(response)) setResult(response);
      else setError("The yogas are temporarily unavailable.");
    }).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : "The yogas are temporarily unavailable.");
    });
    return () => { active = false; };
  }, [birth]);
  return <section className="yogas-section" id="yogas" aria-labelledby="yogas-heading">
    <div className="workspace-title"><span className="eyebrow">Calculated facts</span><h2 id="yogas-heading">{YOGAS_HEADING}</h2></div>
    {error && <p className="section-status" role="status">{error}</p>}
    {!error && !result && <p className="section-status">Checking the yogas in your chart…</p>}
    {result && <YogasList result={result} />}
  </section>;
}

/** Beside a Career or Wealth answer: that domain's yogas, when one is met. */
export function YogasInAnswer({ result }: { result?: YogasResponse | null }) {
  if (!result || !isYogas(result) || !result.yogas.length) return null;
  return <section className="yogas-in-answer" aria-label={YOGAS_HEADING}><h4>{YOGAS_HEADING}</h4><YogasList result={result} headingLevel={4} /></section>;
}
