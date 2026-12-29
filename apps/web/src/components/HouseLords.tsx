import { useEffect, useState } from "react";

import "./HouseLords.css";
import { api } from "../lib/api";
import type { BirthInput, HouseLordsResponse } from "../lib/contracts";
import { t, textLanguage } from "../lib/i18n";
import { labelText } from "../lib/labels";
import { InShort } from "./InShort";
import { PendingNote } from "./Reading";

// NEXT-V160 (owner's brief, 2026-12-28): the lord of each house, the house it is in and what the
// text says of the placement, each reading with its label. The texts come from the API; only the
// headings and the status lines below are the web's.
export const HOUSE_LORDS_HEADING = "Your house lords";

function isHouseLords(value: unknown): value is HouseLordsResponse {
  return typeof value === "object" && value !== null && Array.isArray((value as HouseLordsResponse).lords);
}

export function HouseLordsList({ result }: { result: HouseLordsResponse }) {
  return <div className="house-lords" data-response={result.response_version} data-release={result.readings_release}>
    <PendingNote response={result} />
    <InShort sentences={result.in_short} section="house-lords" />
    <p className="house-lords-lead">{result.lead} <a href="#about-review-labels">{t("What the review labels mean")}</a></p>
    <ol className="house-lords-list">{result.lords.map((lord) => <li key={lord.house} className="house-lord" data-house={lord.house} data-placement={lord.placement_house}>
      <h3>{lord.heading}</h3>
      {lord.readings.map((reading) => <div className="house-lord-reading" key={reading.reading_id} data-reading={reading.reading_id}>
        <p lang={textLanguage(reading.text)}>{reading.text}</p>
        <span className="provisional-badge">{labelText(reading.label, reading.reviewed_on)}</span>
      </div>)}
      {lord.note && <span className="house-lord-none">{lord.note}</span>}
    </li>)}</ol>
    <p className="house-lords-note">{result.note}</p>
  </div>;
}

/** The chart page's section: fetched once per profile. */
export function HouseLordsSection({ birth }: { birth: BirthInput }) {
  const [result, setResult] = useState<HouseLordsResponse | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setResult(null);
    setError("");
    api.houseLords(birth).then((response) => {
      if (!active) return;
      if (isHouseLords(response)) setResult(response);
      else setError(t("Your house lords are temporarily unavailable."));
    }).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : t("Your house lords are temporarily unavailable."));
    });
    return () => { active = false; };
  }, [birth]);
  return <section className="house-lords-section" id="house-lords" aria-labelledby="house-lords-heading">
    <div className="workspace-title"><span className="eyebrow">{t("Calculated placements, approved readings")}</span><h2 id="house-lords-heading">{t(HOUSE_LORDS_HEADING)}</h2></div>
    {error && <p className="section-status" role="status">{error}</p>}
    {!error && !result && <p className="section-status">{t("Finding your house lords…")}</p>}
    {result && <HouseLordsList result={result} />}
  </section>;
}
