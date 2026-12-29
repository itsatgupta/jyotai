import { useId } from "react";

import { WORDMARK_BOX, WORDMARK_PATH, WORDMARK_STROKE } from "../lib/wordmark";

/** The wordmark in the theme's gold (--ui-wordmark-from and -to); it names itself to a screen reader
 * unless what holds it already does. */
export function Wordmark({ className, decorative = false }: { className: string; decorative?: boolean }) {
  const gold = useId();
  const { x, y, width, height } = WORDMARK_BOX;
  return <svg className={`wordmark ${className}`} viewBox={`${x} ${y} ${width} ${height}`} {...(decorative ? { "aria-hidden": true } : { role: "img", "aria-label": "AstroAtul" })}>
    <defs><linearGradient id={gold} gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="168"><stop className="wordmark-from" offset="0" /><stop className="wordmark-to" offset="1" /></linearGradient></defs>
    <path d={WORDMARK_PATH} fill="none" stroke={`url(#${gold})`} strokeWidth={WORDMARK_STROKE} />
  </svg>;
}
