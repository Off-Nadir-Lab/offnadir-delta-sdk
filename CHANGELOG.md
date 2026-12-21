# Changelog

All notable changes to this project are documented here. This project adheres to
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [6.11.0] - 2026-12-20

### Added

- `SignalsPage.declared_targets` and `meta.declared_targets` (`signals.list`): targets a government or armed group, as reported,
  said it will or may attack, apart from the events. Statements, not events; no threat level; not an official advisory.
- `collection.priority(first_reported_since=...)` (and async): only events first reported at or after that time. Each target now
  carries `first_reported_at`, `occurred_at`, `occurred_at_precision` and `occurred_at_unknown` (why `occurred_at` is `None`:
  `not_stated`, `not_measured` or `withheld_by_plan`), so older events still being covered no longer read as new ones.
- `collection.passes(points=[...])`: a point can carry conditions — `deadline`, `deadline_type` (`collection` or `delivery`),
  `incidence_min`, `incidence_max`, `sun_elevation_min`, `satellites`. Its result then has `matches`: the three soonest passes
  that meet them and can still be ordered, with the number left out per reason, and `first_by_family`: the first pass of each
  satellite family that meets them (`None` when none does), so a family absent from the three is not read as having none.
  `PassesResponse.delivery_terms` holds the delivery times the operators publish, when a point has a delivery deadline.
- `entities.get(entity_id, as_of=...)` (and async): read a place's history as it stood at that time — only events
  recorded by then, with later report times withheld. Each event now carries `first_reported_at` and, on plans with the
  event facts, `occurred_at` / `occurred_at_precision`; `EntityProfileResponse.as_of` and `.as_of_note` report the replay.
- `imagery.search(as_of=...)` and `collection.plan(as_of=...)` (and async): answer from the scenes the catalogue had listed by
  that time. `Scene.catalogued_at` is when the catalogue listed a scene (None for `sentinel-1-rtc` and NISAR);
  `ImageryMeta.as_of`, `.as_of_note`, `.as_of_scenes` and `ImageryPlanStep.as_of_scenes` report the replay.

Fields the server already returned that were only in `model_extra`, now typed:

- `PassesResponse.meta` is a `PassesMeta`: `total_passes`, `by_family`, `target`, `window`, `covered_families`, `not_covered`,
  `as_of` and the rest. (The OpenAPI document listed `total_passes` and `by_family` beside `passes`; they are in `meta`.)
- `SatellitePass.incidence_deg` and `.acquisition_history`.
- `ImageryMeta.catalog_truncated`: `pre` / `post` true when that side of the event filled its catalogue page (`None` when neither did,
  or when the search was not split around an event).
- `Watch.vessel`, `.route`, `.seed_evidence` and `.changed_at`; `WatchResponse.reopened` and `.next_passes`.
- `Entity.wikidata_id`, `.name_basis`, `.local_name`, `.jurisdiction` and `.match`.
- `RelatedEventsResponse.plan_lock` and `MonitoredAreaResponse.watch_id`.
- `TokenInfo.allocation`, `.used_before`, `.used_after`, `.cached`, `.charge_status`, `.charge_reason` and
  `.maximum_promised` (Analyst runs); `AggMeta.window_clamp`; `AnalystBrief.meta.job_id`.

### Changed (server-side)

- `imagery.search(event_points=...)` with an event date: each entry of `ImageryMeta.points` also carries `post_scenes_covering` and
  `latest_post_scene_id`, `latest_post_datetime`, `latest_post_cloud_cover`, `latest_post_cloud_basis` — the newest covering scene
  after the event whatever its cloud, kept in `scenes` within `limit`. They are `None` without an event date. When
  `ImageryMeta.catalog_truncated` has `post` true, the count is a lower bound and a later scene may exist.
- `signals.list()`: an event whose reporting names only a county or district up to about 120 km across now has a point at its centre
  (`Signal.point_basis` `area_centroid`, `stage_reason` `located_to_named_county`, `precision_km` half its extent, at least 5 km). Before, a
  bbox search listed it only in `country_level_signals`.
- `collection.plan(event_timestamp=...)`: a value without a zone (`2026-12-06T04:00:00`) is read as UTC; before, the server
  read it in its own time zone. A time more than 24 hours outside `event_date` at the event location is refused with 400
  before any charge; a time within 24 hours of that local day is accepted. The docstring now says so.
