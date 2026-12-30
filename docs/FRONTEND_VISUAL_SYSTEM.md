# Frontend visual system

## Colour system (NEXT-UI-AMBER, 2026-11-24)

Saffron, amber and gold are the primary accent (sunrise, temple brass, diya light) and the colour
of every action: buttons, focus rings, links, chips. Indigo is depth and background. Violet/indigo
is a deliberate secondary accent (NEXT-UI-VIOLET-01, 2026-11-26), limited to the uses listed in
"Where violet is allowed" below. Turquoise is used sparingly.

### Where violet is allowed (NEXT-UI-VIOLET-01)

Allowed:

- **Planet and sign tiles**: the profile strip (Ascendant, Moon sign), D1 planet cards, transit
  cards and Dasha lord chips. Dark theme: a deep violet-to-indigo gradient
  (`--ui-violet-tile-from` → `--ui-violet-tile-to`). Light theme: a soft violet-100/200 tile. Each
  tile has a thin ring in the planet's `--planet-*` hue (the Lagna tile uses amber
  `--ui-accent-text`) and a soft inner glow (`--ui-violet-glow`). Since NEXT-UI-VIOLET-02 each
  tile holds a filled **orb** in the planet's hue (`--planet-orb-*`; radial gradient with a soft
  highlight top-left and a shaded rim, a 1px ring and a glow in the hue) with the glyph in dark
  ink (`--ui-orb-ink`) on it: the violet tile of NEXT-UI-VIOLET-01 combined with the colour orb
  of NEXT-UI-AMBER.
- **Section-header accent bars** in answers (3px `--ui-violet` bar on each
  `.consultation-section > h4`) and the violet-tinted, violet-bordered "at a glance" box.
- **The active sidebar/nav item** (`--ui-violet-soft` wash, 3px `--ui-violet` marker, violet
  icon). Hover uses a lighter wash.
- **The decorative wheel's halo** (violet-500 stop at 26% opacity).
- **Card hover and selected borders/rings** (`--ui-violet-line`, `--ui-violet-wash` ring on
  planet cards and transit cards). A selected planet card keeps its planet-hue border.
- **Subtle background gradients behind the hero and the profile strip** (`--ui-violet-wash`;
  inset violet glow on the indigo hero).
- **Card tint layers** (`--ui-violet-card-tint` on planet and transit cards). Answer cards get
  the amber tint `--ui-card-tint` instead.

- **The press of an amber button** (NEXT-TAP): a violet-700 tint (`--ui-press-strong`) for the
  moment it is pressed. Every other pressed control gets the amber wash `--ui-press`.

Not allowed: body or paragraph text; primary buttons or any other action colour (buttons, focus,
links stay amber/saffron); the provisional badge and provisional panel (amber, so they stay
distinct); large flat violet fills (violet only appears as tiles, thin bars, borders, rings,
low-alpha tints and gradients).

**Glyphs are inline SVG** (NEXT-UI-VIOLET-02, `components/AstroGlyph.tsx`): the nine grahas and
twelve signs are drawn on one 24-unit grid with one stroke weight (1.9, round caps and joins) in
`currentColor`, so no OS symbol font or colour-emoji renderer is involved and every platform
draws the same shapes. `GlyphTile` renders tile → orb → glyph; `AstroGlyph` alone is used inline
(planet table, chart Ascendant line, the sign on transit cards). An unknown body or sign gets a
four-point star. The only text glyphs left are the decorative hero wheel's zodiac signs (SVG
`<text>`, aria-hidden artwork, below). Tiles have fixed sizes (geometry in
`theme/accent-geometry.css`, colours in `theme/components.css`); the orb is 80% of the tile and
the glyph 60% of the orb.

