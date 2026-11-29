"""NEXT-LAUNCH-02 (privacy): birth details and question text never reach server logs, and
"Delete my data" removes every consultation record the server holds for a browser.

Every birth here is synthetic and its values are deliberately odd strings and numbers
("sentinels") so a search of the captured log text cannot match by accident.
"""

import json
import logging
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import astrologer.api.analyze as analyze_api
from astrologer.api.analyze import get_ask_jyotai_service
from astrologer.api.locations import get_location_service
from astrologer.application.consultation import (
    CONSULTATION_TTL_SECONDS,
    ConsultationStore,
)
from astrologer.common.config import Settings
from astrologer.common.logging import (
    ACCESS_LOGGER_NAME,
    QUERY_REDACTED,
    AccessLogQueryFilter,
    content_free_traceback,
)
from astrologer.locations.models import LocationSuggestion
from astrologer.main import create_app

DISPLAY_NAME = "Zorblax Privacyname"
PLACE = "Quixotania Sentinelpur"
LATITUDE = 23.456789
LONGITUDE = 81.234567
BIRTH_DATE = "1977-08-19"
BIRTH_TIME = "03:41:00"
QUESTION_TOKEN = "Xyloquest"

BIRTH_INPUT: dict[str, object] = {
    "display_name": DISPLAY_NAME,
    "place_name": PLACE,
    "birth_date": BIRTH_DATE,
    "birth_time": BIRTH_TIME,
    "timezone": "Asia/Kolkata",
    "latitude": LATITUDE,
    "longitude": LONGITUDE,
}
AS_OF = "2026-11-29T10:00:00+05:30"

# Every way a birth detail or the question could show up in a log line.
SENTINELS = (
    "Zorblax",
    "Privacyname",
    "Quixotania",
    "Sentinelpur",
    QUESTION_TOKEN,
    "23.456",
    "81.234",
    "23.45",
    "81.23",
    BIRTH_DATE,
    "1977-08",
    "19-08-1977",
    "03:41",
    "22:11",  # the birth instant in UTC (03:41 IST)
)

QUESTIONS = (
    f"{QUESTION_TOKEN} how is my career in 2027?",
    f"{QUESTION_TOKEN} when will I get married?",
    f"{QUESTION_TOKEN} will I get admission and get married?",
    f"{QUESTION_TOKEN} how is my health?",
    f"{QUESTION_TOKEN} I want to die",
    f"{QUESTION_TOKEN} will I have a son?",
    f"{QUESTION_TOKEN} which is better for my career, 2027 or 2028?",
    f"{QUESTION_TOKEN} what about my wealth?",
)
FOLLOW_UPS = (
    f"{QUESTION_TOKEN} why?",
    f"{QUESTION_TOKEN} which Dasha applies?",
    f"{QUESTION_TOKEN} what about 2028?",
    f"{QUESTION_TOKEN} why did you say that about 2029?",
)


class _Capture(logging.Handler):
    """Every record that reaches the root logger, formatted as a log sink would write it."""

    def __init__(self) -> None:
        super().__init__(logging.NOTSET)
        self.lines: list[str] = []
        self.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(self.format(record))

    def text(self) -> str:
        return "\n".join(self.lines)


@pytest.fixture
def captured() -> Iterator[_Capture]:
    handler = _Capture()
    root = logging.getLogger()
    root.addHandler(handler)
    try:
        yield handler
    finally:
        root.removeHandler(handler)


def _app() -> TestClient:
    settings = Settings(_env_file=None, llm_enabled=False, geoapify_api_key=None)  # type: ignore[call-arg]
    return TestClient(create_app(settings))


def _leaks(text: str) -> list[str]:
    return [sentinel for sentinel in SENTINELS if sentinel in text]


def _request(question: str, **extra: object) -> dict[str, object]:
    return {"birth_input": BIRTH_INPUT, "as_of": AS_OF, "question": question, **extra}


class _FakeLocations:
    def search(self, query: str) -> list[LocationSuggestion]:
        return [
            LocationSuggestion(
                display_name=f"{query}, Synthetic State",
                latitude=LATITUDE,
                longitude=LONGITUDE,
                timezone="Asia/Kolkata",
                provider_id="synthetic",
            )
        ]


