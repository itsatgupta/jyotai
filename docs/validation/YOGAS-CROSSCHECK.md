# Yogas: cross-check against published examples (NEXT-YOGAS-01)

**Date:** 2026-12-20. **Calculation:** `yogas-v1` (`apps/api/src/astrologer/astrology/yogas.py`).
**Harness:** `cd apps/api && uv run python -m astrologer.validation.yogas_crosscheck`
(cases and expectations in `apps/api/src/astrologer/validation/yogas_crosscheck.py`; run by
`tests/test_yogas_01.py::test_every_cross_check_case_passes`).

**Method.** For each of the seven types of yoga in the owner's brief, a published example was read and
a **synthetic** birth (a date and time at New Delhi, Asia/Kolkata, 28.61° N, 77.21° E; found by a
search over dates, never a real person's chart) was chosen whose D1 has the configuration the example
states. JyotAI's detection must find the yoga the example names, with the planets and houses it
names (or, for the non-example, must not find it). The pages were read on 2026-12-20 by a fetch
agent; quotes are the pages' own words (cut where marked "...").

**Basis of each case.** Published worked examples are scarce on the open web. Where a page gives a
worked example in words, the case says "worked example"; where the configuration comes from a
page's diagram only, "diagram" (engineering's reading of the diagram's layout, the page's prose naming
no house); where no worked example was found, "rule statement". For Raja yoga the example is the
project's own BPHS edition (vv. 27-28, read from the rendered page).

## Results

