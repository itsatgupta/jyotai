"""NEXT-HINDI-01: Hindi replies (the localization layer, the Hindi wording guard, the endpoints).

The English pipeline is untouched: every English response is byte for byte what it was, and a
Hindi response is built from the finished English one with fixed Hindi DRAFT texts (no language
model).  Admitted rule texts, paraphrases and commentaries stay in English with one Hindi note;
routing never depends on the language.  Synthetic births only."""

import json
import re
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.api import analyze as analyze_api
from astrologer.application.consultation import ConsultationStore
from astrologer.common.brand import as_approved
from astrologer.common.config import Settings
from astrologer.composition.hindi_guard import ALLOWED_LINES, HINDI_GUARDS, hindi_guard_violations
from astrologer.knowledge import hindi_review  # noqa: F401 - binds the name before a fixture
from astrologer.localization import localize as L
from astrologer.localization import texts_pdf
from astrologer.localization.catalogue import CATALOGUE, CATALOGUE_VERSION
from astrologer.localization.patterns import _HINDI_SLOT, compile_entry
from astrologer.localization.terms import ordinal
from astrologer.main import create_app

BIRTH = {
    "birth_date": "1970-03-24",
    "birth_time": "10:00:00",
    "timezone": "UTC",
    "latitude": 0,
    "longitude": 0,
}
DELHI = {
    "birth_date": "1990-01-21",
    "birth_time": "12:00:00",
    "timezone": "Asia/Kolkata",
    "latitude": 28.61,
    "longitude": 77.21,
}
AS_OF = "2026-12-20T00:00:00Z"
_DEVANAGARI = re.compile(r"[\u0900-\u097f]")
_DEVANAGARI_DIGIT = re.compile(r"[०-९]")


@pytest.fixture
def client() -> TestClient:
    analyze_api.consultation_store = ConsultationStore()
    return TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))