**Layout changes (deliberate):** NEXT-UI-VIOLET-01 gave transit cards and Dasha lord rows a fixed
tile in place of the 1.8 rem glyph and added 0.6rem left padding to answer section headers for
the bar. NEXT-UI-VIOLET-02 sizes, so the glyph reads at 390 px: D1 planet tiles 56 / 50 / 46 px
(1440 / ≤820 / ≤600; were 56 / 46 / 37), transit and Dasha tiles 3 rem (2.75 rem at ≤600px; were
2.6–2.75 / 2.3–2.4 rem), profile-strip sign tiles 34px (32px on phones; were 30 / 26px). At
390 px the D1 glyph is 21px wide (it was a 23px symbol-font character in a 37px tile).

All colour lives in design tokens. `apps/web/src/theme/tokens.css` is the only file allowed to
contain colour literals; every stylesheet and component uses `var(--…)`. Two layers:

1. **Primitives**, fixed ramps: `indigo`, `amber`, `saffron`, `maroon`, `turquoise`, `violet`,
   `parchment` (warm neutrals), plus `rose` and `sage` (planet hues only).
2. **Semantics**, `--ui-*` and `--planet-*`, with light values on `:root` /
   `[data-theme="light"]` / `[data-preview-theme="light"]` and dark values on the dark
   selectors. The app shell's `--bg`, `--surface`, `--text`, `--muted`, `--gold`, `--violet`,
   `--teal`, `--chart-*` and planet tones resolve to these.

`apps/web/src/theme/components.css` is imported last and assigns semantic colours to key
components (primary buttons, chips, composer, question bubble, Dasha periods, wheel, chart-room
labels). It sets colour, background, border colour, shadow and outline only, never layout.

| Primitive ramp | Steps |
| --- | --- |
| `--indigo` | `950` #070a1c · `900` #0c1030 · `850` #11163c · `800` #181d4b · `700` #252b62 · `600` #353c7b · `500` #4c5390 · `400` #6c73a9 · `300` #959bc5 · `200` #c1c4df · `100` #e2e4f0 · `50` #f1f2f8 |
| `--amber` | `50` #fff8e6 · `100` #fdedc7 · `200` #f9dc98 · `300` #f4c566 · `400` #eeae3d · `500` #d9941f · `600` #b87714 · `700` #8f5a10 · `800` #6a420f · `900` #44290a |
| `--saffron` | `50` #fff3e8 · `100` #fde1c8 · `200` #f9c495 · `300` #f4a35e · `400` #eb8634 · `500` #d26c1a · `600` #9e4c0f · `700` #86400f · `800` #5f2e0c |
| `--maroon` | `50` #fcf1ef · `100` #f6dcd8 · `200` #ebb5ae · `300` #db8a82 · `400` #c4625b · `500` #a3443f · `600` #842f30 · `700` #682227 · `800` #4b181d · `900` #2e0f13 |
| `--turquoise` | `50` #eafaf7 · `100` #c9f0ea · `200` #9be2d8 · `300` #66cfc2 · `400` #36b3a6 · `500` #1d958a · `600` #127870 · `700` #0d5d57 · `800` #0a433f |
| `--violet` | `50` #f6f3fa · `100` #ece7f4 · `200` #d8cfe8 · `300` #b3a5d1 · `400` #8f7fbb · `500` #6b5a98 · `600` #54467c · `700` #3a2f5c · `800` #2a2148 · `900` #1c1633 (50/400/600/800 added in NEXT-UI-VIOLET-01) |
| `--parchment` | `0` #fffdf8 · `50` #fcf7ec · `100` #f6eedc · `200` #ece0c6 · `300` #dccaa6 · `400` #bfa984 · `500` #93805f · `600` #655640 · `700` #514533 · `800` #362e22 · `900` #211c14 |
| `--rose`, `--sage` | rose `200` #e9a6bd · `600` #9b3f63; sage `200` #b4cf95 · `600` #56703c |

