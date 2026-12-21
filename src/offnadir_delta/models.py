"""Typed response models.

Every model sets ``extra="allow"`` because the API's public field contract is
**additive-only**: the server may add new fields at any time, and an older SDK
must not break when it sees them. Access newly-added fields via ``model_extra``
or upgrade the SDK to get typed attributes.
"""

from __future__ import annotations

from typing import Any, Dict, Iterator, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class TokenInfo(_Model):
    """Token accounting returned by metered endpoints.

    Both are floats. ``charged`` was typed ``int`` until 2026-08-14, when
    ``POST /api/v1/index-series`` became the first endpoint to return a fractional charge —
    it bills per scene measured at 0.5 each, so a three-scene series charges 1.5 and the
    model rejected its own server's response. Whole-number charges still parse unchanged.
    """

    charged: float
    remaining: Optional[float] = None
    #: The period's allowance, and how much of it was used before and after this call.
    allocation: Optional[float] = None
    used_before: Optional[float] = None
    used_after: Optional[float] = None
    #: True when a stored answer was returned without a new charge.
    cached: Optional[bool] = None
    #: ``charged``, ``cached`` or ``pending``.
    charge_status: Optional[str] = None
    charge_reason: Optional[str] = None
    #: Analyst runs only: the ceiling fixed when the run was accepted.
    maximum_promised: Optional[float] = None


class Casualties(_Model):
    """Reported casualties, with what the numbers rest on.

    ``disputed`` means reports disagree. The API does not average them — a disagreement
    is information, and averaging it away hides the one thing a reader needs to know.
    """

    killed: Optional[int] = None
    injured: Optional[int] = None
    basis: Optional[str] = None
    disputed: bool = False


class TargetEffect(_Model):
    """The condition of one named target, as the latest report describing that site states it.

    Only sites a report describes individually appear — a site with no entry has no stated
    condition, which is not the same as undamaged. ``disputed`` means another report states a
    different condition; the value is still the latest report's.
    """

    name: Optional[str] = None
    status: Optional[str] = None
    note: Optional[str] = None
    disputed: bool = False


class ReportingAccounting(_Model):
    """How the reporting behind one event counts (``Signal.reporting.accounting``).

    ``independent_source_count`` is the number of independent origins: reports that copy one
    statement by one agency or party count once, an eyewitness account counts by outlet, and
    each measurement source or official feed counts once. It is never more than
    ``unique_content_count``. Read it, not ``distinct_hosts``, for how many separate sources
    stand behind the event — still not a confirmation. With ``basis == "partial"`` some reports
    were not read for who was speaking, so ``primary_source_count``, ``official_source_count``
    and ``independent_source_count`` are ``None``.
    """

    version: Optional[int] = None
    article_count: Optional[int] = None
    publisher_count: Optional[int] = None
    unique_content_count: Optional[int] = None
    primary_source_count: Optional[int] = None
    official_source_count: Optional[int] = None
    measurement_source_count: Optional[int] = None
    independent_source_count: Optional[int] = None
    basis: Optional[str] = None
    #: Agencies and parties cited as the source, normalized, most cited first (up to 5).
    primary_sources: List[str] = Field(default_factory=list)


class Reporting(_Model):
    """How widely the event was carried.

    ``distinct_hosts`` counts outlets, NOT independent reporting: syndication is not
    collapsed, so ten outlets reprinting one wire story count as ten.

    ``source_reliability_best`` (A–F) and ``credibility_best`` (1–6) are the NATO grading
    (Admiralty code) of the best report folded into the event: the triage model grades
    each report from its text, the corpus keeps the best. A separate axis from breadth and
    from the stage ladder; neither is independence. ``None`` means no report is graded
    (distinct from F / 6, "cannot be judged"). ``graded_members`` is how many reports
    carry a grade.
    """

    member_count: int = 0
    distinct_hosts: int = 0
    #: Distinct texts among the reports: outlets carrying the same wire copy count once.
    #: NOT independent confirmations. ``None`` = not yet counted.
    distinct_texts: Optional[int] = None
    #: How the reporting counts, including the number of independent origins. ``None`` = not
    #: counted yet (events are counted as they are re-folded) or withheld by plan (``plan_lock``).
    accounting: Optional[ReportingAccounting] = None
    source_reliability_best: Optional[str] = None
    credibility_best: Optional[int] = None
    graded_members: Optional[int] = None


class PurposeObservability(_Model):
    """Whether a satellite could check the event for one analysis purpose.

    ``status`` is ``observable`` / ``limited`` (it shows, but something is missing — ``reason``
    says what) / ``not_observable`` (only when no resolution would show it) / ``unknown``
    (not assessed or not settled). ``timing_constraint`` is ``within_hours_of_peak`` when the
    maximum extent shows only on a pass within hours of the peak (flash floods). It says
    nothing about whether a scene exists — that is the imagery plan.
    """

    status: str
    reason: str
    timing_constraint: Optional[str] = None


class Collection(_Model):
    """What a satellite could do about this event.

    ``gap`` names what stands in the way of a look (cloud, night, revisit interval).
    ``aoi`` is ``[min_lon, min_lat, max_lon, max_lat]``.
    """

    level: Optional[str] = None
    sensor: Optional[str] = None
    analysis: Optional[str] = None
    niirs: Optional[str] = None  # e.g. "NIIRS 5", "NIIRS 2-4", or "N/A"
    target: Optional[str] = None
    reason: Optional[str] = None
    aoi: Optional[List[float]] = None
    gap: Optional[str] = None
    observability: Optional[float] = None
    #: Whether a satellite could see it: the effect is large enough to show from orbit AND
    #: the place is established finely enough to frame it. ``None`` = not assessed (not "no").
    observable: Optional[bool] = None
    #: Why: ``not_assessed`` / ``nothing_visible_from_orbit`` /
    #: ``needs_<stage>_for_observability_<n>`` / ``visible_at_observability_<n>``.
    observable_reason: Optional[str] = None
    #: Which purpose ``observable`` answers — always ``occurrence`` (that the event happened).
    observable_purpose: Optional[str] = None
    #: The same question per analysis purpose: ``occurrence``, ``extent``, ``structure_damage``,
    #: ``residual_damage``, ``monitoring``, ``surroundings``. ``None`` when withheld (a measured
    #: event you cannot open).
    observability_by_purpose: Optional[Dict[str, PurposeObservability]] = None


class Quality(_Model):
    status: Optional[str] = None
    score: Optional[float] = None
    issues: Optional[List[str]] = None


class Signal(_Model):
    """A single geolocated event signal.

    The fields mirror ``components/schemas/Signal`` in the OpenAPI document. Extra keys
    are preserved (``extra="allow"``), so a server that adds a field does not break a
    pinned client.

    **The location ladder is the field to read first.** ``stage`` says how precisely the
    place is established — ``reported`` (country or province only, or not placeable) →
    ``localized`` (town or city) → ``pinpointed`` (street block or facility) — and
    ``stage_reason`` says why it is not more precise. Whether a satellite could see it is
    ``collection.observable`` (with ``observable_reason``). Post-event imagery is checked only
    for events on the Watchlist, so it is read from the watch (``client.watches.get``), not here.

    ``plottable`` is False when the event is not placed as a point (the place is an area,
    or the reports disagree on where it is); ``lat``/``lng`` are then None — use
    ``location`` and ``country``. When present, ``lat``/``lng`` are rounded to the
    precision in ``location_level``, so the digits never claim more than was resolved.
    """

    id: Optional[str] = None
    category: Optional[str] = None
    title: Optional[str] = None
    summary: Optional[str] = None

    # When it happened, and what that rests on — distinct from when it was reported.
    occurred_at: Optional[str] = None
    occurred_at_precision: Optional[str] = None
    occurred_at_basis: Optional[str] = None
    first_reported_at: Optional[str] = None
    last_reported_at: Optional[str] = None
    #: How many times what is known about the event has changed (casualties, place, attribution,
    #: status …) — the rows ``developments.thread(id)`` lists; imagery-status changes are not
    #: counted. Given on every plan; what changed follows the plan. ``None`` = could not be read, not 0.
    development_count: Optional[int] = None
    #: When the event was first placed as a point (its stage first reached localized or pinpointed).
    #: The row is the event as it stands now, so use this when replaying a past period. ``None`` = not a
    #: point yet, or not in the record (history before the 2026-09-25 stage ladder); ``stage`` tells which.
    localized_at: Optional[str] = None
    #: Only with ``as_of``: where the point came from — ``"ledger"`` (the point recorded at that time),
    #: ``"current"`` (today's point; the record does not say where it was then) or ``"none"`` (no point yet).
    as_of_point: Optional[str] = None
    #: Only with ``as_of``: fields set to ``None`` so that a value later than ``as_of`` is not read as
    #: known then — any of ``first_reported_at`` / ``last_reported_at`` / ``occurred_at`` /
    #: ``localized_at`` that is later than ``as_of``, and ``development_count`` always
    #: (``developments.thread(id, as_of=...)`` gives the changes recorded by then). Empty when nothing was withheld.
    as_of_withheld: Optional[List[str]] = None
    #: Only with ``as_of``: fields that could not be recounted at ``as_of`` and keep today's value —
    #: when reports joined after ``as_of``, ``reporting.distinct_hosts``, ``title`` and ``summary`` (they may have been
    #: rewritten from those later reports). Empty when every field is the value at ``as_of`` or withheld.
    as_of_today_values: Optional[List[str]] = None

    location: Optional[str] = None
    location_label_level: Optional[str] = None
    location_level: Optional[str] = None
    location_level_reported: Optional[str] = None
    country: Optional[str] = None
    country_code: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    plottable: bool = False
    #: How far the point may be off, in km (a radius around ``lat``/``lng``). 10-60 km when the point was
    #: moved along a distance and bearing the reporting gave from a named town (``geo_status`` is
    #: ``displaced_from_landmark``); otherwise the representative radius of ``location_level``.
    #: For ``named_waterway`` it is half the strait's or canal's extent, or the full extent when the
    #: reports say only a direction from it ("south of the Strait of Hormuz"); for a county or district
    #: (``stage_reason`` is ``located_to_named_county``) half its extent. None when there is no
    #: point, or for country / admin1 (no finite radius).
    precision_km: Optional[float] = None
    #: What the point is: ``epicenter`` (the earthquake epicentre from the seismic feed),
    #: ``measured_point`` (the point a measurement gave), ``facility`` (the named facility),
    #: ``named_place`` (the town or neighbourhood the reporting named), ``strongest_shaking_place``
    #: (the town the reporting named as where an earthquake shook hardest, not the epicentre), ``offset_from_place``
    #: (moved from a named town along the distance and bearing the reporting gave) or
    #: ``area_centroid`` (the centre of an area; the reporting named a finer place that could not
    #: be placed — see ``unresolved_place`` — or named only a county or district) or ``named_waterway`` (the centre of the strait or canal the
    #: reporting named; the event can be anywhere in it, or beside it when the reports say only a
    #: direction from it — see ``precision_km``). None when there is no point or it is not yet recorded.
    point_basis: Optional[str] = None
    #: The finer place the reporting named that could not be placed (only with ``area_centroid``).
    unresolved_place: Optional[str] = None
    geo_status: Optional[str] = None
    #: A military deployment, movement, exercise or launch: ``naval``, ``air``, ``ground`` (troops,
    #: tanks), ``missile``, ``exercise`` or ``other``. Decided by fixed rules from the title and the
    #: reported means. None when the event is not one (a raid, a strike, a ceremony) or is not in the
    #: ``military_activity`` / ``weapons_test`` categories.
    military_kind: Optional[str] = None
    #: Whose forces: an ISO 3166-1 alpha-2 code, ``NATO`` (acting as the alliance) or ``MULTI`` (two or
    #: more countries jointly, e.g. a joint exercise). A country the forces were only near, or that only
    #: detected them, is not counted. None when no country is named.
    military_country: Optional[str] = None

    stage: Optional[str] = None
    stage_reason: Optional[str] = None

    #: Delta GEOINT score (1-5): one rule-based grade from the Impact level, the Readiness class and how
    #: firmly the event is reported (1 = no new event to check ... 5 = checkable, major). ``None`` when not
    #: assessed, including events made from a measurement. Not a model score.
    geoint_level: Optional[int] = None
    #: The name of ``geoint_level`` (e.g. ``"Checkable, significant"``).
    geoint_level_name: Optional[str] = None
    #: The table row that set ``geoint_level``: ``{"rule", "text"}``. ``None`` on a plan without the assessment.
    geoint_basis: Optional[Dict[str, Any]] = None
    #: Delta Impact Scale (0-5): the highest public threshold the reported figures cross. ``None`` when the
    #: reports give no casualty or damage figure. Worked out by fixed rules.
    impact_level: Optional[int] = None
    #: Delta GEOINT Readiness (``"A"``-``"E"``): whether satellite imagery can check the event (A = very likely
    #: ... E = not checkable from orbit). Part of the collection section, so ``None`` on a plan without it.
    geoint_readiness: Optional[str] = None
    #: Deprecated in 6.0.0: the old AI severity score, band and 1-10 GEOINT score. Read ``geoint_level``.
    #: Removed in the next major version.
    severity_score: Optional[float] = None
    severity_band: Optional[int] = None
    geoint_score: Optional[int] = None
    escalation_trend: Optional[str] = None
    threat_vector: Optional[str] = None
    impact_scope: Optional[str] = None
    infrastructure_target: Optional[str] = None
    cross_border_risk: Optional[bool] = None
    displacement_risk: Optional[int] = None
    confidence: Optional[str] = None

    # Who / what / how, each with what it rests on. An attribution resting on one
    # party's claim says so in ``attribution_basis`` rather than reading as established.
    means: Optional[str] = None
    means_basis: Optional[str] = None
    targets_named: Optional[List[str]] = None
    target_status: Optional[str] = None
    # Per-site condition for the named targets a report describes individually (server 1.37.0).
    target_effects: Optional[List[TargetEffect]] = None
    attributed_actor: Optional[str] = None
    attribution_basis: Optional[str] = None
    actors: Optional[List[str]] = None
    casualties: Optional[Casualties] = None
    #: How far the event itself is established: ``claimed`` (only the side saying it carried
    #: it out states it), ``disputed`` (the side said to have been hit, or an authority, denies
    #: it), ``reported``. ``None`` = not yet assessed, NOT "confirmed". Who claimed and who
    #: denied are on the event thread (``canonical_event["occurrence"]``).
    occurrence_status: Optional[str] = None
    #: ``True`` = made from a measurement, not from reporting (see ``measured_kind``).
    measured: Optional[bool] = None
    #: ``"thermal"`` (a heat source measured by satellite — ``thermal_anomalies.list`` returns
    #: the measurement under the same id), ``"transit"`` (ship transits through a strait or
    #: canal that left their own recent level — ``transit_anomalies.list`` returns the level
    #: of every measured place and, for one outside its usual range, this id),
    #: ``"nightlight"`` (``nightlight_anomalies.list``), ``"so2"`` (``so2_anomalies.list``),
    #: ``"quake_exposure"`` (``quake_exposures.list``), ``"cyclone_exposure"``
    #: (``cyclone_exposures.list``), ``"facility_heat"`` (``facility_heat_changes.list``) or
    #: ``"c_band_rfi"`` (``c_band_radio_interference.list``) — each returns the record under the same id. ``None`` for events made from reporting.
    measured_kind: Optional[str] = None
    #: How many measurements were recorded at the same place close in time (server 5.6.0): a heat
    #: source at the same facility, a transit change at the same strait, SO2 over the same volcano,
    #: a quake or cyclone at the same site — or, for a measured event, the reports there. Stored by
    #: fixed rules, never a confirmation (the same place is not the same cause). ``None`` = could
    #: not be read, not 0. ``signals.get(id)`` and ``developments.thread(id)`` list the pairs in
    #: ``measured_same_place``; ``linked_to="measured:any"`` keeps only reports that have one.
    measured_same_place_count: Optional[int] = None
    #: Only from ``signals.get(id)``: the pairs counted above (``event_id`` of the other event,
    #: ``measured_kind``, ``basis``, ``counterpart``, ``entity_name``, ``measured_at``,
    #: ``report_at``, ``hours_after_measurement``). ``withheld=True`` keeps the pair and its kind
    #: but not the times or the place (they need the full event detail).
    measured_same_place: Optional[List[Dict[str, Any]]] = None
    #: Only when ``q`` is given and the word-aware search is turned on for the server (``None``
    #: otherwise): for each search term, the fields it matched (``term``, ``fields`` among title /
    #: summary / place / country / category, and for several unquoted words ``together`` — whether
    #: they appear in that order close together; those signals come first). Fields withheld by the
    #: plan are not listed.
    matched: Optional[List[Dict[str, Any]]] = None

    reporting: Optional[Reporting] = None
    collection: Optional[Collection] = None

    market_impact: Optional[List[str]] = None  # affected market tags, e.g. ["oil"]
    market_note: Optional[str] = None
    market_exposure: Optional[Dict[str, Any]] = None

    quality: Optional[Quality] = None
    authenticity_concern: Optional[str] = None

    created_at: Optional[str] = None
    last_updated_at: Optional[str] = None
    # None means the collection assessment has not run — NOT that nothing is observable.
    assessed_at: Optional[str] = None

    # What the key owner's plan withholds (None when nothing is). On a plan without the full
    # event detail, the collection reasoning and imagery status, the reported facts beyond the
    # casualty counts and the market reasoning are None *because they are not shown* — read
    # this before reading a None in those fields as "unknown".
    plan_lock: Optional[Dict[str, Any]] = None

    # When this event is one incident of a larger sequence (a series of attacks, a protest
    # movement), the top-level sequence it belongs to: ``[{"id": ..., "title": ...}]`` — the
    # Watchfloor list's "Part of ..." line. Empty for most events. Read the sequence with
    # ``client.developments.thread(id)`` (``sequence``).
    sequence_parents: List[Dict[str, Any]] = []

    # Set when this event is stored as one incident within a broader event:
    # ``{"broader": [{"event_id": ..., "title": ...}], "note": ...}``. Both stay in the
    # list, and the smaller incident's casualties may already be in the broader event's
    # count, so do not add them together. Part of the relations: ``None`` on a plan
    # without them, and ``None`` for most events.
    part_of: Optional[Dict[str, Any]] = None


