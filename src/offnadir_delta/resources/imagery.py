"""Imagery resource: STAC scene search (metadata only, no image bytes)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from .._transport import normalize_bbox
from ..models import ImageryResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_IMAGERY = "/api/v1/imagery"


def _params(
    bbox: Sequence[float],
    collection: Optional[str],
    date: Optional[str],
    days: Optional[int],
    cloud_cover_max: Optional[float],
    limit: Optional[int],
) -> dict[str, Any]:
    return {
        "bbox": normalize_bbox(bbox),  # required
        "collection": collection,
        "date": date,
        "days": days,
        "cloud_cover_max": cloud_cover_max,
        "limit": limit,
    }


class ImageryResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def search(
        self,
        *,
        bbox: Sequence[float],
        collection: Optional[str] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        cloud_cover_max: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> ImageryResponse:
        """Search satellite scenes over an AOI (metered: ``apiImagerySearch`` tokens).

        ``bbox`` is required. Defaults to the ``sentinel-2-l2a`` collection.
        """
        params = _params(bbox, collection, date, days, cloud_cover_max, limit)
        data = self._client._request("GET", _IMAGERY, params=params)
        return ImageryResponse.model_validate(data)


class AsyncImageryResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def search(
        self,
        *,
        bbox: Sequence[float],
        collection: Optional[str] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        cloud_cover_max: Optional[float] = None,
        limit: Optional[int] = None,
    ) -> ImageryResponse:
        params = _params(bbox, collection, date, days, cloud_cover_max, limit)
        data = await self._client._request("GET", _IMAGERY, params=params)
        return ImageryResponse.model_validate(data)