| Semantic token | Light | Dark |
| --- | --- | --- |
| `--ui-bg` / `--ui-bg-2` | parchment-50 #fcf7ec / parchment-100 #f6eedc | indigo-950 #070a1c / indigo-900 #0c1030 |
| `--ui-surface` / `--ui-surface-2` | parchment-0 #fffdf8 / parchment-100 #f6eedc | indigo-850 #11163c / indigo-800 #181d4b |
| `--ui-sidebar` | parchment-0 #fffdf8 | indigo-950 #070a1c |
| `--ui-text` | indigo-900 #0c1030 | parchment-50 #fcf7ec |
| `--ui-muted` | parchment-600 #655640 | 70% parchment-100 + indigo-300 (#d9d5d5) |
| `--ui-accent` / `--ui-accent-hover` | amber-400 #eeae3d / amber-300 #f4c566 | same |
| `--ui-accent-ink` (text on amber) | indigo-950 #070a1c | same |
| `--ui-accent-text` | saffron-600 #9e4c0f | amber-300 #f4c566 |
| `--ui-accent-deep` | maroon-600 #842f30 | amber-200 #f9dc98 |
| `--ui-accent-soft` | 16% amber-400 on surface | 14% amber-400 on surface |
| `--ui-secondary` | turquoise-700 #0d5d57 | turquoise-300 #66cfc2 |
| `--ui-focus` | saffron-600 #9e4c0f | amber-300 #f4c566 |
| `--ui-line` / `--ui-rule` | 20% parchment-700 / amber-300 | 14% amber-200 / 45% amber-400 |
| `--ui-chart-line` / `--ui-chart-fill` | parchment-500 / parchment-0 | parchment-400 / indigo-850 |
| `--ui-glow`, `--ui-card-tint`, `--ui-shadow` | amber 22% / amber 6% / parchment-800 12% | amber 28% / amber 4% / indigo-950 40% |
| `--ui-violet` (accent bars, nav marker) | violet-500 #6b5a98 | violet-300 #b3a5d1 |
| `--ui-violet-soft` (active nav wash) | 22% violet-300 on surface | 26% violet-500 on surface |
| `--ui-violet-line` (hover/selected borders) | 42% violet-500 | 48% violet-300 |
| `--ui-violet-wash` (hero/profile gradients, card rings) | 20% violet-300 | 24% violet-500 |
| `--ui-violet-card-tint` | 9% violet-300 | 9% violet-500 |
| `--ui-violet-tile-from` / `--ui-violet-tile-to` | violet-100 / violet-200 | violet-700 / indigo-850 |
| `--ui-orb-ink` / `--ui-orb-shade` / `--ui-orb-highlight` (glyph ink, orb rim, orb highlight; NEXT-UI-VIOLET-02) | indigo-950 / violet-700 / parchment-0 | same |
| `--planet-orb-*` (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu, Ascendant) | saffron-400, violet-200, maroon-300, turquoise-400, amber-400, rose-200, indigo-300, violet-400, sage-200, amber-300 | same (the light `--planet-*` are text colours, too dark under dark ink) |
| `--ui-violet-glow` (tile inner glow) | 75% parchment-0 | 30% violet-400 |
| `--ui-card-shadow` (card depth) | 10% violet-700 | 55% indigo-950 |
| `--planet-*` (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu) | saffron-600, violet-500, maroon-500, turquoise-600, amber-700, rose-600, indigo-500, violet-700, sage-600 | saffron-300, violet-200, maroon-300, turquoise-300, amber-300, rose-200, indigo-300, violet-300, sage-200 |

The decorative wheel's zodiac glyphs render as gold text (U+FE0E, `font-variant-emoji: text`,
a symbol-font stack); they are absolutely positioned SVG, so this cannot move layout. Since
NEXT-UI-VIOLET-01 the profile-strip and transit sign glyphs and every planet glyph use text
presentation too (see "Where violet is allowed").

**Layout unchanged.** `apps/web/scripts/visual/layout-diff.mjs` records every element's box,
font and padding. Production builds of `0cb1d08` and the NEXT-UI-AMBER result are identical on
home, chart and consultation at 1440 and 390 px, apart from the 12 wheel glyphs. (The dev
server orders CSS differently from the production bundle, e.g. the composer label is 21 px in
dev and 14.4 px in production; this predates NEXT-UI-AMBER.)