class SignalsMeta(_Model):
    """What the query matched, and what it left out.

    ``count`` is this page; ``total_count`` is the whole result. The ``dropped_by_*``
    counts attribute each removed row to the FIRST filter it failed, so they plus
    ``filtered_count`` sum to ``source_signal_count`` — that is how a zero-row answer
    tells you "your filters removed 46 events" apart from "nothing happened there".
    """

    start_date: Optional[str] = None
    end_date: Optional[str] = None
    #: What the date window kept: ``"reporting_overlaps_window"`` — events whose reporting
    #: period (first to latest report) overlaps it. ``window_basis_note`` says it in words,
    #: with the latest day your plan can read.
    window_basis: Optional[str] = None
    window_basis_note: Optional[str] = None
    # Set when the key owner's plan narrowed the requested window (None when it did not): without
    # real-time the window ends yesterday, without the date range it ends on the latest readable
    # day, and it never starts before the plan's history floor. Read it before comparing windows.
    window_clamp: Optional[Dict[str, Any]] = None
    # Set when the key owner's plan did not apply a requested filter (None when every filter
    # applied): the Watchfloor filters beyond category need a plan with event filters,
    # ``linked_to`` and ``sort="geoint"`` a plan that includes each, and the 15m / 1h
    # windows need real-time. Lists the ones dropped; ``required_plans`` names the plan that
    # opens each.
    filter_clamp: Optional[Dict[str, Any]] = None
    bbox: Optional[List[float]] = None
    recency: Optional[str] = None
    categories: Optional[List[str]] = None
    markets: Optional[List[str]] = None
    min_geoint_level: Optional[int] = None
    min_publishers: Optional[int] = None
    min_independent_sources: Optional[int] = None
    stages: Optional[List[str]] = None
    placement: Optional[str] = None
    q: Optional[str] = None
    #: The connector key the results share (normalized), or None.
    linked_to: Optional[str] = None
    #: The watch the results are linked to (``watch_id``), or None.
    watch_id: Optional[str] = None
    #: How many events that watch links (at most 100), or None without ``watch_id``.
    watch_linked_events: Optional[int] = None
    sort: Optional[str] = None
    updated_since: Optional[str] = None
    #: The ``as_of`` time the list was replayed at (UTC), or ``None``.
    as_of: Optional[str] = None
    #: With ``as_of``: which fields are the values at that time and what the date window means.
    as_of_note: Optional[str] = None
    count: int = 0
    total_count: int = 0
    assessed_count: int = 0
    source_signal_count: int = 0
    dropped_by_market_count: int = 0
    dropped_by_stage_count: int = 0
    dropped_by_placement_count: int = 0
    dropped_by_updated_since_count: int = 0
    dropped_by_text_count: int = 0
    dropped_by_recency_count: int = 0
    dropped_by_publishers_count: int = 0
    dropped_by_independent_sources_count: int = 0
    dropped_by_geoint_level_count: int = 0
    dropped_by_linked_to_count: int = 0
    dropped_by_watch_count: int = 0
    filtered_count: int = 0
    filter_accounting: Optional[str] = None
    next_cursor: Optional[str] = None
    has_more: bool = False
    tokens: Optional[TokenInfo] = None
    #: With a bbox: ``{countries, total, shown, in_main_results, note}`` for
    #: ``country_level_signals``.
    country_level: Optional[Dict[str, Any]] = None
    #: With a bbox: ``{basis, total, shown, places, truncated, note}`` for ``named_place_signals``.
    #: ``total`` is None unless ``basis`` is ``counted`` (None is not zero); ``places`` maps an
    #: event id to the names inside the bbox.
    named_place: Optional[Dict[str, Any]] = None
    #: ``{basis, total, shown, unplaced_total, collected_since, note}`` for ``declared_targets``. ``total`` is None
    #: unless ``basis`` is ``counted`` (None is not zero). None with ``watch_id``.
    declared_targets: Optional[Dict[str, Any]] = None
    #: What the bbox holds relative to the corpus: ``{bbox_area_share, worldwide, global_available,
    #: global_capped, global_basis, earlier, earlier_basis, terms, terms_basis, hints}``. On an empty
    #: page, ``earlier`` counts the SAME query widened back to the earliest day the plan can read
    #: (``{start, end, count, latest_reported_day}``; no rows returned; None when not counted, which
    #: is not zero — see ``earlier_basis``); when ``q`` has several words (it matches signals that
    #: contain every word), ``terms`` counts each word on its own (``[{term, count}]``; see
    #: ``terms_basis``); and ``hints`` lists the next steps (``fewer_terms``, ``widen_window``,
    #: ``no_signals_in_box``, ``omit_bbox_for_worldwide``, ``sort_by_collection_priority``).
    coverage: Optional[Dict[str, Any]] = None
    #: Set when ``thermal_anomaly`` is in the query (None otherwise): thermal anomalies are a
    #: selection of the NASA FIRMS detections, not all of them. ``{category, selection,
    #: selected_count, firms_detection_count, absence_note, firms_area_queries,
    #: firms_query_note}`` — no thermal_anomaly event in an area does not mean no detection
    #: there; ``firms_area_queries`` are the FIRMS area queries for the same bbox and dates
    #: (replace ``{MAP_KEY}`` with your own free FIRMS key).
    measured_scope: Optional[Dict[str, Any]] = None
    #: Set unless the query asks only for measurement categories (None then): which news
    #: sources the news-based events come from. ``{category, sources: {english_news,
    #: translated_languages, outlet_feeds, official_releases} | None,
    #: translated_language_names, fetch_health, coverage_note, absence_note}`` — ``sources``
    #: counts the enabled sources; ``fetch_health`` says how many of them were actually fetched
    #: in the last ``window_hours`` (per group and per outlet-feed language, None when the
    #: fetch log could not be read): a source that was not fetched contributes no events, so
    #: zero from it is not zero reporting. No news-based event, or one
    #: carried only by foreign outlets, does not mean nothing happened or no damage was
    #: reported; local-language media of most countries are not collected.
    reporting_scope: Optional[Dict[str, Any]] = None


class DeclaredTarget(_Model):
    """A target a government or armed group, as reported, said it will or may attack.

    A statement, not an event: no threat level, and not an official advisory."""

    speaker: str
    speaker_side: Optional[str] = None
    target_name: str
    target_kind: Optional[str] = None
    target_place: Optional[str] = None
    target_country: Optional[str] = None
    condition: Optional[str] = None
    #: One sentence written by Delta, not a quotation.
    statement: Optional[str] = None
    #: The named target; None when it cannot be placed (never a country or capital stand-in).
    lat: Optional[float] = None
    lng: Optional[float] = None
    place_level: Optional[str] = None
    entity_id: Optional[str] = None
    #: When the first and latest articles came out, not when the words were spoken.
    first_reported_at: Optional[str] = None
    last_reported_at: Optional[str] = None
    report_count: Optional[int] = None
    distinct_hosts: Optional[int] = None
    #: Up to 5 articles; None on plans without event sources.
    source_urls: Optional[List[str]] = None


class SignalsPage(_Model):
    meta: SignalsMeta
    signals: List[Signal] = []
    #: With a bbox: events without a point (reported only to a country or province) whose country
    #: overlaps the bbox — not shown to be inside it. The first 10; ``meta.country_level`` counts
    #: them and ``placement="list"`` returns all of them. Not included when iterating the page.
    country_level_signals: List[Signal] = []
    #: With a bbox: events whose point is outside it (or that have no point) but whose reporting
    #: names a place inside it, such as one town of a wide storm. The first 10; not included when
    #: iterating the page. A named place is not shown to have been damaged.
    named_place_signals: List[Signal] = []
    #: Targets a government or armed group said it will or may attack, apart from the events and not
    #: in their counts. The latest 20; not included when iterating the page.
    declared_targets: List[DeclaredTarget] = []

    def __iter__(self) -> Iterator[Signal]:  # type: ignore[override]
        return iter(self.signals)

    def __len__(self) -> int:
        return len(self.signals)


class RouteMatch(_Model):
    """One event in the band around a voyage's route (``POST /api/v1/signals/route-check``)."""

    event_id: str
    #: Great-circle km from the event's point to the nearest part of the route. In ``area_matches``
    #: it is from the stored centre of the province, strait or sea, not from where it happened.
    distance_km: float
    #: Where along the route (km from its first point) the nearest point is. Times along the
    #: route are not estimated — compare this with your own leg-by-leg schedule.
    along_route_km: float
    #: ``during_transit`` (the event's reporting period overlaps the transit window) or
    #: ``before_transit`` (only the lookback before it).
    timing: str
    precision_km: Optional[float] = None
    point_basis: Optional[str] = None
    location_level: Optional[str] = None


class RouteCountryLevel(_Model):
    """Events placed only to a country that overlaps the band — not shown to be near the route."""

    count: int = 0
    event_ids: List[str] = []
    note: Optional[str] = None


class RouteChecked(_Model):
    """The time range actually checked for a voyage, after the plan's readable dates."""

    #: ISO times: from ``lookback_hours`` before the earlier of the transit start and now, through
    #: the transit end — never past the latest readable time.
    from_: Optional[str] = Field(default=None, alias="from")
    through: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    #: False when nothing of the voyage's range is readable on the plan (see ``window_clamp``).
    readable: bool = True
    window_clamp: Optional[Dict[str, Any]] = None


class RouteVoyageResult(_Model):
    id: str
    route_km: Optional[float] = None
    transit: Optional[Dict[str, Any]] = None
    checked: Optional[RouteChecked] = None
    #: Events with a point within ``buffer_km`` of the route, nearest first.
    matches: List[RouteMatch] = []
    #: Events not drawn as a point (a province, strait or sea) whose stored centre is in the band.
    area_matches: List[RouteMatch] = []
    country_level: Optional[RouteCountryLevel] = None
    #: An area along this route held more than one page of events: split the route or narrow
    #: ``categories``.
    truncated: bool = False


class RouteCheckResult(_Model):
    """``POST /api/v1/signals/route-check``: per voyage, the events in its band and window."""

    meta: Dict[str, Any] = {}
    #: The result in one sentence.
    summary: Optional[str] = None
    voyages: List[RouteVoyageResult] = []
    #: The rows of every matched event, once each (the same shape as :class:`Signal`).
    events: List[Signal] = []

    def event(self, event_id: str) -> Optional[Signal]:
        """The row of one matched event, or None."""
        return next((e for e in self.events if e.id == event_id), None)


class AggMeta(_Model):
    """Shared response metadata (window, bbox, categories, tokens)."""

    start_date: Optional[str] = None
    end_date: Optional[str] = None
    bbox: Optional[List[float]] = None
    categories: Optional[List[str]] = None
    #: How your plan narrowed the range you asked for (``requested``, ``applied``, ``note``). None
    #: when it was not narrowed.
    window_clamp: Optional[Dict[str, Any]] = None
    #: ``collection.priority`` only: the first-report floor that was applied (UTC). None when none was
    #: asked for.
    first_reported_since: Optional[str] = None
    #: Analyst answers only: the run, readable again with ``client.intelligence.get_job``.
    job_id: Optional[str] = None
    tokens: Optional[TokenInfo] = None


