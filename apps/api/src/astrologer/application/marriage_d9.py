"""NEXT-MARRIAGE-02: calculated D9 (Navamsa) factors for marriage answers (facts only).

Sentences are built only from the existing deterministic D9 chart (``VargaEngine``,
Parashari Navamsa) and its structural facts (``jyotish-d9-derived-facts-v1``):

* the D9 Lagna (``jyotish.d9.house.1.sign``);
* the D9 7th house's sign, its lord and the lord's D9 house.  The lord is read with the same
  classical seven-planet sign rulership the D1 facts use (``SIGN_RULERS``, a JyotAI-v1
  computational convention); Rahu and Ketu are never lords;
* Venus's D9 sign and house;
* whether the D1 7th lord is vargottama: the same sign in D1 and D9 (its D1 sign is the sign
  of the D1 house it occupies; both values are calculated, so the answer is TRUE or FALSE,
  and UNKNOWN only when a fact is missing).

No D9 interpretation is given: no reviewed method or wording exists for reading D9 for
marriage (an open methodology item), so the section ends with a fixed framing line.

NEXT-ASTRO-VIEW-01 (the owner's coverage instruction of 2026-12-05: a view of an answer with D9
factors must mention them): :func:`d9_marriage_view_form` gives the same calculated facts as the
Astrologer's view's models read them, every value a reference with a role that holds no value
(owner decision, 2026-12-05: no chart value reaches a model).
"""

from collections.abc import Mapping
from typing import Final

from astrologer.application.plain_words_panel import PanelValue, PanelViewForm, PanelViewParagraph
from astrologer.astrology.chart import Chart, ZodiacSign
from astrologer.astrology.derived_facts import SIGN_RULERS
from astrologer.astrology.varga_derived_facts import VargaStructuralFactsEngine
from astrologer.astrology.vargas import DivisionalChartType, VargaEngine
from astrologer.composition.models import SynthesisSentence
from astrologer.knowledge.models import ChartScope

D9_METHODOLOGY_ID: Final = "jyotish-d9-derived-facts-v1"
D9_LORDSHIP_CONVENTION: Final = "classical seven-planet sign rulership (JyotAI-v1 convention)"
D9_FRAMING: Final = (
    "These are calculated D9 (Navamsa) positions; no reviewed interpretation of the D9 chart "
    "for marriage exists yet, so JyotAI reads no meaning into them."
)


def d9_marriage_factors(
    chart: Chart, d1_facts: Mapping[str, object]
) -> tuple[SynthesisSentence, ...]:
    """The calculated D9 sentences, then the framing line; empty if D9 is unavailable."""
    d9 = _d9_facts(chart)
    methods = (D9_METHODOLOGY_ID,)
    sentences: list[SynthesisSentence] = []

    lagna = _sign(d9.get("jyotish.d9.house.1.sign"))
    if lagna is not None:
        sentences.append(
            SynthesisSentence(
                text=f"Your D9 Lagna is {lagna.value.title()}.",
                fact_ids=("jyotish.d9.house.1.sign",),
                calc_method_ids=methods,
            )
        )

    seventh_sign = _sign(d9.get("jyotish.d9.house.7.sign"))
    lord = SIGN_RULERS[seventh_sign].value if seventh_sign is not None else None
    if seventh_sign is not None and lord == "venus":  # Venus's own line carries its house
        sentences.append(
            SynthesisSentence(
                text=f"Your D9 7th house is {seventh_sign.value.title()}; its lord is Venus.",
                fact_ids=("jyotish.d9.house.7.sign",),
                calc_method_ids=(*methods, D9_LORDSHIP_CONVENTION),
            )
        )
    elif seventh_sign is not None and lord is not None:
        house_id = f"jyotish.d9.planet.{lord}.placement_house"
        house = _int(d9.get(house_id))
        if house is not None:
            sentences.append(
                SynthesisSentence(
                    text=(
                        f"Your D9 7th house is {seventh_sign.value.title()}; its lord, "
                        f"{lord.title()}, is in the {_ordinal(house)} house of your D9 chart."
                    ),
                    fact_ids=("jyotish.d9.house.7.sign", house_id),
                    calc_method_ids=(*methods, D9_LORDSHIP_CONVENTION),
                )
            )

    venus_sign = _sign(d9.get("jyotish.d9.planet.venus.sign"))
    venus_house = _int(d9.get("jyotish.d9.planet.venus.placement_house"))
    if venus_sign is not None and venus_house is not None:
        role = ", your D9 7th lord," if lord == "venus" else ""
        sentences.append(
            SynthesisSentence(
                text=(
                    f"Venus{role} is in {venus_sign.value.title()}, in the "
                    f"{_ordinal(venus_house)} house of your D9 chart."
                ),
                fact_ids=(
                    "jyotish.d9.planet.venus.sign",
                    "jyotish.d9.planet.venus.placement_house",
                ),
                calc_method_ids=methods,
            )
        )

    vargottama = _vargottama(d1_facts, d9)
    if vargottama is not None:
        sentences.append(vargottama)
    if not sentences:
        return ()
    return (*sentences, SynthesisSentence(text=D9_FRAMING))


