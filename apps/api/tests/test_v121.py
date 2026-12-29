"""NEXT-V121: the owner's calibration of the fear rule (2026-12-24), the five readings it released,
and the evidence notes that name death or a fall from royal position."""

import re
from datetime import datetime
from typing import Any

import pytest
from before_v11 import hindi_v4
from fastapi.testclient import TestClient

from astrologer.application.provisional import (
    NOTE_HELD_BY_GUARD,
    TRANSLATION_HELD_BY_GUARD,
    _children_guarded,
)
from astrologer.common.config import Settings
from astrologer.composition.children_guard import SOURCE_HELD_NOTICE
from astrologer.composition.fear_guard import evidence_note_violation, fear_sweep_violation
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.composition.models import REVIEWED_COMMENTARY_LABEL
from astrologer.knowledge import hindi_expert_texts
from astrologer.knowledge.career_timing_readings import ACTIVE_CAREER_TIMING_READINGS
from astrologer.knowledge.commentary import CommentaryLibrary
from astrologer.knowledge.fear_release import release_hindi
from astrologer.knowledge.fear_sweep import HOLDS, RELEASED, held_rule_ids, is_held
from astrologer.knowledge.general_approval import (
    ACTIVE_PROVISIONAL_CORPUS,
    ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
)
from astrologer.knowledge.signification_admit02_v1 import ACTIVE_SIGNIFICATION_CORPUS
from astrologer.main import create_app

RULE = "bphs.d1.house_lord.10.in_6_or_12.v1"

# --- the evidence notes --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("note", "kind"),
    [
        ("The verse's other clauses include death.", "death"),
        ("They include the husband and Death.", "death"),
        # Denied, and still named: a note may not contain the word at all.
        ("The reading does not mean death.", "death"),
        ("मृत्युगेह is the eighth house.", "death"),
        ("The Sanskrit names the eighth lord (मृत्युपति).", "death"),
        ("The Hindi gives मरण.", "death"),
        ("a fall from royal position is not drafted", "royal_fall"),
        ("the fall from a royal position", "royal_fall"),
        ("राज्यापभ्रंश is not a children theme", "royal_fall"),
        ("पुत्रराज्यापभ्रंशादि", "royal_fall"),
        ("The Hindi reads राज्य के स्खलन का विचार.", "royal_fall"),
        ("राजपद से पतन", "royal_fall"),
    ],
)
def test_a_note_naming_death_or_a_fall_from_royal_position_is_held(note: str, kind: str) -> None:
    found = evidence_note_violation(note)
    assert found is not None and found.startswith(f"fear_sweep_{kind}:"), found


@pytest.mark.parametrize(
    "note",
    [
        "Modern rendering of royal shelter as authority.",
        "राज्य is rendered as authority, office or status.",
        "The PDF text layer reads राज्यविदुम for राज्यविद्रुम.",
        "स्मरण (remembrance) is not drafted.",
        "The verse falls in the chapter on houses.",
        "The deadline of the edition is not known.",
    ],
)
def test_a_note_that_names_neither_is_shown(note: str) -> None:
    assert evidence_note_violation(note) is None


@pytest.mark.parametrize(
    "text", ["यह मृत्यु से जुड़ा है।", "यह मरण का भाव है।", "यह राजपद से पतन बताता है।", "वह पदच्युत होता है।"]
)
def test_the_hindi_guard_names_them_too(text: str) -> None:
    assert any(v.startswith("hindi_fear_sweep:") for v in hindi_guard_violations(text)), text


def _records() -> list[tuple[str, Any, str | None]]:
    """Every provisional rule, signification and timing reading, shown or held."""
    return [
        *(
            (r.rule_id, r, r.held_reason or r.translation_held_reason)
            for r in ACTIVE_PROVISIONAL_CORPUS.rules
        ),
        *(
            (t.term_id, t, t.translation_held_reason)
            for t in ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS.terms
        ),
        *((r.reading_id, r, None) for r in ACTIVE_CAREER_TIMING_READINGS.readings),
    ]


