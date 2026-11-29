# Calculation cross-check harness (open item 5)

Added 2026-11-29 (NEXT-LAUNCH-02). The harness compares JyotAI's calculated chart with reference
charts the project owner records from independent software (Jagannatha Hora or similar) and
reports PASS, FAIL or MISSING for every field the reference lists, against stated tolerances.
It uses the production engines unchanged and never changes a methodology setting.

**Status of open item 5:** the harness exists; **no independent reference chart has been added
yet**, so the item stays open (and blocking, `docs/LAUNCH_CHECKLIST.md`). The shipped
`synthetic-example-01.json` holds values produced by JyotAI itself: it shows the format and that
the harness runs, and is reported as "NOT INDEPENDENT".

## Run it

From `apps/api`:

```sh
uv run python -m astrologer.validation.crosscheck                     # every chart in docs/validation/reference/
uv run python -m astrologer.validation.crosscheck ../../docs/validation/reference/jh-synthetic-01.json
uv run python -m astrologer.validation.crosscheck --json /tmp/crosscheck.json
```

Exit code 0: every compared field passes. 1: a field failed or is missing. 2: a reference file
is invalid (bad schema, sign, longitude or date; a template with placeholders).

## What is compared

| Field | Reference value | Tolerance |
| --- | --- | --- |
| D1 longitude of the Lagna and each graha (Sun … Saturn, Rahu, Ketu) | `"17 Ar 23' 45.67\""` (degrees, sign, minutes, seconds, as Jagannatha Hora shows it), `"17°23′45″ Aries"`, or an absolute number 0–360 | 1′ (arcminute) by default (`tolerances.longitude_arcminutes`); shortest arc, so 29°59′ Pisces vs 0°00′ Aries is 1′ apart |
| D1 sign, nakshatra, pada, house | `"Ar"` / `"aries"`; `"rohini"` (common spellings such as Ashvini, Moola, Dhanishta accepted); 1–4; 1–12 | exact |
| D9 and D10 sign of the Lagna and each graha | `"Sg"` / `"sagittarius"` | exact |
| Vimshottari Mahadasha start/end; Antardasha start/end (name its Mahadasha) | `"YYYY-MM-DD"` (local date at the birthplace, as the reference software lists it) or a date-time with offset | 1 day by default (`tolerances.dasha_days`) |

Only listed fields are compared; an unlisted field is never counted as a pass. Each chart gets
a per-field table and a verdict; the run ends with the number of charts passing and the number
of independent reference charts.

## Add a reference chart

1. **Use a synthetic birth.** Invent a date, time and place (not a real person). Birth data is
   personal data; the harness rejects a file without `"synthetic": true`.
2. **Set the reference software to JyotAI's method** and write the settings into the file:
   sidereal, **Lahiri** (Jagannatha Hora: "Chitra Paksha (Lahiri)"), **true nodes** (Jagannatha
   Hora's default is mean nodes; switch to true), Whole Sign houses from the Lagna, Parashara
   D9 and D10, **Vimshottari** with a **365.25-day year** if offered. A different year length
   drifts by under a day per century; a different node or ayanamsa setting will show as FAIL,
   which is the point: record what you used.
3. **Copy `docs/validation/reference/_template.json`** to a new file, e.g.
   `jh-synthetic-01.json` (files starting with `_` are skipped). Fill in:
   - `id` (lower case, digits, hyphens), `description`, `source` (software, version,
     `"independent": true`, settings, who recorded it and when);
   - `birth`: the same date, local time, IANA timezone (e.g. `Asia/Kolkata`), latitude and
     longitude (decimal degrees, north and east positive) you entered in the software;
   - `expected`: copy the positions from the software. Leave out any field you did not copy.
     For Dasha periods, copy the Mahadasha list and any Antardashas you want checked.
4. **Run the harness.** Fix typing errors (exit 2). A FAIL is a finding: note it in the file's
   `source.notes` and tell engineering; do not edit the values to make it pass.
5. **Commit the file** (after `git diff --cached --name-only`). Each independent chart that
   passes is the documented numerical check open item 5 asks for; engineering then updates
   CALC-03's follow-up record and the launch checklist.

Suggested set: 3–5 synthetic charts spread across decades (e.g. 1950s, 1980s, 2010s), both
hemispheres, one birth within a few minutes of a sign or nakshatra boundary for the Lagna or
Moon, and one near a Dasha boundary.

## Files

- `apps/api/src/astrologer/validation/crosscheck.py` (harness), `apps/api/tests/test_crosscheck.py`.
- `docs/validation/reference/_template.json` (template), `synthetic-example-01.json` (example,
  not independent).
