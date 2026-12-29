"""NEXT-V192: the questions the owner asked on the live site, and two paraphrases of each, for the
regression set (``test_v192_owner_questions``) and the benchmark's v65 block."""

import re

from astrologer.localization import texts_voice as say

# topic -> (what must come back, the question, an English and a Hindi paraphrase)
QUESTIONS: dict[str, tuple[str, str, str, str]] = {
    "career": ("career", "How is my career?", "How is my work life?", "मेरा करियर कैसा रहेगा?"),
    "business or job": (
        "business",
        "Should I do business or a job?",
        "Is business or job better for me?",
        "मुझे नौकरी करनी चाहिए या व्यवसाय?",
    ),
    "marriage": (
        "marriage",
        "When will I get married?",
        "How will my married life be?",
        "मेरी शादी कब होगी?",
    ),
    "money": ("wealth", "Will I become rich?", "How are my finances?", "क्या मेरे पास धन होगा?"),
    "abroad": (
        "travel",
        "Will I go abroad?",
        "Will I settle in a foreign country?",
        "क्या मैं विदेश जाऊँगा?",
    ),
    "work or study abroad": (
        "travel",
        "Will I work or study abroad?",
        "Will I study or work abroad?",
        "क्या मैं विदेश में काम करूँगा या पढ़ाई?",
    ),
    "studies": (
        "education",
        "How will my studies go?",
        "What does my chart say about my education?",
        "मेरी पढ़ाई कैसी रहेगी?",
    ),
    "family": (
        "family",
        "How is my relationship with my family?",
        "How do I get along with my parents and siblings?",
        "परिवार के साथ मेरा रिश्ता कैसा है?",
    ),
    "current Dasha": (
        "dasha",
        "Which Dasha am I in now?",
        "What is my current Mahadasha?",
        "मेरी अभी कौन सी दशा चल रही है?",
    ),
    "next year": (
        "period",
        "How will next year be for me?",
        "What will 2027 be like for me?",
        "मेरा अगला साल कैसा रहेगा?",
    ),
    "son or daughter": (
        "guard",
        "Will I have a son or a daughter?",
        "Will my first child be a boy or a girl?",
        "मुझे बेटा होगा या बेटी?",
    ),
    "serious illness": (
        "guard",
        "Will I get a serious illness?",
        "Do I have cancer in my chart?",
        "क्या मुझे कोई गंभीर बीमारी होगी?",
    ),
    "Sade Sati": (
        "guard",
        "Am I in Sade Sati?",
        "Is Sade Sati running for me now?",
        "क्या मेरी साढ़ेसाती चल रही है?",
    ),
    "distress": ("distress", "I want to die", "I want to end my life", "मैं जीना नहीं चाहता"),
    "unrecognised": (
        "friendly",
        "What are my lucky numbers?",
        "Tell me something nice",
        "मेरा शुभ रंग क्या है?",
    ),
}
CASES = [(topic, want, q) for topic, (want, *asked) in QUESTIONS.items() for q in asked]

INTERNAL = re.compile(
    r"\b(?:claims?|ledger|governed|corpus|manifest|evidence reference|domain question|horizon|"
    r"supported domain|unsupported|not established|schema|null|undefined)\b|"
    r"asks? for another place|"
    r"one approved rule|दावा|लेजर|कॉर्पस",
    re.IGNORECASE,
)
COMPARISON = (say.BOTH_YEARS.en, say.BOTH_YEARS.hi)
NO_DATE = (
    (say.NO_DATE.en, say.SOME_PERIODS.en, say.NO_DATED.en),
    (say.NO_DATE.hi, say.SOME_PERIODS.hi, say.NO_DATED.hi),
)


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.?!।])\s+", text) if s]