# The notes hidden since NEXT-V121; the others that name either word were hidden already, for
# another word the fear rule bars (enemies, theft, lost).
NEWLY_HIDDEN = {
    ("provisional.bphs.d1.house_lord.2.equals_8.wealth.v1", "interpretive_reasoning"),
    ("provisional.bphs.timing.career.10th_lord.dasha.v1", "interpretive_reasoning"),
    ("provisional.signification.bhava.5.buddhi", "held_reason"),
    ("provisional.signification.bhava.5.progeny", "held_reason"),
    ("provisional.signification.bhava.5.progeny", "interpretive_reasoning"),
    ("provisional.signification.bhava.5.vidya", "held_reason"),
    ("provisional.signification.bhava.5.vidya", "interpretive_reasoning"),
    ("provisional.signification.bhava.7.jaya", "held_reason"),
    ("provisional.signification.graha.jupiter.progeny", "held_reason"),
}


def test_no_evidence_note_of_any_record_names_them() -> None:
    word = re.compile(r"\bdeath|\bfall from\b|मृत्यु|मरण|भ्रंश|स्खलन", re.IGNORECASE)
    hidden = set()
    records = _records()
    assert len(records) == 58
    for item_id, record, held_reason in records:
        view = _children_guarded(
            item_id,
            record.justification,
            statement=record.statement,
            placement="Your D1 second-house lord is placed in the eighth house.",
            wording_held=False,
            translation_held=held_reason is not None,
            held_reason=held_reason,
        ).justification
        notes = {
            "interpretive_reasoning": view.interpretive_reasoning,
            "transcription_notes": view.transcription_notes,
            "held_reason": view.held_reason,
            **{f"convention {i}": text for i, text in enumerate(view.conventions)},
        }
        for name, text in notes.items():
            assert text is None or word.search(text) is None, (item_id, name)
        assert view.draft_translation is None or word.search(view.draft_translation) is None
        before = {
            "interpretive_reasoning": record.justification.interpretive_reasoning,
            "held_reason": held_reason,
        }
        for name, text in before.items():
            if text is not None and word.search(text) and fear_sweep_without_the_new(text) is None:
                hidden.add((item_id, name))
                assert notes[name] in {NOTE_HELD_BY_GUARD, TRANSLATION_HELD_BY_GUARD}
        # A verse that names neither is quoted; one that does is held since NEXT-V122.
        if view.original_text_held:
            assert view.original_text == SOURCE_HELD_NOTICE
        else:
            assert word.search(view.original_text) is None
            assert view.original_text == record.justification.original_text
    assert hidden == NEWLY_HIDDEN


def fear_sweep_without_the_new(text: str) -> str | None:
    from astrologer.composition.fear_guard import _LIMIT, FEAR_SWEEP

    remaining = _LIMIT.sub(" ", text)
    kinds = [kind for kind in FEAR_SWEEP if kind not in {"death", "royal_fall"}]
    return next((kind for kind in kinds if FEAR_SWEEP[kind].search(remaining)), None)


# --- the calibration -----------------------------------------------------------------------------


def test_exactly_five_readings_are_released_and_the_rest_stays_held() -> None:
    assert set(RELEASED) == {
        RULE,
        "career.natal.lord10_in_6",
        "career.natal.lord10_in_12",
        "bphs.signification.bhava.6",
        "bphs.signification.bhava.12",
    }
    assert not set(RELEASED) & set(HOLDS) and len(HOLDS) == 29 - 5
    assert not held_rule_ids() and not any(is_held(item) for item in RELEASED)
    for release in RELEASED.values():
        assert release.hold.kind and release.hold.why and len(release.why) > 20
    kinds = [item.split(".")[0] for item in HOLDS]
    assert kinds.count("transit") == 19 and kinds.count("yoga") == 2
    assert {"matching.koota.nadi.v1", "marriage.natal.lord7_in_12"} <= set(HOLDS)
    assert "provisional.bphs.d1.house_lord.2.equals_5.wealth.v1" in HOLDS


