"""NEXT-EXPLAIN-01 (carry-over A2): the consultation store binds follow-ups to one profile with
a pseudonymised (keyed) fingerprint of the birth details: HMAC-SHA256 under a server secret
(``CONSULTATION_FINGERPRINT_KEY``), never a plain hash, and the key is never logged.

Synthetic births only.
"""

import hashlib
import hmac
import json
import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

import astrologer.api.analyze as analyze_api
from astrologer.application.consultation import (
    FINGERPRINT_KEY_MIN_LENGTH,
    ConsultationRequest,
    ConsultationStore,
    fingerprint_key,
)
from astrologer.common.config import Settings
from astrologer.main import create_app

KEY = "synthetic-test-key-Qv7Lr2Xw9Pz4Nb8Ka1Jd6Ue3Hs5Tm0Yc"
BIRTH_INPUT: dict[str, object] = {
    "display_name": "Synthetic Person",
    "place_name": "Synthetic Town",
    "birth_date": "1960-04-01",
    "birth_time": "12:00:00",
    "timezone": "UTC",
    "latitude": 10.0,
    "longitude": 20.0,
}
AS_OF = "2026-11-29T10:00:00+00:00"


def _request(**birth: object) -> ConsultationRequest:
    return ConsultationRequest.model_validate(
        {"birth_input": {**BIRTH_INPUT, **birth}, "as_of": AS_OF, "question": "career?"}
    )


def _fields(request: ConsultationRequest) -> bytes:
    fields = request.birth_input.model_dump(exclude={"display_name", "place_name"}, mode="json")
    return json.dumps(fields, sort_keys=True).encode()


def test_fingerprint_is_hmac_sha256_under_the_key_not_a_plain_hash() -> None:
    request = _request()
    store = ConsultationStore(KEY.encode())
    expected = hmac.new(KEY.encode(), _fields(request), hashlib.sha256).hexdigest()

    assert store.fingerprint(request) == expected
    assert store.fingerprint(request) != hashlib.sha256(_fields(request)).hexdigest()


def test_fingerprint_depends_on_the_key_and_the_birth_fields_only() -> None:
    store = ConsultationStore(KEY.encode())
    other_key = ConsultationStore(KEY[::-1].encode())
    request = _request()

    assert store.fingerprint(request) == store.fingerprint(_request())
    assert store.fingerprint(request) != other_key.fingerprint(request)
    # A display-name or place-name edit keeps the binding; a birth detail breaks it.
    assert store.fingerprint(request) == store.fingerprint(
        _request(display_name="Renamed", place_name="Elsewhere")
    )
    assert store.fingerprint(request) != store.fingerprint(_request(birth_time="12:01:00"))


def test_unkeyed_stores_get_distinct_random_keys() -> None:
    request = _request()
    assert ConsultationStore().fingerprint(request) != ConsultationStore().fingerprint(request)


def test_fingerprint_key_from_configuration(caplog: pytest.LogCaptureFixture) -> None:
    assert fingerprint_key(SecretStr(KEY)) == KEY.encode()

    with caplog.at_level(logging.WARNING):
        unset = fingerprint_key(None)
        empty = fingerprint_key(SecretStr(""))
    assert len(unset) == len(empty) == FINGERPRINT_KEY_MIN_LENGTH
    assert unset != empty
    assert "consultation_fingerprint_key_unset" in caplog.text

    short = "too-short-secret-value"
    with pytest.raises(ValueError) as raised:
        fingerprint_key(SecretStr(short))
    assert "CONSULTATION_FINGERPRINT_KEY" in str(raised.value)
    assert short not in str(raised.value)


def test_the_key_is_never_printed_or_logged(caplog: pytest.LogCaptureFixture) -> None:
    settings = Settings(_env_file=None, consultation_fingerprint_key=KEY)  # type: ignore[call-arg]
    assert KEY not in repr(settings)
    assert KEY not in str(settings.model_dump())
    store = ConsultationStore(fingerprint_key(settings.consultation_fingerprint_key))
    assert KEY not in repr(store)

    saved = analyze_api.consultation_store
    analyze_api.consultation_store = store
    try:
        client = TestClient(create_app(Settings(_env_file=None, llm_enabled=False)))  # type: ignore[call-arg]
        body = {"birth_input": BIRTH_INPUT, "as_of": AS_OF}
        with caplog.at_level(logging.DEBUG):
            first = client.post(
                "/api/v1/consultation", json=body | {"question": "How is my career in 2027?"}
            )
            consultation_id = first.json()["state"]["consultation_id"]
            follow_up = client.post(
                "/api/v1/consultation",
                json=body | {"question": "Why?", "consultation_id": consultation_id},
            )
            other_birth = client.post(
                "/api/v1/consultation",
                json={
                    "birth_input": {**BIRTH_INPUT, "birth_time": "12:01:00"},
                    "as_of": AS_OF,
                    "question": "Why?",
                    "consultation_id": consultation_id,
                },
            )
        record = store.get(consultation_id)
    finally:
        analyze_api.consultation_store = saved

    assert first.status_code == follow_up.status_code == 200
    assert other_birth.status_code == 409
    assert record.profile_fingerprint == store.fingerprint(_request())
    assert KEY not in caplog.text
    assert KEY not in repr(record)