def d9_fact_values(chart: Chart) -> dict[str, object]:
    """The chart's D9 structural facts by id (NEXT-COMMENTARY-01: the vargottama condition)."""
    return _d9_facts(chart)


def _d9_facts(chart: Chart) -> dict[str, object]:
    d9_chart = VargaEngine().calculate(chart, DivisionalChartType.D9)
    bundle = VargaStructuralFactsEngine().calculate(d9_chart, ChartScope.D9_NAVAMSA)
    return {fact.fact_id: fact.value for fact in bundle.facts}


def _vargottama_signs(
    d1_facts: Mapping[str, object], d9: Mapping[str, object]
) -> tuple[str, int, ZodiacSign, ZodiacSign] | None:
    """The D1 7th lord, the D1 house it occupies, its D1 sign and its D9 sign; None when a
    fact is missing."""
    lord = d1_facts.get("jyotish.d1.house.7.lord")
    placed = _int(d1_facts.get("jyotish.d1.house_lord.7.placement_house"))
    if not isinstance(lord, str) or placed is None:
        return None
    d1_sign = _sign(d1_facts.get(f"jyotish.d1.house.{placed}.sign"))
    d9_sign = _sign(d9.get(f"jyotish.d9.planet.{lord}.sign"))
    if d1_sign is None or d9_sign is None:
        return None
    return lord, placed, d1_sign, d9_sign


def _vargottama(
    d1_facts: Mapping[str, object], d9: Mapping[str, object]
) -> SynthesisSentence | None:
    signs = _vargottama_signs(d1_facts, d9)
    if signs is None:
        return None
    lord, placed, d1_sign, d9_sign = signs
    d1_sign_id = f"jyotish.d1.house.{placed}.sign"
    d9_sign_id = f"jyotish.d9.planet.{lord}.sign"
    same = d1_sign is d9_sign
    verdict = (
        "so it is vargottama (the same sign in D1 and D9)"
        if same
        else "so it is not vargottama (vargottama means the same sign in D1 and D9)"
    )
    return SynthesisSentence(
        text=(
            f"Your D1 7th lord, {lord.title()}, is in {d1_sign.value.title()} in D1 and in "
            f"{d9_sign.value.title()} in D9, {verdict}."
        ),
        fact_ids=(
            "jyotish.d1.house.7.lord",
            "jyotish.d1.house_lord.7.placement_house",
            d1_sign_id,
            d9_sign_id,
        ),
        calc_method_ids=("jyotish-derived-facts-v1", D9_METHODOLOGY_ID),
    )


