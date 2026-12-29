// @vitest-environment node
// NEXT-HINDI-01: the language helpers, and every text the web shows through t() has its Hindi.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, describe, expect, it } from "vitest";

import { HINDI } from "./hindi";
import { formatDate, nakshatraName, ordinalLabel, planetName, readLanguage, setCurrentLanguage, signName, t, tf, withLanguage, writeLanguage } from "./i18n";
import { CONSENT_ITEMS, DISCLAIMER_POINTS, KNOWN_STORAGE_KEYS, clearLocalData } from "./privacy";
import { DOMAIN_SECTION_HEADINGS, SECTION_HEADINGS } from "../components/sectionHeadings";
import { VARGA_COLUMNS } from "../components/Vargas";
import { FEATURES, LIFE_AREAS } from "./site";

const srcDir = join(fileURLToPath(new URL(".", import.meta.url)), "..");
function sourceFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return sourceFiles(path);
    return /\.tsx?$/.test(name) && !/\.test\./.test(name) && name !== "hindi.ts" ? [path] : [];
  });
}

/** Every string literal inside each t(…) / tf(…)'s first argument (nested ternaries included). */
function translatedLiterals(source: string): string[] {
  const found: string[] = [];
  for (const match of source.matchAll(/\bt[f]?\(/g)) {
    const index = match.index + match[0].length - 1;
    let depth = 0, end = index;
    for (; end < source.length; end += 1) {
      const char = source[end];
      if (char === "(") depth += 1;
      else if (char === ")") { depth -= 1; if (depth === 0) break; }
      else if (char === "," && depth === 1) break;
    }
    for (const literal of source.slice(index, end).matchAll(/"((?:[^"\\]|\\.)*)"/g)) found.push(JSON.parse(`"${literal[1]}"`));
  }
  return found;
}

describe("language helpers", () => {
  afterEach(() => setCurrentLanguage("en"));

  it("reads and writes the choice, and English removes the key", () => {
    const store = new Map<string, string>();
    const storage = { getItem: (key: string) => store.get(key) ?? null, setItem: (key: string, value: string) => { store.set(key, value); }, removeItem: (key: string) => { store.delete(key); } };
    expect(readLanguage(storage)).toBe("en");
    writeLanguage("hi", storage);
    expect(readLanguage(storage)).toBe("hi");
    writeLanguage("en", storage);
    expect(store.has("jyotai-language")).toBe(false);
  });

  it("is one of the keys Delete my data removes", () => {
    expect(KNOWN_STORAGE_KEYS).toContain("jyotai-language");
    const removed: string[] = [];
    clearLocalData([{ removeItem: (key: string) => { removed.push(key); } }]);
    expect(removed).toContain("jyotai-language");
  });

  it("translates only in Hindi, with values filled in", () => {
    expect(t("Overview")).toBe("Overview");
    expect(withLanguage({ a: 1 })).toEqual({ a: 1 });
    setCurrentLanguage("hi");
    expect(t("Overview")).toBe("सारांश");
    expect(t("A text the dictionary lacks")).toBe("A text the dictionary lacks");
    expect(tf("{year} at a glance", { year: 2027 })).toBe("2027 एक नज़र में");
    expect(withLanguage({ a: 1 })).toEqual({ a: 1, language: "hi" });
  });

  it("names planets, signs and nakshatras, ordinals and dates in Hindi with Western digits", () => {
    setCurrentLanguage("hi");
    expect([planetName("jupiter"), signName("scorpio"), nakshatraName("purva_ashadha")]).toEqual(["बृहस्पति", "वृश्चिक", "पूर्वाषाढ़ा"]);
    expect([1, 2, 3, 4, 5, 6, 10].map(ordinalLabel)).toEqual(["1ला", "2रा", "3रा", "4था", "5वाँ", "6ठा", "10वाँ"]);
    expect(formatDate(new Date("2027-06-03T12:00:00Z"), "UTC")).toBe("3 जून 2027");
    setCurrentLanguage("en");
    expect([planetName("jupiter"), ordinalLabel(10), formatDate(new Date("2027-06-03T12:00:00Z"), "UTC")]).toEqual(["Jupiter", "10th", "Jun 3, 2027"]);
  });
});

describe("the Hindi dictionary", () => {
  it("has every text the web shows through t()", () => {
    const missing = new Set<string>();
    for (const file of sourceFiles(srcDir)) {
      for (const literal of translatedLiterals(readFileSync(file, "utf8"))) {
        if (!/[A-Za-z]{2}/.test(literal) || /^[a-z_-]+$|^[A-Z_]+$|^D\d+$/.test(literal)) continue; // codes, not texts
        if (!(literal in HINDI)) missing.add(literal);
      }
    }
    expect([...missing]).toEqual([]);
  });

  it("has the headings, columns, consent and disclaimer texts the web passes to t()", () => {
    const dynamic = [
      ...Object.values(SECTION_HEADINGS),
      ...Object.values(DOMAIN_SECTION_HEADINGS).flatMap((headings) => Object.values(headings ?? {})),
      ...VARGA_COLUMNS,
      ...CONSENT_ITEMS.flatMap((item) => [item.term, item.detail]),
      ...DISCLAIMER_POINTS,
      ...LIFE_AREAS,
      ...FEATURES,
    ];
    expect(dynamic.filter((text) => !(text in HINDI))).toEqual([]);
  });

  it("writes Western digits only", () => {
    expect(Object.values(HINDI).filter((value) => /[०-९]/.test(value))).toEqual([]);
  });
});
