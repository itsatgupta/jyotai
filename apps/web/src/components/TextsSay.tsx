import "./TextsSay.css";
import type { TextsSay as TextsSaySection, TextsSayGroup, TextsSayItem } from "../lib/contracts";
import { t, textLanguage } from "../lib/i18n";
import { labelText } from "../lib/labels";

// NEXT-V150 (owner's brief, 2026-12-28): every approved reading that applies to the chart, at the
// top of a domain answer, in plain words and with its label. The texts come from the API (its fixed
// ones DRAFT for the owner: docs/review/plain-words-review.md, Part H); only the heading is the web's.
export const TEXTS_SAY_HEADING = "What the texts say for your chart";

/** The ids of the readings the section lists: the blocks below it leave them out. */
export function listedReadings(section?: TextsSaySection | null): ReadonlySet<string> {
  return new Set((section?.groups ?? []).flatMap((group) => group.items.map((item) => item.reading_id)));
}

function Item({ item }: { item: TextsSayItem }) {
  return <li className="texts-say-item" data-reading={item.reading_id} data-kind={item.kind}>
    {item.heading && <strong className="texts-say-why">{item.heading}</strong>}
    <p lang={textLanguage(item.text)}>{item.text}</p>
    {item.periods && item.periods.length > 0 && <ul className="texts-say-periods">{item.periods.map((period) => <li key={period}>{period}</li>)}</ul>}
    <span className="provisional-badge">{labelText(item.label, item.reviewed_on)}</span>
  </li>;
}

function Items({ group }: { group: TextsSayGroup }) {
  return <>{group.note && <p className="texts-say-note">{group.note}</p>}{group.items.length > 0 && <ul className="texts-say-list">{group.items.map((item) => <Item key={item.reading_id} item={item} />)}</ul>}</>;
}

/** The readings about the area are always in view; those of the chart as a whole, which are the
 * same under every answer, are open under the first answer and one tap away after it. */
export function TextsSay({ section, first = false }: { section?: TextsSaySection | null; first?: boolean }) {
  if (!section?.groups?.length) return null;
  return <section className="texts-say" aria-label={t(TEXTS_SAY_HEADING)} data-response={section.response_version}>
    <h4>{t(TEXTS_SAY_HEADING)}</h4>
    {section.lead && <p className="texts-say-lead">{section.lead} <a href="#about-review-labels">{t("What the review labels mean")}</a></p>}
    {section.groups.map((group) => group.scope === "area" || group.items.length === 0
      ? <div className="texts-say-group" data-scope={group.scope} key={group.scope}><h5>{group.title}</h5><Items group={group} /></div>
      : <details className="texts-say-group" data-scope={group.scope} key={group.scope} open={first || undefined}><summary>{group.title}</summary><Items group={group} /></details>)}
  </section>;
}
