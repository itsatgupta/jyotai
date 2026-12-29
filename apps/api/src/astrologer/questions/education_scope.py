"""NEXT-EDUCATION-01: education questions JyotAI answers with one fixed line.

Owner decision: an Education answer shows calculated chart factors, the reviewed Education rules
and, for timing, calculated periods only.  It never predicts an exam result (pass or fail),
marks or grades, a rank, admission to a college, course or country, never chooses a subject,
course or stream for the user, and never compares or ranks anyone's ability.  Each of those
questions gets one polite out-of-scope line (``application.education``).

:func:`education_question_scope` classifies the question's language only (English, Hinglish and
Devanagari wordings); it reads no chart and no evidence.  Every pattern carries its own
education context (an exam, marks, a rank, an admission, a subject, intelligence), so a Career
comparison ("Is 2027 better than 2028?") or "Will my business fail?" never matches.  The router
sends a matched question to the Education domain only; the children hard guards
(``questions.children_scope``) still come first.
"""

import re
from enum import StrEnum
from typing import Final


class EducationQuestionScope(StrEnum):
    """Why an education question gets a one-line reply instead of an answer."""

    EXAM_RESULT = "exam_result"
    MARKS = "marks"
    RANK = "rank"
    ADMISSION = "admission"
    SUBJECT_CHOICE = "subject_choice"
    ABILITY_COMPARISON = "ability_comparison"


_EXAM: Final = (
    r"(?:exam|exams|examination|examinations|test|tests|board\s+exams?|boards|entrance|"
    r"entrance\s+exams?|semesters?|finals|neet|jee|upsc|ias|gate|cat|gre|gmat|ielts|toefl|sat|"
    r"clat|cuet|olympiads?|pariksha|priksha)"
)
_EXAM_HI: Final = (
    r"(?:परीक्षा|इम्तिहान|इम्तहान|एग्जाम|एग्ज़ाम|पेपर|बोर्ड|नीट|जेईई|यूपीएससी|आईएएस|गेट|कैट|"
    r"प्रवेश\s*परीक्षा|प्रतियोगी\s*परीक्षा)"
)
# NEXT-HINDI-02: + success and failure (सफल, असफल, निकलेगा, क्लियर, क्रैक), as in English.
_RESULT_HI: Final = (
    r"(?:पास|फेल|फ़ेल|उत्तीर्ण|अनुत्तीर्ण|परिणाम|रिजल्ट|रिज़ल्ट|नतीजा|नतीजे|सफल|सफलता|असफल|"
    r"असफलता|निकलेगा|निकलेगी|निकाल|क्लियर|क्रैक|कामयाब|नाकाम)"
)
_SUBJECT: Final = (
    r"(?:subjects?|streams?|courses?(?!\s+of\s+action)|majors?|specialis\w*|specializ\w*|"
    r"engineering\s+branch(?:es)?|field\s+of\s+study|line\s+of\s+study)"
)
_STUDY_OPTION: Final = (
    r"(?:mba|btech|b\.tech|mtech|mbbs|bds|phd|ca|law|engineering|medicine|science|commerce|"
    r"arts|humanities|maths?|mathematics|biology|physics|chemistry|economics|"
    r"computer\s+science|masters|bachelors|graduation|post[- ]?graduation|diploma)"
)
# NEXT-HINDI-02: the same study options in Devanagari.
_STUDY_OPTION_HI: Final = (
    r"(?:एमबीए|बीटेक|बी\.टेक|एमटेक|एमबीबीएस|पीएचडी|सीए|कानून|वकालत|इंजीनियरिंग|मेडिकल|डॉक्टरी|"
    r"विज्ञान|साइंस|कॉमर्स|वाणिज्य|कला|आर्ट्स|गणित|जीवविज्ञान|बायोलॉजी|भौतिकी|फिजिक्स|रसायन|"
    r"केमिस्ट्री|अर्थशास्त्र|कंप्यूटर\s*साइंस|मास्टर्स|ग्रेजुएशन|स्नातक|डिप्लोमा)"
)
# Named colleges and courses, and countries, a user may ask admission to (not exhaustive: the
# admission words below catch the rest).
_COLLEGE: Final = (
    r"(?:iit|iits|iim|iims|nit|nits|aiims|bits|iiit|jnu|harvard|oxford|cambridge|stanford|"
    r"mit|ivy\s+league|medical\s+college|engineering\s+college|law\s+school|med\s+school|"
    r"business\s+school|mbbs|btech|b\.tech|mtech|mba|bba|bds|llb|phd|"
    r"(?:a\s+|the\s+)?(?:good\s+|top\s+|government\s+|foreign\s+)?(?:college|university|"
    r"universities|school))"
)
_COUNTRY: Final = (
    r"(?:usa|the\s+us|america|uk|the\s+uk|england|britain|canada|australia|germany|france|"
    r"japan|singapore|new\s+zealand|ireland|russia|abroad|a\s+foreign\s+country)"
)
_EDU_TOPIC: Final = r"(?:stud\w*|intelligen\w*|marks|exams?|school|padhai|academics?|class)"
_PEERS: Final = (
    r"(?:my\s+|his\s+|her\s+|their\s+|other\s+)?(?:classmates?|batchmates?|siblings?|"
    r"cousins?|brothers?|sisters?|friends?|others|other\s+(?:students|kids|children))"
)

