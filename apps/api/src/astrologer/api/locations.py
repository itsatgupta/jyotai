"""Privacy-preserving location autocomplete endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from astrologer.common.config import Settings
from astrologer.locations.models import LocationSearchRequest, LocationSearchResponse
from astrologer.locations.service import GeoapifyLocationService, LocationLookupError

router = APIRouter(prefix="/api/v1/locations", tags=["locations"])


def get_location_service(request: Request) -> GeoapifyLocationService:
    """Build the adapter from server-only environment configuration."""
    settings: Settings = request.app.state.settings
    return GeoapifyLocationService(settings.geoapify_api_key)


def _search(query: str, service: GeoapifyLocationService) -> LocationSearchResponse:
    try:
        return LocationSearchResponse(results=service.search(query.strip()))
    except LocationLookupError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error


@router.post("/search", response_model=LocationSearchResponse)
def search_locations_post(
    request: LocationSearchRequest,
    service: Annotated[GeoapifyLocationService, Depends(get_location_service)],
) -> LocationSearchResponse:
    """Return a bounded, normalized set of selectable worldwide locations.

    NEXT-LAUNCH-02: the place query travels in the body, so it is in no URL and no
    request log.  A plain ``def``: FastAPI runs it in its threadpool, so a slow provider
    never blocks the event loop (and with it every other request)."""
    return _search(request.q, service)


@router.get("/search", response_model=LocationSearchResponse, deprecated=True)
def search_locations(
    q: Annotated[str, Query(min_length=3, max_length=120)],
    service: Annotated[GeoapifyLocationService, Depends(get_location_service)],
) -> LocationSearchResponse:
    """Deprecated GET form, kept for one release so a rollback of the web app still works.
    The access-log filter drops its query string (``astrologer.common.logging``)."""
    return _search(q, service)
