import "./PreviewBadge.css";
import { PREVIEW_BADGE_LABEL, PREVIEW_BADGE_LLM_LABEL, readPreviewChoice } from "../lib/preview";

/** NEXT-EXPLAIN-PREVIEW: shown while this browser holds the owner's preview token.
 * NEXT-PLAINWORDS-01: names the live AI explainer when this browser chose it. */
export function PreviewBadge() {
  return <span className="preview-mode-badge" data-testid="preview-badge">{readPreviewChoice() ? PREVIEW_BADGE_LLM_LABEL : PREVIEW_BADGE_LABEL}</span>;
}
