# Calculation cross-check results (open item 5)

Harness and method: `docs/validation/CROSSCHECK.md`. This file supersedes that page's statement that no
independent reference chart has been added.

## Run 1: `kundli-01` (2026-12-11, NEXT-LAUNCH-READY)

**Harness verdict: FAIL. 110 of 232 compared fields pass, 122 fail, 0 not calculated.** Every failure has an
explanation, below; none points to an error in JyotAI. The tolerances, the reference values and JyotAI's
settings were not changed to improve the result.

**Privacy.** The reference is a real chart supplied by the project owner. The chart and its reference file stay on
the owner's machine in a git-ignored folder. This file holds no birth data, position, Dasha lord or Dasha date,
and differences are rounded, because exact ones could help identify the birth.

### Reference

| Setting | Reference software | JyotAI |
| --- | --- | --- |
| Software | AstroSage.com printed kundli; version not shown | Production engines, unchanged (Swiss Ephemeris, Moshier mode) |
| Ayanamsa | Lahiri (stated); its printed value agrees within 0.3′ | Lahiri |
| Nodes | **Not stated. The values match mean nodes** (within 0.2′) | **True nodes** |
| Houses | By sign from the Lagna; a separate Chalit table was not compared | Whole Sign from the Lagna |
| D9, D10 | Navamsha and Dashamamsha from its Shodashvarga table | Parashari |
| Vimshottari | Year length not stated. **The dates follow calendar years with 30-day months** | 365.25-day year |

Not shown in the reference, so not compared: the first Mahadasha's start (it prints the birth date), and that
Mahadasha's Antardashas without both a start and an end. Its KP pages use another ayanamsa and were left out.

### Results as run

| Fields | Tolerance | Pass | Fail |
| --- | --- | --- | --- |
| D1 longitude (Lagna, nine grahas) | 1′ | 6 | 4 (Rahu, Ketu, Saturn, Mars) |
| D1 sign, nakshatra, pada, house | exact | 40 | 0 |
| D9 sign | exact | 10 | 0 |
| D10 sign | exact | 8 | 2 (Rahu, Ketu) |
| Mahadasha starts and ends | 1 day | 0 | 16 (all 2 days) |
| Antardasha starts and ends | 1 day | 46 | 100 (2 or 3 days) |
| **Total** | | **110** | **122** |

### Differences explained

| Difference | Cause | How it was checked |
| --- | --- | --- |
| Rahu and Ketu longitude, between 1° and 2°; their D10 signs | **Settings:** mean nodes there, true nodes here | With mean nodes, JyotAI's library agrees within 0.2′ and both D10 signs match |
| Saturn about 4′, Mars about 1.4′ | **The reference's positions.** Not a setting | JyotAI's tropical longitudes of the Sun, the Moon and the five planets agree within 0.02′ with PyEphem, a separate ephemeris implementation, for the same moment. Why the reference differs is not known |
| Every Mahadasha boundary, 2 days | About 1 day from the Moon (0.3′ apart, within tolerance) and 1 day from the reference's date arithmetic | With the reference's Moon in JyotAI's own rules, all 16 boundaries are within 1 day |
| Antardasha boundaries, up to 3 days | The same two causes, plus whole-day rounding | With the reference's Moon, 126 of 146 are within 1 day and 20 are 2 days apart; in the eight complete Mahadashas, all 72 Antardasha ends follow 30-day-month arithmetic exactly |

With mean nodes accounted for, 114 fields pass and 118 fail: Saturn, Mars and 116 Dasha boundaries.

### What this does and does not show

- It supports JyotAI's Lahiri ayanamsa, Lagna, signs, nakshatras, padas, houses, D9 and D10, and its planetary
  longitudes, for one chart.
- It does **not** confirm the true-node longitudes: this reference uses mean nodes.
- It does **not** confirm Dasha dates to within 1 day: the reference uses another year and month convention.
- It is one chart. CALC-02 stays NO-GO for independent numerical certification, and no component becomes
  `INDEPENDENT_VERIFIED`.

### How it was run

The harness accepts only synthetic births, because reference files normally go into this repository. The private
file is marked as not synthetic, and a local wrapper, which refuses any file git does not ignore, passed it to the
unchanged comparison code. No harness code changed, and no birth data left the machine.

### Item 5: accepted by the owner (2026-12-11)

The owner accepts this result with its explained differences; the harness verdict above is unchanged. A synthetic
birth in Jagannatha Hora with Lahiri, **true nodes** and a 365.25-day year (`docs/validation/CROSSCHECK.md`) can be
added later, not blocking. It would also cover the true nodes and the Dasha dates.
