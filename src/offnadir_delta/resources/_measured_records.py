"""Shared plumbing for the readers of measured records.

Night-light anomalies, SO2 anomalies, earthquakes near facilities and cyclone wind exposure are
four endpoints with the same arguments, the same paging and the same plan rule; only the path,
the response key and the row model differ. Each resource module names those three and inherits
the rest from here, so the four cannot drift apart.

Not a resource itself (the leading underscore): nothing on the client points here.
"""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    AsyncIterator,
    ClassVar,
    Generic,
    Iterator,
    Optional,
    Sequence,
    Type,
    TypeVar,
)

from .._transport import normalize_bbox
from ..models import _Model

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

RowT = TypeVar("RowT", bound=_Model)
PageT = TypeVar("PageT", bound=_Model)


def _params(
    bbox: Optional[Sequence[float]],
    start_date: Optional[str],
    end_date: Optional[str],
    limit: Optional[int],
    cursor: Optional[str],
) -> dict[str, Any]:
    return {
        "bbox": normalize_bbox(bbox),
        "start_date": start_date,
        "end_date": end_date,
        "limit": limit,
        "cursor": cursor,
    }


def _rows(page: _Model, key: str) -> list[Any]:
    return list(getattr(page, key) or [])


def _next_cursor(page: _Model) -> Optional[str]:
    meta = getattr(page, "meta", None) or {}
    cursor = meta.get("next_cursor")
    return cursor if isinstance(cursor, str) and cursor else None


class MeasuredRecordsResource(Generic[RowT, PageT]):
    """Sync reader. Subclasses set ``_path``, ``_key`` and ``_page``."""

    _path: ClassVar[str]
    _key: ClassVar[str]
    _page: ClassVar[Type[Any]]

    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> PageT:
        """One page of records, newest first.

        - ``bbox``: ``[min_lon, min_lat, max_lon, max_lat]``; omit for the whole world.
        - ``start_date`` / ``end_date``: ``YYYY-MM-DD`` (UTC, inclusive). Give both, or neither
          for the last 7 days up to the latest day your plan can read.
        - ``limit``: 1-100 (default 50). Follow ``meta["next_cursor"]`` for the next page, or
          use :meth:`iterate`.

        On a plan without the full event detail every record still comes back — when, where
        and its kind — with ``detail_withheld=True``, a placeholder ``title`` and ``None`` in
        the other fields (``meta["detail_required_plan"]`` names the plan that opens them).
        """
        data = self._client._request(
            "GET", self._path, params=_params(bbox, start_date, end_date, limit, cursor)
        )
        page: PageT = self._page.model_validate(data)
        return page

    def iterate(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Iterator[RowT]:
        """Every record in the window, following the cursor. Each page is charged."""
        cursor: Optional[str] = None
        while True:
            page = self.list(
                bbox=bbox, start_date=start_date, end_date=end_date, limit=limit, cursor=cursor
            )
            yield from _rows(page, self._key)
            cursor = _next_cursor(page)
            if not cursor:
                return


class AsyncMeasuredRecordsResource(Generic[RowT, PageT]):
    """Async reader. Subclasses set ``_path``, ``_key`` and ``_page``."""

    _path: ClassVar[str]
    _key: ClassVar[str]
    _page: ClassVar[Type[Any]]

    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> PageT:
        data = await self._client._request(
            "GET", self._path, params=_params(bbox, start_date, end_date, limit, cursor)
        )
        page: PageT = self._page.model_validate(data)
        return page

    async def iterate(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> AsyncIterator[RowT]:
        cursor: Optional[str] = None
        while True:
            page = await self.list(
                bbox=bbox, start_date=start_date, end_date=end_date, limit=limit, cursor=cursor
            )
            for row in _rows(page, self._key):
                yield row
            cursor = _next_cursor(page)
            if not cursor:
                return
