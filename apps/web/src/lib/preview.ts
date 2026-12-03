// NEXT-EXPLAIN-PREVIEW: the owner's preview of "In plain words" while the server's
// EXPLAINER_ENABLED is off. Opening the app once with ?preview=<token> stores the token in this
// browser (the parameter is removed from the address bar at once); from then on the answer
// requests carry it in the X-JyotAI-Preview header, and a small badge shows. "Delete my data"
// clears it with every other jyotai- key. Without a stored token nothing changes.

export const PREVIEW_STORAGE_KEY = "jyotai-explainer-preview";
export const PREVIEW_HEADER = "X-JyotAI-Preview";
export const PREVIEW_QUERY_PARAM = "preview";
export const PREVIEW_BADGE_LABEL = "Preview: In plain words";

// The server's rule: 32 to 256 URL-safe characters.
const TOKEN_SHAPE = /^[A-Za-z0-9._~-]{32,256}$/;

type ReadStorage = Pick<Storage, "getItem">;
type WriteStorage = Pick<Storage, "getItem" | "setItem">;
type UrlLocation = Pick<Location, "href">;
type UrlHistory = Pick<History, "replaceState" | "state">;

export function readPreviewToken(storage: ReadStorage | undefined = safeLocalStorage()): string | null {
  try {
    const value = storage?.getItem(PREVIEW_STORAGE_KEY) ?? null;
    return value !== null && TOKEN_SHAPE.test(value) ? value : null;
  } catch { return null; }
}

/** Reads ?preview=<token> once: stores a well-formed token, always removes the parameter from
 * the address bar, and returns whether a preview token is stored in this browser. */
export function capturePreviewToken(
  location: UrlLocation = window.location,
  history: UrlHistory = window.history,
  storage: WriteStorage | undefined = safeLocalStorage(),
): boolean {
  let url: URL;
  try { url = new URL(location.href); } catch { return readPreviewToken(storage) !== null; }
  const value = url.searchParams.get(PREVIEW_QUERY_PARAM);
  if (value === null) return readPreviewToken(storage) !== null;
  url.searchParams.delete(PREVIEW_QUERY_PARAM);
  try { history.replaceState(history.state, "", `${url.pathname}${url.search}${url.hash}`); }
  catch { /* The address bar keeps the parameter; the token is still only sent as a header. */ }
  if (TOKEN_SHAPE.test(value)) {
    try { storage?.setItem(PREVIEW_STORAGE_KEY, value); }
    catch { /* Storage may be unavailable; preview then stays off. */ }
  }
  return readPreviewToken(storage) !== null;
}

/** The header for the answer requests (analyze, consultation), or none. */
export function previewHeaders(storage: ReadStorage | undefined = safeLocalStorage()): Record<string, string> {
  const token = readPreviewToken(storage);
  return token ? { [PREVIEW_HEADER]: token } : {};
}

function safeLocalStorage(): Storage | undefined {
  try { return globalThis.localStorage; }
  catch { return undefined; }
}
