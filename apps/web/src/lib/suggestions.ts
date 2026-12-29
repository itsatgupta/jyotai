import { t, tf } from "./i18n";

/** A suggested question as the page shows it; the English question is what is asked. */
export function suggestionLabel(question: string): string {
  const about = /^What about (\d{4})\?$/.exec(question);
  if (about) return tf("What about {year}?", { year: about[1] });
  const explain = /^Explain (\d{4})$/.exec(question);
  if (explain) return tf("Explain {year}", { year: explain[1] });
  const area = /^What does my chart say about ([a-z]+)\?$/.exec(question);
  if (area) return tf("What does my chart say about {area}?", { area: t(area[1]) });
  return t(question);
}
