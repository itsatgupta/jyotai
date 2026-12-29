import { quoteText } from "../lib/labels";
import { InShort } from "./InShort";
import { useEffect, useState } from "react";

import "./Yogas.css";
import { api } from "../lib/api";
import type { BirthInput, YogasResponse } from "../lib/contracts";
import { ordinalLabel, planetName, t } from "../lib/i18n";
import { PLAIN_WORDS_HEADING } from "./PlainWords";
import { LabelledText, PendingNote, Readings } from "./Reading";

// NEXT-YOGAS-01: "Yogas in your chart" (owner's brief, 2026-12-14). The texts come from the API
// (fixed texts, DRAFT for the owner: docs/review/plain-words-review.md, Part E); only the headings
// below are the web's. The walkthrough has its own classes (styled as "In plain words"), so the
// answer's own panel (.plain-words) stays the only one a selector finds.
export const YOGAS_HEADING = "Yogas in your chart";
export const YOGAS_SOURCES_HEADING = "Sources for the conditions";

const ordinal = ordinalLabel;

function isYogas(value: unknown): value is YogasResponse {
  return typeof value === "object" && value !== null && Array.isArray((value as YogasResponse).yogas) && Array.isArray((value as YogasResponse).notes);
}

/** The yogas of one response: each with its condition, how the chart meets it, the planets and
 * houses involved and its source; the notes; the readings, each with its label;
 * the "In plain words" walkthrough when the API sent one; the sources. No verdict, no ranking. */
export function YogasList({ result, headingLevel = 3, listed }: { result: YogasResponse; headingLevel?: 3 | 4; listed?: ReadonlySet<string> }) {
  const Item = headingLevel === 3 ? "h3" : "h4";
  const sources = new Map(result.sources.map((source) => [source.source_id, source]));
  return <div className="yogas" data-response={result.response_version}>
    <PendingNote response={result} />
    <InShort sentences={result.in_short} section="yogas" />
    <p className="yogas-lead">{result.lead}</p>
    {result.yogas.length > 0 && <ul className="yogas-list">{result.yogas.map((yoga) => <li key={yoga.yoga_id} className="yoga-item" data-yoga={yoga.yoga_id} data-family={yoga.family}>
      <Item className="yoga-name">{yoga.name}{yoga.family_name !== yoga.name && <span className="yoga-family"> · {yoga.family_name}</span>}</Item>
      <p className="yoga-condition"><span className="yoga-label">{t("Condition:")}</span> {yoga.condition}</p>
      <p className="yoga-met"><span className="yoga-label">{t("In your chart:")}</span> {yoga.met}</p>
      <p className="yoga-involved"><span className="yoga-label">{t("Planets:")}</span> {yoga.planets.map(planetName).join(", ")} · <span className="yoga-label">{t("Houses:")}</span> {yoga.houses.map(ordinal).join(", ")}</p>
      <p className="yoga-source"><span className="yoga-label">{t("Source:")}</span> {yoga.source_ids.length ? yoga.source_ids.map((id) => sources.get(id)?.cite ?? id).join("; ") : yoga.source_note}</p>
    </li>)}</ul>}
    {result.notes.map((note) => <p key={note} className="yogas-note">{note}</p>)}
    <Readings readings={result.readings.filter((reading) => !listed?.has(reading.reading_id))} className="yogas-readings" />
    {result.plain_words && <details className="yogas-plain-words" data-template={result.plain_words.template_version}>
      <summary>{t(PLAIN_WORDS_HEADING)}</summary>
      <p className="yogas-plain-words-label">{result.plain_words.label}</p>
      {result.plain_words.paragraphs.map((paragraph, index) => <p className="yogas-plain-words-paragraph" key={`${paragraph.topic}-${index}`} data-topic={paragraph.topic} data-yoga={paragraph.yoga_id ?? undefined}>{paragraph.heading && <strong className="yoga-walkthrough-heading">{paragraph.heading}. </strong>}<LabelledText label={paragraph.label} text={paragraph.text} reviewedOn={paragraph.reviewed_on} /></p>)}
    </details>}
    {result.sources.length > 0 && <details className="yogas-sources">
      <summary>{t(YOGAS_SOURCES_HEADING)}</summary>
      <ul>{result.sources.map((source) => <li key={source.source_id}><strong>{source.work}</strong>, {source.locator}{source.url && <> (<a href={source.url} target="_blank" rel="noreferrer">{t("link")}</a>)</>}: <q lang={/[ऀ-ॿ]/.test(source.quote) ? "sa" : "en"}>{quoteText(source.quote)}</q>{source.note && <> {source.note}</>}</li>)}</ul>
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
      else setError(t("The yogas are temporarily unavailable."));
    }).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : t("The yogas are temporarily unavailable."));
    });
    return () => { active = false; };
  }, [birth]);
  return <section className="yogas-section" id="yogas" aria-labelledby="yogas-heading">
    <div className="workspace-title"><span className="eyebrow">{t("Calculated facts")}</span><h2 id="yogas-heading">{t(YOGAS_HEADING)}</h2></div>
    {error && <p className="section-status" role="status">{error}</p>}
    {!error && !result && <p className="section-status">{t("Checking the yogas in your chart…")}</p>}
    {result && <YogasList result={result} />}
  </section>;
}

/** Beside a Career or Wealth answer: that domain's yogas, when one is met; without the readings
 * "What the texts say for your chart" lists above (NEXT-V150). */
export function YogasInAnswer({ result, listed }: { result?: YogasResponse | null; listed?: ReadonlySet<string> }) {
  if (!result || !isYogas(result) || !result.yogas.length) return null;
  return <section className="yogas-in-answer" aria-label={t(YOGAS_HEADING)}><h4>{t(YOGAS_HEADING)}</h4><YogasList result={result} headingLevel={4} listed={listed} /></section>;
}
