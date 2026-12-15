"""Thermal anomalies resource: heat sources measured by satellite.

A thermal anomaly is a **measurement, not a report**: a heat source (VIIRS active-fire data
from NASA FIRMS — NOAA-20, NOAA-21 and Suomi NPP) far above the strongest detection at the
same spot in the weeks before. Two kinds are returned (``kind``): ``"facility"`` — near a
registered facility such as a refinery, power plant, port, base, dam or bridge; and
``"night_source"`` — a strong, isolated night-time source with no registered facility nearby
(``facility`` and ``distance_m`` are ``None``; this kind does not rule out vegetation fires).
``meta["definition"]`` carries the thresholds in use.

Each record states what was measured (strength, time, satellite, distance to the facility,
the earlier level) and never a cause: a detection does not distinguish an attack, an accident,
flaring or a nearby vegetation fire, and the heat source may be outside the facility.

Every record is also an event — ``event_id`` is the same id
``signals.list(categories=["thermal_anomaly"])`` returns (where the signal carries
``measured=True``), so the event methods work on it. ``linked_events`` lists reported events
tied to the same facility by name around the detection; it needs a plan with event relations
(otherwise ``None``, and ``meta["notes"]`` says so). ``severity`` is inherited from linked
reporting and is empty when there is none.

Costs the same as a page of signals, and the same plan window applies.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Iterator, Optional, Sequence

from .._transport import normalize_bbox
from ..models import ThermalAnomaliesResponse, ThermalAnomaly

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_PATH = "/api/v1/thermal-anomalies"


def _params(
    bbox: Optional[Sequence[float]],
    start_date: Optional[str],
    end_date: Optional[str],
    limit: Optional[int],
    cursor: Optional[str],
) -> dict[str, Any]:
    return {
        "bbox": normalize_bbox(bbox),
        "start_date": start_date,
        "end_date": end_date,
        "limit": limit,
        "cursor": cursor,
    }


class ThermalAnomaliesResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> ThermalAnomaliesResponse:
        """One page of thermal anomalies, newest detection first.

        - ``bbox``: ``[min_lon, min_lat, max_lon, max_lat]``; omit for the whole world.
        - ``start_date`` / ``end_date``: ``YYYY-MM-DD`` (UTC, inclusive). Give both, or neither
          for the last 7 days up to the latest day your plan can read.
        - ``limit``: 1-100 (default 50). Follow ``meta["next_cursor"]`` for the next page, or
          use :meth:`iterate`.
        """
        data = self._client._request(
            "GET", _PATH, params=_params(bbox, start_date, end_date, limit, cursor)
        )
        return ThermalAnomaliesResponse.model_validate(data)

    def iterate(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Iterator[ThermalAnomaly]:
        """Every thermal anomaly in the window, following the cursor. Each page is charged."""
        cursor: Optional[str] = None
        while True:
            page = self.list(
                bbox=bbox, start_date=start_date, end_date=end_date, limit=limit, cursor=cursor
            )
            yield from page.thermal_anomalies or []
            cursor = (page.meta or {}).get("next_cursor")
            if not cursor:
                return


class AsyncThermalAnomaliesResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> ThermalAnomaliesResponse:
        data = await self._client._request(
            "GET", _PATH, params=_params(bbox, start_date, end_date, limit, cursor)
        )
        return ThermalAnomaliesResponse.model_validate(data)

    async def iterate(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> AsyncIterator[ThermalAnomaly]:
        cursor: Optional[str] = None
        while True:
            page = await self.list(
                bbox=bbox, start_date=start_date, end_date=end_date, limit=limit, cursor=cursor
            )
            for row in page.thermal_anomalies or []:
                yield row
            cursor = (page.meta or {}).get("next_cursor")
            if not cursor:
                return