- `developments.thread()` (`get_event_thread`) can carry `open_data`: the Vantor Open Data Program releases for the event's place and
  time, with the license (CC BY-NC 4.0) and who can use it (`None` while the server has the lookup off). `copernicus_ems` and
  `disaster_charter` also cover accident or infrastructure events whose title reports an explosion that is not an attack
  (`disaster_charter.hazards` can be `["explosion"]`, matched to the Charter's Explosive event activations).

- `signals.list(as_of=...)`: `Signal.as_of_today_values` now also names `title` and `summary` when reports joined the
  event after `as_of` — they may have been rewritten from those later reports, so a number in the title may be later than
  `as_of`. Before, only `reporting.distinct_hosts` was named there. The type is unchanged (`Optional[List[str]]`).
- `developments.thread(...)`: for a volcano in Japan, `result["official_alerts"]` now also lists the JMA ash forecasts
  (scheduled, flash, detailed) and observation reports on eruptions. Each entry of `issuances` carries `ash_forecast`
  (`valid_until`, `periods` with direction and distance) or `plume` (direction, height, time) in JMA's own words.
  `jma_ashfall_forecasts` and `jma_volcanic_observation_reports` are in `not_checked` only when they could not be read.
- `Signal.precision_km` with `point_basis` `named_waterway`: when the reports say only a direction from the strait or canal
  ("south of the Strait of Hormuz"), it is the waterway's full extent (about 212 km for Hormuz) instead of half. The
  docstring now says so.

## [6.10.0] - 2026-12-15

### Added

- `Signal.part_of` (`signals.list` / `get`): the broader event a row is stored as one incident within, with a note not to
  add the casualties of the two together. Part of the relations, so `None` on a plan without them.
- `signals.list(min_independent_sources=...)` (and `iterate`, async): only events with at least `2`, `3` or `5` independent
  sources — reports that repeat one statement by one agency or party count once. Events whose sources have not been counted
  yet (most events last reported before 2026-12-08) are left out; `meta.dropped_by_independent_sources_count` counts them.
  Needs a plan with event filters, like `min_publishers`.
- `SignalsPage.named_place_signals` and `meta.named_place` (`signals.list` with a bbox): events whose point is outside the
  bbox but whose reporting names a place inside it (one town of a wide storm). The first 10, not charged.
- `collection.plan(event_timestamp=...)` (and async): the event's time (ISO 8601) when known, so scenes from the event day
  are placed before or after the event instead of `same_day_unknown`. The server echoes it in `meta.event_timestamp`.
- `developments.thread()`: the server now returns `named_area` (the named places with their points, the named states and
  provinces with their boxes in `regions`, a box around them and the names without a point). The result stays a plain dict, so no upgrade is needed to read it. The docstring says how
  `corroborated` reads for ambiguous names and which values follow the event point when `as_of` is given.

- `NotificationChannel.pending_verification` and `NotificationWebhookResponse.verification` (`notifications.channel`):
  where the server checks webhook ownership, registering sends one signed `webhook.verification` POST, and watch
  notifications start only after the endpoint answers a signed delivery (that one, or `notifications.channel.test()`) with
  2xx. On servers without the check, `verification` is `None` and `pending_verification` is `False`.

Fields the server already returned that were only in `model_extra`, now typed:

- `MonitoredArea.area_id`, `.status` and `.metrics` (`client.monitoring`). The fields typed before (`id`, `metric`,
  `latest_value`, ...) are not in the server's response and were always `None`; they stay for compatibility. Read
  `area_id` for `monitoring.get()` and the values from `metrics`.
- `MonitoredAreasResponse.limits` and `.metering`, `MonitoredAreaResponse.metering`.
- `AnalystJob.progress`, `.structured`, `.result_quality`, `.freshness`, `.idempotency_key`, `.result_schema_version`
  and `.chargeable`; `AnalystJobPending.progress`, `.estimated_charge` and `.retry_after_seconds`.
- `Usage.pass_` (the 3-day pass in force; `pass` in the response), `Status.services`, `Status.server`,
  `SatellitePass.is_past` and `RouteCheckResult.summary`.

### Changed (server-side)

- `notifications.channel.test()` and a webhook channel's `last_error`: the error is only `HTTP <status>` or the connection
  failure. The body your endpoint answered with is no longer included.

- `ships.detect()`: one call now searches at most 7,000 km² (was 120,000 km²), measured on `bbox` or on the rectangle
  around `geometry`. A larger area raises `InvalidRequestError` (`code` is `INVALID_PARAMETERS`) with the limit in the
  message, before any tokens are charged. Larger areas often failed already, from roughly 9,000 km²
  depending on latitude, but some areas above 7,000 km² that used to work are now refused: split them into several calls.
- `watches.update()`: setting a paused or closed route watch back to `active` now needs a plan that includes route watches, the
  same right as creating one. Without it the call raises `PermissionDeniedError` (403).

## [6.9.0] - 2026-12-06

### Added

- `Signal.reporting.accounting` (`ReportingAccounting`): how the reporting behind an event counts — articles,
  publishers, distinct texts, cited agencies and parties, official and measurement sources, and
  `independent_source_count` (reports copying one statement by one agency or party count once). `None` until the event
  is re-folded after the count was introduced, or when the plan withholds the "Reported by" part of the event detail.
  `developments.thread()` returns the same object in `canonical_event["reporting"]["accounting"]`.

- `Scene.sensor_profile` (`imagery.search()`): the satellite and sensor behind each scene. For NISAR it carries
  `calibration` — `validated` or `provisional` — because the NISAR `collection` id stays `NISAR_L2_GCOV_PROVISIONAL_V1`
  for both and does not tell them apart. `None` for other collections. The field was already in the response dict; it
  is now typed and documented.

- `nav_warnings.list()` and `nav_warnings.for_event(event_id)` (`GET /api/v1/nav-warnings`): announced firing and exercise
  areas from U.S. NGA navigational warnings (HYDROPAC) — the warnings whose schedule overlaps the next 72 hours, or the ones
  whose area and schedule overlap one event's point and time (`overlaps` with `relation` inside or near). An announced area
  and schedule, not a ship position. Free; needs the Places section of the event detail.

- `Collection.observable_purpose` and `Collection.observability_by_purpose` (`signals.list()` / `signals.get()`): whether a
  satellite could check the event, answered separately for each analysis purpose — `occurrence`, `extent`,
  `structure_damage`, `residual_damage`, `monitoring`, `surroundings` — as a `PurposeObservability` (`status`, `reason`,
  `timing_constraint`). `observable` keeps answering the `occurrence` purpose. The event thread
  (`canonical_event.observability_by_purpose`), the imagery plan (`meta.observability_by_purpose`) and the assessment
  (`context.observability_by_purpose`) carry the same value in their response dicts.

- `Signal.as_of_withheld` and `Signal.as_of_today_values` (rows of `signals.query(as_of=...)`): the fields set to `None`
  so that a value later than `as_of` is not read as known then, and the fields that keep today's value. Before, both were
  only in `model_extra`. The `as_of` docstring of `signals.query` now says the same.

- `PriorityTarget.vhr_held_for_location` (bool) and `Priority.vhr_held_for_location` (count) on `collection.priority()`:
  a sub-metre target located only to the town level, whose single high-resolution frame on the point often misses the
  site. Before, both were only in `model_extra`.

### Documented

- `signals.query(min_publishers=...)`: the count is distinct outlets with reprints of the same story not collapsed —
  breadth of carriage, not independent sources.

- `developments.thread(event_id)` returns `nav_warnings`: the same overlaps as `nav_warnings.for_event`. `None` when not
  attached (no point, or the plan withholds Places).

- `developments.thread(event_id)` returns `rfi_ships` for a C-band radio interference event: Sentinel-1 ship detection
  run once on the sea part of the interference band in the same image (count, ships with position and brightness, the
  window searched, caveats). A ship in the band is not shown to be the source of the interference. `None` when not
  attached. No new method; the field is in the response dict.

## [6.8.0] - 2026-12-05

### Added

- `watches.create("route", route=..., band_km=..., triggers=...)`: watch a shipping route you are responsible for. Checked
  hourly against new events; an attack reported near the line, a mine claim inside the band or a surge of events in the
  band arrives as a `route_trigger` notification with the condition, the distance along the route and a DRAFT note to the
  master that you edit and send yourself (Off-Nadir Delta never sends it). Only the line, the band and the conditions are
  kept. Needs a plan that includes route watches; it counts as an active watch.
- `notifications.list(kind="route_trigger")` is now a documented kind.

## [6.7.0] - 2026-12-03

### Added

- `developments.thread(event_id, as_of=...)`: read one event as it stood at a past ISO 8601 date-time — the stage, place,
  point, report and outlet counts, report times, sources and timeline as they were then, so a report written for that
  time does not carry outlets that joined later. The title, summary, casualties and other facts stay today's values
  (`as_of_note` says which); `as_of_today_values` lists counts that could not be recounted. Needs the date range on the
  plan, like `signals.list(as_of=...)`. Free, like `thread`.

### Documented

- `developments.thread(...)["time_window"]["began"]["reads_as"]` can be `"first_advisory"`: for an event made only of
  aviation volcanic-ash advisories, `began.at` is when Delta first received an advisory, not when the eruption began.
  Code that matches the value against a fixed list should accept it.

## [6.6.0] - 2026-12-01

### Added

- `imagery.search(event_points=...)`: check up to 10 places inside `bbox` in one search — `{"id", "lat", "lon"}`
  mappings or `(lat, lon)` pairs. Each `Scene.point_coverage` says per place whether the scene covers it and the
  Sentinel-2 cloud within ~5 km of it (`local_cloud_cover`, None when not measured); `ImageryMeta.points` gives per
  place the covering scene count and the clearest covering scene. Same price per request.

### Documented

- `signals.list(q=...)`: uppercase `OR` between words matches either (`a OR b`); the server already treats it so.
- `imagery.search(collection=...)`: `landsat-c2-l2` (Landsat 8/9, 30 m) is a searchable collection, and
  `cloud_cover_max` applies to the two optical collections (Sentinel-2 and Landsat). The value is passed as a string,
  so the SDK's behaviour does not change.

## [6.5.0] - 2026-11-27

### Added

- Aircraft types and named ground units through the vessel resource (`GET /api/v1/vessels?kind=...`, free with the
  full event detail): `vessels.asset_log(asset_key)` (one type's or unit's activity log over 90 days, `VesselResponse.asset`),
  `vessels.for_event(event_id, kind="aircraft" | "ground_unit")` (the ones an event names, `VesselResponse.assets`) and
  `vessels.roster(kind=..., country=...)` (the ones named since the window start). Each row is one event naming the type
  or unit, with the reports that named it — not a sortie or an airframe. `VesselResponse.kind` says which was read.
- `signals.route_check(voyages, buffer_km=, lookback_hours=, categories=)` (`POST /api/v1/signals/route-check`): check up
  to 50 voyages at once — each a route line and its planned transit window — against the events. `RouteCheckResult.voyages`
  gives, per voyage, `matches` (events with a point within `buffer_km` of the route, nearest first, with `distance_km`,
  `along_route_km` and `timing`), `area_matches` (placed to a province, strait or sea whose centre is in the band) and
  `country_level`; `events` holds each matched event's row once. Routes are not stored. Billed by the distinct events
  returned, the same rule as `signals.list`.
- `collection.plan(analysis_goal=...)`: three maritime goals — `vessel_presence` (ships present, at anchor, detained or
  on fire), `maritime_search` (a search for missing people or boats) and `oil_spill`. Sent as-is; the server's
  answer for a maritime event's `goal_fit` is then `matched` instead of `unknown`.

### Documented

- `SatellitePass.ordering`: the docstring now names `performance_incidence` — for ICEYE passes, the pass incidence
  against each imaging mode's performant incidence range, with `out_of_performance_range` when no mode commits its
  performance (the pass can still be tasked). Returned inside the existing `ordering` dict, so no type changes.

## [6.4.0] - 2026-11-24

### Added

- `RateLimitError.denial`: when the key owner's plan allowance is used up (API calls per minute or per
  UTC day), the plan refusal — which limit, the limit, and the cheapest plan that raises it. A 429 whose
  `Retry-After` is longer than 60 seconds (the daily allowance) is no longer retried automatically; it
  raises `RateLimitError` with `retry_after` at once instead of sleeping until the next day.

- `collection.passes(points=[...])`: up to 10 points in one call (each `{"id", "lat", "lon"}` or a `(lat, lon)` pair)
  instead of one target — `PassesResponse.points` gives, per point, `first_passes` (the first opportunity of each
  satellite family there), `total_passes` and `by_family`. Billed per point, the same as one call per point.
- `Signal.matched`: when `q` is given and the server has the word-aware search turned on, each search term and the fields
  it matched (`title` / `summary` / `place` / `country` / `category`), and for several unquoted words `together` —
  whether they appear in that order close together (those signals come first; signals where the words only appear apart
  follow). `None` when the server has it off.
- `client.c_band_radio_interference` (`GET /api/v1/c-band-radio-interference`): C-band radio interference that ESA
  recorded in a Sentinel-1 radar acquisition (`CBandRadioInterference`) — the scene, the affected bursts and their
  time-domain share of affected lines, and `footprint` (a GeoJSON MultiPolygon of the affected bursts). Every record is
  also an event of category `c_band_interference` (`measured_kind: "c_band_rfi"`). A satellite record, not a report — it
  does not locate the transmitter or say what it was.
- `collection.passes(..., as_of=...)`: recompute the pass prediction as it stood at an ISO 8601 date-time up to 7 days
  back — "next", the passes that had already ended and each order cut-off are judged at `as_of`, so a hand-over or
  after-action question ("last night, could we still order a pass?") is not answered against today. Needs the date range
  on your plan (Starter and the 3-day pass, the same right as `signals.query(as_of=...)`). The orbital elements are
  today's and no cloud forecast is given (`ordering_layer["cloud_forecast_status"] == "not_replayed"`);
  `meta["as_of"]` and `meta["as_of_note"]` echo it.

- `developments.thread(...)["reporting_scope"]`: for a news-based event, which news sources it could have come from — the
  same dict as `SignalsMeta.reporting_scope` (sources, translated languages, the coverage note and the absence note). Most
  local-language media are not collected, so an event carried by one or a few foreign outlets is not evidence that local
  media are silent. `None` for measured events. Response dict only (no new model field).
- `PassesResponse.order_routes`: who can request each satellite family considered, keyed by `family_key` (`kind`
  `open_data` / `commercial` / `national_agency`, `org`, `url`, `eligible`). All plans (production fills it since the
  2026-11-23 fix; REST and MCP used to drop it).
- `developments.thread(...)`: `result["canonical_event"]["reporting"]["by_source_kind"]` counts the records folded into the
  event by kind of source (`news`, `official_advisory`, `official_release`, `measurement`, `other`); only `news` is news
  reporting. `None` when the record list is withheld.
- `developments.thread(...)`: `result["official_alerts"]` now also covers Japan (`source` `jma`: volcano information within
  30 km, weather warnings and advisories for the matched municipality, typhoon information within 500 km), and for Canada
  keeps the alerts stored from the CAP feed in the event window (`history` `past_days`) so an ended event still shows them.
- Entity links: `link_kind` `within_boundary` (a British Columbia municipality or regional district: the event was placed
  inside its official boundary). Not a relation — sharing a jurisdiction does not make two events related.

### Documented

- `developments.thread(...)` response dict keys described in the docstring and not listed here before:
  `official_alerts`, `disaster_charter`, `jma_quake`, `emergency_imagery`, `road_inventory`, `jwc_listed_areas`,
  `admin_code`. Each is `None` when not looked up. Response dict only (no new model field).

## [6.3.0] - 2026-11-22

### Added

- `Entity.unlocodes`: a port row carries the UN/LOCODE recorded for it in Wikidata (e.g. `"AEJEA"` for the Port of
  Jebel Ali), and `entities.search("AEJEA")` (or `"AE JEA"`) finds the port. Empty when the registry holds no code for the
  row — Wikidata leaves some ports without one, so search by name before concluding a port is absent.
- `imagery.search(..., event_date=..., cloud_cover_max=...)`: when scenes come back but the limit empties one side of the
  event date, `meta.cloud_filter` is set too, with `side` (`"pre"` or `"post"`) and the counts for that side only —
  `has_post` False with `side == "post"` and `scenes_over_limit` above 0 is cloudy post-event imagery, not none. Without
  `side` the field means what it did (the limit removed every scene). Response dict only (no new model field).

## [6.2.0] - 2026-11-22

