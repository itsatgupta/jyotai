import "./PreviewBadge.css";
import { PREVIEW_BADGE_LABEL } from "../lib/preview";
import { t } from "../lib/i18n";

/** NEXT-EXPLAIN-PREVIEW: shown while this browser holds the owner's preview token (since
 * NEXT-ASTRO-VIEW-01: the deterministic panel and the Astrologer's view). */
export function PreviewBadge() {
  return <span className="preview-mode-badge" data-testid="preview-badge">{t(PREVIEW_BADGE_LABEL)}</span>;
}