class Scene(_Model):
    """A satellite scene from a STAC catalog (metadata only, no image bytes)."""

    id: Optional[str] = None
    collection: Optional[str] = None
    datetime: Optional[str] = None
    #: When the catalogue listed the scene (UTC), usually hours after ``datetime``. None when the
    #: source does not state it (``sentinel-1-rtc``, NISAR).
    catalogued_at: Optional[str] = None
    bbox: Optional[List[float]] = None
    geometry: Optional[Dict[str, Any]] = None
    #: The catalogue's cloud cover (%) over the whole tile (~110 km for Sentinel-2),
    #: not over ``bbox``.
    cloud_cover: Optional[float] = None
    #: Sentinel-2: cloud and cloud shadow (%) over ``bbox`` from the scene classification,
    #: counting only the part of ``bbox`` the scene covers. Measured for the clearest few
    #: scenes by tile cloud; None when not measured. The server picks the clearest scene by
    #: this when present.
    aoi_cloud_cover: Optional[float] = None
    #: With ``event_points``: one entry per place, in the order given — ``id``, ``covers`` (the
    #: footprint covers the place; None when unknown) and ``local_cloud_cover`` (Sentinel-2 cloud and
    #: cloud shadow % within ~5 km of the place; None when not measured — not clear sky).
    point_coverage: Optional[List[Dict[str, Any]]] = None
    platform: Optional[str] = None
    constellation: Optional[str] = None
    polarizations: Optional[List[str]] = None
    #: Observation direction (``ascending`` / ``descending``), when present.
    orbit_state: Optional[str] = None
    #: The satellite and sensor behind the scene (constellation, sensor, band, product, access).
    #: For NISAR, ``sensor_profile["calibration"]`` is ``validated`` (fully calibrated and
    #: validated) or ``provisional`` (partially validated; treat backscatter as indicative). The
    #: NISAR ``collection`` stays ``NISAR_L2_GCOV_PROVISIONAL_V1`` for both, so read this, not the
    #: id. ``calibration`` is None for other collections.
    sensor_profile: Optional[Dict[str, Any]] = None
    preview: Optional[str] = None
    #: The scene's license and the credit to print when you publish it: ``name``, ``url``,
    #: ``credit`` (the scene as distributed) and ``credit_if_modified`` (a crop, composite or
    #: enhancement; None when the license sets no separate wording). None for a collection
    #: whose terms are not recorded.
    license: Optional[Dict[str, Any]] = None


class ImageryMeta(_Model):
    collection: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    #: Set when the range asked for was longer than ``max_days``: ``{"start_date", "end_date"}`` as asked.
    #: ``start_date`` / ``end_date`` above are then the latest ``max_days`` days that were searched.
    date_range_clamped_from: Optional[Dict[str, str]] = None
    max_days: Optional[int] = None
    bbox: Optional[List[float]] = None
    count: int = 0
    #: Set only when ``cloud_cover_max`` was given and no scene came back: the same window searched
    #: again without the limit. ``{"cloud_cover_max", "scenes_over_limit", "min_cloud_cover"}`` —
    #: ``scenes_over_limit`` above 0 means imagery exists but every scene is cloudier than the limit
    #: (``min_cloud_cover`` is the clearest, % over the whole tile); 0 means the window holds no scene.
    #: ``scenes_over_limit_is_floor`` is True when the recheck filled its page (the count is a floor).
    #: With ``event_date``, it is also set when scenes came back but the limit emptied one side of the
    #: event date: ``side`` (``"pre"`` or ``"post"``) names it and the counts are for that side only —
    #: ``has_post`` False with ``side == "post"`` and ``scenes_over_limit`` above 0 is cloudy
    #: post-event imagery, not none.
    cloud_filter: Optional[Dict[str, Any]] = None
    #: With ``event_points``: per place, ``scenes_covering``, ``local_cloud_measured`` and the clearest
    #: covering scene (``clearest_scene_id`` — kept in ``scenes`` — ``clearest_datetime``,
    #: ``clearest_cloud_cover``, and ``clearest_cloud_basis``: ``local`` around the place or ``tile``).
    #: With an event date also ``post_scenes_covering`` and the newest post-event covering scene whatever
    #: its cloud (``latest_post_scene_id`` — kept in ``scenes`` — ``latest_post_datetime``,
    #: ``latest_post_cloud_cover``, ``latest_post_cloud_basis``); without an event date these are None.
    points: Optional[List[Dict[str, Any]]] = None
    #: Which side of the event filled its catalogue page (``pre`` / ``post``), so that older or newer scenes may
    #: exist that were not read. None when neither side did, or when the search was not split around an event.
    catalog_truncated: Optional[Dict[str, bool]] = None
    #: Half the side (km) of the box ``local_cloud_cover`` is measured over. With ``event_points`` only.
    point_cloud_box_half_km: Optional[float] = None
    #: What this call searched: ``collections_searched`` (one collection per call),
    #: ``collections_not_searched``, ``commercial_archives_searched`` (always False) and a
    #: ``note``. ``has_post`` and the other pre/post verdicts answer for this scope only.
    search_scope: Optional[Dict[str, Any]] = None
    #: With ``as_of``: the instant the search was answered at (UTC), what that means, and
    #: ``{"not_yet_catalogued", "catalogue_time_unknown"}`` — scenes left out because they were
    #: listed later, and scenes whose listing time is unknown.
    as_of: Optional[str] = None
    as_of_note: Optional[str] = None
    as_of_scenes: Optional[Dict[str, int]] = None
    #: A pass of this collection that ended in the last 24 h, after the newest catalogued scene and
    #: inside the searched window — it may have been acquired and not yet be in the catalogue.
    #: ``last_pass_status``: ``possibly_awaiting_catalog_on_cycle`` (on the repeat this place is
    #: acquired on) or ``possibly_awaiting_catalog`` (geometric access only). Not verified.
    last_pass_time: Optional[str] = None
    last_pass_satellite: Optional[str] = None
    last_pass_status: Optional[str] = None
    tokens: Optional[TokenInfo] = None


class ImageryResponse(_Model):
    meta: ImageryMeta
    scenes: List[Scene] = []

    def __iter__(self) -> Iterator[Scene]:  # type: ignore[override]
        return iter(self.scenes)

    def __len__(self) -> int:
        return len(self.scenes)


class WeatherDay(_Model):
    """One day's optical-viewing outlook (all cloud fields are percentages 0-100)."""

    date: Optional[str] = None
    overpass_cloud_cover_pct: Optional[float] = None
    daytime_cloud_cover_mean_pct: Optional[float] = None
    daytime_cloud_cover_min_pct: Optional[float] = None
    daytime_low_mid_cloud_pct: Optional[float] = None
    best_clear_hour_local: Optional[int] = None
    precipitation_mm: Optional[float] = None
    min_visibility_m: Optional[float] = None
    optical_verdict: Optional[str] = None


class WeatherMeta(_Model):
    lat: Optional[float] = None
    lon: Optional[float] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    source: Optional[str] = None
    timezone: Optional[str] = None
    tokens: Optional[TokenInfo] = None


class Weather(_Model):
    days: List[WeatherDay] = []
    best_optical_day: Optional[str] = None
    note: Optional[str] = None
    #: Mandatory CC BY 4.0 credit (Open-Meteo) — surface it wherever the data is shown.
    attribution: Optional[str] = None


class WeatherResponse(_Model):
    meta: WeatherMeta
    weather: Weather

    def __iter__(self) -> Iterator[WeatherDay]:  # type: ignore[override]
        return iter(self.weather.days)

    def __len__(self) -> int:
        return len(self.weather.days)


class UsageTokens(_Model):
    allocation: Optional[int] = None
    used: Optional[float] = None
    remaining: Optional[float] = None


class UsagePlan(_Model):
    api_llm_access: bool = False


class UsagePass(_Model):
    """The 3-day pass in force. ``covers``: ``event_detail``, ``viirs``, ``nisar``."""

    covers: List[str] = []
    expires_at: Optional[str] = None


class Usage(_Model):
    tokens: UsageTokens
    plan: UsagePlan
    #: The 3-day pass in force, or None when there is none.
    pass_: Optional[UsagePass] = Field(default=None, alias="pass")


class SatellitePassActive(_Model):
    covers: List[str] = []
    expires_at: Optional[str] = None


class SatellitePassOffer(_Model):
    tokens: Optional[float] = None
    hours: Optional[int] = None
    covers: List[str] = []


class SatellitePassState(_Model):
    """The 3-day pass: whether one is in force and what one would open (free endpoint).

    One pass opens, for 72 hours, what the cheapest paid plan lets you *see* — the full event
    detail, Real-time and Date range, the longer history, the filters, the weekly report — plus
    VIIRS night lights and NISAR L-band viewing. It never opens work (more watches, standing
    orders, monitoring, ship detection, export) or Pro's sections. ``opens`` lists the plan
    decisions one pass would open on your plan; ``plan_includes`` is true when it would open
    nothing. ``first_pass_free`` is true while the account's one free pass is unused.
    """

    name: Optional[str] = None
    active: Optional[SatellitePassActive] = None
    offer: Optional[SatellitePassOffer] = None
    opens: List[str] = []
    plan_includes_sensors: List[str] = []
    plan_includes: bool = False
    first_pass_free: bool = False


class SatellitePassBought(_Model):
    id: Optional[str] = None
    covers: List[str] = []
    starts_at: Optional[str] = None
    expires_at: Optional[str] = None


class SatellitePassPurchase(_Model):
    """Result of buying a 3-day pass.

    ``pass_.expires_at`` is the end of the pass, extended when one was already active.
    ``free`` is true for the account's one free pass (``charged`` is then 0).
    """

    ok: bool = True
    pass_: Optional[SatellitePassBought] = Field(default=None, alias="pass")
    charged: Optional[float] = None
    free: bool = False
    tokens_remaining: Optional[float] = None


class Brief(_Model):
    """The World Brief (free endpoint). ``brief`` shape is server-defined.

    Daily results carry ``freshness`` and ``changes_since_previous_brief``; weekly and monthly
    results carry ``period`` (``type``, ``start``, ``end``) and ``available_periods``.
    """

    status: Optional[str] = None
    brief: Any = None
    period: Optional[Dict[str, Any]] = None
    available_periods: Optional[List[Dict[str, Any]]] = None
    freshness: Optional[Dict[str, Any]] = None
    quality: Optional[Dict[str, Any]] = None
    changes_since_previous_brief: Optional[Dict[str, Any]] = None


class ExpectedUpdate(_Model):
    """Human-readable cadence baselines for the pipeline stages."""

    ingestion: Optional[str] = None
    brief: Optional[str] = None


class Status(_Model):
    """Data freshness and pipeline status (free ``/api/v1/status`` endpoint).

    Each ``*_status`` / ``*_freshness`` field is one of ``operational``,
    ``delayed``, ``degraded``, or ``unknown``; ``pipeline_status`` is the worst
    of the component statuses. Timestamps are ISO 8601 UTC.
    """

    data_current_through: Optional[str] = None
    last_ingestion: Optional[str] = None
    last_enrichment: Optional[str] = None
    last_brief_generated: Optional[str] = None
    brief_date: Optional[str] = None
    brief_status: Optional[str] = None
    ingestion_status: Optional[str] = None
    enrichment_status: Optional[str] = None
    brief_freshness: Optional[str] = None
    pipeline_status: Optional[str] = None
    timezone: Optional[str] = None
    expected_update: Optional[ExpectedUpdate] = None
    #: The components behind the answers, as last probed: ``live_news_retrieval``, ``components``
    #: (``name``, ``status``, ``owner``, ``last_checked``) and ``checked_at``. ``stale`` and
    #: ``unknown`` mean the probe has not confirmed recently, not that the component is fine.
    services: Optional[Dict[str, Any]] = None
    #: The server's version, protocol versions, tool count and contract fingerprints — the same
    #: block ``client.version()`` returns.
    server: Optional[Dict[str, Any]] = None


class ElevationPoint(_Model):
    """Terrain height at one coordinate (Copernicus DEM GLO-30).

    ``covered=False`` with ``elevation_m=None`` is open water: the model has no value
    there. It is absence, **not** 0 m — do not coerce it.
    """

    lat: Optional[float] = None
    lon: Optional[float] = None
    elevation_m: Optional[float] = None
    covered: Optional[bool] = None
    model: Optional[str] = None
    #: ``"dsm"`` — a SURFACE model: includes buildings and vegetation canopy.
    surface_type: Optional[str] = None
    resolution_m: Optional[float] = None
    attribution: Optional[str] = None
    model_note: Optional[str] = None


class ElevationStats(_Model):
    """Height distribution over an area or inside a polygon.

    ``relief_m`` (= ``max_m`` − ``min_m``) is the number that governs SAR layover and
    shadow severity. When ``downsampled`` is True the box was read below native posting,
    so ``min_m``/``max_m`` are smoothed inward and the true relief is **at least**
    ``relief_m``. ``tiles_missing > 0`` means the area is partly sea.
    """

    bbox: Optional[list[float]] = None
    min_m: Optional[float] = None
    max_m: Optional[float] = None
    mean_m: Optional[float] = None
    median_m: Optional[float] = None
    p10_m: Optional[float] = None
    p90_m: Optional[float] = None
    relief_m: Optional[float] = None
    samples: Optional[int] = None
    sample_spacing_m: Optional[float] = None
    downsampled: Optional[bool] = None
    tiles_read: Optional[int] = None
    tiles_missing: Optional[int] = None
    model: Optional[str] = None
    surface_type: Optional[str] = None
    attribution: Optional[str] = None
    model_note: Optional[str] = None
    #: ``"bbox"`` or ``"polygon_interior"`` — what the statistics actually cover.
    measured_over: Optional[str] = None
    polygon_vertices: Optional[int] = None


class ElevationResponse(_Model):
    """``/api/v1/elevation``. ``mode`` says which shape ``elevation`` carries.

    ``mode == "point"`` → :class:`ElevationPoint`; ``"bbox"`` / ``"polygon"`` →
    :class:`ElevationStats`. Both are kept as declared fields rather than a union so that
    a caller reading the wrong one gets ``None``, not a mis-parsed number.
    """

    mode: Optional[str] = None
    elevation: Optional[dict[str, Any]] = None
    attribution: Optional[str] = None

    @property
    def point(self) -> Optional[ElevationPoint]:
        """The point reading, or None when this response is an area/polygon."""
        if self.mode != "point" or self.elevation is None:
            return None
        return ElevationPoint.model_validate(self.elevation)

    @property
    def stats(self) -> Optional[ElevationStats]:
        """The distribution, or None when this response is a single point."""
        if self.mode not in ("bbox", "polygon") or self.elevation is None:
            return None
        return ElevationStats.model_validate(self.elevation)


