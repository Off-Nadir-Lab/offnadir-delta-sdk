"""Status resource: free data-freshness / pipeline-status preflight."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..models import Status

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_STATUS = "/api/v1/status"


class StatusResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(self) -> Status:
        """Return data freshness and pipeline status (free, no charge).

        Reports how current the data is (ingestion/enrichment frontier), the
        Daily World Brief status, and an Operational/Delayed/Degraded roll-up —
        pre-flight whether data is fresh enough before spending on a metered query.
        """
        data = self._client._request("GET", _STATUS)
        return Status.model_validate(data)

    def current(self) -> Status:
        """Alias for :meth:`get` (mirrors the ``status://current`` MCP resource)."""
        return self.get()

    def __call__(self) -> Status:
        """Alias so ``client.status()`` works as well as ``client.status.get()``."""
        return self.get()


class AsyncStatusResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(self) -> Status:
        data = await self._client._request("GET", _STATUS)
        return Status.model_validate(data)

    async def current(self) -> Status:
        return await self.get()

    async def __call__(self) -> Status:
        return await self.get()