### Added

- `entities.related_events(...)` and `developments.thread(...)`: a stored relation can now be `part_of` (one incident within a
  broader event, such as one death within a storm), with `role` (`parent` = the other event is the broader event,
  `child` = it is one incident within this one) and a `note`; the thread carries the same pairs in `part_of`. The part's
  casualties may already be counted in the broader event — do not add them. Response dicts only (no new model fields).
  In develop; the server writes these relations from the next release.

- `imagery.search(..., cloud_cover_max=...)`: when the limit removes every scene, `meta.cloud_filter` says how many
  scenes the same window holds above it (`scenes_over_limit`) and the clearest of them (`min_cloud_cover`, % over the
  whole tile) — an empty result with `scenes_over_limit` above 0 is cloudy imagery, not no imagery; 0 means the window
  holds no scene. The server sends it from its next release; until then the field is None.

- `verify_card.get(lat=..., lon=..., date=..., time=None)` (async the same): the verify-by-satellite card for a point and
  the calendar day of an event — the clearest Sentinel-2 image before and after with a crop of each
  (`card.images.before` / `.after`, `clear: False` when only a cloudy one exists), whether a Sentinel-1 radar pair from
  the same orbit exists (`card.radar`), `card.can_say` / `card.cannot_say` (a stable `code` and an English sentence —
  never a confidence score) and `card.credits`, the attribution to print wherever the crops appear. Metered, one charge
  per card. New models `VerifyCard*`.
- `developments.thread(event_id)`: `result["canonical_event"]["official_reports"]` — official maritime security centres
  (UKMTO, JMIC) that the event's reports cite as having reported it, with the warning number when a report quotes one,
  when a report first cited it and how many did. A report, not a confirmation of what happened or who did it.

- `collection.passes(satellites=["alos-2", "alos-4"])`: JAXA's ALOS-2 and ALOS-4 (L-band SAR) are pass families.
  `meta["covered_families"]` lists the families computed, and `meta["not_covered"]` the requested `satellites`
  that were not — their absence is not "no pass".

- `imagery.search(..., event_date=...)`: `meta["event_day_window"]` gives the UTC span and the time zones in which
  `event_date` was read as a local calendar day.

- `SignalsMeta.window_basis` / `window_basis_note` (`signals.list`): what the date window kept. The window now
  returns events whose reporting period (first to latest report) overlaps `start_date`..`end_date` — an event
  that began in the window and kept being reported afterwards is included (before, only events whose latest
  report fell inside the window were returned). Events last reported after the latest day your plan can read
  are still left out.

- `SignalsMeta.reporting_scope` (`signals.list`): which news sources the news-based events come from —
  `{category, sources: {english_news, translated_languages, outlet_feeds, official_releases} | None,
  translated_language_names, coverage_note, absence_note}`, or None when the query asks only for
  measurement categories. No news-based event, or one carried only by foreign outlets, does not mean
  nothing happened: the local-language media of most countries are not collected.

- `developments.list(until="2026-11-11T08:30:00+09:00")` (async the same): only changes observed up to that
  time — what was visible at a handover. Use it instead of `end_date`; the window ends on that UTC day and starts
  at `start_date` or `since` (or covers that day alone). `meta["until"]` echoes it in UTC.

### Changed

- `collection.passes`: when none of the requested `satellites` is covered, the call raises a 400 and is not
  charged (before, unknown keys were dropped silently and an all-unknown list fell back to every family).
- `imagery.search`: `event_date` is the calendar day at the event's place (its time zone), not the UTC day, when
  tagging scenes pre/post/`same_day_unknown`.

## [6.1.0] - 2026-11-17

### Added

- `SignalsMeta.coverage` (`signals.list`): typed field for what the server already returns — the bbox's
  share of the world and the worldwide count for the same window. It was only readable through
  `model_extra` before. The field is a dict, and the server is adding keys to it: on an empty page
  `earlier` (the same query widened back to the plan's earliest readable day: count and latest reported
  day) with `hints` such as `widen_window`, and when `q` has several words and nothing matches all of them,
  `terms` (each word counted on its own) with the hint `fewer_terms`. A key the server does not send yet
  is absent from the dict (documented on the same field).

- `Scene.aoi_cloud_cover`, `Scene.orbit_state` and `Scene.license` (`imagery.search`): typed fields for
  what the server already returns — the cloud over the searched box (Sentinel-2, measured for the clearest
  few scenes; None when not measured), the observation direction, and the scene's license and credit. They
  were only readable through `model_extra` before.

- `Signal.military_kind` / `Signal.military_country`: for an event that reports a military deployment,
  movement, exercise or launch, what kind (`naval`, `air`, `ground`, `missile`, `exercise`, `other`) and whose
  forces (ISO 3166-1 alpha-2, `NATO`, or `MULTI` for two or more countries acting jointly). Decided by fixed
  rules from the event title; None for other events and for events not yet recorded.

- `vessels.roster(navy=None)` (and async) and `VesselResponse.roster`: every ship observed since the window
  start with its latest report, the ships not observed for 14 days or more (`unlocated`), the count per navy,
  when each source was last fetched and its fetch gaps of 3 hours or more (`coverage[].gaps`,
  `gaps_recorded_since`) and `notes`. The count is ships observed — not a navy's full
  fleet — and each point is where the ship was observed on that date, not where it is now.

- `EntityProfileResponse.plan_lock` (`entities.get`) and `plan_lock` in a site watch's `site["events"]`: the
  events at a place now follow the same window as `signals.list`. On a plan without real-time, events last reported
  today (UTC) are left out of `events` / `latest` and the count, and `plan_lock` says how many (`withheld`) and the
  plan that opens them (`required_plan`).

- `collection.plan(required_detail=...)` (and async): `individual_structures` (judge each building or
  vehicle — `vhr_recommendation.recommended` becomes true) or `area_extent` (the event's extent — the open
  catalogue covers it). When set it decides the VHR recommendation instead of the event's recorded
  ground-sampling level; `vhr_recommendation.required_detail` echoes it.

- Transit levels (`transit_anomalies.list()` `level`, `entities.get()` `transit.levels`) carry
  `year_ago_index`, `usual_vs_year_ago` and `tanker_year_ago_index`: the 7-day average and the usual
  level against the usual level of the same weeks a year earlier (= 100). "Usual" is the last 12 weeks,
  so a strait that stayed far below its level of a year before reads `index` ≈100 and `status: "usual"`;
  these say how far it is from a year before. They do not change `status`. `None` when not measured.

- `EntityProfileResponse.measurements` (`entities.get`): the measurement series stored for the place —
  Sentinel-2 facility heat readings with the 90-day baseline, the night-light city whose area contains
  the place, and your own site watches' latest values — each with its observation dates and source.
  Facility heat and night lights need a plan with the full event detail (`withheld` / `plan_lock`).

- `signals.list(as_of=...)` (and the iterators): replay the list as it stood at a past time (ISO 8601
  date-time with a time zone). Stage, location level, report count and point are the values at that
  time and `Signal.as_of_point` says where the point came from; everything else is today's value. The
  window keeps events whose reporting overlaps it and that existed by then (`meta.as_of_note`). Needs
  the date range on the plan.
- `Signal.localized_at`: when the event was first placed as a point — the first time its stage reached
  `localized` or `pinpointed`. The row gives the event as it stands now, so this tells whether it was
  already a point in a past period. None when it is not a point yet, or when the time is not in the
  record (history before the 2026-09-25 stage ladder); `stage` tells which.

- `PassesResponse.ended_passes` (`EndedPass`): passes of routinely collecting satellites that ended in
  the last 24 h and are therefore left out of `passes` — they may already have been acquired and not yet
  be in the imagery catalogue (`status: "ended_catalog_unchecked"`). Not counted in `meta.total_passes`.
- `ImageryMeta.last_pass_time` / `last_pass_satellite` / `last_pass_status`: the last pass that ended
  after the newest catalogued scene inside the searched window, so `next_post_look` is not read as the
  first post-event chance.

- `client.facility_heat_changes` (`GET /api/v1/facility-heat-changes`): heat at a registered
  facility or a persistent heat source that Sentinel-2 measured well above its own usual level
  (`FacilityHeatChange`). Every record is also an event of category `facility_heat_change`
  (`measured_kind: "facility_heat"`). A measurement, not a report — it does not state a cause.

- `collection.passes`: `SatellitePass.ordering`, `effective_gsd` and `cloud_forecast`, and
  `PassesResponse.ordering_layer` — from the Starter plan, whether each commercial pass can still be
  ordered and in which tier (for example past Planet's normal cut-off only Assured Express at 1.5×),
  the effective resolution at that angle, the forecast cloud at the pass time, and today's events near
  the target. On Free the fields are None and `ordering_layer["plan_lock"]` names the plan that opens them.

- `SignalsMeta.measured_scope`: when `thermal_anomaly` is in the query, how thermal anomalies are
  selected from the NASA FIRMS detections, how many matched, and the FIRMS area queries for the
  same bbox and dates — so an empty thermal list is not read as "no heat source detected".
- `Signal.point_basis` / `Signal.unresolved_place`: what the event's point is — `epicenter` (the
  earthquake epicentre from the seismic feed), `measured_point`, `facility`, `named_place` (the town the
  reporting named), `strongest_shaking_place` (the town the reporting named as where an earthquake shook
  hardest, not the epicentre), `offset_from_place` (moved along a distance and bearing the reporting gave) or
  `area_centroid` (the centre of an area; the reporting named a finer place, `unresolved_place`, that could
  not be placed). None when there is no point or it is not yet recorded. The same two keys are in
  `developments.thread(id)["canonical_event"]`.
- `Signal.precision_km`: how far the event's point may be off, in km (a radius around `lat`/`lng`). Up to
  60 km when the reporting gave a distance and bearing from a named town and the point was moved along it
  (`geo_status` is `displaced_from_landmark`); otherwise the representative radius of `location_level`.
  None when there is no point, or for country / admin1.
- `Signal.development_count`: how many times what is known about the event has changed (casualties,
  place, attribution, status …) — the rows `developments.thread(id)` lists, without imagery-status
  changes. Given on every plan; what changed follows the plan. None = could not be read (not 0).
- `developments.thread(id)`: every source reference on `canonical_event` (`targets[].named_in`,
  `targets[].condition.source`, `target_status`, `occurrence`, `not_counted`) now carries `title`, the
  headline from the event's `sources` list (None when that report is not listed). The dict is returned
  as-is, so no SDK code changed.