def d9_marriage_view_form(chart: Chart, d1_facts: Mapping[str, object]) -> PanelViewForm | None:
    """The D9 factors of :func:`d9_marriage_factors` as the Astrologer's view's models read them:
    one paragraph (topic ``d9_factors``) in reference form, each sentence in one fixed shape
    whatever the chart (the D9 7th lord's house is given even when that lord is Venus, whose own
    line also gives it), every value (the D9 Lagna, the D9 7th house's sign, its lord and the
    lord's D9 house, Venus's D9 sign and house, the D1 7th lord's D9 sign and whether it is
    vargottama) a reference with a role that holds no value; then the framing line as written.
    The D9's 7th house and lord and the D1 7th lord have their own names (``{name:d9_house7}``
    "the D9 7th house", ``{name:d9_lord7}`` "the D9 7th lord", ``{name:d1_lord7}`` "the D1 7th
    lord"; owner, 2026-12-05: never "the 7th lord" where it could mean either chart).  None when
    D9 is unavailable.  The app keeps the values and renders them."""
    d9 = _d9_facts(chart)
    views: list[str] = []
    values: list[PanelValue] = []
    lagna = _sign(d9.get("jyotish.d9.house.1.sign"))
    if lagna is not None:
        value = PanelValue(
            "fact:d9_lagna_sign", "the sign of your D9 (Navamsa) Lagna", lagna.value.title()
        )
        views.append(f"Your D9 Lagna is {value.ref}.")
        values.append(value)
    seventh_sign = _sign(d9.get("jyotish.d9.house.7.sign"))
    lord = SIGN_RULERS[seventh_sign].value if seventh_sign is not None else None
    lord_house = (
        _int(d9.get(f"jyotish.d9.planet.{lord}.placement_house")) if lord is not None else None
    )
    if seventh_sign is not None and lord is not None and lord_house is not None:
        sign_value = PanelValue(
            "fact:d9_house7_sign",
            "the sign of your seventh house in your D9 chart",
            seventh_sign.value.title(),
        )
        lord_value = PanelValue(
            "fact:d9_lord7_planet",
            "the planet that rules the sign of your seventh house in your D9 chart (your D9 "
            "seventh lord)",
            _planet(lord),
        )
        place_value = PanelValue(
            "fact:d9_lord7_place",
            "the house of your D9 chart in which your D9 seventh lord is placed",
            f"the {_ordinal(lord_house)} house of your D9 chart",
        )
        views.append(
            f"{{name:d9_house7}} falls in {sign_value.ref}, so {{name:d9_lord7}} is "
            f"{lord_value.ref}, placed in {place_value.ref}."
        )
        values += [sign_value, lord_value, place_value]
    venus_sign = _sign(d9.get("jyotish.d9.planet.venus.sign"))
    venus_house = _int(d9.get("jyotish.d9.planet.venus.placement_house"))
    if venus_sign is not None and venus_house is not None:
        value = PanelValue(
            "fact:d9_venus_place",
            "where Venus is placed in your D9 chart: its sign and its house",
            f"{venus_sign.value.title()}, the {_ordinal(venus_house)} house of your D9 chart",
        )
        views.append(f"In your D9 chart, {{name:venus}} is placed in {value.ref}.")
        values.append(value)
    signs = _vargottama_signs(d1_facts, d9)
    if signs is not None:
        _lord, _placed, d1_sign, d9_sign = signs
        sign_value = PanelValue(
            "fact:lord7_d9_sign",
            "the sign your seventh lord (of the D1 chart) occupies in your D9 chart",
            d9_sign.value.title(),
        )
        verdict_value = PanelValue(
            "fact:lord7_vargottama",
            "whether your seventh lord (of the D1 chart) is vargottama, the same sign in D1 and "
            "D9, as the app states it",
            "it is vargottama (the same sign in D1 and D9)"
            if d1_sign is d9_sign
            else "it is not vargottama (vargottama means the same sign in D1 and D9)",
            form="clause",
        )
        views.append(f"{{name:d1_lord7}} is in {sign_value.ref} in D9, so {verdict_value.ref}.")
        values += [sign_value, verdict_value]
    if not views:
        return None
    paragraph = PanelViewParagraph(topic="d9_factors", text=" ".join((*views, D9_FRAMING)))
    return PanelViewForm(paragraphs=(paragraph,), values=tuple(values))


def _planet(name: str) -> str:
    title = name.replace("_", " ").title()
    return f"the {title}" if name in {"sun", "moon"} else title


def _sign(value: object) -> ZodiacSign | None:
    if not isinstance(value, str):
        return None
    try:
        return ZodiacSign(value)
    except ValueError:
        return None


def _int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _ordinal(number: int) -> str:
    suffix = (
        "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    )
    return f"{number}{suffix}"
