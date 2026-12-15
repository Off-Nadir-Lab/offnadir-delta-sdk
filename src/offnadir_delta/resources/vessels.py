"""Vessels resource: where a named warship was reported.

Reports come from official releases (the Japan Joint Staff's releases on Chinese and Russian
navy vessels near Japan) and U.S. Navy imagery published on DVIDS, keyed by navy and hull
number — ``CN:532``, ``RU:011``, ``US:CVN-72``. For the last 30 days each report carries its
date, source and, only when its position can be placed, a ``point`` (offset from a named
island by the stated bearing and distance, a named island, between two islands, or a port
city). ``line`` joins up to 10 of the newest points in date order.

**The line joins observed positions; it is not the route the ship sailed**, and a position is
where the vessel was reported on that date — never where it is now. Navies reuse hull
numbers, so a key names the vessel that used the number on that date. Free; needs a plan
with the full event detail (otherwise ``basis`` is ``plan_locked``).

``roster()`` lists every ship observed since the window start with its latest report and the
ships not observed for 14 days or more. **The count is ships observed, not a navy's full
fleet**; "not observed" means no report from these sources, not that the ship is in port; and
each point is where the ship was observed on that date, not where it is now (``roster["notes"]``).
``roster["coverage"]`` gives each source's last fetch and ``gaps`` — periods of 3 hours or more
when fetching it did not succeed (``end`` is None while a gap continues; ``scope`` ``worker``
means the whole ingest stopped). Per-source failures are recorded from ``gaps_recorded_since``.

Aircraft types and named ground units are read the same way over the last 90 days (``kind`` =
``"aircraft"`` or ``"ground_unit"``): ``asset_log("air:RU:TU-95")`` gives one type's or unit's
activity log (``asset``), ``for_event(event_id, kind="aircraft")`` the ones an event names
(``assets``, each with its ``role`` and the reports that named it), and
``roster(kind="aircraft", country="CN")`` the types or units named since the window start.
**A row is one event naming the type or unit — not a sortie, an airframe or a troop count**,
and its point is the event's, not the unit's (``asset["notes"]``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Optional

from ..models import VesselResponse

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_VESSELS = "/api/v1/vessels"


def _params(**kw: Optional[str]) -> Optional[Dict[str, str]]:
    out = {k: v for k, v in kw.items() if v}
    return out or None


class VesselsResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def get(self, vessel_key: str) -> VesselResponse:
        """One vessel's reports in the last 30 days (``vessel_key`` such as ``"CN:532"``)."""
        data = self._client._request("GET", _VESSELS, params={"vessel_key": vessel_key})
        return VesselResponse.model_validate(data)

    def for_event(self, event_id: str, kind: Optional[str] = None) -> VesselResponse:
        """The vessels named in one event (``vessels``), each with its reports.

        With ``kind="aircraft"`` or ``"ground_unit"``, the aircraft types or ground units it
        names (``assets``).
        """
        data = self._client._request("GET", _VESSELS, params=_params(event_id=event_id, kind=kind))
        return VesselResponse.model_validate(data)

    def roster(
        self, navy: Optional[str] = None, kind: Optional[str] = None, country: Optional[str] = None
    ) -> VesselResponse:
        """Every observed ship's latest report and the ships not observed lately (``roster``).

        ``navy`` (``"CN"``, ``"RU"``, ``"US"`` …) narrows it to one navy. With
        ``kind="aircraft"`` or ``"ground_unit"``, the aircraft types or ground units named in
        the last 90 days instead (``country`` narrows them to one operating country).
        """
        data = self._client._request(
            "GET", _VESSELS, params=_params(navy=navy, kind=kind, country=country)
        )
        return VesselResponse.model_validate(data)

    def asset_log(self, asset_key: str) -> VesselResponse:
        """One aircraft type's or ground unit's activity log over the last 90 days (``asset``).

        ``asset_key`` such as ``"air:RU:TU-95"`` (from ``roster(kind=...)`` or
        ``for_event(..., kind=...)``).
        """
        data = self._client._request("GET", _VESSELS, params={"asset_key": asset_key})
        return VesselResponse.model_validate(data)


class AsyncVesselsResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def get(self, vessel_key: str) -> VesselResponse:
        data = await self._client._request("GET", _VESSELS, params={"vessel_key": vessel_key})
        return VesselResponse.model_validate(data)

    async def for_event(self, event_id: str, kind: Optional[str] = None) -> VesselResponse:
        data = await self._client._request(
            "GET", _VESSELS, params=_params(event_id=event_id, kind=kind)
        )
        return VesselResponse.model_validate(data)

    async def roster(
        self, navy: Optional[str] = None, kind: Optional[str] = None, country: Optional[str] = None
    ) -> VesselResponse:
        data = await self._client._request(
            "GET", _VESSELS, params=_params(navy=navy, kind=kind, country=country)
        )
        return VesselResponse.model_validate(data)

    async def asset_log(self, asset_key: str) -> VesselResponse:
        data = await self._client._request("GET", _VESSELS, params={"asset_key": asset_key})
        return VesselResponse.model_validate(data)