### Fixed

- `examples/intelligence.py` read `.brief` from `intelligence.analyst()`, which returns
  `AnalystJobPending` (no brief) when the run outlasts the server's window — a long question raised
  `AttributeError`. It now uses `analyst_and_wait()` with a per-run idempotency key.
- The examples are now type-checked against the SDK in the test suite (`tests/test_examples_typecheck.py`).

### Changed

- `StandingOrder` now declares every field the API returns for an order: `min_geoint_level`, `notify_email`,
  `last_run_at`, `next_due_at`, `quiet_checks`, `total_runs` and `source` (`StandingOrderSource`: the event the
  order was created from). They were already returned and readable as extra attributes; now they are typed.
  The docstrings now say what an order costs today: creating, listing and running are free — a check sends a
  deterministic digest and runs no model.
- `signals.list` docstring: the measured categories include `facility_heat_change`.

### Deprecated

- `StandingOrdersResponse.summary` / `meta`, `StandingOrderResponse.summary` / `meta` and
  `StandingOrder.created_at`: the API does not return them, so they are always None. Removed in the next major
  version.

## [6.0.0] - 2026-11-01

### Changed (breaking)
- The old AI scores were replaced by the rule-based **Delta GEOINT score** (`geoint_level`, 1-5: 1 = no new
  event to check ... 5 = checkable, major), worked out from the Delta Impact Scale level, the Delta GEOINT
  Readiness class and how firmly the event is reported.
- `signals.list(min_geoint_level=3|4|5)` (and `iter`, async the same) replaces `min_severity_band` (4/6/9).
  Events with no level are left out. The API answers a request that still sends `min_severity_band` with
  `invalid_input` naming the replacement.
- `collection.priority(min_geoint_level=1..5)` and `collection.observability(min_geoint_level=...)` replace
  `min_geoint_score`. `Priority.excluded` counts `geoint_level_below_floor`; `ObservabilityEvent.geoint_level`
  replaces `geoint_score`.
- `SignalsMeta.min_geoint_level` and `dropped_by_geoint_level_count` replace `min_severity_band` and
  `dropped_by_severity_band_count`.
- `sort="geoint"` (imaging value) now orders observable events by `geoint_level`, then the Impact level.
- `Signal.geoint_readiness` is Delta GEOINT Readiness v2 (A = very likely checkable ... E = not checkable from orbit).

### Added
- `Signal.geoint_level`, `geoint_level_name` and `geoint_basis` (`{"rule", "text"}`: the table row that set the
  level; None on a plan without the assessment).
- `developments.list(since="2026-11-09T09:00:00Z")` (async the same): only changes observed after that time —
  for "what changed since my last report". Use it instead of `start_date`; the window runs from that UTC day to
  `end_date` (default today) and the plan's window bounds it as usual. `meta["since"]` echoes it in UTC.
- `imagery.search`: a date range longer than the per-search limit (30 days) is no longer refused. The API searches
  its latest 30 days and says so in `ImageryMeta.date_range_clamped_from` (the range asked for) and `max_days`.

### Deprecated
- `Signal.severity_score`, `severity_band` and `geoint_score` are still returned in this version and are
  removed in the next major version. Read `geoint_level`.

## [5.4.0] - 2026-10-28

### Added
- `watches.create_many(sites, list_name=..., list_id=...)` (`POST /api/v1/watches/bulk`, free): watch up to 100
  sites at once — grouped into a new list (`list_name`) or an existing one (`list_id`) that gets one daily summary
  email, or as individual watches (neither). Each row is an ordinary site watch (same identity and plan limit as
  `watches.create(target_type="site", ...)`), followed through reporting only. Rows beyond the remaining
  active-watch slots come back as `over_limit` and are not created; with a list, a site already watched moves into it.
- `watches.lists()` (`GET /api/v1/watch-lists`, free): your named lists with the number of active sites in each.
- `watches.update_list(list_id, name=..., digest_email=...)` (`PATCH /api/v1/watch-lists/{listId}`, free): rename a
  list or turn its daily summary email on or off.
- `watches.delete_list(list_id)` (`DELETE /api/v1/watch-lists/{listId}`, free): delete a list; its watches are kept
  as individual watches.
- `watches.set_list(watch_ids, list_id)` (`POST /api/v1/watches/list-membership`, free): put site watches into a list,
  move them to another, or take them out (`list_id=None`).
- `Watch.list`: the list a watch belongs to (`{"id", "name"}`), or None.

## [5.3.0] - 2026-10-23

### Added
- `signals.list(countries=[...])` (and `iter`, async the same): the Watchfloor Country filter. ISO 3166-1 alpha-2
  codes (`"UA"`) or English country names (`"Ukraine"`), case-insensitive, at most 30. A code or a known name
  matches every spelling of that country; a name with no code (`"Kosovo"`) matches as written. Events with no
  country are left out. Needs a plan with event filters (not Free); otherwise it is not applied and
  `meta.filter_clamp` lists it. `meta.countries` echoes what was applied and `meta.dropped_by_country_count`
  counts the events it left out.

## [5.2.0] - 2026-10-22

### Added
- `vessels.get(vessel_key)` and `vessels.for_event(event_id)` (`GET /api/v1/vessels`, free): where a warship was
  reported in the last 30 days — Japan Joint Staff releases and U.S. Navy imagery (DVIDS) — keyed by navy and hull
  number (`CN:532`, `US:CVN-72`), with `line` joining up to 10 of the newest points. The line joins observed
  positions; it is not the route sailed. Needs a plan with the full event detail (`basis: plan_locked` otherwise).
- `watches.create(target_type="vessel", vessel_key=...)`: be notified when a new report of a vessel is published
  (notification kind `vessel_observed`).

## [5.1.0] - 2026-10-21

### Added
- `NotAssessedError` (422, code `not_assessed`): `intelligence.assess()` of a signal whose observability has
  not been assessed yet. Before this the server sent `not_observable` for it, which read as a verdict that the
  event is invisible. `NotObservableError` now means only that verdict. Neither charges tokens.

## [5.0.0] - 2026-10-21

The two passes became one: the **3-day pass**. For 72 hours it opens what the cheapest paid plan lets you
see — the full event detail, Real-time and Date range, the longer history, the filters, the weekly report —
plus VIIRS and NISAR viewing. Work (more watches, standing orders, monitoring, ship detection, export) stays
on the plan. The first pass of an account is free, once.

### Changed (breaking)
- `satellite_pass.buy()` takes no argument. The `offer` parameter is gone; the server refuses a body that
  still sends `offer` (400, naming the replacement), so `buy(offer=...)` from 4.9 / 4.10 fails.
- `SatellitePassState`: `opens` (the plan decisions one pass opens on your plan), `plan_includes_sensors`,
  `plan_includes` (now a bool: the plan already includes everything) and `name`. `event_detail` and
  `EventDetailPassState` were removed. `SatellitePassOffer.opens` was removed.
- `usage.get()` returns `pass` (or null) in place of `satellite_pass` and `event_detail_pass` (extra fields).

## [4.10.0] - 2026-10-21

### Added
- `SatellitePassState.first_pass_free`: true while the account's one free pass is unused — the first pass of an
  account, of either offer, costs nothing, once.
- `SatellitePassPurchase.free`: true when this purchase was that free pass (`charged` is then 0).

## [4.9.0] - 2026-10-21

### Added
- `satellite_pass.buy(offer="event_detail")`: buy the event detail pass — the event detail a Starter plan
  includes (facts, places, change values) for 72 hours on a plan without it. `offer="satellite"` (the default)
  buys the VIIRS + NISAR viewing pass as before.
- `SatellitePassState.event_detail` (`EventDetailPassState`): whether an event detail pass is active, what one
  costs, and whether the plan already includes the event detail.

## [4.8.0] - 2026-10-19

### Added
- `verify_webhook(payload, signature_header, secret, tolerance=300)`: verify a signed webhook delivery on the
  receiving side — checks `X-Delta-Signature` (HMAC-SHA256 over `"<t>.<raw body>"`) and that `t` is within
  `tolerance` seconds, then returns the parsed JSON body. Raises `WebhookSignatureError` otherwise.
  `compute_signature(secret, t, body)` gives the `v1` value. No request is made to the API.
- `examples/webhook_receiver.py`: a minimal receiver (standard library only) that verifies each delivery.

## [4.7.0] - 2026-10-18

### Added
- `Signal.measured_same_place_count` (`signals.list` / `signals.iterate` / `signals.get`): how many measurements
  were recorded at the same place close in time — a heat source at the same facility, a transit change at the same
  strait, SO2 over the same volcano, a quake or cyclone at the same site (from a measured event: the reports there).
  Stored by fixed rules, never a confirmation. `None` = could not be read, not 0.
- `signals.get(id)` returns the pairs in `Signal.measured_same_place`, and `developments.thread(event_id)` in
  `result["measured_same_place"]`; a pair with `withheld=True` keeps its kind but not the times or the place.
- `signals.list(linked_to="measured:any")` keeps only reports with a measurement at the same place;
  `linked_to="measured:<event_id>"` the reports at the place of one measured event (plan-gated like `linked_to`).

## [4.6.0] - 2026-10-18

### Added
- `notifications.channel.connect_webhook(url)` (sync and async): register a signed webhook as the channel for
  watch notifications (`POST /api/v1/notification-channel/webhook`). Deliveries carry
  `X-Delta-Signature: t=<unix>,v1=<hex HMAC-SHA256(secret, "<t>.<body>")>`; the signing secret is returned only
  in this response. Not retried automatically.
- `notifications.channel.replay(since=, until=)` (sync and async): re-deliver missed notifications to the webhook
  (`POST /api/v1/notification-channel/replay`; window up to 7 days, 200 changes per call).
- `NotificationChannel.consecutive_failures`; `provider` can now be `webhook`.

## [4.5.0] - 2026-10-18

### Added
- `Signal.sequence_parents` (`signals.list` / `signals.iterate` / `signals.get`): when an event is one incident of a
  larger sequence, the top-level sequence it belongs to (`[{"id", "title"}]`) — the Watchfloor list's "Part of ..." line.
  Empty for most events.
- `developments.thread(event_id)`: each `sequence["children"]` item carries `severity_band`, and
  `sequence["highest_severity_band"]` is the most severe incident's band (never a sum).
- Notifications: a new kind `sequence_incident` — a new separate incident was added to a watched event made of
  several incidents.

## [4.4.0] - 2026-10-17

