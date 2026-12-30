// NEXT-V180: the "In short" summary and the "Personal consultation" section. Synthetic data only.
import { render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { api } from "../lib/api";
import { setCurrentLanguage, t } from "../lib/i18n";
import * as site from "../lib/site";
import type { SiteContacts } from "../lib/site";
import { context } from "../test/appFixtures";
import { Consultation } from "./Consultation";
import { InShort } from "./InShort";
import { Workspace } from "./Workspace";

let contacts: SiteContacts = { whatsapp: "", consultEmail: "", feedbackEmail: "" };
vi.mock("../lib/site", async (original) => ({ ...(await original<typeof site>()), siteContacts: () => contacts }));
afterEach(() => { contacts = { whatsapp: "", consultEmail: "", feedbackEmail: "" }; setCurrentLanguage("en"); vi.restoreAllMocks(); });

describe("In short", () => {
  it("shows the API's sentences under one heading, and nothing without them", () => {
    const { container, rerender } = render(<InShort sentences={["One fact.", "Another fact."]} section="yogas" />);
    expect(screen.getByRole("group", { name: "In short" })).toHaveTextContent("One fact. Another fact.");
    rerender(<InShort sentences={[]} section="yogas" />);
    expect(container).toBeEmptyDOMElement();
  });
  it("is asked for once and stands at the top of the chart; the chart stands without it", async () => {
    const asked = vi.spyOn(api, "inShort").mockResolvedValue({ chart: ["This chart shows a sample.", "It has facts."], dasha: ["A period runs.", "It is calculated."] });
    const { container, rerender } = render(<Workspace context={context} asOf={context.normalized_as_of_utc} active="Overview" onActiveChange={() => undefined} />);
    // NEXT-POLISH: its place is kept from the first render, so nothing moves when it arrives.
    expect(container.querySelector(".overview")?.firstElementChild).toHaveAttribute("aria-busy", "true");
    expect(container.querySelectorAll(".in-short-late [data-room]")).toHaveLength(2);
    await waitFor(() => expect(container.querySelector('[data-in-short="chart"]')).not.toBeNull());
    expect(container.querySelector("[aria-busy]")).toBeNull();
    expect(container.querySelectorAll(".in-short-late [data-room]")).toHaveLength(2);
    expect(container.querySelector(".overview")?.firstElementChild).toHaveAttribute("data-in-short", "chart");
    expect(container.querySelector('[data-in-short="dasha"]')).toHaveTextContent("A period runs.");
    rerender(<Workspace context={context} asOf={context.normalized_as_of_utc} active="Dasha" onActiveChange={() => undefined} />);
    expect(asked).toHaveBeenCalledTimes(1);
  });
  it("keeps the same place when the summary cannot be had, and says so", async () => {
    vi.spyOn(api, "inShort").mockRejectedValue(new Error("down"));
    const { container } = render(<Workspace context={context} asOf={context.normalized_as_of_utc} active="Overview" onActiveChange={() => undefined} />);
    await waitFor(() => expect(container.querySelector("[aria-busy]")).toBeNull());
    const box = container.querySelector(".overview")?.firstElementChild;
    expect(box).toHaveTextContent("Unavailable");
    expect(box?.querySelector("[data-room]")).not.toBeNull();
  });
});

describe("Personal consultation", () => {
  it("is a human service, apart from the app's answers, and says so when no contact is set", () => {
    render(<Consultation id="x" />);
    const section = screen.getByRole("region", { name: "Personal consultation" });
    expect(section).toHaveTextContent(site.CONSULTATION_OFFER);
    expect(section).toHaveTextContent(site.CONSULTATION_APART);
    expect(section).toHaveTextContent(site.CONSULTATION_NO_CONTACT);
    expect(within(section).queryByRole("link")).toBeNull();
  });
  it("links to the owner's contacts when they are set, in Hindi too", () => {
    contacts = { whatsapp: "+91 90000 00000", consultEmail: "consult@example.org", feedbackEmail: "" };
    setCurrentLanguage("hi");
    render(<Consultation id="x" />);
    expect(screen.getAllByRole("link")).toHaveLength(2);
    expect(screen.queryByText(t(site.CONSULTATION_NO_CONTACT))).toBeNull();
    for (const text of [site.CONSULTATION_OFFER, site.CONSULTATION_APART, site.TAGLINE]) expect(t(text)).not.toBe(text);
  });
  it("shows the poster once on the home page, in its own section only", () => {
    const { container } = render(<App />);
    const posters = [...container.querySelectorAll("img")].filter((img) => img.getAttribute("src")?.includes("poster"));
    expect(posters).toHaveLength(1);
    expect(posters[0].closest("section")).toHaveAttribute("id", "personal-consultation");
  });
});