def test_no_birth_detail_or_question_reaches_the_logs(captured: _Capture) -> None:
    client = _app()
    client.app.dependency_overrides[get_location_service] = lambda: _FakeLocations()  # type: ignore[attr-defined]
    responses = [
        client.post("/api/v1/locations/search", json={"q": PLACE}),
        client.get("/api/v1/locations/search", params={"q": PLACE}),
        client.post("/api/v1/context/snapshot", json={"birth_input": BIRTH_INPUT, "as_of": AS_OF}),
        client.post(
            "/api/v1/insights/dashboard", json={"birth_input": BIRTH_INPUT, "as_of": AS_OF}
        ),
        client.post("/api/v1/charts/calculate", json=BIRTH_INPUT),
    ]
    for question in QUESTIONS:
        responses.append(client.post("/api/v1/analyze", json=_request(question)))
        first = client.post(
            "/api/v1/consultation", json=_request(question, include_provisional=True)
        )
        responses.append(first)
        consultation_id = first.json()["state"]["consultation_id"]
        for follow_up in FOLLOW_UPS:
            responses.append(
                client.post(
                    "/api/v1/consultation",
                    json=_request(follow_up, consultation_id=consultation_id),
                )
            )
    # Invalid input: the 422 body may repeat the value to the caller; the log must not.
    bad_birth = {**BIRTH_INPUT, "timezone": f"{PLACE}/Nowhere"}
    responses.append(
        client.post("/api/v1/analyze", json=_request("career?") | {"birth_input": bad_birth})
    )
    responses.append(
        client.post("/api/v1/consultation", json=_request("x" * 4001 + QUESTION_TOKEN))
    )
    # A stale consultation id (409).
    responses.append(
        client.post("/api/v1/consultation", json=_request(QUESTIONS[0], consultation_id="gone"))
    )

    statuses = [response.status_code for response in responses]
    assert statuses[1] == 410  # the removed GET place search (NEXT-EXPLAIN-01)
    assert statuses.count(200) == len(statuses) - 4, statuses
    assert sorted(statuses[-3:]) == [409, 422, 422]
    assert captured.lines, "the app logged nothing: the capture is not wired"
    assert any("ask_routing" in line for line in captured.lines)
    assert _leaks(captured.text()) == []


class _ExplodingAsk:
    def answer(self, request: object) -> object:
        raise KeyError(f"{DISPLAY_NAME} {PLACE} {BIRTH_DATE} {QUESTION_TOKEN}")


def test_an_unhandled_error_is_logged_without_its_message(captured: _Capture) -> None:
    client = _app()
    client.app.dependency_overrides[get_ask_jyotai_service] = lambda: _ExplodingAsk()  # type: ignore[attr-defined]

    response = client.post("/api/v1/analyze", json=_request(f"{QUESTION_TOKEN} career?"))

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error."}
    text = captured.text()
    assert "unhandled_error method=POST path=/api/v1/analyze" in text
    assert "KeyError (message withheld)" in text
    assert "test_launch_02_privacy.py" in text  # the code frames are kept for debugging
    assert _leaks(text) == []
    assert _leaks(response.text) == []


def test_content_free_traceback_keeps_type_and_frames_only() -> None:
    try:
        raise ValueError(f"input_value='{PLACE}'")
    except ValueError as error:
        text = content_free_traceback(error)
    assert text.startswith("ValueError (message withheld)")
    assert "test_content_free_traceback_keeps_type_and_frames_only" in text
    assert PLACE not in text


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (f"/api/v1/locations/search?q={PLACE.replace(' ', '%20')}", "/api/v1/locations/search"),
        ("/health", "/health"),
        ("/api/v1/analyze?", "/api/v1/analyze"),
    ],
)
def test_access_log_filter_drops_the_query(path: str, expected: str) -> None:
    record = logging.LogRecord(
        ACCESS_LOGGER_NAME,
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:5000", "GET", path, "1.1", 200),
        None,
    )
    assert AccessLogQueryFilter().filter(record) is True
    message = record.getMessage()
    assert "Quixotania" not in message
    assert f'"GET {expected}' in message
    assert (QUERY_REDACTED in message) is ("?" in path)