### Added
- `developments.thread(event_id)` (sync and async) now returns `sequence`: an event made of several separate
  incidents lists them in `sequence["children"]` (date, place, casualties, report count), and an incident lists the
  event it belongs to in `sequence["parents"]` and the other incidents in `sequence["siblings"]`. `None` for events
  with neither. The same field is on the Watchfloor event detail, `GET /api/v1/events/{eventId}/thread` and MCP
  `get_event_thread`.

## [4.3.0] - 2026-10-17

### Added
- `satellite_pass.get()` / `satellite_pass.buy()` (sync and async): view VIIRS night lights and NISAR
  L-band for a fixed period on a plan that does not include them, paid in tokens
  (`GET` / `POST /api/v1/satellite-pass`). Viewing only — monitoring and ship detection stay on the
  plan. Buying while a pass is active extends it; `buy()` is not retried automatically.

## [4.2.0] - 2026-10-17

### Added
- `signals.list` / `signals.iterate` (sync and async) take the Watchfloor filters added on 2026-10-17:
  `min_impact` (Delta Impact Scale level 1-5; events with no level are left out), `reach`
  (`local` / `regional` / `international`), `threat_vector` (`aerial` / `ground` / `maritime` / `cyber` /
  `economic` / `political`), `confirmation` (`reported` / `claimed` / `disputed`), `observable_from_orbit`
  and `sequences_only` (only the events that bring together several separate incidents).
  All but `sequences_only` need a plan with event filters; without one `meta.filter_clamp` lists them.

## [4.1.1] - 2026-10-11

### Changed
- Documentation only. A page of events is now charged by the rows it returns — 1 token per 10
  rows (rounded up), minimum 3 tokens per request — instead of a flat 3 tokens a page. This
  applies to `signals.list` / `signals.iterate`, the measured-event readers and
  `developments`; `transit_anomalies` stays at a flat 3. `page.meta.tokens.charged` reports
  what each page cost. No client code changed.

## [4.1.0] - 2026-10-10

### Added
- `Signal.impact_level`: the Delta Impact Scale level (0-5), the highest public threshold the reported figures
  cross. `None` when the reports give no casualty or damage figure. Worked out by fixed rules; `severity_score`
  is an AI reading of the reports.
- `Signal.geoint_readiness`: the Delta GEOINT Readiness class (`"A"`-`"E"`), whether satellite imagery can check
  the event. Part of the collection section, so `None` on a plan without it.
- Both are Off-Nadir Delta's own scales; how they are worked out is at https://offnadir-delta.com/methodology/scales.

## [4.0.0] - 2026-10-09

### Removed
- `Signal.imagery` and the `Imagery` model. Imagery is now checked only for events on the Watchlist, so an event
  that is not watched carries no imagery status. Read it from the watch instead (`client.watches.get(...)`).
- `client.developments.list(axes=[...])` no longer accepts `imagery_post_status` or `imagery_sar_pair_status`
  (the API answers 400 with the replacement). Those changes are reported on the watch's thread.

### Added
- An event watch reports `signal["imagery_check"]`: `state` (`checking`, `pending`, `charge_blocked`, `complete`,
  `window_closed`, `not_checkable`, `not_in_plan`), `tokens_per_day` and `max_days`.

### Changed
- Watching an event is still free to create. On plans that include the collection section, imagery of a watched
  event is then checked automatically at 1 token a day per watch, until before and after scenes are found or
  14 days after the first report. A day without enough tokens is skipped and not charged. On other plans
  imagery is not checked and nothing is charged.

## [3.2.0] - 2026-10-08

### Added
- `client.nightlight_anomalies.list(...)` now also returns `cities`: every city whose night lights are measured,
  anomaly or not, with its `status` (`usual`, `below`, or `not_judged` with a `reason`), the latest judged night
  as a share of the city's own usual level (`level`: `night`, `ratio_to_usual`, `percent_of_usual`,
  `observed_share`, `below`, `provisional`), the recent `nights` and `baseline_nights`. Model `NightlightCity`;
  `page.below` picks the cities whose latest judged night was below half of the usual level, and
  `meta["cities"]` carries the count and what "usual" means. The list is the same on every page and is not
  filtered by `bbox`, dates or `cursor`. Nightly brightness values are not returned.
- On a plan without the full event detail the cities are still listed (name and position) with
  `detail_withheld=True` and `None` in `status`, `reason`, `level`, `nights` and `baseline_nights`.

## [3.1.0] - 2026-10-08

### Added
- Four readers for the events made from a measurement or an official record, each sync and async with
  `list(...)` and `iterate(...)` (`bbox`, `start_date` / `end_date`, `limit`, `cursor` — the arguments of
  `thermal_anomalies`). Every record is also an event (`event_id` is the id `signals` uses), and each costs the
  same as a page of signals.
  - `client.nightlight_anomalies` (`GET /api/v1/nightlight-anomalies`): nights on which the satellite-measured
    lights over a city were below half of the city's own usual level — the city, the nights, `ratio_to_usual` /
    `percent_of_usual`, `observed_share`, `baseline_nights`, `product` and `provisional` (a near-real-time value
    that can change). Nightly brightness values are not returned. Model `NightlightAnomaly`.
  - `client.so2_anomalies` (`GET /api/v1/so2-anomalies`): sulfur dioxide measured by Sentinel-5P clearly above
    the local background around a volcano with a recent ash advisory — `peak_du`, `background_du`,
    `pixels_over` against `pixels_expected`, `sensed_at`, `granule`. Not the size of an eruption, and not
    whether ash was present. Model `So2Anomaly`.
  - `client.quake_exposures` (`GET /api/v1/quake-exposures`): earthquakes recorded by USGS with registered
    facilities within a set distance — `earthquake` (magnitude, depth, time, epicentre, USGS url), `radius_km`,
    `facilities` with `distance_km`, `facilities_total`. Distances, not shaking or damage. Model `QuakeExposure`.
  - `client.cyclone_exposures` (`GET /api/v1/cyclone-exposures`): registered places inside the
    tropical-storm-force wind radii of a U.S. National Hurricane Center forecast advisory, now
    (`places_inside_now`) or on the forecast (`places_inside_forecast`, `forecast_positions`). A forecast for the
    Atlantic, eastern Pacific and central Pacific, not an observation and not a warning. Model `CycloneExposure`.
- On a plan without the full event detail these readers still return every record — when, where and its kind —
  with `detail_withheld=True`, a placeholder `title` and `None` in the other fields;
  `meta["detail_required_plan"]` names the plan that opens them.

### Changed
- Docstrings: `signals.list(categories=...)` and `Signal.measured_kind` now name all six categories of events
  made from a measurement or an official record (they named two).

## [3.0.0] - 2026-10-07

### Removed
- `signals.list(...)` / `signals.iterate(...)` (sync and async) no longer take `origin`. Events made from a
  measurement now have categories of their own, so they are selected like any other event:
  `categories=["thermal_anomaly"]` for thermal anomalies and `categories=["transit_anomaly"]` for transit
  anomalies (ship transits and port calls). The API refuses `origin` with a message naming `categories`.

### Changed
- A thermal anomaly's `category` is `thermal_anomaly` (it was `infrastructure` near a registered facility and
  `other` away from any), and a transit anomaly's is `transit_anomaly` (it was `maritime`). `measured` and
  `measured_kind` are unchanged.

## [2.5.0] - 2026-10-07

### Added
- `client.transit_anomalies.list()` (`GET /api/v1/transit-anomalies`, sync and async): every strait and canal
  where ship transits are measured, each with whether its 7-day average is within its usual range (`status`) and
  its latest `level` as an index — the usual level is 100 (`index`, `change`, `tanker_index`, `revised`). For a
  place outside its usual range, `anomaly` gives the `direction`, `since`, `days` and the `event_id` of the event
  recorded for it. `TransitAnomaliesResponse.anomalous` lists those places. A measurement, not a report — it
  never states a cause. The underlying measurements are updated weekly, so a change becomes visible 4 to 11 days
  after it happens. On a plan without the full event detail the numbers in `level` are `None` and
  `detail_withheld` is `True`; the status, `anomaly` and `event_id` are still returned. Takes no arguments;
  costs the same as a page of signals.

### Changed
- `entities.get(...)`: the `transit` levels of a strait or canal are now an index instead of ship counts. Each
  level carries `index` (7-day average with the usual level set to 100), `change`, `tanker_index` and `revised`
  (a boolean). The fields `mean_per_day`, `baseline_per_day`, `tanker_mean_per_day`, `tanker_baseline_per_day`
  and `revised_from` are no longer returned by the API. `EntityProfileResponse.transit` is an untyped dict, so
  no model changed — code that read those keys needs to read the index instead.

## [2.4.0] - 2026-10-06

### Added
- `Signal.occurrence_status`: how far the event itself is established — `claimed` (the only party
  stating it is the side saying it carried it out), `disputed` (the side said to have been hit, or an
  authority, denies it) or `reported`. `None` means not yet assessed, not "confirmed". Who claimed and
  who denied are on the event thread (`canonical_event["occurrence"]`).
- `client.thermal_anomalies.list()` / `.iterate()` (`GET /api/v1/thermal-anomalies`): heat sources measured by
  satellite — near registered facilities (`kind="facility"`) and strong isolated ones at night away from any
  (`kind="night_source"`, `facility` is `None`) — each with its strength, the earlier level at the same spot, the
  satellites, the facility and the distance. A measurement, not a report — it never states a cause.
  Every record is also an event (`event_id`). On a plan without the full event detail, records come back with
  `detail_withheld=True`: the time, position and kind are returned, the title is a placeholder and the facility,
  distance, strength, summary and linked events are `None` (not shown, not unknown).
- `signals.list(origin=...)`: `"reported"` (reporting only) / `"thermal"` (thermal anomalies) / `"transit"`
  (transit anomalies: ship transits at a strait or canal far from their recent level) / `"measured"` (both
  measured kinds) / `"all"` (default); kinds can be joined by commas. `Signal.measured` and
  `Signal.measured_kind` say which kind a signal is.
- `entities.get(...)` returns `transit` for the straits and canals where ship transits are measured: the recent
  levels (7-day average, usual level, change, status, and `revised_from` when the figure differs from the one first recorded).
- Entity event links can carry `link_kind` `measured`: a satellite measurement was recorded near the
  place (`distance_m` says how far). It states what was measured, not what happened or why. Existing
  values (`named_location` / `named_target` / `proximity`) are unchanged.
