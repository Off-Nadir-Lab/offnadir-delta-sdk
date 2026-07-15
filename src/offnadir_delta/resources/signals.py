"""Signals resource: individual event rows, aggregates, and hotspots."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Iterator, Optional, Sequence

from .._transport import normalize_bbox
from ..models import HotspotsResponse, Signal, SignalsPage, StatsResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_SIGNALS = "/api/v1/signals"
_STATS = "/api/v1/signals/stats"
_HOTSPOTS = "/api/v1/signals/hotspots"


def _list_params(
    bbox: Optional[Sequence[float]],
    date: Optional[str],
    days: Optional[int],
    categories: Optional[Sequence[str]],
    markets: Optional[Sequence[str]],
    limit: Optional[int],
    cursor: Optional[str],
    min_severity: Optional[float],
    escalating: Optional[bool],
    sort: Optional[str],
) -> dict[str, Any]:
    return {
        "bbox": normalize_bbox(bbox),
        "date": date,
        "days": days,
        "categories": list(categories) if categories else None,
        "markets": list(markets) if markets else None,
        "limit": limit,
        "cursor": cursor,
        "min_severity": min_severity,
        "escalating": escalating,
        "sort": sort,
    }


def _agg_params(
    bbox: Optional[Sequence[float]],
    date: Optional[str],
    days: Optional[int],
    categories: Optional[Sequence[str]],
    **extra: Any,
) -> dict[str, Any]:
    params: dict[str, Any] = {
        "bbox": normalize_bbox(bbox),
        "date": date,
        "days": days,
        "categories": list(categories) if categories else None,
    }
    params.update(extra)
    return params


class SignalsResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        categories: Optional[Sequence[str]] = None,
        markets: Optional[Sequence[str]] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        min_severity: Optional[float] = None,
        escalating: Optional[bool] = None,
        sort: Optional[str] = None,
    ) -> SignalsPage:
        """Fetch one page of signals (metered: ``apiSignalsQuery`` tokens)."""
        params = _list_params(
            bbox, date, days, categories, markets, limit, cursor, min_severity, escalating, sort
        )
        data = self._client._request("GET", _SIGNALS, params=params)
        return SignalsPage.model_validate(data)

    def iterate(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        categories: Optional[Sequence[str]] = None,
        markets: Optional[Sequence[str]] = None,
        limit: Optional[int] = None,
        min_severity: Optional[float] = None,
        escalating: Optional[bool] = None,
        sort: Optional[str] = None,
    ) -> Iterator[Signal]:
        """Iterate over every signal across pages, following the cursor.

        Each page is a separately-metered request — the cost scales with the
        number of pages fetched.
        """
        cursor: Optional[str] = None
        while True:
            page = self.list(
                bbox=bbox,
                date=date,
                days=days,
                categories=categories,
                markets=markets,
                limit=limit,
                cursor=cursor,
                min_severity=min_severity,
                escalating=escalating,
                sort=sort,
            )
            yield from page.signals
            if not page.meta.has_more or not page.meta.next_cursor:
                return
            cursor = page.meta.next_cursor

    def stats(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        categories: Optional[Sequence[str]] = None,
    ) -> StatsResponse:
        """Category/day rollups over an AOI (metered: ``apiStatsQuery`` tokens)."""
        params = _agg_params(bbox, date, days, categories)
        data = self._client._request("GET", _STATS, params=params)
        return StatsResponse.model_validate(data)

    def hotspots(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        categories: Optional[Sequence[str]] = None,
        limit: Optional[int] = None,
        precision: Optional[float] = None,
        min_severity: Optional[float] = None,
    ) -> HotspotsResponse:
        """Grid-aggregated activity hotspots (metered: ``apiStatsQuery`` tokens)."""
        params = _agg_params(
            bbox, date, days, categories,
            limit=limit, precision=precision, min_severity=min_severity,
        )
        data = self._client._request("GET", _HOTSPOTS, params=params)
        return HotspotsResponse.model_validate(data)


class AsyncSignalsResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        categories: Optional[Sequence[str]] = None,
        markets: Optional[Sequence[str]] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
        min_severity: Optional[float] = None,
        escalating: Optional[bool] = None,
        sort: Optional[str] = None,
    ) -> SignalsPage:
        params = _list_params(
            bbox, date, days, categories, markets, limit, cursor, min_severity, escalating, sort
        )
        data = await self._client._request("GET", _SIGNALS, params=params)
        return SignalsPage.model_validate(data)

    async def iterate(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        categories: Optional[Sequence[str]] = None,
        markets: Optional[Sequence[str]] = None,
        limit: Optional[int] = None,
        min_severity: Optional[float] = None,
        escalating: Optional[bool] = None,
        sort: Optional[str] = None,
    ) -> AsyncIterator[Signal]:
        cursor: Optional[str] = None
        while True:
            page = await self.list(
                bbox=bbox,
                date=date,
                days=days,
                categories=categories,
                markets=markets,
                limit=limit,
                cursor=cursor,
                min_severity=min_severity,
                escalating=escalating,
                sort=sort,
            )
            for signal in page.signals:
                yield signal
            if not page.meta.has_more or not page.meta.next_cursor:
                return
            cursor = page.meta.next_cursor

    async def stats(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        categories: Optional[Sequence[str]] = None,
    ) -> StatsResponse:
        params = _agg_params(bbox, date, days, categories)
        data = await self._client._request("GET", _STATS, params=params)
        return StatsResponse.model_validate(data)

    async def hotspots(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        date: Optional[str] = None,
        days: Optional[int] = None,
        categories: Optional[Sequence[str]] = None,
        limit: Optional[int] = None,
        precision: Optional[float] = None,
        min_severity: Optional[float] = None,
    ) -> HotspotsResponse:
        params = _agg_params(
            bbox, date, days, categories,
            limit=limit, precision=precision, min_severity=min_severity,
        )
        data = await self._client._request("GET", _HOTSPOTS, params=params)
        return HotspotsResponse.model_validate(data)
