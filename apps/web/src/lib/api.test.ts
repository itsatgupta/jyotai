import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "./api";
import { PREVIEW_HEADER, PREVIEW_STORAGE_KEY } from "./preview";
import { installStorage } from "../test/storage";

describe("API validation errors", () => {
  afterEach(() => vi.restoreAllMocks());

  it("turns structured FastAPI errors into readable field guidance", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 422, json: async () => ({ detail: [
      { loc: ["body", "birth_input", "latitude"], msg: "Input should be less than or equal to 90", type: "less_than_equal" },
      { loc: ["body", "as_of"], msg: "secret internal context", type: "value_error" },
    ] }) }));
    const diagnostics = vi.spyOn(console, "warn").mockImplementation(() => undefined);
    await expect(api.context({} as Parameters<typeof api.context>[0], "bad")).rejects.toThrow("Latitude is invalid or missing. Check this field and try again. As-of date and time is invalid or missing.");
    expect(diagnostics).toHaveBeenCalledWith("API validation failed", expect.objectContaining({ status: 422 }));
  });

  it("does not expose arbitrary server detail", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 500, json: async () => ({ detail: "stack trace with private data" }) }));
    vi.spyOn(console, "warn").mockImplementation(() => undefined);
    await expect(api.locations("Mumbai")).rejects.toThrow("The service is temporarily unavailable. Please try again.");
  });

  it("logs no request body to the console on failure (NEXT-LAUNCH-02)", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 503, json: async () => ({ detail: "x" }) }));
    const diagnostics = vi.spyOn(console, "warn").mockImplementation(() => undefined);
    await expect(api.locations("Synthetic Town")).rejects.toThrow();
    await expect(api.forgetConsultations(["synthetic-id"])).rejects.toThrow();
    expect(JSON.stringify(diagnostics.mock.calls)).not.toMatch(/Synthetic Town|synthetic-id/);
  });
});

describe("privacy-preserving requests (NEXT-LAUNCH-02)", () => {
  afterEach(() => vi.restoreAllMocks());

  it("sends the place query in a POST body, not the URL", async () => {
    const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ results: [] }) });
    vi.stubGlobal("fetch", fetch);
    const controller = new AbortController();
    await api.locations("Synthetic Town", controller.signal);
    expect(fetch).toHaveBeenCalledWith("/api/v1/locations/search", expect.objectContaining({ method: "POST", body: JSON.stringify({ q: "Synthetic Town" }), signal: controller.signal }));
  });

  it("asks the server to forget the given consultations", async () => {
    const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ status: "deleted" }) });
    vi.stubGlobal("fetch", fetch);
    await expect(api.forgetConsultations(["a", "b"])).resolves.toEqual({ status: "deleted" });
    expect(fetch).toHaveBeenCalledWith("/api/v1/consultation/forget", expect.objectContaining({ method: "POST", body: JSON.stringify({ consultation_ids: ["a", "b"] }) }));
  });
});

describe("owner preview header (NEXT-EXPLAIN-PREVIEW)", () => {
  const TOKEN = "preview-A1b2C3d4A1b2C3d4A1b2C3d4A1b2C3d4";
  afterEach(() => vi.restoreAllMocks());

  function headersOf(fetch: ReturnType<typeof vi.fn>) {
    return fetch.mock.calls.map(([url, init]) => [url, (init as RequestInit).headers as Record<string, string>] as const);
  }

  it("sends no preview header without a stored token", async () => {
    installStorage();
    const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) });
    vi.stubGlobal("fetch", fetch);
    await api.consultation({} as Parameters<typeof api.consultation>[0]);
    await api.analyze({} as Parameters<typeof api.analyze>[0]);
    for (const [, headers] of headersOf(fetch)) expect(headers).toEqual({ "Content-Type": "application/json" });
  });

  it("sends it on the answer requests and the Astrologer's view only, once a token is stored", async () => {
    installStorage({ [PREVIEW_STORAGE_KEY]: TOKEN });
    const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ results: [], status: "deleted" }) });
    vi.stubGlobal("fetch", fetch);
    await api.consultation({} as Parameters<typeof api.consultation>[0]);
    await api.analyze({} as Parameters<typeof api.analyze>[0]);
    await api.astroView("t".repeat(32));
    await api.locations("Synthetic Town");
    await api.context({} as Parameters<typeof api.context>[0], "2026-12-03T00:00:00Z");
    await api.dashboardInsights({} as Parameters<typeof api.dashboardInsights>[0], "2026-12-03T00:00:00Z");
    await api.forgetConsultations(["synthetic-id"]);
    const sent = headersOf(fetch);
    expect(sent.filter(([, headers]) => headers[PREVIEW_HEADER] === TOKEN).map(([url]) => url)).toEqual(["/api/v1/consultation", "/api/v1/analyze", "/api/v1/astro-view"]);
    // NEXT-ASTRO-VIEW-01: the ticket travels in the body, never in the URL.
    const view = fetch.mock.calls.find(([url]) => String(url).endsWith("/api/v1/astro-view"));
    expect(JSON.parse(String(view?.[1]?.body))).toEqual({ ticket: "t".repeat(32) });
    for (const [, headers] of sent) expect(JSON.stringify(headers).includes(TOKEN)).toBe(PREVIEW_HEADER in headers);
  });
});
