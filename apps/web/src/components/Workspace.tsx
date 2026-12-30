import { useEffect, useState } from "react";
import { DashaTimeline } from "./DashaTimeline";
import { InShort } from "./InShort";
import type { LateSummary } from "./InShort";
import { NorthIndianChart } from "./NorthIndianChart";
import { VARGA_TABS, VARGAS_LOADING, VARGAS_UNAVAILABLE, VargaChartPanel } from "./Vargas";
import { isVargas } from "../lib/vargas";
import type { VargaTab } from "./Vargas";
import { api } from "../lib/api";
import { AstroGlyph, GlyphTile } from "./AstroGlyph";
import type { Chart, CombustionFact, Context, InShortResponse, Planet, VargasResponse } from "../lib/contracts";
import { formatDegree, formatNakshatra, planetCardSummary } from "../lib/format";
import { formatDate, nakshatraName, planetName, signName, t, tf } from "../lib/i18n";

// NEXT-VARGAS-01: the D2, D4, D7 and D24 in their numeric place among the divisional charts.
const tabs = ["Overview", "D1", "D2", "D4", "D7", "D9", "D10", "D24", "Dasha", "Transits"] as const;
export type WorkspaceTab = (typeof tabs)[number];
const chartInfo: Record<"D9" | "D10", { title: string }> = {
  D9: { title: "D9 / Navamsha" },
  D10: { title: "D10 / Dasamsha" },

};

export function Workspace({ context, asOf, active, onActiveChange }: { context: Context; asOf?: string; active: WorkspaceTab; onActiveChange: (tab: WorkspaceTab) => void }) {
  const [selectedBody, setSelectedBody] = useState<string | null>(null);
  const selected = active;
  // NEXT-VARGAS-01: the four divisional charts, fetched once per profile when a tab first needs them.
  const [vargas, setVargas] = useState<VargasResponse | "error" | null>(null);
  // NEXT-V180: "In short" for the chart and the Dasha timeline; the sections stand without it.
  // NEXT-POLISH: its place is kept while it is on its way, so nothing below it moves.
  const [short, setShort] = useState<InShortResponse | "error" | null>(null);
  const summary = short === "error" ? null : short;
  const late: LateSummary | undefined = !asOf ? undefined : short === null ? "waiting" : short === "error" ? "failed" : "arrived";
  useEffect(() => {
    if (!asOf) return;
    let live = true;
    api.inShort(context.birth_input, asOf).then((response) => { if (live) setShort(Array.isArray(response?.chart) ? response : "error"); }).catch(() => { if (live) setShort((current) => current ?? "error"); });
    return () => { live = false; };
  }, [context.birth_input, asOf]);
  const vargaTab = (VARGA_TABS as readonly string[]).includes(selected) ? (selected as VargaTab) : null;
  useEffect(() => {
    if (!vargaTab || vargas !== null) return;
    let live = true;
    api.vargas(context.birth_input).then((response) => { if (live) setVargas(isVargas(response) ? response : "error"); }).catch(() => { if (live) setVargas("error"); });
    return () => { live = false; };
  }, [vargaTab, vargas, context.birth_input]);
  function setSelected(tab: WorkspaceTab) { setSelectedBody(null); onActiveChange(tab); }
  function onTabKeyDown(event: React.KeyboardEvent<HTMLButtonElement>, index: number) {
    const next = event.key === "ArrowRight" ? index + 1 : event.key === "ArrowLeft" ? index - 1 : event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 : null;
    if (next === null) return;
    event.preventDefault();
    const target = tabs[(next + tabs.length) % tabs.length];
    setSelected(target);
    document.getElementById(`tab-${target}`)?.focus();
  }
  return <section className="workspace" aria-labelledby="workspace-heading"><div className="workspace-title"><span className="section-kicker">{t("01 / THE FOUNDATION")}</span><h2 id="workspace-heading">{t("Your sky,")} <em>{t("mapped beautifully.")}</em></h2><p>{t("Explore traditional fixed house geometry, calculated planetary placements, Vimshottari periods, and the as-of transit snapshot.")}</p></div><div className="tablist" role="tablist" aria-label={t("Astrology data")}>{tabs.map((tab, index) => <button key={tab} id={`tab-${tab}`} type="button" role="tab" aria-controls="chart-panel" tabIndex={selected === tab ? 0 : -1} aria-selected={selected === tab} className={selected === tab ? "active" : ""} onKeyDown={(event) => onTabKeyDown(event, index)} onClick={() => setSelected(tab)}>{t(tab)}</button>)}</div><div id="chart-panel" className="tab-panel" role="tabpanel" aria-labelledby={`tab-${selected}`} tabIndex={0}>
    {selected === "Overview" && <div className="overview"><InShort sentences={summary?.chart} section="chart" late={late} /><ChartExplorer chart={context.d1} combustion={combustionOf(context)} selectedBody={selectedBody} onSelect={setSelectedBody} /><div className="context-heading"><span className="eyebrow">{t("The active cycle")}</span><h3>{t("Where you are in time")}</h3><p>{t("These periods and transits are calculated state displays, not automatic predictions.")}</p></div><Dasha context={context} inShort={summary?.dasha} late={late} /><Transits context={context} /></div>}
    {selected === "D1" && <div className="overview"><InShort sentences={summary?.chart} section="chart" late={late} /><ChartExplorer chart={context.d1} combustion={combustionOf(context)} selectedBody={selectedBody} onSelect={setSelectedBody} /><ChartTable title={t("D1 planetary details")} chart={context.d1} combustion={combustionOf(context)} ascendant /></div>}
    {vargaTab && (vargas === "error" ? <p className="section-status" role="status">{t(VARGAS_UNAVAILABLE)}</p> : vargas ? <VargaChartPanel result={vargas} tab={vargaTab} /> : <p className="section-status">{t(VARGAS_LOADING)}</p>)}
    {selected === "D9" && <SecondaryChart chart={context.d9} chartKey="D9" selectedBody={selectedBody} onSelect={setSelectedBody} />}
    {selected === "D10" && <SecondaryChart chart={context.d10} chartKey="D10" selectedBody={selectedBody} onSelect={setSelectedBody} />}
    {selected === "Dasha" && <Dasha context={context} inShort={summary?.dasha} late={late} />}{selected === "Transits" && <Transits context={context} />}
  </div></section>;
}

