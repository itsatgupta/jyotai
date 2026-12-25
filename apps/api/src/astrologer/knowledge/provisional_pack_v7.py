"""NEXT-EDUCATION-01: provisional corpus v7 (``jyotish.provisional@v7``).

v7 = the v6 rules, with two changes.

**A1, gloss format.**  Where the text says पुत्र or सुत, displayed text now shows the term inside
the gloss: "children (पुत्र; the text says 'son')" or "children (सुत; the text says 'son')"
(``children_guard.CHILD_GLOSS_PUTRA`` / ``CHILD_GLOSS_SUTA``), and the record's convention is
``CHILD_GLOSS_CONVENTION``.  Every v6 record whose displayed fields (statement, reasoning,
conventions, transcription notes, held reasons) carried the earlier format gets a new record
version (:func:`reglossed`): only those fields are rewritten; the rule, the condition, the
original text, the draft translation kept for the review pack, the locator, the confidence and
the held/shown status are unchanged.  All of them are provisional records; no reviewed text is
reworded.

**B, Education.**  Provisional Education rules for the D1 fifth-house lord, from the BPHS
Bhavesha-phala chapter, अथ सुतेशभावफलम् (Sutesha-phala), verses 35–42, PDF pp. 187–188 (printed
pp. 189–190), read from the local PDF page images (``bphs.selected-edition@v1``).  The fifth is
the only house whose verse in the bhāva chapter names learning: द्वादशभावविचाराध्यायः v.5, PDF
p. 147 (विद्या, बुद्धि).  A verse is drafted only where it has a learning or intellect clause; a
verse with an insulting or accusatory clause, or an alarming (fear-based) one, is held.  All
12 placements:

* **Shown** (1): the 4th (v.37, सुबुद्धि, सचिव, गुरु: intelligence, an adviser's or a teacher's
  role), the existing provisional Education rule (record v3: the gloss convention only).
* **Held** (3): the 5th (v.38, मतिमान् "intelligent", in a verse that also calls the native
  harsh of speech and says the child does not live); the 9th and the 10th (v.41, ग्रन्थकर्ता
  "author", which may describe the child, as the edition's Hindi reads it, rather than the
  native; the source verse is held in the app under the children wording rule).
* **Not drafted** (8): the 1st and 3rd (v.35), the 2nd and 8th (v.36), the 6th and 12th
  (v.39) and the 7th (v.40) have no learning clause; the 11th (v.42) has the reviewed
  Education rule the reviewer confirmed (Sitting 1 item 13).

Every new rule is PROVISIONAL, drafted by an AI agent, pending the project owner's adoption and
the final expert review; none is REVIEWED.
"""

from datetime import UTC, datetime
from typing import Final

from astrologer.composition.children_guard import (
    CHILD_GLOSS_CONVENTION,
    CHILD_GLOSS_PUTRA,
    CHILD_GLOSS_SUTA,
    PUTRA_CONVENTION,
    PUTRA_GLOSS,
)
from astrologer.knowledge.models import JyotishDomain
from astrologer.knowledge.provisional import (
    HELD_STATEMENT,
    PROVISIONAL_AUTHOR_AI_DRAFTED,
    ProvisionalConfidence,
    ProvisionalCorpus,
    ProvisionalJustification,
    ProvisionalRule,
)
from astrologer.knowledge.provisional_pack_v1 import _CONVENTIONS, _SOURCE_WORK, _placement_rule
from astrologer.knowledge.provisional_pack_v6 import (
    _V35,
    _V36,
    _V38,
    _V38_NOTES,
    _V38_TRANSLATION,
    _V41,
    _V41_NOTES,
    _V41_TRANSLATION,
    _V42,
    PROVISIONAL_CORPUS_V6,
)
from astrologer.knowledge.provisional_pack_v6 import NOT_DRAFTED as NOT_DRAFTED_V6
from astrologer.knowledge.provisional_pack_v6 import REVIEWER_QUESTIONS as REVIEWER_QUESTIONS_V6

_RECORDED_AT: Final = datetime(2026, 11, 28, 12, tzinfo=UTC)
_SUTESHA: Final = "भावेशफलाध्यायः, अथ सुतेशभावफलम् (Sutesha-phala)"
_P187: Final = "PDF p. 187 (printed p. 189)"
_P188: Final = "PDF p. 188 (printed p. 190)"

