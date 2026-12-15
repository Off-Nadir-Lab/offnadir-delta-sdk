"""Navigational warnings resource: announced firing and exercise areas.

Warnings come from the U.S. National Geospatial-Intelligence Agency's broadcast warnings
(HYDROPAC) that announce an area and a schedule — gunnery, missile firing, rocket launch,
military exercise, space debris and other hazardous operations.

``list()`` returns the warnings whose announced schedule overlaps the next 72 hours and that were
still in the latest full list (``warnings``) — the set the Watchfloor draws on its Military layer.
``for_event(event_id)`` returns the warnings whose areas and schedule overlap one event's point
and time (``overlaps``, each with ``relation`` ``inside`` or ``near``, ``area_label`` and the
``warning``); ``not_checked`` is ``no_point`` or ``no_time`` when the overlap could not be tested.
The same overlaps are on ``developments.thread(event_id)["nav_warnings"]``.

**A warning announces an area and a schedule, not a ship's position**, and falling inside the
outer schedule (``active_from``–``active_until``) does not mean firing took place at that time —
the daily hours are in ``schedule_text`` (``note``). ``feed`` says up to when the full list was
read; when it is ``stale`` the list shows no areas. Free; needs a plan with the Places section of
the event detail (otherwise ``basis`` is ``plan_locked``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..models import NavWarningsResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_NAV_WARNINGS = "/api/v1/nav-warnings"


class NavWarningsResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(self) -> NavWarningsResponse:
        """The warnings whose announced schedule overlaps the next 72 hours (``warnings``)."""
        data = self._client._request("GET", _NAV_WARNINGS)
        return NavWarningsResponse.model_validate(data)

    def for_event(self, event_id: str) -> NavWarningsResponse:
        """The warnings whose areas and schedule overlap one event's point and time (``overlaps``)."""
        data = self._client._request("GET", _NAV_WARNINGS, params={"event_id": event_id})
        return NavWarningsResponse.model_validate(data)


class AsyncNavWarningsResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(self) -> NavWarningsResponse:
        data = await self._client._request("GET", _NAV_WARNINGS)
        return NavWarningsResponse.model_validate(data)

    async def for_event(self, event_id: str) -> NavWarningsResponse:
        data = await self._client._request("GET", _NAV_WARNINGS, params={"event_id": event_id})
        return NavWarningsResponse.model_validate(data)
