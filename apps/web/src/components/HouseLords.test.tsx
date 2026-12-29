import { render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "../lib/api";
import type { BirthInput, HouseLordsResponse } from "../lib/contracts";
import { setCurrentLanguage } from "../lib/i18n";
import { HouseLordsList, HouseLordsSection } from "./HouseLords";

const LABEL = "Owner-approved, not independently certified";
const response = (): HouseLordsResponse => ({
  response_version: "house-lords-v1",
  readings_release: "jyotish.house-lords@v1",
  lead: "Each house of your birth chart has a lord.",
  note: "The readings come from one chapter.",
  lords: Array.from({ length: 12 }, (_, index) => ({
    house: index + 1,
    planet: "mars",
    placement_house: 8,
    heading: `Your lord ${index + 1}, Mars, is in the 8th house.`,
    readings: index === 0 ? [{ kind: "house_lord", reading_id: "bphs.a", text: "A reading of the first lord.", label: LABEL }, { kind: "reading", reading_id: "bphs.b", text: "Another reading.", label: "Reviewed by Pandit Shastri", reviewed_on: "23 Dec 2026" }] : [],
    ...(index === 0 ? {} : { note: "No approved reading" }),
  })),
});

afterEach(() => { vi.restoreAllMocks(); setCurrentLanguage("en"); });

describe("HouseLords (NEXT-V160)", () => {
  it("lists the twelve lords in order, each reading with its label, and says where there is none", () => {
    render(<HouseLordsList result={response()} />);
    const lords = document.querySelectorAll<HTMLElement>(".house-lord");
    expect([...lords].map((lord) => lord.dataset.house)).toEqual(Array.from({ length: 12 }, (_, index) => String(index + 1)));
    const first = within(lords[0]);
    expect(first.getByText("A reading of the first lord.")).toBeInTheDocument();
    expect(first.getByText(LABEL)).toBeInTheDocument();
    expect(first.getByText("Reviewed by Pandit Shastri · 23 Dec 2026")).toBeInTheDocument();
    expect(first.queryByText("No approved reading")).not.toBeInTheDocument();
    expect(within(lords[1]).getByText("No approved reading")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "What the review labels mean" })).toHaveAttribute("href", "#about-review-labels");
  });

  it("asks the API once for the birth, and says so when it is unavailable", async () => {
    const birth = { birth_date: "1990-01-15" } as BirthInput;
    const spy = vi.spyOn(api, "houseLords").mockResolvedValue(response());
    const { unmount } = render(<HouseLordsSection birth={birth} />);
    expect(screen.getByText("Finding your house lords…")).toBeInTheDocument();
    await waitFor(() => expect(document.querySelectorAll(".house-lord")).toHaveLength(12));
    expect(spy).toHaveBeenCalledExactlyOnceWith(birth);
    unmount();
    spy.mockResolvedValue({} as HouseLordsResponse);
    render(<HouseLordsSection birth={birth} />);
    expect(await screen.findByRole("status")).toHaveTextContent("Your house lords are temporarily unavailable.");
  });

  it("has its headings and status lines in Hindi", async () => {
    setCurrentLanguage("hi");
    vi.spyOn(api, "houseLords").mockResolvedValue(response());
    render(<HouseLordsSection birth={{} as BirthInput} />);
    expect(screen.getByRole("heading", { name: "आपके भावों के स्वामी" })).toBeInTheDocument();
    expect(await screen.findByText("एस्ट्रोअतुल के संचालक द्वारा अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं")).toBeInTheDocument();
  });
});
