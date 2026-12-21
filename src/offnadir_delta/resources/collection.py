"""Collection resource: what to image, with what sensor class, and when it can be seen.

This is the collection manager's half of the product — the deterministic imagery plan for
one event, the ranked priority list, the exhaustive per-sensor observability survey, and
satellite pass prediction. All four were reachable over REST and MCP well before the SDK
exposed them, so an SDK user could see events but never act on them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from .._transport import PASS_POINT_CONDITIONS, normalize_bbox, points_param
from ..models import (
    ImageryPlanResponse,
    ObservabilityResponse,
    PassesResponse,
    PriorityResponse,
)

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_PLAN = "/api/v1/collection/plan"
_PRIORITY = "/api/v1/collection/priority"
_OBSERVABILITY = "/api/v1/collection/observability"
_PASSES = "/api/v1/passes"


def _csv(value: Optional[Sequence[str]]) -> Optional[str]:
    """Comma-join a list parameter; ``None`` stays ``None`` so it is dropped."""
    if value is None:
        return None
    return ",".join(value) if not isinstance(value, str) else value


def _plan_params(
    event_id: str,
    analysis_goal: str,
    event_date: Optional[str],
    required_detail: Optional[str],
    event_timestamp: Optional[str] = None,
    as_of: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "event_id": event_id,
        "analysis_goal": analysis_goal,
        "event_date": event_date,
        "event_timestamp": event_timestamp,
        "as_of": as_of,
        "required_detail": required_detail,
    }


def _rank_params(
    bbox: Optional[Sequence[float]],
    start_date: Optional[str],
    end_date: Optional[str],
    categories: Optional[Sequence[str]],
    min_geoint_level: Optional[int],
    top_n: Optional[int],
    first_reported_since: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "bbox": normalize_bbox(bbox) if bbox is not None else None,
        "first_reported_since": first_reported_since,
        "start_date": start_date,
        "end_date": end_date,
        "categories": _csv(categories),
        "min_geoint_level": min_geoint_level,
        "top_n": top_n,
    }


def _survey_params(
    sensor: Optional[str],
    bbox: Optional[Sequence[float]],
    start_date: Optional[str],
    end_date: Optional[str],
    categories: Optional[Sequence[str]],
    min_geoint_level: Optional[int],
    top_n: Optional[int],
) -> dict[str, Any]:
    params = _rank_params(bbox, start_date, end_date, categories, min_geoint_level, top_n)
    params["sensor"] = sensor
    return params


def _passes_params(
    lat: Optional[float],
    lon: Optional[float],
    bbox: Optional[Sequence[float]],
    start_date: Optional[str],
    end_date: Optional[str],
    satellites: Optional[Sequence[str]],
    max_passes: Optional[int],
    as_of: Optional[str] = None,
    points: Optional[Sequence[Any]] = None,
) -> dict[str, Any]:
    return {
        "lat": lat,
        "lon": lon,
        "bbox": normalize_bbox(bbox) if bbox is not None else None,
        "start_date": start_date,
        "end_date": end_date,
        "satellites": _csv(satellites),
        "max_passes": max_passes,
        "as_of": as_of,
        "points": points_param(points, PASS_POINT_CONDITIONS),
    }


class CollectionResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def plan(
        self,
        *,
        event_id: str,
        analysis_goal: str,
        event_date: Optional[str] = None,
        required_detail: Optional[str] = None,
        event_timestamp: Optional[str] = None,
        as_of: Optional[str] = None,
    ) -> ImageryPlanResponse:
        """The deterministic SAR+optical plan for ONE event (metered).

        ``analysis_goal`` is ``damage_assessment``, ``flood_mapping``,
        ``wildfire_assessment``, or at sea ``vessel_presence`` (ships present, at
        anchor, detained or on fire), ``maritime_search`` (a search for missing people
        or boats) or ``oil_spill``. Each collection is searched exactly once against the
        event footprint, so the all-weather look cannot be missed and no search is
        issued twice. Identical arguments return an identical plan.

        ``required_detail`` (optional) says how fine the answer must be:
        ``individual_structures`` (each building or vehicle — commercial VHR is then
        recommended) or ``area_extent`` (the event's extent — the open catalogue covers
        it). When set, it decides ``vhr_recommendation`` instead of the event record.

        ``event_timestamp`` (optional, ISO 8601) is the event's time when you know it:
        scenes from the event day are then before or after by time instead of
        ``same_day_unknown``. It is enough on its own; ``event_date`` may be omitted.
        A value without a zone (``2026-12-06T04:00:00``) is read as UTC. A value without a
        time of day, or one more than 24 hours outside ``event_date`` at the event location
        (the local calendar day there), is refused with 400 before any charge; a time within
        24 hours of that day is accepted, because the UTC day and the local day differ.

        ``as_of`` (optional, ISO 8601 date-time with a time zone) plans from the scenes the
        catalogue had listed by then; the event itself is today's record. Counts are in each step's
        ``as_of_scenes``. Needs the date range on your plan, as in ``imagery.search(as_of=...)``.
        """
        params = _plan_params(
            event_id, analysis_goal, event_date, required_detail, event_timestamp, as_of
        )
        data = self._client._request("GET", _PLAN, params=params)
        return ImageryPlanResponse.model_validate(data)

    def priority(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        min_geoint_level: Optional[int] = None,
        top_n: Optional[int] = None,
        first_reported_since: Optional[str] = None,
    ) -> PriorityResponse:
        """Where observation is most worthwhile, and what satellite class it needs (metered).

        The date window selects by last report, so older events still being covered appear in it.
        ``first_reported_since`` (ISO 8601 with offset) keeps only events first reported at or after
        that time; without ``start_date`` the window then starts on that day.
        """
        params = _rank_params(
            bbox, start_date, end_date, categories, min_geoint_level, top_n, first_reported_since
        )
        data = self._client._request("GET", _PRIORITY, params=params)
        return PriorityResponse.model_validate(data)

    def observability(
        self,
        *,
        sensor: Optional[str] = None,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        min_geoint_level: Optional[int] = None,
        top_n: Optional[int] = None,
    ) -> ObservabilityResponse:
        """Exhaustive survey of which events ``sensor`` can actually resolve (metered)."""
        params = _survey_params(
            sensor, bbox, start_date, end_date, categories, min_geoint_level, top_n
        )
        data = self._client._request("GET", _OBSERVABILITY, params=params)
        return ObservabilityResponse.model_validate(data)

    def passes(
        self,
        *,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        satellites: Optional[Sequence[str]] = None,
        max_passes: Optional[int] = None,
        as_of: Optional[str] = None,
        points: Optional[Sequence[Any]] = None,
    ) -> PassesResponse:
        """When a place can next be imaged, and by which satellite (metered).

        Results separate free systematic acquisitions from taskable commercial access
        windows. A pass is a geometric viewing OPPORTUNITY, not a scheduled acquisition.
        Requested ``satellites`` that are not covered come back in ``meta["not_covered"]``
        (their absence is not "no pass"); if none is covered the call raises a 400 and is not
        charged.

        Omit ``start_date`` to start now (not midnight UTC); omit ``end_date`` for 48 hours
        after the start. The window is capped to a 7-day horizon.

        From the Starter plan each pass also carries ``ordering`` (can the operator still take an
        order for it, in which tier, at what published price multiplier), ``effective_gsd`` and
        ``cloud_forecast``, and ``ordering_layer["today_events"]`` lists today's events near the
        target. On Free those are None and ``ordering_layer["plan_lock"]`` names the plan.

        ``as_of``: recompute the answer as it stood at this ISO 8601 date-time (with a time
        zone, e.g. ``"2026-11-19T09:00:00Z"``), at most 7 days back — "next", the passes that
        had already ended and each order cut-off are judged at ``as_of``. Needs the date range on
        your plan (Starter and the 3-day pass, the same right as ``signals.query(as_of=...)``).
        The orbital elements are today's and no cloud forecast is given; ``meta["as_of_note"]``
        says what is and is not replayed.

        ``points``: up to 10 points in one call, instead of ``lat``/``lon``/``bbox`` and
        ``max_passes`` — each a ``{"id": ..., "lat": ..., "lon": ...}`` mapping (``id`` optional,
        e.g. your order number) or a ``(lat, lon)`` pair. The response then carries ``points``
        (one dict per point with ``first_passes``: the first opportunity of each family there)
        instead of ``passes``. Billed per point, the same as one call per point.

        A point mapping can also carry conditions: ``deadline`` (a ``datetime`` with a time zone or
        an ISO 8601 string), ``deadline_type`` (``"collection"``, the default, or ``"delivery"``),
        ``incidence_min`` / ``incidence_max``, ``sun_elevation_min`` (optical only) and
        ``satellites`` (families for that point). It then also has ``matches``: the three soonest
        passes that meet them and can still be ordered, ``total``, and ``omitted`` (the others,
        counted by reason). For a delivery deadline, ``delivery["status"]`` on a match is
        ``"unknown"`` when the operator publishes no delivery time. Set ``end_date`` when the
        deadline is more than 48 hours away (``deadline_beyond_window`` says when it was not covered).
        """
        params = _passes_params(lat, lon, bbox, start_date, end_date, satellites, max_passes, as_of, points)
        return PassesResponse.model_validate(self._client._request("GET", _PASSES, params=params))


class AsyncCollectionResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def plan(
        self,
        *,
        event_id: str,
        analysis_goal: str,
        event_date: Optional[str] = None,
        required_detail: Optional[str] = None,
        event_timestamp: Optional[str] = None,
        as_of: Optional[str] = None,
    ) -> ImageryPlanResponse:
        params = _plan_params(
            event_id, analysis_goal, event_date, required_detail, event_timestamp, as_of
        )
        data = await self._client._request("GET", _PLAN, params=params)
        return ImageryPlanResponse.model_validate(data)

    async def priority(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        min_geoint_level: Optional[int] = None,
        top_n: Optional[int] = None,
        first_reported_since: Optional[str] = None,
    ) -> PriorityResponse:
        params = _rank_params(
            bbox, start_date, end_date, categories, min_geoint_level, top_n, first_reported_since
        )
        data = await self._client._request("GET", _PRIORITY, params=params)
        return PriorityResponse.model_validate(data)

    async def observability(
        self,
        *,
        sensor: Optional[str] = None,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        min_geoint_level: Optional[int] = None,
        top_n: Optional[int] = None,
    ) -> ObservabilityResponse:
        params = _survey_params(
            sensor, bbox, start_date, end_date, categories, min_geoint_level, top_n
        )
        data = await self._client._request("GET", _OBSERVABILITY, params=params)
        return ObservabilityResponse.model_validate(data)

    async def passes(
        self,
        *,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        satellites: Optional[Sequence[str]] = None,
        max_passes: Optional[int] = None,
        as_of: Optional[str] = None,
        points: Optional[Sequence[Any]] = None,
    ) -> PassesResponse:
        params = _passes_params(lat, lon, bbox, start_date, end_date, satellites, max_passes, as_of, points)
        data = await self._client._request("GET", _PASSES, params=params)
        return PassesResponse.model_validate(data)
