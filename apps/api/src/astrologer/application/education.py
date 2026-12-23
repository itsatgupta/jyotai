"""NEXT-EDUCATION-01: education answers (outlook, timing, year) in the consultation layout, built
by the generic domain pipeline (``application.domain_pipeline``).

Domain configuration (:data:`EDUCATION_DOMAIN`), from the text itself (BPHS, selected edition,
read from the local PDF page images):

* the D1 **5th house** and its lord: the 5th is the only house whose verse in the bhāva chapter
  names learning, द्वादशभावविचाराध्यायः v.5, PDF p. 147 (यन्त्रमन्त्रौ तथा विद्या बुद्धेश्चैव
  प्रबन्धकम्: learning, विद्या, and intellect, बुद्धि).  The 4th house is not assumed: its verse
  (v.4, PDF p. 147) names vehicles, relatives, the mother's happiness, treasure, fields and the
  house, and no learning.  The 1st (v.1, PDF p. 146: ज्ञान, knowledge) and the 3rd (v.3,
  PDF p. 147: उपदेश, instruction) are located but not used (review-pack question);
* **Mercury**, the kāraka the text names for learning: अथ सूर्यादिग्रहाणां कारकत्वमाह v.4,
  PDF p. 109 (ज्योतिर्विद्या…गणित…शिल्पविद्यादिकारको बुधः: astrology, mathematics, the crafts
  "and the like").  Jupiter's own kāraka verse (v.5) names no learning; it is the 5th house's
  bhāva-kāraka (v.37, PDF p. 108), which is not a learning clause, so it is not used.

An education answer states only:

* calculated chart factors: the 5th lord and its house, Mercury and its house, and each one's
  sign dignity as a calculated fact (a modifier only);
* the reviewed natal Education context, when the governed evaluator matched reviewed Education
  rules: the three the reviewer confirmed in Sitting 1 (item 12, 4th lord in the 1st or 7th,
  "Supporting"; item 13, 5th lord in the 11th; item 14, 11th lord in the 11th, in the
  reviewer's wording), quoted verbatim;
* for a timing or year question, the calculated Vimshottari Mahadasha/Antardasha periods of the
  5th lord and Mercury in the asked range.  No reviewed education timing rule exists, so the
  periods are listed only (no date, no ranking).  No reviewed signification term is tagged
  Education, so Period themes list the periods only, then ``THEMES_PENDING``.

NEXT-VARGAS-01: the D24 (Chaturvimshamsha) as calculated facts (``application.vargas``: the D24
Lagna, the D24 sign of the 5th lord and Mercury, and which is vargottama in the D24; no reading).
Out of scope, one polite line each (``questions.education_scope``): an exam result, marks, a
rank, admission to a college, course or country, choosing a subject, comparing anyone's
ability, and fatalistic questions.  Every section passes the children wording guard, then this
domain's guard (``education_guard``).  Provisional Education rules and significations are
attached separately, only on request (``application.provisional``).
"""

import re
from typing import Final

from astrologer.application.domain_pipeline import DomainConfig, DomainTexts
from astrologer.application.vargas import varga_factors_for
from astrologer.composition.education_guard import education_wording_violation
from astrologer.knowledge.models import JyotishDomain
from astrologer.questions.devanagari import words
from astrologer.questions.education_scope import EducationQuestionScope, education_scope_patterns
from astrologer.questions.models import QuestionDomain

