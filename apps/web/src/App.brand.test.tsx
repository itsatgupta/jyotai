import { readFileSync } from "node:fs";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import App from "./App";
import { setCurrentLanguage } from "./lib/i18n";
import { SITE_URL } from "./lib/site";
import { installStorage } from "./test/storage";
import { WORDMARK_BOX, WORDMARK_RATIO } from "./lib/wordmark";

// NEXT-V181: the name is the first thing seen, and the home page speaks plainly.
beforeEach(() => { installStorage(); window.location.hash = ""; });
afterEach(() => { cleanup(); setCurrentLanguage("en"); window.location.hash = ""; });

describe("the brand and the home page", () => {
  it("shows the wordmark in the header, the large name above the tagline and the plain sentences", () => {
    render(<App />);
    expect(document.querySelector(".preview-brand svg")).not.toBeNull();
    expect(document.querySelector(".preview-brand img")).toBeNull();
    const name = document.querySelector(".hero-name") as HTMLElement;
    expect(name).toHaveTextContent("AstroAtul");
    expect(name.compareDocumentPosition(screen.getByRole("heading", { level: 1 })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByText("Free Vedic birth chart, Dasha periods and readings, in English and Hindi, explained in simple words.")).toBeInTheDocument();
    expect(screen.getByText("Calculated from your birth details; readings come from approved classical texts.")).toBeInTheDocument();
    expect(document.body).not.toHaveTextContent(/luminous home|PERSONAL ATLAS|WELCOME|Lahiri/);
    expect(document.title).toBe("AstroAtul · Free Vedic birth chart");
  });

  it("does the same in Hindi", () => {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /हिंदी|हिन्दी/ }));
    expect(document.querySelector(".hero-name")).toHaveTextContent("एस्ट्रोअतुल");
    expect(screen.getByText(/^निःशुल्क वैदिक जन्म कुंडली, दशा-अवधियाँ/)).toBeInTheDocument();
    expect(screen.getByText(/^गणना आपके जन्म-विवरण से होती है/)).toBeInTheDocument();
    expect(document.title).toBe("AstroAtul · निःशुल्क वैदिक जन्म कुंडली");
  });

  it("turns the decorative zodiac wheel in the hero, with a pause, in both languages (NEXT-V182)", () => {
    render(<App />);
    const wheel = document.querySelector(".brand-hero .orbit-art") as HTMLElement;
    expect(wheel).toHaveAccessibleName("Decorative zodiac wheel");
    expect(wheel).toHaveAccessibleDescription(/does not represent chart calculations/);
    expect(wheel).toHaveAttribute("data-auto-rotation", "playing");
    fireEvent.click(screen.getByRole("button", { name: "Pause automatic wheel rotation" }));
    expect(wheel).toHaveAttribute("data-auto-rotation", "paused");
    fireEvent.click(screen.getByRole("button", { name: /हिंदी|हिन्दी/ }));
    expect(wheel).toHaveAccessibleName("सजावटी राशिचक्र");
    expect(document.querySelector(".orbit-controls")?.textContent).not.toMatch(/[A-Za-z]/);
    for (const button of document.querySelectorAll(".orbit-controls button")) expect(button.getAttribute("aria-label")).not.toMatch(/[A-Za-z]/);
  });

  it("lists what you get after the hero, one icon a line, in both languages (NEXT-V183)", () => {
    render(<App />);
    const list = document.querySelector(".what-you-get") as HTMLElement;
    expect(screen.getByRole("region", { name: "What you get" })).toBe(list);
    expect(document.querySelector(".brand-hero")!.compareDocumentPosition(list) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(list.compareDocumentPosition(document.querySelector("#birth-profile")!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    const lines = () => [...list.querySelectorAll("li")].map((item) => item.textContent);
    expect(lines()).toEqual(["Career", "Marriage", "Wealth", "Property", "Children", "Education", "Kundli matching for two charts", "Yogas in your chart", "Transits for today or any date", "Your full Dasha timeline", "Your horoscope as a PDF to download", "In English and Hindi", "Free, with no ads"]);
    for (const item of list.querySelectorAll("li")) expect(item.querySelectorAll('svg[aria-hidden="true"]')).toHaveLength(1);
    fireEvent.click(screen.getByRole("button", { name: /हिंदी|हिन्दी/ }));
    expect(lines()).toHaveLength(13);
    expect(list.textContent!.replace("PDF", "")).not.toMatch(/[A-Za-z]/);
  });

  it("keeps the method on the About page, under the wordmark", async () => {
    window.location.hash = "#about";
    render(<App />);
    expect(await screen.findByRole("heading", { name: "About, privacy and disclaimer" })).toBeInTheDocument();
    expect(document.querySelector(".about-wordmark")).not.toBeNull();
    const about = document.querySelector(".about-page") as HTMLElement;
    for (const word of [/Vedic/, /sidereal/i, /Lahiri/, /whole[- ]sign/i, /Vimshottari/]) expect(about).toHaveTextContent(word);
    expect(document.title).toBe("AstroAtul · About");
  });

  it("gives 20 px of letters in 28 px of box, and a share image with the name", () => {
    expect((28 * 168) / WORDMARK_BOX.height).toBeGreaterThanOrEqual(20);
    expect(WORDMARK_RATIO).toBeGreaterThan(8);
    const html = readFileSync("index.html", "utf8");
    expect(html).toContain("<title>AstroAtul · ");
    // NEXT-DOMAIN: one address, wherever the app is served from; its own files stay relative.
    expect(html).toContain(`<link rel="canonical" href="${SITE_URL}/" />`);
    expect(html).toContain(`<meta property="og:url" content="${SITE_URL}/" />`);
    for (const name of ['property="og:image"', 'name="twitter:image"']) expect(html).toContain(`<meta ${name} content="${SITE_URL}/brand/astroatul-share.jpg" />`);
    expect(html).not.toContain("vercel.app");
    expect(html.match(/(?:src|href)="(?!\/)[^"]*"/g)).toEqual([`href="${SITE_URL}/"`]);
    for (const file of ["astroatul-share.jpg", "astroatul-wordmark-on-dark.svg", "astroatul-wordmark-on-light.svg"]) expect(readFileSync(`public/brand/${file}`).length).toBeGreaterThan(300);
  });
});
