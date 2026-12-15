"""Monitoring resource: Delta Monitor — places under continuous satellite measurement.

Fix a place and a quantity, and every new acquisition over it is measured automatically.
Free to create and free to read; metered only per scene actually measured, so a check that
finds no new acquisition costs nothing.

Reading the series (:meth:`MonitoringResource.get`) is plan-gated like an export — a plan
without it gets a 403, which is a different answer from "no data".
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from ..models import MonitoredArea, MonitoredAreaResponse, MonitoredAreasResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_MONITORING = "/api/v1/monitoring"


def _create_body(
    bbox: Sequence[float],
    metric: str,
    name: Optional[str],
    start_date: Optional[str],
    satellite: Optional[str],
) -> dict[str, Any]:
    body: dict[str, Any] = {"bbox": list(bbox), "metric": metric}
    if name is not None:
        body["name"] = name
    if start_date is not None:
        body["start_date"] = start_date
    if satellite is not None:
        body["satellite"] = satellite
    return body


class MonitoringResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(self) -> MonitoredAreasResponse:
        """Every area under measurement on this key, with its latest value and coverage."""
        return MonitoredAreasResponse.model_validate(self._client._request("GET", _MONITORING))

    def create(
        self,
        bbox: Sequence[float],
        metric: str,
        *,
        name: Optional[str] = None,
        start_date: Optional[str] = None,
        satellite: Optional[str] = None,
    ) -> MonitoredAreaResponse:
        """Put an area under continuous measurement.

        ``start_date`` may reach back into the archive; the server clamps it to what the
        collection actually holds rather than accepting a date with no imagery behind it.
        Omitted, the history starts 3 months back (as in the app); the first check measures
        every scene since then, so pass a later date to keep that first charge small.

        ``satellite`` picks the sensor the way the app's monitoring form does (satellite ×
        metric) — e.g. ship detection on ``NISAR_L2_GCOV_PROVISIONAL_V1`` instead of
        Sentinel-1. Omitted, the metric's first sensor is used.
        """
        data = self._client._request(
            "POST", _MONITORING, json=_create_body(bbox, metric, name, start_date, satellite)
        )
        return MonitoredAreaResponse.model_validate(data)

    def get(self, area_id: str) -> MonitoredArea:
        """The full measurement time series for one area, each point traceable to its scene."""
        data = self._client._request("GET", f"{_MONITORING}/{area_id}")
        return MonitoredArea.model_validate(data.get("area", data))

    def __call__(self) -> MonitoredAreasResponse:
        """Alias so ``client.monitoring()`` works as well as ``client.monitoring.list()``."""
        return self.list()


class AsyncMonitoringResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(self) -> MonitoredAreasResponse:
        data = await self._client._request("GET", _MONITORING)
        return MonitoredAreasResponse.model_validate(data)

    async def create(
        self,
        bbox: Sequence[float],
        metric: str,
        *,
        name: Optional[str] = None,
        start_date: Optional[str] = None,
        satellite: Optional[str] = None,
    ) -> MonitoredAreaResponse:
        data = await self._client._request(
            "POST", _MONITORING, json=_create_body(bbox, metric, name, start_date, satellite)
        )
        return MonitoredAreaResponse.model_validate(data)

    async def get(self, area_id: str) -> MonitoredArea:
        data = await self._client._request("GET", f"{_MONITORING}/{area_id}")
        return MonitoredArea.model_validate(data.get("area", data))

    async def __call__(self) -> MonitoredAreasResponse:
        return await self.list()
