"""NEXT-EXPLAIN-PREVIEW: validator v3, prompt v5, the owner's preview mode, the daily call cap
and ``GET /health/explainer``.  Synthetic births only; the model is a fake transport."""

import json
import logging
import re
from collections.abc import Iterator
from concurrent.futures import Future
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from test_explain_01 import CAREER, _body

import astrologer.api.analyze as analyze_api
import astrologer.api.explainer as explainer_api
from astrologer.api.explainer import (
    PREVIEW_EXPLAINER_HEADER,
    PREVIEW_HEADER,
    PreviewToken,
    plain_words_source,
)
from astrologer.application.consultation import ConsultationStore
from astrologer.common.config import Settings
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.models import CompositionProviderRequest, CompositionProviderResponse
from astrologer.composition.plain_words import (
    _INSTRUCTIONS,
    PLAIN_WORDS_CACHE,
    PLAIN_WORDS_COUNTER,
    PROMPT_VERSION,
    VALIDATOR_VERSION,
    PacketItem,
    PlainWordsExplainer,
    PlainWordsPacket,
    _ParagraphOutput,
    validate_plain_words,
)
from astrologer.knowledge.glossary import active_glossary
from astrologer.main import create_app

TOKEN = "preview-" + "A1b2C3d4" * 5  # 48 URL-safe characters; a test value, not a secret
OTHER = "preview-" + "Z9y8X7w6" * 5
MARRIAGE = "When will I get married?"


