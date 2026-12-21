"""Developments resource: what CHANGED, and the full history of one event.

Polling ``signals.list`` and diffing the ids finds new REPORTING, which is a different
thing from new events: a 2025 attack re-reported in 2026 with a fresh attribution is
indistinguishable from a fresh attack. ``developments.list`` returns changes as changes —
each with what the value was and what it became — labelled ``world`` (the event's own
state moved) or ``measurement`` (what we can now see moved).

``developments.thread`` returns one event end to end. ``occurred_at`` is when it HAPPENED,
and ``occurred_at_basis`` distinguishes "an article stated it", "no article states it" and
"never measured" — three different things a single null would hide.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Sequence

if TYPE_CHECKING:
    from ..client import AsyncClient, Client

_DEVELOPMENTS = "/api/v1/developments"
_EVENTS = "/api/v1/events"


def _thread_path(event_id: str) -> str:
    return f"{_EVENTS}/{event_id}/thread"


def _params(
    bbox: Optional[Sequence[float]],
    start_date: Optional[str],
    end_date: Optional[str],
    categories: Optional[Sequence[str]],
    axes: Optional[Sequence[str]],
    include_member_count: Optional[bool],
    offset: Optional[int],
    notable_only: Optional[bool],
    limit: Optional[int],
    since: Optional[str] = None,
    until: Optional[str] = None,
) -> dict[str, Any]:
    return {
        "bbox": ",".join(str(v) for v in bbox) if bbox else None,
        "start_date": start_date,
        "end_date": end_date,
        "since": since,
        "until": until,
        "categories": ",".join(categories) if categories else None,
        "axes": ",".join(axes) if axes else None,
        "include_member_count": include_member_count,
        "offset": offset,
        "notable_only": notable_only,
        "limit": limit,
    }


class DevelopmentsResource:
    def __init__(self, client: "Client") -> None:
        self._client = client

    def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        axes: Optional[Sequence[str]] = None,
        include_member_count: Optional[bool] = None,
        offset: Optional[int] = None,
        notable_only: Optional[bool] = None,
        limit: Optional[int] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
    ) -> dict[str, Any]:
        """What changed about the events in an area (metered like ``signals.list``).

        ``start_date`` / ``end_date`` (``YYYY-MM-DD``, end inclusive) are the app's date range;
        give both, or neither for today. The plan's history window bounds it.

        ``since`` (ISO 8601 with its offset, e.g. ``"2026-11-09T09:00:00Z"``) returns only the
        changes observed after that time — the time of your previous report, for example. Use it
        instead of ``start_date``; the window then runs from that UTC day to ``end_date`` (default
        today), and the plan's window bounds it as usual.

        ``until`` (ISO 8601 with its offset, e.g. ``"2026-11-11T08:30:00+09:00"``) returns only the
        changes observed up to that time — what was visible at a handover, for example. Use it
        instead of ``end_date``; the window then ends on that UTC day and starts at ``start_date``
        or ``since`` (or covers that day alone).

        ``notable_only`` defaults to True server-side: a change feed is not a log. Pass
        False for the full ledger, including changes judged too minor to notify on.
        An unknown ``axes`` value, or an axis whose changes are not recorded (such as
        ``escalation_trend``), is a 400, never a silent empty result — a zero-row answer
        would read as "nothing happened". An axis that is recorded but never marked
        notable (``targets_named``, ``member_count``) returns nothing under the default
        ``notable_only=True``; ``meta["axes_never_notable"]`` names it — read it with
        ``notable_only=False``.

        Each development says which ``axis`` moved and is labelled ``world`` (the event itself
        moved) or ``measurement`` (what we can now see moved). The window filters on when the
        CHANGE was observed, so a change to an older event is returned.

        ``include_member_count`` defaults to False: "one more report arrived" says nothing new
        about the event, and including it puts every followed-up story in today's changes.
        """
        params = _params(
            bbox,
            start_date,
            end_date,
            categories,
            axes,
            include_member_count,
            offset,
            notable_only,
            limit,
            since,
            until,
        )
        return self._client._request("GET", _DEVELOPMENTS, params=params)

    def thread(self, event_id: str, *, as_of: Optional[str] = None) -> dict[str, Any]:
        """One event end to end: state, timeline, and every source behind it (free).

        ``as_of``: read the event as it stood at this ISO 8601 date-time with a time zone
        (e.g. ``"2026-11-29T00:00:00Z"``) — for a report written at a past time. The stage,
        place, point, report and outlet counts, report times, sources and timeline are as
        they stood then; the title, summary, casualties and other facts are today's values
        (``result["as_of_note"]`` says exactly which). ``result["as_of_today_values"]`` lists
        fields that could not be recounted. Needs the date range on the plan
        (``PermissionDeniedError`` without it); an event first recorded after ``as_of`` is
        ``NotFoundError``.

        ``result["sequence"]`` (``None`` for most events): an event made of several
        separate incidents lists them in ``sequence["children"]`` (date, place, casualties,
        report count); an incident lists the event it belongs to in ``sequence["parents"]``
        and the other incidents in ``sequence["siblings"]``. Read any of them with ``thread``.

        ``result["canonical_event"]["targets"]``: each named target (a road, a bridge, a
        facility) with ``named_in`` (the report that first named it) and ``condition`` (the
        report that stated its condition). Each source reference carries ``url``,
        ``reported_at`` and ``title`` (the headline from ``result["sources"]``; ``None`` when
        that report is not listed there).

        ``result["canonical_event"]["reporting"]["by_source_kind"]``: the records folded into
        the event counted by kind of source — ``news``, ``official_advisory`` (an official
        advisory feed such as aviation volcanic ash advisories), ``official_release``,
        ``measurement`` and ``other`` — each with ``reports``, ``sources`` and ``feed_names``.
        ``member_count`` counts all of them; only ``news`` is news reporting. ``None`` when the
        record list is withheld.

        ``result["canonical_event"]["reporting"]["accounting"]``: how the reporting counts —
        ``independent_source_count`` (independent origins: reports copying one statement by
        one agency or party count once), ``publisher_count``, ``unique_content_count``,
        ``primary_source_count``, ``official_source_count``, ``measurement_source_count``,
        ``basis`` (``"complete"`` or ``"partial"``; with ``"partial"`` the counts that depend
        on who was speaking are ``None``) and ``primary_sources``. The same shape as
        ``Signal.reporting.accounting``. ``None`` when not counted yet or withheld by plan.

        ``result["canonical_event"]["official_reports"]``: official maritime security centres
        (``"UKMTO"``, ``"JMIC"``) that the reports cite as having reported the event —
        ``agency``, ``agency_name``, ``references`` (the warning number when a report quotes
        one; most do not), ``first_cited_at`` and ``citing_reports``. A report, NOT a
        confirmation of what happened or who did it. Empty when no report cites one (and on a
        plan without the full event detail).

        ``result["measured_same_place"]``: measurements recorded at the same place close in
        time (or, for a measured event, the reports there) — never a confirmation. ``None``
        when they could not be read.

        ``result["rfi_ships"]``: for a C-band radio interference event, Sentinel-1 ship
        detection run once on the sea part of the interference band in the same image —
        ``status`` (``"detected"``, ``"rejected"``, ``"failed"``), ``ship_count``, ``ships``
        (``lat``, ``lng``, ``area_m2`` — detected pixel area, not a length — and
        ``intensity_db``, brightest first), ``scene_id``, ``observed_at``, ``bbox`` (one window
        of at most 4,000 km²), ``caveats`` and ``note``. A ship in the band is NOT shown to be
        the source of the interference. Only ``status`` and ``ship_count`` on a plan without
        the measurement detail (``withheld``). ``None`` when not attached (also while the
        check is not turned on for the server).

        ``result["river_gauges"]``: for a U.S. flood event, the USGS stream gauges near the
        event point still recording level or discharge (``site_number``, ``name``,
        ``distance_km``, ``name_matches``, ``url`` — the gauge page where the level is read; no
        readings). ``None`` when not looked up; ``status == "unavailable"`` when the lookup failed.

        ``result["declarations"]``: for a U.S. natural disaster event, the FEMA disaster
        declarations (DR / EM / FM) for the counties at and around the event point whose
        incident period overlaps the event — ``counties`` checked, ``declarations`` (``id``,
        ``type``, ``title``, ``designated``, ``statewide``, ``url``) and ``source`` (``query_url``,
        ``retrieved_at``, ``last_refresh``). ``not_checked`` names what was not looked up (state
        emergency declarations, NFIP, state insurance bulletins, PCS). ``None`` when not looked
        up; ``status == "unavailable"`` when the lookup failed.

        ``result["official_alerts"]``: for a U.S., Canadian or Japanese natural disaster event,
        the national weather service's alerts for the event area as the agency issued them
        (``source`` ``nws``: zones containing the point, about the past 7 days; ``eccc``:
        regions within ``radius_km``, alerts stored from the agency's CAP feed in the event
        window — ``history`` ``past_days`` — or, where none were stored, alerts in force when
        retrieved — ``in_force_only``) — ``alerts`` (``id``,
        ``first_id``, ``name``, ``headline``, ``state``, ``areas``, ``url``), ``checked_window``,
        ``history`` and ``not_checked`` (provincial or state agencies, other countries'
        agencies, marine advisories, the alert text). Japan (``source`` ``jma``): JMA volcano
        information within 30 km (``issuances[].plume``: direction and height in observation
        reports on eruptions; ``issuances[].ash_forecast``: direction and distance per period in
        ash forecasts), weather warnings and advisories for the municipality matched
        from the place name (``place_match``; ``issuances[].status`` as JMA issued it) and
        typhoon information within 500 km (``typhoon``). ``None`` when not looked up;
        ``status == "outside_retention"`` when the event is older than the source keeps;
        ``status == "unavailable"`` when the lookup failed.

        ``result["copernicus_ems"]``: for a natural disaster event in any country (and an accident
        or infrastructure event whose title reports a non-attack explosion), the Copernicus
        EMS Rapid Mapping activations whose mapped area contains the event point or lies within
        ``near_km`` — ``activations`` (``code`` such as ``EMSR935``, ``name``, ``match``,
        ``distance_km``, ``areas``, ``extent_available``, ``products`` with ``kind``, ``produced``,
        ``reason`` and ``download_url``, ``url`` the activation page, ``charter``), ``window`` and
        ``source``. An empty list means no public activation is known for that place and time;
        the extent polygons are not returned. ``not_checked`` names restricted and Charter-only
        activations, national agencies' maps and Global Flood Monitoring. ``None`` when not looked
        up; ``status == "unavailable"`` when the lookup failed.

        ``result["disaster_charter"]``: for a natural disaster event whose country and kind of
        hazard are known (or an accident or infrastructure event whose title reports a non-attack
        explosion, hazard ``"explosion"``), the International Charter Space and Major Disasters activations for the
        same country and a compatible hazard at that time — ``activations`` (``id``, ``title``,
        ``types``, ``location``, ``activated_at``, ``status``, ``requestor``, ``match`` (always
        ``"same_country_hazard_time"``: matched by country, not area), ``products_count``,
        ``products`` with ``title`` and ``date``, ``url`` the activation page), ``country``,
        ``hazards``, ``window``, ``window_clipped`` and ``source``. An empty list means none was
        listed for that country, hazard and time. ``not_checked`` names the activation area,
        Sentinel Asia, national tasking and open-data releases. ``None`` when not looked up;
        ``status == "unavailable"`` when the lookup failed.

        ``result["jma_quake"]``: for an earthquake event in Japan with a point, the Japan
        Meteorological Agency earthquakes whose origin time is within 24 hours of the event window
        start, whose hypocentre is within 300 km and whose magnitude is within 0.7 of the title's
        (M4.0 or larger when the title states none) — ``quakes`` (``event_id`` the JMA EventID,
        ``origin_time``, ``hypocenter``, ``magnitude``, ``distance_km``, ``match``,
        ``intensity_url`` the latest JMA information listing each municipality's seismic
        intensity by 7-digit code, ``information`` every JMA information for the earthquake),
        ``lookup`` (``jma_city_code`` for the event's own municipality, when its place name matched
        one), ``window``, ``window_clipped`` and ``source``. Seismic intensities are not copied.
        ``None`` when not looked up; ``status == "unavailable"`` when the lookup failed.

        ``result["emergency_imagery"]``: for a natural disaster event whose title names a storm,
        the NOAA National Geodetic Survey emergency response aerial imagery pages for the same
        storm name and year — ``pages`` (``title``, ``year``, ``storm_name``, ``url`` the storm
        page, ``match`` (always ``"storm_name_year"``: the page covers the storm, not this event),
        ``flights`` with ``dates``, ``flights`` and ``browse_url`` from NOAA's open data bucket, or
        ``None`` when not read), ``storm_names``, ``years``, ``license`` (the NOAA open-data terms
        as stated) and ``source``. An empty list means no page was listed for that storm name and
        year. ``not_checked`` names the area flown, unnamed events, commercial open data and other
        agencies' imagery. ``None`` when not looked up; ``status == "unavailable"`` when the
        lookup failed.

        ``result["open_data"]``: for the same events as ``copernicus_ems``, the commercial
        open-data imagery releases of the Vantor Open Data Program (formerly Maxar Open Data)
        whose release areas contain the event point or lie within ``near_km`` of it and whose
        event date falls near the event window — ``releases`` (``id``, ``title``, ``event_date``,
        ``imagery_from``, ``imagery_to``, ``match`` (``"inside_area"`` or ``"near_area"``: matched
        by the release's area boxes, not by each image), ``distance_km``, ``areas``, ``url`` the
        STAC collection, ``browse_url``, ``license``), ``program`` (``name``, ``url``,
        ``activation`` and ``license`` with ``id`` ``"CC-BY-NC-4.0"`` and ``who_can_use``:
        non-commercial use with attribution), ``window`` and ``source``. An empty list means no
        release was listed for that place and time when checked. ``not_checked`` names other
        operators' programs, image footprints and releases after the check. ``None`` when not
        looked up; ``status == "unavailable"`` when the catalog could not be read.

        ``result["road_inventory"]``: for a U.S. natural disaster event with a point, the bridges
        and road sections within ``radius_km`` (5 km) of the event point as the Federal Highway
        Administration recorded them — ``bridges`` from the National Bridge Inventory
        (``structure_number``, ``state``, ``facility_carried``, ``feature_intersected``,
        ``owner``, ``maintenance``, ``functional_class`` with ``code``, ``label`` and ``area``,
        ``nhs``, ``year_built``, ``distance_km``, ``named_in_reporting``, ``record_url``) and
        ``roads`` from the Highway Performance Monitoring System (``route_id``, ``name``,
        ``f_system``, ``ownership``, ``area``, ``urban_code``, ``nhs``, ``data_year``,
        ``distance_km``, ``named_in_reporting``, ``record_url``), with ``bridges_in_radius``,
        ``roads_in_radius``, ``roads_unavailable_states`` and ``source`` (layers, versions and
        when checked). The point is the event point, not a damage site; which program (FHWA
        Emergency Relief or FEMA Public Assistance) applies is not stated (``not_checked``).
        ``None`` when not looked up; ``status == "unavailable"`` when the lookup failed.

        ``result["outage_lists"]``: when the reporting names a power utility as affected
        (BC Hydro, Chubu Electric Power Grid), where its outage list is — ``lists`` (``utility``,
        ``url``, ``lookup_key`` (``"municipality"``), ``list_language``, ``basis``, ``named_as``,
        ``region``) — and ``lookup_values``, this event's place names to look the list up by
        (``lookup_values_withheld`` when the plan withholds places). ``basis == "service_region"``
        is an estimate: no utility is named, but the place is in a prefecture wholly inside the
        utility's service area (``region``); another utility may serve the place. The list itself
        is not read. ``None`` when neither applies.

        ``result["emergency_orders"]``: when the reporting mentions an evacuation order or
        alert, shelter-in-place, state of emergency, curfew, closure, boil-water or
        do-not-drink advisory, or water outage — ``mentions`` (``kind``, ``phase``
        (``"in_effect"`` / ``"lifted"``), ``stated_in``, ``about``, ``issuer_named``,
        ``source``), ``spans`` per kind (``status``, ``first_reported_in_effect``,
        ``last_reported_in_effect``, ``first_reported_lifted`` — report times, not the
        order's own times) and ``official_pages`` (B.C. only: EmergencyInfoBC ``url``,
        ``map_url``, ``active_only``; empty elsewhere). A mention is what an article
        said, not a confirmation; the page is not read. ``mentions_withheld`` names the
        sections not read on this plan. ``None`` when nothing was mentioned.

        ``result["jwc_listed_areas"]``: whether the event point falls in the Joint War
        Committee Listed Areas (war risk notification) — ``circular`` (``reference``,
        ``date``, ``url``, ``listing_url``, ``checked_on``), ``status`` (``"inside"`` /
        ``"outside"`` / ``"check_line"``) and ``matches`` (``area``, ``basis``
        (``"named_country"`` / ``"defined_waters"`` / ``"inland_waters"``), ``status``,
        ``reason``), with ``not_checked``. ``check_line`` means the point is too near a
        line or coast to say; rates and cover are not given. ``None`` when the plan
        withholds places or the event has neither a point nor a named country.

        ``result["admin_code"]`` (Japanese events): the local government code (MIC
        全国地方公共団体コード) of the municipality or prefecture the place name names —
        ``status`` (``"matched"`` / ``"ambiguous"`` / ``"unconfirmed"`` / ``"no_match"``),
        ``municipality`` (``code`` with the check digit, ``code5``, ``name_ja``, ``kind``,
        ``prefecture_code``, ``prefecture_ja``) when matched, ``candidates`` otherwise, and
        ``table`` (``version``, ``url``, ``license``). Matched by name, not by the point.
        ``None`` outside Japan, without a place name, or when the plan withholds places.

        ``result["named_area"]``: the places the reporting named, with their points —
        ``places`` (``name``, ``lat``, ``lng``, ``level``, ``distance_km`` from the event
        point, ``estimated``, ``corroborated``), ``regions`` (named states, provinces or
        districts: ``name``, ``bbox`` of the whole region, ``estimated``, ``corroborated``),
        ``bbox`` (``[west, south, east, north]``
        around the corroborated places, regions and the event point, or ``None``) and
        ``unplaced_places`` (named, no point). The event's ``lat``/``lng`` is one
        representative point; the box is where the named places are, not a measured
        damage area. ``corroborated`` is false for a place that stands more than 300 km
        from the event point and every other named place — it may be a different place of
        the same name — and always false when ``estimated`` is true. With ``as_of`` the named
        places are today's, while ``distance_km``, ``corroborated`` and ``bbox`` are measured
        from the event point as of that time. ``None`` when no place was named or the plan
        withholds places.

        ``result["reporting_scope"]`` (news-based events): which news sources the event
        could have come from — the same dict as ``meta.reporting_scope`` on
        ``client.signals.list`` (``sources``, ``translated_language_names``,
        ``fetch_health`` — how many enabled sources were actually fetched in the last
        24 hours —, ``coverage_note``, ``absence_note``). The local-language media of most countries
        are not collected, so an event carried by few or only foreign outlets is not
        evidence that local media are silent. ``None`` for measured events.

        ``result["time_window"]``: the time range copied from stored times — ``this_event``
        (first and last report, merged reports included), ``with_related`` (adding the
        events recorded as related, which were kept as separate events), ``measurements`` at
        the same place, and ``span`` (earliest to latest). ``began`` is the stated occurrence
        time with ``reads_as``: ``"storm_named"`` for a named storm (about when it formed or was
        named, not landfall), ``"first_advisory"`` for an event made only of aviation volcanic-ash
        advisories (when Delta first received an advisory, not when the eruption began), otherwise
        ``"stated"``. No policy or clause is applied;
        ``withheld`` names the parts not shown on the key owner's plan.
        """
        params = {"as_of": as_of} if as_of is not None else None
        return self._client._request("GET", _thread_path(event_id), params=params)


class AsyncDevelopmentsResource:
    def __init__(self, client: "AsyncClient") -> None:
        self._client = client

    async def list(
        self,
        *,
        bbox: Optional[Sequence[float]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        categories: Optional[Sequence[str]] = None,
        axes: Optional[Sequence[str]] = None,
        include_member_count: Optional[bool] = None,
        offset: Optional[int] = None,
        notable_only: Optional[bool] = None,
        limit: Optional[int] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
    ) -> dict[str, Any]:
        params = _params(
            bbox,
            start_date,
            end_date,
            categories,
            axes,
            include_member_count,
            offset,
            notable_only,
            limit,
            since,
            until,
        )
        return await self._client._request("GET", _DEVELOPMENTS, params=params)

    async def thread(self, event_id: str, *, as_of: Optional[str] = None) -> dict[str, Any]:
        """One event end to end (free). For ``sequence`` and ``as_of`` see ``DevelopmentsResource.thread``."""
        params = {"as_of": as_of} if as_of is not None else None
        return await self._client._request("GET", _thread_path(event_id), params=params)
