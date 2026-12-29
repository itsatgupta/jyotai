import { currentLanguage, t, tf, type Language } from "./i18n";

/** A suggested question as the page shows it; the English question is what is asked. */
export function suggestionLabel(question: string, language: Language = currentLanguage()): string {
  const about = /^What about (\d{4})\?$/.exec(question);
  if (about) return tf("What about {year}?", { year: about[1] }, language);
  const explain = /^Explain (\d{4})$/.exec(question);
  if (explain) return tf("Explain {year}", { year: explain[1] }, language);
  const area = /^What does my chart say about ([a-z]+)\?$/.exec(question);
  if (area) return tf("What does my chart say about {area}?", { area: t(area[1], language) }, language);
  return t(question, language);
}
