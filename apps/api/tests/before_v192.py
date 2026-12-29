"""NEXT-V192: release 1.9.0, for the replays of the v63 and earlier baselines: its consultation and
question router (kept whole in ``release_190_*.py``), its wording where no timing rule or reading
applies, and the evidence under a reading in English on a Hindi page."""

import re
from typing import Any, Final

import pytest

# (English, Hindi) of the four lines NEXT-V192 words plainly.
NO_READING: Final = (
    "No reviewed interpretation is currently available for this area from the active governed "
    "corpus.",
    "सक्रिय नियंत्रित संग्रह में इस क्षेत्र के लिए अभी कोई समीक्षित व्याख्या उपलब्ध नहीं है।",
)
TIMING: Final = (
    "Timing is not established by the current governed evidence.",
    "वर्तमान नियंत्रित साक्ष्य से समय स्थापित नहीं होता।",
)
NO_WINDOW: Final = (
    "No reviewed Career timing window is currently established from the active governed timing "
    "corpus.",
    "सक्रिय नियंत्रित समय-संग्रह से अभी कोई समीक्षित करियर समय-अवधि स्थापित नहीं है।",
)
PAST: Final = (
    "The requested period is outside the supported forward Career timing horizon; no timing rule "
    "was evaluated for it."
)


def replies_190() -> dict[str, tuple[str, str]]:
    """The replies that suggest a question, by their English: that question was in English in the
    Hindi too, with the area it names as a quotation."""
    from astrologer.localization import texts_replies

    found = {}
    for item in texts_replies.TEXTS:
        english, hindi = item[0], item[1]
        asked = re.search(r'ask "(What does my chart say about [^"]+)"', english)
        if asked:
            quoted = asked.group(1).replace("{DOM}", "{Q}")
            hindi = re.sub('"मेरी कुंडली [^"]+"', f'"{quoted.replace("{Q}", "{Q1}")}"', hindi)
            found[english] = (
                english.replace(asked.group(1), quoted),
                hindi.replace("{DOM3}", "{DOM2}"),
            )
        elif '"… कब …?"' in hindi:
            found[english] = (english, hindi.replace('"… कब …?"', '"When …?"'))
    return found


def restore(monkeypatch: pytest.MonkeyPatch) -> None:
    import consultation_quality_benchmark as benchmark
    import release_190_consultation as old_consultation
    import release_190_router as old_router

    from astrologer.api import analyze as api
    from astrologer.application import (
        analyze,
        career_domain,
        consultation,
        detailed_answer,
        texts_say,
    )
    from astrologer.composition import composer, senior_composer
    from astrologer.localization import catalogue, localize, special
    from astrologer.localization.patterns import compile_entry
    from astrologer.questions import education_scope, router

    monkeypatch.setattr(old_consultation, "question_domains", old_router.question_domains)
    monkeypatch.setattr(api, "ConsultationService", old_consultation.ConsultationService)
    # The store is the current one, and raises the current error.
    monkeypatch.setattr(old_consultation, "ConsultationError", consultation.ConsultationError)
    monkeypatch.setattr(analyze, "QuestionIntentRouter", old_router.QuestionIntentRouter)
    monkeypatch.setattr(router, "question_domains", old_router.question_domains)
    monkeypatch.setattr(education_scope, "_work_or_study_abroad", lambda text: False)

    # The owner's questions are asked of the current release only.
    monkeypatch.setattr(benchmark, "_run_owner_questions", lambda: ([], {}))

    monkeypatch.setattr(career_domain, "_NO_MATCH_MESSAGE", NO_WINDOW[0])
    monkeypatch.setattr(career_domain, "_PAST_MESSAGE", PAST)
    monkeypatch.setattr(detailed_answer, "_NO_MATCH", NO_READING[0])
    monkeypatch.setattr(texts_say, "_NATURAL_HOUSES", {})
    for module in (detailed_answer, composer, senior_composer):
        monkeypatch.setattr(module, "_TIMING", TIMING[0])

    old = replies_190()
    entries = []
    for area, texts in catalogue.AREAS:
        compiled = [entry for entry in catalogue.CATALOGUE if entry.area == area]
        entries += [
            compile_entry(area, *old[text[0]]) if area == "replies" and text[0] in old else entry
            for text, entry in zip(texts, compiled, strict=True)
        ]
    lines = (NO_READING, TIMING, NO_WINDOW)
    monkeypatch.setattr(catalogue, "AREAS", (*catalogue.AREAS, ("release_190", lines)))
    entries = (*entries, *(compile_entry("release_190", *line) for line in lines))
    monkeypatch.setattr(catalogue, "CATALOGUE", entries)
    monkeypatch.setattr(localize, "_INDEX", localize._Index(entries))
    monkeypatch.setattr(localize, "EVIDENCE_TEXTS", {})
    monkeypatch.setattr(localize, "reference_hindi", lambda text: None)
    for module in (localize, special):
        monkeypatch.setattr(module, "terms_hindi", lambda text: None)

    def record_expert(value: Any, ctx: Any) -> Any:
        if isinstance(value, str):
            if localize.approved_for(value) is not None or localize._own_hindi(value) is not None:
                return localize._expert(value, ctx)
            if localize._LATIN_RUN.search(value):
                ctx.used_expert.append(value)
            return value
        if isinstance(value, dict):
            return {key: record_expert(item, ctx) for key, item in value.items()}
        if isinstance(value, list):
            return [record_expert(item, ctx) for item in value]
        return value

    monkeypatch.setattr(localize, "_record_expert", record_expert)
