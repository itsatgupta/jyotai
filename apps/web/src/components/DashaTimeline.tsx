import { InShort } from "./InShort";
import type { LateSummary } from "./InShort";
import { useEffect, useState } from "react";

import "./DashaTimeline.css";
import { api } from "../lib/api";
import type { BirthInput, DashaTimelineResponse, TimelineAntardasha, TimelineMahadasha } from "../lib/contracts";
import { formatDate, planetName, t, tf } from "../lib/i18n";
import { GlyphTile } from "./AstroGlyph";

// NEXT-V150: the nine Mahadashas from birth, each opening to its nine Antardashas (owner's brief,
// 2026-12-28). Calculated facts only: the API says which period is completed, current or upcoming;
// nothing is worked out or interpreted here.
export const TIMELINE_HEADING = "Your full Dasha timeline";
export const TIMELINE_NOTE = "All nine Mahadashas of the Vimshottari sequence, from the one running at your birth. Open one to see its nine Antardashas. Each period ends on the day the next one begins.";
export const TIMELINE_UNAVAILABLE = "The Dasha timeline is temporarily unavailable.";
export const TIMELINE_PAST_CYCLE = "The chosen date is after the ninth Mahadasha, so none of these periods is current.";
export const STATUS_LABELS: Record<TimelineMahadasha["status"], string> = { completed: "Completed", current: "Current", upcoming: "Upcoming" };

function isTimeline(value: unknown): value is DashaTimelineResponse {
  return typeof value === "object" && value !== null && Array.isArray((value as DashaTimelineResponse).mahadashas);
}

/** A period's dates in the birthplace's time zone; one that was running at the birth is shown from
 * the birth, and the note says when it began. */
function Dates({ period, birth, timezone }: { period: TimelineAntardasha | TimelineMahadasha; birth: string; timezone: string }) {
  const from = period.running_at_birth ? birth : period.start;
  return <span className="timeline-dates"><time dateTime={from}>{formatDate(new Date(from), timezone)}</time> <span aria-hidden="true">→</span><span className="timeline-sr"> {t("to")}</span> <time dateTime={period.end}>{formatDate(new Date(period.end), timezone)}</time></span>;
}

function Status({ status, beforeBirth = false }: { status: TimelineMahadasha["status"]; beforeBirth?: boolean }) {
  return <span className={`timeline-status timeline-status-${status}`}>{status === "completed" && !beforeBirth && <span aria-hidden="true">✓ </span>}{t(beforeBirth ? "Before birth" : STATUS_LABELS[status])}</span>;
}

function Antardasha({ period, birth, timezone }: { period: TimelineAntardasha; birth: string; timezone: string }) {
  return <li className={`timeline-antardasha timeline-${period.status}`} data-lord={period.lord} data-status={period.status} aria-current={period.status === "current" ? "date" : undefined}>
    <strong>{planetName(period.lord)}</strong><Dates period={period} birth={birth} timezone={timezone} /><Status status={period.status} beforeBirth={period.before_birth} />
  </li>;
}

function Mahadasha({ period, birth, timezone }: { period: TimelineMahadasha; birth: string; timezone: string }) {
  return <li className={`timeline-mahadasha timeline-${period.status}`} data-lord={period.lord} data-status={period.status} aria-current={period.status === "current" ? "date" : undefined}>
    <details open={period.status === "current" || undefined}>
      <summary><GlyphTile as="i" kind="planet" name={period.lord} /><span className="timeline-name"><strong>{tf("{planet} Mahadasha", { planet: planetName(period.lord) })}</strong><Dates period={period} birth={birth} timezone={timezone} /></span><Status status={period.status} /></summary>
      {period.running_at_birth && <p className="timeline-note">{tf("Already running at your birth; it began on {date}.", { date: formatDate(new Date(period.start), timezone) })}</p>}
      <ol className="timeline-antardashas" aria-label={tf("Antardashas of the {planet} Mahadasha", { planet: planetName(period.lord) })}>{period.antardashas.map((minor) => <Antardasha key={minor.start} period={minor} birth={birth} timezone={timezone} />)}</ol>
    </details>
  </li>;
}

export function DashaTimelineList({ result }: { result: DashaTimelineResponse }) {
  return <>
    <p className="timeline-note">{t(TIMELINE_NOTE)}</p>
    {!result.as_of_in_cycle && <p className="timeline-note">{t(TIMELINE_PAST_CYCLE)}</p>}
    <ol className="timeline-mahadashas">{result.mahadashas.map((period) => <Mahadasha key={period.start} period={period} birth={result.birth_instant} timezone={result.timezone} />)}</ol>
  </>;
}

/** Fetched once per profile, inside the Dasha section. */
export function DashaTimeline({ birth, asOf, inShort, late }: { birth: BirthInput; asOf: string; inShort?: string[]; late?: LateSummary }) {
  const [result, setResult] = useState<DashaTimelineResponse | "error" | null>(null);
  useEffect(() => {
    let active = true;
    setResult(null);
    api.dashaTimeline(birth, asOf).then((response) => { if (active) setResult(isTimeline(response) ? response : "error"); }).catch(() => { if (active) setResult("error"); });
    return () => { active = false; };
  }, [birth, asOf]);
  return <section className="dasha-timeline" id="dasha-timeline" aria-labelledby="dasha-timeline-heading">
    <h4 id="dasha-timeline-heading">{t(TIMELINE_HEADING)}</h4>
    <InShort sentences={inShort} section="dasha" late={late} />
    {result === "error" ? <p className="section-status" role="status">{t(TIMELINE_UNAVAILABLE)}</p> : result ? <DashaTimelineList result={result} /> : <p className="section-status">{t("Calculating your Dasha timeline…")}</p>}
  </section>;
}
