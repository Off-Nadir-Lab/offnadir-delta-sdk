"""Ships resource: CFAR vessel detection in one Sentinel-1 or NISAR scene.

Radar sees through cloud and at night, so a count works where optical would return nothing.
The usual sequence is :meth:`~offnadir_delta.resources.imagery.ImageryResource.search` over the
area, pick a scene, then :meth:`ShipsResource.detect` with its ``collection`` and ``item_id``.

**Read ``caveats`` before quoting ``count``.** The number alone is not the answer; what the land
mask did and how much of the requested area the scene actually covers decide what it means. The
field is a list of plain sentences, populated when:

* the land mask was unavailable — shoreline structures may be counted as vessels;
* a coastal buffer was applied — the default excludes vessels alongside a quay;
* the scene covers only part of the requested area — such a count must not be compared with a
  full-coverage one as though the difference were vessels;
* almost none of the area is sea after masking, or the product is not fully calibrated.

One call searches at most 7,000 km²: the area of ``bbox``, or of the rectangle around ``geometry``.
A whole scene is larger than that. A larger area is refused before any tokens are charged.

This measures one scene at one time. To track a berth over time, create a monitored area with
metric ``ships`` instead.

A NISAR L-band scene is converted server-side the first time it is used, which adds tokens and
needs the plan's NISAR access (the same rule as the app).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Mapping, Optional, Sequence

from ..models import ShipDetectionResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_SHIPS = "/api/v1/ships"


def _body(
    collection: str,
    item_id: str,
    bbox: Optional[Sequence[float]],
    geometry: Optional[Mapping[str, Any]],
    algorithm_version: Optional[str],
) -> dict[str, Any]:
    body: dict[str, Any] = {"collection": collection, "item_id": item_id}
    if bbox is not None:
        body["bbox"] = list(bbox)
    if geometry is not None:
        body["geometry"] = dict(geometry)
    if algorithm_version is not None:
        body["algorithm_version"] = algorithm_version
    return body


class ShipsResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def detect(
        self,
        collection: str,
        item_id: str,
        *,
        bbox: Optional[Sequence[float]] = None,
        geometry: Optional[Mapping[str, Any]] = None,
        algorithm_version: Optional[str] = None,
    ) -> ShipDetectionResponse:
        """Count vessel-like targets in one scene, over at most 7,000 km². Metered; a refused request is not charged."""
        data = self._client._request(
            "POST", _SHIPS, json=_body(collection, item_id, bbox, geometry, algorithm_version)
        )
        return ShipDetectionResponse.model_validate(data)

    def __call__(
        self,
        collection: str,
        item_id: str,
        *,
        bbox: Optional[Sequence[float]] = None,
        geometry: Optional[Mapping[str, Any]] = None,
        algorithm_version: Optional[str] = None,
    ) -> ShipDetectionResponse:
        """Alias so ``client.ships(...)`` works as well as ``client.ships.detect(...)``."""
        return self.detect(
            collection,
            item_id,
            bbox=bbox,
            geometry=geometry,
            algorithm_version=algorithm_version,
        )


class AsyncShipsResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def detect(
        self,
        collection: str,
        item_id: str,
        *,
        bbox: Optional[Sequence[float]] = None,
        geometry: Optional[Mapping[str, Any]] = None,
        algorithm_version: Optional[str] = None,
    ) -> ShipDetectionResponse:
        data = await self._client._request(
            "POST", _SHIPS, json=_body(collection, item_id, bbox, geometry, algorithm_version)
        )
        return ShipDetectionResponse.model_validate(data)

    async def __call__(
        self,
        collection: str,
        item_id: str,
        *,
        bbox: Optional[Sequence[float]] = None,
        geometry: Optional[Mapping[str, Any]] = None,
        algorithm_version: Optional[str] = None,
    ) -> ShipDetectionResponse:
        return await self.detect(
            collection,
            item_id,
            bbox=bbox,
            geometry=geometry,
            algorithm_version=algorithm_version,
        )