**Guards.** `src/theme/tokens.test.ts` fails on any hex, `rgb()`/`hsl()`-family function or named
colour outside `tokens.css`, on an undefined token, on a semantic token missing from either
theme, and if the HTML `theme-color` drifts from `--indigo-950`. `src/theme/contrast.test.ts`
checks every semantic text pair against WCAG AA (4.5:1; focus ring 3:1) in both themes. Since
NEXT-UI-VIOLET-01 it also checks `--ui-violet` at 3:1 on every surface, `--ui-text`/`--ui-muted` at
4.5:1 on `--ui-violet-soft`. Since NEXT-UI-VIOLET-02 it checks the dark glyph ink on every orb
(nine grahas and the Lagna): 4.5:1 on the highlight stop and on the hue, 3:1 on the shaded rim
(the old glyph-on-tile check went with the `--ui-violet-tile-ink` token).
`src/lib/glyphs.test.tsx` checks that all 21 glyphs are decorative SVG on the 24-unit grid with
the shared stroke, no per-shape stroke override and no text, and the tile → orb → glyph structure.

## Views

The D1, D9, and D10 diagrams read house, sign, and planet placements from the context response. Planet colors distinguish markers visually; the expandable house list gives the same placements in text. D9 and D10 remain factual displays.

The active Vimshottari view shows the supplied Mahadasha and Antardasha as nested periods, with progress calculated from their supplied timestamps. Calendar dates use the birth profile's IANA timezone. Exact timestamps remain available in the technical section. The progress bar is elapsed time, not a strength or outcome score.

Consultation cards display the supplied answer, calculated facts, reviewed wording, timing context, and limitations in that order. Claim and rule IDs remain available in expandable evidence. Clarification choices submit the actual approved claim IDs to the consultation endpoint. No interpretation is calculated in the browser.

When the backend supplies a multi-period Dasha follow-up, the conversation shows each supplied overlap as a readable period card with minute-level local timestamps. The unaltered reply, including exact UTC precision, remains in an expandable technical section.

## Visual acceptance status

**Rendered contrast audit (NEXT-UI-AMBER).** `apps/web/scripts/visual/contrast-audit.mjs` drives
headless Chromium through the synthetic profile below at 1440 × 900 and 390 × 844, in light and
dark, over the home page, the chart room and a Career consultation answer (every `<details>`
expanded). For each visible, unoccluded text element it screenshots the page with text made
transparent, samples the real background under the text box (gradients included), composites
the computed text colour and opacity, and compares the 10th-percentile ratio with WCAG AA
(4.5:1; 3:1 for large text). Disabled controls and `aria-hidden` decoration are exempt.
Result: **0 of 1,732** text elements below AA (minimum 4.52:1). The same audit on the previous
palette (`main` at `0cb1d08`): **241 of 1,730** below AA, including pale Dasha-card labels in
the light theme and an `!important` light-theme eyebrow colour leaking into dark.

**NEXT-UI-VIOLET-01 audit.** In this session's environment (Playwright 1.65.1, Chromium builds 1248
and 1217) the audit no longer reproduces 0 failures, even for unchanged `main`: `main` 35/1,736,
the branch 38/1,728 on 1248. The failing elements are the same 22 kinds on both (birth-form
labels, hero copy, sidebar captions), and many report impossible ratios (1.0:1 for cream text on
the indigo hero), so they are sampling artefacts. No failure touches an element this change
styles. For example, profile-strip text measures 5.0–6.8:1 on the violet wash. The 8 fewer checked
elements are the profile-strip sign glyphs, now `aria-hidden`. Getting the audit reliable again
was open (fixed in NEXT-UI-VIOLET-02, below). Screenshots: `docs/design/screenshots/next-ui-violet-01/{before,after}/`
(`home-`, `profile-`, `d1-`, `dasha-`, `transits-`, `career-`, `wealth-on-` × `1440`/`390` ×
`light`/`dark`; `apps/web/scripts/visual/violet.mjs`).

