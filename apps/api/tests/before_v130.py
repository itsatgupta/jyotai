"""NEXT-V130: the wording of release 1.2.6 on the open questions of method, English and Hindi, and
its Hindi record, for the replays of the earlier baselines (the ``before_v130`` fixture)."""

from typing import Any, Final

import pytest
from before_v11 import hindi_v6

NO_VERSE: Final = (
    "No verse naming this condition was found in the BPHS edition JyotAI uses or in Phaladeepika "
    "(chapters 6 and 7); it is the condition commonly given, and its source is with the expert "
    "reviewer."
)
_APPROVED: Final = (
    "JyotAI does not use it, and on 25 Dec 2026 Pandit Shastri approved the method as implemented."
)
# Each note on a divisional chart's method: the end of its sentence, as it is and as it was.
NOTES: Final = (
    (f"cyclical hora; {_APPROVED}", "cyclical hora: a question for Pandit Shastri."),
    (f"is a variant; {_APPROVED}", "is a variant, a question for Pandit Shastri."),
)
HINDI: Final[tuple[tuple[str, str], ...]] = (
    (
        "No verse naming this condition was found in the BPHS edition JyotAI uses or in "
        "Phaladeepika (chapters {NUM} and {NUM}); it is the condition commonly given, and its "
        "source is with the expert reviewer.",
        "इस शर्त का नाम लेने वाला कोई श्लोक JyotAI द्वारा प्रयुक्त BPHS संस्करण में या फलदीपिका "
        "(अध्याय {NUM1} और {NUM2}) में नहीं मिला; यह आम तौर पर दी जाने वाली शर्त है, और इसका "
        "स्रोत विशेषज्ञ समीक्षक के पास है।",
    ),
    (
        "v.{NUM}'s last line (two rounds of the signs from {S}) is read by some as a different, "
        "cyclical hora: a question for Pandit Shastri.",
        "श्लोक {NUM1} की अंतिम पंक्ति ({S1} से राशियों के दो चक्कर) को कुछ लोग एक अलग, चक्रीय "
        "होरा के रूप में पढ़ते हैं: यह पंडित शास्त्री के लिए एक प्रश्न है।",
    ),
    (
        "The edition's Hindi applies विलोमेन (in reverse) to the order of the deities (from "
        "Bhima backwards), and its table counts the signs forward from {S}; a reading that "
        "counts the signs backwards in an even sign is a variant, a question for Pandit Shastri.",
        "संस्करण का हिंदी पाठ विलोमेन (उलटे क्रम में) को देवताओं के क्रम पर लागू करता है (भीम से "
        "पीछे की ओर), और उसकी सारणी राशियों को {S1} से आगे गिनती है; सम राशि में राशियों को पीछे "
        "की ओर गिनने वाला पाठ एक पाठांतर है, पंडित शास्त्री के लिए एक प्रश्न।",
    ),
    (
        "The verse names the lords of the halves ({P} and {P}); the D2 chart draws {P}'s hora as "
        "{S} and {P}'s as {S}, the signs they rule (a drawing convention). v.{NUM}'s last line "
        "(two rounds of the signs from {S}) is read by some as a different, cyclical hora: a "
        "question for Pandit Shastri.",
        "श्लोक दोनों आधों के स्वामियों ({P1} और {P2}) का नाम लेता है; D2 कुंडली {P3} की होरा को "
        "{S1} और {P4} की होरा को {S2} के रूप में दिखाती है, वे राशियाँ जिनके वे स्वामी हैं "
        "(चित्रण की एक परंपरा)। श्लोक {NUM1} की अंतिम पंक्ति ({S3} से राशियों के दो चक्कर) को "
        "कुछ लोग एक अलग, चक्रीय होरा के रूप में पढ़ते हैं: यह पंडित शास्त्री के लिए एक प्रश्न "
        "है।",
    ),
)


def restore(monkeypatch: pytest.MonkeyPatch) -> None:
    """The app with the wording and the Hindi record of release 1.2.6."""
    from astrologer.application import vargas, yogas
    from astrologer.knowledge import hindi_expert_texts, review_status, varga_interpretation
    from astrologer.localization import catalogue, localize
    from astrologer.localization.patterns import compile_entry

    monkeypatch.setattr(review_status, "methods_approved_on", lambda: None)
    monkeypatch.setattr(yogas, "NO_VERSE_LOCATED", NO_VERSE)
    sources: dict[str, Any] = dict(varga_interpretation.VARGA_SOURCES)
    changed = 0
    for key, source in sources.items():
        for now, then in NOTES:
            if now in (source.note or ""):
                changed += 1
                sources[key] = source.model_copy(update={"note": source.note.replace(now, then)})
    assert changed == len(NOTES)
    monkeypatch.setattr(vargas, "VARGA_SOURCES", sources)
    hindi = hindi_v6()
    approved = hindi_expert_texts.approved_from(hindi)
    said = hindi_expert_texts.sentence_map(approved)
    monkeypatch.setattr(hindi_expert_texts, "load_corpus", lambda path=None: hindi)
    for module in (hindi_expert_texts, localize):
        monkeypatch.setattr(module, "approved_hindi", lambda: approved)
        monkeypatch.setattr(module, "approved_sentences", lambda: said)
    old = (compile_entry("before_v130", en, hi) for en, hi in HINDI)
    entries = (*catalogue.CATALOGUE, *old)
    # ``before_v125`` builds its own index from the catalogue.
    monkeypatch.setattr(catalogue, "CATALOGUE", entries)
    monkeypatch.setattr(localize, "_INDEX", localize._Index(entries))
