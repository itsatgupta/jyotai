// @vitest-environment node
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

// NEXT-TAP: a tap showed the browser's own light blue (seen in the ad clips), because no style set
// a tap colour or a pressed state. What a tap looks like was measured in the browser (HANDOVER);
// these guards keep the rules in place.
const src = join(fileURLToPath(new URL(".", import.meta.url)), "..");
const css = readFileSync(join(src, "theme", "components.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
const pressed = [...css.matchAll(/([^{}]*:active[^{}]*)\{([^}]*)\}/g)].map(([, selector, body]) => ({ selector, body }));

describe("a pressed control", () => {
  it("never shows the browser's own tap colour", () => {
    expect(css).toMatch(/:root\s*\{\s*-webkit-tap-highlight-color:\s*transparent;\s*\}/);
  });

  it("gets the theme's wash instead, on every kind of control", () => {
    for (const control of ["button", "a", "summary", "select"]) expect(pressed[0].selector).toMatch(new RegExp(`[(\\s]${control}[,)]`));
    expect(pressed.map(({ body }) => body.match(/var\((--[a-z-]+)\)/)?.[1])).toEqual(["--ui-press", "--ui-press-strong"]);
  });

  it("leaves the focus ring alone", () => {
    for (const { body } of pressed) expect(body).not.toMatch(/outline/);
  });

  it("listens for touches, without which Safari on iPhones shows no pressed state", () => {
    expect(readFileSync(join(src, "main.tsx"), "utf8")).toMatch(/addEventListener\("touchstart", .*passive: true/);
  });
});