| Case | Type | Basis | Synthetic birth (New Delhi) | Expected | JyotAI found | Result |
| --- | --- | --- | --- | --- | --- | --- |
| XC1 | Raja yoga | verse | 1990-07-21 14:00 | raja:moon+mercury | Raja yoga: The Moon, lord of your 10th house, and Mercury, lord of your 9th house, are each in a sign the other rules (the Moon in Gemini, Mercury in Cancer). | PASS |
| XC2 | Dhana yoga | rule statement | 1990-01-01 08:00 | dhana:sun+saturn | Dhana yoga: The Sun, lord of your 9th house, and Saturn, lord of your 2nd house, are together in Sagittarius, your 1st house. | PASS |
| XC3 | Gajakesari yoga | worked example | 1990-01-04 00:00 | gajakesari:jupiter+moon | Gajakesari yoga: Jupiter, in Gemini, your 10th house, is in the 4th sign counted from the Moon's sign, Pisces, your 7th house. | PASS |
| XC4 | Budhaditya yoga | diagram | 1990-04-16 06:00 | budhaditya:sun+mercury | Budhaditya yoga: The Sun and Mercury are both in Aries, your 1st house. | PASS |
| XC5 | Pancha Mahapurusha yoga (Hamsa) | worked example | 1990-07-21 00:00 | hamsa:jupiter | Hamsa yoga: Jupiter is in Cancer, its exaltation sign, in your 4th house, a kendra from the Lagna. | PASS |
| XC5n | Pancha Mahapurusha yoga (Hamsa), the page's non-example | worked example | 1990-01-01 18:00 | no hamsa:jupiter | none of hamsa:jupiter | PASS |
| XC6 | Neecha Bhanga Raja yoga | worked example | 1991-05-17 00:00 | neecha_bhanga_raja:mars | Neecha Bhanga Raja yoga: Mars is in Cancer, your 7th house, its debilitation sign. Saturn, the lord of Capricorn (Mars's exaltation sign), is in your 1st house, a kendra from the Lagna. | PASS |
| XC7 | Viparita Raja yoga (Harsha, Sarala) | diagram | 2020-11-28 15:00 | harsha:mercury, sarala:mars | Harsha yoga: Mercury, lord of your 6th house, is in Scorpio, your 8th house.; Sarala yoga: Mars, lord of your 8th house, is in Pisces, your 12th house. | PASS |

**8 of 8 cases pass** (one per type, plus the Hamsa page's own non-example).

## The published examples

- **XC1 Raja yoga.** BPHS, the Hindi edition JyotAI uses (repository PDF, SHA-256 `d333ebe1…6108`),
  राजयोगादिफलाध्यायः, PDF p. 219 (printed p. 221): v.27 "केन्द्रधर्मेशयोर्योगे राजा वै राजवन्दितः"
  (Hindi: "केन्द्रेश और नवमेश का योग हो तो राजा से वंदित राजा होता है") and v.28 "धर्मकर्माधिपौ चैव
  व्यत्यये तावुभौ स्थितौ। युक्तश्चेद्वै ..." (Hindi: "धर्मेश कर्म में और कर्मेश धर्म भाव में अथवा एकत्र युक्त
  हों ..."). Configuration: the 9th lord in the 10th and the 10th lord in the 9th. Libra Lagna:
  Mercury (9th lord) in Cancer, the Moon (10th lord) in Gemini.
- **XC2 Dhana yoga.** No published worked example of Dhana yoga as the owner's brief defines it (the
  2nd or 11th lord with the 1st, 5th or 9th lord) was found: Wikipedia ("Dhana yoga"), aaps.space,
  Dekho Panchang and OnlineJyotish give rules only. Checked instead against Dekho Panchang's rule
  statement (https://dekhopanchang.com/en/learn/yoga/dhana_yoga): "Lords of 2nd, 5th, 9th, and 11th
  houses in mutual relationship (conjunction, aspect, or exchange)". That rule differs from the
  brief's (2nd, 5th, 9th, 11th lords); a 2nd lord with a 9th lord meets both. Sagittarius Lagna:
  Saturn (2nd lord) with the Sun (9th lord) in Sagittarius, the 1st. **This case is the weakest of
  the eight; the source of the brief's rule is with Pandit Shastri (yoga review pack, 1.2).**
- **XC3 Gajakesari yoga.** AstroMedha, "Do I have Gajakesari yoga?"
  (https://astromedha.in/insights/vedic/do-i-have-gajakesari-yoga): "If the Moon is in Pisces and
  Jupiter is in Gemini, you count Pisces 1, Aries 2, Taurus 3, Gemini 4." ... "Those four are the
  kendras." (The page's real charts with birth details were not used.)
- **XC4 Budhaditya yoga.** Dekho Panchang (https://dekhopanchang.com/en/learn/yoga/budhaditya):
  "Sun and Mercury conjunct in the same house"; its diagram's text "1SuMe23456789101112", captioned
  "Aries Lagna example — actual positions will vary", read as the Sun and Mercury in the 1st.
- **XC5 / XC5n Hamsa yoga.** AstroMedha, "Pancha Mahapurusha: Hamsa yoga"
  (https://astromedha.in/insights/vedic/pancha-mahapurusha-hamsa-yoga): "If Jupiter sits in Cancer in
  the 4th house, or in Sagittarius in the 10th, or in Pisces in the 1st, those are textbook
  formations." and "A Jupiter in Gemini in the 1st house ... does not constitute this yoga."
- **XC6 Neecha Bhanga Raja yoga.** The Vedic Horoscope, "Neechabhanga Raj Yoga: in depth review"
  (https://www.thevedichoroscope.com/yoga/neechabhanga-yoga-raj-yoga): "For example, Mars is
  debilitated which means Mars is in the Cancer sign." ... "Now Mars gets exalted in the sign of
  Capricorn whose lord is Saturn." (Saturn in a kendra cancels.) Capricorn Lagna: Mars in Cancer (the
  7th), Saturn in Capricorn (the 1st). (The page's chart of a real person was not used.)
- **XC7 Viparita Raja yoga.** Dekho Panchang (https://dekhopanchang.com/en/learn/yoga/viparita_raja):
  "There are three types: Harsha (6th lord in 8th/12th), Sarala (8th lord in 6th/12th), and Vimala
  (12th lord in 6th/8th)."; its diagram's text "12345678Me9101112Ma", captioned "Aries Lagna example",
  read as Mercury (the 6th lord) in the 8th and Mars (the 8th lord) in the 12th. The page's Harsha
  leaves out the 6th lord in the 6th, which Phaladeepika 6.57 (and JyotAI) count; this case does not
  depend on it.

## What this does and does not show

It shows that for one published configuration of each type the detection finds the named yoga with
the named lords and houses, and that the Hamsa non-example is not reported. It does not certify the
conditions themselves (those, their variants and their sources are questions for Pandit Shastri in
`docs/review/yoga-review-pack.md`), and it is no comparison with other software's yoga lists, which
use many more yogas and their own variants. The unit tests (`tests/test_yogas_01.py`) cover each
condition's edges (a one-way aspect is no relation; the 2nd and 11th lords together are no Dhana
yoga; Gajakesari counts inclusively; the debilitated planet is never its own cancelling lord; the
6th lord in the 6th is Harsha).