- `Signal.reporting.distinct_texts`: outlets carrying the same wire copy count once. Not a count of
  independent confirmations. `None` means not yet counted.
- The event thread's `canonical_event["casualties"]["not_counted"]` lists figures left out of the toll
  (one large figure no other report supports, or a combined killed-or-wounded figure).

## [2.3.0] - 2026-09-30

### Added
- `notifications.channel` (sync and async): `get()`, `delete()` and `test()` for the Slack or Discord
  channel your watch notifications are posted to. Connecting a channel happens in the app (account
  settings → Chat notifications), through Slack's or Discord's own consent screen. The webhook URL is
  never returned.
- `watches.update(notify_chat=...)` turns posting to that channel on or off for one watch, and
  `Watch.notify_chat` reports it.

## [2.2.0] - 2026-09-30

### Added
- `imagery.search` (sync and async) takes `event_date`, `event_point`, `event_aoi` and
  `event_timestamp` — the same event arguments as the MCP `search_imagery` tool and the REST
  endpoint. They tag scenes pre/post the event and say whether a scene covers the event, not
  just the bbox. The MCP tool's `full_records` hand-off names these arguments, and before this
  release its SDK example raised `TypeError`.
- `signals.list` pages carry `country_level_signals` and `meta.country_level`. With a bbox, the
  server now returns in `signals` only events with a point inside it; events that cannot be placed
  as a point (reported only to a country or province) whose country overlaps the bbox come
  separately in `country_level_signals` (the first 10). Before, events without coordinates from
  anywhere in the world were mixed into a bbox query. `placement="list"` returns all of them.

## [2.1.0] - 2026-09-29

### Changed
- The MCP server behind `offnadir_delta.mcp` (server 3.1.0) serves `get_related_events` again — the
  relations recorded for one event (same facility, same named place, same campaign, merged reports).
  22 tools, 23 with the weather licence. `client.entities.related_events` is unchanged.

## [2.0.0] - 2026-09-29

### Removed (breaking)
- `signals.list` / `signals.iterate` (sync and async) no longer take `observable`, `sensors`,
  `collection_levels` or `escalation_trends`. The app's Map now uses the Watchfloor's filters, so these
  Map-only filters left the app, and the API follows the app: the server refuses them with 400
  `invalid_input` naming what to do instead. Each signal still carries `collection.observable`,
  `collection.sensor`, `collection.level` and `escalation_trend`.
- `SignalsMeta` no longer has `observable`, `sensors`, `collection_levels`, `escalation_trends`,
  `dropped_by_observable_count`, `dropped_by_sensor_count`, `dropped_by_collection_level_count` or
  `dropped_by_escalation_trend_count` (the server no longer sends them).

(1.2.0 was never published; its changes are part of 2.0.0.)

### Changed
- The MCP server behind `offnadir_delta.mcp` (server 3.0.0) serves the 21 tools meant for a
  conversation. Monitored areas, standing orders, layer sets and uploads, elevation, terrain, index
  series, ship detection, related events, note deletion and the observability survey are on the REST
  client only (`client.monitoring`, `client.standing_orders`, `client.workspace`, `client.elevation`,
  `client.terrain`, `client.index_series`, `client.ships`, `client.entities.related_events`,
  `client.watches.delete_note`, `client.collection.observability`). The REST client is unchanged.

### Added
- `client.notifications` (sync and async): `list`, `iterate` and `mark_read` — the Notification
  Center, the same list as the bell in the app (`GET /api/v1/notifications`,
  `POST /api/v1/notifications/read`). Filter by `unread_only`, `kind` or `watch_id`; each page carries
  your total `unread_count`. A value your plan does not open is `locked` with `lock_plan`. Free.
  Models `Notification`, `NotificationsPage`, `NotificationsReadResponse`. Over MCP (server 3.0.0) the
  list is the `list_notifications` tool; marking read is on the REST client only.
- `signals.list` / `signals.iterate` (sync and async) take `watch_id`: only events linked to one of
  your watches (an id from `watches.list`) — the same up-to-100 most recent events the Watchlist shows
  for that place, area or event. It is the Watchfloor's "Near my places" for one place. The window and
  the other filters still apply; another account's watch, or an unknown id, is a 404.
- `SignalsMeta.watch_id`, `SignalsMeta.watch_linked_events` and `SignalsMeta.dropped_by_watch_count`.

### Changed
- `standing_orders.create` and `watches.create` (area) document the area limit: at most 100,000 km².
  A larger bbox is refused with 400 `invalid_input` when creating; re-adding an existing area is allowed.

## [1.1.0] - 2026-09-28

### Added
- `signals.list` / `signals.iterate` (sync and async) take `linked_to`: only events that share one
  stored connector — `"facility:<entity_id>"`, `"place:<place_key>"` or `"actor:<name>"`. It is the
  Watchfloor's "Filter to these events" on a connector, and like the other filters beyond category it
  needs a plan with event filters.
- `SignalsMeta.linked_to` and `SignalsMeta.dropped_by_linked_to_count`.

## [1.0.0] - 2026-09-28

### Removed (breaking)
These had no counterpart in the app; the claim ledger was retired. The server no longer serves
them on any plan, so each call would now fail.
- `client.claims` (`claims.list`, `GET /api/v1/claims`) and the `Claim` / `ClaimsResponse` models.
- `signals.stats` and `signals.hotspots` (`GET /api/v1/signals/stats`, `/hotspots`) and the
  `Stats` / `StatsResponse` / `Hotspot` / `HotspotsResponse` models (plus their internal meta and
  count models).
- `watches.decision_package` (`GET /api/v1/watches/{id}/decision-package`) and
  `DecisionPackageResponse`.
- `watches.record_readout` (`POST /api/v1/watches/{id}/readouts`) and `WatchReadoutResponse`.
- `standing_orders.delete` and `standing_orders.set_active`
  (`DELETE` / `POST /api/v1/standing-orders/{id}`), and `StandingOrderResponse.deleted`. Pause,
  resume or remove an order through the watch it joined: `watches.pause` / `resume` / `delete`.
- `McpClient.list_prompts` / `get_prompt` (and the async forms): the server no longer serves
  prompts. The MCP roster in `offnadir_delta.mcp` no longer lists `query_claims`, `query_stats`,
  `query_hotspots`, `get_decision_package`, `delete_standing_order` or the
  `imagery://collections` resource.
- The async resources lose the same methods as the sync ones.

### Changed (breaking) — the API accepts only the choices the app offers
The server now refuses (400, naming the replacement) any input the app's screens do not offer,
so the SDK no longer offers them either.
- `signals.list` / `signals.iterate` (sync and async) take the Watchfloor's and the map's filters:
  `bbox`, `start_date` / `end_date`, `recency` (`"15m"` / `"1h"` / `"24h"`), `categories`, `q`,
  `stages`, `min_severity_band` (`4` / `6` / `9`), `min_publishers` (`2` / `3` / `5`), `markets`,
  `placement` (`"all"` / `"map"` / `"list"`), `observable` (`"any"` / `"yes"` / `"no"`), `sensors`,
  `collection_levels`, `escalation_trends` (`"escalating"` / `"de-escalating"` / `"stable"` /
  `"new"`), `sort` (`"latest"` default / `"oldest"` / `"geoint"`), `updated_since`, `limit`,
  `cursor`. Removed: `date`, `days` (use `start_date` / `end_date` or `recency`),
  `reported_since` (`recency`), `plottable_only` / `unplottable_only` (`placement="map"` /
  `"list"`), `observable_only` (`observable="yes"`), `escalating`
  (`escalation_trends=["escalating"]`), `min_severity` (`min_severity_band`), `min_geoint` and
  `created_since`.
- `SignalsMeta` echoes the new filters (`recency`, `min_severity_band`, `min_publishers`, `stages`,
  `placement`, `q`, `observable`, `collection_levels`, `escalation_trends`, `updated_since`) and
  gains `filter_clamp` (the filters the plan did not apply), `dropped_by_escalation_trend_count`,
  `dropped_by_collection_level_count`, `dropped_by_placement_count`, `dropped_by_recency_count`,
  `dropped_by_text_count`, `dropped_by_publishers_count` and `dropped_by_severity_band_count`. It
  drops `min_severity`, `escalating`, `min_geoint`, `plottable_only`, `observable_only`, `since`,
  `since_mode` and the `dropped_by_severity` / `_geoint` / `_created_since` / `_plottable` /
  `_escalating` counts.
- `developments.list` and `imagery.search`: `date` + `days` are replaced by `start_date` /
  `end_date` (the app's date range). Omitting both means today for developments and the last
  7 days for imagery.
- `standing_orders.create` takes `bbox`, `name` and `notify_email` only — the app's "Watch this
  area", checked weekly. `question`, `cadence`, `categories`, `min_geoint_score` and
  `min_new_events` are removed.
- `watches.update` no longer takes `name`: a watch keeps the name it was created with.
- The `standing_orders.create` response no longer carries `projected_monthly_tokens_typical` /
  `_max`: an order made this way sends a deterministic digest and is never charged, so the
  projection was always 0.
- Examples, README and the `query_signals` example in `offnadir_delta.mcp` use the new arguments.

### Added
- `StandingOrderResponse.watch_id`: the watch the new order joined (the server already returned it).
- `monitoring.create(satellite=...)`: pick the sensor like the app's monitoring form (satellite ×
  metric) — e.g. ship detection on NISAR.
- `ships.detect` accepts a NISAR L-band scene (converted server-side the first time; needs the
  plan's NISAR access).

### Changed
- `examples/paginate_and_aggregate.py` only paginates signals (`signals.iterate`) and counts them
  client-side. `examples/collection_tasking.py` no longer deletes the order it creates; it prints
  the watch to pause or remove.

## [0.24.0] - 2026-09-27

### Added (server 1.38.0)
- `PermissionDeniedError.denial`: when the key owner's plan refuses a request, the 403 carries which decision
  refused it, `plan_required` or `plan_limit`, and the cheapest plan that opens it (`required_plan`, or `None`).
- `watches.create(target_type="site", ...)`: watch a specific place for change — a registry facility
  (`entity_id`) or any point (`lat`, `lon`) — at a `scale` of `"facility"`, `"city"` or `"country"`, with
  `radius_m`, `country_code`, `metric` / `measure`. The response carries `measurement` (created, or why not).
- `Watch.site`: the site's scale, range and linked events, each with how it was linked (`named` / `nearby` /
  `country`).

### Changed
- `Watch.entity` is replaced by `Watch.site`. No `entity` watch could be created, so none existed.