# --- A1: the gloss format ------------------------------------------------------------------

_V6_SUTESHA_CONVENTION: Final = (
    f"The fifth lord is named सुतेश (lord of the house of {PUTRA_GLOSS}) and पंचमेश (Hindi) "
    "in these verses."
)
SUTESHA_CONVENTION: Final = (
    f"The fifth lord is named सुतेश, the lord of the house of {CHILD_GLOSS_SUTA}, and पंचमेश "
    "(Hindi) in these verses."
)
_WHOLE: Final[dict[str, str]] = {
    PUTRA_CONVENTION: CHILD_GLOSS_CONVENTION,
    _V6_SUTESHA_CONVENTION: SUTESHA_CONVENTION,
}
# Contexts first (longest first), then the bare earlier gloss, which stood for पुत्र.
_CONTEXTS: Final[tuple[tuple[str, str], ...]] = (
    (f"सुतभाव, the house of {PUTRA_GLOSS}", f"सुतभाव, the house of {CHILD_GLOSS_SUTA}"),
    (f"पुत्र, {PUTRA_GLOSS}, ", f"{CHILD_GLOSS_PUTRA} "),
    (f"पुत्र, {PUTRA_GLOSS}:", f"{CHILD_GLOSS_PUTRA}:"),
    (f"{PUTRA_GLOSS} (पुत्र)", CHILD_GLOSS_PUTRA),
    (f"पुत्र ({PUTRA_GLOSS})", CHILD_GLOSS_PUTRA),
    (PUTRA_GLOSS, CHILD_GLOSS_PUTRA),
)


def regloss(text: str) -> str:
    """``text`` with the earlier gloss format rewritten to the NEXT-EDUCATION-01 format:
    'children (the text says 'son')' -> 'children (पुत्र; the text says 'son')' (or the सुत
    gloss where the text means the fifth house, सुतभाव / सुतेश); the earlier convention ->
    ``CHILD_GLOSS_CONVENTION``.  Text without the earlier format is returned unchanged."""
    if text in _WHOLE:
        return _WHOLE[text]
    for old, new in _CONTEXTS:
        text = text.replace(old, new)
    return text


def next_version(version: str) -> str:
    """'v2' -> 'v3'."""
    if not version.startswith("v") or not version[1:].isdigit():
        raise ValueError(f"unexpected record version {version!r}")
    return f"v{int(version[1:]) + 1}"


def _reglossed_justification(old: ProvisionalJustification) -> ProvisionalJustification:
    return ProvisionalJustification.model_validate(
        {
            **old.model_dump(),
            "interpretive_reasoning": regloss(old.interpretive_reasoning),
            "conventions": tuple(dict.fromkeys(regloss(item) for item in old.conventions)),
            "transcription_notes": (
                regloss(old.transcription_notes) if old.transcription_notes is not None else None
            ),
            "recorded_at": _RECORDED_AT,
        }
    )


def _displayed(rule: ProvisionalRule) -> tuple[str | None, ...]:
    j = rule.justification
    return (
        rule.statement,
        rule.held_reason,
        rule.translation_held_reason,
        j.interpretive_reasoning,
        j.transcription_notes,
        *j.conventions,
    )


def reglossed(rule: ProvisionalRule) -> ProvisionalRule:
    """The next record version of ``rule`` in the NEXT-EDUCATION-01 gloss format, or ``rule``
    itself when none of its displayed fields carries the earlier format."""
    if not any(text is not None and regloss(text) != text for text in _displayed(rule)):
        return rule
    return ProvisionalRule.model_validate(
        {
            **rule.model_dump(),
            "rule": rule.rule.model_copy(
                update={"rule_version": next_version(rule.rule.rule_version)}
            ),
            "statement": regloss(rule.statement),
            "held_reason": regloss(rule.held_reason) if rule.held_reason else None,
            "translation_held_reason": (
                regloss(rule.translation_held_reason) if rule.translation_held_reason else None
            ),
            "justification": _reglossed_justification(rule.justification),
        }
    )


GLOSS_REVISIONS: Final = tuple(
    revised for rule in PROVISIONAL_CORPUS_V6.rules if (revised := reglossed(rule)) is not rule
)
_REVISED: Final = {rule.rule_id: rule for rule in GLOSS_REVISIONS}

