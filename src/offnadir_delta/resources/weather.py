"""Weather resource: optical-observability outlook for a point.

Cloud cover is what gates a Sentinel-2 optical pass; this returns a per-day
outlook (overpass-window cloud, best clear hour, precipitation, visibility, and a
verdict) so you can decide optical vs SAR collection. Weather data by
Open-Meteo.com (CC BY 4.0) — the response carries the required ``attribution``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from ..models import WeatherResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_WEATHER = "/api/v1/weather"


def _params(
    lat: float,
    lon: float,
    start_date: Optional[str],
    end_date: Optional[str],
) -> dict[str, Any]:
    return {
        "lat": lat,  # required
        "lon": lon,  # required
        "start_date": start_date,
        "end_date": end_date,
    }


class WeatherResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def observability(
        self,
        *,
        lat: float,
        lon: float,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> WeatherResponse:
        """Optical-observability weather outlook for a point (metered: ``apiWeatherQuery`` tokens).

        ``lat``/``lon`` are required. Defaults to today .. today+7 (window capped
        ~16 days). Requires a deployment configured with a commercial Open-Meteo
        licence (raises otherwise).
        """
        params = _params(lat, lon, start_date, end_date)
        data = self._client._request("GET", _WEATHER, params=params)
        return WeatherResponse.model_validate(data)


class AsyncWeatherResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def observability(
        self,
        *,
        lat: float,
        lon: float,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> WeatherResponse:
        params = _params(lat, lon, start_date, end_date)
        data = await self._client._request("GET", _WEATHER, params=params)
        return WeatherResponse.model_validate(data)
