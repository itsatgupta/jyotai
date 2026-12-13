# Kundli matching (Ashtakoot): cross-check results

NEXT-MATCHING-01, 2026-12-13. JyotAI's Ashtakoot calculation (`apps/api/src/astrologer/astrology/ashtakoot.py`,
`ashtakoot-v1`) compared with (1) a matching printout from AstroSage for a real couple, supplied by the owner, and
(2) a second set of published tables (Saravali, the Maitreya software's tables) for two synthetic pairs.

**Privacy.** The AstroSage printout and the input made from it are in the git-ignored
`docs/validation/reference/private/` (checked with `git check-ignore -v` before reading). This file holds only the
settings, the per-koota results and the explanations: no name, birth detail or chart of either person. The harness
prints no birth detail either (`uv run python -m astrologer.validation.matching_crosscheck FILE`; Moon values are
printed only with `--show-moons`, for synthetic pairs).

## 1. AstroSage printout (real couple, private)

### Settings

| Setting | AstroSage printout | JyotAI |
| --- | --- | --- |
| Ayanamsa | **Not stated** on the printout | Lahiri (sidereal) |
| Time zone | 5.5 for both births | Asia/Kolkata (IST, +5:30) |
| Coordinates | Printed to the arc-minute; used as printed | The same values |
| Houses | North Indian charts (whole sign by construction) | Whole sign |
| Koota exceptions | None named; for its 6/8 Bhakoot pair it gives 0 although the two Moon-sign lords are natural friends (an exception some texts allow), so it applies none there | None applied, ever |
| Verdicts | Gives a verdict ("successful"), a minimum ("less than 18 … not advisable"), Mangal Dosha levels and advice to consult an astrologer | None: no verdict, threshold, dosha level or advice (owner's rule) |
| Sides | Boy and girl | Groom's side and bride's side, chosen by the reader |

### Chart facts (both people)

| Field | Result |
| --- | --- |
| Moon sign | PASS (both) |
| Moon nakshatra | PASS (both) |
| Moon pada | PASS (both) |
| Lagna sign | PASS (both) |
| Mars sign | PASS (both; read from the printout's Lagna chart) |
| Venus sign | PASS (both; read from the printout's Lagna chart) |
| Mars's house from the Lagna, the Moon and Venus | PASS (both; counted from the printout's own signs) |

The matching Moon padas (a quarter of a nakshatra, 3°20′) suggest the two programs' ayanamsas are close for these
births; the printout does not name its ayanamsa, so this is an inference, not a confirmation.

### Per koota

| Koota | Max | AstroSage | JyotAI | Result | Explanation |
| --- | --- | --- | --- | --- | --- |
| Varna | 1 | 1 | 1 | PASS | The same Moon-sign varnas and cell |
| Vashya | 2 | 0.5 | 0.5 | PASS | The same groups and cell (including a Moon in one of the two signs split by halves, which both read the same way) |
| Tara | 3 | 1.5 | 1.5 | PASS | One count's remainder is 3, the other's not. AstroSage's Tara **labels** cannot be reproduced from either count (JyotAI shows the counts and remainders instead); the points agree |
| Yoni | 4 | 2 | 2 | PASS | The same animals and cell |
| Graha Maitri | 5 | 4 | 4 | PASS | The same lords and cell |
| Gana | 6 | 6 | 5 | **FAIL: method variant** | The pair falls in a Deva–Manushya cell. The table JyotAI cites (OnlineJyotish; Saravali prints the same) gives a Manushya bride with a Deva groom **5** and a Deva bride with a Manushya groom 6; AstroSage gives this pair 6, as if its asymmetric cells were the other way round. A third page (kundli.muthu.co) gives other values again (Deva groom with Manushya bride 5, Manushya groom with Deva bride 3). Not an error in either calculation: the published tables disagree. The question is in the review pack for Pandit Shastri (Part 1.6); the table is not changed to match a reference |
| Bhakoot | 7 | 0 | 0 | PASS | A 6/8 position; neither applies an exception |
| Nadi | 8 | 8 | 8 | PASS | Different nadis |
| **Total** | 36 | 23 | 22 | **FAIL: the Gana variant** | The whole difference is the Gana cell (6 against 5) |

**Summary:** every chart fact and seven of the eight kootas match. The one difference, Gana, is a documented
variant between published tables, not a calculation error; the total differs by that one point.

## 2. Two synthetic pairs against a second published table (Saravali / Maitreya)

The Saravali tables were encoded separately from the app's (in `apps/api/tests/test_matching_01.py`) and applied to
the same two Moons. Births are synthetic (bride's side first; Asia/Kolkata).

| Pair | Births (synthetic) | Kootas equal | Kootas different | Totals (JyotAI / Saravali) |
| --- | --- | --- | --- | --- |
| A | 1995-02-20 18:00, 13.08 N 80.27 E; 1992-08-08 12:00, 22.57 N 88.36 E | 8 of 8 | none | 16.5 / 16.5 |
| B | 1993-07-11 05:45, 26.85 N 80.95 E; 1991-03-03 21:15, 12.97 N 77.59 E | 6 of 8 | Vashya, Graha Maitri | 9.5 / 10.5 |

Pair B, explained: **Vashya** (Jalachara bride, Nara groom): 0.5 in the cited table, 1 in Saravali's (the two Vashya
grids differ in 10 of 25 cells; Saravali also leaves Sagittarius out). **Graha Maitri** (Jupiter with Mercury, a
neutral and an enemy): 0.5 in the cited grid, 1 in Saravali's levels (Saravali gives a friend with an enemy 2 and a
neutral with an enemy 1; the cited grid 1 and 0.5). Both are method variants between published tables. The other
differences between the two sources, which these pairs do not reach: Varna (Saravali gives the air signs to Vaishya and
the earth signs to Shudra; the AstroSage printout agrees with the cited table) and two Yoni cells (Saravali's grid is
not symmetric there). All are listed for the reviewer in `docs/review/matching-review-pack.md`.

## 3. What is tested

`apps/api/tests/test_matching_01.py` (synthetic only): the tables' coverage and symmetry, every source cited, the
inclusive counts, the 15° Vashya split, the two synthetic pairs above against the encoded Saravali tables, the Vashya
and Yoni grid differences counted, Mars counted from the Lagna, the Moon and Venus, and every text of 60 synthetic
matches passing the matching guard. The real-couple comparison is not in the test suite (its input is private); rerun
it with the harness above.
