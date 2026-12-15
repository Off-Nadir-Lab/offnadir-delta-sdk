"""Verify-by-satellite card: for a point and the day of an event, the clearest Sentinel-2 image
before and after (with a crop of each), whether a Sentinel-1 radar pair from the same orbit
exists, and what those images can and cannot show. Metered — one charge per card.

``date`` is the calendar day of the event where it happened. Pass ``time`` when the event time
is known: without it, an image taken on the event day cannot be placed before or after it.
Wherever you show the crops, show ``card.credits`` with them.

The server answers 404 until the card is opened on the deployment you call.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from ..models import VerifyCardResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_VERIFY_CARD = "/api/v1/verify-card"


def _params(lat: float, lon: float, date: str, time: Optional[str]) -> dict[str, Any]:
    params: dict[str, Any] = {"lat": lat, "lon": lon, "date": date}
    if time is not None:
        params["time"] = time
    return params


class VerifyCardResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(
        self, *, lat: float, lon: float, date: str, time: Optional[str] = None
    ) -> VerifyCardResponse:
        """Build the card for one point and day (metered)."""
        data = self._client._request("GET", _VERIFY_CARD, params=_params(lat, lon, date, time))
        return VerifyCardResponse.model_validate(data)


class AsyncVerifyCardResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(
        self, *, lat: float, lon: float, date: str, time: Optional[str] = None
    ) -> VerifyCardResponse:
        params = _params(lat, lon, date, time)
        data = await self._client._request("GET", _VERIFY_CARD, params=params)
        return VerifyCardResponse.model_validate(data)