EDUCATION_ANSWER_VERSION: Final = "education-answer-v1"
EDUCATION_TIMING_HORIZON_YEARS: Final = 10
EDUCATION_KARAKAS: Final = ("mercury",)
NO_TIMING_RULE: Final = (
    "No reviewed timing rule exists for education, so JyotAI gives no date for any education event."
)
TIMING_STATUS: Final = "Timing rules for education: none reviewed yet."
TIMING_STATUS_PERIODS: Final = (
    f"{TIMING_STATUS} The periods above are calculated facts and are not read as the time of an "
    "exam, an admission or a result."
)
NO_RANKING: Final = "JyotAI has no approved way to compare periods, so the years are not ranked."
LIMIT_OUTLOOK: Final = (
    "These are calculated chart facts; they do not predict exam results, marks, ranks or "
    "admissions, and they do not choose a subject for you."
)
LIMIT_TIMING: Final = (
    "These are calculated periods and chart facts; they do not predict exam results, marks, "
    "ranks or admissions, and they do not choose a subject for you."
)
THEMES_PENDING: Final = "Reviewed education meanings for these periods are pending expert review."
OUTLOOK_LEAD: Final = (
    "No reviewed Education interpretation is shown for your chart, so JyotAI shows the "
    "calculated education factors in your D1 chart without reading meaning into them"
)
OUTLOOK_LEAD_REVIEWED: Final = (
    "Your D1 chart has reviewed natal Education context, shown below; JyotAI also shows the "
    "calculated education factors in your D1 chart without reading meaning into them"
)

_ASK: Final = (
    'ask "What does my chart say about education?" to see the calculated education factors in '
    "your chart."
)
OUT_OF_SCOPE_REPLIES: Final[dict[str, str]] = {
    EducationQuestionScope.ABILITY_COMPARISON.value: (
        f"JyotAI doesn't compare or rank anyone's ability; {_ASK}"
    ),
    EducationQuestionScope.EXAM_RESULT.value: f"JyotAI doesn't predict exam results; {_ASK}",
    EducationQuestionScope.MARKS.value: f"JyotAI doesn't predict marks or grades; {_ASK}",
    EducationQuestionScope.RANK.value: f"JyotAI doesn't predict ranks or positions; {_ASK}",
    EducationQuestionScope.ADMISSION.value: (
        f"JyotAI doesn't predict admission to a particular college, course or country; {_ASK}"
    ),
    EducationQuestionScope.SUBJECT_CHOICE.value: (
        f"JyotAI doesn't choose a subject, course or stream for you; {_ASK}"
    ),
    "fatalistic": f"JyotAI doesn't make fixed pronouncements about education; {_ASK}",
}
_FATALISTIC: Final = re.compile(
    r"\b(?:dosh\w*|curse\w*|shraap|shrap|shaap|destin\w*|fate|fated|doom\w*|punish\w*|"
    r"obstacles?|rukawat\w*|badha)\b"
    # NEXT-HINDI-02: dosha, curses, destiny, obstacles in Devanagari.
    + "|"
    + words(
        "दोष",
        "श्राप",
        "शाप",
        "भाग्य",
        "किस्मत",
        "क़िस्मत",
        "नियति",
        "सज़ा",
        "सजा",
        "बाधा",
        "बाधाएँ",
        "बाधाएं",
        "रुकावट",
        "रुकावटें",
        "अड़चन",
        "अड़चनें",
    )
)

EDUCATION_DOMAIN: Final = DomainConfig(
    domain=QuestionDomain.EDUCATION,
    tag_domain=JyotishDomain.EDUCATION,
    answer_version=EDUCATION_ANSWER_VERSION,
    houses=(5,),
    karakas=EDUCATION_KARAKAS,
    varga_factors=varga_factors_for("education", (5,), EDUCATION_KARAKAS),
    composer="generic",
    texts=DomainTexts(
        no_timing_rule=NO_TIMING_RULE,
        timing_status=TIMING_STATUS,
        timing_status_periods=TIMING_STATUS_PERIODS,
        no_ranking=NO_RANKING,
        limit_outlook=LIMIT_OUTLOOK,
        limit_timing=LIMIT_TIMING,
        limit_timing_periods_only=LIMIT_TIMING,
        themes_pending=THEMES_PENDING,
        outlook_lead=OUTLOOK_LEAD,
        outlook_lead_reviewed=OUTLOOK_LEAD_REVIEWED,
    ),
    timing_horizon_years=EDUCATION_TIMING_HORIZON_YEARS,
    wording_guard=education_wording_violation,
    out_of_scope=(
        *(
            (scope.value, pattern, OUT_OF_SCOPE_REPLIES[scope.value])
            for scope, pattern in education_scope_patterns()
        ),
        ("fatalistic", _FATALISTIC, OUT_OF_SCOPE_REPLIES["fatalistic"]),
    ),
)