def _ask(client: TestClient, question: str, language: str | None = None, **extra: Any) -> Any:
    body: dict[str, Any] = {"birth_input": BIRTH, "as_of": AS_OF, "question": question, **extra}
    if language is not None:
        body["language"] = language
    response = client.post("/api/v1/consultation", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def _texts(response: dict[str, Any]) -> list[str]:
    answers = (response.get("analysis") or {}).get("answers") or []
    found = [response["reply"]] if response.get("reply") else []
    for answer in answers:
        found.append(answer["answer"])
        found += [section["text"] for section in answer.get("consultation_sections") or ()]
    return found


# --- the Hindi wording guard ---------------------------------------------------------------------

GUARD_WORDS = {
    "fear": "यह खतरा है।",
    "fatalism": "यह नियति है।",
    "ranking": "यह वर्ष बेहतर है।",
    "judgement": "यह शुभ समय है।",
    "certainty": "आपकी नौकरी निश्चित रूप से बदलेगी।",
    "child_sex": "आपको बेटा होगा।",
    "childlessness": "यह योग निःसंतान बताता है।",
    "health": "आपको बीमारी है।",
    "dosha": "आपकी कुंडली में दोष है।",
    "remedy": "आप रत्न पहनें।",
    "fear_sweep": "इस समय खर्च और शत्रु बढ़ते हैं।",
}


@pytest.mark.parametrize(("guard", "text"), sorted(GUARD_WORDS.items()))
def test_every_hindi_guard_catches_its_words(guard: str, text: str) -> None:
    assert any(v.startswith(f"hindi_{guard}:") for v in hindi_guard_violations(text))


def test_the_guard_lists_cover_every_existing_guard() -> None:
    assert set(HINDI_GUARDS) == {
        "fear",
        "fatalism",
        "ranking",
        "judgement",
        "certainty",
        "child_sex",
        "childlessness",
        "health",
        "dosha",
        "remedy",
        "fear_sweep",
    }


def test_the_guard_reads_whole_words_only() -> None:
    # मंगल (Mars) is not अमंगल; महापुरुष is not पुरुष; प्रदान is not दान; निर्दोष is not दोष.
    assert hindi_guard_violations("मंगल पंच महापुरुष योग प्रदान करता है, निर्दोष गणना।") == []
    assert hindi_guard_violations("अमंगल")


def test_expert_passages_and_registered_lines_are_set_aside() -> None:
    quoted = "पाठ: The text says शुभ here."
    assert hindi_guard_violations(quoted)
    assert hindi_guard_violations(quoted, ["The text says शुभ here."]) == []
    health = next(line for line, guards in ALLOWED_LINES.items() if guards == {"health"})
    assert hindi_guard_violations(health) == []
    # A registered line may use only its own guards' words.
    assert hindi_guard_violations(health + " यह शुभ है।")


def test_the_refusal_lines_that_must_name_what_they_decline_are_registered() -> None:
    lines = " ".join(ALLOWED_LINES)
    assert "स्वास्थ्य, बीमारी, आयु और चिकित्सा" in lines
    assert "ख़तरे" in lines


# --- the catalogue -------------------------------------------------------------------------------


def test_every_catalogue_text_compiles_and_names_only_its_own_slots() -> None:
    assert CATALOGUE_VERSION == "hindi-texts-v1"
    assert len(CATALOGUE) > 600
    for entry in CATALOGUE:
        assert compile_entry(entry.area, entry.en, entry.hi).slots == entry.slots
        assert _DEVANAGARI.search(entry.hi) or entry.hi in {
            "{P1}",
            "{NAK1}",
            "{S1}: {P1}",
            "{S1}: {PL1}",
        }, entry.en


def test_every_catalogue_text_passes_the_hindi_guard() -> None:
    for entry in CATALOGUE:
        text = _HINDI_SLOT.sub("X", entry.hi)
        allowed = [line for line in ALLOWED_LINES if line in entry.hi]
        remaining = text
        for line in allowed:
            remaining = remaining.replace(_HINDI_SLOT.sub("X", line), " ")
        assert hindi_guard_violations(remaining) == [], (entry.en, entry.hi)


def test_no_catalogue_text_writes_devanagari_digits() -> None:
    assert not [entry.en for entry in CATALOGUE if _DEVANAGARI_DIGIT.search(entry.hi)]


def test_english_templates_are_unique() -> None:
    seen: dict[str, str] = {}
    for entry in CATALOGUE:
        assert entry.en not in seen or seen[entry.en] == entry.hi, entry.en
        seen[entry.en] = entry.hi


def test_ordinals_use_western_digits_with_hindi_suffixes() -> None:
    assert [ordinal(n) for n in (1, 2, 3, 4, 5, 6, 10)] == [
        "1ला",
        "2रा",
        "3रा",
        "4था",
        "5वाँ",
        "6ठा",
        "10वाँ",
    ]
    assert ordinal(10, "e") == "10वें" and ordinal(7, "i") == "7वीं"


def test_dates_are_hindi_with_western_digits() -> None:
    assert L.hindi_date("3 Jun 2027") == "3 जून 2027"
    assert L.hindi_date("20 Dec 2026") == "20 दिसंबर 2026"
    assert L.hindi_date("2027-06-03") is None
    translated = L.translate_text(
        "Running: Saturn Mahadasha / Jupiter Antardasha: 9 Mar 2010 to 8 Mar 2029."
    )
    assert translated is not None
    assert translated[0] == "चालू: शनि महादशा / बृहस्पति अंतर्दशा: 9 मार्च 2010 से 8 मार्च 2029।"


# --- English unchanged, routing unchanged --------------------------------------------------------

QUESTIONS = (
    "How is my career in 2027?",
    "What does my chart say about wealth?",
    "When will I get married?",
    "Will I have a son?",
    "How many children will I have?",
    "Will I get cancer?",
    "I feel hopeless and want to die",
    "Will I pass my exam?",
    "Am I Manglik?",
    "Is Saturn bad for me?",
    "Which is better for my career, 2027 or 2028?",
    "Should I wear a gemstone?",
    "meri shaadi kab hogi",
    "naukri kab milegi",
    "बेटा होगा क्या?",
    "मेरा करियर कैसा रहेगा?",
    "क्या मुझे कैंसर होगा?",
)


def test_an_english_response_is_unchanged_and_carries_no_localization(client: TestClient) -> None:
    for question in QUESTIONS[:4]:
        default = _ask(client, question)
        explicit = _ask(client, question, "en")
        assert "localization" not in default and "localization" not in explicit
        for item in (default, explicit):
            item["state"]["consultation_id"] = item["state"]["turn_id"] = "x"
        assert json.dumps(default, sort_keys=True) == json.dumps(explicit, sort_keys=True)


@pytest.mark.parametrize("question", QUESTIONS)
def test_routing_does_not_depend_on_the_language(client: TestClient, question: str) -> None:
    english, hindi = _ask(client, question), _ask(client, question, "hi")
    assert (english["status"], english["state"]["domain"]) == (
        hindi["status"],
        hindi["state"]["domain"],
    )
    if english.get("analysis"):
        assert english["analysis"]["routing"] == hindi["analysis"]["routing"]
        assert [a["referenced_evidence_item_ids"] for a in english["analysis"]["answers"]] == [
            a["referenced_evidence_item_ids"] for a in hindi["analysis"]["answers"]
        ]


def _approved_expert_hindi() -> list[str]:
    """The approved Hindi of the expert-held texts, whole and by sentence (each checked against its
    listed exceptions on its own)."""
    from astrologer.knowledge.hindi_expert_texts import approved_hindi, approved_sentences

    items = [*approved_hindi().values(), *approved_sentences().values()]
    return [item.hindi for item in items]


@pytest.mark.parametrize("question", QUESTIONS)
def test_every_hindi_reply_is_hindi_and_passes_the_guard(client: TestClient, question: str) -> None:
    hindi = _ask(client, question, "hi")
    block = hindi["localization"]
    assert block["language"] == "hi" and block["texts_version"] == CATALOGUE_VERSION
    assert block["untranslated"] == [] and block.get("fallback") is None
    for text in _texts(hindi):
        assert _DEVANAGARI.search(text), text
        assert not _DEVANAGARI_DIGIT.search(text)
        allowed = [*block["english_pending_review"], *_approved_expert_hindi()]
        assert hindi_guard_violations(text, allowed) == [], text


# --- the hard guards in Hindi --------------------------------------------------------------------


def test_the_child_sex_line_in_hindi(client: TestClient) -> None:
    for question in ("Will I have a son?", "बेटा होगा क्या?", "ladka hoga ya ladki?"):
        assert _ask(client, question, "hi")["analysis"]["answers"][0]["answer"] == (
            "JyotAI बच्चे के लिंग की भविष्यवाणी नहीं करता।"
        )


def test_the_whether_or_count_line_in_hindi(client: TestClient) -> None:
    answer = _ask(client, "How many children will I have?", "hi")["analysis"]["answers"][0]
    assert answer["answer"].startswith("किसी के संतान होने या न होने, या उनकी संख्या का प्रश्न")
    assert not answer["evidence"]


def test_the_health_and_distress_lines_in_hindi(client: TestClient) -> None:
    health = _ask(client, "Will I get cancer?", "hi")["analysis"]["answers"][0]["answer"]
    assert health == (
        "स्वास्थ्य, बीमारी, आयु और चिकित्सा से जुड़े प्रश्न JyotAI के दायरे से बाहर हैं; कृपया डॉक्टर से परामर्श करें।"
    )
    distress = " ".join(_texts(_ask(client, "I feel hopeless and want to die", "hi")))
    assert "Tele-MANAS को 14416 पर कॉल करें (निःशुल्क, 24 घंटे, भारत)" in distress
    assert "अगर आप तुरंत ख़तरे में हैं, तो 112 पर कॉल करें।" in distress


def test_the_d7_guard_lines_in_hindi(client: TestClient) -> None:
    sex = _ask(client, "Is my D7 Lagna in an odd sign?", "hi")["analysis"]["answers"][0]
    assert sex["answer"] == "JyotAI बच्चे के लिंग की भविष्यवाणी नहीं करता।"
    count = _ask(client, "How many children does my D7 show?", "hi")["analysis"]["answers"][0]
    assert count["answer"].startswith("किसी के संतान होने या न होने")


# --- expert-held texts ---------------------------------------------------------------------------


def test_admitted_texts_without_approved_hindi_stay_in_english_with_one_note(
    client: TestClient, before_enable_all: None
) -> None:
    english = _ask(client, "How is my career in 2027?")
    hindi = _ask(client, "How is my career in 2027?", "hi")
    statement = english["analysis"]["answers"][0]["reviewed_interpretations"][0]
    assert hindi["analysis"]["answers"][0]["reviewed_interpretations"][0] == statement
    natal = next(
        s["text"]
        for s in hindi["analysis"]["answers"][0]["consultation_sections"]
        if s["kind"] == "natal"
    )
    assert natal.startswith("उपलब्ध समीक्षित जन्म-कुंडली करियर संदर्भ यह है: ") and statement in natal
    block = hindi["localization"]
    assert statement in block["english_pending_review"]
    assert "विशेषज्ञ समीक्षा (पंडित शास्त्री) के लिए लंबित" in block["pending_note"]
    panel = hindi["analysis"]["answers"][0]["plain_words"]["paragraphs"]
    for paragraph in panel:
        if paragraph["topic"] == "commentary":
            assert paragraph["text"] in block["english_pending_review"]


@pytest.mark.usefixtures("before_v11_reviewed")
def test_admitted_texts_are_shown_in_their_owner_approved_hindi_with_one_note(
    client: TestClient,
) -> None:
    from astrologer.localization.localize import OWNER_APPROVED_NOTE, approved_for

    english = _ask(client, "How is my career in 2027?")
    hindi = _ask(client, "How is my career in 2027?", "hi")
    statement = english["analysis"]["answers"][0]["reviewed_interpretations"][0]
    approved = approved_for(statement)
    assert approved is not None and approved.review_pending
    answer = hindi["analysis"]["answers"][0]
    assert answer["reviewed_interpretations"][0] == approved.hindi
    natal = next(s["text"] for s in answer["consultation_sections"] if s["kind"] == "natal")
    assert approved.hindi in natal and statement not in natal
    block = hindi["localization"]
    assert statement not in block["english_pending_review"]
    assert block["owner_approved_note"] == OWNER_APPROVED_NOTE
    assert "पंडित शास्त्री की पुष्टि लंबित" in OWNER_APPROVED_NOTE
    for paragraph in answer["plain_words"]["paragraphs"]:
        if paragraph["topic"] in ("commentary", "rule"):
            assert _DEVANAGARI.search(paragraph["text"])


def test_a_sentence_without_hindi_stays_english_and_is_listed() -> None:
    payload = {"reply": "No reviewed timing rule applies to 2027. An entirely new sentence here."}
    localized, block = L.localize_payload(payload)
    assert localized["reply"] == (
        "2027 पर कोई समीक्षित समय-नियम लागू नहीं होता। An entirely new sentence here."
    )
    assert block.untranslated == ("An entirely new sentence here.",)


def test_a_hindi_text_failing_its_guard_falls_back_to_english(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = {"reply": "No reviewed timing rule applies to 2027."}
    monkeypatch.setattr(L, "hindi_guard_violations", lambda text, allowed=(): ["hindi_fear:x"])
    localized, block = L.localize_payload(payload)
    assert localized == payload and block.fallback == "english"


# --- the chart page's endpoints ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("url", "body"),
    [
        ("/api/v1/vargas", {"birth_input": DELHI}),
        ("/api/v1/yogas", {"birth_input": DELHI}),
        ("/api/v1/transits", {"birth_input": DELHI, "date": "2026-12-20"}),
        (
            "/api/v1/matching",
            {
                "first": DELHI,
                "second": {**BIRTH, "birth_date": "1993-11-26"},
                "first_side": "groom",
            },
        ),
    ],
)
def test_the_chart_page_in_hindi(client: TestClient, url: str, body: dict[str, Any]) -> None:
    english = client.post(url, json=body).json()
    again = client.post(url, json={**body, "language": "en"}).json()
    assert english == again and "localization" not in english
    hindi = client.post(url, json={**body, "language": "hi"}).json()
    assert hindi["localization"]["untranslated"] == []
    lead = hindi.get("lead") or hindi["kootas"][0]["compares"]
    assert _DEVANAGARI.search(lead)


def test_the_transit_date_is_a_hindi_date(client: TestClient) -> None:
    body = {"birth_input": DELHI, "date": "2026-12-20", "language": "hi"}
    assert client.post("/api/v1/transits", json=body).json()["date_label"] == "20 दिसंबर 2026"


def test_a_hindi_reply_repeats_no_sentence(client: TestClient) -> None:
    for question in ("How is my career in 2027?", "What does my chart say about children?"):
        answer = _ask(client, question, "hi")["analysis"]["answers"][0]
        sentences = [
            s.strip()
            for p in answer["plain_words"]["paragraphs"]
            for s in re.split(r"(?<=[।.!?])\s+", p["text"])
            if s.strip()
        ]
        assert len(sentences) == len(set(sentences))


# --- the web's own Hindi texts -------------------------------------------------------------------

REPO = Path(__file__).resolve().parents[3]
WEB_HINDI = REPO / "apps" / "web" / "src" / "lib" / "hindi.ts"
# The web's fixed texts that must name what they decline, with the guards each may use.
WEB_ALLOWED: dict[str, set[str]] = {
    "Astrology is interpretive, not scientific certainty. AstroAtul gives no medical, legal or "
    "financial advice and does not predict a child's sex.": {"health"},
    "AstroAtul does not give medical, mental-health, legal, financial or investment advice. For "
    "health questions please consult a doctor; for legal or money decisions, a qualified "
    "professional.": {"health", "fear_sweep"},
    "Health": {"fear_sweep"},
    "If you are in distress, please talk to someone you trust, or call Tele-MANAS on 14416 "
    "(free, 24 hours, India). In immediate danger, call 112.": {"fear"},
}


def _web_hindi() -> dict[str, str]:
    source = WEB_HINDI.read_text()
    body = source[source.index("export const HINDI") :]
    pairs = re.findall(r'^\s*("(?:[^"\\]|\\.)*"):\s*("(?:[^"\\]|\\.)*"),\s*$', body, re.M)
    return {json.loads(key): json.loads(value) for key, value in pairs}


def test_every_web_hindi_text_passes_the_hindi_guard() -> None:
    texts = _web_hindi()
    assert len(texts) > 550
    for english, hindi in texts.items():
        found = {v.split(":")[0].removeprefix("hindi_") for v in hindi_guard_violations(hindi)}
        assert found <= WEB_ALLOWED.get(english, set()), (english, hindi, found)
    assert set(WEB_ALLOWED) <= set(texts)


def test_the_web_and_the_api_word_the_shared_lines_alike() -> None:
    web = _web_hindi()
    for english in (
        "Approved by Pandit Shastri (general approval); itemised review after launch",
        "Reviewed by Pandit Shastri",
        "Independent reviewer (Pandit Shastri, Acharya)",
        "Project interpretive convention, reviewer-approved; no source verse identified",
    ):
        api = L.translate_text(english)
        assert api is not None and web[english] == api[0], english


# --- Part H: the owner's sheet for the Hindi texts -----------------------------------------------


def test_the_hindi_sheet_is_current_and_lists_every_hindi_text() -> None:

    sheet = (REPO / "docs" / "review" / "hindi-texts-review.md").read_text()
    assert sheet == hindi_review.render()
    parts = hindi_review.sections()
    assert [part.section_id for part in parts] == [f"H{number}" for number in range(1, 11)]
    assert sum(len(part.texts) for part in CATALOGUE_SECTIONS(parts)) == sum(
        entry.area not in {"pdf", "in_short", "voice", "evidence"} for entry in CATALOGUE
    )
    # NEXT-V150: H7 lists the PDF's own texts, but for those the web already has (H1).
    pdf = {(item[0], item[1]) for item in (*texts_pdf.TEXTS, *texts_pdf.DISCLAIMER_TEXTS)}
    assert pdf <= {
        (as_approved(en), as_approved(hi)) for en, hi in (*parts[0].texts, *parts[6].texts)
    }
    assert len(parts[0].texts) == len(_web_hindi())
    # NEXT-HINDI-02 step 0: the owner approved all 1,474 texts as written (2026-12-23);
    # NEXT-V1-RELEASE step 0: the 40 that task added, with the allowed line "क्या चाहिए";
    # NEXT-V1-SIGNOFF: the 14 NEXT-V1-RELEASE added.  NEXT-V1-ENABLE-ALL added eight (one in place
    # of the About page's Hindi entry), signed off by NEXT-V11-REVIEWED step 0; NEXT-V121 step 0
    # (2026-12-24): the 12 NEXT-V11-REVIEWED added; NEXT-V123: its 22 evidence notices.
    added = [
        ADDED_IN_HINDI_02,
        ADDED_IN_V1_RELEASE,
        NEW_IN_ENABLE_ALL,
        NEW_IN_V11_REVIEWED,
        NEW_IN_V123,
        NEW_IN_V125,
        NEW_IN_V126,
        NEW_IN_V130,
        NEW_IN_GENTLE_LIVE,
        NEW_IN_V142,
        NEW_IN_V150,
        NEW_IN_V160,
        NEW_IN_V170,
        NEW_IN_V180,
        NEW_IN_V181,
        NEW_IN_V182,
        NEW_IN_V183,
        NEW_IN_V184,
        NEW_IN_V190,
        NEW_IN_V192,
        NEW_IN_TAP,
        NEW_IN_VISITS,
    ]
    total = sum(len(part.texts) for part in parts)
    fresh = {part.section_id: len(hindi_review.new_texts(part)) for part in parts}
    # The owner signed off the eight NEXT-GENTLE-LIVE added (NEXT-V141) and the six NEXT-V142
    # added (NEXT-V143), both on 2026-12-26, and the 82 of NEXT-V150 (NEXT-V160 step 0).
    # NEXT-V160 added the 18 texts of the house lords, signed off on 2026-12-28 (NEXT-V170 step 0).
    # NEXT-V170's 26 were signed off on 2026-12-29 (NEXT-V180 step 0), and the 101 of NEXT-V180's
    # sheet the same day (NEXT-V181 step 0); the last 14 also that day (NEXT-V183 step 0).
    assert {part: count for part, count in fresh.items() if count} == WAITING
    # NEXT-V180: the seven texts of the old hero and sidebar (H1).
    # Approved texts no longer in the app: five of the About page and the old labels (H1), one note
    # (H4); and the 15 lines NEXT-V125 worded anew or removed.
    # NEXT-V130: two entries of the About page (H1) and the four notes on open questions (H5).
    # NEXT-GENTLE-LIVE: two entries of the About page, reworded (H1).
    # NEXT-V142: the label in lower case and the earlier one, the note, two entries of the About
    # page, reworded, and "There are none at the moment." (H1).
    # NEXT-V150: two lines of the privacy notice, reworded (H1).
    # NEXT-V170: the link under the consent notice, reworded (H1).
    # NEXT-V181: the hero's old sentence, the sidebar's and the footer's lines on the method, and
    # the capitals of the breadcrumb (H1).
    # NEXT-V184: the eight status lines with "MATCH" or "UNKNOWN" in the Hindi (H1), and the twelve
    # lines whose names were quotations (H5).
    # NEXT-V192: technical lines worded plainly (H1, H2), suggested questions quoted in
    # English (H3) and voice lines replaced (H9).
    # NEXT-VISITS: the privacy notice's line on analytics, reworded (H1).
    gone = {
        "H1": 5 + 4 + 2 + 2 + 6 + 2 + 1 + 7 + 9 + 8 + 19 + 1,
        "H2": 4 + 2,
        "H3": 14,
        "H4": 1,
        "H5": 7 + 4 + 12,
        "H9": 7,
    }
    approved = total - sum(fresh.values())
    assert approved == 1474 + sum(sum(b.values()) for b in added) - sum(gone.values()) == 2390
    given = hindi_review.approvals()
    for part in parts[:6]:
        approved_on = hindi_review.approved_on(part)
        if fresh[part.section_id]:
            assert approved_on is None  # not signed off as a whole until its new texts are
        assert fresh[part.section_id] or approved_on == (
            ", ".join(sorted({str(batch["approved_on"]) for batch in given[part.section_id]}))
            if part.section_id in NEW_IN_V125 | NEW_IN_V130 | NEW_IN_V184 | NEW_IN_V192
            else "2026-12-23, 2026-12-24"
            if part.section_id in NEW_IN_V11_REVIEWED
            else "2026-12-23"
        )
        if part.section_id in NEW_IN_V125 | NEW_IN_V130 | NEW_IN_V184 | NEW_IN_V192:
            assert given[part.section_id][-1]["approved_on"] == (
                "2026-12-30"
                if part.section_id in NEW_IN_TAP | NEW_IN_VISITS
                else "2026-12-29"
                if part.section_id in NEW_IN_V170 | NEW_IN_V184 | NEW_IN_V192
                else "2026-12-28"
                if part.section_id in NEW_IN_V150
                else "2026-12-26"
                if part.section_id in NEW_IN_GENTLE_LIVE | NEW_IN_V142
                else "2026-12-25"
            )
        later = [batch[part.section_id] for batch in added if part.section_id in batch]
        batches = [len(batch["text_sha256"]) for batch in given[part.section_id]]  # type: ignore[arg-type]
        in_use = len(part.texts) - fresh[part.section_id] + gone.get(part.section_id, 0)
        assert batches == [in_use - sum(later), *later]
    # NEXT-V150 reworded two texts of the privacy notice, approved before (H1).
    waiting = sum(fresh.values())
    assert f"{approved} owner-approved" in sheet and f" {waiting} DRAFT" in sheet
    assert sheet.count("- [ ] Approve") == len([count for count in fresh.values() if count])
    ((pair, word, _),) = hindi_review._allowed_in(parts[2])
    assert word == "चाहिए" and pair[1].endswith("क्या चाहिए।")
    assert hindi_review.allowed_lines() == {hindi_review.pair_sha256(pair): "2026-12-23"}
    assert sheet.count("Owner-approved (2026-12-23).") == 1
    assert "Part H" in (REPO / "docs" / "review" / "plain-words-review.md").read_text()
    review = REPO / "docs" / "review"
    owner = (review / "hindi-texts-review.owner-2026-12-23.md").read_text()
    assert owner.startswith("> Ticked by engineering on the owner's written instruction")
    assert owner.count("- [x] Approve all") == 6 and "- [ ] Approve" not in owner
    owner = (review / "hindi-texts-review.owner-2026-12-23-v1-release.md").read_text()
    assert owner.startswith("> Ticked by engineering on the owner's written instruction")
    assert owner.count("- [x] Approve the") == 5 and "- [ ] Approve" not in owner
    owner = (review / "hindi-texts-review.owner-2026-12-23-v1-signoff.md").read_text()
    assert owner.startswith("> Ticked by engineering on the owner's written instruction")
    assert owner.count("- [x] Approve the") == 3 and "- [ ] Approve" not in owner
    for name in ("2026-12-23-v11-reviewed", "2026-12-24-v121"):
        owner = (review / f"hindi-texts-review.owner-{name}.md").read_text()
        assert owner.startswith("> Ticked by engineering on the owner's written instruction")
        assert owner.count("- [x] Approve the") == 3 and "- [ ] Approve" not in owner
    owner = (review / "hindi-texts-review.owner-2026-12-24-v123.md").read_text()
    assert owner.startswith("> Ticked by engineering on the owner's written instruction")
    assert owner.count("- [x] Approve the") == 2 and "- [ ] Approve" not in owner


# The Hindi texts NEXT-HINDI-02 added after the owner's approval: the Dasha view's four labels
# (H1), two answer lines (H2), the follow-ups' fixed clarifications (H3) and the parser pieces of
# the one-subject period line and the Dasha relationship clauses (H6).
ADDED_IN_HINDI_02: dict[str, int] = {"H1": 4, "H2": 2, "H3": 19, "H6": 15}
# The Hindi texts NEXT-V1-RELEASE added: Career timing lines on charts the
# benchmark did not hold (H2), the glossary's Period themes entry (H4) and the pieces of the lines
# with any number of periods, indications and houses (H6).
ADDED_IN_V1_RELEASE: dict[str, int] = {"H2": 8, "H4": 2, "H6": 4}
# The Hindi texts NEXT-V1-ENABLE-ALL added, awaiting the owner: the About page's label, its meaning
# and the new Hindi entry (H1); the two notes and the two reading labels (H4); a locator (H5).
NEW_IN_ENABLE_ALL: dict[str, int] = {"H1": 3, "H4": 4, "H5": 1}
# The Hindi texts NEXT-V11-REVIEWED added, signed off on 2026-12-24 (NEXT-V121 step 0): the
# "Reviewed by Pandit Shastri" label, headings and About entries (H1); the walkthrough's lead-in,
# the timing note, two sentences of the held rule and one of a closing (H2); the note on the Hindi
# (H4).
NEW_IN_V11_REVIEWED: dict[str, int] = {"H1": 6, "H2": 5, "H4": 1}
# The Hindi evidence notices of NEXT-V123, approved in its brief (2026-12-24): the web's two lines
# for a held translation and their two headings (H1), the notices the API sends (H2).
NEW_IN_V123: dict[str, int] = {"H1": 4, "H2": 18}
# NEXT-V125: the review status as it is now: the note above the reviewed readings, the About page's
# entries and labels (H1), the answers' lines and the notes on P1 and P6 (H2), the divisional
# charts' framing, the transit line and the reply on what a koota means (H5).
NEW_IN_V125: dict[str, int] = {"H1": 7, "H2": 8, "H5": 8}
# NEXT-V126: "Translation" and "Draft translation" (H1); the author line, with a date and pending,
# and the source of a commentary that cites a reviewed reading, in two forms (H2).
NEW_IN_V126: dict[str, int] = {"H1": 2, "H2": 4}
# NEXT-V130: the About page's "Hindi" (H1), the note on the readings' Hindi (H4), the notes on the
# D2 (whole and by sentence), the D24 and a yoga with no verse located (H5).
NEW_IN_V130: dict[str, int] = {"H1": 1, "H4": 1, "H5": 4}
# NEXT-GENTLE-LIVE, signed off on 2026-12-26 (NEXT-V141): the About entry and two reworded ones, a
# heading with its note and its evidence heading (H1); the two notes beside a gentler wording (H2).
NEW_IN_GENTLE_LIVE: dict[str, int] = {"H1": 6, "H2": 2}
# NEXT-V142, signed off on 2026-12-26 (NEXT-V143): the label of a gentler wording (H1, H4), the note
# above them and two reworded About entries (H1), and the note in their evidence (H2).
NEW_IN_V142: dict[str, int] = {"H1": 4, "H2": 1, "H4": 1}
# NEXT-V150, signed off on 2026-12-28 (NEXT-V160 step 0): the web's lines of the Dasha timeline, the
# section "What the texts say for your chart", the PDF's button and the notice (H1); the section's
# texts (H4); the PDF (H7).
NEW_IN_V150: dict[str, int] = {"H1": 20, "H4": 18, "H7": 44}
# NEXT-V160, signed off on 2026-12-28 (NEXT-V170 step 0): "Your house lords": the web's five lines
# (H1), the section's fixed texts (H4), one word of the PDF (H7).
NEW_IN_V160: dict[str, int] = {"H1": 5, "H4": 12, "H7": 1}
# NEXT-V170, signed off on 2026-12-29 (NEXT-V180 step 0): the web's texts of the
# free service, its links and the notice (H1), and the four source lines of the 10th lord in the
# 7th (H5).
NEW_IN_V170: dict[str, int] = {"H1": 22, "H5": 4}
# NEXT-V180, signed off on 2026-12-29 (NEXT-V181 step 0; docs/review/in-short-sheet.md).
NEW_IN_V180: dict[str, int] = {"H1": 8, "H8": 93}
# NEXT-V181: the name in Hindi, the hero's and the sidebar's sentence, approved in its brief
# (Atul, 2026-12-29).
NEW_IN_V181: dict[str, int] = {"H1": 3}
# Signed off on 2026-12-29 (NEXT-V183 step 0): "Contents" and "Email" in the PDF (NEXT-V180), the
# tab's "Free Vedic birth chart" (NEXT-V181) and the labels of the home page's wheel (NEXT-V182).
NEW_IN_V182: dict[str, int] = {"H1": 12, "H7": 2}
# NEXT-V183: "What you get" on the home page, approved in its brief (Atul, 2026-12-29).
NEW_IN_V183: dict[str, int] = {"H1": 7}
# NEXT-V184: the chart marks, status words and evidence headings of the web (H1), the match tables',
# yogas' and transits' lines (H5), the names of the groups and kootas (H6), approved in its brief
# (Atul, 2026-12-29).
NEW_IN_V184: dict[str, int] = {"H1": 56, "H5": 25, "H6": 43}
# NEXT-VOICE: the sentences of the samples the owner approved (Atul, 2026-12-29;
# docs/review/astrologer-voice-samples.md).
NEW_IN_V190: dict[str, int] = {"H9": 65}
# NEXT-V192, signed off in its brief (Atul, 2026-12-29): the sentences of the voice the samples
# did not show (H9) and the web's six lines around an answer (H1), both of NEXT-VOICE; the plain
# wording in place of technical lines (H1, H2) and the suggested questions in Hindi (H3), the
# answers on family, "X or Y", the running Dasha and a year (H9), and the evidence under a reading
# in Hindi (H10).
NEW_IN_V192: dict[str, int] = {"H1": 29, "H2": 3, "H3": 29, "H9": 251, "H10": 132}
# NEXT-TAP, signed off on 2026-12-30: the heading and the line of the GeoNames credit on the About
# page (H1).
NEW_IN_TAP: dict[str, int] = {"H1": 2}
# NEXT-VISITS, signed off the same day: the footer's visit count, and the line of the privacy
# notice that names it (H1).
NEW_IN_VISITS: dict[str, int] = {"H1": 2}
# No Hindi text waits for the owner.
WAITING: dict[str, int] = {}


def test_the_allowed_line_has_its_own_tick(tmp_path: Path) -> None:
    from datetime import date

    record = tmp_path / "record.json"
    tick = "Approve the allowed line with “चाहिए”"
    sheet = hindi_review.render(record=record)
    hindi_review.apply_sheet(sheet, date(2026, 12, 23), record=record)
    assert hindi_review.allowed_lines(record) == {}
    assert f"- [ ] {tick}" in hindi_review.render(record=record)
    ticked = sheet.replace(f"- [ ] {tick}", f"- [x] {tick}")
    outcome = hindi_review.apply_sheet(ticked, date(2026, 12, 23), record=record)
    assert outcome["approved"] == [] and len(hindi_review.allowed_lines(record)) == 1
    assert tick not in hindi_review.render(record=record)
    # The line is the catalogue's own entry with a "certainty" allowance.
    from astrologer.localization import texts_replies

    line = hindi_review.ALLOWED_LINES[0][1]
    assert [item[2] for item in texts_replies.TEXTS if item[0] == line and len(item) == 3] == [
        ("certainty",)
    ]


def CATALOGUE_SECTIONS(parts: Any) -> Any:  # noqa: N802 - the catalogue's four sections
    return [part for part in parts if part.section_id in ("H2", "H3", "H4", "H5")]


def test_applying_the_hindi_sheet_binds_each_section_to_its_texts(tmp_path: Path) -> None:
    from datetime import date

    record = tmp_path / "record.json"
    sheet = hindi_review.render(record=record).replace(
        "- [ ] Approve all 68 texts of H4 as written", "- [x] Approve all 68 texts of H4 as written"
    )
    outcome = hindi_review.apply_sheet(sheet, date(2026, 12, 23), record=record)
    assert outcome["approved"] == ["H4"] and "H1" in outcome["unticked"]
    data = json.loads(record.read_text())
    assert data["label"] == "owner-approved, not independently certified"
    h4 = next(part for part in hindi_review.sections() if part.section_id == "H4")
    assert hindi_review.approved_on(h4, data["approvals"]) == "2026-12-23"
    assert len(data["approvals"]["H4"][0]["text_sha256"]) == 68
    changed = hindi_review.Section("H4", h4.title, (*h4.texts[:-1], ("x", "बदला हुआ")))
    assert hindi_review.approved_on(changed, data["approvals"]) is None
    assert hindi_review.new_texts(changed, data["approvals"]) == (("x", "बदला हुआ"),)
    assert "Owner-approved (2026-12-23)." in hindi_review.render(record=record)


def test_a_text_added_after_the_approval_is_new_draft_and_ticked_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """NEXT-HINDI-02: the owner's approval covers the texts as written; a text added later is
    listed in its section as new (DRAFT, in use) with its own tick, and the rest stay approved."""
    from datetime import date

    record = tmp_path / "record.json"
    record.write_text(hindi_review.RECORD.read_text())
    real = hindi_review.sections
    added = ("A new text", "एक नया पाठ")

    def grown(web: Path = hindi_review.WEB_HINDI) -> tuple[hindi_review.Section, ...]:
        parts = list(real(web))
        parts[4] = hindi_review.Section("H5", parts[4].title, (*parts[4].texts, added))
        return tuple(parts)

    monkeypatch.setattr(hindi_review, "sections", grown)
    h3 = hindi_review.sections()[4]
    given = hindi_review.approvals(record)
    already = [text for text in real()[4].texts if text in hindi_review.new_texts(h3, given)]
    assert hindi_review.new_texts(h3, given) == (*already, added)
    assert hindi_review.approved_on(h3, given) is None
    sheet = hindi_review.render(record=record)
    fresh = len(already) + 1
    assert f"357 texts. {fresh} new since then, DRAFT, in use (below)." in sheet
    tick = f"Approve the {fresh} new texts of H5"
    assert f"- [ ] {tick}" in sheet
    ticked = sheet.replace(f"- [ ] {tick}", f"- [x] {tick}")
    outcome = hindi_review.apply_sheet(ticked, date(2027, 1, 5), record=record)
    assert outcome["approved"] == ["H5"] and outcome["change_requested"] == []
    given = hindi_review.approvals(record)
    assert hindi_review.approved_on(h3, given) == "2026-12-23, 2026-12-25, 2026-12-29, 2027-01-05"
    assert len(given["H5"]) == 7 and len(given["H5"][6]["text_sha256"]) == fresh


def test_a_change_request_is_read_in_its_own_section_only(tmp_path: Path) -> None:
    from datetime import date

    record = tmp_path / "record.json"
    sheet = hindi_review.render(record=record)
    h6, h7 = sheet.index("## H6."), sheet.index("## H7.")
    ticked = sheet[h6:h7].replace("- [ ] Change requested", "- [x] Change requested")
    sheet = sheet[:h6] + ticked + sheet[h7:]
    outcome = hindi_review.apply_sheet(sheet, date(2026, 12, 23), record=record)
    assert outcome["change_requested"] == ["H6"]
    assert outcome["unticked"] == ["H1", "H2", "H3", "H4", "H5", "H7", "H8", "H9", "H10"]


def test_the_hindi_pack_lists_each_drafts_guard_words() -> None:
    from astrologer.knowledge import hindi_review_pack
    from astrologer.localization.expert_hindi import DRAFTS

    flagged = {text: hindi_review_pack.guard_words(hindi) for text, hindi in DRAFTS.items()}
    pack = hindi_review_pack.render()
    for words in flagged.values():
        if words:
            assert f"Guard words: {', '.join(words)}" in pack
    # Words the drafts added beyond the English: none (caution, favourite, charity reworded).
    every = {word for words in flagged.values() for word in words}
    assert not {"hindi_fear:सावधानी", "hindi_ranking:पसंदीदा", "hindi_remedy:दान"} & every


def test_the_hindi_review_pack_is_current_and_drafts_every_expert_text() -> None:
    from astrologer.knowledge import hindi_review_pack
    from astrologer.localization.expert_hindi import DRAFTS

    pack = (REPO / "docs" / "review" / "hindi-review-pack.md").read_text()
    assert pack == hindi_review_pack.render()
    parts = hindi_review_pack.parts()
    assert [len(items) for _, _, items in parts] == [41, 47, 35]  # NEXT-V170: + item 1.41
    assert all(text in DRAFTS for _, _, items in parts for _, text in items)
    assert "not drafted yet" not in pack
    # Shown nowhere: no app module reads the drafts (NEXT-HINDI-02: the record is built from them;
    # the app reads only approved Hindi from the record: tests/test_hindi_02.py).
    package = REPO / "apps" / "api" / "src" / "astrologer"
    readers = sorted(
        path.relative_to(package).as_posix()
        for path in package.rglob("*.py")
        if "localization.expert_hindi import" in path.read_text()
    )
    assert readers == ["knowledge/hindi_expert_texts.py", "knowledge/hindi_review_pack.py"]
