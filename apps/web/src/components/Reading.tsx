import type { Localization } from "../lib/contracts";
import { t, textLanguage } from "../lib/i18n";

// NEXT-V1-ENABLE-ALL: the label of a reading the owner approved for display while Pandit Shastri's
// itemised review is pending (the API sends it with the reading; its Hindi too).
export const OWNER_APPROVED_LABEL = "Owner-approved; Pandit Shastri's review pending";

/** A reading's text after its label, word for word (marked English when it is English). */
export function LabelledText({ label, text }: { label?: string | null; text: string }) {
  if (!label) return <>{text}</>;
  return <><span className="provisional-badge">{t(label)}</span> <span lang={textLanguage(text)}>{text}</span></>;
}

/** Readings of a koota, yoga, transit or divisional chart, each with its label. */
export function Readings({ readings, className, itemClassName }: { readings: { reading_id: string; label: string; text: string }[]; className: string; itemClassName?: string }) {
  if (!readings.length) return null;
  return <div className={className}>{readings.map((reading) => <p key={reading.reading_id} className={itemClassName} data-reading={reading.reading_id}><LabelledText label={reading.label} text={reading.text} /></p>)}</div>;
}

/** The notes of a Hindi response: that the Hindi of its rule texts is owner-approved with Pandit
 * Shastri's review pending, and that some texts are in English (the API words both). */
export function PendingNote({ response }: { response: { localization?: Partial<Localization> | null } }) {
  const localization = response.localization;
  if (!localization) return null;
  if (localization.fallback === "english") return <p className="hindi-pending-note" lang="hi">{t("This answer is shown in English: its Hindi version could not be shown.")}</p>;
  const notes = [localization.owner_approved_note, localization.pending_note].filter(Boolean);
  return notes.length ? <p className="hindi-pending-note" lang="hi">{notes.join(" ")}</p> : null;
}