## [0.23.1] - 2026-09-27

### Fixed
- `watches.create(event_id=...)` takes the signal's id as a string (a UUID). It was typed `int`, the
  old corpus's numeric id, which the server no longer accepts, so an event watch could not be created.
- `watches.update(close_reason=...)`: closing a watch (`status="closed"`) requires a reason, and the
  SDK had no way to send one.
- `watches.create(imagery_alerts=True)` now takes effect. The server dropped the argument on create
  (server 1.37.2 fixes it).

### Changed (server 1.37.2)
- `signals.list` / `signals.stats` / `signals.hotspots` / `developments.list`: `days` is no longer capped at 30.
  The window is bounded only by the key owner's plan (the same window as the app), and a narrowed window is
  reported in `meta.window_clamp`. Imagery search keeps its 30-day window.
- `monitoring.create` without `start_date` now starts the history 3 months back (as in the app; it was 30 days).
  The first check measures every scene since then — pass a later `start_date` to keep that first charge small.

### Fixed (docs)
- README: examples used removed filters (`observability`, `open_data`, `min_information_gain`) and the
  old numeric signal id.

## [0.23.0] - 2026-09-26

### Added
- `entities.reference(name, entity_id=...)` (`ReferenceResponse`): what a named place,
  facility or actor is, quoted from Wikipedia — the article summary, up to six infobox lines and one
  photo whose licence could be read, with `attribution`. Free on Starter and above; other plans get
  `basis: "plan_locked"` and `plan_lock`. `basis` separates an absent article (`not_found`) from a
  source that could not be reached (`unavailable`). REST only — it is not an MCP tool.

### Fixed
- The `entities` docstrings said `related_events` costs 3 tokens; it has cost 1 since server 1.36.0.

## [0.22.0] - 2026-09-25

### Added
- `Signal.plan_lock`: what the key owner's plan withholds from a signal (None when nothing is). Since
  server 1.37.0, a plan without the full event detail receives the collection reasoning and imagery
  status, the reported facts beyond the casualty counts and the market reasoning as None — not shown,
  not unknown. The event thread and related-events responses carry the same `plan_lock`, and a thread
  timeline row says why its values are withheld in `locked_by` (`history` or `plan`).
- `brief.get(period=...)`: `"weekly"` and `"monthly"` alongside the default `"daily"`. Weekly and
  monthly are free of tokens and opened by the key owner's plan (the same entitlement as the app's
  Reports); a key without it gets a 403. `Brief` now declares `status`, `period`,
  `available_periods`, `freshness`, `quality` and `changes_since_previous_brief`.
- `Signal.target_effects` (`TargetEffect`): the condition of each named target a report describes
  individually — `name`, `status`, the report's `note`, and `disputed` when another report states a
  different condition. `target_status` stays the one event-level condition. The event thread's
  `canonical_event.targets` carries the same per-site condition with the report that stated it.
- `signals.list()` / `signals.iterate()` take `q` (free-text search: every word must match,
  `"two words"` keeps the order, `-word` excludes), `reported_since`, `min_publishers` and
  `unplottable_only` — the Watchfloor's filters, now applied by the server for every surface.
  `iterate()` already follows `meta.next_cursor`, so it reads every signal in a window.
- `signals.list()` / `signals.iterate()` take `min_severity_band` (integer 1-10): the app's Severity
  filter, on the `severity_band` each signal carries. `min_severity` still filters on the unrounded
  `severity_score`.
- `SignalsMeta.window_clamp`: since server 1.37.0 the signals, stats, hotspots, developments and
  collection windows are bounded by the key owner's plan (no today without real-time, no past end
  without the date range, nothing before the history floor). When the requested window was narrowed,
  `meta.window_clamp` carries the requested and applied windows — the same rule as the app.

## [0.21.0] - 2026-09-25

### Changed — breaking

- **`entities.related_events(event_id)`** takes the event UUID and returns only the relations
  recorded for the event: `facilities`, `places`, `related` (each entry's `shares` names the
  facility, place or stored relation such as `same_campaign`), `merged_in` and `accounting`. The
  `max_hop` and `include_hypotheses` arguments are gone, and so are `context`, `network`,
  `nearby_facilities`, `assessment`, `insights`, `hypotheses` and `meta` — those were derived from
  the previous event corpus on every call and have no stored source in the current one. The
  charge is a flat 3 tokens.
- **`entities.get(entity_id)`**: linked events carry `event_id` (a UUID), `stage`,
  `last_reported_at` and `link_kind` (`named_location` / `named_target` / `proximity`). The
  response adds `events_24h`; `link_basis_counts` and `observability` are removed.

- **`Watch`**: an event watch carries the event in the current corpus in `signal`; the previous
  corpus's `event` block is removed (it was null for every watch created since 2026-09-24).
  `entity` is now declared. `watches.decision_package()` returns `schema_version` 2.0:
  `target.event_id` is the event UUID and `current_state` carries `stage_reason` and a numeric
  `severity_band` instead of `verification_status`.

### Removed — breaking

- **`signals.refine_location()`** and its models (`LocationRefinement`, `RefinedLocation`,
  `RefineEvidence`). The server retired the endpoint (MCP 1.35.0): it wrote into the previous event
  corpus, and in the current one the next refold would overwrite a paid refinement. How precisely an
  event's place is established, and why it is not finer, is on every signal (`stage`, `stage_reason`).

## [0.20.0] - 2026-09-24

The rest of the read surface follows the corpus.

### Changed — breaking

- **`signals.stats()` and `signals.hotspots()` count events.** `StatsMeta.total` now equals
  `SignalsMeta.total_count` for the same query — the three surfaces stopped counting different
  units. `hotspots()` is the subset whose coordinate is precise enough to place; the rest are
  in `HotspotsMeta.dropped_by_plottable_count` (real events, not bad data).
- **`hotspots(limit=...)` bounds the CELLS returned**, not the events examined. The whole window
  is aggregated in the database; `total_cell_count` is the count before the cut. Previously the
  same number capped the points sampled, so a default call ranked 500 points and called it the
  window's density.
- **`developments.list()`**: `development_types` is replaced by `axes`. Each development carries
  `axis`, `basis` and a `source` of `world` (the event moved) or `measurement` (our view of it
  improved). The window now filters on when the CHANGE was observed, so a change to an older
  event is returned — the old `window_note` caveat is gone. `include_member_count` (default
  False) keeps "one more report arrived" out of the answer.
- **`developments.thread(event_id)` takes a UUID** and groups sources by outlet.
  `timeline_total` is the recorded count when the array is capped.
- **`intelligence.assess(event_id)` and `collection.plan(event_id)` take a UUID string.** A numeric
  id from the previous corpus is rejected by the API with a message saying so. `ImageryPlan.event_id`
  is that string and `ImageryPlan.merged_from_request` is True when the id you passed had been folded
  into another event (the plan is for that event). An event whose location stage 6 could not place as
  a point is refused with `NEEDS_REPAIR` before any charge — the message carries the stage reason —
  rather than planned around a country or province centroid.
- **`Assessment.context.signal_verification` carries measured values only** — `distinct_hosts`,
  `member_count`, `stage`, `stage_reason`, `quality_status`, `authenticity_concern` and
  `source: "signals"`. The derived `verification_status` and the four confidence numbers are gone;
  they were computed at read time and the corpus does not measure them.
- **`collection.priority()` targets are `PriorityTarget` with `event_id`, `title`, `spec_class`
  (`coarse` / `hr` / `vhr`), `importance`, `stage`, `distinct_hosts`, `aoi` and `sensor`.**
  `headline`, `geoint_score`, `rs_target`, `rs_aoi`, `event_date`, `source_url`, `collection_ready`
  and `readiness_blockers` are gone (the ranking no longer derives readiness while reading; the
  population is the events stage 6 placed as a point with a real sensor recommendation).
  `Priority.total_imageable` is replaced by `examined` + `page_capped`, and
  `eligible_count + sum(excluded.values()) == total_available` closes in the response.
- **`collection.observability()` events carry `event_id` (UUID), `aoi`, `occurred_at`,
  `last_reported_at`, `stage` and `plottable`** in place of `rs_aoi`, `event_date`, `source_url`,
  `readiness_blockers` and `generic_region_centroid`. `Survey.examined` / `page_capped` say how much
  of the window the counts cover.
- **`claims.list(event_id=...)` takes the signal UUID.** The anchor is the event the answer was
  recorded against; a numeric id from the previous corpus is rejected by the API.
- **Analyst briefs (`intelligence.analyst` / `ask_analyst`) name events by `event_id` (UUID).**
  `findings[].event_id` replaces `global_event_id`; `findings[].verification` carries the corpus's
  measured reporting record (`distinct_hosts`, `member_count`, `stage`, `authenticity_concern`)
  instead of a derived `verification_status`; `signal_cluster_accounting.max_distinct_hosts`
  replaces `max_independent_source_count` (the count never collapsed syndication, so it was never
  independence). `findings[].targeting` is `{collection_ready, plottable, location_level, stage,
  stage_reason}`.

### Added

- **`Collection.observable` / `observable_reason` and `signals.list(observable_only=...)`.**
  Whether a satellite could see the event: the effect is large enough to show from orbit AND
  the place is established finely enough to frame it (0.3 m marks need a street block or
  facility). `None` means not assessed, which is not "no". `SignalsMeta.observable_only` and
  `dropped_by_observable_count` report the filter. `sort="geoint"` ranks events a satellite
  could see first, then `geoint_score`, then `stage`.
