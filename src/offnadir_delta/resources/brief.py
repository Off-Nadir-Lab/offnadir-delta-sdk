"""Brief resource: the World Brief (daily, weekly, monthly — free of tokens)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from ..models import Brief

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_BRIEF = "/api/v1/brief"


class BriefResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(self, date: Optional[str] = None, period: Optional[str] = None) -> Brief:
        """Fetch the World Brief (free of tokens). Defaults to the latest daily brief.

        ``period`` is ``"daily"`` (default), ``"weekly"`` or ``"monthly"``. Weekly and monthly are
        opened by the key owner's plan and raise a 403 error otherwise. For those, ``date`` is the
        period's last day (see ``available_periods`` on the result).
        """
        data = self._client._request("GET", _BRIEF, params={"date": date, "period": period})
        return Brief.model_validate(data)


class AsyncBriefResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(self, date: Optional[str] = None, period: Optional[str] = None) -> Brief:
        data = await self._client._request("GET", _BRIEF, params={"date": date, "period": period})
        return Brief.model_validate(data)
