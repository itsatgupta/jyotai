import { api } from "./api";
import type { AstrologersView } from "./contracts";

// NEXT-ASTRO-VIEW-01 (owner decision, 2026-12-05): the answer and the "In plain words" panel never
// wait for the Astrologer's view. An answer carries a single-use ticket; the view is fetched once
// per ticket after the answer is shown, and every later render of that answer reuses the same
// result. Any failure (a rejected or timed-out view, a network error) quietly means "no view".

type Fetch = (ticket: string) => Promise<{ status: "ready"; view: AstrologersView } | { status: "unavailable" }>;

const views = new Map<string, Promise<AstrologersView | null>>();

export function loadAstroView(ticket: string, fetchView: Fetch = api.astroView): Promise<AstrologersView | null> {
  let pending = views.get(ticket);
  if (!pending) {
    pending = fetchView(ticket).then((response) => (response.status === "ready" ? response.view : null)).catch(() => null);
    views.set(ticket, pending);
  }
  return pending;
}

/** "Delete my data": forget every view this page fetched. */
export function clearAstroViews(): void {
  views.clear();
}