- **`Reporting.source_reliability_best` / `credibility_best` / `graded_members`.** The NATO grading
  (Admiralty code) of the best report folded into the event — source reliability A–F and
  information credibility 1–6, judged per report from its text by the triage model. A separate
  axis from `distinct_hosts` (breadth) and from `stage` (collection); none of them is
  independence. `None` means no graded report, which is not the same as F / 6 ("cannot be
  judged").

## [0.19.0] - 2026-09-24

The signal corpus changed underneath the API. This release follows it.

### Changed — breaking

- **`Signal.id` is a UUID string**, not an integer. `client.signals.get(id)` and
  `refine_location(id)` take a string. A numeric id from the previous corpus no longer
  resolves; the API says so in the error rather than returning nothing.
- **`client.signals.list()` filters:** `observability`, `open_data` and
  `min_information_gain` are gone — they filtered values the API derived while reading,
  which no longer exist. Use `stages`, `sensors`, `min_geoint` and `plottable_only`.
  Passing a removed filter is rejected with the name of its replacement rather than
  silently ignored: an ignored filter returns unfiltered results that look filtered.
- **`Signal` fields:** `goldstein_scale`, `avg_tone`, `num_mentions`, `num_sources`,
  `tags`, `event_type` and `source_url` are removed — nothing measures them any more.
  `article_count` / `independent_source_count` are now `reporting.member_count` /
  `reporting.distinct_hosts`; `event_date` is now `occurred_at` (with
  `occurred_at_precision` and `occurred_at_basis`, so a day-level guess is not read as a
  timestamp). `Collection` fields lost their `rs_` prefix (`rs_level` → `level`).

### Added

- **`Signal.stage` and `Signal.stage_reason`** — the location ladder: how precisely the
  place is established — `reported` (country or province only, or not placeable) →
  `localized` (town or city) → `pinpointed` (street block or facility) — and **why it is not
  more precise** (a named facility that can still be looked up, versus no report naming
  anything finer).
- **`Signal.plottable`** — whether the coordinate is a point or an area. `lat`/`lng` are
  rounded to match `location_level`, so the digits never claim more precision than was
  resolved.
- **`Signal.casualties`** (with `basis` and `disputed`), **`attribution_basis`**,
  **`means_basis`** — each claim carries what it rests on.
- **`SignalsMeta.total_count`** (exact, counted in SQL) and the `dropped_by_*` accounting,
  which is now reported **even when the page is empty** — that is the case where "your
  filters removed 46 events" most needs to be distinguishable from "nothing happened".

### Fixed

- **The package could not be imported.** `models.ClaimsResponse` was deleted in 0.16.0
  alongside the discriminators models it sat next to, while `resources/claims.py` kept
  importing it, so `import offnadir_delta` raised `ImportError`. Restored.

## [0.18.0] - 2026-09-12

### Added
- **`client.entities.related_events(event_id, include_hypotheses=True)`** — asks what COULD connect
  the events that share nothing nameable. Each proposal carries a mechanism, an ICD 203 likelihood
  WORD (never a number), a separate confidence in the evidence, and — required, not optional — an
  observation that would REFUTE it. Proposals naming fewer than two of the supplied events,
  inventing an event, or stating a numeric probability are dropped before the response is built;
  `rejected` says how many and why. An empty list with a `no_connection_note` is the normal answer
  and costs the same, because establishing that nothing connects them is the work.

### Changed
- **`RelatedEventsResponse.related` now holds established relations only.** Every entry NAMES what
  the two events share (the same occurrence, facility, actor or economic exposure).
- **`RelatedEventsResponse.context` is new and is NOT a relation list.** Events merely close in
  space and time come back here with distance and gap, asserting no connection. Counting them
  alongside `related` is the mistake this split prevents — it put a travel article and a car-theft
  story next to a missile attack for a real reader.

## [0.17.0] - 2026-09-10

### Added
- **`imagery_alerts` on `client.watches.create(...)` and `client.watches.update(...)`** — tell an
  AREA watch to notify when a new scene covers it. Judged on a high-water mark rather than a count,
  and the first run only fills the mark, so enabling it does not replay the archive.

## [0.16.0] - 2026-09-07

### Added
- **`client.watches.decision_package(watch_id)`** — one watch as a single decision object: the
  claims, what would refute them, the collection outlook, and what each look did NOT establish.
  `DecisionPackageResponse` model.
- **`client.watches.list(since=...)`** — differential sync.

## [0.15.0] - 2026-09-04

### Added
Which observation would actually **refute** what you believe — and which observation every one of
your explanations predicts, and therefore cannot separate them however decisive it looks.

- **`client.discriminators.test(hypotheses=[...])`** — give it two to eight competing statements.
  Each is decomposed into the observables it requires, and the observables are ranked by how many
  statements their ABSENCE would eliminate. Four verdicts come back: `actionable` (Delta serves it
  today), `procurable` (real, but bought or fetched elsewhere — `how_to_obtain` says where),
  `not_observable` (no overhead collection settles it; a record or a transponder still might) and
  `no_diagnostic_value` (every statement requires it, so measuring it separates nothing).
- **`client.discriminators.test(event_id=...)`** — test the standing claims already on your key
  instead of writing statements yourself. Restated claims are excluded, and the set is scored
  jointly because claims are not mutually exclusive.
- **`ObservableTest` / `DiscriminatorsResponse` models.**

### Note on direction
It runs one way only, and every response repeats it in `note`: an observable that is **absent**
refutes every statement requiring it; one that is **present** refutes nothing, because a statement
that does not require an observable is not thereby predicting its absence. Do not read a positive
result as confirmation.

Metered. Nothing is charged when fewer than two statements make a comparison impossible.

### Changed
- **`EntityProfileResponse.observability`** — `entities.get()` now also reports what it would
  take to confirm something at that place: the events linked there decomposed into the
  observables that would have tested them, counted, and marked with whether Delta serves each
  one or where it could be obtained instead. Derived from what actually happened at the place,
  so a place with no linked events reports no profile rather than a general claim about places
  of its type. No change in price.

## [0.14.0] - 2026-09-04

> Releases 0.5.0–0.13.0 were published without entries here; this file resumes at 0.14.0.

### Added
A watch can now carry **notes** — what you checked, what you concluded, what to look at next —
and the API, MCP and the app gained this in the same release.

- **`client.watches.add_note(watch_id, note=...)`** — append a note. Nothing else is required.
  Add `confidence` (high/moderate/low) and it is recorded as a *judgment*, superseding the
  previous judgment rather than overwriting it; `likelihood` (ICD 203 terms) separately says how
  probable the thing itself is, and `gaps` / `next_check` say what would change it. Append-only,
  and it never changes the event's public verification state.
- **`client.watches.delete_note(watch_id, note_id)`** — remove one note. The note goes; the
  deletion itself stays in the account's action log.
- **Threads.** `add_note(..., title=...)` starts one; `add_note(..., parent_id=...)` replies to
  it (one level deep, and a reply carries no title). A note with neither is just a note.
- `Watch.notes` on the single-watch read, and `WatchNoteResponse` / `WatchNoteDeleteResponse`.

### Note on what this release does NOT contain
An earlier build of this same version exposed an evidence graph (`attach_evidence`,
`detach_evidence`, `link_claim_evidence`) and a case-scoped verification verdict. It was cut
before publishing: the surface asked callers to build structure that the product could not yet
show them a use for. The ledger it wrote to is the same one `add_note` writes to now.

## [0.4.0] - 2026-07-28

### Added
Ten REST operations the API had exposed for months but the SDK never reached — measured
2026-07-28, an SDK user could see events but could not act on any of them.

- **`client.collection`** — the collection manager's half of the product:
  - `plan(event_id=..., analysis_goal=...)` — the deterministic SAR+optical plan for one
    event (each collection searched exactly once, so the all-weather look cannot be missed).
  - `priority(...)` — where observation is most worthwhile and what satellite class it
    needs. `response.targets` reads through to `priority.top_priorities`.
  - `observability(sensor=...)` — exhaustive per-sensor survey; reports the
    not-observable count alongside the observable one.
  - `passes(lat=..., lon=...)` — next viewing opportunities, with `collection_mode`
    separating systematic acquisition from agile (must-be-tasked) access.
- **`client.claims`** — the claim ledger (free). `downgraded_only=True` isolates the
  cases where a later answer was less sure than an earlier one.
- **`client.standing_orders`** — `list` / `create` / `set_active` / `delete`. Free to
  create; metered only when a check fires.
- **`client.version`** and the standalone `offnadir_delta.resources.version.probe()` —
  the unauthenticated build/contract probe. Checking which build is live must not
  require a credential, so `probe()` needs no client and no API key.
- Typed models for all of the above, plus `ServerVersion` carrying the three contract
  fingerprints (`schema_hash` / `description_hash` / `descriptor_hash`) a client can use
  to detect tool-roster drift.

## [0.3.0] - 2026-07-17

### Added
- Async analyst job API: `POST /api/v1/analyst` is now hybrid-async server-side, so
  `intelligence.analyst()` can return an `AnalystJobPending` (HTTP 202 — the run
  continues in the background and is charged only on completion) instead of the brief.
- `intelligence.get_job(job_id)` — poll an async analyst run (free) over the new
  `GET /api/v1/analyst/{job_id}`, with a typed `AnalystJob` model.
- `intelligence.analyst_and_wait(question, ..., poll_interval=5.0, timeout=300.0)` —
  ask and poll to completion in one call (sync and async).
- `analyst()` gains `idempotency_key` (sent as the `Idempotency-Key` header): the same
  key resolves to the same run, so a re-send after a timeout re-fetches the finished
  brief without a second charge.
- `NotObservableError` (422, code `NOT_OBSERVABLE`): `intelligence.assess()` of a signal
  with no satellite-imageable footprint is rejected *before* any token is charged.

### Fixed
- `AnalystBrief.brief` (and the new `AnalystJob.brief`) is typed `Any`: the server
  returns a structured brief object (summary, findings, ...), not a plain string.

## [0.2.0] - 2026-07-16

### Added
- `signals.list()` / `signals.iterate()` gain five filters matching the REST/OpenAPI
  surface: `updated_since`, `created_since` (differential-sync by enrichment time),
  `observability`, `open_data`, and `min_information_gain`.
- `signals.get(id)` — fetch a single enriched signal by its `global_event_id`
  (`GET /api/v1/signals/{id}`).
- `status` resource (`client.status.get()` / `.current()`) over the free
  `GET /api/v1/status` data-freshness / pipeline-status endpoint, with a typed
  `Status` model.

### Changed
- Intelligence endpoints (`assess`, `analyst`) and the `assess_signal` / `ask_analyst`
  MCP tools are documented as available on every plan including Free, gated only by
  token balance (previously mislabeled "Pro plan").

## [0.1.0] - 2026-07-15

Initial release.

### Added
- Sync `Client` and async `AsyncClient` over `httpx`.
- Resources: `signals` (`list`, `iterate`, `stats`, `hotspots`), `imagery` (`search`),
  `usage`, `brief`, `intelligence` (`assess`, `analyst`).
- Typed Pydantic v2 response models (forward-compatible with additive API fields).
- Automatic cursor pagination, retry-with-backoff (honoring `Retry-After`), and a uniform
  exception hierarchy mapped from the API's `{error, code, requestId}` contract.
- `McpClient` / `AsyncMcpClient` for the JSON-RPC MCP endpoint (static API-key auth).