const planetTones: Record<string, string> = { sun: "saffron", moon: "lilac", mars: "coral", mercury: "teal", jupiter: "gold", venus: "rose", saturn: "blue", rahu: "violet", ketu: "mint" };

// NEXT-TRANSITS-01: combustion of the D1's planets (a calculated fact; absent from an older API).
function combustionOf(context: Context): Map<string, CombustionFact> {
  return new Map((context.d1_combustion?.facts ?? []).map((fact) => [fact.body, fact]));
}

function combustTitle(fact: CombustionFact): string {
  return tf("Combust: within {orb}° of the Sun (calculated fact)", { orb: Number(fact.orb) });
}

function ChartExplorer({ chart, selectedBody, onSelect, title, combustion }: { chart: Chart; selectedBody: string | null; onSelect: (body: string | null) => void; title?: string; combustion?: Map<string, CombustionFact> }) {
  const selectedPlanet = chart.planets.find((planet) => planet.body === selectedBody);
  return <div className="chart-explorer"><div className="chart-section"><NorthIndianChart chart={chart} title={title} selectedBody={selectedBody} /><div className="chart-side"><div className="insight-panel"><div className="insight-flare" aria-hidden="true">✧</div><span className="section-kicker">{t("A CLOSER LOOK · CALCULATED FACT")}</span><div aria-live="polite"><h3>{selectedPlanet ? planetName(selectedPlanet.body) : t("The chart comes alive.")}</h3><p>{selectedPlanet ? tf(selectedPlanet.retrograde ? "{planet} is in {sign}, house {house}, retrograde. {degree}, {nakshatra}. Select another planet to locate its calculated placement." : "{planet} is in {sign}, house {house}. {degree}, {nakshatra}. Select another planet to locate its calculated placement.", { planet: planetName(selectedPlanet.body), sign: signName(selectedPlanet.sign), house: selectedPlanet.house_number, degree: formatDegree(selectedPlanet), nakshatra: formatNakshatra(selectedPlanet.nakshatra) }) : t("Select a planet card to highlight its house in this calculated Kundli.")}</p></div><div className="insight-divider"/><div className="insight-fact"><span>{t("HOUSE IN FOCUS")}</span><strong>{selectedPlanet ? String(selectedPlanet.house_number).padStart(2, "0") : "—"}</strong></div><div className="insight-fact"><span>{t("DISPLAY STATUS")}</span><strong>{t("Calculated")}</strong></div></div><div className="method-card"><span className="method-icon">✦</span><div><strong>{t("Chart methodology")}</strong><p>{tf("Fixed North Indian house geometry. Signs and planets come from the {type} calculation. Decorative artwork is separate.", { type: t(chart.methodology.chart_type) })}</p></div></div></div></div><div className="section-title compact-title" id="planets"><div><span className="section-kicker">{t("02 / CELESTIAL BODIES")}</span><h2>{t("Meet the")} <em>{t("planetary cast.")}</em></h2><p>{t("Select a planet to locate its supplied house and sign.")}</p></div></div><div className="planet-grid" aria-label={tf("{type} calculated planets", { type: t(chart.methodology.chart_type) })}>{chart.planets.map((planet) => <button type="button" key={planet.body} className={`planet-card tone-${planetTones[planet.body] ?? "gold"} ${selectedBody === planet.body ? "planet-card-selected" : ""}`} onClick={() => onSelect(selectedBody === planet.body ? null : planet.body)} aria-pressed={selectedBody === planet.body} aria-label={tf("{planet}, {sign}, house {house}; highlight in chart", { planet: planetName(planet.body), sign: signName(planet.sign), house: planet.house_number })} title={`${planetCardSummary(planet)}${combustion?.get(planet.body)?.combust ? ` · ${t("Combust")}` : ""}`}><GlyphTile kind="planet" name={planet.body} tileClass="planet-orbit planet-tile" /><span className="planet-card-copy"><small>{t("HOUSE")} {String(planet.house_number).padStart(2, "0")}</small><strong>{planetName(planet.body)}</strong><span data-testid={`planet-card-position-${planet.body}`}>{signName(planet.sign)} {formatDegree(planet)}</span><span data-testid={`planet-card-nakshatra-${planet.body}`}>{formatNakshatra(planet.nakshatra)}</span>{planet.retrograde && <span className="planet-card-motion">℞ {t("Retrograde")}</span>}{(() => { const fact = combustion?.get(planet.body); return fact?.combust ? <span className="planet-card-combust" data-testid={`planet-card-combust-${planet.body}`} title={combustTitle(fact)}>{t("Combust")}</span> : null; })()}</span><span className="planet-arrow" aria-hidden="true">↗</span></button>)}</div></div>;
}

