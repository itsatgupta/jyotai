import { t } from "./i18n";

/** A quoted verse; the note that its edition's Hindi follows ("(Hindi: …)") is in the page's language. */
export function quoteText(quote: string): string {
  return quote.replace("(Hindi: ", `(${t("Hindi")}: `);
}

/** A label as the reader sees it: with the date of the review when the API sends one. */
export function labelText(label: string, reviewedOn?: string | null): string {
  return reviewedOn ? `${t(label)} · ${reviewedOn}` : t(label);
}