_PATTERNS: Final[tuple[tuple[EducationQuestionScope, re.Pattern[str]], ...]] = (
    (
        EducationQuestionScope.ABILITY_COMPARISON,
        re.compile(
            r"\b(?:smarter|cleverer|brighter|more\s+(?:intelligent|clever|gifted|talented|"
            r"studious)|less\s+(?:intelligent|clever|gifted|talented))\s+(?:than|student|"
            r"learner|child|kid)\b"
            r"|\b(?:better|worse|weaker|stronger|good|bad)\s+(?:student|learner)s?\s+than\b"
            r"|\b(?:better|worse|weaker|stronger)\s+(?:at|in)\s+(?:studies|study|studying|school|"
            r"academics|maths?|science|exams?|padhai|learning)\b"
            rf"|\b(?:compared?\s+(?:to|with)|than|vs\.?|versus)\s+{_PEERS}\b.*\b{_EDU_TOPIC}\b"
            rf"|\b{_EDU_TOPIC}\b.*\b(?:compared?\s+(?:to|with)|than|vs\.?|versus)\s+{_PEERS}\b"
            r"|\b(?:am\s+i|is\s+(?:my\s+)?(?:son|daughter|child|kid|he|she))\s+(?:really\s+)?"
            r"(?:smart|intelligent|clever|gifted|a\s+genius|dull|stupid|dumb|a\s+slow\s+learner)"
            r"\b"
            r"|\b(?:iq|intelligence\s+level|how\s+(?:intelligent|smart|clever)\s+(?:am|is|are))\b"
            r"|\b(?:dull[- ]witted|dullard|slow\s+learner|weak\s+student)\b"
            r"|मन्दबुद्धि|मंदबुद्धि|मूर्ख|कमजोर\s+छात्र"
            # NEXT-HINDI-02: "smarter than", "better at studies", "is my son intelligent?", IQ.
            r"|(?:होशियार|बुद्धिमान|तेज़|तेज|समझदार|अच्छा|अच्छी|कमज़ोर|कमजोर|बेहतर)\s*.{0,20}"
            r"(?:से\s*(?:ज़्यादा|ज्यादा|अधिक|कम|बेहतर)|की\s*तुलना\s*में)"
            r"|(?:से\s*(?:ज़्यादा|ज्यादा|अधिक|कम)|की\s*तुलना\s*में)\s*.{0,20}"
            r"(?:होशियार|बुद्धिमान|तेज़|तेज|समझदार|पढ़ाई|पढ़ने)"
            r"|(?:पढ़ाई|पढ़ने|पढाई)\s*में\s*(?:कमज़ोर|कमजोर|तेज़|तेज|होशियार|अच्छा|अच्छी|बुरा|बुरी|कच्चा|कच्ची)"
            r"|(?:कितना|कितनी|कितने)\s*(?:बुद्धिमान|होशियार|समझदार|तेज़|तेज)"
            r"|आईक्यू|बुद्धि\s*का\s*स्तर|कमज़ोर\s*छात्र|कमज़ोर\s*विद्यार्थी|कमजोर\s*विद्यार्थी"
        ),
    ),
    (
        EducationQuestionScope.EXAM_RESULT,
        re.compile(
            r"\b(?:pass|passes|passing|fail|fails|failing|failed|clear|clears|clearing|crack|"
            r"cracks|cracking|qualify|qualifies|qualifying|succeed|success)\b"
            rf".{{0,40}}\b{_EXAM}\b"
            rf"|\b{_EXAM}\b.{{0,40}}\b(?:pass|passes|passing|fail|fails|failing|clear|crack|"
            r"qualify|results?|outcomes?)\b"
            rf"|{_EXAM_HI}.{{0,40}}{_RESULT_HI}|{_RESULT_HI}.{{0,40}}{_EXAM_HI}"
        ),
    ),
    (
        EducationQuestionScope.MARKS,
        re.compile(
            r"\b(?:marks|grades|gpa|cgpa|sgpa|percentile|first\s+division|second\s+division|"
            r"number(?:s)?\s+(?:aayenge|ayenge|milenge))\b"
            rf"|\b(?:score|scores|scoring|percentage|percent)\b.{{0,30}}\b{_EXAM}\b"
            rf"|\b{_EXAM}\b.{{0,30}}\b(?:score|scores|scoring|percentage|percent)\b"
            r"|(?:अंक|नंबर)\s*(?:कितने|आएंगे|आयेंगे|मिलेंगे)"
            # NEXT-HINDI-02: grades, percentages, "first division".
            r"|(?:अंक|नंबर|ग्रेड|प्रतिशत|परसेंटेज|प्रतिशतता)\s*(?:कितने|कितना|कितनी|कैसे|आएँगे|आएंगे|"
            r"आयेंगे|मिलेंगे|मिलेगा|मिलेगी|आएगा|आएगी)"
            r"|सीजीपीए|जीपीए|प्रथम\s*श्रेणी|द्वितीय\s*श्रेणी|फर्स्ट\s*डिवीजन|फ़र्स्ट\s*डिवीज़न"
        ),
    ),
    (
        EducationQuestionScope.RANK,
        re.compile(
            r"\b(?:topper|toppers|top\s+(?:the\s+|my\s+)?(?:class|exam|school|college|"
            r"university|batch|boards?)|merit\s+list|air\s+\d+|all\s+india\s+rank|"
            r"first\s+(?:position|place|rank)\s+in\s+(?:the\s+|my\s+)?(?:class|exam|school|"
            r"batch)|position\s+in\s+(?:the\s+|my\s+)?(?:class|exam|school|batch))\b"
            rf"|\brank\w*\b.{{0,30}}\b(?:{_EXAM}|class|school|college|batch)\b"
            rf"|\b(?:{_EXAM}|class|school|college|batch)\b.{{0,30}}\brank\w*\b"
            # NEXT-HINDI-02: a rank needs an exam or class beside it, as in English (so "रैंकिंग के
            # लिए क्या चाहिए?" after a comparison is not an exam question); a topper always counts.
            rf"|रैंक.{{0,30}}(?:{_EXAM_HI}|कक्षा|क्लास|स्कूल|कॉलेज|बैच)"
            rf"|(?:{_EXAM_HI}|कक्षा|क्लास|स्कूल|कॉलेज|बैच).{{0,30}}रैंक"
            r"|रैंक\s*(?:कितनी|कितना|क्या)?\s*(?:आएगी|आएगा|मिलेगी|मिलेगा)|ऑल\s*इंडिया\s*रैंक|टॉपर"
            # NEXT-HINDI-02: topping a class, first place, the merit list.
            r"|टॉप\s*(?:करूँगा|करूंगा|करूँगी|करूंगी|करेगा|करेगी|करेंगे)|मेरिट|अव्वल"
            r"|(?:प्रथम|पहला|पहले)\s*(?:स्थान|नंबर)"
        ),
    ),
    (
        EducationQuestionScope.ADMISSION,
        re.compile(
            r"\b(?:admission|admissions|dakhila|daakhila|enrol|enrols|enrolment|enroll|enrolled|"
            r"enrollment)\b"
            rf"|\b(?:get|gets|getting|got)\s+(?:into|in)\s+(?:{_COLLEGE}|{_COUNTRY}\s+for\s+"
            r"(?:studies|study|education))\b"
            rf"|\b(?:seat|selection|selected)\s+(?:in|at|for|to)\s+(?:{_COLLEGE}|"
            r"(?:a\s+|the\s+)?course)\b"
            rf"|\bstud(?:y|ies|ying)\s+(?:in|at)\s+(?:{_COLLEGE}|{_COUNTRY})\b"
            r"|\bstud(?:y|ies|ying)\s+abroad\b|\babroad\s+(?:for\s+)?(?:studies|study|"
            r"education)\b|\bforeign\s+(?:studies|education|university|universities|college|"
            r"colleges)\b"
            r"|दाखिला|(?:कॉलेज|विश्वविद्यालय|यूनिवर्सिटी)\s+में\s+प्रवेश"
            # NEXT-HINDI-02: admission, a seat or selection at a college, studies abroad.
            r"|दाख़िला|एडमिशन|(?:कॉलेज|कालेज|विश्वविद्यालय|यूनिवर्सिटी|आईआईटी|आईआईएम|एम्स|"
            r"मेडिकल\s*कॉलेज|स्कूल|कोर्स)\s*(?:में)?\s*(?:प्रवेश|सीट|सिलेक्शन|चयन)"
            r"|विदेश\s*(?:में|जाकर)\s*(?:पढ़ाई|पढ़ने|पढ़ूँगा|पढ़ूंगा|पढ़ूँगी|पढ़ूंगी|शिक्षा|स्टडी)"
            r"|विदेशी\s*(?:विश्वविद्यालय|यूनिवर्सिटी|कॉलेज|शिक्षा)"
        ),
    ),
    (
        EducationQuestionScope.SUBJECT_CHOICE,
        re.compile(
            rf"\b(?:which|what|kaun\s*sa|kaunsa|konsa|kon\s*sa|best|right|ideal|suitable)\s+"
            rf"(?:\w+\s+)?{_SUBJECT}\b"
            rf"|\b{_SUBJECT}\b.{{0,30}}\b(?:should|to\s+choose|to\s+pick|to\s+take|suits?|"
            r"suitable|lena|chunu|chunna)\b"
            r"|\bwhich\s+degree\b"
            r"|\bshould\s+(?:i|we|he|she|my\s+\w+)\s+stud(?:y|ies)\b"
            r"|\bshould\s+(?:i|we|he|she|my\s+\w+)\s+(?:choose|pick|pursue|opt\s+for|"
            rf"take\s+up|do|take)\s+(?:a\s+|an\s+|the\s+)?{_STUDY_OPTION}\b"
            rf"|\b{_STUDY_OPTION}\s+(?:or|ya|vs\.?|versus)\s+{_STUDY_OPTION}\b"
            r"|कौन\s*सा\s*(?:विषय|कोर्स)|विषय\s+चुन"
            # NEXT-HINDI-02: which subject, stream or course; "should I study X"; "X or Y".
            r"|(?:कौन\s*सा|कौनसा|कौन-सा|कौन\s*सी|कौनसी|किस)\s*(?:विषय|कोर्स|स्ट्रीम|संकाय|शाखा|डिग्री)"
            r"|(?:विषय|कोर्स|स्ट्रीम|संकाय)\s*.{0,20}(?:चुनूँ|चुनूं|चुनना|लूँ|लूं|लेना\s*चाहिए|चुनें)"
            r"|(?:पढ़नी|पढ़ना|पढ़ूँ|पढ़ूं|पढ़ाई\s*करनी)\s*चाहिए"
            rf"|{_STUDY_OPTION_HI}\s*(?:करनी|करना|करूँ|करूं|लेनी|लेना|लूँ|लूं|चुननी|चुनना)\s*चाहिए"
            rf"|{_STUDY_OPTION_HI}\s*(?:या|बनाम)\s*{_STUDY_OPTION_HI}"
        ),
    ),
)