function SecondaryChart({ chart, chartKey, selectedBody, onSelect }: { chart: Chart; chartKey: "D9" | "D10"; selectedBody: string | null; onSelect: (body: string | null) => void }) { const info = chartInfo[chartKey]; return <div className="secondary-chart"><div className="calculation-note" role="note"><strong>{tf("{name} · calculated facts", { name: t(info.title) })}</strong><p>{t("Chart calculations are available; there are no approved D9/D10 readings yet.")}</p></div><div className="overview"><ChartExplorer chart={chart} title={t(info.title)} selectedBody={selectedBody} onSelect={onSelect} /><ChartTable title={tf("{type} planetary details", { type: chartKey })} chart={chart} /></div></div>; }

function ChartTable({ title, chart, ascendant = false, combustion }: { title: string; chart: Chart; ascendant?: boolean; combustion?: Map<string, CombustionFact> }) { return <article className="chart-card"><header><div><span className="eyebrow">{tf("Deterministic chart · {type}", { type: t(chart.methodology.chart_type) })}</span><h3>{title}</h3></div>{ascendant && chart.ascendant && <p className="chart-ascendant"><AstroGlyph kind="sign" name={chart.ascendant.sign} className="inline-glyph" /> {t("Ascendant")} <strong>{signName(chart.ascendant.sign)} {formatDegree(chart.ascendant)}</strong></p>}</header><ChartRows chart={chart} combustion={combustion} /></article>; }
function ChartRows({ chart, combustion }: { chart: Chart; combustion?: Map<string, CombustionFact> }) { return <div className="planet-table"><div className="planet-head" aria-hidden="true"><span>{t("Body")}</span><span>{t("Sign")}</span><span>{t("House")}</span><span>{t("Degree")}</span><span>{t("Nakshatra")}</span><span>{t("Motion")}</span></div>{chart.planets.map((planet) => <PlanetRow key={planet.body} planet={planet} combustion={combustion?.get(planet.body)} />)}</div>; }
function PlanetRow({ planet, combustion }: { planet: Planet; combustion?: CombustionFact }) { return <article className="planet-row"><span className="body"><i aria-hidden="true"><AstroGlyph kind="planet" name={planet.body} className="inline-glyph" /></i><strong>{planetName(planet.body)}</strong></span><span><i aria-hidden="true"><AstroGlyph kind="sign" name={planet.sign} className="inline-glyph" /></i>{signName(planet.sign)}</span><span data-label={t("House")}>{planet.house_number ?? "—"}</span><span data-label={t("Degree")}>{formatDegree(planet)}</span><span data-label={t("Nakshatra")}>{formatNakshatra(planet.nakshatra)}</span><span data-label={t("Motion")}><b className={planet.retrograde ? "motion retrograde" : "motion"}>{t(planet.retrograde ? "Retrograde" : "Direct")}</b>{combustion && <small className="planet-combustion" title={combustion.combust ? combustTitle(combustion) : undefined}>{t(combustion.combust ? "Combust" : "Not combust")}</small>}</span></article>; }
function Dasha({ context, inShort, late }: { context: Context; inShort?: string[]; late?: LateSummary }) { const dasha = context.active_dasha; const timezone = context.birth_input.timezone; if (!dasha?.mahadasha || !dasha.antardasha) return <article className="dasha-section" id="dasha"><h3>{t("Active Dasha")}</h3><p>{t("Calculated Dasha periods are unavailable for this chart.")}</p></article>; return <article className="dasha-section" id="dasha"><header><div><span className="eyebrow">{t("Vimshottari · calculated periods")}</span><h3>{t("Active Dasha")}</h3><p className="dasha-intro">{t("Your selected instant falls within these nested periods. A Dasha alone does not predict an outcome.")}</p></div><p>{t("Snapshot")} {dateOnly(dasha.instant, timezone)}</p></header><div className="dasha-grid"><Period title={t("Current Mahadasha")} period={dasha.mahadasha} instant={dasha.instant} timezone={timezone} /><Period title={t("Current Antardasha")} period={dasha.antardasha} instant={dasha.instant} timezone={timezone} /></div><details className="dasha-technical"><summary>{t("View exact UTC periods")}</summary><dl><dt>{t("Snapshot")}</dt><dd>{dasha.instant}</dd><dt>{t("Mahadasha")}</dt><dd>{tf("{start} to {end} (end exclusive)", { start: dasha.mahadasha.start, end: dasha.mahadasha.end })}</dd><dt>{t("Antardasha")}</dt><dd>{tf("{start} to {end} (end exclusive)", { start: dasha.antardasha.start, end: dasha.antardasha.end })}</dd><dt>{t("Displayed calendar zone")}</dt><dd>{timezone}</dd></dl></details><DashaTimeline birth={context.birth_input} asOf={context.normalized_as_of_utc} inShort={inShort} late={late} /></article>; }
function Period({ title, period, instant, timezone }: { title: string; period: { lord: string; start: string; end: string }; instant: string; timezone: string }) { const start = Date.parse(period.start); const end = Date.parse(period.end); const now = Date.parse(instant); const valid = Boolean(period.lord) && Number.isFinite(start) && Number.isFinite(end) && Number.isFinite(now) && end > start && now >= start && now < end; if (!valid) return <article className="period"><span>{title}</span><p>{t("Period data unavailable.")}</p></article>; const progress = Math.max(0, Math.min(100, (now - start) / (end - start) * 100)); return <article className="period"><span>{title}</span><div className="period-lord"><GlyphTile as="i" kind="planet" name={period.lord} /><strong>{planetName(period.lord)}</strong></div><div className="timeline" role="img" aria-label={tf("{percent} percent through {period}", { percent: Math.round(progress), period: title.toLowerCase() })}><span style={{ width: `${progress}%` }} /><i style={{ left: `${progress}%` }} /></div><p><time dateTime={period.start}>{dateOnly(period.start, timezone)}</time><b aria-hidden="true">→</b><time dateTime={period.end}>{dateOnly(period.end, timezone)}</time></p></article>; }
function Transits({ context }: { context: Context }) { const snapshot = context.transit_snapshot; return <article className="transit-section"><header><div><span className="eyebrow">{t("Transit snapshot")}</span><h3>{t("As-of transits")}</h3></div><p>{dateOnly(snapshot.normalized_utc_instant)}</p></header><p className="transit-pointer">{t("Each planet's house from your Lagna and your Moon, with its dates: see")} <a href="#transits-now">{t("Transits now")}</a> {t("below.")}</p><div className="transit-grid">{snapshot.positions.map((planet) => <article className="transit" key={planet.body}><GlyphTile as="i" kind="planet" name={planet.body} /><strong>{planet.body === "rahu" ? t("True Rahu") : planetName(planet.body)}</strong><span><AstroGlyph kind="sign" name={planet.sign} className="inline-glyph" /> {signName(planet.sign)} · {degree(planet.degree_in_sign)}</span><small>{nakshatraName(planet.nakshatra)} · {t("Pada")} {planet.pada}</small><b className={planet.retrograde ? "motion retrograde" : "motion"}>{t(planet.retrograde ? "Retrograde" : "Direct")}</b></article>)}</div></article>; }
const degree = (value: string | number) => `${Number(value).toFixed(2)}°`;
const dateOnly = (value: string, timeZone?: string) => { try { return formatDate(new Date(value), timeZone); } catch { return t("Unavailable"); } };