# --- B: Education, the D1 fifth-house lord ---------------------------------------------------

_EDUCATION_CONVENTIONS: Final = (
    *_CONVENTIONS,
    SUTESHA_CONVENTION,
    "Drafted only where the verse has a learning or intellect clause; a verse with an "
    "insulting or accusatory clause, or an alarming one, is held. An Education item never "
    "names an exam result, marks, a rank, an admission or a subject, and never compares the "
    "user's ability with anyone's.",
    CHILD_GLOSS_CONVENTION,
)
_HELD_V38: Final = (
    "The verse's intellect clause (मतिमान्, intelligent) stands beside a judgement of conduct "
    "(क्रूरभाषी, harsh of speech; क्षणिक, fickle) and an alarming clause about a child; "
    "JyotAI shows neither insulting nor alarming text (owner decision, NEXT-EDUCATION-01). "
    "The expert review decides the wording."
)
_HELD_V41: Final = (
    "The verse's learning clause (ग्रन्थकर्ता, an author; विख्यात, renowned) may describe the "
    "child, as the edition's Hindi reads it, rather than the native, so it is not shown as the "
    "native's learning; the source verse is also held under the children wording rule. The "
    "expert review decides the wording."
)
_V38_EDUCATION_REASONING: Final = (
    "The verse names the fifth lord in the fifth house (पञ्चमे). Its last word, मतिमान् "
    "(intelligent), is an intellect clause, the reason the verse is recorded for Education. The "
    "same line calls the native क्षणिक (fickle) and क्रूरभाषी (harsh of speech), and the first "
    "line has an alarming clause about a child; the record is therefore held (see the held "
    "reason). Nothing of the verse is displayed; the full verse and translation are in the "
    "review pack. The provisional Children record of the same verse is held too."
)
_V41_EDUCATION_REASONING: Final = (
    "The verse names the fifth lord in the ninth (नवमे) or the tenth (कर्मे) house; the "
    "edition's Hindi agrees. Its second line, ग्रन्थकर्ता च विख्यातः (an author, renowned), is "
    "a learning clause. Whose authorship it is stays open: the edition's Hindi reads the line "
    f"as describing the native's {CHILD_GLOSS_PUTRA} (… अथवा प्रसिद्ध ग्रंथकर्ता होता है), so "
    "it is not shown as the native's learning. The record is held (see the held reason); the "
    "source "
    "verse is held in the app (its last epithet can hint at a child's sex) and kept "
    "in full in the review pack. The provisional Children record of the same verse shows only "
    "its progeny clause."
)


def _education_justification(
    *,
    verse: int,
    original: str,
    translation: str,
    reasoning: str,
    notes: str,
) -> ProvisionalJustification:
    return ProvisionalJustification(
        source_work=_SOURCE_WORK,
        locator=f"{_SUTESHA}, verse {verse}; {_P188}.",
        original_text=original,
        draft_translation=translation,
        interpretive_reasoning=reasoning,
        conventions=_EDUCATION_CONVENTIONS,
        confidence=ProvisionalConfidence.LOW,
        author=PROVISIONAL_AUTHOR_AI_DRAFTED,
        recorded_at=_RECORDED_AT,
        transcription_notes=notes,
    )


_ORDINAL: Final = {5: "fifth", 9: "ninth", 10: "tenth"}


def _held_education_rule(
    house: int, justification: ProvisionalJustification, why: str
) -> ProvisionalRule:
    return ProvisionalRule(
        rule=_placement_rule(
            rule_id=f"provisional.bphs.d1.house_lord.5.equals_{house}.education.v1",
            name=f"D1 fifth-house lord in the {_ORDINAL[house]} house (provisional)",
            domain=JyotishDomain.EDUCATION,
            lord=5,
            house=house,
        ),
        domain=JyotishDomain.EDUCATION,
        fact_dependencies=("jyotish.d1.house_lord.5.placement_house",),
        statement=HELD_STATEMENT,
        justification=justification,
        wording="held",
        held_reason=why,
    )