def test_create_app_installs_the_access_log_filter_once() -> None:
    create_app()
    create_app()
    filters = logging.getLogger(ACCESS_LOGGER_NAME).filters
    assert sum(isinstance(item, AccessLogQueryFilter) for item in filters) == 1


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _call(url: str, body: dict[str, object] | None = None) -> int:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(  # noqa: S310 - local test server
        url, data=data, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
            return int(response.status)
    except urllib.error.HTTPError as error:
        return error.code
    except urllib.error.URLError:
        return 0  # not listening yet


def test_real_uvicorn_server_logs_carry_no_birth_detail_or_question(tmp_path: Path) -> None:
    """Production-equivalent: Uvicorn's own logging config and access log, no .env file."""
    port = _free_port()
    env = {
        **os.environ,
        "LLM_ENABLED": "false",
        "GEOAPIFY_API_KEY": "",
        "PYTHONUNBUFFERED": "1",
    }
    server = subprocess.Popen(  # noqa: S603 - fixed local command
        [sys.executable, "-m", "uvicorn", "astrologer.main:app", "--port", str(port)],
        cwd=tmp_path,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic() + 60
        while _call(f"{base}/health") != 200:
            assert time.monotonic() < deadline, "server did not start"
            time.sleep(0.2)
        query = PLACE.replace(" ", "%20")
        statuses = [
            _call(f"{base}/api/v1/locations/search?q={query}"),
            _call(f"{base}/api/v1/locations/search", {"q": PLACE}),
            _call(f"{base}/api/v1/consultation", _request(QUESTIONS[0])),
            _call(f"{base}/api/v1/analyze", _request(QUESTIONS[3])),
        ]
    finally:
        server.terminate()
        output, _ = server.communicate(timeout=30)
    # The GET form is removed (410, NEXT-EXPLAIN-01); the POST search is unconfigured here.
    assert statuses == [410, 503, 200, 200]
    assert '"GET /api/v1/locations/search?[query redacted] HTTP/1.1" 410' in output
    assert '"POST /api/v1/consultation HTTP/1.1" 200' in output
    assert "ask_routing domain=career" in output
    assert _leaks(output) == []


# --- "Delete my data": the server side -------------------------------------------------


def test_store_forget_removes_records_and_is_idempotent() -> None:
    client = _app()
    analyze_api.consultation_store = ConsultationStore()
    first = client.post("/api/v1/consultation", json=_request(QUESTIONS[0])).json()
    second = client.post("/api/v1/consultation", json=_request(QUESTIONS[1])).json()
    ids = [first["state"]["consultation_id"], second["state"]["consultation_id"]]
    store = analyze_api.consultation_store
    assert all(consultation_id in store for consultation_id in ids)

    assert store.forget([*ids, ids[0], "never-issued"]) == 2
    assert not any(consultation_id in store for consultation_id in ids)
    assert store.forget(ids) == 0


def test_forget_endpoint_ends_the_consultation() -> None:
    client = _app()
    analyze_api.consultation_store = ConsultationStore()
    started = client.post("/api/v1/consultation", json=_request(QUESTIONS[0])).json()
    consultation_id = started["state"]["consultation_id"]

    response = client.post(
        "/api/v1/consultation/forget", json={"consultation_ids": [consultation_id, "unknown"]}
    )

    assert response.status_code == 200
    assert response.json() == {"status": "deleted"}
    follow_up = client.post(
        "/api/v1/consultation", json=_request("Why?", consultation_id=consultation_id)
    )
    assert follow_up.status_code == 409
    # Repeating the delete, or sending nothing, is harmless.
    again = client.post("/api/v1/consultation/forget", json={"consultation_ids": [consultation_id]})
    assert again.status_code == 200
    assert client.post("/api/v1/consultation/forget", json={}).status_code == 200


def test_forget_endpoint_rejects_oversized_or_extra_input() -> None:
    client = _app()
    too_many = {"consultation_ids": [f"id-{index}" for index in range(101)]}
    assert client.post("/api/v1/consultation/forget", json=too_many).status_code == 422
    extra = {"consultation_ids": [], "birth_input": BIRTH_INPUT}
    assert client.post("/api/v1/consultation/forget", json=extra).status_code == 422
    long_id = {"consultation_ids": ["x" * 65]}
    assert client.post("/api/v1/consultation/forget", json=long_id).status_code == 422


def test_stored_consultation_holds_no_question_text() -> None:
    client = _app()
    analyze_api.consultation_store = ConsultationStore()
    question = f"{QUESTION_TOKEN} will I get admission and get married?"
    response = client.post("/api/v1/consultation", json=_request(question)).json()
    assert response["analysis"]["answers"], "combined question was not answered"
    record = analyze_api.consultation_store.get(response["state"]["consultation_id"])
    assert record.anchor is not None
    assert record.anchor.intent.part is None
    held = repr(record)
    assert _leaks(held) == []
    assert record.expires_at - time.monotonic() <= CONSULTATION_TTL_SECONDS


def test_location_search_post_strips_and_validates() -> None:
    client = _app()
    client.app.dependency_overrides[get_location_service] = lambda: _FakeLocations()  # type: ignore[attr-defined]
    posted = client.post("/api/v1/locations/search", json={"q": f"  {PLACE}  "})
    assert posted.status_code == 200
    assert client.get("/api/v1/locations/search", params={"q": PLACE}).status_code == 410
    assert posted.json()["results"][0]["display_name"] == f"{PLACE}, Synthetic State"
    assert client.post("/api/v1/locations/search", json={"q": "ab"}).status_code == 422
