import "./Vargas.css";
import { quoteText } from "../lib/labels";
import { InShort } from "./InShort";
import { NorthIndianChart } from "./NorthIndianChart";
import { LabelledText, PendingNote, Readings } from "./Reading";
import { AstroGlyph } from "./AstroGlyph";
import type { Chart, VargaChartShown, VargaInAnswer, VargaKey, VargaPanel, VargaPoint, VargasResponse } from "../lib/contracts";
import { ordinalLabel, planetName, signName, t, tf } from "../lib/i18n";

// NEXT-VARGAS-01: the D2, D4, D7 and D24 on the chart page (POST /api/v1/vargas) and the
// walkthrough beside a Wealth, Property, Children or Education answer. The texts come from the API
// (fixed texts, DRAFT for the owner: docs/review/plain-words-review.md, Part G); only the labels
// below are the web's. No verdict; each reading carries its review label.
export const VARGA_TABS = ["D2", "D4", "D7", "D24"] as const;
export type VargaTab = (typeof VARGA_TABS)[number];
export const VARGAS_LOADING = "Calculating the divisional charts…";
export const VARGAS_UNAVAILABLE = "The divisional charts are temporarily unavailable.";
export const VARGA_COLUMNS = ["Body", "In the D1", "Part", "Sign", "House", "Same sign as in the D1"] as const;
export const VARGA_SOURCE_LABEL = "Calculated by";
export const VARGA_WALKTHROUGH_HEADING = "In plain words: how each sign is worked out";

const KEYS: Record<VargaTab, VargaKey> = { D2: "d2", D4: "d4", D7: "d7", D24: "d24" };

const ordinal = ordinalLabel;

function partLabel(point: VargaPoint): string {
  if (point.hora) return `${t(point.part_number === 1 ? "First half" : "Second half")} · ${t(point.hora === "sun" ? "the Sun's hora" : "the Moon's hora")}`;
  return tf("{part} of {parts}", { part: ordinal(point.part_number), parts: point.parts });
}

/** The chart in the shape the North Indian diagram reads (houses from the varga's own Lagna). */
function asChart(shown: VargaChartShown): Chart {
  return {
    methodology: { chart_type: shown.chart_type },
    houses: shown.houses,
    planets: shown.planets.map((point) => ({ body: point.body, sign: point.sign, degree_in_sign: 0, house_number: point.house_number })),
  };
}

function Walkthrough({ panel, className }: { panel: VargaPanel; className: string }) {
  return <details className={className} data-template={panel.template_version}>
    <summary>{t(VARGA_WALKTHROUGH_HEADING)}</summary>
    <p className="vargas-plain-words-label">{panel.label}</p>
    {panel.paragraphs.map((paragraph, index) => <p className="vargas-plain-words-paragraph" key={`${paragraph.topic}-${index}`} data-topic={paragraph.topic} data-body={paragraph.body ?? undefined}><LabelledText label={paragraph.label} text={paragraph.text} reviewedOn={paragraph.reviewed_on} /></p>)}
  </details>;
}

function Row({ point }: { point: VargaPoint }) {
  const name = point.body === "lagna" ? t("Lagna") : planetName(point.body);
  return <article className="planet-row varga-row" data-body={point.body}>
    <span className="body"><strong>{name}</strong></span>
    <span data-label={t(VARGA_COLUMNS[1])}>{signName(point.d1_sign)} {point.d1_degree}</span>
    <span data-label={t(VARGA_COLUMNS[2])}>{partLabel(point)}</span>
    <span data-label={t(VARGA_COLUMNS[3])}><i aria-hidden="true"><AstroGlyph kind="sign" name={point.sign} className="inline-glyph" /></i>{signName(point.sign)}</span>
    <span data-label={t(VARGA_COLUMNS[4])}>{point.house_number}</span>
    <span data-label={t(VARGA_COLUMNS[5])}>{t(point.same_sign ? "Yes (vargottama)" : "No")}</span>
  </article>;
}

/** One divisional chart on the chart page: its method and verse, the diagram, every point's part
 * and sign, the notes, the reading with its label, and the walkthrough when the API sent one. */
export function VargaChartPanel({ result, tab }: { result: VargasResponse; tab: VargaTab }) {
  const shown = result.charts.find((chart) => chart.chart_type === KEYS[tab]);
  if (!shown) return <p className="section-status" role="status">{t(VARGAS_UNAVAILABLE)}</p>;
  const sources = result.sources.filter((source) => shown.source_ids.includes(source.source_id));
  return <div className="varga-chart" data-varga={shown.chart_type} data-response={result.response_version}>
    <InShort sentences={result.in_short} section="vargas" />
    <div className="calculation-note" role="note"><strong>{tf("{name} · calculated facts", { name: t(shown.name) })}</strong><p>{shown.method}</p>{sources.map((source) => <p key={source.source_id} className="varga-source">{t(VARGA_SOURCE_LABEL)}: {source.cite}</p>)}</div>
    <div className="overview">
      <NorthIndianChart chart={asChart(shown)} title={t(shown.name)} description={result.lead} />
      <article className="chart-card varga-table-card">
        <header><div><span className="eyebrow">{tf("Deterministic chart · {type}", { type: shown.chart_type })}</span><h3>{tf("{name} positions", { name: t(shown.name) })}</h3></div></header>
        <div className="planet-table varga-table">
          <div className="planet-head varga-head" aria-hidden="true">{VARGA_COLUMNS.map((column) => <span key={column}>{t(column)}</span>)}</div>
          <Row point={shown.lagna} />
          {shown.planets.map((point) => <Row key={point.body} point={point} />)}
        </div>
      </article>
      <div className="vargas-notes">
        <PendingNote response={result} />
        {result.notes.map((note) => <p key={note} className="vargas-note">{note}</p>)}
        <Readings readings={shown.readings} className="vargas-readings" itemClassName="vargas-reading" />
        {shown.plain_words && <Walkthrough panel={shown.plain_words} className="vargas-plain-words" />}
        {sources.length > 0 && <details className="vargas-sources"><summary>{t("The verse")}</summary><ul>{sources.map((source) => <li key={source.source_id}><strong>{source.work}</strong>, {source.locator}: <q lang="sa">{quoteText(source.quote)}</q>{source.note && <> {source.note}</>}</li>)}</ul></details>}
      </div>
    </div>
  </div>;
}

/** Beside a Wealth (D2), Property (D4), Children (D7) or Education (D24) answer: the walkthrough of
 * the answer's divisional facts and the chart's reading (unless "What the texts say for your chart"
 * lists it above, NEXT-V150). */
export function VargasInAnswer({ result, listed }: { result?: VargaInAnswer | null; listed?: ReadonlySet<string> }) {
  const readings = (result?.readings ?? []).filter((reading) => !listed?.has(reading.reading_id));
  if (!result || (!result.plain_words && !readings.length)) return null;
  return <section className="vargas-in-answer" aria-label={`${t(result.name)}: ${t(VARGA_WALKTHROUGH_HEADING)}`} data-varga={result.chart_type}>
    <Readings readings={readings} className="vargas-readings" itemClassName="vargas-reading" />
    {result.plain_words && <Walkthrough panel={result.plain_words} className="vargas-plain-words vargas-plain-words-answer" />}
  </section>;
}
