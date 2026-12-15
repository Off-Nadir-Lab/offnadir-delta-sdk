"""Terrain resource: analysis derived from the DEM. Free, unmetered.

Two computations, both from a single Copernicus DEM GLO-30 read:

* :meth:`TerrainResource.sar_geometry` — the share of an area lost to SAR **layover** and
  **shadow** for a given incidence angle and look direction, plus the mean local incidence
  angle. This is the arithmetic behind whether radar can actually use that ground.
* :meth:`TerrainResource.profile` — the ground along a line between two points, with a
  **line-of-sight** verdict that includes Earth curvature.

Both results carry the sample spacing they were computed at, and that matters: a coarser
grid reads flatter, and therefore *more observable*, than the ground is.

``incidence_deg`` and ``look_azimuth_deg`` are required rather than defaulted. The answer
changes with both — measured on one volcanic flank, layover was 2.6% looking west against
0.7% looking east at the same 35° — so a default would silently pick a geometry and present
it as the one asked about.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from ..models import TerrainResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_TERRAIN = "/api/v1/terrain"


def _sar_params(
    bbox: Sequence[float], incidence_deg: float, look_azimuth_deg: float
) -> dict[str, Any]:
    return {
        "operation": "sar_geometry",
        "bbox": ",".join(str(v) for v in bbox),
        "incidence_deg": incidence_deg,
        "look_azimuth_deg": look_azimuth_deg,
    }


def _profile_params(
    lat: float,
    lon: float,
    to_lat: float,
    to_lon: float,
    observer_height_m: Optional[float],
) -> dict[str, Any]:
    params: dict[str, Any] = {
        "operation": "profile",
        "lat": lat,
        "lon": lon,
        "to_lat": to_lat,
        "to_lon": to_lon,
    }
    if observer_height_m is not None:
        params["observer_height_m"] = observer_height_m
    return params


class TerrainResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def sar_geometry(
        self, bbox: Sequence[float], *, incidence_deg: float, look_azimuth_deg: float
    ) -> TerrainResponse:
        """Layover, shadow and foreshortening over ``[lon_min, lat_min, lon_max, lat_max]``.

        ``look_azimuth_deg`` is the compass bearing the sensor looks along the ground range —
        a right-looking descending pass looks roughly west (270).
        """
        data = self._client._request(
            "GET", _TERRAIN, params=_sar_params(bbox, incidence_deg, look_azimuth_deg)
        )
        return TerrainResponse.model_validate(data)

    def profile(
        self,
        from_lat: float,
        from_lon: float,
        to_lat: float,
        to_lon: float,
        *,
        observer_height_m: Optional[float] = None,
    ) -> TerrainResponse:
        """Ground along the line, and whether the two ends can see each other."""
        data = self._client._request(
            "GET",
            _TERRAIN,
            params=_profile_params(from_lat, from_lon, to_lat, to_lon, observer_height_m),
        )
        return TerrainResponse.model_validate(data)


class AsyncTerrainResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def sar_geometry(
        self, bbox: Sequence[float], *, incidence_deg: float, look_azimuth_deg: float
    ) -> TerrainResponse:
        data = await self._client._request(
            "GET", _TERRAIN, params=_sar_params(bbox, incidence_deg, look_azimuth_deg)
        )
        return TerrainResponse.model_validate(data)

    async def profile(
        self,
        from_lat: float,
        from_lon: float,
        to_lat: float,
        to_lon: float,
        *,
        observer_height_m: Optional[float] = None,
    ) -> TerrainResponse:
        data = await self._client._request(
            "GET",
            _TERRAIN,
            params=_profile_params(from_lat, from_lon, to_lat, to_lon, observer_height_m),
        )
        return TerrainResponse.model_validate(data)
