"""NEXT-VISITS: one total, nothing about the visitor, and never an error on the page."""

import json
import logging
import time
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from astrologer.api.visits import UpstashVisitCounter
from astrologer.common.config import Settings
from astrologer.main import create_app

URL = "https://synthetic.upstash.example"
TOKEN = "synthetic-token"


def _client(url: str = URL, token: str = TOKEN) -> TestClient:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        UPSTASH_REDIS_REST_URL=url,
        UPSTASH_REDIS_REST_TOKEN=token,
    )
    return TestClient(create_app(settings))


def _reply(urlopen: object, body: object) -> None:
    urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(body)  # type: ignore[attr-defined]


def test_a_visit_adds_one_and_sends_nothing_about_the_visitor() -> None:
    with patch("astrologer.api.visits.urlopen") as urlopen:
        _reply(urlopen, {"result": 42})
        reply = _client().post(
            "/api/v1/visits", json={"name": "Synthetic"}, headers={"User-Agent": "visitor-browser"}
        )
    assert reply.status_code == 200
    assert reply.json() == {"count": 42}
    urlopen.assert_called_once()
    sent = urlopen.call_args.args[0]
    assert sent.full_url == URL
    assert json.loads(sent.data) == ["INCR", "astroatul:visits"]
    assert dict(sent.header_items()) == {
        "Authorization": f"Bearer {TOKEN}",
        "Content-type": "application/json",
    }


@pytest.mark.parametrize(
    ("url", "token"), [("", ""), (URL, ""), ("", TOKEN), ("http://plain.example", TOKEN)]
)
def test_without_its_settings_nothing_is_called(url: str, token: str) -> None:
    with patch("astrologer.api.visits.urlopen") as urlopen:
        reply = _client(url, token).post("/api/v1/visits")
    assert (reply.status_code, reply.json()) == (200, {"count": None})
    urlopen.assert_not_called()


@pytest.mark.parametrize("body", [{"error": "x"}, {"result": "7"}, {"result": 0}, []])
def test_an_unexpected_reply_gives_no_count(body: object) -> None:
    with patch("astrologer.api.visits.urlopen") as urlopen:
        _reply(urlopen, body)
        assert _client().post("/api/v1/visits").json() == {"count": None}


def test_a_failure_gives_no_count_and_logs_no_secret(caplog: pytest.LogCaptureFixture) -> None:
    with (
        caplog.at_level(logging.WARNING, logger="astrologer.api.visits"),
        patch("astrologer.api.visits.urlopen", side_effect=OSError(f"{URL} {TOKEN}")),
    ):
        reply = _client().post("/api/v1/visits")
    assert (reply.status_code, reply.json()) == (200, {"count": None})
    assert "visit_not_counted reason=OSError" in caplog.text
    assert URL not in caplog.text and TOKEN not in caplog.text


def test_a_slow_database_is_not_waited_for() -> None:
    with patch("astrologer.api.visits.urlopen", side_effect=lambda *_, **__: time.sleep(0.6)):
        started = time.monotonic()
        assert UpstashVisitCounter(URL, TOKEN, deadline_seconds=0.05).add() is None
        assert time.monotonic() - started < 0.4


def test_health_checks_are_not_visits() -> None:
    with patch("astrologer.api.visits.urlopen") as urlopen:
        assert _client().get("/health").status_code == 200
    urlopen.assert_not_called()