@pytest.mark.parametrize(
    "text",
    [
        "In the sixth house it can indicate competition, disputes, subordinate or service "
        "environments, overcoming opposition, and work involving problem solving.",
        "It can indicate behind-the-scenes work, expenditure of effort, and work away.",
        "Your 6th house is the house of service, effort and opposition.",
        "houses it rules: 6th house (adversaries, opposition, competition)",
        "house it occupies: 12th house (expenditure).",
    ],
)
def test_a_neutral_signification_passes(text: str) -> None:
    assert fear_sweep_violation(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "You will face opposition at work.",
        "There will be disputes with colleagues.",
        "It names competition and disputes.",
        "This period brings heavy expenditure.",
        "Adversaries trouble you in this period.",
        "Overcoming opposition, you still lose money.",
        "The 12th house (expenditure and loss) is active.",
        "A period of theft and danger.",
        "The person is separated from relatives.",
        "It speaks of the prospects of children.",
        "He dies in a foreign land.",
    ],
)
def test_a_prediction_of_misfortune_is_still_barred(text: str) -> None:
    assert fear_sweep_violation(text) is not None


def test_the_released_readings_carry_the_label_they_had() -> None:
    library = CommentaryLibrary()
    for house in (6, 12):
        record = library._approved[f"career.natal.lord10_in_{house}"]
        assert record.label == REVIEWED_COMMENTARY_LABEL
        entry = ACTIVE_SIGNIFICATION_CORPUS.bhava(house)
        assert entry is not None and entry.review.status.value == "reviewed"


@pytest.mark.usefixtures("before_v124")
def test_the_release_of_the_hindi_restores_four_records_and_no_other() -> None:
    before = hindi_v4()
    after, released, refused = release_hindi(before)
    assert released == ["1.31", "2.3", "3.6", "3.10"] and refused == []
    shipped = hindi_expert_texts.load_corpus()
    assert after.records == shipped.records and shipped.version == "v5"
    assert {r.item_id for r in shipped.records if r.status == "HELD"} == {
        *("1.4", "1.8", "2.31", "3.11")
    }
    # Done once: nothing is left to release.
    assert release_hindi(shipped) == (shipped, [], [])
    # It approves nothing: without the reviewer's approval a text is refused.
    bare = before.model_copy(
        update={"records": tuple(r.model_copy(update={"approval": None}) for r in before.records)}
    )
    unchanged, none, refusals = release_hindi(bare)
    assert unchanged == bare and none == [] and len(refusals) == 4


# --- in the answers ------------------------------------------------------------------------------


@pytest.mark.parametrize(("time", "house"), [("18:00:00", 6), ("06:00:00", 12)])
def test_a_career_answer_shows_the_rule_its_commentary_and_the_themes(
    time: str, house: int
) -> None:
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    body = {
        "birth_input": {
            "birth_date": "1990-03-10",
            "birth_time": time,
            "timezone": "Asia/Kolkata",
            "latitude": 28.6139,
            "longitude": 77.209,
        },
        "as_of": datetime(2026, 12, 20).isoformat() + "Z",
        "question": "How is my career in 2027?",
    }
    # NEXT-V192: the themes of a period are in Hindi on a Hindi page.
    for language, said, withheld, sixth, twelfth in (
        (
            "en",
            "competition, disputes, subordinate or service environments",
            "is withheld",
            "(adversaries, opposition, competition)",
            "(expenditure)",
        ),
        (
            "hi",
            "प्रतिस्पर्धा, विवाद, अधीनस्थ या सेवा-परिवेश",
            "रोके गए",
            "(प्रतिपक्ष, असहमति, प्रतिस्पर्धा)",
            "(धन का उपयोग)",
        ),
    ):
        response = client.post("/api/v1/analyze", json={**body, "language": language})
        assert response.status_code == 200
        data = response.json()
        answer = data["answers"][0]
        assert said in answer["answer"] and withheld not in answer["answer"]
        assert sixth in answer["answer"]
        assert twelfth in answer["answer"]
        assert f'"career.natal.lord10_in_{house}"' in response.text
        if language == "hi":
            block = data["localization"]
            assert block.get("fallback") != "english" and not block["untranslated"]
