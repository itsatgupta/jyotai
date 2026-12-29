import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { BirthInput } from "../lib/contracts";
import { setCurrentLanguage } from "../lib/i18n";
import { DOWNLOAD_LABEL, DOWNLOAD_NOTE, HoroscopeDownload } from "./HoroscopeDownload";

const birth = { birth_date: "1990-01-01", birth_time: "12:00:00", timezone: "UTC", latitude: 0, longitude: 0, place_name: "Synthetic" } as BirthInput;
const saved: string[] = [];

describe("Download my horoscope (NEXT-V150)", () => {
  beforeEach(() => {
    saved.length = 0;
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: vi.fn(() => "blob:synthetic"), revokeObjectURL: vi.fn() }));
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) { saved.push(this.download); });
  });
  afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); setCurrentLanguage("en"); });

  it("makes the PDF in the language of the answer it stands under (NEXT-V192)", async () => {
    const request = vi.fn().mockResolvedValue({ ok: true, blob: async () => new Blob(["%PDF-"], { type: "application/pdf" }) });
    vi.stubGlobal("fetch", request);
    render(<HoroscopeDownload birth={birth} asOf="2026-12-28T00:00:00Z" language="hi" />);
    fireEvent.click(screen.getByRole("button"));
    await waitFor(() => expect(saved).toEqual(["astroatul-horoscope-hindi.pdf"]));
    expect(JSON.parse(String((request.mock.calls[0] as [string, RequestInit])[1].body)).language).toBe("hi");
  });

  it.each([["en", "astroatul-horoscope.pdf"], ["hi", "astroatul-horoscope-hindi.pdf"]] as const)("asks for the PDF only when pressed, in the selected language (%s)", async (language, name) => {
    const request = vi.fn().mockResolvedValue({ ok: true, blob: async () => new Blob(["%PDF-"], { type: "application/pdf" }) });
    vi.stubGlobal("fetch", request);
    setCurrentLanguage(language);
    render(<HoroscopeDownload birth={birth} asOf="2026-12-28T00:00:00Z" />);
    expect(request).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button"));
    await waitFor(() => expect(saved).toEqual([name]));
    const [url, options] = request.mock.calls[0] as [string, RequestInit];
    expect(url).toContain("/api/v1/horoscope/pdf");
    expect(url).not.toContain("1990");
    expect(JSON.parse(String(options.body))).toEqual({ birth_input: birth, as_of: "2026-12-28T00:00:00Z", ...(language === "hi" ? { language: "hi" } : {}) });
  });

  it("says that no copy is kept, and says so when the PDF cannot be made", async () => {
    vi.spyOn(console, "warn").mockImplementation(() => undefined);
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 503, json: async () => ({ detail: "x" }) }));
    render(<HoroscopeDownload birth={birth} asOf="2026-12-28T00:00:00Z" />);
    expect(screen.getByRole("button", { name: DOWNLOAD_LABEL })).toHaveAccessibleDescription(DOWNLOAD_NOTE);
    fireEvent.click(screen.getByRole("button"));
    expect(await screen.findByText("The service is temporarily unavailable. Please try again.")).toBeInTheDocument();
    expect(saved).toEqual([]);
  });
});