class LineOfSight(_Model):
    """Whether two points can see each other, with the blocker when they cannot."""

    clear: Optional[bool] = None
    blocked_at_m: Optional[float] = None
    blocking_elevation_m: Optional[float] = None
    #: How far the terrain rises above (positive) or stays below (negative) the sight line.
    worst_clearance_m: Optional[float] = None
    observer_height_m: Optional[float] = None
    target_height_m: Optional[float] = None
    #: Blocking closer than this to either end is ignored as a sampling artefact.
    end_guard_m: Optional[float] = None


class TerrainProfilePoint(_Model):
    distance_m: Optional[float] = None
    elevation_m: Optional[float] = None


class TerrainProfile(_Model):
    """Ground along a line, plus the line-of-sight verdict."""

    from_: Optional[Dict[str, Any]] = Field(default=None, alias="from")
    to: Optional[Dict[str, Any]] = None
    distance_m: Optional[float] = None
    samples: Optional[List[TerrainProfilePoint]] = None
    sample_spacing_m: Optional[float] = None
    line_of_sight: Optional[LineOfSight] = None
    surface_type: Optional[str] = None
    attribution: Optional[str] = None
    note: Optional[str] = None


class SarGeometry(_Model):
    """What a radar geometry can and cannot use over an area.

    The fractions sum to 1. They change with BOTH the incidence angle and the look
    direction, so the geometry they describe has to be stated alongside them.
    """

    bbox: Optional[List[float]] = None
    incidence_deg: Optional[float] = None
    look_azimuth_deg: Optional[float] = None
    layover_fraction: Optional[float] = None
    shadow_fraction: Optional[float] = None
    foreshortening_fraction: Optional[float] = None
    usable_fraction: Optional[float] = None
    #: What actually governs backscatter, as opposed to the nominal incidence angle.
    mean_local_incidence_deg: Optional[float] = None
    samples: Optional[int] = None
    #: Part of the answer: a coarser grid reads flatter, and so more observable.
    sample_spacing_m: Optional[float] = None
    attribution: Optional[str] = None
    note: Optional[str] = None


class TerrainResponse(_Model):
    """``/api/v1/terrain``. ``operation`` says which of the two shapes is populated."""

    operation: Optional[str] = None
    sar_geometry: Optional[SarGeometry] = None
    profile: Optional[TerrainProfile] = None
    #: One sentence stating what the numbers mean, generated server-side.
    interpretation: Optional[str] = None
    model_note: Optional[str] = None
    attribution: Optional[str] = None


class MonitoredArea(_Model):
    """One place under continuous measurement, with one entry per measured quantity.

    Read ``area_id`` and ``metrics``. The fields from ``id`` down are from an earlier response
    shape that the server does not send; they stay ``None`` and are kept only so that code
    naming them does not break.
    """

    #: Pass this to ``client.monitoring.get(area_id)``.
    area_id: Optional[str] = None
    name: Optional[str] = None
    bbox: Optional[List[float]] = None
    status: Optional[str] = None
    #: One dict per metric: ``metric``, ``metric_label``, ``satellite``, ``latest`` (``date``,
    #: ``value``, ``is_anomaly``, ``stac_item_id``; None before the first measurement), ``delta``,
    #: ``coverage``, ``charge_status`` and ``freshness``. ``series`` (every point, in the same form
    #: as ``latest``) is given only by ``client.monitoring.get()``.
    metrics: List[Dict[str, Any]] = []

    id: Optional[str] = None
    metric: Optional[str] = None
    satellite: Optional[str] = None
    start_date: Optional[str] = None
    latest_value: Optional[float] = None
    latest_date: Optional[str] = None
    change: Optional[float] = None
    anomaly: Optional[bool] = None
    coverage: Optional[Dict[str, Any]] = None
    #: Each point traceable to the STAC item it was measured from.
    measurements: Optional[List[Dict[str, Any]]] = None


class MonitoredAreasResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    areas: Optional[List[MonitoredArea]] = None
    #: ``max_areas`` and ``remaining`` (None = unlimited) and ``used``.
    limits: Optional[Dict[str, Any]] = None
    #: What measuring costs: ``create``, ``per_check_tokens``, ``per_scene_tokens``, ``note``.
    metering: Optional[Dict[str, Any]] = None

    def __len__(self) -> int:
        return len(self.areas or [])

    def __iter__(self) -> Iterator[MonitoredArea]:  # type: ignore[override]
        return iter(self.areas or [])


class MonitoredAreaResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    area: Optional[MonitoredArea] = None
    #: What measuring costs: ``create``, ``per_check_tokens``, ``per_scene_tokens``, ``note``.
    metering: Optional[Dict[str, Any]] = None
    #: On create: the Watchlist entry the area joined. None if joining the Watchlist failed (the
    #: area itself was still created).
    watch_id: Optional[str] = None


class Entity(_Model):
    """A place in the location registry (ports, bases, plants, chokepoints, named seas)."""

    id: Optional[str] = None
    canonical: Optional[str] = None
    entity_type: Optional[str] = None
    subtype: Optional[str] = None
    country: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    source: Optional[str] = None
    #: Show this wherever the registry name appears (OSM rows are ODbL).
    attribution: Optional[str] = None
    #: Ports only: the UN/LOCODE recorded in Wikidata (e.g. ``"AEJEA"``). Empty when the
    #: registry holds no code for the row — not evidence that the port has none.
    unlocodes: Optional[List[str]] = None
    #: The Wikidata item (e.g. ``"Q193257"``); None when the row is not linked to one.
    wikidata_id: Optional[str] = None
    #: How ``canonical`` was made when it is not the official name: ``transliteration`` or
    #: ``machine_translation``. The original name is then in ``local_name``. None = official name.
    name_basis: Optional[str] = None
    local_name: Optional[str] = None
    #: Local governments and First Nations in British Columbia only: the official kind, name and id,
    #: and the regional district. None for other rows.
    jurisdiction: Optional[Dict[str, Any]] = None
    #: ``entities.search`` only: how the query matched the name — ``exact``, ``prefix`` or
    #: ``partial``. A ``partial`` match only contains the text; it is not confirmed to be the place
    #: you asked for.
    match: Optional[str] = None
    #: Only on rows returned as a link: how the link was established.
    link_basis: Optional[str] = None
    confidence: Optional[float] = None
    distance_m: Optional[float] = None


class ThermalAnomaly(_Model):
    """A heat source measured by satellite, far above the recent level of the same spot.

    A measurement, not a report: it states what was detected and never a cause.
    """

    #: The event id — the same id ``signals`` and the event methods use.
    event_id: Optional[str] = None
    #: ``facility`` (near a registered facility) or ``night_source`` (a strong isolated
    #: night-time source with no facility nearby — ``facility`` is then ``None``).
    kind: Optional[str] = None
    #: ``True`` = the key's plan does not include the measurement detail: ``title`` is a
    #: placeholder and ``summary`` / ``facility`` / ``distance_m`` / the strength fields /
    #: ``linked_events`` are ``None`` because they are not shown, not because they are unknown.
    detail_withheld: Optional[bool] = None
    title: Optional[str] = None
    summary: Optional[str] = None
    detected_at: Optional[str] = None
    #: Where the hottest pixel was (pixel centre, about 375 m across).
    location: Optional[Dict[str, Any]] = None
    #: ``entity_id`` / ``name`` / ``subtype`` / ``country`` / ``lat`` / ``lng`` /
    #: ``attribution``. ``None`` for ``kind == "night_source"``.
    facility: Optional[Dict[str, Any]] = None
    #: Metres from the facility's registered point to the heat source.
    distance_m: Optional[int] = None
    #: Fire radiative power of the strongest pixel, in MW.
    frp_mw: Optional[float] = None
    #: The strongest detection at the same spot in the ``baseline_days`` before;
    #: ``None`` = none was detected.
    baseline_max_mw: Optional[float] = None
    baseline_days: Optional[int] = None
    #: ``frp_mw / baseline_max_mw``, rounded; ``None`` when nothing was detected before.
    times_baseline: Optional[int] = None
    satellite: Optional[str] = None
    satellites: Optional[List[str]] = None
    #: FIRMS detection confidence: ``low`` / ``nominal`` / ``high``.
    confidence: Optional[str] = None
    #: ``day`` / ``night``.
    overpass: Optional[str] = None
    detections_nearby: Optional[int] = None
    #: Inherited from linked reporting; both values ``None`` when no report is linked.
    severity: Optional[Dict[str, Any]] = None
    #: Reported events tied to the same facility; ``None`` when the plan has no event
    #: relations.
    linked_events: Optional[List[Dict[str, Any]]] = None


class ThermalAnomaliesResponse(_Model):
    #: ``meta.measured_scope`` says these records are a selection of the NASA FIRMS detections
    #: (not all of them) and gives the FIRMS area queries for the same bbox and dates — no record
    #: in an area does not mean no detection there.
    meta: Optional[Dict[str, Any]] = None
    thermal_anomalies: Optional[List[ThermalAnomaly]] = None

    def __len__(self) -> int:
        return len(self.thermal_anomalies or [])


class TransitAnomalyPlace(_Model):
    """One strait or canal where ship transits are measured, and its latest level.

    A measurement, not a report: it states that the number of ships changed and never why.
    Ship counts are not returned — ``level`` is an index against the usual level (100).
    """

    #: The registry id — the same id ``entities.get`` and a site watch use.
    entity_id: Optional[str] = None
    name: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    #: ``usual`` / ``below`` / ``above`` (against its usual range) or ``not_measured``.
    status: Optional[str] = None
    #: ``as_of``, ``status``, ``index`` (7-day average, usual level = 100), ``change``
    #: (``0.05`` = +5%), ``tanker_index``, ``revised`` (the underlying figure changed after it
    #: was first recorded), ``first_recorded_at`` and ``year_ago_index`` / ``usual_vs_year_ago`` /
    #: ``tanker_year_ago_index`` (against the usual level of the same weeks a year earlier = 100;
    #: ``None`` when not measured). ``None`` when not measured.
    level: Optional[Dict[str, Any]] = None
    #: ``True`` = the key's plan does not include the numbers: ``index`` / ``change`` /
    #: ``tanker_index`` / ``revised`` are ``None`` because they are not shown, not because
    #: they are unknown. ``status`` and ``anomaly`` are returned on every plan.
    detail_withheld: Optional[bool] = None
    #: Only while the place is outside its usual range: ``direction`` (``below`` / ``above``),
    #: ``since`` (first day of the current unbroken run, ``YYYY-MM-DD``), ``days`` and
    #: ``event_id`` (the event recorded for it; ``None`` when no event is linked).
    anomaly: Optional[Dict[str, Any]] = None


class TransitAnomaliesResponse(_Model):
    #: ``as_of`` (the latest day measured — the data is updated weekly), ``count``,
    #: ``anomalous_count``, ``definition`` (what "usual" means), ``detail_included``,
    #: ``detail_required_plan``, ``notes``, ``attribution`` and ``tokens``.
    meta: Optional[Dict[str, Any]] = None
    places: Optional[List[TransitAnomalyPlace]] = None

    def __len__(self) -> int:
        return len(self.places or [])

    @property
    def anomalous(self) -> List[TransitAnomalyPlace]:
        """The places outside their usual range (``status`` ``below`` or ``above``)."""
        return [p for p in (self.places or []) if p.status in ("below", "above")]


class _MeasuredRecord(_Model):
    """What the four readers of measured records share.

    Each record is also an event: ``event_id`` is the id ``signals`` and the event methods use.
    """

    #: The event id — the same id ``signals`` and the event methods use.
    event_id: Optional[str] = None
    #: ``nightlight`` / ``so2`` / ``quake_exposure`` / ``cyclone_exposure``.
    measured_kind: Optional[str] = None
    #: The event category — pass it as ``categories`` to ``signals.list`` for the same records
    #: as events.
    category: Optional[str] = None
    #: ``True`` = the key's plan does not include the detail: ``title`` is a placeholder and
    #: ``summary`` / ``source_url`` / ``related_events`` / every kind-specific field are
    #: ``None`` because they are not shown, not because they are unknown.
    detail_withheld: Optional[bool] = None
    title: Optional[str] = None
    summary: Optional[str] = None
    #: The instrument's or the issuer's time when the record has one, otherwise when it was
    #: first read.
    recorded_at: Optional[str] = None
    #: When the record was last updated (a continuing drop, a newer overpass or a newer
    #: advisory replaces the values).
    updated_at: Optional[str] = None
    #: ``lat`` / ``lng`` of the mark on the map (city centre, volcano, epicentre, storm centre).
    location: Optional[Dict[str, Any]] = None
    #: The issuer's own page (USGS event page, NHC public advisory); ``None`` for the satellite
    #: measurements.
    source_url: Optional[str] = None
    #: Events tied to this one by a stored relation (``event_id`` / ``title`` / ``category`` /
    #: ``last_reported_at`` / ``relation``). Usually empty; ``None`` when the plan has no
    #: event relations.
    related_events: Optional[List[Dict[str, Any]]] = None


class NightlightAnomaly(_MeasuredRecord):
    """Night lights over a city below half of the city's own usual level.

    A satellite measurement, not a report: it states how far the lights fell and never why.
    """

    #: ``slug`` / ``name`` / ``country_code`` / ``lat`` / ``lng`` / ``half_size_deg`` (half
    #: the side of the box measured around the centre).
    city: Optional[Dict[str, Any]] = None
    #: The latest night of the drop (UTC date of the product, ``YYYY-MM-DD``).
    night: Optional[str] = None
    #: The first night of this record's continuing drop.
    first_night: Optional[str] = None
    #: Every drop night in this record, oldest first.
    nights: Optional[List[str]] = None
    #: The level on ``night`` against the city's own usual level (``0.41`` = 41%).
    ratio_to_usual: Optional[float] = None
    percent_of_usual: Optional[int] = None
    #: How much of the city's box could be observed that night (0-1).
    observed_share: Optional[float] = None
    #: How many earlier nights the usual level was taken from.
    baseline_nights: Optional[int] = None
    #: The Black Marble product (e.g. ``VJ146A2_NRT``).
    product: Optional[str] = None
    #: The product file the value was read from.
    granule: Optional[str] = None
    #: ``True`` = near-real-time product: the value can change when the standard product
    #: arrives about nine days later.
    provisional: Optional[bool] = None


