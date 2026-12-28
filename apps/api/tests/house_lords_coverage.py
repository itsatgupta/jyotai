"""NEXT-V160: how many approved readings a chart shows, for 100 random synthetic births.

    uv run python tests/house_lords_coverage.py [--births 100]

Counts, for each chart, the readings of the horoscope PDF (every reading the app shows for the
chart) and how many of the twelve house lords have at least one.  It uses only what release 1.5.0
has too, so the same file run in a checkout of ``v1.5.0`` gives the figures before.
"""

import argparse
import json
import logging
import random
import re
from datetime import date, timedelta
from statistics import mean
from typing import Any

from fastapi.testclient import TestClient

from astrologer.api import horoscope as api
from astrologer.common.config import Settings
from astrologer.main import create_app

SEED = 160
AS_OF = "2026-12-28T00:00:00Z"
PLACES = (
    ("Asia/Kolkata", 28.61, 77.21),
    ("Asia/Kolkata", 13.08, 80.27),
    ("Asia/Kolkata", 19.08, 72.88),
    ("Asia/Kolkata", 22.57, 88.36),
    ("Europe/London", 51.51, -0.13),
    ("America/New_York", 40.71, -74.01),
    ("Asia/Singapore", 1.35, 103.82),
    ("Australia/Sydney", -33.87, 151.21),
)
_LORD = re.compile(r"\.house_lord\.(\d+)\.")


def births(count: int) -> list[dict[str, Any]]:
    chosen = random.Random(SEED)
    found = []
    for _ in range(count):
        zone, latitude, longitude = chosen.choice(PLACES)
        day = date(1940, 1, 1) + timedelta(days=chosen.randrange(25_567))
        found.append(
            {
                "birth_date": day.isoformat(),
                # Never in the hours a clock change can skip or repeat.
                "birth_time": f"{chosen.randrange(4, 23):02d}:{chosen.randrange(60):02d}:00",
                "timezone": zone,
                "latitude": latitude,
                "longitude": longitude,
            }
        )
    return found


def measure(count: int) -> dict[str, Any]:
    kept: list[Any] = []

    def keep(document: Any) -> bytes:
        kept.append(document)
        return b"%PDF-"

    original, api.render_horoscope = api.render_horoscope, keep
    try:
        client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
        for birth in births(count):
            reply = client.post(
                "/api/v1/horoscope/pdf", json={"birth_input": birth, "as_of": AS_OF}
            )
            assert reply.status_code == 200, reply.text
    finally:
        api.render_horoscope = original
    readings = [[r.reading_id for r in document.readings()] for document in kept]
    of_lords = [[r for r in ids if _LORD.search(r) and ".timing." not in r] for ids in readings]
    lords = [len({_LORD.search(r).group(1) for r in ids}) for ids in of_lords]  # type: ignore[union-attr]

    def spread(values: list[int]) -> dict[str, float]:
        return {"mean": round(mean(values), 2), "least": min(values), "most": max(values)}

    return {
        "births": len(kept),
        "readings_per_chart": spread([len(ids) for ids in readings]),
        "house_lord_readings_per_chart": spread([len(ids) for ids in of_lords]),
        "house_lords_with_a_reading_of_12": spread(lords),
    }


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    parser = argparse.ArgumentParser()
    parser.add_argument("--births", type=int, default=100)
    print(json.dumps(measure(parser.parse_args().births), indent=2))
