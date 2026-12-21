"""Signals resource: individual event rows, one page at a time or iterated across pages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Iterator, Mapping, Optional, Sequence

from .._transport import normalize_bbox
from ..models import RouteCheckResult, Signal, SignalsPage

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_SIGNALS = "/api/v1/signals"
_ROUTE_CHECK = "/api/v1/signals/route-check"


def _route_check_body(
    voyages: Sequence[Mapping[str, Any]],
    buffer_km: Optional[float],
    lookback_hours: Optional[float],
    categories: Optional[Sequence[str]],
) -> Dict[str, Any]:
    body: Dict[str, Any] = {"voyages": [dict(v) for v in voyages]}
    if buffer_km is not None:
        body["buffer_km"] = buffer_km
    if lookback_hours is not None:
        body["lookback_hours"] = lookback_hours
    if categories is not None:
        body["categories"] = list(categories)
    return body


_ROUTE_CHECK_DOC = """Check a fleet's routes and transit windows against the events.

        ``voyages``: up to 50 dicts ``{"id": "MV-1", "route": [[lon, lat], ...],
        "window": {"start": ISO, "end": ISO}}`` (times with a time zone). Returns, per
        voyage, the events within ``buffer_km`` (default 25) of the route line whose
        reporting period overlaps the window or the ``lookback_hours`` (default 72) before
        the earlier of the transit start and now — ``matches`` (events with a point,
        nearest first), ``area_matches`` (placed to a province, strait or sea whose centre
        is in the band) and ``country_level`` (placed only to a country that overlaps it).
        Routes are not stored. Metered like :meth:`list`: by the distinct events returned.
        """


def _list_params(
    bbox: Optional[Sequence[float]] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    recency: Optional[str] = None,
    categories: Optional[Sequence[str]] = None,
    q: Optional[str] = None,
    stages: Optional[Sequence[str]] = None,
    min_geoint_level: Optional[int] = None,
    min_publishers: Optional[int] = None,
    min_independent_sources: Optional[int] = None,
    markets: Optional[Sequence[str]] = None,
    placement: Optional[str] = None,
    linked_to: Optional[str] = None,
    min_impact: Optional[int] = None,
    reach: Optional[Sequence[str]] = None,
    threat_vector: Optional[Sequence[str]] = None,
    confirmation: Optional[Sequence[str]] = None,
    observable_from_orbit: Optional[bool] = None,
    sequences_only: Optional[bool] = None,
    countries: Optional[Sequence[str]] = None,
    watch_id: Optional[str] = None,
    sort: Optional[str] = None,
    updated_since: Optional[str] = None,
    as_of: Optional[str] = None,
    limit: Optional[int] = None,
    cursor: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "bbox": normalize_bbox(bbox),
        "start_date": start_date,
        "end_date": end_date,
        "recency": recency,
        "categories": list(categories) if categories else None,
        "q": q,
        "stages": list(stages) if stages else None,
        "min_geoint_level": min_geoint_level,
        "min_publishers": min_publishers,
        "min_independent_sources": min_independent_sources,
        "markets": list(markets) if markets else None,
        "placement": placement,
        "linked_to": linked_to,
        "min_impact": min_impact,
        "reach": list(reach) if reach else None,
        "threat_vector": list(threat_vector) if threat_vector else None,
        "confirmation": list(confirmation) if confirmation else None,
        "observable_from_orbit": True if observable_from_orbit else None,
        "sequences_only": True if sequences_only else None,
        "countries": list(countries) if countries else None,
        "watch_id": watch_id,
        "sort": sort,
        "updated_since": updated_since,
        "as_of": as_of,
        "limit": limit,
        "cursor": cursor,
    }


class SignalsResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        recency: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        q: Optional[str] = None,
        stages: Optional[Sequence[str]] = None,
        min_geoint_level: Optional[int] = None,
        min_publishers: Optional[int] = None,
        min_independent_sources: Optional[int] = None,
        markets: Optional[Sequence[str]] = None,
        placement: Optional[str] = None,
            linked_to: Optional[str] = None,
            min_impact: Optional[int] = None,
            reach: Optional[Sequence[str]] = None,
            threat_vector: Optional[Sequence[str]] = None,
            confirmation: Optional[Sequence[str]] = None,
            observable_from_orbit: Optional[bool] = None,
            sequences_only: Optional[bool] = None,
            countries: Optional[Sequence[str]] = None,
        watch_id: Optional[str] = None,
        sort: Optional[str] = None,
        updated_since: Optional[str] = None,
        as_of: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> SignalsPage:
        """Fetch one page of signals (metered by the rows returned; ``meta.tokens.charged`` is the cost).

        The filters are the app's, with the same choices — the API accepts nothing the app
        does not offer, and a retired parameter is refused (400) with its replacement named.

        The Watchfloor's filters:

        - ``start_date`` / ``end_date``: the date range, ``YYYY-MM-DD`` (UTC), end inclusive.
          Give both or neither. The window returns events whose reporting period (first to
          latest report) overlaps it, so an event that began in the window and kept being
          reported afterwards is included (``meta.window_basis``; events last reported after
          the latest day your plan can read are left out).
        - ``recency``: the time window when no date range is given — last reported in the
          last ``"15m"``, ``"1h"`` or ``"24h"`` (default ``"24h"``). ``15m`` and ``1h`` need
          real-time; without it the 24 hours to the end of the latest readable day are used
          and ``meta.filter_clamp`` says so.
        - ``q``: search over title, summary, place, country and category — every word must
          match, ``"two words"`` keeps the order, ``-word`` excludes, ``a OR b`` (uppercase
          ``OR``) matches either.
        - ``categories``, ``markets``. Events made from a measurement or an official record
          have categories of their own: ``"thermal_anomaly"`` (heat sources measured by
          satellite), ``"transit_anomaly"`` (ship transits or port calls far from their recent
          level), ``"nightlight_anomaly"`` (city night lights below half of their usual level),
          ``"so2_anomaly"`` (sulfur dioxide above background around a volcano),
          ``"quake_exposure"`` (an earthquake with registered facilities within a set distance),
          ``"cyclone_exposure"`` (registered places inside a cyclone's forecast wind
          radii) and ``"facility_heat_change"`` (a facility or persistent heat source that
          Sentinel-2 measured far above its own usual level). They carry ``measured=True`` and
          ``measured_kind``; each has a reader that returns the values
          (``client.thermal_anomalies`` … ``client.facility_heat_changes``).
        - ``stages``: how finely the place is established (``reported`` = country or
          province only / ``localized`` = town or city / ``pinpointed`` = street block or
          facility).
        - ``min_geoint_level``: Delta GEOINT score (``geoint_level``, 1-5) at least ``3``, ``4``
          or ``5``. Events with no level are left out. Replaced ``min_severity_band`` in 6.0.0.
        - ``min_publishers``: carried by at least ``2``, ``3`` or ``5`` distinct outlets, with
          reprints of the same story not collapsed — breadth of carriage, not independent
          sources (``reporting.accounting.independent_source_count`` counts those).
        - ``min_independent_sources``: at least ``2``, ``3`` or ``5`` independent sources
          (``reporting.accounting.independent_source_count``) — reports that repeat one statement
          by one agency or party count once. Events whose sources have not been counted yet
          (``None`` — most events last reported before 2026-12-08) are left out;
          ``meta.dropped_by_independent_sources_count`` says how many.
        - ``placement``: Location — ``"all"`` (default), ``"map"`` (precise enough to draw as
          a point) or ``"list"`` (placed only to a country or province).
        - ``sort``: ``"latest"`` (default), ``"oldest"`` or ``"geoint"`` (imaging value: observable from orbit, then
          ``geoint_level``, then the Impact level; plans
          that include it only — otherwise ``"latest"`` is used and
          ``meta.filter_clamp`` says so).

        The app's Map uses the same filters as the Watchfloor (since 2.0.0). ``observable``,
        ``sensors``, ``collection_levels`` and ``escalation_trends`` were removed with the Map's
        own filters; read ``collection.sensor`` / ``collection.level`` / ``escalation_trend``
        on each signal instead (``observable_from_orbit`` replaces the old ``observable``).

        ``linked_to``: the Watchfloor's "Filter to these events" on a connector — only events
        that share one stored connector: ``"facility:<entity_id>"`` (from
        ``entities.search`` or ``entities.related_events``), ``"place:<place_key>"`` (from
        ``entities.related_events``), ``"actor:<name>"`` (a name in a signal's ``actors``,
        case-insensitive), ``"measured:any"`` (reports with a measurement recorded at the same
        place — the Watchfloor's "Measured at the same place" filter) or
        ``"measured:<event_id>"`` (the reports at the place of one measured event).
        It needs a plan that includes it; without it the filter is not applied and
        ``meta.filter_clamp`` lists ``linked_to`` with the plan that opens it in
        ``required_plans``.

        The Watchfloor filters added on 2026-10-17 (they need a plan with event filters, except
        ``sequences_only``, which is on every plan):

        - ``min_impact``: the Delta Impact Scale level at least ``1``–``5``; events with no
          reported figure (no level) are left out.
        - ``reach``: ``"local"``, ``"regional"``, ``"international"``.
        - ``threat_vector``: ``"aerial"``, ``"ground"``, ``"maritime"``, ``"cyber"``,
          ``"economic"``, ``"political"``.
        - ``confirmation``: ``"reported"``, ``"claimed"`` (only the side said to have done it
          says so), ``"disputed"``.
        - ``observable_from_orbit``: only events satellite imagery can show.
        - ``sequences_only``: only the events that bring together several separate incidents
          (each incident is its own event in the default list).

        ``countries`` (added 2026-10-23, needs a plan with event filters): ISO 3166-1 alpha-2
        codes (``"UA"``) or English country names (``"Ukraine"``), case-insensitive, at most 30.
        A code or a known name matches every spelling of that country; a name with no code
        (``"Kosovo"``) matches as written. Events with no country are left out.

        ``watch_id``: the Watchfloor's "Near my places" for one place — only events linked to
        this watch (an id from ``watches.list``), the same up-to-100 most recent events the
        Watchlist shows for that place, area or event. The window and the other filters still
        apply. Another account's watch, or an unknown id, is a 404.
        ``meta.watch_linked_events`` says how many events the watch links.

        ``updated_since``: differential sync — only signals refolded at/after this ISO 8601
        timestamp. Narrows the window rather than replacing it; signals carry
        ``last_updated_at``.

        ``as_of``: the Watchfloor's "As of" — replay the list as it stood at this ISO 8601
        date-time (with a time zone, e.g. ``"2026-11-08T12:00:00Z"``). ``stage``,
        ``location_level``, ``reporting.member_count`` and the point (``lat`` / ``lng``) are the
        values at that time (``as_of_point`` says where the point came from). So that a later
        value is never read as known then, ``first_reported_at`` / ``last_reported_at`` /
        ``occurred_at`` / ``localized_at`` are ``None`` when later than ``as_of`` and
        ``development_count`` is always ``None`` (named in the row's ``as_of_withheld``;
        ``developments.thread(id, as_of=...)`` gives the changes recorded by then), and
        ``reporting.distinct_hosts`` keeps today's value when reports joined after ``as_of``, and
        so do ``title`` and ``summary`` (they may have been rewritten from those later reports) —
        named in ``as_of_today_values``. Everything else (casualties, place name) is today's value. With ``as_of`` the window keeps events whose reporting (first to
        latest report) overlaps it and that existed by then; events created later are left out.
        Without a date range the window is the ``as_of`` day and the day before. Needs the date
        range on the plan (``PermissionDeniedError`` without it); ``meta.as_of_note`` says the rule.

        Plan-dependent: filters beyond category on the Watchfloor (``q``, ``stages``,
        ``min_geoint_level``, ``min_publishers``, ``min_independent_sources``, ``markets``,
        ``placement``) need a plan
        with event filters (not Free), and ``linked_to`` and ``sort="geoint"`` a plan that
        includes each. Without them they are not applied, and
        ``meta.filter_clamp`` lists the ones dropped — the same rule as the Watchfloor.
        On the rows, ``plan_lock`` names what the plan withholds and
        ``plan_lock["section_plans"]`` the plan that opens each part.

        To read every signal in a window, use :meth:`iterate` — it follows
        ``meta.next_cursor`` across pages (each page is metered).
        """
        params = _list_params(
            bbox=bbox,
            start_date=start_date,
            end_date=end_date,
            recency=recency,
            categories=categories,
            q=q,
            stages=stages,
            min_geoint_level=min_geoint_level,
            min_publishers=min_publishers,
            min_independent_sources=min_independent_sources,
            markets=markets,
            placement=placement,
            linked_to=linked_to,
            min_impact=min_impact,
            reach=reach,
            threat_vector=threat_vector,
            confirmation=confirmation,
            observable_from_orbit=observable_from_orbit,
            sequences_only=sequences_only,
            countries=countries,
            watch_id=watch_id,
            sort=sort,
            updated_since=updated_since,
            as_of=as_of,
            limit=limit,
            cursor=cursor,
        )
        data = self._client._request("GET", _SIGNALS, params=params)
        return SignalsPage.model_validate(data)

    def get(self, id: str) -> Signal:
        """Fetch a single signal by its id (a UUID).

        ``id`` is the ``id`` from a :meth:`list` result. An id that has since
        been folded into another event resolves to that event. Metered:
        ``apiSignalById`` tokens; 404 when the id does not exist.
        """
        data = self._client._request("GET", f"{_SIGNALS}/{id}")
        return Signal.model_validate(data["signal"])

    def route_check(
        self,
        voyages: Sequence[Mapping[str, Any]],
        *,
        buffer_km: Optional[float] = None,
        lookback_hours: Optional[float] = None,
        categories: Optional[Sequence[str]] = None,
    ) -> RouteCheckResult:
        body = _route_check_body(voyages, buffer_km, lookback_hours, categories)
        data = self._client._request("POST", _ROUTE_CHECK, json=body)
        return RouteCheckResult.model_validate(data)

    route_check.__doc__ = _ROUTE_CHECK_DOC

    def iterate(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        recency: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        q: Optional[str] = None,
        stages: Optional[Sequence[str]] = None,
        min_geoint_level: Optional[int] = None,
        min_publishers: Optional[int] = None,
        min_independent_sources: Optional[int] = None,
        markets: Optional[Sequence[str]] = None,
        placement: Optional[str] = None,
            linked_to: Optional[str] = None,
            min_impact: Optional[int] = None,
            reach: Optional[Sequence[str]] = None,
            threat_vector: Optional[Sequence[str]] = None,
            confirmation: Optional[Sequence[str]] = None,
            observable_from_orbit: Optional[bool] = None,
            sequences_only: Optional[bool] = None,
            countries: Optional[Sequence[str]] = None,
        watch_id: Optional[str] = None,
        sort: Optional[str] = None,
        updated_since: Optional[str] = None,
        as_of: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Iterator[Signal]:
        """Iterate over every signal across pages, following the cursor.

        Takes the same filters as :meth:`list`. Each page is a separately-metered
        request — the cost scales with the number of pages fetched.
        """
        cursor: Optional[str] = None
        while True:
            page = self.list(
                bbox=bbox,
                start_date=start_date,
                end_date=end_date,
                recency=recency,
                categories=categories,
                q=q,
                stages=stages,
                min_geoint_level=min_geoint_level,
                min_publishers=min_publishers,
                min_independent_sources=min_independent_sources,
                markets=markets,
                placement=placement,
                    linked_to=linked_to,
                    min_impact=min_impact,
                    reach=reach,
                    threat_vector=threat_vector,
                    confirmation=confirmation,
                    observable_from_orbit=observable_from_orbit,
                    sequences_only=sequences_only,
                    countries=countries,
                watch_id=watch_id,
                sort=sort,
                updated_since=updated_since,
                as_of=as_of,
                limit=limit,
                cursor=cursor,
            )
            yield from page.signals
            if not page.meta.has_more or not page.meta.next_cursor:
                return
            cursor = page.meta.next_cursor


class AsyncSignalsResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        recency: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        q: Optional[str] = None,
        stages: Optional[Sequence[str]] = None,
        min_geoint_level: Optional[int] = None,
        min_publishers: Optional[int] = None,
        min_independent_sources: Optional[int] = None,
        markets: Optional[Sequence[str]] = None,
        placement: Optional[str] = None,
            linked_to: Optional[str] = None,
            min_impact: Optional[int] = None,
            reach: Optional[Sequence[str]] = None,
            threat_vector: Optional[Sequence[str]] = None,
            confirmation: Optional[Sequence[str]] = None,
            observable_from_orbit: Optional[bool] = None,
            sequences_only: Optional[bool] = None,
            countries: Optional[Sequence[str]] = None,
        watch_id: Optional[str] = None,
        sort: Optional[str] = None,
        updated_since: Optional[str] = None,
        as_of: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: Optional[str] = None,
    ) -> SignalsPage:
        """See :meth:`SignalsResource.list`."""
        params = _list_params(
            bbox=bbox,
            start_date=start_date,
            end_date=end_date,
            recency=recency,
            categories=categories,
            q=q,
            stages=stages,
            min_geoint_level=min_geoint_level,
            min_publishers=min_publishers,
            min_independent_sources=min_independent_sources,
            markets=markets,
            placement=placement,
            linked_to=linked_to,
            min_impact=min_impact,
            reach=reach,
            threat_vector=threat_vector,
            confirmation=confirmation,
            observable_from_orbit=observable_from_orbit,
            sequences_only=sequences_only,
            countries=countries,
            watch_id=watch_id,
            sort=sort,
            updated_since=updated_since,
            as_of=as_of,
            limit=limit,
            cursor=cursor,
        )
        data = await self._client._request("GET", _SIGNALS, params=params)
        return SignalsPage.model_validate(data)

    async def get(self, id: str) -> Signal:
        """Fetch a single signal by its id (a UUID).

        ``id`` is the ``id`` from a :meth:`list` result. An id that has since
        been folded into another event resolves to that event. Metered:
        ``apiSignalById`` tokens; 404 when the id does not exist.
        """
        data = await self._client._request("GET", f"{_SIGNALS}/{id}")
        return Signal.model_validate(data["signal"])

    async def route_check(
        self,
        voyages: Sequence[Mapping[str, Any]],
        *,
        buffer_km: Optional[float] = None,
        lookback_hours: Optional[float] = None,
        categories: Optional[Sequence[str]] = None,
    ) -> RouteCheckResult:
        body = _route_check_body(voyages, buffer_km, lookback_hours, categories)
        data = await self._client._request("POST", _ROUTE_CHECK, json=body)
        return RouteCheckResult.model_validate(data)

    route_check.__doc__ = _ROUTE_CHECK_DOC

    async def iterate(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        recency: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        q: Optional[str] = None,
        stages: Optional[Sequence[str]] = None,
        min_geoint_level: Optional[int] = None,
        min_publishers: Optional[int] = None,
        min_independent_sources: Optional[int] = None,
        markets: Optional[Sequence[str]] = None,
        placement: Optional[str] = None,
            linked_to: Optional[str] = None,
            min_impact: Optional[int] = None,
            reach: Optional[Sequence[str]] = None,
            threat_vector: Optional[Sequence[str]] = None,
            confirmation: Optional[Sequence[str]] = None,
            observable_from_orbit: Optional[bool] = None,
            sequences_only: Optional[bool] = None,
            countries: Optional[Sequence[str]] = None,
        watch_id: Optional[str] = None,
        sort: Optional[str] = None,
        updated_since: Optional[str] = None,
        as_of: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> AsyncIterator[Signal]:
        """See :meth:`SignalsResource.iterate`."""
        cursor: Optional[str] = None
        while True:
            page = await self.list(
                bbox=bbox,
                start_date=start_date,
                end_date=end_date,
                recency=recency,
                categories=categories,
                q=q,
                stages=stages,
                min_geoint_level=min_geoint_level,
                min_publishers=min_publishers,
                min_independent_sources=min_independent_sources,
                markets=markets,
                placement=placement,
                    linked_to=linked_to,
                    min_impact=min_impact,
                    reach=reach,
                    threat_vector=threat_vector,
                    confirmation=confirmation,
                    observable_from_orbit=observable_from_orbit,
                    sequences_only=sequences_only,
                    countries=countries,
                watch_id=watch_id,
                sort=sort,
                updated_since=updated_since,
                as_of=as_of,
                limit=limit,
                cursor=cursor,
            )
            for signal in page.signals:
                yield signal
            if not page.meta.has_more or not page.meta.next_cursor:
                return
            cursor = page.meta.next_cursor
