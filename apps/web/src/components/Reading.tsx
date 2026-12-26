import type { Localization, OwnerApprovedLabel, ReviewedLabel } from "../lib/contracts";
import { t, textLanguage } from "../lib/i18n";
import { labelText } from "../lib/labels";

// NEXT-V142: the label of a gentler wording, on the owner's final approval (2026-12-26): no review
// is planned (the API sends it with the reading; its Hindi too).
export const OWNER_APPROVED_LABEL: OwnerApprovedLabel = "Owner-approved, not independently certified";

// NEXT-V11-REVIEWED: the label of a reading Pandit Shastri approved, shown with the date.
export const REVIEWED_LABEL: ReviewedLabel = "Reviewed by Pandit Shastri";

/** A reading's text after its label, word for word (marked English when it is English). */
export function LabelledText({ label, text, reviewedOn }: { label?: string | null; text: string; reviewedOn?: string | null }) {
  if (!label) return <>{text}</>;
  return <><span className="provisional-badge">{labelText(label, reviewedOn)}</span> <span lang={textLanguage(text)}>{text}</span></>;
}

/** Readings of a koota, yoga, transit or divisional chart, each with its label. */
export function Readings({ readings, className, itemClassName }: { readings: { reading_id: string; label: string; text: string; reviewed_on?: string }[]; className: string; itemClassName?: string }) {
  if (!readings.length) return null;
  return <div className={className}>{readings.map((reading) => <p key={reading.reading_id} className={itemClassName} data-reading={reading.reading_id}><LabelledText label={reading.label} text={reading.text} reviewedOn={reading.reviewed_on} /></p>)}</div>;
}

/** The notes of a Hindi response: that part of its Hindi is owner-approved with Pandit
 * Shastri's confirmation pending, that he reviewed the Hindi of its readings (with the date), and that some texts are in English (the API words both). */
export function PendingNote({ response }: { response: { localization?: Partial<Localization> | null } }) {
  const localization = response.localization;
  if (!localization) return null;
  if (localization.fallback === "english") return <p className="hindi-pending-note" lang="hi">{t("This answer is shown in English: its Hindi version could not be shown.")}</p>;
  const notes = [localization.owner_approved_note, localization.hindi_reviewed_note, localization.pending_note].filter(Boolean);
  return notes.length ? <p className="hindi-pending-note" lang="hi">{notes.join(" ")}</p> : null;
}
