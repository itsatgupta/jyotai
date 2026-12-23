// @vitest-environment node
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

// NEXT-HINDI-01: the cause of the match form's intermittently transparent inputs in the contrast
// audit (NEXT-VARGAS-01). The reduced-motion rule set `transition-duration: .01ms` on every element;
// with the default `transition-property: all` that turned every style change into a transition, and
// a colour transition reads its start value until a frame runs it (the number inputs'
// -webkit-text-fill-color one often outlasted two frames). Reduced motion now removes transitions.
const srcDir = join(fileURLToPath(new URL(".", import.meta.url)), "..");

function cssFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return cssFiles(path);
    return path.endsWith(".css") ? [path] : [];
  });
}

describe("reduced motion", () => {
  it("removes transitions instead of shortening them, so no change becomes a transition", () => {
    const blocks = cssFiles(srcDir).flatMap((file) =>
      [...readFileSync(file, "utf8").matchAll(/@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)\s*\{([\s\S]*?\})\s*\}/g)].map((m) => ({ file, body: m[1] })),
    );
    expect(blocks.length).toBeGreaterThan(0);
    for (const { file, body } of blocks) expect(body, file).not.toMatch(/transition-duration\s*:/);
    const global = blocks.filter(({ body }) => /\*\s*,\s*\*:{1,2}before/.test(body));
    expect(global.length).toBe(2);
    for (const { file, body } of global) expect(body, file).toMatch(/transition\s*:\s*none\s*!important/);
  });
});