**NEXT-UI-VIOLET-02 audit (current method).** Why the pixel audit drifted: (1) in many frames the
text-hiding stylesheet had not applied when the screenshot was taken (the "transparent text"
frame still showed the text), so text pixels were read as the background, hence 1.0:1 for cream
text on the indigo hero and counts that changed run to run (the same code gave `main` 38, 53 and
pre-VIOLET-01 35, 33); a stylesheet `*{color:transparent!important}` also loses to more specific
`!important` rules; (2) content of a closed `<details>` keeps a layout box and passed the
occlusion test (an ancestor was hit), and Chrome skips its style updates; (3) the provisional
checkbox was counted as text ("on"); (4) samples covered the padding box, so a 3px accent bar or
the clipped part of a horizontal scroller could decide the result.

The audit now:

- runs only on the **pinned browser**, `apps/web/scripts/visual/audit-browser.json`:
  Playwright 1.65.1 with its bundled Chromium headless shell r1255 = **Chromium 159.0.8154.6**
  (`npm i --no-save playwright@1.65.1 pngjs && npx playwright install chromium-headless-shell`);
  any other version aborts unless `AUDIT_ANY_CHROMIUM=1`;
- computes the colour behind the text **from computed styles**: at up to 24 points inside the
  text's own line boxes (`Range.getClientRects()`; the content box for fields) it takes
  `document.elementsFromPoint()` with pointer-events forced on (decorative layers count) and
  composites, top-down until the first opaque layer, each layer's `background-color` at its
  effective opacity, inset box-shadows that geometrically cover the point (with and without, if
  blurred) and solid SVG fills. A point over a gradient, an image, an SVG paint server or a
  pseudo-element with a background is read from a screenshot instead, but only after every
  rendered element is verified transparent (inline `!important`, restored afterwards). Score:
  10th percentile over the points (worst candidate per point);
- skips content that is not rendered (`checkVisibility`), points where the element is clipped,
  and non-text inputs (checkbox, radio, range, colour, file);
- adds the **Wealth answer with the provisional toggle on** (open item 20) to home, chart room
  and Career consultation, at 1440 × 900 and 390 × 844, light and dark;
- plants a **canary** on every page (a known 1.39:1 text on a solid colour and on a gradient)
  and aborts unless both are measured to ±0.05 by the expected path and flagged;
- with `AUDIT_CROSSCHECK=1` also reads the verified pixel at every computed-style point. On this
  branch: 1,760 elements, no disagreement flips a result; for text under 6:1 the two methods
  agree within 0.25 (p95 0.09).

Results, production builds (`vite build` + `vite preview`), Chromium 159.0.8154.6:

| Build | Text elements | Below AA | Real failures |
| --- | --- | --- | --- |
| pre-VIOLET-01 (`5157f67`) | 2,560 | 0 | 0 |
| `main` = NEXT-UI-VIOLET-01 (`53017cc`) | 2,552 | 0 | 0 |
| NEXT-UI-VIOLET-02 | 2,552 | 0 | 0 (minimum 4.96:1, mobile light chart) |

The "3 extra" VIOLET-01 failures (35 → 38) were not a real difference: every failing element in
both runs was on the home view and came from frames where the text was still visible. With the
fixes the only selector failing on `main` but not before VIOLET-01 was
`aside.preview-sidebar > nav.sidebar-nav > a.nav-selected` at 390 px (2.13:1 dark, 3.13:1 light),
and it was a sampling error too: the active item is scrolled almost out of the horizontal nav, so
only its 3px violet bar was under the padding-box samples; its glyphs measure above AA. Line-box
sampling removed it. Before/after screenshots: `docs/design/screenshots/next-ui-violet-02/`
(`before/` = NEXT-UI-VIOLET-01, `after/`, `compare/` side by side; `profile-`, `d1-`,
`transits-`, `dasha-` × `1440`/`390` × `light`/`dark`; `apps/web/scripts/visual/violet02.mjs
<outDir> <beforeUrl> <afterUrl>`).

