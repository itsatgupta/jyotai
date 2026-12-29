"""NEXT-V183: every text of the home page's "What you get" list passes every guard."""

import re
from pathlib import Path

from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.composition.yoga_guard import yoga_wording_violation
from astrologer.knowledge.hindi_review import web_texts
from astrologer.knowledge.wording_checks import strict_statement_violation

# The strict check bars the word "yogas" from a rule's statement; the heading of the yogas section
# (owner-approved, NEXT-YOGAS-01), named here as a feature, is checked by the yogas' own guard.
YOGAS = "Yogas in your chart"
SITE = Path(__file__).resolve().parents[3] / "apps" / "web" / "src" / "lib" / "site.ts"


def _listed(name: str) -> list[str]:
    match = re.search(rf"export const {name} = \[([^\]]+)\] as const;", SITE.read_text("utf-8"))
    assert match is not None
    return re.findall(r'"([^"]+)"', match.group(1))


def test_the_list_passes_every_guard_in_both_languages() -> None:
    web = dict(web_texts())
    areas, features = _listed("LIFE_AREAS"), _listed("FEATURES")
    assert areas == ["Career", "Marriage", "Wealth", "Property", "Children", "Education"]
    assert len(features) == 7
    for english in ("What you get", "Answers on six areas of life", *areas, *features):
        expected = "banned_term:yogas" if english == YOGAS else None
        assert strict_statement_violation(english) == expected, english
        assert hindi_guard_violations(web[english]) == [], english
        assert english != YOGAS or yoga_wording_violation(english) is None
        assert not re.search(r"[A-Za-z]", web[english].replace("PDF", "")), english
