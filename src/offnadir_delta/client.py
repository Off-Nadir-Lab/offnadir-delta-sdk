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
from .resources.imagery import AsyncImageryResource, ImageryResource
from .resources.intelligence import (
    AsyncIntelligenceResource,
    IntelligenceResource,
)
from .resources.signals import AsyncSignalsResource, SignalsResource
from .resources.usage import AsyncUsageResource, UsageResource
from .resources.weather import AsyncWeatherResource, WeatherResource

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
            page = client.signals.list(bbox=[22, 44, 40, 53], days=7)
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
        self.brief = BriefResource(self)
        self.intelligence = IntelligenceResource(self)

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
                and should_retry(response.status_code, attempt, self._max_retries)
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
                page = await client.signals.list(bbox=[22, 44, 40, 53], days=7)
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
        self.brief = AsyncBriefResource(self)
        self.intelligence = AsyncIntelligenceResource(self)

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
                and should_retry(response.status_code, attempt, self._max_retries)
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
