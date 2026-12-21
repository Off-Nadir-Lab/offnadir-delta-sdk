"""Imagery resource: STAC scene search (metadata only, no image bytes)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from .._transport import normalize_bbox, points_param
from ..models import ImageryResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_IMAGERY = "/api/v1/imagery"


def _params(
    bbox: Sequence[float],
    collection: Optional[str],
    start_date: Optional[str],
    end_date: Optional[str],
    cloud_cover_max: Optional[float],
    limit: Optional[int],
    event_date: Optional[str] = None,
    event_point: Optional[Sequence[float]] = None,
    event_aoi: Optional[Sequence[float]] = None,
    event_timestamp: Optional[str] = None,
    event_points: Any = None,
    as_of: Optional[str] = None,
) -> dict[str, Any]:
    if event_point is not None and len(list(event_point)) != 2:
        raise ValueError("event_point must be [lon, lat]")
    return {
        "bbox": normalize_bbox(bbox),  # required
        "collection": collection,
        "start_date": start_date,
        "end_date": end_date,
        "cloud_cover_max": cloud_cover_max,
        "limit": limit,
        "event_date": event_date,
        "event_point": [float(v) for v in event_point] if event_point is not None else None,
        "event_aoi": normalize_bbox(event_aoi),
        "event_timestamp": event_timestamp,
        "event_points": points_param(event_points),
        "as_of": as_of,
    }


class ImageryResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def search(
        self,
        *,
        bbox: Sequence[float],
        collection: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        cloud_cover_max: Optional[float] = None,
        limit: Optional[int] = None,
        event_date: Optional[str] = None,
        event_point: Optional[Sequence[float]] = None,
        event_aoi: Optional[Sequence[float]] = None,
        event_timestamp: Optional[str] = None,
        event_points: Optional[Sequence[Any]] = None,
        as_of: Optional[str] = None,
    ) -> ImageryResponse:
        """Search satellite scenes over an AOI (metered: ``apiImagerySearch`` tokens).

        ``bbox`` is required. Defaults to the ``sentinel-2-l2a`` collection; ``landsat-c2-l2``
        (Landsat 8/9, 30 m), ``sentinel-1-grd``, ``sentinel-1-rtc`` and ``NISAR_L2_GCOV_PROVISIONAL_V1``
        are the others. ``cloud_cover_max`` applies to the optical two (Sentinel-2 and Landsat).
        ``start_date`` / ``end_date`` (``YYYY-MM-DD``, UTC, end inclusive) are the app's imagery
        date range; give both, or neither for the last 7 days. A range longer than the per-search
        limit is trimmed to its latest days, and ``meta.date_range_clamped_from`` gives the range asked for.

        ``event_date`` (``YYYY-MM-DD``, the calendar day where the event is) tags each scene
        pre/post the event (a same-day scene is ``same_day_unknown``); ``meta.event_day_window``
        gives the UTC span and time zones that day was read in. ``event_point`` (``[lon, lat]``) and ``event_aoi``
        (``[min_lon, min_lat, max_lon, max_lat]``) add ``target_relation``, so a scene that
        only clips the bbox is not read as covering the event. ``event_timestamp`` (ISO 8601)
        orders same-day scenes and needs a point or AOI. These are the arguments of the MCP
        ``search_imagery`` tool, whose ``full_records`` hand-off names them.

        ``event_points`` checks several places in one search: up to 10 ``{"id", "lat", "lon"}``
        mappings or ``(lat, lon)`` pairs, each inside ``bbox`` (the id, e.g. a town name, is optional).
        Each scene then carries ``point_coverage`` (per place: ``covers`` and ``local_cloud_cover``,
        Sentinel-2 cloud within ~5 km of the place, None when not measured), and ``meta.points`` gives
        per place the number of covering scenes and the clearest one. Same price per request.

        ``as_of`` (ISO 8601 date-time with a time zone) answers from the scenes the catalogue had
        listed by then: later scenes are left out and the pre/post verdicts, pairs and next look are
        judged at that time. Each scene's ``catalogued_at`` is when the catalogue listed it, None for
        ``sentinel-1-rtc`` and NISAR, whose sources do not state it; ``meta.as_of_note`` has the
        limits and ``meta.as_of_scenes`` the counts. Needs the date range on your plan
        (``PermissionDeniedError`` without it).
        """
        params = _params(
            bbox, collection, start_date, end_date, cloud_cover_max, limit,
            event_date, event_point, event_aoi, event_timestamp, event_points, as_of,
        )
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
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        cloud_cover_max: Optional[float] = None,
        limit: Optional[int] = None,
        event_date: Optional[str] = None,
        event_point: Optional[Sequence[float]] = None,
        event_aoi: Optional[Sequence[float]] = None,
        event_timestamp: Optional[str] = None,
        event_points: Optional[Sequence[Any]] = None,
        as_of: Optional[str] = None,
    ) -> ImageryResponse:
        params = _params(
            bbox, collection, start_date, end_date, cloud_cover_max, limit,
            event_date, event_point, event_aoi, event_timestamp, event_points, as_of,
        )
        data = await self._client._request("GET", _IMAGERY, params=params)
        return ImageryResponse.model_validate(data)
