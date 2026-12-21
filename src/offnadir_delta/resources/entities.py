"""Entities resource: the location registry and what has happened at each place.

Civil airports, military and naval bases and airfields, launch sites, nuclear facilities,
ports, power and energy plants, major dams, bridges and government sites, maritime
chokepoints and named seas — from OpenStreetMap (ODbL) and Wikidata (CC0) plus curated
maritime geography, searchable by name in many languages and by IATA/ICAO code (a port also by
its UN/LOCODE as recorded in Wikidata, e.g. ``AEJEA``, returned as ``unlocodes``). Every event
link carries HOW it was established, in ``link_kind``:

* ``named_location`` — the reporting named this place as where it happened.
* ``named_target`` — the reporting named it as the target.
* ``named_subject`` — a report that was not about a physical event (a statement,
  a market move, an explainer) named it only as its subject.
* ``measured`` — a satellite measurement was recorded near it; ``distance_m`` says how far.
  It states what was measured, not what happened or why.
* ``within_boundary`` — for a British Columbia municipality or regional district: the event was
  placed at a town or finer inside its official boundary. Where it happened, not a report naming
  the jurisdiction; sharing a jurisdiction does not make two events related.
* ``proximity`` — the event was located within range of it; ``distance_m`` says how far.

Proximity is an association, not a statement that the event happened at the facility. Read
the basis before quoting a link. ``search``, ``get`` and ``related_events`` cost 1 token
each. ``related_events`` returns only relations recorded when the events were processed
(the same facility, the same named place, the same campaign, merged reports); nothing is
inferred on request. ``search`` returns at most 50 rows and has no pagination — it is a
lookup, not a bulk export.

``reference`` is free (Starter plan and above): what a named place, facility or actor is,
quoted from Wikipedia with its attribution — never assessed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

from ..models import (
    EntityProfileResponse,
    EntitySearchResponse,
    ReferenceResponse,
    RelatedEventsResponse,
)

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_ENTITIES = "/api/v1/entities"
_EVENTS = "/api/v1/events"
_REFERENCE = "/api/v1/reference"


def _reference_params(name: str, entity_id: Optional[str]) -> dict[str, Any]:
    params: dict[str, Any] = {"name": name}
    if entity_id:
        params["entity_id"] = entity_id
    return params


def _search_params(
    query: str, subtypes: Optional[Sequence[str]], limit: Optional[int]
) -> dict[str, Any]:
    params: dict[str, Any] = {"q": query}
    if subtypes:
        params["subtypes"] = ",".join(subtypes)
    if limit is not None:
        params["limit"] = limit
    return params


class EntitiesResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def search(
        self,
        query: str,
        *,
        subtypes: Optional[Sequence[str]] = None,
        limit: Optional[int] = None,
    ) -> EntitySearchResponse:
        """Find a place by name (any language) or IATA/ICAO code, most prominent first.

        A port is also found by its UN/LOCODE (``"AEJEA"`` or ``"AE JEA"``) and carries
        ``unlocodes``; an empty list means no code is recorded for that row, not that the
        port has none. ``subtypes`` narrows the kinds (e.g. ``["airport", "military_base"]``). Max 50 rows,
        no pagination.
        """
        params = _search_params(query, subtypes, limit)
        data = self._client._request("GET", _ENTITIES, params=params)
        return EntitySearchResponse.model_validate(data)

    def get(self, entity_id: str, *, as_of: Optional[str] = None) -> EntityProfileResponse:
        """One place, with every linked event and the basis of each link.

        ``as_of``: read the place's history as it stood at this ISO 8601 date-time with a time
        zone (e.g. ``"2026-12-13T13:00:00Z"``) — for a decision made at a past time. Only events
        recorded by then are returned, newest first report first; report times after it are
        withheld (``as_of_withheld``), and ``as_of_note`` says which values are today's. Needs
        the date range on the plan (``PermissionDeniedError`` without it).
        """
        params = {"as_of": as_of} if as_of is not None else None
        data = self._client._request("GET", f"{_ENTITIES}/{entity_id}", params=params)
        return EntityProfileResponse.model_validate(data)

    def related_events(self, event_id: str) -> RelatedEventsResponse:
        """The relations recorded for one event (``event_id`` is the UUID from signals).

        ``related`` lists other events, and each says what it shares with this one in
        ``shares``: the same registry facility, the same named place (resolved to a town or
        finer), or a relation stored when the events were processed (``same_campaign`` with
        ``basis``, the reason it was stored — ``possible_duplicate``, ``related_event`` or
        ``kept_apart_distance``, None on older records — or
        ``part_of`` with ``role``: ``parent`` when the other event is the broader event this one is
        part of, ``child`` when it is one incident within this event — casualties of the part may
        already be counted in the broader event, so do not add them together).
        ``merged_in`` lists reports of the same event merged into it. ``facilities`` and
        ``places`` give each connector's total ``other_count`` beside how many are ``listed``.
        Events that are merely close in space and time are not relations and are not returned.
        """
        data = self._client._request("GET", f"{_EVENTS}/{event_id}/related")
        return RelatedEventsResponse.model_validate(data)

    def reference(
        self, name: str, *, entity_id: Optional[str] = None
    ) -> ReferenceResponse:
        """What a named place, facility or actor is (``entity_id``: a registry facility's id).

        Quoted from Wikipedia with ``attribution``; free on Starter and above. Read ``basis`` —
        ``not_found`` is an absent article, ``unavailable`` a temporary failure.
        """
        params = _reference_params(name, entity_id)
        data = self._client._request("GET", _REFERENCE, params=params)
        return ReferenceResponse.model_validate(data)

    def __call__(self, query: str) -> EntitySearchResponse:
        """Alias so ``client.entities("Umm Qasr")`` works as well as ``.search(...)``."""
        return self.search(query)


class AsyncEntitiesResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def search(
        self,
        query: str,
        *,
        subtypes: Optional[Sequence[str]] = None,
        limit: Optional[int] = None,
    ) -> EntitySearchResponse:
        params = _search_params(query, subtypes, limit)
        data = await self._client._request("GET", _ENTITIES, params=params)
        return EntitySearchResponse.model_validate(data)

    async def get(self, entity_id: str, *, as_of: Optional[str] = None) -> EntityProfileResponse:
        """One place (see ``EntitiesResource.get`` for ``as_of``)."""
        params = {"as_of": as_of} if as_of is not None else None
        data = await self._client._request("GET", f"{_ENTITIES}/{entity_id}", params=params)
        return EntityProfileResponse.model_validate(data)

    async def related_events(self, event_id: str) -> RelatedEventsResponse:
        data = await self._client._request("GET", f"{_EVENTS}/{event_id}/related")
        return RelatedEventsResponse.model_validate(data)

    async def reference(
        self, name: str, *, entity_id: Optional[str] = None
    ) -> ReferenceResponse:
        params = _reference_params(name, entity_id)
        data = await self._client._request("GET", _REFERENCE, params=params)
        return ReferenceResponse.model_validate(data)

    async def __call__(self, query: str) -> EntitySearchResponse:
        return await self.search(query)
