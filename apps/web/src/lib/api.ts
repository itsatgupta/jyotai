import type { AnalysisResult, AnalyzeRequest, AstroViewResponse, BirthInput, ConsultationResponse, Context, DashaTimelineResponse, DashboardInsightsResult, HouseLordsResponse, InShortResponse, LocationSuggestion, MatchingRequest, MatchingResponse, TransitsResponse, VargasResponse, YogasResponse } from "./contracts";
import { previewHeaders } from "./preview";
import { t, tf, withLanguage, type Language } from "./i18n";

const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "";

const fieldNames: Record<string, string> = {
  birth_date: "Birth date", birth_time: "Birth time", place_name: "Birthplace",
  timezone: "Birthplace timezone", latitude: "Latitude", longitude: "Longitude", as_of: "As-of date and time",
};

function errorMessage(payload: unknown, status: number, path: string): string {
  const route = path.split("?", 1)[0];
  const detail = payload && typeof payload === "object" && "detail" in payload ? payload.detail : undefined;
  if (status === 422 && Array.isArray(detail)) {
    const fields = detail.flatMap((item: unknown) => {
      if (!item || typeof item !== "object" || !("loc" in item) || !Array.isArray(item.loc)) return [];
      const loc = item.loc.filter((part: unknown): part is string => typeof part === "string");
      const field = loc.at(-1);
      if (field === "birth_input" && "msg" in item && typeof item.msg === "string") {
        if (item.msg.includes("ambiguous")) return [t("Birth time occurs twice in that timezone. Choose an unambiguous time.")];
        if (item.msg.includes("do not exist")) return [t("Birth time does not exist in that timezone. Choose another time.")];
      }
      if (!field || !fieldNames[field]) return [];
      return [tf("{field} is invalid or missing. Check this field and try again.", { field: t(fieldNames[field]) })];
    });
    console.warn("API validation failed", { route, status, fields: [...new Set(detail.flatMap((item: unknown) => {
      if (!item || typeof item !== "object" || !("loc" in item) || !Array.isArray(item.loc)) return [];
      return item.loc.filter((part: unknown): part is string => typeof part === "string" && part in fieldNames);
    }))] });
    return [...new Set(fields)].join(" ") || t("Check the entered details and try again.");
  }
  if (status === 409 && typeof detail === "string") return t(detail);
  console.warn("API request failed", { route, status });
  return t(status >= 500 ? "The service is temporarily unavailable. Please try again." : "Please check your details and try again.");
}

export class ApiError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

async function readError(response: Response, path: string): Promise<ApiError> {
  const payload: unknown = await response.json().catch(() => null);
  return new ApiError(errorMessage(payload, response.status, path), response.status);
}

async function post<T>(path: string, body: unknown, signal?: AbortSignal, headers: Record<string, string> = {}): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body),
    ...(signal ? { signal } : {}),
  });
  if (!response.ok) {
    throw await readError(response, path);
  }
  return response.json() as Promise<T>;
}

async function postForFile(path: string, body: unknown): Promise<Blob> {
  const response = await fetch(`${baseUrl}${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!response.ok) throw await readError(response, path);
  return response.blob();
}

export const api = {
  context: (birth_input: AnalyzeRequest["birth_input"], as_of: string) =>
    post<Context>("/api/v1/context/snapshot", { birth_input, as_of }),
  // NEXT-EXPLAIN-PREVIEW: only the two answer requests carry the owner's preview token, and
  // only when this browser stored one (opened once with ?preview=<token>).
  analyze: (request: AnalyzeRequest) => post<AnalysisResult>("/api/v1/analyze", withLanguage(request), undefined, previewHeaders()),
  consultation: (request: AnalyzeRequest & { consultation_id?: string; reference_turn_id?: string; claim_ids?: string[] }) =>
    post<ConsultationResponse>("/api/v1/consultation", withLanguage(request), undefined, previewHeaders()),
  // NEXT-ASTRO-VIEW-01: the Astrologer's view for an answer's ticket, after the answer is shown
  // (the ticket travels in the body; the server answers it only for the flag or the token).
  astroView: (ticket: string) =>
    post<AstroViewResponse>("/api/v1/astro-view", { ticket }, undefined, previewHeaders()),
  dashboardInsights: (birth_input: AnalyzeRequest["birth_input"], as_of: string) =>
    post<DashboardInsightsResult>("/api/v1/insights/dashboard", withLanguage({ birth_input, as_of })),
  // NEXT-V150: the nine Mahadashas with their Antardashas (periods only; the web words them).
  dashaTimeline: (birth_input: BirthInput, as_of: string) =>
    post<DashaTimelineResponse>("/api/v1/dasha/timeline", { birth_input, as_of }),
  // NEXT-V180: "In short" for the birth chart and the Dasha timeline (the other sections carry theirs).
  inShort: (birth_input: BirthInput, as_of: string) =>
    post<InShortResponse>("/api/v1/in-short", withLanguage({ birth_input, as_of })),
  // NEXT-V150: "Download my horoscope (PDF)", in the selected language; nothing is kept.
  horoscopePdf: (birth_input: BirthInput, as_of: string, language?: Language) =>
    postForFile("/api/v1/horoscope/pdf", withLanguage({ birth_input, as_of }, language)),
  // NEXT-LAUNCH-02: the place query travels in the body, never in a URL or request log.
  locations: (query: string, signal?: AbortSignal) =>
    post<{ results: LocationSuggestion[] }>("/api/v1/locations/search", { q: query }, signal),
  // NEXT-MATCHING-01: "Match two charts". Stateless on the server: nothing is kept; the preview
  // token (if this browser stored one) opens the walkthrough as it does for answers.
  matching: (request: MatchingRequest) => post<MatchingResponse>("/api/v1/matching", withLanguage(request), undefined, previewHeaders()),
  // NEXT-V160: the lord of each house, where it is, and the approved readings of its place.
  houseLords: (birth_input: BirthInput) => post<HouseLordsResponse>("/api/v1/house-lords", withLanguage({ birth_input })),
  // NEXT-YOGAS-01: the yogas met in the reader's D1 (the walkthrough where the panel is on).
  yogas: (birth_input: BirthInput) => post<YogasResponse>("/api/v1/yogas", withLanguage({ birth_input }), undefined, previewHeaders()),
  // NEXT-TRANSITS-01: "Transits now" for today (no date) or a chosen date (YYYY-MM-DD).
  // NEXT-VARGAS-01: the D2, D4, D7 and D24 (the walkthrough where the panel is on).
  vargas: (birth_input: BirthInput) => post<VargasResponse>("/api/v1/vargas", withLanguage({ birth_input }), undefined, previewHeaders()),
  transits: (birth_input: BirthInput, date?: string) =>
    post<TransitsResponse>("/api/v1/transits", withLanguage({ birth_input, ...(date ? { date } : {}) }), undefined, previewHeaders()),
  // NEXT-VISITS: one more visit; the total so far, or null when visits are not counted.
  visit: () => post<{ count: number | null }>("/api/v1/visits", {}),
  // NEXT-LAUNCH-02 ("Delete my data"): delete this browser's consultation state on the server.
  forgetConsultations: (consultation_ids: string[]) =>
    post<{ status: "deleted" }>("/api/v1/consultation/forget", { consultation_ids }),
};
