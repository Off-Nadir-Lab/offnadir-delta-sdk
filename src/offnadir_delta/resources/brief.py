"""Brief resource: the free daily World Brief."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..models import Brief

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_BRIEF = "/api/v1/brief"


class BriefResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(self, date: Optional[str] = None) -> Brief:
        """Fetch the daily World Brief (free). Defaults to the latest date."""
        data = self._client._request("GET", _BRIEF, params={"date": date})
        return Brief.model_validate(data)


class AsyncBriefResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(self, date: Optional[str] = None) -> Brief:
        data = await self._client._request("GET", _BRIEF, params={"date": date})
        return Brief.model_validate(data)
