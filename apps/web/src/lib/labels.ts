import { t } from "./i18n";

/** A label as the reader sees it: with the date of the review when the API sends one. */
export function labelText(label: string, reviewedOn?: string | null): string {
  return reviewedOn ? `${t(label)} · ${reviewedOn}` : t(label);
}
