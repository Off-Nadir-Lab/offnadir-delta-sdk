"""Version resource: unauthenticated build/contract probe.

``GET /api/v1/version`` needs no API key and charges nothing — it exists so an operator
can confirm WHICH build is live, and so a client that caches a tool roster can detect
contract drift by comparing the three fingerprints. That is why this module also offers
a module-level :func:`probe` that works without constructing a ``Client`` at all.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx

from .._transport import parse_response
from ..models import ServerVersion

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_VERSION = "/api/v1/version"
DEFAULT_BASE_URL = "https://offnadir-delta.com"


def probe(base_url: str = DEFAULT_BASE_URL, *, timeout: float = 10.0) -> ServerVersion:
    """Fetch the live build identity WITHOUT an API key.

    Deliberately standalone: checking which build is deployed must not require a
    credential, so this is usable before (or entirely without) client construction::

        from offnadir_delta.resources.version import probe
        print(probe().version)
    """
    with httpx.Client(timeout=timeout) as http:
        response = http.get(f"{base_url.rstrip('/')}{_VERSION}")
    return ServerVersion.model_validate(parse_response(response))


class VersionResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(self) -> ServerVersion:
        """Server version and contract fingerprints (free, no key required)."""
        return ServerVersion.model_validate(self._client._request("GET", _VERSION))

    def __call__(self) -> ServerVersion:
        return self.get()


class AsyncVersionResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(self) -> ServerVersion:
        return ServerVersion.model_validate(await self._client._request("GET", _VERSION))

    async def __call__(self) -> ServerVersion:
        return await self.get()


async def aprobe(base_url: str = DEFAULT_BASE_URL, *, timeout: float = 10.0) -> ServerVersion:
    """Async counterpart to :func:`probe`."""
    async with httpx.AsyncClient(timeout=timeout) as http:
        response = await http.get(f"{base_url.rstrip('/')}{_VERSION}")
    return ServerVersion.model_validate(parse_response(response))


__all__ = ["VersionResource", "AsyncVersionResource", "probe", "aprobe"]