class NightlightCity(_Model):
    """One city whose night lights are measured, and its latest level against its own usual level.

    Returned for every monitored city, anomaly or not. A measurement of one night, not a report:
    ``usual`` does not mean nothing happened there, and no cause is ever stated. The nightly
    brightness values are not returned.
    """

    slug: Optional[str] = None
    name: Optional[str] = None
    country_code: Optional[str] = None
    country_name: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    #: ``usual`` (the latest judged night was within the usual range), ``below`` (the latest
    #: judged night, a few days old at most, was below half of the usual level) or
    #: ``not_judged`` (neither can be said — ``reason`` says why). ``None`` when withheld.
    status: Optional[str] = None
    #: Why the city is ``not_judged``: ``too_dim``, ``earlier_drop``, ``not_measured``,
    #: ``split_area``, ``not_observed`` or ``not_compared`` (``meta["notes"]`` explains each).
    reason: Optional[str] = None
    #: ``True`` = the key's plan does not include the level: ``status`` / ``reason`` /
    #: ``level`` / ``nights`` / ``baseline_nights`` are ``None`` because they are not shown.
    detail_withheld: Optional[bool] = None
    #: How many nights the usual level is currently taken from.
    baseline_nights: Optional[int] = None
    #: The latest judged night: ``night`` (UTC date), ``ratio_to_usual`` (``0.97`` = 97%),
    #: ``percent_of_usual``, ``observed_share``, ``below`` and ``provisional``.
    level: Optional[Dict[str, Any]] = None
    #: The recent nights, newest first, in the same shape as ``level``; ``ratio_to_usual`` is
    #: ``None`` on a night that was not judged.
    nights: Optional[List[Dict[str, Any]]] = None


class NightlightAnomaliesResponse(_Model):
    #: Besides the paging and definition fields, ``meta["cities"]`` summarises ``cities``:
    #: ``count``, ``below_count``, ``window_days`` and ``definition`` (what "usual" means).
    meta: Optional[Dict[str, Any]] = None
    nightlight_anomalies: Optional[List[NightlightAnomaly]] = None
    #: Every monitored city with its latest level — on every page, not filtered by ``bbox``,
    #: dates or ``cursor``. Join ``cities[].slug`` to a record's ``city["slug"]``.
    cities: Optional[List[NightlightCity]] = None

    def __len__(self) -> int:
        return len(self.nightlight_anomalies or [])

    @property
    def below(self) -> List[NightlightCity]:
        """The monitored cities whose latest judged night was below half of the usual level."""
        return [c for c in (self.cities or []) if c.status == "below"]


class So2Anomaly(_MeasuredRecord):
    """Sulfur dioxide measured by satellite clearly above the background around a volcano.

    A measurement, not a report: not the size of an eruption, and not whether ash was present.
    """

    #: ``name`` / ``lat`` / ``lng``.
    volcano: Optional[Dict[str, Any]] = None
    #: Start of the satellite overpass (UTC).
    sensed_at: Optional[str] = None
    #: Largest total vertical column near the volcano, in Dobson Units.
    peak_du: Optional[float] = None
    #: Median and spread of the surrounding ring, in Dobson Units.
    background_du: Optional[float] = None
    background_spread_du: Optional[float] = None
    #: Near pixels that stood out, and how many the ring itself would predict.
    pixels_over: Optional[int] = None
    pixels_expected: Optional[float] = None
    #: Usable pixels near the volcano.
    pixels_near: Optional[int] = None
    #: The product file the values were read from.
    granule: Optional[str] = None


class So2AnomaliesResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    so2_anomalies: Optional[List[So2Anomaly]] = None

    def __len__(self) -> int:
        return len(self.so2_anomalies or [])


class FacilityHeatChange(_MeasuredRecord):
    """Heat at a facility or persistent heat source that Sentinel-2 measured well above its own usual level.

    A measurement, not a report: it does not state a cause, and ``facility`` is the nearest
    registered facility to the measured square, not necessarily the source of the heat.
    """

    #: ``entity_id`` / ``name`` / ``subtype`` / ``country`` — ``None`` for a heat source with no facility nearby.
    facility: Optional[Dict[str, Any]] = None
    #: ``locality`` / ``admin1`` / ``country`` / ``country_code`` for a heat source with no facility; ``None`` otherwise.
    place: Optional[Dict[str, Any]] = None
    #: The Sentinel-2 pass (UTC).
    sensed_at: Optional[str] = None
    scene_date: Optional[str] = None
    scene_id: Optional[str] = None
    platform: Optional[str] = None
    hot_pixels: Optional[int] = None
    #: Shortwave-infrared radiance of the hot pixels, and the median of the earlier clear passes
    #: that showed heat (same units).
    radiance_sum: Optional[float] = None
    usual_radiance_sum: Optional[float] = None
    ratio_to_usual: Optional[float] = None
    modified_z: Optional[float] = None
    #: Share of the background around the hot pixels that was cloud.
    background_cloud: Optional[float] = None
    #: VIIRS night-time heat within 2 km around that date — recorded, not a condition.
    firms_night: Optional[bool] = None
    first_scene_date: Optional[str] = None
    scene_dates: Optional[List[str]] = None


class FacilityHeatChangesResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    facility_heat_changes: Optional[List[FacilityHeatChange]] = None

    def __len__(self) -> int:
        return len(self.facility_heat_changes or [])


class CBandRadioInterference(_MeasuredRecord):
    """C-band radio interference that ESA recorded in a Sentinel-1 radar acquisition.

    A satellite record, not a report: ``footprint`` is where the radar was looking when the
    interference arrived — the transmitter lies somewhere along that strip, possibly outside the
    imaged swath — and the record does not say what transmitted the signal.
    """

    #: The Sentinel-1 GRD scene and the acquisition it belongs to.
    scene_id: Optional[str] = None
    platform: Optional[str] = None
    orbit_state: Optional[str] = None
    relative_orbit: Optional[int] = None
    absolute_orbit: Optional[int] = None
    datatake: Optional[str] = None
    #: From the start of the first affected burst to the end of the last (UTC).
    observed_from: Optional[str] = None
    observed_to: Optional[str] = None
    bursts_affected: Optional[int] = None
    bursts_total: Optional[int] = None
    #: ``IW1`` / ``IW2`` / ``IW3``.
    subswaths: Optional[List[str]] = None
    #: Time-domain share of affected lines over the affected bursts (%).
    max_affected_lines_pct: Optional[float] = None
    mean_affected_lines_pct: Optional[float] = None
    threshold_pct: Optional[float] = None
    #: Whether ESA's processing mitigated the interference in this product (``"TimeFrequency"``, ``"None"``, …).
    esa_mitigation: Optional[str] = None
    #: GeoJSON MultiPolygon of the affected bursts (neighbouring subswaths overlap).
    footprint: Optional[Dict[str, Any]] = None
    #: ``locality`` / ``admin1`` / ``country`` / ``country_code`` nearest to the centre of the footprint.
    place: Optional[Dict[str, Any]] = None


class CBandRadioInterferenceResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    c_band_radio_interference: Optional[List[CBandRadioInterference]] = None

    def __len__(self) -> int:
        return len(self.c_band_radio_interference or [])


class QuakeExposure(_MeasuredRecord):
    """An earthquake recorded by USGS with registered facilities within a set distance.

    A seismic record and distances: it does not measure shaking or damage at any facility.
    """

    #: ``usgs_id`` / ``magnitude`` / ``magnitude_type`` / ``depth_km`` / ``occurred_at`` /
    #: ``epicentre`` (``lat`` / ``lng``) / ``place`` / ``review_status`` / ``url``.
    earthquake: Optional[Dict[str, Any]] = None
    #: The distance applied to this earthquake (it depends on the magnitude).
    radius_km: Optional[float] = None
    #: The nearest facilities inside the radius, nearest first: ``entity_id`` / ``name`` /
    #: ``subtype`` / ``country`` / ``distance_km`` (from the epicentre).
    facilities: Optional[List[Dict[str, Any]]] = None
    #: How many facilities were inside the radius (the list is capped).
    facilities_total: Optional[int] = None


class QuakeExposuresResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    quake_exposures: Optional[List[QuakeExposure]] = None

    def __len__(self) -> int:
        return len(self.quake_exposures or [])


class CycloneExposure(_MeasuredRecord):
    """Registered places inside a tropical cyclone's forecast wind radii.

    An official forecast (U.S. National Hurricane Center; Atlantic, eastern Pacific and central
    Pacific only) applied to registered places — not an observation of wind or damage, and not a
    warning.
    Every field named ``forecast_*`` is a forecast value.
    """

    #: ``id`` (the NHC id) / ``name`` / ``classification`` (``TD``, ``TS``, ``HU`` …).
    storm: Optional[Dict[str, Any]] = None
    #: ``number`` / ``issued_at`` / ``url`` (public advisory) / ``forecast_url``.
    advisory: Optional[Dict[str, Any]] = None
    #: ``lat`` / ``lng`` of the centre at the advisory time.
    centre: Optional[Dict[str, Any]] = None
    max_wind_kt: Optional[float] = None
    min_pressure_mb: Optional[float] = None
    #: The 34-knot wind radii at the advisory time by quadrant (``NE`` / ``SE`` / ``SW`` /
    #: ``NW``), in nautical miles, as issued. ``None`` when the advisory gives none for now.
    wind_radii_34kt_nm: Optional[Dict[str, Any]] = None
    #: FORECAST, not observed: ``valid_at`` / ``lat`` / ``lng`` / ``max_wind_kt`` /
    #: ``wind_radii_34kt_nm`` for each forecast time.
    forecast_positions: Optional[List[Dict[str, Any]]] = None
    #: Registered places inside the radii given for the advisory time: ``entity_id`` /
    #: ``name`` / ``subtype`` / ``country`` / ``distance_km`` (from the centre).
    places_inside_now: Optional[List[Dict[str, Any]]] = None
    places_inside_now_count: Optional[int] = None
    #: FORECAST: places first inside the radii at a forecast time — the same fields plus
    #: ``forecast_at``.
    places_inside_forecast: Optional[List[Dict[str, Any]]] = None
    places_inside_forecast_count: Optional[int] = None


class CycloneExposuresResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    cyclone_exposures: Optional[List[CycloneExposure]] = None

    def __len__(self) -> int:
        return len(self.cyclone_exposures or [])


class EntitySearchResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    entities: Optional[List[Entity]] = None
    limit: Optional[int] = None

    def __len__(self) -> int:
        return len(self.entities or [])

    def __iter__(self) -> Iterator[Entity]:  # type: ignore[override]
        return iter(self.entities or [])


class EntityProfileResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    entity: Optional[Entity] = None
    #: The most recent linked events (``event_count`` is the total). Each carries
    #: ``link_kind`` — ``named_location`` (a report named this place as where it happened),
    #: ``named_target`` (named it as the target), ``named_subject`` (a report that was not about a
    #: physical event named it only as its subject), ``measured`` (a satellite measurement recorded
    #: near it — what was measured, not a report), ``within_boundary`` (a B.C. municipality or
    #: regional district: the event was placed inside its official boundary) or ``proximity`` (located within range, an
    #: association only) — with ``link_basis`` / ``confidence`` / ``distance_m``. Each also carries
    #: ``first_reported_at``, ``last_reported_at`` and ``occurred_at`` / ``occurred_at_precision``
    #: (the time the reporting gave; ``None`` when not stated or withheld on the plan). With
    #: ``as_of``, ``as_of_withheld`` names the times withheld because they fall after it and
    #: ``as_of_today_values`` names the title when it may have been rewritten since.
    events: Optional[List[Dict[str, Any]]] = None
    event_count: Optional[int] = None
    events_24h: Optional[int] = None
    claim_count: Optional[int] = None
    #: ``events`` follow the same window as ``signals.list``: on a plan without real-time, events
    #: last reported today (UTC) are left out of ``events`` and ``event_count``, and this says how
    #: many (``withheld``, a lower bound when ``withheld_at_least``), the last day listed
    #: (``readable_through``) and the plan that opens them (``required_plan``). ``None`` when
    #: nothing was left out.
    plan_lock: Optional[Dict[str, Any]] = None
    #: The ``as_of`` the history was read at (UTC), and which values are as they stood then and
    #: which are today's. ``None`` without ``as_of``.
    as_of: Optional[str] = None
    as_of_note: Optional[str] = None
    #: Only for the straits and canals where ship transits are measured: ``levels`` (newest
    #: first — ``as_of``, ``status`` usual/below/above, ``index`` (usual level = 100),
    #: ``change``, ``tanker_index``, ``revised``, and ``year_ago_index`` / ``usual_vs_year_ago`` /
    #: ``tanker_year_ago_index`` against the usual level a year earlier), ``withheld`` (the numbers need a plan with the
    #: full event detail), ``source`` and ``definition``. Ship counts are not returned.
    #: ``events`` lists the transit anomalies recorded at the place, newest first (up to 30,
    #: kept after the level returns to usual): ``event_id``, ``title``, ``started_at`` and
    #: ``direction`` (``fell`` / ``rose``) — read apart from ``events`` above, which follows the
    #: latest reporting and can leave them out. ``None`` means it could not be read.
    transit: Optional[Dict[str, Any]] = None
    #: The measurement series already stored for the place (nothing is measured on request).
    #: ``facility_heat`` — Sentinel-2 daytime readings of the facility's heat in the last 120 days,
    #: newest first (``date``, ``sensed_at``, ``scene_id``, ``hot_pixels``, ``radiance_sum``,
    #: ``background_cloud_share``, ``clear``, ``judgment`` / ``judgment_reason`` / ``z`` as recorded),
    #: the ``baseline`` seen from the latest reading (clear readings in the 90 days before it, the
    #: share with heat, the usual radiance, the latest ratio to it), ``definition``, ``limits`` and
    #: ``source``. ``nightlight_city`` — the night-light city whose measured area contains the place
    #: (the city's lights, not the place's), shaped like the ``cities`` of
    #: ``nightlight_anomalies``. ``watches`` — your own site watches on the place with the latest
    #: value of each measurement. ``withheld`` / ``plan_lock``: facility heat and night lights need
    #: the full event detail, and a withheld response does not say whether the place is measured.
    #: ``unreadable`` lists parts that could not be read. ``None`` means no series is stored.
    measurements: Optional[Dict[str, Any]] = None
    #: Whether the place falls in the Joint War Committee Listed Areas (war risk notification):
    #: ``circular`` (``reference``, ``date``, ``url``, ``listing_url``, ``checked_on``), ``status``
    #: (``inside`` / ``outside`` / ``check_line`` — too near a line or coast to say) and
    #: ``matches`` (``area``, ``basis`` ``named_country`` / ``defined_waters`` / ``inland_waters``
    #: (ports only), ``status``, ``reason``), with ``not_checked``. Rates and cover are not given.
    #: ``None`` when the place has neither a point nor a named country, and for a sea
    #: (``water_body``), which can cross a line.
    jwc_listed_areas: Optional[Dict[str, Any]] = None


