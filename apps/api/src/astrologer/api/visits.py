"""NEXT-VISITS: the small visit count in the page's footer.

One total, kept in an Upstash Redis database, since the app's own server keeps nothing over a
restart.  The database is asked to add one and is sent nothing else: no address, no browser, no
page, no birth detail.  Without its two settings, or when it fails, there is no count and the
page shows none."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated, Protocol
from urllib.request import Request as UrlRequest
from urllib.request import urlopen

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from astrologer.common.config import Settings

router = APIRouter(prefix="/api/v1/visits", tags=["visits"])
_LOGGER = logging.getLogger(__name__)
VISITS_KEY = "astroatul:visits"
# ``urlopen``'s timeout covers each socket operation only; the pool gives an overall deadline.
DEADLINE_SECONDS = 4.0
_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="visits")


class VisitsResponse(BaseModel):
    """The visits so far, this one included; null when they are not counted."""

    count: int | None


class VisitCounter(Protocol):
    def add(self) -> int | None: ...


class UpstashVisitCounter:
    """Adds one to a single number over Upstash's REST interface."""

    def __init__(self, url: str, token: str, deadline_seconds: float = DEADLINE_SECONDS) -> None:
        self._url = url.strip().rstrip("/")
        self._token = token.strip()
        self._deadline_seconds = deadline_seconds

    def add(self) -> int | None:
        if not self._url.startswith("https://") or not self._token:
            return None
        try:
            return _POOL.submit(self._increment).result(timeout=self._deadline_seconds)
        except Exception as error:  # noqa: BLE001 - a count is never worth an error on the page
            # The kind only: a message could repeat the address of the database.
            _LOGGER.warning("visit_not_counted reason=%s", type(error).__name__)
            return None

    def _increment(self) -> int:
        request = UrlRequest(
            self._url,
            data=json.dumps(["INCR", VISITS_KEY]).encode(),
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urlopen(request, timeout=self._deadline_seconds) as response:  # noqa: S310
            result = json.load(response)["result"]
        if type(result) is not int or result < 1:
            raise ValueError("unexpected reply")
        return result


def get_visit_counter(request: Request) -> VisitCounter:
    settings: Settings = request.app.state.settings
    token = settings.upstash_redis_rest_token
    return UpstashVisitCounter(
        settings.upstash_redis_rest_url, token.get_secret_value() if token else ""
    )


@router.post("", response_model=VisitsResponse)
def count_visit(
    counter: Annotated[VisitCounter, Depends(get_visit_counter)],
) -> VisitsResponse:
    """Count one visit.  It reads nothing of the request.  A plain ``def``: it runs in the
    threadpool, so a slow database never blocks other requests."""
    return VisitsResponse(count=counter.add())
