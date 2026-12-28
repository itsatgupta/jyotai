"""NEXT-V160 step 0: a sentence of the older answers is said once: the natal section leaves out a
lord's sign dignity when the chart factors below it say it.  Synthetic births only."""

import re
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.common.config import Settings
from astrologer.main import create_app

BIRTHS = (
    ("1960-04-01", "12:00:00", "UTC", 0, 0),
    ("1990-01-15", "09:30:00", "Asia/Kolkata", 28.46, 77.03),
    ("1975-08-09", "18:20:00", "Asia/Kolkata", 13.08, 80.27),
)
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")


@pytest.mark.parametrize("birth", BIRTHS)
@pytest.mark.parametrize("area", ["wealth", "children", "education", "property", "marriage"])
def test_no_section_repeats_a_sentence_of_another(birth: Any, area: str) -> None:
    client = TestClient(create_app(Settings(_env_file=None, llm_enabled=False)))  # type: ignore[call-arg]
    day, time, zone, latitude, longitude = birth
    reply = client.post(
        "/api/v1/analyze",
        json={
            "birth_input": {
                "birth_date": day,
                "birth_time": time,
                "timezone": zone,
                "latitude": latitude,
                "longitude": longitude,
            },
            "as_of": "2026-06-15T00:00:00Z",
            "question": f"What does my chart say about {area}?",
        },
    )
    assert reply.status_code == 200
    for answer in reply.json()["answers"]:
        said = [
            sentence
            for section in answer["consultation_sections"]
            for sentence in _SENTENCE.split(section["text"])
        ]
        assert len(said) == len(set(said)), area


def test_a_dignity_the_chart_factors_lack_stays_in_the_natal_section() -> None:
    from astrologer.application.domain_pipeline import _already_said
    from astrologer.composition.models import SynthesisSentence

    dignity = "Calculated fact (sign dignity): your 11th lord, Saturn, is in its own sign."
    factors = (SynthesisSentence(text=f"Your 11th lord is Saturn. {dignity}"),)
    assert _already_said(dignity, factors) and not _already_said(dignity, ())
