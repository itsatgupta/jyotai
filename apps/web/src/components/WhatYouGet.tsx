import type { ReactNode } from "react";
import { t } from "../lib/i18n";
import { FEATURES, LIFE_AREAS } from "../lib/site";
import "./WhatYouGet.css";

// NEXT-V183 (owner's brief, 2026-12-29): what the app gives, beside the first form. Each item is one
// short line with a small gold icon (24-unit grid, one stroke weight, drawn in currentColor).
const ICONS: Record<string, ReactNode> = {
  "Career": <path d="M4 8.5H20V19H4ZM9 8.5V5.5H15V8.5M4 13H20" />,
  "Marriage": <><circle cx="8.8" cy="13" r="5.3" /><circle cx="15.2" cy="13" r="5.3" /></>,
  "Wealth": <><ellipse cx="12" cy="7" rx="7" ry="3" /><path d="M5 7V17C5 18.7 8.1 20 12 20S19 18.7 19 17V7M5 12C5 13.7 8.1 15 12 15S19 13.7 19 12" /></>,
  "Property": <path d="M3.5 11.5L12 4L20.5 11.5M6 9.5V20H18V9.5M10 20V14H14V20" />,
  "Children": <><circle cx="12" cy="6.5" r="3" /><path d="M12 9.5V15.5M7 12H17M12 15.5L8.5 20.5M12 15.5L15.5 20.5" /></>,
  "Education": <path d="M12 6.5C9.5 4.8 6.5 4.5 3.5 5V18.5C6.5 18 9.5 18.3 12 20C14.5 18.3 17.5 18 20.5 18.5V5C17.5 4.5 14.5 4.8 12 6.5ZM12 6.5V20" />,
  "Kundli matching for two charts": <path d="M3 12L8.5 6.5L14 12L8.5 17.5ZM10 12L15.5 6.5L21 12L15.5 17.5Z" />,
  "Yogas in your chart": <><circle cx="6" cy="17" r="2" /><circle cx="18" cy="17" r="2" /><circle cx="12" cy="6" r="2" /><path d="M7 15.2L11 7.8M17 15.2L13 7.8M8 17H16" /></>,
  "Transits for today or any date": <><circle cx="12" cy="12" r="2.5" /><path d="M4 12A8 8 0 0 1 17.7 6.4M20 12A8 8 0 0 1 6.3 17.6M17.7 3V6.4H14.3M6.3 21V17.6H9.7" /></>,
  "Your full Dasha timeline": <><circle cx="12" cy="12" r="8.5" /><path d="M12 7V12L15.5 14" /></>,
  "Your horoscope as a PDF to download": <path d="M12 4V15M7.5 10.5L12 15L16.5 10.5M4.5 16V20H19.5V16" />,
  "In English and Hindi": <path d="M4 5H20V16H11L7 20V16H4ZM8 9H16M8 12H13" />,
  "Free, with no ads": <path d="M12 20C5 15.5 3.5 12 3.5 9A4.3 4.3 0 0 1 12 7.5A4.3 4.3 0 0 1 20.5 9C20.5 12 19 15.5 12 20Z" />,
};

function Lines({ items, className }: { items: readonly string[]; className: string }) {
  return <ul className={className}>{items.map((item) => <li key={item}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">{ICONS[item]}</svg><span>{t(item)}</span></li>)}</ul>;
}

export function WhatYouGet() {
  return <section className="what-you-get" aria-labelledby="what-you-get-heading">
    <h2 id="what-you-get-heading">{t("What you get")}</h2>
    <h3>{t("Answers on six areas of life")}</h3>
    <Lines items={LIFE_AREAS} className="life-areas" />
    <Lines items={FEATURES} className="feature-lines" />
  </section>;
}