Before/after screenshots (synthetic data): `docs/design/screenshots/next-ui-amber/{before,after}/`,
`home-` and `consultation-` × `desktop`/`mobile` × `light`/`dark`. Regenerate with
`apps/web/scripts/visual/screenshots.mjs`. The scripts need the API and a web server running
and `npm i --no-save playwright pngjs`; set `CHROME_PATH` to use a local Chromium (the contrast
audit only accepts the pinned version). Audit and compare against production builds (`npm run
build && npx vite preview`, which keeps the `/api` proxy): the dev server orders CSS differently,
and several dev servers sharing one `node_modules/.vite` cache break each other. A person's
review on a real device (below) remains the acceptance step.

### Brand (NEXT-V180, NEXT-V181)

The header and the About page show the wordmark (`components/Wordmark.tsx`, drawn in `lib/wordmark.ts`; files made by `scripts/brand/wordmark.mjs`),
in `--ui-wordmark-from` and `--ui-wordmark-to`. Keep it at least 28 px high on a desktop and 22 px on a phone, with no box behind it.

The logo and poster are in `apps/web/public/brand/`; `src/brand.css` places them. The hero is dark in both themes (`--brand-night`) with the poster's
artwork behind it. `--amber-200` to `--amber-600` carry the brand's gold. The whole poster, with its taglines, is used only in `components/Consultation.tsx`
(tested). `scripts/visual/brand.mjs` checks the wordmark's size and contrast, the hero, the consultation section and each "In short" on phone and desktop, light and dark.

### Phone widths: no horizontal overflow (NEXT-CHILDREN-01, open item 21)

`node scripts/visual/overflow.mjs [baseUrl]` (API + Vite) checks the landing page, every
chart-room tab and the consultation view (a Children answer, provisional toggle on) at 360, 390
and 430 px, light and dark: the document may not be wider than the viewport, and the active nav
item must be scrolled into view. Before the fix every chart-room view overflowed (427 px at 390,
434 px at 430: the `.tablist` phone rule had `margin-right: -1rem`; the consultation toolbar did
not wrap at 360/390). Fixed: the tab list keeps to its container, the toolbar wraps below 600 px,
and the active nav item is scrolled into view (`App.tsx`). Result: 54/54 checks, 0 overflow.
Static guards: `src/theme/layout.test.ts`. Rendered contrast audit after the change: 0/2,494
text elements below AA (Chromium 159.0.8154.6).

### Mac screenshot and acceptance procedure

1. In `apps/api`, run `uv run uvicorn astrologer.main:app --host 127.0.0.1 --port 8000`. In `apps/web`, run `npm run dev -- --host 127.0.0.1`. Open `http://127.0.0.1:5173/` in Chrome on a Mac.
2. Use Chrome DevTools (`⌘⌥I`), then its device toolbar (`⌘⇧M`). Set the viewport to **1440 × 900**, **768 × 1024**, and **390 × 844** in turn. For each width, use the app's theme toggle to review **light and dark**. In DevTools' command menu (`⌘⇧P`), run **Capture full size screenshot** for each theme and width. Name files `jyotai-1440-light.png`, `jyotai-1440-dark.png`, and likewise for 768 and 390.
3. Use synthetic input only: name `Synthetic Test`, birth date `2000-01-01`, time `12:00`, place `Test Location`; in Advanced location details enter timezone `UTC`, latitude `0`, longitude `0`, as-of date `2026-10-30`, time `00:00`, timezone `UTC`. The manual place values work without a location service key.
4. At every width and theme, inspect the landing/profile, D1, D9, D10, planetary rows, Dasha timeline, Career consultation, follow-up conversation, and expanded evidence. Ask `How will my career be in 2027?`, then `Which Dasha applies?` and `What about 2028?`. Check that the result remains limited to the supplied evidence.
5. In the 390px viewport, verify no page-level horizontal scroll (`document.documentElement.scrollWidth <= window.innerWidth` in the DevTools console), legible planet abbreviations and house list, visible focus rings, and touch-friendly controls. Check the same views with reduced motion enabled in DevTools' Rendering panel. Record any clipping, overlap, low contrast, or unusable control before approving visual acceptance.