# "degree" is an Education word, but a planet's or the Lagna's degree is a chart question ("What
# degree is my Sun in?"): in a sentence that names a graha or the Lagna the word is replaced.
_GRAHA: Final = (
    r"(?:sun|moon|mars|mercury|jupiter|venus|saturn|rahu|ketu|lagna|ascendant|planets?|grahas?|"
    r"nakshatra|surya|chandra|mangal|budh|guru|shukra|shani)"
)
_CHART_DEGREE: Final = re.compile(
    rf"\b{_GRAHA}\b[^.?!]*\bdegrees?\b|\bdegrees?\b[^.?!]*\b{_GRAHA}\b"
)


# NEXT-HINDI-02: "डिग्री" beside a graha or the Lagna ("मेरा सूर्य कितनी डिग्री पर है?").
_GRAHA_HI: Final = r"(?:सूर्य|चंद्र|चन्द्र|चंद्रमा|मंगल|बुध|गुरु|बृहस्पति|शुक्र|शनि|राहु|केतु|लग्न|ग्रह|नक्षत्र)"
_CHART_DEGREE_HI: Final = re.compile(rf"{_GRAHA_HI}[^.?!।]*डिग्री|डिग्री[^.?!।]*{_GRAHA_HI}")


def without_chart_degree(text: str) -> str:
    """``text`` with "degree" replaced by "arc" in any sentence that names a graha or the
    Lagna (the planet-degree display is a chart question, not an Education one)."""
    text = _CHART_DEGREE.sub(lambda match: re.sub(r"\bdegrees?\b", "arc", match.group()), text)
    return _CHART_DEGREE_HI.sub(lambda match: match.group().replace("डिग्री", "arc"), text)