_V38_JUSTIFICATION: Final = _education_justification(
    verse=38,
    original=_V38,
    translation=_V38_TRANSLATION,
    reasoning=_V38_EDUCATION_REASONING,
    notes=_V38_NOTES,
)
_V41_JUSTIFICATION: Final = _education_justification(
    verse=41,
    original=_V41,
    translation=_V41_TRANSLATION,
    reasoning=_V41_EDUCATION_REASONING,
    notes=_V41_NOTES,
)
RULE_5_IN_5_EDUCATION: Final = _held_education_rule(5, _V38_JUSTIFICATION, _HELD_V38)
RULE_5_IN_9_EDUCATION: Final = _held_education_rule(9, _V41_JUSTIFICATION, _HELD_V41)
RULE_5_IN_10_EDUCATION: Final = _held_education_rule(10, _V41_JUSTIFICATION, _HELD_V41)
EDUCATION_RULES: Final = (RULE_5_IN_5_EDUCATION, RULE_5_IN_9_EDUCATION, RULE_5_IN_10_EDUCATION)
RULE_5_IN_4_EDUCATION_V3: Final = _REVISED["provisional.bphs.d1.house_lord.5.equals_4.education.v1"]

EDUCATION_PLACEMENTS: Final[dict[int, tuple[str, str]]] = {
    1: ("not drafted", "v.35: no learning clause"),
    2: ("not drafted", "v.36: no learning clause"),
    3: ("not drafted", "v.35: no learning clause"),
    4: ("shown", "v.37: सुबुद्धि, सचिव, गुरु (intelligence; adviser or teacher)"),
    5: ("held", "v.38: मतिमान् beside an insulting and an alarming clause"),
    6: ("not drafted", "v.39: no learning clause"),
    7: ("not drafted", "v.40: no learning clause (the provisional Spirituality rule)"),
    8: ("not drafted", "v.36: no learning clause"),
    9: ("held", "v.41: ग्रन्थकर्ता may describe the child; source verse held"),
    10: ("held", "v.41: ग्रन्थकर्ता may describe the child; source verse held"),
    11: ("not drafted", "v.42: the reviewed Education rule (Sitting 1 item 13) is shown"),
    12: ("not drafted", "v.39: no learning clause"),
}
"""Every placement of the D1 fifth-house lord, the one domain lord of an Education answer:
shown, held or not drafted, with the verse and the reason."""

# Located verses and factors that yield no Education rule, with the reason (review pack).
NOT_DRAFTED: Final[dict[str, tuple[str, ...]]] = {
    **NOT_DRAFTED_V6,
    JyotishDomain.EDUCATION.value: (
        f"Fifth lord in the 1st or 3rd house: verse 35 ({_V35}), {_P187}, located. No learning "
        "clause (deceitful, a great slanderer, miserly: accusatory judgements of conduct); no "
        "Education rule is proposed and nothing is shown.",
        f"Fifth lord in the 2nd or 8th house: verse 36 ({_V36}), {_P188}, located. No learning "
        "clause (a number of children, a respiratory illness, anger, wealth); no Education "
        "rule is proposed.",
        "Fifth lord in the 6th or 12th house: verse 39, PDF p. 188, located. No learning clause "
        "(every clause concerns progeny); no Education rule is proposed.",
        "Fifth lord in the 7th house: verse 40, PDF p. 188, located. No learning clause "
        "(honour, every dharma, devotion); it is the provisional Spirituality rule v.40. No "
        "Education rule is proposed.",
        f"Fifth lord in the 11th house: verse 42 ({_V42}), {_P188}, located. The reviewed "
        "Education rule for this placement (bphs.d1.house_lord.5.in_11.education.v1) was "
        "confirmed by the reviewer (Sitting 1 item 13) and is shown instead. No provisional "
        "rule is proposed.",
        "The 4th house: द्वादशभावविचाराध्यायः v.4, PDF p. 147, names vehicles, relatives, the "
        "mother's happiness, treasure, fields and the house, and no learning; the 4th lord is "
        "not an Education factor. The reviewed Education rule '4th lord in the 1st or 7th' "
        "(Sitting 1 item 12, supporting) still shows when it matches.",
        "The 1st house (v.1, PDF p. 146: ज्ञान, knowledge) and the 3rd house (v.3, PDF p. 147: "
        "उपदेश, instruction or counsel): located; neither verse names learning (विद्या), so "
        "neither house is used (a review-pack question).",
        "Jupiter: its kāraka verse (कारकत्वमाह v.5, PDF p. 109) names no learning or knowledge; "
        "it is the bhāva-kāraka of the 5th house (v.37, PDF p. 108), which is not a learning "
        "clause. Not used (a review-pack question).",
        "Venus: its kāraka verse (v.6, PDF p. 109) names गीतशास्त्र (the science of music) and "
        "काव्य (poetry), particular arts rather than learning; not used.",
        # NEXT-V126: calculated since NEXT-VARGAS-01.
        "D24 (Chaturviṁśāṁśa): calculated since 2026-12-20 (vargas-v2) and shown beside an "
        "Education answer as positions only. No Education rule is drafted from it.",
    ),
}

