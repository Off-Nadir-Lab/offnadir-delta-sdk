"""Index-series resource: how a spectral index moved over an area, across the archive.

The retrospective half of monitoring. ``MonitoringResource`` measures what happens *next*;
this measures what already happened, scene by scene, back through the Sentinel-2 catalog.

Two calls on purpose:

* :meth:`IndexSeriesResource.estimate` is **free**. It returns how many scenes match, the real
  date span available, and what measuring them would cost.
* :meth:`IndexSeriesResource.measure` spends — one ``monitoring_scene`` charge per scene actually
  measured. A scene that fails to read is reported in ``skipped`` and is not charged.

Three limits the response states rather than hides, and which any answer built on it has to
carry through:

* the Sentinel-2 archive begins **2015-06-27**. An earlier ``start`` is moved forward and
  ``clamped_to_archive`` says so — those years are genuinely unavailable, not empty;
* at most **24 scenes** are measured per call, so a longer period comes back as a *sample* with
  the remainder listed in ``skipped``;
* ``trend`` compares the **first and last measured scene only**. It is not a fitted rate, so it
  carries no slope and no confidence.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from ..models import IndexSeriesEstimateResponse, IndexSeriesResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_INDEX_SERIES = "/api/v1/index-series"

Ring = Sequence[Sequence[float]]


def _body(
    index: str,
    start: str,
    end: str,
    polygon: Optional[Ring],
    bbox: Optional[Sequence[float]],
    max_scenes: Optional[int],
    max_cloud_cover: Optional[float],
    estimate_only: bool,
) -> dict[str, Any]:
    body: dict[str, Any] = {"index": index, "start": start, "end": end}
    if polygon is not None:
        body["polygon"] = [[float(p[0]), float(p[1])] for p in polygon]
    if bbox is not None:
        body["bbox"] = list(bbox)
    if max_scenes is not None:
        body["max_scenes"] = max_scenes
    if max_cloud_cover is not None:
        body["max_cloud_cover"] = max_cloud_cover
    if estimate_only:
        body["estimate_only"] = True
    return body


class IndexSeriesResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def estimate(
        self,
        index: str,
        start: str,
        end: str,
        *,
        polygon: Optional[Ring] = None,
        bbox: Optional[Sequence[float]] = None,
        max_scenes: Optional[int] = None,
        max_cloud_cover: Optional[float] = None,
    ) -> IndexSeriesEstimateResponse:
        """Free: what the series would cover and cost. Nothing is measured, nothing is charged."""
        data = self._client._request(
            "POST",
            _INDEX_SERIES,
            json=_body(index, start, end, polygon, bbox, max_scenes, max_cloud_cover, True),
        )
        return IndexSeriesEstimateResponse.model_validate(data)

    def measure(
        self,
        index: str,
        start: str,
        end: str,
        *,
        polygon: Optional[Ring] = None,
        bbox: Optional[Sequence[float]] = None,
        max_scenes: Optional[int] = None,
        max_cloud_cover: Optional[float] = None,
    ) -> IndexSeriesResponse:
        """Metered: measure the scenes. Call :meth:`estimate` first if the cost matters."""
        data = self._client._request(
            "POST",
            _INDEX_SERIES,
            json=_body(index, start, end, polygon, bbox, max_scenes, max_cloud_cover, False),
        )
        return IndexSeriesResponse.model_validate(data)


class AsyncIndexSeriesResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def estimate(
        self,
        index: str,
        start: str,
        end: str,
        *,
        polygon: Optional[Ring] = None,
        bbox: Optional[Sequence[float]] = None,
        max_scenes: Optional[int] = None,
        max_cloud_cover: Optional[float] = None,
    ) -> IndexSeriesEstimateResponse:
        data = await self._client._request(
            "POST",
            _INDEX_SERIES,
            json=_body(index, start, end, polygon, bbox, max_scenes, max_cloud_cover, True),
        )
        return IndexSeriesEstimateResponse.model_validate(data)

    async def measure(
        self,
        index: str,
        start: str,
        end: str,
        *,
        polygon: Optional[Ring] = None,
        bbox: Optional[Sequence[float]] = None,
        max_scenes: Optional[int] = None,
        max_cloud_cover: Optional[float] = None,
    ) -> IndexSeriesResponse:
        data = await self._client._request(
            "POST",
            _INDEX_SERIES,
            json=_body(index, start, end, polygon, bbox, max_scenes, max_cloud_cover, False),
        )
        return IndexSeriesResponse.model_validate(data)