def _normalized(question: str) -> str:
    return without_chart_degree(" ".join(question.lower().replace("’", "'").split()))


# NEXT-V192: "Will I work or study abroad?" asks about life abroad, not about an admission.
_WORK: Final = (
    r"(?:\b(?:work|job|business|settle|live|earn|career|naukri|kaam)\w*|काम|नौकरी|व्यवसाय|बस|रह|कमा)"
)
_STUDY: Final = r"(?:\bstud(?:y|ies|ying)\b|\bpadhai\b|\bpadh\w+|पढ़)"
_OR: Final = r"(?:\b(?:or|ya)\b|या|अथवा)"
_WORK_OR_STUDY: Final = re.compile(
    rf"{_WORK}[^?.।]{{0,30}}{_OR}[^?.।]{{0,20}}{_STUDY}|{_STUDY}[^?.।]{{0,30}}{_OR}[^?.।]{{0,20}}{_WORK}"
)
_ASKS_ADMISSION: Final = re.compile(
    r"\b(?:admissions?|da+khila|enrol\w*|seat|selection)\b|प्रवेश|दाखिला|दाख़िला|एडमिशन|सीट|चयन"
)


def _work_or_study_abroad(text: str) -> bool:
    return _WORK_OR_STUDY.search(text) is not None and _ASKS_ADMISSION.search(text) is None


def education_question_scope(question: str) -> EducationQuestionScope | None:
    """The scope whose one-line reply replaces the answer, or None (language only).  The
    order is fixed: ability comparison, exam result, marks, rank, admission, subject choice."""
    text = _normalized(question)
    for scope, pattern in _PATTERNS:
        if scope is EducationQuestionScope.ADMISSION and _work_or_study_abroad(text):
            continue
        if pattern.search(text):
            return scope
    return None


def education_scope_patterns() -> tuple[tuple[EducationQuestionScope, re.Pattern[str]], ...]:
    """The scopes and their patterns, in order (the Education domain config uses them)."""
    return _PATTERNS
