"""NEXT-VISITS: one total, nothing about the visitor, and never an error on the page."""

import json
import logging
import time
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from astrologer.api.health import DEPLOYED_COMMIT_ENV_VAR
from astrologer.api.visits import COUNTER_URL, AbacusVisitCounter
from astrologer.main import create_app


@pytest.fixture
def deployed(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv(DEPLOYED_COMMIT_ENV_VAR, "synthetic")
    return TestClient(create_app())


def _reply(urlopen: MagicMock, body: object) -> None:
    urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(body)


def test_a_visit_adds_one_and_sends_nothing_about_the_visitor(deployed: TestClient) -> None:
    with patch("astrologer.api.visits.urlopen") as urlopen:
        _reply(urlopen, {"value": 42})
        reply = deployed.post(
            "/api/v1/visits", json={"name": "Synthetic"}, headers={"User-Agent": "visitor-browser"}
        )
    assert (reply.status_code, reply.json()) == (200, {"count": 42})
    urlopen.assert_called_once()
    sent = urlopen.call_args.args[0]
    assert sent.full_url == COUNTER_URL
    assert "?" not in COUNTER_URL
    assert (sent.get_method(), sent.data) == ("GET", None)
    assert dict(sent.header_items()) == {"User-agent": "visit-counter/1"}


def test_only_the_deployed_server_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(DEPLOYED_COMMIT_ENV_VAR, raising=False)
    with patch("astrologer.api.visits.urlopen") as urlopen:
        reply = TestClient(create_app()).post("/api/v1/visits")
    assert (reply.status_code, reply.json()) == (200, {"count": None})
    urlopen.assert_not_called()


@pytest.mark.parametrize("body", [{"error": "x"}, {"value": "7"}, {"value": 0}, []])
def test_an_unexpected_reply_gives_no_count(deployed: TestClient, body: object) -> None:
    with patch("astrologer.api.visits.urlopen") as urlopen:
        _reply(urlopen, body)
        assert deployed.post("/api/v1/visits").json() == {"count": None}


def test_a_failure_gives_no_count_and_no_error(
    deployed: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with (
        caplog.at_level(logging.WARNING, logger="astrologer.api.visits"),
        patch("astrologer.api.visits.urlopen", side_effect=OSError("synthetic detail")),
    ):
        reply = deployed.post("/api/v1/visits")
    assert (reply.status_code, reply.json()) == (200, {"count": None})
    assert "visit_not_counted reason=OSError" in caplog.text
    assert "synthetic detail" not in caplog.text


def test_a_slow_counter_is_not_waited_for() -> None:
    with patch("astrologer.api.visits.urlopen", side_effect=lambda *_, **__: time.sleep(0.6)):
        started = time.monotonic()
        assert AbacusVisitCounter(deadline_seconds=0.05).add() is None
        assert time.monotonic() - started < 0.4


def test_health_checks_are_not_visits(deployed: TestClient) -> None:
    with patch("astrologer.api.visits.urlopen") as urlopen:
        assert deployed.get("/health").status_code == 200
    urlopen.assert_not_called()
