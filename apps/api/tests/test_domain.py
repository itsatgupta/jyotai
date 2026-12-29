"""NEXT-DOMAIN: astroatul.com. The origins that may call the API are the server's own setting
(``CORS_ALLOWED_ORIGINS``); the PDF's footer has the site's address. Synthetic birth only."""

import io

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from astrologer.common.config import Settings
from astrologer.main import create_app

# The value of ``CORS_ALLOWED_ORIGINS`` on Render, as docs/HANDOVER.md gives it.
ON_RENDER = '["https://astroatul.com","https://www.astroatul.com","https://jyotai.vercel.app"]'


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", ON_RENDER)
    return TestClient(create_app(Settings(plain_words_enabled=True, _env_file=None)))


def _preflight(client: TestClient, origin: str) -> tuple[int, str | None]:
    reply = client.options(
        "/api/v1/consultation",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    return reply.status_code, reply.headers.get("access-control-allow-origin")


@pytest.mark.parametrize(
    "origin", ["https://astroatul.com", "https://www.astroatul.com", "https://jyotai.vercel.app"]
)
def test_the_site_may_call_the_api_from_each_of_its_addresses(
    client: TestClient, origin: str
) -> None:
    assert _preflight(client, origin) == (200, origin)
    assert client.get("/health", headers={"Origin": origin}).headers[
        "access-control-allow-origin"
    ] == (origin)


@pytest.mark.parametrize(
    "origin",
    ["http://astroatul.com", "https://astroatul.com.example.org", "https://x.astroatul.com"],
)
def test_no_other_origin_may(client: TestClient, origin: str) -> None:
    assert _preflight(client, origin) == (400, None)


@pytest.mark.parametrize("language", ["en", "hi"])
def test_every_page_of_the_pdf_but_the_cover_links_to_the_site(
    client: TestClient, language: str
) -> None:
    birth = {
        "birth_date": "1990-05-15",
        "birth_time": "10:30:00",
        "timezone": "UTC",
        "latitude": 0,
        "longitude": 0,
    }
    reply = client.post(
        "/api/v1/horoscope/pdf",
        json={"birth_input": birth, "as_of": "2026-12-29T00:00:00Z", "language": language},
    )
    assert reply.status_code == 200
    _, *pages = PdfReader(io.BytesIO(reply.content)).pages
    for number, page in enumerate(pages, 2):
        assert "astroatul.com" in page.extract_text(), number
        links = [note.get_object().get("/A", {}).get("/URI") for note in page["/Annots"]]
        assert "https://astroatul.com" in links, number
