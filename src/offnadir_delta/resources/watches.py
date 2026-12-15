"""Watches resource: the Watchlist — everything under watch, aggregated with state.

A watch is a target (an area, or a canonical real-world EVENT) plus its capabilities:
satellite measurements, standing-order questions, event tracking. Monitoring areas and
standing orders created through their own endpoints join the Watchlist automatically —
one watch per target. Watch operations are free of token charges, with one exception:
``get(..., include_passes=True)`` adds the collection outlook — which operators can image the
target, when, and at what geometry — and costs the same as ``client.passes`` because it is the
same answer. Off-Nadir Delta does not broker tasking; the outlook names where to order.

Deleting a watch deletes its bound monitored areas and standing orders too (the same
cascade the in-app Watchlist performs); pause instead to keep them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional, Sequence

from ..models import (
    WatchBulkResponse,
    WatchDeleteResponse,
    WatchesResponse,
    WatchListsResponse,
    WatchNoteDeleteResponse,
    WatchNoteResponse,
    WatchResponse,
)

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_WATCHES = "/api/v1/watches"
_WATCHES_BULK = "/api/v1/watches/bulk"
_WATCHES_LIST_MEMBERSHIP = "/api/v1/watches/list-membership"
_WATCH_LISTS = "/api/v1/watch-lists"


def _bulk_body(
    sites: Sequence[Dict[str, Any]], list_name: Optional[str], list_id: Optional[str]
) -> Dict[str, Any]:
    body: Dict[str, Any] = {"sites": [dict(s) for s in sites]}
    if list_name is not None:
        body["list_name"] = list_name
    if list_id is not None:
        body["list_id"] = list_id
    return body


def _list_patch(name: Optional[str], digest_email: Optional[bool]) -> Dict[str, Any]:
    body: Dict[str, Any] = {}
    if name is not None:
        body["name"] = name
    if digest_email is not None:
        body["digest_email"] = digest_email
    return body


def _list_params(
    updated_since: Optional[str], cursor: Optional[str], limit: Optional[int]
) -> Optional[Dict[str, Any]]:
    """Query string for the watch change feed, or None when the caller wants the plain list."""
    params: Dict[str, Any] = {}
    if updated_since is not None:
        params["updated_since"] = updated_since
    if cursor is not None:
        params["cursor"] = cursor
    if limit is not None:
        params["limit"] = limit
    return params or None


def _create_body(
    target_type: str,
    event_id: Optional[str],
    bbox: Optional[Sequence[float]],
    name: Optional[str],
    notify_email: Optional[bool],
    imagery_alerts: Optional[bool],
    site: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {"target_type": target_type}
    if event_id is not None:
        body["event_id"] = event_id
    if bbox is not None:
        body["bbox"] = list(bbox)
    for key, value in (site or {}).items():
        if value is not None:
            body[key] = value
    if name is not None:
        body["name"] = name
    if notify_email is not None:
        body["notify_email"] = notify_email
    if imagery_alerts is not None:
        body["imagery_alerts"] = imagery_alerts
    return body


def _update_body(
    status: Optional[str],
    notify_email: Optional[bool],
    notify_chat: Optional[bool],
    imagery_alerts: Optional[bool],
    close_reason: Optional[str],
) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if status is not None:
        body["status"] = status
    if notify_email is not None:
        body["notify_email"] = notify_email
    if notify_chat is not None:
        body["notify_chat"] = notify_chat
    if imagery_alerts is not None:
        body["imagery_alerts"] = imagery_alerts
    if close_reason is not None:
        body["close_reason"] = close_reason
    return body


def _note_body(
    note: str,
    title: Optional[str],
    parent_id: Optional[str],
    confidence: Optional[str],
    likelihood: Optional[str],
    gaps: Optional[Sequence[str]],
    next_check: Optional[str],
    lat: Optional[float],
    lng: Optional[float],
) -> dict[str, Any]:
    body: dict[str, Any] = {"note": note}
    # A title makes it a thread; a parent_id makes it a reply. Neither is required.
    if title is not None:
        body["title"] = title
    if parent_id is not None:
        body["parent_id"] = parent_id
    # Omitted, not null: without a confidence the entry is a plain note, which supersedes nothing.
    if confidence is not None:
        body["confidence"] = confidence
    if likelihood is not None:
        body["likelihood"] = likelihood
    if gaps is not None:
        body["gaps"] = list(gaps)
    if next_check is not None:
        body["next_check"] = next_check
    # A note can point at a spot so it can be drawn on the map. Both or neither —
    # one coordinate alone cannot be placed.
    if lat is not None and lng is not None:
        body["lat"] = lat
        body["lng"] = lng
    return body


class WatchesResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(
        self,
        *,
        updated_since: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> WatchesResponse:
        """Every watch on this key, bucketed by meaningful change, with plan limits.

        Pass ``updated_since`` (ISO 8601) to receive only the watches whose CONTENT changed after
        that instant — a new measurement, a note, a development — not merely a rename. That is what
        a system holding a synchronised copy should poll, and an empty result really does mean
        nothing changed.

        ``buckets`` and ``limits`` always describe the whole watchlist, never the returned page.
        When paging, follow ``meta.next_cursor`` while ``meta.has_more``.
        """
        params = _list_params(updated_since, cursor, limit)
        return WatchesResponse.model_validate(self._client._request("GET", _WATCHES, params=params))

    def get(self, watch_id: str, *, include_passes: bool = False) -> WatchResponse:
        """One watch end to end — state, latest change, series, and (events) the thread.

        ``include_passes`` adds the collection outlook and is metered like ``client.passes``;
        leave it off and the call is free.
        """
        params = {"include_passes": "true"} if include_passes else None
        data = self._client._request("GET", f"{_WATCHES}/{watch_id}", params=params)
        return WatchResponse.model_validate(data)

    def create(
        self,
        target_type: str,
        *,
        event_id: Optional[str] = None,
        bbox: Optional[Sequence[float]] = None,
        name: Optional[str] = None,
        vessel_key: Optional[str] = None,
        notify_email: Optional[bool] = None,
        imagery_alerts: Optional[bool] = None,
        entity_id: Optional[str] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        scale: Optional[str] = None,
        radius_m: Optional[int] = None,
        country_code: Optional[str] = None,
        metric: Optional[str] = None,
        measure: Optional[bool] = None,
        route: Optional[Any] = None,
        band_km: Optional[float] = None,
        triggers: Optional[Dict[str, Any]] = None,
    ) -> WatchResponse:
        """Watch a canonical event, save an area, or watch a site for change.

        ``target_type="event"`` + ``event_id`` (the signal's ``id``, a UUID); ``"area"`` + ``bbox``.

        ``target_type="site"`` watches a specific place: a registry facility (``entity_id`` from
        ``entities.search``) or any point (``lat``, ``lon``), at a ``scale`` — ``"facility"``
        (radius 250 m–3 km, measured from imagery by default when the kind of facility has a
        suggested measurement, e.g. vessel counts for a port), ``"city"`` (5–20 km, measured only
        when you pass ``metric``) or ``"country"`` (reporting only, never measured;
        ``country_code`` is resolved from the point when omitted). ``metric="none"`` or
        ``measure=False`` follows reporting only. A refused explicit metric creates nothing; a
        refused default is reported in ``response.measurement``. Measuring uses a monitored-area
        slot and costs the same as ``monitoring.create``.

        Re-adding an existing target returns the existing watch (``already_existed=True``)
        without consuming an active-watch slot.

        ``imagery_alerts`` applies to AREA watches and facility- or city-scale SITE watches: you
        are told when a NEW scene (Sentinel-2 optical, Sentinel-1 SAR) covers the area. It reports
        that a look is now possible — never what is in the scene. Free on every plan: catalogue
        search only, no tokens and no LLM.
        For an event, post-event coverage already arrives as a development on the event itself.

        ``target_type="vessel"`` + ``vessel_key`` (``"CN:532"``, from ``vessels.get`` or
        ``vessels.for_event``) notifies you when a new report of where that vessel was is published.
        Needs a plan with the full event detail.

        ``target_type="route"`` watches a shipping route you are responsible for: ``route`` is the
        line (``[[lon, lat], ...]`` or a GeoJSON LineString), ``band_km`` the half-width of the band
        around it, and ``triggers`` when to tell you —
        ``{"attack_within_km": 25, "mine_claims": True, "surge": {"factor": 3, "min_events": 5}}``
        (each can be turned off with ``None``/``False``; at least one must stay on). Checked hourly;
        a met condition arrives as a ``route_trigger`` notification with a DRAFT note to the master
        that you edit and send yourself (Off-Nadir Delta never sends it). Only the line, the band
        and the conditions are kept. Needs a plan that includes route watches; it counts as an
        active watch. Sending the same line and band again updates the triggers.
        """
        data = self._client._request(
            "POST",
            _WATCHES,
            json=_create_body(
                target_type,
                event_id,
                bbox,
                name,
                notify_email,
                imagery_alerts,
                {
                    "entity_id": entity_id,
                    "vessel_key": vessel_key,
                    "lat": lat,
                    "lon": lon,
                    "scale": scale,
                    "radius_m": radius_m,
                    "country_code": country_code,
                    "metric": metric,
                    "measure": measure,
                    "route": route,
                    "band_km": band_km,
                    "triggers": triggers,
                },
            ),
        )
        return WatchResponse.model_validate(data)

    def create_many(
        self,
        sites: Sequence[Dict[str, Any]],
        *,
        list_name: Optional[str] = None,
        list_id: Optional[str] = None,
    ) -> WatchBulkResponse:
        """Watch many sites at once, as a named list or as individual watches.

        One call takes up to your plan's per-request number of sites (100 on most plans, at most
        1,000). A longer call is refused with ``PermissionDeniedError`` whose ``denial`` names the plan
        that allows more; send a longer list in parts with the same ``list_id``.

        Each site is ``{"name", "lat", "lon"}`` plus optional ``"scale"`` (``"facility"``, the
        default, or ``"city"``), ``"radius_m"`` and ``"entity_id"`` (a registry facility from
        ``entities.search``; its coordinates are used). Every row becomes an ordinary site watch
        (same identity and plan limit as ``create(target_type="site", ...)``), followed through
        reporting only, with no imagery measurement.

        Pass ``list_name`` (a new list) or ``list_id`` (an existing list from ``lists()``) to group
        the sites: the list gets one daily summary email instead of one email per site. Pass
        neither to create individual watches, exactly as if created one by one.

        Rows are judged in order: a site you already watch does not use a slot (with a list it
        moves into the list); rows beyond your remaining active-watch slots come back as
        ``over_limit`` and are not created (``response.denial`` names the plan that allows more).
        Sending the same request again is safe. Free to create.
        """
        data = self._client._request(
            "POST", _WATCHES_BULK, json=_bulk_body(sites, list_name, list_id)
        )
        return WatchBulkResponse.model_validate(data)

    def lists(self) -> WatchListsResponse:
        """Your named watch lists, with the number of active sites in each. Free."""
        data = self._client._request("GET", _WATCH_LISTS)
        return WatchListsResponse.model_validate(data)

    def update_list(
        self,
        list_id: str,
        *,
        name: Optional[str] = None,
        digest_email: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Rename a list, or turn its daily summary email on or off. Free."""
        data = self._client._request(
            "PATCH", f"{_WATCH_LISTS}/{list_id}", json=_list_patch(name, digest_email)
        )
        return dict(data)

    def delete_list(self, list_id: str) -> Dict[str, Any]:
        """Delete a list. The watches in it are kept, as individual site watches. Free."""
        data = self._client._request("DELETE", f"{_WATCH_LISTS}/{list_id}")
        return dict(data)

    def set_list(self, watch_ids: Sequence[str], list_id: Optional[str]) -> Dict[str, Any]:
        """Put site watches into a list, or take them out of their list (``list_id=None``).

        One call takes up to your plan's per-request number of watches (100 on most plans, at most 1,000).

        A watch belongs to at most one list, so putting it in moves it from any other list.
        Watches put into a list stop sending per-site email (the list's daily summary covers them);
        watches taken out keep their current email setting. Each row comes back as ``moved``,
        ``unchanged``, ``not_found`` or ``not_a_site``. Free.
        """
        data = self._client._request(
            "POST",
            _WATCHES_LIST_MEMBERSHIP,
            json={"watch_ids": list(watch_ids), "list_id": list_id},
        )
        return dict(data)

    def update(
        self,
        watch_id: str,
        *,
        status: Optional[str] = None,
        notify_email: Optional[bool] = None,
        imagery_alerts: Optional[bool] = None,
        close_reason: Optional[str] = None,
        notify_chat: Optional[bool] = None,
    ) -> WatchResponse:
        """Pause/resume (propagates to bound resources), close, or toggle notifications.

        A watch keeps the name it was created with (the app does not rename watches).

        ``status="closed"`` ends the question and requires ``close_reason`` (why it was closed).
        ``imagery_alerts`` is area-only; asking for it on an event watch is rejected rather than
        silently ignored. ``notify_chat`` also posts the watch's notifications to the Slack or
        Discord channel connected in account settings (see ``client.notifications.channel``).
        """
        data = self._client._request(
            "PATCH",
            f"{_WATCHES}/{watch_id}",
            json=_update_body(status, notify_email, notify_chat, imagery_alerts, close_reason),
        )
        return WatchResponse.model_validate(data)

    def add_note(
        self,
        watch_id: str,
        *,
        note: str,
        title: Optional[str] = None,
        parent_id: Optional[str] = None,
        confidence: Optional[str] = None,
        likelihood: Optional[str] = None,
        gaps: Optional[Sequence[str]] = None,
        next_check: Optional[str] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> WatchNoteResponse:
        """Keep a note against this watch. Append-only.

        Give a ``title`` and it becomes a thread you can reply to; pass that note's id as
        ``parent_id`` to reply (one level deep — a reply carries no title of its own).
        With no ``confidence`` it is a plain note and supersedes nothing. With ``confidence``
        (high/moderate/low) it is a judgment: it supersedes the previous judgment rather than
        overwriting it, and ``likelihood`` (ICD 203 terms) separately says how probable the thing
        itself is. Never changes the event's public record. Free.

        Pass ``lat``/``lng`` (both, WGS84) to say which spot the note is about — those notes
        are drawn on the map and read back on every note surface.
        """
        data = self._client._request(
            "POST",
            f"{_WATCHES}/{watch_id}/notes",
            json=_note_body(
                note, title, parent_id, confidence, likelihood, gaps, next_check, lat, lng
            ),
        )
        return WatchNoteResponse.model_validate(data)

    def delete_note(self, watch_id: str, note_id: str) -> WatchNoteDeleteResponse:
        """Delete one note. The note goes; the deletion stays in the account's action log."""
        data = self._client._request("DELETE", f"{_WATCHES}/{watch_id}/notes/{note_id}")
        return WatchNoteDeleteResponse.model_validate(data)

    def pause(self, watch_id: str) -> WatchResponse:
        """Pause the watch and everything bound to it (measurements stop being charged)."""
        return self.update(watch_id, status="paused")

    def resume(self, watch_id: str) -> WatchResponse:
        """Resume the watch; standing orders become due immediately."""
        return self.update(watch_id, status="active")

    def delete(self, watch_id: str) -> WatchDeleteResponse:
        """Delete the watch AND its bound monitored areas / standing orders."""
        data = self._client._request("DELETE", f"{_WATCHES}/{watch_id}")
        return WatchDeleteResponse.model_validate(data)

    def __call__(self) -> WatchesResponse:
        """Alias so ``client.watches()`` works as well as ``client.watches.list()``."""
        return self.list()


class AsyncWatchesResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(
        self,
        *,
        updated_since: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> WatchesResponse:
        """Async form of :meth:`WatchesResource.list`."""
        params = _list_params(updated_since, cursor, limit)
        data = await self._client._request("GET", _WATCHES, params=params)
        return WatchesResponse.model_validate(data)

    async def get(self, watch_id: str, *, include_passes: bool = False) -> WatchResponse:
        """See :meth:`Watches.get`. ``include_passes`` is metered like ``client.passes``."""
        params = {"include_passes": "true"} if include_passes else None
        data = await self._client._request("GET", f"{_WATCHES}/{watch_id}", params=params)
        return WatchResponse.model_validate(data)

    async def create(
        self,
        target_type: str,
        *,
        event_id: Optional[str] = None,
        bbox: Optional[Sequence[float]] = None,
        name: Optional[str] = None,
        vessel_key: Optional[str] = None,
        notify_email: Optional[bool] = None,
        imagery_alerts: Optional[bool] = None,
        entity_id: Optional[str] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        scale: Optional[str] = None,
        radius_m: Optional[int] = None,
        country_code: Optional[str] = None,
        metric: Optional[str] = None,
        measure: Optional[bool] = None,
        route: Optional[Any] = None,
        band_km: Optional[float] = None,
        triggers: Optional[Dict[str, Any]] = None,
    ) -> WatchResponse:
        """See :meth:`WatchesResource.create`."""
        data = await self._client._request(
            "POST",
            _WATCHES,
            json=_create_body(
                target_type,
                event_id,
                bbox,
                name,
                notify_email,
                imagery_alerts,
                {
                    "entity_id": entity_id,
                    "vessel_key": vessel_key,
                    "lat": lat,
                    "lon": lon,
                    "scale": scale,
                    "radius_m": radius_m,
                    "country_code": country_code,
                    "metric": metric,
                    "measure": measure,
                    "route": route,
                    "band_km": band_km,
                    "triggers": triggers,
                },
            ),
        )
        return WatchResponse.model_validate(data)

    async def create_many(
        self,
        sites: Sequence[Dict[str, Any]],
        *,
        list_name: Optional[str] = None,
        list_id: Optional[str] = None,
    ) -> WatchBulkResponse:
        data = await self._client._request(
            "POST", _WATCHES_BULK, json=_bulk_body(sites, list_name, list_id)
        )
        return WatchBulkResponse.model_validate(data)

    async def lists(self) -> WatchListsResponse:
        data = await self._client._request("GET", _WATCH_LISTS)
        return WatchListsResponse.model_validate(data)

    async def update_list(
        self,
        list_id: str,
        *,
        name: Optional[str] = None,
        digest_email: Optional[bool] = None,
    ) -> Dict[str, Any]:
        data = await self._client._request(
            "PATCH", f"{_WATCH_LISTS}/{list_id}", json=_list_patch(name, digest_email)
        )
        return dict(data)

    async def delete_list(self, list_id: str) -> Dict[str, Any]:
        data = await self._client._request("DELETE", f"{_WATCH_LISTS}/{list_id}")
        return dict(data)

    async def set_list(self, watch_ids: Sequence[str], list_id: Optional[str]) -> Dict[str, Any]:
        data = await self._client._request(
            "POST",
            _WATCHES_LIST_MEMBERSHIP,
            json={"watch_ids": list(watch_ids), "list_id": list_id},
        )
        return dict(data)

    async def update(
        self,
        watch_id: str,
        *,
        status: Optional[str] = None,
        notify_email: Optional[bool] = None,
        imagery_alerts: Optional[bool] = None,
        close_reason: Optional[str] = None,
        notify_chat: Optional[bool] = None,
    ) -> WatchResponse:
        """See :meth:`WatchesResource.update`."""
        data = await self._client._request(
            "PATCH",
            f"{_WATCHES}/{watch_id}",
            json=_update_body(status, notify_email, notify_chat, imagery_alerts, close_reason),
        )
        return WatchResponse.model_validate(data)

    async def add_note(
        self,
        watch_id: str,
        *,
        note: str,
        title: Optional[str] = None,
        parent_id: Optional[str] = None,
        confidence: Optional[str] = None,
        likelihood: Optional[str] = None,
        gaps: Optional[Sequence[str]] = None,
        next_check: Optional[str] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> WatchNoteResponse:
        """See :meth:`WatchesResource.add_note`."""
        data = await self._client._request(
            "POST",
            f"{_WATCHES}/{watch_id}/notes",
            json=_note_body(
                note, title, parent_id, confidence, likelihood, gaps, next_check, lat, lng
            ),
        )
        return WatchNoteResponse.model_validate(data)

    async def delete_note(self, watch_id: str, note_id: str) -> WatchNoteDeleteResponse:
        """See :meth:`WatchesResource.delete_note`."""
        data = await self._client._request("DELETE", f"{_WATCHES}/{watch_id}/notes/{note_id}")
        return WatchNoteDeleteResponse.model_validate(data)

    async def pause(self, watch_id: str) -> WatchResponse:
        return await self.update(watch_id, status="paused")

    async def resume(self, watch_id: str) -> WatchResponse:
        return await self.update(watch_id, status="active")

    async def delete(self, watch_id: str) -> WatchDeleteResponse:
        data = await self._client._request("DELETE", f"{_WATCHES}/{watch_id}")
        return WatchDeleteResponse.model_validate(data)

    async def __call__(self) -> WatchesResponse:
        return await self.list()
