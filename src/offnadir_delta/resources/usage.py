"""Usage resource: free token-balance / plan preflight."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..models import Usage

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_USAGE = "/api/v1/usage"


class UsageResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(self) -> Usage:
        """Return the current token balance and plan flags (free, no charge)."""
        data = self._client._request("GET", _USAGE)
        return Usage.model_validate(data)

    def __call__(self) -> Usage:
        """Alias so ``client.usage()`` works as well as ``client.usage.get()``."""
        return self.get()


class AsyncUsageResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(self) -> Usage:
        data = await self._client._request("GET", _USAGE)
        return Usage.model_validate(data)

    async def __call__(self) -> Usage:
        return await self.get()