_Q7_OLD_TITLE: Final = f'Is "{PUTRA_GLOSS}" the right display for पुत्र and for सुत?'
_Q7_TITLE: Final = (
    f'Is "{CHILD_GLOSS_PUTRA}" (and "{CHILD_GLOSS_SUTA}") the right display for पुत्र and सुत?'
)


def _question(title: str, body: str) -> tuple[str, str]:
    return (_Q7_TITLE if title == _Q7_OLD_TITLE else regloss(title), regloss(body))


REVIEWER_QUESTIONS: Final[tuple[tuple[str, str], ...]] = (
    *(_question(title, body) for title, body in REVIEWER_QUESTIONS_V6),
    (
        "Which factors should an Education answer use?",
        "JyotAI's Education answer lists the D1 5th lord (the 5th is the only house whose verse "
        "names learning: विद्या, बुद्धि, द्वादशभावविचाराध्यायः v.5, PDF p. 147) and Mercury, the "
        "kāraka the text names for learning (कारकत्वमाह v.4, PDF p. 109: ज्योतिर्विद्या, "
        "गणित, शिल्पविद्या), as calculated facts with sign dignity, and the three reviewed "
        "Education rules you confirmed (Sitting 1 items 12, 13, 14). Should the 1st house "
        "(v.1: ज्ञान, knowledge), the 3rd (v.3: उपदेश, instruction), the 4th or Jupiter (the "
        "5th house's bhāva-kāraka, v.37) be added?",
    ),
    (
        "Fifth lord in the 5th (v.38), 9th or 10th (v.41): held for Education. What wording, if "
        "any, may the app show?",
        "v.38 ends with मतिमान् (intelligent), but the same verse calls the native harsh of "
        "speech and fickle and has an alarming clause about a child. v.41's ग्रन्थकर्ता च "
        "विख्यातः (an author, renowned) may describe the child, as the edition's Hindi reads it, "
        "or the native. Owner decision: no insulting, accusatory or alarming text; the app "
        "shows the held statement.",
    ),
    (
        "Is Mercury rightly drafted as the kāraka of learning (विद्या)?",
        "कारकत्वमाह v.4 (PDF p. 109) lists ज्योतिर्विद्या (astrology), गणित (mathematics) and "
        "शिल्पविद्या (the crafts) 'and the like' among Mercury's matters. JyotAI drafted one "
        "Education term, Mercury: learning (विद्या), high confidence, which you approved with the "
        "packs, as a whole. Please confirm, narrow (the named branches only) or reject.",
    ),
    (
        "Is the D24 (Chaturviṁśāṁśa) method right, and does any D24 reading belong in an "
        "Education answer?",
        "Since 2026-12-20 JyotAI calculates the D24 as the edition's षोडशवर्गाध्यायः gives it and "
        "shows its positions beside an Education answer, with no meaning for education read into "
        "them. The method and its variants are asked in the divisional-chart pack "
        "(docs/review/varga-review-pack.pdf).",
    ),
)

PROVISIONAL_CORPUS_V7: Final = ProvisionalCorpus(
    corpus_id="jyotish.provisional",
    corpus_version="v7",
    rules=tuple(
        sorted(
            (
                *(_REVISED.get(rule.rule_id, rule) for rule in PROVISIONAL_CORPUS_V6.rules),
                *EDUCATION_RULES,
            ),
            key=lambda rule: rule.rule_id,
        )
    ),
)
ACTIVE_PROVISIONAL_CORPUS: Final = PROVISIONAL_CORPUS_V7
