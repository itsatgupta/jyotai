// NEXT-EXPLAIN-PREVIEW: the owner's preview of "In plain words" while the server's
// EXPLAINER_ENABLED is off. Opening the app once with ?preview=<token> stores the token in this
// browser (the parameter is removed from the address bar at once); from then on the answer
// requests carry it in the X-JyotAI-Preview header, and a small badge shows. "Delete my data"
// clears it with every other jyotai- key. Without a stored token nothing changes.

//
// NEXT-PLAINWORDS-01: the token alone now gets the deterministic panel (fixed texts, no AI).
// Opening the app with ?explainer=llm (with or without ?preview=) also stores the choice of the
// live AI explainer, sent as X-JyotAI-Preview-Explainer: llm next to the token; ?explainer=panel
// (or any other value) clears it. "Delete my data" clears the choice too (a jyotai- key).

export const PREVIEW_STORAGE_KEY = "jyotai-explainer-preview";
export const PREVIEW_CHOICE_STORAGE_KEY = "jyotai-explainer-preview-choice";
export const PREVIEW_HEADER = "X-JyotAI-Preview";
export const PREVIEW_EXPLAINER_HEADER = "X-JyotAI-Preview-Explainer";
export const PREVIEW_QUERY_PARAM = "preview";
export const PREVIEW_EXPLAINER_PARAM = "explainer";
export const PREVIEW_LLM_CHOICE = "llm";
export const PREVIEW_BADGE_LABEL = "Preview: In plain words";
export const PREVIEW_BADGE_LLM_LABEL = "Preview: In plain words (live AI)";

// The server's rule: 32 to 256 URL-safe characters.
const TOKEN_SHAPE = /^[A-Za-z0-9._~-]{32,256}$/;

type ReadStorage = Pick<Storage, "getItem">;
type WriteStorage = Pick<Storage, "getItem" | "setItem"> & Partial<Pick<Storage, "removeItem">>;
type UrlLocation = Pick<Location, "href">;
type UrlHistory = Pick<History, "replaceState" | "state">;

export function readPreviewToken(storage: ReadStorage | undefined = safeLocalStorage()): string | null {
  try {
    const value = storage?.getItem(PREVIEW_STORAGE_KEY) ?? null;
    return value !== null && TOKEN_SHAPE.test(value) ? value : null;
  } catch { return null; }
}

/** Whether this browser asked for the live AI explainer instead of the deterministic panel. */
export function readPreviewChoice(storage: ReadStorage | undefined = safeLocalStorage()): boolean {
  try { return storage?.getItem(PREVIEW_CHOICE_STORAGE_KEY) === PREVIEW_LLM_CHOICE; }
  catch { return false; }
}

/** Reads ?preview=<token> (and ?explainer=) once: stores a well-formed token and the explainer
 * choice, always removes both parameters from the address bar, and returns whether a preview
 * token is stored in this browser. */
export function capturePreviewToken(
  location: UrlLocation = window.location,
  history: UrlHistory = window.history,
  storage: WriteStorage | undefined = safeLocalStorage(),
): boolean {
  let url: URL;
  try { url = new URL(location.href); } catch { return readPreviewToken(storage) !== null; }
  const value = url.searchParams.get(PREVIEW_QUERY_PARAM);
  const choice = url.searchParams.get(PREVIEW_EXPLAINER_PARAM);
  if (value === null && choice === null) return readPreviewToken(storage) !== null;
  url.searchParams.delete(PREVIEW_QUERY_PARAM);
  url.searchParams.delete(PREVIEW_EXPLAINER_PARAM);
  try { history.replaceState(history.state, "", `${url.pathname}${url.search}${url.hash}`); }
  catch { /* The address bar keeps the parameter; the token is still only sent as a header. */ }
  if (value !== null && TOKEN_SHAPE.test(value)) {
    try { storage?.setItem(PREVIEW_STORAGE_KEY, value); }
    catch { /* Storage may be unavailable; preview then stays off. */ }
  }
  if (choice !== null) {
    try {
      if (choice === PREVIEW_LLM_CHOICE) storage?.setItem(PREVIEW_CHOICE_STORAGE_KEY, PREVIEW_LLM_CHOICE);
      else storage?.removeItem?.(PREVIEW_CHOICE_STORAGE_KEY);
    } catch { /* Storage may be unavailable; the deterministic panel is the default. */ }
  }
  return readPreviewToken(storage) !== null;
}

/** The headers for the answer requests (analyze, consultation), or none: the token, and the
 * live-AI choice only next to a token. */
export function previewHeaders(storage: ReadStorage | undefined = safeLocalStorage()): Record<string, string> {
  const token = readPreviewToken(storage);
  if (!token) return {};
  return readPreviewChoice(storage) ? { [PREVIEW_HEADER]: token, [PREVIEW_EXPLAINER_HEADER]: PREVIEW_LLM_CHOICE } : { [PREVIEW_HEADER]: token };
}

function safeLocalStorage(): Storage | undefined {
  try { return globalThis.localStorage; }
  catch { return undefined; }
}
