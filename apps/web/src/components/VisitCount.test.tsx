import { StrictMode } from "react";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { setCurrentLanguage } from "../lib/i18n";
import { countVisit, visitCount } from "../lib/visits";
import { VisitCount } from "./VisitCount";

const reply = (body: unknown, status = 200) => vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status })));

afterEach(() => { setCurrentLanguage("en"); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe("the visit count in the footer", () => {
  it.each([["en", "Visits: 12,34,567"], ["hi", "विज़िट: 12,34,567"]] as const)("is shown in %s", async (language, line) => {
    vi.stubGlobal("fetch", reply({ count: 1234567 }));
    setCurrentLanguage(language);
    countVisit();
    render(<VisitCount />);
    expect(await screen.findByText(line)).toHaveClass("visit-count");
  });

  it("counts an opened page once, however often the footer is drawn, and says nothing of the reader", async () => {
    const fetch = reply({ count: 5 });
    vi.stubGlobal("fetch", fetch);
    countVisit();
    render(<StrictMode><VisitCount /></StrictMode>);
    await screen.findByText("Visits: 5");
    cleanup();
    render(<VisitCount />);
    await screen.findByText("Visits: 5");
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(fetch).toHaveBeenCalledWith("/api/v1/visits", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
  });

  it.each([[{ count: null }, 200], [{ count: "9" }, 200], [{}, 200], [{ detail: "Not Found" }, 404]])("shows nothing for %j (%i)", async (body, status) => {
    vi.spyOn(console, "warn").mockImplementation(() => undefined);
    vi.stubGlobal("fetch", reply(body, status));
    countVisit();
    const { container } = render(<VisitCount />);
    expect(await visitCount()).toBeNull();
    expect(container).toBeEmptyDOMElement();
  });
});
