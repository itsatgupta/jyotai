import { describe, expect, it, vi } from "vitest";

import { PREVIEW_CHOICE_STORAGE_KEY, PREVIEW_EXPLAINER_HEADER, PREVIEW_HEADER, PREVIEW_STORAGE_KEY, capturePreviewToken, previewHeaders, readPreviewChoice, readPreviewToken } from "./preview";
import { clearLocalData } from "./privacy";

// A test value with the server's shape (32+ URL-safe characters), not a secret.
const TOKEN = "preview-A1b2C3d4A1b2C3d4A1b2C3d4A1b2C3d4";

function memory(seed: Record<string, string> = {}) {
  const values = new Map(Object.entries(seed));
  return { values, getItem: (key: string) => values.get(key) ?? null, setItem: (key: string, value: string) => { values.set(key, value); }, removeItem: (key: string) => { values.delete(key); }, key: (index: number) => [...values.keys()][index] ?? null, get length() { return values.size; } };
}

function at(href: string) {
  const history = { state: { kept: true }, replaceState: vi.fn() };
  return { location: { href }, history };
}

describe("owner preview token (NEXT-EXPLAIN-PREVIEW)", () => {
  it("stores a well-formed ?preview= token and removes it from the address bar", () => {
    const storage = memory();
    const { location, history } = at(`https://jyotai.example/?preview=${TOKEN}&lang=en#ask-jyotishai`);
    expect(capturePreviewToken(location, history, storage)).toBe(true);
    expect(storage.values.get(PREVIEW_STORAGE_KEY)).toBe(TOKEN);
    expect(history.replaceState).toHaveBeenCalledWith({ kept: true }, "", "/?lang=en#ask-jyotishai");
    expect(JSON.stringify(history.replaceState.mock.calls)).not.toContain(TOKEN);
  });

  it("removes a malformed value from the address bar without storing it", () => {
    for (const bad of ["short", "x".repeat(31), `${"a".repeat(40)}/`, `${"a".repeat(40)} b`, "a".repeat(257)]) {
      const storage = memory();
      const { location, history } = at(`https://jyotai.example/?preview=${encodeURIComponent(bad)}`);
      expect(capturePreviewToken(location, history, storage)).toBe(false);
      expect(storage.values.size).toBe(0);
      expect(history.replaceState).toHaveBeenCalledWith({ kept: true }, "", "/");
    }
  });

  it("changes nothing without the parameter, and keeps a token stored earlier", () => {
    const empty = at("https://jyotai.example/#about");
    expect(capturePreviewToken(empty.location, empty.history, memory())).toBe(false);
    expect(empty.history.replaceState).not.toHaveBeenCalled();
    const stored = at("https://jyotai.example/");
    expect(capturePreviewToken(stored.location, stored.history, memory({ [PREVIEW_STORAGE_KEY]: TOKEN }))).toBe(true);
  });

  it("sends the header only while a well-formed token is stored", () => {
    expect(previewHeaders(memory())).toEqual({});
    expect(previewHeaders(memory({ [PREVIEW_STORAGE_KEY]: "tampered" }))).toEqual({});
    expect(readPreviewToken(memory({ [PREVIEW_STORAGE_KEY]: "tampered" }))).toBeNull();
    expect(previewHeaders(memory({ [PREVIEW_STORAGE_KEY]: TOKEN }))).toEqual({ [PREVIEW_HEADER]: TOKEN });
  });

  it("is cleared by Delete my data with every other jyotai- key", () => {
    const storage = memory({ [PREVIEW_STORAGE_KEY]: TOKEN, "unrelated-site-key": "kept" });
    expect(clearLocalData([storage])).toContain(PREVIEW_STORAGE_KEY);
    expect([...storage.values.keys()]).toEqual(["unrelated-site-key"]);
    expect(previewHeaders(storage)).toEqual({});
  });
});

describe("preview explainer choice (NEXT-PLAINWORDS-01)", () => {
  it("the token alone asks for the deterministic panel; ?explainer=llm adds the live-AI choice", () => {
    const storage = memory();
    const first = at(`https://jyotai.example/?preview=${TOKEN}`);
    capturePreviewToken(first.location, first.history, storage);
    expect(previewHeaders(storage)).toEqual({ [PREVIEW_HEADER]: TOKEN });
    const llm = at("https://jyotai.example/?explainer=llm#ask");
    expect(capturePreviewToken(llm.location, llm.history, storage)).toBe(true);
    expect(llm.history.replaceState).toHaveBeenCalledWith({ kept: true }, "", "/#ask");
    expect(readPreviewChoice(storage)).toBe(true);
    expect(previewHeaders(storage)).toEqual({ [PREVIEW_HEADER]: TOKEN, [PREVIEW_EXPLAINER_HEADER]: "llm" });
    const panel = at("https://jyotai.example/?explainer=panel");
    capturePreviewToken(panel.location, panel.history, storage);
    expect(readPreviewChoice(storage)).toBe(false);
    expect(previewHeaders(storage)).toEqual({ [PREVIEW_HEADER]: TOKEN });
  });

  it("never sends the live-AI choice without a token, and Delete my data clears it", () => {
    const storage = memory({ [PREVIEW_CHOICE_STORAGE_KEY]: "llm" });
    expect(previewHeaders(storage)).toEqual({});
    storage.values.set(PREVIEW_STORAGE_KEY, TOKEN);
    expect(clearLocalData([storage])).toEqual(expect.arrayContaining([PREVIEW_STORAGE_KEY, PREVIEW_CHOICE_STORAGE_KEY]));
    expect(previewHeaders(storage)).toEqual({});
  });
});
