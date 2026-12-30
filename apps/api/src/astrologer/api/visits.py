"""NEXT-VISITS: the small visit count in the page's footer.

One total, kept by Abacus (abacus.jasoncameron.dev), a free public counting service, since the
app's own server keeps nothing over a restart.  The service is asked to add one and is sent
nothing else: no address, no browser, no page, no birth detail.  It needs no account and no key,
so anyone who knows the counter's name can add to it.  When it fails, there is no count and the
page shows none.  Only the deployed server counts; a local run or a test never does."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated, Protocol
from urllib.request import Request as UrlRequest
from urllib.request import urlopen

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from astrologer.api.health import UNKNOWN_COMMIT, deployed_commit

router = APIRouter(prefix="/api/v1/visits", tags=["visits"])
_LOGGER = logging.getLogger(__name__)
COUNTER_URL = "https://abacus.jasoncameron.dev/hit/astroatul.com/visits"
# ``urlopen``'s timeout covers each socket operation only; the pool gives an overall deadline.
DEADLINE_SECONDS = 4.0
_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="visits")


class VisitsResponse(BaseModel):
    """The visits so far, this one included; null when they are not counted."""

    count: int | None


class VisitCounter(Protocol):
    def add(self) -> int | None: ...


class AbacusVisitCounter:
    """Adds one to a single public number, which the first visit creates."""

    def __init__(self, deadline_seconds: float = DEADLINE_SECONDS) -> None:
        self._deadline_seconds = deadline_seconds

    def add(self) -> int | None:
        try:
            return _POOL.submit(self._increment).result(timeout=self._deadline_seconds)
        except Exception as error:  # noqa: BLE001 - a count is never worth an error on the page
            _LOGGER.warning("visit_not_counted reason=%s", type(error).__name__)
            return None

    def _increment(self) -> int:
        request = UrlRequest(COUNTER_URL, headers={"User-Agent": "visit-counter/1"})
        with urlopen(request, timeout=self._deadline_seconds) as response:
            value = json.load(response)["value"]
        if type(value) is not int or value < 1:
            raise ValueError("unexpected reply")
        return value


class NoVisitCounter:
    """Anywhere but on the deployed server: nothing is asked, and there is no count."""

    def add(self) -> int | None:
        return None


def get_visit_counter() -> VisitCounter:
    return NoVisitCounter() if deployed_commit() == UNKNOWN_COMMIT else AbacusVisitCounter()


@router.post("", response_model=VisitsResponse)
def count_visit(
    counter: Annotated[VisitCounter, Depends(get_visit_counter)],
) -> VisitsResponse:
    """Count one visit.  It reads nothing of the request.  A plain ``def``: it runs in the
    threadpool, so a slow counter never blocks other requests."""
    return VisitsResponse(count=counter.add())
