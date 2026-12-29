import { describe, expect, it } from "vitest";

import { CONSENT_ITEMS, CONSENT_STORAGE_KEY, CONSENT_VERSION, DISCLAIMER_POINTS, DISCLAIMER_SHORT, KNOWN_STORAGE_KEYS, MATCH_PERMISSION_LABEL, clearLocalData, readConsent, writeConsent } from "./privacy";

function storage(seed: Record<string, string> = {}, enumerable = true) {
  const values = new Map(Object.entries(seed));
  const base = { getItem: (key: string) => values.get(key) ?? null, setItem: (key: string, value: string) => { values.set(key, value); }, removeItem: (key: string) => { values.delete(key); } };
  return { values, store: enumerable ? { ...base, key: (index: number) => [...values.keys()][index] ?? null, get length() { return values.size; } } : base };
}

describe("consent record", () => {
  it("is given only for the current notice version", () => {
    const { store, values } = storage();
    expect(readConsent(store)).toBe(false);
    writeConsent(store);
    expect(values.get(CONSENT_STORAGE_KEY)).toBe(CONSENT_VERSION);
    expect(readConsent(store)).toBe(true);
    values.set(CONSENT_STORAGE_KEY, "privacy-notice-older");
    expect(readConsent(store)).toBe(false);
  });

  it("fails closed when storage is unavailable", () => {
    const broken = { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } };
    expect(readConsent(broken)).toBe(false);
    expect(readConsent(undefined)).toBe(false);
    expect(() => writeConsent(broken)).not.toThrow();
  });
});

describe("clearLocalData", () => {
  it("removes every jyotai- key from every storage and nothing else", () => {
    const local = storage({ "jyotai-theme": "dark", "jyotai-show-provisional": "on", [CONSENT_STORAGE_KEY]: CONSENT_VERSION, "jyotai-future-key": "x", "other-app": "kept" });
    const session = storage({ "jyotai-session": "y" });
    const removed = clearLocalData([local.store, session.store]);
    expect([...local.values.keys()]).toEqual(["other-app"]);
    expect([...session.values.keys()]).toEqual([]);
    expect(removed).toEqual(expect.arrayContaining([...KNOWN_STORAGE_KEYS, "jyotai-future-key", "jyotai-session"]));
  });

  it("removes the known keys from a storage that cannot list its keys", () => {
    const local = storage({ "jyotai-theme": "dark", [CONSENT_STORAGE_KEY]: CONSENT_VERSION, "other-app": "kept" }, false);
    clearLocalData([local.store]);
    expect([...local.values.keys()]).toEqual(["other-app"]);
  });

  it("tolerates missing or throwing storage", () => {
    const broken = { removeItem: () => { throw new Error("blocked"); } };
    expect(() => clearLocalData([undefined, broken])).not.toThrow();
  });
});

describe("notice and disclaimer wording", () => {
  it("states what is used, why, how long and who else receives it", () => {
    expect(CONSENT_ITEMS.map((item) => item.term)).toEqual(["What is used", "Why", "How long it is kept", "Who else receives it", "What AstroAtul does not do", "Links to WhatsApp and email"]);
    // NEXT-V170: they open on the reader's device; nothing is stored.
    const links = CONSENT_ITEMS.find((item) => item.term === "Links to WhatsApp and email")?.detail;
    expect(links).toContain("on your own device");
    expect(links).toContain("no birth details in it, sends nothing itself and keeps nothing");
    expect(CONSENT_ITEMS.find((item) => item.term === "How long it is kept")?.detail).toContain("deleted after 30 minutes");
  });

  it("covers the other person's details for a match: used, kept in the tab, cleared on deletion", () => {
    const text = CONSENT_ITEMS.map((item) => item.detail).join(" ");
    expect(text).toContain("the other person's date, time and place of birth");
    expect(text).toContain("only with their permission");
    expect(CONSENT_ITEMS.find((item) => item.term === "How long it is kept")?.detail).toContain("which also clears the other person's details");
    expect(MATCH_PERMISSION_LABEL).toContain("permission");
  });

  it("covers interpretation, advice and a child's sex", () => {
    expect(DISCLAIMER_SHORT).toContain("interpretive");
    expect(DISCLAIMER_SHORT).toContain("no medical, legal or financial advice");
    expect(DISCLAIMER_SHORT).toContain("does not predict a child's sex");
    expect(DISCLAIMER_POINTS.join(" ")).toContain("Tele-MANAS on 14416");
  });
});
