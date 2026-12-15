"""Synchronous and asynchronous API clients."""

from __future__ import annotations

import asyncio
import os
import time
from typing import Any, Mapping, Optional

import httpx

from ._transport import (
    RateLimit,
    build_headers,
    encode_params,
    parse_response,
    retry_delay,
    should_retry,
    wrap_transport_error,
)
from .errors import OffnadirError
from .resources.brief import AsyncBriefResource, BriefResource
from .resources.c_band_radio_interference import (
    AsyncCBandRadioInterferenceResource,
    CBandRadioInterferenceResource,
)
from .resources.collection import AsyncCollectionResource, CollectionResource
from .resources.cyclone_exposures import AsyncCycloneExposuresResource, CycloneExposuresResource
from .resources.developments import AsyncDevelopmentsResource, DevelopmentsResource
from .resources.elevation import AsyncElevationResource, ElevationResource
from .resources.entities import AsyncEntitiesResource, EntitiesResource
from .resources.facility_heat_changes import (
    AsyncFacilityHeatChangesResource,
    FacilityHeatChangesResource,
)
from .resources.imagery import AsyncImageryResource, ImageryResource
from .resources.index_series import AsyncIndexSeriesResource, IndexSeriesResource
from .resources.intelligence import (
    AsyncIntelligenceResource,
    IntelligenceResource,
)
from .resources.monitoring import AsyncMonitoringResource, MonitoringResource
from .resources.nav_warnings import AsyncNavWarningsResource, NavWarningsResource
from .resources.nightlight_anomalies import (
    AsyncNightlightAnomaliesResource,
    NightlightAnomaliesResource,
)
from .resources.notifications import AsyncNotificationsResource, NotificationsResource
from .resources.quake_exposures import AsyncQuakeExposuresResource, QuakeExposuresResource
from .resources.satellite_pass import AsyncSatellitePassResource, SatellitePassResource
from .resources.ships import AsyncShipsResource, ShipsResource
from .resources.signals import AsyncSignalsResource, SignalsResource
from .resources.so2_anomalies import AsyncSo2AnomaliesResource, So2AnomaliesResource
from .resources.standing_orders import (
    AsyncStandingOrdersResource,
    StandingOrdersResource,
)
from .resources.status import AsyncStatusResource, StatusResource
from .resources.terrain import AsyncTerrainResource, TerrainResource
from .resources.thermal_anomalies import AsyncThermalAnomaliesResource, ThermalAnomaliesResource
from .resources.transit_anomalies import AsyncTransitAnomaliesResource, TransitAnomaliesResource
from .resources.usage import AsyncUsageResource, UsageResource
from .resources.verify_card import AsyncVerifyCardResource, VerifyCardResource
from .resources.version import AsyncVersionResource, VersionResource
from .resources.vessels import AsyncVesselsResource, VesselsResource
from .resources.watches import AsyncWatchesResource, WatchesResource
from .resources.weather import AsyncWeatherResource, WeatherResource
from .resources.workspace import AsyncWorkspaceResource, WorkspaceResource

DEFAULT_BASE_URL = "https://offnadir-delta.com"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2
_ENV_KEYS = ("OFFNADIR_DELTA_API_KEY", "OFFNADIR_API_KEY")


def _resolve_api_key(api_key: Optional[str]) -> str:
    if api_key:
        return api_key
    for name in _ENV_KEYS:
        value = os.environ.get(name)
        if value:
            return value
    raise OffnadirError(
        "No API key provided. Pass api_key=... or set the "
        f"{_ENV_KEYS[0]} environment variable."
    )


def _conn_retry_delay(attempt: int) -> float:
    return min(8.0, 0.5 * (2.0**attempt))