class NavWarningsResponse(_Model):
    """Announced firing and exercise areas (``nav_warnings.list`` / ``nav_warnings.for_event``).

    ``list`` fills ``warnings`` and the window ``from_`` (JSON ``from``) / ``to`` (now to 72 hours
    ahead). ``for_event`` fills ``event_id``, ``overlaps`` (``relation`` ``inside`` or ``near``,
    ``area_label``, ``warning``), the window checked and ``not_checked`` (``no_point`` /
    ``no_time``). Each warning has ``msg_id``, ``kind``, ``subject``, ``schedule_text``,
    ``active_from``, ``active_until``, ``cancel_at``, ``areas`` (``polygon`` rings or ``circle``
    centres with ``radius_nm``, coordinates as [lng, lat]), ``bbox``, ``source_url``,
    ``last_seen_at``, ``cleared_at`` and, in the list, ``body``. ``feed`` has ``last_seen_at``,
    ``since`` and ``stale``. ``basis`` is ``found`` or ``plan_locked`` (see ``plan_lock``).
    A warning announces an area and a schedule, not a ship's position (``note``).
    """

    meta: Optional[Dict[str, Any]] = None
    basis: Optional[str] = None
    from_: Optional[str] = Field(default=None, alias="from")
    to: Optional[str] = None
    warnings: Optional[List[Dict[str, Any]]] = None
    event_id: Optional[str] = None
    not_checked: Optional[str] = None
    overlaps: Optional[List[Dict[str, Any]]] = None
    feed: Optional[Dict[str, Any]] = None
    note: Optional[str] = None
    attribution: Optional[str] = None
    plan_lock: Optional[Dict[str, Any]] = None


class VesselResponse(_Model):
    """Where a vessel was reported (``vessels.get``), or the vessels an event names.

    ``vessels.for_event`` fills ``vessels``; ``vessels.get`` fills ``vessel``; ``vessels.roster``
    fills ``roster`` (``observed_count`` — ships observed since ``since``, not the full fleet —
    ``unlocated_count``, ``stale_days``, ``by_navy``, ``coverage`` — each source's
    ``last_fetched_at``, ``gaps`` (fetch gaps of 3 hours or more) and ``gaps_recorded_since`` —
    ``notes`` and ``vessels``: each
    ship's ``latest`` and ``latest_point`` report, ``days_since_observed``, ``unlocated`` and
    ``observer`` — ``third_party_official`` or ``own_navy``).

    ``basis`` is ``found``, ``not_found`` (no report in the last 30 days) or ``plan_locked``
    (needs the full event detail — see ``plan_lock``). ``vessel`` / each of ``vessels`` has
    ``vessel_key``, ``navy``, ``hull``, ``name``, ``since``, ``observations`` (newest first:
    ``observed_on``, ``source``, ``source_name``, ``place``, ``point`` or null, ``published_late``,
    ``reports``) and ``line`` (up to 10 points, ``n`` = 1 the oldest). The line joins observed
    positions; it is not the route sailed.

    For aircraft types and ground units (``kind`` is ``aircraft`` or ``ground_unit``):
    ``vessels.asset_log`` fills ``asset`` (``asset_key``, ``country``, ``label``, ``echelon``,
    ``since``, ``activity`` — newest first, one row per event that reports it operating, with
    ``occurred_at``, ``place``, ``point`` (the event's point, not the unit's), ``report_count``,
    ``distinct_outlets``, ``country_basis`` and ``sources`` (each report's ``field``,
    ``matched_text``, ``url``, ``host``, ``title``, ``published_at``; empty with
    ``sources_withheld`` when the plan withholds sources) — ``other_mentions`` and ``notes``);
    ``vessels.for_event(..., kind=...)`` fills ``assets`` (each with its ``role``); and
    ``vessels.roster(kind=...)`` fills ``roster`` (``unit_count``, ``by_country``, ``units``). A row
    is one event naming the type or unit, not a sortie or an airframe.
    """

    meta: Optional[Dict[str, Any]] = None
    kind: Optional[str] = None
    basis: Optional[str] = None
    vessel: Optional[Dict[str, Any]] = None
    event_id: Optional[str] = None
    vessels: Optional[List[Dict[str, Any]]] = None
    asset: Optional[Dict[str, Any]] = None
    assets: Optional[List[Dict[str, Any]]] = None
    roster: Optional[Dict[str, Any]] = None
    plan_lock: Optional[Dict[str, Any]] = None
    rules: Optional[Dict[str, Any]] = None


class ReferenceResponse(_Model):
    """What a named place, facility or actor is, quoted from the public encyclopedia.

    ``basis`` says what happened: ``stored`` / ``fetched`` (an article), ``not_found`` (no
    matching article — not a sign the name is unimportant), ``unavailable`` (the source could
    not be reached; a temporary failure) or ``plan_locked`` (part of the full event detail —
    see ``plan_lock``). Show ``attribution`` and the image licence wherever you display it.
    """

    meta: Optional[Dict[str, Any]] = None
    query: Optional[Dict[str, Any]] = None
    basis: Optional[str] = None
    #: ``title`` / ``short_description`` / ``extract`` / ``page_url`` / ``facts`` and ``image``
    #: (``url`` / ``license`` / ``credit`` / ``file_page``; only images whose licence was read).
    profile: Optional[Dict[str, Any]] = None
    plan_lock: Optional[Dict[str, Any]] = None
    attribution: Optional[str] = None


class RelatedEventsResponse(_Model):
    """The relations recorded for one event. Nothing is inferred on request."""

    meta: Optional[Dict[str, Any]] = None
    anchor: Optional[Dict[str, Any]] = None
    #: Registry facilities this event is linked to, each with ``other_count`` (the total) and
    #: ``listed`` (how many of those appear in ``related``).
    facilities: Optional[List[Dict[str, Any]]] = None
    #: Places this event names that were resolved on the map, with the same counts.
    places: Optional[List[Dict[str, Any]]] = None
    #: Other events, each with ``shares``: ``kind`` ``facility`` (the same registry facility),
    #: ``place`` (the same named place, town or finer) or ``relation`` (stored when the events were
    #: processed, e.g. ``same_campaign`` with ``model_p`` and ``basis`` — why it was stored:
    #: ``possible_duplicate``, ``related_event`` or ``kept_apart_distance``, None on older records —
    #: or ``part_of`` with ``role`` ``parent`` /
    #: ``child`` and a ``note`` — the part's casualties may already be in the broader event's count).
    #: A shared location is not a shared cause.
    related: Optional[List[Dict[str, Any]]] = None
    #: Reports of the same event that were merged into it.
    merged_in: Optional[List[Dict[str, Any]]] = None
    accounting: Optional[Dict[str, Any]] = None
    #: What your plan withheld and which plan opens it; None when nothing was withheld.
    plan_lock: Optional[Dict[str, Any]] = None


class Watch(_Model):
    """One Watchlist entry: a target (area, canonical event or site), its capabilities and state."""

    id: Optional[str] = None
    name: Optional[str] = None
    status: Optional[str] = None
    target_type: Optional[str] = None
    #: needs_attention / changed_today / awaiting_data / stable — meaningful-change based.
    bucket: Optional[str] = None
    created_from: Optional[str] = None
    created_at: Optional[str] = None
    notify_email: Optional[bool] = None
    #: Also post this watch's notifications to your connected Slack / Discord channel. Default off.
    notify_chat: Optional[bool] = None
    #: Area watches only: notify when a NEW scene covers this area. Default off.
    imagery_alerts: Optional[bool] = None
    #: The newest scene seen over this area (collection, scene_id, acquired_at). Availability —
    #: it says a look is now possible, never what is in the scene.
    latest_imagery: Optional[Dict[str, Any]] = None
    area: Optional[Dict[str, Any]] = None
    measurements: Optional[List[Dict[str, Any]]] = None
    questions: Optional[List[Dict[str, Any]]] = None
    #: Event watches: the event in the current corpus — ``watched_id``, ``event_id`` (the event
    #: it was merged into, if any), ``merged``, ``retracted``, ``event`` (its current state) and the
    #: developments of the last 24 hours.
    signal: Optional[Dict[str, Any]] = None
    #: Site watches: ``scale`` (facility / city / country), ``radius_m``, ``country_code``,
    #: ``lat``/``lng``, ``bbox``, the registry ``entity`` (None for a point you placed) and
    #: ``events`` (``count``, ``events_24h``, ``notable_24h`` and ``latest`` — each with ``basis``:
    #: ``named`` / ``nearby`` / ``country``; ``plan_lock`` counts the events reported today (UTC)
    #: that a plan without real-time leaves out of ``latest`` and ``count``).
    site: Optional[Dict[str, Any]] = None
    #: Vessel watches: ``vessel_key``, ``name``, ``locked`` (your plan does not open it), the number
    #: of ``observations`` in the last 30 days, how many are ``on_map``, and the ``latest``.
    vessel: Optional[Dict[str, Any]] = None
    #: Route watches: the ``route`` line, ``band_km``, ``triggers`` and the ``latest_trigger``.
    route: Optional[Dict[str, Any]] = None
    #: What the watch was created from, as recorded then. None when nothing was recorded.
    seed_evidence: Optional[Any] = None
    latest_change: Optional[Dict[str, Any]] = None
    #: The named list this watch belongs to (``{"id", "name"}``), from ``watches.create_many``.
    list: Optional[Dict[str, Any]] = None
    #: Notes, threads and replies kept against this watch, newest first. A note with a
    #: ``title`` is a thread; one with a ``parent_id`` is a reply to it. Only the single-watch
    #: read fills this; the list read leaves it None.
    notes: Optional[List[Dict[str, Any]]] = None
    #: When anything about this watch last changed. Only set when the list was read with
    #: ``updated_since`` or a cursor.
    changed_at: Optional[str] = None


class WatchNoteResponse(_Model):
    """A saved note. Append-only; with a confidence it is a judgment and supersedes the last."""

    meta: Optional[Dict[str, Any]] = None
    note: Optional[Dict[str, Any]] = None


class WatchNoteDeleteResponse(_Model):
    """The note is gone; the deletion itself stays in the account's action log."""

    meta: Optional[Dict[str, Any]] = None
    deleted: Optional[str] = None


class Notification(_Model):
    """One change a watch reported (the Notification Center, the bell in the app).

    ``locked`` is True when the key owner's plan does not open the value; ``lock_plan`` names the
    cheapest plan that does. ``change`` is None when there is no before/after or it was withheld.
    """

    id: int
    kind: str
    kind_label: Optional[str] = None
    #: One-line statement of the change (withheld values are not in it).
    line: str = ""
    at: Optional[str] = None
    created_at: Optional[str] = None
    read_at: Optional[str] = None
    emailed_at: Optional[str] = None
    #: ``{"id", "name", "target_type", "path"}``.
    watch: Optional[Dict[str, Any]] = None
    #: ``{"label", "from", "to"}``.
    change: Optional[Dict[str, Any]] = None
    hosts: List[str] = []
    locked: bool = False
    lock_plan: Optional[str] = None
    #: The event it points at (event and site watches): ``{"id", "title", "location", "severity"}``.
    event: Optional[Dict[str, Any]] = None
    #: A newly linked event (``related_event``): ``{"id", "title", "location", "severity",
    #: "summary", "shares", "why", "watching"}``. ``summary`` is what happened, ``why`` says in
    #: sentences how the two events are linked, ``watching`` whether you already watch it. Only
    #: links where both events are at (or name) the shared place or facility, or a recorded
    #: campaign, become notifications.
    related_event: Optional[Dict[str, Any]] = None


class NotificationsPage(_Model):
    notifications: List[Notification] = []
    #: Your total unread, regardless of the filters.
    unread_count: int = 0
    next_cursor: Optional[str] = None

    def __iter__(self) -> Iterator[Notification]:  # type: ignore[override]
        return iter(self.notifications)

    def __len__(self) -> int:
        return len(self.notifications)


class NotificationsReadResponse(_Model):
    #: How many notifications were marked read by this call.
    updated: int = 0
    #: Your unread total after the call.
    unread_count: int = 0


class NotificationChannel(_Model):
    """Your channel for watch notifications: Slack, Discord or a signed webhook.

    The URL and the webhook signing secret are never returned.
    """

    #: ``slack``, ``discord`` or ``webhook``.
    provider: Optional[str] = None
    #: The channel name as the provider reported it (Slack gives ``#name``; Discord gives none);
    #: the host for a webhook.
    channel_label: Optional[str] = None
    #: The Slack workspace or Discord server name, when the provider reported it.
    workspace_label: Optional[str] = None
    connected_at: Optional[str] = None
    last_delivered_at: Optional[str] = None
    #: Set when the channel stopped accepting messages (webhook removed, app uninstalled, or 24
    #: failed deliveries in a row). Nothing is delivered until it is connected again.
    disabled_at: Optional[str] = None
    last_error: Optional[str] = None
    #: Failed deliveries in a row (0 after a success).
    consecutive_failures: int = 0
    #: True while a webhook's ownership check is pending: no watch notifications are delivered
    #: until the endpoint answers a signed delivery (the verification POST, or
    #: ``notifications.channel.test()``) with 2xx. Always False on servers without the check.
    pending_verification: bool = False


class NotificationWebhookVerification(_Model):
    #: Whether the endpoint answered the signed ``webhook.verification`` POST with 2xx.
    delivered: bool = False
    #: ``HTTP <status>`` or the connection failure; never the endpoint's response body.
    error: Optional[str] = None


class NotificationChannelResponse(_Model):
    #: The connected channel, or None.
    channel: Optional[NotificationChannel] = None
    #: Providers this server can connect (``slack``, ``discord``, ``webhook``).
    available_providers: List[str] = []


class NotificationWebhookResponse(_Model):
    """A registered webhook. ``signing_secret`` is returned only here — keep it."""

    channel: Optional[NotificationChannel] = None
    #: HMAC-SHA256 key for ``X-Delta-Signature``: ``t=<unix>,v1=<hex HMAC(secret, "<t>.<body>")>``.
    signing_secret: str = ""
    #: The ownership check sent on registration, or None on servers without the check.
    verification: Optional[NotificationWebhookVerification] = None


class NotificationReplayResponse(_Model):
    #: Changes delivered again.
    replayed: int = 0
    #: POSTs the webhook accepted (one per watch).
    deliveries: int = 0
    #: POSTs the webhook did not accept.
    failed: int = 0
    #: More than 200 changes were in the window; call again with ``since`` after the last one.
    truncated: bool = False
    since: Optional[str] = None
    until: Optional[str] = None


class NotificationChannelDisconnectResponse(_Model):
    disconnected: bool = False


class NotificationChannelTestResponse(_Model):
    #: Whether the provider accepted the test message.
    delivered: bool = False
    error: Optional[str] = None
    #: True when the provider said the channel is gone; the connection was stopped.
    disabled: bool = False


class WatchesResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    watches: Optional[List[Watch]] = None
    buckets: Optional[Dict[str, int]] = None
    limits: Optional[Dict[str, Any]] = None

    def __len__(self) -> int:
        return len(self.watches or [])

    def __iter__(self) -> Iterator[Watch]:  # type: ignore[override]
        return iter(self.watches or [])


class WatchResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    watch: Optional[Watch] = None
    #: For event watches: the full event thread (timeline + sources); None otherwise.
    thread: Optional[Dict[str, Any]] = None
    already_existed: Optional[bool] = None
    #: On create: the target was already watched and closed, and this call opened that watch again.
    reopened: Optional[bool] = None
    #: On a single-watch read that asked for the passes (metered): which satellites can image the
    #: target, when, and whether an order is needed. None otherwise.
    next_passes: Optional[Dict[str, Any]] = None
    #: Site watches on create: whether a measurement was created (``created``, ``metric``,
    #: ``reason`` when it was not, ``metering``).
    measurement: Optional[Dict[str, Any]] = None


class WatchListSummary(_Model):
    """A named list that site watches are grouped into (``watches.create_many``)."""

    id: Optional[str] = None
    name: Optional[str] = None
    #: One daily summary email for the whole list.
    digest_email: Optional[bool] = None
    created_from: Optional[str] = None
    created_at: Optional[str] = None
    #: Active watches in the list.
    site_count: Optional[int] = None


class WatchListsResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    lists: Optional[List[WatchListSummary]] = None

    def __len__(self) -> int:
        return len(self.lists or [])

    def __iter__(self) -> Iterator[WatchListSummary]:  # type: ignore[override]
        return iter(self.lists or [])


class WatchBulkRow(_Model):
    """One input row of ``watches.create_many``, in order.

    ``status`` is ``created``, ``already_existed`` (moved into the list, no slot used),
    ``over_limit`` (not created: no active-watch slot left), ``duplicate_in_request``,
    ``invalid`` (see ``reason``) or ``failed``.
    """

    index: Optional[int] = None
    status: Optional[str] = None
    watch_id: Optional[str] = None
    reason: Optional[str] = None


class WatchBulkResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    #: ``{"id", "name"}`` of the list the sites were put in, or None when they were created as individual watches.
    list: Optional[Dict[str, Any]] = None
    rows: Optional[List[WatchBulkRow]] = None
    counts: Optional[Dict[str, int]] = None
    #: ``{"max_active", "used_active", "remaining", "extra_watches"}`` after this request.
    limits: Optional[Dict[str, Any]] = None
    #: Present when rows were over the limit: which plan allows more.
    denial: Optional[Dict[str, Any]] = None


class WatchDeleteResponse(_Model):
    meta: Optional[Dict[str, Any]] = None
    deleted: Optional[str] = None
    #: What went with the watch: bound monitored areas and standing orders are removed too.
    removed: Optional[Dict[str, int]] = None


class Assessment(_Model):
    """Result of an AI assessment of a signal (metered on your token balance).

    ``content`` is the model's assessment (summary, observability, recommended sensors,
    confidence axes). It was typed ``str`` until 2026-09-07 — the server has always sent an
    object, so every real response would have failed validation; only the test double sent a
    string. Shape is server-defined and documented at ``/docs/api``.

    ``context`` is deterministic, not model prose: the event's normalized target, AOI bbox,
    observability and quality verdict, and an ``imagery_handoff`` whose ``parameters`` are the
    exact :meth:`~offnadir_delta.resources.imagery.Imagery.search` inputs — pass them through
    unchanged to get real pre/post scene candidates.

    On a pre-charge rejection (``not_observable`` / ``not_assessed`` / ``needs_repair``) the
    server returns ``status``/``reason``/``charged: 0`` instead, and ``content``/``meta`` are
    absent.
    """

    kind: Optional[str] = None
    cached: bool = False
    model: Optional[str] = None
    content: Optional[Dict[str, Any]] = None
    #: Deterministic collection context, including ``imagery_handoff``.
    context: Optional[Dict[str, Any]] = None
    meta: Optional[AggMeta] = None
    #: Present only on a pre-charge rejection:
    #: ``not_observable`` | ``not_assessed`` | ``needs_repair``.
    status: Optional[str] = None
    reason: Optional[str] = None
    reason_codes: Optional[List[str]] = None

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None

    @property
    def imagery_handoff(self) -> Optional[Dict[str, Any]]:
        """The ``search_imagery`` call this assessment hands off to, or ``None``."""
        return (self.context or {}).get("imagery_handoff")


class AnalystBrief(_Model):
    """Result of an analyst question (metered 5-123 tokens on your token balance)."""

    #: The structured brief (summary, findings, ...). Shape is server-defined.
    brief: Any = None
    meta: Optional[AggMeta] = None

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None


class AnalystJobPending(_Model):
    """202 from the analyst — the run is still going in the background.

    Poll :meth:`~offnadir_delta.resources.intelligence.IntelligenceResource.get_job`
    with ``job_id`` (free) until the job is ``done``, or re-send the same
    ``idempotency_key``; the run is charged only when it completes.
    """

    job_id: str
    status: str = "processing"
    poll_url: Optional[str] = None
    #: ``stage``, ``completed_steps`` and ``total_steps``.
    progress: Optional[Dict[str, Any]] = None
    #: ``minimum`` and ``maximum`` tokens. The maximum is fixed for this run and never exceeded.
    estimated_charge: Optional[Dict[str, Any]] = None
    retry_after_seconds: Optional[int] = None
    message: Optional[str] = None


class AnalystJob(_Model):
    """State of an async analyst run (free ``GET /api/v1/analyst/{job_id}``).

    ``status`` is ``processing``, ``done``, or ``error``. On ``done`` the
    ``brief`` and ``meta.tokens`` are populated; on ``error`` the ``error``
    message is (and nothing was charged). Timestamps are ISO 8601 UTC.
    """

    job_id: str
    status: str
    #: The structured brief (summary, findings, ...). Shape is server-defined.
    brief: Any = None
    #: ``stage``, ``completed_steps`` and ``total_steps`` (equal only when the job is ``done``).
    progress: Optional[Dict[str, Any]] = None
    #: On ``done``: the brief as claims with evidence classes, findings and citations.
    structured: Optional[Dict[str, Any]] = None
    #: On ``done``: the quality checks — ``status`` is ``complete`` or ``partial``.
    result_quality: Optional[Dict[str, Any]] = None
    #: On ``done``: when the analysis was generated and its evidence cutoff (a stored brief is
    #: returned).
    freshness: Optional[Dict[str, Any]] = None
    idempotency_key: Optional[str] = None
    result_schema_version: Optional[str] = None
    #: Always False: polling is free.
    chargeable: Optional[bool] = None
    error: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    meta: Optional[AggMeta] = None

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None


# ── Collection planning / tasking (SDK 0.4.0) ──────────────────────────────────
#
# These reach the half of the product a GEOINT collection manager actually works in:
# which events are worth imaging, what sensor class each needs, and when a satellite
# can next see the target. They were reachable over REST and MCP long before the SDK
# exposed them (measured 2026-07-28: 10 of 21 operations had no SDK surface at all).


class ImageryPlanStep(_Model):
    """One collection searched exactly once against the event footprint."""

    collection: Optional[str] = None
    #: Why this collection is in the plan (all-weather look, cloud-free optical, ...).
    query_reason: Optional[str] = None
    #: Stable key for the search this step issued — identical steps share it.
    dedupe_key: Optional[str] = None
    returned_count: Optional[int] = None
    usable_count: Optional[int] = None
    #: ``ready`` / ``not_ready`` / ... for the SAR change-detection pair, when applicable.
    sar_pair_status: Optional[str] = None
    #: With ``as_of``: the same counts as ``ImageryMeta.as_of_scenes``, for this collection.
    as_of_scenes: Optional[Dict[str, int]] = None
    scene_ids: Optional[List[str]] = None


class ImageryPlan(_Model):
    event_id: Optional[str] = None
    #: True when the id you passed had been folded into another event; ``event_id`` is that event.
    merged_from_request: Optional[bool] = None
    analysis_goal: Optional[str] = None
    steps: List[ImageryPlanStep] = []
    #: Searches suppressed because an identical one already ran.
    skipped_duplicates: Optional[Any] = None
    #: Screening / detection / identification capability separation.
    capability: Optional[Any] = None
    #: A VHR recommendation NEVER invalidates what the open catalogue already showed.
    vhr_recommendation: Optional[Any] = None
    summary: Optional[str] = None


class ImageryPlanResponse(_Model):
    plan: Optional[ImageryPlan] = None
    summary: Optional[str] = None
    meta: Optional[AggMeta] = None

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None


class PriorityTarget(_Model):
    """One ranked collection target — an event stage 6 placed as a point, with a real sensor
    recommendation and a resolution class. Ranked by ``importance`` (severity first, then
    breadth of reporting and market exposure), which is an ordering aid, not a probability."""

    event_id: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None
    category: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    #: [minLon, minLat, maxLon, maxLat] when stage 6 wrote a footprint.
    aoi: Optional[List[float]] = None
    #: Which sensor class answers this target: ``coarse`` / ``hr`` (free Sentinel-class) /
    #: ``vhr`` (commercial sub-metre).
    spec_class: Optional[str] = None
    rs_level: Optional[str] = None
    rs_level_label: Optional[str] = None
    sensor: Optional[str] = None
    importance: Optional[float] = None
    stage: Optional[str] = None
    distinct_hosts: Optional[int] = None
    market_impact: Optional[List[str]] = None
    quality_status: Optional[str] = None
    #: True for a ``vhr`` target located only to the town level (stage ``localized``): a single
    #: high-resolution frame on its point often misses the site, so screen it with Sentinel-1/2
    #: and pin the site down before ordering.
    vhr_held_for_location: Optional[bool] = None
    #: When the event was first reported. Before the window means older news still being covered.
    first_reported_at: Optional[str] = None
    #: When the event happened, as the reporting states it; ``occurred_at_unknown`` says why it is
    #: ``None``: ``not_stated``, ``not_measured`` or ``withheld_by_plan``.
    occurred_at: Optional[str] = None
    occurred_at_precision: Optional[str] = None
    occurred_at_unknown: Optional[str] = None


class Priority(_Model):
    """The ranking body. Counts are stated separately from the returned slice, so a
    reader can tell "3 returned" from "3 exist" — the population note names what is
    (and is not) comparable with the other aggregate endpoints."""

    total_available: Optional[int] = None
    eligible_count: Optional[int] = None
    returned: Optional[int] = None
    #: Per-gate drop counts; ``eligible_count + sum(excluded) == total_available`` closes in
    #: the response.
    excluded: Optional[Any] = None
    #: How many candidates were read to rank, and whether only the top page could be read.
    examined: Optional[int] = None
    page_capped: Optional[bool] = None
    by_spec_class: Optional[Any] = None
    #: How many of the examined candidates are ``vhr`` targets located only to the town level
    #: (each marked ``vhr_held_for_location`` on its target).
    vhr_held_for_location: Optional[int] = None
    top_priorities: List[PriorityTarget] = []
    population: Optional[str] = None
    population_detail: Optional[Any] = None


class PriorityResponse(_Model):
    priority: Optional[Priority] = None
    summary: Optional[str] = None
    meta: Optional[AggMeta] = None

    @property
    def targets(self) -> List[PriorityTarget]:
        """The ranked slice, or ``[]`` — saves reaching through ``priority``."""
        return self.priority.top_priorities if self.priority else []

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None


class ObservabilityEvent(_Model):
    event_id: Optional[str] = None
    headline: Optional[str] = None
    location: Optional[str] = None
    category: Optional[str] = None
    #: Delta GEOINT score (1-5), or None when not assessed.
    geoint_level: Optional[int] = None
    rs_level: Optional[str] = None
    rs_target: Optional[str] = None
    #: [minLon, minLat, maxLon, maxLat] when stage 6 wrote a footprint.
    aoi: Optional[List[float]] = None
    occurred_at: Optional[str] = None
    last_reported_at: Optional[str] = None
    stage: Optional[str] = None
    #: "The sensor can resolve it" and "collection may be pointed at it" are different
    #: questions; this is the latter.
    collection_ready: Optional[bool] = None
    #: False when the coordinate is a country or province centroid, not the event site.
    plottable: Optional[bool] = None


class Survey(_Model):
    """What ``sensor`` can and cannot resolve in the window. The not-observable count is
    reported alongside the observable one deliberately: an exhaustive survey that only
    showed hits would read as coverage it does not have."""

    sensor: Optional[str] = None
    total_in_window: Optional[int] = None
    #: How many of the window were read (the top page); the counts below are over these.
    examined: Optional[int] = None
    page_capped: Optional[bool] = None
    observable_count: Optional[int] = None
    not_observable_count: Optional[int] = None
    collection_ready_count: Optional[int] = None
    by_rs_level: Optional[Any] = None
    events: List[ObservabilityEvent] = []
    population: Optional[str] = None
    population_detail: Optional[Any] = None
    population_note: Optional[str] = None


class ObservabilityResponse(_Model):
    """Which events a given sensor can actually resolve, exhaustively."""

    survey: Optional[Survey] = None
    summary: Optional[str] = None
    meta: Optional[AggMeta] = None

    @property
    def events(self) -> List[ObservabilityEvent]:
        return self.survey.events if self.survey else []

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None


class SatellitePass(_Model):
    """One geometric viewing opportunity — NOT a scheduled acquisition.

    ``access`` says what the opportunity actually is: a systematic sensor acquires on a
    fixed plan (free data), an agile one only images if somebody tasks it. Reading a pass
    as "an image will exist" is the mistake this field exists to prevent.
    """

    satellite: Optional[str] = None
    #: Groups the constellation (``iceye``, ``sentinel-1``, ...) for de-duplication.
    family_key: Optional[str] = None
    sensor: Optional[str] = None
    #: ``systematic`` (acquires on a fixed plan) vs ``agile`` (must be tasked).
    collection_mode: Optional[str] = None
    access: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    peak: Optional[str] = None
    #: True when the pass has already happened.
    is_past: Optional[bool] = None
    duration_min: Optional[float] = None
    peak_elevation_deg: Optional[float] = None
    off_nadir_deg: Optional[float] = None
    #: Incidence angle at the target at peak.
    incidence_deg: Optional[float] = None
    ground_distance_km: Optional[float] = None
    direction: Optional[str] = None
    solar_elevation_deg: Optional[float] = None
    sunlit: Optional[bool] = None
    tle_epoch: Optional[str] = None
    #: Age of the orbital elements used — stale elements widen the real window.
    tle_age_days: Optional[float] = None
    #: Starter and up (None on Free — see ``PassesResponse.ordering_layer["plan_lock"]``): whether the
    #: operator still takes an order for this pass and in which tier. ``verdict`` is ``standard``,
    #: ``priority_only`` (past the normal cut-off; only a priority tier such as Planet Assured Express
    #: remains), ``closed``, ``terms_unverified`` (operator terms not confirmed — no cut-off given) or
    #: ``systematic``. ``tiers``, ``standard_order_by``, ``price_hint`` (published multipliers and list
    #: prices only), ``performance_incidence`` (the pass incidence against each imaging mode's
    #: performant range — ``out_of_performance_range`` when no mode commits its performance; ICEYE today)
    #: and ``source`` (URL and date the terms were checked).
    ordering: Optional[Dict[str, Any]] = None
    #: Starter and up: geometric resolution estimate at this angle (optical, confirmed nadir GSD only).
    effective_gsd: Optional[Dict[str, Any]] = None
    #: Starter and up, optical passes: forecast cloud area fraction at the pass time (MET Norway).
    cloud_forecast: Optional[Dict[str, Any]] = None
    #: Whether the pass fits the cycle on which this place was recently acquired: ``state``
    #: (``on_observed_cycle`` / ``not_on_observed_cycle`` / ``no_recent_acquisitions`` /
    #: ``unchecked``), ``scene_datetime`` and ``lookback_days``. Read from past scenes, not from the
    #: operator's acquisition plan.
    acquisition_history: Optional[Dict[str, Any]] = None