@pytest.fixture(autouse=True)
def _clean(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # Hermetic: a developer shell may export these.
    for name in ("EXPLAINER_API_KEY", "EXPLAINER_ENABLED", "EXPLAINER_PREVIEW_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()
    analyze_api.consultation_store = ConsultationStore()
    yield
    PLAIN_WORDS_COUNTER.reset()
    PLAIN_WORDS_CACHE.clear()


# --- validator v3: a "rule" paragraph cites a reviewed rule ---------------------------------


def _rule_packet() -> PlainWordsPacket:
    glossary = active_glossary()
    entry = glossary.entry("reviewed_rule")
    assert entry is not None
    return PlainWordsPacket(
        domain="marriage",
        items=(
            PacketItem(id="answer:a1", kind="answer", text="Your answer's first sentence."),
            PacketItem(id="answer:a3", kind="answer", text="Your answer's third sentence."),
            PacketItem(id="answer:a6", kind="answer", text="Your answer's sixth sentence."),
            PacketItem(
                id="rule:r1",
                kind="rule",
                text="A reviewed rule statement, given as context.",
                provider_text="A reviewed rule statement, given as context.",
            ),
            PacketItem(
                id="gloss:reviewed_rule",
                kind="gloss",
                text=entry.text,
                provider_text=entry.text,
            ),
        ),
    )


# The rule paragraphs of the eight gate-run-2 samples that presented something else as "the
# reviewed rule the answer quotes" (docs/review/explain-samples.md, samples 5, 6, 7, 12, 13,
# 14, 18 and 19), as the model wrote them.
MISLABELLED = (
    "Here is the reviewed rule the answer quotes: {answer:a3} In plain words, it is a statement "
    "about this placement, given as context.",
    "Here is the reviewed rule the answer quotes: {gloss:reviewed_rule} In plain words, it is a "
    "statement about this placement, given as context.",
    "Here is the reviewed rule the answer quotes: {answer:a6} In plain words, it is a statement "
    "about the Navamsa placement, given as context.",
    "The answer also refers to a reviewed rule. Here it is: {gloss:reviewed_rule} In plain "
    "words, it is a statement about this placement, given as context.",
    "Here is the reviewed rule the answer quotes: {answer:a1} In plain words, it is a statement "
    "about this placement, given as context.",
    "Here is the reviewed rule the answer quotes: {gloss:reviewed_rule} In plain words, it is a "
    "statement that applies only when its calculated condition is met.",
    "Here is the reviewed rule the answer quotes: {gloss:reviewed_rule} It is a statement about "
    "a placement, given as context.",
)


@pytest.mark.parametrize("text", MISLABELLED)
def test_a_rule_paragraph_without_a_rule_reference_is_rejected(text: str) -> None:
    paragraph = _ParagraphOutput(topic="rule", text=text)
    rejection = validate_plain_words([paragraph], _rule_packet(), active_glossary())
    assert rejection is not None
    assert (rejection.reason, rejection.paragraph) == ("rule_without_rule_reference", 0)


def test_a_rule_paragraph_citing_a_rule_passes() -> None:
    paragraph = _ParagraphOutput(
        topic="rule", text="This is the reviewed rule the answer quotes: {rule:r1}"
    )
    assert validate_plain_words([paragraph], _rule_packet(), active_glossary()) is None


def test_the_rule_check_applies_to_rule_paragraphs_only() -> None:
    # The same answer reference outside a "rule" paragraph is not affected by the new check.
    paragraph = _ParagraphOutput(
        topic="no_date_or_ranking", text="Here is the answer's own line: {answer:a1}"
    )
    rejection = validate_plain_words([paragraph], _rule_packet(), active_glossary())
    assert rejection is None or rejection.reason != "rule_without_rule_reference"


def test_versions_record_validator_v4_and_prompt_v7() -> None:
    assert VALIDATOR_VERSION == "plain-words-validator-v4"
    assert PROMPT_VERSION == "plain-words-prompt-v7"


# --- prompt v5 and v6 ----------------------------------------------------------------------


def test_the_prompt_has_no_copyable_rule_or_counting_example() -> None:
    lowered = _INSTRUCTIONS.lower()
    # The sentence about 15 of 20 gate samples copied, and the counting lead-ins.
    assert "in plain words, it is a statement about this placement" not in lowered
    assert "given as context" not in lowered
    assert "here is one term" not in lowered
    assert "here is another" not in lowered
    assert "together they" not in lowered


def test_the_prompt_rules_out_counting_numbers_and_terms_without_a_glossary_entry() -> None:
    lowered = _INSTRUCTIONS.lower()
    assert "counting or ordering word" in lowered
    for counting in ("'one more'", "'two more'", "'both'", "'several'", "'another'", "'more'"):
        assert counting in lowered
    assert "number word" in lowered
    assert "a term with no glossary entry in the packet is never used" in lowered
    assert 'write no "rule" paragraph' in lowered
    assert "exactly one paragraph (never a second one)" in lowered
    assert "never echo a role" in lowered


def test_v6_the_rule_stands_alone_and_nothing_is_announced() -> None:
    # Gate run 3 (v5): asked to restate the rule "in simpler words", the model added meaning
    # words and house ordinals; it also wrote "Two more terms" and "Now for the eleventh house".
    lowered = _INSTRUCTIONS.lower()
    assert "in simpler words" not in lowered
    assert "write nothing after it" in lowered
    assert (
        '{gloss:reviewed_rule} is a glossary entry: it belongs in the "term" paragraph' in lowered
    )
    assert "never announce what comes next" in lowered
    assert "point, points" in lowered


def test_v7_states_the_validator_v4_limits() -> None:
    lowered = _INSTRUCTIONS.lower()
    assert "at most three glossary references" in lowered
    assert "four or more and the whole explanation is rejected" in lowered
    assert "never before any other reference" in lowered
    assert "not 'also, {fact:lagna}'" in lowered and "not after a colon" in lowered
    assert "always cite {gloss:no_date_or_ranking}" in lowered
    assert "without numbering them" in lowered
    assert "drops the whole explanation if any paragraph breaks one" in lowered


# --- preview access -----------------------------------------------------------------------------


class _RefTransport:
    """A fake model that answers with references only (the gate's wiring-check shape)."""

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        self.calls += 1
        payload = json.loads(request.user_payload_json)
        facts = [item["ref"] for item in payload.get("facts", [])][:6]
        must = " ".join(payload.get("no_date_paragraph_must_cite", []))
        paragraphs = [{"topic": "derivation", "text": " ".join(f"{ref}." for ref in facts)}]
        paragraphs.append(
            {
                "topic": "no_date_or_ranking",
                "text": f"Notice the answer gives no date: {must} {{gloss:no_date_or_ranking}}",
            }
        )
        return CompositionProviderResponse(
            output_json=json.dumps({"paragraphs": paragraphs}),
            provider_id="fake",
            model_id="fake-reference-transport",
            input_tokens=5_000,
            output_tokens=500,
        )


def _settings(**values: Any) -> Settings:
    return Settings(_env_file=None, llm_enabled=False, **values)  # type: ignore[call-arg]


LLM = {PREVIEW_EXPLAINER_HEADER: "llm"}


def _client(
    monkeypatch: pytest.MonkeyPatch, transport: _RefTransport | None = None, **values: Any
) -> TestClient:
    fake = transport or _RefTransport()
    monkeypatch.setattr(analyze_api, "_transport", lambda _settings: fake)
    return TestClient(create_app(_settings(**values)))


def _analyze(
    client: TestClient, question: str = CAREER, header: str | None = None
) -> dict[str, Any]:
    # NEXT-PLAINWORDS-01: the live model needs the token and the explicit LLM choice (the
    # token alone gets the deterministic panel).
    headers = {PREVIEW_HEADER: header, **LLM} if header is not None else {}
    response = client.post("/api/v1/analyze", json=_body(question), headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, dict)
    return body


def test_preview_settings_default_off_and_never_show_the_token() -> None:
    settings = _settings()
    assert settings.explainer_preview_token is None
    assert settings.explainer_daily_call_cap == 500
    configured = _settings(EXPLAINER_PREVIEW_TOKEN=TOKEN, EXPLAINER_DAILY_CALL_CAP="7")
    assert configured.explainer_daily_call_cap == 7
    assert TOKEN not in repr(configured) and TOKEN not in str(configured)
    assert TOKEN not in repr(PreviewToken(configured.explainer_preview_token))


def test_flag_off_with_the_preview_header_runs_the_explainer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _RefTransport()
    client = _client(monkeypatch, fake, explainer_preview_token=SecretStr(TOKEN))
    body = _analyze(client, header=TOKEN)
    assert fake.calls == 1
    explanation = body["answers"][0]["plain_words"]
    assert explanation["prompt_version"] == "plain-words-prompt-v7"
    assert explanation["validator_version"] == "plain-words-validator-v4"
    # The consultation endpoint, too.
    response = client.post(
        "/api/v1/consultation", json=_body(MARRIAGE), headers={PREVIEW_HEADER: TOKEN, **LLM}
    )
    assert response.status_code == 200
    assert fake.calls == 2


@pytest.mark.parametrize(
    "header",
    [None, "", OTHER, TOKEN[:-1], TOKEN + "x", TOKEN.lower(), f" {TOKEN}", "é" * 48],
)
def test_without_the_right_header_answers_are_exactly_as_with_the_explainer_off(
    monkeypatch: pytest.MonkeyPatch, header: str | None
) -> None:
    fake = _RefTransport()
    preview = _client(monkeypatch, fake, explainer_preview_token=SecretStr(TOKEN))
    plain = _client(monkeypatch, fake)
    if header is not None and not header.isascii():
        # httpx refuses non-ASCII header values; the token check gets them as latin-1 text.
        assert not PreviewToken(SecretStr(TOKEN)).matches(header)
        return
    with_token_app = _analyze(preview, header=header)
    without_token_app = _analyze(plain)
    assert with_token_app == without_token_app
    assert "plain_words" not in json.dumps(with_token_app)
    assert fake.calls == 0
    response = preview.post(
        "/api/v1/consultation",
        json=_body(),
        headers={PREVIEW_HEADER: header, **LLM} if header is not None else {},
    )
    assert "plain_words" not in response.text
    assert fake.calls == 0


def test_the_header_does_nothing_when_no_token_is_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _RefTransport()
    client = _client(monkeypatch, fake)
    assert "plain_words" not in json.dumps(_analyze(client, header=TOKEN))
    assert fake.calls == 0


@pytest.mark.parametrize(
    "bad", ["short-token", "x" * 31, "a" * 31 + " ", "a" * 40 + "/", "a" * 257]
)
def test_a_token_of_the_wrong_shape_leaves_preview_off_and_is_never_logged(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, bad: str
) -> None:
    caplog.set_level(logging.DEBUG)
    fake = _RefTransport()
    client = _client(monkeypatch, fake, explainer_preview_token=SecretStr(bad))
    if bad.isascii() and bad.strip() == bad:
        assert "plain_words" not in json.dumps(_analyze(client, header=bad))
    assert fake.calls == 0
    assert "explainer_preview_token_invalid preview=off" in caplog.text
    assert bad not in caplog.text


def test_explainer_enabled_no_longer_opens_the_live_model_to_everyone(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # NEXT-PLAINWORDS-01: the live model is reachable only with the preview token and the
    # explicit LLM choice; EXPLAINER_ENABLED=true is ignored (and logged once at start-up).
    caplog.set_level(logging.WARNING)
    fake = _RefTransport()
    client = _client(monkeypatch, fake, explainer_enabled=True)
    assert "explainer_enabled_ignored llm=preview_only" in caplog.text
    assert "plain_words" not in json.dumps(_analyze(client))
    assert fake.calls == 0


def test_access_decision() -> None:
    token = PreviewToken(SecretStr(TOKEN))
    off = _settings()
    llm_flag = _settings(explainer_enabled=True)
    panel_on = _settings(plain_words_enabled=True)
    assert plain_words_source(llm_flag, token, None) is None
    assert plain_words_source(off, token, None) is None
    assert plain_words_source(off, token, TOKEN) == "panel"
    assert plain_words_source(off, token, TOKEN, "llm") == "llm"
    assert plain_words_source(off, token, TOKEN, "LLM") == "panel"
    assert plain_words_source(off, token, OTHER, "llm") is None
    assert plain_words_source(panel_on, token, None) == "panel"
    assert plain_words_source(panel_on, token, OTHER, "llm") == "panel"
    assert plain_words_source(panel_on, PreviewToken(None), TOKEN, "llm") == "panel"
    assert plain_words_source(off, PreviewToken(None), TOKEN, "llm") is None


def test_the_token_is_compared_in_constant_time(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[object, object]] = []
    real = explainer_api.hmac.compare_digest

    def spy(a: bytes, b: bytes) -> bool:
        seen.append((type(a), type(b)))
        return real(a, b)

    monkeypatch.setattr(explainer_api.hmac, "compare_digest", spy)
    token = PreviewToken(SecretStr(TOKEN))
    assert token.matches(TOKEN) and not token.matches(OTHER)
    assert seen == [(bytes, bytes), (bytes, bytes)]


def test_the_token_is_never_logged_or_returned(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    fake = _RefTransport()
    client = _client(monkeypatch, fake, explainer_preview_token=SecretStr(TOKEN))
    bodies = [
        json.dumps(_analyze(client, header=TOKEN)),
        json.dumps(_analyze(client, header=OTHER)),
    ]
    bodies.append(client.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).text)
    bodies.append(client.get("/health/explainer", headers={PREVIEW_HEADER: OTHER}).text)
    bodies.append(
        client.post(
            "/api/v1/consultation", json=_body(), headers={PREVIEW_HEADER: TOKEN, **LLM}
        ).text
    )
    assert fake.calls >= 1
    assert all(TOKEN not in body and OTHER not in body for body in bodies)
    assert TOKEN not in caplog.text and OTHER not in caplog.text


def test_cors_allows_the_preview_header(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(
        monkeypatch,
        explainer_preview_token=SecretStr(TOKEN),
        cors_allowed_origins=["https://jyotai.example"],
    )
    response = client.options(
        "/api/v1/consultation",
        headers={
            "Origin": "https://jyotai.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": (
                "content-type,x-jyotai-preview,x-jyotai-preview-explainer"
            ),
        },
    )
    assert response.status_code == 200
    allowed = response.headers["access-control-allow-headers"].lower()
    assert "x-jyotai-preview" in allowed and "x-jyotai-preview-explainer" in allowed


# --- daily call cap and the daily line ----------------------------------------------------------


class _Clock:
    def __init__(self, start: datetime) -> None:
        self.now = start

    def __call__(self) -> datetime:
        return self.now


DAY = datetime(2026, 12, 3, 9, 30, tzinfo=UTC)


def _response(input_tokens: int | None = 5_000, output_tokens: int | None = 500) -> Any:
    future: Future[CompositionProviderResponse] = Future()
    future.set_result(
        CompositionProviderResponse(
            output_json="{}",
            provider_id="anthropic",
            model_id="claude-haiku-5-5",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
    )
    return future


def test_the_cap_counts_model_calls_and_stops_at_the_cap(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    usage = ExplainerUsage(daily_call_cap=2, price_model="claude-haiku-5-5", clock=_Clock(DAY))
    usage.record_cache_hit()
    assert [usage.try_start_call() for _ in range(4)] == [True, True, False, False]
    assert usage.capped()
    snapshot = usage.snapshot()
    assert (snapshot["model_calls"], snapshot["cache_hits"], snapshot["skipped_at_cap"]) == (
        2,
        1,
        2,
    )
    # The cap is reported once per day, without user data.
    assert caplog.text.count("explainer_daily_cap_reached date=2026-12-03 cap=2") == 1


def test_a_cap_of_zero_sends_nothing() -> None:
    usage = ExplainerUsage(daily_call_cap=0, clock=_Clock(DAY))
    assert usage.try_start_call() is False
    assert usage.capped()


def test_cost_is_estimated_from_the_providers_own_token_usage() -> None:
    usage = ExplainerUsage(price_model="claude-haiku-5-5", clock=_Clock(DAY))
    usage.record_completion(_response(5_000, 500))
    usage.record_completion(_response(None, None))
    failed: Future[CompositionProviderResponse] = Future()
    failed.set_exception(RuntimeError("provider down"))
    usage.record_completion(failed)
    snapshot = usage.snapshot()
    assert (snapshot["input_tokens"], snapshot["output_tokens"]) == (5_000, 500)
    assert snapshot["estimated_cost_usd"] == pytest.approx((5_000 * 0.10 + 500 * 0.50) / 1e6)
    assert snapshot["unpriced_calls"] == 1
    unknown = ExplainerUsage(price_model="", clock=_Clock(DAY))
    unknown.record_completion(_response())
    assert unknown.snapshot()["unpriced_calls"] == 1
    assert unknown.snapshot()["estimated_cost_usd"] == 0


_DAILY_LINE = re.compile(
    r"^explainer_daily date=\d{4}-\d\d-\d\d model_calls=\d+ cache_hits=\d+ accepted=\d+ "
    r"rejected=\d+ timeouts=\d+ provider_failures=\d+ skipped_at_cap=\d+ input_tokens=\d+ "
    r"output_tokens=\d+ estimated_cost_usd=\d+\.\d{6} price_model=[\w.-]+ cap=\d+ "
    r"reason=(?:day_end|shutdown)$"
)


def test_one_line_per_day_then_the_counts_start_again(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    clock = _Clock(DAY)
    usage = ExplainerUsage(daily_call_cap=1, price_model="claude-haiku-5-5", clock=clock)
    assert usage.try_start_call()
    usage.record_completion(_response())
    usage.record_outcome("accepted")
    usage.record_cache_hit()
    assert not usage.try_start_call()  # capped today
    clock.now = DAY + timedelta(hours=15)  # 00:30 UTC the next day
    assert usage.try_start_call()  # a new day: the cap starts again
    lines = [
        r.getMessage() for r in caplog.records if r.getMessage().startswith("explainer_daily ")
    ]
    assert lines == [
        "explainer_daily date=2026-12-03 model_calls=1 cache_hits=1 accepted=1 rejected=0 "
        "timeouts=0 provider_failures=0 skipped_at_cap=1 input_tokens=5000 output_tokens=500 "
        "estimated_cost_usd=0.000750 price_model=claude-haiku-5-5 cap=1 reason=day_end"
    ]
    assert all(_DAILY_LINE.match(line) for line in lines)
    assert usage.snapshot()["date_utc"] == "2026-12-04"
    assert usage.snapshot()["model_calls"] == 1


def test_a_day_without_explainer_activity_writes_no_line(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    clock = _Clock(DAY)
    usage = ExplainerUsage(clock=clock)
    usage.snapshot()
    clock.now = DAY + timedelta(days=1)
    usage.snapshot()
    usage.flush()
    assert "explainer_daily " not in caplog.text


def test_the_explainer_skips_silently_at_the_cap_and_cache_hits_do_not_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _RefTransport()
    client = _client(
        monkeypatch, fake, explainer_preview_token=SecretStr(TOKEN), explainer_daily_call_cap=1
    )
    first = _analyze(client, header=TOKEN)
    assert "plain_words" in first["answers"][0]
    again = _analyze(client, header=TOKEN)  # the same answer: a cache hit, not a call
    assert again["answers"][0]["plain_words"]["cached"] is True
    capped = _analyze(client, MARRIAGE, header=TOKEN)  # a new answer at the cap
    assert fake.calls == 1
    off = _analyze(_client(monkeypatch, fake), MARRIAGE)
    assert capped == off  # the answer is exactly the explainer-off answer
    health = client.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()
    assert health["mode"] == "capped"
    assert (health["model_calls"], health["cache_hits"], health["skipped_at_cap"]) == (1, 1, 1)
    assert PLAIN_WORDS_COUNTER.snapshot()["skipped:daily_cap"] == 1


def test_the_days_counts_are_logged_at_shutdown(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)
    fake = _RefTransport()
    monkeypatch.setattr(analyze_api, "_transport", lambda _settings: fake)
    app = create_app(_settings(explainer_preview_token=SecretStr(TOKEN)))
    with TestClient(app) as client:
        _analyze(client, header=TOKEN)
    lines = [
        r.getMessage() for r in caplog.records if r.getMessage().startswith("explainer_daily ")
    ]
    assert len(lines) == 1 and lines[0].endswith("reason=shutdown")
    assert _DAILY_LINE.match(lines[0])
    assert "model_calls=1 " in lines[0]


def test_an_explainer_without_usage_is_uncapped() -> None:
    explainer = PlainWordsExplainer(_RefTransport())  # type: ignore[arg-type]
    assert explainer._usage is None


# --- GET /health/explainer ----------------------------------------------------------------------


@pytest.mark.parametrize("header", [None, "", OTHER, TOKEN[:-1]])
def test_health_explainer_is_hidden_without_the_token(
    monkeypatch: pytest.MonkeyPatch, header: str | None
) -> None:
    client = _client(monkeypatch, explainer_preview_token=SecretStr(TOKEN))
    response = client.get(
        "/health/explainer", headers={PREVIEW_HEADER: header} if header is not None else {}
    )
    assert response.status_code == 404
    assert response.json() == client.get("/no-such-path").json()


def test_health_explainer_is_hidden_when_no_token_is_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _client(monkeypatch, explainer_enabled=True)
    assert client.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).status_code == 404


def test_health_explainer_shows_todays_counts_and_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _RefTransport()
    client = _client(monkeypatch, fake, explainer_preview_token=SecretStr(TOKEN))
    _analyze(client, header=TOKEN)
    _analyze(client, header=TOKEN)
    response = client.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    health = response.json()
    assert health["mode"] == "preview"
    assert health["explainer_enabled"] is False
    assert (health["model_calls"], health["cache_hits"]) == (1, 1)
    assert health["accepted"] + health["rejected"] == 1
    assert (health["input_tokens"], health["output_tokens"]) == (5_000, 500)
    assert health["daily_call_cap"] == 500
    assert health["date_utc"] == datetime.now(UTC).date().isoformat()
    assert health["prompt_version"] == "plain-words-prompt-v7"
    assert health["validator_version"] == "plain-words-validator-v4"
    # No user data: no question, birth detail or answer text.
    text = response.text
    for value in (CAREER, "1960-04-01", "Synthetic", "28.6", "plain_words", "answer"):
        assert value not in text


@pytest.mark.parametrize(
    ("values", "mode"),
    [
        ({}, "preview"),
        ({"explainer_enabled": True}, "preview"),  # NEXT-PLAINWORDS-01: no "on" any more
        ({"explainer_daily_call_cap": 0}, "capped"),
        ({"explainer_provider": "anthropic"}, "off"),  # no EXPLAINER_API_KEY: cannot run
        ({"explainer_provider": "anthropic", "explainer_api_key": SecretStr("sk-test")}, "preview"),
    ],
)
def test_health_explainer_mode(
    monkeypatch: pytest.MonkeyPatch, values: dict[str, Any], mode: str
) -> None:
    client = _client(monkeypatch, explainer_preview_token=SecretStr(TOKEN), **values)
    health = client.get("/health/explainer", headers={PREVIEW_HEADER: TOKEN}).json()
    assert health["mode"] == mode
    if values.get("explainer_provider") == "anthropic":
        assert (health["provider"], health["model"], health["price_model"]) == (
            "anthropic",
            "claude-haiku-5-5",
            "claude-haiku-5-5",
        )
        assert "sk-test" not in json.dumps(health)


def test_the_plain_health_endpoint_is_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(monkeypatch, explainer_preview_token=SecretStr(TOKEN))
    assert set(client.get("/health").json()) == {"status", "commit"}


# --- an over-long rendered paragraph (gate run 4) ------------------------------------------------


def _long_glossary_packet() -> PlainWordsPacket:
    glossary = active_glossary()
    # Every entry: thirteen or more long ones in one paragraph render past 4,000 characters
    # (gate run 4's term paragraphs cited ten and more).
    entries = sorted(glossary.entries, key=lambda entry: len(entry.text), reverse=True)
    items = [
        PacketItem(id=f"gloss:{entry.id}", kind="gloss", text=entry.text, provider_text=entry.text)
        for entry in entries
    ]
    items.append(PacketItem(id="answer:a1", kind="answer", text="Your answer's first sentence."))
    return PlainWordsPacket(domain="career", items=tuple(items))


def _long_term_paragraph(packet: PlainWordsPacket) -> str:
    refs = [item.reference for item in packet.items if item.kind == "gloss"]
    return " ".join(f"The answer uses this term: {ref}" for ref in refs)


def test_a_rendered_paragraph_over_the_limit_is_rejected_not_raised() -> None:
    # Since validator v4 a glossary dump is rejected first (too_many_glossary_entries); a
    # paragraph can still render past the limit through long answer sentences.
    long_sentence = "This is a long synthetic answer sentence about the chart. " * 25
    packet = PlainWordsPacket(
        domain="career",
        items=tuple(
            PacketItem(id=f"answer:a{n}", kind="answer", text=long_sentence.strip())
            for n in (1, 2, 3)
        ),
    )
    paragraph = _ParagraphOutput(
        topic="derivation", text="The answer says this. {answer:a1} {answer:a2} {answer:a3}"
    )
    from astrologer.composition.plain_words import render

    rendered, _pieces = render(paragraph.text, packet.by_id())
    assert len(rendered) > 4000
    rejection = validate_plain_words([paragraph], packet, active_glossary())
    assert rejection is not None and rejection.reason == "too_long"


def test_a_glossary_dump_is_rejected() -> None:
    packet = _long_glossary_packet()
    paragraph = _ParagraphOutput(topic="term", text=_long_term_paragraph(packet))
    rejection = validate_plain_words([paragraph], packet, active_glossary())
    assert rejection is not None and rejection.reason == "too_many_glossary_entries"


class _Writes:
    def __init__(self, output: dict[str, object]) -> None:
        self.output = output

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        return CompositionProviderResponse(
            output_json=json.dumps(self.output), provider_id="fake", model_id="fake"
        )


def test_the_explainer_never_raises_when_the_explanation_cannot_be_built(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Gate run 4: four accepted outputs whose rendering broke a field limit of the explanation
    # model raised out of the explainer, and the answer endpoints answered 503.  Any failure
    # while building an accepted explanation now falls back to the answer alone.
    import astrologer.composition.plain_words as plain_words

    packet = _long_glossary_packet()
    output = {"paragraphs": [{"topic": "term", "text": "The answer uses this term: {gloss:d1}"}]}
    monkeypatch.setattr(plain_words, "validate_plain_words", lambda *_args: None)

    def broken(*_args: object, **_kwargs: object) -> object:
        raise ValueError("synthetic build failure")

    monkeypatch.setattr(plain_words, "PlainWordsExplanation", broken)
    usage = ExplainerUsage(clock=_Clock(DAY))
    explainer = PlainWordsExplainer(_Writes(output), cache=None, usage=usage)  # type: ignore[arg-type]
    assert explainer.explain(packet) is None
    snapshot = usage.snapshot()
    assert (snapshot["accepted"], snapshot["rejected"]) == (0, 1)
    assert PLAIN_WORDS_COUNTER.snapshot().get("rejected:explanation_not_built") == 1
    assert "plain_words_accepted" not in caplog.text