class Client:
    """Synchronous client for the Off-Nadir Delta API.

    Example::

        from offnadir_delta import Client

        with Client(api_key="ond_...") as client:
            page = client.signals.list(bbox=[22, 44, 40, 53], recency="24h")
            for signal in page.signals:
                print(signal.title, signal.severity_score)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self._api_key = _resolve_api_key(api_key)
        self._base_url = base_url.rstrip("/")
        self._max_retries = max_retries
        self._owns_http = http_client is None
        self._http = http_client or httpx.Client(timeout=timeout)
        #: Rate-limit headers from the most recent response (``None`` until first call).
        self.last_rate_limit: Optional[RateLimit] = None

        self.signals = SignalsResource(self)
        self.imagery = ImageryResource(self)
        self.weather = WeatherResource(self)
        self.usage = UsageResource(self)
        self.satellite_pass = SatellitePassResource(self)
        self.verify_card = VerifyCardResource(self)
        self.status = StatusResource(self)
        self.brief = BriefResource(self)
        self.intelligence = IntelligenceResource(self)
        self.collection = CollectionResource(self)
        self.developments = DevelopmentsResource(self)
        self.standing_orders = StandingOrdersResource(self)
        self.workspace = WorkspaceResource(self)
        self.version = VersionResource(self)
        self.elevation = ElevationResource(self)
        self.terrain = TerrainResource(self)
        self.monitoring = MonitoringResource(self)
        self.watches = WatchesResource(self)
        self.notifications = NotificationsResource(self)
        self.entities = EntitiesResource(self)
        self.vessels = VesselsResource(self)
        self.nav_warnings = NavWarningsResource(self)
        self.thermal_anomalies = ThermalAnomaliesResource(self)
        self.transit_anomalies = TransitAnomaliesResource(self)
        self.nightlight_anomalies = NightlightAnomaliesResource(self)
        self.so2_anomalies = So2AnomaliesResource(self)
        self.facility_heat_changes = FacilityHeatChangesResource(self)
        self.c_band_radio_interference = CBandRadioInterferenceResource(self)
        self.quake_exposures = QuakeExposuresResource(self)
        self.cyclone_exposures = CycloneExposuresResource(self)
        self.index_series = IndexSeriesResource(self)
        self.ships = ShipsResource(self)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Mapping[str, Any]] = None,
        json: Any = None,
        headers: Optional[Mapping[str, str]] = None,
        retry: bool = True,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        request_headers = build_headers(self._api_key, headers)
        query = encode_params(params)
        attempt = 0
        while True:
            try:
                response = self._http.request(
                    method, url, params=query, json=json, headers=request_headers
                )
            except httpx.HTTPError as exc:
                if retry and attempt < self._max_retries:
                    time.sleep(_conn_retry_delay(attempt))
                    attempt += 1
                    continue
                raise wrap_transport_error(exc) from exc

            self.last_rate_limit = RateLimit.from_headers(response.headers)
            if (
                retry
                and not response.is_success
                and should_retry(response.status_code, attempt, self._max_retries, response)
            ):
                time.sleep(retry_delay(response, attempt))
                attempt += 1
                continue
            return parse_response(response)

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> "Client":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class AsyncClient:
    """Asynchronous client for the Off-Nadir Delta API.

    Example::

        import asyncio
        from offnadir_delta import AsyncClient

        async def main():
            async with AsyncClient(api_key="ond_...") as client:
                page = await client.signals.list(bbox=[22, 44, 40, 53], recency="24h")
                print(len(page.signals))

        asyncio.run(main())
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._api_key = _resolve_api_key(api_key)
        self._base_url = base_url.rstrip("/")
        self._max_retries = max_retries
        self._owns_http = http_client is None
        self._http = http_client or httpx.AsyncClient(timeout=timeout)
        self.last_rate_limit: Optional[RateLimit] = None

        self.signals = AsyncSignalsResource(self)
        self.imagery = AsyncImageryResource(self)
        self.weather = AsyncWeatherResource(self)
        self.usage = AsyncUsageResource(self)
        self.satellite_pass = AsyncSatellitePassResource(self)
        self.verify_card = AsyncVerifyCardResource(self)
        self.status = AsyncStatusResource(self)
        self.brief = AsyncBriefResource(self)
        self.intelligence = AsyncIntelligenceResource(self)
        self.collection = AsyncCollectionResource(self)
        self.developments = AsyncDevelopmentsResource(self)
        self.standing_orders = AsyncStandingOrdersResource(self)
        self.workspace = AsyncWorkspaceResource(self)
        self.version = AsyncVersionResource(self)
        self.elevation = AsyncElevationResource(self)
        self.terrain = AsyncTerrainResource(self)
        self.monitoring = AsyncMonitoringResource(self)
        self.watches = AsyncWatchesResource(self)
        self.notifications = AsyncNotificationsResource(self)
        self.entities = AsyncEntitiesResource(self)
        self.vessels = AsyncVesselsResource(self)
        self.nav_warnings = AsyncNavWarningsResource(self)
        self.thermal_anomalies = AsyncThermalAnomaliesResource(self)
        self.transit_anomalies = AsyncTransitAnomaliesResource(self)
        self.nightlight_anomalies = AsyncNightlightAnomaliesResource(self)
        self.so2_anomalies = AsyncSo2AnomaliesResource(self)
        self.facility_heat_changes = AsyncFacilityHeatChangesResource(self)
        self.c_band_radio_interference = AsyncCBandRadioInterferenceResource(self)
        self.quake_exposures = AsyncQuakeExposuresResource(self)
        self.cyclone_exposures = AsyncCycloneExposuresResource(self)
        self.index_series = AsyncIndexSeriesResource(self)
        self.ships = AsyncShipsResource(self)

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Mapping[str, Any]] = None,
        json: Any = None,
        headers: Optional[Mapping[str, str]] = None,
        retry: bool = True,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        request_headers = build_headers(self._api_key, headers)
        query = encode_params(params)
        attempt = 0
        while True:
            try:
                response = await self._http.request(
                    method, url, params=query, json=json, headers=request_headers
                )
            except httpx.HTTPError as exc:
                if retry and attempt < self._max_retries:
                    await asyncio.sleep(_conn_retry_delay(attempt))
                    attempt += 1
                    continue
                raise wrap_transport_error(exc) from exc

            self.last_rate_limit = RateLimit.from_headers(response.headers)
            if (
                retry
                and not response.is_success
                and should_retry(response.status_code, attempt, self._max_retries, response)
            ):
                await asyncio.sleep(retry_delay(response, attempt))
                attempt += 1
                continue
            return parse_response(response)

    async def close(self) -> None:
        if self._owns_http:
            await self._http.aclose()

    async def __aenter__(self) -> "AsyncClient":
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()