class EndedPass(SatellitePass):
    """A routinely collecting satellite's pass that ended in the last 24 h (``status``
    ``ended_catalog_unchecked``). Not an opportunity any more — but it may already have been
    acquired and not yet be in the imagery catalogue. Not checked against the catalogue.
    """

    status: Optional[str] = None


class PassesMeta(AggMeta):
    """What was computed, and the counts over the whole window."""

    #: ``lat`` / ``lon`` of the one target (None with ``points``).
    target: Optional[Dict[str, Any]] = None
    window: Optional[Dict[str, Any]] = None
    #: Every pass in the window, not only the ones listed. With ``points`` the counts are on each
    #: point instead, and these are None.
    total_passes: Optional[int] = None
    by_family: Optional[Dict[str, int]] = None
    families_considered: Optional[List[str]] = None
    #: Every family this prediction can compute.
    covered_families: Optional[List[str]] = None
    #: Requested families it does not compute — their absence does not mean "no pass".
    not_covered: Optional[List[str]] = None
    satellites_evaluated: Optional[int] = None
    #: The time the answer was recomputed for, with a note, when ``as_of`` was given.
    as_of: Optional[str] = None
    as_of_note: Optional[str] = None
    #: Always True: geometric opportunities, not a booked collection.
    geometry_only: Optional[bool] = None
    acquisition_plan_verified: Optional[bool] = None
    #: Families whose ``acquisition_history`` was checked.
    acquisition_history_families: Optional[List[str]] = None
    #: With ``points`` only: ``mode`` is ``"points"`` and ``points`` is how many were computed.
    mode: Optional[str] = None
    points: Optional[int] = None


class PassesResponse(_Model):
    passes: List[SatellitePass] = []
    #: Passes left out of ``passes`` because they had already ended (newest first, at most 5,
    #: systematic only). Search the catalogue for that date before treating the next pass as the
    #: first chance. Not counted in ``meta.total_passes``.
    ended_passes: List[EndedPass] = []
    #: With ``points=...`` only (``passes`` is then empty): one dict per point, in the order given —
    #: ``id``, ``target``, ``total_passes`` and ``by_family`` (every pass at that point),
    #: ``first_passes`` (the FIRST opportunity of each family, soonest first, same fields as a pass),
    #: ``ended_passes``, ``today_events`` and their statuses. A point sent with conditions also has
    #: ``matches`` (``passes``, ``total``, ``by_family``,
    #: ``first_by_family``, ``considered``, ``omitted``, ``criteria``, ``deadline_beyond_window``).
    points: List[Dict[str, Any]] = []
    #: Only when a point has a delivery deadline: the delivery times each operator publishes, keyed by
    #: ``family_key`` (``options`` in hours after acquisition, ``note``, ``source``).
    delivery_terms: Optional[Dict[str, Dict[str, Any]]] = None
    #: The ordering layer: ``basis`` (``included`` | ``plan_locked``), ``plan_lock`` (the locked
    #: sections and the plan that opens them), ``today_events`` (events reported today within 50 km,
    #: each with the path to ``collection.plan``), statuses, notes and attribution.
    ordering_layer: Optional[Dict[str, Any]] = None
    #: All plans: who can request each satellite family considered, keyed by ``family_key`` (each
    #: pass carries ``family_key``). Each route has ``kind`` (``open_data`` | ``commercial`` |
    #: ``national_agency``), ``org``, ``url`` and, for ``national_agency``, ``eligible`` (who may use
    #: it), with the date the contact page was checked. Delta does not broker tasking.
    order_routes: Optional[Dict[str, List[Dict[str, Any]]]] = None
    #: False when orbital elements could not be refreshed — treat windows as indicative.
    retrieval_ok: Optional[bool] = None
    freshness: Optional[Any] = None
    note: Optional[str] = None
    attribution: Optional[Any] = None
    summary: Optional[str] = None
    meta: Optional[PassesMeta] = None

    @property
    def tokens(self) -> Optional[TokenInfo]:
        return self.meta.tokens if self.meta else None


# ── Standing orders (SDK 0.4.0) ─────────────────────────────────


class StandingOrderSource(_Model):
    """The event an order was created from, for display. ``event_id`` is a uuid, or a number for an
    order created before 2026-09-25 (a record to read, not to look up)."""

    event_id: Optional[Union[str, int]] = None
    title: Optional[str] = None


class StandingOrder(_Model):
    """An area under continuous watch — the app's "Watch this area".

    Free to create, list and run: a weekly check that finds new events above the reporting bar
    sends a deterministic digest of them. No model is run and nothing is charged.
    """

    id: Optional[str] = None
    name: Optional[str] = None
    bbox: Optional[List[float]] = None
    #: Orders created now carry no question (None); older orders may still show theirs.
    question: Optional[str] = None
    cadence: Optional[str] = None
    categories: Optional[List[str]] = None
    #: The lowest Delta GEOINT score (``geoint_level``, 1-5) an event needs to be reported.
    min_geoint_level: Optional[int] = None
    notify_email: Optional[bool] = None
    active: Optional[bool] = None
    last_checked_at: Optional[str] = None
    last_run_at: Optional[str] = None
    next_due_at: Optional[str] = None
    #: How many checks in a row found nothing new.
    quiet_checks: Optional[int] = None
    total_runs: Optional[int] = None
    source: Optional[StandingOrderSource] = None
    #: Deprecated: the API does not return it (always None). Removed in the next major version.
    created_at: Optional[str] = None


class StandingOrdersResponse(_Model):
    orders: List[StandingOrder] = []
    #: What the caller's plan still allows (max orders, remaining slots).
    limits: Optional[Any] = None
    #: Deprecated: the API does not return it (always None). Removed in the next major version.
    summary: Optional[str] = None
    #: Deprecated: the API does not return it (always None). Removed in the next major version.
    meta: Optional[AggMeta] = None


class StandingOrderResponse(_Model):
    order: Optional[StandingOrder] = None
    #: The Watchlist entry the order joined. Pause, resume or remove the order through it
    #: (``client.watches.pause`` / ``resume`` / ``delete``). None if joining the Watchlist failed
    #: (the order itself was still created).
    watch_id: Optional[str] = None
    #: Deprecated: the API does not return it (always None). Removed in the next major version.
    summary: Optional[str] = None
    #: Deprecated: the API does not return it (always None). Removed in the next major version.
    meta: Optional[AggMeta] = None


class ServerVersion(_Model):
    """Build identity from the UNAUTHENTICATED probe — no key, no token charge.

    The three hashes fingerprint the tool contract: ``schema_hash`` covers the input
    schemas, ``description_hash`` the prose, ``descriptor_hash`` schemas + annotations.
    A client that caches a tool roster can detect drift by comparing them.
    """

    name: Optional[str] = None
    version: Optional[str] = None
    protocol_versions: Optional[List[str]] = None
    latest_protocol_version: Optional[str] = None
    tool_count: Optional[int] = None
    toolset: Optional[str] = None
    schema_hash: Optional[str] = None
    description_hash: Optional[str] = None
    descriptor_hash: Optional[str] = None
    build_sha: Optional[str] = None
    environment: Optional[str] = None


class IndexSample(_Model):
    """One scene, measured. ``count`` is the pixels inside the ring that contributed —
    a low count means the scene only clipped a sliver of the area."""

    date: Optional[str] = None
    sceneId: Optional[str] = None
    cloudCover: Optional[float] = None
    mean: Optional[float] = None
    median: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    count: Optional[int] = None


class SkippedScene(_Model):
    """A scene that exists but was not measured, and why. Never silently dropped."""

    sceneId: Optional[str] = None
    date: Optional[str] = None
    reason: Optional[str] = None


class IndexTrend(_Model):
    """The change between the FIRST and LAST measured scene.

    Not a regression: a handful of cloud-screened scenes at irregular spacing does not
    support a slope, so there is deliberately no rate and no confidence here. ``basis``
    says exactly that, and is the field to quote alongside ``change``.
    """

    first: Optional[Any] = None
    last: Optional[Any] = None
    change: Optional[float] = None
    direction: Optional[str] = None
    basis: Optional[str] = None


class IndexSeriesEstimate(_Model):
    """What a series would cover and cost. Returned by the FREE estimate call."""

    index: Optional[str] = None
    collection: Optional[str] = None
    bbox: Optional[List[float]] = None
    requested_range: Optional[Any] = None
    archive_start: Optional[str] = None
    #: True when the requested start predates the archive and was moved forward.
    clamped_to_archive: Optional[bool] = None
    #: Everything matching the query, from the catalog's own count — NOT the page that was read.
    scenes_found: Optional[int] = None
    #: How many of them this call actually looked at (one catalog page, newest first).
    scenes_examined: Optional[int] = None
    scenes_measurable: Optional[int] = None
    #: True when more scenes match than one call measures — the result is a sample.
    truncated: Optional[bool] = None
    #: Span of the EXAMINED candidates. Says nothing about how far the archive reaches: measured on
    #: one box, 322 scenes matched since 2015 while the newest page began 2023. Read ``notes``.
    candidate_date_span: Optional[Any] = None
    max_cloud_cover: Optional[float] = None
    estimated_tokens: Optional[float] = None
    per_scene_tokens: Optional[float] = None
    #: Plain sentences for the caveats above. Relay them with the numbers.
    notes: List[str] = []
    attribution: Optional[str] = None


class IndexSeriesEstimateResponse(_Model):
    summary: Optional[str] = None
    estimate: Optional[IndexSeriesEstimate] = None
    charged: Optional[bool] = None


class IndexSeries(_Model):
    """The measured series. ``skipped`` is as much of the answer as ``samples``."""

    index: Optional[str] = None
    collection: Optional[str] = None
    bbox: Optional[List[float]] = None
    samples: List[IndexSample] = []
    skipped: List[SkippedScene] = []
    #: Everything matching the query, from the catalog's own count.
    scenes_found: Optional[int] = None
    #: How many this call had in hand (one catalog page, newest first).
    scenes_examined: Optional[int] = None
    scenes_measured: Optional[int] = None
    clamped_to_archive: Optional[bool] = None
    trend: Optional[IndexTrend] = None
    notes: List[str] = []
    attribution: Optional[str] = None

    def __iter__(self) -> Iterator[IndexSample]:  # type: ignore[override]
        return iter(self.samples)

    def __len__(self) -> int:
        return len(self.samples)


class IndexSeriesResponse(_Model):
    summary: Optional[str] = None
    series: Optional[IndexSeries] = None
    meta: Optional[AggMeta] = None


class ShipDetectionScene(_Model):
    collection: Optional[str] = None
    item_id: Optional[str] = None
    item_url: Optional[str] = None
    bbox: Optional[List[float]] = None


class ShipDetectionResponse(_Model):
    """``/api/v1/ships``.

    ``caveats`` is not decoration: it states when the land mask was unavailable, how far
    from the coast detections were excluded, and when the scene covered only part of the
    requested area. Any of those change what ``count`` means, so quote them with it.
    """

    summary: Optional[str] = None
    count: Optional[int] = None
    #: GeoJSON FeatureCollection of the detections.
    ships: Optional[Any] = None
    caveats: List[str] = []
    scene: Optional[ShipDetectionScene] = None
    #: Algorithm version, configuration hash, land-mask source, sea ratio, coverage ratio.
    processing: Optional[Any] = None
    meta: Optional[AggMeta] = None


class VerifyCardImage(_Model):
    """One side (before or after) of a verify-by-satellite card.

    ``clear`` is true when the cloud over the box was measured at or under the card's threshold.
    ``clear == False`` is the least cloudy image found, not a clear one. ``cloud_over_box_pct`` is
    ``None`` only when it could not be measured. Show ``credit`` wherever ``chip_url`` is shown.
    """

    side: Optional[str] = None
    scene_id: Optional[str] = None
    collection: Optional[str] = None
    acquired_at: Optional[str] = None
    days_from_event: Optional[int] = None
    cloud_over_box_pct: Optional[float] = None
    clear: bool = False
    chip_url: Optional[str] = None
    stac_item_url: Optional[str] = None
    credit: Optional[str] = None


class VerifyCardImages(_Model):
    before: Optional[VerifyCardImage] = None
    after: Optional[VerifyCardImage] = None


class VerifyCardStatement(_Model):
    """A sentence about what the images can or cannot show. ``code`` is stable; ``text`` may be reworded."""

    code: str
    text: str


class VerifyCardRadar(_Model):
    collection: Optional[str] = None
    has_before: bool = False
    has_after: bool = False
    pair_status: Optional[str] = None


class VerifyCard(_Model):
    """``GET /api/v1/verify-card``: before/after Sentinel-2 imagery for a point and a day.

    ``can_say`` / ``cannot_say`` state which images exist, how cloudy they are and the limits of
    10 m imagery — never a confidence score. ``credits`` are the attribution lines to print
    wherever the images appear.
    """

    version: Optional[int] = None
    point: Optional[Dict[str, float]] = None
    event_date: Optional[str] = None
    event_time: Optional[str] = None
    box: Optional[List[float]] = None
    box_km: Optional[float] = None
    images: VerifyCardImages = Field(default_factory=VerifyCardImages)
    radar: Optional[VerifyCardRadar] = None
    can_say: List[VerifyCardStatement] = Field(default_factory=list)
    cannot_say: List[VerifyCardStatement] = Field(default_factory=list)
    next_optical_pass: Optional[str] = None
    credits: List[str] = Field(default_factory=list)
    searched: Optional[Dict[str, Any]] = None


class VerifyCardMeta(_Model):
    tokens: Optional[TokenInfo] = None


class VerifyCardResponse(_Model):
    card: VerifyCard
    meta: VerifyCardMeta = Field(default_factory=VerifyCardMeta)
