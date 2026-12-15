"""Elevation resource: terrain height from the Copernicus DEM GLO-30. Free, unmetered.

``GET /api/v1/elevation`` answers a point or a bounding box; ``POST`` carries a polygon
ring, which does not fit in a query string. All three are free — a deterministic read of a
public dataset with no model in the loop.

Three properties of the answer that callers have to respect, and which the typed models
keep visible rather than flattening away:

* it is a **surface** model (``surface_type == "dsm"``) — buildings and tree canopy are in
  the height, so it is not bare ground;
* ``downsampled=True`` means a large box was read below native posting, so ``min_m`` and
  ``max_m`` are smoothed inward and the true relief is **at least** ``relief_m``;
* ``covered=False`` or ``tiles_missing > 0`` means part of the target is open water where
  the model has no data. That is absence, never 0 m.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from ..models import ElevationResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_ELEVATION = "/api/v1/elevation"

Ring = Sequence[Sequence[float]]


def _get_params(
    lat: Optional[float], lon: Optional[float], bbox: Optional[Sequence[float]]
) -> dict[str, Any]:
    params: dict[str, Any] = {}
    if lat is not None:
        params["lat"] = lat
    if lon is not None:
        params["lon"] = lon
    if bbox is not None:
        params["bbox"] = ",".join(str(v) for v in bbox)
    return params


def _polygon_body(polygon: Ring) -> dict[str, Any]:
    return {"polygon": [[float(p[0]), float(p[1])] for p in polygon]}


class ElevationResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(
        self,
        *,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        bbox: Optional[Sequence[float]] = None,
    ) -> ElevationResponse:
        """Height at one point (``lat`` + ``lon``) or over an area (``bbox``).

        ``bbox`` is ``[lon_min, lat_min, lon_max, lat_max]`` and returns the distribution:
        min, max, mean, median, p10, p90 and ``relief_m`` (= max − min), the number that
        actually governs SAR layover and shadow severity.
        """
        data = self._client._request("GET", _ELEVATION, params=_get_params(lat, lon, bbox))
        return ElevationResponse.model_validate(data)

    def point(self, lat: float, lon: float) -> ElevationResponse:
        """Height at one coordinate."""
        return self.get(lat=lat, lon=lon)

    def area(self, bbox: Sequence[float]) -> ElevationResponse:
        """Height distribution over ``[lon_min, lat_min, lon_max, lat_max]``."""
        return self.get(bbox=bbox)

    def polygon(self, polygon: Ring) -> ElevationResponse:
        """Height distribution **inside** a WGS84 ring ``[[lon, lat], …]``.

        Statistics are computed over the samples within the ring, not its bounding box —
        the response says which, in ``elevation.measured_over``.
        """
        data = self._client._request("POST", _ELEVATION, json=_polygon_body(polygon))
        return ElevationResponse.model_validate(data)

    def __call__(
        self,
        *,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        bbox: Optional[Sequence[float]] = None,
    ) -> ElevationResponse:
        """Alias so ``client.elevation(lat=…, lon=…)`` works as well as ``.get()``."""
        return self.get(lat=lat, lon=lon, bbox=bbox)


class AsyncElevationResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(
        self,
        *,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        bbox: Optional[Sequence[float]] = None,
    ) -> ElevationResponse:
        data = await self._client._request("GET", _ELEVATION, params=_get_params(lat, lon, bbox))
        return ElevationResponse.model_validate(data)

    async def point(self, lat: float, lon: float) -> ElevationResponse:
        return await self.get(lat=lat, lon=lon)

    async def area(self, bbox: Sequence[float]) -> ElevationResponse:
        return await self.get(bbox=bbox)

    async def polygon(self, polygon: Ring) -> ElevationResponse:
        data = await self._client._request("POST", _ELEVATION, json=_polygon_body(polygon))
        return ElevationResponse.model_validate(data)

    async def __call__(
        self,
        *,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        bbox: Optional[Sequence[float]] = None,
    ) -> ElevationResponse:
        return await self.get(lat=lat, lon=lon, bbox=bbox)
